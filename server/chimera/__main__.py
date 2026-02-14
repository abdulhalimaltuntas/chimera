from __future__ import annotations

import argparse
import sys


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Chimera — Steganography C2 Research Dashboard",
    )
    parser.add_argument(
        "--host",
        default=None,
        help="C2 server bind address (overrides CHIMERA_HOST, default: 0.0.0.0)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help="C2 server port (overrides CHIMERA_PORT, default: 8443)",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run without TUI (headless mode)",
    )
    args = parser.parse_args()

    from chimera.config import ServerConfig
    from chimera.app import ChimeraApp
    from chimera.http_server import C2Server
    from chimera.database import Database
    import asyncio

    # Load config from env or defaults
    config = ServerConfig()

    # Override with CLI args if provided
    kwargs = {
        "host": args.host if args.host else config.host,
        "port": args.port if args.port else config.port,
        "db_path": config.db_path,
        "key": config.key,
        # ... other config fields passed through
    }
    # Update config object with overrides
    config = ServerConfig(**{k: v for k, v in config.__dict__.items() if k not in kwargs}, **kwargs)

    if args.headless:
        async def run_headless():
            db = Database(path=config.db_path)
            await db.connect()
            server = C2Server(
                db=db,
                host=config.host,
                port=config.port,
                key=config.key,
                config=config,
            )
            await server.start()
            print(f"[*] Headless C2 Server running on {config.host}:{config.port}")
            try:
                # Keep alive
                while True:
                    await asyncio.sleep(3600)
            except asyncio.CancelledError:
                await server.stop()
                await db.close()

        try:
            asyncio.run(run_headless())
        except KeyboardInterrupt:
            pass
    else:
        app = ChimeraApp(config=config)
        app.run()


if __name__ == "__main__":
    main()
