# binance-trailing-stop (Futuros REAL) v1.1.0

MCP de **trailing stop nativo** para Binance Futures REAL (`https://fapi.binance.com`).
Usa `TRAILING_STOP_MARKET` vía `POST /fapi/v1/algoOrder` (`algoType=CONDITIONAL`).
v1.1.0 corrige 3 errores que impedían su uso: endpoint `-4120`, `closePosition` `-4136`,
`reduceOnly` `-1106`, campo `activatePrice` y lectura de algos por `orderType`.

## Seguridad

- **Solo futuros real.** No testnet, no spot.
- Credenciales por entorno (`BINANCE_API_KEY` / `BINANCE_API_SECRET` / `BINANCE_BASE_URL`). Nada hardcodeado.
- `dryRun:true` por defecto en `place_trailing_stop` y `replace_trailing_stop`: devuelve preview **sin enviar orden**. Para ejecutar: `dryRun:false`.
- `replace_trailing_stop` exige `confirmReplace:true` para cancelar la orden viva (Binance no permite editar trailing en vivo).

## Tools

| Tool | Qué hace |
|---|---|
| `place_trailing_stop` | Crea trailing. `callbackRate` 0.1–5 (%). `activationPrice` opcional. Sin `quantity` → cierra toda la posición |
| `list_trailing_stops` | Lista trailing vivos (openOrders + algoOrders). Solo lectura |
| `cancel_trailing_stop` | Cancela por `orderId` **o** `algoId` (exactamente uno) |
| `replace_trailing_stop` | Cancela (con `confirmReplace:true`) y crea el nuevo |
| `audit_trailing` | Posición + trailing vivos + warnings. Solo lectura |

## Ejemplo

```json
// Preview (no ejecuta nada)
{ "symbol": "BTCUSDT", "positionSide": "LONG", "callbackRate": 0.8 }

// Ejecutar de verdad en REAL
{ "symbol": "BTCUSDT", "positionSide": "LONG", "callbackRate": 0.8, "dryRun": false }

// Con activación: el trailing arranca cuando el precio toca 67000
{ "symbol": "BTCUSDT", "positionSide": "LONG", "callbackRate": 0.5, "activationPrice": 67000, "dryRun": false }
```

## Hermes `config.yaml`

```yaml
binance-trailing-stop:
  command: C:\Program Files\nodejs\node.exe
  args:
    - C:\Users\jhonv\AppData\Local\hermes\scripts\binance-trailing-stop\index.js
  env:
    BINANCE_API_KEY: <tu-key>
    BINANCE_API_SECRET: <tu-secret>
    BINANCE_BASE_URL: https://fapi.binance.com
  connect_timeout: 120
  enabled: true
```
