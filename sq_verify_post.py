import json, time, urllib.request, websocket, sys

CDP = "http://127.0.0.1:9222"
needle = sys.argv[1] if len(sys.argv) > 1 else "80K handle is gone"

def new_tab(url):
    req = urllib.request.Request(CDP + "/json/new?" + url, method="PUT")
    return json.load(urllib.request.urlopen(req, timeout=15))

t = new_tab("https://www.binance.com/en/square/profile/libertadf")
time.sleep(14)
ws = websocket.create_connection(t["webSocketDebuggerUrl"], timeout=40)
mid = [0]

def send(m, p=None):
    mid[0] += 1
    ws.send(json.dumps({"id": mid[0], "method": m, "params": p or {}}))
    while True:
        r = json.loads(ws.recv())
        if r.get("id") == mid[0]:
            return r.get("result", {})

def ev(e):
    return send("Runtime.evaluate", {"expression": e, "returnByValue": True, "awaitPromise": True}).get("result", {}).get("value")

send("Page.enable"); send("Runtime.enable")
txt = ev("document.body.innerText") or ""
print("URL:", ev("location.href"))
print("LEN:", len(txt))
occ = txt.count(needle)
print("OCCURRENCES(%r): %d" % (needle, occ))
for kw in ["HUMA", "USELESS", "$BTC"]:
    print("  %s -> %d" % (kw, txt.count(kw)))
print("--- first 1500 chars ---")
print(txt[:1500])
ws.close()
print("TABID:", t["id"])