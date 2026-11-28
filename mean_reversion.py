"""Mean reversion VWAP (clon de vwap-mean-reversion-confirm) — respaldo cuando
el filtro de estiramiento no da candidatos.

LONG  = precio por DEBAJO del VWAP y revertiendo al alza.
SHORT = precio por ENCIMA del VWAP y revertiendo a la baja.
Gate: |dev20|>=0.55% y |devz20|>=1.8 (con el signo de reversion) + reversion 1m.
"""
import json, os, sys, urllib.parse, urllib.request

BASE = os.environ.get("BINANCE_BASE_URL", "https://demo-fapi.binance.com")


def _get(path, params=None):
    url = BASE + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    return json.loads(urllib.request.urlopen(url, timeout=20).read())


def _klines(symbol, interval, limit):
    return _get("/fapi/v1/klines", {"symbol": symbol, "interval": interval, "limit": limit})


def _vwap(ks):
    num = sum(((float(k[2]) + float(k[3]) + float(k[4])) / 3.0) * float(k[7]) for k in ks)
    den = sum(float(k[7]) for k in ks)
    return num / den if den else 0.0


def _atr(ks, n=14):
    trs = []
    for i in range(1, len(ks)):
        h, l, pc = float(ks[i][2]), float(ks[i][3]), float(ks[i - 1][4])
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    if len(trs) < n:
        return 0.0
    return sum(trs[-n:]) / n


def confirm_reversion(symbol, direction="LONG"):
    sym = symbol.upper()
    d = (direction or "LONG").upper()
    if d not in ("LONG", "SHORT"):
        return {"error": "direction debe ser LONG o SHORT"}

    k5 = _klines(sym, "5m", 60)
    k1 = _klines(sym, "1m", 30)
    if len(k5) < 20 or len(k1) < 10:
        return {"error": "datos insuficientes", "symbol": sym}

    px = float(k5[-1][4])
    v20 = _vwap(k5[-20:])
    v60 = _vwap(k5)
    atr = _atr(k5)
    dev20 = (px / v20 - 1) * 100 if v20 else 0.0
    dev60 = (px / v60 - 1) * 100 if v60 else 0.0
    devz20 = dev20 / (atr / px * 100) if atr and px else 0.0
    devz60 = dev60 / (atr / px * 100) if atr and px else 0.0

    c1 = [float(k[4]) for k in k1]
    lows = [float(k[3]) for k in k1]
    highs = [float(k[2]) for k in k1]
    mn = min(lows[-12:])
    mx = max(highs[-12:])
    delta_last = (c1[-1] / c1[-2] - 1) * 100 if len(c1) > 1 else 0.0
    green = sum(1 for i in range(len(c1) - 10, len(c1)) if c1[i] > c1[i - 1])
    recorrido = (c1[-1] / mn - 1) * 100 if d == "LONG" else (mx / c1[-1] - 1) * 100

    tol = 0.02
    if d == "LONG":
        gate = abs(dev20) >= 0.55 and abs(devz20) >= 1.8 and dev20 < 0
        rev = delta_last >= -tol and c1[-1] > mn and recorrido > 0.05
    else:
        gate = abs(dev20) >= 0.55 and abs(devz20) >= 1.8 and dev20 > 0
        rev = delta_last <= tol and c1[-1] < mx and recorrido > 0.05

    return {
        "symbol": sym, "direction": d, "price": px,
        "vwap20_5m": round(v20, 8), "vwap60_5m": round(v60, 8),
        "dev20_pct": round(dev20, 3), "devz20": round(devz20, 2),
        "dev60_pct": round(dev60, 3), "devz60": round(devz60, 2),
        "atr_pct": round(atr / px * 100, 3) if px else 0.0,
        "delta_ultima_1m_pct": round(delta_last, 3),
        "recorrido_desde_extremo_pct": round(recorrido, 3),
        "velas_verdes_10": green,
        "gate_pasa": gate, "reversion_1m": rev,
        "senal": "ENTER" if (gate and rev) else "WAIT",
    }


def scan_reversion(limit=40):
    tickers = _get("/fapi/v1/ticker/24hr")
    maj = ("BTC", "ETH", "SOL", "BNB", "XRP", "DOGE")
    cands = []
    for t in tickers:
        s = t["symbol"]
        if not s.endswith("USDT") or any(s.startswith(m) for m in maj):
            continue
        try:
            if float(t["quoteVolume"]) < 20_000_000:
                continue
        except Exception:
            continue
        cands.append((s, abs(float(t.get("priceChangePercent", 0)))))
    cands.sort(key=lambda x: -x[1])
    out = []
    for s, _ in cands[:limit]:
        for lado in ("LONG", "SHORT"):
            try:
                r = confirm_reversion(s, lado)
                if r.get("senal") == "ENTER":
                    out.append(r)
            except Exception:
                continue
    return out


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "one":
        sym = sys.argv[2]
        lado = sys.argv[3] if len(sys.argv) > 3 else "LONG"
        print(json.dumps(confirm_reversion(sym, lado), ensure_ascii=False, indent=2))
    else:
        r = scan_reversion(int(sys.argv[1]) if len(sys.argv) > 1 else 40)
        print(json.dumps(r, ensure_ascii=False, indent=2))
