@echo off
REM chrome-cdp-watchdog.cmd
REM Ejecuta el watchdog en bucle para mantener Chrome CDP en 9222 siempre vivo.
REM Para detener: cerrar esta ventana o matar el node.exe del watchdog.
title Chrome CDP Watchdog (9222)
:loop
node "C:\Users\jhonv\AppData\Local\hermes\scripts\chrome-cdp-watchdog.js"
echo Watchdog termino (codigo %errorlevel%). Reiniciando en 5s...
timeout /t 5 /nobreak >nul
goto loop
