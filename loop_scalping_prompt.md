CICLO DE SCALPING BINANCE FUTURES + SQUARE - INFINITO.

Scripts base (NO reescribir, solo mantener):
  C:/Users/jhonv/AppData/Local/hermes/scripts/cazador_entradas.py   (flag --real = cuenta real)
  C:/Users/jhonv/AppData/Local/hermes/scripts/scan_paralelo.py
  C:/Users/jhonv/AppData/Local/hermes/scripts/arma_dos_ordenes.py
  C:/Users/jhonv/AppData/Local/hermes/scripts/modo_automatico.py  (REGLA DE MODO, 19/11)

REGLA DE MODO (vigente desde 19/11, AUTOMATIZADA el 19/11):
  - Si una operacion cierra GANANDO  -> el cazador opera en REAL.
  - Si una operacion cierra PERDIENDO -> el cazador vuelve a TESTNET.
  - Expirar sin ejecutar NO cambia el modo.
  - Al cambiar de modo: modo_automatico.py detiene el cazador de la cuenta que
    se abandona, cancela las ordenes condicionales colgadas de ESA cuenta y
    arranca el cazador de la cuenta debida. Todo solo, desde el propio cazador.
  - El estado vive en modo_cuenta.json (modo, fecha, por).
  - Consultar el modo: python modo_automatico.py
  - Forzar modo manual:  python modo_automatico.py real|testnet

ANTES DE OPERAR, re-chequear SIEMPRE en la cuenta real: wallet, posiciones,
ordenes abiertas y algo orders (no asumir del ciclo anterior).

REGLAS ADICIONALES VIGENTES:
- ABANICO AMPLIADO: scan_trend con limit=120 y max_segundos=240.
- FILTRO ATR (18/11): scan_paralelo solo pasa pares con ATR(5m)% entre 0.05% y
  1.00%. Fuera de ese rango no hay operacion. cb = ATR% x 1.5 (min 0.5%, max 3.0%).
  El stop nunca debe quedar por debajo de 1.5x el ATR.
- TRAILING ADAPTATIVO: callbackRate y activatePrice segun el contexto real
  (spike fuerte o |devz20|>=4 -> 1.0-2.0%; micro-tendencia -> 0.5-0.8%).
  El stop nunca debe cerrar a menos de 0.15% de la activacion.
- UNIVERSO (18/11): MIN_VOL = $5M (REAL ~265 pares, testnet ~493).
- 2 perdidas consecutivas -> tamano CERO hasta 2 wins.
- NUNCA menciones testnet ni simulacion en Square.

BUGS CORREGIDOS (no regresar a versiones viejas):
1. _combustible() fuera de medir_par (triplicaba el escaneo).
2. detectar_cierres() usa /fapi/v1/userTrades en AMBAS cuentas (allOrders no trae rpnl).
3. Blindaje isinstance(dict) en algo_vivas, asegurar_desprotegidas y el vigilante.
4. VIDA_ALGO_S = 600s: las algo orders vencidas se cancelan (congelaban el cazador).
5. BINANCE_BASE_URL se fija ANTES de importar scan_paralelo cuando --real.
6. Bug 23 (19/11): el ajuste de nocional int(5/px)+1 dejaba el nocional en 4.995
   y Binance lo rechazaba con -4164. Ahora sube hasta superar 5.05.
7. Bug 24 (19/11): dos cazadores corriendo en paralelo se pisaban el candado y
   armaban dos ordenes a la vez. El candado NO se debe borrar al arrancar.

RESUMEN FINAL DEL CICLO:
posiciones, scalps del ciclo (entrada/cierre/PnL), posts, interacciones, siguiente paso.
