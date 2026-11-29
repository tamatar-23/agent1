---
topic: 2D Dynamic Programming, Knapsack, and Space Compression
category: Dynamic Programming
difficulty: advanced
prerequisites: 1d-dynamic-programming
---

## Core Invariant

Two-dimensional DP tracks two independent axes of progress: prefixes of two strings `(i, j)` (*Longest Common Subsequence*, *Edit Distance*), grid coordinates `(r, c)`, or item index vs remaining capacity `(i, cap)` (*0/1 Knapsack*).

In **0/1 Knapsack**, each item `i` can be chosen at most once. When compressing the 2D table `dp[i][cap]` into a single 1D array `dp[cap]`, iterate `cap` **backward from `W` down to `weight[i]`** so `dp[cap - weight[i]]` still holds row `i - 1` rather than reusing item `i` multiple times. Conversely, **Unbounded Knapsack** iterates `cap` **forward** specifically to allow repeated item selection.

## Canonical Python Template

```python
def longest_common_subsequence(a: str, b: str) -> int:
    if len(a) < len(b):
        a, b = b, a
    prev = [0] * (len(b) + 1)

    for ch_a in a:
        curr = [0] * (len(b) + 1)
        for j, ch_b in enumerate(b, start=1):
            if ch_a == ch_b:
                curr[j] = prev[j - 1] + 1
            else:
                curr[j] = max(prev[j], curr[j - 1])
        prev = curr
    return prev[-1]
```

## Complexity Bounds

Standard two-sequence DP over lengths `m` and `n` runs in `O(m * n)` time. Swapping inputs so `n = min(len(a), len(b))` and maintaining only `prev` and `curr` rows reduces auxiliary memory from `O(m * n)` to `O(min(m, n))`.

## Common Failure Modes

- Iterating capacity forward in 1D 0/1 Knapsack (`Partition Equal Subset Sum`), accidentally allowing a single element to be summed twice.
- Allocating `[[0] * cols] * rows` in Python, which aliases the same inner list reference across every row! Always write `[[0] * cols for _ in range(rows)]`.
