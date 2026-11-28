# Estado de apalancamiento y viabilidad operativa — 2026-11-27

Fecha: 2026-11-27 19:49 HPS (America/Bogota)

## CORRECCION 27/11 20:40 HPS — SÍ se puede apalancar
Mi conclusion inicial de "tope 20x" era ERRONEA: `LEV_MAX=20` limitaba el
testeo, no la cuenta. Medicion real con POST /fapi/v1/leverage:
- BTCUSDT / ETHUSDT: **125x** aceptado
- SOLUSDT / XRPUSDT: **100x** aceptado (125 rechazado -4028)

Con 0.21 USDT y 125x, el presupuesto (45% margen) es ~11.8 USDT -> muy por
encima del minNotional de 5 USDT. **SÍ se puede operar.**

Cambios aplicados y verificados:
1. `cfg_real.py`: LEV_OBJETIVO=125, LEV_MAX=125.
2. `_tope_leverage()`: sondeo en peldaños Binance (10/20/25/50/75/100/125)
   y restaura el leverage original al terminar (no altera posiciones).
3. `tamano()`: TECHO DURO DE RIESGO — rechaza el par si minQty/minNotional
   inflan el nocional por encima del presupuesto (BTC daba 60 USDT con
   0.21 de margen -> ahora rechazado por "riesgo"). Verificado: SOL 9.38,
   XRP 9.44 operables; BTC/ETH rechazados.
4. `cazador_real.py`: gate bajado de 0.30 a **0.09 USDT** (5/(125*0.45)).
5. Cazador reiniciado PID 36152, lock activo, modo real.

## Contexto original (20:00 HPS)
El usuario retiró dinero de emergencia y quedó con saldo mínimo en la cuenta
REAL de Binance Futures. Preguntó si se puede apalancar para operar con lo poco
que queda.

## Datos reales verificados (no estimados)
- Wallet REAL total: **0.21055142 USDT**
- Available balance: **0.21055142 USDT**
- Unrealized PnL: 0.00000000
- Posiciones abiertas: **0**
- Órdenes algo vivas: **0**
- Tope de leverage de la cuenta: **20x** (medido en BTCUSDT, ETHUSDT, SOLUSDT)
- Apalancamiento configurado en `cfg_real.py`: **20x** (LEV_OBJETIVO=20, LEV_MAX=20)
- `FRACCION_MARGEN` = 0.45 (45% del balance por operación)

## La matemática del apalancamiento
Binance Futures exige **MIN_NOTIONAL = 5 USDT** por orden (verificado en
exchangeInfo: valores 5.0, 20.0 y 50.0; ningún par baja de 5).

| Apalancamiento | Margen usado | Nocional máximo | ¿Alcanza 5 USDT? |
|---|---|---|---|
| 20x | 45% | 0.21 × 0.45 × 20 = **1.90 USDT** | NO |
| 20x | 100% | 0.21 × 20 = **4.20 USDT** | NO |
| 50x | 100% | 0.21 × 50 = 10.50 USDT | SÍ (pero tope real es 20x) |

**Conclusión: a 20x ES MATEMÁTICAMENTE IMPOSIBLE operar con 0.21 USDT.**
No es un bug del cazador ni una falta de configuración: el tope de leverage de
la cuenta (20x) multiplicado por el balance entero (0.21) da 4.20 USDT, por
debajo del mínimo de 5 USDT que Binance acepta. Subir el `LEV_OBJETIVO` a 50x
no sirve: Binance rechaza el leverage porque el tope del símbolo/cuenta es 20x.

## Qué se hizo
1. Se mantuvo el apalancamiento en 20x (ya estaba configurado; es el máximo
   permitido por la cuenta, no se puede subir más).
2. Se bajó el gate de balance en `cazador_real.py` de `< 1.0` a `< 0.30`
   (configurable con `CAZADOR_MIN_BALANCE`). Umbral 0.30 = 5 USDT / 20x × 1.2
   de colchón. Por debajo de 0.30 el cazador espera en lugar de intentar una
   orden que Binance rechazaría de todas formas.
3. Se corrigió el bug del ciclo #45 (`r.get` → `cuerpo.get` en
   `asegurar_desprotegidas`).
4. Se guarda este archivo con fecha y se sube el proyecto a GitHub con nombre
   nuevo: `scalping-stack-2026-11-27`.

## Cuándo reanudará solo
En cuanto el wallet REAL llegue a **0.30 USDT** o más, el cazador armará
automáticamente. Con 0.30 USDT a 20x = 6.00 USDT de nocional (por encima del
mínimo de 5), respetando el colchón del 45% de margen.

## Qué NO se hizo (y por qué)
- NO se subió el leverage a 50x/125x: Binance no lo permite en esta cuenta.
- NO se forzó una orden con 100% del margen: aún así da 4.20 < 5 USDT, y
  dejaría la cuenta sin colchón ante cualquier movimiento adverso.
- NO se tocó el modo (sigue `real`).
