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
# find nodes containing the duplicate text and walk up to the card
print("DUP_NODES:", ev("""(()=>{
 const all=[...document.querySelectorAll('*')].filter(e=>e.childElementCount===0 && (e.innerText||'').includes('The bid is back under $BTC'));
 return JSON.stringify(all.map(e=>{
   let n=e, path=[];
   for(let i=0;i<8&&n;i++){ path.push(n.tagName+'.'+((typeof n.className==='string'?n.className:'').split(' ')[0])); n=n.parentElement; }
   const r=e.getBoundingClientRect();
   return {y:Math.round(r.y), path:path.join(' < ')};
 }));
})()"""))
# all elements with class containing 'more' or 'action'
print("MOREISH:", ev("""JSON.stringify([...document.querySelectorAll('*')]
 .filter(e=>{const c=(typeof e.className==='string'?e.className:'');return /more|action|menu|dot|kebab/i.test(c)&&c.length<80})
 .map(e=>{const r=e.getBoundingClientRect();return {cls:(typeof e.className==='string'?e.className:'').slice(0,70),y:Math.round(r.y),x:Math.round(r.x),w:Math.round(r.width)}}).slice(0,20))"""))
ws.close()