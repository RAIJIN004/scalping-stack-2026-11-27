# jhonv-automation-fixes

Solución para que **Playwright MCP (modo CDP) siempre tenga Chrome disponible en `127.0.0.1:9222`**,
más el script de auto-aplicación a Computrabajo Colombia (sin experiencia, perfilar Jhon Viangelo).

## Problema
Cada vez que el sistema reiniciaba o cerraba Chrome, el puerto `9222` (remote debugging) se caía
porque Chrome no arrancaba con `--remote-debugging-port`. El Playwright MCP (que usa
`--cdp-endpoint http://127.0.0.1:9222`) se quedaba sin navegador y la automatización fallaba.

## Solución (3 capas)
1. **`playwright-mcp.cmd` (modificado)** — antes de levantar el servidor MCP, verifica si `9222`
   responde; si no, lanza Chrome con el perfil de automatización y el flag correcto. Idempotente.
2. **`chrome-cdp-watchdog.js` / `.cmd`** — bucle que vigila el puerto cada 15s y revive Chrome
   si cae (cierre manual, congelamiento, etc.). Mantiene el mismo puerto 9222.
3. **`apply-ct.js`** — conecta al Chrome VIVO vía CDP y aplica a ofertas de Computrabajo que
   NO pidan experiencia (filtro título + verificación de descripción + killer questions).

## Archivos
- `start-chrome-cdp.cmd` — lanza Chrome en 9222 (perfil `.opencode/chrome-perfil`).
- `start-chrome-square.cmd` — respaldo para Square (perfil `viangelolololo`).
- `chrome-cdp-watchdog.js` / `.cmd` — watchdog del puerto 9222.
- `apply-ct.js` — auto-aplicación Computrabajo (usa `chromium.connectOverCDP`).
- `test-cdp.ps1` — test aislado de la lógica de asegurar Chrome.

## Uso
```bat
REM Auto-arranque al iniciar sesión (lo hace playwright-mcp.cmd al levantar el MCP)
REM Para vigilar el puerto siempre:
chrome-cdp-watchdog.cmd

REM Aplicar ofertas (requiere Chrome vivo en 9222):
node apply-ct.js
```

## Notas
- Perfil de automatización: `C:\Users\jhonv\.opencode\chrome-perfil`
- El `playwright-mcp.cmd` vive en `C:\Users\jhonv\AppData\Local\hermes\node\`.
- `apply-ct.js` requiere el paquete `playwright` (ruta ajustada a `hermes-agent/node_modules/playwright`).
