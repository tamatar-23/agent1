---
topic: Tree Construction, Codec Serialization, and Spine Flattening
category: Trees
difficulty: advanced
prerequisites: binary-trees-lca
---

## Reconstructing Trees from Preorder and Inorder

Preorder visits `[root, ...left_subtree..., ...right_subtree...]`, while inorder visits `[...left_subtree..., root, ...right_subtree...]`. Pre-indexing `inorder_pos = {val: idx}` in a dictionary locates the root split index `mid` in `O(1)` time rather than scanning linearly (`O(n^2)`). Advancing a shared `pre_idx` cursor and recursing on `[in_lo, mid - 1]` followed by `[mid + 1, in_hi]` reconstructs all `n` nodes in `O(n)` time and `O(n)` space.

## Self-Delimiting Preorder Serialization (`Codec`)

A single traversal without null markers is ambiguous, whereas preorder traversal emitting an explicit sentinel (`"#"`) for every `None` child forms a **bijective prefix code** (a full binary tree grammar). Deserialization consumes an iterator token by token in `O(n)` time: `"#"` returns `None`, and any value constructs `TreeNode(int(tok))` followed recursively by `.left` and `.right`.

## Morris O(1)-Space Preorder Flattening and Euler Tours

- **Morris Tree Flattening (*Flatten Binary Tree to Linked List*)**: Whenever `curr.left` is non-null, walk down `curr.left`'s right spine to find its rightmost predecessor `pred`, splice `pred.right = curr.right`, move `curr.right = curr.left`, and set `curr.left = None` in `O(n)` time and `O(1)` auxiliary space.
- **Euler Tour Subtree Mapping**: Recording entry timestamp `tin[u]` and exit timestamp `tout[u]` during DFS maps every subtree `u` onto the contiguous array interval `[tin[u], tout[u]]`, reducing subtree sum/max queries to 1D range queries.
