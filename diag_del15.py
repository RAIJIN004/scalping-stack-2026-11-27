import json, time, urllib.request, websocket
CDP = "http://127.0.0.1:9222"
d = json.load(urllib.request.urlopen(f"{CDP}/json/list", timeout=10))
tabs = [t for t in d if t.get("type") == "page" and "binance.com" in t.get("url", "")]
ws = websocket.create_connection(tabs[0]["webSocketDebuggerUrl"], timeout=60)
mid = [0]
def send(m, p=None):
    mid[0] += 1; ws.send(json.dumps({"id": mid[0], "method": m, "params": p or {}}))
    while True:
        r = json.loads(ws.recv())
        if r.get("id") == mid[0]: return r.get("result", {})
def ev(e):
    return send("Runtime.evaluate", {"expression": e, "returnByValue": True, "awaitPromise": True}).get("result", {}).get("value")
send("Page.enable"); send("Runtime.enable")
send("Page.navigate", {"url": "https://www.binance.com/en/square/post/381411142721682"})
time.sleep(12)
print("URL:", ev("location.href"))
print("BTNS:", ev("""JSON.stringify([...document.querySelectorAll('button,div[role=button],[class*=more],[class*=More],[class*=operate],[class*=Operate]')]
 .filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0})
 .map(e=>{const r=e.getBoundingClientRect();return {tag:e.tagName,cls:(typeof e.className==='string'?e.className:'').slice(0,60),t:(e.innerText||'').trim().slice(0,20),y:Math.round(r.y),x:Math.round(r.x)}}).slice(0,30))"""))
ws.close()