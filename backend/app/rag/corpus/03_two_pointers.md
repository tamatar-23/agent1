---
topic: Two Pointers and Invariant Proofs
category: Arrays and Strings
difficulty: beginner
prerequisites: arrays-prefix-hashing
---

## Core Invariant

Two-pointer algorithms maintain two indices (`left`, `right`) whose movement safely prunes an entire row or column of the `(i, j)` pair matrix on every step. In opposite-end scans over sorted or structured data, advancing one pointer discards `O(n)` dominated pairs at once, reducing `O(n^2)` search to `O(n)` time and `O(1)` extra space.

In *Container With Most Water*, area equals `min(h[left], h[right]) * (right - left)`. If `h[left] <= h[right]`, every container formed by keeping `left` and moving `right` inward has strictly smaller width and height capped at `h[left]`. Therefore `(left, k)` for all `left < k < right` cannot beat `(left, right)`, proving `left += 1` never discards an optimal solution.

## Canonical Python Template

```python
def two_sum_sorted(nums: list[int], target: int) -> tuple[int, int] | None:
    left, right = 0, len(nums) - 1
    while left < right:
        current = nums[left] + nums[right]
        if current == target:
            return (left, right)
        if current < target:
            left += 1
        else:
            right -= 1
    return None
```

## Same-Direction Read/Write Pointers

For in-place compaction (removing duplicates, partitioning zeros), keep a slow `write` index marking the boundary of valid output `[0..write - 1]` and a fast `read` index scanning `[0..n - 1]`. Every element at `idx < write` satisfies the output predicate.

## Common Failure Modes

- Applying opposite-end sum search on an unsorted array without sorting first (and losing original indices if indices are required).
- Infinite loops caused by forgetting to increment/decrement pointers inside duplicate-skipping branches (`3Sum`).
