---
topic: Binary Search Trees and Order Statistics
category: Trees
difficulty: intermediate
prerequisites: binary-trees-lca
---

## Core Invariant

A Binary Search Tree enforces a **subtree-wide** ordering invariant at every node `u`: every key in `u.left` is strictly less than `u.val`, and every key in `u.right` is strictly greater than `u.val`. Checking only immediate children (`u.left.val < u.val < u.right.val`) is insufficient because a deep grandchild can violate an ancestor's bound.

Inorder traversal (`left -> root -> right`) visits BST keys in strictly increasing sorted order, turning `k`-th smallest lookup and successor/predecessor queries into stateful inorder walks in `O(h + k)` time.

## Canonical Python Template

```python
def is_valid_bst(root) -> bool:
    def check(node, low: float, high: float) -> bool:
        if node is None:
            return True
        if not (low < node.val < high):
            return False
        return check(node.left, low, node.val) and check(node.right, node.val, high)

    return check(root, float("-inf"), float("inf"))
```

## Search, Insert, and Delete Bounds

Guided root-to-leaf descent takes `O(h)` time and `O(1)` iterative space (`O(log n)` when height-balanced, degrading to `O(n)` on sorted insertions into an unbalanced BST). Deleting a two-child node replaces its value with its **inorder successor** (leftmost node in `u.right`) and deletes that successor from `u.right`.

## Common Failure Modes

- Using `<=` instead of `<` when duplicate keys are forbidden by the problem statement.
- Using `sys.maxsize` instead of `float("inf")` as initial bounds when node values can equal 64-bit integer extremes.
