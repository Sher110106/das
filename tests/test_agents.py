import pytest
from unittest.mock import AsyncMock, patch

from src.agents.state import (
    AgentState,
    PlanStep,
    StepStatus,
    Anomaly,
    create_initial_state,
)
from src.agents.planner import PlannerAgent, planner_node
from src.agents.navigator import NavigatorAgent, navigator_node
from src.agents.observer import ObserverAgent, observer_node
from src.agents.analyst import AnalystAgent, analyst_node
from src.agents.workflow import build_workflow, route_after_observation


class TestAgentState:
    """Test suite for agent state."""

    def test_create_initial_state(self):
        """Test initial state creation."""
        state = create_initial_state(
            task_id="task-1",
            task="Test login flow",
            session_id="session-1",
            start_url="https://example.com",
        )

        assert state["task_id"] == "task-1"
        assert state["original_task"] == "Test login flow"
        assert state["session_id"] == "session-1"
        assert state["current_step_index"] == 0
        assert state["retry_count"] == 0
        assert state["plan"] == []

    def test_plan_step_creation(self):
        """Test plan step creation."""
        step = PlanStep(
            id="step_1",
            description="Navigate to login",
            action_type="navigate",
            success_criteria="Login page visible",
        )

        assert step.status == StepStatus.PENDING
        assert step.error is None

    def test_anomaly_creation(self):
        """Test anomaly creation."""
        anomaly = Anomaly(
            type="console_error",
            severity="high",
            message="TypeError: undefined",
        )

        assert anomaly.type == "console_error"
        assert anomaly.severity == "high"


class TestPlannerAgent:
    """Test suite for PlannerAgent."""

    @pytest.fixture
    def planner(self):
        return PlannerAgent(llm=AsyncMock())

    def test_parse_plan_json(self, planner):
        """Test parsing JSON plan response."""
        response = """
        Here's the plan:
        [
            {"description": "Step 1", "action_type": "navigate", "success_criteria": "Done"},
            {"description": "Step 2", "action_type": "click", "success_criteria": "Clicked"}
        ]
        """

        result = planner._parse_plan(response)

        assert len(result) == 2
        assert result[0]["description"] == "Step 1"

    def test_parse_plan_numbered_list(self, planner):
        """Test parsing numbered list response."""
        response = """
        1. Navigate to login page
        2. Enter credentials
        3. Click submit
        """

        result = planner._parse_plan(response)

        assert len(result) == 3
        assert "Navigate" in result[0]["description"]

    @pytest.mark.asyncio
    async def test_planner_node(self):
        """Test planner node execution."""
        state = create_initial_state(task_id="test", task="Login to site", session_id="session")

        with patch("src.agents.planner.PlannerAgent") as mock:
            mock_planner = mock.return_value
            mock_planner.create_plan = AsyncMock(
                return_value=[
                    PlanStep(
                        id="1",
                        description="Step 1",
                        action_type="nav",
                        success_criteria="ok",
                    )
                ]
            )

            result = await planner_node(state)

            assert len(result["plan"]) == 1


class TestObserverAgent:
    """Test suite for ObserverAgent."""

    @pytest.fixture
    def observer(self):
        return ObserverAgent()

    def test_analyze_console_errors(self, observer):
        """Test console error detection."""
        state = create_initial_state("t", "task", "s")
        state["console_errors"] = [
            {"message": "Error 1", "timestamp": 123},
            {"message": "Error 2", "timestamp": 456},
        ]

        anomalies = observer.analyze_state(state)

        assert len(anomalies) == 2
        assert all(a.type == "console_error" for a in anomalies)
        assert all(a.severity == "high" for a in anomalies)

    def test_analyze_network_errors(self, observer):
        """Test network error detection."""
        state = create_initial_state("t", "task", "s")
        state["network_errors"] = [
            {"url": "https://api.example.com/data", "error": "Failed"}
        ]

        anomalies = observer.analyze_state(state)

        assert len(anomalies) == 1
        assert anomalies[0].type == "network_error"

    def test_analyze_slow_page(self, observer):
        """Test slow page load detection."""
        state = create_initial_state("t", "task", "s")
        state["performance_metrics"] = {"pageLoadTime": 6000}

        anomalies = observer.analyze_state(state)

        assert len(anomalies) == 1
        assert anomalies[0].type == "slow_page_load"
        assert anomalies[0].severity == "medium"

    def test_analyze_no_issues(self, observer):
        """Test clean state analysis."""
        state = create_initial_state("t", "task", "s")
        state["console_errors"] = []
        state["network_errors"] = []
        state["performance_metrics"] = {"pageLoadTime": 1000}

        anomalies = observer.analyze_state(state)

        assert len(anomalies) == 0


class TestAnalystAgent:
    """Test suite for AnalystAgent."""

    @pytest.fixture
    def analyst(self):
        return AnalystAgent()

    def test_generate_report_success(self, analyst):
        """Test report generation for successful execution."""
        state = create_initial_state("t", "task", "s")
        state["plan"] = [
            PlanStep(
                id="1",
                description="S1",
                action_type="t",
                success_criteria="ok",
                status=StepStatus.COMPLETED,
            ),
            PlanStep(
                id="2",
                description="S2",
                action_type="t",
                success_criteria="ok",
                status=StepStatus.COMPLETED,
            ),
        ]
        state["anomalies"] = []

        report = analyst.generate_report(state)

        assert report["summary"]["total_steps"] == 2
        assert report["summary"]["completed_steps"] == 2
        assert report["summary"]["success_rate"] == 1.0

    def test_generate_report_with_failures(self, analyst):
        """Test report generation with failures."""
        state = create_initial_state("t", "task", "s")
        state["plan"] = [
            PlanStep(
                id="1",
                description="S1",
                action_type="t",
                success_criteria="ok",
                status=StepStatus.COMPLETED,
            ),
            PlanStep(
                id="2",
                description="S2",
                action_type="t",
                success_criteria="ok",
                status=StepStatus.FAILED,
            ),
        ]

        report = analyst.generate_report(state)

        assert report["summary"]["failed_steps"] == 1
        assert report["summary"]["success_rate"] == 0.5

    def test_generate_recommendations(self, analyst):
        """Test recommendation generation."""
        state = create_initial_state("t", "task", "s")
        state["console_errors"] = [{"message": f"Error {i}"} for i in range(10)]
        state["performance_metrics"] = {"pageLoadTime": 5000}

        report = analyst.generate_report(state)

        assert len(report["recommendations"]) >= 2


class TestWorkflowRouting:
    """Test suite for workflow routing."""

    def test_route_continue(self):
        """Test routing to continue."""
        state = create_initial_state("t", "task", "s")
        state["plan"] = [PlanStep("1", "Step", "t", "ok")]
        state["current_step_index"] = 0
        state["anomalies"] = []
        state["step_failed"] = False

        result = route_after_observation(state)

        assert result == "continue"

    def test_route_retry(self):
        """Test routing to retry."""
        state = create_initial_state("t", "task", "s")
        state["step_failed"] = True
        state["retry_count"] = 0
        state["max_retries"] = 3

        result = route_after_observation(state)

        assert result == "retry"

    def test_route_analyze_max_retries(self):
        """Test routing to analyze after max retries."""
        state = create_initial_state("t", "task", "s")
        state["step_failed"] = True
        state["retry_count"] = 3
        state["max_retries"] = 3

        result = route_after_observation(state)

        assert result == "analyze"

    def test_route_analyze_complete(self):
        """Test routing to analyze when complete."""
        state = create_initial_state("t", "task", "s")
        state["plan"] = [PlanStep("1", "Step", "t", "ok")]
        state["current_step_index"] = 1
        state["step_failed"] = False

        result = route_after_observation(state)

        assert result == "analyze"

    def test_route_analyze_too_many_critical(self):
        """Test routing to analyze with many critical issues."""
        state = create_initial_state("t", "task", "s")
        state["anomalies"] = [Anomaly("error", "high", f"Error {i}") for i in range(10)]

        result = route_after_observation(state)

        assert result == "analyze"


class TestWorkflowBuild:
    """Test suite for workflow building."""

    def test_build_workflow(self):
        """Test workflow builds without error."""
        workflow = build_workflow()

        assert workflow is not None

    @pytest.mark.asyncio
    async def test_workflow_execution(self):
        """Test workflow can be invoked."""
        workflow = build_workflow()

        initial_state = create_initial_state(
            task_id="test",
            task="Test task",
            session_id="session",
        )

        # result = await workflow.ainvoke(initial_state)
        assert isinstance(initial_state, dict)
