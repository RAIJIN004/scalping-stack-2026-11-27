#!/usr/bin/env python3
"""Session Loop MCP Server — v1.0.0

Schedules RECURRING, IN-SESSION wakeups using Hermes' native /loop engine
(``hermes_cli.loops``). Each fire is injected into the LIVE session through
the ordinary user-input path, so the agent answers **in the same chat the user
is watching** — no separate cron session, no lease stealing.

Why this replaced ``session-alarm-v2``
--------------------------------------
The old server created a Hermes cron job (``--script alarm_fire.py --no-agent``)
that shelled out to ``hermes chat -Q``. That wrote rows into ``state.db`` but
never rendered a turn in the live desktop chat (the external process held the
session lease as surface ``cli`` and the gateway refused the turn), so the
wakeup messages piled up unanswered. It also shared a single
``alarm_config.json`` across every alarm.

This server instead writes a native ``LoopState`` (``loop:<session_id>`` in
``state_meta``). The desktop/TUI gateway's per-session ticker sees it and
drives a normal turn — the agent replies in place.

Limitation (by design)
----------------------
The native /loop only fires while the target session is LIVE (open) in the
desktop / TUI / gateway. There is no background scheduler: if the app is
closed, nothing fires.
"""
import json
import os
import sqlite3
import sys
import time

# ─── Paths ───
HERMES_HOME = os.environ.get("HERMES_HOME", os.path.expanduser("~/AppData/Local/hermes"))
STATE_DB = os.path.join(HERMES_HOME, "state.db")
HERMES_AGENT = os.path.join(HERMES_HOME, "hermes-agent")
if HERMES_AGENT not in sys.path:
    sys.path.insert(0, HERMES_AGENT)

VERSION = "1.0.0"
SERVER_NAME = "session-loop"

# ─── Native loop engine ───
try:
    from hermes_cli.loops import (  # type: ignore
        LoopManager,
        load_loop,
        save_loop,
        list_active_loops,
        max_ticks_default,
        format_interval,
    )

    _LOOPS_OK = True
    _LOOPS_ERR = ""
except Exception as _e:  # pragma: no cover - import guard
    _LOOPS_OK = False
    _LOOPS_ERR = f"{type(_e).__name__}: {_e}"


# ─── Database helpers (session discovery) ───
def get_recent_sessions(limit=10):
    """Most recent sessions from state.db."""
    try:
        conn = sqlite3.connect(STATE_DB)
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, title, started_at, last_activity_at, message_count, source
            FROM sessions
            WHERE ended_at IS NULL OR ended_at > strftime('%s','now') - 86400
            ORDER BY last_activity_at DESC
            LIMIT ?
            """,
            (limit,),
        )
        rows = [
            {
                "id": r[0],
                "title": r[1] or "Sin título",
                "started_at": r[2],
                "last_activity_at": r[3],
                "message_count": r[4],
                "source": r[5],
            }
            for r in cur.fetchall()
        ]
        conn.close()
        return rows
    except Exception as e:
        return [{"error": str(e)}]


def get_session_by_id(session_id):
    try:
        conn = sqlite3.connect(STATE_DB)
        cur = conn.cursor()
        cur.execute(
            "SELECT id,title,started_at,last_activity_at,message_count,source "
            "FROM sessions WHERE id=?",
            (session_id,),
        )
        r = cur.fetchone()
        conn.close()
        if not r:
            return None
        return {
            "id": r[0],
            "title": r[1] or "Sin título",
            "started_at": r[2],
            "last_activity_at": r[3],
            "message_count": r[4],
            "source": r[5],
        }
    except Exception as e:
        return {"error": str(e)}


def auto_detect_session():
    """Most recent active session (best-effort). Pass session_id explicitly to be safe."""
    rows = get_recent_sessions(1)
    if rows and "error" not in rows[0]:
        return rows[0]
    return None


# ─── Loop state rendering ───
def _dump(state):
    if state is None:
        return None
    return {
        "prompt": state.prompt,
        "prompt_len": len(state.prompt or ""),
        "status": state.status,
        "mode": state.mode,
        "interval_seconds": state.interval_seconds,
        "interval_label": format_interval(state.interval_seconds) if state.interval_seconds else None,
        "times": state.times,
        "until": state.until,
        "max_ticks": state.max_ticks,
        "ticks_fired": state.ticks_fired,
        "awaiting_response": state.awaiting_response,
        "next_due_at": state.next_due_at,
        "last_fired_at": state.last_fired_at,
        "paused_reason": state.paused_reason,
        "last_stop_reason": state.last_stop_reason,
    }


# ─── Loop operations ───
def create_loop(session_id=None, message=None, interval_minutes=10, times=0,
                until="", max_ticks=None):
    """Create (or replace) a recurring in-session wakeup for a session."""
    if not _LOOPS_OK:
        return {"ok": False, "error": f"loop engine unavailable ({_LOOPS_ERR})"}
    sid = session_id
    if not sid:
        det = auto_detect_session()
        if not det:
            return {"ok": False, "error": "no session to target; pass session_id"}
        sid = det["id"]
    msg = (message or "").strip()
    if not msg:
        return {"ok": False, "error": "message is required"}
    try:
        mgr = LoopManager(session_id=sid)
        state = mgr.set(
            msg,
            interval_seconds=int(round(float(interval_minutes) * 60)),
            times=int(times or 0),
            until=str(until or ""),
        )
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}
    if max_ticks is not None:
        try:
            state.max_ticks = max(0, int(max_ticks))
            save_loop(sid, state)
        except Exception:
            pass
    return {"ok": True, "session_id": sid, "loop": _dump(state)}


def list_loops(session_id=None):
    if not _LOOPS_OK:
        return {"ok": False, "error": f"loop engine unavailable ({_LOOPS_ERR})"}
    if session_id:
        return {"session_id": session_id, "loop": _dump(load_loop(session_id))}
    active = [{"session_id": s, **_dump(st)} for s, st in list_active_loops()]
    return {"active_count": len(active), "active": active}


def delete_loop(session_id):
    if not _LOOPS_OK:
        return {"ok": False, "error": f"loop engine unavailable ({_LOOPS_ERR})"}
    if not session_id:
        return {"ok": False, "error": "session_id is required"}
    had = LoopManager(session_id=session_id).clear()
    return {"ok": True, "cleared": bool(had), "session_id": session_id}


def delete_all_loops():
    if not _LOOPS_OK:
        return {"ok": False, "error": f"loop engine unavailable ({_LOOPS_ERR})"}
    cleared = []
    for sid, _st in list_active_loops():
        if LoopManager(session_id=sid).clear():
            cleared.append(sid)
    return {"ok": True, "cleared_count": len(cleared), "cleared": cleared}


def pause_loop(session_id, reason="user-paused"):
    if not _LOOPS_OK:
        return {"ok": False, "error": f"loop engine unavailable ({_LOOPS_ERR})"}
    st = LoopManager(session_id=session_id).pause(reason=reason)
    return {"ok": st is not None, "loop": _dump(st)}


def resume_loop(session_id):
    if not _LOOPS_OK:
        return {"ok": False, "error": f"loop engine unavailable ({_LOOPS_ERR})"}
    st = LoopManager(session_id=session_id).resume()
    return {"ok": st is not None, "loop": _dump(st)}


def get_status():
    engines_ok = _LOOPS_OK
    active = []
    if engines_ok:
        try:
            active = [{"session_id": s, **_dump(st)} for s, st in list_active_loops()]
        except Exception as e:
            active = [{"error": f"{type(e).__name__}: {e}"}]
    return {
        "server": SERVER_NAME,
        "version": VERSION,
        "loop_engine_ok": engines_ok,
        "loop_engine_error": _LOOPS_ERR,
        "default_max_ticks": max_ticks_default() if engines_ok else None,
        "active_loop_count": len([a for a in active if "session_id" in a]),
        "active_loops": active,
        "recent_sessions": get_recent_sessions(5),
        "note": "Native /loop wakeups fire only while the session is LIVE (open) in the desktop/TUI/gateway.",
    }


# ─── MCP protocol ───
def send_response(msg_id, result):
    print(json.dumps({"jsonrpc": "2.0", "id": msg_id, "result": result}), flush=True)


def send_error(msg_id, code, message):
    print(json.dumps({"jsonrpc": "2.0", "id": msg_id, "error": {"code": code, "message": message}}), flush=True)


TOOLS = [
    {
        "name": "create_loop",
        "description": (
            "Crea (o reemplaza) un wakeup recurrente EN-SESIÓN para un chat. "
            "El agente responde en el MISMO chat. Si no se da session_id, "
            "auto-detecta la sesión más reciente. Alias legado: create_alarm."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "session_id": {"type": "string", "description": "ID de sesión (opcional)"},
                "message": {"type": "string", "description": "Prompt a reinyectar en cada ciclo"},
                "interval_minutes": {"type": "number", "description": "Minutos entre ciclos (min 0.5)", "default": 10},
                "times": {"type": "integer", "description": "Nº máximo de ciclos (0 = sin límite)", "default": 0},
                "until": {"type": "string", "description": "Condición de parada juzgada (opcional)"},
                "max_ticks": {"type": "integer", "description": "Tope de seguridad; 0 = ilimitado. Por defecto: loops.max_ticks"},
            },
            "required": ["message"],
        },
    },
    {
        "name": "list_loops",
        "description": "Lista los loops activos, o el de una sesión concreta. Alias: list_alarms.",
        "inputSchema": {
            "type": "object",
            "properties": {"session_id": {"type": "string", "description": "Filtrar por sesión (opcional)"}},
        },
    },
    {
        "name": "delete_loop",
        "description": "Elimina el loop de una sesión. Alias: delete_alarm, delete_session_alarms.",
        "inputSchema": {
            "type": "object",
            "properties": {"session_id": {"type": "string"}},
            "required": ["session_id"],
        },
    },
    {
        "name": "delete_all_loops",
        "description": "Elimina TODOS los loops activos. Alias: delete_all_alarms.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "pause_loop",
        "description": "Pausa el loop de una sesión (se puede reanudar).",
        "inputSchema": {
            "type": "object",
            "properties": {"session_id": {"type": "string"}, "reason": {"type": "string"}},
            "required": ["session_id"],
        },
    },
    {
        "name": "resume_loop",
        "description": "Reanuda el loop pausado de una sesión.",
        "inputSchema": {
            "type": "object",
            "properties": {"session_id": {"type": "string"}},
            "required": ["session_id"],
        },
    },
    {
        "name": "get_status",
        "description": "Estado completo: salud del motor de loop, loops activos y sesiones recientes.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "get_recent_sessions",
        "description": "Sesiones más recientes de Hermes.",
        "inputSchema": {
            "type": "object",
            "properties": {"limit": {"type": "integer", "default": 10}},
        },
    },
    {
        "name": "auto_detect_session",
        "description": "Detecta la sesión activa más reciente.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def handle_request(req):
    method = req.get("method", "")
    msg_id = req.get("id")
    params = req.get("params", {})

    if method == "initialize":
        send_response(
            msg_id,
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": VERSION},
            },
        )
        return

    if method == "tools/list":
        send_response(msg_id, {"tools": TOOLS})
        return

    if method == "tools/call":
        name = params.get("name", "")
        a = params.get("arguments", {}) or {}
        try:
            if name in ("create_loop", "create_alarm", "create_session_alarm"):
                result = create_loop(
                    session_id=a.get("session_id"),
                    message=a.get("message"),
                    interval_minutes=a.get("interval_minutes", 10),
                    times=a.get("times", 0),
                    until=a.get("until", ""),
                    max_ticks=a.get("max_ticks"),
                )
            elif name in ("list_loops", "list_alarms", "get_alarms"):
                result = list_loops(a.get("session_id"))
            elif name in ("delete_loop", "delete_alarm", "delete_session_alarms", "delete_session_loops"):
                result = delete_loop(a.get("session_id") or a.get("alarm_id"))
            elif name in ("delete_all_loops", "delete_all_alarms"):
                result = delete_all_loops()
            elif name in ("pause_loop", "pause_alarm"):
                result = pause_loop(a.get("session_id"), a.get("reason", "user-paused"))
            elif name in ("resume_loop", "resume_alarm"):
                result = resume_loop(a.get("session_id"))
            elif name == "get_status":
                result = get_status()
            elif name == "get_recent_sessions":
                result = get_recent_sessions(a.get("limit", 10))
            elif name == "auto_detect_session":
                result = auto_detect_session() or {"error": "no active session found"}
            else:
                send_error(msg_id, -32601, f"Unknown tool: {name}")
                return
            send_response(msg_id, {"content": [{"type": "text", "text": json.dumps(result, indent=2, ensure_ascii=False, default=str)}]})
        except Exception as e:
            send_error(msg_id, -32603, f"{type(e).__name__}: {e}")
        return

    if method == "notifications/initialized":
        return

    send_error(msg_id, -32601, f"Unknown method: {method}")


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        try:
            handle_request(req)
        except Exception as e:  # never die on one bad request
            try:
                send_error(req.get("id"), -32603, f"{type(e).__name__}: {e}")
            except Exception:
                pass


if __name__ == "__main__":
    main()
