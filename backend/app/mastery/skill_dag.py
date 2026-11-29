"""Directed Acyclic Graph of 16 algorithm domains covering all 48 curated problems."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class SkillNode:
    slug: str
    title: str
    tier: int
    prerequisites: list[str]
    problem_slugs: list[str]
    summary: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


SKILL_DAG: list[SkillNode] = [
    SkillNode(
        slug="asymptotic-complexity",
        title="Foundations, Simulation & Bitwise",
        tier=0,
        prerequisites=[],
        problem_slugs=["counting-bits", "spiral-matrix", "rotate-image"],
        summary="Growth rates, matrix boundary simulation, in-place rotation, and bit recurrences.",
    ),
    SkillNode(
        slug="arrays-hashing",
        title="Hashing, Prefix & Difference Arrays",
        tier=1,
        prerequisites=["asymptotic-complexity"],
        problem_slugs=[
            "two-sum",
            "longest-consecutive-sequence",
            "subarray-sum-equals-k",
            "car-pooling",
        ],
        summary="Hash lookups, streak starters, prefix accumulators, and O(1) range difference updates.",
    ),
    SkillNode(
        slug="partition-sorting",
        title="Quickselect, Cyclic & Bucket Sort",
        tier=2,
        prerequisites=["arrays-hashing"],
        problem_slugs=[
            "kth-largest-quickselect",
            "first-missing-positive",
            "h-index-buckets",
        ],
        summary="3-way Dutch partition, O(1)-space index placement, and linear bucket counting.",
    ),
    SkillNode(
        slug="two-pointers",
        title="Two Pointers",
        tier=2,
        prerequisites=["arrays-hashing"],
        problem_slugs=["container-with-most-water"],
        summary="Opposite-end and read/write invariants pruning O(n) dominated pairs per step.",
    ),
    SkillNode(
        slug="stacks-queues",
        title="Monotonic Stacks, Deques & Parsing",
        tier=2,
        prerequisites=["arrays-hashing"],
        problem_slugs=[
            "valid-parentheses",
            "daily-temperatures",
            "sliding-window-maximum",
        ],
        summary="LIFO bracket matching, nearest-greater monotonic stacks, and sliding window deques.",
    ),
    SkillNode(
        slug="binary-search",
        title="Binary Search & Divide-Conquer",
        tier=2,
        prerequisites=["arrays-hashing"],
        problem_slugs=[
            "search-rotated-sorted-array",
            "koko-eating-bananas",
            "fast-pow",
            "longest-substring-k-repeating",
            "reverse-pairs",
        ],
        summary="Rotated halves, monotonic answer predicates, binary exponentiation, and merge-sort counting.",
    ),
    SkillNode(
        slug="sliding-window",
        title="Sliding Window",
        tier=3,
        prerequisites=["two-pointers"],
        problem_slugs=["longest-unique-substring", "minimum-window-substring"],
        summary="Incremental contiguous window state under monotonic shrink and expand invariants.",
    ),
    SkillNode(
        slug="strings-rolling-hash",
        title="KMP, Rolling Hash & Palindromes",
        tier=3,
        prerequisites=["sliding-window"],
        problem_slugs=[
            "kmp-pattern-match",
            "repeated-dna-rolling-hash",
            "longest-palindromic-substring",
        ],
        summary="KMP prefix-border fallback, bit-packed Rabin-Karp hashes, and center expansion.",
    ),
    SkillNode(
        slug="linked-lists",
        title="Linked Lists & Fast-Slow Pointers",
        tier=3,
        prerequisites=["two-pointers"],
        problem_slugs=["linked-list-cycle-entry", "reverse-linked-list"],
        summary="Sentinel dummy heads, in-place reversal, and Floyd cycle entry geometry.",
    ),
    SkillNode(
        slug="trees-bst",
        title="Trees, BST, LCA & Serialization",
        tier=4,
        prerequisites=["linked-lists", "stacks-queues"],
        problem_slugs=[
            "binary-tree-max-path-sum",
            "binary-tree-level-order",
            "validate-binary-search-tree",
            "construct-tree-preorder-inorder",
            "serialize-deserialize-tree",
            "lowest-common-ancestor",
            "flatten-binary-tree",
        ],
        summary="Postorder arches, BST intervals, preorder+inorder splits, Codec grammar, LCA, and Morris spine.",
    ),
    SkillNode(
        slug="heaps",
        title="Heaps & Priority Queues",
        tier=5,
        prerequisites=["trees-bst", "partition-sorting"],
        problem_slugs=["top-k-frequent-elements"],
        summary="Bounded size-k heaps and k-way priority stream selection.",
    ),
    SkillNode(
        slug="data-structure-design",
        title="Data Structure Design & Tries",
        tier=5,
        prerequisites=["trees-bst", "heaps"],
        problem_slugs=["implement-trie", "lru-cache", "median-from-data-stream"],
        summary="Prefix trees, O(1) LRU sentinel doubly-linked lists, and two-heap streaming medians.",
    ),
    SkillNode(
        slug="graphs",
        title="Graphs (BFS, DFS, DSU & Bipartite)",
        tier=5,
        prerequisites=["trees-bst", "stacks-queues"],
        problem_slugs=[
            "number-of-islands",
            "redundant-connection",
            "is-graph-bipartite",
        ],
        summary="Connected components, path-compressed Union-Find, and 2-coloring odd-cycle tests.",
    ),
    SkillNode(
        slug="backtracking-greedy",
        title="Backtracking, Intervals & Greedy",
        tier=5,
        prerequisites=["trees-bst"],
        problem_slugs=[
            "merge-intervals",
            "jump-game-ii",
            "subsets-with-duplicates",
            "n-queens",
        ],
        summary="Interval sweep, greedy reach horizons, duplicate-pruned subsets, and N-Queens.",
    ),
    SkillNode(
        slug="topological-sort",
        title="DAG, Shortest Path, MST & Bitmask BFS",
        tier=6,
        prerequisites=["graphs", "heaps"],
        problem_slugs=[
            "course-schedule-order",
            "network-delay-time",
            "min-cost-connect-points",
            "shortest-path-all-nodes",
        ],
        summary="Kahn indegree DAG order, Dijkstra relaxation, Prim MST, and (u, mask) state search.",
    ),
    SkillNode(
        slug="dynamic-programming",
        title="Dynamic Programming",
        tier=6,
        prerequisites=["backtracking-greedy", "strings-rolling-hash"],
        problem_slugs=["coin-change"],
        summary="1D/2D recurrences, knapsack capacity direction, and rolling-row space compression.",
    ),
]

SKILL_MAP: dict[str, SkillNode] = {n.slug: n for n in SKILL_DAG}
