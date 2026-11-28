// binance-trailing-stop: MCP de trailing stop NATIVO para Binance Futures.
// Cuenta elegida por BINANCE_ACCOUNT (testnet por defecto; real solo si se pide
// explicitamente). Lee credenciales del entorno:
//   BINANCE_API_KEY / BINANCE_API_SECRET / BINANCE_BASE_URL
// v1.1.0: trailing via POST /fapi/v1/algoOrder (algoType=CONDITIONAL,
// type=TRAILING_STOP_MARKET). El endpoint /fapi/v1/order rechaza trailing con
// -4120 desde la migración de algo-orders de Binance (nov-2025).
// Campos correctos: quantity (sin reduceOnly/closePosition), callbackRate,
// activatePrice (NO activationPrice), workingType, positionSide.
// Todas las escrituras tienen dryRun:true por defecto para no disparar órdenes reales sin confirmación.
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";
import crypto from "node:crypto";

const API_KEY = process.env.BINANCE_API_KEY || "";
const API_SECRET = process.env.BINANCE_API_SECRET || "";
const BASE_URL = (process.env.BINANCE_BASE_URL || "https://demo-fapi.binance.com").replace(/\/+$/, "");
const RECV_WINDOW = process.env.BINANCE_RECV_WINDOW || "50000";
const ACCOUNT = process.env.BINANCE_ACCOUNT || "testnet";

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
    console.error(`[trailing-stop] time sync: offset=${timeOffset}ms base=${BASE_URL}`);
  } catch (e) {
    console.error(`[trailing-stop] time sync failed: ${e.message}`);
  }
}

function sign(query) {
  return crypto.createHmac("sha256", API_SECRET).update(query).digest("hex");
}

async function request(method, path, params = {}, signed = false, retries = 3) {
  for (let attempt = 0; attempt <= retries; attempt++) {
    try {
      if (signed) {
        if (!API_KEY || !API_SECRET) throw new Error("BINANCE_API_KEY / BINANCE_API_SECRET no configurados");
        await syncTime();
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
        throw new Error(`Binance API ${res.status} [code=${typeof data === "object" ? data.code : "?"}]: ${msg}`);
      }
      return data;
    } catch (e) {
      const transient = e.name === "TimeoutError" || String(e.message).includes("fetch failed") || String(e.message).includes("ECONNRESET");
      if (attempt < retries && transient) {
        await new Promise((r) => setTimeout(r, 1000 * Math.pow(2, attempt)));
        continue;
      }
      throw e;
    }
  }
}

const Sym = z.string().describe("Par de futuros, ej. BTCUSDT");
const PositionSide = z.enum(["LONG", "SHORT"]).describe("Dirección de la posición a proteger");

function normAlgos(d) {
  if (!d) return [];
  if (Array.isArray(d)) return d;
  if (Array.isArray(d.orders)) return d.orders;
  return [];
}

function buildTrailingParams({ symbol, positionSide, callbackRate, activationPrice, quantity, workingType }) {
  const s = symbol.toUpperCase();
  if (!(callbackRate >= 0.1 && callbackRate <= 5)) {
    throw new Error("callbackRate debe estar entre 0.1 y 5 (porcentaje, ej. 0.8 = 0.8%)");
  }
  if (activationPrice !== undefined && !(activationPrice > 0)) {
    throw new Error("activationPrice debe ser > 0");
  }
  if (quantity === undefined || !(quantity > 0)) {
    throw new Error("quantity requerida y > 0 (el trailing-algo no acepta closePosition)");
  }
  const side = positionSide === "LONG" ? "SELL" : "BUY";
  const body = {
    algoType: "CONDITIONAL",
    symbol: s,
    side,
    type: "TRAILING_STOP_MARKET",
    quantity,
    callbackRate,
    workingType: workingType || "CONTRACT_PRICE",
    positionSide,
  };
  // OJO: el campo correcto es activatePrice (activationPrice lo ignora Binance)
  if (activationPrice !== undefined) body.activatePrice = activationPrice;
  // NOTA: sin reduceOnly (prohibido en Hedge Mode) y sin closePosition
  // (el endpoint algo no lo honra para trailing). quantity manda.
  return body;
}

const server = new McpServer({ name: "binance-trailing-stop", version: "1.1.0" });

// 1) Crear trailing stop (dry-run por defecto)
server.registerTool("place_trailing_stop", {
  title: "Place Trailing Stop (Futures)",
  description: "Crea un TRAILING_STOP_MARKET vía Algo Orders en Binance Futures REAL. Sin quantity usa el tamaño total de la posición abierta. dryRun:true por defecto: devuelve el preview SIN enviar la orden. Pon dryRun:false para ejecutar de verdad.",
  inputSchema: {
    symbol: Sym,
    positionSide: PositionSide,
    callbackRate: z.number().describe("Distancia de arrastre en % (0.1 a 5). Ej. 0.8 = 0.8% por debajo del máximo (LONG)"),
    activationPrice: z.number().optional().describe("Precio de activación opcional (se envía como activatePrice). Si se omite, el trailing arranca de inmediato"),
    quantity: z.number().optional().describe("Cantidad a proteger. Si se omite se usa la posición abierta completa"),
    workingType: z.enum(["CONTRACT_PRICE", "MARK_PRICE"]).optional().describe("Default CONTRACT_PRICE"),
    dryRun: z.boolean().optional().describe("Default true. true = solo preview, false = ejecuta orden real"),
  },
}, async ({ symbol, positionSide, callbackRate, activationPrice, quantity, workingType, dryRun }) => {
  const isDry = dryRun !== false;
  let qty = quantity;
  if (qty === undefined) {
    // Sin quantity: usar el tamaño completo de la posición abierta
    const pos = await request("GET", "/fapi/v3/positionRisk", {}, true);
    const s = symbol.toUpperCase();
    const p = (pos || []).find((x) => x.symbol === s && x.positionSide === positionSide && parseFloat(x.positionAmt) !== 0)
      || (pos || []).find((x) => x.symbol === s && parseFloat(x.positionAmt) !== 0);
    if (!p) throw new Error(`Sin quantity y no hay posición abierta en ${s}: indica quantity manualmente.`);
    qty = Math.abs(parseFloat(p.positionAmt));
  }
  const body = buildTrailingParams({ symbol, positionSide, callbackRate, activationPrice, quantity: qty, workingType });
  if (isDry) {
    return { content: [{ type: "text", text: JSON.stringify({ dryRun: true, preview: body, note: "No se envió ninguna orden. Repite con dryRun:false para ejecutar en REAL." }, null, 2) }] };
  }
  const d = await request("POST", "/fapi/v1/algoOrder", body, true);
  return { content: [{ type: "text", text: JSON.stringify({ dryRun: false, algoOrder: d }, null, 2) }] };
});

// 2) Listar trailing stops vivos (openOrders + algoOrders)
server.registerTool("list_trailing_stops", {
  title: "List Trailing Stops",
  description: "Lista los trailing stops vivos en futuros REAL. Revisa /fapi/v1/openOrders (tipo TRAILING_STOP_MARKET) y /fapi/v1/openAlgoOrders. Si pasas symbol filtra, si no trae todo.",
  inputSchema: {
    symbol: z.string().optional().describe("Opcional. Ej. BTCUSDT. Si se omite lista todos los símbolos"),
  },
}, async ({ symbol }) => {
  const s = symbol ? symbol.toUpperCase() : undefined;
  const [orders, algosRaw] = await Promise.all([
    request("GET", "/fapi/v1/openOrders", s ? { symbol: s } : {}, true),
    request("GET", "/fapi/v1/openAlgoOrders", s ? { symbol: s } : {}, true),
  ]);
  const algos = normAlgos(algosRaw);
  const trailingOrders = (orders || []).filter((o) => o.type === "TRAILING_STOP_MARKET");
  const isTrailing = (a) => ["TRAILING_STOP_MARKET"].includes(a.orderType || a.type || a.origType);
  const trailingAlgos = algos.filter(isTrailing);
  return {
    content: [{
      type: "text",
      text: JSON.stringify({
        symbol: s || "ALL",
        trailingOrders: trailingOrders.map((o) => ({
          orderId: o.orderId, symbol: o.symbol, side: o.side, positionSide: o.positionSide,
          callbackRate: o.callbackRate, activatePrice: o.activatePrice, priceRate: o.priceRate,
          origQty: o.origQty, executedQty: o.executedQty, status: o.status, workingType: o.workingType,
          closePosition: o.closePosition, reduceOnly: o.reduceOnly,
        })),
        trailingAlgos: trailingAlgos.map((a) => ({
          algoId: a.algoId, symbol: a.symbol, side: a.side, positionSide: a.positionSide,
          callbackRate: a.callbackRate, activatePrice: a.activatePrice,
          quantity: a.quantity, status: a.algoStatus || a.status,
          isActivated: a.isActivated,
        })),
        counts: { trailingOrders: trailingOrders.length, trailingAlgos: trailingAlgos.length },
      }, null, 2),
    }],
  };
});

// 3) Cancelar trailing stop (orderId o algoId)
server.registerTool("cancel_trailing_stop", {
  title: "Cancel Trailing Stop",
  description: "Cancela un trailing stop vivo. Pasa orderId (órdenes /fapi/v1/order) O algoId (algo-orders). Requiere symbol siempre.",
  inputSchema: {
    symbol: Sym,
    orderId: z.number().optional().describe("Order ID de /fapi/v1/openOrders"),
    algoId: z.number().optional().describe("Algo ID de /fapi/v1/openAlgoOrders"),
  },
}, async ({ symbol, orderId, algoId }) => {
  const s = symbol.toUpperCase();
  if ((orderId === undefined && algoId === undefined) || (orderId !== undefined && algoId !== undefined)) {
    throw new Error("Pasa exactamente uno: orderId O algoId (no ambos, no ninguno)");
  }
  if (orderId !== undefined) {
    const d = await request("DELETE", "/fapi/v1/order", { symbol: s, orderId }, true);
    return { content: [{ type: "text", text: JSON.stringify({ cancelled: "order", orderId, result: d }, null, 2) }] };
  }
  const d = await request("DELETE", "/fapi/v1/algoOrder", { symbol: s, algoId }, true);
  return { content: [{ type: "text", text: JSON.stringify({ cancelled: "algo", algoId, result: d }, null, 2) }] };
});

// 4) Reemplazar trailing (cancela y crea uno nuevo; respeta dryRun)
server.registerTool("replace_trailing_stop", {
  title: "Replace Trailing Stop",
  description: "Reemplaza un trailing stop: cancela el existente (orderId o algoId) y crea uno nuevo con los parámetros dados. Útil porque Binance no permite editar callbackRate/activation en vivo. dryRun:true por defecto (solo preview del nuevo, pero el cancel SÍ se ejecuta si lo pides... por eso exige confirmReplace:true para tocar la orden viva).",
  inputSchema: {
    symbol: Sym,
    positionSide: PositionSide,
    callbackRate: z.number().describe("Nuevo callbackRate % (0.1 a 5)"),
    orderId: z.number().optional().describe("Order ID a cancelar"),
    algoId: z.number().optional().describe("Algo ID a cancelar"),
    activationPrice: z.number().optional(),
    quantity: z.number().optional(),
    workingType: z.enum(["CONTRACT_PRICE", "MARK_PRICE"]).optional(),
    dryRun: z.boolean().optional().describe("Default true = solo preview del nuevo trailing"),
    confirmReplace: z.boolean().optional().describe("Obligatorio true para cancelar la orden viva. Sin esto NO se cancela nada"),
  },
}, async ({ symbol, positionSide, callbackRate, orderId, algoId, activationPrice, quantity, workingType, dryRun, confirmReplace }) => {
  const s = symbol.toUpperCase();
  const preview = buildTrailingParams({ symbol: s, positionSide, callbackRate, activationPrice, quantity, workingType });
  const isDry = dryRun !== false;
  let cancelled = null;
  if (confirmReplace === true) {
    if (orderId !== undefined) {
      cancelled = await request("DELETE", "/fapi/v1/order", { symbol: s, orderId }, true);
    } else if (algoId !== undefined) {
      cancelled = await request("DELETE", "/fapi/v1/algoOrder", { symbol: s, algoId }, true);
    } else {
      throw new Error("confirmReplace:true pero no pasaste orderId ni algoId");
    }
  }
  if (isDry) {
    return { content: [{ type: "text", text: JSON.stringify({ dryRun: true, cancelled, newPreview: preview, note: "Vieja orden " + (cancelled ? "cancelada" : "NO tocada (faltó confirmReplace:true)") + ". Nueva NO enviada. Repite con dryRun:false + confirmReplace:true para ejecutar." }, null, 2) }] };
  }
  const d = await request("POST", "/fapi/v1/algoOrder", preview, true);
  return { content: [{ type: "text", text: JSON.stringify({ dryRun: false, cancelled, newOrder: d }, null, 2) }] };
});

// 5) Auditoría: posición + trailing vivo
server.registerTool("audit_trailing", {
  title: "Audit Trailing Protection",
  description: "Audita si una posición en futuros REAL tiene trailing stop vivo. Muestra posición abierta, trailing orders/algos y warnings (sin trailing, duplicados). Solo lectura, sin riesgo.",
  inputSchema: { symbol: Sym },
}, async ({ symbol }) => {
  const s = symbol.toUpperCase();
  const [pos, orders, algosRaw] = await Promise.all([
    request("GET", "/fapi/v3/positionRisk", {}, true),
    request("GET", "/fapi/v1/openOrders", { symbol: s }, true),
    request("GET", "/fapi/v1/openAlgoOrders", { symbol: s }, true),
  ]);
  const algos = normAlgos(algosRaw);
  const p = (pos || []).find((x) => x.symbol === s && parseFloat(x.positionAmt) !== 0);
  const trailingOrders = (orders || []).filter((o) => o.type === "TRAILING_STOP_MARKET");
  const trailingAlgos = algos.filter((a) => ["TRAILING_STOP_MARKET"].includes(a.orderType || a.type || a.origType));
  const warnings = [];
  if (!p) warnings.push("NO HAY POSICIÓN ABIERTA para este símbolo.");
  if (p && trailingOrders.length + trailingAlgos.length === 0) warnings.push("SIN TRAILING: posición sin trailing stop vivo.");
  if (trailingOrders.length + trailingAlgos.length > 1) warnings.push(`DUPLICADO: ${trailingOrders.length + trailingAlgos.length} trailing vivos. Debe haber solo 1.`);
  return {
    content: [{
      type: "text",
      text: JSON.stringify({
        position: p ? { side: p.positionSide, amt: p.positionAmt, entry: p.entryPrice, mark: p.markPrice, leverage: p.leverage } : null,
        trailingOrders: trailingOrders.map((o) => ({ orderId: o.orderId, callbackRate: o.callbackRate, activatePrice: o.activatePrice, status: o.status })),
        trailingAlgos: trailingAlgos.map((a) => ({ algoId: a.algoId, triggerPrice: a.triggerPrice, status: a.algoStatus })),
        warnings,
      }, null, 2),
    }],
  };
});

process.on("uncaughtException", (e) => console.error(`[trailing-stop] uncaught: ${e.message}`));
process.on("unhandledRejection", (e) => console.error(`[trailing-stop] unhandled: ${e?.message || e}`));

const transport = new StdioServerTransport();
console.error(`[trailing-stop] iniciando: base=${BASE_URL} key=${API_KEY ? API_KEY.slice(0, 8) + "..." : "NO CONFIGURADA"}`);
await syncTime(true);
await server.connect(transport);
