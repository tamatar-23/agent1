---
topic: Technical Interview Protocol and Verification Rubric
category: Interview Strategy
difficulty: beginner
prerequisites: asymptotic-complexity
---

## Six-Stage Problem Solving Protocol

Strong technical interview performance evaluates structured engineering reasoning across six stages:
1. **Clarify constraints (`2-3 min`)**: Confirm input domain (`n` bounds, negative values, duplicates, sorted order, graph connectivity/cycles, mutability, empty-input behavior, tie-breaking rules).
2. **State baseline (`1-2 min`)**: Articulate the straightforward brute-force approach and its exact time/space complexity in two sentences before optimizing.
3. **Establish invariant & complexity (`4-6 min`)**: Name the target data structure or algorithmic invariant, verify it fits the constraint ceiling on `n`, and state both time and auxiliary space complexity upfront.
4. **Write clean modular code (`12-18 min`)**: Use descriptive identifiers (`left`, `indegree`, `window_counts`), guard trivial base cases at the top, and avoid deeply nested four-level conditionals.
5. **Dry-run trace (`3-5 min`)**: Walk line by line through a small non-trivial input tracking concrete variable values rather than reading code aloud abstractly.
6. **Probe adversarial edge cases (`2-3 min`)**: Explicitly check empty/singleton inputs, all-duplicate arrays, strictly sorted or reverse-sorted inputs, negative integers, disconnected components, and integer boundary values.

## Grading Dimensions (0 to 5 Scale)

- **Problem Framing**: Did the candidate surface hidden edge constraints before writing code?
- **Algorithmic Optimality**: Does the chosen invariant achieve target asymptotic time and auxiliary space?
- **Implementation Craft**: Are pointer updates, loop bounds, and Python stdlib choices clean and bug-free?
- **Verification Rigor**: Did the candidate catch off-by-one or empty-input defects during dry-run before running tests?
