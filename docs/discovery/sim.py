"""Throwaway discovery helper for the BVNK QA simulator. Not part of the deliverable."""
import json, time, urllib.request, urllib.error

BASE = "https://qa-simulator.test.bvnk.com"

def call(method, path, token=None, body=None, raw_auth=None):
    headers = {"Accept": "application/json"}
    if token: headers["Authorization"] = f"Bearer {token}"
    if raw_auth is not None: headers["Authorization"] = raw_auth
    data = None
    if body is not None:
        data = json.dumps(body).encode(); headers["Content-Type"] = "application/json"
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=headers)
    t = time.time()
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            status, text = r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        status, text = e.code, e.read().decode()
    ms = int((time.time() - t) * 1000)
    try: payload = json.loads(text)
    except Exception: payload = text[:300]
    return status, payload, ms

def init():
    s, p, _ = call("GET", "/init")
    assert s == 200, (s, p)
    return p["access_token"], p

def wallets(token):
    s, p, _ = call("GET", "/api/wallet?max_count=100", token)
    return {w["currency"]["code"]: w for w in p}

def balances(token):
    return {c: (w["balance"], w["available"]) for c, w in wallets(token).items()}

def quote_body(ws, frm, to, amount_in=None, amount_out=None, **over):
    b = {"from": frm, "to": to, "fromWallet": ws[frm]["id"], "toWallet": ws[to]["id"],
         "useMaximum": False, "useMinimum": False, "reference": "discovery",
         "payInMethod": "wallet", "payOutMethod": "wallet"}
    if amount_in is not None: b["amountIn"] = amount_in
    if amount_out is not None: b["amountOut"] = amount_out
    b.update(over)
    return b

def show(label, status, payload, ms=None):
    print(f"\n--- {label}: HTTP {status}" + (f" ({ms} ms)" if ms is not None else ""))
    print(json.dumps(payload, indent=1) if not isinstance(payload, str) else payload)
