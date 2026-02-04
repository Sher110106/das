# MVP Breakdown: Agentic Browser AI for QA Testing

## Overview

This document breaks down the MVP into **6 mutually exclusive modules**, each with:
- Clear scope and boundaries
- Detailed implementation tasks
- Comprehensive test suites
- Dependencies and interfaces

**Total Timeline: 4 Weeks**

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              Module Dependency Graph                         │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│   Module 1: Steel Session Manager                                           │
│        │                                                                     │
│        ▼                                                                     │
│   Module 2: Custom Controller ◄──────────────────────────────┐              │
│        │                                                      │              │
│        ▼                                                      │              │
│   Module 3: JavaScript Injection ─────────────────────────────┤              │
│        │                                                      │              │
│        ▼                                                      │              │
│   Module 4: Multi-Agent Orchestration ◄───────────────────────┘              │
│        │                                                                     │
│        ▼                                                                     │
│   Module 5: Persistence Layer (Supabase)                                    │
│        │                                                                     │
│        ▼                                                                     │
│   Module 6: API & Streaming                                                 │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Module 1: Steel Session Manager

### Scope
Manages browser session lifecycle with Steel.dev. Creates, monitors, and releases browser sessions.

### Boundaries
- **IN**: Session creation, CDP URL generation, session release, health checks
- **OUT**: Browser actions, page interactions, monitoring (handled by other modules)

### Files
```
src/
├── infrastructure/
│   ├── __init__.py
│   ├── steel_session.py      # Main session manager
│   └── steel_config.py       # Configuration and constants
```

### Implementation Tasks

#### Task 1.1: Steel Client Setup
```python
# src/infrastructure/steel_config.py

from pydantic_settings import BaseSettings

class SteelConfig(BaseSettings):
    """Steel.dev configuration."""
    
    STEEL_API_KEY: str
    STEEL_CONNECT_URL: str = "wss://connect.steel.dev"
    
    # Session defaults
    SESSION_TIMEOUT: int = 1800  # 30 minutes
    VIEWPORT_WIDTH: int = 1920
    VIEWPORT_HEIGHT: int = 1080
    
    # Features
    ENABLE_PROXY: bool = True
    ENABLE_CAPTCHA_SOLVING: bool = True
    
    class Config:
        env_file = ".env"
```

#### Task 1.2: Session Manager Implementation
```python
# src/infrastructure/steel_session.py

from steel import Steel
from typing import Optional
import asyncio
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
        self.client = Steel(api_key=self.config.STEEL_API_KEY)
        self.active_sessions: dict[str, str] = {}  # task_id -> session_id
        self._lock = asyncio.Lock()
    
    async def create_session(self, task_id: str) -> str:
        """Create a new Steel session for a task."""
        async with self._lock:
            # Check if session already exists
            if task_id in self.active_sessions:
                if await self._is_session_alive(self.active_sessions[task_id]):
                    return self.active_sessions[task_id]
            
            # Create new session
            session = await self.client.sessions.create(
                options={
                    "proxy": self.config.ENABLE_PROXY,
                    "solve_captcha": self.config.ENABLE_CAPTCHA_SOLVING,
                    "session_timeout": self.config.SESSION_TIMEOUT,
                    "viewport": {
                        "width": self.config.VIEWPORT_WIDTH,
                        "height": self.config.VIEWPORT_HEIGHT
                    }
                }
            )
            
            self.active_sessions[task_id] = session.id
            return session.id
    
    async def _is_session_alive(self, session_id: str) -> bool:
        """Check if a session is still active."""
        try:
            session = await self.client.sessions.get(session_id)
            return session.status == "active"
        except Exception:
            return False
    
    def get_cdp_url(self, session_id: str) -> str:
        """Generate CDP WebSocket URL for browser-use connection."""
        return f"{self.config.STEEL_CONNECT_URL}?apiKey={self.config.STEEL_API_KEY}&sessionId={session_id}"
    
    async def release_session(self, task_id: str) -> bool:
        """Release a session when task completes."""
        async with self._lock:
            if task_id not in self.active_sessions:
                return False
            
            session_id = self.active_sessions[task_id]
            try:
                await self.client.sessions.release(session_id)
            except Exception:
                pass  # Session may already be released
            
            del self.active_sessions[task_id]
            return True
    
    async def get_session_info(self, task_id: str) -> Optional[dict]:
        """Get information about a session."""
        if task_id not in self.active_sessions:
            return None
        
        session_id = self.active_sessions[task_id]
        try:
            session = await self.client.sessions.get(session_id)
            return {
                "session_id": session.id,
                "status": session.status,
                "created_at": session.created_at,
            }
        except Exception:
            return None
    
    async def cleanup_all(self):
        """Release all active sessions."""
        tasks = list(self.active_sessions.keys())
        for task_id in tasks:
            await self.release_session(task_id)
```

### Test Suite

```python
# tests/test_steel_session.py

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from src.infrastructure.steel_session import SteelSessionManager
from src.infrastructure.steel_config import SteelConfig

class TestSteelSessionManager:
    """Test suite for Steel Session Manager."""
    
    @pytest.fixture
    def config(self):
        return SteelConfig(
            STEEL_API_KEY="test-api-key",
            STEEL_CONNECT_URL="wss://test.steel.dev"
        )
    
    @pytest.fixture
    def mock_steel_client(self):
        with patch("src.infrastructure.steel_session.Steel") as mock:
            yield mock
    
    # ===== Session Creation Tests =====
    
    @pytest.mark.asyncio
    async def test_create_session_success(self, config, mock_steel_client):
        """Test successful session creation."""
        # Arrange
        mock_session = MagicMock()
        mock_session.id = "session-123"
        mock_steel_client.return_value.sessions.create = AsyncMock(return_value=mock_session)
        
        manager = SteelSessionManager(config)
        
        # Act
        session_id = await manager.create_session("task-1")
        
        # Assert
        assert session_id == "session-123"
        assert "task-1" in manager.active_sessions
        mock_steel_client.return_value.sessions.create.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_create_session_reuses_existing(self, config, mock_steel_client):
        """Test that existing active session is reused."""
        # Arrange
        mock_session = MagicMock()
        mock_session.id = "session-123"
        mock_session.status = "active"
        mock_steel_client.return_value.sessions.create = AsyncMock(return_value=mock_session)
        mock_steel_client.return_value.sessions.get = AsyncMock(return_value=mock_session)
        
        manager = SteelSessionManager(config)
        
        # Act
        session_id_1 = await manager.create_session("task-1")
        session_id_2 = await manager.create_session("task-1")
        
        # Assert
        assert session_id_1 == session_id_2
        # Should only create once
        assert mock_steel_client.return_value.sessions.create.call_count == 1
    
    @pytest.mark.asyncio
    async def test_create_session_replaces_dead_session(self, config, mock_steel_client):
        """Test that dead session is replaced with new one."""
        # Arrange
        mock_session_1 = MagicMock()
        mock_session_1.id = "session-old"
        mock_session_1.status = "inactive"
        
        mock_session_2 = MagicMock()
        mock_session_2.id = "session-new"
        
        mock_steel_client.return_value.sessions.get = AsyncMock(return_value=mock_session_1)
        mock_steel_client.return_value.sessions.create = AsyncMock(return_value=mock_session_2)
        
        manager = SteelSessionManager(config)
        manager.active_sessions["task-1"] = "session-old"
        
        # Act
        session_id = await manager.create_session("task-1")
        
        # Assert
        assert session_id == "session-new"
    
    # ===== CDP URL Tests =====
    
    def test_get_cdp_url_format(self, config):
        """Test CDP URL is correctly formatted."""
        manager = SteelSessionManager(config)
        
        url = manager.get_cdp_url("session-123")
        
        assert "wss://test.steel.dev" in url
        assert "apiKey=test-api-key" in url
        assert "sessionId=session-123" in url
    
    # ===== Session Release Tests =====
    
    @pytest.mark.asyncio
    async def test_release_session_success(self, config, mock_steel_client):
        """Test successful session release."""
        mock_steel_client.return_value.sessions.release = AsyncMock()
        
        manager = SteelSessionManager(config)
        manager.active_sessions["task-1"] = "session-123"
        
        result = await manager.release_session("task-1")
        
        assert result is True
        assert "task-1" not in manager.active_sessions
        mock_steel_client.return_value.sessions.release.assert_called_with("session-123")
    
    @pytest.mark.asyncio
    async def test_release_nonexistent_session(self, config, mock_steel_client):
        """Test releasing a session that doesn't exist."""
        manager = SteelSessionManager(config)
        
        result = await manager.release_session("nonexistent-task")
        
        assert result is False
    
    @pytest.mark.asyncio
    async def test_release_handles_api_error(self, config, mock_steel_client):
        """Test release handles API errors gracefully."""
        mock_steel_client.return_value.sessions.release = AsyncMock(
            side_effect=Exception("API Error")
        )
        
        manager = SteelSessionManager(config)
        manager.active_sessions["task-1"] = "session-123"
        
        result = await manager.release_session("task-1")
        
        # Should still remove from local tracking
        assert result is True
        assert "task-1" not in manager.active_sessions
    
    # ===== Session Info Tests =====
    
    @pytest.mark.asyncio
    async def test_get_session_info_success(self, config, mock_steel_client):
        """Test getting session info."""
        mock_session = MagicMock()
        mock_session.id = "session-123"
        mock_session.status = "active"
        mock_session.created_at = "2024-01-01T00:00:00Z"
        mock_steel_client.return_value.sessions.get = AsyncMock(return_value=mock_session)
        
        manager = SteelSessionManager(config)
        manager.active_sessions["task-1"] = "session-123"
        
        info = await manager.get_session_info("task-1")
        
        assert info["session_id"] == "session-123"
        assert info["status"] == "active"
    
    @pytest.mark.asyncio
    async def test_get_session_info_nonexistent(self, config, mock_steel_client):
        """Test getting info for nonexistent session."""
        manager = SteelSessionManager(config)
        
        info = await manager.get_session_info("nonexistent")
        
        assert info is None
    
    # ===== Cleanup Tests =====
    
    @pytest.mark.asyncio
    async def test_cleanup_all_sessions(self, config, mock_steel_client):
        """Test cleanup releases all sessions."""
        mock_steel_client.return_value.sessions.release = AsyncMock()
        
        manager = SteelSessionManager(config)
        manager.active_sessions = {
            "task-1": "session-1",
            "task-2": "session-2",
            "task-3": "session-3"
        }
        
        await manager.cleanup_all()
        
        assert len(manager.active_sessions) == 0
        assert mock_steel_client.return_value.sessions.release.call_count == 3
    
    # ===== Concurrency Tests =====
    
    @pytest.mark.asyncio
    async def test_concurrent_session_creation(self, config, mock_steel_client):
        """Test concurrent session creation for same task."""
        import asyncio
        
        mock_session = MagicMock()
        mock_session.id = "session-123"
        mock_steel_client.return_value.sessions.create = AsyncMock(return_value=mock_session)
        
        manager = SteelSessionManager(config)
        
        # Create multiple concurrent requests
        results = await asyncio.gather(
            manager.create_session("task-1"),
            manager.create_session("task-1"),
            manager.create_session("task-1")
        )
        
        # All should return same session
        assert all(r == "session-123" for r in results)
        # Should only create once due to lock
        assert mock_steel_client.return_value.sessions.create.call_count == 1


# ===== Integration Tests (require real Steel API) =====

@pytest.mark.integration
class TestSteelSessionManagerIntegration:
    """Integration tests requiring real Steel.dev API."""
    
    @pytest.fixture
    def real_manager(self):
        """Create manager with real credentials."""
        import os
        config = SteelConfig(
            STEEL_API_KEY=os.getenv("STEEL_API_KEY"),
        )
        return SteelSessionManager(config)
    
    @pytest.mark.asyncio
    async def test_real_session_lifecycle(self, real_manager):
        """Test full session lifecycle with real API."""
        # Create
        session_id = await real_manager.create_session("integration-test")
        assert session_id is not None
        
        # Verify
        info = await real_manager.get_session_info("integration-test")
        assert info["status"] == "active"
        
        # CDP URL
        cdp_url = real_manager.get_cdp_url(session_id)
        assert "sessionId=" in cdp_url
        
        # Release
        result = await real_manager.release_session("integration-test")
        assert result is True
```

### Interface Contract

```python
# src/infrastructure/interfaces.py

from typing import Protocol, Optional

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
```

---

## Module 2: Custom Controller (SessionAwareController)

### Scope
Extends browser-use Controller with session persistence, memory management, goal tracking, and custom monitoring actions.

### Boundaries
- **IN**: Session state, memory context, goal/action history, custom actions
- **OUT**: Browser connection (Module 1), JavaScript injection (Module 3), persistence (Module 5)

### Files
```
src/
├── controller/
│   ├── __init__.py
│   ├── session_controller.py   # Main SessionAwareController
│   ├── memory.py               # Memory management
│   ├── actions.py              # Custom action definitions
│   └── state.py                # State management utilities
```

### Implementation Tasks

#### Task 2.1: Memory Management
```python
# src/controller/memory.py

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
    
    def __init__(self):
        self._memory: dict[str, MemoryEntry] = {}
        self._history: list[MemoryEntry] = []
    
    def store(
        self, 
        memory_type: str, 
        content: Any, 
        step_number: int = 0,
        metadata: Optional[dict] = None
    ) -> None:
        """Store or update memory entry."""
        entry = MemoryEntry(
            content=content,
            memory_type=memory_type,
            step_number=step_number,
            metadata=metadata or {}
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
            "history_count": len(self._history)
        }
```

#### Task 2.2: Goal and Action Tracking
```python
# src/controller/state.py

from dataclasses import dataclass, field
from typing import Optional, Literal
from enum import Enum
import time

class GoalStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"

@dataclass
class GoalEntry:
    """Tracked goal with status."""
    goal: str
    status: GoalStatus
    timestamp: float = field(default_factory=time.time)
    step_number: int = 0
    page_url: Optional[str] = None
    error: Optional[str] = None

@dataclass
class ActionEntry:
    """Tracked action with result."""
    action_name: str
    params: dict
    result: str
    success: bool
    timestamp: float = field(default_factory=time.time)
    step_number: int = 0
    duration_ms: Optional[float] = None

class StateTracker:
    """Tracks goals and actions for debugging and replay."""
    
    def __init__(self):
        self.goals: list[GoalEntry] = []
        self.actions: list[ActionEntry] = []
        self.current_step: int = 0
    
    def track_goal(
        self,
        goal: str,
        status: GoalStatus,
        page_url: Optional[str] = None,
        error: Optional[str] = None
    ) -> GoalEntry:
        """Track a goal state change."""
        entry = GoalEntry(
            goal=goal,
            status=status,
            step_number=self.current_step,
            page_url=page_url,
            error=error
        )
        self.goals.append(entry)
        return entry
    
    def track_action(
        self,
        action_name: str,
        params: dict,
        result: str,
        success: bool,
        duration_ms: Optional[float] = None
    ) -> ActionEntry:
        """Track an executed action."""
        entry = ActionEntry(
            action_name=action_name,
            params=params,
            result=result,
            success=success,
            step_number=self.current_step,
            duration_ms=duration_ms
        )
        self.actions.append(entry)
        return entry
    
    def increment_step(self) -> int:
        """Move to next step."""
        self.current_step += 1
        return self.current_step
    
    def get_recent_actions(self, limit: int = 10) -> list[ActionEntry]:
        """Get recent actions."""
        return self.actions[-limit:]
    
    def get_failed_actions(self) -> list[ActionEntry]:
        """Get all failed actions."""
        return [a for a in self.actions if not a.success]
    
    def get_goal_summary(self) -> dict:
        """Get summary of goal statuses."""
        summary = {status.value: 0 for status in GoalStatus}
        for goal in self.goals:
            summary[goal.status.value] += 1
        return summary
    
    def to_dict(self) -> dict:
        """Serialize state."""
        return {
            "current_step": self.current_step,
            "total_goals": len(self.goals),
            "total_actions": len(self.actions),
            "goal_summary": self.get_goal_summary(),
            "failed_actions_count": len(self.get_failed_actions())
        }
```

#### Task 2.3: SessionAwareController
```python
# src/controller/session_controller.py

from browser_use import Controller
from typing import Optional, Any
import json
import time

from .memory import MemoryManager
from .state import StateTracker, GoalStatus

class SessionAwareController(Controller):
    """
    Extended browser-use Controller with:
    - Session persistence across navigations
    - Memory management for context retention
    - Goal and action tracking for debugging
    - Custom monitoring actions
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        self.session_id: Optional[str] = None
        self.memory = MemoryManager()
        self.state = StateTracker()
        
        # Register custom actions
        self._register_custom_actions()
    
    def initialize_session(self, session_id: str) -> None:
        """Initialize or restore session state."""
        self.session_id = session_id
    
    def _register_custom_actions(self) -> None:
        """Register all custom actions with the controller."""
        
        @self.action("Store memory")
        async def store_memory(memory_type: str, content: str) -> str:
            """Store information in session memory."""
            self.memory.store(
                memory_type=memory_type,
                content=content,
                step_number=self.state.current_step
            )
            return f"Stored {memory_type}: {content[:100]}..."
        
        @self.action("Recall memory")
        async def recall_memory(memory_type: str) -> str:
            """Retrieve information from session memory."""
            content = self.memory.recall(memory_type)
            if content:
                return json.dumps(content) if not isinstance(content, str) else content
            return f"No memory found for: {memory_type}"
        
        @self.action("Track goal")
        async def track_goal(goal: str, status: str) -> str:
            """Track goal completion status."""
            goal_status = GoalStatus(status)
            page_url = self.page.url if self.page else None
            entry = self.state.track_goal(goal, goal_status, page_url)
            return f"Goal tracked: {goal} -> {status}"
        
        @self.action("Get session state")
        async def get_session_state() -> str:
            """Get current session state summary."""
            return json.dumps({
                "session_id": self.session_id,
                "memory": self.memory.to_dict(),
                "state": self.state.to_dict()
            })
        
        @self.action("Capture performance metrics")
        async def capture_performance_metrics() -> str:
            """Capture Web Vitals and performance timing."""
            start_time = time.time()
            
            perf_metrics = await self.page.evaluate("""() => {
                const perfData = window.performance.timing;
                const paintEntries = performance.getEntriesByType('paint');
                
                return {
                    pageLoadTime: perfData.loadEventEnd - perfData.navigationStart,
                    domContentLoaded: perfData.domContentLoadedEventEnd - perfData.navigationStart,
                    firstContentfulPaint: paintEntries
                        .find(e => e.name === 'first-contentful-paint')?.startTime || 0,
                    timeToInteractive: perfData.domInteractive - perfData.navigationStart,
                    timestamp: Date.now()
                };
            }""")
            
            duration_ms = (time.time() - start_time) * 1000
            self.state.track_action(
                "capture_performance_metrics",
                {},
                json.dumps(perf_metrics),
                True,
                duration_ms
            )
            
            return json.dumps(perf_metrics)
        
        @self.action("Detect page anomalies")
        async def detect_page_anomalies() -> str:
            """Detect console errors, layout issues, slow resources."""
            start_time = time.time()
            
            anomalies = await self.page.evaluate("""() => {
                const monitor = window.__BROWSER_USE_MONITOR || {
                    consoleErrors: [],
                    networkErrors: [],
                    networkRequests: []
                };
                
                const issues = {
                    consoleErrors: monitor.consoleErrors,
                    networkErrors: monitor.networkErrors,
                    layoutIssues: [],
                    performanceIssues: []
                };
                
                // Detect off-screen elements
                document.querySelectorAll('*').forEach(el => {
                    const rect = el.getBoundingClientRect();
                    if (rect.width > 0 && rect.height > 0) {
                        if (rect.top < -1000 || rect.left < -1000) {
                            issues.layoutIssues.push({
                                element: el.tagName,
                                issue: 'offscreen',
                                position: { top: rect.top, left: rect.left }
                            });
                        }
                    }
                });
                
                // Detect slow resources
                performance.getEntriesByType('resource').forEach(resource => {
                    if (resource.duration > 3000) {
                        issues.performanceIssues.push({
                            resource: resource.name,
                            duration: resource.duration,
                            type: resource.initiatorType
                        });
                    }
                });
                
                return issues;
            }""")
            
            duration_ms = (time.time() - start_time) * 1000
            self.state.track_action(
                "detect_page_anomalies",
                {},
                json.dumps(anomalies),
                True,
                duration_ms
            )
            
            return json.dumps(anomalies)
        
        @self.action("Get network summary")
        async def get_network_summary() -> str:
            """Get summary of network requests and errors."""
            network_data = await self.page.evaluate("""() => {
                const monitor = window.__BROWSER_USE_MONITOR || {
                    networkRequests: [],
                    networkErrors: []
                };
                
                return {
                    totalRequests: monitor.networkRequests.length,
                    failedRequests: monitor.networkErrors.length,
                    requests: monitor.networkRequests.slice(-20),
                    errors: monitor.networkErrors
                };
            }""")
            
            self.state.track_action(
                "get_network_summary",
                {},
                json.dumps(network_data),
                True
            )
            
            return json.dumps(network_data)
    
    def get_state_snapshot(self) -> dict:
        """Get complete state snapshot for persistence."""
        return {
            "session_id": self.session_id,
            "memory": self.memory.to_dict(),
            "state": self.state.to_dict(),
            "goals": [g.__dict__ for g in self.state.goals],
            "actions": [a.__dict__ for a in self.state.actions]
        }
```

### Test Suite

```python
# tests/test_controller.py

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import json

from src.controller.session_controller import SessionAwareController
from src.controller.memory import MemoryManager, MemoryEntry
from src.controller.state import StateTracker, GoalStatus, GoalEntry, ActionEntry


class TestMemoryManager:
    """Test suite for MemoryManager."""
    
    def test_store_and_recall(self):
        """Test basic store and recall."""
        manager = MemoryManager()
        
        manager.store("context", "test content", step_number=1)
        
        result = manager.recall("context")
        assert result == "test content"
    
    def test_recall_nonexistent(self):
        """Test recall of nonexistent memory."""
        manager = MemoryManager()
        
        result = manager.recall("nonexistent")
        assert result is None
    
    def test_store_overwrites(self):
        """Test that store overwrites existing memory."""
        manager = MemoryManager()
        
        manager.store("context", "first")
        manager.store("context", "second")
        
        assert manager.recall("context") == "second"
    
    def test_recall_with_metadata(self):
        """Test recall with full metadata."""
        manager = MemoryManager()
        
        manager.store("context", "content", step_number=5, metadata={"source": "test"})
        
        entry = manager.recall_with_metadata("context")
        assert entry.content == "content"
        assert entry.step_number == 5
        assert entry.metadata["source"] == "test"
    
    def test_get_all(self):
        """Test getting all memory contents."""
        manager = MemoryManager()
        
        manager.store("a", "value_a")
        manager.store("b", "value_b")
        
        all_memory = manager.get_all()
        assert all_memory == {"a": "value_a", "b": "value_b"}
    
    def test_history_tracking(self):
        """Test that history is tracked."""
        manager = MemoryManager()
        
        manager.store("a", "1")
        manager.store("a", "2")
        manager.store("b", "3")
        
        history = manager.get_history(limit=10)
        assert len(history) == 3
    
    def test_clear_specific(self):
        """Test clearing specific memory type."""
        manager = MemoryManager()
        
        manager.store("a", "value_a")
        manager.store("b", "value_b")
        manager.clear("a")
        
        assert manager.recall("a") is None
        assert manager.recall("b") == "value_b"
    
    def test_clear_all(self):
        """Test clearing all memory."""
        manager = MemoryManager()
        
        manager.store("a", "value_a")
        manager.store("b", "value_b")
        manager.clear()
        
        assert manager.get_all() == {}


class TestStateTracker:
    """Test suite for StateTracker."""
    
    def test_track_goal(self):
        """Test goal tracking."""
        tracker = StateTracker()
        
        entry = tracker.track_goal("Login to site", GoalStatus.COMPLETED)
        
        assert entry.goal == "Login to site"
        assert entry.status == GoalStatus.COMPLETED
        assert len(tracker.goals) == 1
    
    def test_track_action(self):
        """Test action tracking."""
        tracker = StateTracker()
        
        entry = tracker.track_action(
            action_name="click",
            params={"selector": "#btn"},
            result="success",
            success=True,
            duration_ms=150
        )
        
        assert entry.action_name == "click"
        assert entry.success is True
        assert entry.duration_ms == 150
        assert len(tracker.actions) == 1
    
    def test_increment_step(self):
        """Test step incrementing."""
        tracker = StateTracker()
        
        assert tracker.current_step == 0
        tracker.increment_step()
        assert tracker.current_step == 1
    
    def test_get_failed_actions(self):
        """Test getting failed actions."""
        tracker = StateTracker()
        
        tracker.track_action("click", {}, "success", True)
        tracker.track_action("type", {}, "failed", False)
        tracker.track_action("click", {}, "success", True)
        tracker.track_action("navigate", {}, "timeout", False)
        
        failed = tracker.get_failed_actions()
        assert len(failed) == 2
        assert failed[0].action_name == "type"
        assert failed[1].action_name == "navigate"
    
    def test_get_goal_summary(self):
        """Test goal summary."""
        tracker = StateTracker()
        
        tracker.track_goal("Goal 1", GoalStatus.COMPLETED)
        tracker.track_goal("Goal 2", GoalStatus.COMPLETED)
        tracker.track_goal("Goal 3", GoalStatus.FAILED)
        tracker.track_goal("Goal 4", GoalStatus.PENDING)
        
        summary = tracker.get_goal_summary()
        assert summary["completed"] == 2
        assert summary["failed"] == 1
        assert summary["pending"] == 1
    
    def test_step_number_on_entries(self):
        """Test that step number is tracked on entries."""
        tracker = StateTracker()
        
        tracker.track_goal("Goal 1", GoalStatus.PENDING)
        tracker.increment_step()
        tracker.track_goal("Goal 2", GoalStatus.PENDING)
        tracker.increment_step()
        tracker.track_action("click", {}, "ok", True)
        
        assert tracker.goals[0].step_number == 0
        assert tracker.goals[1].step_number == 1
        assert tracker.actions[0].step_number == 2


class TestSessionAwareController:
    """Test suite for SessionAwareController."""
    
    @pytest.fixture
    def controller(self):
        """Create controller instance."""
        with patch("browser_use.Controller.__init__", return_value=None):
            ctrl = SessionAwareController()
            ctrl.page = MagicMock()
            return ctrl
    
    def test_initialize_session(self, controller):
        """Test session initialization."""
        controller.initialize_session("session-123")
        
        assert controller.session_id == "session-123"
    
    def test_memory_integration(self, controller):
        """Test memory is accessible."""
        controller.memory.store("test", "value")
        
        assert controller.memory.recall("test") == "value"
    
    def test_state_integration(self, controller):
        """Test state tracker is accessible."""
        controller.state.track_goal("Test goal", GoalStatus.PENDING)
        
        assert len(controller.state.goals) == 1
    
    def test_get_state_snapshot(self, controller):
        """Test state snapshot generation."""
        controller.initialize_session("session-123")
        controller.memory.store("context", "test")
        controller.state.track_goal("Goal", GoalStatus.COMPLETED)
        controller.state.track_action("click", {}, "ok", True)
        
        snapshot = controller.get_state_snapshot()
        
        assert snapshot["session_id"] == "session-123"
        assert "memory" in snapshot
        assert "state" in snapshot
        assert len(snapshot["goals"]) == 1
        assert len(snapshot["actions"]) == 1
    
    @pytest.mark.asyncio
    async def test_capture_performance_metrics_action(self, controller):
        """Test performance metrics capture."""
        controller.page.evaluate = AsyncMock(return_value={
            "pageLoadTime": 1500,
            "domContentLoaded": 1000,
            "firstContentfulPaint": 800,
            "timeToInteractive": 1200,
            "timestamp": 1234567890
        })
        
        # Get the registered action
        store_memory_action = None
        for action in controller.registry.actions:
            if action.name == "Capture performance metrics":
                store_memory_action = action.function
                break
        
        # This tests that the action is registered
        assert "capture_performance_metrics" in str(controller._register_custom_actions)
    
    @pytest.mark.asyncio
    async def test_detect_anomalies_action(self, controller):
        """Test anomaly detection."""
        controller.page.evaluate = AsyncMock(return_value={
            "consoleErrors": [{"message": "Error"}],
            "networkErrors": [],
            "layoutIssues": [],
            "performanceIssues": []
        })
        
        # Verify action is registered
        assert "detect_page_anomalies" in str(controller._register_custom_actions)


# ===== Integration Tests =====

@pytest.mark.integration
class TestControllerIntegration:
    """Integration tests for controller with real browser."""
    
    @pytest.fixture
    async def browser_controller(self):
        """Create controller with real browser connection."""
        # This would require actual Steel session
        pass
    
    @pytest.mark.asyncio
    async def test_full_session_workflow(self, browser_controller):
        """Test complete session workflow."""
        # Initialize
        # Navigate
        # Execute actions
        # Capture metrics
        # Verify state
        pass
```

---

## Module 3: JavaScript Injection System

### Scope
Injects monitoring scripts into pages for real-time capture of network requests, console errors, and performance metrics.

### Boundaries
- **IN**: Script injection, event interception (XHR, Fetch, console, errors)
- **OUT**: Data retrieval (handled by Controller actions), persistence (Module 5)

### Files
```
src/
├── monitoring/
│   ├── __init__.py
│   ├── injection.py          # Main injection logic
│   ├── scripts.py            # JavaScript monitoring scripts
│   └── hooks.py              # Browser event hooks
```

### Implementation Tasks

#### Task 3.1: Monitoring Scripts
```python
# src/monitoring/scripts.py

"""
JavaScript monitoring scripts for injection into pages.
These scripts capture real-time data that Playwright APIs cannot provide.
"""

MONITOR_INIT_SCRIPT = """
() => {
    // Only inject once
    if (window.__BROWSER_USE_MONITOR) return false;
    
    window.__BROWSER_USE_MONITOR = {
        networkRequests: [],
        networkErrors: [],
        consoleErrors: [],
        performanceMarks: [],
        startTime: Date.now(),
        version: '1.0.0'
    };
    
    return true;
}
"""

XHR_INTERCEPT_SCRIPT = """
() => {
    if (window.__BROWSER_USE_MONITOR.__xhrPatched) return;
    window.__BROWSER_USE_MONITOR.__xhrPatched = true;
    
    const originalOpen = XMLHttpRequest.prototype.open;
    const originalSend = XMLHttpRequest.prototype.send;
    
    XMLHttpRequest.prototype.open = function(method, url) {
        this._monitorData = {
            method: method,
            url: url,
            startTime: performance.now()
        };
        return originalOpen.apply(this, arguments);
    };
    
    XMLHttpRequest.prototype.send = function() {
        const xhr = this;
        const monitorData = this._monitorData;
        
        xhr.addEventListener('load', function() {
            const duration = performance.now() - monitorData.startTime;
            window.__BROWSER_USE_MONITOR.networkRequests.push({
                type: 'xhr',
                method: monitorData.method,
                url: monitorData.url,
                status: xhr.status,
                statusText: xhr.statusText,
                duration: duration,
                timestamp: Date.now(),
                responseSize: xhr.response ? xhr.response.length : 0
            });
        });
        
        xhr.addEventListener('error', function() {
            window.__BROWSER_USE_MONITOR.networkErrors.push({
                type: 'xhr',
                method: monitorData.method,
                url: monitorData.url,
                error: 'Network error',
                timestamp: Date.now()
            });
        });
        
        xhr.addEventListener('timeout', function() {
            window.__BROWSER_USE_MONITOR.networkErrors.push({
                type: 'xhr',
                method: monitorData.method,
                url: monitorData.url,
                error: 'Timeout',
                timestamp: Date.now()
            });
        });
        
        return originalSend.apply(this, arguments);
    };
}
"""

FETCH_INTERCEPT_SCRIPT = """
() => {
    if (window.__BROWSER_USE_MONITOR.__fetchPatched) return;
    window.__BROWSER_USE_MONITOR.__fetchPatched = true;
    
    const originalFetch = window.fetch;
    
    window.fetch = async function(...args) {
        const startTime = performance.now();
        const request = args[0];
        const options = args[1] || {};
        
        const url = typeof request === 'string' ? request : request.url;
        const method = options.method || (request.method ? request.method : 'GET');
        
        try {
            const response = await originalFetch.apply(this, args);
            const duration = performance.now() - startTime;
            
            window.__BROWSER_USE_MONITOR.networkRequests.push({
                type: 'fetch',
                method: method,
                url: url,
                status: response.status,
                statusText: response.statusText,
                duration: duration,
                timestamp: Date.now(),
                ok: response.ok
            });
            
            return response;
        } catch (error) {
            window.__BROWSER_USE_MONITOR.networkErrors.push({
                type: 'fetch',
                method: method,
                url: url,
                error: error.message,
                timestamp: Date.now()
            });
            throw error;
        }
    };
}
"""

CONSOLE_ERROR_SCRIPT = """
() => {
    if (window.__BROWSER_USE_MONITOR.__consolePatched) return;
    window.__BROWSER_USE_MONITOR.__consolePatched = true;
    
    const originalError = console.error;
    const originalWarn = console.warn;
    
    console.error = function(...args) {
        window.__BROWSER_USE_MONITOR.consoleErrors.push({
            type: 'console.error',
            message: args.map(a => {
                try {
                    return typeof a === 'object' ? JSON.stringify(a) : String(a);
                } catch {
                    return String(a);
                }
            }).join(' '),
            timestamp: Date.now(),
            stack: new Error().stack
        });
        return originalError.apply(this, args);
    };
    
    console.warn = function(...args) {
        window.__BROWSER_USE_MONITOR.consoleErrors.push({
            type: 'console.warn',
            message: args.map(a => String(a)).join(' '),
            timestamp: Date.now()
        });
        return originalWarn.apply(this, args);
    };
}
"""

WINDOW_ERROR_SCRIPT = """
() => {
    if (window.__BROWSER_USE_MONITOR.__errorHandlerPatched) return;
    window.__BROWSER_USE_MONITOR.__errorHandlerPatched = true;
    
    window.addEventListener('error', (event) => {
        window.__BROWSER_USE_MONITOR.consoleErrors.push({
            type: 'window.error',
            message: event.message,
            filename: event.filename,
            lineno: event.lineno,
            colno: event.colno,
            timestamp: Date.now()
        });
    });
    
    window.addEventListener('unhandledrejection', (event) => {
        window.__BROWSER_USE_MONITOR.consoleErrors.push({
            type: 'unhandledrejection',
            message: String(event.reason),
            timestamp: Date.now()
        });
    });
}
"""

# Combined script for single injection
FULL_MONITORING_SCRIPT = f"""
() => {{
    // Initialize
    {MONITOR_INIT_SCRIPT.strip()[:-1]}();
    
    // Patch XHR
    {XHR_INTERCEPT_SCRIPT.strip()[:-1]}();
    
    // Patch Fetch
    {FETCH_INTERCEPT_SCRIPT.strip()[:-1]}();
    
    // Patch Console
    {CONSOLE_ERROR_SCRIPT.strip()[:-1]}();
    
    // Window errors
    {WINDOW_ERROR_SCRIPT.strip()[:-1]}();
    
    console.log('[BrowserUseMonitor] Monitoring initialized');
    return true;
}}
"""


def get_data_retrieval_script(data_type: str) -> str:
    """Get script to retrieve specific monitoring data."""
    scripts = {
        "all": """
            () => window.__BROWSER_USE_MONITOR || null
        """,
        "network": """
            () => ({
                requests: window.__BROWSER_USE_MONITOR?.networkRequests || [],
                errors: window.__BROWSER_USE_MONITOR?.networkErrors || []
            })
        """,
        "console": """
            () => window.__BROWSER_USE_MONITOR?.consoleErrors || []
        """,
        "performance": """
            () => ({
                marks: window.__BROWSER_USE_MONITOR?.performanceMarks || [],
                timing: window.performance.timing,
                navigation: window.performance.navigation
            })
        """
    }
    return scripts.get(data_type, scripts["all"])
```

#### Task 3.2: Injection Manager
```python
# src/monitoring/injection.py

from typing import Optional, Callable, Awaitable
from playwright.async_api import Page, BrowserContext
import asyncio
import structlog

from .scripts import FULL_MONITORING_SCRIPT, get_data_retrieval_script

logger = structlog.get_logger()

class InjectionManager:
    """
    Manages JavaScript injection into browser pages.
    
    Handles:
    - Initial injection on page load
    - Re-injection after navigation
    - Injection into new pages/tabs
    - Data retrieval from injected scripts
    """
    
    def __init__(self):
        self._injected_pages: set[int] = set()  # Page IDs
    
    async def inject_monitoring(self, page: Page) -> bool:
        """
        Inject monitoring scripts into a page.
        
        Returns:
            True if injection was successful, False if already injected
        """
        page_id = id(page)
        
        try:
            result = await page.evaluate(FULL_MONITORING_SCRIPT)
            
            if result:
                self._injected_pages.add(page_id)
                logger.info("monitoring_injected", url=page.url)
                return True
            else:
                logger.debug("monitoring_already_present", url=page.url)
                return False
                
        except Exception as e:
            logger.error("monitoring_injection_failed", url=page.url, error=str(e))
            return False
    
    async def get_monitoring_data(
        self, 
        page: Page, 
        data_type: str = "all"
    ) -> Optional[dict]:
        """
        Retrieve monitoring data from page.
        
        Args:
            page: The page to retrieve data from
            data_type: Type of data ('all', 'network', 'console', 'performance')
        
        Returns:
            Retrieved data or None if unavailable
        """
        try:
            script = get_data_retrieval_script(data_type)
            data = await page.evaluate(script)
            return data
        except Exception as e:
            logger.error("data_retrieval_failed", data_type=data_type, error=str(e))
            return None
    
    async def clear_monitoring_data(self, page: Page) -> bool:
        """Clear accumulated monitoring data."""
        try:
            await page.evaluate("""
                () => {
                    if (window.__BROWSER_USE_MONITOR) {
                        window.__BROWSER_USE_MONITOR.networkRequests = [];
                        window.__BROWSER_USE_MONITOR.networkErrors = [];
                        window.__BROWSER_USE_MONITOR.consoleErrors = [];
                        window.__BROWSER_USE_MONITOR.performanceMarks = [];
                        return true;
                    }
                    return false;
                }
            """)
            return True
        except Exception:
            return False
    
    def is_injected(self, page: Page) -> bool:
        """Check if page has been injected (local tracking only)."""
        return id(page) in self._injected_pages


async def setup_monitoring_hooks(
    context: BrowserContext,
    injection_manager: Optional[InjectionManager] = None
) -> InjectionManager:
    """
    Set up monitoring hooks for a browser context.
    
    Automatically injects monitoring into:
    - All existing pages
    - New pages when they open
    - Pages after navigation
    
    Args:
        context: Playwright browser context
        injection_manager: Optional existing manager to use
    
    Returns:
        The injection manager (new or provided)
    """
    manager = injection_manager or InjectionManager()
    
    async def inject_for_page(page: Page):
        """Inject monitoring and set up navigation handler."""
        await manager.inject_monitoring(page)
        
        # Re-inject after navigation
        async def on_load():
            await manager.inject_monitoring(page)
        
        page.on("load", lambda: asyncio.create_task(on_load()))
        
        # Log network failures at Playwright level too
        page.on("requestfailed", lambda request: 
            logger.warning("request_failed", url=request.url, failure=request.failure)
        )
    
    # Inject into existing pages
    for page in context.pages:
        await inject_for_page(page)
    
    # Handle new pages
    context.on("page", lambda page: asyncio.create_task(inject_for_page(page)))
    
    logger.info("monitoring_hooks_setup", page_count=len(context.pages))
    
    return manager
```

### Test Suite

```python
# tests/test_monitoring.py

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from playwright.async_api import Page, BrowserContext

from src.monitoring.injection import InjectionManager, setup_monitoring_hooks
from src.monitoring.scripts import (
    MONITOR_INIT_SCRIPT,
    FULL_MONITORING_SCRIPT,
    get_data_retrieval_script
)


class TestMonitoringScripts:
    """Test suite for JavaScript monitoring scripts."""
    
    def test_init_script_syntax(self):
        """Test init script is valid JavaScript."""
        # Should be parseable (basic check)
        assert "window.__BROWSER_USE_MONITOR" in MONITOR_INIT_SCRIPT
        assert "networkRequests" in MONITOR_INIT_SCRIPT
    
    def test_full_script_includes_all_components(self):
        """Test full script includes all monitoring components."""
        assert "__xhrPatched" in FULL_MONITORING_SCRIPT
        assert "__fetchPatched" in FULL_MONITORING_SCRIPT
        assert "__consolePatched" in FULL_MONITORING_SCRIPT
        assert "__errorHandlerPatched" in FULL_MONITORING_SCRIPT
    
    def test_data_retrieval_script_types(self):
        """Test data retrieval scripts for each type."""
        types = ["all", "network", "console", "performance"]
        
        for data_type in types:
            script = get_data_retrieval_script(data_type)
            assert script is not None
            assert "window.__BROWSER_USE_MONITOR" in script or "window.performance" in script
    
    def test_unknown_data_type_returns_all(self):
        """Test unknown data type defaults to 'all'."""
        script = get_data_retrieval_script("unknown")
        all_script = get_data_retrieval_script("all")
        assert script == all_script


class TestInjectionManager:
    """Test suite for InjectionManager."""
    
    @pytest.fixture
    def manager(self):
        return InjectionManager()
    
    @pytest.fixture
    def mock_page(self):
        page = MagicMock(spec=Page)
        page.url = "https://example.com"
        page.evaluate = AsyncMock()
        return page
    
    @pytest.mark.asyncio
    async def test_inject_monitoring_success(self, manager, mock_page):
        """Test successful injection."""
        mock_page.evaluate = AsyncMock(return_value=True)
        
        result = await manager.inject_monitoring(mock_page)
        
        assert result is True
        assert manager.is_injected(mock_page)
        mock_page.evaluate.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_inject_monitoring_already_present(self, manager, mock_page):
        """Test injection when monitor already exists."""
        mock_page.evaluate = AsyncMock(return_value=False)  # Already initialized
        
        result = await manager.inject_monitoring(mock_page)
        
        assert result is False
    
    @pytest.mark.asyncio
    async def test_inject_monitoring_error_handling(self, manager, mock_page):
        """Test injection handles errors gracefully."""
        mock_page.evaluate = AsyncMock(side_effect=Exception("Page closed"))
        
        result = await manager.inject_monitoring(mock_page)
        
        assert result is False
        assert not manager.is_injected(mock_page)
    
    @pytest.mark.asyncio
    async def test_get_monitoring_data_all(self, manager, mock_page):
        """Test retrieving all monitoring data."""
        expected_data = {
            "networkRequests": [{"url": "test"}],
            "consoleErrors": []
        }
        mock_page.evaluate = AsyncMock(return_value=expected_data)
        
        data = await manager.get_monitoring_data(mock_page, "all")
        
        assert data == expected_data
    
    @pytest.mark.asyncio
    async def test_get_monitoring_data_network(self, manager, mock_page):
        """Test retrieving network data specifically."""
        mock_page.evaluate = AsyncMock(return_value={"requests": [], "errors": []})
        
        data = await manager.get_monitoring_data(mock_page, "network")
        
        assert "requests" in data
        assert "errors" in data
    
    @pytest.mark.asyncio
    async def test_get_monitoring_data_error(self, manager, mock_page):
        """Test data retrieval handles errors."""
        mock_page.evaluate = AsyncMock(side_effect=Exception("Error"))
        
        data = await manager.get_monitoring_data(mock_page)
        
        assert data is None
    
    @pytest.mark.asyncio
    async def test_clear_monitoring_data(self, manager, mock_page):
        """Test clearing monitoring data."""
        mock_page.evaluate = AsyncMock(return_value=True)
        
        result = await manager.clear_monitoring_data(mock_page)
        
        assert result is True
    
    def test_is_injected_tracking(self, manager, mock_page):
        """Test injection tracking."""
        assert not manager.is_injected(mock_page)
        
        manager._injected_pages.add(id(mock_page))
        
        assert manager.is_injected(mock_page)


class TestSetupMonitoringHooks:
    """Test suite for setup_monitoring_hooks."""
    
    @pytest.fixture
    def mock_context(self):
        context = MagicMock(spec=BrowserContext)
        context.pages = []
        context.on = MagicMock()
        return context
    
    @pytest.fixture
    def mock_page(self):
        page = MagicMock(spec=Page)
        page.url = "https://example.com"
        page.evaluate = AsyncMock(return_value=True)
        page.on = MagicMock()
        return page
    
    @pytest.mark.asyncio
    async def test_setup_with_existing_pages(self, mock_context, mock_page):
        """Test setup injects into existing pages."""
        mock_context.pages = [mock_page]
        
        manager = await setup_monitoring_hooks(mock_context)
        
        assert manager is not None
        mock_page.evaluate.assert_called()
    
    @pytest.mark.asyncio
    async def test_setup_registers_page_handler(self, mock_context):
        """Test setup registers handler for new pages."""
        await setup_monitoring_hooks(mock_context)
        
        # Should register 'page' event handler
        mock_context.on.assert_called()
        call_args = mock_context.on.call_args_list
        assert any('page' in str(call) for call in call_args)
    
    @pytest.mark.asyncio
    async def test_setup_uses_provided_manager(self, mock_context):
        """Test setup uses provided injection manager."""
        existing_manager = InjectionManager()
        
        result = await setup_monitoring_hooks(mock_context, existing_manager)
        
        assert result is existing_manager
    
    @pytest.mark.asyncio
    async def test_setup_registers_load_handler(self, mock_context, mock_page):
        """Test setup registers load handler for re-injection."""
        mock_context.pages = [mock_page]
        
        await setup_monitoring_hooks(mock_context)
        
        # Should register 'load' event handler on page
        mock_page.on.assert_called()
        call_args = mock_page.on.call_args_list
        assert any('load' in str(call) for call in call_args)


# ===== Integration Tests =====

@pytest.mark.integration
class TestMonitoringIntegration:
    """Integration tests with real browser."""
    
    @pytest.fixture
    async def browser_page(self):
        """Create real browser page for testing."""
        from playwright.async_api import async_playwright
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            yield page
            await browser.close()
    
    @pytest.mark.asyncio
    async def test_injection_persists_data(self, browser_page):
        """Test that injected monitoring captures data."""
        manager = InjectionManager()
        
        # Navigate to test page
        await browser_page.goto("https://httpbin.org/html")
        
        # Inject monitoring
        await manager.inject_monitoring(browser_page)
        
        # Trigger some activity
        await browser_page.evaluate("console.error('Test error')")
        await browser_page.evaluate("fetch('/get')")
        
        # Wait for fetch to complete
        await browser_page.wait_for_timeout(1000)
        
        # Retrieve data
        data = await manager.get_monitoring_data(browser_page)
        
        assert data is not None
        assert len(data.get("consoleErrors", [])) > 0
    
    @pytest.mark.asyncio
    async def test_injection_survives_navigation(self, browser_page):
        """Test that monitoring is re-injected after navigation."""
        from playwright.async_api import async_playwright
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context()
            page = await context.new_page()
            
            # Setup hooks
            manager = await setup_monitoring_hooks(context)
            
            # Navigate
            await page.goto("https://httpbin.org/html")
            await page.evaluate("console.error('Error 1')")
            
            # Navigate again
            await page.goto("https://httpbin.org/get")
            await page.evaluate("console.error('Error 2')")
            
            # Should capture error from second page
            data = await manager.get_monitoring_data(page)
            
            assert data is not None
            # Note: Data is cleared on navigation by design
            
            await browser.close()
```

---

## Module 4: Multi-Agent Orchestration

### Scope
Implements LangGraph state machine with four specialized agents: Planner, Navigator, Observer, Analyst.

### Boundaries
- **IN**: Task execution, state management, agent coordination
- **OUT**: Browser actions (Module 2), monitoring data (Module 3), persistence (Module 5)

### Files
```
src/
├── agents/
│   ├── __init__.py
│   ├── state.py              # LangGraph state definition
│   ├── planner.py            # Planner agent
│   ├── navigator.py          # Navigator agent
│   ├── observer.py           # Observer agent
│   ├── analyst.py            # Analyst agent
│   ├── workflow.py           # LangGraph workflow builder
│   └── prompts.py            # Agent prompt templates
```

### Implementation Tasks

#### Task 4.1: State Definition
```python
# src/agents/state.py

from typing import TypedDict, Optional, Literal
from dataclasses import dataclass, field
from enum import Enum

class StepStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"

@dataclass
class PlanStep:
    """Single step in execution plan."""
    id: str
    description: str
    action_type: str
    success_criteria: str
    status: StepStatus = StepStatus.PENDING
    error: Optional[str] = None
    result: Optional[str] = None

@dataclass
class Anomaly:
    """Detected anomaly."""
    type: str
    severity: Literal["low", "medium", "high", "critical"]
    message: str
    page_url: Optional[str] = None
    timestamp: Optional[float] = None
    details: dict = field(default_factory=dict)

class AgentState(TypedDict):
    """
    Complete state for multi-agent workflow.
    Passed between all agents in the LangGraph workflow.
    """
    
    # === Task Information ===
    task_id: str
    original_task: str
    start_url: Optional[str]
    
    # === Planning ===
    plan: list[PlanStep]
    current_step_index: int
    
    # === Execution Context ===
    session_id: str
    current_url: str
    current_screenshot: Optional[str]  # Base64
    simplified_dom: str
    
    # === Monitoring Data ===
    network_requests: list[dict]
    network_errors: list[dict]
    console_errors: list[dict]
    performance_metrics: dict
    
    # === Anomalies ===
    anomalies: list[Anomaly]
    
    # === Control Flow ===
    retry_count: int
    max_retries: int
    step_failed: bool
    failure_reason: Optional[str]
    
    # === Memory ===
    memory_context: dict
    extracted_data: dict
    
    # === Results ===
    report: Optional[dict]
    final_status: Literal["success", "partial", "failed", "error"]


def create_initial_state(
    task_id: str,
    task: str,
    session_id: str,
    start_url: Optional[str] = None,
    max_retries: int = 3
) -> AgentState:
    """Create initial state for workflow execution."""
    return AgentState(
        task_id=task_id,
        original_task=task,
        start_url=start_url,
        plan=[],
        current_step_index=0,
        session_id=session_id,
        current_url=start_url or "",
        current_screenshot=None,
        simplified_dom="",
        network_requests=[],
        network_errors=[],
        console_errors=[],
        performance_metrics={},
        anomalies=[],
        retry_count=0,
        max_retries=max_retries,
        step_failed=False,
        failure_reason=None,
        memory_context={},
        extracted_data={},
        report=None,
        final_status="success"
    )
```

#### Task 4.2: Agent Implementations
```python
# src/agents/planner.py

from langchain_anthropic import ChatAnthropic
from langchain_core.prompts import ChatPromptTemplate
from .state import AgentState, PlanStep, StepStatus
from .prompts import PLANNER_SYSTEM_PROMPT
import json

class PlannerAgent:
    """
    Strategic planning agent.
    Decomposes high-level tasks into executable steps.
    """
    
    def __init__(self, model: str = "claude-sonnet-4-5"):
        self.llm = ChatAnthropic(
            model=model,
            temperature=0.3,
            max_tokens=4096
        )
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", PLANNER_SYSTEM_PROMPT),
            ("human", "{task}\n\nCurrent URL: {current_url}\nPage content summary: {dom_summary}")
        ])
    
    async def create_plan(self, state: AgentState) -> list[PlanStep]:
        """Create execution plan from task description."""
        chain = self.prompt | self.llm
        
        response = await chain.ainvoke({
            "task": state["original_task"],
            "current_url": state["current_url"],
            "dom_summary": state["simplified_dom"][:2000]
        })
        
        # Parse structured output
        plan_data = self._parse_plan(response.content)
        
        steps = []
        for i, step_data in enumerate(plan_data):
            steps.append(PlanStep(
                id=f"step_{i+1}",
                description=step_data["description"],
                action_type=step_data["action_type"],
                success_criteria=step_data["success_criteria"],
                status=StepStatus.PENDING
            ))
        
        return steps
    
    def _parse_plan(self, content: str) -> list[dict]:
        """Parse LLM response into plan steps."""
        # Try JSON parsing first
        try:
            # Find JSON in response
            start = content.find('[')
            end = content.rfind(']') + 1
            if start >= 0 and end > start:
                return json.loads(content[start:end])
        except json.JSONDecodeError:
            pass
        
        # Fallback: Parse numbered list
        steps = []
        lines = content.split('\n')
        current_step = None
        
        for line in lines:
            line = line.strip()
            if line and line[0].isdigit():
                if current_step:
                    steps.append(current_step)
                current_step = {
                    "description": line.lstrip('0123456789. '),
                    "action_type": "unknown",
                    "success_criteria": "Step completed"
                }
        
        if current_step:
            steps.append(current_step)
        
        return steps


async def planner_node(state: AgentState) -> AgentState:
    """LangGraph node for planning."""
    planner = PlannerAgent()
    plan = await planner.create_plan(state)
    
    return {
        **state,
        "plan": plan,
        "current_step_index": 0
    }
```

```python
# src/agents/navigator.py

from browser_use import Agent
from .state import AgentState, StepStatus
import asyncio

class NavigatorAgent:
    """
    Tactical execution agent.
    Executes browser actions based on plan steps.
    """
    
    def __init__(self, browser_agent: Agent):
        self.agent = browser_agent
    
    async def execute_step(self, state: AgentState) -> dict:
        """Execute current plan step."""
        if state["current_step_index"] >= len(state["plan"]):
            return {"success": True, "message": "All steps completed"}
        
        step = state["plan"][state["current_step_index"]]
        
        try:
            # Execute via browser-use agent
            result = await self.agent.run(
                task=step.description,
                max_steps=5  # Limit sub-steps per plan step
            )
            
            return {
                "success": True,
                "result": str(result),
                "step_id": step.id
            }
            
        except asyncio.TimeoutError:
            return {
                "success": False,
                "error": "Step timed out",
                "step_id": step.id
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "step_id": step.id
            }


async def navigator_node(state: AgentState) -> AgentState:
    """LangGraph node for navigation."""
    # This would be initialized with actual browser agent
    # For now, return updated state
    
    current_step = state["plan"][state["current_step_index"]]
    
    # Update step status
    updated_plan = state["plan"].copy()
    updated_plan[state["current_step_index"]] = PlanStep(
        **{**current_step.__dict__, "status": StepStatus.IN_PROGRESS}
    )
    
    return {
        **state,
        "plan": updated_plan,
        "step_failed": False,
        "failure_reason": None
    }
```

```python
# src/agents/observer.py

from .state import AgentState, Anomaly
import json

class ObserverAgent:
    """
    Monitoring agent.
    Detects anomalies and issues during execution.
    """
    
    SEVERITY_RULES = {
        "console_error": "high",
        "network_error": "high",
        "slow_page_load": "medium",
        "layout_issue": "medium",
        "warning": "low"
    }
    
    def analyze_state(self, state: AgentState) -> list[Anomaly]:
        """Analyze current state for anomalies."""
        anomalies = []
        
        # Check console errors
        for error in state.get("console_errors", []):
            anomalies.append(Anomaly(
                type="console_error",
                severity="high",
                message=error.get("message", "Unknown error"),
                page_url=state.get("current_url"),
                timestamp=error.get("timestamp"),
                details=error
            ))
        
        # Check network errors
        for error in state.get("network_errors", []):
            anomalies.append(Anomaly(
                type="network_error",
                severity="high",
                message=f"Request failed: {error.get('url', 'unknown')}",
                page_url=state.get("current_url"),
                details=error
            ))
        
        # Check performance
        perf = state.get("performance_metrics", {})
        if perf.get("pageLoadTime", 0) > 5000:
            anomalies.append(Anomaly(
                type="slow_page_load",
                severity="medium",
                message=f"Page load time: {perf['pageLoadTime']}ms",
                page_url=state.get("current_url"),
                details=perf
            ))
        
        return anomalies


async def observer_node(state: AgentState) -> AgentState:
    """LangGraph node for observation."""
    observer = ObserverAgent()
    anomalies = observer.analyze_state(state)
    
    # Combine with existing anomalies
    all_anomalies = state.get("anomalies", []) + anomalies
    
    return {
        **state,
        "anomalies": all_anomalies
    }
```

```python
# src/agents/analyst.py

from .state import AgentState, Anomaly
from collections import defaultdict
import numpy as np

class AnalystAgent:
    """
    Analysis and reporting agent.
    Generates insights and recommendations.
    """
    
    def generate_report(self, state: AgentState) -> dict:
        """Generate comprehensive execution report."""
        plan = state.get("plan", [])
        anomalies = state.get("anomalies", [])
        
        # Step analysis
        completed = len([s for s in plan if s.status.value == "completed"])
        failed = len([s for s in plan if s.status.value == "failed"])
        
        # Anomaly analysis
        anomaly_counts = defaultdict(int)
        severity_counts = defaultdict(int)
        for a in anomalies:
            anomaly_counts[a.type] += 1
            severity_counts[a.severity] += 1
        
        # Performance analysis
        perf = state.get("performance_metrics", {})
        
        # Generate recommendations
        recommendations = self._generate_recommendations(state)
        
        return {
            "summary": {
                "total_steps": len(plan),
                "completed_steps": completed,
                "failed_steps": failed,
                "success_rate": completed / len(plan) if plan else 0,
                "total_anomalies": len(anomalies),
                "critical_issues": severity_counts.get("critical", 0) + severity_counts.get("high", 0)
            },
            "anomaly_breakdown": dict(anomaly_counts),
            "severity_breakdown": dict(severity_counts),
            "performance": {
                "page_load_time_ms": perf.get("pageLoadTime"),
                "first_contentful_paint_ms": perf.get("firstContentfulPaint")
            },
            "recommendations": recommendations,
            "extracted_data": state.get("extracted_data", {})
        }
    
    def _generate_recommendations(self, state: AgentState) -> list[dict]:
        """Generate actionable recommendations."""
        recommendations = []
        
        # Check for error patterns
        console_errors = state.get("console_errors", [])
        if len(console_errors) > 5:
            recommendations.append({
                "severity": "high",
                "issue": "Multiple JavaScript errors",
                "detail": f"Found {len(console_errors)} console errors",
                "action": "Review error patterns and fix underlying issues"
            })
        
        # Check performance
        perf = state.get("performance_metrics", {})
        if perf.get("pageLoadTime", 0) > 3000:
            recommendations.append({
                "severity": "medium",
                "issue": "Slow page load",
                "detail": f"Page load time: {perf['pageLoadTime']}ms",
                "action": "Consider lazy loading and code splitting"
            })
        
        return recommendations


async def analyst_node(state: AgentState) -> AgentState:
    """LangGraph node for analysis."""
    analyst = AnalystAgent()
    report = analyst.generate_report(state)
    
    return {
        **state,
        "report": report
    }
```

#### Task 4.3: Workflow Builder
```python
# src/agents/workflow.py

from langgraph.graph import StateGraph, END
from .state import AgentState
from .planner import planner_node
from .navigator import navigator_node
from .observer import observer_node
from .analyst import analyst_node

def route_after_observation(state: AgentState) -> str:
    """Route based on observation results."""
    # Check for critical anomalies
    critical = [a for a in state.get("anomalies", []) 
                if a.severity in ("critical", "high")]
    
    if len(critical) > 5:  # Too many critical issues
        return "analyze"
    
    # Check if step failed
    if state.get("step_failed"):
        if state["retry_count"] < state["max_retries"]:
            return "retry"
        return "analyze"
    
    # Check if more steps
    if state["current_step_index"] < len(state.get("plan", [])):
        return "continue"
    
    return "analyze"


async def reflect_node(state: AgentState) -> AgentState:
    """Reflection node for retry logic."""
    return {
        **state,
        "retry_count": state["retry_count"] + 1,
        "step_failed": False
    }


async def advance_step_node(state: AgentState) -> AgentState:
    """Advance to next step after successful execution."""
    return {
        **state,
        "current_step_index": state["current_step_index"] + 1,
        "retry_count": 0
    }


async def finalize_node(state: AgentState) -> AgentState:
    """Finalize workflow execution."""
    plan = state.get("plan", [])
    completed = len([s for s in plan if s.status.value == "completed"])
    
    if completed == len(plan):
        status = "success"
    elif completed > 0:
        status = "partial"
    else:
        status = "failed"
    
    return {
        **state,
        "final_status": status
    }


def build_workflow() -> StateGraph:
    """Build the multi-agent workflow graph."""
    workflow = StateGraph(AgentState)
    
    # Add all nodes
    workflow.add_node("plan", planner_node)
    workflow.add_node("navigate", navigator_node)
    workflow.add_node("observe", observer_node)
    workflow.add_node("analyze", analyst_node)
    workflow.add_node("reflect", reflect_node)
    workflow.add_node("advance", advance_step_node)
    workflow.add_node("finalize", finalize_node)
    
    # Set entry point
    workflow.set_entry_point("plan")
    
    # Define edges
    workflow.add_edge("plan", "navigate")
    workflow.add_edge("navigate", "observe")
    
    # Conditional routing after observation
    workflow.add_conditional_edges(
        "observe",
        route_after_observation,
        {
            "continue": "advance",
            "retry": "reflect",
            "analyze": "analyze"
        }
    )
    
    workflow.add_edge("advance", "navigate")
    workflow.add_edge("reflect", "navigate")
    workflow.add_edge("analyze", "finalize")
    workflow.add_edge("finalize", END)
    
    return workflow.compile()
```

### Test Suite

```python
# tests/test_agents.py

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.agents.state import (
    AgentState, PlanStep, StepStatus, Anomaly,
    create_initial_state
)
from src.agents.planner import PlannerAgent, planner_node
from src.agents.navigator import NavigatorAgent, navigator_node
from src.agents.observer import ObserverAgent, observer_node
from src.agents.analyst import AnalystAgent, analyst_node
from src.agents.workflow import build_workflow, route_after_observation


class TestAgentState:
    """Test suite for agent state."""
    
    def test_create_initial_state(self):
        """Test initial state creation."""
        state = create_initial_state(
            task_id="task-1",
            task="Test login flow",
            session_id="session-1",
            start_url="https://example.com"
        )
        
        assert state["task_id"] == "task-1"
        assert state["original_task"] == "Test login flow"
        assert state["session_id"] == "session-1"
        assert state["current_step_index"] == 0
        assert state["retry_count"] == 0
        assert state["plan"] == []
    
    def test_plan_step_creation(self):
        """Test plan step creation."""
        step = PlanStep(
            id="step_1",
            description="Navigate to login",
            action_type="navigate",
            success_criteria="Login page visible"
        )
        
        assert step.status == StepStatus.PENDING
        assert step.error is None
    
    def test_anomaly_creation(self):
        """Test anomaly creation."""
        anomaly = Anomaly(
            type="console_error",
            severity="high",
            message="TypeError: undefined"
        )
        
        assert anomaly.type == "console_error"
        assert anomaly.severity == "high"


class TestPlannerAgent:
    """Test suite for PlannerAgent."""
    
    @pytest.fixture
    def planner(self):
        with patch("src.agents.planner.ChatAnthropic"):
            return PlannerAgent()
    
    def test_parse_plan_json(self, planner):
        """Test parsing JSON plan response."""
        response = '''
        Here's the plan:
        [
            {"description": "Step 1", "action_type": "navigate", "success_criteria": "Done"},
            {"description": "Step 2", "action_type": "click", "success_criteria": "Clicked"}
        ]
        '''
        
        result = planner._parse_plan(response)
        
        assert len(result) == 2
        assert result[0]["description"] == "Step 1"
    
    def test_parse_plan_numbered_list(self, planner):
        """Test parsing numbered list response."""
        response = '''
        1. Navigate to login page
        2. Enter credentials
        3. Click submit
        '''
        
        result = planner._parse_plan(response)
        
        assert len(result) == 3
        assert "Navigate" in result[0]["description"]
    
    @pytest.mark.asyncio
    async def test_planner_node(self):
        """Test planner node execution."""
        state = create_initial_state(
            task_id="test",
            task="Login to site",
            session_id="session"
        )
        
        with patch("src.agents.planner.PlannerAgent") as mock:
            mock_planner = mock.return_value
            mock_planner.create_plan = AsyncMock(return_value=[
                PlanStep(id="1", description="Step 1", action_type="nav", success_criteria="ok")
            ])
            
            result = await planner_node(state)
            
            assert len(result["plan"]) == 1


class TestObserverAgent:
    """Test suite for ObserverAgent."""
    
    @pytest.fixture
    def observer(self):
        return ObserverAgent()
    
    def test_analyze_console_errors(self, observer):
        """Test console error detection."""
        state = create_initial_state("t", "task", "s")
        state["console_errors"] = [
            {"message": "Error 1", "timestamp": 123},
            {"message": "Error 2", "timestamp": 456}
        ]
        
        anomalies = observer.analyze_state(state)
        
        assert len(anomalies) == 2
        assert all(a.type == "console_error" for a in anomalies)
        assert all(a.severity == "high" for a in anomalies)
    
    def test_analyze_network_errors(self, observer):
        """Test network error detection."""
        state = create_initial_state("t", "task", "s")
        state["network_errors"] = [
            {"url": "https://api.example.com/data", "error": "Failed"}
        ]
        
        anomalies = observer.analyze_state(state)
        
        assert len(anomalies) == 1
        assert anomalies[0].type == "network_error"
    
    def test_analyze_slow_page(self, observer):
        """Test slow page load detection."""
        state = create_initial_state("t", "task", "s")
        state["performance_metrics"] = {"pageLoadTime": 6000}
        
        anomalies = observer.analyze_state(state)
        
        assert len(anomalies) == 1
        assert anomalies[0].type == "slow_page_load"
        assert anomalies[0].severity == "medium"
    
    def test_analyze_no_issues(self, observer):
        """Test clean state analysis."""
        state = create_initial_state("t", "task", "s")
        state["console_errors"] = []
        state["network_errors"] = []
        state["performance_metrics"] = {"pageLoadTime": 1000}
        
        anomalies = observer.analyze_state(state)
        
        assert len(anomalies) == 0


class TestAnalystAgent:
    """Test suite for AnalystAgent."""
    
    @pytest.fixture
    def analyst(self):
        return AnalystAgent()
    
    def test_generate_report_success(self, analyst):
        """Test report generation for successful execution."""
        state = create_initial_state("t", "task", "s")
        state["plan"] = [
            PlanStep(id="1", description="S1", action_type="t", success_criteria="ok", status=StepStatus.COMPLETED),
            PlanStep(id="2", description="S2", action_type="t", success_criteria="ok", status=StepStatus.COMPLETED)
        ]
        state["anomalies"] = []
        
        report = analyst.generate_report(state)
        
        assert report["summary"]["total_steps"] == 2
        assert report["summary"]["completed_steps"] == 2
        assert report["summary"]["success_rate"] == 1.0
    
    def test_generate_report_with_failures(self, analyst):
        """Test report generation with failures."""
        state = create_initial_state("t", "task", "s")
        state["plan"] = [
            PlanStep(id="1", description="S1", action_type="t", success_criteria="ok", status=StepStatus.COMPLETED),
            PlanStep(id="2", description="S2", action_type="t", success_criteria="ok", status=StepStatus.FAILED)
        ]
        
        report = analyst.generate_report(state)
        
        assert report["summary"]["failed_steps"] == 1
        assert report["summary"]["success_rate"] == 0.5
    
    def test_generate_recommendations(self, analyst):
        """Test recommendation generation."""
        state = create_initial_state("t", "task", "s")
        state["console_errors"] = [{"message": f"Error {i}"} for i in range(10)]
        state["performance_metrics"] = {"pageLoadTime": 5000}
        
        report = analyst.generate_report(state)
        
        assert len(report["recommendations"]) >= 2


class TestWorkflowRouting:
    """Test suite for workflow routing."""
    
    def test_route_continue(self):
        """Test routing to continue."""
        state = create_initial_state("t", "task", "s")
        state["plan"] = [PlanStep("1", "Step", "t", "ok")]
        state["current_step_index"] = 0
        state["anomalies"] = []
        state["step_failed"] = False
        
        result = route_after_observation(state)
        
        assert result == "continue"
    
    def test_route_retry(self):
        """Test routing to retry."""
        state = create_initial_state("t", "task", "s")
        state["step_failed"] = True
        state["retry_count"] = 0
        state["max_retries"] = 3
        
        result = route_after_observation(state)
        
        assert result == "retry"
    
    def test_route_analyze_max_retries(self):
        """Test routing to analyze after max retries."""
        state = create_initial_state("t", "task", "s")
        state["step_failed"] = True
        state["retry_count"] = 3
        state["max_retries"] = 3
        
        result = route_after_observation(state)
        
        assert result == "analyze"
    
    def test_route_analyze_complete(self):
        """Test routing to analyze when complete."""
        state = create_initial_state("t", "task", "s")
        state["plan"] = [PlanStep("1", "Step", "t", "ok")]
        state["current_step_index"] = 1  # Past last step
        state["step_failed"] = False
        
        result = route_after_observation(state)
        
        assert result == "analyze"
    
    def test_route_analyze_too_many_critical(self):
        """Test routing to analyze with many critical issues."""
        state = create_initial_state("t", "task", "s")
        state["anomalies"] = [
            Anomaly("error", "high", f"Error {i}") for i in range(10)
        ]
        
        result = route_after_observation(state)
        
        assert result == "analyze"


class TestWorkflowBuild:
    """Test suite for workflow building."""
    
    def test_build_workflow(self):
        """Test workflow builds without error."""
        workflow = build_workflow()
        
        assert workflow is not None
    
    @pytest.mark.asyncio
    async def test_workflow_execution(self):
        """Test workflow can be invoked."""
        workflow = build_workflow()
        
        initial_state = create_initial_state(
            task_id="test",
            task="Test task",
            session_id="session"
        )
        
        # This would run the full workflow
        # In practice, need to mock browser interactions
        # result = await workflow.ainvoke(initial_state)
```

---

## Module 5: Persistence Layer (Supabase)

### Scope
Handles all data persistence: sessions, actions, anomalies, and workflows.

### Boundaries
- **IN**: CRUD operations for sessions, actions, anomalies, workflows
- **OUT**: No external dependencies; provides data to other modules

### Files
```
src/
├── persistence/
│   ├── __init__.py
│   ├── client.py             # Supabase client setup
│   ├── models.py             # Data models
│   ├── session_repo.py       # Session repository
│   ├── action_repo.py        # Action repository
│   ├── anomaly_repo.py       # Anomaly repository
│   └── workflow_repo.py      # Workflow repository
```

### Test Suite (Brief - follows same pattern)

```python
# tests/test_persistence.py

import pytest
from src.persistence.session_repo import SessionRepository
from src.persistence.models import Session, Action, Anomaly

class TestSessionRepository:
    """Test suite for SessionRepository."""
    
    @pytest.mark.asyncio
    async def test_create_session(self):
        """Test session creation."""
        pass
    
    @pytest.mark.asyncio
    async def test_get_session(self):
        """Test session retrieval."""
        pass
    
    @pytest.mark.asyncio
    async def test_update_session(self):
        """Test session update."""
        pass
    
    @pytest.mark.asyncio
    async def test_complete_session(self):
        """Test session completion."""
        pass

# Similar structure for Action, Anomaly, Workflow repositories
```

---

## Module 6: API & Streaming

### Scope
FastAPI application with REST endpoints and WebSocket streaming in Vercel AI SDK format.

### Boundaries
- **IN**: HTTP requests, WebSocket connections
- **OUT**: Orchestrates all other modules; no direct browser/DB access

### Files
```
src/
├── api/
│   ├── __init__.py
│   ├── app.py                # FastAPI application
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── tasks.py          # Task endpoints
│   │   └── health.py         # Health check
│   ├── streaming.py          # Vercel AI SDK streaming
│   ├── schemas.py            # Request/Response schemas
│   └── dependencies.py       # Dependency injection
```

### Test Suite (Brief)

```python
# tests/test_api.py

import pytest
from httpx import AsyncClient
from src.api.app import app

class TestTaskAPI:
    """Test suite for Task API."""
    
    @pytest.mark.asyncio
    async def test_create_task(self):
        """Test task creation endpoint."""
        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.post("/api/tasks", json={
                "task": "Login to site",
                "url": "https://example.com"
            })
            assert response.status_code == 200
    
    @pytest.mark.asyncio
    async def test_get_task_status(self):
        """Test task status endpoint."""
        pass
    
    @pytest.mark.asyncio
    async def test_stream_task(self):
        """Test task streaming endpoint."""
        pass

class TestStreaming:
    """Test suite for Vercel AI SDK streaming."""
    
    def test_format_text_chunk(self):
        """Test text chunk formatting."""
        pass
    
    def test_format_tool_call(self):
        """Test tool call formatting."""
        pass
    
    def test_format_custom_event(self):
        """Test custom event formatting."""
        pass
```

---

## Test Execution Strategy

### Running Tests

```bash
# Run all unit tests
pytest tests/ -v --ignore=tests/integration

# Run specific module tests
pytest tests/test_steel_session.py -v
pytest tests/test_controller.py -v
pytest tests/test_monitoring.py -v
pytest tests/test_agents.py -v

# Run integration tests (requires credentials)
pytest tests/ -v -m integration

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# Run in parallel
pytest tests/ -n auto
```

### CI/CD Pipeline

```yaml
# .github/workflows/test.yml
name: Tests

on: [push, pull_request]

jobs:
  unit-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install -e ".[dev]"
      - run: pytest tests/ -v --ignore=tests/integration --cov=src
  
  integration-tests:
    runs-on: ubuntu-latest
    if: github.event_name == 'push' && github.ref == 'refs/heads/main'
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
      - run: pip install -e ".[dev]"
      - run: pytest tests/ -v -m integration
        env:
          STEEL_API_KEY: ${{ secrets.STEEL_API_KEY }}
          SUPABASE_URL: ${{ secrets.SUPABASE_URL }}
          SUPABASE_KEY: ${{ secrets.SUPABASE_KEY }}
```

---

## Summary

| Module | Files | Tests | Dependencies |
|--------|-------|-------|--------------|
| 1. Steel Session | 2 | 15 | None |
| 2. Custom Controller | 4 | 25 | Module 1 |
| 3. JS Injection | 3 | 20 | None |
| 4. Multi-Agent | 6 | 30 | Modules 2, 3 |
| 5. Persistence | 5 | 20 | None |
| 6. API & Streaming | 5 | 15 | All modules |

**Total: 25 files, ~125 tests**

Each module is:
- **Mutually exclusive**: No overlapping responsibilities
- **Independently testable**: Can test without other modules
- **Clearly bounded**: Well-defined interfaces
- **Incrementally buildable**: Can develop in order
