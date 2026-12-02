# camelCase

![Python](https://img.shields.io/badge/Python-3.11+-111317?style=flat-square&logo=python&logoColor=EFECE6)
![FastAPI](https://img.shields.io/badge/FastAPI-Async_SSE-111317?style=flat-square&logo=fastapi&logoColor=5E9E79)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL_16-pgvector-111317?style=flat-square&logo=postgresql&logoColor=C87D55)
![React](https://img.shields.io/badge/React_19-TypeScript-111317?style=flat-square&logo=react&logoColor=EFECE6)
![Tests](https://img.shields.io/badge/Pytest-127_Passed-111317?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-111317?style=flat-square)

**camelCase** is a full-stack technical interview studio and hybrid retrieval engine. Candidates write and verify Python solutions against 48 hidden test suites across all 47 core interview patterns inside an isolated runner, inspect static AST complexity bounds, track mastery across a 16-domain prerequisite DAG using SM-2 spaced repetition, and query a 30-guide algorithm corpus indexed with PostgreSQL `pgvector` and Okapi BM25.

![camelCase Landing Page](docs/assets/landing_hero.png)

## Product Surfaces

- **Editorial Overview (`/`)**: Minimalist three-screen product overview set in `Satoshi`, `Instrument Serif Italic`, and `Inter` with an interactive preview frame (`0 FAIL, 0 WARN` under `tasteskill` copy lint).
- **Beginner Python-to-DSA Academy (`/learn`)**: Interactive 4-track, 14-lesson Python curriculum teaching variables, guard clauses, how functions return values (early exits, booleans, lists, and tuple packing/unpacking), core standard library modules (`collections.Counter`, `defaultdict`, `deque`, `heapq`, `bisect`, `functools.cache`), and `ListNode`/`TreeNode` pointer classes with animated flowing cubic-Bezier execution graphs and runnable Monaco micro-drills.
- **Single-Screen Studio (`/studio`)**: Zero-tab three-pane IDE combining problem specifications, a custom-themed Monaco Python editor with live test/AST verification, and a flat marginal Socratic & reference thread.
- **Navbar Readiness Completion Pie Chart & OAuth 2.0**: Segmented SVG circular readiness indicator in the shared top bar opening a NeetCode-inspired Easy / Medium / Hard + Python Foundations (`X/14`) popover, paired with `PBKDF2-HMAC-SHA256` + `HS256` JWT and GitHub / Google OAuth 2.0 authentication.
- **Command Palette (`Cmd+K` / `Ctrl+K`) & Shortcuts**: Keyboard-driven navigation across all 48 pattern-tagged problems (`P01..P50`), `/learn` academy lessons, test execution triggers (`Ctrl+Enter` / `Ctrl+Shift+Enter`), instant global surface theme switching via **`Ctrl+Alt+T`** or the header icon (`Matte Carbon` / `Warm Paper`), LLM gateway settings, and slide-over engineering drawers.

| Beginner Python Academy (`/learn`) | Navbar Readiness Completion Popover |
| :---: | :---: |
| ![Python Academy](docs/assets/learn_python_academy.png) | ![Readiness Pie Popover](docs/assets/readiness_pie_popover.png) |

| Single-Screen Studio (`/studio`) | 9-Node LangGraph Trace Drawer |
| :---: | :---: |
| ![Studio IDE](docs/assets/studio_ide.png) | ![LangGraph Trace](docs/assets/trace_graph.png) |

| `pgvector` + Okapi BM25 Rank Fusion | 13-Topic Prerequisite Curriculum DAG |
| :---: | :---: |
| ![Hybrid RRF Comparison](docs/assets/hybrid_rrf.png) | ![Prerequisite Curriculum](docs/assets/curriculum_dag.png) |

## Architecture

```mermaid
flowchart LR
    subgraph Client["React 19 + TypeScript + Tailwind v4"]
        Home["/ Editorial Overview"]
        IDE["/studio Single-Screen IDE"]
        Palette["Cmd+K Command Palette"]
        Drawers["Curriculum & Trace Drawers"]
    end

    subgraph API["FastAPI Async Service (REST + SSE)"]
        Auth["/api/auth (Guest UUID + PBKDF2/JWT)"]
        Sandbox["/api/sandbox (AST + Runner)"]
        Stream["/api/chat/stream (SSE)"]
        Search["/api/rag/search & /ingest"]
        Mastery["/api/mastery (SM-2 DAG)"]
    end

    subgraph Core["Execution & Retrieval Engines"]
        Graph["9-Node StateGraph Pipeline"]
        Hybrid["pgvector Cosine + Okapi BM25 + RRF + MMR"]
        Runner["POSIX Resource-Limited Subprocess"]
    end

    subgraph Data["SQLAlchemy 2.0 Async + Alembic"]
        PG[("PostgreSQL 16 + pgvector (HNSW)")]
        Fallback[("Automatic aiosqlite WAL Fallback")]
    end

    Home --> IDE
    IDE --> Palette
    Palette --> Drawers
    IDE --> Auth
    IDE --> Sandbox
    IDE --> Stream
    Drawers --> Search
    Drawers --> Mastery

    Stream --> Graph
    Sandbox --> Runner
    Search --> Hybrid
    Graph --> Hybrid
    Graph --> Runner

    Auth --> PG
    Hybrid --> PG
    Graph --> PG
    Runner --> PG
    Mastery --> PG
    PG -.-> Fallback
```

Detailed design notes, RAG math, threshold values, and our reusable CSS design system live in:
- [docs/PROJECT_FLOW.md](docs/PROJECT_FLOW.md): Practical end-to-end flow, definitions, threshold dictionary, and 20 recruiter Q&As.
- [docs/DESIGN_SYSTEM.md](docs/DESIGN_SYSTEM.md): Standalone `Matte Carbon` & `Warm Paper` design language and copy-paste CSS starter template.
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): System topology, database schema, and sandbox threat boundaries.

## Key Engineering Decisions

### 1. Hybrid Retrieval (`pgvector` + Okapi BM25 + RRF + MMR)
Dense embeddings capture paraphrased conceptual questions, whereas lexical BM25 preserves exact complexity expressions (`O(n log k)`, `O(2^n)`, `0-1 BFS`) and stdlib identifiers (`popleft`, `bisect_left`). `camelCase` chunks 24 Markdown guides without splitting fenced code blocks, computes both rankings, fuses them via Reciprocal Rank Fusion ($k = 60$), and applies Maximal Marginal Relevance ($\lambda = 0.78$) to diversify top-4 grounding chunks:

$$\text{RRF}(d) = w_{\text{dense}} \frac{1}{60 + r_{\text{dense}}(d)} + (1 - w_{\text{dense}}) \frac{1}{60 + r_{\text{bm25}}(d)}$$

### 2. Two-Stage Python Sandbox & Static AST Complexity Estimator
Before spawning any process, `ast_analyzer.py` parses candidate code into a Python AST to reject dangerous imports (`os`, `sys`, `subprocess`, `socket`, `pathlib`, `ctypes`), dangerous builtins (`open`, `eval`, `exec`, `__import__`), and dunder traversal (`__class__`, `__bases__`), while computing loop nesting depth, direct recursion, `@cache` memoization, and heuristic Big-O time/space bounds. Validated code executes inside `python3 -I -B` under POSIX `RLIMIT_CPU` and `RLIMIT_FSIZE` caps with a 2.5s async timeout and native `ListNode`, `TreeNode`, and topological-order comparators.

### 3. PostgreSQL 16 + `pgvector` with Zero-Friction Guest Workspaces
Persistence runs on **SQLAlchemy 2.0 Async** and **Alembic** migrations (`0001_initial_schema.py`), creating an HNSW cosine index (`vector_cosine_ops`) on `knowledge_chunks.embedding` when connected to PostgreSQL. Visitors enter `/studio` immediately with a SHA-256 hashed guest workspace token; registering via `POST /api/auth/register` (`PBKDF2-HMAC-SHA256`, 600,000 iterations + `HS256` JWT) attaches the guest workspace in place so zero submissions or SM-2 history are lost. When no PostgreSQL daemon is running locally, `DatabaseManager` falls back automatically to `sqlite+aiosqlite` (`WAL` mode).

### 4. Multi-Provider LLM Gateway + Honest Zero-Key Synthesizer
Supports `Groq` (`llama-3.3-70b-versatile`), `OpenAI` (`gpt-4o-mini`), `Google Gemini` (`gemini-2.5-flash`), and local `Ollama` via per-request headers or `.env`, backed by a deterministic RRF + AST synthesizer when running with zero API keys.

## Evaluation Benchmark (25 Multi-Turn & Adversarial Cases)

Run the standalone benchmark with threshold assertions:

```bash
cd backend && ../.venv/bin/python -m app.eval.suite --assert-thresholds
```

| Metric | Result | Gate Threshold |
| :--- | :--- | :--- |
| **Overall Pass Rate** | **24 / 25 (96.0%)** | `>= 92.0%` |
| **Intent Route Accuracy** | **100.0%** | `>= 95.0%` |
| **Retrieval HitRate@3** | **100.0%** | `>= 90.0%` |
| **Mean Reciprocal Rank (MRR)** | **0.907** | `>= 0.800` |
| **NDCG@3** | **0.905** | `>= 0.800` |
| **Average Claim Groundedness** | **0.958** | `>= 0.850` |
| **Local Pipeline Latency (P50 / P95)** | **16.4 ms / 20.0 ms** | `< 250 ms` |

*Failure-mode transparency*: Case `c25` (an adversarial equity options prompt containing `"stock"` and `"short-term"`) partially overlaps lexical tokens in `06_monotonic_stacks_deques.md` (*Stock Span*), scoring just above the `0.25` query-coverage refusal gate rather than using hardcoded keyword blocklists.

## Quickstart

### Option 1: Podman or Docker Compose (PostgreSQL 16 + `pgvector`)

```bash
cp .env.example .env
podman compose -f compose.yml up --build
# or: docker compose -f compose.yml up --build
```

Open `http://127.0.0.1:8000` (`/` product page and `/studio` IDE).

### Option 2: Local Development (Works with or without a Postgres daemon)

```bash
# 1. Install Python (.venv) and frontend dependencies
make setup

# 2. (Optional) Start PostgreSQL 16 + pgvector container and run Alembic migrations
make db-up && make migrate

# 3. Start FastAPI (:8000) and Vite (:5173)
make dev-api
make dev-web
```

### Verification Commands

```bash
# Run Ruff linter + TypeScript strict typecheck
make lint

# Run all 74 backend unit, sandbox security, mastery, and API tests
make test

# Run 25-case multi-turn & retrieval evaluation gate
make eval
```

## Repository Structure

```text
.
├── backend/
│   ├── alembic/                  # Async Alembic environment & 0001_initial_schema (pgvector HNSW)
│   ├── app/
│   │   ├── agent/                # 9-node StateGraph, SSE streamer, multi-provider LLM gateway
│   │   ├── api/                  # FastAPI routers (auth, problems, sandbox, mastery, rag, chat, eval)
│   │   ├── auth/                 # PBKDF2-HMAC-SHA256 hashing, HS256 JWT, guest workspace resolver
│   │   ├── db/                   # SQLAlchemy 2.0 async ORM models & dialect-probing session manager
│   │   ├── eval/                 # HitRate@k, MRR, NDCG@k metrics & 25-case benchmark runner
│   │   ├── mastery/              # 13-node prerequisite Skill DAG & SM-2 spaced repetition engine
│   │   ├── rag/                  # Fence-safe Markdown chunker, Okapi BM25, SVD embedder, RRF+MMR, 24 guides
│   │   ├── sandbox/              # Python AST security/complexity gate, subprocess runner, 16 problems
│   │   └── main.py               # FastAPI lifespan, health endpoint, and static SPA mount
│   ├── tests/                    # 74 hermetic pytest tests
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── components/           # Wordmark, CommandPalette, CurriculumDrawer, TraceDrawer, CitedMarkdown
│   │   ├── lib/                  # Typed REST + SSE client & data contracts
│   │   ├── pages/                # LandingPage (/) and StudioPage (/studio)
│   │   └── styles/               # Matte Carbon & Warm Paper CSS custom properties
│   ├── package.json
│   └── vite.config.ts
├── docs/
│   ├── ARCHITECTURE.md           # Deep-dive system design, equations, and security boundaries
│   ├── DESIGN_SYSTEM.md          # Standalone Carbon/Paper CSS template & typography rules
│   ├── PROJECT_FLOW.md           # End-to-end flow, threshold reference & 20 recruiter Q&As
│   └── assets/                   # Captured product screenshots
├── .github/workflows/ci.yml      # Automated CI with PostgreSQL pgvector service container
├── compose.yml                   # Podman / Docker multi-container definition
├── Dockerfile                    # Multi-stage Node 22 -> Python 3.12 production image
└── Makefile
```
