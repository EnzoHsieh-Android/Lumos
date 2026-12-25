# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_122_spec_gate:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── C# 真實專案實跑發現的兩個規格閘毛病(2026-12-08 eShopOnWeb;Issues/推送前規格閘把類別點方法的綁定判成懸空、Issues/測試指令跑不起來被規格閘當成紅)──
# 樣本照實跑的原始輸出:MSB1011 那一行逐字取自 B08-default-runcmd-manual.txt(dotnet 9.0.117、根目錄兩支方案檔、0.1 秒結束碼 1)
_RRF_MSB1011 = ("MSBUILD : error MSB1011: Specify which project or solution file to use because this folder contains more than one "
                "project or solution file.")
_RRF_FAILED_OUT = "Failed!  - Failed:     1, Passed:     0, Skipped:     0, Total:     1"


def _rrf_cs_repo(tests=("M5",), invariants=()):
    """C# 規格閘的臨時 repo → (上層暫存夾, repo, vault)。假的測試指令照 tests/beh.json(不進版控)決定結束碼、輸出與寫哪些結果檔;
    src/Pay.Tests/PayTests.cs 的類別 PayTests 有 tests 這幾支 [Fact];invariants 給了就開 Systems/Pay、逐條綁成合約。收尾刪上層暫存夾。"""
    base = Path(tempfile.mkdtemp(prefix="gctl-rrf-"))
    d = base / "repo"
    d.mkdir()
    subprocess.run(["git", "init", "-q", str(d)])
    _fs_write(d, "tests/run.py", _BCS_RUNNER)
    _fs_write(d, ".gitignore", "tests/beh.json\ntests/run.log\n")
    _fs_write(d, "src/Pay.Tests/PayTests.cs", "using Xunit;\n\nnamespace Shop.Tests;\n\npublic class PayTests\n{\n"
              + "".join(f"    [Fact]\n    public void {n}() {{ }}\n" for n in tests) + "}\n")
    _bcs_set_cfg(d, _bcs_cfg())
    kg = d / "docs" / "x-knowledge"
    (kg / "Projects").mkdir(parents=True)
    (kg / "Systems").mkdir()
    _fs_write(d, "docs/.governance-log.jsonl", _RB_LEDGER0 + "\n")
    if invariants:
        _fs_write(kg, "Systems/Pay.md", "---\ntype: system\nstatus: doing\nsummary: |-\n  FLOW:charge\n"
                  + "".join(f"  KEY:★INVARIANT★ 金額規則{i} [test:{t}] [audit:x/2026-08-22]\n" for i, t in enumerate(invariants))
                  + "---\n# Pay\n結帳金額的規則。\n")
    _sg_commit(d, "base")
    return base, d, kg


def _rrf_run(d, kg, beh, *args):
    """照 beh 寫假測試指令的行為、清掉上一次的呼叫紀錄,跑一次 lumos(子程序)→ (結果, 假指令這一次被叫的測試名清單)。"""
    import json as _j
    _fs_write(d, "tests/beh.json", _j.dumps(beh, ensure_ascii=False))
    log = d / "tests" / "run.log"
    log.unlink(missing_ok=True)
    saved = {k: _os_mod.environ.pop(k, None) for k in ("BCS_BEH", "BCS_LOG")}
    _os_mod.environ["BCS_LOG"] = str(log)
    try:
        r = run(kg, *args)
    finally:
        _os_mod.environ.pop("BCS_LOG", None)
        _os_mod.environ.update({k: val for k, val in saved.items() if val is not None})
    called = [_j.loads(ln)["m"] for ln in log.read_text(encoding="utf-8").splitlines()] if log.is_file() else []
    return r, called


def _rrf_first(d):
    return subprocess.run(["git", "-C", str(d), "rev-list", "--max-parents=0", "HEAD"], capture_output=True, text=True).stdout.strip()


def _rrf_red(cls="Shop.Tests.PayTests", name="M5"):
    """假指令的一種行為:測試真的跑了、失敗(結束碼 1、結果檔有一筆 Failed)。"""
    return {"rc": 1, "out": _RRF_FAILED_OUT, "trx": [[[cls, name, _BCS_F]]]}


def _rrf_green(cls="Shop.Tests.PayTests", name="M5"):
    return {"trx": [[[cls, name, _BCS_P]]]}


def t_test_ref_hit_cs_dotted():
    """[實跑毛病 1] 綁定名在不在測試方法集合裡只有一個入口 _test_ref_hit:C# 平台的 `類別.方法` 取方法段比、回集合裡對到的那個名字;
    其他平台 dotted=False 時整串比(照舊)、dotted=True 時 `識別字.識別字` 取最後一段(_classify_test_refs 原本的做法);對不到回 None。
    另一道結構檢查:scripts/lumos 裡拿名字比 `methods_for(…)` 的寫法(直接比,或先存進變數再比——代碼審 r1 a1)只准出現在這個入口裡(其他地方一律呼叫它)。
    判準來源:實跑報告第七節第 1 條(B31、B31b、B31c)與 _test_ref_method 的既有說明。
    應抓到的錯:入口沒取方法段、把非 C# 平台的整串比也改成取最後一段、又有人在別處寫整串比。"""
    m = _load_lumos_inproc()
    sets = {"cs": {"M5", "計算總額"}, "py": {"t_a", "b"}}

    def methods_for(plat):
        return sets.get(plat, set())
    methods_for.profile_of = lambda plat: {"cs": "csharp-xunit", "py": "python"}.get(plat)
    hit = m._test_ref_hit
    check("C# 平台 `類別.方法` → 對到方法段", hit("PayTests.M5", "cs", methods_for) == "M5", repr(hit("PayTests.M5", "cs", methods_for)))
    check("C# 平台 `命名空間.類別.方法`、中文方法名 → 對到方法段", hit("Shop.Tests.PayTests.計算總額", "cs", methods_for) == "計算總額", "")
    check("C# 平台只寫方法名 → 照舊對到", hit("M5", "cs", methods_for) == "M5", "")
    check("C# 平台方法段不在集合裡 → None", hit("PayTests.Nope", "cs", methods_for) is None, "")
    check("其他平台 dotted=False(預設)→ 整串比,`a.b` 不因為 b 在集合裡就算", hit("a.b", "py", methods_for) is None, "")
    check("其他平台 dotted=True → `識別字.識別字` 取最後一段(_classify_test_refs 原本的做法)", hit("a.b", "py", methods_for, dotted=True) == "b", "")
    check("查不到 profile(methods_for 沒掛 profile_of)→ 整串比、不丟例外", hit("PayTests.M5", "cs", lambda plat: sets["cs"]) is None, "")
    for nm in ("csharp:PayTests.M5", "csharp：PayTests.M5", "Shop.Tests:PayTests.M5", "csharp:M5", "jvm:fee_jvm"):
        check(f"C# 平台、名字帶冒號({nm})→ 不取方法段(整串比不中就是 None;代碼審 r2 c1)", hit(nm, "cs", methods_for) is None
              and hit(nm, "cs", methods_for, dotted=True) is None, repr(hit(nm, "cs", methods_for)))
    sets["cs"].add("a:b.M5")
    check("C# 平台、帶冒號的名字整串就在集合裡 → 照舊對到整串", hit("a:b.M5", "cs", methods_for) == "a:b.M5", "")
    sets["cs"].discard("a:b.M5")
    probe = ("def a(methods_for, p, n):\n    return n in methods_for(p)\n\n\nclass K:\n    def _mset(self, p):\n        mset = self.methods_for(p)\n"
             "        return mset\n\n    def _judge(self, n, mset):\n        return n if n in mset else n.rsplit('.', 1)[-1]\n\n\n"
             "def _test_ref_hit(n, p, methods_for):\n    mset = methods_for(p)\n    return n in mset\n\n\ndef c(n, other):\n    return n in other\n")
    got = [b[0] for b in _rrf_mset_compares(probe)]
    check("結構檢查本身:直接比、先存進變數(含傳給別的函式)再比都抓得到;入口自己與無關的集合不算", got == ["a", "_judge"], str(got))
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    raw = _rrf_mset_compares(src)
    check("結構:scripts/lumos 除了入口,沒有拿名字比測試方法集合的寫法(直接比或先存進變數再比;一律呼叫 _test_ref_hit——又有人自己比這條會紅)",
          not raw and src.count("_test_ref_hit(") >= 10, f"{raw};呼叫 {src.count('_test_ref_hit(')} 處")
    print("  ✓ t_test_ref_hit_cs_dotted")


def t_spec_gate_push_cs_dotted_binding():
    """[實跑毛病 1] 推送前規格閘:留痕裡綁成 `類別.方法` 的 C# 測試要真的跑(假的測試指令被叫到、收到的名字就是綁定名),跑綠放行、跑紅才擋。
    判準來源:實跑報告第七節第 1 條——B31 四支全判紅、4.7 秒、墊片零次被呼叫(B31b);改成只寫方法名的對照組被叫 4 次全綠(B31c)。
    應抓到的錯:整串拿去比測試方法集合 → 判懸空、不跑就說紅;為了過關改成不跑就放行(真紅那一格會抓到)。"""
    base, d, kg = _rrf_cs_repo(tests=("M5", "M7"))
    try:
        _sg_plan2(kg, "甲", ["- [S1] 結帳應收一成服務費 [test:PayTests.M5]", "- [S2] 外帶應不收服務費 [test:Shop.Tests.PayTests.M7]"])
        red = {"PayTests.M5": _rrf_red(), "Shop.Tests.PayTests.M7": _rrf_red(name="M7")}
        r, called = _rrf_run(d, kg, red, "spec-gate", "Projects/甲_計劃")
        check("★前置★ 實作前兩支都紅(測試真的跑了、失敗):規格閘放行並留痕", r.returncode == 0 and len(_sg_records(kg)) == 1
              and sorted(called) == ["PayTests.M5", "Shop.Tests.PayTests.M7"], f"{called}\n{r.stdout[-800:]}{r.stderr[-300:]}")
        _sg_commit(d, "plan")
        rng = f"{_rrf_first(d)}..HEAD"
        green = {"PayTests.M5": _rrf_green(), "Shop.Tests.PayTests.M7": _rrf_green(name="M7")}
        r, called = _rrf_run(d, kg, green, "spec-gate", "--push-check", rng, "--repo", str(d))
        check("推送前規格閘:綁成 `類別.方法` 的兩支真的被跑(假指令收到的名字就是綁定名)",
              sorted(called) == ["PayTests.M5", "Shop.Tests.PayTests.M7"], f"{called}\n{r.stdout[-800:]}")
        check("推送前規格閘:兩支都綠 → 放行(rc0、印全綠、不說懸空也不說紅)",
              r.returncode == 0 and "全綠" in r.stdout and "懸空" not in r.stdout and ":紅" not in r.stdout, r.stdout[-800:] + r.stderr[-300:])
        r, called = _rrf_run(d, kg, {**green, "PayTests.M5": _rrf_red()}, "spec-gate", "--push-check", rng, "--repo", str(d))
        check("對照:其中一支真的紅 → 照擋(rc1、點名那一支是紅;不是因為沒跑)",
              r.returncode == 1 and "PayTests.M5:紅" in r.stdout and "PayTests.M5" in called, f"{called}\n{r.stdout[-800:]}")
    finally:
        _ck_cleanup(base)
    print("  ✓ t_spec_gate_push_cs_dotted_binding")


def t_spec_gate_push_cs_dotted_cfg_gone():
    """[代碼審 r2 c1] 推送前規格閘「設定從多平台改回單平台」那道,預設平台是 C# 時:留痕裡帶「平台:」前綴的名字(`csharp:PayTests.M5`、`csharp:M5`、
    `jvm:fee_jvm`)身分格式已經換了,不猜是哪一支——照擋、訊息講設定改回單平台、一支都不跑、不記逃逸;不帶冒號的 `PayTests.M5` 不算,照跑、綠就放行。
    判準來源:這道擋法原本的規定(不靠猜;t_spec_gate_multiplatform 的 S3 只驗了 Kotlin);代碼審 r2 正確性席 c1 的重現
    (入口對 `csharp:PayTests.M5` 用最後一個點取到 M5、判成存在)。
    應抓到的錯:C# 的 `平台:類別.方法` 被取方法段當成找得到(擋法與訊息不見、拿帶冒號的名字去跑);為了擋它連不帶冒號的 `類別.方法` 也擋掉。"""
    import json as _j
    for tests, gone in ((["csharp:PayTests.M5"], True), (["csharp:M5"], True), (["jvm:fee_jvm"], True),
                        (["PayTests.M5", "csharp:PayTests.M5"], True), (["PayTests.M5"], False)):
        base, d, kg = _rrf_cs_repo(tests=("M5",))
        try:
            _sg_plan2(kg, "甲", ["- [S1] 結帳應收一成服務費 [test:PayTests.M5]"])
            r, _c = _rrf_run(d, kg, {"*": _rrf_red()}, "spec-gate", "Projects/甲_計劃")
            log = kg.parent / ".canary-log.jsonl"
            rows = [_j.loads(ln) for ln in log.read_text(encoding="utf-8").splitlines() if ln.strip()]
            check(f"★前置★ {tests}:單平台 C# 的留痕記成 PayTests.M5", r.returncode == 0 and [x.get("tests") for x in rows if x.get("kind") == "spec-gate"] == [["PayTests.M5"]],
                  r.stdout[-400:])
            for x in rows:     # 把留痕改成多平台時期會寫的樣子(名字帶平台前綴),其餘欄位不動
                if x.get("kind") == "spec-gate":
                    x["tests"] = tests
            log.write_text("".join(_j.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
            _sg_commit(d, "plan")
            r, called = _rrf_run(d, kg, {"*": _rrf_green()}, "spec-gate", "--push-check", f"{_rrf_first(d)}..HEAD", "--repo", str(d))
            esc = d / "docs" / ".escape-log.jsonl"
            if gone:
                check(f"{tests}:照擋(rc1)、講設定改回單平台並點名帶冒號的那幾支、一支都不跑、不記逃逸",
                      r.returncode == 1 and "設定從多平台改回單平台" in r.stdout and all(n in r.stdout for n in tests if ":" in n)
                      and called == [] and not esc.exists(), f"rc={r.returncode} called={called} esc={esc.exists()}\n{r.stdout[-700:]}")
            else:
                check(f"{tests}:不帶冒號的 `類別.方法` 不算設定改過——照跑、綠就放行",
                      r.returncode == 0 and called == ["PayTests.M5"] and "改回單平台" not in r.stdout, f"rc={r.returncode} called={called}\n{r.stdout[-700:]}")
        finally:
            _ck_cleanup(base)
    print("  ✓ t_spec_gate_push_cs_dotted_cfg_gone")


def t_spec_gate_regress_cs_dotted_binding():
    """[實跑毛病 1] 規格閘的相依回歸:計劃連到的 Systems 節點,合約綁成 `類別.方法` 的 C# 測試要真的跑、綠就算一支綠;
    方法段在程式裡找不到的才是懸空。判準來源:同 t_spec_gate_push_cs_dotted_binding(同一種整串比,相依回歸那條路)。
    應抓到的錯:相依回歸把 `類別.方法` 判懸空 → 不跑、整個規格閘擋下。"""
    base, d, kg = _rrf_cs_repo(tests=("M5", "M7"), invariants=("PayTests.M5",))
    try:
        _sg_plan2(kg, "甲", ["- [S1] 外帶應不收服務費 [test:PayTests.M7]"], fm="lands_in:\n  - Systems/Pay\n")
        beh = {"PayTests.M7": _rrf_red(name="M7"), "PayTests.M5": _rrf_green()}
        r, called = _rrf_run(d, kg, beh, "spec-gate", "Projects/甲_計劃")
        check("相依回歸:合約綁的 `PayTests.M5` 真的被跑", "PayTests.M5" in called, f"{called}\n{r.stdout[-1000:]}")
        check("相依回歸:那一支綠 → 規格閘不因為它擋下(rc0、匯總寫相依回歸 1 支綠、不說懸空)",
              r.returncode == 0 and "相依回歸 1 支綠" in r.stdout and "懸空" not in r.stdout, r.stdout[-1000:] + r.stderr[-300:])
    finally:
        _ck_cleanup(base)
    base, d, kg = _rrf_cs_repo(tests=("M5", "M7"), invariants=("PayTests.Nope",))
    try:
        _sg_plan2(kg, "甲", ["- [S1] 外帶應不收服務費 [test:PayTests.M7]"], fm="lands_in:\n  - Systems/Pay\n")
        r, called = _rrf_run(d, kg, {"PayTests.M7": _rrf_red(name="M7")}, "spec-gate", "Projects/甲_計劃")
        check("對照:合約綁的方法段在程式裡找不到 → 相依回歸照擋(rc1、說懸空、沒跑那一支)",
              r.returncode == 1 and "懸空" in r.stdout and "PayTests.Nope" not in called, f"{called}\n{r.stdout[-800:]}")
    finally:
        _ck_cleanup(base)
    print("  ✓ t_spec_gate_regress_cs_dotted_binding")


def t_doctor_check_t_cs_dotted_binding():
    """[實跑毛病 1] 健檢的合約綁定檢查(Check T)與條款綁定的逐筆分辨:C# 合約綁成 `類別.方法`、方法段是真的測試 → 不報懸空;方法段找不到的照報。
    條款同時綁一支 `類別.方法`(真的)與一支只被程式提到、不是測試的名字 → 狀態照那支不真的判(mentioned),不被前一支拖成懸空。
    判準來源:同 t_test_ref_hit_cs_dotted;應抓到的錯:Check T 或 clause_bindings 的逐筆分辨整串比。"""
    base, d, kg = _rrf_cs_repo(tests=("M5",), invariants=("PayTests.M5", "PayTests.Nope"))
    try:
        r = run(kg, "doctor")
        out = r.stdout + r.stderr
        check("Check T:`PayTests.M5`(方法段是真的測試)不報找不到", "[test:PayTests.M5] 在程式碼中找不到" not in out, out[-1500:])
        check("對照:`PayTests.Nope` 照報找不到(懸空)", "[test:PayTests.Nope] 在程式碼中找不到" in out, out[-1500:])
        m = _load_lumos_inproc()
        _fs_write(d, "src/Pay/Helper.cs", "public static class Helper { public static int NotATest() => 1; }\n")
        _pd, split, default, methods_for, hay_for, _loose = m._platform_test_index(d)
        rows = m.clause_bindings("- [S1] 結帳應收一成服務費 [test:PayTests.M5] [test:NotATest]\n", split, default, methods_for, hay_for)
        check("條款綁一支真的 `類別.方法` 加一支只被提到的名字 → 狀態是 mentioned(不被真的那支拖成懸空)",
              len(rows) == 1 and rows[0]["state"] == "mentioned", str(rows))
    finally:
        _ck_cleanup(base)
    print("  ✓ t_doctor_check_t_cs_dotted_binding")


def t_dispositions_test_anchor_cs_dotted():
    """[實跑毛病 1] 表態閘 satisfied 的 test: 錨點:C# 綁成 `類別.方法`、方法段是真的測試 → 過(工作樹那一道認得;推送版本那一道拿方法段去找);
    方法段找不到 → 不過。判準來源:同 t_test_ref_hit_cs_dotted;應抓到的錯:整串比 → 明明有那支測試卻說掃不到;或推送版本那一道拿整串去找。"""
    base, d, _kg = _rrf_cs_repo(tests=("M5",))
    try:
        m = _load_lumos_inproc()
        pidx = m._platform_test_index(d)
        tip = subprocess.run(["git", "-C", str(d), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        check("只查工作樹:`test:PayTests.M5` → 過", m._dispositions_check_test(d, None, "test:PayTests.M5", pidx) == (True, ""),
              str(m._dispositions_check_test(d, None, "test:PayTests.M5", pidx)))
        check("帶推送版本:`test:PayTests.M5` → 過(到那個版本找的是方法段)", m._dispositions_check_test(d, tip, "test:PayTests.M5", pidx) == (True, ""),
              str(m._dispositions_check_test(d, tip, "test:PayTests.M5", pidx)))
        ok, msg = m._dispositions_check_test(d, tip, "test:PayTests.Nope", pidx)
        check("對照:方法段找不到 → 不過、訊息點名", ok is False and "PayTests.Nope" in msg, f"{ok} {msg}")
    finally:
        _ck_cleanup(base)
    print("  ✓ t_dispositions_test_anchor_cs_dotted")


def t_archive_live_guard_cs_dotted():
    """[實跑毛病 1] 歸檔的活守衛護欄:合約綁成 `類別.方法`、那支測試還在 → 提到這個綁定名的舊驗證紀錄保留不歸檔;方法段不在了的照舊歸檔。
    判準來源:t_archive_live_guard_protected 的同一套鋪設,只把綁定名換成 `類別.方法`;應抓到的錯:整串比 → 當成守衛已死、把還在跑綠的守衛證據歸檔。"""
    root = Path(tempfile.mkdtemp(prefix="gctl-rrf-arch-"))
    try:
        _fs_write(root, "Tests/GuardTests.cs", "public class GuardTests {\n  [Fact]\n  public void MyLiveGuard() { }\n}\n")
        vault = root / "docs" / "kg"
        for sub in ("Systems", "Verification", "MOC"):
            (vault / sub).mkdir(parents=True)
        _fs_write(vault, "MOC/idx.md", "---\ntype: moc\n---\n# idx\n")
        _fs_write(vault, "Systems/S.md", "---\ntype: system\nstatus: done\nsummary: |-\n"
                  "  KEY:★INVARIANT★ 某載重宣稱 [test:GuardTests.MyLiveGuard]\n  KEY:★INVARIANT★ 另一條 [test:GuardTests.GoneGuard]\n---\n# S\n")
        _fs_write(vault, "Verification/2020-01-01_guarded.md", "---\ntype: verification\nstatus: pass\ncreated: 2020-01-01\n"
                  "valid_under:\n  - GuardTests.MyLiveGuard\n---\n# guarded\n")
        _fs_write(vault, "Verification/2020-01-01_gone.md", "---\ntype: verification\nstatus: pass\ncreated: 2020-01-01\n"
                  "valid_under:\n  - GuardTests.GoneGuard\n---\n# gone\n")
        r = run(vault, "archive", "--days", "30", "--apply", expect_rc=0)
        check("活守衛護欄:綁成 `類別.方法` 而測試還在 → 提到它的驗證紀錄保留不歸檔",
              (vault / "Verification/2020-01-01_guarded.md").exists(), r.stdout[-600:])
        check("對照:方法段已經不在程式裡 → 照舊歸檔", (vault / "Verification/Archive/2020-01/2020-01-01_gone.md").exists(), r.stdout[-600:])
    finally:
        _ck_cleanup(root)
    print("  ✓ t_archive_live_guard_cs_dotted")


def t_run_no_result_judgement():
    """[實跑毛病 2] 「結束碼非 0 的那一次有沒有測試結果」的判法(_run_no_result)與說明(_run_no_result_why),逐格對:
    C# 看結果檔(借選擇點那批的 _choice_cs_no_result:一份可解析的結果檔都沒有、合計 0 筆、或全部被跳過 = 沒有結果);
    Python 看輸出裡數不數得出支數(_ran_count);其他測試格式判不出來 → 一律回 False(照舊當紅,不亂猜)。
    判準來源:實跑 B08(MSB1011、0.1 秒、結束碼 1、沒有結果檔);pytest 文件的結束碼表(1=有測試失敗;2、3、4、5=中斷、內部錯、用法錯、沒收集到)。
    應抓到的錯:沒結果檔也當紅、有失敗結果卻判成沒有結果、判不出來的格式被當成沒有結果、說明沒帶指令與結束碼與輸出尾巴。"""
    m = _load_lumos_inproc()
    nr = m._run_no_result
    empty = {"files": 0, "rows": [], "ran": 0, "skipped": 0, "limits": {}}
    failed = {"files": 1, "rows": [("Shop.Tests.PayTests", "M5", "Failed")], "ran": 1, "skipped": 0, "limits": {}}
    skipped = {"files": 1, "rows": [("Shop.Tests.PayTests", "M5", "NotExecuted")], "ran": 0, "skipped": 1, "limits": {}}
    over = {"files": 0, "rows": [], "ran": 0, "skipped": 0, "limits": {"單檔大小": 1}}
    check("C#:一份結果檔都沒有(MSB1011 那種)→ 沒有結果", nr("csharp-xunit", _RRF_MSB1011, empty) is True, "")
    check("C#:結果檔有一筆 Failed → 有結果(是真的紅)", nr("csharp-xunit", _RRF_FAILED_OUT, failed) is False, "")
    check("C#:結果全部是被跳過的 → 沒有結果", nr("csharp-xunit", "", skipped) is True, "")
    check("C#:結果檔超過上限沒讀 → 判不出來,不當成沒有結果", nr("csharp-xunit", "", over) is False, "")
    check("C#:沒讀結果檔(讀取配套不在、語言表沒有那一列)→ 判不出來,不當成沒有結果", nr("csharp-xunit", _RRF_MSB1011, None) is False, "")
    check("Python:pytest 用法錯(結束碼 4)的輸出數不出支數 → 沒有結果",
          nr("python", "ERROR: file or directory not found: tests/nope.py\n\nno tests ran in 0.00s\n", None) is True, "")
    check("Python:直譯器開不了檔(結束碼 2)→ 沒有結果",
          nr("python", "python3: can't open file '/x/tests/nope.py': [Errno 2] No such file or directory\n", None) is True, "")
    check("Python:pytest 有一支失敗 → 有結果", nr("python", "FAILED tests/test_x.py::t_red - assert False\n1 failed in 0.02s\n", None) is False, "")
    check("Python:unittest 跑了一支、失敗 → 有結果", nr("python", "Ran 1 test in 0.001s\n\nFAILED (failures=1)\n", None) is False, "")
    check("Python:本 repo 自家執行器印了案例數 → 有結果", nr("python", "lumos 測試(1 案例)\n0 passed, 1 failed\n", None) is False, "")
    for prof in ("kotlin-junit", "java-junit", "swift-xctest", "node-jest", "node-vitest", "dart", "playwright", None, "no-such-profile"):
        check(f"{prof}:這個測試格式判不出來 → False(照舊當紅)", nr(prof, "BUILD FAILED\n", None) is False, "")
    why = m._run_no_result_why("dotnet test --filter FullyQualifiedName~PayTests.M5", 1, "\x1b[31m" + _RRF_MSB1011 + "\x1b[0m\n\n")
    check("說明:以固定標記開頭、帶指令、結束碼、輸出最後幾行(去掉色碼),講明不是測試失敗",
          why.startswith(m._RUN_NO_RESULT_TAG) and "dotnet test --filter FullyQualifiedName~PayTests.M5" in why and "結束碼 1" in why
          and "error MSB1011" in why and "\x1b" not in why and "[31m" not in why and "[0m" not in why and "不算紅" in why, why)
    why = m._run_no_result_why("x", 2, "a\nb\nc\nd\ne\n")
    check("說明:輸出只帶最後 3 行", "c" in why.split("輸出最後幾行:")[1] and "b" not in why.split("輸出最後幾行:")[1], why)
    check("說明:沒有任何輸出 → 照實寫沒有輸出", "(沒有輸出)" in m._run_no_result_why("x", 2, ""), "")
    why = m._run_no_result_why(m._CS_SKELETON_AMBIG_RUN_CMD.replace("{method}", "M5"), 1, "MSBUILD : error MSB1009: Project file does not exist.")
    check("說明:指令還留著 init 骨架的方案檔佔位 → 多講一句要換掉", m._CS_SKELETON_PLACEHOLDER in why and "佔位" in why, why)
    print("  ✓ t_run_no_result_judgement")


def t_bound_tests_no_result_side_channel():
    """[實跑毛病 2] _run_bound_tests 的 noresult 旁路(掛在 tails 上,_BtTails):呼叫端帶了才填、才在結束碼非 0 時讀 C# 的結果檔;判定(red)與原因碼(exit-code)都不變
    ——合約測試閘傳一般的 dict 或不傳,行為與改動前相同(結束碼非 0 不讀結果檔,CSharp綁定測試讀結果檔_計劃 S6)。
    判準來源:同 t_run_no_result_judgement;應抓到的錯:把合約測試閘的判定改掉、沒要求也去讀結果檔、真的紅也被記成沒有結果、逾時被記成沒有結果。"""
    root = _bcs_repo(tests=("M5", "M7", "M9"))
    try:
        beh = {"M5": {"rc": 1, "out": _RRF_MSB1011}, "M7": {"rc": 1, "out": _RRF_FAILED_OUT, "trx": [[["Shop.Tests.PayTests", "M7", _BCS_F]]]},
               "M9": {"trx": [[["Shop.Tests.PayTests", "M9", _BCS_P]]]}}
        items = [("Systems/Pay.md", "csharp-xunit", b, "real") for b in ("M5", "M7", "M9")]
        tl = _load_lumos_inproc()._BtTails()
        reads, nores, reasons = [], tl.noresult, {}

        def spy(mm):
            real = mm._choice_trx_read
            mm._choice_trx_read = lambda dd: reads.append(1) or real(dd)
            try:
                return mm._run_bound_tests(Path(root), items, tails=tl, reasons=reasons)
            finally:
                mm._choice_trx_read = real
        (res, _rerr), _o, _e, _log = _bcs_inproc(root, spy, beh=beh)
        got = {r[2]: r[3] for r in res}
        check("帶 noresult:三支的判定照舊(紅、紅、綠)、C# 原因碼照舊 exit-code", got == {"M5": "red", "M7": "red", "M9": "green"}
              and {k[2]: v for k, v in reasons.items()} == {"M5": "exit-code", "M7": "exit-code"}, f"{got} {reasons}")
        check("帶 noresult:只有沒有結果檔的那一支被記(鍵是 (節點, 平台, 方法)、說明帶 MSB1011 那一行);真的紅那一支沒被記",
              list(nores) == [("Systems/Pay.md", "csharp-xunit", "M5")] and "MSB1011" in nores[("Systems/Pay.md", "csharp-xunit", "M5")], str(nores))
        check("帶 noresult:三次跑都讀了結果檔(結束碼非 0 的兩次也讀)", len(reads) == 3, str(len(reads)))
        reads.clear()

        def spy2(mm):
            real = mm._choice_trx_read
            mm._choice_trx_read = lambda dd: reads.append(1) or real(dd)
            try:
                return mm._run_bound_tests(Path(root), items, tails={})   # 一般的 dict:沒有 noresult 旁路
            finally:
                mm._choice_trx_read = real
        (res2, _rerr), _o, _e, _log = _bcs_inproc(root, spy2, beh=beh)
        check("不帶 noresult(合約測試閘):判定相同、結束碼非 0 的兩次不讀結果檔(只讀綠的那一次)",
              {r[2]: r[3] for r in res2} == got and len(reads) == 1, f"{[(r[2], r[3]) for r in res2]} reads={len(reads)}")
        tl2 = _load_lumos_inproc()._BtTails()
        nores2 = tl2.noresult
        (res3, _rerr), _o, _e, _log = _bcs_inproc(root, lambda mm: mm._run_bound_tests(Path(root), items[:1], tails=tl2),
                                                  beh={"M5": {"sleep": 3}}, env={"LUMOS_TEST_TIMEOUT": "1"})
        check("逾時那一次照舊是紅(超時),不記成沒有結果", res3[0][3] == "red" and "超時" in res3[0][4] and not nores2, f"{res3} {nores2}")
    finally:
        _ck_cleanup(root.parent)
    print("  ✓ t_bound_tests_no_result_side_channel")


def t_spec_gate_cs_broken_cmd_not_red():
    """[實跑毛病 2] C# 的測試指令根本跑不起來(MSB1011:根目錄兩支方案檔,結束碼 1、沒有任何結果檔)→ 規格閘不當成「紅」:
    印弱證據與原因(指令、結束碼、輸出最後幾行)、風險低計劃擋下(rc1)、不寫放行留痕;之後指令修好、測試已經綠 → 沒有留痕可用,照「實作後才跑」擋。
    對照:測試真的跑了而且失敗(結果檔有一筆 Failed)→ 照舊是紅、放行並留痕。
    判準來源:實跑 B07b(四條都紅、PASS、1.9 秒)、B08(MSB1011)、B09(指令改對後說「已有放行留痕」)。
    應抓到的錯:結束碼非 0 一律當紅;壞指令留下放行留痕;把真的紅也判成弱證據。"""
    base, d, kg = _rrf_cs_repo(tests=("M5",))
    try:
        _sg_plan2(kg, "甲", ["- [S1] 結帳應收一成服務費 [test:PayTests.M5]"])
        r, called = _rrf_run(d, kg, {"*": {"rc": 1, "out": _RRF_MSB1011}}, "spec-gate", "Projects/甲_計劃")
        check("壞指令:假指令有被叫到(不是沒跑)", called == ["PayTests.M5"], str(called))
        check("壞指令:那一條印成弱證據、不是紅;原因帶指令、結束碼與 MSB1011 那一行",
              "S1 弱證據(PayTests.M5" in r.stdout and "S1 紅(" not in r.stdout and "跑不出結果" in r.stdout and "tests/run.py PayTests.M5" in r.stdout
              and "結束碼 1" in r.stdout and "error MSB1011" in r.stdout, r.stdout[-1200:] + r.stderr[-300:])
        check("壞指令:風險低計劃擋下(rc1、不印 PASS)、不寫放行留痕", r.returncode == 1 and "PASS" not in r.stdout and _sg_records(kg) == [],
              f"rc={r.returncode} records={len(_sg_records(kg))}\n{r.stdout[-600:]}")
        r, called = _rrf_run(d, kg, {"*": _rrf_green()}, "spec-gate", "Projects/甲_計劃")
        check("之後指令修好、測試已經綠:沒有留痕可用 → 照「實作後才跑」擋(rc1),不說已有放行留痕",
              r.returncode == 1 and "已有" not in r.stdout and "實作後才跑" in r.stdout and _sg_records(kg) == [], r.stdout[-800:])
        r, called = _rrf_run(d, kg, {"*": _rrf_red()}, "spec-gate", "Projects/甲_計劃")
        check("對照:測試真的跑了而且失敗(結果檔有一筆 Failed)→ 紅、PASS(風險低)、留痕一筆",
              r.returncode == 0 and "S1 紅(PayTests.M5" in r.stdout and "PASS(風險低)" in r.stdout and len(_sg_records(kg)) == 1, r.stdout[-800:])
        _sg_commit(d, "plan")
        r, called = _rrf_run(d, kg, {"*": {"rc": 1, "out": _RRF_MSB1011}}, "spec-gate", "--push-check", f"{_rrf_first(d)}..HEAD", "--repo", str(d))
        check("推送前規格閘:留痕在、這次指令跑不起來 → 照擋(rc1),原因講跑不出結果與 MSB1011、不講成「紅」",
              r.returncode == 1 and "跑不出結果" in r.stdout and "error MSB1011" in r.stdout and "PayTests.M5:紅" not in r.stdout, r.stdout[-1000:])
    finally:
        _ck_cleanup(base)
    print("  ✓ t_spec_gate_cs_broken_cmd_not_red")


def t_spec_gate_regress_cs_broken_cmd():
    """[實跑毛病 2] 相依回歸那條路:連到的節點的合約測試,指令跑不起來 → 講「跑不出結果…驗不了≠過」,不講成「紅——既有行為回歸」。照擋(rc1)。
    判準來源:同 t_spec_gate_cs_broken_cmd_not_red;應抓到的錯:相依回歸沒帶旁路、壞指令被講成既有行為回歸(叫人去查不存在的回歸)。"""
    base, d, kg = _rrf_cs_repo(tests=("M5", "M7"), invariants=("M5",))
    try:
        _sg_plan2(kg, "甲", ["- [S1] 外帶應不收服務費 [test:M7]"], fm="lands_in:\n  - Systems/Pay\n")
        r, called = _rrf_run(d, kg, {"M7": _rrf_red(name="M7"), "M5": {"rc": 1, "out": _RRF_MSB1011}}, "spec-gate", "Projects/甲_計劃")
        check("相依回歸:壞指令 → 擋下、原因是跑不出結果(帶 MSB1011)、不說既有行為回歸",
              r.returncode == 1 and "M5" in called and "跑不出結果" in r.stdout and "error MSB1011" in r.stdout and "既有行為回歸" not in r.stdout,
              f"{called}\n{r.stdout[-1000:]}")
        r, called = _rrf_run(d, kg, {"M7": _rrf_red(name="M7"), "M5": _rrf_red()}, "spec-gate", "Projects/甲_計劃")
        check("對照:合約測試真的失敗 → 照舊講紅、既有行為回歸", r.returncode == 1 and "既有行為回歸" in r.stdout, r.stdout[-800:])
    finally:
        _ck_cleanup(base)
    print("  ✓ t_spec_gate_regress_cs_broken_cmd")


def t_spec_gate_py_broken_cmd_not_red():
    """[實跑毛病 2] Python 專案同一種毛病:測試指令指到不存在的檔(直譯器結束碼 2、輸出數不出支數)→ 規格閘判弱證據、風險低擋下、不留痕。
    對照:假執行器印了案例數而且失敗 → 照舊是紅、放行。判準來源:同族掃描(規格閘原本「讀不出支數就只看結束碼」);
    應抓到的錯:只修 C# 那條路、Python 的壞指令照樣當紅留痕。"""
    _d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "rrfpy", run_cmd="python3 tests/nope.py {method}")
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_red]"])
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    check("Python 壞指令:弱證據、原因帶跑不出結果與指令,rc1、不留痕",
          r.returncode == 1 and "S1 弱證據(t_red" in r.stdout and "跑不出結果" in r.stdout and "tests/nope.py t_red" in r.stdout
          and "結束碼 2" in r.stdout and _sg_records(kg) == [], r.stdout[-1000:] + r.stderr[-300:])
    _d2, kg2 = _mk_spec_gate_repo(mkvault().parent.parent / "rrfpy2")
    _sg_plan2(kg2, "甲", ["- [S1] 系統應回 200 [test:t_red]"])
    r = run(kg2, "spec-gate", "Projects/甲_計劃")
    check("對照:測試真的跑了而且失敗 → 紅、PASS、留痕", r.returncode == 0 and "S1 紅(t_red" in r.stdout and len(_sg_records(kg2)) == 1, r.stdout[-800:])
    print("  ✓ t_spec_gate_py_broken_cmd_not_red")


_RRF_PY_TB = ('Traceback (most recent call last):\n  File "/x/tests/check.py", line 3, in <module>\n    t()\n    ~^^\n'
              '  File "/x/tests/check.py", line 2, in t\n    assert fee == 10\n           ^^^^^^^^^\n')
_RRF_PY_CHAIN = ('Traceback (most recent call last):\n  File "/x/tests/check.py", line 2, in <module>\n    assert False, "AssertionError in the middle"\n'
                 '           ^^^^^\nAssertionError: AssertionError in the middle\n\nDuring handling of the above exception, another exception occurred:\n\n'
                 'Traceback (most recent call last):\n  File "/x/tests/check.py", line 4, in <module>\n    import nope_mod\n')


def t_run_no_result_py_assertion_is_red():
    """[代碼審 r1 c1] Python 專案拿自訂的純斷言腳本當測試指令:斷言真的失敗時輸出只有直譯器印的 traceback、沒有任何摘要行(數不出支數),
    那是真的紅,不是「指令沒跑起來」。判法:去色碼後找最後一段從行首開始的 `Traceback (most recent call last):`,它後面第一行不縮排的就是例外那一行
    (`類別名: 訊息` 或只有類別名;訊息的續行與附註排在它後面),類別名是 AssertionError 才算有結果;匯入失敗、開不了檔、語法錯、其他例外照舊算沒有結果。
    判準來源:Python 文件 traceback 模組(標頭固定、例外訊息通常一行、後面接附註 https://docs.python.org/3/library/traceback.html)
    與 Python 3.14.6 實跑的輸出(有訊息、沒訊息、多行訊息、附註、連鎖例外、FORCE_COLOR=1 的色碼)。
    應抓到的錯:數不出支數一律當沒結果(真紅被降級);看到輸出裡任何地方有 AssertionError 字樣就當紅(中段的、訊息裡的、被別的例外蓋掉的);不去色碼。"""
    m = _load_lumos_inproc()
    nr, exc = m._run_no_result, m._py_uncaught_exc
    check("★前置★這幾份輸出本身數不出支數(不然測不到新判法)", all(m._ran_count("python", t)[0] is None for t in
          (_RRF_PY_TB + "AssertionError\n", _RRF_PY_TB + "AssertionError: 服務費應為 10\n", _RRF_PY_CHAIN + "ModuleNotFoundError: No module named 'nope_mod'\n")), "")
    check("斷言失敗、沒訊息 → 有結果(真紅)", nr("python", _RRF_PY_TB + "AssertionError\n", None) is False, "")
    check("斷言失敗、有訊息 → 有結果(真紅)", nr("python", _RRF_PY_TB + "AssertionError: 服務費應為 10\n", None) is False, "")
    check("斷言失敗、多行訊息與附註排在例外那一行後面 → 有結果(真紅)",
          nr("python", "前面印的東西\n" + _RRF_PY_TB + "AssertionError: 服務費應為一成\n第二行\nnote line\n", None) is False, "")
    color = ('Traceback (most recent call last):\n  File \x1b[35m"/x/tests/check.py"\x1b[0m, line \x1b[35m1\x1b[0m, in \x1b[35m<module>\x1b[0m\n'
             '    assert \x1b[1;31m1 == 2\x1b[0m\n           \x1b[1;31m^^^^^^\x1b[0m\n')
    check("斷言失敗、被色碼包住(FORCE_COLOR=1 的實際樣子),有訊息與沒訊息 → 有結果(真紅)",
          nr("python", color + "\x1b[1;35mAssertionError\x1b[0m: \x1b[35m服務費應為 10\x1b[0m\n", None) is False
          and nr("python", color + "\x1b[1;35mAssertionError\x1b[0m\n", None) is False, "")
    for name, tail in (("ImportError", _RRF_PY_TB + "ImportError: cannot import name 'fee' from 'shop'\n"),
                       ("ModuleNotFoundError", _RRF_PY_TB + "ModuleNotFoundError: No module named 'shop'\n"),
                       ("SyntaxError", '  File "/x/tests/check.py", line 1\n    assert (\n           ^\nSyntaxError: \'(\' was never closed\n'),
                       ("FileNotFoundError", _RRF_PY_TB + "FileNotFoundError: [Errno 2] No such file or directory: 'data.json'\n"),
                       ("can't open file", "python3: can't open file '/x/tests/nope.py': [Errno 2] No such file or directory\n"),
                       ("空輸出", ""),
                       ("中段有斷言失敗、最後沒被攔下的是匯入失敗(連鎖例外)", _RRF_PY_CHAIN + "ModuleNotFoundError: No module named 'nope_mod'\n"),
                       ("訊息裡提到 AssertionError 的別種例外", _RRF_PY_TB + "RuntimeError: AssertionError was expected\n"),
                       ("類別名只是以 AssertionError 開頭", _RRF_PY_TB + "AssertionErrorish: x\n"),
                       ("沒有 traceback、只有一行 AssertionError 字樣(不是直譯器印的)", "AssertionError: 自己印的\n"),
                       ("標頭字樣只是夾在別的行裡(不是從行首開始的標頭)", "see Traceback (most recent call last): above\nAssertionError: 自己印的\n"),
                       ("例外那一行的類別名後面不是冒號也不是行尾", _RRF_PY_TB + "AssertionError was mentioned here\n"),
                       ("縮排的 traceback(別的工具轉印的,例 pytest 的 INTERNALERROR)", "INTERNALERROR> Traceback (most recent call last):\nINTERNALERROR> AssertionError\n")):
        check(f"{name} → 照舊沒有結果(弱證據)", nr("python", tail, None) is True, repr(tail[-80:]))
    check("已知限制:自訂例外(就算繼承 AssertionError,印出來是它自己的類別名)→ 照舊沒有結果", nr("python", _RRF_PY_TB + "E: x\n", None) is True, "")
    check("取例外類別名:最後一段 traceback 的例外那一行;沒有 traceback 回空字串",
          exc(_RRF_PY_CHAIN + "ModuleNotFoundError: No module named 'nope_mod'\n") == "ModuleNotFoundError" and exc(_RRF_PY_TB + "AssertionError\n") == "AssertionError"
          and exc(_RRF_PY_TB + "shop.errors.FeeError: x\n") == "shop.errors.FeeError" and exc("") == "" and exc(_RRF_PY_TB) == "", "")
    check("別的測試格式不看 Python 的 traceback(C# 照舊看結果檔)",
          nr("csharp-xunit", _RRF_PY_TB + "AssertionError\n", {"files": 0, "rows": [], "ran": 0, "skipped": 0, "limits": {}}) is True, "")
    print("  ✓ t_run_no_result_py_assertion_is_red")


# 測試沒跑或跑壞時輸出講原因 S1、S2 共用的 Gradle 輸出樣本(結構照 2026-12-16、12-19 多模組實驗專案實跑的原文;任務名、測試名換成假的)
_OWR_TRY = ("\n* Try:\n> Run with --stacktrace option to get the stack trace.\n> Run with --info or --debug option to get more log output.\n"
            "> Run with --scan to get full insights.\n> Get more help at https://help.gradle.org.\n\n"
            "Deprecated Gradle features were used in this build, making it incompatible with Gradle 9.0.\n\nBUILD FAILED in 3s\n"
            "12 actionable tasks: 3 executed, 9 up-to-date\n")
_OWR_NTF_LINE = "No tests found for given includes: [*clampCaps](--tests filter)"
_OWR_NTF = ("> Task :feature:checkout:testDebugUnitTest FAILED\n\nFAILURE: Build failed with an exception.\n\n* What went wrong:\n"
            "Execution failed for task ':feature:checkout:testDebugUnitTest'.\n> " + _OWR_NTF_LINE + "\n" + _OWR_TRY)
_OWR_UNKNOWN = ("FAILURE: Build failed with an exception.\n\n* What went wrong:\nProblem configuring task :feature:checkout:test from command line.\n"
                "> Unknown command-line option '--tests'.\n" + _OWR_TRY)
_OWR_ASSERT = ("> Task :core:money:testDebugUnitTest\n\nCartTest > clampCaps FAILED\n    java.lang.AssertionError at CartTest.kt:12\n\n"
               "1 test completed, 1 failed\n\n> Task :core:money:testDebugUnitTest FAILED\n\nFAILURE: Build failed with an exception.\n\n"
               "* What went wrong:\nExecution failed for task ':core:money:testDebugUnitTest'.\n> There were failing tests.\n" + _OWR_TRY)


def _owr_repo(outs, profile="kotlin-junit"):
    """小專案:測試指令是 python3 emit.py {method},照測試名印 outs[名] 的內容、回結束碼 1 → (專案根, 清掉用的上層資料夾)。"""
    import json as _j
    top = _mc_tmp("owr")
    proj = top / "proj"
    (proj / ".lumos").mkdir(parents=True)
    (proj / "outs").mkdir()
    for name, text in outs.items():
        (proj / "outs" / name).write_bytes(text.encode("utf-8"))
    (proj / "emit.py").write_text("import sys\nsys.stdout.write(open('outs/' + sys.argv[1], encoding='utf-8').read())\nsys.exit(1)\n", encoding="utf-8")
    (proj / ".lumos" / "config.json").write_text(_j.dumps({"platforms": {"android": {
        "profile": profile, "root": ".", "run_cmd": "python3 emit.py {method}"}}}), encoding="utf-8")
    return proj, top


def t_bound_tests_red_why_excerpt():
    """[測試沒跑或跑壞時輸出講原因 S1] 合約測試閘判紅時的說明欄(_run_bound_tests 結果第 5 格):單獨一行、以「rc=<結束碼> 」開頭,
    接 _kill_fail_why 的開頭段(Gradle 篩選對不到那一行、任務不收 --tests 的改法,有才有)與內文段(挑出的關鍵行,後面補輸出最後 120 字);
    先去色碼;空輸出寫「(沒有輸出)」;整串(rc= 之後)不超過 600 字。_kill_base_red_hint 只接開頭段。
    判準來源:計劃預期值表 S1 各列(模組指令表問題單第 12 點、不翻譯那篇問題單〈什麼條件算修好〉、設計審 r1 邊界席實跑的 Go 輸出、色碼、空輸出)。
    應抓到的錯:照舊只取尾端 120 字(篩選對不到那句在 120 字外看不到)、摘錄多行沒壓成一行(推送掛鉤逐行轉印會丟)、沒去色碼(那一行被色碼夾住認不到)、
    挑行規則挑到雜訊就不補結尾(Go 的失敗看不到)、前面雜訊行多時把篩選對不到那句擠出上限、空輸出只剩「rc=1 」、沒有上限。"""
    m = _load_lumos_inproc()
    ansi = _OWR_NTF.replace("* What went wrong:", "\x1b[1m* What went wrong:\x1b[22m").replace("> " + _OWR_NTF_LINE, "\x1b[31m> " + _OWR_NTF_LINE + "\x1b[39m")
    outs = {"ntf": _OWR_NTF, "unk": _OWR_UNKNOWN, "asrt": _OWR_ASSERT, "noise": "e: warning: x\n" * 200 + _OWR_NTF, "ansi": ansi,
            "go": "error: retry connecting\n--- FAIL: TestA (0.00s)\nFAIL pkg\n", "empty": "", "huge": ("e: " + "z" * 300 + "\n") * 400 + "the end\n"}
    check("★前置★篩選對不到那一行在輸出最後 120 字之外", _OWR_NTF_LINE not in _OWR_NTF[-120:] and len(_OWR_NTF.split(_OWR_NTF_LINE)[1]) > 300, "")
    proj, top = _owr_repo(outs)
    try:
        res, err = _mc_quiet(m._run_bound_tests, proj, [("N", "android", k, "real") for k in outs])[0]
        got = {r[2]: (r[3], r[4]) for r in res or []}
        check("每一支都判紅", err is None and all(v == "red" for v, _d in got.values()) and len(got) == len(outs), f"{err} {res}")
        d = {k: dd for k, (_v, dd) in got.items()}
        for k, dd in d.items():
            check(f"{k}:說明欄以「rc=1 」開頭、沒有換行、沒有 ESC、rc= 之後不超過 600 字",
                  dd.startswith("rc=1 ") and "\n" not in dd and "\r" not in dd and "\x1b" not in dd and len(dd) - len("rc=1 ") <= 600, repr(dd[:200]) + f" len={len(dd)}")
        check("篩選對不到那句在尾端 120 字外 → 說明欄看得到", _OWR_NTF_LINE in d["ntf"], d["ntf"])
        check("篩選對不到那一行排在說明欄最前面(修正關卡截 100 字、相依回歸截 80 字也看得到)", d["ntf"][len("rc=1 "):].startswith("No tests found for given includes"), d["ntf"])
        check("任務不收 --tests → 含改法", "改成帶變體的單元測試任務" in d["unk"], d["unk"])
        check("一般斷言失敗 → 含那一行測試名、不含改法", "CartTest > clampCaps FAILED" in d["asrt"] and "改成帶變體" not in d["asrt"]
              and "No tests found" not in d["asrt"], d["asrt"])
        check("前面 200 行 e: 雜訊 → 篩選對不到那句照樣看得到", _OWR_NTF_LINE in d["noise"], d["noise"])
        check("被色碼夾住 → 認得到那一行、不帶 ESC", _OWR_NTF_LINE in d["ansi"], repr(d["ansi"]))
        check("挑行規則挑到雜訊(Go)→ 後面補了結尾,看得到 FAIL pkg", "FAIL pkg" in d["go"] and "--- FAIL: TestA" in d["go"], d["go"])
        check("空輸出 → rc=1 (沒有輸出)", d["empty"] == "rc=1 (沒有輸出)", repr(d["empty"]))
        check("很大的輸出 → 上限內、結尾還在", "the end" in d["huge"], d["huge"][-80:])
    finally:
        _mc_cleanup(top)
    det, ex = m._kill_base_red_hint("基準不綠", "摘錄", _OWR_NTF)
    check("殺傷力基準不綠:說明欄只接開頭段(篩選對不到那一行),不接整段內文", det.startswith("基準不綠;") and _OWR_NTF_LINE in det and "BUILD FAILED" not in det, det)
    check("殺傷力基準不綠:沒有 Gradle 那兩種句子時兩欄原樣回", m._kill_base_red_hint("基準不綠", "摘錄", _OWR_ASSERT) == ("基準不綠", "摘錄"), "")
    print("  ✓ t_bound_tests_red_why_excerpt")


def t_bound_tests_module_table_error_says_truth():
    """[測試沒跑或跑壞時輸出講原因 S6] 合約測試閘證不出跑過、原因有模組指令表時:整個平台的表讀不了或寫錯(module_cmds_error)講
    「模組指令表有錯,<平台> 的綁定測試一支都沒跑(N 支)」;只影響個別測試(同名一半表內一半表外等)講「模組指令表對不上 N 支綁定測試,這幾支沒跑」;
    原因欄開頭「無法確認測試真的跑過」不動,表錯那句排第一;回傳多 module_cmds_unproven {平台: {platform|tests: 支數}};
    手動 lumos bound-tests 的開頭換成那一句、不說「跑完回成功」;治理帳 unfilterable 那筆的硬擋欄在會擋時記真、只提醒時記假(不限表有錯)。
    判準來源:計劃預期值表 S6(模組指令表問題單第 11 點)。
    應抓到的錯:個別測試的表錯也說「一支都沒跑」、支數算錯、手動指令照舊說跑完回成功、硬擋欄寫死成假、只有表錯時才記真。"""
    import json as _j
    m = _load_lumos_module()
    tops = []
    try:
        proj, kg, ctl = _mc_repo(tag="owr6", notes={"Systems/Pay.md": _mc_pay_note("moneyOnly", "moneyTwo", "appOnly")})
        tops.append(proj.parent)
        _mc_touch_money(proj)
        gov = kg.parent / ".governance-log.jsonl"

        def touch(tag):   # 每次改不同內容,範圍 HEAD~1..HEAD 才真的碰到金額模組(_mc_touch_money 寫固定內容,第二次沒有差異)
            (proj / _MC_MONEY_KT).write_text(f"val FREE = 100 >= 99\nval FEE = 7\n// {tag}\n", encoding="utf-8")
            _kr_commit(proj, tag)

        def last_bt():
            rows = [_j.loads(x) for x in gov.read_text(encoding="utf-8").splitlines() if x.strip()] if gov.exists() else []
            rows = [r for r in rows if r.get("gate") == "bound-tests"]
            return rows[-1] if rows else {}
        _mc_set_cfg(proj, _mc_run_cfg(table=_mc_run_table(**{":bad": _mc_cmd("money")})))
        v = _mc_quiet(m._bound_tests_check, proj, "HEAD~1..HEAD")[0]
        check("整平台表錯、會擋:原因開頭照舊、接著講 android 一支都沒跑(3 支)", v["status"] == "unfilterable" and v["reason"].startswith("無法確認測試真的跑過:模組指令表有錯")
              and "android 的綁定測試一支都沒跑(3 支)" in v["reason"], v.get("reason", "")[:400])
        check("整平台表錯:回傳帶支數", v.get("module_cmds_unproven") == {"android": {"platform": 3}}, str(v.get("module_cmds_unproven")))
        check("整平台表錯、會擋:帳上硬擋欄為真", last_bt().get("kind") == "unfilterable" and last_bt().get("hard") is True, str(last_bt()))
        _rc, out, err = _mc_quiet(m.cmd_bound_tests, "HEAD~1..HEAD", repo=str(proj))
        check("手動指令:開頭講表有錯、不說跑完回成功、擋下", _rc == 1 and "模組指令表有錯" in err and "跑完回成功" not in err, err[-600:])
        v = _mc_quiet(m._bound_tests_check, proj, "HEAD~1..HEAD", advisory=True)[0]
        check("整平台表錯、只提醒:帳上硬擋欄為假", v["status"] == "unfilterable" and last_bt().get("hard") is False, str(last_bt()))
        _mc_set_cfg(proj, _mc_run_cfg())
        (kg / "Systems" / "Pay.md").write_text(_mc_pay_note("moneyOnly", "zeroIsRejected"), encoding="utf-8")
        _kr_commit(proj, "notes")
        touch("t2")
        v = _mc_quiet(m._bound_tests_check, proj, "HEAD~1..HEAD")[0]
        check("只有 zeroIsRejected 一半表內一半表外:講對不上 1 支、不說一支都沒跑", v["status"] == "unfilterable" and "模組指令表對不上 1 支綁定測試" in v["reason"]
              and "一支都沒跑" not in v["reason"], v.get("reason", "")[:400])
        check("個別表錯:回傳帶支數", v.get("module_cmds_unproven") == {"android": {"tests": 1}}, str(v.get("module_cmds_unproven")))
        _mc_set_cfg(proj, _mc_run_cfg(table=_mc_run_table(**{"core/money": _mc_cmd("moneyc")})))   # 換一條沒探過的指令(過濾探針的結果有快取)
        _mc_flag(ctl, "LOOSE", "moneyc")
        (kg / "Systems" / "Pay.md").write_text(_mc_pay_note("moneyOnly"), encoding="utf-8")
        _kr_commit(proj, "notes2")
        touch("t3")
        v = _mc_quiet(m._bound_tests_check, proj, "HEAD~1..HEAD")[0]
        check("不是表的問題(指令對不存在的名字也回成功)、會擋:原因不提模組指令表、帳上硬擋欄為真",
              v["status"] == "unfilterable" and "模組指令表" not in v["reason"] and "module_cmds_unproven" not in v and last_bt().get("hard") is True,
              f"{v.get('reason', '')[:300]} {last_bt()}")
    finally:
        _mc_cleanup(*tops)
    print("  ✓ t_bound_tests_module_table_error_says_truth")


def t_bound_tests_report_module_cmd():
    """[測試沒跑或跑壞時輸出講原因 S5] 合約測試閘有模組指令表時講每支測試用哪個模組、哪條指令:回傳多 module_runs(每項 node、platform、method、module、cmd、verdict;
    同名測試在多個表內模組各一項)、治理帳多 modules(依模組分組的 {module, n})、手動 lumos bound-tests 與推送前彙總各印一行「受波及合約測試依模組:…」;
    module_runs 最多 50 項、超過記 module_runs_more,cmd 截 200 字;帳上一行超過 4096 位元組時 modules 跟 cs_items 同一套截;沒有表時回傳、帳、文字都照舊。
    判準來源:計劃預期值表 S5 兩列(模組指令表問題單第 10 點、手冊缺口問題單第 11 點)與〈範圍〉5。
    應抓到的錯:同名多模組只記最差那一項、模組或指令填錯、帳上沒分組或支數重複算、只有一處印那一行、沒有表時也多出欄位、上限沒截、帳超過一行上限。"""
    import json as _j
    m = _load_lumos_module()
    tops = []
    try:
        table = _mc_run_table(**{"feature/checkout/impl": _mc_cmd("chk")})
        proj, kg, ctl = _mc_repo(cfg=_mc_run_cfg(table=table), tag="owr5",
                                 notes={"Systems/Pay.md": _mc_pay_note("moneyOnly", "checkoutOnly", "zeroIsRejected")})
        tops.append(proj.parent)
        _mc_touch_money(proj)
        gov = kg.parent / ".governance-log.jsonl"

        def last_bt():
            rows = [_j.loads(x) for x in gov.read_text(encoding="utf-8").splitlines() if x.strip()] if gov.exists() else []
            rows = [r for r in rows if r.get("gate") == "bound-tests"]
            return rows[-1] if rows else {}
        v = _mc_quiet(m._bound_tests_check, proj, "HEAD~1..HEAD")[0]
        runs = v.get("module_runs") or []
        by = {}
        for r in runs:
            by.setdefault(r["method"], []).append((r["module"], r["cmd"], r["verdict"], r["node"], r["platform"]))
        check("綠、兩個模組各一支:moneyOnly 走 core/money 的指令、checkoutOnly 走 feature/checkout/impl 的指令", v["status"] == "green"
              and by.get("moneyOnly") == [("core/money", "python3 run.py money moneyOnly", "green", "Systems/Pay.md", "android")]
              and by.get("checkoutOnly") == [("feature/checkout/impl", "python3 run.py chk checkoutOnly", "green", "Systems/Pay.md", "android")], str(runs))
        check("同名 zeroIsRejected 在兩個表內模組:各記一項、各自的指令",
              sorted(by.get("zeroIsRejected") or []) == [("core/money", "python3 run.py money zeroIsRejected", "green", "Systems/Pay.md", "android"),
                                                         ("feature/checkout/impl", "python3 run.py chk zeroIsRejected", "green", "Systems/Pay.md", "android")], str(runs))
        check("沒超過上限:不帶 module_runs_more", "module_runs_more" not in v and len(runs) == 4, str(v.get("module_runs_more")))
        lab_m, lab_c = m._kill_gkey_label(("android", "core/money")), m._kill_gkey_label(("android", "feature/checkout/impl"))
        want = [{"module": lab_m, "n": 2}, {"module": lab_c, "n": 2}]
        check("帳上 modules 依模組分組、各 2 支", last_bt().get("kind") == "green" and last_bt().get("modules") == want, str(last_bt()))
        _rc, out, err = _mc_quiet(m.cmd_bound_tests, "HEAD~1..HEAD", repo=str(proj))
        lines = [x for x in out.splitlines() if x.startswith("受波及合約測試依模組:")]
        check("手動指令:說明那一行之後印一行、兩個模組都在", _rc == 0 and len(lines) == 1 and f"{lab_m} 2 支" in lines[0] and f"{lab_c} 2 支" in lines[0]
              and out.index("全綠") < out.index("受波及合約測試依模組:"), out)
        _r, out2, err2 = _mc_quiet(m._cl_say_bound, v, {}, False)
        check("推送前彙總:說明那一行之後印同一行", out2.count("受波及合約測試依模組:") == 1 and out2.index("受波及合約測試:") < out2.index("受波及合約測試依模組:")
              and lines[0] in out2, out2 + err2)
        _mc_flag(ctl, "FAIL", "chk")
        (proj / _MC_MONEY_KT).write_text("val FREE = 100 >= 99\nval FEE = 7\n// red\n", encoding="utf-8")
        _kr_commit(proj, "red")
        v = _mc_quiet(m._bound_tests_check, proj, "HEAD~1..HEAD")[0]
        zr = sorted((r["module"], r["verdict"]) for r in v.get("module_runs") or [] if r["method"] == "zeroIsRejected")
        check("紅:同名兩項各記自己的判定(不是都記最差那一項)", v["status"] == "red" and zr == [("core/money", "green"), ("feature/checkout/impl", "red")], str(zr))
        check("紅:帳上同樣帶 modules", last_bt().get("kind") == "red-blocked" and last_bt().get("modules") == want, str(last_bt()))
        _rc, out, err = _mc_quiet(m.cmd_bound_tests, "HEAD~1..HEAD", repo=str(proj))
        check("紅、手動指令:擋下那一句之後印那一行", _rc == 1 and err.count("受波及合約測試依模組:") == 1 and err.index("擋下") < err.index("受波及合約測試依模組:"), err)
        _r, out2, err2 = _mc_quiet(m._cl_say_bound, v, {}, True)
        check("紅、推送前彙總:印在標準錯誤、說明之後", err2.count("受波及合約測試依模組:") == 1 and err2.index("受波及合約測試:") < err2.index("受波及合約測試依模組:"), err2)
        # 證不出跑過:造一份閘的結果餵兩處印字(真造這個狀態要另一套夾具;兩處只讀回傳字典)
        fake = {"status": "unfilterable", "ran": 0, "red": [], "secs": 0.0, "calc_secs": 0.0, "advisory": False, "reason": "無法確認測試真的跑過:x",
                "non_cs_unproven": True, "modules": want}
        _r, out2, err2 = _mc_quiet(m._cl_say_bound, fake, {}, True)
        check("證不出跑過、推送前彙總:說明之後印那一行", err2.count("受波及合約測試依模組:") == 1 and err2.index("受波及合約測試:") < err2.index("受波及合約測試依模組:"), err2)
        keep = m._bound_tests_check
        m._bound_tests_check = lambda *a_, **k_: dict(fake)
        try:
            _rc, out, err = _mc_quiet(m.cmd_bound_tests, "HEAD~1..HEAD", repo=str(proj))
        finally:
            m._bound_tests_check = keep
        check("證不出跑過、手動指令:原因那一行之後印那一行", _rc == 1 and err.count("受波及合約測試依模組:") == 1 and err.index("無法確認") < err.index("受波及合約測試依模組:"), err)
        (ctl / "FAIL").unlink()
        _mc_set_cfg(proj, _mc_cfg(table=_MC_NONE, run_cmd=_mc_cmd("app")))
        (proj / _MC_MONEY_KT).write_text("val FREE = 100 >= 99\nval FEE = 7\n// none\n", encoding="utf-8")
        _kr_commit(proj, "none")
        v = _mc_quiet(m._bound_tests_check, proj, "HEAD~1..HEAD")[0]
        check("沒有模組指令表:回傳不帶 module_runs、modules,帳上也沒有", v["status"] == "green" and not ({"module_runs", "modules", "module_runs_more"} & set(v))
              and "modules" not in last_bt(), f"{sorted(v)} {last_bt()}")
        _rc, out, err = _mc_quiet(m.cmd_bound_tests, "HEAD~1..HEAD", repo=str(proj))
        _r, out2, err2 = _mc_quiet(m._cl_say_bound, v, {}, False)
        check("沒有模組指令表:兩處都不印那一行", "依模組" not in out + err + out2 + err2, out + err + out2 + err2)
        # 上限與截斷:直接餵 _bound_module_runs 與 _bound_tests_log
        res = [("N", "android", f"t{i}", "green", "", 0.0) for i in range(60)]
        mr = {("N", "android", f"t{i}"): [(f"mod{i % 30}", "x" * 300, "green")] for i in range(60)}
        got = m._bound_module_runs(res, mr)
        check("超過 50 項:截到 50、記 module_runs_more=10、指令截到 200 字以內",
              len(got["module_runs"]) == 50 and got.get("module_runs_more") == 10 and all(len(r["cmd"]) <= 201 for r in got["module_runs"])
              and len(got["modules"]) == 30, str(got.get("module_runs_more")))
        mods = [{"module": "平台 android 模組 " + "m" * 60 + str(i), "n": 1} for i in range(200)]
        m._bound_tests_log(proj, "green", [f"Node{i}" for i in range(40)], "x", extra={"modules": mods})
        raw = [x for x in gov.read_text(encoding="utf-8").splitlines() if x.strip()][-1]
        rec = _j.loads(raw)
        check("帳上一行超過上限:先截節點、再截 modules,記 modules_truncated、整行不超過 4096 位元組",
              len((raw + "\n").encode("utf-8")) <= 4096 and rec.get("modules_truncated") is True and len(rec["nodes"]) == m._BOUND_LOG_NODES_CAP
              and 0 < len(rec["modules"]) < 200 and len(mods) == 200, f"{len(raw.encode())} {len(rec.get('modules', []))}")
    finally:
        _mc_cleanup(*tops)
    print("  ✓ t_bound_tests_report_module_cmd")


def t_push_gates_say_one_line_each():
    """[測試沒跑或跑壞時輸出講原因 S7] 推送時三道安靜放行各講一句結論:合約測試閘沒真的跑(沒有合約、跳過、範圍算不出、整批延後)與部分延後時,
    推送前彙總(_cl_say_bound)印一行「受波及合約測試」開頭的說明,跳過與整批延後接閘回傳的原因;新增告警閘關掉時「提醒:新增告警閘:這次關掉沒檢查(原因)」、
    沒檔可查時「新增告警閘:這次改動沒有它要查的檔」、乾淨時照舊那一行;以上每一行都穿得過推送前掛鉤的放行轉印樣式(從掛鉤檔讀、用 grep -E 跑)。
    選擇點那一圈:生效日還沒到(沒被環境變數覆寫)、這次不要求(逐語言講原因)、改到的行沒有挑得出壞法的、要處置的行都已處置,各印一行「[spec-gate 推送前] 選擇點:」開頭。
    判準來源:計劃預期值表 S7 各列(手冊缺口問題單第 10 點)與〈範圍〉7。
    應抓到的錯:任一種狀態不印、跳過時沒帶使用者的說明、印了但被掛鉤吞掉(轉印樣式少了新增告警閘)、選擇點任一條放行路照舊不出聲。"""
    import re as _re
    import subprocess as _sp
    m = _load_lumos_module()
    hook = (Path(__file__).resolve().parent / "hooks" / "pre-push").read_text(encoding="utf-8")
    pat = _re.search(r"^_cl_ok_forward_re='([^']*)'$", hook, _re.M).group(1)

    def fwd(text):   # 掛鉤放行時轉印的行
        r = _sp.run(["grep", "-E", pat], input=text, capture_output=True, text=True)
        return r.stdout

    def say_bound(bt):
        _r, out, err = _mc_quiet(m._cl_say_bound, bt, {}, False)
        return out + err
    tops = []
    try:
        plain = ("---\ntype: system\nstatus: doing\nsummary: |-\n  FLOW:charge\n"
                 f"  DEP:`{_MC_MONEY_KT}`\n---\n# Pay\n主邏輯在 `{_MC_MONEY_KT}`。\n")
        proj, kg, ctl = _mc_repo(cfg=_mc_cfg(table=_MC_NONE, run_cmd=_mc_cmd("app", method=False)), tag="owr7", notes={"Systems/Pay.md": plain})
        tops.append(proj.parent)
        _mc_touch_money(proj)
        v = _mc_quiet(m._bound_tests_check, proj, "HEAD~1..HEAD")[0]
        txt = say_bound(v)
        check("沒有合約:一行「受波及合約測試:」開頭、講沒有合約,穿得過轉印", v["status"] == "no-contract" and txt.lstrip().startswith("受波及合約測試:")
              and m._BOUND_ZERO_REASONS["no-contract"] in txt and fwd(txt).strip() == txt.strip(), txt)
        v = _mc_quiet(m._bound_tests_check, proj, "HEAD~1..HEAD", skip=True, skip_note="外部 DB 不在 x")[0]
        txt = say_bound(v)
        check("帶說明跳過:講這次跳過並帶使用者的說明,穿得過轉印", v["status"] == "skipped" and "受波及合約測試:這次跳過" in txt and "外部 DB 不在 x" in txt
              and fwd(txt).strip() == txt.strip(), txt)
        txt = say_bound({"status": "skipped", "reason": "只跑新增告警與表態兩道,合約測試沒跑"})
        check("記通過前只跑兩道:接那一句,不講成使用者跳過的說明", "只跑新增告警與表態兩道" in txt and fwd(txt).strip() == txt.strip(), txt)
        (kg / "Systems" / "Pay.md").write_text(_mc_pay_note("moneyOnly"), encoding="utf-8")
        _kr_commit(proj, "contract")
        (proj / _MC_MONEY_KT).write_text("val FREE = 100 >= 99\nval FEE = 7\n// defer\n", encoding="utf-8")
        _kr_commit(proj, "defer")
        v = _mc_quiet(m._bound_tests_check, proj, "HEAD~1..HEAD", advisory=True)[0]
        txt = say_bound(v)
        check("整批延後:轉印出含「受波及合約測試」與「跳過」的一行", v["status"] == "whole-suite-deferred" and "受波及合約測試" in fwd(txt) and "跳過" in fwd(txt), txt)
        txt = say_bound({"status": "range-unavailable", "reason": "新分支首推,而且問不到主線 tip"})
        check("範圍算不出:講算不出、帶原因,穿得過轉印", "受波及合約測試:這次算不出" in txt and "問不到主線 tip" in txt and fwd(txt).strip() == txt.strip(), txt)
        # 部分延後:reason 照 _bound_tests_check 真的組法(全綠那句後面已經接「;另有 N 支沒跑——原因」);
        # 代碼審 r1 正確性席 F2:原本手寫的 reason 沒接這段,code-loop check 另印一行同樣的話就照綠、實際印兩遍
        for st, rs in (("green", "受波及合約測試 1 支全綠(跑 0.1s、算 0.0s)"), ("red", "受波及合約的測試沒過:N [app] 斷言失敗")):
            txt = say_bound({"status": st, "reason": rs + ";另有 2 支沒跑——平台 ios 沒設測試指令",
                             "not_run": ["N [ios:a]", "N [ios:b]"], "not_run_reason": "平台 ios 沒設測試指令"})
            check(f"部分延後({st}):講另有 2 支沒跑與原因,只講一次,穿得過轉印",
                  txt.count("另有 2 支沒跑——平台 ios 沒設測試指令") == 1 and "另有 2 支沒跑——平台 ios 沒設測試指令" in fwd(txt), txt)
    finally:
        _mc_cleanup(*tops)

    def say_lint(lv):
        _r, out, err = _mc_quiet(m._cl_say_lint_ok, lv)
        return out + err
    txt = say_lint({"status": "off", "reason": "環境變數 LUMOS_SKIP_LINT_NEW 有設,整道閘關掉"})
    check("新增告警閘關掉:「提醒:新增告警閘:這次關掉沒檢查」帶原因,穿得過轉印",
          txt.strip().startswith("提醒:新增告警閘:這次關掉沒檢查") and "LUMOS_SKIP_LINT_NEW" in txt and fwd(txt).strip() == txt.strip(), txt)
    txt = say_lint({"status": "no-files", "reason": "這次改動沒有要掃的程式碼檔或依賴宣告檔"})
    check("新增告警閘沒檔可查:一行結論,穿得過轉印", txt.strip() == "新增告警閘:這次改動沒有它要查的檔" and fwd(txt).strip() == txt.strip(), txt)
    txt = say_lint({"status": "clean", "ran": ["a"], "tools_ran": True})
    check("新增告警閘乾淨:既有那一行不改字、從此穿得過轉印", txt.strip().startswith("新增告警閘:沒有新增的告警(") and fwd(txt).strip() == txt.strip(), txt)

    # 選擇點:四條原本不出聲的放行路
    P = "[spec-gate 推送前] 選擇點:"
    keep = {k: getattr(m, k) for k in ("_choice_since", "_choice_today", "_choice_lang_live", "_choice_env_day", "_choice_push_switch",
                                         "_choice_push_range", "_choice_push_scan", "_choice_push_part_unverified", "_choice_push_files",
                                         "_choice_test_blobs", "_choice_push_segs", "_choice_push_judge", "_choice_push_stale_tests")}
    tops = []
    try:
        m._choice_since, m._choice_today = (lambda: "2099-01-01"), (lambda: "2026-12-19")
        m._choice_lang_live = lambda lang: False
        m._choice_env_day = lambda name: ""
        _r, out, err = _mc_quiet(m._choice_push_switch, ".")
        check("生效日還沒到、沒被環境變數覆寫:印一行講這一圈不跑", _r is False and out.strip() == f"{P}還沒到生效日(2099-01-01),這一圈不跑", out + err)
        for k in ("_choice_since", "_choice_today", "_choice_lang_live", "_choice_env_day"):
            setattr(m, k, keep[k])
        proj, kg, ctl = _mc_repo(tag="owr7c")
        tops.append(proj.parent)
        (proj / "prod.py").write_text("def clamp(n):\n    return n + 0\n", encoding="utf-8")
        _kr_commit(proj, "py only")
        import os as _os_e
        _old = {k: _os_e.environ.get(k) for k in ("LUMOS_CHOICE_SINCE", "LUMOS_CHOICE_SINCE_CSHARP")}
        _os_e.environ["LUMOS_CHOICE_SINCE"] = "2000-01-01"   # 執行器全域把生效日推到 9999 年,這一段要選擇點照跑
        _os_e.environ.pop("LUMOS_CHOICE_SINCE_CSHARP", None)
        try:
            _r, out, err = _mc_quiet(m._choice_push_judge_round, proj, "HEAD~1..HEAD", None, "push", {})
        finally:
            for k, v in _old.items():
                if v is None:
                    _os_e.environ.pop(k, None)
                else:
                    _os_e.environ[k] = v
        line = [x for x in out.splitlines() if x.startswith(P + "這次不用處置")]
        check("沒改到看得懂的正式碼:印一行逐語言講原因", _r == [] and len(line) == 1 and "Kotlin:改到的行沒有 Kotlin 正式碼" in line[0]
              and "C#:沒有宣告 C# 測試平台" in line[0], out + err)
        m._choice_push_switch = lambda rr: True
        m._choice_push_range = lambda rr, g, p: ("a..b", "b" * 40, "how")
        m._choice_push_part_unverified = lambda *a, **k: None
        m._choice_push_scan = lambda *a, **k: ("ok", ({"lines": [{"file": "A.kt", "line": 3, "status": "no_mutant"}], "unverified": []}, {}))
        _r, out, err = _mc_quiet(m._choice_push_judge_round, proj, "HEAD~1..HEAD", None, "push", {})
        check("改到的行沒有挑得出壞法的:印一行講不用處置", _r == [] and f"{P}改到的行沒有挑得出壞法的" in out, out + err)
        m._choice_push_files = lambda *a, **k: 1
        m._choice_test_blobs = lambda *a, **k: ({}, False)
        m._choice_push_segs = lambda *a, **k: {}
        m._choice_push_judge = lambda *a, **k: ({**{r: [] for r in m._CHOICE_PUSH_REASONS}, "存活·第3層": [], "不唯一": []}, [], 0)
        lines = [{"file": "A.kt", "line": 3, "status": "mutant"}, {"file": "A.kt", "line": 4, "status": "not_unique"}, {"file": "A.kt", "line": 5, "status": "no_mutant"}]
        _r, out, err = _mc_quiet(m._choice_push_verdict, proj, "b" * 40, "a..b", "how", {"lines": lines}, {"tests": [], "bound": {}, "pdata": {"platforms": {}}}, {}, set())
        check("要處置的行都已處置:印一行講 2 行都有處置、放行", _r == [] and f"{P}要處置的 2 行都有處置" in out, out + err)
        # 回報上限沒抽中的存活行不算「有處置」(代碼審 r1 正確性席 F1:10 行存活只抽 3 行,原本照樣講 10 行都有處置)
        _unp = dict(lines[0], fp="fpA3", decl="fun clamp", mutant={"row": "a < b → a <= b"})
        m._choice_push_judge = lambda *a, **k: ({**{r: [] for r in m._CHOICE_PUSH_REASONS}, "存活·第3層": [], "不唯一": []}, [_unp], 1)
        _r, out, err = _mc_quiet(m._choice_push_verdict, proj, "b" * 40, "a..b", "how", {"lines": lines}, {"tests": [], "bound": {}, "pdata": {"platforms": {}}}, {}, set())
        check("有沒抽中的存活行:「都有處置」那句只算要求處置的 1 行,不把沒抽中的算進去",
              _r == [] and "另有 1 行存活沒抽中" in out and f"{P}要處置的 1 行都有處置" in out and "要處置的 2 行" not in out, out + err)
    finally:
        for k, f in keep.items():
            setattr(m, k, f)
        _mc_cleanup(*tops)
    print("  ✓ t_push_gates_say_one_line_each")


def t_choice_kill_base_red_why_each_group():
    """[測試沒跑或跑壞時輸出講原因 S4] 選擇點基準不綠的原因依組各講一段(_choice_base_red_why):每段是「組名:原因」,原因取那一組第一支不綠測試的
    _kill_fail_why 開頭段,沒有就取內文段第一個不是標題(* What went wrong:、FAILURE:)的行;整串不超過給的字數;每組至少 60 字,組多到放不下時
    依組名排序放得下的前幾組,最後接「另有 N 組基準不綠,逐組看 lumos choice-points」。
    判準來源:計劃預期值表 S4(選擇點那篇問題單第 1、4 件:只取第一支、多組只看得到一組)。
    應抓到的錯:只取第一組、接成一串再截(後面的組全被截掉)、組多時超過上限、沒講還有幾組、取到「* What went wrong:」這種沒資訊的標題行。"""
    m = _load_lumos_inproc()
    f = m._choice_base_red_why
    money, chk = ("android", "core/money"), ("android", "feature/checkout")
    ex_money = "* What went wrong:\nTask 'testDebugUnitTst' not found in project ':core:money'.\n"
    ex_chk = "* What went wrong:\nExecution failed for task ':feature:checkout:testDebugUnitTest'.\n> " + _OWR_NTF_LINE + "\n"
    rows = {("android", "a"): {"verdict": "abort", "fail_excerpt": ex_money}, ("android", "b"): {"verdict": "abort", "fail_excerpt": ex_chk}}
    gk = {("android", "a"): money, ("android", "b"): chk}.get
    got = f([("android", "a"), ("android", "b")], rows, gk, 280)
    check("兩組各一段:組名與各自的原因都在,取到的不是標題行", m._kill_gkey_label(money) in got and m._kill_gkey_label(chk) in got
          and "Task 'testDebugUnitTst' not found" in got and _OWR_NTF_LINE in got and "What went wrong" not in got and len(got) <= 280, got)
    check("同一組兩支都不綠只講一次", f([("android", "a"), ("android", "c")], {**rows, ("android", "c"): rows[("android", "a")]},
                                    {("android", "a"): money, ("android", "c"): money}.get, 280).count("core/money") == 1, "")
    keys = [("android", f"t{i}") for i in range(8)]
    big_rows = {k: {"verdict": "abort", "fail_excerpt": f"e: 錯誤 {i} " + "x" * 800} for i, k in enumerate(keys)}
    big_gk = {k: ("android", f"mod{i}") for i, k in enumerate(keys)}.get
    got = f(keys, big_rows, big_gk, 280)
    check("八組各 800 字:不超過上限、放了前幾組、講另有幾組", len(got) <= 280 and "mod0" in got and "另有" in got and "組基準不綠" in got
          and "mod7" not in got, f"{len(got)} {got}")
    n_shown = sum(1 for i in range(8) if f"mod{i}" in got)
    check("八組時講的「另有 N 組」跟沒列出的組數相同", f"另有 {8 - n_shown} 組" in got, got)
    check("空摘錄 → 那一組寫(沒有輸出)", "(沒有輸出)" in f([("android", "a")], {("android", "a"): {"verdict": "abort"}}, gk, 280), "")
    print("  ✓ t_choice_kill_base_red_why_each_group")


def t_run_no_result_gradle():
    """[測試沒跑或跑壞時輸出講原因 S2] _run_no_result 對 Gradle 系平台(kotlin-junit、java-junit):輸出裡有「任務不收 --tests」那兩行、
    或去色碼與行首 > 後整行以「No tests found for given includes」開頭的一行,而且沒有任何逐支測試結果行(含「 > 」、以 FAILED/PASSED/SKIPPED 結尾)→ 真(沒跑起來);
    有逐支結果行、或不是 Gradle 系平台 → 照舊。規格閘逐支判定因此判 weak、原因帶那一行或改法;合約測試閘(不帶旁路)照舊判紅。
    判準來源:計劃預期值表 S2 各列;Gradle failOnNoMatchingTests 文件(篩選對不到等於一支都沒跑);pytest 把沒收集到與有失敗分成不同結束碼。
    應抓到的錯:放在 Python 分支前面(Python 斷言訊息印出這句被翻成沒跑起來)、用子字串比對、帶 --continue 時一紅一空被判成沒跑起來、
    原因只有最後 3 行(看不到那一句)、合約測試閘也跟著改判。"""
    m = _load_lumos_inproc()
    nr = m._run_no_result
    mixed = "CartTest > clampCaps FAILED\n    java.lang.AssertionError\n" + _OWR_NTF
    for prof in ("kotlin-junit", "java-junit"):
        check(f"{prof}:任務不收 --tests → 沒跑起來", nr(prof, _OWR_UNKNOWN, None) is True, "")
        check(f"{prof}:篩選對不到 → 沒跑起來", nr(prof, _OWR_NTF, None) is True, "")
        check(f"{prof}:篩選對不到被色碼夾住 → 沒跑起來", nr(prof, _OWR_NTF.replace("> No", "\x1b[31m> No").replace("filter)\n", "filter)\x1b[39m\n"), None) is True, "")
        check(f"{prof}:一般斷言失敗 → 照舊紅", nr(prof, _OWR_ASSERT, None) is False, "")
        check(f"{prof}:一個模組真的紅、另一個模組篩選對不到 → 照舊紅", nr(prof, mixed, None) is False, "")
        check(f"{prof}:有一支 PASSED、另一個模組篩選對不到 → 照舊紅", nr(prof, "CartTest > a PASSED\n" + _OWR_NTF, None) is False, "")
        check(f"{prof}:那句夾在別的行中間(不是整行)→ 照舊紅", nr(prof, "log: see No tests found for given includes: [x]\nBUILD FAILED\n", None) is False, "")
        check(f"{prof}:沒有那兩種句子 → 照舊紅", nr(prof, "BUILD FAILED\n", None) is False, "")
    check("Python:斷言訊息裡印出那一句、traceback 是 AssertionError → 照舊紅", nr("python", _RRF_PY_TB + "AssertionError: '> " + _OWR_NTF_LINE + "' != ''\n", None) is False, "")
    check("Python:輸出整行是那一句、但數得出支數 → 照舊紅", nr("python", "> " + _OWR_NTF_LINE + "\n1 failed in 0.02s\n", None) is False, "")
    for prof in ("swift-xctest", "node-jest", "dart", None):
        check(f"{prof}:不是 Gradle 系平台 → 照舊判不出來", nr(prof, _OWR_NTF, None) is False, "")
    why = m._run_no_result_why("./gradlew test --tests '*clampCaps'", 1, _OWR_NTF)
    check("說明:帶篩選對不到那一行(在最後 3 行之外也看得到)、講沒跑起來", why.startswith(m._RUN_NO_RESULT_TAG) and _OWR_NTF_LINE in why and "沒跑起來" in why, why)
    why = m._run_no_result_why("./gradlew test --tests '*clampCaps'", 1, _OWR_UNKNOWN)
    check("說明:任務不收 --tests 時帶改法", "改成帶變體的單元測試任務" in why, why)
    proj, top = _owr_repo({"ntf": _OWR_NTF, "unk": _OWR_UNKNOWN, "asrt": _OWR_ASSERT, "mixed": mixed})
    try:
        items = [("S1", "android", k, "real") for k in ("ntf", "unk", "asrt", "mixed")]
        rows, e = _mc_quiet(m._spec_gate_judge_items, proj, items, lambda p: "kotlin-junit", lambda p: None)[0]
        got = {r[2]: (r[3], r[4]) for r in rows or []}
        check("規格閘:篩選對不到 → weak,原因帶那一行", e is None and got["ntf"][0] == "weak" and _OWR_NTF_LINE in got["ntf"][1], str(got.get("ntf")))
        check("規格閘:任務不收 --tests → weak,原因帶沒跑起來與改法", got["unk"][0] == "weak" and "沒跑起來" in got["unk"][1] and "改成帶變體的單元測試任務" in got["unk"][1], str(got.get("unk")))
        check("規格閘:一般斷言失敗 → red(照舊)", got["asrt"][0] == "red", str(got.get("asrt")))
        check("規格閘:一紅一空的混合輸出 → red", got["mixed"][0] == "red", str(got.get("mixed")))
        res, err = _mc_quiet(m._run_bound_tests, proj, [("N", "android", "ntf", "real")])[0]
        check("合約測試閘(不帶旁路):篩選對不到照舊判紅,說明欄含那一句", err is None and res[0][3] == "red" and _OWR_NTF_LINE in res[0][4], str(res))
    finally:
        _mc_cleanup(top)
    # 說明的「輸出最後幾行」跟前段同一套去色碼(代碼審 r1 架構對齊席):游標移動、清行這類控制序列也剝掉,不留成跳脫字樣
    why = m._run_no_result_why("cmd x", 1, "BUILD FAILED\n\x1b[2K\x1b[1Gerror: boom here\n\x1b[31mlast line\x1b[0m\n")
    check("跑不出結果的說明:最後幾行剝掉清行、游標與顏色碼,文字留著", "error: boom here" in why and "last line" in why
          and "[2K" not in why and "[1G" not in why and "[31m" not in why and "\\u001b" not in why, why)
    print("  ✓ t_run_no_result_gradle")


def t_spec_gate_py_assert_script_is_red():
    """[代碼審 r1 c1] 整條路:Python 專案的測試指令是自訂的純斷言腳本(不印摘要行),斷言真的失敗(結束碼 1、輸出只有 traceback…AssertionError)
    → 規格閘照舊判紅、風險低放行並留痕(先紅後綠的紅);同一支腳本改成匯入不存在的模組 → 弱證據、擋下、不留痕。
    判準來源:代碼審 r1 正確性席 c1 的重現;應抓到的錯:數不出支數就一律降成弱證據(TDD 的紅過不了規格閘)、為了讓它紅連匯入失敗也當紅。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "rrfpya", run_cmd="python3 tests/check.py {method}")
    (d / "tests" / "check.py").write_text("def t_red():\n    assert 1 == 2, '服務費應為一成'\n\n\nt_red()\n", encoding="utf-8")
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_red]"])
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    check("純斷言腳本、斷言失敗:紅(不是弱證據)、PASS、留痕一筆",
          r.returncode == 0 and "S1 紅(t_red" in r.stdout and "S1 弱證據" not in r.stdout and "跑不出結果" not in r.stdout and len(_sg_records(kg)) == 1,
          r.stdout[-1000:] + r.stderr[-300:])
    d2, kg2 = _mk_spec_gate_repo(mkvault().parent.parent / "rrfpyb", run_cmd="python3 tests/check.py {method}")
    (d2 / "tests" / "check.py").write_text("import nope_mod_for_rrf\n\n\ndef t_red():\n    assert 1 == 2\n\n\nt_red()\n", encoding="utf-8")
    _sg_plan2(kg2, "甲", ["- [S1] 系統應回 200 [test:t_red]"])
    r = run(kg2, "spec-gate", "Projects/甲_計劃")
    check("對照:同一種腳本匯入失敗 → 弱證據、原因帶跑不出結果與 ModuleNotFoundError,rc1、不留痕",
          r.returncode == 1 and "S1 弱證據(t_red" in r.stdout and "跑不出結果" in r.stdout and "ModuleNotFoundError" in r.stdout and _sg_records(kg2) == [],
          r.stdout[-1000:] + r.stderr[-300:])
    print("  ✓ t_spec_gate_py_assert_script_is_red")


def _rrf_mset_compares(src, allow=("_test_ref_hit",)):
    """原始碼裡「拿東西比測試方法集合」的寫法 → [(函式名, 行號)]:`x in methods_for(…)`,以及先把 methods_for(…) 存進變數、再 `x in 那個變數`
    (變數名全檔收:集合常被當參數傳給別的函式再比,例 _NsTrJudge 的 _mset 存、_judge 比)。allow 裡的函式不算。"""
    import ast as _ast

    def is_mf(n):
        return isinstance(n, _ast.Call) and getattr(n.func, "id", getattr(n.func, "attr", "")) == "methods_for"
    tree = _ast.parse(src)
    names = {t.id for n in _ast.walk(tree) if isinstance(n, _ast.Assign) and is_mf(n.value) for t in n.targets if isinstance(t, _ast.Name)}
    bad = set()
    for fn in _ast.walk(tree):
        if not isinstance(fn, (_ast.FunctionDef, _ast.AsyncFunctionDef)) or fn.name in allow:
            continue
        for n in _ast.walk(fn):
            if isinstance(n, _ast.Compare) and any(isinstance(op, (_ast.In, _ast.NotIn)) and (is_mf(c) or getattr(c, "id", None) in names)
                                                  for op, c in zip(n.ops, n.comparators)):
                bad.add((fn.name, n.lineno))
    return sorted(bad, key=lambda b: b[1])


def _rrf_init(files):
    """暫存資料夾寫檔 → _init_config_skeleton → (設定, 印出的文字);讀完刪暫存資料夾。"""
    import contextlib
    import io
    import json as _j
    d = Path(tempfile.mkdtemp(prefix="gctl-rrf-init-"))
    try:
        for rel, txt in files.items():
            _fs_write(d, rel, txt)
        m = _load_lumos_inproc()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            m._init_config_skeleton(d)
        return _j.loads((d / ".lumos" / "config.json").read_text(encoding="utf-8")), out.getvalue()
    finally:
        _ksp_sh.rmtree(d, ignore_errors=True)


def t_init_csharp_ambiguous_solution():
    """[實跑毛病 2] lumos init 的 C# 預設測試指令:根目錄的方案檔與專案檔讓 `dotnet test` 不帶路徑時挑不出來(MSB1011)→ 不猜是哪一支:
    run_cmd 留佔位 YOUR_SOLUTION_OR_PROJECT、_請先確認 多一句列出候選、init 印一行提醒;挑得出來的(恰好一支,或一支方案檔加同名的一支專案檔)照舊。
    判準來源:dotnet 9.0.117 實測(2026-12-08:兩支 .sln、兩支 .csproj、不同名的 .sln 加 .csproj 都回 MSB1011;同名的 .sln 加 .csproj 選方案檔);
    eShopOnWeb 根目錄是 eShopOnWeb.sln、Everything.sln 加 docker-compose.dcproj。
    應抓到的錯:多支時照舊給必死的指令、多支時亂挑一支、恰好一支也換成佔位、只改單平台那條路。"""
    m = _load_lumos_inproc()
    skel, ph = m._SKELETON_RUN_CMD["csharp-xunit"], m._CS_SKELETON_PLACEHOLDER
    cs = {f"src/App/C{n}.cs": "class C {}\n" for n in range(4)}

    def cmd(d):
        return (d.get("test") or {}).get("run_cmd")
    check("佔位字樣不含 shell 會解讀的字元(角括號是轉向)", ph == "YOUR_SOLUTION_OR_PROJECT" and m._CS_SKELETON_AMBIG_RUN_CMD == f"dotnet test {ph} --filter FullyQualifiedName~{{method}} --blame-hang-timeout 120s --blame-hang-dump-type none", ph)
    d, out = _rrf_init({**cs, "eShopOnWeb.sln": "", "Everything.sln": "", "docker-compose.dcproj": ""})
    note = d.get("_請先確認", "")
    check("兩支方案檔加一支專案檔(eShopOnWeb 的根目錄)→ run_cmd 留佔位、不是必死的預設指令",
          d.get("test_profile") == "csharp-xunit" and cmd(d) == m._CS_SKELETON_AMBIG_RUN_CMD, str(d)[:600])
    check("_請先確認 多一句:點名佔位、列出三支候選", ph in note and all(x in note for x in ("eShopOnWeb.sln", "Everything.sln", "docker-compose.dcproj")), note)
    check("init 印一行提醒要人指定(含佔位字樣)", ph in out and "run_cmd" in out, out)
    for label, files in (("兩支 .csproj", {"A.csproj": "", "B.csproj": ""}), ("不同名的 .sln 加 .csproj", {"A.sln": "", "B.csproj": ""}),
                         ("兩支 .slnx", {"A.slnx": "", "B.slnx": ""})):
        d, out = _rrf_init({**cs, **files})
        check(f"{label} → 留佔位", cmd(d) == m._CS_SKELETON_AMBIG_RUN_CMD and ph in d.get("_請先確認", ""), str(d)[:400])
    for label, files in (("恰好一支 .sln", {"A.sln": ""}), ("恰好一支 .csproj", {"A.csproj": ""}), ("一支 .sln 加同名的 .csproj", {"A.sln": "", "A.csproj": ""}),
                         ("根目錄沒有方案檔也沒有專案檔", {}), ("方案檔在子資料夾(根目錄一支)", {"A.sln": "", "src/App/B.sln": "", "src/App/C.csproj": ""})):
        d, out = _rrf_init({**cs, **files})
        check(f"{label} → 照舊(預設指令、不提佔位、不印提醒)", cmd(d) == skel and ph not in d.get("_請先確認", "") and ph not in out, str(d)[:400] + out)
    d, out = _rrf_init({**cs, **{f"ios/V{n}.swift": "x\n" for n in range(4)}, "A.sln": "", "B.sln": ""})
    cp = (d.get("platforms") or {}).get("csharp") or {}
    check("多平台骨架的 csharp 平台一樣留佔位、_請先確認 多那一句;swift 平台照舊",
          cp.get("run_cmd") == m._CS_SKELETON_AMBIG_RUN_CMD and ph in d.get("_請先確認", "")
          and ((d.get("platforms") or {}).get("swift") or {}).get("run_cmd") == m._SKELETON_RUN_CMD["swift-xctest"], str(d)[:600])
    d, out = _rrf_init({f"app/K{n}.kt": "x\n" for n in range(4)} | {"A.sln": "", "B.sln": ""})
    check("不是 C# 專案(Kotlin)根目錄剛好有兩支方案檔 → 不換、不提醒", ph not in str(d) and ph not in out, str(d)[:400])
    print("  ✓ t_init_csharp_ambiguous_solution")


_SWIFT_XCT_ZERO = ("Test Suite 'All tests' started at 2026-12-18 18:47:01.942.\n"
                   "\t Executed 0 tests, with 0 failures (0 unexpected) in 0.000 (0.000) seconds\n")


def t_swift_ran_evidence_two_frameworks():
    """[S1][S2][S3][S4][S8] Swift「跑過的證據」同時認 XCTest 與 Swift Testing 的總結行(Projects/iOS跑過才算跑過_計劃)。
    樣本是 2026-12-18 在 Xcode 27.3、Swift 6.4.4 實跑抄下來的輸出行。
    應抓到的錯:樣式沒有 Swift Testing 分支 → ①②③紅;分支不要求支數至少 1 → ④紅;分支不錨行首 → ⑦⑧紅;
    把 XCTest 分支拿掉 → ⑨⑭紅;列舉勾與叉而不是收非文字符號 → ⑫紅;行首不收色碼 → ⑬紅;行首前綴不限個數 → ⑰紅;
    ⑤⑥是「對不到、帶 -quiet 照舊沒證據」的不變項。"""
    m = _load_lumos_inproc()
    chk = lambda out: m._ran_evidence_check("swift-xctest", out)
    ok, _ = chk(_SWIFT_XCT_ZERO + "◇ Test run started.\n✔ Test zeroIsFree() passed after 0.001 seconds.\n"
                "✔ Test run with 1 test in 0 suites passed after 0.021 seconds.\n** TEST SUCCEEDED **\n")
    check("①xcodebuild 只跑到 Swift Testing 1 支(XCTest 行是 0 支)→ 有證據", ok is True, str(ok))
    ok, _ = chk("◇ Test run started.\n✔ Test run with 16 tests in 0 suites passed after 0.288 seconds.\n")
    check("②swift test 跑到 16 支 → 有證據", ok is True, str(ok))
    ok, _ = chk(_SWIFT_XCT_ZERO + "✘ Test run with 1 test in 0 suites failed after 0.001 seconds with 1 issue.\n")
    check("③Swift Testing 跑到 1 支但失敗 → 仍是有跑過的證據(紅綠由結束碼判)", ok is True, str(ok))
    ok, hint = chk(_SWIFT_XCT_ZERO + "✔ Test run with 0 tests in 0 suites passed after 0.001 seconds.\n")
    check("④總結行寫 0 支 → 沒證據", ok is False and hint, f"{ok} {hint}")
    ok, hint = chk(_SWIFT_XCT_ZERO + "** TEST SUCCEEDED **\n")
    check("⑤xcodebuild 篩選對不到(兩家都沒跑、結束碼 0)→ 沒證據", ok is False and hint, f"{ok} {hint}")
    ok, _ = chk("warning: No matching test cases were run\n")
    check("⑥swift test 篩選對不到只印警告;帶 -quiet 沒有任何一行 → 沒證據", ok is False and chk("")[0] is False, str(ok))
    ok, _ = chk(_SWIFT_XCT_ZERO + "✔ Test logsSummary() passed after 0.001 seconds. note: Test run with 5 tests in 1 suite passed\n")
    check("⑦字樣在行中間(前面有文字)→ 不算", ok is False, str(ok))
    ok, _ = chk(_SWIFT_XCT_ZERO + "2026-12-18 18:47:01 App[1:2] Test run with 5 tests in 1 suite passed after 0.1 seconds.\n")
    check("⑧記錄行開頭是時間與程序名 → 不算", ok is False, str(ok))
    ok, _ = chk("\t Executed 1 test, with 0 failures (0 unexpected) in 0.006 (0.007) seconds\n")
    check("⑨XCTest 跑到 1 支 → 照舊有證據", ok is True, str(ok))
    ok, _ = chk("\x1b[32m✔\x1b[0m Test run with 2 tests in 1 suite passed after 0.001 seconds.\n")
    check("⑩符號帶色碼 → 去色後照認", ok is True, str(ok))
    hint = chk("")[1]
    check("⑪修法提示同時講到 -quiet 與兩種測試框架", "-quiet" in hint and "Swift Testing" in hint, hint)
    check("⑪b修法提示也講沒帶 -quiet 的那種原因(篩選條件對不到)", "沒帶 -quiet" in hint and "對不到" in hint, hint)
    ok, _ = chk(_SWIFT_XCT_ZERO + "━ Test run with 5 tests in 1 suite passed after 0.001 seconds with 1 known issue.\n")
    check("⑫帶已知問題的總結行(行首是橫線,不是勾或叉)→ 有證據", ok is True, str(ok))
    # [S8] 同一條樣式的第二個讀者:輸出太長要截斷時逐行比、不去色碼(_kill_cap 拿 _ran_evidence_re 當保留行的樣式)
    line_hit = lambda ln: bool(re.search(m._ran_evidence_re("swift-xctest"), ln))
    check("⑬逐行、不去色:帶色碼的總結行認得", line_hit("\x1b[32m✔\x1b[0m Test run with 2 tests in 1 suite passed after 0.001 seconds."), "")
    check("⑭逐行、不去色:沒色碼的總結行與 XCTest 行都認得",
          line_hit("✔ Test run with 1 test in 0 suites passed after 0.021 seconds.")
          and line_hit("\t Executed 1 test, with 0 failures (0 unexpected) in 0.006 (0.007) seconds"), "")
    check("⑮逐行、不去色:行中間的字樣與 0 支的總結行不認", not line_hit("note: Test run with 5 tests in 1 suite passed")
          and not line_hit("✔ Test run with 0 tests in 0 suites passed after 0.001 seconds."), "")
    t0 = time.monotonic()
    chk("✔ " + "\x1b[0m" * 200000 + "x\n" + "\t" * 1000000 + "y\n" + "✔✔✔✔" * 250000)
    check("⑯很長的色碼串、空白串、符號串不會讓比對變慢(1 秒內)", time.monotonic() - t0 < 1.0, f"{time.monotonic() - t0:.2f}s")
    ok12, _ = chk("✔" * 11 + " Test run with 1 test in 0 suites passed after 0.001 seconds.\n")
    ok13, _ = chk("✔" * 12 + " Test run with 1 test in 0 suites passed after 0.001 seconds.\n")
    check("⑰行首前綴合計最多 12 個:12 個認、13 個不認", ok12 is True and ok13 is False, f"{ok12} {ok13}")
    print("  ✓ t_swift_ran_evidence_two_frameworks")


def t_swift_discovery_skips_build_dirs():
    """[S5] 找測試不進 Swift 套件的編譯資料夾與 Xcode 的衍生資料夾(Projects/iOS跑過才算跑過_計劃)。
    樣本照 2026-12-18 實測:套件跑過 swift test 後 .build 底下有 test_entry_point.swift,裡面是 testCase、testSuite 這類函式。
    應抓到的錯:略過清單沒有 .build → ①紅;沒有 DerivedData → ②紅;略過清單誤傷真的測試目錄 → ③紅。"""
    # 兩支假檔帶 import XCTest(2026-12-23):不帶的話會先被「沒有 import、路徑也不像測試就不算」排除,略過清單壞了也照綠
    entry = "import XCTest\nfinal class R {\n  func testCaseWillStart() {}\n  func testSuiteDidFinish() {}\n}\n"
    got = _fs_discover("swift-xctest", {
        "Tests/CoreTests/PriceTests.swift": "import XCTest\nfinal class P: XCTestCase {\n  func testReal() {}\n}\n",
        ".build/out/Intermediates.noindex/P.build/Debug/CoreTests-p.build/DerivedSources/test_entry_point.swift": entry,
        "DerivedData/P/Build/Intermediates.noindex/CoreTests.build/test_entry_point.swift": entry.replace("testCaseWillStart", "testDerivedOnly"),
    })
    check("①.build 底下的不算", "testCaseWillStart" not in got, str(got))
    check("②DerivedData 底下的不算", "testDerivedOnly" not in got and "testSuiteDidFinish" not in got, str(got))
    check("③真的測試照舊找得到", "testReal" in got, str(got))
    print("  ✓ t_swift_discovery_skips_build_dirs")


def t_swift_init_run_cmd_package_vs_xcode():
    """[S6][S7] 初始化:Swift 專案的測試指令一律給轉接指令 xcodebuild-test(照名字自己對到完整名稱,不用填測試模組與類別;
    Projects/iOS測試照名字自動對到完整名稱_計劃);根目錄是純套件時「請先確認」多一句替代指令提示(Projects/iOS跑過才算跑過_計劃)。
    不換預設指令的原因(2026-12-18 實測):宣告只支援 iOS、import UIKit 的套件用 swift test 直接編譯失敗。
    應抓到的錯:純套件把預設指令換成 swift test → ①紅;不寫提示 → ②紅;提示沒講適用條件 → ③紅;篩選字面被改 → ④紅;
    不看 Xcode 專案檔或工作區 → ⑤⑥紅;往子資料夾找 Package.swift → ⑦紅;影響別的語言 → ⑧紅;多平台骨架漏掉 → ⑨紅。"""
    import shlex
    m = _load_lumos_inproc()
    sw = {f"Sources/Core/V{n}.swift": "x\n" for n in range(4)}
    cmd = lambda d: (d.get("test") or {}).get("run_cmd")
    note = lambda d: d.get("_請先確認", "")
    xc, pkg = m._SKELETON_RUN_CMD["swift-xctest"], m._SWIFT_PKG_SKELETON_RUN_CMD
    d, _ = _rrf_init({**sw, "Package.swift": "// swift-tools-version: 6.0\n"})
    check("①根目錄只有 Package.swift → 測試指令照舊是跑 Xcode 那一條", d.get("test_profile") == "swift-xctest" and cmd(d) == xc, str(d)[:400])
    check("①b 是轉接指令、帶測試名、不要人填測試模組與類別", xc.startswith("{LUMOS} xcodebuild-test ") and "--test {method}" in xc and "--destination" in xc
          and "-only-testing" not in xc and "測試類別" not in xc, xc)
    words = shlex.split(m._run_cmd_expand(xc.replace("<你的 scheme>", "App").replace("<模擬器名>", "iPhone 17"), "testPay"))
    r = _xct_run({}, None, args=tuple(words[words.index("xcodebuild-test") + 1:]))
    check("①c 填好方案與模擬器名,轉接指令真的收得下", r["rc"] == 0 and [x["argv"][x["argv"].index("-destination") + 1] for x in r["runs"]] == ["platform=iOS Simulator,name=iPhone 17"] * 2,
          (r["rc"], r["last"], r["runs"]))
    check("②純套件 → 請先確認 多一句,內含替代指令的字面", pkg in note(d), note(d))
    check("③提示講明只適用於不用 iOS 專屬介面的套件", "iOS 專屬" in note(d), note(d))
    # 篩選字面是 Swift 6.4.4 實測定下來的:結尾要求「()」相連時(2026-12-18 那一條),帶參數的測試 arg(n:) 跑 0 支;
    # 2026-12-23 改成只要求左括號,無參數、帶參數、XCTest 三種各跑剛好 1 支;2026-12-24 起容許反引號(列出的名稱帶反引號)
    check("④替代指令的字面照實測那一條", pkg == "swift test --filter '[./]`?{method}`?(\\(|$)'", pkg)
    hit = lambda name, full: re.search(pkg.split("'")[1].replace("{method}", name), full) is not None
    for name, full in (("arg", "PayTests.arg(n:)"), ("arg", "PayTests.S/arg(n:)"), ("freeOne", "PayTests.freeOne()"), ("testPay", "PayTests.PayX/testPay")):
        check(f"④b篩選填 {name} → 對得到 {full}", hit(name, full), pkg)
    for name, full in (("freeOne", "PayTests.freeOneMore()"), ("testPay", "PayTests.PayX/testPayLater")):
        check(f"④c篩選填 {name} → 對不到名字更長的 {full}", not hit(name, full), pkg)
    d, _ = _rrf_init({**sw, "Package.swift": "x\n", "App.xcodeproj/project.pbxproj": "x\n"})
    check("⑤根目錄另有 Xcode 專案檔 → 照舊、不寫提示", cmd(d) == xc and pkg not in note(d), str(d)[:400])
    d, _ = _rrf_init({**sw, "Package.swift": "x\n", "App.xcworkspace/contents.xcworkspacedata": "x\n"})
    check("⑥根目錄另有工作區 → 照舊、不寫提示", cmd(d) == xc and pkg not in note(d), str(d)[:400])
    d, _ = _rrf_init({**sw, "Packages/Core/Package.swift": "x\n"})
    check("⑦Package.swift 只在子資料夾 → 照舊、不寫提示", cmd(d) == xc and pkg not in note(d), str(d)[:400])
    d, _ = _rrf_init({f"app/K{n}.kt": "x\n" for n in range(4)} | {"Package.swift": "x\n"})
    check("⑧不是 Swift 專案(Kotlin)根目錄剛好有 Package.swift → 不寫提示",
          d.get("test_profile") == "kotlin-junit" and pkg not in note(d) and "Swift 套件" not in note(d), str(d)[:400])
    d, _ = _rrf_init({**sw, **{f"api/C{n}.cs": "x\n" for n in range(4)}, "Package.swift": "x\n"})
    check("⑨多平台骨架:swift 平台的指令照舊、請先確認 一樣多那一句",
          ((d.get("platforms") or {}).get("swift") or {}).get("run_cmd") == xc and pkg in note(d), str(d)[:700])
    print("  ✓ t_swift_init_run_cmd_package_vs_xcode")


def t_csharp_lab_fixes_batch1():
    """[C# 實驗小修第一批 C/A/E/F] 2026-12-10 C# 全流程實驗(ASP.NET Core + MongoDB)踩到的四件:
    C 架構範本的框架前綴漏了 MongoDB.Bson(領域實體掛 [BsonId] 抓不到);
    A 效能假設檔照實寫 mongodb 被判格式錯 rc2——改成「這一版只支援 PostgreSQL、沒檢查到」回 3,check/profile/budget 三支一致,engine 缺了照舊格式錯;
    E init 給 C# 的測試指令沒帶 csharp-idioms 建議的掛住收掉參數(兩邊說法不一);
    F init 數 .cs 把 obj/、bin/ 的建置產物算進去(只在同層有專案檔時跳,Dart 的 bin/ 照算)。
    應抓到的錯:前綴只加 Driver;別家資料庫仍判格式錯或回 0 當作檢查過;engine 缺了也被放行;骨架與歧義骨架只改一條;
    obj/bin 全域略過把 Dart 的 bin/main.dart 也丟掉、或完全沒跳。"""
    import re as _re
    m = _load_lumos_inproc()
    # C:範本的 FrameworkNamespaces(C# 正規式的這段寫法跟 Python 相同)
    tpl = (Path(GRAPHCTL).resolve().parent / "templates" / "csharp-arch-target.md").read_text(encoding="utf-8")
    pat = _re.search(r'FrameworkNamespaces = @"([^"]+)"', tpl).group(1)
    for ns in ("MongoDB.Bson", "MongoDB.Bson.Serialization.Attributes", "MongoDB.Driver", "Microsoft.EntityFrameworkCore"):
        check(f"C 框架前綴認得 {ns}", _re.search(pat, ns) is not None, pat)
    for ns in ("MongoDBX.Bson", "Shop.Domain.Bson", "MongoDB"):
        check(f"C 框架前綴不誤認 {ns}", _re.search(pat, ns) is None, pat)
    # A:三支子指令
    root = Path(tempfile.mkdtemp(prefix="gctl-csfix1-"))
    try:
        a = _pa_sample()
        a["engine"] = "mongodb"
        rc, f, out = _pa_check(root, a)
        nc = [x for x in (f or []) if x.get("code") == "engine-not-checked"]
        check("A check:mongodb → 回 3、不是格式錯、說明講只支援 PostgreSQL 與沒檢查到",
              rc == 3 and not _pa_codes(f, "error") and len(nc) == 1 and nc[0]["level"] == "note"
              and "只支援 PostgreSQL" in nc[0]["message"] and "沒檢查到" in nc[0]["message"] and "mongodb" in nc[0]["message"], f"{rc} {out[-400:]}")
        _pa_write(root, a)
        r = _pa_run(root, "check")
        check("A check 文字輸出不帶「格式錯:」前綴", r.returncode == 3 and not r.stdout.startswith("格式錯:") and "只支援 PostgreSQL" in r.stdout, r.stdout + r.stderr)
        r = _pa_run(root, "profile", "--source", "assumptions")
        check("A profile:mongodb → 回 3、不擋下、說明走錯誤輸出、標準輸出是空的",
              r.returncode == 3 and not r.stdout.strip() and "只支援 PostgreSQL" in r.stderr and "擋下" not in r.stderr, f"{r.returncode} {r.stdout[-200:]} {r.stderr[-300:]}")
        rr, f2 = _pa_budget(root, _pa_results([]))
        check("A budget:mongodb → 回 3、findings 只有沒檢查到那一筆", rr.returncode == 3 and _pa_codes(f2) == ["engine-not-checked"], f"{rr.returncode} {rr.stdout[-300:]} {rr.stderr[-200:]}")
        # 代碼審 r1:PostgreSQL 的別種拼法(大小寫、postgres、前後空白)不是別家資料庫——照舊判格式錯、教人寫成 postgresql
        for spell in ("PostgreSQL", "postgres", "postgresql ", " Postgres "):
            b = dict(a, engine=spell)
            rc, f, out = _pa_check(root, b)
            err = [x for x in (f or []) if x.get("level") == "error" and x.get("code") == "engine-unsupported"]
            check(f"A engine 寫成 {spell!r} → 格式錯回 2、教人寫成 postgresql、不歸沒檢查到",
                  rc == 2 and len(err) == 1 and "postgresql" in err[0]["message"] and not _pa_codes(f, "note"), f"{rc} {out[-300:]}")
        a["engine_major"] = "x"
        rc, f, out = _pa_check(root, a)
        check("A mongodb 另有格式錯 → 照舊回 2", rc == 2 and "number-invalid" in _pa_codes(f, "error"), f"{rc} {out[-300:]}")
        for bad in ("", None, 5):
            b = _pa_sample()
            if bad is None:
                b.pop("engine")
            else:
                b["engine"] = bad
            rc, f, out = _pa_check(root, b)
            check(f"A engine 寫成 {bad!r} → 照舊格式錯回 2", rc == 2 and "engine-unsupported" in _pa_codes(f, "error"), f"{rc} {out[-300:]}")
        rc, f, out = _pa_check(root, _pa_sample())
        check("A postgresql 照舊回 0、沒有沒檢查到那一筆", rc == 0 and "engine-not-checked" not in _pa_codes(f), f"{rc} {out[-300:]}")
    finally:
        _ksp_sh.rmtree(root, ignore_errors=True)
    # E:兩條骨架都帶,而且過得了選擇點開跑前的掛住參數檢查
    want = " --blame-hang-timeout 120s --blame-hang-dump-type none"
    check("E 預設骨架帶掛住收掉的兩個參數", m._SKELETON_RUN_CMD["csharp-xunit"].endswith(want), m._SKELETON_RUN_CMD["csharp-xunit"])
    check("E 根目錄挑不出方案檔時的佔位骨架也帶", m._CS_SKELETON_AMBIG_RUN_CMD.endswith(want), m._CS_SKELETON_AMBIG_RUN_CMD)
    # F:init 骨架的計數
    files = {f"src/App/C{n}.cs": "x\n" for n in range(3)} | {"src/App/App.csproj": "<Project/>\n"}
    files |= {f"src/App/obj/Debug/G{n}.cs": "x\n" for n in range(9)} | {f"src/App/bin/Debug/B{n}.cs": "x\n" for n in range(9)}
    d, out = _rrf_init(files)
    check("F obj/、bin/ 跟專案檔同層 → 不算,說看到 3 個 .cs", "看到 3 個 .cs" in d.get("_推測", ""), str(d)[:400])
    files = {f"lib/L{n}.dart": "x\n" for n in range(2)} | {f"bin/M{n}.dart": "x\n" for n in range(3)} | {"pubspec.yaml": "name: a\n"}
    d, out = _rrf_init(files)
    check("F 沒有專案檔的 bin/(Dart)照算,說看到 5 個 .dart", "看到 5 個 .dart" in d.get("_推測", ""), str(d)[:400])
    # 代碼審 r1:講 perf-assume 結束碼的說明都要講到回 3(沒檢查到)
    sk = Path(GRAPHCTL).resolve().parent.parent / "skills"
    for rel in ("lumos-project-notes/reference.md", "lumos-project-notes/commands/04-自檢與健康.md", "csharp-idioms/performance.md"):
        lines = [x for x in (sk / rel).read_text(encoding="utf-8").splitlines() if "perf-assume" in x and "回 2" in x]
        check(f"A 文件 {rel} 講 check 結束碼的那一行也講回 3", lines and all("回 3" in x for x in lines), str([x[:160] for x in lines]))
    print("  ✓ t_csharp_lab_fixes_batch1")


def t_csharp_lab_fixes_batch2():
    """[C# 實驗小修第一批 H/K/M/T/Y] 2026-12-10 C# 全流程實驗踩到的:
    H doctor [F]「沒接 linter」第①步不看技術棧(C# 專案被建議 eslint/detekt/ruff)——照設定檔宣告的棧指路;沒設定檔照舊通用說法;
    K 刪掉 .lumos/config.json 裡的說明字串(內含 lumos)被報成「被刪符號 lumos」——JSON 檔只把鍵名當識別字;
    M lumos new system 範本留的空白 RULE: 被 S16 算成「有效 RULE 沒寫 confirmed」;
    T RULE 的 [retire:when-symbol:] 路徑是 C# 時寫入當下(lint 那條路)就提醒改用 when-file/when-test,沒副檔名的 Python 腳本不唸;
    Y 新增告警閘乾淨通過時記一筆 passed,只進本機帳。(I 在 t_doctor_discipline_size_reminder ②之二)
    應抓到的錯:建議照舊通用、多平台只講一個棧;JSON 值照舊抽 token、鍵名或 .py 檔的刪除也一起不抽;
    空白骨架與有內容的 RULE 一起不數;.cs 不唸或 scripts/lumos 也唸;乾淨不記、記進版控帳、或沒檢查到(工具跑不起來)也記 passed。"""
    import datetime as _dt
    import json as _j
    m = _load_lumos_inproc()
    # H
    for cfg, want, label in ((None, "eslint / detekt / ruff", "沒設定檔"),
                             ({"test_profile": "csharp-xunit"}, "csharp-idioms", "C#"),
                             ({"test_profile": "python"}, "ruff", "Python"),
                             ({"default_platform": "csharp", "platforms": {"csharp": {"profile": "csharp-xunit", "root": "."},
                                                                          "web": {"profile": "node-vitest", "root": "web"}}}, "node-idioms", "多平台")):
        files = {} if cfg is None else {".lumos/config.json": _j.dumps(cfg)}
        _root, vault = _lint_hint_repo(files)
        _r, f = _doctor_f_section(vault)
        check(f"H {label}:[F] 沒接 linter 的第①步講 {want}", "沒有接 linter" in f and want in f, f[:600])
        if cfg is not None:
            check(f"H {label}:不再給通用的 eslint / detekt / ruff 清單", "eslint / detekt / ruff" not in f, f[:600])
        if label == "多平台":
            check("H 多平台:兩個棧都講", "csharp-idioms" in f and "node-idioms" in f, f[:600])
    # 代碼審 r1 架構對齊:讀設定改走 _platform_decl_cfg——平台名打錯、設定檔壞掉都算沒宣告,退回通用說法(不猜成 C#)
    for raw, label in ((_j.dumps({"test_profile": "csharp-xunt"}), "平台名打錯"), ("{not json", "設定檔壞掉")):
        _root, vault = _lint_hint_repo({".lumos/config.json": raw})
        _r, f = _doctor_f_section(vault)
        check(f"H {label}:退回通用說法、不講 csharp-idioms", "eslint / detekt / ruff" in f and "csharp-idioms" not in f, f[:600])
    # K
    diff = ("diff --git a/.lumos/config.json b/.lumos/config.json\n--- a/.lumos/config.json\n+++ b/.lumos/config.json\n@@ -1,3 +1,2 @@\n"
            '-  "_請先確認": "這份是 lumos init 產出的骨架",\n'
            '-  "old_key_name": 1,\n'
            '   "test_profile": "csharp-xunit"\n'
            "diff --git a/app/x.py b/app/x.py\n--- a/app/x.py\n+++ b/app/x.py\n@@ -1,2 +1,1 @@\n-def removed_func(): return lumos_helper()\n")
    toks = m._delguard_parse_diff(diff, "docs/t-knowledge")["tokens"]
    check("K JSON 檔被刪的字串值不抽(lumos、init 不算被刪符號)", "lumos" not in toks and "init" not in toks, toks)
    check("K JSON 檔被刪的鍵名照抽", "old_key_name" in toks, toks)
    check("K 程式檔照舊整行抽", "removed_func" in toks and "lumos_helper" in toks, toks)
    # M
    notes = {"Systems/N.md": m._note_from_text("Systems/N.md", "---\ntype: system\nstatus: doing\nsummary: |-\n  WHY:\n  RULE:\n  PITFALL:\n  SEE:\n---\n# N\n", 0),
             "Systems/R.md": m._note_from_text("Systems/R.md", "---\ntype: system\nstatus: doing\nsummary: |-\n  RULE:[since:2026-01-01][retire:x]甲沒寫確認\n---\n# R\n", 0)}
    lines, stems = m._doctor_stale_rules(notes, _dt.date(2026, 12, 10))
    check("M 範本留的空白 RULE: 不算,有內容的照列", len(lines) == 1 and "甲" in lines[0] and stems == ["R"], (lines, stems))
    # T
    base = "[依據:人] [since:2026-12-10] [confirmed:2026-12-10] [retire:when-symbol:{}]"
    for path, want in (("src/Shop.Infrastructure/PaymentRepository.cs::TryReserveRefundAsync", True), ("app/B.kt::g", True),
                       ("scripts/lumos::cmd_doctor", False), ("scripts/a.py::f", False)):
        w = m.rule_lifecycle_warnings("退款上限 " + base.format(path))
        hit = any("when-symbol 只認 Python" in x and "when-file" in x for x in w)
        check(f"T when-symbol 路徑 {path.split('::')[0]} → {'提醒' if want else '不提醒'}", hit == want, w)
    v = mkvault()
    (Path(v) / "Systems" / "退款.md").write_text("---\ntype: system\nstatus: doing\nsummary: |-\n  RULE:退款上限 "
                                                + base.format("src/A.cs::F") + "\n---\n# 退款\n", encoding="utf-8")
    r = run(v, "lint", "Systems/退款")
    check("T lint 那條路寫入當下就印", "when-symbol 只認 Python" in (r.stdout + r.stderr), (r.stdout + r.stderr)[-600:])
    # Y
    root, commit = _tqg_gate_repo()
    helper = Path(tempfile.mkdtemp(prefix="gctl-csfix2-lint-"))
    try:
        _lng_declare(root, [_lng_fake_linter(helper, "fake.py", [["NEVER_MATCHES", "R1", "x"]])], ext="kt")
        A = "app/src/main/java/x/A.kt"
        commit({".lumos/lint.json": (root / ".lumos" / "lint.json").read_text(encoding="utf-8"), A: "package x\nfun a() = 1\n"})
        mb = _e2e_tgit(root, "rev-parse", "HEAD").strip()
        h = commit({A: "package x\nfun a() = 2\n"})
        blk, lv = _tqg_step(root, f"{mb}..{h}")
        check("★前置★ 這次判定是乾淨", blk is None and lv and lv.get("status") == "clean", lv and lv.get("status"))
        loc = root / "docs" / ".governance-local.jsonl"
        rows = [_j.loads(x) for x in loc.read_text(encoding="utf-8").splitlines() if x.strip().startswith("{")] if loc.is_file() else []
        check("Y 乾淨通過在本機帳記一筆 lint-new passed", any(r.get("gate") == "lint-new" and r.get("kind") == "passed" for r in rows), rows[-3:])
        check("Y 版控帳沒有 passed", not _tqg_ledger(root, "passed"), _tqg_ledger(root))
        # 代碼審 r1:反向——檢查工具跑不起來(狀態 env-unavailable,不是乾淨)時不記 passed
        n_passed = sum(1 for r in rows if r.get("gate") == "lint-new" and r.get("kind") == "passed")
        _lng_declare(root, [_lng_fake_linter(helper, "fake.py", [["NEVER_MATCHES", "R1", "x"]]).replace("fake.py", "沒有這支.py")], ext="kt")
        blk, lv = _tqg_step(root, f"{mb}..{h}")
        check("★前置★ 工具跑不起來 → 狀態不是乾淨、沒擋", blk is None and lv and lv.get("status") == "env-unavailable", lv and lv.get("status"))
        rows = [_j.loads(x) for x in loc.read_text(encoding="utf-8").splitlines() if x.strip().startswith("{")] if loc.is_file() else []
        check("Y 沒檢查到時不記 lint-new passed", sum(1 for r in rows if r.get("gate") == "lint-new" and r.get("kind") == "passed") == n_passed, rows[-3:])
    finally:
        _ksp_sh.rmtree(helper, ignore_errors=True)
    print("  ✓ t_csharp_lab_fixes_batch2")


def t_csharp_lab_fixes_batch3():
    """[C# 實驗小修第一批 G/J/X] 2026-12-10 C# 全流程實驗踩到的:
    X 宣告 C# 平台後第一個功能改 .cs 正式碼必撞推送前「無規格」,init 一句都沒預告——init 偵測到選擇點涵蓋的語言(_CHOICE_LANGS 的 profile)
      就印一行:先開計劃、寫 lands_in,不然推送前會擋;單平台與多平台兩條路都要印,選擇點沒涵蓋的語言(Python)不印;
    G/J 沒有 C# 接入清單、CLAUDE.md 沒有〈架構參考 Skills〉指路——csharp-idioms 加〈接入清單〉一節,C# 的那一行預告指到它。
    應抓到的錯:只在單平台印、Python 也印、預告沒講 lands_in 或沒講會擋、清單裡指的參考檔不存在。"""
    import re as _re
    root = Path(__file__).resolve().parent.parent
    cs = {f"src/App/C{n}.cs": "x\n" for n in range(3)} | {"App.csproj": "<Project/>\n"}
    _, out = _rrf_init(cs)
    check("X C# 單平台:印預告(講無規格、lands_in、開計劃的指令)",
          "無規格" in out and "lands_in" in out and "lumos new project" in out, out)
    check("G/J C# 的預告指到接入清單", "csharp-idioms" in out and "接入清單" in out, out)
    kt = {f"app/src/main/K{n}.kt": "x\n" for n in range(3)}
    _, out = _rrf_init(kt)
    check("X Kotlin 也是選擇點涵蓋的語言:印預告", "無規格" in out and "Kotlin" in out, out)
    check("X Kotlin 沒有 C# 接入清單:不指到 csharp-idioms", "csharp-idioms" not in out, out)
    py = {f"pkg/m{n}.py": "x\n" for n in range(3)}
    _, out = _rrf_init(py)
    check("X Python 不是選擇點涵蓋的語言:不印預告", "無規格" not in out, out)
    mixed = {f"src/C{n}.cs": "x\n" for n in range(3)} | {f"web/m{n}.py": "x\n" for n in range(3)}
    d, out = _rrf_init(mixed)
    check("X 多平台路也印(設定是多平台格式、預告講 C#)", "platforms" in d and "無規格" in out and "C#" in out, out + str(d)[:300])
    # J:接入清單一節存在、講到該講的幾件事、指的參考檔都在
    skill = (root / "skills/csharp-idioms/SKILL.md").read_text(encoding="utf-8")
    m = _re.search(r"^## 接入清單\n(.*?)(?=^## )", skill, _re.S | _re.M)
    body = m.group(1) if m else ""
    check("J SKILL.md 有〈接入清單〉一節", bool(m), "")
    for w in ("test_profile", "lands_in", "架構參考 Skills", "analyzer-recipe.md", "lumos new project"):
        check(f"J 接入清單講到 {w}", w in body, body[:600])
    refs = set(_re.findall(r"\]\(([\w./-]+\.md)\)", body))
    missing = [r for r in refs if not (root / "skills/csharp-idioms" / r).exists()]
    check("J 接入清單指的參考檔都存在(至少一支)", refs and not missing, f"{refs} 缺 {missing}")
    print("  ✓ t_csharp_lab_fixes_batch3")
