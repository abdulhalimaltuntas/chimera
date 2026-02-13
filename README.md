# 🐉 Chimera — Steganography C2 Research Dashboard

A terminal-based cybersecurity research dashboard for detection and analysis of steganography-based command & control (C2) traffic. Features a rich TUI built with **Textual/Rich** (Python) and a lightweight **Go** simulation agent that communicates via images embedded with steganographic payloads.

> **⚠️ Research & Education Only** — This project is designed for cybersecurity research and education. Do not use for unauthorized activities.

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                  CHIMERA TUI DASHBOARD                  │
│  ┌──────────┐  ┌───────────────────────────────────┐    │
│  │  AGENTS  │  │  CONSOLE / LOGS                   │    │
│  │  (list)  │  │  (matrix-style scrolling)         │    │
│  │          │  │                                    │    │
│  │  ● host1 │  │  12:34:56  SESSION  🔥 New session│    │
│  │  ○ host2 │  │  12:34:57  CMD     📤 Task sent   │    │
│  └──────────┘  └───────────────────────────────────┘    │
│  ┌──────────────────────────────────────────────────┐   │
│  │ chimera> interact agent-host1-1234               │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
         │
         │  HTTP (steganographic PNG images)
         ▼
┌─────────────────────┐
│   GO AGENT          │
│   • Beacon loop     │
│   • Task execution  │
│   • Stego encode    │
│   • AES-256-GCM     │
└─────────────────────┘
```

## Features

| Feature | Description |
|---------|-------------|
| **TUI Dashboard** | Three-panel Textual interface with agents, console, and command input |
| **LSB Steganography** | Data hidden in least-significant bits of RGB pixels |
| **AES-256-GCM** | All payloads encrypted before embedding |
| **Toast Notifications** | Real-time "New Session!" alerts |
| **Async I/O** | Non-blocking server handles thousands of agents |
| **SQLite Storage** | Agent registry with last-seen tracking |
| **ASCII Banner** | Animated startup sequence |
| **Goroutine Agent** | Concurrent beacon + task execution |

## Quick Start

### Prerequisites

- **Python 3.11+** (server)
- **Go 1.21+** (agent)

### Server Setup

```bash
cd server
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Launch the dashboard
python -m chimera
# or: python -m chimera --host 0.0.0.0 --port 8443
```

### Agent Setup

```bash
cd agent
go mod tidy
go run . -server http://127.0.0.1:8443 -interval 5s
```

### Dashboard Commands

| Command | Description |
|---------|-------------|
| `list` | Show all connected agents |
| `interact <id>` | Select an agent (supports partial ID) |
| `shell <cmd>` | Send a shell command to selected agent |
| `help` | Show available commands |
| `exit` | Quit Chimera |

**Keyboard shortcuts:** `Ctrl+Q` quit, `Ctrl+L` clear log

## Running Tests

```bash
# Python tests
cd server && python -m pytest tests/ -v

# Go tests
cd agent && go test ./... -v
```

## Project Structure

```
chimera/
├── server/                    # Python TUI server
│   ├── chimera/
│   │   ├── app.py             # Textual app (3-panel layout)
│   │   ├── theme.tcss         # Cyberpunk CSS theme
│   │   ├── banner.py          # ASCII art animation
│   │   ├── crypto.py          # AES-256-GCM
│   │   ├── stego.py           # LSB steganography
│   │   ├── database.py        # Async SQLite
│   │   ├── http_server.py     # aiohttp C2 server
│   │   └── widgets/           # TUI panels
│   └── tests/
├── agent/                     # Go simulation agent
│   ├── main.go                # Beacon + task loop
│   ├── crypto/                # AES-256-GCM
│   ├── stego/                 # LSB steganography
│   └── client/                # HTTP transport
└── assets/
    └── carrier.png            # Default carrier image
```

## License

For educational and research purposes only.
