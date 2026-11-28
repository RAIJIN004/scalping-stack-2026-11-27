import json, time, urllib.request, websocket, sys

CDP = "http://127.0.0.1:9222"
tag = sys.argv[1] if len(sys.argv) > 1 else "BTC"

def new_tab(url):
    req = urllib.request.Request(CDP + "/json/new?" + url, method="PUT")
    return json.load(urllib.request.urlopen(req, timeout=15))

t = new_tab("https://www.binance.com/en/square/hashtag/" + tag.lower())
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
print("URL:", ev("location.href"))
txt = ev("document.body.innerText")
print("LEN:", len(txt) if txt else 0)
if txt:
    print(txt[:6000])
ws.close()
print("TABID:", t["id"])