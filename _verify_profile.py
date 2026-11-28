import json, time, urllib.request, websocket, sys
CDP = "http://127.0.0.1:9222"
out = "C:/Users/jhonv/AppData/Local/hermes/scripts/_profile_check.txt"

d = json.load(urllib.request.urlopen(f"{CDP}/json/list", timeout=10))
tabs = [t for t in d if t.get("type") == "page" and "binance.com/en/square" in t.get("url", "")]
if not tabs:
    req = urllib.request.Request(f"{CDP}/json/new?https://www.binance.com/en/square/profile/libertadf", method="PUT")
    urllib.request.urlopen(req, timeout=15)
    time.sleep(12)
    d = json.load(urllib.request.urlopen(f"{CDP}/json/list", timeout=10))
    tabs = [t for t in d if t.get("type") == "page" and "binance.com/en/square" in t.get("url", "")]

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

send("Page.enable")
send("Runtime.enable")
send("Page.navigate", {"url": "https://www.binance.com/en/square/profile/libertadf"})
time.sleep(12)
print("URL:", ev("location.href"))
t = ev("document.body.innerText") or ""
with open(out, "w", encoding="utf-8") as f:
    f.write(t)
# check for our markers
for marker in ["CAP", "JCT", "Sideways tape", "sideways is the tell"]:
    print(f"MARKER {marker!r}:", t.count(marker))
print("LEN:", len(t))