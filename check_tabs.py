import json, urllib.request
CDP = 'http://127.0.0.1:9222'
d = json.load(urllib.request.urlopen(f'{CDP}/json/list', timeout=10))
tabs = [t for t in d if t.get('type')=='page' and 'binance.com/en/square' in t.get('url','')]
print(f'Square tabs: {len(tabs)}')
for t in tabs[:3]:
    print(f'  - {t.get("url","")[:80]}...')