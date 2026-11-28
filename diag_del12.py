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
# click the first post's text to open the post detail page
r = ev("""(()=>{
 const a=[...document.querySelectorAll('a')].find(e=>(e.innerText||'').includes('The bid is back under $BTC'));
 if(!a) return 'NO_A';
 const rc=a.getBoundingClientRect();
 const o={bubbles:true,cancelable:true,clientX:rc.left+rc.width/2,clientY:rc.top+rc.height/2,view:window,button:0};
 a.dispatchEvent(new PointerEvent('pointerdown',{...o,pointerId:1,pointerType:'mouse',isPrimary:true}));
 a.dispatchEvent(new MouseEvent('mousedown',o));
 a.dispatchEvent(new PointerEvent('pointerup',{...o,pointerId:1,pointerType:'mouse',isPrimary:true}));
 a.dispatchEvent(new MouseEvent('mouseup',o));
 a.dispatchEvent(new MouseEvent('click',o));
 return 'CLICKED_A href='+a.getAttribute('href');
})()""")
print("CLICK:", r)
time.sleep(6)
print("URL:", ev("location.href"))
print("MENUS:", ev("""JSON.stringify([...document.querySelectorAll('.menu-item,[role=menuitem]')].map((e,i)=>{
 const t=(e.innerText||'').trim(); const r=e.getBoundingClientRect();
 return {i,t,y:Math.round(r.y),vis:r.width>0&&r.height>0,err:e.className.includes('text-error')};
}).filter(x=>x.t))"""))
ws.close()