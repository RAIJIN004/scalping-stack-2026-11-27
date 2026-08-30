@echo off
REM start-chrome-cdp.cmd
REM Lanza Chrome con --remote-debugging-port=9222 para que Playwright MCP (CDP) pueda conectarse.
REM Usa el perfil de automatizacion .opencode/chrome-perfil (NO el perfil por defecto, asi no roba
REM la sesion de tu Chrome normal). Idempotente: si ya hay uno vivo en 9222, no hace nada.

set CHROME="C:\Program Files\Google\Chrome\Application\chrome.exe"
set PORT=9222
set PROFILE_DIR=C:\Users\jhonv\.opencode\chrome-perfil

REM 1. Si el puerto 9222 ya responde, salir en silencio.
powershell -NoProfile -Command "try{$r=Invoke-WebRequest -Uri 'http://127.0.0.1:%PORT%/json/version' -UseBasicParsing -TimeoutSec 3 -ErrorAction Stop;if($r.StatusCode -eq 200){exit 0}else{exit 1}}catch{exit 1}"
if %ERRORLEVEL% EQU 0 (
    echo Chrome CDP ya activo en puerto %PORT%.
    exit /b 0
)

REM 2. Limpiar SingletonLock (residuo de una instancia cerrada en seco).
del /Q "%PROFILE_DIR%\SingletonLock" 2>nul
del /Q "%PROFILE_DIR%\SingletonCookie" 2>nul

REM 3. Lanzar Chrome con el flag correcto.
start "" %CHROME% --remote-debugging-port=%PORT% --user-data-dir="%PROFILE_DIR%" --no-first-run --no-default-browser-check --remote-allow-origins=* about:blank

REM 4. Esperar 6s y confirmar.
timeout /t 6 /nobreak >nul
powershell -NoProfile -Command "try{$r=Invoke-WebRequest -Uri 'http://127.0.0.1:%PORT%/json/version' -UseBasicParsing -TimeoutSec 3 -ErrorCode 0;if($r.StatusCode -eq 200){Write-Host 'Chrome CDP listo.';exit 0}else{exit 1}}catch{Write-Host 'ADVERTENCIA: Chrome no respondio en %PORT%.';exit 1}"
exit /b %ERRORLEVEL%
