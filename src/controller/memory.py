from dataclasses import dataclass, field
from typing import Any, Optional
import time


@dataclass
class MemoryEntry:
    """Single memory entry with metadata."""

    content: Any
    memory_type: str
    timestamp: float = field(default_factory=time.time)
    step_number: int = 0
    metadata: dict = field(default_factory=dict)


class MemoryManager:
    """
    Manages session memory across page navigations.

    Memory types:
    - 'context': General task context
    - 'extracted': Extracted data from pages
    - 'decisions': Agent decisions and reasoning
    - 'errors': Error states encountered
    """

    def __init__(self) -> None:
        self._memory: dict[str, MemoryEntry] = {}
        self._history: list[MemoryEntry] = []

    def store(
        self,
        memory_type: str,
        content: Any,
        step_number: int = 0,
        metadata: Optional[dict] = None,
    ) -> None:
        """Store or update memory entry."""
        entry = MemoryEntry(
            content=content,
            memory_type=memory_type,
            step_number=step_number,
            metadata=metadata or {},
        )
        self._memory[memory_type] = entry
        self._history.append(entry)

    def recall(self, memory_type: str) -> Optional[Any]:
        """Retrieve memory content by type."""
        entry = self._memory.get(memory_type)
        return entry.content if entry else None

    def recall_with_metadata(self, memory_type: str) -> Optional[MemoryEntry]:
        """Retrieve full memory entry."""
        return self._memory.get(memory_type)

    def get_all(self) -> dict[str, Any]:
        """Get all current memory contents."""
        return {k: v.content for k, v in self._memory.items()}

    def get_history(self, limit: int = 10) -> list[MemoryEntry]:
        """Get recent memory history."""
        return self._history[-limit:]

    def clear(self, memory_type: Optional[str] = None) -> None:
        """Clear memory (specific type or all)."""
        if memory_type:
            self._memory.pop(memory_type, None)
        else:
            self._memory.clear()

    def to_dict(self) -> dict:
        """Serialize memory state."""
        return {
            "current": {k: v.__dict__ for k, v in self._memory.items()},
            "history_count": len(self._history),
        }
