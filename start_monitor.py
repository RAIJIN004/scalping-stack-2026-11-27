#!/usr/bin/env python3
"""
Start Alarm Monitor — Lanza el monitor con regla de unicidad.
Si ya hay una instancia abierta, esta se cierra.
"""
import os
import sys
import subprocess
import time

LOCK_FILE = os.path.join(os.path.expanduser("~"), "AppData", "Local", "hermes", "state", "alarm_monitor.lock")
MONITOR_SCRIPT = os.path.join(os.path.expanduser("~"), "AppData", "Local", "hermes", "scripts", "alarm_monitor.py")

def is_running():
    """Verifica si el monitor ya está corriendo."""
    if os.path.exists(LOCK_FILE):
        try:
            with open(LOCK_FILE, "r") as f:
                pid = int(f.read().strip())
            # Verificar si el proceso existe
            os.kill(pid, 0)
            return True
        except (ValueError, OSError, ProcessLookupError):
            # Proceso no existe, eliminar lock
            os.remove(LOCK_FILE)
    return False

def start():
    if is_running():
        print("El monitor ya está corriendo.")
        sys.exit(0)
    
    # Escribir lock
    with open(LOCK_FILE, "w") as f:
        f.write(str(os.getpid()))
    
    try:
        # Lanzar monitor
        subprocess.run([sys.executable, MONITOR_SCRIPT])
    finally:
        # Limpiar lock al salir
        if os.path.exists(LOCK_FILE):
            os.remove(LOCK_FILE)

if __name__ == "__main__":
    start()
