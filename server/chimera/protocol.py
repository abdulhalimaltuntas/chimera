from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any


class MessageType(str, Enum):
    BEACON = "beacon"
    TASK = "task"
    RESULT = "result"
    ACK = "ack"


@dataclass(frozen=True)
class Envelope:
    version: int
    msg_type: MessageType
    timestamp_ms: int
    nonce: str
    payload: dict[str, Any]

    def to_bytes(self) -> bytes:
        return json.dumps({
            "v": self.version,
            "type": self.msg_type.value,
            "ts": self.timestamp_ms,
            "nonce": self.nonce,
            "payload": self.payload,
        }, separators=(",", ":")).encode()

    @classmethod
    def from_bytes(cls, data: bytes) -> Envelope:
        raw = json.loads(data)
        return cls(
            version=raw.get("v", 0),
            msg_type=MessageType(raw["type"]),
            timestamp_ms=raw["ts"],
            nonce=raw["nonce"],
            payload=raw["payload"],
        )

    @classmethod
    def create(cls, msg_type: MessageType, payload: dict[str, Any], version: int = 1) -> Envelope:
        return cls(
            version=version,
            msg_type=msg_type,
            timestamp_ms=int(time.time() * 1000),
            nonce=os.urandom(16).hex(),
            payload=payload,
        )


def is_valid_envelope(data: bytes) -> bool:
    try:
        raw = json.loads(data)
        return isinstance(raw, dict) and "v" in raw and "type" in raw and "ts" in raw and "nonce" in raw
    except (json.JSONDecodeError, KeyError):
        return False


def validate_timestamp(timestamp_ms: int, window_s: int = 30) -> bool:
    now_ms = int(time.time() * 1000)
    delta = abs(now_ms - timestamp_ms)
    return delta <= window_s * 1000


def parse_legacy_or_v1(data: bytes) -> tuple[int, dict[str, Any], str]:
    raw = json.loads(data)
    if isinstance(raw, dict) and "v" in raw:
        envelope = Envelope.from_bytes(data)
        return envelope.version, envelope.payload, envelope.nonce
    return 0, raw, ""
