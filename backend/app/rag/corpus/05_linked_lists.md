---
topic: Linked Lists and Fast-Slow Pointers
category: Linked Lists
difficulty: beginner
prerequisites: two-pointers
---

## Core Invariant

Linked lists trade `O(1)` random indexing for `O(1)` pointer splicing once a predecessor node is known. Almost every bug stems from losing `nxt = curr.next` before overwriting `curr.next`, or failing when the head node itself is deleted or moved.

A sentinel **dummy node** (`dummy = ListNode(0, head)`) guarantees every real node has a non-null predecessor, collapsing head-deletion and empty-list special cases into uniform pointer assignments.

## Floyd Cycle Detection and Middle Split

Moving `slow` by 1 hop and `fast` by 2 hops establishes two exact invariants:
1. **Acyclic list**: When `fast` reaches the end (`fast is None` or `fast.next is None`), `slow` sits at the middle node (`n // 2`), giving `O(n)` midpoint lookup in `O(1)` space.
2. **Cyclic list**: `fast` gains 1 node per step on `slow` inside the cycle of length `C`, so they must collide within `C` steps after `slow` enters the cycle. Resetting one pointer to `head` and advancing both 1 step at a time meets at the exact cycle entry node (`L = kC - offset`).

## Canonical Python Template

```python
class ListNode:
    def __init__(self, val: int = 0, next: "ListNode | None" = None) -> None:
        self.val = val
        self.next = next

def reverse_list(head: ListNode | None) -> ListNode | None:
    prev: ListNode | None = None
    curr = head
    while curr is not None:
        nxt = curr.next
        curr.next = prev
        prev = curr
        curr = nxt
    return prev
```

## Common Failure Modes

- Checking `while fast.next and fast:` in the wrong order, raising `AttributeError` when `fast` is `None`.
- Forgetting to sever the tail pointer (`mid_prev.next = None`) when splitting a list for merge sort or palindrome reorder, creating an unintended cycle.
