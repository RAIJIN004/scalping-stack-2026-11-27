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
rc = json.loads(ev("""(()=>{const e=document.querySelector('.user-info-more');const r=e.getBoundingClientRect();return JSON.stringify({x:Math.round(r.left+r.width/2),y:Math.round(r.top+r.height/2)})})()"""))
send("Input.dispatchMouseEvent", {"type":"mouseMoved","x":rc["x"],"y":rc["y"]})
time.sleep(0.3)
send("Input.dispatchMouseEvent", {"type":"mousePressed","x":rc["x"],"y":rc["y"],"button":"left","clickCount":1})
time.sleep(0.2)
send("Input.dispatchMouseEvent", {"type":"mouseReleased","x":rc["x"],"y":rc["y"],"button":"left","clickCount":1})
time.sleep(3)
# dump the parent chain of the more button + siblings
print("PARENT_HTML:", ev("""(()=>{
 const e=document.querySelector('.user-info-more');
 let p=e.parentElement;
 return p.outerHTML.slice(0,1500);
})()"""))
print("SIBLINGS:", ev("""(()=>{
 const e=document.querySelector('.user-info-more');
 const p=e.parentElement.parentElement;
 return JSON.stringify([...p.children].map(c=>({tag:c.tagName,cls:(typeof c.className==='string'?c.className:'').slice(0,60),t:(c.innerText||'').trim().slice(0,30)})));
})()"""))
ws.close()