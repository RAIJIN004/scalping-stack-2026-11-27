#!/usr/bin/env python
"""Does the FIRST HOUR after a crypto news headline carry volume/momentum?

Part 1 - BTC headlines: baseline hourly volume vs the hour after each headline,
        split into direction of the news.
Part 2 - BTC's own volume profile in the window where the headlines landed
        (18:45-22:15 UTC), to see whether volume came in the first hour or later.
"""
import json
import statistics
import sys
import urllib.request
from datetime import datetime, timezone

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "Chrome/131.0 Safari/537.36")

sys.path.insert(0, r"C:\Users\jhonv\AppData\Local\hermes\skills\trading-reactivation-protocol\scripts")
import lc_sentiment as lc


def parse_ts(v):
    if isinstance(v, (int, float)) and v > 1e11:
        return float(v)
    if isinstance(v, (int, float)) and v > 1e9:
        return float(v) * 1000.0
    if isinstance(v, str):
        try:
            return datetime.fromisoformat(v.replace("Z", "+00:00")).timestamp() * 1000.0
        except Exception:
            return 0.0
    return 0.0


def hm(ms):
    return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc).strftime("%m-%d %H:%M")


token = lc.get_token()
j = lc.api(f"topic/{lc.SLUGS['BTC']}/news/v1", token)
items = j.get("data", []) or []
news = []
for x in items:
    s = x.get("post_sentiment")
    if s is None:
        continue
    ts = parse_ts(x.get("post_created", 0))
    if ts <= 0:
        continue
    news.append({
        "ts": ts,
        "sent": float(s),
        "inter": x.get("interactions_24h", 0),
        "title": (x.get("post_title") or "")[:58],
    })
news.sort(key=lambda n: n["ts"])

lo = min(n["ts"] for n in news) - 20 * 3600 * 1000
hi = max(n["ts"] for n in news) + 12 * 3600 * 1000
u = (f"https://fapi.binance.com/fapi/v1/klines"
     f"?symbol=BTCUSDT&interval=1h&limit=200&startTime={int(lo)}&endTime={int(hi)}")
req = urllib.request.Request(u, headers={"User-Agent": UA})
with urllib.request.urlopen(req, timeout=30) as r:
    K = json.load(r)

print("=" * 100)
print("PARTE 1: volumen 1h ANTES vs 1h DESPUES de cada noticia BTC")
print("=" * 100)
print(f"{'fecha':<12} {'sent':>5} {'inter':>6} {'vol base':>9} {'vol +1h':>9} "
      f"{'x':>5} {'mov+1h':>8}  titulo")
rows = []
for n in news:
    idx = None
    for i, k in enumerate(K):
        if k[0] <= n["ts"] < k[0] + 3600 * 1000:
            idx = i
            break
    if idx is None:
        continue
    base = statistics.mean(float(k[5]) for k in K[max(0, idx - 8):idx]) if idx >= 8 else float(K[idx][5])
    nxt = K[idx + 1] if idx + 1 < len(K) else None
    if nxt is None:
        continue
    nv = float(nxt[5])
    o, c = float(nxt[1]), float(nxt[4])
    mv = 100 * (c - o) / o
    mult = nv / base if base > 0 else 0.0
    rows.append((n, base, nv, mult, mv))
    print(f"{hm(n['ts']):<12} {n['sent']:>5.2f} {n['inter']:>6,} {base:>9.0f} {nv:>9.0f} "
          f"{mult:>5.2f} {mv:>+8.2f}%  {n['title'][:38]}")

if rows:
    print("")
    alc = [r for r in rows if r[0]["sent"] >= 3.25]
    baj = [r for r in rows if r[0]["sent"] <= 2.75]
    neu = [r for r in rows if 2.75 < r[0]["sent"] < 3.25]
    for label, grp in (("ALCISTAS", alc), ("NEUTRAL", neu), ("BAJISTAS", baj)):
        if grp:
            print(f"  {label:<10} n={len(grp)}  mult de volumen media={statistics.mean(g[3] for g in grp):.2f}x  "
                  f"mov +1h medio={statistics.mean(g[4] for g in grp):+.3f}%")

print("")
print("=" * 100)
print("PARTE 2: perfil de volumen en la ventana 18:45-22:15 UTC (donde cayeron las noticias)")
print("=" * 100)
seg = [k for k in K if datetime(2026, 10, 19, 17, 0, tzinfo=timezone.utc).timestamp() * 1000 <= k[0]
       <= datetime(2026, 10, 20, 12, 0, tzinfo=timezone.utc).timestamp() * 1000]
for k in seg:
    o, c = float(k[1]), float(k[4])
    marks = [f"N{s['sent']:.2f}/i{s['inter']}" for s in news if abs(s["ts"] - k[0]) < 3600 * 1000]
    tag = ("   " + " | ".join(marks)) if marks else ""
    print(f"  {hm(k[0])}  {o:>9.2f} -> {c:>9.2f} ({100*(c-o)/o:+.2f}%)  vol {float(k[5]):>6.0f}k{tag}")

if seg:
    vols = [float(k[5]) for k in seg]
    print("")
    print(f"  volumen medio en la ventana = {statistics.mean(vols):.0f}k")
    print(f"  volumen maximo              = {max(vols):.0f}k  (en {hm(seg[vols.index(max(vols))][0])})")
    first4 = vols[:5]
    print(f"  promedio PRIMERAS 5 velas   = {statistics.mean(first4):.0f}k")
    print(f"  promedio ULTIMAS 5 velas    = {statistics.mean(vols[-5:]):.0f}k")
