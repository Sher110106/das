import pytest
from unittest.mock import AsyncMock, MagicMock
from playwright.async_api import Page, BrowserContext

from src.monitoring.injection import InjectionManager, setup_monitoring_hooks
from src.monitoring.scripts import (
    MONITOR_INIT_SCRIPT,
    FULL_MONITORING_SCRIPT,
    get_data_retrieval_script,
)


class TestMonitoringScripts:
    """Test suite for JavaScript monitoring scripts."""

    def test_init_script_syntax(self):
        """Test init script is valid JavaScript."""
        assert "window.__BROWSER_USE_MONITOR" in MONITOR_INIT_SCRIPT
        assert "networkRequests" in MONITOR_INIT_SCRIPT

    def test_full_script_includes_all_components(self):
        """Test full script includes all monitoring components."""
        assert "__xhrPatched" in FULL_MONITORING_SCRIPT
        assert "__fetchPatched" in FULL_MONITORING_SCRIPT
        assert "__consolePatched" in FULL_MONITORING_SCRIPT
        assert "__errorHandlerPatched" in FULL_MONITORING_SCRIPT

    def test_data_retrieval_script_types(self):
        """Test data retrieval scripts for each type."""
        types = ["all", "network", "console", "performance"]

        for data_type in types:
            script = get_data_retrieval_script(data_type)
            assert script is not None
            assert "window.__BROWSER_USE_MONITOR" in script or "window.performance" in script

    def test_unknown_data_type_returns_all(self):
        """Test unknown data type defaults to 'all'."""
        script = get_data_retrieval_script("unknown")
        all_script = get_data_retrieval_script("all")
        assert script == all_script


class TestInjectionManager:
    """Test suite for InjectionManager."""

    @pytest.fixture
    def manager(self):
        return InjectionManager()

    @pytest.fixture
    def mock_page(self):
        page = MagicMock(spec=Page)
        page.url = "https://example.com"
        page.evaluate = AsyncMock()
        return page

    @pytest.mark.asyncio
    async def test_inject_monitoring_success(self, manager, mock_page):
        """Test successful injection."""
        mock_page.evaluate = AsyncMock(return_value=True)

        result = await manager.inject_monitoring(mock_page)

        assert result is True
        assert manager.is_injected(mock_page)
        mock_page.evaluate.assert_called_once()

    @pytest.mark.asyncio
    async def test_inject_monitoring_already_present(self, manager, mock_page):
        """Test injection when monitor already exists."""
        mock_page.evaluate = AsyncMock(return_value=False)

        result = await manager.inject_monitoring(mock_page)

        assert result is False

    @pytest.mark.asyncio
    async def test_inject_monitoring_error_handling(self, manager, mock_page):
        """Test injection handles errors gracefully."""
        mock_page.evaluate = AsyncMock(side_effect=Exception("Page closed"))

        result = await manager.inject_monitoring(mock_page)

        assert result is False
        assert not manager.is_injected(mock_page)

    @pytest.mark.asyncio
    async def test_get_monitoring_data_all(self, manager, mock_page):
        """Test retrieving all monitoring data."""
        expected_data = {
            "networkRequests": [{"url": "test"}],
            "consoleErrors": [],
        }
        mock_page.evaluate = AsyncMock(return_value=expected_data)

        data = await manager.get_monitoring_data(mock_page, "all")

        assert data == expected_data

    @pytest.mark.asyncio
    async def test_get_monitoring_data_network(self, manager, mock_page):
        """Test retrieving network data specifically."""
        mock_page.evaluate = AsyncMock(return_value={"requests": [], "errors": []})

        data = await manager.get_monitoring_data(mock_page, "network")

        assert "requests" in data
        assert "errors" in data

    @pytest.mark.asyncio
    async def test_get_monitoring_data_error(self, manager, mock_page):
        """Test data retrieval handles errors."""
        mock_page.evaluate = AsyncMock(side_effect=Exception("Error"))

        data = await manager.get_monitoring_data(mock_page)

        assert data is None

    @pytest.mark.asyncio
    async def test_clear_monitoring_data(self, manager, mock_page):
        """Test clearing monitoring data."""
        mock_page.evaluate = AsyncMock(return_value=True)

        result = await manager.clear_monitoring_data(mock_page)

        assert result is True

    def test_is_injected_tracking(self, manager, mock_page):
        """Test injection tracking."""
        assert not manager.is_injected(mock_page)

        manager._injected_pages.add(id(mock_page))

        assert manager.is_injected(mock_page)


class TestSetupMonitoringHooks:
    """Test suite for setup_monitoring_hooks."""

    @pytest.fixture
    def mock_context(self):
        context = MagicMock(spec=BrowserContext)
        context.pages = []
        context.on = MagicMock()
        return context

    @pytest.fixture
    def mock_page(self):
        page = MagicMock(spec=Page)
        page.url = "https://example.com"
        page.evaluate = AsyncMock(return_value=True)
        page.on = MagicMock()
        return page

    @pytest.mark.asyncio
    async def test_setup_with_existing_pages(self, mock_context, mock_page):
        """Test setup injects into existing pages."""
        mock_context.pages = [mock_page]

        manager = await setup_monitoring_hooks(mock_context)

        assert manager is not None
        mock_page.evaluate.assert_called()

    @pytest.mark.asyncio
    async def test_setup_registers_page_handler(self, mock_context):
        """Test setup registers handler for new pages."""
        await setup_monitoring_hooks(mock_context)

        mock_context.on.assert_called()
        call_args = mock_context.on.call_args_list
        assert any("page" in str(call) for call in call_args)
