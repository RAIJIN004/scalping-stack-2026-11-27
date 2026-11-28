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
# 1) find the post id from the profile feed API
print("FEED:", ev("""(async()=>{
 try{
  const r=await fetch('https://www.binance.com/bapi/composite/v3/private/pgc/content/article/list?user_id=&pageIndex=1&pageSize=5&type=2&sortType=2',{credentials:'include'});
  const t=await r.text(); return r.status+' '+t.slice(0,600);
 }catch(e){return 'ERR '+e.message}
})()"""))
# 2) check localStorage / cookies for tokens
print("LS_KEYS:", ev("""JSON.stringify(Object.keys(localStorage).filter(k=>/token|csrf|auth|login/i.test(k)).slice(0,20))"""))
print("COOKIE_HAS:", ev("""document.cookie.split(';').map(c=>c.split('=')[0].trim()).filter(n=>/token|csrf|auth|login|uid/i.test(n)).join(',')"""))
ws.close()