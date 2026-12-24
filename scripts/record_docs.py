"""명령을 '지금 이 컴퓨터에서' 실행해 docs/에 출력 원문을 기록한다.

#sleep 줄에서는 실제로 기다려 만료를 재현한다.
직접 쓰는 설명은 docs/my-notes.md에 두므로 다시 실행해도 지워지지 않는다.
"""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROMPT = "mini-redis> "


def run(script):
    done = subprocess.run([sys.executable, script], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    if done.returncode:
        sys.exit(f"실패: {script}\n{done.stdout}{done.stderr}")
    return f"```text\n$ python3 {script}\n{done.stdout.rstrip()}\n```\n"


def session():
    lines = (ROOT / "scripts/session.txt").read_text(encoding="utf-8").splitlines()
    process = subprocess.Popen([sys.executable, "-u", "main.py"], cwd=ROOT, stdin=subprocess.PIPE,
                               stdout=subprocess.PIPE, text=True, encoding="utf-8")
    for line in lines:
        if line.startswith("#sleep"):
            time.sleep(float(line.split()[1]))
            continue
        process.stdin.write(line + "\n")
        process.stdin.flush()
        time.sleep(0.05)
    pieces = process.communicate()[0].split(PROMPT)[1:]
    commands = [line for line in lines if not line.startswith("#")]
    return "".join(f"{PROMPT}{cmd}\n{out}" for cmd, out in zip(commands, pieces))


(ROOT / "docs/run.md").write_text(
    "# 실행 화면\n\n입력은 `scripts/session.txt`이며 `scripts/record_docs.py`로 기록했다. "
    "마지막 `GET fruit`는 만료 시간이 지나도록 기다린 뒤 실행했다.\n\n```text\n$ python3 main.py\n"
    + session().rstrip() + "\n```\n", encoding="utf-8")
(ROOT / "docs/verification-limit.md").write_text(
    "# 상한 유지 확인 기록\n\n" + run("checks/check_limit.py"), encoding="utf-8")
(ROOT / "docs/verification-expire.md").write_text(
    "# 만료와 비우기 경계 규칙 확인 기록\n\n" + run("checks/check_rules.py")
    + "\n실제 시간이 흐른 만료 화면은 [run.md](run.md)에 있다.\n\n"
    + (ROOT / "docs/my-notes.md").read_text(encoding="utf-8"), encoding="utf-8")
print("기록 완료: docs/run.md, docs/verification-limit.md, docs/verification-expire.md")
