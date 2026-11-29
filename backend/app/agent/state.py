"""Typed LangGraph state schema for the 9-node camelCase pipeline."""

from __future__ import annotations

from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    # Caller inputs
    workspace_id: str
    session_id: str
    question: str
    problem_slug: str | None
    code: str | None
    last_execution: dict[str, Any] | None

    # Provider settings
    provider: str
    model_name: str
    api_key_override: str | None
    ollama_url_override: str | None

    # Loaded context
    history: list[dict[str, str]]
    problem_context: dict[str, Any] | None
    curriculum_snapshot: dict[str, Any]

    # Node outputs
    route: str
    sub_queries: list[str]
    ast_report: dict[str, Any] | None
    study_plan: dict[str, Any] | None
    retrieved_hits: list[dict[str, Any]]
    retrieval_diagnostics: dict[str, Any]
    answer: str
    citations: list[dict[str, Any]]

    # Verification & critique loop
    groundedness: float
    unsupported_claims: list[str]
    retries: int

    # Telemetry
    node_spans: list[dict[str, Any]]
    trace_id: str | None
