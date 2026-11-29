---
topic: Disjoint Set (Union-Find)
category: Graphs
difficulty: intermediate
prerequisites: arrays-prefix-hashing
---

## Core Invariant

Disjoint Set Union (DSU) maintains dynamic equivalence classes (connected components) under incremental edge additions. Combining **path compression** in `find(x)` with **union by size/rank** in `union(a, b)` achieves `O(alpha(V))` amortized time per operation (effectively `O(1)` constant time, where `alpha` is the inverse Ackermann function) and `O(V)` space.

Every `union(u, v)` returns `False` if `find(u) == find(v)` (indicating edge `(u, v)` closes an undirected cycle) or `True` when merging two distinct components (decrementing component count by `1`).

## Canonical Python Template

```python
class DisjointSet:
    def __init__(self, n: int) -> None:
        self.parent = list(range(n))
        self.size = [1] * n
        self.components = n

    def find(self, x: int) -> int:
        while x != self.parent[x]:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> bool:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.size[ra] < self.size[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        self.size[ra] += self.size[rb]
        self.components -= 1
        return True
```

## When to Prefer DSU over DFS/BFS

Choose DSU when edges arrive online, when Kruskal's Minimum Spanning Tree processes edges sorted by weight, or when offline queries with edge deletions can be reversed into edge additions in reverse chronological order. Note that DSU handles **undirected** connectivity, not directed cycle detection.

## Common Failure Modes

- Linking `self.parent[b] = a` instead of `self.parent[rb] = ra` (connecting nodes instead of component roots, corrupting the forest).
