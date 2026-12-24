"""상한을 넘기도록 저장하면서 사용량과 제거 수를 매번 확인한다."""
import _path  # noqa: F401
from store import Store

LIMIT = 20
PAIRS = (("color", "red"), ("fruit", "apple"), ("city", "seoul"),
         ("tree", "pine"), ("bird", "crow"), ("sea", "east"))

store = Store()
store.configure_maxmemory(LIMIT)
for key, value in PAIRS:
    store.set(key, value)
    print(f"SET {key} {value} → 사용량 {store.used_memory}, 제거 수 {store.evicted_keys}")
    assert store.used_memory <= LIMIT

missing = 0
for key, value in PAIRS:
    alive = store.contains(key)
    print(f"  {key}: {'남음' if alive else '비워짐'}")
    if not alive:
        missing += 1
print(f"상한 {LIMIT}")
print(f"저장 시도 {len(PAIRS)}건")
print(f"비운 키 {missing}건")
print(f"제거 수 {store.evicted_keys}")
print(f"확인 시점 사용량 {store.used_memory} (상한 이하)")
assert missing == store.evicted_keys
