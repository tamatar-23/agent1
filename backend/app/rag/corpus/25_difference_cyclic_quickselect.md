---
topic: Difference Arrays, Cyclic Sort, Bucket Counting, and Quickselect
category: Arrays and Sorting
difficulty: intermediate
prerequisites: arrays-prefix-hashing
---

## Difference Arrays for O(1) Range Updates

When `q` offline range updates add `delta` to every index in `[l, r]`, updating elements individually costs `O(q * n)`. Define a difference array `diff` of size `n + 1`: perform `diff[l] += delta` and `diff[r + 1] -= delta` in `O(1)` per update. Taking a single prefix sum over `diff` at the end reconstructs all final values in `O(n + q)` time. For half-open intervals `[from_km, to_km)` (such as *Car Pooling*), subtract at `diff[to_km]` directly because passengers alight before new riders board at `to_km`.

## Cyclic Sort and In-Place Index Placement

When values belong to `[1, n]` inside an array of length `n` (*First Missing Positive*, *Find All Duplicates*), each value `v` has a canonical home slot `v - 1`. While `1 <= nums[i] <= n` and `nums[nums[i] - 1] != nums[i]`, swap `nums[i]` with `nums[nums[i] - 1]`. Every swap places at least one element permanently into its home index, bounding total swaps to at most `n` (`O(n)` time and `O(1)` auxiliary space).

## Bucket Counting and 3-Way Quickselect

- **Bounded Bucket Counting (*H-Index*)**: Clamp counts above `n` into `bucket[n]` and scan backward from `n` down to `0` accumulating suffix counts in `O(n)` time, bypassing `O(n log n)` comparison sorting.
- **3-Way Dutch Partition Quickselect (*Kth Largest*)**: Partition around a random or middle pivot into `greater`, `equal`, and `smaller` bands. Recursing into only the single band containing rank `k` yields `O(n)` expected time (`n + n/2 + n/4 + ... <= 2n`), while the middle `equal` band prevents `O(n^2)` degradation on all-duplicate inputs.
