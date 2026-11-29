---
topic: Queues and Breadth-First State Search
category: Stacks and Queues
difficulty: intermediate
prerequisites: monotonic-stacks-deques
---

## Core Invariant

First-in, first-out queues explore state spaces in non-decreasing order of distance (edge hops) from the source set. Whenever every transition has uniform cost `1`, the first time BFS dequeues or marks a target state guarantees the minimum number of steps.

Multi-source BFS seeds the initial queue with **all** starting nodes at distance `0` simultaneously (such as all rotten cells or all `0`-cells in a matrix). Distance waves propagate outward in `O(V + E)` time instead of running `k` separate `O(V + E)` searches.

## Canonical Python Template

```python
from collections import deque

def shortest_grid_steps(grid: list[list[int]]) -> int:
    rows, cols = len(grid), len(grid[0])
    if grid[0][0] == 1 or grid[rows - 1][cols - 1] == 1:
        return -1
    queue = deque([(0, 0, 1)])
    visited = {(0, 0)}
    dirs = [(1, 0), (-1, 0), (0, 1), (0, -1)]

    while queue:
        r, c, dist = queue.popleft()
        if r == rows - 1 and c == cols - 1:
            return dist
        for dr, dc in dirs:
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] == 0 and (nr, nc) not in visited:
                visited.add((nr, nc))
                queue.append((nr, nc, dist + 1))
    return -1
```

## Enqueue-Time Visited Marking

Always mark `visited.add(next_state)` **at enqueue time**, before pushing to `deque`, never when popping. Waiting until pop time allows the same frontier node to be enqueued multiple times by neighbors in the same layer, blowing up queue memory from `O(V)` to `O(b^d)`.

## Common Failure Modes

- Applying plain FIFO BFS to graphs with heterogeneous positive edge weights, where a 2-edge path of weight `1 + 1 = 2` beats a 1-edge path of weight `5` (use Dijkstra or 0-1 BFS instead).
