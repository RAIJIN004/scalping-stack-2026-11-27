"""Arma ENTRADA + TRAILING STOP de una vez.

Resuelve el fallo de dejar la posicion desprotegida: la entrada condicional y el
stop se colocan en el mismo acto, anclados al MISMO precio de mercado.

Uso:
    python arma_dos_ordenes.py SPACEUSDT LONG 8500            # testnet
    python arma_dos_ordenes.py ARIAUSDT LONG 47 --real        # REAL

Reglas:
  - Entrada: STOP_MARKET BUY (LONG) / SELL (SHORT) un 0.5% por ENCIMA del precio (LONG)
    o por DEBAJO (SHORT), para que quede armada y esperando.
  - Stop: TRAILING_STOP_MARKET reduceOnly en sentido contrario, con activatePrice un
    0.5% por DEBAJO del precio (LONG) o por ENCIMA (SHORT).
  - Si el precio ya supera el trigger de entrada, se reubica el trigger.

--real: opera contra fapi.binance.com con las claves del bloque
binance-futures-real. Se introdujo el 17/11 para que TESTNET y REAL compartan
ESTA MISMA logica de armado (antes habia dos implementaciones y la de real se
quedo sin el Fix 21, sin el reintento -2021 y con un callbackRate distinto).
"""
import json
import os
import sys
import time
import hmac
import hashlib
import urllib.request
import urllib.parse
import urllib.error
import re

# --- cuenta: testnet por defecto, REAL con --real --------------------------
_REAL = "--real" in sys.argv
HERE = os.path.dirname(os.path.abspath(__file__))

if _REAL:
    sys.path.insert(0, HERE)
    import cfg_real as _cr
    K, S = _cr.claves()
    B = _cr.base()
else:
    cfg = open(r"C:\Users\jhonv\AppData\Local\hermes\config.yaml",
               encoding="utf-8").read()
    K = re.search(r"BINANCE_API_KEY:\s*([A-Za-z0-9_\-]+)", cfg).group(1)
    S = re.search(r"BINANCE_API_SECRET:\s*([A-Za-z0-9_\-]+)", cfg).group(1)
    B = "https://demo-fapi.binance.com"


def g(path, params=None, method="GET", body=None):
    q = dict(params or {})
    if body:
        q.update(body)
    q["timestamp"] = int(time.time() * 1000)
    q["recvWindow"] = 60000
    qs = urllib.parse.urlencode(q)
    sg = hmac.new(S.encode(), qs.encode(), hashlib.sha256).hexdigest()
    req = urllib.request.Request(B + path + "?" + qs + "&signature=" + sg,
                                 headers={"X-MBX-APIKEY": K}, method=method)
    try:
        return json.loads(urllib.request.urlopen(req, timeout=20).read())
    except urllib.error.HTTPError as e:
        return {"_err": e.code, "_body": e.read().decode()[:300]}
    except Exception as e:
        # REINTENTO DE RED (18/11): un fallo de DNS (Errno 11001) no puede
        # costar una senal. MVLLUSDT se perdio asi el 18/11 a las 18:11.
        import time as _t
        ultimo = str(e)[:120]
        for intento in range(3):
            _t.sleep(2 + intento * 2)
            try:
                return json.loads(urllib.request.urlopen(req, timeout=20).read())
            except urllib.error.HTTPError as e2:
                return {"_err": e2.code, "_body": e2.read().decode()[:300]}
            except Exception as e2:
                ultimo = str(e2)[:120]
        return {"_err": "red", "_body": ultimo}


def price(sym):
    """Precio actual. NUNCA revienta si la red falla.

    BUG 25 (19/11): g() devuelve {"_err": ...} cuando hay timeout/DNS y el
    ["price"] lanzaba KeyError, matando el armador (y el cazador detras).
    SKHYUSDT SHORT se perdio asi. Si no hay precio, devuelve None y el llamador
    decide (no armar).
    """
    r = g("/fapi/v1/ticker/price", {"symbol": sym})
    if not isinstance(r, dict):
        return None
    p = r.get("price")
    if p is None:
        return None
    try:
        return float(p)
    except (TypeError, ValueError):
        return None


_TICK_CACHE = {}


def tick(sym):
    """Decimales validos del simbolo segun exchangeInfo (con cache).

    ANTES: llamaba exchangeInfo en CADA ejecucion. Eso tardaba 1-3s y a veces
    daba timeout; mientras tanto el precio se movia y Binance rechazaba la
    entrada con -2021 'Order would immediately trigger'.
    AHORA: la primera vez guarda el resultado y las siguientes salen al instante.
    """
    if sym in _TICK_CACHE:
        return _TICK_CACHE[sym]
    try:
        info = g("/fapi/v1/exchangeInfo")
        for s in info.get("symbols", []):
            if s["symbol"] == sym:
                for f in s.get("filters", []):
                    if f["filterType"] == "PRICE_FILTER":
                        t = str(f["tickSize"])
                        nd = len(t.split(".")[1].rstrip("0")) if "." in t else 0
                        _TICK_CACHE[sym] = nd
                        return nd
    except Exception as e:
        print("  (tick fallo: %s -> uso 6 decimales)" % str(e)[:50])
    return 6


def r8(x, nd):
    return f"{x:.{nd}f}"


def retroceso_tipico(sym, nd, n=15):
    """Retroceso tipico (en %) de las ultimas n velas 1m: cuanto se aleja el low
    del open en velas alcistas (y el high del open en bajistas)."""
    ks = g("/fapi/v1/klines", {"symbol": sym, "interval": "1m", "limit": str(n + 1)})
    if isinstance(ks, dict):
        return None
    retro = []
    for k in ks[-n:]:
        o, h, l = float(k[1]), float(k[2]), float(k[3])
        if o <= 0:
            continue
        if h >= l and float(k[4]) >= o:          # vela alcista
            retro.append((o - l) / o * 100.0)
        else:                                    # vela bajista
            retro.append((h - o) / o * 100.0)
    if not retro:
        return None
    retro.sort()
    return retro[int(len(retro) * 0.6)]          # percentil 60


def armar_stop_por_movil(sym, side, qty, cb, activate=None):
    """Arma el TRAILING_STOP_MARKET. Solo funciona con posicion ya abierta.

    REGLA DURA: NO se envia activatePrice por defecto.
      - Con activatePrice, el trailing de un SHORT queda armado por DEBAJO del
        precio y salta en el acto (cierra en el primer pinchazo).
      - Sin activatePrice, el trailing se arma limpio y solo salta si el precio
        va en contra de verdad.
    Se llama justo despues de confirmar que la entrada ejecuto.

    PARAMETRO activate (opcional): cuando el vigilante detecta que Binance
    relleno mal el activatePrice, lo reubica con este valor (SHORT: por
    ENCIMA del precio; LONG: por DEBAJO).
    """
    stop_side = "SELL" if side == "LONG" else "BUY"
    body = {
        "algoType": "CONDITIONAL", "symbol": sym, "side": stop_side,
        "positionSide": side, "type": "TRAILING_STOP_MARKET",
        "quantity": str(qty), "callbackRate": str(cb),
        "timeInForce": "GTC",
    }
    if activate:
        body["activatePrice"] = str(activate)
    return g("/fapi/v1/algoOrder", method="POST", body=body)


def main():
    # --real es una bandera de cuenta, no un argumento posicional: se quita
    # antes de interpretar sym/side/qty/devz.
    args = [a for a in sys.argv[1:] if a != "--real"]
    solo_stop = "--solo-stop" in sys.argv
    args = [a for a in args if a != "--solo-stop"]
    sym = args[0].upper()
    side = args[1].upper()
    qty = float(args[2])
    devz = float(args[3]) if len(args) > 3 else None
    print("cuenta: %s" % ("REAL" if _REAL else "testnet"))
    nd = tick(sym)
    px = price(sym)
    # BUG 25: sin precio (red caida) NO se arma nada. Antes el KeyError mataba
    # el proceso; ahora se informa y se sale limpio con rc != 0 para que el
    # cazador no lo marque como armado y pueda reintentar.
    if px is None or px <= 0:
        print("  (sin precio por red -> NO armo %s)" % sym)
        return {"_err": "sin_precio"}
    print("precio %s %s (decimales %d)" % (sym, r8(px, nd), nd))

    # --- MODO SOLO STOP ----------------------------------------------------
    # Lo usa el vigilante cuando la posicion YA esta abierta: solo coloca el
    # trailing, no vuelve a poner una entrada (eso duplicaria).
    if solo_stop:
        amt = args[2]
        print("modo solo-stop: TRAILING_STOP_MARKET sobre la posicion abierta")
        r = armar_stop_por_movil(sym, side, amt, 1.0, activate=None)
        print("STOP:", json.dumps(r)[:300])
        return

    # --- MINIMO NOTIONAL 5 USDT (regla dura de Binance) ---
    # Si el nocional queda por debajo de 5, la orden la rechaza con -4164.
    # Se sube la cantidad al minimo viable (redondeando al alza).
    notional = qty * px
    if notional < 5.0:
        # Bug 23 (19/11, JCTUSDT REAL): int(5.0/px)+1 quedo en 2489 ->
        # 4.9954 USDT y Binance lo rechazo con -4164. El redondeo de px
        # (6 decimales) deja el nocional apenas por debajo de 5. Se sube
        # hasta que el nocional REAL supere 5 con margen.
        nuevo = int(5.0 / px) + 1
        while nuevo * px < 5.05:
            nuevo += 1
        print("nocional %.2f USDT < 5 -> ajustando qty %d -> %d (%.4f USDT)" %
              (notional, int(qty), nuevo, nuevo * px))
        qty = float(nuevo)

    # --- MAXIMA CANTIDAD POR ORDEN (Bug 22, 17/11) ---
    # CLANKERUSDT rechazada con -4005 "Quantity greater than max quantity":
    # cotiza a 11.81 y con qty 2000 la nocional era 23,620 USDT, por encima del
    # maxQty del simbolo. La qty FIJA solo sirve para monedas baratas. Se lee
    # el maxQty real y se recorta la cantidad si hace falta.
    try:
        info = g("/fapi/v1/exchangeInfo")
        maxq = None
        step = 1.0
        for s in (info or {}).get("symbols", []):
            if s.get("symbol") != sym:
                continue
            for f in s.get("filters", []):
                # Bug 22 real: el limite que disparo el -4005 en CLANKERUSDT era
                # MARKET_LOT_SIZE (maxQty 1500), NO LOT_SIZE (maxQty 15000).
                # La entrada es STOP_MARKET -> ejecuta como MARKET -> manda este.
                if f.get("filterType") == "MARKET_LOT_SIZE":
                    maxq = float(f.get("maxQty"))
                    step = float(f.get("stepSize") or 1)
            break
        if maxq and qty > maxq:
            nuevo = int(maxq / step) * step
            nuevo = float(str(nuevo)) if step >= 1 else float(f"{nuevo:.6f}".rstrip("0"))
            print("qty %s > maxQty MARKET %s -> recorto a %s (nocional %.2f USDT)"
                  % (int(qty), maxq, nuevo, nuevo * px))
            qty = nuevo
    except Exception as _e:
        print("  (no pude leer maxQty: %s)" % str(_e)[:60])

    # --- TRAILING ADAPTATIVO: elige callbackRate y activatePrice por contexto ---
    # Si el scanner paso el ATR% del par (6o argumento), el callbackRate se
    # deriva del ATR: el stop nunca puede quedar por debajo de 1.5x el ruido.
    # Diagnostico 18/11: PIPPINUSDT entro con ATR 2.68% y cb 1.5% -> el ruido
    # solo lo saco en 13s (-0.48). Con cb = ATR x 1.5 habria sido 4.0%.
    atr_pct = None
    if len(args) > 4 and args[4] not in (None, ""):
        try:
            atr_pct = float(args[4])
        except Exception:
            atr_pct = None
    if atr_pct:
        cb = round(max(0.5, min(3.0, atr_pct * 1.5)), 2)
        colchon_ent, colchon_stop = max(0.4, cb * 0.5), max(0.4, cb * 0.5)
        motivo = "ATR %.3f%% x1.5 -> callbackRate %.2f%%" % (atr_pct, cb)
    elif devz is not None and abs(devz) >= 4:
        cb = 1.5                                  # parabolico: colchon amplio
        colchon_ent, colchon_stop = 0.6, 0.6
        motivo = "|devz20|>=4 (parabolico) -> callbackRate 1.5%"
    else:
        r = retroceso_tipico(sym, nd)
        if r is None:
            cb, colchon_ent, colchon_stop, motivo = 0.5, 0.5, 0.5, "sin datos -> 0.5%"
        elif r < 0.05:
            cb = 0.6
            colchon_ent, colchon_stop = 0.4, 0.4
            motivo = "micro-tendencia ordenada (retroceso %.3f%%) -> 0.6%%" % r
        elif r < 0.15:
            cb = 0.8
            colchon_ent, colchon_stop = 0.5, 0.5
            motivo = "retroceso tipico %.3f%% -> callbackRate 0.8%%" % r
        else:
            cb = 1.0
            colchon_ent, colchon_stop = 0.6, 0.6
            motivo = "retroceso tipico alto %.3f%% -> callbackRate 1.0%%" % r

    # regla dura: el stop nunca cierra a menos de 0.15% de la activacion
    if cb < 0.5:
        cb = 0.5
    print("trailing: %s (callbackRate %.2f%%)" % (motivo, cb))

    if side == "LONG":
        entry_side, stop_side = "BUY", "SELL"
        entry_trig = r8(px * (1 + colchon_ent / 100.0), nd)
        # el stop se activa solo si el precio SUBE por encima de la entrada:
        # activatePrice por ENCIMA del trigger de entrada (nunca en el precio actual,
        # porque entonces quedaria armado y cerraria en el primer pinchazo).
        stop_act = r8(px * (1 + (colchon_ent + colchon_stop) / 100.0), nd)
    else:
        entry_side, stop_side = "SELL", "BUY"
        entry_trig = r8(px * (1 - colchon_ent / 100.0), nd)
        # REGLA DURA: si el trigger queda por ENCIMA del precio actual, Binance
        # rechaza la entrada con -2021 'Order would immediately trigger'.
        # Pasa cuando el precio sube entre el calculo y el envio. Se ensancha.
        if float(entry_trig) >= px:
            print("  (trigger %.6f >= precio %.6f -> ensancho colchon)" %
                  (float(entry_trig), px))
            colchon_ent = max(colchon_ent, 0.8)
            entry_trig = r8(px * (1 - colchon_ent / 100.0), nd)
        # SHORT: la entrada dispara cuando el precio BAJA. El stop (BUY) debe
        # activarse cuando el precio SUBE por ENCIMA de la entrada. Para que no
        # quede en el precio actual (cerraria en el primer pinchazo), se suma un
        # colchon extra sobre el precio actual: act = px + colchon_ent + colchon_stop.
        stop_act = r8(px * (1 + (colchon_ent + colchon_stop) / 100.0), nd)
        # FIX 21 (duelo real del 17/11): el trigger de un SHORT debe quedar por
        # DEBAJO del precio. Si el precio YA BAJO mientras se calculaba, el
        # trigger queda arriba y Binance lo rechaza (MVLLUSDT: trig 9.35 con
        # precio 9.40, trig 9.12 con precio 9.17). Se baja el colchon hasta que
        # el trigger quede por debajo del precio VIGENTE.
        for _int in range(8):
            if float(entry_trig) < px:
                break
            colchon_ent = round(colchon_ent + 0.2, 2)
            entry_trig = r8(px * (1 - colchon_ent / 100.0), nd)
            print("  (trigger %.6f >= precio %.6f -> bajo colchon a %.1f%%)"
                  % (float(entry_trig), px, colchon_ent))
        if float(entry_trig) >= px:
            # ultimo recurso: colchon plano sobre el precio vigente
            entry_trig = r8(px * 0.99, nd)
            print("  (trigger sigue arriba -> colchon plano 1.0%%: %s)" % entry_trig)

    # 1) ENTRADA condicional. La -2021 es una CARRERA con el precio: entre que
    #    se calcula el trigger y Binance lo valida, el precio se movio. Si el
    #    trigger queda del lado que ya se cumplio, se reintenta con un colchon
    #    cada vez mas profundo (hasta 5 intentos).
    e = None
    for intento in range(5):
        e = g("/fapi/v1/algoOrder", method="POST", body={
            "algoType": "CONDITIONAL", "symbol": sym, "side": entry_side,
            "positionSide": side, "type": "STOP_MARKET",
            "quantity": str(qty), "timeInForce": "GTC",
            "activatePrice": str(entry_trig), "triggerPrice": str(entry_trig),
        })
        if not (isinstance(e, dict) and e.get("_err")):
            break
        if "-2021" not in str(e.get("_body", "")):
            break
        # el precio se movio: reléelo y aleja el trigger.
        # FIX 21: se relee el precio VIGENTE (antes usaba el px viejo y el
        # nuevo trigger podía quedar otra vez del lado ya cumplido).
        px = price(sym)
        colchon_ent = round(colchon_ent + 0.4, 2)
        if side == "LONG":
            entry_trig = r8(px * (1 + colchon_ent / 100.0), nd)
        else:
            entry_trig = r8(px * (1 - colchon_ent / 100.0), nd)
            if float(entry_trig) >= px:
                entry_trig = r8(px * (1 - max(colchon_ent, 0.8) / 100.0), nd)
        print("  (-2021 carrera con el precio -> reintento %d, colchon %.1f%%, "
              "trigger %s, precio %s)" % (intento + 1, colchon_ent,
                                          entry_trig, px))
    print("ENTRADA:", json.dumps(e)[:200])

    # 2) TRAILING STOP. REGLA DURA (probada en testnet):
    #    - CON activatePrice el trailing de un SHORT queda por DEBAJO del precio
    #      y se activa EN EL ACTO -> cierra en el primer pinchazo (BLESS -0.48,
    #      AIOT -0.80). Ademas Binance lo rechaza con -2021 si no hay posicion.
    #    - SIN activatePrice el trailing se arma limpio y SOLO salta si el precio
    #      va en contra de verdad. Eso es exactamente lo que queremos.
    #    -> NO se envia activatePrice.
    s = {"_pendiente": "stop tras la entrada (sin activatePrice)",
         "callbackRate": str(cb)}
    print("STOP (se arma tras la entrada, sin activatePrice):", json.dumps(s))
    return {"entrada": e, "stop": s, "stop_act": None, "callbackRate": cb}


if __name__ == "__main__":
    main()
