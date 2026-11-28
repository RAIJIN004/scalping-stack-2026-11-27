"""cfg_real.py - Configuracion comun para operar en Binance Futures REAL.

Centraliza lo que antes estaba hardcodeado a demo-fapi:
  - que claves se usan (bloque binance-futures-real del config.yaml)
  - a que base URL se pega
  - el apalancamiento objetivo y el sizing con balance pequenio

Motivo: el 17/11/2026 se migro el loop de testnet a REAL con ~3 USDT de
colchon. Con ese balance no se puede mandar qty fija 2000: la nocional
quedaria enorme y el margen insuficiente. Aqui se deriva el apalancamiento
maximo que la cuenta permite y se ajusta la qty por moneda.

Uso:
    import cfg_real
    K, S = cfg_real.claves()
    B = cfg_real.base()          # https://fapi.binance.com
    lev = cfg_real.apalancar(sym)  # fija y devuelve el leverage vivo
"""
import os
import re
import time
import hmac
import hashlib
import urllib.parse
import urllib.request
import urllib.error
import json

CONFIG = r"C:\Users\jhonv\AppData\Local\hermes\config.yaml"

# Apalancamiento objetivo. Con ~3 USDT de colchon, 20x deja una posicion de
# ~20-40 USDT con margen de maniobra antes de la liquidacion.
# OJO: el tope real NO es uniforme (medido el 17/11): ARIAUSDT/MUSDT 10x,
# KAVAUSDT/BREVUSDT/JCTUSDT/CLANKERUSDT 20x. cfg_real.apalancar() lo descubre
# probando, asi que este valor es solo el deseo.
LEV_OBJETIVO = int(os.environ.get("CAZADOR_LEV", "125"))
# Techo duro: 125x es el maximo que Binance ofrece en BTC/ETH (medido 27/11).
# OJO: _tope_leverage() descubre el real por simbolo (SOL/XRP=100, otros=125).
LEV_MAX = int(os.environ.get("CAZADOR_LEV_MAX", "125"))
# Nocional objetivo por operacion (USDT).
#
# Con 2.99 USDT de colchon la regla es: el margen NO debe pasar del 50% del
# balance, o un pinchazo deja la cuenta a cero. A 10x, 20 USDT de nocional
# consumen 2.0 USDT = 67% del colchon: demasiado. Por eso se deriva del
# balance y del leverage alcanzable, con un techo duro.
NOTIONAL_MAX = float(os.environ.get("CAZADOR_NOTIONAL_MAX", "10"))
FRACCION_MARGEN = float(os.environ.get("CAZADOR_FRACCION", "0.45"))


def _bloque_real():
    """Devuelve el texto del bloque 'binance-futures-real' del config.yaml.

    El config tiene DOS bloques con BINANCE_API_KEY (testnet y real), asi que
    no sirve un grep global: hay que acotar al bloque.
    """
    txt = open(CONFIG, encoding="utf-8").read()
    m = re.search(r"binance-futures-real:\s*\n(.*?)(?=\n  \w[\w\-]*:\s*\n|\Z)",
                  txt, re.S)
    if not m:
        raise RuntimeError("no encontre el bloque binance-futures-real")
    return m.group(1)


def claves():
    b = _bloque_real()
    K = re.search(r"BINANCE_API_KEY:\s*([A-Za-z0-9_\-]+)", b).group(1)
    S = re.search(r"BINANCE_API_SECRET:\s*([A-Za-z0-9_\-]+)", b).group(1)
    return K, S


def base():
    return "https://fapi.binance.com"


def firmar(qs):
    K, S = claves()
    sg = hmac.new(S.encode(), qs.encode(), hashlib.sha256).hexdigest()
    return qs + "&signature=" + sg


def llamar(path, params=None, method="GET", reintento=3):
    """GET/POST/DELETE firmado contra la cuenta REAL. Devuelve (status, datos)."""
    K, S = claves()
    q = dict(params or {})
    q["timestamp"] = int(time.time() * 1000)
    q["recvWindow"] = 60000
    qs = urllib.parse.urlencode(q)
    url = base() + path + "?" + firmar(qs)
    ult = None
    for intento in range(reintento):
        try:
            req = urllib.request.Request(url, headers={"X-MBX-APIKEY": K},
                                         method=method)
            r = urllib.request.urlopen(req, timeout=25)
            return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            cuerpo = ""
            try:
                cuerpo = e.read().decode()[:300]
            except Exception:
                pass
            ult = (e.code, cuerpo)
            # -1021 reloj corrido / 429 rate: conviene reintentar
            if e.code in (418, 429, 500, 502, 503, 504) or "-1021" in cuerpo:
                time.sleep(1.5 * (intento + 1))
                continue
            return e.code, cuerpo
        except Exception as e:
            ult = (0, str(e))
            time.sleep(1.5 * (intento + 1))
    return ult[0], {"_err": ult[0], "_body": str(ult[1])[:300]}


def precio(sym):
    st, d = llamar("/fapi/v1/ticker/price", {"symbol": sym})
    if st != 200:
        return None
    return float(d.get("price") or 0)


def filtros(sym):
    """Devuelve dict con maxQty MARKET, step, minNotional, tick, maxLev.

    En REAL el limite que aplica a una orden que ejecuta como MARKET es
    MARKET_LOT_SIZE (mismo hallazgo que el Bug 22 en testnet).
    """
    st, info = llamar("/fapi/v1/exchangeInfo")
    out = {"maxQty": None, "step": 1.0, "minNotional": 5.0,
           "tick": None, "maxLev": LEV_MAX, "minQty": 0.0}
    if st != 200:
        return out
    for s in (info or {}).get("symbols", []):
        if s.get("symbol") != sym:
            continue
        out["maxLev"] = int(s.get("initialLeverage") or LEV_MAX)
        if out["maxLev"] <= 0:
            out["maxLev"] = LEV_MAX
        for f in s.get("filters", []):
            t = f.get("filterType")
            if t == "MARKET_LOT_SIZE":
                out["maxQty"] = float(f.get("maxQty"))
                out["step"] = float(f.get("stepSize") or 1)
                out["minQty"] = float(f.get("minQty") or 0)
            elif t == "LOT_SIZE":
                if out["maxQty"] is None:
                    out["maxQty"] = float(f.get("maxQty"))
                out["minQty"] = float(f.get("minQty") or out["minQty"])
            elif t == "PRICE_FILTER":
                out["tick"] = float(f.get("tickSize"))
            elif t == "MIN_NOTIONAL":
                out["minNotional"] = float(f.get("notional") or 5)
        break
    return out


def balance():
    """Saldo disponible en USDT de la wallet Futures REAL."""
    st, ac = llamar("/fapi/v2/account")
    if st != 200:
        return 0.0
    for a in (ac or {}).get("assets", []):
        if a.get("asset") == "USDT":
            return float(a.get("availableBalance") or 0)
    return 0.0


def tamano(sym, notional_obj=None, lev=None):
    """Cantidad a mandar para el simbolo, respetando TODOS los limites.

    Orden de restricciones (la mas estricta manda):
      1. nocional segun balance x leverage (el margen no pasa de FRACCION_MARGEN
         del colchon) y nunca por encima de NOTIONAL_MAX
      2. maxQty de MARKET_LOT_SIZE
      3. minQty / step del simbolo
      4. minNotional de Binance

    Devuelve (qty, info) con info explicando que restriccion mando.
    """
    px = precio(sym)
    if not px or px <= 0:
        return None, {"error": "sin precio"}
    f = filtros(sym)
    bal = balance()
    lev_vivo = lev or min(_tope_leverage(sym), LEV_MAX)
    # margen disponible = fraccion del colchon; nocional = margen x leverage
    presupuesto = bal * FRACCION_MARGEN * lev_vivo
    obj = min(notional_obj or NOTIONAL_MAX, NOTIONAL_MAX, presupuesto)
    qty = obj / px
    nota = {"precio": px, "nocional_objetivo": round(obj, 4),
            "balance": round(bal, 4), "leverage": lev_vivo,
            "restriccion": "balance"}

    # techo por maxQty de MARKET
    if f["maxQty"] and qty > f["maxQty"]:
        qty = f["maxQty"]
        nota["restriccion"] = "maxQty MARKET"

    # piso por minQty
    if f["minQty"] and qty < f["minQty"]:
        qty = f["minQty"]
        nota["restriccion"] = "minQty"

    # respeta el step
    if f["step"] and f["step"] > 0:
        qty = int(qty / f["step"]) * f["step"]
        # redondeo limpio segun el step
        dec = max(0, len(str(f["step"]).split(".")[-1].rstrip("0")))
        qty = round(qty, dec)
        if qty <= 0:
            qty = f["step"]

    # nunca por debajo del minNotional
    if qty * px < f["minNotional"]:
        qty = f["minNotional"] / px
        if f["step"] and f["step"] > 0:
            qty = int(qty / f["step"]) * f["step"]
            dec = max(0, len(str(f["step"]).split(".")[-1].rstrip("0")))
            qty = round(qty, dec)
        nota["restriccion"] = "minNotional"

    nota["nocional_final"] = round(qty * px, 4)
    nota["qty"] = qty

    # TECHO DURO DE RIESGO (27/11): minQty/minNotional pueden inflar el
    # nocional muy por encima del presupuesto (BTC con minQty 0.001 daba
    # 60 USDT con 0.21 de margen -> liquidacion casi segura). Nunca operar
    # por encima del presupuesto, aunque Binance acepte la orden.
    if qty * px > presupuesto * 1.02:
        return None, {"error": "nocional excede presupuesto",
                      "presupuesto": round(presupuesto, 4),
                      "nocional_final": round(qty * px, 4),
                      "restriccion": "riesgo", "qty": qty}
    return qty, nota


def apalancar(sym, lev=None):
    """Fija el apalancamiento del simbolo. Devuelve (status, leverage_final).

    El tope NO es uniforme: el 17/11 se midio ARIAUSDT/MUSDT tope 10x,
    KAVAUSDT/BREVUSDT/JCTUSDT/CLANKERUSDT tope 20x. Pedir 20x en ARIAUSDT
    responde -4028 "Leverage 20 is not valid" y la entrada nunca se armaria.
    Por eso se descubre el tope probando hacia arriba (1 -> LEV_MAX) y se
    guarda en memoria. Fijar leverage NO consume margen ni abre posicion.
    """
    querido = lev or LEV_OBJETIVO
    tope = _tope_leverage(sym)
    if tope and querido > tope:
        querido = tope
    st, d = llamar("/fapi/v1/leverage",
                   {"symbol": sym, "leverage": querido}, "POST")
    if st == 200:
        return st, int(d.get("leverage") or querido)
    # si fallo, se reintenta un peldaño abajo (el tope pudo cambiar)
    if tope and querido > 1:
        for bajada in range(querido - 1, 0, -1):
            st, d = llamar("/fapi/v1/leverage",
                           {"symbol": sym, "leverage": bajada}, "POST")
            if st == 200:
                _TECHO_LEV[sym] = bajada
                return st, int(d.get("leverage") or bajada)
    return st, {"_err": st, "_body": str(d)[:200]}


_TECHO_LEV = {}


def _tope_leverage(sym):
    """Descubre el maximo leverage aceptado para el simbolo (cacheado).

    Sondeo en peldaños Binance (medido 27/11): BTC/ETH 125x, SOL/XRP 100x.
    Se fija cada nivel para descubrir el tope; fijar leverage NO consume
    margen ni abre posicion. Al final se restaura el leverage original del
    simbolo para no alterar posiciones abiertas.
    """
    if sym in _TECHO_LEV:
        return _TECHO_LEV[sym]
    try:
        st0, ac = llamar("/fapi/v2/account")
        original = None
        if st0 == 200:
            for p in (ac or {}).get("positions", []):
                if p.get("symbol") == sym:
                    original = int(float(p.get("leverage") or 0)) or None
                    break
    except Exception:
        original = None
    tope = 1
    for lev in (10, 20, 25, 50, 75, 100, 125):
        if lev > LEV_MAX:
            break
        st, d = llamar("/fapi/v1/leverage",
                       {"symbol": sym, "leverage": lev}, "POST")
        if st == 200:
            tope = lev
        else:
            break
    _TECHO_LEV[sym] = tope
    if original and original != tope:
        llamar("/fapi/v1/leverage",
               {"symbol": sym, "leverage": original}, "POST")
    return tope


def algo_vivas():
    """Todas las algo orders vivas de la cuenta REAL.

    OJO: /fapi/v1/allAlgoOrders EXIGE symbol (sin él responde -1102). Para
    revisar toda la cuenta se recorre el universo de symbolos con position
    abierto + los registrados en estado_real.json. Con balance chico no hay
    forma de tener muchas a la vez.
    """
    vivas = []
    # REGLA DURA: /fapi/v1/openAlgoOrders SIN symbol devuelve TODAS las algo
    # orders abiertas de la cuenta en UNA llamada. Es el endpoint correcto.
    #
    # Por que no los otros:
    #   - /fapi/v1/allAlgoOrders EXIGE symbol (-1102 si va vacio) y en REAL
    #     devuelve una LISTA pelada, no {"algoOrders":[...]} (en testnet si es
    #     dict). Asumir dict hizo que el detector dijera "0 vivas" con una
    #     entrada colocada -> el cazador la duplicaba.
    #   - barrer el universo de pares con allAlgoOrders tardo 88s y seguia
    #     dando 0: invusable cada 20s.
    st, d = llamar("/fapi/v1/openAlgoOrders")
    if st != 200 or d is None:
        return []
    if isinstance(d, dict):
        filas = d.get("algoOrders") or d.get("data") or []
    elif isinstance(d, list):
        filas = d
    else:
        filas = []
    for a in filas:
        if a.get("algoStatus") in ("NEW", "WAITING", "RUNNING"):
            vivas.append(a)
    return vivas


HERE = os.path.dirname(os.path.abspath(__file__))


if __name__ == "__main__":
    print("base:", base())
    K, S = claves()
    print("key:", K[:8] + "..." + K[-4:], "secret:", S[:4] + "...")
    print("balance USDT futures: %.4f" % balance())
    print("LEV deseo:", LEV_OBJETIVO, "tope duro:", LEV_MAX,
          "| nocional max:", NOTIONAL_MAX, "| fraccion margen:", FRACCION_MARGEN)
    for s in ("ARIAUSDT", "KAVAUSDT", "BREVUSDT", "MUSDT", "CLANKERUSDT"):
        q, n = tamano(s)
        print("%-12s qty=%-10s nocional=%-8s lev=%-3s (%s)"
              % (s, q, n.get("nocional_final"), n.get("leverage"),
                 n.get("restriccion")))
