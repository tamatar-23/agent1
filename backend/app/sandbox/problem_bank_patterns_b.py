"""Curated pattern problems Part B (11 problems: Patterns 25, 26, 27, 28, 29, 31, 35, 36, 37, 38, 39)."""

from __future__ import annotations

from app.sandbox.problem_bank import ProblemSpec, TestCaseSpec

EXTRA_PROBLEMS_B: list[ProblemSpec] = [
    ProblemSpec(
        slug="implement-trie",
        title="Implement Trie (Prefix Tree)",
        topic_slug="data-structure-design",
        topic_label="Data Structure Design & Tries",
        difficulty="Medium",
        entry_point="Trie",
        input_adapters={},
        output_adapter="class_design",
        comparator="exact",
        optimal_time="O(L) per op",
        optimal_space="O(total chars)",
        pattern_number=25,
        pattern_name="Trie (Prefix Tree)",
        statement_md=(
            "Design a `Trie` class supporting `insert(word: str) -> None`, `search(word: str) -> bool` "
            "(exact word), and `starts_with(prefix: str) -> bool` (any word sharing prefix)."
        ),
        constraints=["1 <= len(word), len(prefix) <= 2000", "Lowercase English letters"],
        starter_code=(
            "class Trie:\n"
            "    def __init__(self) -> None:\n"
            "        pass\n\n"
            "    def insert(self, word: str) -> None:\n"
            "        pass\n\n"
            "    def search(self, word: str) -> bool:\n"
            "        pass\n\n"
            "    def starts_with(self, prefix: str) -> bool:\n"
            "        pass\n"
        ),
        hints=[
            "Represent each node with a `children: dict[str, Node]` map and `is_word: bool = False`.",
            "`insert` creates missing child nodes down `word` and marks `node.is_word = True` at the terminal character.",
            "`starts_with` checks path existence, while `search` also checks `node.is_word`.",
        ],
        invariant_note="Every root-to-node path spells a prefix of at least one inserted word; is_word marks complete words.",
        test_cases=[
            TestCaseSpec(
                {
                    "ops": ["Trie", "insert", "search", "search", "starts_with", "insert", "search"],
                    "args": [[], ["apple"], ["apple"], ["app"], ["app"], ["app"], ["app"]],
                },
                [None, None, True, False, True, None, True],
            ),
            TestCaseSpec(
                {"ops": ["Trie", "search", "starts_with"], "args": [[], ["a"], ["a"]]},
                [None, False, False],
            ),
            TestCaseSpec(
                {
                    "ops": ["Trie", "insert", "insert", "starts_with", "search"],
                    "args": [[], ["cat"], ["car"], ["ca"], ["ca"]],
                },
                [None, None, None, True, False],
                hidden=True,
            ),
        ],
    ),
    ProblemSpec(
        slug="counting-bits",
        title="Counting Set Bits (0..n)",
        topic_slug="asymptotic-complexity",
        topic_label="Foundations, Simulation & Bitwise",
        difficulty="Easy",
        entry_point="count_bits",
        input_adapters={},
        output_adapter="plain",
        comparator="exact",
        optimal_time="O(n)",
        optimal_space="O(1) aux",
        pattern_number=26,
        pattern_name="Bit Manipulation",
        statement_md=(
            "Given an integer `n`, return an array `ans` of length `n + 1` where `ans[i]` is the number "
            "of `1` bits in the binary representation of `i`."
        ),
        constraints=["0 <= n <= 10^5"],
        starter_code="def count_bits(n: int) -> list[int]:\n    pass\n",
        hints=[
            "Right-shifting `i >> 1` drops the least significant bit `i & 1`.",
            "Since `i >> 1 < i` for all `i >= 1`, `ans[i >> 1]` is already computed.",
            "Use `ans[i] = ans[i >> 1] + (i & 1)` (or `ans[i & (i - 1)] + 1`) in a single `O(n)` pass.",
        ],
        invariant_note="For every i >= 1, popcount(i) == popcount(i >> 1) + (i & 1).",
        test_cases=[
            TestCaseSpec({"n": 2}, [0, 1, 1]),
            TestCaseSpec({"n": 5}, [0, 1, 1, 2, 1, 2]),
            TestCaseSpec({"n": 0}, [0], hidden=True),
            TestCaseSpec({"n": 8}, [0, 1, 1, 2, 1, 2, 2, 3, 1], hidden=True),
        ],
    ),
    ProblemSpec(
        slug="spiral-matrix",
        title="Spiral Matrix Simulation",
        topic_slug="asymptotic-complexity",
        topic_label="Foundations, Simulation & Bitwise",
        difficulty="Medium",
        entry_point="spiral_order",
        input_adapters={},
        output_adapter="plain",
        comparator="exact",
        optimal_time="O(R * C)",
        optimal_space="O(1) aux",
        pattern_number=27,
        pattern_name="Simulation",
        statement_md=(
            "Given an `m x n` `matrix`, return all elements of the matrix visited in clockwise spiral order."
        ),
        constraints=["1 <= m, n <= 10", "-100 <= matrix[r][c] <= 100"],
        starter_code="def spiral_order(matrix: list[list[int]]) -> list[int]:\n    pass\n",
        hints=[
            "Maintain four shrinking inclusive boundaries: `top`, `bottom`, `left`, and `right`.",
            "Sweep top row (`top += 1`), right column (`right -= 1`), then guard `if top <= bottom` before sweeping bottom row.",
            "Guard `if left <= right` before sweeping the left column upward to avoid double-reading single-row/col remnants.",
        ],
        invariant_note="Unvisited cells always form the exact sub-rectangle matrix[top..bottom][left..right].",
        test_cases=[
            TestCaseSpec({"matrix": [[1, 2, 3], [4, 5, 6], [7, 8, 9]]}, [1, 2, 3, 6, 9, 8, 7, 4, 5]),
            TestCaseSpec({"matrix": [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]]}, [1, 2, 3, 4, 8, 12, 11, 10, 9, 5, 6, 7]),
            TestCaseSpec({"matrix": [[7], [9], [6]]}, [7, 9, 6], hidden=True),
        ],
    ),
    ProblemSpec(
        slug="fast-pow",
        title="Binary Exponentiation Pow(x, n)",
        topic_slug="binary-search",
        topic_label="Binary Search & Divide-Conquer",
        difficulty="Medium",
        entry_point="my_pow",
        input_adapters={},
        output_adapter="plain",
        comparator="float_tol",
        optimal_time="O(log |n|)",
        optimal_space="O(1)",
        pattern_number=28,
        pattern_name="Recursion Fundamentals",
        statement_md=(
            "Compute `x` raised to integer exponent `n` (`x^n`, where `n` may be negative) in `O(log |n|)` multiplications."
        ),
        constraints=["-100.0 < x < 100.0", "-2^31 <= n <= 2^31 - 1"],
        starter_code="def my_pow(x: float, n: int) -> float:\n    pass\n",
        hints=[
            "If `n < 0`, invert `x = 1.0 / x` and negate `n = -n`.",
            "Use squaring recurrence: `x^n = (x^2)^(n // 2)` when even, and `x * (x^2)^(n // 2)` when odd.",
            "Accumulate odd powers into `res` while squaring `x *= x` and halving `n >>= 1`.",
        ],
        invariant_note="At every step, res * (x ** n) equals the original target x_0 ** n_0.",
        test_cases=[
            TestCaseSpec({"x": 2.0, "n": 10}, 1024.0),
            TestCaseSpec({"x": 2.1, "n": 3}, 9.261),
            TestCaseSpec({"x": 2.0, "n": -2}, 0.25),
            TestCaseSpec({"x": 5.0, "n": 0}, 1.0, hidden=True),
        ],
    ),
    ProblemSpec(
        slug="longest-substring-k-repeating",
        title="Longest Substring with >= K Repeating Chars",
        topic_slug="binary-search",
        topic_label="Binary Search & Divide-Conquer",
        difficulty="Medium",
        entry_point="longest_substring",
        input_adapters={},
        output_adapter="plain",
        comparator="exact",
        optimal_time="O(26 * n)",
        optimal_space="O(26)",
        pattern_number=29,
        pattern_name="Divide and Conquer",
        statement_md=(
            "Given lowercase string `s` and integer `k`, return the length of the longest substring where "
            "the frequency of *every* character inside that substring is at least `k`."
        ),
        constraints=["1 <= len(s) <= 10^4", "1 <= k <= 10^5"],
        starter_code="def longest_substring(s: str, k: int) -> int:\n    pass\n",
        hints=[
            "Any character `bad` occurring fewer than `k` times across `s` can *never* appear inside a valid substring.",
            "Split `s` on `bad` and recursively solve each non-empty segment, returning the maximum.",
            "Because each split eliminates at least one of the 26 alphabet letters, recursion depth is at most 26.",
        ],
        invariant_note="Every character with count < k acts as an impassable partition wall across valid substrings.",
        test_cases=[
            TestCaseSpec({"s": "aaabb", "k": 3}, 3, "'aaa'"),
            TestCaseSpec({"s": "ababbc", "k": 2}, 5, "'ababb'"),
            TestCaseSpec({"s": "abcdef", "k": 2}, 0, hidden=True),
            TestCaseSpec({"s": "bbaaacbd", "k": 3}, 3, hidden=True),
        ],
    ),
    ProblemSpec(
        slug="rotate-image",
        title="Rotate Matrix 90 Degrees Clockwise",
        topic_slug="asymptotic-complexity",
        topic_label="Foundations, Simulation & Bitwise",
        difficulty="Medium",
        entry_point="rotate",
        input_adapters={},
        output_adapter="in_place_arg0",
        comparator="exact",
        optimal_time="O(n^2)",
        optimal_space="O(1)",
        pattern_number=31,
        pattern_name="Matrix Traversal",
        statement_md=(
            "Given an `n x n` 2D `matrix`, rotate the image by 90 degrees clockwise **in place** "
            "(modify `matrix` directly without allocating another 2D matrix)."
        ),
        constraints=["1 <= n <= 20", "-1000 <= matrix[r][c] <= 1000"],
        starter_code="def rotate(matrix: list[list[int]]) -> None:\n    pass\n",
        hints=[
            "Clockwise 90-degree rotation maps `(r, c) -> (c, n - 1 - r)`.",
            "Decompose `(r, c) -> (c, r) -> (c, n - 1 - r)` into two in-place reflections.",
            "First transpose across the main diagonal (`for r in range(n): for c in range(r + 1, n)`), then reverse each row.",
        ],
        invariant_note="Transpose followed by horizontal row reversal realizes exact 90-degree clockwise permutation.",
        test_cases=[
            TestCaseSpec({"matrix": [[1, 2, 3], [4, 5, 6], [7, 8, 9]]}, [[7, 4, 1], [8, 5, 2], [9, 6, 3]]),
            TestCaseSpec({"matrix": [[5, 1], [2, 4]]}, [[2, 5], [4, 1]]),
            TestCaseSpec({"matrix": [[1]]}, [[1]], hidden=True),
        ],
    ),
    ProblemSpec(
        slug="reverse-pairs",
        title="Reverse Pairs (Merge Sort Counting)",
        topic_slug="binary-search",
        topic_label="Binary Search & Divide-Conquer",
        difficulty="Hard",
        entry_point="reverse_pairs",
        input_adapters={},
        output_adapter="plain",
        comparator="exact",
        optimal_time="O(n log n)",
        optimal_space="O(n)",
        pattern_number=35,
        pattern_name="Merge Sort Applications",
        statement_md=(
            "Given integer array `nums`, return the count of pairs `(i, j)` such that `0 <= i < j < len(nums)` "
            "and `nums[i] > 2 * nums[j]`."
        ),
        constraints=["1 <= len(nums) <= 5 * 10^4", "-2^31 <= nums[i] <= 2^31 - 1"],
        starter_code="def reverse_pairs(nums: list[int]) -> int:\n    pass\n",
        hints=[
            "During merge sort on `[lo..hi]`, recursive calls already count pairs inside `[lo..mid]` and `[mid+1..hi]`.",
            "Because both halves are sorted, for increasing `i` in the left half, the pointer `j` in the right half where `nums[i] > 2 * nums[j]` only moves forward.",
            "Count cross-half pairs in `O(right - left)` with two pointers *before* merging the two sorted halves.",
        ],
        invariant_note="Monotonicity of sorted halves lets pointer j advance once across [mid+1..hi] in linear time per merge.",
        test_cases=[
            TestCaseSpec({"nums": [1, 3, 2, 3, 1]}, 2),
            TestCaseSpec({"nums": [2, 4, 3, 5, 1]}, 3),
            TestCaseSpec({"nums": [5, 4, 3, 2, 1]}, 4, hidden=True),
            TestCaseSpec({"nums": [-5, -5]}, 1, "(-5 > -10)", hidden=True),
        ],
    ),
    ProblemSpec(
        slug="kth-largest-quickselect",
        title="Kth Largest Element (3-Way Quickselect)",
        topic_slug="partition-sorting",
        topic_label="Quickselect, Cyclic & Bucket Sort",
        difficulty="Medium",
        entry_point="find_kth_largest",
        input_adapters={},
        output_adapter="plain",
        comparator="exact",
        optimal_time="O(n) avg",
        optimal_space="O(1) / O(n)",
        pattern_number=36,
        pattern_name="Quick Select / Partition",
        statement_md=(
            "Given integer array `nums` and integer `k`, return the `k`-th largest element in sorted order "
            "(not the `k`-th distinct element)."
        ),
        constraints=["1 <= k <= len(nums) <= 10^5", "-10^4 <= nums[i] <= 10^4"],
        starter_code="def find_kth_largest(nums: list[int], k: int) -> int:\n    pass\n",
        hints=[
            "3-way Dutch National Flag partition splits `nums` around a middle pivot into `greater`, `equal`, and `smaller`.",
            "If `k <= len(greater)`, recurse only into `greater`.",
            "If `k > len(greater) + len(equal)`, recurse into `smaller` with `k - len(greater) - len(equal)`; else return `pivot`.",
        ],
        invariant_note="3-way partitioning handles all-duplicate arrays in O(n) while pruning one side on average.",
        test_cases=[
            TestCaseSpec({"nums": [3, 2, 1, 5, 6, 4], "k": 2}, 5),
            TestCaseSpec({"nums": [3, 2, 3, 1, 2, 4, 5, 5, 6], "k": 4}, 4),
            TestCaseSpec({"nums": [2, 2, 2, 2], "k": 3}, 2, hidden=True),
        ],
    ),
    ProblemSpec(
        slug="first-missing-positive",
        title="First Missing Positive (Cyclic Sort)",
        topic_slug="partition-sorting",
        topic_label="Quickselect, Cyclic & Bucket Sort",
        difficulty="Hard",
        entry_point="first_missing_positive",
        input_adapters={},
        output_adapter="plain",
        comparator="exact",
        optimal_time="O(n)",
        optimal_space="O(1)",
        pattern_number=37,
        pattern_name="Cyclic Sort / Index Placement",
        statement_md=(
            "Given an unsorted integer array `nums`, return the smallest positive integer (`>= 1`) "
            "missing from `nums` in `O(n)` time and `O(1)` auxiliary space."
        ),
        constraints=["1 <= len(nums) <= 10^5", "-2^31 <= nums[i] <= 2^31 - 1"],
        starter_code="def first_missing_positive(nums: list[int]) -> int:\n    pass\n",
        hints=[
            "For an array of length `n`, the answer must lie inside `1 .. n + 1`.",
            "Use cyclic index placement: while `1 <= nums[i] <= n` and `nums[nums[i] - 1] != nums[i]`, swap `nums[i]` into slot `nums[i] - 1`.",
            "Each valid swap places at least one value into its permanent home slot (`<= n` swaps total); then scan for the first `nums[i] != i + 1`.",
        ],
        invariant_note="After cyclic placement, every present integer v in 1..n resides at index v - 1.",
        test_cases=[
            TestCaseSpec({"nums": [1, 2, 0]}, 3),
            TestCaseSpec({"nums": [3, 4, -1, 1]}, 2),
            TestCaseSpec({"nums": [7, 8, 9, 11, 12]}, 1),
            TestCaseSpec({"nums": [1, 1]}, 2, hidden=True),
            TestCaseSpec({"nums": [1, 2, 3]}, 4, hidden=True),
        ],
    ),
    ProblemSpec(
        slug="h-index-buckets",
        title="Researcher H-Index (Bucket Counting)",
        topic_slug="partition-sorting",
        topic_label="Quickselect, Cyclic & Bucket Sort",
        difficulty="Medium",
        entry_point="h_index",
        input_adapters={},
        output_adapter="plain",
        comparator="exact",
        optimal_time="O(n)",
        optimal_space="O(n)",
        pattern_number=38,
        pattern_name="Counting / Bucket Technique",
        statement_md=(
            "Given `citations` for `n` papers, return the maximum `h` such that at least `h` papers "
            "each have at least `h` citations, in `O(n)` time."
        ),
        constraints=["1 <= len(citations) <= 5000", "0 <= citations[i] <= 1000"],
        starter_code="def h_index(citations: list[int]) -> int:\n    pass\n",
        hints=[
            "The h-index can never exceed total paper count `n`.",
            "Allocate `buckets = [0] * (n + 1)` clamping `buckets[min(c, n)] += 1`.",
            "Accumulate `papers` backward from `h = n` down to `0` and return the first `h` where `papers >= h`.",
        ],
        invariant_note="Suffix sum over buckets[h..n] equals exact count of papers with >= h citations.",
        test_cases=[
            TestCaseSpec({"citations": [3, 0, 6, 1, 5]}, 3),
            TestCaseSpec({"citations": [1, 3, 1]}, 1),
            TestCaseSpec({"citations": [0, 0]}, 0, hidden=True),
            TestCaseSpec({"citations": [100]}, 1, hidden=True),
        ],
    ),
    ProblemSpec(
        slug="lru-cache",
        title="LRU Cache",
        topic_slug="data-structure-design",
        topic_label="Data Structure Design & Tries",
        difficulty="Medium",
        entry_point="LRUCache",
        input_adapters={},
        output_adapter="class_design",
        comparator="exact",
        optimal_time="O(1) per op",
        optimal_space="O(capacity)",
        pattern_number=39,
        pattern_name="Design Data Structures",
        statement_md=(
            "Design an `LRUCache(capacity: int)` class supporting `get(key: int) -> int` (`-1` if absent) and "
            "`put(key: int, value: int) -> None` (evicting the least recently used key on overflow) in `O(1)` time."
        ),
        constraints=["1 <= capacity <= 3000", "0 <= key <= 10^4"],
        starter_code=(
            "class LRUCache:\n"
            "    def __init__(self, capacity: int) -> None:\n"
            "        pass\n\n"
            "    def get(self, key: int) -> int:\n"
            "        pass\n\n"
            "    def put(self, key: int, value: int) -> None:\n"
            "        pass\n"
        ),
        hints=[
            "Combine a hash map `key -> Node` with an intrusive doubly-linked list guarded by sentinel `head` and `tail` nodes (or `collections.OrderedDict`).",
            "Both `get` and `put` promote the touched node to most-recently-used position in `O(1)` pointer updates.",
            "When `len(cache) > capacity`, unlink and delete the least-recently-used node adjacent to the LRU sentinel.",
        ],
        invariant_note="List order strictly reflects recency from LRU sentinel to MRU sentinel, mirrored 1-to-1 in the dict.",
        test_cases=[
            TestCaseSpec(
                {
                    "ops": ["LRUCache", "put", "put", "get", "put", "get", "put", "get", "get", "get"],
                    "args": [[2], [1, 1], [2, 2], [1], [3, 3], [2], [4, 4], [1], [3], [4]],
                },
                [None, None, None, 1, None, -1, None, -1, 3, 4],
            ),
            TestCaseSpec(
                {"ops": ["LRUCache", "put", "put", "get"], "args": [[1], [2, 1], [2, 2], [2]]},
                [None, None, None, 2],
                hidden=True,
            ),
        ],
    ),
]
