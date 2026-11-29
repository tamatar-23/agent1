---
topic: Binary Trees, Traversals, and LCA
category: Trees
difficulty: intermediate
prerequisites: linked-lists, queues-bfs-state-search
---

## Core Invariant

Binary tree algorithms split into two information-flow patterns:
1. **Top-down (preorder parameters)**: Pass accumulated constraints or prefix state from parent to child (path sum so far, min/max bounds).
2. **Bottom-up (postorder return values)**: Compute left and right subtree summaries first, combine them at `node`, and return a single invariant value upward (height, diameter candidate, Lowest Common Ancestor).

Every traversal visits `n` nodes in `O(n)` time. Recursive DFS uses `O(h)` call-stack space (`O(log n)` balanced, `O(n)` skewed), while level-order BFS uses `O(w)` queue space where `w <= (n + 1) // 2` is maximum level width.

## Canonical Python Template

```python
def lowest_common_ancestor(root, p, q):
    if root is None or root is p or root is q:
        return root
    left = lowest_common_ancestor(root.left, p, q)
    right = lowest_common_ancestor(root.right, p, q)
    if left is not None and right is not None:
        return root
    return left if left is not None else right
```

## Global vs Returned State in Postorder

In diameter or maximum path sum problems, the path *through* `node` (`left_gain + node.val + right_gain`) updates the global best answer, whereas the value *returned* to `node`'s parent can extend down at most **one** branch (`node.val + max(left_gain, right_gain)`), because a valid simple path cannot fork twice.

## Common Failure Modes

- Treating leaf detection as `node is None` instead of `node.left is None and node.right is None` on minimum-depth or root-to-leaf path problems.
- Assuming standard LCA returns `None` when one target node does not exist in the tree (standard postorder LCA assumes both `p` and `q` are present unless existence flags are tracked).
