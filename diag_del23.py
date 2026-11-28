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
send("Page.navigate", {"url": "https://www.binance.com/en/square/post/381411142721682"})
time.sleep(12)
# check what auth headers the page uses
print("HEADERS:", ev("""(()=>{
 const out={};
 const orig=window.fetch;
 window.fetch=function(u,o){ if(o&&o.headers) out[u]=(o.headers['X-GM-Token']||o.headers['x-gm-token']||''); return orig.apply(this,arguments); };
 return 'hooked';
})()"""))
# try with X-GM-Token header
print("DEL_GM:", ev("""(async()=>{
 try{
  const r=await fetch('https://www.binance.com/bapi/composite/v1/private/pgc/content/article/delete',{method:'POST',credentials:'include',headers:{'content-type':'application/json','X-GM-Token':'x'},body:JSON.stringify({id:'381411142721682'})});
  const t=await r.text(); return r.status+' '+t.slice(0,150);
 }catch(e){return 'ERR '+e.message}
})()"""))
# try the bapi/composite/v1/private/pgc/content/article/delete with query param
print("DEL_Q:", ev("""(async()=>{
 try{
  const r=await fetch('https://www.binance.com/bapi/composite/v1/private/pgc/content/article/delete?id=381411142721682',{method:'POST',credentials:'include',headers:{'content-type':'application/json'}});
  const t=await r.text(); return r.status+' '+t.slice(0,150);
 }catch(e){return 'ERR '+e.message}
})()"""))
ws.close()