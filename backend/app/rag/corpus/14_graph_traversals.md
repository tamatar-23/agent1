---
topic: Graph Traversals and Cycle Detection
category: Graphs
difficulty: intermediate
prerequisites: queues-bfs-state-search
---

## Core Invariant

A graph `G = (V, E)` represented via an **adjacency list** consumes `O(V + E)` memory and visits all reachable vertices and edges in `O(V + E)` time, outperforming `O(V^2)` adjacency matrices on sparse graphs (`E << V^2`). Implicit grid graphs treat valid `(r, c)` cells as vertices with up to 4 or 8 neighbors.

## Undirected vs Directed Cycle Detection

- **Undirected graph**: Track `visited` and the immediate `parent` in DFS. Seeing an already-visited neighbor `nei != parent` proves a cycle.
- **Directed graph**: A single boolean `visited` set is **wrong** because two paths converging on a shared finished sink (`A -> C` and `B -> C`) do not form a cycle. Use **3-color state tracking**:
  - `0` (`UNVISITED`): not yet entered.
  - `1` (`VISITING` / active on current recursion stack): encountering a neighbor in state `1` proves a back-edge and a directed cycle.
  - `2` (`VISITED` / fully explored): safe DAG memoized subgraph.

## Canonical Python Template

```python
def count_islands(grid: list[list[str]]) -> int:
    if not grid:
        return 0
    rows, cols = len(grid), len(grid[0])
    seen: set[tuple[int, int]] = set()
    islands = 0

    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == "1" and (r, c) not in seen:
                islands += 1
                stack = [(r, c)]
                seen.add((r, c))
                while stack:
                    cr, cc = stack.pop()
                    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nr, nc = cr + dr, cc + dc
                        if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] == "1" and (nr, nc) not in seen:
                            seen.add((nr, nc))
                            stack.append((nr, nc))
    return islands
```

## Common Failure Modes

- Hitting Python's default recursion limit (`1000`) via recursive DFS on large grids (`200 x 200 = 40,000` cells); iterative DFS with an explicit stack or `deque` BFS avoids `RecursionError`.
