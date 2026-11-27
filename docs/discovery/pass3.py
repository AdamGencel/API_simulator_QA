import time, json, uuid
from sim import *

def brief(p, n=230):
    if isinstance(p, dict) and "uuid" in p:
        return {k: p[k] for k in ["from", "to", "amountIn", "amountOut", "price", "fee", "quoteStatus", "paymentStatus"]}
    s = json.dumps(p) if not isinstance(p, str) else p
    return s[:n] + ("…" if len(s) > n else "")

def probe(label, *a, **k):
    s, p, _ = call(*a, **k)
    print(f"{label:<58} -> {s} {brief(p)}")
    return s, p

A, _ = init(); B, _ = init()
wa, wb = wallets(A), wallets(B)
print("A wallets:", {c: w["id"] for c, w in wa.items()}, "| B wallets:", {c: w["id"] for c, w in wb.items()}, "| tokens distinct:", A != B)

print("\n## A. AUTH")
for label, kw in [("no header", {}), ("garbage token", {"token": "nope"}), ("Basic scheme", {"raw_auth": "Basic abc"}), ("empty bearer", {"raw_auth": "Bearer "}), ("token w/o scheme", {"raw_auth": A})]:
    probe(f"GET /api/wallet [{label}]", "GET", "/api/wallet", **kw)
for m, p in [("POST", "/echo"), ("GET", f"/api/wallet/{wa['ETH']['id']}"), ("GET", "/api/v1/quote"), ("POST", "/api/v1/quote"), ("GET", f"/api/v1/quote/{uuid.uuid4()}"), ("PUT", f"/api/v1/quote/accept/{uuid.uuid4()}")]:
    probe(f"{m} {p[:30]} [no header]", m, p)

print("\n## B. NOT FOUND / BAD IDS")
probe("wallet 99999999", "GET", "/api/wallet/99999999", A)
probe("wallet 0", "GET", "/api/wallet/0", A)
probe("wallet -1", "GET", "/api/wallet/-1", A)
probe("wallet abc", "GET", "/api/wallet/abc", A)
probe("quote random uuid", "GET", f"/api/v1/quote/{uuid.uuid4()}", A)
probe("quote not-a-uuid", "GET", "/api/v1/quote/not-a-uuid", A)
probe("accept random uuid", "PUT", f"/api/v1/quote/accept/{uuid.uuid4()}", A)

print("\n## H. PAGINATION")
for qs in ["max_count=1", "offset=1", "offset=1&max_count=1", "offset=3", "max_count=0", "max_count=-1", "offset=-1", "max_count=abc"]:
    s, p, _ = call("GET", f"/api/wallet?{qs}", A)
    print(f"{qs:<24} -> {s}", [w["currency"]["code"] for w in p] if isinstance(p, list) else brief(p))

print("\n## D. QUOTE VALIDATION (account A)")
def q(label, **over):
    frm, to = over.pop("frm", "ETH"), over.pop("to", "TRX")
    drop = over.pop("drop", [])
    amount_in = over.pop("amount_in", 1)
    b = quote_body(wa, frm, to, amount_in=amount_in, **over)
    for d in drop: b.pop(d, None)
    return probe(label, "POST", "/api/v1/quote", A, b)
q("amountIn 0", amount_in=0)
q("amountIn -1", amount_in=-1)
q("amountIn '1' (string)", amount_in="1")
q("amountIn 'abc'", amount_in="abc")
q("amountIn 0.000000001 (below 8dp)", amount_in=0.000000001)
q("amountIn 1.123456789 (9dp)", amount_in="1.123456789")
q("amountIn 100 ETH (balance 3.7)", amount_in=100)
q("amountIn 3.7 ETH (exact balance)", amount_in="3.7")
q("neither amountIn nor amountOut", amount_in=None)
q("amountOut only 1000 TRX", amount_in=None, amountOut=1000)
q("both amountIn and amountOut", amountOut=5)
q("useMaximum true", useMaximum=True)
q("useMaximum true, no amount", amount_in=None, useMaximum=True)
q("useMinimum true, no amount", amount_in=None, useMinimum=True)
q("payInMethod 'bank'", payInMethod="bank")
q("reference ''", reference="")
q("missing reference", drop=["reference"])
q("missing fromWallet", drop=["fromWallet"])
q("extra unknown field", hacker=True)
probe("same currency ETH->ETH", "POST", "/api/v1/quote", A, dict(quote_body(wa, "ETH", "TRX", 1), to="ETH", toWallet=wa["ETH"]["id"]))
probe("unknown currency XXX", "POST", "/api/v1/quote", A, dict(quote_body(wa, "ETH", "TRX", 1), to="XXX"))
probe("lowercase eth", "POST", "/api/v1/quote", A, dict(quote_body(wa, "ETH", "TRX", 1), **{"from": "eth"}))
probe("from=ETH but fromWallet=TRX wallet", "POST", "/api/v1/quote", A, dict(quote_body(wa, "ETH", "TRX", 1), fromWallet=wa["TRX"]["id"]))
probe("to=TRX but toWallet=USDT wallet", "POST", "/api/v1/quote", A, dict(quote_body(wa, "ETH", "TRX", 1), toWallet=wa["USDT"]["id"]))
probe("USDT->ETH 100 (other pair)", "POST", "/api/v1/quote", A, quote_body(wa, "USDT", "ETH", 100))
probe("empty body {}", "POST", "/api/v1/quote", A, {})

print("\n## C. CROSS-ACCOUNT (B attacks A)")
s, qa = probe("A creates quote", "POST", "/api/v1/quote", A, quote_body(wa, "ETH", "TRX", 1))
probe("B reads A's wallet", "GET", f"/api/wallet/{wa['ETH']['id']}", B)
probe("B reads A's quote", "GET", f"/api/v1/quote/{qa['uuid']}", B)
probe("B accepts A's quote", "PUT", f"/api/v1/quote/accept/{qa['uuid']}", B)
probe("B quotes from A's ETH wallet to B's TRX", "POST", "/api/v1/quote", B, dict(quote_body(wb, "ETH", "TRX", 1), fromWallet=wa["ETH"]["id"]))
probe("B quotes from B's ETH to A's TRX wallet", "POST", "/api/v1/quote", B, dict(quote_body(wb, "ETH", "TRX", 1), toWallet=wa["TRX"]["id"]))
s, lb, _ = call("GET", "/api/v1/quote", B); print("B's quote list size:", len(lb) if isinstance(lb, list) else lb, "| wallet ids referenced:", [(x["usePayInMethod"]["id"], x["usePayOutMethod"]["id"], x["quoteStatus"]) for x in lb] if isinstance(lb, list) else "")
print("A balances untouched:", balances(A))

print("\n## E. DOUBLE ACCEPT (account A, the quote above)")
probe("first accept", "PUT", f"/api/v1/quote/accept/{qa['uuid']}", A)
probe("second accept immediately", "PUT", f"/api/v1/quote/accept/{qa['uuid']}", A)
probe("POST instead of PUT on accept", "POST", f"/api/v1/quote/accept/{qa['uuid']}", A)
time.sleep(8)
probe("third accept after settlement", "PUT", f"/api/v1/quote/accept/{qa['uuid']}", A)
print("A balances after (expect ETH 2.7):", balances(A))

print("\n## F. OVERSPEND (account B: two 3-ETH quotes, balance 3.7)")
s, q1 = probe("quote 1: 3 ETH", "POST", "/api/v1/quote", B, quote_body(wb, "ETH", "TRX", 3))
s, q2 = probe("quote 2: 3 ETH", "POST", "/api/v1/quote", B, quote_body(wb, "ETH", "USDT", 3))
print("prices differ between consecutive quotes?", q1.get("price"), "vs later ETH->TRX:", call("POST", "/api/v1/quote", B, quote_body(wb, "ETH", "TRX", 3))[1].get("price"))
probe("accept quote 1", "PUT", f"/api/v1/quote/accept/{q1['uuid']}", B)
print("B balances right after accept 1:", balances(B))
probe("accept quote 2 (should fail)", "PUT", f"/api/v1/quote/accept/{q2['uuid']}", B)
time.sleep(8)
print("B balances after settle:", balances(B))
print("quote 2 state:", brief(call("GET", f"/api/v1/quote/{q2['uuid']}", B)[1]))

print("\n## G. EXPIRY (account A)")
s, qe = probe("create quote", "POST", "/api/v1/quote", A, quote_body(wa, "TRX", "USDT", 420))
print("expiry - created (s):", qe["acceptanceExpiryDate"] - qe["dateCreated"])
bal0 = balances(A)
for wait in (18, 4):
    time.sleep(wait)
    g = call("GET", f"/api/v1/quote/{qe['uuid']}", A)[1]
    print(f"  now-created={int(time.time()) - qe['dateCreated']}s status={g['quoteStatus']}/{g['paymentStatus']} lastUpdated-created={g['lastUpdated'] - g['dateCreated']}")
s, pe = probe("accept expired quote", "PUT", f"/api/v1/quote/accept/{qe['uuid']}", A)
time.sleep(8)
g = call("GET", f"/api/v1/quote/{qe['uuid']}", A)[1]
print("  state 8s later:", g["quoteStatus"], g["paymentStatus"], "| balances changed:", {k: (bal0[k], v) for k, v in balances(A).items() if v != bal0[k]} or "no")
print("A quote statuses in list:", [(x["quoteStatus"], x["paymentStatus"]) for x in call("GET", "/api/v1/quote", A)[1]])
