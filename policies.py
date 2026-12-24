"""상한을 넘었을 때 비울 키를 고르는 정책. 기준만 다르고 쓰는 방법은 같다."""

from linked_list import LinkedList
from min_heap import MinHeap


class LRUPolicy:
    """가장 오래 사용하지 않은 키부터 비운다.

    리스트 맨 앞이 가장 최근, 맨 뒤가 가장 오래된 키다. 해시맵이 찾아 준
    레코드가 자기 노드를 기억하므로 순회 없이 O(1)에 맨 앞으로 옮긴다.
    """

    name = "lru"

    def __init__(self):
        self._order = LinkedList()

    def added(self, record):
        record.policy_node = self._order.push_front(record)

    def touched(self, record):
        self._order.move_to_front(record.policy_node)

    def removed(self, record):
        self._order.remove(record.policy_node)
        record.policy_node = None

    def victim(self, protected=None):
        """방금 저장한 키는 항상 맨 앞이므로 따로 보호하지 않아도 된다."""
        return self._order.back().value


class LFUPolicy:
    """가장 적게 사용한 키부터 비운다. 횟수가 같으면 더 오래전에 쓴 키부터(보너스)."""

    name = "lfu"

    def __init__(self):
        self._heap = MinHeap()
        self._clock = 0
        self._count = 0

    def _push(self, record):
        self._clock += 1
        record.uses += 1
        stamp = (record.uses, self._clock)
        record.policy_node = stamp  # 힙에 남은 옛 기록을 구분하는 표시
        self._heap.push(stamp, record)
        if len(self._heap) > 2 * self._count + 16:
            self._compact()

    def _compact(self):
        fresh = MinHeap()
        while len(self._heap):
            stamp, record = self._heap.pop()
            if record.policy_node is stamp:
                fresh.push(stamp, record)
        self._heap = fresh

    def added(self, record):
        self._count += 1
        self._push(record)

    def touched(self, record):
        self._push(record)

    def removed(self, record):
        self._count -= 1
        record.policy_node = None

    def victim(self, protected=None):
        """새 키는 사용 횟수가 1이라 바로 비워질 수 있으므로 방금 저장한 키는 건너뛴다."""
        held = None
        while True:
            stamp, record = self._heap.pop()
            if record.policy_node is not stamp:
                continue
            if record is protected:
                held = stamp
                continue
            if held is not None:
                self._heap.push(held, protected)
            return record
