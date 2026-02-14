import asyncio
import argparse
import sys
from pathlib import Path

# Add server directory to path to find chimera package
sys.path.append(str(Path(__file__).resolve().parent / "server"))

from chimera.database import Database

async def main():
    parser = argparse.ArgumentParser(description="Check command results")
    parser.add_argument("agent_id", nargs="?", help="Filter by Agent ID")
    parser.add_argument("--limit", type=int, default=10, help="Limit results")
    args = parser.parse_args()

    db_path = Path("chimera.db").resolve()
    if not db_path.exists():
        print(f"Error: Database not found at {db_path}")
        sys.exit(1)

    db = Database(db_path)
    await db.connect()

    try:
        print(f"{'ID':<5} {'Agent ID':<15} {'Command':<20} {'Status':<12} {'Output'}")
        print("-" * 80)
        
        query = "SELECT * FROM command_queue"
        params = ()
        if args.agent_id:
            query += " WHERE agent_id = ?"
            params = (args.agent_id,)
        
        query += " ORDER BY id DESC LIMIT ?"
        params += (args.limit,)

        async with db._db.execute(query, params) as cursor:
            rows = await cursor.fetchall()
            for row in rows:
                output = row["output"] or ""
                # Flatten output for display
                display_output = output.replace("\n", "\\n")
                if len(display_output) > 40:
                    display_output = display_output[:37] + "..."
                
                print(f"{row['id']:<5} {row['agent_id']:<15} {row['command']:<20} {row['status']:<12} {display_output}")

    finally:
        await db.close()

if __name__ == "__main__":
    asyncio.run(main())
