#!/bin/bash
set -e



KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))")
export CHIMERA_KEY=$KEY
export CHIMERA_PORT=8443
export CHIMERA_HOST=127.0.0.1
SERVER_URL="http://$CHIMERA_HOST:$CHIMERA_PORT"

echo "=========================================="
echo "      Chimera Dev Environment Setup       "
echo "=========================================="
echo "[*] Key: $CHIMERA_KEY"


echo ""
echo "[1/8] Setting up Server Environment..."
cd server


if [ ! -d ".venv" ]; then
    echo "    > Creating .venv..."
    python3 -m venv .venv
fi


echo "    > Installing dependencies (this may take a minute)..."
./.venv/bin/pip install --upgrade pip
./.venv/bin/pip install -e .

cd ..


echo ""
echo "[2/8] Building Agent..."
cd agent
echo "    > Building Go binary..."
go build -v -o chimera-agent .
cd ..


echo ""

echo ""
echo "[3/8] Start Server (Headless)..."

./server/.venv/bin/python -m chimera --headless &
SERVER_PID=$!
echo "    > Server PID: $SERVER_PID"
echo "    > Waiting 5 seconds for startup..."
sleep 5


if ! kill -0 $SERVER_PID > /dev/null 2>&1; then
    echo "[!] Server failed to start!"
    exit 1
fi


echo ""
echo "[4/8] Starting Agent..."
export CHIMERA_SERVER=$SERVER_URL
export CHIMERA_INTERVAL=1s
./agent/chimera-agent > agent.log 2>&1 &
AGENT_PID=$!
echo "    > Agent PID: $AGENT_PID"


cleanup() {
    echo ""
    echo "[*] Cleaning up..."
    if [ ! -z "$SERVER_PID" ]; then kill $SERVER_PID 2>/dev/null || true; fi
    if [ ! -z "$AGENT_PID" ]; then kill $AGENT_PID 2>/dev/null || true; fi
    
    echo "--- Agent Log (Tail) ---"
    tail -n 10 agent.log 2>/dev/null || echo "No log found"
}
trap cleanup EXIT


echo ""
echo "[5/8] Waiting for Agent Registration..."
sleep 3
HEALTH=$(curl -s $SERVER_URL/healthz || echo '{"agents": 0}')
echo "    > Health Response: $HEALTH"

AGENTS_COUNT=$(echo $HEALTH | python3 -c "import sys, json; print(json.load(sys.stdin).get('agents', 0))")

if [ "$AGENTS_COUNT" -eq "0" ]; then
    echo "[!] Agent failed to register! Check logs."
    exit 1
fi
echo "    [OK] Agents Online: $AGENTS_COUNT"


echo ""
echo "[6/8] Identifying Agent..."

AGENT_ID=$(sqlite3 server/chimera.db "SELECT id FROM agents ORDER BY last_seen DESC LIMIT 1;")
if [ -z "$AGENT_ID" ]; then
    echo "[!] Could not find agent ID in database!"
    exit 1
fi
echo "    > Target Agent: $AGENT_ID"


echo ""
echo "[7/8] Queuing Task (whoami)..."

sqlite3 server/chimera.db "INSERT INTO command_queue (agent_id, command, status, created) VALUES ('$AGENT_ID', 'whoami', 'PENDING', $(date +%s));"
echo "    > Task added to DB."


echo ""
echo "[8/8] Waiting for Result..."
for i in {1..15}; do
    
    STATUS=$(sqlite3 server/chimera.db "SELECT status FROM command_queue WHERE agent_id='$AGENT_ID' AND command='whoami' ORDER BY created DESC LIMIT 1;")
    
    
    echo -ne "    > [Attempt $i/15] Status: $STATUS\r"
    
    if [ "$STATUS" == "COMPLETED" ]; then
        echo "" 
        OUTPUT=$(sqlite3 server/chimera.db "SELECT output FROM command_queue WHERE agent_id='$AGENT_ID' AND command='whoami' ORDER BY created DESC LIMIT 1;")
        echo ""
        echo "=========================================="
        echo " [SUCCESS] Task Completed!"
        echo " Output: $OUTPUT"
        echo "=========================================="
        exit 0
    fi
    
    if [ "$STATUS" == "DEAD_LETTER" ]; then
        echo ""
        echo "[!] Task failed (Dead Letter)!"
        exit 1
    fi
    
    sleep 2
done

echo ""
echo "[!] Task Timed Out!"
exit 1
