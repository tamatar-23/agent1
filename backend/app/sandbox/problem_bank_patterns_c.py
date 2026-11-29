"""Curated pattern problems Part C (10 problems: Patterns 40, 42, 43, 44, 45, 46, 47, 48, 49, 50)."""

from __future__ import annotations

from app.sandbox.problem_bank import ProblemSpec, TestCaseSpec

EXTRA_PROBLEMS_C: list[ProblemSpec] = [
    ProblemSpec(
        slug="median-from-data-stream",
        title="Find Median from Data Stream (Two Heaps)",
        topic_slug="data-structure-design",
        topic_label="Data Structure Design & Tries",
        difficulty="Hard",
        entry_point="MedianFinder",
        input_adapters={},
        output_adapter="class_design",
        comparator="float_tol",
        optimal_time="O(log n) add, O(1) median",
        optimal_space="O(n)",
        pattern_number=40,
        pattern_name="Design Advanced Data Structures",
        statement_md=(
            "Design `MedianFinder` supporting `add_num(num: int) -> None` and `find_median() -> float` "
            "over a growing stream of integers."
        ),
        constraints=["-10^5 <= num <= 10^5", "At least 1 element before find_median()"],
        starter_code=(
            "class MedianFinder:\n"
            "    def __init__(self) -> None:\n"
            "        pass\n\n"
            "    def add_num(self, num: int) -> None:\n"
            "        pass\n\n"
            "    def find_median(self) -> float:\n"
            "        pass\n"
        ),
        hints=[
            "Maintain max-heap `small` (negated values for lower half) and min-heap `large` (upper half).",
            "Push `-num` to `small`, move `-heappop(small)` to `large`, and rebalance if `len(large) > len(small)`.",
            "When `len(small) > len(large)`, median is `-small[0]`; otherwise `(-small[0] + large[0]) / 2.0`.",
        ],
        invariant_note="max(small) <= min(large) and 0 <= len(small) - len(large) <= 1 hold after every add_num.",
        test_cases=[
            TestCaseSpec(
                {
                    "ops": ["MedianFinder", "add_num", "add_num", "find_median", "add_num", "find_median"],
                    "args": [[], [1], [2], [], [3], []],
                },
                [None, None, None, 1.5, None, 2.0],
            ),
            TestCaseSpec(
                {
                    "ops": ["MedianFinder", "add_num", "find_median", "add_num", "find_median"],
                    "args": [[], [-1], [], [-2], []],
                },
                [None, None, -1.0, None, -1.5],
                hidden=True,
            ),
        ],
    ),
    ProblemSpec(
        slug="kmp-pattern-match",
        title="Substring Search (KMP Prefix Table)",
        topic_slug="strings-rolling-hash",
        topic_label="String Matching, Hash & Palindromes",
        difficulty="Medium",
        entry_point="str_str",
        input_adapters={},
        output_adapter="plain",
        comparator="exact",
        optimal_time="O(n + m)",
        optimal_space="O(m)",
        pattern_number=42,
        pattern_name="String Matching",
        statement_md=(
            "Given strings `haystack` and `needle`, return the starting index of the first occurrence of "
            "`needle` in `haystack` in linear `O(n + m)` time, or `-1` if absent."
        ),
        constraints=["1 <= len(haystack), len(needle) <= 10^4"],
        starter_code="def str_str(haystack: str, needle: str) -> int:\n    pass\n",
        hints=[
            "Precompute KMP `lps[i]`: length of the longest proper prefix of `needle[0..i]` that is also a suffix.",
            "Advance `i` through `haystack` and `j` through `needle` without ever backing up `i`.",
            "On mismatch with `j > 0`, fall back `j = lps[j - 1]` in `O(1)` amortized steps.",
        ],
        invariant_note="needle[0..j-1] always matches the trailing j characters ending at haystack[i-1].",
        test_cases=[
            TestCaseSpec({"haystack": "sadbutsad", "needle": "sad"}, 0),
            TestCaseSpec({"haystack": "leetcode", "needle": "leeto"}, -1),
            TestCaseSpec({"haystack": "ababcaababcaabc", "needle": "ababcaabc"}, 6, hidden=True),
        ],
    ),
    ProblemSpec(
        slug="repeated-dna-rolling-hash",
        title="Repeated DNA Sequences (Rolling Hash)",
        topic_slug="strings-rolling-hash",
        topic_label="String Matching, Hash & Palindromes",
        difficulty="Medium",
        entry_point="find_repeated_dna",
        input_adapters={},
        output_adapter="plain",
        comparator="set_unordered",
        optimal_time="O(n)",
        optimal_space="O(n)",
        pattern_number=43,
        pattern_name="Rolling Hash",
        statement_md=(
            "Given DNA string `s` over `{'A', 'C', 'G', 'T'}`, return all 10-letter substrings that appear "
            "more than once in `s`."
        ),
        constraints=["1 <= len(s) <= 10^5", "s[i] in 'ACGT'"],
        starter_code="def find_repeated_dna(s: str) -> list[str]:\n    pass\n",
        hints=[
            "Encode `{A: 0, C: 1, G: 2, T: 3}` using 2 bits per character so a 10-char window fits in 20 bits.",
            "Update the rolling 20-bit hash via `h = ((h << 2) | code[ch]) & ((1 << 20) - 1)`.",
            "Once `i >= 9`, track `seen` and `repeated` hash sets to avoid `O(10 * n)` string slicing on unique windows.",
        ],
        invariant_note="The 20-bit rolling integer injectively encodes the exact 10-nucleotide suffix ending at index i.",
        test_cases=[
            TestCaseSpec(
                {"s": "AAAAACCCCCAAAAACCCCCCAAAAAGGGTTT"},
                ["AAAAACCCCC", "CCCCCAAAAA"],
            ),
            TestCaseSpec({"s": "AAAAAAAAAAAAA"}, ["AAAAAAAAAA"]),
            TestCaseSpec({"s": "ACGTACGT"}, [], hidden=True),
        ],
    ),
    ProblemSpec(
        slug="longest-palindromic-substring",
        title="Longest Palindromic Substring",
        topic_slug="strings-rolling-hash",
        topic_label="String Matching, Hash & Palindromes",
        difficulty="Medium",
        entry_point="longest_palindrome",
        input_adapters={},
        output_adapter="plain",
        comparator="valid_palindrome_len",
        optimal_time="O(n^2)",
        optimal_space="O(1)",
        pattern_number=44,
        pattern_name="Palindrome Techniques",
        statement_md=(
            "Given string `s`, return the longest contiguous palindromic substring in `s`."
        ),
        constraints=["1 <= len(s) <= 1000"],
        starter_code="def longest_palindrome(s: str) -> str:\n    pass\n",
        hints=[
            "Every palindrome expands symmetrically outward from one of `2n - 1` centers: `(i, i)` odd or `(i, i + 1)` even.",
            "Write a helper `expand(l, r)` returning the start and length while `s[l] == s[r]`.",
            "Track `(best_start, best_len)` in `O(1)` extra space before slicing once at the end.",
        ],
        invariant_note="During expand(l, r), s[l+1 .. r-1] is already certified palindromic.",
        test_cases=[
            TestCaseSpec({"s": "babad"}, "bab"),
            TestCaseSpec({"s": "cbbd"}, "bb"),
            TestCaseSpec({"s": "racecar"}, "racecar", hidden=True),
            TestCaseSpec({"s": "a"}, "a", hidden=True),
        ],
    ),
    ProblemSpec(
        slug="construct-tree-preorder-inorder",
        title="Construct Binary Tree from Preorder & Inorder",
        topic_slug="trees-bst",
        topic_label="Trees & BSTs",
        difficulty="Medium",
        entry_point="build_tree",
        input_adapters={},
        output_adapter="tree_node",
        comparator="exact",
        optimal_time="O(n)",
        optimal_space="O(n)",
        pattern_number=45,
        pattern_name="Binary Tree Construction",
        statement_md=(
            "Given `preorder` and `inorder` arrays of a binary tree with distinct values, construct "
            "and return the `TreeNode` root."
        ),
        constraints=["1 <= len(preorder) <= 3000", "All node values are unique"],
        starter_code="def build_tree(preorder: list[int], inorder: list[int]):\n    pass\n",
        hints=[
            "Pre-index `pos = {val: idx for idx, val in enumerate(inorder)}` so root splits take `O(1)` instead of `O(n)`.",
            "Advance a shared `pre_idx` cursor; `root_val = preorder[pre_idx]` is always the next subtree root.",
            "Build `root.left` over `[in_lo .. mid - 1]` *before* `root.right` over `[mid + 1 .. in_hi]`.",
        ],
        invariant_note="Consuming preorder left-to-right builds exact left subtrees before right subtrees within [in_lo, in_hi].",
        test_cases=[
            TestCaseSpec(
                {"preorder": [3, 9, 20, 15, 7], "inorder": [9, 3, 15, 20, 7]},
                [3, 9, 20, None, None, 15, 7],
            ),
            TestCaseSpec({"preorder": [-1], "inorder": [-1]}, [-1]),
            TestCaseSpec({"preorder": [1, 2, 3], "inorder": [3, 2, 1]}, [1, 2, None, 3], hidden=True),
        ],
    ),
    ProblemSpec(
        slug="serialize-deserialize-tree",
        title="Serialize and Deserialize Binary Tree",
        topic_slug="trees-bst",
        topic_label="Trees & BSTs",
        difficulty="Hard",
        entry_point="Codec",
        input_adapters={},
        output_adapter="tree_codec",
        comparator="exact",
        optimal_time="O(n)",
        optimal_space="O(n)",
        pattern_number=46,
        pattern_name="Tree Serialization",
        statement_md=(
            "Implement `class Codec` with `serialize(root) -> str` and `deserialize(data: str) -> TreeNode` "
            "so any binary tree round-trips losslessly."
        ),
        constraints=["0 <= node count <= 10^4", "-1000 <= Node.val <= 1000"],
        starter_code=(
            "class Codec:\n"
            "    def serialize(self, root) -> str:\n"
            "        pass\n\n"
            "    def deserialize(self, data: str):\n"
            "        pass\n"
        ),
        hints=[
            "Preorder DFS emitting `'#'` for `None` nodes uniquely determines tree structure without needing inorder!",
            "Join tokens with commas in `serialize`.",
            "In `deserialize`, consume an `iter(data.split(','))` recursively: `'#'` returns `None`, else build `node`, `node.left`, `node.right`.",
        ],
        invariant_note="Preorder stream with explicit null markers forms a self-delimiting prefix grammar.",
        test_cases=[
            TestCaseSpec({"root": [1, 2, 3, None, None, 4, 5]}, [1, 2, 3, None, None, 4, 5]),
            TestCaseSpec({"root": []}, []),
            TestCaseSpec({"root": [5, -2, None, 8]}, [5, -2, None, 8], hidden=True),
        ],
    ),
    ProblemSpec(
        slug="lowest-common-ancestor",
        title="Lowest Common Ancestor of a Binary Tree",
        topic_slug="trees-bst",
        topic_label="Trees & BSTs",
        difficulty="Medium",
        entry_point="lowest_common_ancestor",
        input_adapters={},
        output_adapter="tree_lca",
        comparator="exact",
        optimal_time="O(n)",
        optimal_space="O(h)",
        pattern_number=47,
        pattern_name="Lowest Common Ancestor",
        statement_md=(
            "Given binary tree `root` and two existing `TreeNode` references `p` and `q`, return their "
            "lowest common ancestor `TreeNode` (a node may be an ancestor of itself)."
        ),
        constraints=["2 <= node count <= 10^5", "All Node.val are unique, p != q"],
        starter_code="def lowest_common_ancestor(root, p, q):\n    pass\n",
        hints=[
            "Base case: `if root is None or root is p or root is q: return root`.",
            "Recurse `left = lowest_common_ancestor(root.left, p, q)` and `right = lowest_common_ancestor(root.right, p, q)`.",
            "If both `left` and `right` are non-null, `p` and `q` split across `root`, making `root` the LCA; else propagate the non-null side.",
        ],
        invariant_note="Postorder return bubbles up p, q, or their already-merged LCA from each subtree.",
        test_cases=[
            TestCaseSpec({"root": [3, 5, 1, 6, 2, 0, 8, None, None, 7, 4], "p": 5, "q": 1}, 3),
            TestCaseSpec({"root": [3, 5, 1, 6, 2, 0, 8, None, None, 7, 4], "p": 5, "q": 4}, 5),
            TestCaseSpec({"root": [1, 2], "p": 1, "q": 2}, 1, hidden=True),
        ],
    ),
    ProblemSpec(
        slug="flatten-binary-tree",
        title="Flatten Binary Tree to Right Spine",
        topic_slug="trees-bst",
        topic_label="Trees & BSTs",
        difficulty="Medium",
        entry_point="flatten",
        input_adapters={},
        output_adapter="tree_flatten",
        comparator="exact",
        optimal_time="O(n)",
        optimal_space="O(1) Morris / O(h) DFS",
        pattern_number=48,
        pattern_name="Euler Tour / Tree Flattening",
        statement_md=(
            "Flatten binary tree `root` **in place** into a right-skewed linked list following preorder "
            "traversal (`node.left = None` everywhere, `node.right` points to next preorder node)."
        ),
        constraints=["0 <= node count <= 2000"],
        starter_code="def flatten(root) -> None:\n    pass\n",
        hints=[
            "Morris `O(1)` space approach: whenever `curr.left` exists, find the rightmost node `pred` inside `curr.left`.",
            "Wire `pred.right = curr.right`, move `curr.right = curr.left`, and clear `curr.left = None`.",
            "Advance `curr = curr.right` until the entire preorder spine is flattened.",
        ],
        invariant_note="Splicing curr.right onto the rightmost leaf of curr.left preserves exact preorder sequence.",
        test_cases=[
            TestCaseSpec({"root": [1, 2, 5, 3, 4, None, 6]}, [1, 2, 3, 4, 5, 6]),
            TestCaseSpec({"root": []}, []),
            TestCaseSpec({"root": [0]}, [0], hidden=True),
        ],
    ),
    ProblemSpec(
        slug="is-graph-bipartite",
        title="Is Graph Bipartite? (2-Coloring)",
        topic_slug="graphs",
        topic_label="Graphs (BFS, DFS & DSU)",
        difficulty="Medium",
        entry_point="is_bipartite",
        input_adapters={},
        output_adapter="plain",
        comparator="exact",
        optimal_time="O(V + E)",
        optimal_space="O(V)",
        pattern_number=49,
        pattern_name="Graph Coloring / Bipartite",
        statement_md=(
            "Given undirected adjacency list `graph` on `0..n - 1` (possibly disconnected), return `True` "
            "if vertices can be partitioned into two independent sets so every edge crosses between sets."
        ),
        constraints=["1 <= len(graph) <= 100"],
        starter_code="def is_bipartite(graph: list[list[int]]) -> bool:\n    pass\n",
        hints=[
            "A graph is bipartite if and only if it is 2-colorable (contains zero odd-length cycles).",
            "Maintain `color = [0] * n` (`0` uncolored, `1` and `-1` for the two partitions) and loop over every uncolored component.",
            "During BFS/DFS from `u`, assign `color[v] = -color[u]`; if `color[v] == color[u]`, return `False`.",
        ],
        invariant_note="Every traversed edge (u, v) enforces opposite signs color[v] == -color[u].",
        test_cases=[
            TestCaseSpec({"graph": [[1, 2, 3], [0, 2], [0, 1, 3], [0, 2]]}, False),
            TestCaseSpec({"graph": [[1, 3], [0, 2], [1, 3], [0, 2]]}, True),
            TestCaseSpec({"graph": [[], [2], [1]]}, True, hidden=True),
        ],
    ),
    ProblemSpec(
        slug="shortest-path-all-nodes",
        title="Shortest Path Visiting All Nodes (Bitmask BFS)",
        topic_slug="topological-sort",
        topic_label="DAG, Shortest Path & MST",
        difficulty="Hard",
        entry_point="shortest_path_length",
        input_adapters={},
        output_adapter="plain",
        comparator="exact",
        optimal_time="O(n^2 * 2^n)",
        optimal_space="O(n * 2^n)",
        pattern_number=50,
        pattern_name="State Search (BFS + Bitmask)",
        statement_md=(
            "Given connected undirected adjacency list `graph` on `0..n - 1` (`1 <= n <= 12`), return the "
            "length of the shortest walk visiting every node (revisiting nodes and edges is permitted)."
        ),
        constraints=["1 <= n <= 12"],
        starter_code="def shortest_path_length(graph: list[list[int]]) -> int:\n    pass\n",
        hints=[
            "Plain `(node)` visited sets fail because revisiting a bridge node with a *larger* visited subset is valid.",
            "Encode state as `(u, mask)` where `mask` is an `n`-bit integer of visited vertices, targeting `full = (1 << n) - 1`.",
            "Seed multi-source BFS with `(i, 1 << i)` for all `i in 0..n - 1` simultaneously and return `steps` when `mask == full`.",
        ],
        invariant_note="Multi-source BFS over the V * 2^V state graph explores states in non-decreasing walk length.",
        test_cases=[
            TestCaseSpec({"graph": [[1, 2, 3], [0], [0], [0]]}, 4),
            TestCaseSpec({"graph": [[1], [0, 2, 4], [1, 3, 4], [2], [1, 2]]}, 4),
            TestCaseSpec({"graph": [[]]}, 0, hidden=True),
        ],
    ),
]
