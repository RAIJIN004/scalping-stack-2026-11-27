import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";
import fs from "node:fs";
import path from "node:path";

const HERE = path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1"));
const STATE_DIR = process.env.SESSION_ALARM_STATE_DIR || path.join(HERE, "..", "state");
const ALARM_STATE_FILE = path.join(STATE_DIR, "alarm_state.json");

fs.mkdirSync(STATE_DIR, { recursive: true });

// ─── State Management ───
function loadState() {
  if (fs.existsSync(ALARM_STATE_FILE)) {
    return JSON.parse(fs.readFileSync(ALARM_STATE_FILE, "utf8"));
  }
  return { almas: [], last_pulse: null, iteration_count: 0 };
}

function saveState(state) {
  fs.writeFileSync(ALARM_STATE_FILE, JSON.stringify(state, null, 2), "utf8");
}

function generateId() {
  return `alarm_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
}

// ─── MCP Server ───
const server = new McpServer({ name: "session-alarm-mcp", version: "2.0.0" });

server.registerTool("set_alarm", {
  title: "Set Alarm",
  description: "Programa una alarma. SOLO UNA puede estar activa. Si existe una previa, la mata.",
  inputSchema: {
    minutes: z.number().min(0.5).max(1440).describe("Minutos para la alarma"),
    session_id: z.string().describe("ID de sesión destino"),
    message: z.string().optional().describe("Mensaje a entregar (default: 'Sesión reactivada.')"),
  },
}, async ({ minutes, session_id, message }) => {
  const state = loadState();
  
  // Matar alarmas activas previas (unicidad)
  const active = state.alarms.filter(a => a.status === "active");
  for (const a of active) {
    a.status = "killed";
    a.killed_reason = "replaced_by_new_alarm";
  }
  
  const alarm = {
    id: generateId(),
    session_id,
    message: message || "Sesión reactivada.",
    created_at: new Date().toISOString(),
    fire_at: new Date(Date.now() + minutes * 60 * 1000).toISOString(),
    status: "active",
  };
  
  state.alarms.push(alarm);
  saveState(state);
  
  return { content: [{ type: "text", text: JSON.stringify({ ok: true, alarm, killed: active.length }, null, 2) }] };
});

server.registerTool("list_alarms", {
  title: "List Alarms",
  description: "Lista todas las alarmas (activas, fired, killed).",
  inputSchema: {},
}, async () => {
  const state = loadState();
  return { content: [{ type: "text", text: JSON.stringify(state.alarms, null, 2) }] };
});

server.registerTool("kill_alarm", {
  title: "Kill Alarm",
  description: "Mata una alarma por ID.",
  inputSchema: {
    alarm_id: z.string().describe("ID de la alarma a matar"),
  },
}, async ({ alarm_id }) => {
  const state = loadState();
  const alarm = state.alarms.find(a => a.id === alarm_id);
  if (!alarm) {
    return { content: [{ type: "text", text: JSON.stringify({ ok: false, error: "alarm not found" }) }] };
  }
  alarm.status = "killed";
  alarm.killed_reason = "manual";
  saveState(state);
  return { content: [{ type: "text", text: JSON.stringify({ ok: true, alarm }, null, 2) }] };
});

server.registerTool("kill_all_alarms", {
  title: "Kill All Alarms",
  description: "Mata TODAS las alarmas activas.",
  inputSchema: {},
}, async () => {
  const state = loadState();
  let killed = 0;
  for (const a of state.alarms) {
    if (a.status === "active") {
      a.status = "killed";
      a.killed_reason = "kill_all";
      killed++;
    }
  }
  saveState(state);
  return { content: [{ type: "text", text: JSON.stringify({ ok: true, killed }, null, 2) }] };
});

server.registerTool("get_status", {
  title: "Get Status",
  description: "Obtiene el estado completo del sistema de alarmas.",
  inputSchema: {},
}, async () => {
  const state = loadState();
  const active = state.alarms.filter(a => a.status === "active");
  const fired = state.alarms.filter(a => a.status === "fired");
  const killed = state.alarms.filter(a => a.status === "killed");
  return { content: [{ type: "text", text: JSON.stringify({
    total: state.alarms.length,
    active: active.length,
    fired: fired.length,
    killed: killed.length,
    active_alarms: active,
    last_pulse: state.last_pulse,
    iteration_count: state.iteration_count || 0
  }, null, 2) }] };
});

server.registerTool("clear_history", {
  title: "Clear History",
  description: "Limpia el historial de alarmas fired/killed. Solo deja las activas.",
  inputSchema: {},
}, async () => {
  const state = loadState();
  const active = state.alarms.filter(a => a.status === "active");
  state.alarms = active;
  state.iteration_count = 0;
  saveState(state);
  return { content: [{ type: "text", text: JSON.stringify({ ok: true, remaining: active.length }, null, 2) }] };
});

// ─── Start ───
const transport = new StdioServerTransport();
console.error(`[session-alarm-mcp v2.0] listo — state=${STATE_DIR}`);
await server.connect(transport);
