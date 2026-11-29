---
topic: Graph Shortest Path Algorithms
category: Graphs
difficulty: advanced
prerequisites: topological-sort, heaps-priority-queues
---

## Algorithm Selection Matrix

Edge weights dictate the exact shortest-path algorithm and runtime:
- **Unweighted (`w = 1`)**: FIFO BFS in `O(V + E)`.
- **Binary weights (`w in {0, 1}`)**: **0-1 BFS** with `deque` (`appendleft` for `0`-weight edges, `append` for `1`-weight edges) in `O(V + E)`.
- **Non-negative weights (`w >= 0`)**: **Dijkstra's Algorithm** with min-heap in `O((V + E) log V)`.
- **Negative weights or bounded `<= K` stops**: **Bellman-Ford** edge relaxation in `O(V * E)` (or `O(K * E)`).

## Dijkstra Greedy Invariant

Dijkstra pops `(d, u)` with minimum tentative distance from the priority queue. Because all remaining edge weights are `>= 0`, no future detour through an unpopped node `x` (where `dist[x] >= d`) can produce a shorter path to `u`. Skipping stale heap entries via `if d > dist[u]: continue` avoids needing a `decrease-key` heap primitive.

## Canonical Python Template

```python
import heapq

def dijkstra(n: int, adj: list[list[tuple[int, int]]], src: int) -> list[float]:
    dist = [float("inf")] * n
    dist[src] = 0.0
    heap: list[tuple[float, int]] = [(0.0, src)]

    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue
        for v, weight in adj[u]:
            cand = d + weight
            if cand < dist[v]:
                dist[v] = cand
                heapq.heappush(heap, (cand, v))
    return dist
```

## Common Failure Modes

- Running Dijkstra on graphs with negative edge weights, where popping a node early locks in a suboptimal distance before a negative-weight shortcut is discovered.
- Marking nodes permanently visited at *push* time instead of checking `if d > dist[u]: continue` at *pop* time, preventing shorter weighted relaxations.
