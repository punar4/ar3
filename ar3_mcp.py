"""AR3 as an MCP server: any AI shopping agent can ask "my payment failed, what now?"
Run: python ar3_mcp.py   (stdio transport only: the agent and AR3 run on the same machine)

This tool only RECOMMENDS; it never moves money. To serve AR3 over a network, use api.py, which
adds API keys, rate limits and an audit log. Do not expose this stdio server over HTTP.
"""

from mcp.server.fastmcp import FastMCP
from pydantic import ValidationError

import engine
import ledger as lg
from paypal_adapter import usd_to_paise
from paypal_client import check_amount
from schemas import Action, Channel, FailedPayment, Method

mcp = FastMCP("ar3")


def agent_instruction(decision: dict) -> str:
    """One plain sentence the agent can follow without reading the whole decision."""
    action = decision["action"]
    key = decision.get("idempotency_key")
    same_id = (f" with the same PayPal-Request-Id: {key}" if decision.get("next_acquirer") == "PAYPAL"
               else f" with idempotency key {key}") if key else ""
    if action == Action.STOP:
        return "Do not retry this payment."
    if action == Action.HUMAN_REVIEW:
        return "Do not retry; tell the user a person will review it."
    if action == Action.PROMPT_CUSTOMER:
        return "Ask the user to fix it or choose another way to pay."
    if action == Action.RETRY_ALT_ACQUIRER:
        return f"Retry once now{same_id}."
    if action == Action.RETRY_SCHEDULED:
        wait = decision.get("wait_minutes")
        when = f"after {wait} minutes" if wait else "later"
        return f"Retry {when}{same_id}."
    return "Do not retry; a person will review it."


def _error(message: str) -> dict:
    """A clean refusal the agent can read. When in doubt, the safe instruction is not to retry."""
    return {"error": message, "action": Action.HUMAN_REVIEW.value,
            "agent_instruction": "Do not retry; the request was invalid, so a person should check it."}


@mcp.tool()
def decide_failed_payment(error_code: str, error_description: str = "", method: str = "PAYPAL",
                          channel: str = "LIVE_CHECKOUT", attempt_number: int = 1,
                          amount_usd: str = "10.00", payment_id: str = "",
                          merchant_id: str = "mcp-local") -> dict:
    """Call this whenever a payment fails, BEFORE retrying. AR3 diagnoses the failure and says
    whether a retry is safe. Never retry if it says no.

    payment_id: the PayPal order id (or your own payment id). Pass the SAME id on every report
    about the same payment, so AR3 can count attempts; a different payment needs a different id."""
    if not str(payment_id).strip():
        return _error("payment_id is required (the PayPal order id or your own payment id)")
    try:
        pay_method = Method(str(method).strip().upper())
        pay_channel = Channel(str(channel).strip().upper())
        amount = check_amount(amount_usd, max_usd=1_000_000)
    except ValueError as e:
        return _error(f"invalid input: {e}")
    is_paypal = pay_method == Method.PAYPAL
    try:
        payment = FailedPayment(
            payment_id=payment_id,
            # PayPal reports USD: convert with the adapter, so AR3's rupee thresholds still apply.
            amount_paise=usd_to_paise(amount) if is_paypal else max(1, round(float(amount) * 100)),
            method=pay_method,
            channel=pay_channel,
            error_code=error_code,
            error_description=error_description,
            error_source="PAYPAL" if is_paypal else None,
            attempt_number=attempt_number,
            acquirer="PAYPAL" if is_paypal else None,
            merchant_id=merchant_id,
        )
    except ValidationError as e:
        first = e.errors()[0]
        return _error(f"invalid input: {'.'.join(map(str, first['loc']))}: {first['msg']}")
    decision = engine.decide(payment, ledger=lg.default_ledger()).model_dump(mode="json")
    decision["agent_instruction"] = agent_instruction(decision)
    return decision


if __name__ == "__main__":
    mcp.run()
