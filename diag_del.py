import json, time, urllib.request, websocket
CDP = "http://127.0.0.1:9222"
d = json.load(urllib.request.urlopen(f"{CDP}/json/list", timeout=10))
tabs = [t for t in d if t.get("type") == "page" and "binance.com/en/square" in t.get("url", "")]
ws = websocket.create_connection(tabs[0]["webSocketDebuggerUrl"], timeout=40)
mid = [0]
def send(m, p=None):
    mid[0] += 1; ws.send(json.dumps({"id": mid[0], "method": m, "params": p or {}}))
    while True:
        r = json.loads(ws.recv())
        if r.get("id") == mid[0]: return r.get("result", {})
def ev(e):
    return send("Runtime.evaluate", {"expression": e, "returnByValue": True, "awaitPromise": True}).get("result", {}).get("value")
send("Page.enable"); send("Runtime.enable")
send("Page.navigate", {"url": "https://www.binance.com/en/square/profile/libertadf"})
time.sleep(11)
# find the first post card and look for a "..." / more-options button
print("MENU_BTNS:", ev("""JSON.stringify([...document.querySelectorAll('button,[role=button],svg,span[class*=icon],[class*=more],[class*=More],[class*=action],[class*=Action]')]
 .filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0})
 .slice(0,40).map(e=>{const r=e.getBoundingClientRect();return {tag:e.tagName,cls:(typeof e.className==='string'?e.className:''),t:(e.innerText||'').trim().slice(0,20),y:Math.round(r.y),x:Math.round(r.x)}}))"""))
ws.close()