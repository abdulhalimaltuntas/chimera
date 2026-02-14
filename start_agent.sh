#!/bin/bash
source agent_config.env
export CHIMERA_AGENT_ID="agent-001"
./agent/chimera-agent > agent.log 2>&1 &
echo $! > agent.pid
