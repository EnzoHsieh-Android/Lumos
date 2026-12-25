# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_138_spec_decisions:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 統計 AI 決定翻出與攔下(Projects/統計AI決定翻出與攔下_計劃)──
# 判準來源:計劃〈驗收條款〉S1 到 S6 與〈這份計劃裡 AI 自己補的決定〉;預期數字是照輸入人算的,不呼叫被測函式產生。

_GAD_HEAD = "AI 自己做的決定被翻出、被攔下"


def _gad_seg(out):
    i = out.find(_GAD_HEAD)
    return out[i:] if i >= 0 else ""


def t_gov_ai_decisions_list_counts():
    """[統計AI決定 S1] 動工前清單 3 題(答一題另有說法、一題照這樣)、寫完後清單 2 題(一題指認照這樣那題、一題新的)→ 1 份計劃、翻出 4 題、錯了要改 1、默許 1、還沒回答 2。
    翻紅釘:兩份不合併去重 → 5 題而紅;另有說法與照這樣對調 → 紅;只讀寫完後那份 → 2 題而紅;同一題改口不以後面為準 → 第二段紅。"""
    import shutil
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL, table="| S1 | 甲 | 印「※」 | 甲乙丙丁 |"), base={_SD_KT: _SD_KT_OLD}, new={_SD_KT: _SD_KT_NEW})
    try:
        _t, lid, _r = _sd_mat(v, "before")
        _sd_rec(d, v, lid, [_sd_row(f"早{i}") for i in range(3)])
        yes, no, _wait = [x["id"] for x in _sd_doc(d, "before")["rows"]]
        run(v, "spec-origin", "P_計劃", "--answer", yes, "--quote=照這樣就好", "--as-is", expect_rc=0)
        run(v, "spec-origin", "P_計劃", "--answer", no, "--quote=不要,要印說明", expect_rc=0)
        _t, lid, _r = _sd_mat(v, "after")
        w = {"file": _SD_KT, "quote": "return name.uppercase()"}
        _sd_rec(d, v, lid, [_sd_row("晚0", same=yes, **w), _sd_row("新0", **w)])
        seg = _gad_seg(run(v, "gov", "--since", "9999", "--stats", expect_rc=0).stdout)
        check("S1 清單:1 份計劃、翻出 4 題、錯了要改 1、默許 1、還沒回答 2",
              "AI 決定清單(不分 --since):1 份計劃收過清單、翻出 4 題;錯了、要改(人答另有說法)1、默許(人明確答照這樣;只代表人點頭,看不出 AI 判得對不對)1、還沒回答 2" in seg, seg[:1500])
        check("S1 還沒回答照實講問了沒答與沒問到的分不開(代碼審 r4 世界鏡頭 3)",
              "還沒回答 2(問了沒答與排在五題之外、還沒問到的分不開:先問的五題每次照還沒答的重挑,問過哪幾題帳上沒記)" in seg, seg[:1500])
        run(v, "spec-origin", "P_計劃", "--answer", no, "--quote=想過了,照這樣", "--as-is", expect_rc=0)
        seg = _gad_seg(run(v, "gov", "--since", "9999", "--stats", expect_rc=0).stdout)
        check("S1 同一題改口照這樣 → 以後面那筆為準:錯了要改 0、默許 2",
              "翻出 4 題;錯了、要改(人答另有說法)0、默許(人明確答照這樣;只代表人點頭,看不出 AI 判得對不對)2、還沒回答 2" in seg, seg[:1500])
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_gov_ai_decisions_lists_broken():
    """[統計AI決定 S2] 一份清單讀不懂、一份清單的計劃找不到 → 各講幾份,找不到計劃那份的題數照列、分類印算不出來;好的那份照算。
    翻紅釘:讀不懂的略過不講 → 紅;找不到計劃的題算進還沒回答 → 「還沒回答 3」紅。"""
    import json as _j
    import shutil
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL, table="| S1 | 甲 | 印「※」 | 甲乙丙丁 |"))
    try:
        _t, lid, _r = _sd_mat(v, "before")
        _sd_rec(d, v, lid, [_sd_row(f"早{i}") for i in range(3)])
        sd = d / "governance" / "spec-decisions"
        doc = _sd_doc(d, "before")
        doc["plan"] = "Projects/Ghost_計劃.md"
        (sd / "Ghost_計劃.before.json").write_text(_j.dumps(doc, ensure_ascii=False), encoding="utf-8")
        (sd / "Bad_計劃.after.json").write_text("{不是 json", encoding="utf-8")
        seg = _gad_seg(run(v, "gov", "--since", "9999", "--stats", expect_rc=0).stdout)
        check("S2 好的那份照算:1 份計劃、翻出 3 題、還沒回答 3", "1 份計劃收過清單、翻出 3 題;錯了、要改(人答另有說法)0、默許(人明確答照這樣;只代表人點頭,看不出 AI 判得對不對)0、還沒回答 3" in seg, seg[:1500])
        check("S2 讀不懂的清單講份數、題數算不出來", "讀不懂的清單 1 份(題數算不出來)" in seg, seg[:1500])
        check("S2 找不到計劃的清單講份數與題數、分類算不出來", "找不到計劃的清單 1 份(3 題,錯了要改、默許、還沒回答都算不出來)" in seg, seg[:1500])
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_gov_ai_decisions_lists_bad_shape():
    """[統計AI決定 S2;代碼審 r1 正確性 1、架構對齊 1] 清單形狀過得了讀檔檢查、但計劃欄位缺了或不是字串,或計劃檔不是 UTF-8 → 算進讀不懂或找不到,
    gov --stats 回傳碼照舊 0、這段照印。資料夾是符號連結(不安全沒讀)→ 印算不出來與原因,不印成「沒有清單」。
    翻紅釘:直接取 plan 欄 → KeyError/TypeError、rc 1;不安全照「沒有清單」印 → 最後一條紅。"""
    import json as _j
    import os as _o
    import shutil
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL, table="| S1 | 甲 | 印「※」 | 甲乙丙丁 |"))
    try:
        _t, lid, _r = _sd_mat(v, "before")
        _sd_rec(d, v, lid, [_sd_row(f"早{i}") for i in range(3)])
        sd = d / "governance" / "spec-decisions"
        good = _sd_doc(d, "before")
        for name, plan in (("NoPlan_計劃", None), ("ListPlan_計劃", ["x"])):
            doc = dict(good)
            doc.pop("plan")
            if plan is not None:
                doc["plan"] = plan
            (sd / f"{name}.before.json").write_text(_j.dumps(doc, ensure_ascii=False), encoding="utf-8")
        (v / "Projects" / "Latin_計劃.md").write_bytes(b"---\ntype: project\n---\n# \xff\xfe bad\n")
        doc = dict(good, plan="Projects/Latin_計劃.md")
        (sd / "Latin_計劃.before.json").write_text(_j.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r = run(v, "gov", "--since", "9999", "--stats", expect_rc=0)
        seg = _gad_seg(r.stdout)
        check("r1 計劃欄位缺了或不是字串 → 算讀不懂,不當掉", "讀不懂的清單 2 份(題數算不出來)" in seg and "Traceback" not in r.stderr, seg[:1500] + r.stderr[-600:])
        check("r1 計劃檔不是 UTF-8 → 算找不到計劃,好的那份照算", "找不到計劃的清單 1 份(3 題" in seg and "1 份計劃收過清單、翻出 3 題" in seg, seg[:1500])
        shutil.rmtree(sd)
        real = d / "elsewhere"
        real.mkdir()
        _o.symlink(real, sd)
        seg = _gad_seg(run(v, "gov", "--since", "9999", "--stats", expect_rc=0).stdout)
        check("r1 清單資料夾是符號連結 → 算不出來並講原因,不印成沒有清單", "AI 決定清單:算不出來(" in seg and "還沒有計劃收過清單" not in seg, seg[:1500])
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_gov_ai_decisions_old_waive_origin():
    """[統計AI決定 S3;代碼審 r1 正確性 3] 舊帳的放行事件沒有 origin 欄 → 算人放行(同情境段放行的讀法)。翻紅釘:預設讀成 ai → 「人放行不是需求 1」紅。"""
    import json as _j
    import shutil
    rows = [{"ts": "2026-12-20T10:00:00", "commit": "c", "gate": "choice-kill", "kind": "choice-kill", "hard": False, "nodes": [], "note": "x", "token": "t1",
             "file": "F.kt", "fp": "z", "row": "C-7", "verdict": "survived", "attempt": 1, "via": "run", "killing_test": "", "reason": "", "tests_sha": "t", "new_sha": "n"},
            {"ts": "2026-12-20T10:00:00", "commit": "c", "gate": "choice-kill", "kind": "layer", "hard": False, "nodes": [], "note": "x", "token": "t2",
             "file": "F.kt", "fp": "z", "layer": 1, "new_sha": "n", "judgment": "", "judgment_sha": "", "deps_sha": ""},
            {"ts": "2026-12-20T11:00:00", "commit": "c", "gate": "lint-new", "kind": "waived", "hard": False, "nodes": [], "note": "放行理由寫滿十個字以上",
             "scope": "choice-kill", "label": "不是需求", "file": "F.kt", "fp": "z", "row": "C-7", "decl": "fun f() {"}]
    root, vault = _stats_fixture("gctl-gad-ow-", [_j.dumps(x, ensure_ascii=False) + "\n" for x in rows])
    try:
        seg = _gad_seg(run(vault, "gov", "--since", "9999", "--stats", expect_rc=0).stdout)
        check("r1 舊帳放行沒有 origin → 算人放行不是需求", "翻出 1 行;默許:人裁寫回規格 0、人放行「不是需求」1;" in seg and "AI 放行 0" in seg, seg[:1500])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_gov_ai_decisions_section_guard():
    """[統計AI決定 範圍 3;代碼審 r1 正確性 1、r2 正確性 2] 清單那一半或選擇點那一半算到一半出意外 → 只有那一半印「算不出來(錯誤種類: 訊息)」,
    另一半照算、不往外丟、標頭與沒被翻出那行照印;算不出來帶「唯讀統計,不影響推送與任何判定」尾註(r3 架構對齊 2)。翻紅釘:拿掉防護 → 例外往外丟而紅;整段只包一層 → 另一半消失而紅。"""
    import contextlib
    import io
    m = _load_lumos_inproc()
    orig = (m._gov_ai_lists, m._gov_ai_layer1)

    def boom(*_a):
        raise ValueError("清單壞掉")

    def show(lists, layer1):
        m._gov_ai_lists, m._gov_ai_layer1 = lists, layer1
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                m._render_gov_ai_decisions(None, [], None)
            return buf.getvalue(), None
        except Exception as e:
            return buf.getvalue(), e
        finally:
            m._gov_ai_lists, m._gov_ai_layer1 = orig
    out, err = show(boom, orig[1])
    check("r2 清單那一半出意外 → 只有它印算不出來,選擇點那一半照算", err is None and "AI 決定清單:算不出來(ValueError: 清單壞掉);唯讀統計,不影響推送與任何判定" in out
          and "窗口內帳上沒有判成第 1 層的存活" in out and "沒被翻出的 AI 決定:算不出來(" in out, f"{err!r}\n{out}")
    out, err = show(lambda env: None, boom)
    check("r2 選擇點那一半出意外 → 只有它印算不出來,清單那一半照算", err is None and "選擇點存活:算不出來(ValueError: 清單壞掉);唯讀統計,不影響推送與任何判定" in out
          and "還沒有計劃收過清單" in out and "沒被翻出的 AI 決定:算不出來(" in out, f"{err!r}\n{out}")


def t_gov_ai_decisions_resurvived():
    """[統計AI決定 S3;代碼審 r2 正確性 1] 同一行先被人裁寫回或補測試殺掉、之後又存活(最新判定是存活)→ 算沒有處置紀錄,不算默許或 AI 補測試殺掉。
    翻紅釘:只看「曾經被殺」→ 「人裁寫回規格 1」或「AI 補測試殺掉 1」而紅。"""
    import json as _j
    import shutil

    def ev(kind, fp, **kw):
        return {"ts": "2026-12-20T10:00:00", "commit": "c", "gate": "choice-kill", "kind": kind, "hard": False, "nodes": [], "note": "x",
                "token": _os_mod.urandom(8).hex(), "file": "F.kt", "fp": fp, "new_sha": "n", **kw}

    def ck(fp, verdict, via="run", attempt=1):
        return ev("choice-kill", fp, row="C-7", verdict=verdict, attempt=attempt, via=via, killing_test="kotlin-junit:t", reason="", tests_sha="t")
    rows = []
    for fp, via in (("r", "situation-rule"), ("k", "run")):
        rows += [ck(fp, "survived"), ev("layer", fp, layer=1, judgment="", judgment_sha="", deps_sha=""), ck(fp, "killed", via=via, attempt=2), ck(fp, "survived", attempt=3)]
    root, vault = _stats_fixture("gctl-gad-rs-", [_j.dumps(x, ensure_ascii=False) + "\n" for x in rows])
    try:
        seg = _gad_seg(run(vault, "gov", "--since", "9999", "--stats", expect_rc=0).stdout)
        check("r2 殺掉後又存活 → 兩行都算沒有處置紀錄", "翻出 2 行;默許:人裁寫回規格 0、人放行「不是需求」0;" in seg and "AI 補測試殺掉 0;沒有處置紀錄 2" in seg, seg[:1500])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_gov_ai_decisions_latest_disposition():
    """[統計AI決定 S3;代碼審 r3 正確性 1、2] 每行只看最新一筆處置(壞法最終狀態照最近一次結果,同 Stryker 的壞法狀態):
    人裁殺→又存活→AI 補測試殺 → AI 補測試殺掉;AI 殺→又存活→人裁殺 → 人裁寫回;人放行→AI 放行 → AI 放行;人放行等價→之後被測試殺掉 → AI 補測試殺掉;
    人放行不是需求→測試殺→又存活 → 人放行不是需求;AI 放行→人裁殺→又存活 → AI 放行(殺掉那筆作廢、放行照留;代碼審 r4 正確性 1、世界鏡頭 1);AI 殺→之後人放行不是需求 → 人放行不是需求。
    翻紅釘:用只加不減的集合記「誰殺過」→ 第一行算成人裁寫回而紅;放行留第一筆 → 第三行算成人放行而紅;殺掉蓋掉放行 → u、s 兩行算成沒有處置紀錄而紅;有殺掉就一律算殺掉 → t 行算成 AI 補測試殺掉而紅。"""
    import json as _j
    import shutil
    n = [0]

    def ev(fp, kind, **kw):
        n[0] += 1
        base = {"ts": f"2026-12-20T10:{n[0]:02d}:00", "commit": f"c{n[0]}", "hard": False, "nodes": [], "note": "放行理由寫滿十個字以上", "token": f"t{n[0]}"}
        if kind == "waived":
            return {**base, "gate": "lint-new", "kind": "waived", "scope": "choice-kill", "file": "F.kt", "fp": fp, "row": "C-7", "decl": "fun f() {", **kw}
        return {**base, "gate": "choice-kill", "kind": kind, "file": "F.kt", "fp": fp, "new_sha": "n", **kw}

    def ck(fp, verdict, via="run"):
        return ev(fp, "choice-kill", row="C-7", verdict=verdict, attempt=1, via=via, killing_test="kotlin-junit:t", reason="", tests_sha="t")

    def start(fp):
        return [ck(fp, "survived"), ev(fp, "layer", layer=1, judgment="", judgment_sha="", deps_sha="")]
    rows = [*start("x"), ck("x", "killed", via="situation-rule"), ck("x", "survived"), ck("x", "killed")]
    rows += [*start("y"), ck("y", "killed"), ck("y", "survived"), ck("y", "killed", via="situation-rule")]
    rows += [*start("w"), ev("w", "waived", label="不是需求", origin="human"), ev("w", "waived", label="不是需求", origin="ai")]
    rows += [*start("v"), ev("v", "waived", label="等價", origin="human"), ck("v", "killed")]
    rows += [*start("u"), ev("u", "waived", label="不是需求", origin="human"), ck("u", "killed"), ck("u", "survived")]
    rows += [*start("s"), ev("s", "waived", label="不是需求", origin="ai"), ck("s", "killed", via="situation-rule"), ck("s", "survived")]
    rows += [*start("t"), ck("t", "killed"), ev("t", "waived", label="不是需求", origin="human")]
    root, vault = _stats_fixture("gctl-gad-ld-", [_j.dumps(x, ensure_ascii=False) + "\n" for x in rows])
    try:
        seg = _gad_seg(run(vault, "gov", "--since", "9999", "--stats", expect_rc=0).stdout)
        check("r3 每行只看最新一筆處置",
              "翻出 7 行;默許:人裁寫回規格 1、人放行「不是需求」2;人判不算決定(等價、不適用)0;不算人裁:AI 放行 2、AI 補測試殺掉 2;沒有處置紀錄 0" in seg, seg[:1500])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _gad_choice_out():
    """帳上第 1 層的存活 6 行各一種處置(人裁寫回、人放行不是需求、人放行等價、AI 放行不是需求、AI 補測試殺掉、沒處置),
    外加第 3 層 1 行(不算)、第 1 層後撤回 1 行與沒判讀 1 行(算還沒判讀)→ 這段的輸出。"""
    import json as _j
    import shutil

    def ev(kind, **kw):
        return {"ts": "2026-12-20T10:00:00", "commit": "c", "gate": "choice-kill", "kind": kind, "hard": False, "nodes": [], "note": "x",
                "token": _os_mod.urandom(8).hex(), **kw}

    def ck(fp, verdict, via="run", attempt=1):
        return ev("choice-kill", file="F.kt", fp=fp, row="C-7", verdict=verdict, attempt=attempt, via=via, killing_test="kotlin-junit:t", reason="", tests_sha="t", new_sha="n")

    def layer(fp, n):
        return ev("layer", file="F.kt", fp=fp, layer=n, new_sha="n", judgment="", judgment_sha="", deps_sha="")

    def waive(fp, label, origin):
        return {"ts": "2026-12-20T11:00:00", "commit": "c", "gate": "lint-new", "kind": "waived", "hard": False, "nodes": [], "note": "放行理由寫滿十個字以上",
                "origin": origin, "scope": "choice-kill", "label": label, "file": "F.kt", "fp": fp, "row": "C-7", "decl": "fun f() {"}
    rows = [ck(k, "survived") for k in "abcdefghi"]
    rows += [layer(k, 1) for k in "abcdefh"] + [layer("g", 3), layer("h", 0)]
    rows += [ck("a", "killed", via="situation-rule", attempt=2), {"ts": "2026-12-20T12:00:00", "commit": "c", "gate": "situation-rule", "kind": "situation-rule",
             "hard": False, "nodes": [], "note": "x", "origin": "human", "point": "F.kt:1", "clause_id": "S9", "parent_via": "none-flag", "gap": "spec-missing", "gap_via": "layer"}]
    rows += [waive("b", "不是需求", "human"), waive("c", "等價", "human"), waive("d", "不是需求", "ai"), ck("e", "killed", attempt=2)]
    root, vault = _stats_fixture("gctl-gad-ck-", [_j.dumps(x, ensure_ascii=False) + "\n" for x in rows])
    try:
        return _gad_seg(run(vault, "gov", "--since", "9999", "--stats", expect_rc=0).stdout)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_gov_ai_decisions_layer_split():
    """[統計AI決定 S3] 第 1 層翻出 6 行與各處置各 1;沒判讀與撤回的 2 行另講。翻紅釘:不分 origin → AI 放行算進默許而紅;第 3 層也算 → 翻出 7 而紅;
    撤回不看最新一筆 → 翻出 7 而紅。"""
    seg = _gad_choice_out()
    check("S3 第 1 層翻出 6 行與各處置",
          "翻出 6 行;默許:人裁寫回規格 1、人放行「不是需求」1;人判不算決定(等價、不適用)1;不算人裁:AI 放行 1、AI 補測試殺掉 1;沒有處置紀錄 1" in seg, seg[:1500])
    check("S3 沒判讀與撤回的存活另講(翻出了沒有算不出來)", "另有存活 2 行還沒判讀" in seg, seg[:1500])


def t_gov_ai_decisions_choice_unknown():
    """[統計AI決定 S4] 選擇點的錯了要改與還沒裁印算不出來與原因,不印 0。翻紅釘:印成 0 → 兩條都紅。"""
    seg = _gad_choice_out()
    check("S4 錯了要改印算不出來與原因", "錯了、要改:算不出來(" in seg and "帳上沒有紀錄" in seg, seg[:1500])
    check("S4 還沒裁印算不出來、帶混在一起的行數", "還沒裁:算不出來(沒有處置紀錄的 1 行裡" in seg, seg[:1500])


def t_gov_ai_decisions_empty():
    """[統計AI決定 S5] 帳是空的、沒有清單 → 這段照印:還沒有計劃收過清單、沒有第 1 層存活、沒被翻出的算不出來;不加 --stats 一個字都不印。
    翻紅釘:沒資料就整段不印 → 第一條紅。"""
    import shutil
    root, vault = _stats_fixture("gctl-gad-em-", [])
    try:
        seg = _gad_seg(run(vault, "gov", "--since", "9999", "--stats", expect_rc=0).stdout)
        check("S5 空帳照印三行", "還沒有計劃收過清單" in seg and "窗口內帳上沒有判成第 1 層的存活" in seg
              and "沒被翻出的 AI 決定:算不出來(" in seg, seg[:1500])
        check("S5 不加 --stats 不印", _GAD_HEAD not in run(vault, "gov", "--since", "9999", expect_rc=0).stdout)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_gov_ai_decisions_node():
    """[統計AI決定 S6] 帶節點縮限只印一行說明這段不算。翻紅釘:縮限照算 → 紅。"""
    import shutil
    root, vault = _stats_fixture("gctl-gad-nd-", [])
    try:
        seg = _gad_seg(run(vault, "gov", "i", "--since", "9999", "--stats", expect_rc=0).stdout)
        check("S6 帶節點縮限只印一行", "已縮限到單篇,這段不算" in seg and "AI 決定清單" not in seg, seg[:800])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_spec_decisions_merged():
    """[直接列 S6、S11] 先問那位 AI 寫的前五個,測試寫死的值接在後面;風險字不再往前排。沒收過清單的計劃輸出不變。
    判準來源:計劃預期值表 S6 兩列、S11。翻紅釘:照風險字重排 → 退款那條紅;值排在決定前面 → 順序那條紅。"""
    import shutil
    table = "| S1 | 甲 | 印「※」 | 甲乙丙丁 |\n| S2 | 乙 | 印「◎」 | 甲乙丙丁 |\n| S2 | 丙 | 印「◆」 | 甲乙丙丁 |\n| S2 | 丁 | 印「★」 | 甲乙丙丁 |"
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL, table=table, claims="| S1 | 人說的 | Q1「配料帶標記」 |"))
    try:
        before, jb = run(v, "spec-origin", "P_計劃", expect_rc=0).stdout, _so_json(v)
        vals = _so_vals([*jb["ask"], *jb["rest"]])
        check("列決定 S10 ★前置★ 有 4 題測試寫死的值,沒有 decisions 欄;四類出處照標", sorted(vals) == sorted("※◎◆★") and "decisions" not in jb and "decision_problems" not in jb and "S1 人說的" in before and "S2 AI 補的" in before, before)
        _t, lid, _r = _sd_mat(v, "before")
        check("直接列 S11 出了材料、還沒收 → 報告一字不變", run(v, "spec-origin", "P_計劃", expect_rc=0).stdout == before)
        names = lambda gs: [x["decisions"][0]["situation"] if x["decisions"] else x["values"][0] for x in gs]
        _sd_rec(d, v, lid, [_sd_row(f"情況{i}", alt="先退款再通知" if i == 6 else "別的") for i in range(1, 8)])
        g, out = _so_json(v)["decisions"], run(v, "spec-origin", "P_計劃", expect_rc=0).stdout
        check("直接列 S6 七個決定:前五個先問、退款那題不往前排,其餘是第 6、7 個與寫死的值", names(g["ask"]) == [f"情況{i}" for i in range(1, 6)] and names(g["rest"]) == ["情況6", "情況7", *vals], str(g)[:900])
        check("直接列 S6 先問 5 題、其餘標還沒有人確認", "先問人這 5 題" in out and "其餘 6 題(AI 補的,還沒有人確認)" in out and out.count("先問人這") == 1 and out.count("其餘 ") == 1, out)
        check("直接列 S6 一題印得出結果、另一種、位置與回答的指令", all(x in out for x in ("情況1 → 現在:顯示空白", "也說得通:別的", "位置:S1", f"--answer {g['ask'][0]['id']} ")), out)
        check("直接列 S11 收過清單,四類出處照標", "S1 人說的" in out and "S2 AI 補的" in out, out)
        _sd_rec(d, v, lid, [_sd_row("情況1"), _sd_row("情況2")])
        g = _so_json(v)["decisions"]
        check("直接列 S6 兩個決定:寫死的值補到五題", names(g["ask"]) == ["情況1", "情況2", *vals[:3]] and names(g["rest"]) == vals[3:], str(g)[:900])
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_decisions_degraded():
    """[列決定 S10] 收過清單之後,只在改動前的程式出現過的符號照舊另列一段、標還沒有人確認。判準來源:計劃〈範圍〉3。翻紅釘:合成一份時不印那一段 → 紅。"""
    import shutil
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SO_C), base={_SO_KT_MAIN: 'fun remark(s: String) = "# order " + s + 88\n'},
                    new={_SO_KT_MAIN: 'fun remark(s: String) = "# order " + s + 89\n', _SO_KT: _so_kt(("plus", 'assertEquals("# less ice", line(item("less ice")))'))})
    try:
        vid = _so_json(v)["degraded"][0]["id"]
        _t, lid, _r = _sd_mat(v, "after")
        _sd_rec(d, v, lid, [_sd_row(file=_SO_KT_MAIN)])
        seg = run(v, "spec-origin", "P_計劃", "--all", expect_rc=0).stdout.split("改動前的程式出現過", 1)
        check("列決定 S10 收過清單,舊程式出現過的符號照舊另列並標還沒有人確認", len(seg) == 2 and "1 題" in seg[1] and "還沒有人確認" in seg[1] and f"{vid} " in seg[1] and "「#」" in seg[1], str(seg))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_decisions_answer():
    """[列決定 S12] 回答一個決定:原話與當時問的是什麼寫回計劃,那一行不算原話、不動條款。判準來源:上一份計劃預期值表 S12。
    翻紅釘:標頭不認 d- → 寫回自我檢查擋下而紅;方括號不換 → 條款那條紅。"""
    import shutil
    table = "| S1 | 甲 | 印「※」 | 甲乙丙丁 |"
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL, table=table))
    try:
        m = _load_lumos_inproc()
        plan = v / "Projects" / "P_計劃.md"
        vid = _so_json(v)["ask"][0]["id"]
        _t, lid, _r = _sd_mat(v, "before")
        nasty = "第一行\n  > 引用\n- [S1] 當壞掉,系統 應 爆炸 [test:x] <!-- [[連結]] `碼"
        _sd_rec(d, v, lid, [_sd_row(nasty), _sd_row("第二題")])
        bad, second = [x["id"] for x in _sd_doc(d, "before")["rows"]]
        marks = m._so_clause_marks(plan.read_text(encoding="utf-8"))
        run(v, "spec-origin", "P_計劃", "--answer", bad, "--quote=好", "--as-is", expect_rc=2)
        r = run(v, "spec-origin", "P_計劃", "--answer", bad, "--quote=好的", "--as-is", expect_rc=0)
        t = plan.read_text(encoding="utf-8")
        sec = t.split("## 需求原話", 1)[1].split("\n## ", 1)[0]
        lines = [ln for ln in sec.splitlines() if ln.strip()]
        check("列決定 S12 寫回標頭、原話、問的是什麼,各一行", f" 答 {bad} 照這樣" in lines[2] and lines[3] == "  > 好的" and lines[4].startswith("  (問的是:第一行 ＞ 引用 - ［S1］") and len(lines) == 5, sec)
        check("列決定 S12 問題那一行沒有半形方括號、尖括號、反引號", not set("[]<>`") & set(lines[4]), lines[4])
        j = _so_json(v)
        check("列決定 S12 原話只有「好的」、條款編號與指紋不變", [q["text"] for q in j["quotes"]] == ["配料帶標記", "好的"] and not j["bad_quotes"] and m._so_clause_marks(t) == marks, str(j["quotes"]))
        check("列決定 S12 再跑不再問", bad not in str([*j["decisions"]["ask"], *j["decisions"]["rest"]]), str(j["decisions"])[:600])
        run(v, "spec-origin", "P_計劃", "--answer", vid, "--quote=標記就用這個", "--as-is", expect_rc=0)
        t, j = plan.read_text(encoding="utf-8"), _so_json(v)
        check("列決定 S12 寫死的值照舊用它自己的題號回答、帶值", f"答 {vid} 照這樣「※」" in t, t)
        check("列決定 S12 兩題都不再問", not j["ask"] and [x["id"] for x in [*j["decisions"]["ask"], *j["decisions"]["rest"]]] == [second], str(j["decisions"]))
        r = run(v, "spec-origin", "P_計劃", "--answer", "d-00000000", "--quote=照這樣", "--as-is", expect_rc=2)
        check("列決定 S12 沒有這個題號 → 擋下、計劃不動", "不在這次的清單裡" in r.stderr and plan.read_text(encoding="utf-8") == t, r.stderr)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_decisions_stale():
    """[列決定 S15] 列完之後條款或程式改過 → 印一行照舊版列的;主線合進來、行號往後移不算。判準來源:計劃預期值表 S15。
    翻紅釘:指紋算進行號或起點 → 主線那條紅;指紋不算刪掉的行 → 最後一條紅。"""
    import shutil
    pad = "// 墊\n" * 30
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL), base={_SD_KT: pad + _SD_KT_OLD, "other.kt": "val a = 1\n"}, new={_SD_KT: pad + _SD_KT_NEW, "new.kt": "val n = 1\nval k = 2", "new2.kt": "val z = 1\n"})
    try:
        W = "照舊版列的"
        out = lambda: run(v, "spec-origin", "P_計劃", expect_rc=0).stdout
        _t, lid, _r = _sd_mat(v, "before")
        _sd_rec(d, v, lid, [_sd_row()])
        check("列決定 S15 剛列完(動工前)不印", W not in out())
        plan = v / "Projects" / "P_計劃.md"
        keep = plan.read_text(encoding="utf-8")
        plan.write_text(keep.replace("應 印空白", "應 印說明"), encoding="utf-8")
        check("列決定 S15 改一條條款 → 印", W in out())
        plan.write_text(keep, encoding="utf-8")
        _t, lid, _r = _sd_mat(v, "after")
        _sd_rec(d, v, lid, [_sd_row(file=_SD_KT, quote="return name.uppercase()")])
        check("列決定 S15 剛列完(寫完後)不印", W not in out(), out())
        _so_git(d, "add", "-A")
        _so_git(d, "commit", "-qm", "feat", "--no-verify")
        check("列決定 S15 原本沒追蹤的檔提交之後也不印", W not in out(), out())
        early = _so_git(d, "rev-parse", "HEAD").strip()
        _so_git(d, "checkout", "-q", "main")
        (d / _SD_KT).write_text("// 主線加的\n" * 5 + pad + _SD_KT_OLD, encoding="utf-8")
        (d / "other.kt").write_text("val a = 2\n", encoding="utf-8")
        _so_git(d, "commit", "-qam", "main", "--no-verify")
        _so_git(d, "checkout", "-q", "feat")
        _so_git(d, "merge", "-q", "main", "-m", "merge", "--no-verify")
        check("列決定 S15 主線合進來、行號往後移 → 不印", "主線加的" in (d / _SD_KT).read_text(encoding="utf-8") and W not in out(), out())
        m = _load_lumos_inproc()
        got = m._sd_stale(d, {"base": m._lens_default_base(d)}, _sd_doc(d, "after"), "docs/x-knowledge/", m._so_deadline(), early)
        check("列決定 S15 之後合過主線,回頭比合之前的那個提交(選擇點指定舊範圍)→ 不算照舊版", got[1] == "" and _SD_KT in got[0], str(got[1]))
        (d / _SD_KT).write_text((d / _SD_KT).read_text(encoding="utf-8").replace("uppercase()", "lowercase()"), encoding="utf-8")
        check("列決定 S15 改一行程式 → 印", W in out())
        _so_git(d, "checkout", "-q", "--", _SD_KT)
        check("列決定 S15 ★對照★ 改回來就不印", W not in out())
        (d / _SD_KT).write_text((d / _SD_KT).read_text(encoding="utf-8").replace("// 墊\n", "", 1), encoding="utf-8")
        check("列決定 S15 本來就改過的檔只多刪了一行 → 也印", W in out())
        _so_git(d, "checkout", "-q", "--", _SD_KT)
        (d / "new.kt").write_text("val n = 3\n", encoding="utf-8")
        _t, lid, _r = _sd_mat(v, "after", "--base", "feat")
        _sd_rec(d, v, lid, [_sd_row(file="new.kt", quote="val n = 3")])
        check("列決定 S15 用 --base 出的清單,之後照同一個起點比", W not in out(), out())
    finally:
        shutil.rmtree(d, ignore_errors=True)
    body = "".join(f"val a{i} = {i}\n" for i in range(20))
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL), base={"app/old.kt": body, "app/keep.kt": "val keep = 1\n" * 9}, new={"app/old.kt": None, "app/ren.kt": body.replace("a7 = 7", "a7 = 70")})
    try:
        _t, lid, _r = _sd_mat(v, "after")
        _sd_rec(d, v, lid, [_sd_row(file="app/ren.kt", quote="val a7 = 70")])
        _so_git(d, "add", "-A")
        check("列決定 S15 ★前置★ 暫存之後 git 認成改名", _so_git(d, "diff", "--cached", "-M", "--name-status", "main").startswith("R"))
        check("列決定 S15 改名的檔暫存之後不印", W not in out(), out())
        t, lid, _r = _sd_mat(v, "after")
        _so_git(d, "mv", "app/keep.kt", "app/moved.kt")
        check("列決定 S2 只改檔名的檔講從哪裡改到哪裡", "- app/keep.kt → app/moved.kt:只改了檔名" in _sd_mat(v, "after")[0])
        _so_git(d, "mv", "app/moved.kt", "app/keep.kt")
        check("列決定 S15 認成改名之後,材料只附改到的那一行", "+val a7 = 70" in t and "+val a19" not in t, t[-900:])
        (d / "app/ren.kt").write_text(body.replace("a7 = 7", "a7 = 71"), encoding="utf-8")
        check("列決定 S15 ★對照★ 改名的檔真的又改過 → 印", W in out())
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_decisions_reminder():
    """[列決定 S13] 有原話的計劃還沒列過:規格閘與推送前各多一句帶指令;列過就不印;照舊版列的只講一句;回傳碼都不變。判準來源:計劃預期值表 S13。
    翻紅釘:拿掉提醒 → 紅;沒有原話也提醒 → 對照紅。"""
    import shutil
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL), base={_SD_KT: _SD_KT_OLD}, new={_SD_KT: _SD_KT_NEW})
    try:
        def gate():
            return run(v, "spec-gate", "P_計劃", "--no-run")

        def push():
            _so_git(d, "add", "-A")
            _so_git(d, "commit", "-qm", "x", "--no-verify", "--allow-empty")
            return run(v, "spec-gate", "--push-check", "main..HEAD", "--repo", str(d))
        g0, p0 = gate(), push()
        line = next((ln for ln in p0.stdout.splitlines() if "沒講定的決定" in ln), "")
        check("列決定 S13 規格閘補一句動工前的指令", "--decisions before" in next(ln for ln in g0.stdout.splitlines() if "細節出處" in ln), g0.stdout)
        check("列決定 S13 推送前多一行寫完後的指令,講要在代碼審之前", "P_計劃" in line and "--decisions after" in line and "代碼審之前" in line, p0.stdout)
        _t, lid, _r = _sd_mat(v, "before")
        _sd_rec(d, v, lid, [_sd_row()])
        _t, lid, _r = _sd_mat(v, "after")
        _sd_rec(d, v, lid, [_sd_row(file=_SD_KT, quote="return name.uppercase()", same=_sd_doc(d, "before")["rows"][0]["id"])])
        g1, p1 = gate(), push()
        check("列決定 S13 列過之後兩邊都不印", "--decisions" not in g1.stdout and "沒講定的決定" not in p1.stdout, g1.stdout + p1.stdout)
        (d / _SD_KT).write_text(_SD_KT_NEW.replace("upper", "lower"), encoding="utf-8")
        p2 = push()
        line = next((ln for ln in p2.stdout.splitlines() if "沒講定的決定" in ln), "")
        check("列決定 S13 照舊版列的只講一句、不叫人重列", "照舊版列的" in line and "不用重列" in line and "--decisions" not in line, p2.stdout)
        check("列決定 S13 回傳碼都跟原本一樣", g0.returncode == g1.returncode and p0.returncode == p1.returncode == p2.returncode, f"{g0.returncode} {g1.returncode} {p0.returncode} {p1.returncode} {p2.returncode}")
        (v / "Projects" / "P_計劃.md").write_text(_so_plan_text(clauses=_SD_CL), encoding="utf-8")
        shutil.rmtree(d / "governance" / "spec-decisions")
        g3, p3 = gate(), push()
        check("列決定 S13 ★對照★ 沒有原話的計劃兩邊都不印", "--decisions" not in g3.stdout and "沒講定的決定" not in p3.stdout, g3.stdout + p3.stdout)
        (v / "Projects" / "P_計劃.md").write_text(_so_plan_text(quotes="- [Q1] Claude 2026-12-01\n  > 我覺得\n", clauses=_SD_CL), encoding="utf-8")
        g4 = gate()
        check("列決定 S13 ★對照★ 只有 AI 的話也不印", "細節出處" in g4.stdout and "--decisions" not in g4.stdout, g4.stdout)
        (v / "Projects" / "P_計劃.md").write_text(_so_plan_text(quotes=_SO_Q), encoding="utf-8")
        g5 = gate()
        check("列決定 S13 ★對照★ 有原話、還沒有條款 → 不印(照著做會被擋)", "細節出處" in g5.stdout and "--decisions" not in g5.stdout, g5.stdout)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL), new={"a.txt": "字\n", "governance/x.json": "{}\n"})
    try:
        _so_git(d, "add", "-A")
        _so_git(d, "commit", "-qm", "x", "--no-verify")
        p5 = run(v, "spec-gate", "--push-check", "main..HEAD", "--repo", str(d))
        check("列決定 S13 ★對照★ 還沒有程式改動(只動計劃、文字檔、卷證)→ 推送前不印", "沒講定的決定" not in p5.stdout, p5.stdout)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def _sd_cp_repo():
    """選擇點現場:三行存活(第 5、6、7 行)判讀成規格沒寫,計劃有一筆原話 → (root, fake, 圖譜)。"""
    q = [_cpl_q(f"當第 {i} 個欄位是空的時候,明細頁要隱藏還是顯示橫線,現在程式是隱藏") for i in (1, 2, 3)]
    root, fake, _lid, _t, _r = _cpl_repo(q)
    _ckl_plan_edit(root, "## 驗收條款", "## 需求原話\n\n- [Q1] 使用者 2026-12-01\n  > 欄位是空的要看得出來\n\n## 驗收條款")
    return root, fake, Path(root) / _KSP_V


def _sd_cp_list(root, fake, v, rows):
    """出材料、收答案(計劃是選擇_計劃)→ 收件結果。"""
    import json as _j
    import re as _re
    r = _cpl_cli(root, fake, "--vault", str(v), "spec-origin", "選擇_計劃", "--decisions", "after")
    lid = (_re.search(r"清單 ([0-9a-f]{12})", r.stderr) or [None, ""])[1]
    if not lid:      # 材料就沒出來:把那一次的原因交回去,不要變成看不懂的「清單不在了」
        return r
    p = Path(root) / ".lumos" / "ans.json"
    p.write_text(_j.dumps(rows, ensure_ascii=False), encoding="utf-8")
    return _cpl_cli(root, fake, "--vault", str(v), "spec-origin", "選擇_計劃", "--record", str(p), "--list", lid)


def t_spec_decisions_choice_points():
    """[列決定 S11] choice-points:決定引的那一行程式正好是存活那一行 → 併成一題、兩種問句都印;沒有存活的決定也列;存活對帳不變;人回答過的排最後。
    判準來源:計劃預期值表 S11。翻紅釘:不看位置 → 併題那條紅;決定也算進存活 → 對帳那條紅。"""
    import json as _j
    import shutil
    roots = []
    try:
        root, fake, v = _sd_cp_repo()
        roots += [root, fake]
        src = (Path(root) / _CHOICE_MAIN).read_text(encoding="utf-8").splitlines()
        before = _cpl_points(root, fake)[0].stdout
        check("列決定 S11 ★前置★ 三個存活各一題", sorted(_cpl_asks(before)[k][0] for k in range(3)) == [1, 2, 3] and "涵蓋 3 個存活" in before, before[-2500:])
        w = lambda n: {"file": _CHOICE_MAIN, "quote": src[n - 1].strip()}
        r = _sd_cp_list(root, fake, v, [_sd_row("第二個欄位是空的", **w(6)), _sd_row("資料抓失敗時", file=_CHOICE_MAIN, quote="")])
        check("列決定 S11 ★前置★ 收件", r.returncode == 0, r.stderr)
        cp = _cpl_points(root, fake)[0]
        out, asks = cp.stdout, dict(_cpl_asks(cp.stdout))
        check("列決定 S11 併成四題:併到存活的那題第 1", sorted(asks) == [1, 2, 3, 4] and _cpl_locs(asks[1])[-1:] == [6] and "第 2 個欄位" in asks[1] and "第二個欄位是空的" in asks[1] and "也說得通:顯示一句說明" in asks[1], f"{asks}\n{out[-3000:]}")
        check("列決定 S11 沒有存活的決定也列一題", any("資料抓失敗時" in a and "改壞前" not in a for a in asks.values()), str(asks))
        rec = next(ln for ln in out.splitlines() if "對帳" in ln)
        check("列決定 S11 對帳仍是三個存活、沒有 ⚠", "存活 3 個 = 3(要問人 3)" in rec and "要人處理 4 項" in rec and "⚠" not in rec, rec)
        check("列決定 S11 標題的存活數不變、離開碼不變", "要問人的決定 4 題,涵蓋 3 個存活" in out and cp.returncode == 0, out[-2500:])
        p = Path(root) / "governance/spec-decisions/選擇_計劃.after.json"
        did = _j.loads(p.read_text(encoding="utf-8"))["rows"][0]["id"]
        r = _cpl_cli(root, fake, "--vault", str(v), "spec-origin", "選擇_計劃", "--answer", did, "--quote=照這樣就好", "--as-is")
        out = _cpl_points(root, fake)[0].stdout
        asks = dict(_cpl_asks(out))
        check("列決定 S11 人回答過照這樣的 → 那個存活還在,標人已經回答過、排最後", r.returncode == 0 and len(asks) == 4 and "人已經回答過" in asks[4] and _cpl_locs(asks[4])[-1:] == [6] and "存活 3 個 = 3" in out, f"{r.stderr}\n{asks}")
        other = _j.loads(p.read_text(encoding="utf-8"))["rows"][1]["id"]
        r = _cpl_cli(root, fake, "--vault", str(v), "spec-origin", "選擇_計劃", "--answer", other, "--quote=不要,要跳錯誤訊息")
        out = _cpl_points(root, fake)[0].stdout
        head = out.split("要人處理的", 1)[-1].split("要問人的決定", 1)[0]
        check("列決定 S11 人說過不要這樣的 → 排在題目前面、不佔題數", r.returncode == 0 and "人說過不要這樣,現在還是這樣(1 題" in head and f"{other} 資料抓失敗時" in head and len(_cpl_asks(out)) == 3, f"{r.stderr}\n{out[-2500:]}")
        keep = p.read_text(encoding="utf-8")
        p.write_text("壞", encoding="utf-8")
        out = _cpl_points(root, fake)[0].stdout
        check("列決定 S11 清單檔壞掉 → 講一句,存活那一段跟沒有清單時一樣", "讀不懂" in out and _cpl_sec(out, "要人處理的") == _cpl_sec(before, "要人處理的"), out[-2000:])
        d = _j.loads(keep)
        d["sha"] = "0" * 32
        p.write_text(_j.dumps(d, ensure_ascii=False), encoding="utf-8")
        out = _cpl_points(root, fake)[0].stdout
        check("列決定 S11 照舊版列的 → 講明、不拿位置併題", "照舊版列的" in out and not any("人已經回答過" in a for a in dict(_cpl_asks(out)).values()), out[-2500:])
        shutil.rmtree(p.parent)
        check("列決定 S11 拿掉清單 → 輸出回到原本", _cpl_points(root, fake)[0].stdout == before)
    finally:
        _ck_cleanup(*roots)
    m = _load_lumos_inproc()
    f = {"new": [None, (3, "    go()"), (4, "    val z = a == b"), (5, "    go()"), None, (90, "    end(1)")]}
    check("列決定 S11 一句對到一行、跨兩行的行號", m._sd_cover(f, "val z = a == b") == {4} and m._sd_cover(f, "a == b\n go()") == {4, 5})
    check("列決定 S11 出現兩次、不在新行、跨過兩段中間的不併", m._sd_cover(f, "go()") == set() and m._sd_cover(f, "gone()") == set() and m._sd_cover(f, "go() end(1)") == set() and m._sd_cover(f, "") == set())


def t_spec_decisions_units_cover_large():
    """[直接列 S9] 5 MB 的檔、200 句引句對行號:整份檔只整理一次,3 秒內做完。翻紅釘:每一句都重新整理整份檔 → 紅(實測約 6 秒)。"""
    import time as _t
    m = _load_lumos_inproc()
    f = {"new": [(i, f"    val item{i} = compute(\"{'x' * 25}\", {i})") for i in range(1, 100_001)]}
    t0 = _t.monotonic()
    got = [m._sd_cover(f, f"val item{i} = compute") for i in range(500, 100_000, 500)]
    dt = _t.monotonic() - t0
    check("直接列 S9 每一句都對到自己那一行", got == [{i} for i in range(500, 100_000, 500)])
    check("直接列 S9 199 句在 3 秒內", dt < 3, f"{dt:.1f}s")


def t_spec_decisions_no_survivor():
    """[列決定 S11] 一個存活都沒有時,choice-points 照樣列出收過的決定;沒收過就沒有那一段。判準來源:計劃〈範圍〉4。
    翻紅釘:沒有存活就不印 → 紅。"""
    roots = []
    try:
        root, fake = _ck_repo(1, {}, clauses=_CKL_CLAUSES)
        roots += [root, fake]
        _ckl_plan_edit(root, "## 驗收條款", "## 需求原話\n\n- [Q1] 使用者 2026-12-01\n  > 欄位是空的要看得出來\n\n## 驗收條款")
        check("列決定 S11 ★對照★ 沒收過清單、沒有存活 → 沒有〈要人處理的〉", "要人處理的" not in _cpl_points(root, fake)[0].stdout)
        r = _sd_cp_list(root, fake, Path(root) / _KSP_V, [_sd_row("資料抓失敗時", file=_CHOICE_MAIN, quote="")])
        out = _cpl_points(root, fake)[0].stdout
        check("列決定 S11 沒有存活也列決定", r.returncode == 0 and "要人處理的(0 個存活)" in out and "要問人的決定 1 題,沒有存活(" in out and len(_cpl_asks(out)) == 1 and "資料抓失敗時" in out and "對帳" not in out, f"{r.stderr}\n{out[-1500:]}")
        import json as _j
        did = _j.loads((Path(root) / "governance/spec-decisions/選擇_計劃.after.json").read_text(encoding="utf-8"))["rows"][0]["id"]
        r = _cpl_cli(root, fake, "--vault", str(Path(root) / _KSP_V), "spec-origin", "選擇_計劃", "--answer", did, "--quote=照這樣就好", "--as-is")
        p = Path(root) / "governance/spec-decisions/選擇_計劃.after.json"
        plan = Path(root) / _KSP_V / "Projects/選擇_計劃.md"
        check("列決定 S11 唯一的決定答過照這樣、又沒有存活 → 那一段不印", r.returncode == 0 and "要人處理的" not in _cpl_points(root, fake)[0].stdout, r.stderr)
        text = plan.read_text(encoding="utf-8")
        plan.write_text(text.replace(f"答 {did} 照這樣", f"答 {did} 另有說法"), encoding="utf-8")
        out = _cpl_points(root, fake)[0].stdout
        check("列決定 S11 沒有存活、人說過不要這樣 → 那一段照印", p.is_file() and f"答 {did} 照這樣" in text and "要人處理的(0 個存活)" in out and "人說過不要這樣,現在還是這樣(1 題" in out and "要問人的決定" not in out, out[-1500:])
    finally:
        _ck_cleanup(*roots)


def _sd_swap(m, **kw):
    """把共用模組的幾個名字暫時換掉,離開一定換回(整個程序共用同一份模組)。"""
    from unittest import mock
    return mock.patch.multiple(m, **kw)


def _sd_rep(**kw):
    """spec-origin 報告裡,列決定那一段讀得到的欄位。"""
    return {"plan": "Projects/P_計劃.md", "base": None, "quotes": [], "claims": {}, "rows": [], "ask": [], "rest": [], "degraded": [], "decisions": None, **kw}


def _sd_kept(i, sit, **kw):
    """收進清單檔的一筆。"""
    return {"id": f"d-0000000{i}", "n": i, "situation": sit, "now": f"{sit}的做法", "alt": "別的做法", "at": "S1", "quote": "", "found": True, "same_as": None, **kw}


def _sd_one(*rows, val=None):
    """一題(_sd_view 交出來的形狀)。"""
    return {"id": (rows[0]["same_as"] or rows[0]["id"]) if rows else val["id"], "rows": list(rows), "val": val}


def _sd_hard(i, value, clause="S1", tests=(), where="預期值表第 9 行"):
    """一題寫死的值(報告裡的形狀)。"""
    return {"id": f"v-{i}", "values": [{"value": x} for x in ([value] if isinstance(value, str) else value)], "clause": clause, "tests": list(tests), "where": where, "degraded": False}


def t_spec_decisions_units_diff():
    """[列決定 S2、S4、S15] 不開 git,直接餵 diff 原文:行號、前後文、換行、BOM、非 UTF-8 的字、沒附的檔、截斷與分份的界線。預期值照 git diff 的格式手寫。
    翻紅釘:指紋遇到非 UTF-8 的字就崩 → 那條紅;任何一個界線差一 → 對應那條紅。"""
    import shutil
    import tempfile
    from types import SimpleNamespace as NS
    m = _load_lumos_inproc()
    head = lambda a, b=None: f"diff --git a/{a} b/{b or a}\n".encode()
    two = head("x/a.kt") + b"index 1..2 100644\n--- a/x/a.kt\n+++ b/x/a.kt\n@@ -3,3 +3,3 @@ class A\n \xef\xbb\xbfkeep\n-\told\r\n+\tnew\r\n same\n@@ -20 +20,2 @@\n+add\n tail\n"
    check("列決定 S2 一支檔:行號、前後文、斷點、加減的行", m._sd_chunk(two) == {"path": "x/a.kt", "adds": ["\tnew\r", "add"], "dels": ["\told\r"], "new": [None, (3, "keep"), (4, "\tnew"), (5, "same"), None, (20, "add"), (21, "tail")],
                                                            "text": "@@\n keep\n-\told\n+\tnew\n same\n@@\n+add\n tail"}, str(m._sd_chunk(two)))
    gone = head("gone.kt") + b"deleted file mode 100644\n--- a/gone.kt\n+++ /dev/null\n@@ -1 +0,0 @@\n-bye\n"
    odd = b'diff --git "a/q\\"t.kt" "b/q\\"t.kt"\nindex 1..2 100644\n--- "a/q\\"t.kt"\n+++ "b/q\\"t.kt"\n@@ -1 +1 @@\n-1\n+2\n'
    raw = two + gone + odd + head("p.jar") + b"index 1..2 100644\nBinary files a/p.jar and b/p.jar differ\n" + head("m.sh") + b"old mode 100644\nnew mode 100755\n" + head("o.kt", "n.kt") + b"similarity index 100%\nrename from o.kt\nrename to n.kt\n" + b'diff --git "a/q\\"1.kt" "b/q\\"2.kt"\nsimilarity index 100%\nrename from "q\\"1.kt"\nrename to "q\\"2.kt"\n' + head("c1", "c2") + b"old mode 100644\n"
    files, skipped = m._sd_split(raw)
    check("列決定 S2 刪掉的檔用舊路徑", sorted(files) == ["gone.kt", "x/a.kt"] and files["gone.kt"]["dels"] == ["bye"] and files["gone.kt"]["adds"] == [])
    other = "只改了權限,或檔名有特別字元"
    check("列決定 S2 附不了的檔各講是哪一支、為什麼", [(x["file"], x["why"]) for x in skipped] == [('q"t.kt', other), ("p.jar", "二進位檔"), ("m.sh", other), ("o.kt → n.kt", "只改了檔名"), ('q"1.kt → q"2.kt', "只改了檔名"), ("a/c1 b/c2", other)], str(skipped))
    sums = m._sd_sums(raw, m._so_deadline())
    check("列決定 S15 逐支的指紋只有附得了的檔,跟單獨算的一樣", sums == {p: m._sd_sum(f) for p, f in files.items()} and {len(x) for x in sums.values()} == {32}, str(sums))
    big5 = lambda a, b: m._sd_chunk(head("b.cs") + b"--- a/b.cs\n+++ b/b.cs\n@@ -1 +1 @@\n-// \xa4" + a + b"\n+// \xa4" + b + b"\n")
    one = big5(b"\xa4", b"\xe5")
    check("列決定 S2 不是 UTF-8 的程式檔 → 照出材料,看不懂的字換掉", one["text"] == "@@\n-// \ufffd\ufffd\n+// \ufffd\ufffd" and one["new"] == [None, (1, "// \ufffd\ufffd")], str(one))
    check("列決定 S15 不是 UTF-8 的字改了,指紋也會變", m._sd_sum(one) == m._sd_sum(big5(b"\xa4", b"\xe5")) != m._sd_sum(big5(b"\xa4", b"\xe6")))
    same = {"dels": ["a"], "adds": ["e\u0301"]}
    check("列決定 S15 行尾 CR、BOM、同一個字的兩種組法不算改過;加減對調算", m._sd_sum({"dels": ["\ufeffa\r"], "adds": ["\u00e9"]}) == m._sd_sum(same) != m._sd_sum({"dels": same["adds"], "adds": same["dels"]}))
    check("列決定 S15 動工前的指紋看條款與預期值表,長度 32", len({m._sd_plan_sha(_sd_rep(claims={"S1": {"body": b}}, rows=[{"clause": c, "input": i, "body": e}])) for b, c, i, e in (("甲", "S1", "入", "出"), ("乙", "S1", "入", "出"), ("甲", "S2", "入", "出"), ("甲", "S1", "進", "出"), ("甲", "S1", "入", "去"))}) == 5 and len(m._sd_plan_sha(_sd_rep())) == 32)

    d = Path(tempfile.mkdtemp())
    try:
        for n, b in (("f.kt", b"val a = 1\nval b = 2\n"), ("empty.kt", b""), ("big5.kt", b"// \xa4\xa4\n"), ("note.txt", b"x"), ("docs/v/n.kt", b"x"), ("governance/g.kt", b"x")):
            (d / n).parent.mkdir(parents=True, exist_ok=True)
            (d / n).write_bytes(b)
        ok = lambda *names: NS(returncode=0, stdout=b"".join(x.encode() + b"\0" for x in names))
        asked = []

        def go(diffs, names=ok("x/a.kt", "r.md", "docs/v/z.txt"), free=ok("f.kt", "empty.kt", "big5.kt", "note.txt", "docs/v/n.kt", "governance/g.kt"), late=0, tip=None):
            asked.clear()
            left = list(diffs)
            with _sd_swap(m, _lens_git_dl=lambda rr, *a, **k: (asked.append(a), free)[1] if a[0] == "ls-files" else names, _ns_diff=lambda rr, *a, **k: (asked.append(a), left.pop(0))[1]):
                return m._sd_changes(d, "B", "docs/v/", m._so_deadline() - late, tip)
        ch = go([two])
        check("列決定 S2 改到的與還沒追蹤的程式檔都附,圖譜與卷證不算", sorted(ch["files"]) == ["f.kt", "x/a.kt"] and ch["files"]["f.kt"] == {"path": "f.kt", "adds": ["val a = 1", "val b = 2"], "dels": [], "new": [(1, "val a = 1"), (2, "val b = 2")], "text": "@@\n+val a = 1\n+val b = 2"}, str(ch))
        check("列決定 S2 沒附的講原因:不是程式、不是 UTF-8;空檔不提", [(x["file"], x["why"]) for x in ch["skipped"]] == [("big5.kt", "不是 UTF-8"), ("note.txt", "不是程式或設定檔"), ("r.md", "不是程式或設定檔")], str(ch["skipped"]))
        check("列決定 S2 沒有改名 → 只問 git 一次,帶前後 8 行;指紋長度 32", [a[0] for a in asked] == ["ls-files", "-U8"] and len(ch["sha"]) == 32, str(asked))
        moved = head("o.kt", "n.kt") + b"similarity index 90%\nrename from o.kt\nrename to n.kt\n--- a/o.kt\n+++ b/n.kt\n@@ -1 +1 @@\n-1\n+2\n"
        apart = head("o.kt") + b"--- a/o.kt\n+++ /dev/null\n@@ -1 +0,0 @@\n-1\n" + head("n.kt") + b"--- /dev/null\n+++ b/n.kt\n@@ -0,0 +1 @@\n+2\n"
        check("列決定 S15 認成改名時再問一次;指紋跟沒認出來時一樣", go([moved, apart])["sha"] == go([apart])["sha"] and go([moved, apart])["files"].keys() == {"n.kt", "f.kt"} and [a[0] for a in asked] == ["ls-files", "-U8", "--no-renames"], str(asked))
        bad = NS(returncode=1, stdout=b"")
        check("列決定 S2 git 任何一步失敗 → 讀不出改動", [go([two], names=None), go([two], names=bad), go([two], free=None), go([two], free=bad), go([None]), go([two], late=10_000)] == [None] * 6)
        check("列決定 S2 比某個提交時不看還沒追蹤的檔", go([two], free=None, tip="T")["files"].keys() == {"x/a.kt"} and [a[:3] for a in asked] == [("-U8", "B", "T")], str(asked))
        base = go([two])["sha"]
        check("列決定 S2 ★對照★ 沒給提交時只帶起點", asked[1][1:3] == ("B", "--"), str(asked))
        (d / "f.kt").write_bytes(b"val a = 1\nval b = 3\n")
        check("列決定 S15 還沒追蹤的檔改了,指紋也會變", base != go([two])["sha"])
        added = lambda p, body: head(p) + f"new file mode 100644\n--- /dev/null\n+++ b/{p}\n@@ -0,0 +1 @@\n".encode() + b"+" + body
        none, far = ok(), b"\xa4" * 8000 + b"\0\n"
        for n, b in (("a.kt", b"val a = 1\n"), ("a5.kt", b"// \xa4\xa4\n"), ("a6.kt", b"\xa4\0\n"), ("a7.kt", far)):
            (d / n).write_bytes(b)
        for what, n, after in (("名字排在最前面", "a.kt", added("a.kt", b"val a = 1\n") + two), ("不是 UTF-8", "a5.kt", added("a5.kt", b"// \xa4\xa4\n") + two), ("有 NUL(git 當二進位檔)", "a6.kt", head("a6.kt") + b"Binary files /dev/null and b/a6.kt differ\n" + two), ("第 8000 個位元組之後才有 NUL(git 當文字檔)", "a7.kt", added("a7.kt", far) + two)):
            check(f"列決定 S15 還沒追蹤的檔{what} → 提交之後指紋不變", go([two], free=ok(n))["sha"] == go([after], free=none)["sha"])
        check("列決定 S15 ★對照★ 沒追蹤、不是 UTF-8 的檔有沒有在,指紋不同", go([two], free=ok("a5.kt"))["sha"] != go([two], free=none)["sha"])
        check("列決定 S2 列出來之後讀不到的檔 → 講原因,不崩", go([two], free=ok("gone.kt"))["skipped"][0] == {"file": "gone.kt", "why": "讀不到,或超過單檔 5 MB 的上限"})
        late = go([b""], late=10_000)
        check("列決定 S2 時間用完、還沒讀到的檔照實講", late["files"] == {} and ("f.kt", "時間用完") in [(x["file"], x["why"]) for x in late["skipped"]], str(late))
    finally:
        shutil.rmtree(d, ignore_errors=True)

    f = {"new": [(1, "first()"), (2, "  "), (3, "then()"), None, (9, "aaaaa"), (10, "end()")]}
    cov = lambda s: m._sd_cover(f, s)
    check("列決定 S11 對到第一行、跨過空白行(空白行不算)", cov("first()") == {1} and cov("first()\n\nthen()") == {1, 3} and cov("end()") == {10})
    check("列決定 S11 找不到、比整份還長、跨斷點、自己疊在自己上面的重複 → 都不併", [cov(x) for x in ("none()", "x" * 99, "then()aaaaa", "aaaa", "", " ")] == [set()] * 6, str([cov(x) for x in ("none()", "x" * 99, "then()aaaaa", "aaaa", "", " ")]))

    with _sd_swap(m, _SD_PART_MAX=10):
        pack = lambda **kw: m._sd_pack({k: {"text": v} for k, v in kw.items()})
        check("列決定 S4 剛好等於上限:不截、可以裝在同一份", pack(a="@@\n+123456", b="x") == ([["a"], ["b"]], {"a": "@@\n+123456", "b": "x"}, []) and pack(a="12345", b="67890", c="1", d="123456789", e="1")[0] == [["a", "b"], ["c", "d"], ["e"]], str(pack(a="12345", b="67890", c="1", d="123456789", e="1")))
        check("列決定 S4 超過一個字就截,切在行尾;只有一行就硬切", pack(a="@@\n+1\n+2345") == ([["a"]], {"a": "@@\n+1"}, ["a"]) and pack(a="@@\n+1234567") == ([["a"]], {"a": "@@\n+123456"}, ["a"]), str(pack(a="@@\n+1\n+2345")))
    flat = m._sd_flat_text("@@\n keep it\n-old one\n+new one\n\n@@\n+z")
    check("直接列 S3 附的文字:舊的一邊、新的一邊各自連起來,段與段不相連", flat == "\nkeepitoldone\n\n\nkeepitnewone\nz", repr(flat))

    env, skip = NS(vault=d / "docs/v"), lambda n: [{"file": f"s{i}", "why": "略"} for i in range(n)]
    def bodies(ch, base="B"):
        with _sd_swap(m, _sd_changes=lambda *a: ch, _so_vault_rel=lambda *a: "docs/v/"):
            return m._sd_after_bodies(env, d, base)
    ch = lambda n, **fs: {"files": {k: {"text": x} for k, x in fs.items()}, "skipped": skip(n), "sha": "s"}
    check("列決定 S3 算不出起點、讀不到改動、沒有改動 → 各講原因", [bodies(*x)[3] for x in ((ch(0, a="t"), None), (None,), (ch(0),), (ch(2),))] ==
          ["算不出改動前是哪一版(找不到主線);用 --base <提交> 指定", "git 讀不到這次的程式改動(或時間用完),這次出不了材料", "程式還沒有改動;寫完程式再列,動工前用 --decisions before",
           "程式還沒有改動(有 2 支改到的檔不是程式或設定檔,或附不了);寫完程式再列,動工前用 --decisions before"], str([bodies(*x)[3] for x in ((ch(0, a="t"), None), (None,), (ch(0),), (ch(2),))]))
    title = "## 這次的程式改動(加號是新寫的行,減號是刪掉的行——也就是改動前的行為)\n"
    got = bodies(ch(0, a="@@\n+x"))
    check("列決定 S2 都附完 → 沒有〈沒附〉那一節", got == (ch(0, a="@@\n+x"), [f"{title}\n### a\n\n@@\n+x\n"], {"a": "\n\n\nx"}, None), str(got))
    lost = [bodies(ch(n, a="t"))[1][0].split("## 沒附或沒附完的檔\n\n", 1)[1].split("\n") for n in (1, 100, 101, 103)]
    check("列決定 S2 沒附的檔最多列 100 支,其餘講還有幾支", lost[0] == ["- s0:略"] and len(lost[1]) == 100 and lost[2][99:] == ["- s99:略", "- …另有 1 支"] and lost[3][100:] == ["- …另有 3 支"], str(lost[2][-2:]))


def t_spec_decisions_units_rows():
    """[直接列 S3、S4、S5] 不開 git,直接餵答案:形狀、存成什麼樣子、清單檔讀得懂嗎、參數怎麼湊。預期值照計劃〈範圍〉2 與〈預期值表〉手寫。
    翻紅釘:拿掉任何一道檢查、界線差一 → 對應那條紅。"""
    import json as _j
    import shutil
    import tempfile
    m = _load_lumos_inproc()
    bef, aft = _sd_row(quote="帶標記"), _sd_row(file="a.kt", quote="val a")
    shape = m._sd_shape
    check("直接列 S4 ★對照★ 完整的一筆收;位置、引句、題號不給或給 null 也收", [shape(bef, "before"), shape(aft, "after"), shape({"situation": "甲", "now": "0", "alt": "乙"}, "after"), shape({**bef, "clause": None, "quote": None, "same_as": None}, "before"), shape({**bef, "多的": [1]}, "before")] == [None] * 5)
    text = "每一欄都要是字串"
    for x, why in (([], "不是一個物件"), *(({**bef, k: x}, f"{k} 要寫") for k in ("situation", "now", "alt") for x in (1, None, " 。")), ({**bef, "clause": 1}, text), ({**bef, "quote": ["x"]}, text), ({**bef, "same_as": 3}, text)):
        check(f"直接列 S4 形狀不對 → 講是哪一欄({why})", shape(x, "before") == why, f"{x} → {shape(x, 'before')}")
    check("直接列 S4 寫完後看的是 file 那一欄", [shape({**aft, "file": 1}, "after"), shape({**aft, "clause": 1}, "after"), shape({**bef, "file": 1}, "before")] == [text, None, None])
    keys = ("situation", "now", "alt", "clause", "quote", "same_as")
    check("直接列 S4 每一欄都量長度:600 收、601 退", [shape({**bef, k: "字" * n}, "before") for n in (600, 601) for k in keys] == [None] * 6 + ["有一欄超過 600 字"] * 6)
    check("直接列 S4 每一欄都查壞掉的字元", all("壞掉的字元" in (shape({**bef, k: "甲乙\ud800"}, "before") or "") for k in keys))

    la = {"kind": "after", "files": {"a.kt": "\nvala=2;keep()", "b.kt": "end()"}, "known": ["d-1"]}
    lb = {"kind": "before", "files": {"": "-[S1]帶標記"}, "known": []}
    row = lambda lst=la, n=3, **kw: m._sd_row({"situation": " 情況 ", "now": " 做法 ", "alt": " 別的 ", **kw}, n, lst)
    g = row(file=" a.kt ", quote=" val a = 2 ", same_as=" d-1 ")
    check("直接列 S3 收下的那一筆:前後空白去掉、排第幾照記", {k: x for k, x in g.items() if k != "id"} == {"n": 3, "situation": "情況", "now": "做法", "alt": "別的", "at": "a.kt", "quote": "val a = 2", "found": True, "same_as": "d-1", "basis": "", "changed": "", "category": "其他"}, str(g))
    check("直接列 S3 引句在不在材料裡:只看它說的那支檔;沒引、檔不在都算不在", [row(file=f, quote=q)["found"] for f, q in (("a.kt", "keep()"), ("b.kt", "keep()"), ("c.kt", "keep()"), ("a.kt", ""), ("a.kt", " "))] == [True, False, False, False, False])
    check("直接列 S3 動工前的引句看整份條款,條款欄怎麼寫都行", [row(lb, clause=c, quote=q)["found"] for c, q in (("S1", "帶 標記"), ("S1, S2", "帶標記"), ("", "帶標號"))] == [True, True, False] and row(lb, clause="S1, S2")["at"] == "S1, S2")
    check("直接列 S3 沒給位置、引句、題號 → 空字串與 None;題號沒問過就當沒填", [(x["at"], x["quote"], x["same_as"]) for x in (row(file=None, quote=None), row(same_as="d-2"))] == [("", "", None)] * 2)
    vary = [row(file="a.kt", quote="val a"), row(n=9, file="a.kt", quote="vala", alt="改別的"), row(file="a.kt", quote="val b"), row(file="b.kt", quote="val a"), row(file="a.kt", quote="val a", now="二"), row(file="a.kt", quote="val a", situation="二")]
    ids = [x["id"] for x in vary]
    check("直接列 S5 題號看情況、做法、位置、引句,不看空白、另一種結果與排第幾", ids[0] == ids[1] and len(set(ids)) == 5 and all(len(x) == 10 for x in ids), str(ids))
    check("列決定 S12 題號的算法不能變(人的回答靠它對回來)", ids[0] == "d-4f0da9e2", ids[0])

    kept = _sd_kept(1, "甲")
    check("列決定 S16 ★對照★ 好的一筆讀得懂", m._sd_row_ok(kept) and m._sd_row_ok({**kept, "same_as": "d-2", "found": False}))
    for name, x in (("不是物件", "字"), ("題號不是字串", {**kept, "id": 1}), ("題號形狀不對", {**kept, "id": "d-00000001x"}), ("順位不是整數", {**kept, "n": True}), ("引句在不在不是真假值", {**kept, "found": 1}), ("指到的題號不是字串", {**kept, "same_as": 1}), *((f"{k} 不是字串", {**kept, k: None}) for k in ("situation", "now", "alt", "at", "quote"))):
        check(f"列決定 S16 清單檔的一筆{name} → 讀不懂", not m._sd_row_ok(x))

    d = Path(tempfile.mkdtemp())
    try:
        wd = d / "governance/spec-decisions"
        wd.mkdir(parents=True)
        p, doc = wd / "P_計劃.after.json", {"v": 2, "kind": "after", "list": "L", "made": 5, "sha": "s", "base": None, "rows": [kept]}
        bad = "governance/spec-decisions/P_計劃.after.json 讀不懂(舊格式、手改過、合併衝突或太大),當成還沒列過"
        load = lambda: m._sd_load(d, "Projects/P_計劃.md", "after")
        check("列決定 S16 沒收過 → 沒有,也不算壞", load() == (None, None))
        for x in (doc, {**doc, "base": "b", "rows": []}):
            p.write_text(_j.dumps(x), encoding="utf-8")
            check("列決定 S16 ★對照★ 好的清單檔", load() == (x, None), str(load()))
        for x in ([], {**doc, "kind": "before"}, {**doc, "list": 1}, {**doc, "made": True}, {**doc, "made": "5"}, {**doc, "sha": None}, {**doc, "base": 1}, {**doc, "rows": {}}, {**doc, "rows": [kept, "字"]}):
            p.write_text(_j.dumps(x), encoding="utf-8")
            check("列決定 S16 清單檔任何一欄不對 → 講讀不懂、不丟例外", load() == (None, bad), f"{x} → {load()}")
        for raw in (b"\xff", b"{", (_j.dumps(doc)[:-1] + ', "x": ' + "[" * 128 + "]" * 128 + "}").encode()):
            p.write_bytes(raw)
            check("列決定 S16 清單檔不是 JSON、或疊太多層 → 講讀不懂", load() == (None, bad), str(load())[:200])
        p.write_text(_j.dumps(doc), encoding="utf-8")
        with _sd_swap(m, _SD_DOC_MAX=10):
            check("列決定 S16 清單檔太大 → 不讀", load() == (None, bad))
        real = wd.rename(d / "governance/else")
        wd.symlink_to(real)
        check("列決定 S16 清單資料夾是符號連結 → 不讀", load() == (None, bad), str(load()))
        check("列決定 S16 兩份一起讀:有的才放、壞的講原因", m._sd_docs(d, "Projects/P_計劃.md") == ({}, [bad]))

        work = d / ".lumos/note-audit/spec-decisions"
        work.mkdir(parents=True)
        lst = {"kind": "after", "made": 1, "plan": "Projects/P_計劃.md", "sha": "s", "parts": [], "known": [], "files": {}}
        lid, put = "0123456789ab", lambda x: (work / "0123456789ab.json").write_text(_j.dumps(x), encoding="utf-8")
        put(lst)
        check("列決定 S3 ★對照★ 出材料時記下的那份讀得回來", m._sd_list(d, lid)[0] == lst, str(m._sd_list(d, lid)))
        for x in ([], *({k: y for k, y in lst.items() if k != gone} for gone in lst), {**lst, "kind": "x"}, {**lst, "made": True}):
            put(x)
            check("列決定 S3 記下的那份缺欄或型別不對 → 當成不在了", m._sd_list(d, lid) == (None, None), str(x))
        deep = lambda n: (work / f"{lid}.json").write_text(_j.dumps(lst)[:-1] + ', "x": ' + "[" * n + "]" * n + "}", encoding="utf-8")
        deep(127)
        check("列決定 S3 ★對照★ 多一欄、疊 128 層(含最外層)照讀", m._sd_list(d, lid)[0] is not None)
        deep(128)
        check("列決定 S3 記下的那份疊太多層 → 當成不在了,不崩", m._sd_list(d, lid) == (None, None))
        put(lst)
        with _sd_swap(m, _choice_layer_work=lambda *a: (None, "拿不到")):
            check("列決定 S3 工作目錄拿不到 → 當成清單不在了", m._sd_list(d, lid) == (None, None))
        (work.parent / "x.json").write_text(_j.dumps(lst), encoding="utf-8")
        check("列決定 S3 編號帶路徑 → 不讀那個檔", m._sd_list(d, "../x") == (None, None))
        ans = d / "a.json"
        hand = lambda rows, rel="Projects/P_計劃.md", i=lid: (ans.write_text(rows if isinstance(rows, str) else _j.dumps(rows), encoding="utf-8"), m._sd_handed_in(d, rel, str(ans), i))[1]
        check("列決定 S5 ★對照★ 交回來的答案:剛好 200 筆照收", hand([1] * 200) == (lst, [1] * 200, None, None))
        why = [hand([], i="0" * 12), hand([], rel="Projects/別.md"), hand("{}"), hand([1] * 201)]
        asked = []
        with _sd_swap(m, _choice_layer_load_result=lambda p: asked.append(p)):
            hand([], i="0" * 12)
        check("列決定 S3 清單不在就不讀答案檔(跟選擇點判讀一樣)", asked == [])
        check("列決定 S3 整份不收的四種原因", all(x[:3] == (None, None, None) for x in why) and [k in x[3] for k, x in zip(("清單不在了", "是 Projects/P_計劃.md 的,不是 Projects/別.md 的", "不是一個 JSON 陣列", "一次交了 201 筆,最多 200 筆"), why)] == [True] * 4, str(why))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    check("列決定 S3 參數怎麼湊:可以的", [m._sd_args_bad(*x) for x in ((None, None, None, None, None, None, True), ("after", None, None, None, None, "B", False), (None, "x", "L", None, None, None, False), (None, None, "L", 1, None, None, False), (None, None, None, None, "d-1", None, True), (None, None, None, None, None, "B", False))] == [None] * 6)
    one, pair, base, js = "--decisions、--part、--record、--answer、--asked 一次只能用一個", "--record <結果.json> 與 --part <n> 都要一起帶 --list <編號>(--decisions 印的那個)", "--base 只跟 --decisions 或平常那份報告一起用;收答案一律照出材料那時記下的起點", "--json 只給平常那份報告用"
    table = [(("after", "x", "L", None, None, None, False), one), (("after", None, None, None, "d-1", None, False), one), ((None, None, "L", 1, "d-1", None, False), one), ((None, "x", None, None, None, None, False), pair), ((None, None, None, 1, None, None, False), pair), ((None, None, "L", None, None, None, False), pair),
             ((None, "x", "L", None, None, "B", False), base), ((None, None, "L", 1, None, "B", False), base), (("after", None, None, None, None, None, True), js), ((None, "x", "L", None, None, None, True), js), ((None, None, "L", 1, None, None, True), js)]
    for a, want in table:
        check("列決定 S3 參數怎麼湊:不行的各講原因", m._sd_args_bad(*a) == want, f"{a} → {m._sd_args_bad(*a)}")


def t_spec_decisions_units_view():
    """[直接列 S2、S6、S7、S8] 不開 git,直接餵收過的清單與報告:順序、去掉、說不要的、每一題印什麼、材料的前後兩段。預期值照計劃〈範圍〉3 與〈預期值表〉手寫。
    翻紅釘:順序換掉、少印一項、看錯邊 → 對應那條紅。"""
    import contextlib
    import io
    m = _load_lumos_inproc()

    def out(fn, *a):
        b = io.StringIO()
        with contextlib.redirect_stdout(b):
            fn(*a)
        return b.getvalue().splitlines()
    ans = lambda item, ok, i="Q1": {"id": i, "text": "話", "answer": {"item": item, "as_is": ok, "values": []}, "agree": []}
    free = {"id": "Q8", "text": "話", "answer": None, "agree": []}
    claims = {"S1": {"body": "印配料"}, "S2": {"body": "印空白"}}
    rep = _sd_rep(claims=claims, quotes=[free], ask=[_sd_hard(1, "※"), _sd_hard(2, "◎")], rest=[_sd_hard(3, "◆", "S2")])
    doc = lambda kind, *rows: {"kind": kind, "list": "L" + kind[0], "rows": list(rows)}

    def view(docs, rep=rep, stale=({"x.kt": 1}, "舊")):
        with _sd_swap(m, _sd_docs=lambda *a: (docs, ["壞一份"]), _sd_stale=lambda *a: stale):
            return m._sd_view("rr", "P", rep, "docs/v/", None)
    ids = lambda gs: [(g["id"], [r["id"][-1] for r in g["rows"]], g["val"] and g["val"]["id"]) for g in gs]
    check("列決定 S10 沒收過清單 → 沒有這一段", view({}) == (None, ["壞一份"]))
    early, late = doc("before", _sd_kept(9, "早")), doc("after", _sd_kept(3, "丙"), _sd_kept(1, "甲"), _sd_kept(2, "乙"))
    v, probs = view({"before": early, "after": late})
    check("直接列 S6 照那位 AI 排的順位,不看存的先後;寫死的值接在後面;前五題先問", (ids(v["ask"]), ids(v["rest"])) == ([("d-00000001", ["1"], None), ("d-00000002", ["2"], None), ("d-00000003", ["3"], None), ("v-1", [], "v-1"), ("v-2", [], "v-2")], [("v-3", [], "v-3")]), str(v)[:900])
    check("直接列 S6 其他幾格:有寫完後那份就用它、幾筆、照舊版的說法", (v["kind"], v["list"], v["n"], v["stale"], v["files"], v["dropped"], v["against"], probs) == ("after", "La", 3, "舊", {"x.kt": 1}, [], [], ["壞一份"]), str(v)[:900])
    check("直接列 S6 ★對照★ 只有動工前那份就用它", (lambda v: (v["kind"], v["ask"][0]["id"]))(view({"before": early})[0]) == ("before", "d-00000009"))
    tie = doc("after", _sd_kept(4, "一之一", n=1), _sd_kept(5, "一之二", n=2), _sd_kept(6, "二之一", n=1))
    check("直接列 S5 分兩份交的:各份的第一筆在前,同順位照交的先後", [g["id"][-1] for g in view({"after": tie}, _sd_rep())[0]["ask"]] == ["4", "6", "5"])
    many = doc("after", _sd_kept(1, "指過的", same_as="d-000000aa"), _sd_kept(2, "不要的"), _sd_kept(3, "也指過的", same_as="d-000000aa"), _sd_kept(4, "指到值", same_as="v-7"), _sd_kept(5, "還沒答"))
    v = view({"after": many}, {**rep, "quotes": [free, ans("d-000000aa", True), ans("d-00000002", False, "Q2"), ans("v-7", True, "Q3")]})[0]
    check("直接列 S7、S8 答過照這樣的去掉(兩筆指同一題算一題)、說不要的另列、其他照問", (ids(v["dropped"]), ids(v["against"]), [g["id"] for g in v["ask"]]) == ([("d-000000aa", ["1", "3"], None), ("v-7", ["4"], None)], [("d-00000002", ["2"], None)], ["d-00000005", "v-1", "v-2", "v-3"]), str(v)[:900])
    v2 = view({"after": many}, {**rep, "quotes": [ans("d-000000aa", True), ans("d-000000aa", False, "Q2")]})[0]
    check("直接列 S8 同一題答過兩次 → 看後面那次", ids(v2["against"]) == [("d-000000aa", ["1", "3"], None)] and v2["dropped"] == [])
    check("選項代號 S5 只有動工前那份 → 沒有「沒再列出」的;兩份都在 → 沒答、沒指到的才算", (view({"before": early})[0]["unconfirmed"], ids(view({"before": early, "after": late})[0]["unconfirmed"]), view({"before": early, "after": doc("after", _sd_kept(3, "丙", same_as="d-00000009"))})[0]["unconfirmed"], view({"before": early, "after": late}, {**rep, "quotes": [ans("d-00000009", False)]})[0]["unconfirmed"])
          == ([], [("d-00000009", ["9"], None)], [], []))
    old = doc("before", _sd_kept(1, "當時答過", same_as="d-000000aa"), *(_sd_kept(i, f"早{i}", n=i) for i in (6, 2, 3, 4, 5, 7)))
    check("選項代號 S5 問過的是動工前那份的前五個,當時已經答過的不占位置", [g["id"][-1] for g in m._sd_unanswered({"before": old}, {})] == ["2", "3", "4", "5", "6"] and m._sd_unanswered({}, {}) == [] and m._sd_unanswered({"before": None}, {}) == [])
    check("選項代號 S5 用沒答的那題的題號找得到", m._sd_find_group(view({"before": early, "after": late})[0], "d-00000009")["rows"][0]["situation"] == "早")
    find = lambda q, v=v: (lambda g: g and g["id"])(m._sd_find_group(v, q))
    check("列決定 S12 找題號:那一題的、這次列的任何一筆;說不要的也找得到;寫死的值與去掉的走原本的路", [find("d-00000005"), find("d-00000002"), find("v-1"), find("d-000000aa"), find("d-0"), find("d-1", None)] == ["d-00000005", "d-00000002", None, None, None, None] and find("d-00000003", v2) == "d-000000aa")
    check("列決定 S11 連在一起的併成一組", m._sd_groups([1, 2, 3, 4], [(1, 2), (2, 3)]) == [[1, 2, 3], [4]] and m._sd_groups([1, 2, 3, 4], [(4, 1)]) == [[1, 4], [2], [3]])

    where = lambda **kw: m._sd_where_text(_sd_kept(1, "甲", **kw))
    check("直接列 S3 位置怎麼講", [where(at="a.kt", quote=" a \n b "), where(at="a.kt"), where(at="", quote="x"), where(at=""), where(at="a.kt", quote="x", found=False)] == ["a.kt、「a b」", "a.kt", "「x」", "沒給位置", "a.kt、「x」(引的那一句不在材料裡,問之前先核對)"], str([where(at="a.kt", quote=" a \n b "), where(at="", quote="x")]))
    check("列決定 S12 附在回答後面的那一行", m._sd_asked_line(m._sd_row_text(_sd_kept(1, "[S1]\n情"))) == "  (問的是:\uff3bS1\uff3d 情;當時的做法:\uff3bS1\uff3d 情的做法)", m._sd_asked_line(m._sd_row_text(_sd_kept(1, "[S1]\n情"))))
    two, lone = _sd_one(_sd_kept(1, "甲\n情"), _sd_kept(2, "乙", same_as="d-00000001", at="S2")), _sd_one(val=_sd_hard(1, "※"))
    check("直接列 S6 一題的細節:另一種結果、位置、指到同一題的其他幾筆", m._sd_question(two) == "d-00000001 甲 情 → 現在:甲 情的做法" and m._sd_more(two, rep) == ["也說得通:別的做法", "位置:S1", "同一題:乙 → 現在:乙的做法", "也說得通:別的做法", "位置:S2"], str(m._sd_more(two, rep)))
    check("直接列 S6 寫死的值 → 照原本那兩行", m._sd_question(lone) == "v-1 「※」 — 預期值表第 9 行,條款 S1" and m._sd_more(lone, rep) == ["需求沒說過要用「※」,它出現在「印配料」這一條。這是你要的嗎?不是的話要什麼?"], str(m._sd_more(lone, rep)))

    v = {"kind": "after", "list": "LA", "n": 2, "stale": "", "dropped": [], "against": [], "ask": [], "rest": [], "unconfirmed": [], "scan": []}
    pr = lambda degraded=(), all_=True, **kw: out(m._sd_print, _sd_rep(claims=claims, degraded=list(degraded), decisions={**v, **kw}), "P_計劃", all_)
    one, yes = _sd_one(_sd_kept(3, "說不要")), _sd_one(_sd_kept(5, "答過 甲", same_as="d-000000aa"))
    top = "沒講定的決定(寫完程式後列的,清單 LA):2 個,都是 AI 補的"
    check("列決定 S10 沒有題目時只印開頭一行", pr() == [top], str(pr()))
    check("直接列 S7 去掉的逐題印;照舊版的多一行", pr(stale="照舊版", dropped=[yes, one]) == [top, "  ⚠ 照舊版", "  去掉 2 題,人已經回答過照這樣(指錯就會少問,請掃一眼):", "    d-000000aa 答過 甲 → 現在:答過 甲的做法", "    d-00000003 說不要 → 現在:說不要的做法"], "\n".join(pr(stale="照舊版", dropped=[yes, one])))
    tell = lambda i: [f"     記回答:lumos spec-origin 'P_計劃' --answer {i} --quote=\"<那個人的原話>\"(照這樣就加 --as-is)", "     只記那個人真的說過的話;還沒有人回答就留著,不要自己代填;一般專案沒人回答就停下來等(只停受影響的部分,判不出就當作受影響),標記不等於可以動工"]
    body = ["     也說得通:別的做法", "     位置:S1"]
    check("直接列 S8 人說不要的那一段,記回答的指令用它的題號", pr(against=[one]) == [top, "人說過不要這樣,現在還是這樣(1 題,先處理;改好了就重列一次,那個人改變主意就再記一次回答):", "  - d-00000003 說不要 → 現在:說不要的做法", *body, *tell("d-00000003")], "\n".join(pr(against=[one])))
    ask = [_sd_one(_sd_kept(1, "甲")), lone]
    got = pr(ask=ask, against=[one], rest=[_sd_one(_sd_kept(2, "乙")), lone], degraded=[_sd_hard(9, "#")])
    check("直接列 S6 先問的題:編號、細節、指令用第一題的題號", got[5:13] == ["先問人這 2 題(改成白話再問,值要照抄;都是 AI 補的,還沒有人確認):", "  1. d-00000001 甲 → 現在:甲的做法", *body, "  2. v-1 「※」 — 預期值表第 9 行,條款 S1", "     需求沒說過要用「※」,它出現在「印配料」這一條。這是你要的嗎?不是的話要什麼?", *tell("d-00000001")], "\n".join(got))
    check("列決定 S10 其餘的題與舊符號逐題一行", got[13:] == ["其餘 2 題(AI 補的,還沒有人確認):這批答完再問下一批;會影響程式的都答完,才寫受影響的部分", "  d-00000002 乙 → 現在:乙的做法 — S1", "  v-1 「※」 — 預期值表第 9 行,條款 S1", "改動前的程式出現過、但需求沒說的符號 1 題(出現過不代表這裡也該用;還沒有人確認):", "  v-9 「#」 — 預期值表第 9 行,條款 S1"], "\n".join(got[13:]))
    got = pr(rest=[_sd_one(_sd_kept(2, "乙")), lone], degraded=[_sd_hard(9, "#")], all_=False)
    check("選項代號 S7 預設:其餘與舊符號各一行,只有題數與指令", got == [top, "其餘 2 題(AI 補的,還沒有人確認):這批答完再問下一批;會影響程式的都答完,才寫受影響的部分;先不用看;要看全部:lumos spec-origin 'P_計劃' --all", "改動前的程式出現過、但需求沒說的符號 1 題(出現過不代表這裡也該用;還沒有人確認):先不用看;要看全部:lumos spec-origin 'P_計劃' --all"], "\n".join(got))
    got = pr(ask=ask[:1], unconfirmed=[_sd_one(_sd_kept(4, "早"))])
    check("選項代號 S5 沒答的那一段:題號、細節、還沒有人確認", got[-6:] == ["動工前問過、寫完後沒再列出的 1 題,還沒有人確認(跟這次要問的一起問):", "  - d-00000004 早 → 現在:早的做法", *body, *tell("d-00000001")], "\n".join(got))
    check("列決定 S10 動工前那份標動工前", "動工前先問人這 1 題(" in "\n".join(pr(kind="before", ask=ask[:1])) and "動工前列的" in pr(kind="before")[0])
    js = m._sd_jsonable({**v, "files": 1, "ask": ask})
    check("列決定 S10 機器讀的那份:決定與寫死的值各在自己那一欄", js == {"kind": "after", "list": "LA", "stale": "", "scan": [], "dropped": [], "against": [], "rest": [], "unconfirmed": [], "ask": [{"id": "d-00000001", "decisions": [{"id": "d-00000001", "situation": "甲", "now": "甲的做法", "alt": "別的做法", "at": "S1", "quote": "", "found": True, "basis": None, "changed": None, "category": None}], "values": []}, {"id": "v-1", "decisions": [], "values": ["※"]}]}, str(js))
    hint = lambda **kw: m._sd_gate_hint(_sd_rep(**{"quotes": [free], "claims": claims, **kw}), "P")
    check("列決定 S13 規格閘那一句:有原話、有條款、沒列過才印", "--decisions before" in hint() and [hint(quotes=[]), hint(claims={}), hint(decisions=v)] == [""] * 3)

    prop = {"id": "P1", "text": "提案\n第二行"}
    said = [{"id": "Q1", "who": "甲", "day": "2026-12-01", "text": "話\n二", "answer": {"item": "d-1", "as_is": True, "values": []}, "asked": "當時那題", "agree": [prop]}, {"id": "Q2", "who": "乙", "day": "2026-12-02", "text": "不要", "answer": {"item": "v-7", "as_is": False, "values": [str(i) for i in range(14)]}, "agree": [prop]}, ans("d-2", True, "Q3"), free]
    asked = m._sd_asked(said)
    twelve = "、".join(f"「{i}」" for i in range(12))
    check("直接列 S2 問過的題:當時問的、值最多列 12 個、沒留下來就照講", asked == {"d-1": "- d-1 當時那題;人回答:照這樣(原話見 Q1)", "v-7": f"- v-7 值是{twelve};人回答:不要這樣(原話見 Q2)", "d-2": "- d-2 當時問的是什麼沒有留下來;人回答:照這樣(原話見 Q3)"}, str(asked))
    check("直接列 S2 一個值太長只列前 60 字", "「" + "字" * 60 + "」" in m._sd_asked([{**said[1], "answer": {"item": "v-7", "as_is": False, "values": ["字" * 70]}}])["v-7"])
    t = m._sd_head(_sd_rep(quotes=said[:2]), "after")
    check("列決定 S1 人說過的話與人同意過的提案(同一份只列一次)", t == m._SD_ASK["after"] + "\n" + m._SD_BASIS["after"] + "\n\n# 材料\n\n## 人說過的話(只有這一節算「人說過」)\n\n[Q1] 甲 2026-12-01\n> 話\n> 二\n\n[Q2] 乙 2026-12-02\n> 不要\n\n[P1] AI 的提案,人同意過\n> 提案\n> 第二行\n\n", t)
    check("直接列 S1、S2 沒有問過的題就什麼都不多", m._sd_tail({}) == "" and m._sd_tail({"a": "- 一", "b": "- 二"}).endswith("\n\n- 一\n- 二\n") and m._sd_tail({"a": "- 一"}).startswith("\n## 已經問過的題\n\n"), m._sd_tail({"a": "- 一"}))
    check("列決定 S1 動工前的本文:條款與預期值表;沒有表就寫沒有", m._sd_before_bodies(_sd_rep(claims=claims, rows=[{"clause": "S1", "input": "入", "body": "出"}])) == ["## 條款\n\n- [S1] 印配料\n- [S2] 印空白\n\n## 預期值表\n\n- S1:輸入「入」→ 預期「出」"] and m._sd_before_bodies(_sd_rep(claims=claims))[0].endswith("## 預期值表\n\n(沒有)"))


def t_spec_decisions_units_merge():
    """[列決定 S11、S15、直接列 S9] 不開 git,直接餵存活與決定:只看位置併題、排序、每一題印什麼、〈要人處理的〉那幾行與對帳;清單是不是照舊版列的。預期值照計劃〈預期值表〉S11、S15 手寫。
    翻紅釘:拿掉任何一個條件、排序換一項 → 對應那條紅。"""
    import contextlib
    import io
    from pathlib import PurePosixPath
    m = _load_lumos_inproc()
    hit = lambda line, f="a.kt": ({"file": f, "line": line, "fp": f"{f}{line}"}, {"doc": {"before": "前", "after": "後"}, "pending": False})
    ask = lambda q, *rows, weak=False, risk=(): {"question": q, "weak": weak, "rows": list(rows), "risk": list(risk)}
    rep = _sd_rep(claims={"S1": {"body": "印配料"}})
    grp = lambda i, **kw: _sd_one(_sd_kept(i, f"情{i}", **kw))
    dec = lambda g, *cover, said=None: {"plan": "Projects/P_計劃.md", "g": g, "rep": rep, "cover": set(cover), "said": said}
    go = m._sd_merge_asks
    tell = lambda i: f"記回答:lumos spec-origin 'P_計劃' --answer {i} --quote=\"<那個人的原話>\"(照這樣就加 --as-is)"
    detail = ["也說得通:別的做法", "位置:S1"]
    q1, q2, q3 = ask("問一", hit(5), hit(3)), ask("問二", hit(4)), ask("問三", hit(9))
    heads = lambda got: [a["question"].split()[0] for a in got]
    check("列決定 S11 沒有決定 → 題目原封不動", go([q1, q2], []) == ([q1, q2], []))
    got, head = go([q1, q2, q3], [dec(grp(1), ("a.kt", 3), ("a.kt", 4)), dec(grp(2))])
    check("列決定 S11 一個決定蓋到兩題的行 → 三個併成一題,存活照檔名行號排", [(a["question"], [x["line"] for x, _s in a["rows"]]) for a in got] == [("問一", [3, 4, 5]), ("d-00000002 情2 → 現在:情2的做法", []), ("問三", [9])] and head == [], str([(a["question"], len(a["rows"])) for a in got]))
    check("列決定 S11 併成的那一題:另一個問句、決定的問句與細節、記回答", got[0]["more"] == ["問二", "d-00000001 情1 → 現在:情1的做法", *detail, tell("d-00000001")] and (got[0]["extra"], got[0]["state"], got[0]["weak"], got[0]["where"]) == (1, None, False, "S1"), str(got[0]))
    check("列決定 S11 只有決定的一題:不重複印問句", got[1]["more"] == [*detail, tell("d-00000002")] and got[1]["rows"] == [], str(got[1]))
    check("列決定 S11 沒引程式的決定不跟任何存活併;檔不同、行不同也不併", [len(go([q2], [dec(grp(1), *c)])[0]) for c in ((), (("b.kt", 4),), (("a.kt", 5),), (("a.kt", 4),))] == [2, 2, 2, 1])
    yes, no = dec(grp(1), ("a.kt", 4), said="as_is"), dec(grp(2), ("a.kt", 4), said="other")
    got, head = go([q2, q3], [yes, dec(grp(3), said="as_is")])
    check("列決定 S11 答過照這樣 → 併到存活的排最後並標明,沒併到的不印", [(a["question"], a.get("state")) for a in got] == [("問三", None), ("問二", "人已經回答過")] and got[1]["more"] == ["人回答過照這樣 d-00000001 情1 → 現在:情1的做法"] and head == [] and (got[1]["extra"], got[1]["where"]) == (0, ""), str(got))
    got, head = go([q2, q3], [no])
    check("列決定 S11 說過不要這樣 → 另列在前面;併到的那題不算已經回答", head == ["  人說過不要這樣,現在還是這樣(1 題,先處理):", "    - d-00000002 情2 → 現在:情2的做法 — S1"] and [(a["question"], a.get("state"), a.get("more")) for a in got] == [("問二", None, ["人說過不要這樣 d-00000002 情2 → 現在:情2的做法"]), ("問三", None, None)], f"{head}\n{got}")
    got = go([q2], [yes, no, dec(grp(3), ("a.kt", 4))])[0]
    check("列決定 S11 還有一個沒答的 → 就要問,處數算沒答的那幾個", len(got) == 1 and got[0]["state"] is None and got[0]["extra"] == 1 and got[0]["more"][-1] == tell("d-00000003"), str(got))
    soft = ask("弱", hit(7), weak=True, risk=["對外送出"])
    got = go([ask("弱二", hit(8), weak=True), soft], [dec(grp(1), ("a.kt", 7)), dec(grp(2), ("a.kt", 8), said="as_is")])[0]
    check("列決定 S11 規格有提的存活併到沒答的決定 → 不再算弱、風險留著;只併到答過的照舊", [(a["question"], a["weak"], a["risk"]) for a in got] == [("弱", False, ["對外送出"]), ("弱二", True, [])], str(got))
    val = dec(_sd_one(val=_sd_hard(1, "※")))
    got = go([q2, q1, ask("問五", hit(50))], [dec(grp(3)), dec(grp(2), ("a.kt", 9)), dec(grp(1), ("a.kt", 50)), val, dec(grp(4), ("a.kt", 4), said="as_is")])[0]
    check("直接列 S9 先後:決定照清單順序(併到存活的也算)、其他存活、寫死的值、答過照這樣的", heads(got) == ["d-00000003", "d-00000002", "問五", "問一", "v-1", "問二"], str(heads(got)))
    check("列決定 S11 只有寫死的值的一題:問句不重複印題號", got[4]["question"] == "v-1 「※」 — 預期值表第 9 行,條款 S1" and got[4]["where"] == "", got[4]["question"])
    got = go([ask("甲", hit(1), risk=["金流"]), ask("乙", hit(2), hit(6))], [dec(grp(2), ("a.kt", 2), said="as_is"), dec(grp(9)), dec(grp(1), ("a.kt", 1))])[0]
    check("直接列 S9 存活的風險與處數不把它推到前面的決定之前", heads(got) == ["d-00000009", "甲", "乙"], str(heads(got)))
    twice = _sd_one(_sd_kept(1, "情1"), _sd_kept(2, "情2"), _sd_kept(3, "情3", at=""))
    check("列決定 S11 位置不重複", go([], [dec(twice)])[0][0]["where"] == "S1、沒給位置")

    row, why, locs = (lambda x: m._choice_human_row(*x, "      ")), m._choice_ask_why, m._choice_ask_locs
    check("列決定 S11 沒有要問的 → 那一段不印", m._choice_human_asks([]) == [])
    plain = [ask(f"問{i}", hit(i)) for i in range(1, 8)]
    plain[1]["more"], plain[1]["state"], plain[6]["where"], plain[5]["state"] = ["細一", "細二"], "人已經回答過", "條款 S1", "人已經回答過"
    open_ = "還沒有人確認"
    want = [f"  要問人的決定 7 題,涵蓋 7 個存活(都是 AI 自己選的,{open_};一次先問前 5 題;一般專案沒人回答就停下來等(只停受影響的部分,判不出就當作受影響),標記不等於可以動工):"]
    for i in range(1, 6):
        want += [f"    第 {i} 題({'人已經回答過' if i == 2 else open_}):問{i}", f"      為什麼排這裡:{why(plain[i - 1])}", *(["      細一", "      細二"] if i == 2 else []), row(plain[i - 1]["rows"][0])]
    want += [f"  其餘 2 題:AI 的決定,{open_}(不是已處理;這批答完再問下一批;會影響程式的都答完,才寫受影響的部分;推送閘照它的回報上限擋):", f"    第 6 題(人已經回答過):問6 — {locs(plain[5])}", f"    第 7 題({open_}):問7 — {locs(plain[6])}、條款 S1"]
    check("列決定 S11 要問人的決定:前五題全印、其餘一題一行", m._choice_human_asks(plain) == want, "\n".join(m._choice_human_asks(plain)))
    bare = {**ask("只有決定"), "where": "條款 S1"}
    check("列決定 S11 沒有存活時標題照講;剛好五題就沒有其餘", m._choice_human_asks([bare])[0] == f"  要問人的決定 1 題,沒有存活(都是 AI 自己選的,{open_};一次先問前 5 題;一般專案沒人回答就停下來等(只停受影響的部分,判不出就當作受影響),標記不等於可以動工):" and len([x for x in m._choice_human_asks([bare] * 5) if "其餘" in x]) == 0 and m._choice_human_asks([bare] * 6)[-1] == f"    第 6 題({open_}):只有決定 — 條款 S1")

    def lines(rows, merge=None, **sp):
        got = {"asks": [], "clauses": {}, "body": [], "equiv": [], "undecided": [], "unread": [], "unjudged": [], **sp}
        with _sd_swap(m, _choice_human_split=lambda _r: got, _choice_human_clauses=lambda c, *_a: [f"條款 {len(c)}"] if c else []):
            return m._choice_human_lines(rows, None, None, merge)
    a, b, c = hit(1), hit(2), hit(3)
    none = lambda asks: (asks, [])
    check("列決定 S11 沒有存活:併題那邊也沒有就整段不印;有題目或有前面那幾行就印,不對帳", [lines([]), lines([], none), lines([], lambda _a: ([], ["  前"])), lines([], lambda _a: ([bare], []))[:1], len(lines([], lambda _a: ([bare], [])))] == [[], [], ["要人處理的(0 個存活):", "  前"], ["要人處理的(0 個存活):"], 1 + len(m._choice_human_asks([bare]))])
    got = lines([a, b, c], lambda asks: ([*asks, bare], ["  前"]), asks=[ask("問", a)], clauses={("P", "S1"): [b]}, unjudged=[c])
    check("列決定 S11 有存活:前面那幾行、題目、條款、其他類、對帳一次印齊;決定算項數、不算存活", got == ["要人處理的(3 個存活):", "  前", *m._choice_human_asks([ask("問", a), bare]), "條款 1", f"  還沒判讀 1 個:{m._choice_locs([c[0]])}", "  對帳:存活 3 個 = 3(要問人 1、照條款 1、還沒判讀 1);要人處理 4 項"], "\n".join(got))
    check("列決定 S11 對帳:一個漏掉、一個算兩次而總數剛好一樣 → 照講漏掉哪個", lines([a, b], unjudged=[a, a])[-1].endswith(f"⚠ 對不起來,漏掉:{m._choice_locs([b[0]])}"))
    check("列決定 S11 對帳:漏掉的講位置、算兩次的也講", [lines([a, b], unjudged=[a])[-1], lines([a], unjudged=[a, a])[-1]] == [f"  對帳:存活 2 個 = 1(還沒判讀 1);要人處理 1 項 ⚠ 對不起來,漏掉:{m._choice_locs([b[0]])}", "  對帳:存活 1 個 = 2(還沒判讀 2);要人處理 2 項 ⚠ 對不起來,漏掉:有存活被算了兩次"], str([lines([a, b], unjudged=[a])[-1], lines([a], unjudged=[a, a])[-1]]))

    asked = []

    def stale(doc, sha="s", tip=None, base="主", deadline=None, files=True):
        asked.clear()
        ch = {"files": {"a.kt": 1}, "skipped": [], "sha": sha} if files else None
        with _sd_swap(m, _sd_plan_sha=lambda _r: sha, _lens_default_base=lambda rr, tip=None, deadline=None: f"起點@{tip}", _sd_changes=lambda rr, b, v, dl, t=None: (asked.append((b, t, dl)), ch)[1]):
            return m._sd_stale("rr", {"base": base}, doc, "docs/v/", deadline or m._so_deadline(), tip)
    aft = {"kind": "after", "base": "舊起點", "sha": "s"}
    check("列決定 S15 動工前那份看條款改過沒有", [stale({"kind": "before", "sha": x}) for x in ("s", "x")] == [(None, ""), (None, "這份是照舊版列的:列完之後條款或預期值表改過")] and asked == [])
    check("列決定 S15 寫完後那份看程式改過沒有;沒改過才交出改動", [stale(aft), stale({**aft, "sha": "x"}), stale(aft, files=False)] == [({"a.kt": 1}, ""), (None, "這份是照舊版列的:列完之後程式又改過"), (None, "git 讀不到這次的程式改動,查不出這份清單是不是照舊版列的")])
    start = lambda *a, **kw: (stale(*a, **kw), asked[0][:2] if asked else None)[1]
    check("列決定 S15 起點:出材料時指定過就用那個;比某個提交從它算;不然用報告的", [start({**aft, "explicit": True}, tip="T"), start(aft, tip="T"), start(aft), start(aft, base=None)] == [("舊起點", "T"), ("起點@T", "T"), ("主", None), None])
    soon, gone = m._so_deadline(), m._so_deadline() - 10_000
    fresh = [(stale(aft, deadline=dl), asked[0][2])[1] for dl in (soon, gone)]
    check("列決定 S15 時間還有就用剩下的;用完了另給一份,不當成讀不到", fresh[0] == soon and fresh[1] > gone + 9_000, str(fresh))

    def part(lst, n=1, again="", read=("字", None)):
        o, e = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e), _sd_swap(m, _choice_layer_read_part=lambda wd, lid, k: read if (str(wd), lid, k) == ("w", "L", 1) else (None, "沒有")):
            rc = m._choice_layer_print_part(lst, PurePosixPath("w"), "L", n, "清單不在", again)
        return rc, o.getvalue(), e.getvalue().strip()
    got = [part({"parts": [1, 2]}), part(None), part({"parts": [1, 2]}, 9, ";再跑")]
    check("列決定 S4 取第幾份:有就原樣印、清單不在與沒有那一份都擋下講原因", got[0] == (0, "字", "") and [x[:2] for x in got[1:]] == [(2, "")] * 2 and "清單不在" in got[1][2] and "第 9 份:沒有(共 2 份);再跑" in got[2][2], str(got))


def t_spec_decisions_units_io():
    """[列決定 S1、S4、S11、S13、直接列 S2、S3、S4、S5] 不開 git:出材料、收答案、推送提醒、併進選擇點那四支的每一條路。預期值照計劃〈範圍〉與〈預期值表〉手寫。
    翻紅釘:拿掉任何一道判斷、少印一句 → 對應那條紅。"""
    import contextlib
    import io
    import json as _j
    import shutil
    import tempfile
    from types import SimpleNamespace as NS
    m = _load_lumos_inproc()
    d = Path(_os_mod.path.realpath(tempfile.mkdtemp()))
    rel, quote = "Projects/P_計劃.md", {"id": "Q1", "text": "配料", "who": "甲", "day": "2026-12-01", "answer": None, "agree": [{"id": "P1", "text": "提案", "n": 1}], "line": 3}
    env = NS(vault=d / "docs/x-knowledge", notes={rel: {}})

    def call(fn, *a, **swap):
        o, e = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e), _sd_swap(m, _vault_repo_root=lambda _e: str(d), **swap):
            got = fn(*a)
        return got, o.getvalue(), e.getvalue()
    try:
        (env.vault / "Projects").mkdir(parents=True)
        (env.vault / rel).write_text(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL), encoding="utf-8")
        rep = _sd_rep(quotes=[quote], claims={"S1": {"body": "印配料"}}, base="B")
        mat = lambda kind="before", rep=rep, explicit=False, **kw: call(m._sd_material, env, rel, rep, kind, explicit, **kw)
        work = d / ".lumos/note-audit/spec-decisions"
        check("列決定 S3 沒有原話、動工前沒有條款、出不了本文、工作目錄拿不到、讀不回來 → 擋下講原因", [(x[0], x[1], k in x[2]) for k, x in (("需求原話", mat(rep={**rep, "quotes": []})), ("還沒有條款", mat(rep={**rep, "claims": {}})), ("出不了", mat("after", _sd_after_bodies=lambda *a: (None, [], {}, "出不了"))),
              ("拿不到", mat(_choice_layer_work=lambda *a: (None, "拿不到"))), ("讀回失敗(壞)", mat(_choice_layer_read_part=lambda *a: (None, "壞"))))] == [(2, "", True)] * 5)
        rc, out, err = mat()
        lid = err.split("清單 ", 1)[1][:12]
        saved = _j.loads((work / f"{lid}.json").read_text(encoding="utf-8"))
        me = "lumos spec-origin 'P_計劃'"
        check("列決定 S1 動工前一份:講編號、份數、怎麼收;沒有第二份就不提", rc == 0 and err.splitlines() == [f"spec-origin:清單 {lid}(動工前),材料 1 份;這是第 1 份。每份派一個全新、沒參與的代理,只給它材料;答案存成 JSON(放 repo 外面,不然會算進這次的改動)後 {me} --record <結果.json> --list {lid}"], err)
        check("列決定 S1 一份的不講第幾份,結尾恰好一個換行;印的就是存的那份", "份,共" not in out and out.endswith("(沒有)\n") and out == (work / f"{lid}-1.md").read_text(encoding="utf-8"), out[-200:])
        check("列決定 S1 記下的那份", {k: x for k, x in saved.items() if k != "made"} == {"v": 1, "id": lid, "plan": rel, "kind": "before", "base": "B", "explicit": False, "sha": m._sd_plan_sha(rep), "parts": [{"n": 1, "sha": m._choice_sha(out, 32)}], "known": [], "files": {"": "##條款-[S1]印配料##預期值表(沒有)"}}, str(saved))
        rc, out, err = mat("after", explicit=True, rep={**rep, "claims": {}, "quotes": [{**quote, "answer": {"item": x, "as_is": True, "values": []}} for x in ("v-2", "v-1")]}, _sd_after_bodies=lambda *a: ({"sha": "指紋"}, ["本文一", "本文二"], {"a.kt": "x"}, None))
        lid = err.split("清單 ", 1)[1][:12]
        saved = _j.loads((work / f"{lid}.json").read_text(encoding="utf-8"))
        check("列決定 S4 兩份:各標第幾份,講其他份怎麼拿", rc == 0 and "(這是第 1 份,共 2 份;只看這一份附的檔;回的物件最外層多給 \"part\": 1)\n\n本文一\n" in out and "(這是第 2 份,共 2 份;只看這一份附的檔;回的物件最外層多給 \"part\": 2)\n\n本文二\n" in (work / f"{lid}-2.md").read_text(encoding="utf-8") and f"材料 2 份;這是第 1 份。其他份:{me} --part <n> --list {lid}。每份派" in err, err)
        check("直接列 S2 每一份最後都附問過的題", all("\n## 已經問過的題\n" in (work / f"{lid}-{n}.md").read_text(encoding="utf-8").split(f"本文{z}\n", 1)[1] for n, z in ((1, "一"), (2, "二"))))
        check("列決定 S2 寫完後那份記改動的指紋、起點是不是指定的、已知題號", (saved["sha"], saved["explicit"], saved["known"], saved["files"], [x["n"] for x in saved["parts"]]) == ("指紋", True, ["v-1", "v-2"], {"a.kt": "x"}, [1, 2]), str(saved))
        old = work / "old.md"
        old.write_text("x", encoding="utf-8")
        _os_mod.utime(old, (1, 1))
        mat()
        check("列決定 S1 出材料時清掉過期的", not old.exists())

        doc = lambda: _j.loads((d / "governance/spec-decisions/P_計劃.before.json").read_text(encoding="utf-8"))

        def rec(items, lid="L1", made=100, why=None, parts=1, e=env, **kw):
            lst = {"kind": "before", "made": made, "base": "B", "sha": "s", "plan": rel, "parts": [1] * parts, "known": ["d-9"], "files": {"": "帶標記"}}
            return call(m._sd_record, e, rel, "a.json", lid, **{"_sd_handed_in": lambda *a: (None, None, None, why) if why else (lst, items, None, None), **kw})
        sits = lambda: [(x["n"], x["situation"]) for x in doc()["rows"]]
        look = f"    看先問哪幾題:{me}"
        old.write_text("x", encoding="utf-8")
        _os_mod.utime(old, (1, 1))
        got = rec([_sd_row("甲"), [], _sd_row(now="")])
        check("直接列 S4 整份不收 → 回 2、不留檔、講哪幾筆;過期的材料照清", [x[:2] for x in (rec([], why="整份不收"), got)] == [(2, "")] * 2 and "原本的清單沒有動),改好再交同一個指令:第 2 筆 不是一個物件;第 3 筆 now 要寫" in got[2] and "另有" not in got[2] and not (d / "governance").exists() and not old.exists(), str(got))
        many = [rec([[]] * n)[2] for n in (10, 11)]
        check("直接列 S4 十筆都列、十一筆才講還有幾筆", "第 10 筆" in many[0] and "另有" not in many[0] and "第 11 筆" not in many[1] and "另有 1 筆" in many[1], str(many))
        got = rec([_sd_row("乙", quote="帶 標記"), _sd_row("甲", same="d-9")])
        check("直接列 S3 全收 → 回 0、講存在哪", got == (0, f"✓ 收下 2 筆;存在 governance/spec-decisions/P_計劃.before.json(跟功能一起提交)\n{look}\n", ""), str(got))
        check("直接列 S3 存下來的那份", {k: x for k, x in doc().items() if k != "rows"} == {"v": 2, "plan": rel, "kind": "before", "list": "L1", "made": 100, "base": "B", "explicit": False, "sha": "s", "parts": 1, "scans": [None]} and sits() == [(1, "乙"), (2, "甲")] and [(x["found"], x["same_as"]) for x in doc()["rows"]] == [(True, None), (False, "d-9")], str(doc()))
        rec([_sd_row("丙")])
        check("直接列 S5 材料只有一份:同一個編號再交 → 整份換掉", sits() == [(1, "丙")])
        rec([_sd_row("二之一"), _sd_row("二之二")], "L2", 100, parts=2)
        check("直接列 S5 換了編號 → 整份換掉;同一刻出的也收", sits() == [(1, "二之一"), (2, "二之二")] and doc()["list"] == "L2")
        rec([_sd_row("一之一"), _sd_row("二之二", alt="改別的")], "L2", 100, parts=2)
        check("直接列 S5 材料分好幾份:接在後面,同一題只留後交的那筆", sits() == [(1, "二之一"), (2, "二之二"), (1, "一之一")] and doc()["rows"][1]["alt"] == "改別的", str(sits()))
        check("列決定 S16 較早的材料不收,檔不動", (lambda x: (x[0], "還早出" in x[2], doc()["list"]))(rec([_sd_row()], "L0", 99)) == (2, True, "L2"))
        got = rec([], "L3", 101)
        check("列決定 S5 空清單 → 回 0、請人看一眼", got[0] == 0 and got[1].splitlines()[1:] == ["    交來的是空清單:一個沒講定的決定都沒有很少見,請人看一眼材料再決定要不要重派", look] and sits() == [], str(got))
        (d / "governance/spec-decisions/P_計劃.before.json").write_text("壞", encoding="utf-8")
        got = rec([_sd_row("丁")], "L3", 101)
        check("列決定 S16 原本那份壞掉 → 講一句、整份換掉", got[0] == 0 and "讀不懂" in got[2] and got[2].rstrip().endswith(";這次整份換掉") and sits() == [(1, "丁")], str(got))
        check("列決定 S16 ★對照★ 好的就不講", rec([_sd_row("丁")], "L3", 101)[2] == "")
        got = rec([_sd_row()], "L3", 101, _note_audit_write_verdict=lambda *a, **k: (0, "滿了"))
        check("列決定 S5 寫不進去 → 擋下講原因", got[0] == 2 and "清單寫不進去:滿了" in got[2], str(got))

        told = []

        def push(touched=("a.kt",), doc=({"kind": "after", "rows": []}, None), stale="", plans=(rel,), live=True, rng="main..T", early=None, **kw):
            told.clear()
            return call(m._sd_push_remind, env, str(d), "docs/x-knowledge", list(touched), list(plans), rng, **{"_spec_gate_touched_plans": lambda *a: "碰到的", "_plan_live": lambda p, _n, mine: live and mine == "碰到的", "_sd_load": lambda _rr, _p, k: doc if k == "after" else (early, None), "_lens_full_sha": lambda _rr, x: f"完整{x}",
                        "_sd_stale": lambda rr, r, dd, v, dl, tip: (told.append((r, v, tip)), (None, stale))[1], **kw})[1]
        head = "[spec-gate 推送前] 沒講定的決定: "
        miss = f"{head}P_計劃 寫完程式後還沒列過;要列就在代碼審之前做(列了會動到要審的檔):lumos spec-origin 'P_計劃' --decisions after(只提示不擋)\n"
        check("列決定 S13 推送前:沒列過就提示", push(doc=(None, None)) == miss and push(touched=["b.gradle"], doc=(None, None)) == miss, push(doc=(None, None)))
        check("列決定 S13 推送前:只動文件、圖譜、卷證,或計劃不在進行中 → 不印", [push(touched=x, doc=(None, None)) for x in (["a.md"], ["docs/x-knowledge/a.kt"], ["governance/a.kt"], [])] + [push(doc=(None, None), live=False)] == [""] * 5)
        check("列決定 S13 推送前:列過、沒改過不印;照舊版的講一句;比的是被推的那個提交", push() == "" and push(stale="照舊版") == f"{head}P_計劃 照舊版(只是提醒,不用重列)\n" and told == [({"base": None}, "docs/x-knowledge/", "完整T")] and (push(rng="main.."), told[0][2])[1] == "完整HEAD", str(told))
        early = {"kind": "before", "rows": [_sd_kept(1, "早"), _sd_kept(2, "晚")]}
        check("選項代號 S5 推送前:動工前問過、寫完後沒再列出 → 一行帶題數與指令;再列出的不算", (push(early=early), push(early=early, doc=({"kind": "after", "rows": [_sd_kept(7, "新", same_as="d-00000001")]}, None)), push(early=early, doc=({"kind": "after", "rows": [_sd_kept(7, "新", same_as="d-00000001"), _sd_kept(8, "新", same_as="d-00000002")]}, None)))
              == (*(f"{head}P_計劃 動工前問過 {n} 題,寫完後沒再列出,還沒有人確認(一般專案沒人回答就停下來等(只停受影響的部分,判不出就當作受影響),標記不等於可以動工):lumos spec-origin 'P_計劃'(只提示不擋)\n" for n in (2, 1)), ""), push(early=early))
        other = "Projects/A_計劃.md"
        (env.vault / other).write_text(_so_plan_text(clauses=_SD_CL), encoding="utf-8")
        check("列決定 S13 推送前:沒有原話的計劃跳過,後面的照印", push(doc=(None, None), plans=(rel, other)) == miss)
        (env.vault / other).write_text(_so_plan_text(quotes=_SO_Q), encoding="utf-8")
        check("列決定 S13 推送前:好幾份計劃照名字排、各一行", [x.split()[3] for x in push(doc=(None, None), plans=(rel, other)).splitlines()] == ["A_計劃", "P_計劃"], push(doc=(None, None), plans=(rel, other)))

        def boom(*_a):
            raise ValueError("壞了")
        check("列決定 S13 推送前:算不出來只印一行", push(_sd_load=boom) == f"{head}算不出來(ValueError: 壞了);不影響推送前的結論\n", push(_sd_load=boom))

        at = lambda i, sit, f, q, **kw: _sd_one(_sd_kept(i, sit, at=f, quote=q, **kw))
        v = {"unconfirmed": [], "stale": "", "files": {"a.kt": {"new": [(7, "let x = 1"), (8, "end()")]}}, "against": [at(2, "乙", "b.kt", "let x = 1")], "ask": [at(1, "甲", "a.kt", "let x = 1")], "rest": [at(3, "丙", "a.kt", ""), at(5, "戊", "a.kt", "end()", found=False), _sd_one(val=_sd_hard(1, "※"))], "dropped": [at(4, "丁", "a.kt", "end()")]}

        def points(v=v, e=env, view=None, docs=({"after": 1}, []), **kw):
            return call(m._sd_points, e, str(d), "R", "T", view if view is not None else {"guard": {"live": [rel]}}, **{"_sd_docs": lambda *a: docs, "_so_report": lambda e_, r_, t_, tip=None: {"decisions": v, "tip": tip}, **kw})[0]
        got, notes = points()
        check("列決定 S11 併進選擇點:說不要的、沒答的、答過的都交出去,帶決定落在哪幾行", [(x["plan"], x["said"], x["g"]["id"][-1], x["cover"], x["rep"]["tip"]) for x in got] == [(rel, "other", "2", set(), "T"), (rel, None, "1", {("a.kt", 7)}, "T"), (rel, None, "3", set(), "T"), (rel, None, "5", set(), "T"), (rel, None, "1", set(), "T"), (rel, "as_is", "4", {("a.kt", 8)}, "T")] and notes == [], f"{got}\n{notes}")
        check("選項代號 S5 併進選擇點那一份:沒答的題只多一行,不排進題目", (lambda x: (len(x[0]), x[1]))(points({**v, "unconfirmed": [1, 2]})) == (6, ["⚠ P_計劃 動工前問過 2 題,寫完後沒再列出,還沒有人確認(一般專案沒人回答就停下來等(只停受影響的部分,判不出就當作受影響),標記不等於可以動工):lumos spec-origin 'P_計劃'"]))
        got, notes = points({**v, "stale": "照舊版", "files": None}, docs=({"after": 1}, ["壞一份"]))
        check("列決定 S11 照舊版的:講一句、都不帶行", [x["cover"] for x in got] == [set()] * 6 and notes == ["⚠ 壞一份", "⚠ P_計劃 沒講定的決定:照舊版;不拿它跟存活併題"], str(notes))
        check("列決定 S11 沒收過清單、計劃不在圖譜裡、沒有碰到的計劃 → 空的", [points(docs=({}, [])), points(e=NS(vault=env.vault, notes={})), points(view={"guard": None}, _choice_manual_langs=lambda _r: [], _choice_guard=lambda *a, **k: (None, "x"))] == [([], [])] * 3)
        guard = []
        got, _n = points(view={}, _choice_manual_langs=lambda _r: ["kt"], _choice_guard=lambda rr, rng, sha, langs=None: (guard.append((str(rr), rng, sha, langs)), ({"live": [rel]}, None))[1])
        check("列決定 S11 還沒算過守著哪些計劃就自己算", len(got) == 6 and guard == [(str(d), "R", "T", ["kt"])], str(guard))
        lazy = []
        got, _n = points(e=None, find_vault=lambda p: (lazy.append(str(p)), env.vault)[1], Env=lambda v_: (lazy.append(v_), env)[1])
        check("列決定 S11 沒先讀圖譜就自己讀", len(got) == 6 and lazy == [str(d), env.vault], str(lazy))
        check("列決定 S11 算不出來 → 講一句,選擇點原本那份照印", points(_sd_docs=boom) == ([], ["⚠ 沒講定的決定這次併不進來(ValueError: 壞了)"]), str(points(_sd_docs=boom)))
        with contextlib.redirect_stdout(io.StringIO()), _sd_swap(m, _vault_repo_root=lambda _e: str(d / "docs")):
            check("列決定 S11 圖譜不是這個 repo 的 → 不併", m._sd_points(env, str(d), "R", "T", {"guard": {"live": [rel]}}) == ([], []))
        shutil.rmtree(d / "governance")
        check("列決定 S11 這個 repo 沒收過任何清單 → 連圖譜都不讀", points(e=None, find_vault=boom) == ([], []))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_decisions_push_unchanged():
    """[列決定 S11] 收過清單的計劃,推送前選擇點那一段跟沒有清單時一字不差。判準來源:計劃預期值表 S11 第二列。
    翻紅釘:推送閘也叫合併那一層 → 紅。"""
    import shutil
    roots = []
    try:
        root, fake, v = _sd_cp_repo()
        roots += [root, fake]
        _ckp_commit(root, [])
        pick = lambda r: "\n".join(ln for ln in r.stdout.splitlines() if "沒講定的決定" not in ln)
        a = _ckp_push(root, fake)
        src = (Path(root) / _CHOICE_MAIN).read_text(encoding="utf-8").splitlines()
        r = _sd_cp_list(root, fake, v, [_sd_row("第二個欄位是空的", file=_CHOICE_MAIN, quote=src[5].strip())])
        b = _ckp_push(root, fake)
        check("列決定 S11 推送前那一段一字不差、離開碼相同", r.returncode == 0 and a.returncode == b.returncode == 1 and pick(a) == pick(b) and "存活·第1層" in pick(a), f"{r.stderr}\n{a.stdout[-1500:]}\n----\n{b.stdout[-1500:]}")
        shutil.rmtree(Path(root) / "governance" / "spec-decisions", ignore_errors=True)
    finally:
        _ck_cleanup(*roots)
