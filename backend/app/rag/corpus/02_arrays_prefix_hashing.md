---
topic: Arrays, Prefix Sums, and Hashing
category: Arrays and Strings
difficulty: beginner
prerequisites: asymptotic-complexity
---

## Core Invariant

An array stores contiguous elements supporting `O(1)` random index reads and `O(n)` middle insertions or deletions. Pairing a single left-to-right scan with either a prefix accumulator or a hash table converts quadratic `O(n^2)` pair/subarray searches into `O(n)` single-pass algorithms.

For prefix sums, define `P[0] = 0` and `P[i] = nums[0] + ... + nums[i - 1]`. Any contiguous range sum `nums[l..r]` equals `P[r + 1] - P[l]` in `O(1)` time. When counting subarrays summing to `k` in arrays that include negative numbers (where sliding window monotonicity fails), store frequencies of seen prefix sums: `P[r + 1] - P[l] == k` rearranges to `P[l] == P[r + 1] - k`.

## Canonical Python Template

```python
from collections import defaultdict

def subarray_sum_count(nums: list[int], target: int) -> int:
    seen = defaultdict(int)
    seen[0] = 1
    running = 0
    count = 0
    for val in nums:
        running += val
        count += seen[running - target]
        seen[running] += 1
    return count
```

## Hash Map Lookup Discipline

A hash table (`dict` or `set`) provides `O(1)` expected lookup and insertion, trading `O(n)` space to eliminate nested linear scans. In complement problems (`a + b == target`), query `target - x` before inserting `x` so an element is never paired with itself at the same index.

## Common Failure Modes

- Omitting the base entry `seen[0] = 1` in prefix-sum maps, which misses subarrays starting at index `0`.
- Using sliding window instead of prefix-sum hashing when negative numbers exist; adding a negative item shrinks a window sum rather than growing it, breaking the shrink invariant.
- Mutating an input array in place without confirming whether callers depend on original index order.
