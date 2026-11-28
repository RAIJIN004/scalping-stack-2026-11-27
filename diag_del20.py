import json, time, urllib.request, websocket
CDP = "http://127.0.0.1:9222"
d = json.load(urllib.request.urlopen(f"{CDP}/json/list", timeout=10))
tabs = [t for t in d if t.get("type") == "page" and "binance.com" in t.get("url", "")]
ws = websocket.create_connection(tabs[0]["webSocketDebuggerUrl"], timeout=60)
mid = [0]
def send(m, p=None):
    mid[0] += 1; ws.send(json.dumps({"id": mid[0], "method": m, "params": p or {}}))
    while True:
        r = json.loads(ws.recv())
        if r.get("id") == mid[0]: return r.get("result", {})
def ev(e):
    return send("Runtime.evaluate", {"expression": e, "returnByValue": True, "awaitPromise": True}).get("result", {}).get("value")
send("Page.enable"); send("Runtime.enable"); send("Network.enable")
send("Page.navigate", {"url": "https://www.binance.com/en/square/post/381411142721682"})
time.sleep(12)
# capture network requests
reqs = []
ws.settimeout(2)
try:
    while True:
        m = json.loads(ws.recv())
        if m.get("method") == "Network.requestWillBeSent":
            u = m["params"]["request"]["url"]
            if "bapi" in u and ("delete" in u.lower() or "article" in u.lower() or "content" in u.lower()):
                reqs.append(u)
except Exception:
    pass
ws.settimeout(60)
print("CAPTURED:", json.dumps(reqs[:20], indent=1))
# also grep the page's JS bundles for the delete endpoint
print("GREP:", ev("""(async()=>{
 const scripts=[...document.querySelectorAll('script[src]')].map(s=>s.src).filter(s=>s.includes('square')||s.includes('pgc'));
 const found=[];
 for(const s of scripts.slice(0,6)){
   try{ const t=await (await fetch(s)).text();
     const m=t.match(/[a-zA-Z0-9_\\/]*content\\/article\\/[a-zA-Z]+/g);
     if(m) found.push(...m.slice(0,10));
   }catch(e){}
 }
 return JSON.stringify([...new Set(found)].slice(0,20));
})()"""))
ws.close()