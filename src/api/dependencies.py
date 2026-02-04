from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Dict, Optional


@dataclass
class TaskRecord:
    task_id: str
    task: str
    url: Optional[str]
    status: str
    created_at: float = field(default_factory=time.time)
    queue: asyncio.Queue[str | None] = field(default_factory=asyncio.Queue)
    done: asyncio.Event = field(default_factory=asyncio.Event)
    error: Optional[str] = None
    result: Optional[dict] = None


class TaskStore:
    """In-memory task store for API layer."""

    def __init__(self) -> None:
        self._tasks: Dict[str, TaskRecord] = {}

    def create(self, task_id: str, task: str, url: Optional[str]) -> TaskRecord:
        record = TaskRecord(task_id=task_id, task=task, url=url, status="created")
        self._tasks[task_id] = record
        return record

    def get(self, task_id: str) -> TaskRecord | None:
        return self._tasks.get(task_id)


_task_store = TaskStore()


def get_task_store() -> TaskStore:
    return _task_store


_task_runner: Optional["TaskRunner"] = None


def get_task_runner() -> "TaskRunner":
    from .runner import TaskRunner

    global _task_runner
    if _task_runner is None:
        _task_runner = TaskRunner(get_task_store())
    return _task_runner
