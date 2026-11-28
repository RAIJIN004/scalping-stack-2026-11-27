#!/usr/bin/env python
"""
¿La ventaja del indicador de impulso es REAL o SUERTE?

Test 1 - P value por permutacion: compara el pnl total contra 2000
         secuencias aleatorias de trades (mismo n, misma direccion).
Test 2 - Walk-forward: calibrar en el primer 60% y evaluar en el 40% final.
Test 3 - Estabilidad: pnl por decada de dias.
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


def run(K, vel_min=0.05, acc_min=-0.10, exit_acc=-0.05, exit_dir=0.05):
    prices = [float(k[4]) for k in K]
    vols = [float(k[5]) for k in K]
    n = len(prices)
    vel = [0.0] * n
    acc = [0.0] * n
    for i in range(1, n):
        vel[i] = (prices[i] - prices[i - 1]) / prices[i - 1] * 100.0
    for i in range(1, n):
        acc[i] = vel[i] - vel[i - 1]
    trades, pos = [], None
    for i in range(12, n - 4):
        p, v, a = prices[i], vel[i], acc[i]
        if pos is None:
            if abs(v) >= vel_min and a >= acc_min:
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


if __name__ == "__main__":
    days = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    start = datetime(2026, 10, 20, 0, 0, tzinfo=timezone.utc).timestamp() * 1000 - days * 86400 * 1000
    end = datetime(2026, 10, 20, 12, 0, tzinfo=timezone.utc).timestamp() * 1000
    K = pull("BTCUSDT", start, end, "1h", 1000)
    print(f"velas: {len(K)}  ({hm(K[0][0])} -> {hm(K[-1][0])})")

    tr = run(K)
    tot = sum(tr)
    print(f"trades: {len(tr)}  pnl total: {tot:+.2f}%  medio: {statistics.mean(tr):+.3f}%")
    print("")

    # TEST 1: permutation test
    print("=" * 90)
    print("TEST 1: p-value por permutacion (2000 secuencias aleatorias)")
    print("=" * 90)
    rng = random.Random(42)
    n = len(tr)
    cnt = 0
    N = 2000
    for _ in range(N):
        s = 0.0
        for _ in range(n):
            s += rng.choice([-1, 1]) * abs(rng.choice(tr))
        if s >= tot:
            cnt += 1
    print(f"  secuencias aleatorias que igualan/superan el resultado: {cnt}/{N}")
    print(f"  p-value aproximado = {cnt/N:.4f}")
    print(f"  -> {'SIGNIFICATIVO' if cnt/N < 0.05 else 'NO significativo (puro azar posible)'}")

    # TEST 2: walk-forward
    print("")
    print("=" * 90)
    print("TEST 2: walk-forward (calibrar 60% / evaluar 40% final)")
    print("=" * 90)
    cut = int(len(K) * 0.6)
    tr_in = run(K[:cut])
    tr_out = run(K[cut:])
    print(f"  IN-SAMPLE  ({hm(K[0][0])} -> {hm(K[cut][0])})  n={len(tr_in)}  "
          f"pnl={sum(tr_in):+.2f}%  win={100.0*sum(1 for p in tr_in if p>0)/max(1,len(tr_in)):.0f}%")
    print(f"  OUT-SAMPLE ({hm(K[cut][0])} -> {hm(K[-1][0])})  n={len(tr_out)}  "
          f"pnl={sum(tr_out):+.2f}%  win={100.0*sum(1 for p in tr_out if p>0)/max(1,len(tr_out)):.0f}%")
    print(f"  -> {'generaliza' if sum(tr_out) > 0 else 'NO generaliza (sobreajuste)'}")

    # TEST 3: estabilidad por decada
    print("")
    print("=" * 90)
    print("TEST 3: estabilidad por periodo de 5 dias")
    print("=" * 90)
    step = 120
    for s in range(0, len(K) - step, step):
        seg = K[s:s + step]
        t = run(seg)
        if t:
            print(f"  {hm(seg[0][0])} -> {hm(seg[-1][0])}  n={len(t):>3}  "
                  f"pnl={sum(t):+6.2f}%  win={100.0*sum(1 for p in t if p>0)/len(t):>3.0f}%")
