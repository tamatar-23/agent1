---
topic: Heaps, Priority Queues, and Streaming Medians
category: Heaps
difficulty: intermediate
prerequisites: binary-trees-lca
---

## Core Invariant

A binary heap is an array-backed complete binary tree satisfying the **heap-order property**: every parent key is `<=` its children in a min-heap (or `>=` in a max-heap). Root peek is `O(1)`, `heappush` and `heappop` are `O(log n)`, and bottom-up `heapify` builds a heap from `n` unsorted items in `O(n)` linear time via geometric work decay across tree levels.

Python's `heapq` implements a **min-heap**. Simulate a max-heap over numeric keys by storing negated values `-x`.

## Top-K and K-Way Merge

- **K-th Largest / Top-K Frequent**: Maintain a min-heap of bounded size `k`. Push items and pop whenever `len(heap) > k`. The smallest among the top `k` sits at `heap[0]` in `O(n log k)` time and `O(k)` memory, beating full `O(n log n)` sorting when `k << n`.
- **Two-Heap Running Median**: Partition seen numbers into a max-heap `lower` (smaller half) and min-heap `upper` (larger half) with size invariant `0 <= len(lower) - len(upper) <= 1` and order invariant `max(lower) <= min(upper)`.

## Canonical Python Template

```python
import heapq
from collections import Counter

def top_k_frequent(nums: list[int], k: int) -> list[int]:
    counts = Counter(nums)
    heap: list[tuple[int, int]] = []
    for num, freq in counts.items():
        heapq.heappush(heap, (freq, num))
        if len(heap) > k:
            heapq.heappop(heap)
    return [num for _, num in heap]
```

## Common Failure Modes

- Pushing tuples `(priority, obj)` into `heapq` where `obj` does not implement `<`; when priorities tie, Python compares the second tuple field and raises `TypeError` (insert a monotonic tie-breaker `(priority, seq, obj)`).
- Mistaking a heap for a sorted array: iterating `for x in heap` yields heap-array order, not sorted order.
