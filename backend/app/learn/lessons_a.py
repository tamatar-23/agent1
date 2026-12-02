"""Lessons 1 to 5: Variables, Return Shapes, Loops, Lists/Aliasing, and Strings."""

from __future__ import annotations

from app.learn.types import FlowEdge, FlowNode, FlowStep, LearnLesson
from app.sandbox.problem_bank import TestCaseSpec

LESSONS_PART_A: list[LearnLesson] = [
    LearnLesson(
        number=1,
        slug="variables-and-guards",
        track_slug="logic-and-returns",
        track_title="Track 1: Logic & Return Shapes",
        title="Variables, Truthiness & Guard Clauses",
        subtitle="Write clean conditions, empty-input checks, and exact integer math.",
        library_focus="builtins (int, bool, None)",
        reading_minutes=4,
        guide_md=(
            "### Variables point to objects\n"
            "In Python you do not declare types up front. Writing `mid = (left + right) // 2` creates an integer "
            "object and binds the name `mid` to it.\n\n"
            "### Division traps beginners hit first\n"
            "- `/` **always produces a `float`**: `5 / 2` evaluates to `2.5` (which crashes list indexing like `nums[5 / 2]`).\n"
            "- `//` **floor-divides into an `int`**: `5 // 2` evaluates to `2`, which is safe for midpoint indices.\n"
            "- `%` **computes the remainder**: `n % 2 == 0` checks whether `n` is even.\n\n"
            "### Truthiness and `None` guards\n"
            "Empty containers (`[]`, `\"\"`, `{}`, `set()`) and `0` behave as `False` inside an `if` statement:\n"
            "```python\n"
            "if not nums:          # True when nums == []\n"
            "    return -1\n"
            "if target is None:    # Always compare None with `is` or `is not`\n"
            "    return -1\n"
            "```"
        ),
        return_pattern_note=(
            "Guard clauses check invalid or empty inputs at the top of the function and `return` early, "
            "keeping the main logic flat instead of deeply nested."
        ),
        flow_nodes=[
            FlowNode("in", "Input Bindings", "nums, left, right", 70, 95),
            FlowNode("guard", "Guard Check", "if not nums", 235, 95),
            FlowNode("mid", "Floor Midpoint", "(left + right) // 2", 405, 55),
            FlowNode("out", "Return Value", "nums[mid] or None", 565, 95),
        ],
        flow_edges=[
            FlowEdge("in", "guard", "pass args"),
            FlowEdge("guard", "out", "empty -> None"),
            FlowEdge("guard", "mid", "non-empty"),
            FlowEdge("mid", "out", "index lookup"),
        ],
        flow_steps=[
            FlowStep(
                title="Bind call arguments",
                active_node="in",
                code_line="def safe_midpoint_value(nums):",
                memory_state={"nums": "[10, 20, 30, 40, 50]"},
                return_preview="(running)",
                caption="Python binds parameter `nums` to the caller's list without copying elements.",
            ),
            FlowStep(
                title="Evaluate empty guard",
                active_node="guard",
                code_line="if not nums: return None",
                memory_state={"nums": "[10, 20, 30, 40, 50]", "bool(nums)": "True"},
                return_preview="(guard skipped)",
                caption="Because `nums` has 5 items, `not nums` is `False` and execution continues.",
            ),
            FlowStep(
                title="Compute integer midpoint with //",
                active_node="mid",
                code_line="mid = len(nums) // 2",
                memory_state={"len(nums)": "5", "mid": "2"},
                return_preview="(computed mid = 2)",
                caption="Floor division `5 // 2` yields integer `2` rather than float `2.5`.",
            ),
            FlowStep(
                title="Return element at midpoint",
                active_node="out",
                code_line="return nums[mid]",
                memory_state={"mid": "2", "nums[mid]": "30"},
                return_preview="30",
                caption="The function exits immediately and hands `30` back to the caller.",
            ),
        ],
        drill_prompt=(
            "Complete `safe_midpoint_value(nums)` so that it returns `None` when `nums` is empty, "
            "and otherwise returns the middle element `nums[len(nums) // 2]`."
        ),
        entry_point="safe_midpoint_value",
        starter_code=(
            "def safe_midpoint_value(nums: list[int]) -> int | None:\n"
            "    # 1. If nums is empty, return None immediately\n"
            "    # 2. Otherwise compute mid using // and return nums[mid]\n"
            "    pass\n"
        ),
        reference_solution=(
            "def safe_midpoint_value(nums: list[int]) -> int | None:\n"
            "    if not nums:\n"
            "        return None\n"
            "    mid = len(nums) // 2\n"
            "    return nums[mid]\n"
        ),
        solution_hint="Start with `if not nums: return None`, then `return nums[len(nums) // 2]`.",
        test_cases=[
            TestCaseSpec({"nums": [10, 20, 30, 40, 50]}, 30, "5 // 2 == 2 -> nums[2] == 30"),
            TestCaseSpec({"nums": []}, None, "Empty list triggers guard clause -> None"),
            TestCaseSpec({"nums": [7, 9]}, 9, "2 // 2 == 1 -> nums[1] == 9", hidden=True),
        ],
        next_studio_problem_slug="search-rotated-sorted-array",
        next_studio_problem_title="Search in Rotated Sorted Array",
    ),
    LearnLesson(
        number=2,
        slug="returning-values",
        track_slug="logic-and-returns",
        track_title="Track 1: Logic & Return Shapes",
        title="How Functions Return Values (Single, Booleans & Tuples)",
        subtitle="Master early exits, boolean expressions, list returns, and tuple unpacking.",
        library_focus="tuple packing & unpacking",
        reading_minutes=5,
        guide_md=(
            "### `print()` vs `return`\n"
            "Beginners often write `print(answer)` inside interview functions. `print()` only writes text to the "
            "terminal; the caller still receives `None`! Always use `return` to hand a value back.\n\n"
            "### The 4 return shapes you will write every day\n"
            "1. **Single scalar (`int`, `str`, `None`)**: `return best_sum` or `return -1` when no answer exists.\n"
            "2. **Direct boolean expression (`bool`)**: Instead of four lines of `if x == y: return True else: return False`, "
            "write `return x == y` directly.\n"
            "3. **New container (`list` or `dict`)**: `return [left_idx, right_idx]` (used in problems like Two Sum).\n"
            "4. **Multiple values via Tuple Packing**: Separating values with a comma packs a `tuple` automatically:\n"
            "```python\n"
            "def min_and_max(nums: list[int]) -> tuple[int, int]:\n"
            "    return min(nums), max(nums)   # Packs (lo, hi) as a 2-tuple\n\n"
            "lo, hi = min_and_max([4, 1, 9])   # Unpacks lo = 1, hi = 9!\n"
            "```\n"
            "Helper functions in tree and graph problems constantly return `(height, is_balanced)` or `(min_v, max_v)` "
            "tuples so parent calls get two facts in a single pass."
        ),
        return_pattern_note=(
            "Writing `return a, b` packs a `tuple` `(a, b)`. Callers unpack both values in one line with `x, y = fn()`."
        ),
        flow_nodes=[
            FlowNode("scan", "Scan Input", "lo, hi, total", 75, 95),
            FlowNode("pack", "Tuple Pack", "return lo, hi, total", 265, 95),
            FlowNode("wire", "3-Tuple Object", "(1, 9, 16)", 430, 95),
            FlowNode("unpack", "Caller Unpack", "mn, mx, s = stats()", 575, 95),
        ],
        flow_edges=[
            FlowEdge("scan", "pack", "compute 3 values"),
            FlowEdge("pack", "wire", "comma packs tuple"),
            FlowEdge("wire", "unpack", "positional bind"),
        ],
        flow_steps=[
            FlowStep(
                title="Compute summary values",
                active_node="scan",
                code_line="lo, hi, total = min(nums), max(nums), sum(nums)",
                memory_state={"nums": "[4, 1, 9, 2]", "lo": "1", "hi": "9", "total": "16"},
                return_preview="(computing)",
                caption="Built-in `min`, `max`, and `sum` each scan `nums` in O(n) time.",
            ),
            FlowStep(
                title="Pack multiple values with commas",
                active_node="pack",
                code_line="return lo, hi, total",
                memory_state={"expression": "1, 9, 16", "type": "tuple"},
                return_preview="(1, 9, 16)",
                caption="Commas after `return` construct an immutable 3-element `tuple` `(1, 9, 16)`.",
            ),
            FlowStep(
                title="Return single tuple reference",
                active_node="wire",
                code_line="# function frame pops off call stack",
                memory_state={"returned_object": "(1, 9, 16)"},
                return_preview="(1, 9, 16)",
                caption="Python functions always return one object; returning multiple items uses one tuple object.",
            ),
            FlowStep(
                title="Unpack into caller variables",
                active_node="unpack",
                code_line="mn, mx, s = array_stats(nums)",
                memory_state={"mn": "1", "mx": "9", "s": "16"},
                return_preview="mn=1, mx=9, s=16",
                caption="Destructuring assignment binds position 0, 1, and 2 cleanly into `mn`, `mx`, and `s`.",
            ),
        ],
        drill_prompt=(
            "Write `array_stats(nums)` for a non-empty integer list. Return a 3-tuple `(smallest, largest, total_sum)` "
            "using comma tuple packing (`return a, b, c`)."
        ),
        entry_point="array_stats",
        output_adapter="tuple",
        starter_code=(
            "def array_stats(nums: list[int]) -> tuple[int, int, int]:\n"
            "    # Return smallest, largest, and sum of nums as a 3-tuple\n"
            "    pass\n"
        ),
        reference_solution=(
            "def array_stats(nums: list[int]) -> tuple[int, int, int]:\n"
            "    return min(nums), max(nums), sum(nums)\n"
        ),
        solution_hint="Use `return min(nums), max(nums), sum(nums)` so commas pack a 3-tuple.",
        test_cases=[
            TestCaseSpec({"nums": [4, 1, 9, 2]}, [1, 9, 16], "Returns tuple (1, 9, 16)"),
            TestCaseSpec({"nums": [-5, 0, 5]}, [-5, 5, 0], "Handles negative numbers -> (-5, 5, 0)"),
            TestCaseSpec({"nums": [42]}, [42, 42, 42], "Single element list", hidden=True),
        ],
        next_studio_problem_slug="validate-binary-search-tree",
        next_studio_problem_title="Validate Binary Search Tree",
    ),
    LearnLesson(
        number=3,
        slug="loops-and-iterators",
        track_slug="logic-and-returns",
        track_title="Track 1: Logic & Return Shapes",
        title="Loops, enumerate(), zip() & Two-Pointer while",
        subtitle="Iterate with index + value cleanly without off-by-one range bugs.",
        library_focus="enumerate, zip, range",
        reading_minutes=5,
        guide_md=(
            "### Prefer `enumerate()` over `range(len(nums))`\n"
            "When you need both the index `i` and element `x`, `enumerate(nums)` yields `(i, x)` pairs directly:\n"
            "```python\n"
            "for i, x in enumerate(nums):\n"
            "    if x == target:\n"
            "        return i\n"
            "```\n\n"
            "### Counting backward and pairing two lists\n"
            "- **Reverse indices**: `range(len(nums) - 1, -1, -1)` starts at the last index and stops at `0`.\n"
            "- **Parallel walk**: `for a, b in zip(list1, list2):` walks two sequences in lockstep until the shorter ends.\n\n"
            "### Converging two-pointer `while` loop\n"
            "When pointers move from both ends (`left = 0`, `right = len(nums) - 1`), write `while left < right:` "
            "and guarantee every branch either increments `left` or decrements `right` so the loop always terminates."
        ),
        return_pattern_note=(
            "Search loops commonly `return i` immediately inside the loop on a match, with a fallback `return -1` "
            "after the loop finishes."
        ),
        flow_nodes=[
            FlowNode("seq", "Input List", "['a', 'b', 'c']", 80, 95),
            FlowNode("enum", "enumerate(nums)", "(0,'a') -> (1,'b')", 260, 95),
            FlowNode("cond", "Match Test", "val == target", 435, 95),
            FlowNode("ret", "Early or Fallback", "return i / -1", 575, 95),
        ],
        flow_edges=[
            FlowEdge("seq", "enum", "yields (i, val)"),
            FlowEdge("enum", "cond", "unpack pair"),
            FlowEdge("cond", "enum", "False -> next"),
            FlowEdge("cond", "ret", "True -> return i"),
        ],
        flow_steps=[
            FlowStep(
                title="Start enumerate iterator",
                active_node="enum",
                code_line="for i, val in enumerate(nums):",
                memory_state={"i": "0", "val": "12", "target": "7"},
                return_preview="(iterating i=0)",
                caption="`enumerate` yields `(0, 12)` on the first iteration.",
            ),
            FlowStep(
                title="Check condition at i = 1",
                active_node="cond",
                code_line="if val == target and i % 2 == 1:",
                memory_state={"i": "1", "val": "7", "target": "7"},
                return_preview="(matched!)",
                caption="At index 1, `val == 7` matches and index 1 is odd.",
            ),
            FlowStep(
                title="Exit early with matching index",
                active_node="ret",
                code_line="return i",
                memory_state={"returned_index": "1"},
                return_preview="1",
                caption="Returning inside the loop skips remaining elements and hands `1` to the caller.",
            ),
        ],
        drill_prompt=(
            "Write `first_matching_pair_index(a, b)` using `enumerate(zip(a, b))`. Return the smallest index `i` "
            "where `a[i] == b[i]`, or `-1` if no positions match."
        ),
        entry_point="first_matching_pair_index",
        starter_code=(
            "def first_matching_pair_index(a: list[int], b: list[int]) -> int:\n"
            "    # Walk both lists in parallel and return the first index i with a[i] == b[i]\n"
            "    pass\n"
        ),
        reference_solution=(
            "def first_matching_pair_index(a: list[int], b: list[int]) -> int:\n"
            "    for i, (x, y) in enumerate(zip(a, b)):\n"
            "        if x == y:\n"
            "            return i\n"
            "    return -1\n"
        ),
        solution_hint="Loop with `for i, (x, y) in enumerate(zip(a, b)):`, return `i` when `x == y`, and `return -1` at the end.",
        test_cases=[
            TestCaseSpec({"a": [3, 8, 5, 9], "b": [1, 4, 5, 9]}, 2, "First equal pair is at index 2 (5 == 5)"),
            TestCaseSpec({"a": [1, 2], "b": [3, 4]}, -1, "No matching positions -> -1"),
            TestCaseSpec({"a": [7, 2], "b": [7, 9, 10]}, 0, "Matches at index 0; zip stops at shorter list", hidden=True),
        ],
        next_studio_problem_slug="container-with-most-water",
        next_studio_problem_title="Container With Most Water",
    ),
    LearnLesson(
        number=4,
        slug="lists-slicing-aliasing",
        track_slug="sequences-and-hashing",
        track_title="Track 2: Sequences, Hashing & Sorting",
        title="Lists, Slicing & The 2D Grid Aliasing Trap",
        subtitle="Use dynamic arrays as O(1) stacks and allocate 2D DP tables safely.",
        library_focus="list, slicing [l:r]",
        reading_minutes=5,
        guide_md=(
            "### Dynamic array costs\n"
            "Python's `list` is a contiguous array of object pointers:\n"
            "- `nums.append(x)` and `nums.pop()` (at the **end**) run in amortized `O(1)` time, making `list` an ideal **stack**.\n"
            "- `nums.pop(0)` or `nums.insert(0, x)` (at the **front**) shifts every element and costs `O(n)`.\n\n"
            "### Half-open slicing `nums[start:stop:step]`\n"
            "`nums[1:4]` copies indices `1, 2, 3` (`stop` is excluded). `nums[::-1]` returns a reversed copy.\n\n"
            "### Classic bug: `[[0] * cols] * rows` shares row references!\n"
            "```python\n"
            "bad  = [[0] * 3] * 2                   # Both rows point to the SAME list!\n"
            "good = [[0] * 3 for _ in range(2)]     # Each row is an independent list\n"
            "```\n"
            "With `bad`, setting `bad[0][1] = 9` mutates `bad[1][1]` to `9` as well! Always use the list comprehension."
        ),
        return_pattern_note=(
            "When building a 2D matrix or DP grid to return, allocate independent rows with "
            "`[[0] * cols for _ in range(rows)]`, mutate cells, and `return grid`."
        ),
        flow_nodes=[
            FlowNode("bad", "[[0]*c] * r", "Aliases 1 row object", 95, 50),
            FlowNode("good", "[[0]*c for _ in range(r)]", "Allocates r distinct rows", 95, 140),
            FlowNode("write", "Mutate grid[0][1] = 1", "Independent cell write", 355, 140),
            FlowNode("ret", "Return 2D Grid", "[[0,1,0], [0,0,0]]", 560, 140),
        ],
        flow_edges=[
            FlowEdge("good", "write", "distinct rows"),
            FlowEdge("write", "ret", "row 1 untouched"),
        ],
        flow_steps=[
            FlowStep(
                title="Understand the aliasing trap",
                active_node="bad",
                code_line="bad = [[0] * 3] * 2  # DO NOT USE",
                memory_state={"id(bad[0]) == id(bad[1])": "True"},
                return_preview="(shared reference bug)",
                caption="Multiplying an outer list duplicates references to the exact same inner list.",
            ),
            FlowStep(
                title="Allocate distinct inner lists",
                active_node="good",
                code_line="grid = [[0] * cols for _ in range(rows)]",
                memory_state={"id(grid[0]) == id(grid[1])": "False", "grid": "[[0, 0], [0, 0]]"},
                return_preview="(safe 2D table)",
                caption="The comprehension re-evaluates `[0] * cols` on every iteration, creating fresh rows.",
            ),
            FlowStep(
                title="Write diagonal or coordinate cells safely",
                active_node="write",
                code_line="grid[i][i] = 1",
                memory_state={"grid": "[[1, 0], [0, 1]]"},
                return_preview="[[1, 0], [0, 1]]",
                caption="Updating `grid[0][0]` affects only row 0 because row 1 is a separate object.",
            ),
        ],
        drill_prompt=(
            "Write `identity_grid(n)` that creates and returns an `n x n` 2D integer list with `1` on the main "
            "diagonal (`grid[i][i] == 1`) and `0` everywhere else, without row aliasing."
        ),
        entry_point="identity_grid",
        starter_code=(
            "def identity_grid(n: int) -> list[list[int]]:\n"
            "    # Allocate n independent rows of length n, set diagonal cells to 1, and return grid\n"
            "    pass\n"
        ),
        reference_solution=(
            "def identity_grid(n: int) -> list[list[int]]:\n"
            "    grid = [[0] * n for _ in range(n)]\n"
            "    for i in range(n):\n"
            "        grid[i][i] = 1\n"
            "    return grid\n"
        ),
        solution_hint="Create `grid = [[0] * n for _ in range(n)]`, loop `for i in range(n): grid[i][i] = 1`, then `return grid`.",
        test_cases=[
            TestCaseSpec({"n": 3}, [[1, 0, 0], [0, 1, 0], [0, 0, 1]], "3x3 identity matrix without row sharing"),
            TestCaseSpec({"n": 1}, [[1]], "1x1 grid"),
            TestCaseSpec({"n": 0}, [], "0x0 empty grid", hidden=True),
        ],
        next_studio_problem_slug="rotate-image",
        next_studio_problem_title="Rotate Matrix 90 Degrees Clockwise",
    ),
    LearnLesson(
        number=5,
        slug="strings-and-ascii",
        track_slug="sequences-and-hashing",
        track_title="Track 2: Sequences, Hashing & Sorting",
        title="Strings, ASCII Index Math & O(n) ''.join()",
        subtitle="Convert characters to 0..25 indices and build output strings in linear time.",
        library_focus="str, ord, chr, join",
        reading_minutes=4,
        guide_md=(
            "### Strings are immutable\n"
            "You cannot assign `s[0] = 'z'` in Python. Consequently, building a string inside a loop with `out += ch` "
            "can copy the buffer repeatedly. Instead, append pieces to a `list[str]` and call `\"\".join(parts)` once "
            "at the end in guaranteed `O(n)` time.\n\n"
            "### Character helpers & 26-letter index math\n"
            "- `ch.isalnum()`, `ch.isalpha()`, `ch.isdigit()`, `ch.lower()` filter and normalize text cleanly.\n"
            "- `ord(ch)` gives the Unicode integer code (`ord('a') == 97`). Subtracting `ord('a')` maps `'a'..'z'` "
            "onto `0..25` for fixed-size frequency arrays:\n"
            "```python\n"
            "freq = [0] * 26\n"
            "for ch in word:\n"
            "    freq[ord(ch) - ord('a')] += 1\n"
            "```"
        ),
        return_pattern_note=(
            "Collect output characters in `parts: list[str] = []` during your scan, then `return \"\".join(parts)`."
        ),
        flow_nodes=[
            FlowNode("raw", "Input String", "\"A man, a plan!\"", 85, 95),
            FlowNode("flt", "Filter & Lower", "ch.isalnum() -> ch.lower()", 275, 95),
            FlowNode("buf", "List Buffer", "['a','m','a','n',...]", 450, 95),
            FlowNode("join", "''.join(parts)", "\"amanaplan\"", 580, 95),
        ],
        flow_edges=[
            FlowEdge("raw", "flt", "iterate chars"),
            FlowEdge("flt", "buf", "append O(1)"),
            FlowEdge("buf", "join", "single O(n) alloc"),
        ],
        flow_steps=[
            FlowStep(
                title="Filter alphanumeric characters",
                active_node="flt",
                code_line="if ch.isalnum(): parts.append(ch.lower())",
                memory_state={"ch": "'A'", "ch.isalnum()": "True", "parts": "['a']"},
                return_preview="(accumulating)",
                caption="`isalnum()` skips spaces and punctuation while `.lower()` normalizes case.",
            ),
            FlowStep(
                title="Accumulate in mutable list",
                active_node="buf",
                code_line="# after scanning 'Hi! 7'",
                memory_state={"parts": "['h', 'i', '7']"},
                return_preview="(3 chars buffered)",
                caption="Appending to a Python `list` avoids copying earlier characters on each step.",
            ),
            FlowStep(
                title="Join buffer into final string",
                active_node="join",
                code_line="return ''.join(parts)",
                memory_state={"result": "'hi7'"},
                return_preview="'hi7'",
                caption="`''.join(parts)` allocates the exact final string length once and returns it.",
            ),
        ],
        drill_prompt=(
            "Write `clean_alnum_slug(text)` that keeps only alphanumeric characters (`ch.isalnum()`), converts them "
            "to lowercase, and returns the resulting string using `\"\".join(...)`."
        ),
        entry_point="clean_alnum_slug",
        starter_code=(
            "def clean_alnum_slug(text: str) -> str:\n"
            "    # Collect lowercase alphanumeric chars in a list and return ''.join(parts)\n"
            "    pass\n"
        ),
        reference_solution=(
            "def clean_alnum_slug(text: str) -> str:\n"
            "    parts = [ch.lower() for ch in text if ch.isalnum()]\n"
            "    return \"\".join(parts)\n"
        ),
        solution_hint="Build `parts = [ch.lower() for ch in text if ch.isalnum()]` and `return \"\".join(parts)`.",
        test_cases=[
            TestCaseSpec({"text": "Race Car #1!"}, "racecar1", "Strips spaces and symbols, lowercases letters"),
            TestCaseSpec({"text": "   ---   "}, "", "Only punctuation -> empty string"),
            TestCaseSpec({"text": "Py3_DSA"}, "py3dsa", "Underscore is not alphanumeric", hidden=True),
        ],
        next_studio_problem_slug="longest-palindromic-substring",
        next_studio_problem_title="Longest Palindromic Substring",
    ),
]
