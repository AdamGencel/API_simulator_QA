import json, time
from sim import *

show("health", *call("GET", "/health"))
token, initp = init()
masked = dict(initp, access_token=initp["access_token"][:6] + "…(%d chars)" % len(initp["access_token"]))
show("init", 200, masked)
print("now:", int(time.time()), "expiry - now (h):", round((initp["expiry"] / (1000 if initp["expiry"] > 1e11 else 1) - time.time()) / 3600, 2))
show("echo with body", *call("POST", "/echo", token, {"hello": "world"}))
show("echo no body", *call("POST", "/echo", token))

s, ws_list, ms = call("GET", "/api/wallet", token)
print(f"\n--- wallet list default: HTTP {s}, {len(ws_list)} wallets ({ms} ms)")
s, ws_all, _ = call("GET", "/api/wallet?max_count=100", token)
print(f"--- wallet list max_count=100: {len(ws_all)} wallets")
for w in ws_all:
    c = w["currency"]
    print(f"  id={w['id']} {c['code']:<6} fiat={c['fiat']} qPrec={c['quantityPrecision']} pPrec={c['pricePrecision']} balance={w['balance']} available={w['available']} status={w['status']}")
show("first wallet full", 200, ws_all[0])
show("single wallet", *call("GET", f"/api/wallet/{ws_all[0]['id']}", token)[:2])
show("quote list (empty?)", *call("GET", "/api/v1/quote", token))

ws = wallets(token)
before = balances(token)
s, q, ms = call("POST", "/api/v1/quote", token, quote_body(ws, "ETH", "TRX", amount_in=1))
show("create quote 1 ETH->TRX", s, q, ms)
if s == 201:
    print("now(ms):", int(time.time() * 1000), "acceptanceExpiry - now (s):", round((q["acceptanceExpiryDate"] - time.time() * 1000) / 1000, 2))
    show("get quote before accept", *call("GET", f"/api/v1/quote/{q['uuid']}", token)[:2])
    print("\nbalances after create (before accept):", {k: v for k, v in balances(token).items() if v != before[k]} or "unchanged")
    s2, a, ms = call("PUT", f"/api/v1/quote/accept/{q['uuid']}", token)
    show("accept", s2, a, ms)
    if isinstance(a, dict) and isinstance(q, dict):
        print("\nfields changed by accept:", {k: (q.get(k), a.get(k)) for k in a if a.get(k) != q.get(k)})
    after = balances(token)
    print("\nbalance changes:", {k: (before[k], after[k]) for k in after if after[k] != before[k]})
    s3, g, _ = call("GET", f"/api/v1/quote/{q['uuid']}", token)
    print("get after accept differs from accept response:", {k: (a.get(k), g.get(k)) for k in g if g.get(k) != a.get(k)} or "identical")
    s4, lst, _ = call("GET", "/api/v1/quote", token)
    print("quote list length now:", len(lst) if isinstance(lst, list) else lst)
