#!/usr/bin/env python3
"""
Session Alarm V2 MCP Server — Auto-detect session, manage multiple alarms.
Features:
- Auto-detect current session from state.db
- Multiple alarms per session
- Periodic infinite alarms via Hermes cron
- List/delete alarms from any session
"""
import json
import os
import sys
import time
import sqlite3
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

# ─── Paths ───
HERMES_HOME = os.environ.get("HERMES_HOME", os.path.expanduser("~/AppData/Local/hermes"))
STATE_DB = os.path.join(HERMES_HOME, "state.db")
STATE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "state")
ALARM_STATE_FILE = os.path.join(STATE_DIR, "alarms.json")

os.makedirs(STATE_DIR, exist_ok=True)

# ─── Database Helpers ───
def get_recent_sessions(limit=10):
    """Get recent sessions from state.db"""
    try:
        conn = sqlite3.connect(STATE_DB)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, title, started_at, last_activity_at, message_count, source
            FROM sessions 
            WHERE ended_at IS NULL OR ended_at > strftime('%s', 'now') - 86400
            ORDER BY last_activity_at DESC
            LIMIT ?
        """, (limit,))
        sessions = []
        for row in cursor.fetchall():
            sessions.append({
                "id": row[0],
                "title": row[1] or "Sin título",
                "started_at": row[2],
                "last_activity_at": row[3],
                "message_count": row[4],
                "source": row[5]
            })
        conn.close()
        return sessions
    except Exception as e:
        return [{"error": str(e)}]

def get_session_by_id(session_id):
    """Get a specific session by ID"""
    try:
        conn = sqlite3.connect(STATE_DB)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, title, started_at, last_activity_at, message_count, source
            FROM sessions WHERE id = ?
        """, (session_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return {
                "id": row[0],
                "title": row[1] or "Sin título",
                "started_at": row[2],
                "last_activity_at": row[3],
                "message_count": row[4],
                "source": row[5]
            }
        return None
    except Exception as e:
        return {"error": str(e)}

# ─── Alarm State ───
def load_alarms():
    if os.path.exists(ALARM_STATE_FILE):
        with open(ALARM_STATE_FILE, "r") as f:
            return json.load(f)
    return {"alarms": [], "next_id": 1}

def save_alarms(state):
    with open(ALARM_STATE_FILE, "w") as f:
        json.dump(state, f, indent=2, default=str)

def gen_id(state):
    aid = f"alarm_{state['next_id']:04d}"
    state["next_id"] += 1
    return aid

# ─── Alarm Operations ───
def create_alarm(session_id, interval_minutes, message="Sesión reactivada.", periodic=False):
    """Create a new alarm"""
    state = load_alarms()
    alarm_id = gen_id(state)
    
    now = datetime.now()
    alarm = {
        "id": alarm_id,
        "session_id": session_id,
        "message": message,
        "interval_minutes": interval_minutes,
        "periodic": periodic,
        "created_at": now.isoformat(),
        "fire_at": (now + timedelta(minutes=interval_minutes)).isoformat(),
        "status": "active",
        "fired_count": 0,
        "last_fired": None
    }
    
    state["alarms"].append(alarm)
    save_alarms(state)
    
    # If periodic, create Hermes cron job
    if periodic:
        cron_result = create_cron_job(alarm)
        alarm["cron_job_id"] = cron_result.get("job_id")
        save_alarms(state)
    
    return {"ok": True, "alarm": alarm}

def create_cron_job(alarm):
    """Create a Hermes cron job for periodic alarm using --script + --no-agent"""
    try:
        script_name = "alarm_fire.py"
        script_path = os.path.join(HERMES_HOME, "scripts", script_name)
        if not os.path.exists(script_path):
            return {"ok": False, "error": f"Script not found: {script_path}"}

        # Write config for alarm_fire
        config_path = os.path.join(HERMES_HOME, "scripts", "alarm_config.json")
        config = {"session_id": alarm["session_id"], "message": alarm.get("message", "Sesion reactivada.")}
        with open(config_path, "w") as f:
            json.dump(config, f, indent=2)

        schedule = f"{alarm['interval_minutes']}m"
        cmd = [
            "hermes", "cron", "create",
            schedule,
            "--name", f"alarm-{alarm['id']}",
            "--script", script_name,
            "--no-agent"
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode == 0:
            for line in result.stdout.split('\n'):
                if 'created job:' in line.lower():
                    job_id = line.split(':')[-1].strip()
                    return {"ok": True, "job_id": job_id}
            return {"ok": True, "output": result.stdout}
        return {"ok": False, "error": result.stderr}
    except Exception as e:
        return {"ok": False, "error": str(e)}

def list_alarms(session_id=None):
    """List alarms, optionally filtered by session"""
    state = load_alarms()
    alarms = state["alarms"]
    
    if session_id:
        alarms = [a for a in alarms if a["session_id"] == session_id]
    
    return {
        "alarms": alarms,
        "total": len(alarms),
        "active": len([a for a in alarms if a["status"] == "active"])
    }

def delete_alarm(alarm_id):
    """Delete a specific alarm"""
    state = load_alarms()
    for i, alarm in enumerate(state["alarms"]):
        if alarm["id"] == alarm_id:
            # Delete cron job if exists
            if alarm.get("cron_job_id"):
                try:
                    subprocess.run(["hermes", "cron", "delete", alarm["cron_job_id"]], 
                                 capture_output=True, timeout=10)
                except:
                    pass
            deleted = state["alarms"].pop(i)
            save_alarms(state)
            return {"ok": True, "deleted": deleted}
    return {"ok": False, "error": "Alarm not found"}

def delete_session_alarms(session_id):
    """Delete all alarms for a session"""
    state = load_alarms()
    deleted = []
    remaining = []
    
    for alarm in state["alarms"]:
        if alarm["session_id"] == session_id:
            # Delete cron job if exists
            if alarm.get("cron_job_id"):
                try:
                    subprocess.run(["hermes", "cron", "delete", alarm["cron_job_id"]], 
                                 capture_output=True, timeout=10)
                except:
                    pass
            deleted.append(alarm)
        else:
            remaining.append(alarm)
    
    state["alarms"] = remaining
    save_alarms(state)
    return {"ok": True, "deleted_count": len(deleted), "deleted": deleted}

def delete_all_alarms():
    """Delete all alarms"""
    state = load_alarms()
    deleted = state["alarms"]
    
    # Delete all cron jobs
    for alarm in deleted:
        if alarm.get("cron_job_id"):
            try:
                subprocess.run(["hermes", "cron", "delete", alarm["cron_job_id"]], 
                             capture_output=True, timeout=10)
            except:
                pass
    
    state["alarms"] = []
    save_alarms(state)
    return {"ok": True, "deleted_count": len(deleted)}

def get_status():
    """Get alarm system status"""
    state = load_alarms()
    sessions = get_recent_sessions(5)
    
    return {
        "total_alarms": len(state["alarms"]),
        "active_alarms": len([a for a in state["alarms"] if a["status"] == "active"]),
        "periodic_alarms": len([a for a in state["alarms"] if a.get("periodic")]),
        "recent_sessions": sessions,
        "alarms": state["alarms"]
    }

def auto_detect_session():
    """Auto-detect the most recent active session"""
    sessions = get_recent_sessions(1)
    if sessions and not "error" in sessions[0]:
        return sessions[0]
    return None

# ─── MCP Server ───
def send_response(id, result):
    resp = {"jsonrpc": "2.0", "id": id, "result": result}
    print(json.dumps(resp), flush=True)

def send_error(id, code, message):
    resp = {"jsonrpc": "2.0", "id": id, "error": {"code": code, "message": message}}
    print(json.dumps(resp), flush=True)

def handle_request(req):
    method = req.get("method", "")
    id = req.get("id")
    params = req.get("params", {})
    
    if method == "initialize":
        send_response(id, {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "session-alarm-v2", "version": "2.0.0"}
        })
    
    elif method == "tools/list":
        send_response(id, {
            "tools": [
                {
                    "name": "create_alarm",
                    "description": "Crea una alarma para una sesión. Si no se especifica session_id, detecta automáticamente la más reciente.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "session_id": {
                                "type": "string", 
                                "description": "ID de sesión (opcional: auto-detecta la más reciente)"
                            },
                            "interval_minutes": {
                                "type": "number",
                                "description": "Minutos para la alarma (default 8 si se omite)",
                                "minimum": 0.5,
                                "maximum": 1440,
                                "default": 8
                            },
                            "message": {
                                "type": "string", 
                                "description": "Mensaje a entregar",
                                "default": "Sesión reactivada."
                            },
                            "periodic": {
                                "type": "boolean", 
                                "description": "Si es True, crea alarma periódica infinita",
                                "default": False
                            }
                        }
                    }
                },
                {
                    "name": "list_alarms",
                    "description": "Lista todas las alarmas. Opcionalmente filtra por session_id.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "session_id": {
                                "type": "string",
                                "description": "Filtrar por ID de sesión (opcional)"
                            }
                        }
                    }
                },
                {
                    "name": "delete_alarm",
                    "description": "Elimina una alarma por ID.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "alarm_id": {
                                "type": "string",
                                "description": "ID de la alarma a eliminar"
                            }
                        },
                        "required": ["alarm_id"]
                    }
                },
                {
                    "name": "delete_session_alarms",
                    "description": "Elimina TODAS las alarmas de una sesión específica.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "session_id": {
                                "type": "string",
                                "description": "ID de sesión cuyas alarmas se eliminarán"
                            }
                        },
                        "required": ["session_id"]
                    }
                },
                {
                    "name": "delete_all_alarms",
                    "description": "Elimina TODAS las alarmas de todas las sesiones.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {}
                    }
                },
                {
                    "name": "get_status",
                    "description": "Obtiene el estado completo del sistema de alarmas.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {}
                    }
                },
                {
                    "name": "get_recent_sessions",
                    "description": "Obtiene las sesiones más recientes de Hermes.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "limit": {
                                "type": "integer",
                                "description": "Número de sesiones a obtener",
                                "default": 10
                            }
                        }
                    }
                },
                {
                    "name": "auto_detect_session",
                    "description": "Detecta automáticamente la sesión más reciente activa.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {}
                    }
                }
            ]
        })
    
    elif method == "tools/call":
        name = params.get("name", "")
        args = params.get("arguments", {})
        
        try:
            if name == "create_alarm":
                session_id = args.get("session_id")
                if not session_id:
                    detected = auto_detect_session()
                    if detected:
                        session_id = detected["id"]
                    else:
                        send_error(id, -32602, "No session found to auto-detect")
                        return
                
                result = create_alarm(
                    session_id=session_id,
                    interval_minutes=args.get("interval_minutes", 8),
                    message=args.get("message", "Sesión reactivada."),
                    periodic=args.get("periodic", False)
                )
            
            elif name == "list_alarms":
                result = list_alarms(args.get("session_id"))
            
            elif name == "delete_alarm":
                result = delete_alarm(args.get("alarm_id", ""))
            
            elif name == "delete_session_alarms":
                result = delete_session_alarms(args.get("session_id", ""))
            
            elif name == "delete_all_alarms":
                result = delete_all_alarms()
            
            elif name == "get_status":
                result = get_status()
            
            elif name == "get_recent_sessions":
                result = get_recent_sessions(args.get("limit", 10))
            
            elif name == "auto_detect_session":
                result = auto_detect_session() or {"error": "No active session found"}
            
            else:
                send_error(id, -32601, f"Unknown tool: {name}")
                return
            
            send_response(id, {"content": [{"type": "text", "text": json.dumps(result, indent=2)}]})
        
        except Exception as e:
            send_error(id, -32603, str(e))
    
    elif method == "notifications/initialized":
        pass
    
    else:
        send_error(id, -32601, f"Unknown method: {method}")

def main():
    # Ensure state directory exists
    os.makedirs(STATE_DIR, exist_ok=True)
    
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            handle_request(req)
        except json.JSONDecodeError:
            continue

if __name__ == "__main__":
    main()
