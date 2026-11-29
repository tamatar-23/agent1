"""Multi-provider async LLM gateway (Groq, OpenAI, Gemini, Ollama) and deterministic synthesizer."""

from __future__ import annotations

import asyncio
import logging
import re
from typing import Any

import httpx

from app.config import ProviderName, get_settings
from app.rag.bm25 import tokenize_technical

log = logging.getLogger("camelcase.llm")


async def call_llm_chat(
    *,
    provider: ProviderName,
    model_name: str,
    system_prompt: str,
    messages: list[dict[str, str]],
    api_key_override: str | None = None,
    ollama_url_override: str | None = None,
    temperature: float = 0.1,
    max_tokens: int = 900,
) -> str:
    """Invoke configured cloud or local Ollama model with exponential retry on transient errors."""
    settings = get_settings()

    for attempt in range(3):
        try:
            async with httpx.AsyncClient(timeout=28.0) as client:
                if provider in ("groq", "openai"):
                    url = (
                        "https://api.groq.com/openai/v1/chat/completions"
                        if provider == "groq"
                        else "https://api.openai.com/v1/chat/completions"
                    )
                    key = (
                        api_key_override
                        or (settings.groq_api_key if provider == "groq" else settings.openai_api_key)
                    ).strip()
                    if not key:
                        raise RuntimeError(f"Missing API key for provider `{provider}`.")
                    payload = {
                        "model": model_name,
                        "temperature": temperature,
                        "max_tokens": max_tokens,
                        "messages": [{"role": "system", "content": system_prompt}, *messages],
                    }
                    resp = await client.post(
                        url,
                        headers={"Authorization": f"Bearer {key}"},
                        json=payload,
                    )
                    if resp.status_code in (429, 500, 502, 503) and attempt < 2:
                        await asyncio.sleep(0.6 * (2**attempt))
                        continue
                    resp.raise_for_status()
                    data = resp.json()
                    return str(data["choices"][0]["message"]["content"]).strip()

                if provider == "gemini":
                    key = (api_key_override or settings.gemini_api_key).strip()
                    if not key:
                        raise RuntimeError("Missing API key for provider `gemini`.")
                    url = (
                        f"https://generativelanguage.googleapis.com/v1beta/models/"
                        f"{model_name}:generateContent?key={key}"
                    )
                    contents = [
                        {
                            "role": "user" if m["role"] == "user" else "model",
                            "parts": [{"text": m["content"]}],
                        }
                        for m in messages
                    ]
                    payload = {
                        "systemInstruction": {"parts": [{"text": system_prompt}]},
                        "contents": contents,
                        "generationConfig": {
                            "temperature": temperature,
                            "maxOutputTokens": max_tokens,
                        },
                    }
                    resp = await client.post(url, json=payload)
                    if resp.status_code in (429, 500, 502, 503) and attempt < 2:
                        await asyncio.sleep(0.6 * (2**attempt))
                        continue
                    resp.raise_for_status()
                    data = resp.json()
                    return str(
                        data["candidates"][0]["content"]["parts"][0]["text"]
                    ).strip()

                if provider == "ollama":
                    base = (ollama_url_override or settings.ollama_base_url).rstrip("/")
                    payload = {
                        "model": model_name,
                        "stream": False,
                        "messages": [{"role": "system", "content": system_prompt}, *messages],
                        "options": {"temperature": temperature},
                    }
                    resp = await client.post(f"{base}/api/chat", json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                    return str(data["message"]["content"]).strip()

        except Exception as exc:
            if attempt == 2:
                log.warning("Provider `%s` failed (%s); falling back to deterministic engine.", provider, exc)
                raise
            await asyncio.sleep(0.5 * (2**attempt))

    raise RuntimeError("Exhausted LLM retries.")


def strip_em_dashes(text: str) -> str:
    """Enforce zero em/en dashes across all generated or synthesized copy."""
    return text.replace("\u2014", ": ").replace("\u2013", "-").replace("  ", " ")


def synthesize_deterministic(
    *,
    route: str,
    question: str,
    history: list[dict[str, str]],
    hits: list[dict[str, Any]],
    problem_context: dict[str, Any] | None,
    ast_report: dict[str, Any] | None,
    last_execution: dict[str, Any] | None,
    study_plan: dict[str, Any] | None,
) -> str:
    """Synthesize grounded responses from RRF chunks, AST inspection, and SM-2 state without an API key."""
    if route == "memory_recall":
        prior_assistant = [m["content"] for m in reversed(history) if m.get("role") == "assistant"]
        prior_user = [m["content"] for m in reversed(history) if m.get("role") == "user"]
        if not prior_assistant:
            return "No earlier assistant response exists in this thread yet. Ask an algorithm question or run a test case to begin."
        latest = prior_assistant[0]
        summary_lines = [line.strip() for line in latest.splitlines() if line.strip()][:4]
        prev_q = prior_user[1] if len(prior_user) > 1 else (prior_user[0] if prior_user else "")
        header = f"In the previous turn (`{prev_q[:70]}`), we covered:\n\n" if prev_q else "From our earlier turn:\n\n"
        return strip_em_dashes(header + "\n".join(summary_lines))

    if route == "study_architect" and study_plan:
        recs = study_plan.get("recommendations", [])
        readiness = study_plan.get("readiness_score", 0.0)
        domain_count = len(study_plan.get("nodes", [])) or 16
        lines = [
            f"Current curriculum readiness is **{readiness:.1f}%** across the {domain_count}-domain prerequisite graph.",
            "",
            "### Priority Practice Queue",
        ]
        for idx, rec in enumerate(recs[:4], start=1):
            lines.append(
                f"{idx}. **{rec['topic_title']}** (`{rec['mastery_score']:.0f}%` mastery): "
                f"Solve `{rec['recommended_problem_slug']}`. {rec['reason']}"
            )
        if hits:
            top_hit = hits[0]
            snippet = _select_best_sentences(question, top_hit["content"], limit=2)
            if snippet:
                lines.extend(["", "### Pattern Grounding", f"{snippet} [1]"])
        return strip_em_dashes("\n".join(lines))

    if route in ("socratic_coach", "code_review"):
        sections: list[str] = []
        if problem_context:
            title = problem_context["title"]
            opt_t = problem_context["optimal_time"]
            opt_s = problem_context["optimal_space"]
            sections.append(
                f"### Target Bounds for {title}\n"
                f"Target complexity is `{opt_t}` time and `{opt_s}` auxiliary space. "
                f"Core invariant: {problem_context['invariant_note']}"
            )

        if ast_report and ast_report.get("syntax_valid"):
            est_t = ast_report.get("estimated_time_complexity", "O(1)")
            est_s = ast_report.get("estimated_space_complexity", "O(1)")
            depth = ast_report.get("max_loop_depth", 0)
            obs = ast_report.get("observations", [])
            ast_lines = [
                "### Static AST Inspection",
                f"- Estimated runtime: `{est_t}` | Estimated space: `{est_s}` | Max loop nesting: `{depth}`",
            ]
            for note in obs:
                ast_lines.append(f"- {note}")
            sections.append("\n".join(ast_lines))
        elif ast_report and not ast_report.get("syntax_valid"):
            sections.append(f"### Syntax Check\nFix `{ast_report.get('error_message')}` before running test cases.")

        if last_execution and last_execution.get("total_count", 0) > 0:
            passed = last_execution.get("passed_count", 0)
            total = last_execution.get("total_count", 0)
            status = last_execution.get("status", "")
            sections.append(
                f"### Latest Sandbox Run\nStatus: `{status}` (`{passed}/{total}` cases passed in `{last_execution.get('runtime_ms', 0)} ms`)."
            )

        if problem_context and problem_context.get("hints"):
            assistant_turns = sum(1 for m in history if m.get("role") == "assistant")
            hint_idx = min(assistant_turns, len(problem_context["hints"]) - 1)
            sections.append(
                f"### Next Socratic Step (Tier {hint_idx + 1})\n{problem_context['hints'][hint_idx]}"
            )

        if hits:
            excerpt = _select_best_sentences(question, hits[0]["content"], limit=2)
            if excerpt:
                sections.append(f"### Reference Principle\n{excerpt} [1]")

        if sections:
            return strip_em_dashes("\n\n".join(sections))

    # Out-of-domain check for concept_rag: require real lexical or strong semantic overlap
    if not hits:
        return "That topic is outside the camelCase algorithm and systems reference corpus. Ask about data structures, asymptotic bounds, graph/DP invariants, or an active studio problem."

    max_bm25 = max(float(h.get("bm25_score", 0.0)) for h in hits)
    max_dense = max(float(h.get("dense_score", 0.0)) for h in hits)
    q_tokens = set(tokenize_technical(question))
    matched_q_tokens: set[str] = set()
    for h in hits[:2]:
        matched_q_tokens |= (q_tokens & set(tokenize_technical(h["content"])))

    coverage = len(matched_q_tokens) / max(1, len(q_tokens))
    is_low_coverage = len(q_tokens) >= 4 and coverage < 0.25 and max_bm25 < 4.5
    if (max_bm25 <= 0.01 and max_dense < 0.25) or len(matched_q_tokens) == 0 or is_low_coverage:
        return "That question is outside the camelCase algorithm and interview engineering corpus. Ask about data structures, complexity bounds, graph or dynamic programming invariants, or your active code."

    # Extractive multi-chunk synthesis with exact [1], [2] citations
    blocks: list[str] = []
    code_snippet: str | None = None

    for hit in hits[:3]:
        c_idx = hit["citation_index"]
        raw = hit["content"]
        # Extract fenced code template if query asks for template/code/implementation/example
        fence_match = re.search(r"```python\n(.*?)```", raw, re.DOTALL)
        if fence_match and code_snippet is None and any(
            kw in question.lower()
            for kw in ("template", "code", "implement", "example", "python", "write")
        ):
            code_snippet = f"```python\n{fence_match.group(1).strip()}\n```\nSource: *{hit['topic']} ({hit['section_title']})* [{c_idx}]"

        picked = _select_best_sentences(question, raw, limit=2)
        if picked:
            blocks.append(f"- **{hit['topic']} ({hit['section_title']})**: {picked} [{c_idx}]")

    if not blocks:
        first_clean = _strip_header_and_fences(hits[0]["content"])
        blocks.append(f"{first_clean[:360].strip()} [1]")

    out = "\n".join(blocks)
    if code_snippet:
        out = f"{out}\n\n{code_snippet}"
    return strip_em_dashes(out)


def _strip_header_and_fences(text: str) -> str:
    no_hdr = re.sub(r"^\[.*?\]\s*\n?", "", text.strip())
    no_code = re.sub(r"```.*?```", "", no_hdr, flags=re.DOTALL)
    return no_code.strip()


def _select_best_sentences(query: str, chunk_text: str, limit: int = 2) -> str:
    cleaned = _strip_header_and_fences(chunk_text)
    if not cleaned:
        return ""
    raw_lines = [
        seg.strip().lstrip("- ").strip()
        for seg in re.split(r"(?<=[.!?])\s+|\n+", cleaned)
        if len(seg.strip()) > 18
    ]
    if not raw_lines:
        return cleaned[:260]

    q_terms = set(tokenize_technical(query))
    scored: list[tuple[int, int, str]] = []
    for idx, sent in enumerate(raw_lines):
        s_terms = set(tokenize_technical(sent))
        overlap = len(q_terms & s_terms)
        # Prefer early invariant definitions on ties
        scored.append((overlap, -idx, sent))

    scored.sort(reverse=True)
    chosen_with_pos = sorted(
        [( -neg_idx, sent) for _, neg_idx, sent in scored[:limit]],
        key=lambda item: item[0],
    )
    rendered: list[str] = []
    for _, s in chosen_with_pos:
        if not s.endswith((".", "!", "?", "`", ":")):
            s = f"{s}."
        rendered.append(s)
    return " ".join(rendered)
