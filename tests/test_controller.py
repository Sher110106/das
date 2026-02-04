import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio

from src.controller.session_controller import SessionAwareController
from src.controller.memory import MemoryManager
from src.controller.state import StateTracker, GoalStatus


class TestMemoryManager:
    """Test suite for MemoryManager."""

    def test_store_and_recall(self):
        """Test basic store and recall."""
        manager = MemoryManager()

        manager.store("context", "test content", step_number=1)

        result = manager.recall("context")
        assert result == "test content"

    def test_recall_nonexistent(self):
        """Test recall of nonexistent memory."""
        manager = MemoryManager()

        result = manager.recall("nonexistent")
        assert result is None

    def test_store_overwrites(self):
        """Test that store overwrites existing memory."""
        manager = MemoryManager()

        manager.store("context", "first")
        manager.store("context", "second")

        assert manager.recall("context") == "second"

    def test_recall_with_metadata(self):
        """Test recall with full metadata."""
        manager = MemoryManager()

        manager.store("context", "content", step_number=5, metadata={"source": "test"})

        entry = manager.recall_with_metadata("context")
        assert entry.content == "content"
        assert entry.step_number == 5
        assert entry.metadata["source"] == "test"

    def test_get_all(self):
        """Test getting all memory contents."""
        manager = MemoryManager()

        manager.store("a", "value_a")
        manager.store("b", "value_b")

        all_memory = manager.get_all()
        assert all_memory == {"a": "value_a", "b": "value_b"}

    def test_history_tracking(self):
        """Test that history is tracked."""
        manager = MemoryManager()

        manager.store("a", "1")
        manager.store("a", "2")
        manager.store("b", "3")

        history = manager.get_history(limit=10)
        assert len(history) == 3

    def test_clear_specific(self):
        """Test clearing specific memory type."""
        manager = MemoryManager()

        manager.store("a", "value_a")
        manager.store("b", "value_b")
        manager.clear("a")

        assert manager.recall("a") is None
        assert manager.recall("b") == "value_b"

    def test_clear_all(self):
        """Test clearing all memory."""
        manager = MemoryManager()

        manager.store("a", "value_a")
        manager.store("b", "value_b")
        manager.clear()

        assert manager.get_all() == {}


class TestStateTracker:
    """Test suite for StateTracker."""

    def test_track_goal(self):
        """Test goal tracking."""
        tracker = StateTracker()

        entry = tracker.track_goal("Login to site", GoalStatus.COMPLETED)

        assert entry.goal == "Login to site"
        assert entry.status == GoalStatus.COMPLETED
        assert len(tracker.goals) == 1

    def test_track_action(self):
        """Test action tracking."""
        tracker = StateTracker()

        entry = tracker.track_action(
            action_name="click",
            params={"selector": "#btn"},
            result="success",
            success=True,
            duration_ms=150,
        )

        assert entry.action_name == "click"
        assert entry.success is True
        assert entry.duration_ms == 150
        assert len(tracker.actions) == 1

    def test_increment_step(self):
        """Test step incrementing."""
        tracker = StateTracker()

        assert tracker.current_step == 0
        tracker.increment_step()
        assert tracker.current_step == 1

    def test_get_failed_actions(self):
        """Test getting failed actions."""
        tracker = StateTracker()

        tracker.track_action("click", {}, "success", True)
        tracker.track_action("type", {}, "failed", False)
        tracker.track_action("click", {}, "success", True)
        tracker.track_action("navigate", {}, "timeout", False)

        failed = tracker.get_failed_actions()
        assert len(failed) == 2
        assert failed[0].action_name == "type"
        assert failed[1].action_name == "navigate"

    def test_get_goal_summary(self):
        """Test goal summary."""
        tracker = StateTracker()

        tracker.track_goal("Goal 1", GoalStatus.COMPLETED)
        tracker.track_goal("Goal 2", GoalStatus.COMPLETED)
        tracker.track_goal("Goal 3", GoalStatus.FAILED)
        tracker.track_goal("Goal 4", GoalStatus.PENDING)

        summary = tracker.get_goal_summary()
        assert summary["completed"] == 2
        assert summary["failed"] == 1
        assert summary["pending"] == 1

    def test_step_number_on_entries(self):
        """Test that step number is tracked on entries."""
        tracker = StateTracker()

        tracker.track_goal("Goal 1", GoalStatus.PENDING)
        tracker.increment_step()
        tracker.track_goal("Goal 2", GoalStatus.PENDING)
        tracker.increment_step()
        tracker.track_action("click", {}, "ok", True)

        assert tracker.goals[0].step_number == 0
        assert tracker.goals[1].step_number == 1
        assert tracker.actions[0].step_number == 2


class TestSessionAwareController:
    """Test suite for SessionAwareController."""

    @pytest.fixture
    def controller(self):
        """Create controller instance."""
        with patch("browser_use.Controller.__init__", return_value=None):
            ctrl = SessionAwareController()
            ctrl.page = MagicMock()
            return ctrl

    def test_initialize_session(self, controller):
        """Test session initialization."""
        controller.initialize_session("session-123")

        assert controller.session_id == "session-123"

    def test_memory_integration(self, controller):
        """Test memory is accessible."""
        controller.memory.store("test", "value")

        assert controller.memory.recall("test") == "value"

    def test_state_integration(self, controller):
        """Test state tracker is accessible."""
        controller.state.track_goal("Test goal", GoalStatus.PENDING)

        assert len(controller.state.goals) == 1

    def test_get_state_snapshot(self, controller):
        """Test state snapshot generation."""
        controller.initialize_session("session-123")
        controller.memory.store("context", "test")
        controller.state.track_goal("Goal", GoalStatus.COMPLETED)
        controller.state.track_action("click", {}, "ok", True)

        snapshot = controller.get_state_snapshot()

        assert snapshot["session_id"] == "session-123"
        assert "memory" in snapshot
        assert "state" in snapshot
        assert len(snapshot["goals"]) == 1
        assert len(snapshot["actions"]) == 1

    @pytest.mark.asyncio
    async def test_capture_performance_metrics_action(self, controller):
        """Test performance metrics capture."""
        assert any(
            action.name == "Capture performance metrics" for action in controller._actions
        )

    @pytest.mark.asyncio
    async def test_detect_anomalies_action(self, controller):
        """Test anomaly detection."""
        assert any(action.name == "Detect page anomalies" for action in controller._actions)


@pytest.mark.integration
class TestControllerIntegration:
    """Integration tests for controller with real browser."""

    @pytest_asyncio.fixture
    async def browser_controller(self):
        """Create controller with real browser connection."""
        pass

    @pytest.mark.asyncio
    async def test_full_session_workflow(self, browser_controller):
        """Test complete session workflow."""
        pass
