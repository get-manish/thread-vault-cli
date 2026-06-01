# THREAD-VAULT-CLI v2.0 — Cyberpunk Instagram DM Vault

## Install & Run

```bash
uv sync
uv run python -m thread_vault_cli
```

For GUI auth (pywebview):
```bash
uv sync --extra gui
uv run python -m thread_vault_cli
```

## Keyboard Shortcuts (TUI)

| Key    | Action                        |
|--------|-------------------------------|
| i      | Sync inbox from Instagram     |
| Enter  | Open selected thread          |
| s      | Scrape thread messages        |
| d      | Delete (unsend) messages      |
| Escape | Back to thread list           |
| r      | Refresh                       |
| q      | Quit                          |
