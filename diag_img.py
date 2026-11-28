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
send("Page.enable"); send("Runtime.enable"); send("DOM.enable")
send("Page.navigate", {"url": "https://www.binance.com/en/square"})
time.sleep(11)
# open composer
st = ev("(()=>{const ed=document.querySelector('.tiptap.ProseMirror');return ed?ed.innerText.length:-1})()")
if st == -1:
    ev("(()=>{const b=[...document.querySelectorAll('button,div[role=button]')].find(x=>/^(Post|Publicar)$/.test((x.innerText||'').trim()));if(b)b.click();return 'ok'})()")
    time.sleep(3)
print("composer LEN:", ev("(()=>{const ed=document.querySelector('.tiptap.ProseMirror');return ed?ed.innerText.length:-1})()"))
# list file inputs
print("FILE_INPUTS:", ev("""JSON.stringify([...document.querySelectorAll('input[type=file]')].map(i=>({
  accept:i.accept, multiple:i.multiple, display:getComputedStyle(i).display,
  parentCls:(i.parentElement&&i.parentElement.className)||'', rect:(()=>{const r=i.getBoundingClientRect();return [Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]})()
})))"""))
# try setFileInputFiles on the first input and count images
r = send("DOM.getDocument", {"depth": -1})
root = r.get("root", {}).get("nodeId", 1)
q = send("DOM.querySelector", {"nodeId": root, "selector": "input[type=file]"})
nid = q.get("nodeId", 0)
print("nodeId:", nid)
if nid:
    img = "C:/Users/jhonv/AppData/Local/hermes/skills/trading/binance-square-autopost/images/tpl_breakout.png"
    res = send("DOM.setFileInputFiles", {"files": [img], "nodeId": nid})
    print("setFileInputFiles ->", json.dumps(res)[:300])
    time.sleep(6)
    print("imgs in composer:", ev("document.querySelectorAll('.tiptap.ProseMirror img').length"))
    print("all imgs on page:", ev("document.querySelectorAll('img').length"))
    print("upload-ish nodes:", ev("""JSON.stringify([...document.querySelectorAll('[class*=upload],[class*=Upload]')].slice(0,8).map(e=>e.className))"""))
# cancel the composer so nothing gets posted
ev("(()=>{const b=[...document.querySelectorAll('button,div[role=button]')].find(x=>/^(Cancel|Cancelar|Close|Discard)$/.test((x.innerText||'').trim()));if(b){b.click();return 'cancelled'}return 'no-cancel-btn'})()")
time.sleep(2)
print("final composer LEN:", ev("(()=>{const ed=document.querySelector('.tiptap.ProseMirror');return ed?ed.innerText.length:-1})()"))
ws.close()