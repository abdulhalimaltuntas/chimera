
import asyncio
import os
import logging
from chimera.database import Database
from chimera.http_server import C2Server
from chimera.config import ServerConfig

logging.basicConfig(level=logging.INFO)

async def main():
    print("Starting server...")
    db = Database()
    await db.connect()
    
    cfg = ServerConfig()
    server = C2Server(db=db, config=cfg)
    await server.start()
    
    print("Server started. Press Ctrl+C to stop.")
    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        await server.stop()
        await db.close()

if __name__ == "__main__":
    if "CHIMERA_KEY" in os.environ:
        del os.environ["CHIMERA_KEY"] # Ensure we don't accidentally use it
        
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
