"""
FastAPI routes for the customer support chat interface.
"""

from __future__ import annotations

import uuid
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from crews.support_crew import SupportCrew
from memory.session_memory import session_memory

router = APIRouter()
templates = Jinja2Templates(directory="templates")

# One crew instance (agents are stateless; memory lives in session_memory)
_crew = SupportCrew()


# ── Models ─────────────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    session_id: str
    message: str


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    session_closed: bool


# ── Endpoints ──────────────────────────────────────────────────────────────────

@router.get("/")
async def chat_ui(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="support_chat.html",
        context={}
    )


@router.post("/api/session/new")
async def new_session():
    """Generate a fresh session ID."""
    session_id = str(uuid.uuid4())
    session_memory.get_or_create(session_id)
    return {"session_id": session_id}


@router.post("/api/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest):
    """Process one customer message and return the agent reply."""
    reply = _crew.run(
        session_id=payload.session_id,
        user_message=payload.message.strip(),
    )
    return ChatResponse(
        session_id=payload.session_id,
        reply=reply,
        session_closed=session_memory.is_closed(payload.session_id),
    )


@router.get("/api/history/{session_id}")
async def get_history(session_id: str):
    """Return full conversation history for a session."""
    return {"session_id": session_id, "messages": session_memory.get_history(session_id)}


@router.delete("/api/session/{session_id}")
async def clear_session(session_id: str):
    """Clear session memory."""
    session_memory.clear(session_id)
    return {"status": "cleared", "session_id": session_id}