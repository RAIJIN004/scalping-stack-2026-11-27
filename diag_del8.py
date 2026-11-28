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
# look for the post ids in the DOM / links
print("IDS:", ev("""(()=>{
 const out=[];
 document.querySelectorAll('a[href*=square], [data-id], [data-post-id], [data-buzz-id]').forEach(e=>{
   const h=e.getAttribute('href')||''; const id=e.getAttribute('data-id')||e.getAttribute('data-post-id')||e.getAttribute('data-buzz-id')||'';
   if(h.includes('/square/')&&h.includes('status')) out.push(h);
 });
 return JSON.stringify([...new Set(out)].slice(0,10));
})()"""))
# try the Square delete endpoint from the page context
print("DEL:", ev("""(async()=>{
 try{
  const r=await fetch('https://www.binance.com/bapi/composite/v1/private/pgc/content/article/delete',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({id:0})});
  const t=await r.text(); return r.status+' '+t.slice(0,200);
 }catch(e){return 'ERR '+e.message}
})()"""))
ws.close()