from __future__ import annotations

import json
from typing import Any


def format_text_chunk(content: str) -> str:
    """Format a text chunk in Vercel AI SDK streaming format."""
    return f"0:{json.dumps(content)}\n"


def format_tool_call(tool_call_id: str, tool_name: str) -> str:
    """Format a tool call chunk."""
    payload = {"toolCallId": tool_call_id, "toolName": tool_name}
    return f"9:{json.dumps(payload)}\n"


def format_custom_event(event_type: str, data: Any) -> str:
    """Format a custom event chunk."""
    payload = {"type": event_type, "data": data}
    return f"8:{json.dumps(payload)}\n"


def format_step_complete(step_number: int) -> str:
    """Format a step completion event."""
    payload = {"type": "step", "step": step_number, "status": "complete"}
    return f"8:{json.dumps(payload)}\n"
