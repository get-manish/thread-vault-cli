"""test/test_lifecycle.py — Unit tests for Scraped Data Lifecycle Management."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch, PropertyMock
from pathlib import Path

from app.models.schemas import SessionModel, ThreadEntry, FilterSet
from app.tui.screens.review import ScrapeReviewScreen
from app.tui.screens.auth import AuthScreen, ManualLoginScreen


def test_clear_all_scraped_data_and_threads(tmp_path):
    """Verify that database cleanup methods successfully purge all data from SQLite tables."""
    from app.core.db import (
        init_db, get_db_conn, insert_message, save_scrape_state,
        save_unsend_state, upsert_thread, clear_all_scraped_data,
        clear_thread_directory, get_messages, get_scrape_state,
        get_unsend_state, get_all_threads
    )

    # Initialize a clean test database in our tmp path
    test_db_path = tmp_path / "vault.db"
    
    with patch("app.core.db.DB_PATH", test_db_path):
        init_db()

        # 1. Insert dummy records
        upsert_thread(ThreadEntry(thread_id="t1", thread_title="Title A", users=["u1"], last_activity_at=100))
        insert_message("t1", "m1", "text", {"text": "hello"})
        save_scrape_state("t1", "cursor1", finished=False)
        save_unsend_state("t1", cooldown_idx=2)

        # Confirm data was inserted
        assert len(get_all_threads()) == 1
        assert len(get_messages("t1")) == 1
        assert get_scrape_state("t1")["cursor"] == "cursor1"
        assert get_unsend_state("t1")["cooldown_idx"] == 2

        # 2. Run clear_all_scraped_data
        clear_all_scraped_data()

        # Messages, scrape states, and unsend states should be empty
        assert len(get_messages("t1")) == 0
        assert get_scrape_state("t1")["cursor"] is None
        assert get_unsend_state("t1")["cooldown_idx"] == 0
        # Threads list should still be intact
        assert len(get_all_threads()) == 1

        # 3. Run clear_thread_directory
        clear_thread_directory()
        assert len(get_all_threads()) == 0


def test_clear_inbox_cache(tmp_path):
    """Verify that clear_inbox_cache deletes the inbox JSON cache file."""
    from app.core.cache import clear_inbox_cache
    
    test_cache_file = tmp_path / "inbox_cache.json"
    test_cache_file.write_text("[]")

    assert test_cache_file.exists()

    with patch("app.core.cache.INBOX_CACHE", test_cache_file):
        clear_inbox_cache()
        assert not test_cache_file.exists()


def test_scrape_dashboard_exit_cleans_data():
    """Verify that exiting the ScrapeReviewScreen dashboard unmounts, clears DB and frees memory."""
    session = SessionModel(session_id="sid", csrf_token="csrf", user_pk="123", username="test")
    entry = ThreadEntry(thread_id="t1", thread_title="Title A", users=["u1"], last_activity_at=100)
    filter_set = FilterSet(mode="C")

    screen = ScrapeReviewScreen(session, entry, filter_set, "Mode C")
    screen._msgs = [{"id": "m1", "type": "text"}]
    screen._filtered_msgs = [{"id": "m1", "type": "text"}]
    screen._selected_ids = {"m1"}

    with patch("app.core.db.clear_all_scraped_data") as mock_clear_db:
        screen.on_unmount()

        # Database clear called
        mock_clear_db.assert_called_once()
        
        # Memory lists released
        assert len(screen._msgs) == 0
        assert len(screen._filtered_msgs) == 0
        assert len(screen._selected_ids) == 0
        assert screen._stop_flag is True


@pytest.mark.anyio
async def test_auth_login_cleans_data_browser():
    """Verify that successful Browser Login purges previous session data completely."""
    screen = AuthScreen()
    mock_app = MagicMock()

    # Create dummy login with success state
    login_mock = MagicMock()
    login_mock.wait.return_value = True
    login_mock.session = SessionModel(session_id="new_sid", csrf_token="csrf", user_pk="123", username="new_user")

    with patch("app.core.auth.start_gui_login", return_value=login_mock), \
         patch("app.core.db.clear_all_scraped_data") as mock_clear_db, \
         patch("app.core.db.clear_thread_directory") as mock_clear_threads, \
         patch("app.core.cache.clear_inbox_cache") as mock_clear_cache, \
         patch("app.tui.screens.auth.AuthScreen.app", new_callable=PropertyMock) as mock_app_prop:
        
        mock_app_prop.return_value = mock_app
        screen._do_gui.__wrapped__(screen)
        
        # Retrieve the _done callback scheduled to run in thread completion
        assert mock_app.call_from_thread.called
        done_cb = mock_app.call_from_thread.call_args[0][0]
        
        # Run callback
        done_cb()

        # All data cleansing operations should have been triggered
        mock_clear_db.assert_called_once()
        mock_clear_threads.assert_called_once()
        mock_clear_cache.assert_called_once()


@pytest.mark.anyio
async def test_auth_login_cleans_data_manual():
    """Verify that successful Manual Login purges previous session data completely."""
    screen = ManualLoginScreen()
    mock_app = MagicMock()

    # Mock Input widget value
    input_widget = MagicMock()
    input_widget.value = "new_sid"
    screen.query_one = MagicMock(return_value=input_widget)

    dummy_session = SessionModel(session_id="new_sid", csrf_token="csrf", user_pk="123", username="new_user")

    with patch("app.core.auth.manual_login", return_value=dummy_session) as mock_login, \
         patch("app.core.db.clear_all_scraped_data") as mock_clear_db, \
         patch("app.core.db.clear_thread_directory") as mock_clear_threads, \
         patch("app.core.cache.clear_inbox_cache") as mock_clear_cache, \
         patch("app.tui.screens.auth.ManualLoginScreen.app", new_callable=PropertyMock) as mock_app_prop:
        
        mock_app_prop.return_value = mock_app
        screen._try()

        mock_login.assert_called_once_with("new_sid")
        # Cleansing methods should be executed
        mock_clear_db.assert_called_once()
        mock_clear_threads.assert_called_once()
        mock_clear_cache.assert_called_once()


def test_mode_switching_clears_data():
    """Verify that ThreadDetailScreen select methods clear existing scraped data from SQLite."""
    from app.tui.screens.detail import ThreadDetailScreen

    session = SessionModel(session_id="sid", csrf_token="csrf", user_pk="123", username="test")
    entry = ThreadEntry(thread_id="t1", thread_title="Title A", users=["u1"], last_activity_at=100)
    screen = ThreadDetailScreen(session, entry)
    
    screen._app = MagicMock()

    with patch("app.core.db.clear_all_scraped_data") as mock_clear_db, \
         patch("app.tui.screens.detail.ThreadDetailScreen.app", new_callable=PropertyMock) as mock_app_prop:
        
        mock_app_prop.return_value = screen._app
        
        # Test Mode A selection
        screen.action_select_a()
        mock_clear_db.assert_called_once()
        mock_clear_db.reset_mock()

        # Test Mode B selection
        screen.action_select_b()
        mock_clear_db.assert_called_once()
        mock_clear_db.reset_mock()

        # Test Mode C selection
        screen.action_select_c()
        mock_clear_db.assert_called_once()
