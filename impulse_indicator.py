#!/usr/bin/env python
"""
INDICADOR DE IMPULSO BTC (lanzamiento de piedra + salto al tren)

Mide direccion y velocidad del movimiento y estima el punto donde la velocidad
decae lo suficiente para salir sin slippage, y el punto donde el movimiento
ya tiene momentum para entrar.

Modelo (parabola balistica):
    v[i] = velocidad = pendiente del precio (por barra)
    a[i] = aceleracion = cambio de velocidad
    En el pico de velocidad la aceleracion cruza a cero.
    El decaimiento se proyecta con la aceleracion media reciente -> t_peak.

Senales:
    ENTRADA  = momentum confirmado: velocidad en la direccion + aceleracion >= 0
               + volumen creciente vela a vela (acumulacion)
    SALIDA   = decaimiento: aceleracion lleva N barras negativa O
               la velocidad cae por debajo del umbral de slippage
"""
import json
import statistics
import urllib.request
from datetime import datetime, timezone

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "Chrome/131.0 Safari/537.36")


def hm(ms):
    return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc).strftime("%m-%d %H:%M")


def pull(sym, start_ms, end_ms, interval="1h", limit=1000):
    out = []
    cur = int(start_ms)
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


def momentum(prices, vols, lookback=8):
    """velocidad y aceleracion por barra."""
    n = len(prices)
    vel = [0.0] * n
    acc = [0.0] * n
    for i in range(1, n):
        vel[i] = (prices[i] - prices[i - 1]) / prices[i - 1] * 100.0
    for i in range(1, n):
        acc[i] = vel[i] - vel[i - 1]
    return vel, acc


def vol_ratio(vols, i, lookback=8):
    if i < lookback:
        return 1.0
    base = statistics.mean(vols[i - lookback:i])
    return vols[i] / base if base > 0 else 1.0


def vol_rising(vols, i, n=3):
    """volumen creciente vela a vela en las ultimas n barras."""
    if i < n:
        return False
    seg = vols[i - n + 1:i + 1]
    return all(seg[k] > seg[k - 1] for k in range(1, len(seg)))


def project_peak(vel, acc, i, horizon=12):
    """estima cuando la velocidad caera a cero (t_peak) usando la aceleracion media."""
    if i < 4:
        return None
    a = statistics.mean(acc[max(0, i - 4):i + 1])
    v = vel[i]
    if a >= 0:
        return None
    t = -v / a
    return t if 0 < t <= horizon else None


def scan(K, entry_min_acc=0.0, entry_min_volmult=1.15, exit_decel_bars=2,
         exit_min_acc=-0.02, verbose=True):
    """recorre las barras y genera senales de entrada/salida."""
    prices = [float(k[4]) for k in K]
    vols = [float(k[5]) for k in K]
    vel, acc = momentum(prices, vols)

    trades = []
    pos = None
    for i in range(12, len(K) - 8):
        p = prices[i]
        v = vel[i]
        a = acc[i]
        vm = vol_ratio(vols, i)
        vr = vol_rising(vols, i)

        if pos is None:
            # ENTRADA: momentum en una direccion + aceleracion no negativa + volumen creciente
            if abs(v) >= 0.05 and a >= entry_min_acc and vm >= entry_min_volmult and vr:
                side = "LONG" if v > 0 else "SHORT"
                pos = {
                    "side": side, "entry_i": i, "entry": p,
                    "entry_t": K[i][0], "vel": v, "acc": a, "volmult": vm,
                }
                if verbose:
                    print(f"  ENTRADA {side:<5} {hm(K[i][0])}  @ {p:.2f}  "
                          f"vel={v:+.3f}%/h acc={a:+.4f} volX={vm:.2f}")
        else:
            # SALIDA: decaimiento de velocidad
            decel = a < exit_min_acc
            if pos["side"] == "LONG":
                wrong_dir = v < -0.05
            else:
                wrong_dir = v > 0.05
            if decel or wrong_dir:
                exit_p = p
                pnl = (exit_p - pos["entry"]) / pos["entry"] * 100.0
                if pos["side"] == "SHORT":
                    pnl = -pnl
                tp = project_peak(vel, acc, i)
                trades.append({
                    **pos, "exit_i": i, "exit": exit_p, "exit_t": K[i][0],
                    "pnl": pnl, "bars": i - pos["entry_i"],
                    "t_peak": tp, "exit_vel": v,
                })
                if verbose:
                    print(f"  SALIDA {pos['side']:<5} {hm(K[i][0])}  @ {exit_p:.2f}  "
                          f"pnl={pnl:+.3f}%  barras={i-pos['entry_i']}  "
                          f"vel={v:+.3f}  t_peak={tp if tp else '-'}")
                pos = None

    if pos is not None:
        exit_p = prices[-1]
        pnl = (exit_p - pos["entry"]) / pos["entry"] * 100.0
        if pos["side"] == "SHORT":
            pnl = -pnl
        trades.append({**pos, "exit_i": len(K) - 1, "exit": exit_p,
                       "exit_t": K[-1][0], "pnl": pnl,
                       "bars": len(K) - 1 - pos["entry_i"],
                       "t_peak": None, "exit_vel": vel[-1], "open": True})
    return trades


if __name__ == "__main__":
    import sys
    days = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    start = datetime(2026, 10, 20, 0, 0, tzinfo=timezone.utc).timestamp() * 1000 - days * 86400 * 1000
    end = datetime(2026, 10, 20, 12, 0, tzinfo=timezone.utc).timestamp() * 1000
    K = pull("BTCUSDT", start, end, "1h", 1000)
    print(f"velas: {len(K)}  ({hm(K[0][0])} -> {hm(K[-1][0])})")
    print("=" * 100)
    tr = scan(K)
    print("=" * 100)
    if tr:
        closed = [t for t in tr if not t.get("open")]
        print(f"operaciones cerradas: {len(closed)}")
        if closed:
            print(f"  pnl medio = {statistics.mean(t['pnl'] for t in closed):+.3f}%")
            print(f"  win rate  = {100.0*sum(1 for t in closed if t['pnl']>0)/len(closed):.0f}%")
            print(f"  barras medias = {statistics.mean(t['bars'] for t in closed):.1f}")
