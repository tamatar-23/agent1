---
topic: Python Standard Library Complexity Reference
category: Foundations
difficulty: beginner
prerequisites: asymptotic-complexity
---

## Container Operation Costs

Choosing the wrong Python container silently turns an optimal `O(n)` algorithm into `O(n^2)` TLE:

- **`list` (dynamic array)**: `append()`, `pop()`, `arr[i]` are `O(1)` amortized. `insert(0, x)`, `pop(0)`, `x in arr`, and `arr.remove(x)` are all **`O(n)`**. Slicing `arr[a:b]` allocates and copies in `O(b - a)`.
- **`collections.deque` (doubly linked block queue)**: `append`, `appendleft`, `pop`, `popleft` are all **`O(1)`**. Middle indexing `dq[k]` is `O(k)`.
- **`dict` / `set` (open-addressed hash table)**: average lookup, insert, delete are `O(1)`; keys must be hashable (`tuple`, `str`, `int`, `frozenset`, never `list` or `set`).
- **`heapq` (min-heap over `list`)**: `heapify(arr)` is `O(n)`; `heappush` and `heappop` are `O(log n)`; `nsmallest(k, it)` is `O(n log k)`.
- **`bisect` (binary search on sorted sequence)**: `bisect_left` (lower bound, first index `>= x`) and `bisect_right` (upper bound, first index `> x`) run in `O(log n)` comparisons. Note that `insort` still costs `O(n)` because `list.insert` shifts elements.

## Canonical Idioms

```python
from bisect import bisect_left
from collections import Counter, defaultdict, deque
from functools import cache

# Lower bound in sorted array: index of x if present
def find_exact(sorted_nums: list[int], target: int) -> int:
    idx = bisect_left(sorted_nums, target)
    if idx < len(sorted_nums) and sorted_nums[idx] == target:
        return idx
    return -1
```

## Common Failure Modes

- Building strings via repeated `out += piece` in a loop instead of `"".join(pieces)`.
- Calling `min(window)` or `sum(nums[l:r])` inside an `O(n)` loop, adding a hidden `O(n)` inner scan.
