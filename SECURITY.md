# Security Policy

## Supported Versions

| Version | Supported |
|---------|-----------|
| 1.x     | ✅        |
| < 1.0   | ❌        |

## Reporting a Vulnerability

**Do NOT open a public issue for security vulnerabilities.**

Instead, please report security vulnerabilities by emailing the maintainers directly.

Include the following in your report:

1. Description of the vulnerability
2. Steps to reproduce
3. Potential impact
4. Suggested fix (if any)

We will acknowledge receipt within 48 hours and provide a timeline for resolution.

## Security Practices

- All encryption keys are loaded from environment variables — never hardcoded
- AES-256-GCM authenticated encryption for all agent-server communication
- Replay protection via nonce cache and timestamp validation
- Per-IP rate limiting on all endpoints
- Protocol v1 versioned envelopes with nonce and timestamp fields
- No secrets in logs, error messages, or version control
- Dependency updates monitored via Dependabot

## Responsible Disclosure

We follow a coordinated disclosure process. After a fix is released, we will
publish a security advisory with credit to the reporter (if desired).
