from dataclasses import dataclass
from typing import Any, Awaitable, Callable


@dataclass
class ActionRecord:
    """Record of a registered custom action."""

    name: str
    function: Callable[..., Awaitable[Any]]


class ActionRegistry:
    """Fallback registry when browser-use registry isn't initialized."""

    def __init__(self) -> None:
        self.actions: list[ActionRecord] = []

    def action(self, description: str, **_kwargs):
        """Return a decorator that leaves the function unchanged."""

        def decorator(func):
            self.actions.append(ActionRecord(description, func))
            return func

        return decorator
