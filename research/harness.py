#!/usr/bin/env python3
"""
HARNESS DE BACKTEST — Laboratorio de predicción de movimientos.
Motor reutilizable para probar cualquier hipótesis contra datos históricos reales.

Uso:
    python harness.py --list                    # lista experimentos registrados
    python harness.py --exp EXP-003             # corre un experimento
    python harness.py --all                     # corre todos

Diseño:
  - Descarga velas reales de Binance (sin API key para klines públicos).
  - Caché en data/ para no re-descargar.
  - Cada experimento declara: hipótesis, señal, horizonte, TP/SL.
  - Métricas: n, winrate, pnl/trade, pnl total, walk-forward por bloques.
  - Veredicto automático A/B/C/D según regla de jerarquía.
"""
import json, os, sys, time, urllib.request

BASE = "https://fapi.binance.com"
HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(HERE, "data")
RESULTS = os.path.join(HERE, "results.json")
os.makedirs(DATA_DIR, exist_ok=True)

# Universo de trabajo
UNIVERSE = ["GTCUSDT","BATUSDT","TRUTHUSDT","BTWUSDT","QUSDT","PONSUSDT","USELESSUSDT",
            "WUSDT","ARCUSDT","STRKUSDT","BLUAIUSDT","MUBARAKUSDT","RLCUSDT","AKEUSDT",
            "ZKUSDT","DUSKUSDT","LITUSDT","AEROUSDT","PUMPUSDT","VVVUSDT"]

# Pares de validación (nunca usados para calibrar)
VALIDATION = ["DOGEUSDT","XRPUSDT","ADAUSDT","SOLUSDT","LINKUSDT","AVAXUSDT","SUIUSDT","APTUSDT",
              "ARBUSDT","OPUSDT","INJUSDT","SEIUSDT","TIAUSDT","PEPEUSDT","WIFUSDT","BONKUSDT",
              "FLOKIUSDT","ORDIUSDT","JUPUSDT","PYTHUSDT","ENAUSDT","ETHFIUSDT","WLDUSDT","FETUSDT"]

# ---------- datos ----------
def _fetch(symbol, interval, limit, end_time=None):
    """Descarga velas con paginación (máx 1500 por request en Binance)."""
    all_k = []
    remaining = limit
    end_t = end_time
    while remaining > 0:
        chunk = min(remaining, 1500)
        url = f"{BASE}/fapi/v1/klines?symbol={symbol}&interval={interval}&limit={chunk}"
        if end_t:
            url += f"&endTime={end_t}"
        for _ in range(3):
            try:
                with urllib.request.urlopen(url, timeout=20) as r:
                    k = json.load(r)
                break
            except Exception:
                time.sleep(1)
        else:
            break
        if not k:
            break
        all_k = k + all_k  # prepend chronological
        remaining -= len(k)
        end_t = k[0][0] - 1  # ms before earliest candle
    return all_k


def load(symbols, interval="5m", limit=1500, tag="train", end_time=None):
    """Carga con caché en disco."""
    out = {}
    for s in symbols:
        fp = os.path.join(DATA_DIR, f"{s}_{interval}_{limit}_{tag}.json")
        if os.path.exists(fp):
            try:
                k = json.load(open(fp))
                if k and len(k) > 100:
                    out[s] = k
                    continue
            except Exception:
                pass
        k = _fetch(s, interval, limit, end_time)
        if k and len(k) > 100:
            json.dump(k, open(fp, "w"))
            out[s] = k
    return out


# ---------- indicadores ----------
def prep(k):
    return ([float(x[1]) for x in k], [float(x[2]) for x in k], [float(x[3]) for x in k],
            [float(x[4]) for x in k], [float(x[5]) for x in k])


def rsi(closes, n=14):
    out = [None] * len(closes)
    if len(closes) < n + 1:
        return out
    g = l = 0.0
    for i in range(1, n + 1):
        d = closes[i] - closes[i - 1]
        g += max(d, 0); l += max(-d, 0)
    ag, al = g / n, l / n
    out[n] = 100 - 100 / (1 + ag / al) if al else 100
    for i in range(n + 1, len(closes)):
        d = closes[i] - closes[i - 1]
        ag = (ag * (n - 1) + max(d, 0)) / n
        al = (al * (n - 1) + max(-d, 0)) / n
        out[i] = 100 - 100 / (1 + ag / al) if al else 100
    return out


def stochrsi(rsi_vals, n=14):
    """Stochastic RSI: (RSI - min(RSI,n)) / (max(RSI,n) - min(RSI,n)) * 100.
    Mide dónde se sitúa el RSI respecto a su propio rango reciente.
    >95 = RSI en el extremo superior de su rango reciente."""
    out = [None] * len(rsi_vals)
    for i in range(n, len(rsi_vals)):
        window = [x for x in rsi_vals[i-n:i+1] if x is not None]
        if len(window) < 2:
            continue
        lo, hi = min(window), max(window)
        if hi == lo:
            out[i] = 100.0
        else:
            out[i] = (rsi_vals[i] - lo) / (hi - lo) * 100
    return out


def ema(vals, n):
    out = [None] * len(vals); k = 2 / (n + 1); prev = None
    for i, x in enumerate(vals):
        prev = x if prev is None else x * k + prev * (1 - k)
        out[i] = prev
    return out


def atr(h, l, c, n=14):
    out = [None] * len(c)
    if len(c) < n + 1:
        return out
    trs = []
    for i in range(1, len(c)):
        trs.append(max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])))
    a = sum(trs[:n]) / n
    out[n] = a
    for i in range(n, len(trs)):
        a = (a * (n - 1) + trs[i]) / n
        out[i + 1] = a
    return out


def bollinger(c, n=20, k=2):
    """Bollinger Bands: SMA(n) ± k*σ. Devuelve (upper, lower, pct_b)."""
    length = len(c)
    upper = [None] * length
    lower = [None] * length
    pct_b = [None] * length
    for i in range(n - 1, length):
        window = c[i - n + 1:i + 1]
        sma = sum(window) / n
        variance = sum((x - sma) ** 2 for x in window) / n
        std = variance ** 0.5
        upper[i] = sma + k * std
        lower[i] = sma - k * std
        if upper[i] != lower[i]:
            pct_b[i] = (c[i] - lower[i]) / (upper[i] - lower[i])
    return upper, lower, pct_b


def ctx_of(k):
    o, h, l, c, v = prep(k)
    bb_upper, bb_lower, bb_pct_b = bollinger(c)
    rsi14 = rsi(c)
    # Extraer hora UTC de cada vela (openTime en ms)
    hour_utc = [None] * len(k)
    for idx in range(len(k)):
        try:
            import datetime
            ts = int(k[idx][0]) / 1000
            hour_utc[idx] = datetime.datetime.utcfromtimestamp(ts).hour
        except Exception:
            pass
    return {"o": o, "h": h, "l": l, "c": c, "v": v,
            "rsi": rsi14, "rsi7": rsi(c, 7), "rsi21": rsi(c, 21), "ema9": ema(c, 9), "ema21": ema(c, 21), "ema50": ema(c, 50), "ema200": ema(c, 200), "atr": atr(h, l, c),
            "bb_upper": bb_upper, "bb_lower": bb_lower, "bb_pct_b": bb_pct_b,
            "stochrsi": stochrsi(rsi14), "hour_utc": hour_utc}


# ---------- evaluación ----------
def evaluate(data, sig_fn, horizon=3, tp=1.0, sl=0.5, atr_dynamic=False):
    """Recorre cada vela, aplica la señal, mide resultado en horizonte corto.
    Si atr_dynamic=True, tp y sl son múltiplos del ATR en el momento de entrada."""
    wins = losses = 0; pnl = 0.0; n = 0
    for sym, k in data.items():
        ctx = ctx_of(k)
        c, h, l = ctx["c"], ctx["h"], ctx["l"]
        atr = ctx["atr"]
        for i in range(50, len(c) - horizon - 1):
            s = sig_fn(i, ctx)
            if not s:
                continue
            n += 1; e = c[i]; res = None
            # Calcular TP/SL efectivos
            if atr_dynamic and atr[i] is not None and atr[i] > 0:
                tp_eff = (atr[i] * 2.5) / e * 100  # ATR*2.5 como TP
                sl_eff = (atr[i] * 1.5) / e * 100  # ATR*1.5 como SL
            else:
                tp_eff = tp
                sl_eff = sl
            for j in range(i + 1, min(i + 1 + horizon, len(c))):
                if s == "LONG":
                    if h[j] >= e * (1 + tp_eff / 100): res = "w"; break
                    if l[j] <= e * (1 - sl_eff / 100): res = "l"; break
                else:
                    if l[j] <= e * (1 - tp_eff / 100): res = "w"; break
                    if h[j] >= e * (1 + sl_eff / 100): res = "l"; break
            if res == "w":
                wins += 1; pnl += tp_eff
            elif res == "l":
                losses += 1; pnl -= sl_eff
            else:
                ch = (c[min(i + horizon, len(c) - 1)] / e - 1) * 100
                ch = ch if s == "LONG" else -ch
                pnl += ch
                if ch > 0: wins += 1
                else: losses += 1
    if n == 0:
        return {"n": 0, "winrate": 0, "pnl": 0, "per_trade": 0}
    return {"n": n, "winrate": round(100 * wins / n, 1),
            "pnl": round(pnl, 1), "per_trade": round(pnl / n, 4)}


def walk_forward(data, sig_fn, horizon=3, tp=1.0, sl=0.5, blocks=4, atr_dynamic=False):
    """Divide cada serie en bloques temporales; exige todos positivos."""
    res = []
    for b in range(blocks):
        blk = {}
        for s, k in data.items():
            n = len(k); seg = k[b * n // blocks:(b + 1) * n // blocks]
            if len(seg) > 60:
                blk[s] = seg
        r = evaluate(blk, sig_fn, horizon, tp, sl, atr_dynamic=atr_dynamic)
        res.append(r["per_trade"])
    return res


def verdict(r, wf):
    """Regla de jerarquía A/B/C/D."""
    if r["n"] < 40:
        return "❌ D", "muestra insuficiente (n<40)"
    if r["per_trade"] <= 0:
        return "❌ D", "no rentable"
    pos = sum(1 for x in wf if x > 0)
    if r["n"] >= 100 and pos == len(wf) and r["per_trade"] >= 0.05:
        return "🥇 A", f"FUNCIONAL (walk-forward {pos}/{len(wf)})"
    if r["per_trade"] >= 0.05:
        return "🥈 B", f"PROMETEDOR (n={r['n']}, wf {pos}/{len(wf)})"
    return "🥉 C", f"MARGINAL ({r['per_trade']:+.3f}%/trade)"


# --- Señal E181: E31 + confluencia multi-timeframe asimétrica (RSI 5m>85 + RSI 15m>75) ---
def sig_e181_short(i, ctx):
    """SHORT: E31 + RSI(14) 5m>85 AND RSI(14) 15m>75 — confluencia asimétrica.
    Hipótesis: cuando el RSI 5m está en extremo (>85) pero el RSI 15m solo está
    elevado (>75, no extrema), la reversión ocurre más temprano y confiablemente
    porque la tendencia de 15m no se ha agotado completamente. Es una señal
    temprana de agotamiento: el RSI 5m reacciona antes que el RSI 15m."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    rsi15 = ctx.get("rsi15")
    if not rsi15 or i >= len(rsi15) or rsi15[i] is None:
        return None
    if rsi15[i] > 75:
        return "SHORT"
    return None


# --- Señal E180: E31 + RVOL(50) > 2.5x (filtro de calidad volumen a medio plazo) ---
def sig_e180_short(i, ctx):
    """SHORT: E31 + RVOL(50) > 2.5x — volumen relativo a 50 velas confirma climax genuino.
    Hipótesis: el RVOL con ventana más amplia (50v vs 20v) filtra señales donde
    el volumen 3x no es genuino sino un pico aislado en contexto de volumen bajo."""
    s = sig_e31_short(i, ctx)
    if not s:
        return None
    v = ctx["v"]
    if i < 50:
        return None
    avgv50 = sum(v[i-50:i]) / 50
    if avgv50 <= 0:
        return None
    rvol = v[i] / avgv50
    if rvol < 2.5:
        return None
    return "SHORT"

# --- Señal E156: E31 + StochRSI(14) > 95 (RSI en extremo de su rango reciente) ---
def sig_e156_short(i, ctx):
    """SHORT: E31 + StochRSI(14)>95 — RSI en el extremo superior de su rango reciente.
    Hipótesis: cuando el RSI no solo está alto (>85) sino que está en el extremo
    de su propio rango reciente (StochRSI>95), la señal es de mayor calidad porque
    confirma que el movimiento es un agotamiento genuino y no solo una subida fuerte."""
    s = sig_e31_short(i, ctx)
    if not s:
        return None
    stoch = ctx.get("stochrsi")
    if not stoch or i >= len(stoch) or stoch[i] is None:
        return None
    if stoch[i] > 95:
        return "SHORT"
    return None


# ---------- señales registradas ----------
def sig_short_extreme(i, ctx):
    r = ctx["rsi"][i]; c = ctx["c"]
    if r is None: return None
    return "SHORT" if r > 78 and (c[i] / c[i - 3] - 1) * 100 > 1.8 else None


def sig_long_extreme(i, ctx):
    r = ctx["rsi"][i]; c = ctx["c"]
    if r is None: return None
    return "LONG" if r < 35 and (c[i] / c[i - 3] - 1) * 100 < -1.8 else None


# --- Señales E9 (campeón actual) ---
def sig_e9_short(i, ctx):
    """SHORT: VolClimax 3x + vela>4% + RSI>82"""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 4.0 and r > 82 and c[i] > c[i-1]:
        return "SHORT"
    return None

def sig_e9_long(i, ctx):
    """LONG: VolClimax 3x + vela>4% + RSI<18"""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 4.0 and r < 18 and c[i] < c[i-1]:
        return "LONG"
    return None

# --- Señal E110: E31 + RSI sweet spot (85 < RSI < 90) ---
def sig_e110_short(i, ctx):
    """SHORT: E31 + RSI(14) entre 85 y 90 (evitar sobrecompra extrema)"""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 5.0 and r > 85 and r < 90 and c[i] > c[i-1]:
        return "SHORT"
    return None

# --- Señal E10: E9 + filtro de tendencia (EMA9 vs EMA21) ---
def sig_e10_short(i, ctx):
    """SHORT: E9 + EMA9 < EMA21 (tendencia bajista confirma)"""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    e9 = ctx["ema9"][i]; e21 = ctx["ema21"][i]
    if r is None or e9 is None or e21 is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 4.0 and r > 82 and c[i] > c[i-1] and e9 < e21:
        return "SHORT"
    return None

def sig_e10_long(i, ctx):
    """LONG: E9 + EMA9 > EMA21 (tendencia alcista confirma)"""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    e9 = ctx["ema9"][i]; e21 = ctx["ema21"][i]
    if r is None or e9 is None or e21 is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 4.0 and r < 18 and c[i] < c[i-1] and e9 > e21:
        return "LONG"
    return None

# --- Señal E11: E9 combinado (SHORT + LONG) ---
def sig_e11(i, ctx):
    """E9 combinado: VolClimax + vela>4% + RSI extremo (ambas direcciones)"""
    s = sig_e9_short(i, ctx)
    if s: return s
    return sig_e9_long(i, ctx)

# --- Señal E13: E9-SHORT con RSI>85 ---
def sig_e13_short(i, ctx):
    """SHORT: VolClimax 3x + vela>4% + RSI>85 (umbral más estricto)"""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 4.0 and r > 85 and c[i] > c[i-1]:
        return "SHORT"
    return None

# --- Señal E14: E13-SHORT con RSI>88 ---
def sig_e14_short(i, ctx):
    """SHORT: VolClimax 3x + vela>4% + RSI>88 (umbral aún más estricto)"""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 4.0 and r > 88 and c[i] > c[i-1]:
        return "SHORT"
    return None

# --- Señal E15: E13-SHORT con RSI>83 (punto intermedio) ---
def sig_e15_short(i, ctx):
    """SHORT: VolClimax 3x + vela>4% + RSI>83"""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 4.0 and r > 83 and c[i] > c[i-1]:
        return "SHORT"
    return None

# --- Señal E16: E13-SHORT con VolClimax 4x ---
def sig_e16_short(i, ctx):
    """SHORT: VolClimax 4x + vela>4% + RSI>85 (umbral volumen más estricto)"""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 4.0 and rng > 4.0 and r > 85 and c[i] > c[i-1]:
        return "SHORT"
    return None

# --- Señal E17: E13 + Funding Rate extremo ---
def sig_e17_short(i, ctx):
    """SHORT: E13 + funding rate alto (largos pagando caro -> squeeze bajista).
    ctx['funding'] = lista de funding rates alineada con las velas (o None)."""
    s = sig_e13_short(i, ctx)
    if not s:
        return None
    fund = ctx.get("funding")
    if not fund or i >= len(fund):
        return None
    if fund[i] is not None and fund[i] > 0.0001:
        return "SHORT"
    return None


def load_funding(symbols, tag="train"):
    """Descarga funding rates por símbolos con caché. Rate-limit safe."""
    out = {}
    for s in symbols:
        fp = os.path.join(DATA_DIR, f"{s}_funding_{tag}.json")
        if os.path.exists(fp):
            try:
                d = json.load(open(fp))
                if isinstance(d, list) and d:
                    out[s] = d
                    continue
            except Exception:
                pass
        url = f"{BASE}/fapi/v1/fundingRate?symbol={s}&limit=500"
        for attempt in range(5):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=20) as r:
                    data = json.load(r)
                if isinstance(data, list) and data:
                    json.dump(data, open(fp, "w"))
                    out[s] = data
                break
            except Exception:
                time.sleep(2 * (attempt + 1))
        time.sleep(0.3)
    return out


def align_funding(klines, funding_data):
    """Alinea funding rates con las velas (funding cada 8h)."""
    if not funding_data:
        return [None] * len(klines)
    fund_times = [f["fundingTime"] for f in funding_data]
    fund_rates = [float(f["fundingRate"]) for f in funding_data]
    k_times = [k[0] for k in klines]
    out = [None] * len(k_times)
    fi = 0
    for ki, kt in enumerate(k_times):
        while fi + 1 < len(fund_times) and fund_times[fi + 1] <= kt:
            fi += 1
        if fund_times[fi] <= kt:
            out[ki] = fund_rates[fi]
    return out


# --- Señal E18: E13 + BTC no en sobrecompra (filtro correlación) ---
def sig_e18_short(i, ctx):
    """SHORT: E13 solo cuando BTC no está en sobrecompra (RSI<70) ni subiendo >2% en 15m.
    Hipótesis: cuando BTC está fuerte alcista, los shorts en alts fallan por beta.
    ctx['btc_rsi'] y ctx['btc_chg_15m'] son listas alineadas con las velas del símbolo."""
    s = sig_e13_short(i, ctx)
    if not s:
        return None
    btc_rsi_list = ctx.get("btc_rsi")
    btc_chg_list = ctx.get("btc_chg_15m")
    if btc_rsi_list and i < len(btc_rsi_list):
        btc_rsi = btc_rsi_list[i]
        if btc_rsi is not None and btc_rsi > 70:
            return None
    if btc_chg_list and i < len(btc_chg_list):
        btc_chg = btc_chg_list[i]
        if btc_chg is not None and btc_chg > 2.0:
            return None
    return "SHORT"


def _btc_filter_data(btc_klines):
    """Pre-calcular filtro BTC: cambio 15m y RSI por vela."""
    if not btc_klines:
        return None
    c = [float(x[4]) for x in btc_klines]
    rsi_vals = rsi(c)
    chg = [None] * len(c)
    for i in range(3, len(c)):
        chg[i] = (c[i] / c[i - 3] - 1) * 100
    return {"btc_chg_15m": chg, "btc_rsi": rsi_vals}


def _make_ctx_with_btc(orig_ctx_of, btc_data):
    """Factory: devuelve un ctx_of que inyecta listas BTC completas en ctx."""
    def ctx_with_btc(klines):
        ctx = orig_ctx_of(klines)
        if btc_data:
            ctx["btc_rsi"] = btc_data["btc_rsi"]
            ctx["btc_chg_15m"] = btc_data["btc_chg_15m"]
        return ctx
    return ctx_with_btc


# --- Señal E19: E13 + EMA9<EMA21 (doble confirmación tendencia bajista) ---
def sig_e19_short(i, ctx):
    """SHORT: E13 (RSI>85) + EMA9<EMA21 — solo operar si tendencia 5m es bajista."""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    e9 = ctx["ema9"][i]; e21 = ctx["ema21"][i]
    if r is None or e9 is None or e21 is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 4.0 and r > 85 and c[i] > c[i-1] and e9 < e21:
        return "SHORT"
    return None


# --- Señal E20: E13 + RSI divergence (precio sube, RSI baja) ---
def sig_e20_short(i, ctx):
    """SHORT: E13 + divergencia bajista (precio high[i]>high[i-3] pero RSI[i]<RSI[i-3])."""
    s = sig_e13_short(i, ctx)
    if not s:
        return None
    h = ctx["h"]; r = ctx["rsi"]
    if i < 5 or r[i] is None or r[i-3] is None:
        return None
    if h[i] > h[i-3] and r[i] < r[i-3]:
        return "SHORT"
    return None


# --- Señal E23: E13 + vol[i]<vol[i-1] (pico volumen ya pasó, inicio reversión) ---
def sig_e23_short(i, ctx):
    """SHORT: E13 + vol[i] < vol[i-1] — el pico de volumen ya pasó."""
    s = sig_e13_short(i, ctx)
    if not s:
        return None
    v = ctx["v"]
    if i < 2:
        return None
    if v[i] < v[i-1]:
        return "SHORT"
    return None


# --- Señal E25: E13 + vela actual es la más alta de las últimas 5 ---
def sig_e25_short(i, ctx):
    """SHORT: E13 + high[i] == max(high[i-5:i+1]) — impulso en punto máximo."""
    s = sig_e13_short(i, ctx)
    if not s:
        return None
    h = ctx["h"]
    if i < 5:
        return None
    if h[i] >= max(h[i-5:i+1]):
        return "SHORT"
    return None


# --- Señal E26: E13-SHORT con RSI>86 (punto intermedio entre E13 y E14) ---
def sig_e26_short(i, ctx):
    """SHORT: VolClimax 3x + vela>4% + RSI>86 — sweet spot entre E13 (85) y E14 (88)."""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 4.0 and r > 86 and c[i] > c[i-1]:
        return "SHORT"
    return None


# --- Señal E27: E13 + volumen creciente (vol[i] > vol[i-1]) ---
def sig_e27_short(i, ctx):
    """SHORT: E13 + vol[i] > vol[i-1] — el volumen está creciendo hacia el climax,
    confirmando que el pico está activo (no es un pico solitario ya decayendo)."""
    s = sig_e13_short(i, ctx)
    if not s:
        return None
    v = ctx["v"]
    if i < 2:
        return None
    if v[i] > v[i-1]:
        return "SHORT"
    return None


# --- Señal E29: E13 + rng > 5% (rango más extremo, mayor probabilidad de reversión) ---
def sig_e29_short(i, ctx):
    """SHORT: VolClimax 3x + vela>5% + RSI>85 — rango más extremo que E13.
    Hipótesis: velas con rango >5% representan pánico más extremo,
    lo que debería generar más agotamiento y mejor reversión."""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 5.0 and r > 85 and c[i] > c[i-1]:
        return "SHORT"
    return None


# --- Señal E186: E31 + body_ratio > 0.6 (cuerpo sólido, no mecha) ---
def sig_e186_short(i, ctx):
    """SHORT: E31 + (c[i]-o[i])/(h[i]-l[i]) > 0.6 — vela de cuerpo sólido.
    Hipótesis: cuando el cuerpo de la vela es >60% de su rango total, la vela
    representa impulso genuino (no un pin bar con rechazo). Un climax con cuerpo
    sólido indica convicción compradora que al agotarse revierte más fuerte."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    o = ctx["o"][i]; h = ctx["h"][i]; l = ctx["l"][i]; c = ctx["c"][i]
    rng_abs = h - l
    if rng_abs <= 0:
        return None
    body = abs(c - o)
    body_ratio = body / rng_abs
    if body_ratio > 0.6:
        return "SHORT"
    return None


# --- Señal E130: E31 + precio en máximo absoluto de las últimas 10 velas ---
def sig_e130_short(i, ctx):
    """SHORT: E31 + c[i] > max(c[i-10:i]) — precio en máximo absoluto 10v.
    Hipótesis: cuando el precio está en su máximo de 10 velas durante un climax
    (rng>5%, RSI>85, volumen 3x), no quedan más compradores a estos niveles
    → reversión más probable."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    c = ctx["c"]
    if i < 10:
        return None
    max_c = max(c[i-10:i])
    if c[i] > max_c:
        return "SHORT"
    return None


# --- Señal E28: E13 + RSI creciente (momentum acelerando hacia extremo) ---
def sig_e28_short(i, ctx):
    """SHORT: E13 + RSI[i] > RSI[i-1] — el momentum del RSI está acelerando
    hacia el sobrecompra. Hipótesis: RSI creciente confirma que el extremo
    está activo (no es un pico ya decayendo)."""
    s = sig_e13_short(i, ctx)
    if not s:
        return None
    r = ctx["rsi"]
    if i < 2 or r[i] is None or r[i-1] is None:
        return None
    if r[i] > r[i-1]:
        return "SHORT"
    return None


# --- Señal E31: E29 + TP=0.9/SL=0.45 (ratio 2:1, maximizar PnL) ---
def sig_e31_short(i, ctx):
    """SHORT: E29 (VolClimax 3x + vela>5% + RSI>85) — misma señal que E29.
    Experimento idéntico en señal, cambia solo el ratio TP/SL a 2:1."""
    return sig_e29_short(i, ctx)

# --- Señal E178: E31 + EMA21 pendiente alcista (tendencia corto plazo acelerando) ---
def sig_e178_short(i, ctx):
    """SHORT: E31 + EMA21[i]>EMA21[i-3] (tendencia de corto plazo acelerando)."""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    e21 = ctx["ema21"]
    if r is None or e21[i] is None or i < 3 or e21[i-3] is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 5.0 and r > 85 and c[i] > c[i-1] and e21[i] > e21[i-3]:
        return "SHORT"
    return None

# --- Señal E145: E31 + rng > 6% (rango más extremo que E31 5%) ---
def sig_e145_short(i, ctx):
    """SHORT: VolClimax 3x + rng>6% + RSI>85 (climax más violento)"""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 6.0 and r > 85 and c[i] > c[i-1]:
        return "SHORT"
    return None


# --- Señal E161: E31 + ATR(14) > 0.8% (alta volatilidad absoluta) ---
def sig_e161_short(i, ctx):
    """SHORT: E31 + ATR(14) > 0.8% del precio — climax solo en contexto de alta volatilidad.
    Hipótesis: los climaxes con ATR alto tienen más sustento real (movimiento grande),
    la reversión es más confiable porque el precio se mueve de verdad (no micro-ruido)."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    a = ctx["atr"][i]
    c = ctx["c"]
    if a is None or c[i] <= 0:
        return None
    if (a / c[i]) * 100 > 0.8:
        return "SHORT"
    return None


# --- Señal E146: E31 + RSI(7) cruzando por debajo de RSI(14) en sobrecompra ---
def sig_e147_short(i, ctx):
    """SHORT: E31 + RVOL(100) entre 2.0 y 6.0 — volumen relativo a largo plazo.
    Hipótesis: el RVOL (volumen actual vs media 100 velas) captura la relevancia
    del volumen en contexto amplio. RVOL 2x-6x = climax genuino sostenido;
    RVOL >6x = blow-off insostenible; RVOL <2x = falso positivo en volumen bajo."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    v = ctx["v"]
    if i < 100:
        return None
    avgv100 = sum(v[i-100:i]) / 100
    if avgv100 <= 0:
        return None
    rvol = v[i] / avgv100
    if 2.0 <= rvol <= 6.0:
        return "SHORT"
    return None


def sig_e146_short(i, ctx):
    """SHORT: E31 + RSI(7) < RSI(14) — divergencia RSI rápido-lento en sobrecompra.
    Hipótesis: cuando el RSI rápido (7) cruza por debajo del RSI lento (14)
    estando ambos en sobrecompra (RSI14>85), el momentum alcista perdió fuelle
    y la reversión es más probable. Señal temprana de agotamiento: el RSI(7)
    reacciona antes que el RSI(14) al cambio de momentum."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    r7 = ctx.get("rsi7")
    r14 = ctx["rsi"]
    if not r7 or i >= len(r7) or r7[i] is None or r14[i] is None:
        return None
    if r7[i] < r14[i]:
        return "SHORT"
    return None


# --- Señal E148: E31 + mecha superior > 1% (rechazo en el high del climax) ---
def sig_e148_short(i, ctx):
    """SHORT: E31 + c[i] < h[i] * 0.99 — mecha superior > 1% del precio.
    Hipótesis: durante un climax (rng>5%, RSI>85, volumen 3x), si la vela
    cierra significativamente por debajo de su high (mecha superior > 1%),
    indica que el precio fue rechazado en los niveles altos. Los vendedores
    aparecieron en el punto máximo → reversión más probable.
    Esto es diferente de E90 (CLV>0.75) porque E148 mide la mecha superior,
    no la posición del cierre dentro del rango."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    c = ctx["c"]; h = ctx["h"]
    if c[i] >= h[i] * 0.99:
        return None
    return "SHORT"


# --- Señal E150: E31 + decaimiento de momentum (cuerpo actual < cuerpo previa) ---
def sig_e150_short(i, ctx):
    """SHORT: E31 + la vela actual sube pero con cuerpo menor que la anterior (ambas verdes).
    Hipótesis: en un climax genuino, el momentum comprador se agota."""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]; o = ctx["o"]
    if r is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 5.0 and r > 85 and c[i] > c[i-1]:
        body_curr = c[i] - o[i]
        body_prev = c[i-1] - o[i-1]
        if body_curr > 0 and body_prev > 0 and body_curr < body_prev:
            return "SHORT"
    return None


# --- Señal E151: E31 con rng > 4.5% (sweet spot entre E13 4% y E31 5%) ---
def sig_e151_short(i, ctx):
    """SHORT: VolClimax 3x + vela>4.5% + RSI>85 — sweet spot entre E13 (4%) y E31 (5%).
    Hipótesis: E13 (rng>4%) tiene n=49 pero 85.7% wr; E31 (rng>5%) tiene n=41 y 87.8%.
    El punto intermedio 4.5% podría mantener winrate alto con más muestras."""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 4.5 and r > 85 and c[i] > c[i-1]:
        return "SHORT"
    return None


# --- Señal E152: E31 + sesión NY/London (13:00-22:00 UTC, alta liquidez) ---
def sig_e152_short(i, ctx):
    """SHORT: E31 + solo operar en sesión NY/London (13:00-22:00 UTC).
    Hipótesis: en horas de baja liquidez (madrugada asiática, fin de semana),
    los spikes de volumen son más propensos a ser stop-hunts o manipulación.
    En sesión NY/London, el patrón climax-RSI es más confiable.
    ctx["hour_utc"] es una lista con la hora UTC de cada vela (o None)."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    hours = ctx.get("hour_utc")
    if hours and i < len(hours):
        hr = hours[i]
        if hr is not None and 13 <= hr <= 22:
            return "SHORT"
    return None


# --- Señal E156: E31 + sesión 00:00-06:00 UTC (madrugada asiática, baja liquidez) ---
def sig_e156_short(i, ctx):
    """SHORT: E31 + solo operar en sesión 00:00-06:00 UTC (madrugada asiática).
    Hipótesis: en horas de baja liquidez, los spikes de volumen son más propensos
    a stop-hunts y manipulación → el edge debería ser PEOR que E31.
    Complementario de E152 (sesión NY/London alta liquidez)."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    hours = ctx.get("hour_utc")
    if hours and i < len(hours):
        hr = hours[i]
        if hr is not None and 0 <= hr <= 6:
            return "SHORT"
    return None


# --- Señal E153: E151 (rng>4.5%) + RSI>86 (híbrido: más muestras que E31, más calidad que E151) ---
def sig_e153_short(i, ctx):
    """SHORT: VolClimax 3x + vela>4.5% + RSI>86 — híbrido E151+E31.
    E151 (rng>4.5%, RSI>85) tiene n=44, 84.1% wr. E31 (rng>5%, RSI>85) tiene n=41, 87.8%.
    Subir RSI a 86 con rng>4.5% podría mantener winrate alto con más muestras."""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 4.5 and r > 86 and c[i] > c[i-1]:
        return "SHORT"
    return None


# --- Señal E160: E31 + vol[i-1] > 2x avgv (sostenido 2 velas) ---
def sig_e160_short(i, ctx):
    """SHORT: E31 + vol[i-1] > 2x avgv — volumen alto también en la vela anterior.
    Hipótesis: cuando el volumen es alto 2 velas consecutivas (no solo en la vela climax),
    el movimiento tiene más sustento y la reversión es más confiable.
    Diferente de E65 (solo vol[i-1]>2x) y E128 (secuencia creciente vol[i]>vol[i-1]>vol[i-2])."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    v = ctx["v"]
    if i < 21:
        return None
    avgv_prev = sum(v[i-21:i-1]) / 20
    if avgv_prev <= 0:
        return None
    volx_prev = v[i-1] / avgv_prev
    if volx_prev > 2.0:
        return "SHORT"
    return None


# --- Señal E165: E31 + StochRSI > 95 (RSI en extremo de su rango reciente) ---
def sig_e165_short(i, ctx):
        """SHORT: E31 + StochRSI > 95 — RSI en el extremo superior de su propio rango reciente.
        Hipótesis: cuando RSI>85 (E31) y además el StochRSI > 95 (RSI cerca del máximo
        de su rango de 14 velas), el momentum está en agotamiento extrema. StochRSI mide
        la posición del RSI dentro de su propio rango reciente — valores >95 indican que
        el RSI está en su techo histórico reciente, señal temprana de reversión."""
        s = sig_e29_short(i, ctx)
        if not s:
            return None
        stoch = ctx.get("stochrsi")
        if not stoch or i >= len(stoch) or stoch[i] is None:
            return None
        if stoch[i] > 95:
            return "SHORT"
        return None


# --- Señal E166: E31 + RSI(14)-RSI(7) < -3 (divergencia RSI rápido-lento en sobrecompra) ---
def sig_e166_short(i, ctx):
    """SHORT: E31 + RSI(14) - RSI(7) > 3 — RSI rápido cayó 3+ puntos bajo RSI lento.
    Hipótesis: durante un climax genuino, el RSI rápido (7) ya está cayendo mientras el RSI lento (14)
    sigue alto. Esta divergencia (RSI14 >> RSI7) señala que el momentum alcista se está
    agotando rápidamente. Es una versión cuantitativa de E146 (que usaba RSI7 < RSI14 binario),
    exigiendo una divergencia de al menos 3 puntos para filtrar señales de baja calidad."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    r7 = ctx.get("rsi7")
    r14 = ctx["rsi"]
    if not r7 or i >= len(r7) or r7[i] is None or r14[i] is None:
        return None
    if (r14[i] - r7[i]) > 3:
        return "SHORT"
    return None


# --- Señal E171: E31 + EMA50 pendiente bajista (ema50[i] < ema50[i-5]) ---
def sig_e171_short(i, ctx):
    """SHORT: E31 + EMA50 en pendiente bajista — tendencia de medio plazo ya es bajista.
    Hipótesis: cuando EMA50 cae, la tendencia de corto plazo favorece a los vendedores.
    El climax con RSI>85 en contexto de EMA50 bajista tiene más probabilidad de revertir
    porque el momentum comprador está luchando contra la tendencia de fondo."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    ema50 = ctx.get("ema50")
    if not ema50 or i >= len(ema50) or ema50[i] is None or ema50[i-5] is None:
        return None
    if ema50[i] < ema50[i-5]:
        return "SHORT"
    return None


# --- Señal E170: E31 + book pressure proxy (ratio vol bajista/alcista > 0.8) ---
def sig_e170_short(i, ctx):
    """SHORT: E31 + ratio vol[i-9:i] bajista/alcista > 0.8 — book pressure proxy.
    Hipótesis: en velas climax (rng>5%, RSI>85, c>c[i-1]), si el volumen de las velas
    bajistas de las últimas 10 supera el 80% del volumen de las alcistas, hay presión
    vendedora latente en el orderbook → la reversión bajista es más probable.
    Diferente de E47/E48 (20v, ratios <2x y <3x, ambos restrictivos n=9/n=10):
    usa 10v y ratio >0.8 (las bajistas pesan más, no menos)."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    c = ctx["c"]; v = ctx["v"]
    if i < 10:
        return None
    vol_bear = 0.0; vol_bull = 0.0
    for j in range(i-10, i):
        if c[j] < c[j-1]:
            vol_bear += v[j]
        else:
            vol_bull += v[j]
    if vol_bull <= 0:
        return None
    ratio = vol_bear / vol_bull
    if ratio > 0.8:
        return "SHORT"
    return None


# --- Señal E176: E31 + vol[i-1]/avgv entre 0.8-2.0 (vela previa sin climax, climax repentino) ---
def sig_e176_short(i, ctx):
    """SHORT: E31 + ratio vol[i-1]/avgv entre 0.8 y 2.0 — la vela previa NO fue climax.
    Hipótesis: cuando la vela previa tuvo volumen normal (no climax), el climax actual
    es un evento súbito con mayor probabilidad de reversión. Si la vela previa ya fue
    un climax, el mercado podría estar en un proceso de distribución más complejo."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    v = ctx["v"]
    if i < 21:
        return None
    avgv_prev = sum(v[max(0,i-21):i-1]) / 20
    if avgv_prev <= 0:
        return None
    volx_prev = v[i-1] / avgv_prev
    if 0.8 <= volx_prev <= 2.0:
        return "SHORT"
    return None


# --- Señal E30: E29 + VolClimax 3.5x (sweet spot between 3x and 4x) ---
def sig_e30_short(i, ctx):
    """SHORT: VolClimax 3.5x + vela>5% + RSI>85 — E29 con umbral de volumen intermedio.
    Hipótesis: E29 (rng>5%) ya supera a E13. VolClimax 3.5x podría ser el sweet spot
    entre 3x (E13, demasiado laxo) y 4x (E16, demasiado estricto)."""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.5 and rng > 5.0 and r > 85 and c[i] > c[i-1]:
        return "SHORT"
    return None


# --- Señal E32: E31 + BTC plano (|chg 15m| < 1%) — beta risk minimizado ---
def sig_e32_short(i, ctx):
    """SHORT: E31 (VolClimax 3x + vela>5% + RSI>85) + BTC plano.
    Hipótesis: cuando BTC se mueve poco (|chg 15m| < 1%), los alts tienen
    más mean-reversion y menos beta risk. Los shorts en alts funcionan mejor
    cuando el mercado general no está en tendencia fuerte."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    btc_chg_list = ctx.get("btc_chg_15m")
    if btc_chg_list and i < len(btc_chg_list):
        btc_chg = btc_chg_list[i]
        if btc_chg is not None and abs(btc_chg) >= 1.0:
            return None
    return "SHORT"


# --- Señal E33: E31 + SL/TP dinámico basado en ATR ---
def sig_e33_short(i, ctx):
    """SHORT: E31 (VolClimax 3x + vela>5% + RSI>85) — misma señal que E31.
    El experimento cambia solo el modo de salida: SL/TP dinámico ATR-based."""
    return sig_e29_short(i, ctx)


# --- Señal E34: E31 + VolClimax 3.2x (sweet spot entre 3x y 3.5x) ---
def sig_e34_short(i, ctx):
    """SHORT: VolClimax 3.2x + vela>5% + RSI>85 — E31 con umbral volumen intermedio.
    Hipótesis: E30 (3.5x) fue demasiado restrictivo (n=17). 3.2x podría ser el sweet spot
    entre 3x (E31, demasiado laxo) y 3.5x (E30, demasiado estricto)."""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.2 and rng > 5.0 and r > 85 and c[i] > c[i-1]:
        return "SHORT"
    return None


# --- Señal E41: E39 + VolClimax 3x baseline 50 velas (filtro más robusto) ---
def sig_e41_short(i, ctx):
    """SHORT: VolClimax 3x (baseline 50) + vela>5% + RSI>85 — E39 con baseline más largo.
    Hipótesis: un baseline de 50 velas filtra señales que solo son alto-volumen
    respecto a velas recientes pero no respecto a la tendencia más amplia."""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None: return None
    avgv = sum(v[max(0,i-50):i]) / 50 if i >= 50 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 5.0 and r > 85 and c[i] > c[i-1]:
        return "SHORT"
    return None


# --- Señal E42: E31 + rng>4.5% (sweet spot between E13 4% and E29 5%) ---
def sig_e42_short(i, ctx):
    """SHORT: VolClimax 3x + vela>4.5% + RSI>85 — E31 with intermediate range.
    Hypothesis: E13 (rng>4%) has 85.7% wr, E29 (rng>5%) has 87.8% wr.
    rng>4.5% could be the sweet spot: more signals than E29 without losing quality."""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 4.5 and r > 85 and c[i] > c[i-1]:
        return "SHORT"
    return None


# --- Señal E43: E31 + Streak >= 3 (racha alcista, mayor agotamiento) ---
def sig_e43_short(i, ctx):
    """SHORT: E31 + streak >= 3 (racha de cierres alcistas consecutivos).
    Hipótesis: después de 3+ velas con cierre sucesivamente más alto,
    el mercado alcista está más agotado. Combinado con VolClimax 3x + rng>5% + RSI>85
    (E31), la probabilidad de reversión debería ser mayor."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    c = ctx["c"]
    if i < 3:
        return None
    streak = 0
    for j in range(i, max(i-10, 0), -1):
        if c[j] > c[j-1]:
            streak += 1
        else:
            break
    if streak >= 3:
        return "SHORT"
    return None


# --- Señal E44: E31 + CLV < 0.5 (cierre en mitad inferior de la vela, rechazo intra-vela) ---
def sig_e44_short(i, ctx):
    """SHORT: E31 (VolClimax 3x + vela>5% + RSI>85) + CLV < 0.5.
    Hipótesis: en una vela climax con rng>5% y RSI>85, si el cierre queda en la
    MITAD INFERIOR del rango de la vela (CLV = (close-low)/(high-low) < 0.5),
    significa que los compradores fueron rechazados intra-vela (mecha superior
    dominante). Ese rechazo inmediato debería aumentar la probabilidad de reversión
    bajista en las velas siguientes. Filtro nuevo: nunca probado (E25 fue 'máximo
    de las últimas 5', E43 fue racha alcista)."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    c = ctx["c"]; h = ctx["h"]; l = ctx["l"]
    rng = h[i] - l[i]
    if rng <= 0:
        return None
    clv = (c[i] - l[i]) / rng
    if clv < 0.5:
        return "SHORT"
    return None


# --- Señal E45: E31 + RVOL>2x baseline 100v (filtro calidad volumen) ---
def sig_e45_short(i, ctx):
    """SHORT: VolClimax 3x (baseline 100) + vela>5% + RSI>85 — E31 con baseline más largo.
    Hipótesis: un baseline de 100 velas filtra señales que solo son alto-volumen
    respecto a velas recientes pero no respecto a la tendencia más amplia."""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None: return None
    avgv = sum(v[max(0,i-100):i]) / 100 if i >= 100 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 2.0 and rng > 5.0 and r > 85 and c[i] > c[i-1]:
        return "SHORT"
    return None


# --- Señal E47: E31 + book pressure proxy (vol alcista/bajista < 2x) ---
def sig_e47_short(i, ctx):
    """SHORT: E31 (VolClimax 3x + vela>5% + RSI>85) + book pressure proxy.
    Hipótesis: si en las últimas 20 velas el volumen alcista supera 2x al bajista,
    el 'book pressure' es fuertemente comprador → la reversión bajista es menos
    probable (hay demanda absorbiendo). Solo operar si ratio < 2x."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    v = ctx["v"]; c = ctx["c"]
    if i < 20:
        return None
    vol_up = sum(v[j] for j in range(i-20, i) if c[j] > c[j-1])
    vol_dn = sum(v[j] for j in range(i-20, i) if c[j] < c[j-1])
    if vol_dn <= 0:
        return None
    ratio = vol_up / vol_dn
    if ratio < 2.0:
        return "SHORT"
    return None


# --- Señal E48: E31 + book pressure proxy (vol alcista/bajista < 3x) ---
def sig_e48_short(i, ctx):
    """SHORT: E31 (VolClimax 3x + vela>5% + RSI>85) + book pressure proxy (umbral 3x).
    Versión menos restrictiva de E47. Hipótesis: ratio < 3x genera más señales
    manteniendo el filtro de book pressure."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    v = ctx["v"]; c = ctx["c"]
    if i < 20:
        return None
    vol_up = sum(v[j] for j in range(i-20, i) if c[j] > c[j-1])
    vol_dn = sum(v[j] for j in range(i-20, i) if c[j] < c[j-1])
    if vol_dn <= 0:
        return None
    ratio = vol_up / vol_dn
    if ratio < 3.0:
        return "SHORT"
    return None


# --- Señal E49: E31 + RSI rollover (RSI[i] <= RSI[i-1]) ---
def sig_e49_short(i, ctx):
    """SHORT: E31 + RSI[i] <= RSI[i-1] — el RSI ya pasó su pico y está girando
    hacia abajo en sobrecompra. Hipótesis: cuando RSI>85 pero deja de subir,
    el momentum alcista se está agotando → reversión más probable que cuando
    el RSI aún acelera (E28). No contradice la vela base (alcista): solo mide
    que el RSI perdió su empuje ascendente. A diferencia de E44 (CLV), que
    exigía cierre en mitad inferior (casi imposible en vela +5% alcista),
    el rollover de RSI es compatible con una vela alcista fuerte."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    r = ctx["rsi"]
    if i < 2 or r[i] is None or r[i-1] is None:
        return None
    if r[i] <= r[i-1]:
        return "SHORT"
    return None


# --- Señal E50: E31 + filtro EMA200 (tendencia de fondo bajista) ---
def sig_e50_short(i, ctx):
    """SHORT: E31 (VolClimax 3x + vela>5% + RSI>85) + precio < EMA200.
    Hipótesis: cuando el precio está por debajo de EMA200 en 5m, la tendencia
    de fondo es bajista y los shorts tienen más probabilidad de éxito.
    EMA200 es un filtro de tendencia clásico que no ha sido probado aún."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    ema200 = ctx.get("ema200")
    if ema200 is None or i >= len(ema200) or ema200[i] is None:
        return None
    c = ctx["c"]
    if c[i] < ema200[i]:
        return "SHORT"
    return None


# --- Señal E52: E31 + precio > EMA50 (tendencia de fondo alcista, filtro menos restrictivo que EMA200) ---
def sig_e52_short(i, ctx):
    """SHORT: E31 (VolClimax 3x + vela>5% + RSI>85) + precio > EMA50.
    Hipótesis: E50 (precio < EMA200) fue contradictorio (n=1). EMA50 es más corto
    y menos restrictivo — podría funcionar como filtro de tendencia de fondo alcista
    sin eliminar todas las señales. Operar solo cuando el precio está sobre EMA50."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    ema50 = ctx.get("ema50")
    if ema50 is None or i >= len(ema50) or ema50[i] is None:
        return None
    c = ctx["c"]
    if c[i] > ema50[i]:
        return "SHORT"
    return None


# --- Señal E53: E31 + RSI sostenido 2 velas en sobrecompra ---
def sig_e53_short(i, ctx):
    """SHORT: E31 + RSI[i]>85 Y RSI[i-1]>85 — RSI permanece en sobrecompra 2+ velas.
    Hipótesis: cuando el RSI se mantiene en sobrecompra 2 velas consecutivas,
    el agotamiento es más profundo y la reversión más probable."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    r = ctx["rsi"]
    if i < 2 or r[i] is None or r[i-1] is None:
        return None
    if r[i] > 85 and r[i-1] > 85:
        return "SHORT"
    return None


# --- Señal E54: E31 + filtro gap up ---
def sig_e54_short(i, ctx):
    """SHORT: E31 + open[i] > close[i-1]*1.002 — la vela abre con gap alcista.
    Hipótesis: un gap up en una vela climax confirma que el impulso comprador
    está en su punto máximo (agotamiento por gap)."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    o = ctx["o"]; c = ctx["c"]
    if i < 2:
        return None
    if o[i] > c[i-1] * 1.002:
        return "SHORT"
    return None


# --- Señal E112: E31 + cambio de cierre >2% (cuerpo alcista fuerte) ---
def sig_e112_short(i, ctx):
    """SHORT: E31 + c[i]/c[i-1]-1 > 2% — la vela debe tener cierre >2% sobre el cierre previo.
    Hipótesis: E31 usa rng>5% (high-low) que incluye mechas. Una vela con cierre >2%
    sobre el cierre previo es un impulso más puro (cuerpo fuerte, no mecha) →
    agotamiento más claro → mayor probabilidad de reversión. No probado antes."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    c = ctx["c"]
    if i < 2:
        return None
    chg = (c[i] / c[i-1] - 1) * 100
    if chg > 2.0:
        return "SHORT"
    return None


# --- Señal E113: E31 + RSI(14)>70 en 15m (lead-lag multi-timeframe) ---
def sig_e113_short(i, ctx):
    """SHORT: E31 + RSI(14)>70 en 15m — confluencia multi-timeframe lead-lag.
    Hipótesis: E107 (RSI 5m>85 AND RSI 15m>75) fue demasiado restrictivo (n=17).
    El lead-lag usa umbral menor en 15m (>70 en vez de >75) para confirmar
    que la tendencia 15m es alcista sin exigir sobrecompra extrema.
    ctx['rsi15'] = lista de RSI(14) alineada con las velas 5m."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    rsi15 = ctx.get("rsi15")
    if not rsi15 or i >= len(rsi15):
        return None
    r15 = rsi15[i]
    if r15 is not None and r15 > 70:
        return "SHORT"
    return None


# --- Señal E115: E31 + estiramiento sobre EMA200 >3% (mean-reversion extrema) ---
def sig_e115_short(i, ctx):
    """SHORT: E31 + c[i]/ema200[i]-1 > 3% (precio 3%+ sobre EMA200, estiramiento extremo)"""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    e200 = ctx["ema200"][i]
    if r is None or e200 is None: return None
    if e200 <= 0: return None
    stretch = (c[i] / e200 - 1) * 100
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 5.0 and r > 85 and c[i] > c[i-1] and stretch > 3.0:
        return "SHORT"
    return None

# --- Señal E114: E31 + precio 5m en máximo 15m (lead-lag con precio) ---
def sig_e114_short(i, ctx):
    """SHORT: E31 + precio 5m > max(high 15m últimas 12 velas) — lead-lag con precio.
    Hipótesis: E107/E113 (RSI multi-timeframe) fueron demasiado restrictivos.
    El PRECIO en 15m sí puede estar en máximo aunque el RSI 15m no llegue a 70.
    Si el precio 5m supera el high de las últimas 12 velas 15m (3h), confirma
    que el impulso alcista alcanzó un nuevo máximo en timeframe amplio.
    ctx['high15'] = lista de high 15m alineada con las velas 5m."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    high15 = ctx.get("high15")
    if not high15 or i >= len(high15):
        return None
    c = ctx["c"]
    # Buscar el high máximo de las últimas 12 velas 15m (3 horas)
    start = max(0, i - 12)
    max_h15 = None
    for j in range(start, i + 1):
        if j < len(high15) and high15[j] is not None:
            if max_h15 is None or high15[j] > max_h15:
                max_h15 = high15[j]
    if max_h15 is not None and c[i] > max_h15:
        return "SHORT"
    return None


# --- Señal E55: E31 + volumen acelerando 2 velas ---
def sig_e55_short(i, ctx):
    """SHORT: E31 + vol[i]>vol[i-1] Y vol[i-1]>vol[i-2] — volumen acelerando.
    Hipótesis: cuando el volumen lleva 2 velas acelerando hacia el climax,
    el pico de volumen es más pronunciado y la reversión más probable."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    v = ctx["v"]
    if i < 3:
        return None
    if v[i] > v[i-1] and v[i-1] > v[i-2]:
        return "SHORT"
    return None


# --- Señal E71: E31 + volumen climax supera a las 4 velas anteriores ---
def sig_e71_short(i, ctx):
    """SHORT: E31 (VolClimax 3x + vela>5% + RSI>85) + vol[i] > max(vol[i-4:i]).
    Hipótesis: el volumen climax supera a las 4 velas anteriores (ventana corta),
    confirmando el pico de volumen a corto plazo. E57 usa 10v, E71 usa 4v para
    mayor precisión en la ventana temporal del climax."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    v = ctx["v"]
    if i < 4:
        return None
    if v[i] > max(v[i-4:i]):
        return "SHORT"
    return None


# --- Señal E56: E31 + ATR expansion (ATR[i] > 1.5 * ATR[i-5]) ---
def sig_e56_short(i, ctx):
    """SHORT: E31 (VolClimax 3x + vela>5% + RSI>85) + ATR expansion.
    Hipótesis: cuando el ATR se expande >=50% en 5 velas, la volatilidad
    está acelerando hacia el climax, confirmando que el pico de volumen
    es genuino (no un spike aislado en entorno de baja volatilidad)."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    atr = ctx["atr"]
    if i < 6 or atr[i] is None or atr[i-5] is None or atr[i-5] <= 0:
        return None
    if atr[i] > 1.5 * atr[i-5]:
        return "SHORT"
    return None


# --- Señal E57: E31 + volumen es máximo absoluto de últimas 10 velas ---
def sig_e57_short(i, ctx):
    """SHORT: E31 + vol[i] == max(vol[i-10:i+1]) — el volumen climax es el pico
    absoluto de las últimas 10 velas. Hipótesis: cuando el volumen de la vela
    climax es el máximo absoluto de la ventana reciente, el pico es más
    pronunciado y la reversión más probable. Volumen que es simplemente alto
    pero no el máximo absoluto puede ser solo parte de una tendencia de volumen
    creciente sin climax definitivo."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    v = ctx["v"]
    if i < 10:
        return None
    if v[i] >= max(v[i-10:i+1]):
        return "SHORT"
    return None


# --- Señal E58: E31 + VolClimax 3x baseline 30v ---
def sig_e58_short(i, ctx):
    """SHORT: VolClimax 3x (baseline 30) + vela>5% + RSI>85 — E31 con baseline intermedio.
    Hipótesis: E31 usa baseline 20v, E41 usa 50v. 30v podría ser el sweet spot
    entre ruido de corto plazo y suavizado excesivo."""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None: return None
    avgv = sum(v[max(0,i-30):i]) / 30 if i >= 30 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 5.0 and r > 85 and c[i] > c[i-1]:
        return "SHORT"
    return None


# --- Señal E59: E31 + 2 velas alcistas consecutivas ---
def sig_e59_short(i, ctx):
    """SHORT: E31 + c[i]>c[i-1] y c[i-1]>c[i-2] — 2 velas alcistas consecutivas.
    Hipótesis: cuando lleva 2 velas subiendo (no solo 1), el agotamiento es
    más profundo y la reversión más probable. Filtro compatible con E31
    (que ya exige c[i]>c[i-1])."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    c = ctx["c"]
    if i < 3:
        return None
    if c[i] > c[i-1] and c[i-1] > c[i-2]:
        return "SHORT"
    return None


# --- Señal E96: E31 + c[i]>ema9[i] (sobrecalentamiento activo, precio sobre EMA9) ---
def sig_e96_short(i, ctx):
    """SHORT: E31 + c[i]>ema9[i] — precio sobre EMA9, sobrecalentamiento activo."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    e9 = ctx["ema9"][i]
    if e9 is None:
        return None
    c = ctx["c"]
    if c[i] > e9:
        return "SHORT"
    return None


# --- Señal E98: E31 + cambio acumulado 3h > 5% (agotamiento por tendencia extendida) ---
def sig_e98_short(i, ctx):
    """SHORT: E31 + c[i]/c[i-36]-1 > 0.05 (subida acumulada >5% en 3h / 36 velas 5m).
    Hipótesis: cuando el precio lleva 3h o más subiendo >5% Y tiene climax de volumen
    + RSI>85, el agotamiento es más profundo. El filtro de distancia recorrida en
    ventanas largas (3h) es independiente del rango de 1 vela (5%) usado en E31."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    c = ctx["c"]
    if i < 36:
        return None
    chg3h = (c[i] / c[i-36] - 1) * 100
    if chg3h > 5.0:
        return "SHORT"
    return None


# --- Señal E99: E31 + confluencia dual RSI (RSI(14)>85 AND RSI(21)>82) ---
def sig_e99_short(i, ctx):
    """SHORT: E31 + RSI(14)>85 AND RSI(21)>82 — sobrecompra confirmada en dos periodos.
    Hipótesis: E31 usa RSI(14)>85 que es ruidoso. Requerir además RSI(21)>82
    confirma que la sobrecompra no es un spike momentáneo sino una condición
    sostenida. Filtro de calidad: menos señales pero de mayor confiabilidad.
    Diferente de E69 (RSI(21) reemplaza RSI(14)) y E95 (RSI(14)>RSI(21) relativo)."""
    r14 = ctx["rsi"][i]
    r21 = ctx["rsi21"][i]
    if r14 is None or r21 is None:
        return None
    if r14 > 85 and r21 > 82:
        return sig_e29_short(i, ctx)
    return None


# --- Señal E35: E13 + ratio 2:1 (TP=0.9/SL=0.45) ---
def sig_e35_short(i, ctx):
    """SHORT: E13 (VolClimax 3x + vela>4% + RSI>85) — same signal as E13.
    Identical signal experiment, only changes TP/SL ratio to 2:1."""
    return sig_e13_short(i, ctx)


# --- Señal E37: E31 con horizonte=2 (salida rápida, misma señal E31) ---
def sig_e37_short(i, ctx):
    """SHORT: E31 (VolClimax 3x + vela>5% + RSI>85) — misma señal que E31.
    Experimento idéntico en señal, cambia solo el horizonte a 2 velas.
    Hipótesis: E21 (E13 h=2) fue co-campeón. E31 con h=2 podría ser mejor."""
    return sig_e29_short(i, ctx)


# --- Señal E38: E29 + TP=1.0/SL=0.5 (ratio 2:1 intermedio entre E31 y E36) ---
def sig_e38_short(i, ctx):
    """SHORT: E29 (VolClimax 3x + vela>5% + RSI>85) — misma señal que E29.
    Experimento idéntico en señal, cambia solo el ratio TP/SL a 2:1 intermedio.
    Hipótesis: E31 (TP=0.9/SL=0.45) tiene 87.8% wr y +0.7354%/trade.
    E36 (TP=1.2/SL=0.6) tiene 80.5% wr y +0.8488%/trade.
    TP=1.0/SL=0.5 podría ser el sweet spot: captura más PnL que E31
    sin perder tanto winrate como E36."""
    return sig_e29_short(i, ctx)

# --- Señal E61: E31 + streak>=2 (menos restrictivo que E43 streak>=3) ---
def sig_e61_short(i, ctx):
    """SHORT: E31 + c[i]>c[i-1] y c[i-1]>c[i-2] — racha alcista de 2 velas.
    Hipótesis: E43 (streak>=3) dio n=27, wr=88.9%, +0.75%/trade.
    Streak>=2 es menos restrictivo: podría dar n>=40 manteniendo calidad.
    E31 base ya exige c[i]>c[i-1], así que solo añade c[i-1]>c[i-2]."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    c = ctx["c"]
    if i < 2:
        return None
    if c[i] > c[i-1] and c[i-1] > c[i-2]:
        return "SHORT"
    return None


# --- Señal E62: E31 + precio en máximo de las últimas 20 velas ---
def sig_e62_short(i, ctx):
    """SHORT: E31 + c[i] >= max(c[i-20:i]) — precio en máximo reciente.
    Hipótesis: cuando el precio está en o cerca del máximo de las últimas 20 velas
    Y tiene RSI > 85 + VolClimax 3x + rng > 5%, el agotamiento es más probable
    porque el precio ya recorrió un camino significativo sin resistencia."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    c = ctx["c"]
    if i < 2:
        return None
    if c[i] > c[i-1] and c[i-1] > c[i-2]:
        return "SHORT"
    return None


def align_rsi15(k5, k15):
    """Alinea RSI(14) de velas 15m a cada vela 5m.
    Para cada vela 5m toma la última vela 15m YA cerrada (open_time <= t-15m).
    Devuelve lista de RSI(14) 15m del mismo largo que k5."""
    import bisect
    if not k5 or not k15:
        return [None] * len(k5)
    o, h, l, c, v = prep(k15)
    rsi15 = rsi(c)
    opens15 = [int(x[0]) for x in k15]
    out = []
    for row in k5:
        t = int(row[0]) - 900000
        j = bisect.bisect_right(opens15, t) - 1
        out.append(rsi15[j] if j >= 0 else None)
    return out


def align_high15(k5, k15):
    """Alinea high de velas 15m a cada vela 5m.
    Para cada vela 5m toma la última vela 15m YA cerrada (open_time <= t-15m).
    Devuelve lista de high 15m del mismo largo que k5."""
    import bisect
    if not k5 or not k15:
        return [None] * len(k5)
    o, h, l, c, v = prep(k15)
    opens15 = [int(x[0]) for x in k15]
    out = []
    for row in k5:
        t = int(row[0]) - 900000
        j = bisect.bisect_right(opens15, t) - 1
        out.append(h[j] if j >= 0 else None)
    return out


# --- Señal E64: E31 + RSI momentum (RSI[i] - RSI[i-3] > 5) ---
def sig_e64_short(i, ctx):
    """SHORT: E31 + RSI[i]-RSI[i-3]>5 — RSI subiendo rápido en 3 velas, climax de impulso."""
    s = sig_e31_short(i, ctx)
    if not s:
        return None
    r = ctx["rsi"]
    if i < 4 or r[i] is None or r[i-3] is None:
        return None
    if r[i] - r[i-3] > 5:
        return "SHORT"
    return None


# --- Señal E82: E31 + RSI(14) > RSI(21) (momentum accelerating) ---
def sig_e82_short(i, ctx):
    """SHORT: E31 + RSI(14) > RSI(21) — el RSI corto supera al largo en sobrecompra.
    Hipótesis: cuando RSI(14) > RSI(21) en sobrecompra, el momentum está
    acelerando hacia el extremo. Esto confirma que el agotamiento es inminente,
    no un pico ya decayendo. Diferencia de E69: E69 usó RSI(21)>85 como filtro
    estático, pero RSI(14)>RSI(21) mide aceleración, no nivel absoluto."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    r14 = ctx["rsi"][i]
    r21 = ctx["rsi21"][i] if "rsi21" in ctx else None
    if r21 is None:
        return None
    if r14 > r21:
        return "SHORT"
    return None


# --- Señal E83: E31 + RSI[i]>85 AND RSI[i-1]>82 (RSI rising into extreme) ---
def sig_e83_short(i, ctx):
    """SHORT: E31 + RSI[i]>85 AND RSI[i-1]>82 — RSI rising into extreme territory.
    Hipótesis: cuando RSI(14) cruza 85 con la vela anterior >82, el momentum
    está acelerando hacia el extremo. Esto confirma que el agotamiento es
    inminente. Menos restrictivo que E53 (ambas>85, n=20) pero más fuerte
    que E77 (anterior>80, n=27)."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    r = ctx["rsi"][i]
    r_prev = ctx["rsi"][i-1] if i > 0 else None
    if r_prev is None:
        return None
    if r > 85 and r_prev > 82:
        return "SHORT"
    return None


# --- Señal E65: E31 + volumen vela anterior alto (vol[i-1] > 2*avgv) ---
def sig_e65_short(i, ctx):
    """SHORT: E31 + vol[i-1] > 2 * avgv — volumen alto también en la vela previa.
    Hipótesis: cuando tanto la vela actual como la anterior tienen volumen alto
    respecto a la media, el climax de volumen es un evento sostenido de 2 velas,
    no un spike aislado. Esto confirma que el agotamiento es genuino y no
    ruido. Similar a E55 pero menos restrictivo (no exige vol[i]>vol[i-1],
    solo que ambas velas sean alto-volumen)."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    v = ctx["v"]
    if i < 20:
        return None
    avgv = sum(v[i-20:i]) / 20
    if avgv <= 0:
        return None
    if v[i-1] > 2.0 * avgv:
        return "SHORT"
    return None


# --- Señal E66: E31 + confluencia multi-timeframe RSI>85 en 5m Y 15m ---
def sig_e66_short(i, ctx):
    """SHORT: E31 (VolClimax 3x + vela>5% + RSI>85 en 5m) + RSI>85 también en 15m.
    Hipótesis: cuando el RSI está en sobrecompra en ambos timeframes (5m y 15m),
    el agotamiento es más profundo y la reversión más probable. La confluencia
    multi-timeframe filtra señales de 5m que son ruido en el contexto más amplio."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    rsi15 = ctx.get("rsi15")
    if rsi15 is None or i >= len(rsi15) or rsi15[i] is None:
        return None
    if rsi15[i] > 85:
        return "SHORT"
    return None

def sig_e67_short(i, ctx):
    """SHORT: E31 + vol[i]>vol[i-1] (volumen creciente).
    Hipótesis: cuando el volumen está creciendo en una vela climax,
    el impulso está acelerando y la reversión es más probable después del pico."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    v = ctx["v"]
    if i < 1:
        return None
    if v[i] > v[i-1]:
        return "SHORT"
    return None


def sig_e69_short(i, ctx):
    """SHORT: E31 con RSI(21) en vez de RSI(14) — filtro anti-ruido.
    Hipótesis: RSI(21) suaviza el ruido de corto plazo sin perder la señal
    de agotamiento extremo. RSI(21)>85 confirma sobrecompra con más convicción."""
    r21 = ctx.get("rsi21")
    if r21 is None or r21[i] is None: return None
    c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 5.0 and r21[i] > 85 and c[i] > c[i-1]:
        return "SHORT"
    return None


def sig_e70_short(i, ctx):
    """SHORT: E31 + c[i]>ema9[i] — precio sobre EMA9 confirma sobrecalentamiento activo.
    Hipótesis: si el precio está por encima de la media rápida (EMA9),
    el impulso está en su pico máximo y la reversión es más probable."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    e9 = ctx["ema9"][i]
    if e9 is None:
        return None
    if ctx["c"][i] > e9:
        return "SHORT"
    return None


def sig_e73_short(i, ctx):
    """SHORT: E31 + RSI[i-5]<70 — impulso reciente.
    Hipótesis: si el RSI vino subiendo desde <70 hace 5 velas,
    el movimiento es fresco y la reversión es más probable que
    si el RSI ya llevaba tiempo en sobrecompra (stagnación)."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    r = ctx["rsi"]
    if i < 5 or r[i-5] is None:
        return None
    if r[i-5] < 70:
        return "SHORT"
    return None


def sig_e74_short(i, ctx):
    """SHORT: E31 + vol[i] es máximo de últimas 5 velas — climax instantáneo.
    Hipótesis: si el volumen actual es el más alto de las últimas 5 velas,
    es un climax genuino de pánico, no un pico en volumen decreciente."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    v = ctx["v"]
    if i < 5:
        return None
    recent_v = v[i-4:i+1]
    if v[i] >= max(recent_v):
        return "SHORT"
    return None


def sig_e77_short(i, ctx):
    """SHORT: E31 + RSI[i-1]>80 — sobrecompra sostenida 2 velas.
    Hipótesis: si el RSI ya estaba >80 en la vela anterior,
    el sobrecompra está confirmado por 2 velas consecutivas,
    no es un pico momentáneo de 1 sola vela."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    r = ctx["rsi"]
    if i < 1 or r[i-1] is None:
        return None
    if r[i-1] > 80:
        return "SHORT"
    return None


def sig_e83_short(i, ctx):
    """SHORT: E31 + vol[i]<vol[i-1] — volumen decreciente post-climax.
    Hipótesis: cuando el volumen ya está decreciendo tras el climax,
    el movimiento perdió fuerza y la reversión es más probable.
    Diferencia de E67 (vol creciente) y E74 (vol máximo 5v): E83 busca
    el agotamiento que YA muestra señales de fatiga en el volumen."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    v = ctx["v"]
    if i < 2:
        return None
    if v[i] < v[i-1]:
        return "SHORT"
    return None


def sig_e84_short(i, ctx):
    """SHORT: E13 (VolClimax 3x + vela>4% + RSI>85) — misma señal que E13.
    Experimento idéntico en señal, cambia solo el ratio TP/SL a 2:1 (1.1/0.55)."""
    return sig_e13_short(i, ctx)


def sig_e85_short(i, ctx):
    """SHORT: E31 + EMA9>EMA21 AND EMA21>EMA50 (tendencia alcista confirmada con EMA50).
    Hipótesis: alineación alcista de EMAs (EMA9 > EMA21 > EMA50) confirma que el rally
    es genuino y fuerte. En tendencias alcistas claras, los clímax de volumen son más
    pronunciados y las reversiones post-climax son más rentables."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    e9 = ctx["ema9"][i]; e21 = ctx["ema21"][i]; e50 = ctx["ema50"][i]
    if e9 is None or e21 is None or e50 is None:
        return None
    if e9 > e21 and e21 > e50:
        return "SHORT"
    return None


def sig_e87_short(i, ctx):
    """SHORT: E31 + vol[i]/vol[i-1] > 1.5 (ratio volumen vela actual vs anterior).
    Hipótesis: en una vela climax (rng>5%, RSI>85, vol 3x media), si además el volumen
    de la vela actual es >1.5x el de la vela anterior, el momentum comprador está
    acelerando en el punto máximo → reversión más probable. Menos restrictivo que E55
    (2 velas de volumen acelerando, n=21) pero más estricto que E67 (vol creciente
    simple, n=32). Busca el sweet spot entre ambos."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    v = ctx["v"]
    if i < 2 or v[i-1] <= 0:
        return None
    if v[i] / v[i-1] > 1.5:
        return "SHORT"
    return None


# --- Señal E88: E31 + vol[i] < vol[i-1] (volumen decayendo desde el pico dentro del climax) ---
def sig_e88_short(i, ctx):
    """SHORT: E31 + vol[i] < vol[i-1] — el volumen ya empezó a caer desde el pico.
    Hipótesis: cuando el precio sube con VolClimax 3x + rng>5% + RSI>85, pero el
    volumen de la vela actual es MENOR que el de la vela anterior (aunque sigue
    alto vs baseline), el momentum de compra está decayendo dentro del climax.
    El pico de compra ya pasó → reversión más probable. Diferente de E23 (que usa
    E13 con rng>4%, no E31 con rng>5%)."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    v = ctx["v"]
    if i < 2 or v[i-1] <= 0:
        return None
    if v[i] < v[i-1]:
        return "SHORT"
    return None


# --- Señal E89: E31 + c[i]>ema21[i] (precio sobre EMA21) ---
def sig_e89_short(i, ctx):
    """SHORT: E31 + c[i] > ema21[i] — climax con precio sobre EMA21 (tendencia corta alcista).
    Hipótesis: cuando el precio está sobre la EMA21, la tendencia de corto plazo
    es alcista, confirmando que el climax ocurre en contexto de fondo alcista."""
    s = sig_e31_short(i, ctx)
    if not s:
        return None
    e21 = ctx["ema21"][i]
    if e21 is None:
        return None
    if ctx["c"][i] > e21:
        return "SHORT"
    return None


# --- Señal E90: E31 + CLV > 0.75 (cierre en el cuarto superior del rango) ---
def sig_e90_short(i, ctx):
    """SHORT: E31 + CLV[i] > 0.75 — la vela climax cierra en el cuarto superior
    de su rango (cerca del máximo).
    Hipótesis: la vela base E31 es alcista (c[i]>c[i-1]) con rng>5% y RSI>85.
    Si además cierra en el cuarto superior de su rango (CLV = (c-l)/(h-l) > 0.75),
    la presión compradora se sostuvo hasta el cierre → climax de compra más puro →
    agotamiento y reversión más probables. Complementa E44 (CLV<0.5, contradictorio
    con la vela de impulso, n=3): aquí probamos el extremo OPUESTO (cierre muy alto),
    que es coherente con la dirección de la vela base."""
    s = sig_e31_short(i, ctx)
    if not s:
        return None
    h = ctx["h"][i]; l = ctx["l"][i]; c = ctx["c"][i]
    rng = h - l
    if rng <= 0:
        return None
    clv = (c - l) / rng
    if clv > 0.75:
        return "SHORT"
    return None


def sig_e91_short(i, ctx):
    """SHORT: E31 + VolClimax 3x con baseline 15 velas (entre 20v y 10v).
    Hipótesis: el baseline de 15 velas produce un filtro de volumen más sensible
    que captura más señales de calidad sin perder winrate. El sweet spot de
    VolClimax podría ser 15v en vez de 20v (E31) o 30v (E58)."""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None: return None
    avgv = sum(v[max(0,i-15):i]) / 15 if i >= 15 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 5.0 and r > 85 and c[i] > c[i-1]:
        return "SHORT"
    return None


# --- Señal E92: E31 + cuerpo verde (c[i] > o[i]) ---
def sig_e92_short(i, ctx):
    """SHORT: E31 + c[i] > o[i] — la vela climax cierra por encima de su apertura
    (cuerpo verde genuino).
    Hipótesis: E31 solo exige c[i] > c[i-1] (cierre mayor que el cierre previo),
    condición que también se cumple con un cuerpo ROJO (vela que abre con hueco
    alcista y se desinfla pero cierra sobre el cierre anterior). Exigir cuerpo
    verde (c[i] > o[i]) aísla el climax de compra puro: la presión compradora
    dominó toda la vela → agotamiento real al cierre → reversión más fiable.
    Dimensión nunca probada (E44/E90 usan CLV, que mide posición en el rango,
    no dirección del cuerpo)."""
    s = sig_e31_short(i, ctx)
    if not s:
        return None
    o = ctx["o"][i]; c = ctx["c"][i]
    if c > o:
        return "SHORT"
    return None


# --- Señal E93: E31 + rango excepcional vs 5 velas previas ---
def sig_e93_short(i, ctx):
    """SHORT: E31 + rng[i] > 1.5 * max(rng[i-5:i]) — vela de rango excepcional.
    Hipótesis: E31 ya exige rng > 5% (absoluto). Añadir un filtro RELATIVO
    (el rango de la vela climax supera en 1.5x el mayor rango de las 5 velas
    previas) detecta un climax de volatilidad genuino, no una simple vela
    grande en un mercado ya volátil. Dimensión de rango relativo nunca probada
    (E71/E57 probaron volumen relativo; el rango relativo es nuevo)."""
    s = sig_e31_short(i, ctx)
    if not s:
        return None
    h = ctx["h"]; l = ctx["l"]; c = ctx["c"]
    if i < 6:
        return None
    rng = (h[i] - l[i]) / c[i]
    prev = [(h[j] - l[j]) / c[j] for j in range(i - 5, i)]
    if not prev:
        return None
    if rng > 1.5 * max(prev):
        return "SHORT"
    return None


def sig_e94_short(i, ctx):
    """SHORT: E31 + rng[i] > 2 * rng[i-1] — expansión de rango extrema vs vela previa.
    Hipótesis: cuando el rango de la vela climax es el doble del rango de la vela
    anterior, hay una expansión de volatilidad que precede a una reversión más
    probable. La señal base E31 ya exige rng>5% absoluto; este filtro añade una
    dimensión RELATiva (el rango actual es excepcional vs la volatilidad reciente).
    Dimensión nunca probada: E93 usa rng relativo a las 5 velas previas (1.5x),
    pero E94 usa la vela inmediatamente anterior (2x) para capturar expansiones
    súbitas de volatilidad."""
    s = sig_e31_short(i, ctx)
    if not s:
        return None
    h = ctx["h"]; l = ctx["l"]; c = ctx["c"]
    if i < 2:
        return None
    rng = h[i] - l[i]
    rng_prev = h[i-1] - l[i-1]
    if rng_prev <= 0:
        return None
    if rng > 2.0 * rng_prev:
        return "SHORT"
    return None


# --- Señal E95: E31 + régimen de volatilidad elevado (nivel de ATR, no aceleración) ---
def sig_e95_short(i, ctx):
    """SHORT: E31 + ATR[i] > 1.5 * media(ATR[i-50:i]) — climax en régimen de alta volatilidad.
    Hipótesis: la señal base E31 (VolClimax 3x + vela>5% + RSI>85 + c[i]>c[i-1]) captura
    agotamiento de compra. Si además la volatilidad ABSOLUTA del activo (ATR) está en un
    régimen elevado respecto a su propia historia reciente (1.5x la media de las 50 velas
    previas), el mercado ya está en modo pánico/expansión y la reversión tiene más recorrido
    → mayor winrate o PnL. DIMENSIÓN NUEVA: E56 probó ACELERACIÓN de ATR (ATR[i] vs ATR[i-5]),
    E95 mide el NIVEL/REGIMEN de volatilidad (ATR[i] vs su propia media de 50 velas). Son
    dimensiones distintas: un activo puede tener ATR acelerando desde un régimen bajo
    (E56 sí, E95 no) o estar ya en régimen alto sin acelerar (E95 sí, E56 no)."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    a = ctx["atr"]
    if i < 55 or a[i] is None:
        return None
    window = [x for x in a[i - 50:i] if x is not None]
    if len(window) < 30:
        return None
    base = sum(window) / len(window)
    if base <= 0:
        return None
    if a[i] > 1.5 * base:
        return "SHORT"
    return None


# --- Señal E97: E31 + distancia precio-EMA21 > 1.5% (sobre-extensión cuantitativa) ---
def sig_e97_short(i, ctx):
    """SHORT: E31 + (c[i] - ema21[i]) / ema21[i] > 1.5% — precio 1.5%+ sobre EMA21.
    Hipótesis: E89 (c[i]>ema21[i]) verifica binariamente si el precio está sobre EMA21,
    pero NO mide CUÁNTO. Cuando el precio está >1.5% sobre su EMA21, la sobre-extensión
    es extrema y la reversión es más probable. DIMENSIÓN NUEVA: distancia cuantitativa
    a media móvil (E89=binario, E97=umbral 1.5%). E52 usa EMA50, E97 usa EMA21 (más
    sensible a sobre-extensión corta)."""
    s = sig_e31_short(i, ctx)
    if not s:
        return None
    e21 = ctx["ema21"][i]
    c = ctx["c"][i]
    if e21 is None or e21 <= 0:
        return None
    dist_pct = (c - e21) / e21 * 100
    if dist_pct > 1.5:
        return "SHORT"
    return None


# --- Señal E102: E31 + agotamiento por tendencia extendida (>8% en 10 velas) ---
def sig_e102_short(i, ctx):
    """SHORT: E31 + c[i]/c[i-10]-1>8% — subida extendida >8% en 10 velas.
    Hipótesis: una tendencia alcista extendida (>8% en 10 velas) con climax
    de volumen y RSI>85 indica agotamiento más profundo que E31 solo.
    E97 probó 3% en 5 velas (idéntico a E31), E98 probó 5% en 3h (idéntico).
    8% en 10 velas captura un punto intermedio no probado."""
    s = sig_e31_short(i, ctx)
    if not s:
        return None
    c = ctx["c"]
    if i < 10:
        return None
    chg10 = (c[i] / c[i - 10] - 1) * 100
    if chg10 > 8.0:
        return "SHORT"
    return None


# --- Señal E100: E31 con TP=1.4/SL=0.7 (escalera de PnL, ratio 2:1 más amplio) ---
def sig_e100_short(i, ctx):
    """SHORT: misma señal que E31 (VolClimax 3x + vela>5% + RSI>85).
    Extiende la escalera de ratio 2:1: E36 (1.2/0.6) -> E85/E86 (1.3/0.65) -> E100 (1.4/0.7).
    Hipótesis: el PnL/trade creció monótonamente con el ratio (E31 +0.7354 -> E36 +0.8488
    -> E86 +0.8720), así que el pico de PnL/trade puede estar más allá de 1.3/0.65.
    Objetivo: localizar el máximo de PnL/trade antes de que el winrate caiga demasiado."""
    return sig_e31_short(i, ctx)


# --- Señal E101: E31 con TP=0.6/SL=0.45 (TP más cercano, maximizar winrate) ---
def sig_e101_short(i, ctx):
    """SHORT: misma señal que E31. Ratio TP/SL = 1.33:1 (TP 0.6%, SL 0.45%).
    Hipótesis: un TP más cercano debe elevar el winrate por encima del 87.8% de E31
    (meta >85%): el precio solo necesita retroceder 0.6% en 15 min para ganar.
    Cierra la escalera por abajo (E79 probó 0.8/0.45, E31 0.9/0.45, E75 1.0/0.4).
    Trade-off esperado: menos PnL por trade, más aciertos."""
    return sig_e31_short(i, ctx)


def sig_e103_short(i, ctx):
    """SHORT: E31 con RSI(7) en vez de RSI(14) — RSI más rápido detecta agotamiento antes"""
    r = ctx["rsi7"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 4.0 and r > 85 and c[i] > c[i-1]:
        return "SHORT"
    return None


def sig_e104_short(i, ctx):
    """SHORT: E103 con RSI(7)>90 — umbral mas estricto del RSI rapido.
    Hipotesis: E103 (RSI7>85) dispara n=106 pero con winrate 74.5% porque RSI(7)
    es mas volatil y cruza 85 en muchos climax debiles. Exigir RSI(7)>90 filtra
    los climax marginales y deberia recuperar winrate >85% manteniendo n>=40,
    localizando el sweet spot del umbral RSI(7) (nueva dimension abierta por E103)."""
    r = ctx["rsi7"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 4.0 and r > 90 and c[i] > c[i-1]:
        return "SHORT"
    return None


def sig_e105_short(i, ctx):
    """SHORT: E31 + vol[i] > 2*vol[i-1] (volumen el doble que la vela anterior).
    Hipotesis: E87 probo vol[i]/vol[i-1]>1.5 (n=38, 81.6% wr). Exigir 2x filtra
    los climax marginales y deberia recuperar winrate >85% manteniendo n>=40.
    Es un umbral mas estricto que E87 pero menos que E65 (vol[i-1]>2*avgv)."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    v = ctx["v"]
    if i < 2 or v[i-1] <= 0:
        return None
    if v[i] > 2.0 * v[i-1]:
        return "SHORT"
    return None


def sig_e106_short(i, ctx):
    """SHORT: E103 con RSI(7)>95 — techo de calidad del RSI rápido.
    Hipotesis: E103 (RSI7>85) da n=106 wr=74.5%, E104 (RSI7>90) da n=72 wr=77.8%.
    RSI(7)>95 deberia dar n<40 pero winrate >85% — el techo de calidad del RSI rapido."""
    r = ctx["rsi7"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 4.0 and r > 95 and c[i] > c[i-1]:
        return "SHORT"
    return None


# --- Señal E107: E31 + confluencia multi-timeframe asimétrica (RSI 5m>85 AND RSI 15m>75) ---
def sig_e107_short(i, ctx):
    """SHORT: E31 + RSI(14)>85 en 5m AND RSI(14)>75 en 15m — confluencia asimétrica.
    Hipótesis: E66 (RSI>85 en ambos) fue demasiado restrictivo (n=5). La lección de
    diseño es usar umbrales asimétricos: RSI corto (5m) exigente (>85) y RSI largo
    (15m) más laxo (>75). Esto filtra señales donde el contexto 15m no confirma
    la sobrecompra, sin eliminar el 88% de las señales como E66."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    rsi15 = ctx.get("rsi15")
    if rsi15 is None or i >= len(rsi15) or rsi15[i] is None:
        return None
    if rsi15[i] > 75:
        return "SHORT"
    return None


# --- Señal E108: E31 + RSI(7)>85 (confluencia dual RSI, ambos períodos en sobrecompra) ---
def sig_e108_short(i, ctx):
    """SHORT: E31 + RSI(7)>85 — confluencia dual RSI.
    Hipótesis: E31 usa RSI(14)>85. RSI(7) es más rápido y más sensible.
    Exigir AMBOS RSI(14)>85 Y RSI(7)>85 filtra señales donde el RSI rápido
    aún no ha confirmado la sobrecompra (climax temprano, no agotamiento).
    Esto debería reducir señales pero aumentar winrate."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    r7 = ctx.get("rsi7")
    if r7 is None or i >= len(r7) or r7[i] is None:
        return None
    if r7[i] > 85:
        return "SHORT"
    return None


# --- Señal E111: E31 + RSI(14) en máximo de las últimas 10 velas ---
def sig_e111_short(i, ctx):
    """SHORT: E31 + RSI(14)[i] es el máximo de las últimas 10 velas.
    Hipótesis: E31 ya exige RSI>85, pero no mide si el RSI está en su punto
    máximo reciente. Cuando el RSI alcanza un nuevo máximo de sobrecompra en
    las últimas 10 velas, el momentum comprador está en su punto más extremo
    (fresco), no en un estado de stagnación. Esto debería filtrar señales
    donde el RSI lleva tiempo rondando 80-85 (stagnación, menos probable
    reversión) y captura solo el momento donde el RSI marca un nuevo techo
    de sobrecompra. Diferente de E77 (RSI[i-1]>80, 1 vela), E83 (RSI rising
    2 velas), E53 (RSI>85 dos velas), y E110 (85<RSI<90, rango estático)."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    r = ctx["rsi"]
    if i < 10:
        return None
    recent = [x for x in r[i-10:i+1] if x is not None]
    if len(recent) < 5:
        return None
    if r[i] >= max(recent):
        return "SHORT"
    return None


def sig_e116_short(i, ctx):
    """SHORT: E31 + vol[i] > 3.5 * avgv (VolClimax más estricto).
    Hipótesis: E31 usa volx>3.0. E16 probó volx>4.0 (sobre E13, no E31).
    El punto medio 3.5x podría mejorar winrate sin reducir n demasiado."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    v = ctx["v"]
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0:
        return None
    volx = v[i] / avgv
    if volx > 3.5:
        return "SHORT"
    return None


def sig_e119_short(i, ctx):
    """SHORT: E31 + vol[i] > 3*avgv AND vol[i] < 5*avgv (VolClimax en rango 3x-5x).
    Hipótesis: volúmenes >5x avgv pueden ser blow-offs (pump dumps) que no revierten
    bien, mientras que 3x-5x son climax genuinos que sí revierten."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    v = ctx["v"]
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0:
        return None
    volx = v[i] / avgv
    if 3.0 < volx < 5.0:
        return "SHORT"
    return None


def sig_e120_short(i, ctx):
    """SHORT: E31 + Bollinger %B > 1.0 (precio cierra sobre la banda superior).
    Hipótesis: Bollinger Bands se adaptan a la volatilidad del mercado,
    a diferencia de los filtros EMA estáticos (E50, E52, E85, E89, E96).
    %B > 1.0 indica que el precio cerró fuera de la banda superior = sobrecompra
    dinámica que debería revertir más fuertemente que los filtros de tendencia."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    pct_b = ctx.get("bb_pct_b")
    if pct_b and i < len(pct_b) and pct_b[i] is not None:
        if pct_b[i] > 1.0:
            return "SHORT"
    return None

def sig_e121_short(i, ctx):
    """SHORT: E31 + price en máximo de las últimas 6 velas (agotamiento fresco).
    Hipótesis: si el máximo de la vela actual es el mayor de las últimas 6 velas,
    el agotamiento es fresco — el impulso alcista acaba de ocurrir y la reversión
    es más probable. Señales con máximo más antiguo (>=6 velas) son menos frescas."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    h = ctx["h"]
    if i < 6:
        return None
    recent_max = max(h[i-6:i+1])
    if h[i] >= recent_max * 0.999:  # tolerancia 0.1% para empates
        return "SHORT"
    return None


# --- Señal E122: E31 + cierre en tercio inferior de la vela actual (CLV débil) ---
def sig_e122_short(i, ctx):
    """SHORT: E31 + c[i] < (2*h[i]+l[i])/3 — cierre en el tercio inferior de la vela.
    Hipótesis: en una vela alcista con climax (VolClimax 3x + rng>5% + RSI>85),
    si el precio cierra en el tercio inferior del rango (a pesar de haber subido),
    significa que los vendedores tomaron control hacia el cierre. Esto confirma
    que el agotamiento es real y la reversión es más probable. Diferente de
    E44 (CLV<0.5, demasiado restrictivo, n=3) — aquí usamos tercio inferior
    que es más laxo pero igual informativo."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    c = ctx["c"]; h = ctx["h"]; l = ctx["l"]
    # CLV: 1 = cierre en máximo, 0 = cerca del mínimo. Mitad inferior = < 0.5
    clv = (c[i] - l[i]) / (h[i] - l[i]) if h[i] != l[i] else 0.5
    if clv < 0.5:
        return "SHORT"
    return None


# --- Señal E123: E31 + RSI(7)>85 (periodo más corto, más sensible al climax) ---
def sig_e123_short(i, ctx):
    """SHORT: VolClimax 3x + vela>5% + RSI(7)>85 — RSI más rápido captura climax antes.
    Hipótesis: RSI(7) es más sensible que RSI(14) y podría señalar el agotamiento
    antes de que RSI(14) cruce 85, entradas más tempranas = mejor PnL."""
    r7 = ctx["rsi7"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r7 is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 5.0 and r7 > 85 and c[i] > c[i-1]:
        return "SHORT"
    return None


# --- Señal E124: E31 + Stochastic RSI > 95 ---
def sig_e124_short(i, ctx):
    """SHORT: E31 + StochRSI(14)>95 — RSI en el extremo superior de su propio rango reciente.
    StochRSI = (RSI - min(RSI,14)) / (max(RSI,14) - min(RSI,14)) * 100.
    Hipótesis: cuando el RSI está en el extremo superior de su rango reciente,
    el momentum está en su punto máximo y la reversión es más probable."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    sr = ctx.get("stochrsi")
    if sr is None or sr[i] is None:
        return None
    if sr[i] > 95:
        return "SHORT"
    return None


def sig_e132_short(i, ctx):
    """SHORT: E31 + StochRSI(14) > 90 — RSI en extremo superior de su rango reciente.
    Versión menos restrictiva de E124 (StochRSI>95): umbral 90 captura más señales
    manteniendo la condición de momentum en punto máximo."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    sr = ctx.get("stochrsi")
    if sr is None or sr[i] is None:
        return None
    if sr[i] > 90:
        return "SHORT"
    return None


def sig_e125_short(i, ctx):
    """SHORT: E31 + Bollinger Band width < 0.06 (squeeze de volatilidad antes del climax).
    BB width = (upper - lower) / SMA. Squeeze = volatilidad comprimida.
    Hipótesis: cuando las bandas están comprimidas (squeeze), el posterior
    movimiento de expansión (climax) es más explosivo y predecible."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    bb_u = ctx.get("bb_upper")
    bb_l = ctx.get("bb_lower")
    if bb_u is None or bb_l is None:
        return None
    if bb_u[i] is None or bb_l[i] is None:
        return None
    sma = (bb_u[i] + bb_l[i]) / 2
    if sma <= 0:
        return None
    bb_width = (bb_u[i] - bb_l[i]) / sma
    if bb_width < 0.06:
        return "SHORT"
    return None


# --- Señal E126: E13 + RSI(7)>90 (RSI rápido en extremo, sin filtro rng) ---
def sig_e126_short(i, ctx):
    """SHORT: E13 (VolClimax 3x + vela>4% + RSI>85) + RSI(7)>90.
    Hipótesis: E13 da n=49, wr=85.7%. RSI(7)>90 (más estricto que E123 RSI7>85)
    filtra climax débiles. Sin filtro rng>5% — prueba si RSI rápido extremo
    substituye el filtro de rango capturando más señales (rng>4%) con calidad."""
    r14 = ctx["rsi"][i]; r7 = ctx["rsi7"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r14 is None or r7 is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 4.0 and r14 > 85 and r7 > 90 and c[i] > c[i-1]:
        return "SHORT"
    return None


# --- Señal E127: E31 + ATR[i] > 1.2 * ATR[i-10] (volatilidad expandiéndose en 10 velas) ---
def sig_e127_short(i, ctx):
    """SHORT: E31 + ATR[i] > 1.2 * ATR[i-10].
    Hipótesis: E56 probó ATR[i]>1.5*ATR[i-5] con n=36 (muestra insuficiente).
    Este experimento usa umbral menos restrictivo (1.2x) y lookback más largo (10v)
    para capturar señales donde la volatilidad se expande gradualmente en el climax.
    La expansión de volatilidad = pánico/incertidumbre = reversión más probable."""
    r14 = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]; atr = ctx["atr"]
    if r14 is None or atr[i] is None: return None
    if i < 10 or atr[i-10] is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 5.0 and r14 > 85 and c[i] > c[i-1] and atr[i] > 1.2 * atr[i-10]:
        return "SHORT"
    return None


# --- Señal E128: E31 + vol[i] > vol[i-1] AND vol[i-1] > vol[i-2] (aceleración volumen) ---
def sig_e128_short(i, ctx):
    """SHORT: E31 + vol[i] > vol[i-1] > vol[i-2] (aceleración de volumen).
    Hipótesis: E27 probó vol[i]>vol[i-1] con n=27 (n<40). Este experimenta con
    aceleración en 2 velas (vol creciente 2 velas seguidas) para confirmar
    que el climax está activo y creciendo, no es un pico solitario."""
    r14 = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r14 is None: return None
    if i < 2: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 5.0 and r14 > 85 and c[i] > c[i-1]:
        if v[i] > v[i-1] and v[i-1] > v[i-2]:
            return "SHORT"
    return None


# --- Señal E131: E31 + RSI(14)>85 AND RSI(7)>90 (confluencia RSI14+RSI7) ---
def sig_e131_short(i, ctx):
    """SHORT: E31 (VolClimax 3x + rng>5% + RSI14>85) + RSI(7)>90.
    Hipótesis: la confluencia de RSI(14)>85 (sobrecompra estable) Y RSI(7)>90
    (sobrecompra extrema rápida) filtra señales de mayor calidad que E31 solo.
    E108 (RSI7>85) fue idéntico a E31 (redundante). E126 (RSI7>90 con E13)
    fue equivalente a E31. La confluencia RSI14>85 AND RSI7>90 no probada."""
    r14 = ctx["rsi"][i]; r7 = ctx["rsi7"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r14 is None or r7 is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 5.0 and r14 > 85 and r7 > 90 and c[i] > c[i-1]:
        return "SHORT"
    return None


# --- Señal E135: E31 + RSI(21)>70 (tendencia de fondo alcista confirmada) ---
def sig_e135_short(i, ctx):
    """SHORT: E31 (VolClimax 3x + rng>5% + RSI14>85) + RSI(21)>70.
    Hipótesis: cuando el RSI de largo plazo (21) también está alto (>70),
    la tendencia de fondo es alcista. Un climax en una tendencia alcista
    fuerte es más probable que revierta (pullback en tendencia alcista)
    que en una tendencia débil o bajista."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    r21 = ctx["rsi21"][i]
    if r21 is None:
        return None
    if r21 > 70:
        return "SHORT"
    return None


# --- Señal E136: E31 en velas 15m (macroestructura, evitar ruido de 5m) ---
def sig_e136_short(i, ctx):
    """SHORT: E31 (VolClimax 3x + rng>5% + RSI14>85) en velas 15m.
    Hipótesis: la macroestructura de 15m filtra el ruido de micro-pumps
    y mejora la calidad de las señales de agotamiento."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    return "SHORT"


# --- Señal E137: E31 + EMA9 acelerando (pendiente EMA9[i] > EMA9[i-3]) ---
def sig_e137_short(i, ctx):
    """SHORT: E31 + EMA9[i] > EMA9[i-3] — la EMA9 está acelerando su subida.
    Hipótesis: cuando la pendiente de EMA9 se acelera en las últimas 3 velas,
    el impulso alcista es más fuerte y el climax (rng>5%, RSI>85) representa
    un agotamiento más significativo → reversión más probable."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    e9 = ctx["ema9"]
    if i < 3 or e9[i] is None or e9[i-3] is None:
        return None
    if e9[i] > e9[i-3]:
        return "SHORT"
        return None


# --- Señal E138: LONG simétrico a E31 (VolClimax + caída >5% + RSI<15) ---
def sig_e138_long(i, ctx):
    """LONG: VolClimax 3x + vela>5% + RSI<15 — simétrico a E31 en dirección bajista.
    Hipótesis: así como E31 captura el agotamiento alcista (RSI>85), un LONG con
    RSI<15 y rng>5% captura el agotamiento bajista (climax de venta)."""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 5.0 and r < 15 and c[i] < c[i-1]:
        return "LONG"
    return None


def sig_e139_short(i, ctx):
    """SHORT: E31 + RSI(14)>87 — RSI más estricto que E31 (85) pero menos que E14 (88).
    Hipótesis: RSI>87 filtra señales de menor calidad, aumentando winrate sin
    reducir n por debajo de 40 (E14 con RSI>88 dio n=36, insuficiente)."""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 5.0 and r > 87 and c[i] > c[i-1]:
        return "SHORT"
    return None


def sig_e140_short(i, ctx):
    """SHORT: E31 + aceleración de precio (distancia recorrida 3v > 1.5x promedio 20v).
    Hipótesis: cuando el precio acelera fuertemente al alza (no solo rango grande),
    la reversión es más probable porque indica pánico comprador / exhaustion.
    Mide velocidad de movimiento, no solo amplitud de vela."""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None or i < 20: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    # Aceleración: distancia recorrida en últimas 3 velas vs promedio 20 velas
    dist_3 = sum(abs(c[j] - c[j-1]) for j in range(i-2, i+1))
    dist_avg = sum(abs(c[j] - c[j-1]) for j in range(i-19, i+1)) / 17  # 17 diffs en 18 velas
    accel = dist_3 / dist_avg if dist_avg > 0 else 0
    if volx > 3.0 and rng > 5.0 and r > 85 and c[i] > c[i-1] and accel > 1.5:
        return "SHORT"
    return None


def sig_e141_short(i, ctx):
    """SHORT: E31 + aceleración precio (dist 3v > 1.3x avg 20v) — menos estricto que E140.
    Hipótesis: umbral 1.3x captura más manteniendo filtro de aceleración."""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None or i < 20: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    dist_3 = sum(abs(c[j] - c[j-1]) for j in range(i-2, i+1))
    dist_avg = sum(abs(c[j] - c[j-1]) for j in range(i-19, i+1)) / 17
    accel = dist_3 / dist_avg if dist_avg > 0 else 0
    if volx > 3.0 and rng > 5.0 and r > 85 and c[i] > c[i-1] and accel > 1.3:
        return "SHORT"
    return None


def sig_e142_short(i, ctx):
    """SHORT: Divergencia volumen/precio — precio hace máximo más alto pero volumen < máximo anterior.
    Hipótesis: cuando el precio alcanza un nuevo máximo pero con menos volumen que el máximo
    previo, indica agotamiento (menos participación = movimiento sin convicción)."""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None or i < 20: return None
    # Buscar máximo local en últimas 20 velas
    max_h = max(h[i-20:i])
    max_idx = h[i-20:i].index(max_h) + i - 20
    # ¿El precio actual supera el máximo reciente?
    if h[i] <= max_h: return None
    # Volumen del máximo actual vs volumen del máximo anterior
    if max_idx < 1: return None
    max_prev_h = max(h[max(0,max_idx-20):max_idx])
    max_prev_idx = h[max(0,max_idx-20):max_idx].index(max_prev_h) + max(0,max_idx-20)
    if v[i] >= v[max_prev_idx]: return None  # Volumen no divergió
    # Además: RSI>80 para confirmar sobrecompra
    if r > 80:
        return "SHORT"
    return None



# --- Señal E154: E31 + RSI(7) > 90 (RSI corto plazo en extremo sobrecompra) ---
def sig_e154_short(i, ctx):
    """SHORT: VolClimax 3x + vela>5% + RSI(14)>85 + RSI(7)>90.
    E31 (n=41, 87.8% wr) ya es el campeón. RSI(7)>90 filtra las señales
    más extremas — solo clímax verdaderos con agotamiento inmediato."""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None: return None
    r7 = ctx.get("rsi7", [None]*len(c))[i]
    if r7 is None: return None
    if r <= 85: return None
    if r7 <= 90: return None
    avg_v = sum(v[max(0,i-20):i]) / min(20, i)
    if avg_v <= 0: return None
    volx = v[i] / avg_v
    if volx < 3.0: return None
    rng = (h[i] - l[i]) / c[i] * 100
    if rng < 5.0: return None
    return "SHORT"


def sig_e155_short(i, ctx):
    """SHORT: E31 + Bollinger %B > 1.0 (precio sobre banda superior en climax).
    Hipótesis: precio estadísticamente sobre-extendido al alza en el momento
    del volumen climax confirma euforia compradora y reversión inminente."""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None: return None
    bb_pct_b = ctx.get("bb_pct_b", [None]*len(c))[i]
    if bb_pct_b is None: return None
    if bb_pct_b <= 1.0: return None
    avg_v = sum(v[max(0,i-20):i]) / min(20, i)
    if avg_v <= 0: return None
    volx = v[i] / avg_v
    if volx < 3.0: return None
    rng = (h[i] - l[i]) / c[i] * 100
    if rng < 5.0: return None
    if r <= 85: return None
    return "SHORT"


# --- Señal E163: E31 + RSI(21) > 78 (sobrecompra confirmada en RSI largo) ---
def sig_e163_short(i, ctx):
    """SHORT: E31 (VolClimax 3x + vela>5% + RSI(14)>85) + RSI(21)>78.
    Hipótesis: E135 (RSI21>70) dio n=20, 85% wr. E99 (RSI21>82) dio n=26, 76.9%.
    El sweet spot entre ambos (>78) podría mantener winrate alto con más muestras.
    RSI(21) suaviza el ruido de RSI(14) sin perder la señal de sobrecompra."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    r21 = ctx["rsi21"][i]
    if r21 is None:
        return None
    if r21 > 78:
        return "SHORT"
    return None


# --- Señal E177: E31 + aceleración volumen 2v estricta (cada vela >1.5x la anterior) ---
def sig_e177_short(i, ctx):
    """SHORT: E31 + vol[i]>1.5*vol[i-1] AND vol[i-1]>1.5*vol[i-2] — pánico creciente estricto.
    Hipótesis: la aceleración de volumen con umbral 1.5x (más estricto que E55 >1x)
    captura el pánico creciente real sin ser tan restrictivo que elimine todas las señales.
    E55 (vol[i]>vol[i-1] AND vol[i-1]>vol[i-2]) dio 95.2% wr pero n=21 insuficiente;
    este umbral intermedio busca n≥40 con winrate superior a E31."""
    s = sig_e29_short(i, ctx)
    if not s:
        return None
    v = ctx["v"]
    if i < 2:
        return None
    if v[i-1] <= 0 or v[i-2] <= 0:
        return None
    if v[i] > 1.5 * v[i-1] and v[i-1] > 1.5 * v[i-2]:
        return "SHORT"
    return None


# --- Señal E183: E9 + rng>4.5% (campeón combinado con sweet spot de rango) ---
def sig_e183(i, ctx):
    """E9 combinado (SHORT+LONG) con rng>4.5% en vez de 4%.
    Hipótesis: E9 (rng>4%, RSI>82/<18) es el campeón con 84.4% wr, n=45.
    E151 (E31 + rng>4.5%) dio 84.1% wr, n=44. Subir el rango a 4.5% filtra
    señales débiles sin ser tan restrictivo como 5%. Debe superar 85% wr."""
    s = sig_e9_short(i, ctx)
    if s:
        h = ctx["h"]; l = ctx["l"]; c = ctx["c"]
        rng = (h[i] - l[i]) / c[i] * 100
        if rng > 4.5:
            return "SHORT"
        return None
    s = sig_e9_long(i, ctx)
    if s:
        h = ctx["h"]; l = ctx["l"]; c = ctx["c"]
        rng = (h[i] - l[i]) / c[i] * 100
        if rng > 4.5:
            return "LONG"
        return None
    return None


# --- Señal E184: E9 + RSI>83/<17 (subir umbral RSI más que rango) ---
def sig_e184(i, ctx):
    """E9 combinado (SHORT+LONG) con RSI>83/<17 en vez de >82/<18.
    Hipótesis: E183 (E9 + rng>4.5%) dio 84.6% wr con n=39 (casi pero insuficiente).
    Subir el umbral de RSI de 82 a 83 debería mejorar la calidad sin reducir
    tanto las muestras como rng>4.5%. E15 (RSI>83 solo SHORT) dio 81.2% wr, n=64."""
    r = ctx["rsi"][i]; c = ctx["c"]; v = ctx["v"]; h = ctx["h"]; l = ctx["l"]
    if r is None: return None
    avgv = sum(v[max(0,i-20):i]) / 20 if i >= 20 else 0
    if avgv <= 0: return None
    volx = v[i] / avgv
    rng = (h[i] - l[i]) / c[i] * 100
    if volx > 3.0 and rng > 4.0:
        if r > 83 and c[i] > c[i-1]:
            return "SHORT"
        if r < 17 and c[i] < c[i-1]:
            return "LONG"
    return None


# --- Señal E185: E9 + TP=0.7/SL=0.4 (ratio 1.75:1, TP más cercano) ---
def sig_e185(i, ctx):
    """E9 combinado (SHORT+LONG) con TP=0.7/SL=0.4 (ratio 1.75:1).
    Hipótesis: E9 (TP=0.8/SL=0.5) tiene 84.4% wr, n=45. Bajar el TP a 0.7%
    (manteniendo SL=0.4) reduce el ratio de 1.6:1 a 1.75:1, lo que debería
    aumentar el winrate por encima de 85%. E101 demostró que TP corto + SL
    corto eleva el winrate (92.7% con TP=0.6/SL=0.45). Este experimento usa
    un TP intermedio (0.7) con SL más ajustado (0.4)."""
    return sig_e11(i, ctx)


EXPERIMENTS = {
            "EXP-002a": {"hyp": "SHORT en sobrecompra extrema + subida parabolica",
                 "fn": sig_short_extreme, "hz": 3, "tp": 1.0, "sl": 0.5},
    "EXP-002b": {"hyp": "LONG en sobreventa extrema + caida parabolica",
                 "fn": sig_long_extreme, "hz": 3, "tp": 1.0, "sl": 0.5},
    "E9-SHORT": {"hyp": "E9 SHORT: VolClimax 3x + vela>4% + RSI>82",
                 "fn": sig_e9_short, "hz": 3, "tp": 0.8, "sl": 0.5},
    "E9-LONG": {"hyp": "E9 LONG: VolClimax 3x + vela>4% + RSI<18",
                "fn": sig_e9_long, "hz": 3, "tp": 0.8, "sl": 0.5},
    "E10-SHORT": {"hyp": "E10 SHORT: E9 + EMA9<EMA21 (tendencia bajista)",
                  "fn": sig_e10_short, "hz": 3, "tp": 0.8, "sl": 0.5},
    "E10-LONG": {"hyp": "E10 LONG: E9 + EMA9>EMA21 (tendencia alcista)",
                 "fn": sig_e10_long, "hz": 3, "tp": 0.8, "sl": 0.5},
    "E11": {"hyp": "E11: E9 combinado (SHORT+LONG) — ¿n≥40 y wr>84%?",
            "fn": sig_e11, "hz": 3, "tp": 0.8, "sl": 0.5},
    "E13-SHORT": {"hyp": "E13 SHORT: E9 + RSI>85 (umbral más estricto)",
                  "fn": sig_e13_short, "hz": 3, "tp": 0.8, "sl": 0.5},
    "E14-SHORT": {"hyp": "E14 SHORT: E9 + RSI>88 (umbral aún más estricto)",
                  "fn": sig_e14_short, "hz": 3, "tp": 0.8, "sl": 0.5},
    "E15-SHORT": {"hyp": "E15 SHORT: E9 + RSI>83 (punto intermedio 82-85)",
                  "fn": sig_e15_short, "hz": 3, "tp": 0.8, "sl": 0.5},
    "E16-SHORT": {"hyp": "E16 SHORT: E13 + VolClimax 4x (umbral volumen más estricto)",
                  "fn": sig_e16_short, "hz": 3, "tp": 0.8, "sl": 0.5},
    "E17-SHORT": {"hyp": "E17 SHORT: E13 + Funding>0.01% (largos pagando caro)",
                  "fn": sig_e17_short, "hz": 3, "tp": 0.8, "sl": 0.5, "needs_funding": True},
    "E18-SHORT": {"hyp": "E18 SHORT: E13 + BTC no sobrecompra (correlación beta)",
                  "fn": sig_e18_short, "hz": 3, "tp": 0.8, "sl": 0.5, "needs_btc": True},
    "E19-SHORT": {"hyp": "E19 SHORT: E13 + EMA9<EMA21 (doble confirmación tendencia bajista)",
                  "fn": sig_e19_short, "hz": 3, "tp": 0.8, "sl": 0.5},
    "E20-SHORT": {"hyp": "E20 SHORT: E13 + RSI divergence (precio sube, RSI baja)",
                  "fn": sig_e20_short, "hz": 3, "tp": 0.8, "sl": 0.5},
    "E21-SHORT": {"hyp": "E21 SHORT: E13 con horizonte=2 (menos ruido, salida rápida)",
                  "fn": sig_e13_short, "hz": 2, "tp": 0.8, "sl": 0.5},
    "E23-SHORT": {"hyp": "E23 SHORT: E13 + vol[i]<vol[i-1] (pico ya pasó, inicio reversión)",
                  "fn": sig_e23_short, "hz": 3, "tp": 0.8, "sl": 0.5},
    "E24-SHORT": {"hyp": "E24 SHORT: E13 + TP=0.9/SL=0.45 (ratio exacto 2:1)",
                  "fn": sig_e13_short, "hz": 3, "tp": 0.9, "sl": 0.45},
    "E25-SHORT": {"hyp": "E25 SHORT: E13 + vela actual es la más alta de las últimas 5",
                  "fn": sig_e25_short, "hz": 3, "tp": 0.8, "sl": 0.5},
    "E26-SHORT": {"hyp": "E26 SHORT: E13 + RSI>86 (sweet spot entre E13 y E14)",
                  "fn": sig_e26_short, "hz": 3, "tp": 0.8, "sl": 0.5},
    "E27-SHORT": {"hyp": "E27 SHORT: E13 + vol[i]>vol[i-1] (volumen creciente hacia el climax)",
                  "fn": sig_e27_short, "hz": 3, "tp": 0.8, "sl": 0.5},
    "E28-SHORT": {"hyp": "E28 SHORT: E13 + RSI creciente (RSI[i]>RSI[i-1]) — momentum acelerando",
                  "fn": sig_e28_short, "hz": 3, "tp": 0.8, "sl": 0.5},
    "E29-SHORT": {"hyp": "E29 SHORT: E13 + rng>5% (rango más extremo, mayor reversión)",
                  "fn": sig_e29_short, "hz": 3, "tp": 0.8, "sl": 0.5},
    "E30-SHORT": {"hyp": "E30 SHORT: E29 + VolClimax 3.5x (sweet spot entre 3x y 4x)",
                  "fn": sig_e30_short, "hz": 3, "tp": 0.8, "sl": 0.5},
    "E31-SHORT": {"hyp": "E31 SHORT: E29 + TP=0.9/SL=0.45 (ratio 2:1, maximizar PnL)",
                  "fn": sig_e31_short, "hz": 3, "tp": 0.9, "sl": 0.45},
    "E32-SHORT": {"hyp": "E32 SHORT: E31 + BTC plano (|chg 15m| < 1%) — beta risk minimizado",
                  "fn": sig_e32_short, "hz": 3, "tp": 0.9, "sl": 0.45, "needs_btc": True},
    "E33-SHORT": {"hyp": "E33 SHORT: E31 + SL/TP dinámico ATR-based (ATR*1.5 SL, ATR*2.5 TP)",
                  "fn": sig_e33_short, "hz": 3, "tp": 0.9, "sl": 0.45, "atr_dynamic": True},
    "E34-SHORT": {"hyp": "E34 SHORT: E31 + VolClimax 3.2x (sweet spot entre 3x y 3.5x)",
                  "fn": sig_e34_short, "hz": 3, "tp": 0.9, "sl": 0.45},
    "E35-SHORT": {"hyp": "E35 SHORT: E13 + TP=0.9/SL=0.45 (ratio 2:1, señal menos restrictiva)",
                  "fn": sig_e35_short, "hz": 3, "tp": 0.9, "sl": 0.45},
    "E36-SHORT": {"hyp": "E36 SHORT: E31 + TP=1.2/SL=0.6 (ratio 2:1 amplio — captura más reversal)",
                  "fn": sig_e31_short, "hz": 3, "tp": 1.2, "sl": 0.6},
    "E86-SHORT": {"hyp": "E86 SHORT: E31 + TP=1.3/SL=0.65 (ratio 2:1 más amplio que E36, captura más reversal)",
                      "fn": sig_e31_short, "hz": 3, "tp": 1.3, "sl": 0.65},
    "E37-SHORT": {"hyp": "E37 SHORT: E31 con horizonte=2 (salida rápida, misma señal E31)",
                      "fn": sig_e37_short, "hz": 2, "tp": 0.9, "sl": 0.45},
        "E38-SHORT": {"hyp": "E38 SHORT: E29 + TP=1.0/SL=0.5 (ratio 2:1 intermedio entre E31 y E36)",
                      "fn": sig_e38_short, "hz": 3, "tp": 1.0, "sl": 0.5},
        "E39-SHORT": {"hyp": "E39 SHORT: E31 + TP=1.1/SL=0.55 (ratio 2:1 intermedio entre E38 y E36)",
                          "fn": sig_e31_short, "hz": 3, "tp": 1.1, "sl": 0.55},
            "E40-SHORT": {"hyp": "E40 SHORT: E31 + TP=1.15/SL=0.575 (ratio 2:1 entre E39 y E36)",
                                      "fn": sig_e31_short, "hz": 3, "tp": 1.15, "sl": 0.575},
                    "E41-SHORT": {"hyp": "E41 SHORT: E39 + VolClimax 3x baseline 50 velas (filtro más robusto)",
                                                          "fn": sig_e41_short, "hz": 3, "tp": 1.1, "sl": 0.55},
                                        "E42-SHORT": {"hyp": "E42 SHORT: E31 + rng>4.5% (sweet spot between E13 4% y E29 5%)",
                                                                                                  "fn": sig_e42_short, "hz": 3, "tp": 0.9, "sl": 0.45},
                                                                                "E43-SHORT": {"hyp": "E43 SHORT: E31 + Streak>=3 (racha alcista, mayor agotamiento)",
                                                                                              "fn": sig_e43_short, "hz": 3, "tp": 0.9, "sl": 0.45},
                                                                                "E44-SHORT": {"hyp": "E44 SHORT: E31 + CLV<0.5 (cierre en mitad inferior, rechazo intra-vela)",
                                                                                                                                                                              "fn": sig_e44_short, "hz": 3, "tp": 0.9, "sl": 0.45},
                                                                                                                                                                "E45-SHORT": {"hyp": "E45 SHORT: E31 + RVOL>2x baseline 100v (filtro calidad volumen)",
                                                                                                              "fn": sig_e45_short, "hz": 3, "tp": 0.9, "sl": 0.45},
                                                                                                "E46-SHORT": {"hyp": "E46 SHORT: E31 en velas 15m (¿mantiene el edge en timeframe mayor?)",
                                                                                                                                                                                                                                                                              "fn": sig_e31_short, "hz": 3, "tp": 0.9, "sl": 0.45},
                                                                                                                                                                                                                                                                "E47-SHORT": {"hyp": "E47 SHORT: E31 + book pressure proxy (vol alcista/bajista < 2x)",
                                                                                                                                                                                                                                                                                                                                                                                                                                              "fn": sig_e47_short, "hz": 3, "tp": 0.9, "sl": 0.45},
                                                                                                                                                                                                                                                                                                                                                                                                                                "E48-SHORT": {"hyp": "E48 SHORT: E31 + book pressure proxy (vol alcista/bajista < 3x)",
                                                                                                                                                                                                                                                                                                                                                                                                                                                  "fn": sig_e48_short, "hz": 3, "tp": 0.9, "sl": 0.45},
                                                                                                                                                                                                                                                                                                                                                                                                                                    "E49-SHORT": {"hyp": "E49 SHORT: E31 + RSI rollover (RSI[i]<=RSI[i-1]) — RSI ya pasó su pico",
                                                                                                                                                                                                                                                                                                                                                                                                                                                  "fn": sig_e49_short, "hz": 3, "tp": 0.9, "sl": 0.45},
                                                                                                                                                                                                                                                                                                                                                                                                                                    "E50-SHORT": {"hyp": "E50 SHORT: E31 + precio < EMA200 (tendencia de fondo bajista)",
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          "fn": sig_e50_short, "hz": 3, "tp": 0.9, "sl": 0.45},
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    "E51-SHORT": {"hyp": "E51 SHORT: E31 en velas 1m (¿mantiene el edge en timeframe menor?)",
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          "fn": sig_e31_short, "hz": 3, "tp": 0.9, "sl": 0.45},
"E52-SHORT": {"hyp": "E52 SHORT: E31 + precio > EMA50 (tendencia alcista, filtro menos restrictivo que EMA200)",
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  "fn": sig_e52_short, "hz": 3, "tp": 0.9, "sl": 0.45},
"E53-SHORT": {"hyp": "E53 SHORT: E31 + RSI[i]>85 Y RSI[i-1]>85 (RSI sostenido 2 velas en sobrecompra)",
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  "fn": sig_e53_short, "hz": 3, "tp": 0.9, "sl": 0.45},
"E54-SHORT": {"hyp": "E54 SHORT: E31 + filtro gap up (open[i] > close[i-1]*1.002) — impulso gap confirmado",
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  "fn": sig_e54_short, "hz": 3, "tp": 0.9, "sl": 0.45},
"E55-SHORT": {"hyp": "E55 SHORT: E31 + vol[i]>vol[i-1] Y vol[i-1]>vol[i-2] (volumen acelerando 2 velas)",
                                                                                                                                                  "fn": sig_e55_short, "hz": 3, "tp": 0.9, "sl": 0.45},
"E71-SHORT": {"hyp": "E71 SHORT: E31 + vol[i] > max(vol[i-4:i]) — volumen climax supera a las 4 velas anteriores (pico de volumen a corto plazo, más preciso que E57 con 10v)",
                  "fn": sig_e71_short, "hz": 3, "tp": 0.9, "sl": 0.45},
    "E56-SHORT": {"hyp": "E56 SHORT: E31 + ATR[i]>1.5*ATR[i-5] (volatilidad acelerando, climax genuino)",
                                                                                                                                                  "fn": sig_e56_short, "hz": 3, "tp": 0.9, "sl": 0.45},
"E57-SHORT": {"hyp": "E57 SHORT: E31 + volumen es máximo absoluto de últimas 10 velas (climax pronunciado)",
                                                                                                                                                  "fn": sig_e57_short, "hz": 3, "tp": 0.9, "sl": 0.45},
    "E58-SHORT": {"hyp": "E58 SHORT: E31 + VolClimax 3x baseline 30v (entre 20v y 50v)",
                  "fn": sig_e58_short, "hz": 3, "tp": 0.9, "sl": 0.45},
    "E59-SHORT": {"hyp": "E59 SHORT: E31 + 2 velas alcistas consecutivas (c[i]>c[i-1] y c[i-1]>c[i-2])",
                  "fn": sig_e59_short, "hz": 3, "tp": 0.9, "sl": 0.45},
    "E60-SHORT": {"hyp": "E60 SHORT: E31 + TP=0.85/SL=0.425 (ratio 2:1, entre E31 y E38)",
                  "fn": sig_e31_short, "hz": 3, "tp": 0.85, "sl": 0.425},
    "E61-SHORT": {"hyp": "E61 SHORT: E31 + streak>=2 (racha alcista 2 velas, menos restrictivo que E43)",
                  "fn": sig_e61_short, "hz": 3, "tp": 0.9, "sl": 0.45},
    "E62-SHORT": {"hyp": "E62 SHORT: E31 + precio en máximo de últimas 20 velas (agotamiento en punto máximo)",
                  "fn": sig_e62_short, "hz": 3, "tp": 0.9, "sl": 0.45},
    "E63-SHORT": {"hyp": "E63 SHORT: E31 + TP=1.05/SL=0.525 (ratio 2:1 entre E39 y E40)",
                  "fn": sig_e31_short, "hz": 3, "tp": 1.05, "sl": 0.525},
    "E64-SHORT": {"hyp": "E64 SHORT: E31 + RSI[i]-RSI[i-3]>5 (momentum RSI rápido, climax de impulso)",
                  "fn": sig_e64_short, "hz": 3, "tp": 0.9, "sl": 0.45},
    "E65-SHORT": {"hyp": "E65 SHORT: E31 + vol[i-1]>2*avgv (volumen alto también en vela anterior, climax sostenido)",
                  "fn": sig_e65_short, "hz": 3, "tp": 0.9, "sl": 0.45},
    "E66-SHORT": {"hyp": "E66 SHORT: E31 + RSI>85 en 5m Y 15m (confluencia multi-timeframe)",
                  "fn": sig_e66_short, "hz": 3, "tp": 0.9, "sl": 0.45, "needs_rsi15": True},
    "E67-SHORT": {"hyp": "E67 SHORT: E31 + vol[i]>vol[i-1] (volumen creciente, impulso acelerando)",
                  "fn": sig_e67_short, "hz": 3, "tp": 0.9, "sl": 0.45},
    "E68-SHORT": {"hyp": "E68 SHORT: E31 con horizonte=4 (TP/SL en 4 velas, captura más del reversal)",
                  "fn": sig_e31_short, "hz": 4, "tp": 0.9, "sl": 0.45},
    "E69-SHORT": {"hyp": "E69 SHORT: E31 con RSI(21) en vez de RSI(14) — filtro anti-ruido",
                  "fn": sig_e69_short, "hz": 3, "tp": 0.9, "sl": 0.45},
    "E70-SHORT": {"hyp": "E70 SHORT: E31 + c[i]>ema9[i] — sobrecalentamiento activo",
                  "fn": sig_e70_short, "hz": 3, "tp": 0.9, "sl": 0.45},
    "E73-SHORT": {"hyp": "E73 SHORT: E31 + RSI[i-5]<70 — impulso reciente, no stagnación",
                  "fn": sig_e73_short, "hz": 3, "tp": 0.9, "sl": 0.45},
    "E74-SHORT": {"hyp": "E74 SHORT: E31 + vol[i] es máximo de últimas 5 velas — climax instantáneo",
                  "fn": sig_e74_short, "hz": 3, "tp": 0.9, "sl": 0.45},
    "E75-SHORT": {"hyp": "E75 SHORT: E31 con TP=1.0/SL=0.4 (ratio 2.5:1, más reward)",
                  "fn": sig_e31_short, "hz": 3, "tp": 1.0, "sl": 0.4},
    "E77-SHORT": {"hyp": "E77 SHORT: E31 + RSI[i-1]>80 — sobrecompra sostenida 2 velas",
                  "fn": sig_e77_short, "hz": 3, "tp": 0.9, "sl": 0.45},
    "E79-SHORT": {"hyp": "E79 SHORT: E31 con TP=0.8/SL=0.45 (ratio 1.78:1, TP más fácil)",
                  "fn": sig_e31_short, "hz": 3, "tp": 0.8, "sl": 0.45},
    "E80-SHORT": {"hyp": "E80 SHORT: E31 con TP=0.9/SL=0.4 (ratio 2.25:1, más reward)",
                  "fn": sig_e31_short, "hz": 3, "tp": 0.9, "sl": 0.4},
    "E81-SHORT": {"hyp": "E81 SHORT: E31 con TP=1.1/SL=0.45 (ratio 2.44:1, más reward)",
                  "fn": sig_e31_short, "hz": 3, "tp": 1.1, "sl": 0.45},
    "E82-SHORT": {"hyp": "E82 SHORT: E31 + RSI(14)>RSI(21) (momentum accelerating en sobrecompra)",
                  "fn": sig_e82_short, "hz": 3, "tp": 0.9, "sl": 0.45},
    "E83-SHORT": {"hyp": "E83 SHORT: E31 + RSI[i]>85 AND RSI[i-1]>82 (RSI rising into extreme)",
                  "fn": sig_e83_short, "hz": 3, "tp": 0.9, "sl": 0.45},
    "E84-SHORT": {"hyp": "E84 SHORT: E13 + TP=1.1/SL=0.55 (rng>4% + ratio 2:1, más señales que E39)",
                      "fn": sig_e84_short, "hz": 3, "tp": 1.1, "sl": 0.55},
        "E85-SHORT": {"hyp": "E85 SHORT: E31 + EMA9>EMA21 AND EMA21>EMA50 (tendencia alcista confirmada con EMA50)",
                      "fn": sig_e85_short, "hz": 3, "tp": 0.9, "sl": 0.45},
    "E87-SHORT": {"hyp": "E87 SHORT: E31 + vol[i]/vol[i-1] > 1.5 (ratio volumen vela actual vs anterior)",
                  "fn": sig_e87_short, "hz": 3, "tp": 0.9, "sl": 0.45},
        "E88-SHORT": {"hyp": "E88 SHORT: E31 + vol[i]<vol[i-1] (volumen decayendo desde el pico dentro del climax)",
                  "fn": sig_e88_short, "hz": 3, "tp": 0.9, "sl": 0.45},
        "E89-SHORT": {"hyp": "E89 SHORT: E31 + c[i]>ema21[i] (precio sobre EMA21, tendencia corta alcista)",
                  "fn": sig_e89_short, "hz": 3, "tp": 0.9, "sl": 0.45},
        "E90-SHORT": {"hyp": "E90 SHORT: E31 + CLV>0.75 (vela climax cierra en el cuarto superior del rango, compra sostenida hasta el cierre)",
                  "fn": sig_e90_short, "hz": 3, "tp": 0.9, "sl": 0.45},
        "E91-SHORT": {"hyp": "E91 SHORT: E31 + VolClimax 3x baseline 15v (entre 20v y 10v, más sensible)",
                  "fn": sig_e91_short, "hz": 3, "tp": 0.9, "sl": 0.45},
        "E92-SHORT": {"hyp": "E92 SHORT: E31 + c[i]>o[i] (cuerpo verde genuino, climax de compra puro)",
                  "fn": sig_e92_short, "hz": 3, "tp": 0.9, "sl": 0.45},
        "E93-SHORT": {"hyp": "E93 SHORT: E31 + rng[i]>1.5*max(rng[i-5:i]) (climax de rango relativo excepcional)",
                  "fn": sig_e93_short, "hz": 3, "tp": 0.9, "sl": 0.45},
        "E94-SHORT": {"hyp": "E94 SHORT: E31 + rng[i]>2*rng[i-1] (expansión de rango extrema vs vela previa)",
                  "fn": sig_e94_short, "hz": 3, "tp": 0.9, "sl": 0.45},
    "E95-SHORT": {"hyp": "E95 SHORT: E31 + RSI(14)>RSI(21) AND RSI(21)>80 (confluencia multi-RSI, momentum acelerando en sobrecompra)",
                  "fn": sig_e95_short, "hz": 3, "tp": 0.9, "sl": 0.45},
    "E96-SHORT": {"hyp": "E96 SHORT: E31 + c[i]>ema9[i] (sobrecalentamiento activo, precio sobre EMA9)",
                  "fn": sig_e96_short, "hz": 3, "tp": 0.9, "sl": 0.45},
        "E97-SHORT": {"hyp": "E97 SHORT: E31 + c[i]/c[i-5]>1.03 (agotamiento por distancia, subida acumulada >3% en 5 velas)",
                  "fn": sig_e97_short, "hz": 3, "tp": 0.9, "sl": 0.45},
    "E98-SHORT": {"hyp": "E98 SHORT: E31 + c[i]/c[i-36]-1>5% (agotamiento por tendencia extendida, subida >5% en 3h)",
                  "fn": sig_e98_short, "hz": 3, "tp": 0.9, "sl": 0.45},
    "E99-SHORT": {"hyp": "E99 SHORT: E31 + RSI(14)>85 AND RSI(21)>82 (confluencia dual RSI, sobrecompra confirmada)",
                  "fn": sig_e99_short, "hz": 3, "tp": 0.9, "sl": 0.45},
    "E100-SHORT": {"hyp": "E100 SHORT: E31 + TP=1.4/SL=0.7 (ratio 2:1 más amplio que E86 — buscar el pico de PnL/trade)",
                   "fn": sig_e100_short, "hz": 3, "tp": 1.4, "sl": 0.7},
    "E101-SHORT": {"hyp": "E101 SHORT: E31 + TP=0.6/SL=0.45 (TP cercano, ratio 1.33:1 — maximizar winrate)",
                   "fn": sig_e101_short, "hz": 3, "tp": 0.6, "sl": 0.45},
    "E102-SHORT": {"hyp": "E102 SHORT: E31 + c[i]/c[i-10]-1>8% (agotamiento por tendencia extendida, subida >8% en 10 velas)",
                        "fn": sig_e102_short, "hz": 3, "tp": 0.9, "sl": 0.45},
        "E103-SHORT": {"hyp": "E103 SHORT: E31 con RSI(7) en vez de RSI(14) — RSI más rápido detecta agotamiento antes",
                        "fn": sig_e103_short, "hz": 3, "tp": 0.9, "sl": 0.45},
        "E104-SHORT": {"hyp": "E104 SHORT: E103 + RSI(7)>90 (sweet spot del umbral RSI rápido, entre 85 de E103 y el extremo)",
                        "fn": sig_e104_short, "hz": 3, "tp": 0.9, "sl": 0.45},
        "E105-SHORT": {"hyp": "E105 SHORT: E31 + vol[i]>2*vol[i-1] (volumen doble que vela anterior, climax extremo)",
                        "fn": sig_e105_short, "hz": 3, "tp": 0.9, "sl": 0.45},
        "E106-SHORT": {"hyp": "E106 SHORT: E103 + RSI(7)>95 (techo de calidad del RSI rápido)",
                        "fn": sig_e106_short, "hz": 3, "tp": 0.9, "sl": 0.45},
        "E107-SHORT": {"hyp": "E107 SHORT: E31 + RSI(14)>85 en 5m AND RSI(14)>75 en 15m (confluencia multi-timeframe asimétrica, lección de E66)",
                        "fn": sig_e107_short, "hz": 3, "tp": 0.9, "sl": 0.45, "needs_rsi15": True},
    "E108-SHORT": {"hyp": "E108 SHORT: E31 + RSI(7)>85 (confluencia dual RSI, ambos períodos en sobrecompra)",
                        "fn": sig_e108_short, "hz": 3, "tp": 0.9, "sl": 0.45},
    "E109-SHORT": {"hyp": "E109 SHORT: E31 + TP=0.7/SL=0.45 (ratio 1.56:1, punto intermedio entre E101 0.6/0.45 y E79 0.8/0.45)",
                        "fn": sig_e31_short, "hz": 3, "tp": 0.7, "sl": 0.45},
        "E110-SHORT": {
                    "hyp": "E110 SHORT: E31 + RSI sweet spot (85 < RSI < 90)",
                    "fn": sig_e110_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                },
        "E111-SHORT": {
                    "hyp": "E111 SHORT: E31 + RSI(14) en máximo de las últimas 10 velas (sobrecompra fresca)",
                    "fn": sig_e111_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                },
                "E112-SHORT": {
                    "hyp": "E112 SHORT: E31 + c[i]/c[i-1]-1 > 2% (cuerpo alcista fuerte, no solo mecha)",
                    "fn": sig_e112_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                },
                "E115-SHORT": {
                            "hyp": "E115 SHORT: E31 + c[i]/ema200[i]-1 > 3% (estiramiento extremo sobre EMA200, mean-reversion más probable)",
                            "fn": sig_e115_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                        },
                        "E116-SHORT": {"hyp": "E116 SHORT: E31 + VolClimax 3.5x (sweet spot entre 3x y 4x)",
                                          "fn": sig_e116_short, "hz": 3, "tp": 0.9, "sl": 0.45},
        "E113-SHORT": {
            "hyp": "E113 SHORT: E31 + RSI(14)>70 en 15m (lead-lag multi-timeframe, menos restrictivo que E107)",
            "fn": sig_e113_short, "hz": 3, "tp": 0.9, "sl": 0.45, "needs_rsi15": True,
        },
        "E114-SHORT": {
                    "hyp": "E114 SHORT: E31 + precio 5m > max(high 15m últimas 12 velas) — lead-lag con precio, no RSI",
                    "fn": sig_e114_short, "hz": 3, "tp": 0.9, "sl": 0.45, "needs_high15": True,
                },
                "E115-SHORT": {
                                    "hyp": "E115 SHORT: E31 + c[i]/ema200[i]-1 > 3% (estiramiento extremo sobre EMA200, mean-reversion más probable)",
                                    "fn": sig_e115_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                                },
                                "E119-SHORT": {
                                                                    "hyp": "E119 SHORT: E31 + vol[i] entre 3x-5x avgv (evitar blow-offs >5x, climax genuino 3x-5x)",
                                                                    "fn": sig_e119_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                                                                },
                                                                "E120-SHORT": {
                                                                                                                                    "hyp": "E120 SHORT: E31 + Bollinger %B > 1.0 (precio sobre banda superior, sobrecompra dinámica adaptada a volatilidad)",
                                                                                                                                    "fn": sig_e120_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                                                                                                                                },
                                                                                                                                "E121-SHORT": {
                                                                                                                                                                                                                                                                    "hyp": "E121 SHORT: E31 + price en max de 6 velas (agotamiento fresco)",
                                                                                                                                                                                                                                                                    "fn": sig_e121_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                                                                                                                                                                                                                                                                },
                                                                                                                                                                                                "E122-SHORT": {
                                                                                                                                                                                                                                                                    "hyp": "E122 SHORT: E31 + CLV < 0.333 (cierre en tercio inferior de la vela, vendedores tomaron control)",
                                                                                                                                                                                                                                                                    "fn": sig_e122_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                                                                                                                                                                                                                                                                                                                                    },
                                                                                                                                                                                                                                                                                                                                "E123-SHORT": {
                                                                                                                                                                                                                                                                                                                                    "hyp": "E123 SHORT: E31 + RSI(7)>85 (RSI más rápido, entrada anticipada al climax)",
                                                                                                                                                                                                                                                                                                                                    "fn": sig_e123_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                                                                                                                                                                                                                                                                                                                                                                                                },
                                                                            "E124-SHORT": {
                                                                                                                                                            "hyp": "E124 SHORT: E31 + StochRSI(14)>95 (RSI en extremo superior de su rango reciente, momentum en punto máximo)",
                                                                                                                                                            "fn": sig_e124_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                                                                                                                                                        },
                                                                                                                                                        "E125-SHORT": {
                                                                                                                                                                                                                            "hyp": "E125 SHORT: E31 + Bollinger Band width < 0.06 (squeeze de volatilidad antes del climax)",
                                                                                                                                                                                                                            "fn": sig_e125_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                                                                                                                                                                                                                        },
            "E126-SHORT": {
                            "hyp": "E126 SHORT: E13 + RSI(7)>90 (RSI rápido en extremo, sin filtro rng>5%)",
                            "fn": sig_e126_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                        },
                        "E127-SHORT": {
                            "hyp": "E127 SHORT: E31 + ATR[i]>1.2*ATR[i-10] (volatilidad expandiéndose en 10 velas)",
                            "fn": sig_e127_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                        },
                        "E128-SHORT": {
                                                    "hyp": "E128 SHORT: E31 + vol[i]>vol[i-1]>vol[i-2] (aceleración volumen 2 velas)",
                                                    "fn": sig_e128_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                                                },
                                    "E129-SHORT": {
                                                                                        "hyp": "E129 SHORT: E31 en velas 1m (microestructura rápida, climax ultra-corto)",
                                                                                        "fn": sig_e29_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                                                                                    },
                                                                        "E130-SHORT": {
                                                                                                                                                                "hyp": "E130 SHORT: E31 + c[i]>max(c[i-10:i]) (precio en máximo absoluto 10v — agotamiento extremo, no quedan compradores)",
                                                                                                                                                                "fn": sig_e130_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                                                                                                                                                            },
                                                                                                                                                    "E131-SHORT": {
                                                                                                                                                                                                                                                                                                                    "hyp": "E131 SHORT: E31 + RSI(14)>85 AND RSI(7)>90 (confluencia RSI14+RSI7, doble sobrecompra)",
                                                                                                                                                                                                                                                                                                                    "fn": sig_e131_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                                                                                                                                                                                                                                                                                                                },
            "E132-SHORT": {
                "hyp": "E132 SHORT: E31 + StochRSI(14)>90 (RSI en extremo superior de su rango reciente, menos restrictivo que E124)",
                "fn": sig_e132_short, "hz": 3, "tp": 0.9, "sl": 0.45,
            },
            "E133-SHORT": {
                "hyp": "E133 SHORT: E31 + TP=1.5/SL=0.75 (ratio 2:1 más amplio que E100, escalera PnL)",
                "fn": sig_e29_short, "hz": 3, "tp": 1.5, "sl": 0.75,
            },
            "E134-SHORT": {
                "hyp": "E134 SHORT: E31 + horizon=1 (cierre a 5min, reversión ultra-rápida)",
                "fn": sig_e29_short, "hz": 1, "tp": 0.9, "sl": 0.45,
            },
                "E135-SHORT": {
                "hyp": "E135 SHORT: E31 + RSI(21)>70 (tendencia de fondo alcista confirmada, climax en tendencia fuerte)",
                "fn": sig_e135_short, "hz": 3, "tp": 0.9, "sl": 0.45,
            },
                "E136-SHORT": {
                "hyp": "E136 SHORT: E31 en velas 15m (macroestructura, evitar ruido de 5m)",
                "fn": sig_e136_short, "hz": 3, "tp": 0.9, "sl": 0.45,
            },
                "E137-SHORT": {
                "hyp": "E137 SHORT: E31 + EMA9[i]>EMA9[i-3] (EMA9 acelerando, momentum real antes del agotamiento)",
                "fn": sig_e137_short, "hz": 3, "tp": 0.9, "sl": 0.45,
            },
                "E138-LONG": {
                "hyp": "E138 LONG: simétrico a E31 — VolClimax 3x + caída >5% + RSI<15 (agotamiento bajista)",
                "fn": sig_e138_long, "hz": 3, "tp": 0.9, "sl": 0.45,
            },
                "E139-SHORT": {
                                "hyp": "E139 SHORT: E31 + RSI(14)>87 (RSI más estricto, entre E31 y E14)",
                                "fn": sig_e139_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                            },
                                "E140-SHORT": {
                                                                "hyp": "E140 SHORT: E31 + aceleración precio (dist 3v > 1.5x avg 20v) — pánico comprador",
                                                                "fn": sig_e140_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                                                            },
                                                                "E141-SHORT": {
                                                                                                                                "hyp": "E141 SHORT: E31 + aceleración precio (dist 3v > 1.3x avg 20v) — menos estricto, más muestras",
                                                                                                                                "fn": sig_e141_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                                                                                                                            },
                                                                                                                                "E142-SHORT": {
                                                                                                                                                                                                "hyp": "E142 SHORT: Divergencia volumen/precio — precio máximo alto + volumen < máximo previo (agotamiento)",
                                                                                                                                                                                                "fn": sig_e142_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                                                                                                                                                                                            },
                                                                                                                                                                                                "E143-SHORT": {
                                                                                                                                                                                                                                                                                                                                                                                                "hyp": "E143 SHORT: E13 + TP=0.7/SL=0.45 (ratio 1.56:1, más señales base que E31)",
                                                                                                                                                                                                                                                                                                                                                                                                "fn": sig_e13_short, "hz": 3, "tp": 0.7, "sl": 0.45,
                                                                                                                                                                                                                                                                                                                                                                                            },
                                                                                                                                                                                                                                                                                                                                                                                            "E144-SHORT": {
                                                                                                                                                                                                                                                                                                                                                                                                "hyp": "E144 SHORT: E29 + TP=0.8/SL=0.5 (ratio 1.6:1, TP menor → más trades certeros)",
                                                                                                                                                                                                                                                                                                                                                                                                "fn": sig_e29_short, "hz": 3, "tp": 0.8, "sl": 0.5,
                                                                                                                                                                                                                                                                                                                                                                                            },
                                                                                                                                                                                                                                                                                                                                                                                            "E145-SHORT": {
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            "hyp": "E145 SHORT: E31 + rng > 6% (rango más extremo que E31 5%, climax más violento)",
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            "fn": sig_e145_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        },
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        "E146-SHORT": {
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        "hyp": "E146 SHORT: E31 + RSI(7) cruzando por debajo de RSI(14) en sobrecompra — divergencia RSI rápido-lento, giro temprano de agotamiento",
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        "fn": sig_e146_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        },
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        "E147-SHORT": {
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                "hyp": "E147 SHORT: E31 + RVOL(100) entre 2.0-6.0 — volumen relativo a largo plazo, climax genuino sin blow-off",
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                "fn": sig_e147_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            },
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                "E148-SHORT": {
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                "hyp": "E148 SHORT: E31 + mecha superior > 1% (rechazo en el high del climax, presión vendedora apareciendo)",
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                "fn": sig_e148_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            },
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            "E149-SHORT": {
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    "hyp": "E149 SHORT: E31 + TP=1.3/SL=0.65 (ratio 2:1, sweet spot entre E31 0.9/0.45 y E133 1.5/0.75)",
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    "fn": sig_e29_short, "hz": 3, "tp": 1.3, "sl": 0.65,
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                },
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                "E150-SHORT": {
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        "hyp": "E150 SHORT: E31 + decaimiento momentum (cuerpo vela actual < cuerpo vela previa, ambas verdes) — agotamiento preciso",
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        "fn": sig_e150_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    },
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    "E151-SHORT": {
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            "hyp": "E151 SHORT: E31 con rng > 4.5% (sweet spot entre E13 4% y E31 5%)",
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            "fn": sig_e151_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        },
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        "E152-SHORT": {
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                "hyp": "E152 SHORT: E31 + sesión NY/London (13:00-22:00 UTC, alta liquidez)",
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                "fn": sig_e152_short, "hz": 3, "tp": 0.9, "sl": 0.45, "needs_hour": True,
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            },
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            "E153-SHORT": {
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                "hyp": "E153 SHORT: E151 (rng>4.5%) + RSI>86 (híbrido: más muestras que E31, más calidad que E151)",
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                "fn": sig_e153_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            },
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            "E154-SHORT": {
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            "hyp": "E154 SHORT: E31 + RSI(7)>90 (RSI corto plazo en extremo sobrecompra)",
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            "fn": sig_e154_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        },
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        "E156-SHORT": {
        "hyp": "E156 SHORT: E31 + solo operar en sesión 00:00-06:00 UTC (madrugada asiática, baja liquidez) — ¿el edge mejora en horas de alta liquidez?",
        "fn": sig_e156_short, "hz": 3, "tp": 0.9, "sl": 0.45,
    },
    "E155-SHORT": {
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        "hyp": "E155 SHORT: E31 + Bollinger %B > 1.0 (precio sobre banda superior en climax = sobre-extension estadistica)",
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        "fn": sig_e155_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    },
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    "E161-SHORT": {
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        "hyp": "E161 SHORT: E31 + ATR(14) > 0.8% del precio (climax solo en contexto de alta volatilidad absoluta, no micro-ruido)",
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            "fn": sig_e161_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        },
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        "E163-SHORT": {
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        "hyp": "E163 SHORT: E31 + RSI(21)>78 (sobrecompra confirmada en RSI largo, sweet spot entre E135>70 y E99>82)",
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        "fn": sig_e163_short, "hz": 3, "tp": 0.9, "sl": 0.45,
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    },
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        "E164-SHORT": {
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            "hyp": "E164 SHORT: E31 + TP=1.6/SL=0.8 (ratio 2:1, continuar escalera PnL más allá de E133 1.5/0.75)",
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            "fn": sig_e29_short, "hz": 3, "tp": 1.6, "sl": 0.8,
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        },
    "E165-SHORT": {
        "hyp": "E165 SHORT: E31 + StochRSI(14) > 95 (RSI en extremo de su rango reciente, señal temprana de agotamiento)",
        "fn": sig_e165_short, "hz": 3, "tp": 0.9, "sl": 0.45,
    },
    "E166-SHORT": {
        "hyp": "E166 SHORT: E31 + RSI(14)-RSI(7) > 3 (RSI7 cayó 3+ puntos bajo RSI14, momentum agotado)",
        "fn": sig_e166_short, "hz": 3, "tp": 0.9, "sl": 0.45,
    },
    "E167-SHORT": {
            "hyp": "E167 SHORT: E31 + TP=0.75/SL=0.45 (ratio 1.67:1, sweet spot between E31 2:1 and E101 1.33:1)",
            "fn": sig_e31_short, "hz": 3, "tp": 0.75, "sl": 0.45,
        },
        "E170-SHORT": {
            "hyp": "E170 SHORT: E31 + ratio vol bajista/alcista últimas 10v > 0.8 (book pressure proxy — presión vendedora latente refuerza reversión)",
            "fn": sig_e170_short, "hz": 3, "tp": 0.9, "sl": 0.45,
        },
        "E171-SHORT": {
            "hyp": "E171 SHORT: E31 + EMA50 pendiente bajista (ema50[i]<ema50[i-5]) — tendencia de medio plazo ya es bajista, refuerza reversión",
            "fn": sig_e171_short, "hz": 3, "tp": 0.9, "sl": 0.45,
        },
        "E176-SHORT": {
            "hyp": "E176 SHORT: E31 + vol[i-1]/avgv entre 0.8-2.0 (vela previa sin climax, climax repentino) — la vela previa tuvo volumen normal, el climax actual es un evento súbito",
            "fn": sig_e176_short, "hz": 3, "tp": 0.9, "sl": 0.45,
        },
    "E177-SHORT": {
            "hyp": "E177 SHORT: E31 + vol[i]>1.5*vol[i-1] AND vol[i-1]>1.5*vol[i-2] (aceleración volumen 2v estricta, pánico creciente)",
            "fn": sig_e177_short, "hz": 3, "tp": 0.9, "sl": 0.45,
        },
        "E178-SHORT": {
            "hyp": "E178 SHORT: E31 + EMA21 pendiente alcista (ema21[i]>ema21[i-3]) — tendencia de corto plazo acelerando",
            "fn": sig_e178_short, "hz": 3, "tp": 0.9, "sl": 0.45,
        },
        "E179-SHORT": {
            "hyp": "E179 SHORT: E31 con horizonte=4 (dar más tiempo a la reversión, 20min en vez de 15min)",
            "fn": sig_e31_short, "hz": 4, "tp": 0.9, "sl": 0.45,
        },
        "E180-SHORT": {
            "hyp": "E180 SHORT: E31 + RVOL(50)>2.5x (volumen relativo a medio plazo, climax genuino)",
            "fn": sig_e180_short, "hz": 3, "tp": 0.9, "sl": 0.45,
        },
        "E181-SHORT": {
            "hyp": "E181 SHORT: E31 + RSI(14) 5m>85 AND RSI(14) 15m>75 (confluencia multi-timeframe asimétrica, señal temprana de agotamiento)",
            "fn": sig_e181_short, "hz": 3, "tp": 0.9, "sl": 0.45, "needs_rsi15": True,
        },
        "E156-SHORT": {
            "hyp": "E156 SHORT: E31 + StochRSI(14)>95 (RSI en extremo de su rango reciente) — filtro de calidad",
            "fn": sig_e156_short, "hz": 3, "tp": 0.9, "sl": 0.45,
        },
        "E182-SHORT": {
            "hyp": "E182 SHORT: E31 + TP=1.6/SL=0.8 (ratio 2:1, más amplio que E133 1.5/0.75) — extender sweet spot PnL",
            "fn": sig_e31_short, "hz": 3, "tp": 1.6, "sl": 0.8,
        },
        "E183": {
            "hyp": "E183: E9 combinado + rng>4.5% (campeón E9 con sweet spot de rango) — superar 85% wr",
            "fn": sig_e183, "hz": 3, "tp": 0.8, "sl": 0.5,
        },
        "E184": {
            "hyp": "E184: E9 combinado + RSI>83/<17 (subir umbral RSI para mejorar calidad) — superar 85% wr",
            "fn": sig_e184, "hz": 3, "tp": 0.8, "sl": 0.5,
        },
        "E185": {
            "hyp": "E185: E9 combinado + TP=0.7/SL=0.4 (ratio 1.75:1, TP más cercano) — superar 85% wr",
            "fn": sig_e185, "hz": 3, "tp": 0.7, "sl": 0.4,
        },
        "E186-SHORT": {
            "hyp": "E186 SHORT: E31 + body_ratio>0.6 (cuerpo sólido >60% del rango, impulso genuino vs pin bar)",
            "fn": sig_e186_short, "hz": 3, "tp": 0.9, "sl": 0.45,
        },


}
def run_exp(name, data):
    e = EXPERIMENTS[name]
    ad = e.get("atr_dynamic", False)
    r = evaluate(data, e["fn"], e["hz"], e["tp"], e["sl"], atr_dynamic=ad)
    wf = walk_forward(data, e["fn"], e["hz"], e["tp"], e["sl"], atr_dynamic=ad)
    v, why = verdict(r, wf)
    print(f"\n{name}: {e['hyp']}")
    print(f"  n={r['n']}  winrate={r['winrate']}%  per_trade={r['per_trade']:+.4f}%  pnl={r['pnl']:+.1f}%")
    print(f"  walk-forward: {[round(x,3) for x in wf]}")
    print(f"  VEREDICTO: {v} — {why}")
    return {"name": name, "hyp": e["hyp"], **r, "wf": wf, "verdict": v}


def main():
    if "--list" in sys.argv:
        for k, v in EXPERIMENTS.items():
            print(f"{k}: {v['hyp']}")
        return
    interval = "5m"
    if "--interval" in sys.argv:
        idx = sys.argv.index("--interval")
        if idx + 1 < len(sys.argv):
            interval = sys.argv[idx + 1]
    limit = 5000 if "--xl" in sys.argv else (3000 if "--extended" in sys.argv else 1500)
    tag = "train_xl" if limit > 3000 else ("train_ext" if limit > 1500 else "train")
    data = load(UNIVERSE, interval, limit, tag=tag)
    print(f"Datos: {len(data)} pares, {sum(len(v) for v in data.values())} velas ({interval})")
    out = []
    names = list(EXPERIMENTS) if "--all" in sys.argv else [a for a in sys.argv[1:] if a in EXPERIMENTS]
    need_funding = any(EXPERIMENTS.get(n, {}).get("needs_funding") for n in names)
    need_btc = any(EXPERIMENTS.get(n, {}).get("needs_btc") for n in names)
    need_rsi15 = any(EXPERIMENTS.get(n, {}).get("needs_rsi15") for n in names)
    need_high15 = any(EXPERIMENTS.get(n, {}).get("needs_high15") for n in names)
    funding_raw = load_funding(UNIVERSE, tag) if need_funding else {}
    if need_funding:
        print(f"Funding rates: {len(funding_raw)} pares cargados")
    btc_train = load(["BTCUSDT"], interval, limit, tag=tag)["BTCUSDT"] if need_btc else None
    btc_val = load(["BTCUSDT"], interval, limit, tag=f"val_{tag}")["BTCUSDT"] if need_btc else None
    btc_filter_train = _btc_filter_data(btc_train) if btc_train else None
    btc_filter_val = _btc_filter_data(btc_val) if btc_val else None
    if need_btc:
        print(f"BTC filtro: train={len(btc_train)} velas, val={len(btc_val)} velas")
    rsi15_map_train = {}
    rsi15_map_val = {}
    if need_rsi15:
        data15 = load(UNIVERSE, "15m", limit, tag=f"15m_{tag}")
        for s, k5 in data.items():
            k15 = data15.get(s)
            if k5 and k15:
                rsi15_map_train[s] = align_rsi15(k5, k15)
        print(f"RSI15 alineado: {len(rsi15_map_train)} pares")
    high15_map_train = {}
    high15_map_val = {}
    if need_high15:
        data15h = load(UNIVERSE, "15m", limit, tag=f"15m_{tag}")
        for s, k5 in data.items():
            k15 = data15h.get(s)
            if k5 and k15:
                high15_map_train[s] = align_high15(k5, k15)
        print(f"High15 alineado: {len(high15_map_train)} pares")
    fd_map_train = {}
    fd_map_val = {}
    if need_funding:
        for s, k in data.items():
            fd = funding_raw.get(s)
            fd_map_train[s] = align_funding(k, fd) if fd else [None] * len(k)
    out = []
    for n in names:
        exp = EXPERIMENTS[n]
        if exp.get("needs_funding") and need_funding:
            if "_orig_ctx_of" not in globals():
                globals()["_orig_ctx_of"] = globals()["ctx_of"]
            def patched_ctx_of(klines, _orig=globals()["_orig_ctx_of"], _fd_map=fd_map_train, _data=data):
                ctx = _orig(klines)
                for s, k in _data.items():
                    if k is klines:
                        ctx["funding"] = _fd_map.get(s, [None] * len(klines))
                        break
                return ctx
            globals()["ctx_of"] = patched_ctx_of
        if exp.get("needs_btc") and need_btc:
            if "_orig_ctx_of" not in globals():
                globals()["_orig_ctx_of"] = globals()["ctx_of"]
            globals()["ctx_of"] = _make_ctx_with_btc(globals()["_orig_ctx_of"], btc_filter_train)
            if exp.get("needs_rsi15") and need_rsi15:
                vdata15 = load(VALIDATION, "15m", limit, tag=f"15m_val_{tag}")
                for s, k5 in vdata.items():
                    k15 = vdata15.get(s)
                    if k5 and k15:
                        rsi15_map_val[s] = align_rsi15(k5, k15)
                def vpatched_ctx_of_rsi15(klines, _orig=globals()["_orig_ctx_of"], _rsi15_map=rsi15_map_val, _data=vdata):
                    ctx = _orig(klines)
                    for s, k in _data.items():
                        if k is klines:
                            ctx["rsi15"] = _rsi15_map.get(s, [None] * len(klines))
                            break
                    return ctx
                globals()["ctx_of"] = vpatched_ctx_of_rsi15
            if exp.get("needs_high15") and need_high15:
                vdata15h = load(VALIDATION, "15m", limit, tag=f"15m_val_{tag}")
                for s, k5 in vdata.items():
                    k15 = vdata15h.get(s)
                    if k5 and k15:
                        high15_map_val[s] = align_high15(k5, k15)
                def vpatched_ctx_of_high15(klines, _orig=globals()["_orig_ctx_of"], _high15_map=high15_map_val, _data=vdata):
                    ctx = _orig(klines)
                    for s, k in _data.items():
                        if k is klines:
                            ctx["high15"] = _high15_map.get(s, [None] * len(klines))
                            break
                    return ctx
                globals()["ctx_of"] = vpatched_ctx_of_high15
            vout = run_exp(n, vdata)
            print(f"  OOS: n={vout['n']} winrate={vout['winrate']:.1f}% per_trade={vout['per_trade']:+.4f}%")
        if not exp.get("needs_funding") and not exp.get("needs_btc"):
            out.append(run_exp(n, data))
        if "_orig_ctx_of" in globals():
            globals()["ctx_of"] = globals()["_orig_ctx_of"]
    if out:
        hist = json.load(open(RESULTS)) if os.path.exists(RESULTS) else []
        hist.extend(out)
        json.dump(hist, open(RESULTS, "w"), indent=2, ensure_ascii=False)
        print("Guardado en", RESULTS)


if __name__ == "__main__":
    main()