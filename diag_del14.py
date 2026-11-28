import json, time, urllib.request, websocket
CDP = "http://127.0.0.1:9222"
d = json.load(urllib.request.urlopen(f"{CDP}/json/list", timeout=10))
tabs = [t for t in d if t.get("type") == "page" and "binance.com" in t.get("url", "") and "square" in t.get("url", "")]
if not tabs:
    tabs = [t for t in d if t.get("type") == "page" and "binance.com" in t.get("url", "")]
print("USING:", tabs[0]["url"])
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
time.sleep(12)
# get post ids from the profile feed
print("IDS:", ev("""(()=>{
 const out=[];
 document.querySelectorAll('a[href*="/square/post/"]').forEach(a=>out.push(a.getAttribute('href')));
 return JSON.stringify([...new Set(out)].slice(0,8));
})()"""))
# try delete endpoint variants
for ep in ["https://www.binance.com/bapi/composite/v1/private/pgc/content/article/delete",
           "https://www.binance.com/bapi/composite/v1/private/pgc/content/article/del"]:
    print("TRY", ep.split('/')[-1], ":", ev("""(async()=>{
 try{
  const r=await fetch('%s',{method:'POST',credentials:'include',headers:{'content-type':'application/json'},body:JSON.stringify({id:'381411275423468'})});
  const t=await r.text(); return r.status+' '+t.slice(0,150);
 }catch(e){return 'ERR '+e.message}
})()""" % ep))
ws.close()