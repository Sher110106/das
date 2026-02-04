from __future__ import annotations

import inspect
from typing import Optional

from supabase._sync.client import Client
from supabase._async.client import AsyncClient

from .client import get_supabase_client


class SessionRepository:
    """Repository for session persistence."""

    def __init__(self, client: Client | AsyncClient | None = None):
        self.client = client or get_supabase_client()

    async def create_session(self, task_id: str, steel_session_id: str) -> Optional[dict]:
        payload = {
            "task_id": task_id,
            "steel_session_id": steel_session_id,
        }
        result = self.client.table("sessions").insert(payload).execute()
        result = await result if inspect.isawaitable(result) else result
        data = getattr(result, "data", None) or []
        return data[0] if data else None

    async def get_session(self, session_id: str) -> Optional[dict]:
        query = self.client.table("sessions").select("*").eq("id", session_id).single()
        result = query.execute()
        result = await result if inspect.isawaitable(result) else result
        return getattr(result, "data", None)

    async def update_session(self, session_id: str, updates: dict) -> Optional[dict]:
        query = self.client.table("sessions").update(updates).eq("id", session_id)
        result = query.execute()
        result = await result if inspect.isawaitable(result) else result
        data = getattr(result, "data", None) or []
        return data[0] if data else None

    async def complete_session(self, session_id: str, metrics: dict) -> Optional[dict]:
        payload = {
            "session_id": session_id,
            "status": "completed",
            "total_actions": metrics.get("total_actions", 0),
            "total_errors": metrics.get("total_errors", 0),
            "pages_visited": metrics.get("pages_visited", 0),
            "avg_load_time_ms": metrics.get("avg_load_time_ms"),
        }

        if hasattr(self.client, "rpc"):
            try:
                rpc_call = self.client.rpc("complete_session", payload)
                result = rpc_call.execute()
                result = await result if inspect.isawaitable(result) else result
                data = getattr(result, "data", None) or []
                return data[0] if data else None
            except Exception:
                pass

        updates = {
            "status": "completed",
            "total_actions": payload["total_actions"],
            "total_errors": payload["total_errors"],
            "pages_visited": payload["pages_visited"],
            "avg_load_time_ms": payload["avg_load_time_ms"],
        }
        return await self.update_session(session_id, updates)
