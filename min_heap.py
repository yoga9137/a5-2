"""배열로 표현한 최소 힙. 부모의 우선순위는 항상 자식보다 작거나 같다."""


class MinHeap:
    """(우선순위, 값) 쌍을 저장한다. i의 부모는 (i-1)//2, 자식은 2i+1과 2i+2."""

    def __init__(self):
        self._items = []

    def __len__(self):
        return len(self._items)

    def push(self, priority, value):
        """끝에 넣고 위로 올린다. O(log n)."""
        self._items.append((priority, value))
        self._sift_up(len(self._items) - 1)

    def peek(self):
        """우선순위가 가장 작은 쌍을 꺼내지 않고 확인한다. O(1)."""
        if not self._items:
            raise IndexError("빈 힙입니다")
        return self._items[0]

    def pop(self):
        """우선순위가 가장 작은 쌍을 꺼낸다. O(log n)."""
        if not self._items:
            raise IndexError("빈 힙입니다")
        smallest = self._items[0]
        last = self._items.pop()
        if self._items:
            self._items[0] = last  # 마지막 항목을 뿌리로 올린 뒤 제자리를 찾아 내린다
            self._sift_down(0)
        return smallest

    def _swap(self, a, b):
        self._items[a], self._items[b] = self._items[b], self._items[a]

    def _sift_up(self, index):
        """부모보다 작은 동안 위로 바꿔 올린다."""
        while index > 0:
            parent = (index - 1) // 2
            if self._items[index][0] >= self._items[parent][0]:
                return
            self._swap(index, parent)
            index = parent

    def _sift_down(self, index):
        """두 자식 중 더 작은 쪽보다 큰 동안 아래로 바꿔 내린다."""
        size = len(self._items)
        while True:
            smallest = index
            for child in (2 * index + 1, 2 * index + 2):
                if child < size and self._items[child][0] < self._items[smallest][0]:
                    smallest = child
            if smallest == index:
                return
            self._swap(index, smallest)
            index = smallest
