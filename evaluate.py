"""
evaluate.py — DSA Study Agent Standalone Evaluation Script

Runs a curated suite of questions through the agent and reports faithfulness
scores, inferred routes, and a pass/fail verdict for each. Works with both the
Groq LLM backend and the local (no-API-key) fallback — free to run either way.

Usage
-----
    python evaluate.py
"""

import uuid

from agent import FAITHFULNESS_THRESHOLD, build_agent_components

# ---------------------------------------------------------------------------
# Test suite
# ---------------------------------------------------------------------------

TEST_CASES = [
    # (question, expected_route)
    ("What is Big-O notation and why does it matter in interviews?",         "retrieve"),
    ("Explain the sliding window pattern for substring problems.",            "retrieve"),
    ("When should I use BFS over DFS on a graph?",                           "retrieve"),
    ("What is the difference between O(n log n) and O(n^2)?",                "retrieve"),
    ("How do dummy nodes help with linked-list problems?",                   "retrieve"),
    ("What are the main steps of a strong coding interview process?",         "retrieve"),
    ("Give me a beginner study plan for arrays and strings.",                "tool"),
    ("Create an intermediate roadmap for dynamic programming practice.",     "tool"),
    ("I need a practice schedule for graph traversal at advanced level.",    "tool"),
    ("What did you just recommend?",                                          "memory_only"),
]

PASS_MARK = FAITHFULNESS_THRESHOLD   # 0.7


def run_evaluation() -> None:
    """Execute all test cases and print a formatted results table."""
    print("Building agent (first run may take ~20 s)...\n")
    agent_app, _, _, _ = build_agent_components()

    thread_id = str(uuid.uuid4())[:8]
    col_w = [52, 12, 13, 6]
    header = (
        f"{'Question':<{col_w[0]}} "
        f"{'Route':<{col_w[1]}} "
        f"{'Faithfulness':>{col_w[2]}} "
        f"{'Pass':<{col_w[3]}}"
    )
    divider = "-" * (sum(col_w) + 3)

    print(header)
    print(divider)

    passed = 0
    total_faith = 0.0

    for idx, (question, expected_route) in enumerate(TEST_CASES):
        # Fresh thread per question to prevent state leakage between tests
        thread_id = f"eval-{idx}-{str(uuid.uuid4())[:6]}"
        result = agent_app.invoke(
            {"question": question},
            config={"configurable": {"thread_id": thread_id}},
        )
        actual_route = result.get("route", "?")
        faith = result.get("faithfulness", 0.0)
        route_ok = actual_route == expected_route
        faith_ok = faith >= PASS_MARK
        ok = route_ok and faith_ok
        if ok:
            passed += 1
        total_faith += faith

        q_display = question[:col_w[0] - 1] if len(question) > col_w[0] - 1 else question
        verdict = "OK" if ok else "FAIL"
        route_display = f"{actual_route}"
        if not route_ok:
            route_display += f" (exp: {expected_route})"

        print(
            f"{q_display:<{col_w[0]}} "
            f"{route_display:<{col_w[1]}} "
            f"{faith:>{col_w[2]}.2f} "
            f"{verdict:<{col_w[3]}}"
        )

    print(divider)
    avg_faith = total_faith / len(TEST_CASES)
    print(
        f"\nRESULT: {passed}/{len(TEST_CASES)} passed  |  "
        f"Avg faithfulness: {avg_faith:.2f}  |  "
        f"Threshold: {PASS_MARK:.1f}"
    )
    if passed == len(TEST_CASES):
        print("All tests passed")
    else:
        print(f"{len(TEST_CASES) - passed} test(s) failed — review routes or prompts.")


if __name__ == "__main__":
    run_evaluation()
