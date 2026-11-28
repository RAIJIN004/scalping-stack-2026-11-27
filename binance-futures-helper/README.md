# binance-futures-helper

**MCP opcional para control fino de Binance Futures** — visibilidad real de algo-orders (TP/SL), auditoría y creación SIN duplicados.

> ⚠️ Esta es la **versión más actual: v1.1.0** (2026-08-31). Si tienes una versión anterior (`v1.0.0` con menos tools o sin `multi_set_protection`), actualiza.

## ¿Por qué este MCP?

El MCP `binance-futures-real` integrado en Hermes no expone `list_algos` (TP/SL condicionales), lo que provoca errores clásicos:
- Apilar SL/TP duplicados al reintentar protección.
- "TP/SL fantasma" que aparecen en el exchange pero no en `get_open_orders`.
- Creer que no hay SL cuando en realidad sí está.

`binance-futures-helper` cubre ese hueco con **5 tools originales** + **1 nueva en v1.1.0**:

| Tool | Función |
|---|---|
| `list_algos` | Lista TODAS las órdenes condicionales vivas (TP/SL) por símbolo. Visibilidad real. |
| `audit_position` | Audita protección de posición: detecta duplicados, huecos y conflictos. |
| `set_protection` | Crea SL + TP1 + TP2 SOLO si falta (dedupe robusto). |
| `cancel_algo` | Cancela una orden condicional por algoId. |
| `cancel_all_algos` | Cancela TODOS los algos de un símbolo (limpieza). |
| `multi_set_protection` **(v1.1.0)** | Configura SL + TP1/TP2 con modo `partial` (qty) o `close` (closePosition:true). |

## Cambios v1.1.0 (2026-08-31) — la versión más actual

| Fix | Detalle |
|---|---|
| `cancel_all_algos` refetch | Tras cada cancelación exitosa, refetch de la lista viva. Antes podía fallar con "order does not exist" porque el `algoId` ya no era válido. |
| `set_protection` dedupe por qty | El dedupe ahora compara `triggerPrice` + `quantity`. Un TP a mismo precio pero distinta cantidad parcial NO es duplicado (se recrea). |
| `audit_position` warning closePosition | Advierte TP con `closePosition:true` simultáneo con SL (peligro de doble close en Multi-Assets mode). |
| **Nueva tool** `multi_set_protection` | Configurable: cada TP puede ser `partial` (reduceOnly con qty) o `close` (closePosition:true). Detecta conflicto Multi-Assets (1 closePosition por posición+dirección) y omite el segundo con warning. |
| Backoff exponencial en `request()` | 3 niveles: 1s, 2s, 4s en errores de red transitorios. |
| Errores con code Binance | Mensaje incluye `code=XXXX` para diagnóstico directo. |

## Instalación

```bash
# 1. Clonar (ya está en RAIJIN004/jhonv-automation-fixes dentro de binance-futures-helper/)
cd binance-futures-helper
npm install   # instala @modelcontextprotocol/sdk y zod

# 2. Configurar credenciales en entorno
export BINANCE_API_KEY="tu_api_key"
export BINANCE_API_SECRET="tu_api_secret"
export BINANCE_BASE_URL="https://fapi.binance.com"   # o testnet

# 3. Registrar en tu Hermes (config.yaml mcp section)
```

Ejemplo `~/.hermes/config.yaml`:

```yaml
mcp:
  binance-futures-helper:
    command: node
    args: ["C:/Users/jhonv/AppData/Local/hermes/scripts/binance-futures-helper/index.js"]
    env:
      BINANCE_API_KEY: "${BINANCE_API_KEY}"
      BINANCE_API_SECRET: "${BINANCE_API_SECRET}"
      BINANCE_BASE_URL: "https://fapi.binance.com"
```

## Uso típico

### Auditar antes de colocar protección

```js
await mcp.call("audit_position", { symbol: "SOLUSDT" });
// Devuelve: posición + SL vivos + TP vivos + warnings (duplicados, huecos, conflictos).
```

### Colocar protección con dedupe

```js
await mcp.call("set_protection", {
  symbol: "SOLUSDT",
  slPrice: 99.50,
  tp1Price: 106.50, tp1Qty: 0.08,
  tp2Price: 110.00, tp2Qty: 0.09,
  positionSide: "LONG"
});
// Crea SOLO lo que falta. Si SL/TP ya existen, los SKIP y los reporta.
```

### Modo avanzado (v1.1.0): TP1 parcial + TP2 cierre total

```js
await mcp.call("multi_set_protection", {
  symbol: "SOLUSDT",
  slPrice: 99.50,
  tp1Price: 104.00, tp1Mode: "partial", tp1Qty: 0.05,   // cierra 0.05
  tp2Price: 110.00, tp2Mode: "close",                    // cierra todo
  positionSide: "LONG"
});
// SL: closePosition:true | TP1: 0.05 reduceOnly | TP2: si ya hay SL close, lo omite y avisa.
```

### Cancelar todo antes de reconstruir

```js
await mcp.call("cancel_all_algos", { symbol: "SOLUSDT" });
// Cancela todos los TP/SL, refetch tras cada uno.
```

## Pitfalls verificados en producción

- **Multi-Assets mode**: solo UNA orden `closePosition:true` por posición+dirección. SL ocupa ese slot. TP con `close` adicional devuelve `-4130`. `multi_set_protection` lo detecta.
- **Dedupe por qty**: si cambias el tamaño del cierre parcial, NO es duplicado — se recrea.
- **Hedging obligatorio**: todas las órdenes requieren `positionSide` (`LONG` o `SHORT`).
- **Testnet**: cambiar `BINANCE_BASE_URL` a `https://testnet.binancefuture.com` para pruebas.

## Versiones anteriores

- **v1.0.0** (commit `ae6171e`): 5 tools originales sin `multi_set_protection`, sin dedupe por qty, sin refetch en `cancel_all_algos`.
- **v1.1.0** (este archivo): 6 tools, todos los fixes anteriores.

## Licencia

MIT
