# Changelog

## [0.1.3] - 2026-12-28

### Security & Maintenance

- Upgrade Inspect AI to 0.3.298, MCP to 2.4.1, OpenAI to 3.76.1, Ruff to
  0.17.8, mypy to 2.5.0, and locked transitive dependencies (`aiohttp` 3.14.5,
  `certifi` 2026.11.20, `fsspec` 2026.6.0, `multidict` 7.3.0,
  `opentelemetry-api` 1.46.2, `pyjwt` 2.15.1, `semver` 3.2.2, `soupsieve`
  4.1.6, `urllib3` 2.8.1) to remediate all 55 open Dependabot security alerts.
- Update SHA-pinned GitHub Actions (`actions/setup-python` v7.1.0,
  `astral-sh/setup-uv` v10.4.0, `github/codeql-action` v4.39.3,
  `actions/dependency-review-action` v5.0.1).
- Update `tests/test_repository_automation.py` to assert full 40-char SHA
  pinning and CodeQL init/analyze revision parity without hardcoding stale
  action SHAs.

## [0.1.2] - 2026-08-31

### Maintenance

- Upgrade Inspect AI to 0.3.260, MCP to 2.1.1, mypy to 2.3.1, Ruff to 0.16.5,
  and OpenAI to 3.5.0.
- Refresh CodeQL init/analyze actions to the immutable v4.37.9 revision.
- MCP 2.1.1 is supported through Inspect AI 0.3.260; the older 0.3.249 pair
  fails because it imports the removed `mcp.McpError` symbol.

## [0.1.1] - 2026-08-31

### Security

- Upgrade MCP to 1.28.1 and cryptography to 50.0.1 to resolve high-severity
  dependency advisories.
