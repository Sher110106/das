from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
import time


class GoalStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class GoalEntry:
    """Tracked goal with status."""

    goal: str
    status: GoalStatus
    timestamp: float = field(default_factory=time.time)
    step_number: int = 0
    page_url: Optional[str] = None
    error: Optional[str] = None


@dataclass
class ActionEntry:
    """Tracked action with result."""

    action_name: str
    params: dict
    result: str
    success: bool
    timestamp: float = field(default_factory=time.time)
    step_number: int = 0
    duration_ms: Optional[float] = None


class StateTracker:
    """Tracks goals and actions for debugging and replay."""

    def __init__(self) -> None:
        self.goals: list[GoalEntry] = []
        self.actions: list[ActionEntry] = []
        self.current_step: int = 0

    def track_goal(
        self,
        goal: str,
        status: GoalStatus,
        page_url: Optional[str] = None,
        error: Optional[str] = None,
    ) -> GoalEntry:
        """Track a goal state change."""
        entry = GoalEntry(
            goal=goal,
            status=status,
            step_number=self.current_step,
            page_url=page_url,
            error=error,
        )
        self.goals.append(entry)
        return entry

    def track_action(
        self,
        action_name: str,
        params: dict,
        result: str,
        success: bool,
        duration_ms: Optional[float] = None,
    ) -> ActionEntry:
        """Track an executed action."""
        entry = ActionEntry(
            action_name=action_name,
            params=params,
            result=result,
            success=success,
            step_number=self.current_step,
            duration_ms=duration_ms,
        )
        self.actions.append(entry)
        return entry

    def increment_step(self) -> int:
        """Move to next step."""
        self.current_step += 1
        return self.current_step

    def get_recent_actions(self, limit: int = 10) -> list[ActionEntry]:
        """Get recent actions."""
        return self.actions[-limit:]

    def get_failed_actions(self) -> list[ActionEntry]:
        """Get all failed actions."""
        return [a for a in self.actions if not a.success]

    def get_goal_summary(self) -> dict:
        """Get summary of goal statuses."""
        summary = {status.value: 0 for status in GoalStatus}
        for goal in self.goals:
            summary[goal.status.value] += 1
        return summary

    def to_dict(self) -> dict:
        """Serialize state."""
        return {
            "current_step": self.current_step,
            "total_goals": len(self.goals),
            "total_actions": len(self.actions),
            "goal_summary": self.get_goal_summary(),
            "failed_actions_count": len(self.get_failed_actions()),
        }
