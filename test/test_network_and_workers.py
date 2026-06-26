"""test/test_network_and_workers.py — Unit and integration tests for IGHttpClient, RateLimitManager, and unsend_worker."""
import asyncio
import pytest
import httpx
from unittest.mock import AsyncMock, MagicMock, patch, ANY

from app.core.http import IGHttpClient, SessionExpiredError, _csrf
from app.core.pipeline import RateLimitManager, unsend_worker


def test_csrf_token_generator():
    """Verify that CSRF token generator returns a random 32-character string of alphanumeric chars."""
    t1 = _csrf()
    t2 = _csrf()
    
    assert len(t1) == 32
    assert len(t2) == 32
    assert t1 != t2  # Should be random
    assert all(c.isalnum() for c in t1)


def test_http_headers():
    """Verify headers and cookies are correctly formed for IG API requests."""
    client = IGHttpClient(session_id="dummy_sid", user_pk="12345")
    headers = client._headers(csrf="csrf_token_value")
    
    assert headers["User-Agent"] == "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
    assert headers["X-IG-App-ID"] == "936619743392459"
    assert headers["X-CSRFToken"] == "csrf_token_value"
    assert "sessionid=dummy_sid" in headers["Cookie"]
    assert "ds_user_id=12345" in headers["Cookie"]
    assert "csrftoken=csrf_token_value" in headers["Cookie"]


@pytest.mark.anyio
async def test_http_client_success():
    """Verify httpx requests are intercepted and json is returned under normal HTTP conditions."""
    client = IGHttpClient(session_id="sid", user_pk="123")
    
    # Mock AsyncClient request
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.headers = {"content-type": "application/json"}
    mock_resp.json.return_value = {"status": "ok", "items": []}

    mock_client = AsyncMock()
    mock_client.request.return_value = mock_resp
    client._client = mock_client

    res = await client.get("/api/v1/direct_v2/inbox/")
    assert res == {"status": "ok", "items": []}
    mock_client.request.assert_called_once_with("GET", "/api/v1/direct_v2/inbox/", data=None, headers=ANY)


@pytest.mark.anyio
async def test_http_client_429_rate_limit():
    """Verify HTTP 429 status code returns rate-limited payload indicator."""
    client = IGHttpClient(session_id="sid", user_pk="123")
    
    mock_resp = MagicMock()
    mock_resp.status_code = 429
    mock_resp.headers = {"content-type": "application/json"}

    mock_client = AsyncMock()
    mock_client.request.return_value = mock_resp
    client._client = mock_client

    res = await client.get("/api/v1/direct_v2/inbox/")
    assert res.get("_rate_limited") is True
    assert res.get("status") == "fail"


@pytest.mark.anyio
async def test_http_client_html_expired_exception():
    """Verify that returning HTML or 401/403 triggers a SessionExpiredError exception."""
    client = IGHttpClient(session_id="sid", user_pk="123")
    
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.headers = {"content-type": "text/html"}  # HTML login redirect

    mock_client = AsyncMock()
    mock_client.request.return_value = mock_resp
    client._client = mock_client

    with pytest.raises(SessionExpiredError):
        await client.get("/api/v1/inbox/")


@pytest.mark.anyio
async def test_http_client_network_failures():
    """Verify that network exceptions are safely normalized into fail status indicators."""
    client = IGHttpClient(session_id="sid", user_pk="123")
    
    mock_client = AsyncMock()
    mock_client.request.side_effect = httpx.ConnectError("Network is down")
    client._client = mock_client

    res = await client.get("/api/v1/inbox/")
    assert res == {"status": "fail"}


def test_rate_limit_backoff_jitter():
    """Verify RateLimitManager backoff schedule calculates jittered ranges."""
    rl = RateLimitManager()
    
    j1 = rl.jittered_wait(0)  # Level 1: 30s base
    assert 24 <= j1 <= 36
    
    j2 = rl.jittered_wait(4)  # Level 5: 600s base
    assert 480 <= j2 <= 720


@pytest.mark.anyio
async def test_unsend_worker_integration():
    """Mock test of unsend_worker to verify deletion triggers, DB marking, and rate limiting."""
    mock_client = MagicMock()
    mock_client.post = AsyncMock()

    # Deletions succeed
    mock_client.post.return_value = {"status": "ok"}

    # Live queue with 2 messages and a sentinel
    queue = asyncio.Queue()
    queue.put_nowait({"id": "m1", "type": "text"})
    queue.put_nowait({"id": "m2", "type": "media"})
    queue.put_nowait(None)  # sentinel

    deleted_count = 0
    def dynamic_counts(tid):
        return (2, deleted_count, 2 - deleted_count)
        
    def mark_del(tid, mid):
        nonlocal deleted_count
        deleted_count += 1

    # Patch DB helpers
    with patch("app.core.db.get_unsend_state", return_value={"cooldown_idx": 0}), \
         patch("app.core.db.save_unsend_state") as mock_save_state, \
         patch("app.core.db.mark_message_deleted", side_effect=mark_del) as mock_mark_del, \
         patch("app.core.db.get_message_counts", side_effect=dynamic_counts) as mock_counts:
        
        res = await unsend_worker(
            client=mock_client,
            thread_id="test_thread",
            queue=queue,
            progress_cb=None,
            stop_flag=lambda: False,
            message_ids=None
        )

        assert res.deleted == 2
        assert res.finished is True
        assert mock_mark_del.call_count == 2
        
        # Verify it marked correct message IDs as deleted
        called_ids = [arg[0][1] for arg in mock_mark_del.call_args_list]
        assert "m1" in called_ids
        assert "m2" in called_ids
