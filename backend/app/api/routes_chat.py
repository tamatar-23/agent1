"""Streaming SSE chat, session history, and execution trace endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.graph import run_agent_once, stream_agent_sse
from app.auth.security import resolve_workspace
from app.db.models import AgentTrace, ChatMessage, ChatSession, User, Workspace
from app.db.session import get_db

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatTurnRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=4000)
    session_id: str | None = None
    problem_slug: str | None = None
    code: str | None = None
    last_execution: dict[str, Any] | None = None


@router.post("/stream")
async def chat_stream(
    payload: ChatTurnRequest,
    db: AsyncSession = Depends(get_db),
    resolved: tuple[Workspace, User | None, str | None] = Depends(resolve_workspace),
    x_llm_provider: str | None = Header(default=None),
    x_llm_model: str | None = Header(default=None),
    x_llm_api_key: str | None = Header(default=None),
    x_ollama_url: str | None = Header(default=None),
) -> StreamingResponse:
    """Stream 9-node LangGraph execution events and answer tokens via Server-Sent Events."""
    ws, _, _ = resolved
    generator = stream_agent_sse(
        db=db,
        workspace_id=ws.id,
        question=payload.question,
        session_id=payload.session_id,
        problem_slug=payload.problem_slug,
        code=payload.code,
        last_execution=payload.last_execution,
        provider_override=x_llm_provider,
        model_override=x_llm_model,
        api_key_override=x_llm_api_key,
        ollama_url_override=x_ollama_url,
    )
    return StreamingResponse(
        generator,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/turn")
async def chat_turn_sync(
    payload: ChatTurnRequest,
    db: AsyncSession = Depends(get_db),
    resolved: tuple[Workspace, User | None, str | None] = Depends(resolve_workspace),
    x_llm_provider: str | None = Header(default=None),
    x_llm_model: str | None = Header(default=None),
    x_llm_api_key: str | None = Header(default=None),
    x_ollama_url: str | None = Header(default=None),
) -> dict:
    """Non-streaming JSON turn endpoint for programmatic callers and tests."""
    ws, _, _ = resolved
    return await run_agent_once(
        db=db,
        workspace_id=ws.id,
        question=payload.question,
        session_id=payload.session_id,
        problem_slug=payload.problem_slug,
        code=payload.code,
        last_execution=payload.last_execution,
        provider_override=x_llm_provider,
        model_override=x_llm_model,
        api_key_override=x_llm_api_key,
        ollama_url_override=x_ollama_url,
    )


@router.get("/sessions")
async def list_sessions(
    db: AsyncSession = Depends(get_db),
    resolved: tuple[Workspace, User | None, str | None] = Depends(resolve_workspace),
) -> dict:
    """List recent chat threads belonging to the active workspace."""
    ws, _, _ = resolved
    rows = (
        await db.execute(
            select(ChatSession)
            .where(ChatSession.workspace_id == ws.id)
            .order_by(ChatSession.updated_at.desc())
            .limit(20)
        )
    ).scalars().all()
    return {
        "sessions": [
            {
                "id": r.id,
                "title": r.title,
                "problem_slug": r.problem_slug,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]
    }


@router.get("/sessions/{session_id}")
async def get_session_messages(
    session_id: str,
    db: AsyncSession = Depends(get_db),
    resolved: tuple[Workspace, User | None, str | None] = Depends(resolve_workspace),
) -> dict:
    """Load message history and traces for a specific chat thread."""
    ws, _, _ = resolved
    sess = (
        await db.execute(
            select(ChatSession).where(
                ChatSession.id == session_id,
                ChatSession.workspace_id == ws.id,
            )
        )
    ).scalar_one_or_none()
    if sess is None:
        raise HTTPException(status_code=404, detail="Session not found.")

    msgs = (
        await db.execute(
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at.asc())
        )
    ).scalars().all()
    return {
        "session": {"id": sess.id, "title": sess.title, "problem_slug": sess.problem_slug},
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "citations": m.citations_json or [],
                "trace_id": m.trace_id,
                "created_at": m.created_at.isoformat(),
            }
            for m in msgs
        ],
    }


@router.get("/traces")
async def list_recent_traces(
    db: AsyncSession = Depends(get_db),
    resolved: tuple[Workspace, User | None, str | None] = Depends(resolve_workspace),
) -> dict:
    """Return latest 15 LangGraph execution traces for the active workspace."""
    ws, _, _ = resolved
    stmt = (
        select(AgentTrace)
        .join(ChatSession, AgentTrace.session_id == ChatSession.id)
        .where(ChatSession.workspace_id == ws.id)
        .order_by(AgentTrace.created_at.desc())
        .limit(15)
    )
    rows = (await db.execute(stmt)).scalars().all()
    return {
        "traces": [
            {
                "id": t.id,
                "route": t.route,
                "provider": t.provider,
                "total_latency_ms": t.total_latency_ms,
                "groundedness": t.groundedness,
                "retries": t.retries,
                "node_spans": t.node_spans_json or [],
                "retrieval_diagnostics": t.retrieval_diagnostics_json or {},
                "created_at": t.created_at.isoformat(),
            }
            for t in rows
        ]
    }
