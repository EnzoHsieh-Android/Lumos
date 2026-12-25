# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_133_spec_origin:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 選擇點減輕人工負擔(Projects/選擇點減輕人工負擔_計劃 範圍 1 到 8)──
# 判準來源:計劃〈預期值表〉S1 到 S11 各列(輸入照抄、預期照抄;不唯一那一行靠原版就有的同一段造,檔名換成臨時 repo 的)。
_CPL_S3 = _CKL_PLAN_REL.removesuffix(".md") + "#S3"
_CPL_S1 = _CKL_PLAN_REL.removesuffix(".md") + "#S1"
_CPL_NOTE = "不適用:要實機看畫面才分得出來"
_CPL_NO_OK = "找不到人確認過這條條款的紀錄"
_CPL_MANUAL = "- [S1] 當使用者開啟頁面,系統 應 顯示輸入框 [manual:打開頁面看]\n"


def _cpl_cli(root, fake, *argv):
    """行程內跑一次 lumos 指令(只載入一次程式:每次開子程序光載入就要一秒多,一支測試叫二三十次會貼近單支時限)→ 跟 subprocess.run 同形狀的結果。
    真的要跑壞法的 choice-kill 不走這支(它裝訊號處理器、開隔離樹,照舊開子程序)。"""
    import contextlib
    import io
    m = _load_lumos_inproc()
    o_env, o_cwd, o_argv, o_in = dict(_os_mod.environ), _os_mod.getcwd(), sys.argv, sys.stdin
    out, err = io.StringIO(), io.StringIO()
    _os_mod.environ.update(_ck_env(fake))
    _os_mod.chdir(root)
    try:
        sys.argv = ["lumos", *argv]
        sys.stdin = io.StringIO("")
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                rc = m._cli()
            except SystemExit as e:
                rc = e.code if isinstance(e.code, int) else 0 if e.code is None else 1
    finally:
        sys.argv, sys.stdin = o_argv, o_in
        _os_mod.chdir(o_cwd)
        _os_mod.environ.clear()
        _os_mod.environ.update(o_env)
    return subprocess.CompletedProcess(["lumos", *argv], rc or 0, out.getvalue(), err.getvalue())


def _cpl_layer(root, fake, *args):
    return _cpl_cli(root, fake, "--vault", str(Path(root) / _KSP_V), "choice-layer", *args)


def _cpl_points(root, fake):
    cp = _cpl_cli(root, fake, "choice-points", "--diff", "main..HEAD", "--repo", str(root))
    return cp, {ln.split()[0]: ln for ln in cp.stdout.splitlines() if ln.startswith("  " + _CHOICE_MAIN)}


def _cpl_s3(**kw):
    """第 3 層、引人工驗條款 S3 的一筆答案。"""
    return dict(_CKL_ANS[3], basis=[{"plan": _CKL_PLAN_REL, "where": "S3", "quote": "當人工檢查畫面,系統 應 顯示標題"}], **kw)


def _cpl_q(q, **kw):
    """第 1 層、問句 q 的一筆答案。"""
    return dict(_CKL_ANS[1], question=q, **kw)


def _cpl_survive(root, fake):
    """把這次範圍裡每個有壞法的行都記成存活(形狀同 choice-kill 寫的那筆 _ckp_ev,new_sha 是程式這次真的挑到的):這幾支測的是跑完之後怎麼整理,
    不必每次真跑一輪壞法(忙的機器上一輪二十幾秒);真跑的由 t_choice_kill_manual_mixed、t_choice_watch_items 等守。"""
    at = _lens_sha(root, "HEAD")
    res, _out = _ckp_inproc(root, fake, lambda m: m._choice_kill_scan(Path(root).resolve(), f"{_lens_sha(root, 'main')}..{at}", at, None, skip={}, quiet=True))
    muts = [x for x in res["lines"] if x["status"] == "mutant"] if isinstance(res, dict) else []
    check("★前置★ 現場挑得到壞法", bool(muts), str(res)[:300])
    for x in muts:
        _ckc_append(root, _ckp_ev(x["fp"], "survived", rel=x["file"], new_sha=x["mutant"]["identity"]["new_sha"]))


def _cpl_repo(answers, clauses=_CKL_CLAUSES, files=None, msg=None, edit_list=None, beh=None):
    """判讀現場:每個答案一行存活(第 1 行起),跑 choice-kill、出材料、記判讀 → (root, fake, 清單編號, template 結果, 記錄結果)。
    files:choice-kill 之前多提交的檔;msg:改 Vm.kt 那筆提交的說明;answers 的值可以是收 sha 的函式;edit_list(清單 dict):記判讀之前改清單。"""
    import json as _j
    n = len(answers)
    root, fake = _ck_repo(n, beh or {}, clauses=clauses)
    if msg:
        _ckls_git(root, "commit", "--amend", "-qm", msg)
    sha = _lens_sha(root, "HEAD")
    if files:
        _ckcc_commit(root, files, msg="多的檔")
    if beh:
        _ck_run(root, fake)
    else:
        _cpl_survive(root, fake)
    t = _cpl_layer(root, fake, "--template", "--diff", "main..HEAD")
    lid = _ckl_lid(t)
    if edit_list:
        p = Path(root) / ".lumos" / "note-audit" / "choice-layer" / f"{lid}.json"
        d = _j.loads(p.read_text(encoding="utf-8"))
        edit_list(d)
        p.write_text(_j.dumps(d, ensure_ascii=False), encoding="utf-8")
    items = [dict(a(sha) if callable(a) else a, file=_CHOICE_MAIN, fp=_ck_fp(i, n)) for i, a in enumerate(answers, 1)]
    ans = _ckl_write(root, items)
    rec = _cpl_layer(root, fake, str(ans), "--list", lid)
    ans.unlink()
    check("★前置★ 判讀全部收件", rec.returncode == 0, f"{t.stderr[-300:]}\n{rec.stderr[-900:]}")
    return root, fake, lid, t, rec


def _cpl_waive(root, fake, key, note=_CPL_NOTE, *args):
    return _cpl_cli(root, fake, "lint-waive", key, "--note", note, "--repo", str(root), *args)


def _cpl_waivers(root):
    import json as _j
    p = Path(root) / ".lumos" / "lint-waivers.json"
    return _j.loads(p.read_text(encoding="utf-8"))["waivers"] if p.is_file() else []


def _cpl_sec(out, head):
    """choice-points、choice-kill 輸出裡開頭是 head 的那一段(到下一個不縮排的行為止)→ 行清單。"""
    lines = out.splitlines()
    i = next((k for k, ln in enumerate(lines) if ln.startswith(head)), None)
    if i is None:
        return []
    j = next((k for k in range(i + 1, len(lines)) if lines[k] and not lines[k].startswith(" ")), len(lines))
    return lines[i:j]


def _cpl_locs(text):
    """一段文字裡出現的 Vm.kt 行號(照出現順序)。"""
    import re as _re
    return [int(x) for x in _re.findall(r"Vm\.(?:kt|cs):(\d+)", text)]


def _cpl_asks(out):
    """〈要人處理的〉裡要問人的每一題 → [(題號, 那一題的全文)…](前五題與其餘都收)。"""
    import re as _re
    sec = "\n".join(_cpl_sec(out, "要人處理的"))
    hits = list(_re.finditer(r"^\s+第 (\d+) 題", sec, _re.MULTILINE))
    out_ = []
    for k, m in enumerate(hits):
        end = hits[k + 1].start() if k + 1 < len(hits) else len(sec)
        body = sec[m.start():end]
        keep = []
        for ln in body.splitlines():   # 那一題的行縮排都比題目行深;碰到同級或更淺的行就結束
            if keep and len(ln) - len(ln.lstrip()) <= len(keep[0]) - len(keep[0].lstrip()):
                break
            keep.append(ln)
        out_.append((int(m.group(1)), "\n".join(keep)))
    return out_


def t_choice_clause_waive():
    """[選擇點減輕人工負擔 S1] 整條放行:S3(人工驗)底下兩個存活一次指令各寫一筆、帶 clause 與 clause_confirmed、⚠ 與 --list 標示、統計、冪等、--diff 也收;
    有使用者原話的不印 ⚠;S1 的人裁寫回紀錄看條款文字相同不相同。判準來源:計劃預期值表 S1 列。
    翻紅釘:只寫第一個存活 → 兩筆那條紅;放行檔不帶 clause → 那條紅;人裁事件不比條款文字 → 改過那條紅;整條放行算進形狀 → 乾節點候選那條紅。"""
    import json as _j
    roots = []
    m = _load_lumos_inproc()
    try:
        root, fake, _lid, _t, _r = _cpl_repo([_cpl_s3(), _cpl_s3(), _CKL_ANS[3]])
        roots += [root, fake]
        r = _cpl_waive(root, fake, f"choice-clause:{_CPL_S3}", _CPL_NOTE, "--diff", "main..HEAD")
        wv = _cpl_waivers(root)
        check("S1 rc 0、放行檔多兩筆,鍵是逐行放行那個形狀(choice:<檔>:<行指紋>)", r.returncode == 0
              and sorted(w["key"] for w in wv) == sorted(f"choice:{_CHOICE_MAIN}:{_ck_fp(i, 3)}" for i in (1, 2)), f"rc={r.returncode}\n{r.stderr[-500:]}\n{wv}")
        check("S1 兩筆都帶 clause、clause_confirmed 是假、理由帶條款編號的前綴、記成 AI 放的",
              len(wv) == 2 and all(w.get("clause") == _CPL_S3 and w.get("clause_confirmed") is False and w.get("origin") == "ai"
                                   and w["reason"].startswith(f"不適用:人工驗條款 {_CPL_S3}:要實機看畫面") for w in wv), str(wv))
        out = r.stdout + r.stderr
        check("S1 問之前印出兩個存活的位置、改壞前後的行為、引的條款句與「各自放行」", all(_ck_loc(i) in out for i in (1, 2)) and out.count("不顯示輸入框") >= 2
              and "當人工檢查畫面,系統 應 顯示標題" in out and "各自放行" in out and _ck_loc(3) not in out, out[-1500:])
        check("S1 找不到人確認過的紀錄 → 印 ⚠ 那一行與怎麼補、提醒改條款文字會變待複核", _CPL_NO_OK in out and "不能當成已有需求依據" in out
              and "使用者 日期" in out and "待複核" in out, out[-1500:])
        ev = [e for e in _ck_gov(root, gate="lint-new", kind="waived")]
        check("S1 治理帳放行事件兩筆,各帶 clause、clause_confirmed 與那一行的檔、行指紋", len(ev) == 2 and all(e.get("clause") == _CPL_S3
              and e.get("clause_confirmed") is False and e.get("scope") == "choice-kill" and e.get("label") == "不適用" for e in ev)
              and {e.get("fp") for e in ev} == {_ck_fp(1, 3), _ck_fp(2, 3)}, str(ev)[:800])
        cp, at = _cpl_points(root, fake)
        check("S1 兩行變成已放行、引 S1 的第 3 行照舊是存活", "已放行" in at.get(_ck_loc(1), "") and "已放行" in at.get(_ck_loc(2), "")
              and "存活" in at.get(_ck_loc(3), ""), cp.stdout[-900:])
        r2 = _cpl_waive(root, fake, f"choice-clause:{_CKL_PLAN_REL}#S3")
        check("S1 同一個指令再下一次(計劃寫 .md 也收)→ 不重複寫、rc 0", r2.returncode == 0 and len(_cpl_waivers(root)) == 2
              and len(_ck_gov(root, gate="lint-new", kind="waived")) == 2 and "已經放行" in r2.stdout + r2.stderr, f"rc={r2.returncode}\n{r2.stdout[-400:]}{r2.stderr[-400:]}")
        ls = _cpl_cli(root, fake, "lint-waive", "--list", "--repo", str(root))
        check("S1 lint-waive --list 兩筆都標條款沒人確認過", ls.stdout.count("條款找不到人確認過的紀錄") == 2, ls.stdout[-800:])
        wp = m._lint_waivers_path(Path(root))      # 標看過要互動終端答 y,這裡直接把兩欄寫成標過的樣子
        raw = wp.read_text(encoding="utf-8")
        doc = _j.loads(raw)
        marked = [w for w in doc["waivers"] if not w.update(acked=True, acked_by="人", acked_at="2026-12-15T10:00:00+08:00")]
        wp.write_text(_j.dumps(doc, ensure_ascii=False), encoding="utf-8")
        ls = _cpl_cli(root, fake, "lint-waive", "--list", "--repo", str(root))
        check("S1 標過看過之後,--list 兩筆照樣標條款沒人確認過", len(marked) == 2 and not any(m._lint_waiver_ai_unacked(w) for w in marked)
              and ls.stdout.count("條款找不到人確認過的紀錄") == 2, f"{marked}\n{ls.stdout[-800:]}")
        wp.write_text(raw, encoding="utf-8")
        st = _cpl_cli(root, fake, "--vault", str(Path(root) / _KSP_V), "gov", "--stats")
        check("S1 gov --stats 印整條放行 1 條、2 個存活", "整條放行 1 條" in st.stdout and "2 個存活" in st.stdout, st.stdout[-1500:])
        back, _b = m._lint_waivers_doctor_bits({w["key"]: w for w in wv})[::-1]
        check("S1 健檢選擇點放行那句多寫其中幾條找不到人確認過的紀錄", any("其中 2 條" in x and "確認過的紀錄" in x for x in back), str(back))
        row = {"gate": "lint-new", "kind": "waived", "ts": "t", "ck_waive": {"label": "不適用", "row": "C-7", "decl": "fun load()", "file": "a.kt"}}
        rows = [dict(row, ck_waive=dict(row["ck_waive"], fp=f"f{i}", clause=_CPL_S3)) for i in range(3)]
        c = m._gov_choice_counts(rows)
        c2 = m._gov_choice_counts([dict(x, ck_waive={k: v for k, v in x["ck_waive"].items() if k != "clause"}) for x in rows])
        check("S1 整條放行的三筆不算進乾節點候選的形狀;★對照★ 逐行放行的照算", not c["shape"] and sum(c2["shape"].values()) == 3, f"{c['shape']} {c2['shape']}")
        # 條款行有使用者原話
        said = _CKL_CLAUSES.replace("[manual:看畫面確認標題]", "[manual:看畫面確認標題] 使用者 2026-12-01:「標題要一直看得到」")
        root, fake, _lid, _t, _r = _cpl_repo([_cpl_s3(), _cpl_s3(), _CKL_ANS[3]], clauses=said)
        roots += [root, fake]
        cp, _at = _cpl_points(root, fake)
        check("S1 另案 ★前置★ choice-points 把 S3 歸成一組、沒有 ⚠;S1 那組有 ⚠", cp.stdout.count(_CPL_NO_OK) == 1, cp.stdout[-2500:])
        r = _cpl_waive(root, fake, f"choice-clause:{_CPL_S3}")
        check("S1 另案:條款行有使用者原話 → 沒有 ⚠、clause_confirmed 是真", r.returncode == 0 and _CPL_NO_OK not in r.stdout + r.stderr
              and [w.get("clause_confirmed") for w in _cpl_waivers(root)] == [True, True], f"{r.stdout[-600:]}{r.stderr[-400:]}\n{_cpl_waivers(root)}")
        # 治理帳的人裁寫回:條款文字相同/改過
        line = next(ln for ln in _CKL_CLAUSES.splitlines() if ln.startswith("- [S1]"))
        for sha, want, name in ((m._clause_sha(line), 0, "相同 → 沒有 ⚠"), ("0" * 64, 1, "改過 → 有 ⚠")):
            led = Path(root) / "docs" / ".governance-log.jsonl"
            keep = led.read_text(encoding="utf-8")
            _ckc_append(root, {"ts": "2026-12-10T10:00:00+08:00", "commit": "", "gate": "situation-rule", "kind": "situation-rule", "hard": False, "nodes": [],
                               "note": "人裁", "plan": _CKL_PLAN_REL, "clause_id": "S1", "clause_text": "x", "clause_sha": sha, "test_name": "別支測試",
                               "origin": "human", "point": True, "token": "k" * 16})
            cp, _at = _cpl_points(root, fake)
            check(f"S1 再一案:S1 有人裁寫回、條款文字{name}(綁的測試不同、選擇點寫回的也算)", cp.stdout.count(_CPL_NO_OK) == want, cp.stdout[-2500:])
            led.write_text(keep, encoding="utf-8")
    finally:
        _ck_cleanup(*roots)


def t_choice_clause_waive_rejects():
    """[選擇點減輕人工負擔 S2] 整條放行的擋下:有綁測試的 S1、不存在的 S99、沒有存活的 S3、分類是等價、理由太短 → rc 2、什麼都不寫;
    條款文字改過(待複核)全部 → rc 2 列位置;只重判一行 → rc 1、只寫那一筆、列出另一行。判準來源:計劃預期值表 S2 列。
    翻紅釘:待複核照放 → 那兩條紅;不擋有綁測試的 → ①紅。"""
    roots = []
    try:
        root, fake, _lid, _t, _r = _cpl_repo([_CKL_ANS[3], _CKL_ANS[3], _CKL_ANS[4]])
        roots += [root, fake]
        led = Path(root) / "docs" / ".governance-log.jsonl"
        before = led.read_bytes()
        for name, key, note, words in (("①有綁測試的 S1", _CPL_S1, _CPL_NOTE, ("補一支測試", "--only", _ck_loc(1), _ck_loc(2))), ("②不存在的 S99", _CPL_S1[:-1] + "99", _CPL_NOTE, ("S99",)),
                                       ("③沒有存活引的 S3", _CPL_S3, _CPL_NOTE, ("沒有存活",)), ("④分類是等價", _CPL_S3, "等價:要實機看畫面才分得出來", ("不適用",)),
                                       ("④理由太短", _CPL_S3, "不適用:略", ("10",)), ("計劃不存在", "Projects/沒有_計劃#S1", _CPL_NOTE, ("沒有_計劃",)),
                                       ("寫法不對", "Projects/選擇_計劃", _CPL_NOTE, ("choice-clause:",))):
            r = _cpl_waive(root, fake, f"choice-clause:{key}", note)
            check(f"S2 {name} → rc 2、訊息講原因、兩個檔都不動", r.returncode == 2 and all(w in r.stderr for w in words) and not _cpl_waivers(root)
                  and led.read_bytes() == before, f"rc={r.returncode}\n{r.stderr[-700:]}")
        root, fake, lid, _t, _r = _cpl_repo([_cpl_s3(), _cpl_s3()])
        roots += [root, fake]
        _ckl_plan_edit(root, "系統 應 顯示標題 [manual:", "系統 應 一直顯示標題 [manual:")
        r = _cpl_waive(root, fake, f"choice-clause:{_CPL_S3}")
        check("S2 ⑤兩行都待複核 → rc 2、列出兩個位置、不放行", r.returncode == 2 and "待複核" in r.stderr and all(_ck_loc(i) in r.stderr for i in (1, 2))
              and not _cpl_waivers(root), f"rc={r.returncode}\n{r.stdout[-400:]}{r.stderr[-700:]}")
        t = _cpl_layer(root, fake, "--template", "--diff", "main..HEAD")
        a = dict(_cpl_s3(), file=_CHOICE_MAIN, fp=_ck_fp(1, 2), basis=[{"plan": _CKL_PLAN_REL, "where": "S3", "quote": "當人工檢查畫面,系統 應 一直顯示標題"}])
        ans = _ckl_write(root, [a])
        roots.append(ans)
        rec = _cpl_layer(root, fake, str(ans), "--list", _ckl_lid(t))
        check("S2 ⑥ ★前置★ 只重判第 1 行收件", rec.returncode == 0, rec.stderr[-500:])
        r = _cpl_waive(root, fake, f"choice-clause:{_CPL_S3}")
        check("S2 ⑥只重判過一行 → rc 1、只寫那一筆、列出另一行待複核", r.returncode == 1 and [w["key"] for w in _cpl_waivers(root)] == [f"choice:{_CHOICE_MAIN}:{_ck_fp(1, 2)}"]
              and any(_ck_loc(2) in ln and "待複核" in ln for ln in (r.stdout + r.stderr).splitlines()), f"rc={r.returncode}\n{r.stdout[-700:]}{r.stderr[-500:]}")
    finally:
        _ck_cleanup(*roots)


def t_choice_ask_merge():
    """[選擇點減輕人工負擔 S3] 併題只併問句逐字相同(連續空白收成一個)而且涉及的計劃相同的第 1 層;問句不同、計劃不同、第 2 層引同一句提交說明都各自一題;
    每題列出全部位置與各自改壞前後;標題與每題都看得到「還沒有人確認」;作答格式講清楚一題是一個決定。判準來源:計劃預期值表 S3 列。
    翻紅釘:不看計劃清單 → 第 6 行併進第 1 題而紅;第 2 層照引句併 → {7,8} 那條紅;併完不列全部位置 → 第一題那條紅。"""
    roots = []
    try:
        q = "當兩個值相等時,搜尋頁的標題 要顯示相同還是不同,現在程式是相同"
        lay2 = lambda sha: dict(_CKL_ANS[2], basis=[{"plan": f"commit:{sha}", "where": "〈提交說明〉", "quote": _CKLS_MSG_A}])
        other = {f"{_KSP_V}/Projects/別的_計劃.md": _CK_PLAN.format(status="done", clauses="- [S1] 當使用者登出,系統 應 回到首頁 [manual:看]\n")}

        def more_plan(d):
            for k in d["items"]:
                if k.endswith(_ck_fp(6, 8)):
                    d["items"][k]["plans"] = [*d["items"][k]["plans"], "Projects/別的_計劃.md"]
        same = [_cpl_q(q, before=f"原本行為{i}", after=f"換掉行為{i}") for i in (1, 2, 3)]
        same[1]["question"] = q.replace(" 要顯示", "  要顯示")   # 只差連續空白 → 還是同一題
        root, fake, _lid, t, _r = _cpl_repo([*same, _cpl_q(q.replace("搜尋頁", "結果頁")), _cpl_q(q.replace("標題", "圖示")), _cpl_q(q), lay2, lay2],
                                            files=other, msg=_CKLS_MSG_A, edit_list=more_plan)
        roots += [root, fake]
        out = _cpl_points(root, fake)[0].stdout
        asks = _cpl_asks(out)
        got = sorted(tuple(sorted(set(_cpl_locs(b)))) for _n, b in asks)
        check("S3 6 題:{1,2,3}、{4}、{5}、{6}、{7}、{8}", got == sorted([(5, 6, 7), (8,), (9,), (10,), (11,), (12,)]), f"{got}\n{out[-3500:]}")
        first = next((b for _n, b in asks if 5 in _cpl_locs(b)), "")
        check("S3 併成一題的列出三個位置與各自改壞前後的行為", all(f"原本行為{i}" in first and f"換掉行為{i}" in first for i in (1, 2, 3)), first)
        check("S3 提交說明的兩題問句含「提交說明寫了」與引句", all("提交說明寫了「" + _CKLS_MSG_A in b for _n, b in asks if set(_cpl_locs(b)) & {11, 12}), str(asks[-2:]))
        head = next((ln for ln in out.splitlines() if "要問人的決定" in ln), "")
        check("S3 標題寫 6 題、涵蓋 8 個存活、還沒有人確認;每一題開頭都標還沒有人確認", "6 題" in head and "涵蓋 8 個存活" in head and "還沒有人確認" in head
              and len(asks) == 6 and all("還沒有人確認" in b.splitlines()[0] for _n, b in asks), f"{head}\n{asks}")
        check("S3 作答格式:同一個決定逐字寫同一句、不同決定寫不同句、問句要點名畫面與值", "同一個決定(一個答案會同時定下這幾個)的,question 逐字寫同一句" in t.stdout
              and "就算在同一條條款底下" in t.stdout and "question 要點名是哪個畫面、哪個值" in t.stdout, t.stdout[-2500:])
    finally:
        _ck_cleanup(*roots)


def t_choice_ask_cap_reconcile():
    """[選擇點減輕人工負擔 S4] 一次列五題、依影響排、其餘照列標「還沒有人確認」、對帳行兩邊相等、每個位置恰好在一類。判準來源:計劃預期值表 S4 列。
    翻紅釘:不看危險詞 → 第 1 題那條紅;提交說明的不排最後 → 第 8 題那條紅;其餘不印 → 9 個位置那條紅。"""
    roots = []
    try:
        qs = ["當清單是空的時候,首頁要顯示圖還是文字,現在程式是文字", *(f"當第 {i} 個欄位是空的時候,明細頁要隱藏還是顯示橫線,現在程式是隱藏" for i in range(1, 6)),
              "當訂單取消時,明細頁要先退款還是先通知,現在程式是先通知"]
        lay2 = lambda sha: dict(_CKL_ANS[2], basis=[{"plan": f"commit:{sha}", "where": "〈提交說明〉", "quote": _CKLS_MSG_A}])
        root, fake, _lid, _t, _r = _cpl_repo([lay2, _cpl_q(qs[1]), _cpl_q(qs[0]), _cpl_q(qs[0]), *(_cpl_q(x) for x in qs[2:])], msg=_CKLS_MSG_A)
        roots += [root, fake]
        out = _cpl_points(root, fake)[0].stdout
        asks = dict(_cpl_asks(out))
        check("S4 8 題、題號連續", sorted(asks) == list(range(1, 9)), f"{sorted(asks)}\n{out[-3500:]}")
        check("S4 第 1 題是含「退款」的、第 2 題是涵蓋 2 個的、第 8 題是提交說明那題", "退款" in asks.get(1, "") and set(_cpl_locs(asks.get(2, ""))) == {7, 8}
              and set(_cpl_locs(asks.get(8, ""))) == {5} and "提交說明寫了" in asks.get(8, ""), f"{asks.get(1)}\n{asks.get(2)}\n{asks.get(8)}")
        head = next((ln for ln in out.splitlines() if "要問人的決定" in ln), "")
        rest = next((ln for ln in out.splitlines() if "其餘 3 題" in ln), "")
        check("S4 標題寫 8 題、涵蓋 9 個存活;其餘 3 題標明是 AI 的決定、不是已處理", "8 題" in head and "涵蓋 9 個存活" in head and "AI 的決定" in rest
              and "還沒有人確認" in rest and "不是已處理" in rest, f"{head}\n{rest}")
        check("S4 前 5 題印改壞前後與排在這裡的理由、其餘 3 題各一行而且含問句與「還沒有人確認」", all("改壞" in asks.get(k, "") and "排" in asks.get(k, "") for k in range(1, 6))
              and all(len(asks.get(k, "").splitlines()) == 1 and "還沒有人確認" in asks.get(k, "") for k in (6, 7, 8)), str(asks))
        sec = "\n".join(_cpl_sec(out, "要人處理的"))
        rec = next((ln for ln in sec.splitlines() if "對帳" in ln), "")
        check("S4 對帳行:存活 9 個 = 各類涵蓋數的和 9;要人處理 8 項;沒有 ⚠", "存活 9 個" in rec and "= 9" in rec and "要人處理 8 項" in rec and "⚠" not in rec, rec)
        locs = [x for b in asks.values() for x in _cpl_locs(b)]
        check("S4 9 個位置各出現在恰好一題", sorted(locs) == list(range(5, 14)), str(sorted(locs)))
    finally:
        _ck_cleanup(*roots)


def t_choice_push_grouped():
    """[選擇點減輕人工負擔 S5] 推送閘第 1 層照題目列、第 3 層照條款列,擋不擋與行數不變;code-loop pass 的預判印同樣內容。判準來源:計劃預期值表 S5 列。
    翻紅釘:第 3 層照舊逐行列 → 兩組那條紅;其餘不印 → 「其餘 2 題」那條紅;行數改成題數 → 7 行那條紅。"""
    import re as _re
    roots = []
    try:
        ans = [*(_cpl_q(f"當第 {i} 個欄位是空的時候,明細頁要隱藏還是顯示橫線,現在程式是隱藏") for i in range(1, 8)), _cpl_s3(), _cpl_s3(), _CKL_ANS[3]]
        root, fake, _lid, _t, _r = _cpl_repo(ans, files={"notes.txt": "多一支有增行的檔\n"})
        roots += [root, fake]
        _ckp_commit(root, [])
        r = _ckp_push(root, fake)
        out = r.stdout
        check("S5 rc 1、第1層 7 行、第3層 3 行(跟改動前相同)", r.returncode == 1 and _ckp_block_lines(out, "存活·第1層") == 7 and _ckp_block_lines(out, "存活·第3層") == 3,
              out[-3500:])
        l1 = out.split("存活·第1層", 1)[-1].split("[選擇點]", 1)[0]
        l3 = out.split("存活·第3層", 1)[-1].split("[選擇點]", 1)[0]
        check("S5 第 1 層印前 5 題與「其餘 2 題」,每題都標還沒有人確認,7 個位置都在", "其餘 2 題" in l1 and "這批答完再問下一批;會影響程式的都答完,才寫受影響的部分" in l1 and len(_re.findall(r"第 \d 題\(還沒有人確認\)", l1)) == 7
              and sorted(set(_cpl_locs(l1))) == list(range(5, 12)), l1)
        g3 = l3.split(_CPL_S3, 1)[-1].split(_CPL_S1, 1)[0] if l3.find(_CPL_S1) > l3.find(_CPL_S3) else l3.split(_CPL_S3, 1)[-1]
        check("S5 第 3 層照條款分兩組、S3 那組列 2 個位置、兩組都帶 ⚠", _CPL_S3 in l3 and _CPL_S1 in l3 and set(_cpl_locs(g3.split("→", 1)[0])) == {12, 13}
              and l3.count(_CPL_NO_OK) == 2, l3)
        check("S5 處置句先給整條的、再給逐行的", 0 < l3.find("lint-waive choice-clause:") < l3.find("lint-waive choice:"), l3)
        check("S5 示例行照舊 8 格縮排帶定位(前 5 題與第 3 層的成員)", set(_cpl_locs(" ".join(_ckl_push_lines(r)[1]))) >= {5, 6, 7, 8, 9, 12, 13, 14}, str(_ckl_push_lines(r)))
        _cpc_git(root, "remote", "add", "origin", str(root) + "-no-remote")
        _cpc_git(root, "update-ref", "refs/remotes/origin/main", _cpc_git(root, "rev-parse", "main"))
        p = _cpc_pass(root, fake)
        pick = lambda s: [ln.strip() for ln in s.splitlines() if "題(還沒有人確認)" in ln or _CPL_NO_OK in ln or "條款 Projects/" in ln]
        check("S5 code-loop pass 的預判印同樣內容", p.returncode == 2 and pick(p.stdout) == pick(out) and len(pick(out)) >= 11, f"rc={p.returncode}\n{p.stdout[-2500:]}{p.stderr[-400:]}")
    finally:
        _ck_cleanup(*roots)


_CPL_DUP = "        go()\n        go()\n        val z = c9 === d9\n        go()\n        go()\n"


def _cpl_watch_repo(body, hits_of, beh, base_body, runner=True):
    """Android 合批編譯的假專案,改動內容自己給:body 換進 Vm.kt、hits_of(內容) 給假命中 → (root, PATH 目錄)。"""
    import json as _j
    v = _KSP_V
    clauses = "- [S1] 當使用者給第 1 種輸入,系統 應 顯示第 1 種結果 [test:alphaCase]\n"
    src = _choice_wrap(body)
    root = _sit_repo({f"{v}/Projects/選擇_計劃.md": _CK_PLAN.format(status="doing", clauses=clauses), f"{v}/Systems/選擇.md": _KSP_HOME.format(code=_CHOICE_MAIN),
                      "tests/run.py": _CK_RUNNER, "tests/beh.json": _j.dumps(beh), "docs/.governance-log.jsonl": "",
                      "app/src/test/java/x/VmTest.kt": _ckc_kt("VmTest", ["alphaCase"], False), _CHOICE_MAIN: _choice_wrap(base_body)},
                     {_CHOICE_MAIN: src}, config={"test_profile": "kotlin-junit", "test": {"run_cmd": _CKM_CMD}})
    fake = _choice_fake_sg({src: hits_of(src)})
    if runner:
        (Path(fake) / "gradlew").write_text(f"#!{sys.executable}\n" + _CKC_GRADLE, encoding="utf-8")
        (Path(fake) / "gradlew").chmod(0o755)
    return root, fake


def _cpl_watch(out):
    """〈待看〉那一段 → {類別標題: [行號…]}(choice-points、choice-kill)。"""
    got, cur = {}, None
    for ln in _cpl_sec(out, "待看")[1:]:
        if ln.startswith("  ") and not ln.startswith("   "):
            cur = next((k for k in ("不唯一", "沒有可用壞法", "條款全是人工驗", "壞法編不過") if k in ln.split("行", 1)[0]), ln.strip())
            got[cur] = []
        elif ln.lstrip().startswith("- "):
            got.setdefault(cur, []).append(_cpl_locs(ln)[0])
    return got


def _cpl_push_watch(out):
    """推送輸出裡〈待看〉的 (行數總計那一行, 列出的行號)。"""
    lines = out.splitlines()
    i = next((k for k, ln in enumerate(lines) if "選擇點〈待看〉" in ln), None)
    if i is None:
        return "", []
    j = next((k for k in range(i + 1, len(lines)) if not lines[k].startswith(" ")), len(lines))
    return lines[i], [x for ln in lines[i + 1:j] if ln.lstrip().startswith("- ") for x in _cpl_locs(ln)[:1]]


def t_choice_watch_items():
    """[選擇點減輕人工負擔 S6] 候選全編不過、前提不符、換過候選、不唯一各一行:choice-points 與 choice-kill 的〈待看〉四行都列、各歸一類、換過候選的寫後來結果;
    推送閘列不唯一以外的三行、擋下的原因只有不唯一。判準來源:計劃預期值表 S6 列。翻紅釘:推送閘重複印不唯一 → 三行那條紅;跑完不重挑 → 各歸一類那條紅。"""
    import json as _j
    tmp = Path(tempfile.mkdtemp(prefix="gctl-cpl-"))
    roots = []
    try:
        cat = _ckcc_cat(tmp)
        body = _CPL_DUP + "        val k1 = a1 === b1\n        val k2 = a2 === null\n        val k3 = a3 === b3\n" + _CPL_DUP

        def hits(src):
            mk = lambda a, b, occ=0: _choice_hit(src, "C-7", f"{a} === {b}", occ=occ, mv={"A": a, "B": b})
            return [mk("a1", "b1"), mk("a2", "null"), mk("a3", "b3"), mk("c9", "d9", 0), mk("c9", "d9", 1)]
        root, fake = _cpl_watch_repo(body, hits, {"alphaCase": {"kill": [3]}}, _CPL_DUP)
        roots += [root, fake]
        src = (Path(root) / _CHOICE_MAIN).read_text(encoding="utf-8").split("\n")
        l1, l2, l3 = (next(k for k, ln in enumerate(src, 1) if f"val k{i} " in ln) for i in (1, 2, 3))
        env = {"LUMOS_KT_CATALOG": str(cat)}
        cp, at, ops = _ckcc_points(root, fake, cat)
        nu = [int(k.rsplit(":", 1)[1]) for k, v in at.items() if v.rstrip().endswith("不唯一")]
        check("S6 ★前置★ 改到的不唯一恰好一行、第二行前提不符沒有壞法", len(nu) == 1 and "沒有壞法" in at.get(f"{_CHOICE_MAIN}:{l2}", ""), f"{at}\n{cp.stderr[-300:]}")
        cc = tmp / "cc.json"
        cc.write_text(_j.dumps({"bad": ["a1 !== b1", "a1 == b1", "a1 != b1", f"a3 {ops.get(f'{_CHOICE_MAIN}:{l3}')} b3"]}), encoding="utf-8")
        r = _ck_run(root, fake, CK_COMPILE=str(cc), **env)
        want = {"不唯一": nu, "沒有可用壞法": [l1, l2], "壞法編不過": [l3]}
        check("S6 choice-kill 收尾的〈待看〉列同樣四行、各歸一類,離開碼照舊 2(有不唯一)", {k: sorted(v) for k, v in _cpl_watch(r.stdout).items()} == want and r.returncode == 2,
              f"rc={r.returncode} {_cpl_watch(r.stdout)} want {want}\n{r.stdout[-3000:]}\n{r.stderr[-500:]}")
        check("S6 choice-kill 不唯一那一行只印一次、照貼得上去的放行指令還在", r.stdout.count("不唯一(前後各 2 行都相同") == 1
              and f"lint-waive choice:{_CHOICE_MAIN}:{nu[0]} " in r.stdout, r.stdout[-2500:])
        cp, _at, _o = _ckcc_points(root, fake, cat)
        check("S6 choice-points 的〈待看〉四行都列、各歸一類", {k: sorted(v) for k, v in _cpl_watch(cp.stdout).items()} == want, f"{_cpl_watch(cp.stdout)}\n{cp.stdout[-3000:]}")
        ln3 = next((ln for ln in _cpl_sec(cp.stdout, "待看") if f"Vm.kt:{l3}" in ln), "")
        check("S6 換過候選的那行寫出後來的結果(殺掉)", "殺掉" in ln3, ln3)
        _ckp_commit(root, [])
        p = _ckp_push(root, fake, **env)
        head, got = _cpl_push_watch(p.stdout)
        check("S6 推送閘列不唯一以外的三行、擋下的原因只有不唯一 1 行", sorted(got) == [l1, l2, l3] and p.returncode == 1 and _ckp_block_lines(p.stdout, "不唯一") == 1
              and p.stdout.count("• [選擇點]") == 1, f"rc={p.returncode} {head} {got}\n{p.stdout[-3000:]}")
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_watch_items_edges():
    """[選擇點減輕人工負擔 S6 另案] 只有候選全編不過的一行時推送閘照列不擋;超過 20 行推送閘列 20 行加另有幾行、choice-points 全印;平行跑時只印一次。
    判準來源:計劃預期值表 S6 列。翻紅釘:推送閘「沒有要處置的行」那條路不印 → 另案紅;不設上限 → 25 行那條紅;子程序也印 → 平行那條紅。"""
    import json as _j
    tmp = Path(tempfile.mkdtemp(prefix="gctl-cpl-"))
    roots = []
    try:
        cat = _ckcc_cat(tmp)
        env = {"LUMOS_KT_CATALOG": str(cat)}
        cc = tmp / "cc.json"
        cc.write_text(_j.dumps({"bad": ["a1 !== b1", "a1 == b1", "a1 != b1"]}), encoding="utf-8")
        # 改到的行只有候選全編不過的一行
        one = lambda s: [_choice_hit(s, "C-7", "a1 === b1", mv={"A": "a1", "B": "b1"})]
        root, fake = _cpl_watch_repo("        val k1 = a1 === b1\n", one, {}, "        go()\n")
        roots += [root, fake]
        _ck_run(root, fake, CK_COMPILE=str(cc), **env)
        _ckp_commit(root, [])
        p = _ckp_push(root, fake, **env)
        _h, got = _cpl_push_watch(p.stdout)
        check("S6 另案:只有候選全編不過的一行 → 推送閘照列那一行、rc 0", p.returncode == 0 and got == [5], f"rc={p.returncode} {got}\n{p.stdout[-1500:]}{p.stderr[-400:]}")
        # 超過 20 行
        many = "".join(f"        val k{i} = a{i} === null\n" for i in range(1, 26))
        root, fake = _cpl_watch_repo(many, lambda s: [_choice_hit(s, "C-7", f"a{i} === null", mv={"A": f"a{i}", "B": "null"}) for i in range(1, 26)], {}, "        go()\n")
        roots += [root, fake]
        cp, _at, _o = _ckcc_points(root, fake, cat)
        p = _ckp_push(root, fake, **env)
        _h, got = _cpl_push_watch(p.stdout)
        check("S6 25 行:choice-points 全印、推送閘印 20 行加另有 5 行、不擋", len(_cpl_watch(cp.stdout).get("沒有可用壞法", [])) == 25 and len(got) == 20
              and "另有 5 行" in p.stdout and p.returncode == 0, f"{len(got)} rc={p.returncode}\n{p.stdout[-800:]}")
        # 平行
        root, fake = _ckp_repo(4, {"alphaCase": {"kill": [1, 2, 3, 4]}}, 2)
        roots += [root, fake]
        p = Path(root) / _CHOICE_MAIN
        text = p.read_text(encoding="utf-8")
        new = text.replace("    }\n}\n", "        val k9 = a9 === null\n    }\n}\n", 1)
        _ckcc_commit(root, {_CHOICE_MAIN: new}, msg="多一行沒有壞法的")
        hp = Path(fake) / "hits.json"
        import hashlib as _hl
        tbl = _j.loads(hp.read_text(encoding="utf-8"))
        h9 = _choice_hit(new, "C-7", "a9 === null", mv={"A": "a9", "B": "null"})
        old_hits = tbl.get(_hl.sha256(text.encode("utf-8")).hexdigest()) or []
        tbl[_hl.sha256(new.encode("utf-8")).hexdigest()] = [*old_hits, {k: list(v) if isinstance(v, tuple) else v for k, v in h9.items()}]
        hp.write_text(_j.dumps(tbl), encoding="utf-8")
        r = _ck_run(root, fake, PYTHON_CPU_COUNT="10")   # 固定核數:CI 機器核少會退回單份,現場就不成立
        check("S6 平行跑時〈待看〉只印一次、列出那一行", "份合計" in r.stdout and sum(1 for ln in r.stdout.splitlines() if "待看(" in ln) == 1
              and list(_cpl_watch(r.stdout)) == ["沒有可用壞法"], f"rc={r.returncode}\n{r.stdout[-2500:]}\n{r.stderr[-600:]}")
        # 子程序分到的行自己就在〈待看〉裡時(例:壞法編不過)也不印、不提高離開碼:上面那個現場子程序分到的行都被殺掉,分不出來
        seen = []

        def body(*a_, **_k):
            a_[-1]["watch"] = {"mark": 1}
            return 0
        patch = {"_choice_kill_body": body, "_choice_kill_watch": lambda v, rc: seen.append(v) or 2}
        rcs = [_ckp_inproc(root, fake, lambda mm, sh=sh: mm._choice_kill_main(None, None, None, None, None, 60, False, False, False, False, 0, False, 0.0, sh), **patch)[0]
               for sh in ({"k": 1, "n": 2}, None)]
        check("S6 平行的子程序不印〈待看〉、離開碼照本體;主程序印一次、離開碼提高", rcs == [0, 2] and len(seen) == 1, f"{rcs} {seen}")
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_kill_manual_only():
    """[選擇點減輕人工負擔 S7] 條款全是人工驗:choice-kill 不拒跑——逐行列在〈待看〉、rc 1、不跑測試、不寫治理帳;帶 --reach-only 同樣;全放行後 rc 0;
    沒碰到進行中計劃照舊 rc 2。Kotlin 與 C# 各一。判準來源:計劃預期值表 S7 列。
    翻紅釘:照舊拒跑 → rc 那條紅;看舊判定 → 兩行那條紅;放行過的也算 → rc 0 那條紅。"""
    roots, tmp = [], Path(tempfile.mkdtemp(prefix="gctl-cpl-"))
    box = _CsrBox()
    try:
        root, fake = _ck_repo(2, {"alphaCase": {"kill": [1, 2]}}, clauses=_CPL_MANUAL)
        roots += [root, fake]
        _ckp_commit(root, [_ckp_ev(_ck_fp(1, 2), "killed", f"{_CKP_KT}:alphaCase")])
        log = tmp / "run.log"
        n0 = len(_ck_gov(root))
        for args in ((), ("--reach-only",)):
            r = _ck_run(root, fake, *args, runlog=log)
            check(f"S7 Kotlin {args or ''}:rc 1、逐行列出 2 行(不看帳上舊的殺掉)、標條款全是人工驗", r.returncode == 1 and _cpl_watch(r.stdout) == {"條款全是人工驗": [5, 6]},
                  f"rc={r.returncode} {_cpl_watch(r.stdout)}\n{r.stdout[-1500:]}\n{r.stderr[-500:]}")
            check(f"S7 Kotlin {args or ''}:沒跑任何測試、治理帳沒有新的選擇點紀錄", not _ck_log(log) and len(_ck_gov(root)) == n0, f"{_ck_log(log)} {len(_ck_gov(root))}")
        r = _ck_run(root, fake, "--only", _ck_loc(2), runlog=log)
        check("S7 --only 給一行 → 只列那一行", r.returncode == 1 and _cpl_watch(r.stdout) == {"條款全是人工驗": [6]}, f"rc={r.returncode}\n{r.stdout[-900:]}")
        cp, _at = _cpl_points(root, fake)
        check("S7 choice-points 的〈待看〉也列這 2 行", _cpl_watch(cp.stdout) == {"條款全是人工驗": [5, 6]}, cp.stdout[-1500:])
        for i in (1, 2):
            _cpl_waive(root, fake, f"choice:{_ck_loc(i)}", "不適用:這一版只做人工驗收,沒有自動測試")
        r = _ck_run(root, fake, runlog=log)
        check("S7 兩行都放行之後 rc 0、〈待看〉沒有東西", r.returncode == 0 and not _cpl_watch(r.stdout), f"rc={r.returncode}\n{r.stdout[-800:]}{r.stderr[-400:]}")
        root, fake = _ck_repo(2, {}, clauses=_CPL_MANUAL, status="done")
        roots += [root, fake]
        r = _ck_run(root, fake)
        check("S7 另案:沒碰到進行中計劃 → 照舊 rc 2", r.returncode == 2 and "沒碰到任何進行中計劃" in r.stderr, f"rc={r.returncode} {r.stderr[-400:]}")
        root, fake = _csr_repo(1, clauses=_CPL_MANUAL)
        roots += [root, fake, box.tmp]
        rc, out, err = _csr_ck(root, fake, box)
        check("S7 C#:rc 1、列出那一行、沒跑測試、治理帳沒有新紀錄", rc == 1 and _cpl_watch(out) == {"條款全是人工驗": [7]} and not box.log() and not _ck_gov(root),
              f"rc={rc} {_cpl_watch(out)} {box.log()}\n{out[-1200:]}\n{err[-500:]}")
    finally:
        box.close()
        _ck_cleanup(*roots, tmp)


def t_choice_kill_manual_mixed():
    """[選擇點減輕人工負擔 S8] Kotlin 有測試守、C# 條款全是人工驗:Kotlin 照跑、C# 三個位置(兩行挑得到壞法、一行不唯一)列進〈待看〉、rc 2;沒有不唯一時 rc 1;
    推送閘列出 C# 三行、不因它們擋下。判準來源:計劃預期值表 S8 列。翻紅釘:離開碼不提高 → rc 那兩條紅;推送閘在拿掉之後才算 → 三行那條紅。"""
    import json as _j
    roots = []
    dup = "        go();\n        go();\n        var z = c9 > d9;\n        go();\n        go();\n"
    try:
        for with_nu in (True, False):
            kt_src = _choice_wrap("        val k1 = a1 === b1\n")
            two = "        var k1 = a1 > b1;\n        var k2 = a2 > b2;\n"
            cs_src = _cs_wrap(dup + two + dup if with_nu else two)
            hits = [_choice_hit(cs_src, "CS-1", f"a{i} > b{i}", mv={"A": f"a{i}", "B": f"b{i}"}) for i in (1, 2)]
            hits += [_choice_hit(cs_src, "CS-1", "c9 > d9", occ=k, mv={"A": "c9", "B": "d9"}) for k in (0, 1)] if with_nu else []
            fake = _cs_fake_sg({kt_src: [_choice_hit(kt_src, "C-7", "a1 === b1", mv={"A": "a1", "B": "b1"})], cs_src: hits})
            root = _cs_repo({_CHOICE_MAIN: kt_src, _CS_MAIN: cs_src}, config=_CS_BOTH, homes=(_CHOICE_MAIN, _CS_MAIN), clauses=_CS_KT_ONLY_CLAUSES + "- [S2] 當沒有結果,系統 應 顯示空狀態 [manual:打開頁面看]\n",
                            base={_CHOICE_MAIN: _choice_wrap("        go()\n"), _CS_MAIN: _cs_wrap(dup if with_nu else "        go();\n"),
                                  "tests/beh.json": _j.dumps({"alphaCase": {"kill": [1]}})})
            roots += [root, fake]
            rc, out, err, _f = _cs_run(root, fake, lambda mm: mm.cmd_choice_kill(mm.Env(Path(root) / _KSP_V), diff="main..HEAD"))
            w = _cpl_watch(out)
            ev = _ck_gov(root, kind="choice-kill")
            lines = cs_src.split("\n")
            cs12 = [next(k for k, ln in enumerate(lines, 1) if f"var k{i} " in ln) for i in (1, 2)]
            check(f"S8 {'有' if with_nu else '沒有'}不唯一:Kotlin 記 killed 一筆、C# 一筆都沒有", [(e.get("file"), e.get("verdict")) for e in ev] == [(_CHOICE_MAIN, "killed")], str(ev)[:500])
            check(f"S8 {'有' if with_nu else '沒有'}不唯一:C# 的行列進〈待看〉、rc {2 if with_nu else 1}", w.get("條款全是人工驗") == cs12 and len(w.get("不唯一", [])) == (1 if with_nu else 0)
                  and rc == (2 if with_nu else 1), f"rc={rc} {w}\n{out[-2000:]}\n{err[-500:]}")
            _ckp_commit(root, [])
            (bad, out, _e, _f) = _cs_push(root, fake)
            _h, got = _cpl_push_watch(out)
            check(f"S8 {'有' if with_nu else '沒有'}不唯一:推送閘列出 C# 的 {3 if with_nu else 2} 行、沒有擋下原因", bad == [] and len(got) == (3 if with_nu else 2) and set(cs12) <= set(got),
                  f"{[str(b)[:200] for b in bad]} {got}\n{out[-1500:]}")
    finally:
        _ck_cleanup(*roots)


def t_choice_layer_partial_record():
    """[選擇點減輕人工負擔 S9] 判讀收件逐筆:合格的照記、不合格與同鍵重複的只退那幾筆、列出清單裡還沒判讀的;改好再交 rc 0、原樣重交不多一筆事件;
    撤回後重交照記;單份過大只退那一筆;不是陣列、一筆都不合格 rc 2 什麼都不寫。判準來源:計劃預期值表 S9 列。
    翻紅釘:一筆不合就整份不收 → ①紅;原樣重交再寫一筆 → ②紅;撤回也當成同一份 → 撤回那條紅。"""
    roots = []
    try:
        n = 5
        root, fake, lid, _t, _r, _a = _ckl_setup(n, {}, record=False)
        roots += [root, fake]
        ok2 = dict(_CKL_ANS[3], file=_CHOICE_MAIN, fp=_ck_fp(2, n))
        fix3 = dict(_CKL_ANS[2], file=_CHOICE_MAIN, fp=_ck_fp(3, n))
        bad3 = dict(fix3, basis=[dict(_CKL_ANS[2]["basis"][0], quote="計劃裡根本沒有出現過的一句話在這裡")])
        four = dict(_CKL_ANS[4], file=_CHOICE_MAIN, fp=_ck_fp(4, n))

        def give(items, name="a.json"):
            p = _ckl_write(root, items, name)
            roots.append(p)
            return _cpl_layer(root, fake, str(p), "--list", lid)
        layers = lambda: _ck_gov(root, kind="layer")
        for items, name in (({}, "③交 {}"), ([bad3], "④只交一筆引句對不上的"), ([], "空陣列")):
            r = give(items)
            check(f"S9 {name} → rc 2、什麼都不寫", r.returncode == 2 and not layers(), f"rc={r.returncode} {r.stderr[-400:]}")
        r = give([ok2, bad3, four, dict(four, reason="另一個也夠長的等價理由說明在這裡")])
        err = r.stderr
        bad_lines = [ln for ln in err.splitlines() if ln.startswith("  - ")]
        check("S9 ①四筆裡一筆對不上、一個鍵兩筆 → rc 1、layer 事件 1 筆(合格那一筆)", r.returncode == 1 and [e.get("fp") for e in layers()] == [_ck_fp(2, n)], f"rc={r.returncode} {layers()}\n{err[-800:]}")
        check("S9 ①列 2 行原因:引句那一筆、同鍵兩筆合成一行寫出現 2 次;講只把這幾筆改好再交", len(bad_lines) == 2 and "第 2 筆" in bad_lines[0] and "引句不在" in bad_lines[0]
              and "第 3 筆" in bad_lines[1] and "第 4 筆" in bad_lines[1] and "出現 2 次" in bad_lines[1] and "只把" in err, err[-900:])
        rest = next((ln for ln in (r.stdout + err).splitlines() if "Vm.kt:" in ln and "、" in ln and not ln.startswith("  - 第")), "")
        check("S9 ①列出清單裡還沒判讀的存活(同一支檔的行號寫在同一行)", "還沒判讀的存活 3 個" in r.stdout + err and "Vm.kt:7、8、9" in rest, f"{r.stdout[-500:]}\n{err[-500:]}")
        r = give([ok2, fix3, four], "b.json")
        check("S9 ②改好再交(含先前記過的原樣)→ rc 0、事件共 3 筆、還沒判讀的剩 1 個", r.returncode == 0 and len(layers()) == 3 and "還沒判讀的存活 1 個" in r.stdout + r.stderr
              and "Vm.kt:9" in r.stdout + r.stderr, f"rc={r.returncode} {len(layers())}\n{r.stdout[-500:]}{r.stderr[-500:]}")
        w = _cpl_layer(root, fake, "--withdraw", _ck_loc(2), "--reason", "判錯層了要重新判一次才行", "--diff", "main..HEAD")
        n1 = len(layers())
        r = give([ok2], "c.json")
        check("S9 撤回之後重交同一份 → 再記一筆", w.returncode == 0 and n1 == 4 and r.returncode == 0 and len(layers()) == 5 and layers()[-1].get("layer") == 3, f"{n1} {len(layers())} {r.stderr[-300:]}")
        big = dict(_CKL_ANS[4], file=_CHOICE_MAIN, fp=_ck_fp(5, n), before="長" * 290, after="長" * 290)
        p = _ckl_write(root, [dict(fix3, after="換成另一種說法"), big], "d.json")
        roots.append(p)
        rc, _o = _ckp_inproc(root, fake, lambda mm: mm.cmd_choice_layer(mm.Env(Path(root) / _KSP_V), result=str(p), list_id=lid), _CHOICE_LAYER_DOC_MAX=1600)
        m, x = _load_lumos_inproc(), {"before": "前", "after": "後"}
        check("S9 文字欄含壞掉的字元 → 退那一筆、講哪一欄(存檔時才不會崩)", m._choice_layer_str_errs(x) == [] and [e.startswith("after 含壞掉的字元") for e in m._choice_layer_str_errs({**x, "after": "後\ud800"})] == [True])
        p.write_text("[" * 1000 + "]" * 1000, encoding="utf-8")
        check("S9 巢狀太深的結果檔 → 讀不到,不丟例外", m._choice_layer_load_result(p) is None)
        check("S9 有一筆判讀檔超過單份上限 → rc 1、只退那一筆、另一筆照記", rc == 1 and len(layers()) == 6 and layers()[-1].get("fp") == _ck_fp(3, n), f"rc={rc} {len(layers())} {layers()[-1:]}")
    finally:
        _ck_cleanup(*(x for x in roots if Path(x).is_dir()))
        for x in roots:
            if Path(x).is_file():
                Path(x).unlink()


_CPL_NOTE_MD = """---
type: system
status: {status}
{about}decisions:
  - id: d1
    content: 比較兩個物件時用全等,同內容不同實例判成不同
    decided: 2026-12-01
    valid: true
---
# {name}

{body}
"""


def _cpl_note(name, body, status="done", about=""):
    return {f"{_KSP_V}/Systems/{name}.md": _CPL_NOTE_MD.format(status=status, name=name, body=body, about=about)}


def _cpl_mention_repo(notes, n=1, extra=None):
    """沒有登記家節點的 Kotlin 假專案:原本的家節點拿掉 about_code、計劃在同一次改動裡也改到(碰得到計劃),notes 是多的系統筆記 → (root, fake, template 結果)。"""
    root, fake = _ck_repo(n, {}, clauses=_CKL_CLAUSES, extra=extra)
    plan = Path(root) / _KSP_V / _CKL_PLAN_REL
    _ckcc_commit(root, {**_cpl_note("選擇", "這篇沒寫到那支檔"), **notes, f"{_KSP_V}/{_CKL_PLAN_REL}": plan.read_text(encoding="utf-8") + "\n4. 比較的結果要寫進紀錄。\n"}, msg="筆記與計劃")
    _cpl_survive(root, fake)
    return root, fake, _cpl_layer(root, fake, "--template", "--diff", "main..HEAD")


def t_choice_layer_mention_notes():
    """[選擇點減輕人工負擔 S10] 沒有登記家節點的檔:改用內文整字寫到檔名的系統筆記(出現次數前 3 篇、作廢的不算、只寫類別名與別的檔名一部分的不算),標「不是登記的家」、
    可信度低;引它判第 2 層收件、列進要問人的題;有家節點只用家節點;同名檔只認完整路徑。Kotlin 與 C# 都走。判準來源:計劃預期值表 S10 列。
    翻紅釘:前面不看整字 → 寫 5 次 MyVm.kt 那篇被附而紅;後面不看整字 → 寫 5 次 Vm.kts 那篇被附而紅;不看狀態 → 作廢那篇而紅;不看次數只照路徑 → 丙擠掉丁而紅;同名檔不看路徑 → 最後那條紅。"""
    import re as _re
    roots = []
    m = _load_lumos_inproc()
    ids = lambda out: _re.findall(r"^### 旁證 Systems/(\S+?)\.md\(", out, _re.MULTILINE)
    try:
        notes = {**_cpl_note("A甲", "Vm.kt 與 `x/Vm.kt`,還有 Vm.kt。"), **_cpl_note("B乙", "Vm.kt、Vm.kt"), **_cpl_note("C丙", "看 Vm.kt"), **_cpl_note("D丁", "Vm.kt " * 6),
                 **_cpl_note("E戊", "類別 Vm 的事"), **_cpl_note("F己", "MyVm.kt 的事。" * 5), **_cpl_note("F辛", "Vm.kts 的事。" * 5), **_cpl_note("G庚", "Vm.kt " * 5, status="superseded")}
        root, fake, t = _cpl_mention_repo(notes)
        roots += [root, fake]
        sec = _ckls_srcsec(t.stdout)
        check("S10 附出現次數最多的 3 篇、照次數排(丁 6 次、甲 3 次、乙 2 次),1 次的丙、只寫類別名的、別的檔名一部分的、作廢的不附", ids(sec) == ["D丁", "A甲", "B乙"], f"{ids(sec)}\n{t.stderr[-400:]}\n{sec[:1500]}")
        check("S10 標題寫不是登記的家、會先問人;各段可信度低;沒有印找不到旁證", sec.count("不是登記的家") >= 3 and "會先問人" in sec and "可信度 高" not in sec and "可信度 低" in sec
              and "找不到系統筆記旁證" not in t.stdout + t.stderr, sec[:1500])
        a2 = dict(_CKL_ANS[2], file=_CHOICE_MAIN, fp=_ck_fp(1, 1), basis=[{"plan": "Systems/A甲.md", "where": "〈決策紀錄〉", "quote": "同內容不同實例判成不同"}])
        ans = _ckl_write(root, [a2])
        rec = _cpl_layer(root, fake, str(ans), "--list", _ckl_lid(t))
        ans.unlink()
        docs = [__import__("json").loads(p.read_text(encoding="utf-8")) for p in (Path(root) / "governance" / "choice-layers").glob("*.json")]
        check("S10 第 2 層引甲的決策 → 收件、判讀檔記 basis_mention 真", rec.returncode == 0 and [d.get("basis_mention") for d in docs] == [True], f"{rec.stderr[-500:]} {docs}")
        cp, at = _cpl_points(root, fake)
        ask = _cpl_asks(cp.stdout)
        check("S10 列進要問人的題、問句寫哪一篇內文提到與引句", len(ask) == 1 and "內文提到這支檔" in ask[0][1] and "A甲" in ask[0][1] and "同內容不同實例判成不同" in ask[0][1], f"{ask}\n{cp.stdout[-1500:]}")
        check("S10 存活那一行的可信度尾巴:內文提到這支檔的筆記、可信度 低", "內文提到這支檔的筆記,不是登記的家,可信度 低" in at.get(_ck_loc(1), ""), at.get(_ck_loc(1), ""))
        got = m._situation_rule_point_gap({"seg": ({"layer": 2, "pending": False, "doc": docs[0]}, None, False)}, None) if docs else {}
        check("S10 寫回時的低可信提示也涵蓋", isinstance(got, dict) and any("可信度低" in x for x in got.get("lines") or []), str(got))
        both = {"plans": ["Projects/P.md"], "basis_mention": True, "basis": [{"plan": "Systems/A.md", "where": "〈摘要〉", "quote": "x"}, {"plan": "commit:" + "a" * 40, "where": "〈提交說明〉", "quote": "y"}]}
        tail = m._choice_layer_src_tail(both)
        check("S10 同時引提交說明時兩種都寫", "提交說明,可信度 低" in tail and "內文提到這支檔的筆記" in tail, tail)
        _ckcc_commit(root, _cpl_note("H家", "這裡管比較", about=f"about_code:\n  - {_CHOICE_MAIN}\n"), msg="登記家節點")
        t = _cpl_layer(root, fake, "--template", "--diff", "main..HEAD", "--redo", _ck_loc(1))
        sec = _ckls_srcsec(t.stdout)
        check("S10 加了家節點之後只剩家節點", ids(sec) == ["H家"] and "不是登記的家" not in sec.split("### 旁證", 1)[-1], f"{ids(sec)}\n{t.stderr[-300:]}")
        notes = {**_cpl_note("A甲", "Vm.kt 出現很多次 Vm.kt Vm.kt"), **_cpl_note("B乙", f"在 `{_CHOICE_MAIN}` 這支"), **_cpl_note("C丙", f"在 other/{_CHOICE_MAIN} 那支")}
        root, fake, t = _cpl_mention_repo(notes, extra={"lib/Vm.kt": "package y\n"})
        roots += [root, fake]
        check("S10 repo 有兩支同名檔 → 只附寫出完整路徑的", ids(_ckls_srcsec(t.stdout)) == ["B乙"], f"{ids(_ckls_srcsec(t.stdout))}\n{t.stderr[-300:]}")
        box = _CsrBox()
        roots.append(box.tmp)
        root, fake = _csr_repo(1)
        roots += [root, fake]
        plan = Path(root) / _KSP_V / _CKL_PLAN_REL
        _ckcc_commit(root, {**_cpl_note("選擇", "這篇沒寫到那支檔"), **_cpl_note("A甲", "看 Vm.cs"), f"{_KSP_V}/{_CKL_PLAN_REL}": plan.read_text(encoding="utf-8") + "\n補一句。\n"}, msg="筆記")
        _csr_ck(root, fake, box, no_merge=True)
        (rc, out, err, _f) = _cs_run(root, fake, lambda mm: mm.cmd_choice_layer(mm.Env(Path(root) / _KSP_V), template=True, diff="main..HEAD"), env=box.env())
        check("S10 C#:內文寫 Vm.cs 的那篇附進材料", rc == 0 and ids(_ckls_srcsec(out)) == ["A甲"], f"rc={rc} {err[-500:]}\n{out[:800]}")
    finally:
        _ck_cleanup(*roots)


def t_choice_layer_no_note_reminder():
    """[選擇點減輕人工負擔 S11] 沒有登記的家節點、也沒有筆記寫到檔名 → 材料與標準錯誤各一行「找不到系統筆記旁證」含那支檔與怎麼補、rc 0;
    登記了家節點但一段都附不出來的也算。判準來源:計劃預期值表 S11 列。翻紅釘:只印標準錯誤 → 材料那條紅;空的家節點不算 → 另案紅。"""
    roots = []
    try:
        root, fake, t = _cpl_mention_repo({})
        roots += [root, fake]
        for name, text in (("材料", _ckls_srcsec(t.stdout)), ("標準錯誤", t.stderr)):
            hit = [ln for ln in text.splitlines() if "找不到系統筆記旁證" in ln]
            check(f"S11 {name}恰好一行含那支檔與怎麼補", len(hit) == 1 and _CHOICE_MAIN in hit[0] and "about_code" in hit[0], f"{hit}\n{text[-600:]}")
        check("S11 出材料照舊 rc 0", t.returncode == 0, f"rc={t.returncode}")
        root, fake, _lid, t, _rec, _a = _ckl_setup(2, {}, record=False)
        roots += [root, fake]
        check("S11 另案:家節點一段都附不出來 → 也提醒", "找不到系統筆記旁證" in t.stderr and "找不到系統筆記旁證" in _ckls_srcsec(t.stdout), t.stderr[-400:])
    finally:
        _ck_cleanup(*roots)


def t_choice_user_said_long_line():
    """[選擇點減輕人工負擔 範圍 1] 找「使用者 日期:「原話」」:一般的認得、不到 4 個實字與未來日期不認;16 萬字沒收尾的引號 5 秒內回來(不限字數時實測 17 秒、平方級)。
    判準來源:計劃〈用詞〉「人確認過的紀錄」①。翻紅釘:拿掉 _CHOICE_SAID_MAX → 長行那條紅。"""
    import time
    m = _load_lumos_inproc()
    check("原話認得、太短與未來日期不認", m._choice_user_said("依據:使用者 2026-12-01:「標題要一直看得到」") and not m._choice_user_said("使用者 2026-12-01:「好」")
          and not m._choice_user_said("使用者 2999-12-01:「標題要一直看得到」"))
    t0 = time.monotonic()
    got = m._choice_user_said("使用者 2026-12-01:「" * 8000)
    check("16 萬字沒收尾的引號 5 秒內回來", not got and time.monotonic() - t0 < 5, f"{time.monotonic() - t0:.1f}s")
    check("日期後面夾「裁」的不認(分不出原話還是轉述),怎麼補那一句有講", not m._choice_user_said("使用者 2026-12-01 裁「標題要一直看得到」") and "中間夾「裁」" in m._CHOICE_CLAUSE_HOW_OK)


def t_choice_clause_ok_sources():
    """[選擇點減輕人工負擔 範圍 1] 條款有沒有人確認過的紀錄,三種來源各一案:①條款那一行、②預期值表那一條的來源欄有使用者日期加原話;③推送閘讀被推版本的治理帳找人裁寫回——
    沒提交的推送時不算、通過預判算,條款文字對不上的不算,欄位型別不對的整筆不算(同 _choice_push_ledger)。判準來源:計劃〈用詞〉「人確認過的紀錄」。
    翻紅釘:不看來源欄 → ②紅;推送閘讀工作目錄 → 沒提交那條紅;不濾型別 → 最後一條紅。"""
    import json as _j
    from types import SimpleNamespace
    m = _load_lumos_inproc()
    rows = "| 條款 | 輸入 | 預期 | 來源 |\n|---|---|---|---|\n| S1 | 開頁 | 顯示輸入框 | 使用者 2026-12-01:「開頁就要看到輸入框」 |\n| S2 | 沒結果 | 空狀態 | 範圍 1 |\n"
    text = "# 選擇_計劃\n\n## 驗收條款\n\n- [S1] 當開頁,系統 應 顯示輸入框 [test:a]\n- [S2] 當沒有結果,系統 應 顯示空狀態 [test:b]\n\n## 預期值表\n\n" + rows
    plan = "Projects/選擇_計劃.md"
    ok = lambda t, cid, evs=(): m._ChoiceClauseOk(lambda p: t if p == plan else None, lambda: list(evs)).ok(plan, cid)
    check("②預期值表來源欄有使用者原話的 S1 算、沒有的 S2 不算、計劃讀不到不算", ok(text, "S1") and not ok(text, "S2") and not m._ChoiceClauseOk(lambda p: None, list).ok(plan, "S1"))
    said = text.replace("空狀態 [test:b]", "空狀態 [test:b] 使用者 2026-12-01:「沒有結果要有提示」")
    check("①條款行有使用者原話的 S2 算", ok(said, "S2"))
    root = Path(tempfile.mkdtemp(prefix="gctl-cpl-"))
    try:
        led = root / "docs" / ".governance-log.jsonl"
        led.parent.mkdir(parents=True)
        led.write_text("", encoding="utf-8")
        git = lambda *a: _ckls_git(root, "-c", "user.name=t", "-c", "user.email=t@example.com", *a)
        git("init", "-q")
        git("add", "-A")
        git("commit", "-qm", "空帳")
        sha = m._clause_sha("- [S2] 當沒有結果,系統 應 顯示空狀態 [test:b]")
        ev = {"ts": "2026-12-10T10:00:00+08:00", "commit": "", "gate": "situation-rule", "kind": "situation-rule", "hard": False, "nodes": [], "note": "人裁", "plan": plan,
              "clause_id": "S2", "clause_text": "x", "clause_sha": sha, "test_name": "b", "origin": "human"}
        ctx = SimpleNamespace(text_of=lambda p: text)

        def at(site, *evs, commit):
            led.write_text("".join(_j.dumps(e, ensure_ascii=False) + "\n" for e in evs), encoding="utf-8")
            if commit:
                git("commit", "-qam", "帳")
            return m._choice_clause_ok_at(root, _lens_sha(root, "HEAD"), ctx, site).ok(plan, "S2")
        check("③人裁寫回還沒提交:推送時不算、通過預判算", not at("push", ev, commit=False) and at("pass", ev, commit=False))
        check("③提交之後推送時算", at("push", ev, commit=True))
        check("③條款文字對不上的不算", not at("push", dict(ev, clause_sha="0" * 64), commit=True))
        check("③欄位型別不對的整筆不算", not at("push", dict(ev, note=5), commit=True))
    finally:
        _ck_cleanup(root)


# ── 細節出處(lumos spec-origin;Projects/標明細節是誰說的_計劃)─────────────────────────────────────────
# 夾具都是自己編的通用例子(點餐、額度),不取自任何真實專案。
_SO_KT = "app/src/test/java/MenuTest.kt"
_SO_KT_MAIN = "app/src/main/java/Menu.kt"
_SO_CS = "tests/LimitTests.cs"


def _so_plan_text(quotes="", claims="", clauses="", table="", created="2026-12-16"):
    """組一份計劃:quotes、claims、clauses 是原文;table 給資料列(不含表頭)。空的那一節整節不寫。"""
    out = f"---\ntype: project\nstatus: doing\ncreated: {created}\n---\n# P\n"
    if quotes:
        out += "\n## 需求原話\n\n" + quotes.strip("\n") + "\n"
    if clauses:
        out += "\n## 驗收條款\n\n" + clauses.strip("\n") + "\n"
    if table:
        out += "\n## 預期值表\n\n| 條款 | 輸入 | 預期 | 來源 |\n|---|---|---|---|\n" + table.strip("\n") + "\n"
    if claims:
        out += "\n## 出處舉證\n\n| 對象 | 誰說的 | 依據 |\n|---|---|---|\n" + claims.strip("\n") + "\n"
    return out


def _so_git(d, *a):
    import subprocess as _sp
    r = _sp.run(["git", "-C", str(d), "-c", "user.email=t@t", "-c", "user.name=t", *a], capture_output=True, text=True)
    if r.returncode != 0:
        raise AssertionError(f"git {a}: {r.stderr}")
    return r.stdout.strip()


def _so_repo(plan, base=None, new=None, branch=True):
    """主線一個提交(base 的檔),分支 feat 上的工作目錄換成 new 的檔(沒提交;值是 None 就刪掉)。回 (root, vault)。"""
    d, v = _clause_repo("gctl-so-")

    def put(files):
        for rel, text in (files or {}).items():
            p = d / rel
            if text is None:
                p.unlink()
                continue
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
    put(base)
    _so_git(d, "checkout", "-q", "-b", "main")
    _so_git(d, "add", "-A")
    _so_git(d, "commit", "-qm", "base", "--no-verify")
    if branch:
        _so_git(d, "checkout", "-q", "-b", "feat")
    (v / "Projects" / "P_計劃.md").write_text(plan, encoding="utf-8")
    put(new)
    return d, v


def _so_json(v, *extra):
    import json as _j
    r = run(v, "spec-origin", "P_計劃", "--json", *extra, expect_rc=0)
    return _j.loads(r.stdout)


def _so_vals(items):
    return [x["value"] for it in items for x in it["values"]]


def _so_kt(*tests, head=""):
    return "import org.junit.Test\nimport org.junit.Assert.assertEquals\n\n" + head + "class MenuTest {\n" + "\n".join(
        f"    @Test\n    fun {n}() {{\n        {b}\n    }}\n" for n, b in tests) + "}\n"


def _so_cs(*tests):
    return "using Xunit;\n\npublic class LimitTests\n{\n" + "\n".join(
        f"    {a}\n    public void {n}({p})\n    {{\n        {b}\n    }}\n" for a, n, p, b in tests) + "}\n"


_SO_Q = "- [Q1] 使用者 2026-12-01\n  > 配料帶標記\n"
_SO_C = "- [S1] 當印配料,系統 應 帶標記 [test:plus]\n"


def t_spec_origin_quotes():
    """[S1] 需求原話讀得出編號、誰、日期、逐字引文;來源像 AI、日期不合、沒引文、編號重複的列成不算原話。判準來源:計劃預期值表 S1 兩列。
    翻紅釘:AI 名字改成子字串比對 → Kai Wang 那條紅;拿掉日期檢查 → 未來日期那條紅。"""
    import shutil
    q = ("- [Q1] 使用者 2026-12-01\n  > 每個配料印一行\n  > 帶標記\n- [Q2] Claude 2026-12-01\n  > 我覺得用 + 比較好\n"
         "- [Q3] 使用者 2026-12-01\n\n- [Q4] Kai Wang 2026-12-01\n  > 上限五十筆\n- [Q5] 使用者 2999-01-01\n  > 未來的話\n"
         "- [Q6] 使用者 2026-12-01\n  > 甲\n- [Q6] 使用者 2026-12-01\n  > 乙\n- [Q7] 代理 2026-12-01\n  > 代理說的\n- [Q8] 使用者 2026-13-01\n  > 月份不對\n")
    d, v = _so_repo(_so_plan_text(quotes=q, clauses=_SO_C))
    try:
        j = _so_json(v)
        got = {x["id"]: x for x in j["quotes"]}
        check("S1 算數的只有 Q1 與 Q4", sorted(got) == ["Q1", "Q4"], str(j["quotes"]))
        check("S1 引文逐字、多行照留", got["Q1"]["text"] == "每個配料印一行\n帶標記" and got["Q1"]["who"] == "使用者" and got["Q1"]["day"] == "2026-12-01", str(got["Q1"]))
        check("S1 名字裡含 ai 的人不會被當成 AI", got["Q4"]["who"] == "Kai Wang", str(got["Q4"]))
        why = {x["id"]: x["why"] for x in j["bad_quotes"]}
        check("S1 不算數的逐筆講原因", set(why) == {"Q2", "Q3", "Q5", "Q6", "Q7", "Q8"} and "AI" in why["Q2"] and "AI" in why["Q7"] and "引用" in why["Q3"]
              and "日期" in why["Q5"] and "日期" in why["Q8"] and "重複" in why["Q6"], str(why))
        r = run(v, "spec-origin", "P_計劃", expect_rc=0)
        check("S1 人讀版也印出不算數的那幾筆", "Q2" in r.stdout and "不算" in r.stdout, r.stdout)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_origin_claims_human():
    """[S2] 沒舉證的條款與預期值表列是 AI 補的;舉證列不合格的逐列講原因、不算數。判準來源:計劃預期值表 S2 兩列。
    翻紅釘:預設狀態改成人說的 → 第一條紅;同一對象寫兩列不擋 → 重複那條紅。"""
    import shutil
    cl = "- [S1] 當印單,系統 應 配料帶標記 [test:a]\n- [S2] 當超過,系統 應 擋下配料 [test:b]\n- [S3] 當重印,系統 應 配料帶標記 [test:c]\n"
    claims = ("| S2 | 人說的 | Q1「配料帶標記」 |\n| S99 | 人說的 | Q1「配料帶標記」 |\n| S3 | 人說的 | Q1「配料帶標記」 |\n| S3 | 人說的 | Q1「帶標記」 |\n"
              "| S1「沒有這一列」 | 人說的 | Q1「配料帶標記」 |\n| S1 | 大概 | Q1「配料帶標記」 |")
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=cl, claims=claims, table="| S1 | 一份加蛋 | 印出 + Egg | 甲乙丙丁 |"))
    try:
        j = _so_json(v)
        check("S2 沒有合格舉證的條款是 AI 補的", j["claims"]["S1"]["state"] == "ai" and j["claims"]["S3"]["state"] == "ai", str(j["claims"]))
        check("S2 ★對照★ 舉證合格的那條不是", j["claims"]["S2"]["state"] == "human", str(j["claims"]["S2"]))
        check("S2 預期值表列沒舉證也是 AI 補的", [x["state"] for x in j["rows"]] == ["ai"], str(j["rows"]))
        why = " / ".join(x["why"] for x in j["claim_problems"])
        check("S2 不合格的舉證列逐列講原因", "S99" in why and "兩列" in why and "沒有這一列" in why and "大概" in why, why)
        r = run(v, "spec-origin", "P_計劃", expect_rc=0)
        check("S2 人讀版把 AI 補的條款標出來", "S1 AI 補的" in r.stdout and "S2 人說的" in r.stdout and "Q1「配料帶標記」" in r.stdout, r.stdout)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_origin_claims_human_values():
    """[S3] 人說的:引句要逐字在那筆原話裡,要核對的具體值也要在引到的原文裡。判準來源:計劃預期值表 S3 各列。
    翻紅釘:值改成子字串比對 → 5 對 50 那條紅;輸入欄的數字也放行 → 50 那列紅;拿掉共用字詞檢查 → 照建議做那條紅。"""
    import shutil
    q = ("- [Q1] 使用者 2026-12-01\n  > 每個配料印一行、帶標記\n- [Q2] 使用者 2026-12-01\n  > 配料前面加「+」\n- [Q3] 使用者 2026-12-01\n  > 每頁 50 筆,共 1\n  > 2 筆\n"
         "- [Q4] 使用者 2026-12-01\n  > 照建議做\n- [Q5] 使用者 2026-12-01\n  > 超過上限要擋\n")
    cl = "\n".join(f"- [S{i}] {b} [test:t{i}]" for i, b in enumerate((
        "當印單,系統 應 在配料前面加「+」", "當印單,系統 應 在配料前面加「+」", "當列表,系統 應 每頁 5 筆", "當超過上限,系統 應 拒絕",
        "當列表,系統 應 在前面加「+」而且每頁 50 筆", "當超過上限,系統 應 擋下", "當引錯,系統 應 在配料前面加「+」", "當引太短,系統 應 擋下",
        "當列表,系統 應 每頁 12 筆", "當列表,系統 應 每頁 50 筆"), 1)) + "\n"
    claims = ("| S1 | 人說的 | Q1「帶標記」 |\n| S2 | 人說的 | Q2「前面加「+」」 |\n| S3 | 人說的 | Q3「每頁 50 筆」 |\n| S4 | 人說的 | Q4「照建議做」 |\n"
              "| S5 | 人說的 | Q2「前面加「+」」; Q3「每頁 50 筆」 |\n| S6 | 人說的 | Q5「超過上限要擋」 |\n| S7 | 人說的 | Q1「前面加「+」」 |\n| S8 | 人說的 | Q5「擋」 |\n"
              "| S9 | 人說的 | Q3「共 12 筆」 |\n| S10 | 人說的 | Q3「每頁 5」 |\n| S2「加蛋」 | 人說的 | Q2「前面加「+」」 |\n| S6「第 51 筆」 | 人說的 | Q5「超過上限要擋」 |")
    tb = "| S2 | 一份加蛋 Egg | + Egg | 甲乙丙丁 |\n| S6 | 第 51 筆,上限 50 | 擋下,上限 50 | 甲乙丙丁 |"
    d, v = _so_repo(_so_plan_text(quotes=q, clauses=cl, claims=claims, table=tb))
    try:
        j = _so_json(v)
        c = j["claims"]
        check("S3 引了原話但裡面沒有「+」→ AI 補的,講缺什麼", c["S1"]["state"] == "ai" and "+" in c["S1"]["why"], str(c["S1"]))
        check("S3 引句裡有「+」→ 人說的", c["S2"]["state"] == "human" and not c["S2"]["no_value"], str(c["S2"]))
        check("S3 每頁 5 筆引每頁 50 筆 → AI 補的,缺 5", c["S3"]["state"] == "ai" and "5" in c["S3"]["why"], str(c["S3"]))
        check("S3 沒有值而引句跟條款沒共用字詞 → AI 補的", c["S4"]["state"] == "ai", str(c["S4"]))
        check("S3 兩個值分在兩筆原話 → 合起來看,人說的", c["S5"]["state"] == "human", str(c["S5"]))
        check("S3 沒有值但共用字詞 → 人說的,標明沒有值可核對", c["S6"]["state"] == "human" and c["S6"]["no_value"], str(c["S6"]))
        check("S3 引句不在那一筆裡 → AI 補的", c["S7"]["state"] == "ai" and "Q1" in c["S7"]["why"], str(c["S7"]))
        check("S3 引句只有一個字 → 不算數", c["S8"]["state"] == "ai", str(c["S8"]))
        check("S3 原話是「共 1 換行 2 筆」,引成 12 → 值照原文切,不算有 12", c["S9"]["state"] == "ai", str(c["S9"]))
        check("S3 引句切在數字中間 → 照原文整段算 50,不是 5", c["S10"]["state"] == "human", str(c["S10"]))
        check("S3 預期值表列的 Egg 照抄輸入 → 人說的;50 只在輸入欄 → AI 補的", [x["state"] for x in j["rows"]] == ["human", "ai"] and "50" in j["rows"][1]["why"], str(j["rows"]))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_origin_claims_before():
    """[S4] 原本就這樣:片段與值要在起點那一版的檔裡;工作目錄才有的不認。判準來源:計劃預期值表 S4 兩列。
    翻紅釘:改讀工作目錄的檔 → 新檔那條紅;不擋 .md → 筆記那條紅。"""
    import shutil
    cl = "- [S1] 當列表,系統 應 上限 50 筆 [test:a]\n- [S2] 當列表,系統 應 上限 50 筆 [test:b]\n- [S3] 當列表,系統 應 上限 60 筆 [test:c]\n- [S4] 當列表,系統 應 上限 50 筆 [test:d]\n- [S5] 當印單,系統 應 加「#」 [test:e]\n"
    claims = ("| S1 | 原本就這樣 | `src/Limit.kt`「limit = 50」 |\n| S2 | 原本就這樣 | `src/New.kt`「limit = 50」 |\n| S3 | 原本就這樣 | `src/Limit.kt`「limit = 50」 |\n"
              "| S4 | 原本就這樣 | `README.md`「limit = 50」 |\n| S5 | 原本就這樣 | `src/Limit.kt`「mark = \"#\"」 |")
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=cl, claims=claims), base={"src/Limit.kt": "val limit = 50\nval mark = \"#\"\n", "README.md": "limit = 50\n"},
                    new={"src/New.kt": "val limit = 50\n"})
    try:
        j = _so_json(v)
        c = j["claims"]
        check("S4 起點那版有片段與值 → 原本就這樣", c["S1"]["state"] == "before", str(c["S1"]))
        check("S4 只在工作目錄的新檔 → AI 補的", c["S2"]["state"] == "ai" and "src/New.kt" in c["S2"]["why"], str(c["S2"]))
        check("S4 片段裡沒有那個值 → AI 補的", c["S3"]["state"] == "ai" and "60" in c["S3"]["why"], str(c["S3"]))
        check("S4 筆記不能當改動前的程式", c["S4"]["state"] == "ai", str(c["S4"]))
        check("S4 靠舊程式對上的符號照算原本就這樣,但仍列在降級段", c["S5"]["state"] == "before" and "#" in _so_vals(j["degraded"]), str((c["S5"], j["degraded"])))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_origin_values_listed():
    """[S5] 測試寫死的值在原話、改動前的檔與測試輸入都找不到 → 列出;固定考題「+」。判準來源:計劃預期值表 S5 各列。
    翻紅釘:拿掉測試輸入那道 → Egg 那條紅;預期位置不看寫死的那邊 → 寫反那條紅;--base 沒傳下去 → 最後一條紅。"""
    import shutil
    roots = []
    try:
        d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), new={_SO_KT: _so_kt(
            ("plus", 'assertEquals("+ Egg", line(item("Egg")))'), ("sum", "assertEquals(7, total(3, 4))\n        assertEquals(2, count())"))})
        roots.append(d)
        j = _so_json(v)
        check("S5 固定考題:Kotlin 預期「+ Egg」→ 列出「+」、不列 Egg", _so_vals(j["ask"]) == ["+"], str(j["ask"]))
        check("S5 Egg 來自測試輸入 → 集中列在那一行", "Egg" in j["from_input"], str(j["from_input"]))
        check("S5 題目帶得出是哪支測試、哪一條條款", j["ask"][0]["tests"] == ["plus"] and j["ask"][0]["clause"] == "S1", str(j["ask"]))
        check("S5 算得出來的 7 與小數字 2 只計數", j["trivial"] == 2, str(j["trivial"]))
        r = run(v, "spec-origin", "P_計劃", expect_rc=0)
        check("S5 人讀版印出題目、還沒有人確認、抓不到什麼", "「+」" in r.stdout and "還沒有人確認" in r.stdout and "抓不到" in r.stdout, r.stdout)
        q = "- [Q1] 使用者 2026-12-01\n  > 超過上限要擋\n"
        d, v = _so_repo(_so_plan_text(quotes=q, clauses="- [S1] 當超過上限,系統 應 擋下 [test:Over]\n"), new={_SO_CS: _so_cs(
            ("[Fact]", "Over", "", 'Assert.Equal("E42", Check(99));'), ("[Fact]", "Flip", "", 'Assert.Equal(Check(99), "E43");'),
            ("[Fact]", "Chain", "", 'Check(99).Should().Be("E44");'), ("[Test]", "That", "", 'Assert.That(Check(99), Is.EqualTo("E45"));'),
            ("[Fact]", "Arrow", "", 'var want = "E46";\n        Assert.Equal(want, Check(99));'))})
        roots.append(d)
        j = _so_json(v)
        every = _so_vals(j["ask"]) + _so_vals(j["rest"])
        check("S5 C# 五種寫法的代號都列出、99 不列", sorted(every) == ["E42", "E43", "E44", "E45", "E46"], str(every))
        d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C))
        roots.append(d)
        m_kt = _so_kt(("印標記", 'assertEquals("E47", line())'), ("`with space`", 'assertEquals("E48", line())'))
        for rel, text in ((_SO_KT, m_kt), ("Shop.Tests/OrderTests.cs", _so_cs(("[Fact]", "Name", "", 'Assert.Equal("林○華 E49", f.Run().Name);'))),
                          ("Shop.Tests/Support/OrderFixture.cs", 'public class OrderFixture { public string Name = "林小華"; }\n')):
            (d / rel).parent.mkdir(parents=True, exist_ok=True)
            (d / rel).write_text(text, encoding="utf-8")
        j = _so_json(v)
        every = _so_vals(j["ask"]) + _so_vals(j["rest"])
        check("S5 中文開頭、沒加反引號的 Kotlin 測試名也認得", "E47" in every and "E48" in every and any("印標記" in x["tests"] for x in j["ask"]), str(j["ask"]) + str(j["unchecked"]))
        check("S5 Xxx.Tests 資料夾裡的共用道具算測試輸入", "林" not in every and "E49" in every and "○" in every, str(every))
        d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), branch=True, new={_SO_KT: _so_kt(("one", 'assertEquals("E51", f())'))})
        roots.append(d)
        _so_git(d, "add", "-A")
        _so_git(d, "commit", "-qm", "c1", "--no-verify")
        c1 = _so_git(d, "rev-parse", "HEAD")
        (d / _SO_KT).write_text(_so_kt(("one", 'assertEquals("E51", f())'), ("two", 'assertEquals("E52", f())')), encoding="utf-8")
        both, last = _so_json(v), _so_json(v, "--base", c1)
        check("S5 --base 指到第一個提交 → 只查之後改的", sorted(_so_vals(both["ask"])) == ["E51", "E52"] and _so_vals(last["ask"]) == ["E52"], str((both["ask"], last["ask"])))
        check("S5 --base 指不到提交 → 回 2", run(v, "spec-origin", "P_計劃", "--base", "nope").returncode == 2, "")
        d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C, claims="| S1 | 原本就這樣 | `a.kt`「配料」 |"), branch=False,
                        new={_SO_KT: _so_kt(("one", 'assertEquals("E51", f())'))})
        roots.append(d)
        _so_git(d, "branch", "-m", "lonely")
        r = run(v, "spec-origin", "P_計劃", expect_rc=0)
        check("S5 起點算不出來 → 印出來、不查測試值、回 0", "起點算不出來" in r.stdout and "E51" not in r.stdout, r.stdout)
    finally:
        for x in roots:
            shutil.rmtree(x, ignore_errors=True)


def t_spec_origin_symbol_in_old_code():
    """[S6] 固定考題「#」:符號只在改動前的檔出現過 → 列在降級段、標還沒有人確認,不可直接放過。判準來源:計劃預期值表 S6;原型漏掉「#」的教訓。
    翻紅釘:符號跟數字一樣找到就放行 → 紅。"""
    import shutil
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), base={_SO_KT_MAIN: 'fun remark(s: String) = "# order " + s + 88\n'},
                    new={_SO_KT_MAIN: 'fun remark(s: String) = "# order " + s + 89\n', _SO_KT: _so_kt(
                        ("plus", 'assertEquals("# less ice", line(item("less ice")))'), ("num", "assertEquals(88, f())"))})
    try:
        j = _so_json(v)
        check("S6 固定考題:「#」在降級段", _so_vals(j["degraded"]) == ["#"] and "#" not in _so_vals(j["ask"]), str(j["degraded"]))
        check("S6 ★對照★ 數字在舊檔出現過 → 不問,集中列一行", "88" in j["from_old"] and "88" not in _so_vals(j["ask"]), str(j["from_old"]))
        r = run(v, "spec-origin", "P_計劃", expect_rc=0)
        seg = r.stdout.split("改動前的程式出現過", 1)[-1]
        check("S6 人讀版標還沒有人確認", "「#」" in seg and "還沒有人確認" in r.stdout, r.stdout)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_origin_unchecked_files():
    """[S7] 沒查到的測試檔、認不出預期值的測試逐檔列原因,不可靜默略過。判準來源:計劃預期值表 S7、〈範圍〉3。
    翻紅釘:別種語言的測試檔不列 → 第一條紅;括號配不平照查 → 第二條紅。"""
    import shutil
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), new={
        "tests/test_x.py": "def t_x():\n    assert f() == 'E77'\n", "app/src/test/java/BadTest.kt": 'class BadTest {\n  @Test fun a() { assertEquals("E78", f() }\n',
        "app/src/test/java/LongTest.kt": "val x = \"" + "a" * 30000 + "\"\n", "app/src/test/java/HelperTest.kt": "class HelperTest { fun x() = 1 }\n",
        "app/src/test/java/BlindTest.kt": _so_kt(("blind", "compare(load(\"a.json\"), f())")), "app/src/test/java/Raw.kt": ""})
    try:
        (d / "app/src/test/java/Raw.kt").write_bytes(b"class R { @Test fun a() { assertEquals(\"\xff\", f()) } }\n")
        j = _so_json(v)
        why = {x["file"].rsplit("/", 1)[-1]: x["why"] for x in j["unchecked"]}
        check("S7 別種語言的測試檔列出來", "Kotlin" in why.get("test_x.py", ""), str(why))
        check("S7 括號配不平列出來", "括號" in why.get("BadTest.kt", ""), str(why))
        check("S7 單行太長、讀不動、認不出測試函式、認不出預期值都列出來", "太長" in why.get("LongTest.kt", "") and "UTF-8" in why.get("Raw.kt", "")
              and "測試函式" in why.get("HelperTest.kt", "") and "blind" in why.get("BlindTest.kt", ""), str(why))
        r = run(v, "spec-origin", "P_計劃", expect_rc=0)
        (d / "app/src/test/java/OddTest.kt").write_text('class OddTest {\n  @Test fun ok() { assertEquals("E79", f()) }\n  @Test val odd = 3\n}\n', encoding="utf-8")
        why = {x["file"].rsplit("/", 1)[-1]: x["why"] for x in _so_json(v)["unchecked"]}
        check("S7 有測試標註卻對不到測試函式 → 列出個數,不會無聲消失", "1 個測試標註" in why.get("OddTest.kt", ""), str(why))
        wide = "\n    ".join(["[Theory]"] + [f'[InlineData({i}, "E{i}")]' for i in range(129)])
        (d / _SO_CS).parent.mkdir(parents=True, exist_ok=True)
        (d / _SO_CS).write_text(_so_cs((wide, "Wide", "int n, string expected", "Assert.Equal(expected, Check(n));")), encoding="utf-8")
        why = {x["file"]: x["why"] for x in _so_json(v)["unchecked"]}
        check("S7 資料列多到認不得的參數化測試 → 列成沒查,不會無聲消失", "1 個測試標註" in why.get(_SO_CS, ""), str(why))
        check("S7 人讀版也列", "test_x.py" in r.stdout and "BadTest.kt" in r.stdout and "沒查" in r.stdout, r.stdout)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_origin_large_input():
    """[S8] 2 萬支測試的檔、巢狀 2 萬層的斷言、一大段中文與符號:各在 20 秒內做完、不丟例外。判準來源:計劃預期值表 S8。
    翻紅釘:逐值重掃整份舊檔(拿掉集合查找)或配括號改成逐個往後掃 → 逾時那幾條紅。"""
    import shutil, time as _t
    roots = []
    m = _load_lumos_inproc()
    t0 = _t.monotonic()
    bad = m._so_quotes("## 需求原話\n- [Q1] a" + " " * 100000 + "b\n  > 甲乙\n- [Q2] " + "a 2026-12-01 " * 10000 + "\n  > 甲乙\n")
    none = [m._so_basis_parse(x) for x in ("Q1「" + "」 " * 100000, "Q1「a」" + " " * 100000 + "x")]
    check("S8 原話行與依據格夾很長的空白或重複 → 列成不算,不會越比越慢", len(bad[2]) == 2 and none == [None, None] and _t.monotonic() - t0 < 20, f"{_t.monotonic() - t0:.1f}s")
    many = "import org.junit.Test\nclass A {\n" + "".join(f'  @Test fun t{i}() {{ assertEquals("E{i}x", f({i + 10})) }}\n' for i in range(20000)) + "}\n"
    cs_many = "using Xunit;\npublic class A {\n" + "".join(f'  [Fact] public void T{i}() {{ Assert.Equal("E{i}x", F({i + 10})); }}\n' for i in range(20000)) + "}\n"
    deep = "(" * 20000 + '"E9"' + ")" * 20000
    deep = "\n".join(deep[i:i + 9000] for i in range(0, len(deep), 9000))
    cases = {"kt 兩萬支": (_SO_KT, many, "E1x"), "cs 兩萬支": (_SO_CS, cs_many, "E1x"),
             "kt 兩萬層": (_SO_KT, _so_kt(("plus", f"assertEquals({deep}, f())")), "E9"),
             "cs 兩萬層": (_SO_CS, _so_cs(("[Fact]", "Deep", "", f"Assert.Equal({deep}, F());")), "E9")}
    try:
        for nm, (rel, text, want) in cases.items():
            old = {_SO_KT_MAIN: "".join(f'val a{i} = "舊 {i * 7} x{i}"\n' for i in range(20000))}
            d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), base=old, new={rel: text, _SO_KT_MAIN: "val a = 1\n"})
            roots.append(d)
            t0 = _t.monotonic()
            j = _so_json(v)
            dt = _t.monotonic() - t0
            check(f"S8 {nm}:20 秒內做完", dt < 20, f"{dt:.1f}s")
            check(f"S8 {nm}:真的查了", want in _so_vals(j["ask"]) + _so_vals(j["rest"]), str(j["unchecked"])[:300] + str(j["ask"])[:300])
    finally:
        for x in roots:
            shutil.rmtree(x, ignore_errors=True)


def t_spec_origin_top_five():
    """[S9] 超過五題 → 先問五題、其餘逐條列出;每個地方先一題,再照符號、數字、中文片段、英數詞排;同一批字串的值併一題。判準來源:計劃預期值表 S9 兩列。
    翻紅釘:拿掉每處先一題 → 第二條紅;種類順序對調 → 第一條紅;不併題 → 最後一條紅。"""
    import shutil
    body = [("a", 'assertEquals("E1x ※", f())\n        assertEquals("◎", f())')] + [(f"n{i}", f"assertEquals({900 + i}, f())") for i in range(4)] + [("w", 'assertEquals("E2x", f())'), ("z", 'assertEquals("查無", f())')]
    roots = []
    try:
        d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), new={_SO_KT: _so_kt(*body)})
        roots.append(d)
        j = _so_json(v)
        check("S9 問五題:每支先一題,符號在前、再來數字", [_so_vals([x]) for x in j["ask"]] == [["※", "E1x"], ["900"], ["901"], ["902"], ["903"]], str(j["ask"]))
        check("S9 其餘照列:中文片段、英數詞、第二題", [_so_vals([x]) for x in j["rest"]] == [["查無"], ["E2x"], ["◎"]], str(j["rest"]))
        r = run(v, "spec-origin", "P_計劃", expect_rc=0)
        check("S9 人讀版其餘的也印出來", "「查無」" in r.stdout and "「◎」" in r.stdout, r.stdout)
        d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), new={_SO_KT: _so_kt(("a", 'assertEquals("※ a &", f("a"))'), ("b", 'assertEquals("※ b &", f("b"))'))})
        roots.append(d)
        j = _so_json(v)
        check("S9 總是一起出現的兩個符號併成一題", len(j["ask"]) == 1 and sorted(_so_vals(j["ask"])) == ["&", "※"] and j["ask"][0]["tests"] == ["a", "b"], str(j["ask"]))
    finally:
        for x in roots:
            shutil.rmtree(x, ignore_errors=True)


def t_spec_origin_print_cap():
    """[S7] 人讀版帶 --all 時每段最多印 200 條,超過的講明還有幾條、去哪看全部;--json 一條不少。判準來源:計劃〈範圍〉4「不可靜默略過」。
    翻紅釘:拿掉上限 → 行數那條紅;截掉卻不講 → 「另有」那條紅。"""
    import shutil
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), new={_SO_KT: _so_kt(*((f"t{i}", f'assertEquals("E{i}x", f())') for i in range(260)))})
    try:
        r = run(v, "spec-origin", "P_計劃", "--all", expect_rc=0)
        j = _so_json(v)
        check("S7 --json 一條不少", len(j["ask"]) + len(j["rest"]) == 260, f"{len(j['ask'])}+{len(j['rest'])}")
        check("S7 人讀版截短時講明還有幾條", f"另有 {len(j['rest']) - 200} 條沒印" in r.stdout and "--json" in r.stdout, r.stdout[-600:])
        listed = [x for x in r.stdout.splitlines() if x.startswith("  v-")]
        check("S7 人讀版其餘那段剛好印 200 條", len(listed) == 200, str(len(listed)))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_origin_answer():
    """[S10] 回答寫回〈需求原話〉;照這樣的值不再問、條款可以引用它;另有說法時被問的值不算;會動到條款定義、題號不對、來源像 AI 就不寫。
    判準來源:計劃預期值表 S10 各列。翻紅釘:另有說法也把被問的值算進去 → 第三段紅;不比條款定義 → [S1] 那條紅。"""
    import shutil
    roots = []
    cl = "- [S1] 當印配料,系統 應 在前面加「+」 [test:plus]\n"

    def make(quotes, claims=""):
        d, v = _so_repo(_so_plan_text(quotes=quotes, clauses=cl, claims=claims), new={_SO_KT: _so_kt(("plus", 'assertEquals("+ Egg", line(item("Egg")))'))})
        roots.append(d)
        return d, v, v / "Projects" / "P_計劃.md"
    try:
        d, v, p = make(_SO_Q)
        qid = _so_json(v)["ask"][0]["id"]
        check("S10 題號的樣子", re.fullmatch(r"v-[0-9a-f]{8}", qid) is not None, qid)
        before = p.read_text(encoding="utf-8")
        for nm, args in (("原話裡有 [S1]", (qid, "--quote", "[S1] 照舊")), ("題號不存在", ("v-00000000", "--quote", "可以啊")), ("來源像 AI", (qid, "--quote", "可以啊", "--who", "Claude")),
                         ("原話太短", (qid, "--quote", "好"))):
            r = run(v, "spec-origin", "P_計劃", "--answer", *args)
            check(f"S10 {nm} → 回 2、講原因、計劃不動", r.returncode == 2 and "擋下" in r.stderr and p.read_text(encoding="utf-8") == before, f"rc={r.returncode} {r.stderr}")
        check("S10 有 --quote 沒有 --answer → 回 2", run(v, "spec-origin", "P_計劃", "--quote", "可以啊").returncode == 2, "")
        r = run(v, "spec-origin", "P_計劃", "--answer", qid, "--quote", "可以", "--as-is", expect_rc=0)
        t = p.read_text(encoding="utf-8")
        check("S10 照這樣 → 多一筆 Q2,原話照抄、記下值", f" 答 {qid} 照這樣「+」\n  > 可以\n" in t and "- [Q2] 使用者 20" in t, t)
        check("S10 提醒已凍結送審的要重凍", "凍結" in r.stdout, r.stdout)
        j = _so_json(v)
        check("S10 重跑不再問「+」", "+" not in _so_vals(j["ask"] + j["rest"] + j["degraded"]), str(j["ask"]))
        check("S10 條款還沒引用這筆 → 仍是 AI 補的", j["claims"]["S1"]["state"] == "ai", str(j["claims"]))
        p.write_text(t + "\n## 出處舉證\n\n| 對象 | 誰說的 | 依據 |\n|---|---|---|\n| S1 | 人說的 | Q2「可以」 |\n", encoding="utf-8")
        check("S10 條款引用這筆照這樣的回答 → 人說的", _so_json(v)["claims"]["S1"]["state"] == "human", "")
        d, v, p = make("")
        run(v, "spec-origin", "P_計劃", "--answer", qid, "--quote", "不要 +,改成 ※", expect_rc=0)
        t = p.read_text(encoding="utf-8")
        check("S10 沒有那一節 → 補在第一個二級標題前面,編號從 1 起", t.index("## 需求原話") < t.index("## 驗收條款") and "- [Q1] 使用者" in t and "另有說法「+」" in t, t)
        (d / _SO_KT).write_text(_so_kt(("plus", 'assertEquals("+ Egg", line(item("Egg")))'), ("star", 'assertEquals("※ Egg", line(item("Egg")))')), encoding="utf-8")
        j = _so_json(v)
        check("S10 另有說法 → 「+」仍列出、「※」算人說的", _so_vals(j["ask"]) == ["+"], str(j["ask"]))
        run(v, "spec-origin", "P_計劃", "--answer", qid, "--quote", "還是用原本的", "--as-is", expect_rc=0)
        check("S10 同一個值答過兩次 → 以後面那筆為準", _so_json(v)["ask"] == [], "")
        r = run(v, "spec-origin", "P_計劃", "--answer", "v-00000000", "--quote", "刪除 可以", "--as-is")
        check("S10 沒有題目時也照樣擋不存在的題號", r.returncode == 2, r.stderr)
    finally:
        for x in roots:
            shutil.rmtree(x, ignore_errors=True)


def t_spec_origin_provisional():
    """[S11] 測試裡有沒出處或降級的值,或它綁的條款是 AI 補的 → 暫定。判準來源:計劃預期值表 S11、〈範圍〉5。
    翻紅釘:拿掉綁條款那一半 → 第一條紅;降級的不算 → 第三條紅;全部都標 → ★對照★那條紅。"""
    import shutil
    cl = "- [S1] 當印單,系統 應 印一行 [test:bound]\n- [S2] 當印配料,系統 應 帶標記 [test:said]\n- [S3] 當印備註,系統 應 帶標記 [test:hash]\n- [S4] 當匯出,系統 應 帶標記 [test:py_only]\n"
    claims = "| S2 | 人說的 | Q1「配料帶標記」 |\n| S3 | 人說的 | Q1「帶標記」 |"
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=cl, claims=claims), base={_SO_KT_MAIN: 'val r = "# a"\n'}, new={_SO_KT_MAIN: 'val r = "# b"\n', _SO_KT: _so_kt(
        ("bound", 'assertEquals("Egg", f("Egg"))'), ("said", 'assertEquals("Egg", f("Egg"))'), ("hash", 'assertEquals("# Egg", f("Egg"))'), ("free", 'assertEquals("E61", f())'))})
    try:
        j = _so_json(v)
        pv = {x["test"]: " ".join(x["why"]) for x in j["provisional"]}
        check("S11 值都有出處、條款沒舉證 → 暫定,原因是條款", "S1" in pv.get("bound", ""), str(pv))
        check("S11 ★對照★ 值與條款都有出處 → 不標", "said" not in pv, str(pv))
        check("S11 降級的值也算 → 暫定", "#" in pv.get("hash", ""), str(pv))
        check("S11 沒綁條款但值沒出處 → 暫定", "E61" in pv.get("free", ""), str(pv))
        check("S11 條款綁的測試不在這次改到的檔 → 照條款標", "S4" in pv.get("py_only", ""), str(pv))
        r = run(v, "spec-origin", "P_計劃", expect_rc=0)
        check("S11 人讀版列出暫定", "暫定" in r.stdout and "bound" in r.stdout, r.stdout)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_origin_gate_rc_unchanged():
    """[S12] 規格閘與 spec-trace 多印出處摘要:回傳碼跟沒有這段摘要時一樣,算不出來時只印一行。判準來源:計劃預期值表 S12。
    翻紅釘:摘要丟例外沒接住 → 最後兩條紅。本來回 0 的計劃另由 t_spec_origin_rc_zero_stays_zero 守。"""
    import shutil, json as _j, io, contextlib
    cl = "- [S1] 當印配料,系統 應 帶標記 [test:t_ok]\n- [S2] 當印單,系統 應 印一行\n"
    roots = []
    try:
        rcs = {}
        for nm, kw in (("有", {"quotes": _SO_Q}), ("沒有", {})):
            d, v = _so_repo(_so_plan_text(clauses=cl, **kw))
            roots.append(d)
            a, b, c = run(v, "spec-gate", "P_計劃", "--no-run"), run(v, "spec-trace", "P_計劃"), run(v, "spec-trace", "P_計劃", "--json")
            rcs[nm] = (a.returncode, b.returncode, c.returncode)
            if nm == "有":
                check("S12 規格閘多一行摘要", a.stdout.count("[spec-gate] 細節出處:") == 1 and "AI 補的 2" in a.stdout, a.stdout)
                check("S12 spec-trace 每條印出處,綁了測試的講暫定", "出處:AI 補的,測試暫定" in b.stdout and b.stdout.count("出處:") == 2, b.stdout)
                o = _j.loads(c.stdout)["origin"]
                check("S12 spec-trace --json 整份還是 JSON,多 origin 欄", o["S1"] == {"state": "ai", "provisional": True} and o["S2"] == {"state": "ai", "provisional": False}, str(o))
        check("S12 兩支指令的回傳碼跟沒有出處節時一樣", rcs["有"] == rcs["沒有"], str(rcs))
        m = _load_lumos_inproc()
        keep = m._so_quotes

        def boom(*_a, **_k):
            raise RuntimeError("壞掉")
        try:
            m._so_quotes = boom
            env = m.Env(Path(roots[0]) / "docs" / "x-knowledge")
            for nm, call, want in (("規格閘", lambda: m.cmd_spec_gate(env, "P_計劃", no_run=True), rcs["有"][0]), ("spec-trace", lambda: m.cmd_spec_trace(env, "P_計劃"), rcs["有"][1])):
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
                    rc = call()
                lines = [x for x in buf.getvalue().splitlines() if "算不出來" in x and "出處" in x]
                check(f"S12 {nm}算不出來 → 只印一行、回傳碼不變", rc == want and len(lines) == 1, f"rc={rc} 要 {want} {lines}")
        finally:
            m._so_quotes = keep
    finally:
        for x in roots:
            shutil.rmtree(x, ignore_errors=True)


def t_spec_origin_tokens():
    """[S13] 文字拆成具體值:四種互斥、整段相等;條款標記、標點、中文詞裡的數字字不算。判準來源:計劃〈用詞〉與預期值表 S13。
    翻紅釘:標點集合多放 # 或 + → 紅;中文數字不看量詞 → 紅;條款標記沒剝 → 紅。"""
    m = _load_lumos_inproc()
    at = m._so_atoms
    got = at("C++ 統一顯示十分清楚,每頁五十筆")
    check("S13 數字只有 50", [x for k, x in got if k == "num"] == ["50"], str(got))
    check("S13 符號是「++」不是「+」", [x for k, x in got if k == "sym"] == ["++"], str(got))
    for s, want in (("# + ※ * % $", ["#", "+", "※", "*", "%", "$"]), ("，。、；：！？（）「」『』〈〉《》【】…—-.,;:!?()[]{}'\"`", []), ("＋", ["+"])):
        check(f"S13 符號:{s[:12]}", [x for k, x in at(s) if k == "sym"] == want, str(at(s)))
    for s, want in (("1_000", "1000"), ("1000L", "1000"), ("0xFF", "255"), ("5.0", "5"), ("\uff15\uff10", "50"), ("50m", "50"), ("兩個", "2"), ("二十一筆", "21"), ("10", "10"), ("0.50", "0.5"), ("053", "053")):
        check(f"S13 數字 {s} → {want}", [x for k, x in at(s) if k == "num"] == [want], str(at(s)))
    check("S13 英數詞不拆成數字", at("E42 v2") == [("word", "E42"), ("word", "v2")], str(at("E42 v2")))
    pr = [x for _k, x in m._so_prose_values(m._clause_body_of("- [S1] [scope:2] 當有 Kotlin,spec-origin 應 回 E42,最多 5 題,印「查無 +」 [test:t_a1]"))]
    check("S13 條款的值:標記、普通英文字不算;數字、代號、引號裡的算", sorted(pr) == sorted(["E42", "5", "查無", "+"]), str(pr))

    def ev(s, cs=False):
        return [x for _k, x, _l in m._so_expr_values(s, cs)]
    check("S13 字串先還原跳脫", ev('"+ Egg\\n"') == ["+", "Egg"] and ev('"\\u2192"') == ["→"], str((ev('"+ Egg\\n"'), ev('"\\u2192"'))))
    check("S13 Kotlin 樣板變數不算值", ev('"$name: ${x.y} E5"') == ["E5"], str(ev('"$name: ${x.y} E5"')))
    check("S13 C# 內插與逐字字串", ev('$"{x} E5 {y:N2}"', True) == ["E5"] and ev('@"a\\n"', True) == ["a", "\\", "n"], str((ev('$"{x} E5 {y:N2}"', True), ev('@"a\\n"', True))))


def t_spec_origin_only_changed_asserts():
    """[S14] 測試檔改名或只改一行 → 只查新增或改過的斷言。判準來源:計劃預期值表 S14。
    翻紅釘:整支函式都查 → 第一條紅;只跟同路徑的舊檔比 → 改名那條紅;變數的值改了沒算進斷言 → 最後一條紅。"""
    import shutil
    old = _so_kt(("a", 'assertEquals("# a1x", f())\n        assertEquals("◎", f())'), ("b", 'val want = "E71"\n        assertEquals(want, f())'))
    roots = []
    try:
        d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), base={_SO_KT: old}, new={_SO_KT: old.replace('"◎"', '"※"')})
        roots.append(d)
        j = _so_json(v)
        check("S14 只改一行 → 只列那一行的值", _so_vals(j["ask"] + j["rest"] + j["degraded"]) == ["※"], str(j["ask"]) + str(j["degraded"]))
        d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), base={_SO_KT: old},
                        new={_SO_KT: None, "app/src/test/java/other/MovedTest.kt": old.replace('"◎"', '"※"').replace("MenuTest", "MovedTest")})
        roots.append(d)
        j = _so_json(v)
        check("S14 改名加改一行 → 還是只列那一行的值", _so_vals(j["ask"] + j["rest"] + j["degraded"]) == ["※"], str(j["ask"]) + str(j["degraded"]))
        d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), base={_SO_KT: old}, new={_SO_KT: old.replace('"E71"', '"E72"')})
        roots.append(d)
        j = _so_json(v)
        check("S14 斷言沒變、變數裡的預期值改了 → 照列", _so_vals(j["ask"]) == ["E72"], str(j["ask"]))
    finally:
        for x in roots:
            shutil.rmtree(x, ignore_errors=True)


def t_spec_origin_param_rows():
    """[S15] 預期值寫在參數化測試的標註裡 → 照參數位置分出預期值與輸入;只多一列也查得到。判準來源:計劃預期值表 S15。
    翻紅釘:標註裡的值全當預期 → 99 那條紅;標註不看 → 第一條紅;舊的資料列也查 → 多一列那條紅。"""
    import shutil
    roots = []
    ann = '[Theory]\n    [InlineData(99, "E42")]'
    body = "Assert.Equal(expected, Check(n));"
    try:
        d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), new={_SO_CS: _so_cs((ann, "Over", "int n, string expected", body), (
            '[TestCase(98, ExpectedResult = "E43")]', "Ret", "int n", "return Check(n);"))})
        roots.append(d)
        j = _so_json(v)
        check("S15 C# 資料列:列出 E42 與 E43,99、98 是輸入", sorted(_so_vals(j["ask"])) == ["E42", "E43"], str(j["ask"]))
        d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), base={_SO_CS: _so_cs((ann, "Over", "int n, string expected", body))},
                        new={_SO_CS: _so_cs((ann + '\n    [InlineData(97, "E44")]', "Over", "int n, string expected", body))})
        roots.append(d)
        j = _so_json(v)
        check("S15 只多一列資料 → 只列新的那個值", _so_vals(j["ask"]) == ["E44"], str(j["ask"]))
        kt = ('import org.junit.jupiter.params.ParameterizedTest\nclass T {\n    @ParameterizedTest\n    @CsvSource("96, E45", "95, E46")\n'
              '    fun over(n: Int, expected: String) {\n        assertEquals(expected, check(n))\n    }\n}\n')
        d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), new={_SO_KT: kt})
        roots.append(d)
        j = _so_json(v)
        check("S15 Kotlin 的 CsvSource:列出 E45、E46,96 是輸入", sorted(_so_vals(j["ask"])) == ["E45", "E46"], str(j["ask"]))
    finally:
        for x in roots:
            shutil.rmtree(x, ignore_errors=True)


def t_spec_origin_plans_without_sections():
    """[S16] 沒有兩個新節的計劃:spec-trace 輸出不變;規格閘只對新計劃印一行提醒。判準來源:計劃預期值表 S16。
    翻紅釘:不看日期就印 → 舊計劃那條紅;spec-trace 一律印 → 第一條紅。"""
    import shutil, json as _j
    cl = "- [S1] 當印配料,系統 應 帶標記 [test:t_ok]\n"
    roots = []
    try:
        for created, want in (("2026-12-01", 0), ("2026-12-16", 1)):
            d, v = _so_repo(_so_plan_text(clauses=cl, created=created))
            roots.append(d)
            _so_git(d, "add", "-A")
            import subprocess as _sp
            env = {**os.environ, "GIT_AUTHOR_DATE": created + "T12:00:00", "GIT_COMMITTER_DATE": created + "T12:00:00"}
            _sp.run(["git", "-C", str(d), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "p", "--no-verify"], env=env, capture_output=True, check=True)
            t = run(v, "spec-trace", "P_計劃").stdout
            check(f"S16 {created}:spec-trace 沒有出處字樣", "出處" not in t and "origin" not in _j.loads(run(v, "spec-trace", "P_計劃", "--json").stdout), t)
            g = run(v, "spec-gate", "P_計劃", "--no-run").stdout
            check(f"S16 {created}:規格閘的提醒 {want} 行", g.count("[spec-gate] 細節出處:") == want, g)
            if want:
                check("S16 提醒講要放原話", "需求原話" in g.split("[spec-gate] 細節出處:")[1].splitlines()[0], g)
        keep = os.environ.get("LUMOS_SPEC_ORIGIN_SINCE")
        os.environ["LUMOS_SPEC_ORIGIN_SINCE"] = "9999-12-31"
        try:
            g = run(v, "spec-gate", "P_計劃", "--no-run")
            check("S16 生效日可以用環境變數覆寫,而且覆寫時有講", "[spec-gate] 細節出處:" not in g.stdout and "LUMOS_SPEC_ORIGIN_SINCE" in g.stderr, g.stdout + g.stderr)
        finally:
            os.environ.pop("LUMOS_SPEC_ORIGIN_SINCE", None)
            if keep is not None:
                os.environ["LUMOS_SPEC_ORIGIN_SINCE"] = keep
    finally:
        for x in roots:
            shutil.rmtree(x, ignore_errors=True)


def t_spec_origin_number_forms():
    """[S13] 同一個數字的不同寫法算同一個值:中文百千萬、千分位、負號、科學記號、二進位。判準來源:計劃〈用詞〉「數字」與代碼審第 1 輪四席的重現。
    翻紅釘:中文數字只認到九十九 → 一百那幾條紅;千分位不併 → 1,000 那條紅;程式裡的逗號也併 → 清單那條紅;負號丟掉 → -5 那條紅。"""
    import shutil
    m = _load_lumos_inproc()

    def nums(s, spoken=True):
        return [x for k, x in m._so_atoms(s, spoken) if k == "num"]
    for s, want in (("一百筆", ["100"]), ("三百筆", ["300"]), ("兩千元", ["2000"]), ("一萬次", ["10000"]), ("二百五十筆", ["250"]), ("一百零五筆", ["105"]),
                    ("一千二百三十四筆", ["1234"]), ("十五分鐘", ["15"]), ("1,000 筆", ["1000"]), ("1,234,567 元", ["1234567"]), ("每日 1,000,每月 2,000 筆", ["1000", "2000"]), ("清單 1,000,50", ["1", "000", "50"]), ("1萬筆", ["10000"]),
                    ("-5 度", ["-5"]), ("3-5 筆", ["3", "5"]), ("1e10", ["10000000000"]), ("1.5e-3", ["0.0015"]), ("2.5E7", ["25000000"]), ("0b101101", ["45"]),
                    ("統一處理", []), ("萬一次數不對", []), ("二〇二六年", []), ("十分清楚", []), ("一筆", ["1"])):
        check(f"S13 數字寫法 {s} → {want}", nums(s) == want, str(m._so_atoms(s, True)))
    check("S13 條款與測試那邊的「一筆」不當成寫死的 1", nums("一筆", False) == [], str(nums("一筆", False)))
    for q in ("分鐘", "小時", *"筆個次行題頁秒天位字元支檔列層倍種組張份件折"):
        check(f"S13 量詞「{q}」前面的中文數字算數", nums(f"共三{q}", False) == ["3"], str(m._so_atoms(f"共三{q}")))

    def ev(s, cs=False):
        return [x for _k, x, _l in m._so_expr_values(s, cs)]
    check("S13 程式裡用逗號隔開的數字不併成一個", ev("listOf(1,100,200)") == ["1", "100", "200"], str(ev("listOf(1,100,200)")))
    check("S13 C# 的 \\x41 與 \\U 跳脫還原、代理對合成一個字", ev('"\\x41 E5"', True) == ["A", "E5"] and ev('"\\uD83D\\uDE00"') == ["😀"], str((ev('"\\x41 E5"', True), ev('"\\uD83D\\uDE00"').__repr__())))
    q = "- [Q1] 使用者 2026-12-01\n  > 單次上限一百筆,每日上限 1,000 筆\n"
    d, v = _so_repo(_so_plan_text(quotes=q, clauses="- [S1] 當超過,系統 應 擋下 [test:a]\n"), new={
        _SO_KT: _so_kt(("a", "assertEquals(100, f())\n        assertEquals(1000, f())\n        assertEquals(300, f())")),
        _SO_CS: _so_cs(("[Fact]", "Bits", "", "Assert.Equal(0b101101, G());"), ("[Fact]", "Sci", "", "Assert.Equal(1e10, G());"))})
    try:
        j = _so_json(v)
        check("S13 人說過一百與 1,000 → 100、1000 不問;沒說過的 300、45、10000000000 照列",
              sorted(_so_vals(j["ask"] + j["rest"])) == ["10000000000", "300", "45"], str(j["ask"]))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_origin_boilerplate_words():
    """[S3] 條款沒有具體值時,「系統、應、當」這種每條都有的句式用字不算共用字詞。判準來源:計劃〈範圍〉2;代碼審第 1 輪正確性席的重現。
    翻紅釘:不剝句式用字 → S1 那條紅;連內容字一起剝掉 → 對照那條紅。"""
    import shutil
    q = "- [Q1] 使用者 2026-12-01\n  > 系統應該要穩定\n- [Q2] 使用者 2026-12-01\n  > 超時就重試\n"
    cl = "- [S1] 當超時,系統 應 重試 [test:a]\n- [S2] 當超時,系統 應 重試 [test:b]\n"
    d, v = _so_repo(_so_plan_text(quotes=q, clauses=cl, claims="| S1 | 人說的 | Q1「系統應該要穩定」 |\n| S2 | 人說的 | Q2「超時就重試」 |"))
    try:
        c = _so_json(v)["claims"]
        check("S3 只共用「系統」兩字 → 還是 AI 補的", c["S1"]["state"] == "ai" and "共用" in c["S1"]["why"], str(c["S1"]))
        check("S3 ★對照★ 共用內容字 → 人說的", c["S2"]["state"] == "human", str(c["S2"]))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_origin_unknown_asserts():
    """[S7] 一支測試裡有認得的斷言,也要把認不得的斷言寫法逐條算進沒查;那裡面的值也不能拿來當測試輸入。判準來源:計劃〈範圍〉3;代碼審第 1 輪邊界席的重現。
    翻紅釘:只看整支測試有沒有認得的值 → 前兩條紅;認不得的斷言照當輸入 → 第三條紅;沒有值的也列 → 對照那條紅。"""
    import shutil
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), new={
        _SO_KT: _so_kt(("mixed", 'assertEquals(7, total(3, 4))\n        check(f() == "E301")\n        require(g() == "E302")\n        expect(h()).toBe("E303")'),
                       ("shadow", 'assertEquals("E304", f())\n        checkCode("E304")'), ("plain", "assertEquals(7, total(3, 4))\n        check(ready())\n        order.checkIn(3)")),
        _SO_CS: _so_cs(("[Fact]", "Mixed", "", 'Assert.Equal(7, Total(3, 4));\n        Check("E308");\n        Expect(F()).To.Equal("E309");'))})
    try:
        j = _so_json(v)
        why = {x["file"]: x["why"] for x in j["unchecked"]}
        check("S7 Kotlin 認不得的斷言逐條算、講是哪支測試", "4 處" in why.get(_SO_KT, "") and "mixed" in why[_SO_KT] and "shadow" in why[_SO_KT], str(why))
        check("S7 C# 也一樣", "2 處" in why.get(_SO_CS, "") and "Mixed" in why[_SO_CS], str(why))
        check("S7 認不得的斷言裡的值不能當輸入放過別的斷言", "E304" in _so_vals(j["ask"] + j["rest"]), str(j["ask"]) + str(j["from_input"]))
        check("S7 ★對照★ 沒有寫死值的 check、物件的方法不列", "plain" not in why.get(_SO_KT, ""), str(why))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_origin_expected_side():
    """[S5] 分得出哪邊是預期值、哪邊是測試輸入:比較式、InRange、具名參數、例外訊息、同一個變數兩邊都用。判準來源:計劃〈範圍〉3;代碼審第 1 輪正確性席與通才席的重現。
    翻紅釘:比較式整段當預期 → 15 那條紅;不認具名參數 → 99 那條紅;不看例外訊息 → E55 那條紅;變數一律當預期 → abc77 那條紅。"""
    import shutil
    roots = []
    try:
        d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), new={
            _SO_KT: _so_kt(("flip", "assertTrue(calc(15) == 31)"), ("named", "assertEquals(actual = calc(18), expected = 99)"),
                           ("same", 'val id = "abc77"\n        val r = svc.get(id)\n        assertEquals(id, r.id)'), ("want", 'val w = "E56"\n        assertEquals(w, f())')),
            _SO_CS: _so_cs(("[Fact]", "Flip", "", "Assert.True(Calc(16) == 52 && Calc(17) == 64);"), ("[Fact]", "Range", "", "Assert.InRange(Calc(19), 41, 42);"),
                           ("[Fact]", "Named", "", "Assert.Equal(actual: Calc(21), expected: 44);"),
                           ("[Fact]", "Msg", "", 'act.Should().Throw<E>().WithMessage("E55");'), ("[Fact]", "And", "", 'x.Should().NotBeNull().And.Be("E57");'))})
        roots.append(d)
        j = _so_json(v)
        every = _so_vals(j["ask"] + j["rest"])
        check("S5 只列預期那邊的值", sorted(every) == sorted(["31", "99", "E56", "52", "64", "41", "42", "44", "E55", "E57"]), str(every))
        check("S5 又當輸入又當預期的變數 → 算測試輸入", "abc77" in j["from_input"], str(j["from_input"]))
        row = '[Theory]\n    [InlineData(97)]'
        d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), new={_SO_CS: _so_cs((row, "Pos", "int n", "Assert.True(n > 60);"))})
        roots.append(d)
        j = _so_json(v)
        check("S15 只出現在比較式實際那邊的參數 → 算輸入", _so_vals(j["ask"]) == ["60"], str(j["ask"]))
        was = _so_cs(("[Fact]", "A", "", "x.Should().Be(50);"))
        d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), base={_SO_CS: was}, new={_SO_CS: _so_cs(("[Fact]", "A", "", "x.Should().Be(50);"), ("[Fact]", "B", "", "price.Should().Be(50);"))})
        roots.append(d)
        j = _so_json(v)
        check("S14 預期一樣、看的東西不同的 Should 斷言 → 是新的", "50" in _so_vals(j["ask"]) + j["from_old"], str(j["ask"]) + str(j["from_old"]))
    finally:
        for x in roots:
            shutil.rmtree(x, ignore_errors=True)


def t_spec_origin_table_gaps():
    """[S2] 預期值表讀不進去的列、重複的條款編號、第二張表都要講;原話中間空一行照接,接不到哪一筆的引用行也要講;改口的值不再算人說的。
    判準來源:計劃〈範圍〉2、4「不可靜默略過」;代碼審第 1 輪邊界席與通才席的重現。翻紅釘:各道拿掉,對應那條紅。"""
    import shutil
    roots = []
    q = ("> 沒有標頭的話\n\n- [Q1] 使用者 2026-12-01\n  > 配料前面加「+」\n\n  > 每頁 50 筆\n- [Q2] 使用者 2026-12-01 答 v-00000000 另有說法「+」\n  > 不要加號,改成 ※\n")
    cl = "- [S1] 當印單,系統 應 在前面加「+」 [test:a]\n- [S2] 當列表,系統 應 每頁 50 筆 [test:b]\n- [S2] 當列表,系統 應 每頁 60 筆 [test:c]\n"
    tb = "| S1 | 甲 | 乙 | 丙丁戊己 | 多一格 |\n| S9 | 甲 | 乙 | 丙丁戊己 |\n\n| 條款 | 輸入 | 預期 | 來源 |\n|---|---|---|---|\n| S2 | 甲 | 70 筆 | 丙丁戊己 |"
    try:
        d, v = _so_repo(_so_plan_text(quotes=q, clauses=cl, table=tb, claims="| S1 | 人說的 | Q1「前面加「+」」 |\n| S2 | 人說的 | Q1「每頁 50 筆」 |"))
        roots.append(d)
        j = _so_json(v)
        why = " / ".join(x["why"] for x in j["claim_problems"])
        check("S2 格數不對與條款不存在的預期值表列講出來", "4 格" in why and "S9" in why, why)
        check("S2 同一個條款編號寫兩次講出來", "S2 寫了兩條" in why, why)
        check("S2 第二張預期值表講出來", "表外還有表格列" in why, why)
        check("S1 原話中間空一行照接", j["quotes"][0]["text"] == "配料前面加「+」\n\n每頁 50 筆" and j["claims"]["S2"]["state"] == "human", str(j["quotes"]))
        check("S1 前面沒有標頭的引用行講出來", any("標頭" in x["why"] for x in j["bad_quotes"]), str(j["bad_quotes"]))
        check("S10 後來有人說不要的值 → 條款不再算人說的", j["claims"]["S1"]["state"] == "ai" and "改口" in j["claims"]["S1"]["why"], str(j["claims"]["S1"]))
        r = run(v, "spec-origin", "P_計劃", expect_rc=0)
        check("S2 人讀版也印", "預期值表" in r.stdout and "表外還有表格列" in r.stdout, r.stdout)
        two = _so_plan_text(quotes=_SO_Q, clauses=_SO_C, table="| S1 | 甲 | 70 筆 | 丙丁戊己 |")
        d, v = _so_repo(two + "\n## 預期值表\n\n| 條款 | 輸入 | 預期 | 來源 |\n|---|---|---|---|\n| S1 | 甲 | 80 筆 | 丙丁戊己 |\n")
        roots.append(d)
        check("S2 有兩個預期值表的節 → 講出來", "2 個" in " / ".join(x["why"] for x in _so_json(v)["claim_problems"]), "")
        d, v = _so_repo(_so_plan_text(quotes="- [Q1] 使用者 2026-12-01\n  > 名稱加 café\n", clauses="- [S1] 當印單,系統 應 印「café」 [test:a]\n", claims="| S1 | 人說的 | Q1「加 café」 |"),
                        new={_SO_KT: _so_kt(("a", 'assertEquals("café", f())'))})
        roots.append(d)
        j = _so_json(v)
        check("S3 同一個字的兩種編碼算同一個", j["claims"]["S1"]["state"] == "human" and j["ask"] == [], str(j["claims"]) + str(j["ask"]))
        tb = "| S1 | 甲一 | 70 筆 | 丙丁戊己 |\n| S1 | 甲二 | 80 筆 | 丙丁戊己 |"
        d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C, table=tb, claims="| S1「甲」 | 人說的 | Q1「配料帶標記」 |"))
        roots.append(d)
        check("S2 片段對到兩列 → 不算數、講對到幾列", "2 列" in " / ".join(x["why"] for x in _so_json(v)["claim_problems"]), "")
        d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C, table="| S1 | 10 加 20 | 30 筆 | 丙丁戊己 |\n| S1 | 3 | 30 筆 | 丙丁戊己 |"))
        roots.append(d)
        check("S5 一步加減只看自己那一列的輸入", _so_vals(_so_json(v)["ask"]) == ["30"], "")
    finally:
        for x in roots:
            shutil.rmtree(x, ignore_errors=True)


def t_spec_origin_ai_names():
    """[S1] 來源寫哪些名字會當成 AI。判準來源:計劃〈用詞〉列的名單,逐個照抄在這裡。翻紅釘:名單少一個 → 那一條紅。"""
    m = _load_lumos_inproc()
    for who in ("AI", "Claude", "Codex", "GPT", "GPT-5", "ChatGPT", "Gemini", "Copilot", "LLM", "agent", "bot", "模型", "代理", "助理", "機器人", "Claude Code"):
        check(f"S1 {who} → AI", m._so_who_is_ai(who), who)
    for who in ("使用者", "Kai", "Aiden", "產品經理", "王助理", "Abbot"):
        check(f"S1 {who} → 不是 AI", not m._so_who_is_ai(who), who)


def t_spec_origin_time_budget():
    """[S8] 會讓比對越比越慢的計劃與測試檔:長空白、很多列舉證、很多列引同一支舊檔、共用的長常數。各在 20 秒內做完。判準來源:計劃預期值表 S8;代碼審第 1 輪資源席的重現。
    翻紅釘:斷言或標頭的正則改回兩段相鄰的空白 → 前兩條紅;每列舉證重切整份原話、重叫 git → 中間兩條紅;長常數每支測試展開一份 → 最後一條紅。"""
    import shutil, time as _t
    blank = "\n" * 90000
    words = " ".join(f"w{i}" for i in range(3000))
    long_q = "- [Q1] 使用者 2026-12-01\n" + "".join(f"  > 第 {i} 行的配料帶標記\n" for i in range(5000))
    cases = {
        "C# 斷言後面一大段空行": ({}, {_SO_CS: _so_cs(("[Fact]", "A", "", "Assert.Equal" + blank + ";"), ("[Fact]", "B", "", 'Assert.Equal("E81", F());'))}, "E81"),
        "很多行夾長空白的原話標頭": ({"quotes": _SO_Q + ("- [Q1] x" + " " * 3900 + "z\n") * 300}, {_SO_KT: _so_kt(("plus", 'assertEquals("E82", f())'))}, "E82"),
        "很多列舉證引同一段長原話": ({"quotes": long_q, "clauses": "".join(f"- [S{i}] 當印單 {i} 次,系統 應 帶標記 [test:t{i}]\n" for i in range(1, 501)),
                               "claims": "\n".join(f"| S{i} | 人說的 | Q1「第 {i} 行的配料」 |" for i in range(1, 501))}, {_SO_KT: _so_kt(("plus", 'assertEquals("E83", f())'))}, "E83"),
        "很多列引同一支舊檔": ({"clauses": "".join(f"- [S{i}] 當印單,系統 應 上限 {i + 10} 筆 [test:t{i}]\n" for i in range(1, 301)),
                        "claims": "\n".join(f"| S{i} | 原本就這樣 | `{_SO_KT_MAIN}`「v{i} = {i + 10}」 |" for i in range(1, 301))}, {_SO_KT: _so_kt(("plus", 'assertEquals("E84", f())'))}, "E84"),
        "共用的長常數": ({}, {_SO_KT: _so_kt(*((f"t{i}", "assertEquals(BIG, f())") for i in range(4000)), ("plus", 'assertEquals("E85", f())'), head=f'val BIG = "{words}"\n\n')}, "E85"),
    }
    old = {_SO_KT_MAIN: "".join(f"val v{i} = {i + 10}\n" for i in range(1, 301))}
    roots = []
    try:
        for nm, (plan, new, want) in cases.items():
            d, v = _so_repo(_so_plan_text(**{"quotes": _SO_Q, "clauses": _SO_C, **plan}), base=old, new=new)
            roots.append(d)
            t0 = _t.monotonic()
            j = _so_json(v)
            dt = _t.monotonic() - t0
            check(f"S8 {nm}:20 秒內做完", dt < 20, f"{dt:.1f}s")
            check(f"S8 {nm}:真的查了", want in _so_vals(j["ask"] + j["rest"]), str(j["unchecked"])[:300])
            if plan.get("claims"):
                n = len(j["claims"])
                check(f"S8 {nm}:每列舉證都核對到", sum(x["state"] != "ai" for x in j["claims"].values()) == n, str(list(j["claims"].items())[:2]))
            if "BIG" in str(new):
                check("S8 值太多的常數只查前面那些,而且有講", any("只查前" in x["why"] for x in j["unchecked"]), str(j["unchecked"])[:300])
        m = _load_lumos_inproc()
        late = _t.monotonic() - 1
        got = m._so_claims(_so_plan_text(quotes=_SO_Q, clauses=_SO_C, claims="| S1 | 人說的 | Q1「配料帶標記」 |"), m._so_quotes("## 需求原話\n" + _SO_Q)[1], lambda _p: (None, "x"), late)
        check("S8 時間用完 → 舉證標沒核對,不會當成人說的", got["claims"]["S1"]["state"] == "ai" and "時間用完" in str(got["problems"]), str(got))
        check("S8 時間用完 → 單檔解析中途停下並講", "時間用完" in (m._so_file_tests(_so_kt(("a", "assertEquals(1, f())")), False, late)[2] or ""), "")
    finally:
        for x in roots:
            shutil.rmtree(x, ignore_errors=True)


def t_spec_origin_link_and_names():
    """[S7] 指到 repo 外的捷徑不讀、列成沒查;[S11] 不同檔的同名測試不會掛錯條款。判準來源:計劃〈實務隱患〉;代碼審第 1 輪資安席與通才席。
    翻紅釘:跟著捷徑讀 → 第一條紅;只照函式名對條款 → 後兩條紅。"""
    import shutil, tempfile
    out = Path(tempfile.mkdtemp(prefix="gctl-so-out-"))
    roots = [out]
    try:
        (out / "Secret.kt").write_text(_so_kt(("leak", 'assertEquals("E91", f())')), encoding="utf-8")
        d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), new={"app/src/test/java/Keep.kt": ""})
        roots.append(d)
        (d / "app/src/test/java/LinkTest.kt").symlink_to(out / "Secret.kt")
        r = run(v, "spec-origin", "P_計劃", "--json", expect_rc=0)
        check("S7 捷徑指到的檔不讀,列成沒查", "E91" not in r.stdout and "LinkTest.kt" in r.stdout, r.stdout[-400:])
        d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses="- [S1] 當印單,系統 應 帶標記 [test:MenuTest.works]\n"), new={
            _SO_KT: _so_kt(("works", 'assertEquals("E92", f())')), "app/src/test/java/CartTest.kt": _so_kt(("works", 'assertEquals("E93", f())'))})
        roots.append(d)
        j = _so_json(v)
        by = {_so_vals([x])[0]: x["clause"] for x in j["ask"]}
        check("S11 同名測試照檔名對條款", by == {"E92": "S1", "E93": None}, str(by))
        pv = {x["test"]: " ".join(x["why"]) for x in j["provisional"]}
        check("S11 暫定清單分得出是哪一支", sum("S1" in w for w in pv.values()) == 1 and len(pv) == 2, str(pv))
    finally:
        for x in roots:
            shutil.rmtree(x, ignore_errors=True)


def t_spec_origin_outer_limits():
    """[S8] 超長的數字串、單位串、宣告很多的檔:輸入變四倍,時間不會變十幾倍;一行太長的直接列成不算數。
    判準來源:計劃預期值表 S8;代碼審第 2 輪通才席與資源席的重現。翻紅釘:千分位改回每個位置都重試 → 第一條紅;單位不設上限 → 第二條紅;宣告的分號找到檔尾 → 第三條紅;外層沒有值還往裡逐層重看、先切參數才看名字 → 第四、五條紅;拿掉各道上限 → 後面對應那條紅。"""
    import time as _t
    m = _load_lumos_inproc()
    far = _t.monotonic() + 9999

    g = _so_growth(m._so_tokens, lambda n: "1" + ",000" * n + "0", 4000)
    check("S8 很長的逗號數字串:時間照長度走", g < 9, f"{g:.1f} 倍")
    got = m._so_atoms("9" * 20 + "萬" * 3000 + "筆", True)
    check("S8 一長串「萬」不會崩,也不換算", ("num", "9" * 20) in got, str(got)[:200])
    g = _so_growth(lambda s: m._so_decls(s, s), lambda n: "".join(f"val v{i} = {i}\n" for i in range(n)), 15000)
    check("S8 沒有分號的檔有很多宣告:時間照長度走", g < 9, f"{g:.1f} 倍")
    for nm, call in (("像斷言而不認得的", "Check("), ("不含預期值的", "Assert.Null(")):
        g = _so_growth(lambda s: m._so_file_tests(s, True, far), lambda n, c=call: _so_cs(("[Fact]", "A", "", "\n".join([c * 50] * (n // 50)) + "x" + ")" * n + ";")), 1000)
        check(f"S8 {nm}呼叫一層包一層:時間照長度走", g < 9, f"{g:.1f} 倍")
    ok, bad = m._so_quotes("## 需求原話\n- [Q1] 使用者 2026-12-01\n  > " + "甲" * 3990 + "\n- [Q2] 使用者 2026-12-01\n  > " + "甲" * 4001 + "\n")[1:]
    check("S8 原話一行超過 4000 字 → 不算數並講原因", [x["id"] for x in ok] == ["Q1"] and "4000 字" in bad[0]["why"], str(bad)[:200])
    long_cl = "- [S1] 當印單,系統 應 印「E1x」" + "甲" * 4100 + "「E2x」 [test:a]\n"
    probs = []
    claims, rows = m._so_targets(_so_plan_text(clauses=long_cl, table="| S1 | 甲 | " + "乙" * 4100 + " | 丙丁戊己 |"), probs)
    why = " / ".join(x["why"] for x in probs)
    check("S8 條款與預期值表的列太長 → 講出來", "條款 S1 超過 4000 字" in why and "這一列超過 4000 字" in why and rows == [], why)
    check("S8 太長的條款只看前面", ("word", "E1x") in claims["S1"]["values"] and ("word", "E2x") not in claims["S1"]["values"], str(claims["S1"]["values"])[:200])


def t_spec_origin_more_asserts():
    """[S5] 測試名與訊息不是測試輸入;說明字串不是預期值;呼叫次數要查;CsvSource 的 value 寫法照位置對。判準來源:計劃〈範圍〉3;代碼審第 2 輪正確性席的重現,預期值照各測試框架的參數順序手寫。
    翻紅釘:每種寫法各自還原 → 對應那條紅。"""
    import shutil
    csv = "import org.junit.jupiter.params.ParameterizedTest\nclass CsvTest {\n    @ParameterizedTest\n    @CsvSource(%s)\n    fun calc(x: Int, want: Int) { assertEquals(want, f(x)) }\n}\n"
    roots = []

    def ask(new):
        d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), new=new)
        roots.append(d)
        j = _so_json(v)
        return _so_vals(j["ask"] + j["rest"]), j
    try:
        for nm, fn, body, want in (("測試名裡的數字", "`caps at 50 items`", "assertEquals(50, size())", ["50"]), ("尾端的說明", "a", 'assertEquals(60, size()) { "limit is 60" }', ["60"]),
                                   ("鏈上的 as 說明", "b", 'assertThat(calc(6)).`as`("want 90 items").isEqualTo(70)', ["70"]), ("鏈上的 describedAs", "c", 'assertThat(calc(6)).describedAs("want 91").isEqualTo(71)', ["71"])):
            got, j = ask({_SO_KT: _so_kt((fn, body))})
            check(f"S5 Kotlin {nm}:只問預期值", got == want, f"{got} {j['from_input']}")
        for nm, body, want in (("That 的說明字串", 'Assert.That(Calc(1), Is.EqualTo(55), "exactly 72 items");', ["55"]), ("Times.Exactly", "mock.Verify(m => m.Save(It.IsAny<X>()), Times.Exactly(85));", ["85"]),
                               ("Received 的次數", 'repo.Received(23).Save("E9x");', ["23", "E9x"]), ("InRange 兩端都要", "Assert.InRange(Calc(1), 41, 42);", ["41", "42"])):
            got, j = ask({_SO_CS: _so_cs(("[Fact]", "A", "", body))})
            check(f"S5 C# {nm}", sorted(got) == sorted(want), str(got))
        for nm, args in (("[ ]", 'value = ["3,70", "5,81"]'), ("arrayOf", 'value = arrayOf("3,70", "5,81")'), ("直接列", '"3,70", "5,81"')):
            got, j = ask({"app/src/test/java/CsvTest.kt": csv % args})
            check(f"S15 CsvSource {nm}:每一列的預期欄都查", sorted(got) == ["70", "81"] and "5" in str(j), str(got))
        got, j = ask({"app/src/test/java/CsvTest.kt": csv % "value = [\"3,70|5\"], delimiter = '|'"})
        check("S7 換了分隔字元的 CsvSource → 列成沒查", got == [] and any("認不出" in x["why"] for x in j["unchecked"]), str(j["unchecked"]))
        got, j = ask({_SO_KT: _so_kt(("step", "val a = 327\n        assertEquals(a + 3, f(a, 3))\n        assertEquals(330, f(a, 3))\n        assertEquals(2, g())"))})
        check("S5 兩個輸入相加算得出來的 → 不問,但值要印出來", got == [] and j["from_step"] == ["330"] and "2" not in j["from_step"], str(j["from_step"]))
    finally:
        for x in roots:
            shutil.rmtree(x, ignore_errors=True)


def t_spec_origin_which_test_files():
    """[S5] 哪些檔算測試檔跟專案既有判法一致:名字剛好以 test 結尾的正式程式不算。判準來源:代碼審第 2 輪架構對齊席;既有判法 _choice_is_test。
    翻紅釘:改回自己的檔名規則 → 第一條紅;標註只認 @Test → 第二條紅。"""
    import shutil
    roots = []
    try:
        d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), new={"app/src/main/java/Latest.kt": "val top = 4242\n", "src/Domain/Contest.cs": "class Contest { int N = 4242; }\n",
                                                                         "src/Shop.Tests/Props.cs": "class Props { public int N = 5151; }\n", _SO_KT: _so_kt(("a", "assertEquals(4242, f())"), ("b", "assertEquals(5151, f())"))})
        roots.append(d)
        j = _so_json(v)
        check("S5 正式程式裡的值不能替測試作證,測試專案的道具可以", _so_vals(j["ask"]) == ["4242"] and "5151" in j["from_input"], str(j["ask"]) + str(j["from_input"]))
        check("S7 正式程式不列成沒查", "Latest.kt" not in str(j["unchecked"]) and "Contest.cs" not in str(j["unchecked"]), str(j["unchecked"]))
        d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), new={"app/src/main/java/Odd.kt": "class Odd {\n    @TestFactory\n    fun a() { assertEquals(4343, f()) }\n}\n"})
        roots.append(d)
        check("S5 放在別處但有測試標註的檔照查", _so_vals(_so_json(v)["ask"]) == ["4343"], "")
    finally:
        for x in roots:
            shutil.rmtree(x, ignore_errors=True)


def t_spec_origin_screen_details():
    """[S7][S9][S12] 畫面上的細節:表少了分隔列要講;控制字元不會原樣印出;越多測試用到的越先問;題號不受大小寫與順序影響;規格閘的題數對、沒查時不說成 0 題;
    提示用真的題號;改口的題有多個值時講怎麼留一個。判準來源:計劃〈範圍〉4、5 與〈AI 自己補的決定〉3;代碼審第 2 輪正確性、整合、通才三席的重現。翻紅釘:各道還原 → 對應那條紅。"""
    import shutil
    m = _load_lumos_inproc()
    roots = []

    def make(plan, new=None, **kw):
        d, v = _so_repo(plan, new=new, **kw)
        roots.append(d)
        return d, v
    try:
        d, v = make(_so_plan_text(quotes=_SO_Q, clauses=_SO_C) + "\n## 出處舉證\n\n| 對象 | 誰說的 | 依據 |\n| S1 | 人說的 | Q1「配料帶標記」 |\n")
        check("S2 少了 |---| 那一列 → 講出來", any("|---|" in x["why"] for x in _so_json(v)["claim_problems"]), "")
        d, v = make(_so_plan_text(quotes=_SO_Q, clauses=_SO_C, claims="| S1\x1b[31mX | 人說的 | Q1「配料帶標記」 |"))
        r = run(v, "spec-origin", "P_計劃", expect_rc=0)
        check("S7 計劃裡的控制字元印成跳脫", "\x1b" not in r.stdout and "S1" in r.stdout and "[31mX" in r.stdout, repr(r.stdout[-500:]))
        d, v = make(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), {_SO_KT: _so_kt(("c", 'assertEquals("E2x", f())'), ("a", 'assertEquals("E1x", f())'), ("b", 'assertEquals("E1x", g())'))})
        j = _so_json(v)
        check("S9 兩支測試用到的排在一支的前面", _so_vals(j["ask"]) == ["E1x", "E2x"], str(j["ask"]))
        r = run(v, "spec-origin", "P_計劃", expect_rc=0)
        check("S10 提示用清單裡真的題號", f"--answer {j['ask'][0]['id']} " in r.stdout, r.stdout)
        r = run(v, "spec-gate", "P_計劃", "--no-run")
        check("S12 規格閘的題數跟清單一樣", "還沒有人確認的值 2 題" in r.stdout, r.stdout)
        shutil.rmtree(d / ".git")
        r = run(v, "spec-gate", "P_計劃", "--no-run")
        line = next((x for x in r.stdout.splitlines() if "細節出處" in x), "")
        check("S12 沒查測試時先講沒查,不說成沒有題目", "沒查" in line and line.index("沒查") < line.index("0 題") and "預期值表裡" in line, line)
        d, v = make(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), {_SO_KT: _so_kt(("a", "assertEquals(51, f())")).replace("}\n}\n", "}\n")})
        r = run(v, "spec-gate", "P_計劃", "--no-run")
        check("S12 有測試檔沒查成 → 規格閘那一行要講", "另有 1 項沒查" in r.stdout, r.stdout)
        d, v = make(_so_plan_text(quotes=_SO_Q, clauses=_SO_C))
        check("S7 還沒有改動時講清楚,不會看起來像查過", "還沒有改動" in (_so_json(v)["values_error"] or ""), "")
        hid = "<!--\n- [Q2] 使用者 2026-12-01\n  > 前面加「+」\n-->\n"
        d, v = make(_so_plan_text(quotes=_SO_Q + hid, clauses=_SO_C, claims="| S1 | 人說的 | Q2「前面加」 |"))
        j = _so_json(v)
        check("S1 註解掉的話不算原話", [x["id"] for x in j["quotes"]] == ["Q1"] and j["claims"]["S1"]["state"] == "ai", str(j["quotes"]))
        d, v = make(_so_plan_text(quotes=_SO_Q, clauses=_SO_C) + "\n## 出處舉證\n\n<!--\n| 對象 | 誰說的 | 依據 |\n|---|---|---|\n| S1 | 人說的 | Q1「配料帶標記」 |\n-->\n")
        check("S2 註解掉的舉證不算", _so_json(v)["claims"]["S1"]["state"] == "ai", "")
        d, v = make(_so_plan_text(quotes=_SO_Q + "\n<!--\n舊的\n", clauses="", claims=""), {_SO_KT: _so_kt(("a", 'assertEquals("E8x", f())'))})
        r = run(v, "spec-origin", "P_計劃", "--answer", _so_json(v)["ask"][0]["id"], "--quote=就用這個代號")
        check("S10 會寫進註解裡的回答 → 擋下,計劃不動", r.returncode == 2 and "讀不出" in r.stderr and "代號" not in (v / "Projects" / "P_計劃.md").read_text(encoding="utf-8"), r.stderr)
        one, two = ("a", 'assertEquals("EGG7", f())'), ("b", 'assertEquals("egg7", f())')
        ids = []
        for body in ((one, two), (two, one)):
            d, v = make(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), {_SO_KT: _so_kt(*body)})
            ids.append([x["id"] for x in _so_json(v)["ask"]])
        check("S10 大小寫不同、順序對調 → 題號一樣", ids[0] == ids[1] and len(ids[0]) == 1, str(ids))
        d, v = make(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), {_SO_KT: _so_kt(("a", 'assertEquals("+ ※", f())'))})
        qid = _so_json(v)["ask"][0]["id"]
        long = run(v, "spec-origin", "P_計劃", "--answer", qid, "--quote=" + "甲" * 4100)
        check("S10 原話一行太長 → 不寫進計劃", long.returncode == 2 and "拆成幾行" in long.stderr, long.stderr)
        r = run(v, "spec-origin", "P_計劃", "--answer", qid, "--quote=不要 +,只要 ※", expect_rc=0)
        check("S10 改口的題有兩個值 → 講怎麼留其中一個", "留其中一個" in r.stdout, r.stdout)
        p = v / "Projects" / "P_計劃.md"
        p.write_text(p.read_text(encoding="utf-8").replace("  > 不要 +,只要 ※\n", "  > 不要 +,只要 ※\n- [Q3] 使用者 2026-12-01\n  > 只要 ※\n"), encoding="utf-8")
        check("S10 照做之後只剩沒人要的那個", _so_vals(_so_json(v)["ask"]) == ["+"], str(_so_json(v)["ask"]))
    finally:
        for x in roots:
            shutil.rmtree(x, ignore_errors=True)
    got = m._so_atoms("三檔 100,200,300 元", True)
    check("S3 沒空格的 100,200,300 在原話裡兩種讀法都算說過", all(("num", x) in got for x in ("100", "200", "300", "100200300")), str(got))

    def nums(t):
        return [v for k, v in m._so_atoms(t) if k == "num"]
    check("S3 沒寫整數部分的小數", nums("f(.25, -.5)") == ["0.25", "-0.5"] and nums("g(-5)") == ["-5"] and nums("0.25") == ["0.25"] and nums("3-5") == ["3", "5"], str(nums("f(.25, -.5) g(-5)")))
    check("S3 指數很大的科學記號照原樣,不會不見", nums("1e12345") == ["1e12345"] and nums("2e3") == ["2000"], str(nums("1e12345")))
    check("S3 1,000,500 只讀成一個數", [v for k, v in m._so_atoms("1,000,500 元", True) if k == "num"] == ["1000500"], "")


def _so_growth(f, make, n):
    """輸入變四倍,花的時間變幾倍(線性約 4,平方約 16)。量這支程序自己用掉的處理器時間,不量牆上時間;每個大小取三次最短;超過 9 倍就重量,最多三回取最小——機器忙時偶爾量高,真的越比越慢的每一回都高。"""
    import time as _t

    def best(x):
        got = []
        for _ in range(3):
            t0 = _t.process_time()
            f(x)
            got.append(_t.process_time() - t0)
        return min(got)
    small, big, low = make(n), make(4 * n), None
    for _ in range(3):
        g = best(big) / max(best(small), 1e-6)
        low = g if low is None else min(low, g)
        if low < 9:
            break
    return low


def t_spec_origin_odd_numbers():
    """[S13][S8] 怪數字不會讓指令當掉:「.7z」、指數大到算不動的數;亂數字串切得完、沒有空的值。判準來源:代碼審第 3 輪邊界席與通才席的重現;20000 組固定種子的亂數字串。
    翻紅釘:小數點開頭改回「整數部分可以是空的」→ 第一條與亂數那條紅;拿去加減之前不看寫不寫得成一般小數 → 指數那條紅。"""
    import shutil, random
    m = _load_lumos_inproc()
    check("S13 「.7z」「.3gp」是英數詞,不是數字", m._so_atoms("支援 .7z 與 .3gp") == [("cjk", "支援"), ("word", "7z"), ("cjk", "與"), ("word", "3gp")], str(m._so_atoms("支援 .7z 與 .3gp")))
    check("S13 「.5」帶尾巴與指數照樣是數字", [v for _k, v in m._so_atoms(".5f .5e3 -.25")] == ["0.5", "500", "-0.25"], str(m._so_atoms(".5f .5e3 -.25")))
    rnd, bad = random.Random(7), []
    for _ in range(20000):
        t = "".join(rnd.choice("0123456789.,-_eExXbBlLfFzZ +#)]」(萬百一五筆十:;%é５．＋\n") for _ in range(rnd.randint(1, 9)))
        try:
            got = m._so_atoms(t, rnd.random() < .5)
            nums = m._so_source_of(got).numbers()
            if any(v == "" for _k, v in got) or any(m._so_one_step(v, nums) not in (True, False) for k, v in got if k == "num"):
                bad.append(t)
        except Exception as e:
            bad.append(f"{t!r} {e!r}")
    check("S13 亂數字串都切得完、沒有空的值、加減不會當掉", not bad, str(bad[:5]))
    nums = m._so_source_of(m._so_atoms("f(1e1000000, 7)")).numbers()
    check("S13 輸入裡有算不動的大數:別的值照樣比得完", (m._so_one_step("5", nums), m._so_one_step("14", nums)) == (False, True), str(len(nums)))
    big = m._so_source_of([("num", "1"), ("num", str(10 ** 30))]).numbers()
    check("S13 超過 20 位的數不拿去加減(會四捨五入成別的數)", m._so_one_step(str(10 ** 30 + 3), big) is False, str(big))
    d, v = _so_repo(_so_plan_text(quotes="- [Q1] 使用者 2026-12-01\n  > 附件可以放 .7z\n", clauses=_SO_C), new={_SO_KT: _so_kt(("a", 'assertEquals(".7z", ext(5))'), ("b", 'assertEquals("約 1e1000000 筆", show(5))'))})
    try:
        j = _so_json(v)
        check("S8 整趟跑得完,原話有的 .7z 不問、很大的指數照原樣問", "1e1000000" in _so_vals(j["ask"] + j["rest"]) and "7z" not in _so_vals(j["ask"] + j["rest"]), str(j["ask"]))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_origin_hard_stop():
    """[S8] 時間上限罩得住每一段:一支測試裡值很多、一行塞很多宣告、借來的剖析卡住都停得下來;一支檔出錯只丟那一支;舊檔分批讀。
    判準來源:計劃預期值表 S8;代碼審第 3 輪資源席的重現。翻紅釘:值的迴圈不看時間、宣告改回每個都搜到行尾、硬上限拿掉、出錯不接、整批一次讀 → 各自那條紅。"""
    import shutil, subprocess as _sp, time as _t
    m = _load_lumos_inproc()
    left = [5]

    def late(_d):
        left[0] -= 1
        return left[0] < 0
    keep = m._so_late
    try:
        m._so_late = late
        occ = {"anchor": "a", "test": "a", "clause": None, "where": "x", "order": (1, "x", 1), "vals": [("word", f"E{i}x", f"E{i}x") for i in range(50)], "inputs": m._SoSource()}
        j = m._so_judge([occ], m._SoSource(), m._SoSource(), m._SoSource(), m._SoSource(), 0)
        check("S8 一支測試查到一半時間用完 → 停下來,算一處沒查完", j["skipped"] == 1 and len(j["bad"]["a"]) == 4, f"{j['skipped']} {len(j['bad']['a'])}")
    finally:
        m._so_late = keep

    g = _so_growth(lambda t: m._so_decls(t, t), lambda n: "".join(f"val v{i} = {i} " for i in range(n)), 1500)
    one = "".join(f"val v{i} = {i} " for i in range(6000))
    check("S8 一行塞很多宣告:時間照長度走", len(m._so_decls(one, one)) == 6000 and g < 9, f"{g:.1f} 倍")
    t = "val a = 5\nval b = calc(6)\nval c = listOf(7, 8)\nval d = 9; val e = go(1)\n"
    check("S5 值裡有呼叫別的函式的宣告不收,清單與分號前面的照收", sorted(m._so_decls(t, t)) == ["a", "c", "d"], str(m._so_decls(t, t)))
    code = ("import importlib.machinery as a, importlib.util as b, time, signal, sys\n"
            "l = a.SourceFileLoader('lm', sys.argv[1]); m = b.module_from_spec(b.spec_from_loader('lm', l)); l.exec_module(m)\n"
            "def stuck():\n    while True:\n        try:\n            time.sleep(0.01)\n        except Exception:\n            pass\n"
            "t = time.time(); r = m._so_hard_limit(stuck, 0.3)\n"
            "print(r, time.time() - t < 5, signal.getsignal(signal.SIGALRM) is signal.SIG_DFL, m._so_hard_limit(lambda: 7, 5), signal.getitimer(signal.ITIMER_REAL)[0])\n"
            "real = signal.setitimer\n"
            "def late(which, secs, *a):\n    if secs == 0: signal.getsignal(signal.SIGALRM)(signal.SIGALRM, None)\n    return real(which, secs, *a)\n"
            "signal.setitimer = late; print(m._so_hard_limit(lambda: 9, 5), signal.getsignal(signal.SIGALRM) is signal.SIG_DFL); signal.setitimer = real\n"
            "def bad(): raise KeyError('x')\n"
            "try:\n    m._so_hard_limit(bad, 5)\nexcept KeyError: print('KeyError', signal.getsignal(signal.SIGALRM) is signal.SIG_DFL, signal.getitimer(signal.ITIMER_REAL)[0])\n"
            "mine = lambda *_: None\nsignal.signal(signal.SIGALRM, mine); signal.setitimer(signal.ITIMER_REAL, 50)\n"
            "print(m._so_hard_limit(lambda: 8, 5), signal.getsignal(signal.SIGALRM) is mine, signal.getitimer(signal.ITIMER_REAL)[0] > 5)\n")
    r = _sp.run([sys.executable, "-c", code, str(Path(__file__).resolve().parent / "lumos")], capture_output=True, text=True, timeout=60)
    check("S8 卡住的一段會被中斷(中間接例外的地方吃不掉),鬧鐘用完就還回去", r.stdout.split()[:5] == ["None", "True", "True", "7", "0.0"], r.stdout + r.stderr[-300:])
    check("S8 別人已經在用鬧鐘時不碰它,照樣把事情做完", r.stdout.split()[10:] == ["8", "True", "True"], r.stdout + r.stderr[-300:])
    check("S8 收尾時鬧鐘剛好響:算好的結果不丟,鬧鐘照樣還回去", r.stdout.split()[5:7] == ["9", "True"], r.stdout + r.stderr[-300:])
    check("S8 裡面丟例外時照樣往外傳,鬧鐘也還回去", r.stdout.split()[7:10] == ["KeyError", "True", "0.0"], r.stdout + r.stderr[-300:])
    files = {_SO_KT: _so_kt(("a", 'assertEquals("E1x", f())')), "app/src/test/java/BadTest.kt": _so_kt(("bad", 'assertEquals("E2x", f())'))}
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C, table="| S1 | 蛋 | 「E9x 蛋」 | 我猜的先這樣 |"), base={x: t.replace("E", "D") for x, t in files.items()}, new=files)
    keep = m._so_file_tests, m._so_hard_limit, m._nodehome_cat_blobs_capped, m._SO_OLD_BATCH, m._TG_MAX_TOTAL, m._so_deadline
    try:
        env = m.Env(v)
        rel = env.find("P_計劃")
        text = (v / rel).read_text(encoding="utf-8")

        def boom(t, cs, dl):
            if "bad" in t:
                raise ValueError("壞掉")
            return keep[0](t, cs, dl)
        m._so_file_tests = boom
        rep = m._so_report(env, rel, text)
        m._so_file_tests = keep[0]
        why = [x["why"] for x in rep["unchecked"] if x["file"].endswith("BadTest.kt")]
        check("S8 一支檔剖析出錯 → 新舊兩版都講出來,別支照查", sorted(_so_vals(rep["ask"])) == ["E1x", "E9x"] and len(why) == 2 and all("ValueError" in x for x in why), f"{_so_vals(rep['ask'])} {why}")
        given, dues = [], [_t.monotonic() + 60, _t.monotonic() + 120]

        def cut(f, secs):          # 中斷時第一個時限一定已經過了:照樣把它調成過期
            given.append(secs)
            late_now[0] = True
        late_now, real_late = [False], m._so_late
        m._so_hard_limit, m._so_deadline = cut, lambda: dues.pop(0)
        first = dues[0]
        m._so_late = lambda dl: (late_now[0] and dl == first) or real_late(dl)
        try:
            rep = m._so_report(env, rel, text)
        finally:
            m._so_late, m._so_deadline = real_late, keep[5]
        check("S8 整段被中斷(原本的時限已經過了)→ 重新給時間,講測試沒查,計劃裡的值照列", _so_vals(rep["ask"]) == ["E9x"] and "算不完" in rep["values_error"], f"{rep['ask']} {rep['values_error']}")
        check("S8 最外層的上限是 18 秒", given == [18], str(given))
        m._so_hard_limit = keep[1]
        calls = []
        m._nodehome_cat_blobs_capped = lambda rr, specs, *a, **k: calls.append(len(specs)) or keep[2](rr, specs, *a, **k)
        m._SO_OLD_BATCH = 10
        rep = m._so_report(env, rel, text)
        check("S8 改動前的檔分批讀,結果一樣", calls == [1, 1] and sorted(_so_vals(rep["ask"])) == ["E1x", "E2x", "E9x"], f"{calls} {_so_vals(rep['ask'])}")
        m._SO_OLD_BATCH = keep[3]
        calls.clear()
        m._so_report(env, rel, text)
        check("S8 沒超過一批就一次讀完", calls == [2], str(calls))
        m._SO_OLD_BATCH, m._TG_MAX_TOTAL = 10, 1 + max(len(t) for t in files.values())
        rep = m._so_report(env, rel, text)
        check("S8 舊檔總量有上限:分批讀也要扣掉前面讀過的,超過的列成沒查", len([x for x in rep["unchecked"] if x["file"] in files and "改動前" in x["why"]]) == 1, str(rep["unchecked"]))
    finally:
        m._so_file_tests, m._so_hard_limit, m._nodehome_cat_blobs_capped, m._SO_OLD_BATCH, m._TG_MAX_TOTAL, m._so_deadline = keep
        shutil.rmtree(d, ignore_errors=True)


def t_spec_origin_plan_wording():
    """[S1][S2][S7] 計劃怎麼寫的邊角:引用行裡的 <!-- --> 是人說的字;寫在註解裡的原話逐筆講;分隔列一個減號就算;太長的列只講一次;名字像測試卻沒有標註的檔列成沒查。
    判準來源:代碼審第 3 輪正確性、邊界、通才三席的重現;GFM 表格的分隔列定義。翻紅釘:各道還原 → 對應那條紅。"""
    import shutil
    m = _load_lumos_inproc()
    has, ok, bad = m._so_quotes("## 需求原話\n- [Q1] 使用者 2026-12-01\n  > 輸出要包 <!-- 分隔 --> 這個標記\n<!-- - [Q2] 使用者 2026-12-01 -->\n")
    check("S1 引用行裡的 <!-- --> 照原樣留", [x["text"] for x in ok] == ["輸出要包 <!-- 分隔 --> 這個標記"], str(ok))
    check("S1 寫在註解裡的那一筆講出來", has and [(x["id"], x["line"]) for x in bad] == [("Q2", 4)] and "註解" in bad[0]["why"], str(bad))
    has, ok, bad = m._so_quotes("<!--\n## 需求原話\n- [Q1] 使用者 2026-12-01\n  > 帶標記\n-->\n")
    check("S1 整節在註解裡 → 不算有這一節,但逐筆講", not has and not ok and [x["id"] for x in bad] == ["Q1"], str(bad))
    got = m._so_quotes("## 需求原話\n<!-- 格式:- [Q1] 誰 YYYY-MM-DD 後面接 > 引用 -->\n- [Q1] 使用者 2026-12-01\n  > 帶標記\n")
    check("S1 註解裡說明格式的字不當成註解掉的原話", [x["id"] for x in got[1]] == ["Q1"] and got[2] == [], str(got))
    for nm, body in (("沒寫日期", "<!-- - [Q1] 使用者 -->"), ("日期離編號很遠", "<!-- - [Q1] " + "很長的名字" * 15 + " 2026-12-01 -->"), ("註解分好幾行、沒寫日期", "<!--\n  - [Q1] 使用者\n  > 帶標記\n-->"),
                     ("同一行後面才是那一筆", "<!-- 先收起來:- [Q1] 使用者 2026-12-01 -->")):
        got = m._so_quotes(f"## 需求原話\n{body}\n- [Q2] 使用者 2026-12-01\n  > 帶標記\n")
        check(f"S1 註解掉的原話{nm}也講", [x["id"] for x in got[1]] == ["Q2"] and [x["id"] for x in got[2]] == ["Q1"], str(got[2]))
    got = m._so_quotes("## 需求原話\n<!--\n格式:\n- [Q1] 誰 YYYY-MM-DD\n  > 逐字\n-->\n- [Q2] 使用者 2026-12-01\n  > 帶標記\n")
    check("S1 註解裡獨立一行的格式說明也不當成原話", [x["id"] for x in got[1]] == ["Q2"] and got[2] == [], str(got))
    got = m._so_quotes("## 需求原話\n<!-- " + "- [Q1] 使用者 2026-12-01 " * 3000 + "-->\n- [Q2] 使用者 2026-12-01\n  > 帶標記\n")
    check("S1 同一個編號在註解裡出現幾千次也只講一次", [x["id"] for x in got[1]] == ["Q2"] and [x["id"] for x in got[2]] == ["Q1"], str(got[2])[:300])
    probs = []
    tall = "## 出處舉證\n\n| 對象 | 誰說的 | 依據%s |\n|---|---|---|\n| S1 | 人說的 | Q1「帶標記」 |\n"
    head = m._so_table(tall % ("甲" * 4100), m._SO_CLAIM_H2_RE, "出處舉證", probs)[1]
    check("S2 表頭太長沒讀到 → 不當成合格的表頭", head is not None and tuple(head) != m._SO_CLAIM_HEAD and len(probs) == 1, f"{head} {probs}")
    for sep, want in (("|-|-|-|-|", 0), ("|:-:|--|-:|:-|", 0), ("| S1 | 乙 | 丙 | 丁 |", 1)):
        probs = []
        rows = m._so_targets(f"## 驗收條款\n{_SO_C}\n## 預期值表\n\n| 條款 | 輸入 | 預期 | 來源 |\n{sep}\n| S1 | 甲 | 「E1x」 | 我猜的先這樣 |\n", probs)[1]
        check(f"S2 分隔列 {sep}:{'照讀、不講' if not want else '講少了分隔列'}", len(rows) == 1 and len(probs) == want, str(probs))
    probs = []
    m._so_targets(_so_plan_text(clauses=_SO_C, table="| S1 | 甲 | " + "乙" * 4100 + " | 丙丁戊己 |"), probs)
    check("S8 太長的列只講一次,不說成 0 格", len(probs) == 1 and "4000" in probs[0]["why"], str(probs))
    roots = []
    try:
        d, v = _so_repo(_so_plan_text(clauses=_SO_C).replace("\n## 驗收條款", "\n<!--\n## 需求原話\n- [Q1] 使用者 2026-12-01\n  > 帶標記\n-->\n\n## 驗收條款"),
                        new={"src/Calc/CalcTest.kt": "class CalcTest : FunSpec({ test(\"a\") { f() shouldBe 77 } })\n", "src/Calc/Latest.kt": "val a = 1\n", "src/Calc/OrderSpec.cs": "class OrderSpec { int a = 2; }\n", "src/Calc/PaymentSpec.kt": "class PaymentSpec { val a = 2 }\n",
                             "src/Calc/Rules.kt": "class Rules : StringSpec({ \"a\" { f() shouldBe 78 } })\n", "src/Calc/Big.kt": "@Test fun a() { assertEquals(7654, f()) }\n//" + "x" * 5_100_000 + "\n"})
        roots.append(d)
        r = run(v, "spec-origin", "P_計劃", expect_rc=0)
        check("S1 整節在註解裡時不說成還沒有這一節", "寫在 HTML 註解裡" in r.stdout and "計劃還沒有" not in r.stdout, r.stdout)
        why = {os.path.basename(x["file"]): x["why"] for x in _so_json(v)["unchecked"]}
        check("S7 繼承 Kotest 的 …Spec 而沒有認得的標註 → 列成沒查,不看檔名;只是叫 …Spec 的一般程式不列", sorted(why) == ["Big.kt", "CalcTest.kt", "Rules.kt"], str(why))
        files = {"OldTest.kt": "class OldTest : TestCase() { fun testA() { assertEquals(4242, f()) } }\n", "Base.kt": "class Base : junit.framework.TestCase() { fun testA() { go(4242) } }\n",
                 "ShopSpec.kt": "object ShopSpec : Spek({ describe(\"a\") { go(4242) } })\n", "Full.kt": "class Full : io.kotest.core.spec.style.FunSpec({ test(\"a\") { go(4242) } })\n",
                 "OwnTest.kt": "class OwnTest : BaseSpec({ test(\"a\") { f() shouldBe 4242 } })\n", "CapTests.cs": "class CapTests { public void A() { Assert.Equal(4242, F()); } }\n",
                 "CapSpecs.cs": "class CapSpecs { It should_cap = () => F().ShouldEqual(4242); }\n", "LawTest.kt": "class LawTest : Mine({ assertEquals(4242, f()) })\n", "PayTest.kt": "class PayTest : Mine({ expect(4242) { f() } })\n", "SavTest.kt": "class SavTest : Mine({ verify { repo.save(4242) } })\n"}
        plain = {"BulkSpec.kt": "class BulkSpec : BaseRule(4242) { /* 見 assertEquals(1) */ val a = \"should be 5\" }\n", "VipSpec.cs": "class VipSpec : Specification<Order> { int Min = 4242; } // Assert later\n",
                 "TestUtils.kt": "fun assertCap(x: Int) { assertEquals(4242, x) }\n", "Helper.kt": "fun assertCap(x: Int) { assertEquals(4242, x) }\n", "Latest.kt": "val ok = expect(4242)\n", "Speck.kt": "class Speck : SpekLike(4242)\n"}
        d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), new={f"src/Calc/{k}": t for k, t in {**files, **plain}.items()})
        roots.append(d)
        got = sorted(os.path.basename(x["file"]) for x in _so_json(v)["unchecked"])
        check("S7 看得出是測試、但沒有認得的標註 → 都列成沒查(JUnit 3、Spek、Kotest 全名、自訂基底、名字像測試又有斷言)", set(files) <= set(got), str(sorted(set(files) - set(got))))
        check("S7 一般程式不列:名字叫 …Spec 而斷言字樣只在註解或字串裡、有斷言字樣而名字不像測試", not set(plain) & set(got), str(got))
        check("S7 讀不了的檔講真正的原因,不說成裡面沒有測試", "沒有認得" not in why["Big.kt"] and "看不出" in why["Big.kt"], why["Big.kt"])
    finally:
        for x in roots:
            shutil.rmtree(x, ignore_errors=True)


def t_spec_origin_call_shapes():
    """[S5][S15] 布林式斷言的說明字串、驗證呼叫的大括號、CsvSource 不影響欄位的旗標。判準來源:代碼審第 3 輪正確性席與邊界席的重現;預期值照 NUnit、MockK、JUnit 5 的簽名手寫。
    翻紅釘:各道還原 → 對應那條紅。"""
    import shutil
    csv = "import org.junit.jupiter.params.ParameterizedTest\nclass CsvTest {\n    @ParameterizedTest\n    @CsvSource(%s)\n    fun calc(x: Int, want: Int) { assertEquals(want, f(x)) }\n}\n"
    roots = []

    def ask(new, base=None):
        d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), base=base, new=new)
        roots.append(d)
        j = _so_json(v)
        return sorted(_so_vals(j["ask"] + j["rest"])), j
    try:
        shapes = (("布林式加說明", 'Assert.That(svc.Cap(4242) > 7788, "limit 5533");', ["7788"]), ("只有布林式", "Assert.That(svc.Cap(4242) > 7789);", ["7789"]),
                               ("說明是函式", 'Assert.That(svc.Cap(4242) >= 7787, () => "limit 5533");', ["7787"]), ("條件式寫法照舊", 'Assert.That(svc.Cap(4242), Is.EqualTo(7786), "limit 5533");', ["7786"]),
                               ("布林式配 Is.True", "Assert.That(svc.Cap(4242) == 7785, Is.True);", ["7785"]), ("大於配 Is.Not.False", "Assert.That(svc.Cap(4242) > 7784, Is.Not.False);", ["7784"]),
                               ("具名的說明", 'Assert.That(svc.Cap(4242) > 7783, message: "limit 5533");', ["7783"]), ("等於配別的說明", "Assert.That(svc.Cap(4242) == 7779, Texts.Limit5533);", ["7779"]), ("說明是別的東西", "Assert.That(svc.Cap(4242) != 7782, Texts.Limit5533);", ["7782"]),
                               ("只有約束、沒有值", "Assert.That(svc.Ready(), Is.True); Assert.That(svc.Name(), Is.Not.Null); Assert.That(svc.List(), Is.Empty); Assert.That(svc.Cap(1), Is.EqualTo(7781));", ["7781"]),
                               ("泛型不當成比大小", "Assert.That(svc.Get<int>(4242), Is.GreaterThan(7780).And.LessThan(7790));", ["7780", "7790"]), ("自己的列舉照查", "Assert.That(svc.State(), Is.EqualTo(State.Paid));", ["Paid"]),
                               ("Equal 一串", "list.Should().Equal(7771, 7772, 7773);", ["7771", "7772", "7773"]), ("Equal 一個清單加理由", 'list.Should().Equal(want, "limit 5533");', []),
                               ("約束字樣在字串裡", 'Assert.That(svc.Msg(), Does.Contain("Is.Valid7736 Has.Items7737"));', ["Has", "Is", "Items7737", "Valid7736"]), ("約束接字串再接約束", 'Assert.That(svc.Msg(), Is.EqualTo("E72x") | Is.EqualTo("E73x"));', ["E72x", "E73x"]),
                               ("連續照順序", "list.Should().ContainInConsecutiveOrder(7741, 7742);", ["7741", "7742"]), ("沒有照順序", "list.Should().NotContainInOrder(7743, 7744);", ["7743", "7744"]), ("沒有連續照順序", "list.Should().NotContainInConsecutiveOrder(7745, 7746);", ["7745", "7746"]),
                               ("第幾個", 'list.Should().HaveElementAt(31, "E71x", "limit 5533");', ["31", "E71x"]), ("不在範圍", 'x.Should().NotBeInRange(7761, 7762, "limit 5533");', ["7761", "7762"]),
                               ("在範圍加理由", 'x.Should().BeInRange(7763, 7764, "limit 5533");', ["7763", "7764"]),
                  ("其中一個", "x.Should().BeOneOf(7751, 7752);", ["7751", "7752"]), ("照順序", "list.Should().ContainInOrder(7753, 7754);", ["7753", "7754"]))
        _got, j = ask({_SO_CS: _so_cs(*(("[Fact]", f"A{i}", "", body) for i, (_n, body, _w) in enumerate(shapes)))})      # 一個專案放全部寫法,逐支看問了什麼
        per = {}
        for it in j["ask"] + j["rest"] + j["degraded"]:
            for t in it["tests"]:
                per.setdefault(t, []).extend(_so_vals([it]))
        for i, (nm, _b, want) in enumerate(shapes):
            check(f"S5 C# {nm}", sorted(per.get(f"A{i}", [])) == want, str(per.get(f"A{i}")))
        one = _so_kt(("v", "verify(exactly = 31) { repo.save(4242) }"))
        got, j = ask({_SO_KT: one})
        check("S5 驗證呼叫:次數與大括號裡的值都查", got == ["31", "4242"], str(got))
        got, j = ask({_SO_KT: one.replace("verify(", "coVerify(")})
        check("S5 coVerify 一樣", got == ["31", "4242"], str(got))
        got, j = ask({_SO_KT: one.replace("4242", "4343")}, base={_SO_KT: one})
        check("S11 只改大括號裡的值也算改過", got == ["4343"], str(got))
        got, j = ask({_SO_KT: _so_kt(("m", 'assertTrue(ok()) { "limit 5533" }'))})
        check("S5 一般斷言尾端的說明照舊不查", got == [], str(got))
        for nm, args, want in (("不影響欄位的旗標", 'value = ["3,70", "5,81"], ignoreLeadingAndTrailingWhitespace = true', ["70", "81"]), ("直接列加旗標", '"3,70", "5,81", nullValues = ["N9,K7"]', ["70", "81"]),
                               ("一個清單", '["3,70", "5,81"]', ["70", "81"]), ("另外兩個不影響欄位的旗標", 'value = ["3,70"], emptyValue = "EE9", maxCharsPerColumn = 99', ["70"]),
                               ("單引號前面有空白", "\"3, 'E8x,E9x'\"", ["E8x", "E9x"]), ("單引號裡有逗號", "\"'8,9',70\", \"'a b' , 81\"", ["70", "81"]), ("換了分隔字元", "value = [\"3;7,81\"], delimiter = ';'", [])):
            got, j = ask({"app/src/test/java/CsvTest.kt": csv % args})
            check(f"S15 CsvSource {nm}", got == want, f"{got} {j['unchecked']}")
        check("S15 CsvSource 的欄位大到標準庫不收時照逗號切,不當掉", len(_load_lumos_inproc()._so_csv_cells("3," + "9" * 140000)) == 2)
    finally:
        for x in roots:
            shutil.rmtree(x, ignore_errors=True)


def t_spec_origin_rc_zero_stays_zero():
    """[S12] 本來放行(回 0)的計劃,加上需求原話、有沒確認的值、有暫定測試之後,規格閘與 spec-trace 照樣回 0;規格閘的題數把降級的也算進去;舊計劃與生效日照全庫同一支判法。
    判準來源:計劃預期值表 S12;代碼審第 3 輪整合席(原本的比對兩邊都是 1,改壞看不出來)與架構對齊席。翻紅釘:把摘要算進回傳碼 → 回傳碼那幾條紅;題數漏算降級 → 題數那條紅;自己另算新舊計劃 → 最後一條紅。"""
    import shutil
    low = "\n## 實務隱患\n" + "\n".join("- " + x for x in _SG_EXCL_ALL) + "\n" + _SG_ROLLBACK
    cl = "- [S1] 系統應回 200 [test:t_ok]\n"
    old, new = _so_kt(("a", 'assertEquals("# order", f())')), _so_kt(("a", 'assertEquals("# less ice", f())'))
    roots = []
    try:
        for nm, kw in (("沒有原話", {}), ("有原話", {"quotes": _SO_Q}), ("有原話與不合格的舉證", {"quotes": _SO_Q, "claims": "| S1 | 人說的 | Q1「沒有這句」 |"})):
            d, v = _so_repo(_so_plan_text(clauses=cl, **kw) + low, base={_SO_KT: old}, new={_SO_KT: new})
            roots.append(d)
            a, b = run(v, "spec-gate", "P_計劃", "--no-run"), run(v, "spec-trace", "P_計劃")
            check(f"S12 {nm}:本來回 0 的兩支都回 0", (a.returncode, b.returncode) == (0, 0), f"{a.returncode} {b.returncode} {a.stdout[-500:]}")
            if kw:
                check(f"S12 {nm}:摘要與暫定都有印(證明真的走到)", "細節出處: 條款" in a.stdout and "測試暫定" in b.stdout, a.stdout[-400:] + b.stdout)
                check(f"S12 {nm}:題數跟清單三段加起來一樣,降級的「#」也算", (lambda j: j["degraded"] and f"的值 {len(j['ask']) + len(j['rest']) + len(j['degraded'])} 題" in a.stdout)(_so_json(v)), a.stdout[-400:])
        d, v = _so_repo(_so_plan_text(clauses=cl).replace("created: 2026-12-16\n", "") + low)
        roots.append(d)
        keep = os.environ.get("LUMOS_SPEC_ORIGIN_SINCE")
        try:
            os.environ["LUMOS_SPEC_ORIGIN_SINCE"] = "2999-01-01"
            r = run(v, "spec-gate", "P_計劃", "--no-run")
            os.environ["LUMOS_SPEC_ORIGIN_SINCE"] = "2026-01-01"
            r2 = run(v, "spec-gate", "P_計劃", "--no-run")
        finally:
            os.environ.pop("LUMOS_SPEC_ORIGIN_SINCE", None) if keep is None else os.environ.__setitem__("LUMOS_SPEC_ORIGIN_SINCE", keep)
        check("S16 讀不到日期的計劃當成今天:生效日在未來不提醒、在過去才提醒", "還沒有 ## 需求原話" not in r.stdout and "還沒有 ## 需求原話" in r2.stdout, r.stdout[-300:] + r2.stdout[-300:])
    finally:
        for x in roots:
            shutil.rmtree(x, ignore_errors=True)


def t_spec_origin_only_touched_old_files():
    """[S5] 改動前的程式只認這次改到的檔:別支沒被改到的檔剛好有同一個值,照樣要問。判準來源:計劃〈AI 自己補的決定〉2;代碼審第 3 輪整合席。
    翻紅釘:舊版改成查整個專案 → 第一條紅。"""
    import shutil
    main, other = "app/src/main/java/Menu.kt", "app/src/main/java/Const.kt"
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), base={main: 'val a = "E777"\n', other: 'val b = "E999"\n'},
                    new={main: 'val a = "E777"\nval c = 1\n', _SO_KT: _so_kt(("a", 'assertEquals("E999", f())'), ("b", 'assertEquals("E777", g())'))})
    try:
        j = _so_json(v)
        check("S5 只在沒改到的檔裡有的值照問", _so_vals(j["ask"]) == ["E999"], str(j["ask"]))
        check("S5 改到的那支舊檔有的不問、集中列出", j["from_old"] == ["E777"], str(j["from_old"]))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_origin_reply_edges():
    """[S10] 題號在鎖裡照最新的計劃算;`-` 開頭的原話記得進去;回答讓判門變嚴時有講;提示寫明不准代答。判準來源:計劃〈範圍〉4;代碼審第 1 輪通才、邊界、整合、資安四席。
    翻紅釘:照鎖外的舊計劃算編號 → 第一條紅;提示改回分開寫的 --quote → 第三條紅;不比前後判門 → 第四條紅。"""
    import shutil, io, contextlib
    roots = []
    cl = "- [S1] 當印配料,系統 應 在前面加「+」 [test:plus]\n"

    def make():
        d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=cl) + "\n## 實務隱患\n\n" + "".join(f"- {x}\n" for x in _SG_EXCL_ALL), new={_SO_KT: _so_kt(("plus", 'assertEquals("+ Egg", line(item("Egg")))'))})
        roots.append(d)
        return v, v / "Projects" / "P_計劃.md"
    try:
        v, p = make()
        m = _load_lumos_inproc()
        qid = _so_json(v)["ask"][0]["id"]
        env = m.Env(Path(v))
        keep = m._situation_rule_read

        def other_first(path):      # 進鎖之前別的會談先記了一筆 Q2
            t = path.read_text(encoding="utf-8")
            if "[Q2]" not in t:
                path.write_text(t.replace("  > 配料帶標記\n", "  > 配料帶標記\n- [Q2] 使用者 2026-12-01\n  > 別人先記的\n", 1), encoding="utf-8")
            return keep(path)
        m._situation_rule_read = other_first
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                rc = m.cmd_spec_origin(env, "P_計劃", answer=qid, quote="可以啊", as_is=True)
        finally:
            m._situation_rule_read = keep
        t = p.read_text(encoding="utf-8")
        check("S10 編號照鎖裡讀到的計劃算,不撞號", rc == 0 and "- [Q3] 使用者" in t and t.count("- [Q2]") == 1, t)
        v, p = make()
        run(v, "spec-origin", "P_計劃", "--answer", qid, "--quote=-不要加號", expect_rc=0)
        check("S10 開頭是減號的原話記得進去", "  > -不要加號\n" in p.read_text(encoding="utf-8"), "")
        v, p = make()
        r = run(v, "spec-origin", "P_計劃", expect_rc=0)
        check("S10 提示用 --quote= 的寫法,並寫明不准代答", "--quote=" in r.stdout and "不要自己代填" in r.stdout, r.stdout)
        r = run(v, "spec-origin", "P_計劃", "--answer", qid, "--quote", "不要 +,而且要扣款、刪除資料庫 DROP TABLE", expect_rc=0)
        check("S10 這句話讓計劃從風險低變高 → 有講", "從風險低變成風險高" in r.stdout, r.stdout)
    finally:
        for x in roots:
            shutil.rmtree(x, ignore_errors=True)


def t_spec_origin_gaps_value_shapes():
    """[補洞 S1][補洞 S2] 第一段末輪留下的寫法:前綴後面接底線的數字、兩個 $ 的原始字串、收一串值的斷言、ClassicAssert、清單加理由、約束鏈後面的屬性、名字叫 …Spec 的一般程式。
    判準來源:問題單〈細節出處檢查第一段末輪小問題〉第 1 到 7 條;預期值照 C# 規格與 FluentAssertions、NUnit 的簽名手寫。翻紅釘:各條還原 → 對應那條紅;每條旁邊都有一個照舊的鄰居。"""
    import shutil
    roots = []

    def look(new):
        d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), new=new)
        roots.append(d)
        j = _so_json(v)
        per = {}
        for it in j["ask"] + j["rest"] + j["degraded"]:
            for t in it["tests"]:
                per.setdefault(t, []).extend(_so_vals([it]))
        return per, {x["file"]: x["why"] for x in j["unchecked"]}
    try:
        shapes = (("二進位前綴接底線", "Assert.Equal(0b_0010_1010, f());", ["42"]), ("十六進位前綴接底線", "Assert.Equal(0x_F_F, f());", ["255"]), ("照舊:中間的底線", "Assert.Equal(0b0010_1011, f());", ["43"]),
                  ("兩個 $ 的原始字串", 'Assert.Equal($$"""{"c": {"zip": 98101}}""", f());', ["98101", "c", "zip"]), ("兩個 $ 裡真的變數", 'Assert.Equal($$"""{"zip": {{n98102}}, "k": E71x}""", f());', ["E71x", "k", "zip"]),
                  ("三個大括號是一個字面加變數", 'Assert.Equal($$"""E72x{{{n98103}}}""", f());', ["E72x"]), ("照舊:一個 $ 的變數", 'Assert.Equal($"""E73x {n98104}""", f());', ["E73x"]),
                  ("照順序加理由", 'list.Should().ContainInOrder(want, "reason 5533");', []), ("不照順序加理由", 'list.Should().NotContainInOrder(want, "reason 5533");', []),
                  ("連續加理由", 'list.Should().ContainInConsecutiveOrder(new[] { 7701, 7702 }, "reason 5533");', ["7701", "7702"]), ("不連續加理由", 'list.Should().NotContainInConsecutiveOrder(want, "reason 5533");', []),
                  ("照舊:一串字串", 'list.Should().ContainInOrder("E74x", "E75x");', ["E74x", "E75x"]), ("照舊:變數後面接值", "list.Should().ContainInOrder(first, 7703);", ["7703"]),
                  ("一串 BeEqualTo", "list.Should().BeEqualTo(7771, 7772);", ["7771", "7772"]), ("一串 BeEquivalentTo", "list.Should().BeEquivalentTo(7111, 7222);", ["7111", "7222"]),
                  ("一串 NotBeOneOf", "x.Should().NotBeOneOf(7113, 7223);", ["7113", "7223"]), ("等價加單字理由", 'x.Should().BeEquivalentTo(7112, "rounding");', ["7112"]), ("選項後面的理由", 'x.Should().BeEquivalentTo(7114, o => o.Strict(), "limit 5533");', ["7114"]),
                  ("比較器後面的理由", 'list.Should().Equal(want, new CapComparer(), "limit 5533");', []), ("寫了 because 的理由", 'x.Should().BeEquivalentTo(7115, because: "limit 5533");', ["7115"]), ("字串裡有箭號仍是值", 'list.Should().ContainInOrder("E81x", "a => E82x");', ["=>", "E81x", "E82x", "a"]),
                  ("兩個 $ 裡變數帶一層大括號", 'Assert.Equal($$"""E83x {{ new { Id = 99005 }.Id }}""", f());', ["E83x"]), ("照舊:等價加理由", 'x.Should().BeEquivalentTo("E76x", "because reason 5533");', ["E76x"]),
                  ("約束後面的屬性", "Assert.That(f(), Is.EqualTo(7755).And.Positive);", ["7755"]), ("約束後面再接帶值的", "Assert.That(f(), Is.EqualTo(7756).Or.EqualTo(7757));", ["7756", "7757"]),
                  ("照舊:自己的列舉", "Assert.That(f(), Is.EqualTo(Level.Gold).And.Not.Null);", ["Gold"]),
                  ("ClassicAssert 跟認得的混用", 'Assert.Equal("E77x", g()); ClassicAssert.AreEqual(7788, f());', ["7788", "E77x"]), ("ClassicAssert 參數反過來", "ClassicAssert.AreEqual(f(4242), 7789);", ["7789"]))
        per, why = look({_SO_CS: _so_cs(*(("[Fact]", f"A{i}", "", body) for i, (_n, body, _w) in enumerate(shapes)), ("[Fact]", "Other", "", 'Assert.Equal("E78x", g()); MoneyAssert.Same(7790, f());'))})
        for i, (nm, _b, want) in enumerate(shapes):
            check(f"補洞 S1 C# {nm}", sorted(per.get(f"A{i}", [])) == want, str(per.get(f"A{i}")))
        check("補洞 S1 自訂的 XxxAssert 跟認得的混用 → 講沒查", "Other" in why.get(_SO_CS, "") and "1 處" in why[_SO_CS], str(why))
        per, why = look({_SO_KT: _so_kt(("soft", "SoftAssertions.assertEquals(7117, f())"), ("超過上限要擋", "assertEquals(7118, f())"))})
        check("補洞 S1 ★對照★ 前面多一層類別名、後半段認得的 → 照列值,不說沒查", per.get("soft") == ["7117"] and _SO_KT not in why, f"{per} {why}")
        check("補洞 S1 中文開頭的 Kotlin 測試,裡面的值照列", per.get("超過上限要擋") == ["7118"], f"{per} {why}")
        plain = "class RetrySpec {\n    fun shouldRetry(n: Int) = n < 7\n    fun run(p: RetrySpec) = if (p.shouldRetry(3)) 1 else 0\n}\n"
        files = {"app/src/main/java/RetrySpec.kt": plain, "app/src/main/java/PriceSpec.kt": "class PriceSpec : Base() {\n    init { run { total() shouldBe 77 } }\n}\n",
                 "lib/CapSpec.cs": "public class CapSpec\n{\n    void It() { Cap().Should().Be(78); }\n}\n"}
        _per, why = look(files)
        check("補洞 S2 一般程式叫 …Spec、裡面是 shouldRetry → 不列", "app/src/main/java/RetrySpec.kt" not in why, str(why))
        check("補洞 S2 ★對照★ 真的有 shouldBe、Should() 的照列", {"app/src/main/java/PriceSpec.kt", "lib/CapSpec.cs"} <= set(why), str(why))
    finally:
        for x in roots:
            shutil.rmtree(x, ignore_errors=True)


def t_spec_origin_late_alarm():
    """[補洞 S3] 算完那一瞬間才到期的鬧鐘:收尾要把它丟掉,不能等還原之後才送到、把整支指令結束掉。判準來源:問題單第 8 條;POSIX「設成忽略會丟掉還沒送到的訊號」。
    翻紅釘:收尾改回直接還原 → 子程序被訊號結束、這條紅。"""
    import signal, subprocess as _sp
    if not hasattr(signal, "SIGALRM"):
        check("補洞 S3 這個系統沒有鬧鐘訊號,不適用", True)
        return
    code = ("import importlib.machinery as a, importlib.util as b, os, signal, sys\n"
            "l = a.SourceFileLoader('lm', sys.argv[1]); m = b.module_from_spec(b.spec_from_loader('lm', l)); l.exec_module(m)\n"
            "def work():\n"                      # 訊號先擋住再送:等於「已經到期、還沒送到」
            "    signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGALRM}); os.kill(os.getpid(), signal.SIGALRM); return 9\n"
            "got = m._so_hard_limit(work, 5)\n"
            "signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGALRM})\n"
            "print(got, signal.getsignal(signal.SIGALRM) is signal.SIG_DFL, signal.getitimer(signal.ITIMER_REAL)[0])\n")
    r = _sp.run([sys.executable, "-c", code, str(Path(__file__).resolve().parent / "lumos")], capture_output=True, text=True, timeout=60)
    check("補洞 S3 還沒送到的鬧鐘在收尾時丟掉,結果留著、處理方式還回去", r.returncode == 0 and r.stdout.split() == ["9", "True", "0.0"], f"rc={r.returncode} {r.stdout}{r.stderr[-300:]}")


_SO_P = "- [P1] Claude 2026-12-01\n  > 1. 一次最多問 70 題\n  > 2. 編號前面加「※」\n"
_SO_PC = "- [S1] 當列題,系統 應 最多 70 題 [test:cap]\n- [S2] 當列題,系統 應 編號前面加「※」 [test:mark]\n- [S3] 當列題,系統 應 每題不超過 99 字 [test:len]\n"


def t_spec_origin_agreed_values():
    """[補洞 S4][補洞 S5] 「AI 提案、人同意」:提案原文與人的回覆原文都留著、逐字核對;值要真的在那份提案裡;跟人說的分開標、不再拿去問。判準來源:派工任務說明甲第 3 項。
    翻紅釘:值不核對提案 → S3 那條紅;同意過的值併進人說的 → 分開標那條紅;同意過的值照問 → 不再問那條紅。"""
    import shutil
    claims = "| S1 | AI 提案、人同意 | P1「最多問 70 題」 |\n| S2 | 人說的 | Q1「照建議做」 |\n| S3 | AI 提案、人同意 | P1「一次最多問 70 題」 |"
    roots = []

    def look(quotes, claims=claims, p=_SO_P):
        d, v = _so_repo(_so_plan_text(quotes=quotes, clauses=_SO_PC, claims=claims) + "\n## AI 提案\n\n" + p,
                        new={_SO_KT: _so_kt(("cap", "assertEquals(70, f())"), ("mark", 'assertEquals("※", f())'), ("len", "assertEquals(99, f())"))})
        roots.append(d)
        return v, _so_json(v)
    try:
        v, j = look("- [Q1] 使用者 2026-12-02 同意 P1\n  > 照建議做\n")
        check("補洞 S4 值在提案裡、人同意過 → 另一類,不是人說的也不是 AI 補的", j["claims"]["S1"]["state"] == "agreed", str(j["claims"]["S1"]))
        check("補洞 S4 依據把提案與人的回覆都印出來", any("P1「最多問 70 題」" in b for b in j["claims"]["S1"]["basis"]) and any("Q1「照建議做」" in b for b in j["claims"]["S1"]["basis"]), str(j["claims"]["S1"]))
        check("補洞 S4 拿同意那句當人說的 → 缺值,仍是 AI 補的", j["claims"]["S2"]["state"] == "ai" and "※" in j["claims"]["S2"]["why"], str(j["claims"]["S2"]))
        check("補洞 S4 提案裡沒有的值 → AI 補的", j["claims"]["S3"]["state"] == "ai" and "99" in j["claims"]["S3"]["why"], str(j["claims"]["S3"]))
        check("補洞 S5 同意過的值不再問、集中列一行", _so_vals(j["ask"] + j["rest"] + j["degraded"]) == ["99"] and j["from_agreed"] == ["70", "※"], f"{j['ask']} {j.get('from_agreed')}")
        prov = {x["test"]: x["why"] for x in j["provisional"]}
        check("補洞 S5 綁的條款人同意過、值也同意過 → 不標暫定", "cap" not in prov and "len" in prov, str(prov))
        r = run(v, "spec-origin", "P_計劃", expect_rc=0)
        check("補洞 S4 人讀版分開標、條款小計分開數", "S1 AI 提案、人同意 — P1「最多問 70 題」" in r.stdout and "AI 提案、人同意 1/AI 補的 2" in r.stdout and "只在人同意過的 AI 提案找到(2 個)" in r.stdout, r.stdout)
        tr = run(v, "spec-trace", "P_計劃")
        check("補洞 S4 spec-trace 也分開標", "出處:AI 提案、人同意" in tr.stdout, tr.stdout)
        _v, j = look("- [Q1] 使用者 2026-12-02 同意 P1\n  > 照建議做\n- [Q2] 使用者 2026-12-03 答 v-00000000 另有說法「70」\n  > 太多了,少一點\n")
        check("補洞 S5 同意之後又改口 → 那個值不算同意", j["claims"]["S1"]["state"] == "ai" and "70" in _so_vals(j["ask"] + j["rest"]), str(j["claims"]["S1"]))
        _v, j = look("- [Q1] 使用者 2026-12-02 答 v-00000000 另有說法「70」\n  > 太多了\n- [Q2] 使用者 2026-12-03 同意 P1\n  > 好,照建議做\n")
        check("補洞 S5 先說別的、後來才同意 → 以後面那筆為準", j["claims"]["S1"]["state"] == "agreed", str(j["claims"]["S1"]))
        _v, j = look("- [Q1] 使用者 2026-12-02 同意 P1\n  > 照建議做\n- [Q2] 使用者 2026-12-03 答 v-00000000 另有說法「70」\n  > 太多了\n- [Q3] 使用者 2026-12-04 同意 P1\n  > 好\n")
        check("補洞 S5 同意、改口、又同意 → 以最後那筆為準", j["claims"]["S1"]["state"] == "agreed", str(j["claims"]["S1"]))
        d, v = _so_repo(_so_plan_text(quotes="- [Q1] 使用者 2026-12-02 同意 P1\n  > 照建議做\n", clauses=_SO_PC) + "\n## AI 提案\n\n" + _SO_P, new={_SO_KT: _so_kt(("both", "val n = 70\n        assertEquals(70, f(n))"), ("only", "val n = 81\n        assertEquals(81, f(n))"))})
        roots.append(d)
        j = _so_json(v)
        check("補洞 S5 同一個值在提案也在測試輸入 → 先算人同意過的提案", j["from_agreed"] == ["70"] and j["from_input"] == ["81"], f"{j['from_agreed']} {j['from_input']}")
        _v, j = look("- [Q1] 使用者 2026-12-01 同意 P1\n  > 照建議做\n", claims="| S1 | AI 提案、人同意 | P1「最多問 70 題」 |\n| S2 | 人說的 | P1「※」 |")
        check("補洞 S4 提案跟回覆同一天 → 算同意", j["claims"]["S1"]["state"] == "agreed", str(j["claims"]["S1"]))
        check("補洞 S4 寫「人說的」卻引提案編號 → 不算人說的", j["claims"]["S2"]["state"] == "ai" and "Q 編號" in j["claims"]["S2"]["why"], str(j["claims"]["S2"]))
        _v, j = look("- [Q1] 使用者 2026-12-02 同意 P1\n  > 照建議做\n- [Q2] 使用者 2026-12-02\n  > 每題不超過 99 字\n", claims="| S3 | AI 提案、人同意 | P1「一次最多問」;Q2「不超過 99 字」 |\n| S1 | AI 提案、人同意 | Q1「照建議做」 |")
        check("補洞 S4 一半人說的、一半提案的可以寫在同一列", j["claims"]["S3"]["state"] == "agreed", str(j["claims"]["S3"]))
        check("補洞 S4 這一類至少要引一筆提案", j["claims"]["S1"]["state"] == "ai" and "P" in j["claims"]["S1"]["why"], str(j["claims"]["S1"]))
    finally:
        for x in roots:
            shutil.rmtree(x, ignore_errors=True)


def t_spec_origin_agreed_not():
    """[補洞 S6] 不算同意的:概括授權、否定或反問、看不出同意、沒指到哪份提案、提案比回覆晚、提案編號重複或沒引文。判準來源:派工任務說明甲第 3 項(概括授權不算同意某個值)。
    翻紅釘:拿掉授權字樣的判斷 → 前幾條紅;不看日期先後 → 提案較晚那條紅。"""
    from types import SimpleNamespace
    m = _load_lumos_inproc()

    def state(say, p=_SO_P, head="- [Q1] 使用者 2026-12-02 同意 P1\n"):
        text = _so_plan_text(quotes=f"{head}  > {say}\n", clauses=_SO_PC, claims="| S1 | AI 提案、人同意 | P1「最多問 70 題」 |") + ("\n## AI 提案\n\n" + p if p else "")
        _has, quotes, bad = m._so_quotes(text)
        got = m._so_claims(text, quotes, None, m._so_deadline())
        return got["claims"]["S1"]["state"], SimpleNamespace(quotes=quotes, bad=bad, why=got["claims"]["S1"]["why"], has70=m._so_agreed_source(quotes).has("num", "70"))
    for say in ("好", "可以", "照建議做", "同意", "OK", "就這樣", "好的,照建議做。", "那就照你的建議做吧", "照提案", "照做", "好,可以!", "沒問題,照上面的做法進行", "我同意", "Yes, go ahead.", "對 對", "好\n  >\n  > 照做"):
        check(f"補洞 S6 ★對照★「{say}」算同意", state(say)[0] == "agreed", say)
    for say in ("交給你裁決", "進入無人值守,交給你裁決、簽署", "好,你全權決定", "你自己決定就好", "無人值守", "看著辦", "up to you", "不好", "先不要", "可以嗎", "這是什麼意思", "不同意",
                "我不贊成", "不採用", "我沒有同意", "好,但要 99 題", "好,不過 70 太多了", "ok but make it 99", "好,等一下", "好?", "好,為什麼是 70", "可以,但是他怎麼判斷?", "可以怎麼做?", "照建議做,只是 70 題太長", "對吧?", "70 太多了,可以少一點",
                "好,你處理就好", "都可以", "好不好", "照你想的做", "照", "好了嗎", "同意一半", "可以少一點", "對吧", "是吧", "可以吧", "嗯", "嗯…", "好...", "好...照做", "好…", "好。。。", "好,,,", "好、、", "。。好", "好是好", "可以是可以", "行是行", "我沒錯", "好" * 61, "好\n  > 但是改成 99"):
        st, j = state(say)
        check(f"補洞 S6「{say}」不算同意那份提案", st == "ai" and not j.has70, f"{say} {j.why}")
    st, j = state("交給你裁決")
    check("補洞 S6 不算的要講為什麼", any(x["id"] == "Q1" and "授權" in x["why"] for x in j.bad), str(j.bad))
    check("補洞 S6 同意之外還有別的話也要講", any("整句" in x["why"] for x in state("好,但要 99 題")[1].bad), str(state("好,但要 99 題")[1].bad))
    check("補洞 S6 那句話本身仍是原話", [x["id"] for x in j.quotes] == ["Q1"], str(j.quotes))
    check("補洞 S6 沒寫同意哪一份 → 不算", state("照建議做", head="- [Q1] 使用者 2026-12-02\n")[0] == "ai")
    st, j = state("照建議做", head="- [Q1] 使用者 2026-12-02 同意 P7\n")
    check("補洞 S6 指到不存在的提案 → 不算並講", st == "ai" and any("P7" in x["why"] for x in j.bad), str(j.bad))
    st, j = state("照建議做", p=_SO_P.replace("2026-12-01", "2026-12-05"))
    check("補洞 S6 提案比回覆晚 → 不算並講", st == "ai" and any("晚" in x["why"] for x in j.bad), str(j.bad))
    st, j = state("照建議做", p=_SO_P + _SO_P)
    check("補洞 S6 提案編號重複 → 不算並講", st == "ai" and any(x["id"] == "P1" and "重複" in x["why"] for x in j.bad), str(j.bad))
    st, j = state("照建議做", p="- [P1] Claude 2026-12-01\n")
    check("補洞 S6 提案沒有原文 → 不算並講", st == "ai" and any(x["id"] == "P1" for x in j.bad), str(j.bad))
    st, j = state("照建議做", p="<!--\n" + _SO_P + "-->\n")
    check("補洞 S6 提案寫在註解裡 → 不算並講", st == "ai" and any(x["id"] == "P1" and "註解" in x["why"] for x in j.bad), str(j.bad))
    st, j = state("照建議做", p="")
    check("補洞 S6 沒有提案那一節 → 不算,講要放在哪一節", st == "ai" and any("## AI 提案" in x["why"] for x in j.bad), str(j.bad))
    st, j = state("照建議做", head="- [Q1] 使用者 2026-12-02 同意 P1-P3\n")
    check("補洞 S6 標頭寫歪 → 講同意那一段怎麼寫", st == "ai" and any("同意 P1、P2" in x["why"] for x in j.bad), str(j.bad))


def t_choice_clause_ok_reads_quotes():
    """[補洞 S7] 選擇點認「人確認過」也讀〈需求原話〉:條款在〈出處舉證〉裡核對過、是人說的或人同意過的提案就算(含 --answer 記下的回答);沒核對過、原本就這樣、只是授權的不算。
    判準來源:派工任務說明甲第 2 項。翻紅釘:不看舉證 → 前兩條紅;只要有舉證列就算 → 後面幾條紅。"""
    m = _load_lumos_inproc()
    plan = "Projects/選擇_計劃.md"

    def ok(quotes, claims, p=""):
        t = _so_plan_text(quotes=quotes, clauses=_SO_PC, claims=claims) + ("\n## AI 提案\n\n" + p if p else "")
        return m._ChoiceClauseOk(lambda _p: t, list).ok(plan, "S1")
    said, row = "- [Q1] 使用者 2026-12-02\n  > 最多 70 題\n", "| S1 | 人說的 | Q1「最多 70 題」 |"
    check("補洞 S7 條款舉證是人說的 → 算確認過", ok(said, row))
    check("補洞 S7 --answer 照這樣、條款引用那筆 → 算", ok("- [Q1] 使用者 2026-12-02 答 v-00000000 照這樣「70」\n  > 可以啊\n", "| S1 | 人說的 | Q1「可以啊」 |"))
    check("補洞 S7 人同意過的提案 → 算", ok("- [Q1] 使用者 2026-12-02 同意 P1\n  > 照建議做\n", "| S1 | AI 提案、人同意 | P1「最多問 70 題」 |", _SO_P))
    check("補洞 S7 ★對照★ 有原話但條款沒舉證 → 不算", not ok(said, ""))
    check("補洞 S7 ★對照★ 引句裡沒有那個值 → 不算", not ok("- [Q1] 使用者 2026-12-02\n  > 最多幾題都行\n", "| S1 | 人說的 | Q1「最多幾題」 |"))
    check("補洞 S7 ★對照★ 原本就這樣不是人確認 → 不算", not ok(said, "| S1 | 原本就這樣 | `a.kt`「70」 |"))
    plain = _SO_PC.replace("[S1]", "[S9]") + "- [S1] 當列題,系統 應 裁決後簽署 [test:t_x]\n"
    check("補洞 S7 ★對照★ 沒有具體值的條款引概括授權那句當人說的 → 不算", not m._so_confirmed_clauses(_so_plan_text(quotes="- [Q1] 使用者 2026-12-02\n  > 進入無人值守,交給你裁決、簽署\n", clauses=plain, claims="| S1 | 人說的 | Q1「交給你裁決」 |")))
    for say, body in (("照建議做", "依建議的方式處理"), ("同意", "同意重試"), ("好,照建議做", "依建議的方式處理")):
        for head in (" 同意 P1", ""):
            check(f"補洞 S7 ★對照★ 沒有具體值的條款引「{say}」當人說的(標頭{head or '沒寫同意'}) → 不算", not m._so_confirmed_clauses(_so_plan_text(quotes=f"- [Q1] 使用者 2026-12-02{head}\n  > {say}\n", clauses=plain.replace("裁決後簽署", body), claims=f"| S1 | 人說的 | Q1「{say}」 |")))
    check("補洞 S7 ★對照★ 整筆只是同意、只引其中兩個字 → 不算", not m._so_confirmed_clauses(_so_plan_text(quotes="- [Q1] 使用者 2026-12-02\n  > 照建議做\n", clauses=plain.replace("裁決後簽署", "依建議的方式處理"), claims="| S1 | 人說的 | Q1「建議」 |")))
    check("補洞 S7 ★對照★ 長回覆只引同意那半句 → 不算", not m._so_confirmed_clauses(_so_plan_text(quotes="- [Q1] 使用者 2026-12-02\n  > 照建議做,另外字要大一點\n", clauses=plain.replace("裁決後簽署", "依建議的方式處理"), claims="| S1 | 人說的 | Q1「照建議做」 |")))
    def mixed(say, body, quote=None):
        return bool(m._so_confirmed_clauses(_so_plan_text(quotes=f"- [Q1] 使用者 2026-12-02\n  > {say}\n", clauses=plain.replace("裁決後簽署", body), claims=f"| S1 | 人說的 | Q1「{quote or say.replace(chr(10) + '  > ', '')}」 |")))
    for say, body in (("好,照建議做,另外字要大一點", "依建議的方式處理"), ("我同意,另外字要大一點", "同意重試"), ("字要大一點。照你建議的方式處理", "依建議的方式處理"), ("你的建議的方式不錯,字要大一點", "依建議的方式處理"),
                      ("字要大一點,重試次數交給你決定", "失敗時重試"), ("我覺得建議很好,字要大一點", "依建議的方式處理"), ("按照上面的方式,字要大一點", "依建議的方式處理"), ("照建議做\n  > 字要大一點", "依建議的方式處理"),
                      ("I agree, but make the font bigger", "agree 之後送出"), ("do it as you suggested, with a bigger font", "as suggested 處理"),
                      ("這樣做就好,字要大一點", "在這樣做完再存檔"), ("我授權,字要大一點", "授權後重試"), ("We mostly AGREE here, bigger font", "agree 之後送出"), ("your plan works, bigger font", "works 之後送出")):
        check(f"補洞 S7 ★對照★ 同意或授權的話混在長回覆裡「{say}」→ 那一段不當依據", not mixed(say, body), say)
    for say, body in (("好,照建議做,另外字要大一點", "把字要大一點這件事做好"), ("交給你決定,但是失敗要重試", "失敗時重試"), ("同意之後才能送出", "在按下同意才能送出"), ("依日期排序", "依日期排序"), ("照建議做\n  > 字要大一點", "把字要大一點這件事做好"),
                      ("失敗時要重\n  > 試三回", "在失敗時處理"), ("按鈕上面放圖示", "在按鈕上面畫圖"), ("照建議做，字要大一點", "把字要大一點這件事做好"), ("交給你決定。失敗要重試", "在失敗時處理")):
        check(f"補洞 S7 同一筆回覆裡人自己講的需求「{say}」→ 照算", mixed(say, body), say)
    check("補洞 S7 ★對照★ 長回覆只引同意那段中間兩個字 → 不算", not mixed("照建議做,另外字要大一點", "依建議的方式處理", "建議"))
    for mark in (",", "\uff0c", "。", "!", "\uff01", "?", "\uff1f", ";", "\uff1b"):
        check(f"補洞 S7 「{mark}」前面只是同意、後面是需求 → 後面照算", mixed(f"照建議做{mark}字要大一點", "把字要大一點這件事做好"), mark)
    check("補洞 S7 ★對照★ 條款講的是引句以外的那一段 → 不算", not mixed("字要大一點,失敗要重試", "在失敗時處理", "字要大一點"))
    check("補洞 S7 ★對照★ 需求本身在講授權、跟條款有別的共用字 → 照算", m._so_confirmed_clauses(_so_plan_text(quotes="- [Q1] 使用者 2026-12-02\n  > 授權失敗要擋下\n", clauses=plain.replace("裁決後簽署", "在授權失敗時擋下"), claims="| S1 | 人說的 | Q1「授權失敗要擋下」 |")) == {"S1"})
    check("補洞 S7 ★對照★ 概括授權 → 不算", not ok("- [Q1] 使用者 2026-12-02 同意 P1\n  > 交給你裁決\n", "| S1 | AI 提案、人同意 | P1「最多問 70 題」 |", _SO_P))
    keep = m._so_claims
    try:
        def boom(*_a, **_k):
            raise ValueError("壞掉")
        m._so_claims = boom
        import contextlib
        import io
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            got = ok(said, row)
        check("補洞 S7 核對時出錯 → 當沒有確認過,不當掉,而且講原因", not got and "ValueError" in err.getvalue() and "沒有人確認過" in err.getvalue(), err.getvalue())
    finally:
        m._so_claims = keep


def t_kotlin_test_name_chinese_start():
    """[補洞 S8] 中文開頭、沒加反引號的 Kotlin 測試名:綁定找得到、選擇點跑得到;英文開頭與反引號的照舊,沒有測試標註的照舊不認。判準來源:派工任務說明甲第 4 項;
    Kotlin 文件的識別字本來就收非英文字母。翻紅釘:測試名規則改回只收英文開頭 → 前兩條紅。"""
    m = _load_lumos_inproc()
    src = "class T {\n    @Test fun 超過上限要擋() {}\n    @Test\n    fun alphaCase() {}\n    @Test fun `有 空白`() {}\n    fun 不是測試() {}\n    @Test fun 數9字() {}\n}\n"
    got = [x.group(1) for x in m.KOTLIN_TEST_RE.finditer(src)]
    check("補洞 S8 認得中文開頭的測試名,沒標註的不認", got == ["超過上限要擋", "alphaCase", "`有 空白`", "數9字"], str(got))
    root = fake = None
    try:
        root, fake = _ck_repo(1, {"超過上限要擋": {"kill": [1]}}, clauses="- [S1] 當超過上限,系統 應 擋下 [test:超過上限要擋]\n",
                              extra={"app/src/test/java/x/ZhTest.kt": "package x\n\nimport org.junit.Test\n\nclass ZhTest {\n    @Test fun 超過上限要擋() {}\n}\n"})
        r = _ck_run(root, fake)
        ev = (_ck_gov(root, kind="choice-kill") or [{}])[0]
        check("補洞 S8 選擇點不拒跑,而且殺得掉", ev.get("verdict") == "killed" and ev.get("killing_test") == "kotlin-junit:超過上限要擋", f"rc={r.returncode} {ev} {r.stdout[-700:]}{r.stderr[-700:]}")
    finally:
        _ck_cleanup(root, fake)


def _zh_name_config(root, rel, text, run_cmd="python3 tests/run.py {method}"):
    """把一個假 repo 換成 Kotlin 或 Java 測試平台,放一支測試檔(不提交)。"""
    import json as _j
    f = Path(root) / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")
    cfg = {"test_profile": "java-junit" if rel.endswith(".java") else "kotlin-junit", "test": {"run_cmd": run_cmd}}
    (Path(root) / ".lumos" / "config.json").write_text(_j.dumps(cfg), encoding="utf-8")


def t_zh_test_name_spec_gate():
    """[補洞 S8] 規格閘:中文開頭、沒加反引號的 Kotlin 測試真的存在就找得到;名字打錯、沒有測試標註、只在註解裡的照舊擋;英文名、反引號、Java、C# 是照舊的鄰居。
    判準來源:協調者 2026-12-16 裁示第 3、4 項。翻紅釘:測試名規則改回只收英文開頭 → 第一條紅;拿掉「要有測試標註」→ 後面照舊擋的紅。"""
    kt = "package x\nclass ZhTest {\n    @Test fun 超過上限要擋() {}\n    @Test fun alphaCase() {}\n    @Test fun `有 空白`() {}\n    fun 沒有標註() {}\n    // @Test fun 只在註解() {}\n}\n"
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "zhname")

    def hang(name):
        _sg_plan2(kg, "甲", [f"- [S1] 系統應回 200 [test:{name}]"])
        return "風險低的測試要真的存在" in run(kg, "spec-gate", "Projects/甲_計劃", "--no-run").stdout
    _zh_name_config(d, "app/src/test/java/x/ZhTest.kt", kt)
    check("補洞 S8 規格閘找得到中文開頭的 Kotlin 測試", not hang("超過上限要擋"))
    for nm in ("alphaCase", "有 空白"):
        check(f"補洞 S8 ★對照★ Kotlin「{nm}」照舊找得到", not hang(nm))
    for nm in ("超過上限要檔", "超過上限", "沒有標註", "只在註解", "betaCase"):
        check(f"補洞 S8 ★對照★「{nm}」不是真的測試 → 照舊擋", hang(nm))
    _zh_name_config(d, "app/src/test/java/x/JaTest.java", "package x;\nclass JaTest {\n    @Test void 超過上限也要擋() {}\n}\n")
    check("補洞 S8 ★對照★ Java 中文名照舊找得到、打錯照舊擋", not hang("超過上限也要擋") and hang("超過上限也要檔"))
    m = _load_lumos_inproc()
    cs = "class T\n{\n    [Fact] public void 超過上限要擋() { }\n    [Theory]\n    [InlineData(1)]\n    public async Task 數量(int n) { }\n    public void 沒有標註() { }\n}\n"
    check("補洞 S8 查過:C# 中文開頭的測試名本來就認得", [x.group(1) for x in m.TEST_METHOD_RE.finditer(cs)] == ["超過上限要擋", "數量"])


def t_zh_test_name_bound_tests():
    """[補洞 S8] 推送前的合約測試檢查:合約綁中文開頭的 Kotlin 測試 → 真的去跑,紅就擋、綠才放;名字打錯照舊直接擋。判準來源:協調者 2026-12-16 裁示第 3 項。
    翻紅釘:測試名規則改回只收英文開頭 → 綠的那條紅(被當成找不到而擋)。"""
    import shutil, subprocess as _sp
    m = _load_lumos_inproc()
    for name, red, want in (("超過上限要擋", False, "green"), ("超過上限要擋", True, "red"), ("超過上限要檔", False, "red"), ("alphaCase", False, "green"), ("alphaCase", True, "red")):
        d = Path(tempfile.mkdtemp(prefix="gctl-zhbt-"))
        try:
            _mk_bound_tests_repo(d, contract_test=name)
            _zh_name_config(d, "app/src/test/java/x/ZhTest.kt", "package x\nclass ZhTest {\n    @Test fun 超過上限要擋() {}\n    @Test fun alphaCase() {}\n}\n")
            rp = d / "tests" / "run.py"
            rp.write_text(rp.read_text(encoding="utf-8").replace("('t_pay_ok',)", "('超過上限要擋', 'alphaCase')").replace("1 passed in 0.01s", "1 tests completed"), encoding="utf-8")
            if red:
                (d / "tests" / "RED").write_text("", encoding="utf-8")
            _sp.run(["git", "-C", str(d), "add", "-A"], capture_output=True)
            _sp.run(["git", "-C", str(d), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--amend", "--no-edit", "--no-verify"], capture_output=True)
            v = m._bound_tests_check(d, "HEAD~1..HEAD")
            blocked = bool(m._codeloop_guard_verdict(d, diff_range="HEAD~1..HEAD").get("blocked"))
            check(f"補洞 S8 合約綁「{name}」、{'測試紅' if red else '測試綠'} → {want}", v["status"] == want, str(v)[:400])
            if want == "red":
                check(f"補洞 S8 「{name}」{'測試紅' if red else '找不到'} → 推送前擋下", blocked, str(v)[:200])
            ran = v.get("ran")
            if name == "超過上限要檔":
                check("補洞 S8 打錯的名字是因為找不到而擋,不是跑了才紅", "超過上限要檔" in str(v) and not ran, str(v)[:400])
        finally:
            shutil.rmtree(d, ignore_errors=True)


def t_zh_test_name_tamper_guard():
    """[補洞 S9] 測試防竄改比對認得中文開頭、沒加反引號的 Kotlin 測試:斷言被改弱、預期值被改、整支刪掉都要列;只改名不列。英文名、反引號、Java 是照舊的鄰居。
    判準來源:協調者 2026-12-16 裁示第 2、3 項。翻紅釘:那套的名稱規則改回只收英文開頭 → 每一條中文名的紅。"""
    import shutil
    K, J = "app/src/test/java/x/CalcTest.kt", "app/src/test/java/x/CalcTest.java"
    roots = []
    try:
        for label, f, mk in (("Kotlin 中文名", K, lambda b, n="超過上限要擋": _tqg_kt(f"    @Test fun {n}() {{\n        val n = f()\n{b}    }}\n", "    @Test fun other() { assertEquals(9, g()) }\n")),
                             ("Kotlin 英文名", K, lambda b, n="alphaCase": _tqg_kt(f"    @Test fun {n}() {{\n        val n = f()\n{b}    }}\n", "    @Test fun other() { assertEquals(9, g()) }\n")),
                             ("Kotlin 反引號", K, lambda b, n="`超過 上限`": _tqg_kt(f"    @Test fun {n}() {{\n        val n = f()\n{b}    }}\n", "    @Test fun other() { assertEquals(9, g()) }\n")),
                             ("Java 中文名", J, lambda b, n="超過上限要擋": "package x;\nclass CalcTest {\n    @Test\n    void " + n + "() {\n        int n = f();\n" + b.replace(")\n", ");\n") + "    }\n    @Test\n    void other() {\n        assertEquals(9, g());\n    }\n}\n")):
            strong = "        assertEquals(3, n)\n"
            root, base, commit = _tqg_repo({f: mk(strong)})
            roots.append(root)
            h = commit({f: mk("        assertTrue(n > 0)\n")})
            check(f"補洞 S9 {label}:斷言改弱要列", ("tq/assert-weakened", f) in _tqg_rules(root, base, h), _tqg_rules(root, base, h))
            h = commit({f: mk("        assertEquals(4, n)\n")})
            check(f"補洞 S9 {label}:預期值被改要列", ("tq/expected-changed", f) in _tqg_rules(root, base, h), _tqg_rules(root, base, h))
            h = commit({f: mk(strong, "改過的名字" if "中文" in label else "renamed")})
            check(f"補洞 S9 {label}:只改名不列", _tqg_rules(root, base, h) == [], _tqg_rules(root, base, h))
            gone = _tqg_kt("    @Test fun other() { assertEquals(9, g()) }\n") if f == K else "package x;\nclass CalcTest {\n    @Test\n    void other() {\n        assertEquals(9, g());\n    }\n}\n"
            h = commit({f: gone})
            check(f"補洞 S9 {label}:整支刪掉要列", ("tq/test-removed", f) in _tqg_rules(root, base, h), _tqg_rules(root, base, h))
    finally:
        for x in roots:
            shutil.rmtree(x, ignore_errors=True)
