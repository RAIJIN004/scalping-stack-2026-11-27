@echo off
set HERMES=C:\Users\jhonv\AppData\Local\hermes\hermes-agent\venv\Scripts\hermes.exe
set SID_FILE=C:\Users\jhonv\AppData\Local\hermes\scripts\session-alarm-mcp\state\persistent_session.sid

REM Read SID if exists
if exist "%SID_FILE%" (
    set /p SID=<"%SID_FILE%"
    "%HERMES%" chat -q "REACTIVAR TRADING. [1] get_account_info + get_positions. [2] get_open_orders(algo=true). [3] square_hashtag(SOL,90min,4,LATEST) + square_hashtag(ETH,90min,4,LATEST). [4] Auditar y recrear SOLO faltante via multi_set_protection(reduceOnly); NUNCA duplicar. [5] CDP 9222 + publish-post.cjs: draft=$SOL+$ETH+setup; hashtags #SOL #ETH #Futures #BinanceSquare; verifica POSTED_OK. [6] Reporta PnL/proteccion/insight. MCPs directamente. Provider nous meituan/longcat-2.0:free." --resume "%SID%" -Q --max-turns 200
) else (
    "%HERMES%" chat -q "REACTIVAR TRADING. [1] get_account_info + get_positions. [2] get_open_orders(algo=true). [3] square_hashtag(SOL,90min,4,LATEST) + square_hashtag(ETH,90min,4,LATEST). [4] Auditar y recrear SOLO faltante via multi_set_protection(reduceOnly); NUNCA duplicar. [5] CDP 9222 + publish-post.cjs: draft=$SOL+$ETH+setup; hashtags #SOL #ETH #Futures #BinanceSquare; verifica POSTED_OK. [6] Reporta PnL/proteccion/insight. MCPs directamente. Provider nous meituan/longcat-2.0:free." --source cron-persistent --name "Trading Persistent" -Q --max-turns 200
)
