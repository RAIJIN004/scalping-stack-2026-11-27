import json, time, urllib.request, websocket, sys
CDP = "http://127.0.0.1:9222"
tag = sys.argv[1] if len(sys.argv) > 1 else "btc"
out = sys.argv[2] if len(sys.argv) > 2 else "C:/Users/jhonv/AppData/Local/hermes/scripts/_feed_tmp.txt"

d = json.load(urllib.request.urlopen(f"{CDP}/json/list", timeout=10))
tabs = [t for t in d if t.get("type") == "page" and "binance.com/en/square" in t.get("url", "")]
if not tabs:
    req = urllib.request.Request(f"{CDP}/json/new?https://www.binance.com/en/square/hashtag/{tag}", method="PUT")
    urllib.request.urlopen(req, timeout=15)
    time.sleep(12)
    d = json.load(urllib.request.urlopen(f"{CDP}/json/list", timeout=10))
    tabs = [t for t in d if t.get("type") == "page" and "binance.com/en/square" in t.get("url", "")]

ws = websocket.create_connection(tabs[0]["webSocketDebuggerUrl"], timeout=30)
mid = [0]

def send(m, p=None):
    mid[0] += 1
    ws.send(json.dumps({"id": mid[0], "method": m, "params": p or {}}))
    while True:
        r = json.loads(ws.recv())
        if r.get("id") == mid[0]:
            return r.get("result", {})

def ev(e):
    return send("Runtime.evaluate", {"expression": e, "returnByValue": True, "awaitPromise": True}).get("result", {}).get("value")

send("Page.enable")
send("Runtime.enable")
send("Page.navigate", {"url": f"https://www.binance.com/en/square/hashtag/{tag}"})
time.sleep(10)
# click the "Latest" tab
clicked = ev("""(() => {
  const els = [...document.querySelectorAll('div,span,button,a')];
  const t = els.find(e => (e.innerText||'').trim() === 'Latest' && e.offsetParent);
  if (!t) return 'NO_LATEST';
  t.click();
  return 'CLICKED';
})()""")
print("LATEST TAB:", clicked)
time.sleep(8)
print("URL:", ev("location.href"))
t = ev("document.body.innerText")
print("LEN:", len(t) if t else 0)
with open(out, "w", encoding="utf-8") as f:
    f.write(t or "")
print("SAVED:", out)