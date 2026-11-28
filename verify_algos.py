"""Verify algo-orders for SOLUSDT using REAL credentials extracted from config.yaml.
Never prints full API keys. Uses PyYAML or falls back to line-scanning."""
import os, sys, json, hmac, hashlib, time, urllib.request, urllib.parse

CONFIG = "C:/Users/jhonv/AppData/Local/hermes/config.yaml"

def get_creds():
    """Extract REAL binance-futures-real creds from config.yaml"""
    # Try PyYAML first
    try:
        import yaml
        with open(CONFIG) as f:
            cfg = yaml.safe_load(f)
        mcp = cfg.get('mcpServers', {})
        if 'binance-futures-real' in mcp:
            e = mcp['binance-futures-real'].get('env', {})
            return e.get('BINANCE_API_KEY'), e.get('BINANCE_API_SECRET'), e.get('BINANCE_BASE_URL','https://fapi.binance.com')
    except ImportError:
        pass
    # Fallback: line-scan to find binance-futures-real block
    # The real credentials are the ones with base_url https://fapi.binance.com (NOT demo)
    keys = []
    with open(CONFIG) as f:
        in_real = False
        for line in f:
            if 'binance-futures-real:' in line:
                in_real = True
                continue
            if in_real and ('binance-square:' in line or 'binance-most-visited:' in line):
                break
            if in_real:
                keys.append(line.rstrip())
    # Find the real API_KEY (the one NOT from testnet - testnet url has demo-fapi)
    api_key = api_secret = base_url = None
    for line in keys:
        s = line.strip()
        if s.startswith('BINANCE_API_KEY:'):
            api_key = s.split(':',1)[1].strip()
        elif s.startswith('BINANCE_API_SECRET:'):
            api_secret = s.split(':',1)[1].strip()
        elif s.startswith('BINANCE_BASE_URL:'):
            base_url = s.split(':',1)[1].strip()
    return api_key, api_secret, base_url

api_key, api_secret, base_url = get_creds()
print(f"=== Extracted binance-futures-real creds from config.yaml ===")
print(f"API_KEY: {'***'+api_key[-4:] if api_key else 'NOT FOUND'}")
print(f"BASE_URL: {base_url}")

if not api_key or not api_secret:
    print("ERROR: credentials not found")
    sys.exit(1)

# --- Query openAlgoOrders (algo-orders = TP/SL) ---
symbol = "SOLUSDT"
ts = int(time.time() * 1000)
params = {"symbol": symbol, "timestamp": ts, "recvWindow": 60000}
qs = urllib.parse.urlencode(params)
sig = hmac.new(api_secret.encode(), qs.encode(), hashlib.sha256).hexdigest()
url = f"{base_url}/fapi/v1/openAlgoOrders?{qs}&signature={sig}"
req = urllib.request.Request(url, headers={"X-MBX-APIKEY": api_key})
try:
    resp = urllib.request.urlopen(req, timeout=15)
    data = json.loads(resp.read().decode())
except urllib.error.HTTPError as e:
    print(f"HTTP Error {e.code}: {e.read().decode()[:300]}")
    sys.exit(1)

print(f"\n=== openAlgoOrders for {symbol} ===")
if not data:
    print("NO ALGO-ORDERS FOUND — SL/TP missing! (need to recreate protection)")
else:
    print(f"Found {len(data)} algo-order(s):")
    for i, o in enumerate(data):
        print(f"\n[{i+1}] algoId: {o.get('algoId')}")
        print(f"   symbol:      {o.get('symbol')}")
        print(f"   type:        {o.get('type')}")
        print(f"   side:        {o.get('side')}")
        print(f"   positionSide: {o.get('positionSide')}")
        print(f"   triggerPrice: {o.get('triggerPrice')}")
        print(f"   quantity:     {o.get('quantity')}")
        print(f"   closePosition: {o.get('closePosition')}")
        print(f"   reduceOnly:   {o.get('reduceOnly')}")
        print(f"   algoStatus:   {o.get('algoStatus')}")
        print(f"   FULL: {json.dumps(o)}")
