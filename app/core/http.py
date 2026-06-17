"""app/core/http.py — Async Instagram HTTP client."""
from __future__ import annotations

import random
import string
from typing import Callable

import httpx

from app.config.settings import APP_ID, BASE_URL, USER_AGENT


class SessionExpiredError(Exception):
    pass


def _csrf() -> str:
    return "".join(random.choices(string.ascii_letters + string.digits, k=32))


class IGHttpClient:
    """
    Async httpx client with IG headers.
    Mirrors Node igRequest(): random csrf per call, html→SessionExpiredError,
    429→rate-limited dict, network error→{"status":"fail"}.
    """

    def __init__(
        self,
        session_id : str,
        user_pk    : str,
        relogin_cb : Callable[[], str] | None = None,
    ):
        self.session_id = session_id
        self.user_pk    = user_pk
        self._relogin   = relogin_cb
        self._client: httpx.AsyncClient | None = None

    def _headers(self, csrf: str) -> dict:
        return {
            "User-Agent"  : USER_AGENT,
            "X-IG-App-ID" : APP_ID,
            "X-CSRFToken" : csrf,
            "Cookie"      : (
                f"sessionid={self.session_id}; "
                f"ds_user_id={self.user_pk}; "
                f"csrftoken={csrf}"
            ),
            "Accept"      : "application/json, text/plain, */*",
            "Referer"     : f"{BASE_URL}/",
        }

    async def __aenter__(self) -> "IGHttpClient":
        self._client = httpx.AsyncClient(
            base_url=BASE_URL,
            timeout=httpx.Timeout(30.0),
            follow_redirects=True,
            limits=httpx.Limits(max_connections=5, max_keepalive_connections=3),
        )
        return self

    async def __aexit__(self, *_) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None

    async def request(self, url: str, method: str = "GET", body: dict | None = None) -> dict:
        assert self._client
        csrf    = _csrf()
        headers = self._headers(csrf)
        if body:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        try:
            r  = await self._client.request(method, url, data=body, headers=headers)
            ct = r.headers.get("content-type", "")
            if "text/html" in ct or r.status_code in (401, 403):
                raise SessionExpiredError(f"HTML response (status={r.status_code})")
            if r.status_code == 429:
                return {"status": "fail", "_rate_limited": True}
            return r.json()
        except SessionExpiredError:
            if self._relogin:
                new_sid         = self._relogin()
                self.session_id = new_sid
                self.user_pk    = new_sid.split(":")[0] if ":" in new_sid else ""
                return await self.request(url, method, body)
            raise
        except (httpx.TimeoutException, httpx.ConnectError, httpx.RequestError):
            return {"status": "fail"}

    async def get(self, url: str) -> dict:
        return await self.request(url)

    async def post(self, url: str, body: dict | None = None) -> dict:
        return await self.request(url, "POST", body)
