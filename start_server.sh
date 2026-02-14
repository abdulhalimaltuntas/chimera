#!/bin/bash
export CHIMERA_HOST="0.0.0.0"
export CHIMERA_PORT="8443"
export CHIMERA_CA_CERT="certs/ca.crt"
export CHIMERA_SERVER_CERT="certs/server.crt"
export CHIMERA_SERVER_KEY="certs/server.key"
export CHIMERA_REQUIRE_MTLS="1"
export CHIMERA_DB_PATH="chimera.db"
export PYTHONPATH="server"

.venv/bin/python3 start_server.py > server.log 2>&1 &
echo $! > server.pid
