"""Data shapes for AR3: what a failed payment looks like, and what a decision looks like."""

import re
import unicodedata
from datetime import datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field, field_validator

# Limits on untrusted input: long text means big model bills and a bigger prompt-injection
# surface, and no real gateway sends more than this.
MAX_ID = 64
MAX_CODE = 64
MAX_DESCRIPTION = 500
MAX_SHORT = 64
_ID_CHARS = re.compile(r"^[A-Za-z0-9_.:\-]+$")
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\u2028\u2029]")


def clean_text(value: str | None) -> str | None:
    """Drop control and invisible characters (used to hide instructions) and trim spaces."""
    if value is None:
        return None
    # Invisible/format characters (zero-width, bidi, soft hyphen) are DELETED so hidden words
    # join back up ("fr\u200baud" -> "fraud"); control characters become spaces.
    value = "".join(ch for ch in value if unicodedata.category(ch) != "Cf")
    return re.sub(r"\s+", " ", _CONTROL.sub(" ", value)).strip()


#enums: the fixed lists of allowed values

class Channel(StrEnum):
    """Where the payment happened. Decides which actions are allowed."""
    LIVE_CHECKOUT = "LIVE_CHECKOUT"  # customer is present, right now
    RECURRING = "RECURRING"          # subscription / autopay, customer = not present


class Method(StrEnum):
    """How the customer tried to pay."""
    UPI = "UPI"
    CARD = "CARD"
    NETBANKING = "NETBANKING"
    PAYPAL = "PAYPAL"            # PayPal Orders API (checkout) and PayPal subscriptions


class FailureCategory(StrEnum):
    """Why the payment failed: the diagnosis."""
    HARD_DECLINE = "HARD_DECLINE"            # card invalid or expired: retrying never works
    RISK = "RISK"                            # lost, stolen or suspected fraud: never retry
    CUSTOMER_ACTION = "CUSTOMER_ACTION"      # low balance, wrong PIN, limit hit: customer must act
    ISSUER_TEMPORARY = "ISSUER_TEMPORARY"    # customer's bank is down for now
    GATEWAY_TEMPORARY = "GATEWAY_TEMPORARY"  # gateway or acquirer glitch for now
    UNKNOWN = "UNKNOWN"                      # cause not clear


class Action(StrEnum):
    """The safe next step AR3 recommends."""
    RETRY_ALT_ACQUIRER = "RETRY_ALT_ACQUIRER"  # retry now through a different acquirer
    RETRY_SCHEDULED = "RETRY_SCHEDULED"        # retry later (recurring only)
    PROMPT_CUSTOMER = "PROMPT_CUSTOMER"        # ask the customer to fix it or use another method
    STOP = "STOP"                              # do not retry
    HUMAN_REVIEW = "HUMAN_REVIEW"              # unsure: a person decides


class Network(StrEnum):
    """Card network, when the gateway reports it. Decides which retry rules apply."""
    VISA = "VISA"
    MASTERCARD = "MASTERCARD"
    RUPAY = "RUPAY"
    AMEX = "AMEX"
    OTHER = "OTHER"


class Source(StrEnum):
    """Who made the decision. Shown as a badge in the demo."""
    RULE = "RULE"            # the rule table
    LLM_FAST = "LLM_FAST"    # fast Nemotron model
    LLM_ULTRA = "LLM_ULTRA"  # Nemotron Ultra
    FALLBACK = "FALLBACK"    # something failed, safe default used


# What comes in :

class FailedPayment(BaseModel):
    """One failed payment, as it arrives from the gateway (webhook, CSV row or demo preset)."""

    payment_id: str = Field(min_length=1, max_length=MAX_ID)
    amount_paise: int = Field(gt=0, le=10**12)   # money in paise: ₹499.00 = 49900
    method: Method
    channel: Channel
    error_code: str = Field(min_length=1, max_length=MAX_CODE)   # e.g. "51" (card) or "U30" (UPI)
    error_description: str = Field(default="", max_length=MAX_DESCRIPTION)  # gateway text, often vague
    error_source: str | None = Field(default=None, max_length=MAX_SHORT)   # who reported the failure
    error_step: str | None = Field(default=None, max_length=MAX_SHORT)     # which step failed
    error_reason: str | None = Field(default=None, max_length=MAX_SHORT)   # gateway's short reason label
    attempt_number: int = Field(default=1, ge=1, le=1000)   # caller's count; AR3's ledger can raise it
    acquirer: str | None = Field(default=None, max_length=MAX_SHORT)  # who processed this attempt
    failed_at: datetime | None = None        # when it failed
    network: Network | None = None           # card network, if known (VISA, MASTERCARD, ...)
    merchant_advice_code: str | None = Field(default=None, max_length=4)  # Mastercard MAC / Visa advice
    merchant_id: str = Field(default="default", min_length=1, max_length=MAX_ID)
    # A stable, non-sensitive reference to the card or account (e.g. a gateway token or
    # fingerprint, NEVER the card number). Network attempt limits are counted per card with it.
    card_ref: str | None = Field(default=None, min_length=1, max_length=MAX_ID)

    @field_validator("payment_id", "merchant_id", "card_ref")
    @classmethod
    def _safe_id(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not _ID_CHARS.match(value):
            raise ValueError("may only contain letters, digits and _ . : -")
        return value

    @field_validator("error_code", "error_description", "error_source", "error_step",
                     "error_reason", "acquirer", "merchant_advice_code")
    @classmethod
    def _clean(cls, value: str | None) -> str | None:
        return clean_text(value)

    @field_validator("error_code")
    @classmethod
    def _code_not_blank(cls, value: str) -> str:
        if not value:
            raise ValueError("error_code is empty")
        return value


# What goes out :

class CheckResult(BaseModel):
    """What one safety check did to this decision (for the UI's safety row and the audit log)."""

    name: str
    status: Literal["passed", "not_relevant", "changed"]


class Decision(BaseModel):
    """AR3's recommendation for one failed payment. AR3 never moves money; it only recommends."""

    payment_id: str
    category: FailureCategory
    action: Action
    reason: str = Field(min_length=1)               # why, in plain words; every decision explains itself
    confidence: float = Field(ge=0.0, le=1.0)       # 0.0 = guessing, 1.0 = certain (rules use 1.0)
    source: Source
    wait_minutes: int | None = Field(default=None, ge=0)   # only for RETRY_SCHEDULED
    overrides: list[str] = Field(default_factory=list)     # safety checks that changed the decision
    checks: list[CheckResult] = Field(default_factory=list)  # every safety check and what it did
    trace_id: str | None = None   # one ID that follows this failure through decision, approval and action
    next_acquirer: str | None = None       # for RETRY_ALT_ACQUIRER: which acquirer to retry through
    idempotency_key: str | None = None     # for retries: unique key so a retry can't charge twice
    agreeing_reads: int | None = None      # how many independent model reads agreed (None = rule)
    attempt_number: int | None = None      # the attempt AR3 counted (its ledger, not the caller)
    contract_version: str = "ar3.decision/3"
    policy_version: str | None = None      # rule-table / safety-check version that decided
    signature: str | None = None           # HMAC of the decision, so a merchant can verify it