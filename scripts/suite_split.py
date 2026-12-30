#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
"""把測試總檔 scripts/test_lumos.py 切成 scripts/lumos_tests/ 底下的分檔,並證明只有搬、沒有改(Projects/拆測試總檔_計劃)。

  split                    照界線表切(主線變了,把總檔還原成主線那版再跑一次)
  verify --before <提交>    逐個頂層單位比原文與語法樹,比測試名單與先後;不同就回 1 並列名
  carry [--new-file 主題]   拆檔前分出去的分支接主線、撞在測試總檔時用:把分支的修改搬進對應的分檔
  carry --check            人手解完衝突、提交之前再比一次

頂層單位:檔案最外層的一段(函式、類別、賦值、if…),連同它前面的註解與空行。所有單位接起來等於原文。
"""
import argparse
import ast
import functools
import importlib.machinery
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter, namedtuple
from pathlib import Path

ENTRY = "scripts/test_lumos.py"
PARTS = "scripts/lumos_tests"
PLAN = "governance/suite-split-plan.json"
BASELINE = "governance/anchor-baseline.json"
HEADER_END = "# ── 以下照原樣搬自測試總檔 ──\n"
HEADER = ("# SPDX-FileCopyrightText: 2026 Enzo Hsieh\n# SPDX-License-Identifier: MIT\n"
          "# {topic}:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。\n"
          "# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。\n"
          "# ruff: noqa: F821\n" + HEADER_END)   # 共用的名字在入口,單看一個分檔的檢查器會每一行都報「名字沒定義」;別種告警照樣報
Unit = namedtuple("Unit", "keys text dump")


class SplitError(Exception):
    """講得出原因的失敗:主程式印訊息、回 2。"""


def _keys_of(node):
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return [node.name]
    if isinstance(node, (ast.Import, ast.ImportFrom)):
        return []
    return list(dict.fromkeys(n.id for n in ast.walk(node) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)))


@functools.cache
def units(text, chunk=2000):
    """切成頂層單位。先粗切成約 chunk 行再解析:整份 17MB 一次解析要半分鐘(時間隨長度平方成長)。
    同一份內容記住結果(接舊分支時同一批分檔要看好幾次);回傳的清單大家共用,呼叫端不要改它。"""
    lines = text.split("\n")
    lines = [x + "\n" for x in lines[:-1]] + ([lines[-1]] if lines[-1] else [])
    cuts = [i for i, ln in enumerate(lines) if ln.startswith("def ") and not (i and lines[i - 1].startswith("@"))]
    cuts.append(len(lines))
    out, prev, base, j = [], 0, 0, 0
    while base < len(lines):
        while cuts[j] < min(base + chunk, len(lines)):
            j += 1
        while True:
            try:
                tree = ast.parse("".join(lines[base:cuts[j]]))
                break
            except SyntaxError as e:      # 切點落在三引號字串裡:往下一個切點延伸
                if cuts[j] == len(lines):
                    raise SplitError(f"語法讀不懂:{e}") from e
                j += 1
        for node in tree.body:
            end = base + node.end_lineno
            out.append(Unit(_keys_of(node), "".join(lines[prev:end]), ast.dump(node)))
            prev = end
        base = cuts[j]
    if prev < len(lines):
        out.append(Unit([], "".join(lines[prev:]), ""))
    if "".join(u.text for u in out) != text:
        raise SplitError("切完接不回原文")
    return out


def _stays_in_entry(u):
    """檔尾固定留在入口的:載入分檔那一行、主程式判斷式、最後的空白與註解。"""
    return (u.dump.startswith(("If(test=Compare(left=Name(id='__name__'", "Expr(value=Call(func=Name(id='_load_suite_parts'"))
            or not u.dump)


def test_names(us):
    return [u.keys[0] for u in us if u.keys and u.keys[0].startswith("t_") and u.dump.startswith("FunctionDef")]


def strip_header(text):
    return text.split(HEADER_END, 1)[1] if HEADER_END in text else text


def load_plan(root):
    try:
        plan = json.loads((root / PLAN).read_text(encoding="utf-8"))
        return [tuple(x) for x in plan["entry"]], [tuple(x) for x in plan["parts"]]
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise SplitError(f"界線表讀不懂 {PLAN}:{e}") from e


def _plan_positions(us, entry_ranges, part_starts):
    """界線表的名字換成在總檔裡的位置 → (名字到位置, 照位置排的分檔起點)。名字找不到、或檔名排序跟先後不一致就停。"""
    where = {u.keys[0]: i for i, u in enumerate(us) if u.keys}
    lost = sorted({n for a, b in entry_ranges for n in (a, b) if n and n not in where}
                  | {n for _f, n in part_starts if n not in where})
    if lost:
        raise SplitError(f"界線表的名字在總檔裡找不到(改名或刪了,先改 {PLAN}):{', '.join(lost)}")
    starts = sorted((where[n], f) for f, n in part_starts)
    if [f for _i, f in starts] != sorted(f for _i, f in starts):
        raise SplitError("界線表的檔名排序跟在總檔裡的先後不一致,載入順序會變")
    return where, starts


def assign(us, entry_ranges, part_starts):
    """每個單位歸哪個檔。entry_ranges:[(在哪個名字之後, 到哪個名字之前)],第一格空字串=從檔頭起。"""
    where, starts = _plan_positions(us, entry_ranges, part_starts)
    owner = [None] * len(us)
    for a, b in entry_ranges:
        for i in range(where[a] + 1 if a else 0, where[b]):
            owner[i] = ENTRY
    k = -1
    for i, u in enumerate(us):
        while k + 1 < len(starts) and starts[k + 1][0] <= i:
            k += 1
        if _stays_in_entry(u):
            owner[i] = ENTRY
        elif owner[i] is None:
            if k < 0:
                raise SplitError(f"第一個分檔之前還有沒歸屬的單位:{u.keys or u.text[:60]!r}")
            owner[i] = starts[k][1]
    stray = test_names([u for u, f in zip(us, owner) if f == ENTRY])
    if stray:
        raise SplitError(f"有測試落在入口要留的範圍裡,先調界線表:{', '.join(stray)}")
    return owner


def _write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def cmd_split(root):
    if (root / PARTS).exists():
        raise SplitError(f"{PARTS} 已經存在;要重切先把總檔還原成主線那版並移走這個資料夾")
    us = units((root / ENTRY).read_bytes().decode("utf-8"))
    entry_ranges, part_starts = load_plan(root)
    files = {}
    for u, f in zip(us, assign(us, entry_ranges, part_starts)):
        files.setdefault(f, []).append(u.text)
    for f, texts in files.items():
        if f != ENTRY:
            _write(root / PARTS / f, HEADER.format(topic=f[:-3]) + "".join(texts))
    _write(root / ENTRY, "".join(files[ENTRY]))
    print(f"切成 {len(files) - 1} 個分檔,測試 {len(test_names(us))} 支")
    return 0


def _git(root, *args, check=True, data=None):
    cmd = ["git", "-C", str(root), *args]
    if data is None:
        r = subprocess.run(cmd, capture_output=True)
    else:
        with tempfile.TemporaryFile() as f:      # 先寫進暫存檔再接過去:邊餵邊收在 macOS 管線吃緊時會互等卡死(主程式 _run_fed 的說明);合併到一半時主程式可能讀不進來,所以不用那支
            f.write(data)
            f.seek(0)
            r = subprocess.run(cmd, capture_output=True, stdin=f)
    if check and r.returncode != 0:
        raise SplitError(f"git {' '.join(args)} 失敗:{r.stderr.decode('utf-8', 'replace').strip()}")
    return r


def _part_rels(root):
    """工作目錄裡有哪些分檔:用主程式那份收檔規則,不另寫一份(有不認得的東西會丟 ValueError)。"""
    loader = importlib.machinery.SourceFileLoader("_lumos_for_split", str(Path(__file__).resolve().parent / "lumos"))
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader("_lumos_for_split", loader))
    try:
        loader.exec_module(mod)
    except SyntaxError as e:
        raise SplitError(f"主程式 scripts/lumos 讀不進來(第 {e.lineno} 行;多半是它自己的合併衝突還沒解):先解完它再跑這支") from e
    return mod._suite_part_rels(root)


def suite_at(root, rev=None):
    """{檔名: 去掉開頭說明的原文},入口排第一、分檔照檔名。rev 不給讀工作目錄。"""
    if rev is None:
        got = {ENTRY: (root / ENTRY).read_bytes().decode("utf-8")}
        for rel in _part_rels(root):
            got[rel.rsplit("/", 1)[1]] = strip_header((root / rel).read_bytes().decode("utf-8"))
        return got
    got = {ENTRY: _git(root, "show", f"{rev}:{ENTRY}").stdout.decode("utf-8")}
    for rel in _git(root, "ls-tree", "-r", "-z", "--name-only", rev, "--", PARTS).stdout.decode("utf-8").split("\0"):
        if rel:
            got[rel.rsplit("/", 1)[1]] = strip_header(_git(root, "show", f"{rev}:{rel}").stdout.decode("utf-8"))
    return got


def cmd_verify(root, before):
    old = [u for t in suite_at(root, before).values() for u in units(t)]
    files = suite_at(root)
    new = {f: units(t) for f, t in files.items()}
    bad = []
    flat = [u for us in new.values() for u in us]
    # 入口是從總檔挖走的幾段,其餘照原順序;所以「入口的單位」與「分檔接起來的單位」各自都要是舊檔的子序列,合起來剛好一份
    entry_left = [u for u in new[ENTRY]]
    rest_left = [u for f, us in new.items() if f != ENTRY for u in us]
    ei = ri = 0
    for u in old:
        if ri < len(rest_left) and rest_left[ri] == u:
            ri += 1
        elif ei < len(entry_left) and entry_left[ei] == u:
            ei += 1
        else:
            bad.append(f"搬前的單位找不到一樣的(內容或先後變了):{(u.keys or [u.text.strip()[:60]])[0]}")
            if len(bad) >= 20:
                break
    if not bad:
        bad += [f"多出來的單位:{(u.keys or [u.text.strip()[:60]])[0]}" for u in (rest_left[ri:] + entry_left[ei:])[:20]]
    a, b = test_names(old), test_names(flat)
    if a != b:
        bad += [f"少了測試 {n}" for n in sorted(set(a) - set(b))] + [f"多了測試 {n}" for n in sorted(set(b) - set(a))]
        if sorted(a) == sorted(b):
            bad.append("測試的先後變了")
    for x in bad:
        print("✗", x)
    if not bad:
        print(f"✓ {len(old)} 個頂層單位的原文與語法樹都相同,測試 {len(a)} 支、先後相同,分在 {len(files) - 1} 個分檔")
    return 1 if bad else 0


def _owner_map(theirs):
    seen, dup = {}, set()
    for f, text in theirs.items():
        for u in units(text):
            for k in u.keys[:1]:
                (dup.add(k) if k in seen else seen.__setitem__(k, f))
    return {k: f for k, f in seen.items() if k not in dup}


def _distribute(us, owner):
    out, cur = {}, ENTRY
    for u in us:
        if _stays_in_entry(u):
            f = ENTRY
        else:
            f = cur = owner.get(u.keys[0], cur) if u.keys else cur
        out.setdefault(f, []).append(u)
    return out


def _merge3(ours, base, theirs):
    with tempfile.TemporaryDirectory(prefix="suite-carry-") as d:
        for n, t in (("ours", ours), ("base", base), ("theirs", theirs)):
            (Path(d) / n).write_bytes(t.encode("utf-8"))
        r = subprocess.run(["git", "merge-file", "-p", "-L", "這條分支", "-L", "共同起點", "-L", "主線",
                            str(Path(d) / "ours"), str(Path(d) / "base"), str(Path(d) / "theirs")], capture_output=True)
        if r.returncode < 0 or r.returncode > 127:
            raise SplitError(f"git merge-file 失敗:{r.stderr.decode('utf-8', 'replace').strip()}")
        return r.stdout.decode("utf-8"), r.returncode


def _carry_sides(root):
    """合併途中的三個版本 → (共同起點的單位, 分支的單位, 主線的 {檔名: 原文}, 共同起點提交)。一律從 git 讀,不讀工作目錄。"""
    if _git(root, "rev-parse", "-q", "--verify", "MERGE_HEAD", check=False).returncode != 0:
        raise SplitError("不在合併途中。先跑 git merge <主線>,撞在測試總檔時再跑這支(解完衝突的檢查要在提交之前跑)")
    if _git(root, "ls-tree", "--name-only", "HEAD", "--", PARTS).stdout:
        raise SplitError("這條分支已經有分檔了,照一般衝突解就好")
    theirs = suite_at(root, "MERGE_HEAD")
    if len(theirs) < 2:
        raise SplitError("要接進來的那一側還沒拆測試總檔")
    fork = _git(root, "merge-base", "HEAD", "MERGE_HEAD").stdout.decode("ascii").strip()
    base, ours = (units(_git(root, "show", f"{rev}:{ENTRY}").stdout.decode("utf-8")) for rev in (fork, "HEAD"))
    return base, ours, theirs


def _marks(text):
    return Counter(re.findall(r"(?m)^(?:<{7}|>{7}|\|{7}) .*$", text))


def _branch_side(text):
    """衝突標記之間只留分支那一側(標記是 _merge3 寫的:分支在上、主線在下,中間可能夾共同起點)。"""
    out, inside, keep = [], False, True
    for ln in text.splitlines(keepends=True):
        if ln.startswith("<<<<<<< "):
            inside = True
        elif inside and ln.startswith(">>>>>>> "):
            inside, keep = False, True
        elif inside and (ln.startswith("||||||| ") or ln.rstrip("\r\n") == "======="):      # 平常內容裡的一行等號不算分隔
            keep = False
        elif keep:
            out.append(ln)
    return "".join(out)


def _defs(us):
    return Counter(u.keys[0] for u in us if u.dump.startswith(("FunctionDef", "AsyncFunctionDef", "ClassDef")))


def _entry_strays(theirs, result):
    """入口多出來的測試(分支把它加在入口要留的那幾段裡)→ 擋下的話。入口不放測試:放了核可與載入都過,但兩條分支又會撞在同一個檔。"""
    got = []
    for t in (result[ENTRY], _branch_side(result[ENTRY])):      # 入口自己撞到、留著衝突標記時讀不懂:看分支那一側就找得到它加的測試
        try:
            got = units(t)
            break
        except SplitError:      # 兩種都讀不懂(少見)就不在這裡判:人解完衝突後 --check 會再看
            continue
    names = [set(test_names(us)) for us in (got, units(theirs[ENTRY]))]
    return [f"測試 {n} 會落在入口,入口不放測試;重跑 carry 加 --new-file <主題>,把新加的收進自己的分檔(已經搬過了就先 git merge --abort 再合併一次)"
            for n in sorted(names[0] - names[1])]


def _carry_layout_problems(ours, theirs, result):
    """語法讀得懂也看不出來的三種:字串裡留著衝突標記、測試落在入口、最外層同名兩份(載入會停下)。"""
    known = _marks("".join([*theirs.values(), *(u.text for u in ours)]))
    bad = [f"{f} 還留著衝突標記:{m}" for f, t in result.items() for m in _marks(t) - known]
    bad += _entry_strays(theirs, result)
    if bad:
        return bad
    was, now = (_defs([u for t in x.values() for u in units(t)]) for x in (theirs, result))
    return [f"最外層有 {k} 份同名的 {n}(載入會停下);改掉其中一份的名字" for n, k in sorted(now.items()) if k > max(1, was[n])]


def _carry_problems(base, ours, theirs, result):
    """結果有沒有漏掉分支的東西 → (錯的, 要人看一眼的, 測試支數)。
    名單:主線的,加分支新加的,減分支刪掉的。內容:分支改過或新加的單位,原文要在結果裡;只有主線也改過同一個單位時才准不一樣(列出來給人看)。"""
    them = [u for t in theirs.values() for u in units(t)]
    got = [u for t in result.values() for u in units(t)]
    a, c, m, g = (test_names(x) for x in (base, ours, them, got))
    want = (set(m) | (set(c) - set(a))) - (set(a) - set(c))
    bad = [f"少了測試 {n}" for n in sorted(want - set(g))] + [f"多了測試 {n}" for n in sorted(set(g) - want)]
    bad += _carry_layout_problems(ours, theirs, result)
    was, have = {u.text for u in base}, {u.text.strip() for u in got}
    of = lambda us: {u.keys[0]: u.text for u in us if u.keys}      # noqa: E731
    base_by, main_by, look = of(base), of(them), []
    for u in ours:
        if u.text in was or u.text.strip() in have or not u.text.strip():
            continue
        k = u.keys[0] if u.keys else ""
        if k and base_by.get(k) == main_by.get(k):
            bad.append(f"分支改過的 {k} 沒有進到結果裡(主線沒動過它)")
        else:
            look.append(k or u.text.strip().splitlines()[0][:60])
    return bad, look, len(g)


def _carry_report(bad, look, n):
    for x in bad:
        print("✗", x)
    for k in look:
        print(f"⚠ 兩邊都改過、結果跟分支那版不完全一樣,看一眼對不對:{k}")
    if not bad:
        print(f"✓ 測試 {n} 支,等於主線加上這條分支的增減。接著:python3.14 scripts/lumos anchor approve --note \"<理由>\",git add governance docs/.ledger,再 git commit")
    return 1 if bad else 0


def _write_all(root, files, clash):
    """一次寫完、一次登記進暫存區;中途失敗就把已經寫的還原(做一半的現場沒辦法重跑)。
    clash 裡的檔給 (共同起點, 分支, 主線) 三份,登記成沒解的衝突:git status 看得到、git merge --abort 退得回去。"""
    modes = {x.split("\t", 1)[1]: x.split(" ", 1)[0] for x in
             _git(root, "ls-tree", "-r", "-z", "MERGE_HEAD", "--", *files).stdout.decode("utf-8").split("\0") if x}
    lines = []
    for rel, text in files.items():
        lines.append(f"0 {'0' * 40}\t{rel}")
        for n, t in enumerate(clash[rel], 1) if rel in clash else [(0, text)]:
            sha = _git(root, "hash-object", "-w", "--stdin", data=t.encode("utf-8")).stdout.decode("ascii").strip()
            lines.append(f"{modes.get(rel, '100644')} {sha} {n}\t{rel}")
    old = {rel: (root / rel).read_bytes() if (root / rel).is_file() else None for rel in files}
    done = []
    try:
        for rel, text in files.items():
            done.append(rel)
            _write(root / rel, text)
        _git(root, "update-index", "--index-info", data=("\n".join(lines) + "\n").encode("utf-8"))
    except BaseException:
        for rel in done:
            if old[rel] is not None:
                (root / rel).write_bytes(old[rel])
            elif (root / rel).is_file():
                (root / rel).unlink()
        raise
    # 這樣登記的項目沒有檔案時間,不補一次刷新,git merge --abort 會說 not uptodate 而拒絕;有沒解的衝突時它回非 0,不算錯。
    # 放在還原範圍外面:走到這裡檔案與暫存區已經是同一版,這時被中斷再還原檔案反而變成兩版
    try:
        _git(root, "update-index", "-q", "--unmerged", "--refresh", check=False)
    except BaseException:
        print("被中斷了,但內容都寫好了。要放棄這次合併:先跑一次 git status(讓 git 重新對過檔案),再 git merge --abort", file=sys.stderr)
        raise


def cmd_carry_check(root):
    base, ours, theirs = _carry_sides(root)
    return _carry_report(*_carry_problems(base, ours, theirs, suite_at(root)))


def _carry_merge(root, topic, base, ours, theirs):
    """分支對總檔的修改逐檔合進分檔(只算、不寫)→ (各檔檔頭, 各檔結果, 動到的檔, {撞到的檔: 三個版本})。"""
    heads = {ENTRY: ""}
    for f in theirs:
        if f != ENTRY:      # 自己新開的主題分檔不一定有開頭說明
            head, end, _rest = _git(root, "show", f"MERGE_HEAD:{PARTS}/{f}").stdout.decode("utf-8").partition(HEADER_END)
            heads[f] = head + end if end else ""
    owner = _owner_map(theirs)
    base_names = {k for u in base for k in u.keys[:1]}
    extra = [u for u in ours if topic and u.keys and u.keys[0] not in base_names]
    skip = {id(u) for u in extra}
    b, o = _distribute(base, owner), _distribute([u for u in ours if id(u) not in skip], owner)
    text = lambda us: "".join(u.text for u in us)      # noqa: E731
    clash, touched, result = {}, [], {}
    for f, t in theirs.items():
        bt, ot = text(b.get(f, [])), text(o.get(f, []))
        result[f] = t
        if bt != ot:
            result[f], rc = _merge3(ot, bt, t)
            touched.append(f)
            if rc:
                clash[f] = [heads[f] + x for x in (bt, ot, t)]
    if extra:
        name = f"test_{topic}.py"
        if name in theirs:
            raise SplitError(f"{PARTS}/{name} 主線已經有了,換一個主題名")
        result[name], heads[name] = text(extra), HEADER.format(topic=name[:-3])
        touched.append(name)
    return heads, result, touched, clash


def cmd_carry(root, topic):
    base, ours, theirs = _carry_sides(root)
    if _git(root, "ls-files", "-u", "-z", "--", ENTRY).stdout.count(b"\0") != 3 or b"\n<<<<<<< " not in (root / ENTRY).read_bytes():
        raise SplitError(f"{ENTRY} 沒有還沒解的衝突(可能已經搬過了);要檢查解完的結果用 carry --check,要重來先 git merge --abort")
    heads, result, touched, clash = _carry_merge(root, topic, base, ours, theirs)
    # 算完、比對過才寫;不對就一個檔都不動。比的是實際會寫出去的內容,不是中間算出來的
    final = {f: strip_header(heads[f] + t) for f, t in result.items()}
    look, n = [], 0
    if clash:
        bad = _entry_strays(theirs, final)
    else:
        bad, look, n = _carry_problems(base, ours, theirs, final)
    if bad:
        return _carry_report(bad, look, n)
    rel = lambda f: ENTRY if f == ENTRY else f"{PARTS}/{f}"      # noqa: E731
    files = {rel(f): heads[f] + result[f] for f in dict.fromkeys([ENTRY, *touched])}
    if _git(root, "ls-files", "-u", "--", BASELINE).stdout:      # 清單檔的衝突:主線那側已經是固定的指路檔
        files[BASELINE] = _git(root, "show", f"MERGE_HEAD:{BASELINE}").stdout.decode("utf-8")
    _write_all(root, files, {rel(f): three for f, three in clash.items()})
    for f in files:
        print(("⚠ 兩邊改到同一段,要人解:" if f in {rel(x) for x in clash} else "✓ 搬進 ") + f)
    if clash:
        print("解完衝突標記、git add 之後跑:python3.14 scripts/suite_split.py carry --check。要放棄就 git merge --abort")
        return 1
    return _carry_report([], look, n)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("split")
    sub.add_parser("verify").add_argument("--before", required=True)
    c = sub.add_parser("carry")
    c.add_argument("--new-file", default="", metavar="主題", help="分支新加的測試與輔助函式收進 test_<主題>.py,不塞進舊分檔")
    c.add_argument("--check", action="store_true", help="人手解完衝突、提交之前,再比一次測試名單與分支改過的內容")
    a = ap.parse_args(argv)
    root = Path(a.root)
    try:
        if a.cmd == "split":
            return cmd_split(root)
        if a.cmd == "verify":
            return cmd_verify(root, a.before)
        if a.new_file and not re.fullmatch(r"[a-z][a-z0-9_]*", a.new_file):
            raise SplitError("--new-file 只收小寫英文、數字、底線,開頭是英文")
        if a.check:
            return cmd_carry_check(root)
        return cmd_carry(root, a.new_file)
    except (SplitError, OSError, ValueError) as e:
        print(f"擋下:{e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
