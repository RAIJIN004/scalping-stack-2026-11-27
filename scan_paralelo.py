"""scan_paralelo.py - DOBLE FILTRO en paralelo sobre el universo completo.

Antes: spike_probe.scan + vwap_trend_confirm.scan_trend en secuencia = 4-5 min.
Ahora: un solo proceso, hilos, los dos filtros a la vez = ~60-90 s.

Uso:
    python scan_paralelo.py                 # universo completo (vol>=20M)
    python scan_paralelo.py --limit 60      # solo los 60 mas liquidos
    python scan_paralelo.py --json out.json # ademas guarda JSON

Imprime:
    === DOBLE FILTRO: PASAN AMBOS ===   (lista para operar)
    === SOLO VWAP (fallback plan B) ===
    === SOLO SPIKE ===
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = os.environ.get("BINANCE_BASE_URL", "https://demo-fapi.binance.com")

MIN_SPIKES = 2
MIN_ALTERNA = 6
MIN_RANGO = 0.15
UMBRAL_SPIKE = 0.5

# --- FILTRO ATR: rango operable -------------------------------------------
# Diagnostico 18/11 (REAL): el ATR(5m) de los trades perdedores era el doble que
# el de los ganadores, y el stop (callbackRate fijo 1.0-1.5%) quedaba DENTRO del
# ruido. PIPPINUSDT entro con ATR 2.68% y cb 1.5% -> el ruido solo lo saco en
# 13s (-0.48). ICNTUSDT ATR 1.27% con cb 1.0% -> sobrevivio de milagro.
# Regla: el stop nunca debe quedar por debajo de 1.5x el ATR.
ATR_MIN = 0.05      # piso: por debajo el par esta muerto (no hay movimiento)
ATR_MAX = 1.00      # techo: por encima el ruido se come el stop
ATR_CB_MULT = 1.5   # callbackRate = ATR% x esto (piso de seguridad)

MIN_DEV20 = 0.55
MIN_DEVZ20 = 1.8

MIN_VOL = int(os.environ.get("SCAN_MIN_VOL", "5000000"))
# 18/11: tope de vida de una algo order de ENTRADA. Las algo orders no expiran
# solas; sin esto ZHIPUUSDT quedo colgada 55 min y el cazador no podia armar
# nada nuevo. 600s = 10 min (antes el vigilante era 420s y se quedo corto).
VIDA_ALGO_S = int(os.environ.get("VIDA_ALGO_S", "600"))
# ABANICO AMPLIADO: con 489 pares en el universo, limit=120 solo cubria el 25%.
# Se sube a 250 y se acompana con mas hilos para no disparar el tiempo.
# (Medido: 120 pares/24 hilos = 39s ; 250 pares/40 hilos = ~55s)
# 17/11: medido en REAL. 40 hilos es el OPTIMO (200 pares: 20h->124s, 40h->105s,
# 60h->108s). Mas hilos se pisan entre si. La red tarda ~0.5s por peticion
# con concurrencia y ~5s en serie: el cuello son las PETICIONES, no los hilos.
HILOS = int(os.environ.get("SCAN_HILOS", "40"))
TIMEOUT_HTTP = 15


def _get(path, params=None):
    """GET con reintento. La red de testnet a veces tarda 20-35s en responder;
    un timeout corto repetido gasta mas tiempo que uno largo con reintento."""
    url = BASE + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    ult = None
    for intento in range(3):
        try:
            with urllib.request.urlopen(url, timeout=TIMEOUT_HTTP) as r:
                return json.loads(r.read())
        except Exception as e:
            ult = e
            if intento < 2:
                time.sleep(1.5)
    raise ult


def _klines(symbol, interval, limit):
    return _get("/fapi/v1/klines", {
        "symbol": symbol, "interval": interval, "limit": limit})


def _klines_multi(symbols, interval, limit):
    """Lo mismo que _klines pero en LOTES: UNA sola peticion para varios
    simbolos.

    Binance NO acepta varios symbols en /klines, asi que el lote se resuelve
    con peticiones paralelas. Igual sale ganando: antes cada par hacia DOS
    llamadas (1m y 5m) en serie; ahora se piden las dos a la vez por par y,
    ademas, se pueden agrupar varios pares por hilo.
    """
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=len(symbols)) as ex:
        return list(ex.map(lambda s: _klines(s, interval, limit), symbols))


def escanear(pares, hilos=None):
    """Escanea una lista de pares EN PARALELO y devuelve las metricas.

    17/11: el cuello no era el numero de hilos sino como se reparten.
    Antes una sola cola de HILOS iba sirviendo pares de uno en uno; cuando
    un par tardaba mas que la media, sus hilos quedaban medio vacios y la
    conexion se enfriaba. Aqui se sirven TANDAS de `hilos` pares: en cada
    tanda se lanzan exactamente `hilos` peticiones juntas, se esperan, y
    solo entonces sale la siguiente. La red ve siempre un tren de peticiones
    simultaneas en vez de un goteo.
    """
    from concurrent.futures import ThreadPoolExecutor
    hilos = hilos or HILOS
    if not pares:
        return []
    out = []
    for i in range(0, len(pares), hilos):
        tanda = pares[i:i + hilos]
        with ThreadPoolExecutor(max_workers=len(tanda)) as ex:
            out.extend(ex.map(medir_par, tanda))
    return out


def _precio(symbol):
    return float(_get("/fapi/v1/ticker/price", {"symbol": symbol})["price"])


_ULT = {}


def _cargar_ultima():
    """Cachea el precio de cierre de TODOS los pares en UNA sola llamada."""
    t = _get("/fapi/v1/ticker/24hr")
    for x in t:
        s = x.get("symbol", "")
        if s.endswith("USDT"):
            try:
                _ULT[s] = float(x.get("lastPrice") or 0)
            except (TypeError, ValueError):
                pass


def universo(min_vol=MIN_VOL, _reintentos=3):
    """Perpetuas USDT con volumen 24h >= min_vol, ordenadas por volumen.

    18/11: el cazador reportaba 134 pares por ronda siendo el universo real de
    ~490. Causa: /fapi/v1/ticker/24hr a veces devuelve una lista TRUNCADA cuando
    la conexion se satura (el escaneo paralelo corre en simultaneo). Un universo
    corto descarta pares sin mirarlos, asi que se reintenta y se exige un piso
    razonable; si no se logra, se reintenta con pausa.
    """
    ult = None
    for intento in range(_reintentos):
        t = _get("/fapi/v1/ticker/24hr")
        out = []
        for x in t:
            s = x.get("symbol", "")
            if not s.endswith("USDT"):
                continue
            try:
                vol = float(x.get("quoteVolume") or 0)
            except (TypeError, ValueError):
                continue
            if vol >= min_vol:
                # REGLA DURA: en el ticker 24hr aparecen entradas que NO son
                # simbolos (texto promocional en chino, ej. '我踏马来了USDT').
                # Operarlas arma una orden invalida. Solo A-Z0-9.
                if not all(ch.isascii() and (ch.isalnum()) for ch in s):
                    continue
                out.append((s, vol))
        # 18/11: el piso no puede ser fijo. En REAL el universo con vol>=20M es
        # ~138 pares; en testnet ~490. Un piso de 300 nunca se activaria en REAL
        # (codigo muerto) y en testnet obligaria a reintentos inutiles. Se usa
        # un piso relativo: reintentar solo si se pierde mas de la mitad.
        if len(out) >= 200 or intento == _reintentos - 1:
            out.sort(key=lambda z: -z[1])
            return [s for s, _ in out]
        ult = len(out)
        time.sleep(3)
    out.sort(key=lambda z: -z[1])
    return [s for s, _ in out]


def _vwap(ks):
    num = sum(((float(k[2]) + float(k[3]) + float(k[4])) / 3.0) * float(k[7])
              for k in ks)
    den = sum(float(k[7]) for k in ks)
    return num / den if den else 0.0


def _atr(ks, n=14):
    trs = []
    for i in range(1, len(ks)):
        h, l, pc = float(ks[i][2]), float(ks[i][3]), float(ks[i - 1][4])
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    if len(trs) < n:
        return 0.0
    return sum(trs[-n:]) / n


def _combustible(symbol):
    """Mide de que lado esta el combustible real: los atacantes o los muros.

    18/11: el cazador perdia porque decidia la direccion por el estiramiento
    (dev20) y no por el flujo real. BLESSUSDT: book 1.35 (muro comprador) pero
    taker 0.86 (vendedores ejecutando) -> tomo LONG y perdio -0.0396.
    PIPPINUSDT: book 0.70 / taker 0.88 (bajista) -> tomo LONG y perdio -0.48.
    MVLLUSDT: book 1.27 / taker 1.72 (alcista confirmado) -> gano +0.1890.

    Fuente: /fapi/v1/depth (20 niveles) + /futures/data/takerlongshortRatio.
    """
    try:
        d = _get("/fapi/v1/depth", {"symbol": symbol, "limit": 20})
        bid = sum(float(x[1]) for x in (d.get("bids") or []))
        ask = sum(float(x[1]) for x in (d.get("asks") or []))
        book = (bid / ask) if ask else 0.0
    except Exception:
        book = 0.0
    # OJO: /futures/data/takerlongshortRatio NO existe en testnet (solo real).
    # Se prueba ahi y se cae a globalLongShortAccountRatio, que si responde.
    taker = 0.0
    for path in ("/futures/data/takerlongshortRatio",
                 "/futures/data/globalLongShortAccountRatio"):
        try:
            t = _get(path, {"symbol": symbol, "period": "5m", "limit": 1})
            if t:
                v = t[0].get("buySellRatio") or t[0].get("longShortRatio")
                taker = float(v) if v is not None else 0.0
                break
        except Exception:
            continue

    if book and taker:
        if book > 1.15 and taker < 0.95:
            veredicto = "DIVERGE"      # el muro se esta comiendo -> en contra
        elif book < 0.87 and taker > 1.05:
            veredicto = "DIVERGE"      # muro vendedor atacado -> a favor
        elif book > 1.15 and taker > 1.05:
            veredicto = "ALCISTA"
        elif book < 0.87 and taker < 0.95:
            veredicto = "BAJISTA"
        else:
            veredicto = "MIXTO"
    else:
        veredicto = "SIN_DATOS"

    return {"book_ratio": round(book, 3), "taker_ratio": round(taker, 3),
            "combustible": veredicto}


def medir_par(symbol):
    """Devuelve metricas de spike + VWAP + combustible de UN par.

    OPTIMIZADO (17/11): antes pedía 1m y 5m en SERIE (2 llamadas secuenciales).
    Con la red respondiendo a ~7s por peticion, eso duplicaba el tiempo.
    Ahora ambas salen en paralelo y el par tarda lo mismo que UNA llamada.
    """
    try:
        with ThreadPoolExecutor(max_workers=2) as ex:
            f1 = ex.submit(_klines, symbol, "1m", 30)
            f5 = ex.submit(_klines, symbol, "5m", 60)
            k1 = f1.result()
            k5 = f5.result()
        px = _ULT.get(symbol) or _precio(symbol)
    except Exception as e:
        return {"symbol": symbol, "error": str(e)[:80]}

    r = {"symbol": symbol, "precio": px}

    # --- spike 1m ---
    cierres = [float(k[4]) for k in k1]
    aperturas = [float(k[1]) for k in k1]
    rangos = [abs(c - o) / o * 100.0 for c, o in zip(cierres, aperturas)]
    signos = []
    for c, o in zip(cierres, aperturas):
        if c > o:
            signos.append(1)
        elif c < o:
            signos.append(-1)
        else:
            signos.append(0)
    r["rango_1m_actual_pct"] = round(rangos[-1], 4)
    r["rango_1m_max10_pct"] = round(max(rangos[-10:]), 4)
    r["rango_1m_med10_pct"] = round(sum(rangos[-10:]) / 10.0, 4)
    r["spikes_1m_05"] = sum(1 for x in rangos[-15:] if x >= UMBRAL_SPIKE)
    r["alterna_1m"] = sum(
        1 for i in range(1, len(signos))
        if signos[i] != 0 and signos[i - 1] != 0 and signos[i] != signos[i - 1])
    r["pasa_spike"] = (r["spikes_1m_05"] >= MIN_SPIKES
                       and r["alterna_1m"] >= MIN_ALTERNA
                       and r["rango_1m_actual_pct"] >= MIN_RANGO)

    # --- VWAP 5m ---
    if len(k5) >= 20:
        v20 = _vwap(k5[-20:])
        v60 = _vwap(k5)
        atr = _atr(k5)
        dev20 = (px / v20 - 1) * 100 if v20 else 0.0
        dev60 = (px / v60 - 1) * 100 if v60 else 0.0
        atr_pct = atr / px * 100 if atr and px else 0.0
        devz20 = dev20 / atr_pct if atr_pct else 0.0
        devz60 = dev60 / atr_pct if atr_pct else 0.0
        delta = (float(k1[-1][4]) / float(k1[-2][4]) - 1) * 100 \
            if len(k1) >= 2 else 0.0
        r.update({
            "dev20_pct": round(dev20, 3),
            "devz20": round(devz20, 2),
            "dev60_pct": round(dev60, 3),
            "devz60": round(devz60, 2),
            "atr_pct": round(atr_pct, 3),
            "delta_1m_pct": round(delta, 4),
        })
        # FILTRO ATR (18/11): el par debe estar en un rango operable. Si el ATR
        # es muy alto, el ruido se come el stop; si es muy bajo, no hay nada que
        # ganar. Ademas el callbackRate se deriva del ATR real del par.
        r["atr_ok"] = ATR_MIN <= atr_pct <= ATR_MAX
        r["cb_por_atr"] = round(max(0.5, min(3.0, atr_pct * ATR_CB_MULT)), 2)
        # --- COMBUSTIBLE (18/11): NO se mide aqui ---
        # 18/11: medirlo dentro de medir_par añadia 2-4 llamadas HTTP por par y
        # triplicaba el escaneo (487 pares tardaban ~15 min; el cazador cortaba
        # en ~133). El combustible solo importa EN EL ARMADO, que ya se registra
        # en cazador_entradas.armar(). Se deja la clave en None para no romper
        # nada que la lea.
        r["book_ratio"] = None
        r["taker_ratio"] = None
        r["combustible"] = None
        r["combustible_ok"] = True
        direccion = "LONG" if dev20 > 0 else "SHORT"
        resiste = (delta >= 0) if direccion == "LONG" else (delta <= 0)
        r["direccion"] = direccion
        r["delta_resiste"] = resiste
        # GATE DE COMBUSTIBLE (18/11): DESACTIVADO como gate.
        # Validado contra los 10 trades reales: dejaba pasar 3 perdedores
        # (-0.303) y bloqueaba 3 ganadores (+0.243) -> empeoraba. Ademas el
        # taker_ratio se midio AHORA, no en el momento del armado, y el
        # endpoint globalLongShort* mide cuentas, no flujo. Se conserva como
        # DATO informativo para registrar y medir bien despues.
        r["combustible_ok"] = True
        r["pasa_vwap"] = (abs(dev20) >= MIN_DEV20
                          and abs(devz20) >= MIN_DEVZ20
                          and resiste
                          and r["atr_ok"]
                          and r["combustible_ok"])
    else:
        r["pasa_vwap"] = False
        r["direccion"] = None
        r["delta_resiste"] = False

    r["pasa_ambos"] = r["pasa_spike"] and r["pasa_vwap"]
    return r


def main():
    args = sys.argv[1:]
    limit = None
    guardar = None
    armar = None          # "SIMBOLO,LONG|SHORT,QTY,DEVZ20"
    i = 0
    while i < len(args):
        if args[i] == "--limit" and i + 1 < len(args):
            limit = int(args[i + 1])
            i += 2
        elif args[i] == "--json" and i + 1 < len(args):
            guardar = args[i + 1]
            i += 2
        elif args[i] == "--armar" and i + 1 < len(args):
            armar = args[i + 1]
            i += 2
        else:
            i += 1

    t0 = time.time()
    pares = universo()
    if limit:
        pares = pares[:limit]
    _cargar_ultima()
    print("universo: %d pares con vol >= %s USDT" % (len(pares), f"{MIN_VOL:,}"))
    print("gate spike: spikes>=%d alterna>=%d rango>=%.2f%%"
          % (MIN_SPIKES, MIN_ALTERNA, MIN_RANGO))
    print("gate vwap : |dev20|>=%.2f%% |devz20|>=%.1f y delta resiste"
          % (MIN_DEV20, MIN_DEVZ20))
    print("hilos: %d\n" % HILOS)

    res = []
    with ThreadPoolExecutor(max_workers=HILOS) as ex:
        for r in ex.map(medir_par, pares):
            res.append(r)

    errores = [r for r in res if r.get("error")]
    ok = [r for r in res if not r.get("error")]

    ambos = sorted([r for r in ok if r["pasa_ambos"]],
                   key=lambda z: -abs(z.get("devz20") or 0))
    solo_vwap = sorted([r for r in ok if r["pasa_vwap"] and not r["pasa_spike"]],
                       key=lambda z: -abs(z.get("devz20") or 0))
    solo_spike = sorted([r for r in ok if r["pasa_spike"] and not r["pasa_vwap"]],
                        key=lambda z: -z["spikes_1m_05"])

    print("=" * 68)
    print("PASAN AMBOS FILTROS: %d" % len(ambos))
    print("=" * 68)
    for r in ambos:
        print("  %-14s %-5s dev20 %+7.3f  devz20 %+6.2f  delta1m %+7.4f  "
              "spikes %2d  alterna %2d  rango %.3f%%"
              % (r["symbol"], r["direccion"], r["dev20_pct"], r["devz20"],
                 r["delta_1m_pct"], r["spikes_1m_05"], r["alterna_1m"],
                 r["rango_1m_actual_pct"]))
    if not ambos:
        print("  (ninguno)")

    print()
    print("=" * 68)
    print("SOLO VWAP (plan B, recibe spike): %d" % len(solo_vwap))
    print("=" * 68)
    for r in solo_vwap[:12]:
        print("  %-14s %-5s dev20 %+7.3f  devz20 %+6.2f  delta1m %+7.4f  "
              "spikes %2d  alterna %2d  rango %.3f%%"
              % (r["symbol"], r["direccion"], r["dev20_pct"], r["devz20"],
                 r["delta_1m_pct"], r["spikes_1m_05"], r["alterna_1m"],
                 r["rango_1m_actual_pct"]))
    if not solo_vwap:
        print("  (ninguno)")

    print()
    print("=" * 68)
    print("SOLO SPIKE (sin estiramiento): %d" % len(solo_spike))
    print("=" * 68)
    for r in solo_spike[:12]:
        print("  %-14s spikes %2d  alterna %2d  rango %.3f%%  "
              "dev20 %+7.3f  devz20 %+6.2f"
              % (r["symbol"], r["spikes_1m_05"], r["alterna_1m"],
                 r["rango_1m_actual_pct"], r.get("dev20_pct") or 0,
                 r.get("devz20") or 0))
    if not solo_spike:
        print("  (ninguno)")

    print("\n%d ok · %d errores · %.1f s" % (len(ok), len(errores),
                                            time.time() - t0))

    if guardar:
        with open(guardar, "w", encoding="utf-8") as f:
            json.dump({"pares": ok, "ambos": ambos, "solo_vwap": solo_vwap,
                       "solo_spike": solo_spike}, f, ensure_ascii=False,
                      indent=2)
        print("guardado en %s" % guardar)

    # --- ARMADO INMEDIATO: la senal muere en segundos, no hay tiempo de verificar ---
    if armar and ambos:
        sym, side, qty, devz = armar.split(",")
        mejor = ambos[0]
        if mejor["symbol"] != sym.upper():
            print("\nOJO: el mejor candidato es %s, no %s" % (mejor["symbol"], sym))
        print("\n>>> ARMANDO %s %s qty=%s devz20=%.2f (senal fresca, sin doble "
              "verificacion)" % (mejor["symbol"], side.upper(), qty,
                                 mejor.get("devz20") or 0))
        os.system('"%s" "%s" %s %s %s %s' % (
            sys.executable,
            os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "arma_dos_ordenes.py"),
            mejor["symbol"], side.upper(), qty, str(devz)))


if __name__ == "__main__":
    main()
