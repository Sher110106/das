from __future__ import annotations

import inspect
from typing import Optional

from supabase._sync.client import Client
from supabase._async.client import AsyncClient

from .client import get_supabase_client


class WorkflowRepository:
    """Repository for workflow persistence."""

    @staticmethod
    def _sanitize_steps(steps: list[dict]) -> list[dict]:
        sanitized: list[dict] = []
        for raw in steps:
            if isinstance(raw, dict):
                step = dict(raw)
            else:
                step = dict(getattr(raw, "__dict__", {}))

            if "status" in step:
                status = step.get("status")
                if hasattr(status, "value"):
                    status = getattr(status, "value")
                elif status is not None and not isinstance(status, str):
                    status = str(status)
                step["status"] = status
            sanitized.append(step)
        return sanitized

    def __init__(self, client: Client | AsyncClient | None = None):
        self.client = client or get_supabase_client()

    async def create_workflow(
        self,
        name: str,
        description: Optional[str],
        domain: str,
        steps: list[dict],
    ) -> Optional[dict]:
        payload = {
            "name": name,
            "description": description,
            "domain": domain,
            "steps": self._sanitize_steps(steps),
        }
        query = self.client.table("workflows").insert(payload)
        result_obj = query.execute()
        result_obj = await result_obj if inspect.isawaitable(result_obj) else result_obj
        data = getattr(result_obj, "data", None) or []
        return data[0] if data else None

    async def get_workflow(self, workflow_id: str) -> Optional[dict]:
        query = self.client.table("workflows").select("*").eq("id", workflow_id).single()
        result = query.execute()
        result = await result if inspect.isawaitable(result) else result
        return getattr(result, "data", None)

    async def update_workflow(self, workflow_id: str, updates: dict) -> Optional[dict]:
        query = self.client.table("workflows").update(updates).eq("id", workflow_id)
        result = query.execute()
        result = await result if inspect.isawaitable(result) else result
        data = getattr(result, "data", None) or []
        return data[0] if data else None

    async def record_execution(self, workflow_id: str, success: bool) -> Optional[dict]:
        if hasattr(self.client, "rpc"):
            try:
                rpc_call = self.client.rpc(
                    "record_workflow_execution",
                    {"workflow_id": workflow_id, "success": success},
                )
                result = rpc_call.execute()
                result = await result if inspect.isawaitable(result) else result
                data = getattr(result, "data", None) or []
                return data[0] if data else None
            except Exception:
                pass

        current = await self.get_workflow(workflow_id)
        if not current:
            return None

        execution_count = (current.get("execution_count") or 0) + 1
        success_count = (current.get("success_count") or 0) + (1 if success else 0)

        update = {
            "execution_count": execution_count,
            "success_count": success_count,
        }
        return await self.update_workflow(workflow_id, update)

    async def list_by_domain(self, domain: str) -> list[dict]:
        query = self.client.table("workflows").select("*").eq("domain", domain)
        result = query.execute()
        result = await result if inspect.isawaitable(result) else result
        return getattr(result, "data", None) or []
