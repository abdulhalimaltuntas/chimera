from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path


def _require_env(name: str) -> str:
    value = os.environ.get(name, "")
    if not value:
        print(f"FATAL: environment variable {name} is required", file=sys.stderr)
        sys.exit(1)
    return value


def _load_key_from_env() -> bytes:
    hex_key = _require_env("CHIMERA_KEY")
    try:
        key = bytes.fromhex(hex_key)
    except ValueError:
        print("FATAL: CHIMERA_KEY must be valid hex", file=sys.stderr)
        sys.exit(1)
    if len(key) != 32:
        print("FATAL: CHIMERA_KEY must be 64 hex chars (32 bytes)", file=sys.stderr)
        sys.exit(1)
    return key


def _load_key_prev_from_env() -> bytes | None:
    hex_key = os.environ.get("CHIMERA_KEY_PREV", "")
    if not hex_key:
        return None
    try:
        key = bytes.fromhex(hex_key)
    except ValueError:
        print("WARNING: CHIMERA_KEY_PREV is invalid hex — ignoring", file=sys.stderr)
        return None
    if len(key) != 32:
        print("WARNING: CHIMERA_KEY_PREV must be 32 bytes — ignoring", file=sys.stderr)
        return None
    return key


@dataclass(frozen=True)
class ServerConfig:
    host: str = field(default_factory=lambda: os.environ.get("CHIMERA_HOST", "0.0.0.0"))
    port: int = field(default_factory=lambda: int(os.environ.get("CHIMERA_PORT", "8443")))
    db_path: Path = field(default_factory=lambda: Path(os.environ.get(
        "CHIMERA_DB_PATH",
        str(Path(__file__).resolve().parent.parent / "chimera.db"),
    )))
    key: bytes = field(default_factory=_load_key_from_env)
    key_prev: bytes | None = field(default_factory=_load_key_prev_from_env)
    lease_timeout_s: int = field(default_factory=lambda: int(os.environ.get("CHIMERA_LEASE_TIMEOUT_S", "30")))
    max_attempts: int = field(default_factory=lambda: int(os.environ.get("CHIMERA_MAX_ATTEMPTS", "3")))
    rate_limit_rps: float = field(default_factory=lambda: float(os.environ.get("CHIMERA_RATE_LIMIT_RPS", "60")))
    replay_window_s: int = field(default_factory=lambda: int(os.environ.get("CHIMERA_REPLAY_WINDOW_S", "30")))
    nonce_cache_size: int = field(default_factory=lambda: int(os.environ.get("CHIMERA_NONCE_CACHE_SIZE", "10000")))
    max_payload_bytes: int = field(default_factory=lambda: int(os.environ.get("CHIMERA_MAX_PAYLOAD_BYTES", "1048576")))
    max_output_bytes: int = field(default_factory=lambda: int(os.environ.get("CHIMERA_MAX_OUTPUT_BYTES", "524288")))
    protocol_version: int = 1
    enable_legacy_protocol: bool = field(default_factory=lambda: os.environ.get("CHIMERA_LEGACY_PROTOCOL", "0") == "1")
    command_allowlist: list[str] = field(default_factory=lambda: [
        x.strip() for x in os.environ.get("CHIMERA_COMMAND_ALLOWLIST", "").split(",") if x.strip()
    ])
    command_denylist: list[str] = field(default_factory=lambda: [
        x.strip() for x in os.environ.get("CHIMERA_COMMAND_DENYLIST", "").split(",") if x.strip()
    ])
    ca_cert: Path | None = field(default_factory=lambda: Path(os.environ["CHIMERA_CA_CERT"]) if "CHIMERA_CA_CERT" in os.environ else None)
    server_cert: Path | None = field(default_factory=lambda: Path(os.environ["CHIMERA_SERVER_CERT"]) if "CHIMERA_SERVER_CERT" in os.environ else None)
    server_key: Path | None = field(default_factory=lambda: Path(os.environ["CHIMERA_SERVER_KEY"]) if "CHIMERA_SERVER_KEY" in os.environ else None)
    require_mtls: bool = field(default_factory=lambda: os.environ.get("CHIMERA_REQUIRE_MTLS", "0") == "1")
