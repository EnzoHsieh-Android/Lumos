# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_103_situation_rule:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 選擇點存活寫回成子條款(Projects/選擇點存活寫回成子條款_計劃)──
_SUB_HEAD = "---\ntype: project\n---\n# 計劃\n\n## 驗收條款\n\n"
_SUB_C = "當使用者連續輸入,搜尋結果 應 只顯示最後一次查詢的結果"


def _sub_cl(i, pre="- ", tail=""):
    return f"{pre}[S{i}] 當使用者給第 {i} 種輸入,系統 應 顯示第 {i} 種結果 [test:t{i}]{tail}"


def t_clause_parents_structure():
    """[子條款 S1] 條款的上層只看清單結構:縮到上層內容欄才算、空行不打斷、頂格散文打斷、懶續行不打斷;清單項的內容欄。
    判準來源:計劃預期值表 S1 列(〈用詞〉條款的上層、懶續行、清單項與內容欄;CommonMark 清單項與段落續行文字)。
    翻紅釘:只比縮排大小不看內容欄 → 「1. 配縮 2 格」與「縮 1 格」兩案紅;懶續行當成打斷 → 續行案紅;空行打斷 → 空行案紅。"""
    m = _load_lumos_inproc()

    def par(*lines):
        return m._clause_parents(_SUB_HEAD + "\n".join(lines) + "\n")
    check("S1 縮到內容欄的是子條款;頂格、隔著頂格散文的都沒有上層",
          par(_sub_cl(1), _sub_cl(2, "  - "), _sub_cl(3), "一行頂格散文", _sub_cl(5, "  - ")) == {"S2": "S1"})
    check("S1 中間隔空行仍算上層", par(_sub_cl(1), "", _sub_cl(2, "  - ")) == {"S2": "S1"})
    check("S1 父條款 `1. ` 開頭、子項縮 3 格 → 算上層", par(_sub_cl(1, "1. "), _sub_cl(2, "   - ")) == {"S2": "S1"})
    check("S1 父條款 `1. ` 開頭、子項縮 2 格 → 不算", par(_sub_cl(1, "1. "), _sub_cl(2, "  - ")) == {})
    check("S1 子項只縮 1 格 → 不算", par(_sub_cl(1), _sub_cl(2, " - ")) == {})
    check("S1 S1、S2(縮 2)、空行、縮 2 的散文、S3(縮 4)→ S3 的上層是 S1(散文縮不到 S2 的內容欄,把 S2 關掉)",
          par(_sub_cl(1), _sub_cl(2, "  - "), "", "  散文", _sub_cl(3, "    - ")) == {"S2": "S1", "S3": "S1"})
    check("S1 同上但散文緊接 S2(沒有空行)→ 它是 S2 的懶續行,S3 的上層是 S2",
          par(_sub_cl(1), _sub_cl(2, "  - "), "  散文", _sub_cl(3, "    - ")) == {"S2": "S1", "S3": "S2"})
    check("S1 `1. ` 的 S1 緊接只縮 2 格的續行、再接縮 3 格的 S2 → 上層仍是 S1(懶續行不打斷)",
          par(_sub_cl(1, "1. "), "  續行", _sub_cl(2, "   - ")) == {"S2": "S1"})
    got = [m._list_item_col(x) for x in ("- x", "10. x", "  - x", "-   x", "| x", "　- x")]
    check("S1 _list_item_col 六個字串 → 2、4、4、4、None、4", got == [2, 4, 4, 4, None, 4], str(got))
    got = [m._list_item_col(x) for x in ("* * *", "- - -", "  * * * *", "* * x", "- -")]
    check("S1 分隔線(* * *、- - -)不是清單項;「* * x」「- -」仍是(代碼審 r1 架構對齊 F2;CommonMark 4.1 分隔線優先於清單項)", got == [None, None, None, 2, 2], str(got))
    check("S1 父條款與子條款之間夾一行縮排的分隔線 → 不當成清單項,照縮排算(縮到內容欄,不打斷)",
          par(_sub_cl(1), "  * * *", _sub_cl(2, "  - ")) == {"S2": "S1"})
    check("S1 S1、S2(縮 2)、緊接縮 2 的分隔線、S3(縮 4)→ 分隔線不是 S2 的懶續行,它縮不到 S2 的內容欄、把 S2 關掉,S3 的上層是 S1(代碼審 r2 正確性 F1)",
          par(_sub_cl(1), _sub_cl(2, "  - "), "  * * *", _sub_cl(3, "    - ")) == {"S2": "S1", "S3": "S1"})
    new, _cid, why = m._situation_rule_insert(_SUB_HEAD + "\n".join([_sub_cl(1), " * * *", _sub_cl(2)]) + "\n", _SUB_C, "tx", parent="S1")
    ls = (new or "").split("\n")
    check("S1 父條款後面緊接只縮 1 格的分隔線 → 它不算父條款的內容,子條款插在分隔線之前", new is not None
          and ls.index(f"  - [S3] {_SUB_C} [test:tx]") == ls.index(_sub_cl(1)) + 1 and ls.index(" * * *") == ls.index(_sub_cl(1)) + 2, f"{why}\n{new}")


def t_situation_rule_insert_sub_clause():
    """[子條款 S2、S3] _situation_rule_insert 帶 parent:插在父條款內容區塊尾之後、縮到內容欄、編號照舊最大號加一、抄父條款的範圍回指、既有條款的上層不變;
    不帶 parent 輸出不變;父條款不合格時各自的原因。判準來源:計劃預期值表 S2、S3 列(〈範圍〉2 含拒絕原因的先後;設計審 r2 邊界席 F1 的重現輸入)。
    翻紅釘:內容區塊遇空行就停 → 第一案插在 S5 之前、S5 改掛而紅;懶續行不算區塊 → 續行案紅;拒絕順序先判上層 → tab 案回錯原因而紅。"""
    m = _load_lumos_inproc()

    def ins(body, parent):
        return m._situation_rule_insert(_SUB_HEAD + body, _SUB_C, "tx", parent=parent)
    body = "\n".join([_sub_cl(1, tail=" [scope:3,1]"), "  續行", _sub_cl(2, "  - "), "", _sub_cl(5, "    - "), _sub_cl(3)]) + "\n"
    new, cid, why = ins(body, "S1")
    want = f"  - [S6] {_SUB_C} [test:tx] [scope:1,3]"
    ls = (new or "").split("\n")
    check("S2 插在縮 4 格的 S5 之後、S3 之前,縮 2 格、編號 S6、抄範圍回指(由小到大)", cid == "S6" and want in ls
          and ls.index(want) == ls.index(_sub_cl(5, "    - ")) + 1 and ls.index(want) + 1 == ls.index(_sub_cl(3)), f"{why}\n{new}")
    check("S2 既有條款的上層跟插入前相同、新條款的上層是 S1", new is not None
          and m._clause_parents(new) == {**m._clause_parents(_SUB_HEAD + body), "S6": "S1"}, str(new and m._clause_parents(new)))
    real = m._clause_parents

    def lie(change):
        """插入後那一次結構計算(全文已含新條款)換成 change(真結果);插入前那一次照真的。"""
        def fake(text, rows=None):
            got = real(text, rows)
            return change(dict(got)) if _SUB_C in text else got
        m._clause_parents = fake
        try:
            return ins(body, "S1")
        finally:
            m._clause_parents = real
    new, cid, why = lie(lambda d: {k: v for k, v in d.items() if k != "S6"})
    check("S2 插完自驗:插入後算出新條款的上層不是指定的父條款 → 不寫、原因含「上層不是 S1」(代碼審 r1 測試席 F3)", new is None and "上層不是 S1" in str(why), f"{cid} {why}")
    new, cid, why = lie(lambda d: {**d, "S2": "S3"})
    check("S2 插完自驗:插入後既有條款 S2 的上層變了 → 不寫、原因含「改到既有條款 S2」", new is None and "改到既有條款 S2" in str(why), f"{cid} {why}")
    real_rows = m._clause_rows_noindex

    def fake_rows(text):
        """插入後那一次讀條款列(全文已含新條款)把既有的 S3 改成綁到別支測試;其餘照真的。"""
        got = real_rows(text)
        return [{**r, "refs": ["別支"]} if r["id"] == "S3" and _SUB_C in text else r for r in got]
    m._clause_rows_noindex = fake_rows
    try:
        new, cid, why = ins(body, "S1")
    finally:
        m._clause_rows_noindex = real_rows
    check("S2 插完自驗:插入後既有條款 S3 綁的測試變了 → 不寫、原因含「改到既有條款 S3」(代碼審 r2 測試席 F1)", new is None and "改到既有條款 S3" in str(why), f"{cid} {why}")
    new, cid, why = ins(_sub_cl(1, "1. ") + "\n", "S1")
    check("S2 父條款 `1. ` 開頭 → 新行縮 3 格", new is not None and f"   - [S2] {_SUB_C} [test:tx]" in new.split("\n"), f"{why}\n{new}")
    new, cid, why = ins("\n".join([_sub_cl(1, "1. "), "  續行", _sub_cl(2, "2. ")]) + "\n", "S1")
    ls = (new or "").split("\n")
    check("S2 父條款緊接只縮 2 格的續行 → 新行插在續行之後、下一條之前", new is not None and f"   - [S3] {_SUB_C} [test:tx]" in ls
          and ls.index(f"   - [S3] {_SUB_C} [test:tx]") == ls.index("  續行") + 1, f"{why}\n{new}")
    new, cid, why = ins("- 小標\n" + _sub_cl(1, "  - ") + "\n", "S1")
    check("S2 父條款本身縮 2 格(在不是條款的清單項底下)→ 新行縮 4 格", new is not None and f"    - [S2] {_SUB_C} [test:tx]" in new.split("\n"), f"{why}\n{new}")
    new, cid, why = m._situation_rule_insert(_SUB_HEAD + _sub_cl(1), _SUB_C, "tx", parent="S1")
    check("S2 父條款是檔案最後一行、沒有結尾換行 → 插得進去、結尾照舊沒有換行", new is not None and new.endswith(f"  - [S2] {_SUB_C} [test:tx]"), f"{why}\n{new!r}")
    flat = _SUB_HEAD + _sub_cl(1) + "\n  續行\n\n## 回退\n\n- 還原\n"
    a = m._situation_rule_insert(flat, _SUB_C, "tx")
    b = m._situation_rule_insert(flat, _SUB_C, "tx", parent=None)
    check("S2 不帶 parent → 跟改動前相同:新行頂格、在節內最後一條的續行之後", a == b and a[0] is not None
          and a[0] == flat.replace("  續行\n", f"  續行\n- [S2] {_SUB_C} [test:tx]\n"), str(a)[:400])
    fenced = "\n".join([_sub_cl(1), "  ```", "  code", "  ```"]) + "\n"
    new, cid, why = ins(fenced + _sub_cl(2, "  - ") + "\n" + _sub_cl(3) + "\n", "S1")
    check("S2 父條款底下是整段縮好的圍欄再接既有子條款 → 插在那條子條款之後、頂層 S3 之前", new is not None
          and new == _SUB_HEAD + fenced + _sub_cl(2, "  - ") + "\n" + f"  - [S4] {_SUB_C} [test:tx]\n" + _sub_cl(3) + "\n", f"{why}\n{new!r}")
    new, cid, why = ins(fenced, "S1")
    check("S2 父條款底下只有整段縮好、有收尾的圍欄 → 插在圍欄之後", new is not None and new == _SUB_HEAD + fenced + f"  - [S2] {_SUB_C} [test:tx]\n", f"{why}\n{new!r}")
    # S3:父條款不合格
    tbl = "| 條款 | 內容 |\n|---|---|\n| [S4] 當使用者給第 4 種輸入,系統 應 顯示第 4 種結果 [test:t4] | x |\n"
    cases = (("不存在的編號", _sub_cl(1) + "\n", "S9", "沒有 S9 這條可用的定義行"),
             ("重複定義的編號", _sub_cl(1) + "\n" + _sub_cl(1) + "\n", "S1", "可用的定義行"),
             ("〈驗收條款〉節以外的條款", _sub_cl(1) + "\n\n## 範圍\n\n" + _sub_cl(7) + "\n", "S7", "不在〈驗收條款〉節"),
             ("表格列裡的條款", _sub_cl(1) + "\n\n" + tbl, "S4", "不是清單項"),
             ("本身是子條款", _sub_cl(1) + "\n" + _sub_cl(2, "  - ") + "\n", "S2", "S1 底下:--parent S1"),
             ("緊接在頂層條款底下、用 tab 縮排", _sub_cl(1) + "\n" + _sub_cl(2, "\t- ") + "\n", "S2", "不是半形空白"),
             ("用全形空白縮排", "- 小標\n" + _sub_cl(1, "　- ") + "\n", "S1", "不是半形空白"),
             ("底下是沒有收尾的圍欄", _sub_cl(1) + "\n  ```\n  code\n", "S1", "圍欄"),
             ("底下是有收尾、裡面一行頂格的圍欄", _sub_cl(1) + "\n  ```\ncode\n  ```\n", "S1", "圍欄"))
    for label, body, parent, word in cases:
        got = ins(body, parent)
        check(f"S3 parent 指到{label} → 不插、原因含「{word}」", got[0] is None and got[1] is None and word in (got[2] or ""), str(got)[:300])


def _sub_sr(root, fake, *args, consent="好,照這條寫回", clause=_SUB_C, test="alphaCase"):
    """子程序跑 situation-rule(沒有終端;consent 給空字串就不帶)。"""
    a = ["--plan", "Projects/選擇_計劃", "--clause", clause, "--test", test, "--diff", "main..HEAD", *(["--consent", consent] if consent else [])]
    return subprocess.run([sys.executable, GRAPHCTL, "--vault", str(Path(root) / _KSP_V), "situation-rule", *args, *a], cwd=root,
                          capture_output=True, text=True, env=_ck_env(fake, floor="5"), stdin=subprocess.DEVNULL, timeout=300)


def _sub_state(root):
    """(計劃位元組, 治理帳位元組):比「都沒動」用。"""
    gl = Path(root) / "docs" / ".governance-log.jsonl"
    return (Path(root) / _KSP_V / "Projects" / "選擇_計劃.md").read_bytes(), (gl.read_bytes() if gl.is_file() else b"")


def _sub_plan(root):
    return (Path(root) / _KSP_V / "Projects" / "選擇_計劃.md").read_text(encoding="utf-8")


def _sub_last(root):
    evs = _ck_gov(root, gate="situation-rule")
    return evs[-1] if evs else {}


def _sub_clause_n(i):
    return f"當使用者第 {i} 次連續輸入,搜尋結果 應 只顯示最後一次查詢的結果"


def t_situation_rule_point_parent_flag():
    """[子條款 S4] situation-rule --point 帶 --parent S1 --gap spec-missing:寫成 S1 底下的子條款、事件帶父條款與缺口欄位、choice-kill 那筆指到新條款;
    --parent none 寫成最後一條頂層;旗標用錯地方或值不合 → 離開碼 2、計劃與帳不動;--parent 指到不存在的條款 → 殺傷力不跑;
    同一段條款文字與測試給第二行 → 重用既有條款、印「--parent 不適用」。判準來源:計劃預期值表 S4 列(〈範圍〉3、5、6、7)。
    翻紅釘:鎖內寫入不帶 parent → 第一案新行頂格而紅;值檢查放在殺傷力之後 → S9 案印了開跑而紅;重用時照記 gap → 第二案紅。"""
    roots = []
    try:
        root, fake = _ck_repo(2, {"alphaCase": {"kill": [1, 2]}})
        roots += [root, fake]
        before = _sub_state(root)
        bad = [("--point 與 --seg 加 --parent", ["--point", _ck_loc(1), "--seg", "x", "--parent", "S1"]),
               ("--seg 那條路帶 --gap", ["--seg", "abc", "--row", "D-1", "--file", _CHOICE_MAIN, "--old", "a", "--new", "b", "--gap", "spec-missing"]),
               ("只帶 --parent 不帶 --point", ["--parent", "S1"]),
               *[(f"--parent {v}", ["--point", _ck_loc(1), "--parent", v, "--gap", "spec-missing"]) for v in ("3", "s1", "S01", "NONE")],
               ("--gap yes", ["--point", _ck_loc(1), "--parent", "S1", "--gap", "yes"])]
        for label, args in bad:
            r = _sub_sr(root, fake, *args)
            check(f"S4 {label} → 離開碼 2、計劃與治理帳都不動", r.returncode == 2 and _sub_state(root) == before and "Traceback" not in r.stderr,
                  f"rc={r.returncode} {r.stderr[-300:]}")
        r = _sub_sr(root, fake, "--seg", "abc", "--row", "D-1", "--file", _CHOICE_MAIN, "--old", "a", "--new", "b", "--gap", "spec-missing")
        check("S4 旗標給錯路徑的訊息講「只給選擇點路徑(--point)用」", "只給選擇點路徑(--point)用" in r.stderr, r.stderr[-300:])
        r = _sub_sr(root, fake, "--point", _ck_loc(1), "--parent", "S9", "--gap", "spec-missing")
        check("S4 --parent S9(不存在)→ 離開碼 2、殺傷力沒有跑、計劃與帳不動", r.returncode == 2 and "殺傷力驗證開跑" not in r.stdout + r.stderr
              and "沒有 S9 這條可用的定義行" in r.stderr and _sub_state(root) == before, f"rc={r.returncode} {r.stdout[-200:]} {r.stderr[-300:]}")
        r = _sub_sr(root, fake, "--point", _ck_loc(1), "--parent", "S1", "--gap", "spec-missing")
        ls = _sub_plan(root).split("\n")
        want = f"  - [S3] {_SUB_C} [test:alphaCase]"
        check("S4 --parent S1 --gap spec-missing → 計劃多一條縮在 S1 底下的 S3(緊接在 S1 之後)", r.returncode == 0 and want in ls
              and ls.index(want) == next(i for i, x in enumerate(ls) if x.startswith("- [S1]")) + 1, f"rc={r.returncode} {r.stdout[-300:]} {r.stderr[-500:]}")
        e = _sub_last(root)
        check("S4 人裁事件帶 parent S1、parent_via flag、parent_listed null、gap spec-missing、gap_via flag、gap_layer null",
              (e.get("parent"), e.get("parent_via"), e.get("gap"), e.get("gap_via")) == ("S1", "flag", "spec-missing", "flag")
              and "parent_listed" in e and e["parent_listed"] is None and "gap_layer" in e and e["gap_layer"] is None and "gap_pending" not in e, str(e)[:600])
        ck = _ck_gov(root, kind="choice-kill")
        check("S4 另一筆 choice-kill killed 的條款是新條款的編號", len(ck) == 1 and ck[0].get("verdict") == "killed"
              and ck[0].get("clauses") == ["Projects/選擇_計劃#S3"], str(ck)[:400])
        check("S4 確認畫面印父條款與需求缺口", "S1 底下(子條款)" in r.stdout and "需求缺口 規格沒寫(人裁定)" in r.stdout, r.stdout[-600:])
        _ckcc_commit(root, msg="寫回")
        mid = _sub_state(root)
        r = _sub_sr(root, fake, "--point", _ck_loc(1), "--parent", "S1", "--gap", "spec-missing")
        check("S4 同一個指令再跑一次(子條款那行帶縮排)→ 冪等:rc 0、計劃與帳不動", r.returncode == 0 and _sub_state(root) == mid, f"rc={r.returncode} {r.stderr[-300:]}")
        r = _sub_sr(root, fake, "--point", _ck_loc(2), "--parent", "S2")
        e = _sub_last(root)
        check("S4 同一段條款文字與測試給第二行、帶 --parent S2 不帶 --gap → 重用既有條款、印「--parent 不適用」、計劃不變",
              r.returncode == 0 and "--parent 不適用" in r.stdout + r.stderr and _sub_state(root)[0] == mid[0], f"rc={r.returncode} {r.stdout[-300:]} {r.stderr[-400:]}")
        check("S4 重用的事件 parent_via existing、parent 是既有條款的頂層上層 S1、沒有 gap 欄", e.get("point") == _ck_loc(2) and e.get("parent_via") == "existing"
              and e.get("parent") == "S1" and not any(k in e for k in ("gap", "gap_via", "gap_layer", "gap_pending", "parent_listed")), str(e)[:600])
        r2, f2 = _ck_repo(2, {"alphaCase": {"kill": [1, 2]}})
        roots += [r2, f2]
        r = _sub_sr(r2, f2, "--point", _ck_loc(2), "--parent", "none", "--gap", "spec-missing")
        t2 = _sub_plan(r2)
        e = _sub_last(r2)
        check("S4 --parent none → 新條款頂格寫在〈驗收條款〉最後、事件 parent_via none-flag、沒有 parent 欄", r.returncode == 0
              and t2.rstrip("\n").endswith(f"- [S3] {_SUB_C} [test:alphaCase]") and e.get("parent_via") == "none-flag" and "parent" not in e
              and "parent_listed" not in e, f"rc={r.returncode} {r.stderr[-400:]} {str(e)[:300]}")
    finally:
        _ck_cleanup(*roots)


def t_situation_rule_point_gap_kotlin():
    """[子條款 S6] 需求缺口那一道(Kotlin):沒帶 --gap 時照帳上判讀的層——第 1、2 層寫回(含待複核)、第 3、4 層與未判讀擋下而且訊息不教人補旗標;
    帶 --gap 蓋過判讀照寫、事件照實記;同意照舊必要。判準來源:計劃預期值表 S6 列(使用者 2026-12-11 兩句原話、〈範圍〉4)。
    翻紅釘:缺口那一道拿掉 → 第 3、4 層與未判讀三案寫了進去而紅;待複核當沒判讀 → 待複核案被擋而紅;擋下訊息寫出旗標名 → 「不含 --gap」紅。"""
    roots = []
    try:
        kt = _CK_KT_TEST.replace("@@EXTRA@@", "    @Test fun charlieCase() {}\n")
        root, fake, _lid, _t, rec, ans = _ckl_setup(7, {2: 1, 3: 2, 4: 1, 5: 3, 6: 4}, beh={"alphaCase": {"kill": [1]}, "charlieCase": {"kill": [2, 3, 4, 5, 6, 7]}},
                                                    extra={"app/src/test/java/x/VmTest.kt": kt})
        roots += [root, fake, ans]
        check("S6 前置:判讀記得進去", rec is not None and rec.returncode == 0, str(rec and rec.stderr[-400:]))
        _ckcc_commit(root, msg="判讀")

        def sr(i, *args, consent="好,照這條寫回"):
            return _sub_sr(root, fake, "--point", _ck_loc(i), "--parent", "none", *args, consent=consent, clause=_sub_clause_n(i), test="charlieCase")
        before = _sub_state(root)
        blocked = []
        # 第 4 層這份夾具沒附試過的輸入:2026-12-21 起是未決(Projects/決定分類與等價證據與有值斷言_計劃 S14);附了的照舊講反證,見 t_choice_layer_equiv_evidence
        for i, label, word in ((5, "第 3 層", "補一支"), (6, "第 4 層未決", "未決"), (7, "未判讀", "choice-layer")):
            r = sr(i)
            blocked.append(r.stdout + r.stderr)
            check(f"S6 沒帶 --gap、{label} → 離開碼 2、訊息含「{word}」、殺傷力沒跑、計劃與帳不動", r.returncode == 2 and word in r.stderr
                  and "殺傷力驗證開跑" not in r.stdout + r.stderr and _sub_state(root) == before, f"rc={r.returncode} {r.stderr[-400:]}")
        check("S6 三種擋下訊息都不含 --gap 這個字樣", all("--gap" not in x for x in blocked), str(blocked)[-600:])
        r = sr(7, "--gap", "body-only", consent="")
        check("S6 帶了 --gap 但沒有終端也沒帶 --consent → 離開碼 2、計劃與帳不動", r.returncode == 2 and _sub_state(root) == before, f"rc={r.returncode} {r.stderr[-300:]}")
        r = sr(2)
        e = _sub_last(root)
        check("S6 第 1 層 → 寫回;gap spec-missing、gap_via layer、gap_layer 1、gap_pending false", r.returncode == 0
              and (e.get("gap"), e.get("gap_via"), e.get("gap_layer"), e.get("gap_pending")) == ("spec-missing", "layer", 1, False)
              and "需求缺口 規格沒寫(帳上判讀第 1 層)" in r.stdout, f"rc={r.returncode} {r.stdout[-300:]} {r.stderr[-500:]} {str(e)[:300]}")
        _ckcc_commit(root, msg="寫回一")
        r = sr(3)
        e = _sub_last(root)
        check("S6 第 2 層 → 寫回;gap body-only、gap_layer 2", r.returncode == 0 and (e.get("gap"), e.get("gap_via"), e.get("gap_layer")) == ("body-only", "layer", 2),
              f"rc={r.returncode} {r.stderr[-500:]} {str(e)[:300]}")
        _ckcc_commit(root, msg="寫回二")
        r = sr(4)
        e = _sub_last(root)
        check("S6 第 1 層但待複核(計劃在判讀之後變過)→ 照樣寫回、輸出印「待複核」、gap_layer 1、gap_pending true", r.returncode == 0 and "待複核" in r.stdout
              and (e.get("gap"), e.get("gap_layer"), e.get("gap_pending")) == ("spec-missing", 1, True), f"rc={r.returncode} {r.stdout[-300:]} {r.stderr[-500:]} {str(e)[:300]}")
        _ckcc_commit(root, msg="寫回三")
        r = sr(5, "--gap", "spec-missing")
        e = _sub_last(root)
        check("S6 第 3 層而帶 --gap spec-missing → 寫回、輸出印「由人裁定為需求缺口」、gap_via flag、gap_layer 3、origin ai", r.returncode == 0
              and "由人裁定為需求缺口" in r.stdout and (e.get("gap"), e.get("gap_via"), e.get("gap_layer"), e.get("origin")) == ("spec-missing", "flag", 3, "ai"),
              f"rc={r.returncode} {r.stdout[-300:]} {r.stderr[-500:]} {str(e)[:300]}")
        m = _load_lumos_inproc()

        def gapped(layer, gap):
            return m._situation_rule_point_gap({"seg": ({"layer": layer, "pending": False}, None, True)}, gap)
        same, diff = [gapped(1, "spec-missing"), gapped(2, "body-only")], [gapped(2, "spec-missing"), gapped(1, "body-only"), gapped(4, "body-only")]
        check("S6 帶的 --gap 跟帳上判讀的層一致(第 1 層配 spec-missing、第 2 層配 body-only)→ 不印「由人裁定」那一行、gap_via 仍是 flag;"
              "不一致的三種組合各印一行(代碼審 r1 測試席 F2)", all(x["lines"] == [] and x["gap_via"] == "flag" for x in same)
              and all(len(x["lines"]) == 1 and "由人裁定為需求缺口" in x["lines"][0] for x in diff), f"{same}\n{diff}")
    finally:
        _ck_cleanup(*[x for x in roots if x])


_SUB_P = "Projects/選擇_計劃"


def _sub_fake_kill(*_a, **_k):
    return {"verdict": "killed", "log_recipe_id": "x"}, None


def _sub_fake_gk(env, node, **kw):
    """假的執行核心:回一列沒有弱證據的 killed(C# 夾具沒有真的 dotnet;既有 C# 人裁測試同一種做法)。"""
    kw["result_out"]["rows"] = [{"verdict": "killed", "weak": False, "detail": "", "weak_why": [], "fail_excerpt": ""}]
    return 0


def _sub_inproc(root, fake, point, clause, *, parent=None, gap="spec-missing", test="alphaCase", kill=_sub_fake_kill, cs=False, env=None, patch=None):
    """行程內跑 situation-rule --point(沒有終端、帶同意原話);kill 給了就換掉殺傷力那一步(None=真的跑)→ (rc, stdout, stderr)。cs=True 走 C# 的夾具環境。"""
    def fn(m):
        saved = m._situation_rule_kill
        if kill is not None:
            m._situation_rule_kill = kill
        try:
            return m.cmd_situation_rule(m.Env(Path(root) / _KSP_V), None, None, _SUB_P, clause, test, None, None, None,
                                        consent="好,照這條寫回", diff="main..HEAD", point=point, parent=parent, gap=gap)
        finally:
            m._situation_rule_kill = saved
    if cs:
        rc, out, err, _f = _cs_run(root, fake, fn, env=env, patch=patch)
        return rc, out, err
    return _ckm_inproc(root, fake, fn)


def _sub_cov_sha(root, fake, new_sha):
    """這一行現在算出來的覆蓋指紋(放手造的覆蓋回指事件用,照讀端同一套算)。"""
    def fn(m):
        import time as _t
        rr = Path(root)
        head = m._lens_full_sha(rr, "HEAD")
        rng, _at, _why = m._choice_range(rr, "main..HEAD", None)
        guard, _g = m._choice_guard(rr, rng, head, langs=m._choice_manual_langs(rr))
        blobs = m._choice_test_blobs(rr, head, guard["tests"], guard["pdata"]["platforms"], deadline=_t.monotonic() + 120)[0]
        return m._choice_cov_sha_fn(rr, head, guard, blobs)(_CHOICE_MAIN, new_sha)
    return _ckm_inproc(root, fake, fn)[0]


def t_situation_rule_point_parent_from_reach():
    """[子條款 S5] Kotlin 沒帶 --parent:照這一行最新一筆有效的覆蓋回指決定父條款——唯一就自動帶、兩條擋下列出、頂層加它的子條款算一條、都在別份計劃擋下、
    截斷擋下、過期(量測提交就是現在的提交)與覆蓋不明擋下並指去重量、沒有覆蓋回指或沒有條款經過擋下(Projects/選擇點寫回實跑問題修補_計劃〈範圍〉3 取代了原本的寫頂層);
    自己帶的 --parent 在不在候選裡照實記;鎖內父條款不在就不寫。
    判準來源:計劃預期值表 S5 列(〈範圍〉5、7;路線計劃第 3 步②;使用者 2026-12-11 第三題:解不出唯一就擋下)。
    翻紅釘:多條時挑第一條 → 兩條案寫了進去而紅;不歸併到頂層上層 → S1 加 S3 案被擋而紅;不看截斷 → 截斷兩案紅;不比有效 → 過期案紅。"""
    roots = []
    m0 = _load_lumos_inproc()
    text0 = _SUB_HEAD + "\n".join([_sub_cl(10), _sub_cl(2, "  - "), _sub_cl(9)]) + "\n"
    info0 = {"ent": {"reach": {"reach": "clause", "reach_clauses": [f"{_SUB_P}#S2", f"{_SUB_P}#S9"], "reach_n": 2}}, "seg": (None, None, True)}
    got0 = m0._situation_rule_cands_reach(info0, f"{_SUB_P}.md", text0)
    check("S5 候選照條款號的數字排序:帳上經過 S2、S9,S2 的頂層上層是 S10 → 候選是 S9、S10(不是照帳上順序、也不是照字串排的 S10、S9;"
          "代碼審 r1 正確性 F3、r2 測試席 F2)", got0[0] == "ok" and got0[1] == ["S9", "S10"], str(got0))
    try:
        root, fake = _ckc_repo(5, {"__cov__": {"pass": {"alphaCase": [1, 2, 3, 4, 5]}}})
        roots += [root, fake]
        _ckc_run(root, fake)
        base = {i: (_ckc_reach(root, _ck_fp(i, 5)) or [{}])[-1] for i in range(1, 6)}
        check("S5 前置:五行都有真的覆蓋回指(經過 S1)", all(b.get("reach") == "clause" and b.get("reach_clauses") == [f"{_SUB_P}#S1"] for b in base.values()),
              str(base)[:500])

        def put(i, fresh=True, **kw):
            ev = {k: v for k, v in base[i].items() if k != "reach_clauses_truncated"}
            ev.update(kw)
            if fresh and "cov_sha" not in kw:
                ev["cov_sha"] = _sub_cov_sha(root, fake, ev["new_sha"])
            _ckc_append(root, ev)

        def sr(i, **kw):
            return _sub_inproc(root, fake, _ck_loc(i), _sub_clause_n(i), **kw)
        plan0 = _sub_plan(root)
        for label, kw, words in (("經過這份計劃兩條頂層條款", {"reach_clauses": [f"{_SUB_P}#S1", f"{_SUB_P}#S2"], "reach_n": 2}, ("S1", "S2", "--parent")),
                                 ("經過的條款都在別份計劃", {"reach_clauses": ["Projects/別的_計劃#S1"], "reach_n": 1}, ("別的_計劃#S1", "--plan")),
                                 ("清單帶截斷標記", {"reach_clauses": [f"{_SUB_P}#S1"], "reach_n": 1, "reach_clauses_truncated": True}, ("截斷",)),
                                 ("記的條數比清單多", {"reach_clauses": [f"{_SUB_P}#S1"], "reach_n": 5}, ("截斷",)),
                                 ("覆蓋指紋對不上(過期)", {"cov_sha": "0" * 16}, ("--reach-only",)),
                                 ("分類是覆蓋不明", {"reach": "unknown", "reach_clauses": [], "reach_n": 0}, ("--reach-only",))):
            put(1, fresh=False, **kw)
            rc, out, err = sr(1)
            check(f"S5 {label} → 離開碼 2、訊息含 {'、'.join(words)}、計劃不動、沒有人裁事件", rc == 2 and all(w in err for w in words)
                  and _sub_plan(root) == plan0 and not _ck_gov(root, gate="situation-rule"), f"rc={rc}\n{out[-200:]}\n{err[-500:]}")
        put(1, fresh=False, reach_clauses=[f"{_SUB_P}#S1"], reach_n=1)
        rc, out, err = sr(1)
        e = _sub_last(root)
        check("S5 有效、恰好經過這份計劃一條 → 寫成那一條的子條款、輸出印覆蓋回指、parent_via reach、沒有 parent_listed 欄", rc == 0
              and f"  - [S3] {_sub_clause_n(1)} [test:alphaCase]" in _sub_plan(root).split("\n") and "覆蓋回指" in out
              and (e.get("parent"), e.get("parent_via")) == ("S1", "reach") and "parent_listed" not in e, f"rc={rc}\n{out[-300:]}\n{err[-500:]}\n{str(e)[:300]}")
        _ckcc_commit(root, msg="寫回一")
        put(2, reach_clauses=[f"{_SUB_P}#S1", f"{_SUB_P}#S3"], reach_n=2)
        rc, out, err = sr(2)
        e = _sub_last(root)
        check("S5 經過一條頂層條款與它底下的子條款 → 當成一條候選自動帶(寫成 S1 的子條款)", rc == 0 and (e.get("parent"), e.get("parent_via")) == ("S1", "reach")
              and m_parents(root).get("S4") == "S1", f"rc={rc}\n{out[-300:]}\n{err[-500:]}")
        _ckcc_commit(root, msg="寫回二")
        put(3, reach="none", reach_clauses=[], reach_n=0)
        before3 = _sub_state(root)
        rc, out, err = sr(3)
        check("S5 有效的「沒有條款經過」→ 擋下(離開碼 2)、標準錯誤印「沒有可用的覆蓋回指」、計劃與帳不動(修補計劃〈範圍〉3)", rc == 2 and "沒有可用的覆蓋回指" in err
              and _sub_state(root) == before3, f"rc={rc}\n{out[-300:]}\n{err[-500:]}")
        _ckcc_commit(root, msg="擋下之後")
        put(4, reach_clauses=[f"{_SUB_P}#S2"], reach_n=1)
        rc, out, err = sr(4, parent="S1")
        e = _sub_last(root)
        check("S5 自己帶的 --parent S1 不在候選裡(經過的是 S2)→ 照寫、確認畫面印「不含 S1」、parent_listed false", rc == 0 and "不含 S1" in out
              and (e.get("parent"), e.get("parent_via"), e.get("parent_listed")) == ("S1", "flag", False), f"rc={rc}\n{out[-300:]}\n{err[-500:]}\n{str(e)[:300]}")
        _ckcc_commit(root, msg="寫回四")
        put(5, reach_clauses=[f"{_SUB_P}#S1"], reach_n=1)
        rc, out, err = sr(5, parent="S1")
        e = _sub_last(root)
        check("S5 自己帶的 --parent S1 在候選裡 → parent_listed true、不印「不含」", rc == 0 and "不含" not in out
              and (e.get("parent"), e.get("parent_via"), e.get("parent_listed")) == ("S1", "flag", True), f"rc={rc}\n{out[-300:]}\n{err[-500:]}\n{str(e)[:300]}")
        # 沒開逐測試覆蓋的 Kotlin 專案:帳上沒有覆蓋回指 → 頂層;同一份夾具驗鎖內重讀時父條款已經不在
        r2, f2 = _ck_repo(1, {"alphaCase": {"kill": [1]}})
        roots += [r2, f2]
        m = _load_lumos_inproc()
        ppath = Path(r2) / _KSP_V / "Projects" / "選擇_計劃.md"
        orig = ppath.read_text(encoding="utf-8")
        ppath.write_text("".join(ln for ln in orig.splitlines(keepends=True) if not ln.startswith("- [S1]")), encoding="utf-8")
        gone = _sub_state(r2)
        meta = {"point": _ck_loc(1), "file": _CHOICE_MAIN, "fp": _ck_fp(1, 1), "new_sha": "0" * 16, "origin": "ai", "consent": "好", "imports": [],
                "kill_verdict": "killed", "recipe_id": "x", "parent": "S1", "parent_via": "flag", "parent_listed": None, "gap": "spec-missing", "gap_via": "flag",
                "gap_layer": None}
        (got, _o, err) = _ckm_inproc(r2, f2, lambda mm: mm._situation_rule_commit(mm.Env(Path(r2) / _KSP_V), Path(r2), ppath, f"{_SUB_P}.md", _SUB_C, "alphaCase",
                                                                                 mm._lens_full_sha(Path(r2), "HEAD"), meta))
        check("S5 鎖內重讀時父條款那一行已經不在 → 離開碼 2、計劃與帳不動", got == (2, None) and _sub_state(r2) == gone and "沒有 S1 這條可用的定義行" in err,
              f"{got}\n{err[-400:]}")
        ppath.write_text(orig, encoding="utf-8")
        before2 = _sub_state(r2)
        r = _sub_sr(r2, f2, "--point", _ck_loc(1), "--gap", "spec-missing")
        check("S5 帳上沒有這一行的覆蓋回指(平台沒開逐測試覆蓋)→ 擋下(離開碼 2)、標準錯誤印「沒有可用的覆蓋回指」、計劃與帳不動(修補計劃〈範圍〉3)", r.returncode == 2
              and "沒有可用的覆蓋回指" in r.stderr and _sub_state(r2) == before2, f"rc={r.returncode}\n{r.stdout[-300:]}\n{r.stderr[-500:]}")
    finally:
        _ck_cleanup(*roots)


# ── 選擇點寫回實跑問題修補(Projects/選擇點寫回實跑問題修補_計劃)──
_SRF_P = "Projects/選擇點寫回實跑問題修補_計劃"


def _srf_plan_set(root, clauses):
    """把夾具的計劃換成指定的條款(〈驗收條款〉節整段換掉)並提交。"""
    path = Path(root) / _KSP_V / "Projects" / "選擇_計劃.md"
    text = path.read_text(encoding="utf-8")
    head = text[:text.index("## 驗收條款")]
    path.write_text(head + "## 驗收條款\n\n" + clauses, encoding="utf-8")
    _ckcc_commit(root, msg="換條款")


def _srf_full_rows(err):
    """擋下訊息裡帶條款文字的候選行(兩個半形空白開頭、接條款編號)。"""
    import re as _re
    return [ln for ln in err.split("\n") if _re.match(r"  S\d+[ (]", ln)]


def t_situation_rule_parent_reach_tests_changed():
    """[選擇點寫回實跑問題修補 S1] 覆蓋回指量完之後只有守的測試所在檔被改過並提交(指紋對不上、程式那一半沒變):不帶 --parent 一律擋下、列那一次的候選、
    不叫人重量,就算只有一條候選也不自動帶;那筆是沒有條款經過 → 照沒有來源擋下並註明是之前量的;條款都在別份計劃 → 指去 --plan;
    正式檔也改過、壞法不同、沒有量測提交、指紋空字串、量測提交就是現在的提交 → 照舊指去 --reach-only;有效而唯一照舊自動帶;過期可列而帶 --parent 照寫。
    事件多記 parent_cands。判準來源:計劃預期值表 S1 十案(實跑紀錄 PITFALL:新測試寫進既有測試檔後覆蓋紀錄過期、寫回被擋)。
    翻紅釘:過期一律指去重量 → ①②③紅;過期可列時唯一候選自動帶 → ①紅(離開碼 0);五項少判任何一項 → ④到⑧對應那一案紅;事件不記 parent_cands → ⑨⑩紅。"""
    roots = []
    try:
        root, fake = _ckc_repo(3, {"__cov__": {"pass": {"alphaCase": [1, 2, 3]}}})
        roots += [root, fake]
        _ckc_run(root, fake)
        base = {i: (_ckc_reach(root, _ck_fp(i, 3)) or [{}])[-1] for i in range(1, 4)}
        head0 = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
        check("S1 前置:三行都有真的覆蓋回指(經過 S1)、帶完整的量測提交與非空指紋", all(b.get("reach") == "clause" and b.get("reach_clauses") == [f"{_SUB_P}#S1"]
              and len(str(b.get("head_sha"))) >= 40 and b.get("cov_sha") for b in base.values()), str(base)[:600])
        _ckcc_commit(root, msg="量完先提交帳")
        tpath = "app/src/test/java/x/MoreTest.kt"
        _ckcc_commit(root, {tpath: (Path(root) / tpath).read_text(encoding="utf-8") + "// 加一支新測試之前的註解\n"}, "改守的測試所在檔")
        head1 = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
        check("S1 前置:測試變動之後指紋自然對不上、量測提交不是現在的提交", _sub_cov_sha(root, fake, base[1]["new_sha"]) != base[1]["cov_sha"]
              and base[1]["head_sha"] != head1 and head1 != head0, f"{base[1].get('cov_sha')} {head0} {head1}")

        def put(i, drop=(), **kw):
            ev = {k: v for k, v in base[i].items() if k not in drop}
            ev.update(kw)
            _ckc_append(root, ev)   # 帳是追加的、最新一筆算數;不提交(現在的提交不因為手放回指而變)

        def sr(i, **kw):
            return _sub_inproc(root, fake, _ck_loc(i), _sub_clause_n(i), **kw)
        before = _sub_state(root)
        rc, out, err = sr(1)
        check("S1 ① 過期而程式那一半沒變、經過 S1 → 離開碼 2、訊息含「守的測試變動之前量的」「S1」「--parent」、不含「--reach-only」、計劃與帳不動",
              rc == 2 and all(w in err for w in ("守的測試變動之前量的", "S1", "--parent")) and "--reach-only" not in err and _sub_state(root) == before,
              f"rc={rc}\n{out[-200:]}\n{err[-600:]}")
        for label, drop, kw, want, deny in (
                ("② 那筆是沒有條款經過", (), {"reach": "none", "reach_clauses": [], "reach_n": 0},
                 ("沒有可用的覆蓋回指", "守的測試變動之前量的", "--parent none", "S1"), ("--reach-only",)),
                ("③ 經過的條款都在別份計劃", (), {"reach_clauses": ["Projects/別的_計劃#S1"], "reach_n": 1},
                 ("別的_計劃#S1", "--plan", "守的測試變動之前量的"), ("--reach-only",)),
                ("⑤ 那筆的壞法跟這次不同", (), {"new_sha": "f" * 16}, ("--reach-only",), ("守的測試變動之前量的",)),
                ("⑥ 那筆沒有量測提交", ("head_sha",), {}, ("--reach-only",), ("守的測試變動之前量的",)),
                ("⑦ 那筆的覆蓋指紋是空字串", (), {"cov_sha": ""}, ("--reach-only",), ("守的測試變動之前量的",)),
                ("⑧ 量測提交就是現在的提交而指紋對不上", (), {"head_sha": head1, "cov_sha": "0" * 16}, ("--reach-only",), ("守的測試變動之前量的",)),
                ("⑪ 量測提交是版本庫裡讀不到的提交編號", (), {"head_sha": "a" * 40}, ("--reach-only",), ("守的測試變動之前量的",)),
                ("⑫ 量測提交寫成短碼(不是完整提交編號)", (), {"head_sha": head0[:12]}, ("--reach-only",), ("守的測試變動之前量的",))):
            put(1, drop=drop, **kw)
            before = _sub_state(root)
            rc, out, err = sr(1)
            check(f"S1 {label} → 離開碼 2、訊息含 {'、'.join(want)}、不含 {'、'.join(deny)}、計劃與帳不動", rc == 2 and all(w in err for w in want)
                  and not any(w in err for w in deny) and _sub_state(root) == before, f"rc={rc}\n{out[-200:]}\n{err[-700:]}")
        # 判「程式那一半沒變」時讀 git 出例外 → 當成變了(代碼審 r1 測試席 t1:出錯時回真會把沒把握的回指當成沒變、列出過期候選)
        lm = _load_lumos_inproc()
        x1 = {"file": _CHOICE_MAIN, "mutant": {"identity": {"new_sha": base[1]["new_sha"]}}}
        orig_oids = lm._choice_tree_oids
        try:
            ok_before = lm._situation_rule_src_same(Path(root), head1, x1, base[1])

            def boom(*_a, **_k):
                raise RuntimeError("git 讀不到")
            lm._choice_tree_oids = boom
            ok_boom = lm._situation_rule_src_same(Path(root), head1, x1, base[1])
        finally:
            lm._choice_tree_oids = orig_oids
        check("S1 ⑬ 現場成立:同一筆回指正常時判「沒變」;讀 git 丟例外時判「變了」", ok_before is True and ok_boom is False, f"{ok_before} {ok_boom}")
        put(1)
        rc, out, err = sr(1, parent="S1")
        e = _sub_last(root)
        check("S1 ⑩ 過期可列而帶 --parent S1 → 照寫成 S1 的子條款;事件 parent_via flag、parent_listed 是 null、parent_cands stale", rc == 0
              and (e.get("parent"), e.get("parent_via"), e.get("parent_cands")) == ("S1", "flag", "stale") and "parent_listed" in e and e["parent_listed"] is None
              and m_parents(root).get("S3") == "S1", f"rc={rc}\n{out[-300:]}\n{err[-500:]}\n{str(e)[:400]}")
        _ckcc_commit(root, msg="寫回一")
        put(2, cov_sha=_sub_cov_sha(root, fake, base[2]["new_sha"]))
        rc, out, err = sr(2)
        e = _sub_last(root)
        check("S1 ⑨ 覆蓋回指有效而且只經過一條 → 照舊自動寫成那一條的子條款;事件 parent_via reach、parent_cands ok", rc == 0
              and (e.get("parent"), e.get("parent_via"), e.get("parent_cands")) == ("S1", "reach", "ok") and m_parents(root).get("S4") == "S1",
              f"rc={rc}\n{out[-300:]}\n{err[-500:]}\n{str(e)[:400]}")
        _ckcc_commit(root, msg="寫回二")
        src2 = (Path(root) / _CHOICE_MAIN).read_text(encoding="utf-8") + "// 正式檔也改過\n"
        _ckcc_more_src(fake, src2)
        _ckcc_commit(root, {_CHOICE_MAIN: src2}, "改正式檔")
        before = _sub_state(root)
        rc, out, err = sr(3)
        check("S1 ④ 量測之後那支正式檔也改過 → 離開碼 2、訊息含 --reach-only、不含「守的測試變動之前量的」、計劃與帳不動", rc == 2 and "--reach-only" in err
              and "守的測試變動之前量的" not in err and _sub_state(root) == before, f"rc={rc}\n{out[-200:]}\n{err[-700:]}")
    finally:
        _ck_cleanup(*roots)


def t_situation_rule_rank():
    """[選擇點寫回實跑問題修補 S2] 候選排序:照跟這次條款文字的相似度由高到低(NFKC 後交給圖譜檢索的切詞、算 Dice),同分照條款號由小到大;
    全形英數跟半形同分;條款文字切不出任何片段時全部 0 分、照條款號。判準來源:計劃預期值表 S2 列(分數是設計審時用 _rank_tokenize 離線實算的:0.65、0.48、0)。
    翻紅釘:照條款號不看文字 → 第一案剛好同序、第四案也同序,所以另加「最像的在最後一號」一案會紅;同分不照條款號 → 第二、三案紅;不做 NFKC → 第四案 S7 排到 S6 前而紅。"""
    m = _load_lumos_inproc()

    def plan(*rows):
        return _SUB_HEAD + "".join(f"- [{cid}] {body} [test:t{cid[1:]}]\n" for cid, body in rows)
    t1 = plan(("S1", "當伺服器回 409 版本已變,應 先拉回合併再重送"), ("S2", "當伺服器回 500,應 重送"), ("S3", "當使用者開啟頁面,系統 顯示輸入框"))
    c1 = "當伺服器回 409 但原因不是版本已變,應 不拉回重送"
    check("S2 三條:最像的 S1、次像的 S2、不相干的 S3 → [S1, S2, S3]", m._situation_rule_rank(t1, ["S3", "S2", "S1"], c1) == ["S1", "S2", "S3"],
          str(m._situation_rule_rank(t1, ["S3", "S2", "S1"], c1)))
    t1b = plan(("S1", "當使用者開啟頁面,系統 顯示輸入框"), ("S2", "當伺服器回 500,應 重送"), ("S3", "當伺服器回 409 版本已變,應 先拉回合併再重送"))
    check("S2 最像的那一條條款號最大 → 照樣排第一(不是照條款號)", m._situation_rule_rank(t1b, ["S1", "S2", "S3"], c1) == ["S3", "S2", "S1"],
          str(m._situation_rule_rank(t1b, ["S1", "S2", "S3"], c1)))
    t2 = plan(("S4", "當伺服器回 409,應 重送"), ("S5", "當伺服器回 409,應 重送"))
    check("S2 兩條文字完全相同 → 同分照條款號 [S4, S5]", m._situation_rule_rank(t2, ["S5", "S4"], c1) == ["S4", "S5"], str(m._situation_rule_rank(t2, ["S5", "S4"], c1)))
    check("S2 條款文字只有標點(切不出片段)→ 全部 0 分、照條款號 [S1, S2, S3]", m._situation_rule_rank(t1, ["S3", "S1", "S2"], ",。") == ["S1", "S2", "S3"],
          str(m._situation_rule_rank(t1, ["S3", "S1", "S2"], ",。")))
    t5 = plan(("S1", "回 409 版本已變 而且 同一次同步同一筆最多重來三次 超過就算上傳失敗"), ("S2", "回 409 版本已變"))
    check("S2 一條跟條款文字完全相同、另一條包含它又多寫一大段 → 完全相同的排前面(多出來的字要扣分,不是只看條款文字被涵蓋多少)",
          m._situation_rule_rank(t5, ["S1", "S2"], "回 409 版本已變") == ["S2", "S1"], str(m._situation_rule_rank(t5, ["S1", "S2"], "回 409 版本已變")))
    # 大計劃:整份計劃只讀一次(代碼審 r1:原本每個候選各讀一次,360 條要十幾秒)
    big = plan(*[(f"S{i}", f"當第 {i} 種情況發生,系統 應 做第 {i} 件事") for i in range(1, 201)])
    calls, orig_rows = [], m._clause_rows_noindex
    try:
        m._clause_rows_noindex = lambda t: (calls.append(1), orig_rows(t))[1]
        got = m._situation_rule_rank(big, [f"S{i}" for i in range(1, 201)], "當第 200 種情況發生,系統 應 做第 200 件事")
    finally:
        m._clause_rows_noindex = orig_rows
    check("S2 兩百條候選:最像的 S200 排第一,而且整份計劃只讀一次", got[0] == "S200" and len(got) == 200 and len(calls) == 1, f"{got[:3]} 讀了 {len(calls)} 次")
    t4 = plan(("S6", "回 ４０９ 版本已變"), ("S7", "回 409 版本已變"), ("S8", "開啟頁面"))
    check("S2 全形數字跟半形同分(S6 與 S7 同分、照條款號,都在 S8 之前)", m._situation_rule_rank(t4, ["S8", "S7", "S6"], "回 409 版本已變") == ["S6", "S7", "S8"],
          str(m._situation_rule_rank(t4, ["S8", "S7", "S6"], "回 409 版本已變")))


def t_situation_rule_parent_list_edges():
    """[選擇點寫回實跑問題修補 S3、S5;代碼審 r1 測試席 t2、t8] 候選清單與可列頂層條款的邊界,直接呼叫函式:
    重複定義的條款編號不列(帶 --parent 指它會被擋,列出來是叫人選一條寫不進去的);只列編號那一行剛好 30 個時不印「…另」、31 個才印「…另 1 條」;
    排序丟例外時照給的順序列並照實講;算候選丟例外時不帶 --parent 擋下並講原因、帶了照人指定的寫而事件記 bad。
    判準來源:計劃〈用詞〉可列的頂層條款、限量顯示,〈範圍〉1「算候選出例外時狀態一律是 bad」。
    翻紅釘:不排除重複定義 → 第一案紅;「另」的門檻差一 → 第二案紅;排序例外不接 → 第四案丟例外而紅;算候選例外不接 → 最後兩案丟例外而紅。"""
    import contextlib
    import io
    m = _load_lumos_inproc()
    dup = _SUB_HEAD + "- [S1] 當甲時,系統 應 做甲 [test:t_a]\n- [S2] 當乙時,系統 應 做乙 [test:t_b]\n- [S1] 當丙時,系統 應 做丙 [test:t_c]\n"
    check("S5 重複定義的 S1 不列,只列 S2", m._situation_rule_tops(dup) == ["S2"], str(m._situation_rule_tops(dup)))

    def plan(n):
        return _SUB_HEAD + "".join(f"- [S{i}] 當第 {i} 種情況發生,系統 應 做第 {i} 件事 [test:t{i}]\n" for i in range(1, n + 1))

    def listed(n):
        return m._situation_rule_cand_list([(f"S{i}", None) for i in range(1, n + 1)], lambda c: "文字", plan(n), "當第 1 種情況發生")[1].split("\n")
    r35, r36, r5 = listed(35), listed(36), listed(5)
    check("S3 三十五條:只列編號那一行有 30 個編號、不印「…另」", len(r35) == 6 and r35[5].startswith("  其餘 30 條(只列編號):")
          and r35[5].count("、") == 29 and "另" not in r35[5], r35[5])
    check("S3 三十六條:只列編號那一行 30 個編號、結尾「…另 1 條」;剛好五條時沒有「其餘」那一行", r36[5].startswith("  其餘 31 條(只列編號):")
          and r36[5].count("、") == 29 and r36[5].endswith("…另 1 條") and len(r5) == 5 and not any("其餘" in ln for ln in r5), f"{r36[5]} | {r5}")
    orig_rank, orig_reach = m._situation_rule_rank, m._situation_rule_cands_reach

    def boom(*_a, **_k):
        raise RuntimeError("壞掉")
    try:
        m._situation_rule_rank = boom
        note, rows = m._situation_rule_cand_list([("S2", None), ("S1", None)], lambda c: "文字", plan(2), "x")
        check("S3 排序丟例外 → 照給的順序列、說明講「排序算不出來」", "排序算不出來" in note and [ln.split()[0] for ln in rows.split("\n")] == ["S2", "S1"], f"{note} {rows}")
    finally:
        m._situation_rule_rank = orig_rank
    x = {"file": _CHOICE_MAIN}
    try:
        m._situation_rule_cands_reach = boom
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            got = m._situation_rule_point_parent(None, {}, x, "Projects/x_計劃", plan(2), None, clause="x")
        check("S1 算候選丟例外、沒帶 --parent → 擋下(回 2)、訊息講「候選算不出來」", got == 2 and "候選算不出來" in err.getvalue(), f"{got} {err.getvalue()}")
        got = m._situation_rule_point_parent(None, {}, x, "Projects/x_計劃", plan(2), "S1", clause="x")
        check("S1 算候選丟例外、帶了 --parent S1 → 照人指定的寫、事件記 bad、parent_listed 是 None",
              isinstance(got, dict) and (got.get("parent"), got.get("parent_via"), got.get("parent_cands"), got.get("parent_listed")) == ("S1", "flag", "bad", None), str(got))
    finally:
        m._situation_rule_cands_reach = orig_reach


def t_situation_rule_parent_ranked_list():
    """[選擇點寫回實跑問題修補 S3] Kotlin 多條候選擋下時:照相似度排、前 5 條每條一行帶條款文字、其餘只列編號最多 30 個、再多印「…另 M 條」;
    清單前講明只是排序。判準來源:計劃預期值表 S3 三案(實跑紀錄:候選 6 到 40 條、沒有排序,人挑不動)。
    翻紅釘:不排序 → S7、S37 不在第一行而紅;不限量 → 帶文字的行多於 5 而紅;編號不限 30 → 三十七條案沒有「…另 2 條」而紅。"""
    roots = []
    try:
        root, fake = _ckc_repo(1, {"__cov__": {"pass": {"alphaCase": [1]}}})
        roots += [root, fake]
        _ckc_run(root, fake)
        base = (_ckc_reach(root, _ck_fp(1, 1)) or [{}])[-1]
        _ckcc_commit(root, msg="量完先提交帳")
        near = _sub_clause_n(1)[:-2] + "內容"   # 跟這次條款文字只差最後兩個字

        def case(n, best):
            rows = "".join(f"- [S{i}] " + (near if i == best else f"當後台收到第 {i} 號工單,客服 應 寄出通知") + f" [test:{'alphaCase' if i == 1 else 'bravoCase'}]\n"
                           for i in range(1, n + 1))
            _srf_plan_set(root, rows)
            ev = dict(base, reach_clauses=[f"{_SUB_P}#S{i}" for i in range(1, n + 1)], reach_n=n)
            ev["cov_sha"] = _sub_cov_sha(root, fake, ev["new_sha"])
            _ckc_append(root, ev)
            _ckcc_commit(root, msg="手放回指")
            before = _sub_state(root)
            rc, out, err = _sub_inproc(root, fake, _ck_loc(1), _sub_clause_n(1))
            return rc, err, _sub_state(root) == before
        rc, err, same = case(7, 7)
        full = _srf_full_rows(err)
        rest = [ln.strip() for ln in err.split("\n") if ln.strip().startswith("其餘 ")]
        check("S3 七條候選、S7 最像 → 離開碼 2、S7 那一行排第一、帶條款文字的行恰好 5 行、有一行以「其餘 2 條(只列編號):」開頭、含「相似度」、計劃與帳不動",
              rc == 2 and len(full) == 5 and full[0].startswith("  S7 ") and len(rest) == 1 and rest[0].startswith("其餘 2 條(只列編號):")
              and "相似度" in err and same, f"rc={rc}\n{err[-900:]}")
        rc, err, same = case(5, 5)
        check("S3 五條候選 → 帶條款文字 5 行、不含「其餘」", rc == 2 and len(_srf_full_rows(err)) == 5 and "其餘" not in err, f"rc={rc}\n{err[-700:]}")
        rc, err, same = case(37, 37)
        full = _srf_full_rows(err)
        rest = [ln.strip() for ln in err.split("\n") if ln.strip().startswith("其餘 ")]
        ids = rest[0].split(":", 1)[1].split("…")[0].split("、") if rest else []
        check("S3 三十七條候選、S37 最像 → 第一條 S37、帶文字 5 行、「其餘 32 條(只列編號):」那一行有 30 個編號而且以「…另 2 條」結尾",
              rc == 2 and len(full) == 5 and full[0].startswith("  S37 ") and len(rest) == 1 and rest[0].startswith("其餘 32 條(只列編號):")
              and len(ids) == 30 and rest[0].endswith("…另 2 條"), f"rc={rc}\n{err[-1200:]}")
    finally:
        _ck_cleanup(*roots)


def t_situation_rule_parent_ranked_list_csharp():
    """[選擇點寫回實跑問題修補 S4] C# 計劃範圍對到多條候選擋下時,同樣照跟這次條款文字的相似度排(範圍項號照印)。
    判準來源:計劃預期值表 S4 列(使用者 2026-12-11:「這個選擇點回指要同樣適用於C#」;實跑紀錄:C# 一個檔對到 10 條)。
    翻紅釘:C# 這條路沒接排序(照條款號)→ S1 排在 S3 前而紅。"""
    roots = []
    try:
        near = _SUB_C[:-2] + "內容"
        clauses = (_SUB_CS_S1 + _SUB_CS_S2 + " [scope:1]\n" + f"- [S3] {near} [test:bravoCase] [scope:1]\n")
        root, fake = _sub_cs_repo(clauses=clauses)
        roots += [root, fake]
        before = _sub_state(root)
        rc, out, err = _sub_inproc(root, fake, _SUB_CS_POINT, _SUB_C, cs=True)
        check("S4 範圍第 1 項底下 S1、S2、S3,S3 最像 → 離開碼 2、「S3(範圍第 1 項)」排在「S1(範圍第 1 項)」之前、含「相似度」、計劃與帳不動", rc == 2
              and "S3(範圍第 1 項)" in err and "S1(範圍第 1 項)" in err and err.index("S3(範圍第 1 項)") < err.index("S1(範圍第 1 項)")
              and "相似度" in err and _sub_state(root) == before, f"rc={rc}\n{out[-300:]}\n{err[-700:]}")
    finally:
        _ck_cleanup(*roots)


def t_situation_rule_parent_no_source_blocks():
    """[選擇點寫回實跑問題修補 S5] Kotlin 沒有候選來源(帳上沒有這一行的覆蓋回指、或回指是沒有條款經過):不帶 --parent 擋下、列這份計劃可列的頂層條款
    (照相似度、不列表格列形式的)、出口印 --parent none;沒量過的多教 --reach-only、量過而沒有的不教;明講 --parent none 才寫成最後一條、事件記 parent_cands none;
    一條可列的都沒有時只教 --parent none;守的測試算不出來時候選函式回 bad、不回 none。判準來源:計劃預期值表 S5 五案(協調會談 2026-12-12 派工第 3 條:
    「至少要明確告知或擋下」;實跑紀錄:安靜寫成頂層)。
    翻紅釘:沒有來源照舊自動寫頂層 → ①②⑤紅(離開碼 0);列頂層條款不過合格檢查 → ①列出 S3 而紅;兩種沒有來源不分 → ①或②的 --reach-only 字樣紅;
    守的測試算不出來先判沒有回指 → ④紅。"""
    roots = []
    m = _load_lumos_inproc()
    try:
        r1, f1 = _ck_repo(1, {"alphaCase": {"kill": [1]}})
        roots += [r1, f1]
        _srf_plan_set(r1, "- [S1] 當後台收到工單,客服 應 寄出通知 [test:alphaCase]\n- [S2] 當使用者連續輸入,搜尋結果 應 顯示最後一次的結果 [test:bravoCase]\n\n"
                          f"| 條款 | 備註 |\n|---|---|\n| [S3] {_SUB_C} [test:bravoCase] | 表格列 |\n")
        before = _sub_state(r1)
        r = _sub_sr(r1, f1, "--point", _ck_loc(1), "--gap", "spec-missing")
        full = _srf_full_rows(r.stderr)
        check("S5 ① 帳上沒有這一行的覆蓋回指 → 離開碼 2、標準錯誤含「沒有可用的覆蓋回指」「--parent none」「--reach-only」、S2 那一行在 S1 之前、清單裡沒有表格列的 S3、計劃與帳不動",
              r.returncode == 2 and all(w in r.stderr for w in ("沒有可用的覆蓋回指", "--parent none", "--reach-only"))
              and [ln.split()[0] for ln in full] == ["S2", "S1"] and _sub_state(r1) == before, f"rc={r.returncode}\n{r.stdout[-300:]}\n{r.stderr[-900:]}")
        r = _sub_sr(r1, f1, "--point", _ck_loc(1), "--gap", "spec-missing", "--parent", "none")
        e = _sub_last(r1)
        ls = _sub_plan(r1).split("\n")
        check("S5 ③ 同一個情況明講 --parent none → 離開碼 0、新條款是〈驗收條款〉節裡最後一條清單項、事件 parent_via none-flag、parent_cands none、沒有 parent 欄",
              r.returncode == 0 and f"- [S4] {_SUB_C} [test:alphaCase]" in ls and ls.index(f"- [S4] {_SUB_C} [test:alphaCase]") > ls.index(next(x for x in ls if x.startswith("- [S2]")))
              and (e.get("parent_via"), e.get("parent_cands")) == ("none-flag", "none") and "parent" not in e,
              f"rc={r.returncode}\n{r.stdout[-300:]}\n{r.stderr[-500:]}\n{str(e)[:400]}")
        r5, f5 = _ck_repo(1, {"alphaCase": {"kill": [1]}})
        roots += [r5, f5]
        _srf_plan_set(r5, "| 條款 | 備註 |\n|---|---|\n| [S1] 當使用者開啟頁面,系統 應 顯示輸入框 [test:alphaCase] | 表格列 |\n"
                          "| [S2] 當沒有結果,系統 應 顯示空狀態 [test:bravoCase] | 表格列 |\n")
        before = _sub_state(r5)
        r = _sub_sr(r5, f5, "--point", _ck_loc(1), "--gap", "spec-missing")
        check("S5 ⑤ 計劃的頂層條款只有表格列 → 離開碼 2、標準錯誤含「沒有可以當父條款的頂層條款」與「--parent none」、不含「--parent S」、計劃與帳不動", r.returncode == 2
              and "沒有可以當父條款的頂層條款" in r.stderr and "--parent none" in r.stderr and "--parent S" not in r.stderr and _sub_state(r5) == before,
              f"rc={r.returncode}\n{r.stdout[-300:]}\n{r.stderr[-700:]}")
        r2, f2 = _ckc_repo(1, {"__cov__": {"pass": {"alphaCase": [1]}}})
        roots += [r2, f2]
        _ckc_run(r2, f2)
        ev = dict((_ckc_reach(r2, _ck_fp(1, 1)) or [{}])[-1], reach="none", reach_clauses=[], reach_n=0)
        _ckcc_commit(r2, msg="量完先提交帳")
        ev["cov_sha"] = _sub_cov_sha(r2, f2, ev["new_sha"])
        _ckc_append(r2, ev)
        _ckcc_commit(r2, msg="手放回指")
        before = _sub_state(r2)
        rc, out, err = _sub_inproc(r2, f2, _ck_loc(1), _sub_clause_n(1))
        check("S5 ② 有效的覆蓋回指是沒有條款經過 → 離開碼 2、標準錯誤含「沒有可用的覆蓋回指」「--parent none」、列出頂層條款、不含「--reach-only」(量過了,結果就是沒有)、計劃與帳不動",
              rc == 2 and "沒有可用的覆蓋回指" in err and "--parent none" in err and "--reach-only" not in err and len(_srf_full_rows(err)) == 2
              and _sub_state(r2) == before, f"rc={rc}\n{out[-300:]}\n{err[-800:]}")
        got = m._situation_rule_cands_reach({"ent": {}, "seg": None, "why": "守的測試算不出來:x"}, f"{_SUB_P}.md", _SUB_HEAD + _sub_cl(1) + "\n")
        check("S5 ④ 帳上沒有這一行的覆蓋回指而守的測試算不出來 → 候選函式回 bad 與那個原因(不是 none)", got[0] == "bad" and got[1] == []
              and "守的測試算不出來" in str(got[2]), str(got))
    finally:
        _ck_cleanup(*roots)


def t_situation_rule_parent_no_source_blocks_csharp():
    """[選擇點寫回實跑問題修補 S6] C# 沒有候選來源(計劃沒有範圍項連到這支檔的家節點、或連到的範圍項底下沒有條款):不帶 --parent 擋下、列頂層條款、
    補救提示照留(前者教補家節點連結、後者教補範圍標記);明講 --parent none 才寫成最後一條,事件記當時的候選狀態(none 或 no-clause)。
    判準來源:計劃預期值表 S6 四案(協調會談 2026-12-12 派工第 3 條;實跑紀錄:C# 舊計劃沒範圍連結時安靜寫成頂層)。
    翻紅釘:C# 沒有來源照舊自動寫頂層 → ①②紅;兩種補救提示寫反 → ①②的字樣紅;--parent none 不先算候選 → ③④的 parent_cands 紅。"""
    roots = []
    noscope = _SUB_CS_SCOPE.replace("[[Systems/選擇]]", "")
    noclause = _SUB_CS_S1.replace(" [scope:1]", "") + _SUB_CS_S2 + "\n"
    try:
        root, fake = _sub_cs_repo(scope=noscope)
        roots += [root, fake]
        before = _sub_state(root)
        rc, out, err = _sub_inproc(root, fake, _SUB_CS_POINT, _SUB_C, cs=True)
        check("S6 ① 範圍第 1 項沒有連到家節點 → 離開碼 2、標準錯誤含「沒有可用的範圍候選」「--parent none」「補上這支檔的家節點連結」、列出 S1、計劃與帳不動", rc == 2
              and all(w in err for w in ("沒有可用的範圍候選", "--parent none", "補上這支檔的家節點連結")) and any(ln.startswith("  S1 ") for ln in _srf_full_rows(err))
              and _sub_state(root) == before, f"rc={rc}\n{out[-300:]}\n{err[-800:]}")
        rc, out, err = _sub_inproc(root, fake, _SUB_CS_POINT, _SUB_C, parent="none", cs=True)
        e = _sub_last(root)
        ls = _sub_plan(root).split("\n")
        check("S6 ③ 同①明講 --parent none → 離開碼 0、新條款在節內最後(## 範圍 之前)、事件 parent_via none-flag、parent_cands none", rc == 0
              and f"- [S3] {_SUB_C} [test:alphaCase]" in ls and ls.index(f"- [S3] {_SUB_C} [test:alphaCase]") < ls.index("## 範圍")
              and (e.get("parent_via"), e.get("parent_cands")) == ("none-flag", "none") and "parent" not in e,
              f"rc={rc}\n{out[-300:]}\n{err[-500:]}\n{str(e)[:400]}")
        root, fake = _sub_cs_repo(clauses=noclause)
        roots += [root, fake]
        before = _sub_state(root)
        rc, out, err = _sub_inproc(root, fake, _SUB_CS_POINT, _SUB_C, cs=True)
        check("S6 ② 連到了家節點、但 S1 沒有範圍標記 → 離開碼 2、補救提示含「條款定義行補上」、不含「補上這支檔的家節點連結」、計劃與帳不動", rc == 2
              and "沒有可用的範圍候選" in err and "條款定義行補上" in err and "補上這支檔的家節點連結" not in err and "--parent none" in err
              and _sub_state(root) == before, f"rc={rc}\n{out[-300:]}\n{err[-800:]}")
        rc, out, err = _sub_inproc(root, fake, _SUB_CS_POINT, _SUB_C, parent="none", cs=True)
        e = _sub_last(root)
        check("S6 ④ 同②明講 --parent none → 離開碼 0、事件 parent_via none-flag、parent_cands no-clause", rc == 0
              and (e.get("parent_via"), e.get("parent_cands")) == ("none-flag", "no-clause"), f"rc={rc}\n{out[-300:]}\n{err[-500:]}\n{str(e)[:400]}")
    finally:
        _ck_cleanup(*roots)


def m_parents(root):
    return _load_lumos_inproc()._clause_parents(_sub_plan(root))


_SUB_CS_SCOPE = "\n## 範圍\n\n1. 比較用大於:相等時不算超過。[[Systems/選擇]]\n2. 其他小修。[noclause:只改文件措辭]\n"
_SUB_CS_S1 = "- [S1] 當使用者開啟頁面,系統 應 顯示輸入框 [test:alphaCase] [scope:1]\n"
_SUB_CS_S2 = "- [S2] 當沒有結果,系統 應 顯示空狀態 [test:bravoCase]"
_SUB_CS_POINT = "src/App/Vm.cs:7"


def _sub_cs_repo(clauses=_SUB_CS_S1 + _SUB_CS_S2 + "\n", scope=_SUB_CS_SCOPE):
    return _csr_repo(1, clauses=clauses + scope)


def _sub_put_layer(root, fake, layer):
    """C# 夾具手放一筆這一行的判讀(判讀檔加 layer 事件,形狀照 choice-layer 寫的那一種)並提交。"""
    import hashlib
    import json as _j

    def fn(m):
        _rr, head, x = m._situation_rule_point_target(m.Env(Path(root) / _KSP_V), _SUB_CS_POINT, None, "main..HEAD")
        doc = {"layer": layer, "basis": [], "plans": [f"{_SUB_P}.md"], "file": x["file"], "fp": x["fp"], "new_sha": x["mutant"]["identity"]["new_sha"],
               "before": "相等時不算超過", "after": "相等時算超過", "question": "相等時算不算超過", "reason": ""}
        raw = _j.dumps(doc, ensure_ascii=False, sort_keys=True).encode("utf-8")
        sha = hashlib.sha256(raw).hexdigest()
        d = Path(root) / "governance" / "choice-layers"
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{sha}.json").write_bytes(raw)
        return m._choice_gate_event(Path(root), "layer", f"選擇點判讀 第 {layer} 層", "判讀", hard=False, head_sha=head, nodes=[],
                                    extra={"file": x["file"], "fp": x["fp"], "layer": layer, "new_sha": doc["new_sha"],
                                           "judgment": f"governance/choice-layers/{sha}.json", "judgment_sha": sha, "deps_sha": "x" * 16, "token": "t" * 16})
    ok, _o, err, _f = _cs_run(root, fake, fn)
    assert ok, err
    _ckcc_commit(root, msg="判讀")


def t_situation_rule_point_parent_csharp():
    """[子條款 S7] C#(csharp-xunit)的寫回:帶 --parent 寫成子條款;沒帶時照計劃範圍——這支檔的家連到的範圍項底下恰好一條條款就自動帶、兩條擋下列出、
    沒有範圍項連到家就擋下(Projects/選擇點寫回實跑問題修補_計劃〈範圍〉3 取代了原本的寫頂層);多條候選照跟這次條款文字的相似度排;自己帶的不在候選裡照寫並記下;帳上就算有覆蓋回指也照計劃範圍算。判準來源:計劃預期值表 S7 列
    (使用者 2026-12-11:「這個選擇點回指要同樣適用於C#」、「照建議」第一題;〈範圍〉5、10)。
    翻紅釘:C# 走覆蓋回指那條路 → 第二案寫成頂層、第六案掛到 S2 而紅;多條時挑第一條 → 第三案紅。"""
    roots, boxes = [], []
    try:
        root, fake = _sub_cs_repo()
        roots += [root, fake]
        rc, out, err = _sub_inproc(root, fake, _SUB_CS_POINT, _SUB_C, parent="S1", kill=None, cs=True, patch={"cmd_guard_kill": _sub_fake_gk})
        e = _sub_last(root)
        ls = _sub_plan(root).split("\n")
        want = f"  - [S3] {_SUB_C} [test:alphaCase] [scope:1]"
        check("S7 C# 帶 --parent S1 --gap spec-missing、執行核心回 killed(殺傷力那一步照 C# 平台走到執行核心)→ 計劃多一條縮在 S1 底下的子條款(抄範圍回指);"
              "確認畫面印出父條款的文字(代碼審 r2 測試席 F3)", rc == 0 and want in ls
              and "父條款 S1(自己帶的 --parent)當使用者開啟頁面,系統 應 顯示輸入框" in out
              and "殺傷力驗證開跑" in out
              and ls.index(want) == ls.index(_SUB_CS_S1.rstrip("\n")) + 1, f"rc={rc}\n{out[-400:]}\n{err[-700:]}")
        check("S7 事件 parent S1、parent_via flag、parent_listed true(S1 在範圍對到的條款裡)", (e.get("parent"), e.get("parent_via"), e.get("parent_listed"))
              == ("S1", "flag", True) and e.get("file") == _CS_MAIN, str(e)[:500])
        root, fake = _sub_cs_repo()
        roots += [root, fake]
        rc, out, err = _sub_inproc(root, fake, _SUB_CS_POINT, _SUB_C, cs=True)
        e = _sub_last(root)
        check("S7 沒帶 --parent、家節點連到範圍第 1 項、那一項底下恰好一條 → 自動寫成 S1 的子條款、印「計劃範圍」、parent_via scope", rc == 0
              and "計劃範圍" in out and "範圍第 1 項" in out and m_parents(root) == {"S3": "S1"} and (e.get("parent"), e.get("parent_via"), e.get("parent_cands")) == ("S1", "scope", "ok")
              and "parent_listed" not in e, f"rc={rc}\n{out[-400:]}\n{err[-700:]}\n{str(e)[:300]}")
        root, fake = _sub_cs_repo(clauses=_SUB_CS_S1 + _SUB_CS_S2 + " [scope:1]\n")
        roots += [root, fake]
        before = _sub_state(root)
        rc, out, err = _sub_inproc(root, fake, _SUB_CS_POINT, _SUB_C, cs=True)
        check("S7 那一項底下有兩條頂層條款 → 離開碼 2、列出 S1、S2 與「範圍第 1 項」、計劃與帳不動", rc == 2 and "S1(範圍第 1 項)" in err and "S2(範圍第 1 項)" in err
              and _sub_state(root) == before, f"rc={rc}\n{out[-300:]}\n{err[-700:]}")
        coded = "- [S1] 當使用者開啟頁面,系統 應 回 `EMPTY_PAGE` 並顯示輸入框 [test:alphaCase] [scope:1]\n"
        root, fake = _sub_cs_repo(clauses=coded + _SUB_CS_S2 + " [scope:1]\n")
        roots += [root, fake]
        rc, out, err = _sub_inproc(root, fake, _SUB_CS_POINT, _SUB_C, cs=True)
        check("S7 候選清單印條款文字時反引號裡的代碼照印(2026-12-12 實驗專案實跑:條款寫「服務應丟 `REFUND_EXCEEDS_PAID`」,清單印成「服務應丟 ,而且」,"
              "人看不出是哪一條)", rc == 2 and "S1(範圍第 1 項)當使用者開啟頁面,系統 應 回 `EMPTY_PAGE` 並顯示輸入框" in err, f"rc={rc}\n{err[-700:]}")
        root, fake = _sub_cs_repo(clauses=coded + _SUB_CS_S2 + "\n")
        roots += [root, fake]
        rc, out, err = _sub_inproc(root, fake, _SUB_CS_POINT, _SUB_C, parent="S1", cs=True)
        check("S7 確認畫面印父條款文字時反引號裡的代碼也照印", rc == 0 and "父條款 S1(自己帶的 --parent)當使用者開啟頁面,系統 應 回 `EMPTY_PAGE` 並顯示輸入框" in out,
              f"rc={rc}\n{out[-500:]}\n{err[-500:]}")
        root, fake = _sub_cs_repo(scope=_SUB_CS_SCOPE.replace("[[Systems/選擇]]", ""))
        roots += [root, fake]
        before = _sub_state(root)
        rc, out, err = _sub_inproc(root, fake, _SUB_CS_POINT, _SUB_C, cs=True)
        check("S7 計劃沒有範圍項連到這支檔的家 → 擋下(離開碼 2)、標準錯誤印「沒有可用的範圍候選」與補家節點連結的提示、計劃與帳不動(修補計劃〈範圍〉3)", rc == 2
              and "沒有可用的範圍候選" in err and "補上這支檔的家節點連結" in err and _sub_state(root) == before, f"rc={rc}\n{out[-400:]}\n{err[-700:]}")
        root, fake = _sub_cs_repo()
        roots += [root, fake]
        rc, out, err = _sub_inproc(root, fake, _SUB_CS_POINT, _SUB_C, parent="S2", cs=True)
        e = _sub_last(root)
        check("S7 自己帶的 --parent S2 不在範圍對到的條款裡 → 照寫成 S2 的子條款、印「不含 S2」、parent_listed false", rc == 0 and "不含 S2" in out
              and m_parents(root) == {"S3": "S2"} and (e.get("parent"), e.get("parent_via"), e.get("parent_listed")) == ("S2", "flag", False),
              f"rc={rc}\n{out[-400:]}\n{err[-700:]}\n{str(e)[:300]}")
        root, fake = _sub_cs_repo(clauses=_SUB_CS_S1 + f"  - [S3] 當列表為空,系統 應 顯示提示 [test:alphaCase] [scope:1]\n" + _SUB_CS_S2 + "\n")
        roots += [root, fake]
        rc, out, err = _sub_inproc(root, fake, _SUB_CS_POINT, _SUB_C, cs=True)
        e = _sub_last(root)
        check("S7 那一項底下是 S1 與它的子條款 S3(之前寫回過一次的樣子)→ 兩條歸併成頂層上層 S1、照樣自動帶、新條款 S4 掛在 S1 底下"
              "(代碼審 r1 測試席 F1:不去重會變成兩條候選而擋下)", rc == 0 and m_parents(root) == {"S3": "S1", "S4": "S1"}
              and (e.get("parent"), e.get("parent_via")) == ("S1", "scope"), f"rc={rc}\n{out[-400:]}\n{err[-700:]}\n{str(e)[:300]}")
        s5 = ("- [S5] 當使用者開啟頁面,系統 應 顯示標題 [test:alphaCase] [scope:1]\n"
              "  - [S1] 當使用者開啟頁面,系統 應 顯示輸入框 [test:alphaCase] [scope:1]\n")
        root, fake = _sub_cs_repo(clauses=s5 + _SUB_CS_S2 + " [scope:1]\n")
        roots += [root, fake]
        rc, out, err = _sub_inproc(root, fake, _SUB_CS_POINT, _SUB_C, cs=True)
        check("S7 多條候選歸到頂層上層後列出(S1 是 S5 的子條款、歸到 S5),照跟這次條款文字的相似度排:S5 那條 0.303、S2 那條 0.194,S5 在前"
              "(修補計劃〈範圍〉2 取代了原本的照條款號;實算見設計審 r3 整合席第 2 條)", rc == 2 and "S2(範圍第 1 項)" in err and "S5(範圍第 1 項)" in err
              and "S1(範圍第 1 項)" not in err and err.index("S5(範圍第 1 項)") < err.index("S2(範圍第 1 項)"), f"rc={rc}\n{err[-700:]}")
        root, fake = _sub_cs_repo(clauses=_SUB_CS_S1.replace(" [scope:1]", "") + _SUB_CS_S2 + "\n")
        roots += [root, fake]
        before = _sub_state(root)
        rc, out, err = _sub_inproc(root, fake, _SUB_CS_POINT, _SUB_C, cs=True)
        check("S7 範圍項連到家節點、但那一項底下沒有條款寫 [scope:N] → 擋下、訊息教補 [scope:N] 而不是補家節點連結(代碼審 r1 正確性 F2;修補計劃〈範圍〉3)", rc == 2
              and "還沒有條款" in err and "[scope:N]" in err and "補上這支檔的家節點連結" not in err and _sub_state(root) == before,
              f"rc={rc}\n{out[-500:]}\n{err[-500:]}")
        root, fake = _sub_cs_repo(scope=_SUB_CS_SCOPE.replace("[[Systems/選擇]]", ""))
        roots += [root, fake]
        rc, out, err = _sub_inproc(root, fake, _SUB_CS_POINT, _SUB_C, parent="S2", cs=True)
        e = _sub_last(root)
        check("S7 計劃沒有範圍項連到家、自己帶 --parent S2 → 照寫成 S2 的子條款、印「這份計劃沒有,不含 S2」、parent_listed false(代碼審 r1 測試席 F4)", rc == 0
              and "不含 S2" in out and "這份計劃沒有" in out and m_parents(root) == {"S3": "S2"}
              and "parent_listed" in e and e["parent_listed"] is False, f"rc={rc}\n{out[-400:]}\n{err[-500:]}\n{str(e)[:300]}")
        root, fake = _sub_cs_repo()
        roots += [root, fake]

        def reach(m):
            _rr, head, x = m._situation_rule_point_target(m.Env(Path(root) / _KSP_V), _SUB_CS_POINT, None, "main..HEAD")
            return m._choice_gate_event(Path(root), "reach", "覆蓋回指", "手放", hard=False, head_sha=head, nodes=[],
                                        extra={"file": x["file"], "fp": x["fp"], "new_sha": x["mutant"]["identity"]["new_sha"], "reach": "clause",
                                               "reach_clauses": [f"{_SUB_P}#S2"], "reach_n": 1, "reach_why": "", "cov_sha": "c" * 16, "token": "r" * 16})
        ok, _o, perr, _f = _cs_run(root, fake, reach)
        rc, out, err = _sub_inproc(root, fake, _SUB_CS_POINT, _SUB_C, cs=True)
        e = _sub_last(root)
        check("S7 C# 專案的帳上手放一筆經過 S2 的覆蓋回指 → 候選仍照計劃範圍(寫成 S1 的子條款、parent_via scope)", bool(ok) and rc == 0
              and m_parents(root) == {"S3": "S1"} and (e.get("parent"), e.get("parent_via")) == ("S1", "scope"), f"{perr[-200:]} rc={rc}\n{out[-400:]}\n{err[-700:]}")
    finally:
        _ck_cleanup(*roots, *[b.tmp for b in boxes])


def t_situation_rule_point_gap_csharp():
    """[子條款 S11] C# 的需求缺口那一道:沒帶 --gap 時第 1 層寫回、第 3 層與未判讀擋下;未判讀而帶 --gap 照寫、事件記人裁定與沒有判讀。
    判準來源:計劃預期值表 S11 列(使用者 2026-12-11:「這個選擇點回指要同樣適用於C#」;〈範圍〉4、10)。
    翻紅釘:C# 的檔跳過缺口那一道 → 第 3 層與未判讀兩案寫了進去而紅。"""
    roots = []
    try:
        root, fake = _sub_cs_repo()
        roots += [root, fake]
        before = _sub_state(root)
        rc, out, err = _sub_inproc(root, fake, _SUB_CS_POINT, _SUB_C, parent="S1", gap=None, cs=True)
        check("S11 C# 未判讀、沒帶 --gap → 離開碼 2、訊息含 choice-layer、不含 --gap、計劃與帳不動", rc == 2 and "choice-layer" in err and "--gap" not in out + err
              and _sub_state(root) == before, f"rc={rc}\n{out[-300:]}\n{err[-600:]}")
        rc, out, err = _sub_inproc(root, fake, _SUB_CS_POINT, _SUB_C, parent="S1", gap="body-only", cs=True)
        e = _sub_last(root)
        check("S11 C# 未判讀而帶 --gap body-only → 寫回;gap body-only、gap_via flag、gap_layer null、沒有 gap_pending", rc == 0 and m_parents(root) == {"S3": "S1"}
              and (e.get("gap"), e.get("gap_via")) == ("body-only", "flag") and "gap_layer" in e and e["gap_layer"] is None and "gap_pending" not in e,
              f"rc={rc}\n{out[-300:]}\n{err[-600:]}\n{str(e)[:300]}")
        root, fake = _sub_cs_repo()
        roots += [root, fake]
        _sub_put_layer(root, fake, 3)
        before = _sub_state(root)
        rc, out, err = _sub_inproc(root, fake, _SUB_CS_POINT, _SUB_C, parent="S1", gap=None, cs=True)
        check("S11 C# 判讀第 3 層、沒帶 --gap → 離開碼 2、訊息含「補一支」、計劃與帳不動", rc == 2 and "補一支" in err and _sub_state(root) == before,
              f"rc={rc}\n{out[-300:]}\n{err[-600:]}")
        root, fake = _sub_cs_repo()
        roots += [root, fake]
        _sub_put_layer(root, fake, 1)
        rc, out, err = _sub_inproc(root, fake, _SUB_CS_POINT, _SUB_C, parent="S1", gap=None, cs=True)
        e = _sub_last(root)
        check("S11 C# 判讀第 1 層、沒帶 --gap → 寫回;gap spec-missing、gap_via layer、gap_layer 1", rc == 0 and m_parents(root) == {"S3": "S1"}
              and (e.get("gap"), e.get("gap_via"), e.get("gap_layer")) == ("spec-missing", "layer", 1), f"rc={rc}\n{out[-300:]}\n{err[-600:]}\n{str(e)[:300]}")
    finally:
        _ck_cleanup(*roots)


def t_sub_clause_compat_gates():
    """[子條款 S8] 工具寫回的子條款跟既有機制相容:條款列認成綁了測試的定義行、預期值表把它算成要有一列的新行為條款、範圍覆蓋讀到抄來的範圍項、
    條款區塊指紋跟寫回前不同;spec-trace 印「上層 S1」、--json 的 parent 是 S1、頂層是 null。判準來源:計劃預期值表 S8 列
    (〈範圍〉2、8;高風險測試證據加嚴與條款回指範圍兩份計劃)。翻紅釘:spec-trace 不算上層 → 上層兩條紅;子條款不抄範圍回指 → scope 那條紅。"""
    import json as _j
    m = _load_lumos_inproc()
    roots = []
    try:
        clauses = ("- [S1] 當使用者開啟頁面,系統 應 顯示輸入框 [test:alphaCase] [scope:1]\n- [S2] 當沒有結果,系統 應 顯示空狀態 [test:bravoCase] [scope:1]\n"
                   "\n## 範圍\n\n1. 比較用全等:內容一樣但不是同一個實例時判成不同。\n")
        root, fake = _ck_repo(1, {"alphaCase": {"kill": [1]}}, clauses=clauses)
        roots += [root, fake]
        before = _sub_plan(root)
        r = _sub_sr(root, fake, "--point", _ck_loc(1), "--parent", "S1", "--gap", "spec-missing")
        after = _sub_plan(root)
        rows = {x["id"]: x for x in m._clause_rows_noindex(after)}
        check("S8 前置:寫回成 S1 底下的 S3(抄 [scope:1])", r.returncode == 0 and f"  - [S3] {_SUB_C} [test:alphaCase] [scope:1]" in after.split("\n"),
              f"rc={r.returncode} {r.stderr[-500:]}")
        check("S8 條款列把它認成綁了測試的定義行(refs 是那支測試)、範圍回指是 [1]", rows.get("S3", {}).get("refs") == ["alphaCase"]
              and list(rows.get("S3", {}).get("scope") or []) == [1], str(rows.get("S3")))
        check("S8 預期值表的新行為條款集合含 S3", "S3" in m._expected_clause_sets(after)[0], str(m._expected_clause_sets(after)))

        def block(text):
            b, _err = m._clause_bindings_for(m.Env(Path(root) / _KSP_V), text)
            return m._clause_block_sha(text, b, [])
        check("S8 條款區塊指紋跟寫回前不同", block(before) != block(after) and block(before) == block(before), f"{block(before)} {block(after)}")

        def trace(*a):
            return subprocess.run([sys.executable, GRAPHCTL, "--vault", str(Path(root) / _KSP_V), "spec-trace", _SUB_P, *a], cwd=root, capture_output=True, text=True)
        t = trace("--json")
        try:
            b = _j.loads(t.stdout).get("bindings") or {}
        except ValueError:
            b = {}
        check("S8 spec-trace --json:S3 綁了、parent 是 S1,S1 的 parent 是 null(鍵要在)", b.get("S3", {}).get("state") == "bound" and b.get("S3", {}).get("parent") == "S1"
              and "parent" in b.get("S1", {}) and b["S1"]["parent"] is None, t.stdout[:600] + t.stderr[-300:])
        t = trace()
        s3 = next((ln for ln in t.stdout.splitlines() if "[S3]" in ln), "")
        s1 = next((ln for ln in t.stdout.splitlines() if "[S1]" in ln), "")
        check("S8 spec-trace 文字:S3 那一行印「上層 S1」、S1 那一行不印上層", "上層 S1" in s3 and "上層" not in s1, t.stdout[:600])
    finally:
        _ck_cleanup(*roots)


def t_gov_stats_choice_sub_clause():
    """[子條款 S9] gov --stats 選擇點段多一行「選擇點人裁寫回」:子條款、頂層、重用、舊事件各幾筆,需求缺口來源是判讀還是人裁定(含待複核、跟判讀不同、
    沒有判讀、AI 代跑);同時間同條款不同 point 的兩筆各算一筆;沒有帶 point 的人裁事件不印;新欄位型別不對的帳行整行略過。
    判準來源:計劃預期值表 S9 列(〈範圍〉7;使用者 2026-12-11 第四題:AI 代跑由旗標蓋過判讀的筆數單獨統計)。
    翻紅釘:去重鑑別子不加 point → 「重用既有條款 2」紅;AI 代跑不分開數 → 整句紅;型別表不登記 → 略過那條紅。"""
    import json as _j
    import shutil

    def sr(i, ts="2026-12-11T10:00:00", cid=None, **kw):
        return _j.dumps({"ts": ts, "commit": "c", "gate": "situation-rule", "kind": "situation-rule", "hard": False, "nodes": [], "note": f"人裁寫回 {i}",
                         "point": f"app/A.kt:{i}", "plan": "Projects/選擇_計劃.md", "clause_id": cid or f"S{i}", "origin": "human", "consent": "好", **kw},
                        ensure_ascii=False) + "\n"
    ck = _j.dumps({"ts": "2026-12-11T10:00:00", "commit": "c", "gate": "choice-kill", "kind": "choice-kill", "hard": False, "nodes": [], "note": "x", "token": "t1",
                   "file": _CHOICE_MAIN, "fp": "k1", "row": "C-7", "verdict": "killed", "attempt": 1, "via": "run", "killing_test": "kotlin-junit:alphaCase",
                   "reason": "", "tests_sha": "t"}, ensure_ascii=False) + "\n"

    def stats(lines):
        root, vault = _stats_fixture("gctl-subst-", lines)
        try:
            out = run(vault, "gov", "--since", "9999", "--stats", expect_rc=0).stdout
            return next((ln.strip() for ln in out.splitlines() if "選擇點人裁寫回" in ln), ""), out
        finally:
            shutil.rmtree(root, ignore_errors=True)
    eight = [sr(1, parent_via="reach", parent="S1", gap="spec-missing", gap_via="layer", gap_layer=1, gap_pending=False),
             sr(2, parent_via="flag", parent="S1", parent_listed=None, gap="spec-missing", gap_via="flag", gap_layer=3, gap_pending=False, origin="ai"),
             sr(3, parent_via="none-flag", gap="spec-missing", gap_via="flag", gap_layer=None),
             sr(4, parent_via="no-reach", gap="body-only", gap_via="layer", gap_layer=2, gap_pending=True),
             sr(5, parent_via="scope", parent="S1", gap="spec-missing", gap_via="layer", gap_layer=1, gap_pending=False, origin="ai"),
             sr(6, parent_via="no-scope", gap="body-only", gap_via="flag", gap_layer=2, gap_pending=False, origin="ai"),
             sr(7, parent_via="existing"), sr(8)]
    line, out = stats([ck, *eight])
    want = ("選擇點人裁寫回 8 筆:子條款 3(覆蓋回指自動帶 1、範圍自動帶 1、人指定 1)、頂層 3(明講 none 1、沒有覆蓋回指 1、沒有範圍候選 1)、重用既有條款 1、"
            "沒有來源欄的舊事件 1;需求缺口來源:判讀 3(其中待複核 1)、人裁定 3(其中跟判讀的層不同 1、沒有判讀 1、AI 代跑 2)")
    check("S9 八筆各一種來源 → 印出條款裡那一整句", line == want, line or out[-900:])
    line, out = stats([ck, sr(1, parent_via="flag", parent="S1", gap="spec-missing", gap_via="flag", gap_layer=3),
                       sr(2, parent_via="flag", parent="S1", gap="spec-missing", gap_via="flag", gap_layer=2),
                       sr(3, parent_via="flag", parent="S1", gap="body-only", gap_via="flag", gap_layer=2),
                       sr(4, parent_via="flag", parent="S1", gap="spec-missing", gap_via="layer", gap_layer=1, gap_pending=False, origin="ai")])
    check("S9 三筆人裁定各有判讀(兩筆跟判讀的層不同、一筆相同)加一筆 AI 代跑但來源是判讀 → 「人裁定 3(其中跟判讀的層不同 2、沒有判讀 0、AI 代跑 0)」"
          "(代碼審 r1 測試席 F2:比較式反過來是 1、一律算不同是 3、AI 代跑連判讀來源也數是 1)",
          "判讀 1(其中待複核 0)、人裁定 3(其中跟判讀的層不同 2、沒有判讀 0、AI 代跑 0)" in line, line or out[-900:])
    line, out = stats([ck, sr(1, cid="S3", parent_via="existing"), sr(2, cid="S3", parent_via="existing")])
    check("S9 同一個時間、同一個條款編號、不同 point 的兩筆重用事件 → 算成兩筆", "選擇點人裁寫回 2 筆" in line and "重用既有條款 2" in line, line or out[-900:])
    line, out = stats([ck])
    check("S9 帳上沒有帶 point 的人裁事件 → 不印這一行", line == "" and "改動選擇點" in out, out[-600:])
    line, out = stats([ck, sr(1, parent_via="flag", parent_listed="yes"), sr(2, parent_via="reach", gap_layer="3"), sr(3, parent_via="reach", gap_pending="no"),
                       sr(4, parent_via="reach")])
    check("S9 parent_listed、gap_layer、gap_pending 是字串的三行整行被讀帳略過(只剩一筆)", "選擇點人裁寫回 1 筆" in line, line or out[-900:])


def t_choice_survivor_hints_mention_parent():
    """[子條款 S10] 存活第 1、2 層的處置句、choice-kill 存活收尾句、situation-rule --help、手冊兩列都提到 --parent;--help 有〈需求缺口〉一節而且講到
    不帶 --parent 的行為改變;第 3、4 層的處置句不提寫回;清單項的認法跟共用的清單項正則一致。判準來源:計劃預期值表 S10 列
    (〈範圍〉1、9;使用者 2026-12-11 第三題:行為改變要寫進計劃與說明文件)。翻紅釘:處置句沒同步 → 那一句紅;_list_item_col 自己另寫一套記號 → 九個樣本那條紅。"""
    import io
    import contextlib
    m = _load_lumos_inproc()
    fix = m._CHOICE_PUSH_FIX
    check("S10 推送前「存活·第1層」「存活·第2層」兩句都提到 --parent", "--parent" in fix["存活·第1層"] and "--parent" in fix["存活·第2層"], str(fix)[:600])
    check("S10 「存活·第3層」「存活·第4層」兩句不含 situation-rule", "situation-rule" not in fix["存活·第3層"] and "situation-rule" not in fix["存活·第4層"])
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        m._choice_kill_surv_hint(True)
    check("S10 choice-kill 存活收尾那一句提到 --parent 與需求缺口", "--parent" in buf.getvalue() and "需求缺口" in buf.getvalue(), buf.getvalue())
    r = subprocess.run([sys.executable, GRAPHCTL, "situation-rule", "--help"], capture_output=True, text=True)
    check("S10 situation-rule --help 提到 --parent、--gap,有〈需求缺口〉一節,講到「不再一律寫成最後一條」與 AI 代跑單獨統計", r.returncode == 0
          and all(w in r.stdout for w in ("--parent", "--gap", "〈需求缺口〉", "不再一律寫成最後一條", "單獨統計")), r.stdout[-900:])
    check("S10 使用時機說明(HELP_WHEN)的 choice-kill 與 situation-rule 兩條提到 --parent", "--parent" in m.HELP_WHEN["choice-kill"]
          and "--parent" in m.HELP_WHEN["situation-rule"])
    doc = (Path(GRAPHCTL).resolve().parent.parent / "skills" / "lumos-project-notes" / "commands" / "06-代碼審與推送.md").read_text(encoding="utf-8")
    rows = {k: next((ln for ln in doc.splitlines() if ln.startswith(k)), "") for k in ("| 「選擇點存活:規格沒寫", "| 「推送被『選擇點 N 行沒有有效處置』擋下」")}
    check("S10 手冊選擇點存活那一列與推送被擋下那一列都提到 --parent", all("--parent" in v for v in rows.values()), str({k: v[:120] for k, v in rows.items()}))
    samples = ("- x", "* x", "+ x", "1. x", "1) x", "123456789. x", "1234567890. x", "-x", "1.x")
    got = [(m._list_item_col(x) is not None, bool(m._LIST_ITEM_RE.match(x))) for x in samples]
    check("S10 九個清單記號樣本:_list_item_col 的是或不是跟 _LIST_ITEM_RE 相同(前六個是、後三個不是)", [a for a, _b in got] == [b for _a, b in got]
          == [True] * 6 + [False] * 3, str(got))


def t_choice_exemptions():
    """[改動選擇點 S21 不涉推送閘的那半] 計劃日期早於生效日、專案沒有 kotlin-junit 平台 → 不要求,而且不需要 ast-grep 就判得出來;
    改到的行只有乾節點(log)→ 沒有要處置的行。推送前那一道那半在 _ckp_exemptions_push(第三段)。判準來源:計劃預期值表 S21 三列。
    翻紅釘:先掃描再判 → 掃描被呼叫那條紅;生效日不看 → 早於生效日那條紅。"""
    m = _load_lumos_inproc()
    roots = []
    saved_scan, saved_env = m._choice_scan, dict(_os_mod.environ)

    def boom(*_a, **_k):
        raise AssertionError("不該掃描(不需要 ast-grep 就判得出來)")
    m._choice_scan = boom
    try:
        root, fake = _ck_repo(1, {"alphaCase": {}})
        roots += [root, fake]
        rng, sha = f"{_lens_sha(root, 'main')}..{_lens_sha(root, 'HEAD')}", _lens_sha(root, "HEAD")
        _os_mod.environ["LUMOS_CHOICE_SINCE"] = "9999-12-31"
        need, why = m._choice_requirement(Path(root), rng, sha)
        check("S21 計劃日期早於生效日、PATH 沒有 ast-grep → 不要求、沒掃描", need is False and "生效日" in why, why)
        _os_mod.environ["LUMOS_CHOICE_SINCE"] = "2000-01-01"
        need, why = m._choice_requirement(Path(root), rng, sha)
        check("S21 ★對照★ 生效日在計劃日期之前 → 要求(之後才掃描)", need is True, why)
        r2, f2 = _ck_repo(1, {"alphaCase": {}}, config={"test_profile": "python", "test": {"run_cmd": "true"}})
        roots += [r2, f2]
        need, why = m._choice_requirement(Path(r2), f"{_lens_sha(r2, 'main')}..{_lens_sha(r2, 'HEAD')}", _lens_sha(r2, "HEAD"))
        check("S21 專案只有 python 平台 → 不要求", need is False and "kotlin-junit" in why, why)
    finally:
        m._choice_scan = saved_scan
        _os_mod.environ.clear()
        _os_mod.environ.update(saved_env)
        _ck_cleanup(*roots)
    _m, tables = _choice_tables_ip()
    src = _choice_wrap("        Timber.d(\"n=\" + (a > b))\n")
    h = _choice_hit(src, "C-1", "a > b", mv={"A": "a", "B": "b"})
    arid = _choice_hit(src, "A-1", "Timber.d(\"n=\" + (a > b))")
    got = m._choice_file_points(_CHOICE_MAIN, src, [5], {"choice": [h], "arid": [(arid["s"], arid["e"])], "error": []}, tables)
    check("S21 改動只有 log(import 行本來就不算改到的行)→ 沒有要處置的行", not m._choice_needs_disposition(got) and got and got[0]["status"] == "arid",
          str(got)[:300])
    _ckp_exemptions_push()   # 推送前那一道那半(第三段)


def _lens_sha(root, rev):
    return subprocess.run(["git", "rev-parse", rev], cwd=root, capture_output=True, text=True).stdout.strip()


def t_spec_gate_push_choice_catalog_change():
    """[改動選擇點 S24 不涉推送閘的那半] 有效處置以 (檔, 行指紋) 為鍵:型錄改了讓同一行挑到另一個壞法,原本的 killed 照算;計劃改成 done 而殺掉它的
    測試仍被條款綁著 → 不算過期;條款拿掉那支測試才過期。推送前那一道那半在 _ckp_catalog_change_push(第三段)。判準來源:計劃預期值表 S24 兩列。
    翻紅釘:鍵帶列號或 new_sha → 型錄改了那條紅;過期只看進行中計劃 → done 那條紅。"""
    m = _load_lumos_inproc()
    ev = {"gate": "choice-kill", "kind": "choice-kill", "file": _CHOICE_MAIN, "fp": "0123456789abcdef", "row": "C-1", "new_sha": "a" * 16,
          "verdict": "killed", "killing_test": "alphaCase"}
    idx = m._choice_ledger_index([ev])
    line = {"file": _CHOICE_MAIN, "line": 5, "fp": "0123456789abcdef", "status": "mutant",
            "mutant": {"row": "C-28", "identity": {"new_sha": "b" * 16}}}
    todo, carried, done, _nu = m._choice_kill_pick({"lines": [line]}, idx, set(), {"alphaCase"}, "x", None)
    check("S24 那一行原本 killed(挑到 ROR),型錄改了讓它挑到 API → 照舊算有效處置", (todo, carried, done) == ([], {}, 1), f"{todo} {carried} {done}")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ck24-"))
    try:
        v = tmp / "v"
        (v / "Projects").mkdir(parents=True)
        (v / "Projects" / "選擇_計劃.md").write_text(_CK_PLAN.format(status="done", clauses=_CK_CLAUSES), encoding="utf-8")
        bound = m._choice_bound_names(m._choice_plan_refs(m.Env(v), {}, "k"), "k", lambda p, n: True)
        check("S24 計劃改成 done、killing_test 仍被那份計劃的條款綁著 → 不算過期", m._choice_disposition(idx[(_CHOICE_MAIN, ev["fp"])], False, bound) == "killed",
              str(bound))
        (v / "Projects" / "選擇_計劃.md").write_text(_CK_PLAN.format(status="done", clauses="- [S2] 當沒有結果,系統 應 顯示空狀態 [test:bravoCase]\n"),
                                                    encoding="utf-8")
        bound = m._choice_bound_names(m._choice_plan_refs(m.Env(v), {}, "k"), "k", lambda p, n: True)
        check("S24 ★對照★ 條款不再綁 alphaCase → 過期", m._choice_disposition(idx[(_CHOICE_MAIN, ev["fp"])], False, bound) == "stale", str(bound))
    finally:
        _ck_cleanup(tmp)
    _ckp_catalog_change_push()   # 推送前那一道那半(第三段)
