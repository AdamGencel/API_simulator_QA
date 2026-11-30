# Currency trading

End-to-end tests for a simulated slice of BVNK's customer API, where an account exchanges one currency for another between its own wallets.

## Language

**Account**:
One simulated customer, with its own access token and its own wallets.
_Avoid_: User, customer, client

**Wallet**:
An account's holding of one currency, with its own balance.
_Avoid_: Balance, purse

**Price**:
The units of the target currency a quote gives for one unit of the source currency.
_Avoid_: Rate, exchange rate

**Quote**:
A priced offer to exchange a stated amount of one currency for another, valid for 20 seconds unless accepted.
_Avoid_: Offer, rate request

**State**:
A quote's place in its lifecycle: its quote status and payment status read together, such as `ACCEPTED/PROCESSING`.
_Avoid_: Status, for the pair

**Trade**:
A quote the account has accepted, from acceptance until settlement.
_Avoid_: Conversion, exchange, swap, transaction

**Service fee**:
The 0.01% of a trade's source amount the platform keeps, taken before the remainder is exchanged.
_Avoid_: Commission, spread, charge

**Settlement**:
The point at which a trade's wallet balances move, about 5 seconds after acceptance.
_Avoid_: Completion, execution

**Known defect**:
A simulator behaviour that breaks a stated rule or loses money, recorded with a bug ID and tested for the correct behaviour.
_Avoid_: Known issue, expected failure

**Simulator unavailable**:
The simulator's load balancer answering 502, 503 or 504 because the simulator behind it is down. A test it ends is neither a known defect nor an unexpected failure.
_Avoid_: Flaky, server error
