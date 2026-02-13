
import asyncio
import sys
import time
import statistics
import random
from pathlib import Path

server_path = Path(__file__).resolve().parent.parent.parent / "server"
sys.path.insert(0, str(server_path))

from chimera.database import Database

DB_PATH = Path("chimera_bench.db")

async def benchmark_db():
    print("=== Database Benchmark ===")
    
    if DB_PATH.exists():
        DB_PATH.unlink()
        
    db = Database(DB_PATH)
    await db.connect()
    
    print("\n[Insert Agents]")
    param_counts = [100, 1000]
    
    for count in param_counts:
        start = time.perf_counter()
        for i in range(count):
            await db.register_agent(f"agent-{i}", "localhost", "127.0.0.1")
        end = time.perf_counter()
        duration = end - start
        ops_sec = count / duration
        print(f"  {count} agents: {duration:.4f}s ({ops_sec:.2f} ops/sec)")
        
    print("\n[Enqueue Commands]")
    agent_id = "agent-0"
    for count in param_counts:
        start = time.perf_counter()
        for i in range(count):
            await db.enqueue_command(agent_id, f"whoami {i}")
        end = time.perf_counter()
        duration = end - start
        ops_sec = count / duration
        print(f"  {count} commands: {duration:.4f}s ({ops_sec:.2f} ops/sec)")
        
    print("\n[Lease Commands]")
    count = 1000
    start = time.perf_counter()
    leased = 0
    for _ in range(count):
        cmd = await db.lease_command(agent_id)
        if cmd:
            leased += 1
    end = time.perf_counter()
    duration = end - start
    ops_sec = leased / duration
    print(f"  {leased} leases: {duration:.4f}s ({ops_sec:.2f} ops/sec)")
    
    await db.close()
    if DB_PATH.exists():
        DB_PATH.unlink()

if __name__ == "__main__":
    loop = asyncio.new_event_loop()
    loop.run_until_complete(benchmark_db())
