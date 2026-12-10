"""Collect real PayPal sandbox error responses. No model calls, no Nebius or Isoquant credits.

python paypal_collect.py   ->  writes data/paypal_sandbox_errors.json

Creates one sandbox order, then asks PayPal to fail its capture with each issue code below
(negative testing, the PayPal-Mock-Response header). What is saved is PayPal's own response:
status, name, issue, description. Codes PayPal does not simulate are recorded as such, not dropped.
"""

import json
import time
from pathlib import Path

import paypal_client as pp

# Capture-order issue codes from PayPal's Orders v2 error reference.
CODES = [
    "INSTRUMENT_DECLINED", "PAYER_ACTION_REQUIRED", "TRANSACTION_REFUSED", "ORDER_ALREADY_CAPTURED",
    "DUPLICATE_INVOICE_ID", "PAYER_CANNOT_PAY", "INTERNAL_SERVER_ERROR", "ORDER_NOT_APPROVED",
    "MAX_NUMBER_OF_PAYMENT_ATTEMPTS_EXCEEDED", "PAYEE_ACCOUNT_RESTRICTED", "COMPLIANCE_VIOLATION",
    "PAYER_ACCOUNT_LOCKED_OR_CLOSED", "PAYER_ACCOUNT_RESTRICTED", "PAYEE_BLOCKED_TRANSACTION",
    "TRANSACTION_LIMIT_EXCEEDED", "TRANSACTION_RECEIVING_LIMIT_EXCEEDED", "PAYMENT_DENIED",
    "CONTINGENCY_NOT_SUCCESSFUL", "AGREEMENT_ALREADY_CANCELLED", "BILLING_AGREEMENT_NOT_FOUND",
    "ORDER_EXPIRED", "TOKEN_EXPIRED", "REFERENCED_CARD_EXPIRED", "CARD_EXPIRED",
    "DOMESTIC_TRANSACTION_REQUIRED", "CARD_BRAND_NOT_SUPPORTED", "CARD_TYPE_NOT_SUPPORTED",
    "AUTH_CAPTURE_NOT_ENABLED", "PAYMENT_ORIGIN_NOT_ENABLED", "PREVIOUS_REQUEST_IN_PROGRESS",
    "ORDER_COMPLETED_OR_VOIDED", "DECLINED_DUE_TO_RELATED_TXN", "CURRENCY_NOT_SUPPORTED_FOR_COUNTRY",
    "PAYEE_ACCOUNT_LOCKED_OR_CLOSED", "REDIRECT_PAYER_FOR_ALTERNATE_FUNDING", "PERMISSION_DENIED",
    "NOT_AUTHORIZED", "INVALID_ACCOUNT_STATUS", "PAYEE_NOT_ENABLED_FOR_CARD_PROCESSING",
]


def main() -> None:
    print("Login:", "ok" if pp.get_token() else "failed")
    order = pp.create_order("49.99", reference_id="ar3-collect", request_id=f"ar3-collect:{int(time.time())}")
    print("Order:", order["id"], order["status"], "\n")

    rows = []
    for code in CODES:
        row = {"requested": code, "order_id": order["id"]}
        try:
            pp.capture_order(order["id"], mock_error=code)
            row["result"] = "no error returned"
        except pp.PayPalError as e:
            row.update(result="simulated" if e.issue == code else "different error returned",
                       status=e.status, name=e.name, issue=e.issue, description=e.description)
        except Exception as e:   # network trouble: record it and carry on
            row["result"] = f"call failed: {type(e).__name__}"
        rows.append(row)
        print(f"{code:<42} {row['result']:<26} {row.get('status', '')} {row.get('issue', '')}")
        time.sleep(0.3)

    Path("data").mkdir(exist_ok=True)
    Path("data/paypal_sandbox_errors.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    real = sum(r["result"] == "simulated" for r in rows)
    print(f"\n{real} of {len(rows)} codes simulated by PayPal -> data/paypal_sandbox_errors.json")


if __name__ == "__main__":
    main()
