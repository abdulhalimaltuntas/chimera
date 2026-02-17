#!/usr/bin/env python3
import asyncio
import sys
from pathlib import Path

# Add project root to path to allow imports if needed, though we might just use aiosqlite directly
sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    from chimera.database import Database
except ImportError:
    # If run directly without package context, try to adjust path or just use raw sqlite
    # But reusing the Database class is safer/better.
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from chimera.database import Database

async def reset_database():
    print("  [*] Connecting to database...")
    db_path = Path(__file__).resolve().parent.parent / "chimera.db"
    if not db_path.exists():
        print(f"  [!] Database not found at {db_path}. Nothing to reset.")
        return

    db = Database(db_path)
    await db.connect()
    
    print(f"  [*] Target Database: {db_path}")

    try:
        # Check counts before
        async with db._db.execute("SELECT COUNT(*) FROM agents") as cursor:
            row = await cursor.fetchone()
            count_before = row[0]
        
        print(f"  [*] Agents before reset: {count_before}")

        print("  [*] Clearing 'command_queue' table...")
        await db._db.execute("DELETE FROM command_queue")
        
        print("  [*] Clearing 'agents' table...")
        await db._db.execute("DELETE FROM agents")
        
        print("  [*] Clearing 'audit_log' table...")
        # Check if table exists first just in case, or just try-except
        try:
             await db._db.execute("DELETE FROM audit_log")
        except Exception as e:
             print(f"  [!] Could not clear audit_log (might not exist): {e}")

        # Reset auto-increment counters if possible
        print("  [*] Resetting sequences...")
        await db._db.execute("DELETE FROM sqlite_sequence")
        
        await db._db.commit()
        
        # Check counts after
        async with db._db.execute("SELECT COUNT(*) FROM agents") as cursor:
            row = await cursor.fetchone()
            count_after = row[0]
            
        print(f"  [+] Database reset complete. Agents count: {count_after}")
        
    except Exception as e:
        print(f"  [-] Error during reset: {e}")
    finally:
        await db.close()

if __name__ == "__main__":
    try:
        asyncio.run(reset_database())
    except KeyboardInterrupt:
        print("\n  [!] Aborted.")
