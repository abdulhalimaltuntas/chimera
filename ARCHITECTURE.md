# Architecture

## Overview

Chimera is a steganography-based C2 research platform with two components:

- **Server**: Python (aiohttp + Textual TUI + SQLite)
- **Agent**: Go (HTTP client + shell executor)

Communication is encrypted (AES-256-GCM) and hidden in PNG images (LSB steganography).

## Component Diagram

```mermaid
graph TB
    subgraph "Server Process"
        TUI["Textual TUI<br/>app.py"]
        HTTP["aiohttp Server<br/>http_server.py"]
        MW["Middleware<br/>rate limit · replay · logging"]
        DB["SQLite/WAL<br/>database.py"]
        CR["AES-256-GCM<br/>crypto.py"]
        ST["LSB Stego<br/>stego.py"]
        CFG["ServerConfig<br/>config.py"]
        PROTO["Protocol v1<br/>protocol.py"]
    end

    subgraph "Agent Process"
        MAIN["main.go"]
        CLI["client.go<br/>+ envelope"]
        GCR["crypto.go"]
        GST["stego.go"]
        GCFG["config.go"]
    end

    TUI --> HTTP
    HTTP --> MW --> DB
    HTTP --> CR --> ST
    HTTP --> PROTO
    TUI --> CFG
    MAIN --> CLI --> GCR --> GST
    MAIN --> GCFG
    CLI -->|"PNG + AES"| HTTP
```

## Communication Flow

```mermaid
sequenceDiagram
    participant A as Agent
    participant S as Server

    loop Every interval
        A->>A: Create beacon envelope (v1)
        A->>A: Encrypt (AES-256-GCM)
        A->>A: Embed in carrier PNG (LSB)
        A->>S: POST /beacon (image/png)
        S->>S: Extract → Decrypt → Validate
        S-->>A: 200 OK
    end

    loop Poll for tasks
        A->>S: GET /task/{agent_id}
        alt Task available
            S->>S: Lease command (PENDING→DISPATCHED)
            S->>S: Wrap in v1 envelope → Encrypt → Embed
            S-->>A: 200 + PNG
            A->>A: Extract → Decrypt → Parse → Execute
            A->>A: Wrap result in v1 envelope → Encrypt → Embed
            A->>S: POST /result/{agent_id} (image/png)
            S->>S: Extract → Decrypt → Complete command
            S-->>A: 200 OK
        else No task
            S-->>A: 204 No Content
        end
    end
```

## Task State Machine

```mermaid
stateDiagram-v2
    [*] --> PENDING
    PENDING --> DISPATCHED: lease granted
    DISPATCHED --> ACKED: agent confirms
    DISPATCHED --> PENDING: lease timeout
    ACKED --> RUNNING: execution starts
    RUNNING --> COMPLETED: success
    RUNNING --> FAILED: error
    FAILED --> PENDING: retry (attempts < max)
    FAILED --> DEAD_LETTER: exhausted
```

## Data Flow

```
Agent                          Server
  │                              │
  │ Payload (JSON)               │
  │ → AES-256-GCM encrypt        │
  │ → LSB embed in PNG           │
  │ ──── HTTP POST (PNG) ────►   │
  │                              │ PNG image
  │                              │ → LSB extract
  │                              │ → AES-256-GCM decrypt
  │                              │ → JSON parse (v1 envelope)
  │                              │ → Validate nonce + timestamp
  │                              │ → Process
```

## Directory Structure

```
chimera/
├── server/
│   ├── chimera/
│   │   ├── __init__.py
│   │   ├── __main__.py      (entry point)
│   │   ├── app.py            (Textual TUI)
│   │   ├── http_server.py    (aiohttp + handlers)
│   │   ├── database.py       (SQLite DAL)
│   │   ├── crypto.py         (AES-256-GCM)
│   │   ├── stego.py          (LSB steganography)
│   │   ├── config.py         (env-based config)
│   │   ├── protocol.py       (v1 envelope)
│   │   ├── middleware.py      (rate limit + replay + logging)
│   │   ├── banner.py         (ASCII art)
│   │   ├── theme.tcss        (TUI styles)
│   │   └── widgets/          (TUI components)
│   ├── tests/
│   └── pyproject.toml
├── agent/
│   ├── main.go
│   ├── config/config.go
│   ├── client/client.go
│   ├── crypto/crypto.go
│   ├── stego/stego.go
│   └── go.mod
├── .github/
│   ├── workflows/ci.yml
│   └── ISSUE_TEMPLATE/
└── docs/
```

## Security Model

| Layer | Protection |
|-------|-----------|
| Transport | Steganographic concealment (LSB in PNG) |
| Encryption | AES-256-GCM authenticated encryption |
| Anti-replay | Nonce cache + timestamp window (30s) |
| Rate limiting | Per-IP token bucket |
| Key management | Environment variable injection, no defaults |
| Protocol | Versioned envelope (v1) with nonce + timestamp |
