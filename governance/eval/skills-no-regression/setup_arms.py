#!/usr/bin/env python3
"""把兩版手冊與工具從 git 匯出到新的暫存資料夾固定住,再做弄壞版。印出 --work 與 --tool 要填的路徑。
用法:setup_arms.py <改前提交> <改後提交>"""
import io
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run
import sabotage
from scenario_probe import _git_env


def export(sha, dst, *paths):
    repo = subprocess.run(["git", "-C", str(HERE), "rev-parse", "--show-toplevel"], env=_git_env(), text=True, capture_output=True, check=True, timeout=60).stdout.strip()
    raw = subprocess.run(["git", "-C", repo, "archive", sha, *paths], env=_git_env(), capture_output=True, check=True, timeout=120).stdout
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        t.extractall(dst, filter="data")


def main(before, after):
    work = Path(tempfile.mkdtemp(prefix="skillreg-", dir="/private/tmp"))
    tool = Path(tempfile.mkdtemp(prefix="lmtool-", dir="/private/tmp"))
    try:
        build(before, after, work, tool)
    except BaseException:                                 # 匯出到一半失敗就不留半套;兩個資料夾都是這次剛建的
        shutil.rmtree(work)
        shutil.rmtree(tool)
        raise
    print(f"--work {work} --tool {tool}")


def build(before, after, work, tool):
    export(before, work / "b", "skills")
    export(after, work / "a", "skills")
    export(after, tool, "scripts", "configs", ".claude", ".claude-plugin", ".github", ".gitattributes", ".gitignore", ".lumos")
    for p in [*(tool / "scripts").glob("test_*.py"), *(tool / "scripts").glob("slim-*.py")]:
        p.unlink()                                        # 測試總檔逐字引了手冊,留著會漏題
    arms = work / "arms"
    shutil.copytree(work / "a/skills", arms / "after")
    shutil.copytree(work / "a/skills", arms / "before")
    for s in run.FOUR:                                    # 只換這四份,其他技能兩版相同
        shutil.rmtree(arms / "before" / s)
        shutil.copytree(work / "b/skills" / s, arms / "before" / s)
    try:
        sabotage.main(arms / "after", arms / "broken")
    except (SystemExit, OSError) as e:                    # 手冊結構變了就刪不到;只有重做有效清單才用得到弄壞版,不擋兩版比較
        shutil.rmtree(arms / "broken", ignore_errors=True)
        print(f"弄壞版沒做成({e})。沿用現在的 effective.json 可以照跑;要重做有效清單,先改 sabotage.py 再重新匯出", file=sys.stderr)
    for d in ("runs", "tpl"):
        (work / d).mkdir()
    (tool / "bin").mkdir()
    sh = tool / "bin/lumos"
    sh.write_text(f'#!/bin/sh\nexec {shlex.quote(sys.executable)} {shlex.quote(str(tool / "scripts/lumos"))} "$@"\n')
    sh.chmod(0o755)


if __name__ == "__main__":
    main(*sys.argv[1:3])
