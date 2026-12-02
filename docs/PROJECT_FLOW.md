# camelCase: End-to-End Project Flow, RAG Deep Dive & Interview Handbook

This handbook explains how **camelCase** works from top to bottom in plain, practical engineering terms: what every file does, what happens millisecond-by-millisecond when you interact with the app, what every algorithm and library means, **why** each was chosen over alternatives, **every threshold number** in the codebase, and **how to answer tough recruiter and Staff-Engineer interview questions** about this project.

---

## 1. Directory & File-by-File Map

Think of the repository as two cleanly separated layers (`frontend/` and `backend/`) connected over HTTP REST and **Server-Sent Events (SSE)**.

```text
camelCase/
├── backend/
│   ├── alembic/
│   │   ├── env.py                          # Connects Alembic migrations to SQLAlchemy AsyncEngine
│   │   └── versions/0001_initial_schema.py # Creates 8 tables + pgvector extension + HNSW cosine index
│   ├── app/
│   │   ├── config.py                       # Pydantic Settings (.env loader, LLM defaults, safety caps)
│   │   ├── main.py                         # FastAPI startup lifespan, /api/health, SPA static serving
│   │   ├── db/
│   │   │   ├── models.py                   # 8 SQLAlchemy 2.0 ORM tables + EmbeddingVector(128) type
│   │   │   └── session.py                  # Probes PostgreSQL :5432 first; falls back to SQLite WAL
│   │   ├── auth/
│   │   │   ├── security.py                 # PBKDF2-HMAC-SHA256 passwords, HS256 JWTs, guest UUIDs
│   │   │   └── oauth.py                    # GitHub & Google OAuth 2.0 code exchange + HMAC CSRF state
│   │   ├── learn/
│   │   │   ├── curriculum.py               # 4-track, 14-lesson beginner Python-to-DSA curriculum
│   │   │   └── lessons_{a,b,c}.py          # Prose, Bezier execution flow steps & runnable micro-drills
│   │   ├── rag/
│   │   │   ├── corpus/01..30_*.md          # 30 authored Markdown algorithm & pattern reference guides
│   │   │   ├── chunker.py                  # Splits Markdown along ##/### headings without cutting code
│   │   │   ├── bm25.py                     # Technical tokenizer (keeps O(n log k)) + Okapi BM25 scorer
│   │   │   ├── embeddings.py               # Word + 4-char n-gram TF-IDF + numpy SVD 128-dim vectors
│   │   │   └── hybrid_retriever.py         # pgvector/numpy cosine + BM25 + RRF fusion + MMR reranking
│   │   ├── sandbox/
│   │   │   ├── ast_analyzer.py             # Parses Python AST: blocks os/eval & estimates Big-O bounds
│   │   │   ├── executor.py                 # Spawns isolated python3 -I -B child process with RLIMITs
│   │   │   ├── problem_bank.py             # Core ProblemSpec + 16 foundational problems
│   │   │   └── problem_bank_patterns_*.py  # 32 additional problems (48 total across 47 slide patterns)
│   │   ├── mastery/
│   │   │   ├── skill_dag.py                # 16-domain Prerequisite Directed Acyclic Graph (DAG)
│   │   │   └── spaced_rep.py               # SuperMemo-2 (SM-2) interval math & study queue ranker
│   │   ├── agent/
│   │   │   ├── state.py                    # Typed AgentState dictionary passed across all 9 nodes
│   │   │   ├── state_graph_compat.py       # Uses upstream LangGraph on <3.15; native async shim on 3.15+
│   │   │   ├── llm_gateway.py              # Async HTTP client (Groq/OpenAI/Gemini/Ollama) + Local engine
│   │   │   └── graph.py                    # 9-node pipeline, groundedness verifier, and SSE generator
│   │   ├── eval/
│   │   │   ├── metrics.py                  # HitRate@k, MRR, NDCG@k, and latency percentile functions
│   │   │   └── suite.py                    # 25-case multi-turn & adversarial benchmark runner
│   │   └── api/
│   │       └── routes_*.py                 # Thin FastAPI HTTP controllers delegating to core engines
│   └── tests/                              # Pytest unit, sandbox security, RAG math, and API tests
└── frontend/
    └── src/
        ├── App.tsx                         # Router (/, /learn, /studio), OAuth hash capture & Ctrl+Alt+T
        ├── pages/
        │   ├── LandingPage.tsx             # 3-screen editorial overview with live preview frame
        │   ├── LearnPage.tsx               # 14-lesson Python academy with flowing graphs & micro-drills
        │   └── StudioPage.tsx              # Zero-tab 3-pane IDE (Problem | Monaco + Console | Thread)
        ├── components/
        │   ├── FlowingLessonDiagram.tsx    # Cubic-Bezier 14-lesson flow map & step-by-step memory stepper
        │   ├── ReadinessPieMenu.tsx        # Navbar SVG completion pie ring + Easy/Med/Hard popover
        │   ├── CommandPalette.tsx          # Cmd+K fuzzy switcher across 48 problems & actions
        │   ├── CurriculumDrawer.tsx        # Slide-over 16-domain SVG DAG + SM-2 schedule
        │   ├── TraceDrawer.tsx             # Slide-over 9-node SVG trace + RRF rank comparison + evals
        │   ├── CitedMarkdown.tsx           # Turns [1], [2] outside code spans into clickable links
        │   ├── ThemeIconButton.tsx         # Minimalist Sun/Moon icon button
        │   └── AccountModal.tsx            # Guest-to-JWT account claiming & LLM API key selector
        └── lib/
            ├── api.ts                      # Fetch wrappers + ReadableStream SSE frame parser
            └── types.ts                    # Strict TypeScript interfaces matching FastAPI JSON
```

---

## 2. Step-by-Step Live Execution Flows

### Flow A: Server Startup (`backend/app/main.py`)
1. Uvicorn triggers the `lifespan()` async context manager.
2. `db_manager.initialize()` checks if `DATABASE_URL` is set. If not, it probes `127.0.0.1:5432` with a `1.2s` timeout for a local Podman/Docker PostgreSQL container.
   - **If PostgreSQL is running**: Enables `CREATE EXTENSION IF NOT EXISTS vector`, creates the 8 tables, and builds an **HNSW cosine index** on `knowledge_chunks.embedding`.
   - **If PostgreSQL is not running**: Automatically creates `camelcase.db` via `sqlite+aiosqlite` in `WAL` (Write-Ahead Logging) mode so local dev works with zero setup.
3. `hybrid_retriever.bootstrap(db)` reads all **30 Markdown files** in `app/rag/corpus/`, splits them into ~115 code-fence-safe chunks, computes 128-dimensional SVD embeddings, writes them to `knowledge_chunks`, and builds the in-memory Okapi BM25 inverted statistics.

### Flow B: Opening `/studio` & Submitting Code

```mermaid
sequenceDiagram
    participant UI as StudioPage (React + Monaco)
    participant API as FastAPI (/api/sandbox)
    participant AST as ast_analyzer.py
    participant Sub as Isolated Child Process (python3 -I -B)
    participant DB as PostgreSQL / SQLite

    UI->>API: POST /api/auth/session (X-Workspace-Token)
    API->>DB: Lookup or mint SHA-256 hashed guest Workspace
    API-->>UI: workspace_id + active_problem_slug
    Note over UI,API: User edits code (450ms debounce)
    UI->>API: POST /api/sandbox/ast
    API->>AST: Parse AST, count loop depth & recursion
    API-->>UI: Live "est: O(n) time · O(n) space"
    Note over UI,API: User clicks "Submit code" (Ctrl+Shift+Enter)
    UI->>API: POST /api/sandbox/submit
    API->>AST: Verify syntax + block os/sys/open/eval/__class__
    API->>Sub: Spawn python3 -I -B in temp dir (2.5s timeout, RLIMIT_CPU=3s)
    Sub-->>API: JSON per-case outputs, stdout, runtime_ms
    API->>DB: Insert CodeSubmission + update SM-2 TopicMastery
    API-->>UI: status="accepted", 6/6 passed, next_review_in=1d
```

### Flow C: Asking a Question in the Socratic & RAG Thread (9-Node Pipeline)

```mermaid
sequenceDiagram
    participant UI as StudioPage (SSE Reader)
    participant API as POST /api/chat/stream
    participant G as 9-Node StateGraph
    participant RAG as HybridRetriever (pgvector + BM25)
    participant DB as PostgreSQL / SQLite

    UI->>API: POST /api/chat/stream (question, problem_slug, code, last_execution)
    API-->>UI: event: session (session_id)
    API->>G: astream(initial_state)
    G->>DB: 1. load_context (last 8 messages + SM-2 snapshot)
    G-->>UI: event: node_complete (load_context, 2.1ms)
    G->>G: 2. intent_router -> concept_rag | socratic_coach | code_review | study_architect | memory_recall
    G-->>UI: event: node_complete (intent_router)
    G->>G: 3/4/5. query_rewriter OR code_inspector OR study_planner
    G->>RAG: 6. hybrid_retriever (Dense + BM25 -> RRF -> MMR top 4 chunks)
    G-->>UI: event: node_complete (hybrid_retriever, 3.2ms)
    G->>G: 7. synthesizer (LLM provider or deterministic RRF/AST engine)
    G-->>UI: event: token (progressive word chunks with [1], [2] citations)
    G->>G: 8. hallucination_guard (checks citation bounds & claim overlap >= 0.75)
    G->>DB: 9. persist_turn (saves ChatMessage + AgentTrace spans)
    API-->>UI: event: complete (trace, citations, groundedness, retrieval_diagnostics)
```

---

## 3. Definitions: What Was Used & Why It Was Chosen

### Retrieval & AI Concepts

1. **RAG (Retrieval-Augmented Generation)**
   - **Definition**: Fetching relevant ground-truth passages from an external index at query time and injecting them into the synthesis prompt so answers cite verifiable text instead of relying on model memory.
   - **Why used**: Eliminates fabricated complexity claims and allows every claim in `/studio` to link to an inspectable `[1]` Markdown section.

2. **Code-Fence-Safe Semantic Chunking (`chunker.py`)**
   - **Definition**: Splitting documents along structural Markdown headers (`##`, `###`) and paragraph breaks while tracking ``` state so fenced Python blocks are never sliced mid-function.
   - **Why used**: Fixed-character chunkers (such as splitting blindly every 500 characters) cut code templates in half, destroying both embedding quality and retrieved code examples.

3. **Okapi BM25 (`bm25.py`)**
   - **Definition**: A probabilistic lexical ranking formula based on term frequency (with diminishing returns controlled by $k_1$) and inverse document frequency (normalized by document length $b$).
   - **Why used**: Pure vector embeddings often blur exact technical symbols (`O(n log k)` vs `O(n log n)`, `pop(0)` vs `popleft()`, `0-1 BFS`). Our custom tokenizer (`_COMPLEXITY_RE`) keeps asymptotic expressions intact as single tokens so BM25 nails exact symbol lookups.

4. **Sublinear TF-IDF + Truncated SVD Embeddings (`embeddings.py`)**
   - **Definition**: Extracting word unigrams, word bigrams, and character 4-grams weighted by $(1 + \ln(\text{tf})) \cdot \text{idf}$, then projecting the high-dimensional sparse matrix down to `128` orthogonal latent dimensions via Singular Value Decomposition ($X = U \Sigma V^T$) using `numpy.linalg.svd`, followed by L2 unit-norm scaling.
   - **Why used**: Gives fast (`< 5ms`), deterministic semantic similarity (character 4-grams connect `"memorize"`, `"memoized"`, `"memoization"` without a stemmer, and SVD co-occurrence connects `"priority queue"` with `"min-heap"`) while avoiding a 3 GB PyTorch/CUDA download or `onnxruntime` C++ wheel breakages on Python 3.15.

5. **`pgvector` + HNSW Index (`models.py`, `0001_initial_schema.py`)**
   - **Definition**: PostgreSQL's native vector extension storing `VECTOR(128)` columns right beside relational tables, indexed via **Hierarchical Navigable Small World (HNSW)** multi-layer proximity graphs for approximate nearest-neighbor cosine search (`<=>`) in $O(\log N)$ time.
   - **Why used**: Keeps users, workspaces, submissions, chat traces, and vectors inside **one ACID database** (transactional backups, foreign keys, Alembic migrations) instead of operating a separate vector microservice.

6. **Reciprocal Rank Fusion / RRF (`hybrid_retriever.py`)**
   - **Definition**: Merging two ranked lists using only item positions rather than raw scores:
     $$\text{RRF}(d) = w_{\text{dense}} \frac{1}{k + r_{\text{dense}}(d)} + (1 - w_{\text{dense}}) \frac{1}{k + r_{\text{bm25}}(d)}$$
   - **Why used**: Cosine similarity lives in $[-1, 1]$ while BM25 scores are unbounded $[0, \infty)$ and vary wildly with query length. Linearly adding raw scores requires fragile min-max normalization; RRF is scale-invariant and calibration-free.

7. **Maximal Marginal Relevance / MMR (`hybrid_retriever.py`)**
   - **Definition**: Iteratively picking the next chunk that maximizes $\lambda \cdot \text{Relevance}(d) - (1 - \lambda) \cdot \max_{s \in \text{Selected}} \cos(d, s)$.
   - **Why used**: Without MMR, top-4 chunks often come from the same section and repeat the same sentence. MMR ensures chunk `[1]` gives the core invariant, `[2]` gives the Python template, and `[3]` covers failure modes.

8. **StateGraph / LangGraph (`graph.py`, `state_graph_compat.py`)**
   - **Definition**: Modeling an AI workflow as an explicit state machine with typed shared state (`AgentState`), pure async node functions, conditional routing edges, and bounded cycles.
   - **Why used**: Linear prompt chains cannot loop back when `hallucination_guard` detects unsupported claims, nor can they cleanly emit node-by-node latency spans over SSE.

### Backend, Security & Systems Concepts

9. **Server-Sent Events / SSE (`routes_chat.py`)**
   - **Definition**: Unidirectional HTTP streaming (`text/event-stream`) pushing framed events (`event: node_complete`, `event: token`, `event: complete`) over a single HTTP connection.
   - **Why used over WebSockets**: Chat generation is request-response streaming (client sends 1 JSON prompt, server streams N events). SSE works over standard HTTP/1.1 & HTTP/2 proxies, needs zero stateful socket handshakes, and parses cleanly via `fetch` `ReadableStream`.

10. **Two-Stage AST + Subprocess Sandbox (`ast_analyzer.py`, `executor.py`)**
    - **Definition**: Pre-validating syntax and imports via Python's `ast` module in `< 1ms`, then spawning `python3 -I` (isolated mode: ignores `PYTHONPATH` and user site-packages) in a temporary folder with scrubbed `env`, restricted `__builtins__`, POSIX `resource.setrlimit`, and `asyncio.wait_for` timeout.
    - **Why used**: Running user code inside the FastAPI process via `exec()` lets an infinite `while True:` freeze the event loop or `import os` read server secrets. Child-process isolation ensures a `SIGKILL` cleanly reclaims CPU and memory on timeouts.

11. **SM-2 Spaced Repetition (`spaced_rep.py`)**
    - **Definition**: The SuperMemo-2 scheduling equations updating an item's `easiness_factor` ($EF \ge 1.3$) and `interval_days` ($1 \to 4 \to \text{round}(I \cdot EF)$) from a recall quality grade $q \in \{0..5\}$.
    - **Why used**: Replaces static 4-bullet study templates with mathematically scheduled review intervals persisted per user workspace.

12. **PBKDF2-HMAC-SHA256 vs SHA-256 (`security.py`)**
    - **Definition**: Passwords use salted 600,000-iteration `PBKDF2-HMAC-SHA256` (intentionally slow to defeat GPU brute-forcing, verified via constant-time `hmac.compare_digest`), whereas high-entropy 192-bit random guest tokens (`secrets.token_urlsafe(24)`) use fast `SHA-256` before DB storage so database read leaks never expose raw bearer tokens.

---

## 4. Complete Threshold & Hyperparameter Reference

Recruiters and senior ML/backend engineers love asking *"Why did you pick 0.75 or 60 instead of another number?"* Every constant in `camelCase` is listed below:

| Parameter | Value | Location | Why This Exact Value (Tradeoff Analysis) |
| :--- | :--- | :--- | :--- |
| **`max_chars` (Chunker)** | `1050` chars | `rag/chunker.py` | ~180 to 220 words: large enough to keep a complete section invariant or 20-line Python template intact in 1 chunk, small enough that 4 chunks fit under ~1,000 prompt tokens. |
| **BM25 `k1`** | `1.5` | `rag/bm25.py` | Controls term-frequency saturation. At `k1 = 1.5` (classic Robertson/TREC standard), a term appearing 3 times scores ~1.8x a single occurrence rather than 3x, preventing long repetitive chunks from dominating. |
| **BM25 `b`** | `0.75` | `rag/bm25.py` | Controls document-length normalization (`0` = ignore length, `1` = full length penalty). `0.75` penalizes verbose chunks slightly without punishing chunks that contain a 15-line code block. |
| **Embedding `dim`** | `128` | `config.py` | Captures >92% of singular-value variance across our technical corpus while keeping `pgvector` HNSW index memory tiny (`512 bytes` per chunk) and dot products sub-millisecond. |
| **`max_vocab`** | `8000` | `rag/embeddings.py` | Caps word 1-2 grams + character 4-grams so SVD factorization runs in `< 40ms` on startup while retaining rare technical terms. |
| **`rrf_k`** | `60` | `rag/hybrid_retriever.py` | Standard Cormack et al. (SIGIR 2009) smoothing constant. Dampens outlier #1 spikes when one retriever misfires while strongly rewarding consensus top-3 hits (`1/61` + `1/61` beats a lone #1 `1/61` + `1/150`). |
| **`dense_weight`** | `0.50` | `rag/hybrid_retriever.py` | Equal 50/50 weighting between semantic `pgvector` rank and lexical Okapi BM25 rank (user-adjustable in `/api/rag/search`). |
| **`mmr_lambda`** | `0.78` | `rag/hybrid_retriever.py` | Weights `78%` query relevance vs `22%` novelty penalty. Below `0.60`, MMR starts pulling off-topic sections just to be diverse; above `0.90`, redundant chunks slip back in. |
| **`top_k` (Agent RAG)** | `4` chunks | `agent/graph.py` | Sweet spot for precision vs context noise: covers Invariant + Template + Complexity + Failure Modes without diluting attention. |
| **`groundedness_threshold`** | `0.75` | `config.py` | Requires at least 75% of substantive answer sentences (plus valid `[1..k]` citation indices) to be entailed by retrieved evidence before skipping self-critique retry. |
| **`max_critique_retries`** | `2` | `config.py` | Caps LLM self-reflection loops at 2 retries (3 total attempts max) so a hard query never causes unbounded token spend or >10s latency. |
| **Sentence `overlap_ratio`** | `0.38` | `agent/graph.py` | A paraphrased technical sentence typically shares ~40% to 65% of its non-stopword content tokens with its source chunk; `0.38` tolerates natural phrasing while flagging hallucinated claims (`< 0.20`). |
| **OOD `coverage` & `max_bm25`** | `< 0.25` & `< 4.5` | `agent/llm_gateway.py` | On queries with `>= 4` content words, if fewer than 25% of query terms exist in top chunks AND peak BM25 is weak (`< 4.5`), the deterministic engine declines out-of-domain prompts mathematically without hardcoded topic blacklists. |
| **`sandbox_timeout_seconds`** | `2.5s` | `config.py` | Generous enough for 6 test cases in Python subprocess startup (~35ms overhead) while killing infinite `while True:` loops swiftly in the UI. |
| **`RLIMIT_CPU` / `RLIMIT_AS`** | `3s` / `512 MB` | `sandbox/executor.py` | Kernel-enforced backstop preventing CPU spin bombs or `10**9`-element list memory exhaustion on the host. |
| **`PBKDF2_ITERATIONS`** | `600,000` | `auth/security.py` | Matches current OWASP Password Storage Cheat Sheet recommendation for `PBKDF2-HMAC-SHA256`. |
| **SM-2 `EF_min` & Pass `q`** | `1.3` & `q >= 3` | `mastery/spaced_rep.py` | Standard Wozniak SM-2 floor: `q < 3` (failed submission) resets `interval_days = 1` and `repetitions = 0`, while `EF >= 1.3` prevents "ease hell" lockups. |

---

## 5. Evaluation Metrics Defined (`backend/app/eval/metrics.py`)

- **HitRate@3**: Did at least 1 expected reference guide appear in the top 3 retrieved chunks? (`1.0` or `0.0`, averaged across queries).
- **MRR (Mean Reciprocal Rank)**: Average of $\frac{1}{\text{rank of first relevant doc}}$. Rank #1 = `1.0`, Rank #2 = `0.5`, Rank #3 = `0.333`. Measures how close to the very top the right guide sits.
- **NDCG@3 (Normalized Discounted Cumulative Gain)**: Rewards placing *all* relevant guides high in the list using logarithmic discount $\frac{1}{\log_2(\text{rank} + 1)}$ divided by the ideal ordering (`IDCG`).
- **P50 / P95 Latency**: `P50` is median turnaround; `P95` is tail latency (95% of requests finish faster than this). Reporting `P95` instead of mean latency shows production systems awareness.

---

## 6. Recruiter & Senior Engineer Q&A Prep (20 Likely Questions)

1. **"Give me the 60-second pitch of camelCase."**
   > "camelCase is a full-stack technical interview studio combining an isolated Python verification sandbox, static AST complexity analysis, SM-2 spaced repetition across a 16-domain prerequisite DAG, and a 9-node streaming state machine grounded in 30 algorithm guides via PostgreSQL `pgvector` and Okapi BM25 hybrid search."

2. **"Why did you build hybrid search instead of just calling `pgvector` cosine similarity?"**
   > "Algorithm queries mix natural language paraphrases with exact symbolic tokens like `O(n log k)`, `0-1 BFS`, or `deque.popleft()`. Dense vectors smooth over punctuation and symbols, whereas BM25 with a symbol-preserving tokenizer matches exact notation. Fusing both ranks with Reciprocal Rank Fusion (`k = 60`) and MMR (`lambda = 0.78`) gave `100%` HitRate@3 and `0.907` MRR."

3. **"Why Reciprocal Rank Fusion instead of weighted linear combination of BM25 and cosine scores?"**
   > "Cosine scores are bounded in `[-1, 1]` while BM25 is unbounded and depends on query length. Linear score fusion requires per-query score normalization that breaks on 1-word vs 12-word queries. RRF operates purely on rank positions `1 / (60 + rank)`, so it needs zero score calibration."

4. **"Why did you use PostgreSQL + `pgvector` with an `aiosqlite` fallback?"**
   > "In production and CI (`compose.yml` and GitHub Actions), PostgreSQL 16 + `pgvector` gives ACID relational storage for users, submissions, and SM-2 intervals right alongside HNSW-indexed vector embeddings in one database. Adding a SQLAlchemy `TypeDecorator` (`EmbeddingVector`) that adapts to `aiosqlite` means contributors or evaluators without a container daemon running can still clone and run `pytest` or `uvicorn` in seconds."

5. **"How does your code execution sandbox prevent a user from reading `/etc/passwd` or crashing the API server?"**
   > "Defense in depth across two layers: first, `ast_analyzer.py` parses the candidate AST in memory without executing anything and rejects forbidden imports (`os`, `sys`, `subprocess`, `socket`, `pathlib`, `ctypes`), builtins (`open`, `eval`, `exec`, `__import__`), and dunder attribute chains (`__class__`, `__subclasses__`). Second, valid code spawns in a separate `python3 -I -B` child process inside an ephemeral temp directory with scrubbed env vars, restricted `__builtins__`, POSIX `RLIMIT_CPU` / `RLIMIT_FSIZE` caps, and a 2.5s async timeout that sends `SIGKILL` on infinite loops."

6. **"If you deployed this sandbox for 50,000 untrusted public users, what would you harden next?"**
   > "Subprocess + AST + `RLIMIT` is great for single-node defense, but Python object introspection and C-extension bugs mean AST blacklists are not a kernel boundary. In multi-tenant production, I would move the runner worker pool behind a Redis/SQS queue executing inside rootless `gVisor` (`runsc`) or `Firecracker` microVMs with `seccomp-bpf` syscall filters, read-only rootfs, and network namespace `none`."

7. **"How does your static Big-O estimator work, and what are its limits?"**
   > "It walks the Python `ast` to extract maximum nested `For`/`While`/comprehension depth, direct recursive call multiplicity, `@cache`/`@lru_cache` decorators, sorting/heap calls, and `// 2` halving idioms, while recognizing amortized patterns like two-pointer `while` loops (`left += 1` / `stack.pop()`). Because exact asymptotic complexity is undecidable in general (Rice's theorem), it reports structural estimates honestly alongside empirical test runtimes."

8. **"Walk me through how OOP problems like `LRUCache` and `Serialize Binary Tree` execute."**
   > "The sandbox supports adapter modes per problem. For `class_design`, the child harness instantiates `cls(*args[0])` and replays method calls `getattr(obj, op)(*op_args)` returning the output trace. For `tree_codec`, it builds a `TreeNode` tree, calls `Codec().serialize(root)`, asserts the wire format is a `str`, reconstructs via `Codec().deserialize(data)`, and compares the level-order tree structure."

9. **"Why did you use Server-Sent Events (SSE) instead of WebSockets for the AI thread?"**
   > "Each coaching turn is a unidirectional stream triggered by one client prompt. SSE runs over standard HTTP, works seamlessly with auth headers (`Authorization`, `X-Workspace-Token`) via `fetch` + `ReadableStream`, requires no sticky WebSocket connection state on idle tabs, and lets us interleave `node_complete` telemetry frames with `token` deltas."

10. **"How does your `hallucination_guard` node work?"**
    > "It runs two deterministic checks: first, every `[i]` citation tag in the generated answer must map to a real retrieved chunk `1..k`. Second, it strips code fences, splits prose into claim sentences, and measures content-token overlap against retrieved chunks, active problem invariants, AST output, and the curriculum snapshot. When using an LLM and groundedness falls below `0.75`, a conditional edge routes back to `synthesizer` (up to 2 retries) with the list of unsupported sentences."

11. **"In your README benchmark, 24/25 cases pass (96%). Why didn't you make it 25/25?"**
    > "Because we refused to use hardcoded keyword blacklists! Case `c25` asks about short-term stock options trading, and the token `'stock'` legitimately collides with *Stock Span* inside our monotonic-stack guide (`06_monotonic_stacks_deques.md`). Keeping an honest 96% benchmark and documenting the lexical collision is far more informative than gaming the test with `if 'stock' in query`."

12. **"How does guest-to-JWT workspace claiming work without losing user data?"**
    > "On first visit, `POST /api/auth/session` mints a 24-byte cryptographic guest token, stores only its `SHA-256` hash on a new `workspaces` row (`user_id = NULL`), and returns the raw token to `localStorage`. All submissions and SM-2 rows reference `workspace_id`. If the user later registers via `POST /api/auth/register`, the endpoint sends both the registration payload and `X-Workspace-Token`, allowing the backend to set `workspace.user_id = new_user.id` in one transaction and return an `HS256` JWT."

13. **"Why did you implement TF-IDF + SVD in `numpy` instead of `sentence-transformers`?"**
    > "`sentence-transformers` pulls ~2.5 GB of PyTorch/CUDA wheels and `onnxruntime` lacked prebuilt Python 3.15 wheels. Our corpus is a focused technical domain (~115 chunks), where word 1-2 grams + character 4-grams projected via `numpy.linalg.svd` achieve `100%` HitRate@3 in `< 4ms` query time with a 15 MB dependency footprint, while keeping the embedding interface pluggable for remote API embeddings."

14. **"How do you prevent `[0]` inside Python code like `[[0] * cols]` from turning into a broken citation link in Markdown?"**
    > "In `CitedMarkdown.tsx`, `linkifyCitationsOutsideCode()` splits the Markdown string on fenced code blocks and inline backtick spans first, and only runs the citation regex `(?<![a-zA-Z0-9_\[])\[([1-9]\d*)\](?![(\]])` on even-indexed prose segments."

15. **"Why did you register the `Ctrl+Alt+T` keyboard listener in the DOM capture phase (`true`)?"**
    > "Monaco Editor intercepts and stops propagation on many bubbling `keydown` events when focused. Attaching the listener on `window` with `capture: true` catches `Ctrl+Alt+T` during the top-down capture phase before Monaco consumes it, so theme switching works from anywhere."

16. **"How does SM-2 decide what problem to recommend next?"**
    > "`build_curriculum_snapshot()` evaluates all 16 DAG nodes: it prioritizes `review_due` topics (`next_review_at <= now`) first, followed by unlocked (`prerequisites >= 40%` mastery) lowest-tier topics sorted ascending by `mastery_score`, picking the first unsolved problem in that domain."

17. **"Why code-split `/studio` with `React.lazy`?"**
    > "The `/` editorial landing page needs zero Monaco Editor dependencies. Lazy-loading `StudioPage` keeps the `/` entry JS bundle lightweight (`~88 kB` gzipped) and loads the Monaco loader chunk (`~67 kB` gzipped) only when entering `/studio`."

18. **"How are database migrations managed across environments?"**
    > "Alembic (`backend/alembic/env.py`) uses SQLAlchemy's `async_engine_from_config`. Revision `0001_initial_schema.py` inspects `bind.dialect.name`: on PostgreSQL it enables `vector` and creates the `hnsw` index; on SQLite it creates the exact same relational tables with JSON-serialized vectors."

19. **"How did you test multi-turn conversation memory properly?"**
    > "In the legacy script, every benchmark question generated a fresh `thread_id`, silently bypassing memory. Our 25-case suite (`eval/suite.py`) assigns `shared_thread_key` pairs (`c19 -> c20` and `c21 -> c22`) that pass the real persisted `session_id` into Turn 2 and assert the recall answer references Turn 1's output."

20. **"If retrieval latency grew with 500,000 documents, what would change?"**
    > "Dense search already scales logarithmically via PostgreSQL's `pgvector` HNSW index. The in-memory Python `OkapiBM25Index` linear scan would become the bottleneck at 500k chunks, so I would move BM25 to PostgreSQL `tsvector` GIN indexes (`pg_search` / ParadeDB BM25) or an inverted posting-list index with WAND/Block-Max pruning."
