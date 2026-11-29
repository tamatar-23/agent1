---
topic: 1D Dynamic Programming and Recurrence Design
category: Dynamic Programming
difficulty: intermediate
prerequisites: backtracking-pruning
---

## Core Invariant

Dynamic programming solves optimization and counting problems exhibiting **overlapping subproblems** and **optimal substructure** by computing each distinct state once in topological dependency order. Every clean DP design states four elements before coding:
1. **State meaning**: exact English definition of `dp[i]` (for example, minimum coins to form sum `i`, or maximum non-adjacent loot from `nums[0..i - 1]`).
2. **Recurrence transition**: how `dp[i]` combines smaller solved states.
3. **Base cases**: `dp[0]` and unreachable sentinels (`float("inf")`).
4. **Iteration order & space reduction**: if `dp[i]` depends only on `dp[i - 1]` and `dp[i - 2]`, two scalar variables replace an `O(n)` array in `O(1)` space.

## Canonical Python Template

```python
def coin_change_min(coins: list[int], amount: int) -> int:
    inf = amount + 1
    dp = [inf] * (amount + 1)
    dp[0] = 0

    for a in range(1, amount + 1):
        for c in coins:
            if c <= a and dp[a - c] + 1 < dp[a]:
                dp[a] = dp[a - c] + 1

    return dp[amount] if dp[amount] <= amount else -1
```

## Top-Down Memoization vs Bottom-Up Tabulation

Top-down `@functools.cache` visits only reachable states lazily from the goal state, whereas bottom-up tabulation eliminates function-call overhead, avoids Python stack-depth limits on `n > 1000`, and unlocks rolling-variable `O(1)` space compression.

## Common Failure Modes

- Confusing **combinations** (outer loop over `coins`, inner loop over `amount` for *Coin Change II*) with **permutations** (outer loop over `amount`, inner loop over `coins` for *Combination Sum IV*).
