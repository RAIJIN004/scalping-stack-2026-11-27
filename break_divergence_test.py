#!/usr/bin/env python
"""Does a BTC move follow a KEY-LEVEL BREAK, and is it preceded by
price/volume DIVERGENCE?

For every hourly bar in a window:
  - key level = highest high of the previous 24 bars (resistance)
               and lowest low of the previous 24 bars (support)
  - a BREAK = close crossing that level
  - after a break, measure the next 1/3/6 bars: direction, magnitude, volume

Also, for each bar, compute a divergence flag:
  - price flat (|move| < 0.15%) while volume rises vs the 8-bar baseline
    = accumulation/distribution setup
"""
import json
import statistics
import urllib.request
from datetime import datetime, timezone

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "Chrome/131.0 Safari/537.36")


def hm(ms):
    return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc).strftime("%m-%d %H:%M")


def pull(sym, start_ms, end_ms, interval="1h", limit=500):
    u = (f"https://fapi.binance.com/fapi/v1/klines"
         f"?symbol={sym}&interval={interval}&limit={limit}"
         f"&startTime={int(start_ms)}&endTime={int(end_ms)}")
    req = urllib.request.Request(u, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


# window: 10-16 -> 10-20
START = datetime(2026, 10, 16, 0, 0, tzinfo=timezone.utc).timestamp() * 1000
END = datetime(2026, 10, 20, 12, 0, tzinfo=timezone.utc).timestamp() * 1000

K = pull("BTCUSDT", START, END, "1h", 500)
print(f"velas 1h: {len(K)}  ({hm(K[0][0])} -> {hm(K[-1][0])})")

LOOKBACK = 24
AHEAD = [1, 3, 6]

breaks = []
for i in range(LOOKBACK, len(K) - max(AHEAD)):
    prev = K[i - LOOKBACK:i]
    hi = max(float(k[2]) for k in prev)
    lo = min(float(k[3]) for k in prev)
    o, h, l, c = float(K[i][1]), float(K[i][2]), float(K[i][3]), float(K[i][4])
    v = float(K[i][5])
    base = statistics.mean(float(k[5]) for k in prev[-8:])
    vmult = v / base if base > 0 else 0.0

    kind = None
    if c > hi:
        kind = "UP"
    elif c < lo:
        kind = "DOWN"
    if not kind:
        continue

    # divergence in the 4 bars BEFORE the break: price flat, volume rising
    pre = K[i - 4:i]
    pre_moves = [100 * (float(k[4]) - float(k[1])) / float(k[1]) for k in pre]
    pre_vols = [float(k[5]) for k in pre]
    flat = statistics.mean(abs(m) for m in pre_moves) < 0.15
    vol_rising = pre_vols[-1] > statistics.mean(pre_vols[:-1]) * 1.15 if len(pre_vols) > 1 else False
    div = "DIVERG" if (flat and vol_rising) else ""

    after = {}
    for a in AHEAD:
        if i + a < len(K):
            ao, ac = float(K[i + a][1]), float(K[i + a][4])
            after[a] = 100 * (ac - ao) / ao
        else:
            after[a] = None

    breaks.append({
        "i": i, "t": K[i][0], "kind": kind, "close": c, "level": hi if kind == "UP" else lo,
        "vmult": vmult, "div": div, "after": after,
        "pre_flat": flat, "pre_vol_rising": vol_rising,
    })

print(f"rupturas detectadas: {len(breaks)}")
print("")
print("=" * 112)
print("RUPTURAS DE NIVEL CLAVE (max/min de 24h)")
print("=" * 112)
print(f"{'fecha':<12} {'dir':<5} {'close':>9} {'nivel':>9} {'volX':>5} {'div':<7} "
      f"{'+1h':>7} {'+3h':>7} {'+6h':>7}")
for b in breaks:
    a = b["after"]
    print(f"{hm(b['t']):<12} {b['kind']:<5} {b['close']:>9.2f} {b['level']:>9.2f} "
          f"{b['vmult']:>5.2f} {b['div']:<7} "
          f"{a[1]:>+7.2f} {a[3]:>+7.2f} {a[6]:>+7.2f}")

# ---- aggregate: does the break direction hold? ----
print("")
print("=" * 112)
print("AGREGADO: ¿la ruptura se sostiene?")
print("=" * 112)
for a in AHEAD:
    ups = [b for b in breaks if b["kind"] == "UP" and b["after"][a] is not None]
    downs = [b for b in breaks if b["kind"] == "DOWN" and b["after"][a] is not None]
    if ups:
        print(f"  +{a}h tras ruptura UP   (n={len(ups):>3})  medio={statistics.mean(b['after'][a] for b in ups):+.3f}%")
    if downs:
        print(f"  +{a}h tras ruptura DOWN (n={len(downs):>3})  medio={statistics.mean(b['after'][a] for b in downs):+.3f}%")

# ---- divergence: does flat-price + rising-volume precede moves? ----
print("")
print("=" * 112)
print("DIVERGENCIA: precio plano + volumen creciente en las 4 velas previas")
print("=" * 112)
div_bars = []
for i in range(12, len(K) - 6):
    pre = K[i - 4:i]
    moves = [100 * (float(k[4]) - float(k[1])) / float(k[1]) for k in pre]
    vols = [float(k[5]) for k in pre]
    flat = statistics.mean(abs(m) for m in moves) < 0.15
    rising = vols[-1] > statistics.mean(vols[:-1]) * 1.15
    if flat and rising:
        fwd = 100 * (float(K[i + 6][4]) - float(K[i][1])) / float(K[i][1])
        fwd3 = 100 * (float(K[i + 3][4]) - float(K[i][1])) / float(K[i][1])
        div_bars.append((K[i][0], fwd3, fwd))

print(f"barras con divergencia: {len(div_bars)}")
if div_bars:
    f3 = [d[1] for d in div_bars]
    f6 = [d[2] for d in div_bars]
    print(f"  movimiento +3h medio = {statistics.mean(f3):+.3f}%")
    print(f"  movimiento +6h medio = {statistics.mean(f6):+.3f}%")
    print("")
    for t, a3, a6 in div_bars[:14]:
        print(f"    {hm(t)}  +3h={a3:+.2f}%  +6h={a6:+.2f}%")

# baseline: all bars
allf = [100 * (float(K[i + 6][4]) - float(K[i][1])) / float(K[i][1])
        for i in range(12, len(K) - 6)]
print("")
print(f"  BASELINE (todas las barras) +6h medio = {statistics.mean(allf):+.3f}%")
