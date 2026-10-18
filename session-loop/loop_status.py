#!/usr/bin/env python3
"""loop_status.py — Estado y control de los /loop de Hermes (motor nativo).

Muestra los wakeups in-sesión activos (y pausados) y permite pausar /
reanudar / detener. Pensado para lanzarse desde un atajo de escritorio.
"""
import os
import sqlite3
import sys
import time

HERMES_HOME = os.environ.get("HERMES_HOME", os.path.expanduser("~/AppData/Local/hermes"))
STATEDB = os.path.join(HERMES_HOME, "state.db")
sys.path.insert(0, os.path.join(HERMES_HOME, "hermes-agent"))

from hermes_cli.loops import LoopState, LoopManager, format_interval  # noqa: E402

META = "loop:"
_DBURI = "file:" + STATEDB.replace("\\", "/") + "?mode=ro"


def _titles():
    try:
        con = sqlite3.connect(_DBURI, uri=True)
        return {r[0]: (r[1] or "(sin título)") for r in con.execute("SELECT id, title FROM sessions")}
    except Exception:
        return {}


def all_loops():
    """Todos los loops NO borrados: [(session_id, LoopState), ...]."""
    out = []
    try:
        con = sqlite3.connect(_DBURI, uri=True)
        rows = list(con.execute("SELECT key, value FROM state_meta WHERE key LIKE 'loop:%'"))
        con.close()
    except Exception:
        return out
    for key, val in rows:
        sid = key[len(META):]
        try:
            st = LoopState.from_json(val)
        except Exception:
            continue
        if st.status != "cleared":
            out.append((sid, st))
    return out


def _next_label(st):
    if st.status != "active":
        return "-"
    rem = st.next_due_at - time.time()
    return "ahora" if rem <= 0 else format_interval(rem)


def render():
    os.system("")  # habilita ANSI en consolas Windows
    titles = _titles()
    loops = all_loops()
    print("=" * 78)
    print("  HERMES  ·  /loop   (wakeups recurrentes en-sesión)")
    print("  " + time.strftime("%Y-%m-%d %H:%M:%S"))
    print("=" * 78)
    if not loops:
        print("\n  No hay ningún loop configurado.")
        print("  Crea uno en el chat con:   /loop 10m <prompt>\n")
        return []
    loops.sort(key=lambda x: (0 if x[1].status == "active" else 1, -x[1].created_at))
    for i, (sid, st) in enumerate(loops, 1):
        mark = {"active": "[ACTIVO]", "paused": "[PAUSADO]", "done": "[TERMINADO]"}.get(st.status, f"[{st.status.upper()}]")
        print(f"\n  [{i}] {mark}  {titles.get(sid, sid)}")
        print(f"       sesión  : {sid}")
        cad = format_interval(st.interval_seconds) if st.interval_seconds else "auto"
        cap = f"{st.ticks_fired}/{st.times}" if st.times else (f"{st.ticks_fired}/{st.max_ticks}" if st.max_ticks else f"{st.ticks_fired}/inf")
        print(f"       cadencia: cada {cad}   ·   ticks: {cap}   ·   próximo: {_next_label(st)}")
        if st.awaiting_response:
            print("       (hay un turno del loop ejecutándose ahora mismo)")
        if st.paused_reason:
            print(f"       pausa   : {st.paused_reason}")
        if st.last_stop_reason:
            print(f"       fin     : {st.last_stop_reason}")
        head = " ".join((st.prompt or "").split())
        print(f"       prompt  : {head[:110]}{'…' if len(head) > 110 else ''}")
    print("\n" + "-" * 78)
    print("  Acciones:   p=pausar   r=reanudar   d=detener   Enter=actualizar   q=salir")
    print("-" * 78)
    return loops


def act(loops, op, idx):
    if idx < 1 or idx > len(loops):
        print("  Número inválido.")
        return
    sid, _ = loops[idx - 1]
    mgr = LoopManager(session_id=sid)
    if op == "p":
        print("  " + (f"Pausado: {sid}" if mgr.pause(reason="pausado desde Loop Status") else "No se pudo pausar (¿no está activo?)."))
    elif op == "r":
        print("  " + (f"Reanudado: {sid}" if mgr.resume() else "No se pudo reanudar (¿no existe?)."))
    elif op == "d":
        print("  " + (f"Detenido: {sid}" if mgr.clear() else "No se pudo detener."))


def main():
    loops = render()
    if not sys.stdin.isatty():
        return
    while True:
        try:
            cmd = input("\n  > ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if cmd in ("q", "quit", "exit", "salir"):
            return
        if cmd == "":
            loops = render()
            continue
        op = cmd[0]
        if op in ("p", "r", "d"):
            rest = cmd[1:].strip()
            if rest.isdigit():
                idx = int(rest)
            elif len(loops) == 1:
                idx = 1
            else:
                sel = input("  ¿Cuál número? ").strip()
                if not sel.isdigit():
                    print("  Cancelado.")
                    continue
                idx = int(sel)
            act(loops, op, idx)
            loops = render()
        else:
            print("  Opción no reconocida (p / r / d / Enter / q).")


if __name__ == "__main__":
    main()
