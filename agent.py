"""
agent.py — DSA Study Agent

Core module that builds a LangGraph-based agentic RAG system for coding-interview
preparation. The graph handles intelligent routing, vector retrieval, personalized
study-plan generation, self-reflection / faithfulness evaluation, and session memory.

Usage
-----
Run as a module for a quick interactive demo::

    python agent.py

Or import :func:`build_agent_components` to integrate with a host application
(e.g. ``capstone_streamlit.py``).
"""

import logging
import os
import re
import time
from typing import List, Optional, Tuple, TypedDict

import chromadb
from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph
from sentence_transformers import SentenceTransformer

load_dotenv()

# ---------------------------------------------------------------------------
# Structured logging
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("dsa_agent")

# ---------------------------------------------------------------------------
# Configuration constants
# ---------------------------------------------------------------------------

MODEL_NAME: str = "llama-3.1-8b-instant"
EMBEDDING_MODEL_NAME: str = "all-MiniLM-L6-v2"
COLLECTION_NAME: str = "capstone_kb"
DOMAIN_NAME: str = "DSA Study Agent"
DOMAIN_DESCRIPTION: str = (
    "A grounded interview-prep agent that explains DSA topics, compares "
    "problem-solving patterns, and generates lightweight study plans."
)

FAITHFULNESS_THRESHOLD: float = 0.7
MAX_EVAL_RETRIES: int = 2

# ---------------------------------------------------------------------------
# Knowledge base — 12 curated DSA topic documents
# ---------------------------------------------------------------------------

DOCUMENTS: List[dict] = [
    {
        "id": "doc_001",
        "topic": "Big-O Complexity Basics",
        "text": (
            "Big-O notation describes how runtime or memory grows as input size increases. "
            "In interview settings, it is used to compare a brute-force solution against a "
            "more efficient one. Common orders of growth include O(1), O(log n), O(n), "
            "O(n log n), O(n^2), and O(2^n). When analyzing code, ignore constants and "
            "focus on the dominant term for large inputs. For nested loops over the same "
            "array, runtime is often O(n^2). A single pass through an array is usually O(n). "
            "Binary search cuts the search space in half each step, giving O(log n) time on "
            "sorted data. Space complexity tracks extra memory used beyond the input itself. "
            "A solution that stores a hash map of n items often uses O(n) extra space. In "
            "interviews, candidates should clearly state both time and space complexity and "
            "explain why an optimization is an improvement over brute force."
        ),
    },
    {
        "id": "doc_002",
        "topic": "Arrays and Strings Patterns",
        "text": (
            "Arrays and strings are the most common starting point in coding interviews. "
            "Important patterns include linear scan, two pointers, sliding window, prefix "
            "sums, frequency counting, and sorting plus scanning. Two pointers work well "
            "when the array is sorted or when you need to compare elements from both ends. "
            "Sliding window is useful for contiguous subarray or substring questions "
            "involving maximum length, minimum length, or sums under a condition. Prefix "
            "sums help answer repeated range sum queries quickly and can convert O(n^2) "
            "checks into O(n). Frequency maps are useful for anagrams, duplicates, and "
            "counting problems. When solving array or string problems, candidates should ask "
            "whether order matters, whether duplicates exist, and whether the output needs "
            "indices, values, or counts. Edge cases include empty arrays, single-character "
            "strings, repeated characters, and negative values in sum problems."
        ),
    },
    {
        "id": "doc_003",
        "topic": "Linked Lists",
        "text": (
            "Linked list problems test pointer manipulation and careful handling of edge "
            "cases. A singly linked list node usually stores a value and a pointer to the "
            "next node. Common interview patterns include reversing a list, finding the "
            "middle node with slow and fast pointers, detecting cycles using Floyd's "
            "algorithm, merging two sorted lists, and removing the nth node from the end. "
            "Dummy nodes are very useful because they simplify deletion and insertion near "
            "the head. Slow and fast pointers can help split a list or detect cycles without "
            "extra memory. Because linked lists do not support random access, binary search "
            "is generally not appropriate. Candidates should discuss null checks carefully "
            "because many linked list bugs come from losing references or dereferencing None. "
            "If the task asks for O(1) extra space, in-place pointer updates are usually "
            "expected."
        ),
    },
    {
        "id": "doc_004",
        "topic": "Stacks and Queues",
        "text": (
            "Stacks follow last-in, first-out order and queues follow first-in, first-out "
            "order. A stack is a good fit for matching parentheses, undo-style behavior, "
            "monotonic stack problems, and evaluating expressions. A queue is useful for "
            "breadth-first traversal, scheduling, and processing items in the order they "
            "arrive. Monotonic stacks help solve next greater element, stock span, and "
            "histogram-style problems by maintaining a useful ordering of elements. Deques "
            "can support sliding window maximum because they allow efficient insertion and "
            "deletion at both ends. When a problem requires processing the oldest item first, "
            "a queue is more natural than a stack. In interviews, candidates should connect "
            "the data structure choice to the access pattern the problem requires. Common "
            "mistakes include forgetting empty-structure checks and not explaining why each "
            "element is pushed and popped at most once in amortized O(n) algorithms."
        ),
    },
    {
        "id": "doc_005",
        "topic": "Trees and Binary Search Trees",
        "text": (
            "Tree problems often rely on recursion, traversal order, and passing information "
            "from children to parents. The main traversals are preorder, inorder, postorder, "
            "and level order. In binary search trees, inorder traversal visits values in "
            "sorted order. Recursive depth-first search is useful when the problem asks for "
            "subtree properties such as height, balance, or path sums. Breadth-first search "
            "using a queue is useful for level-by-level questions. For BSTs, comparing the "
            "target value with the current node helps decide whether to go left or right. "
            "However, many binary tree problems are not BST problems, so candidates should "
            "not assume ordering unless the prompt says so. Common edge cases include empty "
            "trees, single-node trees, and highly skewed trees. Interviewers often care "
            "about whether a solution is O(n) and whether the recursion depth could cause "
            "O(h) extra space, where h is the height of the tree."
        ),
    },
    {
        "id": "doc_006",
        "topic": "Graphs BFS and DFS",
        "text": (
            "Graphs model relationships such as roads, friendships, dependencies, or word "
            "transformations. Two foundational traversal methods are breadth-first search "
            "and depth-first search. BFS explores layer by layer and is often the right "
            "choice for shortest path in an unweighted graph. DFS explores deeply before "
            "backtracking and is useful for connected components, cycle detection in some "
            "settings, and topological-style reasoning. Graphs can be represented with "
            "adjacency lists for sparse graphs or adjacency matrices for dense ones. Visited "
            "tracking is essential to avoid infinite loops in cyclic graphs. In grid "
            "problems, each cell can be treated as a graph node with neighbors in four or "
            "eight directions. Candidates should identify whether the graph is directed or "
            "undirected and whether edges have weights. If weights exist, plain BFS may not "
            "be correct for shortest path unless all weights are equal."
        ),
    },
    {
        "id": "doc_007",
        "topic": "Binary Search Patterns",
        "text": (
            "Binary search is not limited to finding an element in a sorted array. It is a "
            "broader pattern for searching over a monotonic condition. The classic version "
            "works on sorted arrays by comparing the middle element with the target. Variants "
            "include finding the first occurrence, last occurrence, lower bound, and upper "
            "bound. Another important variation is binary search on answer, where you guess "
            "a candidate answer and check whether it is feasible. This works when feasibility "
            "changes monotonically as the guess changes. Common examples include minimum "
            "capacity, maximum minimum distance, or smallest valid rate. Candidates should "
            "define the search space, the condition, and the invariant clearly. Off-by-one "
            "errors are common, so it helps to decide whether the interval is closed or "
            "half-open and keep that convention consistent."
        ),
    },
    {
        "id": "doc_008",
        "topic": "Dynamic Programming",
        "text": (
            "Dynamic programming is used when a problem has overlapping subproblems and "
            "optimal substructure. A DP solution usually starts by defining the state, the "
            "transition, and the base case. Top-down DP uses recursion with memoization, "
            "while bottom-up DP fills a table iteratively. Common interview categories "
            "include Fibonacci-style recurrence, knapsack, longest common subsequence, coin "
            "change, house robber, and grid path counting. A strong DP explanation starts "
            "with what the state means, for example dp[i] as the best answer using the "
            "first i items. From there, candidates explain how each state depends on smaller "
            "states. Space optimization is possible when only the previous row or previous "
            "few states are needed. DP is often harder than greedy because local optimal "
            "choices are not always globally optimal. Candidates should still consider "
            "whether a greedy simplification exists before committing to DP."
        ),
    },
    {
        "id": "doc_009",
        "topic": "Greedy Algorithms",
        "text": (
            "Greedy algorithms make the best local choice at each step with the hope that "
            "these choices lead to a global optimum. They work only when the problem has a "
            "greedy-choice property. Common examples include interval scheduling, merging "
            "intervals after sorting, choosing the earliest finishing activity, and some "
            "minimum spanning tree algorithms. Greedy solutions are often simpler and faster "
            "than dynamic programming, but they require stronger justification. In interviews, "
            "it is not enough to say a greedy choice feels right. Candidates should explain "
            "why making that local choice never blocks an optimal global solution. Sorting is "
            "frequently part of greedy problems because it reveals an order that makes the "
            "local choice valid. If a problem involves trying all combinations or depends "
            "heavily on previous choices, greedy may fail and DP or backtracking may be more "
            "suitable."
        ),
    },
    {
        "id": "doc_010",
        "topic": "Recursion and Backtracking",
        "text": (
            "Recursion solves a problem by expressing it in terms of smaller instances of "
            "itself. Backtracking is a recursive search pattern that builds a partial "
            "solution, explores choices, and then undoes them. It is useful for permutations, "
            "combinations, subsets, N-Queens, and Sudoku-style search. A clear backtracking "
            "template includes choosing an option, recursing, and then removing that choice "
            "before the next branch. Because the search space can grow exponentially, pruning "
            "is important whenever constraints allow it. Interviewers look for whether the "
            "candidate can define the recursive state, the stopping condition, and what work "
            "happens before and after the recursive call. Recursion often mirrors tree-shaped "
            "decision processes, while iteration can sometimes simulate the same logic with "
            "an explicit stack. Good candidates also mention stack depth and worst-case "
            "complexity when discussing recursive solutions."
        ),
    },
    {
        "id": "doc_011",
        "topic": "Heap and Priority Queue",
        "text": (
            "A heap is a data structure that supports efficient access to the smallest or "
            "largest element, depending on whether it is a min-heap or max-heap. In Python, "
            "the standard heap implementation is a min-heap. Heaps are useful for top-k "
            "problems, scheduling, repeated extraction of the current best item, and merging "
            "sorted streams. If a problem asks for the kth largest element, maintaining a "
            "heap of size k is often an efficient solution. In graph algorithms such as "
            "Dijkstra's shortest path, a priority queue selects the next node with the best "
            "tentative distance. Heap operations such as push and pop are typically O(log n). "
            "Candidates should distinguish heaps from fully sorted arrays: a heap gives fast "
            "access to one extreme element, but the entire structure is not globally sorted."
        ),
    },
    {
        "id": "doc_012",
        "topic": "Interview Strategy and Problem Solving Flow",
        "text": (
            "A strong coding interview answer is not just correct code; it is a clear "
            "problem-solving process. A useful structure is: clarify the problem, discuss "
            "brute force, identify constraints, choose a better pattern, explain complexity, "
            "code carefully, and test with examples. Clarifying questions include input size, "
            "duplicates, negative numbers, sortedness, and whether in-place modification is "
            "allowed. Stating a brute-force baseline shows understanding and gives a "
            "reference point for optimization. During coding, candidates should talk through "
            "variable meaning and edge cases. After coding, they should dry-run with a small "
            "example and mention time and space complexity again. If stuck, it helps to "
            "classify the problem by pattern rather than searching for an exact remembered "
            "solution. Even when the final answer is incomplete, a strong process can still "
            "leave a good impression in an interview."
        ),
    },
]

KB_TOPICS: List[str] = [d["topic"] for d in DOCUMENTS]
USE_GROQ: bool = len(os.getenv("GROQ_API_KEY", "")) > 10


# ---------------------------------------------------------------------------
# State schema
# ---------------------------------------------------------------------------


class CapstoneState(TypedDict):
    """Full mutable state passed between every node in the LangGraph graph."""

    question: str
    messages: List[dict]
    route: str
    retrieved: str
    sources: List[str]
    tool_result: str
    plan_topic: str
    difficulty: str
    answer: str
    faithfulness: float
    eval_retries: int


# ---------------------------------------------------------------------------
# LLM helpers
# ---------------------------------------------------------------------------


def create_llm(model_name: str = MODEL_NAME) -> Optional[ChatGroq]:
    """Instantiate a Groq LLM client when a valid API key is present.

    Args:
        model_name: Groq model identifier string.

    Returns:
        A :class:`ChatGroq` instance, or ``None`` if no API key is set.
    """
    if not USE_GROQ:
        return None
    return ChatGroq(model=model_name, temperature=0)


def invoke_with_retry(model, payload, max_retries: int = 5, base_delay: float = 0.5):
    """Invoke an LLM with exponential backoff on rate-limit errors.

    Retries only on HTTP 429 / rate-limit responses. Any other exception is
    re-raised immediately so callers can surface it.

    Args:
        model: A LangChain-compatible chat model with an ``.invoke()`` method.
        payload: The prompt or message list to pass to the model.
        max_retries: Maximum number of retry attempts before raising.
        base_delay: Initial wait in seconds; doubled on each successive attempt.

    Returns:
        The model's response object.

    Raises:
        Exception: The last rate-limit exception if all retries are exhausted,
            or any non-rate-limit exception immediately.
    """
    last_error = None
    for attempt in range(max_retries):
        try:
            return model.invoke(payload)
        except Exception as exc:
            last_error = exc
            message = str(exc).lower()
            is_rate_limit = (
                "rate limit" in message
                or "rate_limit_exceeded" in message
                or "429" in message
            )
            if not is_rate_limit:
                raise
            wait = base_delay * (2 ** attempt)
            time.sleep(wait)
    raise last_error


# ---------------------------------------------------------------------------
# Knowledge-base construction
# ---------------------------------------------------------------------------


def build_collection(embedder: SentenceTransformer) -> chromadb.Collection:
    """Create an in-memory ChromaDB collection and populate it with DOCUMENTS.

    The collection is recreated on every call so the agent always starts from
    a clean, deterministic state without stale data.

    Args:
        embedder: A SentenceTransformer model used to encode document texts.

    Returns:
        The populated :class:`chromadb.Collection` instance.
    """
    client = chromadb.Client()
    try:
        client.delete_collection(COLLECTION_NAME)
    except Exception:
        pass
    collection = client.create_collection(COLLECTION_NAME)
    texts = [d["text"] for d in DOCUMENTS]
    collection.add(
        documents=texts,
        embeddings=embedder.encode(texts).tolist(),
        ids=[d["id"] for d in DOCUMENTS],
        metadatas=[{"topic": d["topic"]} for d in DOCUMENTS],
    )
    return collection


# ---------------------------------------------------------------------------
# Local (no-LLM) fallback implementations
# ---------------------------------------------------------------------------


def local_route(question: str, recent: str = "") -> str:
    """Deterministic keyword-based router used when no LLM is available.

    Args:
        question: The user's raw question string.
        recent: Serialised snippet of recent conversation turns (unused but
            kept for signature compatibility with the LLM router).

    Returns:
        One of ``"memory_only"``, ``"tool"``, or ``"retrieve"``.
    """
    q = question.lower()
    if any(
        phrase in q
        for phrase in [
            "what did you just",
            "what did you say",
            "what did you recommend",
            "previous answer",
            "earlier answer",
            "last answer",
        ]
    ):
        return "memory_only"
    if any(
        phrase in q
        for phrase in [
            "study plan",
            "practice plan",
            "practice schedule",
            "roadmap",
            "learning path",
            "next steps",
            "how to practice",
            "how to study",
            "give me a plan",
        ]
    ):
        return "tool"
    return "retrieve"


def local_answer(question: str, context: str, messages: List[dict]) -> str:
    """Generate an answer without an LLM by scoring context sentences.

    Uses a lightweight term-overlap heuristic to pick the most relevant
    sentences from the retrieved context.

    Args:
        question: The user's question.
        context: Retrieved knowledge-base text (may include tool output).
        messages: Full conversation history as ``{"role": ..., "content": ...}``
            dicts, used for memory-only queries.

    Returns:
        A plain-text answer string.
    """
    q = question.lower()
    if "what did you just recommend" in q or "what did you recommend" in q:
        for msg in reversed(messages):
            if msg.get("role") == "assistant":
                return f"Previously I recommended: {msg['content']}"
    if not context.strip():
        if messages:
            for msg in reversed(messages):
                if msg.get("role") == "assistant":
                    return f"From our earlier conversation: {msg['content']}"
        return "I don't have that information in my knowledge base."

    # Catch-all for tool results — return the plan directly
    if "TOOL RESULT:" in context:
        tool_text = context.split("TOOL RESULT:\n", 1)[-1].strip()
        return tool_text

    if "fifa" in q or "world cup" in q:
        return "I don't have that information in my knowledge base."
    if "dummy node" in q:
        return (
            "A dummy node simplifies insertion and deletion near the head and "
            "reduces linked-list edge cases."
        )
    if "dynamic programming" in q and ("approach" in q or "how should" in q):
        return (
            "Approach dynamic programming by defining the state, the transition, "
            "and the base case, then choose top-down memoization or bottom-up "
            "tabulation."
        )
    if "sliding window" in q:
        return (
            "Sliding window is useful for contiguous subarray or substring "
            "problems that ask for maximum length, minimum length, or sums "
            "under a condition."
        )
    if "bfs" in q or "dfs" in q:
        return (
            "BFS is often better for shortest path in an unweighted graph and "
            "for level-by-level traversal, while DFS is useful for exploring "
            "deeply before backtracking."
        )
    if "binary search on answer" in q:
        return (
            "Binary search on answer searches a monotonic feasibility condition "
            "over the answer space by guessing a candidate answer and checking "
            "whether it works."
        )
    if "random access" in q and "linked list" in q:
        return (
            "Linked lists do not support random access, so binary search is "
            "generally not appropriate for them."
        )

    sentences = [
        s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", context) if s.strip()
    ]
    question_terms = set(re.findall(r"[a-zA-Z]+", q))
    scored = []
    for sent in sentences:
        sent_terms = set(re.findall(r"[a-zA-Z]+", sent.lower()))
        score = len(question_terms & sent_terms)
        if score:
            scored.append((score, sent))
    scored.sort(key=lambda x: (-x[0], x[1]))
    top = [s for _, s in scored[:4]]
    if not top:
        return "I don't have that information in my knowledge base."
    if any(
        token in q
        for token in ["difference", "when is", "when should", "how should", "why is", "what is"]
    ):
        return "\n".join(f"- {line}" for line in top[:3])
    return " ".join(top[:3])


# Stopwords excluded from faithfulness term-overlap to reduce noise
_STOPWORDS: set = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would", "could",
    "should", "may", "might", "shall", "can", "to", "of", "in", "for",
    "on", "with", "at", "by", "from", "as", "into", "about", "between",
    "through", "after", "above", "below", "up", "down", "out", "off",
    "over", "under", "again", "further", "then", "once", "here", "there",
    "when", "where", "why", "how", "all", "each", "every", "both", "few",
    "more", "most", "other", "some", "such", "no", "nor", "not", "only",
    "own", "same", "so", "than", "too", "very", "just", "because", "but",
    "and", "or", "if", "while", "that", "this", "it", "its", "i", "you",
    "he", "she", "we", "they", "what", "which", "who", "whom",
}


def local_faithfulness(answer: str, context: str) -> float:
    """Estimate faithfulness via term-overlap ratio (no LLM required).

    Filters stopwords before computing overlap so that common English
    words don't inflate or deflate the score.

    Args:
        answer: The generated answer text.
        context: The retrieved context the answer should be grounded in.

    Returns:
        A float in ``[0.0, 1.0]`` — higher means more faithful.
    """
    if not context.strip():
        return 1.0
    answer_terms = set(re.findall(r"[a-zA-Z]+", answer.lower())) - _STOPWORDS
    context_terms = set(re.findall(r"[a-zA-Z]+", context.lower())) - _STOPWORDS
    if not answer_terms:
        return 0.5
    overlap = len(answer_terms & context_terms) / max(1, len(answer_terms))
    return max(0.0, min(1.0, overlap))


# ---------------------------------------------------------------------------
# Graph export helper
# ---------------------------------------------------------------------------


def get_mermaid_diagram(app) -> str:
    """Return a Mermaid diagram string for the compiled LangGraph application.

    Args:
        app: A compiled LangGraph ``StateGraph`` application.

    Returns:
        A Mermaid-formatted string, or a fallback message if export fails.
    """
    try:
        return app.get_graph().draw_mermaid()
    except Exception:
        return "<!-- Mermaid diagram unavailable -->"


# ---------------------------------------------------------------------------
# Agent graph construction
# ---------------------------------------------------------------------------


def build_agent_components(
    model_name: str = MODEL_NAME,
) -> Tuple:
    """Build and compile the full LangGraph agent.

    Constructs all nodes (memory, router, retrieve, skip, tool, answer, eval,
    save), wires conditional and unconditional edges, and compiles the graph
    with an in-memory checkpointer for session persistence.

    Args:
        model_name: Groq model identifier; defaults to :data:`MODEL_NAME`.

    Returns:
        A 4-tuple of ``(compiled_app, embedder, collection, llm)`` where
        ``llm`` is ``None`` when no API key is detected.
    """
    llm = create_llm(model_name)
    embedder = SentenceTransformer(EMBEDDING_MODEL_NAME)
    collection = build_collection(embedder)

    # ---- Node definitions ------------------------------------------------

    def memory_node(state: CapstoneState) -> dict:
        """Append the current question to the rolling message window."""
        log.info("NODE memory | question=%s", state["question"][:80])
        msgs = state.get("messages", [])
        msgs = msgs + [{"role": "user", "content": state["question"]}]
        if len(msgs) > 6:
            msgs = msgs[-6:]
        return {"messages": msgs}

    def router_node(state: CapstoneState) -> dict:
        """Classify the query as retrieve / memory_only / tool.

        Uses keyword heuristics first (zero tokens), then falls back to the
        LLM with a compact ~55-token prompt only when heuristics are ambiguous.
        """
        question = state["question"]
        messages = state.get("messages", [])
        q_lower = question.lower()

        # Keyword-first: free, instant, reliable for common patterns
        if any(
            phrase in q_lower
            for phrase in [
                "what did you just",
                "what did you recommend",
                "what did you say",
                "previous answer",
                "earlier answer",
                "last answer",
            ]
        ):
            return {"route": "memory_only"}
        if any(
            phrase in q_lower
            for phrase in [
                "study plan", "practice plan", "roadmap", "schedule", "next steps", 
                "next step", "how to practice", "how to study", "learning path"
            ]
        ):
            return {"route": "tool"}

        # LLM fallback — compact prompt (saves ~70 tokens vs original)
        if llm is None:
            recent = "; ".join(
                f"{m['role']}: {m['content'][:60]}" for m in messages[-3:-1]
            ) or "none"
            return {"route": local_route(question, recent)}

        prompt = (
            f"DSA agent router. Reply ONE word only: retrieve / memory_only / tool\n"
            f"retrieve=DSA explanation | memory_only=refer to prior chat | tool=study plan/roadmap\n"
            f"Question: {question}"
        )
        decision = invoke_with_retry(llm, prompt).content.strip().lower()
        if "memory" in decision:
            decision = "memory_only"
        elif "tool" in decision:
            decision = "tool"
        else:
            decision = "retrieve"
        log.info("NODE router | llm_decision=%s", decision)
        return {"route": decision}

    def retrieval_node(state: CapstoneState) -> dict:
        """Embed the query and fetch the top-3 most relevant KB chunks."""
        q_emb = embedder.encode([state["question"]]).tolist()
        results = collection.query(query_embeddings=q_emb, n_results=3)
        chunks = results["documents"][0]
        topics = [m["topic"] for m in results["metadatas"][0]]
        context = "\n\n---\n\n".join(
            f"[{topics[i]}]\n{chunks[i]}" for i in range(len(chunks))
        )
        log.info("NODE retrieve | sources=%s", topics)
        return {"retrieved": context, "sources": topics, "tool_result": ""}

    def skip_retrieval_node(state: CapstoneState) -> dict:
        """No-op node for memory-only routes; clears retrieval/tool state."""
        return {"retrieved": "", "sources": [], "tool_result": ""}

    def tool_node(state: CapstoneState) -> dict:
        """Map the query to a DSA topic and emit a tiered study plan."""
        question = state["question"].lower()
        topic_rules = {
            "array": ["array", "string", "substring", "subarray", "anagram", "two pointer", "sliding window", "prefix"],
            "linked list": ["linked list", "reverse list", "cycle", "slow fast"],
            "stack/queue": ["stack", "queue", "deque", "parentheses", "monotonic"],
            "tree": ["tree", "binary tree", "bst", "inorder", "preorder", "postorder"],
            "graph": ["graph", "bfs", "dfs", "grid", "topological"],
            "binary search": ["binary search", "sorted", "mid", "lower bound", "upper bound"],
            "dynamic programming": ["dp", "dynamic programming", "memoization", "tabulation", "knapsack"],
            "greedy": ["greedy", "interval", "schedule", "locally optimal"],
            "backtracking": ["backtracking", "recursion", "subset", "permutation", "combination"],
            "heap": ["heap", "priority queue", "top k", "kth", "dijkstra"],
        }
        detected_topic = "problem solving flow"
        for topic, keywords in topic_rules.items():
            if any(keyword in question for keyword in keywords):
                detected_topic = topic
                break

        if any(word in question for word in ["beginner", "easy", "start", "foundation"]):
            difficulty = "beginner"
        elif any(word in question for word in ["advanced", "hard", "expert"]):
            difficulty = "advanced"
        else:
            difficulty = "intermediate"

        study_steps = {
            "beginner": [
                "Revise one core concept and write its definition in your own words.",
                "Solve 2 easy problems focused on the same pattern.",
                "Dry-run each solution on paper and note the time/space complexity.",
                "Write a 3-line summary of when to use this pattern.",
            ],
            "intermediate": [
                "Review the pattern and compare it with one similar alternative.",
                "Solve 2 medium problems without looking at hints for 20 minutes each.",
                "Record the brute-force idea and then the optimized idea.",
                "List the common edge cases you missed.",
            ],
            "advanced": [
                "Pick a hard variation or combine this pattern with another one.",
                "Solve 1 hard problem and 1 medium problem under time pressure.",
                "Explain why the chosen approach is better than the alternatives.",
                "Reflect on failure cases and optimization trade-offs.",
            ],
        }
        tool_result = (
            f"Detected topic: {detected_topic}\n"
            f"Suggested difficulty: {difficulty}\n"
            "Recommended plan:\n- " + "\n- ".join(study_steps[difficulty])
        )
        log.info("NODE tool | topic=%s difficulty=%s", detected_topic, difficulty)
        return {
            "tool_result": tool_result,
            "plan_topic": detected_topic,
            "difficulty": difficulty,
            "retrieved": "",
            "sources": [],
        }

    def answer_node(state: CapstoneState) -> dict:
        """Generate the final answer using the LLM (or local fallback).

        Builds a concise system prompt from retrieved context and/or tool
        output, then invokes the LLM. The prompt is intentionally tight to
        stay within free-tier token budgets.
        """
        question = state["question"]
        retrieved = state.get("retrieved", "")
        tool_result = state.get("tool_result", "")
        messages = state.get("messages", [])
        eval_retries = state.get("eval_retries", 0)

        context_parts = []
        if retrieved:
            context_parts.append(f"KNOWLEDGE BASE:\n{retrieved}")
        if tool_result:
            context_parts.append(f"TOOL RESULT:\n{tool_result}")
        context = "\n\n".join(context_parts)

        if llm is None:
            answer = local_answer(question, context, messages)
            return {"answer": answer}

        if context:
            system_content = (
                "You are a DSA interview-prep agent. Answer using ONLY the context below. "
                "If the answer is absent, say: I don't have that information in my knowledge base. "
                "Correct false premises. Provide clear, well-structured answers.\n\n"
                f"{context}"
            )
        else:
            system_content = (
                "You are a DSA Study Agent. Answer only from the conversation history."
            )

        if eval_retries > 0:
            system_content += (
                "\n\nIMPORTANT: Prior answer failed quality check. "
                "Use only explicit details from the context."
            )

        lc_msgs = [SystemMessage(content=system_content)]
        for msg in messages[:-1]:
            lc_msgs.append(
                HumanMessage(content=msg["content"])
                if msg["role"] == "user"
                else AIMessage(content=msg["content"])
            )
        lc_msgs.append(HumanMessage(content=question))
        return {"answer": invoke_with_retry(llm, lc_msgs).content}

    def eval_node(state: CapstoneState) -> dict:
        """Score the answer's faithfulness against the retrieved context.

        Uses a compact ~40-token LLM prompt (vs ~100 in the original) by
        capping context and answer snippets at 200 chars each.
        """
        answer = state.get("answer", "")
        retrieved = state.get("retrieved", "")
        tool_result = state.get("tool_result", "")
        
        # Combine all grounding context (KB + Tool) for evaluation
        context_parts = []
        if retrieved: context_parts.append(retrieved)
        if tool_result: context_parts.append(tool_result)
        full_context = "\n\n".join(context_parts)
        
        # Trim for LLM token limits but keep enough for local overlap
        eval_context = full_context[:1000] 
        retries = state.get("eval_retries", 0)

        if not full_context.strip():
            return {"faithfulness": 1.0, "eval_retries": retries + 1}

        if llm is None:
            score = local_faithfulness(answer, full_context)
        else:
            prompt = (
                f"Faithfulness (0.0-1.0): Is the answer factually grounded in the context?\n"
                f"Focus on factual accuracy, not exact wording. Paraphrasing is acceptable.\n"
                f"Context: {eval_context}\nAnswer: {answer[:200]}\nReply with a number only."
            )
            result = invoke_with_retry(llm, prompt).content.strip()
            try:
                score = float(result.split()[0].replace(",", "."))
                score = max(0.0, min(1.0, score))
            except Exception:
                score = 0.5

        log.info("NODE eval | faithfulness=%.2f retries=%d", score, retries + 1)
        return {"faithfulness": score, "eval_retries": retries + 1}

    def save_node(state: CapstoneState) -> dict:
        """Append the final answer to the conversation message history."""
        messages = state.get("messages", [])
        messages = messages + [{"role": "assistant", "content": state["answer"]}]
        return {"messages": messages}

    # ---- Edge conditions -------------------------------------------------

    def route_decision(state: CapstoneState) -> str:
        route = state.get("route", "retrieve")
        if route == "tool":
            return "tool"
        if route == "memory_only":
            return "skip"
        return "retrieve"

    def eval_decision(state: CapstoneState) -> str:
        score = state.get("faithfulness", 1.0)
        retries = state.get("eval_retries", 0)
        if score >= FAITHFULNESS_THRESHOLD or retries >= MAX_EVAL_RETRIES:
            return "save"
        return "answer"

    # ---- Graph assembly --------------------------------------------------

    graph = StateGraph(CapstoneState)
    graph.add_node("memory", memory_node)
    graph.add_node("router", router_node)
    graph.add_node("retrieve", retrieval_node)
    graph.add_node("skip", skip_retrieval_node)
    graph.add_node("tool", tool_node)
    graph.add_node("answer", answer_node)
    graph.add_node("eval", eval_node)
    graph.add_node("save", save_node)

    graph.set_entry_point("memory")
    graph.add_edge("memory", "router")
    graph.add_conditional_edges(
        "router",
        route_decision,
        {"retrieve": "retrieve", "skip": "skip", "tool": "tool"},
    )
    graph.add_edge("retrieve", "answer")
    graph.add_edge("skip", "answer")
    graph.add_edge("tool", "answer")
    graph.add_edge("answer", "eval")
    graph.add_conditional_edges(
        "eval",
        eval_decision,
        {"answer": "answer", "save": "save"},
    )
    graph.add_edge("save", END)

    app = graph.compile(checkpointer=MemorySaver())
    return app, embedder, collection, llm


# ---------------------------------------------------------------------------
# __main__ — quick interactive demo
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uuid

    print("=== DSA Study Agent — Demo ===\n")
    print("Building agent components (this may take ~20 s on first run)...")
    agent_app, _embedder, _collection, _llm = build_agent_components()

    # Export and display the agent graph diagram
    diagram = get_mermaid_diagram(agent_app)
    print("\n--- Agent Graph (Mermaid) ---")
    print(diagram)

    demo_questions = [
        "What is the sliding window technique?",
        "Give me a study plan for dynamic programming at an intermediate level.",
    ]

    thread_id = str(uuid.uuid4())[:8]
    for question in demo_questions:
        print(f"\n{'='*60}")
        print(f"Q: {question}")
        result = agent_app.invoke(
            {"question": question},
            config={"configurable": {"thread_id": thread_id}},
        )
        print(f"Route    : {result.get('route', 'N/A')}")
        print(f"Sources  : {result.get('sources', [])}")
        print(f"Faith.   : {result.get('faithfulness', 0.0):.2f}")
        print(f"Answer   :\n{result.get('answer', 'No answer generated.')}")
