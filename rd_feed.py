import json, time, urllib.request, websocket, sys
CDP = "http://127.0.0.1:9222"
TAG = sys.argv[1] if len(sys.argv) > 1 else "btc"
d = json.load(urllib.request.urlopen(f"{CDP}/json/list", timeout=10))
tabs = [t for t in d if t.get("type") == "page" and "binance.com/en/square" in t.get("url", "")]
if not tabs:
    urllib.request.urlopen(urllib.request.Request(f"{CDP}/json/new?https://www.binance.com/en/square", method="PUT"), timeout=15)
    time.sleep(12)
    d = json.load(urllib.request.urlopen(f"{CDP}/json/list", timeout=10))
    tabs = [t for t in d if t.get("type") == "page" and "binance.com/en/square" in t.get("url", "")]
ws = websocket.create_connection(tabs[0]["webSocketDebuggerUrl"], timeout=30)
mid = [0]
def send(m, p=None):
    mid[0] += 1; ws.send(json.dumps({"id": mid[0], "method": m, "params": p or {}}))
    while True:
        r = json.loads(ws.recv())
        if r.get("id") == mid[0]: return r.get("result", {})
def ev(e):
    return send("Runtime.evaluate", {"expression": e, "returnByValue": True, "awaitPromise": True}).get("result", {}).get("value")
send("Page.enable"); send("Runtime.enable")
send("Page.navigate", {"url": f"https://www.binance.com/en/square/hashtag/{TAG.lower()}"})
time.sleep(10)
t = ev("document.body.innerText") or ""
open(f"C:/Users/jhonv/AppData/Local/hermes/scripts/{TAG.lower()}_feed.txt", "w", encoding="utf-8").write(t)
print("URL:", ev("location.href"))
print("LEN", len(t))
print(t[:4000])