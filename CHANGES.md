# Changelog

AR3 v2, rebuilt from scratch for the Nebius × NVIDIA Global AI Hackathon.

## 2026-10-26

- New public repo with the MIT license and a Python .gitignore
- Virtual environment set up with Python 3.14 (not committed)
- Starter files: CHANGES.md and .env.example

## 2026-10-27

- requirements.txt with the 5 direct dependencies, pinned; fresh-venv install test passes
- FEEDBACK.md with 7 entries on Token Factory and Nemotron and Nebius X Nvidia course on Agentic AI
- README stub: status, problem, planned design, setup

## 2026-10-28

- schemas.py: enums, FailedPayment and Decision with Pydantic validation
- tests/test_schemas.py: 5 tests (negative/zero amount, "CASH", confidence 1.7 rejected); all pass
- smoke_test.py: live Nemotron call via Token Factory returns valid JSON; found exact model IDs; enable_thinking on vs off compared
- README: status updated; first finding (reasoning on vs off) added

## 2026-10-29

- rules.py: rule table for known card and UPI error codes, with different actions for live checkout and recurring payments; unknown codes go to Nemotron
- tests/test_rules.py: 14 tests (5 codes × 2 channels, unknown code, per-method codes, waits, normalisation); all pass
- config.py: model IDs, thinking settings and the 0.7 confidence threshold in one place
- llm.py: two-tier Nemotron diagnosis (Nano fast tier, then Ultra if the answer is invalid or below 0.7 confidence, then human review); every failure falls back safely
- tests/test_llm.py: 9 tests with a fake model (escalation, timeouts, invented action REROUTE_TO_CARD rejected, confidence 1.7 rejected); all pass
- live_check.py: real Nemotron run; vague UPI U30 now goes fast (unsure, 0.30) → Ultra (unsure, 0.35) → human review, instead of N1's confident "hard decline"
- policy.py: 8 independent safety checks that can override any decision, from rules or Nemotron; every override is recorded; 10 tests, all pass
- engine.py: the full flow (rules → Nemotron → safety checks → retry details), with idempotency keys, alternate-acquirer choice and a rules-only mode for the evaluation baseline; 5 end-to-end tests, all pass (43 total)

## 2026-10-30 (afternoon)
- make_testset.py: first labelled test set, 69 failed payments (30 known codes x both channels, 39 messy hand-written errors)
- evaluate.py: same cases for every policy (retry-everything, rules-only, full AR3), counts unsafe actions, compares Nemotron tiers (--tiers), saves results/eval.md and results/full_decisions.json
- First run: AR3 94% correct vs 51% rules-only and 35% retry-everything; 0 unsafe vs 22

## 2026-10-30 (evening)
- Test set grown from 69 to 150 cases (30 known codes, 120 messy; 55 UPI, 51 card, 14 netbanking).
- Eval v1: 87% correct, 0 unsafe. All 20 errors were over-cautious stops: the prompt lacked the action table.
- Prompt v2: added the action table and "generic declines are vague". 97%, but 1 unsafe: a misdiagnosis slipped past a check that trusts the model's category.
- Added two checks that read the error text itself (risk words, dead-card words). 98%, 0 unsafe, 45 tests.
- Note: the guards were written after seeing failures on this test set; a held-out set is planned for v2.1.
- policy.py now has 10 safety checks (added risk_words_never_retried and dead_words_never_retried)
- Tiers on 120 messy cases: Nano (reasoning off) 97%, Nano (reasoning on) 96%, Ultra 94%; Ultra was ~2x slower with more tokens, so it stays an escalation-only tier (1% of decisions)
- Windows Smart App Control blocks pytest.exe; run tests with `python -m pytest`

## 2026-11-11

- paypal_client.py: PayPal Orders API v2 sandbox client (OAuth token, create order, capture, and error bodies turned into one PayPalError with PayPal's issue code); paypal_check.py runs one live sandbox round trip
- .env.example: PAYPAL_CLIENT_ID and PAYPAL_CLIENT_SECRET, empty
- PayPal as a fourth payment method: Method.PAYPAL in schemas, and 17 PayPal error codes in the rule table (declines, risk, already captured, merchant account problems, PayPal 5xx)
- paypal_adapter.py: one failed PayPal call becomes one FailedPayment, with USD converted at the config rate so the rupee thresholds still apply
- actions.py: approve-then-act, so AR3 only recommends and a person approves before anything runs; retries carry a PayPal-Request-Id built from the decision's idempotency key, so PayPal itself refuses a second capture
- llm.py: second Nemotron read for uncertainty. When the reasoning-off and reasoning-on reads disagree on the cause, the case counts as uncertain whatever confidence the model printed
- llm.py: the model now diagnoses (category, reason, confidence) and the code picks the action from a fixed table, so a model answer can no longer contradict its own diagnosis
- paypal_eval.py: 31 PayPal failures that no rule covers, labelled before any model run. Two full runs: 97% and 94% correct, 0 unsafe. The first run before the fixes was 77-81%, also 0 unsafe
- PayPal tab in the demo; it runs a real sandbox failure and the simulated ones side by side

## 2026-11-12

- llm.py: the model now answers "could a later retry work with nobody opening an app or a bank page?" instead of "must the customer act?". Recurring customer-action cases retry later when the answer is yes and stop when it is no
- 150-case set: 99% correct, 0 unsafe, 11% of payments handed to a person (up from 98%)
- app.py Batch tab: AG Grid recovery queue instead of the plain HTML table, with rows coloured by action, wrapped reasons, sortable and filterable columns, 20 rows a page and an editable Status (New, Approved, Done, Rejected) kept for the session; the old table stays as an unused html_table()
- app.py: PayPal return page and a Pay Now button, so a sandbox checkout can be approved and captured from the browser
- ar3_mcp.py: AR3 as an MCP server over stdio, with one tool decide_failed_payment that returns the decision plus an agent_instruction sentence; docs/mcp.md shows the Claude Desktop config
- Deployed on Render; the PayPal return URL falls back to the Render site, then to localhost
- New app design: Inter font, a card per step in the PayPal tab, a progress bar, and an AR3 tab icon
- requirements.txt: streamlit-aggrid 1.2.1 and mcp 1.30.0, both pinned
- Tests: 74, all pass

## 2026-11-17 (branch `isoquant`)

- config.py: provider switch. `AR3_PROVIDER=isoquant` in `.env` moves every model call to Isoquant; unset means Nebius. Model IDs and the reasoning on/off setting can be set per provider
- llm.py: `thinking_extra()` for each provider's way of switching reasoning, and `ask_full()` returning the text, token usage and seconds
- evaluate.py `--label NAME`: saves `results/eval_NAME.md` and `results/decisions_NAME.json` with tokens and time per model call
- compare.py: side-by-side table of runs plus every decision that changed between them; `--prices prices.json` adds cost
- reasoning_probe.py: about 20 small calls to find which reasoning setting a provider honours
- Ran the 150-case set twice each on: Nemotron on Nebius, open-model-F + an open-weight tie-breaker ("open-model-T") on Isoquant, and the same two models on Nebius. Same models: 149-150 of 150 decisions identical across providers, 0 unsafe everywhere, Isoquant about 3x faster and about 3.5-4x cheaper
- README: same-model results at the top; removed the outreach paragraph; the PayPal set is no longer called held-out
- Prompt, rules, safety checks and decision code unchanged. Tests: 74, all pass

## 2026-12-12 (v3, security hardening)

Fixes every finding from two independent code reviews. See SECURITY.md.

- ledger.py: SQLite ledger for attempts, retry keys, approvals, scheduled jobs, usage and a hash-chained audit log
- decline_codes.py: Visa categories and reattempt limits, Mastercard Merchant Advice Codes and attempt budgets, NPCI UPI AutoPay 1 + 3 off-peak, multilingual whole-word phrase matching
- policy.py: new checks (retry needs two agreeing reads, network rules and budgets, never retry duplicates or pending payments); versioned
- llm.py: payment data fenced as untrusted, strict reply parsing with size cap, typed provider errors, metrics
- engine.py: server-side attempt counting, eligible acquirers only, signed and versioned decisions, every decision audited
- actions.py: approvals bound to the plan hash with expiry and allow-list, kill switch, order re-checked before capture, timeouts reconciled, scheduled retries queued; worker.py runs them
- paypal_client.py: order id and amount validation, unknown-outcome handling, sandbox-only approve links
- schemas.py: length, character and range limits; safe ids; network and advice-code fields
- app.py: real-call caps per session, IP and day; order caps; escaping; return-page token validated; uploads capped; error details hidden
- api.py: FastAPI decisions API with API keys, rate limits, body cap, merchant isolation, /v1/verify
- ar3_mcp.py: input validation with safe refusals; attempts counted by the ledger
- evaluate.py: --model-only baseline (the model alone, no rules or checks)
- CI: pytest, pip-audit and a secret scan on every push
- Model names removed from public docs and results; prices.json keeps only Nemotron
- Independent review, round 2 (11 findings, all fixed): retry-cap bypass by repeating an attempt number; advice codes lost on repeats; hidden characters and look-alike letters; MCP payment mix-ups; single-use approvals; per-card network budgets (card_ref); read timeouts and 5xx on capture reconciled; UPI off-peak applied in policy; kill switch read on every write; stuck jobs swept to review; keyed audit chain with exportable head; atomic daily caps; chunked bodies refused; demo runs isolated
- Tests: 74 → 141

## 2026-12-20 (v3.1)

- Safety check `dead_words_never_retried` now also stops a recurring retry when the error says the customer's details are wrong (wrong PIN, wrong UPI ID, CVV failure, card not activated, authentication required...). The customer isn't there to fix them; notify them instead. Live checkout still asks the customer. Still 17 checks.
- Every decision now lists all 17 safety checks with what each did: passed, not relevant, or changed the decision (`checks`), for the UI's safety row and the audit log.
- Replaying held-out run 1's decisions through the new policy: unsafe 3 → 0, correct 81% → 86%, no decision made worse. This set was used to find the fix, so it is not a held-out result; a fresh held-out set (v2) is needed for that.
- Tests: 143 → 147

## 2026-12-21 (v3.2)

- Trace ID: every decision gets a random `trace_id`; the approval, execution, scheduled run and unknown-outcome events carry it. `GET /v1/trace/{id}` (API key, own merchant only) and `GET /v1/demo/trace/{id}` (demo decisions only) return the whole timeline.
- Data minimisation: the audit log no longer stores the free-text error description (it can hold names, phone numbers or UPI IDs); codes and the decision are kept.
- CORS: optional https-only pattern `AR3_CORS_ORIGIN_REGEX` for changing addresses such as Lovable previews.
- Tests: 147 → 151

## 2026-12-24 (v3.3)

- Demo batch: `GET /v1/demo/batch/sample` (12 realistic failures: cards, UPI, PayPal, fraud, duplicate, prompt injection) and `POST /v1/demo/batch` (up to 15 payments; one money summary: at risk, safe to retry, ask customer, stopped, to a person). Counts as one demo request; at most 5 unknown rows use the AI.
- Tests: 151 → 153
