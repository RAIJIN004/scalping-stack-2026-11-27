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
# real mouse click on the user-info-more
rc = json.loads(ev("""(()=>{const e=document.querySelector('.user-info-more');const r=e.getBoundingClientRect();return JSON.stringify({x:Math.round(r.left+r.width/2),y:Math.round(r.top+r.height/2)})})()"""))
print("MORE at", rc)
send("Input.dispatchMouseEvent", {"type":"mouseMoved","x":rc["x"],"y":rc["y"]})
send("Input.dispatchMouseEvent", {"type":"mousePressed","x":rc["x"],"y":rc["y"],"button":"left","clickCount":1})
time.sleep(0.15)
send("Input.dispatchMouseEvent", {"type":"mouseReleased","x":rc["x"],"y":rc["y"],"button":"left","clickCount":1})
time.sleep(2.5)
print("MENU_ITEMS:", ev("""JSON.stringify([...document.querySelectorAll('.menu-item')].map((e,i)=>{
 const t=(e.innerText||'').trim();
 const r=e.getBoundingClientRect();
 return {i, t:t, y:Math.round(r.y), vis:r.width>0&&r.height>0, err:e.className.includes('text-error')};
}).filter(x=>x.t))"""))
print("POPUP_TEXT:", ev("""(()=>{const p=[...document.querySelectorAll('div')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&/delete|remove|report|copy|share|edit|unfollow/i.test((e.innerText||'').toLowerCase())&&(e.innerText||'').length<120});return JSON.stringify(p.map(e=>({t:(e.innerText||'').replace(/\\n/g,'|').slice(0,120),y:Math.round(e.getBoundingClientRect().y)})))})()"""))
ws.close()