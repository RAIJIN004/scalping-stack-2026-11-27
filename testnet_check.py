import json, urllib.request

# Testnet endpoints
BASE = 'https://demo-fapi.binance.com'

def api(path):
    try:
        return json.load(urllib.request.urlopen(f'{BASE}{path}', timeout=10))
    except Exception as e:
        return {'error': str(e)}

# Check 24h ticker for SOL, BTC, ETH
for sym in ['SOLUSDT', 'BTCUSDT', 'ETHUSDT']:
    print(f'=== {sym} ===')
    ticker = api(f'/fapi/v3/ticker/24hr?symbol={sym}')
    if 'error' not in ticker:
        print(f'  price: {ticker.get("lastPrice")}')
        print(f'  change: {ticker.get("priceChangePercent")}%')
        print(f'  high: {ticker.get("highPrice")}')
        print(f'  low: {ticker.get("lowPrice")}')
    else:
        print(f'  error: {ticker["error"]}')

# Check orderbook
for sym in ['SOLUSDT', 'BTCUSDT', 'ETHUSDT']:
    print(f'=== ORDERBOOK {sym} ===')
    ob = api(f'/fapi/v3/depth?symbol={sym}&limit=20')
    if 'error' not in ob:
        bids = ob.get('bids', [])[:5]
        asks = ob.get('asks', [])[:5]
        print(f'  Top 5 Bids: {bids}')
        print(f'  Top 5 Asks: {asks}')
        # Check imbalance
        if bids and asks:
            bid_px = float(bids[0][0])
            ask_px = float(asks[0][0])
            bid_sz = float(bids[0][1])
            ask_sz = float(asks[0][1])
            total = bid_sz + ask_sz
            if total > 0:
                imbalance = (bid_sz - ask_sz) / total
                print(f'  Imbalance: {imbalance:.2%} (bid-heavy)' if imbalance > 0 else f'  Imbalance: {abs(imbalance):.2%} (ask-heavy)')
    else:
        print(f'  error: {ob["error"]}')
