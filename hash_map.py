"""체이닝 방식 해시맵. 버킷 안은 직접 만든 이중 연결 리스트로 잇는다."""

from linked_list import LinkedList

FNV_OFFSET = 2166136261
FNV_PRIME = 16777619
MASK_32 = 0xFFFFFFFF


def hash_key(key):
    """문자열을 32비트 정수로 바꾼다(FNV-1a).

    바이트마다 XOR한 뒤 소수를 곱하므로 글자의 '순서'도 결과에 반영된다.
    글자 코드를 더하기만 하면 "ab"와 "ba"가 항상 같은 값이 된다.
    """
    value = FNV_OFFSET
    for byte in key.encode("utf-8", "surrogatepass"):
        value = ((value ^ byte) * FNV_PRIME) & MASK_32
    return value


class Entry:
    """해시맵에 저장되는 키와 값 한 쌍."""

    __slots__ = ("key", "value")

    def __init__(self, key, value):
        self.key = key
        self.value = value


class HashMap:
    """로드 팩터가 0.75를 넘으면 버킷을 2배로 늘리는 해시맵."""

    INITIAL_BUCKETS = 8
    MAX_LOAD = 0.75

    def __init__(self):
        self._buckets = self._new_buckets(self.INITIAL_BUCKETS)
        self._size = 0

    @staticmethod
    def _new_buckets(count):
        """빈 버킷 배열. 연결 리스트는 처음 쓰일 때 만든다."""
        return [None] * count

    def __len__(self):
        return self._size

    @property
    def bucket_count(self):
        return len(self._buckets)

    @property
    def load_factor(self):
        return self._size / len(self._buckets)

    def bucket_index(self, key):
        """키가 들어갈 버킷 번호."""
        return hash_key(key) % len(self._buckets)

    def _find(self, key):
        """(버킷, 노드)를 돌려준다. 키가 없으면 노드는 None이다."""
        bucket = self._buckets[self.bucket_index(key)]
        if bucket is not None:
            for node in bucket.nodes():
                if node.value.key == key:
                    return bucket, node
        return bucket, None

    def put(self, key, value):
        """저장한다. 새 키면 True, 기존 키의 값만 바꿨으면 False."""
        _, node = self._find(key)
        if node is not None:
            node.value.value = value
            return False
        self._append(self._buckets, Entry(key, value))
        self._size += 1
        if self.load_factor > self.MAX_LOAD:  # 확장 여부는 저장한 뒤에 판단한다
            self._resize(len(self._buckets) * 2)
        return True

    @staticmethod
    def _append(buckets, entry):
        index = hash_key(entry.key) % len(buckets)
        if buckets[index] is None:
            buckets[index] = LinkedList()
        buckets[index].push_back(entry)

    def _resize(self, count):
        """새 배열을 만들어 모든 항목을 다시 배치한다. O(n).

        나누는 수가 바뀌면 버킷 번호도 바뀌므로 그대로 복사할 수 없다.
        옮기기가 끝난 다음 배열을 교체하므로 중간에 잃는 값이 없다.
        """
        fresh = self._new_buckets(count)
        for entry in self._entries():
            self._append(fresh, entry)
        self._buckets = fresh

    def get(self, key, default=None):
        """값을 돌려준다. 없으면 default."""
        _, node = self._find(key)
        return default if node is None else node.value.value

    def contains(self, key):
        """키가 있으면 True."""
        return self._find(key)[1] is not None

    def delete(self, key):
        """지웠으면 True, 없던 키면 False."""
        bucket, node = self._find(key)
        if node is None:
            return False
        bucket.remove(node)
        self._size -= 1
        return True

    def _entries(self):
        for index in range(len(self._buckets)):
            bucket = self._buckets[index]
            if bucket is not None:
                for entry in bucket:
                    yield entry

    def keys(self):
        """모든 키를 버킷 순서대로 내보낸다."""
        for entry in self._entries():
            yield entry.key
