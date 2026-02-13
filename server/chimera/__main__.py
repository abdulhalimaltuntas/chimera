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
    args = parser.parse_args()

    from chimera.config import ServerConfig
    from chimera.app import ChimeraApp

    config = ServerConfig()

    if args.host is not None:
        config = ServerConfig(
            host=args.host,
            port=args.port if args.port is not None else config.port,
            db_path=config.db_path,
            key=config.key,
            lease_timeout_s=config.lease_timeout_s,
            max_attempts=config.max_attempts,
            rate_limit_rps=config.rate_limit_rps,
            replay_window_s=config.replay_window_s,
            nonce_cache_size=config.nonce_cache_size,
        )
    elif args.port is not None:
        config = ServerConfig(
            port=args.port,
            db_path=config.db_path,
            key=config.key,
            lease_timeout_s=config.lease_timeout_s,
            max_attempts=config.max_attempts,
            rate_limit_rps=config.rate_limit_rps,
            replay_window_s=config.replay_window_s,
            nonce_cache_size=config.nonce_cache_size,
        )

    app = ChimeraApp(config=config)
    app.run()


if __name__ == "__main__":
    main()
