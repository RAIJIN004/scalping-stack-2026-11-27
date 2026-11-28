#!/usr/bin/env python3
"""
Start Alarm System — Inicia watchdog + monitor terminal.
Se ejecuta al inicio del sistema via Windows Task.
"""
import os, sys, subprocess, time

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
STATE_DIR = os.path.join(SCRIPTS_DIR, "..", "state")
WATCHDOG = os.path.join(SCRIPTS_DIR, "alarm_watchdog.py")
MONITOR = os.path.join(SCRIPTS_DIR, "alarm_monitor_terminal.py")

os.makedirs(STATE_DIR, exist_ok=True)

def main():
    # Start watchdog in background
    watchdog_proc = subprocess.Popen(
        [sys.executable, WATCHDOG],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == "win32" else 0
    )
    print(f"Watchdog iniciado (PID: {watchdog_proc.pid})")
    
    # Wait a moment for watchdog to initialize
    time.sleep(2)
    
    # Check if there are active alarms
    import json
    ALARM_STATE_FILE = os.path.join(STATE_DIR, "alarm_state.json")
    if os.path.exists(ALARM_STATE_FILE):
        with open(ALARM_STATE_FILE) as f:
            state = json.load(f)
        active = [a for a in state.get("alarms", []) if a.get("status") == "active"]
        if active:
            # Start monitor terminal
            monitor_proc = subprocess.Popen(
                [sys.executable, MONITOR],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == "win32" else 0
            )
            print(f"Monitor iniciado (PID: {monitor_proc.pid})")
        else:
            print("No hay alarmas activas. Monitor no iniciado.")
    else:
        print("No hay estado de alarmas. Monitor no iniciado.")

if __name__ == "__main__":
    main()
