import json, time, urllib.request, websocket
CDP = "http://127.0.0.1:9222"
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
send("Page.enable"); send("Runtime.enable")
# go to Latest tab explicitly
send("Page.navigate", {"url": "https://www.binance.com/en/square/hashtag/btc"})
time.sleep(8)
# click Latest tab
ev("""(()=>{const t=[...document.querySelectorAll('div,button,span')].filter(e=>e.innerText&&e.innerText.trim()==='Latest');if(t.length){t[0].click();return 'clicked'}return 'no'})()""")
time.sleep(6)
txt = ev("document.body.innerText")
print("URL:", ev("location.href"))
print("LEN:", len(txt) if txt else 0)
print(txt[:5000] if txt else "EMPTY")