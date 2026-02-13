"""Async SQLite data-access layer for agent management.

Uses aiosqlite for non-blocking database operations so the
Textual TUI never freezes on I/O.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import aiosqlite

DB_PATH = Path(__file__).resolve().parent.parent / "chimera.db"

SCHEMA = """\
CREATE TABLE IF NOT EXISTS agents (
    id         TEXT PRIMARY KEY,
    hostname   TEXT NOT NULL,
    ip         TEXT NOT NULL,
    os         TEXT NOT NULL DEFAULT 'unknown',
    first_seen REAL NOT NULL,
    last_seen  REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS command_queue (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id  TEXT NOT NULL REFERENCES agents(id),
    command   TEXT NOT NULL,
    created   REAL NOT NULL,
    completed REAL,
    output    TEXT
);
"""


@dataclass
class AgentRecord:
    """In-memory representation of an agent row."""

    id: str
    hostname: str
    ip: str
    os: str = "unknown"
    first_seen: float = field(default_factory=time.time)
    last_seen: float = field(default_factory=time.time)

    @property
    def is_online(self) -> bool:
        return (time.time() - self.last_seen) < 30.0

    @property
    def is_new(self) -> bool:
        return (time.time() - self.first_seen) < 10.0


class Database:
    """Async wrapper around the Chimera SQLite database."""

    def __init__(self, path: Path = DB_PATH) -> None:
        self._path = path
        self._db: Optional[aiosqlite.Connection] = None

    async def connect(self) -> None:
        self._db = await aiosqlite.connect(str(self._path))
        self._db.row_factory = aiosqlite.Row
        await self._db.executescript(SCHEMA)
        await self._db.commit()

    async def close(self) -> None:
        if self._db:
            await self._db.close()

    # ── Agent CRUD ───────────────────────────────────────────────────

    async def register_agent(
        self,
        agent_id: str,
        hostname: str,
        ip: str,
        os_info: str = "unknown",
    ) -> AgentRecord:
        """Insert or update an agent and return its record."""
        assert self._db is not None
        now = time.time()
        await self._db.execute(
            """
            INSERT INTO agents (id, hostname, ip, os, first_seen, last_seen)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                hostname  = excluded.hostname,
                ip        = excluded.ip,
                os        = excluded.os,
                last_seen = excluded.last_seen
            """,
            (agent_id, hostname, ip, os_info, now, now),
        )
        await self._db.commit()
        return AgentRecord(
            id=agent_id,
            hostname=hostname,
            ip=ip,
            os=os_info,
            first_seen=now,
            last_seen=now,
        )

    async def update_heartbeat(self, agent_id: str) -> None:
        assert self._db is not None
        await self._db.execute(
            "UPDATE agents SET last_seen = ? WHERE id = ?",
            (time.time(), agent_id),
        )
        await self._db.commit()

    async def get_agent(self, agent_id: str) -> Optional[AgentRecord]:
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM agents WHERE id = ?", (agent_id,)
        ) as cursor:
            row = await cursor.fetchone()
            if row is None:
                return None
            return AgentRecord(**dict(row))

    async def get_all_agents(self) -> list[AgentRecord]:
        assert self._db is not None
        async with self._db.execute(
            "SELECT * FROM agents ORDER BY last_seen DESC"
        ) as cursor:
            rows = await cursor.fetchall()
            return [AgentRecord(**dict(r)) for r in rows]

    # ── Command Queue ────────────────────────────────────────────────

    async def enqueue_command(self, agent_id: str, command: str) -> int:
        assert self._db is not None
        cursor = await self._db.execute(
            "INSERT INTO command_queue (agent_id, command, created) VALUES (?, ?, ?)",
            (agent_id, command, time.time()),
        )
        await self._db.commit()
        return cursor.lastrowid  # type: ignore[return-value]

    async def pop_command(self, agent_id: str) -> Optional[tuple[int, str]]:
        """Return the oldest pending command (id, command) or None."""
        assert self._db is not None
        async with self._db.execute(
            """
            SELECT id, command FROM command_queue
            WHERE agent_id = ? AND completed IS NULL
            ORDER BY created ASC LIMIT 1
            """,
            (agent_id,),
        ) as cursor:
            row = await cursor.fetchone()
            if row is None:
                return None
            return (row["id"], row["command"])

    async def complete_command(self, cmd_id: int, output: str) -> None:
        assert self._db is not None
        await self._db.execute(
            "UPDATE command_queue SET completed = ?, output = ? WHERE id = ?",
            (time.time(), output, cmd_id),
        )
        await self._db.commit()
