"""Browser event hooks for monitoring injection."""

from typing import Optional
from playwright.async_api import BrowserContext

from .injection import InjectionManager, setup_monitoring_hooks


async def attach_monitoring(
    context: BrowserContext,
    injection_manager: Optional[InjectionManager] = None,
) -> InjectionManager:
    """Attach monitoring hooks to a browser context."""
    return await setup_monitoring_hooks(context, injection_manager)
