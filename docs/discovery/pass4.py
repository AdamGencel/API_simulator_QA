import time
from decimal import Decimal as D
from sim import *

def settle(token, uuids, timeout=20):
    t = time.time()
    while time.time() - t < timeout:
        st = [call("GET", f"/api/v1/quote/{u}", token)[1] for u in uuids]
        if all(x["paymentStatus"] not in ("PENDING", "PROCESSING") for x in st): return [(x["quoteStatus"], x["paymentStatus"]) for x in st]
        time.sleep(1)
    return [(x["quoteStatus"], x["paymentStatus"]) for x in st]

def deltas(b0, b1):
    return {c: str(D(b1[c][0]) - D(b0[c][0])) for c in b1 if D(b1[c][0]) != D(b0[c][0])} or "none"

def scenario(label, bodies_fn, gap=0):
    t, _ = init(); ws = wallets(t); b0 = balances(t)
    print(f"\n## {label}")
    us = []
    for b in bodies_fn(ws):
        s, q, _ = call("POST", "/api/v1/quote", t, b)
        print(f"  quote -> {s}", {k: q[k] for k in ["from", "to", "amountIn", "amountDue", "amountOut", "price", "fee"]} if s == 201 else q)
        if s != 201: continue
        s, a, _ = call("PUT", f"/api/v1/quote/accept/{q['uuid']}", t)
        print(f"  accept -> {s}", (a.get("quoteStatus"), a.get("paymentStatus")) if s == 200 else a)
        if s == 200: us.append(q["uuid"])
        if gap: print("   settled:", settle(t, [q["uuid"]]), "balances:", {c: v[0] for c, v in balances(t).items()})
    print("  final states:", settle(t, us))
    time.sleep(1)
    print("  balance deltas:", deltas(b0, balances(t)), "| final:", {c: v[0] for c, v in balances(t).items()})

scenario("a. accept NEGATIVE amountIn (-1 ETH -> TRX)", lambda ws: [quote_body(ws, "ETH", "TRX", -1)])
scenario("b. accept SAME-CURRENCY quote (1 ETH -> ETH)", lambda ws: [dict(quote_body(ws, "ETH", "TRX", 1), to="ETH", toWallet=ws["ETH"]["id"])])
scenario("c. accept SUB-PRECISION amountIn (1e-9 ETH -> TRX)", lambda ws: [quote_body(ws, "ETH", "TRX", 0.000000001)])
scenario("d. two overlapping 1-ETH trades, funds sufficient (expect ETH -2)", lambda ws: [quote_body(ws, "ETH", "TRX", 1), quote_body(ws, "ETH", "USDT", 1)])
scenario("e. two overlapping trades INTO the same wallet (expect both TRX credits)", lambda ws: [quote_body(ws, "ETH", "TRX", 1), quote_body(ws, "USDT", "TRX", 100)])
scenario("f. two 3-ETH trades SEQUENTIAL, each settled first (2nd should fail)", lambda ws: [quote_body(ws, "ETH", "TRX", 3), quote_body(ws, "ETH", "USDT", 3)], gap=1)
scenario("g. amountOut-driven quote (ETH -> exactly 1000 TRX)", lambda ws: [quote_body(ws, "ETH", "TRX", amount_out=1000)])

# h. quote created while funds sufficient, accepted after funds are gone
t, _ = init(); ws = wallets(t); b0 = balances(t)
print("\n## h. quote 3 ETH, then spend 3 ETH elsewhere and settle, then accept the stale quote")
_, stale, _ = call("POST", "/api/v1/quote", t, quote_body(ws, "ETH", "USDT", 3))
_, q, _ = call("POST", "/api/v1/quote", t, quote_body(ws, "ETH", "TRX", 3))
call("PUT", f"/api/v1/quote/accept/{q['uuid']}", t); print("  first settled:", settle(t, [q["uuid"]]), {c: v[0] for c, v in balances(t).items()})
s, a, _ = call("PUT", f"/api/v1/quote/accept/{stale['uuid']}", t)
print(f"  accept stale -> {s}", (a.get("quoteStatus"), a.get("paymentStatus")) if s == 200 else a)
if s == 200: print("  settled:", settle(t, [stale["uuid"]]))
time.sleep(1); print("  balance deltas:", deltas(b0, balances(t)), "| final:", {c: v[0] for c, v in balances(t).items()})
