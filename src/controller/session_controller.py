from __future__ import annotations

from typing import Optional
import json
import time

from browser_use import Controller
from browser_use.browser.session import BrowserSession

from .actions import ActionRecord, ActionRegistry
from .memory import MemoryManager
from .state import GoalStatus, StateTracker
from src.monitoring.scripts import FULL_MONITORING_SCRIPT, get_data_retrieval_script


class SessionAwareController(Controller):
    """
    Extended browser-use Controller with:
    - Session persistence across navigations
    - Memory management for context retention
    - Goal and action tracking for debugging
    - Custom monitoring actions
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.session_id: Optional[str] = None
        self.memory = MemoryManager()
        self.state = StateTracker()
        self._actions: list[ActionRecord] = []

        registry = self.__dict__.get("registry")
        if registry is None:
            self.registry = ActionRegistry()

        self._register_custom_actions()

    def initialize_session(self, session_id: str) -> None:
        """Initialize or restore session state."""
        self.session_id = session_id

    def _register_action(self, description: str, func):
        """Register an action with browser-use and track it locally."""
        registered = self.action(description)(func)
        self._actions.append(ActionRecord(description, registered))
        return registered

    def _register_custom_actions(self) -> None:
        """Register all custom actions with the controller."""

        async def store_memory(memory_type: str, content: str) -> str:
            """Store information in session memory."""
            self.memory.store(
                memory_type=memory_type,
                content=content,
                step_number=self.state.current_step,
            )
            return f"Stored {memory_type}: {content[:100]}..."

        async def recall_memory(memory_type: str) -> str:
            """Retrieve information from session memory."""
            content = self.memory.recall(memory_type)
            if content:
                return json.dumps(content) if not isinstance(content, str) else content
            return f"No memory found for: {memory_type}"

        async def track_goal(goal: str, status: str) -> str:
            """Track goal completion status."""
            goal_status = GoalStatus(status)
            self.state.track_goal(goal, goal_status, None)
            return f"Goal tracked: {goal} -> {status}"

        async def get_session_state() -> str:
            """Get current session state summary."""
            return json.dumps(
                {
                    "session_id": self.session_id,
                    "memory": self.memory.to_dict(),
                    "state": self.state.to_dict(),
                }
            )

        async def capture_performance_metrics(browser_session) -> str:
            """Capture Web Vitals and performance timing."""
            start_time = time.time()

            perf_metrics = await self.capture_performance_metrics_snapshot(browser_session)

            duration_ms = (time.time() - start_time) * 1000
            self.state.track_action(
                "capture_performance_metrics",
                {},
                json.dumps(perf_metrics),
                True,
                duration_ms,
            )

            return json.dumps(perf_metrics)

        async def detect_page_anomalies(browser_session) -> str:
            """Detect console errors, layout issues, slow resources."""
            start_time = time.time()

            anomalies = await self.detect_page_anomalies_snapshot(browser_session)

            duration_ms = (time.time() - start_time) * 1000
            self.state.track_action(
                "detect_page_anomalies",
                {},
                json.dumps(anomalies),
                True,
                duration_ms,
            )

            return json.dumps(anomalies)

        async def get_network_summary(browser_session) -> str:
            """Get summary of network requests and errors."""
            network_data = await self.get_network_summary_snapshot(browser_session)

            self.state.track_action(
                "get_network_summary",
                {},
                json.dumps(network_data),
                True,
            )

            return json.dumps(network_data)

        self._register_action("Store memory", store_memory)
        self._register_action("Recall memory", recall_memory)
        self._register_action("Track goal", track_goal)
        self._register_action("Get session state", get_session_state)
        self._register_action("Capture performance metrics", capture_performance_metrics)
        self._register_action("Detect page anomalies", detect_page_anomalies)
        self._register_action("Get network summary", get_network_summary)

    def get_state_snapshot(self) -> dict:
        """Get complete state snapshot for persistence."""
        return {
            "session_id": self.session_id,
            "memory": self.memory.to_dict(),
            "state": self.state.to_dict(),
            "goals": [g.__dict__ for g in self.state.goals],
            "actions": [a.__dict__ for a in self.state.actions],
        }

    async def ensure_monitoring(self, browser_session: BrowserSession) -> bool:
        result = await self._evaluate_js(browser_session, FULL_MONITORING_SCRIPT)
        return bool(result)

    async def capture_performance_metrics_snapshot(self, browser_session: BrowserSession) -> dict:
        return await self._evaluate_js(
            browser_session,
            """(() => {
            const perfData = window.performance.timing;
            const paintEntries = performance.getEntriesByType('paint');

            return {
                pageLoadTime: perfData.loadEventEnd - perfData.navigationStart,
                domContentLoaded: perfData.domContentLoadedEventEnd - perfData.navigationStart,
                firstContentfulPaint: paintEntries
                    .find(e => e.name === 'first-contentful-paint')?.startTime || 0,
                timeToInteractive: perfData.domInteractive - perfData.navigationStart,
                timestamp: Date.now()
            };
        })()""",
        )

    async def detect_page_anomalies_snapshot(self, browser_session: BrowserSession) -> dict:
        return await self._evaluate_js(
            browser_session,
            """(() => {
            const monitor = window.__BROWSER_USE_MONITOR || {
                consoleErrors: [],
                networkErrors: [],
                networkRequests: []
            };

            const issues = {
                consoleErrors: monitor.consoleErrors,
                networkErrors: monitor.networkErrors,
                layoutIssues: [],
                performanceIssues: []
            };

            // Detect off-screen elements
            document.querySelectorAll('*').forEach(el => {
                const rect = el.getBoundingClientRect();
                if (rect.width > 0 && rect.height > 0) {
                    if (rect.top < -1000 || rect.left < -1000) {
                        issues.layoutIssues.push({
                            element: el.tagName,
                            issue: 'offscreen',
                            position: { top: rect.top, left: rect.left }
                        });
                    }
                }
            });

            // Detect slow resources
            performance.getEntriesByType('resource').forEach(resource => {
                if (resource.duration > 3000) {
                    issues.performanceIssues.push({
                        resource: resource.name,
                        duration: resource.duration,
                        type: resource.initiatorType
                    });
                }
            });

            return issues;
        })()""",
        )

    async def get_network_summary_snapshot(self, browser_session: BrowserSession) -> dict:
        return await self._evaluate_js(
            browser_session,
            """(() => {
            const monitor = window.__BROWSER_USE_MONITOR || {
                networkRequests: [],
                networkErrors: []
            };

            return {
                totalRequests: monitor.networkRequests.length,
                failedRequests: monitor.networkErrors.length,
                requests: monitor.networkRequests.slice(-20),
                errors: monitor.networkErrors
            };
        })()""",
        )

    async def _evaluate_js(self, browser_session: BrowserSession, script: str) -> dict:
        cdp_session = await browser_session.get_or_create_cdp_session()
        result = await cdp_session.cdp_client.send.Runtime.evaluate(
            params={"expression": script, "returnByValue": True, "awaitPromise": True},
            session_id=cdp_session.session_id,
        )
        if result.get("exceptionDetails"):
            return {"error": result["exceptionDetails"].get("text", "Unknown error")}
        return result.get("result", {}).get("value")
