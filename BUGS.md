# Known defects

This register records each known defect in the simulator: its ID, the steps to reproduce it, and its impact. Each defect has a test marked `@pytest.mark.known_bug("BUG-n")` that asserts the correct behaviour and fails until BVNK fixes the defect.

## BUG-01: Two trades from one wallet, both accepted before the first settles, debit the wallet once

**Test:** `tests/test_trade_concurrency.py::test_source_wallet_is_debited_by_both_source_amounts_when_two_trades_overlap`

**Steps to reproduce**

Host: `https://qa-simulator.test.bvnk.com`. Every call after the first sends `Authorization: Bearer <access_token>`. Steps 5 to 7 run one after another, without pause; the overlap comes from both accepts landing inside the first trade's settlement time, not from parallel requests.

1. `GET /init` to create an account. Note its `access_token`.
2. `GET /api/wallet`. Note the `id` and `balance` of the ETH, TRX and USDT wallets.
3. `POST /api/v1/quote` with this body. Note the `uuid` as the first quote.

   ```text
   {
     "from": "ETH",
     "to": "TRX",
     "fromWallet": <ETH wallet id>,
     "toWallet": <TRX wallet id>,
     "amountIn": "1",
     "useMaximum": false,
     "useMinimum": false,
     "reference": "trading-api-test-suite",
     "payInMethod": "wallet",
     "payOutMethod": "wallet"
   }
   ```

4. `POST /api/v1/quote` with the same body, but `"to": "USDT"`, `"toWallet": <USDT wallet id>` and `"amountIn": "2"`. Note the `uuid` as the second quote.
5. `PUT /api/v1/quote/accept/<first quote uuid>`.
6. `PUT /api/v1/quote/accept/<second quote uuid>`.
7. `GET /api/v1/quote/<first quote uuid>`. It must still be in state `ACCEPTED/PROCESSING`, which shows the two trades overlap.
8. `GET /api/v1/quote/<uuid>` for each quote until `quoteStatus` is `PAYMENT_OUT_PROCESSED` and `paymentStatus` is `SUCCESS`.
9. `GET /api/wallet` and compare each wallet's balance with step 2.

**Expected:** the ETH wallet's balance falls by 3, the sum of both source amounts.

**Actual:** on 5 of 5 fresh accounts, on 2026-11-29:

- Steps 3 and 4 return 201 with state `PENDING/PENDING`: 1 ETH → TRX with a service fee of 0.0001, a price of 12,026.32 to 12,916.67 and an output amount of 12,025.113158 to 12,915.375000 TRX; and 2 ETH → USDT with a service fee of 0.0002, a price of 2,756.76 to 2,837.84 and an output amount of 5,512.962162 to 5,675.108108 USDT.
- Steps 5 and 6 each return 200 with state `ACCEPTED/PROCESSING`, 1.2 to 1.7 seconds apart, with one `GET /api/wallet` between them for the available-balance check. Step 7 reads `ACCEPTED/PROCESSING` every time.
- Both trades reach settlement, `PAYMENT_OUT_PROCESSED/SUCCESS`, first seen 5.1 to 7.8 seconds after acceptance.
- The ETH wallet's balance falls by exactly 2, from 3.7 to 1.7: the second trade's source amount. The first trade's 1 ETH debit is absent from the final balance. The TRX wallet rises by exactly the first quote's output amount and the USDT wallet by exactly the second quote's: both credits arrive.
- The reproductions sent `amountIn` as a JSON number. The test sends it as a string, as in step 3, and accepts the two quotes with no call between them, 0.2 seconds apart in the three runs measured; each of its 8 runs on the same day ended the same way, with the ETH wallet 2 lower instead of 3.

**Available balance at acceptance:** in all fifteen reproductions of BUG-01, BUG-02 and BUG-03, each wallet's `balance` and `available` were read before the first accept, straight after each accept and after settlement. Neither field dropped at acceptance: both stayed at their starting values until settlement, then moved together. `available` equalled `balance` in every reading. So acceptance reserves nothing that either field shows.

**Impact:** the account receives both trades' output amounts and pays only for the second: in each reproduction it kept 1 ETH and still received the first trade's 12,025 to 12,915 TRX, so money is created. Inferred, not confirmed: each settlement writes a balance computed from the wallet's balance before either trade settled, so the second write replaces the first (a lost update). Not checked: the balance between the two settlements, which would show whether the first debit was applied and then overwritten; accepts further apart than 1.7 seconds; three or more overlapping trades; other currency pairs; and whether the first trade's debit survives when the second trade settles first.

## BUG-02: Two trades into one wallet, both accepted before the first settles, credit it once

**Test:** `tests/test_trade_concurrency.py::test_target_wallet_is_credited_with_both_output_amounts_when_two_trades_overlap`

**Steps to reproduce**

The host, token and timing are as in BUG-01.

1. `GET /init` to create an account. Note its `access_token`.
2. `GET /api/wallet`. Note the `id` and `balance` of the ETH, TRX and USDT wallets.
3. `POST /api/v1/quote` with BUG-01's body: 1 ETH → TRX. Note the `uuid` as the first quote.
4. `POST /api/v1/quote` with the same body, but `"from": "USDT"`, `"fromWallet": <USDT wallet id>` and `"amountIn": "100"`. Note the `uuid` as the second quote.
5. `PUT /api/v1/quote/accept/<first quote uuid>`.
6. `PUT /api/v1/quote/accept/<second quote uuid>`.
7. `GET /api/v1/quote/<first quote uuid>`. It must still be in state `ACCEPTED/PROCESSING`, which shows the two trades overlap.
8. `GET /api/v1/quote/<uuid>` for each quote until `quoteStatus` is `PAYMENT_OUT_PROCESSED` and `paymentStatus` is `SUCCESS`.
9. `GET /api/wallet` and compare each wallet's balance with step 2.

**Expected:** the TRX wallet's balance rises by the sum of both quotes' output amounts.

**Actual:** on 5 of 5 fresh accounts, on 2026-11-29:

- Steps 3 and 4 return 201 with state `PENDING/PENDING`: 1 ETH → TRX with a service fee of 0.0001, a price of 12,052.63 to 13,138.89 and an output amount of 12,051.426316 to 13,137.575000 TRX; and 100 USDT → TRX with a service fee of 0.01, a price of 4.36190476 to 4.49514563 and an output amount of 436.146857 to 449.469612 TRX.
- Steps 5 and 6 each return 200 with state `ACCEPTED/PROCESSING`, 1.1 to 1.2 seconds apart, with one `GET /api/wallet` between them for the available-balance check. Step 7 reads `ACCEPTED/PROCESSING` every time.
- Both trades reach settlement, `PAYMENT_OUT_PROCESSED/SUCCESS`, first seen 5.4 to 6.4 seconds after acceptance.
- The TRX wallet's balance rises by exactly the second quote's output amount, 436.146857 to 449.469612 TRX. The first quote's 12,051 to 13,138 TRX is absent from the final balance. The ETH wallet falls by exactly 1 and the USDT wallet by exactly 100: both debits are taken.
- Neither `balance` nor `available` dropped at acceptance; see BUG-01.
- The reproductions sent `amountIn` as a JSON number. The test sends it as a string and accepts the two quotes with no call between them, 0.2 to 0.3 seconds apart in the three runs measured; each of its 8 runs on the same day ended the same way, with only the second quote's output amount credited.

**Impact:** the account pays for both trades and receives only the second's output amount: in each reproduction it lost 1 ETH, and the 12,051 to 13,138 TRX it bought was not in its TRX wallet once both trades had settled. Inferred, not confirmed: the same lost update as BUG-01, on the target wallet. Not checked: the same limits as BUG-01.

## BUG-03: A quote accepted after its funds were spent elsewhere still settles, leaving a negative balance

**Test:** `tests/test_trade_concurrency.py::test_quote_accepted_after_its_funds_were_spent_does_not_settle_or_leave_a_negative_balance`

**Steps to reproduce**

The host and token are as in BUG-01. Step 7 must land inside the stale quote's 20-second acceptance window.

1. `GET /init` to create an account. Note its `access_token`.
2. `GET /api/wallet`. Note the `id` and `balance` of the ETH, TRX and USDT wallets. The ETH wallet holds 3.7.
3. `POST /api/v1/quote` with BUG-01's body, but `"to": "USDT"`, `"toWallet": <USDT wallet id>` and `"amountIn": "3"`. Note the `uuid` as the stale quote.
4. `POST /api/v1/quote` with BUG-01's body, but `"amountIn": "3"`. Note the `uuid` as the spending quote.
5. `PUT /api/v1/quote/accept/<spending quote uuid>`.
6. `GET /api/v1/quote/<spending quote uuid>` until it is `PAYMENT_OUT_PROCESSED/SUCCESS`. `GET /api/wallet`: the ETH wallet now holds 0.7, less than the stale quote's 3.
7. `PUT /api/v1/quote/accept/<stale quote uuid>`.
8. `GET /api/v1/quote/<stale quote uuid>` until it reaches a final state.
9. `GET /api/wallet` and compare each wallet's balance with step 6.

**Expected:** step 7 is rejected, or the stale quote ends in a final state other than settled. Either way no wallet balance goes negative, and no balance moves after step 6. The simulator has never returned a correct response here, so no status code is expected; the test accepts a rejection with 400, 409, 412 or 422.

**Actual:** on 5 of 5 fresh accounts, on 2026-11-29:

- Steps 3 and 4 return 201 with state `PENDING/PENDING`: the stale quote, 3 ETH → USDT, with a service fee of 0.0003, a price of 2,710.53 to 2,810.81 and an output amount of 8,130.765789 to 8,431.589189 USDT; and the spending quote, 3 ETH → TRX, with a service fee of 0.0003, a price of 12,324.32 to 12,702.70 and an output amount of 36,969.275676 to 38,104.297297 TRX.
- Step 5 returns 200 with state `ACCEPTED/PROCESSING`; the spending trade reaches settlement 5.4 to 5.5 seconds later, and the ETH wallet falls from 3.7 to 0.7.
- Step 7, 7.4 to 8.8 seconds after the stale quote was created, returns 200 with state `ACCEPTED/PROCESSING`.
- The stale trade reaches settlement, `PAYMENT_OUT_PROCESSED/SUCCESS`, first seen 5.1 to 5.8 seconds after acceptance.
- The ETH wallet's balance falls from 0.7 to -2.3. The USDT wallet rises by exactly the stale quote's output amount. The TRX wallet does not change after step 6.
- The reproductions sent `amountIn` as a JSON number. The test sends it as a string and accepts the stale quote 5.8 to 6.3 seconds after requesting it in the three runs measured; each of its 8 runs on the same day left the ETH wallet at -2.3.

**Available balance at acceptance:** straight after step 7, the ETH wallet's `balance` and `available` both read 0.7, less than the stale quote's 3. Acceptance neither refused the quote for want of funds nor reserved any; the same held for every acceptance in BUG-01 and BUG-02.

**Impact:** an account can spend funds it no longer holds: in each reproduction it received 8,131 to 8,432 USDT for 3 ETH when its ETH wallet held 0.7, and its ETH wallet was left at -2.3. Inferred, not confirmed: funds are checked only when a quote is created, not at acceptance or at settlement. Not checked: whether a wallet with a negative balance can still be quoted or traded from, how far below zero a balance can go, and a stale quote accepted while the spending trade is still processing, which would mix this defect with BUG-01.

## BUG-04: A negative source amount is quoted, and accepting it runs the trade in reverse

**Test:** `tests/test_quote_validation.py::test_invalid_quote_request_is_rejected_without_creating_a_quote[negative-source-amount]`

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

## BUG-05: A same-currency quote (ETH → ETH) is accepted and credits money with no debit

**Test:** `tests/test_quote_validation.py::test_invalid_quote_request_is_rejected_without_creating_a_quote[same-source-and-target-currency]`

**Steps to reproduce**

The host and token are as in BUG-04.

1. `GET /init` to create an account. Note its `access_token`.
2. `GET /api/wallet`. Note the `id` and `balance` of the ETH, TRX and USDT wallets.
3. `POST /api/v1/quote` with BUG-04's body, but `"to": "ETH"`, `"toWallet": <ETH wallet id>` and `"amountIn": "1"`: the ETH wallet on both sides.
4. `PUT /api/v1/quote/accept/<uuid>`, with the `uuid` from step 3.
5. `GET /api/v1/quote/<uuid>` until `quoteStatus` is `PAYMENT_OUT_PROCESSED` and `paymentStatus` is `SUCCESS`.
6. `GET /api/wallet` and compare each wallet's balance with step 2.

**Expected:** the quote request is rejected with 400 or 422, and no quote is created.

**Actual:** on 5 of 5 fresh accounts, on 2026-11-29:

- Step 3 returns 201 and creates a quote in state `PENDING/PENDING` with a source amount of `1.00000000` ETH, a service fee of `0.0001`, a price of `1.00000000` ETH per ETH in four attempts and `1.02777778` in one, and an output amount of `0.99990000` or `1.02767500` ETH. The output amount equals (source amount - service fee) x price, to ETH's 8 decimal places. `GET /api/v1/quote` then listed the quote every time.
- Step 4 returns 200 with state `ACCEPTED/PROCESSING`.
- The trade reaches settlement, `PAYMENT_OUT_PROCESSED/SUCCESS`, first seen 5.1 to 5.3 seconds after acceptance.
- The ETH wallet's balance rises from 3.7 by exactly the quote's output amount, 0.9999 or 1.027675 ETH. The 1 ETH source amount is absent from the final balance. The TRX and USDT wallets do not change.
- The test stops at step 3. In its 7 saved runs the same day the request returned 201 every time, with an output amount of 0.9999 ETH five times, 1.02692432 once and 0.97287568 once.

**Impact:** a trade between a wallet and itself creates money: in each reproduction the ETH wallet ended 0.9999 to 1.027675 ETH above its starting balance, with no debit in it. The price of ETH in ETH is also not always 1: the test's runs saw an output amount below 0.9999 as well as above it. Inferred, not confirmed: settlement writes the debit and the credit to the same wallet, each computed from its balance before the trade, so the credit replaces the debit (the lost update of BUG-01). Not checked: TRX → TRX and USDT → USDT; a quote by target amount; a source amount above the wallet's balance; and whether the gain repeats on further trades.

## BUG-06: A source amount below the currency's precision is quoted as zero, and accepting it credits the target with nothing debited

**Test:** `tests/test_quote_validation.py::test_invalid_quote_request_is_rejected_without_creating_a_quote[source-amount-below-the-currency-precision]`

**Steps to reproduce**

The host and token are as in BUG-04.

1. `GET /init` to create an account. Note its `access_token`.
2. `GET /api/wallet`. Note the `id` and `balance` of the ETH, TRX and USDT wallets.
3. `POST /api/v1/quote` with BUG-04's body, but `"amountIn": "0.000000001"`: a tenth of ETH's smallest unit, as ETH has 8 decimal places.
4. `PUT /api/v1/quote/accept/<uuid>`, with the `uuid` from step 3.
5. `GET /api/v1/quote/<uuid>` until `quoteStatus` is `PAYMENT_OUT_PROCESSED` and `paymentStatus` is `SUCCESS`.
6. `GET /api/wallet` and compare each wallet's balance with step 2.

**Expected:** the quote request is rejected with 400 or 422, and no quote is created.

**Actual:** on 5 of 5 fresh accounts, on 2026-11-29:

- Step 3 returns 201 and creates a quote in state `PENDING/PENDING` with a source amount of `0E-8` ETH, zero at ETH's 8 decimal places; a service fee of `1E-13`, which is 0.01% of the 0.000000001 sent, not of the quoted zero; a price of 12,351.35 to 12,783.78 TRX per ETH; and an output amount of `0.000012` or `0.000013` TRX. The output amount equals the 0.000000001 sent x price, rounded to TRX's 6 decimal places; the service fee would move it by about 0.000000001 TRX, too little to show. `GET /api/v1/quote` then listed the quote every time.
- Step 4 returns 200 with state `ACCEPTED/PROCESSING`.
- The trade reaches settlement, `PAYMENT_OUT_PROCESSED/SUCCESS`, first seen 5.0 to 5.3 seconds after acceptance.
- The TRX wallet's balance rises by exactly the quote's output amount, 0.000012 or 0.000013 TRX. The ETH and USDT wallets do not change.
- The test stops at step 3. In its 7 saved runs the same day the request returned 201 every time, with a source amount of zero and an output amount of 0.000012 or 0.000013 TRX.

**Impact:** the account receives TRX and pays no ETH, so each such trade creates money: 0.000012 to 0.000013 TRX in each reproduction. Inferred, not confirmed: the simulator prices the quote from the amount as sent but debits the source amount rounded to ETH's precision, which is zero. Not checked: whether the gain repeats on further trades; an amount with a sub-precision part above zero at ETH's precision, such as 1.000000009; other source currencies; and a target amount below the target currency's precision.

## BUG-07: A quote by target amount (ETH → 1000 TRX) reports its price as source units per target unit, the inverse of the price on a quote by source amount

**Test:** `tests/test_quote_pricing.py::test_target_amount_quote_price_is_target_units_per_source_unit`

**Steps to reproduce**

The host and token are as in BUG-04.

1. `GET /init` to create an account. Note its `access_token`.
2. `GET /api/wallet`. Note the `id` and `balance` of the ETH, TRX and USDT wallets.
3. `POST /api/v1/quote` with BUG-04's body, but `"amountOut": "1000"` in place of `amountIn`: a request to buy exactly 1000 TRX with ETH. Note the `uuid`.
4. `PUT /api/v1/quote/accept/<uuid>`.
5. `GET /api/v1/quote/<uuid>` until `quoteStatus` is `PAYMENT_OUT_PROCESSED` and `paymentStatus` is `SUCCESS`.
6. `GET /api/wallet` and compare each wallet's balance with step 2.

**Expected:** the quote's `price` is TRX per ETH, the units of the target currency that one unit of the source currency buys, as on a quote by source amount for the same pair: 12,026.32 to 13,138.89 in the reproductions of BUG-01 to BUG-04. The 1000 TRX then equals (source amount - service fee) x price, within rounding.

**Actual:** on 5 of 5 fresh accounts, on 2026-11-30:

- Step 3 returns 201 and creates a quote in state `PENDING/PENDING` with a source amount of `0.07957785` ETH, an output amount of `1000.000000` TRX, a service fee of `0.000007956989247311827956989247313` and a price of `0.00007957`. All four values were the same every time. `netPrice` and `grossPrice` repeat the price.
- `0.00007957` is ETH per TRX: 1000 x 0.0000795698... is 0.0795698..., the source amount less the service fee. Read as TRX per ETH, (source amount - service fee) x price gives 0.0000063 TRX, not 1000. The price that fits is 12,567.57.
- Step 4 returns 200 with state `ACCEPTED/PROCESSING`.
- The trade reaches settlement, `PAYMENT_OUT_PROCESSED/SUCCESS`, first seen 5.9 to 7.1 seconds after acceptance, read about once a second. The settled quote still reports a price of `0.00007957`.
- The TRX wallet's balance rises by exactly 1000 and the ETH wallet's falls by exactly 0.07957785. The USDT wallet does not change. The money moves as quoted; only the price is wrong.
- The test stops at step 3. In its 3 runs the same day the quote carried the same source amount, service fee and price, and the failure showed a difference of +999.99999367 TRX. A failure with any other difference is a different fault.

**Impact:** no money is lost in the trade, but `price` means opposite things on ETH → TRX: TRX per ETH when the request names the source amount, ETH per TRX when it names the target amount. An integration that works out or reconciles amounts from `price`, as output amount = (source amount - service fee) x price, is wrong on this quote by a factor of about 158 million. Inferred, not confirmed: the simulator works out the source amount as the target amount x a price in ETH per TRX, and reports that price without inverting it. Not checked: other pairs, other target amounts, and a quote by target amount from TRX to ETH.
