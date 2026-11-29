---
topic: Minimum Spanning Trees, Bipartite Graphs, and Bitmask State BFS
category: Graphs
difficulty: advanced
prerequisites: shortest-paths, union-find, bit-manipulation
---

## Minimum Spanning Trees (Cut Property)

Given a connected undirected weighted graph, an MST connects all `V` vertices using `V - 1` edges of minimum total weight:
- **Kruskal's Algorithm (`O(E log E)`)**: Sort edges ascending by weight and greedily add `(u, v)` whenever `dsu.union(u, v)` merges two distinct components; best for sparse graphs.
- **Dense Prim's Algorithm (`O(V^2)`)**: On complete geometric graphs (*Min Cost to Connect All Points* where `E = V(V - 1)/2`), skip building an `O(V^2)` heap; instead maintain an `O(V)` array `min_dist[v]` to the partial tree and pick the minimum unvisited vertex in `V` iterations (`O(V^2)` time, `O(V)` space).

## Bipartite Verification via 2-Coloring

A graph is bipartite if and only if it contains **no cycle of odd length**. Run BFS or DFS across every connected component maintaining `color[u] in {-1, 0, +1}`. Assign uncolored neighbors `color[v] = -color[u]`; encountering an edge where `color[v] == color[u]` proves an odd cycle in `O(V + E)` time.

## Bitmask State-Space BFS

When revisiting vertices is legal and optimality depends on *which subset* of up to `n <= 12` targets has been visited (*Shortest Path Visiting All Nodes*), lift the graph into `V * 2^V` states `(u, mask)`. Because each transition increments walk length by `1`, multi-source FIFO BFS seeded with `(i, 1 << i)` for all `i` reaches `mask == (1 << n) - 1` in minimum steps in `O(n^2 * 2^n)` time.
