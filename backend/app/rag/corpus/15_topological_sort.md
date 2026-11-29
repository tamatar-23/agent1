---
topic: Topological Sort and Dependency Ordering
category: Graphs
difficulty: intermediate
prerequisites: graph-traversals
---

## Core Invariant

A topological ordering of a directed graph `G = (V, E)` is a linear sequence of vertices such that for every directed edge `u -> v` (`u` must precede `v`), `u` appears before `v`. A valid topological ordering exists **if and only if `G` is a Directed Acyclic Graph (DAG)**.

**Kahn's Algorithm (Indegree BFS)** maintains `indegree[v]` (count of unsatisfied prerequisites). Vertices with `indegree == 0` enter a queue; popping `u` appends `u` to the order and decrements `indegree[v]` for each outgoing edge `u -> v`, enqueuing `v` the instant `indegree[v] == 0`. If `len(order) < V` upon termination, the remaining vertices belong to or depend on a directed cycle.

## Canonical Python Template

```python
from collections import deque

def topological_order(num_nodes: int, prerequisites: list[list[int]]) -> list[int]:
    adj: list[list[int]] = [[] for _ in range(num_nodes)]
    indegree = [0] * num_nodes
    for course, prereq in prerequisites:
        adj[prereq].append(course)
        indegree[course] += 1

    queue = deque(i for i in range(num_nodes) if indegree[i] == 0)
    order: list[int] = []

    while queue:
        u = queue.popleft()
        order.append(u)
        for v in adj[u]:
            indegree[v] -= 1
            if indegree[v] == 0:
                queue.append(v)

    return order if len(order) == num_nodes else []
```

## Parallel Semester / Longest DAG Path

Processing Kahn's queue **level by level** (`for _ in range(len(queue))`) counts the minimum parallel waves (semesters) needed to finish all tasks, and relaxing `dp[v] = max(dp[v], dp[u] + weight)` along topological order computes longest paths in `O(V + E)` time.

## Common Failure Modes

- Reversing edge direction (`course -> prereq` vs `prereq -> course`), emitting reversed dependency order.
- Returning `True` / partial `order` without verifying `len(order) == num_nodes` when cycles exist.
