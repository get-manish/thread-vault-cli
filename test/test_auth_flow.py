"""test/test_auth_flow.py — Unit tests for StartupScreen flow and authentication visibility."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch, PropertyMock

from app.models.schemas import SessionModel
from app.tui.screens.auth import StartupScreen, AuthScreen
from app.tui.messages import SessionReady


@pytest.mark.anyio
async def test_startup_screen_missing_session():
    """Verify that StartupScreen switches to AuthScreen when no cached session exists."""
    screen = StartupScreen()
    mock_app = MagicMock()

    with patch("app.core.auth.load_cached_session", return_value=None) as mock_load, \
         patch("app.core.auth.logout") as mock_logout, \
         patch("app.tui.screens.auth.StartupScreen.app", new_callable=PropertyMock) as mock_app_prop:
        
        mock_app_prop.return_value = mock_app
        await screen._check_session.__wrapped__(screen)

        mock_load.assert_called_once()
        mock_logout.assert_not_called()
        mock_app.switch_screen.assert_called_once()
        
        # Verify it switched to AuthScreen with reauth=True
        called_screen = mock_app.switch_screen.call_args[0][0]
        assert isinstance(called_screen, AuthScreen)
        assert called_screen.reauth is True


@pytest.mark.anyio
async def test_startup_screen_invalid_session():
    """Verify that StartupScreen clears session and switches to AuthScreen when validation fails."""
    screen = StartupScreen()
    mock_app = MagicMock()
    cached_session = SessionModel(session_id="invalid_sid", csrf_token="csrf", user_pk="123", username="test")

    with patch("app.core.auth.load_cached_session", return_value=cached_session) as mock_load, \
         patch("app.core.auth.validate_session", new_callable=AsyncMock) as mock_validate, \
         patch("app.core.auth.logout") as mock_logout, \
         patch("app.tui.screens.auth.StartupScreen.app", new_callable=PropertyMock) as mock_app_prop:
        
        mock_app_prop.return_value = mock_app
        mock_validate.return_value = None

        await screen._check_session.__wrapped__(screen)

        mock_load.assert_called_once()
        mock_validate.assert_called_once_with(cached_session)
        mock_logout.assert_called_once()
        mock_app.switch_screen.assert_called_once()

        called_screen = mock_app.switch_screen.call_args[0][0]
        assert isinstance(called_screen, AuthScreen)
        assert called_screen.reauth is True


@pytest.mark.anyio
async def test_startup_screen_valid_session():
    """Verify that StartupScreen posts SessionReady and continues directly to the main app on valid session."""
    screen = StartupScreen()
    mock_app = MagicMock()
    cached_session = SessionModel(session_id="valid_sid", csrf_token="csrf", user_pk="123", username="test")
    enriched_session = SessionModel(session_id="valid_sid", csrf_token="csrf", user_pk="123", username="test_enriched")

    with patch("app.core.auth.load_cached_session", return_value=cached_session) as mock_load, \
         patch("app.core.auth.validate_session", new_callable=AsyncMock) as mock_validate, \
         patch("app.core.auth.logout") as mock_logout, \
         patch("app.tui.screens.auth.StartupScreen.app", new_callable=PropertyMock) as mock_app_prop:
        
        mock_app_prop.return_value = mock_app
        mock_validate.return_value = enriched_session

        await screen._check_session.__wrapped__(screen)

        mock_load.assert_called_once()
        mock_validate.assert_called_once_with(cached_session)
        mock_logout.assert_not_called()
        mock_app.switch_screen.assert_not_called()

        # Should post SessionReady with the enriched session
        mock_app.post_message.assert_called_once()
        msg = mock_app.post_message.call_args[0][0]
        assert isinstance(msg, SessionReady)
        assert msg.session == enriched_session
