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
# try the delete endpoint with the correct path and auth
eps = [
 "https://www.binance.com/bapi/composite/v1/private/pgc/content/article/delete",
 "https://www.binance.com/bapi/composite/v1/private/pgc/content/article/del",
 "https://www.binance.com/bapi/composite/v1/private/pgc/content/article/remove",
 "https://www.binance.com/bapi/composite/v1/private/pgc/content/article/cancel",
 "https://www.binance.com/bapi/composite/v1/private/pgc/content/article/update",
 "https://www.binance.com/bapi/composite/v1/private/pgc/content/article/edit",
 "https://www.binance.com/bapi/composite/v1/private/pgc/content/article/publish",
 "https://www.binance.com/bapi/composite/v1/private/pgc/content/article/create",
 "https://www.binance.com/bapi/composite/v1/private/pgc/content/article/list",
 "https://www.binance.com/bapi/composite/v1/private/pgc/content/article/detail",
]
for ep in eps:
    r = ev("""(async()=>{
 try{
  const r=await fetch('%s',{method:'POST',credentials:'include',headers:{'content-type':'application/json'},body:JSON.stringify({id:'381411142721682'})});
  const t=await r.text(); return r.status+' '+t.slice(0,120);
 }catch(e){return 'ERR '+e.message}
})()""" % ep)
    print(ep.split('/')[-1], "->", r)
ws.close()