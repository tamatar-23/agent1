"""
capstone_streamlit.py — DSA Study Agent Interactive UI

Run: python -m streamlit run capstone_streamlit.py
"""

import uuid
from datetime import datetime

import streamlit as st

from agent import (
    DOMAIN_DESCRIPTION,
    DOMAIN_NAME,
    KB_TOPICS,
    build_agent_components,
    get_mermaid_diagram,
)

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title=DOMAIN_NAME,
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Custom CSS
# ---------------------------------------------------------------------------

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

/* Font application — targeted selectors, not wildcard */
.stApp, .stMarkdown, .stButton > button, .stTextInput > div > div > input,
div[data-testid="stMetricValue"], div[data-testid="stMetricLabel"],
div[data-testid="stSidebar"], .stTabs, .stChatMessage,
div[data-testid="stChatInput"] textarea, .stCaption, h1, h2, h3, h4, p {
    font-family: 'Plus Jakarta Sans', sans-serif !important;
}

/* Source chips */
.source-chip {
    display: inline-block;
    background: rgba(99, 102, 241, 0.12);
    color: #818cf8;
    border: 1px solid rgba(99, 102, 241, 0.3);
    border-radius: 20px;
    padding: 2px 10px;
    font-size: 0.72rem;
    font-weight: 500;
    margin: 2px 3px;
    letter-spacing: 0.02em;
}

/* Faithfulness badge */
.faith-badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 20px;
    font-size: 0.72rem;
    font-weight: 600;
    margin-left: 6px;
}
.faith-high  { background: rgba(34,197,94,0.15);  color: #4ade80; border: 1px solid rgba(34,197,94,0.35); }
.faith-mid   { background: rgba(234,179,8,0.15);  color: #facc15; border: 1px solid rgba(234,179,8,0.35); }
.faith-low   { background: rgba(239,68,68,0.15);  color: #f87171; border: 1px solid rgba(239,68,68,0.35); }

/* Route pill */
.route-pill {
    display: inline-block;
    background: rgba(148,163,184,0.1);
    color: #94a3b8;
    border: 1px solid rgba(148,163,184,0.2);
    border-radius: 20px;
    padding: 2px 9px;
    font-size: 0.70rem;
    font-weight: 500;
    margin-left: 6px;
}

/* Sidebar topic list */
.topic-item {
    font-size: 0.82rem;
    color: #94a3b8;
    padding: 3px 0;
}
.topic-item.covered {
    color: #4ade80;
    font-weight: 500;
}

/* Coverage progress */
.coverage-bar {
    background: rgba(148, 163, 184, 0.1);
    border-radius: 6px;
    height: 6px;
    margin: 6px 0 12px 0;
    overflow: hidden;
}
.coverage-fill {
    background: linear-gradient(90deg, #818cf8, #4ade80);
    height: 100%;
    border-radius: 6px;
    transition: width 0.4s ease;
}

/* Suggestion chips */
.suggestion-row {
    display: flex; gap: 8px; flex-wrap: wrap; margin: 12px 0;
}

/* Fix overlapping status and input */
div[data-testid="stStatusWidget"] {
    margin-bottom: 1.5rem;
    margin-top: 0.5rem;
}

/* Premium, Theme-Aware, Non-Rounded Chat Messages */
[data-testid="stChatMessage"], 
.stChatMessage {
    background-color: var(--secondary-background-color) !important;
    border: 1px solid var(--secondary-background-color) !important;
    border-radius: 0 !important;
    padding: 1.5rem !important;
    margin-bottom: 1rem !important;
    box-shadow: none !important;
}

/* Square avatars for premium brutalist look */
[data-testid="stChatMessage"] .st-emotion-cache-1c7y2kd,
[data-testid="stChatMessage"] img,
[data-testid="stChatMessage"] svg,
[data-testid="stChatMessage"] [data-testid="chatAvatarIcon-user"],
[data-testid="stChatMessage"] [data-testid="chatAvatarIcon-assistant"] {
    border-radius: 0 !important;
}

/* Fix chatbox positioning and shape */
.stApp div[data-testid="stChatInput"] {
    position: fixed !important;
    bottom: 0 !important;
    left: 300px !important;  /* Account for sidebar width */
    right: 0 !important;
    background: var(--background-color) !important;
    padding: 1rem !important;
    border-top: 1px solid var(--secondary-background-color) !important;
    outline: none !important;
    z-index: 999 !important;
}

/* Clean Chat Input theme overrides */
[data-testid="stChatInputContainer"] {
    background-color: var(--secondary-background-color) !important;
    border: 1px solid var(--secondary-background-color) !important;
    border-radius: 0 !important;
}

[data-testid="stChatInput"] * {
    border-radius: 0 !important; /* Make sure inner inputs dont round */
}

/* Ensure inner wrappers match background */
[data-testid="stChatInputContainer"] > div,
[data-testid="stChatInputContainer"] [data-baseweb="base-input"] {
    background-color: transparent !important;
    border: none !important;
}

/* Ensure textarea itself doesn't have broken height - REMOVE arbitrary paddings */
[data-testid="stChatInput"] textarea {
    background-color: transparent !important;
    color: var(--text-color) !important;
    /* Do NOT override padding or border, let Streamlit handle height! */
}
[data-testid="stChatInput"] textarea:focus {
    box-shadow: none !important;
    border: none !important;
}

/* Send Button overrides - Theme aware */
[data-testid="stChatInput"] button {
    background-color: transparent !important;
    border: none !important;
    box-shadow: none !important;
}

[data-testid="stChatInput"] button svg {
    fill: var(--primary-color) !important;
}

[data-testid="stChatInput"] button:hover svg {
    opacity: 0.7 !important;
}

/* Add padding to main content to avoid overlap with fixed chat */
.stChatContainer {
    padding-bottom: 100px !important;
}
</style>
""",
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Mermaid renderer
# ---------------------------------------------------------------------------

def render_mermaid(code: str):
    """Render Mermaid DSL using Streamlit's native markdown."""
    # Debug: print the mermaid code to see what we're getting
    print(f"DEBUG: Mermaid code received: {code[:200]}...")
    
    if not code or "unavailable" in code.lower():
        st.error("Mermaid diagram is unavailable or empty")
        return
    
    # Render using native markdown for a premium, reliable display
    st.markdown(f"```mermaid\n{code}\n```")


# ---------------------------------------------------------------------------
# Agent loader (cached across reruns)
# ---------------------------------------------------------------------------

@st.cache_resource(show_spinner=False)
def load_agent():
    return build_agent_components()


# ---------------------------------------------------------------------------
# Session state initialisation
# ---------------------------------------------------------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []
if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())[:8]
if "last_faithfulness" not in st.session_state:
    st.session_state.last_faithfulness = None
if "prev_faithfulness" not in st.session_state:
    st.session_state.prev_faithfulness = None
if "agent_loaded" not in st.session_state:
    st.session_state.agent_loaded = False
if "topics_covered" not in st.session_state:
    st.session_state.topics_covered = set()
if "pending_query" not in st.session_state:
    st.session_state.pending_query = None

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

with st.sidebar:
    st.markdown("## DSA Study Agent")
    st.caption(DOMAIN_DESCRIPTION)
    st.divider()

    # Faithfulness metric with delta from previous query
    current_faith = st.session_state.last_faithfulness
    prev_faith = st.session_state.prev_faithfulness
    delta = None
    if current_faith is not None and prev_faith is not None:
        delta = round(current_faith - prev_faith, 2)

    st.metric(
        label="Last Faithfulness Score",
        value=f"{current_faith:.2f}" if current_faith is not None else "--",
        delta=f"{delta:+.2f}" if delta is not None else None,
        help="How well the last answer was grounded in the knowledge base (0.0-1.0).",
    )

    st.divider()

    # Action buttons moved to top
    if st.button("New Conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.thread_id = str(uuid.uuid4())[:8]
        st.session_state.last_faithfulness = None
        st.session_state.prev_faithfulness = None
        st.session_state.topics_covered = set()
        st.session_state.pending_query = None
        st.rerun()

    # Conversation export
    if st.session_state.messages:
        md_lines = [f"# DSA Study Agent - Chat Export\n"]
        md_lines.append(f"Session: {st.session_state.thread_id}\n")
        md_lines.append(f"Exported: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n---\n")
        for msg in st.session_state.messages:
            role = "User" if msg["role"] == "user" else "Agent"
            md_lines.append(f"\n**{role}:**\n{msg['content']}\n")
            if msg["role"] == "assistant" and "_meta" in msg:
                meta = msg["_meta"]
                md_lines.append(
                    f"\n> Sources: {', '.join(meta.get('sources', []))} | "
                    f"Faithfulness: {meta.get('faithfulness', 0):.2f} | "
                    f"Route: {meta.get('route', '?')}\n"
                )
        export_md = "\n".join(md_lines)
        st.download_button(
            label="Download Chat",
            data=export_md,
            file_name=f"dsa_chat_{st.session_state.thread_id}.md",
            mime="text/markdown",
            use_container_width=True,
        )

    st.divider()

    # Topic coverage tracker - compact version
    covered = st.session_state.topics_covered
    coverage_count = len(covered)
    total_topics = len(KB_TOPICS)
    pct = int(100 * coverage_count / total_topics) if total_topics else 0

    st.markdown(f"**Topic Coverage** ({coverage_count}/{total_topics})")
    st.markdown(
        f'<div class="coverage-bar"><div class="coverage-fill" style="width:{pct}%"></div></div>',
        unsafe_allow_html=True,
    )
    
    # Show only covered topics to reduce height
    covered_topics = [topic for topic in KB_TOPICS if topic in covered]
    if covered_topics:
        for topic in covered_topics[:5]:  # Limit to 5 topics
            st.markdown(f'<div class="topic-item covered">+ {topic}</div>', unsafe_allow_html=True)
        if len(covered_topics) > 5:
            st.markdown(f'<div class="topic-item">... and {len(covered_topics) - 5} more</div>', unsafe_allow_html=True)
    
    st.divider()
    st.markdown(f"**Session:** `{st.session_state.thread_id}`")

# ---------------------------------------------------------------------------
# Main tabs
# ---------------------------------------------------------------------------

tab_chat, tab_arch = st.tabs(["Chat", "Architecture"])

# ---- Architecture tab (renders once, cached) ----------------------------

with tab_arch:
    st.markdown("### Agent Graph")
    st.markdown(
        "The graph below is exported directly from the compiled **LangGraph** state "
        "machine. Each node is a distinct processing step; conditional edges implement "
        "intelligent routing and the self-reflection retry loop."
    )
    
    try:
        with st.spinner("Loading agent graph..."):
            _app, _, _, _ = load_agent()
            print("DEBUG: Agent loaded successfully")
            
            mermaid_src = get_mermaid_diagram(_app)
            print(f"DEBUG: Mermaid diagram source length: {len(mermaid_src)}")
            
            if mermaid_src and len(mermaid_src) > 50:
                render_mermaid(mermaid_src)
            else:
                st.error("Failed to generate Mermaid diagram - empty source")
                st.code("Mermaid source was empty or too short")
                
    except Exception as e:
        st.error(f"Error loading agent graph: {str(e)}")
        st.code(f"Full error details: {repr(e)}")
        
        # Try to show a simple fallback diagram
        fallback_diagram = """
        graph TD
            A[User Question] --> B[memory]
            B --> C[router]
            C --> D[retrieve]
            C --> E[tool]
            C --> F[skip]
            D --> G[answer]
            E --> G
            F --> G
            G --> H[eval]
            H --> I[save]
            H --> G
        """
        render_mermaid(fallback_diagram)

    st.divider()
    st.markdown("#### Node Responsibilities")
    node_table = {
        "memory": "Appends query to the rolling 6-turn conversation window",
        "router": "Classifies query as `retrieve` / `tool` / `memory_only` (keyword-first, LLM fallback)",
        "retrieve": "Embeds query with SentenceTransformers; fetches top-3 ChromaDB chunks",
        "skip": "No-op for memory-only queries; clears retrieval state",
        "tool": "Keyword-maps topic + difficulty; emits a tiered 4-step study plan",
        "answer": "Generates final answer from context; uses compact system prompt to save tokens",
        "eval": "Scores faithfulness (0-1) via LLM or local overlap heuristic",
        "save": "Commits assistant answer back to conversation history",
    }
    rows = "\n".join(f"| `{k}` | {v} |" for k, v in node_table.items())
    st.markdown(f"| Node | Role |\n|------|------|\n{rows}")

# ---- Chat tab -----------------------------------------------------------

with tab_chat:
    st.markdown(f"# {DOMAIN_NAME}")
    st.caption(DOMAIN_DESCRIPTION)

    # Load agent with a nice status block
    if not st.session_state.agent_loaded:
        with st.status("Initialising agent...", expanded=False) as status:
            status.write("Loading embedding model...")
            try:
                agent_app, _embedder, collection, _llm = load_agent()
                st.session_state.agent_loaded = True
                status.write(f"Knowledge base ready -- {collection.count()} documents")
                status.update(label="Agent ready", state="complete", expanded=False)
            except Exception as exc:
                status.update(label="Failed to load agent", state="error")
                st.error(f"Error: {exc}")
                st.stop()
    else:
        agent_app, _embedder, collection, _llm = load_agent()

    # Render conversation history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])
            # Re-render metadata chips for assistant messages
            if msg["role"] == "assistant" and "_meta" in msg:
                meta = msg["_meta"]
                chips_html = ""
                for src in meta.get("sources", []):
                    chips_html += f'<span class="source-chip">{src}</span>'
                faith = meta.get("faithfulness", 0.0)
                faith_cls = "faith-high" if faith >= 0.8 else ("faith-mid" if faith >= 0.6 else "faith-low")
                route = meta.get("route", "")
                chips_html += f'<span class="faith-badge {faith_cls}">faith: {faith:.2f}</span>'
                chips_html += f'<span class="route-pill">{route}</span>'
                st.markdown(chips_html, unsafe_allow_html=True)

    # Query suggestion chips (only when conversation is empty)
    if not st.session_state.messages and st.session_state.pending_query is None:
        st.markdown("**Try one of these:**")
        suggestions = [
            "Sliding window technique?",
            "BFS vs DFS when to use?",
            "DP study plan",
            "Dummy nodes benefits?",
        ]
        cols = st.columns(4)
        for i, suggestion in enumerate(suggestions):
            if cols[i % 4].button(suggestion, key=f"suggest_{i}", use_container_width=True):
                st.session_state.pending_query = suggestion
                st.rerun()

    # Determine the prompt source (chat input or suggestion click)
    prompt = st.chat_input("Ask your DSA question...")
    if st.session_state.pending_query:
        prompt = st.session_state.pending_query
        st.session_state.pending_query = None

    if prompt:
        with st.chat_message("user"):
            st.write(prompt)
        st.session_state.messages.append({"role": "user", "content": prompt})

        with st.chat_message("assistant"):
            with st.status("Thinking...", expanded=True) as run_status:
                run_status.write("Routing query...")
                result = agent_app.invoke(
                    {"question": prompt},
                    config={"configurable": {"thread_id": st.session_state.thread_id}},
                )
                route = result.get("route", "retrieve")
                run_status.write(f"Route: **{route}**")

                if route == "retrieve":
                    run_status.write("Retrieving from knowledge base...")
                elif route == "tool":
                    run_status.write("Running study planner tool...")

                run_status.write("Generating answer...")
                answer = result.get("answer", "Sorry, I could not generate an answer.")
                faith = result.get("faithfulness", 0.0)
                sources = result.get("sources", [])
                run_status.write(f"Evaluating faithfulness -> **{faith:.2f}**")
                run_status.update(label="Done", state="complete", expanded=False)

            st.write(answer)

            # Source chips + faithfulness badge + route pill
            chips_html = ""
            for src in sources:
                chips_html += f'<span class="source-chip">{src}</span>'
            faith_cls = "faith-high" if faith >= 0.8 else ("faith-mid" if faith >= 0.6 else "faith-low")
            chips_html += f'<span class="faith-badge {faith_cls}">faith: {faith:.2f}</span>'
            chips_html += f'<span class="route-pill">{route}</span>'
            if chips_html:
                st.markdown(chips_html, unsafe_allow_html=True)

        # Update faithfulness metric history
        st.session_state.prev_faithfulness = st.session_state.last_faithfulness
        st.session_state.last_faithfulness = faith

        # Update topic coverage
        for src in sources:
            st.session_state.topics_covered.add(src)

        # Save to session with metadata for re-render
        meta = {"sources": sources, "faithfulness": faith, "route": route}
        st.session_state.messages.append(
            {"role": "assistant", "content": answer, "_meta": meta}
        )
        st.rerun()
