---
topic: Binary Search and Monotonic Answer Spaces
category: Binary Search
difficulty: intermediate
prerequisites: arrays-prefix-hashing
---

## Core Invariant

Binary search requires **monotonicity**, not necessarily a sorted array. Given any boolean predicate `feasible(x)` over `[lo, hi]` that transitions once from `False` to `True` (`F, F, ..., F, T, T, ..., T`), binary search locates the exact boundary (first `True`) in `O(log(hi - lo) * cost(feasible))` time.

Maintaining the half-open or closed boundary invariant eliminates off-by-one infinite loops:
- To find the **minimum feasible `x`**: maintain `[lo, hi]` where `hi` is known feasible (or sentinel `max_possible`). Test `mid = lo + (hi - lo) // 2`. If `feasible(mid)` is `True`, set `hi = mid`; else set `lo = mid + 1`. Loop terminates at `lo == hi`.

## Canonical Python Template

```python
import math

def min_eating_speed(piles: list[int], hours: int) -> int:
    lo, hi = 1, max(piles)

    def can_finish(speed: int) -> bool:
        return sum((p + speed - 1) // speed for p in piles) <= hours

    while lo < hi:
        mid = (lo + hi) // 2
        if can_finish(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo
```

## Rotated and Partitioned Arrays

In a rotated sorted array with distinct elements, splitting at `mid` guarantees **at least one half (`[lo..mid]` or `[mid..hi]`) is strictly sorted**. Test whether `target` lies inside the sorted half's endpoints to discard half the range per step.

## Common Failure Modes

- Setting `lo = mid` alongside `mid = (lo + hi) // 2` when searching for the **last** `True` value: when `hi == lo + 1`, `mid` evaluates to `lo` and `lo = mid` loops forever (bias upward via `mid = (lo + hi + 1) // 2`).
- Setting initial `lo = 0` when `speed` appears in a division denominator `(p + speed - 1) // speed`, causing `ZeroDivisionError`.
