"""Chimera entry point."""

from __future__ import annotations

import argparse
import sys


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Chimera — Steganography C2 Research Dashboard",
    )
    parser.add_argument(
        "--host",
        default="0.0.0.0",
        help="C2 server bind address (default: 0.0.0.0)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8443,
        help="C2 server port (default: 8443)",
    )
    args = parser.parse_args()

    from chimera.app import ChimeraApp

    app = ChimeraApp(host=args.host, port=args.port)
    app.run()


if __name__ == "__main__":
    main()
