---
topic: Sliding Window Patterns
category: Arrays and Strings
difficulty: intermediate
prerequisites: two-pointers
---

## Core Invariant

Sliding window maintains a contiguous range `[left, right]` alongside incremental window state (character counts, distinct count, running sum). It requires a monotonic validity property: if `[left, right]` violates a constraint, `[left, right + 1]` also violates it (for maximum-length windows), or if `[left, right]` satisfies a requirement, shrinking `left` tests whether a tighter window still holds (for minimum-length windows).

Each index `right` advances `n` times and `left` advances at most `n` times, guaranteeing `O(n)` time complexity when window updates run in `O(1)`.

## Canonical Python Template

```python
from collections import Counter

def min_covering_window(s: str, required: str) -> str:
    need = Counter(required)
    missing = len(required)
    left = 0
    best_start, best_len = 0, len(s) + 1

    for right, ch in enumerate(s):
        if need[ch] > 0:
            missing -= 1
        need[ch] -= 1

        while missing == 0:
            if right - left + 1 < best_len:
                best_start, best_len = left, right - left + 1
            out_ch = s[left]
            need[out_ch] += 1
            if need[out_ch] > 0:
                missing += 1
            left += 1

    return "" if best_len > len(s) else s[best_start : best_start + best_len]
```

## Fixed vs Variable Windows

- **Fixed-size window `k`**: Add `nums[right]`, evict `nums[right - k]` once `right >= k`, query state once per step.
- **Longest valid window**: Expand `right`; `while` invalid, advance `left`; record `max(ans, right - left + 1)` after restoration.
- **Shortest valid window**: Expand `right`; `while` valid, record `min(ans, right - left + 1)` inside the loop before advancing `left`.

## Common Failure Modes

- Recomputing `max(counter.values())` or scanning 26/128 keys carelessly when `O(1)` incremental counters suffice.
- Updating `best_len` outside the `while` loop on shortest-window problems, where the window is already invalid after exiting the loop.
