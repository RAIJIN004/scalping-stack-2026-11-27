import json, time, urllib.request, websocket
CDP = "http://127.0.0.1:9222"
d = json.load(urllib.request.urlopen(f"{CDP}/json/list", timeout=10))
tabs = [t for t in d if t.get("type") == "page" and "binance.com/en/square" in t.get("url", "")]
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
send("Page.navigate", {"url": "https://www.binance.com/en/square/profile/libertadf"})
time.sleep(11)
# hover the first post card then look for a "..." that appears
print("HOVER:", ev("""(()=>{
 const cards=[...document.querySelectorAll('.feed-buzz-card-base-view')];
 if(!cards.length) return 'NO_CARDS';
 const c=cards[0]; const r=c.getBoundingClientRect();
 const o={bubbles:true,cancelable:true,clientX:r.left+r.width/2,clientY:r.top+r.height/2,view:window};
 c.dispatchEvent(new MouseEvent('mouseover',o));
 c.dispatchEvent(new MouseEvent('mouseenter',o));
 return 'HOVERED '+Math.round(r.y);
})()"""))
time.sleep(2)
print("AFTER_HOVER:", ev("""JSON.stringify([...document.querySelectorAll('*')]
 .filter(e=>{const c=(typeof e.className==='string'?e.className:'');return /more|action|menu|dot|kebab|operate/i.test(c)&&c.length<80})
 .map(e=>{const r=e.getBoundingClientRect();return {cls:(typeof e.className==='string'?e.className:'').slice(0,70),y:Math.round(r.y),x:Math.round(r.x),w:Math.round(r.width)}}).slice(0,25))"""))
ws.close()