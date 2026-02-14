#!/bin/bash
set -e

if [ ! -f .chimera.key ]; then
    echo "[!] Error: .chimera.key not found!"
    echo "    Please run ./start_server.sh first to generate a key."
    exit 1
fi

export CHIMERA_KEY=$(cat .chimera.key)
export CHIMERA_SERVER="http://127.0.0.1:8443"
export CHIMERA_INTERVAL="3s" # Poll every 3 seconds

echo "=========================================="
echo "      Chimera Agent                       "
echo "=========================================="
echo "[*] Server: $CHIMERA_SERVER"
echo "[*] Key:    ${CHIMERA_KEY:0:10}..."
echo ""

cd agent
if [ ! -f "chimera-agent" ]; then
    echo "[*] Building agent..."
    go build -o chimera-agent .
fi

echo "[*] Running Agent..."
./chimera-agent
