---
topic: Greedy Algorithms and Exchange Arguments
category: Greedy
difficulty: intermediate
prerequisites: asymptotic-complexity
---

## Core Invariant

A greedy algorithm commits irrevocably to a locally optimal choice at each step without backtracking or exploring alternate subtrees. It is valid only when the problem satisfies both **optimal substructure** and the **greedy-choice property**, typically proven via an **exchange argument**: take any hypothetical optimal solution `OPT` that differs from the greedy choice `G`, swap one decision in `OPT` for `G`'s choice, and show feasibility holds while objective quality never worsens.

## Classic Greedy Proofs

- **Activity Selection (Maximum Non-Overlapping Intervals)**: Sort intervals by **earliest finish time** `end`. Picking the interval that finishes earliest leaves the maximum remaining timeline `[end, +inf)` for subsequent intervals; swapping `OPT`'s first interval with the earliest-finishing one never creates an overlap.
- **Jump Game Reachability**: Track a single scalar `farthest = max(farthest, i + nums[i])` while `i <= farthest` in `O(n)` time and `O(1)` space rather than building an `O(n^2)` reachability DP table.

## When Greedy Fails (Counterexample Discipline)

Before coding a greedy heuristic, test a 3-item counterexample. In *Coin Change* with coins `[1, 3, 4]` and `amount = 6`, greedy picks `4 + 1 + 1` (3 coins), whereas dynamic programming finds `3 + 3` (2 coins). Whenever a greedy step restricts future combinations unevenly, switch to dynamic programming.

## Common Failure Modes

- Sorting intervals by `start` time instead of `end` time when maximizing the count of non-overlapping intervals (one long early-starting interval blocks several short intervals).
