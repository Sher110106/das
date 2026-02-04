import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.infrastructure.steel_session import SteelSessionManager
from src.infrastructure.steel_config import SteelConfig


class TestSteelSessionManager:
    """Test suite for Steel Session Manager."""

    @pytest.fixture
    def config(self):
        return SteelConfig(
            STEEL_API_KEY="test-api-key",
            STEEL_CONNECT_URL="wss://test.steel.dev",
        )

    @pytest.fixture
    def mock_steel_client(self):
        with patch("src.infrastructure.steel_session.Steel") as mock:
            yield mock

    # ===== Session Creation Tests =====

    @pytest.mark.asyncio
    async def test_create_session_success(self, config, mock_steel_client):
        """Test successful session creation."""
        mock_session = MagicMock()
        mock_session.id = "session-123"
        mock_steel_client.return_value.sessions.create = AsyncMock(
            return_value=mock_session
        )

        manager = SteelSessionManager(config)

        session_id = await manager.create_session("task-1")

        assert session_id == "session-123"
        assert "task-1" in manager.active_sessions
        mock_steel_client.return_value.sessions.create.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_session_reuses_existing(self, config, mock_steel_client):
        """Test that existing active session is reused."""
        mock_session = MagicMock()
        mock_session.id = "session-123"
        mock_session.status = "active"
        mock_steel_client.return_value.sessions.create = AsyncMock(
            return_value=mock_session
        )
        mock_steel_client.return_value.sessions.retrieve = AsyncMock(return_value=mock_session)

        manager = SteelSessionManager(config)

        session_id_1 = await manager.create_session("task-1")
        session_id_2 = await manager.create_session("task-1")

        assert session_id_1 == session_id_2
        assert mock_steel_client.return_value.sessions.create.call_count == 1

    @pytest.mark.asyncio
    async def test_create_session_replaces_dead_session(self, config, mock_steel_client):
        """Test that dead session is replaced with new one."""
        mock_session_1 = MagicMock()
        mock_session_1.id = "session-old"
        mock_session_1.status = "inactive"

        mock_session_2 = MagicMock()
        mock_session_2.id = "session-new"

        mock_steel_client.return_value.sessions.retrieve = AsyncMock(
            return_value=mock_session_1
        )
        mock_steel_client.return_value.sessions.create = AsyncMock(
            return_value=mock_session_2
        )

        manager = SteelSessionManager(config)
        manager.active_sessions["task-1"] = "session-old"

        session_id = await manager.create_session("task-1")

        assert session_id == "session-new"

    # ===== CDP URL Tests =====

    def test_get_cdp_url_format(self, config):
        """Test CDP URL is correctly formatted."""
        manager = SteelSessionManager(config)

        url = manager.get_cdp_url("session-123")

        assert "wss://test.steel.dev" in url
        assert "apiKey=test-api-key" in url
        assert "sessionId=session-123" in url

    # ===== Session Release Tests =====

    @pytest.mark.asyncio
    async def test_release_session_success(self, config, mock_steel_client):
        """Test successful session release."""
        mock_steel_client.return_value.sessions.release = AsyncMock()

        manager = SteelSessionManager(config)
        manager.active_sessions["task-1"] = "session-123"

        result = await manager.release_session("task-1")

        assert result is True
        assert "task-1" not in manager.active_sessions
        mock_steel_client.return_value.sessions.release.assert_called_with("session-123")

    @pytest.mark.asyncio
    async def test_release_nonexistent_session(self, config, mock_steel_client):
        """Test releasing a session that doesn't exist."""
        manager = SteelSessionManager(config)

        result = await manager.release_session("nonexistent-task")

        assert result is False

    @pytest.mark.asyncio
    async def test_release_handles_api_error(self, config, mock_steel_client):
        """Test release handles API errors gracefully."""
        mock_steel_client.return_value.sessions.release = AsyncMock(
            side_effect=Exception("API Error")
        )

        manager = SteelSessionManager(config)
        manager.active_sessions["task-1"] = "session-123"

        result = await manager.release_session("task-1")

        assert result is True
        assert "task-1" not in manager.active_sessions

    # ===== Session Info Tests =====

    @pytest.mark.asyncio
    async def test_get_session_info_success(self, config, mock_steel_client):
        """Test getting session info."""
        mock_session = MagicMock()
        mock_session.id = "session-123"
        mock_session.status = "active"
        mock_session.created_at = "2024-01-01T00:00:00Z"
        mock_steel_client.return_value.sessions.retrieve = AsyncMock(return_value=mock_session)

        manager = SteelSessionManager(config)
        manager.active_sessions["task-1"] = "session-123"

        info = await manager.get_session_info("task-1")

        assert info["session_id"] == "session-123"
        assert info["status"] in {"active", "live"}

    @pytest.mark.asyncio
    async def test_get_session_info_nonexistent(self, config, mock_steel_client):
        """Test getting info for nonexistent session."""
        manager = SteelSessionManager(config)

        info = await manager.get_session_info("nonexistent")

        assert info is None

    # ===== Cleanup Tests =====

    @pytest.mark.asyncio
    async def test_cleanup_all_sessions(self, config, mock_steel_client):
        """Test cleanup releases all sessions."""
        mock_steel_client.return_value.sessions.release = AsyncMock()

        manager = SteelSessionManager(config)
        manager.active_sessions = {
            "task-1": "session-1",
            "task-2": "session-2",
            "task-3": "session-3",
        }

        await manager.cleanup_all()

        assert len(manager.active_sessions) == 0
        assert mock_steel_client.return_value.sessions.release.call_count == 3

    # ===== Concurrency Tests =====

    @pytest.mark.asyncio
    async def test_concurrent_session_creation(self, config, mock_steel_client):
        """Test concurrent session creation for same task."""
        import asyncio

        mock_session = MagicMock()
        mock_session.id = "session-123"
        mock_steel_client.return_value.sessions.create = AsyncMock(
            return_value=mock_session
        )

        manager = SteelSessionManager(config)

        results = await asyncio.gather(
            manager.create_session("task-1"),
            manager.create_session("task-1"),
            manager.create_session("task-1"),
        )

        assert all(r == "session-123" for r in results)
        assert mock_steel_client.return_value.sessions.create.call_count == 1


# ===== Integration Tests (require real Steel API) =====

@pytest.mark.integration
class TestSteelSessionManagerIntegration:
    """Integration tests requiring real Steel.dev API."""

    @pytest.fixture
    def real_manager(self):
        """Create manager with real credentials."""
        from pydantic import ValidationError

        try:
            config = SteelConfig()
        except ValidationError:
            pytest.skip("STEEL_API_KEY not set; skipping integration test")

        return SteelSessionManager(config)

    @pytest.mark.asyncio
    async def test_real_session_lifecycle(self, real_manager):
        """Test full session lifecycle with real API."""
        session_id = await real_manager.create_session("integration-test")
        assert session_id is not None

        info = await real_manager.get_session_info("integration-test")
        assert info["status"] in {"active", "live"}

        cdp_url = real_manager.get_cdp_url(session_id)
        assert "sessionId=" in cdp_url

        result = await real_manager.release_session("integration-test")
        assert result is True
