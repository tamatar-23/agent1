---
topic: Data Structure Design (LRU Cache, LFU, and Streaming Two-Heaps)
category: Data Structure Design
difficulty: advanced
prerequisites: linked-lists, heaps-priority-queues
---

## O(1) LRU Cache Invariant

Achieving strict `O(1)` worst-case `get` and `put` requires combining two structures that compensate for each other's weaknesses:
1. **Hash table (`dict[int, Node]`)**: Jumps directly to any cached node by key in `O(1)` time.
2. **Intrusive Doubly-Linked List with Sentinel `head` and `tail`**: Unlinks any known `Node` (`node.prev.next = node.next; node.next.prev = node.prev`) and re-inserts it next to the MRU sentinel in `O(1)` pointer assignments without scanning. Sentinel endpoints guarantee `node.prev` and `node.next` are never `None`, eliminating empty-list and singleton edge cases.

## Two-Heap Order Statistics (`MedianFinder`)

Partition streamed numbers dynamically into two heaps:
- `small`: max-heap (stored negated in Python `heapq`) holding the smaller `ceil(n / 2)` elements.
- `large`: min-heap holding the larger `floor(n / 2)` elements.

Maintaining two invariants after every `add_num` (`0 <= len(small) - len(large) <= 1` and `-small[0] <= large[0]`) yields `O(log n)` insertion via at most three heap operations and `O(1)` median lookup.

## Common Design Failure Modes

- Forgetting to store `key` on the doubly-linked `Node` in `LRUCache`; when evicting `lru = head.next`, you need `lru.key` to delete its entry from the hash map in `O(1)`.
- Updating an existing key's `value` in `LRUCache.put` without also promoting that node to most-recently-used position.
