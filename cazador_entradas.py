"""cazador_entradas.py - escanea cada 20s y ARMA la entrada en el mismo acto.

El problema: la senal muere en 30-60s. Si el agente escanea, verifica con los
MCP, decide y luego arma, pasan 3-4 min y la senal ya se fue.

Este vigilante cierra ese hueco: mide, y si un par pasa AMBOS filtros, arma
entrada condicional + trailing stop INMEDIATAMENTE (sin verificacion extra).

Uso:
    python cazador_entradas.py --qty 2000 --max-seg 900

Reglas:
  - Solo arma si pasa spike (3/12/0.15) Y vwap (|dev20|>=0.55, |devz20|>=1.8, delta resiste).
  - No arma si ya hay posicion ni ordenes vivas (lo chequea antes).
  - No re-entra si ya armo ese simbolo en esta corrida.
  - Al armar, lo registra en cazador_log.json y se detiene.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 18/11: scan_paralelo lee BINANCE_BASE_URL AL IMPORTARSE. Hay que fijarla
# ANTES del import, o el registro de combustible mide el libro de testnet
# (y el taker sale SIN_DATOS porque ese endpoint no existe en testnet).
if "--real" in sys.argv:
    os.environ.setdefault("BINANCE_BASE_URL", "https://fapi.binance.com")

import scan_paralelo as sp

# --- VETO DIARIO -----------------------------------------------------------
# Simbolos que ya perdieron 2 veces en el dia. Un par en caida persistente
# sigue dando "estiramiento" (el filtro lo detecta) pero el precio nunca
# acompania: entra y cae directo al trailing. Se registra por fecha para que
# el veto caduque solo al cambiar el dia.
HERE = os.path.dirname(os.path.abspath(__file__))
VETO_PATH = os.path.join(HERE, "veto_diario.json")


def hoy():
    """Fecha de hoy, evaluada en cada llamada (no congelada al arrancar)."""
    return time.strftime("%Y-%m-%d")


# --- INTERRUPTOR DE CUENTA -------------------------------------------------
# 18/11: TESTNET y REAL comparten ESTE MISMO script. Antes habia un
# cazador_real.py paralelo y la logica se fue divergiendo (armaba con el veto
# vencido, no detectaba cierres, no retiraba setups muertos, moria en silencio).
# Ahora el unico punto que cambia es a que cuenta se le habla: todo lo demas
# (filtros, veto, racha, trailing, vigilante) es literalmente el mismo codigo.
_REAL = "--real" in sys.argv


# claves segun la cuenta elegida: _cfg_keys() ya resuelve el bloque segun
# _REAL, asi que no hace falta pre-cargarlas aqui.


def cargar_veto():
    """Devuelve los simbolos vetados hoy segun veto_diario.json."""
    try:
        d = json.load(open(VETO_PATH, encoding="utf-8"))
        return {k for k, v in d.items() if v.get("fecha") == hoy()}
    except Exception:
        return set()


# --- RACHA GLOBAL (regla: 2 perdidas consecutivas -> tamano CERO) ----------
# El veto de arriba es POR SIMBOLO. Esta es la regla de RACHA: corta el armado
# de CUALQUIER par tras 2 perdidas seguidas y solo se levanta con 2 wins.
# OJO: solo aplica a la cuenta REAL (testnet no tiene saldo que proteger).
RACHA_PATH = os.path.join(HERE, "racha_real.json")


def cargar_racha():
    try:
        d = json.load(open(RACHA_PATH, encoding="utf-8"))
    except Exception:
        d = {"seguidas": 0, "tipo": "win"}
    if d.get("fecha") != hoy():
        return {"seguidas": 0, "tipo": "win"}
    return {"seguidas": int(d.get("seguidas") or 0),
            "tipo": d.get("tipo") or "win"}


def guardar_racha(r):
    r["fecha"] = hoy()
    json.dump(r, open(RACHA_PATH, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)


def registrar_resultado(neto):
    """Llamar con el PnL NETO de un trade cerrado. Devuelve True si el armado
    debe PAUSARSE (2 perdidas seguidas)."""
    r = cargar_racha()
    win = neto > 0
    tipo = "win" if win else "perdida"
    if r["tipo"] == tipo:
        r["seguidas"] += 1
    else:
        r = {"seguidas": 1, "tipo": tipo}
    guardar_racha(r)
    if r["tipo"] == "perdida" and r["seguidas"] >= 2:
        return True
    if r["tipo"] == "win" and r["seguidas"] >= 2:
        guardar_racha({"seguidas": 0, "tipo": "win"})
        return False
    return False


def racha_pausada():
    r = cargar_racha()
    return r["tipo"] == "perdida" and r["seguidas"] >= 2, r


def vetar(symbol, motivo="2 perdidas"):
    """Aniade un simbolo al veto del dia (persistente entre reinicios).

    BUG 18/11: el conteo de 'perdidas' se acumulaba cada vez que el cazador
    arrancaba y re-detectaba el mismo cierre (USUALUSDT salto a 7). El veto
    solo necesita saber si ya supero el umbral, no cuantas veces se recontó.
    """
    try:
        d = json.load(open(VETO_PATH, encoding="utf-8"))
    except Exception:
        d = {}
    ant = d.get(symbol) or {}
    n = int(ant.get("perdidas") or 0) + 1
    d[symbol] = {"fecha": hoy(), "perdidas": n, "motivo": motivo}
    json.dump(d, open(VETO_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return n


# memoria de cierres ya contabilizados (para no vetar dos veces el mismo trade)
_CIERRES_VISTOS = set()
CIERRES_PATH = os.path.join(HERE, "cierres_vistos.json")


def _cargar_vistos():
    """Carga del disco los cierres ya contabilizados (sobrevive reinicios).

    BUG 18/11: sin esto, cada vez que el cazador arrancaba re-detectaba los
    mismos cierres y volvia a sumar a la racha y al veto (USUALUSDT 1 -> 7).
    """
    global _CIERRES_VISTOS
    try:
        d = json.load(open(CIERRES_PATH, encoding="utf-8"))
        _CIERRES_VISTOS = set(d.get("ids") or [])
    except Exception:
        _CIERRES_VISTOS = set()


def _guardar_vistos():
    try:
        json.dump({"ids": sorted(_CIERRES_VISTOS),
                   "fecha": hoy()}, open(CIERRES_PATH, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
    except Exception:
        pass


_cargar_vistos()


def detectar_cierres():
    """Busca trades de cierre con realizedPnl hoy y devuelve [(sym, rpnl)].

    Solo informa los que no se habian visto antes (memoria en disco + en
    memoria), para no vetar el mismo cierre en cada ronda.

    OJO: en la cuenta REAL /fapi/v1/allOrders trae realizedPnl = None, asi que
    ahi se usa /fapi/v1/userTrades (que si lo trae). En testnet allOrders
    funciona, pero userTrades es el endpoint correcto en ambas.
    """
    out = []
    try:
        inicio = int((time.time() - 6 * 3600) * 1000)  # ventana de 6h
    except Exception:
        return out
    try:
        # 18/11: en TESTNET /fapi/v1/allOrders trae realizedPnl = None, asi que
        # el filtro "rpnl == 0 -> continue" descartaba TODOS los cierres y el
        # cazador no registraba PnL (BLESSUSDT -0.285 paso inadvertido). El
        # endpoint correcto en AMBAS cuentas es /fapi/v1/userTrades.
        st, tr = _llamar("/fapi/v1/userTrades",
                         {"startTime": inicio, "limit": 200})
    except Exception:
        return out
    for x in (tr or []):
        if not isinstance(x, dict):
            continue
        # userTrades: cada fila es una ejecucion; el cierre tiene rpnl != 0
        oid = str(x.get("id"))
        rpnl = float(x.get("realizedPnl") or 0)
        if rpnl == 0:
            continue
        if oid in _CIERRES_VISTOS:
            continue
        _CIERRES_VISTOS.add(oid)
        # el 3er elemento es el orderId: sirve para agrupar las ejecuciones
        # parciales de un mismo cierre (BUG 18/11, USUALUSDT 3 parciales).
        out.append((x.get("symbol"), rpnl, str(x.get("orderId") or oid)))
    if out:
        _guardar_vistos()
    return out


def agrupar_cierres(cerrados):
    """Agrupa ejecuciones por ORDER ID y devuelve [(sym, rpnl_total)].

    BUG 18/11: USUALUSDT cerro en 3 ejecuciones parciales (494+466+1040 =
    2000) y cada una sumaba una perdida a la racha. 3 trades reales contaban
    como 6, y la racha salto a 13.

    En /fapi/v1/userTrades cada ejecucion trae el orderId de la orden que la
    genero: las parciales de un mismo cierre comparten orderId. Agrupando por
    orderId contamos TRADES, no ejecuciones.
    """
    grupos = {}
    orden = []
    for item in cerrados:
        sym, rpnl, oid = item[0], item[1], (item[2] if len(item) > 2 else None)
        clave = oid or (sym, rpnl)
        if clave not in grupos:
            grupos[clave] = 0.0
            orden.append((clave, sym))
        grupos[clave] += rpnl
    return [(s, grupos[c]) for c, s in orden]

ESTADO = os.path.normpath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "..", "..", "Temp", "trading_loop_state.json"))
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "cazador_real_log.json" if _REAL else "cazador_log.json")

# simbolos donde revisar algo orders vivas (se lee del estado + lista base)
SIMBOLOS_VIGILADOS = ["AIOTUSDT", "HUMAUSDT", "RAREUSDT", "TACUSDT",
                      "SPACEUSDT", "ARIAUSDT", "NIGHTUSDT", "CROSSUSDT"]

# cuenta (demo-fapi)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def _estado_path():
    return os.path.normpath(ESTADO)


def _firmar(g, path, params=None, method="GET"):
    import hmac
    import hashlib
    import urllib.parse
    # las claves dependen de la cuenta elegida con --real
    K, S = _cfg_keys()
    q = dict(params or {})
    q["timestamp"] = int(time.time() * 1000)
    q["recvWindow"] = 60000
    qs = urllib.parse.urlencode(q)
    sg = hmac.new(S.encode(), qs.encode(), hashlib.sha256).hexdigest()
    return g(path + "?" + qs + "&signature=" + sg, method=method)


def hay_posiciones():
    """True si ya hay posicion o ordenes vivas (incluye algo orders)."""
    try:
        import urllib.request
        import re
        # claves y base segun la cuenta elegida con --real
        K, S = _cfg_keys()
        B = _base()

        def g(url, method="GET"):
            req = urllib.request.Request(url, headers={"X-MBX-APIKEY": K},
                                         method=method)
            return json.loads(urllib.request.urlopen(req, timeout=25).read())

        # EN TESTNET la posicion se lee en /fapi/v2/positionRisk (GET)
        try:
            pos = _firmar(g, B + "/fapi/v2/positionRisk")
        except Exception:
            pos = []
        vivas = [p for p in pos if abs(float(p.get("positionAmt") or 0)) > 0]
        try:
            ords = _firmar(g, B + "/fapi/v1/openOrders")
        except Exception:
            ords = []
        # OJO: /fapi/v1/openOrders NO lista las algo-orders. Sin este chequeo
        # el cazador cree que la cuenta esta vacia y duplica entradas.
        try:
            algos = _firmar(g, B + "/fapi/v1/openAlgoOrders")
        except Exception:
            algos = []
        algos = [a for a in (algos or [])
                 if a.get("algoStatus") in ("NEW", "WAITING", "RUNNING")]
        return bool(vivas) or bool(ords) or bool(algos), vivas, (ords or []) + (algos or [])
    except Exception as e:
        print("  (no pude chequear cuenta: %s)" % str(e)[:60])
        return False, [], []


def vigilar_entrada_y_armar_stop(simbolo, side, qty, cb, max_seg=900):
    """Espera a que la entrada ejecute y entonces arma el trailing stop.

    Binance NO deja armar un TRAILING_STOP_MARKET sin posicion abierta
    (-2021). Por eso el stop se arma AQUI, cuando la posicion ya existe.
    El trailing va SIN activatePrice (ver arma_dos_ordenes).
    """
    import arma_dos_ordenes as ado
    t0 = time.time()
    while time.time() - t0 < max_seg:
        try:
            st, pos = _llamar("/fapi/v2/positionRisk")
            # 18/11: el endpoint a veces devuelve strings (mensajes de error)
            # en la lista. p.get() rompia y el vigilante no podia ver si la
            # entrada ejecuto -> la posicion quedaba SIN trailing.
            mia = [p for p in (pos or [])
                   if isinstance(p, dict)
                   and p.get("symbol") == simbolo
                   and abs(float(p.get("positionAmt") or 0)) > 0]
            if mia:
                amt = abs(float(mia[0].get("positionAmt")))
                print("posicion abierta %s %s qty=%s -> armando stop" %
                      (simbolo, side, amt))
                r = ado.armar_stop_por_movil(simbolo, side, int(amt), cb)
                print("STOP POST-ENTRADA:", json.dumps(r)[:200])
                aid = r.get("algoId") if isinstance(r, dict) else None
                # REGLA DURA: verificar el activatePrice del trailing.
                # Binance lo rellena con el precio del momento y en un SHORT
                # puede quedar por DEBAJO de la entrada -> el stop salta en el
                # primer pinchazo (AKE -0.0604). Si quedo mal, se reubica.
                if aid:
                    time.sleep(2)
                    st, rr = _llamar("/fapi/v1/algoOrder", {"algoId": aid})
                    if isinstance(rr, dict):
                        act = float(rr.get("activatePrice") or 0)
                        st, pxj = _llamar("/fapi/v1/ticker/price",
                                          {"symbol": simbolo})
                        px = float(pxj["price"])
                        mal = False
                        if side == "SHORT" and act > 0 and act < px * 0.999:
                            mal = True
                        if side == "LONG" and act > 0 and act > px * 1.001:
                            mal = True
                        if mal:
                            print("  (activatePrice %.6f quedo mal para %s %.6f"
                                  " -> se reubica)" % (act, side, px))
                            _llamar("/fapi/v1/algoOrder", {"algoId": aid}, "DELETE")
                            nuevo_act = round(px * 1.004, 6) if side == "SHORT" \
                                else round(px * 0.996, 6)
                            r2 = ado.armar_stop_por_movil(
                                simbolo, side, int(amt), cb, nuevo_act)
                            print("STOP REUBICADO:", json.dumps(r2)[:160])
                            if isinstance(r2, dict) and r2.get("algoId"):
                                aid = r2["algoId"]
                                r = r2
                        else:
                            print("  (activatePrice %.6f OK para %s)" % (act, side))
                if aid:
                    try:
                        d = json.load(open(_estado_path(), encoding="utf-8"))
                        d.setdefault("algoIds", []).append(
                            {"algoId": str(aid), "simbolo": simbolo,
                             "side": side, "qty": int(amt),
                             "hora": time.strftime("%Y-%m-%d %H:%M:%S"),
                             "tipo": "stop"})
                        json.dump(d, open(_estado_path(), "w", encoding="utf-8"),
                                  ensure_ascii=False, indent=1)
                    except Exception:
                        pass
                return r
        except Exception as e:
            print("vigilando entrada:", str(e)[:80])
        time.sleep(3)
    print("la entrada no ejecuto en %ds -> no se armo stop" % max_seg)
    return None


def armar(simbolo, side, qty, devz, atr_pct=None):
    """Llama a arma_dos_ordenes.py en el mismo acto.

    atr_pct: el ATR(5m)% del par. Con eso el armador deriva el callbackRate del
    ruido real en vez de usar un valor fijo por devz20.
    """
    ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "arma_dos_ordenes.py")
    print("\n" + "=" * 68)
    print("ARMANDO AHORA: %s %s qty=%s devz20=%s atr=%s"
          % (simbolo, side, qty, devz, atr_pct))
    print("=" * 68)
    import subprocess
    # --real se propaga al armador: es el MISMO interruptor de cuenta.
    extra = ["--real"] if _REAL else []
    cmd = [sys.executable, ruta, simbolo, side, str(qty), str(devz)] + extra
    if atr_pct is not None:
        cmd.append(str(atr_pct))
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    print(p.stdout[-1200:])
    if p.stderr.strip():
        print("ERR:", p.stderr[-400:])
    reg = {"simbolo": simbolo, "side": side, "qty": qty, "devz20": devz,
           "atr_pct": atr_pct,
           "hora": time.strftime("%Y-%m-%d %H:%M:%S"), "rc": p.returncode}
    # 18/11: registrar el contexto de combustible EN EL MOMENTO del armado.
    # Sin esto no se puede validar ningun filtro de flujo despues (medirlo a
    # posteriori con datos presentes no dice nada, como paso con el gate que
    # empeoro: dejo pasar -0.303 y bloqueo +0.243).
    try:
        import scan_paralelo as _sp
        _c = _sp._combustible(simbolo)
        reg["book_ratio"] = _c.get("book_ratio")
        reg["taker_ratio"] = _c.get("taker_ratio")
        reg["combustible"] = _c.get("combustible")
    except Exception as _e:
        reg["combustible_err"] = str(_e)[:80]
    try:
        prev = json.load(open(LOG, encoding="utf-8"))
    except Exception:
        prev = []
    prev.append(reg)
    json.dump(prev, open(LOG, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # registrar los algoIds en el estado (retirar_obsoletas los lee de ahi)
    ids = []
    for linea in (p.stdout or "").splitlines():
        if linea.startswith("ENTRADA:") or linea.startswith("STOP:"):
            try:
                parte = linea.split(":", 1)[1].strip()
                d = json.loads(parte[parte.index("{"):parte.rindex("}") + 1])
                if d.get("algoId"):
                    ids.append(str(d["algoId"]))
            except Exception:
                pass
    if ids:
        try:
            d = json.load(open(_estado_path(), encoding="utf-8"))
            viejos = [str(a.get("algoId") if isinstance(a, dict) else a)
                      for a in (d.get("algoIds") or [])]
            for i in ids:
                if i not in viejos:
                    d.setdefault("algoIds", []).append(int(i))
            json.dump(d, open(_estado_path(), "w", encoding="utf-8"),
                      ensure_ascii=False, indent=1)
            print("algoIds registrados: %s" % ids)
        except Exception as e:
            print("  (no pude registrar algoIds: %s)" % str(e)[:60])
    # BUG 25: si el armador no pudo leer el precio, sale con rc 0 pero sin
    # orden. Hay que devolver rc != 0 para que el cazador NO marque el simbolo
    # como armado y pueda reintentar en la proxima ronda.
    if "sin precio por red" in (p.stdout or ""):
        print("  (el armador no obtuvo precio -> no se armo nada)")
        return 99
    return p.returncode


def _cfg_keys():
    """Claves segun la cuenta: REAL usa cfg_real (el mismo camino que el
    armador), testnet las lee de config.yaml."""
    if _REAL:
        import cfg_real
        return cfg_real.claves()
    import re
    cfg = open(r"C:\Users\jhonv\AppData\Local\hermes\config.yaml",
               encoding="utf-8").read()
    K = re.search(r"BINANCE_API_KEY:\s*([A-Za-z0-9_\-]+)", cfg).group(1)
    S = re.search(r"BINANCE_API_SECRET:\s*([A-Za-z0-9_\-]+)", cfg).group(1)
    return K, S


def _base():
    """URL segun el interruptor de cuenta."""
    if _REAL:
        import cfg_real
        return cfg_real.base()
    return "https://demo-fapi.binance.com"


def _llamar(path, params=None, method="GET"):
    """GET/POST/DELETE firmado. Devuelve (status, datos)."""
    import hmac
    import hashlib
    import urllib.parse
    import urllib.request
    K, S = _cfg_keys()
    q = dict(params or {})
    q["timestamp"] = int(time.time() * 1000)
    q["recvWindow"] = 60000
    qs = urllib.parse.urlencode(q)
    sg = hmac.new(S.encode(), qs.encode(), hashlib.sha256).hexdigest()
    url = _base() + path + "?" + qs + "&signature=" + sg
    req = urllib.request.Request(url, headers={"X-MBX-APIKEY": K}, method=method)
    try:
        d = json.loads(urllib.request.urlopen(req, timeout=25).read())
        return 200, d
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode())
        except Exception:
            return e.code, {}
    except Exception as e:
        return 0, {"ERR": str(e)[:80]}


def retirar_obsoletas():
    """Retira las ordenes armadas cuyo setup ya no es valido.

    Un setup deja de ser valido cuando:
      - la senal de estiramiento se apago: |devz20| < 1.8, o
      - el delta ya revertio (signo opuesto al estiron), o
      - la orden de entrada quedo demasiado lejos del precio (obsoleta).

    TAMBIEN reubica el trigger si el precio ya supero el de entrada (la orden
    quedaria colgada sin ejecutar): si el precio ya paso, se cancela, porque
    entrar ahi es perseguir.
    """
    try:
        d = json.load(open(_estado_path(), encoding="utf-8"))
    except Exception:
        return []
    ids = []
    for a in (d.get("algoIds") or []):
        ids.append(str(a.get("algoId") if isinstance(a, dict) else a))

    # BUG 25: antes solo revisaba los algoIds anotados en el estado. Si el
    # cazador moria justo despues de armar (paso con SOXSUSDT y con BREVUSDT),
    # el id nunca quedaba registrado -> la orden no se revisaba NUNCA y
    # quedaba colgada indefinidamente. Ahora se revisa TODO lo vivo en la
    # cuenta, que es la verdad.
    try:
        vivas = algo_vivas()
        for a in vivas:
            aid = str(a.get("algoId"))
            if aid not in ids:
                ids.append(aid)
    except Exception:
        pass

    retiradas = []
    for aid in ids:
        st, o = _llamar("/fapi/v1/algoOrder", {"algoId": aid})
        if st != 200 or not isinstance(o, dict):
            continue
        if o.get("algoStatus") not in ("NEW", "WAITING", "RUNNING"):
            continue
        sym = o.get("symbol")
        side = o.get("side")
        pos_side = o.get("positionSide")
        tipo = o.get("orderType")
        st2, pxj = _llamar("/fapi/v1/ticker/price", {"symbol": sym})
        px = float(pxj.get("price") or 0) if st2 == 200 else 0.0
        if px <= 0:
            continue

        motivo = None
        if tipo == "STOP_MARKET":
            tp = float(o.get("triggerPrice") or 0)
            if tp <= 0:
                motivo = "trigger invalido"
            elif side == "BUY" and px > tp:
                # el precio ya supero el trigger: la entrada colgaria. Entrar ahi
                # es perseguir -> se retira.
                motivo = "precio ya supero el trigger (obsoleto)"
            elif side == "SELL" and px < tp:
                motivo = "precio ya supero el trigger (obsoleto)"
            else:
                dist = abs(tp / px - 1) * 100
                if dist > 2.0:
                    motivo = "trigger a %.2f%% del precio (obsoleto)" % dist

        if motivo is None:
            # 18/11: las algo orders NO expiran solas. ZHIPUUSDT quedo colgada
            # 55 min (00:13 -> 01:08) con el trigger a 1.2% y la senal viva:
            # ninguna condicion de arriba la tocaba y el cazador se congelaba
            # sin poder armar nada. Tope de vida por edad.
            try:
                ct = int(o.get("createTime") or 0)
                if ct > 1e12:
                    edad = (time.time() * 1000 - ct) / 1000.0
                    if edad > VIDA_ALGO_S:
                        motivo = ("algo order vencida (%.0fs > %ds)"
                                  % (edad, VIDA_ALGO_S))
            except Exception:
                pass

        if motivo is None:
            # la senal sigue viva? se mide con el scanner
            try:
                sp._cargar_ultima()
                m = sp.medir_par(sym)
                if not m.get("error"):
                    estira = (abs(m.get("dev20") or 0) >= sp.MIN_DEV20
                              and abs(m.get("devz20") or 0) >= sp.MIN_DEVZ20)
                    delta_ok = (m.get("direccion") == "LONG"
                                and (m.get("delta1m") or 0) >= 0) or \
                               (m.get("direccion") == "SHORT"
                                and (m.get("delta1m") or 0) <= 0)
                    if not estira:
                        motivo = "estiramiento se apago (devz20 %.2f)" % (
                            m.get("devz20") or 0)
                    elif not delta_ok:
                        motivo = "delta ya revertio (%.3f)" % (
                            m.get("delta1m") or 0)
            except Exception:
                pass

        if motivo:
            st3, r = _llamar("/fapi/v1/algoOrder", {"algoId": aid}, "DELETE")
            print("  RETIRADA %s %s %s -> %s" % (aid, sym, motivo, st3))
            retiradas.append({"algoId": aid, "symbol": sym, "motivo": motivo})

    # limpia los algoIds retiradas del estado
    if retiradas:
        try:
            d = json.load(open(_estado_path(), encoding="utf-8"))
            malos = {str(x["algoId"]) for x in retiradas}
            limpios = []
            for a in (d.get("algoIds") or []):
                aid = str(a.get("algoId") if isinstance(a, dict) else a)
                if aid not in malos:
                    limpios.append(a)
            d["algoIds"] = limpios
            json.dump(d, open(_estado_path(), "w", encoding="utf-8"),
                      ensure_ascii=False, indent=1)
        except Exception:
            pass
    return retiradas


def algo_vivas():
    """Devuelve las algo orders vivas consultando el endpoint real.

    ANTES: leia los algoIds del estado -> si el estado no tenia el id, devolvia
    [] y las ordenes colgadas quedaban vivas para siempre.
    AHORA: /fapi/v1/openAlgoOrders lista todo, sin depender del estado.
    """
    try:
        st, o = _llamar("/fapi/v1/openAlgoOrders")
        if isinstance(o, list):
            # 18/11: a veces el endpoint devuelve una lista con entradas que NO
            # son dicts (strings de error). x.get() rompia con
            # "'str' object has no attribute 'get'" y dejaba la revision de
            # desprotegidas a ciegas. Se filtran solo dicts.
            return [x for x in o
                    if isinstance(x, dict)
                    and x.get("algoStatus") in ("NEW", "WAITING", "RUNNING")]
    except Exception:
        pass
    return []


def ya_armado(simbolo, armados):
    """True si ya hay ordenes vivas o si ya armamos ese simbolo en esta corrida."""
    if simbolo in armados:
        return True
    try:
        ocupado, vivas, ords = hay_posiciones()
        if ocupado:
            return True
    except Exception:
        pass
    return False


def _candado_path():
    """Ruta del candado: separada por cuenta (testnet vs real)."""
    nombre = "cazador_real.lock" if _REAL else "cazador.lock"
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), nombre)


def guardarmaniaco():
    """Guarda atomica: solo UN proceso puede armar a la vez.

    Sin esto, dos cazadores (o un cazador + el loop) pueden escanear, los dos
    ver 'cuenta vacia' y armar dos veces. El candado se crea con O_EXCL, asi
    que es atomico a nivel de filesystem.
    """
    import errno
    ruta = _candado_path()
    try:
        fd = os.open(ruta, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        return True
    except OSError as e:
        if e.errno == errno.EEXIST:
            # si el dueno murio, el candado queda huerfano: se limpia si es viejo
            try:
                edad = time.time() - os.path.getmtime(ruta)
            except Exception:
                edad = 9999
            if edad > 600:
                try:
                    os.remove(ruta)
                    return guardarmaniaco()
                except Exception:
                    pass
            return False
        return False


def soltar_candado():
    try:
        os.remove(_candado_path())
    except Exception:
        pass


def main():
    qty = "2000"
    max_seg = 900
    # 17/11: antes 120, con lo que de ~487 pares solo se miraban 120 (25%).
    # 0 = universo completo. Solo recortar si se pide explicito con --limit.
    limit = 0
    args = sys.argv[1:]
    i = 0
    while i < len(args):
        if args[i] == "--qty" and i + 1 < len(args):
            qty = args[i + 1]; i += 2
        elif args[i] == "--max-seg" and i + 1 < len(args):
            max_seg = int(args[i + 1]); i += 2
        elif args[i] == "--limit" and i + 1 < len(args):
            limit = int(args[i + 1]); i += 2
        else:
            i += 1

    print("cazador%s: qty=%s max=%ds limit=%d"
          % (" REAL" if _REAL else "", qty, max_seg, limit))
    # cada cuenta tiene su propio candado: si no, arrancar el REAL frenaria al
    # de testnet (o al reves) por un archivo compartido.
    if not guardarmaniaco():
        print("ya hay otro cazador corriendo (candado) -> salgo")
        return
    armados = set()
    # VETO DIARIO: simbolos que ya perdieron 2 veces hoy. Se lee de un archivo
    # para que persista entre reinicios del cazador.
    # SIN_VETO=1 (18/11, pedido del usuario): opera...[truncated]
    # SIN_VETO=1 (18/11, pedido del usuario): operar sin vetar ningun simbolo.
    if os.environ.get("SIN_VETO") == "1":
        veto = set()
        print("cazador%s: VETO DESACTIVADO (SIN_VETO=1)"
              % (" REAL" if _REAL else ""))
    else:
        try:
            veto = json.load(open(VETO_PATH, encoding="utf-8"))
            veto = {k for k, v in veto.items() if v.get("fecha") == hoy()}
        except Exception:
            veto = set()
        print("cazador%s: veto hoy = %s"
              % (" REAL" if _REAL else "", sorted(veto) or "ninguno"))
    try:
        _ciclo(qty, max_seg, limit, armados, veto)
    except Exception as e:
        # REGLA DURA: el cazador NO debe morir por una excepcion no prevista.
        # Se reporta y se sale liberando el candado (el loop lo reinicia).
        print("cazador: excepcion no prevista -> %s" % str(e)[:120])
    finally:
        soltar_candado()
        print("cazador: candado liberado")


def asegurar_desprotegidas():
    """BUG 19/24: repara posiciones abiertas que se quedaron sin trailing.

    El cazador puede morir (kill, expiracion de max_seg, excepcion) justo
    despues de colocar la entrada y antes de armar el stop. La posicion queda
    abierta y desprotegida SIN aviso. El 17/11 BREVUSDT LONG +3.40 quedo asi.

    Aqui se detecta y se arregla solo: por cada posicion viva, si no hay una
    TRAILING_STOP_MARKET que la cubra, se arma una con la qty real de la
    posicion. No toca las que ya estan cubiertas (no duplica).
    """
    try:
        st, pos = _llamar("/fapi/v2/positionRisk")
        vivas = [p for p in (pos or [])
                 if isinstance(p, dict)
                 and abs(float(p.get("positionAmt") or 0)) > 0]
        if not vivas:
            return 0
        cubiertas = set()
        por_par = {}
        for a in algo_vivas():
            if a.get("orderType") == "TRAILING_STOP_MARKET":
                q = abs(float(a.get("quantity") or 0))
                cubiertas.add((a.get("symbol"), a.get("positionSide"), q))
                clave = (a.get("symbol"), a.get("positionSide"), q)
                ant = por_par.get(clave)
                # DEDUPE: si hay dos trailing identicos para la misma posicion
                # (paso el 17/11 con BREVUSDT), se queda el mas reciente y se
                # retira el viejo. Dos reduceOnly por el mismo importe pueden
                # pelearse al disparar.
                ct = int(a.get("createTime") or 0)
                if ant is None or ct > ant[0]:
                    por_par[clave] = (ct, a.get("algoId"))
                else:
                    try:
                        _llamar("/fapi/v1/algoOrder",
                                {"algoId": a.get("algoId")}, "DELETE")
                        print("  (trailing duplicado %s retirado)" % a.get("algoId"))
                    except Exception:
                        pass
        import arma_dos_ordenes as ado
        fijadas = 0
        for p in vivas:
            sym = p.get("symbol")
            side = p.get("positionSide")
            amt = abs(float(p.get("positionAmt")))
            ya = any(s == sym and l == side and abs(q - amt) < 1e-6
                     for (s, l, q) in cubiertas)
            if ya:
                continue
            print("[%s] POSICION DESPROTEGIDA %s %s qty=%s -> armando trailing"
                  % (time.strftime("%H:%M:%S"), sym, side, amt))
            r = ado.armar_stop_por_movil(sym, side, int(amt), 1.0, activate=None)
            aid = r.get("algoId") if isinstance(r, dict) else None
            if aid:
                fijadas += 1
                print("  -> asegurado con algoId %s" % aid)
                try:
                    d = json.load(open(_estado_path(), encoding="utf-8"))
                    d.setdefault("algoIds", []).append(
                        {"algoId": str(aid), "simbolo": sym, "side": side,
                         "qty": int(amt),
                         "hora": time.strftime("%Y-%m-%d %H:%M:%S"),
                         "tipo": "stop-automatico"})
                    json.dump(d, open(_estado_path(), "w", encoding="utf-8"),
                              ensure_ascii=False, indent=1)
                except Exception:
                    pass
            else:
                print("  -> NO se pudo asegurar: %s" % str(r)[:120])
        return fijadas
    except Exception as e:
        print("  (no pude revisar desprotegidas: %s)" % str(e)[:70])
        return 0


def diagnosticar_candidatos(ok, veto):
    """Muestra candidatos y por que NO pasan. Evidencia que el ATR si se calcula.

    18/11: sin esto no habia forma de saber si el filtro ATR estaba trabajando.
    """
    import scan_paralelo as sp
    # cuantos pasan cada filtro por separado (evidencia de que el ATR si se mide)
    n_atr_ok = sum(1 for r in ok if r.get("atr_ok"))
    n_atr_fuera = len(ok) - n_atr_ok
    n_spike = sum(1 for r in ok if r.get("pasa_spike"))
    n_vwap = sum(1 for r in ok if r.get("pasa_vwap"))
    print("  DIAG: %d pares · ATR ok %d · ATR fuera %d · spike %d · vwap %d"
          % (len(ok), n_atr_ok, n_atr_fuera, n_spike, n_vwap))
    # los que pasan spike pero mueren en VWAP, con su ATR (los candidatos reales)
    cand = [r for r in ok if r.get("pasa_spike") and not r.get("pasa_vwap")]
    cand.sort(key=lambda z: -(abs(z.get("devz20") or 0)))
    for r in cand[:5]:
        atr = r.get("atr_pct")
        if atr is None:
            motivo = "sin ATR"
        elif not r.get("atr_ok"):
            motivo = "ATR FUERA (max 1.0%%)" if atr > 1.0 else "ATR bajo (min 0.05%%)"
        elif not r.get("delta_resiste"):
            motivo = "delta no resiste"
        else:
            motivo = "devz20 bajo"
        print("    CAND %s devz20=%s ATR=%s cb=%s -> %s"
              % (r.get("symbol"), r.get("devz20"), atr,
                 r.get("cb_por_atr"), motivo))
    # los que pasan VWAP pero mueren en spike
    casi = [r for r in ok if r.get("pasa_vwap") and not r.get("pasa_spike")]
    casi.sort(key=lambda z: -(abs(z.get("devz20") or 0)))
    for r in casi[:3]:
        print("    CASI %s devz20=%s ATR=%s -> le falto spike"
              % (r.get("symbol"), r.get("devz20"), r.get("atr_pct")))
    # rango de ATR medido, para confirmar que el filtro tiene donde cortar
    atrs = [r.get("atr_pct") for r in ok if r.get("atr_pct") is not None]
    if atrs:
        lo = min(atrs)
        hi = max(atrs)
        s_lo = [r["symbol"] for r in ok if r.get("atr_pct") == lo][0]
        s_hi = [r["symbol"] for r in ok if r.get("atr_pct") == hi][0]
        print("  ATR%% min %.3f (%s) · max %.3f (%s)" % (lo, s_lo, hi, s_hi))


def _ciclo(qty, max_seg, limit, armados, veto=None):
    if veto is None:
        veto = set()
    t0 = time.time()
    ronda = 0
    while time.time() - t0 < max_seg:
        ronda += 1
        # BUG 19/24: antes de decidir nada, repara lo que haya quedado abierto
        # y sin trailing de una corrida anterior. Sin esto, una posicion puede
        # quedar desprotegida horas sin que nadie la mire.
        try:
            n = asegurar_desprotegidas()
            if n:
                print("[%s] se aseguraron %d posicion(es) desprotegidas"
                      % (time.strftime("%H:%M:%S"), n))
        except Exception:
            pass
        try:
            ocupado, vivas, ords = hay_posiciones()
        except Exception:
            ocupado = False
        if ocupado:
            print("[%s] ya hay posicion/ordenes: %d pos, %d ord -> no armo"
                  % (time.strftime("%H:%M:%S"), len(vivas), len(ords)))
            time.sleep(20)
            continue

        # VETO: si una posicion acabo de cerrar con perdida, se aniade el
        # simbolo al veto del dia. Sin esto, un par en caida persistente vuelve
        # a dar "estiramiento" y el cazador re-entra una y otra vez.
        # SIN_VETO=1 (18/11): no vetar nada, solo informar el cierre.
        try:
            cerrados = agrupar_cierres(detectar_cierres())
            for sym, rpnl in cerrados:
                if rpnl < 0:
                    if os.environ.get("SIN_VETO") == "1":
                        print("[%s] %s cerro PERDIENDO (%.4f) -> SIN VETO"
                              % (time.strftime("%H:%M:%S"), sym, rpnl))
                    else:
                        n = vetar(sym)
                        veto.add(sym)
                        # RACHA: 2 perdidas seguidas -> tamano CERO (solo REAL)
                        pausa = registrar_resultado(rpnl) if _REAL else False
                        print("[%s] VETO %s (%d perdidas hoy, ultimo %.4f)%s"
                              % (time.strftime("%H:%M:%S"), sym, n, rpnl,
                                 "  -> RACHA PAUSADA" if pausa else ""))
                    # REGLA DE MODO (19/11): perdedora -> TESTNET.
                    try:
                        import modo_automatico as ma
                        ca, mo = ma.aplicar_regla_modo(rpnl, qty=qty)
                        if ca:
                            print("[%s] MODO: ahora %s" %
                                  (time.strftime("%H:%M:%S"), mo.upper()))
                    except Exception as _me:
                        print("  (no pude aplicar la regla de modo: %s)"
                              % str(_me)[:70])
                else:
                    # FIX 20: si el trade cerro GANADOR, el simbolo puede volver
                    # a operarse. 'armados' nacio para evitar duplicar una orden
                    # en curso, no para vetar una senal que funciono. BREVUSDT
                    # gano +2.51 y quedo 6 rondas bloqueado sin poder re-entrar.
                    if _REAL:
                        registrar_resultado(rpnl)
                    # REGLA DE MODO (19/11): ganadora -> REAL.
                    try:
                        import modo_automatico as ma
                        ca, mo = ma.aplicar_regla_modo(rpnl, qty=qty)
                        if ca:
                            print("[%s] MODO: ahora %s" %
                                  (time.strftime("%H:%M:%S"), mo.upper()))
                    except Exception as _me:
                        print("  (no pude aplicar la regla de modo: %s)"
                              % str(_me)[:70])
                    if sym in armados:
                        armados.discard(sym)
                        print("[%s] %s cerro GANANDO (%.4f) -> puede re-entrar"
                              % (time.strftime("%H:%M:%S"), sym, rpnl))
        except Exception:
            pass

        # las algo orders NO aparecen en openOrders: se chequean aparte
        try:
            vivas_algo = algo_vivas()
            if vivas_algo:
                # primero retira las que ya no son validas (setup vencido)
                ret = retirar_obsoletas()
                if ret:
                    print("[%s] retire %d ordenes vencidas"
                          % (time.strftime("%H:%M:%S"), len(ret)))
                vivas_algo = algo_vivas()
            if vivas_algo:
                # BUG 25: antes este 'continue' se comia tambien la limpieza.
                # Con una entrada condicional colgada y el precio lejos del
                # trigger (SOXSUSDT: trig 54.11, precio 56.98), el cazador se
                # pasaba 20 min en "ya hay ordenes -> no armo" sin jamas
                # retirarla: quedaba colgada para siempre.
                # Solo se perdona la espera si la orden sigue siendo valida.
                obsoletas = retirar_obsoletas()
                vivas_algo = algo_vivas()
                if not vivas_algo:
                    continue
                print("[%s] ya hay %d algo orders vivas -> no armo"
                      % (time.strftime("%H:%M:%S"), len(vivas_algo)))
                time.sleep(20)
                continue
        except Exception as e:
            print("  (no pude chequear algo orders: %s)" % str(e)[:60])

        # REGLA DURA: _cargar_ultima() y universo() hacen llamadas HTTP propias.
        # Si la red falla ahi, no debe matar el cazador (mismo espiritu que el
        # escaneo en paralelo).
        try:
            sp._cargar_ultima()
            # ABANICO COMPLETO (17/11): [:limit] con limit chico descartaba
            # pares SIN MIRARLOS. 0 = universo completo (~487).
            pares = sp.universo()
            if limit and limit > 0 and limit < len(pares):
                pares = pares[:limit]
        except Exception as e:
            print("  (no pude cargar el universo: %s -> reintento)" % str(e)[:70])
            time.sleep(20)
            continue
        from concurrent.futures import ThreadPoolExecutor
        # REGLA DURA: un timeout de red NO debe matar el cazador. Si el escaneo
        # falla (SSL handshake, etc.), se reintenta en la proxima ronda.
        try:
            with ThreadPoolExecutor(max_workers=sp.HILOS) as ex:
                res = list(ex.map(sp.medir_par, pares))
        except Exception as e:
            print("  (escaneo fallo por red: %s -> reintento en la proxima ronda)"
                  % str(e)[:70])
            time.sleep(20)
            continue
        ok = [r for r in res if not r.get("error")]
        # VETO: simbolos que ya perdieron 2 veces el mismo dia. Un par en caida
        # persistente sigue dando "estiramiento" y el filtro lo detecta, pero
        # el precio nunca acompana. BLESSUSDT perdio 2 veces el 17/11.
        ambos = sorted([r for r in ok if r["pasa_ambos"]
                        and r["symbol"] not in veto],
                       key=lambda z: -abs(z.get("devz20") or 0))
        print("[%s] ronda %d: %d pares, PASAN AMBOS: %d %s"
              % (time.strftime("%H:%M:%S"), ronda, len(ok), len(ambos),
                 [r["symbol"] for r in ambos[:3]]))
        # --- DIAGNOSTICO (18/11): mues...[truncated]
        diagnosticar_candidatos(ok, veto)
        # RACHA (solo REAL): 2 perdidas consecutivas -> tamano CERO. Sin esto,
        # el cazador seguia armando tras FHEUSDT + PIPPINUSDT perdidos.
        # SIN_VETO=1 (18/11): la pausa queda desactivada, se informa igual.
        if _REAL and os.environ.get("SIN_VETO") != "1":
            pausa, rch = racha_pausada()
            if pausa:
                print("[%s] RACHA PAUSADA (%d perdidas seguidas) -> NO armo "
                      "hasta 2 wins" % (time.strftime("%H:%M:%S"),
                                       rch["seguidas"]))
                time.sleep(60)
                continue

        for r in ambos:
            if r["symbol"] in armados:
                continue
            # re-chequeo inmediato: si en lo que tardo el escaneo ya hay posicion,
            # NO armo (evita la duplicacion que lleno BLESSUSDT de 6000).
            try:
                oc, vv, oo = hay_posiciones()
                if oc:
                    print("  (aparecio una posicion mientras armabamos: %d pos, "
                          "%d ord -> no armo)" % (len(vv), len(oo)))
                    armados.add(r["symbol"])
                    continue
            except Exception:
                pass
            # FIX 18/11: NO marcar como armado antes de armar. Si el armado falla
            # (DNS, red), el simbolo quedaba en 'armados' y no se reintentaba
            # nunca: MVLLUSDT se perdio asi. Ahora se marca solo si rc == 0.
            rc = armar(r["symbol"], r["direccion"], qty, r.get("devz20"),
                       r.get("atr_pct"))
            if rc == 0:
                armados.add(r["symbol"])
            # vigila la entrada y arma el stop en cuanto la posicion exista.
            # SIN sleep: la velocidad importa, el stop debe quedar puesto ya.
            # tope de 180s: si la entrada no disparo en ese lapso, se cancela y
            # el cazador vuelve a escanear (no se queda bloqueado).
            try:
                # max_seg 420 (no 180): el 17/11 la entrada disparó a los 184s,
                # justo CUATRO segundos después de que el vigilante se rindiera.
                # La posición quedó abierta y sin trailing (Bug 19). Con 420s
                # hay margen de sobra para que el precio llegue al trigger.
                vigilar_entrada_y_armar_stop(r["symbol"], r["direccion"],
                                             qty, 1.0, max_seg=420)
            except Exception as e:
                print("no se pudo vigilar la entrada:", str(e)[:80])
            # si la entrada nunca disparo, se cancela para no dejarla colgada
            try:
                st, pos = _llamar("/fapi/v2/positionRisk")
                mia = [p for p in (pos or [])
                       if p.get("symbol") == r["symbol"]
                       and abs(float(p.get("positionAmt") or 0)) > 0]
                if not mia:
                    print("la entrada no disparo -> se cancela para seguir escaneando")
                    for a in algo_vivas():
                        if a.get("symbol") == r["symbol"]:
                            _llamar("/fapi/v1/algoOrder",
                                    {"algoId": a.get("algoId")}, "DELETE")
            except Exception:
                pass
            # tras armar, se duerme un tramo: la senal ya se consumo
            time.sleep(60)
            # NO salir: el cazador debe seguir escaneando hasta agotar max_seg.
            # Antes habia un 'return' aqui y el proceso moria tras UNA entrada,
            # dejando al loop sin vigilante hasta el proximo reinicio manual.
            continue
        time.sleep(20)
    print("cazador: fin de tiempo (%ds) sin senal" % max_seg)


if __name__ == "__main__":
    main()
