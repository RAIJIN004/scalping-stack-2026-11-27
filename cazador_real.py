"""cazador_real.py - cazador de Binance Futures REAL.

Delgado a proposito: la logica de armado (entrada condicional + trailing,
Fix 21, reintento -2021, callbackRate adaptativo, recorte por maxQty) vive en
arma_dos_ordenes.py, IGUAL que en testnet. Aqui solo se decide CUANDO y CUANTO,
y se llama al mismo ejecutable con --real.

Por que existe este archivo aparte: en real cambia el DINERO disponible, no la
estrategia. Antes habia una segunda implementacion de la logica de armado que
se quedo desactualizada (sin Fix 21, sin reintento -2021, callbackRate
distinto). Con esta separacion eso no puede volver a pasar.

Uso:
    python cazador_real.py --max-seg 14400 --limit 250
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import cfg_real as cr
import scan_paralelo as sp

VETO_PATH = os.path.join(HERE, "veto_diario.json")
LOG = os.path.join(HERE, "cazador_real_log.json")
ESTADO = os.path.join(HERE, "estado_real.json")
def hoy():
    """Fecha de hoy, evaluada EN CADA LLAMADA.

    18/11: antes era una constante (HOY = strftime(...)) evaluada una sola vez
    al arrancar. Un cazador que cruzaba medianoche se quedaba con la fecha de
    ayer y seguia aplicando el veto/racha del dia anterior (bloqueo ZKPUSDT
    con una racha del 17/11 estando ya el 18/11).
    """
    return time.strftime("%Y-%m-%d")


# Los puntos que comparan fechas llaman a hoy(), no a una constante congelada.
LOCK = os.path.join(HERE, "cazador_real.lock")

# ejecutable unico de armado (compartido con testnet)
ARMADOR = os.path.join(HERE, "arma_dos_ordenes.py")


# --- VETO DIARIO -----------------------------------------------------------
def cargar_veto():
    try:
        d = json.load(open(VETO_PATH, encoding="utf-8"))
        return {k for k, v in d.items() if v.get("fecha") == hoy()}
    except Exception:
        return set()


def vetar(sym, motivo="2 perdidas"):
    try:
        d = json.load(open(VETO_PATH, encoding="utf-8"))
    except Exception:
        d = {}
    ant = d.get(sym) or {}
    n = int(ant.get("perdidas") or 0) + 1
    d[sym] = {"fecha": hoy(), "perdidas": n, "motivo": motivo}
    json.dump(d, open(VETO_PATH, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    return n


# --- RACHA GLOBAL (regla: 2 perdidas consecutivas -> tamano CERO) ----------
# OJO: el veto de arriba es POR SIMBOLO. Esta es la regla de RACHA, que corta
# el armado de CUALQUIER par tras 2 perdidas seguidas y solo se levanta con
# 2 wins seguidos. Persiste en racha.json para sobrevivir reinicios.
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
    debe PAUSARSE (2 perdidas seguidas) y False si debe seguir."""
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
        # 2 wins seguidos -> se levanta la pausa
        guardar_racha({"seguidas": 0, "tipo": "win"})
        return False
    return False


def racha_pausada():
    r = cargar_racha()
    return r["tipo"] == "perdida" and r["seguidas"] >= 2, r


# --- deteccion de cierres (espejo de testnet) ------------------------------
_CIERRES_VISTOS = set()
CIERRES_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "cierres_vistos.json")


def _cargar_vistos():
    """Carga los cierres ya contabilizados para no re-detectarlos al reiniciar."""
    global _CIERRES_VISTOS
    try:
        d = json.load(open(CIERRES_PATH, encoding="utf-8"))
        _CIERRES_VISTOS = set(d.get("ids") or [])
    except Exception:
        _CIERRES_VISTOS = set()


def _guardar_vistos():
    try:
        json.dump({"ids": sorted(_CIERRES_VISTOS)},
                  open(CIERRES_PATH, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
    except Exception:
        pass


_cargar_vistos()


def detectar_cierres():
    """Busca trades de cierre con realizedPnl en las ultimas 6h.

    Es el espejo de la version testnet. Sin esto, el cazador REAL no sabia
    cuando un trade habia cerrado: el veto por perdidas y la racha solo se
    actualizaban a mano. Devuelve [(sym, rpnl)] sin repetir.
    """
    out = []
    # FIX 27/11: faltaba definir 'inicio' -> NameError silencioso.
    inicio = int(time.mktime(time.strptime(
        time.strftime("%Y-%m-%d 00:00:00"), "%Y-%m-%d %H:%M:%S")) * 1000)
    try:
        # 18/11: la ventana de 6h se tragaba los cierres del dia anterior cuando
        # el cazador cruzaba medianoche (re-detecto las 4 perdidas del 17/11 y
        # volvio a pausar en el 18/11). La ventana arranca en el...[truncated]
        # (comprobado el 17/11: 10 ordenes, todas con rpnl nulo). Con eso el
        # detector nunca veia un cierre. /fapi/v1/userTrades SI trae el PnL
        # por ejecucion, que es la verdad.
        st, tr = cr.llamar("/fapi/v1/userTrades",
                           {"startTime": inicio, "limit": 500})
    except Exception:
        return out
    for x in (tr or []):
        if not isinstance(x, dict):
            continue
        if x.get("status") not in (None, "FILLED"):
            continue
        oid = x.get("id") or x.get("orderId")
        if oid in _CIERRES_VISTOS:
            continue
        rpnl = float(x.get("realizedPnl") or 0)
        if rpnl == 0:
            continue
        _CIERRES_VISTOS.add(oid)
        _guardar_vistos()
        out.append((x.get("symbol"), rpnl))
    return out


def procesar_cierres(armados, veto):
    """Actualiza veto y racha con los cierres recientes. Devuelve True si algo
    cambio (para que el caller lo sepa).

    - Perdida -> vetar el simbolo (2 perdidas = veto hasta manana) y sumar a
      la racha de perdidas.
    - Ganador -> quitar el simbolo de 'armados' (puede re-entrar) y sumar a
      la racha de wins (2 wins levantan la pausa).
    """
    cambio = False
    try:
        cerrados = detectar_cierres()
    except Exception:
        return cambio
    # Agrupar por simbolo: un cierre con trailing puede tener varias fills
    # (TRUMPUSDT tuvo 2: -0.0788 y -0.0230). La regla de modo debe ver el NETO.
    neto_por_sym = {}
    for sym, rpnl in cerrados:
        neto_por_sym[sym] = neto_por_sym.get(sym, 0) + rpnl
    for sym, rpnl in neto_por_sym.items():
        if rpnl < 0:
            n = vetar(sym)
            veto.add(sym)
            registrar_resultado(rpnl)
            cambio = True
            print("[%s] VETO %s (%d perdidas hoy, ultimo %.4f)"
                  % (time.strftime("%H:%M:%S"), sym, n, rpnl))
        else:
            registrar_resultado(rpnl)
            cambio = True
            if sym in armados:
                armados.discard(sym)
                print("[%s] %s cerro GANANDO (%.4f) -> puede re-entrar"
                      % (time.strftime("%H:%M:%S"), sym, rpnl))
        # REGLA DE MODO (19/11, conectada 27/11): ganador->REAL,
        # perdedor->TESTNET. Antes este cazador NUNCA la llamaba.
        try:
            import modo_automatico as ma
            ma.aplicar_regla_modo(rpnl)
        except Exception as e:
            print("  (no pude aplicar regla de modo: %s)" % str(e)[:70])
    return cambio


# --- cuenta ----------------------------------------------------------------
algo_vivas = cr.algo_vivas


def hay_posiciones():
    """(ocupado, posiciones, ordenes) consultando la cuenta REAL."""
    try:
        st, pos = cr.llamar("/fapi/v2/positionRisk")
        vivas = []
        if st == 200:
            vivas = [p for p in (pos or [])
                     if abs(float(p.get("positionAmt") or 0)) > 0]
        st, ords = cr.llamar("/fapi/v1/openOrders")
        oo = ords if (st == 200 and isinstance(ords, list)) else []
        algos = algo_vivas()
        return bool(vivas) or bool(oo) or bool(algos), vivas, oo + algos
    except Exception as e:
        print("  (no pude chequear cuenta real: %s)" % str(e)[:70])
        return False, [], []


# --- limpieza de ordenes obsoletas -----------------------------------------
def retirar_obsoletas():
    """Retira las ordenes armadas cuyo setup ya no es valido.

    Un setup deja de ser valido cuando:
      - la senal de estiramiento se apago: |devz20| < 1.8, o
      - el delta ya revertio (signo opuesto al estiron), o
      - la orden de entrada quedo demasiado lejos del precio (obsoleta).

    17/11: la version REAL solo retiraba por precio. Se alinea con la de
    testnet (cazador_entradas.py), que ademas RE-MIDE el setup y retira la
    orden si el estiramiento se apago o el delta reverso. Sin eso, una orden
    cuyo setup murio seguia colgada hasta que el precio la tocara.
    """
    quito = []
    for a in algo_vivas():
        if a.get("orderType") != "STOP_MARKET":
            continue
        sym = a.get("symbol")
        side = a.get("side")
        st, pxj = cr.llamar("/fapi/v1/ticker/price", {"symbol": sym})
        px = float(pxj.get("price") or 0) if st == 200 else 0.0
        tp = float(a.get("triggerPrice") or 0)
        if px <= 0 or tp <= 0:
            continue
        motivo = None
        if side == "BUY" and px > tp:
            motivo = "precio supero el trigger"
        elif side == "SELL" and px < tp:
            motivo = "precio supero el trigger"
        elif abs(tp / px - 1) * 100 > 2.0:
            motivo = "trigger a %.2f%% del precio" % (abs(tp / px - 1) * 100)

        # ¿el setup sigue vivo? Si no, se retira igual (como en testnet).
        if motivo is None:
            try:
                sp._cargar_ultima()
                m = sp.medir_par(sym)
                if not m.get("error"):
                    estira = (abs(m.get("dev20_pct") or 0) >= sp.MIN_DEV20
                              and abs(m.get("devz20") or 0) >= sp.MIN_DEVZ20)
                    delta_ok = (m.get("direccion") == "LONG"
                                and (m.get("delta_1m_pct") or 0) >= 0) or \
                               (m.get("direccion") == "SHORT"
                                and (m.get("delta_1m_pct") or 0) <= 0)
                    if not estira:
                        motivo = "estiramiento se apago (devz20 %.2f)" % (
                            m.get("devz20") or 0)
                    elif not delta_ok:
                        motivo = "delta ya revertio (%.3f)" % (
                            m.get("delta_1m_pct") or 0)
            except Exception:
                pass

        if motivo:
            st, r = cr.llamar("/fapi/v1/algoOrder",
                              {"algoId": a.get("algoId")}, "DELETE")
            if st == 200:
                quito.append((sym, motivo))
                print("  (obsoleta %s: %s -> retirada)" % (sym, motivo))
    return quito


# --- armado (delega en arma_dos_ordenes.py --real) -------------------------
def armar(simbolo, side, qty, devz):
    """Llama al MISMO armador de testnet, con --real.

    Ahi estan el Fix 21 (trigger de SHORT por debajo del precio), el reintento
    -2021 con colchon creciente, el callbackRate segun retroceso_tipico y el
    recorte por maxQty de MARKET_LOT_SIZE. No se reimplementa nada aqui.
    """
    import subprocess
    print("\n" + "=" * 68)
    print("ARMANDO REAL: %s %s qty=%s devz20=%s" % (simbolo, side, qty, devz))
    print("=" * 68)
    p = subprocess.run([sys.executable, ARMADOR, simbolo, side, str(qty),
                        str(devz), "--real"],
                       capture_output=True, text=True, timeout=180)
    print(p.stdout[-1500:])
    if p.stderr.strip():
        print("ERR:", p.stderr[-400:])
    reg = {"simbolo": simbolo, "side": side, "qty": qty, "devz20": devz,
           "hora": time.strftime("%Y-%m-%d %H:%M:%S"), "rc": p.returncode}
    try:
        prev = json.load(open(LOG, encoding="utf-8"))
    except Exception:
        prev = []
    prev.append(reg)
    json.dump(prev, open(LOG, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    return p.returncode


def vigilar_y_stop(simbolo, side, qty, max_seg=420):
    """Espera la ejecucion y arma el trailing con el MISMO armador.

    Se invoca arma_dos_ordenes.py --real en modo 'solo stop': con la posicion
    ya abierta, el armador coloca el TRAILING_STOP_MARKET. Se verifica el
    activatePrice y se reubica si Binance lo relleno mal.
    """
    import subprocess
    t0 = time.time()
    while time.time() - t0 < max_seg:
        try:
            st, pos = cr.llamar("/fapi/v2/positionRisk")
            mia = []
            if st == 200:
                mia = [p for p in (pos or [])
                       if p.get("symbol") == simbolo
                       and abs(float(p.get("positionAmt") or 0)) > 0]
            if mia:
                amt = abs(float(mia[0].get("positionAmt")))
                print("posicion abierta %s %s qty=%s -> armando stop"
                      % (simbolo, side, amt))
                p = subprocess.run([sys.executable, ARMADOR, simbolo, side,
                                    str(amt), "0", "--real", "--solo-stop"],
                                   capture_output=True, text=True, timeout=180)
                print(p.stdout[-900:])
                aid = None
                for linea in (p.stdout or "").splitlines():
                    if linea.startswith("STOP:"):
                        try:
                            parte = linea.split(":", 1)[1].strip()
                            d = json.loads(parte[parte.index("{"):parte.rindex("}") + 1])
                            aid = d.get("algoId")
                        except Exception:
                            pass
                if aid:
                    time.sleep(2)
                    st, rr = cr.llamar("/fapi/v1/algoOrder", {"algoId": aid})
                    if isinstance(rr, dict):
                        act = float(rr.get("activatePrice") or 0)
                        px = cr.precio(simbolo) or 0
                        mal = False
                        if side == "SHORT" and act > 0 and act < px * 0.999:
                            mal = True
                        if side == "LONG" and act > 0 and act > px * 1.001:
                            mal = True
                        if mal:
                            print("  (activatePrice %.6f mal -> se reubica)" % act)
                            cr.llamar("/fapi/v1/algoOrder",
                                      {"algoId": aid}, "DELETE")
                            nuevo = (round(px * 1.004, 6) if side == "SHORT"
                                     else round(px * 0.996, 6))
                            st2, r2 = cr.llamar("/fapi/v1/algoOrder",
                                                {"algoType": "CONDITIONAL",
                                                 "symbol": simbolo,
                                                 "side": "SELL" if side == "LONG" else "BUY",
                                                 "positionSide": side,
                                                 "type": "TRAILING_STOP_MARKET",
                                                 "quantity": str(amt),
                                                 "callbackRate": "1.0",
                                                 "timeInForce": "GTC",
                                                 "activatePrice": str(nuevo)},
                                                "POST")
                            print("STOP REUBICADO:", json.dumps(r2, ensure_ascii=False)[:160])
                try:
                    d = json.load(open(ESTADO, encoding="utf-8"))
                    d.setdefault("algoIds", []).append(
                        {"algoId": str(aid), "simbolo": simbolo, "side": side,
                         "qty": amt,
                         "hora": time.strftime("%Y-%m-%d %H:%M:%S")})
                    json.dump(d, open(ESTADO, "w", encoding="utf-8"),
                              ensure_ascii=False, indent=1)
                except Exception:
                    pass
                return True
        except Exception as e:
            print("vigilando:", str(e)[:70])
        time.sleep(3)
    print("la entrada no ejecuto en %ds -> no se armo stop" % max_seg)
    return False


def asegurar_desprotegidas():
    """Repara posiciones abiertas sin trailing (el Bug 19/24 de testnet).

    Mismo espiritu que la version de testnet: si el cazador muere entre la
    entrada y el stop, la posicion queda desprotegida. Aqui se detecta y se
    asegura con el armador comun.
    """
    import subprocess
    try:
        st, pos = cr.llamar("/fapi/v2/positionRisk")
        vivas = [p for p in (pos or [])
                 if abs(float(p.get("positionAmt") or 0)) > 0]
        if not vivas:
            return 0
        cubiertas = set()
        for a in algo_vivas():
            if a.get("orderType") == "TRAILING_STOP_MARKET":
                cubiertas.add((a.get("symbol"), a.get("positionSide"),
                               abs(float(a.get("quantity") or 0))))
        fijadas = 0
        for p in vivas:
            sym = p.get("symbol")
            side = p.get("positionSide")
            amt = abs(float(p.get("positionAmt")))
            if (sym, side, amt) in cubiertas:
                continue
            print("[%s] POSICION DESPROTEGIDA %s %s qty=%s -> asegurando"
                  % (time.strftime("%H:%M:%S"), sym, side, amt))
            r = cr.llamar("/fapi/v1/algoOrder",
                          {"algoType": "CONDITIONAL", "symbol": sym,
                           "side": "SELL" if side == "LONG" else "BUY",
                           "positionSide": side,
                           "type": "TRAILING_STOP_MARKET",
                           "quantity": str(amt), "callbackRate": "1.0",
                           "timeInForce": "GTC"}, "POST")
            # cr.llamar devuelve (status, datos): el cuerpo puede ser dict o
            # tupla. Asumir dict hizo que un trailing recien creado se reportara
            # como "NO se pudo asegurar" cuando si se habia creado.
            st_r, cuerpo = r if isinstance(r, tuple) else (None, r)
            aid = cuerpo.get("algoId") if isinstance(cuerpo, dict) else None
            if aid:
                fijadas += 1
                print("  -> asegurado con algoId %s (status %s)" % (aid, st_r))
                try:
                    d = json.load(open(ESTADO, encoding="utf-8"))
                    d.setdefault("algoIds", []).append(
                        {"algoId": str(cuerpo.get("algoId")), "simbolo": sym,
                         "side": side, "qty": amt,
                         "hora": time.strftime("%Y-%m-%d %H:%M:%S")})
                    json.dump(d, open(ESTADO, "w", encoding="utf-8"),
                              ensure_ascii=False, indent=1)
                except Exception:
                    pass
            else:
                print("  -> NO se pudo asegurar: %s" % str(r)[:120])
        return fijadas
    except Exception as e:
        print("  (no pude revisar desprotegidas: %s)" % str(e)[:70])
        return 0


def _ciclo(max_seg, limit, veto=None):
    if veto is None:
        veto = set()
    t0 = time.time()
    ronda = 0
    armados = set()
    while time.time() - t0 < max_seg:
        ronda += 1
        # repara lo que haya quedado desprotegido de una corrida anterior
        try:
            n = asegurar_desprotegidas()
            if n:
                print("[%s] se aseguraron %d posicion(es) desprotegidas"
                      % (time.strftime("%H:%M:%S"), n))
        except Exception:
            pass

        # CIERRES: actualiza veto y racha solo con trades que cerraron de verdad
        # (espejo de testnet). Debe ir ANTES de decidir si se arma.
        try:
            if procesar_cierres(armados, veto):
                print("[%s] racha ahora: %s"
                      % (time.strftime("%H:%M:%S"), cargar_racha()))
        except Exception:
            pass

        bal = cr.balance()
        # Gate dinámico (27/11/2026, corregido): la cuenta SÍ permite 125x
        # (BTC/ETH) y 100x (SOL/XRP) — medido con POST /fapi/v1/leverage.
        # Con FRACCION_MARGEN=0.45, para到达 minNotional 5 USDT hacen falta
        # 5/(125*0.45) = 0.089 USDT. Umbral 0.09 = minimo operativo real.
        # Por debajo de ahi Binance rechaza por NOTIONAL<5 (no es bug).
        _umbral = float(os.environ.get("CAZADOR_MIN_BALANCE", "0.09"))
        if bal < _umbral:
            print("[%s] balance %.4f USDT < %.2f umbral -> espero (minNotional 5 @125x)"
                  % (time.strftime("%H:%M:%S"), bal, _umbral))
            time.sleep(60)
            continue

        ocupado, vivas, ords = hay_posiciones()
        if ocupado:
            # BUG 25 (mismo que en testnet): si lo unico que hay es una entrada
            # condicional whose trigger quedo atras (el precio se alejo), se
            # retira y se sigue escaneando. Sin esto la orden quedaba colgada
            # indefinidamente y el cazador nunca mas armaba.
            if not vivas:
                quito = retirar_obsoletas()
                if quito:
                    print("[%s] retire %d orden(es) obsoleta(s) -> sigo escaneando"
                          % (time.strftime("%H:%M:%S"), len(quito)))
                    ocupado, vivas, ords = hay_posiciones()
            if ocupado:
                print("[%s] ya hay posicion/ordenes: %d pos, %d ord -> no armo"
                      % (time.strftime("%H:%M:%S"), len(vivas), len(ords)))
                time.sleep(20)
                continue
            # REGLA DE RACHA: 2 perdidas consecutivas -> tamano CERO (no armo
            # nada) hasta conseguir 2 wins seguidos.
            pausada, r = racha_pausada()
            if pausada:
                print("[%s] RACHA: %d perdidas seguidas -> ARMADO EN PAUSA "
                      "(tamano cero hasta 2 wins)"
                      % (time.strftime("%H:%M:%S"), r["seguidas"]))
                time.sleep(60)
                continue

        try:
            sp._cargar_ultima()
            # ABANICO COMPLETO: el universo es de ~489 pares. Antes
            # [:limit] con limit=250 descartaba 239 pares SIN MIRARLOS.
            # Se escanea todo; el orden de armado sigue priorizando por
            # |devz20| (el sort de 'ambos' abajo).
            pares = sp.universo()
            if limit and limit > 0 and limit < len(pares):
                pares = pares[:limit]
        except Exception as e:
            print("  (no pude cargar el universo: %s -> reintento)" % str(e)[:70])
            time.sleep(20)
            continue

        from concurrent.futures import ThreadPoolExecutor
        try:
            res = sp.escanear(pares)
        except Exception as e:
            print("  (escaneo fallo: %s -> reintento)" % str(e)[:70])
            time.sleep(20)
            continue

        ok = [r for r in res if not r.get("error")]
        ambos = sorted([r for r in ok if r["pasa_ambos"]
                        and r["symbol"] not in veto],
                       key=lambda z: -abs(z.get("devz20") or 0))
        print("[%s] ronda %d: %d pares, PASAN AMBOS: %d %s"
              % (time.strftime("%H:%M:%S"), ronda, len(ok), len(ambos),
                 [r["symbol"] for r in ambos[:3]]))

        for r in ambos:
            if r["symbol"] in armados:
                continue
            # RED DE SEGURIDAD: la pausa por racha se comprueba AQUI tambien,
            # no solo al principio del ciclo. Sin esto, una ronda que ya tenia
            # `ambos` calculado seguia armando aunque la racha cayera a 2
            # perdidas a mitad de ciclo.
            pausada, rr = racha_pausada()
            if pausada:
                print("  (RACHA: %d perdidas seguidas -> NO armo %s)"
                      % (rr["seguidas"], r["symbol"]))
                armados.add(r["symbol"])
                continue
            oc, vv, oo = hay_posiciones()
            if oc:
                print("  (aparecio una posicion mientras armabamos -> no armo)")
                armados.add(r["symbol"])
                continue
            sym, side, devz = r["symbol"], r["direccion"], r.get("devz20")
            # apalanca PRIMERO: el sizing depende del leverage alcanzable
            st, lev = cr.apalancar(sym)
            qty, nota = cr.tamano(sym, lev=lev if isinstance(lev, int) else None)
            if not qty or qty <= 0:
                print("  (no se pudo dimensionar %s -> se salta)" % sym)
                armados.add(sym)
                continue
            armados.add(sym)
            print("apalancamiento %s -> status %s lev %s" % (sym, st, lev))
            armar(sym, side, qty, devz)
            vigilar_y_stop(sym, side, qty, max_seg=420)
            oc2, _, _ = hay_posiciones()
            if not oc2:
                print("la entrada no disparo -> se cancela")
                for a in algo_vivas():
                    if a.get("symbol") == sym:
                        cr.llamar("/fapi/v1/algoOrder",
                                  {"algoId": a.get("algoId")}, "DELETE")
            time.sleep(60)
            continue
        time.sleep(20)
    print("cazador real: fin de tiempo (%ds)" % max_seg)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-seg", type=int, default=14400)
    ap.add_argument("--limit", type=int, default=0,
                    help="cuantos pares escanear (0 = universo completo, ~487). "
                         "Antes 250, que descartaba la mitad sin mirarla.")
    a = ap.parse_args()
    try:
        fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
    except FileExistsError:
        if time.time() - os.path.getmtime(LOCK) > 600:
            os.remove(LOCK)
        else:
            print("ya hay otro cazador real corriendo -> salgo")
            return
    print("cazador REAL: max=%ds limit=%d balance=%.4f"
          % (a.max_seg, a.limit, cr.balance()))
    print("cazador real: veto hoy = %s" % (sorted(cargar_veto()) or "ninguno"))
    try:
        _ciclo(a.max_seg, a.limit, cargar_veto())
    except Exception as e:
        # REGLA DURA (espejo de testnet): el cazador NO debe morir por una
        # excepcion no prevista. Se reporta y se sale liberando el candado;
        # el loop lo reinicia. 18/11: FHEUSDT quedo abierto y sin vigilante
        # porque el proceso murio sin dejar rastro.
        import traceback
        print("cazador REAL: excepcion no prevista -> %s" % str(e)[:160])
        traceback.print_exc()
    finally:
        try:
            os.remove(LOCK)
        except Exception:
            pass
        print("cazador real: candado liberado")


if __name__ == "__main__":
    main()
