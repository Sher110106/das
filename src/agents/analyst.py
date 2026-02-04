from collections import defaultdict

from .state import AgentState


class AnalystAgent:
    """
    Analysis and reporting agent.
    Generates insights and recommendations.
    """

    def generate_report(self, state: AgentState) -> dict:
        """Generate comprehensive execution report."""
        plan = state.get("plan", [])
        anomalies = state.get("anomalies", [])

        completed = len([s for s in plan if s.status.value == "completed"])
        failed = len([s for s in plan if s.status.value == "failed"])

        anomaly_counts = defaultdict(int)
        severity_counts = defaultdict(int)
        for a in anomalies:
            anomaly_counts[a.type] += 1
            severity_counts[a.severity] += 1

        perf = state.get("performance_metrics", {})

        recommendations = self._generate_recommendations(state)

        return {
            "summary": {
                "total_steps": len(plan),
                "completed_steps": completed,
                "failed_steps": failed,
                "success_rate": completed / len(plan) if plan else 0,
                "total_anomalies": len(anomalies),
                "critical_issues": severity_counts.get("critical", 0)
                + severity_counts.get("high", 0),
            },
            "anomaly_breakdown": dict(anomaly_counts),
            "severity_breakdown": dict(severity_counts),
            "performance": {
                "page_load_time_ms": perf.get("pageLoadTime"),
                "first_contentful_paint_ms": perf.get("firstContentfulPaint"),
            },
            "recommendations": recommendations,
            "extracted_data": state.get("extracted_data", {}),
        }

    def _generate_recommendations(self, state: AgentState) -> list[dict]:
        """Generate actionable recommendations."""
        recommendations = []

        console_errors = state.get("console_errors", [])
        if len(console_errors) > 5:
            recommendations.append(
                {
                    "severity": "high",
                    "issue": "Multiple JavaScript errors",
                    "detail": f"Found {len(console_errors)} console errors",
                    "action": "Review error patterns and fix underlying issues",
                }
            )

        perf = state.get("performance_metrics", {})
        if perf.get("pageLoadTime", 0) > 3000:
            recommendations.append(
                {
                    "severity": "medium",
                    "issue": "Slow page load",
                    "detail": f"Page load time: {perf['pageLoadTime']}ms",
                    "action": "Consider lazy loading and code splitting",
                }
            )

        return recommendations


async def analyst_node(state: AgentState) -> AgentState:
    """LangGraph node for analysis."""
    analyst = AnalystAgent()
    report = analyst.generate_report(state)

    return {
        **state,
        "report": report,
    }
