"""Lessons 11 to 14: bisect/math, Recursion & @cache, ListNode Pointers, and TreeNode DFS."""

from __future__ import annotations

from app.learn.types import FlowEdge, FlowNode, FlowStep, LearnLesson
from app.sandbox.problem_bank import TestCaseSpec

LESSONS_PART_C: list[LearnLesson] = [
    LearnLesson(
        number=11,
        slug="bisect-and-math",
        track_slug="dsa-stdlib",
        track_title="Track 3: Python DSA Standard Library",
        title="bisect & math: Binary Search Boundaries & Infinity",
        subtitle="Count sorted ranges in O(log n) with bisect_left and bisect_right.",
        library_focus="bisect, math, float('inf')",
        reading_minutes=4,
        guide_md=(
            "### `bisect_left` vs `bisect_right` on sorted lists\n"
            "Python's `bisect` module runs tested `O(log n)` binary search in C:\n"
            "- `bisect_left(arr, x)` returns the **first index** where `arr[i] >= x`.\n"
            "- `bisect_right(arr, x)` returns the **first index** where `arr[i] > x`.\n"
            "- Subtracting `bisect_right(arr, hi) - bisect_left(arr, lo)` counts how many elements lie in `[lo, hi]` "
            "in `O(log n)` time!\n\n"
            "### `math` & unbounded sentinels\n"
            "- `float('inf')` and `float('-inf')` act as safe initial values for running minimums and maximums.\n"
            "- `math.gcd(a, b)` computes greatest common divisor; `(a + b - 1) // b` computes exact integer ceiling."
        ),
        return_pattern_note=(
            "`bisect_right(nums, hi) - bisect_left(nums, lo)` returns an `int` count directly in `O(log n)` even "
            "when `lo` or `hi` are absent from `nums`."
        ),
        flow_nodes=[
            FlowNode("arr", "Sorted Array", "[1, 2, 2, 4, 7, 9]", 85, 95),
            FlowNode("left", "bisect_left(arr, 2)", "left_idx = 1", 275, 55),
            FlowNode("right", "bisect_right(arr, 5)", "right_idx = 4", 275, 140),
            FlowNode("diff", "right_idx - left_idx", "4 - 1 = 3 items", 535, 95),
        ],
        flow_edges=[
            FlowEdge("arr", "left", "first >= lo"),
            FlowEdge("arr", "right", "first > hi"),
            FlowEdge("left", "diff", "subtract"),
            FlowEdge("right", "diff", "subtract"),
        ],
        flow_steps=[
            FlowStep(
                title="Find lower boundary with bisect_left",
                active_node="left",
                code_line="left_idx = bisect_left(nums, lo)  # lo = 2",
                memory_state={"nums": "[1, 2, 2, 4, 7, 9]", "left_idx": "1"},
                return_preview="(start index 1)",
                caption="Index 1 is the leftmost position with value `>= 2`.",
            ),
            FlowStep(
                title="Find upper boundary with bisect_right",
                active_node="right",
                code_line="right_idx = bisect_right(nums, hi)  # hi = 5",
                memory_state={"nums": "[1, 2, 2, 4, 7, 9]", "right_idx": "4"},
                return_preview="(stop index 4)",
                caption="Index 4 (`val = 7`) is the first position strictly `> 5`.",
            ),
            FlowStep(
                title="Return half-open slice length",
                active_node="diff",
                code_line="return right_idx - left_idx",
                memory_state={"slice": "nums[1:4] == [2, 2, 4]", "count": "3"},
                return_preview="3",
                caption="Indices `1, 2, 3` hold `[2, 2, 4]`, giving count `4 - 1 == 3` in O(log n).",
            ),
        ],
        drill_prompt=(
            "Using `from bisect import bisect_left, bisect_right`, write `count_in_range(nums, lo, hi)` for a "
            "sorted list `nums` that returns how many elements satisfy `lo <= x <= hi` in `O(log n)` time."
        ),
        entry_point="count_in_range",
        starter_code=(
            "from bisect import bisect_left, bisect_right\n\n"
            "def count_in_range(nums: list[int], lo: int, hi: int) -> int:\n"
            "    # Return count of elements in [lo, hi] using bisect_right and bisect_left\n"
            "    pass\n"
        ),
        reference_solution=(
            "from bisect import bisect_left, bisect_right\n\n"
            "def count_in_range(nums: list[int], lo: int, hi: int) -> int:\n"
            "    if lo > hi:\n"
            "        return 0\n"
            "    return bisect_right(nums, hi) - bisect_left(nums, lo)\n"
        ),
        solution_hint="Guard `if lo > hi: return 0`, then `return bisect_right(nums, hi) - bisect_left(nums, lo)`.",
        test_cases=[
            TestCaseSpec({"nums": [1, 2, 2, 4, 7, 9], "lo": 2, "hi": 5}, 3, "Matches [2, 2, 4]"),
            TestCaseSpec({"nums": [1, 3, 5, 7], "lo": 8, "hi": 10}, 0, "Range above all items -> 0"),
            TestCaseSpec({"nums": [2, 2, 2], "lo": 2, "hi": 2}, 3, "All duplicates counted accurately", hidden=True),
        ],
        next_studio_problem_slug="koko-eating-bananas",
        next_studio_problem_title="Koko Eating Bananas",
    ),
    LearnLesson(
        number=12,
        slug="recursion-and-cache",
        track_slug="dsa-stdlib",
        track_title="Track 3: Python DSA Standard Library",
        title="Recursion Call Stacks & @functools.cache",
        subtitle="Turn exponential O(2^n) recursion trees into linear O(n) top-down DP.",
        library_focus="functools.cache",
        reading_minutes=5,
        guide_md=(
            "### Every recursive function needs 2 parts\n"
            "1. **Base case**: the smallest input whose answer is known immediately (`if i <= 1: return 1`).\n"
            "2. **Shrinking step**: calling itself on strictly smaller arguments and combining the returned values.\n\n"
            "### `@functools.cache` memoizes overlapping subproblems\n"
            "Naive `ways(n) = ways(n - 1) + ways(n - 2)` recomputes the same `ways(k)` millions of times (`O(2^n)`). "
            "Decorating an inner helper with `@cache` stores each `(args) -> return_value` in a hash table "
            "automatically, collapsing runtime to `O(n)`:\n"
            "```python\n"
            "from functools import cache\n\n"
            "def climb(n: int) -> int:\n"
            "    @cache\n"
            "    def dfs(rem: int) -> int:\n"
            "        if rem <= 1:\n"
            "            return 1\n"
            "        return dfs(rem - 1) + dfs(rem - 2)\n"
            "    return dfs(n)\n"
            "```"
        ),
        return_pattern_note=(
            "Define `@cache def dfs(...)` *inside* the outer solution function so the memo table starts fresh on "
            "each test case, then `return dfs(initial_state)`."
        ),
        flow_nodes=[
            FlowNode("call", "dfs(rem)", "Check @cache table", 85, 95),
            FlowNode("base", "Base Case", "rem == 0 -> return 1", 275, 50),
            FlowNode("rec", "Subproblem Sum", "dfs(rem-1) + dfs(rem-2) + dfs(rem-3)", 315, 145),
            FlowNode("memo", "Memoize & Return", "cache[rem] = total", 560, 95),
        ],
        flow_edges=[
            FlowEdge("call", "base", "rem <= 0"),
            FlowEdge("call", "rec", "cache miss"),
            FlowEdge("base", "memo", "base value"),
            FlowEdge("rec", "memo", "store result"),
        ],
        flow_steps=[
            FlowStep(
                title="Base cases terminate recursion",
                active_node="base",
                code_line="if rem == 0: return 1; if rem < 0: return 0",
                memory_state={"dfs(0)": "1", "dfs(-1)": "0"},
                return_preview="1 (exact landing)",
                caption="Landing on 0 counts 1 valid path; overshooting below 0 counts 0 paths.",
            ),
            FlowStep(
                title="Combine 1, 2, or 3 step choices",
                active_node="rec",
                code_line="return dfs(rem - 1) + dfs(rem - 2) + dfs(rem - 3)",
                memory_state={"rem": "3", "sum": "dfs(2) + dfs(1) + dfs(0) == 2 + 1 + 1"},
                return_preview="4",
                caption="Each recursive call returns an integer count that `+` sums upward.",
            ),
            FlowStep(
                title="@cache reuses solved states in O(1)",
                active_node="memo",
                code_line="# dfs(4) reads cached dfs(3), dfs(2), dfs(1)",
                memory_state={"cache": "{0:1, 1:1, 2:2, 3:4, 4:7}"},
                return_preview="7",
                caption="Every state `0..n` executes once, running in O(n) time instead of O(3^n).",
            ),
        ],
        drill_prompt=(
            "Using `from functools import cache`, write `tribonacci_steps(n)` returning the number of distinct ways "
            "to climb `n` stairs when each move can take `1`, `2`, or `3` steps (`n == 0` has `1` way)."
        ),
        entry_point="tribonacci_steps",
        starter_code=(
            "from functools import cache\n\n"
            "def tribonacci_steps(n: int) -> int:\n"
            "    # Write an inner @cache helper dfs(rem) and return dfs(n)\n"
            "    pass\n"
        ),
        reference_solution=(
            "from functools import cache\n\n"
            "def tribonacci_steps(n: int) -> int:\n"
            "    @cache\n"
            "    def dfs(rem: int) -> int:\n"
            "        if rem == 0:\n"
            "            return 1\n"
            "        if rem < 0:\n"
            "            return 0\n"
            "        return dfs(rem - 1) + dfs(rem - 2) + dfs(rem - 3)\n\n"
            "    return dfs(n)\n"
        ),
        solution_hint="Inside `tribonacci_steps`, decorate `@cache def dfs(rem):`, return `1` if `rem == 0`, `0` if `rem < 0`, else `dfs(rem-1) + dfs(rem-2) + dfs(rem-3)`.",
        test_cases=[
            TestCaseSpec({"n": 4}, 7, "Ways for n=4: (1+1+1+1), (1+1+2), (1+2+1), (2+1+1), (2+2), (1+3), (3+1)"),
            TestCaseSpec({"n": 0}, 1, "Zero stairs = 1 empty path"),
            TestCaseSpec({"n": 20}, 121415, "Fast O(n) with @cache", hidden=True),
        ],
        next_studio_problem_slug="coin-change",
        next_studio_problem_title="Coin Change (Minimum Coins)",
    ),
    LearnLesson(
        number=13,
        slug="listnode-pointers",
        track_slug="nodes-and-pointers",
        track_title="Track 4: Linked Nodes & Recursive Trees",
        title="Singly Linked Lists (ListNode) & Dummy Heads",
        subtitle="Rewire .next references cleanly using a sentinel dummy node.",
        library_focus="class ListNode(val, next)",
        reading_minutes=5,
        guide_md=(
            "### What is a `ListNode`?\n"
            "Unlike a Python `list`, a linked list stores each item inside a tiny object with two attributes:\n"
            "```python\n"
            "class ListNode:\n"
            "    def __init__(self, val=0, next=None):\n"
            "        self.val = val\n"
            "        self.next = next   # Points to the next ListNode or None\n"
            "```\n\n"
            "### The `dummy` sentinel pattern\n"
            "When deleting or building nodes, the original `head` itself might be removed! Creating "
            "`dummy = ListNode(0, head)` gives you a permanent anchor before the real head:\n"
            "```python\n"
            "dummy = ListNode(0)\n"
            "tail = dummy\n"
            "# attach kept nodes with tail.next = ListNode(curr.val); tail = tail.next\n"
            "return dummy.next   # Always points to the real new head (or None)!\n"
            "```"
        ),
        return_pattern_note=(
            "Linked list functions return the `ListNode | None` head of the resulting chain via `return dummy.next`."
        ),
        flow_nodes=[
            FlowNode("dum", "dummy = ListNode(0)", "Anchor before head", 85, 95),
            FlowNode("walk", "while curr is not None", "Inspect curr.val", 275, 95),
            FlowNode("wire", "tail.next = curr", "Skip or link node", 450, 95),
            FlowNode("ret", "return dummy.next", "New head pointer", 585, 95),
        ],
        flow_edges=[
            FlowEdge("dum", "walk", "curr = head"),
            FlowEdge("walk", "wire", "keep val != target"),
            FlowEdge("wire", "ret", "curr is None"),
        ],
        flow_steps=[
            FlowStep(
                title="Anchor chain with dummy node",
                active_node="dum",
                code_line="dummy = ListNode(0, head); prev = dummy",
                memory_state={"dummy.next": "1 -> 6 -> 3", "prev": "dummy"},
                return_preview="(anchored)",
                caption="Even if the first node `1` gets removed, `dummy` stays valid.",
            ),
            FlowStep(
                title="Bypass matching node by rewiring .next",
                active_node="wire",
                code_line="if curr.val == target: prev.next = curr.next",
                memory_state={"target": "6", "prev.val": "1", "prev.next": "3"},
                return_preview="(unlinked 6)",
                caption="Pointing `1.next` directly to `3` removes `6` in O(1) without shifting arrays.",
            ),
            FlowStep(
                title="Return dummy.next as new head",
                active_node="ret",
                code_line="return dummy.next",
                memory_state={"returned_chain": "1 -> 3 -> None"},
                return_preview="[1, 3]",
                caption="If every node was deleted, `dummy.next` cleanly returns `None`.",
            ),
        ],
        drill_prompt=(
            "Write `remove_target_nodes(head, target)` (`ListNode` is preloaded) that removes every node with "
            "`node.val == target` using a `dummy = ListNode(0, head)` sentinel and returns `dummy.next`."
        ),
        entry_point="remove_target_nodes",
        input_adapters={"head": "list_node"},
        output_adapter="list_node",
        starter_code=(
            "def remove_target_nodes(head: ListNode | None, target: int) -> ListNode | None:\n"
            "    # Use dummy = ListNode(0, head), bypass nodes with val == target, return dummy.next\n"
            "    pass\n"
        ),
        reference_solution=(
            "def remove_target_nodes(head: ListNode | None, target: int) -> ListNode | None:\n"
            "    dummy = ListNode(0, head)\n"
            "    prev = dummy\n"
            "    curr = head\n"
            "    while curr is not None:\n"
            "        if curr.val == target:\n"
            "            prev.next = curr.next\n"
            "        else:\n"
            "            prev = curr\n"
            "        curr = curr.next\n"
            "    return dummy.next\n"
        ),
        solution_hint="Set `dummy = ListNode(0, head)`, `prev = dummy`, `curr = head`. When `curr.val == target` set `prev.next = curr.next`; else `prev = curr`. Advance `curr = curr.next` and `return dummy.next`.",
        test_cases=[
            TestCaseSpec({"head": [6, 1, 6, 3, 6], "target": 6}, [1, 3], "Deletes head, middle, and tail matches"),
            TestCaseSpec({"head": [7, 7], "target": 7}, [], "All nodes deleted -> None ([])"),
            TestCaseSpec({"head": [], "target": 1}, [], "Empty list -> None", hidden=True),
        ],
        next_studio_problem_slug="reverse-linked-list",
        next_studio_problem_title="Reverse Singly Linked List",
    ),
    LearnLesson(
        number=14,
        slug="treenode-recursion",
        track_slug="nodes-and-pointers",
        track_title="Track 4: Linked Nodes & Recursive Trees",
        title="Binary Trees (TreeNode) & Subtree Return Values",
        subtitle="Solve whole trees in 5 lines by combining left and right return values.",
        library_focus="class TreeNode(val, left, right)",
        reading_minutes=5,
        guide_md=(
            "### Thinking in subtrees\n"
            "Each node in a binary tree holds `val`, `left`, and `right`:\n"
            "```python\n"
            "class TreeNode:\n"
            "    def __init__(self, val=0, left=None, right=None):\n"
            "        self.val = val\n"
            "        self.left = left\n"
            "        self.right = right\n"
            "```\n\n"
            "### The 3-line bottom-up DFS template\n"
            "Instead of manually tracking a giant stack, ask: *\"If I already have the answer for `root.left` and "
            "`root.right`, how do I compute the answer for `root`?\"*\n"
            "```python\n"
            "def max_depth(root: TreeNode | None) -> int:\n"
            "    if root is None:\n"
            "        return 0\n"
            "    return 1 + max(max_depth(root.left), max_depth(root.right))\n"
            "```"
        ),
        return_pattern_note=(
            "`if root is None: return 0` handles missing children cleanly so parent nodes can safely add or compare "
            "`dfs(root.left)` and `dfs(root.right)`."
        ),
        flow_nodes=[
            FlowNode("null", "Base: root is None", "return 0", 90, 50),
            FlowNode("left", "dfs(root.left)", "left subtree sum", 250, 140),
            FlowNode("right", "dfs(root.right)", "right subtree sum", 420, 140),
            FlowNode("comb", "Combine at root", "val + left + right", 575, 95),
        ],
        flow_edges=[
            FlowEdge("null", "comb", "0 for empty child"),
            FlowEdge("left", "comb", "left total"),
            FlowEdge("right", "comb", "right total"),
        ],
        flow_steps=[
            FlowStep(
                title="Empty child returns identity 0",
                active_node="null",
                code_line="if root is None: return 0",
                memory_state={"root": "None", "returned": "0"},
                return_preview="0",
                caption="Returning `0` for `None` means leaf nodes need zero extra `if root.left:` checks.",
            ),
            FlowStep(
                title="Evaluate left and right subtrees",
                active_node="left",
                code_line="left_sum = tree_sum(root.left); right_sum = tree_sum(root.right)",
                memory_state={"root.val": "10", "left_sum": "5", "right_sum": "15"},
                return_preview="(subtrees solved)",
                caption="Leaves `(5)` and `(15)` return `5 + 0 + 0` and `15 + 0 + 0` to root `10`.",
            ),
            FlowStep(
                title="Combine and return upward",
                active_node="comb",
                code_line="return root.val + left_sum + right_sum",
                memory_state={"expression": "10 + 5 + 15"},
                return_preview="30",
                caption="Root adds its own value to both subtree totals and returns `30`.",
            ),
        ],
        drill_prompt=(
            "Write `count_leaves(root)` (`TreeNode` is preloaded) that returns the number of **leaf nodes** "
            "(nodes where both `root.left is None` and `root.right is None`) in the binary tree."
        ),
        entry_point="count_leaves",
        input_adapters={"root": "tree_node"},
        starter_code=(
            "def count_leaves(root: TreeNode | None) -> int:\n"
            "    # Return 0 for None, 1 for a leaf node, or count_leaves(left) + count_leaves(right)\n"
            "    pass\n"
        ),
        reference_solution=(
            "def count_leaves(root: TreeNode | None) -> int:\n"
            "    if root is None:\n"
            "        return 0\n"
            "    if root.left is None and root.right is None:\n"
            "        return 1\n"
            "    return count_leaves(root.left) + count_leaves(root.right)\n"
        ),
        solution_hint="Check `if root is None: return 0`, then `if root.left is None and root.right is None: return 1`, else `return count_leaves(root.left) + count_leaves(root.right)`.",
        test_cases=[
            TestCaseSpec({"root": [10, 5, 15, None, None, 12, 20]}, 3, "Leaves are 5, 12, and 20 -> 3"),
            TestCaseSpec({"root": []}, 0, "Empty tree has 0 leaves"),
            TestCaseSpec({"root": [42]}, 1, "Single root node is a leaf -> 1", hidden=True),
        ],
        next_studio_problem_slug="binary-tree-max-path-sum",
        next_studio_problem_title="Binary Tree Maximum Path Sum",
    ),
]
