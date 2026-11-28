import json, urllib.request, time, websocket

CDP = "http://127.0.0.1:9222"

print("=== Step 1: Create dedicated Square tab ===")
try:
    req = urllib.request.Request(f"{CDP}/json/new?https://www.binance.com/en/square", method='PUT')
    d = json.load(urllib.request.urlopen(req, timeout=15))
    print(f"Created tab ID: {d.get('id')}")
    print(f"Tab URL: {d.get('url','?')[:60]}")
    time.sleep(12)
except Exception as e:
    print(f"Create tab error: {e}")
    d = json.load(urllib.request.urlopen(f"{CDP}/json/list", timeout=10))
    pages = [t for t in d if t.get('type')=='page' and 'binance.com/en/square' in t.get('url','')]
    if pages:
        tab = pages[-1]
        print(f"Using existing tab: {tab.get('url','?')[:60]}")
    else:
        print("No square pages available, exiting")
        exit()

print("=== Step 2: Check tab state ===")
d = json.load(urllib.request.urlopen(f"{CDP}/json/list", timeout=10))
pages = [t for t in d if t.get('type')=='page' and 'binance.com/en/square' in t.get('url','')]
print(f"Total square pages now: {len(pages)}")

tab = pages[-1] if pages else None
if not tab:
    print("No square tabs available, exiting")
    exit()

ws_url = tab['webSocketDebuggerUrl']
ws = websocket.create_connection(ws_url, timeout=10)
mid = [0]

def send(method, params=None):
    mid[0] += 1
    ws.send(json.dumps({"id": mid[0], "method": method, "params": params or {}}))
    while True:
        r = json.loads(ws.recv())
        if r.get("id") == mid[0]:
            return r.get("result", {})

send("Page.enable")
send("Runtime.enable")
time.sleep(2)

print("=== Step 3: Navigate to main Square page ===")
nav_result = send("Page.navigate", {"url": "https://www.binance.com/en/square"})
print("Navigation sent, waiting 8s for page to load...")
time.sleep(8)

try:
    loc = send("Runtime.evaluate", {"expression": "location.href", "returnByValue": True})
    url = loc.get("result", {}).get("result", {}).get("value", "?")
    print(f"URL after navigate: {url[:80]}")
except Exception as e:
    print(f"Location error: {e}")

print("=== Step 4: Check composer availability ===")
try:
    comp = send("Runtime.evaluate", {
        "expression": "(()=>{const ed=document.querySelector('.tiptap.ProseMirror');return ed?ed.innerText.length:0})()",
        "returnByValue": True
    })
    comp_val = comp.get("result", {}).get("result", {}).get("value", 0)
    print(f"Composer length: {comp_val}")
except Exception as e:
    print(f"Composer check error: {e}")

print("=== Step 5: Write post text ===")
post_text = "$BTC 🟢 🚀 — manteniendo tendencia alcista, rotando a nuevos activos con momentum #BTC #BinanceFutures #Trading"

try:
    focus_result = send("Runtime.evaluate", {
        "expression": "(()=>{const ed=document.querySelector('.tiptap.ProseMirror');if(ed){ed.focus();ed.scrollIntoView({block:'center'});return 'focused'} else return 'no-editor'})()",
        "returnByValue": True
    })
    print(f"Focus result: {focus_result.get('result', {}).get('result', {}).get('value', 'unknown')}")
    
    insert_result = send("Input.insertText", {"text": post_text})
    print(f"Insert text result: {insert_result}")
    
    comp_after = send("Runtime.evaluate", {
        "expression": "(()=>{const ed=document.querySelector('.tiptap.ProseMirror');return ed?ed.innerText.length:0})()",
        "returnByValue": True
    })
    comp_val_after = comp_after.get("result", {}).get("result", {}).get("value", 0)
    print(f"Composer length AFTER write: {comp_val_after}")
    
    if comp_val_after < 5:
        print("⚠️ Text did not write properly (LEN < 5), retrying...")
        clear_result = send("Runtime.evaluate", {
            "expression": "(()=>{const ed=document.querySelector('.tiptap.ProseMirror');if(ed){ed.focus();ed.scrollIntoView({block:'center'});ed.innerText='';return 'cleared'} else return 'no-editor'})()",
            "returnByValue": True
        })
        time.sleep(1)
        insert_result = send("Input.insertText", {"text": post_text})
        print(f"Retry insert result: {insert_result}")
    else:
        print("✅ Text wrote successfully")
except Exception as e:
    print(f"Write error: {e}")

print("=== Step 6: Click Post button ===")
try:
    btn_result = send("Runtime.evaluate", {
        "expression": "(()=>{const b=document.querySelector('button.css-rjdb8p');if(!b)return 'NO_BTN';const r=b.getBoundingClientRect();const x=Math.round(r.x+r.width/2),y=Math.round(r.y+r.height/2);return {x,y,width:r.width,height:r.height,yBot:r.bottom,top:r.top})()",
        "returnByValue": True
    })
    btn_info = btn_result.get("result", {}).get("result", {}).get("value", {})
    print(f"Button at: x={btn_info.get('x')}, y={btn_info.get('y')}")
    print(f"Button rect: top={btn_info.get('top')}, yBot={btn_info.get('yBot')}")
    
    try:
        vh_result = send("Runtime.evaluate", {"expression": "window.innerHeight", "returnByValue": True})
        vh = vh_result.get("result", {}).get("result", {}).get("value", 0)
        print(f"Viewport height: {vh}")
        y_btn = btn_info.get('y', 0)
        if y_btn > vh:
            print(f"⚠️ Button below viewport, scrolling...")
            scroll_result = send("Runtime.evaluate", {
                "expression": "(()=>{const b=document.querySelector('button.css-rjdb8p');if(b){b.scrollIntoView({block:'center'});return 'scrolled'} else return 'no-btn'})()",
                "returnByValue": True
            })
            print(f"Scroll result: {scroll_result.get('result', {}).get('result', {}).get('value', 'unknown')}")
            time.sleep(2)
            btn_result2 = send("Runtime.evaluate", {
                "expression": "(()=>{const b=document.querySelector('button.css-rjdb8p');if(!b)return 'NO_BTN';const r=b.getBoundingClientRect();const x=Math.round(r.x+r.width/2),y=Math.round(r.y+r.height/2);return {x,y})()",
                "returnByValue": True
            })
            btn_info = btn_result2.get("result", {}).get("result", {}).get("value", {})
            print(f"Button y AFTER scroll: {btn_info.get('y')}")
        else:
            print(f"✅ Button within viewport y={y_btn} vh={vh}")
    except Exception as e:
        print(f"Viewport check error: {e}")
    
    try:
        x = btn_info.get('x', 0)
        y = btn_info.get('y', 0)
        
        send("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": x, "y": y})
        time.sleep(0.1)
        
        send("Input.dispatchMouseEvent", {
            "type": "mousePressed", "x": x, "y": y, "button": "left", "clickCount": 1
        })
        time.sleep(0.1)
        
        send("Input.dispatchMouseEvent", {
            "type": "mouseReleased", "x": x, "y": y, "button": "left", "clickCount": 1
        })
        time.sleep(0.1)
        
        send("Input.dispatchMouseEvent", {
            "type": "click", "x": x, "y": y, "button": "left", "clickCount": 1
        })
        print(f"✅ Click dispatched at ({x}, {y})")
        time.sleep(3)
        
        comp_after_click = send("Runtime.evaluate", {
            "expression": "(()=>{const ed=document.querySelector('.tiptap.ProseMirror');return ed?ed.innerText.length:0})()",
            "returnByValue": True
        })
        comp_after_val = comp_after_click.get("result", {}).get("result", {}).get("value", 0)
        print(f"Composer length AFTER click: {comp_after_val}")
        
        if comp_after_val < 5:
            print("✅ Post likely sent (composer cleared)")
        else:
            print("⚠️ Composer still has text - post may NOT have sent")
    except Exception as click_e:
        print(f"Click error: {click_e}")
        
except Exception as e:
    print(f"Button error: {e}")

ws.close()
print("\n=== DONE ===")