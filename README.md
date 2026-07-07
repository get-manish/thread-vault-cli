# THREAD VAULT CLI ◈ Cyberpunk Intelligence DM Console

![Python](https://img.shields.io/badge/Python-3.13%2B-blue?logo=python)
![Textual](https://img.shields.io/badge/Textual-TUI-00e5c8)
![HTTPX](https://img.shields.io/badge/HTTPX-0.27+-purple)
![Pydantic](https://img.shields.io/badge/Pydantic-2.7+-e92063)
![orjson](https://img.shields.io/badge/orjson-3.10+-ff6b35)
![Rich](https://img.shields.io/badge/Rich-Terminal%20UI-magenta)
![Typer](https://img.shields.io/badge/Typer-CLI-green)
![Playwright](https://img.shields.io/badge/Playwright-Chromium-2EAD33?logo=playwright)
![Ruff](https://img.shields.io/badge/Ruff-Linting-D7FF64)
![License](https://img.shields.io/badge/License-MIT-blue)

**Thread Vault CLI** is a terminal-based intelligence console written in Python using the modern **Textual** TUI framework. It provides a cyber-themed, fully responsive dashboard for auditing, inspecting, archiving, and programmatically unsending Direct Messages (DMs) from Instagram.

```
████████╗██╗  ██╗██████╗ ███████╗ █████╗ ██████╗
╚══██╔══╝██║  ██║██╔══██╗██╔════╝██╔══██╗██╔══██╗
   ██║   ███████║██████╔╝█████╗  ███████║██║  ██║
   ██║   ██╔══██║██╔══██╗██╔══╝  ██╔══██║██║  ██║
   ██║   ██║  ██║██║  ██║███████╗██║  ██║██████╔╝
   ╚═╝   ╚═╝  ╚═╝╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝╚═════╝
          ██╗   ██╗ █████╗ ██╗   ██╗██╗  ████████╗
          ██║   ██║██╔══██╗██║   ██║██║  ╚══██╔══╝
          ██║   ██║███████║██║   ██║██║     ██║
          ╚██╗ ██╔╝██╔══██║██║   ██║██║     ██║
           ╚████╔╝ ██║  ██║╚██████╔╝███████╗██║
            ╚═══╝  ╚═╝  ╚═╝ ╚═════╝ ╚══════╝╚═╝
```

Designed to deliver complete data privacy control, it fetches, filters, and processes Direct Messages locally in an offline SQLite database under strict **Session Data Isolation** rules, purging all cached items instantly upon logout or dashboard closure.

---

## ⚡ Main Features

- **🚀 Silent Multi-Boot Validation**: Automatically probes existing credentials behind the scenes on startup. Routes directly to the directory workspace on success, or clears stale credentials and transitions to a warning re-auth panel.
- **🧬 Dynamic Scoping Modes**:
  - **Mode A (Media Archive)**: Photo, Video, Voice Notes, disappearing media, and links. Automatically strips out textual/caption data.
  - **Mode B (Text & Unclassified)**: Text messages, fallback payloads, and unclassified type logs.
  - **Mode C (All Content)**: Complete, un-filtered conversation archival.
- **⚡ Asynchronous Concurrency Pipeline**: A parallel scraper worker and unsend worker executing concurrently over an `asyncio.Queue` pipeline.
- **⏳ Adaptive Rate-Limit backoff**: Expands backoff wait times dynamically with custom jitter and notifications routed directly to the dashboard's countdown progress bar.
- **🔒 Session Data Isolation**: Zero-persistence policy sweeps all scraped message rows, cursor indexes, and disk caches immediately upon exit or successful login.
- **📟 responsive ASCII Art & CSS**: Sleek glassmorphism gradients, status indicators, queue node visualizers, and cyberpunk styling.

---

## 📐 System Architecture

The following diagram illustrates how the system's presentation screens, core logic workers, networking clients, and databases interact:

```mermaid
flowchart TD
    subgraph UI Layer [TUI Screen Stack]
        VaultApp[app.py: VaultApp]
        Startup[screens/auth.py: StartupScreen]
        Auth[screens/auth.py: AuthScreen]
        Explorer[screens/explorer.py: ThreadExplorerScreen]
        Detail[screens/detail.py: ThreadDetailScreen]
        Dashboard[screens/review.py: ScrapeReviewScreen]
    end

    subgraph Core Logic Layer [Asynchronous Pipeline]
        ScraperWorker[pipeline.py: scrape_worker]
        Queue[asyncio.Queue]
        UnsendWorker[pipeline.py: unsend_worker]
        RLManager[pipeline.py: RateLimitManager]
    end

    subgraph Network Layer
        HTTP[http.py: IGHttpClient]
        Playwright[auth.py: start_gui_login]
    end

    subgraph Storage Layer
        DB[(db.py: SQLite / WAL)]
        Cache[(cache.py: JSON Cache)]
    end

    VaultApp --> Startup
    Startup -->|Validate Success| Explorer
    Startup -->|Validate Fail| Auth
    Auth -->|Authenticate| Explorer
    Explorer -->|Select Thread| Detail
    Detail -->|Select Scope Mode| Dashboard

    Dashboard -->|Spawn Worker| ScraperWorker
    Dashboard -->|Spawn Worker| UnsendWorker

    ScraperWorker -->|Push filtered messages| Queue
    Queue -->|Consume messages| UnsendWorker
    ScraperWorker -->|API Calls| HTTP
    UnsendWorker -->|API Calls| HTTP

    ScraperWorker -->|Archival write| DB
    UnsendWorker -->|Mark deleted| DB
    UnsendWorker -->|Wait on Limit| RLManager

    Explorer -->|Read Directory| Cache
    HTTP -->|Save Cookie| Cache
```

---

## 📥 Installation

Ensure you have **Python 3.14+** and **uv** installed.

1. **Clone the repository**:
   ```bash
   git clone https://github.com/grep-many/thread-vault-cli.git
   cd thread-vault-cli
   ```
2. **Synchronize dependencies**:
   ```bash
   uv sync
   ```
3. **Install Chromium browser for GUI Login** (Playwright one-time dependency):
   ```bash
   uv run playwright install --with-deps chromium
   ```

---

## 📟 Usage Guide

### Launching the Console

Run the main script through the python module:

```bash
uv run python -m app
```

### 🗝️ Authentication

- **Browser Authentication**: Press `A` or click `Launch Browser`. A Chromium browser window opens automatically. Log in to your Instagram account. The background capturer polls context cookies every 800ms, detects `sessionid` and `csrftoken` cookies, writes them atomically to `cache/session.json`, and shuts the browser.
- **Session ID Authentication**: Press `B` or click `Paste Session ID`. Paste the `sessionid` cookie value retrieved from your web browser's DevTools console and press ENTER.

### 🕹️ Interface Controls

| Key / Shortcut      | Screen Context       | Description                                                |
| :------------------ | :------------------- | :--------------------------------------------------------- |
| **`ctrl + c`**      | Global               | Immediately quit the application.                          |
| **`escape`**        | Screen Stack         | Return to the previous screen.                             |
| **`r`**             | Thread Explorer      | Reload the thread directory list fresh from the IG API.    |
| **`ctrl + f`**      | Explorer / Dashboard | Focus the target search bar.                               |
| **`1` / `2` / `3`** | Scope Selector       | Choose Mode A, B, or C respectively.                       |
| **`p`**             | Scrape Dashboard     | Start the Automatic Parallel Pipeline (Scrape + Unsend).   |
| **`s`**             | Scrape Dashboard     | Manually scrape conversation targets.                      |
| **`u`**             | Scrape Dashboard     | Manually unsend checked messages in target table.          |
| **`space`**         | Scrape Dashboard     | Toggle selection on the highlighted table row.             |
| **`ctrl + a`**      | Scrape Dashboard     | Select or clear all filtered table items.                  |
| **`x`**             | Scrape Dashboard     | Reset pagination cursors to start re-scraping from page 1. |

---

## 📂 Project Directory Structure

```
thread-vault-cli/
├── app/
│   ├── __init__.py
│   ├── __main__.py          # Entrypoint: executes VaultApp().run()
│   ├── config/
│   │   └── settings.py      # App constants, rate limits, and paths
│   ├── core/
│   │   ├── auth.py          # Session validation & Playwright GUI capture
│   │   ├── cache.py         # Atomic file I/O & temp swapping
│   │   ├── db.py            # SQLite WAL schemas & transaction methods
│   │   ├── http.py          # Async IG HTTP client (429 & expired handling)
│   │   ├── pipeline.py      # Async scrape/unsend workers & RateLimitManager
│   │   └── unsend.py        # Thin shim for unsend workers (back-compat)
│   ├── models/
│   │   └── schemas.py       # Pydantic models & dataclass progress metrics
│   └── tui/
│       ├── __init__.py
│       ├── app.py           # VaultApp root textual controller
│       ├── dashboard.py     # Screens proxy and re-export layer
│       ├── helpers.py       # Datetime humanizer & DB size calculators
│       ├── messages.py      # Async internal message triggers
│       ├── theme.py         # Custom CSS cyberpunk neon themes
│       ├── screens/         # TUI Screen modules
│       │   ├── auth.py      # StartupScreen & AuthScreen controls
│       │   ├── detail.py    # ThreadDetailScreen Mode selector
│       │   ├── explorer.py  # ThreadExplorerScreen directory
│       │   └── review.py    # ScrapeReviewScreen multi-panel console
│       └── widgets/         # Custom Textual UI components
│           ├── common.py    # SessionStatus, QueueMonitor, RL widgets
│           ├── logo.py      # Responsive ASCII logo selector
│           └── thread_list.py # Consistent rich typography thread listing
├── test/
│   ├── test_auth_flow.py    # Startup boot sequence tests
│   ├── test_cache.py        # File I/O tests
│   ├── test_lifecycle.py    # Data isolation & purge lifecycle tests
│   ├── test_network_and_workers.py # HTTP, unsend worker, and backoff tests
│   └── test_scraping_modes.py # Mode filters and https://www.google.com/crecurrent text cleansers
├── assets/
│   └── logo.txt             # Original backup ASCII banner
├── cache/                   # gitignored runtime directory for caches
├── data/                    # gitignored SQLite database folder
├── pyproject.toml           # Project settings & python metadata
└── uv.lock                  # Lock file representing exact dependencies
```

---

## 🧪 Testing Suite

We maintain a high-quality, completely offline automated test suite using `pytest` and `anyio`.

```bash
# Run the entire test suite (23 tests)
uv run pytest
```

---

## 🛠️ Troubleshooting & FAQ

### FAQ

#### Q: Where is my scraped data stored?

**A**: Scraped messages are stored locally in `data/vault.db` and _never_ uploaded to external servers. They are fully deleted from your filesystem when you log out or exit the Scraping Dashboard.

#### Q: How do I export my scraped history before exiting?

**A**: By design, Thread Vault CLI enforces strict **Session Data Isolation** and automatically sweeps all data upon exit. If you require backing up data permanently, you can extract the target rows directly from the SQLite database at `data/vault.db` _prior_ to exiting the dashboard, or export items from your console.

#### Q: Playwright fails with "Executable doesn't exist"?

**A**: Run `uv run playwright install chromium` to fetch the Chromium browser.

### Troubleshooting

- **Database Locks**: If you get `database is locked` error logs, verify that no other instance of Thread Vault CLI is running. We utilize WAL mode (`PRAGMA journal_mode=WAL`) to minimize locking, but concurrent threads writing to a single SQLite database will serialize writes.
- **Session Expired Warnings**: If the console forces a re-auth immediately after loading, your Instagram credentials have expired or been revoked. Use Browser Login to establish a fresh cookie context.

---

## 🤝 Contributing

Contributions are highly appreciated! Please review the developer guidelines in `developer_documentation.md` prior to submitting code.

1. Fork the Project.
2. Create your Feature Branch (`git checkout -b feature/CoolFeature`).
3. Commit your Changes (`git commit -m 'feat: Add CoolFeature'`).
4. Push to the Branch (`git push origin feature/CoolFeature`).
5. Open a Pull Request.

---

## 📄 License

Distributed under the MIT License. See `LICENSE` for more information.
