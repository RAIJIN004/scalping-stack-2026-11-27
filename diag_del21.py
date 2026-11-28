import json, time, urllib.request, websocket
CDP = "http://127.0.0.1:9222"
d = json.load(urllib.request.urlopen(f"{CDP}/json/list", timeout=10))
tabs = [t for t in d if t.get("type") == "page" and "binance.com" in t.get("url", "")]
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
time.sleep(12)
# hover the first card, then look for a kebab that appears
print("BEFORE:", ev("""JSON.stringify([...document.querySelectorAll('.user-info-more,[class*=more],[class*=More]')].map(e=>{const r=e.getBoundingClientRect();return {cls:(typeof e.className==='string'?e.className:'').slice(0,50),y:Math.round(r.y),w:Math.round(r.width)}}).slice(0,10))"""))
# hover over the first post card
rc = json.loads(ev("""(()=>{const c=document.querySelector('.feed-buzz-card-base-view');if(!c)return '{}';const r=c.getBoundingClientRect();return JSON.stringify({x:Math.round(r.left+r.width/2),y:Math.round(r.top+r.height/2)})})()"""))
print("CARD at", rc)
send("Input.dispatchMouseEvent", {"type":"mouseMoved","x":rc["x"],"y":rc["y"]})
time.sleep(2)
print("AFTER_HOVER:", ev("""JSON.stringify([...document.querySelectorAll('.user-info-more,[class*=more],[class*=More],[class*=operate],[class*=Operate],[class*=action]')].map(e=>{const r=e.getBoundingClientRect();return {cls:(typeof e.className==='string'?e.className:'').slice(0,50),y:Math.round(r.y),w:Math.round(r.width)}}).slice(0,15))"""))
ws.close()