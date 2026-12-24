"""mini-redis: 메모리 상한과 만료 시간을 지원하는 명령행 키-값 저장소."""

import sys

from policies import LFUPolicy, LRUPolicy
from store import OutOfMemory, Store

PROMPT = "mini-redis> "
INTEGER_ERROR = "(error) ERR value is not an integer or out of range"
OOM_ERROR = "(error) OOM command not allowed when used_memory > 'maxmemory'"


def tokenize(line):
    """공백으로 나누되 큰따옴표로 감싼 부분은 한 덩어리로 묶는다."""
    tokens = []
    current = ""
    quoted = False
    started = False  # 빈 문자열("")도 인자 하나로 세기 위한 표시
    for char in line:
        if char == '"':
            quoted = not quoted
            started = True
        elif char.isspace() and not quoted:
            if started:
                tokens.append(current)
            current = ""
            started = False
        else:
            current += char
            started = True
    if started:
        tokens.append(current)
    return tokens


def arity_error(command):
    return f"(error) ERR wrong number of arguments for '{command}' command"


def unknown_error(command):
    return f"(error) ERR unknown command '{command}'"


def parse_integer(text):
    """부호와 숫자로만 된 정수를 읽는다. 아니면 None.

    int()는 "1_000"이나 " 5"도 받아들이므로 글자를 직접 확인한다.
    """
    digits = text[1:] if text.startswith("-") else text
    if not digits or len(digits) > 18:
        return None
    for char in digits:
        if not "0" <= char <= "9":
            return None
    return int(text)


def execute(store, tokens):
    """명령 하나를 실행해 출력할 문자열을 돌려준다."""
    store.purge_expired()  # 만료된 키는 어떤 명령에서도 보이지 않는다
    typed = tokens[0]  # 오류에는 사용자가 친 그대로 보여 준다
    name = typed.upper()
    argc = len(tokens) - 1

    if name == "SET":
        if argc != 2:
            return arity_error(typed)
        try:
            store.set(tokens[1], tokens[2])
        except OutOfMemory:
            return OOM_ERROR
        return "OK"
    if name == "GET":
        if argc != 1:
            return arity_error(typed)
        value = store.get(tokens[1])
        return "(nil)" if value is None else f'"{value}"'
    if name == "DEL":
        if argc != 1:
            return arity_error(typed)
        return f"(integer) {int(store.delete(tokens[1]))}"
    if name == "EXISTS":
        if argc != 1:
            return arity_error(typed)
        return f"(integer) {int(store.contains(tokens[1]))}"
    if name == "DBSIZE":
        if argc != 0:
            return arity_error(typed)
        return f"(integer) {len(store)}"
    if name == "KEYS":
        if argc != 0:
            return arity_error(typed)
        return format_keys(store.keys())
    if name == "EXPIRE":
        if argc != 2:
            return arity_error(typed)
        seconds = parse_integer(tokens[2])
        if seconds is None:
            return INTEGER_ERROR
        return f"(integer) {int(store.expire(tokens[1], seconds))}"
    if name == "TTL":
        if argc != 1:
            return arity_error(typed)
        return f"(integer) {store.ttl(tokens[1])}"
    if name == "CONFIG":
        return execute_config(store, tokens)
    if name == "INFO":
        if argc != 1:
            return arity_error(typed)
        if tokens[1].lower() != "memory":
            return unknown_error(f"{typed} {tokens[1]}")
        return (f"used_memory:{store.used_memory}\n"
                f"maxmemory:{store.maxmemory}\n"
                f"evicted_keys:{store.evicted_keys}")
    return unknown_error(typed)


def execute_config(store, tokens):
    """CONFIG SET maxmemory <bytes>"""
    if len(tokens) != 4:
        return arity_error(tokens[0])
    if tokens[1].upper() != "SET" or tokens[2].lower() != "maxmemory":
        return unknown_error(" ".join(tokens[:3]))
    limit = parse_integer(tokens[3])
    if limit is None or limit < 0:
        return INTEGER_ERROR
    store.configure_maxmemory(limit)
    return "OK"


def format_keys(keys):
    lines = [f'{number}. "{key}"' for number, key in enumerate(keys, start=1)]
    return "\n".join(lines) if lines else "(empty array)"


def main():
    # 기본은 LRU. 보너스 비교용으로만 python3 main.py --policy lfu 를 쓴다.
    policy = LFUPolicy() if sys.argv[1:] == ["--policy", "lfu"] else LRUPolicy()
    store = Store(policy)
    while True:
        try:
            line = input(PROMPT)
        except (EOFError, KeyboardInterrupt):
            print()
            return
        tokens = tokenize(line)
        if not tokens:
            continue
        if len(tokens) == 1 and tokens[0].lower() in ("exit", "quit"):
            return
        print(execute(store, tokens))


if __name__ == "__main__":
    main()
