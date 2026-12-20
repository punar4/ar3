"""actions.py: plans make no calls; execution needs an approval bound to the exact plan; AR3 reads
the order before capturing; a timeout is reconciled, never resent blindly; kill switch works."""

from datetime import datetime, timedelta, timezone

import pytest

import actions
import config
import ledger as lg
import paypal_client as pp
import worker
from schemas import Action, Decision, FailureCategory, Method, Source

OID = "ORD1234567890"
ORDER = {"id": OID, "status": "APPROVED",
         "purchase_units": [{"amount": {"currency_code": "USD", "value": "49.99"}}],
         "links": [{"rel": "approve", "href": "https://www.sandbox.paypal.com/checkoutnow?token=X"}]}


def _d(action, key=None, wait=None):
    return Decision(payment_id=OID, category=FailureCategory.GATEWAY_TEMPORARY, action=action,
                    reason="x", confidence=1.0, source=Source.RULE, idempotency_key=key,
                    wait_minutes=wait, signature="sig")


@pytest.fixture
def led():
    return lg.Ledger(":memory:")


@pytest.fixture
def paypal(monkeypatch):
    """A fake PayPal: one order, counts captures, can be told to time out."""
    state = {"order": dict(ORDER, purchase_units=[dict(ORDER["purchase_units"][0])]),
             "captures": 0, "timeout": False, "request_ids": []}

    def get_order(order_id):
        o = dict(state["order"])
        if state["captures"]:
            o["status"] = "COMPLETED"
            o["purchase_units"] = [dict(o["purchase_units"][0], payments={"captures": [{"id": "C1"}]})]
        return o | {"_http_status": 200}

    def capture_order(order_id, request_id=None, mock_error=None):
        state["request_ids"].append(request_id)
        state["captures"] += 1
        if state["timeout"]:
            raise pp.PayPalUnknownOutcome("timeout")
        return {"status": "COMPLETED", "_http_status": 201}

    monkeypatch.setattr(pp, "get_order", get_order)
    monkeypatch.setattr(pp, "capture_order", capture_order)
    return state


def test_plan_makes_no_calls_and_hash_binds_the_details(monkeypatch):
    monkeypatch.setattr(pp, "get_order", lambda *_: pytest.fail("plan must not call PayPal"))
    a = actions.plan(_d(Action.RETRY_ALT_ACQUIRER, key="k1"), ORDER)
    b = actions.plan(_d(Action.RETRY_ALT_ACQUIRER, key="k2"), ORDER)
    assert a.amount == "49.99" and a.currency == "USD"
    assert a.plan_hash != b.plan_hash          # a different request id is a different plan


def test_execute_refuses_without_approval(led, paypal):
    p = actions.plan(_d(Action.RETRY_ALT_ACQUIRER, key="k1"), ORDER)
    with pytest.raises(PermissionError):
        actions.execute(p, led)
    assert paypal["captures"] == 0


def test_approve_needs_a_name_and_respects_the_allow_list(led, monkeypatch):
    p = actions.plan(_d(Action.STOP), ORDER)
    with pytest.raises(PermissionError):
        actions.approve(p, "  ", led)
    monkeypatch.setattr(config, "APPROVERS", {"ops@shop.in"})
    with pytest.raises(PermissionError):
        actions.approve(p, "mallory", led)
    actions.approve(p, "ops@shop.in", led)


def test_approval_of_one_plan_cannot_run_another(led, paypal):
    approved = actions.plan(_d(Action.RETRY_ALT_ACQUIRER, key="k1"), ORDER)
    actions.approve(approved, "ops", led)
    other = actions.plan(_d(Action.RETRY_ALT_ACQUIRER, key="k-other"), ORDER)
    with pytest.raises(PermissionError):
        actions.execute(other, led)
    assert paypal["captures"] == 0


def test_expired_approval_is_refused(led, paypal, monkeypatch):
    p = actions.plan(_d(Action.RETRY_ALT_ACQUIRER, key="k1"), ORDER)
    monkeypatch.setattr(config, "APPROVAL_TTL_MINUTES", -1)
    actions.approve(p, "ops", led)
    with pytest.raises(PermissionError):
        actions.execute(p, led)


def test_retry_captures_once_with_the_request_id_and_never_twice(led, paypal):
    p = actions.plan(_d(Action.RETRY_ALT_ACQUIRER, key="ORD:attempt-2:abc"), ORDER)
    actions.approve(p, "ops", led)
    first = actions.execute(p, led)
    with pytest.raises(PermissionError):      # one approval, one run
        actions.execute(p, led)
    actions.approve(p, "ops", led)            # a person approves the same retry again
    second = actions.execute(p, led)
    assert first.ok and first.paypal_status == 201
    assert paypal["request_ids"] == ["ORD:attempt-2:abc"]
    assert second.ok and "no second capture" in second.summary
    assert paypal["captures"] == 1


def test_retry_refused_if_the_order_changed_since_approval(led, paypal):
    p = actions.plan(_d(Action.RETRY_ALT_ACQUIRER, key="k1"), ORDER)
    actions.approve(p, "ops", led)
    paypal["order"]["purchase_units"][0]["amount"] = {"currency_code": "USD", "value": "999.00"}
    r = actions.execute(p, led)
    assert not r.ok and r.needs_review and paypal["captures"] == 0


def test_retry_refused_if_order_not_approved_by_buyer(led, paypal):
    paypal["order"]["status"] = "CREATED"
    p = actions.plan(_d(Action.RETRY_ALT_ACQUIRER, key="k1"), ORDER)
    actions.approve(p, "ops", led)
    r = actions.execute(p, led)
    assert not r.ok and paypal["captures"] == 0


def test_timeout_is_reconciled_not_resent(led, paypal):
    paypal["timeout"] = True                  # the capture reached PayPal, the reply was lost
    p = actions.plan(_d(Action.RETRY_ALT_ACQUIRER, key="k1"), ORDER)
    actions.approve(p, "ops", led)
    r = actions.execute(p, led)
    assert r.ok and "confirmed after a timeout" in r.summary
    assert paypal["captures"] == 1


def test_retry_without_request_id_is_refused(led, paypal):
    p = actions.plan(_d(Action.RETRY_ALT_ACQUIRER), ORDER)
    actions.approve(p, "ops", led)
    with pytest.raises(ValueError):
        actions.execute(p, led)


def test_kill_switch_stops_everything(led, paypal, monkeypatch):
    p = actions.plan(_d(Action.RETRY_ALT_ACQUIRER, key="k1"), ORDER)
    actions.approve(p, "ops", led)
    monkeypatch.setattr(config, "EXECUTION_ENABLED", False)
    r = actions.execute(p, led)
    assert not r.ok and paypal["captures"] == 0


def test_prompt_plan_has_sandbox_link_only_and_stop_makes_no_call(led, paypal):
    p = actions.plan(_d(Action.PROMPT_CUSTOMER), ORDER)
    assert p.customer_link.startswith("https://www.sandbox.paypal.com/")
    evil = dict(ORDER, links=[{"rel": "approve", "href": "https://evil.example/pay"}])
    assert actions.plan(_d(Action.PROMPT_CUSTOMER), evil).customer_link is None
    stop = actions.plan(_d(Action.STOP), ORDER)
    actions.approve(stop, "ops", led)
    assert "No PayPal call" in actions.execute(stop, led).summary


def test_scheduled_retry_is_a_durable_job_that_the_worker_runs(led, paypal):
    p = actions.plan(_d(Action.RETRY_SCHEDULED, key="k1", wait=15), ORDER)
    actions.approve(p, "ops", led)
    r = actions.execute(p, led)
    assert r.ok and "scheduled" in r.summary and paypal["captures"] == 0
    assert worker.run_due(led) == 0            # not due yet
    led._db.execute("UPDATE jobs SET run_at=?", (lg.iso(lg.now() - timedelta(minutes=1)),))
    assert worker.run_due(led) == 1
    assert paypal["captures"] == 1
    assert led.jobs("done")
    assert worker.run_due(led) == 0            # a done job never runs again


def test_upi_scheduled_retry_avoids_npci_peak_hours():
    peak = datetime(2026, 12, 14, 5, 0, tzinfo=timezone.utc)      # 10:30 IST, inside 10:00-13:00
    moved = actions._next_off_peak(peak).astimezone(actions.IST)
    assert (moved.hour, moved.minute) == (13, 0)


def test_every_execution_lands_in_the_tamper_evident_log(led, paypal):
    p = actions.plan(_d(Action.RETRY_ALT_ACQUIRER, key="k1"), ORDER)
    actions.approve(p, "ops", led)
    actions.execute(p, led)
    kinds = [e["kind"] for e in led.events()]
    assert "approval" in kinds and "execution" in kinds
    assert led.verify_log()
    led._db.execute("UPDATE audit_log SET payload='{}' WHERE seq=1")
    assert not led.verify_log()


# ---------- review round 2 ----------

def test_a_5xx_on_capture_is_reconciled_not_called_a_failure(led, paypal, monkeypatch):
    def capture_500(order_id, request_id=None, mock_error=None):
        paypal["captures"] += 1               # PayPal captured, then answered 500
        raise pp.PayPalError(500, "INTERNAL_SERVER_ERROR", "INTERNAL_SERVER_ERROR", "x", None, {})
    monkeypatch.setattr(pp, "capture_order", capture_500)
    p = actions.plan(_d(Action.RETRY_ALT_ACQUIRER, key="k5"), ORDER)
    actions.approve(p, "ops", led)
    r = actions.execute(p, led)
    assert r.ok and "confirmed after a PayPal 500" in r.summary


def test_paypal_unreachable_before_capture_is_audited_and_sent_to_review(led, paypal, monkeypatch):
    def down(order_id):
        raise pp.PayPalUnavailable("GET timed out")
    monkeypatch.setattr(pp, "get_order", down)
    p = actions.plan(_d(Action.RETRY_ALT_ACQUIRER, key="k6"), ORDER)
    actions.approve(p, "ops", led)
    r = actions.execute(p, led)
    assert not r.ok and r.needs_review and paypal["captures"] == 0
    assert led.events("execution")[0]["payload"]["ok"] is False


def test_kill_switch_is_read_on_every_call(led, paypal, monkeypatch):
    p = actions.plan(_d(Action.RETRY_ALT_ACQUIRER, key="k7"), ORDER)
    actions.approve(p, "ops", led)
    monkeypatch.setenv("AR3_EXECUTION_ENABLED", "false")     # flipped while running
    r = actions.execute(p, led)
    assert not r.ok and paypal["captures"] == 0


def test_a_job_left_running_by_a_dead_worker_goes_to_review(led):
    from datetime import timedelta
    led.schedule("h1", "ORDER1234567890", {}, lg.now() - timedelta(minutes=1))
    assert led.claim_due()
    led._db.execute("UPDATE jobs SET updated_at=?", (lg.iso(lg.now() - timedelta(hours=1)),))
    assert led.sweep_stuck() == 1 and led.jobs("needs_review")


def test_audit_log_detects_edits_and_cut_off_rows(led):
    for i in range(3):
        led.log("x", {"i": i})
    head = led.head()
    assert led.verify_log(expected_head=head)
    led._db.execute("DELETE FROM audit_log WHERE seq = (SELECT MAX(seq) FROM audit_log)")
    assert not led.verify_log()


def test_daily_cap_never_overshoots(led):
    from limits import DailyCap
    cap = DailyCap("t", 3, led)
    assert [cap.allow() for _ in range(5)] == [True, True, True, False, False]


def test_trace_links_decision_approval_and_execution(led, paypal):
    from schemas import FailedPayment
    from engine import decide
    d = decide(FailedPayment(payment_id="ORDER1234567890", amount_paise=4999, method="PAYPAL",
                             channel="LIVE_CHECKOUT", error_code="INTERNAL_SERVER_ERROR",
                             acquirer="PAYPAL"), use_llm=False, ledger=led)
    p = actions.plan(d, ORDER)
    assert p.trace_id == d.trace_id
    actions.approve(p, "ops", led)
    actions.execute(p, led)
    kinds = [e["kind"] for e in led.trace(d.trace_id)]
    assert kinds[0] == "decision" and "approval" in kinds and "execution" in kinds
