# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_111_spec_gate:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 條款回指範圍(Projects/條款回指範圍_計劃):條款寫 [scope:N] 回指範圍項、規格閘與推送前的範圍覆蓋、spec-trace 範圍欄、選擇點範圍提示 ──
def _scope_since(day):
    """測試期間把範圍覆蓋的生效日改成 day(總開關預設 9999,既有測試停在生效前),跑完還原。"""
    import functools

    def deco(fn):
        @functools.wraps(fn)
        def _w(*a, **k):
            old = _os_mod.environ.get("LUMOS_SCOPE_COVER_SINCE")
            _os_mod.environ["LUMOS_SCOPE_COVER_SINCE"] = day
            try:
                return fn(*a, **k)
            finally:
                if old is None:
                    _os_mod.environ.pop("LUMOS_SCOPE_COVER_SINCE", None)
                else:
                    _os_mod.environ["LUMOS_SCOPE_COVER_SINCE"] = old
        return _w
    return deco


def _scp_plan(scope=None, clauses=(), status="doing", created=_SG_CREATED, before=(), after=()):
    """一份風險高(沒有已排除行)的計劃:before 段、〈範圍〉(scope=None 就沒有這一節)、after 段、〈驗收條款〉、回退。"""
    body = ["# 甲", ""] + list(before)
    if scope is not None:
        body += ["## 範圍", ""] + list(scope) + [""]
    body += list(after) + ["## 驗收條款", ""] + list(clauses) + [""]
    return "---\ntype: project\nstatus: " + status + "\n" + created + "---\n" + "\n".join(body) + _SG_ROLLBACK


def _scp_cl(i, scope=None, test="t_red"):
    """第 i 條條款定義行;scope 給了就在行尾接 [scope:<scope>]。"""
    return f"- [S{i}] 當第 {i} 種輸入,系統應做第 {i} 件事 [test:{test}]" + (f" [scope:{scope}]" if scope is not None else "")


def _scp_repo(name):
    return _mk_spec_gate_repo(mkvault().parent.parent / name)


def _scp_gate(kg, text, node="甲"):
    """寫計劃、在行程內跑規格閘(--no-run)→ (rc, 輸出)。"""
    (kg / "Projects" / f"{node}_計劃.md").write_text(text, encoding="utf-8")
    return _psrc_gate(kg, f"Projects/{node}_計劃")


def _scp_head(out):
    """規格閘輸出裡「範圍覆蓋:」主判定那一行(第一行)。"""
    return next((ln for ln in out.splitlines() if ln.startswith("[spec-gate] 範圍覆蓋:")), "")


def _scp_lineno(text, needle):
    """needle 在 text 第幾行(1 起算;測試自己數,不呼叫被測函式)。"""
    return next(i for i, ln in enumerate(text.split("\n"), 1) if needle in ln)


def t_scope_marker_parsed_and_stripped():
    """[S1] 條款定義行的 [scope:2] → spec-trace --json 那條綁定 scope [2];[scope:1,3] → [1, 3];續行的不算、反引號裡的不讀;
    條款正文、條款雜湊(標記在句尾與句中)、條款區塊指紋、選擇點存活判讀依據指紋(四層)跟沒寫標記時相同(範圍項補 [noclause:] 也一樣);
    範圍項補 [[Systems/X]](X 帶 risk/ 標籤)時條款區塊指紋會變(不在保證內)。判準來源:計劃預期值表 S1 七列。
    翻紅釘:_clause_body_of 不剝 → 正文與雜湊那兩條紅;_choice_plan_view 不剝 → 判讀依據那條紅;_choice_plan_sections 不剝 → 同一條紅。"""
    print("t_scope_marker_parsed_and_stripped")
    import json as _j
    m = _load_lumos_inproc()
    d, kg = _scp_repo("scp1")

    def plan(mark, nomark, link=""):
        return _scp_plan(["1. 甲事", "2. 乙事" + nomark + link],
                         ["- [S1] 當 x,應 y [test:t_red]" + mark, "- [S2] 當 z,應 w [test:t_green]" + (" [scope:1,3]" if mark else ""),
                          "- [S3] 當 u,應 v [test:t_red]", "  續行補一句" + (" [scope:2]" if mark else ""),
                          "- [S4] 當寫了 `[scope:9]`,應 照讀 [test:t_red]" + mark])
    tagged, plain = plan(" [scope:2]", " [noclause:只改文件]"), plan("", "")
    (kg / "Projects" / "甲_計劃.md").write_text(tagged, encoding="utf-8")
    r = run(kg, "spec-trace", "Projects/甲_計劃", "--json")
    try:
        bind = _j.loads(r.stdout).get("bindings") or {}
    except ValueError:
        bind = {}
    got = {k: v.get("scope") for k, v in bind.items()}
    check("S1 定義行 [scope:2] → scope [2]", got.get("S1") == [2], f"{got}\n{r.stdout[-400:]}{r.stderr[-400:]}")
    check("S1 [scope:1,3] → scope [1, 3]", got.get("S2") == [1, 3], str(got))
    check("S1 [scope:2] 寫在定義行底下的縮排續行 → scope []", got.get("S3") == [], str(got))
    check("S1 反引號裡的 [scope:9] 不讀、只認裸的 [scope:2] → [2]", got.get("S4") == [2], str(got))
    a, b = "- [S1] 當 x,應 y [test:t_a] [scope:2]", "- [S1] 當 x,應 y [test:t_a]"
    check("S1 _clause_body_of 不含 scope、跟沒寫標記時同字", "scope" not in m._clause_body_of(a) and m._clause_body_of(a) == "當 x,應 y",
          m._clause_body_of(a))
    check("S1 條款雜湊(標記在句尾)跟沒寫標記時相同", m._clause_sha(a) == m._clause_sha(b))
    # 代碼審 r5 擴充變異補的:出處本文(keep_code=True)也剝行首前綴與 [S1];沒有行首前綴的行照剝 [test:]、全形冒號的 [manual：]、[keeps]
    got = m._clause_body_of("- [S1] 當 `x`,應 y [test:t_a] [scope:2]", keep_code=True)
    check("S1 _clause_body_of(keep_code=True) → 當 `x`,應 y", got == "當 `x`,應 y", repr(got))
    got = m._clause_body_of("當 x [test:t_a] [manual：看一下] [keeps]")
    check("S1 _clause_body_of 沒有行首前綴 → 當 x", got == "當 x", repr(got))
    got = m._clause_body_of("- [S1] 當 `x`,應 y [test:t_a]")
    check("S1 _clause_body_of(預設)剝掉反引號那一段 → 當 ,應 y", got == "當 ,應 y", repr(got))
    # 代碼審 r5 擴充變異補的:沒寫新標記的計劃,條款區塊指紋與條款雜湊跟改動前的版本(a6074273a)逐字相同——預期值是用那一版算出來釘死的
    pin = ("---\ntype: project\nstatus: doing\n---\n# 甲\n\n## 驗收條款\n\n- [S2] 當 z , 應 w [test:t_b]\n- [S10] 當 `x` [keeps],應 y [test:t_a]\n"
           "- [S1] 當 u,應 v [manual:手動看一次畫面]\n")
    got = m._clause_block_sha(pin, [x for x in m.clause_bindings(pin, {}, None, lambda _p: set(), lambda _p: "") if x.get("defined")], [])
    check("S1 條款區塊指紋跟改動前版本相同(釘 a6074273a 算的值)", got == "02b8307e16bcf4f9200f3c0da63823ac478b3da6004f51194f86d1f02daa5744", got)
    got = m._clause_sha("- [S2] 當 z , 應 w [test:t_b]")
    check("S1 條款雜湊跟改動前版本相同(釘 a6074273a 算的值)", got == "953a156250814fa3fadb95b0c5fe7fef8b8d3e5c20567ddae2555a19238741a7", got)
    check("S1 條款雜湊(標記在句中,連前面空白一起剝)跟沒寫標記的同一行相同",
          m._clause_sha("- [S1] 當 x [scope:2] ,應 y [test:t_a]") == m._clause_sha("- [S1] 當 x ,應 y [test:t_a]"))

    def rows(t):
        return [x for x in m.clause_bindings(t, {}, None, lambda _p: set(), lambda _p: "") if x.get("defined")]
    check("S1 條款區塊指紋跟沒寫標記時相同", m._clause_block_sha(tagged, rows(tagged), []) == m._clause_block_sha(plain, rows(plain), []))
    tidx = m._platform_test_index(d)
    P = "Projects/甲_計劃.md"

    def deps(t):
        ctx = m._ChoiceLayerCtx(lambda _p: t, lambda _r: None, tidx)
        v = m._choice_plan_view(t, tidx)
        return ([v["clauses"], v["block"], v["all"], v["sections"]]
                + [m._choice_layer_deps(n, [{"plan": P, "where": "S1"}] if n == 3 else [{"plan": P, "where": "〈範圍〉"}], [P], ctx) for n in (1, 2, 3, 4)])
    check("S1 只在條款行補 [scope:]、範圍項補 [noclause:] → 存活判讀依據指紋(四層)與計劃視圖都不變", deps(tagged) == deps(plain),
          repr(deps(tagged)[0])[:300] + "\n" + repr(deps(plain)[0])[:300])
    # 補 [[Systems/X]](X 帶 risk/ 標籤)不在保證內:門的訊號 2 與條款區塊指紋的 link 行跟著變
    (kg / "Systems").mkdir(exist_ok=True)
    (kg / "Systems" / "X.md").write_text("---\ntype: system\nstatus: doing\ntags:\n  - risk/money\n---\n# X\n", encoding="utf-8")
    shas = []
    for t in (plain, plan("", "", " [[Systems/X]]")):
        (kg / "Projects" / "甲_計劃.md").write_text(t, encoding="utf-8")
        env = m.Env(kg)
        j = m._door_judge(env, env.notes.get(P), t)
        shas.append((m._clause_block_sha(t, rows(t), j["linked"], j["exclusions"]), j["linked"]))
    check("S1 範圍項補 [[Systems/X]](risk/ 標籤)→ 條款區塊指紋改變、門的連結訊號多了 X", shas[0][0] != shas[1][0] and shas[1][1] == [("Systems/X", "risk/money")],
          repr(shas)[:400])

    # 代碼審 r1 C1:標題形式條款(### [S1] …)的節名也剝標記,補 [scope:]/[noclause:] 不動正文段與 all/block
    h0 = "---\ntype: project\n---\n# 甲\n\n## 設計\n\n### [S1] 當 x,應 y [test:t_red]\n說明一句\n"
    h1 = h0.replace("[test:t_red]", "[test:t_red] [scope:1] [noclause:只改文件]")
    check("S1 標題形式條款補 [scope:1]、[noclause:] → _choice_plan_sections 逐字相同(代碼審 r1 C1)",
          h1 != h0 and m._choice_plan_sections(h1) == m._choice_plan_sections(h0), repr(m._choice_plan_sections(h1))[:300])
    hv0, hv1 = m._choice_plan_view(h0, tidx), m._choice_plan_view(h1, tidx)
    check("S1 標題形式條款補標 → 計劃視圖 all、block 逐字相同(代碼審 r1 C1)", (hv1["all"], hv1["block"]) == (hv0["all"], hv0["block"]),
          repr(hv1["all"])[:300])


def t_scope_marks_strip_rule():
    """[S15] 共用剝除:行尾一格空白再加標記、標記在句中、句首、跟著全形冒號 → 跟沒寫標記的同一行逐字相同;反引號裡的不剝、改字 _clause_sha 跟著變;
    沒收尾的 [scope:2 後面接 [test:t_a] → 不吞掉 [test:t_a]、照樣綁到 t_a;範圍項補 [noclause:] 後 _choice_plan_sections 收到的正文段不變。
    判準來源:計劃〈用詞〉標記剝除的例子、預期值表 S15 三列。翻紅釘:不連前面空白一起剝 → 第一條紅;反引號裡也剝 → 反引號那兩條紅;值跨方括號 → 沒收尾那條紅。"""
    print("t_scope_marks_strip_rule")
    m = _load_lumos_inproc()
    cases = [("3. 驗收 補測試 [noclause:只改文件]", "3. 驗收 補測試"),
             ("**文件** [noclause:只改措辭]:Systems/X", "**文件**:Systems/X"),
             ("- [S1] 當 x [scope:2] ,應 y", "- [S1] 當 x ,應 y"),
             ("- [S1] 當 x,應 y [scope:2]。", "- [S1] 當 x,應 y。"),
             ("[scope:2] 當 x", "當 x"),
             ("  [noclause:只改文件] 子項", "  子項"),
             ("a [scope:2]b", "a b"),
             ("甲\t[scope：1，3]", "甲"),
             ("寫了 `[scope:9]` 與 [scope:2]", "寫了 `[scope:9]` 與"),
             ("沒有標記的一行 [test:t_a]", "沒有標記的一行 [test:t_a]")]
    for src, want in cases:
        got = m._scope_marks_strip(src)
        check(f"S15 剝除 {src!r} → {want!r}", got == want, repr(got))
    c9 = "- [S3] 當條款寫 `[scope:9]`,應 列出 [test:t_a]"
    c8 = c9.replace("[scope:9]", "[scope:8]")
    check("S15 反引號裡的 [scope:9] 改成 [scope:8] → _clause_sha 改變", m._clause_sha(c9) != m._clause_sha(c8))
    check("S15 _clause_body_of(keep_code=True) 保留反引號裡的原文", "`[scope:9]`" in m._clause_body_of(c9, keep_code=True), m._clause_body_of(c9, keep_code=True))
    un = "- [S1] 當 x,應 y [scope:2 [test:t_a]"
    rows = m._clause_rows_noindex("# 甲\n\n" + un + "\n")
    check("S15 沒收尾的 [scope:2 → 剝完的行照樣有 [test:t_a]", "[test:t_a]" in m._scope_marks_strip(un), m._scope_marks_strip(un))
    check("S15 沒收尾的 [scope:2 → 照樣綁到 t_a、不算合格的範圍回指", len(rows) == 1 and rows[0]["refs"] == ["t_a"] and rows[0]["scope"] == [] and rows[0]["scope_bad"] == [],
          repr(rows)[:300])
    t0 = _scp_plan(["1. 甲事", "2. 乙事", "3. 驗收 補測試"], [_scp_cl(1)])
    t1 = t0.replace("3. 驗收 補測試", "3. 驗收 補測試 [noclause:只改文件]")
    check("S15 範圍項行尾補 [noclause:只改文件] → _choice_plan_sections 收到的正文段逐字相同",
          m._choice_plan_sections(t1) == m._choice_plan_sections(t0) and t1 != t0, repr(m._choice_plan_sections(t1))[:300])

    # 代碼審 r1 G1/E3/R1/C3:改成線性寫法後,多個標記、標記後緊接字、反引號交錯的剝法照舊(預期值照〈用詞〉標記剝除的規則手算)
    for src, want in (("a [scope:1]b [scope:2] c", "a b c"), ("`c` [scope:1] `d` [scope:2]", "`c` `d`"),
                      ("[scope:1] [noclause:只改文件] 甲", "甲"), ("甲 [scope:1] [scope:2]", "甲"), ("甲 [scope:1]\u3000乙", "甲\u3000乙")):
        got = m._scope_marks_strip(src)
        check(f"S15 多標記剝除 {src!r} → {want!r}", got == want, repr(got))

    # 代碼審 r3 I5:圍欄裡的 [scope:] 不剝(圍欄裡是範例,正文段照原文)
    fence = _scp_plan(["1. 甲事"], [_scp_cl(1, 1)], after=["## 設計", "", "```", "- [S1] 當 x,應 y [test:t_a] [scope:2]", "```", ""])
    secs = dict(m._choice_plan_sections(fence))
    check("S15 圍欄裡的 [scope:2] 不剝(代碼審 r3 I5)", "- [S1] 當 x,應 y [test:t_a] [scope:2]" in secs.get("〈設計〉", ""), repr(secs)[:400])

    # 代碼審 r3 機械式變異補的(預期值照〈用詞〉標記剝除手算):行首標記吃掉後面空白之後,後面的正文不再被吃
    got = m._scope_marks_strip("[scope:1] a [scope:2] b")
    check("S15 [scope:1] a [scope:2] b → a b(行首吃空白只吃一次)", got == "a b", repr(got))
    # 代碼審 r5 擴充變異補的:免條款的值跟範圍回指一樣不跨方括號
    check("S15 [noclause:只改 [keeps] 沒收尾 → 不是免條款標記(值不跨 [)", m._scope_mark_spans("甲 [noclause:只改 [keeps]") == [], repr(m._scope_mark_spans("甲 [noclause:只改 [keeps]")))
    got = m._scope_marks_strip("甲 [noclause:只改文件] 乙]")
    check("S15 免條款標記到第一個 ] 為止(後面的 ] 不算)→ 甲 乙]", got == "甲 乙]", repr(got))
    small = "---\ntype: project\n---\n# 甲\n\n## 範圍\n\n1. 甲事 [noclause:只改文件]\n\n## 設計\n\n```\nx [scope:2]\n```\n正文一句\n"
    got = m._choice_plan_sections(small)
    small = small + "\n# 附錄\n\n附錄一句\n"
    got = m._choice_plan_sections(small)
    check("S15 _choice_plan_sections 逐字:範圍項剝掉免條款、圍欄裡的範例照原文、二級節之後的一級標題底下編成〈前言〉#2",
          got == [("〈範圍〉", "1. 甲事"), ("〈設計〉", "```\nx [scope:2]\n```\n正文一句"), ("〈前言〉#2", "附錄一句")], repr(got))
    # 代碼審 r5 擴充變異補的(_choice_plan_sections 整支在變異範圍內;預期值照它的段名規則手寫):開頭欄位緊接的前言、子標題段名以「/」接、審計修正紀錄節不算正文
    t = "---\ntype: project\n---\n前言一句\n## 設計\n\n### 子節\n內文一句\n\n## 審計修正紀錄\n\n- r1 一句\n"
    got = m._choice_plan_sections(t)
    check("S15 _choice_plan_sections:前言緊接開頭欄位、〈設計〉/〈子節〉、審計修正紀錄不算", got == [("〈前言〉", "前言一句"), ("〈設計〉/〈子節〉", "內文一句")], repr(got))


def t_scope_tag_linear_time():
    """[S16] 一行 '[scope:' 重複 40000 次(28 萬字元,沒收尾):剝除、讀回指、找疑似變體、整份範圍覆蓋各在 1 秒內做完。
    判準來源:計劃預期值表 S16。翻紅釘:值的形狀改成可跨方括號的 .*? 加回溯 → 逾時而紅。"""
    print("t_scope_tag_linear_time")
    import time as _t
    m = _load_lumos_inproc()
    line = "[scope:" * 40000
    check("S16 前置:28 萬字元", len(line) == 280000, str(len(line)))
    text = _scp_plan(["1. 甲事 " + line], ["- [S1] 當 x,應 y [test:t_red] " + line])
    for label, fn in (("剝除", lambda: m._scope_marks_strip(line)), ("讀回指", lambda: m._scope_marks_read(line)),
                      ("找疑似變體", lambda: m._scope_mark_variants(line)), ("整份範圍覆蓋", lambda: m._scope_cover(text))):
        t0 = _t.monotonic()
        fn()
        dt = _t.monotonic() - t0
        check(f"S16 {label} 1 秒內做完", dt < 1.0, f"{dt:.2f}s")

    # 代碼審 r1 G1/E3/R1/C3/R2:另外三個形狀(反引號與標記交錯、標記後緊接字、8000 個 ## 做法 節)也要線性
    for label, ln in (("反引號與標記交錯", "`c` [scope:1] " * 20000), ("標記後緊接字", "a [scope:1]b" * 20000)):
        for what, fn in (("剝除", lambda: m._scope_marks_strip(ln)), ("讀回指", lambda: m._scope_marks_read(ln)), ("找疑似變體", lambda: m._scope_mark_variants(ln))):
            t0 = _t.monotonic()
            fn()
            dt = _t.monotonic() - t0
            check(f"S16 {label}:{what} 1 秒內做完", dt < 1.0, f"{dt:.2f}s")
    secs = []
    for i in range(8000):
        secs += ["## 做法", "", f"{i + 1}. 第 {i + 1} 項", ""]
    big = _scp_plan(None, [_scp_cl(1, 1)], after=secs)
    t0 = _t.monotonic()
    cov = m._scope_cover(big)
    dt = _t.monotonic() - t0
    check("S16 8000 個 ## 做法 節:整份範圍覆蓋 1 秒內做完、選第一節", dt < 1.0 and cov["section"] == "## 做法" and len(cov["items"]) == 1, f"{dt:.2f}s")
    kids = _scp_plan(["1. 甲事"] + ["   - 子項 [[Systems/X]]"] * 50000, [_scp_cl(1, 1)])
    t0 = _t.monotonic()
    its = m._scope_items(kids)["items"]
    dt = _t.monotonic() - t0
    check("S16 一項底下 5 萬個子項:讀範圍項 1 秒內做完、子項都收進那一項", dt < 1.0 and len(its) == 1 and its[0]["text"].count("[[Systems/X]]") == 50000, f"{dt:.2f}s")

    # 代碼審 r3 E2、R1:定義行有 [scope:1] 加大量不收尾的 [audit: ,讀回指也要線性
    ln = "- [S1] 當 x,應 y [scope:1] " + "[audit: " * 20000
    t0 = _t.monotonic()
    got = m._scope_marks_read(ln)
    dt = _t.monotonic() - t0
    check("S16 [scope:1] 加 2 萬個不收尾 [audit: :讀回指 1 秒內做完、照讀到 [1]", dt < 1.0 and got == ([1], []), f"{dt:.2f}s {got!r}")


@_scope_since("2000-01-01")
def t_spec_gate_scope_uncovered_item():
    """[S2] 新計劃範圍 1–3、條款只指到 1、2 → 規格閘範圍覆蓋 ✗ 擋、列出範圍項 3 與它第一行;條款全沒標 [scope:]、範圍 1–2 → ✗、列出 1 與 2。
    判準來源:計劃預期值表 S2 兩列。翻紅釘:不擋新計劃 → rc 那條紅;沒有條款回指的範圍項不列 → 列出那條紅。"""
    print("t_spec_gate_scope_uncovered_item")
    d, kg = _scp_repo("scp2")
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. 乙事", "3. 丙事要補測試"], [_scp_cl(1, 1), _scp_cl(2, 2)]))
    check("S2 範圍項 3 沒有條款 → rc 1、範圍覆蓋 ✗", rc == 1 and "範圍覆蓋: ✗" in _scp_head(out), out[-800:])
    check("S2 列出範圍項 3 與第一行", "範圍項 3 沒有條款回指" in out and "丙事要補測試" in out and "範圍項 1 沒有" not in out, out[-800:])
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. 乙事"], [_scp_cl(1), _scp_cl(2)]))
    check("S2 新計劃條款全沒標 [scope:] → ✗、列出範圍項 1 與 2", rc == 1 and "範圍項 1 沒有條款回指" in out and "範圍項 2 沒有條款回指" in out, out[-800:])
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. 乙事", "3. 丙事"], [_scp_cl(1, 1), _scp_cl(2, "2,3")]))
    check("S2 對照:每項都有條款 → ✓、不擋", rc == 0 and "範圍覆蓋: ✓" in _scp_head(out), out[-800:])

    # 代碼審 r3 I3:範圍項唯一的回指寫在 [test:…] 括號裡 → 照判沒條款;I6:列出的是第一行前 40 字
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. 乙事"], [_scp_cl(1, 1), "- [S2] 當第 2 種輸入,系統應做第 2 件事 [test:t_red [scope:2]]"]))
    check("S2 範圍項 2 唯一的回指寫在 [test:] 括號裡 → ✗ 列出範圍項 2(代碼審 r3 I3)", rc == 1 and "範圍項 2 沒有條款回指" in out, out[-600:])
    first = "甲乙丙丁戊己庚辛壬癸" * 5
    rc, out = _scp_gate(kg, _scp_plan(["1. " + first], [_scp_cl(9, 9)]))
    check("S2 列出範圍項第一行的前 40 字(代碼審 r3 I6)", f"「{first[:40]}」" in out and first[:41] not in out, out[-600:])

    # 代碼審 r3 機械式變異補的:擋下時印改法
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. 乙事"], [_scp_cl(1, 1)]))
    check("S2 擋下附改法一行", "    改法:條款定義行補 [scope:N](驗的是範圍第 N 項,可寫 [scope:1,3]);不需要條款的範圍項在那一行寫 [noclause:理由]" in out, out[-600:])

    # 代碼審 r4 E3:範圍項整行只有標記 → 第一行是空字串(不是「1.」)
    m = _load_lumos_inproc()
    its = m._scope_items(_scp_plan(["1. [scope:3]", "2. [noclause:`x`]", "3.  [scope:3] 丙事"], []))["items"]
    check("S2 範圍項整行只有標記 → first 是空字串;標記後還有字 → 只剩那些字(代碼審 r4 E3)", [it["first"] for it in its] == ["", "", "丙事"], repr(its)[:400])
    # 代碼審 r5 C2:原文寫歪的標記(值夾反引號段)不是合格標記,首行引文照留(看得見的字);合格的照剝
    its = m._scope_items(_scp_plan(["1. 登入 [scope:`x`1] 流程", "2. 登入 [scope:1] 流程", "3. 登入 `[scope:2]` 流程"], []))["items"]
    check("S2 範圍項首行:寫歪的 [scope:`x`1] 留下(看得見的字)、合格的 [scope:1] 剝掉、反引號裡的不算(代碼審 r5 C2)",
          [it["first"] for it in its] == ["登入 [scope:1] 流程", "登入 流程", "登入  流程"], repr([it["first"] for it in its]))
    rc, out = _scp_gate(kg, _scp_plan(["1. [scope:3]"], [_scp_cl(1, 9)]))
    check("S2 範圍項整行只有標記 → 列出時第一行印「」", "範圍項 1 沒有條款回指、也沒寫 [noclause:理由]:「」" in out, out[-600:])
    # 代碼審 r4 機械式變異補的:共用判定直接吃沒有條款的計劃,範圍項照樣逐項列為沒有條款(不靠呼叫端先擋掉)
    cov = m._scope_cover(_scp_plan(["1. 甲事", "2. 乙事", "3. 丙事 [noclause:無]"], []))
    check("S2 _scope_cover 對沒有條款的計劃 → 前兩項列沒有條款回指、第 3 項列理由不合格", cov["problems"] == [
        "範圍項 1 沒有條款回指、也沒寫 [noclause:理由]:「甲事」", "範圍項 2 沒有條款回指、也沒寫 [noclause:理由]:「乙事」",
        "範圍項 3 的 [noclause:] 理由不合格(去掉空白至少 4 個字、要有實字):[noclause:無]"], repr(cov["problems"]))


@_scope_since("2000-01-01")
def t_spec_gate_scope_dangling_ref():
    """[S3] 條款 S4 帶 [scope:9]、範圍只有 1–3(其餘都有條款)→ ✗、列出 S4 指到範圍項 9。判準來源:預期值表 S3。翻紅釘:不查指到不存在 → 紅。"""
    print("t_spec_gate_scope_dangling_ref")
    d, kg = _scp_repo("scp3")
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. 乙事", "3. 丙事"], [_scp_cl(1, 1), _scp_cl(2, 2), _scp_cl(3, 3), _scp_cl(4, 9)]))
    check("S3 S4 指到不存在的範圍項 9 → rc 1、✗、列出 S4 與 9", rc == 1 and "範圍覆蓋: ✗" in _scp_head(out) and "條款 S4 指到範圍項 9" in out, out[-800:])


@_scope_since("2099-01-01")
def t_spec_gate_scope_coverage_old_plan_hint():
    """[S4] 舊計劃(created 與第一次進 git 都早於生效日)範圍 3 沒條款 → 範圍覆蓋 ⚠ 一行提醒、不擋、不逐項列 ✗;
    舊計劃所有條款都沒 [scope:] → 只印「條款都還沒標範圍」一行,不逐項列範圍項。判準來源:預期值表 S4 兩列。
    翻紅釘:舊計劃也擋 → rc 那條紅;沒標範圍的舊計劃照樣逐項列 → 第二條紅。"""
    print("t_spec_gate_scope_coverage_old_plan_hint")
    d, kg = _scp_repo("scp4")
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. 乙事", "3. 丙事"], [_scp_cl(1, 1), _scp_cl(2, 2)]))
    head = _scp_head(out)
    check("S4 舊計劃範圍 3 沒條款 → ⚠ 一行提醒(帶舊計劃與範圍項 3)、不擋", rc == 0 and "⚠" in head and "舊計劃" in head and "範圍項 3" in head
          and "✗" not in head, out[-800:])
    check("S4 舊計劃的提醒附改法", "[noclause:" in head and "[scope:" in head, head)
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. 乙事", "3. 丙事"], [_scp_cl(1), _scp_cl(2)]))
    lines = [ln for ln in out.splitlines() if "範圍覆蓋" in ln or "範圍項" in ln]
    check("S4 舊計劃所有條款都沒 [scope:] → 只印「條款都還沒標範圍」一行、不逐項列", rc == 0 and len(lines) == 1 and "條款都還沒標範圍" in lines[0], "\n".join(lines))

    # 代碼審 r2 I2:生效日預設 2026-12-15(清掉環境變數才走得到);覆寫時 stderr 講一次、同值再呼叫不重講
    import io, contextlib
    m = _load_lumos_inproc()
    old = _os_mod.environ.get("LUMOS_SCOPE_COVER_SINCE")
    told = set(m._SCOPE_COVER_SINCE_TOLD)
    m._SCOPE_COVER_SINCE_TOLD.clear()
    outs = []
    try:
        _os_mod.environ.pop("LUMOS_SCOPE_COVER_SINCE", None)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            outs.append((m._scope_cover_since(), err.getvalue()))
        for v in ("2031-02-03", "2031-02-03"):
            _os_mod.environ["LUMOS_SCOPE_COVER_SINCE"] = v
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                outs.append((m._scope_cover_since(), err.getvalue()))
    finally:
        if old is None:
            _os_mod.environ.pop("LUMOS_SCOPE_COVER_SINCE", None)
        else:
            _os_mod.environ["LUMOS_SCOPE_COVER_SINCE"] = old
        m._SCOPE_COVER_SINCE_TOLD.clear()
        m._SCOPE_COVER_SINCE_TOLD.update(told)
    check("S4 沒設環境變數 → 生效日 2026-12-15、不講(代碼審 r2 I2)", outs[0] == ("2026-12-15", ""), repr(outs[0]))
    check("S4 覆寫生效 → stderr 講被覆寫為那個值", outs[1][0] == "2031-02-03" and "範圍覆蓋生效日被環境變數覆寫為 2031-02-03" in outs[1][1], repr(outs[1]))
    check("S4 同一個值第二次不再講", outs[2] == ("2031-02-03", ""), repr(outs[2]))

    # 代碼審 r3 E3:覆寫值只認半形、真的日期;不合格退回預設、stderr 講一次
    outs = []
    old = _os_mod.environ.get("LUMOS_SCOPE_COVER_SINCE")
    told = set(m._SCOPE_COVER_SINCE_TOLD)
    m._SCOPE_COVER_SINCE_TOLD.clear()
    try:
        for v in ("２０２６-１２-１５", "２０２６-１２-１５", "2026-02-30"):
            _os_mod.environ["LUMOS_SCOPE_COVER_SINCE"] = v
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                outs.append((m._scope_cover_since(), err.getvalue()))
    finally:
        if old is None:
            _os_mod.environ.pop("LUMOS_SCOPE_COVER_SINCE", None)
        else:
            _os_mod.environ["LUMOS_SCOPE_COVER_SINCE"] = old
        m._SCOPE_COVER_SINCE_TOLD.clear()
        m._SCOPE_COVER_SINCE_TOLD.update(told)
    check("S4 全形數字的覆寫值 → 不採用、退回 2026-12-15、stderr 講一次(代碼審 r3 E3)", outs[0][0] == "2026-12-15" and "不採用" in outs[0][1]
          and outs[1] == ("2026-12-15", ""), repr(outs[:2]))
    check("S4 不存在的日期 2026-02-30 → 不採用、退回預設", outs[2][0] == "2026-12-15" and "不採用" in outs[2][1], repr(outs[2]))

    # 代碼審 r3 機械式變異補的:舊計劃的提醒
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事"], [_scp_cl(1, "a")]))
    check("S4 只寫了錯的回指也算「有標」→ 列第一處問題、不說還沒標", "舊計劃不擋——條款 S1 的範圍回指寫錯" in _scp_head(out) and "還沒標" not in out, _scp_head(out))
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. 乙事", "3. 丙事"], [_scp_cl(1, 1)]))
    check("S4 兩處問題 → 提醒帶「(另有 1 處)」", "「乙事」(另有 1 處);改法" in _scp_head(out), _scp_head(out))
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. 乙事"], [_scp_cl(1, 1)]))
    check("S4 一處問題 → 不帶「另有」", "「乙事」;改法" in _scp_head(out) and "另有" not in _scp_head(out), _scp_head(out))

    # 代碼審 r4 C1:fromisoformat 認得的別種 ISO 寫法(緊湊日期、週日期、帶時間)也不採用——只認半形 YYYY-MM-DD 逐字
    outs = []
    old = _os_mod.environ.get("LUMOS_SCOPE_COVER_SINCE")
    told = set(m._SCOPE_COVER_SINCE_TOLD)
    m._SCOPE_COVER_SINCE_TOLD.clear()
    try:
        for v in ("20261201", "2026-W01-1", "2026-12-01T00"):
            _os_mod.environ["LUMOS_SCOPE_COVER_SINCE"] = v
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                outs.append((v, m._scope_cover_since(), err.getvalue()))
    finally:
        if old is None:
            _os_mod.environ.pop("LUMOS_SCOPE_COVER_SINCE", None)
        else:
            _os_mod.environ["LUMOS_SCOPE_COVER_SINCE"] = old
        m._SCOPE_COVER_SINCE_TOLD.clear()
        m._SCOPE_COVER_SINCE_TOLD.update(told)
    for v, got, err in outs:
        check(f"S4 覆寫值 {v}(別種 ISO 寫法)→ 不採用、退回 2026-12-15、stderr 有「不採用」(代碼審 r4 C1)", got == "2026-12-15" and "不採用" in err, repr((got, err)))
    # 代碼審 r5 擴充變異補的:環境變數設成跟預設同一天 → 照用、不講「被覆寫」(值沒變就不是覆寫)
    told = set(m._SCOPE_COVER_SINCE_TOLD)
    m._SCOPE_COVER_SINCE_TOLD.clear()
    _os_mod.environ["LUMOS_SCOPE_COVER_SINCE"] = "2026-12-15"
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err):
            got = m._scope_cover_since()
    finally:
        if old is None:
            _os_mod.environ.pop("LUMOS_SCOPE_COVER_SINCE", None)
        else:
            _os_mod.environ["LUMOS_SCOPE_COVER_SINCE"] = old
        m._SCOPE_COVER_SINCE_TOLD.clear()
        m._SCOPE_COVER_SINCE_TOLD.update(told)
    check("S4 覆寫值跟預設同一天(2026-12-15)→ 照用、stderr 不講覆寫", got == "2026-12-15" and err.getvalue() == "", repr((got, err.getvalue())))

    # 代碼審 r4 I1:舊計劃照樣印疑似變體與錯位提醒(提醒不分新舊)
    _os_mod.environ["LUMOS_SCOPE_COVER_SINCE"] = "2099-01-01"
    t = _scp_plan(["1. 甲事", "2. 乙事"], [_scp_cl(1, 1), _scp_cl(2, 2) + " [Scope:2]", "  續行補一句 [scope:2]"])
    rc, out = _scp_gate(kg, t)
    n_def, n_cont = _scp_lineno(t, "[S2]"), _scp_lineno(t, "續行補一句")
    check("S4 舊計劃的 [Scope:2] → 照印 ⚠ 疑似變體(代碼審 r4 I1)", rc == 0 and f"⚠ 第 {n_def} 行:[Scope:2] 像範圍回指但寫歪了,不算數" in out, out[-800:])
    check("S4 舊計劃續行的 [scope:2] → 照印 ⚠ 錯位(代碼審 r4 I1)", f"⚠ 第 {n_cont} 行:[scope:2] 不在條款定義行,不算數" in out, out[-800:])


def t_spec_gate_scope_coverage_not_applicable():
    """[S5] 不適用印 —、不擋:計劃沒有條款定義行;舊計劃只有 ## 範圍、寫成 - 做: 條列(說明看過哪一節);範圍節 6 行頂層非空、只有 1 行 1.;
    _調研.md;剛好一半不算混雜 → 照常判範圍項 1、2(新計劃 2 沒條款 → ✗)。判準來源:預期值表 S5 五列。
    翻紅釘:混雜判成 <= 一半 → 剛好一半那條紅;不是計劃筆記也判 → _調研 那條紅。"""
    print("t_spec_gate_scope_coverage_not_applicable")
    d, kg = _scp_repo("scp5")
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. 乙事"], []))
    check("S5 計劃沒有條款定義行 → —、不擋", "範圍覆蓋: —" in _scp_head(out) and "條款" in _scp_head(out), out[-600:])
    do5 = ["- 做:甲", "- 做:乙", "- 做:丙", "- 不做:丁", "- 不做:戊"]
    rc, out = _scp_gate(kg, _scp_plan(do5, [_scp_cl(1)]))
    check("S5 舊計劃 ## 範圍 全是 - 做: 條列 → —、說明看過 ## 範圍 0/5、不擋", rc == 0 and "範圍覆蓋: —" in _scp_head(out) and "## 範圍 0/5" in _scp_head(out),
          out[-600:])
    mixed = ["前言一句", "1. 甲事", "另一句", "- 做:乙", "- 做:丙", "結語"]
    rc, out = _scp_gate(kg, _scp_plan(mixed, [_scp_cl(1, 1)]))
    check("S5 範圍節 6 行頂層非空、只有 1 行 1. → —(頂層編號不到一半)", rc == 0 and "範圍覆蓋: —" in _scp_head(out) and "## 範圍 1/6" in _scp_head(out), out[-600:])
    (kg / "Projects" / "甲_調研.md").write_text(_scp_plan(["1. 甲事", "2. 乙事"], [_scp_cl(1, 1)]), encoding="utf-8")
    rc, out = _psrc_gate(kg, "Projects/甲_調研")
    check("S5 Projects/x_調研.md → —(不是計劃筆記)", "範圍覆蓋: —" in _scp_head(out) and "不是計劃筆記" in _scp_head(out), out[-600:])
    half = ["1. 甲事", "說明一句", "2. 乙事", "再說明一句"]
    _os_mod.environ["LUMOS_SCOPE_COVER_SINCE"] = "2000-01-01"
    try:
        rc, out = _scp_gate(kg, _scp_plan(half, [_scp_cl(1, 1)]))
    finally:
        _os_mod.environ["LUMOS_SCOPE_COVER_SINCE"] = "9999-12-31"
    check("S5 4 行頂層非空、剛好 2 行編號 → 適用、範圍項 2 沒條款被列出(新計劃 ✗)", rc == 1 and "範圍項 2 沒有條款回指" in out and "範圍項 1 沒有" not in out, out[-600:])

    # 代碼審 r3 機械式變異補的:混雜門檻、看過的節怎麼列
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲", "說明一", "2. 乙", "說明二", "說明三"], [_scp_cl(1, 1)]))
    check("S5 5 行頂層非空、2 行編號 → 混雜、—", "範圍覆蓋: —" in _scp_head(out) and "## 範圍 2/5" in _scp_head(out), _scp_head(out))
    rc, out = _scp_gate(kg, _scp_plan(["- 做:甲", "- 做:乙"], [_scp_cl(1, 1)], after=["## 做法", "", "1. 甲", "說明", "再說明", ""]))
    check("S5 兩節都判不了 → 看過的節以「、」列出", "看過:## 範圍 0/2、## 做法 1/3" in _scp_head(out), _scp_head(out))
    rc, out = _scp_gate(kg, _scp_plan(None, [_scp_cl(1, 1)]))
    check("S5 沒有範圍節 → 說明沒有那一節", _scp_head(out) == "[spec-gate] 範圍覆蓋: —(沒有頂層編號的範圍節;看過:沒有 ## 範圍 或 ## 做法 這一節)", _scp_head(out))


@_scope_since("2000-01-01")
def t_spec_gate_scope_new_plan_not_applicable_warns():
    """[S18] 新計劃有 [S1]、## 範圍 全是 - 做: 條列 → ⚠「新計劃有條款但範圍節不是頂層編號條列(看過:## 範圍 0/5)」、不擋;同樣內容的舊計劃 → —。
    判準來源:計劃〈範圍〉2 第二點的例句、預期值表 S18 兩列。翻紅釘:新計劃也印 — → 第一條紅;新舊判反 → 兩條都紅。"""
    print("t_spec_gate_scope_new_plan_not_applicable_warns")
    d, kg = _scp_repo("scp18")
    t = _scp_plan(["- 做:甲", "- 做:乙", "- 做:丙", "- 不做:丁", "- 不做:戊"], [_scp_cl(1)])
    rc, out = _scp_gate(kg, t)
    check("S18 新計劃 → ⚠ 說明看過 ## 範圍 0/5、不擋", rc == 0 and _scp_head(out) == "[spec-gate] 範圍覆蓋: ⚠ 新計劃有條款但範圍節不是頂層編號條列(看過:## 範圍 0/5),"
          "這次判不了範圍覆蓋;範圍改用 1. 2. 編號才會檢查", out[-600:])
    _os_mod.environ["LUMOS_SCOPE_COVER_SINCE"] = "2099-01-01"
    rc, out = _scp_gate(kg, t)
    check("S18 舊計劃同樣內容 → —", rc == 0 and "範圍覆蓋: —" in _scp_head(out), out[-600:])


@_scope_since("2000-01-01")
def t_spec_gate_scope_bad_marker():
    """[S10] 範圍回指寫錯([scope:]、[scope:0]、[scope:a]、[scope:1.5]、[scope:1234567]、[scope:１])→ 規格閘列為寫錯、擋;
    [scope：2]、[scope:1, 3]、[scope: 2]、[scope:1，3]、[scope: 2 ] 照常認得。判準來源:〈用詞〉範圍回指、預期值表 S10 四列。
    翻紅釘:0 不擋 → [scope:0] 那條紅;\\d 取代 [0-9] → 全形數字那條紅;不認全形逗號 → [1, 3] 那條紅。"""
    print("t_spec_gate_scope_bad_marker")
    m = _load_lumos_inproc()
    d, kg = _scp_repo("scp10")
    for bad in ("[scope:]", "[scope:0]", "[scope:a]", "[scope:1.5]", "[scope:1234567]", "[scope:１]"):
        rc, out = _scp_gate(kg, _scp_plan(["1. 甲事"], [_scp_cl(1, 1), "- [S2] 當第 2 種輸入,系統應做第 2 件事 [test:t_red] " + bad]))
        check(f"S10 {bad} → 列為寫錯的範圍回指、擋", rc == 1 and "條款 S2 的範圍回指寫錯" in out and bad in out, out[-600:])
    for good, want in (("[scope：2]", [2]), ("[scope:1, 3]", [1, 3]), ("[scope: 2]", [2]), ("[scope:1，3]", [1, 3]), ("[scope: 2 ]", [2]), ("[scope:3,1,3]", [1, 3])):
        rows = m._clause_rows_noindex("- [S1] 當 x,應 y [test:t_a] " + good + "\n")
        check(f"S10 {good} → 認得 {want}", rows and rows[0]["scope"] == want and rows[0]["scope_bad"] == [], repr(rows)[:300])
    rows = m._clause_rows_noindex("- [S1] 當 x,應 y [manual:手動看 [scope:2] 那段]\n")
    check("S10 [manual:…] 欄位裡面的 [scope:2] 不讀", rows and rows[0]["scope"] == [] and rows[0]["scope_bad"] == [], repr(rows)[:300])
    rows = m._clause_rows_noindex("- [S1] 當 x,應 y [manual：手動看 [scope:2] 那段]\n")
    check("S10 全形冒號的 [manual：…] 欄位裡面的 [scope:2] 也不讀", rows and rows[0]["scope"] == [] and rows[0]["scope_bad"] == [], repr(rows)[:300])
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. 乙事", "3. 丙事"], [_scp_cl(1, "1, 3"), "- [S2] 當第 2 種輸入,系統應做第 2 件事 [test:t_red] [scope：2]"]))
    check("S10 合格寫法進範圍覆蓋 → ✓", rc == 0 and "範圍覆蓋: ✓" in _scp_head(out), out[-600:])

    # 代碼審 r2 I3:同一行兩個 [scope:] 取聯集
    rows = m._clause_rows_noindex("- [S1] 當 x [scope:1],應 y [test:t_a] [scope:3]\n")
    check("S10 同一行 [scope:1] 與 [scope:3] → 聯集 [1, 3](代碼審 r2 I3)", rows and rows[0]["scope"] == [1, 3], repr(rows)[:300])
    # 代碼審 r2 C1:[scope、冒號與值之間夾反引號段 → 不算回指(剝除端也不剝),印疑似變體
    for w in ("[scope`x`:1]", "[scope:`x`1]", "[scope:1`x`]"):
        ln = "- [S1] 當 x,應 y [test:t_a] " + w
        rows = m._clause_rows_noindex(ln + "\n")
        check(f"S10 {w} 夾反引號 → 不算回指、剝除端也不剝(代碼審 r2 C1)", rows and rows[0]["scope"] == [] and m._scope_marks_strip(ln) == ln, repr(rows)[:300])
        check(f"S10 {w} 夾反引號 → 疑似變體", bool(m._scope_mark_variants(ln)), repr(m._scope_mark_variants(ln)))

    # 代碼審 r3 I3:寫在 [test:…] 括號裡的 [scope:] 不算回指;I6:值 6 位合格
    rows = m._clause_rows_noindex("- [S1] 當 x,應 y [test:t_a [scope:1]]\n")
    check("S10 [test:t_a [scope:1]] 的 scope 是空(代碼審 r3 I3)", rows and rows[0]["scope"] == [] and rows[0]["scope_bad"] == [], repr(rows)[:300])
    rows = m._clause_rows_noindex("- [S1] 當 x,應 y [test:t_a] [scope:123456]\n")
    check("S10 [scope:123456](6 位)合格(代碼審 r3 I6)", rows and rows[0]["scope"] == [123456] and rows[0]["scope_bad"] == [], repr(rows)[:300])

    # 代碼審 r3 機械式變異補的
    rows = m._clause_rows_noindex("- [S1] 當 x,應 y [test:t_a] [scope:1`x]` 後文\n")
    check("S10 收尾的 ] 落在反引號段裡 → 不是標記(不算回指、也不列寫錯)", rows and rows[0]["scope"] == [] and rows[0]["scope_bad"] == [], repr(rows)[:300])
    bad = "[scope:" + "a" * 50 + "]"
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事"], [_scp_cl(1, 1), "- [S2] 當第 2 種輸入,系統應做第 2 件事 [test:t_red] " + bad]))
    check("S10 寫錯的回指只列前 40 字", f"條款 S2 的範圍回指寫錯:{bad[:40]}(寫成" in out, out[-600:])

    # 代碼審 r4 G1:寫在 [audit:]、[kill:]、[src:]、[git:]、[residual:] 括號裡的 [scope:] 也不算回指,規格閘印「寫在其他標記的括號裡」
    for key in ("audit", "kill", "src", "git", "residual"):
        w = f"[{key}:a [scope:1]]"
        rows = m._clause_rows_noindex("- [S1] 當 x,應 y [test:t_a] " + w + "\n")
        check(f"S10 {w} 的 scope 是空(代碼審 r4 G1)", rows and rows[0]["scope"] == [] and rows[0]["scope_bad"] == [], repr(rows)[:300])
        t = _scp_plan(["1. 甲事", "2. 乙事"], [_scp_cl(1, 1), _scp_cl(2, 2), "- [S3] 當第 3 種輸入,系統應做第 3 件事 [test:t_red] " + w])
        rc, out = _scp_gate(kg, t)
        check(f"S10 {w} → ⚠ 寫在其他標記的括號裡(代碼審 r4 G1)",
              f"⚠ 第 {_scp_lineno(t, '[S3]')} 行:[scope:1] 寫在其他標記的括號裡,不算數" in out, out[-600:])
    # 代碼審 r4 機械式變異補的:欄位判法本身(行裡第一個 ] 就是欄位收尾、前面沒有別的 ])
    cov = m._scope_fields("[test:a [scope:1]] 後文 [scope:2]")
    check("S10 _scope_fields:[test:a [scope:1]] 包住第 8 到 17 字、不包住後面的 [scope:2]", cov(8, 17) is True and cov(22, 31) is False, "")


@_scope_since("2000-01-01")
def t_spec_gate_scope_bad_numbering():
    """[S11] 範圍編號 1、2、2(### 底下重新起算)→ ✗、列出重複的 2、提示跨子標題連續編號;範圍編號從 0 起 → ✗、列出編號 0。
    判準來源:預期值表 S11 兩列。翻紅釘:不查重複 → 第一條紅;不查 0 → 第二條紅。"""
    print("t_spec_gate_scope_bad_numbering")
    d, kg = _scp_repo("scp11")
    rc, out = _scp_gate(kg, _scp_plan(["### 甲段", "1. 甲事", "2. 乙事", "### 乙段", "2. 丙事"], [_scp_cl(1, 1), _scp_cl(2, 2)]))
    check("S11 編號 1、2、2 → ✗、列出重複的 2、提示 ### 底下跨節連續編號", rc == 1 and "範圍編號 2 重複" in out and "###" in out and "連續" in out, out[-800:])
    rc, out = _scp_gate(kg, _scp_plan(["0. 前置", "1. 甲事"], [_scp_cl(1, 1)]))
    check("S11 範圍編號從 0 起 → ✗、列出編號 0", rc == 1 and "範圍編號有 0" in out, out[-800:])

    # 代碼審 r3 機械式變異補的:問題訊息列出的行號(預期值照測試自己數的行號)
    t = _scp_plan(["### 甲段", "1. 甲事", "2. 乙事", "### 乙段", "2. 丙事"], [_scp_cl(1, 1), _scp_cl(2, 2)])
    rc, out = _scp_gate(kg, t)
    check("S11 重複編號列出兩行的行號(以「、」接)", f"範圍編號 2 重複(第 {_scp_lineno(t, '2. 乙事')}、{_scp_lineno(t, '2. 丙事')} 行)" in out, out[-600:])
    t = _scp_plan(["0. 前置", "1. 甲事", "0. 再一個"], [_scp_cl(1, 1)])
    rc, out = _scp_gate(kg, t)
    check("S11 編號 0 列出每一行的行號", f"範圍編號有 0(第 {_scp_lineno(t, '0. 前置')}、{_scp_lineno(t, '0. 再一個')} 行)" in out, out[-600:])
    check("S11 兩個 0. → 只報「編號有 0」、不另報「範圍編號 0 重複」(代碼審 r4 I4)", "範圍編號有 0" in out and "範圍編號 0 重複" not in out, out[-600:])
    check("S11 兩個 0. → 不報「範圍項 0 沒有條款回指」(編號 0 只報一次;代碼審 r5 I3)", "範圍項 0 沒有條款回指" not in out and "範圍項 1" not in out, out[-600:])
    # 代碼審 r5 擴充變異補的:前面已有問題時,後面的編號與回指照常判(不會因為已經有問題就全報重複、或把不存在的項當存在)
    t5 = _scp_plan(["1. 甲事", "2. 乙事", "2. 丙事", "3. 丁事"], [_scp_cl(1, 1), _scp_cl(2, 2), _scp_cl(3, "3,9")])
    cov = _load_lumos_inproc()._scope_cover(t5)
    check("S11 編號 1、2、2、3、條款指到 9 → 只報「範圍編號 2 重複」與「S3 指到範圍項 9」兩條",
          cov["problems"] == [f"範圍編號 2 重複(第 {_scp_lineno(t5, '2. 乙事')}、{_scp_lineno(t5, '2. 丙事')} 行);`###` 子標題底下重新從 1 編號也算重複,改成跨節連續編號",
                              "條款 S3 指到範圍項 9,範圍沒有這一項"], repr(cov["problems"]))
    m = _load_lumos_inproc()
    cov = m._scope_cover(t)
    check("S11 _scope_cover:0. 前置、1. 甲事、0. 再一個 → 問題只有「編號有 0」一條(代碼審 r5 I3)",
          cov["problems"] == [f"範圍編號有 0(第 {_scp_lineno(t, '0. 前置')}、{_scp_lineno(t, '0. 再一個')} 行);範圍項從 1 起編"], repr(cov["problems"]))


@_scope_since("2000-01-01")
def t_spec_gate_scope_huge_clause_no():
    """條款號超過 4300 位(Python 字串轉整數的上限)→ 範圍覆蓋各處不丟例外:規格閘印「判不了範圍覆蓋」、照舊由條款綁定那一道擋(rc 1、沒有 traceback);
    推送前的範圍覆蓋那一圈整齊擋(原因開頭 [範圍覆蓋]);送進範圍排序的條款號已由 clause_bindings 規整成 S<整數>(前導 0、全形數字都換掉),排序照數字。
    判準來源:代碼審 r5 E1(邊界席)、基準版 a6074273a 的規格閘對同一份計劃印「測試索引建不起來」rc 1 沒有 traceback。
    翻紅釘:規格閘那一道不接例外 → traceback 那條紅;推送前不接 → 丟例外那條紅;範圍排序改成照字串排 → S10 排到 S7 前面那條紅(代碼審 r6 C1/A1:排序鍵整支拿掉)。"""
    print("t_spec_gate_scope_huge_clause_no")
    m = _load_lumos_inproc()
    d, kg = _scp_repo("scp_e1")
    big = "1" * 4301
    t = _scp_plan(["1. 甲事"], [_scp_cl(1, 1), f"- [S{big}] 當 z,應 w [test:t_red] [scope:1]"])
    (kg / "Projects" / "甲_計劃.md").write_text(t, encoding="utf-8")
    r = run(kg, "spec-gate", "Projects/甲_計劃", "--no-run")
    check("E1 規格閘:4301 位條款號 → rc 1、沒有 traceback、範圍覆蓋印「判不了」、條款綁定照舊講索引建不起來(代碼審 r5 E1)",
          r.returncode == 1 and "Traceback" not in r.stderr and "[spec-gate] 範圍覆蓋: ⚠ 判不了範圍覆蓋(讀條款丟 ValueError)" in r.stdout
          and "測試索引建不起來(ValueError" in r.stdout, r.stdout[-600:] + r.stderr[-600:])
    _sg_commit(d, "plan")
    try:
        bad = m._spec_gate_push_scope(m.Env(kg), d, "docs/x-knowledge", ["docs/x-knowledge/Projects/甲_計劃.md"])
    except Exception as e:
        bad = f"丟例外 {e.__class__.__name__}"
    check("E1 推送前範圍覆蓋那一圈:4301 位條款號 → 擋、原因講判不了範圍覆蓋、不丟例外(代碼審 r5 E1)",
          bad == ["[範圍覆蓋] Projects/甲_計劃.md:讀條款丟 ValueError,判不了範圍覆蓋"], repr(bad)[:400])
    t = _scp_plan(["1. 甲事"], ["- [S10] 當 a,應 b [test:t_a] [scope:1]", "- [S007] 當 c,應 d [test:t_c] [scope:1]",
                                 "- [S\uff19] 當 e,應 f [test:t_e] [scope:1]"])
    ids = [r["id"] for r in m._clause_rows_noindex(t)]
    check("r6 C1 條款列的條款號已規整:S007 → S7、全形 S\uff19 → S9(送進範圍排序的一定是半形整數)", sorted(ids) == ["S10", "S7", "S9"], repr(ids))
    _by, items, _err = m._spec_trace_scope(t)
    check("r6 C1 spec-trace 範圍欄條款照數字排:S7、S9、S10(不是字串序 S10、S7、S9)", items[0]["clauses"] == ["S7", "S9", "S10"], repr(items))


@_scope_since("2000-01-01")
def t_spec_gate_scope_noclause():
    """[S12] 範圍 3 寫 [noclause:只改手冊措辭]、其餘都有條款 → ✓、不列任何項;[noclause:無] → ✗ 理由不合格;
    理由寫「不涉及扣款流程」→ 範圍覆蓋 ✓,但門的關鍵字掃描讀到理由裡的「扣款」(門可能判高)。判準來源:預期值表 S12 三列
    (預期值表那列寫「不涉及付款流程」,但「付款」不在門的金流關鍵字表裡(程式現況:PITFALL_CLASSES 的 payment 那組是 金流、扣款、退款…),改用同類的「扣款」)。
    翻紅釘:理由門檻拿掉 → [noclause:無] 那條紅;免條款不算交代 → 第一條紅。"""
    print("t_spec_gate_scope_noclause")
    m = _load_lumos_inproc()
    d, kg = _scp_repo("scp12")
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. 乙事", "3. 手冊 [noclause:只改手冊措辭]"], [_scp_cl(1, 1), _scp_cl(2, 2)]))
    check("S12 合格的免條款 → ✓、不列任何項", rc == 0 and "範圍覆蓋: ✓" in _scp_head(out) and "範圍項 3" not in out, out[-600:])
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. 乙事", "3. 手冊 [noclause:無]"], [_scp_cl(1, 1), _scp_cl(2, 2)]))
    check("S12 [noclause:無] → ✗、理由不合格", rc == 1 and "範圍項 3 的 [noclause:] 理由不合格" in out, out[-600:])
    t = _scp_plan(["1. 甲事", "2. 乙事", "3. 手冊 [noclause:不涉及扣款流程]"], [_scp_cl(1, 1), _scp_cl(2, 2)])
    rc, out = _scp_gate(kg, t)
    env = m.Env(kg)
    sig = m._door_judge(env, env.notes.get("Projects/甲_計劃.md"), t)["signals"]
    check("S12 理由「不涉及扣款流程」→ 範圍覆蓋 ✓、門的關鍵字掃描讀到「扣款」", rc == 0 and "範圍覆蓋: ✓" in _scp_head(out) and any("扣款" in s for s in sig), repr(sig)[:400])

    # 代碼審 r1 E1/C2:理由只算看得見的字(同 [manual:] 走 _clause_visible,刪掉反引號那段、不留佔位字)
    for bad in ("[noclause:`abcdefgh` 好]", "[noclause:x`abcdef`]"):
        rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. 乙事", "3. 手冊 " + bad], [_scp_cl(1, 1), _scp_cl(2, 2)]))
        check(f"S12 {bad} 反引號裡的字不算理由 → 不合格", rc == 1 and "範圍項 3 的 [noclause:] 理由不合格" in out, out[-600:])
    its = m._scope_items(_scp_plan(["1. 甲 [noclause:`碼` 只改手冊措辭]"], []))["items"]
    check("S12 合格理由不含佔位字(NUL)", its and its[0]["noclause"] == "只改手冊措辭", repr(its)[:300])
    # 代碼審 r1 I4:已有條款回指的範圍項,寫歪的 [noclause:] 理由照樣列出
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. 乙事", "3. 手冊 [noclause:無]"], [_scp_cl(1, 1), _scp_cl(2, "2,3")]))
    check("S12 已有條款回指、[noclause:無] 寫歪 → 照樣列理由不合格(代碼審 r1 I4)", rc == 1 and "範圍項 3 的 [noclause:] 理由不合格" in out
          and "範圍項 3 沒有條款回指" not in out, out[-600:])

    # 代碼審 r2 E2:理由帶 NUL → 去掉 NUL 再判字數、再存
    its = m._scope_items(_scp_plan(["1. 甲 [noclause:理\x00\x00\x00由]", "2. 乙 [noclause:只改\x00手冊措辭]"], []))["items"]
    check("S12 [noclause:理\\x00\\x00\\x00由] → 去掉 NUL 只剩 2 字、不合格(代碼審 r2 E2)", its and its[0]["noclause"] is None and its[0]["noclause_bad"], repr(its)[:300])
    check("S12 合格理由存起來不含 NUL", len(its) > 1 and its[1]["noclause"] == "只改手冊措辭", repr(its)[:300])

    # 代碼審 r3 I2:4 字門檻與「含實字」的邊界
    its = m._scope_items(_scp_plan(["1. 甲 [noclause:不涉及]", "2. 乙 [noclause:只改文件]", "3. 丙 [noclause:。。。。]"], []))["items"]
    check("S12 理由 3 字(不涉及)→ 不合格、4 字(只改文件)→ 合格、4 個標點 → 不合格(代碼審 r3 I2)",
          [(it["noclause"], bool(it["noclause_bad"])) for it in its] == [(None, True), ("只改文件", False), (None, True)], repr(its)[:400])
    # 代碼審 r3 A1/C1/G1/E1:免條款標記頭尾要看得見才算數;理由內部的反引號段只算看得見的字、不報變體
    for w in ("[noclause`x`:只改文件說明]", "[no`c`lause:只改文件說明]", "[noclause:只改`文件說明]`"):
        t = _scp_plan(["1. 甲事", "2. 乙事 " + w], [_scp_cl(1, 1)])
        its = m._scope_items(t)["items"]
        rc, out = _scp_gate(kg, t)
        check(f"S12 {w} 頭尾夾反引號 → 不算免條款、範圍項 2 照判沒條款、印疑似變體(代碼審 r3 A1)",
              its[1]["noclause"] is None and rc == 1 and "範圍項 2 沒有條款回指" in out and "像免條款標記但寫歪了" in out, out[-600:])
    t = _scp_plan(["1. 甲事", "2. 乙事 [noclause:`碼` 只改手冊措辭]"], [_scp_cl(1, 1)])
    rc, out = _scp_gate(kg, t)
    check("S12 理由內部夾反引號 → 合格、不報疑似變體(代碼審 r3 G1)", rc == 0 and "範圍覆蓋: ✓" in _scp_head(out) and "寫歪" not in out, out[-600:])

    # 代碼審 r3 機械式變異補的
    its = m._scope_items(_scp_plan(["1. 甲 [noclause:只改`文件說明]"], []))["items"]
    check("S12 收尾的 ] 被沒收尾的反引號蓋住 → 不算免條款", its and its[0]["noclause"] is None and its[0]["noclause_bad"] is None, repr(its)[:300])
    nc = "[noclause:" + "。" * 45 + "]"
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. 乙 " + nc], [_scp_cl(1, 1)]))
    check("S12 不合格的免條款理由只列前 40 字", f"要有實字):{nc[:40]}" in out and nc[:41] not in out, out[-600:])
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. 手冊 [noclause:只改手冊措辭]"], [_scp_cl(1, 1)]))
    check("S12 範圍項頂層編號行上的合格免條款不報錯位", rc == 0 and "不在範圍項頂層編號行" not in out, out[-600:])

    # 代碼審 r5 I5:全形冒號的 [noclause：理由] 跟半形一樣合格
    its = m._scope_items(_scp_plan(["1. 甲 [noclause：只改手冊措辭]"], []))["items"]
    check("S12 [noclause：只改手冊措辭](全形冒號)→ 合格、理由照存(代碼審 r5 I5)", its and its[0]["noclause"] == "只改手冊措辭" and its[0]["first"] == "甲", repr(its)[:300])
    check("S12 免條款標記的頭在反引號裡(`[noclause:` 只改文件說明])→ 不算標記", m._scope_mark_spans("甲 `[noclause:` 只改文件說明]") == [],
          repr(m._scope_mark_spans("甲 `[noclause:` 只改文件說明]")))
    its = m._scope_items(_scp_plan(["1. 甲 [noclause:____]"], []))["items"]
    check("S12 [noclause:____](只有底線,不是實字)→ 理由不合格", its and its[0]["noclause"] is None and its[0]["noclause_bad"] == "[noclause:____]", repr(its)[:300])
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. 手冊 [noclause：只改手冊措辭]"], [_scp_cl(1, 1)]))
    check("S12 全形冒號的免條款進範圍覆蓋 → ✓(代碼審 r5 I5)", rc == 0 and "範圍覆蓋: ✓" in _scp_head(out), out[-600:])


@_scope_since("2000-01-01")
def t_spec_gate_scope_pick_numbered_section():
    """[S13] ## 範圍 是做/不做散文在前、## 做法 是編號 1–5 在後、條款指到 1–3 → ✗ 列出範圍項 4、5;範圍節裡 <!-- 3. 舊項 --> 不算範圍項;
    ## 範圍 6 行頂層非空只有 1 行 1.、## 做法 1–5 全有條款 → 用 ## 做法、✓;範圍節是 １. ２.(全形數字)→ 不算範圍項。判準來源:預期值表 S13 四列。
    翻紅釘:只看第一節 → 第一條紅;不剝註解 → 註解那條紅;\\d 取代 [0-9] → 全形那條紅。"""
    print("t_spec_gate_scope_pick_numbered_section")
    d, kg = _scp_repo("scp13")
    prose = ["- 做:把範圍寫清楚", "- 不做:別的"]
    how = ["## 做法", "", "1. 甲", "2. 乙", "3. 丙", "4. 丁項", "5. 戊項", ""]
    rc, out = _scp_gate(kg, _scp_plan(prose, [_scp_cl(1, 1), _scp_cl(2, 2), _scp_cl(3, 3)], after=how))
    check("S13 ## 範圍 散文、## 做法 1–5、條款到 1–3 → ✗ 列出 4、5", rc == 1 and "範圍項 4 沒有條款回指" in out and "範圍項 5 沒有條款回指" in out
          and "範圍項 1 沒有" not in out, out[-800:])
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. 乙事", "<!-- 3. 舊項 -->"], [_scp_cl(1, 1), _scp_cl(2, 2)]))
    check("S13 <!-- 3. 舊項 --> 不算範圍項 → ✓", rc == 0 and "範圍覆蓋: ✓" in _scp_head(out) and "範圍項 3" not in out, out[-800:])
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. 乙事", "<!--", "3. 舊項", "-->"], [_scp_cl(1, 1), _scp_cl(2, 2)]))
    check("S13 HTML 註解區塊裡的 3. 舊項 不算範圍項 → ✓", rc == 0 and "範圍覆蓋: ✓" in _scp_head(out) and "範圍項 3" not in out, out[-800:])
    mixed = ["前言一句", "1. 甲事", "另一句", "- 做:乙", "- 做:丙", "結語"]
    rc, out = _scp_gate(kg, _scp_plan(mixed, [_scp_cl(i, i) for i in range(1, 6)], after=how))
    check("S13 ## 範圍 混雜、## 做法 1–5 全有條款 → 用 ## 做法、✓", rc == 0 and "範圍覆蓋: ✓" in _scp_head(out) and "## 做法" in _scp_head(out), out[-800:])
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. [S1] 當第 1 種輸入,系統應做第 1 件事 [test:t_red] [scope:1]"], []))
    check("S13 本身是條款定義行的編號行(2. [S1] …)不算範圍項 → ✓、1 個範圍項", rc == 0 and "✓ — 1 個範圍項" in _scp_head(out), out[-600:])
    rc, out = _scp_gate(kg, _scp_plan(["１. 甲", "２. 乙"], [_scp_cl(1, 1)]))
    check("S13 １. ２.(全形數字)不算範圍項 → 範圍節沒有頂層編號(新計劃 ⚠)", rc == 0 and "範圍節不是頂層編號條列" in _scp_head(out), out[-600:])

    # 代碼審 r2 I5:四位數開頭的頂層行(2026. 年度…)不算範圍項
    m = _load_lumos_inproc()
    its = m._scope_items(_scp_plan(["1. 甲事", "2026. 年度目標"], []))["items"]
    check("S13 2026. 年度目標 不算範圍項(代碼審 r2 I5)", [it["no"] for it in its] == [1], repr(its)[:300])
    # 代碼審 r2 I4:範圍項後面接頂層散文、再接縮排子項 → 子項不併入前一項
    its = m._scope_items(_scp_plan(["1. 甲事", "一句頂層散文", "   - 散文底下的子項 [[Systems/X]]", "2. 乙事", "3. 丙事"], []))["items"]
    check("S13 頂層散文後的縮排子項不併入前一項(代碼審 r2 I4)", its and its[0]["text"] == "1. 甲事" and "[[Systems/X]]" not in "".join(it["text"] for it in its),
          repr(its)[:400])

    # 代碼審 r3 I1:範圍項規則的四種負例(預期值照計劃〈用詞〉範圍項手寫)
    sc = m._scope_items(_scp_plan(["1. 甲事", "3.5 倍速要求"], []))
    check("S13 頂層 3.5 倍速要求 不是範圍項、不崩(代碼審 r3 I1)", [it["no"] for it in sc["items"]] == [1], repr(sc)[:300])
    sc = m._scope_items(_scp_plan(["1. 甲事", "100. 第一百項"], []))
    check("S13 100. 是範圍項(編號最多 3 位)", [it["no"] for it in sc["items"]] == [1, 100], repr(sc)[:300])
    sc = m._scope_items(_scp_plan(None, [], after=["## 範圍外的事(不做)", "", "1. 甲", "2. 乙", "", "## 做法", "", "1. 子", "2. 丑", "3. 寅", ""]))
    check("S13 ## 範圍外的事(不做) 不是範圍節、選 ## 做法", sc["section"] == "## 做法" and [it["no"] for it in sc["items"]] == [1, 2, 3], repr(sc)[:300])
    sc = m._scope_items(_scp_plan(["1. 甲", "2. 乙"], [], after=["## 做法", "", "1. 子", "2. 丑", "3. 寅", "4. 卯", ""]))
    check("S13 兩節都不混雜 → 取第一個(## 範圍)", sc["section"] == "## 範圍" and [it["no"] for it in sc["items"]] == [1, 2], repr(sc)[:300])

    # 代碼審 r3 機械式變異補的
    sc = m._scope_items("---\ntype: project\n---\n# 甲\n\n## 範圍\n\n1. 甲\n2. 乙\n## 驗收條款\n")
    check("S13 範圍節最後一行(緊接下一個標題)的範圍項照收", [it["no"] for it in sc["items"]] == [1, 2], repr(sc)[:300])
    sc = m._scope_items(_scp_plan(["1. 甲", " - 子項", "2. 乙"], []))
    check("S13 縮排一格的子項歸上一項、整項文字以換行接起(節尾空行跟著最後一項)", [it["text"] for it in sc["items"]] == ["1. 甲\n - 子項", "2. 乙\n"], repr(sc)[:300])
    sc = m._scope_items(_scp_plan(["1. 甲", "2. 乙", "結語一句"], []))
    sc2 = m._scope_items(_scp_plan([], [], after=["## 做法", "", "1. 子", "2. 丑", ""]))
    check("S13 ## 範圍 是空節、## 做法 1 到 2 → 選 ## 做法(代碼審 r5 擴充變異)", sc2["section"] == "## 做法" and [it["no"] for it in sc2["items"]] == [1, 2], repr(sc2)[:300])
    check("S13 範圍項後面接頂層散文收尾 → 每項的整項文字照樣接好(代碼審 r5 擴充變異)", [it["text"] for it in sc["items"]] == ["1. 甲", "2. 乙"], repr(sc)[:300])


@_scope_since("2000-01-01")
def t_spec_gate_scope_marker_variants():
    """[S17] 疑似變體([Scope:2]、全形方括號、[scope :2]、[scope=2]、沒收尾的 [scope:2)或寫錯位置(續行的 [scope:2]、子項的 [noclause:])
    → 印一行 ⚠ 指到行號、不算數、不改擋不擋;每類最多 5 行、超過印「…另 N 行」。判準來源:〈範圍〉2 提醒不擋、預期值表 S17 三列。
    翻紅釘:不找變體 → 第一條紅;錯位不提醒 → 續行那條紅;超過 5 行不截 → 截斷那條紅。"""
    print("t_spec_gate_scope_marker_variants")
    d, kg = _scp_repo("scp17")
    variants = ["[Scope:2]", "［scope:2］", "[scope :2]", "[scope=2]", "[scope:2 補"]
    cls = [_scp_cl(1, 1), _scp_cl(2, 2)] + [f"- [S{i}] 當第 {i} 種輸入,系統應做第 {i} 件事 [test:t_red] [scope:1] " + v for i, v in enumerate(variants, 3)]
    t = _scp_plan(["1. 甲事", "2. 乙事"], cls)
    rc, out = _scp_gate(kg, t)
    for i, v in enumerate(variants, 3):
        no = _scp_lineno(t, f"[S{i}]")
        check(f"S17 {v} → ⚠ 第 {no} 行 像範圍回指但寫歪了、不算數", f"⚠ 第 {no} 行:" in out and "寫歪" in out, out[-1200:])
    check("S17 疑似變體不改擋不擋(其餘都有條款 → ✓、rc 0)", rc == 0 and "範圍覆蓋: ✓" in _scp_head(out), out[-600:])
    t2 = _scp_plan(["1. 甲事", "2. 乙事", "3. 丙事 [noclause:只改文件]", "   - 子項 [noclause:只改文件]"],
                   [_scp_cl(1, 1), _scp_cl(2), "  續行補一句 [scope:2]"])
    rc, out = _scp_gate(kg, t2)
    n_cont, n_sub = _scp_lineno(t2, "續行補一句"), _scp_lineno(t2, "- 子項")
    check("S17 [scope:2] 寫在縮排續行 → ⚠ 不在條款定義行、不算數", f"⚠ 第 {n_cont} 行:[scope:2] 不在條款定義行,不算數" in out, out[-1200:])
    check("S17 新計劃範圍項 2 照樣列為沒有條款(擋)", rc == 1 and "範圍項 2 沒有條款回指" in out, out[-800:])
    check("S17 [noclause:] 寫在範圍項的子項 → ⚠ 不在範圍項頂層編號行", f"⚠ 第 {n_sub} 行:[noclause:只改文件] 不在範圍項頂層編號行,不算數" in out, out[-1200:])
    many = [_scp_cl(1, 1), _scp_cl(2, 2)] + [f"- [S{i}] 當第 {i} 種輸入,系統應做第 {i} 件事 [test:t_red] [scope:1] [Scope:2]" for i in range(3, 10)]
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. 乙事"], many))
    warn = [ln for ln in out.splitlines() if "寫歪" in ln]
    check("S17 7 行變體 → 只列 5 行、另印「…另 2 行」", len(warn) == 5 and "…另 2 行" in out, "\n".join(warn) + out[-300:])

    # 代碼審 r1 S1:印計劃文字的地方,看不見的字印成跳脫
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. 乙事", "3. 丙\u200b事\U000e0041"], [_scp_cl(1, 1), _scp_cl(2, 2)]))
    check("S17 範圍項第一行的零寬與標籤字元印成跳脫(代碼審 r1 S1)", "\\u200b" in out and "\\U000e0041" in out and "\u200b" not in out and "\U000e0041" not in out,
          out[-600:])
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. 乙事"], [_scp_cl(1, 1), _scp_cl(2, 2), _scp_cl(3, 1) + " [Scope:2]\u200b"]))
    check("S17 疑似變體提醒裡的零寬字印成跳脫(代碼審 r1 S1)", "寫歪" in out and "\u200b" not in out, out[-600:])
    # 代碼審 r1 E2:[scope:] 寫在 [test:…] 括號裡被吞 → 印錯位 ⚠
    t3 = _scp_plan(["1. 甲事", "2. 乙事"], [_scp_cl(1, 1), _scp_cl(2, 2), "- [S3] 當第 3 種輸入,系統應做第 3 件事 [test:t_red [scope:1]]"])
    rc, out = _scp_gate(kg, t3)
    n3 = _scp_lineno(t3, "[S3]")
    check("S17 [scope:1] 寫在 [test:…] 括號裡 → ⚠ 錯位、不算數(代碼審 r1 E2)", f"⚠ 第 {n3} 行:[scope:1] 寫在其他標記的括號裡,不算數" in out, out[-800:])

    # 代碼審 r2 C1:規格閘對夾反引號的範圍回指印疑似變體、不算數
    t4 = _scp_plan(["1. 甲事", "2. 乙事"], [_scp_cl(1, 1), "- [S2] 當第 2 種輸入,系統應做第 2 件事 [test:t_red] [scope`x`:2]"])
    rc, out = _scp_gate(kg, t4)
    n4 = _scp_lineno(t4, "[S2]")
    check("S17 [scope`x`:2] → ⚠ 疑似變體、範圍項 2 沒條款(代碼審 r2 C1)", f"⚠ 第 {n4} 行:" in out and "寫歪" in out and rc == 1 and "範圍項 2 沒有條款回指" in out, out[-800:])

    # 代碼審 r3 E4:冒號缺而接數字、詞本身夾反引號段也算疑似變體;C2:同一位置只報一行
    m = _load_lumos_inproc()
    for w in ("[scope 2]", "[sc`o`pe:2]"):
        t5 = _scp_plan(["1. 甲事", "2. 乙事"], [_scp_cl(1, 1), _scp_cl(2, 2), "說明一句 " + w])
        rc, out = _scp_gate(kg, t5)
        n5 = _scp_lineno(t5, "說明一句")
        check(f"S17 {w} → ⚠ 疑似變體、只報一行(代碼審 r3 E4、C2)", sum(1 for ln in out.splitlines() if f"⚠ 第 {n5} 行:" in ln) == 1 and "寫歪" in out, out[-600:])
    check("S17 散文 [scope of work] 不算疑似變體", m._scope_mark_variants("說明 [scope of work] 一句") == [], repr(m._scope_mark_variants("說明 [scope of work] 一句")))

    # 代碼審 r3 機械式變異補的:疑似變體的各種開頭、措辭、截斷與不該報的
    for w in ("[ scope:2]", "[ sc`o`pe:2]", "[scop`e`:2]", "[Scope:2]"):
        got = m._scope_mark_variants("說明 " + w + " 一句")
        check(f"S17 {w} → 疑似範圍回指", got == [(3, "scope")], repr(got))
    # 代碼審 r5 C1 改判:行尾的 [sc`o`pe 拿掉反引號是 [scope,跟沒反引號的行尾 [scope 一樣不報;行尾的 [sc`o`pe: 照報;都不崩
    got = m._scope_mark_variants("說明 [sc`o`pe")
    check("S17 行尾的 [sc`o`pe → 跟行尾的 [scope 一樣不報、不崩(代碼審 r5 C1)", got == [] and m._scope_mark_variants("說明 [scope") == [], repr(got))
    got = m._scope_mark_variants("說明 [sc`o`pe:")
    check("S17 行尾的 [sc`o`pe: → 疑似範圍回指、不崩", got == [(3, "scope")], repr(got))
    check("S17 行裡別處有反引號、散文 [scope of work] 不報", m._scope_mark_variants("`x` 說明 [scope of work]") == [], repr(m._scope_mark_variants("`x` 說明 [scope of work]")))
    long = "說明 [Scope:2]後面接一大段很長很長的文字甲乙丙丁戊己庚辛壬癸子丑寅卯"
    t6 = _scp_plan(["1. 甲事", "2. 乙事"], [_scp_cl(1, 1), _scp_cl(2, 2), long, "另一行 [sc`o`pe:1]"])
    rc, out = _scp_gate(kg, t6)
    n6 = _scp_lineno(t6, "說明 [Scope:2]")
    check("S17 疑似變體提醒印那個位置起的 30 字、措辭是「像範圍回指」", f"⚠ 第 {n6} 行:{long[3:33]} 像範圍回指但寫歪了,不算數" in out, out[-800:])
    check("S17 詞夾反引號的變體措辭也是「像範圍回指」", "[sc`o`pe:1] 像範圍回指但寫歪了" in out, out[-800:])
    five = [_scp_cl(1, 1), _scp_cl(2, 2)] + [f"- [S{i}] 當第 {i} 種輸入,系統應做第 {i} 件事 [test:t_red] [scope:1] [Scope:2]" for i in range(3, 8)]
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. 乙事"], five))
    check("S17 剛好 5 行變體 → 全列、不印「…另」", sum(1 for ln in out.splitlines() if "寫歪" in ln) == 5 and "…另" not in out, out[-600:])
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. 乙事"], [_scp_cl(1, 1), _scp_cl(2, 2) + " [manual:見 [scope:2] 那段]"]))
    check("S17 [manual:…] 括號裡的 [scope:] 刻意不讀、也不提醒;一般回指不報「括號裡」", rc == 0 and "括號裡" not in out and "不在條款定義行" not in out, out[-600:])
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事", "2. 乙事", "3. 丙\u3164事"], [_scp_cl(1, 1), _scp_cl(2, 2)]))
    check("S17 看不見但不屬控制類的字(U+3164)也印成跳脫", "\\u3164" in out and "\u3164" not in out, out[-600:])

    # 代碼審 r4 I2:錯位標記長於 30 字 → 提醒裡的原文截到 30 字
    long = "[scope:" + "9" * 40 + "]"
    t7 = _scp_plan(["1. 甲事", "2. 乙事"], [_scp_cl(1, 1), _scp_cl(2, 2)], after=["說明 " + long, ""])
    rc, out = _scp_gate(kg, t7)
    check("S17 錯位標記 48 字 → 原文只印前 30 字(代碼審 r4 I2)", f"⚠ 第 {_scp_lineno(t7, '說明 [scope:')} 行:{long[:30]} 不在條款定義行,不算數" in out, out[-600:])
    # 代碼審 r4 I3:詞被反引號包住、後面接冒號與值 → 疑似變體(位置在 [ 那格、它看得見)
    got = m._scope_mark_variants("說明 [`scope`:1] 一句")
    check("S17 [`scope`:1] → 疑似範圍回指(代碼審 r4 I3)", got == [(3, "scope")], repr(got))
    t8 = _scp_plan(["1. 甲事", "2. 乙事"], [_scp_cl(1, 1), _scp_cl(2, 2)], after=["說明 [`scope`:1] 一句", ""])
    rc, out = _scp_gate(kg, t8)
    check("S17 [`scope`:1] → 規格閘印 ⚠ 疑似變體", f"⚠ 第 {_scp_lineno(t8, '[`scope`:1]')} 行:[`scope`:1] 一句 像範圍回指但寫歪了,不算數" in out, out[-600:])
    # 代碼審 r4 C2:拿掉反引號後是不帶冒號也不帶值的 [scope]、[noclause] → 跟沒反引號的 [scope] 一致,不報
    for w in ("[scope]", "[`scope`]", "[noclause]", "[`noclause`]", "[sc`o`pe]", "[`scope` ]"):
        got = m._scope_mark_variants("說明 " + w + " 一句")
        check(f"S17 {w} → 不算疑似變體(代碼審 r4 C2)", got == [], repr(got))
    for w in ("[`noclause`:只改文件]", "[sc`o`pe 1]"):
        got = m._scope_mark_variants("說明 " + w + " 一句")
        check(f"S17 {w} → 照樣算疑似變體(代碼審 r4 C2 對照)", len(got) == 1 and got[0][0] == 3, repr(got))

    # 代碼審 r5 I6:圍欄與 HTML 註解(單行、跨行)裡的寫歪標記是範例,不印 ⚠;同樣的字寫在正文 → 印(兩邊各一)
    ex = ["## 設計", "", "```", "圍欄 [Scope:2] 與 [scope :1]", "```", "<!-- 註解 [Scope:2] 與 [scope :1] -->", "<!--", "跨行 [Scope:2] 與 [scope :1]", "-->", ""]
    t9 = _scp_plan(["1. 甲事", "2. 乙事"], [_scp_cl(1, 1), _scp_cl(2, 2)], after=ex)
    rc, out = _scp_gate(kg, t9)
    check("S17 圍欄與 HTML 註解裡的 [Scope:2]、[scope :1] → 不印 ⚠(代碼審 r5 I6)", rc == 0 and "寫歪" not in out and "⚠ 第" not in out, out[-600:])
    t10 = _scp_plan(["1. 甲事", "2. 乙事"], [_scp_cl(1, 1), _scp_cl(2, 2)], after=["## 設計", "", "正文 [Scope:2] 與 [scope :1]", ""])
    rc, out = _scp_gate(kg, t10)
    check("S17 對照:同樣兩個寫在正文 → 印 2 行 ⚠(代碼審 r5 I6)", sum(1 for ln in out.splitlines() if f"⚠ 第 {_scp_lineno(t10, '正文 [Scope')} 行:" in ln) == 2, out[-600:])

    # 代碼審 r5 C1:拿掉反引號後套用跟沒反引號的寫法相同的判法——[scope of work] 不報,所以 [`scope` of work]、[sc`o`pe of work] 也不報;
    # [scope:1]、[scope 1] 像標記開頭,所以 [`scope`:1]、[`scope` 1] 照報
    for w in ("[`scope` of work]", "[sc`o`pe of work]", "[`noclause` of work]", "[`scope`s]"):
        got = m._scope_mark_variants("說明 " + w + " 一句")
        check(f"S17 {w} → 不算疑似變體(跟沒反引號的寫法一致;代碼審 r5 C1)", got == [], repr(got))
    for w in ("[`scope`:1]", "[`scope` 1]", "[`scope`=1]", "[s`cope`：1]"):
        got = m._scope_mark_variants("說明 " + w + " 一句")
        check(f"S17 {w} → 照報疑似範圍回指(代碼審 r5 C1)", got == [(3, "scope")], repr(got))
    # 代碼審 r5 擴充變異補的:全形方頭括號開頭算疑似變體;沒收尾的反引號之後整段看不見,裡面的不報
    check("S17 【scope:2】 → 疑似範圍回指", m._scope_mark_variants("說明 【scope:2】") == [(3, "scope")], repr(m._scope_mark_variants("說明 【scope:2】")))
    check("S17 反引號裡的 [Scope:2] 與 [scope:9] → 不報", m._scope_mark_variants("寫了 `[Scope:2]` 與 `[scope:9]`") == [],
          repr(m._scope_mark_variants("寫了 `[Scope:2]` 與 `[scope:9]`")))
    t11 = _scp_plan(["1. 甲事", "2. 乙事"], [_scp_cl(1, 1), "- [S2] 當第 2 種輸入,系統應做第 2 件事 [test:t_red [noclause:只改文件說明]] [scope:2]"])
    rc, out = _scp_gate(kg, t11)
    check("S17 定義行 [test:] 括號裡的 [noclause:] → 只報「不在範圍項頂層編號行」、不報「寫在其他標記的括號裡」",
          f"⚠ 第 {_scp_lineno(t11, '[S2]')} 行:[noclause:只改文件說明] 不在範圍項頂層編號行,不算數" in out and "括號裡" not in out, out[-600:])
    for w in ("說明 `[scope:1]", "說明 `[\uff3d[scope:"):
        check(f"S17 {w!r}(沒收尾的反引號之後)→ 不報", m._scope_mark_variants(w) == [], repr(m._scope_mark_variants(w)))


@_scope_since("2000-01-01")
def t_spec_gate_scope_orphan_clause():
    """[S19] 新計劃範圍 1–3 都被 S1–S3 覆蓋、另有 S4 沒標 [scope:] → ✓、另印 ⚠「條款 S4 沒有 [scope:]」;S4 是 situation-rule 寫回的(帳上事件對得上)→ 不印;
    舊計劃不印孤兒條款。判準來源:預期值表 S19 兩列。翻紅釘:不扣人裁條款 → 第二條紅;不印孤兒 → 第一條紅。"""
    print("t_spec_gate_scope_orphan_clause")
    import json as _j
    m = _load_lumos_inproc()
    d, kg = _scp_repo("scp19")
    s4 = "- [S4] 當第 4 種輸入,系統應做第 4 件事 [test:t_green]"
    t = _scp_plan(["1. 甲事", "2. 乙事", "3. 丙事"], [_scp_cl(1, 1), _scp_cl(2, 2), _scp_cl(3, 3), s4])
    rc, out = _scp_gate(kg, t)
    check("S19 孤兒條款 S4 → ✓、另印 ⚠ 條款 S4 沒有 [scope:]", rc == 0 and "範圍覆蓋: ✓" in _scp_head(out)
          and "⚠ 條款 S4 沒有 [scope:],驗的範圍項不明" in out and "條款 S1 沒有" not in out, out[-800:])
    gl = d / "docs" / ".governance-log.jsonl"
    with open(gl, "a", encoding="utf-8") as fh:
        fh.write(_j.dumps({"ts": "2026-12-01T00:00:00+08:00", "commit": "c", "gate": "situation-rule", "kind": "situation-rule", "hard": False, "nodes": [],
                           "note": "x", "plan": "Projects/甲_計劃.md", "clause_id": "S4", "clause_sha": m._clause_sha(s4), "test_name": "t_green"},
                          ensure_ascii=False) + "\n")
    rc, out = _scp_gate(kg, t)
    check("S19 S4 是 situation-rule 寫回的(帳上事件對得上)→ 不印 S4", rc == 0 and "條款 S4 沒有" not in out, out[-800:])
    gl.unlink()
    _os_mod.environ["LUMOS_SCOPE_COVER_SINCE"] = "2099-01-01"
    rc, out = _scp_gate(kg, t)
    check("S19 舊計劃 → 不印孤兒條款", "條款 S4 沒有" not in out, out[-800:])

    # 代碼審 r1 E4:範圍節判不了覆蓋(不是頂層編號條列)時,不印孤兒條款
    _os_mod.environ["LUMOS_SCOPE_COVER_SINCE"] = "2000-01-01"
    rc, out = _scp_gate(kg, _scp_plan(["- 做:甲", "- 做:乙"], [_scp_cl(1)]))
    check("S19 新計劃範圍節判不了覆蓋 → 印 ⚠ 判不了、不印孤兒條款(代碼審 r1 E4)", "範圍節不是頂層編號條列" in out and "沒有 [scope:]" not in out, out[-600:])

    # 代碼審 r3 I6:孤兒條款提醒最多 5 行、超過印「…另 N 行」
    _os_mod.environ["LUMOS_SCOPE_COVER_SINCE"] = "2000-01-01"
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事"], [_scp_cl(1, 1)] + [_scp_cl(i) for i in range(2, 9)]))
    orph = [ln for ln in out.splitlines() if "沒有 [scope:]" in ln]
    check("S19 7 條孤兒條款 → 只列 5 行、另印「…另 2 行」(代碼審 r3 I6)", len(orph) == 5 and "…另 2 行" in out, "\n".join(orph) + out[-300:])

    # 代碼審 r3 機械式變異補的:只有寫錯的回指的條款不算孤兒(它會被列成寫錯)
    _os_mod.environ["LUMOS_SCOPE_COVER_SINCE"] = "2000-01-01"
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事"], [_scp_cl(1, 1), "- [S2] 當第 2 種輸入,系統應做第 2 件事 [test:t_red] [scope:a]"]))
    check("S19 只有 [scope:a] 的條款列寫錯、不列孤兒", "條款 S2 的範圍回指寫錯" in out and "條款 S2 沒有 [scope:]" not in out, out[-600:])

    # 代碼審 r4 I4:孤兒條款照條款號的數字排(S10 寫在 S2 前面、字串排也是 S10 在前)
    _os_mod.environ["LUMOS_SCOPE_COVER_SINCE"] = "2000-01-01"
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲事"], [_scp_cl(1, 1), _scp_cl(10), _scp_cl(2)]))
    orph = [ln.split("條款 ")[1].split(" ")[0] for ln in out.splitlines() if "沒有 [scope:]" in ln]
    check("S19 孤兒條款 S10、S2 → 照數字列 S2、S10(代碼審 r4 I4)", orph == ["S2", "S10"], repr(orph))


@_scope_since("2000-01-01")
def t_spec_gate_scope_duplicate_first_def():
    """[S20] [S5] … [scope:4] 定義兩次、範圍 1–4 其餘都有條款 → 範圍覆蓋算範圍項 4 有條款(✓);條款綁定那道照舊報重複定義。
    被遮蔽(合法定義後又出現在像清單的認不得的行)也照第一次定義那一行讀。判準來源:預期值表 S20。
    翻紅釘:重複定義的列不帶 scope → 範圍項 4 被列成沒有條款而紅。"""
    print("t_spec_gate_scope_duplicate_first_def")
    m = _load_lumos_inproc()
    d, kg = _scp_repo("scp20")
    s5 = "- [S5] 當第 5 種輸入,系統應做第 5 件事 [test:t_red] [scope:4]"
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲", "2. 乙", "3. 丙", "4. 丁"], [_scp_cl(1, 1), _scp_cl(2, 2), _scp_cl(3, 3), s5, s5.replace("[scope:4]", "")]))
    check("S20 [S5] 定義兩次 → 範圍覆蓋 ✓(範圍項 4 算有條款)", "範圍覆蓋: ✓" in _scp_head(out) and "範圍項 4 沒有" not in out, out[-800:])
    check("S20 條款綁定那道照舊報重複定義", rc == 1 and "重複定義" in out, out[-600:])
    rows = m.clause_bindings("# x\n\n" + s5 + "\n~ [S5] 像清單\n", {}, None, lambda _p: set(), lambda _p: "")
    sh = [r for r in rows if r["id"] == "S5"]
    check("S20 被遮蔽的列照第一次定義那一行讀 scope [4]", sh and sh[0]["state"] == "shadowed" and sh[0]["scope"] == [4], repr(sh)[:300])
    und = [r for r in m.clause_bindings("# x\n\n見 [S9] 的說明\n", {}, None, lambda _p: set(), lambda _p: "") if r["id"] == "S9"]
    check("S20 未定義引用的列 scope 是空陣列", und and und[0]["state"] == "undefined" and und[0]["scope"] == [] and und[0]["scope_bad"] == [], repr(und)[:300])

    # 代碼審 r3 機械式變異補的:重複定義的兩行都寫 [scope:] 不報錯位
    rc, out = _scp_gate(kg, _scp_plan(["1. 甲", "2. 乙", "3. 丙", "4. 丁"], [_scp_cl(1, 1), _scp_cl(2, 2), _scp_cl(3, 3), s5, s5]))
    check("S20 重複定義的第二行寫 [scope:4] 不算錯位", "範圍覆蓋: ✓" in _scp_head(out) and "不在條款定義行" not in out, out[-600:])


@_scope_since("2000-01-01")
def t_spec_gate_scope_block_event():
    """[S21] 新計劃範圍 3 沒條款、規格閘跑兩次 → 治理帳只多一筆 scope-missing(計劃、指紋);推送前擋下另記一筆 stage=push、推兩次也只一筆;
    舊計劃 ⚠ 提醒不寫;通過不寫。判準來源:〈範圍〉2 第五點、預期值表 S21 兩列。翻紅釘:拿掉去重 → 第一條紅;舊計劃也寫 → 舊計劃那條紅。"""
    print("t_spec_gate_scope_block_event")
    m = _load_lumos_inproc()
    d, kg = _scp_repo("scp21")
    t = _scp_plan(["1. 甲事", "2. 乙事", "3. 丙事"], [_scp_cl(1, 1), _scp_cl(2, 2)])
    _scp_gate(kg, t)
    _scp_gate(kg, t)
    ev = _hre_gov(d, "spec-gate", "scope-missing")
    check("S21 沒改過的新計劃跑兩次 → 一筆 scope-missing、hard、帶計劃與指紋", len(ev) == 1 and ev[0].get("plan") == "Projects/甲_計劃.md" and ev[0].get("hard") is True
          and isinstance(ev[0].get("fp"), str) and len(ev[0]["fp"]) == 64 and "stage" not in ev[0], repr(ev)[:600])
    _sg_commit(d, "plan")
    _psrc_push_inproc(m, kg, d, "HEAD~1..HEAD")
    _psrc_push_inproc(m, kg, d, "HEAD~1..HEAD")
    ev = _hre_gov(d, "spec-gate", "scope-missing")
    check("S21 推送前另記一筆 stage=push、推兩次也只一筆", len(ev) == 2 and sum(1 for e in ev if e.get("stage") == "push") == 1, repr(ev)[-500:])
    _scp_gate(kg, t.replace("3. 丙事", "3. 丙事 [noclause:只改文件說明]"))
    check("S21 通過 → 不寫", len(_hre_gov(d, "spec-gate", "scope-missing")) == 2)
    _os_mod.environ["LUMOS_SCOPE_COVER_SINCE"] = "2099-01-01"
    rc, out = _scp_gate(kg, t.replace("丙事", "丙事改"))
    check("S21 舊計劃 ⚠ 提醒 → 不寫", rc == 0 and "舊計劃" in _scp_head(out) and len(_hre_gov(d, "spec-gate", "scope-missing")) == 2, out[-400:])

    # 代碼審 r3 I6:事件指紋含問題清單——同一份計劃、問題變了要再記一筆
    _os_mod.environ["LUMOS_SCOPE_COVER_SINCE"] = "2000-01-01"
    d2, kg2 = _scp_repo("scp21b")
    _scp_gate(kg2, _scp_plan(["1. 甲事", "2. 乙事", "3. 丙事"], [_scp_cl(1, 1), _scp_cl(2, 2)]))
    _scp_gate(kg2, _scp_plan(["1. 甲事", "2. 乙事", "3. 丙事"], [_scp_cl(1, 1), _scp_cl(3, 3)]))
    ev2 = _hre_gov(d2, "spec-gate", "scope-missing")
    check("S21 同一份計劃問題清單變了 → 再記一筆、指紋不同(代碼審 r3 I6)", len(ev2) == 2 and ev2[0]["fp"] != ev2[1]["fp"], repr(ev2)[:500])

    # 代碼審 r3 機械式變異補的:事件說明是「計劃:問題以 ; 接起」前 300 字
    d4, kg4 = _scp_repo("scp21c")
    _scp_gate(kg4, _scp_plan(["1. 甲事", "2. 乙事", "3. 丙事"], [_scp_cl(1, 1)]))
    ev4 = _hre_gov(d4, "spec-gate", "scope-missing")
    want = "Projects/甲_計劃.md:範圍項 2 沒有條款回指、也沒寫 [noclause:理由]:「乙事」;範圍項 3 沒有條款回指、也沒寫 [noclause:理由]:「丙事」"
    check("S21 事件說明照寫(計劃:問題以 ; 接起)", len(ev4) == 1 and ev4[0].get("note") == want, repr(ev4)[:500])
    d5, kg5 = _scp_repo("scp21d")
    _scp_gate(kg5, _scp_plan([f"{i}. 第 {i} 項要做的事情寫得比較長一點" for i in range(1, 15)], [_scp_cl(1, 1)]))
    ev5 = _hre_gov(d5, "spec-gate", "scope-missing")
    check("S21 事件說明截到計劃名後 300 字", len(ev5) == 1 and len(ev5[0].get("note", "")) == len("Projects/甲_計劃.md:") + 300, repr(ev5)[:300])


@_scope_since("2000-01-01")
def t_spec_gate_push_scope_coverage():
    """[S6] 推送範圍改到一份範圍 3 沒條款的新計劃 → 推送前 ✗ 擋、標題寫「範圍覆蓋不合格」、建議寫補 [scope:N] 或 [noclause:];
    推送範圍只改程式檔(沒改這份計劃)→ 不因它擋。判準來源:預期值表 S6 兩列。翻紅釘:推送前不查範圍 → 第一條紅;不只查改到的計劃 → 第二條紅。"""
    print("t_spec_gate_push_scope_coverage")
    d, kg = _scp_repo("scp6")
    (kg / "Projects" / "甲_計劃.md").write_text(_scp_plan(["1. 甲事", "2. 乙事", "3. 丙事"], [_scp_cl(1, 1), _scp_cl(2, 2)]), encoding="utf-8")
    _sg_commit(d, "plan")
    r = _hre_push(d, kg, "HEAD~1..HEAD")
    check("S6 改到範圍 3 沒條款的新計劃 → rc 1、標題「1 份新計劃的範圍覆蓋不合格」", r.returncode == 1
          and "✗ — 1 份新計劃的範圍覆蓋不合格(範圍每一項要有條款回指或寫免條款):" in r.stdout, r.stdout[-800:])
    check("S6 原因列出範圍項 3、建議補 [scope:N] 或 [noclause:理由]", "範圍項 3" in r.stdout and "補 `[scope:N]` 或在範圍項寫 `[noclause:理由]`" in r.stdout
          and "把條款的測試做綠" not in r.stdout, r.stdout[-800:])
    (d / "scripts").mkdir(exist_ok=True)
    (d / "scripts" / "a.py").write_text("x = 1\n", encoding="utf-8")
    _sg_commit(d, "code only")
    r = _hre_push(d, kg, "HEAD~1..HEAD")
    check("S6 只改程式檔 → 不因這份計劃擋", r.returncode == 0 and "範圍覆蓋" not in r.stdout, r.stdout[-600:])

    # 代碼審 r2 I1:舊計劃(生效日 2099-01-01)被改到、有範圍項沒條款 → 推送前不擋、不寫 scope-missing
    _os_mod.environ["LUMOS_SCOPE_COVER_SINCE"] = "2099-01-01"
    n0 = len(_hre_gov(d, "spec-gate", "scope-missing"))
    (kg / "Projects" / "甲_計劃.md").write_text(_scp_plan(["1. 甲事", "2. 乙事", "3. 丙事改"], [_scp_cl(1, 1), _scp_cl(2, 2)]), encoding="utf-8")
    _sg_commit(d, "old plan")
    r = _hre_push(d, kg, "HEAD~1..HEAD")
    check("S6 舊計劃被改到、範圍項 3 沒條款 → 推送前 rc 0、不擋、不寫 scope-missing(代碼審 r2 I1)", r.returncode == 0 and "範圍覆蓋" not in r.stdout
          and len(_hre_gov(d, "spec-gate", "scope-missing")) == n0, r.stdout[-600:])

    # 代碼審 r3 機械式變異補的:推送前不該擋的三種與原因的寫法
    _os_mod.environ["LUMOS_SCOPE_COVER_SINCE"] = "2000-01-01"
    for name, text in (("X_調研", _scp_plan(["1. 甲事", "2. 乙事"], [_scp_cl(1, 1)])),
                       ("無條款_計劃", _scp_plan(["1. 甲事", "2. 乙事"], [])),
                       ("沒編號_計劃", _scp_plan(["- 做:甲"], [_scp_cl(1, 1)]))):
        (kg / "Projects" / f"{name}.md").write_text(text, encoding="utf-8")
        _sg_commit(d, name)
        r = _hre_push(d, kg, "HEAD~1..HEAD")
        check(f"S6 推送改到 {name}(不是計劃/沒有條款/範圍節判不了)→ 不因範圍覆蓋擋", r.returncode == 0 and "範圍覆蓋" not in r.stdout, r.stdout[-500:])
    firsts = [f"第 {i} 項要做的事情寫得比較長一點好讓原因超過四百字甲乙丙丁戊己庚" for i in range(1, 8)]
    (kg / "Projects" / "長_計劃.md").write_text(_scp_plan([f"{i}. {t}" for i, t in enumerate(firsts, 1)], [_scp_cl(1, 1)]), encoding="utf-8")
    _sg_commit(d, "long")
    r = _hre_push(d, kg, "HEAD~1..HEAD")
    msgs = [f"範圍項 {i} 沒有條款回指、也沒寫 [noclause:理由]:「{firsts[i - 1][:40]}」" for i in range(2, 8)]
    why = "Projects/長_計劃.md:新計劃的範圍覆蓋不合格——" + ";".join(msgs[:5]) + "(另有 1 處);補好後跑 lumos spec-gate '長_計劃' 看範圍覆蓋"
    check("S6 推送前原因列前 5 處、另有幾處、怎麼補", "[範圍覆蓋] " + why in r.stdout, r.stdout[-900:])
    evp = [e for e in _hre_gov(d, "spec-gate", "scope-missing") if e.get("stage") == "push" and e.get("plan") == "Projects/長_計劃.md"]
    check("S6 推送前事件說明是原因的前 400 字", len(evp) == 1 and evp[0].get("note") == why[:400] and len(why) > 400, repr(evp)[:300])
    (kg / "Projects" / "五_計劃.md").write_text(_scp_plan([f"{i}. 第 {i} 項" for i in range(1, 7)], [_scp_cl(1, 1)]), encoding="utf-8")
    _sg_commit(d, "five")
    r = _hre_push(d, kg, "HEAD~1..HEAD")
    check("S6 剛好 5 處 → 不帶「另有」", r.returncode == 1 and "Projects/五_計劃.md:新計劃的範圍覆蓋不合格" in r.stdout and "處);補好後跑" not in r.stdout, r.stdout[-600:])

    # 代碼審 r5 I1:放行那一邊——改到一份範圍每一項都有條款回指的新計劃 → rc 0、不印範圍覆蓋、不寫 scope-missing
    n0 = len(_hre_gov(d, "spec-gate", "scope-missing"))
    (kg / "Projects" / "全_計劃.md").write_text(_scp_plan(["1. 甲事", "2. 乙事"], [_scp_cl(1, 1), _scp_cl(2, 2)]), encoding="utf-8")
    _sg_commit(d, "full")
    r = _hre_push(d, kg, "HEAD~1..HEAD")
    check("S6 改到範圍全有條款的新計劃 → rc 0、不印範圍覆蓋、不寫 scope-missing(代碼審 r5 I1)", r.returncode == 0 and "範圍覆蓋" not in r.stdout
          and len(_hre_gov(d, "spec-gate", "scope-missing")) == n0, r.stdout[-600:])


@_scope_since("2000-01-01")
def t_spec_gate_push_scope_multi_plan():
    """推送範圍改到三份新計劃(檔名排序 丙、乙、甲):丙 缺範圍項 2、乙 全覆蓋、甲 缺範圍項 2 → 推送前範圍覆蓋那一圈回兩條原因(丙、甲),
    乙 不列;甲 只有一處問題不帶「另有」。前一份擋了不影響後面的判法。判準來源:〈範圍〉3(每份改到的計劃各自判)、預期值表 S6 原因格式;
    代碼審 r5 擴充變異(條件多加 or bad 讓後面的計劃被略過或多一條原因)。"""
    print("t_spec_gate_push_scope_multi_plan")
    m = _load_lumos_inproc()
    d, kg = _scp_repo("scp_multi")
    bad_plan = _scp_plan(["1. 甲事", "2. 乙事"], [_scp_cl(1, 1)])
    for name, text in (("丙", bad_plan), ("乙", _scp_plan(["1. 甲事"], [_scp_cl(1, 1)])), ("甲", bad_plan)):
        (kg / "Projects" / f"{name}_計劃.md").write_text(text, encoding="utf-8")
    _sg_commit(d, "three plans")
    touched = [f"docs/x-knowledge/Projects/{n}_計劃.md" for n in ("甲", "乙", "丙")]
    bad = m._spec_gate_push_scope(m.Env(kg), d, "docs/x-knowledge", touched)
    want = [f"[範圍覆蓋] Projects/{n}_計劃.md:新計劃的範圍覆蓋不合格——範圍項 2 沒有條款回指、也沒寫 [noclause:理由]:「乙事」;補好後跑 lumos spec-gate '{n}_計劃' 看範圍覆蓋"
            for n in ("丙", "甲")]
    check("推送前三份新計劃:丙、甲各一條原因、乙不列、不帶「另有」", bad == want, repr(bad)[:600])


@_scope_since("2000-01-01")
def t_spec_gate_push_scope_unreadable():
    """[S22] 推送範圍改到的新計劃不是 UTF-8 → ✗ 擋、原因寫「計劃讀不成文字,判不了範圍覆蓋」、不寫 scope-missing。
    寫法照 t_psrc_push_unreadable_blocks(讀不成文字的檔索引讀不出開頭欄位,模擬「索引時讀得到、這一圈讀時壞了」)。翻紅釘:讀不到就略過 → 紅。"""
    print("t_spec_gate_push_scope_unreadable")
    d, kg = _scp_repo("scp22")
    p = kg / "Projects" / "甲_計劃.md"
    p.write_text(_scp_plan(["1. 甲事"], [_scp_cl(1, 1)]), encoding="utf-8")
    _sg_commit(d, "plan")
    p.write_bytes(_scp_plan(["1. 甲事"], [_scp_cl(1, 1)]).encode("utf-8") + b"\n\xff\xfe bad\n")
    _sg_commit(d, "bad bytes")
    m = _load_lumos_inproc()
    oa = m._plan_sources_applies
    m._plan_sources_applies = lambda rel, n: str(rel).endswith("_計劃.md")
    try:
        rc, out = _psrc_push_inproc(m, kg, d, "HEAD~1..HEAD")
    finally:
        m._plan_sources_applies = oa
    check("S22 讀不成文字 → 擋、講判不了範圍覆蓋", rc == 1 and "[範圍覆蓋] Projects/甲_計劃.md:計劃讀不成文字(UnicodeDecodeError),判不了範圍覆蓋" in out, out[-800:])
    check("S22 讀不到不寫 scope-missing", not _hre_gov(d, "spec-gate", "scope-missing"))

    # 代碼審 r3 I6:讀計劃丟 OSError(這裡讓那個路徑變成目錄)也擋
    d3, kg3 = _scp_repo("scp22b")
    p3 = kg3 / "Projects" / "甲_計劃.md"
    p3.write_text(_scp_plan(["1. 甲事"], [_scp_cl(1, 1)]), encoding="utf-8")
    _sg_commit(d3, "plan")
    p3.write_text(_scp_plan(["1. 甲事", "2. 乙事"], [_scp_cl(1, 1)]), encoding="utf-8")
    _sg_commit(d3, "plan2")
    p3.unlink()
    p3.mkdir()
    m._plan_sources_applies = lambda rel, n: str(rel).endswith("_計劃.md")
    try:
        rc3, out3 = _psrc_push_inproc(m, kg3, d3, "HEAD~1..HEAD")
    finally:
        m._plan_sources_applies = oa
    check("S22 讀計劃丟 OSError(IsADirectoryError)→ 擋、講判不了範圍覆蓋(代碼審 r3 I6)", rc3 == 1
          and "[範圍覆蓋] Projects/甲_計劃.md:計劃讀不成文字(IsADirectoryError),判不了範圍覆蓋" in out3, out3[-600:])


@_scope_since("2000-01-01")
def t_spec_gate_push_scope_mixed_head():
    """[S23] 推送範圍改到的新計劃同時缺〈依據來源〉與範圍覆蓋 → 標題「1 份新計劃的〈依據來源〉不合格(…);另有 1 份新計劃的範圍覆蓋不合格:」,
    不提風險低留痕、不印「改動風險分級:light」;選擇點仍接在最後。判準來源:〈範圍〉3 標題、預期值表 S23。
    翻紅釘:範圍原因不分開算 → 標題變「2 項沒過…風險低計劃」而紅。"""
    print("t_spec_gate_push_scope_mixed_head")
    m = _load_lumos_inproc()
    head = m._spec_gate_push_bad_head([m._SOURCES_PUSH_TAG + "甲", m._SCOPE_PUSH_TAG + "甲"])
    check("S23 依據來源 + 範圍 → 各講各的", head == "1 份新計劃的〈依據來源〉不合格(每個機制一列,出處要讀者查得到);另有 1 份新計劃的範圍覆蓋不合格:", head)
    check("S23 只有範圍 → 範圍專屬標題", m._spec_gate_push_bad_head([m._SCOPE_PUSH_TAG + "甲", m._SCOPE_PUSH_TAG + "乙"])
          == "2 份新計劃的範圍覆蓋不合格(範圍每一項要有條款回指或寫免條款):")
    mix = m._spec_gate_push_bad_head([m._SCOPE_PUSH_TAG + "甲", "乙_計劃:條款測試紅"])
    check("S23 範圍 + 風險低 → 風險低照原本算、範圍接在後面", mix == "1 份風險低計劃沒過(風險低不派審,推送閘是它唯一的閘);另有 1 份新計劃的範圍覆蓋不合格:", mix)
    ch = type("L", (str,), {})(m._CHOICE_PUSH_TAG + "x")
    ch.lines = 2
    last = m._spec_gate_push_bad_head([m._SCOPE_PUSH_TAG + "甲", ch])
    check("S23 選擇點仍接在最後", last.startswith("1 份新計劃的範圍覆蓋不合格") and last.endswith("另有選擇點 2 行沒有有效處置(改動裡的選擇要有需求守著;論文 2.3):"), last)
    _os_mod.environ["LUMOS_PLAN_SOURCES_SINCE"] = "2000-01-01"
    try:
        d, kg = _psrc_repo("scp23")
        (kg / "Projects" / "甲_計劃.md").write_text(_scp_plan(["1. 甲事", "2. 乙事"], [_scp_cl(1, 1)]), encoding="utf-8")
        _sg_commit(d, "plan")
        rc, out = _psrc_push_inproc(m, kg, d, "HEAD~1..HEAD")
    finally:
        _os_mod.environ["LUMOS_PLAN_SOURCES_SINCE"] = "9999-12-31"
    check("S23 實跑:同時缺〈依據來源〉與範圍覆蓋 → 標題分開講、不提風險低、不印 light", rc == 1
          and "✗ — 1 份新計劃的〈依據來源〉不合格(每個機制一列,出處要讀者查得到);另有 1 份新計劃的範圍覆蓋不合格:" in out
          and "風險低" not in out and "light" not in out, out[-1000:])

    # 代碼審 r3 機械式變異補的:沒有範圍原因時尾段不印範圍覆蓋的補法
    import io, contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        m._spec_gate_push_bad_tail([m._SOURCES_PUSH_TAG + "甲"])
    check("S23 只有〈依據來源〉→ 尾段不印範圍覆蓋的補法", "範圍覆蓋:補" not in buf.getvalue() and "〈依據來源〉每個機制一列" in buf.getvalue(), buf.getvalue())


def t_spec_trace_scope_column():
    """[S7] spec-trace 人讀版每條條款後面印範圍回指(→ 範圍項 2)、最後一段「範圍覆蓋」列每個範圍項的條款(範圍項 1:沒有條款);
    --json:[S2] 定義兩次、另有「見 [S9]」→ 綁定都帶 scope(未定義的列是空陣列、重複定義的照第一次那一行)、頂層帶 scope_items、不崩;
    測試索引建不起來 → 綁定欄印「索引不可得」、範圍覆蓋段照樣列「範圍項 1:S1」;讀範圍項的函式丟例外 → 印「範圍欄不可得」、JSON scope_items 是 null 加 scope_error;
    計劃沒有 [SN] 的提早返回也帶 scope_items。判準來源:〈範圍〉4、預期值表 S7 三列。
    翻紅釘:範圍覆蓋段改吃 _clause_bindings_for 的結果 → 索引壞那條紅;例外不接 → 例外那條紅。"""
    print("t_spec_trace_scope_column")
    import json as _j, io, contextlib
    d, kg = _scp_repo("scp7")
    p = kg / "Projects" / "甲_計劃.md"
    p.write_text(_scp_plan(["1. 甲事", "2. 乙事"], [_scp_cl(1, 2)]), encoding="utf-8")
    r = run(kg, "spec-trace", "Projects/甲_計劃")
    s1 = next((ln for ln in r.stdout.splitlines() if "[S1]" in ln), "")
    check("S7 人讀版 [S1] 後面印 → 範圍項 2", s1.endswith("→ 範圍項 2"), r.stdout[-600:])
    check("S7 條款全綁、只有範圍項 1 沒條款 → rc 0(範圍欄只是資訊,不改離開碼;代碼審 r5 I4)", r.returncode == 0 and "範圍項 1:沒有條款" in r.stdout, r.stdout[-600:])
    p.write_text(_scp_plan(["1. 甲事"], [_scp_cl(1, 1), "- [S2] 當第 2 種輸入,系統應做第 2 件事 [scope:1]"]), encoding="utf-8")
    r = run(kg, "spec-trace", "Projects/甲_計劃")
    check("S7 範圍全覆蓋、但 S2 沒綁測試也沒寫靠人 → rc 1(代碼審 r5 I4)", r.returncode == 1 and "範圍項 1:S1、S2" in r.stdout, r.stdout[-600:])
    p.write_text(_scp_plan(["1. 甲事", "2. 乙事"], [_scp_cl(1, 2)]), encoding="utf-8")
    r = run(kg, "spec-trace", "Projects/甲_計劃")
    check("S7 範圍覆蓋段列「範圍項 1:沒有條款」「範圍項 2:S1」", "範圍項 1:沒有條款" in r.stdout and "範圍項 2:S1" in r.stdout, r.stdout[-600:])
    p.write_text(_scp_plan(["1. 甲事", "2. 乙事"], [_scp_cl(1, 1), _scp_cl(2, 2), _scp_cl(2, 1), "見 [S9] 的說明"]), encoding="utf-8")
    r = run(kg, "spec-trace", "Projects/甲_計劃", "--json")
    try:
        js = _j.loads(r.stdout)
    except ValueError:
        js = {}
    b = js.get("bindings") or {}
    check("S7 --json 不崩、rc 照舊(有重複定義=未標 → 1)", r.returncode == 1 and "Traceback" not in r.stderr and js, r.stderr[-600:])
    check("S7 一般 JSON:範圍算得出時沒有 scope_error 鍵、中文照原字印(代碼審 r5 擴充變異)", "scope_error" not in js and "Projects/甲_計劃.md" in r.stdout,
          r.stdout[-400:])
    check("S7 重複定義的照第一次那一行、未定義的是空陣列", (b.get("S2") or {}).get("scope") == [2] and (b.get("S9") or {}).get("scope") == []
          and (b.get("S1") or {}).get("scope") == [1], str(b)[:500])
    check("S7 頂層帶 scope_items(每項的編號、條款清單、noclause)", js.get("scope_items") == [{"no": 1, "clauses": ["S1"], "noclause": None},
                                                                          {"no": 2, "clauses": ["S2"], "noclause": None}], str(js.get("scope_items")))
    p.write_text(_scp_plan(["1. 甲事 [noclause:只改文件說明]"], []), encoding="utf-8")
    r = run(kg, "spec-trace", "Projects/甲_計劃", "--json")
    check("S7 計劃沒有 [SN] 的提早返回也帶 scope_items", _j.loads(r.stdout).get("scope_items") == [{"no": 1, "clauses": [], "noclause": "只改文件說明"}], r.stdout[-400:])
    js0 = _j.loads(r.stdout)
    check("S7 提早返回的 JSON:opt_in 是 false、沒有 scope_error 鍵、中文照原字印(代碼審 r5 擴充變異)",
          js0.get("opt_in") is False and "scope_error" not in js0 and "Projects/甲_計劃.md" in r.stdout, r.stdout[-400:])
    p.write_text(_scp_plan(["1. 甲事"], [_scp_cl(1, 1)]), encoding="utf-8")
    cfg = d / ".lumos" / "config.json"
    good = cfg.read_text(encoding="utf-8")
    cfg.write_text('{"platforms": {"app": {"profile": "不存在的設定"}}}', encoding="utf-8")   # 平台 profile 名未知 → load_platforms 丟 ValueError、索引建不起來
    try:
        r = run(kg, "spec-trace", "Projects/甲_計劃")
    finally:
        cfg.write_text(good, encoding="utf-8")
    check("S7 測試索引建不起來 → 綁定欄印「索引不可得」、範圍覆蓋段照樣列「範圍項 1:S1」", "索引不可得" in r.stdout and "範圍項 1:S1" in r.stdout
          and "範圍項 1:沒有條款" not in r.stdout, r.stdout[-600:] + r.stderr[-300:])
    m = _load_lumos_inproc()
    oi = m._scope_items

    def boom(_t):
        raise RuntimeError("讀範圍炸了")
    outs = []
    m._scope_items = boom
    try:
        for js_ in (False, True):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
                rc = m.cmd_spec_trace(m.Env(kg), "Projects/甲_計劃", as_json=js_)
            outs.append((rc, buf.getvalue()))
    finally:
        m._scope_items = oi
    check("S7 讀範圍項的函式丟例外 → 人讀版印「範圍欄不可得(…)」、不把範圍項印成沒有條款", "範圍欄不可得(" in outs[0][1] and "沒有條款" not in outs[0][1], outs[0][1][-500:])
    jj = _j.loads(outs[1][1]) if outs[1][1].strip().startswith("{") else {}
    check("S7 讀範圍項的函式丟例外 → JSON scope_items 是 null、帶 scope_error、rc 照舊", "scope_items" in jj and jj["scope_items"] is None
          and "讀範圍炸了" in str(jj.get("scope_error")) and outs[1][0] == outs[0][0] == 0, outs[1][1][-500:])

    # 代碼審 r1 E1/C2/S1:免條款理由只算看得見的字、印出乾淨;人讀版看不見的字用 \\u 跳脫印出
    p.write_text(_scp_plan(["1. 甲 [noclause:`碼` 只改文件說明]", "2. 乙 [noclause:只改\u200b文件\U000e0041說明]"], [_scp_cl(1, 1)]), encoding="utf-8")
    r = run(kg, "spec-trace", "Projects/甲_計劃")
    rj = run(kg, "spec-trace", "Projects/甲_計劃", "--json")
    items = _j.loads(rj.stdout).get("scope_items") if rj.stdout.strip().startswith("{") else None
    check("S7 免條款理由不含 NUL、反引號那段不算(人讀版與 JSON)", "\x00" not in r.stdout and "範圍項 1:S1" in r.stdout
          and items and items[1]["noclause"] == "只改\u200b文件\U000e0041說明" and "\x00" not in rj.stdout, r.stdout[-400:] + rj.stdout[-300:])
    check("S7 人讀版理由裡的零寬與標籤字元印成看得見的跳脫(代碼審 r1 S1)", "免條款(只改\\u200b文件\\U000e0041說明)" in r.stdout and "\u200b" not in r.stdout,
          r.stdout[-400:])

    # 代碼審 r3 機械式變異補的:spec-trace 範圍段的寫法
    p.write_text(_scp_plan(["1. 甲事", "2. 乙 [noclause:" + "理" * 90 + "]"], [_scp_cl(1, 1), _scp_cl(2, 1)]), encoding="utf-8")
    r = run(kg, "spec-trace", "Projects/甲_計劃")
    check("S7 範圍覆蓋段:標題一行、同一項多條以「、」接、免條款理由只印前 80 字", "\n範圍覆蓋:\n" in r.stdout and "範圍項 1:S1、S2" in r.stdout
          and f"範圍項 2:免條款({'理' * 80})" in r.stdout, r.stdout[-500:])
    p.write_text(_scp_plan(["- 做:甲"], [_scp_cl(1, 1)]), encoding="utf-8")
    r = run(kg, "spec-trace", "Projects/甲_計劃")
    check("S7 沒有頂層編號的範圍節 → 印一行說明", "範圍覆蓋:—(計劃沒有頂層編號的 ## 範圍 或 ## 做法 節)" in r.stdout, r.stdout[-400:])
    m = _load_lumos_inproc()
    oi = m._scope_items

    def boom2(_t):
        raise RuntimeError("長" * 300)
    m._scope_items = boom2
    try:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            m.cmd_spec_trace(m.Env(kg), "Projects/甲_計劃")
        bj = io.StringIO()
        with contextlib.redirect_stdout(bj), contextlib.redirect_stderr(io.StringIO()):
            m.cmd_spec_trace(m.Env(kg), "Projects/甲_計劃", as_json=True)
    finally:
        m._scope_items = oi
    err = "RuntimeError: " + "長" * 300
    check("S7 範圍欄不可得的原因截到 200 字(人讀版與 JSON)", f"範圍欄不可得({err[:200]})" in buf.getvalue() and _j.loads(bj.getvalue()).get("scope_error") == err[:200],
          buf.getvalue()[-300:])

    # 代碼審 r4 I4、R1:同一範圍項的條款照條款號的數字排(S10 寫在 S2 前面);每項的清單各自一份
    p.write_text(_scp_plan(["1. 甲事", "2. 乙事", "3. 丙事"], [_scp_cl(10, 1), _scp_cl(2, "1,3"), _scp_cl(3, 3)]), encoding="utf-8")
    r = run(kg, "spec-trace", "Projects/甲_計劃")
    rj = run(kg, "spec-trace", "Projects/甲_計劃", "--json")
    items = _j.loads(rj.stdout).get("scope_items") if rj.stdout.strip().startswith("{") else None
    check("S7 範圍項 1 的條款 S10、S2 → 列成 S2、S10(代碼審 r4 I4)", "範圍項 1:S2、S10" in r.stdout and "範圍項 2:沒有條款" in r.stdout
          and "範圍項 3:S2、S3" in r.stdout, r.stdout[-500:])
    check("S7 JSON scope_items 條款照數字排", items == [{"no": 1, "clauses": ["S2", "S10"], "noclause": None}, {"no": 2, "clauses": [], "noclause": None},
                                                      {"no": 3, "clauses": ["S2", "S3"], "noclause": None}], repr(items))


_CKS_PLAN = """---
type: project
status: {status}
lands_in:
  - "[[Systems/選擇]]"
---
# 選擇_計劃

## 範圍

{scope}

## 驗收條款

{clauses}
"""


def _cks_plan(scope, clauses, status="doing"):
    return _CKS_PLAN.format(status=status, scope="\n".join(scope), clauses="\n".join(clauses) + "\n")


def _cks_cl(i, test, scope=None):
    return f"- [S{i}] 當使用者給第 {i} 種輸入,系統 應 顯示第 {i} 種結果 [test:{test}]" + (f" [scope:{scope}]" if scope is not None else "")


def _cks_write(root, rel, text, msg="改計劃"):
    """在 feat/sit 上改一份圖譜檔、提交成新的 HEAD(choice-points 讀被讀版本 = HEAD 的樹)。"""
    p = Path(root) / _KSP_V / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    _ckp_commit(root, None, msg=msg)


def _cks_after(out, loc):
    """choice-points/choice-kill 輸出裡某個存活行之後的那幾行:(存活行, 它下一行, 範圍提示行或 None)。範圍提示行在「為什麼」「怎麼殺掉它」「觀測」
    那幾行之後(Projects/選擇點存活分得開的輸入_計劃 範圍 1 行的順序:三種行都略過再找範圍項)。"""
    lines = out.splitlines()
    i = next((k for k, ln in enumerate(lines) if ln.lstrip().startswith(loc)), None)
    if i is None:
        return "", "", None
    j = i + 1
    while j < len(lines) and lines[j].startswith(("      為什麼行為不同", "      怎麼殺掉它:", "      觀測:")):
        j += 1
    nxt = lines[i + 1] if i + 1 < len(lines) else ""
    hint = lines[j] if j < len(lines) and "範圍項:" in lines[j] else None
    return lines[i], nxt, hint


def _cks_points_inproc(root, fake, hint=None):
    """行程內跑 choice-points;hint 給了就暫時換掉 _choice_scope_hint → (rc, 標準輸出)。"""
    def fn(mm):
        orig = mm._choice_scope_hint
        if hint is not None:
            mm._choice_scope_hint = hint
        try:
            return mm.cmd_choice_points(mm.Env(Path(root) / _KSP_V), diff="main..HEAD", repo=str(root))
        finally:
            mm._choice_scope_hint = orig
    rc, out, _err = _ckm_inproc(root, fake, fn)
    return rc, out


def t_choice_points_scope_hint_route1():
    """[S8] 存活行經過條款 選擇_計劃#S1(覆蓋分類有效)、被讀版本裡 S1 帶 [scope:2] → choice-points 在「為什麼」那一行之後印
    「    範圍項:Projects/選擇_計劃 第 2 項(條款 S1、S2)」,存活行與它的下一行跟沒有提示時逐字相同;帳上經過 #S1、被讀版本已沒有 S1 → 不用路一、退回路二。
    判準來源:〈範圍〉5 路一與印法、預期值表 S8 兩列。翻紅釘:路一不查條款仍存在 → 第二條仍印第 2 項而紅;印在存活行前 → 位置那條紅。"""
    print("t_choice_points_scope_hint_route1")
    roots = []
    try:
        plan = _cks_plan(["1. 甲事", "2. 乙事", "3. 丙事"], [_cks_cl(1, "alphaCase", 2), _cks_cl(2, "bravoCase", 2)])
        root, fake = _ckc_repo(1, {"__cov__": {"pass": {"alphaCase": [1]}}}, extra={f"{_KSP_V}/Projects/選擇_計劃.md": plan})
        roots += [root, fake]
        r = _ckc_run(root, fake)
        rc, out = _cks_points_inproc(root, fake)
        rc0, out0 = _cks_points_inproc(root, fake, hint=lambda *a: None)
        sv, nxt, hint = _cks_after(out, _ck_loc(1))
        sv0, nxt0, _h0 = _cks_after(out0, _ck_loc(1))
        check("S8 前置:存活、經過 Projects/選擇_計劃#S1(覆蓋分類有效)", "存活" in sv and "經過 Projects/選擇_計劃#S1" in sv, f"{out[-800:]}\n{r.stderr[-400:]}")
        check("S8 印「    範圍項:Projects/選擇_計劃 第 2 項(條款 S1、S2)」", hint == "    範圍項:Projects/選擇_計劃 第 2 項(條款 S1、S2)", f"{hint!r}\n{out[-600:]}")
        check("S8 存活行與它的下一行跟沒有提示時逐字相同、rc 相同", (sv, nxt) == (sv0, nxt0) and rc == rc0 and out0.count("範圍項:") == 0,
              f"{sv!r}\n{sv0!r}\n{nxt!r}\n{nxt0!r}")
        # 被讀版本的計劃把 S1 改號成 S7(測試不變)、範圍 3 帶家節點連結 → 路一查不到 S1、退回路二
        _cks_write(root, "Projects/選擇_計劃.md", _cks_plan(["1. 甲事", "2. 乙事", "3. 丙事 [[Systems/選擇]]"],
                                                          [_cks_cl(7, "alphaCase", 2), _cks_cl(2, "bravoCase", 2)]))
        rc, out = _cks_points_inproc(root, fake)
        sv, _nxt, hint = _cks_after(out, _ck_loc(1))
        check("S8 前置:改號後覆蓋分類仍有效(還是經過 #S1)", "經過 Projects/選擇_計劃#S1" in sv and "未判讀" in sv, out[-600:])
        check("S8 帳上經過 #S1 但被讀版本已沒有 S1 → 不用路一、退回路二(印第 3 項)", hint == "    範圍項:Projects/選擇_計劃 第 3 項(還沒有條款)", f"{hint!r}\n{out[-600:]}")
    finally:
        _ck_cleanup(*roots)


def t_choice_points_scope_hint_route2():
    """[S9] 存活行沒有有效的條款經過(沒開覆蓋)、檔的家是 Systems/選擇、範圍 4 的子項帶 [[Systems/選擇]] → 印「範圍項:Projects/選擇_計劃 第 4 項」;
    路二命中 5 項 → 列 3 項、後面「…另 2 項」;反引號裡的 [[Systems/選擇]] 不算、兩條路都查不到 → 不印範圍那一行。判準來源:〈範圍〉5 路二、預期值表 S9 三列。
    翻紅釘:不看子項 → 第一條紅;不截 3 項 → 第二條紅;反引號裡也算 → 第三條紅。"""
    print("t_choice_points_scope_hint_route2")
    roots = []
    try:
        five = [f"{i}. 第 {i} 事 [[Systems/選擇]]" for i in range(1, 6)]
        root, fake = _ckc_repo(1, {}, cov=False, extra={f"{_KSP_V}/Projects/選擇_計劃.md": _cks_plan(five, [_cks_cl(1, "alphaCase", 1), _cks_cl(2, "bravoCase", 1)])})
        roots += [root, fake]
        r = _ckc_run(root, fake)
        rc, out = _cks_points_inproc(root, fake)
        sv, _n, hint = _cks_after(out, _ck_loc(1))
        check("S9 前置:存活、沒有有效覆蓋(未分類)", "存活" in sv and sv.endswith("未分類"), f"{out[-600:]}\n{r.stderr[-400:]}")
        check("S9 路二命中 5 項 → 列 3 項、「…另 2 項」", hint == "    範圍項:Projects/選擇_計劃 第 1 項(條款 S1、S2);Projects/選擇_計劃 第 2 項(還沒有條款);"
              "Projects/選擇_計劃 第 3 項(還沒有條款)…另 2 項", f"{hint!r}")
        _cks_write(root, "Projects/選擇_計劃.md", _cks_plan(["1. 甲事", "2. 乙事", "3. 丙事", "4. 丁事", "   - 子項落在 [[Systems/選擇]]"],
                                                          [_cks_cl(1, "alphaCase", 1), _cks_cl(2, "bravoCase", 4)]))
        rc, out = _cks_points_inproc(root, fake)
        _sv, _n, hint = _cks_after(out, _ck_loc(1))
        check("S9 範圍 4 的子項帶 [[Systems/選擇]] → 印第 4 項", hint == "    範圍項:Projects/選擇_計劃 第 4 項(條款 S2)", f"{hint!r}\n{out[-500:]}")
        _cks_write(root, "Projects/選擇_計劃.md", _cks_plan(["1. 甲事", "2. 乙事 `[[Systems/選擇]]`"], [_cks_cl(1, "alphaCase", 1), _cks_cl(2, "bravoCase", 2)]))
        rc, out = _cks_points_inproc(root, fake)
        check("S9 反引號裡的連結不算、兩條路都查不到 → 不印範圍那一行", "範圍項:" not in out and _ck_loc(1) in out, out[-500:])
    finally:
        _ck_cleanup(*roots)

    # 代碼審 r1 A1:路二的連結解析走既有 link_target(.md 尾巴、別名、錨點、NFD 字形都要命中),家節點名那一側同一套
    m = _load_lumos_inproc()
    kg = mkvault()
    (kg / "Systems" / "規格閘.md").write_text("---\ntype: system\nstatus: doing\nabout_code:\n  - app/F.kt\n---\n# 規格閘\n", encoding="utf-8")
    (kg / "Systems" / "Cafe\u0301.md").write_text("---\ntype: system\nstatus: doing\nabout_code:\n  - app/F.kt\n---\n# Café\n", encoding="utf-8")
    env = m.Env(kg)
    tidx = (None, {}, None, lambda _p: set(), lambda _p: "", None)
    for lk in ("[[Systems/規格閘.md]]", "[[Systems/規格閘|別名]]", "[[Systems/規格閘#錨]]", "[[Systems/Caf\u00e9]]", "[[Systems/Cafe\u0301]]"):
        text = "---\ntype: project\nstatus: doing\n---\n# 甲\n\n## 範圍\n\n1. 甲事 " + lk + "\n"
        ctx = m._ChoiceLayerCtx(lambda _p, t=text: t, lambda _r: None, tidx)
        got = m._choice_scope_hint({"file": "app/F.kt"}, (None, None, False), ctx, {"live": ["Projects/甲_計劃.md"], "tenv": env})
        check(f"S9 路二連結 {lk!r} 命中家節點(代碼審 r1 A1)", got == "範圍項:Projects/甲_計劃 第 1 項(還沒有條款)", repr(got))
    # 家節點名那一側跟守的測試排序共用同一套正規化:NFD 檔名的家、計劃 lands_in 寫 NFC 連結,也算「連到這支檔的家」→ 那份計劃的測試排前面
    (kg / "Projects" / "甲_計劃.md").write_text("---\ntype: project\nstatus: doing\nlands_in:\n  - \"[[Systems/Caf\u00e9]]\"\n---\n# 甲\n", encoding="utf-8")
    (kg / "Projects" / "乙_計劃.md").write_text("---\ntype: project\nstatus: doing\n---\n# 乙\n", encoding="utf-8")
    (kg / "Systems" / "規格閘.md").unlink()
    env2 = m.Env(kg)
    tests = [{"name": "far", "keys": [("Projects/乙_計劃.md", 1)]}, {"name": "near", "keys": [("Projects/甲_計劃.md", 1)]}]
    order = [t["name"] for t in m._choice_test_order({"tenv": env2, "live": ["Projects/乙_計劃.md", "Projects/甲_計劃.md"], "tests": tests}, "app/F.kt")]
    check("S9 守的測試排序:NFD 檔名的家、NFC 連結的計劃算近 → 排前面(代碼審 r1 A1 同一套)", order == ["near", "far"], str(order))
    _ck_cleanup(kg.parent)

    # 代碼審 r2 I4:頂層散文後的縮排子項帶家節點連結 → 路二不指到前一項
    text = "---\ntype: project\nstatus: doing\n---\n# 甲\n\n## 範圍\n\n1. 甲事\n一句頂層散文\n   - 子項 [[Systems/Caf\u00e9]]\n2. 乙事\n"
    ctx = m._ChoiceLayerCtx(lambda _p, t=text: t, lambda _r: None, tidx)
    got = m._choice_scope_hint({"file": "app/F.kt"}, (None, None, False), ctx, {"live": ["Projects/甲_計劃.md"], "tenv": env2})
    check("S9 頂層散文後子項的連結不算前一項的(代碼審 r2 I4)", got is None, repr(got))
    # 代碼審 r3 機械式變異補的:路一查得到就不走路二;剛好 3 項不印「…另」
    text = ("---\ntype: project\nstatus: doing\n---\n# 甲\n\n## 範圍\n\n1. 甲事 [[Systems/Caf\u00e9]]\n2. 乙事\n\n## 驗收條款\n\n"
            "- [S1] 當 x,應 y [test:t_a] [scope:2]\n")
    ctx = m._ChoiceLayerCtx(lambda _p, t=text: t, lambda _r: None, tidx)
    got = m._choice_scope_hint({"file": "app/F.kt"}, (None, {"reach": "clause", "reach_clauses": ["Projects/甲_計劃#S1"]}, True), ctx,
                               {"live": ["Projects/甲_計劃.md"], "tenv": env2})
    check("S9 路一查得到 → 只列路一的範圍項、不再加路二的", got == "範圍項:Projects/甲_計劃 第 2 項(條款 S1)", repr(got))
    text = "---\ntype: project\nstatus: doing\n---\n# 甲\n\n## 範圍\n\n" + "".join(f"{i}. 第 {i} 事 [[Systems/Caf\u00e9]]\n" for i in range(1, 4))
    ctx = m._ChoiceLayerCtx(lambda _p, t=text: t, lambda _r: None, tidx)
    got = m._choice_scope_hint({"file": "app/F.kt"}, (None, None, False), ctx, {"live": ["Projects/甲_計劃.md"], "tenv": env2})
    check("S9 路二剛好 3 項 → 全列、不印「…另」", got == "範圍項:Projects/甲_計劃 第 1 項(還沒有條款);Projects/甲_計劃 第 2 項(還沒有條款);Projects/甲_計劃 第 3 項(還沒有條款)", repr(got))
    # 代碼審 r5 I2:範圍項只連到別的 Systems 節點(不是改到的檔的家)→ 路二不算、不印;同一份改連到家 → 印(兩邊各一)
    for lk, want in (("[[Systems/別的節點]]", None), ("[[Systems/Caf\u00e9]]", "範圍項:Projects/甲_計劃 第 1 項(還沒有條款)")):
        text = "---\ntype: project\nstatus: doing\n---\n# 甲\n\n## 範圍\n\n1. 甲事 " + lk + "\n"
        ctx = m._ChoiceLayerCtx(lambda _p, t=text: t, lambda _r: None, tidx)
        got = m._choice_scope_hint({"file": "app/F.kt"}, (None, None, False), ctx, {"live": ["Projects/甲_計劃.md"], "tenv": env2})
        check(f"S9 路二範圍項只連 {lk} → {want!r}(代碼審 r5 I2)", got == want, repr(got))
    # 代碼審 r5 擴充變異補的(預期值照〈範圍〉5 路一路二手寫)
    texts = {"Projects/空_計劃.md": "", "Projects/甲_計劃.md": "---\ntype: project\nstatus: doing\n---\n# 甲\n\n## 範圍\n\n1. 甲事 [[Systems/Caf\u00e9]]\n"
             "2. 乙事\n\n## 驗收條款\n\n- [S1] 當 x,應 y [test:t_a] [scope:2]\n"}
    ctx = m._ChoiceLayerCtx(lambda p_: texts.get(p_), lambda _r: None, tidx)
    g2 = {"live": ["Projects/空_計劃.md", "Projects/甲_計劃.md"], "tenv": env2}
    got = m._choice_scope_hint({"file": "app/F.kt"}, (None, None, False), ctx, g2)
    check("S9 候選計劃有一份是空文字 → 照查其他計劃、印甲的第 1 項", got == "範圍項:Projects/甲_計劃 第 1 項(還沒有條款)", repr(got))
    got = m._choice_scope_hint({"file": "app/F.kt"}, (None, {"reach": "clause"}, True), ctx, g2)
    check("S9 reach 是經過條款但沒帶條款清單 → 路一查不到、退回路二(第 1 項)", got == "範圍項:Projects/甲_計劃 第 1 項(還沒有條款)", repr(got))
    got = m._choice_scope_hint({"file": "app/F.kt"}, (None, {"reach": "tests", "reach_clauses": ["Projects/甲_計劃#S1"]}, True), ctx, g2)
    check("S9 reach 不是經過條款(帶了條款清單也不算)→ 不用路一、退回路二(第 1 項,不是 S1 指的第 2 項)",
          got == "範圍項:Projects/甲_計劃 第 1 項(還沒有條款)", repr(got))
    dup = "---\ntype: project\nstatus: doing\n---\n# 甲\n\n## 範圍\n\n1. 甲事 [[Systems/Caf\u00e9]]\n1. 再一項 [[Systems/Caf\u00e9]]\n"
    ctx = m._ChoiceLayerCtx(lambda _p, t=dup: t, lambda _r: None, tidx)
    got = m._choice_scope_hint({"file": "app/F.kt"}, (None, None, False), ctx, {"live": ["Projects/甲_計劃.md"], "tenv": env2})
    check("S9 路二兩個範圍項編號重複(都是 1)→ 第 1 項只列一次", got == "範圍項:Projects/甲_計劃 第 1 項(還沒有條款)", repr(got))
    sub = "---\ntype: project\nstatus: doing\n---\n# 甲\n\n## 範圍\n\n1. 甲事\n   - 子項 `[[Systems/Caf\u00e9]]`\n"
    ctx = m._ChoiceLayerCtx(lambda _p, t=sub: t, lambda _r: None, tidx)
    got = m._choice_scope_hint({"file": "app/F.kt"}, (None, None, False), ctx, {"live": ["Projects/甲_計劃.md"], "tenv": env2})
    check("S9 子項反引號裡的家節點連結不算 → 不印", got is None, repr(got))
    for gd in ({}, None):
        got = m._choice_scope_fill(gd, ctx, {("app/F.kt", "f"): (None, None, False)}, [("app/F.kt", "f")])
        check(f"S9 guard 是 {gd!r} → 不提示、回空字典", got == {}, repr(got))


def t_choice_points_scope_hint_live_only():
    """[S24] 路二命中的範圍項屬於 status: done(這次沒改到它)的計劃 → 不列;同一份改成 doing(進行中)→ 列。判準來源:〈範圍〉5 候選計劃、預期值表 S24。
    翻紅釘:候選改成全部計劃 → 第一條紅。"""
    print("t_choice_points_scope_hint_live_only")
    roots = []
    try:
        other = "---\ntype: project\nstatus: {st}\n---\n# 乙_計劃\n\n## 範圍\n\n1. 甲事\n2. 乙事\n3. 丙事\n4. 丁事 [[Systems/選擇]]\n"
        root, fake = _ckc_repo(1, {}, cov=False, extra={f"{_KSP_V}/Projects/乙_計劃.md": other.format(st="done")})
        roots += [root, fake]
        _ckc_run(root, fake)
        rc, out = _cks_points_inproc(root, fake)
        check("S24 前置:有存活行", "存活" in _cks_after(out, _ck_loc(1))[0], out[-500:])
        check("S24 已結案(done、沒改到)的計劃範圍項 4 → 不列", "範圍項:" not in out, out[-500:])
        _cks_write(root, "Projects/乙_計劃.md", other.format(st="doing"))
        rc, out = _cks_points_inproc(root, fake)
        check("S24 對照:改成 doing → 列「Projects/乙_計劃 第 4 項」", _cks_after(out, _ck_loc(1))[2] == "    範圍項:Projects/乙_計劃 第 4 項(還沒有條款)", out[-500:])
    finally:
        _ck_cleanup(*roots)

    # 代碼審 r1 I1:路一經過的條款屬於已結案計劃(不在 guard["live"])→ 不列
    m = _load_lumos_inproc()
    kg = mkvault()
    env = m.Env(kg)
    tidx = (None, {}, None, lambda _p: set(), lambda _p: "", None)
    text = "---\ntype: project\nstatus: done\n---\n# 乙\n\n## 範圍\n\n1. 甲事\n2. 乙事\n\n## 驗收條款\n\n- [S1] 當 x,應 y [test:t_a] [scope:2]\n"
    ctx = m._ChoiceLayerCtx(lambda _p: text, lambda _r: None, tidx)
    seg = (None, {"reach": "clause", "reach_clauses": ["Projects/乙_計劃#S1"]}, True)
    closed = m._choice_scope_hint({"file": "app/F.kt"}, seg, ctx, {"live": [], "tenv": env})
    opened = m._choice_scope_hint({"file": "app/F.kt"}, seg, ctx, {"live": ["Projects/乙_計劃.md"], "tenv": env})
    check("S24 路一經過的條款屬於已結案計劃 → 不列(代碼審 r1 I1)", closed is None, repr(closed))
    check("S24 對照:同一條在進行中計劃 → 列第 2 項", opened == "範圍項:Projects/乙_計劃 第 2 項(條款 S1)", repr(opened))
    _ck_cleanup(kg.parent)

    # 代碼審 r3 I4:路一的 reach 無效 → 不用路一(這裡也沒有路二可走)、不印
    bad = m._choice_scope_hint({"file": "app/F.kt"}, (None, {"reach": "clause", "reach_clauses": ["Projects/乙_計劃#S1"]}, False), ctx,
                               {"live": ["Projects/乙_計劃.md"], "tenv": env})
    check("S24 路一 reach 無效 → 不印(代碼審 r3 I4)", bad is None, repr(bad))
    odd = m._choice_scope_hint({"file": "app/F.kt"}, (None, {"reach": "clause", "reach_clauses": ["Projects/乙_計劃", "Projects/乙_計劃#S1"]}, True), ctx,
                               {"live": ["Projects/乙_計劃.md"], "tenv": env})
    check("S24 帳上經過條款有一筆不是「計劃#S<n>」形狀 → 跳過那筆、其餘照算(代碼審 r3 機械式變異)", odd == "範圍項:Projects/乙_計劃 第 2 項(條款 S1)", repr(odd))
    text2 = text.replace("[test:t_a] [scope:2]\n", "[test:t_a] [scope:2]\n- [S2] 當 z,應 w [test:t_b] [scope:2]\n")
    ctx2 = m._ChoiceLayerCtx(lambda _p: text2, lambda _r: None, tidx)
    two = m._choice_scope_hint({"file": "app/F.kt"}, (None, {"reach": "clause", "reach_clauses": ["Projects/乙_計劃#S1", "Projects/乙_計劃#S2"]}, True), ctx2,
                               {"live": ["Projects/乙_計劃.md"], "tenv": env})
    check("S24 經過的兩條條款指同一範圍項 → 那一項只列一次", two == "範圍項:Projects/乙_計劃 第 2 項(條款 S1、S2)", repr(two))
    check("S24 沒有讀端現場 → 不提示(回空字典)", m._choice_scope_fill({"live": []}, None, {("F", "f"): (None, None, False)}, [("F", "f")]) == {}, "")

    # 代碼審 r4 E2:路一只列範圍裡存在的項([scope:999,1] 只列第 1 項);I4:同一項的條款照數字排(S10 寫在 S2 前面)
    text3 = ("---\ntype: project\nstatus: doing\n---\n# 乙\n\n## 範圍\n\n1. 甲事\n2. 乙事\n\n## 驗收條款\n\n"
             "- [S10] 當 x,應 y [test:t_a] [scope:999,1]\n- [S2] 當 z,應 w [test:t_b] [scope:1]\n")
    ctx3 = m._ChoiceLayerCtx(lambda _p: text3, lambda _r: None, tidx)
    got = m._choice_scope_hint({"file": "app/F.kt"}, (None, {"reach": "clause", "reach_clauses": ["Projects/乙_計劃#S10"]}, True), ctx3,
                               {"live": ["Projects/乙_計劃.md"], "tenv": env})
    check("S24 路一 [scope:999,1] → 只列第 1 項、條款照數字列 S2、S10(代碼審 r4 E2、I4)", got == "範圍項:Projects/乙_計劃 第 1 項(條款 S2、S10)", repr(got))
    got = m._choice_scope_hint({"file": "app/F.kt"}, (None, {"reach": "clause", "reach_clauses": ["Projects/乙_計劃#S10"]}, True),
                               m._ChoiceLayerCtx(lambda _p: text3.replace("[scope:999,1]", "[scope:999]"), lambda _r: None, tidx),
                               {"live": ["Projects/乙_計劃.md"], "tenv": env})
    check("S24 路一只指到不存在的項 → 不印(也沒有路二可走)", got is None, repr(got))
    # 代碼審 r4 機械式變異補的:帳上經過條款混了一筆不是字串的值(帳是 JSON、型別不保證)→ 跳過那筆、其餘照算,不讓整行提示丟失
    try:
        mixed = m._choice_scope_hint({"file": "app/F.kt"}, (None, {"reach": "clause", "reach_clauses": [7, "Projects/乙_計劃#S1"]}, True), ctx,
                                     {"live": ["Projects/乙_計劃.md"], "tenv": env})
    except Exception as e:
        mixed = f"丟例外 {e.__class__.__name__}"
    check("S24 帳上經過條款有一筆是數字 7 → 跳過、照列第 2 項", mixed == "範圍項:Projects/乙_計劃 第 2 項(條款 S1)", repr(mixed))
    two_s = m._choice_scope_hint({"file": "app/F.kt"}, (None, {"reach": "clause", "reach_clauses": ["Projects/乙_計劃#S1#S2"]}, True), ctx,
                                 {"live": ["Projects/乙_計劃.md"], "tenv": env})
    check("S24 帳上經過條款寫成「計劃#S1#S2」(不是「計劃#S<n>」形狀)→ 不算經過 S1、不印", two_s is None, repr(two_s))

    # 代碼審 r5 R1:路一經過同一份計劃的三條條款 → 那份計劃的範圍項只取一次(不是每條條款各取一次);輸出跟原本一樣
    text4 = ("---\ntype: project\nstatus: doing\n---\n# 乙\n\n## 範圍\n\n1. 甲事\n2. 乙事\n\n## 驗收條款\n\n"
             "- [S1] 當 x,應 y [test:t_a] [scope:1]\n- [S2] 當 z,應 w [test:t_b] [scope:2]\n- [S3] 當 u,應 v [test:t_c] [scope:2]\n")
    ctx4 = m._ChoiceLayerCtx(lambda _p: text4, lambda _r: None, tidx)
    calls = []
    orig_si = ctx4.scope_items
    ctx4.scope_items = lambda plan: calls.append(plan) or orig_si(plan)
    hits = m._choice_scope_route1((None, {"reach": "clause", "reach_clauses": ["Projects/乙_計劃#S1", "Projects/乙_計劃#S2", "Projects/乙_計劃#S3"]}, True),
                                  ctx4, ["Projects/乙_計劃.md"])
    check("S24 路一三條條款同一份計劃 → 命中第 1、2 項、範圍項只取一次(代碼審 r5 R1)",
          hits == [("Projects/乙_計劃.md", 1), ("Projects/乙_計劃.md", 2)] and calls == ["Projects/乙_計劃.md"], repr((hits, calls)))


def t_choice_scope_hint_error_silent():
    """[S25] 提示函式換成丟 RuntimeError 的版本 → choice-points 照常印存活行與「為什麼」那一行、不印範圍那一行,rc 跟沒換時相同;
    choice-kill 照常印存活清單、rc 跟沒換時(另一個同樣的 repo)相同。判準來源:〈範圍〉5 出錯不印、預期值表 S25。
    翻紅釘:呼叫端不接例外 → choice-points 那條丟例外而紅、choice-kill 那條沒有 rc 而紅。"""
    print("t_choice_scope_hint_error_silent")
    roots = []

    def boom(*_a, **_k):
        raise RuntimeError("提示炸了")
    try:
        plan = _cks_plan(["1. 甲事", "2. 乙事"], [_cks_cl(1, "alphaCase", 2), _cks_cl(2, "bravoCase", 2)])
        ex = {f"{_KSP_V}/Projects/選擇_計劃.md": plan}
        root, fake = _ckc_repo(1, {"__cov__": {"pass": {"alphaCase": [1]}}}, extra=ex)
        roots += [root, fake]
        r = _ckc_run(root, fake)
        rc0, out0 = _cks_points_inproc(root, fake)
        try:
            rc1, out1 = _cks_points_inproc(root, fake, hint=boom)
        except RuntimeError as e:
            rc1, out1 = None, f"丟例外:{e}"
        check("S25 前置:正常時有範圍那一行", _cks_after(out0, _ck_loc(1))[2] is not None, out0[-500:])
        check("S25 提示丟例外 → choice-points 照印存活行與下一行、不印範圍、rc 相同", rc1 == rc0 and "範圍項:" not in out1
              and _cks_after(out1, _ck_loc(1))[:2] == _cks_after(out0, _ck_loc(1))[:2], f"{rc0} {rc1}\n{out1[-500:]}")
        root2, fake2 = _ckc_repo(1, {"__cov__": {"pass": {"alphaCase": [1]}}}, extra=ex)
        roots += [root2, fake2]

        def kill(mm):
            orig = mm._choice_scope_hint
            mm._choice_scope_hint = boom
            try:
                return mm.cmd_choice_kill(mm.Env(Path(root2) / _KSP_V), diff="main..HEAD", cov_audit=0)
            finally:
                mm._choice_scope_hint = orig
        try:
            rc2, out2, _e2 = _ckm_inproc(root2, fake2, kill)
        except RuntimeError as e:
            rc2, out2 = None, f"丟例外:{e}"
        lst = [ln for ln in out2.splitlines() if ln.startswith("    " + _CHOICE_MAIN)]
        lst0 = [ln for ln in r.stdout.splitlines() if ln.startswith("    " + _CHOICE_MAIN)]
        check("S25 提示丟例外 → choice-kill 照印存活清單、不印範圍、rc 跟沒換時相同", rc2 == r.returncode and lst == lst0 and lst and "範圍項:" not in out2,
              f"{rc2} {r.returncode}\n{lst}\n{lst0}\n{out2[-400:]}")
    finally:
        _ck_cleanup(*roots)

    # 代碼審 r1 I2(r2 A3 後:讀端現場改由 _choice_seg_fill 交出、提示不再另建):提示讀計劃(ctx.view、ctx.scope_items)時丟例外
    # → choice-points 與 choice-kill 存活清單都不印提示、rc 不變、其他輸出照舊;只在提示那條路丟,存活判讀那條路照常
    import sys as _sys
    roots = []

    def ctx_boom_patch(mm):
        cls = mm._ChoiceLayerCtx
        orig = (cls.view, cls.scope_items)

        def boom(fn):
            def w(self, *a, **k):
                if _sys._getframe(1).f_code.co_name in ("_choice_scope_hint", "_choice_scope_route1", "_choice_scope_route2"):
                    raise RuntimeError("提示讀計劃炸了")
                return fn(self, *a, **k)
            return w
        cls.view, cls.scope_items = boom(orig[0]), boom(orig[1])
        return orig

    def ctx_restore(mm, orig):
        mm._ChoiceLayerCtx.view, mm._ChoiceLayerCtx.scope_items = orig
    try:
        plan = _cks_plan(["1. 甲事", "2. 乙事"], [_cks_cl(1, "alphaCase", 2), _cks_cl(2, "bravoCase", 2)])
        ex = {f"{_KSP_V}/Projects/選擇_計劃.md": plan}
        root, fake = _ckc_repo(1, {"__cov__": {"pass": {"alphaCase": [1]}}}, extra=ex)
        roots += [root, fake]
        r = _ckc_run(root, fake)
        rc0, out0 = _cks_points_inproc(root, fake, hint=lambda *a: None)

        def points(mm):
            orig = ctx_boom_patch(mm)
            try:
                return mm.cmd_choice_points(mm.Env(Path(root) / _KSP_V), diff="main..HEAD", repo=str(root))
            finally:
                ctx_restore(mm, orig)
        try:
            rc1, out1, _e1 = _ckm_inproc(root, fake, points)
        except RuntimeError as e:
            rc1, out1 = None, f"丟例外:{e}"
        check("S25 提示讀計劃丟例外 → choice-points 不印範圍、其他輸出與 rc 跟沒有提示時相同(代碼審 r1 I2)", rc1 == rc0 and out1 == out0 and "範圍項:" not in out1,
              f"{rc0} {rc1}\n{out1[-500:]}")
        root3, fake3 = _ckc_repo(1, {"__cov__": {"pass": {"alphaCase": [1]}}}, extra=ex)
        roots += [root3, fake3]

        def kill(mm):
            orig = ctx_boom_patch(mm)
            try:
                return mm.cmd_choice_kill(mm.Env(Path(root3) / _KSP_V), diff="main..HEAD", cov_audit=0)
            finally:
                ctx_restore(mm, orig)
        try:
            rc3, out3, _e3 = _ckm_inproc(root3, fake3, kill)
        except RuntimeError as e:
            rc3, out3 = None, f"丟例外:{e}"
        lst3 = [ln for ln in out3.splitlines() if ln.startswith("    " + _CHOICE_MAIN)]
        lst0 = [ln for ln in r.stdout.splitlines() if ln.startswith("    " + _CHOICE_MAIN)]
        check("S25 提示讀計劃丟例外 → choice-kill 存活清單照印、不印範圍、rc 跟沒換時相同(代碼審 r1 I2)", rc3 == r.returncode and lst3 == lst0 and lst3
              and "範圍項:" not in out3, f"{rc3} {r.returncode}\n{lst3}\n{out3[-400:]}")
    finally:
        _ck_cleanup(*roots)


def t_choice_kill_survivor_list_scope_hint():
    """[S26] choice-kill 結尾的存活清單裡一行經過條款 選擇_計劃#S3、S3 帶 [scope:2] → 那一行底下印「      範圍項:Projects/選擇_計劃 第 2 項(條款 S3)」(6 格縮排),
    存活行本身跟沒有提示時逐字相同、用「    」前綴挑存活行不會挑到它。判準來源:〈範圍〉5 印法、預期值表 S26。
    翻紅釘:縮排寫成 4 格 → 前綴挑存活行那條紅;不印 → 第一條紅。"""
    print("t_choice_kill_survivor_list_scope_hint")
    roots = []
    try:
        plan = _cks_plan(["1. 甲事", "2. 乙事"], [_cks_cl(3, "alphaCase", 2), _cks_cl(5, "bravoCase", 1)])
        root, fake = _ckc_repo(1, {"__cov__": {"pass": {"alphaCase": [1]}}}, ids=[3, 5], extra={f"{_KSP_V}/Projects/選擇_計劃.md": plan})
        roots += [root, fake]
        r = _ckc_run(root, fake)
        lines = r.stdout.splitlines()
        i = next((k for k, ln in enumerate(lines) if ln.startswith("    " + _ck_loc(1))), None)
        check("S26 前置:存活清單有那一行、經過 #S3", i is not None and "經過 Projects/選擇_計劃#S3" in lines[i], f"{r.stdout[-800:]}\n{r.stderr[-300:]}")
        # 範圍項排在怎麼殺掉它、觀測那兩行之後(Projects/選擇點存活分得開的輸入_計劃 範圍 1 行的順序;_cks_after 略過那幾種行)
        _sv, _nx, hint = _cks_after("\n".join(lines[i:]) if i is not None else "", _ck_loc(1))
        check("S26 那一行底下印 6 格縮排的範圍項", hint == "      範圍項:Projects/選擇_計劃 第 2 項(條款 S3)", r.stdout[-600:])
        picked = [ln for ln in lines if ln.startswith("    " + _CHOICE_MAIN)]
        check("S26 用「    」前綴挑存活行不會挑到範圍那一行", len(picked) == 1 and "範圍項" not in picked[0], str(picked))
        check("S26 存活行本身照舊:定位、列號、分類段", lines[i] == f"    {_ck_loc(1)}  C-7  經過 Projects/選擇_計劃#S3 未判讀" if i is not None else False,
              lines[i] if i is not None else "")
    finally:
        _ck_cleanup(*roots)
