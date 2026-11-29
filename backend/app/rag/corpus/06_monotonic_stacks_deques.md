---
topic: Monotonic Stacks and Deques
category: Stacks and Queues
difficulty: intermediate
prerequisites: arrays-prefix-hashing
---

## Core Invariant

A **monotonic stack** maintains indices whose values stay strictly increasing or decreasing from bottom to top. Whenever a new element `nums[i]` breaks monotonicity, popping an index `j` resolves `i` as the **nearest greater (or smaller) element to the right of `j`**, while the element remaining below `j` on the stack is the **nearest greater (or smaller) element to the left of `j`**.

Because each index is pushed once and popped at most once, total time across `n` elements is `O(n)` with `O(n)` worst-case space.

## Monotonic Deque for Sliding Window Extremes

A `collections.deque` combines monotonic stack pruning at the back (`pop()`) with window-bound eviction at the front (`popleft()`). Storing indices in decreasing order of value keeps the current window maximum at `dq[0]` in `O(1)` amortized time per step.

## Canonical Python Template

```python
def next_warmer_days(temps: list[int]) -> list[int]:
    ans = [0] * len(temps)
    stack: list[int] = []  # indices with strictly decreasing temperatures
    for idx, temp in enumerate(temps):
        while stack and temps[stack[-1]] < temp:
            prev_idx = stack.pop()
            ans[prev_idx] = idx - prev_idx
        stack.append(idx)
    return ans
```

## Strict vs Non-Strict Inequality

When duplicate values exist (such as *Sum of Subarray Minimums* or *Largest Rectangle in Histogram*), avoid double-counting equal minima by using strict `<` on one side and non-strict `<=` on the other.

## Common Failure Modes

- Pushing values instead of indices onto the stack, making span widths (`idx - prev_idx`) impossible to compute.
- Using `list.pop(0)` (`O(n)` shift) instead of `collections.deque.popleft()` (`O(1)`) for sliding window deques.
