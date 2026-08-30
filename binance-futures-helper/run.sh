#!/usr/bin/env bash
# Launcher seguro: inyecta credenciales desde config.yaml (grep) sin imprimirlas,
# y corre el helper heredando stdin para el MCP over stdio.
CFG="/c/Users/jhonv/AppData/Local/hermes/config.yaml"
# Extrae SOLO el bloque binance-futures-real para no confundir con testnet
BLOCK=$(awk '/^  binance-futures-real:/{f=1} f&&/^  [a-z]/{if($0 !~ /binance-futures-real:/)exit} f' "$CFG")
KEY=$(echo "$BLOCK" | grep "BINANCE_API_KEY:" | awk '{print $2}')
SEC=$(echo "$BLOCK" | grep "BINANCE_API_SECRET:" | awk '{print $2}')
export BINANCE_API_KEY="$KEY"
export BINANCE_API_SECRET="$SEC"
export BINANCE_BASE_URL="https://fapi.binance.com"
exec "/c/Program Files/nodejs/node.exe" "$(dirname "$0")/index.js"
