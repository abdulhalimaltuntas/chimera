# Roadmap

## v1.1 — Security Hardening
- [ ] Command allowlist/policy engine
- [ ] Output size limits
- [ ] Payload size validation middleware
- [ ] Key rotation (dual-key decrypt grace period)
- [ ] Health endpoint (`/healthz`)

## v1.2 — Architecture Modernization
- [ ] Service layer extraction (BeaconService, CommandService, ResultService)
- [ ] Event bus for TUI decoupling
- [ ] Go executor interface with sandbox option
- [ ] Database migration versioning
- [ ] Structured logging (structlog + slog)

## v1.3 — Performance & Observability
- [ ] Carrier image pool (random selection per-request)
- [ ] Stego pipeline optimization (numpy batch)
- [ ] Prometheus metrics endpoint
- [ ] OpenTelemetry distributed tracing
- [ ] Adaptive polling with server hints
- [ ] Load testing harness (100 concurrent agents)

## v2.0 — Platform Evolution
- [ ] Multi-stage Dockerfiles
- [ ] PostgreSQL support
- [ ] Web dashboard alternative to TUI
- [ ] Agent plugin system
- [ ] mTLS transport
