import json, time, urllib.request, websocket
CDP = "http://127.0.0.1:9222"
d = json.load(urllib.request.urlopen(f"{CDP}/json/list", timeout=10))
tabs = [t for t in d if t.get("type") == "page" and "binance.com/en/square/hashtag/btc" in t.get("url", "")]
ws = websocket.create_connection(tabs[0]["webSocketDebuggerUrl"], timeout=30)
mid = [0]
def send(m, p=None):
    mid[0] += 1; ws.send(json.dumps({"id": mid[0], "method": m, "params": p or {}}))
    while True:
        r = json.loads(ws.recv())
        if r.get("id") == mid[0]: return r.get("result", {})
def ev(e):
    return send("Runtime.evaluate", {"expression": e, "returnByValue": True, "awaitPromise": True}).get("result", {}).get("value")
send("Page.enable"); send("Runtime.enable")
# click the Latest tab
r = ev("""(()=>{
 const els=[...document.querySelectorAll('div,span,button,a')].filter(e=>e.childElementCount===0 && (e.innerText||'').trim()==='Latest');
 if(!els.length) return 'NO_LATEST';
 const el=els[els.length-1];
 const rc=el.getBoundingClientRect();
 const o={bubbles:true,cancelable:true,clientX:rc.left+rc.width/2,clientY:rc.top+rc.height/2,view:window,button:0};
 el.dispatchEvent(new PointerEvent('pointerdown',{...o,pointerId:1,pointerType:'mouse',isPrimary:true}));
 el.dispatchEvent(new MouseEvent('mousedown',o));
 el.dispatchEvent(new PointerEvent('pointerup',{...o,pointerId:1,pointerType:'mouse',isPrimary:true}));
 el.dispatchEvent(new MouseEvent('mouseup',o));
 el.dispatchEvent(new MouseEvent('click',o));
 return 'CLICKED@'+Math.round(rc.left)+','+Math.round(rc.top);
})()""")
print("TAB:", r)
time.sleep(9)
t = ev("document.body.innerText") or ""
open("C:/Users/jhonv/AppData/Local/hermes/scripts/btc_feed_latest.txt", "w", encoding="utf-8").write(t)
print("URL:", ev("location.href"))
print("LEN", len(t))
print(t[:5000])