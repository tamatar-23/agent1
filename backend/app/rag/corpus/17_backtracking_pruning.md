---
topic: Backtracking and Branch-and-Bound Pruning
category: Backtracking
difficulty: intermediate
prerequisites: binary-trees-lca
---

## Core Invariant

Backtracking performs depth-first search over an implicit state-space tree by mutating a single shared `path` container under the strict symmetry `choose -> explore -> unchoose`. Undoing every mutation after the recursive call restores the exact parent state in `O(1)` amortized step overhead, avoiding expensive list copies on every branch (`O(d)` stack overhead instead of `O(d^2)` copies, plus output construction).

## Canonical Python Template

```python
def subsets_unique(nums: list[int]) -> list[list[int]]:
    nums.sort()
    res: list[list[int]] = []
    path: list[int] = []

    def dfs(start: int) -> None:
        res.append(path.copy())
        for i in range(start, len(nums)):
            if i > start and nums[i] == nums[i - 1]:
                continue  # skip duplicate branch at same tree depth
            path.append(nums[i])
            dfs(i + 1)
            path.pop()

    dfs(0)
    return res
```

## Duplicate Elimination and Early Pruning

- **Combinations / Subsets with duplicates**: Sort `nums` once and skip `i > start and nums[i] == nums[i - 1]` so identical values are never chosen twice as the *first* branch from the same parent depth.
- **Sorted Sum Pruning**: When candidates are positive and sorted ascending, `if remaining < nums[i]: break` terminates the entire sibling loop immediately rather than merely `continue`-ing.

## Common Failure Modes

- Appending `res.append(path)` without `.copy()`, leaving `res` filled with references to the same empty list `[]` once backtracking unwinds.
