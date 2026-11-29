---
topic: Interval Merging and Sweep Line
category: Greedy
difficulty: intermediate
prerequisites: greedy-exchange-proofs, heaps-priority-queues
---

## Core Invariant

Sorting intervals by start coordinate `intervals.sort(key=lambda x: x[0])` establishes a key geometric invariant: any interval that overlaps the current merged block `[cur_start, cur_end]` must appear immediately next in sorted order with `next_start <= cur_end`. Once `next_start > cur_end`, no later interval can ever overlap `[cur_start, cur_end]`.

Total runtime is dominated by sorting: `O(n log n)` time and `O(n)` output space.

## Canonical Python Template

```python
def merge_intervals(intervals: list[list[int]]) -> list[list[int]]:
    if not intervals:
        return []
    ordered = sorted(intervals, key=lambda pair: pair[0])
    merged = [ordered[0][:]]

    for start, end in ordered[1:]:
        if start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged
```

## Sweep Line and Concurrent Peak Counting (*Meeting Rooms II*)

To count maximum simultaneous overlapping intervals:
1. **Event Sweep**: Emit `(start, +1)` and `(end, -1)` events; sort with `-1` before `+1` on ties when half-open `[start, end)` intervals can share endpoints without conflicting. Track running `active` sum and `peak = max(peak, active)`.
2. **Min-Heap of End Times**: Sort intervals by `start`; keep active room end times in a min-heap; if `heap[0] <= start`, pop and reuse that room before pushing `end`. Peak `len(heap)` equals minimum rooms required.

## Common Failure Modes

- Writing `merged[-1][1] = end` instead of `max(merged[-1][1], end)`, which shrinks `[1, 10]` to `[1, 4]` when followed by a nested interval `[2, 4]`.
