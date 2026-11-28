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
print("MORE_COUNT:", ev("document.querySelectorAll('.user-info-more').length"))
print("CARDS:", ev("""JSON.stringify([...document.querySelectorAll('.user-info-more')].map(e=>{
 const card=e.closest('[class*=feed],[class*=card],[class*=post],[class*=item]')||e.parentElement.parentElement;
 const r=card.getBoundingClientRect();
 return {y:Math.round(r.y),h:Math.round(r.height),txt:(card.innerText||'').replace(/\\n/g,' | ').slice(0,120)};
}))"""))
ws.close()