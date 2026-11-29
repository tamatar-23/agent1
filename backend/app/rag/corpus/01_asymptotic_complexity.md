---
topic: Asymptotic and Amortized Complexity
category: Foundations
difficulty: beginner
prerequisites:
---

## Core Invariant

Big-O notation bounds how worst-case runtime or auxiliary memory scales as input size `n` approaches infinity. Constant factors and lower-order terms drop out so algorithms can be compared strictly by growth rate: `O(1) < O(log n) < O(n) < O(n log n) < O(n^2) < O(2^n) < O(n!)`.

Space complexity measures extra memory allocated beyond the input buffer itself. Call-stack frames count toward auxiliary space: a recursive function reaching depth `h` consumes at least `O(h)` stack space even if it allocates zero heap containers.

## Amortized Analysis

Worst-case per-operation bounds can overstate total cost when expensive operations happen rarely. Dynamic array resizing (`list.append` in Python) doubles capacity when full, copying `k` items once after `k` cheap `O(1)` appends. Using the accounting method, charging 3 units per append pays for both the immediate write and its future copy, yielding `O(1)` amortized time per append and `O(n)` total across `n` appends.

The same argument governs monotonic stacks, two-pointer scans, and sliding windows: if each element enters and leaves the structure at most once, `n` iterations execute at most `2n` structural updates, giving `O(n)` total work despite an inner `while` loop.

## Input Size to Target Complexity Mapping

Constraint ceilings on `n` narrow candidate patterns before writing code:
- `n <= 20`: `O(2^n)` subsets or `O(n * 2^n)` bitmask dynamic programming.
- `n <= 500`: `O(n^3)` Floyd-Warshall or interval DP.
- `n <= 5,000`: `O(n^2)` nested scans or 2D dynamic programming.
- `n <= 200,000`: `O(n log n)` sorting, heap, or binary search on answer, or `O(n)` linear scan.
- `n >= 10^7`: `O(log n)` binary search or `O(1)` closed-form math.

## Common Failure Modes

- Counting string concatenation `s += ch` inside a loop as `O(1)` in languages with immutable strings, or slicing `arr[i:]` inside recursion (`O(k)` copy per call, turning `O(n)` traversal into `O(n^2)`).
- Confusing `O(n log n)` comparison sorting lower bounds with `O(n + U)` bucket or counting sort when keys come from a small bounded integer universe `U`.
