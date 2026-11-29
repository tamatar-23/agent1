"""9-node streaming LangGraph state machine with hybrid retrieval, AST inspection, and critique loop."""

from __future__ import annotations

import asyncio
import json
import logging
import re
import time
from collections.abc import AsyncGenerator
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.llm_gateway import (
    call_llm_chat,
    strip_em_dashes,
    synthesize_deterministic,
)
from app.agent.state import AgentState
from app.agent.state_graph_compat import END, StateGraph
from app.config import ProviderName, get_settings
from app.db.models import AgentTrace, ChatMessage, ChatSession
from app.mastery.spaced_rep import build_curriculum_snapshot
from app.rag.bm25 import STOPWORDS
from app.rag.hybrid_retriever import hybrid_retriever
from app.sandbox.ast_analyzer import analyze_python_code
from app.sandbox.problem_bank import get_problem

log = logging.getLogger("camelcase.agent")

_WORD_TOKEN_RE = re.compile(r"[a-zA-Z0-9_]+")
_CITATION_TAG_RE = re.compile(r"\[(\d+)\]")


def classify_intent_heuristic(question: str, has_code: bool) -> str | None:
    """Fast zero-token intent classification for unambiguous user intents."""
    q = question.lower().strip()

    if any(
        phrase in q
        for phrase in (
            "what did you just",
            "what did we just",
            "previous answer",
            "earlier answer",
            "last answer",
            "repeat what you",
            "what did you recommend",
            "summarize our chat",
        )
    ):
        return "memory_recall"

    if any(
        phrase in q
        for phrase in (
            "study plan",
            "practice plan",
            "roadmap",
            "curriculum",
            "what should i practice",
            "what should i solve next",
            "next topic",
            "learning path",
            "study schedule",
        )
    ):
        return "study_architect"

    if any(
        phrase in q
        for phrase in (
            "review my code",
            "grade my",
            "critique my",
            "check my code",
            "analyze my complexity",
            "time complexity of my",
            "why is my code",
            "my solution",
        )
    ):
        return "code_review"

    if has_code and any(
        phrase in q
        for phrase in (
            "hint",
            "nudge",
            "stuck",
            "failing test",
            "wrong answer",
            "edge case",
            "check invariant",
        )
    ):
        return "socratic_coach"

    return None


def compute_claim_groundedness(
    answer: str,
    hits: list[dict[str, Any]],
    ast_report: dict[str, Any] | None,
    problem_context: dict[str, Any] | None,
    study_plan: dict[str, Any] | None,
    route: str,
) -> tuple[float, list[str]]:
    """Verify citation validity and sentence-level claim support against retrieved evidence."""
    if route == "memory_recall":
        return 1.0, []

    lower_ans = answer.lower()
    if "outside the camelcase" in lower_ans or "no earlier assistant response" in lower_ans:
        return 1.0, []

    evidence_parts: list[str] = [h["content"] for h in hits]
    if problem_context:
        evidence_parts.append(json.dumps(problem_context))
    if ast_report:
        evidence_parts.append(json.dumps(ast_report))
        evidence_parts.append("estimated runtime space max loop nesting static ast inspection")
    if study_plan:
        evidence_parts.append(json.dumps(study_plan))
        evidence_parts.append("curriculum readiness prerequisite graph mastery solve")

    if not evidence_parts:
        return 0.85, []

    evidence_text = "\n".join(evidence_parts).lower()
    evidence_terms = {
        tok for tok in _WORD_TOKEN_RE.findall(evidence_text) if len(tok) > 2 and tok not in STOPWORDS
    }

    # Check citation index bounds
    cited_nums = [int(m) for m in _CITATION_TAG_RE.findall(answer)]
    invalid_cites = [n for n in cited_nums if n < 1 or n > max(1, len(hits))]

    # Strip fenced code blocks when splitting prose claims
    prose = re.sub(r"```.*?```", "", answer, flags=re.DOTALL)
    sentences = [
        s.strip()
        for s in re.split(r"(?<=[.!?])\s+|\n+", prose)
        if len(s.strip()) > 20 and not s.strip().startswith("#")
    ]
    if not sentences:
        base = 0.9 if not invalid_cites else 0.6
        return base, [f"Invalid citation [{c}]" for c in invalid_cites]

    supported = 0
    unsupported: list[str] = [f"Out-of-range citation [{c}]" for c in invalid_cites]

    for sent in sentences:
        terms = {
            tok
            for tok in _WORD_TOKEN_RE.findall(sent.lower())
            if len(tok) > 2 and tok not in STOPWORDS and not tok.isdigit()
        }
        if not terms:
            supported += 1
            continue
        overlap_ratio = len(terms & evidence_terms) / len(terms)
        if overlap_ratio >= 0.38:
            supported += 1
        else:
            unsupported.append(sent[:120])

    raw_score = supported / len(sentences)
    penalty = 0.15 * len(invalid_cites)
    # Slight boost when grounded citations are explicitly attached
    cite_bonus = 0.06 if (cited_nums and not invalid_cites) else 0.0
    final_score = round(max(0.0, min(1.0, raw_score - penalty + cite_bonus)), 3)
    return final_score, unsupported[:3]


def build_compiled_graph(db: AsyncSession):
    """Compile the 9-node LangGraph StateGraph bound to the request's AsyncSession."""
    settings = get_settings()

    async def load_context_node(state: AgentState) -> dict[str, Any]:
        t0 = time.perf_counter()
        session_id = state["session_id"]
        workspace_id = state["workspace_id"]

        msg_rows = (
            await db.execute(
                select(ChatMessage)
                .where(ChatMessage.session_id == session_id)
                .order_by(ChatMessage.created_at.asc())
            )
        ).scalars().all()
        history = [{"role": m.role, "content": m.content} for m in msg_rows[-8:]]

        prob = get_problem(state["problem_slug"]) if state.get("problem_slug") else None
        problem_ctx = prob.to_public_dict() if prob else None
        curriculum = await build_curriculum_snapshot(db, workspace_id)

        dur = round((time.perf_counter() - t0) * 1000.0, 2)
        spans = list(state.get("node_spans", [])) + [
            {"node": "load_context", "duration_ms": dur, "detail": f"{len(history)} turns"}
        ]
        return {
            "history": history,
            "problem_context": problem_ctx,
            "curriculum_snapshot": curriculum,
            "retries": 0,
            "node_spans": spans,
        }

    async def intent_router_node(state: AgentState) -> dict[str, Any]:
        t0 = time.perf_counter()
        question = state["question"]
        has_code = bool((state.get("code") or "").strip())
        route = classify_intent_heuristic(question, has_code=has_code)

        if route is None:
            provider: ProviderName = state.get("provider", "local")  # type: ignore[assignment]
            if provider != "local":
                try:
                    raw = await call_llm_chat(
                        provider=provider,
                        model_name=state["model_name"],
                        system_prompt=(
                            "Classify the user query into exactly one token: "
                            "concept_rag, socratic_coach, code_review, study_architect, or memory_recall."
                        ),
                        messages=[{"role": "user", "content": question}],
                        api_key_override=state.get("api_key_override"),
                        ollama_url_override=state.get("ollama_url_override"),
                        temperature=0.0,
                        max_tokens=16,
                    )
                    tok = raw.strip().lower()
                    for candidate in (
                        "memory_recall",
                        "study_architect",
                        "code_review",
                        "socratic_coach",
                        "concept_rag",
                    ):
                        if candidate in tok:
                            route = candidate
                            break
                except Exception:
                    route = None

        if route is None:
            route = "concept_rag"

        dur = round((time.perf_counter() - t0) * 1000.0, 2)
        spans = list(state.get("node_spans", [])) + [
            {"node": "intent_router", "duration_ms": dur, "detail": route}
        ]
        return {"route": route, "node_spans": spans}

    async def query_rewriter_node(state: AgentState) -> dict[str, Any]:
        t0 = time.perf_counter()
        question = state["question"].strip()
        history = state.get("history", [])
        sub_queries: list[str] = []

        # Resolve conversational pronouns using the prior turn topic
        q_lower = question.lower()
        if history and any(p in q_lower.split() for p in ("it", "that", "they", "this", "them")):
            prev_user = next(
                (m["content"] for m in reversed(history) if m["role"] == "user"), ""
            )
            if prev_user:
                sub_queries.append(f"{prev_user} {question}")

        # Split comparison queries ("BFS vs DFS" / "difference between X and Y")
        if " vs " in q_lower or " versus " in q_lower:
            parts = re.split(r"\bvs\.?\b|\bversus\b", question, flags=re.IGNORECASE)
            for p in parts[:2]:
                if len(p.strip()) > 2:
                    sub_queries.append(p.strip())

        if question not in sub_queries:
            sub_queries.insert(0, question)

        dur = round((time.perf_counter() - t0) * 1000.0, 2)
        spans = list(state.get("node_spans", [])) + [
            {"node": "query_rewriter", "duration_ms": dur, "detail": f"{len(sub_queries)} query"}
        ]
        return {"sub_queries": sub_queries[:3], "node_spans": spans}

    async def code_inspector_node(state: AgentState) -> dict[str, Any]:
        t0 = time.perf_counter()
        code = (state.get("code") or "").strip()
        ast_dict = analyze_python_code(code).to_dict() if code else None
        prob = state.get("problem_context")
        q = state["question"]
        if prob:
            sub_q = f"{prob['topic_label']} {prob['title']} {q}"
        else:
            sub_q = q

        dur = round((time.perf_counter() - t0) * 1000.0, 2)
        detail = ast_dict["estimated_time_complexity"] if ast_dict else "no buffer"
        spans = list(state.get("node_spans", [])) + [
            {"node": "code_inspector", "duration_ms": dur, "detail": detail}
        ]
        return {"ast_report": ast_dict, "sub_queries": [sub_q], "node_spans": spans}

    async def study_planner_node(state: AgentState) -> dict[str, Any]:
        t0 = time.perf_counter()
        curriculum = state.get("curriculum_snapshot") or {}
        recs = curriculum.get("recommendations", [])
        top_topic = recs[0]["topic_title"] if recs else "Asymptotic Complexity"
        sub_q = f"{top_topic} {state['question']}"

        dur = round((time.perf_counter() - t0) * 1000.0, 2)
        spans = list(state.get("node_spans", [])) + [
            {"node": "study_planner", "duration_ms": dur, "detail": top_topic}
        ]
        return {"study_plan": curriculum, "sub_queries": [sub_q], "node_spans": spans}

    async def hybrid_retriever_node(state: AgentState) -> dict[str, Any]:
        t0 = time.perf_counter()
        queries = state.get("sub_queries") or [state["question"]]

        merged_hits: dict[str, dict[str, Any]] = {}
        primary_diag: dict[str, Any] = {}

        for idx, sub_q in enumerate(queries):
            res = await hybrid_retriever.search(db, query=sub_q, top_k=4)
            if idx == 0:
                primary_diag = res
            for h in res.get("hybrid", []):
                cid = h["chunk_id"]
                if cid not in merged_hits or h["rrf_score"] > merged_hits[cid]["rrf_score"]:
                    merged_hits[cid] = dict(h)

        ordered = sorted(
            merged_hits.values(),
            key=lambda item: (-float(item["rrf_score"]), item["chunk_id"]),
        )[:4]
        for rank_idx, item in enumerate(ordered, start=1):
            item["citation_index"] = rank_idx

        dur = round((time.perf_counter() - t0) * 1000.0, 2)
        spans = list(state.get("node_spans", [])) + [
            {
                "node": "hybrid_retriever",
                "duration_ms": dur,
                "detail": f"{len(ordered)} chunks",
            }
        ]
        return {
            "retrieved_hits": ordered,
            "retrieval_diagnostics": primary_diag,
            "node_spans": spans,
        }

    async def synthesizer_node(state: AgentState) -> dict[str, Any]:
        t0 = time.perf_counter()
        route = state.get("route", "concept_rag")
        provider: ProviderName = state.get("provider", "local")  # type: ignore[assignment]
        hits = state.get("retrieved_hits", [])
        history = state.get("history", [])
        prob = state.get("problem_context")
        ast_rep = state.get("ast_report")
        last_exec = state.get("last_execution")
        study_plan = state.get("study_plan")
        retries = state.get("retries", 0)
        unsupported = state.get("unsupported_claims", [])

        answer_text: str | None = None

        if provider != "local":
            context_blocks: list[str] = []
            for h in hits:
                context_blocks.append(f"[{h['citation_index']}] {h['content']}")
            if prob:
                context_blocks.append(
                    f"ACTIVE PROBLEM: {prob['title']} | Optimal: {prob['optimal_time']} time, "
                    f"{prob['optimal_space']} space | Invariant: {prob['invariant_note']} | "
                    f"Hints: {prob['hints']}"
                )
            if ast_rep:
                context_blocks.append(f"CANDIDATE CODE AST: {json.dumps(ast_rep)}")
            if last_exec:
                context_blocks.append(f"SANDBOX EXECUTION: {json.dumps(last_exec)}")
            if study_plan and route == "study_architect":
                context_blocks.append(
                    f"CURRICULUM SNAPSHOT: readiness={study_plan.get('readiness_score')}% "
                    f"recommendations={json.dumps(study_plan.get('recommendations', []))}"
                )

            sys_lines = [
                "You are camelCase, a concise, Staff-level algorithm and technical interview coach.",
                "Rules:",
                "1. Ground every technical claim in the numbered reference context and cite sources inline as [1], [2].",
                "2. Never use em dashes or en dashes anywhere. Use colons, commas, or periods instead.",
                "3. On socratic_coach queries, guide via invariants and progressive questions rather than dumping the complete solution.",
                "4. If a question is unrelated to algorithms, data structures, Python, or interviews, decline in two plain sentences.",
            ]
            if retries > 0 and unsupported:
                sys_lines.append(
                    f"CRITIQUE RETRY {retries}: Remove or strictly ground unsupported statements: {unsupported}"
                )
            if context_blocks:
                sys_lines.append("\nREFERENCE CONTEXT:\n" + "\n\n".join(context_blocks))

            chat_msgs = [*history[-6:], {"role": "user", "content": state["question"]}]
            try:
                raw_llm = await call_llm_chat(
                    provider=provider,
                    model_name=state["model_name"],
                    system_prompt="\n".join(sys_lines),
                    messages=chat_msgs,
                    api_key_override=state.get("api_key_override"),
                    ollama_url_override=state.get("ollama_url_override"),
                )
                answer_text = strip_em_dashes(raw_llm)
            except Exception:
                answer_text = None

        if not answer_text:
            answer_text = synthesize_deterministic(
                route=route,
                question=state["question"],
                history=history,
                hits=hits,
                problem_context=prob,
                ast_report=ast_rep,
                last_execution=last_exec,
                study_plan=study_plan,
            )

        citations = [
            {
                "index": h["citation_index"],
                "chunk_id": h["chunk_id"],
                "topic": h["topic"],
                "section_title": h["section_title"],
                "rrf_score": h["rrf_score"],
                "dense_rank": h["dense_rank"],
                "bm25_rank": h["bm25_rank"],
                "excerpt": h["content"][:420],
            }
            for h in hits
        ]

        dur = round((time.perf_counter() - t0) * 1000.0, 2)
        spans = list(state.get("node_spans", [])) + [
            {"node": "synthesizer", "duration_ms": dur, "detail": provider}
        ]
        return {"answer": answer_text, "citations": citations, "node_spans": spans}

    async def hallucination_guard_node(state: AgentState) -> dict[str, Any]:
        t0 = time.perf_counter()
        score, unsupported = compute_claim_groundedness(
            answer=state.get("answer", ""),
            hits=state.get("retrieved_hits", []),
            ast_report=state.get("ast_report"),
            problem_context=state.get("problem_context"),
            study_plan=state.get("study_plan"),
            route=state.get("route", "concept_rag"),
        )
        retries = state.get("retries", 0) + 1
        dur = round((time.perf_counter() - t0) * 1000.0, 2)
        spans = list(state.get("node_spans", [])) + [
            {
                "node": "hallucination_guard",
                "duration_ms": dur,
                "detail": f"grounded={score:.2f}",
            }
        ]
        return {
            "groundedness": score,
            "unsupported_claims": unsupported,
            "retries": retries,
            "node_spans": spans,
        }

    async def persist_turn_node(state: AgentState) -> dict[str, Any]:
        t0 = time.perf_counter()
        session_id = state["session_id"]
        spans = list(state.get("node_spans", []))
        total_ms = round(sum(float(s["duration_ms"]) for s in spans), 2)

        user_msg = ChatMessage(
            session_id=session_id,
            role="user",
            content=state["question"],
            citations_json=[],
        )
        db.add(user_msg)
        await db.flush()

        trace = AgentTrace(
            session_id=session_id,
            route=state.get("route", "concept_rag"),
            provider=state.get("provider", "local"),
            total_latency_ms=total_ms,
            groundedness=float(state.get("groundedness", 1.0)),
            retries=max(0, int(state.get("retries", 1)) - 1),
            node_spans_json=spans,
            retrieval_diagnostics_json=state.get("retrieval_diagnostics") or {},
        )
        db.add(trace)
        await db.flush()

        assistant_msg = ChatMessage(
            session_id=session_id,
            role="assistant",
            content=state.get("answer", ""),
            citations_json=state.get("citations", []),
            trace_id=trace.id,
        )
        db.add(assistant_msg)
        await db.commit()

        dur = round((time.perf_counter() - t0) * 1000.0, 2)
        final_spans = spans + [{"node": "persist_turn", "duration_ms": dur, "detail": "saved"}]
        return {"trace_id": trace.id, "node_spans": final_spans}

    def route_branch(state: AgentState) -> str:
        r = state.get("route", "concept_rag")
        if r == "memory_recall":
            return "synthesizer"
        if r in ("socratic_coach", "code_review"):
            return "code_inspector"
        if r == "study_architect":
            return "study_planner"
        return "query_rewriter"

    def critique_branch(state: AgentState) -> str:
        score = float(state.get("groundedness", 1.0))
        attempts = int(state.get("retries", 1))
        provider = state.get("provider", "local")
        # Retry generation when using an LLM and groundedness is below threshold
        if provider != "local" and score < settings.groundedness_threshold and attempts <= settings.max_critique_retries:
            return "synthesizer"
        return "persist_turn"

    graph = StateGraph(AgentState)
    graph.add_node("load_context", load_context_node)
    graph.add_node("intent_router", intent_router_node)
    graph.add_node("query_rewriter", query_rewriter_node)
    graph.add_node("code_inspector", code_inspector_node)
    graph.add_node("study_planner", study_planner_node)
    graph.add_node("hybrid_retriever", hybrid_retriever_node)
    graph.add_node("synthesizer", synthesizer_node)
    graph.add_node("hallucination_guard", hallucination_guard_node)
    graph.add_node("persist_turn", persist_turn_node)

    graph.set_entry_point("load_context")
    graph.add_edge("load_context", "intent_router")
    graph.add_conditional_edges(
        "intent_router",
        route_branch,
        {
            "query_rewriter": "query_rewriter",
            "code_inspector": "code_inspector",
            "study_planner": "study_planner",
            "synthesizer": "synthesizer",
        },
    )
    graph.add_edge("query_rewriter", "hybrid_retriever")
    graph.add_edge("code_inspector", "hybrid_retriever")
    graph.add_edge("study_planner", "hybrid_retriever")
    graph.add_edge("hybrid_retriever", "synthesizer")
    graph.add_edge("synthesizer", "hallucination_guard")
    graph.add_conditional_edges(
        "hallucination_guard",
        critique_branch,
        {"synthesizer": "synthesizer", "persist_turn": "persist_turn"},
    )
    graph.add_edge("persist_turn", END)

    return graph.compile()


async def ensure_chat_session(
    db: AsyncSession,
    workspace_id: str,
    session_id: str | None,
    problem_slug: str | None,
    question: str,
) -> ChatSession:
    """Fetch existing session for workspace or create a new one."""
    if session_id:
        res = await db.execute(
            select(ChatSession).where(
                ChatSession.id == session_id,
                ChatSession.workspace_id == workspace_id,
            )
        )
        found = res.scalar_one_or_none()
        if found is not None:
            return found

    session = ChatSession(
        workspace_id=workspace_id,
        problem_slug=problem_slug,
        title=question.strip()[:80] or "Studio thread",
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return session


async def run_agent_once(
    db: AsyncSession,
    *,
    workspace_id: str,
    question: str,
    session_id: str | None = None,
    problem_slug: str | None = None,
    code: str | None = None,
    last_execution: dict[str, Any] | None = None,
    provider_override: str | None = None,
    model_override: str | None = None,
    api_key_override: str | None = None,
    ollama_url_override: str | None = None,
) -> dict[str, Any]:
    """Execute the full 9-node graph and return structured output (used by eval & sync callers)."""
    settings = get_settings()
    provider, default_model = settings.detect_active_provider(provider_override)
    model_name = (model_override or "").strip() or default_model

    chat_session = await ensure_chat_session(db, workspace_id, session_id, problem_slug, question)
    compiled = build_compiled_graph(db)
    final_state = await compiled.ainvoke(
        {
            "workspace_id": workspace_id,
            "session_id": chat_session.id,
            "question": question,
            "problem_slug": problem_slug,
            "code": code,
            "last_execution": last_execution,
            "provider": provider,
            "model_name": model_name,
            "api_key_override": api_key_override,
            "ollama_url_override": ollama_url_override,
        }
    )
    return {
        "session_id": chat_session.id,
        "trace_id": final_state.get("trace_id"),
        "route": final_state.get("route", "concept_rag"),
        "provider": provider,
        "model": model_name,
        "answer": final_state.get("answer", ""),
        "citations": final_state.get("citations", []),
        "groundedness": final_state.get("groundedness", 1.0),
        "retries": max(0, int(final_state.get("retries", 1)) - 1),
        "node_spans": final_state.get("node_spans", []),
        "retrieval_diagnostics": final_state.get("retrieval_diagnostics", {}),
    }


async def stream_agent_sse(
    db: AsyncSession,
    *,
    workspace_id: str,
    question: str,
    session_id: str | None = None,
    problem_slug: str | None = None,
    code: str | None = None,
    last_execution: dict[str, Any] | None = None,
    provider_override: str | None = None,
    model_override: str | None = None,
    api_key_override: str | None = None,
    ollama_url_override: str | None = None,
) -> AsyncGenerator[str, None]:
    """Stream real-time node execution telemetry and answer tokens formatted as SSE frames."""
    settings = get_settings()
    provider, default_model = settings.detect_active_provider(provider_override)
    model_name = (model_override or "").strip() or default_model
    chat_session = await ensure_chat_session(db, workspace_id, session_id, problem_slug, question)
    compiled = build_compiled_graph(db)

    initial_state: AgentState = {
        "workspace_id": workspace_id,
        "session_id": chat_session.id,
        "question": question,
        "problem_slug": problem_slug,
        "code": code,
        "last_execution": last_execution,
        "provider": provider,
        "model_name": model_name,
        "api_key_override": api_key_override,
        "ollama_url_override": ollama_url_override,
    }

    yield _sse("session", {"session_id": chat_session.id, "provider": provider, "model": model_name})

    accumulated: dict[str, Any] = dict(initial_state)

    async for update in compiled.astream(initial_state, stream_mode="updates"):
        for node_name, delta in update.items():
            accumulated.update(delta)
            spans = delta.get("node_spans", [])
            last_span = spans[-1] if spans else {"node": node_name, "duration_ms": 0.0, "detail": ""}
            yield _sse(
                "node_complete",
                {
                    "node": node_name,
                    "duration_ms": last_span.get("duration_ms", 0.0),
                    "detail": last_span.get("detail", ""),
                },
            )
            if node_name == "synthesizer":
                answer = delta.get("answer", "")
                # Stream word chunks cleanly for responsive progressive rendering
                tokens = re.findall(r"\S+\s*", answer)
                step = 5
                for i in range(0, len(tokens), step):
                    chunk_str = "".join(tokens[i : i + step])
                    yield _sse("token", {"delta": chunk_str})
                    await asyncio.sleep(0.008)

    spans_all = accumulated.get("node_spans", [])
    total_ms = round(sum(float(s.get("duration_ms", 0.0)) for s in spans_all), 2)
    yield _sse(
        "complete",
        {
            "session_id": chat_session.id,
            "trace_id": accumulated.get("trace_id"),
            "route": accumulated.get("route", "concept_rag"),
            "provider": provider,
            "model": model_name,
            "answer": accumulated.get("answer", ""),
            "citations": accumulated.get("citations", []),
            "groundedness": accumulated.get("groundedness", 1.0),
            "retries": max(0, int(accumulated.get("retries", 1)) - 1),
            "total_latency_ms": total_ms,
            "node_spans": spans_all,
            "retrieval_diagnostics": accumulated.get("retrieval_diagnostics", {}),
        },
    )


def _sse(event: str, payload: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(payload)}\n\n"
