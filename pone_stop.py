"""Coloca el trailing stop de una posicion YA ejecutada."""
import json, sys, time, hmac, hashlib, urllib.request, urllib.parse, re

cfg = open(r"C:\Users\jhonv\AppData\Local\hermes\config.yaml", encoding="utf-8").read()
K = re.search(r"BINANCE_API_KEY:\s*([A-Za-z0-9_\-]+)", cfg).group(1)
S = re.search(r"BINANCE_API_SECRET:\s*([A-Za-z0-9_\-]+)", cfg).group(1)
B = "https://demo-fapi.binance.com"


def post(path, body):
    q = dict(body)
    q["timestamp"] = int(time.time() * 1000)
    q["recvWindow"] = 60000
    qs = urllib.parse.urlencode(q)
    sg = hmac.new(S.encode(), qs.encode(), hashlib.sha256).hexdigest()
    req = urllib.request.Request(B + path + "?" + qs + "&signature=" + sg,
                                 data=b"", method="POST")
    req.add_header("X-MBX-APIKEY", K)
    req.add_header("Content-Type", "application/x-www-form-urlencoded")
    return json.loads(urllib.request.urlopen(req, timeout=20).read())


def precio(symbol):
    return float(json.loads(urllib.request.urlopen(
        B + "/fapi/v1/ticker/price?symbol=" + symbol, timeout=20).read())["price"])


def decimales(symbol):
    info = json.loads(urllib.request.urlopen(
        B + "/fapi/v1/exchangeInfo", timeout=20).read())
    for s in info["symbols"]:
        if s["symbol"] == symbol:
            return s["quantityPrecision"], s["pricePrecision"]
    return 3, 5


if __name__ == "__main__":
    sym, side, qty = sys.argv[1], sys.argv[2].upper(), sys.argv[3]
    p = precio(sym)
    qp, qd = decimales(sym)
    # LONG -> stop SELL por DEBAJO; SHORT -> stop BUY por ENCIMA
    act = round(p * 0.999, qd) if side == "LONG" else round(p * 1.001, qd)
    r = post("/fapi/v1/algo/order", {
        "symbol": sym,
        "side": "SELL" if side == "LONG" else "BUY",
        "positionSide": side,
        "algoType": "TRAILING_STOP_MARKET",
        "quantity": str(int(qty)) if float(qty) == int(float(qty)) else qty,
        "activationPrice": str(act),
        "callbackRate": "0.5",
        "reduceOnly": True,
        "workingType": "MARK_PRICE",
    })
    print("TRAILING %s %s: %s" % (sym, side, json.dumps(r)[:260]))
