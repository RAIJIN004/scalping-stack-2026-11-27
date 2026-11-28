#!/usr/bin/env python
"""Does BTC react to stablecoin news? (SERPIENTE: USDT = head, BTC = tail)

cryptocurrency.cv's free tier caps at 3 articles/page (2941 total -> unusable),
so we take dated stablecoin headlines from cointelegraph + theblock RSS feeds
(which carry pubDate) and measure the BTC price path around each publication.
"""
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "Chrome/131.0 Safari/537.36")

sys.path.insert(0, r"C:\Users\jhonv\AppData\Local\hermes\skills\trading-reactivation-protocol\scripts")
import lc_sentiment as lc

FEEDS = [
    "https://cointelegraph.com/rss",
    "https://www.theblock.co/rss.xml",
    "https://www.coindesk.com/arc/outboundfeeds/rss/",
]
KW = ["stablecoin", "tether", "usdt", "usdc", "circle", "visa", "mastercard",
      "jpmorgan", "blackrock", "genius act", "treasury", "binance", "coinbase"]


def hm(ms):
    return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc).strftime("%m-%d %H:%M")


def fetch_rss(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read()
    root = ET.fromstring(raw)
    out = []
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        desc = (item.findtext("description") or "")
        desc = re.sub(r"<[^>]+>", "", desc).strip()
        pub = item.findtext("pubDate") or ""
        ts = 0.0
        if pub:
            try:
                dt = datetime.strptime(pub, "%a, %d %b %Y %H:%M:%S %z")
                ts = dt.timestamp() * 1000.0
            except Exception:
                ts = 0.0
        out.append((title, desc, ts))
    return out


rows = []
seen = set()
for f in FEEDS:
    try:
        for title, desc, ts in fetch_rss(f):
            if not title or title in seen:
                continue
            blob = (title + " " + desc).lower()
            if not any(k in blob for k in KW):
                continue
            if ts <= 0:
                continue
            seen.add(title)
            text = f"{title}. {desc}"
            rows.append({
                "ts": ts,
                "sent": lc._sentiment_score(text),
                "title": title[:64],
                "source": f.split("/")[2],
            })
    except Exception as e:
        print(f"  feed {f}: {e}")

rows.sort(key=lambda x: x["ts"])
print(f"noticias de stablecoin con fecha: {len(rows)}")
if not rows:
    print("nada")
    sys.exit(0)
print(f"rango: {hm(rows[0]['ts'])} -> {hm(rows[-1]['ts'])} UTC")
print("=" * 104)

lo = rows[0]["ts"] - 2 * 3600 * 1000
hi = rows[-1]["ts"] + 6 * 3600 * 1000
u = (f"https://fapi.binance.com/fapi/v1/klines"
     f"?symbol=BTCUSDT&interval=1h&limit=300&startTime={int(lo)}&endTime={int(hi)}")
req = urllib.request.Request(u, headers={"User-Agent": UA})
with urllib.request.urlopen(req, timeout=30) as r:
    K1H = json.load(r)

print("")
print("BTC DESPUES DE CADA NOTICIA DE STABLECOIN")
print("=" * 104)
print(f"{'fecha':<12} {'sent':>5} {'+1h':>7} {'+2h':>7} {'+3h':>7} {'max3h':>7} {'volX':>5}  titulo")
results = []
for r in rows:
    t = r["ts"]
    idx = None
    for i, k in enumerate(K1H):
        if k[0] <= t < k[0] + 3600 * 1000:
            idx = i
            break
    if idx is None:
        continue
    after = K1H[idx:idx + 3]
    pcts = [100 * (float(a[4]) - float(a[1])) / float(a[1]) for a in after]
    base = (sum(float(k[5]) for k in K1H[max(0, idx - 8):idx]) / 8.0) if idx >= 8 else float(K1H[idx][5])
    seg = K1H[idx:idx + 6]
    spike = max((float(k[5]) / base) for k in seg) if base > 0 else 0.0
    mx = max(pcts, key=abs) if pcts else 0.0
    results.append((r, pcts, spike, mx))
    print(f"{hm(t):<12} {r['sent']:>5.2f} "
          f"{pcts[0] if len(pcts) > 0 else 0:>+7.2f} {pcts[1] if len(pcts) > 1 else 0:>+7.2f} "
          f"{pcts[2] if len(pcts) > 2 else 0:>+7.2f} {mx:>+7.2f} {spike:>5.1f}  {r['title'][:36]}")

print("")
print("=" * 104)
print("AGREGADO")
print("=" * 104)
tot = hit = 0
for r, pcts, spike, mx in results:
    if not pcts:
        continue
    d = "ALC" if r["sent"] >= 3.25 else "BAJ" if r["sent"] <= 2.75 else "NEU"
    exp = 1 if d == "ALC" else -1 if d == "BAJ" else 0
    got = 1 if mx > 0.05 else -1 if mx < -0.05 else 0
    tot += 1
    if exp != 0 and exp == got:
        hit += 1
print(f"  direccion coincidente con el precio: {hit}/{tot} ({100.0*hit/tot if tot else 0:.0f}%)")
movs = [abs(mx) for _, _, _, mx in results]
print(f"  |max3h| medio = {sum(movs)/len(movs):.3f}%" if movs else "")
sp = [s for _, _, s, _ in results]
print(f"  spike de volumen medio = {sum(sp)/len(sp):.2f}x" if sp else "")
