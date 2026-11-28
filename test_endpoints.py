import json, urllib.request

BASE = 'https://demo-fapi.binance.com'

# Test various endpoints
tests = [
    '/fapi/v1/exchangeInfo',
    '/fapi/v1/ticker/24hr?symbol=SOLUSDT',
    '/fapi/v1/ticker/24hr?symbol=BTCUSDT',
    '/fapi/v1/ticker/24hr?symbol=ETHUSDT',
]

for path in tests:
    print(f'Testing {path}:')
    try:
        d = json.load(urllib.request.urlopen(f'{BASE}{path}', timeout=5))
        print(f'  OK - keys: {list(d.keys())[:5]}')
    except Exception as e:
        print(f'  Error: {e}')