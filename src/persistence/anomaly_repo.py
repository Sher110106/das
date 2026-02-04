from __future__ import annotations

import inspect
from typing import Optional

from supabase._sync.client import Client
from supabase._async.client import AsyncClient

from .client import get_supabase_client


class AnomalyRepository:
    """Repository for anomaly persistence."""

    def __init__(self, client: Client | AsyncClient | None = None):
        self.client = client or get_supabase_client()

    async def record_anomaly(
        self,
        session_id: str,
        anomaly_type: str,
        severity: str,
        page_url: Optional[str],
        details: dict,
    ) -> Optional[dict]:
        payload = {
            "session_id": session_id,
            "anomaly_type": anomaly_type,
            "severity": severity,
            "page_url": page_url,
            "details": details,
        }
        query = self.client.table("anomalies").insert(payload)
        result_obj = query.execute()
        result_obj = await result_obj if inspect.isawaitable(result_obj) else result_obj
        data = getattr(result_obj, "data", None) or []
        return data[0] if data else None

    async def list_anomalies(self, session_id: str) -> list[dict]:
        query = (
            self.client.table("anomalies")
            .select("*")
            .eq("session_id", session_id)
            .order("timestamp", desc=False)
        )
        result = query.execute()
        result = await result if inspect.isawaitable(result) else result
        return getattr(result, "data", None) or []
