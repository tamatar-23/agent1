---
topic: Bit Manipulation and Bitmask States
category: Foundations
difficulty: intermediate
prerequisites: asymptotic-complexity
---

## Core Invariant

Bitwise operators manipulate integer bits in `O(1)` register operations:
- `x & (x - 1)` clears the **lowest set `1`-bit** of `x` (yielding `O(popcount(x))` set-bit loops and `x > 0 and (x & (x - 1)) == 0` power-of-two tests).
- `x & -x` isolates the **lowest set `1`-bit** (used in Fenwick / Binary Indexed Trees).
- XOR (`^`) is associative, commutative, has identity `x ^ 0 == x`, and self-inverse `x ^ x == 0`, canceling paired elements in `O(n)` time and `O(1)` space.

## Subset Bitmask Representation

For small sets (`n <= 20`), an integer `mask` in `[0, (1 << n) - 1]` encodes a boolean subset in a single machine word:
- Test element `i`: `(mask >> i) & 1`
- Add element `i`: `mask | (1 << i)`
- Remove element `i`: `mask & ~(1 << i)`
- Enumerate all non-empty submasks of `mask` in `O(3^n)` total across all masks: `sub = (sub - 1) & mask`.

## Python Arbitrary-Precision Signed Caveat

Unlike C++ or Java 32-bit two's-complement integers, Python `int` has arbitrary precision: `~0` is `-1` with infinitely many virtual leading `1` bits. When translating 32-bit bitwise tricks (`Single Number II`, `Sum of Two Integers`), mask intermediate results with `MASK = 0xFFFFFFFF` and convert negative results via `res if res < 0x80000000 else ~(res ^ MASK)`.

## Common Failure Modes

- Writing `mask & 1 << i == 1` without parentheses; `+` and `<<` bind tighter than `&`, and `1 << i` equals `2^i` rather than `1` when `i > 0` (test `(mask >> i) & 1 == 1`).
