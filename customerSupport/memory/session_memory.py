"""
In-memory session store keyed by session_id.
Keeps conversation history + resolved context per session.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Message:
    role: str          # "user" | "assistant"
    content: str
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())


@dataclass
class SessionData:
    session_id: str
    messages: list[Message] = field(default_factory=list)
    resolved_module: str | None = None
    resolved_keyword: str | None = None
    closed: bool = False   # True after customer says thank you


class SessionMemory:
    def __init__(self) -> None:
        self._store: dict[str, SessionData] = defaultdict(
            lambda: SessionData(session_id="")
        )

    def get_or_create(self, session_id: str) -> SessionData:
        if session_id not in self._store:
            self._store[session_id] = SessionData(session_id=session_id)
        return self._store[session_id]

    def add_message(self, session_id: str, role: str, content: str) -> None:
        sess = self.get_or_create(session_id)
        sess.messages.append(Message(role=role, content=content))

    def get_history(self, session_id: str) -> list[dict]:
        sess = self.get_or_create(session_id)
        return [{"role": m.role, "content": m.content} for m in sess.messages]

    def get_history_text(self, session_id: str) -> str:
        return "\n".join(
            f"{m['role'].upper()}: {m['content']}"
            for m in self.get_history(session_id)
        )

    def close_session(self, session_id: str) -> None:
        if session_id in self._store:
            self._store[session_id].closed = True

    def is_closed(self, session_id: str) -> bool:
        return self._store.get(session_id, SessionData("")).closed

    def clear(self, session_id: str) -> None:
        if session_id in self._store:
            del self._store[session_id]


# Singleton
session_memory = SessionMemory()