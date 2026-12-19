"""Decline-code knowledge as data, with sources: card-network retry rules and text signals.

Everything here is deterministic and runs after the model, so a model (or a crafted error
message) can never talk AR3 out of these rules. Each table names where it comes from and when
it was checked, so it can be reviewed and updated like any other rule table.

Sources (checked 12 Dec 2026):
- Visa decline categories (Visa Integrity / Excessive Reattempts program):
  usa.visa.com "Updates to rules for declined transaction resubmission"; Adyen "Visa integrity
  fees"; chargebacks911 "Visa excessive reattempts rule". Category 1 = never reattempt.
  Categories 2-4 = limited reattempts in 30 days (15 in older rules, 20 in newer ones; AR3 uses
  the stricter 15).
- Mastercard Merchant Advice Codes (MAC) and Transaction Processing Excellence: Braintree
  "Merchant Advice Codes"; ACI Worldwide "MAC"; Peach Payments; Antom. MAC 03 / 21 = do not
  retry (fees for a retry within 30 days); 24-30 = retry only after the advised delay.
  Most decline codes: at most 10 attempts in 24 hours and 35 in 30 days.
- NPCI UPI AutoPay (circular of 21 May 2025, effective 1 Aug 2025): at most 1 attempt and
  3 retries per mandate execution, in non-peak hours only.
"""

import re
from datetime import datetime, timedelta, timezone
import unicodedata
from dataclasses import dataclass

TABLES_VERSION = "2026-12-12"

# ---------- Visa decline categories (ISO 8583 response codes) ----------

VISA_CATEGORY_1 = frozenset({          # issuer will never approve: never reattempt
    "04", "07", "12", "14", "15", "41", "43", "46", "57", "R0", "R1", "R3",
})
VISA_CATEGORY_2 = frozenset({          # issuer cannot approve at this time
    "03", "19", "39", "51", "52", "53", "59", "61", "62", "65", "75", "78", "86", "91", "93",
    "96", "5C", "9G", "N3", "N4", "Z5",
})
VISA_CATEGORY_3 = frozenset({"54", "55", "82", "6P", "N7"})   # cannot approve with these details
VISA_REATTEMPTS_PER_30_DAYS = 15       # stricter of the published limits (15 or 20)

# ---------- Mastercard Merchant Advice Codes ----------


@dataclass(frozen=True)
class AdviceCode:
    meaning: str
    retry_allowed: bool
    min_wait_minutes: int | None = None   # only when a retry is allowed after a delay
    needs_new_details: bool = False       # retry only with updated card / authentication


MASTERCARD_MAC: dict[str, AdviceCode] = {
    "01": AdviceCode("New account information available", False, needs_new_details=True),
    "02": AdviceCode("Cannot approve at this time, try again later", True, 72 * 60),
    "03": AdviceCode("Do not try again", False),
    "04": AdviceCode("Token requirements not fulfilled for this token type", False,
                     needs_new_details=True),
    "21": AdviceCode("Payment cancelled: stop recurring payment", False),
    "22": AdviceCode("Merchant does not qualify for product code", False),
    "24": AdviceCode("Retry after 1 hour", True, 60),
    "25": AdviceCode("Retry after 24 hours", True, 24 * 60),
    "26": AdviceCode("Retry after 2 days", True, 2 * 24 * 60),
    "27": AdviceCode("Retry after 4 days", True, 4 * 24 * 60),
    "28": AdviceCode("Retry after 6 days", True, 6 * 24 * 60),
    "29": AdviceCode("Retry after 8 days", True, 8 * 24 * 60),
    "30": AdviceCode("Retry after 10 days", True, 10 * 24 * 60),
}
MASTERCARD_ATTEMPTS_PER_24_HOURS = 10
MASTERCARD_ATTEMPTS_PER_30_DAYS = 35

# ---------- NPCI UPI AutoPay ----------

UPI_AUTOPAY_MAX_RETRIES = 3            # per mandate execution (plus the 1 first attempt)
# NPCI peak hours, IST, when AutoPay executions must not run: 10:00-13:00 and 17:00-21:30.
UPI_PEAK_HOURS_IST = ((10 * 60, 13 * 60), (17 * 60, 21 * 60 + 30))   # minutes after midnight

# ---------- Text signals (whole words, several languages) ----------
# Gateway text is untrusted and varies by bank and language, so these are a backstop that only
# ever makes AR3 MORE careful (stop or ask a person), never less.

# Not final, or already done: a retry here can charge twice.
DUPLICATE_PHRASES = (
    "duplicate", "duplicated", "already processed", "already paid", "already captured",
    "already completed", "already charged", "already settled", "already underway",
    "double charge", "same order id", "same transaction",
)
NOT_FINAL_PHRASES = (
    "pending", "in progress", "under process", "still processing", "being processed",
    "awaited", "awaiting final", "deemed", "not yet final", "status unknown",
    "outcome unknown", "timed out after debit", "debited but",
)
# Hard stop from the issuer or network, in words.
STOP_PHRASES = (
    "do not retry", "do not try again", "don't retry", "stop this payment", "stop all",
    "stop recurring", "ineligible for resubmission", "never approve", "revocation",
    "mandate revoked", "mandate cancelled", "mandate canceled",
)
# Possible fraud or account risk.
RISK_PHRASES = (
    "fraud", "fraudulent", "suspicious", "suspected", "stolen", "lost card", "reported lost",
    "pick up card", "pickup card", "restricted card", "compliance", "aml", "sanction",
    "sanctions", "security violation", "blacklisted",
    # Hindi (Devanagari and romanised) and Kannada
    "धोखाधड़ी", "धोखा", "चोरी", "संदिग्ध", "dhokhadhadi", "chori", "sandigdh",
    "ವಂಚನೆ", "ಕಳವು", "ಅನುಮಾನಾಸ್ಪದ",
)
# The card or account can't work any more.
DEAD_PHRASES = (
    "expired", "is closed", "account closed", "card closed", "invalid card", "invalid account",
    "not valid", "not permitted", "revoked", "deactivated", "dormant", "no longer",
    "does not exist", "card blocked", "account blocked", "account frozen",
    "बंद", "समाप्त", "ಮುಚ್ಚಲಾಗಿದೆ",
)

# Details the customer got wrong or must change themselves. On a RECURRING payment the customer
# isn't there to fix them, so a retry can't work: stop and let the merchant notify them.
# (Live checkout is different: ask the customer.) Kept specific on purpose: a bare "invalid"
# would also match "invalid response from gateway", which is a glitch worth retrying.
WRONG_DETAILS_PHRASES = (
    "incorrect", "is not correct", "invalid pin", "invalid mpin", "invalid cvv", "invalid cvc",
    "invalid card number", "invalid vpa", "invalid virtual address", "invalid upi id",
    "invalid credentials", "security code", "cvv2 failure", "pin tries exceeded",
    "pin entry tries exceeded", "pin not set", "mpin not set", "not activated",
    "restricted by customer", "restricted card", "blocked by cardholder",
    "cannot be used for online", "online transactions disabled", "authentication required",
    "authentication was not successful", "limit for a single transaction",
)

_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\u2028\u2029]")   # becomes a space

# Latin look-alikes from Cyrillic and Greek ("аlready paid" with a Cyrillic а). Folded for
# MATCHING only; the stored text is unchanged.
_CONFUSABLES = str.maketrans({
    "а": "a", "в": "b", "е": "e", "ё": "e", "к": "k", "м": "m", "н": "h", "о": "o", "р": "p",
    "с": "c", "т": "t", "у": "y", "х": "x", "і": "i", "ј": "j", "ѕ": "s", "ԁ": "d", "ԛ": "q",
    "ԝ": "w", "ո": "n", "ս": "u", "α": "a", "β": "b", "ε": "e", "η": "n", "ι": "i", "κ": "k",
    "ν": "v", "ο": "o", "ρ": "p", "τ": "t", "υ": "u", "χ": "x", "ω": "w",
})
_LATIN = re.compile(r"[a-z]")
_LOOKALIKE = re.compile("[" + "".join(chr(c) for c in _CONFUSABLES) + "]")   # after .lower()


def strip_invisible(text: str) -> str:
    """Delete (not space out) zero-width, bidi, soft-hyphen and other format characters, so
    "fr\u200baud" or "pay\u00adment" read as the words they hide."""
    return "".join(ch for ch in text if unicodedata.category(ch) != "Cf")


def normalise(text: str) -> str:
    """For matching: Unicode-normalise, delete invisible characters, fold look-alike letters,
    turn control characters and _ - / into spaces, lower-case, collapse spaces."""
    text = unicodedata.normalize("NFKC", text or "")
    text = strip_invisible(text)
    text = _CONTROL.sub(" ", text).lower().translate(_CONFUSABLES)
    text = re.sub(r"[_\-/]+", " ", text)        # card_velocity_exceeded -> card velocity exceeded
    return re.sub(r"\s+", " ", text).strip()


def mixed_script(*texts: str | None) -> bool:
    """True if any word mixes Latin letters with Cyrillic/Greek look-alikes: a sign of text built
    to fool keyword checks. (Hindi or Kannada words next to English words are not flagged.)"""
    for text in texts:
        for word in strip_invisible(unicodedata.normalize("NFKC", text or "")).lower().split():
            if _LATIN.search(word) and _LOOKALIKE.search(word):
                return True
    return False


def _pattern(phrases: tuple[str, ...]) -> re.Pattern:
    # \b only works for ASCII words; for other scripts, match the phrase as a substring.
    parts = []
    for p in sorted(phrases, key=len, reverse=True):
        esc = re.escape(normalise(p))
        parts.append(rf"\b{esc}\b" if p.isascii() else esc)
    return re.compile("|".join(parts))


_PATTERNS = {name: _pattern(phrases) for name, phrases in {
    "duplicate": DUPLICATE_PHRASES, "not_final": NOT_FINAL_PHRASES, "stop": STOP_PHRASES,
    "risk": RISK_PHRASES, "dead": DEAD_PHRASES, "wrong_details": WRONG_DETAILS_PHRASES,
}.items()}


def find(signal: str, *texts: str | None) -> str | None:
    """The first phrase of the given signal found as a whole word in any of the texts."""
    pattern = _PATTERNS[signal]
    for text in texts:
        match = pattern.search(normalise(text or ""))
        if match:
            return match.group(0)
    return None


IST = timezone(timedelta(hours=5, minutes=30))


def next_off_peak(t: datetime) -> datetime:
    """NPCI: UPI AutoPay executions only outside peak hours (IST). Move t forward if needed."""
    local = t.astimezone(IST)
    for _ in range(4):
        minute = local.hour * 60 + local.minute
        window = next(((s, e) for s, e in UPI_PEAK_HOURS_IST if s <= minute < e), None)
        if window is None:
            break
        local = local.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(minutes=window[1])
    return local.astimezone(timezone.utc)


def is_upi_peak(minute_of_day_ist: int) -> bool:
    return any(start <= minute_of_day_ist < end for start, end in UPI_PEAK_HOURS_IST)
