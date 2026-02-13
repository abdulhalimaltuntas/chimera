CREATE TABLE IF NOT EXISTS agents (
    id         TEXT PRIMARY KEY,
    hostname   TEXT NOT NULL,
    ip         TEXT NOT NULL,
    os         TEXT NOT NULL DEFAULT 'unknown',
    first_seen REAL NOT NULL,
    last_seen  REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS command_queue (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id        TEXT NOT NULL REFERENCES agents(id),
    command         TEXT NOT NULL,
    idempotency_key TEXT UNIQUE,
    status          TEXT NOT NULL DEFAULT 'PENDING',
    created         REAL NOT NULL,
    dispatched_at   REAL,
    lease_expires   REAL,
    completed_at    REAL,
    attempt_count   INTEGER NOT NULL DEFAULT 0,
    output          TEXT
);

CREATE INDEX IF NOT EXISTS idx_queue_agent_status
    ON command_queue(agent_id, status, created);

CREATE INDEX IF NOT EXISTS idx_queue_lease
    ON command_queue(status, lease_expires);

CREATE TABLE IF NOT EXISTS audit_log (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp  REAL NOT NULL,
    event_type TEXT NOT NULL,
    agent_id   TEXT NOT NULL,
    data       TEXT NOT NULL,
    prev_hash  TEXT NOT NULL,
    curr_hash  TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_audit_agent
    ON audit_log(agent_id, timestamp);
