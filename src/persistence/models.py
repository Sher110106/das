from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Any


@dataclass
class Session:
    id: Optional[str] = None
    task_id: str = ""
    steel_session_id: str = ""
    status: str = "active"
    created_at: Optional[str] = None
    completed_at: Optional[str] = None
    total_actions: int = 0
    total_errors: int = 0
    pages_visited: int = 0
    avg_load_time_ms: Optional[float] = None

    @classmethod
    def from_dict(cls, data: dict) -> "Session":
        return cls(**data)

    def to_insert(self) -> dict:
        return {
            "task_id": self.task_id,
            "steel_session_id": self.steel_session_id,
            "status": self.status,
        }


@dataclass
class Action:
    id: Optional[str] = None
    session_id: str = ""
    action_name: str = ""
    action_params: dict = field(default_factory=dict)
    result: Optional[str] = None
    step_number: Optional[int] = None
    timestamp: Optional[str] = None

    @classmethod
    def from_dict(cls, data: dict) -> "Action":
        return cls(**data)

    def to_insert(self) -> dict:
        return {
            "session_id": self.session_id,
            "action_name": self.action_name,
            "action_params": self.action_params,
            "result": self.result,
            "step_number": self.step_number,
        }


@dataclass
class Anomaly:
    id: Optional[str] = None
    session_id: str = ""
    anomaly_type: str = ""
    severity: str = ""
    page_url: Optional[str] = None
    details: dict = field(default_factory=dict)
    timestamp: Optional[str] = None

    @classmethod
    def from_dict(cls, data: dict) -> "Anomaly":
        return cls(**data)

    def to_insert(self) -> dict:
        return {
            "session_id": self.session_id,
            "anomaly_type": self.anomaly_type,
            "severity": self.severity,
            "page_url": self.page_url,
            "details": self.details,
        }


@dataclass
class Workflow:
    id: Optional[str] = None
    name: str = ""
    description: Optional[str] = None
    domain: str = ""
    steps: list[dict] = field(default_factory=list)
    execution_count: int = 0
    success_count: int = 0
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    embedding: Optional[Any] = None

    @classmethod
    def from_dict(cls, data: dict) -> "Workflow":
        return cls(**data)

    def to_insert(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "domain": self.domain,
            "steps": self.steps,
        }


@dataclass
class Report:
    id: Optional[str] = None
    session_id: str = ""
    report: dict = field(default_factory=dict)
    created_at: Optional[str] = None

    @classmethod
    def from_dict(cls, data: dict) -> "Report":
        return cls(**data)

    def to_insert(self) -> dict:
        return {
            "session_id": self.session_id,
            "report": self.report,
        }
