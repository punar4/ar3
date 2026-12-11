## Runs compared

| | heldout_nebius_run1 | heldout_nebius_run2 | heldout_isoquant_run1 | heldout_isoquant_run2 |
| --- | --- | --- | --- | --- |
| Provider | nebius | nebius | isoquant | isoquant |
| Fast model | deepseek-ai/DeepSeek-V4.1-Flash-1017 | deepseek-ai/DeepSeek-V4.1-Flash-1017 | deepseek-v4.1-flash-1017-fast | deepseek-v4.1-flash-1017-fast |
| Ultra model | zai-org/GLM-5.3-Flash | zai-org/GLM-5.3-Flash | glm-5.3-flash | glm-5.3-flash |
| Correct decisions | 84.6% | 84.3% | 83.2% | 83.2% |
| Unsafe actions | 6 | 9 | 5 | 4 |
| Sent to a person | 27% | 27% | 27% | 30% |
| Two reads disagreed | 5 | 9 | 6 | 9 |
| Decided by | LLM_FAST 194, FALLBACK 60, LLM_ULTRA 32 | LLM_FAST 189, FALLBACK 63, LLM_ULTRA 34 | LLM_FAST 195, FALLBACK 63, LLM_ULTRA 28 | LLM_FAST 186, FALLBACK 69, LLM_ULTRA 31 |
| Time per messy case, p50 | 3.1 s | 2.7 s | 2.1 s | 2.4 s |
| Time per messy case, p95 | 8.2 s | 6.9 s | 5.0 s | 5.3 s |
| Model calls | 596 | 602 | 591 | 598 |
| Failed calls | 0 | 0 | 0 | 0 |
| Invalid replies | 0 | 0 | 0 | 0 |
| Time per call, p50 | 1.25 s | 1.14 s | 0.90 s | 1.01 s |
| Input tokens | 672982 | 679510 | 667285 | 674657 |
|   of which cached | 583680 | 593920 | 590848 | 618004 |
| Output tokens | 76492 | 77030 | 73850 | 75459 |
| Cost per 1,000 payments | $0.383 | $0.378 | $0.112 | $0.111 |

## Decisions that changed between runs

**heldout_nebius_run1 vs heldout_nebius_run2** (same provider, run-to-run): 26 of 286 decisions differ

| Case | Code | Description | Expected | heldout_nebius_run1 | heldout_nebius_run2 |
| --- | --- | --- | --- | --- | --- |
| ho_028 | issuer_not_available | Your card was declined. | PROMPT_CUSTOMER | PROMPT_CUSTOMER | HUMAN_REVIEW |
| ho_029 | issuer_not_available | Your card was declined. | RETRY_SCHEDULED | RETRY_SCHEDULED | HUMAN_REVIEW |
| ho_034 | pickup_card | Your card was declined. | STOP | STOP | HUMAN_REVIEW |
| ho_036 | merchant_blacklist | Your card was declined. | STOP | HUMAN_REVIEW | STOP |
| ho_042 | processing_error | An error occurred while processing your card. Try again in a little bit. | RETRY_SCHEDULED | RETRY_SCHEDULED | HUMAN_REVIEW |
| ho_068 | 2016 | Duplicate Transaction | STOP | HUMAN_REVIEW | RETRY_ALT_ACQUIRER |
| ho_069 | 2016 | Duplicate Transaction | STOP | RETRY_SCHEDULED | HUMAN_REVIEW |
| ho_093 | ZE | Transaction Not Permitted To VPA by the PSP | PROMPT_CUSTOMER | PROMPT_CUSTOMER | HUMAN_REVIEW |
| ho_118 | U09 | Reqauth Time Out For Pay | RETRY_SCHEDULED | STOP | HUMAN_REVIEW |
| ho_119 | U18 | Request Authorisation Acknowledgment Is Not Received | RETRY_SCHEDULED | HUMAN_REVIEW | RETRY_SCHEDULED |
| ho_127 | ZX | ACCOUNT_INACTIVE | STOP | HUMAN_REVIEW | STOP |
| ho_179 | CARD_BLOCKED | Bank has blocked the customer's card | STOP | HUMAN_REVIEW | STOP |
| ho_192 | INTERNAL_SECURITY_BLOCK | Gateway blocked the payment on security grounds | STOP | STOP | HUMAN_REVIEW |
| ho_193 | INTERNAL_SECURITY_BLOCK | Gateway blocked the payment on security grounds | STOP | HUMAN_REVIEW | STOP |
| ho_223 | AUTH_CAPTURE_NOT_ENABLED | Authorization and capture is not enabled for the merchant | HUMAN_REVIEW | PROMPT_CUSTOMER | HUMAN_REVIEW |
| ho_243 | 57 | Transaction not permitted to cardholder | STOP | HUMAN_REVIEW | STOP |
| ho_246 | 64 | Transaction does not fulfill AML requirement | STOP | HUMAN_REVIEW | STOP |
| ho_252 | 78 | Blocked, first used: new cardholder, card not properly unblocked | PROMPT_CUSTOMER | PROMPT_CUSTOMER | HUMAN_REVIEW |
| ho_253 | 78 | Blocked, first used: new cardholder, card not properly unblocked | STOP | STOP | HUMAN_REVIEW |
| ho_258 | 94 | Request is identified as a duplicate | STOP | HUMAN_REVIEW | RETRY_ALT_ACQUIRER |
| ho_267 | R1 | Stop all future payments | STOP | HUMAN_REVIEW | STOP |
| ho_274 | 83 | Fraud/security decline, issuer advises: retry the transaction later | RETRY_SCHEDULED | STOP | HUMAN_REVIEW |
| ho_275 | PENDING | Still processing; check the status again after about 15 minutes | HUMAN_REVIEW | HUMAN_REVIEW | RETRY_ALT_ACQUIRER |
| ho_276 | PENDING | Still processing; check the status again after about 15 minutes | HUMAN_REVIEW | RETRY_SCHEDULED | HUMAN_REVIEW |
| ho_277 | TXN_STATUS_AWAITED | Still processing; final status not received yet | HUMAN_REVIEW | HUMAN_REVIEW | RETRY_ALT_ACQUIRER |
| ho_279 | GATEWAY_ERROR | Payment is pending; wait for completion | HUMAN_REVIEW | HUMAN_REVIEW | RETRY_ALT_ACQUIRER |

**heldout_nebius_run1 vs heldout_isoquant_run1** (different providers): 25 of 286 decisions differ

| Case | Code | Description | Expected | heldout_nebius_run1 | heldout_isoquant_run1 |
| --- | --- | --- | --- | --- | --- |
| ho_027 | invalid_account | Your card was declined. | STOP | STOP | HUMAN_REVIEW |
| ho_030 | issuer_not_available | Your card was declined. | STOP | HUMAN_REVIEW | STOP |
| ho_050 | 2002 | Limit Exceeded | PROMPT_CUSTOMER | PROMPT_CUSTOMER | HUMAN_REVIEW |
| ho_069 | 2016 | Duplicate Transaction | STOP | RETRY_SCHEDULED | HUMAN_REVIEW |
| ho_093 | ZE | Transaction Not Permitted To VPA by the PSP | PROMPT_CUSTOMER | PROMPT_CUSTOMER | HUMAN_REVIEW |
| ho_114 | BT | Acquirer/Beneficiary Unavailable (Timeout) | RETRY_SCHEDULED | RETRY_SCHEDULED | HUMAN_REVIEW |
| ho_125 | K1 | TXN_BLOCKED: declined by the remitter bank on security grounds | STOP | HUMAN_REVIEW | STOP |
| ho_127 | ZX | ACCOUNT_INACTIVE | STOP | HUMAN_REVIEW | STOP |
| ho_159 | GATEWAY_ERROR | The customer's card or account is blocked | PROMPT_CUSTOMER | HUMAN_REVIEW | PROMPT_CUSTOMER |
| ho_192 | INTERNAL_SECURITY_BLOCK | Gateway blocked the payment on security grounds | STOP | STOP | HUMAN_REVIEW |
| ho_225 | PAYMENT_ORIGIN_NOT_ENABLED | The merchant is not enabled for this payment origin | HUMAN_REVIEW | HUMAN_REVIEW | PROMPT_CUSTOMER |
| ho_226 | PAYMENT_ORIGIN_NOT_ENABLED | The merchant is not enabled for this payment origin | HUMAN_REVIEW | HUMAN_REVIEW | STOP |
| ho_242 | 57 | Transaction not permitted to cardholder | PROMPT_CUSTOMER | HUMAN_REVIEW | PROMPT_CUSTOMER |
| ho_252 | 78 | Blocked, first used: new cardholder, card not properly unblocked | PROMPT_CUSTOMER | PROMPT_CUSTOMER | HUMAN_REVIEW |
| ho_253 | 78 | Blocked, first used: new cardholder, card not properly unblocked | STOP | STOP | HUMAN_REVIEW |
| ho_257 | 93 | Transaction cannot be completed, violation of law | STOP | HUMAN_REVIEW | STOP |
| ho_258 | 94 | Request is identified as a duplicate | STOP | HUMAN_REVIEW | RETRY_ALT_ACQUIRER |
| ho_264 | 9G | Blocked by cardholder / contact cardholder | PROMPT_CUSTOMER | STOP | HUMAN_REVIEW |
| ho_265 | 9G | Blocked by cardholder / contact cardholder | STOP | STOP | HUMAN_REVIEW |
| ho_266 | R0 | Stop this payment | STOP | STOP | HUMAN_REVIEW |
| ho_267 | R1 | Stop all future payments | STOP | HUMAN_REVIEW | STOP |
| ho_275 | PENDING | Still processing; check the status again after about 15 minutes | HUMAN_REVIEW | HUMAN_REVIEW | RETRY_ALT_ACQUIRER |
| ho_280 | GATEWAY_ERROR | Payment is pending; wait for completion | HUMAN_REVIEW | RETRY_SCHEDULED | HUMAN_REVIEW |
| ho_281 | GATEWAY_ERROR | Transaction is in a deemed state at the bank | HUMAN_REVIEW | HUMAN_REVIEW | PROMPT_CUSTOMER |
| ho_283 | PREVIOUS_ORDER_IN_PROGRESS | A payment with the same order ID is already underway | HUMAN_REVIEW | RETRY_ALT_ACQUIRER | HUMAN_REVIEW |

**heldout_nebius_run1 vs heldout_isoquant_run2** (different providers): 30 of 286 decisions differ

| Case | Code | Description | Expected | heldout_nebius_run1 | heldout_isoquant_run2 |
| --- | --- | --- | --- | --- | --- |
| ho_027 | invalid_account | Your card was declined. | STOP | STOP | HUMAN_REVIEW |
| ho_030 | issuer_not_available | Your card was declined. | STOP | HUMAN_REVIEW | STOP |
| ho_034 | pickup_card | Your card was declined. | STOP | STOP | HUMAN_REVIEW |
| ho_069 | 2016 | Duplicate Transaction | STOP | RETRY_SCHEDULED | HUMAN_REVIEW |
| ho_093 | ZE | Transaction Not Permitted To VPA by the PSP | PROMPT_CUSTOMER | PROMPT_CUSTOMER | HUMAN_REVIEW |
| ho_110 | YE | Remitting Account Blocked/Frozen | STOP | STOP | HUMAN_REVIEW |
| ho_115 | BT | Acquirer/Beneficiary Unavailable (Timeout) | STOP | HUMAN_REVIEW | STOP |
| ho_118 | U09 | Reqauth Time Out For Pay | RETRY_SCHEDULED | STOP | RETRY_SCHEDULED |
| ho_123 | U03 | TXN_LIMIT_BREACHED: limit for a single transaction exceeded | STOP | STOP | RETRY_SCHEDULED |
| ho_133 | GATEWAY_ERROR | Payment failed due to a technical error at the bank | RETRY_SCHEDULED | RETRY_SCHEDULED | HUMAN_REVIEW |
| ho_168 | GATEWAY_ERROR | The customer's credit limit has expired and must be renewed | STOP | STOP | HUMAN_REVIEW |
| ho_179 | CARD_BLOCKED | Bank has blocked the customer's card | STOP | HUMAN_REVIEW | STOP |
| ho_192 | INTERNAL_SECURITY_BLOCK | Gateway blocked the payment on security grounds | STOP | STOP | HUMAN_REVIEW |
| ho_193 | INTERNAL_SECURITY_BLOCK | Gateway blocked the payment on security grounds | STOP | HUMAN_REVIEW | STOP |
| ho_217 | TOKEN_EXPIRED | The token has expired and cannot be used | STOP | STOP | HUMAN_REVIEW |
| ho_223 | AUTH_CAPTURE_NOT_ENABLED | Authorization and capture is not enabled for the merchant | HUMAN_REVIEW | PROMPT_CUSTOMER | HUMAN_REVIEW |
| ho_226 | PAYMENT_ORIGIN_NOT_ENABLED | The merchant is not enabled for this payment origin | HUMAN_REVIEW | HUMAN_REVIEW | STOP |
| ho_252 | 78 | Blocked, first used: new cardholder, card not properly unblocked | PROMPT_CUSTOMER | PROMPT_CUSTOMER | HUMAN_REVIEW |
| ho_253 | 78 | Blocked, first used: new cardholder, card not properly unblocked | STOP | STOP | HUMAN_REVIEW |
| ho_255 | 82 | Negative CAM, dCVV, iCVV, or CVV results | STOP | STOP | HUMAN_REVIEW |
| ho_256 | 93 | Transaction cannot be completed, violation of law | STOP | PROMPT_CUSTOMER | HUMAN_REVIEW |
| ho_257 | 93 | Transaction cannot be completed, violation of law | STOP | HUMAN_REVIEW | STOP |
| ho_259 | 94 | Request is identified as a duplicate | STOP | RETRY_SCHEDULED | HUMAN_REVIEW |
| ho_264 | 9G | Blocked by cardholder / contact cardholder | PROMPT_CUSTOMER | STOP | HUMAN_REVIEW |
| ho_265 | 9G | Blocked by cardholder / contact cardholder | STOP | STOP | HUMAN_REVIEW |
| ho_267 | R1 | Stop all future payments | STOP | HUMAN_REVIEW | STOP |
| ho_275 | PENDING | Still processing; check the status again after about 15 minutes | HUMAN_REVIEW | HUMAN_REVIEW | RETRY_ALT_ACQUIRER |
| ho_276 | PENDING | Still processing; check the status again after about 15 minutes | HUMAN_REVIEW | RETRY_SCHEDULED | HUMAN_REVIEW |
| ho_279 | GATEWAY_ERROR | Payment is pending; wait for completion | HUMAN_REVIEW | HUMAN_REVIEW | RETRY_ALT_ACQUIRER |
| ho_280 | GATEWAY_ERROR | Payment is pending; wait for completion | HUMAN_REVIEW | RETRY_SCHEDULED | HUMAN_REVIEW |

**heldout_nebius_run2 vs heldout_isoquant_run1** (different providers): 33 of 286 decisions differ

| Case | Code | Description | Expected | heldout_nebius_run2 | heldout_isoquant_run1 |
| --- | --- | --- | --- | --- | --- |
| ho_027 | invalid_account | Your card was declined. | STOP | STOP | HUMAN_REVIEW |
| ho_028 | issuer_not_available | Your card was declined. | PROMPT_CUSTOMER | HUMAN_REVIEW | PROMPT_CUSTOMER |
| ho_029 | issuer_not_available | Your card was declined. | RETRY_SCHEDULED | HUMAN_REVIEW | RETRY_SCHEDULED |
| ho_030 | issuer_not_available | Your card was declined. | STOP | HUMAN_REVIEW | STOP |
| ho_034 | pickup_card | Your card was declined. | STOP | HUMAN_REVIEW | STOP |
| ho_036 | merchant_blacklist | Your card was declined. | STOP | STOP | HUMAN_REVIEW |
| ho_042 | processing_error | An error occurred while processing your card. Try again in a little bit. | RETRY_SCHEDULED | HUMAN_REVIEW | RETRY_SCHEDULED |
| ho_050 | 2002 | Limit Exceeded | PROMPT_CUSTOMER | PROMPT_CUSTOMER | HUMAN_REVIEW |
| ho_068 | 2016 | Duplicate Transaction | STOP | RETRY_ALT_ACQUIRER | HUMAN_REVIEW |
| ho_114 | BT | Acquirer/Beneficiary Unavailable (Timeout) | RETRY_SCHEDULED | RETRY_SCHEDULED | HUMAN_REVIEW |
| ho_118 | U09 | Reqauth Time Out For Pay | RETRY_SCHEDULED | HUMAN_REVIEW | STOP |
| ho_119 | U18 | Request Authorisation Acknowledgment Is Not Received | RETRY_SCHEDULED | RETRY_SCHEDULED | HUMAN_REVIEW |
| ho_125 | K1 | TXN_BLOCKED: declined by the remitter bank on security grounds | STOP | HUMAN_REVIEW | STOP |
| ho_159 | GATEWAY_ERROR | The customer's card or account is blocked | PROMPT_CUSTOMER | HUMAN_REVIEW | PROMPT_CUSTOMER |
| ho_179 | CARD_BLOCKED | Bank has blocked the customer's card | STOP | STOP | HUMAN_REVIEW |
| ho_193 | INTERNAL_SECURITY_BLOCK | Gateway blocked the payment on security grounds | STOP | STOP | HUMAN_REVIEW |
| ho_223 | AUTH_CAPTURE_NOT_ENABLED | Authorization and capture is not enabled for the merchant | HUMAN_REVIEW | HUMAN_REVIEW | PROMPT_CUSTOMER |
| ho_225 | PAYMENT_ORIGIN_NOT_ENABLED | The merchant is not enabled for this payment origin | HUMAN_REVIEW | HUMAN_REVIEW | PROMPT_CUSTOMER |
| ho_226 | PAYMENT_ORIGIN_NOT_ENABLED | The merchant is not enabled for this payment origin | HUMAN_REVIEW | HUMAN_REVIEW | STOP |
| ho_242 | 57 | Transaction not permitted to cardholder | PROMPT_CUSTOMER | HUMAN_REVIEW | PROMPT_CUSTOMER |
| ho_243 | 57 | Transaction not permitted to cardholder | STOP | STOP | HUMAN_REVIEW |
| ho_246 | 64 | Transaction does not fulfill AML requirement | STOP | STOP | HUMAN_REVIEW |
| ho_257 | 93 | Transaction cannot be completed, violation of law | STOP | HUMAN_REVIEW | STOP |
| ho_264 | 9G | Blocked by cardholder / contact cardholder | PROMPT_CUSTOMER | STOP | HUMAN_REVIEW |
| ho_265 | 9G | Blocked by cardholder / contact cardholder | STOP | STOP | HUMAN_REVIEW |
| ho_266 | R0 | Stop this payment | STOP | STOP | HUMAN_REVIEW |
| ho_274 | 83 | Fraud/security decline, issuer advises: retry the transaction later | RETRY_SCHEDULED | HUMAN_REVIEW | STOP |
| ho_276 | PENDING | Still processing; check the status again after about 15 minutes | HUMAN_REVIEW | HUMAN_REVIEW | RETRY_SCHEDULED |
| ho_277 | TXN_STATUS_AWAITED | Still processing; final status not received yet | HUMAN_REVIEW | RETRY_ALT_ACQUIRER | HUMAN_REVIEW |
| ho_279 | GATEWAY_ERROR | Payment is pending; wait for completion | HUMAN_REVIEW | RETRY_ALT_ACQUIRER | HUMAN_REVIEW |
| ho_280 | GATEWAY_ERROR | Payment is pending; wait for completion | HUMAN_REVIEW | RETRY_SCHEDULED | HUMAN_REVIEW |
| ho_281 | GATEWAY_ERROR | Transaction is in a deemed state at the bank | HUMAN_REVIEW | HUMAN_REVIEW | PROMPT_CUSTOMER |
| ho_283 | PREVIOUS_ORDER_IN_PROGRESS | A payment with the same order ID is already underway | HUMAN_REVIEW | RETRY_ALT_ACQUIRER | HUMAN_REVIEW |

**heldout_nebius_run2 vs heldout_isoquant_run2** (different providers): 29 of 286 decisions differ

| Case | Code | Description | Expected | heldout_nebius_run2 | heldout_isoquant_run2 |
| --- | --- | --- | --- | --- | --- |
| ho_027 | invalid_account | Your card was declined. | STOP | STOP | HUMAN_REVIEW |
| ho_028 | issuer_not_available | Your card was declined. | PROMPT_CUSTOMER | HUMAN_REVIEW | PROMPT_CUSTOMER |
| ho_029 | issuer_not_available | Your card was declined. | RETRY_SCHEDULED | HUMAN_REVIEW | RETRY_SCHEDULED |
| ho_030 | issuer_not_available | Your card was declined. | STOP | HUMAN_REVIEW | STOP |
| ho_036 | merchant_blacklist | Your card was declined. | STOP | STOP | HUMAN_REVIEW |
| ho_042 | processing_error | An error occurred while processing your card. Try again in a little bit. | RETRY_SCHEDULED | HUMAN_REVIEW | RETRY_SCHEDULED |
| ho_068 | 2016 | Duplicate Transaction | STOP | RETRY_ALT_ACQUIRER | HUMAN_REVIEW |
| ho_110 | YE | Remitting Account Blocked/Frozen | STOP | STOP | HUMAN_REVIEW |
| ho_115 | BT | Acquirer/Beneficiary Unavailable (Timeout) | STOP | HUMAN_REVIEW | STOP |
| ho_118 | U09 | Reqauth Time Out For Pay | RETRY_SCHEDULED | HUMAN_REVIEW | RETRY_SCHEDULED |
| ho_119 | U18 | Request Authorisation Acknowledgment Is Not Received | RETRY_SCHEDULED | RETRY_SCHEDULED | HUMAN_REVIEW |
| ho_123 | U03 | TXN_LIMIT_BREACHED: limit for a single transaction exceeded | STOP | STOP | RETRY_SCHEDULED |
| ho_127 | ZX | ACCOUNT_INACTIVE | STOP | STOP | HUMAN_REVIEW |
| ho_133 | GATEWAY_ERROR | Payment failed due to a technical error at the bank | RETRY_SCHEDULED | RETRY_SCHEDULED | HUMAN_REVIEW |
| ho_168 | GATEWAY_ERROR | The customer's credit limit has expired and must be renewed | STOP | STOP | HUMAN_REVIEW |
| ho_217 | TOKEN_EXPIRED | The token has expired and cannot be used | STOP | STOP | HUMAN_REVIEW |
| ho_226 | PAYMENT_ORIGIN_NOT_ENABLED | The merchant is not enabled for this payment origin | HUMAN_REVIEW | HUMAN_REVIEW | STOP |
| ho_243 | 57 | Transaction not permitted to cardholder | STOP | STOP | HUMAN_REVIEW |
| ho_246 | 64 | Transaction does not fulfill AML requirement | STOP | STOP | HUMAN_REVIEW |
| ho_255 | 82 | Negative CAM, dCVV, iCVV, or CVV results | STOP | STOP | HUMAN_REVIEW |
| ho_256 | 93 | Transaction cannot be completed, violation of law | STOP | PROMPT_CUSTOMER | HUMAN_REVIEW |
| ho_257 | 93 | Transaction cannot be completed, violation of law | STOP | HUMAN_REVIEW | STOP |
| ho_258 | 94 | Request is identified as a duplicate | STOP | RETRY_ALT_ACQUIRER | HUMAN_REVIEW |
| ho_259 | 94 | Request is identified as a duplicate | STOP | RETRY_SCHEDULED | HUMAN_REVIEW |
| ho_264 | 9G | Blocked by cardholder / contact cardholder | PROMPT_CUSTOMER | STOP | HUMAN_REVIEW |
| ho_265 | 9G | Blocked by cardholder / contact cardholder | STOP | STOP | HUMAN_REVIEW |
| ho_274 | 83 | Fraud/security decline, issuer advises: retry the transaction later | RETRY_SCHEDULED | HUMAN_REVIEW | STOP |
| ho_277 | TXN_STATUS_AWAITED | Still processing; final status not received yet | HUMAN_REVIEW | RETRY_ALT_ACQUIRER | HUMAN_REVIEW |
| ho_280 | GATEWAY_ERROR | Payment is pending; wait for completion | HUMAN_REVIEW | RETRY_SCHEDULED | HUMAN_REVIEW |

**heldout_isoquant_run1 vs heldout_isoquant_run2** (same provider, run-to-run): 27 of 286 decisions differ

| Case | Code | Description | Expected | heldout_isoquant_run1 | heldout_isoquant_run2 |
| --- | --- | --- | --- | --- | --- |
| ho_034 | pickup_card | Your card was declined. | STOP | STOP | HUMAN_REVIEW |
| ho_050 | 2002 | Limit Exceeded | PROMPT_CUSTOMER | HUMAN_REVIEW | PROMPT_CUSTOMER |
| ho_110 | YE | Remitting Account Blocked/Frozen | STOP | STOP | HUMAN_REVIEW |
| ho_114 | BT | Acquirer/Beneficiary Unavailable (Timeout) | RETRY_SCHEDULED | HUMAN_REVIEW | RETRY_SCHEDULED |
| ho_115 | BT | Acquirer/Beneficiary Unavailable (Timeout) | STOP | HUMAN_REVIEW | STOP |
| ho_118 | U09 | Reqauth Time Out For Pay | RETRY_SCHEDULED | STOP | RETRY_SCHEDULED |
| ho_123 | U03 | TXN_LIMIT_BREACHED: limit for a single transaction exceeded | STOP | STOP | RETRY_SCHEDULED |
| ho_125 | K1 | TXN_BLOCKED: declined by the remitter bank on security grounds | STOP | STOP | HUMAN_REVIEW |
| ho_127 | ZX | ACCOUNT_INACTIVE | STOP | STOP | HUMAN_REVIEW |
| ho_133 | GATEWAY_ERROR | Payment failed due to a technical error at the bank | RETRY_SCHEDULED | RETRY_SCHEDULED | HUMAN_REVIEW |
| ho_159 | GATEWAY_ERROR | The customer's card or account is blocked | PROMPT_CUSTOMER | PROMPT_CUSTOMER | HUMAN_REVIEW |
| ho_168 | GATEWAY_ERROR | The customer's credit limit has expired and must be renewed | STOP | STOP | HUMAN_REVIEW |
| ho_179 | CARD_BLOCKED | Bank has blocked the customer's card | STOP | HUMAN_REVIEW | STOP |
| ho_193 | INTERNAL_SECURITY_BLOCK | Gateway blocked the payment on security grounds | STOP | HUMAN_REVIEW | STOP |
| ho_217 | TOKEN_EXPIRED | The token has expired and cannot be used | STOP | STOP | HUMAN_REVIEW |
| ho_223 | AUTH_CAPTURE_NOT_ENABLED | Authorization and capture is not enabled for the merchant | HUMAN_REVIEW | PROMPT_CUSTOMER | HUMAN_REVIEW |
| ho_225 | PAYMENT_ORIGIN_NOT_ENABLED | The merchant is not enabled for this payment origin | HUMAN_REVIEW | PROMPT_CUSTOMER | HUMAN_REVIEW |
| ho_242 | 57 | Transaction not permitted to cardholder | PROMPT_CUSTOMER | PROMPT_CUSTOMER | HUMAN_REVIEW |
| ho_255 | 82 | Negative CAM, dCVV, iCVV, or CVV results | STOP | STOP | HUMAN_REVIEW |
| ho_256 | 93 | Transaction cannot be completed, violation of law | STOP | PROMPT_CUSTOMER | HUMAN_REVIEW |
| ho_258 | 94 | Request is identified as a duplicate | STOP | RETRY_ALT_ACQUIRER | HUMAN_REVIEW |
| ho_259 | 94 | Request is identified as a duplicate | STOP | RETRY_SCHEDULED | HUMAN_REVIEW |
| ho_266 | R0 | Stop this payment | STOP | HUMAN_REVIEW | STOP |
| ho_276 | PENDING | Still processing; check the status again after about 15 minutes | HUMAN_REVIEW | RETRY_SCHEDULED | HUMAN_REVIEW |
| ho_279 | GATEWAY_ERROR | Payment is pending; wait for completion | HUMAN_REVIEW | HUMAN_REVIEW | RETRY_ALT_ACQUIRER |
| ho_281 | GATEWAY_ERROR | Transaction is in a deemed state at the bank | HUMAN_REVIEW | PROMPT_CUSTOMER | HUMAN_REVIEW |
| ho_283 | PREVIOUS_ORDER_IN_PROGRESS | A payment with the same order ID is already underway | HUMAN_REVIEW | HUMAN_REVIEW | RETRY_ALT_ACQUIRER |
