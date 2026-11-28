import json, urllib.request

BASE = 'https://demo-fapi.binance.com'

for sym in ['SOLUSDT', 'BTCUSDT', 'ETHUSDT']:
    print(f'=== {sym} ===')
    try:
        d = json.load(urllib.request.urlopen(f'{BASE}/fapi/v1/ticker/24hr?symbol={sym}', timeout=5))
        print(f'  lastPrice: {d.get("lastPrice")}')
        print(f'  priceChangePercent: {d.get("priceChangePercent")}%')
        print(f'  highPrice: {d.get("highPrice")}')
        print(f'  lowPrice: {d.get("lowPrice")}')
        print(f'  openPrice: {d.get("openPrice")}')
        print(f'  volume: {d.get("baseAssetVolume")}')
    except Exception as e:
        print(f'  Error: {e}')
    print()