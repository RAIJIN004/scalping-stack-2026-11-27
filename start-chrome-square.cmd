@ECHO off
REM Arranca Chrome con el perfil viangelolololo en puerto 9222 para Playwright MCP / chrome-devtools
REM Esto mantiene la sesion de Binance Square (y otras) viva y controlable por Hermes.
SET CHROME="C:\Program Files\Google\Chrome\Application\chrome.exe"
SET UDD="C:\Users\jhonv\AppData\Local\Google\Chrome\User Data"
SET PROF=viangelolololo
SET PORT=9222

REM Matar cualquier Chrome previo en ese perfil/puerto para evitar conflicto de user-data-dir
taskkill /F /IM chrome.exe >nul 2>&1

START "" /MIN %CHROME% --remote-debugging-port=%PORT% --user-data-dir=%UDD% --profile-directory=%PROF% about:blank

ECHO Chrome perfil %PROF% arrancado en puerto %PORT%. Playwright MCP puede conectarse.
ECHO Verifica: curl http://127.0.0.1:9222/json/version
