"""메모리 상한과 만료 시간을 지키는 저장소.

구조
- HashMap      : 키 → Record. 키로 바로 찾는다.
- EvictionPolicy: 상한을 넘었을 때 누구를 비울지 정한다(policies.py).
- MinHeap      : (만료 시각, ExpiryTicket). 가장 먼저 만료될 키가 맨 위에 있다.
"""

import math
import time

from hash_map import HashMap
from min_heap import MinHeap
from policies import LRUPolicy


class OutOfMemory(Exception):
    """키와 값 한 쌍이 상한보다 커서 저장할 수 없다."""


class Record:
    """저장된 키 하나의 모든 상태."""

    __slots__ = ("key", "value", "ticket", "policy_node", "uses")

    def __init__(self, key, value):
        self.key = key
        self.value = value
        self.ticket = None       # 현재 유효한 만료 표. 없으면 만료 시간이 없다
        self.policy_node = None  # 사용 순서 리스트에서의 자기 노드(LRU)
        self.uses = 0            # 사용 횟수(LFU)


class ExpiryTicket:
    """EXPIRE를 실행할 때마다 새로 만드는 만료 표.

    힙 가운데에 있는 항목은 바로 지울 수 없다. 그래서 지우는 대신
    '레코드가 지금 들고 있는 표와 같은 표인가'로 유효한지 판단한다.
    """

    __slots__ = ("record", "expires_at")

    def __init__(self, record, expires_at):
        self.record = record
        self.expires_at = expires_at

    def is_current(self):
        return self.record.ticket is self


def pair_size(key, value):
    """키와 값의 UTF-8 바이트 수. 자료구조 자체의 크기는 세지 않는다."""
    return len(key.encode("utf-8", "surrogatepass")) + len(value.encode("utf-8", "surrogatepass"))


class Store:
    """만료와 비우기 규칙이 적용된 키-값 저장소."""

    def __init__(self, policy=None, clock=time.monotonic):
        self._records = HashMap()
        self._expiry = MinHeap()
        self._policy = policy or LRUPolicy()
        self._clock = clock
        self._timed = 0  # 만료 시간이 걸린 키의 수
        self.used_memory = 0
        self.maxmemory = 0  # 0은 무제한
        self.evicted_keys = 0

    def __len__(self):
        return len(self._records)

    # ---- 만료 -------------------------------------------------------------

    def purge_expired(self):
        """만료 시각이 지난 키를 모두 비운다. 모든 명령의 실행 전에 부른다."""
        now = self._clock()
        while len(self._expiry) and self._expiry.peek()[0] <= now:
            _, ticket = self._expiry.pop()
            if ticket.is_current():  # 낡은 표는 버리기만 한다
                self._drop(ticket.record)

    def _clear_expiry(self, record):
        if record.ticket is not None:
            record.ticket = None
            self._timed -= 1

    def _compact_expiry(self):
        """낡은 표가 유효한 표보다 훨씬 많아지면 유효한 표만 남겨 힙을 다시 만든다."""
        if len(self._expiry) <= 2 * self._timed + 16:
            return
        fresh = MinHeap()
        while len(self._expiry):
            expires_at, ticket = self._expiry.pop()
            if ticket.is_current():
                fresh.push(expires_at, ticket)
        self._expiry = fresh

    def expire(self, key, seconds):
        """만료 시간을 건다. 키가 없으면 False. 0 이하이면 바로 지운다."""
        record = self._records.get(key)
        if record is None:
            return False
        if seconds <= 0:
            self._drop(record)
            return True
        if record.ticket is None:
            self._timed += 1
        record.ticket = ExpiryTicket(record, self._clock() + seconds)
        self._expiry.push(record.ticket.expires_at, record.ticket)
        self._compact_expiry()
        return True

    def ttl(self, key):
        """남은 초(올림). 만료 시간이 없으면 -1, 키가 없으면 -2."""
        record = self._records.get(key)
        if record is None:
            return -2
        if record.ticket is None:
            return -1
        return math.ceil(record.ticket.expires_at - self._clock())

    # ---- 저장과 비우기 -----------------------------------------------------

    def set(self, key, value):
        """저장한다. 한 쌍이 상한보다 크면 아무것도 바꾸지 않고 OutOfMemory."""
        size = pair_size(key, value)
        if self.maxmemory and size > self.maxmemory:
            raise OutOfMemory
        record = self._records.get(key)
        if record is None:
            record = Record(key, value)
            self._records.put(key, record)
            self.used_memory += size
            self._policy.added(record)
        else:
            self.used_memory += size - pair_size(key, record.value)
            record.value = value
            self._clear_expiry(record)  # 덮어쓰면 만료 시간이 해제된다
            self._policy.touched(record)
        self._evict_until_fit(protected=record)

    def _evict_until_fit(self, protected=None):
        """사용량이 상한 이하가 될 때까지 정책이 고른 키를 비운다."""
        while self.maxmemory and self.used_memory > self.maxmemory:
            self._drop(self._policy.victim(protected))
            self.evicted_keys += 1

    def _drop(self, record):
        """데이터, 사용량, 사용 순서, 만료 정보에서 한꺼번에 지운다."""
        self._records.delete(record.key)
        self.used_memory -= pair_size(record.key, record.value)
        self._policy.removed(record)
        self._clear_expiry(record)

    def configure_maxmemory(self, limit):
        """상한을 바꾸고, 이미 넘었다면 바로 비운다."""
        self.maxmemory = limit
        self._evict_until_fit()

    # ---- 조회와 삭제 -------------------------------------------------------

    def get(self, key):
        """값을 돌려주고 사용 기록을 갱신한다. 없으면 None."""
        record = self._records.get(key)
        if record is None:
            return None
        self._policy.touched(record)
        return record.value

    def delete(self, key):
        record = self._records.get(key)
        if record is None:
            return False
        self._drop(record)
        return True

    def contains(self, key):
        """사용 기록은 바꾸지 않는다."""
        return self._records.contains(key)

    def keys(self):
        return self._records.keys()
