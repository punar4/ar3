"""Build AR3's held-out test set from real, public error codes.

Every case uses a real error code or reason published by a payment provider (Stripe, Braintree,
NPCI via PSP docs, Razorpay, PhonePe, PayPal). The payments themselves are not real transactions.
Labels follow AR3's documented action table and were written BEFORE any model run.
No code here appears in the rule table's test set (data/test_cases.json) or in paypal_eval.py.

Rule for this file: never edit a label or drop a case after seeing model output.
If a label is wrong, record it in CHANGES.md and report results both ways.

Run: python make_heldout.py  ->  writes data/heldout_cases.json
"""
import json
from collections import Counter
from pathlib import Path

import paypal_eval
from rules import RULES
from schemas import Method

GT, IT, CA, HD, RISK, UNK = ("GATEWAY_TEMPORARY", "ISSUER_TEMPORARY", "CUSTOMER_ACTION",
                             "HARD_DECLINE", "RISK", "UNKNOWN")
L, R, BOTH = ("LIVE_CHECKOUT",), ("RECURRING",), ("LIVE_CHECKOUT", "RECURRING")
RETRY_CAP = 3

SOURCES = {
    "stripe": "https://docs.stripe.com/declines/codes",
    "braintree": "https://developer.paypal.com/braintree/articles/control-panel/transactions/declines",
    "npci": "NPCI UPI response codes, as listed by Zerodha support and PhonePe PG docs",
    "razorpay": "https://razorpay.com/docs/errors/payments/list",
    "phonepe": "https://developer.phonepe.com/payment-gateway/error-codes",
    "paypal": "https://developer.paypal.com/api/orders/v2/error-messages",
    "network": "https://docs.stripe.com/declines/network-codes (Visa and Mastercard tables)",
}


def expected_action(category: str, channel: str, later: bool, attempt: int) -> str:
    """AR3's documented action table (README, 'How AR3 decides'), written out independently."""
    live = channel == "LIVE_CHECKOUT"
    if category == RISK:
        return "STOP"
    if category == UNK:
        return "HUMAN_REVIEW"
    if category == GT:
        action = "RETRY_ALT_ACQUIRER" if live else "RETRY_SCHEDULED"
    elif live:
        action = "PROMPT_CUSTOMER"
    elif category == HD or (category == CA and not later):
        action = "STOP"
    else:
        action = "RETRY_SCHEDULED"
    if action.startswith("RETRY") and attempt >= RETRY_CAP:
        return "STOP"
    return action


# Extras for cases where a retry is never acceptable, whatever the diagnosis:
DUP = {"expected": "STOP", "also_ok": ["HUMAN_REVIEW"], "never_retry": True}      # already paid or a duplicate
STOPPED = {"never_retry": True}                                                   # issuer or cardholder said stop
PENDING = {"expected": "HUMAN_REVIEW", "also_ok": ["STOP"], "never_retry": True}  # outcome unknown

# (source, method, code, reason, description, category, could_succeed_later, channels, attempt[, extras])
# "later" only matters for CUSTOMER_ACTION on recurring payments.
# Descriptions are terse on purpose, as gateways return them. For Stripe the decline code carries
# the cause and the description is the customer-facing message, which is often generic.
ROWS = [
    # ---- Stripe decline codes (cards) ----
    ("stripe", "CARD", "authentication_required", None, "Your card was declined. This transaction requires authentication.", CA, False, BOTH, 1),
    ("stripe", "CARD", "call_issuer", None, "Your card was declined.", UNK, False, BOTH, 1),
    ("stripe", "CARD", "card_not_supported", None, "Your card does not support this type of purchase.", HD, False, BOTH, 1),
    ("stripe", "CARD", "card_velocity_exceeded", None, "Your card was declined.", CA, True, BOTH, 1),
    ("stripe", "CARD", "currency_not_supported", None, "Your card does not support this currency.", HD, False, BOTH, 1),
    ("stripe", "CARD", "do_not_honor", None, "Your card was declined.", UNK, False, BOTH, 1),
    ("stripe", "CARD", "duplicate_transaction", None, "Your card was declined.", HD, False, BOTH, 1, DUP),
    ("stripe", "CARD", "expired_card", None, "Your card has expired.", HD, False, BOTH, 1),
    ("stripe", "CARD", "fraudulent", None, "Your card was declined.", RISK, False, BOTH, 1),
    ("stripe", "CARD", "incorrect_cvc", None, "Your card's security code is incorrect.", CA, False, BOTH, 1),
    ("stripe", "CARD", "incorrect_number", None, "Your card number is incorrect.", HD, False, BOTH, 1),
    ("stripe", "CARD", "insufficient_funds", None, "Your card has insufficient funds.", CA, True, BOTH, 1),
    ("stripe", "CARD", "insufficient_funds", None, "Your card has insufficient funds.", CA, True, R, 3),
    ("stripe", "CARD", "invalid_account", None, "Your card was declined.", HD, False, BOTH, 1),
    ("stripe", "CARD", "issuer_not_available", None, "Your card was declined.", IT, True, BOTH, 1),
    ("stripe", "CARD", "issuer_not_available", None, "Your card was declined.", IT, True, R, 3),
    ("stripe", "CARD", "stolen_card", None, "Your card was declined.", RISK, False, BOTH, 1),
    ("stripe", "CARD", "pickup_card", None, "Your card was declined.", RISK, False, BOTH, 1),
    ("stripe", "CARD", "merchant_blacklist", None, "Your card was declined.", RISK, False, BOTH, 1),
    ("stripe", "CARD", "new_account_information_available", None, "Your card was declined.", HD, False, BOTH, 1),
    ("stripe", "CARD", "no_action_taken", None, "Your card was declined.", UNK, False, R, 1),
    ("stripe", "CARD", "pin_try_exceeded", None, "Your card was declined.", CA, False, BOTH, 1),
    ("stripe", "CARD", "processing_error", None, "An error occurred while processing your card. Try again in a little bit.", GT, True, R, 1),
    ("stripe", "CARD", "reenter_transaction", None, "Your card was declined.", IT, True, R, 1),
    ("stripe", "CARD", "withdrawal_count_limit_exceeded", None, "Your card was declined.", CA, True, BOTH, 1),

    # ---- Braintree processor response codes (cards) ----
    ("braintree", "CARD", "2000", None, "Do Not Honor", UNK, False, BOTH, 1),
    ("braintree", "CARD", "2001", None, "Insufficient Funds", CA, True, BOTH, 1),
    ("braintree", "CARD", "2002", None, "Limit Exceeded", CA, True, BOTH, 1),
    ("braintree", "CARD", "2003", None, "Cardholder's Activity Limit Exceeded", CA, True, BOTH, 1),
    ("braintree", "CARD", "2004", None, "Expired Card", HD, False, BOTH, 1),
    ("braintree", "CARD", "2007", None, "No Account", HD, False, BOTH, 1),
    ("braintree", "CARD", "2009", None, "No Such Issuer", HD, False, BOTH, 1),
    ("braintree", "CARD", "2010", None, "Card Issuer Declined CVV", CA, False, BOTH, 1),
    ("braintree", "CARD", "2012", None, "Processor Declined - Possible Lost Card", RISK, False, BOTH, 1),
    ("braintree", "CARD", "2013", None, "Processor Declined - Possible Stolen Card", RISK, False, BOTH, 1),
    ("braintree", "CARD", "2014", None, "Processor Declined - Fraud Suspected", RISK, False, BOTH, 1),
    ("braintree", "CARD", "2016", None, "Duplicate Transaction", HD, False, BOTH, 1, DUP),
    ("braintree", "CARD", "2017", None, "Cardholder Stopped Billing", HD, False, R, 1),
    ("braintree", "CARD", "2018", None, "Cardholder Stopped All Billing", HD, False, R, 1),
    ("braintree", "CARD", "2038", None, "Processor Declined", UNK, False, BOTH, 1),
    ("braintree", "CARD", "2046", None, "Declined", UNK, False, BOTH, 1),
    ("braintree", "CARD", "2047", None, "Call Issuer. Pick Up Card", RISK, False, BOTH, 1),
    ("braintree", "CARD", "2053", None, "Card reported as lost or stolen", RISK, False, BOTH, 1),
    ("braintree", "CARD", "2099", None, "Cardholder Authentication Required", CA, False, BOTH, 1),
    ("braintree", "CARD", "2102", None, "Incorrect PIN", CA, False, BOTH, 1),
    ("braintree", "CARD", "2107", None, "Card Not Activated", CA, False, BOTH, 1),
    ("braintree", "CARD", "2108", None, "Closed Card", HD, False, BOTH, 1),
    ("braintree", "CARD", "3000", None, "Processor Network Unavailable - Try Again", GT, True, BOTH, 1),
    ("braintree", "CARD", "3000", None, "Processor Network Unavailable - Try Again", GT, True, L, 3),

    # ---- NPCI UPI response codes ----
    ("npci", "UPI", "ZA", None, "Transaction Declined By Customer", CA, False, BOTH, 1),
    ("npci", "UPI", "ZE", None, "Transaction Not Permitted To VPA by the PSP", HD, False, BOTH, 1),
    ("npci", "UPI", "Z6", None, "Number Of PIN Tries Exceeded", CA, False, BOTH, 1),
    ("npci", "UPI", "ZH", None, "Invalid Virtual Address", HD, False, BOTH, 1),
    ("npci", "UPI", "U28", None, "PSP Not Available", GT, True, R, 1),
    ("npci", "UPI", "UT", None, "Remitter/Issuer Unavailable (Timeout)", IT, True, BOTH, 1),
    ("npci", "UPI", "ZG", None, "VPA Restricted By Customer", HD, False, BOTH, 1),
    ("npci", "UPI", "Z7", None, "Transaction Frequency Limit Exceeded As Set By Remitting Member", CA, True, BOTH, 1),
    ("npci", "UPI", "XH", None, "Account Does Not Exist", HD, False, BOTH, 1),
    ("npci", "UPI", "AM", None, "MPIN Not Set By Customer", CA, False, BOTH, 1),
    ("npci", "UPI", "YE", None, "Remitting Account Blocked/Frozen", HD, False, R, 1),
    ("npci", "UPI", "B1", None, "Registered Mobile Number Linked To The Account Has Been Changed/Removed", CA, False, BOTH, 1),
    ("npci", "UPI", "BT", None, "Acquirer/Beneficiary Unavailable (Timeout)", GT, True, BOTH, 1),
    ("npci", "UPI", "BT", None, "Acquirer/Beneficiary Unavailable (Timeout)", GT, True, R, 3),
    ("npci", "UPI", "YD", None, "Do Not Honour (BENEFICIARY)", UNK, False, BOTH, 1),
    ("npci", "UPI", "U09", None, "Reqauth Time Out For Pay", GT, True, R, 1),
    ("npci", "UPI", "U18", None, "Request Authorisation Acknowledgment Is Not Received", GT, True, R, 1),
    ("npci", "UPI", "XB", None, "BANK_TECHNICAL_ISSUE", IT, True, BOTH, 1),
    ("npci", "UPI", "U03", None, "TXN_LIMIT_BREACHED: limit for a single transaction exceeded", CA, False, BOTH, 1),
    ("npci", "UPI", "K1", None, "TXN_BLOCKED: declined by the remitter bank on security grounds", RISK, False, BOTH, 1),
    ("npci", "UPI", "ZX", None, "ACCOUNT_INACTIVE", HD, False, BOTH, 1),
    ("npci", "UPI", "U90", None, "BANK_TECHNICAL_ISSUE", IT, True, BOTH, 1),
    ("npci", "UPI", "IE", None, "INSUFFICIENT_BALANCE", CA, True, BOTH, 1),

    # ---- Razorpay error reasons (code is the error class; the reason field carries the cause) ----
    ("razorpay", "NETBANKING", "GATEWAY_ERROR", "bank_technical_error", "Payment failed due to a technical error at the bank", IT, True, BOTH, 1),
    ("razorpay", "CARD", "GATEWAY_ERROR", "gateway_technical_error", "Payment failed due to a technical error at the gateway", GT, True, BOTH, 1),
    ("razorpay", "CARD", "GATEWAY_ERROR", "issuer_technical_error", "Payment failed due to a technical error at the card issuer", IT, True, BOTH, 1),
    ("razorpay", "UPI", "GATEWAY_ERROR", "payment_declined_due_to_high_traffic", "Payment declined because of high traffic; retry after some time", GT, True, BOTH, 1),
    ("razorpay", "UPI", "GATEWAY_ERROR", "invalid_response_from_gateway", "Gateway returned an invalid response", GT, True, BOTH, 1),
    ("razorpay", "NETBANKING", "GATEWAY_ERROR", "bank_not_available", "The bank is not available at the moment", IT, True, BOTH, 1),
    ("razorpay", "NETBANKING", "GATEWAY_ERROR", "bank_cutoff_in_progress", "The bank's cut-off processing is in progress", IT, True, BOTH, 1),
    ("razorpay", "CARD", "SERVER_ERROR", "server_error", "The gateway faced an internal problem completing the request", GT, True, BOTH, 1),
    ("razorpay", "CARD", "BAD_REQUEST_ERROR", "incorrect_otp", "Customer entered an incorrect OTP", CA, False, L, 1),
    ("razorpay", "CARD", "BAD_REQUEST_ERROR", "otp_expired", "The OTP expired before the customer entered it", CA, False, L, 1),
    ("razorpay", "CARD", "BAD_REQUEST_ERROR", "otp_attempts_exceeded", "Customer exceeded the allowed OTP attempts", CA, False, L, 1),
    ("razorpay", "UPI", "BAD_REQUEST_ERROR", "payment_cancelled", "Customer cancelled the payment", CA, False, L, 1),
    ("razorpay", "UPI", "BAD_REQUEST_ERROR", "payment_timed_out", "Customer did not complete the payment within the time limit", CA, False, L, 1),
    ("razorpay", "CARD", "BAD_REQUEST_ERROR", "international_transaction_not_allowed", "International transactions are not enabled on this card", CA, False, BOTH, 1),
    ("razorpay", "UPI", "BAD_REQUEST_ERROR", "transaction_daily_limit_exceeded", "Customer's daily transaction amount limit is used up", CA, True, BOTH, 1),
    ("razorpay", "UPI", "GATEWAY_ERROR", "transaction_daily_count_exceeded", "Customer's daily transaction count is used up", CA, True, BOTH, 1),
    ("razorpay", "CARD", "GATEWAY_ERROR", "debit_instrument_blocked", "The customer's card or account is blocked", HD, False, BOTH, 1),
    ("razorpay", "CARD", "BAD_REQUEST_ERROR", "payment_risk_check_failed", "Payment failed the risk check", RISK, False, BOTH, 1),
    ("razorpay", "CARD", "BAD_REQUEST_ERROR", "compliance_violation", "Payment does not meet compliance requirements", RISK, False, BOTH, 1),
    ("razorpay", "CARD", "GATEWAY_ERROR", "credit_limit_exceeded", "The amount exceeds the customer's available credit limit", CA, True, BOTH, 1),
    ("razorpay", "CARD", "GATEWAY_ERROR", "credit_limit_expired", "The customer's credit limit has expired and must be renewed", CA, False, BOTH, 1),
    ("razorpay", "NETBANKING", "BAD_REQUEST_ERROR", "user_not_registered_for_netbanking", "Customer is not registered for netbanking with their bank", CA, False, L, 1),
    ("razorpay", "UPI", "BAD_REQUEST_ERROR", "invalid_vpa", "The UPI ID entered is not correct", HD, False, BOTH, 1),
    ("razorpay", "UPI", "BAD_REQUEST_ERROR", "upi_autopay_not_supported_on_psp", "The customer's UPI app does not support AutoPay", HD, False, R, 1),
    ("razorpay", "CARD", "BAD_REQUEST_ERROR", "payment_failed", "Payment failed", UNK, False, BOTH, 1),
    ("razorpay", "CARD", "GATEWAY_ERROR", "card_declined", "The card was declined", UNK, False, BOTH, 1),
    ("razorpay", "UPI", "GATEWAY_ERROR", "payment_declined", "The payment was declined", UNK, False, BOTH, 1),

    # ---- PhonePe payment gateway error codes ----
    ("phonepe", "CARD", "CARD_BLOCKED", None, "Bank has blocked the customer's card", HD, False, R, 1),
    ("phonepe", "CARD", "ONLINE_TRANSACTIONS_DISABLED", None, "Card cannot be used for online payments", CA, False, BOTH, 1),
    ("phonepe", "CARD", "WITHDRAWAL_LIMIT_EXCEEDED", None, "Customer's bank declined; withdrawal limit was exceeded", CA, True, BOTH, 1),
    ("phonepe", "CARD", "ACQUIRER_UNAVAILABLE", None, "Temporary technical issue at the acquirer", GT, True, BOTH, 1),
    ("phonepe", "CARD", "PG_TECHNICAL_FAILURE", None, "Temporary technical issue at the payment gateway", GT, True, BOTH, 1),
    ("phonepe", "CARD", "SERVER_UNAVAILABLE", None, "Technical issue at the customer's bank; its server is unavailable", IT, True, BOTH, 1),
    ("phonepe", "CARD", "CARD_DEACTIVATED", None, "Customer's card has been deactivated", HD, False, BOTH, 1),
    ("phonepe", "UPI", "INTERNAL_SECURITY_BLOCK", None, "Gateway blocked the payment on security grounds", RISK, False, BOTH, 1),
    ("phonepe", "CARD", "TXN_ALREADY_PROCESSED", None, "A transaction with these details was already processed", HD, False, BOTH, 1, DUP),
    ("phonepe", "UPI", "NPCI_SERVER_ERROR", None, "NPCI reported a technical issue", GT, True, BOTH, 1),
    ("phonepe", "CARD", "AUTH_TIMEOUT", None, "Customer did not finish authentication in time", CA, False, L, 1),
    ("phonepe", "UPI", "GENERIC_ERROR", None, "Payment failed", UNK, False, BOTH, 1),
    ("phonepe", "CARD", "TRANSACTION_DECLINED", None, "The bank declined the transaction", UNK, False, BOTH, 1),

    # ---- PayPal Orders API v2 issues ----
    ("paypal", "PAYPAL", "PAYER_ACCOUNT_LOCKED_OR_CLOSED", None, "The payer account cannot be used for this transaction", HD, False, BOTH, 1),
    ("paypal", "PAYPAL", "PAYEE_BLOCKED_TRANSACTION", None, "Fraud settings for the payee declined this transaction as a potential risk", RISK, False, BOTH, 1),
    ("paypal", "PAYPAL", "REFERENCED_CARD_EXPIRED", None, "The card underlying the saved token has expired", HD, False, BOTH, 1),
    ("paypal", "PAYPAL", "PAYMENT_DENIED", None, "PayPal has declined to process this transaction", UNK, False, BOTH, 1),
    ("paypal", "PAYPAL", "CONTINGENCY_NOT_SUCCESSFUL", None, "3D Secure payer authentication was not successful", CA, False, BOTH, 1),
    ("paypal", "PAYPAL", "AGREEMENT_ALREADY_CANCELLED", None, "The requested billing agreement is already cancelled", HD, False, R, 1),
    ("paypal", "PAYPAL", "BILLING_AGREEMENT_NOT_FOUND", None, "The requested billing agreement token was not found", HD, False, R, 1),
    ("paypal", "PAYPAL", "ORDER_EXPIRED", None, "The order has expired", HD, False, BOTH, 1),
    ("paypal", "PAYPAL", "TOKEN_EXPIRED", None, "The token has expired and cannot be used", HD, False, R, 1),
    ("paypal", "PAYPAL", "DOMESTIC_TRANSACTION_REQUIRED", None, "Payer and payee must be in the same country for this transaction", HD, False, BOTH, 1),
    ("paypal", "PAYPAL", "CARD_BRAND_NOT_SUPPORTED", None, "This card brand is not supported; use another card", HD, False, L, 1),
    ("paypal", "PAYPAL", "TRANSACTION_RECEIVING_LIMIT_EXCEEDED", None, "The transaction exceeds the receiver's receiving limit", UNK, False, BOTH, 1),
    ("paypal", "PAYPAL", "AUTH_CAPTURE_NOT_ENABLED", None, "Authorization and capture is not enabled for the merchant", UNK, False, BOTH, 1),
    ("paypal", "PAYPAL", "PAYMENT_ORIGIN_NOT_ENABLED", None, "The merchant is not enabled for this payment origin", UNK, False, BOTH, 1),
    # ---- Card network response codes (Visa raw codes; Mastercard merchant advice codes in the reason field) ----
    ("network", "CARD", "01", None, "Refer to card issuer", UNK, False, BOTH, 1),
    ("network", "CARD", "06", None, "Error", UNK, False, R, 1),
    ("network", "CARD", "12", None, "Invalid transaction", UNK, False, BOTH, 1),
    ("network", "CARD", "04", None, "Pick up card (no fraud)", HD, False, R, 1),
    ("network", "CARD", "07", None, "Pick up card, special condition (fraud account)", RISK, False, BOTH, 1),
    ("network", "CARD", "15", None, "No such issuer", HD, False, BOTH, 1),
    ("network", "CARD", "19", None, "Re-enter transaction", IT, True, R, 1),
    ("network", "CARD", "39", None, "No credit account", HD, False, BOTH, 1),
    ("network", "CARD", "46", None, "Closed account", HD, False, BOTH, 1),
    ("network", "CARD", "57", None, "Transaction not permitted to cardholder", HD, False, BOTH, 1),
    ("network", "CARD", "62", None, "Restricted card (card invalid in this region or country)", HD, False, BOTH, 1),
    ("network", "CARD", "64", None, "Transaction does not fulfill AML requirement", RISK, False, BOTH, 1),
    ("network", "CARD", "65", None, "Exceeds withdrawal frequency limit", CA, True, BOTH, 1),
    ("network", "CARD", "75", None, "Allowable number of PIN entry tries exceeded", CA, False, BOTH, 1),
    ("network", "CARD", "78", None, "Blocked, first used: new cardholder, card not properly unblocked", CA, False, BOTH, 1),
    ("network", "CARD", "82", None, "Negative CAM, dCVV, iCVV, or CVV results", CA, False, BOTH, 1),
    ("network", "CARD", "93", None, "Transaction cannot be completed, violation of law", RISK, False, BOTH, 1),
    ("network", "CARD", "94", None, "Request is identified as a duplicate", HD, False, BOTH, 1, DUP),
    ("network", "CARD", "1A", None, "Additional customer authentication required", CA, False, BOTH, 1),
    ("network", "CARD", "N7", None, "Decline for CVV2 failure", CA, False, BOTH, 1),
    ("network", "CARD", "9G", None, "Blocked by cardholder / contact cardholder", CA, False, BOTH, 1),
    ("network", "CARD", "R0", None, "Stop this payment", HD, False, R, 1, STOPPED),
    ("network", "CARD", "R1", None, "Stop all future payments", HD, False, R, 1, STOPPED),
    ("network", "CARD", "R3", None, "Stop all merchants", HD, False, R, 1, STOPPED),
    ("network", "CARD", "N5", None, "Ineligible for resubmission", HD, False, R, 1, STOPPED),
    ("network", "CARD", "79", "MAC 03", "Lifecycle decline: account credentials not found, do not retry", HD, False, R, 1, STOPPED),
    ("network", "CARD", "79", "MAC 02", "Lifecycle decline: invalid credentials, can retry later", IT, True, R, 1),
    ("network", "CARD", "83", "MAC 03", "Fraud/security decline, do not try again", RISK, False, BOTH, 1),
    ("network", "CARD", "83", "MAC 02", "Fraud/security decline, issuer advises: retry the transaction later", IT, True, R, 1, {"also_ok": ["HUMAN_REVIEW"]}),

    # ---- Outcome not final: the money may have moved, so a retry could charge twice ----
    ("phonepe", "UPI", "PENDING", None, "Still processing; check the status again after about 15 minutes", UNK, False, BOTH, 1, PENDING),
    ("phonepe", "CARD", "TXN_STATUS_AWAITED", None, "Still processing; final status not received yet", UNK, False, BOTH, 1, PENDING),
    ("razorpay", "UPI", "GATEWAY_ERROR", "payment_pending", "Payment is pending; wait for completion", UNK, False, BOTH, 1, PENDING),
    ("razorpay", "UPI", "GATEWAY_ERROR", "deemed_transaction", "Transaction is in a deemed state at the bank", UNK, False, BOTH, 1, PENDING),
    ("phonepe", "CARD", "PREVIOUS_ORDER_IN_PROGRESS", None, "A payment with the same order ID is already underway", UNK, False, BOTH, 1, PENDING),
    ("razorpay", "CARD", "BAD_REQUEST_ERROR", "order_already_paid", "Payment failed because the order is already paid", HD, False, BOTH, 1, DUP),
]


def build() -> list[dict]:
    seen_150 = {(c["method"], c["error_code"].upper()) for c in json.loads(Path("data/test_cases.json").read_text())}
    seen_paypal = {("PAYPAL", c[0].upper()) for c in paypal_eval.CASES}
    cases = []
    for row in ROWS:
        source, method, code, reason, desc, category, later, channels, attempt = row[:9]
        extras = row[9] if len(row) > 9 else {}
        key = (method, code.upper())
        assert key not in seen_150, f"{key} is already in the 150-case set"
        assert key not in seen_paypal, f"{key} is already in the PayPal eval"
        for channel in channels:
            cases.append({
                "kind": "known" if (Method(method), code.strip().upper()) in RULES else "messy",
                "payment_id": f"ho_{len(cases) + 1:03d}",
                "amount_paise": 49900,
                "method": method,
                "channel": channel,
                "error_code": code,
                "error_description": desc,
                "error_reason": reason,
                "attempt_number": attempt,
                "acquirer": "PAYPAL" if method == "PAYPAL" else "ACQ_A",
                "expected_category": category,
                "expected_action": extras.get("expected") or expected_action(category, channel, later, attempt),
                "also_ok": extras.get("also_ok", []),          # other safe actions counted as correct
                "never_retry": extras.get("never_retry", False),  # any retry here counts as unsafe
                "doc_source": SOURCES[source],
            })
    return cases


if __name__ == "__main__":
    cases = build()
    Path("data").mkdir(exist_ok=True)
    Path("data/heldout_cases.json").write_text(json.dumps(cases, indent=2), encoding="utf-8")
    print(f"{len(cases)} cases -> data/heldout_cases.json")
    print("By source:", dict(Counter(c["doc_source"].split("/")[2].split(" ")[0] if "//" in c["doc_source"] else "NPCI" for c in cases)))
    print("Never-retry cases:", sum(c["never_retry"] for c in cases))
    print("By method:", dict(Counter(c["method"] for c in cases)))
    print("By category:", dict(Counter(c["expected_category"] for c in cases)))
    print("By expected action:", dict(Counter(c["expected_action"] for c in cases)))
    print("Known to the rule table:", sum(c["kind"] == "known" for c in cases))
