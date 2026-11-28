import json, urllib.request

BASE = 'https://demo-fapi.binance.com'

def api(path):
    try:
        return json.load(urllib.request.urlopen(f'{BASE}{path}', timeout=10))
    except Exception as e:
        return {'error': str(e)}

# Check orderbook
ob = api('/fapi/v3/depth?symbol=SOLUSDT&limit=20')
print('Orderbook result:', 'error' in ob)
if 'error' not in ob:
    print('Bids:', ob.get('bids', [])[:3])
    print('Asks:', ob.get('asks', [])[:3])
    # Check imbalance
    if ob.get('bids') and ob.get('asks'):
        bid_px = float(ob['bids'][0][0])
        ask_px = float(ob['asks'][0][0])
        bid_sz = float(ob['bids'][0][1])
        ask_sz = float(ob['asks'][0][1])
        total = bid_sz + ask_sz
        if total > 0:
            imbalance = (bid_sz - ask_sz) / total
            print(f'Imbalance: {imbalance:.2%} (bid-heavy)' if imbalance > 0 else f'Imbalance: {abs(imbalance):.2%} (ask-heavy)')