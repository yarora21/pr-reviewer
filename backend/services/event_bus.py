import asyncio
from typing import Dict, Optional
from models.events import TraceEvent, EventType

class EventBus:
    def __init__(self):
        self.queue: asyncio.Queue = asyncio.Queue()

    async def emit(self, event_type: EventType, message: str, agent: Optional[str] = None, data=None):
        event = TraceEvent.create(event_type=event_type, message=message, agent=agent, data=data)
        await self.queue.put(event)

    async def close(self):
        await self.queue.put(None)  # sentinel to signal completion

    async def drain(self):
        while True:
            event = await self.queue.get()
            if event is None:
                break
            yield event

# Global session store
_sessions: Dict[str, EventBus] = {}

def create_session(review_id: str) -> EventBus:
    bus = EventBus()
    _sessions[review_id] = bus
    return bus

def get_session(review_id: str) -> Optional[EventBus]:
    return _sessions.get(review_id)

def remove_session(review_id: str):
    _sessions.pop(review_id, None)
