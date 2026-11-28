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
send("Page.navigate", {"url": "https://www.binance.com/en/square/post/381411275423468"})
time.sleep(10)
print("URL:", ev("location.href"))
print("MOREISH:", ev("""JSON.stringify([...document.querySelectorAll('*')]
 .filter(e=>{const c=(typeof e.className==='string'?e.className:'');return /more|action|operate|dot|kebab/i.test(c)&&c.length<80})
 .map(e=>{const r=e.getBoundingClientRect();return {cls:(typeof e.className==='string'?e.className:'').slice(0,70),y:Math.round(r.y),x:Math.round(r.x),w:Math.round(r.width)}}).slice(0,20))"""))
# try the delete endpoint with the post id, from page context
print("DEL:", ev("""(async()=>{
 try{
  const r=await fetch('https://www.binance.com/bapi/composite/v1/private/pgc/content/article/delete',{method:'POST',credentials:'include',headers:{'content-type':'application/json'},body:JSON.stringify({id:'381411275423468'})});
  const t=await r.text(); return r.status+' '+t.slice(0,200);
 }catch(e){return 'ERR '+e.message}
})()"""))
ws.close()