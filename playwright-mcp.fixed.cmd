@ECHO off
GOTO start
:find_dp0
SET dp0=%~dp0
EXIT /b
:start
SETLOCAL

REM ============================================================
REM Asegurar Chrome con CDP en 9222 (perfil de automatizacion)
REM Si el puerto no responde, lanza Chrome con el flag correcto
REM para que el MCP (modo --cdp-endpoint) pueda conectarse.
REM Idempotente: si ya hay Chrome en 9222, no hace nada.
REM ============================================================
SET CHROME="C:\Program Files\Google\Chrome\Application\chrome.exe"
SET PORT=9222
SET PROFILE_DIR=C:\Users\jhonv\.opencode\chrome-perfil

powershell -NoProfile -Command "$up=0; try { $r=Invoke-WebRequest -Uri 'http://127.0.0.1:9222/json/version' -UseBasicParsing -TimeoutSec 3 -ErrorAction Stop; $up=1 } catch {} if($up -eq 1){ Write-Host '[cdp] Chrome ya activo en 9222' } else { if(Test-Path 'C:\Users\jhonv\.opencode\chrome-perfil\SingletonLock'){ Remove-Item 'C:\Users\jhonv\.opencode\chrome-perfil\SingletonLock' -Force -ErrorAction SilentlyContinue }; Write-Host '[cdp] Lanzando Chrome en 9222...'; Start-Process -FilePath 'C:\Program Files\Google\Chrome\Application\chrome.exe' -ArgumentList '--remote-debugging-port=9222','--user-data-dir=C:\Users\jhonv\.opencode\chrome-perfil','--no-first-run','--no-default-browser-check','--remote-allow-origins=*','about:blank'; for($i=0;$i-lt15;$i++){ try{ $rr=Invoke-WebRequest -Uri 'http://127.0.0.1:9222/json/version' -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop; Write-Host '[cdp] Chrome CDP listo en 9222'; break }catch{ Start-Sleep -Seconds 1 } } }"

CALL :find_dp0

IF EXIST "%dp0%\node.exe" (
  SET "_prog=%dp0%\node.exe"
) ELSE (
  SET "_prog=node"
)

endLocal & goto #_undefined_# 2>NUL || title %COMSPEC% & set PATHEXT=%PATHEXT:;.JS;=;% & "%_prog%"  "%dp0%\node_modules\@playwright\mcp\cli.js" %*
