# 🐉 Chimera

**Steganography-Based C2 Research Platform**

> Covert command & control over PNG images — AES-256-GCM encrypted, LSB steganography concealed.

[![CI](../../actions/workflows/ci.yml/badge.svg)](../../actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Go 1.21+](https://img.shields.io/badge/go-1.21+-00ADD8.svg)](https://golang.org/dl/)

---

## 🇹🇷 Türkçe

### Proje Hakkında

Chimera, steganografi tabanlı bir C2 (Command & Control) araştırma platformudur. İletişim, AES-256-GCM ile şifrelenen verilerin PNG görsellerinin içine LSB (Least Significant Bit) tekniğiyle gizlenmesiyle gerçekleşir.

**Bileşenler:**
- **Sunucu:** Python — Textual TUI + aiohttp HTTP sunucu + SQLite
- **Ajan:** Go — HTTP istemci + komut yürütücü

### Mimari

```mermaid
graph LR
    A["Go Agent"] -->|"PNG + AES"| S["Python Server"]
    S --> DB["SQLite"]
    S --> TUI["TUI Dashboard"]
    A -->|"beacon / task / result"| S
```

### Özellikler

| Özellik | Durum |
|---------|-------|
| AES-256-GCM şifreleme | ✅ |
| LSB steganografi (PNG) | ✅ |
| Protokol v1 (nonce + timestamp) | ✅ |
| Replay koruması | ✅ |
| Rate limiting (IP bazlı) | ✅ |
| Görev kuyruk + state machine | ✅ |
| Ortam değişkenli anahtar yönetimi | ✅ |
| Textual TUI dashboard | ✅ |
| Taşıyıcı görüntü önbelleği | ✅ |

### Kurulum

#### Sunucu

```bash
cd server
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

#### Ajan

```bash
cd agent
go build -o chimera-agent .
```

### Yapılandırma

| Değişken | Açıklama | Zorunlu | Varsayılan |
|----------|----------|---------|------------|
| `CHIMERA_KEY` | AES-256 anahtar (64 hex karakter) | ✅ | — |
| `CHIMERA_HOST` | Sunucu bind adresi | ❌ | `0.0.0.0` |
| `CHIMERA_PORT` | Sunucu portu | ❌ | `8443` |
| `CHIMERA_SERVER` | Ajan: sunucu URL | ❌ | `http://127.0.0.1:8443` |
| `CHIMERA_INTERVAL` | Ajan: beacon aralığı | ❌ | `5s` |

### Anahtar Oluşturma

```bash
export CHIMERA_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))")
```

### Çalıştırma

```bash
# Sunucu
CHIMERA_KEY=$CHIMERA_KEY python -m chimera

# Ajan
CHIMERA_KEY=$CHIMERA_KEY ./chimera-agent -server http://127.0.0.1:8443
```

### Test

```bash
# Python testleri
cd server && CHIMERA_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))") python -m pytest tests/ -v

# Go testleri
cd agent && go test ./... -v -race
```

### Güvenlik Notları

- Anahtar asla kaynak kodda saklanmaz — yalnızca ortam değişkeni
- Tüm iletişim AES-256-GCM ile kimlik doğrulamalı şifreleme kullanır
- Nonce cache + zaman damgası ile replay saldırı koruması
- IP bazlı token bucket rate limiting

---

## 🇬🇧 English

### About

Chimera is a steganography-based C2 (Command & Control) research platform. Communication is encrypted with AES-256-GCM and concealed within PNG images using LSB (Least Significant Bit) steganography.

**Components:**
- **Server:** Python — Textual TUI + aiohttp HTTP server + SQLite
- **Agent:** Go — HTTP client + shell executor

### Architecture

```mermaid
graph LR
    A["Go Agent"] -->|"PNG + AES"| S["Python Server"]
    S --> DB["SQLite"]
    S --> TUI["TUI Dashboard"]
    A -->|"beacon / task / result"| S
```

### Features

| Feature | Status |
|---------|--------|
| AES-256-GCM encryption | ✅ |
| LSB steganography (PNG) | ✅ |
| Protocol v1 (nonce + timestamp) | ✅ |
| Replay protection | ✅ |
| Rate limiting (per-IP) | ✅ |
| Task queue + state machine | ✅ |
| Environment-based key management | ✅ |
| Textual TUI dashboard | ✅ |
| Carrier image caching | ✅ |

### Installation

#### Server

```bash
cd server
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

#### Agent

```bash
cd agent
go build -o chimera-agent .
```

### Configuration

| Variable | Description | Required | Default |
|----------|-------------|----------|---------|
| `CHIMERA_KEY` | AES-256 key (64 hex chars) | ✅ | — |
| `CHIMERA_HOST` | Server bind address | ❌ | `0.0.0.0` |
| `CHIMERA_PORT` | Server port | ❌ | `8443` |
| `CHIMERA_SERVER` | Agent: server URL | ❌ | `http://127.0.0.1:8443` |
| `CHIMERA_INTERVAL` | Agent: beacon interval | ❌ | `5s` |

### Key Generation

```bash
export CHIMERA_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))")
```

### Running

```bash
# Server
CHIMERA_KEY=$CHIMERA_KEY python -m chimera

# Agent
CHIMERA_KEY=$CHIMERA_KEY ./chimera-agent -server http://127.0.0.1:8443
```

### Testing

```bash
# Python tests
cd server && CHIMERA_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))") python -m pytest tests/ -v

# Go tests
cd agent && go test ./... -v -race
```

### Security Notes

- Keys are never stored in source code — environment variables only
- All communication uses AES-256-GCM authenticated encryption
- Replay attack protection via nonce cache + timestamp validation
- Per-IP token bucket rate limiting

---

## Protocol Flow

```
Agent                              Server
  │                                  │
  │ 1. Beacon (identity)             │
  │ ─── encrypt → embed → POST ───► │
  │                                  │ register/heartbeat
  │                                  │
  │ 2. Poll for tasks                │
  │ ─── GET /task/{id} ───────────► │
  │                                  │ lease command
  │ ◄─── encrypt → embed ────────── │
  │                                  │
  │ 3. Execute + send result         │
  │ ─── encrypt → embed → POST ───► │
  │                                  │ complete command
```

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md) for development setup and guidelines.

See [ARCHITECTURE.md](ARCHITECTURE.md) for technical architecture details.

## Roadmap

See [ROADMAP.md](ROADMAP.md) for planned features.

## License

[MIT](LICENSE)
