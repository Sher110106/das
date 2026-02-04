import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.persistence.session_repo import SessionRepository
from src.persistence.action_repo import ActionRepository
from src.persistence.anomaly_repo import AnomalyRepository
from src.persistence.workflow_repo import WorkflowRepository


class FakeResult:
    def __init__(self, data):
        self.data = data


class FakeQuery:
    def __init__(self, data):
        self._data = data
        self.calls = []

    def insert(self, payload):
        self.calls.append(("insert", payload))
        return self

    def select(self, *args):
        self.calls.append(("select", args))
        return self

    def update(self, payload):
        self.calls.append(("update", payload))
        return self

    def eq(self, column, value):
        self.calls.append(("eq", (column, value)))
        return self

    def single(self):
        self.calls.append(("single", None))
        return self

    def order(self, *args, **kwargs):
        self.calls.append(("order", (args, kwargs)))
        return self

    def execute(self):
        self.calls.append(("execute", None))
        return FakeResult(self._data)


class FakeClient:
    def __init__(self, query: FakeQuery):
        self._query = query
        self.table_name = None
        self.rpc_calls = []

    def table(self, name: str):
        self.table_name = name
        return self._query

    def rpc(self, name: str, payload: dict):
        self.rpc_calls.append((name, payload))
        return self._query


class TestSessionRepository:
    """Test suite for SessionRepository."""

    @pytest.mark.asyncio
    async def test_create_session(self):
        query = FakeQuery(data=[{"id": "session-1"}])
        repo = SessionRepository(client=FakeClient(query))

        result = await repo.create_session("task-1", "steel-1")

        assert result["id"] == "session-1"
        assert ("insert", {"task_id": "task-1", "steel_session_id": "steel-1"}) in query.calls

    @pytest.mark.asyncio
    async def test_get_session(self):
        query = FakeQuery(data={"id": "session-1"})
        repo = SessionRepository(client=FakeClient(query))

        result = await repo.get_session("session-1")

        assert result["id"] == "session-1"
        assert ("eq", ("id", "session-1")) in query.calls
        assert ("single", None) in query.calls

    @pytest.mark.asyncio
    async def test_update_session(self):
        query = FakeQuery(data=[{"id": "session-1", "status": "completed"}])
        repo = SessionRepository(client=FakeClient(query))

        result = await repo.update_session("session-1", {"status": "completed"})

        assert result["status"] == "completed"
        assert ("update", {"status": "completed"}) in query.calls

    @pytest.mark.asyncio
    async def test_complete_session(self):
        query = FakeQuery(data=[{"id": "session-1", "status": "completed"}])
        repo = SessionRepository(client=FakeClient(query))

        result = await repo.complete_session(
            "session-1",
            {
                "total_actions": 2,
                "total_errors": 1,
                "pages_visited": 1,
                "avg_load_time_ms": 123.0,
            },
        )

        assert result["status"] == "completed"
        assert ("complete_session" in [call[0] for call in repo.client.rpc_calls])


class TestActionRepository:
    """Test suite for ActionRepository."""

    @pytest.mark.asyncio
    async def test_record_action(self):
        query = FakeQuery(data=[{"id": "action-1"}])
        repo = ActionRepository(client=FakeClient(query))

        result = await repo.record_action(
            "session-1",
            "click",
            {"selector": "#btn"},
            "ok",
            1,
        )

        assert result["id"] == "action-1"
        assert ("insert", {"session_id": "session-1", "action_name": "click", "action_params": {"selector": "#btn"}, "result": "ok", "step_number": 1}) in query.calls

    @pytest.mark.asyncio
    async def test_list_actions(self):
        query = FakeQuery(data=[{"id": "action-1"}])
        repo = ActionRepository(client=FakeClient(query))

        result = await repo.list_actions("session-1")

        assert len(result) == 1
        assert ("eq", ("session_id", "session-1")) in query.calls


class TestAnomalyRepository:
    """Test suite for AnomalyRepository."""

    @pytest.mark.asyncio
    async def test_record_anomaly(self):
        query = FakeQuery(data=[{"id": "anomaly-1"}])
        repo = AnomalyRepository(client=FakeClient(query))

        result = await repo.record_anomaly(
            "session-1",
            "console_error",
            "high",
            "https://example.com",
            {"message": "boom"},
        )

        assert result["id"] == "anomaly-1"
        assert ("insert", {"session_id": "session-1", "anomaly_type": "console_error", "severity": "high", "page_url": "https://example.com", "details": {"message": "boom"}}) in query.calls

    @pytest.mark.asyncio
    async def test_list_anomalies(self):
        query = FakeQuery(data=[{"id": "anomaly-1"}])
        repo = AnomalyRepository(client=FakeClient(query))

        result = await repo.list_anomalies("session-1")

        assert len(result) == 1
        assert ("eq", ("session_id", "session-1")) in query.calls


class TestWorkflowRepository:
    """Test suite for WorkflowRepository."""

    @pytest.mark.asyncio
    async def test_create_workflow(self):
        query = FakeQuery(data=[{"id": "workflow-1"}])
        repo = WorkflowRepository(client=FakeClient(query))

        result = await repo.create_workflow(
            "Login",
            "Test login",
            "example.com",
            [{"step": "go"}],
        )

        assert result["id"] == "workflow-1"
        assert ("insert", {"name": "Login", "description": "Test login", "domain": "example.com", "steps": [{"step": "go"}]}) in query.calls

    @pytest.mark.asyncio
    async def test_record_execution(self):
        query = FakeQuery(data=[{"execution_count": 2, "success_count": 2}])
        repo = WorkflowRepository(client=FakeClient(query))
        repo.get_workflow = AsyncMock(return_value={"execution_count": 1, "success_count": 1})
        repo.update_workflow = AsyncMock(return_value={"execution_count": 2, "success_count": 2})

        result = await repo.record_execution("workflow-1", success=True)

        assert result["execution_count"] == 2
        assert ("record_workflow_execution" in [call[0] for call in repo.client.rpc_calls])
