import json, urllib.request, hmac, hashlib, time, urllib.parse, re

with open('C:/Users/jhonv/AppData/Local/hermes/config.yaml') as f:
    text = f.read()
key = re.search(r'BINANCE_API_KEY:\s*(\S+)', text).group(1)
secret = re.search(r'BINANCE_API_SECRET:\s*(\S+)', text).group(1)

req = urllib.request.Request('https://fapi.binance.com/fapi/v1/account')
req.add_header('X-MBX-APIKEY', key)
timestamp = int(time.time()*1000)
params = {'timestamp': timestamp}
query = urllib.parse.urlencode(params)
sig = hmac.new(secret.encode(), query.encode(), hashlib.sha256).hexdigest()
req2 = urllib.request.Request(f'https://fapi.binance.com/fapi/v1/account?{query}&signature={sig}')
with urllib.request.urlopen(req2, timeout=10) as r:
    acc = json.loads(r.read())
print('PositionSide mode:', acc.get('positionSide', 'NOT SET'))
for p in acc.get('positions', []):
    if float(p['positionAmt']) != 0:
        print(f"Position: {p['symbol']} {p['positionSide']} {p['positionAmt']} entry={p['entryPrice']}")
    else:
        print(f"No position: {p['symbol']} {p['positionSide']}")
