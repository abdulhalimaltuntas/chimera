# Contributing to Chimera

Thank you for your interest in contributing to Chimera!

## Development Setup

### Server (Python)

```bash
cd server
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### Agent (Go)

```bash
cd agent
go mod download
```

## Code Standards

- **Python**: Type hints required. Format with `ruff format`. Lint with `ruff check`.
- **Go**: Format with `gofmt`. Lint with `golangci-lint run`.
- **No comments** in source code.
- **No hardcoded secrets** — all sensitive values via environment variables.

## Branching Strategy

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Commit with conventional commits: `feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`
4. Push and open a Pull Request

## Testing

```bash
# Python
cd server && python -m pytest tests/ -v --cov=chimera

# Go
cd agent && go test ./... -v -race -coverprofile=coverage.out
```

All tests must pass before merge. Coverage should not decrease.

## Pull Request Checklist

- [ ] Tests added/updated
- [ ] No comments in source code
- [ ] Type hints on all Python functions
- [ ] Error wrapping in Go (`fmt.Errorf("context: %w", err)`)
- [ ] No hardcoded secrets
- [ ] Documentation updated if applicable

## Reporting Issues

Use the GitHub issue templates for bug reports and feature requests.

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
