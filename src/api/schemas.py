from __future__ import annotations

from typing import Optional
from pydantic import BaseModel


class TaskCreateRequest(BaseModel):
    task: str
    url: Optional[str] = None
    task_id: Optional[str] = None


class TaskResponse(BaseModel):
    task_id: str
    status: str


class TaskStatusResponse(BaseModel):
    task_id: str
    status: str
