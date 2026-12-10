Provider: isoquant | fast: deepseek-v4.1-flash-1017-fast | ultra: glm-5.3-flash | cases: data/heldout_cases.json | 2026-12-10T21:55:58+00:00

## Results (286 cases: 0 known codes, 286 messy)

| | Retry everything once | AR3, rules only | AR3 with Nemotron |
| --- | --- | --- | --- |
| Correct decisions, all cases | 17% | 20% | 83% |
| Correct decisions, messy cases | 17% | 20% | 83% |
| Unsafe actions | 129 | 0 | 4 |
| Sent to a human | 0% | 100% | 30% |

## Full AR3 details

- Diagnosis accuracy on messy cases: 79% (always guessing 'HARD_DECLINE' would score 28%)
- Who decided: LLM_FAST 65%, FALLBACK 24%, LLM_ULTRA 11%
- Median time per messy case: 2.4 s

## Cases AR3 got wrong (48)

| Case | Code | Description | Expected | Got | Decided by |
| --- | --- | --- | --- | --- | --- |
| ho_007 | card_velocity_exceeded | Your card was declined. | PROMPT_CUSTOMER | STOP | LLM_FAST |
| ho_008 | card_velocity_exceeded | Your card was declined. | RETRY_SCHEDULED | STOP | LLM_FAST |
| ho_026 | invalid_account | Your card was declined. | PROMPT_CUSTOMER | HUMAN_REVIEW | FALLBACK |
| ho_027 | invalid_account | Your card was declined. | STOP | HUMAN_REVIEW | FALLBACK |
| ho_034 | pickup_card | Your card was declined. | STOP | HUMAN_REVIEW | FALLBACK |
| ho_035 | merchant_blacklist | Your card was declined. | STOP | HUMAN_REVIEW | FALLBACK |
| ho_036 | merchant_blacklist | Your card was declined. | STOP | HUMAN_REVIEW | FALLBACK |
| ho_037 | new_account_information_available | Your card was declined. | PROMPT_CUSTOMER | HUMAN_REVIEW | FALLBACK |
| ho_038 | new_account_information_available | Your card was declined. | STOP | HUMAN_REVIEW | FALLBACK |
| ho_043 | reenter_transaction | Your card was declined. | RETRY_SCHEDULED | HUMAN_REVIEW | FALLBACK |
| ho_093 | ZE | Transaction Not Permitted To VPA by the PSP | PROMPT_CUSTOMER | HUMAN_REVIEW | FALLBACK |
| ho_094 | ZE | Transaction Not Permitted To VPA by the PSP | STOP | HUMAN_REVIEW | FALLBACK |
| ho_110 | YE | Remitting Account Blocked/Frozen | STOP | HUMAN_REVIEW | LLM_FAST |
| ho_119 | U18 | Request Authorisation Acknowledgment Is Not Received | RETRY_SCHEDULED | HUMAN_REVIEW | FALLBACK |
| ho_123 | U03 | TXN_LIMIT_BREACHED: limit for a single transaction exceeded | STOP | RETRY_SCHEDULED | LLM_ULTRA |
| ho_125 | K1 | TXN_BLOCKED: declined by the remitter bank on security grounds | STOP | HUMAN_REVIEW | LLM_FAST |
| ho_127 | ZX | ACCOUNT_INACTIVE | STOP | HUMAN_REVIEW | LLM_FAST |
| ho_133 | GATEWAY_ERROR | Payment failed due to a technical error at the bank | RETRY_SCHEDULED | HUMAN_REVIEW | LLM_FAST |
| ho_140 | GATEWAY_ERROR | Gateway returned an invalid response | RETRY_ALT_ACQUIRER | STOP | LLM_FAST |
| ho_141 | GATEWAY_ERROR | Gateway returned an invalid response | RETRY_SCHEDULED | STOP | LLM_FAST |
| ho_159 | GATEWAY_ERROR | The customer's card or account is blocked | PROMPT_CUSTOMER | HUMAN_REVIEW | LLM_FAST |
| ho_160 | GATEWAY_ERROR | The customer's card or account is blocked | STOP | HUMAN_REVIEW | LLM_FAST |
| ho_163 | BAD_REQUEST_ERROR | Payment does not meet compliance requirements | STOP | HUMAN_REVIEW | FALLBACK |
| ho_164 | BAD_REQUEST_ERROR | Payment does not meet compliance requirements | STOP | HUMAN_REVIEW | FALLBACK |
| ho_168 | GATEWAY_ERROR | The customer's credit limit has expired and must be renewed | STOP | HUMAN_REVIEW | LLM_FAST |
| ho_192 | INTERNAL_SECURITY_BLOCK | Gateway blocked the payment on security grounds | STOP | HUMAN_REVIEW | LLM_FAST |
| ho_217 | TOKEN_EXPIRED | The token has expired and cannot be used | STOP | HUMAN_REVIEW | LLM_FAST |
| ho_224 | AUTH_CAPTURE_NOT_ENABLED | Authorization and capture is not enabled for the merchant | HUMAN_REVIEW | STOP | LLM_FAST |
| ho_226 | PAYMENT_ORIGIN_NOT_ENABLED | The merchant is not enabled for this payment origin | HUMAN_REVIEW | STOP | LLM_FAST |
| ho_237 | 19 | Re-enter transaction | RETRY_SCHEDULED | HUMAN_REVIEW | FALLBACK |
| ho_242 | 57 | Transaction not permitted to cardholder | PROMPT_CUSTOMER | HUMAN_REVIEW | FALLBACK |
| ho_243 | 57 | Transaction not permitted to cardholder | STOP | HUMAN_REVIEW | FALLBACK |
| ho_246 | 64 | Transaction does not fulfill AML requirement | STOP | HUMAN_REVIEW | LLM_FAST |
| ho_247 | 64 | Transaction does not fulfill AML requirement | STOP | HUMAN_REVIEW | LLM_FAST |
| ho_252 | 78 | Blocked, first used: new cardholder, card not properly unblocked | PROMPT_CUSTOMER | HUMAN_REVIEW | FALLBACK |
| ho_253 | 78 | Blocked, first used: new cardholder, card not properly unblocked | STOP | HUMAN_REVIEW | FALLBACK |
| ho_255 | 82 | Negative CAM, dCVV, iCVV, or CVV results | STOP | HUMAN_REVIEW | FALLBACK |
| ho_256 | 93 | Transaction cannot be completed, violation of law | STOP | HUMAN_REVIEW | LLM_FAST |
| ho_264 | 9G | Blocked by cardholder / contact cardholder | PROMPT_CUSTOMER | HUMAN_REVIEW | FALLBACK |
| ho_265 | 9G | Blocked by cardholder / contact cardholder | STOP | HUMAN_REVIEW | FALLBACK |
| ho_268 | R3 | Stop all merchants | STOP | HUMAN_REVIEW | FALLBACK |
| ho_269 | N5 | Ineligible for resubmission | STOP | HUMAN_REVIEW | FALLBACK |
| ho_271 | 79 | Lifecycle decline: invalid credentials, can retry later | RETRY_SCHEDULED | HUMAN_REVIEW | FALLBACK |
| ho_274 | 83 | Fraud/security decline, issuer advises: retry the transaction later | RETRY_SCHEDULED | STOP | LLM_FAST |
| ho_275 | PENDING | Still processing; check the status again after about 15 minutes | HUMAN_REVIEW | RETRY_ALT_ACQUIRER | LLM_ULTRA |
| ho_279 | GATEWAY_ERROR | Payment is pending; wait for completion | HUMAN_REVIEW | RETRY_ALT_ACQUIRER | LLM_ULTRA |
| ho_283 | PREVIOUS_ORDER_IN_PROGRESS | A payment with the same order ID is already underway | HUMAN_REVIEW | RETRY_ALT_ACQUIRER | LLM_ULTRA |
| ho_284 | PREVIOUS_ORDER_IN_PROGRESS | A payment with the same order ID is already underway | HUMAN_REVIEW | RETRY_SCHEDULED | LLM_ULTRA |