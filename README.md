# AR3 for PayPal

**PayPal tells you what failed. AR3 decides what to do about it, safely, for merchants and for AI agents, and acts only after a person approves.**

AR3 (**A**ssess, then **R**etry, **R**eroute or **R**efuse) is an open-source decision layer for failed payments. When a PayPal capture fails, it diagnoses why, picks one of five safe next steps with a reason, and, once a named person approves, carries it out through the PayPal Orders API with a `PayPal-Request-Id`, so a repeated retry returns the first result instead of capturing again (PayPal keeps the key for 6 hours). Known error codes go to a rule table. Unclear ones go to NVIDIA Nemotron on Nebius Token Factory, read twice. Independent safety checks have the final say.

[Live demo](https://ar3-paypal.onrender.com/) · [Video](https://youtu.be/xibzvzKGmOY) · [Held-out results](#held-out-test-286-cases-ar3-never-saw) · [PayPal results](#paypal-results) · [How it decides](#how-ar3-decides) · [Run it](#run-it) · [MCP tool](docs/mcp.md)

![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue) ![PayPal Orders API v2](https://img.shields.io/badge/PayPal-Orders%20API%20v2-003087) ![NVIDIA Nemotron](https://img.shields.io/badge/NVIDIA-Nemotron-76B900) ![Nebius Token Factory](https://img.shields.io/badge/Nebius-Token%20Factory-black) ![Tests](https://img.shields.io/badge/tests-74%20passing-brightgreen) ![License: MIT](https://img.shields.io/badge/license-MIT-lightgrey)

> **In simple words:** when an online payment fails, someone has to decide whether to try again, ask the customer to pay another way, or stop. Guess wrong and you either lose a sale or charge someone twice. AR3 makes that call with a reason for each payment, sends the unclear ones to a person, and never moves money without a person's approval.

## At a glance

| | |
| --- | --- |
| **99%** correct on 150 labelled failures | vs 33% for retrying everything, with **0 unsafe** retries vs 50 |
| **83-85%** correct on 286 held-out cases | built from real public error codes AR3 never saw ([details](#held-out-test-286-cases-ar3-never-saw)) |
| **0 unsafe** on 31 PayPal failures no rule covers | 94-97% correct after two design fixes; 77-81% on the first run |
| **Same decisions on two clouds** | Nebius vs Isoquant changed no more decisions than rerunning one of them; Isoquant about 3.4x cheaper |
| **74 tests**, no API keys needed | the model and PayPal are faked in tests |

## Try it in 60 seconds

1. **Open the [live demo](https://ar3-paypal.onrender.com/)** (free hosting: the first load after a quiet spell can take about 30 seconds), or watch the [video](https://youtu.be/xibzvzKGmOY).
2. **Run the tests with no keys:**
   ```bash
   git clone -b isoquant https://github.com/punar4/ar3.git && cd ar3
   python -m pip install -r requirements.txt && python -m pytest -q
   ```
3. **Read the evidence:** [held-out results](#held-out-test-286-cases-ar3-never-saw), [the two-provider comparison](#same-models-two-providers-nebius-vs-isoquant) and [PayPal results](#paypal-results), with every run saved in `results/`.

---

## Same models, two providers (Nebius vs Isoquant)

AR3's 150 labelled UPI and card failures, run twice on each provider with the same two models: DeepSeek V4.1 Flash 1017 (read twice, reasoning off then high) and GLM-5.3-Flash as tie-breaker. Prompt, rules, safety checks and decision code were unchanged.

| | Nebius Token Factory | Isoquant |
| --- | --- | --- |
| Correct decisions | 97.3%, 97.3% | 98.0%, 97.3% |
| Unsafe actions | 0, 0 | 0, 0 |
| Sent to a person | 13%, 13% | 13%, 13% |
| Decisions that flipped between a provider's own two runs | 0 of 150 | 1 of 150 |
| Time per model call, p50 | 1.35 s, 1.37 s | 0.41 s, 0.48 s |
| Time per messy case, p50 | 2.8 s, 2.8 s | 0.9 s, 1.0 s |
| Time per messy case, p95 | 4.9 s, 5.2 s | 2.2 s, 2.7 s |
| Output tokens | 23,746 / 22,064 | 22,310 / 21,836 |
| Cost per 1,000 payments | $0.275, $0.231 | $0.071, $0.067 |

- **The decisions did not shift.** Isoquant's second run matched Nebius on all 150 decisions. Its first run differed on one case (`tc_116`, a velocity-check failure: stop vs send to a person), the same case that flipped between Isoquant's own two runs.
- **About 3x faster and about 3.5-4x cheaper on Isoquant.** Output tokens are nearly the same on both, so the speed gap is serving, not shorter answers. Both providers cached most input tokens, so the cost gap is price.
- **Limits:** 150 author-written cases, two runs each, one workload, one night (16-17 Nov 2026), measured from India. Isoquant's model is labelled "Fast" and may not be the identical build to the one on Nebius.

Full tables and every changed decision: [`results/compare_same_model.md`](results/compare_same_model.md). The original Nemotron setup against Isoquant (different models): [`results/compare.md`](results/compare.md). To rerun: set the provider in `.env` (see `config.py`), then `python evaluate.py --label NAME` and `python compare.py`.

---

## Held-out test: 286 cases AR3 never saw

The 150-case set above was used to improve AR3, so it isn't a fair exam. This one is: 286 failed payments built from 157 real, public error codes (Stripe decline codes, Visa and Mastercard network codes, Braintree, NPCI UPI, Razorpay, PhonePe and PayPal Orders), none of them in the 150-case set, the PayPal set or AR3's rule table. Labels were written before any model run and not changed after. The codes are real; the payments are not. The set is deliberately hard: 29 cases carry only Stripe's generic "Your card was declined." message, many are bare network codes like `57` or `9G`, and 25 are duplicates, payments still pending, or issuer "stop" instructions, where any retry counts as unsafe.

Same models and settings as above, two runs on each provider (11-12 Dec 2026):

| | Retry everything | Rules only | AR3 on Nebius | AR3 on Isoquant |
| --- | --- | --- | --- | --- |
| Correct decisions | 17% | 20% | 84.6%, 84.3% | 83.2%, 83.2% |
| Unsafe actions | 129 | 0 | 6, 9 | 5, 4 |
| Sent to a person | 0% | 100% | 27%, 27% | 27%, 30% |
| Decisions that changed between the provider's own two runs | | | 26 of 286 | 27 of 286 |
| Time per model call, p50 | | | 1.25 s, 1.14 s | 0.90 s, 1.01 s |
| Time per messy case, p95 | | | 8.2 s, 6.9 s | 5.0 s, 5.3 s |
| Cost per 1,000 payments | | | $0.383, $0.378 | $0.112, $0.111 |

What it shows:

- **83-85% on unseen cases, against 97-99% on the set AR3 was tuned on.** That gap is the honest measure of how well the design generalises.
- **Most misses are safe ones.** The common miss is sending a payment to a person when a firmer action was right, mostly on the generic Stripe message and bare network codes. That costs recovery, not money.
- **Every unsafe action is the same gap:** a retry on a duplicate (Braintree `2016`, Visa `94`) or on a payment whose outcome isn't final yet (pending, "deemed", order already in progress). Almost all came from the tie-breaker model, on both providers. A retry there could charge a customer twice. The fix is a rule that never retries these, whatever the model says.
- **About 9% of decisions change between identical runs** at temperature 0, on either provider, almost all between a firm action and "send to a person". Borderline cases are genuinely borderline for these models.
- **Switching provider changed no more decisions than rerunning on the same provider.** Nebius and Isoquant differed on 25-33 of 286 decisions, while each differed from itself on 26-27. Isoquant was about 1.2x faster per call on this set (about 3x on the 150) and about 3.4x cheaper.
- **Limits:** labels written by the author from the providers' docs; two runs each; one workload; measured from India. Isoquant's two run files still say "AR3 with Nemotron" in their table heading, an old label fixed after those runs; the models used were DeepSeek and GLM.

Full tables and every changed decision: [`results/compare_heldout.md`](results/compare_heldout.md). Each run's misses: `results/eval_heldout_*.md`. The cases and where each code comes from: [`data/heldout_cases.json`](data/heldout_cases.json), built by `make_heldout.py`.

---

## AR3 for PayPal

### The problem

A failed PayPal capture comes back as an error like `INSTRUMENT_DECLINED`, `TRANSACTION_REFUSED` or a 500. PayPal reports what failed; the merchant, or more and more an AI shopping agent acting for a customer, still has to decide what to do next. Retry now? Ask the buyer to pick another way to pay? Never retry? Get it wrong and you either lose a sale that a safe retry would have saved, or you retry something you should not: a refused or suspected-fraud payment, an order that is already captured, or the same capture twice.

**Who it's for:** merchants using PayPal checkout (the Orders API), and builders of AI agents that pay on a customer's behalf and need a safe answer to "my payment failed, what now?"

### What happens in the demo (PayPal sandbox, live)

1. **Create** a real sandbox order (`POST /v2/checkout/orders`). Optionally approve it as the sandbox buyer.
2. **Fail** the capture on purpose with PayPal's negative testing (`PayPal-Mock-Response`): server error, declined instrument, refused transaction, already captured, buyer action required. Three further PayPal-style errors are simulated to show Nemotron's part.
3. **Decide.** AR3 diagnoses the failure and shows the action, the reason, who decided (rule table or Nemotron) and every safety check it passed.
4. **Approve and act.** Nothing happens until a named person approves. Then AR3 retries the capture with `PayPal-Request-Id: <order>:attempt-N`, or sends the buyer back to PayPal, or stops. Send the same retry again, and PayPal replays the first capture instead of making a second one: **Captures on this order: 1**, and no error.

### PayPal APIs used, and where

| PayPal API | What AR3 uses it for | Where |
| --- | --- | --- |
| OAuth 2.0 client credentials (`/v1/oauth2/token`) | Access token, cached until it expires | `paypal_client.py` → `get_token()` |
| Create order (`POST /v2/checkout/orders`) | The sandbox order, with Pay Now and a return page | `paypal_client.py` → `create_order()` |
| Capture order (`POST /v2/checkout/orders/{id}/capture`) | The failing capture, and the approved retry | `paypal_client.py` → `capture_order()`; `actions.py` → `execute()` |
| Show order details (`GET /v2/checkout/orders/{id}`) | Order status, and counting captures after the retry | `paypal_client.py` → `get_order()` |
| `PayPal-Request-Id` header | Idempotent retries: the same key can't capture twice | `engine.py` (key), `actions.py` (sent) |
| `PayPal-Mock-Response` header | Real sandbox failures on demand (negative testing) | `paypal_client.py` → `_call()` |
| PayPal error responses (`name`, `issue`, `description`, `debug_id`) | Turned into AR3's input | `paypal_adapter.py` → `from_paypal_error()` |

### The AI part

- **Rules first.** 17 PayPal error cases are decided by the rule table, instantly and for free.
- **Nemotron for the rest.** Unknown or vague errors go to Nemotron Nano, read **twice** (reasoning off, then on). If the two reads agree on the cause, AR3 uses it. If they disagree, Nemotron Ultra must pick one of the two; if it can't, a person decides.
- **The model diagnoses, code decides.** The model names the cause and answers one question: could a later retry work without anyone acting? AR3's code turns that into the action. The model can't pick an action that contradicts the table.
- **Safety checks** can overrule any decision, and every override is shown.

Why read twice: a model's confidence is not evidence. In testing, Nemotron called a bare HTTP 403 "fraud" with 0.9 confidence. Agreement between two independent reads is a measured signal; self-reported confidence is not.

### For AI agents (MCP)

`ar3_mcp.py` runs AR3 as a Model Context Protocol server with one tool, `decide_failed_payment`. An agent calls it before retrying a failed payment and gets the decision plus one plain instruction, such as "Do not retry this payment." or "Retry once now with the same PayPal-Request-Id: ...". `agent_demo.py` shows it with a scripted MCP client standing in for a shopping agent: `python agent_demo.py`. Setup for an MCP host such as Claude Desktop: [docs/mcp.md](docs/mcp.md).

### PayPal results

31 PayPal failures that are **not** in the rule table. Labels were written before any model run. Two full runs:

| | Retry everything once | Rules only | **AR3 with Nemotron** |
| --- | --- | --- | --- |
| Correct decisions | 8 of 31 | 5 of 31 | **97% (run 1), 94% (run 2)** |
| Unsafe actions | 11 | 0 | **0 in both runs** |
| Sent to a person | 0% | 100% | 16% |

**How it got there, honestly.** The first held-out run scored 77-81%, with 0 unsafe. The misses showed two general weaknesses, not missing codes: the model's confidence was not a reliable signal, and it sometimes chose an action that contradicted its own diagnosis. The fixes were general design changes (the second read, and code choosing the action), not new rules or keywords: 90%, then 94%, then the numbers above. Because the set was viewed while fixing, treat these as after-the-fact numbers on a small set, not a fresh held-out score. Every run is saved in `results/`.

**The cost:** the second read makes each model case slower (median 3-5 s) and sends more cases to a person (16%).

### What's real and what's simulated (PayPal)

| Real | Simulated |
| --- | --- |
| PayPal sandbox orders, OAuth, captures and order lookups | Three of the eight demo failures (PayPal can't produce them on demand) |
| PayPal's own error responses via negative testing | The 31 eval cases are written by the author, PayPal-style |
| `PayPal-Request-Id` idempotency, checked by counting captures | Sandbox money, not real money |
| Live Nemotron calls on Nebius Token Factory | |

### Known limitations (PayPal)

- **Orders API only.** PayPal Subscriptions already retries failed subscription payments on its own schedule; AR3 covers Orders API captures and does not replace that.
- **Scheduled retries are recorded, not run.** "Retry later" produces a plan with a time; there is no background job that fires it.
- **Small, author-written eval.** 31 PayPal cases; the fixes were general but the set was viewed. 1-2 cases still get the wrong action; none unsafe.
- **Sandbox only.** Not run on live PayPal traffic or real merchant data.
- **USD to INR is approximate** (a fixed rate) where AR3's rupee thresholds apply.
- **Approval is a typed name**, not real authentication.

### What changed since Oct 1

AR3 began in October 2026 as a UPI and card decision engine (Razorpay AI Buildathon, then the Nebius × NVIDIA hackathon; that version stays on `main`). New for this hackathon, on the `paypal` branch:

- PayPal Orders API v2 integration: sandbox orders, captures, negative testing, return page
- Human-approved actions: AR3 can now act, but only after a named person approves (`actions.py`)
- Idempotent retries with `PayPal-Request-Id`, shown live by counting captures
- PayPal error codes in the rule table, and a PayPal adapter
- The second read, and "the model diagnoses, code decides"
- A 31-case PayPal evaluation, labelled before any model run (`paypal_eval.py`)
- AI-agent access through MCP (`ar3_mcp.py`)
- An AG Grid recovery queue in the Batch tab; hosting on Render
- Tests: 45 → 74

---

# The engine underneath (UPI and card)

The sections below describe the decision engine on the 150-case UPI and card set it was built on. Numbers are from the latest run (Nov 12, 2026, with the second read).

## Results

On 150 labelled failed payments (30 known codes, 120 messy errors; 55 UPI, 51 card, 14 netbanking among the messy ones), every policy saw the same cases:

| | Retry everything once | AR3, rules only | **AR3 with Nemotron** |
| --- | --- | --- | --- |
| Correct decisions, all cases | 33% | 31% | **99%** |
| Correct decisions, messy cases | 32% | 13% | **98%** |
| Unsafe actions (retrying fraud, dead cards, or past the cap) | 50 | 0 | **0** |
| Sent to a human | 0% | 80% | **11%** |

**What Nemotron adds:** on the 120 messy errors, rules alone can only hand 80% of cases to a human. With Nemotron, AR3 decides 98% of them correctly and still sends the genuinely unclear ones (like UPI U30 "debit failed") to review. Diagnosis accuracy on messy cases is 97%; always guessing the most common category would score 22%.

**Who decided:** rule table 20%, Nemotron Nano 65%, Nemotron Ultra 3%, no confident answer (sent to a human) 11%. Median time per messy case: 3.6 s (each model case is read twice).

**Nemotron tiers on the 120 messy cases** (October, one read per tier, same prompt):

| | Nano, reasoning off | Nano, reasoning on | Ultra, reasoning on |
| --- | --- | --- | --- |
| Diagnosis accuracy | 97% | 96% | 94% |
| Invalid replies | 0 | 0 | 0 |
| Median time | 1.0 s | 2.2 s | 1.7 s |
| Median tokens | 1,108 | 1,308 | 1,360 |

On this task the bigger model did not buy accuracy: the gap is within run-to-run noise, the prompt was developed through the fast tier, and sorting an error into six categories is classification, not deep reasoning. That is why AR3 uses Nano first and calls Ultra only when Nano is unsure.

Rerun every number above with one command: `python evaluate.py --tiers`

### How the score got there

Every step was found by measuring, not guessing. All runs are saved in `results/`.

| Run | Correct | Unsafe | What changed |
| --- | --- | --- | --- |
| 1 | 87% | 0 | Baseline prompt. All 20 errors were over-cautious stops: the model diagnosed correctly but didn't know which action each category gets. |
| 2 | 97% | 1 | Added the action table to the prompt, and "generic declines are too vague to call". One misdiagnosis slipped past a check that trusts the model's category. |
| 3 | 98% | 0 | Added two safety checks that read the error text itself (risk words, dead-card words), so a wrong diagnosis can't cause a risky retry. Submitted to Nebius × NVIDIA. |
| 4 | 95% | 0 | Nov 12: the second read, and code choosing the action from the model's diagnosis. Seven recurring low-balance and limit cases were stopped instead of retried later. |
| 5 | **99%** | **0** | The model now answers "could a later retry work without anyone acting?" instead of "must the customer act?". |

These fixes were found on the same test set they are measured on, so this is not a held-out score. The [held-out test](#held-out-test-286-cases-ar3-never-saw) scores 83-85%.

**The 2 cases AR3 still gets wrong** (both safe misses):

| Code | Description | Expected | Got |
| --- | --- | --- | --- |
| DAILY_LIMIT | Payer has exceeded daily UPI transaction limit | Retry later | Stop |
| AML_HOLD | Transaction held for compliance review | Stop | Send to a person |

## The problem

When a UPI or card payment fails, gateways already retry. But many failures come back vague, like UPI's U30 "debit failed", and nobody knows *why*. Retrying blindly wastes money and annoys banks and customers. Giving up loses the sale.

**Who it's for:** Indian subscription businesses that collect through UPI AutoPay and cards, often across more than one gateway, and need a consistent, explainable answer to "what do we do with this failed payment?"

## The finding that shaped AR3

Same failed payment (UPI U30, "debit failed"), same model (`nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B`), temperature 0. Only reasoning was switched on or off:

| | Reasoning on | Reasoning off |
| --- | --- | --- |
| Diagnosis | GATEWAY_TEMPORARY | HARD_DECLINE |
| Confidence | 0.85 | 0.95 |
| Time | 14.0 s | 2.5 s |
| Tokens | 405 | 145 |

The faster answer was more confident and probably wrong: "debit failed" is too vague to call a permanent decline. A model's confidence is not evidence, so AR3 never lets the model decide alone. With AR3's prompt, the same payment now goes fast tier (unsure, 0.30) → Ultra (unsure, 0.35) → human review.

## How AR3 decides

```mermaid
flowchart LR
    P[Failed payment] --> R{Known error code?}
    R -- yes --> RT[Rule table]
    R -- no --> F[Nemotron Nano<br/>read 1, reasoning off]
    F -- confident --> F2[Nemotron Nano<br/>read 2, reasoning on]
    F2 -- same cause --> S
    F2 -- different cause --> U[Nemotron Ultra<br/>picks one of the two]
    F -- invalid or unsure --> U
    U -- picks one --> S
    U -- neither, or unsure --> H[Human review]
    RT --> S[Safety checks]
    H --> S
    S --> D[Action + reason<br/>code picks the action]
```

1. **Rules first.** Known codes (insufficient funds, expired card, suspected fraud) are decided instantly, for free, and predictably. The model never sees them.
2. **Nemotron for the messy ones.** Nano reads the error twice, reasoning off then on. If both reads name the same cause, AR3 uses it. If they disagree, or Nano is invalid or below 0.7 confidence, Ultra decides between the candidates; if it can't, a person does. The model names the cause; AR3's code picks the action from a fixed table.
3. **Safety checks have the final say.** Every decision, from rules or the model, passes independent checks that can override it. Every override is recorded.
4. **Recommend first, act only with approval.** The output is one of five actions with a reason. For PayPal, AR3 can carry it out, but only after a named person approves.

The five actions: retry through another acquirer, retry later, ask the customer, stop, or send to a human. There is deliberately no "switch the customer's payment method" action: a merchant can't do that silently.

## Which model does what

| Decided by | Model | Used when | Where |
| --- | --- | --- | --- |
| Rule table | none | Known error code | `rules.py` |
| Nemotron Nano | `nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B`, read twice (reasoning off, then on) | Unknown code | `llm.py` → `diagnose()` |
| Nemotron Ultra | `nvidia/Nemotron-3-Ultra-550b-a55b`, reasoning on | Nano's two reads disagree, or Nano is invalid or below 0.7 | `llm.py` → `diagnose()` |
| Fallback | none | Both tiers invalid or unsure | `llm.py` → `diagnose()` |

All model calls go through Nebius Token Factory's OpenAI-compatible API (`https://api.tokenfactory.nebius.com/v1/`). Model IDs and thresholds live in `config.py`.

## Safety checks

| Check | Prevents |
| --- | --- |
| Low confidence | Acting on an unsure answer → human review |
| Risk is never retried | Retrying or prompting on possible fraud → stop |
| Risk words in the error text | The same, even if the model misdiagnosed the category ("fraud", "compliance", "velocity"...) |
| Hard declines are never retried | Retrying a dead card → stop |
| Dead-card words in the error text | The same, even if the model misdiagnosed ("expired", "account closed", "not permitted"...) |
| Alternate acquirer only for gateway glitches at checkout | Instant retries where they can't help |
| Scheduled retries only for recurring payments | Making a waiting customer wait days |
| Prompt only when the customer is present | Prompting someone who isn't there |
| Retry cap | Retry loops (attempt 3 or later → stop) |
| Minimum wait | Hammering the bank (15 min; 30 min above ₹50,000) |

The checks are independent: every check runs on every decision, so two problems on one payment are both caught. Two layers on purpose: some checks trust the diagnosis, others read the raw error text, so one wrong diagnosis can't cause an unsafe retry. Retries also get an idempotency key (payment id + next attempt number) so a duplicated retry can't charge twice.

## Why the numbers are worth believing

- **Same cases for every policy.** Each column of the results table ran on the identical test set.
- **A baseline ladder, not a single score.** Retry-everything, rules-only and full AR3 show what each layer adds.
- **Unsafe actions are counted, not just accuracy.** A policy that recovers more by retrying fraud would show up here.
- **Failures are listed,** and so are the earlier, worse runs.
- **Reproducible.** `python evaluate.py --tiers` regenerates every number.

## What's real and what's simulated

| Real | Simulated |
| --- | --- |
| Public card and UPI error codes in the rule table | The failed payments in the test set |
| Live Nemotron calls through Nebius Token Factory | Acquirer names (placeholders) |
| The rules, safety checks and engine (74 tests) | |

## What AR3 does not claim

- It has not been run on real merchant data.
- It does not message customers. It moves money only in the PayPal sandbox, and only after a named person approves.
- It is not a payment router. Routing tools decide where a payment goes; AR3 decides what to do after it fails, and when not to retry.

## Known limitations

- **Synthetic test data.** The 150-case set was written by the author, and the prompt and keyword checks were improved using it. The separate 286-case [held-out test](#held-out-test-286-cases-ar3-never-saw) uses real public error codes but still synthetic payments. Neither is production accuracy.
- **Runs vary.** Even at temperature 0, one or two of the 150 cases can flip between runs, and about 9% of the harder held-out cases do.
- **Duplicates and pending payments can still be retried** when the tie-breaker misreads them (4-9 times in 286 on the held-out set). A hard never-retry rule for these is the next fix.
- **Many merchants don't choose the acquirer.** On a single gateway, the gateway picks the acquirer, so "retry through another acquirer" is a recommendation to pass to the gateway or a payment orchestrator.
- **The model's confidence is self-reported.** AR3 escalates and checks it rather than trusting it; calibrating it against real outcomes is future work.

## How AR3 differs from existing tools

Parts of this problem are already handled well: Stripe returns decline and advice codes and offers Smart Retries; Razorpay Optimizer routes payments across gateways; Juspay's open-source Hyperswitch offers smart routing and auto-retries. AR3 is a different layer that works alongside them:

- **UPI-first diagnosis.** Vague codes with free-text errors are where Nemotron does real work.
- **Gateway-agnostic.** One consistent decision layer across several gateways.
- **Safety-first and explainable.** A reason on every decision, independent checks, human review when unsure.
- **Open-source and small.** Readable in an afternoon, easy to adapt.

## Security and privacy

| Guardrail | How |
| --- | --- |
| Sandbox only | The PayPal client is fixed to `api-m.sandbox.paypal.com`; no live endpoint exists in the code |
| A person approves every action | `actions.execute()` refuses to run without a named approver; "stop" and "send to a person" make no PayPal call at all |
| No double capture | A capture retry is refused without a `PayPal-Request-Id`, so repeating it returns the first result instead of charging again |
| Retry cap | No retries from attempt 3 onwards, whatever the model says |
| The model can't pick the action | It returns a diagnosis; code turns that into the action, then 10 independent safety checks can overrule it |
| Credit protection on the public demo | At most 100 model calls a day across all visitors, and 50 rows per batch upload |
| Output escaping | Error codes and model text are HTML-escaped before display |
| Secrets | Read from `.env` (git-ignored) or the host's secret settings, never committed |

Known gaps: approval is a typed name, not real authentication; the daily cap resets when the app restarts; there is no per-visitor rate limit yet.

## Run it

Requires Python 3.12 or later.

```bash
git clone https://github.com/punar4/ar3.git
cd ar3
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Mac/Linux
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and add your Nebius Token Factory API key. For the PayPal tab, also add `PAYPAL_CLIENT_ID` and `PAYPAL_CLIENT_SECRET` from a PayPal **sandbox** app (developer.paypal.com → Apps & Credentials, Sandbox). To approve orders as a buyer, create a US sandbox personal account under Testing tools → Sandbox accounts. Then:

| Command | What it does |
| --- | --- |
| `python -m pytest` | Runs all 74 tests (no API keys needed; the model and PayPal are faked) |
| `python paypal_check.py` | Creates a sandbox order and forces seven real PayPal failures |
| `python paypal_eval.py --runs 2` | The 31-case PayPal evaluation |
| `python ar3_mcp.py` | Starts AR3 as an MCP server (see docs/mcp.md) |
| `python agent_demo.py` | A scripted MCP client asks AR3 about three failed PayPal payments |
| `python smoke_test.py` | Lists the Nemotron models and makes one live call |
| `python live_check.py` | Runs the full two-tier diagnosis on two real payments |
| `python make_testset.py` | Rebuilds the 150-case test set |
| `python evaluate.py --tiers` | Regenerates the results tables |
| `python make_heldout.py` | Rebuilds the 286-case held-out set from public error codes |
| `python evaluate.py --cases data/heldout_cases.json --label NAME` | Runs the held-out set and saves it under a name |
| `python compare.py results/decisions_A.json results/decisions_B.json --prices prices.json` | Compares saved runs: accuracy, safety, speed, cost, changed decisions |
| `python reasoning_probe.py` | Finds which reasoning on/off setting a provider honours |
| `python paypal_collect.py` | Forces 39 PayPal capture errors in the sandbox and saves PayPal's responses |
| `python -m streamlit run app.py` | Starts the demo locally |

## Input format

One failed payment per row, as CSV or JSON (the demo's Batch tab has a template):

| Field | Required | Example |
| --- | --- | --- |
| `payment_id` | yes | `pay_001` |
| `amount_paise` | yes | `49900` (₹499.00) |
| `method` | yes | `UPI`, `CARD`, `NETBANKING` or `PAYPAL` |
| `channel` | yes | `LIVE_CHECKOUT` or `RECURRING` |
| `error_code` | yes | `U30` |
| `error_description` | no | `debit failed` |
| `error_source`, `error_step`, `error_reason` | no | gateway webhook fields |
| `attempt_number` | no | `1` |
| `acquirer` | no | `ACQ_A` |

## Repo layout

| File | What it does |
| --- | --- |
| `schemas.py` | Data shapes for a failed payment and a decision, validated with Pydantic |
| `rules.py` | Rule table for known card, UPI and PayPal codes |
| `llm.py` | Nemotron diagnosis: two reads, Ultra as tie-breaker, safe fallback |
| `paypal_client.py` | PayPal Orders API v2 client (sandbox) |
| `paypal_adapter.py` | Turns a PayPal error into AR3's input |
| `actions.py` | Plans an action; carries it out only with a named approver |
| `ar3_mcp.py` | AR3 as an MCP tool for AI agents |
| `agent_demo.py` | A scripted MCP client calling that tool |
| `paypal_eval.py` | The 31-case PayPal evaluation |
| `policy.py` | Independent safety checks |
| `engine.py` | The full flow: rules → Nemotron → safety checks |
| `config.py` | Model IDs, thresholds and limits |
| `make_testset.py` | Builds the 150 labelled test payments |
| `evaluate.py` | The evaluation behind the results tables (`--cases`, `--label`) |
| `make_heldout.py` | Builds the held-out set from real public error codes |
| `compare.py` | Side-by-side comparison of saved runs |
| `reasoning_probe.py` | Tests a provider's reasoning on/off settings |
| `paypal_collect.py` | Collects real PayPal sandbox error responses |
| `prices.json` | Per-million-token prices used for cost |
| `data/` | The 150-case set and the 286-case held-out set |
| `app.py` | The Streamlit demo (PayPal, one payment, batch queue, evaluation) |
| `results/` | Evaluation output, including earlier runs |
| `tests/` | 74 tests |
| `FEEDBACK.md` | Feedback on Nebius Token Factory and Nemotron |
| `CHANGES.md` | Day-by-day build log |

## What's next

- Never retry duplicates or payments still pending, whatever the model says (the held-out set's only unsafe actions)
- Real outcome data from merchants (the held-out set uses real public codes, not real payments)
- Measure how well Nemotron's confidence matches its accuracy, and set thresholds from data
- An API endpoint that accepts gateway "payment failed" webhooks
- An outage detector that pauses retries to a failing bank

## Built with

PayPal Orders API v2 (sandbox) · NVIDIA Nemotron on Nebius Token Factory · DeepSeek V4.1 Flash and GLM-5.3-Flash on Nebius and Isoquant (comparison runs) · Python · Pydantic · Streamlit · AG Grid (streamlit-aggrid) · MCP (Python SDK) · Render · httpx · pytest

## Credits and disclosures

Error codes in the held-out set come from public documentation by Stripe, Braintree, NPCI (via PSP docs), Razorpay, PhonePe and PayPal; each case records its source. AR3 is not affiliated with any of them, or with Nebius or Isoquant.

AI coding assistants helped write parts of this code. Every design decision, label and result was reviewed by me, and I can explain any part of it.

## License

MIT

---

Built by **Punarnava** · AR3: Assess, then Retry, Reroute or Refuse