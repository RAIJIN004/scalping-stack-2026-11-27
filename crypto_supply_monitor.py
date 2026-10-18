#!/usr/bin/env python3
"""
crypto_supply_monitor.py — Monitor de "cadena de suministro" crypto en tiempo real.

Capa 0 (archivo unlocks_today.json, generado por crypto-unlocks-updater via Chrome):
  lee la agenda de unlocks DENTRO DE 24H y emite una linea "📋 HOY <sym>" por token,
  con hora exacta, monto USD, % float y por que operarlo (presion vendedora vs ruido).
Capa 1a (terminal): Binance /api/v3/exchangeInfo -> detecta NUEVOS PARES listados.
Capa 1b (terminal): CoinGecko /coins/markets -> precio, mcap, % supply circulante.

IMPORTANTE (Windows): los archivos hermanos se resuelven con __file__, NO con expanduser,
porque expanduser da "C:\\Users\\<user>/.hermes" (no existe) y rompe la lectura de
unlocks_today.json y del state. El cron debe tener workdir = dir de este script.

Uso:
  python3 crypto_supply_monitor.py --baseline   # snapshot inicial de pares Binance (sin alertar)
  WATCH_TOKENS=morpho,arbitrum,optimism,strk python3 crypto_supply_monitor.py
"""
import json, os, sys, time, urllib.request, urllib.error
import datetime as _dt

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "crypto_supply_state.json")
TODAY = os.path.join(HERE, "unlocks_today.json")
WATCH = os.environ.get(
    "WATCH_TOKENS", "morpho,arbitrum,optimism,strk,apex").split(",")
BINANCE = "https://api.binance.com/api/v3/exchangeInfo"
CG = ("https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd"
      "&order=market_cap_desc&per_page=250&page=1&price_change_percentage_24h")

# Umbrales de decision (ver SKILL.md: la presion real = % float, no el USD)
NOISE_USD = 200_000      # < $200k  -> ruido
NOISE_FLOAT = 0.30       # < 0.30% float -> ruido


def get(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def load_state():
    try:
        return json.load(open(STATE))
    except Exception:
        return {}


def save_state(s):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    json.dump(s, open(STATE, "w"), indent=2)


def binance_symbols():
    d = get(BINANCE)
    return set(t["symbol"] for t in d.get("symbols", []) if t.get("status") == "TRADING")


def coingecko_map():
    d = get(CG)
    out = {}
    for c in d:
        cs = c.get("circulating_supply") or 0
        ts = c.get("total_supply") or c.get("max_supply") or 0
        pct = round(100 * cs / ts, 1) if ts else None
        out[c["id"]] = {
            "symbol": c["symbol"].upper(), "name": c["name"], "price": c.get("current_price"),
            "mcap": c.get("market_cap"), "circ": cs, "total": ts, "pct_circ": pct,
            "chg24h": c.get("price_change_percentage_24h"),
        }
    return out


def _fmt_usd(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return "n/a"
    if v >= 1_000_000:
        return "$%.2fM" % (v / 1_000_000)
    if v >= 1_000:
        return "$%.1fK" % (v / 1_000)
    return "$%.2f" % v


def _why(usd, pct_float, recipient):
    """Clasifica el unlock: presion vendedora real vs ruido."""
    r = (recipient or "").lower()
    eco = any(k in r for k in ("ecosystem", "ecosistema", "r&d", "foundation", "fundacion", "community"))
    try:
        usd = float(usd)
    except (TypeError, ValueError):
        usd = 0.0
    try:
        pf = float(pct_float)
    except (TypeError, ValueError):
        pf = 0.0

    if usd < NOISE_USD and pf < NOISE_FLOAT:
        return ("RUIDO", "Monto %s (<$200k) y %.3f%% del float -> no mueve precio, no operar."
                % (_fmt_usd(usd), pf))
    if eco:
        return ("RUIDO", "Recipiente Ecosystem/R&D/Foundation -> retiene, no dump. Ruido.")
    if pf >= NOISE_FLOAT or usd >= NOISE_USD:
        return ("ALERTA", "Presion vendedora real: %s = %.2f%% del float. "
                "Operar: short near evento o comprar dump post-unlock." % (_fmt_usd(usd), pf))
    return ("CONTEXTO", "Impacto bajo. Vigilar sin operar.")


def layer0_unlocks():
    """Capa 0: agenda de unlocks en 24h -> lineas 📋 HOY <sym>."""
    out = []
    try:
        with open(TODAY) as f:
            data = json.load(f)
    except Exception as e:
        out.append("unlocks_today.json no disponible: %s" % e)
        return out, 0

    now = _dt.datetime.now(_dt.timezone.utc)
    tokens = data.get("tokens") or {}
    rows = []
    for tid, u in tokens.items():
        date = u.get("date")
        if not date:
            continue
        try:
            d = _dt.datetime.fromisoformat(str(date).replace("Z", "+00:00"))
        except Exception:
            continue
        if d.tzinfo is None:
            d = d.replace(tzinfo=_dt.timezone.utc)
        delta = (d - now).total_seconds()
        if -3600 <= delta <= 24 * 3600:          # ventana 24h (tolera 1h de gracia)
            rows.append((delta, tid, u, d))

    rows.sort(key=lambda x: x[0])
    for delta, tid, u, d in rows:
        sym = (u.get("symbol") or tid).upper()
        usd = u.get("next_unlock_usd")
        pct_float = u.get("pct_float", u.get("pct_supply"))
        recipient = u.get("recipient")
        tag, why = _why(usd, pct_float, recipient)
        hora = d.isoformat()
        out.append("📋 HOY %s: unlock %s (%.2f%% float) a las %s — %s. %s" % (
            sym, _fmt_usd(usd), float(pct_float or 0), hora, why, tag))

    if not rows:
        out.append("hoy no hay unlocks en 24h")
    return out, len(rows)


def main():
    args = sys.argv[1:]
    baseline = "--baseline" in args
    watch = WATCH
    for a in args:
        if a.startswith("--watch="):
            watch = a.split("=", 1)[1].split(",")

    st = load_state()
    out = []

    # --- Capa 0: unlocks de HOY (agenda del updater via Chrome) ---
    l0, n_hoy = layer0_unlocks()
    out.extend(l0)

    # --- Capa 1a: nuevos pares Binance ---
    try:
        syms = binance_symbols()
        prev = set(st.get("binance_symbols", []))
        if baseline:
            st["binance_symbols"] = list(syms); save_state(st)
            out.append("BASELINE guardado: %d pares Binance activos." % len(syms))
        elif prev:
            nuevos = syms - prev
            if nuevos:
                out.append("NUEVOS PARES EN BINANCE (%d): %s" % (
                    len(nuevos), ", ".join(sorted(nuevos)[:40])))
                st["binance_symbols"] = list(syms); save_state(st)
            else:
                out.append("Binance: sin nuevos pares (monitorizado %d)." % len(syms))
        else:
            st["binance_symbols"] = list(syms); save_state(st)
            out.append("Primer arranque: snapshot de %d pares Binance." % len(syms))
    except Exception as e:
        out.append("Binance error: %s" % e)

    # --- Capa 1b: supply retenido de tokens seguidos ---
    try:
        cg = coingecko_map()
        rows = []
        for tk in watch:
            tk = tk.strip().lower()
            if tk in cg:
                rows.append(cg[tk])
        if rows:
            out.append("")
            out.append("📦 SUPPLY RETENIDO (CoinGecko):")
            for c in rows:
                if c["pct_circ"] is not None and c["pct_circ"] < 70:
                    out.append("  %s — %.1f%% retenido | $%s | 24h %s%%" % (
                        c["symbol"], 100 - c["pct_circ"], c["price"], c["chg24h"]))
    except Exception as e:
        out.append("CoinGecko error: %s" % e)

    print("\n".join(out))
    print("\n[estado] %s" % time.strftime("%Y-%m-%d %H:%M:%S"))


if __name__ == "__main__":
    main()
