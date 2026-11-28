import json, urllib.request, time

F = "https://fapi.binance.com"
syms = ["QUSDT","ARIAUSDT","HUMAUSDT","CHIPUSDT","TIAUSDT","DODOXUSDT","KORUUSDT","CRWVUSDT","BMTUSDT","SNXXUSDT","QNTUSDT","COMPUSDT","ORDERUSDT","APRUSDT","TUSDT"]

def kl(sym, n=120):
    u = F + "/fapi/v1/klines?symbol=%s&interval=1m&limit=%d" % (sym, n)
    return json.load(urllib.request.urlopen(u, timeout=15))

print("%-11s %10s %8s %8s %8s %8s" % ("SYM","PX","chg3m%","chg15m%","chg60m%","buy30m"))
out = []
for s in syms:
    try:
        ks = kl(s)
        c = [float(k[4]) for k in ks]
        qv = [float(k[7]) for k in ks]
        px = c[-1]
        chg3 = (c[-1]/c[-4]-1)*100
        chg15 = (c[-1]/c[-16]-1)*100
        chg60 = (c[-1]/c[-61]-1)*100
        b = sum(float(k[9]) for k in ks[-30:]) / max(1e-9, sum(float(k[5]) for k in ks[-30:]))
        out.append((s, px, chg3, chg15, chg60, b))
        print("%-11s %10.6f %8.2f %8.2f %8.2f %8.2f" % (s, px, chg3, chg15, chg60, b))
    except Exception as e:
        print("%-11s ERROR %s" % (s, e))
    time.sleep(0.1)

print("\n=== ALINEADAS (mismo signo en 3m/15m/60m) ===")
for s, px, c3, c15, c60, b in out:
    signs = [x > 0 for x in (c3, c15, c60)]
    if all(signs):
        print("BULL  %-10s px=%.6f  3m=%+.2f 15m=%+.2f 60m=%+.2f buy=%.2f" % (s, px, c3, c15, c60, b))
    elif not any(signs):
        print("BEAR  %-10s px=%.6f  3m=%+.2f 15m=%+.2f 60m=%+.2f buy=%.2f" % (s, px, c3, c15, c60, b))