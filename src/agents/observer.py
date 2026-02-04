from .state import AgentState, Anomaly


class ObserverAgent:
    """
    Monitoring agent.
    Detects anomalies and issues during execution.
    """

    SEVERITY_RULES = {
        "console_error": "high",
        "network_error": "high",
        "slow_page_load": "medium",
        "layout_issue": "medium",
        "warning": "low",
    }

    def analyze_state(self, state: AgentState) -> list[Anomaly]:
        """Analyze current state for anomalies."""
        anomalies: list[Anomaly] = []

        for error in state.get("console_errors", []):
            anomalies.append(
                Anomaly(
                    type="console_error",
                    severity="high",
                    message=error.get("message", "Unknown error"),
                    page_url=state.get("current_url"),
                    timestamp=error.get("timestamp"),
                    details=error,
                )
            )

        for error in state.get("network_errors", []):
            anomalies.append(
                Anomaly(
                    type="network_error",
                    severity="high",
                    message=f"Request failed: {error.get('url', 'unknown')}",
                    page_url=state.get("current_url"),
                    details=error,
                )
            )

        perf = state.get("performance_metrics", {})
        if perf.get("pageLoadTime", 0) > 5000:
            anomalies.append(
                Anomaly(
                    type="slow_page_load",
                    severity="medium",
                    message=f"Page load time: {perf['pageLoadTime']}ms",
                    page_url=state.get("current_url"),
                    details=perf,
                )
            )

        return anomalies


async def observer_node(state: AgentState) -> AgentState:
    """LangGraph node for observation."""
    observer = ObserverAgent()
    anomalies = observer.analyze_state(state)

    all_anomalies = state.get("anomalies", []) + anomalies

    return {
        **state,
        "anomalies": all_anomalies,
    }
