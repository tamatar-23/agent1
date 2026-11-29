---
topic: Tries and Prefix Matching
category: Trees
difficulty: intermediate
prerequisites: binary-trees-lca
---

## Core Invariant

A Trie (prefix tree) indexes strings character by character along root-to-node paths so all words sharing a common prefix share the same ancestor path. Lookup, insertion, and prefix existence (`starts_with`) run in `O(L)` time where `L` is query length, independent of the dictionary cardinality `N`.

## Canonical Python Template

```python
class TrieNode:
    __slots__ = ("children", "is_word")

    def __init__(self) -> None:
        self.children: dict[str, TrieNode] = {}
        self.is_word: bool = False

class Trie:
    def __init__(self) -> None:
        self.root = TrieNode()

    def insert(self, word: str) -> None:
        node = self.root
        for ch in word:
            node = node.children.setdefault(ch, TrieNode())
        node.is_word = True
```

## Grid Backtracking Pruning and Bitwise Tries

- **Multi-Word Grid Search (*Word Search II*)**: Instead of running `N` separate grid DFS searches, walk the grid and the Trie simultaneously. Abort any DFS branch immediately when `board[r][c]` is absent from `trie_node.children`, and prune matched leaf nodes once found.
- **Maximum Pair XOR**: Insert 32-bit integers MSB-to-LSB into a binary `{0, 1}` Trie. For each number `x`, greedily step toward the opposite bit `1 - bit` at every level from bit `31` down to `0` in `O(32)` per element.

## Common Failure Modes

- Confusing path existence (`node is not None`, valid prefix) with word membership (`node.is_word is True`, complete inserted word).
