#!/usr/bin/env python3
"""
Reactiva sesion Hermes via cron. Limpia lease y fuerza resume.
"""
import subprocess, sys, json, os, datetime, time

HERMES_HOME = os.environ.get("HERMES_HOME", os.path.expanduser("~/AppData/Local/hermes"))
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(SCRIPT_DIR, "alarm_config.json")
LOG = os.path.join(SCRIPT_DIR, "alarm_fire.log")

def log(msg):
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG, "a") as f:
        f.write(f"[{ts}] {msg}\n")

if os.path.exists(CONFIG):
    cfg = json.load(open(CONFIG))
    SESSION_ID = cfg.get("session_id", "")
    MESSAGE = cfg.get("message", "Reactivar sesion.")
    MODEL = cfg.get("model", "")
    PROVIDER = cfg.get("provider", "")
else:
    log("ERROR: No config")
    exit(1)

HERMES_EXE = os.path.join(HERMES_HOME, "hermes-agent", "venv", "Scripts", "hermes.exe")
if not os.path.exists(HERMES_EXE):
    HERMES_EXE = os.path.join(HERMES_HOME, "bin", "hermes.exe")

# Step 1: Clear lease
active_path = os.path.join(HERMES_HOME, "runtime", "active_sessions.json")
lock_path = os.path.join(HERMES_HOME, "runtime", "active_sessions.lock")

try:
    if os.path.exists(lock_path):
        os.remove(lock_path)
    if os.path.exists(active_path):
        data = json.load(open(active_path))
        before = len(data.get("entries", []))
        data["entries"] = [e for e in data.get("entries", []) if e.get("session_id") != SESSION_ID]
        after = len(data["entries"])
        json.dump(data, open(active_path, "w"))
        log(f"Lease cleared: {before} -> {after}")
except Exception as e:
    log(f"Lease error: {e}")

# Step 2: Kill old hermes chat processes
try:
    subprocess.run(
        ["taskkill", "/F", "/FI", f"WINDOWTITLE eq *{SESSION_ID}*"],
        capture_output=True, timeout=5, creationflags=subprocess.CREATE_NO_WINDOW
    )
except:
    pass

time.sleep(1)

# Step 3: Launch hermes chat with generous timeout
log(f"START session={SESSION_ID}")

si = subprocess.STARTUPINFO()
si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
si.wShowWindow = 0

try:
    cmd = [HERMES_EXE, "chat", "-q", MESSAGE, "--resume", SESSION_ID, "-Q"]
    if MODEL:
        cmd += ["-m", MODEL]
    if PROVIDER:
        cmd += ["--provider", PROVIDER]
    r = subprocess.run(
        cmd,
        capture_output=True, text=True, timeout=600,
        startupinfo=si,
        creationflags=subprocess.CREATE_NO_WINDOW
    )
    output = (r.stdout or "") + (r.stderr or "")

    if "already has a live owner" in output:
        log("BLOCKED: live owner")
        print("BLOCKED")
    elif r.returncode == 0:
        log("OK")
        print("OK")
    else:
        log(f"rc={r.returncode} out={output[:300]}")
        print(f"rc={r.returncode}")

except subprocess.TimeoutExpired:
    log("TIMEOUT 600s")
    print("TIMEOUT")
except Exception as e:
    log(f"ERROR: {e}")
    print(f"ERROR: {e}")
