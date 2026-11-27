import time
from decimal import Decimal as D
from sim import *

KEYS = ["amountIn", "amountDue", "amountOut", "price", "netPrice", "grossPrice", "amountInGross", "amountInNet", "fee", "quoteStatus", "paymentStatus"]

def trade(token, frm, to, amount, poll_s=45):
    ws = wallets(token); before = balances(token)
    s, q, _ = call("POST", "/api/v1/quote", token, quote_body(ws, frm, to, amount_in=amount))
    print(f"\n=== {amount} {frm}->{to}: create HTTP {s}")
    if s != 201: print(q); return
    print({k: q[k] for k in KEYS}, "fees:", q["fees"])
    price, ain, fee = D(q["price"]), D(q["amountIn"]), D(q["fee"])
    print("  fee / amountIn =", fee / ain, "| amountIn*price =", ain * price, "| *(1-0.0001) =", ain * price * D("0.9999"), "| (amountIn-fee)*price =", (ain - fee) * price)
    t0 = time.time()
    s, a, _ = call("PUT", f"/api/v1/quote/accept/{q['uuid']}", token)
    print(f"  accept HTTP {s}: quoteStatus={a.get('quoteStatus')} paymentStatus={a.get('paymentStatus')}")
    last = None
    while time.time() - t0 < poll_s:
        _, g, _ = call("GET", f"/api/v1/quote/{q['uuid']}", token)
        bal = balances(token)
        state = (g["quoteStatus"], g["paymentStatus"], g["paymentReceiptDate"], tuple((k, bal[k]) for k in bal if bal[k] != before[k]))
        if state != last:
            print(f"  t+{time.time()-t0:5.1f}s", state); last = state
        if g["paymentStatus"] not in ("PENDING", "PROCESSING") and state[3]: break
        time.sleep(1)
    after = balances(token)
    for c in after:
        if after[c] != before[c]:
            print(f"  {c}: balance {before[c][0]} -> {after[c][0]} (delta {D(after[c][0]) - D(before[c][0])}), available {before[c][1]} -> {after[c][1]}")
    _, g, _ = call("GET", f"/api/v1/quote/{q['uuid']}", token)
    print("  final:", {k: g[k] for k in ["quoteStatus", "paymentStatus", "acceptanceDate", "paymentReceiptDate", "payInLegs", "lastUpdated"]})

token, _ = init()
print("start balances:", balances(token))
trade(token, "ETH", "TRX", 1)
trade(token, "TRX", "USDT", 420)
trade(token, "TRX", "ETH", 987)
print("\nend balances:", balances(token))
