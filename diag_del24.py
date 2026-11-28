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
# click the kebab with full DOM event sequence
r = ev("""(()=>{
 const e=document.querySelector('.user-info-more');
 if(!e) return 'NO_EL';
 const rc=e.getBoundingClientRect();
 const x=rc.left+rc.width/2, y=rc.top+rc.height/2;
 const o={bubbles:true,cancelable:true,clientX:x,clientY:y,view:window,button:0};
 e.dispatchEvent(new PointerEvent('pointerdown',{...o,pointerId:1,pointerType:'mouse',isPrimary:true}));
 e.dispatchEvent(new MouseEvent('mousedown',o));
 e.dispatchEvent(new PointerEvent('pointerup',{...o,pointerId:1,pointerType:'mouse',isPrimary:true}));
 e.dispatchEvent(new MouseEvent('mouseup',o));
 e.dispatchEvent(new MouseEvent('click',o));
 return 'CLICKED';
})()""")
print("CLICK:", r)
time.sleep(3)
# dump ALL elements with text that are visible and near the top of the page (dropdown)
print("DROPDOWN:", ev("""(()=>{
 const out=[];
 document.querySelectorAll('div,li,a,span,button,ul').forEach(e=>{
   const r=e.getBoundingClientRect();
   const t=(e.innerText||'').trim();
   if(r.width>0&&r.height>0&&t&&t.length<40&&e.childElementCount<=1&&r.y<900) out.push({t:t,y:Math.round(r.y),x:Math.round(r.x),cls:(typeof e.className==='string'?e.className:'').slice(0,40)});
 });
 return JSON.stringify(out.slice(0,40));
})()"""))
ws.close()