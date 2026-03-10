from pydantic import BaseModel
from typing import Any, Optional
from enum import Enum
from datetime import datetime, timezone

class EventType(str, Enum):
    FETCHING_PR = "FETCHING_PR"
    PR_FETCHED = "PR_FETCHED"
    CHUNKING_DIFF = "CHUNKING_DIFF"
    DIFF_CHUNKED = "DIFF_CHUNKED"
    AGENT_STARTED = "AGENT_STARTED"
    AGENT_THINKING = "AGENT_THINKING"
    AGENT_COMPLETE = "AGENT_COMPLETE"
    SYNTHESIZING = "SYNTHESIZING"
    POSTING_COMMENT = "POSTING_COMMENT"
    REVIEW_COMPLETE = "REVIEW_COMPLETE"
    ERROR = "ERROR"

class TraceEvent(BaseModel):
    event_type: EventType
    timestamp: str
    agent: Optional[str] = None
    message: str
    data: Optional[Any] = None

    @classmethod
    def create(cls, event_type: EventType, message: str, agent: Optional[str] = None, data: Optional[Any] = None) -> "TraceEvent":
        return cls(
            event_type=event_type,
            timestamp=datetime.now(timezone.utc).isoformat(),
            agent=agent,
            message=message,
            data=data
        )
