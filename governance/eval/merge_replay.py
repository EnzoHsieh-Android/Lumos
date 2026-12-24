#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
"""重做主線歷史裡「把主線接回分支」的合併,數各種放法下還會撞幾次(Projects/拆測試總檔_計劃、Projects/帳本拆成分段檔_計劃)。

  python3.14 governance/eval/merge_replay.py --until 2026-12-23T12:00

只讀 git,不改工作目錄。三個數字依序是:當時實際會撞的、四本帳拆成分段檔之後、測試總檔再拆成分檔而且簽章一檔一份之後。
第三個數字是模擬:三方內容照「名字在哪個分檔」切開,同一個分檔兩邊都改過就算撞(那份簽章一定撞,文字合不合得起來都一樣)。
"""
import argparse
import collections
import hashlib
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from functools import partial
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENTRY, PARTS = "scripts/test_lumos.py", "scripts/lumos_tests/"
BASELINE, SIGS = "governance/anchor-baseline.json", "governance/anchors/"
LEDGERS = {f"docs/.{n}-log.jsonl" for n in ("governance", "canary", "kill", "escape")}
OTHER_SIGNED = ("scripts/hooks", "scripts/test_autonomous_loop.py", "scripts/push_queue.py")
NAME = re.compile(r"^(?:(?:async )?def|class) (\w+)|^(\w+)(?:: [^=]+)? = ")


def git(*a, ok=(0,)):
    """→ (離開碼, 輸出)。離開碼不在 ok 裡就停下講原因:拿空的結果去數會印出一排 0。"""
    r = subprocess.run(["git", "-C", str(ROOT), "-c", "core.quotePath=false", *a], capture_output=True, text=True, errors="replace", check=False)
    if r.returncode not in ok:
        raise SystemExit(f"git {' '.join(a)} 失敗:{r.stderr.strip()}")
    return r.returncode, r.stdout


def merges(tip, since, until):
    """分支上「把主線接進來」的合併:不在主線第一父線上,而第二個父提交在。"""
    mainline = set(git("rev-list", "--first-parent", tip)[1].split())
    rows = [x.split() for x in git("log", "--merges", "--format=%H %P", f"--since={since}", f"--until={until}", tip)[1].splitlines()]
    return [r[:3] for r in rows if len(r) == 3 and r[0] not in mainline and r[2] in mainline]


def owners(tip):
    """名字 → 分檔。主線拆過了就讀分檔;還沒拆就照界線表切現在的總檔。"""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
    import suite_split as s
    files = [f for f in git("ls-tree", "-r", "--name-only", tip, "--", PARTS)[1].splitlines() if f]
    if files:
        pairs = [(u, f) for f in [*files, ENTRY] for u in s.units(git("show", f"{tip}:{f}")[1])]
    else:
        us = s.units((ROOT / ENTRY).read_text(encoding="utf-8"))
        pairs = zip(us, s.assign(us, *s.load_plan(ROOT)))
    out = {}
    for u, f in pairs:
        for k in u.keys[:1]:
            out.setdefault(k, f)
    return out


def cut(owner, blob):
    """一份總檔 → {分檔: 內容指紋};主線沒有的名字跟著它前面那個。"""
    text, cur, got = git("cat-file", "blob", blob)[1], ENTRY, collections.defaultdict(hashlib.sha1)
    for ln in text.split("\n"):
        m = NAME.match(ln)
        if m:
            cur = owner.get(m.group(1) or m.group(2), cur)
        got[cur].update(ln.encode("utf-8", "replace") + b"\n")
    return {k: v.hexdigest() for k, v in got.items()}


def replay(row):
    """一次合併 → (撞到的檔, 三方各自的 {該簽的檔: 內容編號})。"""
    _m, p1, p2 = row
    base = git("merge-base", p1, p2)[1].strip()
    rc, out = git("merge-tree", "--write-tree", "--name-only", "--no-messages", p1, p2, ok=(0, 1))
    trees = [{ln.split("\t")[1]: ln.split()[2] for ln in git("ls-tree", "-r", c, "--", ENTRY, PARTS, *OTHER_SIGNED)[1].splitlines()} for c in (p1, p2, base)]
    return set(out.split("\n")[1:]) - {""} if rc else set(), trees


def both_changed(a, b, o):
    return [k for k in set(a) | set(b) if len({a.get(k), b.get(k), o.get(k)}) == 3]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tip", default="HEAD")
    ap.add_argument("--since", default="2026-11-23")
    ap.add_argument("--until", default="now")
    a = ap.parse_args(argv)
    rows = merges(a.tip, a.since, a.until)
    with ThreadPoolExecutor(8) as ex:
        got = list(ex.map(replay, rows))
    blobs = sorted({t[ENTRY] for _f, ts in got for t in ts if ENTRY in t})
    with ProcessPoolExecutor(4) as ex:
        parts = dict(zip(blobs, ex.map(partial(cut, owners(a.tip)), blobs, chunksize=8)))
    now = ledger = sim = same = only_sig = 0
    left, hot = collections.Counter(), collections.Counter()
    for files, trees in got:
        rest = files - LEDGERS
        other = {f for f in rest if f not in (ENTRY, BASELINE) and not f.startswith((PARTS, SIGS))}
        cuts = [{**{k: v for k, v in t.items() if k != ENTRY}, **parts.get(t.get(ENTRY), {})} for t in trees]
        clash = both_changed(*cuts)
        now, ledger, sim, same = now + bool(files), ledger + bool(rest), sim + bool(other or clash), same + bool(clash)
        only_sig += rest == {BASELINE}
        left.update(other)
        hot.update(clash)
    print(f"接主線回分支的合併 {len(rows)} 次({a.since} 到 {a.until})")
    print(f"當時會撞 {now};四本帳拆成分段檔之後 {ledger}(其中只撞簽章清單 {only_sig});測試總檔拆檔、簽章一檔一份之後 {sim}(其中測試檔或簽章撞的 {same})")
    print("還會撞的其他檔:", ";".join(f"{k} {n}" for k, n in left.most_common(8)))
    print("還會撞的測試檔:", ";".join(f"{k} {n}" for k, n in hot.most_common(8)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
