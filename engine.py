"""AR3 engine: rules first, then the model, then safety checks.

Returns a signed recommendation with a reason. AR3 never moves money here; actions.py does that,
and only after a person approves.

With a ledger (the normal case), AR3 counts attempts itself, so a caller can't reset the retry
cap or get a fresh idempotency key by resending an old attempt number.
"""

import secrets
from datetime import timedelta

import config
import ledger as lg
from llm import AskFn, ask_nemotron, diagnose
from policy import RETRIES, History, apply_policy
from rules import RULES_VERSION, apply_rules
from schemas import Action, Decision, FailedPayment, FailureCategory, Method, Source


def _no_rule_decision(payment: FailedPayment) -> Decision:
    """Used in rules-only mode when no rule matches."""
    return Decision(
        payment_id=payment.payment_id,
        category=FailureCategory.UNKNOWN,
        action=Action.HUMAN_REVIEW,
        reason="No rule for this code, and the model is off (rules-only mode)",
        confidence=0.0,
        source=Source.FALLBACK,
    )


def _eligible_acquirers(payment: FailedPayment) -> list[str]:
    """Acquirers that support this method, are marked healthy, and aren't the one that failed."""
    return [name for name, info in config.ACQUIRERS.items()
            if name != payment.acquirer and payment.method in info["methods"] and info["healthy"]]


def _add_retry_details(payment: FailedPayment, decision: Decision, key: str | None) -> Decision:
    """For retries: add the idempotency key and, for an instant retry, an eligible acquirer."""
    if decision.action not in RETRIES:
        return decision

    if decision.action == Action.RETRY_ALT_ACQUIRER and payment.method == Method.PAYPAL:
        # PayPal is the processor: retry the same PayPal call, with a PayPal-Request-Id
        # so PayPal itself refuses to run it twice.
        return decision.model_copy(update={
            "next_acquirer": "PAYPAL",
            "idempotency_key": key,
            "reason": f"{decision.reason} | Retry through PayPal with PayPal-Request-Id {key}",
        })

    if decision.action == Action.RETRY_ALT_ACQUIRER:
        eligible = _eligible_acquirers(payment)
        if not eligible:
            return decision.model_copy(update={
                "action": Action.PROMPT_CUSTOMER,
                "reason": f"{decision.reason} | No other healthy acquirer supports "
                          f"{payment.method}, so ask the customer",
                "overrides": decision.overrides + ["no_eligible_acquirer"],
            })
        return decision.model_copy(update={
            "next_acquirer": eligible[0], "idempotency_key": key,
            "reason": f"{decision.reason} | {eligible[0]} supports {payment.method} and is marked healthy",
        })

    return decision.model_copy(update={"idempotency_key": key})


def _history(ledger: lg.Ledger, payment: FailedPayment) -> History:
    now = lg.now()
    return History(
        attempts_24h=ledger.attempts_since(payment.merchant_id, payment.payment_id,
                                           now - timedelta(hours=24), payment.card_ref),
        attempts_30d=ledger.attempts_since(payment.merchant_id, payment.payment_id,
                                           now - timedelta(days=30), payment.card_ref),
        stop_advice_30d=ledger.advice_seen(payment.merchant_id, payment.payment_id, {"03", "21"}, 30,
                                           payment.card_ref),
        now=now,
    )


def sign_decision(decision: Decision) -> Decision:
    body = decision.model_dump(mode="json", exclude={"signature"})
    return decision.model_copy(update={"signature": lg.sign(body)})


def verify_decision(decision: Decision) -> bool:
    """A merchant (or AR3's API) can check a decision wasn't altered after AR3 made it."""
    return lg.verify(decision.model_dump(mode="json", exclude={"signature"}), decision.signature or "")


def decide(payment: FailedPayment, ask: AskFn = ask_nemotron, use_llm: bool = True,
           ledger: lg.Ledger | None = None) -> Decision:
    """The whole AR3 flow for one failed payment."""
    history = History()
    if ledger is not None:
        # Never trust the caller's count to go DOWN: take the larger of theirs and AR3's own
        # (which includes any retry AR3 already issued a key for).
        seen = ledger.attempts(payment.merchant_id, payment.payment_id)
        if seen > payment.attempt_number:
            payment = payment.model_copy(update={"attempt_number": seen})
        ledger.record_attempt(payment.merchant_id, payment.payment_id, payment.attempt_number,
                              payment.error_code, payment.network,
                              (payment.merchant_advice_code or "").zfill(2) if payment.merchant_advice_code else None,
                              payment.card_ref)
        history = _history(ledger, payment)

    decision = apply_rules(payment)                 # 1. known code? decided instantly
    if decision is None:
        decision = diagnose(payment, ask) if use_llm else _no_rule_decision(payment)  # 2. the model
    decision = apply_policy(payment, decision, history)   # 3. safety checks have the final say

    key = None
    if decision.action in RETRIES:
        next_attempt = payment.attempt_number + 1
        key = (ledger.retry_key(payment.merchant_id, payment.payment_id, next_attempt) if ledger
               else lg.derive_key(payment.merchant_id, payment.payment_id, next_attempt))
    decision = _add_retry_details(payment, decision, key)          # 4. what the merchant needs
    decision = decision.model_copy(update={
        "trace_id": "tr_" + secrets.token_hex(12),   # random: can't be guessed or enumerated
        "attempt_number": payment.attempt_number,
        "policy_version": f"{decision.policy_version}+rules-{RULES_VERSION}",
    })
    decision = sign_decision(decision)
    if ledger is not None:
        # Data minimisation: the audit log keeps codes and the decision, never the free-text error
        # description (it can contain names, phone numbers or UPI IDs).
        ledger.log("decision", {"trace_id": decision.trace_id, "merchant_id": payment.merchant_id,
                                "payment_id": payment.payment_id, "error_code": payment.error_code,
                                "channel": payment.channel, "method": payment.method,
                                "decision": decision.model_dump(mode="json")})
    return decision

