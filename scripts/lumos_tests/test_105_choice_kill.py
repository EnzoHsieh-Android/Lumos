# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_105_choice_kill:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 改動選擇點代碼審第二輪修補(governance/review-reports/code-改動選擇點/r2-intake.md 的 H1 到 H3)──
# 判準來源:各席報告的輸入與兩版證據(正確性 c1 c2、邊界 b1 b2、資源 r1 r2、合約 k1、通才 g1 g2、架構對齊 a1);預期是席位寫的預期或人算的例子。

def _ckt_repo(files):
    """臨時 git repo(檔 {路徑: 內容})、提交一次 → (根, 提交函式 commit({路徑: 內容}) → 新 HEAD)。"""
    root = Path(tempfile.mkdtemp(prefix="gctl-ckt-"))

    def g(*a):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t.t", *a], cwd=root, capture_output=True, text=True)

    def commit(fs):
        for p, c in fs.items():
            (root / p).parent.mkdir(parents=True, exist_ok=True)
            (root / p).write_text(c, encoding="utf-8")
        g("add", "-A")
        g("commit", "-qm", "c", "--allow-empty")
        return g("rev-parse", "HEAD").stdout.strip()
    g("init", "-q")
    commit(files)
    return root, commit


def t_choice_kill_test_files_in_test_paths():
    """[代碼審 code-改動選擇點 r2 H1 c1 b1 r2 k1 g2] 守的測試雜湊只看測試路徑裡含那支測試名(整個字)的檔、同名測試在多支測試檔都收、
    以 (平台, 測試名) 為鍵、查不完或找不到標「?」並一律重跑。輸入照席位:計劃筆記 docs/p/plan.md 寫 [test:alphaCase]、測試在
    feature/src/test/…(排在 docs 後面);正式碼裡有 alphaCaseLabel(測試名是它的子字串);兩個平台 app、lib 各有一支 sameName。
    預期(席位寫的):只改筆記 → 雜湊不變;只補強測試 → 雜湊變;改正式碼 → 不變;改 lib 那支 → 雜湊變、app 那筆不變;查詢逾時 → 存活的行照樣重跑、
    推送端不印「另一組守的測試」。翻紅釘:取全樹第一個含測試名的檔 → 前三條紅;只取一支定義檔 → 「第二支測試檔」紅;鍵只用測試名 → 兩平台那條紅;
    逾時記空字串或沒標記也帶過去 → 逾時那幾條紅。"""
    import time as _t
    m = _load_lumos_inproc()
    one = {"kotlin-junit": {"root": None, "profile": {"exts": {".kt"}}, "profile_name": "kotlin-junit"}}
    t = [{"plat": "kotlin-junit", "name": "alphaCase"}]
    test_kt = "package x\n\nclass VmTest {\n    @Test fun alphaCase() {}\n@@X@@}\n"
    root, commit = _ckt_repo({"docs/p/Projects/plan.md": "- [S1] 當開頁 應 顯示 [test:alphaCase]\n",
                              "feature/src/test/java/x/VmTest.kt": test_kt.replace("@@X@@", "")})
    roots = [root]
    try:
        one["kotlin-junit"]["root"] = root

        def sha(at):
            got, _c = m._choice_test_blobs(root, at, t, one, deadline=_t.monotonic() + 30)
            return m._choice_tests_sha(t, got)
        s0 = sha(commit({}))
        s1 = sha(commit({"docs/p/Projects/plan.md": "- [S1] 當開頁 應 顯示輸入框 [test:alphaCase]\n"}))
        check("H1 ①計劃筆記在 docs/、測試在 feature/src/test/(排在 docs 後面):只改筆記 → 雜湊不變", s1 == s0, f"{s0} {s1}")
        s2 = sha(commit({"feature/src/test/java/x/VmTest.kt": test_kt.replace("@@X@@", "    // 補強:多驗一個邊界\n")}))
        check("H1 ①只補強測試(名字不變)→ 雜湊變", s2 != s1, f"{s1} {s2}")
        s3 = sha(commit({"feature/src/test/java/x/More.kt": "package x\n\nclass More {\n    fun alphaCase() {}\n}\n"}))
        check("H1 同名測試在第二支測試檔也出現 → 收進來(雜湊變)", s3 != s2, f"{s2} {s3}")
        s4 = sha(commit({"feature/src/test/java/x/More.kt": "package x\n\nclass More {\n    fun alphaCase() { check() }\n}\n"}))
        check("H1 ★對照★ 改第二支測試檔 → 雜湊變(不是只取第一支)", s4 != s3, f"{s3} {s4}")
        s5 = sha(commit({"feature/src/test/java/x/Helper.kt": "package x\n\nval alphaCaseHelper = 1\n"}))
        check("H1 測試路徑裡只有 alphaCaseHelper(測試名是它的子字串)→ 不算定義檔、雜湊不變", s5 == s4, f"{s4} {s5}")
        got, _c = m._choice_test_blobs(root, "HEAD", t, one, deadline=_t.monotonic() + 30)
        check("H1 清單形狀 [平台, 測試名, 所在檔物件編號(多支排序後用 + 接)]", len(got) == 1 and got[0][:2] == ["kotlin-junit", "alphaCase"]
              and len(got[0][2].split("+")) == 2 and got[0][2].split("+") == sorted(got[0][2].split("+")), str(got))
        root2, commit2 = _ckt_repo({"app/src/main/java/x/Vm.kt": "package x\n\nval alphaCaseLabel = 1\n",
                                    "feature/src/test/java/x/VmTest.kt": test_kt.replace("@@X@@", "")})
        roots.append(root2)
        one["kotlin-junit"]["root"] = root2

        def sha2(at):
            got2, _c = m._choice_test_blobs(root2, at, t, one, deadline=_t.monotonic() + 30)
            return m._choice_tests_sha(t, got2)
        p0 = sha2(commit2({}))
        p1 = sha2(commit2({"app/src/main/java/x/Vm.kt": "package x\n\nval alphaCaseLabel = 2\n"}))
        check("H1 ②測試名是正式碼裡另一個字的子字串(alphaCaseLabel,排在測試檔前面):改正式碼 → 雜湊不變", p1 == p0, f"{p0} {p1}")
        p2 = sha2(commit2({"app/src/main/java/x/Vm.kt": "package x\n\nfun alphaCase() = 3\n"}))
        check("H1 ②正式碼裡有同名函式(整個字)也不算:不在測試路徑 → 雜湊不變", p2 == p0, f"{p0} {p2}")
        two_t = [{"plat": "app", "name": "sameName"}, {"plat": "lib", "name": "sameName"}]
        kt = "package x\n\nclass T {\n    @Test fun sameName() {}\n@@X@@}\n"
        root3, commit3 = _ckt_repo({"app/src/main/java/x/A.kt": "package x\n", "lib/src/main/java/x/L.kt": "package x\n",
                                    "app/src/test/java/x/AT.kt": kt.replace("@@X@@", ""), "lib/src/test/java/x/LT.kt": kt.replace("@@X@@", "    // lib\n")})
        roots.append(root3)
        plats = {p: {"root": root3 / p, "profile": {"exts": {".kt"}}, "profile_name": "kotlin-junit"} for p in ("app", "lib")}

        def two(at):
            got3, _c = m._choice_test_blobs(root3, at, two_t, plats, deadline=_t.monotonic() + 30)
            return {(a, b): c for a, b, c in got3}, m._choice_tests_sha(two_t, got3)
        b0, h0 = two(commit3({}))
        check("H1 ③兩平台同名:各自只收自己根底下的測試檔(兩筆物件編號不同)", b0.get(("app", "sameName")) != b0.get(("lib", "sameName"))
              and "?" not in "".join(b0.values()), str(b0))
        b1, h1 = two(commit3({"lib/src/test/java/x/LT.kt": kt.replace("@@X@@", "    // 補強 lib\n")}))
        check("H1 ③只補強 lib 那支 → 雜湊變、app 那筆不變", h1 != h0 and b1.get(("app", "sameName")) == b0.get(("app", "sameName"))
              and b1.get(("lib", "sameName")) != b0.get(("lib", "sameName")), f"{b0} {b1}")
        b2, h2 = two(commit3({"app/src/test/java/x/AT.kt": kt.replace("@@X@@", "    // 補強 app\n")}))
        check("H1 ③只補強 app 那支 → 雜湊變、lib 那筆不變", h2 != h1 and b2.get(("lib", "sameName")) == b1.get(("lib", "sameName")), f"{b1} {b2}")
        # ④查不完:時限用完 / git grep 逾時 → 每支記「?」、雜湊帶標記、存活的行一律重跑、推送端不印另一組守的測試
        one["kotlin-junit"]["root"] = root
        calls, real_git = [], m._lens_git
        m._lens_git = lambda *a, **k: calls.append(a) or real_git(*a, **k)
        try:
            got, complete = m._choice_test_blobs(root, "HEAD", t, one, deadline=_t.monotonic() - 1)
        finally:
            m._lens_git = real_git
        check("H1 ④時限已用完 → 一次 git 都不跑、記「?」(不是空字串)、回報沒查完", complete is False and got == [["kotlin-junit", "alphaCase", "?"]]
              and not calls, f"{got} {calls}")
        real_dl = m._lens_git_dl
        m._lens_git_dl = lambda rr, *a, **k: None if a and a[0] == "grep" else real_dl(rr, *a, **k)
        try:
            got_to, complete_to = m._choice_test_blobs(root, "HEAD", t, one, deadline=_t.monotonic() + 30)
        finally:
            m._lens_git_dl = real_dl
        check("H1 ④git grep 逾時 → 記「?」、回報沒查完", complete_to is False and got_to == [["kotlin-junit", "alphaCase", "?"]], str(got_to))
        got_nf, complete_nf = m._choice_test_blobs(root, "HEAD", [{"plat": "kotlin-junit", "name": "nowhereCase"}], one, deadline=_t.monotonic() + 30)
        check("H1 測試路徑裡找不到那支測試 → 記「?」(查完了)", complete_nf is True and got_nf == [["kotlin-junit", "nowhereCase", "?"]], str(got_nf))
        marked = m._choice_tests_sha(t, got)
        # 合成行與事件帶同一個 new_sha(代表沒換挑法;Projects/選擇點挑法易混淆寫法優先_計劃)
        x = {"file": _CHOICE_MAIN, "fp": "f" * 16, "line": 5, "status": "mutant", "mutant": {"identity": {"new_sha": "n" * 16}}}
        key = (x["file"], x["fp"])

        def pick(old, new):
            todo, carried, _d, _nu = m._choice_kill_pick({"lines": [x]}, {key: [{"verdict": "survived", "tests_sha": old, "new_sha": "n" * 16}]},
                                                         set(), set(), new, None)
            return [y["line"] for y in todo], carried
        check("H1 ④這次帶標記、上次同一個帶標記的雜湊 → 照樣重跑", pick(marked, marked) == ([5], {}), str(pick(marked, marked)))
        full = m._choice_tests_sha(t, m._choice_test_blobs(root, "HEAD", t, one, deadline=_t.monotonic() + 30)[0])
        check("H1 ④上次帶標記、這次查完 → 重跑", pick(marked, full) == ([5], {}), str(pick(marked, full)))
        check("H1 ★對照★ 兩次都查完而且一樣 → 帶過去不重跑", pick(full, full) == ([], {key: "survived"}), str(pick(full, full)))
        ev = {"verdict": "killed", "tests_sha": marked, "via": "run"}
        other = full[:-1] + ("1" if full[-1] == "0" else "0")
        check("H1 ④推送端:紀錄或這次帶標記 → 不印另一組守的測試",
              m._choice_push_stale_tests([x], {key: [ev]}, set(), full) == 0
              and m._choice_push_stale_tests([x], {key: [dict(ev, tests_sha=full)]}, set(), marked) == 0, "")
        check("H1 ★對照★ 推送端:兩邊都查完而且不同 → 照印", m._choice_push_stale_tests([x], {key: [dict(ev, tests_sha=full)]}, set(), other) == 1, "")
    finally:
        _ck_cleanup(*roots)


def t_lint_waive_choice_ai_summary():
    """[代碼審 code-改動選擇點 r2 H2 c2 b2 g1 a1] AI 放的選擇點放行:推送前小結有自己的一行(照情境段那行),不算進新增告警那行;doctor 照列。
    輸入照席位:放行檔一筆 choice:<檔>:<指紋>、origin ai、沒 ack。預期:小結印「選擇點有 1 筆 AI 放行還沒人看過」、不印新增告警那行。
    翻紅釘:小結不印選擇點那行 → 紅;選擇點混回新增告警 → 「不印新增告警那行」紅。"""
    import shutil
    root, commit = _tqg_gate_repo()
    m = _tqg_module()
    try:
        ok, err = m._lint_waivers_add(root, "choice:app/A.kt:0123456789abcdef", "choice-kill", "app/A.kt", "不適用:型別不合換了編不過不是需求", "t", origin="ai")
        check("H2 前置:AI 的選擇點放行寫得進放行檔", ok, str(err))
        commit({".lumos/lint-waivers.json": (root / ".lumos" / "lint-waivers.json").read_text(encoding="utf-8")})
        mb = _e2e_tgit(root, "rev-parse", "main").strip()
        h = _e2e_tgit(root, "rev-parse", "HEAD").strip()
        _blk, lv = _tqg_step(root, f"{mb}..{h}")
        say = _tqg_say(m._cl_say_lint_waive_notes)
        check("H2 推送前小結印選擇點那一行", (lv or {}).get("ai_pending_choice") == 1 and "選擇點有 1 筆 AI 放行還沒人看過" in say, str(lv)[:200] + say)
        check("H2 ★對照★ 不算進新增告警那一行", "新增告警閘有" not in say and "情境題有" not in say, say)
        d = _e2e_run(root, "doctor", env=_e2eg_env()).stdout
        check("H2 doctor 印選擇點放行裡 1 條是 AI 放的", "選擇點放行裡 1 條是 AI 放的" in d, d[-800:])
        # 代碼審 code-改動選擇點 r3 k3:doctor 的新增告警放行條數不含選擇點(翻紅釘:_lint_waivers_doctor_bits 加 lint = dict(lint, **choice) → 紅)
        check("r3 k3 doctor 選擇點放行另列、不算進新增告警的放行清單條數", "另有選擇點放行 1 條" in d and "放行清單有" not in d and "放行清單裡" not in d,
              d[-800:])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_choice_scan_batch_budget():
    """[代碼審 code-改動選擇點 r2 H3 r1] 推送前那一圈:先整批掃一次(整批失敗才逐檔),掃描與挑壞法各自計時。輸入照資源席:1400 支各一行選擇點的小檔;
    掃描把推送時限用光的情況(假掃描在回來前睡到時限過了;時限調成 5 秒)。預期:1400 支都判得到(不是全部算不出來);掃完的檔照判、不被丟成「挑壞法超過時限」。
    翻紅釘:每支檔各開一個 ast-grep → 1400 支那條紅(時限內開不完);挑壞法跟掃描共用時限 → 第二條紅。一支會爆的檔加一支小檔照判由 t_choice_scan_per_file 守。"""
    import time as _t
    small = _choice_wrap("        if (a > b) go()\n")
    hits = [_choice_hit(small, "C-1", "a > b", mv={"A": "a", "B": "b"})]

    def scan(root, fake, **patch):
        def g(*a):
            return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True).stdout.strip()
        at, mb = g("rev-parse", "HEAD"), g("rev-parse", "main")
        run, _out = _ckp_inproc(root, fake, lambda m: _ckp_judge(m, root, f"{mb}..{at}"), **patch)
        late = [(r, w[1]) for r, w in run.acct.items() if w[0] == "沒查成"]
        return "ok", {"lines": run.box.get("lines", []), "unverified": late}
    extra = {f"app/src/main/java/x/T{i}.kt": (small, hits) for i in range(1400)}
    root, fake = _ckp_repo_src(small, hits, n_extra_files=extra)
    try:
        st, res = scan(root, fake, _KT_SIT_BUDGET=8.0)
        n = sum(1 for x in res["lines"] if x["status"] == "mutant")
        check("H3 推送前那一圈:1400 支小檔(加 Vm.kt)在時限內判得到(整批一次掃)", st == "ok" and n == 1401 and not res["unverified"],
              f"{st} {n} {res['unverified'][:2]}")
    finally:
        _ck_cleanup(root, fake)
    root, fake = _ckp_repo_src(small, hits)
    try:
        real_scan = _load_lumos_inproc()._choice_scan

        def slow_scan(rr, texts, timeout, lang="kotlin", **kw):   # 掃描一律帶語言參數(代碼審 code-CSharp選擇點回指 r1 a5)
            r = real_scan(rr, texts, timeout, lang=lang, **kw)
            if not any(x.startswith("lumos-sample") for x in texts):   # 對照樣本有自己的時限
                _t.sleep(timeout + 0.3)   # 掃描把推送時限用光(timeout 是掃描拿到的剩餘時間)
            return r
        st, res = scan(root, fake, _KT_SIT_BUDGET=12.0, _choice_scan=slow_scan)
        check("H3 掃描用光推送時限 → 掃完的檔照判(挑壞法有自己的時限)", st == "ok" and any(x["status"] == "mutant" for x in res["lines"])
              and not res["unverified"], f"{st} {res['unverified'][:2]}")
    finally:
        _ck_cleanup(root, fake)


def t_choice_test_blobs_name_shape():
    """[代碼審 code-改動選擇點 r3 a1 c2] 守的測試所在檔的查找照專案 `類別.方法` 慣例(_dotted_ident:點號兩邊都是識別字才取最後一段找;
    句子名裡的點號照整串找,同 _classify_test_refs),雜湊鍵仍是 (平台, 原測試名);副檔名不屬於該平台的檔不算。
    輸入照架構對齊席:app/src/test/java/FooTest.kt 含 `fun bar()`,綁名 FooTest.bar;正確性席:feature/src/test/resources/cases.md 寫著測試名。
    預期:FooTest.bar 找得到 FooTest.kt(不是「?」)、改那支測試雜湊變;反引號句子名 `parses 1.5 values` 整串找、只含尾段的檔不算;
    改 cases.md 雜湊不變。翻紅釘:整串 -F 找點號名 → 第一條紅;句子名也取最後一段 → 「只含尾段」那條紅;拿掉副檔名路徑樣式 → cases.md 那條紅。
    r4 k1(合約席):綁名 QuxTest.zap、zap 只在 app/src/test/java/Other.kt、QuxTest 不在任何測試檔 → 找得到 Other.kt、改它雜湊變;
    翻紅釘:點號名改取第一段 → 這兩條紅(FooTest.kt 兩段都含,原本分不出取哪段)。"""
    import time as _t
    m = _load_lumos_inproc()
    plat = {"kotlin-junit": {"root": None, "profile": {"exts": {".kt"}}, "profile_name": "kotlin-junit"}}
    foo = "package x\n\nclass FooTest {\n    @Test fun bar() {}\n@@X@@}\n"
    sent = "package x\n\nclass ParseTest {\n    @Test fun `parses 1.5 values`() {}\n@@X@@}\n"
    root, commit = _ckt_repo({"app/src/main/java/x/Foo.kt": "package x\n\nclass Foo\n",
                              "app/src/test/java/FooTest.kt": foo.replace("@@X@@", ""),
                              "app/src/test/java/ParseTest.kt": sent.replace("@@X@@", ""),
                              "app/src/test/java/Tail.kt": "package x\n\n// 5 values\n",
                              "app/src/test/java/Other.kt": "package x\n\nclass Other {\n    @Test fun zap() {}\n}\n",
                              "feature/src/test/resources/cases.md": "- FooTest.bar\n- parses 1.5 values\n- alphaCase\n"})
    try:
        plat["kotlin-junit"]["root"] = root

        def blobs(tests, at="HEAD"):
            got, _c = m._choice_test_blobs(root, at, tests, plat, deadline=_t.monotonic() + 30)
            return got, m._choice_tests_sha(tests, got)

        def oid(path):
            return subprocess.run(["git", "rev-parse", f"HEAD:{path}"], cwd=root, capture_output=True, text=True).stdout.strip()
        dotted = [{"plat": "kotlin-junit", "name": "FooTest.bar"}]
        got, s0 = blobs(dotted)
        check("r3 a1 綁名 FooTest.bar(類別.方法)→ 找得到 FooTest.kt(不是「?」)、鍵仍是原測試名",
              got == [["kotlin-junit", "FooTest.bar", oid("app/src/test/java/FooTest.kt")]], str(got))
        commit({"app/src/test/java/FooTest.kt": foo.replace("@@X@@", "    // 補強\n")})
        _g, s1 = blobs(dotted)
        check("r3 a1 改 FooTest.kt 的測試內容 → 雜湊變", s1 != s0 and "?" not in s1, f"{s0} {s1}")
        # r4 k1:方法只定義在不含類別名的檔(QuxTest 不在任何測試檔)→ 照取最後一段找得到 Other.kt;取第一段會找不到(上面 FooTest.kt 兩段都含,分不出)
        lone = [{"plat": "kotlin-junit", "name": "QuxTest.zap"}]
        got_l, l0 = blobs(lone)
        check("r4 k1 綁名 QuxTest.zap、zap 只在 Other.kt、QuxTest 不在任何測試檔 → 找得到 Other.kt(取最後一段)",
              got_l == [["kotlin-junit", "QuxTest.zap", oid("app/src/test/java/Other.kt")]], str(got_l))
        commit({"app/src/test/java/Other.kt": "package x\n\nclass Other {\n    @Test fun zap() { check(1 == 1) }\n}\n"})
        _g, l1 = blobs(lone)
        check("r4 k1 改 Other.kt 的測試內容 → QuxTest.zap 的雜湊變", l1 != l0 and "?" not in l1, f"{l0} {l1}")
        both =[{"plat": "kotlin-junit", "name": "FooTest.bar"}, {"plat": "kotlin-junit", "name": "bar"}]
        got_b, _s = blobs(both)
        check("r3 a1 同時綁 FooTest.bar 與 bar → 兩筆各自以原名為鍵、所在檔相同",
              [x[:2] for x in got_b] == [["kotlin-junit", "FooTest.bar"], ["kotlin-junit", "bar"]] and got_b[0][2] == got_b[1][2] != "?", str(got_b))
        sentence = [{"plat": "kotlin-junit", "name": "parses 1.5 values"}]
        got_s, t0 = blobs(sentence)
        check("r3 a1 反引號句子名含點(parses 1.5 values)→ 照既有慣例整串找、找得到 ParseTest.kt",
              got_s == [["kotlin-junit", "parses 1.5 values", oid("app/src/test/java/ParseTest.kt")]], str(got_s))
        commit({"app/src/test/java/Tail.kt": "package x\n\n// 5 values 補一句\n"})
        _g, t1 = blobs(sentence)
        check("r3 a1 句子名不取最後一段:只含尾段「5 values」的測試檔改了 → 雜湊不變", t1 == t0, f"{t0} {t1}")
        al = [{"plat": "kotlin-junit", "name": "alphaCase"}]
        commit({"app/src/test/java/VmTest.kt": "package x\n\nclass VmTest {\n    @Test fun alphaCase() {}\n}\n"})
        got_a, a0 = blobs(al)
        commit({"feature/src/test/resources/cases.md": "- FooTest.bar\n- parses 1.5 values\n- alphaCase 改了\n"})
        _g, a1 = blobs(al)
        check("r3 c2 測試路徑裡含測試名、但副檔名不屬於該平台(cases.md)→ 改它雜湊不變",
              a1 == a0 and got_a == [["kotlin-junit", "alphaCase", oid("app/src/test/java/VmTest.kt")]], f"{a0} {a1} {got_a}")
    finally:
        _ck_cleanup(root)


def t_choice_scan_batch_no_ignore():
    """[代碼審 code-改動選擇點 r3 c1 b1] 整批掃描(ast-grep scan 掃目錄)不套忽略規則,跟逐檔點名看到同一批檔。輸入照正確性席:暫存目錄落在一個
    .gitignore 寫 `*.kt` 的 git repo 底下,兩支檔各一個比較運算。預期:兩支各 1 個命中(修前整批 0/0、靜默當成沒有選擇點)。
    翻紅釘:整批不帶 --no-ignore → 0/0 紅。另一半:假 ast-grep 收到的整批參數要帶齊六種 --no-ignore(本機沒有真 ast-grep 時只跑這半)。"""
    import tempfile as _tf
    m, _tables = _choice_tables_ip()
    small = _choice_wrap("        if (a > b) go()\n")
    hits = [_choice_hit(small, "C-1", "a > b", mv={"A": "a", "B": "b"})]
    fake = _choice_fake_sg({small: hits})
    log = fake / "argv.log"
    _ktpack_edit(fake / "ast-grep", "p = pathlib.Path(sys.argv[-1])\n",
                 f"pathlib.Path({str(log)!r}).open('a').write(json.dumps(sys.argv[1:]) + '\\n')\np = pathlib.Path(sys.argv[-1])\n")
    rr = Path(_tf.mkdtemp(prefix="gctl-cknoig-"))
    try:
        (scan, _v, bad), _o = _ckp_inproc(rr, fake, lambda mm: mm._choice_scan(rr, {"a/A.kt": small, "b/B.kt": small}, 60))
        argvs = [__import__("json").loads(ln) for ln in log.read_text(encoding="utf-8").splitlines()] if log.is_file() else []
        batch = [a for a in argvs if a and a[-1] == "src"]
        kinds = sorted(a[i + 1] for a in batch[:1] for i in range(len(a) - 1) if a[i] == "--no-ignore")
        check("r3 c1 整批那次帶齊六種 --no-ignore(hidden、dot、exclude、global、parent、vcs,一個旗標一次)",
              len(batch) == 1 and kinds == ["dot", "exclude", "global", "hidden", "parent", "vcs"] and not bad
              and all(len(scan[k]["choice"]) == 1 for k in ("a/A.kt", "b/B.kt")), f"{batch} {bad}")
    finally:
        _ck_cleanup(rr, fake)
    sg = _ktpack_sg()
    if not sg:
        print("  (本機沒有 ast-grep,只跑了假 ast-grep 那半)")
        return
    g = Path(_tf.mkdtemp(prefix="gctl-cknoig-repo-"))
    rr = Path(_tf.mkdtemp(prefix="gctl-cknoig-"))
    saved = _tf.tempdir
    try:
        subprocess.run(["git", "init", "-q"], cwd=g, capture_output=True)
        (g / ".gitignore").write_text("*.kt\n", encoding="utf-8")
        (g / "tmp").mkdir()
        _tf.tempdir = str(g / "tmp")
        scan, _v, bad = m._choice_scan(rr, {"a/A.kt": small, "b/B.kt": small}, 60)
        _tf.tempdir = saved
        got = {k: len(v["choice"]) for k, v in scan.items()}
        check("r3 c1 b1 真 ast-grep:暫存目錄在 .gitignore 寫 *.kt 的 repo 底下 → 整批照樣掃到兩支(各 1 個命中,不是 0/0)",
              got == {"a/A.kt": 1, "b/B.kt": 1} and not bad, f"{got} {bad}")
    finally:
        _tf.tempdir = saved
        _ck_cleanup(g, rr)


def t_choice_scan_batch_share():
    """[代碼審 code-改動選擇點 r3 k2] 整批最多用掃描時限的 _CHOICE_BATCH_SHARE 那一份,剩下的留給退回的逐檔。輸入照合約席:假 ast-grep 整批
    (最後一個參數是 src)睡過時限、逐檔立刻回;_choice_scan(5 支檔, 8 秒)。預期:5 支都掃到、沒有「超過時限」。
    翻紅釘:_CHOICE_BATCH_SHARE 改成 1.0 → 整批吃光 8 秒、5 支全記超過時限,紅。"""
    import tempfile as _tf
    srcs = {f"app/src/main/java/x/S{i}.kt": _choice_wrap(f"        if (a{i} > b) go()\n") for i in range(5)}
    fake = _choice_fake_sg({s: [] for s in srcs.values()})
    _ktpack_edit(fake / "ast-grep", "p = pathlib.Path(sys.argv[-1])\n",
                 "if sys.argv[-1] == 'src':\n    import time; time.sleep(60)\np = pathlib.Path(sys.argv[-1])\n")
    rr = Path(_tf.mkdtemp(prefix="gctl-ckshare-"))
    try:
        (scan, _v, bad), _o = _ckp_inproc(rr, fake, lambda mm: mm._choice_scan(rr, srcs, 8))
        check("r3 k2 整批卡住、逐檔立刻回 → 5 支都掃到(整批只用一半時限)", sorted(scan) == sorted(srcs) and not bad, f"{sorted(scan)} {bad}")
    finally:
        _ck_cleanup(rr, fake)


def t_choice_scan_mem_cap():
    """ast-grep 掃描吃記憶體要有上限:它把一支檔的全部命中先在記憶體裡組好才寫出去、每個命中各帶一份節點原文,幾千行的長鏈(`a > b ||` 一路串下去)
    輸出是行數的平方(實測 Kotlin 4000 行 0.7GB、8000 行 2.8GB;C# 兩萬行沒收尾的三引號被剖成一長串比較、8GB),寫檔上限要等它開始寫才擋得到。
    _choice_sg_run 等它結束的期間看常駐記憶體,超過 _CHOICE_SG_RSS_MAX 就收掉、那支檔照既有的「沒檢查到」報。
    判準:①一支會一直長記憶體的假 ast-grep(每 0.15 秒多佔 8MB、佔到 320MB 後再睡 40 秒)加一支正常檔 → 會長的那支記成算不出來且原因講記憶體、
    正常那支照列、在時限(20 秒)用完前就回來、假 ast-grep 佔到的量遠低於它自己會停的 320MB、沒有留下活著的程序;②只佔 32MB 就正常結束的 → 照常算得出來
    (上限不動到正常結果);③真 ast-grep 掃 3000 行的 Kotlin 長鏈(沒修時約佔 0.4GB、回 -25)、上限調成 48MB → 原因講記憶體;
    ④讀常駐記憶體那支對自己回得出合理的數、對已經結束的程序回 None;⑤預設上限至少是輸出讀取上限的四倍(實測常駐約是輸出的 2.5 倍,正常檔碰不到)。
    翻紅釘:拿掉超過上限的判斷 → ①③紅(等到時限、原因是超過時限或 -25);超過了不收 → ①紅;收了不丟 → ①③紅(原因變成 rc -9);
    讀常駐記憶體固定回 None 或單位少乘 1024 → ①③④紅。"""
    import os as _os
    import tempfile as _tf
    import time as _t
    m = _load_lumos_inproc()
    has = hasattr(m, "_CHOICE_SG_RSS_MAX") and hasattr(m, "_choice_sg_rss")
    check("有記憶體上限與讀常駐記憶體的函式(_CHOICE_SG_RSS_MAX、_choice_sg_rss)", has, "")
    good = _choice_wrap("        if (count > limit) save(count)\n")
    good_hits = [_choice_hit(good, "C-1", "count > limit", mv={"A": "count", "B": "limit"})]
    hog = _choice_wrap("        if (x > 1) go() // HOG_BIG\n")
    mild = _choice_wrap("        if (y > 2) go() // HOG_SMALL\n")
    mild_hits = [_choice_hit(mild, "C-1", "y > 2", mv={"A": "y", "B": "2"})]
    logs = Path(_tf.mkdtemp(prefix="gctl-ckmem-log-"))
    fake = _choice_fake_sg({good: good_hits, hog: [], mild: mild_hits})
    _ktpack_edit(fake / "ast-grep", "for f in ([p] if p.is_file() else sorted(p.glob('*.kt'))):\n",
                 "import os, time\n"
                 "seen = ''.join(f.read_text() for f in ([p] if p.is_file() else sorted(p.glob('*.kt'))))\n"
                 "steps = 40 if 'HOG_BIG' in seen else 4 if 'HOG_SMALL' in seen else 0\n"
                 f"log = pathlib.Path({str(logs)!r}) / f'hog-{{os.getpid()}}.log'\n"
                 "hold = []\n"
                 "for i in range(steps):\n"
                 "    hold.append(b'x' * (8 * 1024 * 1024))\n"
                 "    with open(log, 'a') as fh:\n        fh.write(f'{(i + 1) * 8}\\n')\n"
                 "    time.sleep(0.15)\n"
                 "if steps == 40:\n    time.sleep(40)\n"
                 "for f in ([p] if p.is_file() else sorted(p.glob('*.kt'))):\n")
    rr = Path(_tf.mkdtemp(prefix="gctl-ckmem-"))
    patch = {"_CHOICE_SG_RSS_MAX": 96 * 1024 * 1024} if has else {}

    def used():
        """假 ast-grep 各次佔到的量(MB)與還活著的程序編號。"""
        top, alive = 0, []
        for f in sorted(logs.glob("hog-*.log")):
            top = max([top] + [int(x) for x in f.read_text().split()])
            try:
                _os.kill(int(f.stem.split("-")[1]), 0)
                alive.append(f.stem)
            except (ProcessLookupError, PermissionError, ValueError):
                pass
        return top, alive
    try:
        t0 = _t.monotonic()
        (scan, _v, bad), _o = _ckp_inproc(rr, fake, lambda mm: mm._choice_scan(rr, {"Good.kt": good, "Hog.kt": hog}, 20), **patch)
        secs = _t.monotonic() - t0
        top, alive = used()
        check("① 會一直長記憶體的那支 → 算不出來、原因講記憶體", sorted(bad) == ["Hog.kt"] and "記憶體" in bad.get("Hog.kt", ""), f"bad={bad}")
        check("① 正常那支照列(整批被收掉後退回逐檔)", len(scan.get("Good.kt", {}).get("choice", [])) == 1, f"{scan}"[:300])
        # wall-ok 逾時 正常3 壞了20:沒看記憶體的話會等到 20 秒的時限
        check(f"① 時限 20 秒用完前就回來({secs:.1f} 秒 < 13)", secs < 13, f"{secs:.1f}")
        check(f"① 假 ast-grep 佔到 {top}MB 就被收掉(上限 96MB;它自己要到 320MB 才停)、沒有留下活著的程序", 0 < top <= 240 and not alive, f"top={top} alive={alive}")
        for f in logs.glob("hog-*.log"):
            f.unlink()
        (scan, _v, bad), _o = _ckp_inproc(rr, fake, lambda mm: mm._choice_scan(rr, {"Mild.kt": mild}, 20), **patch)
        check("② 只佔 32MB 就正常結束的(上限 96MB)→ 照常算得出來、命中照列", not bad and len(scan.get("Mild.kt", {}).get("choice", [])) == 1 and used()[0] == 32,
              f"bad={bad} {scan} top={used()[0]}"[:300])
    finally:
        _ck_cleanup(rr, fake, logs)
    if has:
        mine = m._choice_sg_rss(_os.getpid())
        done = subprocess.Popen([sys.executable, "-c", "pass"])
        done.wait()
        check("④ 讀常駐記憶體:自己這支程序回得出合理的數(1MB 到 64GB 之間)、已經結束的程序回 None",
              mine is not None and 1024 * 1024 < mine < 64 * 1024 ** 3 and m._choice_sg_rss(done.pid) is None, f"mine={mine}")
        check("⑤ 預設上限至少是輸出讀取上限的四倍、不超過 2GB", 4 * m._LINT_SARIF_MAX_BYTES <= m._CHOICE_SG_RSS_MAX <= 2 * 1024 ** 3, str(m._CHOICE_SG_RSS_MAX))
    if not _ktpack_sg():
        print("  (本機沒有 ast-grep,只跑了假 ast-grep 那半)")
        return
    chain = _choice_wrap("        val z =\n" + "".join(f"            a + {i} > b ||\n" for i in range(3000)) + "            false\n")
    rr = Path(_tf.mkdtemp(prefix="gctl-ckmem-real-"))
    saved = {k: getattr(m, k) for k in ("_CHOICE_SG_RSS_MAX", "_CHOICE_SG_RSS_POLL") if hasattr(m, k)}
    try:
        for k, v in (("_CHOICE_SG_RSS_MAX", 48 * 1024 * 1024), ("_CHOICE_SG_RSS_POLL", 0.05)):
            if k in saved:
                setattr(m, k, v)
        t0 = _t.monotonic()
        scan, _v, bad = m._choice_scan(rr, {"Chain.kt": chain, "Good.kt": good}, 120)
        secs = _t.monotonic() - t0
        check(f"③ 真 ast-grep:3000 行長鏈、上限 48MB → 那支算不出來且原因講記憶體、60 秒內({secs:.1f} 秒)",
              # wall-ok 逾時 正常5 壞了120:沒看記憶體的話會等到 120 秒的時限;講得出記憶體才是主判準
              sorted(bad) == ["Chain.kt"] and "記憶體" in bad.get("Chain.kt", "") and secs < 60, f"bad={bad} {secs:.1f}")
        check("③ 真 ast-grep:同一批的正常檔照列", len(scan.get("Good.kt", {}).get("choice", [])) >= 1, f"{scan.get('Good.kt')}"[:200])
    finally:
        for k, v in saved.items():
            setattr(m, k, v)
        _ck_cleanup(rr)


def t_choice_kill_partial_unverified_rc():
    """[代碼審 code-改動選擇點 r3 k1] choice-kill 有一支檔算不出選擇點、其他檔正常(壞法全部殺掉)→ rc 2、stderr 說那支這次不跑(計劃〈範圍〉2 rc)。
    輸入照合約席:Vm.kt 的壞法被殺掉,另一支 Bad.kt 假 ast-grep 回 2。翻紅釘:rc 運算式拿掉 `or res.get("unverified")` → rc 0,紅。"""
    root = fake = None
    other = "app/src/main/java/x/Bad.kt"
    try:
        root, fake = _ck_repo(1, {"alphaCase": {"kill": [1]}, "bravoCase": {"kill": [1]}}, extra={other: _choice_wrap("        go()\n")})
        _ck_cleanup(fake)
        src, hits = _ck_hits(1)
        bad_src = _choice_wrap("        if (x > 1) go()\n")
        (root / other).write_text(bad_src, encoding="utf-8")
        for a in (("add", "-A"), ("commit", "-qm", "bad")):
            subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t.t", *a], cwd=root, capture_output=True)
        fake = _choice_fake_sg({src: hits}, bad=[bad_src])
        r = _ck_run(root, fake)
        ev = (_ck_gov(root, kind="choice-kill") or [{}])[0]
        check("r3 k1 ★前置★ 好的那支照跑、壞法被殺掉", ev.get("verdict") == "killed", f"{ev}\n{r.stdout[-400:]}\n{r.stderr[-400:]}")
        check("r3 k1 一支檔算不出選擇點 → rc 2、stderr 說那支這次不跑", r.returncode == 2 and f"{other} 算不出選擇點" in r.stderr and "這次不跑" in r.stderr,
              f"rc={r.returncode}\n{r.stderr[-400:]}")
    finally:
        _ck_cleanup(*(p for p in (root, fake) if p))


def t_choice_kill_waive_hint_shell_quote():
    """[代碼審 code-改動選擇點 r4 s1] 〈待看〉(choice-points、choice-kill 收尾、推送閘共用)對不唯一的行印給人照貼的 lint-waive 指令:檔名含 `$(touch PWNED)` 與空白時,整個
    choice:<檔>:<行> 參數要加 shell 引號(_sh_quote,同 situation-rule 那處)。預期:那行指令用 shlex.split 解回來,第二個參數等於
    choice:<原檔名>:<行>、沒有被切開或展開;一般檔名照樣貼得上。翻紅釘:拿掉 _sh_quote → 解回來被空白切開,紅。"""
    import shlex
    m = _load_lumos_inproc()
    for f in ("app/src/main/Foo$(touch PWNED) x.kt", "app/src/main/java/x/Vm.kt", "app/src/main/java/x/It's.kt"):
        x = {"file": f, "line": 12, "fp": "f" * 16, "status": "not_unique"}
        v = {"lines": [x], "guard": None, "live": False, "idx": {}, "aux": {}, "waived": set()}
        ln = next((y for y in m._choice_watch_lines(m._choice_watch(v)) if "要放行:" in y), "")
        cmd = ln.partition("要放行:")[2]
        try:
            argv = shlex.split(cmd)
        except ValueError as e:
            argv = [f"解不開:{e}"]
        check(f"r4 s1 檔名 {f!r}:照貼的 lint-waive 指令解回來第二個參數是 choice:<原檔名>:12",
              argv[:3] == ["lumos", "lint-waive", f"choice:{f}:12"] and argv[3:5] == ["--note", "不適用:<理由>"], f"{cmd}\n{argv}")


# ── 選擇點變異加速(Projects/選擇點變異加速_計劃):合併快篩 ──
# 判準來源:計劃〈預期值表〉S1–S15、S19–S21 各列(輸入照抄、預期照抄;S16–S18 是 manual)。假 Gradle(_CKM_GRADLE)放在假 ast-grep 那個
# PATH 目錄,照 --tests 收測試名、照 Vm.kt 現在套的壞法與 tests/beh.json 決定每支紅綠,並照 Gradle 預設位置寫 JUnit 結果檔;
# 一次帶兩支以上 --tests 就是合併呼叫,beh.json 的 __merge__ 照「狀態」(base 或壞法編號)指定合併呼叫的怪樣子(逾時、rc 1、不寫結果檔…)。
_CKM_GRADLE = r'''import json, os, re, sys, time
args = sys.argv[1:]
names, i = [], 0
while i < len(args):
    a = args[i]
    if a == "--tests" and i + 1 < len(args):
        names.append(args[i + 1].lstrip("*"))
        i += 2
        continue
    if a.startswith("--tests="):
        names.append(a[len("--tests="):].lstrip("*"))
    i += 1
top = os.getcwd()
while not os.path.exists(os.path.join(top, "tests", "beh.json")):
    top = os.path.dirname(top)
src = open(os.path.join(top, "app/src/main/java/x/Vm.kt"), encoding="utf-8").read()
beh = json.load(open(os.path.join(top, "tests", "beh.json"), encoding="utf-8"))
muts = [int(x) for x in re.findall(r"a(\d+) (?:!==|==|!=) b\1", src)]   # 壞法:=== 換成 !==(型錄 C-7);合批編譯那幾案的改版型錄另有 == 與 !=
mut = muts[0] if muts else None
merged = len(names) > 1
state = "base" if mut is None else str(mut)
log = os.environ.get("CK_RUNLOG")


def note(tag):
    if log:
        with open(log, "a", encoding="utf-8") as fh:
            fh.write(",".join(names) + "\t" + state + "\t" + tag + "\n")


# 編譯任務(選擇點存活回指第二段:合批編譯檢查 :app:compileDebugUnitTestKotlin):讀樹上套了哪些壞法,照 CK_COMPILE 指的 JSON(沒有就 beh.json 的 __compile__)
# 印 Kotlin 形狀的編譯錯誤 `e: file:///<絕對路徑>:<行>:<欄> <訊息>`:bad 列的字樣出現在哪一行就報那一行;base_red 原樹本身紅;stray 有壞法時報沒有壞法的 Other.kt 第 1 行;
# batch_only 同時套了兩個以上壞法才報 batch_only 列的壞法編號那一行(單獨編是綠的);trunc 錯誤前後各印 300KB 雜訊、錯誤後再印 2100 行對不回的 e: 行
# (輸出被截斷而且中段的 e: 行多過留存上限);mark 有壞法時寫標記檔後睡著等訊號;
# sleep 每次編譯睡幾秒(編譯預算那案)。記一筆 compile 紀錄:第四欄是這次樹上 k<i> 的運算子(i:op 逗號串,沒有壞法是空的)。
if any(re.fullmatch(r":?(?:[\w.-]+:)*compile[A-Z]\w*UnitTestKotlin", a) for a in args):
    cc = beh.get("__compile__") or {}
    if os.environ.get("CK_COMPILE") and os.path.isfile(os.environ["CK_COMPILE"]):
        cc = json.load(open(os.environ["CK_COMPILE"], encoding="utf-8"))
    vm = os.path.join(top, "app/src/main/java/x/Vm.kt")
    ops = ",".join(f"{i}:{o}" for i, o in re.findall(r"a(\d+) (\S+) b\1", src) if o != "===")
    if log:
        with open(log, "a", encoding="utf-8") as fh:
            fh.write("\t" + state + "\tcompile\t" + ops + "\n")
    if muts and cc.get("mark") and os.environ.get("CK_MARK"):
        open(os.environ["CK_MARK"], "w").close()
        time.sleep(60)
    time.sleep(cc.get("sleep", 0))
    errs = []
    if cc.get("base_red"):
        errs.append(f"e: file://{vm}:1:1 Unresolved reference: 環境壞了")
    lines = src.split("\n")
    for no, line in enumerate(lines, 1):
        for pat in cc.get("bad", []):
            if pat in line:
                errs.append(f"e: file://{vm}:{no}:{line.index(pat) + 1} Unresolved reference: {pat}")
    if cc.get("stray") and muts:   # 錯誤落在沒有壞法的檔(第三段:同一支檔的錯誤一律當嫌疑)
        errs.append(f"e: file://{os.path.join(top, 'app/src/main/java/x/Other.kt')}:1:1 Unresolved reference: 跟壞法無關")
    if len(muts) >= 2:
        for k in cc.get("batch_only", []):
            no = next((j for j, ln in enumerate(lines, 1) if re.search(r"a%d (?:!==|==|!=) b%d" % (k, k), ln)), None)
            if no:
                errs.append(f"e: file://{vm}:{no}:9 Type mismatch: 只在合批時")
    if cc.get("trunc") and errs:
        print("w: 雜訊 " + "x" * 200 + "\n" * 1, end="")
        print(("w: 雜訊 " + "x" * 200 + "\n") * 1500, end="")
    for e in errs:
        print(e)
    if cc.get("trunc") and errs:   # 第三段(議題第 13 條):截斷時中段的 e: 行另外留下;這一案讓中段的 e: 行多過留存上限(真的有錯誤看不到)
        print("e: file:///elsewhere/Noise.kt:1:1 雜訊\n" * 2100, end="")
        print(("w: 雜訊 " + "x" * 200 + "\n") * 1500, end="")
    sys.exit(1 if errs else 0)


note("start")
# 感染觀測(Projects/選擇點存活分得開的輸入_計劃):樹上套了觀測式時,照 beh.json 的 __infect__ {測試名: {壞法編號: R|D}} 模擬 JVM 跑到觀測式——
# 這次帶的每支測試、每個觀測式(編號 iN、node_old 裡的 a<k>)有列就寫「R iN」(D 再寫「D iN」),同一次呼叫每個鍵只寫一次(putIfAbsent);
# 觀測檔路徑照觀測式裡的 Kotlin 字串字面值解回來。__infect_log__ 為真時把這次看到的編號與測試名記進 CK_RUNLOG(歸因那案)。
_inf = re.findall(r'java\.io\.File\(("(?:[^"\\]|\\.)*")\)\.appendText\(s\) \}; __lumosW\("lumos\.infect\.R (i\d+)".*?val __lumosO = try \{ \((.*?)\) \} catch', src)
if _inf:
    _seen = set()
    for _lit, _iid, _old in _inf:
        _k = (re.findall(r"a(\d+)", _old) or ["?"])[0]
        _path = json.loads(_lit.replace("\\$", "$"))
        for _n in names:
            _how = ((beh.get("__infect__") or {}).get(_n) or {}).get(_k)
            for _tag in (("R", "D") if _how == "D" else ("R",) if _how == "R" else ()):
                if (_tag, _iid) not in _seen:
                    _seen.add((_tag, _iid))
                    with open(_path, "a", encoding="utf-8") as _fh:
                        _fh.write(f"{_tag} {_iid}\n")
    if log and beh.get("__infect_log__"):
        with open(log, "a", encoding="utf-8") as fh:
            fh.write(",".join(names) + "\tinfect\t" + ",".join(f"{i}:{(re.findall(r'a(\d+)', o) or ['?'])[0]}" for _l, i, o in _inf) + "\n")
has_init = "--init-script" in args
if has_init:
    note("init")   # 帶事件初始化腳本的那幾次(選擇點變異加速第四段:逐支不帶、合併帶)
if merged and has_init:   # 第四段 __events__:照順序印 Gradle 測試事件行,先 flush(逾時被 SIGKILL 收掉時緩衝會丟)
    for ev_name, ev in (beh.get("__events__") or {}).get(state, []):
        print(f"x.VmTest > {ev_name} {ev}", flush=True)
    if beh.get("__init_reject__"):   # 第四段:Gradle 拒收初始化腳本 → rc 1、不寫結果檔
        print("FAILURE: Build failed with an exception (init script)", flush=True)
        note("end")
        sys.exit(1)
if mut is None and len(names) == 1:
    time.sleep(beh.get("__base_sleep__", 0) + (beh.get("__base_sleep_by__") or {}).get(names[0], 0))   # 單支基準的耗時(量基準時限那幾案)
if merged:
    time.sleep((beh.get("__msleep__") or {}).get(state, 0))   # 合併呼叫的耗時(快篩逾時上限那幾案)
mode = ((beh.get("__merge_by__") or {}).get(",".join(names)) or beh.get("__merge__") or {}).get(state) if merged else None   # __merge_by__:照這次帶的測試名指定(兩平台那案)
mark = beh.get("__mark__") or {}
if os.environ.get("CK_MARK") and mark.get("names") == ",".join(names) and mark.get("state") == state and (not mark.get("infect") or _inf):   # infect:只在套了觀測式的那次
    open(os.environ["CK_MARK"], "w").close()
    time.sleep(mark.get("sleep", 2))
rdir = os.path.join(os.getcwd(), "app", "build", "test-results", "testDebugUnitTest")


def write(body):
    os.makedirs(rdir, exist_ok=True)
    with open(os.path.join(rdir, "TEST-x.VmTest.xml"), "w", encoding="utf-8") as fh:
        fh.write(body)


def done(rc):
    note("end")
    sys.exit(rc)


if mode == "hang" or (not merged and mut is not None and mut in beh.get(names[0], {}).get("hang", [])):
    time.sleep(60)
if mode == "compile" or (mut is not None and any(mut in beh.get(n, {}).get("compile", []) for n in names)):
    print("e: file:///w/app/src/main/java/x/Vm.kt:5:20 Unresolved reference: !==")
    done(1)
if mode == "noxml":
    done(0)
if mode == "zero":
    write('<testsuite name="x.VmTest" tests="0"/>')
    done(0)
if mode == "big":   # 每支都寫進去、都通過,只有大小超過上限:測到的是大小檢查
    write('<testsuite name="x.VmTest" tests="%d">%s<system-out>%s</system-out></testsuite>'
          % (len(names), "".join('<testcase name="%s" classname="x.VmTest"/>' % n for n in names), "x" * (9 * 1048576)))
    done(0)
fails = [n for n in names if (mut is None and beh.get(n, {}).get("base_red")) or (mut is not None and mut in beh.get(n, {}).get("kill", []))]
if mode == "fail":
    fails = fails or names[:1]
mf = (beh.get("__mfail__") or {}).get(state) if merged else None   # 合併呼叫裡哪幾支紅(跟單支不同的那幾案;不在這次名字裡的另寫一筆失敗案例)
if mf is not None:
    fails = list(mf)
mfb = ((beh.get("__mfail_by__") or {}).get(",".join(names)) or {}).get(state) if merged else None   # 第五段:照這次帶的測試名(逗號接)與狀態指定哪幾支紅(移出重跑那幾案)
if mfb is not None:
    fails = list(mfb)
shown =[n + ("X" if mode == "misname" and k == 0 else "") for k, n in enumerate(names)]
cases = "".join('<testcase name="%s" classname="x.VmTest">%s</testcase>'
                % (s, '<failure message="boom" type="java.lang.AssertionError">boom</failure>' if n in fails else "")
                for n, s in zip(names + [f for f in fails if f not in names], shown + [f for f in fails if f not in names]))
write('<?xml version="1.0" encoding="UTF-8"?><testsuite name="x.VmTest" tests="%d" failures="%d" errors="0" skipped="0">%s</testsuite>'
      % (len(names) + len([f for f in fails if f not in names]), len(fails), cases))
for n in names:
    print(n + (" FAILED" if n in fails else " PASSED"))
done(1 if fails or mode == "rc1" else 0)
'''
import re as _ckm_re
import time as _ckm_time

_CKM_CMD = "gradlew :app:testDebugUnitTest --tests '*{method}'"
_CKM_TESTS = ("alphaCase", "bravoCase", "charlieCase")


def _ckm_repo(n, beh, tests=_CKM_TESTS, run_cmd=_CKM_CMD, config=None):
    """合併快篩用的臨時 repo:_ck_repo 加上每支測試一條條款、alpha/bravo 以外的測試放 MoreTest.kt、run_cmd 是 Gradle 單元測試任務,
    假 Gradle 放進 PATH 目錄 → (root, PATH 目錄)。"""
    clauses = "".join(f"- [S{i}] 當使用者給第 {i} 種輸入,系統 應 顯示第 {i} 種結果 [test:{t}]\n" for i, t in enumerate(tests, 1))
    more = [t for t in tests if t not in ("alphaCase", "bravoCase")]
    extra = {"app/src/test/java/x/MoreTest.kt": "package x\n\nimport org.junit.Test\n\nclass MoreTest {\n"
             + "".join(f"    @Test fun {t}() {{}}\n" for t in more) + "}\n"} if more else {}
    root, fake = _ck_repo(n, beh, config=config or {"test_profile": "kotlin-junit", "test": {"run_cmd": run_cmd}}, clauses=clauses, extra=extra)
    (Path(fake) / "gradlew").write_text(f"#!{sys.executable}\n" + _CKM_GRADLE, encoding="utf-8")
    (Path(fake) / "gradlew").chmod(0o755)
    return root, fake


def _ckm_run_many(jobs):
    """幾次 choice-kill 同時跑(各自的臨時 repo,互不相干;省牆上時間,單支測試別超過 180 秒)。jobs:[(root, fake, args, log, floor, env)…]
    → 依序的 SimpleNamespace(returncode, stdout, stderr)。"""
    import types
    procs = []
    for root, fake, args, log, floor, env in jobs:
        procs.append(subprocess.Popen([sys.executable, GRAPHCTL, "--vault", str(Path(root) / _KSP_V), "choice-kill", "--diff", "main..HEAD", *args], cwd=root,
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=_ck_env(fake, log, floor, **env), stdin=subprocess.DEVNULL))
    out = []
    for p in procs:
        o, e = p.communicate(timeout=300)
        out.append(types.SimpleNamespace(returncode=p.returncode, stdout=o, stderr=e))
    return out


def _ckm_calls(log):
    """假 Gradle 的執行紀錄 → [(測試名逗號串, 狀態)](只取開始那筆;狀態是 base 或壞法編號)。"""
    return [(x[0], x[1]) for x in _ck_log(log) if len(x) > 2 and x[2] == "start"]


def _ckm_phase(calls):
    """壞法階段:{壞法編號: [依序每次呼叫的測試名逗號串]}(開頭量基準那幾次不算)。"""
    out = {}
    for names, st in calls:
        if st != "base":
            out.setdefault(st, []).append(names)
    return out


def _ckm_inproc(root, fake, fn, log=None, **env):
    """在行程內跑 fn(模組)(cwd 是 root、環境照 _ck_env)→ (回傳值, 標準輸出, 標準錯誤)。"""
    import contextlib
    import io
    m = _load_lumos_inproc()
    o_env, o_cwd = dict(_os_mod.environ), _os_mod.getcwd()
    _os_mod.environ.update(_ck_env(fake, log, **env))
    _os_mod.chdir(root)
    out, err = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            got = fn(m)
    finally:
        _os_mod.chdir(o_cwd)
        _os_mod.environ.clear()
        _os_mod.environ.update(o_env)
    return got, out.getvalue(), err.getvalue()


def _ckm_recipes(groups, tests=_CKM_TESTS, plat=None):
    """壞法編號 → 臨時配方(每支測試一條、group g<編號>);old 給字串時照用(S5 對不到的那案)。"""
    out = []
    for g in groups:
        old = g if isinstance(g, str) else f"        val k{g} = a{g} === b{g}"
        new = old.replace("===", "!==")
        name = "gx" if isinstance(g, str) else f"g{g}"
        out += [{"invariant": f"{name}|{t}", "test": t, "file": _CHOICE_MAIN, "old": old, "new": new, "group": name,
                 **({"platform": plat} if plat else {})} for t in tests]
    return out


def t_choice_kill_merge_cmd():
    """[選擇點變異加速 S1] 合併指令怎麼組、什麼時候不合併。判準來源:計劃預期值表 S1(run_cmd `./gradlew :app:testDebugUnitTest --tests '*{method}'`
    守 cCase、aCase、bCase → 一條指令依序 `--tests '*aCase'`、`'*bCase'`、`'*cCase'`;非 Gradle、不帶模組、`--tests "* {method}"`、組出 40000 位元組
    → 每支各一次)與〈做法〉1 的條件(名稱檢查沒過、平台 flaky 也不合併)。翻紅釘:不排序 → 第一條紅;另起一套引號 → 「每段字面相同」紅;
    拿掉任一條件 → 那一案紅。"""
    import types
    m = _load_lumos_inproc()
    cmd = "./gradlew :app:testDebugUnitTest --tests '*{method}'"
    sh = m._choice_merge_shape(cmd)
    got = m._choice_merge_cmd(cmd, sh, ["cCase", "aCase", "bCase"], "ident") if sh else ""
    check("S1 守 cCase、aCase、bCase → 一條指令依名排序三段 --tests", got == "./gradlew :app:testDebugUnitTest --tests '*aCase' --tests '*bCase' --tests '*cCase'", got)
    names = ["a Case", "b'Case", "cCase"]
    got = m._choice_merge_cmd(cmd, sh, names, "ident") if sh else ""
    pre = "./gradlew :app:testDebugUnitTest --tests "
    segs = [m._run_cmd_expand(cmd, n)[len(pre):] for n in sorted(names)]
    check("S1 每一段的字面跟逐支跑時那一段相同(名字含空白與單引號)", got == pre + " --tests ".join(segs), f"{got}\n{segs}")
    eq = "./gradlew :app:testDebugUnitTest --tests='*{method}'"
    sh2 = m._choice_merge_shape(eq)
    got = m._choice_merge_cmd(eq, sh2, ["bCase", "aCase"], "ident") if sh2 else ""
    check("S1 `--tests=` 形狀:各段用空白接", got == "./gradlew :app:testDebugUnitTest --tests='*aCase' --tests='*bCase'", got)
    py = "{python} -m x && ./gradlew :lib:test --tests '*{method}'"
    sh3 = m._choice_merge_shape(py)
    got = m._choice_merge_cmd(py, sh3, ["aCase", "bCase"], "ident") if sh3 else ""
    check("S1 其餘佔位符照 _run_cmd_expand 代換、`:lib:test` 認得", sh3 is not None and "{python}" not in got and got.endswith("--tests '*aCase' --tests '*bCase'"), got)
    for label, c in (("非 Gradle `{python} tests/run.py {method}`", "{python} tests/run.py {method}"),
                     ("任務不帶模組 `./gradlew testDebugUnitTest`", "./gradlew testDebugUnitTest --tests '*{method}'"),
                     ("引號不成對 `--tests \"* {method}\"`", "./gradlew :app:testDebugUnitTest --tests \"* {method}\""),
                     ("{method} 兩次", "./gradlew :app:testDebugUnitTest --tests '*{method}' --tests '{method}X'"),
                     ("前面不是 --tests", "./gradlew :app:testDebugUnitTest -Pm='*{method}'"),
                     ("兩個 Gradle 段", "./gradlew :app:assemble && ./gradlew :app:testDebugUnitTest --tests '*{method}'"),
                     ("兩個 Gradle 段(測試任務在前)", "./gradlew :app:testDebugUnitTest --tests '*{method}' && ./gradlew :app:lint"),
                     ("引號包著空白(那一段引號不成對)", "./gradlew :app:testDebugUnitTest --tests '*{method} x'"),
                     ("兩個單元測試任務", "./gradlew :app:testDebugUnitTest :lib:test --tests '*{method}'")):
        check(f"S1 {label} → 不合併", m._choice_merge_shape(c) is None, str(m._choice_merge_shape(c)))
    check("S1 `_gradle_unit_test_task`:`:app:testDebugUnitTest`、`a:b:test` 認得;`testDebugUnitTest`、`:app:testDebug`、`:app:..:test` 不認",
          m._gradle_unit_test_task(":app:testDebugUnitTest") == (["app"], "testDebugUnitTest") and m._gradle_unit_test_task("a:b:test") == (["a", "b"], "test")
          and all(m._gradle_unit_test_task(t) is None for t in ("testDebugUnitTest", ":app:testDebug", ":app:..:test", "test", ":test")))
    check("S1 `_gradle_test_module` 照舊(變體任務回 None,擋 Android test 那支靠它)", m._gradle_test_module(":app:testDebugUnitTest") is None
          and m._gradle_test_module(":app:test") == ["app"])
    long_names = [f"n{i:05d}" + "x" * 30 for i in range(1100)]
    big = m._choice_merge_cmd(cmd, sh, long_names, "ident")
    check("S1 組出 40000 位元組以上 → 超過長度上限", len(big.encode()) > 40000 and m._choice_merge_too_long(big)
          and not m._choice_merge_too_long(m._choice_merge_cmd(cmd, sh, long_names[:5], "ident")), str(len(big)))
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    try:
        mg = m._KillMerge(_ckm_time.monotonic() + 1800)
        base = dict(plat="app", gkey=("app", None), module=None, run_cmd=cmd, pentry={"root": str(tmp), "profile": {"name_filter": "ident"}, "profile_name": "kotlin-junit"},
                    coll_cache={}, run_dir=str(tmp), wt=str(tmp), flaky=False, node_dirty=False, baselines={})
        ok = m._kill_merge_ready(mg, types.SimpleNamespace(**base), ["aCase", "bCase"])
        check("S1 ★對照★ 條件都成立 → 合併(結果資料夾在工作樹裡的 app/build/test-results/testDebugUnitTest)",
              ok is not None and str(ok["rdir"]).endswith(_os_mod.path.join("app", "build", "test-results", "testDebugUnitTest")), str(ok))
        for label, kw, methods in (("有一支名稱檢查沒過", {}, ["aCase", "b,Case"]), ("平台標 flaky", {"flaky": True}, ["aCase", "bCase"]),
                                   ("計劃筆記有未提交改動", {"node_dirty": True}, ["aCase", "bCase"]),
                                   ("組出的指令超過長度上限", {}, long_names)):
            got = m._kill_merge_ready(m._KillMerge(_ckm_time.monotonic() + 10 ** 6), types.SimpleNamespace(**dict(base, **kw)), methods)
            check(f"S1 {label} → 那個平台組不合併", got is None, str(got))
    finally:
        _ck_cleanup(tmp)
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    root = fake = None
    try:
        log = tmp / "run.log"
        root, fake = _ckm_repo(2, {}, run_cmd="gradlew testDebugUnitTest --tests '*{method}'")
        r = _ck_run(root, fake, runlog=log)
        calls = _ckm_calls(log)
        check("S1 e2e:任務不帶模組 → 每支各一次 Gradle(沒有合併呼叫)、照判存活", calls and all("," not in n for n, _s in calls)
              and len(_ck_gov(root, kind="choice-kill")) == 2, f"{calls}\n{r.stderr[-400:]}")
    finally:
        _ck_cleanup(root, fake, tmp)


def t_choice_kill_merge_all_survive():
    """[選擇點變異加速 S2] 合併呼叫寫出全部通過的結果檔、rc 0 → 判存活、judged merged、那個壞法只呼叫一次 Gradle。判準來源:計劃預期值表 S2
    (3 支測試、結果檔 3 筆都 passed → 存活、judged merged、該壞法 1 次)。翻紅釘:快篩通過照樣走逐支 → 「只一次」紅;judged 沒帶 → merged 那條紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    root = fake = None
    try:
        log = tmp / "run.log"
        root, fake = _ckm_repo(2, {})
        r = _ck_run(root, fake, runlog=log)
        ph = _ckm_phase(_ckm_calls(log))
        one = "alphaCase,bravoCase,charlieCase"
        check("S2 每個壞法只呼叫一次 Gradle、帶三支", ph == {"1": [one], "2": [one]}, f"{ph}\n{r.stderr[-400:]}")
        evs = _ck_by_file(_ck_gov(root, kind="choice-kill"))
        got = [(evs.get(_ck_fp(i, 2), {}).get("verdict"), evs.get(_ck_fp(i, 2), {}).get("judged")) for i in (1, 2)]
        check("S2 兩個壞法都判存活、judged merged、rc 1", got == [("survived", "merged")] * 2 and r.returncode == 1, f"rc={r.returncode} {got}")
    finally:
        _ck_cleanup(root, fake, tmp)


def t_choice_kill_merge_failure_goes_single():
    """[選擇點變異加速 S3] 合併快篩有失敗(排序 a、b、c,b 與 c 失敗)→ 合併不判殺掉、照逐支流程判:killed by b、judged single;
    〔逐支順序已被 Projects/選擇點變異加速第二段_計劃 S1 取代:先跑合併失敗名單 b、c,b 單支就殺掉 → 合併 1 次後逐支只跑 b;--no-merge 照原順序 a、b〕。
    判準來源:計劃預期值表 S3(第二段計劃改過的那列)。翻紅釘:合併有失敗就判殺掉(歸給第一個失敗的)→ 逐支呼叫不見那條紅;合併有失敗卻記存活 → killed 那條紅;
    不照名單排序 → 合併後逐支 a、b 而紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    roots = []
    try:
        beh = {"bravoCase": {"kill": [1]}, "charlieCase": {"kill": [1]}}
        got, jobs = {}, []
        for label, args in (("merge", ()), ("single", ("--no-merge",))):
            root, fake = _ckm_repo(2, beh)
            roots += [root, fake]
            jobs.append((label, root, fake, args, tmp / f"{label}.log"))
        rs = _ckm_run_many([(rt, fk, a, lg, "3", {}) for _l, rt, fk, a, lg in jobs])
        for (label, rt, _fk, _a, lg), r in zip(jobs, rs):
            got[label] = (_ckm_phase(_ckm_calls(lg)), _ck_by_file(_ck_gov(rt, kind="choice-kill")), r)
        ph, evs, r = got["merge"]
        check("S3 壞法 1:合併 1 次後先跑名單裡的 b、b 殺掉就停(a、c 略過)", ph.get("1") == ["alphaCase,bravoCase,charlieCase", "bravoCase"], f"{ph}\n{r.stderr[-300:]}")
        e1 = evs.get(_ck_fp(1, 2), {})
        check("S3 壞法 1 killed by bravoCase、judged single", e1.get("verdict") == "killed" and e1.get("killing_test") == "kotlin-junit:bravoCase"
              and e1.get("judged") == "single", str(e1))
        ph2, evs2, _r2 = got["single"]
        check("S3 --no-merge 壞法階段照原順序 a、b 兩次逐支", ph2.get("1") == ["alphaCase", "bravoCase"], f"{ph2} {ph}")
        check("S3 兩種跑法判定相同", [(evs[k].get("verdict"), evs[k].get("killing_test")) for k in sorted(evs)]
              == [(evs2[k].get("verdict"), evs2[k].get("killing_test")) for k in sorted(evs2)], f"{evs}\n{evs2}")
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_kill_merge_unclean_goes_single():
    """[選擇點變異加速 S4] 合併快篩沒跑乾淨的七案(逾時/rc 1 無失敗案例/不寫結果檔/零案例結果檔/9 MiB 結果檔/某支對不到/rc 1 輸出編譯錯誤而無結果檔)
    都照逐支流程跑、判定跟 --no-merge 相同;合併不判殺掉、不判編不過(編不過那案的編不過來自逐支第一支)。判準來源:計劃預期值表 S4。
    翻紅釘:任一類被當成通過 → 那個壞法少了逐支呼叫、判定變存活而紅;編不過那案由合併判 → 逐支第一支不見而紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    roots = []
    try:
        beh = {"__merge__": {"1": "hang", "2": "rc1", "3": "noxml", "4": "zero", "5": "big", "6": "misname"},
               "alphaCase": {"compile": [7], "kill": [1, 3, 4, 5]}}   # 結果檔讀不到的四案在逐支第一支就殺掉(少跑幾支);rc 1 與對不到兩案要沒有失敗
        got, jobs = {}, []
        for label, args in (("merge", ()), ("single", ("--no-merge",))):
            root, fake = _ckm_repo(7, beh)
            roots += [root, fake]
            jobs.append((label, root, fake, args, tmp / f"{label}.log"))
        rs = _ckm_run_many([(rt, fk, a, lg, "3", {}) for _l, rt, fk, a, lg in jobs])
        for (label, rt, _fk, _a, lg), r in zip(jobs, rs):
            got[label] = (_ckm_phase(_ckm_calls(lg)), _ck_by_file(_ck_gov(rt, kind="choice-kill")), r)
        ph, evs, r = got["merge"]
        ph2, evs2, _r2 = got["single"]
        cases = ("逾時", "rc 1 無失敗案例", "不寫結果檔", "零案例結果檔", "9 MiB 結果檔", "某支對不到", "rc 1 編譯錯誤無結果檔")
        for i, label in enumerate(cases, 1):
            k = str(i)
            a, b = evs.get(_ck_fp(i, 7), {}), evs2.get(_ck_fp(i, 7), {})
            check(f"S4 {label}:先一次合併、再照逐支(跟 --no-merge 的逐支呼叫相同)",
                  (ph.get(k) or [""])[0] == "alphaCase,bravoCase,charlieCase" and ph.get(k, [])[1:] == ph2.get(k) and ph2.get(k), f"{ph.get(k)} {ph2.get(k)}")
            check(f"S4 {label}:判定與原因跟 --no-merge 相同、judged single",
                  (a.get("verdict"), a.get("killing_test"), str(a.get("reason", "")).split(":")[0]) == (b.get("verdict"), b.get("killing_test"), str(b.get("reason", "")).split(":")[0])
                  and a.get("verdict") and a.get("judged") == "single", f"{a}\n{b}\n{r.stderr[-300:]}")
        e7 = evs.get(_ck_fp(7, 7), {})
        check("S4 編不過那案:no_result「壞法編不過」,來自逐支第一支(alphaCase 跑過)", e7.get("verdict") == "no_result"
              and str(e7.get("reason", "")).startswith("壞法編不過") and ph.get("7", [])[1:] == ["alphaCase"], f"{e7} {ph.get('7')}")
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_kill_merge_weak_skips():
    """[選擇點變異加速 S5] 寫入後修改時間沒錯開 → 不跑合併、逐支流程;old 在檔裡出現 2 次 → 記 drifted、不跑任何 Gradle;快篩通過而還原後
    修改時間沒錯開 → 存活列帶弱證據、判跑不出結果。判準來源:計劃預期值表 S5 三列。翻紅釘:寫入沒錯開照跑合併 → 第一案紅;drifted 那組跑了 Gradle → 第二案紅;
    還原沒錯開不記 _mtime_unsure → 第三案判成存活而紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    root = fake = None
    m = _load_lumos_inproc()
    orig = m._kill_after_write

    def patched(fail_at):
        n = [0]

        def f(path, state):
            n[0] += 1
            return False if n[0] == fail_at else orig(path, state)
        return f
    try:
        log = tmp / "a.log"
        root, fake = _ckm_repo(2, {})
        m._kill_after_write = patched(1)
        try:
            rc, _o, err = _ckm_inproc(root, fake, lambda mm: mm.cmd_choice_kill(mm.Env(Path(root) / _KSP_V), diff="main..HEAD", no_compile_check=True), log=log)
        finally:
            m._kill_after_write = orig
        ph = _ckm_phase(_ckm_calls(log))
        check("S5 套壞法 1 寫入後修改時間沒錯開 → 不跑合併、逐支 a、b、c", ph.get("1") == ["alphaCase", "bravoCase", "charlieCase"], f"{ph}\n{err[-300:]}")
        check("S5 ★對照★ 壞法 2 照跑合併", ph.get("2") == ["alphaCase,bravoCase,charlieCase"], str(ph))
        _ck_cleanup(root, fake)
        log = tmp / "b.log"
        root, fake = _ckm_repo(2, {})
        rows = []
        mg = m._KillMerge(_ckm_time.monotonic() + 600)
        rc, _o, err = _ckm_inproc(root, fake, lambda mm: mm.cmd_guard_kill(
            mm.Env(Path(root) / _KSP_V), "Projects/選擇_計劃", recipes_override=_ckm_recipes(["===", 2]), source="choice-kill",
            stop_group_on=mm._CHOICE_STOP_ON, on_row=rows.append, should_stop=lambda: False, merge=mg), log=log)
        gx = [r["verdict"] for r in rows if r.get("group") == "gx"]
        calls = _ckm_calls(log)
        check("S5 old 在檔裡出現 2 次 → 三條都記 drifted", gx == ["drifted"] * 3, f"{rows}\n{err[-300:]}")
        check("S5 drifted 那組沒跑任何 Gradle(只有基準與壞法 2)", {s for _n, s in calls} <= {"base", "2"} and ("alphaCase,bravoCase,charlieCase", "2") in calls, str(calls))
        _ck_cleanup(root, fake)
        log = tmp / "c.log"
        root, fake = _ckm_repo(2, {})
        m._kill_after_write = patched(2)
        try:
            rc, _o, err = _ckm_inproc(root, fake, lambda mm: mm.cmd_choice_kill(mm.Env(Path(root) / _KSP_V), diff="main..HEAD", no_compile_check=True), log=log)
        finally:
            m._kill_after_write = orig
        ph = _ckm_phase(_ckm_calls(log))
        e1 = _ck_by_file(_ck_gov(root, kind="choice-kill")).get(_ck_fp(1, 2), {})
        check("S5 快篩通過而還原後修改時間沒錯開 → 只跑合併那次、判跑不出結果(弱證據:修改時間沒錯開)", ph.get("1") == ["alphaCase,bravoCase,charlieCase"]
              and e1.get("verdict") == "no_result" and "修改時間沒錯開" in str(e1.get("reason")), f"{ph} {e1}\n{err[-300:]}")
    finally:
        m._kill_after_write = orig
        _ck_cleanup(root, fake, tmp)


def t_choice_kill_merge_baseline():
    """[選擇點變異加速 S6] 合併開著:第一個壞法之前把單支基準在乾淨樹上量齊(各 1 次)、再跑一次合併基準;合併基準有失敗或 rc 不是 0 → 標準錯誤印
    實際原因、這次不合併、逐支流程直接用已量的單支基準。判準來源:計劃預期值表 S6 三案。翻紅釘:基準照舊用到才量 → 「第一個壞法之前」紅;
    合併基準不看就啟用 → 後兩案出現合併呼叫而紅;原因不印 → 那兩條紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    roots = []
    try:
        one = "alphaCase,bravoCase,charlieCase"
        # 「只在一起跑時紅」那案:假 Gradle 的 base: fail 固定讓這次帶的第一支紅、每次合併基準都同一狀態 → 第五段起移出 alpha 重跑 bravo、charlie
        # 又是第一支紅、再移就剩不到 2 支 → 照舊不合併,合併基準多一次(Projects/選擇點變異加速第五段_計劃〈落點〉)
        cases = (("全綠", {}, None, [one]), ("aCase 只在一起跑時紅", {"__merge__": {"base": "fail"}}, "合併基準有失敗", [one, "bravoCase,charlieCase"]),
                 ("rc 1", {"__merge__": {"base": "rc1"}}, "合併基準 rc 不是 0", [one]))
        jobs = []
        for i, (_label, beh, _word, _mb) in enumerate(cases):
            root, fake = _ckm_repo(2, beh)
            roots += [root, fake]
            jobs.append((root, fake, (), tmp / f"{i}.log", "3", {}))
        rs = _ckm_run_many(jobs)
        for (label, _beh, word, mbase), job, r in zip(cases, jobs, rs):
            calls = _ckm_calls(job[3])
            check(f"S6 {label}:三支單支基準各 1 次、在第一個壞法之前,接著合併基準 {mbase}",
                  calls[:3 + len(mbase)] == [(t, "base") for t in _CKM_TESTS] + [(x, "base") for x in mbase]
                  and sum(1 for c in calls if c[1] == "base") == 3 + len(mbase), f"{calls}\n{r.stderr[-300:]}")
            ph = _ckm_phase(calls)
            if word is None:
                check(f"S6 {label} → 啟用合併", ph.get("1") == [one], str(ph))
            else:
                check(f"S6 {label} → 標準錯誤印「{word}」、不合併(壞法階段沒有合併呼叫)", word in r.stderr
                      and all("," not in n for v in ph.values() for n in v) and ph.get("1") == list(_CKM_TESTS), f"{ph}\n{r.stderr[-400:]}")
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_kill_merge_baseline_deadline():
    """[選擇點變異加速 S7] 合併基準上限 = min(max(單支總和 × 2, 下限), 剩下的總時限);量到第 3 支單支基準時收到 SIGINT → 第 4 支基準沒跑、記 interrupted 的 run。
    判準來源:計劃預期值表 S7(300 秒、下限 20、剩 3000 → 600;剩 400 → 400)。翻紅釘:沒取 min → 400 那條紅;基準之間不看停止旗標 → 第 4 支跑了而紅。"""
    import signal as _sig
    m = _load_lumos_inproc()
    check("S7 單支總和 300、下限 20、剩 3000 → 600", m._choice_merge_base_cap(300.0, 20.0, 3000.0) == 600.0)
    check("S7 剩 400 → 400", m._choice_merge_base_cap(300.0, 20.0, 400.0) == 400.0)
    check("S7 總和很小時用下限", m._choice_merge_base_cap(3.0, 20.0, 3000.0) == 20.0)
    if not hasattr(_sig, "SIGINT") or _os_mod.name == "nt":
        raise _SrcOnly("非 POSIX,中斷那段沒驗到")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    root = fake = None
    try:
        log, mark = tmp / "run.log", tmp / "mark"
        tests = _CKM_TESTS + ("deltaCase",)
        root, fake = _ckm_repo(2, {"__mark__": {"names": "charlieCase", "state": "base", "sleep": 2}}, tests=tests)
        p = subprocess.Popen([sys.executable, GRAPHCTL, "--vault", str(Path(root) / _KSP_V), "choice-kill", "--diff", "main..HEAD"], cwd=root,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=_ck_env(fake, log, CK_MARK=str(mark)),
                             stdin=subprocess.DEVNULL, preexec_fn=_ppc_sigint_default)
        t0 = _ckm_time.time()
        while not mark.exists() and p.poll() is None and _ckm_time.time() - t0 < 120:
            _ckm_time.sleep(0.05)
        p.send_signal(_sig.SIGINT)
        _out, err = p.communicate(timeout=120)
        calls = _ckm_calls(log)
        runs = _ck_gov(root, kind="run")
        check("S7 第 3 支基準跑完就停:第 4 支(deltaCase)基準沒跑、沒有壞法呼叫", ("charlieCase", "base") in calls and ("deltaCase", "base") not in calls
              and not _ckm_phase(calls), f"{calls}\n{err[-300:]}")
        check("S7 記 interrupted 的 run、rc 2、沒有判定", len(runs) == 1 and runs[0].get("interrupted") is True and p.returncode == 2
              and not _ck_gov(root, kind="choice-kill"), f"rc={p.returncode} {runs}")
    finally:
        _ck_cleanup(root, fake, tmp)


def t_choice_kill_merge_breaker():
    """[選擇點變異加速 S8] 同一平台組連續 5 個壞法的合併快篩逾時 → 印一行、剩下的壞法不再跑合併、run 的 merge_tripped 是真;中間夾一次「通過」歸零;
    夾「編不過」「有失敗」既不計數也不歸零(數到第 7 個才跳開)。判準來源:計劃預期值表 S8 三案。翻紅釘:門檻差一 → 第一案第 6 個仍合併或第 5 個就停;
    通過不歸零 → 第二案跳開而紅;編不過或有失敗歸零 → 第三案沒跳開而紅;計數 → 第 5 個就跳開而紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    roots = []
    one = "alphaCase,bravoCase,charlieCase"
    try:
        cases = (("連續 5 次逾時", 6, {str(i): "hang" for i in (1, 2, 3, 4, 5, 6)}, {}, 5, True),
                 ("第 3 個通過", 6, {str(i): "hang" for i in (1, 2, 4, 5, 6)}, {}, 6, False),
                 ("第 3 個編不過、第 4 個有失敗", 8, {str(i): "hang" for i in (1, 2, 5, 6, 7, 8)},
                  {"alphaCase": {"compile": [3]}, "bravoCase": {"kill": [4]}}, 7, True))
        jobs = []
        for i, (_label, n, mm, beh, _mn, _tr) in enumerate(cases):
            hangs = [int(k) for k, v in mm.items() if v == "hang"]
            # 逾時的壞法在逐支第一支就殺掉(少跑幾支,省時間;斷路器只看合併那一次)
            root, fake = _ckm_repo(n, dict(beh, __merge__=mm, alphaCase=dict(beh.get("alphaCase", {}), kill=hangs)))
            roots += [root, fake]
            jobs.append((root, fake, (), tmp / f"{i}.log", "2", {}))
        rs = _ckm_run_many(jobs)
        for (label, n, mm, beh, merged_n, tripped), job, r in zip(cases, jobs, rs):
            root = job[0]
            ph = _ckm_phase(_ckm_calls(job[3]))
            had = [i for i in range(1, n + 1) if (ph.get(str(i)) or [""])[0] == one]
            runs = _ck_gov(root, kind="run")
            check(f"S8 {label}:前 {merged_n} 個跑合併、之後不跑", had == list(range(1, merged_n + 1)), f"{had} {ph}\n{r.stderr[-300:]}")
            check(f"S8 {label}:{'印一行、merge_tripped 真' if tripped else '沒跳開、merge_tripped 假'}",
                  (("合併連續 5 次沒跑乾淨" in r.stderr) == tripped) and runs and runs[-1].get("merge_tripped") is tripped, f"{runs}\n{r.stderr[-300:]}")
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_kill_merge_interrupt():
    """[選擇點變異加速 S9] 中斷:合併快篩跑到一半送 SIGTERM → 當場收掉、那個壞法無帳、run interrupted、rc 2;合併基準跑到一半送 SIGHUP → 當場收掉、不合併;
    套完壞法、開快篩前收到 → 還原、不開快篩、無帳;逐支流程中送 SIGINT → 那一支跑完才停;連送兩次 → 強制結束。判準來源:計劃預期值表 S9 五案。
    翻紅釘:第一個訊號的回呼不收合併程序 → 前兩案等到 60 秒逾時而紅;開快篩前不看停止旗標 → 第三案多一次合併呼叫而紅。
    逐支那兩案的合併失敗名單設成 alpha、bravo(__mfail__),先紅順序下逐支仍從 alpha 開始(Projects/選擇點變異加速第二段_計劃 做法 1)。"""
    import signal as _sig
    if not hasattr(_sig, "SIGHUP") or _os_mod.name == "nt":
        raise _SrcOnly("非 POSIX,這段沒驗到")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    roots = []
    one = "alphaCase,bravoCase,charlieCase"

    def go(beh, sig, twice=False):
        log, mark = tmp / "run.log", tmp / "mark"
        log.unlink(missing_ok=True)
        mark.unlink(missing_ok=True)
        root, fake = _ckm_repo(2, beh)
        roots.extend([root, fake])
        p = subprocess.Popen([sys.executable, GRAPHCTL, "--vault", str(Path(root) / _KSP_V), "choice-kill", "--diff", "main..HEAD"], cwd=root,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=_ck_env(fake, log, floor="60", CK_MARK=str(mark)),
                             stdin=subprocess.DEVNULL, preexec_fn=_ppc_sigint_default)
        t0 = _ckm_time.time()
        while not mark.exists() and p.poll() is None and _ckm_time.time() - t0 < 120:
            _ckm_time.sleep(0.05)
        t1 = _ckm_time.time()
        p.send_signal(sig)
        if twice:
            _ckm_time.sleep(0.5)
            p.send_signal(sig)
        _out, err = p.communicate(timeout=120)
        return root, p.returncode, _ckm_time.time() - t1, _ck_log(log), err
    try:
        root, rc, secs, rows, err = go({"__mark__": {"names": one, "state": "1", "sleep": 60}}, _sig.SIGTERM)
        runs = _ck_gov(root, kind="run")
        # wall-ok 逾時 正常2 壞了60:沒當場收掉會等那支測試睡完 60 秒
        check("S9 合併快篩中送 SIGTERM → 當場收掉(不等 60 秒)、那個壞法無帳", secs < 30 and [one, "1", "end"] not in rows
              and not _ck_gov(root, kind="choice-kill"), f"{secs:.1f}s {rows}\n{err[-300:]}")
        check("S9 快篩那案:run interrupted、rc 2", rc == 2 and len(runs) == 1 and runs[0].get("interrupted") is True, f"rc={rc} {runs}")
        root, rc, secs, rows, err = go({"__mark__": {"names": one, "state": "base", "sleep": 60}}, _sig.SIGHUP)
        runs = _ck_gov(root, kind="run")
        # wall-ok 逾時 正常2 壞了60:沒當場收掉會等基準睡完 60 秒
        check("S9 合併基準中送 SIGHUP → 當場收掉、不合併(沒有壞法呼叫)、run interrupted、rc 2", secs < 30 and not [x for x in rows if x[1] != "base" and x[2:3] != ["compile"]]   # 合批編譯的編譯紀錄不是壞法呼叫(選擇點存活回指第二段)
              and rc == 2 and len(runs) == 1 and runs[0].get("interrupted") is True, f"{secs:.1f}s rc={rc} {rows} {runs}\n{err[-300:]}")
        check("代碼審 code-選擇點變異加速第二段 r1 c1 合併基準被中斷 → run 的 merge_off {kotlin-junit: 中斷}、不印「這次不合併」",
              runs and runs[0].get("merge_off") == {"kotlin-junit": "中斷"} and "這次不合併(中斷)" not in err, f"{runs}\n{err[-300:]}")
        root, rc, secs, rows, err = go({"bravoCase": {"kill": [1]}, "__mfail__": {"1": ["alphaCase", "bravoCase"]}, "__mark__": {"names": "alphaCase", "state": "1", "sleep": 2}}, _sig.SIGINT)
        calls = [tuple(x[:3]) for x in rows]
        check("S9 逐支流程中送 SIGINT → 那一支跑完(有 end)才停、下一支沒跑、run interrupted", ("alphaCase", "1", "end") in calls
              and ("bravoCase", "1", "start") not in calls and rc == 2, f"rc={rc} {calls}\n{err[-300:]}")
        root, rc, secs, rows, err = go({"bravoCase": {"kill": [1]}, "__mfail__": {"1": ["alphaCase", "bravoCase"]}, "__mark__": {"names": "alphaCase", "state": "1", "sleep": 60}}, _sig.SIGINT, twice=True)
        # wall-ok 逾時 正常2 壞了60:沒強制結束會等那支測試睡完 60 秒
        check("S9 連送兩次 → 強制結束(不等那一支)、rc 2", secs < 30 and rc == 2 and "強制結束" in err, f"{secs:.1f}s rc={rc}\n{err[-300:]}")
    finally:
        _ck_cleanup(*roots)
    m = _load_lumos_inproc()
    root, fake = _ckm_repo(2, {})
    orig = m._kill_after_write
    flag, rows = [False], []

    def f(path, state):
        flag[0] = True   # 套完壞法、寫入讀回之後:模擬這時收到第一個訊號
        return orig(path, state)
    try:
        log = tmp / "c.log"
        log.unlink(missing_ok=True)
        m._kill_after_write = f
        try:
            rc, out, err = _ckm_inproc(root, fake, lambda mm: mm.cmd_guard_kill(
                mm.Env(Path(root) / _KSP_V), "Projects/選擇_計劃", recipes_override=_ckm_recipes([1, 2]), source="choice-kill", keep_worktree=True,
                stop_group_on=mm._CHOICE_STOP_ON, on_row=rows.append, should_stop=lambda: flag[0], merge=m._KillMerge(_ckm_time.monotonic() + 600)), log=log)
        finally:
            m._kill_after_write = orig
        calls = _ckm_calls(log)
        check("S9 套完壞法、開快篩前已收到訊號 → 沒開快篩、沒有任何列(不記帳)", not _ckm_phase(calls) and rows == [], f"{calls} {rows}\n{err[-300:]}")
        kept = next((ln.split("現場保留: ", 1)[1].strip() for ln in out.splitlines() if "現場保留: " in ln), "")
        now = (Path(kept) / _CHOICE_MAIN).read_text(encoding="utf-8") if kept and (Path(kept) / _CHOICE_MAIN).is_file() else None
        check("r1 邊界 #2 開快篩前已停 → 被改的檔內容回到原文(保留的工作樹裡讀)", now == (Path(root) / _CHOICE_MAIN).read_text(encoding="utf-8"),
              f"{kept} {now!r}"[:300])
        if kept:
            _ck_cleanup(str(Path(kept).parent))
    finally:
        _ck_cleanup(root, fake, tmp)
    # 代碼審 r3 c1:_ChoiceKillRun 建訊號處理時就把 _KillMerge.on_signal 交進去(_situation_rule_signals 的 on_first 參數,處理器裝上之前就在 st 上),
    # 不留「處理器已裝、on_first 還沒設」的空窗;翻紅釘:拿掉這個參數、只靠事後設 → 紅
    import contextlib
    import io
    import types
    seen = []
    real = m._situation_rule_signals
    m._situation_rule_signals = lambda *a, **kw: (seen.append(kw.get("on_first")), real(*a, **kw))[1]
    loc = f"{_CHOICE_MAIN}:5"
    tests = [{"plat": "app", "name": "aCase", "ref": "app:aCase", "clauses": ["Projects/選擇_計劃#S1"], "plans": ["Projects/選擇_計劃.md"],
              "keys": [("Projects/選擇_計劃.md", 1)]}]
    kr = m._ChoiceKillRun(types.SimpleNamespace(find=lambda _n: "Projects/選擇_計劃.md"), Path("/nonexistent"), "d" * 40,
                          {"tests": tests, "live": ["Projects/選擇_計劃.md"]}, {}, "s" * 16, 60)
    kr.out = io.StringIO()
    ident = {"file": _CHOICE_MAIN, "fp": "f" * 16, "row": "C-7", "old": "o", "new": "n", "new_sha": "a" * 16}
    kr.plan_of[loc] = {"x": {"file": _CHOICE_MAIN, "line": 5, "fp": "f" * 16, "mutant": {"row": "C-7", "identity": ident}}, "order": [("app", "aCase")],
                       "tests": {("app", "aCase"): tests[0]}, "rows": {}, "done": False, "plats": {("app", None)}}
    kr.recipes = [{"invariant": f"{loc}|aCase", "test": "aCase", "platform": "app", "file": _CHOICE_MAIN, "old": "o", "new": "n", "group": loc}]
    saved = (m.cmd_guard_kill, m._choice_record)
    m.cmd_guard_kill, m._choice_record = (lambda env, node, **_kw: 0), (lambda _rr, _h, extra: True)
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            kr.run()
    finally:
        m.cmd_guard_kill, m._choice_record = saved
        m._situation_rule_signals = real
    check("代碼審 r3 c1 建訊號處理時就交 on_first=_KillMerge.on_signal(不留空窗)", kr.merge is not None and seen == [kr.merge.on_signal], f"{seen} {kr.merge}")


def t_choice_kill_merge_multi_platform():
    """[選擇點變異加速 S10] 兩個平台守同一個壞法:A 合併快篩全部存活、B 逐支殺掉 → killed by B 那支、judged single;兩邊都快篩全存活 → survived、judged merged;
    A 已決定性殺掉 → B 不跑快篩、交略過列。判準來源:計劃預期值表 S10 三案。翻紅釘:judged 只看任一平台 → 第一案 merged 而紅;
    B 不看 stopped 就跑快篩 → 第三案多一次合併呼叫而紅。"""
    import contextlib
    import io
    import types
    m = _load_lumos_inproc()
    loc = f"{_CHOICE_MAIN}:5"
    ident = {"file": _CHOICE_MAIN, "fp": "f" * 16, "row": "C-7", "old": "o", "new": "n", "new_sha": "a" * 16}
    names = (("app", "aCase"), ("app", "bCase"), ("lib", "kCase"), ("lib", "lCase"))
    tests = [{"plat": p, "name": n, "ref": f"{p}:{n}", "clauses": [f"Projects/選擇_計劃#S{i}"], "plans": ["Projects/選擇_計劃.md"],
              "keys": [("Projects/選擇_計劃.md", i)]} for i, (p, n) in enumerate(names, 1)]
    guard = {"tests": tests, "live": ["Projects/選擇_計劃.md"]}

    def go(verdicts, merged_plats):
        kr = m._ChoiceKillRun(types.SimpleNamespace(find=lambda _n: "Projects/選擇_計劃.md"), Path("/nonexistent"), "d" * 40, guard, {}, "s" * 16, 60)
        kr.out = io.StringIO()
        x = {"file": _CHOICE_MAIN, "line": 5, "fp": "f" * 16, "mutant": {"row": "C-7", "identity": ident}}
        kr.plan_of[loc] = {"x": x, "order": list(names), "tests": {(t["plat"], t["name"]): t for t in tests}, "rows": {}, "done": False,
                           "plats": {(p, None) for p, _n in names}}
        kr.recipes = [{"invariant": f"{loc}|{n}", "test": n, "platform": p, "file": _CHOICE_MAIN, "old": "o", "new": "n", "group": loc} for p, n in names]
        got = []

        def fake_gk(env, node, recipes_override=None, on_row=None, merge=None, **_kw):
            for p in merged_plats:
                merge.survived.setdefault((p, None), set()).add(loc)
            for r in recipes_override:
                on_row({"recipe_id": m._kill_recipe_id("Projects/選擇_計劃.md", r), "platform": r["platform"], "group": r["group"],
                        "verdict": verdicts[(r["platform"], r["test"])], "weak": False, "weak_why": [], "detail": "", "compile_error": False, "fail_excerpt": ""})
            return 0
        saved = (m.cmd_guard_kill, m._choice_record)
        m.cmd_guard_kill, m._choice_record = fake_gk, (lambda _rr, _h, extra: got.append(extra) or True)
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                kr.run()
        finally:
            m.cmd_guard_kill, m._choice_record = saved
        return got
    got = go({("app", "aCase"): "survived", ("app", "bCase"): "survived", ("lib", "kCase"): "killed", ("lib", "lCase"): "skipped"}, ["app"])
    check("S10 A 快篩全存活、B 的 kCase 殺掉 → killed by lib:kCase、judged single", got and got[0]["verdict"] == "killed"
          and got[0]["killing_test"] == "lib:kCase" and got[0].get("judged") == "single", str(got)[:400])
    got = go({k: "survived" for k in names}, ["app", "lib"])
    check("S10 兩邊都快篩全存活 → survived、judged merged", got and got[0]["verdict"] == "survived" and got[0].get("judged") == "merged", str(got)[:400])
    got = go({k: "survived" for k in names}, ["app"])
    check("S10 ★對照★ 只有 A 快篩判存活、B 逐支存活 → survived、judged single", got and got[0]["verdict"] == "survived" and got[0].get("judged") == "single",
          str(got)[:400])
    cfg = {"platforms": {"app": {"profile": "kotlin-junit", "root": ".", "run_cmd": _CKM_CMD},
                         "lib": {"profile": "kotlin-junit", "root": ".", "run_cmd": _CKM_CMD}}, "default_platform": "app"}
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    root, fake = _ckm_repo(2, {"alphaCase": {"kill": [1]}}, tests=("alphaCase", "bravoCase", "kiloCase", "limaCase"), config=cfg)
    try:
        log = tmp / "run.log"
        rows = []
        recs = _ckm_recipes([1, 2], tests=("alphaCase", "bravoCase"), plat="app") + _ckm_recipes([1, 2], tests=("kiloCase", "limaCase"), plat="lib")
        rc, _o, err = _ckm_inproc(root, fake, lambda mm: mm.cmd_guard_kill(
            mm.Env(Path(root) / _KSP_V), "Projects/選擇_計劃", recipes_override=recs, source="choice-kill", stop_group_on=mm._CHOICE_STOP_ON,
            on_row=rows.append, should_stop=lambda: False, merge=mm._KillMerge(_ckm_time.monotonic() + 600)), log=log)
        calls = _ckm_calls(log)
        lib1 = [r["verdict"] for r in rows if r.get("platform") == "lib" and r.get("group") == "g1"]
        check("S10 A 已決定性殺掉壞法 1 → B 不跑快篩、交略過列", lib1 == ["skipped", "skipped"] and ("kiloCase,limaCase", "1") not in calls
              and ("kiloCase,limaCase", "2") in calls, f"{lib1} {calls}\n{err[-300:]}")
    finally:
        _ck_cleanup(root, fake, tmp)


def t_choice_kill_merge_ledger_counts():
    """[選擇點變異加速 S11] 一次呼叫有合併判存活 2 個、逐支殺掉 1 個、檔不在平台 repo 1 個 → 帳上每個壞法一筆帶對的 judged(依序 merged、merged、single、single),
    run 那筆 merged 2、single 2、base_secs > 0、merge_tripped 等於選用物件帶出的斷路器狀態;gov 讀帳在 ck 帶出 ran、base_secs、merged、single、
    merge_tripped、judged,缺 judged 的舊帳讀成 single。判準來源:計劃預期值表 S11。翻紅釘:run 不數判法 → merged/single 紅;ck 少欄 → gov 那條紅。"""
    import contextlib
    import io
    import json as _j
    import types
    m = _load_lumos_inproc()
    root, fake = _ckm_repo(1, {})
    o_cwd = _os_mod.getcwd()
    try:
        _os_mod.chdir(root)
        tests = [{"plat": "kotlin-junit", "name": n, "ref": n, "clauses": [f"Projects/選擇_計劃#S{i}"], "plans": ["Projects/選擇_計劃.md"],
                  "keys": [("Projects/選擇_計劃.md", i)]} for i, n in enumerate(("aCase", "bCase"), 1)]
        guard = {"tests": tests, "live": ["Projects/選擇_計劃.md"]}
        kr = m._ChoiceKillRun(types.SimpleNamespace(find=lambda _n: "Projects/選擇_計劃.md"), Path(root), "d" * 40, guard, {}, "s" * 16, 60)
        kr.out = io.StringIO()
        order = [("kotlin-junit", "aCase"), ("kotlin-junit", "bCase")]
        for i in (1, 2, 3, 4):
            loc = f"{_CHOICE_MAIN}:{i}"
            ident = {"file": _CHOICE_MAIN, "fp": f"{i:016x}", "row": "C-7", "old": "o", "new": "n", "new_sha": "a" * 16}
            x = {"file": _CHOICE_MAIN, "line": i, "fp": ident["fp"], "mutant": {"row": "C-7", "identity": ident}}
            kr.plan_of[loc] = {"x": x, "order": list(order), "tests": {(t["plat"], t["name"]): t for t in tests}, "rows": {}, "done": False,
                               "plats": set() if i == 4 else {("kotlin-junit", None)}}   # 同 add():有配方的平台
            if i == 4:
                for k in order:
                    kr.plan_of[loc]["rows"][k] = {"verdict": "error", "weak": False, "compile_error": False, "weak_why": [], "detail": "不在平台 repo",
                                                  "fail_excerpt": ""}
                continue
            kr.recipes += [{"invariant": f"{loc}|{n}", "test": n, "platform": p, "file": _CHOICE_MAIN, "old": "o", "new": "n", "group": loc} for p, n in order]

        def fake_gk(env, node, recipes_override=None, on_row=None, merge=None, **_kw):
            merge.survived.setdefault(("kotlin-junit", None), set()).update({f"{_CHOICE_MAIN}:1", f"{_CHOICE_MAIN}:2"})
            merge.base_secs, merge.tripped = 0.4, True
            for r in recipes_override:
                v = "killed" if r["group"].endswith(":3") and r["test"] == "aCase" else ("skipped" if r["group"].endswith(":3") else "survived")
                on_row({"recipe_id": m._kill_recipe_id("Projects/選擇_計劃.md", r), "platform": r["platform"], "group": r["group"], "verdict": v,
                        "weak": False, "weak_why": [], "detail": "", "compile_error": False, "fail_excerpt": ""})
            return 0
        saved = m.cmd_guard_kill
        m.cmd_guard_kill = fake_gk
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                kr.run()
                m._choice_kill_report(kr, {"changed": 4, "lines": [], "ast_grep": "", "unverified": []}, Path(root), "d" * 40, {}, [], 0, 0, 30, 60)
        finally:
            m.cmd_guard_kill = saved
        evs = _ck_gov(root, kind="choice-kill")
        got = [(e.get("fp"), e.get("verdict"), e.get("judged")) for e in evs]
        check("S11 judged 依序 merged、merged、single(逐支殺掉)、single(檔不在平台 repo)",
              sorted(got) == [(f"{1:016x}", "survived", "merged"), (f"{2:016x}", "survived", "merged"), (f"{3:016x}", "killed", "single"),
                              (f"{4:016x}", "no_result", "single")], str(got))
        runs = _ck_gov(root, kind="run")
        rx = runs[-1] if runs else {}
        check("S11 run:merged 2、single 2、相加等於判定數、base_secs > 0、merge_tripped 等於斷路器狀態(真)",
              rx.get("merged") == 2 and rx.get("single") == 2 and rx.get("merged", 0) + rx.get("single", 0) == rx.get("ran")
              and type(rx.get("base_secs")) is int and rx["base_secs"] > 0 and rx.get("merge_tripped") is True, str(rx))
        p = Path(root) / "docs" / ".governance-log.jsonl"
        old = dict(evs[0], token="0" * 16, fp="9" * 16)
        old.pop("judged", None)
        with open(p, "a", encoding="utf-8") as fh:
            fh.write(_j.dumps(old, ensure_ascii=False) + "\n")
        seen = []
        saved = m._render_gov_choice
        m._render_gov_choice = lambda rows: seen.extend(rows)
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                m.cmd_gov(m.Env(Path(root) / _KSP_V), stats=True)
        finally:
            m._render_gov_choice = saved
        ck = [r.get("ck") or {} for r in seen if r.get("gate") == "choice-kill"]
        run_ck = next((c for c in ck if c.get("merged") is not None), {})
        check("S11 gov 讀帳:run 的 ck 帶 ran、base_secs、merged、single、merge_tripped", run_ck.get("ran") == 4 and run_ck.get("merged") == 2
              and run_ck.get("single") == 2 and run_ck.get("merge_tripped") is True and run_ck.get("base_secs") == rx.get("base_secs"), str(run_ck))
        judged = {c.get("fp"): c.get("judged") for c in ck if c.get("fp")}
        check("S11 gov 讀帳:每筆的 ck 帶 judged、缺 judged 的舊帳讀成 single", judged.get(f"{1:016x}") == "merged" and judged.get("9" * 16) == "single"
              and judged.get(f"{3:016x}") == "single", str(judged))
    finally:
        _os_mod.chdir(o_cwd)
        _ck_cleanup(root, fake)


def t_choice_kill_no_merge_unchanged():
    """[選擇點變異加速 S13] 帶 --no-merge 或 LUMOS_SKIP_CHOICE_MERGE=1 → 輸出與帳跟現在相同(除 judged 一律 single 與 run 的新欄)、Gradle 呼叫數與順序
    跟現在相同(基準用到才量、跟壞法交錯);值是 0、空字串、true → 照沒設、合併開著。判準來源:計劃預期值表 S13。現在的呼叫順序照
    〈用詞〉逐支流程寫出(基準每條指令第一次用到才量、殺掉就停組)。翻紅釘:開關只認「有設」→ 0 那案沒合併而紅;--no-merge 仍先量齊基準 → 順序那條紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    roots = []
    # 第五段 S5:合併基準若開著會移出 bravo(__mfail_by__);--no-merge 與 SKIP=1 照樣不碰合併、呼叫數與順序不變
    beh = {"bravoCase": {"kill": [1]}, "__mfail_by__": {"alphaCase,bravoCase,charlieCase": {"base": ["bravoCase"]}}}
    now = [("alphaCase", "base"), ("alphaCase", "1"), ("bravoCase", "base"), ("bravoCase", "1"), ("alphaCase", "2"), ("bravoCase", "2"),
           ("charlieCase", "base"), ("charlieCase", "2")]
    try:
        got, jobs = {}, []
        for i, (label, args, env) in enumerate((("--no-merge", ("--no-merge",), {}), ("SKIP=1", (), {"LUMOS_SKIP_CHOICE_MERGE": "1"}),
                                                ("SKIP=0", (), {"LUMOS_SKIP_CHOICE_MERGE": "0"}), ("SKIP 空字串", (), {"LUMOS_SKIP_CHOICE_MERGE": ""}),
                                                ("SKIP=true", (), {"LUMOS_SKIP_CHOICE_MERGE": "true"}))):
            root, fake = _ckm_repo(2, beh)
            roots += [root, fake]
            jobs.append((label, (root, fake, args, tmp / f"{i}.log", "3", env)))
        rs = _ckm_run_many([j for _l, j in jobs])
        for (label, j), r in zip(jobs, rs):
            got[label] = (_ckm_calls(j[3]), _ck_gov(j[0], kind="choice-kill"), _ck_gov(j[0], kind="run"), r)
        vol = {"ts", "token", "run_id", "commit", "secs", "judged", "merged", "single", "merge_tripped", "base_secs", "tests", "head_sha"}

        def strip(evs):
            return sorted(_json_sorted_dumps({k: v for k, v in e.items() if k not in vol}) for e in evs)
        for label in ("--no-merge", "SKIP=1"):
            calls, evs, runs, r = got[label]
            check(f"S13 {label}:Gradle 呼叫數與順序跟現在相同(基準用到才量、殺掉就停組)", calls == now, f"{calls}\n{r.stderr[-300:]}")
            check(f"S13 {label}:每筆 judged single、run 的 merged 0、single 2、merge_tripped 假、base_secs 0",
                  [e.get("judged") for e in evs] == ["single", "single"] and runs and runs[0].get("merged") == 0 and runs[0].get("single") == 2
                  and runs[0].get("merge_tripped") is False and runs[0].get("base_secs") == 0, f"{evs}\n{runs}")
        a, b = got["--no-merge"], got["SKIP=1"]
        def mask(t):
            return _ckm_re.sub(r"耗時 \d+ 秒", "耗時 N 秒", t)
        check("S13 --no-merge 與 SKIP=1 的帳(去掉新欄與隨機欄)與輸出逐字相同", strip(a[1]) == strip(b[1]) and strip(a[2]) == strip(b[2])
              and mask(a[3].stdout) == mask(b[3].stdout), f"{a[3].stdout[-300:]}\n{b[3].stdout[-300:]}")
        for label in ("SKIP=0", "SKIP 空字串", "SKIP=true"):
            calls = got[label][0]
            check(f"S13 LUMOS_SKIP_CHOICE_MERGE {label} → 照沒設、合併開著", ("alphaCase,bravoCase,charlieCase", "base") in calls, str(calls))
    finally:
        _ck_cleanup(*roots, tmp)


def _json_sorted_dumps(d):
    import json as _j
    return _j.dumps(d, ensure_ascii=False, sort_keys=True)


def t_choice_kill_merge_results_dir_fence():
    """[選擇點變異加速 S14] 結果資料夾的真實路徑不在工作樹裡(-p 是絕對路徑或含 ..)→ 不刪不讀、那個平台組不合併、逐支跑。判準來源:計劃預期值表 S14
    (-p /tmp/elsewhere;-p ../x)。翻紅釘:不圍 → 絕對路徑那案先刪掉樹外的哨兵檔而紅。"""
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    roots = []
    try:
        wt = tmp / "wt"
        wt.mkdir()
        out = tmp / "elsewhere"
        for label, cmd in (("-p 絕對路徑", f"./gradlew -p {out} :app:testDebugUnitTest --tests '*{{method}}'"),
                           ("-p ../x", "./gradlew -p ../x :app:testDebugUnitTest --tests '*{method}'")):
            sh = m._choice_merge_shape(cmd)
            check(f"S14 {label} → 結果資料夾不在工作樹裡、不合併", sh is not None and m._choice_merge_results_dir(str(wt), str(wt), sh) is None, str(sh))
        sh = m._choice_merge_shape("./gradlew -p sub :app:testDebugUnitTest --tests '*{method}'")
        got = m._choice_merge_results_dir(str(wt), str(wt), sh) if sh else None
        check("S14 ★對照★ -p sub → <工作樹>/sub/app/build/test-results/testDebugUnitTest", got is not None
              and Path(got) == Path(_os_mod.path.realpath(wt)) / "sub" / "app" / "build" / "test-results" / "testDebugUnitTest", str(got))
        keep = out / "app" / "build" / "test-results" / "testDebugUnitTest" / "TEST-keep.xml"
        keep.parent.mkdir(parents=True)
        keep.write_text("<testsuite/>", encoding="utf-8")
        log = tmp / "run.log"
        root, fake = _ckm_repo(2, {}, run_cmd=f"gradlew -p {out} :app:testDebugUnitTest --tests '*{{method}}'")
        roots += [root, fake]
        r = _ck_run(root, fake, runlog=log)
        calls = _ckm_calls(log)
        check("S14 e2e -p 絕對路徑:樹外的哨兵檔沒被刪、沒有合併呼叫、逐支照判", keep.is_file() and calls and all("," not in n for n, _s in calls)
              and len(_ck_gov(root, kind="choice-kill")) == 2, f"{calls}\n{r.stderr[-300:]}")
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_kill_merge_junit_read():
    """[選擇點變異加速 S15] 完整名與對名:身分 `p.Outer$Inner::aCase(int)` 對到 `Inner.aCase`、`::aCase()` 對到 `aCase`、`p.K::a::b` 對到 `a::b`;
    `p.K::[1] 5` 對不到(走逐支);零案例或超過案例數上限的結果檔 → 沒跑乾淨、不丟例外。判準來源:計劃預期值表 S15。
    翻紅釘:$ 不換 → 第一案紅;在最後一個 :: 切 → 第三案紅;參數尾巴不去 → 第一、二案紅;拒收沒接 → 後兩案丟例外。"""
    m = _load_lumos_inproc()
    for cid, name in (("p.Outer$Inner::aCase(int)", "Inner.aCase"), ("::aCase()", "aCase"), ("p.K::a::b", "a::b")):
        full = m._choice_merge_fullname(cid)
        check(f"S15 {cid} 對到 {name}", m._choice_merge_hits([full], name) == 1, full)
    full = m._choice_merge_fullname("p.K::[1] 5")
    check("S15 `p.K::[1] 5` 對不到(`[1] 5`、`K`、`5` 都不算)", all(m._choice_merge_hits([full], n) == 0 for n in ("[1] 5", "5", "aCase")), full)
    check("S15 兩個完整名都對到同一支 → 不是恰好一個", m._choice_merge_hits(["p.A.aCase", "q.B.aCase"], "aCase") == 2)
    check("S15 只在名字中段吻合不算(`p.A.xaCase` 對不到 `aCase`;要在 . 邊界)", m._choice_merge_hits(["p.A.xaCase"], "aCase") == 0)
    tq = m._secev_tq()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    saved = m._SECEV_FACTS_MAX
    try:
        def put(body):
            for p in tmp.glob("*.xml"):
                p.unlink()
            (tmp / "TEST-x.xml").write_text(body, encoding="utf-8")
        ok = ('<testsuite name="x" tests="2"><testcase classname="p.Outer$Inner" name="aCase(int)"/>'
              '<testcase classname="" name="bCase()"/></testsuite>')
        put(ok)
        check("S15 ★對照★ 兩筆都通過、對得到 Inner.aCase 與 bCase → 通過", m._choice_merge_classify(0, "", False, str(tmp), ["Inner.aCase", "bCase"], tq)[0] == "pass")
        check("S15 名字對不到 → 沒跑乾淨(不計斷路器)", m._choice_merge_classify(0, "", False, str(tmp), ["Inner.aCase", "cCase"], tq)[:3:2] == ("unclean", False))
        for label, rc, tail in (("rc 是負數(被訊號收掉)", -9, ""), ("rc 137", 137, ""), ("Gradle 背景程序消失", 1, "Gradle build daemon disappeared unexpectedly"),
                                ("測試行程被收掉", 1, "Process 'Gradle Test Executor 3' finished with non-zero exit value 137")):
            got = m._choice_merge_classify(rc, tail, False, str(tmp), ["Inner.aCase", "bCase"], tq)
            check(f"S15 {label} → 沒跑乾淨(被系統收掉)、計斷路器(結果檔再乾淨也一樣)", got[0] == "unclean" and got[2] is True, str(got))
        got = m._choice_merge_classify(1, "e: file:///w/x.kt:3 boom", False, str(tmp / "nope"), ["aCase"], tq)
        check("S15 rc 1、輸出編譯錯誤、沒有結果資料夾 → 編不過、不計斷路器", got[0] == "compile" and got[2] is False, str(got))
        got = m._choice_merge_classify(0, "", False, str(tmp / "nope"), ["aCase"], tq)
        check("S15 rc 0、沒有結果資料夾 → 沒跑乾淨、計斷路器", got[0] == "unclean" and got[2] is True, str(got))
        put('<testsuite name="x" tests="2"><testcase classname="p.Outer$Inner" name="aCase(int)"><failure message="m">x</failure></testcase>'
            '<testcase classname="" name="bCase()"/></testsuite>')
        got = m._choice_merge_classify(1, "", False, str(tmp), ["Inner.aCase", "bCase"], tq)
        check("S15 結果檔有 failure → 有失敗、不計斷路器", got[0] == "fail" and got[2] is False, str(got))
        put('<testsuite name="x" tests="2"><testcase classname="p.Outer$Inner" name="aCase(int)"/><testcase classname="" name="bCase()"/>'
            '<system-out>' + "x" * (9 * 1048576) + '</system-out></testsuite>')
        got = m._choice_merge_classify(0, "", False, str(tmp), ["Inner.aCase", "bCase"], tq)
        check("S15 單檔 9 MiB(內容本身全通過)→ 沒跑乾淨、計斷路器", got[0] == "unclean" and got[2] is True, str(got))
        put('<testsuite name="x" tests="0"/>')
        got = m._choice_merge_classify(0, "", False, str(tmp), ["aCase"], tq)
        check("S15 零案例結果檔 → 沒跑乾淨、計斷路器、不丟例外", got[0] == "unclean" and got[2] is True, str(got))
        put(ok)
        m._SECEV_FACTS_MAX = 1
        got = m._choice_merge_classify(0, "", False, str(tmp), ["Inner.aCase", "bCase"], tq)
        check("S15 超過案例數上限 → 沒跑乾淨、不丟例外", got[0] == "unclean" and got[2] is True, str(got))
    finally:
        m._SECEV_FACTS_MAX = saved
        _ck_cleanup(tmp)


def t_choice_kill_merge_budget():
    """[選擇點變異加速 S19] 剩下的總時限小於守的測試支數 × 10 秒 × 1.5 → 不合併、不先量齊基準、照現在用到才量;時限夠 → 合併。
    〔「這次要跑的壞法少於 2 個(含 --only 一行)不合併」已被 Projects/選擇點變異加速第二段_計劃 S3 取代:--only 一行時限夠也合併。〕
    判準來源:計劃預期值表 S19(64 支 900 秒不合併、1800 秒合併;這裡縮成 3 支:要 45 秒,--max-seconds 40 不合併、60 合併)。
    翻紅釘:不看時限 → 40 秒那案先量齊而紅;壞法數少於 2 仍擋 → --only 那案沒有合併基準而紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    roots = []
    one = "alphaCase,bravoCase,charlieCase"
    try:
        cases = (("--max-seconds 40", ("--max-seconds", "40"), False), ("--only 一行", ("--only", _ck_loc(1)), True),
                 ("--max-seconds 60", ("--max-seconds", "60"), True))
        jobs = []
        for i, (_label, args, _merged) in enumerate(cases):
            root, fake = _ckm_repo(2, {})
            roots += [root, fake]
            jobs.append((root, fake, args, tmp / f"{i}.log", "3", {}))
        rs = _ckm_run_many(jobs)
        for (label, _args, merged), job, r in zip(cases, jobs, rs):
            calls = _ckm_calls(job[3])
            if merged:
                check(f"S19 {label} → 合併(先量齊三支基準與合併基準)", calls[:4] == [(t, "base") for t in _CKM_TESTS] + [(one, "base")], f"{calls}\n{r.stderr[-300:]}")
            else:
                check(f"S19 {label} → 不合併、基準用到才量(第一支基準後緊接第一個壞法)", calls[:2] == [("alphaCase", "base"), ("alphaCase", "1")]
                      and all("," not in n for n, _s in calls), f"{calls}\n{r.stderr[-300:]}")
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_kill_merge_baseline_red():
    """[選擇點變異加速 S20] 守 a、b、c,c 單支基準不綠 → 合併指令只含 a、b;快篩通過時 a、b 交 survived、c 交 abort,判存活;b、c 都不綠 → 不合併。
    判準來源:計劃預期值表 S20。翻紅釘:基準紅的也放進合併 → 合併指令含 c 而紅;快篩通過把 c 也記 survived → aborted 那條紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    roots = []
    try:
        log = tmp / "a.log"
        root, fake = _ckm_repo(2, {"charlieCase": {"base_red": True}})
        roots += [root, fake]
        r = _ck_run(root, fake, runlog=log)
        calls = _ckm_calls(log)
        ph = _ckm_phase(calls)
        check("S20 c 基準不綠 → 合併基準與快篩只含 a、b", ("alphaCase,bravoCase", "base") in calls and ph == {"1": ["alphaCase,bravoCase"], "2": ["alphaCase,bravoCase"]},
              f"{calls}\n{r.stderr[-300:]}")
        evs = _ck_by_file(_ck_gov(root, kind="choice-kill"))
        e1 = evs.get(_ck_fp(1, 2), {})
        check("S20 快篩通過:判存活、c 記基準不綠沒跑(aborted)、judged merged", e1.get("verdict") == "survived" and e1.get("aborted") == ["charlieCase"]
              and e1.get("judged") == "merged", str(e1))
        log = tmp / "b.log"
        root, fake = _ckm_repo(2, {"bravoCase": {"base_red": True}, "charlieCase": {"base_red": True}})
        roots += [root, fake]
        r = _ck_run(root, fake, runlog=log)
        calls = _ckm_calls(log)
        check("S20 b、c 都不綠(綠的不到 2 支)→ 不合併(不跑合併基準:alpha 的基準只跑 1 次)", calls and all("," not in n for n, _s in calls)
              and calls.count(("alphaCase", "base")) == 1, f"{calls}\n{r.stderr[-300:]}")
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_kill_merge_rollback_lines():
    """[選擇點變異加速 S21] 帳上某行最新一筆是合併判的存活 → choice-points 在那一行印「存活(合併快篩判)」;--only 指到已放行的行 → choice-kill 印一行
    說不會重跑、要先撤放行,而且不跑那一行。判準來源:計劃預期值表 S21。翻紅釘:choice-points 不看 judged → 第一條紅;--only 碰放行不印 → 第二條紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    root = fake = None
    try:
        root, fake = _ckm_repo(2, {})
        _ck_run(root, fake)
        r = subprocess.run([sys.executable, GRAPHCTL, "--vault", str(Path(root) / _KSP_V), "choice-points", "--diff", "main..HEAD"], cwd=root,
                           capture_output=True, text=True, env=_ck_env(fake), stdin=subprocess.DEVNULL, timeout=120)
        lines = [ln for ln in r.stdout.splitlines() if ln.startswith("  " + _CHOICE_MAIN)]   # 只挑存活行:觀測那一行的 --only 補法也含檔名(選擇點存活分得開的輸入_計劃)
        check("S21 choice-points:兩行都印「存活(合併快篩判)」", len(lines) == 2 and all("存活(合併快篩判)" in ln for ln in lines), r.stdout[-600:] + r.stderr[-300:])
        subprocess.run(["git", "add", "-A"], cwd=root, capture_output=True)
        subprocess.run(["git", "commit", "-qm", "帳"], cwd=root, capture_output=True)
        w = subprocess.run([sys.executable, GRAPHCTL, "lint-waive", f"choice:{_ck_loc(1)}", "--note", "不適用:型別不合換了編不過不是需求", "--repo", str(root)],
                           cwd=root, capture_output=True, text=True, env=_ck_env(fake), stdin=subprocess.DEVNULL)
        subprocess.run(["git", "add", "-A"], cwd=root, capture_output=True)
        subprocess.run(["git", "commit", "-qm", "放行"], cwd=root, capture_output=True)
        log = tmp / "run.log"
        r = _ck_run(root, fake, "--only", _ck_loc(1), runlog=log)
        check("S21 --only 指到已放行的行 → 印「已放行……先撤放行」、不跑 Gradle", w.returncode == 0 and "已放行" in r.stdout and "先撤放行" in r.stdout
              and not _ckm_calls(log), f"waive rc={w.returncode} {w.stderr[-200:]}\n{r.stdout[-400:]}{r.stderr[-300:]}")
    finally:
        _ck_cleanup(root, fake, tmp)


def t_choice_kill_merge_budget_reestimate():
    """[代碼審 code-選擇點變異加速 r1 正確性 #1、資源 #3] 開跑那道「時限夠量齊」用固定單價估,單支基準實際比單價貴時會把時限吃光、一個壞法都不判。
    修法(Blinky、Stryker 用不帶壞法那一輪實測的耗時估逾時):量完一支就用實測平均重估剩下的,不夠就不量、這個平台組不合併,已量的留給逐支;
    被剩下時限截斷而逾時的那支基準不寫進 baselines。判準:同一情境合併模式交出的列跟 --no-merge 相同(至少不是零)、沒有 abort。
    情境照正確性席 budget.py 縮小:固定單價放寬成 1 秒讓合併開著,每支單支基準實際 6 秒,總時限 11 秒。
    翻紅釘:拿掉重估 → 量到第二支時被截斷、記 abort 或零進度而紅;截斷的基準照寫 → 第二支記 abort 而紅。"""
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    roots = []
    saved = m._CHOICE_MERGE_UNIT_SECS
    got = {}
    try:
        m._CHOICE_MERGE_UNIT_SECS = 1.0
        for label, merged in (("merge", True), ("single", False)):
            root, fake = _ckm_repo(2, {"__base_sleep__": 6})
            roots += [root, fake]
            log, rows = tmp / f"{label}.log", []

            def fn(mm, rows=rows, merged=merged, root=root):
                dl = _ckm_time.monotonic() + 11
                return mm.cmd_guard_kill(mm.Env(Path(root) / _KSP_V), "Projects/選擇_計劃", recipes_override=_ckm_recipes([1, 2]), source="choice-kill",
                                         stop_group_on=mm._CHOICE_STOP_ON, on_row=rows.append, should_stop=lambda: _ckm_time.monotonic() >= dl,
                                         merge=mm._KillMerge(dl) if merged else None)
            _ckm_inproc(root, fake, fn, log=log)
            got[label] = ([(r["group"], r["test"], r["verdict"]) for r in rows], _ckm_calls(log))
    finally:
        m._CHOICE_MERGE_UNIT_SECS = saved
        _ck_cleanup(*roots, tmp)
    (a, ca), (b, cb) = got["merge"], got["single"]
    check("r1 正確性 #1 時限不夠量齊:合併模式交出的列跟 --no-merge 相同、不是零", a and a == b, f"merge={a} {ca}\nsingle={b} {cb}")
    check("r1 正確性 #1 被截斷的基準不記 abort、不跑合併", all(v != "abort" for _g, _t, v in a) and all("," not in n for n, _s in ca), f"{a} {ca}")
    # 重估過得了、但某一支單獨特別慢被剩下時限截斷:那支不寫進基準,逐支照完整上限重量(合併的時限另給 6 秒、停止旗標不設時限,看得到逐支的結果)
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    root, fake = _ckm_repo(2, {"__base_sleep_by__": {"bravoCase": 8}})
    try:
        m._CHOICE_MERGE_UNIT_SECS = 1.0
        log, rows = tmp / "run.log", []
        _ckm_inproc(root, fake, lambda mm: mm.cmd_guard_kill(
            mm.Env(Path(root) / _KSP_V), "Projects/選擇_計劃", recipes_override=_ckm_recipes([1, 2]), source="choice-kill", stop_group_on=mm._CHOICE_STOP_ON,
            on_row=rows.append, should_stop=lambda: False, merge=mm._KillMerge(_ckm_time.monotonic() + 6)), log=log)
        vs = [(r["group"], r["test"], r["verdict"]) for r in rows]
        check("r1 正確性 #1 bravo 基準被剩下時限截斷 → 不記成基準非綠:六列都 survived、bravo 的基準照完整上限重量一次", len(vs) == 6
              and all(v == "survived" for _g, _t, v in vs) and _ckm_calls(log).count(("bravoCase", "base")) == 2, f"{vs} {_ckm_calls(log)}")
    finally:
        m._CHOICE_MERGE_UNIT_SECS = saved
        _ck_cleanup(root, fake, tmp)


def t_choice_kill_merge_budget_edge():
    """[選擇點變異加速第三段 S1;原 代碼審 code-選擇點變異加速 r2–r4 卡線] 量基準中途重估:這次呼叫量到的第一支(含冷編譯)不拿來估,
    已量少於 2 支不判收手;2 支以上用第一支以外的平均 × 還沒量的支數 × 1.5 比剩下時限(超過才收手,剛好等於照量)。
    直接呼叫 _kill_merge_singles,單支呼叫換成假的回傳值(耗時照給定、不看上限)、剩下時限固定,不睡。
    判準來源:第三段計劃預期值表 S1 三案,加原卡線各案照新口徑重算。翻紅釘:第一支也拿來估 → 30、2、2、2 那案量完第一支就收手而紅;
    平均含第一支 → 提示那案變成 (30+40)/2×4×1.5=210、不是 240 而紅;只量一支時不看「照第一支再量一支」→ 剩 44.99 那案紅;
    < 改 <= → 剛好等於那案紅;不看截斷 → 截斷那案寫進基準而紅。實作時補的「只量一支照它的速度再量一支都不夠就收手」來由:
    t_choice_kill_merge_budget_reestimate(每支 6 秒、總時限 11 秒)在只拿掉第一支時,第二支被截斷、一個壞法都判不到。"""
    import types
    m = _load_lumos_inproc()
    orig = m._kill_run

    def ctx():
        return types.SimpleNamespace(baselines={}, floor=20.0, run_dir="/nonexistent", hk=types.SimpleNamespace(between=lambda: None),
                                     mstate={"unsure": False})
    try:
        uniq4 = ["aCase", "bCase", "cCase", "dCase"]
        cmd4 = {x: f"run {x}" for x in uniq4}
        for label, took, rem, n in (("30、2、2、2 秒、剩 50 → 量齊 4 支(第一支不拿來估)", (30.0, 2.0, 2.0, 2.0), 50.0, 4),
                                    ("30、40、40、40 秒、剩 50 → 量完第二支收手(40×2×1.5=120>50)", (30.0, 40.0, 40.0, 40.0), 50.0, 2),
                                    ("30、2、2、2 秒、剩 44.99 → 量完第一支就收手(照第一支再量一支要 45)", (30.0, 2.0, 2.0, 2.0), 44.99, 1),
                                    ("3、2、2、2 秒、剩 6.0(2×2×1.5=6 剛好)→ 照量、量齊", (3.0, 2.0, 2.0, 2.0), 6.0, 4),
                                    ("3、2、2、2 秒、剩 5.99 → 量完第二支收手", (3.0, 2.0, 2.0, 2.0), 5.99, 2),
                                    ("1.5、1、5、1 秒、剩 3.0:第三支前平均 1(1×2×1.5=3 照量)、第四支前平均 3(3×1×1.5=4.5>3)→ 量 3 支收手",
                                     (1.5, 1.0, 5.0, 1.0), 3.0, 3)):
            it = iter(took)
            m._kill_run = lambda cmd, run_dir, cap, **_kw: (0, "", next(it), False)
            mg = m._KillMerge(0)
            mg.remaining = lambda rem=rem: rem
            c = ctx()
            got = m._kill_merge_singles(mg, c, uniq4, cmd4)
            check(f"S1 {label}", len(c.baselines) == n and got is (n == 4), f"{got} {sorted(c.baselines)}")
        # 第一支被剩下時限截斷而逾時:回不合併、基準一支都不寫
        m._kill_run = lambda cmd, run_dir, cap, **_kw: (None, "", cap, True)
        mg = m._KillMerge(0)
        mg.remaining = lambda: 20.0
        c = ctx()
        got = m._kill_merge_singles(mg, c, uniq4, cmd4)
        check("S12 第一支被剩下時限截斷而逾時 → 回不合併、基準 0 支", got is False and c.baselines == {}, f"{got} {sorted(c.baselines)}")
        # 時限提示:少於 2 支用單價,2 支以上用第一支以外的平均 × 全部支數 × 1.5
        it = iter((30.0, 40.0, 40.0, 40.0))
        m._kill_run = lambda cmd, run_dir, cap, **_kw: (0, "", next(it), False)
        mg = m._KillMerge(0)
        mg.remaining = lambda: 50.0
        c = ctx()
        m._kill_merge_singles(mg, c, uniq4, cmd4)
        check("S1 收手時的時限提示照第一支以外的平均估全部 4 支(40×4×1.5=240)", c.merge_need == (4, 240.0), str(getattr(c, "merge_need", None)))
        # 原 r4 邊界 #3:剩下時限已用完(負數)時,單支基準收到的上限要是保底 1 秒,不是負數。
        caps = []
        m._kill_run = lambda cmd, run_dir, cap, **_kw: (caps.append(cap), (0, "", 0.1, False))[1]
        mg = m._KillMerge(0)
        mg.remaining = lambda: -5.0
        m._kill_merge_singles(mg, ctx(), uniq4, cmd4)
        check("r4 邊界 #3 剩下時限 -5 秒 → 第一支單支基準收到的上限是保底 1 秒", bool(caps) and caps[0] == 1.0, str(caps))
    finally:
        m._kill_run = orig
