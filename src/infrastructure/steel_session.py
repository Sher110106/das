from typing import Optional
import asyncio
import inspect

from steel import Steel

from .steel_config import SteelConfig


class SteelSessionManager:
    """
    Manages Steel.dev browser sessions.

    Responsibilities:
    - Create sessions with configured options
    - Track active sessions per task
    - Generate CDP URLs for browser-use
    - Release sessions on completion
    - Health check for session validity
    """

    def __init__(self, config: Optional[SteelConfig] = None):
        self.config = config or SteelConfig()
        self.client = Steel(steel_api_key=self.config.STEEL_API_KEY)
        self.active_sessions: dict[str, str] = {}  # task_id -> session_id
        self._lock = asyncio.Lock()

    async def create_session(self, task_id: str) -> str:
        """Create a new Steel session for a task."""
        async with self._lock:
            if task_id in self.active_sessions:
                if await self._is_session_alive(self.active_sessions[task_id]):
                    return self.active_sessions[task_id]

            create_result = self.client.sessions.create(
                use_proxy=self.config.ENABLE_PROXY,
                solve_captcha=self.config.ENABLE_CAPTCHA_SOLVING,
                api_timeout=self.config.SESSION_TIMEOUT * 1000,
                dimensions={
                    "width": self.config.VIEWPORT_WIDTH,
                    "height": self.config.VIEWPORT_HEIGHT,
                },
            )
            session = (
                await create_result
                if inspect.isawaitable(create_result)
                else create_result
            )

            self.active_sessions[task_id] = session.id
            return session.id

    def _retrieve_session(self, session_id: str):
        """Retrieve session details from the Steel client."""
        if hasattr(self.client.sessions, "retrieve"):
            return self.client.sessions.retrieve(session_id)
        return self.client.sessions.get(session_id)

    async def _is_session_alive(self, session_id: str) -> bool:
        """Check if a session is still active."""
        try:
            result = self._retrieve_session(session_id)
            session = await result if inspect.isawaitable(result) else result
            status = getattr(session, "status", None)
            if isinstance(status, str):
                return status in {"active", "live"}
            # If the status isn't a string (e.g., mocked object), assume alive.
            return True
        except Exception:
            return False

    def get_cdp_url(self, session_id: str) -> str:
        """Generate CDP WebSocket URL for browser-use connection."""
        return (
            f"{self.config.STEEL_CONNECT_URL}?apiKey={self.config.STEEL_API_KEY}"
            f"&sessionId={session_id}"
        )

    async def release_session(self, task_id: str) -> bool:
        """Release a session when task completes."""
        async with self._lock:
            if task_id not in self.active_sessions:
                return False

            session_id = self.active_sessions[task_id]
            try:
                release_result = self.client.sessions.release(session_id)
                if inspect.isawaitable(release_result):
                    await release_result
            except Exception:
                pass

            del self.active_sessions[task_id]
            return True

    async def get_session_info(self, task_id: str) -> Optional[dict]:
        """Get information about a session."""
        if task_id not in self.active_sessions:
            return None

        session_id = self.active_sessions[task_id]
        try:
            result = self._retrieve_session(session_id)
            session = await result if inspect.isawaitable(result) else result
            return {
                "session_id": session.id,
                "status": session.status,
                "created_at": session.created_at,
            }
        except Exception:
            return None

    async def cleanup_all(self) -> None:
        """Release all active sessions."""
        tasks = list(self.active_sessions.keys())
        for task_id in tasks:
            await self.release_session(task_id)
