# Security

## Reporting a problem

Please open a private security advisory on GitHub (Security → Report a vulnerability) rather than a public issue. Do not include real payment data or keys.

## What AR3 protects against

AR3 decides what to do after a payment fails and, with a person's approval, can retry a PayPal capture. The main risks are **charging someone twice**, **retrying when the issuer or network said not to** (fees, fraud flags, cardholder harm), **being tricked by text it reads**, and **being abused as a free model endpoint**.

| Threat | Defence | Where |
| --- | --- | --- |
| Caller resets or repeats `attempt_number` to dodge the retry cap | AR3 takes the larger of the caller's number and its own (the highest attempt reported or already issued a retry key) | `ledger.py`, `engine.py` |
| A "do not retry" advice code lost on a repeated report | Advice codes stored on every report, in their own table | `ledger.py` |
| Same retry sent twice | Retry key stored once and reused; order re-read before capture; already-captured orders are not captured again | `ledger.py`, `actions.py` |
| Capture times out or gets a 5xx, outcome unknown | Reconciled by reading the order; if that fails too, a person decides; never blindly resent | `paypal_client.py`, `actions.py` |
| PayPal unreachable for a read or login | Clean error, nothing captured, audited, sent to a person | `paypal_client.py`, `actions.py` |
| Prompt injection in error text | Payment data fenced as untrusted JSON; model told to answer UNKNOWN on tampering; model-suggested retries need two agreeing reads; independent keyword checks on the raw text. The two reads use the same model and prompt, so the keyword checks are the real backstop | `llm.py`, `policy.py` |
| Hidden characters or look-alike letters ("fr\u200baud", Cyrillic "а") hiding words from the checks | Invisible characters deleted; Cyrillic/Greek look-alikes folded for matching; words mixing alphabets send the payment to a person | `schemas.py`, `decline_codes.py`, `policy.py` |
| Model reply malformed or oversized | Strict JSON parsing, size cap, typed errors, safe fallback to human review | `llm.py` |
| Retrying a duplicate or pending payment | Always stop or human review | `policy.py`, `decline_codes.py` |
| Breaking card-network rules | Visa category 1 and reattempt limits; Mastercard advice codes and attempt budgets, counted per card when the caller sends `card_ref` (per payment otherwise); NPCI UPI AutoPay 1 + 3, with the wait stretched to land off-peak | `decline_codes.py`, `policy.py` |
| Approval reused for a different action, again, or long after | Approval bound to a hash of the exact plan, single use (consumed atomically), expires, optional approver allow-list | `actions.py`, `ledger.py` |
| Something goes wrong in production | Kill switch `AR3_EXECUTION_ENABLED=false` blocks every PayPal write (orders and captures), read on every call, so a running app or worker obeys without a restart | `config.py`, `paypal_client.py`, `actions.py` |
| Worker dies mid-job | Jobs left running are swept to human review, never rerun | `ledger.py`, `worker.py` |
| Tampered decision passed downstream | HMAC signature on every decision (`AR3_SECRET`), `/v1/verify` | `engine.py`, `api.py` |
| "What happened to this payment?" | One random trace ID links the decision, approval, execution and outcome; `/v1/trace/{id}` shows the timeline, to the owning merchant only | `engine.py`, `actions.py`, `api.py` |
| Personal data in error text | The audit log stores codes and the decision, not the free-text description | `engine.py` |
| Disputes: "who approved this?" | Append-only audit log chained with a keyed hash (HMAC with `AR3_SECRET`); `verify_log()` detects edits, and rows cut off the end when you compare with a head exported earlier (`head()`) | `ledger.py` |
| Demo used as a free model or PayPal proxy | Per-session, per-IP and daily caps counting real calls (atomic check-and-count); order caps; amount limits; each demo run has its own merchant id, so visitors don't share attempt counts | `limits.py`, `app.py` |
| API abuse | Constant-time API-key check, per-key rate limit, 8 KB body cap (chunked bodies refused), merchant from the key, docs off | `api.py` |
| Agents' payments mixed up over MCP | `payment_id` required; attempts counted per payment | `ar3_mcp.py` |
| XSS / markdown injection in the demo | All values escaped; PayPal return token validated and shown as plain text | `app.py` |
| Open redirect via approve link | Only `https://www.sandbox.paypal.com/` links accepted | `paypal_client.py` |
| Path or ID injection | Strict ID patterns for payment, merchant and PayPal order ids | `schemas.py`, `paypal_client.py` |
| Leaking internals | Streamlit error details hidden; usage stats off; XSRF on | `.streamlit/config.toml` |
| Vulnerable dependencies, committed secrets | `pip-audit` and a secret scan in CI; `.env`, secrets and the ledger are gitignored | `.github/workflows/tests.yml`, `.gitignore` |

## Configuration you must set in production

- `AR3_SECRET`: a long random value. Without it AR3 uses a random per-process secret, so keys and signatures change on restart.
- `AR3_DB_PATH`: a persistent disk path for the ledger.
- `AR3_API_KEYS`: `merchant_id:key` pairs, keys at least 24 characters.
- `AR3_APPROVERS`: who may approve actions.
- Run `python worker.py --every 60` if you use scheduled retries.

## Known gaps (not yet done)

- **`/v1/decide` is not idempotent.** Each call is a failure report; repeating one after AR3 issued a retry key counts as the next attempt. That closes the retry-cap bypass but means a blind client-side resend uses up an attempt. An `Idempotency-Key` header for decide calls is the planned fix.
- **Per-card limits need `card_ref`.** Without it, a merchant who uses a new payment id for every retry of the same card can reset the network budgets.
- **Export the audit head.** Without an exported `head()`, someone with database and secret access could still rewrite the log.

- **Approval is a typed name**, not authenticated sign-in. Product use needs real auth (SSO or magic links) with roles.
- **SQLite** suits one machine; multi-instance needs Postgres and a proper queue.
- **Network rules** are AR3's reading of public summaries, dated in `decline_codes.py`; they are not the networks' licensed manuals.
- **Rate limits in the demo** are per process; behind several instances they need a shared store.
- **The held-out evaluation set is partly contaminated** (the author saw its unsafe duplicate/pending cases while fixing v3). A fresh held-out set is needed before new accuracy claims.
- **No live PayPal traffic** has been run; sandbox only.
