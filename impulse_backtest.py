#!/usr/bin/env python
"""
BACKTEST del indicador de impulso BTC.

Calibra los parametros (barrido) y luego evalua en varios dias:
  - ENTRADA: momentum (velocidad) + aceleracion no negativa + volumen creciente
  - SALIDA : decaimiento de velocidad (aceleracion negativa) o cambio de direccion

Reporta por configuracion: n trades, win rate, pnl medio, pnl acumulado,
duracion media, y compara contra un baseline de "comprar y mantener".
"""
import itertools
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


def run(K, vel_min, acc_min, vol_min, vol_rising_n, exit_acc, exit_dir,
        max_bars=None, verbose=False):
    prices = [float(k[4]) for k in K]
    vols = [float(k[5]) for k in K]
    n = len(prices)
    vel = [0.0] * n
    acc = [0.0] * n
    for i in range(1, n):
        vel[i] = (prices[i] - prices[i - 1]) / prices[i - 1] * 100.0
    for i in range(1, n):
        acc[i] = vel[i] - vel[i - 1]

    def vr(i):
        if i < vol_rising_n:
            return False
        seg = vols[i - vol_rising_n + 1:i + 1]
        return all(seg[k] > seg[k - 1] for k in range(1, len(seg)))

    def vm(i):
        if i < 8:
            return 1.0
        b = statistics.mean(vols[i - 8:i])
        return vols[i] / b if b > 0 else 1.0

    trades, pos = [], None
    for i in range(12, n - 4):
        p, v, a = prices[i], vel[i], acc[i]
        if pos is None:
            if abs(v) >= vel_min and a >= acc_min and vm(i) >= vol_min and vr(i):
                pos = {"side": "LONG" if v > 0 else "SHORT", "ei": i, "e": p,
                       "et": K[i][0]}
                if verbose:
                    print(f"  IN  {pos['side']:<5} {hm(K[i][0])} @{p:.2f} v={v:+.3f} a={a:+.4f}")
        else:
            decel = a < exit_acc
            wrong = (v < -exit_dir) if pos["side"] == "LONG" else (v > exit_dir)
            timeout = max_bars is not None and (i - pos["ei"]) >= max_bars
            if decel or wrong or timeout:
                pnl = (p - pos["e"]) / pos["e"] * 100.0
                if pos["side"] == "SHORT":
                    pnl = -pnl
                trades.append({"side": pos["side"], "ei": pos["ei"], "et": pos["et"],
                               "xi": i, "xt": K[i][0], "pnl": pnl,
                               "bars": i - pos["ei"], "exit": p, "entry": pos["e"]})
                if verbose:
                    print(f"  OUT {pos['side']:<5} {hm(K[i][0])} @{p:.2f} pnl={pnl:+.3f}% "
                          f"bars={i-pos['ei']}")
                pos = None
    if pos:
        p = prices[-1]
        pnl = (p - pos["e"]) / pos["e"] * 100.0
        if pos["side"] == "SHORT":
            pnl = -pnl
        trades.append({"side": pos["side"], "ei": pos["ei"], "et": pos["et"],
                       "xi": n - 1, "xt": K[-1][0], "pnl": pnl,
                       "bars": n - 1 - pos["ei"], "exit": p, "entry": pos["e"],
                       "open": True})
    return trades


def stats(trades, label=""):
    closed = [t for t in trades if not t.get("open")]
    if not closed:
        return None
    pnls = [t["pnl"] for t in closed]
    wins = sum(1 for p in pnls if p > 0)
    return {
        "n": len(closed), "win": 100.0 * wins / len(closed),
        "mean": statistics.mean(pnls),
        "median": statistics.median(pnls),
        "total": sum(pnls),
        "bars": statistics.mean(t["bars"] for t in closed),
        "best": max(pnls), "worst": min(pnls),
    }


if __name__ == "__main__":
    days = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    start = datetime(2026, 10, 20, 0, 0, tzinfo=timezone.utc).timestamp() * 1000 - days * 86400 * 1000
    end = datetime(2026, 10, 20, 12, 0, tzinfo=timezone.utc).timestamp() * 1000
    K = pull("BTCUSDT", start, end, "1h", 1000)
    print(f"velas 1h: {len(K)}  ({hm(K[0][0])} -> {hm(K[-1][0])})")
    bh = (float(K[-1][4]) - float(K[0][1])) / float(K[0][1]) * 100.0
    print(f"buy&hold del periodo: {bh:+.2f}%")
    print("=" * 108)

    print("BARRIDO DE PARAMETROS")
    print("=" * 108)
    print(f"{'vel':>5} {'acc':>6} {'vol':>5} {'vrn':>4} {'exA':>6} {'exD':>6} {'max':>4} | "
          f"{'n':>4} {'win%':>5} {'mean':>7} {'tot':>7} {'bars':>5}")
    results = []
    for vel_min in (0.05, 0.10, 0.15, 0.25):
        for acc_min in (-0.05, 0.0, 0.05):
            for vol_min in (1.1, 1.3, 1.5):
                for vrn in (2, 3, 4):
                    for exit_acc in (-0.02, -0.05, -0.10):
                        for exit_dir in (0.05, 0.10):
                            tr = run(K, vel_min, acc_min, vol_min, vrn, exit_acc, exit_dir)
                            s = stats(tr)
                            if s:
                                results.append((vel_min, acc_min, vol_min, vrn, exit_acc, exit_dir, s))
                                print(f"{vel_min:>5.2f} {acc_min:>6.2f} {vol_min:>5.2f} {vrn:>4} "
                                      f"{exit_acc:>6.2f} {exit_dir:>6.2f} {'-':>4} | "
                                      f"{s['n']:>4} {s['win']:>5.0f} {s['mean']:>+7.3f} "
                                      f"{s['total']:>+7.2f} {s['bars']:>5.1f}")

    print("")
    print("=" * 108)
    print("MEJORES CONFIGURACIONES (por pnl total, minimo 8 trades)")
    print("=" * 108)
    good = [r for r in results if r[6]["n"] >= 8]
    good.sort(key=lambda r: -r[6]["total"])
    for r in good[:12]:
        s = r[6]
        print(f"  vel={r[0]:.2f} acc={r[1]:+.2f} vol={r[2]:.2f} vrn={r[3]} exA={r[4]:+.2f} "
              f"exD={r[5]:.2f} | n={s['n']:>3} win={s['win']:>3.0f}% mean={s['mean']:+.3f}% "
              f"tot={s['total']:+.2f}% bars={s['bars']:.1f}")
    if not good:
        print("  ninguna config con >=8 trades")
