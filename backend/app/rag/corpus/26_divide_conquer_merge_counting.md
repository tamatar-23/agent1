---
topic: Binary Exponentiation, Divide-and-Conquer, and Merge Sort Counting
category: Divide and Conquer
difficulty: advanced
prerequisites: binary-search-monotonic
---

## Binary Exponentiation

Computing `x^n` via repeated multiplication takes `O(|n|)` steps. Decomposing the exponent in binary halves the exponent at each step: if `n` is odd, multiply `res *= x`; square `x *= x` and shift `n >>= 1`. The invariant `res * (x^n) == x_0^{n_0}` holds throughout in `O(log |n|)` multiplications and `O(1)` space.

## Invalid-Element Divide-and-Conquer Splitting

In *Longest Substring with At Least K Repeating Characters*, sliding window lacks monotonicity unless fixed to a target unique-character count `u in 1..26`. A cleaner divide-and-conquer invariant observes that any character occurring `< k` times in `s` can never cross a valid substring: splitting `s` at that character and solving subsegments recursively caps recursion depth at alphabet size `26`, running in `O(26 * n)` time.

## Merge Sort Inversion and Reverse-Pair Counting

Standard `merge_sort(lo, hi)` sorts `[lo..mid]` and `[mid + 1..hi]` recursively. Before merging those two sorted halves, cross-half pairs `(i, j)` with `i <= mid < j` satisfying a monotonic inequality such as `nums[i] > 2 * nums[j]` (*Reverse Pairs*) can be counted in `O(hi - lo)` linear time using a non-decreasing pointer `j` across the right half, yielding `O(n log n)` overall runtime.
