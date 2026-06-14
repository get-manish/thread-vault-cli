"""app/core/auth.py — Authentication: manual, playwright GUI, session validation.

Playwright approach (replaces pywebview):
  - Opens a headed Chromium window via playwright
  - Runs in a background THREAD (playwright sync API is thread-safe)
  - Does NOT block the Textual event loop
  - Polls document.cookie every 800ms until sessionid appears
  - Writes session to cache/session.json
  - Works on Linux/macOS/Windows with one command: uv run playwright install chromium

Session validation:
  - On startup, if session.json exists, hit /api/v1/accounts/current_user/
  - Success → show "Continue as @username" with Logout option
  - Fail → clear session, prompt re-auth
"""
from __future__ import annotations

import threading
import time
from typing import Optional

from app.config.settings import (
    BASE_URL, BROWSER_TIMEOUT_S, COOKIE_POLL_MS, LOGIN_URL
)
from app.core.cache import (
    clear_session, load_session_raw, save_session_raw
)
from app.models.schemas import SessionModel


# ── Persistence ───────────────────────────────────────────────────────────────

def load_cached_session() -> Optional[SessionModel]:
    data = load_session_raw()
    if data and data.get("session_id"):
        return SessionModel(**data)
    return None


def persist_session(session: SessionModel) -> None:
    save_session_raw(session.model_dump())


def logout() -> None:
    clear_session()


# ── Session validation ────────────────────────────────────────────

# Lightweight probe URL: first inbox page only.
# Using inbox (not /accounts/current_user/) confirms the session can
# actually retrieve DMs — not just that auth cookies are structurally valid.
_INBOX_PROBE = f"{BASE_URL}/api/v1/direct_v2/inbox/?limit=1"


async def validate_session(session: SessionModel) -> Optional[SessionModel]:
    """
    Validate by probing the inbox API (first page, limit=1).

    This is more reliable than hitting /accounts/current_user/ because:
      - It confirms the session can actually fetch message data.
      - It avoids URL-based validation that may return stale cached responses.
      - It is lightweight (single request, minimal payload).

    Returns an enriched SessionModel (with username if discoverable) on success,
    or None if the session is expired / revoked.
    """
    from app.core.http import IGHttpClient
    try:
        async with IGHttpClient(session.session_id, session.user_pk) as client:
            data = await client.get(_INBOX_PROBE)

            # A dead session returns {"status": "fail"} or triggers SessionExpiredError
            # (caught by the client and normalised to {"status": "fail"}).
            if data.get("status") == "fail" or "inbox" not in data:
                return None

            # Try to extract username + pk from the viewer field.
            # The inbox response includes a "viewer" block with account info.
            viewer   = data.get("viewer") or {}
            username = viewer.get("username", session.username or "")
            user_pk  = str(viewer.get("pk") or session.user_pk)

            return SessionModel(
                session_id=session.session_id,
                csrf_token=session.csrf_token,
                user_pk   =user_pk,
                username  =username,
            )
    except Exception:
        return None


# ── Manual login ──────────────────────────────────────────────────────────────

def manual_login(raw: str) -> SessionModel:
    sid = raw.strip()
    if not sid:
        raise ValueError("sessionid cannot be empty.")
    s = SessionModel.from_sid(sid)
    persist_session(s)
    return s


# ── Playwright GUI login ───────────────────────────────────────────────────────

class _PlaywrightLogin:
    """
    Opens a headed Chromium window via playwright sync API.
    Runs in a background thread — never blocks the Textual event loop.
    """

    def __init__(self) -> None:
        self.session: Optional[SessionModel] = None
        self.error  : Optional[str]          = None
        self._done  = threading.Event()

    def run_in_thread(self) -> None:
        t = threading.Thread(target=self._run, daemon=True)
        t.start()

    def wait(self, timeout: float = BROWSER_TIMEOUT_S + 5) -> bool:
        """Block caller thread until done or timeout. Returns True on success."""
        return self._done.wait(timeout=timeout) and self.session is not None

    def _run(self) -> None:
        try:
            self.session = _do_playwright_login()
        except Exception as exc:
            self.error = str(exc)
        finally:
            self._done.set()


def _do_playwright_login() -> SessionModel:
    """
    Core playwright login flow.
    Opens Chromium headed, waits for sessionid cookie, returns session.
    Raises on timeout or missing playwright browser.
    """
    from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(
                headless=False,
                args=[
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--window-size=480,720",
                    "--window-position=720,180",
                ],
            )
        except Exception as exc:
            if "Executable doesn't exist" in str(exc) or "not found" in str(exc).lower():
                raise RuntimeError(
                    "Playwright browser not installed.\n"
                    "Run:  uv run playwright install chromium"
                ) from exc
            raise

        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 Chrome/121 Safari/537.36"
            ),
            viewport={"width": 480, "height": 700},
        )
        page = context.new_page()

        # Navigate to login
        page.goto(LOGIN_URL, wait_until="domcontentloaded")

        session_id : Optional[str] = None
        csrf_token : str           = ""
        deadline   = time.time() + BROWSER_TIMEOUT_S

        while time.time() < deadline:
            # Check if browser was closed by user
            if browser.is_connected() is False:
                break

            try:
                cookies = context.cookies()
            except Exception:
                break

            for c in cookies:
                if c["name"] == "sessionid" and c["value"]:
                    session_id = c["value"]
                if c["name"] == "csrftoken" and c["value"]:
                    csrf_token = c["value"]

            if session_id:
                break

            time.sleep(COOKIE_POLL_MS / 1000)

        try:
            browser.close()
        except Exception:
            pass

    if not session_id:
        raise RuntimeError(
            "No session cookie captured. "
            "Did you log in before closing the browser window?"
        )

    s = SessionModel(
        session_id=session_id,
        csrf_token=csrf_token,
        user_pk   =session_id.split(":")[0] if ":" in session_id else "",
    )
    persist_session(s)
    return s


def start_gui_login() -> _PlaywrightLogin:
    """Launch GUI login in background thread. Returns handle to check status."""
    login = _PlaywrightLogin()
    login.run_in_thread()
    return login
