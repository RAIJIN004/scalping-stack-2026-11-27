#!/usr/bin/env python3
"""Persistent session cron — resumes same Hermes session each tick."""
import os, subprocess, sys, tempfile

STATE_DIR = r"C:\Users\jhonv\AppData\Local\hermes\scripts\session-alarm-mcp\state"
SID_FILE = os.path.join(STATE_DIR, "persistent_session.sid")
HERMES_CLI = r"C:\Users\jhonv\AppData\Local\hermes\hermes-agent\venv\Scripts\hermes.exe"

PROMPT = """REACTIVAR TRADING.
[1] get_account_info + get_positions (auditoria).
[2] get_open_orders(algo=true) — auditar SL/TP existentes.
[3] square_hashtag(SOL,90min,4,LATEST) + square_hashtag(ETH,90min,4,LATEST) — descarta>90min.
[4] Si hay posiciones abiertas: auditar y recrear SOLO faltante via multi_set_protection(reduceOnly); NUNCA duplicar.
[5] CDP 9222 + publish-post.cjs (binance-square-cli): draft=$SOL+$ETH+setup; hashtags #SOL #ETH #Futures #BinanceSquare; verifica POSTED_OK.
[6] Reporta PnL/proteccion/insight. MCPs directamente. Provider nous meituan/longcat-2.0:free."""

def run(cmd, timeout=580):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    return r.returncode, r.stdout, r.stderr

def get_sid():
    if os.path.exists(SID_FILE):
        with open(SID_FILE) as f:
            return f.read().strip()
    return None

def save_sid(sid):
    os.makedirs(STATE_DIR, exist_ok=True)
    with open(SID_FILE, "w") as f:
        f.write(sid)

def find_session():
    rc, out, _ = run(f'"{HERMES_CLI}" sessions list')
    if rc != 0:
        return None
    for line in out.split('\n'):
        if 'Trading Persistent' in line or 'cron-persistent' in line:
            cols = line.split()
            if cols:
                sid = cols[-1]
                if sid.startswith('2026') and '_' in sid:
                    return sid
    return None

def write_query_file():
    fd, path = tempfile.mkstemp(suffix=".txt", prefix="hermes_query_")
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        f.write(PROMPT)
    return path

def main():
    query_file = write_query_file()
    try:
        sid = get_sid()
        if sid:
            cmd = f'"{HERMES_CLI}" chat --query-file "{query_file}" --resume "{sid}" -Q --max-turns 200'
            rc, out, err = run(cmd)
            if rc == 0:
                print(f"RESUMED: {sid}")
            else:
                new_sid = find_session()
                if new_sid and new_sid != sid:
                    save_sid(new_sid)
                    print(f"SESSION_CHANGED: {new_sid}")
                else:
                    print(f"RESUME_ERROR: {err[:200]}")
        else:
            cmd = f'"{HERMES_CLI}" chat --query-file "{query_file}" --source cron-persistent -Q --max-turns 200'
            rc, out, err = run(cmd)
            if rc == 0:
                new_sid = find_session()
                if new_sid:
                    save_sid(new_sid)
                    print(f"CREATED: {new_sid}")
                else:
                    print("CREATED_BUT_NOT_FOUND")
            else:
                print(f"CREATE_ERROR: {err[:200]}")
    finally:
        try: os.unlink(query_file)
        except: pass

if __name__ == "__main__":
    main()
