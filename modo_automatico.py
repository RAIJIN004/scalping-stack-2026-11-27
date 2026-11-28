"""REGLA DE MODO (19/11): ganadora -> REAL, perdedora -> TESTNET.

El usuario la definio el 19/11 y quedo escrita en loop_scalping_prompt.md pero
NUNCA se programo: el cazador se quedo 6 horas en REAL (arrancado a mano) sin
que ningun codigo decidiera el salto. Por eso no se veian operaciones: REAL
perdia y nadie lo devolvia a TESTNET.

Este modulo es el ejecutor de esa regla. Se llama DESDE el cazador, en el mismo
punto donde ya detecta cierres, para no duplicar la deteccion:

    aplicar_regla_modo()   # con el PnL neto del cierre recien detectado

Comportamiento:
  - cierre GANADOR  -> asegura REAL
  - cierre PERDEDOR -> asegura TESTNET
  - expirar sin ejecutar NO cambia el modo (no entra a este modulo)
  - si el modo activo ya es el correcto, no hace nada (no molesta)

"asegurar" = matar el cazador de la otra cuenta, cancelar las ordenes
condicionales colgadas de esa cuenta, y arrancar el cazador de la cuenta debida.

El estado vive en modo_cuenta.json para que el loop lo pueda leer y reportar.
"""

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MODO_PATH = os.path.join(HERE, "modo_cuenta.json")

# Candados separados por cuenta (igual que cazador_entradas._candado_path).
LOCK_REAL = os.path.join(HERE, "cazador_real.lock")
LOCK_TEST = os.path.join(HERE, "cazador.lock")

PYTHON = os.path.join(
    os.environ.get("LOCALAPPDATA", r"C:\Users\jhonv\AppData\Local"),
    "hermes", "hermes-agent", "venv", "Scripts", "python.exe")
if not os.path.exists(PYTHON):
    PYTHON = sys.executable

# Para matar al cazador de la otra cuenta: el lock guarda su PID.
# Tambien se intenta por linea de comandos (taskkill) como respaldo.


def _leer_modo():
    try:
        d = json.load(open(MODO_PATH, encoding="utf-8"))
        return d.get("modo") or "testnet"
    except Exception:
        return "testnet"


def _guardar_modo(modo, por=""):
    json.dump({"modo": modo, "fecha": time.strftime("%Y-%m-%d %H:%M:%S"),
               "por": por}, open(MODO_PATH, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)


def modo_actual():
    return _leer_modo()


def _pid_del_lock(ruta):
    try:
        return int(open(ruta, encoding="utf-8").read().strip() or 0)
    except Exception:
        return 0


def _matar_cazador(ruta_lock, nombre):
    """Mata el cazador que corresponda a ese candado. Devuelve True si mato algo.

    BUG 26 (19/11): ademas de cazador_entradas.py existe cazador_real.py, un
    cazador PARALELO (heredado) que usa EL MISMO candado cazador_real.lock.
    modo_automatico no lo conocia: al saltar a TESTNET mato el lock, pero
    cazador_real.py siguo vivo y armo SKHYNIXUSDT en REAL a las 12:10, con el
    cazador oficial ya detenido. Aqui se mata por PID del lock Y por linea de
    comandos, para no depender de que el otro cazador respete el candado.
    """
    pid = _pid_del_lock(ruta_lock)
    if pid <= 0:
        return False
    ok = False
    try:
        os.kill(pid, 9)          # POSIX (funciona en MSYS/git-bash)
        ok = True
    except Exception:
        pass
    if not ok:
        # respaldo nativo de Windows
        os.system('taskkill /F /PID %d >NUL 2>&1' % pid)
        ok = True
    # BUG 26: barrido por linea de comandos de cualquier cazador que quede.
    _matar_por_comando(nombre)
    try:
        if os.path.exists(ruta_lock):
            os.remove(ruta_lock)
    except Exception:
        pass
    print("  (modo) detenido cazador %s (pid %s)" % (nombre, pid))
    return ok


def _matar_por_comando(nombre):
    """Mata por command line todo proceso python que corra un cazador.

    Cubre a cazador_real.py (el paralelo), que comparte candado pero no
    necesariamente el mismo proceso que el PID del lock.
    """
    # FIX 27/11: el cazador REAL tambien es cazador_entradas.py (con --real),
    # asi que matar por nombre simple mataba al recien arrancado y al proceso
    # que llamaba a la regla. Filtrar por la presencia del flag --real.
    es_real = nombre.upper() == "REAL"
    if es_real:
        cond = ('(($_.CommandLine -like \'*cazador_entradas.py*\') -and '
                '($_.CommandLine -like \'*--real*\')) -or '
                '($_.CommandLine -like \'*cazador_real.py*\')')
    else:
        cond = ('(($_.CommandLine -like \'*cazador_entradas.py*\') -and '
                '($_.CommandLine -notlike \'*--real*\'))')
    guia = " (%s)" % cond
    try:
        import subprocess
        ps = ("Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | "
              "Where-Object { %s } | "
              "ForEach-Object { $_.ProcessId }" % cond)
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                           capture_output=True, text=True, timeout=30)
        for linea in (r.stdout or "").split():
            try:
                pid = int(linea.strip())
            except ValueError:
                continue
            if pid <= 0:
                continue
            os.system("taskkill /F /PID %d >NUL 2>&1" % pid)
            print("  (modo) tambien detenido pid %d (%s)" % (pid, guia))
    except Exception:
        pass


def _cancelar_colgadas(real):
    """Cancela las ordenes condicionales vivas de ESA cuenta.

    Importa cazador_entradas con el flag de cuenta correcto para que
    _llamar apunte a la cuenta que se esta deteniendo.
    """
    args = [a for a in sys.argv[1:] if a != "--real"]
    sys.argv = ["cazador_entradas.py"] + (["--real"] if real else []) + args
    try:
        import importlib
        import cazador_entradas as ce
        importlib.reload(ce)
        vivas = ce.algo_vivas()
        n = 0
        for a in vivas:
            aid = a.get("algoId")
            if not aid:
                continue
            st, _ = ce._llamar("/fapi/v1/algoOrder", {"algoId": aid}, "DELETE")
            if st in (200, 201, 202):
                n += 1
        # tambien las ordenes abiertas comunes (por si hay una condicional vieja)
        try:
            st, abiertas = ce._llamar("/fapi/v1/openOrders")
            for o in (abiertas or []):
                if not isinstance(o, dict):
                    continue
                if o.get("type") in ("STOP_MARKET", "TAKE_PROFIT_MARKET",
                                     "TRAILING_STOP_MARKET", "STOP",
                                     "TAKE_PROFIT"):
                    ce._llamar("/fapi/v1/order",
                               {"symbol": o.get("symbol"),
                                "orderId": o.get("orderId")}, "DELETE")
        except Exception:
            pass
        if n:
            print("  (modo) canceladas %d orden(es) colgadas" % n)
        return n
    except Exception as e:
        print("  (modo) no pude cancelar colgadas: %s" % str(e)[:80])
        return 0


def _arrancar(real, qty=2000, max_seg=86400):
    """Arranca el cazador de la cuenta pedida en background (detached)."""
    import subprocess
    cmd = [PYTHON, "-u", os.path.join(HERE, "cazador_entradas.py"),
           "--qty", str(qty), "--max-seg", str(max_seg), "--limit", "0"]
    if real:
        cmd.append("--real")
    # SIN_VETO: el veto por simbolo lo decide el usuario, no el modo.
    env = dict(os.environ)
    env["SIN_VETO"] = "1"
    try:
        subprocess.Popen(cmd, cwd=HERE, env=env,
                         creationflags=getattr(subprocess, "DETACHED_PROCESS", 0),
                         stdout=open(os.path.join(HERE, "cazador_%s.log"
                                                  % ("real" if real else "testnet")),
                                     "a", encoding="utf-8"),
                         stderr=subprocess.STDOUT, close_fds=True)
        print("  (modo) arrancado cazador %s" % ("REAL" if real else "TESTNET"))
        return True
    except Exception as e:
        print("  (modo) no pude arrancar: %s" % str(e)[:80])
        return False


def asegurar_modo(real, qty=2000, max_seg=86400):
    """Garantiza que la cuenta pedida sea la unica operando.

    Devuelve (cambio, modo) donde cambio es True si se hizo un salto.
    """
    actual = _leer_modo()
    if (actual == "real") == real:
        return False, actual
    print("\n" + "=" * 68)
    print("REGLA DE MODO: %s -> %s" % (actual.upper(),
                                       "REAL" if real else "TESTNET"))
    print("=" * 68)
    # 1) detener el cazador de la cuenta que se abandona
    _matar_cazador(LOCK_REAL if actual == "real" else LOCK_TEST,
                   actual.upper())
    # 2) cancelar las ordenes colgadas de esa cuenta
    _cancelar_colgadas(actual == "real")
    # FIX 27/11: guardar el modo ANTES de arrancar. Si el arranque falla o
    # el proceso se corta, el estado en disco ya refleja el cambio.
    _guardar_modo("real" if real else "testnet", por="cierre")
    # 3) arrancar el cazador de la cuenta debida
    _arrancar(real, qty=qty, max_seg=max_seg)
    return True, ("real" if real else "testnet")


def aplicar_regla_modo(rpnl, qty=2000):
    """Punto de entrada desde el cazador: rpnl neto del cierre recien detectado.

    Ganador -> REAL. Perdedor -> TESTNET. Expirar no llama a esto.
    """
    if not rpnl:
        return False, _leer_modo()
    real = rpnl > 0
    try:
        return asegurar_modo(real, qty=qty)
    except Exception as e:
        print("  (modo) fallo la regla: %s" % str(e)[:80])
        return False, _leer_modo()


if __name__ == "__main__":
    # Uso manual: python modo_automatico.py [real|testnet]
    if len(sys.argv) > 1 and sys.argv[1] in ("real", "testnet"):
        cambio, modo = asegurar_modo(sys.argv[1] == "real")
        print("modo ahora: %s (cambio=%s)" % (modo, cambio))
    else:
        print("modo actual: %s" % _leer_modo())
