import json, urllib.request
req = urllib.request.Request('https://fapi.binance.com/fapi/v1/exchangeInfo')
with urllib.request.urlopen(req, timeout=10) as r:
    info = json.loads(r.read())
for s in info['symbols']:
    if s['symbol'] in ['QUUSDT', 'WUSDT', 'SOONUSDT']:
        print(s['symbol'], 'status:', s['status'], 'positionSide:', s.get('positionSide','N/A'))
        for f in s['filters']:
            if f['filterType'] == 'LOT_SIZE':
                print('  stepSize:', f['stepSize'])
            elif f['filterType'] == 'PRICE_FILTER':
                print('  tickSize:', f['tickSize'])
