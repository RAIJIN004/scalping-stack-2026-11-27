// Verification script: query Binance Futures openAlgoOrders directly with REAL creds from config.yaml
// Never prints API keys. Reads them from config at runtime.
const fs = require('fs');
const crypto = require('crypto');
const https = require('https');

// --- 1. Read REAL credentials from config.yaml (binance-futures-real section) ---
const configPath = 'C:/Users/jhonv/AppData/Local/hermes/config.yaml';
const cfg = fs.readFileSync(configPath, 'utf8');

// Extract the binance-futures-real block
const realBlockMatch = cfg.match(/binance-futures-real:\n(?:.*\n)*?(?=binance-square:|\n  binance-square)/);
let apiKey, apiSecret, baseUrl;
if (realBlockMatch) {
  const block = realBlockMatch[0];
  const keyMatch = block.match(/BINANCE_API_KEY:\s*(.+)/);
  const secretMatch = block.match(/BINANCE_API_SECRET:\s*(.+)/);
  const urlMatch = block.match(/BINANCE_BASE_URL:\s*(.+)/);
  apiKey = keyMatch ? keyMatch[1].trim() : null;
  apiSecret = secretMatch ? secretMatch[1].trim() : null;
  baseUrl = urlMatch ? urlMatch[1].trim() : 'https://fapi.binance.com';
}

console.log('=== Credential source: binance-futures-real (from config.yaml) ===');
console.log(`API_KEY: ${apiKey ? '***' + apiKey.slice(-4) : 'NOT FOUND'}`);
console.log(`BASE_URL: ${baseUrl}`);

if (!apiKey || !apiSecret) {
  console.error('ERROR: Could not extract real credentials from config.yaml');
  process.exit(1);
}

// --- 2. Query openAlgoOrders for SOLUSDT ---
const symbol = 'SOLUSDT';
const timestamp = Date.now();
const query = `symbol=${symbol}&timestamp=${timestamp}`;
const signature = crypto.createHmac('sha256', apiSecret).update(query).digest('hex');
const url = `${baseUrl}/fapi/v1/openAlgoOrders?${query}&signature=${signature}`;

const options = {
  headers: { 'X-MBX-APIKEY': apiKey }
};

https.get(url, options, (res) => {
  let data = '';
  res.on('data', (chunk) => data += chunk);
  res.on('end', () => {
    console.log(`\n=== openAlgoOrders for ${symbol} (HTTP ${res.statusCode}) ===`);
    try {
      const parsed = JSON.parse(data);
      if (Array.isArray(parsed)) {
        if (parsed.length === 0) {
          console.log('NO ALGO-ORDERS FOUND — SL/TP missing!');
        } else {
          console.log(`Found ${parsed.length} algo-order(s):`);
          parsed.forEach((order, i) => {
            console.log(`\n[${i+1}] algoId: ${order.algoId || order.orderId}`);
            console.log(`   symbol: ${order.symbol}`);
            console.log(`   side: ${order.side}`);
            console.log(`   type: ${order.type}`);
            console.log(`   positionSide: ${order.positionSide || 'N/A'}`);
            console.log(`   stopPrice (trigger): ${order.stopPrice || order.workingType || order.reduceOnly}`);
            console.log(`   quantity: ${order.quantity || order.origQty}`);
            console.log(`   closePosition: ${order.closePosition}`);
            console.log(`   reduceOnly: ${order.reduceOnly}`);
            console.log(`   status: ${order.status}`);
            console.log(`   algoStatus: ${order.algoStatus || order.status}`);
            console.log(`   price: ${order.price || 'N/A'}`);
            // Print full order for complete audit
            console.log(`   FULL: ${JSON.stringify(order)}`);
          });
        }
      } else {
        console.log('Response:', data.substring(0, 2000));
      }
    } catch(e) {
      console.log('Raw response:', data.substring(0, 2000));
    }
  });
}).on('error', (e) => {
  console.error('Request error:', e.message);
});
