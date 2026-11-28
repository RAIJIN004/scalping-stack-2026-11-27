"""VIGILANTE DE ORDENES - companhero de apoyo del loop de scalping.

Revisa cada 3 minutos:
  1) Posiciones abiertas SIN trailing stop -> coloca uno (anclado al precio actual).
  2) Entradas condicionales (STOP_MARKET) de pares que YA NO son candidatos segun
     vwap-trend-confirm -> las cancela.
  3) Trailing stops huerfanos (sin posicion) -> los cancela.

Trabaja SOLO en testnet (demo-fapi.binance.com). Nunca toca la cuenta real.
"""
import json
import os
import re
import sys
import time
import hmac
import hashlib
import urllib.request
import urllib.parse
import urllib.error

CONFIG = r"C:\Users\jhonv\AppData\Local\hermes\config.yaml"
TREND_SERVER = r"C:\Users\jhonv\Downloads\vwap-trend-mcp\trend_server.py"
LOG = r"C:\Users\jhonv\AppData\Local\Temp\vigilante_log.txt"
STATE = r"C:\Users\jhonv\AppData\Local\Temp\trading_loop_state.json"

B = "https://demo-fapi.binance.com"
CALLBACK_RATE = 0.5

_cfg = open(CONFIG, encoding="utf-8").read()
K = re.search(r"BINANCE_API_KEY:\s*([A-Za-z0-9_\-]+)", _cfg).group(1)
S = re.search(r"BINANCE_API_SECRET:\s*([A-Za-z0-9_\-]+)", _cfg).group(1)


def log(msg):
    line = time.strftime("%Y-%m-%d %H:%M:%S") + " | " + msg
    print(line, flush=True)
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def g(path, params=None, method="GET", body=None):
    """Firma TODO por query string (igual que el MCP que funciona)."""
    q = dict(params or {})
    if body:
        q.update(body)
    q["timestamp"] = int(time.time() * 1000)
    q["recvWindow"] = 60000
    qs = urllib.parse.urlencode(q)
    sg = hmac.new(S.encode(), qs.encode(), hashlib.sha256).hexdigest()
    url = B + path + "?" + qs + "&signature=" + sg
    headers = {"X-MBX-APIKEY": K}
    req = urllib.request.Request(url, headers=headers, method=method)
    return json.loads(urllib.request.urlopen(req, timeout=20).read())


# ---------- tesis del MCP (misma logica que vwap-trend-confirm) ----------
def klines(symbol, interval, limit=60):
    return g("/fapi/v1/klines", {"symbol": symbol, "interval": interval, "limit": limit})


def tesis(symbol):
    """Devuelve (direccion, gate_pasa, delta_resiste) segun la logica del MCP clon."""
    try:
        k5 = klines(symbol, "5m", 60)
        k1 = klines(symbol, "1m", 5)
    except Exception as e:
        return None, False, False, "klines err %s" % e

    def vwap(ks, n):
        ks = ks[-n:]
        num = den = 0.0
        for k in ks:
            c = float(k[4])
            v = float(k[5])
            num += c * v
            den += v
        return num / den if den else 0.0

    vwap20 = vwap(k5, 20)
    vwap60 = vwap(k5, 60)
    price = float(k5[-1][4])
    if not vwap20:
        return None, False, False, "vwap 0"
    dev20 = (price - vwap20) / vwap20 * 100.0

    # ATR% (solo informativo)
    trs = []
    for i in range(1, len(k5)):
        h, l, c = float(k5[i][2]), float(k5[i][3]), float(k5[i - 1][4])
        trs.append(max(h - l, abs(h - c), abs(l - c)))
    atr = sum(trs[-14:]) / 14.0 if len(trs) >= 14 else 0.0
    atr_pct = atr / price * 100.0 if price else 0.0

    # devz = desviacion estandar de los cierres / ATR  (MISMA formula que el MCP)
    # OJO: antes se usaba dev20/atr_pct, que daba valores ~2x mas pequenos
    # y por eso el vigilante cancelaba entradas que el MCP aprobaba.
    closes = [float(k[4]) for k in k5[-20:]]
    if len(closes) >= 2:
        media = sum(closes) / len(closes)
        var = sum((c - media) ** 2 for c in closes) / len(closes)
        sd = var ** 0.5
    else:
        sd = 0.0
    devz = sd / atr if atr else 0.0

    # Gate alineado con el MCP vwap-trend-confirm:
    # el MCP usa |dev20| >= 0.55% como condicion dura y el devz solo como
    # contexto. Antes el vigilante exigia |devz| >= 1.8 y eso lo divergia del
    # MCP (ventana/desviacion distinta) -> cancelaba entradas que el MCP aprobaba.
    gate = abs(dev20) >= 0.55
    direction = "LONG" if dev20 > 0 else "SHORT"

    # delta de la ultima vela 1m
    if len(k1) >= 2:
        delta = (float(k1[-1][4]) - float(k1[-2][4])) / float(k1[-2][4]) * 100.0
    else:
        delta = 0.0
    resiste = (delta >= 0) if direction == "LONG" else (delta <= 0)
    return direction, gate, resiste, "dev20=%.3f devz=%.2f atr=%.3f delta=%.3f" % (dev20, devz, atr_pct, delta)


def es_candidato(symbol):
    """True si el par pasa la tesis (gate + delta resistente)."""
    direction, gate, resiste, det = tesis(symbol)
    return bool(gate and resiste), direction, det


def es_candidato_lado(symbol, lado):
    """True si el par sigue candidato EN EL LADO de la orden armada.
    Acepta cualquiera de las dos tesis:
      - ESTIRAMIENTO: precio sobre el VWAP -> LONG, debajo -> SHORT.
      - REVERSION:     precio debajo del VWAP -> LONG, sobre -> SHORT.
    El delta 1m debe acompanar el lado en AMBAS.
    """
    d1, g1, r1, det1 = tesis(symbol)
    d2, g2, r2, det2 = vig_reversion(symbol, lado)
    if g1 and r1 and d1 == lado:
        return True, lado, det1 + " [ESTIRAMIENTO]"
    if g2 and r2:
        return True, lado, det2 + " [REVERSION]"
    return False, lado, det1


def vig_reversion(symbol, lado):
    """Tesis especular: REVERSION a la media.
    LONG  = precio por DEBAJO del VWAP y delta 1m >= 0.
    SHORT = precio por ENCIMA del VWAP y delta 1m <= 0.
    Devuelve (direccion, gate, resiste, detalle).
    """
    try:
        k5 = klines(symbol, "5m", 60)
        k1 = klines(symbol, "1m", 30)
    except Exception as e:
        return None, False, False, "klines err %s" % e

    def vwap(ks, n):
        ks = ks[-n:]
        num = den = 0.0
        for k in ks:
            c = float(k[4]); v = float(k[5])
            num += c * v; den += v
        return num / den if den else 0.0

    vwap20 = vwap(k5, 20)
    price = float(k5[-1][4])
    if not vwap20:
        return None, False, False, "vwap 0"
    dev20 = (price - vwap20) / vwap20 * 100.0

    trs = []
    for i in range(1, len(k5)):
        h, l, c = float(k5[i][2]), float(k5[i][3]), float(k5[i - 1][4])
        trs.append(max(h - l, abs(h - c), abs(l - c)))
    atr = sum(trs[-14:]) / 14.0 if len(trs) >= 14 else 0.0
    atr_pct = atr / price * 100.0 if price else 0.0
    devz = dev20 / atr_pct if atr_pct else 0.0

    if len(k1) >= 2:
        delta = (float(k1[-1][4]) - float(k1[-2][4])) / float(k1[-2][4]) * 100.0
    else:
        delta = 0.0

    if lado == "LONG":
        gate = abs(dev20) >= 0.55 and abs(devz) >= 1.8 and dev20 < 0
        resiste = delta >= 0
    else:
        gate = abs(dev20) >= 0.55 and abs(devz) >= 1.8 and dev20 > 0
        resiste = delta <= 0

    det = "dev20=%.3f devz=%.2f atr=%.3f delta=%.3f" % (dev20, devz, atr_pct, delta)
    return lado, bool(gate), bool(resiste), det


# ---------- acciones ----------
def coloca_trailing_stop(symbol, position_side, qty):
    """Coloca trailing stop reduceOnly en direccion contraria a la posicion."""
    side = "SELL" if position_side == "LONG" else "BUY"
    body = {
        "algoType": "CONDITIONAL",
        "symbol": symbol,
        "side": side,
        "positionSide": position_side,
        "type": "TRAILING_STOP_MARKET",
        "quantity": str(qty),
        "callbackRate": CALLBACK_RATE,
        "timeInForce": "GTC",
    }
    r = g("/fapi/v1/algoOrder", method="POST", body=body)
    return r


def cancel_algo(algo_id):
    return g("/fapi/v1/algoOrder", {"algoId": algo_id}, method="DELETE")


def main():
    log("=== vigilante inicia ===")

    # 1) POSICIONES
    try:
        pos = [p for p in g("/fapi/v2/positionRisk") if float(p.get("positionAmt") or 0) != 0]
    except Exception as e:
        log("ERR posiciones: %s" % e)
        pos = []

    # 2) ALGOS ABIERTOS
    # OJO: /fapi/v1/openAlgoOrders devuelve una LISTA (no un dict), y
    # /fapi/v1/algo/openOrders da 404 en testnet. Se prueban ambos.
    algos = []
    for path in ("/fapi/v1/openAlgoOrders", "/fapi/v1/algo/openOrders"):
        try:
            d = g(path)
            if isinstance(d, list):
                algos = d
            elif isinstance(d, dict):
                algos = d.get("data", [])
            if algos:
                break
        except Exception as e:
            last_err = e
    if not algos:
        log("ERR algos: %s" % last_err)

    protegidas = set()
    for a in algos:
        if a.get("orderType") == "TRAILING_STOP_MARKET" and a.get("isActivated"):
            protegidas.add(a.get("symbol"))

    # 3) proteger posiciones desnudas
    for p in pos:
        sym = p["symbol"]
        side = p["positionSide"]
        qty = abs(float(p["positionAmt"]))
        if sym in protegidas:
            log("OK %s %s ya protegida" % (sym, side))
            continue
        try:
            r = coloca_trailing_stop(sym, side, qty)
            log("PROTEGI %s %s qty=%s -> algoId=%s" % (sym, side, qty, r.get("algoId")))
        except Exception as e:
            log("ERR proteger %s: %s" % (sym, e))

    # 4) entradas condicionales de pares que ya no son candidatos
    # OJO: la direccion de la orden manda. Una entrada LONG puede ser de
    # ESTIRAMIENTO (precio sobre el VWAP) o de REVERSION (precio debajo).
    # Exigir el delta segun el signo del dev20 cancelaba las reversiones.
    for a in algos:
        if a.get("orderType") != "STOP_MARKET":
            continue
        sym = a.get("symbol")
        # la direccion de la ORDEN manda: no se compara con la tesis, se
        # verifica que el par siga siendo candidato EN ESE lado.
        lado_orden = "LONG" if a.get("side") == "BUY" else "SHORT"
        try:
            ok, direction, det = es_candidato_lado(sym, lado_orden)
        except Exception as e:
            log("ERR tesis %s: %s" % (sym, e))
            continue
        if not ok:
            try:
                cancel_algo(a["algoId"])
                log("CANCELE entrada %s %s (%s) - ya no candidato: %s"
                    % (sym, lado_orden, a.get("algoId"), det))
            except Exception as e:
                log("ERR cancelar %s: %s" % (sym, e))
        else:
            log("VIVA entrada %s %s - sigue candidato (%s) %s"
                % (sym, lado_orden, direction, det))

    # 5) trailing stops huerfanos
    # OJO: un stop NO es huerfano si existe una entrada condicional del mismo par.
    # El stop se arma A LA PAR de la entrada (aun sin posicion) y el vigilante
    # no debe matarlo antes de que la entrada dispare.
    pares_con_entrada = {
        a.get("symbol") for a in algos
        if a.get("orderType") == "STOP_MARKET"
    }
    for a in algos:
        if a.get("orderType") != "TRAILING_STOP_MARKET":
            continue
        sym = a.get("symbol")
        if sym in {p["symbol"] for p in pos}:
            continue
        if sym in pares_con_entrada:
            log("OK %s stop acompana entrada condicional - no se cancela" % sym)
            continue
        try:
            cancel_algo(a["algoId"])
            log("CANCELE trailing huerfano %s (%s)" % (sym, a.get("algoId")))
        except Exception as e:
            log("ERR cancelar huerfano %s: %s" % (sym, e))

    log("=== vigilante termina ===")


if __name__ == "__main__":
    main()
