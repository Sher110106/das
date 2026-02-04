from typing import Optional
from playwright.async_api import Page, BrowserContext
import asyncio
import structlog

from .scripts import FULL_MONITORING_SCRIPT, get_data_retrieval_script

logger = structlog.get_logger()


class InjectionManager:
    """
    Manages JavaScript injection into browser pages.

    Handles:
    - Initial injection on page load
    - Re-injection after navigation
    - Injection into new pages/tabs
    - Data retrieval from injected scripts
    """

    def __init__(self):
        self._injected_pages: set[int] = set()  # Page IDs

    async def inject_monitoring(self, page: Page) -> bool:
        """
        Inject monitoring scripts into a page.

        Returns:
            True if injection was successful, False if already injected
        """
        page_id = id(page)

        try:
            result = await page.evaluate(FULL_MONITORING_SCRIPT)

            if result:
                self._injected_pages.add(page_id)
                logger.info("monitoring_injected", url=page.url)
                return True
            logger.debug("monitoring_already_present", url=page.url)
            return False
        except Exception as e:
            logger.error("monitoring_injection_failed", url=page.url, error=str(e))
            return False

    async def get_monitoring_data(
        self,
        page: Page,
        data_type: str = "all",
    ) -> Optional[dict]:
        """
        Retrieve monitoring data from page.

        Args:
            page: The page to retrieve data from
            data_type: Type of data ('all', 'network', 'console', 'performance')

        Returns:
            Retrieved data or None if unavailable
        """
        try:
            script = get_data_retrieval_script(data_type)
            data = await page.evaluate(script)
            return data
        except Exception as e:
            logger.error("data_retrieval_failed", data_type=data_type, error=str(e))
            return None

    async def clear_monitoring_data(self, page: Page) -> bool:
        """Clear accumulated monitoring data."""
        try:
            await page.evaluate(
                """
                () => {
                    if (window.__BROWSER_USE_MONITOR) {
                        window.__BROWSER_USE_MONITOR.networkRequests = [];
                        window.__BROWSER_USE_MONITOR.networkErrors = [];
                        window.__BROWSER_USE_MONITOR.consoleErrors = [];
                        window.__BROWSER_USE_MONITOR.performanceMarks = [];
                        return true;
                    }
                    return false;
                }
                """
            )
            return True
        except Exception:
            return False

    def is_injected(self, page: Page) -> bool:
        """Check if page has been injected (local tracking only)."""
        return id(page) in self._injected_pages


async def setup_monitoring_hooks(
    context: BrowserContext,
    injection_manager: Optional[InjectionManager] = None,
) -> InjectionManager:
    """
    Set up monitoring hooks for a browser context.

    Automatically injects monitoring into:
    - All existing pages
    - New pages when they open
    - Pages after navigation

    Args:
        context: Playwright browser context
        injection_manager: Optional existing manager to use

    Returns:
        The injection manager (new or provided)
    """
    manager = injection_manager or InjectionManager()

    async def inject_for_page(page: Page):
        """Inject monitoring and set up navigation handler."""
        await manager.inject_monitoring(page)

        async def on_load():
            await manager.inject_monitoring(page)

        page.on("load", lambda: asyncio.create_task(on_load()))

        page.on(
            "requestfailed",
            lambda request: logger.warning(
                "request_failed", url=request.url, failure=request.failure
            ),
        )

    for page in context.pages:
        await inject_for_page(page)

    context.on("page", lambda page: asyncio.create_task(inject_for_page(page)))

    logger.info("monitoring_hooks_setup", page_count=len(context.pages))

    return manager
