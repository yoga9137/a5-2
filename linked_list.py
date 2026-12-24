"""이중 연결 리스트. 대상 노드를 알고 있으면 삽입·삭제·이동이 모두 O(1)이다."""


class Node:
    """값 하나와 앞뒤 노드 참조를 가진다."""

    __slots__ = ("value", "prev", "next", "owner")

    def __init__(self, value=None):
        self.value = value
        self.prev = None
        self.next = None
        self.owner = None  # 이 노드가 들어 있는 리스트. 다른 리스트의 노드를 지우는 실수를 막는다.


class LinkedList:
    """양 끝에 빈 보초(sentinel) 노드를 둔 이중 연결 리스트.

    보초가 있으면 실제 노드의 앞뒤가 절대 None이 아니므로
    맨 앞, 맨 뒤, 가운데를 구분하는 분기가 필요 없다.
    """

    def __init__(self):
        self._head = Node()
        self._tail = Node()
        self._head.next = self._tail
        self._tail.prev = self._head
        self._size = 0

    def __len__(self):
        return self._size

    def _link_after(self, anchor, node):
        """anchor 바로 뒤에 node를 끼운다. 바뀌는 참조는 항상 네 개다."""
        node.prev = anchor
        node.next = anchor.next
        anchor.next.prev = node
        anchor.next = node
        node.owner = self
        self._size += 1

    def push_front(self, value):
        """맨 앞에 넣고 만들어진 노드를 돌려준다."""
        node = Node(value)
        self._link_after(self._head, node)
        return node

    def push_back(self, value):
        """맨 뒤에 넣고 만들어진 노드를 돌려준다."""
        node = Node(value)
        self._link_after(self._tail.prev, node)
        return node

    def remove(self, node):
        """노드를 떼어 내고 값을 돌려준다. 순회하지 않으므로 O(1)이다."""
        if node.owner is not self:
            raise ValueError("이 리스트에 속한 노드가 아닙니다")
        node.prev.next = node.next
        node.next.prev = node.prev
        node.prev = node.next = node.owner = None
        self._size -= 1
        return node.value

    def move_to_front(self, node):
        """노드 객체를 그대로 유지한 채 맨 앞으로 옮긴다."""
        self.remove(node)
        self._link_after(self._head, node)

    def front(self):
        """첫 노드. 비어 있으면 None."""
        return self._head.next if self._size else None

    def back(self):
        """마지막 노드. 비어 있으면 None."""
        return self._tail.prev if self._size else None

    def pop_front(self):
        """맨 앞 값을 꺼낸다."""
        if not self._size:
            raise IndexError("빈 리스트입니다")
        return self.remove(self._head.next)

    def pop_back(self):
        """맨 뒤 값을 꺼낸다."""
        if not self._size:
            raise IndexError("빈 리스트입니다")
        return self.remove(self._tail.prev)

    def nodes(self):
        """앞에서부터 노드를 하나씩 내보낸다."""
        node = self._head.next
        while node is not self._tail:
            following = node.next  # 순회 중 현재 노드가 삭제돼도 이어 갈 수 있다
            yield node
            node = following

    def __iter__(self):
        for node in self.nodes():
            yield node.value

    def __reversed__(self):
        node = self._tail.prev
        while node is not self._head:
            previous = node.prev
            yield node.value
            node = previous
