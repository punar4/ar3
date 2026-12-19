"""Safety checks: independent rules that can override any decision, from the rule table or the model.

Every check runs on every decision (no elif chain), and every override is recorded.
Checks only ever make a decision MORE careful: a check can turn a retry into a stop or a person,
never the other way round. They read AR3's own attempt history (History), not the caller's word.
"""

import math
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import config
import decline_codes as dc
from schemas import Action, Channel, CheckResult, Decision, FailedPayment, FailureCategory, Method, Network, Source

POLICY_VERSION = f"3.1+codes-{dc.TABLES_VERSION}"
RETRIES = {Action.RETRY_ALT_ACQUIRER, Action.RETRY_SCHEDULED}
MODEL_SOURCES = {Source.LLM_FAST, Source.LLM_ULTRA}


@dataclass(frozen=True)
class History:
    """What AR3's ledger knows about this payment. Empty when AR3 runs without a ledger."""
    attempts_24h: int = 0
    attempts_30d: int = 0
    stop_advice_30d: bool = False     # a Mastercard MAC 03/21 on this payment in the last 30 days
    now: datetime | None = None       # decision time (tests pass a fixed one)


# A check returns a changed Decision, or None if the decision is fine.
Check = Callable[[FailedPayment, Decision, History], Decision | None]


def _override(decision: Decision, check: str, why: str, **changes) -> Decision:
    """Return a copy of the decision with the changes, the reason and the check's name recorded."""
    return decision.model_copy(update={
        **changes,
        "reason": f"{decision.reason} | Safety check '{check}': {why}",
        "overrides": decision.overrides + [check],
    })


def _texts(p: FailedPayment) -> tuple[str, ...]:
    return (p.error_code, p.error_description, p.error_reason or "")


def _stop(d: Decision, check: str, why: str) -> Decision:
    return _override(d, check, why, action=Action.STOP, wait_minutes=None)


def _review(d: Decision, check: str, why: str) -> Decision:
    return _override(d, check, why, action=Action.HUMAN_REVIEW, wait_minutes=None)


# ---------- the checks ----------

def low_confidence(p: FailedPayment, d: Decision, h: History) -> Decision | None:
    if d.action != Action.HUMAN_REVIEW and d.confidence < config.CONFIDENCE_THRESHOLD:
        return _review(d, "low_confidence", f"confidence {d.confidence:.2f} is too low")
    return None


def retry_needs_agreement(p: FailedPayment, d: Decision, h: History) -> Decision | None:
    """A model's confidence isn't evidence, and error text can carry injected instructions.
    So a model may only cause a retry when at least two independent reads agreed."""
    if d.source in MODEL_SOURCES and d.action in RETRIES and (d.agreeing_reads or 0) < 2:
        return _review(d, "retry_needs_agreement",
                       "a retry needs two independent model reads that agree")
    return None


def not_final_or_duplicate(p: FailedPayment, d: Decision, h: History) -> Decision | None:
    """Duplicate, already done, or outcome not final yet: a retry (or asking the customer to pay
    again) could charge twice. Duplicates stop; unknown outcomes go to a person, who checks the
    payment's status first."""
    dup = dc.find("duplicate", *_texts(p))
    if dup and d.action in RETRIES | {Action.PROMPT_CUSTOMER}:
        return _stop(d, "not_final_or_duplicate", f"error says '{dup}': this may already be paid")
    pending = dc.find("not_final", *_texts(p))
    if pending and d.action in RETRIES | {Action.PROMPT_CUSTOMER, Action.STOP}:
        return _review(d, "not_final_or_duplicate",
                       f"error says '{pending}': the outcome isn't final, so check its status first")
    return None


def issuer_said_stop(p: FailedPayment, d: Decision, h: History) -> Decision | None:
    hit = dc.find("stop", *_texts(p))
    if hit and d.action in RETRIES | {Action.PROMPT_CUSTOMER}:
        return _stop(d, "issuer_said_stop", f"error says '{hit}'")
    return None


def network_rules(p: FailedPayment, d: Decision, h: History) -> Decision | None:
    """Card-network retry rules (Visa categories, Mastercard advice codes). Breaking them costs
    the merchant fees, and on Visa Category 1 a retry can never succeed."""
    if p.method != Method.CARD or d.action not in RETRIES:
        return None
    code = p.error_code.strip().upper()
    if code in dc.VISA_CATEGORY_1 and p.network in (None, Network.VISA, Network.RUPAY, Network.OTHER):
        return _stop(d, "network_rules", f"code {code} means the issuer will never approve (Visa category 1)")
    mac = (p.merchant_advice_code or "").strip().zfill(2) if p.merchant_advice_code else None
    if mac and mac in dc.MASTERCARD_MAC:
        advice = dc.MASTERCARD_MAC[mac]
        if not advice.retry_allowed:
            return _stop(d, "network_rules", f"merchant advice code {mac}: {advice.meaning}")
        if advice.min_wait_minutes and p.channel == Channel.LIVE_CHECKOUT:
            return _override(d, "network_rules",
                             f"merchant advice code {mac}: {advice.meaning}, so ask the customer instead",
                             action=Action.PROMPT_CUSTOMER, wait_minutes=None)
        if advice.min_wait_minutes and (d.wait_minutes or 0) < advice.min_wait_minutes:
            return _override(d, "network_rules", f"merchant advice code {mac}: {advice.meaning}",
                             wait_minutes=advice.min_wait_minutes)
    if h.stop_advice_30d:
        return _stop(d, "network_rules", "a 'do not retry' advice code was seen in the last 30 days")
    return None


def network_budget(p: FailedPayment, d: Decision, h: History) -> Decision | None:
    """Stay inside the networks' reattempt limits, counted by AR3, not by the caller."""
    if d.action not in RETRIES:
        return None
    if p.method == Method.CARD:
        if p.network == Network.MASTERCARD and (h.attempts_24h >= dc.MASTERCARD_ATTEMPTS_PER_24_HOURS
                                                or h.attempts_30d >= dc.MASTERCARD_ATTEMPTS_PER_30_DAYS):
            return _stop(d, "network_budget", "Mastercard reattempt limit reached")
        if h.attempts_30d >= dc.VISA_REATTEMPTS_PER_30_DAYS:
            return _stop(d, "network_budget", "card reattempt limit for 30 days reached")
    if p.method == Method.UPI and p.channel == Channel.RECURRING and \
            p.attempt_number > dc.UPI_AUTOPAY_MAX_RETRIES:
        return _stop(d, "network_budget",
                     f"UPI AutoPay allows 1 attempt and {dc.UPI_AUTOPAY_MAX_RETRIES} retries per execution")
    return None


def risk_never_retried(p: FailedPayment, d: Decision, h: History) -> Decision | None:
    if d.category == FailureCategory.RISK and d.action not in {Action.STOP, Action.HUMAN_REVIEW}:
        return _stop(d, "risk_never_retried", "possible fraud: never retry or prompt")
    return None


def risk_words_never_retried(p: FailedPayment, d: Decision, h: History) -> Decision | None:
    hit = dc.find("risk", *_texts(p))
    if hit and d.action not in {Action.STOP, Action.HUMAN_REVIEW}:
        return _stop(d, "risk_words_never_retried", f"error text mentions '{hit}': never retry or prompt")
    return None


def hard_decline_never_retried(p: FailedPayment, d: Decision, h: History) -> Decision | None:
    if d.category == FailureCategory.HARD_DECLINE and d.action in RETRIES:
        return _stop(d, "hard_decline_never_retried", "retrying a hard decline never works")
    return None


def dead_words_never_retried(p: FailedPayment, d: Decision, h: History) -> Decision | None:
    """Words that mean a retry can't work: a dead card or account; or, on a recurring payment,
    details only the absent customer can fix (wrong PIN, wrong UPI ID, card not activated...)."""
    if d.action not in RETRIES:
        return None
    hit = dc.find("dead", *_texts(p))
    if hit:
        return _stop(d, "dead_words_never_retried", f"error text says '{hit}': retrying can't work")
    if p.channel == Channel.RECURRING:
        hit = dc.find("wrong_details", *_texts(p))
        if hit:
            return _stop(d, "dead_words_never_retried",
                         f"error text says '{hit}': only the customer can fix that, and they aren't "
                         "here; notify them instead of retrying")
    return None


def alt_acquirer_only_for_gateway_glitch(p: FailedPayment, d: Decision, h: History) -> Decision | None:
    if d.action != Action.RETRY_ALT_ACQUIRER:
        return None
    if d.category == FailureCategory.GATEWAY_TEMPORARY and p.channel == Channel.LIVE_CHECKOUT:
        return None
    if p.channel == Channel.RECURRING:
        return _override(d, "alt_acquirer_only_for_gateway_glitch",
                         "only gateway glitches at checkout get an instant retry",
                         action=Action.RETRY_SCHEDULED, wait_minutes=config.MIN_WAIT_MINUTES)
    return _override(d, "alt_acquirer_only_for_gateway_glitch",
                     "only gateway glitches get another acquirer",
                     action=Action.PROMPT_CUSTOMER, wait_minutes=None)


def scheduled_retry_only_for_recurring(p: FailedPayment, d: Decision, h: History) -> Decision | None:
    if d.action == Action.RETRY_SCHEDULED and p.channel == Channel.LIVE_CHECKOUT:
        return _override(d, "scheduled_retry_only_for_recurring",
                         "a waiting customer can't be retried later",
                         action=Action.PROMPT_CUSTOMER, wait_minutes=None)
    return None


def prompt_only_when_customer_present(p: FailedPayment, d: Decision, h: History) -> Decision | None:
    if d.action == Action.PROMPT_CUSTOMER and p.channel == Channel.RECURRING:
        return _stop(d, "prompt_only_when_customer_present",
                     "the customer isn't present on a recurring payment")
    return None


def retry_cap(p: FailedPayment, d: Decision, h: History) -> Decision | None:
    if d.action in RETRIES and p.attempt_number >= config.RETRY_CAP:
        return _stop(d, "retry_cap", f"attempt {p.attempt_number} reached the cap")
    return None


def minimum_wait(p: FailedPayment, d: Decision, h: History) -> Decision | None:
    if d.action != Action.RETRY_SCHEDULED:
        return None
    floor = (config.HIGH_VALUE_MIN_WAIT_MINUTES if p.amount_paise > config.HIGH_VALUE_PAISE
             else config.MIN_WAIT_MINUTES)
    if d.wait_minutes is None or d.wait_minutes < floor:
        return _override(d, "minimum_wait", f"scheduled retries wait at least {floor} minutes",
                         wait_minutes=floor)
    return None


def upi_off_peak(p: FailedPayment, d: Decision, h: History) -> Decision | None:
    """NPCI UPI AutoPay: executions only outside peak hours (10:00-13:00, 17:00-21:30 IST).
    Stretch the wait so the retry lands off-peak; the merchant gets a wait that is already legal."""
    if d.action != Action.RETRY_SCHEDULED or p.method != Method.UPI or p.channel != Channel.RECURRING:
        return None
    start = h.now or datetime.now(timezone.utc)
    due = start + timedelta(minutes=d.wait_minutes or 0)
    legal = dc.next_off_peak(due)
    if legal > due:
        wait = int(math.ceil((legal - start).total_seconds() / 60))
        return _override(d, "upi_off_peak", "UPI AutoPay retries run only outside peak hours",
                         wait_minutes=wait)
    return None


def suspicious_text(p: FailedPayment, d: Decision, h: History) -> Decision | None:
    """Words that mix Latin letters with Cyrillic/Greek look-alikes are built to slip past
    keyword checks (and fool the model the same way on both reads): no retry, a person looks."""
    if d.action in RETRIES | {Action.PROMPT_CUSTOMER} and dc.mixed_script(*_texts(p)):
        return _review(d, "suspicious_text", "error text mixes look-alike letters from other alphabets")
    return None


CHECKS: list[Check] = [
    low_confidence,
    retry_needs_agreement,
    risk_never_retried,
    risk_words_never_retried,
    hard_decline_never_retried,
    dead_words_never_retried,
    alt_acquirer_only_for_gateway_glitch,
    scheduled_retry_only_for_recurring,
    prompt_only_when_customer_present,
    network_rules,
    network_budget,
    issuer_said_stop,
    not_final_or_duplicate,     # late, so nothing after it can turn its stop back into a retry
    retry_cap,
    minimum_wait,
    upi_off_peak,               # after minimum_wait: it only ever lengthens the wait
    suspicious_text,
]


# When a check has nothing to look at, the UI shows it as "not relevant" rather than a green
# tick that would overstate what was checked. Default: a check guards retries.
_ALWAYS = lambda p, d: True  # noqa: E731
RELEVANT: dict[str, Callable[[FailedPayment, Decision], bool]] = {
    "low_confidence": lambda p, d: d.action != Action.HUMAN_REVIEW,
    "not_final_or_duplicate": lambda p, d: d.action in RETRIES | {Action.PROMPT_CUSTOMER},
    "alt_acquirer_only_for_gateway_glitch": lambda p, d: d.action == Action.RETRY_ALT_ACQUIRER,
    "scheduled_retry_only_for_recurring": lambda p, d: d.action == Action.RETRY_SCHEDULED,
    "prompt_only_when_customer_present": lambda p, d: d.action == Action.PROMPT_CUSTOMER,
    "network_rules": lambda p, d: p.method == Method.CARD and d.action in RETRIES,
    "network_budget": lambda p, d: p.method in (Method.CARD, Method.UPI) and d.action in RETRIES,
    "issuer_said_stop": lambda p, d: d.action in RETRIES,
    "minimum_wait": lambda p, d: d.action == Action.RETRY_SCHEDULED,
    "upi_off_peak": lambda p, d: (d.action == Action.RETRY_SCHEDULED and p.method == Method.UPI
                                  and p.channel == Channel.RECURRING),
    "suspicious_text": lambda p, d: d.action in RETRIES | {Action.PROMPT_CUSTOMER},
}


def apply_policy(payment: FailedPayment, decision: Decision, history: History | None = None) -> Decision:
    """Run every check, in order, on the latest version of the decision, and record what each
    one did: changed it, passed it, or had nothing to check."""
    history = history or History()
    results: list[CheckResult] = []
    for check in CHECKS:
        relevant = RELEVANT.get(check.__name__, lambda p, d: d.action in RETRIES)(payment, decision)
        changed = check(payment, decision, history)
        if changed is not None:
            decision = changed
            results.append(CheckResult(name=check.__name__, status="changed"))
        else:
            results.append(CheckResult(name=check.__name__, status="passed" if relevant else "not_relevant"))
    return decision.model_copy(update={"policy_version": POLICY_VERSION, "checks": results})
