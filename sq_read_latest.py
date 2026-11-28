import json, time, urllib.request, websocket, sys, re

CDP = "http://127.0.0.1:9222"
TAG = sys.argv[1] if len(sys.argv) > 1 else "BTC"

d = json.load(urllib.request.urlopen(f"{CDP}/json/list", timeout=10))
tabs = [t for t in d if t.get("type") == "page" and "binance.com/en/square" in t.get("url", "")]
if not tabs:
    print("NO_TAB"); raise SystemExit(1)
ws = websocket.create_connection(tabs[0]["webSocketDebuggerUrl"], timeout=40)
mid = [0]
def send(m, p=None):
    mid[0] += 1
    ws.send(json.dumps({"id": mid[0], "method": m, "params": p or {}}))
    while True:
        r = json.loads(ws.recv())
        if r.get("id") == mid[0]: return r.get("result", {})
def ev(e):
    return send("Runtime.evaluate", {"expression": e, "returnByValue": True, "awaitPromise": True}).get("result", {}).get("value")

send("Page.enable"); send("Runtime.enable")
send("Page.navigate", {"url": f"https://www.binance.com/en/square/hashtag/{TAG.lower()}"})
time.sleep(9)
# click "Latest" tab
ev("""(()=>{const t=[...document.querySelectorAll('div,button,span')].find(e=>e.innerText&&e.innerText.trim()==='Latest');if(t)t.click();return t?1:0})()""")
time.sleep(6)

txt = ev("document.body.innerText") or ""
# split into post blocks: author line "·\n<age>"
blocks = re.split(r"\n·\n", txt)
print("=== blocks:", len(blocks))
for b in blocks:
    lines = [l.strip() for l in b.split("\n") if l.strip()]
    if not lines: continue
    age = lines[0]
    if re.match(r"^\d+\s*(m|min|h|s)\b", age) or age in ("Now",):
        body = " ".join(lines[1:6])[:400]
        print("--- [%s] %s" % (age, body))