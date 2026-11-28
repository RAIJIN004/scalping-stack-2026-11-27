#!/usr/bin/env python
"""
BACKTEST v2 del indicador de impulso BTC - mas datos y variantes.

Variante A: momentum + volumen creciente (la original)
Variante B: momentum solo (sin requisito de volumen creciente)
Variante C: momentum + volumen por encima del promedio (mas laxo)
Variante D: momentum + aceleracion positiva fuerte (salto al tren)

Para cada una: n trades, win rate, pnl medio, pnl total, y comparacion
contra buy&hold. Periodo: 30 dias de velas 1h.
"""
import json
import statistics
import sys
import urllib.request
from datetime import datetime, timezone

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "Chrome/131.0 Safari/537.36")


def hm(ms):
    return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc).strftime("%m-%d %H:%M")


def pull(sym, start_ms, end_ms, interval="1h", limit=1000):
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


def run(K, vel_min, acc_min, vol_mode, vol_min, exit_acc, exit_dir, max_bars=None):
    """vol_mode: 'rising' | 'above' | 'none'"""
    prices = [float(k[4]) for k in K]
    vols = [float(k[5]) for k in K]
    n = len(prices)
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
        if vol_mode == "none":
            return True
        if vol_mode == "above":
            return vols[i] >= b * vol_min
        seg = vols[max(0, i - 2):i + 1]
        return all(seg[k] > seg[k - 1] for k in range(1, len(seg)))

    trades, pos = [], None
    for i in range(12, n - 4):
        p, v, a = prices[i], vel[i], acc[i]
        if pos is None:
            if abs(v) >= vel_min and a >= acc_min and vol_ok(i):
                pos = {"side": "LONG" if v > 0 else "SHORT", "ei": i, "e": p, "et": K[i][0]}
        else:
            decel = a < exit_acc
            wrong = (v < -exit_dir) if pos["side"] == "LONG" else (v > exit_dir)
            timeout = max_bars is not None and (i - pos["ei"]) >= max_bars
            if decel or wrong or timeout:
                pnl = (p - pos["e"]) / pos["e"] * 100.0
                if pos["side"] == "SHORT":
                    pnl = -pnl
                trades.append({"side": pos["side"], "pnl": pnl, "bars": i - pos["ei"],
                               "et": pos["et"], "xt": K[i][0]})
                pos = None
    if pos:
        p = prices[-1]
        pnl = (p - pos["e"]) / pos["e"] * 100.0
        if pos["side"] == "SHORT":
            pnl = -pnl
        trades.append({"side": pos["side"], "pnl": pnl, "bars": n - 1 - pos["ei"],
                       "et": pos["et"], "xt": K[-1][0], "open": True})
    return trades


def stats(trades):
    closed = [t for t in trades if not t.get("open")]
    if not closed:
        return None
    pnls = [t["pnl"] for t in closed]
    return {"n": len(closed), "win": 100.0 * sum(1 for p in pnls if p > 0) / len(closed),
            "mean": statistics.mean(pnls), "total": sum(pnls),
            "bars": statistics.mean(t["bars"] for t in closed),
            "best": max(pnls), "worst": min(pnls)}


if __name__ == "__main__":
    days = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    start = datetime(2026, 10, 20, 0, 0, tzinfo=timezone.utc).timestamp() * 1000 - days * 86400 * 1000
    end = datetime(2026, 10, 20, 12, 0, tzinfo=timezone.utc).timestamp() * 1000
    K = pull("BTCUSDT", start, end, "1h", 1000)
    print(f"velas 1h: {len(K)}  ({hm(K[0][0])} -> {hm(K[-1][0])})")
    bh = (float(K[-1][4]) - float(K[0][1])) / float(K[0][1]) * 100.0
    print(f"buy&hold: {bh:+.2f}%")
    print("=" * 112)

    print(f"{'variant':<8} {'vel':>5} {'acc':>6} {'vol':>5} {'exA':>6} {'exD':>6} {'max':>4} | "
          f"{'n':>4} {'win%':>5} {'mean':>7} {'tot':>7} {'bars':>5} {'best':>7} {'worst':>7}")
    print("=" * 112)
    best = []
    for mode in ("none", "above", "rising"):
        for vel_min in (0.05, 0.10, 0.20, 0.30):
            for acc_min in (-0.10, 0.0, 0.10):
                for vol_min in (1.0, 1.2, 1.5):
                    for exit_acc in (-0.05, -0.15):
                        for exit_dir in (0.05, 0.15):
                            for mb in (None, 6, 12):
                                tr = run(K, vel_min, acc_min, mode, vol_min, exit_acc, exit_dir, mb)
                                s = stats(tr)
                                if s and s["n"] >= 15:
                                    best.append((mode, vel_min, acc_min, vol_min, exit_acc, exit_dir, mb, s))
    best.sort(key=lambda r: -r[7]["total"])
    for r in best[:25]:
        m, v, a, vo, ea, ed, mb, s = r
        print(f"{m:<8} {v:>5.2f} {a:>+6.2f} {vo:>5.2f} {ea:>6.2f} {ed:>6.2f} "
              f"{str(mb):>4} | {s['n']:>4} {s['win']:>5.0f} {s['mean']:>+7.3f} "
              f"{s['total']:>+7.2f} {s['bars']:>5.1f} {s['best']:>+7.2f} {s['worst']:>+7.2f}")
    print("")
    if best:
        pos = [r for r in best if r[7]["total"] > 0]
        print(f"configuraciones con pnl total positivo: {len(pos)}/{len(best)}")
        if pos:
            print("mejores positivas:")
            for r in pos[:8]:
                m, v, a, vo, ea, ed, mb, s = r
                print(f"  {m} vel={v} acc={a:+} vol={vo} exA={ea} exD={ed} max={mb} | "
                      f"n={s['n']} win={s['win']:.0f}% tot={s['total']:+.2f}%")
