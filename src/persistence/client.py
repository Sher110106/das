from __future__ import annotations

import os
from typing import Optional

from supabase import create_client, create_async_client
from supabase._sync.client import Client
from supabase._async.client import AsyncClient


def get_supabase_client(
    url: Optional[str] = None,
    key: Optional[str] = None,
    async_client: bool = False,
) -> Client | AsyncClient:
    """Create a Supabase client from environment or provided values."""
    supabase_url = url or os.getenv("SUPABASE_URL")
    supabase_key = key or os.getenv("SUPABASE_KEY")

    if not supabase_url or not supabase_key:
        raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set")

    if async_client:
        return create_async_client(supabase_url, supabase_key)

    return create_client(supabase_url, supabase_key)
