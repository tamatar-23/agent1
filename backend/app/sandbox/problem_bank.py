"""Core types and base 16 problems for the 48-problem camelCase pattern bank."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(slots=True)
class TestCaseSpec:
    inputs: dict[str, Any]
    expected: Any
    explanation: str = ""
    hidden: bool = False


@dataclass(slots=True)
class ProblemSpec:
    slug: str
    title: str
    topic_slug: str
    topic_label: str
    difficulty: str
    entry_point: str
    input_adapters: dict[str, str]
    output_adapter: str
    comparator: str
    optimal_time: str
    optimal_space: str
    statement_md: str
    constraints: list[str]
    starter_code: str
    hints: list[str]
    invariant_note: str
    test_cases: list[TestCaseSpec]
    pattern_number: int = 1
    pattern_name: str = "Core Pattern"

    def to_public_dict(self) -> dict[str, Any]:
        raw = asdict(self)
        raw["sample_cases"] = [
            {"inputs": tc.inputs, "expected": tc.expected, "explanation": tc.explanation}
            for tc in self.test_cases
            if not tc.hidden
        ]
        raw["total_test_count"] = len(self.test_cases)
        raw.pop("test_cases", None)
        raw.pop("input_adapters", None)
        raw.pop("output_adapter", None)
        raw.pop("comparator", None)
        return raw


BASE_PROBLEMS: list[ProblemSpec] = [
    ProblemSpec(
        slug="two-sum",
        title="Two Sum",
        topic_slug="arrays-hashing",
        topic_label="Arrays & Hashing",
        difficulty="Easy",
        entry_point="two_sum",
        input_adapters={},
        output_adapter="plain",
        comparator="sorted_pair",
        optimal_time="O(n)",
        optimal_space="O(n)",
        pattern_number=6,
        pattern_name="Hashing / Frequency Maps",
        statement_md=(
            "Given an integer array `nums` and an integer `target`, return the indices `[i, j]` "
            "of the two distinct elements that sum to `target`.\n\n"
            "Exactly one valid pair exists for every test input, and you may not reuse the same index twice."
        ),
        constraints=[
            "2 <= len(nums) <= 10^5",
            "-10^9 <= nums[i], target <= 10^9",
            "Exactly one valid index pair exists",
        ],
        starter_code=(
            "def two_sum(nums: list[int], target: int) -> list[int]:\n"
            "    # Return [i, j] such that nums[i] + nums[j] == target\n"
            "    pass\n"
        ),
        hints=[
            "For each element `x` at index `i`, what exact value must have appeared earlier to reach `target`?",
            "Store previously visited values in a dictionary mapping `value -> index`.",
            "Check `target - x in seen` before writing `seen[x] = i` so duplicate values like `[3, 3]` work without pairing an index with itself.",
        ],
        invariant_note="Before processing index i, seen maps every value in nums[0..i-1] to its index.",
        test_cases=[
            TestCaseSpec({"nums": [2, 7, 11, 15], "target": 9}, [0, 1], "nums[0] + nums[1] == 9"),
            TestCaseSpec({"nums": [3, 2, 4], "target": 6}, [1, 2], "2 + 4 == 6"),
            TestCaseSpec({"nums": [3, 3], "target": 6}, [0, 1], "Duplicate elements at distinct indices"),
            TestCaseSpec({"nums": [-4, -1, 5, 9], "target": 1}, [0, 2], hidden=True),
            TestCaseSpec({"nums": [0, 8, -3, 0], "target": 0}, [0, 3], hidden=True),
            TestCaseSpec({"nums": [1000000000, -1000000000, 4], "target": 0}, [0, 1], hidden=True),
        ],
    ),
    ProblemSpec(
        slug="subarray-sum-equals-k",
        title="Subarray Sum Equals K",
        topic_slug="arrays-hashing",
        topic_label="Arrays & Hashing",
        difficulty="Medium",
        entry_point="subarray_sum",
        input_adapters={},
        output_adapter="plain",
        comparator="exact",
        optimal_time="O(n)",
        optimal_space="O(n)",
        pattern_number=7,
        pattern_name="Prefix Sum / Running Sum",
        statement_md=(
            "Given an integer array `nums` (which may contain negative numbers and zeros) and an "
            "integer `k`, return the total number of contiguous non-empty subarrays whose sum equals `k`."
        ),
        constraints=[
            "1 <= len(nums) <= 2 * 10^4",
            "-1000 <= nums[i] <= 1000",
            "-10^7 <= k <= 10^7",
        ],
        starter_code=(
            "def subarray_sum(nums: list[int], k: int) -> int:\n"
            "    # Count contiguous subarrays summing to k\n"
            "    pass\n"
        ),
        hints=[
            "Why does a two-pointer sliding window fail when `nums` contains negative values?",
            "Express subarray `nums[l..r]` as `prefix[r + 1] - prefix[l] == k`, so `prefix[l] == prefix[r + 1] - k`.",
            "Seed a frequency map with `{0: 1}` to account for subarrays starting at index 0.",
        ],
        invariant_note="freq[p] equals the number of prior prefix endpoints in [0..i] whose cumulative sum is p.",
        test_cases=[
            TestCaseSpec({"nums": [1, 1, 1], "k": 2}, 2, "[1,1] at indices 0..1 and 1..2"),
            TestCaseSpec({"nums": [1, 2, 3], "k": 3}, 2, "[1,2] and [3]"),
            TestCaseSpec({"nums": [1, -1, 0], "k": 0}, 3, "[1,-1], [1,-1,0], and [0]"),
            TestCaseSpec({"nums": [-1, -1, 1], "k": 0}, 1, hidden=True),
            TestCaseSpec({"nums": [0, 0, 0], "k": 0}, 6, hidden=True),
            TestCaseSpec({"nums": [5], "k": 5}, 1, hidden=True),
        ],
    ),
    ProblemSpec(
        slug="container-with-most-water",
        title="Container With Most Water",
        topic_slug="two-pointers",
        topic_label="Two Pointers",
        difficulty="Medium",
        entry_point="max_area",
        input_adapters={},
        output_adapter="plain",
        comparator="exact",
        optimal_time="O(n)",
        optimal_space="O(1)",
        pattern_number=2,
        pattern_name="Two Pointers",
        statement_md=(
            "Given an integer list `height` where `height[i]` is the vertical wall height at x-coordinate `i`, "
            "pick two walls `(i, j)` that hold the maximum area of water `(j - i) * min(height[i], height[j])`."
        ),
        constraints=[
            "2 <= len(height) <= 10^5",
            "0 <= height[i] <= 10^4",
        ],
        starter_code="def max_area(height: list[int]) -> int:\n    pass\n",
        hints=[
            "Start with the widest possible container `(left = 0, right = n - 1)`.",
            "Water height is bottlenecked by `min(height[left], height[right])`.",
            "Advancing the shorter wall is the only move capable of raising the height bottleneck as width shrinks.",
        ],
        invariant_note="All discarded pairs outside [left, right] have already been dominated by a recorded candidate.",
        test_cases=[
            TestCaseSpec({"height": [1, 8, 6, 2, 5, 4, 8, 3, 7]}, 49, "Walls at index 1 (8) and 8 (7): 7 * 7 = 49"),
            TestCaseSpec({"height": [1, 1]}, 1),
            TestCaseSpec({"height": [4, 3, 2, 1, 4]}, 16),
            TestCaseSpec({"height": [0, 2, 0]}, 0, hidden=True),
            TestCaseSpec({"height": [2, 3, 10, 5, 7, 8, 9]}, 36, hidden=True),
        ],
    ),
    ProblemSpec(
        slug="longest-unique-substring",
        title="Longest Substring Without Repeating Characters",
        topic_slug="sliding-window",
        topic_label="Sliding Window",
        difficulty="Medium",
        entry_point="length_of_longest_substring",
        input_adapters={},
        output_adapter="plain",
        comparator="exact",
        optimal_time="O(n)",
        optimal_space="O(min(n, alphabet))",
        pattern_number=1,
        pattern_name="Sliding Window",
        statement_md=(
            "Given a string `s`, return the length of the longest contiguous substring containing no duplicate characters."
        ),
        constraints=[
            "0 <= len(s) <= 5 * 10^4",
            "s consists of ASCII letters, digits, symbols, and spaces",
        ],
        starter_code="def length_of_longest_substring(s: str) -> int:\n    pass\n",
        hints=[
            "Maintain a window `[left, right]` that contains only unique characters.",
            "Map each character to its most recent index `last_seen[ch]`.",
            "When `ch` repeats inside the active window (`last_seen[ch] >= left`), jump `left = last_seen[ch] + 1`.",
        ],
        invariant_note="Every character in s[left..right] appears once, and left never moves backward.",
        test_cases=[
            TestCaseSpec({"s": "abcabcbb"}, 3, "'abc' has length 3"),
            TestCaseSpec({"s": "bbbbb"}, 1),
            TestCaseSpec({"s": "pwwkew"}, 3, "'wke' has length 3"),
            TestCaseSpec({"s": ""}, 0, hidden=True),
            TestCaseSpec({"s": "abba"}, 2, hidden=True),
            TestCaseSpec({"s": "dvdf"}, 3, hidden=True),
        ],
    ),
    ProblemSpec(
        slug="minimum-window-substring",
        title="Minimum Window Substring",
        topic_slug="sliding-window",
        topic_label="Sliding Window",
        difficulty="Hard",
        entry_point="min_window",
        input_adapters={},
        output_adapter="plain",
        comparator="exact",
        optimal_time="O(n + m)",
        optimal_space="O(alphabet)",
        pattern_number=1,
        pattern_name="Sliding Window",
        statement_md=(
            "Given strings `s` and `t`, return the shortest contiguous substring of `s` that includes every character "
            "in `t` (including multiplicity). Return `\"\"` if no valid window exists."
        ),
        constraints=[
            "1 <= len(s), len(t) <= 10^5",
            "Answer is unique whenever it exists",
        ],
        starter_code="def min_window(s: str, t: str) -> str:\n    pass\n",
        hints=[
            "Track required character deficits with `Counter(t)` and an integer `missing = len(t)`.",
            "Expand `right` until `missing == 0`, meaning `[left, right]` covers all of `t`.",
            "While `missing == 0`, update your shortest span and advance `left` until a required character falls short.",
        ],
        invariant_note="missing == 0 holds if and only if s[left..right] satisfies all frequency counts of t.",
        test_cases=[
            TestCaseSpec({"s": "ADOBECODEBANC", "t": "ABC"}, "BANC"),
            TestCaseSpec({"s": "a", "t": "a"}, "a"),
            TestCaseSpec({"s": "a", "t": "aa"}, ""),
            TestCaseSpec({"s": "aaflslflsldkalskaaa", "t": "aaa"}, "aaa", hidden=True),
            TestCaseSpec({"s": "cabwefgewcwaefgcf", "t": "cae"}, "cwae", hidden=True),
        ],
    ),
    ProblemSpec(
        slug="reverse-linked-list",
        title="Reverse Singly Linked List",
        topic_slug="linked-lists",
        topic_label="Linked Lists",
        difficulty="Easy",
        entry_point="reverse_list",
        input_adapters={"head": "list_node"},
        output_adapter="list_node",
        comparator="exact",
        optimal_time="O(n)",
        optimal_space="O(1)",
        pattern_number=14,
        pattern_name="Linked List Manipulation",
        statement_md=(
            "Given the `head` of a singly linked list (`ListNode` with `.val` and `.next`), "
            "reverse the list in place and return the new head."
        ),
        constraints=[
            "0 <= node count <= 5000",
            "-5000 <= Node.val <= 5000",
        ],
        starter_code=(
            "# class ListNode:\n"
            "#     def __init__(self, val=0, next=None):\n"
            "#         self.val = val\n"
            "#         self.next = next\n\n"
            "def reverse_list(head):\n"
            "    pass\n"
        ),
        hints=[
            "Keep two pointers: `prev = None` (already reversed prefix) and `curr = head` (remaining suffix).",
            "Save `nxt = curr.next` before redirecting `curr.next = prev`.",
            "Advance `prev = curr` and `curr = nxt` until `curr is None`.",
        ],
        invariant_note="At the start of each step, prev heads the reversed prefix and curr heads the unvisited suffix.",
        test_cases=[
            TestCaseSpec({"head": [1, 2, 3, 4, 5]}, [5, 4, 3, 2, 1]),
            TestCaseSpec({"head": [1, 2]}, [2, 1]),
            TestCaseSpec({"head": []}, []),
            TestCaseSpec({"head": [42]}, [42], hidden=True),
        ],
    ),
    ProblemSpec(
        slug="valid-parentheses",
        title="Valid Parentheses",
        topic_slug="stacks-queues",
        topic_label="Stacks & Queues",
        difficulty="Easy",
        entry_point="is_valid",
        input_adapters={},
        output_adapter="plain",
        comparator="exact",
        optimal_time="O(n)",
        optimal_space="O(n)",
        pattern_number=41,
        pattern_name="Expression Parsing / Stack",
        statement_md=(
            "Given a string `s` containing only `'('`, `')'`, `'{'`, `'}'`, `'['`, and `']'`, "
            "return `True` if every opening bracket is closed by the same bracket type in strict LIFO order."
        ),
        constraints=[
            "1 <= len(s) <= 10^4",
            "s contains only '()[]{}'",
        ],
        starter_code="def is_valid(s: str) -> bool:\n    pass\n",
        hints=[
            "The most recently opened unmatched bracket must be closed first (LIFO).",
            "Push opening brackets onto a stack; on a closing bracket, check that the stack is non-empty and its top matches.",
            "Remember to check `len(stack) == 0` at the end so unclosed openers like `'((('` return `False`.",
        ],
        invariant_note="stack stores all currently open brackets in exact nesting order.",
        test_cases=[
            TestCaseSpec({"s": "()[]{}"}, True),
            TestCaseSpec({"s": "(]"}, False),
            TestCaseSpec({"s": "([])"}, True),
            TestCaseSpec({"s": "((("}, False, hidden=True),
            TestCaseSpec({"s": "]"}, False, hidden=True),
            TestCaseSpec({"s": "{[()()]}"}, True, hidden=True),
        ],
    ),
    ProblemSpec(
        slug="daily-temperatures",
        title="Daily Temperatures",
        topic_slug="stacks-queues",
        topic_label="Stacks & Queues",
        difficulty="Medium",
        entry_point="daily_temperatures",
        input_adapters={},
        output_adapter="plain",
        comparator="exact",
        optimal_time="O(n)",
        optimal_space="O(n)",
        pattern_number=9,
        pattern_name="Monotonic Stack",
        statement_md=(
            "Given daily `temperatures`, return an array `answer` where `answer[i]` is the number of days "
            "you have to wait after day `i` to observe a strictly warmer temperature, or `0` if none exists."
        ),
        constraints=[
            "1 <= len(temperatures) <= 10^5",
            "30 <= temperatures[i] <= 100",
        ],
        starter_code="def daily_temperatures(temperatures: list[int]) -> list[int]:\n    pass\n",
        hints=[
            "Which unresolved past days get resolved the moment today's temperature `t` arrives?",
            "Maintain a stack of day indices with monotonically non-increasing temperatures.",
            "While `temperatures[stack[-1]] < t`, pop `prev` and set `answer[prev] = i - prev`.",
        ],
        invariant_note="Indices on the stack always have temperatures[i_1] >= temperatures[i_2] >= ... from bottom to top.",
        test_cases=[
            TestCaseSpec({"temperatures": [73, 74, 75, 71, 69, 72, 76, 73]}, [1, 1, 4, 2, 1, 1, 0, 0]),
            TestCaseSpec({"temperatures": [30, 40, 50, 60]}, [1, 1, 1, 0]),
            TestCaseSpec({"temperatures": [30, 60, 90]}, [1, 1, 0]),
            TestCaseSpec({"temperatures": [80, 80, 80]}, [0, 0, 0], hidden=True),
            TestCaseSpec({"temperatures": [90, 80, 70, 95]}, [3, 2, 1, 0], hidden=True),
        ],
    ),
    ProblemSpec(
        slug="binary-tree-level-order",
        title="Binary Tree Level Order Traversal",
        topic_slug="trees-bst",
        topic_label="Trees & BSTs",
        difficulty="Medium",
        entry_point="level_order",
        input_adapters={"root": "tree_node"},
        output_adapter="plain",
        comparator="exact",
        optimal_time="O(n)",
        optimal_space="O(w)",
        pattern_number=16,
        pattern_name="Tree BFS / Level Order",
        statement_md=(
            "Given the `root` of a binary tree (`TreeNode` with `.val`, `.left`, `.right`), "
            "return the level-order traversal of its node values grouped level by level from left to right."
        ),
        constraints=[
            "0 <= node count <= 2000",
            "-1000 <= Node.val <= 1000",
        ],
        starter_code=(
            "# class TreeNode:\n"
            "#     def __init__(self, val=0, left=None, right=None):\n"
            "#         self.val = val\n"
            "#         self.left = left\n"
            "#         self.right = right\n\n"
            "def level_order(root) -> list[list[int]]:\n"
            "    pass\n"
        ),
        hints=[
            "Handle `root is None` immediately by returning `[]`.",
            "Use `collections.deque([root])` for FIFO breadth-first traversal.",
            "Snapshot `level_size = len(queue)` at the start of each outer loop iteration to isolate one depth layer.",
        ],
        invariant_note="At the start of depth d, the deque holds every non-null node at depth d from left to right.",
        test_cases=[
            TestCaseSpec({"root": [3, 9, 20, None, None, 15, 7]}, [[3], [9, 20], [15, 7]]),
            TestCaseSpec({"root": [1]}, [[1]]),
            TestCaseSpec({"root": []}, []),
            TestCaseSpec({"root": [1, 2, None, 3, None, 4]}, [[1], [2], [3], [4]], hidden=True),
        ],
    ),
    ProblemSpec(
        slug="validate-binary-search-tree",
        title="Validate Binary Search Tree",
        topic_slug="trees-bst",
        topic_label="Trees & BSTs",
        difficulty="Medium",
        entry_point="is_valid_bst",
        input_adapters={"root": "tree_node"},
        output_adapter="plain",
        comparator="exact",
        optimal_time="O(n)",
        optimal_space="O(h)",
        pattern_number=17,
        pattern_name="BST Problems",
        statement_md=(
            "Given the `root` of a binary tree, determine whether it is a strictly valid Binary Search Tree "
            "(all keys in `node.left` are `< node.val`, and all keys in `node.right` are `> node.val`)."
        ),
        constraints=[
            "1 <= node count <= 10^4",
            "-2^31 <= Node.val <= 2^31 - 1",
        ],
        starter_code="def is_valid_bst(root) -> bool:\n    pass\n",
        hints=[
            "Why does `[5, 4, 6, null, null, 3, 7]` fail even though `3 < 6 < 7` holds locally at node `6`?",
            "Pass open interval bounds `(low, high)` down every recursive call.",
            "Going left tightens `high = node.val`; going right tightens `low = node.val`.",
        ],
        invariant_note="Every node in subtree(u) must lie strictly inside the ancestor-imposed open interval (low, high).",
        test_cases=[
            TestCaseSpec({"root": [2, 1, 3]}, True),
            TestCaseSpec({"root": [5, 1, 4, None, None, 3, 6]}, False),
            TestCaseSpec({"root": [2, 2, 2]}, False, "Strict inequality required"),
            TestCaseSpec({"root": [5, 4, 6, None, None, 3, 7]}, False, hidden=True),
            TestCaseSpec({"root": [2147483647]}, True, hidden=True),
        ],
    ),
    ProblemSpec(
        slug="koko-eating-bananas",
        title="Koko Eating Bananas",
        topic_slug="binary-search",
        topic_label="Binary Search & Divide-Conquer",
        difficulty="Medium",
        entry_point="min_eating_speed",
        input_adapters={},
        output_adapter="plain",
        comparator="exact",
        optimal_time="O(n log(max(piles)))",
        optimal_space="O(1)",
        pattern_number=5,
        pattern_name="Binary Search on Answer",
        statement_md=(
            "Given banana `piles` and `h` total hours, find the minimum integer eating speed `k` (bananas/hour) "
            "such that all piles can be finished within `h` hours (`ceil(pile / k)` hours per pile)."
        ),
        constraints=[
            "1 <= len(piles) <= 10^4",
            "len(piles) <= h <= 10^9",
            "1 <= piles[i] <= 10^9",
        ],
        starter_code="def min_eating_speed(piles: list[int], h: int) -> int:\n    pass\n",
        hints=[
            "If speed `k` finishes within `h` hours, any speed `k' > k` also finishes within `h` hours (monotonic predicate).",
            "Search `k` over `[1, max(piles)]` using integer ceiling `(p + k - 1) // k`.",
            "When `feasible(mid)` is True, keep `mid` in range with `hi = mid`; otherwise `lo = mid + 1`.",
        ],
        invariant_note="hi is always a known feasible speed, and all speeds < lo are proven infeasible.",
        test_cases=[
            TestCaseSpec({"piles": [3, 6, 7, 11], "h": 8}, 4),
            TestCaseSpec({"piles": [30, 11, 23, 4, 20], "h": 5}, 30),
            TestCaseSpec({"piles": [30, 11, 23, 4, 20], "h": 6}, 23),
            TestCaseSpec({"piles": [1000000000], "h": 2}, 500000000, hidden=True),
            TestCaseSpec({"piles": [1, 1, 1, 999999999], "h": 10}, 142857143, hidden=True),
        ],
    ),
    ProblemSpec(
        slug="top-k-frequent-elements",
        title="Top K Frequent Elements",
        topic_slug="heaps",
        topic_label="Heaps & Priority Queues",
        difficulty="Medium",
        entry_point="top_k_frequent",
        input_adapters={},
        output_adapter="plain",
        comparator="set_unordered",
        optimal_time="O(n log k)",
        optimal_space="O(n)",
        pattern_number=11,
        pattern_name="Heap / Top K",
        statement_md=(
            "Given an integer array `nums` and an integer `k`, return the `k` most frequent elements in any order."
        ),
        constraints=[
            "1 <= len(nums) <= 10^5",
            "1 <= k <= number of distinct elements",
            "Top-k set is guaranteed unique",
        ],
        starter_code="def top_k_frequent(nums: list[int], k: int) -> list[int]:\n    pass\n",
        hints=[
            "Count element frequencies first in `O(n)` using `collections.Counter`.",
            "Use a min-heap of bounded size `k` storing `(freq, value)` pairs (or bucket sort indexed by frequency `1..n`).",
            "Whenever `len(heap) > k`, `heappop` evicts the least frequent element seen so far.",
        ],
        invariant_note="After scanning m distinct keys, the size-k min-heap holds the k highest-frequency keys among those m.",
        test_cases=[
            TestCaseSpec({"nums": [1, 1, 1, 2, 2, 3], "k": 2}, [1, 2]),
            TestCaseSpec({"nums": [1], "k": 1}, [1]),
            TestCaseSpec({"nums": [4, 1, -1, 2, -1, 2, 3], "k": 2}, [-1, 2]),
            TestCaseSpec({"nums": [5, 5, 5, 6, 6, 7], "k": 1}, [5], hidden=True),
        ],
    ),
    ProblemSpec(
        slug="number-of-islands",
        title="Number of Islands",
        topic_slug="graphs",
        topic_label="Graphs (BFS, DFS & DSU)",
        difficulty="Medium",
        entry_point="num_islands",
        input_adapters={},
        output_adapter="plain",
        comparator="exact",
        optimal_time="O(R * C)",
        optimal_space="O(R * C)",
        pattern_number=20,
        pattern_name="Graph BFS / DFS",
        statement_md=(
            "Given a 2D `grid` of `'1'` (land) and `'0'` (water), return the number of connected islands "
            "(4-directionally adjacent horizontal and vertical land cells)."
        ),
        constraints=[
            "1 <= rows, cols <= 300",
            "grid[r][c] is '0' or '1'",
        ],
        starter_code="def num_islands(grid: list[list[str]]) -> int:\n    pass\n",
        hints=[
            "Each unvisited `'1'` cell discovers exactly one new connected component.",
            "Launch iterative DFS or `deque` BFS from that `'1'` to mark every reachable land cell in its island.",
            "Mark neighbors visited at push/enqueue time so cells are never queued multiple times.",
        ],
        invariant_note="Every '1' belonging to an already-counted island is marked visited before the outer scan advances.",
        test_cases=[
            TestCaseSpec(
                {
                    "grid": [
                        ["1", "1", "1", "1", "0"],
                        ["1", "1", "0", "1", "0"],
                        ["1", "1", "0", "0", "0"],
                        ["0", "0", "0", "0", "0"],
                    ]
                },
                1,
            ),
            TestCaseSpec(
                {
                    "grid": [
                        ["1", "1", "0", "0", "0"],
                        ["1", "1", "0", "0", "0"],
                        ["0", "0", "1", "0", "0"],
                        ["0", "0", "0", "1", "1"],
                    ]
                },
                3,
            ),
            TestCaseSpec({"grid": [["0", "0"], ["0", "0"]]}, 0, hidden=True),
            TestCaseSpec({"grid": [["1", "0", "1"], ["0", "1", "0"], ["1", "0", "1"]]}, 5, hidden=True),
        ],
    ),
    ProblemSpec(
        slug="course-schedule-order",
        title="Course Schedule II (Topological Order)",
        topic_slug="topological-sort",
        topic_label="DAG, Shortest Path & MST",
        difficulty="Medium",
        entry_point="find_order",
        input_adapters={},
        output_adapter="plain",
        comparator="valid_topo_order",
        optimal_time="O(V + E)",
        optimal_space="O(V + E)",
        pattern_number=21,
        pattern_name="Topological Sort / DAG",
        statement_md=(
            "Given `num_courses` labeled `0..num_courses - 1` and `prerequisites` pairs `[a, b]` meaning course `b` "
            "must be taken before course `a`, return any valid course ordering, or `[]` if a cycle makes completion impossible."
        ),
        constraints=[
            "1 <= num_courses <= 2000",
            "0 <= len(prerequisites) <= 5000",
        ],
        starter_code="def find_order(num_courses: int, prerequisites: list[list[int]]) -> list[int]:\n    pass\n",
        hints=[
            "Build directed edges `b -> a` and track `indegree[a]` (unsatisfied prerequisites count).",
            "Seed a queue with all courses having `indegree == 0` (Kahn's algorithm).",
            "If the resulting order contains fewer than `num_courses` vertices, a cycle blocked the remaining courses; return `[]`.",
        ],
        invariant_note="A course enters the queue only after every direct prerequisite has already been appended to order.",
        test_cases=[
            TestCaseSpec({"num_courses": 2, "prerequisites": [[1, 0]]}, [0, 1]),
            TestCaseSpec({"num_courses": 4, "prerequisites": [[1, 0], [2, 0], [3, 1], [3, 2]]}, [0, 1, 2, 3]),
            TestCaseSpec({"num_courses": 2, "prerequisites": [[1, 0], [0, 1]]}, []),
            TestCaseSpec({"num_courses": 1, "prerequisites": []}, [0], hidden=True),
            TestCaseSpec({"num_courses": 3, "prerequisites": [[1, 0], [2, 1], [0, 2]]}, [], hidden=True),
        ],
    ),
    ProblemSpec(
        slug="merge-intervals",
        title="Merge Overlapping Intervals",
        topic_slug="backtracking-greedy",
        topic_label="Backtracking, Intervals & Greedy",
        difficulty="Medium",
        entry_point="merge",
        input_adapters={},
        output_adapter="plain",
        comparator="exact",
        optimal_time="O(n log n)",
        optimal_space="O(n)",
        pattern_number=12,
        pattern_name="Intervals",
        statement_md=(
            "Given a collection of closed `intervals` `[start, end]`, merge all overlapping intervals "
            "and return an array of mutually disjoint intervals sorted by start."
        ),
        constraints=[
            "1 <= len(intervals) <= 10^4",
            "0 <= start <= end <= 10^4",
        ],
        starter_code="def merge(intervals: list[list[int]]) -> list[list[int]]:\n    pass\n",
        hints=[
            "Sort intervals ascending by `start` coordinate first.",
            "Compare each `[start, end]` against the last merged interval `merged[-1]`.",
            "If `start <= merged[-1][1]`, extend `merged[-1][1] = max(merged[-1][1], end)` (don't overwrite with a smaller nested `end`).",
        ],
        invariant_note="merged contains pairwise disjoint sorted intervals covering all processed input intervals.",
        test_cases=[
            TestCaseSpec({"intervals": [[1, 3], [2, 6], [8, 10], [15, 18]]}, [[1, 6], [8, 10], [15, 18]]),
            TestCaseSpec({"intervals": [[1, 4], [4, 5]]}, [[1, 5]]),
            TestCaseSpec({"intervals": [[1, 10], [2, 4], [5, 7]]}, [[1, 10]], "Nested intervals"),
            TestCaseSpec({"intervals": [[5, 6], [1, 2], [2, 5]]}, [[1, 6]], hidden=True),
        ],
    ),
    ProblemSpec(
        slug="coin-change",
        title="Coin Change (Minimum Coins)",
        topic_slug="dynamic-programming",
        topic_label="Dynamic Programming",
        difficulty="Medium",
        entry_point="coin_change",
        input_adapters={},
        output_adapter="plain",
        comparator="exact",
        optimal_time="O(amount * len(coins))",
        optimal_space="O(amount)",
        pattern_number=30,
        pattern_name="1D & Sequence DP",
        statement_md=(
            "Given integer coin denominations `coins` (infinite supply of each) and total `amount`, "
            "return the fewest coins needed to make up `amount`, or `-1` if impossible."
        ),
        constraints=[
            "1 <= len(coins) <= 12",
            "1 <= coins[i] <= 2^31 - 1",
            "0 <= amount <= 10^4",
        ],
        starter_code="def coin_change(coins: list[int], amount: int) -> int:\n    pass\n",
        hints=[
            "Why does picking the largest coin greedily fail on `coins = [1, 3, 4], amount = 6`?",
            "Define `dp[a]` as the minimum coins needed to form exact sum `a`, with `dp[0] = 0` and sentinel `amount + 1`.",
            "Transition: `dp[a] = min(dp[a], dp[a - c] + 1)` for every coin `c <= a`.",
        ],
        invariant_note="Before computing dp[a], dp[0..a-1] hold exact optimal coin counts (or sentinel amount+1 if unreachable).",
        test_cases=[
            TestCaseSpec({"coins": [1, 2, 5], "amount": 11}, 3, "5 + 5 + 1"),
            TestCaseSpec({"coins": [2], "amount": 3}, -1),
            TestCaseSpec({"coins": [1], "amount": 0}, 0),
            TestCaseSpec({"coins": [1, 3, 4], "amount": 6}, 2, hidden=True),
            TestCaseSpec({"coins": [186, 419, 83, 408], "amount": 6249}, 20, hidden=True),
        ],
    ),
]


def _assemble_all_problems() -> list[ProblemSpec]:
    from app.sandbox.problem_bank_patterns_a import EXTRA_PROBLEMS_A
    from app.sandbox.problem_bank_patterns_b import EXTRA_PROBLEMS_B
    from app.sandbox.problem_bank_patterns_c import EXTRA_PROBLEMS_C

    combined = [*BASE_PROBLEMS, *EXTRA_PROBLEMS_A, *EXTRA_PROBLEMS_B, *EXTRA_PROBLEMS_C]
    return sorted(combined, key=lambda p: (p.pattern_number, p.slug))


PROBLEMS: list[ProblemSpec] = []
PROBLEM_MAP: dict[str, ProblemSpec] = {}


def _ensure_loaded() -> None:
    if not PROBLEMS:
        assembled = _assemble_all_problems()
        PROBLEMS.extend(assembled)
        for p in assembled:
            PROBLEM_MAP[p.slug] = p


_ensure_loaded()


def get_problem(slug: str) -> ProblemSpec | None:
    """Return problem specification by slug."""
    _ensure_loaded()
    return PROBLEM_MAP.get(slug)


def list_public_problems() -> list[dict[str, Any]]:
    """Return public metadata for all curated studio problems."""
    _ensure_loaded()
    return [p.to_public_dict() for p in PROBLEMS]
