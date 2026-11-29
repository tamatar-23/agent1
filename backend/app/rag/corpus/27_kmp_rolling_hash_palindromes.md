---
topic: KMP String Matching, Rolling Hash, and Palindrome Expansion
category: Strings
difficulty: intermediate
prerequisites: sliding-window
---

## Knuth-Morris-Pratt (KMP) Prefix Function

Naive substring search rewinds the text pointer `i` on mismatches, degrading to `O(n * m)` on repetitive strings like `"aaaa...ab"`. KMP precomputes `lps[k]` (the length of the longest proper prefix of `needle[0..k]` that is also a suffix of `needle[0..k]`) in `O(m)` time. During text scanning, `i` never moves backward; mismatches fall back via `j = lps[j - 1]`. Because `j` increments at most `n` times and decreases by at least `1` per fallback, total comparisons are bounded by `2n`, achieving deterministic `O(n + m)` time.

## Rabin-Karp Polynomial and Bit-Packed Rolling Hash

A rolling hash maintains an `O(1)` incremental fingerprint over a fixed window of length `L`:
- **Small alphabets (`{A, C, G, T}`)**: Pack 2 bits per character into a `2L`-bit integer mask `h = ((h << 2) | code[ch]) & ((1 << (2 * L)) - 1)` with zero hash collisions when `2L <= 60`.
- **General strings**: Compute `(h * BASE + ord(in_ch) - ord(out_ch) * BASE^L) % MOD` using a large prime modulus (such as `10^9 + 7` or double hashing) and verify slice equality on rare collisions.

## Center-Expansion Palindromes

Every palindrome of length `>= 1` is symmetric around one of `2n - 1` centers (`n` single-character odd centers `(i, i)` and `n - 1` between-character even centers `(i, i + 1)`). Expanding outward while `s[l] == s[r]` finds the longest palindromic substring in `O(n^2)` worst-case time and `O(1)` auxiliary memory.
