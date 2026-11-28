import json, urllib.request

BASE = 'https://demo-fapi.binance.com'

def api(path):
    try:
        return json.load(urllib.request.urlopen(f'{BASE}{path}', timeout=10))
    except Exception as e:
        return {'error': str(e)}

# Check orderbook
ob = api('/fapi/v3/depth?symbol=SOLUSDT&limit=20')
print('Full response keys:', list(ob.keys()) if isinstance(ob,dict) else type(ob))
print('Bids count:', len(ob.get('bids', [])))
print('Asks count:', len(ob.get('asks', [])))
if ob.get('bids'):
    print('First bid:', ob['bids'][0])
if ob.get('asks'):
    print('First ask:', ob['asks'][0])