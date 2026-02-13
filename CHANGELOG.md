# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2025-02-13

### Added
- Environment-based key management (`CHIMERA_KEY` hex, fail-fast validation)
- Protocol v1 versioned envelope (nonce, timestamp, payload)
- Replay protection via NonceCache + timestamp window validation
- Rate limiting middleware (per-IP token bucket)
- Request logging middleware (method, path, status, latency)
- Task state machine (PENDING → DISPATCHED → ACKED → RUNNING → COMPLETED/FAILED/DEAD_LETTER)
- Lease-based command dispatch with configurable timeout
- Carrier image caching (server + agent, generated once at startup)
- Go agent config package (`config.Load()` from env vars)
- Agent protocol v1 envelope for beacon and result messages
- Backward-compatible task parsing (v1 envelope + legacy JSON)
- Comprehensive test suites (config, protocol, middleware, client)
- GitHub community files (LICENSE, CONTRIBUTING, SECURITY, etc.)
- CI/CD pipeline (GitHub Actions)
- Bilingual README (TR + EN)

### Changed
- Server requires `CHIMERA_KEY` environment variable (no fallback key generation)
- Agent requires `CHIMERA_KEY` environment variable (no hardcoded default key)
- `ServerConfig` drives all configuration via environment variables
- Middleware stack wired into aiohttp application

### Fixed
- `lease_command` double increment bug (attempt_count incremented once per lease)
- Expired lease recovery no longer counts as new attempt

### Removed
- All source code comments
- Hardcoded default key (`ChimeraDefaultKey!32bytesLong!!`)
- Per-request carrier image generation
