import json, time, urllib.request, websocket
CDP = "http://127.0.0.1:9222"
TAG = "BTC"

d = json.load(urllib.request.urlopen(f"{CDP}/json/list", timeout=10))
tabs = [t for t in d if t.get("type") == "page" and "binance.com/en/square" in t.get("url", "")]
if not tabs:
    print("SIN PESTANA SQUARE")
    raise SystemExit(1)

ws = websocket.create_connection(tabs[0]["webSocketDebuggerUrl"], timeout=30)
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
send("Page.navigate", {"url": f"https://www.binance.com/en/square/hashtag/{TAG.lower()}"})
time.sleep(9)
print("URL:", ev("location.href"))
txt = ev("document.body.innerText")
print("LEN:", len(txt) if txt else 0)
print(txt[:6000] if txt else "EMPTY")