import json, urllib.request

# Check testnet connectivity first
try:
    d = json.load(urllib.request.urlopen('https://demo-fapi.binance.com/fapi/v3/ping', timeout=5))
    print('Testnet ping OK')
except Exception as e:
    print(f'Testnet ping failed: {e}')

# Check Square tabs  
CDP = 'http://127.0.0.1:9222'
d = json.load(urllib.request.urlopen(f'{CDP}/json/list', timeout=10))
tabs = [t for t in d if t.get('type')=='page' and 'binance.com/en/square' in t.get('url','')]
print(f'Square tabs open: {len(tabs)}')
for t in tabs:
    url = t.get('url','')
    print(f'  - {url[:60]}...')