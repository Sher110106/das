from typing import Optional, Protocol


class ISessionManager(Protocol):
    """Interface for session managers."""

    async def create_session(self, task_id: str) -> str:
        """Create or get existing session for task."""
        ...

    def get_cdp_url(self, session_id: str) -> str:
        """Get CDP connection URL."""
        ...

    async def release_session(self, task_id: str) -> bool:
        """Release session for task."""
        ...

    async def get_session_info(self, task_id: str) -> Optional[dict]:
        """Get session information."""
        ...
