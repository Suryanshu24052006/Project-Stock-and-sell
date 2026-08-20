"""
LRU cache, implemented by hand with a HashMap + doubly linked list
rather than collections.OrderedDict, to actually demonstrate the O(1)
get/put mechanics instead of hiding behind the stdlib.

Applied here as a bounded "recently viewed tickers" watchlist: viewing
a symbol moves it to the front, and once the cache is full, the least
recently viewed symbol is evicted automatically.
"""
from typing import Any, Dict, List, Optional

# Sentinel so `get` can distinguish "key absent" from "key present, value
# is None". Returning bare None for both made a legitimately-cached None
# indistinguishable from a miss.
MISSING = object()


class _Node:
    __slots__ = ("key", "value", "prev", "next")

    def __init__(self, key: Any = None, value: Any = None):
        self.key = key
        self.value = value
        self.prev: Optional["_Node"] = None
        self.next: Optional["_Node"] = None


class LRUCache:
    def __init__(self, capacity: int):
        # A capacity of 0 or less used to blow up on the first put():
        # `len(self.map) >= self.capacity` was true immediately, so the
        # eviction path unlinked self.tail.prev -- which is the head
        # sentinel -- and head.prev is None, giving an AttributeError and
        # a corrupted list. There is no sensible zero-capacity LRU, so
        # reject it at construction instead.
        if capacity < 1:
            raise ValueError(f"capacity must be at least 1, got {capacity}")
        self.capacity = capacity
        self.map: Dict[Any, _Node] = {}
        # dummy head/tail sentinels: head.next is most-recently-used,
        # tail.prev is least-recently-used
        self.head = _Node()
        self.tail = _Node()
        self.head.next = self.tail
        self.tail.prev = self.head

    def _remove(self, node: _Node) -> None:
        node.prev.next = node.next
        node.next.prev = node.prev

    def _add_front(self, node: _Node) -> None:
        node.next = self.head.next
        node.prev = self.head
        self.head.next.prev = node
        self.head.next = node

    def get(self, key: Any, default: Any = None) -> Optional[Any]:
        """Fetch and promote to most-recently-used. O(1).

        Returns `default` (None unless overridden) on a miss. Pass the
        module-level MISSING sentinel as `default` when you need to tell
        a miss apart from a stored None."""
        if key not in self.map:
            return default
        node = self.map[key]
        self._remove(node)
        self._add_front(node)
        return node.value

    def __contains__(self, key: Any) -> bool:
        """Membership test that does NOT count as a view, so callers can
        check without disturbing recency order."""
        return key in self.map

    def __len__(self) -> int:
        return len(self.map)

    def put(self, key: Any, value: Any) -> None:
        if key in self.map:
            node = self.map[key]
            node.value = value
            self._remove(node)
            self._add_front(node)
            return
        if len(self.map) >= self.capacity:
            lru = self.tail.prev
            self._remove(lru)
            del self.map[lru.key]
        node = _Node(key, value)
        self.map[key] = node
        self._add_front(node)

    def keys_in_order(self) -> List[Any]:
        """Most-recently-used first."""
        result = []
        node = self.head.next
        while node is not self.tail:
            result.append(node.key)
            node = node.next
        return result
