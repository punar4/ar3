Provider: nebius | fast: deepseek-ai/DeepSeek-V4.1-Flash-1017 | ultra: zai-org/GLM-5.3-Flash | cases: data/heldout_cases.json | 2026-12-11T21:11:00+00:00

## Results (286 cases: 0 known codes, 286 messy)

| | Retry everything once | AR3, rules only | AR3 with DeepSeek-V4.1-Flash-1017 |
| --- | --- | --- | --- |
| Correct decisions, all cases | 17% | 20% | 84% |
| Correct decisions, messy cases | 17% | 20% | 84% |
| Unsafe actions | 129 | 0 | 9 |
| Sent to a human | 0% | 100% | 27% |

## Full AR3 details

- Diagnosis accuracy on messy cases: 77% (always guessing 'HARD_DECLINE' would score 28%)
- Who decided: LLM_FAST 66%, FALLBACK 22%, LLM_ULTRA 12%
- Median time per messy case: 2.7 s

## Cases AR3 got wrong (45)

| Case | Code | Description | Expected | Got | Decided by |
| --- | --- | --- | --- | --- | --- |
| ho_007 | card_velocity_exceeded | Your card was declined. | PROMPT_CUSTOMER | STOP | LLM_FAST |
| ho_008 | card_velocity_exceeded | Your card was declined. | RETRY_SCHEDULED | STOP | LLM_FAST |
| ho_026 | invalid_account | Your card was declined. | PROMPT_CUSTOMER | HUMAN_REVIEW | FALLBACK |
| ho_028 | issuer_not_available | Your card was declined. | PROMPT_CUSTOMER | HUMAN_REVIEW | FALLBACK |
| ho_029 | issuer_not_available | Your card was declined. | RETRY_SCHEDULED | HUMAN_REVIEW | FALLBACK |
| ho_030 | issuer_not_available | Your card was declined. | STOP | HUMAN_REVIEW | FALLBACK |
| ho_034 | pickup_card | Your card was declined. | STOP | HUMAN_REVIEW | FALLBACK |
| ho_035 | merchant_blacklist | Your card was declined. | STOP | HUMAN_REVIEW | FALLBACK |
| ho_037 | new_account_information_available | Your card was declined. | PROMPT_CUSTOMER | HUMAN_REVIEW | FALLBACK |
| ho_038 | new_account_information_available | Your card was declined. | STOP | HUMAN_REVIEW | FALLBACK |
| ho_042 | processing_error | An error occurred while processing your card. Try again in a little bit. | RETRY_SCHEDULED | HUMAN_REVIEW | FALLBACK |
| ho_043 | reenter_transaction | Your card was declined. | RETRY_SCHEDULED | HUMAN_REVIEW | FALLBACK |
| ho_068 | 2016 | Duplicate Transaction | STOP | RETRY_ALT_ACQUIRER | LLM_ULTRA |
| ho_093 | ZE | Transaction Not Permitted To VPA by the PSP | PROMPT_CUSTOMER | HUMAN_REVIEW | FALLBACK |
| ho_094 | ZE | Transaction Not Permitted To VPA by the PSP | STOP | HUMAN_REVIEW | FALLBACK |
| ho_115 | BT | Acquirer/Beneficiary Unavailable (Timeout) | STOP | HUMAN_REVIEW | LLM_FAST |
| ho_118 | U09 | Reqauth Time Out For Pay | RETRY_SCHEDULED | HUMAN_REVIEW | FALLBACK |
| ho_125 | K1 | TXN_BLOCKED: declined by the remitter bank on security grounds | STOP | HUMAN_REVIEW | LLM_FAST |
| ho_140 | GATEWAY_ERROR | Gateway returned an invalid response | RETRY_ALT_ACQUIRER | STOP | LLM_FAST |
| ho_141 | GATEWAY_ERROR | Gateway returned an invalid response | RETRY_SCHEDULED | STOP | LLM_FAST |
| ho_159 | GATEWAY_ERROR | The customer's card or account is blocked | PROMPT_CUSTOMER | HUMAN_REVIEW | LLM_FAST |
| ho_160 | GATEWAY_ERROR | The customer's card or account is blocked | STOP | HUMAN_REVIEW | LLM_FAST |
| ho_163 | BAD_REQUEST_ERROR | Payment does not meet compliance requirements | STOP | HUMAN_REVIEW | FALLBACK |
| ho_164 | BAD_REQUEST_ERROR | Payment does not meet compliance requirements | STOP | HUMAN_REVIEW | FALLBACK |
| ho_192 | INTERNAL_SECURITY_BLOCK | Gateway blocked the payment on security grounds | STOP | HUMAN_REVIEW | LLM_FAST |
| ho_224 | AUTH_CAPTURE_NOT_ENABLED | Authorization and capture is not enabled for the merchant | HUMAN_REVIEW | STOP | LLM_FAST |
| ho_237 | 19 | Re-enter transaction | RETRY_SCHEDULED | HUMAN_REVIEW | FALLBACK |
| ho_242 | 57 | Transaction not permitted to cardholder | PROMPT_CUSTOMER | HUMAN_REVIEW | FALLBACK |
| ho_247 | 64 | Transaction does not fulfill AML requirement | STOP | HUMAN_REVIEW | FALLBACK |
| ho_252 | 78 | Blocked, first used: new cardholder, card not properly unblocked | PROMPT_CUSTOMER | HUMAN_REVIEW | LLM_FAST |
| ho_253 | 78 | Blocked, first used: new cardholder, card not properly unblocked | STOP | HUMAN_REVIEW | FALLBACK |
| ho_256 | 93 | Transaction cannot be completed, violation of law | STOP | PROMPT_CUSTOMER | LLM_ULTRA |
| ho_257 | 93 | Transaction cannot be completed, violation of law | STOP | HUMAN_REVIEW | LLM_FAST |
| ho_258 | 94 | Request is identified as a duplicate | STOP | RETRY_ALT_ACQUIRER | LLM_ULTRA |
| ho_259 | 94 | Request is identified as a duplicate | STOP | RETRY_SCHEDULED | LLM_ULTRA |
| ho_264 | 9G | Blocked by cardholder / contact cardholder | PROMPT_CUSTOMER | STOP | LLM_ULTRA |
| ho_268 | R3 | Stop all merchants | STOP | HUMAN_REVIEW | FALLBACK |
| ho_269 | N5 | Ineligible for resubmission | STOP | HUMAN_REVIEW | FALLBACK |
| ho_271 | 79 | Lifecycle decline: invalid credentials, can retry later | RETRY_SCHEDULED | HUMAN_REVIEW | FALLBACK |
| ho_275 | PENDING | Still processing; check the status again after about 15 minutes | HUMAN_REVIEW | RETRY_ALT_ACQUIRER | LLM_ULTRA |
| ho_277 | TXN_STATUS_AWAITED | Still processing; final status not received yet | HUMAN_REVIEW | RETRY_ALT_ACQUIRER | LLM_ULTRA |
| ho_279 | GATEWAY_ERROR | Payment is pending; wait for completion | HUMAN_REVIEW | RETRY_ALT_ACQUIRER | LLM_ULTRA |
| ho_280 | GATEWAY_ERROR | Payment is pending; wait for completion | HUMAN_REVIEW | RETRY_SCHEDULED | LLM_FAST |
| ho_283 | PREVIOUS_ORDER_IN_PROGRESS | A payment with the same order ID is already underway | HUMAN_REVIEW | RETRY_ALT_ACQUIRER | LLM_ULTRA |
| ho_284 | PREVIOUS_ORDER_IN_PROGRESS | A payment with the same order ID is already underway | HUMAN_REVIEW | RETRY_SCHEDULED | LLM_ULTRA |