"""Turns an AR3 decision into a planned PayPal action, and runs it only after a person approves it.

Safety properties (each has a test):
- plan() makes no calls. Every plan has a hash over exactly what will happen: action, order,
  amount, currency, request id, run time and the signed decision behind it.
- An approval is bound to that hash and expires. execute() refuses a plan nobody approved, an
  expired approval, or an order whose amount or state changed since the approval.
- Before capturing, AR3 reads the order: already captured means no second capture.
- A timeout during a capture is an UNKNOWN outcome, not a failure: AR3 reads the order to find
  out, and never resends blindly.
- A global kill switch (AR3_EXECUTION_ENABLED=false) stops every PayPal write, checked on every call.
- One approval runs a plan once; running it again needs a new approval.
- "Retry later" is stored as a durable job; worker.py runs it when it's due, with the same checks.
"""

import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone

import config
import decline_codes as dc
import ledger as lg
import paypal_client as pp
from schemas import Action, Decision, Method

IST = timezone(timedelta(hours=5, minutes=30))


@dataclass(frozen=True)
class Plan:
    action: Action
    title: str                     # plain words for the screen
    paypal_call: str | None        # the exact PayPal call, shown before approval
    order_id: str
    amount: str | None = None      # what the order was for when planned; re-checked before acting
    currency: str | None = None
    request_id: str | None = None  # PayPal-Request-Id: makes the call safe to repeat
    customer_link: str | None = None
    run_at: str | None = None      # for scheduled retries (ISO time, UTC)
    decision_signature: str | None = None
    trace_id: str | None = None    # links the plan, approval and execution back to the decision

    @property
    def plan_hash(self) -> str:
        binding = {k: v for k, v in asdict(self).items() if k not in {"title", "customer_link"}}
        return hashlib.sha256(json.dumps(binding, sort_keys=True, default=str).encode()).hexdigest()

    def to_dict(self) -> dict:
        return asdict(self) | {"plan_hash": self.plan_hash}

    @classmethod
    def from_dict(cls, data: dict) -> "Plan":
        data = {k: v for k, v in data.items() if k in cls.__dataclass_fields__}
        data["action"] = Action(data["action"])
        return cls(**data)


@dataclass
class Result:
    ok: bool
    summary: str
    approved_by: str
    at: str
    paypal_status: int | None = None
    paypal_response: dict = field(default_factory=dict)
    needs_review: bool = False


_next_off_peak = dc.next_off_peak   # kept for callers that pass method=UPI


def plan(decision: Decision, order: dict, method: Method | None = None) -> Plan:
    """What AR3 would do for this order. Makes no PayPal calls."""
    order_id = pp.check_order_id(order["id"])
    amount, currency = pp.order_amount(order)
    common = {"order_id": order_id, "amount": amount, "currency": currency,
              "decision_signature": decision.signature, "trace_id": decision.trace_id}
    a = decision.action
    if a == Action.RETRY_ALT_ACQUIRER:
        return Plan(a, "Retry the capture now, safely", f"POST /v2/checkout/orders/{order_id}/capture",
                    request_id=decision.idempotency_key, **common)
    if a == Action.RETRY_SCHEDULED:
        when = datetime.now(timezone.utc) + timedelta(minutes=decision.wait_minutes or config.MIN_WAIT_MINUTES)
        if method == Method.UPI:
            when = _next_off_peak(when)
        return Plan(a, f"Retry the capture in {decision.wait_minutes} minutes",
                    f"POST /v2/checkout/orders/{order_id}/capture (scheduled)",
                    request_id=decision.idempotency_key, run_at=when.isoformat(timespec="minutes"), **common)
    if a == Action.PROMPT_CUSTOMER:
        return Plan(a, "Send the buyer back to PayPal to fix it or pick another way to pay",
                    f"GET /v2/checkout/orders/{order_id} (check status, then share the link)",
                    customer_link=pp.approve_link(order), **common)
    if a == Action.STOP:
        return Plan(a, "Stop: don't retry this payment", None, **common)
    return Plan(a, "Send to a person for review", None, **common)


# ---------- approval ----------

def approve(p: Plan, approver: str, ledger: lg.Ledger, session: str | None = None) -> dict:
    """Record that a named person approved exactly this plan, for a limited time."""
    name = (approver or "").strip()
    if not name or len(name) > 80:
        raise PermissionError("AR3 only acts after a named person approves")
    if config.APPROVERS and name.lower() not in config.APPROVERS:
        raise PermissionError("this person isn't on the approver list")
    ttl = config.APPROVAL_TTL_MINUTES
    if p.run_at:   # a scheduled retry must stay approved until it runs
        run_at = datetime.fromisoformat(p.run_at)
        ttl += max(0, int((run_at - datetime.now(timezone.utc)).total_seconds() // 60))
    record = ledger.approve(p.plan_hash, name, ttl, session)
    ledger.log("approval", {"trace_id": p.trace_id, "plan_hash": p.plan_hash, "approver": name,
                            "action": p.action, "expires_at": record["expires_at"]})
    return record


def _check_approval(p: Plan, ledger: lg.Ledger) -> dict:
    record = ledger.approval(p.plan_hash)
    if record is None:
        raise PermissionError("nobody approved this exact plan")
    if datetime.fromisoformat(record["expires_at"]) < datetime.now(timezone.utc):
        raise PermissionError("the approval expired; approve again")
    if config.APPROVERS and record["approver"].lower() not in config.APPROVERS:
        raise PermissionError("the approver isn't on the approver list")
    return record


# ---------- execution ----------

def _reconcile(p: Plan, approver: str, now: str, ledger: lg.Ledger, why: str) -> Result:
    """The capture's outcome is unclear (timeout, or a 5xx that PayPal may still have processed).
    Read the order to find out; if that fails too, a person decides. Never blindly resend."""
    try:
        after = pp.get_order(p.order_id)
    except pp.PayPalUnavailable:
        after = None
    if after is not None and pp.capture_count(after) > 0:
        return Result(True, f"Capture went through (confirmed after {why})", approver, now,
                      after.get("_http_status"), after)
    ledger.log("unknown_outcome", {"trace_id": p.trace_id, "order_id": p.order_id,
                                   "request_id": p.request_id, "why": why})
    return Result(False, f"Outcome unclear after {why}; sent to a person. Do not resend.",
                  approver, now, None, after, needs_review=True)


def _capture(p: Plan, approver: str, now: str, ledger: lg.Ledger, mock_error: str | None) -> Result:
    """Read the order, check it still matches the approval, capture once, reconcile on doubt."""
    if not p.request_id:
        raise ValueError("refusing to retry without a PayPal-Request-Id")
    current = pp.get_order(p.order_id)       # PayPalUnavailable here: nothing sent yet
    amount, currency = pp.order_amount(current)
    if (amount, currency) != (p.amount, p.currency):
        return Result(False, f"Order changed since approval ({amount} {currency}); nothing captured",
                      approver, now, current.get("_http_status"), current, needs_review=True)
    if pp.capture_count(current) > 0 or current.get("status") == "COMPLETED":
        return Result(True, "Already captured; AR3 sent no second capture", approver, now,
                      current.get("_http_status"), current)
    if current.get("status") != "APPROVED":
        return Result(False, f"Order is {current.get('status')}, not APPROVED; nothing captured",
                      approver, now, current.get("_http_status"), current)
    try:
        resp = pp.capture_order(p.order_id, request_id=p.request_id, mock_error=mock_error)
    except pp.PayPalUnknownOutcome:
        return _reconcile(p, approver, now, ledger, "a timeout")
    except pp.PayPalError as e:
        if e.status >= 500:                  # PayPal may have captured before failing
            return _reconcile(p, approver, now, ledger, f"a PayPal {e.status}")
        raise
    return Result(True, f"PayPal capture: {resp.get('status')}", approver, now,
                  resp.get("_http_status"), resp)


def execute(p: Plan, ledger: lg.Ledger, mock_error: str | None = None) -> Result:
    """Run an approved plan, once. mock_error only exists for sandbox demos."""
    now = lg.iso(lg.now())
    if not config.execution_enabled():
        return Result(False, "Execution is switched off (AR3_EXECUTION_ENABLED=false)", "", now)
    record = _check_approval(p, ledger)
    approver = record["approver"]
    if not ledger.use_approval(p.plan_hash):
        raise PermissionError("this approval was already used; approve again to run it again")

    result = Result(False, "Not run: unexpected error; sent to a person", approver, now, needs_review=True)
    try:
        if p.action == Action.RETRY_ALT_ACQUIRER:
            result = _capture(p, approver, now, ledger, mock_error)
        elif p.action == Action.RETRY_SCHEDULED:
            job = ledger.schedule(p.plan_hash, p.order_id, p.to_dict(),
                                  datetime.fromisoformat(p.run_at))
            result = Result(True, f"Retry scheduled for {p.run_at} (job {job}, same request id)",
                            approver, now)
        elif p.action == Action.PROMPT_CUSTOMER:
            resp = pp.get_order(p.order_id)
            result = Result(True, f"Order is {resp.get('status')}; link ready for the buyer",
                            approver, now, resp.get("_http_status"), resp)
        elif p.action == Action.STOP:
            result = Result(True, "Stopped. No PayPal call made", approver, now)
        else:
            result = Result(True, "Added to the review queue. No PayPal call made", approver, now,
                            needs_review=True)
    except pp.PayPalError as e:
        result = Result(False, f"PayPal refused: {e.issue}", approver, now, e.status, e.raw)
    except (pp.PayPalUnavailable, pp.ExecutionDisabled) as e:
        result = Result(False, f"Not run: {e}. Nothing was captured; check and approve again.",
                        approver, now, needs_review=True)
    finally:                                  # every attempt is audited, even a crash
        ledger.log("execution", {"trace_id": p.trace_id, "plan": p.to_dict(), "ok": result.ok, "summary": result.summary,
                                 "approver": approver, "paypal_status": result.paypal_status})
    return result


def run_job(job: dict, ledger: lg.Ledger) -> Result:
    """Run one due scheduled retry (called by worker.py)."""
    p = Plan.from_dict(job["plan"])
    now = lg.iso(lg.now())
    if not config.execution_enabled():
        return Result(False, "Execution is switched off", "", now, needs_review=True)
    try:
        record = _check_approval(p, ledger)   # the job runs under the approval it was queued with
        result = _capture(p, record["approver"], now, ledger, None)
    except PermissionError as e:
        result = Result(False, f"Not run: {e}", "", now, needs_review=True)
    except pp.PayPalError as e:
        result = Result(False, f"PayPal refused: {e.issue}", "", now, e.status, e.raw)
    except (pp.PayPalUnavailable, pp.ExecutionDisabled) as e:
        result = Result(False, f"Not run: {e}", "", now, needs_review=True)
    ledger.log("scheduled_run", {"trace_id": p.trace_id, "job": job["id"], "ok": result.ok,
                                 "summary": result.summary})
    return result
