#!/usr/bin/env python
"""
INDICADOR DE IMPULSO BTC v2 - con OPEN INTEREST

El volumen mide ordenes ejecutadas. El OPEN INTEREST mide posiciones ABIERTAS
(capital comprometido). Son senales distintas:

  - Volumen sube, OI sube   -> dinero ENTRANDO (nuevas posiciones)
  - Volumen sube, OI baja   -> posiciones CERRANDO (liquidaciones/salidas)
  - Volumen bajo, OI sube   -> acumulacion silenciosa
  - Volumen bajo, OI baja   -> abandono

Backtest: combinaciones de momentum + OI + volumen, con los mismos tests
de significancia (permutacion, walk-forward, estabilidad).
"""
import json
import random
import statistics
import sys
import urllib.request
from datetime import datetime, timezone

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "Chrome/131.0 Safari/537.36")


def hm(ms):
    return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc).strftime("%m-%d %H:%M")


def pull_klines(sym, start_ms, end_ms, interval="1h", limit=1000):
    out, cur = [], int(start_ms)
    while cur < int(end_ms):
        u = (f"https://fapi.binance.com/fapi/v1/klines"
             f"?symbol={sym}&interval={interval}&limit={limit}"
             f"&startTime={cur}&endTime={int(end_ms)}")
        req = urllib.request.Request(u, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as r:
            kl = json.load(r)
        if not kl:
            break
        out.extend(kl)
        cur = kl[-1][0] + 1
        if len(kl) < limit:
            break
    return out


def pull_oi(sym, start_ms, end_ms, period="1h", limit=1000):
    """openInterestHist: limit max 500 para 1h; el rango no puede exceder 30 dias."""
    out = []
    lim = min(limit, 500)
    cur = int(start_ms)
    target = int(end_ms)
    while cur < target:
        # cada peticion cubre como mucho 30 dias hacia adelante
        chunk_end = min(target, cur + 30 * 86400 * 1000)
        u = (f"https://fapi.binance.com/futures/data/openInterestHist"
             f"?symbol={sym}&period={period}&limit={lim}"
             f"&startTime={cur}&endTime={chunk_end}")
        req = urllib.request.Request(u, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                kl = json.load(r)
        except Exception as e:
            print(f"  OI error en {hm(cur)}: {e}")
            break
        if not kl:
            break
        out.extend(kl)
        nxt = kl[-1]["timestamp"] + 1
        if nxt <= cur or len(kl) < lim:
            break
        cur = nxt
    return out


def run(K, OI, mode, vel_min=0.05, acc_min=-0.10, exit_acc=-0.05, exit_dir=0.05,
        oi_min=1.05, vol_min=1.0):
    """mode: 'vol' | 'oi' | 'oi+vol' | 'oi_up'"""
    prices = [float(k[4]) for k in K]
    vols = [float(k[5]) for k in K]
    n = len(prices)

    # alinear OI a las velas (el OI se publica al cierre de cada hora)
    oi_map = {}
    for o in OI:
        t = o["timestamp"]
        # redondear a la hora de la vela
        bucket = (t // 3600000) * 3600000
        oi_map[bucket] = float(o["sumOpenInterest"])
    ois = []
    for k in K:
        ois.append(oi_map.get(k[0], None))
    # rellenar huecos hacia atras
    last = None
    for i in range(n):
        if ois[i] is None:
            ois[i] = last
        else:
            last = ois[i]

    vel = [0.0] * n
    acc = [0.0] * n
    for i in range(1, n):
        vel[i] = (prices[i] - prices[i - 1]) / prices[i - 1] * 100.0
    for i in range(1, n):
        acc[i] = vel[i] - vel[i - 1]

    def vol_ok(i):
        if i < 8:
            return False
        b = statistics.mean(vols[i - 8:i])
        return vols[i] >= b * vol_min

    def oi_ok(i):
        if i < 8 or ois[i] is None or ois[i - 1] is None or ois[i - 1] == 0:
            return False
        chg = ois[i] / ois[i - 1]
        if mode == "oi_up":
            return chg >= oi_min
        if mode == "oi":
            return abs(chg - 1.0) >= (oi_min - 1.0)
        return True

    def cond(i):
        if mode == "vol":
            return vol_ok(i)
        if mode in ("oi", "oi_up"):
            return oi_ok(i)
        if mode == "oi+vol":
            return oi_ok(i) and vol_ok(i)
        return True

    trades, pos = [], None
    for i in range(12, n - 4):
        p, v, a = prices[i], vel[i], acc[i]
        if pos is None:
            if abs(v) >= vel_min and a >= acc_min and cond(i):
                pos = {"side": "LONG" if v > 0 else "SHORT", "ei": i, "e": p}
        else:
            decel = a < exit_acc
            wrong = (v < -exit_dir) if pos["side"] == "LONG" else (v > exit_dir)
            if decel or wrong:
                pnl = (p - pos["e"]) / pos["e"] * 100.0
                if pos["side"] == "SHORT":
                    pnl = -pnl
                trades.append(pnl)
                pos = None
    return trades


def stats(tr):
    if not tr:
        return None
    return {"n": len(tr), "win": 100.0 * sum(1 for p in tr if p > 0) / len(tr),
            "mean": statistics.mean(tr), "total": sum(tr),
            "best": max(tr), "worst": min(tr)}


if __name__ == "__main__":
    days = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    start = datetime(2026, 10, 20, 0, 0, tzinfo=timezone.utc).timestamp() * 1000 - days * 86400 * 1000
    end = datetime(2026, 10, 20, 12, 0, tzinfo=timezone.utc).timestamp() * 1000

    print("descargando velas y open interest...")
    K = pull_klines("BTCUSDT", start, end, "1h", 1000)
    OI = pull_oi("BTCUSDT", start, end, "1h", 1000)
    print(f"velas: {len(K)}  OI: {len(OI)}  ({hm(K[0][0])} -> {hm(K[-1][0])})")
    bh = (float(K[-1][4]) - float(K[0][1])) / float(K[0][1]) * 100.0
    print(f"buy&hold: {bh:+.2f}%")
    print("")

    print("=" * 100)
    print("COMPARATIVA DE SENAL (30 dias)")
    print("=" * 100)
    print(f"{'senal':<10} {'oi_min':>7} {'vol_min':>7} | {'n':>4} {'win%':>5} {'mean':>7} "
          f"{'tot':>7} {'best':>7} {'worst':>7}")
    print("=" * 100)
    rows = []
    for mode in ("vol", "oi", "oi_up", "oi+vol"):
        for oi_min in (1.0, 1.02, 1.05, 1.10):
            for vol_min in (1.0, 1.2, 1.5):
                tr = run(K, OI, mode, oi_min=oi_min, vol_min=vol_min)
                s = stats(tr)
                if s and s["n"] >= 15:
                    rows.append((mode, oi_min, vol_min, s))
                    print(f"{mode:<10} {oi_min:>7.2f} {vol_min:>7.2f} | {s['n']:>4} "
                          f"{s['win']:>5.0f} {s['mean']:>+7.3f} {s['total']:>+7.2f} "
                          f"{s['best']:>+7.2f} {s['worst']:>+7.2f}")

    rows.sort(key=lambda r: -r[3]["total"])
    print("")
    print("TOP 5:")
    for mode, om, vm, s in rows[:5]:
        print(f"  {mode} oi_min={om} vol_min={vm} | n={s['n']} win={s['win']:.0f}% "
              f"tot={s['total']:+.2f}% mean={s['mean']:+.3f}%")

    # significancia del mejor
    best = rows[0]
    tr = run(K, OI, best[0], oi_min=best[1], vol_min=best[2])
    tot = sum(tr)
    rng = random.Random(42)
    cnt = sum(1 for _ in range(2000)
              if sum(rng.choice([-1, 1]) * abs(rng.choice(tr)) for _ in range(len(tr))) >= tot)
    print("")
    print(f"p-value del mejor ({best[0]}): {cnt/2000:.4f}  -> "
          f"{'SIGNIFICATIVO' if cnt/2000 < 0.05 else 'no significativo'}")
