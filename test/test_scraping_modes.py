"""test/test_scraping_modes.py — Unit and integration tests for scraping modes and logic."""
import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.models.schemas import FilterSet, MEDIA_TYPES
from app.core.pipeline import (
    ScrapedMessageItem,
    strip_text_and_captions,
    scrape_worker
)


def test_scraped_message_item_wrapper():
    """Verify that ScrapedMessageItem correctly maps is_sent_by_viewer to sent_by_current_user."""
    item1 = ScrapedMessageItem({"is_sent_by_viewer": True, "item_type": "text"})
    item2 = ScrapedMessageItem({"is_sent_by_viewer": False, "item_type": "media"})
    item3 = ScrapedMessageItem({"item_type": "link"})

    assert item1.sent_by_current_user is True
    assert item2.sent_by_current_user is False
    assert item3.sent_by_current_user is False

    # Check that standard dict access and mutation works flawlessly
    assert item1["item_type"] == "text"
    item1["custom"] = "val"
    assert item1["custom"] == "val"


def test_strip_text_and_captions():
    """Verify that strip_text_and_captions recursively removes all textual fields."""
    payload = {
        "item_id": "123",
        "item_type": "media",
        "text": "Hello world",
        "caption": "This is a caption",
        "media": {
            "caption_text": "Nested caption",
            "url": "https://example.com/img.jpg",
            "metadata": {
                "text": "deep text",
            }
        },
        "tags": [{"text": "tag1"}, {"name": "tag2"}]
    }

    strip_text_and_captions(payload)

    # Top-level checks
    assert "text" not in payload
    assert "caption" not in payload
    assert payload["item_id"] == "123"
    assert payload["item_type"] == "media"

    # Nested checks
    assert "caption_text" not in payload["media"]
    assert "text" not in payload["media"]["metadata"]
    assert payload["media"]["url"] == "https://example.com/img.jpg"

    # List checks
    assert "text" not in payload["tags"][0]
    assert payload["tags"][1]["name"] == "tag2"


def test_filter_set_logic():
    """Verify that FilterSet correctly implements Mode A, Mode B, and Mode C type filtering."""
    # Mode A: media types only
    fset_a = FilterSet(mode="A", enabled=set(MEDIA_TYPES))
    assert fset_a.is_enabled("media") is True
    assert fset_a.is_enabled("placeholder") is True
    assert fset_a.is_enabled("text") is False
    assert fset_a.is_enabled("unknown_type") is False

    # Mode B: media types + text
    fset_b = FilterSet(mode="B", enabled=set(MEDIA_TYPES) | {"text"})
    assert fset_b.is_enabled("media") is True
    assert fset_b.is_enabled("placeholder") is True
    assert fset_b.is_enabled("text") is True
    assert fset_b.is_enabled("reaction") is False

    # Mode C: all types
    fset_c = FilterSet(mode="C")
    assert fset_c.is_enabled("media") is True
    assert fset_c.is_enabled("text") is True
    assert fset_c.is_enabled("reaction") is True
    assert fset_c.is_enabled("future_type_xyz") is True


@pytest.mark.anyio
async def test_scrape_worker_filtering_integration():
    """Mock test of scrape_worker to verify filtering, sent-status validation, and Mode A cleaning."""
    mock_client = MagicMock()
    mock_client.get = AsyncMock()

    # Define fake API response containing messages
    mock_client.get.return_value = {
        "status": "ok",
        "thread": {
            "items": [
                # 1. Sent by current user, media type (should keep, strip text in Mode A)
                {
                    "item_id": "1",
                    "item_type": "media",
                    "is_sent_by_viewer": True,
                    "text": "Caption text",
                    "media": {"url": "http://img.jpg"}
                },
                # 2. Sent by current user, text type (should skip in Mode A, keep in Mode B/C)
                {
                    "item_id": "2",
                    "item_type": "text",
                    "is_sent_by_viewer": True,
                    "text": "Hello world"
                },
                # 3. Sent by someone else, media type (should skip always)
                {
                    "item_id": "3",
                    "item_type": "media",
                    "is_sent_by_viewer": False,
                    "text": "Not my message"
                },
                # 4. Sent by current user, placeholder type (should keep in Mode A/B/C)
                {
                    "item_id": "4",
                    "item_type": "placeholder",
                    "is_sent_by_viewer": True,
                    "text": "Placeholder message"
                }
            ],
            "oldest_cursor": "0"
        }
    }

    # Patch database functions so we don't hit the real SQLite file
    with patch("app.core.db.get_scrape_state", return_value={"cursor": None, "finished": False}), \
         patch("app.core.db.save_scrape_state") as mock_save_state, \
         patch("app.core.db.insert_message", return_value=True) as mock_insert_message:

        # Test Mode A: only media (including placeholders), stripped of captions/texts
        queue_a = asyncio.Queue()
        filters_a = FilterSet(mode="A", enabled=set(MEDIA_TYPES))

        res_a = await scrape_worker(
            client=mock_client,
            thread_id="test_thread",
            queue=queue_a,
            filters=filters_a,
            progress_cb=None,
            stop_flag=lambda: False,
        )

        assert res_a.written == 2  # Item 1 and Item 4
        assert res_a.queued == 2

        # Check items in queue
        q_item1 = await queue_a.get()
        assert q_item1["id"] == "1"
        assert "text" not in q_item1["payload"]  # Should have been stripped!
        
        q_item2 = await queue_a.get()
        assert q_item2["id"] == "4"
        assert "text" not in q_item2["payload"]  # Should have been stripped!

        sentinel = await queue_a.get()
        assert sentinel is None

        # Reset mocks
        mock_insert_message.reset_mock()

        # Test Mode B: media + text, NOT stripped of captions/texts
        queue_b = asyncio.Queue()
        filters_b = FilterSet(mode="B", enabled=set(MEDIA_TYPES) | {"text"})

        res_b = await scrape_worker(
            client=mock_client,
            thread_id="test_thread",
            queue=queue_b,
            filters=filters_b,
            progress_cb=None,
            stop_flag=lambda: False,
        )

        assert res_b.written == 3  # Item 1, Item 2, Item 4
        assert res_b.queued == 3

        # Check items in queue to ensure captions and text are preserved
        q_item1 = await queue_b.get()
        assert q_item1["id"] == "1"
        assert q_item1["payload"]["text"] == "Caption text"

        q_item2 = await queue_b.get()
        assert q_item2["id"] == "2"
        assert q_item2["payload"]["text"] == "Hello world"

        q_item3 = await queue_b.get()
        assert q_item3["id"] == "4"
        assert q_item3["payload"]["text"] == "Placeholder message"
