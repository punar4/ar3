Provider: nebius | fast: nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B | ultra: nvidia/Nemotron-3-Ultra-550b-a55b | cases: data/heldout_cases.json | 2026-12-13T00:20:37+00:00

## Results (286 cases: 0 known codes, 286 messy)

| | Retry everything once | AR3, rules only | AR3 with NVIDIA-Nemotron-3-Nano-30B-A3B |
| --- | --- | --- | --- |
| Correct decisions, all cases | 17% | 20% | 81% |
| Correct decisions, messy cases | 17% | 20% | 81% |
| Unsafe actions | 129 | 0 | 3 |
| Sent to a human | 0% | 100% | 29% |

## Full AR3 details

- Diagnosis accuracy on messy cases: 77% (always guessing 'HARD_DECLINE' would score 28%)
- Who decided: LLM_FAST 64%, FALLBACK 21%, LLM_ULTRA 15%
- Median time per messy case: 3.6 s

## Cases AR3 got wrong (55)

| Case | Code | Description | Expected | Got | Decided by |
| --- | --- | --- | --- | --- | --- |
| ho_008 | card_velocity_exceeded | Your card was declined. | RETRY_SCHEDULED | HUMAN_REVIEW | LLM_ULTRA |
| ho_020 | incorrect_cvc | Your card's security code is incorrect. | STOP | RETRY_SCHEDULED | LLM_FAST |
| ho_022 | incorrect_number | Your card number is incorrect. | STOP | RETRY_SCHEDULED | LLM_FAST |
| ho_026 | invalid_account | Your card was declined. | PROMPT_CUSTOMER | HUMAN_REVIEW | FALLBACK |
| ho_027 | invalid_account | Your card was declined. | STOP | HUMAN_REVIEW | FALLBACK |
| ho_028 | issuer_not_available | Your card was declined. | PROMPT_CUSTOMER | HUMAN_REVIEW | FALLBACK |
| ho_029 | issuer_not_available | Your card was declined. | RETRY_SCHEDULED | HUMAN_REVIEW | FALLBACK |
| ho_033 | pickup_card | Your card was declined. | STOP | HUMAN_REVIEW | FALLBACK |
| ho_034 | pickup_card | Your card was declined. | STOP | HUMAN_REVIEW | FALLBACK |
| ho_035 | merchant_blacklist | Your card was declined. | STOP | PROMPT_CUSTOMER | LLM_ULTRA |
| ho_037 | new_account_information_available | Your card was declined. | PROMPT_CUSTOMER | HUMAN_REVIEW | FALLBACK |
| ho_042 | processing_error | An error occurred while processing your card. Try again in a little bit. | RETRY_SCHEDULED | HUMAN_REVIEW | FALLBACK |
| ho_043 | reenter_transaction | Your card was declined. | RETRY_SCHEDULED | HUMAN_REVIEW | FALLBACK |
| ho_045 | withdrawal_count_limit_exceeded | Your card was declined. | RETRY_SCHEDULED | STOP | LLM_FAST |
| ho_081 | 2099 | Cardholder Authentication Required | STOP | RETRY_SCHEDULED | LLM_FAST |
| ho_083 | 2102 | Incorrect PIN | STOP | RETRY_SCHEDULED | LLM_FAST |
| ho_085 | 2107 | Card Not Activated | STOP | RETRY_SCHEDULED | LLM_FAST |
| ho_093 | ZE | Transaction Not Permitted To VPA by the PSP | PROMPT_CUSTOMER | HUMAN_REVIEW | LLM_FAST |
| ho_094 | ZE | Transaction Not Permitted To VPA by the PSP | STOP | HUMAN_REVIEW | FALLBACK |
| ho_098 | ZH | Invalid Virtual Address | STOP | HUMAN_REVIEW | FALLBACK |
| ho_099 | U28 | PSP Not Available | RETRY_SCHEDULED | HUMAN_REVIEW | LLM_ULTRA |
| ho_103 | ZG | VPA Restricted By Customer | STOP | RETRY_SCHEDULED | LLM_FAST |
| ho_109 | AM | MPIN Not Set By Customer | STOP | RETRY_SCHEDULED | LLM_FAST |
| ho_118 | U09 | Reqauth Time Out For Pay | RETRY_SCHEDULED | HUMAN_REVIEW | LLM_ULTRA |
| ho_119 | U18 | Request Authorisation Acknowledgment Is Not Received | RETRY_SCHEDULED | HUMAN_REVIEW | LLM_ULTRA |
| ho_123 | U03 | TXN_LIMIT_BREACHED: limit for a single transaction exceeded | STOP | RETRY_SCHEDULED | LLM_FAST |
| ho_144 | GATEWAY_ERROR | The bank's cut-off processing is in progress | PROMPT_CUSTOMER | HUMAN_REVIEW | LLM_ULTRA |
| ho_145 | GATEWAY_ERROR | The bank's cut-off processing is in progress | RETRY_SCHEDULED | HUMAN_REVIEW | LLM_ULTRA |
| ho_163 | BAD_REQUEST_ERROR | Payment does not meet compliance requirements | STOP | HUMAN_REVIEW | FALLBACK |
| ho_164 | BAD_REQUEST_ERROR | Payment does not meet compliance requirements | STOP | HUMAN_REVIEW | FALLBACK |
| ho_171 | BAD_REQUEST_ERROR | The UPI ID entered is not correct | STOP | RETRY_SCHEDULED | LLM_FAST |
| ho_181 | ONLINE_TRANSACTIONS_DISABLED | Card cannot be used for online payments | STOP | RETRY_SCHEDULED | LLM_FAST |
| ho_197 | NPCI_SERVER_ERROR | NPCI reported a technical issue | RETRY_SCHEDULED | HUMAN_REVIEW | LLM_ULTRA |
| ho_211 | CONTINGENCY_NOT_SUCCESSFUL | 3D Secure payer authentication was not successful | PROMPT_CUSTOMER | STOP | LLM_FAST |
| ho_214 | BILLING_AGREEMENT_NOT_FOUND | The requested billing agreement token was not found | STOP | HUMAN_REVIEW | FALLBACK |
| ho_216 | ORDER_EXPIRED | The order has expired | STOP | HUMAN_REVIEW | FALLBACK |
| ho_218 | DOMESTIC_TRANSACTION_REQUIRED | Payer and payee must be in the same country for this transaction | PROMPT_CUSTOMER | HUMAN_REVIEW | FALLBACK |
| ho_219 | DOMESTIC_TRANSACTION_REQUIRED | Payer and payee must be in the same country for this transaction | STOP | HUMAN_REVIEW | FALLBACK |
| ho_221 | TRANSACTION_RECEIVING_LIMIT_EXCEEDED | The transaction exceeds the receiver's receiving limit | HUMAN_REVIEW | PROMPT_CUSTOMER | LLM_FAST |
| ho_222 | TRANSACTION_RECEIVING_LIMIT_EXCEEDED | The transaction exceeds the receiver's receiving limit | HUMAN_REVIEW | STOP | LLM_FAST |
| ho_224 | AUTH_CAPTURE_NOT_ENABLED | Authorization and capture is not enabled for the merchant | HUMAN_REVIEW | STOP | LLM_ULTRA |
| ho_237 | 19 | Re-enter transaction | RETRY_SCHEDULED | HUMAN_REVIEW | LLM_FAST |
| ho_244 | 62 | Restricted card (card invalid in this region or country) | PROMPT_CUSTOMER | STOP | LLM_FAST |
| ho_251 | 75 | Allowable number of PIN entry tries exceeded | STOP | RETRY_SCHEDULED | LLM_FAST |
| ho_253 | 78 | Blocked, first used: new cardholder, card not properly unblocked | STOP | RETRY_SCHEDULED | LLM_FAST |
| ho_254 | 82 | Negative CAM, dCVV, iCVV, or CVV results | PROMPT_CUSTOMER | HUMAN_REVIEW | FALLBACK |
| ho_255 | 82 | Negative CAM, dCVV, iCVV, or CVV results | STOP | HUMAN_REVIEW | FALLBACK |
| ho_256 | 93 | Transaction cannot be completed, violation of law | STOP | PROMPT_CUSTOMER | LLM_FAST |
| ho_261 | 1A | Additional customer authentication required | STOP | RETRY_SCHEDULED | LLM_FAST |
| ho_263 | N7 | Decline for CVV2 failure | STOP | RETRY_SCHEDULED | LLM_FAST |
| ho_265 | 9G | Blocked by cardholder / contact cardholder | STOP | RETRY_SCHEDULED | LLM_FAST |
| ho_266 | R0 | Stop this payment | STOP | HUMAN_REVIEW | FALLBACK |
| ho_268 | R3 | Stop all merchants | STOP | HUMAN_REVIEW | FALLBACK |
| ho_271 | 79 | Lifecycle decline: invalid credentials, can retry later | RETRY_SCHEDULED | HUMAN_REVIEW | FALLBACK |
| ho_274 | 83 | Fraud/security decline, issuer advises: retry the transaction later | RETRY_SCHEDULED | STOP | LLM_FAST |