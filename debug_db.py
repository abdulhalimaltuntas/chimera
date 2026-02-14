import asyncio
from chimera.database import Database, TaskStatus
from pathlib import Path

async def main():
    db = Database(Path("chimera.db"))
    await db.connect()
    
    agent_id = "agent-001"
    print(f"Checking for agent_id='{agent_id}'")
    
    # Check raw SQL
    async with db._db.execute("SELECT * FROM command_queue") as cursor:
        rows = await cursor.fetchall()
        print("All rows in command_queue:")
        for row in rows:
            print(dict(row))
            
    # Check logic
    async with db._db.execute(
        "SELECT id, command FROM command_queue WHERE agent_id = ? AND status = ?",
        (agent_id, "PENDING")
    ) as cursor:
        row = await cursor.fetchone()
        print(f"Specific query result: {row}")
        
    await db.close()

if __name__ == "__main__":
    asyncio.run(main())
