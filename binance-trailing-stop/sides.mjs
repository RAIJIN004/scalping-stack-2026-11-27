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
const syms = ["RUNEUSDT", "DOTUSDT", "ETHFIUSDT", "METUSDT", "MARSCOINUSDT", "SOPHUSDT", "MINAUSDT", "EIGENUSDT", "RAYSOLUSDT"];
let nLong = 0, nShort = 0;
for (const s of syms) {
  try {
    const tr = await req("/fapi/v1/userTrades", { symbol: s, limit: 10 });
    const buys = tr.filter((t) => t.side === "BUY").length;
    const sells = tr.filter((t) => t.side === "SELL").length;
    console.log(s + ": BUY=" + buys + " SELL=" + sells);
    nLong += buys; nShort += sells;
  } catch (e) { console.log(s + ": error " + String(e.message).slice(0, 60)); }
}
console.log("TOTAL fills BUY=" + nLong + " SELL=" + nShort);
process.exit(0);
