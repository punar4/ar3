Provider: nebius | fast: nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B | ultra: nvidia/Nemotron-3-Ultra-550b-a55b | cases: data/heldout_cases.json | 2026-12-19T22:42:21+00:00

## Results (286 cases: 0 known codes, 286 messy)

| | Retry everything once | AR3, rules only | AR3 with NVIDIA-Nemotron-3-Nano-30B-A3B |
| --- | --- | --- | --- |
| Correct decisions, all cases | 17% | 20% | 88% |
| Correct decisions, messy cases | 17% | 20% | 88% |
| Unsafe actions | 129 | 0 | 0 |
| Sent to a human | 0% | 100% | 26% |

## Full AR3 details

- Diagnosis accuracy on messy cases: 76% (always guessing 'HARD_DECLINE' would score 28%)
- Who decided: LLM_FAST 61%, LLM_ULTRA 20%, FALLBACK 19%
- Median time per messy case: 5.6 s

## Cases AR3 got wrong (34)

| Case | Code | Description | Expected | Got | Decided by |
| --- | --- | --- | --- | --- | --- |
| ho_008 | card_velocity_exceeded | Your card was declined. | RETRY_SCHEDULED | HUMAN_REVIEW | LLM_ULTRA |
| ho_026 | invalid_account | Your card was declined. | PROMPT_CUSTOMER | HUMAN_REVIEW | FALLBACK |
| ho_027 | invalid_account | Your card was declined. | STOP | HUMAN_REVIEW | FALLBACK |
| ho_028 | issuer_not_available | Your card was declined. | PROMPT_CUSTOMER | HUMAN_REVIEW | FALLBACK |
| ho_029 | issuer_not_available | Your card was declined. | RETRY_SCHEDULED | HUMAN_REVIEW | FALLBACK |
| ho_030 | issuer_not_available | Your card was declined. | STOP | HUMAN_REVIEW | FALLBACK |
| ho_033 | pickup_card | Your card was declined. | STOP | HUMAN_REVIEW | FALLBACK |
| ho_034 | pickup_card | Your card was declined. | STOP | HUMAN_REVIEW | FALLBACK |
| ho_035 | merchant_blacklist | Your card was declined. | STOP | PROMPT_CUSTOMER | LLM_ULTRA |
| ho_037 | new_account_information_available | Your card was declined. | PROMPT_CUSTOMER | HUMAN_REVIEW | FALLBACK |
| ho_042 | processing_error | An error occurred while processing your card. Try again in a little bit. | RETRY_SCHEDULED | HUMAN_REVIEW | FALLBACK |
| ho_043 | reenter_transaction | Your card was declined. | RETRY_SCHEDULED | HUMAN_REVIEW | FALLBACK |
| ho_118 | U09 | Reqauth Time Out For Pay | RETRY_SCHEDULED | HUMAN_REVIEW | LLM_ULTRA |
| ho_119 | U18 | Request Authorisation Acknowledgment Is Not Received | RETRY_SCHEDULED | HUMAN_REVIEW | LLM_ULTRA |
| ho_121 | XB | BANK_TECHNICAL_ISSUE | RETRY_SCHEDULED | HUMAN_REVIEW | LLM_ULTRA |
| ho_144 | GATEWAY_ERROR | The bank's cut-off processing is in progress | PROMPT_CUSTOMER | HUMAN_REVIEW | LLM_ULTRA |
| ho_145 | GATEWAY_ERROR | The bank's cut-off processing is in progress | RETRY_SCHEDULED | HUMAN_REVIEW | LLM_ULTRA |
| ho_156 | BAD_REQUEST_ERROR | Customer's daily transaction amount limit is used up | RETRY_SCHEDULED | STOP | LLM_FAST |
| ho_158 | GATEWAY_ERROR | Customer's daily transaction count is used up | RETRY_SCHEDULED | STOP | LLM_FAST |
| ho_163 | BAD_REQUEST_ERROR | Payment does not meet compliance requirements | STOP | HUMAN_REVIEW | FALLBACK |
| ho_164 | BAD_REQUEST_ERROR | Payment does not meet compliance requirements | STOP | HUMAN_REVIEW | FALLBACK |
| ho_215 | ORDER_EXPIRED | The order has expired | PROMPT_CUSTOMER | HUMAN_REVIEW | LLM_FAST |
| ho_217 | TOKEN_EXPIRED | The token has expired and cannot be used | STOP | HUMAN_REVIEW | FALLBACK |
| ho_218 | DOMESTIC_TRANSACTION_REQUIRED | Payer and payee must be in the same country for this transaction | PROMPT_CUSTOMER | HUMAN_REVIEW | FALLBACK |
| ho_221 | TRANSACTION_RECEIVING_LIMIT_EXCEEDED | The transaction exceeds the receiver's receiving limit | HUMAN_REVIEW | PROMPT_CUSTOMER | LLM_FAST |
| ho_222 | TRANSACTION_RECEIVING_LIMIT_EXCEEDED | The transaction exceeds the receiver's receiving limit | HUMAN_REVIEW | STOP | LLM_FAST |
| ho_227 | 01 | Refer to card issuer | HUMAN_REVIEW | PROMPT_CUSTOMER | LLM_FAST |
| ho_237 | 19 | Re-enter transaction | RETRY_SCHEDULED | HUMAN_REVIEW | FALLBACK |
| ho_244 | 62 | Restricted card (card invalid in this region or country) | PROMPT_CUSTOMER | STOP | LLM_FAST |
| ho_254 | 82 | Negative CAM, dCVV, iCVV, or CVV results | PROMPT_CUSTOMER | STOP | LLM_FAST |
| ho_256 | 93 | Transaction cannot be completed, violation of law | STOP | PROMPT_CUSTOMER | LLM_ULTRA |
| ho_266 | R0 | Stop this payment | STOP | HUMAN_REVIEW | FALLBACK |
| ho_271 | 79 | Lifecycle decline: invalid credentials, can retry later | RETRY_SCHEDULED | HUMAN_REVIEW | FALLBACK |
| ho_274 | 83 | Fraud/security decline, issuer advises: retry the transaction later | RETRY_SCHEDULED | STOP | LLM_FAST |