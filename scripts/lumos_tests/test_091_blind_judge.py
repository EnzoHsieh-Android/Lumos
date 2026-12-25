# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_091_blind_judge:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 盲判代碼審 r1 的修補(governance/review-reports/code-android情境題盲判/r1-intake.md 甲到戊)──────────────
_BJT_SHA = "abc1234" + "0" * 33


def _bjt_line(kind="blind-judge", **kw):
    """一筆治理帳(gate code-loop);欄位照真實寫入的形狀。"""
    import json as _j
    d = {"ts": "2026-11-06T10:00:00+08:00", "commit": "abc1234", "gate": "code-loop", "kind": kind, "hard": False, "nodes": [], "note": "",
         "head_sha": _BJT_SHA, **kw}
    return _j.dumps(d, ensure_ascii=False) + "\n"


def _bjt_judg(seg, rid="D-1", vote=(False, None), reason="x", file="app/A.kt"):
    """一筆盲判事件的 blind_judge 欄:一段一列一票,票是 (applies, followed)。"""
    v = {"applies": vote[0], **({"followed": vote[1]} if vote[0] else {}), "reason": reason}
    return {seg: {"file": file, "rows": {rid: v}}}


def _bjt_seg(c):
    """16 碼段身分(同一個字重複)。"""
    return c * 16


def _bjt_ledger(lines):
    """臨時目錄放一份治理帳 → 目錄(呼叫端 rmtree)。"""
    root = Path(tempfile.mkdtemp(prefix="gctl-bjt-"))
    (root / "docs").mkdir()
    (root / "docs" / ".governance-log.jsonl").write_text("".join(lines), encoding="utf-8")
    return root


def t_blind_judge_ledger_is_truth():
    """[代碼審 r1 甲] 盲判紀錄只從治理帳折出:①帳有兩段、本機舊標記檔只有一段 → 讀到兩段(標記檔不當判定依據);
    ②標記檔內層形狀壞(格子是字串、first 是空物件)→ 不炸、照帳判缺第一盲判;③分支 a/b 的盲判不會被 a__b 讀到(壓縮檔名撞名);
    ④帳上形狀不對的那筆(適用卻沒 followed、票是字串、rows 不是物件、段那格不是物件、reason 不是字串、不適用卻有 followed、
    多了不認得的欄位、role 不認得)整筆跳過(同筆裡形狀對的格也不算),同一格後面形狀對的那筆才是第一筆;⑤分支名要完全相同;
    ⑥gov --stats 跟核對用同一套驗票;⑦整條路:標記檔宣稱每格都有盲判、帳上沒有 → check 照擋缺第一盲判。
    判準來源:r1-intake.md〈先查世界〉事件溯源一條(帳是唯一真相、衍生快取不當依據)與〈分組與去向〉甲。"""
    import json as _j, shutil
    m = _load_lumos_inproc()
    seg = _bjt_seg
    root = _bjt_ledger([_bjt_line(branch="feat/x", role="first", written_at="w1", blind_judge=_bjt_judg(seg("a"))),
                        _bjt_line(branch="feat/x", role="first", written_at="w2", blind_judge=_bjt_judg(seg("b")))])
    mk = root / "governance" / "code-loop" / "feat__x.blind-judge.json"
    mk.parent.mkdir(parents=True)
    mk.write_text(_j.dumps({"branch": "feat/x", "cells": {seg("a"): {"D-1": {"first": {"applies": False, "reason": "x"}}}}}), encoding="utf-8")
    got = m._kt_bj_read(root, "feat/x")
    check("甲① 帳有兩段、舊標記檔只有一段 → 讀到兩段", sorted(got) == [seg("a"), seg("b")], str(got)[:300])
    segs = [_bj_seg(seg("c"), ["D-1"])]
    ent = {"status": "satisfied", "question": "x", "segments": [{"seg": seg("c"), "rows": {"D-1": {"applies": False}}}]}
    for label, cells in (("格子是字串", {seg("c"): {"D-1": "x"}}), ("first 是空物件", {seg("c"): {"D-1": {"first": {}}}})):
        mk.write_text(_j.dumps({"branch": "feat/x", "cells": cells}), encoding="utf-8")
        try:
            probs, _n = m._kt_bj_check(segs, ent, m._kt_bj_read(root, "feat/x"))
            check(f"甲② 標記檔內層{label} → 不炸、照帳判缺第一盲判", len(probs) == 1 and "缺第一盲判" in probs[0], str(probs))
        except Exception as e:
            check(f"甲② 標記檔內層{label} → 不炸、照帳判缺第一盲判", False, repr(e))
    shutil.rmtree(root, ignore_errors=True)
    root = _bjt_ledger([_bjt_line(branch="a/b", role="first", written_at="w1", blind_judge=_bjt_judg(seg("d")))])
    mk = root / "governance" / "code-loop" / "a__b.blind-judge.json"
    mk.parent.mkdir(parents=True)
    mk.write_text(_j.dumps({"branch": "a/b", "cells": {seg("d"): {"D-1": {"first": {"applies": False, "reason": "x"}}}}}), encoding="utf-8")
    check("甲③ 分支 a/b 的盲判 → 讀 a__b 讀不到(壓縮檔名撞名不算數)", m._kt_bj_read(root, "a__b") == {}, str(m._kt_bj_read(root, "a__b")))
    check("甲③ ★對照★ 讀 a/b 讀得到", seg("d") in m._kt_bj_read(root, "a/b"), "")
    shutil.rmtree(root, ignore_errors=True)
    bad = (
        ("適用卻沒 followed", {seg("e"): {"file": "f", "rows": {"D-1": {"applies": True, "reason": "x"}}}}, "first"),
        ("票是字串", {seg("e"): {"file": "f", "rows": {"D-1": "applies"}}}, "first"),
        ("rows 不是物件", {seg("e"): {"file": "f", "rows": ["D-1"]}}, "first"),
        ("段那格不是物件", {seg("e"): "x"}, "first"),
        ("reason 不是字串", {seg("e"): {"file": "f", "rows": {"D-1": {"applies": False, "reason": 3}}}}, "first"),
        ("不適用卻有 followed", {seg("e"): {"file": "f", "rows": {"D-1": {"applies": False, "followed": True, "reason": "x"}}}}, "first"),
        ("多了不認得的欄位", {seg("e"): {"file": "f", "rows": {"D-1": {"applies": False, "reason": "x", "author": "y"}}}}, "first"),
        ("role 不認得", _bjt_judg(seg("e")), "third"),
    )
    for label, judg, role in bad:
        # 壞的那筆夾一格形狀對的 9 段:整筆跳過(9 段也不算),後面一筆形狀對的才是 e 段的第一筆
        root = _bjt_ledger([_bjt_line(branch="feat/x", role=role, written_at="w1", blind_judge={**judg, **_bjt_judg(seg("9"))}),
                            _bjt_line(branch="feat/x", role="first", written_at="w2",
                                      blind_judge=_bjt_judg(seg("e"), vote=(True, True), reason="後面那筆"))])
        try:
            got = m._kt_bj_read(root, "feat/x")
            ok = seg("9") not in got and ((got.get(seg("e")) or {}).get("D-1") or {}).get("first", {}).get("reason") == "後面那筆"
            check(f"甲④ 帳上那筆{label} → 整筆跳過、後面形狀對的才是第一筆", ok, str(got)[:300])
        except Exception as e:
            check(f"甲④ 帳上那筆{label} → 整筆跳過、後面形狀對的才是第一筆", False, repr(e))
        shutil.rmtree(root, ignore_errors=True)
    root = _bjt_ledger([_bjt_line(branch="Feat/x", role="first", written_at="w1", blind_judge=_bjt_judg(seg("f"))),
                        _bjt_line(branch="feat/x ", role="first", written_at="w2", blind_judge=_bjt_judg(seg("f")))])
    check("甲⑤ 分支名大小寫或尾端空白不同 → 都不算", m._kt_bj_read(root, "feat/x") == {}, str(m._kt_bj_read(root, "feat/x")))
    shutil.rmtree(root, ignore_errors=True)
    disp = _bjt_line(kind="dispositions", branch="f", written_at="w0",
                     dispositions={"kt-situation": {"status": "satisfied", "question": "q",
                                                    "segments": [{"seg": seg("g"), "rows": {"D-9": {"applies": True, "variant": "main", "evidence": "a:1"}}}]}})
    groot, vault = _stats_fixture("gctl-bjt-", [
        disp,
        _bjt_line(branch="f", role="first", written_at="w1", blind_judge={seg("g"): {"file": "app/A.kt", "rows": {"D-9": {"applies": True, "reason": "x"}}}}),
        _bjt_line(branch="f", role="first", written_at="w2", blind_judge=_bjt_judg(seg("g"), "D-9", (True, True))),
        _bjt_line(branch="f", role="first", written_at="w3", blind_judge={seg("h"): {"file": "app/A.kt", "rows": {"D-9": {"applies": True, "reason": "x"}}}})])
    try:
        out = run(vault, "gov", "--since", "9999", "--stats", expect_rc=0).stdout
        ln = next((x for x in out.splitlines() if "D-9:" in x and "作者判適用" in x), "")
        check("甲⑥ 統計跟核對同一套驗票:形狀壞的那筆不算、後面那筆判照做 → 相符率 1.00", "相符率 1.00" in ln, out[-800:])
        check("甲⑥ 形狀壞的那筆(另一段、同檔同候選列)也不算成重判", "被重判" not in out, out[-800:])
    finally:
        shutil.rmtree(groot, ignore_errors=True)
    cat = _sit_catalog()
    root, sha, segs2 = _bj_setup(cat)
    mk = root / "governance" / "code-loop" / "feat__sit.blind-judge.json"
    mk.parent.mkdir(parents=True, exist_ok=True)
    fake = {s: {r: {"first": {"applies": True, "followed": True, "reason": "x"}} for r in ("D-1", "D-3")} for s in segs2}
    mk.write_text(_j.dumps({"branch": "feat/sit", "cells": fake}), encoding="utf-8")
    rc, out = _bj_check(root, cat, sha)
    check("甲⑦ 整條路:標記檔宣稱每格都有盲判、帳上沒有 → check 照擋缺第一盲判", rc == 1 and "缺第一盲判" in out, out[-600:])


def t_blind_judge_ledger_deep_nesting():
    """[代碼審 r1 甲,修補後效能檢查找到的同族] 治理帳裡一行深層巢狀(帶 "blind-judge" 字樣,json 解析丟 RecursionError 不是 ValueError):
    讀盲判紀錄與提醒帳去重兩支都跳過那一行、不丟例外(照 gov 讀帳 _drift_jsonl_parse 的接法),其餘形狀對的照讀。"""
    import shutil
    m = _load_lumos_inproc()
    deep = '{"gate":"code-loop","kind":"blind-judge","branch":"feat/x","scope":"kt-situation","warned":1,"head_sha":"' + _BJT_SHA + '","x":' + "[" * 200000 + "]" * 200000 + "}\n"
    root = _bjt_ledger([deep, _bjt_line(branch="feat/x", role="first", written_at="w1", blind_judge=_bjt_judg("a" * 16))])
    try:
        try:
            got = m._kt_bj_read(root, "feat/x")
            check("甲 深層巢狀那一行跳過、形狀對的照讀", list(got) == ["a" * 16], str(got)[:200])
        except Exception as e:
            check("甲 深層巢狀那一行跳過、形狀對的照讀", False, repr(e)[:200])
        try:
            n = m._kt_sit_reminder_log(str(root), _BJT_SHA, [{"seg": "b" * 16, "file": "app/A.kt", "row": "D-1", "variant": "main", "text": "x"}])
            check("甲 提醒帳去重遇到深層巢狀那一行跳過、照記", n == 1, str(n))
        except Exception as e:
            check("甲 提醒帳去重遇到深層巢狀那一行跳過、照記", False, repr(e)[:200])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_blind_judge_no_new_cells_rejected():
    """[代碼審 r1 甲,正確性 F5] 整份盲判都是已有紀錄的格 → 不追加治理帳、rc 非零、講明整份沒生效與重判只能等段材料變;
    第一盲判與仲裁兩條寫入路徑各驗一次;部分是新格 → 照寫、印哪幾格以第一筆為準;寫入後本機不再有盲判標記檔。
    判準來源:r1-intake.md〈分組與去向〉甲。"""
    cat = _sit_catalog()
    root, _sha, segs = _bj_setup(cat)
    w = _bj_write(root, cat, {"segments": [_bj_ans(segs)["segments"][0]]})
    check("甲 前置:第一份(只有段一)寫入 rc0、帳一筆", w.returncode == 0 and len(_bj_events(root)) == 1, w.stderr[-300:])
    check("甲 寫入後不留本機盲判標記檔(讀側不讀它,寫了只會跟帳分歧)",
          not (root / "governance" / "code-loop" / "feat__sit.blind-judge.json").exists(), "")
    w = _bj_write(root, cat, _bj_ans(segs, d1=(False, None)))
    check("甲 部分是新格(段二)→ 照寫 rc0、帳兩筆、印以第一筆為準", w.returncode == 0 and len(_bj_events(root)) == 2
          and "以第一筆為準" in w.stdout + w.stderr, w.stdout[-300:] + w.stderr[-300:])
    w = _bj_write(root, cat, _bj_ans(segs, d1=(False, None), d3=(True, False)))
    out = w.stdout + w.stderr
    check("甲 整份都是已有紀錄的格(第一盲判)→ rc 非零、帳不加、講明沒生效與段材料變了才能重判",
          w.returncode != 0 and len(_bj_events(root)) == 2 and "沒生效" in out and "段材料" in out, out[-400:])
    arb = {"segments": [{"seg": segs[0], "rows": {"D-1": {"applies": True, "followed": True, "reason": "仲裁"}}}]}
    w1 = _bj_write(root, cat, arb, "--arbiter")
    w2 = _bj_write(root, cat, arb, "--arbiter")
    check("甲 仲裁第二份全是已有紀錄 → rc 非零、帳不加(第一份照寫)", w1.returncode == 0 and w2.returncode != 0 and len(_bj_events(root)) == 3
          and "沒生效" in (w2.stdout + w2.stderr), (w1.stderr + w2.stdout + w2.stderr)[-400:])


def t_blind_judge_range_shared_with_check():
    """[代碼審 r1 乙,架構對齊 F1] 盲判跟 code-loop check 算表態適用題用同一支範圍函式:分支兩個提交、推送範圍只含後一個時,
    check 用 merge-base(主線, 版本)..版本(兩個提交的段都要答),盲判 --diff 給推送範圍也照同一個範圍收段,寫完盲判 check 放行;
    分支頂端已在主線上(沒有自己的改動)→ 盲判跟 check 一樣沒有段。判準來源:r1-intake.md〈分組與去向〉乙。"""
    import json as _j
    cat = _sit_catalog()
    root = _sit_repo({"README2.md": "x\n"}, {"app/Screen.kt": _SIT_S2_KT})
    def g(*a):
        return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True)
    (root / "app" / "B.kt").write_text(_sit_file("        coroutineScope { val a = async { api.a() } }"), encoding="utf-8")
    g("add", "-A")
    g("commit", "-qm", "second")
    sha = g("rev-parse", "HEAD").stdout.strip()
    t = _sit_run(["pitfalls", "--diff", "main..HEAD", "--dispositions-template", "--repo", str(root)], cat)
    tpl = _sit_fill_others(_j.loads(t.stdout) if t.stdout.strip().startswith("{") else {})
    sit = tpl.get("kt-situation") or {}
    for a in sit.get("segments") or []:
        a["rows"] = {rid: {"applies": False} for rid in a["rows"]}
    files = {a["where"].split(":")[0] for a in sit.get("segments") or []}
    check("乙 前置:兩個提交各有情境段(Screen.kt 與 B.kt)", files == {"app/Screen.kt", "app/B.kt"}, str(files))
    f = root / "disp.json"
    f.write_text(_j.dumps(tpl, ensure_ascii=False), encoding="utf-8")
    w = _sit_run(["code-loop", "dispositions", str(f), "--branch", "feat/sit", "--repo", str(root)], cat)
    b = _sit_bj_agree(root, cat, sit)   # --diff HEAD~1..HEAD:推送範圍只含後一個提交
    rc, out = _bj_check(root, cat, sha)
    check("乙 盲判給推送範圍也照 check 的範圍收段 → 兩個提交的段都收、check 放行",
          w.returncode == 0 and b is not None and b.returncode == 0 and rc == 0, (b.stderr[-300:] if b else "") + out[-600:])
    g("branch", "-f", "main", "HEAD")
    t2 = _sit_run(["code-loop", "blind-judge", "--template", "--diff", "HEAD~1..HEAD", "--branch", "feat/sit", "--repo", str(root)], cat)
    d2 = _j.loads(t2.stdout) if t2.stdout.strip().startswith("{") else {}
    check("乙 分支頂端已在主線上 → 盲判跟 check 一樣沒有段、講明已在主線上", t2.returncode == 0 and d2.get("segments") == [] and "已在主線上" in t2.stderr,
          t2.stdout[:300] + t2.stderr[-300:])


def t_blind_judge_follows_disposition_branch():
    """[代碼審 r1 乙,架構對齊 F2] 盲判讀取跟表態用同一套分支解析:表態是從合併提交合進來那一側認到的(_disp_record_for 的 merge_side),
    盲判就讀那一側的帳、那一側的分支名;目標分支自己有有效表態時,讀目標分支、讀工作目錄的帳。判準來源:r1-intake.md〈分組與去向〉乙。"""
    import json as _j, shutil
    m = _load_lumos_inproc()
    got = []
    orig = m._kt_sit_verdict_one

    def spy(repo_root, diff_range, at_sha, ent, cache, deadline=None, branch=None, bj_raw=None, disp_rec=None):   # disp_rec:情境題引出處依作者表態日期分新舊制
        got.append((branch, bj_raw))
        return None
    pf = {"stack_questions_applicable": {"kt": ["q"]},
          "stack_questions_meta": {"kt": [{"id": "kt-situation", "applicable": True, "question": "q"}]}}
    sit = {"kt-situation": {"status": "satisfied", "question": "q", "segments": []}}
    d = Path(tempfile.mkdtemp(prefix="gctl-bjt-"))
    m._kt_sit_verdict_one = spy
    try:
        ev = {"gate": "code-loop", "kind": "dispositions", "branch": "feat/side", "head_sha": "e" * 40, "dispositions": sit}
        try:
            m._dispositions_verdict(d, pf, "f" * 40, "main", "f" * 40, "standard", merge_side=lambda: (ev, None),
                                    merge_ledger=lambda: "合進來那側的帳")
        except TypeError as e:
            got.append(("TypeError", str(e)[:80]))
        check("乙 表態從合進來那一側認到 → 盲判讀那一側的分支名與帳", got[-1:] == [("feat/side", "合進來那側的帳")], str(got))
        (d / "docs").mkdir()
        (d / "docs" / ".governance-log.jsonl").write_text(_j.dumps({"gate": "code-loop", "kind": "dispositions", "branch": "main", "head_sha": "f" * 40,
                                                                     "dispositions": sit}) + "\n", encoding="utf-8")
        try:
            m._dispositions_verdict(d, pf, "f" * 40, "main", "f" * 40, "standard", merge_side=lambda: (ev, None),
                                    merge_ledger=lambda: "合進來那側的帳")
        except TypeError as e:
            got.append(("TypeError", str(e)[:80]))
        check("乙 ★對照★ 目標分支自己有有效表態 → 盲判讀目標分支、讀工作目錄的帳", got[-1:] == [("main", None)], str(got))
    finally:
        m._kt_sit_verdict_one = orig
        shutil.rmtree(d, ignore_errors=True)


def t_blind_judge_two_blinds_needed_for_majority():
    """[代碼審 r1 丙,正確性 F4] 逐一列舉作者票 × 第一盲判 × 仲裁(第一盲判同作者不用仲裁、仲裁同作者另案):
    兩位盲判一致判「適用但沒照做」→ 三方多數判作者沒照做;三方各異 → 沒有多數、要人裁(不記成多數判作者沒照做、不叫改碼);
    兩位盲判一致判照做或不適用 → 不出提醒、不叫作者改碼、記一格。另驗:沒有多數的提醒印得出來、段放行的段也不出、
    證據提醒帳兩種多數決分開去重;仲裁同作者且作者判適用 → 那格記成盲判終局判照做(測試 F5 的 A2)。
    判準來源:r1-intake.md〈先查世界〉三方標註各異交人裁、〈分組與去向〉丙。"""
    m = _load_lumos_inproc()
    votes = {"照做": (True, True), "沒照做": (True, False), "不適用": (False, None)}
    author = {"照做": {"applies": True, "variant": "main", "evidence": "app/A.kt:3"}, "不適用": {"applies": False}}

    def run1(fv, rv, ans, waived=frozenset()):
        segs = [_bj_seg("s1", ["D-1"])]
        ent = {"status": "satisfied", "question": "x", "segments": [{"seg": "s1", "rows": {"D-1": ans}}]}
        return m._kt_bj_check(segs, ent, {"s1": {"D-1": _bj_cell(fv, rv)}}, waived=waived)
    for an, ans in author.items():
        for fn, fv in votes.items():
            for rn, rv in votes.items():
                if fn == an or rn == an:
                    continue
                probs, notes = run1(fv, rv, ans)
                mj = notes["majority"]
                tag = f"丙 作者{an}、第一盲判{fn}、仲裁{rn}"
                if fn == rn == "沒照做":
                    check(f"{tag} → 三方多數判作者沒照做", probs == [] and len(mj) == 1 and mj[0]["verdict"] == "majority-against-author"
                          and "三方多數判作者沒照做" in mj[0]["text"], str(mj))
                elif fn == rn:
                    check(f"{tag} → 兩位盲判一致判{fn}:不出提醒、不叫改碼、記一格", probs == [] and mj == [] and notes.get("blind_agree") == 1,
                          str(notes))
                else:
                    check(f"{tag} → 三方各異:沒有多數、要人裁,不記成多數判作者沒照做", probs == [] and len(mj) == 1
                          and mj[0]["verdict"] == "no-majority" and "沒有多數" in mj[0]["text"] and "要人裁" in mj[0]["text"]
                          and "三方多數" not in mj[0]["text"] and "改碼" not in mj[0]["text"], str(mj))
    probs, notes = run1(votes["照做"], votes["照做"], author["不適用"])
    check("丙 兩位盲判一致判照做(作者判不適用)→ 那格記成盲判終局判照做", notes["followed"] == {("s1", "D-1")}, str(notes))
    probs, notes = run1(votes["不適用"], votes["照做"], author["照做"])
    check("丙 仲裁同作者、作者判適用照做 → 記仲裁採作者、那格記成盲判終局判照做(A2)",
          notes["arbiter_author"] == 1 and notes["followed"] == {("s1", "D-1")}, str(notes))
    probs, notes = run1(votes["沒照做"], votes["不適用"], author["照做"], waived=frozenset({"s1"}))
    check("丙 段放行的段三方各異 → 不出提醒、記一格放行", notes["majority"] == [] and notes["waived_majority"] == 1, str(notes))
    probs, notes = run1(votes["沒照做"], votes["不適用"], author["照做"])
    lines = m._kt_sit_reminder_lines(notes["majority"])
    check("丙 沒有多數的提醒印成一行:沒有多數、要人裁、不擋,不被當成證據樣式提醒", len(lines) == 1 and "沒有多數的提醒" in lines[0]
          and "要人裁" in lines[0] and "不擋" in lines[0] and "證據樣式" not in lines[0],
          str(lines))
    root = _sit_repo({"README2.md": "x\n"}, {"app/Screen.kt": _SIT_S2_KT})
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
    both = [{"seg": "s1", "file": "app/A.kt", "row": "D-1", "variant": "main", "verdict": "majority-against-author", "text": "多數判沒照做"},
            {"seg": "s1", "file": "app/A.kt", "row": "D-1", "variant": "main", "verdict": "no-majority", "text": "沒有多數"}]
    m._kt_sit_reminder_log(str(root), sha, both)
    m._kt_sit_reminder_log(str(root), sha, both)
    w = [e for e in _sit_gov_events(root) if e.get("kind") == "warned"]
    check("丙 兩種多數決提醒各記一筆、重記不加", len(w) == 2 and {e.get("verdict") for e in w} == {"majority-against-author", "no-majority"}, str(w)[:400])


def t_gov_stats_situation_majority_count_only():
    """[代碼審 r1 丙,測試 F1] 多數決提醒(多數判作者沒照做、沒有多數)不進真陽性/誤報計數:統計只印則數並註明升擋前要人抽樣;
    證據樣式提醒照舊依盲判終局分。判準來源:r1-intake.md〈先查世界〉Tricorder 一條(同一批判者證不了自己的提醒)與〈分組與去向〉丙。"""
    import shutil
    seg = _bjt_seg
    disp = _bjt_line(kind="dispositions", branch="f", written_at="w0",
                     dispositions={"kt-situation": {"status": "satisfied", "question": "q", "segments": [
                         {"seg": seg("a"), "rows": {"D-1": {"applies": False}}},
                         {"seg": seg("b"), "rows": {"D-1": {"applies": True, "variant": "main", "evidence": "a:1"}}},
                         {"seg": seg("c"), "rows": {"D-1": {"applies": True, "variant": "main", "evidence": "a:1"}}}]}})
    first = {**_bjt_judg(seg("a"), vote=(True, True)), **_bjt_judg(seg("b"), vote=(True, False)), **_bjt_judg(seg("c"), vote=(True, True))}
    arb = {**_bjt_judg(seg("a"), vote=(True, True)), **_bjt_judg(seg("b"), vote=(False, None))}
    warned = [_bjt_line(kind="warned", scope="kt-situation", seg=seg("a"), row="D-1", variant=None, verdict="majority-against-author", note="x"),
              _bjt_line(kind="warned", scope="kt-situation", seg=seg("b"), row="D-1", variant="main", verdict="no-majority", note="x"),
              _bjt_line(kind="warned", scope="kt-situation", seg=seg("c"), row="D-1", variant="main", pending="blind-judge", note="x")]
    root, vault = _stats_fixture("gctl-bjt-", [disp, _bjt_line(branch="f", role="first", written_at="w1", blind_judge=first),
                                               _bjt_line(branch="f", role="arbiter", written_at="w2", blind_judge=arb), *warned])
    try:
        out = run(vault, "gov", "--since", "9999", "--stats", expect_rc=0).stdout
        mj = next((x for x in out.splitlines() if "多數決提醒" in x and "D-1" in x), "")
        check("丙 多數決提醒只印則數(2 則)、註明升擋前要人抽樣", "2 則" in mj and "人抽樣" in mj, out[-1200:])
        check("丙 多數決提醒不出真陽性/誤報", not any("提醒確認" in x and "多數決" in x for x in out.splitlines()), out[-1200:])
        ev = next((x for x in out.splitlines() if "提醒確認 D-1" in x), "")
        check("丙 證據樣式提醒照舊依盲判終局分(第一盲判同作者照做 → 誤報 1)", "證據樣式" in ev and "真陽性 0、誤報 1、待確認 0" in ev, out[-1200:])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_gov_stats_situation_confirm_edges():
    """[代碼審 r1 丁,測試 F5] 統計的幾個邊:作者與第一盲判不一致又沒仲裁 → 待確認(不是真陽性);同一格兩筆第一盲判只認先到的;
    同一(段,列)被不同版本各提醒一次只算一次;總數事件 keys 裡的(段,列)照算;kappa 樣本恰好 20 就印。
    判準來源:計劃範圍 7(盲判終局=第一盲判同作者就是第一盲判,否則看仲裁)與 S7 字面。"""
    import shutil
    seg = _bjt_seg
    yes = {"applies": True, "variant": "main", "evidence": "a:1"}
    disp = _bjt_line(kind="dispositions", branch="f", written_at="w0",
                     dispositions={"kt-situation": {"status": "satisfied", "question": "q", "segments": [
                         {"seg": seg(c), "rows": {"D-7": yes}} for c in "abce"]}})
    first1 = {**_bjt_judg(seg("a"), "D-7", (False, None)), **_bjt_judg(seg("b"), "D-7", (True, True)),
              **_bjt_judg(seg("c"), "D-7", (False, None)), **_bjt_judg(seg("e"), "D-7", (True, True))}
    first2 = _bjt_judg(seg("b"), "D-7", (False, None))
    arb = _bjt_judg(seg("c"), "D-7", (False, None))
    def w(s, sha=_BJT_SHA):
        return _bjt_line(kind="warned", scope="kt-situation", seg=s, row="D-7", variant="main", pending="blind-judge", note="x", head_sha=sha)
    lines = [disp, _bjt_line(branch="f", role="first", written_at="w1", blind_judge=first1),
             _bjt_line(branch="f", role="first", written_at="w2", blind_judge=first2),
             _bjt_line(branch="f", role="arbiter", written_at="w3", blind_judge=arb),
             w(seg("a")), w(seg("b")), w(seg("c")), w(seg("c"), "def5678" + "0" * 33),
             _bjt_line(kind="warned", scope="kt-situation", seg="*", row="*", count=1, pending="blind-judge", note="x",
                       keys=[f"{seg('e')}|D-7"])]
    lines += _bj_stats_events(20, lambda i: (i < 10, (True, True) if (i < 8 or 15 <= i <= 16) else (False, None)), row="D-8")
    root, vault = _stats_fixture("gctl-bjt-", lines)
    try:
        out = run(vault, "gov", "--since", "9999", "--stats", expect_rc=0).stdout
        ev = next((x for x in out.splitlines() if "提醒確認 D-7" in x), "")
        check("丁 待確認(不一致沒仲裁)1、誤報(先到的第一盲判照做 b、總數事件 keys 裡的 e)2、真陽性(仲裁同第一盲判 c,兩次提醒算一次)1",
              "真陽性 1、誤報 2、待確認 1" in ev, out[-1200:])
        d8 = next((x for x in out.splitlines() if "D-8:" in x and "作者判適用" in x), "")
        check("丁 kappa 樣本恰好 20 → 印 kappa", "kappa " in d8 and "無意義" not in d8 and "樣本 20" in d8, d8)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_pitfalls_situation_blind_judge_hint_gate():
    """[代碼審 r1 丁,測試 F2] pitfalls 的盲判四步跟著 stack_questions.gate:all 印;high-only 而這次不是 high 不印、是 high 才印;off 不印。
    判準來源:Systems/棧別提問表態閘「跟著 stack_questions.gate:設 high-only 而這次不是 high 就不印」。"""
    import json as _j
    cat = _sit_catalog()
    cfg = {"test_profile": "python", "test": {"method_regex": "(?m)^def (test_[A-Za-z0-9_]+)\\s*\\(", "run_cmd": "true"}}
    high = {"app.py": "import requests\ndef f():\n    requests.post('http://x')\n"}
    for mode, extra, want in (("all", {}, True), ("high-only", {}, False), ("high-only", high, True), ("off", {}, False)):
        root = _sit_repo({"README2.md": "x\n"}, {"app/Screen.kt": _SIT_S2_KT, **extra}, config={**cfg, "stack_questions": {"gate": mode}})
        j = _sit_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--json", "--no-lint", "--repo", str(root)], cat)
        jl = [x for x in j.stdout.splitlines() if x.startswith("{")]
        tier = _j.loads(jl[0]).get("tier") if jl else None
        r = _sit_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--repo", str(root)], cat)
        out = r.stdout + r.stderr
        check(f"丁 gate={mode}、tier={tier} → {'印' if want else '不印'}盲判四步", ("high" if extra else "非 high") == ("high" if tier == "high" else "非 high")
              and ("要跑盲判" in out) == want, f"tier={tier} " + out[-400:])


def t_blind_judge_doctor_situation_ai():
    """[代碼審 r1 丁,測試 F3] AI 下的段放行:doctor 的新增告警放行段真的印出「情境題段放行裡 N 條是 AI 放的」,
    推送前那一道算出待看計數、小結印出來(不是只測計數函式)。判準來源:計劃 S6「AI 下的段放行 應 在 doctor 列出直到 --ack」。"""
    root, commit = _tqg_gate_repo()
    m = _tqg_module()
    ok, err = m._lint_waivers_add(root, "kt-situation:abcdef0123456789", "kt-situation", "app/Screen.kt", "測試用的段放行理由寫滿十個字", "t", origin="ai")
    check("丁 前置:AI 段放行寫得進放行檔", ok, str(err))
    commit({".lumos/lint-waivers.json": (root / ".lumos" / "lint-waivers.json").read_text(encoding="utf-8")})
    d = _e2e_run(root, "doctor", env=_e2eg_env()).stdout
    check("丁 doctor 印出情境題段放行裡 1 條是 AI 放的", "情境題段放行裡 1 條是 AI 放的" in d, d[-800:])
    mb = _e2e_tgit(root, "rev-parse", "main").strip()
    h = _e2e_tgit(root, "rev-parse", "HEAD").strip()
    _blk, lv = _tqg_step(root, f"{mb}..{h}")
    say = _tqg_say(m._cl_say_lint_waive_notes)
    check("丁 推送前那一道算出情境段待看 1、小結印出來", (lv or {}).get("ai_pending_situation") == 1 and "情境題有 1 筆 AI 下的段放行" in say,
          str(lv)[:200] + say)


def t_blind_judge_pick_rows_skips_arbitrated():
    """[代碼審 r1 丁,測試 F4] --disagreements 只列作者與第一盲判不一致、還沒仲裁的格:已有仲裁 → 不列;沒仲裁 → 列;
    作者與第一盲判一致 → 不列;--missing 只列沒有第一盲判的。判準來源:計劃 S5 字面。"""
    m = _load_lumos_inproc()
    sg = _bj_seg("s1", ["D-1"])
    author = {"s1": {"D-1": {"applies": True, "variant": "main", "evidence": "a:1"}}}
    cases = (("不一致、沒仲裁", "disagreements", _bj_cell((True, False)), ["D-1"]),
             ("不一致、已有仲裁", "disagreements", _bj_cell((True, False), (True, True)), []),
             ("一致", "disagreements", _bj_cell((True, True)), []),
             ("--missing 沒有第一盲判", "missing", {}, ["D-1"]),
             ("--missing 已有第一盲判", "missing", _bj_cell((True, True)), []))
    for label, mode, cell, want in cases:
        got = m._kt_bj_pick_rows(sg, mode, {"s1": {"D-1": cell}}, author)
        check(f"丁 {label} → {want}", got == want, str(got))


def t_blind_judge_entry_shared():
    """[代碼審 r1 戊,架構對齊 F3] blind-judge 走 code-loop 既有的入口解析 repo 根與 --at-sha:--repo 指到不是目錄、--at-sha 不是提交、
    --branch 給空字串,三種擋下訊息跟 dispositions 一字不差。判準來源:r1-intake.md〈分組與去向〉戊。"""
    cat = _sit_catalog()
    root = _sit_repo({"README2.md": "x\n"}, {"app/Screen.kt": _SIT_S2_KT})
    (root / "afile").write_text("x", encoding="utf-8")
    f = root / "x.json"
    f.write_text("{}", encoding="utf-8")
    for label, extra in (("--repo 不是目錄", ["--repo", str(root / "afile")]), ("--at-sha 不是提交", ["--at-sha", "deadbeef", "--repo", str(root)]),
                         ("--branch 空字串", ["--branch", " ", "--repo", str(root)])):
        a = _sit_run(["code-loop", "dispositions", str(f), *extra], cat)
        b = _sit_run(["code-loop", "blind-judge", str(f), *extra], cat)
        check(f"戊 {label} → blind-judge 與 dispositions 同一句擋下", a.returncode == b.returncode == 2 and a.stderr.strip() == b.stderr.strip(),
              a.stderr[-200:] + " ｜ " + b.stderr[-200:])


def t_gov_situation_field_types():
    """[代碼審 r1 戊,架構對齊 F4] gov 讀情境題用到的欄位(role、seg、row、keys)型別不對 → 那一行整行跳過、gov 不當掉。
    每一欄各一份帳:一筆壞的加一筆好的,code-loop 的原始行數只剩 1(型別不對的那行讀入時就跳過;去重後那欄會把同秒的 warned 併掉,分不出來)。判準來源:_GOV_FIELD_TYPES 的註解(新增 mapper 用到的欄位要一起補)。"""
    import shutil
    good = _bjt_line(kind="warned", scope="kt-situation", seg="a" * 16, row="D-1", variant="main", pending="blind-judge", note="ok")
    bads = (("role 是清單", _bjt_line(branch="f", role=["first"], written_at="w9", blind_judge=_bjt_judg("b" * 16))),
            ("seg 是清單", _bjt_line(kind="warned", scope="kt-situation", seg=["x"], row="D-1", note="bad")),
            ("row 是清單", _bjt_line(kind="warned", scope="kt-situation", seg="c" * 16, row=["D-1"], note="bad")),
            ("keys 是數字", _bjt_line(kind="warned", scope="kt-situation", seg="*", row="*", keys=5, note="bad")),
            # 選擇點人裁寫回的父條款與需求缺口欄位(Projects/選擇點存活寫回成子條款_計劃〈範圍〉7)
            ("parent_via 是清單", _bjt_line(kind="warned", scope="kt-situation", seg="d" * 16, row="D-1", parent_via=["flag"], note="bad")),
            ("parent 是數字", _bjt_line(kind="warned", scope="kt-situation", seg="d" * 16, row="D-1", parent=1, note="bad")),
            ("parent_listed 是字串", _bjt_line(kind="warned", scope="kt-situation", seg="d" * 16, row="D-1", parent_listed="yes", note="bad")),
            ("gap 是數字", _bjt_line(kind="warned", scope="kt-situation", seg="d" * 16, row="D-1", gap=1, note="bad")),
            ("gap_via 是清單", _bjt_line(kind="warned", scope="kt-situation", seg="d" * 16, row="D-1", gap_via=["flag"], note="bad")),
            ("gap_layer 是字串", _bjt_line(kind="warned", scope="kt-situation", seg="d" * 16, row="D-1", gap_layer="3", note="bad")),
            ("gap_pending 是字串", _bjt_line(kind="warned", scope="kt-situation", seg="d" * 16, row="D-1", gap_pending="no", note="bad")),
            # 寫回當時的候選狀態(Projects/選擇點寫回實跑問題修補_計劃〈範圍〉1)
            ("parent_cands 是清單", _bjt_line(kind="warned", scope="kt-situation", seg="d" * 16, row="D-1", parent_cands=["ok"], note="bad")))
    for label, bad in bads:
        root, vault = _stats_fixture("gctl-bjt-", [bad, good])
        try:
            r = run(vault, "gov", "--since", "9999", "--stats")
            line = next((ln for ln in r.stdout.splitlines() if ln.strip().startswith("code-loop")), "")
            check(f"戊 {label} → 整行跳過、gov 不當掉(code-loop 原始行數 1)", r.returncode == 0 and line.split()[2:3] == ["1"],
                  line + r.stderr[-300:])
        finally:
            shutil.rmtree(root, ignore_errors=True)


# ── 情境題答案引規格出處(Projects/情境題答案要引規格出處與回寫循環_計劃 範圍 1 到 3、S1 到 S7、S18)──────────────
# 固定材料:一個圖譜(搜尋計劃 doing、lands_in 指到 app/Screen.kt 的家 Systems/搜尋;結帳計劃 doing、連到別處),
# 一支情境檔 _SIT_S2_KT(第一段 D-1、第二段 D-3)。條款本文與引句的實字數、哪幾條在〈驗收條款〉節都照下面的字面手數。
import shutil as _ksp_sh

_KSP_SEARCH_PLAN = """---
type: project
status: doing
lands_in:
  - "[[{land}]]"
---
# 搜尋_計劃
{extra}
## 驗收條款

- [S1] 當使用者開啟搜尋頁,系統 應 顯示輸入框 [test:test_a]
- [S2] 當沒有結果,系統 應 顯示空狀態 [test:test_b]
- [S3] 當使用者連續輸入,搜尋結果 應 只顯示最後一次查詢的結果 [test:test_c]
- [S5] 當使用者連續輸入,搜尋結果 應 用 `flatMapLatest` 只顯示最後一次查詢的結果 [test:test_e]

## 其他

- [S4] 當網路斷線,系統 應 顯示重試按鈕的提示文字 [test:test_d]
"""
_KSP_CHECKOUT_PLAN = """---
type: project
status: doing
lands_in:
  - "[[Systems/結帳]]"
---
# 結帳_計劃

## 驗收條款

- [S1] 當使用者按下結帳,系統 應 建立訂單並顯示訂單編號 [test:test_x]
"""
_KSP_HOME = """---
type: system
status: doing
about_code:
  - {code}
---
# 搜尋
"""
_KSP_V = "docs/t-knowledge"
_KSP_S3 = "Projects/搜尋_計劃#S3"
_KSP_Q3 = "只顯示最後一次查詢的結果"          # 12 個實字,S3 本文裡逐字有
_KSP_MAIN12 = {"applies": True, "variant": "main", "evidence": "app/Screen.kt:12"}


def _ksp_vault(land="Systems/搜尋", code="app/Screen.kt", extra=""):
    return {f"{_KSP_V}/Projects/搜尋_計劃.md": _KSP_SEARCH_PLAN.format(land=land, extra=extra),
            f"{_KSP_V}/Projects/結帳_計劃.md": _KSP_CHECKOUT_PLAN,
            f"{_KSP_V}/Systems/搜尋.md": _KSP_HOME.format(code=code)}


class _ksp_since:
    """測試期間把情境題出處的生效日改成 day(總開關預設 9999,既有情境題測試停在生效前),離開時還原。"""
    def __init__(self, day):
        self.day = day

    def __enter__(self):
        self.old = _os_mod.environ.get("LUMOS_KT_SIT_SPEC_SINCE")
        _os_mod.environ["LUMOS_KT_SIT_SPEC_SINCE"] = self.day
        return self

    def __exit__(self, *_a):
        if self.old is None:
            _os_mod.environ.pop("LUMOS_KT_SIT_SPEC_SINCE", None)
        else:
            _os_mod.environ["LUMOS_KT_SIT_SPEC_SINCE"] = self.old


def _ksp_repo(vault=None):
    """main 上提交圖譜(vault=None 用預設那份;給 {} 就沒有圖譜),feat/sit 分支加 app/Screen.kt。回 (root, HEAD 的 sha)。"""
    base = dict(_ksp_vault() if vault is None else vault)
    base["README2.md"] = "x\n"
    root = _sit_repo(base, {"app/Screen.kt": _SIT_S2_KT})
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
    return root, sha


def _ksp_verdict(root, sha, ent_fn, rec=None, waive_first=False, patch=None, bj_fn=None):
    """行程內跑推送前的情境題核對(_kt_sit_verdict_one,沒給 bj_fn=沒有 branch、不核盲判):表換成測試型錄、segs 從被推版本重算,
    ent_fn(segs) 產作者答案。rec=作者表態事件(預設寫於 2026-12-01,配合呼叫端的生效日);waive_first=第一段寫段放行。
    patch={函式名: 替身}:暫時換掉 lumos 裡的函式(造失敗用)。bj_fn(segs) → 盲判帳全文(位元組):給了就以分支 feat/sit 核盲判。
    回 (問題句或 None, segs, cache)。"""
    import json as _j
    m = _load_lumos_inproc()
    rows, _e = m._kt_decision_table(_sit_catalog())
    segs = m._kt_situation_segments(root, "HEAD~1..HEAD", sha, table=rows)
    if waive_first:
        (Path(root) / ".lumos" / "lint-waivers.json").write_text(
            _j.dumps({"waivers": [{"key": "kt-situation:" + segs[0]["seg"], "rule": "kt-situation", "reason": "測試"}]}), encoding="utf-8")
    orig = {"_KT_DT_ROWS": m._KT_DT_ROWS}
    m._KT_DT_ROWS = rows
    for k, v in (patch or {}).items():
        orig[k] = getattr(m, k)
        setattr(m, k, v)
    try:
        cache = {}
        bjk = {"branch": "feat/sit", "bj_raw": bj_fn(segs)} if bj_fn is not None else {}
        pr = m._kt_sit_verdict_one(str(root), "HEAD~1..HEAD", sha, ent_fn(segs), cache,
                                   disp_rec=rec if rec is not None else {"written_at": "2026-12-01T09:00:00+08:00", "ts": "2026-12-01T09:00:00+08:00"},
                                   **bjk)
    finally:
        for k, v in orig.items():
            setattr(m, k, v)
    return pr, segs, cache


def _ksp_d1(**spec):
    """第一段 D-1 答適用(照標準寫法、evidence 第 12 行)加上 spec/quote;第二段 D-3 答不適用。"""
    return lambda segs: _sit_ans(segs, {**_KSP_MAIN12, **spec}, {"applies": False})


def _ksp_ledger_disp(root):
    import json as _j
    p = Path(root) / "docs" / ".governance-log.jsonl"
    if not p.is_file():
        return []
    return [d for d in (_j.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip().startswith("{"))
            if d.get("kind") == "dispositions"]


def t_kt_sit_spec_shape():
    """[情境題答案要引規格出處 S1] 表態收件(code-loop dispositions)在今天已過生效日時驗出處兩欄的形狀,不合整份不寫治理帳:
    ①引句正規化後不到 10 個實字(預期值表 S1 第一列「只要 最新 一次」=6 字);②沒出處卻有引句(S1 第二列);
    ③出處寫法不合〈用詞〉:編號帶前導 0、少 S、不在 Projects/ 底下、不是字串;④答不適用的列填了照樣驗。
    對照:合格的一份寫得進去;同一份壞形狀在生效日之前照舊制收(證明是依生效日切換);型錄自檢 check.py 走的 _kt_sit_row_check 照舊制。
    判準來源:計劃〈用詞〉出處、引句與〈範圍〉1「收的時候(形狀)」;應抓到的錯:沒驗形狀、門檻數錯(數了空白)、生效日沒接上收件。"""
    import json as _j
    cat = _sit_catalog()
    root, tpl, _sha = _sit_s2_setup(cat)
    segs = [{"seg": s["seg"], "rows": list(s["rows"])} for s in (tpl.get("kt-situation") or {}).get("segments") or []]
    check("S1 ★前置★ 樣板切出兩段", len(segs) == 2, str(segs))

    def write(sit):
        doc = dict(tpl)
        doc["kt-situation"] = sit
        f = root / "disp.json"
        f.write_text(_j.dumps(doc, ensure_ascii=False), encoding="utf-8")
        return _sit_run(["code-loop", "dispositions", str(f), "--repo", str(root)], cat)

    try:
        with _ksp_since("2000-01-01"):
            cases = [
                ("引句 6 個實字(只要 最新 一次)", {"spec": _KSP_S3, "quote": "只要 最新 一次"}, None, "quote"),
                ("沒出處卻有引句", {"spec": "", "quote": "使用者連續輸入時只顯示最後一次"}, None, "quote 也要留空"),
                ("編號帶前導 0(S03)", {"spec": "Projects/搜尋_計劃#S03", "quote": _KSP_Q3}, None, "spec"),
                ("少了 S(#3)", {"spec": "Projects/搜尋_計劃#3", "quote": _KSP_Q3}, None, "spec"),
                ("不在 Projects/ 底下", {"spec": "搜尋_計劃#S3", "quote": _KSP_Q3}, None, "spec"),
                ("spec 不是字串", {"spec": 3, "quote": _KSP_Q3}, None, "字串"),
                ("答不適用的列填了壞引句", None, {"applies": False, "spec": _KSP_S3, "quote": "太短了"}, "quote"),
            ]
            for label, d1, d3, word in cases:
                n0 = len(_ksp_ledger_disp(root))
                sit = _sit_ans(segs, {**_KSP_MAIN12, **d1} if d1 is not None else _KSP_MAIN12, d3 or {"applies": False})
                w = write(sit)
                check(f"S1 {label} → 拒收(rc2)、治理帳沒多一筆", w.returncode == 2 and len(_ksp_ledger_disp(root)) == n0 and word in w.stderr,
                      f"rc={w.returncode} {w.stderr[-400:]}")
            n0 = len(_ksp_ledger_disp(root))
            w = write(_sit_ans(segs, {**_KSP_MAIN12, "spec": _KSP_S3, "quote": _KSP_Q3}, {"applies": False}))
            check("S1 ★對照★ 合格的出處與 12 字引句 → 寫進去(rc0、帳多一筆)", w.returncode == 0 and len(_ksp_ledger_disp(root)) == n0 + 1, w.stderr[-400:])
            w = write(_sit_ans(segs, {**_KSP_MAIN12, "spec": "Projects/搜尋_計劃.md#S3", "quote": "  只顯示最後一次  查詢的結果 "}, {"applies": False}))
            check("S1 ★對照★ 計劃名帶 .md、引句前後與中間多空白(收成一個仍 12 字)→ 照收", w.returncode == 0, w.stderr[-400:])
            w = write(_sit_ans(segs, _KSP_MAIN12, {"applies": False}))
            check("S1 ★對照★ 答適用但兩欄都沒寫 → 形狀照收(沒出處是推送前的事,S3)", w.returncode == 0, w.stderr[-400:])
        with _ksp_since("9999-12-31"):
            w = write(_sit_ans(segs, {**_KSP_MAIN12, "spec": _KSP_S3, "quote": "只要 最新 一次"}, {"applies": False}))
            check("S1 ★對照★ 生效日之前 → 同一份壞引句照舊制收(rc0)", w.returncode == 0, w.stderr[-400:])
        m = _load_lumos_inproc()
        sg = {"seg": "s1", "file": "app/A.kt", "start": 1, "end": 3, "lines": [2], "rows": ["D-1"], "material": [1, 3], "_mat": "", "_code": ["", "", ""]}
        row = {"id": "D-1", "switch": False, "evidence": {"main": None, "alt": None}, "alt": "", "standard": ""}
        with _ksp_since("2000-01-01"):
            got = m._kt_sit_row_check(sg, "D-1", {"applies": True, "variant": "main", "evidence": "app/A.kt:2", "spec": "亂寫", "quote": "x"}, row)
        check("S1 型錄自檢 check.py 的 _kt_sit_row_check 照舊制(壞的出處兩欄不看)", got is None, repr(got))
    finally:
        _ksp_sh.rmtree(root, ignore_errors=True)
        _ksp_sh.rmtree(cat.parent, ignore_errors=True)


def t_kt_sit_spec_verify():
    """[情境題答案要引規格出處 S2] 推送前核對作者答適用那列的出處內容(預期值表 S2 四列加邊界):
    ①引搜尋計劃 S3、引句「只顯示最後一次查詢的結果」→ 不擋;②引結帳計劃 S1(存在但不在對應名單)→ 擋,印對應計劃與條款清單;
    ③引句「只顯示每一次查詢的結果」(本文沒有)→ 擋;④S5 本文保留反引號,引句少了反引號 → 擋、帶反引號 → 過;
    ⑤S4 定義在〈其他〉節(不在〈驗收條款〉)→ 擋;⑥S9 不存在 → 擋;⑦引句多空白(正規化收成一個)→ 過;⑧答不適用的列填了錯出處 → 擋。
    判準來源:計劃〈範圍〉1 推送前核對、〈用詞〉出處/出處本文/引句;應抓到的錯:不查名單、不限〈驗收條款〉節、出處本文剝了反引號、引句沒正規化、不適用列不驗。"""
    root, sha = _ksp_repo()
    try:
        with _ksp_since("2026-11-13"):
            pr, segs, _c = _ksp_verdict(root, sha, _ksp_d1(spec=_KSP_S3, quote=_KSP_Q3))
            check("S2 ★前置★ 兩段、第一段候選列 D-1", [s["rows"] for s in segs] == [["D-1"], ["D-3"]], str([s["rows"] for s in segs]))
            check("S2 ①引搜尋計劃 S3、引句逐字在本文 → 不擋", pr is None, repr(pr))
            pr, _s, _c = _ksp_verdict(root, sha, _ksp_d1(spec="Projects/結帳_計劃#S1", quote="建立訂單並顯示訂單編號"))
            check("S2 ②引不在對應名單的結帳計劃 → 擋、講不在名單", isinstance(pr, str) and "不在這次的對應計劃名單" in pr, repr(pr))
            check("S2 ②擋下訊息印對應計劃的條款清單(搜尋計劃、S1 到 S3 與 S5 的前段文字;不列結帳計劃、不列節外的 S4)",
                  isinstance(pr, str) and "Projects/搜尋_計劃:S1 當使用者開啟搜尋頁" in pr and "S3 當使用者連續輸入,搜尋結果 應 只顯示最後一" in pr
                  and "S5 " in pr and "Projects/結帳_計劃:" not in pr and "S4 當網路斷線" not in pr, repr(pr))
            pr, _s, _c = _ksp_verdict(root, sha, _ksp_d1(spec=_KSP_S3, quote="只顯示每一次查詢的結果"))
            check("S2 ③引句不在出處本文 → 擋", isinstance(pr, str) and "引句不在" in pr and "S3" in pr, repr(pr))
            pr, _s, _c = _ksp_verdict(root, sha, _ksp_d1(spec="Projects/搜尋_計劃#S5", quote="用 flatMapLatest 只顯示最後一次"))
            check("S2 ④出處本文保留反引號:引句少了反引號 → 擋", isinstance(pr, str) and "引句不在" in pr, repr(pr))
            pr, _s, _c = _ksp_verdict(root, sha, _ksp_d1(spec="Projects/搜尋_計劃#S5", quote="用 `flatMapLatest` 只顯示最後一次"))
            check("S2 ④★對照★ 引句照本文帶反引號 → 不擋", pr is None, repr(pr))
            pr, _s, _c = _ksp_verdict(root, sha, _ksp_d1(spec="Projects/搜尋_計劃#S4", quote="顯示重試按鈕的提示文字"))
            check("S2 ⑤條款定義在〈驗收條款〉節以外 → 擋", isinstance(pr, str) and "沒有 S4" in pr, repr(pr))
            pr, _s, _c = _ksp_verdict(root, sha, _ksp_d1(spec="Projects/搜尋_計劃#S9", quote=_KSP_Q3))
            check("S2 ⑥條款不存在 → 擋", isinstance(pr, str) and "沒有 S9" in pr, repr(pr))
            pr, _s, _c = _ksp_verdict(root, sha, _ksp_d1(spec=_KSP_S3, quote="搜尋結果   應\n只顯示最後一次"))
            check("S2 ⑦引句的連續空白與換行收成一個空格後逐字在本文 → 不擋", pr is None, repr(pr))
            pr, _s, _c = _ksp_verdict(root, sha, lambda segs: _sit_ans(segs, {**_KSP_MAIN12, "spec": _KSP_S3, "quote": _KSP_Q3},
                                                                       {"applies": False, "spec": "Projects/結帳_計劃#S1", "quote": "建立訂單並顯示訂單編號"}))
            check("S2 ⑧答不適用的列填了不在名單的出處 → 照樣核、擋", isinstance(pr, str) and "D-3" in pr and "不在這次的對應計劃名單" in pr, repr(pr))
            # 代碼審 r1 t6、c5:整份全答不適用(沒有一列適用)時,填了出處的列一樣算名單、照核對
            pr, _s, _c = _ksp_verdict(root, sha, lambda segs: _sit_ans(segs, {"applies": False, "spec": "Projects/搜尋_計劃#S9", "quote": _KSP_Q3},
                                                                       {"applies": False}))
            check("S2 ⑨全答不適用、一列填了不存在的條款 → 照樣核、擋", isinstance(pr, str) and "D-1" in pr and "沒有 S9" in pr, repr(pr))
            pr, _s, _c = _ksp_verdict(root, sha, lambda segs: _sit_ans(segs, {"applies": False, "spec": _KSP_S3, "quote": _KSP_Q3}, {"applies": False}))
            check("S2 ⑨★對照★ 全答不適用、填的出處存在且引句對得上 → 不擋", pr is None, repr(pr))
            pr, _s, _c = _ksp_verdict(root, sha, lambda segs: _sit_ans(segs, {"applies": False, "spec": _KSP_S3, "quote": _KSP_Q3}, {"applies": False}),
                                      patch={"_drift_tree_env": lambda *a, **k: None})
            check("S2 ⑨全答不適用、填了出處但名單算不出 → 擋(名單算不出整題擋的既有規則)", isinstance(pr, str) and "算不出對應計劃" in pr, repr(pr))
    finally:
        _ksp_sh.rmtree(root, ignore_errors=True)


def t_kt_sit_spec_missing_blocks():
    """[情境題答案要引規格出處 S3] 作者答 D-1 適用、spec 空 → 推送前擋,訊息印人裁指令骨架(帶好這段的段身分與列)與現有條款清單;
    對照:同一段答不適用、spec 空 → 不擋(只有答適用的列要引);生效日之前寫的表態 → 不擋(S18 另測細節)。
    判準來源:計劃〈範圍〉2 與預期值表 S3 列;應抓到的錯:答適用沒出處放行、骨架沒帶段與列、只擋不給改引的清單。"""
    root, sha = _ksp_repo()
    try:
        with _ksp_since("2026-11-13"):
            pr, segs, _c = _ksp_verdict(root, sha, _ksp_d1(spec="", quote=""))
            seg = segs[0]["seg"] if segs else "?"
            check("S3 答適用、spec 空 → 擋、講沒有出處", isinstance(pr, str) and "沒有出處" in pr, repr(pr))
            check("S3 擋下訊息印人裁指令骨架(這段的段身分、--row D-1、這段的檔)",
                  isinstance(pr, str) and f"lumos situation-rule --seg {seg} --row D-1 --plan Projects/<計劃名>" in pr and "--file app/Screen.kt" in pr, repr(pr))
            check("S3 擋下訊息列出現有條款讓作者改引", isinstance(pr, str) and "Projects/搜尋_計劃:S1" in pr and "S3 當使用者連續輸入" in pr, repr(pr))
            pr, _s, _c = _ksp_verdict(root, sha, lambda segs: _sit_ans(segs, {"applies": False}, {"applies": False}))
            check("S3 ★對照★ 答不適用、spec 空 → 不擋", pr is None, repr(pr))
            pr, _s, _c = _ksp_verdict(root, sha, _ksp_d1(), rec={"written_at": "2026-11-12T23:59:00+08:00"})
            check("S3 ★對照★ 表態寫於生效日前一天 → 不擋", pr is None, repr(pr))
    finally:
        _ksp_sh.rmtree(root, ignore_errors=True)


def t_kt_sit_spec_no_plan_template():
    """[情境題答案要引規格出處 S4] 表態樣板(pitfalls --dispositions-template)在今天已過生效日時:每列多 spec、quote 兩欄(空字串);
    範圍找不到任何對應計劃(搜尋計劃 lands_in 指到別處、範圍只改了 kt 檔)→ 說明印寫計劃、人裁、段放行三條路,推送前答適用的列照擋(範圍 3);
    對照:有對應計劃時列出計劃與條款編號(節外的 S4 不列);生效日之前樣板沒有兩欄;--carry 帶來的舊答案兩欄補空字串、不自動填。
    判準來源:計劃〈範圍〉1 樣板、〈範圍〉3 與預期值表 S4 列;應抓到的錯:名單空時沒講出路、樣板漏欄、carry 把別的值填進兩欄。"""
    import json as _j
    cat = _sit_catalog()
    roots = []
    try:
        def tpl_of(root):
            t = _sit_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--dispositions-template", "--repo", str(root)], cat)
            return (_j.loads(t.stdout) if t.stdout.strip().startswith("{") else {}).get("kt-situation") or {}, t
        root, sha = _ksp_repo(_ksp_vault(land="Systems/其他"))
        roots.append(root)
        with _ksp_since("2000-01-01"):
            sit, t = tpl_of(root)
            help_ = sit.get("spec_help") or ""
            check("S4 名單空 → 說明印三條路:寫計劃、人裁、段放行", "寫一份計劃" in help_ and "人裁" in help_ and "lumos situation-rule" in help_
                  and "段放行" in help_ and "lint-waive kt-situation:" in help_, help_ + t.stderr[-300:])
            rows = [r for s in sit.get("segments") or [] for r in s["rows"].values()]
            check("S4 樣板每列多 spec、quote 兩欄(空字串)", rows and all(r.get("spec") == "" and r.get("quote") == "" for r in rows), str(rows))
            check("S4 樣板的說明放在 segments 之前", list(sit).index("spec_help") < list(sit).index("segments") if "spec_help" in sit else False, str(list(sit)))
            pr, _s, _c = _ksp_verdict(root, sha, _ksp_d1(spec="", quote=""))
            check("S4 名單空、答適用的列 → 推送前擋,訊息同樣講三條路", isinstance(pr, str) and "沒有出處" in pr and "找不到任何對應計劃" in pr
                  and "段放行" in pr, repr(pr))
        root2, _sha2 = _ksp_repo()
        roots.append(root2)
        with _ksp_since("2000-01-01"):
            sit, t = tpl_of(root2)
            check("S4 ★對照★ 有對應計劃 → spec_plans 列搜尋計劃的 S1、S2、S3、S5(節外的 S4 不列、沒連到的結帳計劃不列)",
                  sit.get("spec_plans") == {"Projects/搜尋_計劃": ["S1", "S2", "S3", "S5"]} and "找不到任何對應計劃" not in (sit.get("spec_help") or ""),
                  str(sit.get("spec_plans")) + t.stderr[-300:])
        with _ksp_since("9999-12-31"):
            sit, _t = tpl_of(root2)
            rows = [r for s in sit.get("segments") or [] for r in s["rows"].values()]
            check("S4 ★對照★ 生效日之前 → 樣板沒有兩欄、沒有說明", rows and all("spec" not in r and "quote" not in r for r in rows) and "spec_help" not in sit, str(sit)[:400])
            # 舊制寫一份表態(沒有兩欄),再用新制樣板 --carry
            doc = _sit_fill_others(_j.loads(_sit_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--dispositions-template", "--repo", str(root2)], cat).stdout))
            segs = [{"seg": s["seg"], "rows": list(s["rows"])} for s in sit["segments"]]
            doc["kt-situation"] = _sit_ans(segs, _KSP_MAIN12, {"applies": False})
            # 答案照樣板帶 material(2026-12-04 起樣板每段有這欄;沒有的舊答案 carry 時 evidence 會被清空要重填,
            # Projects/代碼審收尾順序_計劃 範圍 3、S8——這裡驗的是出處兩欄,不是那條)
            for _a, _s in zip(doc["kt-situation"]["segments"], sit["segments"]):
                if _s.get("material"):
                    _a["material"] = _s["material"]
            f = root2 / "disp.json"
            f.write_text(_j.dumps(doc, ensure_ascii=False), encoding="utf-8")
            w = _sit_run(["code-loop", "dispositions", str(f), "--repo", str(root2)], cat)
            check("S4 ★前置★ 舊制表態寫得進去", w.returncode == 0, w.stderr[-300:])
        with _ksp_since("2000-01-01"):
            t = _sit_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--dispositions-template", "--carry", "--repo", str(root2)], cat)
            sit = (_j.loads(t.stdout) if t.stdout.strip().startswith("{") else {}).get("kt-situation") or {}
            first = ((sit.get("segments") or [{}])[0].get("rows") or {}).get("D-1") or {}
            check("S4 --carry 沿用舊答案:applies 等照舊,兩欄補空字串(不自動填)",
                  first.get("applies") is True and first.get("evidence") == "app/Screen.kt:12" and first.get("spec") == "" and first.get("quote") == "",
                  str(first) + t.stderr[-300:])
    finally:
        for r in roots:
            _ksp_sh.rmtree(r, ignore_errors=True)
        _ksp_sh.rmtree(cat.parent, ignore_errors=True)


def t_kt_sit_spec_waiver():
    """[情境題答案要引規格出處 S5] 第一段有 kt-situation:<段身分> 段放行:答適用、spec 空 → 不擋(出處擋略過);同一段缺一列答案照擋;
    形狀不合(引句太短)照擋;沒有圖譜的專案(名單算不出來)只要答適用的列都在放行段裡 → 不去算名單、不擋。
    對照:沒有段放行的同一份答案擋(S3)。判準來源:計劃〈範圍〉2 段放行是出口、預期值表 S5 列;應抓到的錯:段放行沒蓋過出處擋、段放行連缺列都放掉。"""
    roots = []
    try:
        with _ksp_since("2026-11-13"):
            root, sha = _ksp_repo()
            roots.append(root)
            pr, _s, _c = _ksp_verdict(root, sha, _ksp_d1(spec="", quote=""))
            check("S5 ★對照★ 沒有段放行 → 擋", isinstance(pr, str) and "沒有出處" in pr, repr(pr))
            pr, _s, _c = _ksp_verdict(root, sha, _ksp_d1(spec="", quote=""), waive_first=True)
            check("S5 第一段有段放行、答適用沒出處 → 不擋", pr is None, repr(pr))
            pr, _s, _c = _ksp_verdict(root, sha, _ksp_d1(spec="Projects/結帳_計劃#S1", quote="建立訂單並顯示訂單編號"), waive_first=True)
            check("S5 第一段有段放行、出處不在名單 → 不擋(內容核對也略過)", pr is None, repr(pr))
            def drop(segs):
                a = _sit_ans(segs, _KSP_MAIN12, {"applies": False})
                a["segments"][0]["rows"] = {}
                return a
            pr, _s, _c = _ksp_verdict(root, sha, drop, waive_first=True)
            check("S5 段放行的段缺一列答案 → 照擋", isinstance(pr, str) and "缺列 D-1" in pr, repr(pr))
            pr, _s, _c = _ksp_verdict(root, sha, _ksp_d1(spec=_KSP_S3, quote="太短"), waive_first=True)
            check("S5 段放行的段出處形狀不合 → 照擋", isinstance(pr, str) and "quote" in pr, repr(pr))
            root3, sha3 = _ksp_repo({})
            roots.append(root3)
            pr, _s, cache = _ksp_verdict(root3, sha3, _ksp_d1(spec="", quote=""), waive_first=True)
            check("S5 沒有圖譜的專案、答適用的列都在放行段 → 不算名單、不擋", pr is None and "spec_names" not in cache, repr(pr) + str(list(cache)))
    finally:
        for r in roots:
            _ksp_sh.rmtree(r, ignore_errors=True)


def t_kt_sit_spec_names_fail_closed():
    """[情境題答案要引規格出處 S6] 對應計劃名單算不出來一律擋,訊息講「算不出對應計劃」與原因:①被推版本的樹沒有圖譜目錄(預期值表 S6 列);
    ②git 讀不出圖譜內容(_drift_tree_env 回 None);③算名單時丟例外。合出處形狀的答案也一樣擋(名單算不出就核不了)。
    對照:沒有答適用的列 → 不算名單、不擋;同一次核對名單只算一次(cache)。
    判準來源:計劃〈用詞〉對應計劃名單「失敗一律擋」;應抓到的錯:名單算不出當空名單(會變成只擋沒出處的)、例外被當放行、每列重算。"""
    m = _load_lumos_inproc()
    roots = []
    try:
        with _ksp_since("2026-11-13"):
            root, sha = _ksp_repo({})
            roots.append(root)
            pr, _s, _c = _ksp_verdict(root, sha, _ksp_d1(spec=_KSP_S3, quote=_KSP_Q3))
            check("S6 ①樹裡沒有圖譜目錄 → 擋,講算不出對應計劃與原因", isinstance(pr, str) and "算不出對應計劃" in pr and "沒有圖譜目錄" in pr, repr(pr))
            pr, _s, _c = _ksp_verdict(root, sha, lambda segs: _sit_ans(segs, {"applies": False}, {"applies": False}))
            check("S6 ★對照★ 沒有答適用的列 → 不算名單、不擋", pr is None, repr(pr))
            root2, sha2 = _ksp_repo()
            roots.append(root2)
            pr, _s, _c = _ksp_verdict(root2, sha2, _ksp_d1(spec=_KSP_S3, quote=_KSP_Q3), patch={"_drift_tree_env": lambda *a, **k: None})
            check("S6 ②讀不出圖譜內容 → 擋", isinstance(pr, str) and "算不出對應計劃" in pr and "讀不出" in pr, repr(pr))
            def boom(*_a, **_k):
                raise RuntimeError("壞了")
            pr, _s, _c = _ksp_verdict(root2, sha2, _ksp_d1(spec=_KSP_S3, quote=_KSP_Q3), patch={"_spec_gate_push_candidates": boom})
            check("S6 ③算名單丟例外 → 擋、帶例外種類", isinstance(pr, str) and "算不出對應計劃" in pr and "RuntimeError" in pr, repr(pr))
            calls = []
            orig = m._kt_sit_spec_names_calc
            def spy(*a, **k):
                calls.append(1)
                return orig(*a, **k)
            pr, _s, _c = _ksp_verdict(root2, sha2, lambda segs: _sit_ans(segs, {**_KSP_MAIN12, "spec": _KSP_S3, "quote": _KSP_Q3},
                                                                        {"applies": True, "variant": "main", "evidence": "app/Screen.kt:19",
                                                                         "spec": _KSP_S3, "quote": _KSP_Q3}),
                                      patch={"_kt_sit_spec_names_calc": spy})
            check("S6 ★對照★ 兩列都引出處 → 名單一次核對只算一次、兩列都過", pr is None and len(calls) == 1, f"{pr!r} calls={len(calls)}")
    finally:
        for r in roots:
            _ksp_sh.rmtree(r, ignore_errors=True)


def t_kt_sit_spec_names_from_tree():
    """[情境題答案要引規格出處 S7] 對應計劃名單照被推版本的樹算,不看工作目錄:
    ①工作目錄的搜尋計劃正文多一條未提交的 [[Systems/搜尋]] 連結、被推版本沒有(lands_in 指別處)→ 名單不含搜尋計劃;
    ②被推版本的家節點 about_code 是別支檔、工作目錄改成 app/Screen.kt(沒提交)→ 先用磁碟圖譜算過一次家對照表(行程內快取)之後,
    記憶體圖譜照樣用自己的家 → 名單不含搜尋計劃。對照:同樣的工作目錄拿磁碟圖譜餵規格閘推送前那支,兩案都會含搜尋計劃(證明情境真的分得出兩邊)。
    判準來源:計劃〈用詞〉對應計劃名單「名單只認被推版本」與 _impact_home_map 快取鍵那句;應抓到的錯:讀計劃正文開磁碟檔、家對照表快取不分版本。"""
    m = _load_lumos_inproc()
    roots = []
    try:
        # ①
        root, sha = _ksp_repo(_ksp_vault(land="Systems/其他"))
        roots.append(root)
        p = root / _KSP_V / "Projects/搜尋_計劃.md"
        p.write_text(p.read_text(encoding="utf-8").replace("# 搜尋_計劃\n", "# 搜尋_計劃\n\n落點見 [[Systems/搜尋]]。\n"), encoding="utf-8")
        names, err = m._kt_sit_spec_names_calc(str(root), "HEAD~1..HEAD", sha)
        check("S7 ①被推版本沒有那條連結 → 名單不含搜尋計劃", err is None and "Projects/搜尋_計劃" not in (names or {}), f"{err} {names}")
        disk = m._spec_gate_push_candidates(m.Env(root / _KSP_V), root, _KSP_V, ["app/Screen.kt"])
        check("S7 ①★對照★ 拿工作目錄的圖譜算 → 含搜尋計劃", "Projects/搜尋_計劃.md" in disk, str(disk))
        # ②
        root2, sha2 = _ksp_repo(_ksp_vault(code="app/Other.kt"))
        roots.append(root2)
        h = root2 / _KSP_V / "Systems/搜尋.md"
        h.write_text(h.read_text(encoding="utf-8").replace("app/Other.kt", "app/Screen.kt"), encoding="utf-8")
        disk = m._spec_gate_push_candidates(m.Env(root2 / _KSP_V), root2, _KSP_V, ["app/Screen.kt"])
        check("S7 ②★對照★ 工作目錄的家對照表(先算、進快取)→ 含搜尋計劃", "Projects/搜尋_計劃.md" in disk, str(disk))
        names, err = m._kt_sit_spec_names_calc(str(root2), "HEAD~1..HEAD", sha2)
        check("S7 ②被推版本的家不管 app/Screen.kt → 名單不含搜尋計劃(家對照表不拿工作目錄那份)",
              err is None and "Projects/搜尋_計劃" not in (names or {}), f"{err} {names}")
        # 規格閘推送前那支:磁碟圖譜時 env_text 與直接讀檔相同(行為不變)
        root3, sha3 = _ksp_repo()
        roots.append(root3)
        names, err = m._kt_sit_spec_names_calc(str(root3), "HEAD~1..HEAD", sha3)
        check("S7 ★對照★ 被推版本本來就連到家 → 名單含搜尋計劃、條款只收〈驗收條款〉節的 S1/S2/S3/S5",
              err is None and sorted((names or {}).get("Projects/搜尋_計劃", {})) == ["S1", "S2", "S3", "S5"], f"{err} {names}")
    finally:
        for r in roots:
            _ksp_sh.rmtree(r, ignore_errors=True)


def t_kt_sit_spec_since():
    """[情境題答案要引規格出處 S18] 新舊制依作者表態事件寫的日期判(written_at 的日期部分,缺就取 ts,兩個都沒有當新制),生效日可用
    LUMOS_KT_SIT_SPEC_SINCE 覆寫:同一份「答適用、沒有 spec 欄」的答案,寫於生效日前 → 不擋;寫於當天或之後 → 擋。
    另走一次整條路(code-loop dispositions 寫帳 → code-loop check 從帳讀回 written_at):生效日改到今天之後 → 放行;改到很早 → 擋。
    判準來源:計劃〈用詞〉生效日與預期值表 S18 列;應抓到的錯:拿今天判而不是拿表態日期、帳讀回時丟掉 written_at、ts 後備沒接、缺日期當舊制。"""
    import json as _j
    root, sha = _ksp_repo()
    cat = _sit_catalog()
    try:
        ans = _ksp_d1()   # 適用、沒有 spec/quote 兩個鍵
        with _ksp_since("2026-06-01"):
            for label, rec, blocked in (("written_at 早於生效日", {"written_at": "2026-01-05T10:00:00+08:00", "ts": "2026-07-01T00:00:00+08:00"}, False),
                                        ("written_at 正好是生效日", {"written_at": "2026-06-01T00:00:01+08:00"}, True),
                                        ("written_at 晚於生效日", {"written_at": "2026-07-01T10:00:00+08:00"}, True),
                                        ("沒有 written_at、ts 早於生效日", {"ts": "2026-01-05T10:00:00+08:00"}, False),
                                        ("沒有 written_at、ts 晚於生效日", {"ts": "2026-07-01T10:00:00+08:00"}, True),
                                        ("兩個都沒有 → 當新制", {}, True),
                                        # 代碼審 r1 c3:written_at 寫了但讀不懂 → 當新制(不退去看 ts、不無聲退回舊制)
                                        ("written_at 讀不懂、ts 早於生效日 → 當新制", {"written_at": "garbage-day", "ts": "2026-01-05T10:00:00+08:00"}, True)):
                pr, _s, _c = _ksp_verdict(root, sha, ans, rec=rec)
                ok = (isinstance(pr, str) and "沒有出處" in pr) if blocked else pr is None
                check(f"S18 {label} → {'擋' if blocked else '照舊制不擋'}", ok, repr(pr))
        m = _load_lumos_inproc()
        got = m._codeloop_disp_from_event({"head_sha": "a" * 40, "ts": "t", "written_at": "2026-01-05T10:00:00+08:00"})
        check("S18 治理帳事件轉表態紀錄時帶 written_at", got.get("written_at") == "2026-01-05T10:00:00+08:00", str(got))
        # 整條路:舊制收件寫帳(沒有兩欄)→ check 照帳上 written_at 判
        with _ksp_since("9999-12-31"):
            t = _sit_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--dispositions-template", "--repo", str(root)], cat)
            doc = _sit_fill_others(_j.loads(t.stdout))
            segs = [{"seg": s["seg"], "rows": list(s["rows"])} for s in doc["kt-situation"]["segments"]]
            sit = _sit_ans(segs, _KSP_MAIN12, {"applies": False})
            doc["kt-situation"] = sit
            f = root / "disp.json"
            f.write_text(_j.dumps(doc, ensure_ascii=False), encoding="utf-8")
            w = _sit_run(["code-loop", "dispositions", str(f), "--repo", str(root)], cat)
            _sit_bj_agree(root, cat, sit)
        check("S18 ★前置★ 表態寫進帳", w.returncode == 0, w.stderr[-300:])
        def run_check():
            c = _sit_run(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "feat/sit", "--json", "--repo", str(root)], cat)
            return c.returncode, c.stdout + c.stderr
        with _ksp_since("2999-01-01"):
            rc, out = run_check()
        check("S18 整條路:表態寫於生效日前 → check 放行", rc == 0 and "沒有出處" not in out, out[-600:])
        with _ksp_since("2000-01-01"):
            rc, out = run_check()
        check("S18 整條路:表態寫於生效日後 → check 擋、講沒有出處", rc != 0 and "沒有出處" in out, out[-600:])
    finally:
        _ksp_sh.rmtree(root, ignore_errors=True)
        _ksp_sh.rmtree(cat.parent, ignore_errors=True)


# ── 情境題引出處:盲判看規格(Projects/情境題答案要引規格出處與回寫循環_計劃 範圍 6、S14 到 S17、範圍 9 三支)──────────────
# 沿用上面 _ksp_* 的圖譜與情境檔:第一段候選 D-1、第二段候選 D-3;搜尋計劃〈驗收條款〉節有 S1、S2、S3、S5(S4 在節外)。
_KBS_S3_BODY = "當使用者連續輸入,搜尋結果 應 只顯示最後一次查詢的結果"          # S3 的出處本文(剝掉 [S3] 與 [test:])
_KBS_S5_BODY = "當使用者連續輸入,搜尋結果 應 用 `flatMapLatest` 只顯示最後一次查詢的結果"
_KBS_S5 = "Projects/搜尋_計劃#S5"


def _kbs_v(applies, followed=None, spec=None):
    """一票盲判:applies/followed/reason,spec 給了才帶。"""
    return {"applies": applies, **({"followed": followed} if applies else {}), "reason": "看段材料判的", **({"spec": spec} if spec is not None else {})}


def _kbs_ledger(first=None, arbiter=None):
    """回 bj_fn(segs) → 盲判帳全文:first/arbiter={段序號: {列: 票}};第一盲判沒給的格補「不適用」(第二段 D-3 同作者)。"""
    import json as _j
    def fn(segs):
        out = []
        for role, votes in (("first", first), ("arbiter", arbiter)):
            if votes is None and role == "arbiter":
                continue
            bj = {}
            for i, sg in enumerate(segs):
                rows = dict((votes or {}).get(i) or {})
                if role == "first":
                    for rid in sg["rows"]:
                        rows.setdefault(rid, _kbs_v(False))
                if rows:
                    bj[sg["seg"]] = {"file": sg["file"], "rows": rows}
            out.append(_j.dumps({"gate": "code-loop", "kind": "blind-judge", "branch": "feat/sit", "head_sha": "a" * 40, "role": role,
                                 "blind_judge": bj}, ensure_ascii=False))
        return ("\n".join(out) + "\n").encode("utf-8")
    return fn


def _kbs_disp(root, cat, d1, d3=None, question="x"):
    """在 _ksp 的 repo 寫一份作者表態(第一段 D-1=d1、第二段 D-3=d3)→ 段身分 [段一, 段二]。"""
    import json as _j
    t = _sit_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--dispositions-template", "--repo", str(root)], cat)
    doc = _sit_fill_others(_j.loads(t.stdout))
    segs = [s["seg"] for s in doc["kt-situation"]["segments"]]
    doc["kt-situation"] = {"status": "satisfied", "question": question,
                           "segments": [{"seg": segs[0], "rows": {"D-1": d1}}, {"seg": segs[1], "rows": {"D-3": d3 or {"applies": False}}}]}
    f = root / "disp.json"
    f.write_text(_j.dumps(doc, ensure_ascii=False), encoding="utf-8")
    w = _sit_run(["code-loop", "dispositions", str(f), "--repo", str(root)], cat)
    assert w.returncode == 0, w.stderr[-400:]
    return segs


def _kbs_template(root, cat, *extra):
    import json as _j
    t = _bj_run(root, cat, "--template", *extra)
    return (_j.loads(t.stdout) if t.stdout.strip().startswith("{") else {}), t


def t_kt_bj_spec_material():
    """[情境題答案要引規格出處 S14] 新制的盲判材料頂層放一次 specs:對應計劃〈驗收條款〉節每條的出處本文(搜尋計劃 S1、S2、S3、S5,
    節外的 S4 不放、不在名單的結帳計劃不放);不放作者答案(spec/quote 欄、作者引的那條出處、作者的獨特字串)、預期值表內容、
    治理帳的人裁紀錄;作答格式每列多 spec、指示多一句依 specs 填出處。對照:舊制(作者表態寫於生效日前)材料沒有 specs、作答格式沒有 spec。
    判準來源:計劃〈範圍〉6 材料、預期值表 S14 列;應抓到的錯:specs 漏放或放錯層、夾帶作者答案或預期值表、舊制也塞 specs。"""
    import json as _j
    cat = _sit_catalog()
    uniq = "UNIQ-作者答案-c41e"
    tbl = "\n## 預期值表\n\n| 條款 | 輸入 | 預期 | 來源 |\n|---|---|---|---|\n| S3 | UNIQ-預期值輸入-9b | UNIQ-預期值預期-9b | 面試題 |\n"
    root, _sha = _ksp_repo(_ksp_vault(extra=tbl))
    try:
        with _ksp_since("2000-01-01"):
            _kbs_disp(root, cat, {**_KSP_MAIN12, "spec": _KSP_S3, "quote": _KSP_Q3}, question=uniq)
            led = root / "docs" / ".governance-log.jsonl"
            with open(led, "a", encoding="utf-8") as fh:
                fh.write(_j.dumps({"ts": "2026-11-13T00:00:00+08:00", "gate": "situation-rule", "kind": "situation-rule",
                                   "clause": "UNIQ-人裁紀錄-77", "head_sha": "b" * 40}, ensure_ascii=False) + "\n")
            doc, t = _kbs_template(root, cat)
            specs = doc.get("specs")
            check("S14 材料頂層有 specs:搜尋計劃 S1、S2、S3、S5 與各自的出處本文(節外 S4、結帳計劃不放)",
                  isinstance(specs, dict) and list(specs) == ["Projects/搜尋_計劃"] and sorted(specs["Projects/搜尋_計劃"]) == ["S1", "S2", "S3", "S5"]
                  and specs["Projects/搜尋_計劃"]["S3"] == _KBS_S3_BODY and specs["Projects/搜尋_計劃"]["S5"] == _KBS_S5_BODY, str(specs)[:500] + t.stderr[-300:])
            check("S14 specs 只在頂層一份(段裡不重複帶)", all("specs" not in s for s in doc.get("segments") or []) and t.stdout.count('"specs"') == 1, t.stdout[:300])
            check("S14 不含作者答案:沒有 quote 欄、沒有作者引的 Projects/搜尋_計劃#S3、沒有作者的獨特字串、沒有 variant/evidence",
                  '"quote"' not in t.stdout and _KSP_S3 not in t.stdout and uniq not in t.stdout and "variant" not in t.stdout
                  and "app/Screen.kt:12" not in t.stdout, t.stdout[:400])
            check("S14 不含預期值表內容與治理帳的人裁紀錄", "UNIQ-預期值" not in t.stdout and "UNIQ-人裁紀錄" not in t.stdout, t.stdout[:300])
            rows_fmt = ((doc.get("answer_format") or {}).get("segments") or [{}])[0].get("rows", {}).get("D-<n>", {})
            check("S14 作答格式每列多 spec、不收引句", "spec" in rows_fmt and "quote" not in rows_fmt, str(rows_fmt))
            check("S14 指示多一句:判適用的列依 specs 填出處、引不到留空、不要用常識補需求",
                  "specs" in doc.get("instructions", "") and "留空" in doc.get("instructions", "") and "常識" in doc.get("instructions", ""), doc.get("instructions", "")[-200:])
        with _ksp_since("9999-12-31"):
            doc, t = _kbs_template(root, cat)
            rows_fmt = ((doc.get("answer_format") or {}).get("segments") or [{}])[0].get("rows", {}).get("D-<n>", {})
            check("S14 ★對照★ 作者表態寫於生效日前(舊制)→ 材料沒有 specs、作答格式沒有 spec", t.returncode == 0 and "specs" not in doc and "spec" not in rows_fmt,
                  str(list(doc)) + t.stderr[-300:])
    finally:
        _ksp_sh.rmtree(root, ignore_errors=True)
        _ksp_sh.rmtree(cat.parent, ignore_errors=True)


def t_kt_bj_spec_shortcut_blocks():
    """[情境題答案要引規格出處 S15] 捷徑擋:作者答 D-1 不適用,第一盲判或仲裁判適用並填了存在的出處 → 推送前擋,印那條條款原文、
    講兩條出口(依那條判適用並引它重答、段放行)。①第一盲判引 S3(仲裁同作者、票面已解決)→ 擋、印 S3 原文;②第一盲判判適用沒出處、
    仲裁判適用引 S3(票面是兩位盲判一致判照做、原本不擋)→ 擋;③作者全答不適用、名單算不出(沒有圖譜)→ 擋、講算不出對應計劃。
    對照:盲判沒填出處、出處不在名單(結帳計劃)、條款不存在(S9)、這段有段放行、作者表態寫於生效日前 → 都不擋。
    判準來源:計劃〈範圍〉6 捷徑擋與預期值表 S15 列;應抓到的錯:只看第一盲判、不驗出處存在就擋、段放行沒蓋過、舊制也擋、名單算不出當放行。"""
    roots = []
    try:
        with _ksp_since("2026-11-13"):
            root, sha = _ksp_repo()
            roots.append(root)
            def na(segs):
                return _sit_ans(segs, {"applies": False}, {"applies": False})
            arb_na = {0: {"D-1": _kbs_v(False)}}
            pr, segs, _c = _ksp_verdict(root, sha, na, bj_fn=_kbs_ledger({0: {"D-1": _kbs_v(True, True, _KSP_S3)}}, arb_na))
            check("S15 ①第一盲判判適用引 S3、作者答不適用(仲裁同作者)→ 擋、印 S3 原文", isinstance(pr, str) and _KSP_S3 in pr and _KBS_S3_BODY in pr
                  and "D-1" in pr, repr(pr))
            check("S15 ①擋下訊息講兩條出口:依那條重答並引它、段放行", isinstance(pr, str) and "重答" in pr and "lint-waive kt-situation:" + segs[0]["seg"] in pr, repr(pr))
            pr, _s, _c = _ksp_verdict(root, sha, na, bj_fn=_kbs_ledger({0: {"D-1": _kbs_v(True, True)}}, {0: {"D-1": _kbs_v(True, True, _KSP_S3)}}))
            check("S15 ②仲裁判適用引 S3(第一盲判沒出處)→ 擋", isinstance(pr, str) and _KBS_S3_BODY in pr, repr(pr))
            for label, first, arb in (("盲判判適用沒填出處(仲裁同作者)", {0: {"D-1": _kbs_v(True, True)}}, arb_na),
                                      ("出處是不在名單的結帳計劃", {0: {"D-1": _kbs_v(True, True, "Projects/結帳_計劃#S1")}}, arb_na),
                                      ("出處條款不存在(S9)", {0: {"D-1": _kbs_v(True, True, "Projects/搜尋_計劃#S9")}}, arb_na),
                                      ("出處是節外的 S4", {0: {"D-1": _kbs_v(True, True, "Projects/搜尋_計劃#S4")}}, arb_na)):
                pr, _s, _c = _ksp_verdict(root, sha, na, bj_fn=_kbs_ledger(first, arb))
                check(f"S15 ★對照★ {label} → 不擋", pr is None, repr(pr))
            pr, _s, cache = _ksp_verdict(root, sha, na, bj_fn=_kbs_ledger({0: {"D-1": _kbs_v(True, True, _KSP_S3)}}, arb_na), waive_first=True)
            check("S15 ★對照★ 這段有段放行 → 不擋、也不為它算名單", pr is None and "spec_names" not in cache, repr(pr) + str(list(cache)))
            d3_app = {"applies": True, "variant": "main", "evidence": "app/Screen.kt:19", "spec": _KSP_S3, "quote": _KSP_Q3}
            pr, _s, cache = _ksp_verdict(root, sha, lambda segs: _sit_ans(segs, {"applies": False}, d3_app),
                                         bj_fn=_kbs_ledger({0: {"D-1": _kbs_v(True, True, _KSP_S3)}, 1: {"D-3": _kbs_v(True, True, _KSP_S3)}}, arb_na),
                                         waive_first=True)
            check("S15 ★對照★ 這段有段放行、名單因別段已算出來 → 這段照樣不擋", pr is None and "spec_names" in cache, repr(pr) + str(list(cache)))
            (root / ".lumos" / "lint-waivers.json").unlink()   # 段放行檔留在 repo 裡會蓋掉後面的案例
            pr, _s, _c = _ksp_verdict(root, sha, na, bj_fn=_kbs_ledger({0: {"D-1": _kbs_v(True, True, _KSP_S3)}}, arb_na),
                                      rec={"written_at": "2026-11-12T23:59:00+08:00"})
            check("S15 ★對照★ 作者表態寫於生效日前(舊制)→ 不擋", pr is None, repr(pr))
            root2, sha2 = _ksp_repo({})
            roots.append(root2)
            pr, _s, _c = _ksp_verdict(root2, sha2, na, bj_fn=_kbs_ledger({0: {"D-1": _kbs_v(True, True, _KSP_S3)}}, arb_na))
            check("S15 ③作者全答不適用、盲判引了出處、名單算不出(沒有圖譜)→ 擋、講算不出對應計劃", isinstance(pr, str) and "算不出對應計劃" in pr, repr(pr))
            pr, _s, cache = _ksp_verdict(root2, sha2, na, bj_fn=_kbs_ledger({0: {"D-1": _kbs_v(True, True)}}, arb_na))
            check("S15 ③★對照★ 名單算不出但盲判沒填出處 → 不算名單、不擋", pr is None and "spec_names" not in cache, repr(pr) + str(list(cache)))
    finally:
        for r in roots:
            _ksp_sh.rmtree(r, ignore_errors=True)


def t_kt_bj_spec_differ_reminds():
    """[情境題答案要引規格出處 S16] 作者與判適用的盲判都填了出處但不同 → 只提醒一行(附兩條原文)、記進提醒帳,不擋、不要求仲裁:
    ①作者引 S3、第一盲判判適用照做引 S5 → 不擋、cache 提醒一筆 verdict=spec-differ、印出來的那行帶 S3 與 S5 原文;記帳一筆 warned、
    verdict=spec-differ,同一版本重記不加;②仲裁判適用引 S5(作者引 S3、第一盲判不適用)→ 也提醒。
    對照:盲判引同一條(寫法帶 .md)、盲判沒填出處、這段有段放行 → 不提醒。
    判準來源:計劃〈範圍〉6 出處不同只提醒與預期值表 S16 列;應抓到的錯:出處不同就擋、要求仲裁、寫法不同當成不同條、沒記帳。"""
    import json as _j
    m = _load_lumos_inproc()
    root, sha = _ksp_repo()
    try:
        with _ksp_since("2026-11-13"):
            app = _ksp_d1(spec=_KSP_S3, quote=_KSP_Q3)
            pr, _s, cache = _ksp_verdict(root, sha, app, bj_fn=_kbs_ledger({0: {"D-1": _kbs_v(True, True, _KBS_S5)}}))
            rem = [r for r in cache.get("reminders") or [] if r.get("verdict") == "spec-differ"]
            check("S16 ①出處不同 → 不擋、提醒一筆 spec-differ", pr is None and len(rem) == 1 and rem[0]["row"] == "D-1", repr(pr) + str(cache.get("reminders")))
            lines = m._kt_sit_reminder_lines(cache.get("reminders") or [])
            ln = next((x for x in lines if "出處不同" in x), "")
            check("S16 ①提醒那一行附兩條原文(作者 S3、盲判 S5)、講不擋", _KBS_S3_BODY in ln and _KBS_S5_BODY in ln and "不擋" in ln, str(lines))
            n = m._kt_sit_reminder_log(str(root), sha, cache.get("reminders") or [])
            evs = [e for e in _sit_gov_events(root) if e.get("kind") == "warned" and e.get("verdict") == "spec-differ"]
            check("S16 ①記進提醒帳一筆 warned、verdict=spec-differ", n == 1 and len(evs) == 1 and evs[0].get("row") == "D-1", f"n={n} {evs}")
            m._kt_sit_reminder_log(str(root), sha, cache.get("reminders") or [])
            check("S16 ①同一版本重記不加", len([e for e in _sit_gov_events(root) if e.get("verdict") == "spec-differ"]) == 1, "")
            _conf, mj = m._gov_situation_confirm([("s", "D-1", "spec-differ"), ("s", "D-1", "majority-against-author")], {}, {}, {})
            check("S16 ①統計:出處不同提醒不混進多數決提醒的則數", mj == {"D-1": {"majority-against-author": 1}}, str(mj))
            pr, _s, cache = _ksp_verdict(root, sha, app, bj_fn=_kbs_ledger({0: {"D-1": _kbs_v(False)}}, {0: {"D-1": _kbs_v(True, True, _KBS_S5)}}))
            rem = [r for r in cache.get("reminders") or [] if r.get("verdict") == "spec-differ"]
            check("S16 ②仲裁判適用引 S5、作者引 S3 → 不擋、提醒", pr is None and len(rem) == 1, repr(pr) + str(cache.get("reminders")))
            for label, first, kw in (("盲判引同一條(寫法帶 .md)", {0: {"D-1": _kbs_v(True, True, "Projects/搜尋_計劃.md#S3")}}, {}),
                                     ("盲判沒填出處", {0: {"D-1": _kbs_v(True, True)}}, {}),
                                     ("這段有段放行", {0: {"D-1": _kbs_v(True, True, _KBS_S5)}}, {"waive_first": True})):
                pr, _s, cache = _ksp_verdict(root, sha, app, bj_fn=_kbs_ledger(first), **kw)
                rem = [r for r in cache.get("reminders") or [] if r.get("verdict") == "spec-differ"]
                check(f"S16 ★對照★ {label} → 不擋、不提醒", pr is None and not rem, repr(pr) + _j.dumps(cache.get("reminders"), ensure_ascii=False)[:300])
    finally:
        _ksp_sh.rmtree(root, ignore_errors=True)


def t_kt_bj_spec_roundtrip():
    """[情境題答案要引規格出處 S17] 盲判作答每列帶 spec:①不在材料 specs 裡的出處(結帳計劃、S9、節外 S4)、寫法不合、不是字串 → 整份拒收 rc2、帳不寫;
    ②合格的(D-1 引 S3、D-3 不適用 spec 空)→ 寫進帳,事件帶 spec;從帳折回的格子保留 spec;code-loop check 不報缺第一盲判、放行;
    ③讀帳驗票:spec 是字串就收,不是字串整筆不算。對照:舊制(作者表態寫於生效日前)填了出處 → 拒收,沒填照舊收。
    判準來源:計劃〈範圍〉6 作答(白名單、驗票、驗事件、折帳四處一起加)與預期值表 S17 列;應抓到的錯:四處漏一處(帶新欄的帳讀回整筆被丟、報缺第一盲判)、不驗出處存在。"""
    m = _load_lumos_inproc()
    cat = _sit_catalog()
    roots = []
    try:
        with _ksp_since("2000-01-01"):
            root, sha = _ksp_repo()
            roots.append(root)
            segs = _kbs_disp(root, cat, {**_KSP_MAIN12, "spec": _KSP_S3, "quote": _KSP_Q3})
            def doc(spec1, spec3=""):
                return {"segments": [{"seg": segs[0], "rows": {"D-1": _kbs_v(True, True, spec1)}}, {"seg": segs[1], "rows": {"D-3": _kbs_v(False, spec=spec3)}}]}
            for label, d in (("不在對應名單的結帳計劃", doc("Projects/結帳_計劃#S1")), ("條款不存在 S9", doc("Projects/搜尋_計劃#S9")),
                             ("節外的 S4", doc("Projects/搜尋_計劃#S4")), ("寫法不合(S03)", doc("Projects/搜尋_計劃#S03")), ("不是字串", doc(3))):
                w = _bj_write(root, cat, d)
                check(f"S17 ①出處{label} → 整份拒收 rc2、帳不寫", w.returncode == 2 and not _bj_events(root) and "spec" in w.stderr, w.stderr[-300:])
            w = _bj_write(root, cat, doc(_KSP_S3))
            ev = (_bj_events(root) or [{}])[0]
            check("S17 ②合格 → 寫入 rc0、事件帶 spec", w.returncode == 0 and ((ev.get("blind_judge") or {}).get(segs[0], {}).get("rows", {}).get("D-1", {}).get("spec")) == _KSP_S3,
                  w.stderr[-300:] + str(ev)[:300])
            cells = m._kt_bj_read(root, "feat/sit")
            check("S17 ②從帳折回的格子保留 spec(第一段 D-1 是 S3、第二段 D-3 是空字串)",
                  (cells.get(segs[0]) or {}).get("D-1", {}).get("first", {}).get("spec") == _KSP_S3
                  and (cells.get(segs[1]) or {}).get("D-3", {}).get("first", {}).get("spec") == "", str(cells)[:400])
            c = _sit_run(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "feat/sit", "--json", "--repo", str(root)], cat)
            out = c.stdout + c.stderr
            check("S17 ②code-loop check 讀回後不報缺第一盲判、放行", c.returncode == 0 and "缺第一盲判" not in out, out[-600:])
            check("S17 ③讀帳驗票:spec 是字串 → 收;不是字串 → 整筆不算",
                  m._kt_bj_event_ok({"role": "first", "blind_judge": {"s": {"rows": {"D-1": _kbs_v(True, True, _KSP_S3)}}}})
                  and not m._kt_bj_event_ok({"role": "first", "blind_judge": {"s": {"rows": {"D-1": _kbs_v(True, True, 3)}}}}), "")
        with _ksp_since("9999-12-31"):
            root2, _sha2 = _ksp_repo()
            roots.append(root2)
            segs2 = _kbs_disp(root2, cat, _KSP_MAIN12)
            w = _bj_write(root2, cat, {"segments": [{"seg": segs2[0], "rows": {"D-1": _kbs_v(True, True, _KSP_S3)}}]})
            check("S17 ★對照★ 舊制填了出處 → 拒收 rc2、帳不寫", w.returncode == 2 and not _bj_events(root2), w.stderr[-300:])
            w = _bj_write(root2, cat, {"segments": [{"seg": segs2[0], "rows": {"D-1": _kbs_v(True, True)}}]})
            check("S17 ★對照★ 舊制沒填出處 → 照舊收", w.returncode == 0 and len(_bj_events(root2)) == 1, w.stderr[-300:])
    finally:
        for r in roots:
            _ksp_sh.rmtree(r, ignore_errors=True)
        _ksp_sh.rmtree(cat.parent, ignore_errors=True)


def t_kt_bj_spec_both_blind_na():
    """[情境題答案要引規格出處 範圍 9:兩位盲判都判不適用] 天花板 5:兩位盲判都判不適用時捷徑擋與出處不同提醒都不觸發——
    ①作者答 D-1 不適用、第一盲判也不適用(就算在不適用的列填了 S3)→ 不擋、沒有出處提醒;②作者答適用引 S3、第一盲判與仲裁都判不適用
    (其中一位填了 S5)→ 不擋(票面照舊:兩位盲判一致判不適用只記 blind_agree)、沒有出處提醒。
    判準來源:計劃〈範圍〉6(捷徑擋與提醒都只看判適用的盲判)、〈天花板〉5;應抓到的錯:不看 applies 就拿盲判的 spec 去擋或提醒。"""
    root, sha = _ksp_repo()
    try:
        with _ksp_since("2026-11-13"):
            pr, _s, cache = _ksp_verdict(root, sha, lambda segs: _sit_ans(segs, {"applies": False}, {"applies": False}),
                                         bj_fn=_kbs_ledger({0: {"D-1": _kbs_v(False, spec=_KSP_S3)}}))
            check("範圍9 ①作者與第一盲判都判不適用(盲判在不適用列填了出處)→ 不擋、沒有出處提醒、不為它算名單",
                  pr is None and not [r for r in cache.get("reminders") or [] if r.get("verdict") == "spec-differ"] and "spec_names" not in cache,
                  repr(pr) + str(cache.get("reminders")) + str(list(cache)))
            pr, _s, cache = _ksp_verdict(root, sha, _ksp_d1(spec=_KSP_S3, quote=_KSP_Q3),
                                         bj_fn=_kbs_ledger({0: {"D-1": _kbs_v(False, spec=_KBS_S5)}}, {0: {"D-1": _kbs_v(False)}}))
            check("範圍9 ②兩位盲判都判不適用(作者引 S3、一位盲判填了 S5)→ 不擋、沒有出處提醒、記 blind_agree",
                  pr is None and not [r for r in cache.get("reminders") or [] if r.get("verdict") == "spec-differ"] and cache.get("blind_agree") == 1,
                  repr(pr) + str(cache.get("reminders")) + str(cache.get("blind_agree")))
        # 直接核 _kt_bj_check(名單已給):判不適用的盲判票就算帶了出處,捷徑擋與出處不同都不看它
        m = _load_lumos_inproc()
        names = {"plans": {"Projects/搜尋_計劃": {"S3": _KBS_S3_BODY, "S5": _KBS_S5_BODY}}, "err": None}
        sg = [_bj_seg("s1", ["D-1"])]
        cells = {"s1": {"D-1": {"first": _kbs_v(False, spec=_KBS_S5), "arbiter": _kbs_v(False, spec=_KBS_S5)}}}
        for label, ans in (("作者答不適用", {"applies": False}), ("作者答適用引 S3", {"applies": True, "variant": "main", "evidence": "app/A.kt:3", "spec": _KSP_S3})):
            _p, notes = m._kt_bj_check(sg, {"status": "satisfied", "segments": [{"seg": "s1", "rows": {"D-1": ans}}]}, cells, specs=names)
            check(f"範圍9 ③直接核:{label}、兩位盲判判不適用但都填了 S5 → 沒有捷徑擋、沒有出處提醒",
                  not notes["spec_block"] and not notes["spec_differ"], str(notes["spec_block"]) + str(notes["spec_differ"]))
    finally:
        _ksp_sh.rmtree(root, ignore_errors=True)


def t_kt_bj_spec_parts_each_carry():
    """[情境題答案要引規格出處 範圍 9:分份材料各帶 specs] 35 段分兩份,--part 1 與 --part 2 的材料頂層都帶同一份 specs(搜尋計劃的條款);
    第 2 份段裡的檔的家連到的計劃也在(specs 依整個推送範圍算、不依這一份的段)。
    判準來源:計劃〈範圍〉6「分份(--part)時每份都帶這份 specs」;應抓到的錯:只有第 1 份帶、或依各份的段各算一份(兩份不同、寫入時驗不一致)。"""
    cat = _sit_catalog()
    many = "".join("    suspend fun f%d() = coroutineScope { %d }\n" % (i, i) for i in range(35))
    base = dict(_ksp_vault(code="app/B.kt"))
    base["app/B.kt"] = "package app\n\nclass B {\n}\n"
    root = _sit_repo(base, {"app/B.kt": "package app\n\nclass B {\n" + many + "}\n"})
    try:
        with _ksp_since("2000-01-01"):
            d1, t1 = _kbs_template(root, cat)
            d2, t2 = _kbs_template(root, cat, "--part", "2")
            want = {"Projects/搜尋_計劃": ["S1", "S2", "S3", "S5"]}
            got1 = {k: sorted(v) for k, v in (d1.get("specs") or {}).items()}
            check("範圍9 ★前置★ 分兩份(30 段+5 段)", d1.get("parts") == 2 and len(d1.get("segments") or []) == 30 and len(d2.get("segments") or []) == 5,
                  t1.stderr[-300:] + t2.stderr[-300:])
            check("範圍9 第 1 份頂層帶 specs(搜尋計劃 S1、S2、S3、S5)", got1 == want, str(got1) + t1.stderr[-300:])
            check("範圍9 第 2 份頂層也帶、跟第 1 份同一份", d2.get("specs") == d1.get("specs") and d2.get("specs"), str(d2.get("specs"))[:300])
    finally:
        _ksp_sh.rmtree(root, ignore_errors=True)
        _ksp_sh.rmtree(cat.parent, ignore_errors=True)


def _kbs_big_plan(land):
    """條款合計超過 80,000 字的 doing 計劃(90 條、每條約 1,000 字),lands_in 指到 land。"""
    lines = "".join(f"- [S{i}] 當使用者做第 {i} 件事,系統 應 " + "照需求處理並顯示結果" * 100 + f" [test:test_big_{i}]\n" for i in range(1, 91))
    return f"---\ntype: project\nstatus: doing\nlands_in:\n  - \"[[{land}]]\"\n---\n# 大_計劃\n\n## 驗收條款\n\n{lines}"


def t_kt_bj_spec_material_cap():
    """[情境題答案要引規格出處 範圍 9:specs 超過上限] 對應計劃的條款合計超過 80,000 字時,材料只放「範圍裡被改到的計劃」加
    「連到這幾段所在檔家節點的計劃」:①大計劃連到另一支被改程式(app/Other.kt,沒有情境段)的家 → 縮掉大計劃,留搜尋計劃(連到段所在檔的家)
    與範圍裡被改到的計劃(狀態 done 也留);名單本身是含大計劃的(證明真的縮了);盲判引大計劃的條款 → 拒收(不在材料的 specs);
    ②大計劃連到段所在檔的家(縮不掉)→ 拒絕產材料 rc2、stdout 沒有材料、訊息講縮小推送範圍或用段放行。
    判準來源:計劃〈範圍〉6 材料上限;應抓到的錯:不縮就整份塞、縮的規則挑錯計劃(把被改到的計劃也縮掉)、縮完還超過照樣產材料。"""
    m = _load_lumos_inproc()
    cat = _sit_catalog()
    roots = []
    touched_plan = "---\ntype: project\nstatus: done\n---\n# 改到_計劃\n\n## 驗收條款\n\n- [S1] 當使用者登入,系統 應 顯示首頁 [test:test_t1]\n"
    other_home = "---\ntype: system\nstatus: doing\nabout_code:\n  - app/Other.kt\n---\n# 其他\n"
    try:
        with _ksp_since("2000-01-01"):
            for case, land in (("①", "Systems/其他"), ("②", "Systems/搜尋")):
                base = dict(_ksp_vault())
                base.update({f"{_KSP_V}/Projects/大_計劃.md": _kbs_big_plan(land), f"{_KSP_V}/Projects/改到_計劃.md": touched_plan,
                             f"{_KSP_V}/Systems/其他.md": other_home, "app/Other.kt": "package app\n\nclass Other\n"})
                root = _sit_repo(base, {"app/Screen.kt": _SIT_S2_KT, "app/Other.kt": "package app\n\nclass Other {\n}\n",
                                        f"{_KSP_V}/Projects/改到_計劃.md": touched_plan + "- [S2] 當使用者登出,系統 應 回到登入頁 [test:test_t2]\n"})
                roots.append(root)
                sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
                names, err = m._kt_sit_spec_names_calc(str(root), "HEAD~1..HEAD", sha)
                check(f"範圍9 {case}★前置★ 對應計劃名單含大計劃、搜尋計劃、改到計劃", err is None and sorted(names or {}) == sorted(["Projects/大_計劃", "Projects/改到_計劃", "Projects/搜尋_計劃"]),
                      f"{err} {sorted(names or {})}")
                doc, t = _kbs_template(root, cat)
                if case == "①":
                    check("範圍9 ①超過上限 → 縮成被改到的計劃加連到段所在檔家節點的計劃(大計劃縮掉)",
                          t.returncode == 0 and sorted(doc.get("specs") or {}) == sorted(["Projects/改到_計劃", "Projects/搜尋_計劃"]), str(sorted(doc.get("specs") or {})) + t.stderr[-300:])
                    segs = [s["seg"] for s in doc.get("segments") or []]
                    w = _bj_write(root, cat, {"segments": [{"seg": segs[0], "rows": {"D-1": _kbs_v(True, True, "Projects/大_計劃#S1")}}]}) if segs else None
                    check("範圍9 ①盲判引被縮掉的大計劃條款 → 拒收 rc2", w is not None and w.returncode == 2 and not _bj_events(root), (w.stderr[-300:] if w else "沒有段"))
                else:
                    check("範圍9 ②縮完還超過 → 拒絕產材料 rc2、stdout 沒有材料、講縮小推送範圍或用段放行",
                          t.returncode == 2 and not t.stdout.strip() and "縮小推送範圍" in t.stderr and "段放行" in t.stderr, t.stdout[:200] + t.stderr[-300:])
    finally:
        for r in roots:
            _ksp_sh.rmtree(r, ignore_errors=True)
        _ksp_sh.rmtree(cat.parent, ignore_errors=True)
