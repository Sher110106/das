from __future__ import annotations

import inspect
from typing import Optional

from supabase._sync.client import Client
from supabase._async.client import AsyncClient

from .client import get_supabase_client


class ActionRepository:
    """Repository for action persistence."""

    def __init__(self, client: Client | AsyncClient | None = None):
        self.client = client or get_supabase_client()

    async def record_action(
        self,
        session_id: str,
        action_name: str,
        params: dict,
        result: Optional[str],
        step_number: Optional[int],
    ) -> Optional[dict]:
        payload = {
            "session_id": session_id,
            "action_name": action_name,
            "action_params": params,
            "result": result,
            "step_number": step_number,
        }
        query = self.client.table("actions").insert(payload)
        result_obj = query.execute()
        result_obj = await result_obj if inspect.isawaitable(result_obj) else result_obj
        data = getattr(result_obj, "data", None) or []
        return data[0] if data else None

    async def list_actions(self, session_id: str) -> list[dict]:
        query = (
            self.client.table("actions")
            .select("*")
            .eq("session_id", session_id)
            .order("timestamp", desc=False)
        )
        result = query.execute()
        result = await result if inspect.isawaitable(result) else result
        return getattr(result, "data", None) or []
