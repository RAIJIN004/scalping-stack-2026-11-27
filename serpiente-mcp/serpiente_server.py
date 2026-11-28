"""Serpiente MCP — el sentimiento de LunarCrush con DIRECCION, expuesto como herramientas.

POR QUE EXISTE
--------------
Toda la logica de "la Serpiente" vivia en un script suelto (lc_sentiment.py) que solo
se podia usar por terminal. Si el script se pierde o cambia, se pierde la estrategia.
Este MCP la convierte en herramientas de primera clase:

  - serpiente_direccion  -> BTC/USDT con noticias + micro + macro + VERDICT
  - serpiente_news       -> solo las noticias (el indicador LIDER)
  - serpiente_raw        -> JSON crudo para depurar

NO reimplementa nada: importa lc_sentiment.py del skill
trading-reactivation-protocol, que es la UNICA fuente de verdad.

LA REGLA (encontrada con el usuario el 2026-10-18)
--------------------------------------------------
  USDT = CABEZA (lider)  -> se mueve primero
  BTC  = COLA  (seguidor) -> reacciona despues

  USDT ALCISTA + BTC no BAJISTA -> LONG
  USDT BAJISTA + BTC no ALCISTA -> SHORT
  USDT NEUTRAL                  -> NO_OPERAR

Correcciones historicas que este MCP preserva:
  1. El HTML de LunarCrush da un valor STALE y SIN direccion (BTC decia 74, real 68).
     Hay que usar la API api4 con el Bearer de la pestana de Chrome.
  2. LunarCrush NO indexa noticias de stablecoins -> USDT cae a cryptocurrency.cv
     con un scorer de palabras clave.
  3. El micro de 24h es REZAGADO ("solo lo que ya paso"); las noticias ANTICIPAN.
  4. "USDT alcista = refugio, confirma SHORT" estaba INVERTIDO: es capital ENTRANDO.
     Costo un stop loss en PUMP.

Uso (stdio): ver .mcp.json
"""
import json
import os
import sys
import traceback
from typing import Optional

from mcp.server.fastmcp import FastMCP

# --- La fuente de verdad: el script del skill ---------------------------------
SKILL_SCRIPTS = r"C:\Users\jhonv\AppData\Local\hermes\skills\trading-reactivation-protocol\scripts"
if SKILL_SCRIPTS not in sys.path:
    sys.path.insert(0, SKILL_SCRIPTS)

import lc_sentiment as L  # noqa: E402

mcp = FastMCP(
    "serpiente",
    description=(
        "Serpiente: direccion del sentimiento LunarCrush (BTC=cabeza/USDT=cola) "
        "con noticias como indicador lider. Devuelve LONG/SHORT/NO_OPERAR."
    ),
)


def _safe(fn, *a, **kw):
    """Nunca tumbes el MCP: devuelve el error como dato estructurado."""
    try:
        return fn(*a, **kw)
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-600:]}


def _refresh_token():
    """Fuerza un token nuevo desde la pestana de Chrome (CDP 9222)."""
    try:
        return L.get_token(force=True)
    except Exception:
        return None


@mcp.tool()
def serpiente_direccion(refresh_token: bool = False) -> dict:
    """Lectura COMPLETA: noticias + micro 24h + macro 30d -> VERDICT de la Serpiente.

    Este es el tool principal. Devuelve por moneda (BTC y USDT):
      - noticias: direccion, promedio ponderado por recencia, titulos con edad
      - micro 24h: sentiment, trend, polaridad, momentum, precio
      - macro 30d: tendencia del sentimiento, posicion del precio en el rango

    Y el veredicto final segun la regla de la serpiente:
      LONG / SHORT / NO_OPERAR, con la razon explicita.

    Args:
        refresh_token: si True, re-scrapea el Bearer de Chrome antes de leer
                       (usar cuando devuelva 401/403 o datos raros).
    """
    def run():
        if refresh_token:
            _refresh_token()
        token = L.get_token()
        if not token:
            return {"error": "sin token. Abre una pestana de lunarcrush.com en Chrome (CDP 9222) "
                             "y reintenta con refresh_token=True"}

        coins, macros, news = [], [], {}
        for label in L.SLUGS:
            try:
                c = L.read_coin(label, token)
                if c:
                    coins.append(c)
            except Exception as e:
                news.setdefault("_errors", []).append(f"coin {label}: {e}")
            try:
                m = L.read_macro(label, token)
                if m:
                    macros.append(m)
            except Exception as e:
                news.setdefault("_errors", []).append(f"macro {label}: {e}")
            try:
                nw = L.read_news(label, token)
                if nw:
                    news[label] = nw
            except Exception as e:
                news.setdefault("_errors", []).append(f"news {label}: {e}")

        if len(coins) != 2:
            return {"error": f"solo {len(coins)}/2 monedas leidas", "coins": coins,
                    "errors": news.get("_errors", [])}

        v, why = L.verdict(coins, macros, news)
        dirs = {c["label"]: L.direction(c) for c in coins}
        md = {m["label"]: L.macro_direction(m) for m in macros}
        nd = {k: L.news_direction(x) for k, x in news.items() if k in L.SLUGS}

        def news_pub(nw):
            if not nw:
                return None
            return {
                "fuente": nw.get("source"),
                "promedio_ponderado": nw["avg_weighted"],
                "alcistas": nw["bull"], "neutrales": nw["neu"], "bajistas": nw["bear"],
                "mas_reciente": {
                    "titulo": nw["newest"]["title"],
                    "sentimiento": nw["newest"]["sent"],
                    "horas": nw["newest"]["age_h"],
                },
                "titulares": [
                    {"horas": r["age_h"], "sentimiento": r["sent"], "titulo": r["title"]}
                    for r in nw["rows"][:5]
                ],
            }

        return {
            "verdict": v,
            "razon": why,
            "direccion": {
                k: {
                    "noticias": nd.get(k, ("?", []))[0],
                    "micro_24h": dirs[k][0],
                    "macro_30d": md.get(k, ("?", []))[0],
                }
                for k in L.SLUGS
            },
            "noticias": {k: news_pub(news.get(k)) for k in L.SLUGS},
            "micro": {
                c["label"]: {
                    "sentiment": c["sentiment"], "trend": c["trend"],
                    "polaridad_pct": c["polarity"], "momentum": c["momentum_label"],
                    "precio_24h_pct": c["price_pct"], "galaxy": c["galaxy"],
                    "serie_8h": c["series"],
                    "razones": dirs[c["label"]][2],
                }
                for c in coins
            },
            "macro": {
                m["label"]: {
                    "sentimiento_30d": f"{m['sent_first']} -> {m['sent_last']}",
                    "delta": m["sent_delta"],
                    "precio_en_rango_pct": m["range_pos"],
                    "rango": [m["low"], m["high"]],
                    "precio_30d_pct": m["price_pct"],
                    "razones": md[m["label"]][1],
                }
                for m in macros
            },
            "regla": "USDT=cabeza(lider), BTC=cola(seguidor). "
                     "USDT ALCISTA+BTC no BAJISTA=LONG | USDT BAJISTA+BTC no ALCISTA=SHORT | "
                     "USDT NEUTRAL=NO_OPERAR",
            "errores": news.get("_errors", []),
        }

    return _safe(run)


@mcp.tool()
def serpiente_news(solo: Optional[str] = None) -> dict:
    """Solo las NOTICIAS (el indicador LIDER que anticipa el movimiento).

    Args:
        solo: "BTC" o "USDT" para filtrar; vacio = ambos.
    """
    def run():
        token = L.get_token()
        if not token:
            return {"error": "sin token (refresh_token en serpiente_direccion)"}
        labels = [solo.upper()] if solo and solo.upper() in L.SLUGS else list(L.SLUGS)
        out = {}
        for label in labels:
            nw = L.read_news(label, token)
            if not nw:
                out[label] = {"error": "sin noticias"}
                continue
            d, why = L.news_direction(nw)
            out[label] = {
                "direccion": d,
                "razones": why,
                "fuente": nw.get("source"),
                "promedio": nw["avg_weighted"],
                "titulares": [
                    {"horas": r["age_h"], "sentimiento": r["sent"],
                     "etiqueta": "ALC" if r["sent"] > 3.05 else "BAJ" if r["sent"] < 2.95 else "NEU",
                     "titulo": r["title"]}
                    for r in nw["rows"][:6]
                ],
            }
        return out

    return _safe(run)


@mcp.tool()
def serpiente_raw(refresh_token: bool = False) -> dict:
    """JSON crudo de todo (sin recortes). Para depurar cuando algo no cuadra."""
    def run():
        if refresh_token:
            _refresh_token()
        token = L.get_token()
        if not token:
            return {"error": "sin token"}
        coins = [L.read_coin(l, token) for l in L.SLUGS]
        macros = [L.read_macro(l, token) for l in L.SLUGS]
        news = {l: L.read_news(l, token) for l in L.SLUGS}
        coins = [c for c in coins if c]
        macros = [m for m in macros if m]
        v, why = L.verdict(coins, macros, news)
        return {"coins": coins, "macros": macros, "news": news,
                "verdict": v, "razon": why}

    return _safe(run)


if __name__ == "__main__":
    mcp.run()
