# Known defects

This register records each known defect in the simulator: its ID, the steps to reproduce it, and its impact. Each defect has a test marked `@pytest.mark.known_bug("BUG-n")` that asserts the correct behaviour and fails until BVNK fixes the defect.

## BUG-04: A negative source amount is quoted, and accepting it runs the trade in reverse

**Test:** `tests/test_quote_validation.py::test_negative_source_amount_is_rejected_without_creating_a_quote`

**Steps to reproduce**

Host: `https://qa-simulator.test.bvnk.com`. Every call after the first sends `Authorization: Bearer <access_token>`.

1. `GET /init` to create an account. Note its `access_token`.
2. `GET /api/wallet`. Note the `id` of the ETH wallet and of the TRX wallet.
3. `POST /api/v1/quote` with this body, a valid quote request except for the sign of `amountIn`:

   ```text
   {
     "from": "ETH",
     "to": "TRX",
     "fromWallet": <ETH wallet id>,
     "toWallet": <TRX wallet id>,
     "amountIn": "-1",
     "useMaximum": false,
     "useMinimum": false,
     "reference": "trading-api-test-suite",
     "payInMethod": "wallet",
     "payOutMethod": "wallet"
   }
   ```

4. `PUT /api/v1/quote/accept/<uuid>`, with the `uuid` from step 3.
5. `GET /api/v1/quote/<uuid>` until `quoteStatus` is `PAYMENT_OUT_PROCESSED` and `paymentStatus` is `SUCCESS`.
6. `GET /api/wallet` and compare each wallet's balance with step 2.

**Expected:** the quote request is rejected with 400 or 422, and no quote is created.

**Actual:** on 5 of 5 fresh accounts, on 2026-11-29:

- Step 3 returns 201 and creates a quote in state `PENDING/PENDING` with a source amount of `-1.00000000` ETH, a service fee of `-0.0001`, a positive price (12,289.47 to 12,648.65 TRX per ETH) and a negative output amount (-12,288.244737 to -12,647.383784 TRX). The output amount equals (source amount - service fee) x price. On the one attempt that checked, `GET /api/v1/quote` then listed the quote.
- Step 4 returns 200 with state `ACCEPTED/PROCESSING`.
- The trade reaches settlement, `PAYMENT_OUT_PROCESSED/SUCCESS`.
- At settlement the ETH wallet's balance rises by exactly 1 ETH, the TRX wallet's balance falls by exactly the quote's output amount, and the USDT wallet does not change.

**Impact:** the trade settles in the direction opposite to the one requested: the quote names ETH as the source and TRX as the target, but the account receives 1 ETH and pays TRX. The service fee is negative, so the platform pays the 0.01% instead of keeping it: the account pays 0.9999 x price TRX for 1 ETH, which was 1.23 to 1.26 TRX less than the quoted price in the five reproductions. Not checked: whether a reverse trade can take more TRX than the TRX wallet holds.
