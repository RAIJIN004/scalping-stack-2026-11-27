@echo off
REM Launcher seguro para binance-futures-helper.
REM Inyecta credenciales desde config.yaml de Hermes SIN hardcodearlas ni imprimirlas.
REM Las lee con findstr y las exporta al entorno del sub-proceso node.
setlocal EnableDelayedExpansion
set CFG=C:\Users\jhonv\AppData\Local\hermes\config.yaml
for /f "tokens=2 delims=:" %%A in ('findstr /C:"BINANCE_API_KEY:" "%CFG%" ^| findstr /V "TESTNET"') do set KEY=%%A
for /f "tokens=2 delims=:" %%A in ('findstr /C:"BINANCE_API_SECRET:" "%CFG%" ^| findstr /V "TESTNET"') do set SEC=%%A
set BINANCE_API_KEY=%KEY: =%
set BINANCE_API_SECRET=%SEC: =%
set BINANCE_BASE_URL=https://fapi.binance.com
"C:\Program Files\nodejs\node.exe" "%~dp0index.js"
endlocal
