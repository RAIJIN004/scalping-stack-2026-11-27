import json, urllib.request

BASE = 'https://demo-fapi.binance.com'

def api(path):
    try:
        return json.load(urllib.request.urlopen(f'{BASE}{path}', timeout=10))
    except Exception as e:
        return {'error': str(e)}

# Check orderbook - try with proper formatting
ob = api('/fapi/v3/depth?symbol=SOLUSDT&limit=20')
print('Result has error:', 'error' in ob)
if 'error' not in ob:
    print('Bids count:', len(ob.get('bids', [])))
    print('Asks count:', len(ob.get('asks', [])))
    print('First bid:', ob.get('bids', [])[:1] if ob.get('bids') else 'none')
    print('First ask:', ob.get('asks', [])[:1] if ob.get('asks') else 'none')
else:
    print('Error:', ob.get('error'))