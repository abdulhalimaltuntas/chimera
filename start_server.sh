#!/bin/bash
set -e

# Key Management
if [ ! -f .chimera.key ]; then
    echo "[*] Generating new encryption key..."
    python3 -c "import secrets; print(secrets.token_hex(32))" > .chimera.key
fi

export CHIMERA_KEY=$(cat .chimera.key)
export CHIMERA_PORT=8443
export CHIMERA_HOST=127.0.0.1

echo "=========================================="
echo "      Chimera C2 Server                   "
echo "=========================================="
echo "[*] Key: $CHIMERA_KEY"
echo "[*] Web: http://$CHIMERA_HOST:$CHIMERA_PORT"
echo ""
echo "Starting Dashboard (Ctrl+C to stop)..."
sleep 1

cd server
# Ensure venv exists
if [ ! -d ".venv" ]; then
    echo "[!] .venv not found! Running setup..."
    python3 -m venv .venv
    ./.venv/bin/pip install -e .
fi

../.venv/bin/python -m chimera
