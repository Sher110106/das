"""Monitoring and injection utilities."""

from .injection import InjectionManager, setup_monitoring_hooks
from .scripts import (
    MONITOR_INIT_SCRIPT,
    XHR_INTERCEPT_SCRIPT,
    FETCH_INTERCEPT_SCRIPT,
    CONSOLE_ERROR_SCRIPT,
    WINDOW_ERROR_SCRIPT,
    FULL_MONITORING_SCRIPT,
    get_data_retrieval_script,
)

__all__ = [
    "InjectionManager",
    "setup_monitoring_hooks",
    "MONITOR_INIT_SCRIPT",
    "XHR_INTERCEPT_SCRIPT",
    "FETCH_INTERCEPT_SCRIPT",
    "CONSOLE_ERROR_SCRIPT",
    "WINDOW_ERROR_SCRIPT",
    "FULL_MONITORING_SCRIPT",
    "get_data_retrieval_script",
]
