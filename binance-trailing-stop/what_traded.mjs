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
// Income history = realized PnL per trade (incluye funding/fees translúcidos)
const inc = await req("/fapi/v1/income", { incomeType: "REALIZED_PNL", limit: 30 });
let tot = 0;
console.log("=== REALIZED PNL (últimos 30) ===");
for (const i of inc) {
  tot += parseFloat(i.income);
  const ts = new Date(i.time).toISOString().slice(5, 16).replace("T", " ");
  const s = parseFloat(i.income) >= 0 ? "+" : "";
  console.log(" " + ts + " " + i.symbol + " " + s + i.income);
}
console.log("TOTAL: " + (tot >= 0 ? "+" : "") + tot.toFixed(4) + " USDT");
// Posiciones abiertas ahora
const pos = await req("/fapi/v3/positionRisk");
const open = (pos || []).filter((x) => parseFloat(x.positionAmt) !== 0);
console.log("\n=== ABIERTAS AHORA ===");
for (const p of open) {
  console.log(` ${p.symbol} ${parseFloat(p.positionAmt) > 0 ? "LONG" : "SHORT"} ${p.positionAmt} entry=${p.entryPrice} mark=${p.markPrice} pnl=${p.unRealizedProfit}`);
}
if (!open.length) console.log(" (ninguna)");
process.exit(0);
