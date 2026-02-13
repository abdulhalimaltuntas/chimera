import asyncio
import os
import sqlite3
import tempfile
from pathlib import Path


from chimera.database import Database

async def test_migration():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_migration.db"
        
        db = Database(path=db_path)
        await db.connect()
        
        print("[*] Verifying tables...")
        
        await db.close()
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        expected_tables = ["agents", "command_queue", "audit_log", "schema_version"]
        for table in expected_tables:
            cursor.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table}'")
            if cursor.fetchone():
                print(f"  [+] Table '{table}' exists.")
            else:
                print(f"  [-] Table '{table}' MISSING!")
                exit(1)
                
        cursor.execute("SELECT MAX(version) FROM schema_version")
        row = cursor.fetchone()
        version = row[0] if row else 0
        print(f"[*] Current Schema Version: {version}")
        
        if version < 1:
            print("[-] Schema version incorrect (expected >= 1)")
            exit(1)
            
        print("[+] Migration test PASSED")
        conn.close()

if __name__ == "__main__":
    loop = asyncio.new_event_loop()
    loop.run_until_complete(test_migration())
