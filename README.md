# 🚀 저장소가 오래된 데이터를 알아서 비우게 만들기

## 🗂️ 미션 소개

a5-1의 저장소에 **메모리 상한(LRU)** 과 **만료 시간(TTL)** 을 더했다. 상한을 넘으면 가장 오래 쓰지 않은 키부터, 시간이 지나면 만료된 키를 비운다.

## 📌 진행 상태

필수 기능과 보너스(LFU 정책)를 구현했고 확인 스크립트를 모두 통과한다. 자료구조 모듈 3개는 a5-1에서 수정 없이 가져왔다.

- [ ] 내 컴퓨터에서 `python3 scripts/record_docs.py`를 실행해 `docs/` 채우기
- [ ] `docs/my-notes.md`에 만료 처리 방식의 선택 이유를 본인의 말로 쓰고 다시 기록하기

## 🗂️ 실행 방법

Python 3.10 이상, 추가 설치 없음.

```bash
python3 main.py                     # LRU 정책
python3 main.py --policy lfu        # 보너스: LFU 정책
python3 checks/check_limit.py       # 상한 유지와 제거 수
python3 checks/check_rules.py       # 만료, LRU, OOM 경계 규칙
python3 scripts/record_docs.py      # 실행 결과를 docs/에 기록
```

## 🗂️ 추가된 명령어

| 명령어 | 결과 |
| --- | --- |
| `CONFIG SET maxmemory bytes` | `OK`. 0은 무제한. 이미 넘었으면 바로 비운다 |
| `INFO memory` | `used_memory`, `maxmemory`, `evicted_keys` |
| `EXPIRE key seconds` | `(integer) 1` 또는 `0`. 0 이하면 즉시 삭제 |
| `TTL key` | 남은 초(올림), 만료 없음 `-1`, 키 없음 `-2` |

## 🗂️ 구조

```text
키 ──▶ HashMap ──▶ Record ──▶ 사용 순서 리스트의 자기 노드 (LRU)
                     └──────▶ 현재 유효한 만료 표 ◀── MinHeap (가장 이른 만료가 맨 위)
```

## 🗂️ 폴더 구조

```text
a5-2
├── main.py                       # 명령 해석 (a5-1에서 확장)
├── store.py                      # 사용량, 만료, 비우기
├── policies.py                   # LRU, LFU(보너스)
├── linked_list.py, hash_map.py, min_heap.py   # a5-1과 동일
├── checks/                       # 동작 확인
├── docs/
│   ├── run.md                    # 산출물 1 (자동 기록)
│   ├── verification-limit.md     # 산출물 2 (자동 기록)
│   ├── verification-expire.md    # 산출물 3 (자동 기록)
│   └── my-notes.md               # 직접 쓰는 설명
└── scripts/                      # 기록 도구
```

## 🗂️ 평가 때 설명할 내용

**Q. 사용 순서를 어떻게 O(1)에 갱신하는가?**

해시맵이 키로 `Record`를 바로 찾고, `Record`가 리스트에서의 자기 노드를 기억한다. 리스트를 훑지 않고 그 노드를 떼어 맨 앞에 붙인다. 해시맵만으로는 순서를, 리스트만으로는 위치를 빨리 알 수 없어 둘을 결합했다.

**Q. 만료 관리에 최소 힙이 맞는 이유는?**

필요한 것은 "가장 먼저 만료될 키"뿐이다. 최소 힙은 이것을 O(1)에 보여 주고 O(log n)에 꺼낸다. 맨 위가 아직 만료되지 않았다면 나머지도 볼 필요가 없다.

**Q. 만료 시간을 바꾸면 힙에 남은 옛 정보는?**

`EXPIRE`마다 새 만료 표를 만들고 `Record`가 최신 표만 가리킨다. 힙에서 꺼낸 표가 그것과 다르면 버린다. 그래서 옛 정보가 새 데이터를 지우지 않는다.

**Q. 상한을 넘으면 어떤 순서로 처리하는가?**

한 쌍의 크기가 상한보다 크면 아무것도 바꾸지 않고 OOM을 돌려준다. 아니면 저장하고 사용량을 갱신한 뒤, 상한 이하가 될 때까지 리스트 맨 뒤의 키를 비우며 `evicted_keys`를 늘린다.

**Q. 만료와 LRU가 만나는 규칙은?**

모든 명령 전에 만료된 키를 먼저 비우므로 만료된 키는 없는 키다. `SET`은 만료 시간을 해제하고 순서를 갱신한다. `TTL`과 `EXISTS`는 순서를 바꾸지 않는다. 만료로 사라진 키는 제거 수에 세지 않는다.

## 🗂️ AI 활용

코드, 스크립트, 문서의 초안을 AI(Claude)로 작성했다. 제출 전에 직접 실행하고 이해한 내용으로 고친다.
