// binance-futures-helper: MCP opcional de control fino para Binance Futures.
// Visibilidad real de algo-orders (TP/SL) + auditoría y creación SIN duplicados.
// Lee credenciales del entorno (NO hardcodeadas): BINANCE_API_KEY / BINANCE_API_SECRET / BINANCE_BASE_URL
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";
import crypto from "node:crypto";

const API_KEY = process.env.BINANCE_API_KEY || "";
const API_SECRET = process.env.BINANCE_API_SECRET || "";
const BASE_URL = (process.env.BINANCE_BASE_URL || "https://fapi.binance.com").replace(/\/+$/, "");
const RECV_WINDOW = process.env.BINANCE_RECV_WINDOW || "50000";

let timeOffset = 0;
let lastSync = 0;

async function syncTime(force = false) {
  const now = Date.now();
  if (!force && now - lastSync < 30 * 60 * 1000) return;
  try {
    const r = await fetch(`${BASE_URL}/fapi/v1/time`);
    const j = await r.json();
    timeOffset = j.serverTime - Date.now();
    lastSync = now;
    console.error(`[bf-helper] time sync: offset=${timeOffset}ms base=${BASE_URL}`);
  } catch (e) {
    console.error(`[bf-helper] time sync failed: ${e.message}`);
  }
}

function sign(query) {
  return crypto.createHmac("sha256", API_SECRET).update(query).digest("hex");
}

async function request(method, path, params = {}, signed = false, retries = 2) {
  for (let attempt = 0; attempt <= retries; attempt++) {
    try {
      if (signed) {
        if (!API_KEY || !API_SECRET) throw new Error("BINANCE_API_KEY / BINANCE_API_SECRET no configurados");
        await syncTime();
        if (Date.now() + timeOffset - lastSync > 30 * 60 * 1000) await syncTime(true);
      }
      const q = new URLSearchParams();
      for (const [k, v] of Object.entries(params)) {
        if (v !== undefined && v !== null && v !== "") q.append(k, String(v));
      }
      if (signed) {
        q.append("recvWindow", RECV_WINDOW);
        q.append("timestamp", String(Date.now() + timeOffset));
        q.append("signature", sign(q.toString()));
      }
      const qs = q.toString();
      const url = signed ? `${BASE_URL}${path}?${qs}` : `${BASE_URL}${path}${qs ? `?${qs}` : ""}`;
      const headers = { "Content-Type": "application/json" };
      if (signed) headers["X-MBX-APIKEY"] = API_KEY;
      const res = await fetch(url, { method, headers, signal: AbortSignal.timeout(15000) });
      const text = await res.text();
      let data;
      try { data = JSON.parse(text); } catch { data = text; }
      if (!res.ok) {
        const msg = typeof data === "object" ? JSON.stringify(data) : text;
        if (typeof data === "object" && (data.code === -1021 || data.code === -1022)) await syncTime(true);
        throw new Error(`Binance API ${res.status}: ${msg}`);
      }
      return data;
    } catch (e) {
      if (attempt < retries && (e.name === "TimeoutError" || e.message.includes("fetch failed") || e.message.includes("network"))) {
        await new Promise(r => setTimeout(r, 1000 * (attempt + 1)));
        continue;
      }
      throw e;
    }
  }
}

const Sym = z.string().describe("Par de trading, ej. BTCUSDT");

const server = new McpServer({ name: "binance-futures-helper", version: "1.0.0" });

// 1) Lista REAL de algo-orders vivos (TP/SL condicionales). Esto es lo que faltaba.
server.registerTool("list_algos", {
  title: "List Algo Orders (TP/SL vivos)",
  description: "Lista TODAS las órdenes condicionales (Algo Orders / TP/SL) actualmente vivas de un símbolo. Devuelve algoId, tipo, lado, triggerPrice, cantidad, estado. Visibilidad real que get_open_orders no muestra.",
  inputSchema: { symbol: Sym },
}, async ({ symbol }) => {
  const d = await request("GET", "/fapi/v1/openAlgoOrders", { symbol: symbol.toUpperCase() }, true);
  const rows = (d || []).map(o => ({
    algoId: o.algoId,
    symbol: o.symbol,
    side: o.side,
    type: o.type,
    positionSide: o.positionSide,
    triggerPrice: o.triggerPrice,
    quantity: o.quantity,
    reduceOnly: o.reduceOnly,
    closePosition: o.closePosition,
    algoStatus: o.algoStatus,
  }));
  return { content: [{ type: "text", text: JSON.stringify(rows, null, 2) }] };
});

// 2) Auditoría: posición vs algos, detecta duplicados y huecos.
server.registerTool("audit_position", {
  title: "Audit Position Protection",
  description: "Audita la protección de una posición: muestra la posición abierta y todos sus algo-orders vivos, agrupados por tipo (SL/TP), y señala DUPLICADOS o faltantes. Previene el error de apilar órdenes repetidas.",
  inputSchema: { symbol: Sym },
}, async ({ symbol }) => {
  const s = symbol.toUpperCase();
  const [pos, algos] = await Promise.all([
    request("GET", "/fapi/v3/positionRisk", {}, true),
    request("GET", "/fapi/v1/openAlgoOrders", { symbol: s }, true),
  ]);
  const p = (pos || []).find(x => x.symbol === s && parseFloat(x.positionAmt) !== 0);
  const live = (algos || []).filter(a => a.symbol === s);
  const sl = live.filter(a => a.closePosition === true || (a.type === "STOP_MARKET"));
  const tp = live.filter(a => a.closePosition !== true && (a.type === "TAKE_PROFIT_MARKET" || a.type === undefined));
  const report = {
    position: p ? {
      side: p.positionSide, amt: p.positionAmt, entry: p.entryPrice,
      mark: p.markPrice, liq: p.liquidationPrice, leverage: p.leverage,
    } : null,
    aliveAlgos: live.length,
    SL: sl.map(a => ({ algoId: a.algoId, trigger: a.triggerPrice, closePosition: a.closePosition })),
    TP: tp.map(a => ({ algoId: a.algoId, trigger: a.triggerPrice, qty: a.quantity })),
    warnings: [],
  };
  if (!p) report.warnings.push("NO HAY POSICIÓN ABIERTA para este símbolo.");
  if (sl.length > 1) report.warnings.push(`DUPLICADO: ${sl.length} SL vivos. Debe haber solo 1.`);
  if (sl.length === 0 && p) report.warnings.push("SIN SL: posición descubierta a la baja.");
  // Agrupa TP por trigger para detectar duplicados
  const tpByTrigger = {};
  tp.forEach(a => { tpByTrigger[a.triggerPrice] = (tpByTrigger[a.triggerPrice] || 0) + 1; });
  Object.entries(tpByTrigger).forEach(([trig, n]) => {
    if (n > 1) report.warnings.push(`DUPLICADO TP @${trig}: ${n} órdenes iguales.`);
  });
  return { content: [{ type: "text", text: JSON.stringify(report, null, 2) }] };
});

// 3) set_protection CON DEDUPE: solo crea lo que falta, y nunca duplica.
server.registerTool("set_protection", {
  title: "Set Protection (dedupe)",
  description: "Crea SL + TP1 + TP2 para una posición LONG, PERO primero lista los algo-orders vivos y SOLO crea los que faltan. Nunca apila duplicados. Devuelve el estado final de protección.",
  inputSchema: {
    symbol: Sym,
    slPrice: z.number().describe("Precio disparador del SL (STOP_MARKET, closePosition)"),
    tp1Price: z.number().describe("Precio TP1"),
    tp1Qty: z.number().describe("Cantidad a cerrar en TP1 (ej. 0.08)"),
    tp2Price: z.number().describe("Precio TP2"),
    tp2Qty: z.number().describe("Cantidad a cerrar en TP2 (ej. 0.09)"),
    positionSide: z.enum(["LONG", "SHORT"]).optional().describe("Default LONG"),
  },
}, async ({ symbol, slPrice, tp1Price, tp1Qty, tp2Price, tp2Qty, positionSide }) => {
  const s = symbol.toUpperCase();
  const ps = positionSide || "LONG";
  // Leer vivos primero
  const live = await request("GET", "/fapi/v1/openAlgoOrders", { symbol: s }, true);
  const alive = (live || []).filter(a => a.symbol === s);
  const hasSL = alive.some(a => a.closePosition === true || a.type === "STOP_MARKET");
  const hasTP1 = alive.some(a => a.closePosition !== true && (a.type === "TAKE_PROFIT_MARKET" || a.type === undefined) && parseFloat(a.triggerPrice) === tp1Price);
  const hasTP2 = alive.some(a => a.closePosition !== true && (a.type === "TAKE_PROFIT_MARKET" || a.type === undefined) && parseFloat(a.triggerPrice) === tp2Price);

  const created = [];
  const skipped = [];
  if (hasSL) skipped.push("SL ya existe, no se duplica");
  else {
    const d = await request("POST", "/fapi/v1/algoOrder", {
      algoType: "CONDITIONAL", symbol: s, side: "SELL", type: "STOP_MARKET",
      triggerPrice: slPrice, closePosition: true, positionSide: ps, workingType: "CONTRACT_PRICE",
    }, true);
    created.push({ kind: "SL", algoId: d.algoId, trigger: slPrice });
  }
  if (hasTP1) skipped.push(`TP1 @${tp1Price} ya existe`);
  else {
    const d = await request("POST", "/fapi/v1/algoOrder", {
      algoType: "CONDITIONAL", symbol: s, side: "SELL", type: "TAKE_PROFIT_MARKET",
      triggerPrice: tp1Price, quantity: tp1Qty, positionSide: ps, workingType: "CONTRACT_PRICE",
    }, true);
    created.push({ kind: "TP1", algoId: d.algoId, trigger: tp1Price });
  }
  if (hasTP2) skipped.push(`TP2 @${tp2Price} ya existe`);
  else {
    const d = await request("POST", "/fapi/v1/algoOrder", {
      algoType: "CONDITIONAL", symbol: s, side: "SELL", type: "TAKE_PROFIT_MARKET",
      triggerPrice: tp2Price, quantity: tp2Qty, positionSide: ps, workingType: "CONTRACT_PRICE",
    }, true);
    created.push({ kind: "TP2", algoId: d.algoId, trigger: tp2Price });
  }
  return { content: [{ type: "text", text: JSON.stringify({ created, skipped, aliveBefore: alive.length }, null, 2) }] };
});

// 4) Cancelar algo por ID (delegado fino).
server.registerTool("cancel_algo", {
  title: "Cancel Algo Order",
  description: "Cancela una orden condicional (TP/SL) por algoId.",
  inputSchema: { symbol: Sym, algoId: z.number() },
}, async ({ symbol, algoId }) => {
  const d = await request("DELETE", "/fapi/v1/algoOrder", { symbol: symbol.toUpperCase(), algoId }, true);
  return { content: [{ type: "text", text: JSON.stringify(d) }] };
});

// 5) Cancelar TODOS los algos de un símbolo (limpieza segura antes de reconstruir).
server.registerTool("cancel_all_algos", {
  title: "Cancel All Algo Orders",
  description: "Cancela TODAS las órdenes condicionales (TP/SL) de un símbolo. Útil para limpiar duplicados antes de reconstruir protección con set_protection.",
  inputSchema: { symbol: Sym },
}, async ({ symbol }) => {
  const s = symbol.toUpperCase();
  const live = await request("GET", "/fapi/v1/openAlgoOrders", { symbol: s }, true);
  const results = [];
  for (const a of (live || [])) {
    try {
      const d = await request("DELETE", "/fapi/v1/algoOrder", { symbol: s, algoId: a.algoId }, true);
      results.push({ algoId: a.algoId, ok: true, status: d.code || "ok" });
    } catch (e) {
      results.push({ algoId: a.algoId, ok: false, error: e.message });
    }
  }
  return { content: [{ type: "text", text: JSON.stringify(results, null, 2) }] };
});

process.on("uncaughtException", (e) => console.error(`[bf-helper] uncaught: ${e.message}`));
process.on("unhandledRejection", (e) => console.error(`[bf-helper] unhandled: ${e?.message || e}`));

const transport = new StdioServerTransport();
console.error(`[bf-helper] iniciando: base=${BASE_URL} key=${API_KEY ? API_KEY.slice(0, 8) + "..." : "NO CONFIGURADA"}`);
await syncTime(true);
await server.connect(transport);
