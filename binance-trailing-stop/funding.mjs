import crypto from "node:crypto";
import fs from "node:fs";
const cfg = fs.readFileSync("C:\\Users\\jhonv\\AppData\\Local\\hermes\\config.yaml", "utf8");
const realBlock = (cfg.split("binance-futures-real:")[1] || "").split("\n  binance-")[0];
const KEY = (realBlock.match(/BINANCE_API_KEY:\s*(\S+)/) || [])[1];
const SEC = (realBlock.match(/BINANCE_API_SECRET:\s*(\S+)/) || [])[1];
const BASE = "https://fapi.binance.com";
const sign = (q) => crypto.createHmac("sha256", SEC).update(q).digest("hex");
let off = 0;
try { const t = await (await fetch(`${BASE}/fapi/v1/time`)).json(); off = t.serverTime - Date.now(); } catch {}
async function req(path, params = {}) {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) q.append(k, String(v));
  q.append("recvWindow", "50000");
  q.append("timestamp", String(Date.now() + off));
  q.append("signature", sign(q.toString()));
  const r = await fetch(`${BASE}${path}?${q}`, { headers: { "X-MBX-APIKEY": KEY } });
  const j = await r.json();
  if (!r.ok) throw new Error(`API ${r.status}: ${JSON.stringify(j)}`);
  return j;
}
// FUNDING_FEE: income negativo = pagaste funding.
// funding positivo (longs pagan) + tu pago negativo => estabas LONG, y viceversa.
const f = await req("/fapi/v1/income", { incomeType: "FUNDING_FEE", limit: 30 });
console.log("=== FUNDING (tu pago; +cobraste/-pagaste) ===");
const by = {};
for (const i of f) {
  by[i.symbol] = by[i.symbol] || [];
  by[i.symbol].push(i.income);
}
for (const [s, arr] of Object.entries(by)) {
  const fr = await (await fetch(`${BASE}/fapi/v1/fundingRate?symbol=${s}&limit=1`).then((r) => r.json()));
  const rate = fr.length ? parseFloat(fr[0].fundingRate) : 0;
  console.log(s + ": pagos=" + arr.join(",") + " | fundingRate actual=" + rate);
}
process.exit(0);
