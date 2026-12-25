# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_004_export_html:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── Check T python profile:comment_strip=none+行首錨+檔名錨(CheckT-Python-profile_計劃) ──
def t_python_profile_discovery():
    m = _load_lumos()
    root = Path(tempfile.mkdtemp(prefix="gctl-pyprof-"))
    # 1) r1 實測炸點 fixture:status/* 註解+遠處 **/ 字面,中間的 t_mid 不得被吃
    (root / "test_x.py").write_text(
        "# set status 同步 tags 的 status/* 標籤\n"
        "def t_mid():\n    pass\n"
        "PAT = 'glob:**/'\n"
        "def test_a():\n    pass\n"
        "def t_b():\n    pass\n"
        "class TC:\n    def t_nested(self):\n        pass\n"
        "# def t_commented():\n", encoding="utf-8")
    # 2) 檔名錨:非測試檔名的 t_c 不認
    (root / "helper.py").write_text("def t_c():\n    pass\n", encoding="utf-8")
    prof = dict(m.TEST_PROFILES["python"])
    got = m.discover_test_methods(root, prof)
    check("pyprof: 炸點中間 t_mid 不被吃(comment_strip=none)", "t_mid" in got, f"{got}")
    check("pyprof: 行首 test_a/t_b 認得", {"test_a", "t_b"} <= got, f"{got}")
    check("pyprof: 類內縮排 t_nested 不認(行首錨)", "t_nested" not in got, f"{got}")
    check("pyprof: 被註解 # def t_commented 不認", "t_commented" not in got, f"{got}")
    check("pyprof: 非測試檔名 helper.py 的 t_c 不認(檔名錨)", "t_c" not in got, f"{got}")
    # 3) scaffold 欄位齊全且產物檔名命中檔名錨(std F2)
    import fnmatch as _fn
    check("pyprof: scaffold_ext 存在(guard scaffold 不 KeyError)", prof.get("scaffold_ext") == ".py")
    fname = prof["scaffold_name"].format(m="PayGuard") + prof["scaffold_ext"]
    check("pyprof: scaffold 產物檔名命中檔名錨",
          any(_fn.fnmatch(fname, g) for g in prof["file_name_match"]), fname)
    # 4) c-style 對照組(std F5:必須用 .cs fixture,拿 .py 掛 csharp 會被 exts 濾掉假綠)
    root2 = Path(tempfile.mkdtemp(prefix="gctl-csprof-"))
    (root2 / "Tests").mkdir()
    (root2 / "Tests" / "FooTests.cs").write_text(
        "/* 註解掉的舊測試\n[Fact]\npublic void OldGuard() {}\n*/\n"
        "[Fact]\npublic void RealGuard() {}\n", encoding="utf-8")
    got2 = m.discover_test_methods(root2, dict(m.TEST_PROFILES["csharp-xunit"]))
    check("csprof 對照: 註解內 OldGuard 照舊被剝", "OldGuard" not in got2, f"{got2}")
    check("csprof 對照: RealGuard 認得", "RealGuard" in got2, f"{got2}")


def t_python_profile_multiplatform():
    """std F6:multiplatform 路徑 dict(TEST_PROFILES[p]) 繞過 load_test_profile——新欄位放 dict 靜態值,此路徑也吃到。"""
    import json as _j
    m = _load_lumos()
    root = Path(tempfile.mkdtemp(prefix="gctl-pymulti-"))
    (root / ".lumos").mkdir()
    (root / ".lumos" / "config.json").write_text(_j.dumps(
        {"platforms": {"py": {"profile": "python", "root": "."}}, "default_platform": "py"}),
        encoding="utf-8")
    (root / "test_m.py").write_text("def t_multi():\n    pass\n# status/* 註解\nX='glob:**/'\n",
                                    encoding="utf-8")
    _, _, _, methods_for, _, _loose = m._platform_test_index(root)
    got = methods_for("py")
    check("pyprof multiplatform: t_multi 認得(欄位經 dict 直達)", "t_multi" in got, f"{got}")


# ── 查脈絡預設不列作廢的摘要條目,--include-superseded 叫出來 ──
def t_context_hides_superseded_lines():
    """查脈絡預設不印作廢的摘要條目(Projects/查脈絡不列作廢行_計劃 S1);預期值照計劃的預期值表手寫。
    應抓到的錯:續行被當成別條照印、單行寫法的摘要漏藏、悶著藏不講。"""
    v = mkvault()
    write(v, "Systems/A.md",
          "type: system\nstatus: done\nsummary: |\n"
          "  WHY:甲條\n\n"
          "  WHY:乙條 [status:superseded] [被取代:無 測試]\n"
          "    乙的續行\n"
          "  沒有前綴的散行\n"
          "  WHY:丙條\n    丙的續行\n", body="# A\n")
    r = run(v, "context", "Systems/A", expect_rc=0)
    check("有效條目、散行、有效條目的續行照原順序逐行印",
          "summary:\n  WHY:甲條\n  沒有前綴的散行\n  WHY:丙條\n  丙的續行\n" in r.stdout, r.stdout)
    check("作廢的條目不印", "乙條" not in r.stdout, r.stdout)
    check("作廢條目的續行也不印", "乙的續行" not in r.stdout, r.stdout)
    check("標準錯誤寫出藏了 1 條與旗標", "已隱藏 1 條" in r.stderr and "--include-superseded" in r.stderr, r.stderr)
    check("提示不污染標準輸出", "已隱藏" not in r.stdout, r.stdout)

    write(v, "Systems/One.md", 'type: system\nstatus: done\nsummary: "WHY:舊句 [status:superseded]"', body="# One\n")
    r1 = run(v, "context", "Systems/One", expect_rc=0)
    check("單行寫法的摘要作廢:內容不印", "舊句" not in r1.stdout, r1.stdout)
    check("整篇摘要都作廢:不留空的 summary 標題", "summary:" not in r1.stdout, r1.stdout)
    check("整篇摘要都作廢:照樣講藏了 1 條", "已隱藏 1 條" in r1.stderr, r1.stderr)

    # 續行前隔了空行(解析摘要時空行本來就丟掉,讀的人看到的是同一條):一起藏(代碼審 r1 正確性席)
    for tag, gap in (("空行", "\n"), ("只有空白的行", "   \n"), ("連續兩個空行", "\n\n")):
        write(v, "Systems/Gap.md", "type: system\nstatus: done\nsummary: |\n"
              f"  WHY:隔舊 [status:superseded] [被取代:無 測試]\n{gap}    隔行的續行\n{gap}    再一行\n{gap}  WHY:隔新\n", body="# Gap\n")
        write(v, "Systems/Hub.md", "type: system\nstatus: done", body="# Hub\n[[Systems/Gap]]\n")
        rg = run(v, "context", "Systems/Gap", expect_rc=0)
        check(f"續行前隔著{tag}也跟著作廢條目藏", "summary:\n  WHY:隔新\n" in rg.stdout and "續行" not in rg.stdout and "已隱藏 1 條" in rg.stderr,
              rg.stdout + rg.stderr)
        rgh = run(v, "context", "Systems/Hub", expect_rc=0)
        check(f"續行前隔著{tag}:鄰居提示不是被藏條目的殘句", "Systems/Gap.md [done] — WHY:隔新" in rgh.stdout, rgh.stdout)
    # 散行照留,接在散行後面、縮排更深的行歸那一行散行,不歸前面的作廢條目(計劃範圍第 1 項)
    write(v, "Systems/Stray.md", "type: system\nstatus: done\nsummary: |\n"
          "  WHY:散舊 [status:superseded] [被取代:無 測試]\n  散行甲\n    散行的下一行\n", body="# Stray\n")
    rs = run(v, "context", "Systems/Stray", expect_rc=0)
    check("散行與接在它後面的行照印", "summary:\n  散行甲\n  散行的下一行\n" in rs.stdout and "散舊" not in rs.stdout, rs.stdout)

    # 反引號裡只是在提這個標記,不是作廢
    write(v, "Systems/Q.md", "type: system\nstatus: done\nsummary: |\n  WHY:怎麼標 `[status:superseded]` 的說明\n", body="# Q\n")
    rq = run(v, "context", "Systems/Q", expect_rc=0)
    check("反引號裡提到標記的有效條目照印", "怎麼標" in rq.stdout and "已隱藏" not in rq.stderr, rq.stdout + rq.stderr)


def t_context_hides_superseded_contract():
    """「動了會壞」段與預告段不列作廢的合約(Projects/查脈絡不列作廢行_計劃 S2)。
    應抓到的錯:只看合約的第一個實體行、漏看續行上的作廢標記;DEBT 或預告漏濾;順手把有效的也藏了。"""
    v = mkvault()
    write(v, "Systems/Only.md",
          "type: system\nstatus: done\nsummary: |\n  KEY:★INVARIANT★ 舊規則 [status:superseded] [被取代:無 測試]\n", body="# Only\n")
    r = run(v, "context", "Systems/Only", expect_rc=0)
    check("只有一條合約而且作廢:整段不印", "動了會壞" not in r.stdout and "舊規則" not in r.stdout, r.stdout)

    write(v, "Systems/Mix.md",
          "type: system\nstatus: done\nsummary: |\n"
          "  KEY:★INVARIANT★ 規則甲\n    [status:superseded] [被取代:無 測試]\n"
          "  KEY:★DEBT★ 債乙\n"
          "  KEY:★DEBT★ 債舊 [status:superseded] [被取代:無 測試]\n"
          "  KEY:★INVARIANT-PLANNED★ 預告丙 [status:superseded] [被取代:無 測試]\n", body="# Mix\n")
    r2 = run(v, "context", "Systems/Mix", expect_rc=0)
    check("有效的合約照列", "★DEBT★ 債乙" in r2.stdout and "動了會壞" in r2.stdout, r2.stdout)
    check("作廢標記寫在續行的合約也不列", "規則甲" not in r2.stdout, r2.stdout)
    write(v, "Systems/GapMark.md",
          "type: system\nstatus: done\nsummary: |\n"
          "  KEY:★INVARIANT★ 規則丁\n\n    [status:superseded] [被取代:無 測試]\n  KEY:★INVARIANT★ 規則戊\n", body="# GapMark\n")
    r3 = run(v, "context", "Systems/GapMark", expect_rc=0)
    check("作廢標記前隔了空行的合約也不列,有效的照列", "規則丁" not in r3.stdout and "★INVARIANT★ 規則戊" in r3.stdout, r3.stdout)
    check("作廢的技術債不列", "債舊" not in r2.stdout, r2.stdout)
    check("作廢的預告不列、預告段不印", "預告" not in r2.stdout, r2.stdout)
    check("三條都算進藏了幾條", "已隱藏 3 條" in r2.stderr, r2.stderr)


def t_context_brief_and_hint_skip_superseded():
    """--brief 的兩行與鄰居提示都取沒作廢的(Projects/查脈絡不列作廢行_計劃 S3)。
    應抓到的錯:先取兩行再濾(只剩一行)、--brief 的條數跟平常不同、鄰居提示照取第一行。"""
    v = mkvault()
    write(v, "Systems/N.md",
          "type: system\nstatus: done\nsummary: |\n"
          "  WHY:舊的 [status:superseded] [被取代:無 測試]\n  WHY:第一\n  WHY:第二\n  WHY:第三\n"
          "  WHY:尾舊 [status:superseded] [被取代:無 測試]\n", body="# N\n")
    write(v, "Systems/Dead.md", 'type: system\nstatus: done\nsummary: "WHY:全舊 [status:superseded]"', body="# Dead\n")
    write(v, "Systems/Hub.md", "type: system\nstatus: done", body="# Hub\n[[Systems/N]] [[Systems/Dead]]\n")
    rb = run(v, "context", "Systems/N", "--brief", expect_rc=0)
    check("--brief 印濾完後的前兩行", "summary:\n  WHY:第一\n  WHY:第二\n" in rb.stdout and "第三" not in rb.stdout, rb.stdout)
    rf = run(v, "context", "Systems/N", expect_rc=0)
    check("帶不帶 --brief 藏的條數相同(整篇 2 條)", "已隱藏 2 條" in rb.stderr and "已隱藏 2 條" in rf.stderr, rb.stderr + rf.stderr)
    rh = run(v, "context", "Systems/Hub", expect_rc=0)
    check("鄰居提示取第一個沒作廢的", "Systems/N.md [done] — WHY:第一" in rh.stdout, rh.stdout)
    check("鄰居整篇作廢:有那一列、沒有提示", "Systems/Dead.md [done]\n" in rh.stdout and "全舊" not in rh.stdout, rh.stdout)
    check("鄰居被藏的不算進這篇的條數", "已隱藏" not in rh.stderr, rh.stderr)


def t_context_include_superseded_flag():
    """--include-superseded 叫得出作廢的;沒有作廢條目時帶不帶都逐字相同(Projects/查脈絡不列作廢行_計劃 S4)。"""
    v = mkvault()
    write(v, "Systems/A.md",
          "type: system\nstatus: done\nsummary: |\n  WHY:甲條\n"
          "  KEY:★INVARIANT★ 舊規則 [status:superseded] [被取代:無 測試]\n    舊規則的續行\n", body="# A\n")
    write(v, "Systems/Hub.md",
          "type: system\nstatus: done\nsummary: |\n  WHY:有效甲\n\n    續行\n  散行\n  KEY:★DEBT★ 有效債\n", body="# Hub\n[[Systems/A]]\n")
    r = run(v, "context", "Systems/A", "--include-superseded", expect_rc=0)
    check("帶旗標:作廢條目與續行都印", "舊規則 [status:superseded]" in r.stdout and "舊規則的續行" in r.stdout, r.stdout)
    check("帶旗標:作廢的合約也列在動了會壞", "★INVARIANT★ 舊規則" in r.stdout and "動了會壞" in r.stdout, r.stdout)
    check("帶旗標:不印藏了幾條", "已隱藏" not in r.stderr, r.stderr)
    write(v, "Systems/Old.md", 'type: system\nstatus: done\nsummary: "WHY:鄰居舊句 [status:superseded]"', body="# Old\n")
    write(v, "Systems/ToOld.md", "type: system\nstatus: done", body="# ToOld\n[[Systems/Old]]\n")
    rn = run(v, "context", "Systems/ToOld", "--include-superseded", expect_rc=0)
    check("帶旗標:鄰居提示照舊取第一行,作廢的也印", "Systems/Old.md [done] — WHY:鄰居舊句" in rn.stdout, rn.stdout)
    for extra in ((), ("--brief",)):
        a = run(v, "context", "Systems/Hub", *extra, expect_rc=0)
        b = run(v, "context", "Systems/Hub", *extra, "--include-superseded", expect_rc=0)
        check(f"沒有作廢條目時兩次輸出逐字相同 {extra}", a.stdout == b.stdout and "有效甲" in a.stdout, a.stdout + "\n---\n" + b.stdout)
        check(f"沒有作廢條目時不印提示 {extra}", "已隱藏" not in a.stderr, a.stderr)


# ── 真遺忘:search 預設排除 superseded(不排 stale),--include-superseded 逃生 ──
def t_search_forget_superseded():
    import json as _json
    v = mkvault()
    write(v, "Systems/Live.md", "type: system\nstatus: done", body="# Live\nwidgetflow 活規則\n")
    write(v, "Systems/Dead.md", "type: system\nstatus: superseded", body="# Dead\nwidgetflow 舊規則\n")
    write(v, "Systems/Stale.md", "type: system\nstatus: stale", body="# Stale\nwidgetflow 待重驗\n")
    # 不命中 query 的作廢節點(驗隱藏計數=命中被藏筆數,非全庫 superseded 數)
    write(v, "Systems/Dead2.md", "type: system\nstatus: superseded", body="# Dead2\n別的詞\n")
    # status 正常但內含 valid:false 決策(決策層,非節點層,不該因此被藏)
    write(v, "Systems/Dec.md",
          "type: system\nstatus: done\n"
          "decisions:\n  - content: 舊法 widgetflow\n    decided: 2026-04-01\n    valid: false\n",
          body="# Dec\nwidgetflow 節點還活著\n")

    # 1. 預設遺忘: superseded 不出、stale 出、活的出;stderr 印隱藏數
    r = run(v, "search", "widgetflow", expect_rc=0)
    check("預設排除 superseded (Dead 不出)", "Systems/Dead.md" not in r.stdout, r.stdout)
    check("★樞紐:stale 不被藏 (Stale 出)", "Systems/Stale.md" in r.stdout, r.stdout)
    check("活節點保留 (Live 出)", "Systems/Live.md" in r.stdout, r.stdout)
    check("valid:false 決策不誤傷節點 (Dec 出)", "Systems/Dec.md" in r.stdout, r.stdout)
    check("隱藏提示走 stderr", "已隱藏" in r.stderr, r.stderr)
    check("隱藏計數精確=命中被藏筆數(1,非全庫2)", "已隱藏 1" in r.stderr, r.stderr)
    check("隱藏提示不污染 stdout", "已隱藏" not in r.stdout, r.stdout)

    # 2. 明示可召回
    r2 = run(v, "search", "widgetflow", "--include-superseded", expect_rc=0)
    check("--include-superseded: Dead 出", "Systems/Dead.md" in r2.stdout, r2.stdout)
    check("--include-superseded: 不印隱藏提示", "已隱藏" not in r2.stderr, r2.stderr)

    # 3. 三路一致: --legacy
    rl = run(v, "search", "widgetflow", "--legacy", "--files-only", expect_rc=0)
    check("--legacy 也排除 superseded", "Systems/Dead.md" not in rl.stdout, rl.stdout)
    check("--legacy 也印隱藏提示(stderr)", "已隱藏" in rl.stderr, rl.stderr)
    # 3b. 三路一致: --regex
    rr = run(v, "search", "widget.*", "--regex", "--files-only", expect_rc=0)
    check("--regex 也排除 superseded", "Systems/Dead.md" not in rr.stdout, rr.stdout)
    check("--regex 也印隱藏提示(stderr)", "已隱藏" in rr.stderr, rr.stderr)

    # 4. 輸出通道: --json 加 hidden_superseded 欄位、stdout 仍合法 JSON
    rj = run(v, "search", "widgetflow", "--json", expect_rc=0)
    parsed = None
    try:
        parsed = _json.loads(rj.stdout)
    except Exception:
        pass
    check("--json stdout 仍合法 JSON(jq 不報錯)", parsed is not None, rj.stdout)
    check("--json 有 hidden_superseded 欄位=1",
          bool(parsed) and parsed.get("hidden_superseded") == 1, rj.stdout)
    check("--json: Dead 不在 results", bool(parsed) and
          all(x.get("node") != "Systems/Dead.md" for x in parsed.get("results", [])), rj.stdout)

    # 5. --files-only: 檔名走 stdout、提示走 stderr(照印,不取消)
    rf = run(v, "search", "widgetflow", "--files-only", expect_rc=0)
    check("--files-only: Live 檔名在 stdout", "Systems/Live.md" in rf.stdout, rf.stdout)
    check("--files-only: 隱藏提示走 stderr(不取消)", "已隱藏" in rf.stderr, rf.stderr)
    check("--files-only: stdout 不混提示文字", "已隱藏" not in rf.stdout, rf.stdout)


# ══ T3 巢狀決策手術 ══

def _vault_with_decisions():
    v = mkvault()
    write(v, "Systems/X.md",
          "type: system\nstatus: done\n"
          "decisions:\n"
          "  - content: 舊方案用樂觀鎖\n"
          "    alternatives_considered:\n"
          '      - "Redis:要基礎設施"\n'
          "    why_chosen: 不增依賴\n"
          "    decided: 2026-04-01\n"
          "    valid: true\n"
          "  - content: 第二條不動\n"
          "    decided: 2026-04-02\n"
          "    valid: true")
    return v, v / "Systems/X.md"


def t_decision_supersede():
    v, p = _vault_with_decisions()
    r = run(v, "decision-supersede", "X", "樂觀鎖", "--by", "改用 Redis", "--ended", "2026-06-13")
    check("decision-supersede rc=0", r.returncode == 0, r.stderr)
    txt = read(p)
    check("supersede: 第一條 valid:false + superseded_by",
          "valid: false" in txt and "superseded_by: 改用 Redis" in txt, txt)
    check("supersede: 巢狀 alternatives_considered 子清單未被動",
          '"Redis:要基礎設施"' in txt, txt)
    check("supersede: 第二條 valid:true 未被動",
          "第二條不動\n    decided: 2026-04-02\n    valid: true" in txt, txt)


def t_decision_supersede_notfound():
    v, p = _vault_with_decisions()
    before = read(p)
    r = run(v, "decision-supersede", "X", "不存在的決策", "--by", "Y")
    check("decision-supersede 找不到 → rc=2", r.returncode == 2, r.stderr)
    check("decision-supersede 找不到 → 原檔不動", read(p) == before)


def t_decision_add():
    v, p = _vault_with_decisions()
    r = run(v, "decision-add", "X", "新決策含冒號: 測試", "--decided", "2026-06-13", "--why", "超越")
    check("decision-add rc=0", r.returncode == 0, r.stderr)
    txt = read(p)
    check("decision-add: content 含冒號自動引號",
          '"新決策含冒號: 測試"' in txt, txt)
    check("decision-add: valid:true + why_chosen", "why_chosen: 超越" in txt and txt.count("valid: true") >= 2, txt)


def t_decision_add_no_existing():
    v = mkvault()
    p = write(v, "Systems/Y.md", "type: system\nstatus: done")
    run(v, "decision-add", "Y", "首條決策", "--decided", "2026-06-13", expect_rc=0)
    txt = read(p)
    check("decision-add 無 decisions 時建立", "decisions:" in txt and "首條決策" in txt, txt)


# ══ T3 第三輪審計回歸:複雜巢狀案例 ══

def _complex_decisions_vault():
    """複雜 fixture: block scalar content + 巢狀子清單 + 多條 + decisions 後接 verified_by。"""
    v = mkvault()
    write(v, "Systems/Z.md",
          "type: system\nstatus: done\n"
          "decisions:\n"
          "  - content: |-\n"
          "      多行決策第一行\n"
          "      第二行補充說明含冒號: 細節\n"
          "    context: 當時痛點\n"
          "    alternatives_considered:\n"
          '      - "Redis:要基礎設施"\n'
          '      - "悲觀鎖:卡連線池"\n'
          "    why_chosen: 不增依賴\n"
          "    decided: 2026-04-01\n"
          "    valid: true\n"
          "  - content: 第二條短決策\n"
          "    decided: 2026-04-02\n"
          "    valid: true\n"
          "verified_by:\n"
          '  - "[[V1]]"',
          body="# Z\n")
    write(v, "Verification/V1.md", "type: verification\nstatus: pass\ndate: 2026-01-01",
          body="# V1\n驗 [[Z]]\n")  # 讓 verified_by 解析得到,fixture 本身乾淨
    return v, v / "Systems/Z.md"


def t_complex_supersede_block_scalar():
    v, p = _complex_decisions_vault()
    before = read(p)
    r = run(v, "decision-supersede", "Z", "多行決策第一行", "--by", "新方案", "--ended", "2026-06-13")
    check("複雜:block scalar content supersede rc=0", r.returncode == 0, r.stderr)
    txt = read(p)
    check("複雜:block scalar 多行 content 逐字未動",
          "多行決策第一行" in txt and "第二行補充說明含冒號: 細節" in txt, txt)
    check("複雜:巢狀子清單未動", '"Redis:要基礎設施"' in txt and '"悲觀鎖:卡連線池"' in txt, txt)
    check("複雜:why_chosen/context 未動", "why_chosen: 不增依賴" in txt and "context: 當時痛點" in txt, txt)
    check("複雜:第二條決策 valid:true 未動",
          "第二條短決策\n    decided: 2026-04-02\n    valid: true" in txt, txt)
    check("複雜:decisions 後的 verified_by 未動", '- "[[V1]]"' in txt, txt)
    check("複雜:只插了 superseded_by + ended(無重複 valid)", txt.count("valid: false") == 1, txt)


def t_complex_supersede_repeat_rejected():
    v, p = _complex_decisions_vault()
    run(v, "decision-supersede", "Z", "多行決策第一行", "--by", "第一次", expect_rc=0)
    before = read(p)
    r = run(v, "decision-supersede", "Z", "多行決策第一行", "--by", "第二次")
    check("複雜:重複 supersede → rc=2", r.returncode == 2, r.stderr)
    check("複雜:重複 supersede 原檔不動(無重複 superseded_by)",
          read(p) == before and read(p).count("superseded_by") == 1, read(p))


def t_complex_add_then_parse():
    v, p = _complex_decisions_vault()
    run(v, "decision-add", "Z", "第三條新決策", "--decided", "2026-06-13", "--why", "超越", expect_rc=0)
    # decisions 指令應讀回全部 3 條(結構沒被 add 破壞)
    r = run(v, "decisions", "Z", expect_rc=0)
    check("複雜:add 後 decisions 讀回 3 條",
          "多行決策第一行" in r.stdout and "第二條短決策" in r.stdout and "第三條新決策" in r.stdout, r.stdout)
    # add 不該插進 verified_by 之後或子清單
    txt = read(p)
    zi, vi = txt.index("第三條新決策"), txt.index("verified_by:")
    check("複雜:新決策插在 decisions 內(verified_by 之前)", zi < vi, txt)


def t_complex_consecutive_ops():
    v, p = _complex_decisions_vault()
    run(v, "decision-supersede", "Z", "第二條短決策", "--by", "翻盤2", expect_rc=0)
    run(v, "decision-add", "Z", "連續新增", "--decided", "2026-06-13", expect_rc=0)
    r = run(v, "doctor", "--vault", str(v), "--ci") if False else run(v, "doctor", "--ci")
    check("複雜:連續 supersede+add 後 doctor 仍乾淨", r.returncode == 0, r.stdout)
    r2 = run(v, "decisions", "Z", expect_rc=0)
    check("複雜:連續操作後 3 條讀回(第二條已翻盤)",
          "翻盤2" in r2.stdout and "連續新增" in r2.stdout, r2.stdout)


def t_complex_add_bad_date():
    v, p = _complex_decisions_vault()
    before = read(p)
    r = run(v, "decision-add", "Z", "壞日期決策", "--decided", "not-a-date")
    check("複雜:decision-add 非日期 → rc=2 原檔不動", r.returncode == 2 and read(p) == before, r.stderr)


def t_export_html():
    import tempfile
    v = mkvault()
    write(v, "Systems/A.md",
          "type: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ x\nverified_by:\n  - \"[[V1]]\"",
          body="# A\n連 [[V1]]\n含危險 </script> 字串\n")
    write(v, "Verification/V1.md", "type: verification\nstatus: stale\ndate: 2026-01-01", body="# V1\n驗 [[A]]\n")
    out = str(Path(tempfile.mkdtemp()) / "g.html")
    r = run(v, "export", "--format", "html", "--output", out, expect_rc=0)
    html = Path(out).read_text(encoding="utf-8")
    check("export html: 產出檔含 DATA + 3D 引擎(ForceGraph3D)", "const DATA" in html and "ForceGraph3D" in html, r.stdout)
    check("export html: 筆記內 </script> 被轉義成 <\\/script>", "<\\/script>" in html, "escape")
    check("export html: 結尾完整、單一 </html>(未被內文提早關閉)",
          html.rstrip().endswith("</html>") and html.count("</html>") == 1, "structure")
    # 2026-07-11 視覺化七項優化的 UI 骨架守衛
    for marker in ("invtoggle", "vfold", "dim2d", "timetoggle", "timebar",
                   'id="back"', "lrank", "navStack", "pointerup"):
        check(f"export html: 優化骨架含 {marker}", marker in html, marker)
    check("export html: 節點模型含 date(時間軸)", '"date"' in html, "date field")


def t_export_html_labels_readable():
    """[2026-09-11 使用者要求]節點名字與左下角圖例要醒目:純白、不透明,不再是半透明霧白。
    舊版 .nlab 用 rgba(214,220,234,.52) 再乘 0.62 的透明度,在亮節點旁幾乎讀不到。
    翻紅釘:把 .nlab 的 color 改回 rgba(...,.52) → ①翻紅;把圖例 color 改回 var(--muted) → ②翻紅;
    把一般標籤透明度改回 0.62 → ③翻紅。"""
    import re as _re, tempfile
    v = mkvault()
    write(v, "Systems/A.md", "type: system\nstatus: done", body="# A\n")
    out = str(Path(tempfile.mkdtemp()) / "g.html")
    run(v, "export", "--format", "html", "--output", out, expect_rc=0)
    html = Path(out).read_text(encoding="utf-8")
    nlab = _re.search(r"\.nlab\{[^}]*\}", html)
    check("①節點名字是不透明純白", bool(nlab) and "color:#ffffff" in nlab.group(0), nlab.group(0) if nlab else "no .nlab rule")
    legend = _re.search(r"#legend\{[^}]*\}", html)
    check("②圖例文字是純白", bool(legend) and "color:#ffffff" in legend.group(0), legend.group(0) if legend else "no #legend rule")
    title = _re.search(r"#legend \.lt\{[^}]*\}", html)
    check("②圖例標題不再用最暗的 --faint", bool(title) and "var(--faint)" not in title.group(0), title.group(0) if title else "no .lt rule")
    op = _re.search(r"d\.style\.opacity = \(dim\?([0-9.]+):([0-9.]+)\)", html)
    check("③一般(未淡化)標籤的透明度係數是 1", bool(op) and float(op.group(2)) == 1.0, op.group(0) if op else "no opacity line")
    # 同日第二、三個要求:「線和流動不太明顯」→ 全部調亮後「又太明顯、有點亂」。
    # 所以守的是中間帶:多數的一般連結保持安靜,少數的計劃/驗證線明顯;不是越亮越好。
    lo = _re.search(r"\.linkOpacity\(([0-9.]+)\)", html)
    check("④連線整體透明度在中間帶 0.3~0.45(0.2 太淡、0.5 太亂)", bool(lo) and 0.3 <= float(lo.group(1)) <= 0.45, lo.group(0) if lo else "no linkOpacity")
    lw = _re.search(r"return l\.kind==='link'\?([0-9.]+):([0-9.]+);", html)
    check("④一般連結維持細(≤0.45)、計劃/驗證線較粗(≥0.6)",
          bool(lw) and float(lw.group(1)) <= 0.45 and float(lw.group(2)) >= 0.6, lw.group(0) if lw else "no per-kind lwidth")
    lb = _re.search(r"const LINKBASE=\{[^}]*link:'(rgba\([^)]*\))'", html)
    check("④一般連結的顏色帶透明度(讓大多數線安靜)", bool(lb), lb.group(0) if lb else "link color not rgba")
    pw = _re.search(r"\.linkDirectionalParticleWidth\(([0-9.]+)\)", html)
    check("⑤流動粒子寬度在中間帶 1.5~2.2", bool(pw) and 1.5 <= float(pw.group(1)) <= 2.2, pw.group(0) if pw else "no particle width")
    check("⑤流動粒子有獨立的亮色(不跟線同色)", ".linkDirectionalParticleColor(" in html, "no particle color")


def t_export_html_click_clears_search():
    """[2026-09-11 使用者要求]點選節點時自動清空搜尋框——畫面已切到「本身+鄰居」,
    搜尋字卻還留在框裡,看起來像還在篩選(使用者因此以為鄰居被搜尋字篩掉)。
    連帶:中文輸入法選字時按的 Enter 不能當成「搜尋並跳過去」,否則選字途中就跳節點、清框,
    確認後字又回來觸發搜尋,把剛選的鄰域蓋掉。
    翻紅釘:拿掉 focusNode 裡清空搜尋框那行 → ①翻紅;拿掉 Enter 的 isComposing 判斷 → ②翻紅。"""
    import re as _re, tempfile
    v = mkvault()
    write(v, "Systems/A.md", "type: system\nstatus: done", body="# A\n")
    out = str(Path(tempfile.mkdtemp()) / "g.html")
    run(v, "export", "--format", "html", "--output", out, expect_rc=0)
    html = Path(out).read_text(encoding="utf-8")
    fn = _re.search(r"function focusNode\(n, fromBack\)\{(.*?)\n\}", html, _re.S)
    check("①focusNode 會清空搜尋框", bool(fn) and "getElementById('search').value=''" in fn.group(1),
          fn.group(1)[:300] if fn else "no focusNode")
    kd = _re.search(r"searchEl\.onkeydown=e=>\{(.*?)\n\};", html, _re.S)
    check("②輸入法選字中的 Enter 不觸發跳轉", bool(kd) and "e.isComposing" in kd.group(1),
          kd.group(1)[:200] if kd else "no onkeydown")


def t_invariant_test_binding():
    # Check T 牙齒:裸 ★INVARIANT★(無 [test:])→ doctor 擋(載重宣稱沒綁可執行證據)
    v = mkvault()
    write(v, "Systems/Naked.md",
          "type: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ 自動型只派 V",
          body="# Naked\n")
    r = run(v, "doctor", "--ci")
    check("Check T: 裸 ★INVARIANT★(無 test 綁定)被 doctor 擋",
          r.returncode == 1 and "裸 ★INVARIANT★" in r.stdout, r.stdout)
    # 綁了 [test:X] → 不再算裸合約(沙盒無 repo root,存在性檢查跳過)
    v2 = mkvault()
    write(v2, "Systems/Bound.md",
          "type: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ 自動型只派 V [test:SomeGuardTest]",
          body="# Bound\n")
    r2 = run(v2, "doctor", "--ci")
    check("Check T: 綁了 [test:] 的 ★INVARIANT★ 不算裸合約",
          "裸 ★INVARIANT★" not in r2.stdout, r2.stdout)


def t_invariant_audit_binding():
    # Check T 牙齒:綁了 [test:] 但無 [audit:] → doctor 報「未經獨立審計」(maker/checker 破口)
    v = mkvault()
    write(v, "Systems/Bound.md",
          "type: system\nstatus: done\nsummary: |-\n"
          "  KEY:★INVARIANT★ 點數不足必須擋 [test:SomeGuard]",
          body="# Bound\n")
    r = run(v, "doctor", "--ci")
    check("Check T: 綁測試但未經獨立審計 → doctor 擋(rc1)",
          r.returncode == 1 and "未經獨立審計" in r.stdout, r.stdout)
    # 加上 [audit:模型/日期] → 不再報未審
    v2 = mkvault()
    write(v2, "Systems/Aud.md",
          "type: system\nstatus: done\nsummary: |-\n"
          "  KEY:★INVARIANT★ 點數不足必須擋 [test:SomeGuard] [audit:sonnet/2026-06-18]",
          body="# Aud\n")
    r2 = run(v2, "doctor", "--ci")
    check("Check T: 有 [audit:] 留痕 → 不再報未審", "未經獨立審計" not in r2.stdout, r2.stdout)
    # 裸合約(連 [test:] 都沒)不應被未審項誤報(naked 先擋,audit 不雙重計)
    v3 = mkvault()
    write(v3, "Systems/Naked.md",
          "type: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ 沒綁測試的",
          body="# Naked\n")
    r3 = run(v3, "doctor", "--ci")
    check("Check T: 裸合約只報裸、不報未審(不雙重計)",
          "未經獨立審計" not in r3.stdout and "裸 ★INVARIANT★" in r3.stdout, r3.stdout)


def t_guard_audit():
    # guard audit:把 [audit:模型/日期] 留痕寫回 KEY 行,保留 [test:],重審覆蓋舊留痕
    v = mkvault()
    p = write(v, "Systems/S.md",
              "type: system\nstatus: done\nsummary: |-\n"
              "  KEY:★INVARIANT★ 點數不足必須擋 [test:SomeGuard]",
              body="# S\n")
    r = run(v, "guard", "audit", "Systems/S", "點數不足", "--date", "2026-06-18")
    txt = read(p)
    check("guard audit: [audit:] 寫回 KEY 行", "[audit:sonnet/2026-06-18]" in txt, r.stdout + r.stderr)
    check("guard audit: [test:] 綁定不受影響", "[test:SomeGuard]" in txt, txt)
    # 重審(換模型/日期)→ 覆蓋,不重複留痕
    run(v, "guard", "audit", "Systems/S", "點數不足", "--date", "2026-07-01", "--model", "opus")
    txt2 = read(p)
    check("guard audit: 重審覆蓋舊留痕(新日期生效)",
          "[audit:opus/2026-07-01]" in txt2 and "2026-06-18" not in txt2, txt2)
    check("guard audit: 不累積(只一個 audit 標記)", txt2.count("[audit:") == 1, txt2)
    # 找不到子字串 → rc2
    r3 = run(v, "guard", "audit", "Systems/S", "不存在的合約")
    check("guard audit: 子字串找不到 KEY 行 → rc2", r3.returncode == 2, r3.stdout + r3.stderr)


# ── 審查收斂規則(Projects/審查收斂規則_計劃):殘留標記、第二個代理的問答留痕、索引與風險分級 ──
# 判準來源:計劃〈做法〉2–6 與驗收條款 S1–S9;預期值是手寫的固定例子(決策 d12 有 checker 行、d13 已翻案、d14 沒 checker、d15 內容空白),
# 不呼叫被測函式產生 expected。
_RC_CONTRACT = "下單不得超賣"
# 合約行的 [audit:] 日期要不早於那筆 untestable 問答的日期(代碼審 r2 G8:手冊的順序是先問答、再審計);問答日期是跑測試當天,
# 固定例子的審計日期寫在很遠的將來,保證「已照順序」;要測順序被擋的另外用 guard audit --date 改成較早的日期。
_RC_AUDIT = "sonnet/2099-01-01"
_RC_UNAUDITED = "未審的另一條規則"
_RC_PLAN_DECISIONS = (
    "decisions:\n"
    "  - content: 殘留:多節點程式內互斥屬繞過設計(反例 c1、c3);第 3 輪審計收斂 checker:sonnet/2026-10-14\n"
    "    id: d12\n    decided: 2026-10-14\n"
    "  - content: 已被翻案的殘留 checker:sonnet/2026-10-14\n"
    "    id: d13\n    decided: 2026-10-14\n    valid: false\n    superseded_by: Projects/a_計劃#d12\n    ended: 2026-10-14\n"
    "  - content: 沒寫第二個代理是誰的殘留\n"
    "    id: d14\n    decided: 2026-10-14\n"
    "  - content: \"\"\n"
    "    id: d15\n    decided: 2026-10-14\n")


_RC_GIT_ENV_DROP = ("GIT_NO_REPLACE_OBJECTS", "GIT_GRAFT_FILE", "GIT_DIFF_OPTS", "GIT_EXTERNAL_DIFF")


def _rc_git_env():
    """測試自己叫 git 用的乾淨環境:拿掉 lumos 入口會設的那幾個變數(代碼審 r5 G5)。測試經 lumos 跑時(fix-check、bound-tests)
    會繼承入口設的值,證明「替身、grafts、差異選項會生效」的前置檢查就不成立;被測的 lumos 端照樣走入口。"""
    import os as _os
    return {k: x for k, x in _os.environ.items() if k not in _RC_GIT_ENV_DROP}


def _rc_repo(tag="rc", residual_line=None, commit=True, vault="kg"):
    """git 專案(.git 在 root)+ docs/<vault> 圖譜;Systems/S 兩條合約(一條已審、一條未審),about_code=src/a.py;
    Projects/a_計劃 帶 d12 到 d15;tests/test_a.py 有 test_rc_guard。residual_line 給了就直接寫在已審那條行尾(不經指令)。
    派工鏡頭只認 docs/*-knowledge,測鏡頭的傳 vault="rc-knowledge"。"""
    import subprocess as _sp, json as _j
    root = Path(tempfile.mkdtemp(prefix=f"gctl-{tag}-"))
    g = lambda *a: _sp.run(["git", "-C", str(root), *a], capture_output=True, text=True, env=_rc_git_env())
    g("init", "-q", "-b", "main"); g("config", "user.email", "t@t"); g("config", "user.name", "t")
    (root / ".lumos").mkdir()
    (root / ".lumos" / "config.json").write_text(_j.dumps({"test_profile": "python"}), encoding="utf-8")
    (root / "src").mkdir()
    (root / "src" / "a.py").write_text("def a():\n    return 1\n", encoding="utf-8")
    (root / "src" / "b.py").write_text("def b():\n    return 2\n", encoding="utf-8")
    (root / "tests").mkdir()
    (root / "tests" / "test_a.py").write_text("def test_rc_guard():\n    assert True\n", encoding="utf-8")
    v = root / "docs" / vault
    for sub in ("Systems", "Verification", "Projects", "MOC"):
        (v / sub).mkdir(parents=True)
    (v / "MOC" / "idx.md").write_text("---\ntype: moc\n---\n# idx\n", encoding="utf-8")
    tail = f" {residual_line}" if residual_line else ""
    (v / "Systems" / "S.md").write_text(
        "---\ntype: system\nstatus: done\nsummary: |-\n"
        f"  KEY:★INVARIANT★ {_RC_CONTRACT} [test:test_rc_guard] [audit:{_RC_AUDIT}]{tail}\n"
        f"  KEY:★INVARIANT★ {_RC_UNAUDITED} [test:test_rc_guard]\n"
        "about_code:\n  - src/a.py\n---\n# S\n", encoding="utf-8")
    (v / "Projects" / "a_計劃.md").write_text(
        "---\ntype: project\nstatus: doing\n" + _RC_PLAN_DECISIONS + "---\n# a\n", encoding="utf-8")
    if commit:
        g("add", "-A"); g("commit", "-qm", "init")
    return root, v, g


def _rc_gov(root, gate="residual-ask"):
    import json as _j
    p = root / "docs" / ".governance-log.jsonl"
    if not p.is_file():
        return []
    out = []
    for ln in p.read_text(encoding="utf-8").splitlines():
        try:
            d = _j.loads(ln)
        except ValueError:
            continue
        if isinstance(d, dict) and d.get("gate") == gate:
            out.append(d)
    return out


def _rc_ask(v, case, verdict="untestable", checker="sonnet/2026-10-14", substr=_RC_CONTRACT, reaudit=True):
    """記一筆 residual-ask;reaudit(預設)時問答成功後照手冊順序重審那條合約(guard audit,戳記照舊是 _RC_AUDIT),
    --add 才驗得過「最近一次 guard audit 事件晚於問答」(代碼審 r3 G5)。未審那條(_RC_UNAUDITED)不重審,它要維持沒有 [audit:]。
    要測順序被擋的傳 reaudit=False。"""
    r = run(v, "guard", "residual-ask", "Systems/S", substr, "--case", case, "--checker", checker, "--verdict", verdict)
    if r.returncode == 0 and reaudit and substr != _RC_UNAUDITED:
        model, date = _RC_AUDIT.split("/")
        run(v, "guard", "audit", "Systems/S", substr, "--model", model, "--date", date, expect_rc=0)
    return r


def t_guard_residual_write():
    """[審查收斂規則 S1] guard residual --add 寫標記並更新索引;每一種不合格各自回 2 不寫(理由對得上);同一個標記再寫回 0 不重複。"""
    import json as _j, shutil as _sh
    root, v, g = _rc_repo("rc-s1")
    s = v / "Systems" / "S.md"
    try:
        check("★前置★ c1 問過且判 untestable", _rc_ask(v, "c1").returncode == 0, "")
        check("★前置★ c3 問過但判 testable", _rc_ask(v, "c3", verdict="testable").returncode == 0, "")
        check("★前置★ 未審那條也問過 c1(只剩沒 [audit:] 一個理由)", _rc_ask(v, "c1", substr=_RC_UNAUDITED).returncode == 0, "")
        before = s.read_text(encoding="utf-8")
        bad = (("決策找不到", [_RC_CONTRACT, "--add", "Projects/a_計劃#d99", "--case", "c1"], "找不到"),
               ("決策已被翻案", [_RC_CONTRACT, "--add", "Projects/a_計劃#d13", "--case", "c1"], "翻案"),
               ("決策內容空白", [_RC_CONTRACT, "--add", "Projects/a_計劃#d15", "--case", "c1"], "內容是空的"),
               ("c2 沒有問過", [_RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", "c2"], "沒有 residual-ask"),
               ("c3 問過但判測得到", [_RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", "c3"], "testable"),
               ("決策內容沒有那一筆的 checker:", [_RC_CONTRACT, "--add", "Projects/a_計劃#d14", "--case", "c1"], "checker:sonnet/2026-10-14"),
               ("指標是短名", [_RC_CONTRACT, "--add", "a_計劃#d12", "--case", "c1"], "全名"),
               ("合約行還沒有 [audit:]", [_RC_UNAUDITED, "--add", "Projects/a_計劃#d12", "--case", "c1"], "[audit:]"),
               ("--add 沒帶 --case", [_RC_CONTRACT, "--add", "Projects/a_計劃#d12"], "--case"))
        for name, args, why in bad:
            r = run(v, "guard", "residual", "Systems/S", *args)
            check(f"S1 {name} → 回 2 且說明理由", r.returncode == 2 and why in r.stderr, f"rc={r.returncode} {r.stderr[-300:]}")
            check(f"S1 {name} → 筆記沒動", s.read_text(encoding="utf-8") == before, "")
        check("S1 不合格的都沒有產生索引", not (root / "governance" / "residual-index.json").exists(), "")
        r = run(v, "guard", "residual", "Systems/S", _RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", "c1")
        txt = s.read_text(encoding="utf-8")
        line = next(l for l in txt.splitlines() if _RC_CONTRACT in l)
        check("S1 合格 → 回 0、標記加在那條合約行尾", r.returncode == 0 and line.endswith(f"[audit:{_RC_AUDIT}] [residual:Projects/a_計劃#d12]"),
              f"rc={r.returncode} {r.stderr[-300:]}\n{line}")
        check("S1 另一條合約沒被動到", f"{_RC_UNAUDITED} [test:test_rc_guard]\n" in txt, txt)
        idx = _j.loads((root / "governance" / "residual-index.json").read_text(encoding="utf-8"))
        ent = idx.get("entries") or []
        check("S1 索引一筆:節點、殘留決策、about_code、測試所在的檔",
              len(ent) == 1 and ent[0].get("node") == "Systems/S" and ent[0].get("residuals") == ["Projects/a_計劃#d12"]
              and ent[0].get("about_code") == ["src/a.py"] and ent[0].get("test_files") == ["tests/test_a.py"] and ent[0].get("fp"),
              repr(idx))
        r2 = run(v, "guard", "residual", "Systems/S", _RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", "c1")
        txt2 = s.read_text(encoding="utf-8")
        check("S1 同一個標記再寫 → 回 0、說已經有了、不重複加", r2.returncode == 0 and "已經有了" in r2.stdout and txt2.count("[residual:") == 1,
              f"rc={r2.returncode} {r2.stdout[-200:]}")
        r3 = run(v, "guard", "residual", "Systems/S", _RC_CONTRACT, "--remove", "Projects/a_計劃#d99")
        check("S1 --remove 找不到那個標記 → 回 2", r3.returncode == 2 and s.read_text(encoding="utf-8") == txt2, r3.stderr[-200:])
        r4 = run(v, "guard", "residual", "Systems/S", _RC_CONTRACT, "--remove", "Projects/a_計劃#d12")
        idx2 = _j.loads((root / "governance" / "residual-index.json").read_text(encoding="utf-8"))
        check("S1 --remove → 標記拿掉、[audit:] 照留、索引清空",
              r4.returncode == 0 and "[residual:" not in s.read_text(encoding="utf-8")
              and f"[audit:{_RC_AUDIT}]" in s.read_text(encoding="utf-8") and idx2.get("entries") == [], f"{r4.stderr[-200:]} {idx2}")
        r5 = run(v, "guard", "residual", "Systems/S", _RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", "c1", "--remove", "Projects/a_計劃#d12")
        check("S1 --add 與 --remove 一起給 → 回 2", r5.returncode == 2, r5.stderr[-200:])
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_guard_audit_keeps_residual():
    """[審查收斂規則 S2] 對帶 [residual:] 的合約重跑 guard audit:只換 [audit:] 那一段,[residual:] 與其餘原文不變。"""
    import shutil as _sh
    root, v, g = _rc_repo("rc-s2", residual_line="[residual:Projects/a_計劃#d12] [residual:Projects/a_計劃#d13]")
    s = v / "Systems" / "S.md"
    try:
        old = next(l for l in s.read_text(encoding="utf-8").splitlines() if _RC_CONTRACT in l)
        check("★前置★ 現場有兩個殘留標記", old.count("[residual:") == 2, old)
        r = run(v, "guard", "audit", "Systems/S", _RC_CONTRACT, "--model", "opus", "--date", "2026-10-20")
        new = next(l for l in s.read_text(encoding="utf-8").splitlines() if _RC_CONTRACT in l)
        check("S2 重審成功、新戳記生效", r.returncode == 0 and "[audit:opus/2026-10-20]" in new and _RC_AUDIT not in new, f"{r.stderr[-200:]}\n{new}")
        check("S2 [residual:] 原樣保留(位置與內容都不變)",
              new == old.replace(f"[audit:{_RC_AUDIT}]", "[audit:opus/2026-10-20]"), f"\n舊:{old}\n新:{new}")
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_doctor_checks_residual_ref():
    """[審查收斂規則 S3] [residual:] 指到的決策事後被翻案或被刪:doctor 報錯、指出去哪一篇補或用 --remove 拿掉。"""
    import shutil as _sh
    root, v, g = _rc_repo("rc-s3", residual_line="[residual:Projects/a_計劃#d12]")
    p = v / "Projects" / "a_計劃.md"
    try:
        _rc_ask(v, "c1")   # 手寫的標記要有第二個代理的問答才合格(r1 G3:doctor 跟 --add 同一套驗法),前置才是「決策好好的」
        run(v, "guard", "residual", "--reindex", expect_rc=0)
        r0 = run(v, "doctor")
        check("★前置★ 決策好好的 → doctor 不報殘留", "[residual:Projects/a_計劃#d12]" not in r0.stdout, r0.stdout[-600:])
        p.write_text(p.read_text(encoding="utf-8").replace("    id: d12\n    decided: 2026-10-14\n",
                                                           "    id: d12\n    decided: 2026-10-14\n    valid: false\n    superseded_by: Projects/a_計劃#d14\n    ended: 2026-10-15\n"),
                     encoding="utf-8")
        r1 = run(v, "doctor")
        check("S3 被翻案 → doctor 報錯並指路", "[residual:Projects/a_計劃#d12]" in r1.stdout and "已被翻案" in r1.stdout
              and "去 Projects/a_計劃 補回那筆決策" in r1.stdout and "guard residual" in r1.stdout and "--remove" in r1.stdout, r1.stdout[-1200:])
        txt = p.read_text(encoding="utf-8")
        start = txt.index("  - content: 殘留:")
        end = txt.index("  - content: 已被翻案")
        p.write_text(txt[:start] + txt[end:], encoding="utf-8")
        r2 = run(v, "doctor")
        check("S3 被刪 → doctor 報找不到", "[residual:Projects/a_計劃#d12]" in r2.stdout and "找不到" in r2.stdout, r2.stdout[-1200:])
        check("S3 有問題時 doctor --strict 不是 0", run(v, "doctor", "--strict").returncode != 0, "")
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_inv_tag_strips_residual():
    """[審查收斂規則 S4] 帶 [residual:] 的合約行:乾淨宣稱文字、合約定位、家筆記正式行比對、guard list 都跟沒有標記時一樣。"""
    import shutil as _sh
    m = _load_lumos()
    base = f"KEY:★INVARIANT★ {_RC_CONTRACT} [test:test_rc_guard] [audit:{_RC_AUDIT}]"
    withr = base + " [residual:Projects/a_計劃#d12]"
    body = lambda l: m.INVARIANT_RE.match(l).group(1)
    check("S4 乾淨宣稱文字相同", m.strip_test_refs(body(withr))[0] == m.strip_test_refs(body(base))[0] == _RC_CONTRACT,
          repr(m.strip_test_refs(body(withr))))
    lines = ["---", "type: system", "summary: |-", "  " + withr, "---", "# S"]
    check("S4 合約定位:標記裡的字不算宣稱文字(對不到)", m._kill_find_contract(lines, 1, 4, "a_計劃#d12") == (None, "none"),
          repr(m._kill_find_contract(lines, 1, 4, "a_計劃#d12")))
    check("S4 合約定位:宣稱文字照樣對得到", m._kill_find_contract(lines, 1, 4, _RC_CONTRACT) == (3, None), "")
    check("S4 家筆記正式行比對:跟沒有標記的原句相等", m._guard_formal_line(lines, 4, _RC_CONTRACT) == 3,
          repr(m._guard_formal_line(lines, 4, _RC_CONTRACT)))
    root, v, g = _rc_repo("rc-s4", residual_line="[residual:Projects/a_計劃#d12]")
    try:
        r = run(v, "guard", "list")
        shown = [l.strip() for l in r.stdout.splitlines() if _RC_CONTRACT in l]
        check("S4 guard list 的乾淨文字跟沒有標記時一樣", shown == [_RC_CONTRACT], repr(shown))
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_dispatch_lens_badge_shows_residual():
    """[審查收斂規則 S5] 派工鏡頭:帶 [residual:] 的合約行徽章標「⚠帶殘留 N 筆」(N=不同決策數);超過 200 字、平台設定讀不到時也一樣。"""
    import json as _json, shutil as _sh
    for multi in (False, True):
        d, v = _mk_lens_bound_repo(multi=multi, residual=True)
        try:
            r = run(v, "dispatch-lens", "main..HEAD", "--repo", str(d), "--json", "--no-cache")
            data = _json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {}
            text = data.get("text", "")
            tag = "平台設定讀不到" if multi else "平台設定正常"
            eta = [l for l in text.splitlines() if "★ eta 規則" in l]   # 「beta 規則」也含 eta 規則,要帶前面的 ★
            check(f"S5 {tag}:重複的同一筆只算一次 → 帶殘留 2 筆", len(eta) == 1 and eta[0].endswith("⚠帶殘留 2 筆"), repr(eta) + text[:600])
            lng = [l for l in text.splitlines() if "omega" in l]
            check(f"S5 {tag}:超過 200 字、標記在第 200 字之後也標出來", len(lng) == 1 and lng[0].endswith("⚠帶殘留 1 筆") and "[residual:" not in lng[0],
                  repr(lng)[:400])
            plain = [l for l in text.splitlines() if "alpha 不得回傳負數" in l]
            check(f"S5 {tag}:沒標記的合約行不加殘留徽章", len(plain) == 1 and "帶殘留" not in plain[0], repr(plain))
        finally:
            _sh.rmtree(d, ignore_errors=True)


def t_pitfalls_tier_high_on_residual_index():
    """[審查收斂規則 S6] 推送範圍改到殘留索引(起點或頂端版本)列的檔 → high;同一提交拿掉標記、改名也 high;沒有索引 → 分級照舊。"""
    import json as _j, shutil as _sh
    def tier(v, root):
        r = run(v, "pitfalls", "--diff", "main..HEAD", "--no-lint", "--json", "--repo", str(root))
        try:
            return _j.loads(r.stdout)
        except ValueError:
            return {"tier": None, "tier_reason": r.stdout[-200:] + r.stderr[-200:]}
    idx = {"version": 1, "entries": [{"node": "Systems/S", "fp": "x", "residuals": ["Projects/a_計劃#d12"],
                                      "about_code": ["src/a.py"], "test_files": ["tests/test_a.py"]}]}
    roots = []
    try:
        # 沒有索引:分級照舊(改程式檔、沒命中型樣 → standard,理由不提殘留)
        root, v, g = _rc_repo("rc-s6-none"); roots.append(root)
        g("checkout", "-qb", "feat"); (root / "src" / "a.py").write_text("def a():\n    return 3\n", encoding="utf-8"); g("commit", "-qam", "x")
        d0 = tier(v, root)
        check("S6 沒有索引 → 跟現在一樣(standard、不提殘留)", d0["tier"] == "standard" and "殘留" not in d0.get("tier_reason", ""), repr(d0)[:300])

        def with_index(tag):
            root, v, g = _rc_repo(tag); roots.append(root)
            (root / "governance").mkdir()
            (root / "governance" / "residual-index.json").write_text(_j.dumps(idx, ensure_ascii=False), encoding="utf-8")
            g("add", "-A"); g("commit", "-qm", "index"); g("checkout", "-qb", "feat")
            return root, v, g
        root, v, g = with_index("rc-s6-hit")
        (root / "src" / "a.py").write_text("def a():\n    return 3\n", encoding="utf-8"); g("commit", "-qam", "x")
        d1 = tier(v, root)
        check("S6 改到 about_code 的檔 → high、理由說帶殘留", d1["tier"] == "high" and "改到帶殘留合約守的程式" in d1.get("tier_reason", ""), repr(d1)[:300])
        root, v, g = with_index("rc-s6-test")
        (root / "tests" / "test_a.py").write_text("def test_rc_guard():\n    assert 1\n", encoding="utf-8"); g("commit", "-qam", "x")
        check("S6 改到合約綁定測試所在的檔 → high", tier(v, root)["tier"] == "high", "")
        root, v, g = with_index("rc-s6-miss")
        (root / "src" / "b.py").write_text("def b():\n    return 5\n", encoding="utf-8"); g("commit", "-qam", "x")
        d2 = tier(v, root)
        check("S6 改到索引外的檔 → 不升 high", d2["tier"] == "standard", repr(d2)[:300])
        root, v, g = with_index("rc-s6-drop")
        (root / "governance" / "residual-index.json").write_text(_j.dumps({"version": 1, "entries": []}), encoding="utf-8")
        (root / "src" / "a.py").write_text("def a():\n    return 3\n", encoding="utf-8"); g("commit", "-qam", "drop + change")
        check("S6 同一提交拿掉索引裡那筆又改程式 → 起點版本照算 high", tier(v, root)["tier"] == "high", "")
        root, v, g = with_index("rc-s6-mv")
        g("mv", "src/a.py", "src/c.py"); g("commit", "-qm", "rename")
        check("S6 把那支檔改名 → high(舊路徑算改到)", tier(v, root)["tier"] == "high", "")
        root, v, g = _rc_repo("rc-s6-head"); roots.append(root)
        g("checkout", "-qb", "feat")
        (root / "governance").mkdir()
        hidx = {"version": 1, "entries": [dict(idx["entries"][0], about_code=["src/b.py"], test_files=[])]}
        (root / "governance" / "residual-index.json").write_text(_j.dumps(hidx), encoding="utf-8")
        (root / "src" / "b.py").write_text("def b():\n    return 5\n", encoding="utf-8"); g("add", "-A"); g("commit", "-qm", "add index + change")
        check("S6 這次推送才加的殘留(頂端版本)也算 → high", tier(v, root)["tier"] == "high", "")
        root, v, g = _rc_repo("rc-s6-bad"); roots.append(root)
        (root / "governance").mkdir(); (root / "governance" / "residual-index.json").write_text("{壞掉", encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "bad"); g("checkout", "-qb", "feat")
        (root / "src" / "a.py").write_text("def a():\n    return 3\n", encoding="utf-8"); g("commit", "-qam", "x")
        check("S6 索引讀不出 → 什麼都不做(standard)", tier(v, root)["tier"] == "standard", "")
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_loop_escape_residual_ref():
    """[審查收斂規則 S7] loop escape --residual-ref:記進 residual_ref;找不到/短名回 2;跟 --list、撤回、--auto 一起用回 2;escape-stats 印筆數。"""
    import json as _j
    v = _mk_escape_fixture(review=[("甲", "standard")], converged=["甲"], escapes=[_esc_row("甲", token="ESC-A", sha="s1")])
    (v / "Projects" / "a_計劃.md").write_text("---\ntype: project\nstatus: doing\n" + _RC_PLAN_DECISIONS + "---\n# a\n", encoding="utf-8")
    log = v.parent / ".escape-log.jsonl"
    base = ["loop", "escape", "甲", "--stage", "CI", "--severity", "major", "--desc", "多節點下超賣", "--sha", "abc1234"]
    before = log.read_text(encoding="utf-8")
    for name, ref in (("找不到", "Projects/a_計劃#d99"), ("已翻案", "Projects/a_計劃#d13"), ("短名", "a_計劃#d12")):
        r = run(v, *base, "--residual-ref", ref)
        check(f"S7 指到{name}的決策 → 回 2、帳不變", r.returncode == 2 and log.read_text(encoding="utf-8") == before, r.stderr[-200:])
    for name, args in (("--list", ["loop", "escape", "--list"]),
                       ("撤回", ["loop", "escape", "--withdraw", "ESC-A", "--reason", "理由夠長了", "--withdrawn-by", "t"]),
                       ("--auto", ["loop", "escape", "--auto", "--range", "a..b", "--stage", "CI", "--severity", "major", "--desc", "d"])):
        r = run(v, *args, "--residual-ref", "Projects/a_計劃#d12")
        check(f"S7 跟 {name} 一起用 → 回 2", r.returncode == 2 and log.read_text(encoding="utf-8") == before, r.stderr[-200:])
    r = run(v, *base, "--residual-ref", "Projects/a_計劃#d12")
    rec = [_j.loads(l) for l in log.read_text(encoding="utf-8").splitlines() if l.strip()][-1]
    check("S7 合格 → 回 0、residual_ref 記進帳", r.returncode == 0 and rec.get("residual_ref") == "Projects/a_計劃#d12", f"{r.stderr[-200:]} {rec}")
    st = _esc_stats(v)
    check("S7 escape-stats --json 數到 1 筆帶 residual_ref", st["totals"].get("residual_ref") == 1, repr(st["totals"]))
    r2 = run(v, "loop", "escape-stats")
    check("S7 escape-stats 印帶殘留歸因的筆數", "歸因到殘留 1 列" in r2.stdout, r2.stdout[-400:])


def t_reference_audit_q3_rules():
    """[審查收斂規則 S8] lumos-project-notes 審計五問段寫著:三種去向、分不清先當殺得掉的局部退化、第二個獨立代理與 checker:、三輪上限;不要求逐字貼。"""
    _need_src("skills/lumos-project-notes/reference.md")
    import re as _re
    ref = (Path(GRAPHCTL).resolve().parent.parent / "skills" / "lumos-project-notes" / "reference.md").read_text(encoding="utf-8")
    i = ref.index("### ★INVARIANT★ → `[audit:]` 獨立合法性審計")
    sec = ref[i:ref.index("\n### ", i + 10)]
    for k in ("局部退化,殺得掉", "局部退化,殺不掉", "繞過設計"):
        check(f"S8 寫著去向「{k}」", k in sec, "")
    check("S8 寫著分不清先當殺得掉的局部退化", _re.search(r"分不清[^。\n]{0,20}殺得掉", sec) is not None, "")
    check("S8 寫著第二個獨立代理", "第二個獨立代理" in sec and "residual-ask" in sec, "")
    check("S8 寫著 checker: 行", "checker:<" in sec or "checker:" in sec, "")
    check("S8 寫著三輪上限", _re.search(r"三輪[^。\n]{0,6}上限|上限[^。\n]{0,6}三輪", sec) is not None, "")
    check("S8 寫著編排者只能往嚴改", "往嚴" in sec, "")
    bad = [m.start() for m in _re.finditer("逐字貼", sec) if not _re.search(r"(勿|不要|別|不|不准|不必)[^。\n]{0,4}$", sec[max(0, m.start() - 8):m.start()])]
    check("S8 沒有要求派工時逐字貼(出現「逐字貼」都是否定說法)", not bad, repr([sec[max(0, b - 20):b + 10] for b in bad]))
    # r1 G5(代碼審合約席 major):第 3 問的放行條件不能寫成「已記成殘留」——記殘留要先有 [audit:],兩句互卡;
    # 放行改成「每個反例都殺掉,或經第二個代理確認測不到」,並寫明順序 問答 → 蓋 [audit:] → 記殘留決策 → guard residual --add。
    # 判準來源:r1-合約-sonnet.md Finding 1;同一句在方法論與計劃也要一致(散落同句一起改)。
    def _order_ok(text):
        for ln in text.splitlines():
            if "順序" not in ln:
                continue
            pos = [ln.find(k) for k in ("residual-ask", "guard audit", "decision-add", "guard residual <")]
            if all(p >= 0 for p in pos) and pos == sorted(pos):
                return True
        return False
    q3 = next((l for l in sec.splitlines() if "③" in l and "測試夠格" in l), "")
    check("G5 第 3 問的放行條件是「每個反例都殺掉,或經第二個代理確認測不到」", "每個反例都殺掉" in q3 and "第二個獨立代理確認測不到" in q3, q3[:300])
    check("G5 第 3 問不再要求「已記成殘留才放行」", "記成殘留(`[residual:]`)的才放行" not in q3, q3[:300])
    check("G5 手冊寫明順序:問答 → guard audit → decision-add → guard residual --add", _order_ok(sec), "")
    root_ = Path(GRAPHCTL).resolve().parent.parent
    for rel_ in ("docs/methodology/圖譜即合約.md", "docs/lumos-toolchain-knowledge/Projects/審查收斂規則_計劃.md",
                 "skills/lumos-project-notes/commands/06-代碼審與推送.md"):
        txt_ = (root_ / rel_).read_text(encoding="utf-8")
        check(f"G5 {rel_} 也寫同一個順序", _order_ok(txt_), "")
    # r2 G8(代碼審合約席):06 手冊與 design-loop 講第 3 問的 KEY 行也要同一個順序;手冊說寫入時驗的是 [audit:] 日期不早於問答,不是只驗存在
    dl_ = (root_ / "docs/lumos-toolchain-knowledge/Systems/design-loop.md").read_text(encoding="utf-8")
    kl_ = "\n".join(l for l in dl_.splitlines() if l.strip().startswith("KEY:") and "第 3 問" in l)
    check("G8 design-loop 講第 3 問的 KEY 行寫同一個順序", _order_ok(kl_), kl_[:300])
    ord_ = next((l for l in sec.splitlines() if "**記殘留**" in l), "")
    check("G8 手冊說第 ④ 步驗最近一次 guard audit 晚於問答(r3 G5:比治理帳事件、不比戳記日期)",
          "最近一次 `guard audit` 晚於" in ord_ and "找不到審計紀錄" in ord_ and "不早於" not in ord_ and "驗前三步都做了" not in ord_, ord_[:300])
    # r3 G1:「只准問一次」是方便不是保證,把關在新增殘留的推送要過高風險代碼審——手冊、06、方法論、計劃都要這樣講
    for rel_ in ("skills/lumos-project-notes/reference.md", "skills/lumos-project-notes/commands/06-代碼審與推送.md",
                 "docs/methodology/圖譜即合約.md", "docs/lumos-toolchain-knowledge/Projects/審查收斂規則_計劃.md"):
        txt_ = (root_ / rel_).read_text(encoding="utf-8")
        check(f"r3 G1 {rel_} 寫明只准問一次是方便、把關在新增殘留的推送過高風險代碼審",
              _re.search(r"只准問一次[^。\n]{0,20}方便", txt_) is not None and "新增殘留的推送要過高風險代碼審" in txt_, "")
    # r4 G5(合約席 F4):講到這件事的每一個檔都要照實講,而且逐行看——原本只在四個檔各找「整檔任一處」符合,
    # 同檔另一行寫回「只准問一次=保證」照綠,design-loop、guard-kill、pitfalls-code-loop 與 lumos 的提示文字也沒涵蓋。
    # 規則一條:凡是提到「只准問一次」的那一行都要同時說是方便;「擋得住重問」的舊說法一處都不准留;每個檔都寫明把關在高風險代碼審。
    for rel_ in ("skills/lumos-project-notes/reference.md", "skills/lumos-project-notes/commands/06-代碼審與推送.md",
                 "docs/methodology/圖譜即合約.md", "docs/lumos-toolchain-knowledge/Projects/審查收斂規則_計劃.md",
                 "docs/lumos-toolchain-knowledge/Systems/design-loop.md", "docs/lumos-toolchain-knowledge/Systems/guard-kill.md",
                 "docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md", "scripts/lumos"):
        txt_ = (root_ / rel_).read_text(encoding="utf-8")
        bare_ = [ln.strip()[:80] for ln in txt_.splitlines() if "只准問一次" in ln and "方便" not in ln]
        check(f"r4 G5 {rel_} 提到只准問一次的每一行都說是方便", not bare_, repr(bare_[:3]))
        old_ = [k for k in ("不能換代理重問", "不准換人重問", "不准換代理重問") if k in txt_]
        check(f"r4 G5 {rel_} 沒有「擋得住重問」的舊說法", not old_, repr(old_))
        check(f"r4 G5 {rel_} 寫明把關在高風險代碼審", "高風險代碼審" in txt_, "")


def t_guard_residual_ask_once():
    """[審查收斂規則 S9] 同一條合約同一個反例只准問一次;問答記治理帳(residual-ask);doctor 在索引跟圖譜不一致時報錯並給 --reindex。"""
    import json as _j, shutil as _sh
    m = _load_lumos()
    check("S9 閘名 residual-ask 在 _KNOWN_GATES", "residual-ask" in m._KNOWN_GATES, "")
    root, v, g = _rc_repo("rc-s9")
    try:
        r = _rc_ask(v, "c1")
        ev = _rc_gov(root)
        check("S9 第一次問 → 回 0、記一筆帶節點、指紋、反例、checker、結論",
              r.returncode == 0 and len(ev) == 1 and ev[0].get("node") == "Systems/S" and ev[0].get("case") == "c1"
              and ev[0].get("checker") == "sonnet/2026-10-14" and ev[0].get("verdict") == "untestable" and ev[0].get("fp"), f"{r.stderr[-200:]} {ev}")
        r2 = _rc_ask(v, "c1", verdict="testable", checker="opus/2026-10-15")
        check("S9 同一反例換代理重問 → 回 2、帳上仍只有一筆", r2.returncode == 2 and "已經問過" in r2.stderr and len(_rc_gov(root)) == 1, r2.stderr[-200:])
        check("S9 別的反例照樣能問", _rc_ask(v, "c2", verdict="testable").returncode == 0 and len(_rc_gov(root)) == 2, "")
        check("S9 別條合約的同一個反例編號是另一件事", _rc_ask(v, "c1", substr=_RC_UNAUDITED).returncode == 0, "")
        check("S9 --checker 格式不對 → 回 2", _rc_ask(v, "c9", checker="sonnet").returncode == 2, "")
        run(v, "guard", "residual", "Systems/S", _RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", "c1", expect_rc=0)
        r0 = run(v, "doctor")
        check("★前置★ 剛寫完索引 → doctor 不報索引不一致", "殘留索引" not in r0.stdout, r0.stdout[-800:])
        ip = root / "governance" / "residual-index.json"
        ip.write_text(_j.dumps({"version": 1, "entries": []}), encoding="utf-8")
        r1 = run(v, "doctor")
        check("S9 索引少了圖譜裡的殘留 → doctor 報錯並給 --reindex", "殘留索引" in r1.stdout and "guard residual --reindex" in r1.stdout, r1.stdout[-1200:])
        run(v, "guard", "residual", "--reindex", expect_rc=0)
        check("S9 --reindex 之後一致", "殘留索引" not in run(v, "doctor").stdout, "")
        d = _j.loads(ip.read_text(encoding="utf-8"))
        d["entries"][0]["about_code"] = ["src/zzz.py"]
        ip.write_text(_j.dumps(d), encoding="utf-8")
        check("S9 about_code 清單對不上 → doctor 報錯", "殘留索引" in run(v, "doctor").stdout, "")
        ip.unlink()
        check("S9 圖譜有殘留卻沒有索引 → doctor 報錯", "殘留索引" in run(v, "doctor").stdout, "")
    finally:
        _sh.rmtree(root, ignore_errors=True)


# ── 代碼審 code-審查收斂規則 r1 的修正(九組;r1-intake.md〈根因分組與處置〉)──
# 預期值都是手寫的固定例子:同一個反例的寫法變體、同一筆決策的大小寫變體、加一個句號的宣稱、索引寫不進去的現場,
# 不呼叫被測函式產生 expected。

def t_residual_identity_normalized():
    """[r1 G1] 反例編號、殘留指標、宣稱指紋各有正規形:c1/C1/c1./c-1 是同一個反例;projects/A_計劃#d12 是同一筆決策;
    宣稱加句號或空白不換合約、改了字詞就是另一條;--checker 只收半形真日期;已有同一個指標時換 --case 照驗問答。"""
    import shutil as _sh
    m = _load_lumos()
    fp = m._residual_claim_fp
    check("G1 指紋:句尾加句號、頭尾加空白、標記增減都是同一句",
          fp("下單不得超賣") == fp("下單不得超賣。") == fp(" 下單不得超賣 ") == fp("下單不得超賣 [audit:x/2026-01-01] [residual:P/a#d1]"),
          repr([fp("下單不得超賣"), fp("下單不得超賣。")]))
    check("G1 指紋:全形英數跟半形同一句(NFKC)", fp("Ａ值不得為負") == fp("A值不得為負"), "")
    check("G1 指紋:改了字詞是另一條合約(要重審)", fp("下單不得超賣") != fp("下單不得超量"), "")
    check("G1 反例編號正規形:c1、C1、c1. 同一個;c1 與 c2、c11 不同",
          len({m._residual_case_key(x) for x in ("c1", "C1", "c1.")}) == 1
          and len({m._residual_case_key(x) for x in ("c1", "c2", "c11")}) == 3, "")
    root, v, g = _rc_repo("rc-g1")
    s = v / "Systems" / "S.md"
    try:
        check("★前置★ c1 第一次問(判 testable)", _rc_ask(v, "c1", verdict="testable").returncode == 0, "")
        for var in ("C1", "c1."):
            r = _rc_ask(v, var)
            check(f"G1 同一個反例換寫法 {var} 重問 → 回 2、帳上仍只有一筆 c1", r.returncode == 2 and "已經問過" in r.stderr
                  and len(_rc_gov(root)) == 1, f"rc={r.returncode} {r.stderr[-200:]}")
        txt = s.read_text(encoding="utf-8")
        s.write_text(txt.replace(f"{_RC_CONTRACT} [test:", f"{_RC_CONTRACT}。 [test:"), encoding="utf-8")
        r = _rc_ask(v, "c1")
        check("G1 宣稱尾端加句號 → 還是同一條合約,c1 不准再問", r.returncode == 2 and "已經問過" in r.stderr, r.stderr[-200:])
        s.write_text(txt.replace(f"{_RC_CONTRACT} [test:", f"{_RC_CONTRACT}且不得負庫存 [test:"), encoding="utf-8")
        r = _rc_ask(v, "c1", verdict="untestable")
        check("G1 宣稱改了字詞 → 另一條合約,c1 問得到(改字重問交給推送分級的「新增了殘留」,r3 G1;t_pitfalls_residual_added_needs_review)",
              r.returncode == 0, r.stderr[-200:])
        check("G1 宣稱改了字詞 → 另一條合約,沒判過 testable 的 c5 可以問", _rc_ask(v, "c5", verdict="untestable").returncode == 0, "")
        s.write_text(txt, encoding="utf-8")
        for bad in ("x/２０２６-１０-１４", "sonnet/9999-99-99", "sonnet/2026-02-30", "sonnet/2026-1-4"):
            r = _rc_ask(v, "c7", checker=bad)
            check(f"G1 --checker {bad} → 回 2", r.returncode == 2 and "--checker" in r.stderr, f"rc={r.returncode} {r.stderr[-200:]}")
        check("★前置★ c2 問過判 untestable", _rc_ask(v, "c2").returncode == 0, "")
        r = run(v, "guard", "residual", "Systems/S", _RC_CONTRACT, "--add", "projects/A_計劃#d12", "--case", "C2")
        line = next(l for l in s.read_text(encoding="utf-8").splitlines() if _RC_CONTRACT in l)
        check("G1 大小寫變體的指標與反例 → 寫成正式路徑", r.returncode == 0 and line.endswith("[residual:Projects/a_計劃#d12]"),
              f"rc={r.returncode} {r.stderr[-300:]}\n{line}")
        r = run(v, "guard", "residual", "Systems/S", _RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", "c2")
        check("G1 同一筆決策換寫法再加 → 已經有了、只有一個標記",
              r.returncode == 0 and "已經有了" in r.stdout and s.read_text(encoding="utf-8").count("[residual:") == 1, r.stdout[-200:] + r.stderr[-200:])
        r = run(v, "guard", "residual", "Systems/S", _RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", "c9")
        check("G1 已有同一個指標、這次 --case 沒問過 → 照驗、回 2(不早退)", r.returncode == 2 and "沒有 residual-ask" in r.stderr,
              f"rc={r.returncode} {r.stdout[-200:]} {r.stderr[-200:]}")
        r = run(v, "guard", "residual", "Systems/S", _RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", "c1")
        check("G1 已有同一個指標、這次 --case 判的是 testable → 回 2", r.returncode == 2 and "testable" in r.stderr, r.stderr[-200:])
        r = run(v, "guard", "residual", "Systems/S", _RC_CONTRACT, "--remove", "PROJECTS/a_計劃#d12")
        check("G1 --remove 用大小寫變體也拿得掉", r.returncode == 0 and "[residual:" not in s.read_text(encoding="utf-8"), r.stderr[-200:])
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_guard_residual_index_write_failure():
    """[r1 G2] 合約行寫了、索引寫不進去:講實話(合約行已寫/已拿掉、索引沒更新、跑 --reindex)、回 1、不噴堆疊;
    「已經有了」「沒有這個標記」兩條路也重建索引,所以照提示重跑就補好。"""
    import json as _j, shutil as _sh
    root, v, g = _rc_repo("rc-g2")
    s = v / "Systems" / "S.md"
    ip = root / "governance" / "residual-index.json"
    add = ("guard", "residual", "Systems/S", _RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", "c1")
    rm = ("guard", "residual", "Systems/S", _RC_CONTRACT, "--remove", "Projects/a_計劃#d12")
    try:
        check("★前置★ c1 判 untestable", _rc_ask(v, "c1").returncode == 0, "")
        ip.mkdir(parents=True)   # 索引位置被一個資料夾佔住
        r = run(v, *add)
        check("G2 --add 索引寫不進去 → 回 1、說合約行已寫、索引沒更新、給 --reindex",
              r.returncode == 1 and "合約行已寫" in r.stderr and "索引沒更新" in r.stderr and "guard residual --reindex" in r.stderr
              and "Traceback" not in r.stderr, f"rc={r.returncode} {r.stderr[-400:]}")
        check("★前置★ 合約行真的已經有標記", s.read_text(encoding="utf-8").count("[residual:") == 1, "")
        r = run(v, *add)
        check("G2 照樣佔住時重跑 → 已經有了、但索引還是沒更新 → 回 1", r.returncode == 1 and "索引沒更新" in r.stderr, f"rc={r.returncode} {r.stderr[-300:]}")
        ip.rmdir()
        r = run(v, *add)
        idx = _j.loads(ip.read_text(encoding="utf-8")) if ip.is_file() else {}
        check("G2 修好再跑 → 已經有了、回 0、索引補上那一筆", r.returncode == 0 and "已經有了" in r.stdout and len(idx.get("entries") or []) == 1,
              f"rc={r.returncode} {r.stderr[-300:]} {idx}")
        ip.unlink(); ip.mkdir()
        r = run(v, *rm)
        check("G2 --remove 索引寫不進去 → 回 1、說合約行已拿掉、索引沒更新", r.returncode == 1 and "合約行已拿掉" in r.stderr and "索引沒更新" in r.stderr
              and "[residual:" not in s.read_text(encoding="utf-8"), f"rc={r.returncode} {r.stderr[-300:]}")
        ip.rmdir()
        r = run(v, *rm)
        idx = _j.loads(ip.read_text(encoding="utf-8")) if ip.is_file() else None
        check("G2 修好再跑 --remove → 沒有這個標記(回 2);圖譜沒有殘留、索引也不在,本來就一致 → 不建索引檔(r2 G6)",
              r.returncode == 2 and "沒有" in r.stderr and idx is None, f"rc={r.returncode} {r.stderr[-300:]} {idx}")
        _sh.rmtree(root / "governance"); (root / "governance").write_text("佔住", encoding="utf-8")   # mkdir 丟 OSError 那一種
        r = run(v, *add)
        check("G2 governance 是一般檔(建資料夾丟 OSError)→ 回 1、不噴堆疊、說索引沒更新",
              r.returncode == 1 and "索引沒更新" in r.stderr and "Traceback" not in r.stderr, f"rc={r.returncode} {r.stderr[-400:]}")
        r = run(v, "guard", "residual", "--reindex")
        check("G2 --reindex 寫不進去 → 回 1、不噴堆疊", r.returncode == 1 and "Traceback" not in r.stderr, f"rc={r.returncode} {r.stderr[-300:]}")
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_residual_check_shared():
    """[r1 G3] --reindex、doctor 跟 --add 同一套驗法:手寫的 [residual:] 沒有問答、決策沒 checker:、合約沒 [audit:]、
    同一反例另有 testable 都要講;--reindex 照樣寫索引但回 1;doctor 也比 test_files。"""
    import json as _j, shutil as _sh
    root, v, g = _rc_repo("rc-g3", residual_line="[residual:Projects/a_計劃#d12]")
    s = v / "Systems" / "S.md"
    ip = root / "governance" / "residual-index.json"
    try:
        r = run(v, "guard", "residual", "--reindex")
        idx = _j.loads(ip.read_text(encoding="utf-8")) if ip.is_file() else {}
        check("G3 手寫的殘留沒有問答 → --reindex 回 1、說沒有判 untestable 的 residual-ask",
              r.returncode == 1 and "untestable" in (r.stdout + r.stderr) and "residual-ask" in (r.stdout + r.stderr), f"rc={r.returncode} {r.stdout[-300:]} {r.stderr[-300:]}")
        check("G3 不合格也照樣寫進索引(寧可多升 high)", len(idx.get("entries") or []) == 1, repr(idx))
        r = run(v, "doctor")
        check("G3 doctor 報那條殘留不合格", "residual-ask" in r.stdout and "Systems/S" in r.stdout and "不合格" in r.stdout, r.stdout[-1500:])
        check("★前置★ 補問 c1 判 untestable", _rc_ask(v, "c1").returncode == 0, "")
        r = run(v, "guard", "residual", "--reindex")
        check("G3 補問之後 --reindex 回 0", r.returncode == 0, f"{r.stdout[-300:]} {r.stderr[-300:]}")
        out = run(v, "doctor").stdout
        check("G3 補問之後 doctor 不報不合格", not any("殘留" in l and "不合格" in l for l in out.splitlines()), out[-1200:])
        # 舊帳裡同一反例另有 testable(正規化前寫進去的 C1)→ 不合格
        gp = root / "docs" / ".governance-log.jsonl"
        ev = [ln for ln in gp.read_text(encoding="utf-8").splitlines() if '"residual-ask"' in ln][-1]
        d = _j.loads(ev); d["case"] = "C1"; d["verdict"] = "testable"
        with gp.open("a", encoding="utf-8") as fh:
            fh.write(_j.dumps(d, ensure_ascii=False) + "\n")
        r = run(v, "guard", "residual", "--reindex")
        check("G3 同一反例另有判 testable 的問答 → 回 1", r.returncode == 1 and "testable" in r.stderr, f"rc={r.returncode} {r.stderr[-300:]}")
        gp.write_text("".join(l + "\n" for l in gp.read_text(encoding="utf-8").splitlines() if '"C1"' not in l), encoding="utf-8")
        # 決策沒有 checker:、合約沒有 [audit:]
        txt = s.read_text(encoding="utf-8")
        s.write_text(txt.replace("[residual:Projects/a_計劃#d12]", "[residual:Projects/a_計劃#d14]"), encoding="utf-8")
        r = run(v, "guard", "residual", "--reindex")
        check("G3 決策內容沒有 checker: → 回 1、說 checker:", r.returncode == 1 and "checker:" in r.stderr, f"rc={r.returncode} {r.stderr[-300:]}")
        s.write_text(txt.replace(f"{_RC_UNAUDITED} [test:test_rc_guard]", f"{_RC_UNAUDITED} [test:test_rc_guard] [residual:Projects/a_計劃#d12]"), encoding="utf-8")
        r = run(v, "guard", "residual", "--reindex")
        check("G3 合約行沒有 [audit:] → 回 1、說 [audit:]", r.returncode == 1 and "[audit:]" in r.stderr, f"rc={r.returncode} {r.stderr[-300:]}")
        s.write_text(txt, encoding="utf-8")
        check("★前置★ 回到合格", run(v, "guard", "residual", "--reindex").returncode == 0, "")
        # doctor 比 test_files:綁定測試搬到別支檔
        (root / "tests" / "test_a.py").write_text("def test_other():\n    assert True\n", encoding="utf-8")
        (root / "tests" / "test_b.py").write_text("def test_rc_guard():\n    assert True\n", encoding="utf-8")
        r = run(v, "doctor")
        check("G3 綁定測試搬到別支檔、索引沒重建 → doctor 報索引對不上", "殘留索引" in r.stdout and "guard residual --reindex" in r.stdout, r.stdout[-1200:])
        run(v, "guard", "residual", "--reindex", expect_rc=0)
        check("G3 重建後索引列的是新檔", _j.loads(ip.read_text(encoding="utf-8"))["entries"][0].get("test_files") == ["tests/test_b.py"], ip.read_text(encoding="utf-8"))
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_residual_test_files_skip_comments():
    """[r1 G3] 找綁定測試所在的檔先剝註解(跟測試方法掃描同一套):被註解掉的測試宣告不算那支檔有這個測試。"""
    import json as _j, shutil as _sh
    m = _load_lumos()
    root = Path(tempfile.mkdtemp(prefix="gctl-rc-g3c-"))
    try:
        (root / ".lumos").mkdir()
        (root / ".lumos" / "config.json").write_text(_j.dumps({"test_profile": "node-jest"}), encoding="utf-8")
        (root / "test").mkdir()
        (root / "test" / "a.test.js").write_text("test('rc_guard', () => { expect(1).toBe(1) })\n", encoding="utf-8")
        (root / "test" / "b.test.js").write_text("// test('rc_guard', () => {})\n/* test('rc_guard', () => {}) */\n", encoding="utf-8")
        body = "下單不得超賣 [test:rc_guard]"
        got = m._residual_test_files(root, [body]).get(body)
        files = got["files"] if isinstance(got, dict) else got
        check("G3 只列真的宣告了測試的那支檔(註解掉的不算)", files == ["test/a.test.js"], repr(got))
    finally:
        _sh.rmtree(root, ignore_errors=True)


def _rc_run(v, *args):
    """跑 lumos,但環境拿掉入口會設的那幾個 git 變數(_rc_git_env):攻擊測試證明的是「入口自己會設」,不靠父行程剛好帶著。"""
    return subprocess.run([sys.executable, GRAPHCTL, "--vault", str(v), *args], capture_output=True, text=True, env=_rc_git_env(), check=False)


def _rc_pitfalls_tier(v, root, rng="main..HEAD"):
    import json as _j
    r = _rc_run(v, "pitfalls", "--diff", rng, "--no-lint", "--json", "--repo", str(root))
    try:
        return _j.loads(r.stdout)
    except ValueError:
        return {"tier": None, "tier_reason": r.stdout[-200:] + r.stderr[-200:]}


def _rc_with_index(tag, idx, roots):
    import json as _j
    root, v, g = _rc_repo(tag); roots.append(root)
    (root / "governance").mkdir()
    (root / "governance" / "residual-index.json").write_text(_j.dumps(idx, ensure_ascii=False), encoding="utf-8")
    g("add", "-A"); g("commit", "-qm", "index"); g("checkout", "-qb", "feat")
    return root, v, g


def t_pitfalls_tier_high_on_residual_removed():
    """[r1 G4] 推送範圍裡拿掉殘留(起點索引有、頂端沒有)本身升 high;頂端索引讀不出而起點有殘留也升 high;理由分得出來;
    --remove 提示拿掉殘留的推送會被判高風險。"""
    import json as _j, shutil as _sh
    idx = {"version": 1, "entries": [{"node": "Systems/S", "fp": "x", "residuals": ["Projects/a_計劃#d12"],
                                      "about_code": ["src/a.py"], "test_files": [], "tests": []}]}
    roots = []
    try:
        root, v, g = _rc_with_index("rc-g4-drop", idx, roots)
        (root / "governance" / "residual-index.json").write_text(_j.dumps({"version": 1, "entries": []}), encoding="utf-8")
        g("commit", "-qam", "只拿掉殘留")
        d = _rc_pitfalls_tier(v, root)
        check("G4 只拿掉殘留、沒改程式 → high、理由說拿掉殘留", d["tier"] == "high" and "拿掉殘留" in d.get("tier_reason", ""), repr(d)[:400])
        root, v, g = _rc_with_index("rc-g4-del", idx, roots)
        g("rm", "-q", "governance/residual-index.json"); g("commit", "-qm", "刪掉索引")
        d = _rc_pitfalls_tier(v, root)
        check("G4 刪掉索引 → high、理由說拿掉殘留", d["tier"] == "high" and "拿掉殘留" in d.get("tier_reason", ""), repr(d)[:400])
        root, v, g = _rc_with_index("rc-g4-bad", idx, roots)
        (root / "governance" / "residual-index.json").write_text("{壞掉", encoding="utf-8"); g("commit", "-qam", "弄壞索引")
        d = _rc_pitfalls_tier(v, root)
        check("G4 頂端索引讀不出、起點有殘留 → high、理由說讀不出", d["tier"] == "high" and "讀不出" in d.get("tier_reason", ""), repr(d)[:400])
        root, v, g = _rc_with_index("rc-g4-shape", idx, roots)
        (root / "governance" / "residual-index.json").write_text(_j.dumps({"version": 1, "entries": {"x": 1}}), encoding="utf-8"); g("commit", "-qam", "形狀不對")
        d = _rc_pitfalls_tier(v, root)
        check("G4 頂端索引形狀不對、起點有殘留 → high", d["tier"] == "high" and "讀不出" in d.get("tier_reason", ""), repr(d)[:400])
        root, v, g = _rc_with_index("rc-g4-keep", idx, roots)
        (root / "README.md").write_text("x\n", encoding="utf-8"); g("add", "-A"); g("commit", "-qm", "doc")
        d = _rc_pitfalls_tier(v, root)
        check("G4 殘留沒動、沒改它守的檔 → 不升 high", d["tier"] != "high", repr(d)[:400])
        root, v, g = _rc_repo("rc-g4-msg"); roots.append(root)
        _rc_ask(v, "c1")
        run(v, "guard", "residual", "Systems/S", _RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", "c1", expect_rc=0)
        r = run(v, "guard", "residual", "Systems/S", _RC_CONTRACT, "--remove", "Projects/a_計劃#d12")
        check("G4 --remove 提示拿掉殘留的推送會被判高風險、要過代碼審", r.returncode == 0 and "拿掉殘留的推送會被判高風險" in r.stdout
              and "代碼審" in r.stdout, r.stdout[-300:])
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_pitfalls_residual_test_file_whole():
    """[r2 G1] 綁定測試所在的檔整檔算命中(拿掉上一輪「diff 碰到綁定測試名才算」的收窄):縮排在 class 裡的測試方法
    (Kotlin、class 式 pytest)只改方法本體、或只改它呼叫的輔助函式,都要升 high;改索引外的檔照舊不升。
    判準來源:r2 正確性、邊界、通才、資安四席實測——git 的 hunk 標頭只帶頂格的那一行(class 名),增刪行不含測試名,
    收窄判成沒碰到;索引裡仍帶 tests 欄的舊索引也照整檔讀。"""
    import json as _j
    import shutil as _sh
    kt = ("class FooTest {\n    @Test\n    fun guardWorks() {\n        assertEquals(1, check())\n    }\n\n"
          "    private fun check(): Int {\n        return 1\n    }\n}\n")
    py = ("def helper_assert(x):\n    assert x == 1\n\n\nclass TestFoo:\n    def test_guard(self):\n        helper_assert(1)\n")
    idx = {"version": 1, "entries": [{"node": "Systems/S", "fp": "x", "residuals": ["Projects/a_計劃#d12"], "about_code": ["src/a.py"],
                                      "test_files": ["tests/FooTest.kt", "tests/test_c.py"], "tests": ["guardWorks", "test_guard"]}]}
    roots = []
    def prep(tag, ix):
        root, v, g = _rc_repo(tag, commit=False); roots.append(root)
        (root / "tests" / "FooTest.kt").write_text(kt, encoding="utf-8")
        (root / "tests" / "test_c.py").write_text(py, encoding="utf-8")
        (root / "governance").mkdir()
        (root / "governance" / "residual-index.json").write_text(_j.dumps(ix, ensure_ascii=False), encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "init"); g("checkout", "-qb", "feat")
        return root, v, g
    try:
        cases = (("Kotlin 只改縮排測試方法的本體", "tests/FooTest.kt", kt, "assertEquals(1, check())", "assertEquals(9, check())"),
                 ("Kotlin 只改它呼叫的輔助函式", "tests/FooTest.kt", kt, "return 1", "return 2"),
                 ("class 式 pytest 只改縮排測試方法的本體", "tests/test_c.py", py, "helper_assert(1)", "helper_assert(1) or True"),
                 ("class 式 pytest 只改它呼叫的輔助函式", "tests/test_c.py", py, "assert x == 1", "assert True"))
        for i, (name, rel, src, old, new_) in enumerate(cases):
            root, v, g = prep(f"rc-r2g1-{i}", idx)
            (root / rel).write_text(src.replace(old, new_), encoding="utf-8"); g("commit", "-qam", "weaken")
            hd = subprocess.run(["git", "-C", str(root), "diff", "-U0", "main..HEAD", "--", rel], capture_output=True, text=True, check=False).stdout
            check(f"★前置★ {name}:diff 的增刪行與 hunk 標頭都不含測試名(情境成立)", "guardWorks" not in hd and "test_guard" not in hd, hd[-300:])
            d = _rc_pitfalls_tier(v, root)
            check(f"G1 {name} → high、理由說改到帶殘留合約守的程式", d["tier"] == "high" and "改到帶殘留合約守的程式" in d.get("tier_reason", ""), repr(d)[:400])
        root, v, g = prep("rc-r2g1-miss", idx)
        (root / "src" / "b.py").write_text("def b():\n    return 5\n", encoding="utf-8"); g("commit", "-qam", "x")
        check("G1 改索引外的檔 → 不升 high(整檔算只擴到索引列的檔)", _rc_pitfalls_tier(v, root)["tier"] != "high", "")
        root, v, g = prep("rc-r2g1-del", idx)
        g("rm", "-q", "tests/test_c.py"); g("commit", "-qm", "x")
        check("G1 刪掉那支測試檔 → high", _rc_pitfalls_tier(v, root)["tier"] == "high", "")
        old_ix = {"version": 1, "entries": [{k: x for k, x in idx["entries"][0].items() if k != "tests"}]}
        root, v, g = prep("rc-r2g1-old", old_ix)
        (root / "tests" / "test_c.py").write_text(py.replace("assert x == 1", "assert True"), encoding="utf-8"); g("commit", "-qam", "x")
        check("G1 沒有 tests 欄的索引也整檔命中(high)", _rc_pitfalls_tier(v, root)["tier"] == "high", "")
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_contracts_shows_residual():
    """[r1 G7] lumos contracts 對帶殘留的合約印「⚠帶殘留 N 筆」(跟 guard list 同一個寫法);沒帶的不印。"""
    import shutil as _sh
    root, v, _g = _rc_repo("rc-g7", residual_line="[residual:Projects/a_計劃#d12] [residual:Projects/a_計劃#d13]")
    try:
        r = run(v, "contracts", "Systems/S")
        blk = r.stdout.split("★INVARIANT★")
        mine = [b for b in blk if _RC_CONTRACT in b]
        other = [b for b in blk if _RC_UNAUDITED in b]
        check("G7 帶殘留的合約印 ⚠帶殘留 2 筆", len(mine) == 1 and "⚠帶殘留 2 筆" in mine[0], r.stdout[-600:])
        check("G7 沒帶殘留的合約不印", len(other) == 1 and "帶殘留" not in other[0], r.stdout[-600:])
        gl = run(v, "guard", "list").stdout
        check("G7 跟 guard list 的寫法一樣", "⚠帶殘留 2 筆" in gl, gl[-400:])
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_residual_decision_shared_resolve():
    """[r1 G9] 殘留決策的節點解析跟 _pq_decision_state 同一份:只差大小寫的兩篇並存、指標又兩篇都不完全相符 → 判不出(不取第一篇)。"""
    import shutil as _sh
    m = _load_lumos()
    root, v, g = _rc_repo("rc-g9", commit=False)
    try:
        env = m.Env(v)
        env.notes["projects/A_計劃.md"] = env.notes["Projects/a_計劃.md"]   # 模擬只差大小寫的第二篇(檔案系統可能不分大小寫,直接塞進記憶體)
        check("★前置★ _pq_decision_state 判撞名", m._pq_decision_state(env, "Systems/S.md", "PROJECTS/a_計劃#d12") == "bad", "")
        check("G9 _residual_decision 撞名時也判不出(回 None)", m._residual_decision(env, "PROJECTS/a_計劃#d12") is None,
              repr(m._residual_decision(env, "PROJECTS/a_計劃#d12")))
        check("G9 完全相符那篇照樣拿得到決策", (m._residual_decision(env, "Projects/a_計劃#d12") or {}).get("id") == "d12", "")
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_guard_audit_and_kill_add_share_contract_locate():
    """[r1 G9] 結構:guard audit、kill-add、guard residual 的「節點 → 讀檔 → 定位合約行」走同一支 _contract_locate,不各寫一份樣板
    (守的是三個指令的擋下訊息與定位規則不分岔;行為由 t_guard_audit*、t_kill_add*、t_guard_residual_write 各自驗)。"""
    import inspect as _in
    m = _load_lumos()
    for fn in ("_cmd_guard_audit_locked", "_guard_kill_add_locked", "_cmd_guard_residual_locked", "cmd_guard_residual_ask"):
        src = _in.getsource(getattr(m, fn))
        check(f"G9 {fn} 用 _contract_locate、不自己呼叫 _kill_find_contract", "_contract_locate(" in src and "_kill_find_contract(" not in src, "")
    import shutil as _sh
    root, v, g = _rc_repo("rc-g9b")
    try:
        for args in (("guard", "audit", "Systems/S", "不存在的合約"),
                     ("guard", "residual-ask", "Systems/S", "不存在的合約", "--case", "c1", "--checker", "sonnet/2026-10-14", "--verdict", "untestable")):
            r = run(v, *args)
            check(f"G9 {args[1]} 找不到合約行 → 回 2、同一句擋下訊息", r.returncode == 2 and "找不到內容含『不存在的合約』的合約 KEY 行" in r.stderr, r.stderr[-200:])
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_residual_graph_key_lines():
    """[r1 G6] 圖譜 KEY 行跟上:pitfalls-code-loop 講分級的那條 KEY 行寫到殘留升 high;design-loop 講五問、講防應試化的兩條 KEY 行寫到第 3 問的殘留。"""
    kg = Path(GRAPHCTL).resolve().parent.parent / "docs" / "lumos-toolchain-knowledge" / "Systems"
    pc = (kg / "pitfalls-code-loop.md").read_text(encoding="utf-8").splitlines()
    tier = [l for l in pc if l.strip().startswith("KEY:") and "_pitfall_tier" in l]
    check("G6 pitfalls-code-loop 分級 KEY 行寫到殘留升 high", len(tier) == 1 and "殘留" in tier[0] and "拿掉殘留" in tier[0], repr(tier)[:300])
    dl = (kg / "design-loop.md").read_text(encoding="utf-8").splitlines()
    five = [l for l in dl if l.strip().startswith("KEY:") and "五問 rubric" in l]
    anti = [l for l in dl if l.strip().startswith("KEY:") and "防應試化" in l]
    check("G6 design-loop 五問 KEY 行寫到第 3 問三種去向與殘留", len(five) == 1 and "殘留" in five[0] and "第 3 問" in five[0], repr(five)[:300])
    check("G6 design-loop 防應試化 KEY 行寫到抽考把帶殘留通過當不合格", len(anti) == 1 and "帶殘留通過" in anti[0], repr(anti)[:300])
