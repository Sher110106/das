import pytest
from httpx import AsyncClient, ASGITransport

from src.api.app import app
from src.api.streaming import (
    format_text_chunk,
    format_tool_call,
    format_custom_event,
    format_step_complete,
)


class TestTaskAPI:
    """Test suite for Task API."""

    @pytest.mark.asyncio
    async def test_create_task(self):
        """Test task creation endpoint."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/tasks",
                json={"task": "Login to site", "url": "https://example.com"},
            )
            assert response.status_code == 200
            data = response.json()
            assert "task_id" in data
            assert data["status"] == "created"

    @pytest.mark.asyncio
    async def test_get_task_status(self):
        """Test task status endpoint."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            create = await client.post(
                "/api/tasks",
                json={"task": "Login to site", "url": "https://example.com"},
            )
            task_id = create.json()["task_id"]

            response = await client.get(f"/api/tasks/{task_id}")
            assert response.status_code == 200
            data = response.json()
            assert data["task_id"] == task_id

    @pytest.mark.asyncio
    async def test_stream_task(self):
        """Test task streaming endpoint."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            create = await client.post(
                "/api/tasks",
                json={"task": "Login to site", "url": "https://example.com"},
            )
            task_id = create.json()["task_id"]

            async with client.stream("GET", f"/api/tasks/{task_id}/stream") as response:
                assert response.status_code == 200
                body = await response.aread()
                assert b"0:" in body


class TestStreaming:
    """Test suite for Vercel AI SDK streaming."""

    def test_format_text_chunk(self):
        """Test text chunk formatting."""
        chunk = format_text_chunk("hello")
        assert chunk.startswith("0:")
        assert chunk.endswith("\n")

    def test_format_tool_call(self):
        """Test tool call formatting."""
        chunk = format_tool_call("tool-1", "search")
        assert chunk.startswith("9:")
        assert "toolCallId" in chunk

    def test_format_custom_event(self):
        """Test custom event formatting."""
        chunk = format_custom_event("metrics", {"count": 1})
        assert chunk.startswith("8:")
        assert "metrics" in chunk

    def test_format_step_complete(self):
        chunk = format_step_complete(3)
        assert chunk.startswith("8:")
        assert "step" in chunk
