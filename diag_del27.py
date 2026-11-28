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
# real mouse click on the kebab
rc = json.loads(ev("""(()=>{const e=document.querySelector('.user-info-more');const r=e.getBoundingClientRect();return JSON.stringify({x:Math.round(r.left+r.width/2),y:Math.round(r.top+r.height/2)})})()"""))
print("KEBAB at", rc)
send("Input.dispatchMouseEvent", {"type":"mouseMoved","x":rc["x"],"y":rc["y"]})
time.sleep(0.5)
send("Input.dispatchMouseEvent", {"type":"mousePressed","x":rc["x"],"y":rc["y"],"button":"left","clickCount":1})
time.sleep(0.2)
send("Input.dispatchMouseEvent", {"type":"mouseReleased","x":rc["x"],"y":rc["y"],"button":"left","clickCount":1})
time.sleep(3)
# dump the dropdown that appeared (any element with text near the kebab)
print("DROPDOWN:", ev("""(()=>{
 const out=[];
 document.querySelectorAll('div,li,a,span,button,ul').forEach(e=>{
   const r=e.getBoundingClientRect();
   const t=(e.innerText||'').trim();
   if(r.width>0&&r.height>0&&t&&t.length<40&&e.childElementCount<=1&&r.y>840&&r.y<1100) out.push({t:t,y:Math.round(r.y),x:Math.round(r.x),cls:(typeof e.className==='string'?e.className:'').slice(0,40)});
 });
 return JSON.stringify(out.slice(0,40));
})()"""))
ws.close()