from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from ..dependencies import TaskStore, get_task_store, get_task_runner
from ..schemas import TaskCreateRequest, TaskResponse, TaskStatusResponse
from ..streaming import format_text_chunk

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.post("", response_model=TaskResponse)
async def create_task(
    payload: TaskCreateRequest,
    store: TaskStore = Depends(get_task_store),
    runner=Depends(get_task_runner),
) -> TaskResponse:
    task_id = payload.task_id or str(uuid.uuid4())
    record = store.create(task_id, payload.task, payload.url)
    runner.start(record)
    return TaskResponse(task_id=task_id, status="created")


@router.get("/{task_id}", response_model=TaskStatusResponse)
async def get_task_status(
    task_id: str,
    store: TaskStore = Depends(get_task_store),
) -> TaskStatusResponse:
    task = store.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskStatusResponse(task_id=task_id, status=task.status)


@router.get("/{task_id}/stream")
async def stream_task(
    task_id: str,
    store: TaskStore = Depends(get_task_store),
):
    task = store.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    async def generate():
        while True:
            item = await task.queue.get()
            if item is None:
                break
            yield item

    return StreamingResponse(generate(), media_type="text/event-stream")
