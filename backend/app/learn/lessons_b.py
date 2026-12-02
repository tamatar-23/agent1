"""Lessons 6 to 10: Hash Maps/Sets, Sorting Keys, Counter/defaultdict, deque, and heapq."""

from __future__ import annotations

from app.learn.types import FlowEdge, FlowNode, FlowStep, LearnLesson
from app.sandbox.problem_bank import TestCaseSpec

LESSONS_PART_B: list[LearnLesson] = [
    LearnLesson(
        number=6,
        slug="dicts-and-sets",
        track_slug="sequences-and-hashing",
        track_title="Track 2: Sequences, Hashing & Sorting",
        title="Hash Maps (dict) & Hash Sets (set) for O(1) Lookups",
        subtitle="Turn O(n^2) nested loops into single-pass O(n) hash lookups.",
        library_focus="dict, set, dict.get()",
        reading_minutes=5,
        guide_md=(
            "### Why `dict` and `set` unlock `O(1)` lookup\n"
            "Checking `x in my_list` scans from index 0 and costs `O(n)`. Checking `x in my_set` or `x in my_dict` "
            "hashes `x` directly to a bucket in `O(1)` average time!\n\n"
            "### Safe counting with `.get(key, 0)`\n"
            "Accessing `counts[x]` when `x` is missing raises `KeyError`. `counts.get(x, 0)` safely returns `0` "
            "when `x` is absent:\n"
            "```python\n"
            "counts: dict[int, int] = {}\n"
            "for x in nums:\n"
            "    counts[x] = counts.get(x, 0) + 1\n"
            "```\n\n"
            "### What can be a dictionary or set key?\n"
            "Keys must be **immutable** (`int`, `str`, `tuple`). A `list` cannot be a key, so grid coordinates "
            "are stored as 2-tuples like `visited.add((row, col))`."
        ),
        return_pattern_note=(
            "Complement lookups check `if complement in seen_index: return [seen_index[complement], i]` before "
            "recording `seen_index[x] = i`."
        ),
        flow_nodes=[
            FlowNode("item", "Current Element", "i, x in enumerate", 80, 95),
            FlowNode("hash", "Hash Lookup O(1)", "need = target - x", 265, 95),
            FlowNode("store", "Store in dict", "seen[x] = i", 440, 145),
            FlowNode("hit", "Return Pair", "[seen[need], i]", 565, 55),
        ],
        flow_edges=[
            FlowEdge("item", "hash", "compute need"),
            FlowEdge("hash", "hit", "need in seen"),
            FlowEdge("hash", "store", "not found yet"),
            FlowEdge("store", "item", "next i"),
        ],
        flow_steps=[
            FlowStep(
                title="Miss on first element",
                active_node="store",
                code_line="seen[2] = 0  # target = 9, need = 7",
                memory_state={"i": "0", "x": "2", "need": "7", "seen": "{2: 0}"},
                return_preview="(stored index 0)",
                caption="`7` is not in `seen` yet, so we store `2 -> 0` and advance.",
            ),
            FlowStep(
                title="O(1) hash hit on complement",
                active_node="hash",
                code_line="if need in seen:  # x = 7, need = 2",
                memory_state={"i": "1", "x": "7", "need": "2", "seen": "{2: 0}"},
                return_preview="(hit: seen[2] == 0)",
                caption="Hashing `2` jumps straight to bucket `0` without rescanning earlier items.",
            ),
            FlowStep(
                title="Return matching index pair",
                active_node="hit",
                code_line="return [seen[need], i]",
                memory_state={"result": "[0, 1]"},
                return_preview="[0, 1]",
                caption="Returns `[0, 1]` immediately in a single O(n) pass.",
            ),
        ],
        drill_prompt=(
            "Write `first_duplicate_value(nums)` using a `set`. Scan left to right and return the first integer "
            "that appears a second time, or `None` if all elements are distinct."
        ),
        entry_point="first_duplicate_value",
        starter_code=(
            "def first_duplicate_value(nums: list[int]) -> int | None:\n"
            "    # Track seen numbers in a set and return the first repeat immediately\n"
            "    pass\n"
        ),
        reference_solution=(
            "def first_duplicate_value(nums: list[int]) -> int | None:\n"
            "    seen: set[int] = set()\n"
            "    for x in nums:\n"
            "        if x in seen:\n"
            "            return x\n"
            "        seen.add(x)\n"
            "    return None\n"
        ),
        solution_hint="Initialize `seen = set()`, check `if x in seen: return x`, otherwise `seen.add(x)`, and `return None` after the loop.",
        test_cases=[
            TestCaseSpec({"nums": [5, 1, 3, 1, 5]}, 1, "1 is the first number whose second occurrence is reached"),
            TestCaseSpec({"nums": [2, 4, 6]}, None, "All unique -> None"),
            TestCaseSpec({"nums": [9, 9]}, 9, "Immediate duplicate", hidden=True),
        ],
        next_studio_problem_slug="two-sum",
        next_studio_problem_title="Two Sum",
    ),
    LearnLesson(
        number=7,
        slug="comprehensions-and-sorting",
        track_slug="sequences-and-hashing",
        track_title="Track 2: Sequences, Hashing & Sorting",
        title="Comprehensions, sorted() vs .sort() & Lambda Keys",
        subtitle="Sort intervals, pairs, and strings with custom multi-field tie-breakers.",
        library_focus="sorted, list.sort, lambda",
        reading_minutes=5,
        guide_md=(
            "### Biggest beginner gotcha: `nums.sort()` returns `None`!\n"
            "- `nums.sort()` mutates `nums` **in place** and returns `None` (so `return nums.sort()` returns `None`!).\n"
            "- `sorted(nums)` leaves the input untouched and **returns a brand-new sorted list**.\n\n"
            "### Custom `key=lambda` and tie-breaking\n"
            "Python's Timsort (`O(n log n)`) compares whatever tuple your `key` function returns:\n"
            "```python\n"
            "# Sort intervals by start ascending, then end descending:\n"
            "intervals.sort(key=lambda iv: (iv[0], -iv[1]))\n\n"
            "# Sort words by length ascending, then alphabetically:\n"
            "ordered = sorted(words, key=lambda w: (len(w), w))\n"
            "```"
        ),
        return_pattern_note=(
            "Use `return sorted(items, key=...)` when returning directly; if you use `.sort()`, put `return items` "
            "on the next line."
        ),
        flow_nodes=[
            FlowNode("in", "Unsorted Pairs", "[[1,4], [1,2], [0,5]]", 85, 95),
            FlowNode("key", "Key Function", "lambda p: (p[0], -p[1])", 280, 95),
            FlowNode("tim", "Timsort O(n log n)", "Compare key tuples", 455, 95),
            FlowNode("out", "Sorted List", "[[0,5], [1,4], [1,2]]", 585, 95),
        ],
        flow_edges=[
            FlowEdge("in", "key", "map each item"),
            FlowEdge("key", "tim", "(0, -5) < (1, -4)"),
            FlowEdge("tim", "out", "new list returned"),
        ],
        flow_steps=[
            FlowStep(
                title="Compute sort keys per element",
                active_node="key",
                code_line="key = lambda w: (-len(w), w)",
                memory_state={"'cat'": "(-3, 'cat')", "'code'": "(-4, 'code')", "'ant'": "(-3, 'ant')"},
                return_preview="(keys ready)",
                caption="Negating `-len(w)` sorts longer words first, while `w` breaks ties alphabetically.",
            ),
            FlowStep(
                title="Compare tuples lexicographically",
                active_node="tim",
                code_line="(-4, 'code') < (-3, 'ant') < (-3, 'cat')",
                memory_state={"order": "['code', 'ant', 'cat']"},
                return_preview="(ordered)",
                caption="Python compares tuple element 0 first, and only checks element 1 on ties.",
            ),
            FlowStep(
                title="Return new sorted list",
                active_node="out",
                code_line="return sorted(words, key=lambda w: (-len(w), w))",
                memory_state={"returned": "['code', 'ant', 'cat']"},
                return_preview="['code', 'ant', 'cat']",
                caption="`sorted()` returns the ordered list directly without returning `None`.",
            ),
        ],
        drill_prompt=(
            "Write `sort_words_by_len_desc(words)` that returns a new list of strings ordered from longest to "
            "shortest, breaking length ties alphabetically (`'ant'` before `'cat'`)."
        ),
        entry_point="sort_words_by_len_desc",
        starter_code=(
            "def sort_words_by_len_desc(words: list[str]) -> list[str]:\n"
            "    # Return words sorted by (-len(w), w)\n"
            "    pass\n"
        ),
        reference_solution=(
            "def sort_words_by_len_desc(words: list[str]) -> list[str]:\n"
            "    return sorted(words, key=lambda w: (-len(w), w))\n"
        ),
        solution_hint="Use `return sorted(words, key=lambda w: (-len(w), w))`.",
        test_cases=[
            TestCaseSpec({"words": ["cat", "code", "ant", "hi"]}, ["code", "ant", "cat", "hi"], "Longest first, ties alphabetical"),
            TestCaseSpec({"words": ["b", "a"]}, ["a", "b"], "Equal length broken alphabetically"),
            TestCaseSpec({"words": []}, [], "Empty list", hidden=True),
        ],
        next_studio_problem_slug="merge-intervals",
        next_studio_problem_title="Merge Overlapping Intervals",
    ),
    LearnLesson(
        number=8,
        slug="collections-counter-defaultdict",
        track_slug="dsa-stdlib",
        track_title="Track 3: Python DSA Standard Library",
        title="collections: Counter & defaultdict",
        subtitle="Build frequency maps and graph adjacency lists without boilerplate.",
        library_focus="collections.Counter, defaultdict",
        reading_minutes=5,
        guide_md=(
            "### `Counter`: instant frequency tables\n"
            "`from collections import Counter` counts any iterable in `O(n)` time:\n"
            "```python\n"
            "freq = Counter(\"abracadabra\")   # Counter({'a': 5, 'b': 2, 'r': 2, 'c': 1, 'd': 1})\n"
            "freq['z']                       # Returns 0 (never raises KeyError!)\n"
            "```"
            "\nComparing `Counter(s) == Counter(t)` tests whether two strings are anagrams in one clean expression.\n\n"
            "### `defaultdict(list)`: grouping & graph adjacency lists\n"
            "`from collections import defaultdict` automatically creates a default value (such as `[]` or `0`) "
            "the first time a missing key is touched:\n"
            "```python\n"
            "graph = defaultdict(list)\n"
            "for u, v in edges:\n"
            "    graph[u].append(v)   # Automatically initializes graph[u] = [] first!\n"
            "```"
        ),
        return_pattern_note=(
            "`defaultdict` is a subclass of `dict`, so you can return `list(groups.values())` or `dict(graph)` directly."
        ),
        flow_nodes=[
            FlowNode("edge", "Input Pairs", "edges = [[0,1], [0,2]]", 85, 95),
            FlowNode("dd", "defaultdict(list)", "auto-creates [] on miss", 280, 95),
            FlowNode("app", "graph[u].append(v)", "{0: [1, 2]}", 455, 95),
            FlowNode("ret", "Return Mapping", "list / dict result", 585, 95),
        ],
        flow_edges=[
            FlowEdge("edge", "dd", "touch key u"),
            FlowEdge("dd", "app", "append neighbor v"),
            FlowEdge("app", "ret", "extract output"),
        ],
        flow_steps=[
            FlowStep(
                title="Count frequencies with Counter",
                active_node="edge",
                code_line="counts = Counter(nums)",
                memory_state={"nums": "[4, 1, 4, 4, 2, 1]", "counts": "{4: 3, 1: 2, 2: 1}"},
                return_preview="(counted in O(n))",
                caption="`Counter(nums)` tallies every element in one pass.",
            ),
            FlowStep(
                title="Group items by frequency with defaultdict(list)",
                active_node="dd",
                code_line="by_freq[cnt].append(val)",
                memory_state={"by_freq": "{3: [4], 2: [1], 1: [2]}"},
                return_preview="(grouped)",
                caption="`defaultdict(list)` creates each bucket list on demand with zero `if k not in d` noise.",
            ),
            FlowStep(
                title="Return elements meeting threshold",
                active_node="ret",
                code_line="return sorted(val for val, cnt in counts.items() if cnt >= k)",
                memory_state={"k": "2", "returned": "[1, 4]"},
                return_preview="[1, 4]",
                caption="Filtering `.items()` extracts keys matching any frequency rule cleanly.",
            ),
        ],
        drill_prompt=(
            "Using `from collections import Counter`, write `elements_appearing_at_least_k(nums, k)` that returns "
            "a sorted list of distinct integers appearing at least `k` times in `nums`."
        ),
        entry_point="elements_appearing_at_least_k",
        starter_code=(
            "from collections import Counter\n\n"
            "def elements_appearing_at_least_k(nums: list[int], k: int) -> list[int]:\n"
            "    # Count frequencies with Counter and return sorted values with count >= k\n"
            "    pass\n"
        ),
        reference_solution=(
            "from collections import Counter\n\n"
            "def elements_appearing_at_least_k(nums: list[int], k: int) -> list[int]:\n"
            "    counts = Counter(nums)\n"
            "    return sorted(val for val, cnt in counts.items() if cnt >= k)\n"
        ),
        solution_hint="Compute `counts = Counter(nums)` and `return sorted(val for val, cnt in counts.items() if cnt >= k)`.",
        test_cases=[
            TestCaseSpec({"nums": [4, 1, 4, 4, 2, 1], "k": 2}, [1, 4], "1 appears twice, 4 appears 3 times"),
            TestCaseSpec({"nums": [1, 2, 3], "k": 2}, [], "Nothing appears >= 2 times"),
            TestCaseSpec({"nums": [7, 7, 5], "k": 1}, [5, 7], "Threshold 1 returns all unique sorted", hidden=True),
        ],
        next_studio_problem_slug="top-k-frequent-elements",
        next_studio_problem_title="Top K Frequent Elements",
    ),
    LearnLesson(
        number=9,
        slug="collections-deque",
        track_slug="dsa-stdlib",
        track_title="Track 3: Python DSA Standard Library",
        title="collections.deque: True O(1) BFS & Sliding Queues",
        subtitle="Pop from the front and back in constant time without O(n) list shifts.",
        library_focus="collections.deque",
        reading_minutes=4,
        guide_md=(
            "### Why BFS always uses `deque`, never `list`\n"
            "Breadth-First Search (BFS) pushes new nodes at the right (`append`) and removes the oldest node from "
            "the left (`popleft`).\n"
            "- `list.pop(0)` shifts `n - 1` elements in memory: `n` pops cost `O(n^2)`!\n"
            "- `deque.popleft()` moves a pointer in `O(1)`: `n` pops cost `O(n)`.\n\n"
            "### Essential `deque` operations\n"
            "```python\n"
            "from collections import deque\n"
            "q = deque([start])\n"
            "q.append(x)        # Push right O(1)\n"
            "q.appendleft(x)    # Push left  O(1)\n"
            "front = q.popleft()# Pop left   O(1)\n"
            "back  = q.pop()    # Pop right  O(1)\n"
            "```"
        ),
        return_pattern_note=(
            "When turning a `deque` back into a JSON-friendly list at the end of a function, wrap it with `return list(q)`."
        ),
        flow_nodes=[
            FlowNode("init", "deque(nums)", "[1, 2, 3, 4, 5]", 90, 95),
            FlowNode("pop", "q.pop()", "Pop right in O(1)", 275, 55),
            FlowNode("push", "q.appendleft(x)", "Push left in O(1)", 445, 55),
            FlowNode("out", "return list(q)", "[4, 5, 1, 2, 3]", 580, 95),
        ],
        flow_edges=[
            FlowEdge("init", "pop", "k steps"),
            FlowEdge("pop", "push", "move tail -> head"),
            FlowEdge("push", "out", "convert to list"),
        ],
        flow_steps=[
            FlowStep(
                title="Initialize double-ended queue",
                active_node="init",
                code_line="q = deque([1, 2, 3, 4, 5])",
                memory_state={"q": "deque([1, 2, 3, 4, 5])", "k": "2"},
                return_preview="(ready)",
                caption="`deque` wraps the input sequence in O(n) with O(1) access at both ends.",
            ),
            FlowStep(
                title="Pop right and append left in O(1)",
                active_node="push",
                code_line="q.appendleft(q.pop())",
                memory_state={"step_1": "deque([5, 1, 2, 3, 4])", "step_2": "deque([4, 5, 1, 2, 3])"},
                return_preview="(rotated 2 steps)",
                caption="Each rotation step touches only head/tail pointers with zero array shifting.",
            ),
            FlowStep(
                title="Convert deque back to list",
                active_node="out",
                code_line="return list(q)",
                memory_state={"returned": "[4, 5, 1, 2, 3]"},
                return_preview="[4, 5, 1, 2, 3]",
                caption="`list(q)` materializes a standard Python list for the caller.",
            ),
        ],
        drill_prompt=(
            "Using `from collections import deque`, write `rotate_right_deque(nums, k)` that rotates `nums` to "
            "the right by `k` steps (handling empty `nums` safely) and returns `list(q)`."
        ),
        entry_point="rotate_right_deque",
        starter_code=(
            "from collections import deque\n\n"
            "def rotate_right_deque(nums: list[int], k: int) -> list[int]:\n"
            "    # Guard empty list, rotate right by k % len(nums) using deque, and return list(q)\n"
            "    pass\n"
        ),
        reference_solution=(
            "from collections import deque\n\n"
            "def rotate_right_deque(nums: list[int], k: int) -> list[int]:\n"
            "    if not nums:\n"
            "        return []\n"
            "    q = deque(nums)\n"
            "    for _ in range(k % len(nums)):\n"
            "        q.appendleft(q.pop())\n"
            "    return list(q)\n"
        ),
        solution_hint="Guard `if not nums: return []`, wrap `q = deque(nums)`, loop `k % len(nums)` times doing `q.appendleft(q.pop())`, or call `q.rotate(k % len(nums))`, then `return list(q)`.",
        test_cases=[
            TestCaseSpec({"nums": [1, 2, 3, 4, 5], "k": 2}, [4, 5, 1, 2, 3], "Right-rotates last 2 items to front"),
            TestCaseSpec({"nums": [], "k": 4}, [], "Empty input guard"),
            TestCaseSpec({"nums": [10, 20], "k": 5}, [20, 10], "k larger than len(nums) uses modulo", hidden=True),
        ],
        next_studio_problem_slug="sliding-window-maximum",
        next_studio_problem_title="Sliding Window Maximum",
    ),
    LearnLesson(
        number=10,
        slug="heapq-priority-queues",
        track_slug="dsa-stdlib",
        track_title="Track 3: Python DSA Standard Library",
        title="heapq: Min-Heaps, Max-Heap Negation & Top-K",
        subtitle="Maintain the smallest or largest K elements dynamically in O(log k).",
        library_focus="heapq (heapify, heappush, heappop)",
        reading_minutes=5,
        guide_md=(
            "### `heapq` operates on a plain Python `list`\n"
            "Python's `heapq` module implements a **min-heap** where `heap[0]` is always the **smallest** item:\n"
            "```python\n"
            "import heapq\n"
            "heap = [5, 1, 8]\n"
            "heapq.heapify(heap)        # O(n) in-place min-heap -> heap[0] == 1\n"
            "heapq.heappush(heap, 0)    # O(log n)\n"
            "smallest = heapq.heappop(heap)  # O(log n) -> returns 0\n"
            "```\n\n"
            "### Max-heaps & priority tuples\n"
            "- **Need a Max-Heap?** Push negated numbers `-x`, and negate again on pop: `largest = -heapq.heappop(heap)`.\n"
            "- **Dijkstra / K-closest?** Push tuples `(distance, node)` so `heapq` orders by `distance` first!"
        ),
        return_pattern_note=(
            "To find the `k` largest values in `O(n log k)`, keep a min-heap of size `k`: whenever `len(heap) > k`, "
            "`heappop` evicts the smallest survivor, leaving `heap[0]` as the `k`-th largest!"
        ),
        flow_nodes=[
            FlowNode("stream", "Stream Element x", "nums = [3, 1, 5, 9, 2]", 85, 95),
            FlowNode("push", "heappush(heap, x)", "O(log k) insert", 270, 95),
            FlowNode("trim", "if len(heap) > k: pop", "Evicts smallest", 450, 95),
            FlowNode("top", "return heap[0]", "k-th largest!", 585, 95),
        ],
        flow_edges=[
            FlowEdge("stream", "push", "insert x"),
            FlowEdge("push", "trim", "cap size at k"),
            FlowEdge("trim", "top", "after scan"),
        ],
        flow_steps=[
            FlowStep(
                title="Push initial k elements",
                active_node="push",
                code_line="heapq.heappush(heap, x)  # k = 2",
                memory_state={"heap": "[1, 3]", "heap[0]": "1"},
                return_preview="(size == 2)",
                caption="After seeing `3` and `1`, min-heap root `heap[0]` holds `1`.",
            ),
            FlowStep(
                title="Evict smallest when size exceeds k",
                active_node="trim",
                code_line="if len(heap) > k: heapq.heappop(heap)",
                memory_state={"pushed": "5, then 9", "heap": "[5, 9]", "heap[0]": "5"},
                return_preview="(evicted 1, 3)",
                caption="Only the 2 largest numbers (`5` and `9`) survive in the min-heap.",
            ),
            FlowStep(
                title="Read k-th largest at heap[0]",
                active_node="top",
                code_line="return heap[0]",
                memory_state={"heap": "[5, 9]", "returned": "5"},
                return_preview="5",
                caption="Because `heap` holds the top `k` values, its minimum `heap[0]` is the `k`-th largest.",
            ),
        ],
        drill_prompt=(
            "Using `import heapq`, write `k_largest_sorted(nums, k)` that maintains a min-heap of size `k` and "
            "returns the `k` largest elements sorted in ascending order."
        ),
        entry_point="k_largest_sorted",
        starter_code=(
            "import heapq\n\n"
            "def k_largest_sorted(nums: list[int], k: int) -> list[int]:\n"
            "    # Maintain a min-heap of size k and return sorted(heap)\n"
            "    pass\n"
        ),
        reference_solution=(
            "import heapq\n\n"
            "def k_largest_sorted(nums: list[int], k: int) -> list[int]:\n"
            "    heap: list[int] = []\n"
            "    for x in nums:\n"
            "        heapq.heappush(heap, x)\n"
            "        if len(heap) > k:\n"
            "            heapq.heappop(heap)\n"
            "    return sorted(heap)\n"
        ),
        solution_hint="Push each `x` with `heapq.heappush(heap, x)`, pop when `len(heap) > k`, and `return sorted(heap)`.",
        test_cases=[
            TestCaseSpec({"nums": [3, 1, 5, 9, 2, 8], "k": 3}, [5, 8, 9], "Top 3 elements in ascending order"),
            TestCaseSpec({"nums": [10, -2, 7], "k": 1}, [10], "Largest single element"),
            TestCaseSpec({"nums": [4, 4, 1], "k": 2}, [4, 4], "Preserves duplicate top elements", hidden=True),
        ],
        next_studio_problem_slug="median-from-data-stream",
        next_studio_problem_title="Find Median from Data Stream (Two Heaps)",
    ),
]
