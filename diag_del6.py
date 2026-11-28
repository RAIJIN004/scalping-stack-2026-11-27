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
# click the user-info-more (the only one, on the 2nd card region y=856)
r = ev("""(()=>{
 const els=[...document.querySelectorAll('.user-info-more')];
 if(!els.length) return 'NO_MORE';
 const el=els[0];
 const rc=el.getBoundingClientRect();
 const o={bubbles:true,cancelable:true,clientX:rc.left+rc.width/2,clientY:rc.top+rc.height/2,view:window,button:0};
 el.dispatchEvent(new PointerEvent('pointerdown',{...o,pointerId:1,pointerType:'mouse',isPrimary:true}));
 el.dispatchEvent(new MouseEvent('mousedown',o));
 el.dispatchEvent(new PointerEvent('pointerup',{...o,pointerId:1,pointerType:'mouse',isPrimary:true}));
 el.dispatchEvent(new MouseEvent('mouseup',o));
 el.dispatchEvent(new MouseEvent('click',o));
 return 'CLICKED';
})()""")
print("CLICK:", r)
time.sleep(2.5)
print("MENU_ITEMS:", ev("""JSON.stringify([...document.querySelectorAll('.menu-item')].map((e,i)=>{
 const t=(e.innerText||'').trim();
 const r=e.getBoundingClientRect();
 return {i, t:t, y:Math.round(r.y), vis:r.width>0&&r.height>0, err:e.className.includes('text-error')};
}).filter(x=>x.t))"""))
print("TOOLTIP/ARIA:", ev("""JSON.stringify([...document.querySelectorAll('[role=menuitem],[role=menu] *')]
 .map(e=>({t:(e.innerText||'').trim().slice(0,30), aria:e.getAttribute('aria-label')||'', title:e.getAttribute('title')||''})).slice(0,15))"""))
ws.close()