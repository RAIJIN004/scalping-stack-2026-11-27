import json, urllib.request

BASE = 'https://demo-fapi.binance.com'

def api(path):
    try:
        return json.load(urllib.request.urlopen(f'{BASE}{path}', timeout=10))
    except Exception as e:
        return {'error': str(e)}

# Check orderbooks - use v1 endpoint
for sym in ['SOLUSDT', 'BTCUSDT', 'ETHUSDT']:
    print(f'=== {sym} ===')
    ob = api(f'/fapi/v1/depth?symbol={sym}&limit=20')
    print(f'  Error: {ob.get("error", "N/A")}')
    if 'error' not in ob and ob.get('bids') and ob.get('asks'):
        bid_px = float(ob['bids'][0][0])
        ask_px = float(ob['asks'][0][0])
        bid_sz = float(ob['bids'][0][1])
        ask_sz = float(ob['asks'][0][1])
        total = bid_sz + ask_sz
        if total > 0:
            imbalance = (bid_sz - ask_sz) / total
            # Determine direction based on imbalance
            if imbalance > 0.15:  # 15% bid dominance
                direction = 'LONG 🟢 🚀'
            elif imbalance < -0.15:  # 15% ask dominance
                direction = 'SHORT 🔴 📉'
            else:
                direction = 'NEUTRAL 🟡 ⏸'
            print(f'  Bid: {bid_px}, Ask: {ask_px}')
            print(f'  Bid size: {bid_sz:.2f}, Ask size: {ask_sz:.2f}')
            print(f'  Imbalance: {imbalance:.2%} -> {direction}')
        else:
            print('  No imbalance data')
    else:
        print('  No orderbook data available')
    print()