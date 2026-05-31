"""core/auth.py — Auth coordinator: manual or strict pywebview GUI."""
from __future__ import annotations
import logging
import threading
import time
from typing import Optional

from app.core.models import Session
from app.infra.cache import load_session, save_session

logger = logging.getLogger("vault.auth")

_JS_COOKIE_EXTRACT = """
(function() {
    try {
        var c = document.cookie;
        var sm = c.match(/sessionid=([^;]+)/);
        var cm = c.match(/csrftoken=([^;]+)/);
        return JSON.stringify({
            sessionid: sm ? sm[1] : null,
            csrftoken:  cm ? cm[1] : null
        });
    } catch(e) { return JSON.stringify({sessionid:null,csrftoken:null}); }
})();
"""


def load_cached_session() -> Optional[Session]:
    data = load_session()
    if data and data.get("session_id"):
        return Session(**data)
    return None


def manual_auth(session_str: str) -> Session:
    """Validate and persist a raw sessionid string."""
    session_str = session_str.strip()
    if not session_str:
        raise ValueError("Session ID cannot be empty.")
    session = Session.from_session_id(session_str)
    save_session(session.model_dump())
    logger.info("Manual session persisted pk=%s", session.user_pk)
    return session


def gui_auth() -> Session:
    """
    Open pywebview window, poll for Instagram session cookie.
    Hard-fails if pywebview is not installed — NO fallback.
    """
    try:
        import webview  # type: ignore
    except ImportError:
        raise ImportError(
            "\n[GUI AUTH] pywebview is not installed.\n"
            "Install it with:\n\n"
            "    uv sync --extra gui\n\n"
            "Then re-run the application."
        )

    result: dict[str, Optional[str]] = {"sessionid": None, "csrftoken": None}
    stop_event = threading.Event()
    window_ref: list = []

    def _poll(window) -> None:
        deadline = time.time() + 300  # 5 min max
        while time.time() < deadline and not stop_event.is_set():
            try:
                import json as _json
                raw = window.evaluate_js(_JS_COOKIE_EXTRACT)
                if raw:
                    data = _json.loads(raw)
                    if data.get("sessionid"):
                        result.update(data)
                        stop_event.set()
                        window.destroy()
                        return
            except Exception as exc:
                logger.debug("WebView poll error: %s", exc)
            time.sleep(1.0)
        stop_event.set()

    def _on_loaded():
        if window_ref:
            t = threading.Thread(target=_poll, args=(window_ref[0],), daemon=True)
            t.start()

    window = webview.create_window(
        "THREAD-VAULT AUTH — Instagram Login",
        "https://www.instagram.com/accounts/login/",
        width=540, height=720, resizable=False,
    )
    window_ref.append(window)
    window.events.loaded += _on_loaded

    webview.start()  # blocks until window closes

    if not result["sessionid"]:
        raise RuntimeError(
            "GUI authentication failed — no session cookie captured.\n"
            "Please log in fully before the window closes."
        )

    session = Session(
        session_id=result["sessionid"],
        csrf_token=result.get("csrftoken") or "",
        user_pk=(result["sessionid"].split(":")[0]
                 if ":" in result["sessionid"] else ""),
    )
    save_session(session.model_dump())
    logger.info("GUI session persisted pk=%s", session.user_pk)
    return session
