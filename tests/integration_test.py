import subprocess
import time
import requests
import os
import signal
import sys
import shutil

# Configuration
SERVER_URL = "https://127.0.0.1:8443"
CERT_PATH = "certs/client.crt"
KEY_PATH = "certs/client.key"
CA_PATH = "certs/ca.crt"
AGENT_ID = "agent-001"

def log(msg):
    print(f"[TEST] {msg}")

def wait_for_server():
    log("Waiting for server...")
    for _ in range(30):
        try:
            requests.get(f"{SERVER_URL}/healthz", verify=CA_PATH, cert=(CERT_PATH, KEY_PATH), timeout=1)
            log("Server is up!")
            return True
        except requests.RequestException:
            time.sleep(1)
    return False

def check_agent_registered():
    log("Checking if agent registered...")
    try:
        resp = requests.get(f"{SERVER_URL}/healthz", verify=CA_PATH, cert=(CERT_PATH, KEY_PATH))
        data = resp.json()
        if data.get("agents", 0) > 0:
            log("Agent registered!")
            return True
    except Exception as e:
        log(f"Failed to check agent: {e}")
    return False

def test_rate_limit():
    log("Testing Rate Limiting...")
    # Flood server
    success = 0
    blocked = 0
    for i in range(100):
        try:
            resp = requests.post(
                f"{SERVER_URL}/beacon", 
                json={"id": AGENT_ID}, 
                verify=CA_PATH, 
                cert=(CERT_PATH, KEY_PATH)
            )
            if resp.status_code == 200:
                success += 1
            elif resp.status_code == 429:
                blocked += 1
        except:
            pass
    
    log(f"Rate Limit Results: Success={success}, Blocked={blocked}")
    if blocked > 0:
        log("PASS: Rate limiting active")
        return True
    else:
        log("FAIL: No requests were rate limited")
        return False

def test_circuit_breaker(server_proc, agent_proc):
    log("Testing Circuit Breaker...")
    
    # Kill server
    log("Killing server...")
    os.killpg(os.getpgid(server_proc.pid), signal.SIGTERM)
    server_proc.wait()
    
    log("Waiting for agent to trip circuit breaker (need ~5 failures)...")
    time.sleep(20)
    
    # Check agent log for "Circuit breaker tripped"
    if grep_agent_log("Circuit breaker tripped"):
        log("PASS: Circuit breaker tripped")
    else:
        log("FAIL: Circuit breaker did not trip")
        return False

    # Restart server
    log("Restarting server...")
    server_proc = start_server()
    if not wait_for_server():
        log("FAIL: Server restart failed")
        return False
        
    log("Waiting for Circuit Breaker reset timeout (30s)...")
    time.sleep(35)
    
    if grep_agent_log("Circuit breaker recovered"):
        log("PASS: Circuit breaker recovered")
        return True
    else:
        log("FAIL: Circuit breaker did not recover (or log message missed)")
        # Note: It might recover silently if no requests are made? 
        # But Agent beacons every 5s.
        return False

def grep_agent_log(pattern):
    try:
        with open("agent.log", "r") as f:
            if pattern in f.read():
                return True
    except FileNotFoundError:
        pass
    return False

def start_server():
    # Start server in new process group to allow killpg
    env = os.environ.copy()
    env["CHIMERA_RATE_LIMIT_RPS"] = "10" # Lower rate limit for testing
    return subprocess.Popen(
        ["bash", "start_server.sh"], 
        stdout=subprocess.DEVNULL, 
        stderr=subprocess.DEVNULL,
        preexec_fn=os.setsid,
        env=env
    )

def start_agent():
    env = os.environ.copy()
    env["CHIMERA_INTERVAL"] = "1s" # Faster beacon/fetch for CB testing
    return subprocess.Popen(
        ["bash", "start_agent.sh"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        preexec_fn=os.setsid,
        env=env
    )

def main():
    # Cleanup previous runs
    subprocess.run(["pkill", "-f", "chimera-agent"], stderr=subprocess.DEVNULL)
    subprocess.run(["pkill", "-f", "start_server.py"], stderr=subprocess.DEVNULL)
    
    # Clear logs
    with open("agent.log", "w") as f: f.write("")
    with open("server.log", "w") as f: f.write("")

    log("Starting integration tests...")
    
    server_proc = start_server()
    if not wait_for_server():
        log("FAIL: Server failed to start")
        # Ensure cleanup
        try:
            os.killpg(os.getpgid(server_proc.pid), signal.SIGTERM)
        except:
            pass
        return 1
    
    agent_proc = start_agent()
    time.sleep(5) # Wait for agent to start
    
    if not check_agent_registered():
        log("FAIL: Agent failed to register")
        
    if not test_rate_limit():
        log("FAIL: Rate limit test failed")
        
    if not test_circuit_breaker(server_proc, agent_proc):
        log("FAIL: Circuit breaker test failed")
        
    # Cleanup
    log("Cleaning up...")
    try:
        os.killpg(os.getpgid(server_proc.pid), signal.SIGTERM)
    except ProcessLookupError:
        pass
    except Exception as e:
        log(f"Error killing server: {e}")

    try:
        os.killpg(os.getpgid(agent_proc.pid), signal.SIGTERM)
    except ProcessLookupError:
        pass
    except Exception as e:
        log(f"Error killing agent: {e}")
    
    log("Tests Complete.")

if __name__ == "__main__":
    main()
