# Support

## Getting Help

- **Documentation**: See [ARCHITECTURE.md](ARCHITECTURE.md) for technical details
- **Issues**: Open a [GitHub Issue](../../issues) for bugs or feature requests
- **Discussions**: Use [GitHub Discussions](../../discussions) for questions

## Frequently Asked Questions

### How do I generate a valid CHIMERA_KEY?

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

or

```bash
openssl rand -hex 32
```

### The server exits with "FATAL: environment variable CHIMERA_KEY is required"

Set the `CHIMERA_KEY` environment variable with a 64-character hex string (32 bytes):

```bash
export CHIMERA_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))")
```

### The agent cannot connect to the server

1. Verify both server and agent use the same `CHIMERA_KEY`
2. Check the server URL: `CHIMERA_SERVER=http://<host>:<port>`
3. Ensure the server is running and the port is accessible

## Response Times

- **Bug reports**: Acknowledged within 72 hours
- **Feature requests**: Reviewed within 1 week
- **Security issues**: See [SECURITY.md](SECURITY.md)
