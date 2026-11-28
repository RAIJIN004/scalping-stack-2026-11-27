#!/usr/bin/env python
"""Did the BTC headlines move the price? Hourly + intra-hour (15m) resolution.

The 4 headlines landed inside 5 hours, so hourly bars alone can't separate
them. This adds: position within the hour, and the 15m bars around each
publication, so we can see the reaction in the hour AFTER each news item.
"""
import json
import sys
import urllib.request
from datetime import datetime, timezone

sys.path.insert(0, r"C:\Users\jhonv\AppData\Local\hermes\skills\trading-reactivation-protocol\scripts")
import lc_sentiment as lc

UA = lc.UA
token = lc.get_token()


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


def hm(ms, fmt="%m-%d %H:%M"):
    return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc).strftime(fmt)


j = lc.api(f"topic/{lc.SLUGS['BTC']}/news/v1", token)
items = j.get("data", []) or []
news = []
for x in items:
    s = x.get("post_sentiment")
    if s is None:
        continue
    ts = parse_ts(x.get("post_created", 0))
    news.append({
        "ts": ts,
        "sent": float(s),
        "inter": x.get("interactions_24h", 0),
        "title": (x.get("post_title") or "")[:56],
    })
news.sort(key=lambda n: n["ts"])

if not news:
    sys.exit(0)

lo = min(n["ts"] for n in news) - 3600 * 1000
hi = max(n["ts"] for n in news) + 6 * 3600 * 1000

u = (f"https://fapi.binance.com/fapi/v1/klines"
     f"?symbol=BTCUSDT&interval=1h&limit=30"
     f"&startTime={int(lo)}&endTime={int(hi)}")
req = urllib.request.Request(u, headers={"User-Agent": UA})
with urllib.request.urlopen(req, timeout=20) as r:
    K1H = json.load(r)

u = (f"https://fapi.binance.com/fapi/v1/klines"
     f"?symbol=BTCUSDT&interval=15m&limit=60"
     f"&startTime={int(lo)}&endTime={int(hi)}")
req = urllib.request.Request(u, headers={"User-Agent": UA})
with urllib.request.urlopen(req, timeout=20) as r:
    K15 = json.load(r)


def k1h_containing(t):
    for k in K1H:
        if k[0] <= t < k[0] + 3600 * 1000:
            return k
    return None


print("=" * 104)
print("PANORAMA HOURLY (velas 1h, volumen en miles de contratos)")
print("=" * 104)
for k in K1H:
    o, c = float(k[1]), float(k[4])
    t = k[0]
    bar_news = [n for n in news if t <= n["ts"] < t + 3600 * 1000]
    mark = ""
    if bar_news:
        mark = "   " + " | ".join(f"NEWS sent={n['sent']:.2f} inter={n['inter']:,}" for n in bar_news)
    print(f"  {hm(t)}  {o:>9.2f} -> {c:>9.2f}  ({100*(c-o)/o:+.2f}%)  vol {float(k[5]):>5.0f}k"
          f"  H={float(k[2]):>9.2f} L={float(k[3]):>9.2f}{mark}")

print("")
print("=" * 104)
print("REACCION POR NOTICIA (velas 15m desde la publicacion)")
print("=" * 104)
for n in news:
    t = n["ts"]
    pos = "principio" if (t % 3600000) < 1800000 else "final"
    print("")
    print(f"--- {hm(t)} UTC ({pos} de la hora) | sent={n['sent']:.2f} | inter={n['inter']:,}")
    print(f"    {n['title']}")
    seg = [k for k in K15 if t - 3600000 <= k[0] <= t + 3 * 3600000]
    for k in seg:
        o, c = float(k[1]), float(k[4])
        off = (k[0] - t) // 60000
        tag = "  <== NOTICIA" if abs(off) < 15 else ""
        print(f"      {off:>+4}min {hm(k[0])}  {o:>9.2f} -> {c:>9.2f} ({100*(c-o)/o:+.2f}%)  vol {float(k[5]):>6.0f}k{tag}")

print("")
print("=" * 104)
print("TABLA: noticia -> lo que hizo el precio")
print("=" * 104)
print(f"{'fecha':<12} {'sent':>5} {'inter':>7} {'h+1':>7} {'h+2':>7} {'h+3':>7} {'max|h1-3':>9}  titulo")
for n in news:
    k = k1h_containing(n["ts"])
    if k is None:
        continue
    i = K1H.index(k)
    after = K1H[i:i + 3]
    pcts = []
    for a in after:
        o, c = float(a[1]), float(a[4])
        pcts.append(100 * (c - o) / o)
    mx = max(pcts, key=abs) if pcts else 0
    print(f"{hm(n['ts']):<12} {n['sent']:>5.2f} {n['inter']:>7,} "
          f"{pcts[0] if len(pcts)>0 else 0:>+7.2f} {pcts[1] if len(pcts)>1 else 0:>+7.2f} "
          f"{pcts[2] if len(pcts)>2 else 0:>+7.2f} {mx:>+9.2f}  {n['title'][:40]}")
