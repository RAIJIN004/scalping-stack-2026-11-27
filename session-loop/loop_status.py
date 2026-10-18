#!/usr/bin/env python3
"""loop_status.py — Panel EN VIVO de los /loop de Hermes (motor nativo).

Auto-refresca cada segundo (cuenta atrás viva) y permite pausar / reanudar /
detener sin dejar de actualizarse. Pensado para un atajo de escritorio.

    teclas:  p = pausar   r = reanudar   d = detener   q = salir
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
_CLEAR = "\x1b[2J\x1b[H"
_REFRESH_S = 1.0

try:
    import msvcrt  # Windows: lectura de teclas sin bloqueo
except ImportError:  # pragma: no cover
    msvcrt = None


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
        return "(no aplica)"
    rem = st.next_due_at - time.time()
    if rem <= 0:
        return "AHORA"
    if rem < 60:
        return f"{rem:4.1f}s"
    return format_interval(rem)


def _body(loops, titles):
    out = ["=" * 78,
           "  HERMES  ·  /loop   (wakeups recurrentes en-sesión)",
           f"  {time.strftime('%Y-%m-%d %H:%M:%S')}    ·    refresco en vivo cada 1s",
           "=" * 78]
    if not loops:
        out += ["", "  No hay ningún loop configurado.",
                "  Crea uno en el chat con:   /loop 10m <prompt>", ""]
        return out
    for i, (sid, st) in enumerate(loops, 1):
        mark = {"active": "[ACTIVO]", "paused": "[PAUSADO]", "done": "[TERMINADO]"}.get(st.status, f"[{st.status.upper()}]")
        out.append(f"\n  [{i}] {mark}  {titles.get(sid, sid)}")
        out.append(f"       sesión  : {sid}")
        cad = format_interval(st.interval_seconds) if st.interval_seconds else "auto"
        cap = f"{st.ticks_fired}/{st.times}" if st.times else (f"{st.ticks_fired}/{st.max_ticks}" if st.max_ticks else f"{st.ticks_fired}/inf")
        out.append(f"       cadencia: cada {cad}   ·   ticks: {cap}   ·   próximo: {_next_label(st)}")
        if getattr(st, "awaiting_response", False):
            out.append("       (turno del loop ejecutándose ahora mismo)")
        if getattr(st, "paused_reason", None):
            out.append(f"       pausa   : {st.paused_reason}")
        if getattr(st, "last_stop_reason", None):
            out.append(f"       fin     : {st.last_stop_reason}")
        head = " ".join((st.prompt or "").split())
        out.append(f"       prompt  : {head[:110]}{'…' if len(head) > 110 else ''}")
    return out


def _footer():
    return ["\n" + "-" * 78,
            "  TECLAS:   p = pausar     r = reanudar     d = detener     q = salir",
            "-" * 78]


def _frame():
    titles = _titles()
    loops = all_loops()
    loops.sort(key=lambda x: (0 if x[1].status == "active" else 1, -x[1].created_at))
    return loops, "\n".join(_body(loops, titles) + _footer())


def _act(loops, op, idx):
    if not loops:
        return
    if idx < 1 or idx > len(loops):
        return
    sid, _ = loops[idx - 1]
    mgr = LoopManager(session_id=sid)
    if op == "p":
        mgr.pause(reason="pausado desde Loop Status")
    elif op == "r":
        mgr.resume()
    elif op == "d":
        mgr.clear()


def _pick_idx(loops, op):
    if len(loops) <= 1:
        _act(loops, op, 1)
        return
    sys.stdout.write(f"\n  ¿Cuál? (1..{len(loops)})  ")
    sys.stdout.flush()
    while True:
        ch = msvcrt.getwch()
        if ch in ("\x1b", "\r", "\x03"):
            return
        if ch.isdigit():
            _act(loops, op, int(ch))
            return


def run_live():
    os.system("")  # habilita ANSI
    loops, frame = _frame()
    last = time.time()
    sys.stdout.write(_CLEAR + frame + "\n")
    sys.stdout.flush()
    while True:
        if msvcrt and msvcrt.kbhit():
            ch = msvcrt.getwch()
            if ch in ("q", "Q", "\x1b", "\x03"):
                sys.stdout.write(_CLEAR + "\n")
                return
            if ch in ("p", "P", "r", "R", "d", "D"):
                _pick_idx(loops, ch.lower())
            loops, frame = _frame()
            last = time.time()
            sys.stdout.write(_CLEAR + frame + "\n")
            sys.stdout.flush()
        elif time.time() - last >= _REFRESH_S:
            loops, frame = _frame()
            last = time.time()
            sys.stdout.write(_CLEAR + frame + "\n")
            sys.stdout.flush()
        time.sleep(0.05)


def main():
    if not sys.stdin.isatty() or msvcrt is None:
        os.system("")
        loops, frame = _frame()
        print(frame)
        return
    try:
        run_live()
    except KeyboardInterrupt:
        sys.stdout.write(_CLEAR + "\n")


if __name__ == "__main__":
    main()
