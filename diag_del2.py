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
# click the "more" (user-info-more) on the SECOND post card (the 1m duplicate)
r = ev("""(()=>{
 const cards=[...document.querySelectorAll('.user-info-more')];
 if(cards.length<2) return 'ONLY_'+cards.length;
 const el=cards[1];
 const rc=el.getBoundingClientRect();
 const o={bubbles:true,cancelable:true,clientX:rc.left+rc.width/2,clientY:rc.top+rc.height/2,view:window,button:0};
 el.dispatchEvent(new PointerEvent('pointerdown',{...o,pointerId:1,pointerType:'mouse',isPrimary:true}));
 el.dispatchEvent(new MouseEvent('mousedown',o));
 el.dispatchEvent(new PointerEvent('pointerup',{...o,pointerId:1,pointerType:'mouse',isPrimary:true}));
 el.dispatchEvent(new MouseEvent('mouseup',o));
 el.dispatchEvent(new MouseEvent('click',o));
 return 'CLICKED_MORE_2';
})()""")
print("MORE:", r)
time.sleep(3)
print("MENU_ITEMS:", ev("""JSON.stringify([...document.querySelectorAll('div,span,li,a,button')]
 .filter(e=>{const t=(e.innerText||'').trim();return /delete|remove|report|copy link|share|edit/i.test(t)&&t.length<40})
 .map(e=>({t:(e.innerText||'').trim(),cls:(typeof e.className==='string'?e.className:'').slice(0,60)})).slice(0,15))"""))
ws.close()