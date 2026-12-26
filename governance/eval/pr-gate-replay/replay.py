"""照合併請求那趟的形狀重放已合併的合併請求:先叫 ci-range 算範圍,再跑後盾幾道(審查留痕帶 --strict)。

用法:python3.14 replay.py <專案的獨立複本> <受測的 lumos> <輸出.jsonl> <合併請求編號,...>
複本會被切來切去、分支參照會被改寫,只能用專門開的一份。
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

REPO, LUMOS, OUT, NUMBERS = sys.argv[1:5]
ENV = {k: v for k, v in os.environ.items() if not k.startswith("LUMOS_")} | {"LUMOS_SKIP_BOUND_TESTS": "1"}


def git(*args):
    return subprocess.run(["git", "-C", REPO, *args], capture_output=True, text=True, check=False)


def timed(*args):
    """跑一次受測的 lumos → (結果, {離開碼, 秒數, 失敗時的輸出尾巴})。"""
    start = time.time()
    r = subprocess.run([sys.executable, LUMOS, *args, "--repo", REPO], capture_output=True, text=True, env=ENV, cwd=REPO, check=False)
    rec = {"rc": r.returncode, "sec": round(time.time() - start, 1)}
    if r.returncode:
        rec["err"] = (r.stdout + r.stderr)[-400:]
    return r, rec


def replay(number):
    view = subprocess.run(["gh", "pr", "view", number, "-R", "EnzoHsieh-Android/Lumos", "--json", "headRefOid,mergeCommit"],
                          capture_output=True, text=True, check=True)
    pr = json.loads(view.stdout)
    head, merge = pr["headRefOid"], pr["mergeCommit"]["oid"]
    parents = git("rev-list", "--parents", "-n1", merge).stdout.split()[1:]
    base = parents[0]
    if git("checkout", "-q", "-f", "--detach", merge).returncode:
        raise SystemExit(f"切不到 {merge}")
    for ref in ("refs/remotes/origin/main", "refs/heads/main"):      # 合併當下的主線
        git("update-ref", ref, base)
    git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
    rec = {"n": int(number), "p2": len(parents) == 2 and parents[1] == head,
           "caught": git("merge-base", "--is-ancestor", base, head).returncode == 0}
    r, rec["range"] = timed("ci-range", "--event", "pull_request", "--ref-type", "branch", "--sha", merge, "--pr-head", head,
                            "--base-ref", "main", "--mainline", "main")
    if r.returncode:
        return rec
    got = dict(x.split("=", 1) for x in r.stdout.split())
    if got != {"before": base, "sha": merge, "branch": "main"}:
        raise SystemExit(f"ci-range 印的範圍不對:{got}")
    rng = f"{base}..{merge}"
    r, rec["review"] = timed("code-loop", "check", "--strict", "--json", "--diff", rng, "--at-sha", merge, "--branch", "main")
    v = json.loads(next(ln for ln in r.stdout.splitlines() if ln.startswith("{")))
    disp = v.get("dispositions") or {}
    rec["review"].pop("err", None)      # 整包 JSON 的尾巴沒有用,下面拆欄位記
    rec["review"].update(tier=v["tier"], kind=v.get("reason_kind"), case=(v.get("merge_case") or {}).get("case"), reason=v["reason"][:300],
                         problems=[q[:300] for q in disp.get("problems", [])], applicable=disp.get("applicable"))
    _r, rec["note_shape"] = timed("note-shape", "--diff", rng)
    _r, rec["drift"] = timed("drift", "check", "--diff", rng, "--push-remote", "origin", "--pushed-ref", f"refs/pull/{number}/merge")
    git("checkout", "-q", "-f", "--detach", merge)
    git("clean", "-fdq")
    return rec


git("config", "branch.main.remote", "origin")
git("config", "branch.main.merge", "refs/heads/main")
for n in NUMBERS.split(","):
    line = json.dumps(replay(n), ensure_ascii=False)
    with Path(OUT).open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")
    print(line, flush=True)
