"""api.py and ar3_mcp.py: auth, rate limits, size caps, merchant isolation, clean errors."""

import pytest
from fastapi.testclient import TestClient

import api
import limits
from ar3_mcp import decide_failed_payment

KEY_A = "a" * 32
KEY_B = "b" * 32
BODY = {"payment": {"payment_id": "pay_1", "amount_paise": 49900, "method": "CARD",
                    "channel": "RECURRING", "error_code": "51"}, "use_model": False}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("AR3_API_KEYS", f"shop_a:{KEY_A},shop_b:{KEY_B},weak:short")
    monkeypatch.setattr(api, "_rate", limits.SlidingWindow(3, 60))
    return TestClient(api.app)


def test_no_key_or_wrong_key_is_refused(client):
    assert client.post("/v1/decide", json=BODY).status_code == 401
    assert client.post("/v1/decide", json=BODY, headers={"X-API-Key": "x" * 32}).status_code == 401
    assert client.post("/v1/decide", json=BODY, headers={"X-API-Key": "short"}).status_code == 401


def test_valid_key_gets_a_signed_decision_scoped_to_its_merchant(client):
    r = client.post("/v1/decide", json=BODY | {"payment": BODY["payment"] | {"merchant_id": "shop_b"}},
                    headers={"X-API-Key": KEY_A})
    assert r.status_code == 200 and r.json()["signature"]
    v = client.post("/v1/verify", json={"decision": r.json()}, headers={"X-API-Key": KEY_A})
    assert v.json() == {"valid": True}


def test_merchants_have_separate_attempt_counts(client):
    for _ in range(2):
        a = client.post("/v1/decide", json=BODY, headers={"X-API-Key": KEY_A})
    b = client.post("/v1/decide", json=BODY, headers={"X-API-Key": KEY_B})
    assert a.json()["attempt_number"] == 2   # shop_a's repeat counts as its next attempt
    assert b.json()["attempt_number"] == 1   # same payment id at shop_b: its own count


def test_rate_limit_per_key(client):
    codes = [client.post("/v1/decide", json=BODY, headers={"X-API-Key": KEY_A}).status_code
             for _ in range(4)]
    assert codes[:3] == [200, 200, 200] and codes[3] == 429


def test_oversized_and_invalid_bodies_are_refused(client):
    big = BODY | {"payment": BODY["payment"] | {"error_description": "x" * 9000}}
    assert client.post("/v1/decide", json=big, headers={"X-API-Key": KEY_A}).status_code == 413
    bad = BODY | {"payment": BODY["payment"] | {"payment_id": "../../x"}}
    assert client.post("/v1/decide", json=bad, headers={"X-API-Key": KEY_A}).status_code == 422
    chunked = client.post("/v1/decide", content=iter([b"{}"]), headers={"X-API-Key": KEY_A})
    assert chunked.status_code == 411


def test_docs_are_not_public(client):
    assert client.get("/docs").status_code == 404 and client.get("/openapi.json").status_code == 404


def test_mcp_bad_input_gets_a_clean_safe_refusal():
    for kwargs in ({"method": "BITCOIN"}, {"amount_usd": "abc"}, {"payment_id": "../x"},
                   {"error_description": "x" * 600}, {"payment_id": ""}):
        d = decide_failed_payment("INTERNAL_SERVER_ERROR", **({"payment_id": "ORDERBAD1"} | kwargs))
        assert "error" in d and d["action"] == "HUMAN_REVIEW" and "Do not retry" in d["agent_instruction"]


def test_mcp_counts_attempts_itself():
    for n in (1, 2, 3):
        decide_failed_payment("INTERNAL_SERVER_ERROR", payment_id="ORDERX", attempt_number=n)
    d = decide_failed_payment("INTERNAL_SERVER_ERROR", payment_id="ORDERX", attempt_number=1)
    assert d["action"] == "STOP" and d["attempt_number"] == 3


def test_demo_needs_no_key_is_isolated_and_rate_limited(monkeypatch):
    monkeypatch.setattr(api, "_demo_ip", limits.SlidingWindow(2, 3600))
    c = TestClient(api.app)
    assert c.get("/v1/demo/presets").json()
    r1 = c.post("/v1/demo/decide", json=BODY)
    r2 = c.post("/v1/demo/decide", json=BODY)
    assert r1.status_code == r2.status_code == 200
    assert r1.json()["attempt_number"] == r2.json()["attempt_number"] == 1   # visitors don't share counts
    assert c.post("/v1/demo/decide", json=BODY).status_code == 429


def test_demo_presets_are_valid_payments():
    from schemas import FailedPayment
    for p in api.DEMO_PRESETS:
        FailedPayment(payment_id="demo", **{k: v for k, v in p.items() if k != "name"})


def test_cors_allows_only_listed_sites(monkeypatch):
    import importlib
    monkeypatch.setenv("AR3_CORS_ORIGINS", "https://ar3.punar4.workers.dev")
    monkeypatch.setenv("AR3_CORS_ORIGIN_REGEX", r"https://[a-z0-9-]+\.lovable\.app")
    mod = importlib.reload(api)
    c = TestClient(mod.app)
    ok = lambda origin: c.get("/healthz", headers={"Origin": origin}).headers.get("access-control-allow-origin")
    assert ok("https://ar3.punar4.workers.dev") == "https://ar3.punar4.workers.dev"
    assert ok("https://id-preview--abc123.lovable.app") == "https://id-preview--abc123.lovable.app"
    assert ok("https://evil.example") is None
    assert ok("http://x.lovable.app") is None
    monkeypatch.delenv("AR3_CORS_ORIGIN_REGEX")
    importlib.reload(api)


def test_trace_follows_one_failure_and_stays_private(client):
    r = client.post("/v1/decide", json=BODY, headers={"X-API-Key": KEY_A}).json()
    tid = r["trace_id"]
    assert tid.startswith("tr_") and len(tid) == 27
    t = client.get(f"/v1/trace/{tid}", headers={"X-API-Key": KEY_A})
    assert t.status_code == 200 and t.json()["events"][0]["kind"] == "decision"
    assert "error_description" not in str(t.json())               # free text never stored
    assert client.get(f"/v1/trace/{tid}", headers={"X-API-Key": KEY_B}).status_code == 404   # other merchant
    assert client.get(f"/v1/demo/trace/{tid}").status_code == 404                           # not a demo decision
    assert client.get("/v1/demo/trace/../../etc").status_code == 404


def test_demo_trace_works_for_demo_decisions():
    c = TestClient(api.app)
    tid = c.post("/v1/demo/decide", json=BODY).json()["trace_id"]
    assert c.get(f"/v1/demo/trace/{tid}").json()["events"][0]["kind"] == "decision"


def test_demo_batch_sample_decides_with_a_money_summary(monkeypatch):
    monkeypatch.setattr(api, "_demo_ip", limits.SlidingWindow(5, 3600))
    c = TestClient(api.app)
    sample = c.get("/v1/demo/batch/sample").json()
    r = c.post("/v1/demo/batch", json={"payments": sample, "use_model": False})
    assert r.status_code == 200
    body = r.json()
    s = body["summary"]
    assert s["payments"] == len(sample) == len(body["rows"])
    assert s["amount_at_risk_paise"] == sum(p["amount_paise"] for p in sample)
    actions = {row["payment_id"]: row["decision"]["action"] for row in body["rows"]}
    assert actions["ord_2001"] == "STOP"                       # fraud
    assert actions["sub_1006"] in {"STOP", "HUMAN_REVIEW"}     # duplicate, never retried
    assert all(len(row["decision"]["checks"]) == 17 for row in body["rows"])


def test_demo_batch_limits(monkeypatch):
    monkeypatch.setattr(api, "_demo_ip", limits.SlidingWindow(5, 3600))
    c = TestClient(api.app)
    one = api.DEMO_BATCH[0]
    assert c.post("/v1/demo/batch", json={"payments": [one, one]}).status_code == 422          # duplicate ids
    many = [dict(one, payment_id=f"p{i}") for i in range(api.DEMO_BATCH_MAX + 1)]
    assert c.post("/v1/demo/batch", json={"payments": many}).status_code in (413, 422)       # too many
    assert c.post("/v1/demo/batch", json={"payments": []}).status_code == 422
