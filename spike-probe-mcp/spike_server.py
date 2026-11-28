"""spike-probe — detector de SPIKES REPETIDOS en velas 1m.

No es un ATR. El ATR (14 velas de 5m = 70 min) es demasiado lento para scalping:
promedia y oculta CUANDO ocurren los saltos. Este servidor mide el rango REAL de
cada vela 1m y cuenta los spikes repetidos.

Gate calibrado con el usuario (2026-11-16):
    spikes_1m_05  = nº de velas 1m con rango >= 0.5% en las ultimas 15
    alterna_1m    = cambios de signo consecutivos en 29 velas
    rango_actual  = rango de la ultima vela 1m, en %

    CANDIDATO = spikes_1m_05 >= 3  AND  alterna_1m >= 12  AND  rango_actual >= 0.15

Validado contra 30 pares: solo JCTUSDT pasa (el que el usuario marco como
"el mas movido"). AGTUSDT queda fuera (2 spikes aislados, "se mueve pero no lo
suficiente"). AIUSDT queda fuera (0 spikes, deriva pura).

NO toca vwap-trend-confirm ni vwap-mean-reversion-confirm: es un filtro previo
independiente. El loop los encadena: spike-probe filtra los muertos, y el MCP de
VWAP confirma la direccion.
"""
import json
import os
import traceback
import urllib.parse
import urllib.request

try:                                        # mcp < 2.0
    from mcp.server.fastmcp import FastMCP as Server
except ImportError:                         # mcp >= 2.0
    from mcp.server.mcpserver import MCPServer as Server

mcp = Server(
    "spike-probe",
    description="Detecta pares con spikes REPETIDOS en 1m (no ATR). Filtro previo al VWAP.",
)

BASE = os.environ.get("BINANCE_BASE_URL", "https://demo-fapi.binance.com")

# --- gate por defecto (calibrado con el usuario) ---
MIN_SPIKES = 3        # velas 1m >= 0.5% en las ultimas 15
MIN_ALTERNA = 12      # cambios de signo en 29 velas
MIN_RANGO_ACTUAL = 0.15   # % rango de la ultima vela 1m
UMBRAL_SPIKE = 0.5    # % que define "spike"

# Universo por defecto: los pares que el loop sigue (no depende de BTC).
DEFAULT_PARES = [
    "JCTUSDT", "AGTUSDT", "AKEUSDT", "SOPHUSDT", "CROSSUSDT", "ASTERUSDT",
    "ZILUSDT", "TACUSDT", "SHELLUSDT", "APRUSDT", "BIRBUSDT", "RAREUSDT",
    "MAGMAUSDT", "NIGHTUSDT", "KITEUSDT", "AIOUSDT", "0GUSDT", "BARDUSDT",
    "AIUSDT", "PROMPTUSDT", "PUMPBTCUSDT", "HOMEUSDT", "STOUSDT", "VVVUSDT",
    "SPACEUSDT", "POWERUSDT", "COOKIEUSDT", "INITUSDT", "PHAUSDT", "ATUSDT",
]


def _get(path, params=None):
    url = BASE + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    return json.loads(urllib.request.urlopen(url, timeout=20).read())


def _klines(symbol, interval, limit):
    return _get("/fapi/v1/klines", {
        "symbol": symbol, "interval": interval, "limit": limit,
    })


def _precio(symbol):
    return float(_get("/fapi/v1/ticker/price", {"symbol": symbol})["price"])


def medir(symbol: str) -> dict:
    """Metricas de spike 1m de un par. NO usa ATR."""
    k1 = _klines(symbol, "1m", 30)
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

    ult = rangos[-1]
    max10 = max(rangos[-10:])
    med10 = sum(rangos[-10:]) / 10.0
    med30 = sum(rangos) / len(rangos)
    spikes = sum(1 for r in rangos[-15:] if r >= UMBRAL_SPIKE)
    alterna = sum(
        1 for i in range(1, len(signos))
        if signos[i] != 0 and signos[i - 1] != 0 and signos[i] != signos[i - 1]
    )
    spike_ratio = (max10 / med10) if med10 else 0.0

    return {
        "symbol": symbol,
        "precio": _precio(symbol),
        "rango_1m_actual_pct": round(ult, 4),
        "rango_1m_max10_pct": round(max10, 4),
        "rango_1m_med10_pct": round(med10, 4),
        "rango_1m_med30_pct": round(med30, 4),
        "spikes_1m_05": spikes,
        "alterna_1m": alterna,
        "spike_ratio": round(spike_ratio, 2),
    }


def _veredicto(m: dict, mins: tuple) -> str:
    ms, ma, mr = mins
    if m["spikes_1m_05"] >= ms and m["alterna_1m"] >= ma and m["rango_1m_actual_pct"] >= mr:
        return "SPIKE"
    if m["spikes_1m_05"] == 0 and m["alterna_1m"] < 5:
        return "MUERTO"
    if m["spikes_1m_05"] < ms:
        return "AISLADO" if m["spikes_1m_05"] <= 2 else "NORMAL"
    return "NORMAL"


def _safe(fn, *a, **kw):
    try:
        return fn(*a, **kw)
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-800:]}


@mcp.tool()
def scan(pares: list = None, limit: int = 40,
         min_spikes: int = MIN_SPIKES, min_alterna: int = MIN_ALTERNA,
         min_rango_actual: float = MIN_RANGO_ACTUAL) -> dict:
    """Escanea pares y devuelve los que tienen spikes REPETIDOS en 1m.

    Args:
        pares: lista de simbolos (omitela para usar el universo por defecto).
        limit: maximo de resultados que devuelve (ordenados por spikes).
        min_spikes: velas 1m >= 0.5% requeridas en las ultimas 15.
        min_alterna: cambios de signo requeridos en 29 velas.
        min_rango_actual: rango minimo de la ultima vela 1m, en %.

    Devuelve `candidatos` (pasan el gate) y `descartados` (con motivos).
    """
    lista = list(pares) if pares else list(DEFAULT_PARES)
    mins = (min_spikes, min_alterna, min_rango_actual)

    candidatos, descartados, errores = [], [], []
    for s in lista[:max(limit, len(lista))]:
        try:
            m = medir(s)
        except Exception as e:
            errores.append({"symbol": s, "error": f"{type(e).__name__}: {e}"})
            continue
        m["veredicto"] = _veredicto(m, mins)
        m["pasa_gate"] = m["veredicto"] == "SPIKE"
        if m["pasa_gate"]:
            candidatos.append(m)
        else:
            motivos = []
            if m["spikes_1m_05"] < min_spikes:
                motivos.append("pocos spikes (%d<%d)" % (m["spikes_1m_05"], min_spikes))
            if m["alterna_1m"] < min_alterna:
                motivos.append("poca alterna (%d<%d)" % (m["alterna_1m"], min_alterna))
            if m["rango_1m_actual_pct"] < min_rango_actual:
                motivos.append("rango actual bajo (%.3f<%.2f)" % (m["rango_1m_actual_pct"], min_rango_actual))
            m["motivo"] = "; ".join(motivos)
            descartados.append(m)

    candidatos.sort(key=lambda x: (-x["spikes_1m_05"], -x["alterna_1m"]))
    descartados.sort(key=lambda x: (-x["spikes_1m_05"], -x["alterna_1m"]))

    return {
        "gate": {
            "min_spikes": min_spikes,
            "min_alterna": min_alterna,
            "min_rango_actual": min_rango_actual,
            "umbral_spike_pct": UMBRAL_SPIKE,
        },
        "escaneados": len(lista),
        "candidatos": candidatos,
        "n_candidatos": len(candidatos),
        "descartados": descartados[:15],
        "errores": errores,
    }


@mcp.tool()
def probe(symbol: str) -> dict:
    """Metricas de spike 1m de UN par, con veredicto.

    Args:
        symbol: simbolo (ej. JCTUSDT).
    """
    try:
        m = medir(symbol)
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-800:]}
    m["veredicto"] = _veredicto(m, (MIN_SPIKES, MIN_ALTERNA, MIN_RANGO_ACTUAL))
    m["pasa_gate"] = m["veredicto"] == "SPIKE"
    return m


@mcp.tool()
def scan_raw(pares: list = None) -> dict:
    """Escape hatch: metricas puras de todos los pares, sin gate ni filtro."""
    lista = list(pares) if pares else list(DEFAULT_PARES)
    out, errores = [], []
    for s in lista:
        try:
            out.append(medir(s))
        except Exception as e:
            errores.append({"symbol": s, "error": f"{type(e).__name__}: {e}"})
    out.sort(key=lambda x: (-x["spikes_1m_05"], -x["alterna_1m"]))
    return {"pares": out, "errores": errores}


if __name__ == "__main__":
    mcp.run()
