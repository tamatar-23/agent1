# camelCase System Architecture

## 1. Architectural Overview

`camelCase` separates user interaction, asynchronous API routing, stateful agent execution, isolated code verification, and relational/vector persistence into distinct modules across a two-package monorepo (`backend/` and `frontend/`).

```mermaid
flowchart TB
    subgraph Web["React 19 + TypeScript Client"]
        RouteHome["/ Editorial Product Page"]
        RouteStudio["/studio Single-Screen IDE"]
        CmdK["Cmd+K Command Palette"]
        SlideDrawers["Curriculum & Trace Slide-Over Drawers"]
    end

    subgraph FastAPI["FastAPI Async Service"]
        AuthAPI["/api/auth/* (Guest UUID + PBKDF2/JWT)"]
        SandboxAPI["/api/sandbox/* (AST + Child Runner)"]
        ChatAPI["/api/chat/stream (SSE) & /turn"]
        RagAPI["/api/rag/search & /ingest"]
        MasteryAPI["/api/mastery"]
        EvalAPI["/api/eval/run"]
    end

    subgraph Pipeline["Core Engines"]
        Graph["9-Node LangGraph StateGraph"]
        Retriever["Hybrid Retriever: pgvector + Okapi BM25 + RRF + MMR"]
        Runner["POSIX Resource-Capped Subprocess Python Runner"]
        SM2["13-Node Prerequisite DAG + SM-2 Scheduler"]
    end

    subgraph Persistence["SQLAlchemy 2.0 Async + Alembic"]
        PG[("PostgreSQL 16 + pgvector (HNSW Index)")]
        SQLite[("SQLite WAL Async Fallback")]
    end

    RouteHome --> RouteStudio
    RouteStudio --> CmdK
    CmdK --> SlideDrawers
    RouteStudio --> AuthAPI
    RouteStudio --> SandboxAPI
    RouteStudio --> ChatAPI
    SlideDrawers --> RagAPI
    SlideDrawers --> MasteryAPI
    SlideDrawers --> EvalAPI

    ChatAPI --> Graph
    SandboxAPI --> Runner
    RagAPI --> Retriever
    MasteryAPI --> SM2
    EvalAPI --> Graph

    Graph --> Retriever
    Graph --> Runner
    Graph --> SM2
    AuthAPI --> PG
    Graph --> PG
    Runner --> PG
    SM2 --> PG
    Retriever --> PG
    PG -.-> SQLite
```

## 2. Database & Dialect Strategy

The persistence layer uses **SQLAlchemy 2.0 Async (`AsyncSession`)** and **Alembic** migrations across eight normalized tables:
- `users`: Optional registered accounts (`id`, `email`, `display_name`, `password_hash`).
- `workspaces`: Instant anonymous studio state (`guest_token_hash` hashed via SHA-256) that seamlessly attaches to `users.id` when claimed via `POST /api/auth/register`.
- `knowledge_chunks`: Indexed technical guide chunks storing `embedding` via a custom `EmbeddingVector(128)` `TypeDecorator`.
- `chat_sessions`, `chat_messages`, `agent_traces`: Full multi-turn conversation history, inline citations, per-node millisecond spans, and retrieval diagnostics.
- `code_submissions`: Every sample run and full test-suite submission alongside static AST findings.
- `topic_mastery`: Per-topic SM-2 `easiness_factor`, `interval_days`, `repetitions`, `mastery_score`, and `next_review_at`.

On **PostgreSQL 16**, `EmbeddingVector(128)` compiles to native `pgvector` `VECTOR(128)` indexed with an HNSW cosine index (`USING hnsw (embedding vector_cosine_ops)`), executing `<=>` cosine distance directly inside SQL. When no PostgreSQL daemon is reachable (such as zero-container local evaluation or unit test suites), `DatabaseManager` automatically initializes `sqlite+aiosqlite` in `WAL` mode and delegates dense scoring to L2-normalized `numpy` matrix inner products.

## 3. Hybrid Retrieval Formulation

Pure dense vector search frequently under-ranks exact symbolic tokens (`O(n log k)`, `0-1 BFS`, `popleft()`), whereas pure lexical BM25 misses conceptual paraphrases. `camelCase` combines both:

1. **Code-Fence-Safe Chunking**: Splits the 24 Markdown guides along `##` and `###` headings while never severing fenced Python blocks, prepending `[Topic > Section]` breadcrumbs.
2. **Okapi BM25 ($k_1 = 1.5, b = 0.75$)**: Custom technical tokenizer preserving asymptotic complexity expressions alongside stem-free identifier tokens.
3. **Dense Embeddings**: Subword (`char_wb` 3-5 grams) + word (1-2 grams) TF-IDF projected via `TruncatedSVD` into L2-normalized 128-dimensional semantic vectors.
4. **Reciprocal Rank Fusion (RRF)**:

$$\text{RRF}(d) = w_{\text{dense}} \frac{1}{60 + r_{\text{dense}}(d)} + (1 - w_{\text{dense}}) \frac{1}{60 + r_{\text{bm25}}(d)}$$

5. **Maximal Marginal Relevance (MMR, $\lambda = 0.78$)**: Re-orders top RRF candidates to penalize near-duplicate sections and maximize coverage across invariants, templates, and failure modes.

## 4. Sandbox Security & Static AST Complexity Model

Candidate submissions pass two independent stages:
1. **Static AST Gate (`ast_analyzer.py`)**: Parses source into a Python AST before spawning any process. Rejects dangerous modules (`os`, `sys`, `subprocess`, `socket`, `pathlib`, `http`, `ctypes`), dangerous builtins (`open`, `eval`, `exec`, `__import__`), and dunder attribute traversal (`__class__`, `__subclasses__`). Extracts maximum loop nesting depth, direct recursion, `@cache`/`@lru_cache` memoization, sorting/heap calls, and estimates asymptotic time and space bounds.
2. **Isolated Subprocess Runner (`executor.py`)**: Launches `python3 -I -B` inside an ephemeral temporary directory with a scrubbed environment, restricted `__builtins__`, POSIX `RLIMIT_CPU` and `RLIMIT_FSIZE` limits, and an async 2.5-second wall-clock timeout that terminates infinite loops cleanly. Built-in adapters construct real `ListNode` and `TreeNode` structures from JSON specs and validate custom comparators (such as arbitrary valid topological orderings).

## 5. Nine-Node Streaming LangGraph Pipeline

Every `/api/chat/stream` request executes a compiled `StateGraph`:
1. `load_context`: Fetches rolling session messages, active problem metadata, and live SM-2 curriculum state.
2. `intent_router`: Classifies queries into `concept_rag`, `socratic_coach`, `code_review`, `study_architect`, or `memory_recall`.
3. `query_rewriter`: Resolves conversational pronouns from prior turns and splits `X vs Y` comparison prompts into distinct sub-queries.
4. `code_inspector`: Runs static AST complexity analysis on the active editor buffer.
5. `study_planner`: Queries the 13-node Prerequisite Skill DAG for overdue SM-2 reviews and lowest-tier bottlenecks.
6. `hybrid_retriever`: Executes sub-queries against `pgvector` + BM25 + RRF + MMR.
7. `synthesizer`: Generates cited responses via configured LLM (`Groq`, `OpenAI`, `Gemini`, `Ollama`) or the deterministic RRF/AST local synthesizer.
8. `hallucination_guard`: Audits `[1]..[k]` citation bounds and sentence-level claim overlap against retrieved evidence, triggering self-correction retries when below `0.75`.
9. `persist_turn`: Commits messages, citations, and node latency spans to PostgreSQL/SQLite.
