from typing import TypedDict, Optional, Literal
from dataclasses import dataclass, field
from enum import Enum


class StepStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class PlanStep:
    """Single step in execution plan."""

    id: str
    description: str
    action_type: str
    success_criteria: str
    status: StepStatus = StepStatus.PENDING
    error: Optional[str] = None
    result: Optional[str] = None


@dataclass
class Anomaly:
    """Detected anomaly."""

    type: str
    severity: Literal["low", "medium", "high", "critical"]
    message: str
    page_url: Optional[str] = None
    timestamp: Optional[float] = None
    details: dict = field(default_factory=dict)


class AgentState(TypedDict):
    """
    Complete state for multi-agent workflow.
    Passed between all agents in the LangGraph workflow.
    """

    task_id: str
    original_task: str
    start_url: Optional[str]

    plan: list[PlanStep]
    current_step_index: int

    session_id: str
    current_url: str
    current_screenshot: Optional[str]
    simplified_dom: str

    network_requests: list[dict]
    network_errors: list[dict]
    console_errors: list[dict]
    performance_metrics: dict

    anomalies: list[Anomaly]

    retry_count: int
    max_retries: int
    step_failed: bool
    failure_reason: Optional[str]

    memory_context: dict
    extracted_data: dict

    report: Optional[dict]
    final_status: Literal["success", "partial", "failed", "error"]


def create_initial_state(
    task_id: str,
    task: str,
    session_id: str,
    start_url: Optional[str] = None,
    max_retries: int = 3,
) -> AgentState:
    """Create initial state for workflow execution."""
    return AgentState(
        task_id=task_id,
        original_task=task,
        start_url=start_url,
        plan=[],
        current_step_index=0,
        session_id=session_id,
        current_url=start_url or "",
        current_screenshot=None,
        simplified_dom="",
        network_requests=[],
        network_errors=[],
        console_errors=[],
        performance_metrics={},
        anomalies=[],
        retry_count=0,
        max_retries=max_retries,
        step_failed=False,
        failure_reason=None,
        memory_context={},
        extracted_data={},
        report=None,
        final_status="success",
    )
