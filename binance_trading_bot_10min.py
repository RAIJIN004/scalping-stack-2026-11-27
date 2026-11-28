#!/usr/bin/env python3
"""Binance Futures Trading Bot — autonomous 10min cycle (NO LLM needed).
Reads credentials from Hermes config.yaml via regex. Queries Binance Futures REST API,
evaluates simple signals (RSI + EMA + orderbook imbalance), manages protection,
publishes to Square via CDP publish-post.cjs. Prints report to stdout (injected to origin).
"""
import os, sys, json, hashlib, hmac, time, subprocess, re, urllib.request, urllib.parse, math
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

# --- Paths ---
CONFIG_PATH = Path(os.environ.get("HERMES_CONFIG", r"C:\Users\jhonv\AppData\Local\hermes\config.yaml"))
STATE_PATH = Path(r"C:\Users\jhonv\AppData\Local\hermes\hermes-agent\scripts\trading_session_state.txt")
SQUARE_PUBLISH_SCRIPT = Path(r"C:\Users\jhonv\AppData\Local\hermes\hermes-agent\scripts\binance-square-cli\publish-post.cjs")
BASE_URL = "https://fapi.binance.com"

# Top perpetual USDT pairs (excludes PAXG, spot-only like CHUMP/AIC)
WATCH_LIST = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "HYPEUSDT", "SUIUSDT"]

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

def load_credentials():
    text = CONFIG_PATH.read_text()
    # Read the binance-futures-real block specifically (not the Spot key)
    m = re.search(r'binance-futures-real:.*?BINANCE_API_KEY:\s*(\S+)', text, re.DOTALL)
    m2 = re.search(r'binance-futures-real:.*?BINANCE_API_SECRET:\s*(\S+)', text, re.DOTALL)
    if not m or not m2:
        raise RuntimeError("BINANCE_API_KEY/SECRET not found in binance-futures-real block")
    return m.group(1), m2.group(1)

API_KEY, API_SECRET = load_credentials()

# --- Time sync with Binance ---
_time_offset = 0

def sync_time():
    """Sync local clock with Binance server time to avoid -1021 errors."""
    global _time_offset
    try:
        url = BASE_URL + "/fapi/v1/time"
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=10) as r:
            server_time = json.loads(r.read()).get("serverTime", 0)
        local_time = int(time.time() * 1000)
        _time_offset = server_time - local_time
        log(f"Time sync: offset={_time_offset}ms")
    except Exception as e:
        log(f"Time sync failed: {e}")

def get_timestamp():
    return int(time.time() * 1000) + _time_offset

# Sync on startup
sync_time()

def _request(method, path, params=None, signed=False):
    url = BASE_URL + path
    if params is None:
        params = {}
    headers = {"X-MBX-APIKEY": API_KEY}
    data = None
    if signed:
        params["timestamp"] = get_timestamp()
        q = urllib.parse.urlencode(params)
        sig = hmac.new(API_SECRET.encode(), q.encode(), hashlib.sha256).hexdigest()
        q += f"&signature={sig}"
        if method == "GET":
            url += "?" + q
        else:
            data = q.encode()
            headers["Content-Type"] = "application/x-www-form-urlencoded"
    elif params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        log(f"HTTP {e.code} on {path}: {body[:200]}")
        return {"error": True, "code": e.code, "message": body}
    except Exception as e:
        log(f"Request error {path}: {e}")
        return {"error": True, "message": str(e)}

def api_get(path, params=None, signed=False):
    return _request("GET", path, params, signed)

def api_post(path, params=None):
    return _request("POST", path, params, signed=True)

def api_delete(path, params=None):
    return _request("DELETE", path, params, signed=True)

# --- Binance Futures helpers ---
def get_account():
    return api_get("/fapi/v2/account", signed=True)

def get_positions():
    return api_get("/fapi/v2/positionRisk", signed=True)

def get_price(symbol):
    r = api_get("/fapi/v1/ticker/price", {"symbol": symbol})
    return float(r.get("price", 0))

def get_orderbook(symbol, limit=20):
    return api_get("/fapi/v1/depth", {"symbol": symbol, "limit": limit})

def get_klines(symbol, interval="15m", limit=50):
    return api_get("/fapi/v1/klines", {"symbol": symbol, "interval": interval, "limit": limit})

def get_open_orders(symbol=None):
    params = {}
    if symbol:
        params["symbol"] = symbol
    return api_get("/fapi/v1/openOrders", params, signed=True)

def get_open_algo_orders(symbol=None):
    """Skip — /fapi/v1/algoOrder requires algoId. We detect existing orders via -4130 error."""
    return []

# Cache for symbol precision
_symbol_precision_cache = {}

def get_symbol_precision(symbol):
    """Returns (qty_decimals, price_decimals) for a symbol."""
    if symbol in _symbol_precision_cache:
        return _symbol_precision_cache[symbol]
    info = api_get("/fapi/v1/exchangeInfo")
    qty_dec, price_dec = 3, 2
    if not (isinstance(info, dict) and info.get("error")):
        for s in info.get("symbols", []):
            if s.get("symbol") == symbol:
                for f in s.get("filters", []):
                    if f.get("filterType") == "LOT_SIZE":
                        step = str(f.get("stepSize", "0.001"))
                        if '.' in step:
                            qty_dec = len(step.split('.')[1].rstrip('0'))
                    elif f.get("filterType") == "PRICE_FILTER":
                        tick = str(f.get("tickSize", "0.01"))
                        if '.' in tick:
                            price_dec = len(tick.split('.')[1].rstrip('0'))
                break
    _symbol_precision_cache[symbol] = (qty_dec, price_dec)
    return qty_dec, price_dec

def round_qty(symbol, qty):
    qty_dec, _ = get_symbol_precision(symbol)
    return round(qty, qty_dec)

def round_price(symbol, price):
    _, price_dec = get_symbol_precision(symbol)
    return round(price, price_dec)

def place_market_order(symbol, side, qty, position_side=None):
    qty = round_qty(symbol, qty)
    params = {
        "symbol": symbol,
        "side": side,
        "type": "MARKET",
        "quantity": str(qty),
    }
    if position_side:
        params["positionSide"] = position_side
    return api_post("/fapi/v1/order", params)

def set_leverage(symbol, leverage):
    return api_post("/fapi/v1/leverage", {"symbol": symbol, "leverage": leverage})

def cancel_all_orders(symbol):
    return api_delete("/fapi/v1/allOpenOrders", {"symbol": symbol})

def place_stop_market(symbol, side, stop_price, close_position=True, position_side=None):
    stop_price = round_price(symbol, stop_price)
    params = {
        "algoType": "CONDITIONAL",
        "symbol": symbol,
        "side": side,
        "type": "STOP_MARKET",
        "triggerPrice": str(stop_price),
        "closePosition": "true" if close_position else "false",
        "workingType": "CONTRACT_PRICE",
    }
    if position_side:
        params["positionSide"] = position_side
    return api_post("/fapi/v1/algoOrder", params)

def place_take_profit_market(symbol, side, qty, stop_price, position_side=None):
    qty = round_qty(symbol, qty)
    stop_price = round_price(symbol, stop_price)
    params = {
        "algoType": "CONDITIONAL",
        "symbol": symbol,
        "side": side,
        "type": "TAKE_PROFIT_MARKET",
        "triggerPrice": str(stop_price),
        "quantity": str(qty),
        "closePosition": "false",
        "workingType": "CONTRACT_PRICE",
    }
    if position_side:
        params["positionSide"] = position_side
    return api_post("/fapi/v1/algoOrder", params)

# --- Technical Analysis ---
def calc_rsi(closes, period=14):
    if len(closes) < period + 1:
        return 50.0
    gains, losses = [], []
    for i in range(1, len(closes)):
        diff = closes[i] - closes[i-1]
        gains.append(max(diff, 0))
        losses.append(max(-diff, 0))
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period-1) + gains[i]) / period
        avg_loss = (avg_loss * (period-1) + losses[i]) / period
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

def calc_ema(closes, period):
    if len(closes) < period:
        return closes[-1] if closes else 0
    k = 2 / (period + 1)
    ema = sum(closes[:period]) / period
    for p in closes[period:]:
        ema = p * k + ema * (1 - k)
    return ema

def analyze_orderbook(symbol):
    """Returns bid/ask volume ratio. >1 = bullish pressure, <1 = bearish."""
    ob = get_orderbook(symbol, 20)
    if not ob or isinstance(ob, dict) and ob.get("error"):
        return 1.0
    bids = sum(float(b[1]) for b in ob.get("bids", []))
    asks = sum(float(a[1]) for a in ob.get("asks", []))
    if asks == 0:
        return 1.0
    return bids / asks

def analyze_symbol(symbol):
    """Returns (signal, confidence, price, rsi, ob_ratio)."""
    try:
        klines = get_klines(symbol, "15m", 50)
        if not klines or isinstance(klines, dict) and klines.get("error"):
            return "HOLD", 0.0, get_price(symbol), 50.0, 1.0
        closes = [float(k[4]) for k in klines]
        if len(closes) < 20:
            return "HOLD", 0.0, closes[-1] if closes else get_price(symbol), 50.0, 1.0
        rsi = calc_rsi(closes)
        ema_fast = calc_ema(closes, 9)
        ema_slow = calc_ema(closes, 21)
        price = closes[-1]
        ob_ratio = analyze_orderbook(symbol)

        # Bullish: price > ema_fast > ema_slow, RSI 40-70, orderbook bullish
        bull_score = 0
        if price > ema_fast > ema_slow:
            bull_score += 1
        if 40 < rsi < 70:
            bull_score += 1
        if ob_ratio > 1.1:
            bull_score += 1

        # Bearish: price < ema_fast < ema_slow, RSI 30-60, orderbook bearish
        bear_score = 0
        if price < ema_fast < ema_slow:
            bear_score += 1
        if 30 < rsi < 60:
            bear_score += 1
        if ob_ratio < 0.9:
            bear_score += 1

        if bull_score >= 2:
            return "LONG", bull_score / 3, price, rsi, ob_ratio
        if bear_score >= 2:
            return "SHORT", bear_score / 3, price, rsi, ob_ratio
        return "HOLD", 0.0, price, rsi, ob_ratio
    except Exception as e:
        log(f"analyze_symbol error {symbol}: {e}")
        return "HOLD", 0.0, get_price(symbol), 50.0, 1.0

# --- Square Publishing ---
def publish_to_square(text):
    """Write draft.txt and invoke the CDP publisher."""
    if not SQUARE_PUBLISH_SCRIPT.exists():
        return False, "SCRIPT_NOT_FOUND"
    draft_path = SQUARE_PUBLISH_SCRIPT.parent / "draft.txt"
    draft_path.write_text(text, encoding="utf-8")
    try:
        r = subprocess.run(
            ["node", str(SQUARE_PUBLISH_SCRIPT)],
            capture_output=True, text=True, timeout=90
        )
        stdout = r.stdout.strip()
        if r.stderr.strip():
            log(f"Square stderr: {r.stderr.strip()[:200]}")
        ok = "POSTED_OK" in stdout
        return ok, stdout
    except subprocess.TimeoutExpired:
        return False, "TIMEOUT"
    except Exception as e:
        return False, str(e)

# --- State persistence ---
def read_state():
    if STATE_PATH.exists():
        return STATE_PATH.read_text()
    return ""

def write_state(content):
    STATE_PATH.write_text(content)

# --- Main cycle ---
def main():
    report = []
    report.append(f"# Binance Trading Bot — {time.strftime('%Y-%m-%d %H:%M:%S')}")
    report.append("")

    # --- 1. VERIFY STATE ---
    report.append("## [x] 1. VERIFY STATE")
    acc = get_account()
    if isinstance(acc, dict) and acc.get("error"):
        report.append(f"ACCOUNT_ERROR: {acc.get('message', acc)}")
        print("\n".join(report))
        return
    positions = get_positions()
    if isinstance(positions, dict) and positions.get("error"):
        report.append(f"POSITIONS_ERROR: {positions.get('message', positions)}")
        positions = []

    available_balance = 0.0
    for asset in acc.get("assets", []):
        if asset.get("asset") == "USDT":
            available_balance = float(asset.get("availableBalance", 0))
            break

    open_positions = []
    for p in positions:
        amt = float(p.get("positionAmt", 0))
        if amt != 0:
            open_positions.append({
                "symbol": p.get("symbol"),
                "side": "LONG" if amt > 0 else "SHORT",
                "qty": abs(amt),
                "entry": float(p.get("entryPrice", 0)),
                "leverage": int(p.get("leverage", 1)),
                "unrealizedPnl": float(p.get("unrealizedProfit", 0)),
            })

    report.append(f"- availableBalance: {available_balance:.4f} USDT")
    report.append(f"- open_positions: {len(open_positions)}")
    for op in open_positions:
        report.append(f"  - {op['symbol']} {op['side']} qty={op['qty']} entry={op['entry']} lev={op['leverage']} upnl={op['unrealizedPnl']:.4f}")
    report.append("")

    # --- 2+3. SIGNAL ANALYSIS (Most-Visited + Technicals + Orderbook) ---
    report.append("## [x] 2+3. SIGNAL ANALYSIS (Technicals + Orderbook)")
    signals = []
    with ThreadPoolExecutor(max_workers=5) as ex:
        futures = {ex.submit(analyze_symbol, sym): sym for sym in WATCH_LIST}
        for fut in as_completed(futures):
            sym = futures[fut]
            try:
                sig, conf, price, rsi, ob = fut.result()
                report.append(f"- {sym}: {sig} conf={conf:.2f} price={price:.4f} rsi={rsi:.1f} ob={ob:.2f}")
                if sig != "HOLD" and conf >= 0.5:
                    signals.append((sym, sig, conf, price))
            except Exception as e:
                report.append(f"- {sym}: ERROR {e}")

    # --- 4. OPERATE / RETOMAR + PROTEGER ---
    report.append("")
    report.append("## [x] 4. OPERATE / PROTECT")
    actions_taken = []

    # Manage existing positions: ensure protection exists
    for op in open_positions:
        sym = op["symbol"]
        algo_orders = get_open_algo_orders(sym)
        has_sl = any(o.get("type") == "STOP_MARKET" for o in algo_orders)
        has_tp = any(o.get("type") == "TAKE_PROFIT_MARKET" for o in algo_orders)
        if not has_sl:
            sl_price = op["entry"] * 0.95 if op["side"] == "LONG" else op["entry"] * 1.05
            side = "SELL" if op["side"] == "LONG" else "BUY"
            result = place_stop_market(sym, side, sl_price, position_side=op["side"])
            if not (isinstance(result, dict) and result.get("error")):
                actions_taken.append(f"Created SL for {sym} at {sl_price:.4f}")
            else:
                err_msg = result.get("message", str(result))
                if "existing" in err_msg.lower() or result.get("code") in (-4130, -4061):
                    actions_taken.append(f"SL already exists for {sym}")
                else:
                    actions_taken.append(f"SL create failed for {sym}: {err_msg}")
        if not has_tp:
            tp_price = op["entry"] * 1.05 if op["side"] == "LONG" else op["entry"] * 0.95
            side = "SELL" if op["side"] == "LONG" else "BUY"
            result = place_take_profit_market(sym, side, op["qty"] / 2, tp_price)
            if not (isinstance(result, dict) and result.get("error")):
                actions_taken.append(f"Created TP for {sym} at {tp_price:.2f}")

    # Open new positions if clear signal and balance available
    BUFFER = 0.5
    MIN_BALANCE_TO_TRADE = 1.0  # don't open positions below this balance
    for sym, sig, conf, price in signals[:2]:  # max 2 new entries
        if any(op["symbol"] == sym for op in open_positions):
            continue
        if conf < 0.5:
            continue
        if available_balance < MIN_BALANCE_TO_TRADE:
            actions_taken.append(f"Balance too low ({available_balance:.2f} USDT) to open {sym}")
            continue
        lev = 10
        margin = (available_balance - BUFFER) * 0.5  # use max 50% of available per trade
        qty = margin / (price / lev)
        if qty <= 0 or margin > available_balance - BUFFER:
            continue
        set_leverage(sym, lev)
        side = "BUY" if sig == "LONG" else "SELL"
        pos_side = "LONG" if sig == "LONG" else "SHORT"
        result = place_market_order(sym, side, qty, pos_side)
        if not (isinstance(result, dict) and result.get("error")):
            actions_taken.append(f"Opened {sig} {sym} qty={qty:.4f} @ {price:.4f} lev={lev}")
            sl_price = price * 0.95 if sig == "LONG" else price * 1.05
            tp_price = price * 1.05 if sig == "LONG" else price * 0.95
            place_stop_market(sym, "SELL" if sig == "LONG" else "BUY", sl_price)
            place_take_profit_market(sym, "SELL" if sig == "LONG" else "BUY", qty / 2, tp_price)
            available_balance -= margin
            open_positions.append({"symbol": sym, "side": sig, "qty": qty, "entry": price, "leverage": lev})
        else:
            actions_taken.append(f"Order failed {sym}: {result.get('message', result)}")

    if actions_taken:
        for a in actions_taken:
            report.append(f"- {a}")
    else:
        report.append("- No actions this cycle")
    report.append("")

    # --- 5. PUBLISH TO SQUARE ---
    report.append("## [x] 5. PUBLISH TO SQUARE")
    tickers = set()
    for op in open_positions:
        tickers.add(op["symbol"].replace("USDT", ""))
    for sym, sig, conf, _ in signals[:2]:
        tickers.add(sym.replace("USDT", ""))
    if not tickers:
        tickers.add("BTC")

    main_ticker = list(tickers)[0] if tickers else "BTC"
    other_tickers = list(tickers - {main_ticker})

    post_lines = []
    post_lines.append(f"🤖 Bot cycle — {time.strftime('%H:%M')}")
    if open_positions:
        pos_strs = [f"${op['symbol'].replace('USDT', '')} {op['side']}" for op in open_positions]
        post_lines.append(f"Positions: {', '.join(pos_strs)}")
    if signals:
        sig_strs = [f"${sym.replace('USDT', '')} {sig} ({conf:.0%})" for sym, sig, conf, _ in signals[:2]]
        post_lines.append(f"Signals: {', '.join(sig_strs)}")
    post_lines.append(f"Balance: {available_balance:.2f} USDT")

    hashtags = " ".join(f"#{t}" for t in tickers)
    post_text = "\n".join(post_lines) + f"\n${main_ticker} {hashtags} #Futures #BinanceSquare #Trading #Crypto"

    ok, detail = publish_to_square(post_text)
    if ok:
        report.append(f"- POSTED_OK: {main_ticker} + {','.join(other_tickers) if other_tickers else 'n/a'}")
    else:
        report.append(f"- PUBLISH_FAILED: {detail}")
    report.append("")

    # --- Save state ---
    state_content = f"# Bot state {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
    state_content += f"- balance: {available_balance}\n"
    state_content += f"- positions: {len(open_positions)}\n"
    state_content += f"- actions: {actions_taken}\n"
    write_state(state_content)

    print("\n".join(report))

if __name__ == "__main__":
    main()
