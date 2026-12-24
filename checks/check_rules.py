"""경계 규칙 확인. 시계를 바꿔 끼워 기다리지 않고 시간을 흘려보낸다."""
import _path  # noqa: F401
from main import execute, tokenize
from policies import LFUPolicy
from store import Store


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def expect(store, line, answer):
    got = execute(store, tokenize(line))
    assert got == answer, f"{line}: 기대 {answer!r}, 실제 {got!r}"


def fresh(policy=None):
    clock = FakeClock()
    return Store(policy, clock), clock


# 만료된 키는 모든 명령에서 없는 키다
store, clock = fresh()
for command, answer in (
    ("GET k", "(nil)"), ("DEL k", "(integer) 0"), ("EXISTS k", "(integer) 0"),
    ("DBSIZE", "(integer) 0"), ("KEYS", "(empty array)"), ("EXPIRE k 9", "(integer) 0"),
    ("TTL k", "(integer) -2"), ("INFO memory", "used_memory:0\nmaxmemory:0\nevicted_keys:0"),
    ("SET k new", "OK"),
):
    expect(store, "SET k v", "OK")
    expect(store, "EXPIRE k 5", "(integer) 1")
    clock.now += 5
    expect(store, command, answer)
expect(store, "TTL k", "(integer) -1")
print("통과: 만료된 키를 명령 9종에서 없는 키로 취급")

# TTL 올림, 덮어쓰기로 해제, 낡은 만료 정보
store, clock = fresh()
expect(store, "SET k v", "OK")
expect(store, "EXPIRE k 5", "(integer) 1")
clock.now += 0.4
expect(store, "TTL k", "(integer) 5")
expect(store, "SET k v2", "OK")
expect(store, "TTL k", "(integer) -1")
clock.now += 100
expect(store, "GET k", '"v2"')
expect(store, "EXPIRE k 5", "(integer) 1")
expect(store, "EXPIRE k 50", "(integer) 1")
clock.now += 10
expect(store, "GET k", '"v2"')
expect(store, "EXPIRE k 5", "(integer) 1")
expect(store, "DEL k", "(integer) 1")
expect(store, "SET k again", "OK")
clock.now += 100
expect(store, "GET k", '"again"')
expect(store, "EXPIRE k 0", "(integer) 1")
expect(store, "EXISTS k", "(integer) 0")
print("통과: 올림, 덮어쓰기 해제, 낡은 만료 정보 무시, 0초 즉시 만료")

# OOM일 때 원래 값과 만료 시간이 남는다
store, clock = fresh()
expect(store, "CONFIG SET maxmemory 10", "OK")
expect(store, "SET k old", "OK")
expect(store, "EXPIRE k 30", "(integer) 1")
expect(store, "SET k 0123456789", "(error) OOM command not allowed when used_memory > 'maxmemory'")
expect(store, "GET k", '"old"')
expect(store, "TTL k", "(integer) 30")
expect(store, "SET 가 나", "OK")
expect(store, "INFO memory", "used_memory:10\nmaxmemory:10\nevicted_keys:0")
for bad in ("-1", "abc", "1.5", "1_0"):
    expect(store, f"CONFIG SET maxmemory {bad}", "(error) ERR value is not an integer or out of range")
expect(store, "CONFIG SET maxmemory 6", "OK")
expect(store, "INFO memory", "used_memory:6\nmaxmemory:6\nevicted_keys:1")
print("통과: OOM 때 원래 값 유지, UTF-8 바이트 계산, 상한을 낮추면 바로 비움")

# LRU 갱신은 SET과 성공한 GET만
for touch, survivor, victim in (("GET a", "a", "b"), ("SET a 1", "a", "b"),
                                ("EXISTS a", "b", "a"), ("TTL a", "b", "a"), ("EXPIRE a 99", "b", "a")):
    store, clock = fresh()
    for line in ("CONFIG SET maxmemory 4", "SET a 1", "SET b 2"):
        expect(store, line, "OK")
    execute(store, tokenize(touch))
    expect(store, "SET c 3", "OK")
    expect(store, f"EXISTS {survivor}", "(integer) 1")
    expect(store, f"EXISTS {victim}", "(integer) 0")
print("통과: 사용 순서는 SET과 성공한 GET만 갱신")

# 만료로 사라진 키는 evicted_keys에 세지 않고, 힙이 끝없이 커지지 않는다
store, clock = fresh()
expect(store, "SET k v", "OK")
for _ in range(1000):
    execute(store, ["EXPIRE", "k", "100"])
assert len(store._expiry) <= 19
clock.now += 101
expect(store, "INFO memory", "used_memory:0\nmaxmemory:0\nevicted_keys:0")
print("통과: 만료는 제거 수에 포함하지 않음, 낡은 만료 표 정리")


# 같은 명령 묶음에서 LRU와 LFU가 비우는 키가 다르다
def survivors(policy):
    store, _ = fresh(policy)
    for line in ("CONFIG SET maxmemory 6", "SET a 1", "SET b 2", "SET c 3",
                 "GET a", "GET a", "GET a", "GET b", "GET c", "SET d 4"):
        execute(store, tokenize(line))
    return "".join(k for k in "abcd" if store.contains(k))


lru, lfu = survivors(None), survivors(LFUPolicy())
print(f"정책 비교: LRU에 남은 키 {lru}, LFU에 남은 키 {lfu}")
assert (lru, lfu) == ("bcd", "acd")
