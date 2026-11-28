import json, urllib.request

BASE = 'https://demo-fapi.binance.com'

def api(path):
    try:
        return json.load(urllib.request.urlopen(f'{BASE}{path}', timeout=10))
    except Exception as e:
        return {'error': str(e)}

# Try different endpoints
for path in ['/fapi/v1/depth', '/fapi/v3/depth', '/fapi/v2/depth']:
    ob = api(path)
    print(f'{path}: error={ob.get("error", "N/A")}', 'keys=', len(ob) if isinstance(ob,dict) and 'error' not in ob else 'N/A')
    if isinstance(ob,dict) and 'error' not in ob:
        print(f'  bids={len(ob.get("bids",[]))} asks={len(ob.get("asks",[]))}')