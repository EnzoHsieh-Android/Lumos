# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_046_impact_home:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 每支檔有家(Projects/每支檔有家_計劃,2026-09-11)──────────────────────────────────────────
def _nh_repo(cfg=None):
    """每支檔有家的測試專案:空的 git 專案+圖譜骨架(docs/kg-knowledge),可選 .lumos/config.json。"""
    import subprocess as sp, json as _j
    root = Path(tempfile.mkdtemp(prefix="gctl-nodehome-"))
    sp.run(["git", "init", "-q", str(root)], capture_output=True)
    for k, v in (("user.email", "t@t.t"), ("user.name", "t"), ("commit.gpgsign", "false")):
        sp.run(["git", "-C", str(root), "config", k, v], capture_output=True)
    kb = root / "docs" / "kg-knowledge"
    for sub in ("Systems", "Projects", "Verification", "MOC", "Issues"):
        (kb / sub).mkdir(parents=True)
    (kb / "MOC" / "index.md").write_text("---\ntype: moc\n---\n# 索引\n", encoding="utf-8")
    if cfg is not None:
        (root / ".lumos").mkdir()
        (root / ".lumos" / "config.json").write_text(_j.dumps(cfg), encoding="utf-8")
    return root


def _nh_node(root, name, about=(), status="doing", resp="負責這一塊的程式規則,不管畫面長怎樣", body="",
             summary="KEY:x", typ="system", folder="Systems", extra=""):
    lines = [f"type: {typ}", f"status: {status}", "created: 2026-09-11", "updated: 2026-09-11", "aliases: []",
             "tags:", f"  - type/{typ}", f"  - status/{status}"]
    if about:
        lines.append("about_code:")
        lines += [f"  - {a}" for a in about]
    else:
        lines.append("about_code: []")
    if resp is not None:
        lines.append(f"responsibility: {resp}")
    if extra:
        lines.append(extra)
    lines.append("summary: |-")
    lines += ["  " + l for l in summary.splitlines()]
    p = root / "docs" / "kg-knowledge" / folder / f"{name}.md"
    p.write_text("---\n" + "\n".join(lines) + "\n---\n# " + name + "\n" + body + "\n", encoding="utf-8")
    return p


def _nh_file(root, rel, content="x = 1\n"):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    return p


def _nh_git(root, *a):
    import subprocess as sp
    return sp.run(["git", "-C", str(root), *a], capture_output=True, text=True, errors="replace")


def _nh_commit(root, msg="c"):
    _nh_git(root, "add", "-A")
    _nh_git(root, "commit", "-qm", msg, "--no-verify")


def _nh_check(root, *args):
    import subprocess as sp
    r = sp.run([sys.executable, GRAPHCTL, "home", "check", *(args or ("--staged",)), "--repo", str(root)],
               capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def _nh_base(root):
    """共用起點:src/a.py 的家是 A、src/b.py 的家是 B,已提交。"""
    _nh_file(root, "src/a.py")
    _nh_file(root, "src/b.py")
    _nh_node(root, "A", about=["src/a.py"], body="實作在 `src/a.py`。")
    _nh_node(root, "B", about=["src/b.py"], body="實作在 `src/b.py`。")
    _nh_commit(root, "init")


def t_nodehome_required_files_definition():
    """[S1] 需要家的檔:程式副檔名或首行 #!;排除 docs/ 與建置輸出夾、測試檔(含測試地圖不認得的副檔名)、
    ignore 樣式;排除表跟提交前掛鉤逐字一致。"""
    print("t_nodehome_required_files_definition")
    import re as _re
    m = _load_lumos_inproc()
    root = _nh_repo({"node_home": {"ignore": ["gen/**", "**/*.generated.ts"]}})
    for rel, c in (("src/a.py", "x=1\n"), ("run", "#!/bin/sh\necho\n"), ("NOTES", "plain\n"), ("README.md", "# r\n"),
                   ("tests/test_a.py", "x=1\n"), ("tests/check.sh", "#!/bin/sh\n"), ("src/foo_test.go", "package x\n"),
                   ("app/node_modules/x.js", "x\n"), ("docs/tool.py", "x\n"), ("gen/a/b.py", "x\n"),
                   ("src/api.generated.ts", "x\n"), ("api.generated.ts", "x\n"), ("src/b.PY", "x\n")):
        _nh_file(root, rel, c)
    _nh_git(root, "add", "-A")
    cfg = m._nodehome_config(root)
    side = m._nodehome_side(root, "index", "docs/kg-knowledge")
    req, bad = m._nodehome_required(root, side, cfg, frozenset())
    check("①程式副檔名算", "src/a.py" in req, str(sorted(req)))
    check("②沒副檔名但首行 #! 算;沒 #! 不算", "run" in req and "NOTES" not in req, str(sorted(req)))
    check("③非程式檔不算", "README.md" not in req, str(sorted(req)))
    check("④測試地圖認得的測試檔不算(tests/test_a.py)", "tests/test_a.py" not in req, str(sorted(req)))
    check("④b 測試地圖不認得的副檔名套同一組規則:tests/ 底下的 .sh、Go 的 foo_test.go 都不算",
          "tests/check.sh" not in req and "src/foo_test.go" not in req, str(sorted(req)))
    check("⑤建置輸出夾與 docs/ 不算", "app/node_modules/x.js" not in req and "docs/tool.py" not in req, str(sorted(req)))
    check("⑥ignore 樣式:比對 repo 相對路徑,**/ 開頭的也吃得到根目錄",
          not ({"gen/a/b.py", "src/api.generated.ts", "api.generated.ts"} & req), str(sorted(req)))
    check("⑦副檔名大小寫敏感(照提交前掛鉤那條正則)", "src/b.PY" not in req, str(sorted(req)))
    pc = (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-commit").read_text(encoding="utf-8")
    mm = _re.search(r"^\s*(docs/\*\|[^)]*)\) return 0;;", pc, _re.M)
    hook_globs = tuple(mm.group(1).split("|")) if mm else ()
    check("⑧排除表跟提交前掛鉤 should_exclude 的目錄那行逐字一致", hook_globs == m._NODEHOME_EXCLUDE_GLOBS,
          f"{hook_globs} vs {m._NODEHOME_EXCLUDE_GLOBS}")
    bad_cfg = _nh_repo({"node_home": {"ignore": "gen/**"}})
    c2 = m._nodehome_config(bad_cfg)
    check("⑨ignore 不是清單 → 整段略過並出聲", c2["ignore"] == [] and any("ignore" in w for w in c2["warnings"]), str(c2))
    c3 = m._nodehome_config(_nh_repo({"node_home": {"ignore": ["ok/**", 3, ""]}}))
    check("⑩清單裡不是字串的項略過並出聲,其餘照用", c3["ignore"] == ["ok/**"] and len(c3["warnings"]) == 2, str(c3))


def t_nodehome_stack_test_dirs_not_required():
    """測試檔另認各棧的測試資料夾(從測試棧對照表推,不另寫清單):Gradle 的 src/ 底下 androidTest、
    Xcode/.NET 頂層名稱以 Tests 結尾的資料夾。2026-09-12 平板 POS 測試資料夾裡的截圖輔助檔被要求有家、
    Android 儀器測試的 Kotlin 檔(檔名尾 Test 只對 Java 認)被當成要家——都是誤擋。"""
    print("t_nodehome_stack_test_dirs_not_required")
    m = _load_lumos_inproc()
    root = _nh_repo()
    not_req = ("app/src/androidTest/java/com/x/HiltTestRunner.kt", "app/src/androidTest/java/com/x/CartScreenTest.kt",
               "PosTerminalTests/ScreenshotMaker.swift",
               "PosTerminalUITests/LaunchHelper.swift", "Foo.IntegrationTests/Fixture.cs", "Tests/AppTests/Helper.swift",
               # ★2026-09-12 Java 補棧之後從「要家」搬到「不要家」★:這條原本的理由是「對照表沒有 Java 棧」,
               # 而 java-junit profile 一加進去,Java 的 androidTest 輔助檔就跟 Kotlin 的完全同類——
               # 前提變了,期望值跟著變,不是把守衛放寬。
               "feature/cart/src/androidTest/kotlin/FakeRepo.java")
    req_ok = ("app/src/main/java/com/x/di/NetworkModule.kt", "PosTerminal/App.swift", "tools/androidTest/gen.kt",
              "ios/PosTerminalTests/Nested.swift", "src/features/abTests/Flag.kt", "svc/src/scripts/build.py",
              "Foo/Program.cs", "ABTests/ExperimentManager.swift", "PaymentGateway/app.py",
              "PaymentGatewayTests/reconciliation.py", "LoadTests/db_schema.py", "CheckoutIntegrationTests/pricing_engine.go",
              "feature/cart/src/main/java/Cart.java", "tools/src/androidTest/backdoor.py",
              "backend/src/internal/androidTest/handler.go", "scripts/tool.py", "scriptsTests/inject.cs",
              "svc/src/main/app.py", "feature/cart/src/androidTest/kotlin/FakeRepo.java",
              "app/src/main/scripts/gen.py", "app/src/androidTest/scripts/evil.py", "mod/src/main/Build.kt",
              "mod/src/main/build.sh", "mod/src/androidTest/setup.sh", "PosTerminalTests/BridgingHeader.h",
              "lonely/src/androidTest/Orphan.kt", "lonely/src/main/res/values.xml")
    bare = ("UITests/LaunchHelper.swift", "IntegrationTests/Fixture.cs")
    for rel in not_req + req_ok + bare:
        _nh_file(root, rel, "x\n")
    _nh_git(root, "add", "-A")
    cfg = m._nodehome_config(root)
    side = m._nodehome_side(root, "index", "docs/kg-knowledge")
    req, _bad = m._nodehome_required(root, side, cfg, frozenset())
    check("①Gradle src/ 底下 androidTest 的 Kotlin 檔不要家(不看檔名)",
          not ({not_req[0], not_req[1]} & req), str(sorted(req)))
    check("②頂層名稱以 Tests 結尾的資料夾(Xcode 單元與 UI 測試、.NET 整合測試、SwiftPM)的檔不要家",
          not ({not_req[2], not_req[3], not_req[4], not_req[5]} & req), str(sorted(req)))
    check("③一般程式檔照舊要家", {"app/src/main/java/com/x/di/NetworkModule.kt", "PosTerminal/App.swift"} <= req, str(sorted(req)))
    check("④錨定跟對照表同義:androidTest 要在 src/ 底下、Tests 結尾要是頂層資料夾,其餘照舊要家",
          {"tools/androidTest/gen.kt", "ios/PosTerminalTests/Nested.swift", "src/features/abTests/Flag.kt"} <= req,
          str(sorted(req)))
    check("④b 只從「限 src/ 底下」的棧推資料夾名:Python 那份把 scripts 當測試資料夾,src/ 底下的 scripts 照舊要家(同模組 src/main 也有 .py 時也一樣)",
          "svc/src/scripts/build.py" in req, str(sorted(req)))
    check("④c 頂層 Tests 結尾的資料夾要旁邊有去掉結尾的同名資料夾(Xcode 的 App 配 AppTests、.NET 的 Foo 配 Foo.Tests):"
          "ABTests 旁邊沒有 AB,是 A/B 測試功能模組,照舊要家(代碼審正確性席的反例)",
          "ABTests/ExperimentManager.swift" in req, str(sorted(req)))
    check("④d 只對貢獻那個結尾的棧的副檔名算(Swift、C#):Python、Go 的業務檔放在 Tests 結尾的資料夾照舊要家——"
          "旁邊有同名資料夾也一樣(代碼審牽連席與接手的人席的反例)",
          {"PaymentGatewayTests/reconciliation.py", "LoadTests/db_schema.py",
           "CheckoutIntegrationTests/pricing_engine.go"} <= req, str(sorted(req)))
    check("④e 旁邊那個同名資料夾裡要真的有同一種副檔名的檔:scripts/ 只有 .py,scriptsTests/ 裡的 .cs 照舊要家(代碼審第二輪資安席的反例)",
          "scriptsTests/inject.cs" in req, str(sorted(req)))
    check("④f Gradle 那條:測試資料夾要緊接在 src 下一層,而且同一個模組的 src/main 要有同一種副檔名的檔——"
          "src/androidTest 裡的 .py、src/internal/androidTest 裡的 .go 照舊要家(代碼審第二輪邊界席、牽連席的反例);Java 的 androidTest 照認",
          {"tools/src/androidTest/backdoor.py", "backend/src/internal/androidTest/handler.go"} <= req, str(sorted(req)))
    check("④f2 Gradle 那條只認對照表那一棧的副檔名(Kotlin):同模組 src/main 混了 .py、.sh 時,androidTest 裡同副檔名的檔照舊要家"
          "(代碼審第三輪正確性、邊界、接手的人、資安四席的反例)",
          {"app/src/androidTest/scripts/evil.py", "mod/src/androidTest/setup.sh"} <= req, str(sorted(req)))
    check("④f4 同一個模組的 src/main 沒有 Kotlin 檔(只有資源)時,androidTest 裡的 Kotlin 檔照舊要家——旁邊要有同一種檔的程式目標",
          "lonely/src/androidTest/Orphan.kt" in req, str(sorted(req)))
    check("④f3 取捨釘住:對照表沒有那一棧的語言,測試輔助檔照舊要家——Xcode 測試資料夾裡的橋接標頭 .h"
          "(代碼審第三輪牽連席;寧可過嚴,逃生口是 node_home.ignore)",
          {"PosTerminalTests/BridgingHeader.h"} <= req, str(sorted(req)))
    check("④f3b Java 進對照表之後(2026-09-12 java-junit profile),Java 的 androidTest 輔助檔跟 Kotlin 同待遇、不要家——"
          "★這條是前提改變帶來的行為變化,不是守衛被放寬★:同模組 src/main 有 .java 才算",
          "feature/cart/src/androidTest/kotlin/FakeRepo.java" not in req, str(sorted(req)))
    check("④g 頂層資料夾就叫結尾樣式本身(UITests/、IntegrationTests/,前面沒有 App 名)、副檔名對得上的,照認(代碼審第二輪接手的人席)",
          not (set(bare) & req), str(sorted(req)))
    lay = m._nodehome_layout(["PosTerminal/App.swift", "PosTerminalTests/Fixture.SWIFT"])
    check("④h 副檔名比對不分大小寫(照測試地圖取副檔名那一支)", m._nodehome_is_test("PosTerminalTests/Fixture.SWIFT", lay), str(lay))
    check("④i 頂層資料夾清單共用一支、點開頭的不算(.git、.github 不是程式資料夾)",
          m._nodehome_top_dirs([".github/w/ci.yml", "a/b.py", "c.py"]) == {"a"}, str(m._nodehome_top_dirs([".github/w/ci.yml", "a/b.py", "c.py"])))
    # 漂移守衛:對照表之後多一個測試資料夾,這裡要跟著認
    miss, loose = [], []
    for name, prof in m.TEST_PROFILES.items():
        names = {d for inc, _exc in prof["dirs"].values() for d in inc if d}   # 同程式那一支:空字串資料夾名濾掉
        exts = sorted(prof["exts"])
        if prof["dir_mode"] == "suffix":
            for suf in names:
                lay = ({"Demo": set(exts) | {".py"}}, {})
                for ext in exts:
                    path = f"Demo{suf}/x{ext}"
                    if not m._nodehome_is_test(path, lay):
                        miss.append(path)
                if ".py" not in prof["exts"] and m._nodehome_is_test(f"Demo{suf}/x.py", lay):
                    loose.append(f"Demo{suf}/x.py")
        elif prof.get("rglob_under") == "src":
            for d in names:
                path = f"mod/src/{d}/x{exts[0]}"
                if not m._nodehome_is_test(path, ({}, {"mod/src": set(exts)})):
                    miss.append(path)
    check("⑤漂移守衛:對照表裡每個 src 底下的測試資料夾、每個頂層結尾樣式配它那一棧的每種副檔名都被認成測試", not miss, str(miss))
    check("⑤b 頂層結尾樣式不外溢到別棧的副檔名", not loose, str(loose))


def t_impact_home_confirmed_is_entry_and_pinned():
    """[S2][S3][S4][S5][S7] 確認過的家一定進必推名單(大檔除外),沒確認的家什麼都不做;
    每篇只出現一次;必推順序 事故 → 家 → 其餘;旋鈕關掉完全照原本。"""
    print("t_impact_home_confirmed_is_entry_and_pinned")
    import json as _j, subprocess as _sp, os as _os
    m = _load_lumos_inproc()
    root = _nh_repo()
    _nh_file(root, "src/pay.py")
    _nh_node(root, "金流規則", about=["src/pay.py"], body="計價寫在 `src/pay.py`,這篇講為什麼。")
    _nh_node(root, "沒提到的家", about=["src/pay.py"], body="這篇沒寫出那支檔。")
    _nh_node(root, "反引號提到", about=[], body="改的時候看一下 `src/pay.py`。")
    _nh_git(root, "add", "-A")
    def run(env_extra=None):
        e = dict(_os.environ); e.update(env_extra or {})
        r = _sp.run([sys.executable, GRAPHCTL, "impact", "--file", "src/pay.py", "--repo", str(root),
                     "--ranked", "--json"], capture_output=True, text=True, env=e)
        return _j.loads(r.stdout.strip().splitlines()[-1])
    d = run()
    by = {x["node"]: x for x in d["results"]}
    check("①確認過的家進必推名單,而且標了家", by.get("Systems/金流規則.md", {}).get("pinned") and by["Systems/金流規則.md"].get("home"), str(by.get("Systems/金流規則.md")))
    check("②沒確認的家不進必推、也不標家",
          not by.get("Systems/沒提到的家.md", {}).get("pinned") and not by.get("Systems/沒提到的家.md", {}).get("home"), str(by.get("Systems/沒提到的家.md")))
    check("③每篇只出現一次", len({x["node"] for x in d["results"]}) == len(d["results"]), str([x["node"] for x in d["results"]]))
    check("④只加不降:靠反引號進來的節點照舊在候選裡", "Systems/反引號提到.md" in by, str(list(by)))
    pins = [x["node"] for x in d["results"] if x["pinned"]]
    check("⑤必推名單裡家排在非事故的其他必推項之前", pins and pins[0] == "Systems/金流規則.md", str(pins))
    d0 = run({"LUMOS_IMPACT_HOME": "0"})
    by0 = {x["node"]: x for x in d0["results"]}
    check("⑥旋鈕關掉:家不保送、不標家,回到原本行為",
          not by0.get("Systems/金流規則.md", {}).get("pinned") and not by0.get("Systems/金流規則.md", {}).get("home"), str(by0.get("Systems/金流規則.md")))


def t_impact_about_max_has_floor():
    """[S4] 代碼審 r1 邊界席:大檔門檻設成 0 或負數時,「任何家數都算大檔」,
    等於把家這條入口對全 repo 靜默關掉,而使用者看不出來。門檻要有下限 1。"""
    print("t_impact_about_max_has_floor")
    root = _nh_repo()
    _nh_file(root, "src/pay.py")
    # 正文寫完整路徑但不加反引號:它只會從「家」這條路進來,不會被直接命中那條蓋過去,鑑別力才夠
    _nh_node(root, "唯一的家", about=["src/pay.py"], body="計價寫在 src/pay.py。")
    _nh_git(root, "add", "-A")
    def home_in(v):
        d = _home_impact(root, "src/pay.py", {"LUMOS_IMPACT_ABOUT_MAX": v})
        return any("唯一的家" in x["node"] and x.get("home") for x in d["results"]), d
    for v in ("0", "-1"):
        ok, d = home_in(v)
        check(f"①門檻給 {v}(無效值)要退回預設,不能把家這條入口對整個專案靜默關掉", ok, str(d)[:220])
    ok1, d1 = home_in("1")
    check("②使用者明講門檻 1 時照他的意思做(證明沒有把旋鈕整個廢掉)", not ok1, str(d1)[:220])


def t_home_audit_lumos_path_must_be_inside():
    """代碼審 r1 資安席(縱深防禦):抽查腳本會把 --lumos 指到的檔當程式執行,
    所以那個參數只收專案裡的路徑,不收外面的。"""
    print("t_home_audit_lumos_path_must_be_inside")
    import subprocess as _sp, tempfile as _tf
    outside = Path(_tf.mkdtemp()) / "evil.py"
    outside.write_text("print('x')\n", encoding="utf-8")
    root = _nh_repo()
    r = _sp.run([sys.executable, _HOME_AUDIT, "sample", "--vault", str(root / "docs" / "kg-knowledge"),
                 "--seed", "1", "--repo", str(root), "--lumos", str(outside)], capture_output=True, text=True)
    check("①指到專案外面的檔 → 擋下", r.returncode == 2 and "只能指專案裡的檔" in r.stderr,
          f"rc={r.returncode}\n{r.stderr[:300]}")


def t_impact_repo_files_reads_bytes():
    """[S1] 代碼審 r1 邊界席:受版控檔清單用文字模式讀會把非 UTF-8 檔名換成替代字元,
    那個檔從此永遠比對不到自己。要用位元組讀、自己解碼(同檔案的 _nodehome_git 早就這樣做)。"""
    print("t_impact_repo_files_reads_bytes")
    src = (Path(GRAPHCTL).resolve()).read_text(encoding="utf-8")
    i = src.find("def _impact_repo_files(")
    seg = src[i:i + 1200]
    check("①不用文字模式讀 git 輸出", 'text=True' not in seg, seg[:400])
    check("②走既有那支位元組讀的 git 包裝,不自己再開一種", "_nodehome_git(" in seg and '"-z"' in seg, seg[:500])
    # 行為對照:一般檔名照樣列得出來(證明改法沒把功能弄壞)
    root = _nh_repo()
    _nh_file(root, "src/pay.py")
    _nh_git(root, "add", "-A")
    m = _load_lumos_module()
    check("③一般檔名照樣讀得到", "src/pay.py" in m._impact_repo_files(str(root)),
          str(m._impact_repo_files(str(root)))[:200])


def t_impact_home_cap_for_big_files():
    """[S4] 大檔(家 ≥ LUMOS_IMPACT_ABOUT_MAX)的家不當入口:不新增、不升級;已經是候選的確認家只標記。"""
    print("t_impact_home_cap_for_big_files")
    import json as _j, subprocess as _sp
    m = _load_lumos_inproc()
    root = _nh_repo()
    _nh_file(root, "src/big.py")
    for i in range(9):
        _nh_node(root, f"大檔的家{i}", about=["src/big.py"], body="這篇講 `src/big.py` 的一部分。")
    _nh_git(root, "add", "-A")
    r = _sp.run([sys.executable, GRAPHCTL, "impact", "--file", "src/big.py", "--repo", str(root), "--ranked", "--json"],
                capture_output=True, text=True)
    d = _j.loads(r.stdout.strip().splitlines()[-1])
    pins = [x for x in d["results"] if x["pinned"]]
    check("①家 9 篇(≥8)時一篇都不保送", not pins, str([x["node"] for x in pins]))
    check("②但已經是候選的確認家仍標了家(給人看)", all(x.get("home") for x in d["results"]), str(d["results"][:2]))


def t_impact_hook_shows_home_label():
    """[S8] 認出來了要看得到:Edit 前推的那份清單、波及計算的人讀輸出(單檔與多檔)都要標出「這篇是這支檔的家」,
    而且必看那段的開場白不能只講合約和事故——不然人看到一篇不帶合約的節點會以為工具亂推。"""
    print("t_impact_hook_shows_home_label")
    from importlib.machinery import SourceFileLoader
    import subprocess as _sp
    hook_path = str(Path(__file__).resolve().parent / "hooks" / "claude" / "impact-hook.py")
    m = SourceFileLoader("impact_hook_home", hook_path).load_module()
    ctx = m.build_ranked_context({"results": [
        {"node": "Systems/管這支的.md", "kind": "home", "pinned": True, "score": 0.0, "home": True},
        {"node": "Systems/只是提到.md", "kind": "direct", "pinned": True, "score": 0.3, "contract": "INVARIANT"},
        {"node": "Systems/大檔的家.md", "kind": "direct", "pinned": False, "score": 0.5, "home": True},
        {"node": "Systems/家又直接.md", "kind": "direct", "pinned": True, "score": 0.4, "home": True},
    ], "meta": {}})
    l_home = next((l for l in ctx.splitlines() if "管這支的" in l), "")
    l_other = next((l for l in ctx.splitlines() if "只是提到" in l), "")
    l_free = next((l for l in ctx.splitlines() if "大檔的家" in l), "")
    check("①必看那段:是家的那行標出來", "★家★" in l_home, l_home)
    check("②不是家的那行不要亂標", "★家★" not in l_other, l_other)
    check("③沒升上必看的家(大檔)在下面那段也標得出來", "★家★" in l_free, l_free)
    # ★釘住「標記跟種類詞之間有空白」★:上一版印成「★家★直接」黏一串,而當時的斷言只做子字串比對,
    # 所以照樣判過(代碼審 r1 合約席抓到、r2 驗收席指出修完仍沒人釘)。
    l_both = next((l for l in ctx.splitlines() if "家又直接" in l), "")
    check("③-1 必看那段:標記跟種類詞之間要有空白,不能黏成一串",
          "★家★直接" not in l_both and "★家★ 直接" in l_both, repr(l_both))
    check("③-2 可選名單那段也一樣",
          "★家★直接" not in l_free and "★家★ 直接" in l_free, repr(l_free))
    check("④必看那段的開場白有提到家", "家" in next((l for l in ctx.splitlines() if "必看" in l), ""),
          next((l for l in ctx.splitlines() if "必看" in l), ""))
    root = _nh_repo()
    _nh_file(root, "src/pay.py"); _nh_file(root, "src/other.py")
    _nh_node(root, "計價規則", about=["src/pay.py"], body="計價在 `src/pay.py`。")
    _nh_git(root, "add", "-A"); _nh_git(root, "commit", "-qm", "base")
    r = _sp.run([sys.executable, GRAPHCTL, "impact", "--file", "src/pay.py", "--ranked", "--repo", str(root)],
                capture_output=True, text=True)
    _l5 = next((l for l in r.stdout.splitlines() if "計價規則" in l), "")
    check("⑤單檔的人讀輸出標出家", "★家★" in _l5, r.stdout[:300])
    check("⑤-1 單檔輸出的標記也不能跟種類詞黏在一起",
          "★家★直接" not in _l5 and "★家★ 直接" in _l5, repr(_l5))
    _nh_file(root, "src/pay.py", "x = 2\n")
    _nh_git(root, "add", "-A"); _nh_git(root, "commit", "-qm", "change")
    r2 = _sp.run([sys.executable, GRAPHCTL, "impact", "--diff", "HEAD~1..HEAD", "--repo", str(root)],
                 capture_output=True, text=True)
    _l6 = next((l for l in r2.stdout.splitlines() if "計價規則" in l), "")
    check("⑥多檔的人讀輸出也標出家", "★家★" in _l6, r2.stdout[:300])
    check("⑥-1 多檔輸出的標記也不能跟種類詞黏在一起",
          "★家★直接" not in _l6 and "★家★ 直接" in _l6, repr(_l6))


def t_pinned_wording_mentions_home():
    """[S8] 講到「必推名單」的地方措辭要一起改:家不一定帶合約、也不一定出過事故,
    只說「帶合約或事故」會讓人以為多出來的那幾篇是工具亂推(同步漏掉散落的列舉句是本 repo 的老帳)。"""
    print("t_pinned_wording_mentions_home")
    root = Path(__file__).resolve().parent
    lumos_src = (root / "lumos").read_text(encoding="utf-8")
    sync_src = (root / "hooks" / "claude" / "check-graph-sync.py").read_text(encoding="utf-8")
    for name, src, old in (
        ("風險掃描送審前的提示", lumos_src, "帶硬合約或出過事故的一定要看"),
        ("風險掃描叫人貼進派工詞那句", lumos_src, "帶合約/事故的那幾篇"),
        ("派工鏡頭計劃模式的空結果", lumos_src, "沒牽到任何帶合約/事故的節點"),
        ("寫回圖譜時的點名提示", lumos_src, "(合約 / 事故 / 直接相依)"),
        ("提交前提醒動錯篇那句", sync_src, "(合約 / 事故 / 直接相依)"),
    ):
        check(f"{name}:舊措辭已改掉", old not in src, old)
    check("風險掃描的提示改成有講到家", "的家" in lumos_src[lumos_src.index("派審查員之前"):][:400],
          lumos_src[lumos_src.index("派審查員之前"):][:400])
    check("提交前提醒改成有講到家", "的家" in sync_src[sync_src.index("這一輪動了筆記") - 40:][:300],
          sync_src[sync_src.index("這一輪動了筆記") - 40:][:300])


def t_impact_home_non_code_file():
    """[S16] 家對照表不挑副檔名:版面檔、導覽圖這種非程式檔只要寫進某篇的 about_code,
    推送前的波及計算與派工鏡頭就會把那篇推出來(改檔當下那支 hook 的觸發範圍不在本案)。"""
    print("t_impact_home_non_code_file")
    import json as _j, subprocess as _sp
    root = _nh_repo()
    _nh_file(root, "app/res/layout/pay.xml", "<x/>\n")
    _nh_node(root, "結帳版面", about=["app/res/layout/pay.xml"], body="版面在 `app/res/layout/pay.xml`。")
    _nh_git(root, "add", "-A"); _nh_git(root, "commit", "-qm", "base")
    r = _sp.run([sys.executable, GRAPHCTL, "impact", "--file", "app/res/layout/pay.xml", "--ranked",
                 "--repo", str(root), "--json"], capture_output=True, text=True)
    d = _j.loads(r.stdout.strip().splitlines()[-1])
    node = next((x for x in d.get("results", []) if "結帳版面" in x["node"]), None)
    check("①非程式檔也推得出它的家", node is not None and node.get("home") and node.get("pinned"), str(d)[:200])
    _nh_file(root, "app/res/layout/pay.xml", "<y/>\n")
    _nh_git(root, "add", "-A"); _nh_git(root, "commit", "-qm", "change")
    r2 = _sp.run([sys.executable, GRAPHCTL, "impact", "--diff", "HEAD~1..HEAD", "--repo", str(root), "--json"],
                 capture_output=True, text=True)
    d2 = _j.loads(r2.stdout.strip().splitlines()[-1])
    check("②推送前的波及計算也推得出來",
          any(x.get("home") for x in d2.get("results", []) if "結帳版面" in x["node"]), str(d2)[:240])


def t_nodehome_regen_gate_only_for_home_status():
    """[S11] 代碼審 r1 blocker:新蓋「從程式重建」章那條擋,只該管「能當家」的節點。
    還在規劃中(planned)、或已作廢的節點本來就不是任何一支檔的家,拿這條擋它等於擋錯人。"""
    print("t_nodehome_regen_gate_only_for_home_status")
    root = _nh_repo()
    _nh_base(root)
    _nh_node(root, "還在規劃的", about=(), status="planned", body="之後再說。")
    _nh_commit(root, "先有一篇規劃中的")
    _nh_node(root, "還在規劃的", about=(), status="planned", body="之後再說。", extra="regen: from-scratch/2026-09-12")
    _nh_file(root, "src/a.py", "x = 3\n")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("①規劃中的節點蓋了章也不擋", rc == 0 and "還在規劃的" not in out, f"rc={rc}\n" + out[-700:])
    # 對照:同一篇升成現況(doing)就照擋——證明上面不是因為這條規則整個沒作用
    _nh_node(root, "還在規劃的", about=(), status="doing", body="之後再說。", extra="regen: from-scratch/2026-09-12")
    _nh_git(root, "add", "-A")
    rc2, out2 = _nh_check(root)
    check("②對照:升成現況就擋得到(證明這條規則還活著)", rc2 != 0 and "還在規劃的" in out2, f"rc={rc2}\n" + out2[-700:])


def t_nodehome_unmentioned_only_for_home_nodes():
    """[S15] 代碼審 r1:「管了卻沒提到檔名」的提醒只該對能當家的節點發。
    計劃筆記從機制上就推不出來,對它講「會被推到看的人眼前」是假話。"""
    print("t_nodehome_unmentioned_only_for_home_nodes")
    root = _nh_repo()
    _nh_base(root)
    _nh_node(root, "某案_計劃", typ="project", folder="Projects", resp=None, about=["src/b.py"],
             summary="KEY:試", body="這篇沒寫出那支檔。")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("①計劃筆記不唸", "某案_計劃" not in out, out[-700:])


def t_nodehome_unmentioned_matches_whole_name():
    """[S15] 代碼審 r1:判「有沒有提到這支檔」要整詞比對。
    新掛 a.py、正文只寫了 xa.py,子字串比對會判成「有提到」,提醒就被吃掉。"""
    print("t_nodehome_unmentioned_matches_whole_name")
    root = _nh_repo()
    _nh_base(root)
    _nh_file(root, "src/a2.py"); _nh_file(root, "src/xa2.py")
    _nh_node(root, "只提到長的那支", about=["src/b.py", "src/a2.py"],
             body="實作在 `src/b.py`,另外還有 `src/xa2.py`。")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("①只提到 xa2.py 不算提到 a2.py", "src/a2.py" in out and "沒提到" in out, out[-800:])


def t_doctor_lists_unmentioned_home_pairs():
    """[S15] 代碼審 r1:健檢那半(掃全部已提交節點的舊帳)原本零測試覆蓋——整段拿掉照樣全綠。
    它跟提交前那半是兩份獨立實作,各自要有測試釘住。"""
    print("t_doctor_lists_unmentioned_home_pairs")
    import subprocess as sp
    root = _nh_repo()
    _nh_base(root)
    _nh_file(root, "src/silent.py")
    _nh_node(root, "沒提到它管的檔", about=["src/silent.py"], body="這篇講一些別的事。")
    _nh_node(root, "有提到它管的檔", about=["src/a.py"], body="實作在 `src/a.py`。")
    _nh_commit(root, "上線前就在的舊帳")
    r = sp.run([sys.executable, GRAPHCTL, "doctor", "--verbose"], capture_output=True, text=True, cwd=str(root))
    seg = r.stdout[r.stdout.find("[S11]"):]
    seg = seg[:seg.find("\n[", 1)] if "\n[" in seg[1:] else seg
    check("①健檢列出「管了卻沒提到檔名」的舊帳",
          "沒提到它管的檔" in seg and "src/silent.py" in seg, seg[-800:])
    check("②有提到的那篇不列", "有提到它管的檔" not in seg, seg[-800:])
    check("③是提醒不是擋(健檢不因為這段就判不健康)", r.returncode == 0, f"rc={r.returncode}")


def t_nodehome_new_home_unmentioned_reminds():
    """[S15] 這次新掛進某篇 about_code 的檔,那篇的摘要與正文卻連檔名都沒提到 → 提醒(不擋)。
    家從此一定推,隨手塞一支檔進去就等於把無關的篇推到別人眼前;寫入當下講一句最便宜。"""
    print("t_nodehome_new_home_unmentioned_reminds")
    root = _nh_repo()
    _nh_base(root)
    _nh_file(root, "src/c.py"); _nh_file(root, "src/d.py")
    # A 多管一支 c.py,正文有寫出來;B 多管一支 d.py,正文完全沒提
    _nh_node(root, "A", about=["src/a.py", "src/c.py"], body="實作在 `src/a.py`,另一半在 `src/c.py`。")
    _nh_node(root, "B", about=["src/b.py", "src/d.py"], body="實作在 `src/b.py`。")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("①正文沒提到的那支 → 提醒", "src/d.py" in out and "沒提到" in out, out[-700:])
    check("②正文有寫出來的那支 → 不唸", "src/c.py" not in out, out[-700:])
    check("③只提醒不擋", rc == 0, f"rc={rc}\n" + out[-400:])
    check("④指路兩條:寫一句它負責什麼,或改掛真的在講它的那篇",
          "負責" in out and "改掛" in out, out[-700:])


def _newsys_then_stage(root, name, code):
    """照擋下訊息教的指令建一篇 Systems(lumos new system --code --responsibility),不手改,直接 git add。"""
    import subprocess as sp
    r = sp.run([sys.executable, GRAPHCTL, "--vault", str(root / "docs" / "kg-knowledge"), "new", "system", name,
                "--code", code, "--responsibility", "負責建置腳本怎麼跑,不負責程式本身的行為"],
               capture_output=True, text=True, cwd=str(root))
    _nh_git(root, "add", "-A")
    return r


def t_newsys_skeleton_exemption_only_new_and_empty():
    """範本空殼不唸的豁免,兩個條件各自守住(代碼審 r1:原測試的對照組都有正文,分不出拿掉哪個條件)。
    輸入:①空殼節點先提交,下一次 lumos append 多掛一支檔、正文仍空 ②新建節點,摘要寫了真內容、正文只有標題。
    預期:①照唸多掛的檔(只豁免這次才新建的,舊空殼不算)②照唸(摘要有字就不是空殼)。判準來源:Issue〈修法〉「舊節點多掛一支沒提到照唸」「只豁免範本空殼」。"""
    import subprocess as sp, re as _re
    root = _ns_repo()
    _nh_file(root, "gradlew", "#!/bin/sh\n")
    _nh_file(root, "tools/b.sh", "#!/bin/sh\n")
    r = _newsys_then_stage(root, "建置腳本", "gradlew")
    check("★前置★ new system 建好", r.returncode == 0, r.stdout + r.stderr)
    _nh_git(root, "commit", "-qm", "c", "--no-verify")
    ra = sp.run([sys.executable, GRAPHCTL, "--vault", str(root / "docs" / "kg-knowledge"), "append", "建置腳本", "about_code", "tools/b.sh"],
                capture_output=True, text=True, cwd=str(root))
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("★前置★ append 成功、節點仍是空殼", ra.returncode == 0, ra.stdout + ra.stderr)
    check("舊的空殼節點多掛一支、正文沒提 → 照唸", "tools/b.sh" in out and "沒提到" in out, out[-800:])
    _nh_git(root, "commit", "-qm", "c2", "--no-verify")
    _nh_file(root, "tools/gen.sh", "#!/bin/sh\n")
    r2 = _newsys_then_stage(root, "產生器", "tools/gen.sh")
    note = root / "docs" / "kg-knowledge" / "Systems" / "產生器.md"
    txt = note.read_text(encoding="utf-8")
    txt2, n = _re.subn(r"^(\s*)WHY:\s*$", r"\1WHY:產生設定檔的流程改由這篇管 [出處:人工] [因:測試]", txt, count=1, flags=_re.M)
    check("★前置★ 新節點建好、摘要的 WHY 佔位行換成真內容", r2.returncode == 0 and n == 1, txt[:600])
    note.write_text(txt2, encoding="utf-8")
    _nh_git(root, "add", "-A")
    rc2, out2 = _nh_check(root)
    check("新節點摘要寫了內容、正文只有標題、沒提到它管的檔 → 照唸", "tools/gen.sh" in out2 and "沒提到" in out2, out2[-800:])
    m = _load_lumos()
    skel = "---\ntype: system\nsummary: |-\n  WHY:\n  RULE:\n  SEE:\n---\n# X\n"
    check("空殼判法:範本的已知前綴、冒號後空 → 是空殼", m._nodehome_is_skeleton(skel) is True, skel)
    check("空殼判法:不認得的前綴(TODO:)不算佔位行 → 不是空殼(跟 lint 那條路同一判法)",
          m._nodehome_is_skeleton(skel.replace("  SEE:\n", "  TODO:\n")) is False, "")


def t_newsys_template_placeholder_rule_not_hinted_at_commit():
    """new system 範本留空的 RULE: 佔位行,提交時不唸(Issues/new-system範本一建好就被提交提醒唸)。
    輸入:①new system 建好直接提交 ②對照:同一篇把 RULE 行填了內容但缺 since/retire。
    預期:①提交前那道(note-shape --staged)不唸 RULE 缺鍵;②照唸——空的才跳過,有寫的照查。判準:lint 那條路的「冒號後空的不查」。"""
    root = _ns_repo()
    _nh_file(root, "gradlew", "#!/bin/sh\n")
    r = _newsys_then_stage(root, "建置腳本", "gradlew")
    check("★前置★ new system 建好", r.returncode == 0, r.stdout + r.stderr)
    note = root / "docs" / "kg-knowledge" / "Systems" / "建置腳本.md"
    check("★前置★ 範本真的留了空的 RULE: 佔位行", "\n  RULE:\n" in note.read_text(encoding="utf-8"), note.read_text(encoding="utf-8"))
    rc, out = _ns(root)
    check("範本的空 RULE: 行:提交時不唸缺 since/retire", "RULE" not in out, out[-800:])
    txt = note.read_text(encoding="utf-8").replace("\n  RULE:\n", "\n  RULE:建置一律走 wrapper [依據:人]\n")
    note.write_text(txt, encoding="utf-8")
    _nh_git(root, "add", "-A")
    rc2, out2 = _ns(root)
    check("對照:填了內容但缺鍵的 RULE 行照唸", "RULE" in out2 and "since" in out2, out2[-800:])


def t_newsys_code_not_hinted_unmentioned_at_commit():
    """new system --code 建的節點,提交時不唸「多管了某檔但正文沒提到」(Issues/new-system範本一建好就被提交提醒唸)。
    輸入:①new system --code gradlew 建好直接提交 ②對照:既有節點 A 這次多掛一支 src/z.py、正文沒提。
    預期:①不唸 gradlew;②照唸 src/z.py(隨手塞檔進舊篇的提醒不能一起被拿掉)。"""
    root = _ns_repo()
    _nh_file(root, "gradlew", "#!/bin/sh\n")
    r = _newsys_then_stage(root, "建置腳本", "gradlew")
    check("★前置★ new system 建好", r.returncode == 0, r.stdout + r.stderr)
    rc, out = _nh_check(root)
    check("剛建的節點:不唸多管了 gradlew 卻沒提到", "沒提到" not in out, out[-800:])
    _nh_git(root, "commit", "-qm", "c", "--no-verify")
    _nh_file(root, "src/z.py")
    _nh_node(root, "A", about=["src/a.py", "src/z.py"], body="實作在 `src/a.py`。")
    _nh_git(root, "add", "-A")
    rc2, out2 = _nh_check(root)
    check("對照:舊節點多掛一支、正文沒提 → 照唸", "src/z.py" in out2 and "沒提到" in out2, out2[-800:])
    _nh_git(root, "commit", "-qm", "c2", "--no-verify")
    _nh_file(root, "tools/gen.sh", "#!/bin/sh\n")
    r3 = _newsys_then_stage(root, "產生器", "tools/gen.sh")
    note3 = root / "docs" / "kg-knowledge" / "Systems" / "產生器.md"
    note3.write_text(note3.read_text(encoding="utf-8") + "\n這篇講別的流程,沒寫出它管的檔。\n", encoding="utf-8")
    _nh_git(root, "add", "-A")
    rc3, out3 = _nh_check(root)
    check("對照:新節點寫了正文卻沒提到它管的檔 → 照唸(只豁免範本空殼)",
          r3.returncode == 0 and "tools/gen.sh" in out3 and "沒提到" in out3, out3[-800:])


def _nh_regen(root, name, about=(), resp=None, regen="from-scratch/2026-09-12", body="從程式重建。"):
    """蓋了「從程式重建」章的 Systems 節點(regen 欄)。"""
    return _nh_node(root, name, about=about, resp=resp, body=body,
                    extra=f"regen: {regen}")


def t_nodehome_new_regen_node_requires_about_code():
    """[S11] 這次新蓋「從程式重建」章的節點,about_code 空的、又沒寫負責範圍 → 擋。
    還原節點是圖譜重生的起點,一開始就沒說自己管哪些檔,之後每一次寫回都不知道該落哪。"""
    print("t_nodehome_new_regen_node_requires_about_code")
    root = _nh_repo()
    _nh_base(root)
    # 既有節點,這次才第一次蓋章:about_code 空、負責範圍沿用舊文字(沒交代為什麼不管檔)
    _nh_node(root, "老篇", about=["src/b.py"], body="講 `src/b.py`。")
    _nh_commit(root, "先有一篇老的")
    _nh_regen(root, "老篇", about=(), resp="負責這一塊的程式規則,不管畫面長怎樣", body="從程式重建。")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("①既有節點這次才蓋章、沒列檔又沒交代 → 擋", rc != 0 and "老篇" in out, f"rc={rc}\n" + out[-900:])
    check("②擋下訊息指路兩條(補檔 / 寫負責範圍)",
          "about_code" in out and "responsibility" in out, out[-900:])


def t_nodehome_regen_theme_node_with_responsibility_passes():
    """[S11] 真的不管檔的主題型還原節點:負責範圍寫明「為什麼不管檔」就放行——
    明文、審得到,跟每支檔有家「越界唯一合法寫法是寫明文」同一個精神。
    另外釘住去重:新開的還原節點同時命中既有那條「新開沒寫負責範圍」時只報一條。"""
    print("t_nodehome_regen_theme_node_with_responsibility_passes")
    root = _nh_repo()
    _nh_base(root)
    _nh_node(root, "老篇二", about=["src/b.py"], body="講 `src/b.py`。")
    _nh_commit(root, "先有一篇老的")
    _nh_regen(root, "老篇二", about=(), resp="只整理跨模組的流程脈絡,不管任何一支檔,實作細節看各模組自己那篇")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("①寫明為什麼不管檔 → 放行", rc == 0, f"rc={rc}\n" + out[-900:])
    root2 = _nh_repo()
    _nh_base(root2)
    _nh_regen(root2, "全新還原篇", about=(), resp=None)
    _nh_git(root2, "add", "-A")
    rc2, out2 = _nh_check(root2)
    check("②新開的還原節點照樣擋", rc2 != 0 and "全新還原篇" in out2, f"rc={rc2}\n" + out2[-900:])
    check("③同一篇不報兩條(既有「新開沒寫負責範圍」那條優先)",
          out2.count("全新還原篇") == 1, out2[-900:])


def t_nodehome_legacy_regen_node_only_listed():
    """[S11] 上線前就蓋了章沒填的舊節點:健檢列出、不擋(同每支檔有家的舊帳處理)。"""
    print("t_nodehome_legacy_regen_node_only_listed")
    import subprocess as sp
    root = _nh_repo()
    _nh_base(root)
    _nh_regen(root, "舊還原篇", about=(), resp=None)
    _nh_commit(root, "上線前就在的舊帳")
    _nh_file(root, "src/a.py", "x = 9\n")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("①沒動它的時候不擋", rc == 0 and "舊還原篇" not in out, f"rc={rc}\n" + out[-600:])
    r = sp.run([sys.executable, GRAPHCTL, "doctor"], capture_output=True, text=True, cwd=str(root))
    check("②健檢把這種舊帳列出來", "舊還原篇" in r.stdout and "重建" in r.stdout,
          r.stdout[-1200:] + r.stderr[-300:])


_HOME_AUDIT = str(Path(__file__).resolve().parent.parent / "governance" / "eval" / "home_audit.py")


def t_home_audit_sample_is_reproducible():
    """[S14] 抽查腳本:同一個種子抽出同一批(換種子會不一樣),每對附那篇的 KEY 行與那支檔開頭幾行。
    抽樣不可重現的話,「這次抽到的錯誤率」就沒辦法被別人覆核。"""
    print("t_home_audit_sample_is_reproducible")
    import json as _j, subprocess as _sp
    root = _nh_repo()
    for i in range(6):
        _nh_file(root, f"src/m{i}.py", f"# 模組 {i}\nx = {i}\n")
        _nh_node(root, f"模組{i}", about=[f"src/m{i}.py"], summary=f"KEY:模組 {i} 的規則",
                 body=f"實作在 `src/m{i}.py`。")
    def sample(seed, n=3):
        r = _sp.run([sys.executable, _HOME_AUDIT, "sample", "--vault", str(root / "docs" / "kg-knowledge"),
                     "--seed", str(seed), "--n", str(n), "--repo", str(root), "--lumos", GRAPHCTL],
                    capture_output=True, text=True)
        return _j.loads(r.stdout) if r.returncode == 0 else {"err": r.stderr}
    a, b, c = sample(7), sample(7), sample(99)
    check("①同一個種子抽出同一批", [x["file"] for x in a.get("pairs", [])] == [x["file"] for x in b.get("pairs", [])],
          str(a)[:200])
    check("②抽到的對數是 --n 給的", len(a.get("pairs", [])) == 3, str(len(a.get("pairs", []))))
    check("③總共幾對也說出來", a.get("total_pairs") == 6, str(a.get("total_pairs")))
    check("④換種子抽到不一樣的批(6 對抽 3 對,同批的機率 1/20)",
          [x["file"] for x in c.get("pairs", [])] != [x["file"] for x in a.get("pairs", [])], str(c)[:200])
    one = a.get("pairs", [{}])[0]
    check("⑤每對附那篇的 KEY 行", one.get("key", "").startswith("KEY:"), str(one)[:200])
    check("⑥每對附那支檔開頭", "模組" in one.get("head", ""), str(one.get("head"))[:120])
    check("⑦verdict 留白給審查員填", one.get("verdict") == "", str(one.get("verdict")))
    full = sample(7, n=0)
    check("⑧不給數量就是全部配對", len(full.get("pairs", [])) == 6, str(len(full.get("pairs", []))))


def t_home_audit_tally_counts():
    """[S14] 判定收回來要照「否、判不準、是」排(人從上往下看),給了人裁檔就算錯誤率——
    「超過一成先修家再上線」就是對這個數字。"""
    print("t_home_audit_tally_counts")
    import json as _j, subprocess as _sp
    d = Path(tempfile.mkdtemp(prefix="gctl-homeaudit-"))
    rows = [{"id": "p001", "file": "src/a.py", "node": "Systems/A.md", "key": "KEY:甲", "head": "", "verdict": "是"},
            {"id": "p002", "file": "src/b.py", "node": "Systems/B.md", "key": "KEY:乙", "head": "", "verdict": "否"},
            {"id": "p003", "file": "src/c.py", "node": "Systems/C.md", "key": "KEY:丙", "head": "", "verdict": "判不準"},
            {"id": "p004", "file": "src/d.py", "node": "Systems/D.md", "key": "KEY:丁", "head": "", "verdict": ""}]
    f = d / "verdicts.json"
    f.write_text(_j.dumps({"seed": 7, "pairs": rows}, ensure_ascii=False), encoding="utf-8")
    r = _sp.run([sys.executable, _HOME_AUDIT, "tally", str(f)], capture_output=True, text=True)
    lines = [l for l in r.stdout.splitlines() if l.startswith("  [")]
    check("①照 否 → 判不準 → 是 排",
          [l.split()[1] for l in lines][:3] == ["p002", "p003", "p001"], r.stdout)
    check("②沒填判定的排最後、而且點名", lines[-1].split()[1] == "p004" and "還有 1 對沒填判定" in r.stdout, r.stdout)
    check("③數出各判定幾對", "判「否」1 對" in r.stdout and "判「是」1 對" in r.stdout, r.stdout)
    check("④沒給人裁檔就不算錯誤率", "錯誤率" not in r.stdout, r.stdout)
    rul = d / "ruling.json"
    rul.write_text(_j.dumps({"wrong": ["p002"]}), encoding="utf-8")
    r2 = _sp.run([sys.executable, _HOME_AUDIT, "tally", str(f), "--ruling", str(rul)], capture_output=True, text=True)
    check("⑤錯誤率 = 人裁判錯的 ÷ 總對數", "1 對 ÷ 總共 4 對 = 25.0%" in r2.stdout, r2.stdout)
    check("⑥超過一成要講出來", "超過一成" in r2.stdout, r2.stdout)
    rul.write_text(_j.dumps({"wrong": []}), encoding="utf-8")
    r3 = _sp.run([sys.executable, _HOME_AUDIT, "tally", str(f), "--ruling", str(rul)], capture_output=True, text=True)
    check("⑦沒超過一成也講出來", "沒超過一成" in r3.stdout, r3.stdout)


def t_new_system_without_code_reminds():
    """[S13] 開新的 Systems 節點卻沒說它管哪幾支檔 → 印一句提醒(不擋)。
    不管任何程式檔的節點通常是「主題」不是「模組」;真要這樣,理由要寫在負責範圍裡。"""
    print("t_new_system_without_code_reminds")
    v = mkvault()
    r = run(v, "new", "system", "沒帶檔的")
    check("①沒帶 --code → 提醒", "about_code" in r.stdout + r.stderr and "主題" in r.stdout + r.stderr,
          (r.stdout + r.stderr)[-600:])
    check("②只提醒不擋", r.returncode == 0, f"rc={r.returncode}")
    (v / "code.py").write_text("x = 1\n", encoding="utf-8")
    r2 = run(v, "new", "system", "有帶檔的", "--code", "code.py")
    check("③帶了 --code 就不唸", "主題" not in r2.stdout + r2.stderr, (r2.stdout + r2.stderr)[-400:])
    r3 = run(v, "new", "issue", "事故篇")
    check("④只對 Systems 唸(事故篇不唸)", "主題" not in r3.stdout + r3.stderr, (r3.stdout + r3.stderr)[-400:])


_SOP_FILES = ("skills/lumos-project-notes/commands/09-節點還原.md",
              "skills/lumos-project-notes/reference.md")


def _sop_texts():
    root = Path(__file__).resolve().parent.parent
    return {f: (root / f).read_text(encoding="utf-8") for f in _SOP_FILES}


def t_restore_sop_requires_about_code():
    """[S12] 節點還原 SOP:第 4 步寫明 about_code 是必要條件、第 6 步出口要看健檢不再列為沒家。
    還原是圖譜重生的起點——那一刻沒說自己管哪些檔,之後每次寫回都不知道該落哪篇。
    快查表與完整版兩處都要有(散落的列舉表漏改是本 repo 的老帳)。"""
    print("t_restore_sop_requires_about_code")
    for f, t in _sop_texts().items():
        short = f.rsplit("/", 1)[-1]
        check(f"①{short}:第 4 步寫明帶檔是必要條件", "必要條件" in t and "--code" in t, t[:0] or short)
        check(f"②{short}:真的不管檔要寫理由", "不管檔" in t, short)
        check(f"③{short}:出口要看健檢不再列為沒家", "node_home.ignore" in t, short)


def t_restore_sop_wiring_and_resource_homes():
    """[S17] SOP 同一步加「跟著誰住」的慣例:組裝檔(依賴注入那種)跟著它接起來的東西住、
    版面檔這類非程式檔列進用它的那篇。不寫清楚的話,一支組裝檔會被掛進每個功能節點——家太多等於沒家。"""
    print("t_restore_sop_wiring_and_resource_homes")
    for f, t in _sop_texts().items():
        short = f.rsplit("/", 1)[-1]
        check(f"①{short}:講了組裝檔跟著誰住", "組裝" in t and "注入" in t, short)
        check(f"②{short}:講了非程式檔(版面、導覽圖)可以列進用它的那篇", "版面" in t, short)
        check(f"③{short}:警告一支組裝檔別掛進每個功能節點", "家太多" in t, short)


def _home_impact(root, rel, env_extra=None, ranked=True):
    import json as _j, subprocess as _sp, os as _os
    e = dict(_os.environ); e.update(env_extra or {})
    args = [sys.executable, GRAPHCTL, "impact", "--file", rel, "--repo", str(root), "--json"]
    if ranked:
        args.append("--ranked")
    r = _sp.run(args, capture_output=True, text=True, env=e)
    out = r.stdout.strip().splitlines()
    if not out:
        raise AssertionError(f"impact 沒有輸出(rc={r.returncode}):{r.stderr[-400:]}")
    return _j.loads(out[-1])


def t_impact_home_unconfirmed_not_pinned():
    """[S2] 分兩級:只有「確認過的家」保送。確認=那篇的摘要或正文寫出完整路徑,
    或反引號裡寫出在受版控檔裡唯一的裸檔名。光是把檔填進 about_code 不算——
    填錯的家大多就落在這一級,保送它等於把無關的筆記推到人眼前。"""
    print("t_impact_home_unconfirmed_not_pinned")
    root = _nh_repo()
    _nh_file(root, "src/pay.py")
    _nh_file(root, "legacy/pay.py")         # 同名檔:裸檔名不唯一,反引號寫 `pay.py` 不算確認
    _nh_node(root, "只填欄位", about=["src/pay.py"], body="這篇沒寫出那支檔。")
    _nh_node(root, "正文寫全路徑", about=["src/pay.py"], body="計價寫在 src/pay.py,這篇講為什麼。")
    _nh_node(root, "反引號寫裸檔名", about=["src/pay.py"], body="細節在 `pay.py`。")
    _nh_node(root, "欄位裡有但正文只有欄位", about=["src/pay.py"],
             summary="FLOW:x\nKEY:這篇管 src/pay.py [test:t_x]")
    _nh_git(root, "add", "-A")
    by = {x["node"]: x for x in _home_impact(root, "src/pay.py")["results"]}
    check("①只填欄位、正文沒提 → 不保送也不標家",
          not by.get("Systems/只填欄位.md", {}).get("home"), str(by.get("Systems/只填欄位.md")))
    check("②正文寫出完整路徑(沒反引號也算) → 確認,保送",
          by.get("Systems/正文寫全路徑.md", {}).get("home") and by["Systems/正文寫全路徑.md"]["pinned"],
          str(by.get("Systems/正文寫全路徑.md")))
    check("③反引號裡的裸檔名不唯一(兩支同名) → 不算確認",
          not by.get("Systems/反引號寫裸檔名.md", {}).get("home"), str(by.get("Systems/反引號寫裸檔名.md")))
    check("④摘要裡寫出完整路徑也算確認",
          by.get("Systems/欄位裡有但正文只有欄位.md", {}).get("home"), str(by.get("Systems/欄位裡有但正文只有欄位.md")))
    root2 = _nh_repo()
    _nh_file(root2, "src/only.py")
    _nh_node(root2, "唯一裸檔名", about=["src/only.py"], body="細節在 `only.py`。")
    _nh_git(root2, "add", "-A")
    by2 = {x["node"]: x for x in _home_impact(root2, "src/only.py")["results"]}
    check("⑤反引號裡的裸檔名在整個專案唯一 → 算確認",
          by2.get("Systems/唯一裸檔名.md", {}).get("home"), str(by2.get("Systems/唯一裸檔名.md")))


def t_impact_file_lists_unconfirmed_home():
    """[Issues/波及計算不讀開頭欄位登記的檔而新開的家節點看不到] 只在 about_code 登記、正文沒寫路徑的家(lumos new system --code 剛開的就是這樣),
    人讀的 impact --file(有沒有 --ranked 都一樣)另列一段點名它、講怎麼讓它被推;但它照舊不進 JSON 的推送名單
    (推筆記認家 d1 裁定:沒確認的家不新增、不升級、不加分)。
    翻紅釘:不印那一段 → ①②紅;把確認過的家也列進去 → ③紅;把它加進結果 → ④紅。"""
    import shutil, subprocess as _sp
    root = _nh_repo()
    try:
        _nh_file(root, "src/pay.py")
        _nh_node(root, "只填欄位", about=["src/pay.py"], body="這篇還沒寫出管的檔。")
        _nh_node(root, "正文寫全路徑", about=["src/pay.py"], body="計價寫在 `src/pay.py`。")
        _nh_commit(root)

        def human(*extra):
            r = _sp.run([sys.executable, GRAPHCTL, "impact", "--file", "src/pay.py", "--repo", str(root), *extra], capture_output=True, text=True)
            return r.stdout
        for label, out in (("①不帶 --ranked", human()), ("②帶 --ranked", human("--ranked"))):
            sec = out.split("只在開頭欄位登記", 1)[1] if "只在開頭欄位登記" in out else ""
            check(f"{label}:另列一段點名只在開頭欄位登記的家,並講怎麼讓它被推", "Systems/只填欄位.md" in sec and "反引號" in sec, out[-400:])
            check(f"{label}:③確認過的家不列在那一段", "正文寫全路徑" not in sec, sec)
        res = _home_impact(root, "src/pay.py")["results"]
        plain = _home_impact(root, "src/pay.py", ranked=False)
        names = [x["node"] for x in res] + [x["node"] for k in ("homes", "direct", "indirect") for x in plain.get(k, [])]
        check("④JSON 的推送名單照舊沒有它(推筆記認家 d1)", "Systems/只填欄位.md" not in names, str(names))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_impact_unconfirmed_home_knob_and_big_file():
    """[代碼審 code-CSharp問題單提示批 r1 c1] 「只在開頭欄位登記的家」那一段跟認家入口同一組開關:旋鈕 LUMOS_IMPACT_HOME=0 不印;
    家數到大檔門檻(LUMOS_IMPACT_ABOUT_MAX)不印——巨檔上家沒有鑑別力;門檻高一格的對照照印。
    翻紅釘:旋鈕那道早退拿掉 → ①紅;大檔那道早退拿掉 → ②紅;門檻差一(>= 改 >)→ ②紅。"""
    import shutil, subprocess as _sp, os as _os
    root = _nh_repo()
    try:
        _nh_file(root, "src/pay.py")
        _nh_node(root, "只填欄位", about=["src/pay.py"], body="這篇還沒寫出管的檔。")
        _nh_node(root, "也只填欄位", about=["src/pay.py"], body="這篇也沒寫。")
        _nh_commit(root)

        def human(**env_extra):
            e = dict(_os.environ)
            e.update(env_extra)
            r = _sp.run([sys.executable, GRAPHCTL, "impact", "--file", "src/pay.py", "--repo", str(root)], capture_output=True, text=True, env=e)
            return r.stdout
        out = human(LUMOS_IMPACT_HOME="0")
        check("①旋鈕 LUMOS_IMPACT_HOME=0 → 不印只在開頭欄位登記那一段", "只在開頭欄位登記" not in out and "改動 src/pay.py" in out, out[-300:])
        out = human(LUMOS_IMPACT_ABOUT_MAX="2")
        check("②兩個家、大檔門檻 2(家數到門檻)→ 不印那一段", "只在開頭欄位登記" not in out and "改動 src/pay.py" in out, out[-300:])
        out = human(LUMOS_IMPACT_ABOUT_MAX="3")
        check("②★對照★ 兩個家、門檻 3 → 照印,兩篇都點名", "只在開頭欄位登記" in out and "Systems/只填欄位.md" in out and "Systems/也只填欄位.md" in out,
              out[-300:])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_impact_home_pool_counts_once():
    """[代碼審 code-CSharp問題單提示批 r1 a1] 確認過的家與沒確認的家用同一份「這支檔的家」與同一種數法判大檔:
    家對照表的家數(含圖譜裡已經找不到的那篇)到門檻,兩邊都當大檔——沒確認的那一段不印、確認過的回報大檔。
    家對照表用行程內快取,快取裡多一篇已經不在圖譜的節點時(圖譜被改過)兩邊不能一邊當大檔、一邊不當。
    翻紅釘:沒確認的那邊先濾掉不在的節點再數 → ①紅。"""
    import shutil, os as _os
    m = _load_lumos_inproc()
    root = _nh_repo()
    real_map, o_env = m._impact_home_map, dict(_os.environ)
    try:
        _nh_file(root, "src/pay.py")
        _nh_node(root, "只填欄位", about=["src/pay.py"], body="沒寫。")
        _nh_commit(root)
        env = m.Env(root / "docs" / "kg-knowledge")
        m._impact_home_map = lambda e: ({"src/pay.py": ["Systems/只填欄位.md", "Systems/已刪掉.md"]}, {})
        _os.environ["LUMOS_IMPACT_ABOUT_MAX"] = "2"
        with m._knobs_from_env():
            homes, big = m._impact_confirmed_homes(env, "src/pay.py", root)
            loose = m._impact_unconfirmed_homes(env, "src/pay.py", root)
        check("①家對照表兩篇(一篇已不在圖譜)、門檻 2 → 確認過的那邊判大檔,沒確認的那邊也當大檔不列", big is True and loose == [], f"big={big} loose={loose}")
        _os.environ["LUMOS_IMPACT_ABOUT_MAX"] = "3"
        with m._knobs_from_env():
            loose = m._impact_unconfirmed_homes(env, "src/pay.py", root)
        check("②★對照★ 門檻 3 → 不是大檔,只列還在圖譜的那篇", loose == ["Systems/只填欄位.md"], str(loose))
    finally:
        m._impact_home_map = real_map
        _os.environ.clear()
        _os.environ.update(o_env)
        shutil.rmtree(root, ignore_errors=True)


def t_impact_home_no_duplicate_node():
    """[S2] 同一篇既是家、又本來就因為反引號進了候選 → 只出現一次(原項加標記升級,不另外新增一項)。
    列兩次的話,派工鏡頭會把同一篇的內容貼兩遍,把別篇的位置吃掉。"""
    print("t_impact_home_no_duplicate_node")
    root = _nh_repo()
    _nh_file(root, "src/pay.py")
    _nh_node(root, "又是家又被提到", about=["src/pay.py"], body="計價在 `src/pay.py`。")
    _nh_git(root, "add", "-A")
    res = _home_impact(root, "src/pay.py")["results"]
    hits = [x for x in res if "又是家又被提到" in x["node"]]
    check("①只出現一次", len(hits) == 1, str([x["node"] for x in res]))
    check("②保留原本的種類與命中來源(不是憑空新增一項)",
          hits and hits[0]["kind"] == "direct" and hits[0].get("hit"), str(hits))
    check("③同時標了家、也升成必推", hits and hits[0].get("home") and hits[0]["pinned"], str(hits))


def t_impact_home_moves_out_of_lane():
    """[S2] 被分到「守衛面參考」那條道的節點,如果是這支檔確認過的家 → 搬進必推名單,
    而且從參考道拿掉(同一篇只出現在一個地方)。"""
    print("t_impact_home_moves_out_of_lane")
    root = _nh_repo()
    _nh_file(root, "src/pay.py"); _nh_file(root, "src/hub.py")
    # 樞紐直接命中 src/pay.py(反引號),它連到的 risk 節點就會落在查 src/pay.py 那次的參考道(hop1)
    _nh_node(root, "樞紐", about=["src/hub.py"],
             body="接線在 `src/hub.py`,也會碰到 `src/pay.py`;細節看 [[Systems/守衛面的家]]。")
    # ★正文不可以用反引號寫 src/pay.py★:那樣它查 src/pay.py 時會直接從「反引號命中」進候選,
    # 根本不會落在參考道,搬移那段程式碼就沒被執行到(代碼審 r1 測試席實測:把搬移那行拿掉照樣全綠)。
    # 要驗搬移,就得讓它「是 src/pay.py 的家、確認過(正文寫完整路徑但不用反引號)、而且在參考道裡」。
    _nh_node(root, "守衛面的家", about=["src/pay.py"], body="計價寫在 src/pay.py,這篇講守衛面。",
             summary="FLOW:x\nKEY:守衛面的規則")
    n = root / "docs" / "kg-knowledge" / "Systems" / "守衛面的家.md"
    n.write_text(n.read_text(encoding="utf-8").replace("  - status/doing", "  - status/doing\n  - risk/守衛面"),
                 encoding="utf-8")
    _nh_git(root, "add", "-A")
    d0 = _home_impact(root, "src/pay.py", {"LUMOS_IMPACT_HOME": "0"})
    check("①前提:旋鈕關掉時這篇確實落在參考道(不然②③等於沒驗)",
          any("守衛面的家" in x.get("node", "") for x in d0.get("lane", [])), str(d0.get("lane")))
    d = _home_impact(root, "src/pay.py")
    check("②是這支檔的家 → 進必推",
          any("守衛面的家" in x["node"] and x["pinned"] and x.get("home") for x in d["results"]),
          str(d["results"])[:300])
    check("③不會同時留在參考道",
          all("守衛面的家" not in x.get("node", "") for x in d.get("lane", [])), str(d.get("lane")))


def t_impact_pins_order_incident_home_rest():
    """[S3] 必推名單的順序:事故最前、其次家、其餘照原本;事故同時是家的算事故;
    家之間照分數高到低、同分照篇名。排錯的後果是實在的——派工鏡頭只把前幾篇貼內容,其餘只列名。"""
    print("t_impact_pins_order_incident_home_rest")
    root = _nh_repo()
    _nh_file(root, "src/pay.py")
    _nh_node(root, "B家", about=["src/pay.py"], body="計價在 `src/pay.py`。")
    _nh_node(root, "A家", about=["src/pay.py"], body="計價在 `src/pay.py`。")
    _nh_node(root, "事故又是家", typ="issue", folder="Issues", about=["src/pay.py"], resp=None,
             summary="FLAG:TECHNICAL\nKEY:出過事", body="出事的是 `src/pay.py`。")
    _nh_node(root, "帶合約的", about=[], resp=None,
             summary="FLOW:x\nKEY:\u2605INVARIANT\u2605 計價規則不准改 [test:t_x]",
             body="規則實作在 `src/pay.py`。")
    n = root / "docs" / "kg-knowledge" / "Issues" / "事故又是家.md"
    n.write_text(n.read_text(encoding="utf-8").replace("about_code:", "pitfall_when:\n  - glob:src/pay.py\nabout_code:"),
                 encoding="utf-8")
    _nh_git(root, "add", "-A")
    pins = [x for x in _home_impact(root, "src/pay.py")["results"] if x["pinned"]]
    names = [x["node"] for x in pins]
    check("①事故排最前(它同時是家,算事故)", names and names[0] == "Issues/事故又是家.md", str(names))
    check("②家排在其餘必推之前",
          names.index("Systems/A家.md") < names.index("Systems/帶合約的.md")
          and names.index("Systems/B家.md") < names.index("Systems/帶合約的.md"), str(names))
    check("③家之間同分照篇名排(A 在 B 前)",
          names.index("Systems/A家.md") < names.index("Systems/B家.md"), str(names))


def t_impact_home_is_additive_only():
    """[S5] 只加不降:事故、帶合約的直接節點、一跳硬合約間接節點照原本規則進必推,
    不因為「不是家」而被降;不是家、只被反引號提到的節點照原本規則留在可選名單。"""
    print("t_impact_home_is_additive_only")
    root = _nh_repo()
    _nh_file(root, "src/pay.py")
    _nh_node(root, "家", about=["src/pay.py"], body="計價在 `src/pay.py`。")
    _nh_node(root, "帶合約不是家", about=[], resp=None,
             summary="FLOW:x\nKEY:\u2605INVARIANT\u2605 計價規則不准改 [test:t_x]",
             body="規則實作在 `src/pay.py`。")
    _nh_node(root, "只被提到", about=[], body="改的時候順便看一下 `src/pay.py`。")
    _nh_git(root, "add", "-A")
    d = _home_impact(root, "src/pay.py")
    by = {x["node"]: x for x in d["results"]}
    check("①帶合約的直接節點照樣必推(不是家也不降)",
          by.get("Systems/帶合約不是家.md", {}).get("pinned"), str(by.get("Systems/帶合約不是家.md")))
    check("②只被反引號提到的照樣在候選裡",
          "Systems/只被提到.md" in by, str(list(by)))
    check("③它沒有被標成家", not by.get("Systems/只被提到.md", {}).get("home"), str(by.get("Systems/只被提到.md")))
    d0 = _home_impact(root, "src/pay.py", {"LUMOS_IMPACT_HOME": "0"})
    old = {x["node"] for x in d0["results"] if x["pinned"]}
    new = {x["node"] for x in d["results"] if x["pinned"]}
    check("④旋鈕開著之後,必推名單只多不少", old <= new, f"舊 {sorted(old)} / 新 {sorted(new)}")


def t_dispatch_lens_diff_includes_homes():
    """[S6] 派工鏡頭的推送前模式(--diff):家那一行要標成家,而且排在事故之後、其餘之前。"""
    print("t_dispatch_lens_diff_includes_homes")
    import subprocess as _sp
    root = _nh_repo()
    _nh_file(root, "src/pay.py")
    _nh_node(root, "計價規則", about=["src/pay.py"], body="計價在 `src/pay.py`。")
    _nh_git(root, "add", "-A"); _nh_git(root, "commit", "-qm", "base")
    _nh_file(root, "src/pay.py", "x = 2\n")
    _nh_git(root, "add", "-A"); _nh_git(root, "commit", "-qm", "change")
    r = _sp.run([sys.executable, GRAPHCTL, "dispatch-lens", "HEAD~1..HEAD", "--repo", str(root)],
                capture_output=True, text=True)
    line = next((l for l in r.stdout.splitlines() if "計價規則" in l), "")
    check("①推送前模式也把家標出來", "家" in line, r.stdout[:500] + r.stderr[:200])


def t_impact_home_knob_off_is_old_behavior():
    """[S7] 旋鈕 LUMOS_IMPACT_HOME=0:完全回到原本——不認家,舊的「關於命中」照舊要預標指紋沒過期,
    舊旋鈕 LUMOS_IMPACT_ABOUT 照舊管它。這是回滾與離線對照用的,不是給使用者的旗標。"""
    print("t_impact_home_knob_off_is_old_behavior")
    m = _load_lumos_module()
    root = _nh_repo()
    _nh_file(root, "src/pay.py")
    _nh_node(root, "有指紋的家", about=["src/pay.py"], body="計價在 `src/pay.py`。")
    v = root / "docs" / "kg-knowledge"
    rel = "Systems/有指紋的家.md"
    txt = (v / rel).read_text(encoding="utf-8")
    (v / rel).write_text(txt.replace("about_code:", f"about_code_stamp: claude/2026-09-12/{m.note_body_hash(v, rel)}\nabout_code:"),
                         encoding="utf-8")
    # 雜湊要對「寫完之後」的正文算,所以重算一次
    txt2 = (v / rel).read_text(encoding="utf-8")
    import re as _re
    (v / rel).write_text(_re.sub(r"about_code_stamp: claude/2026-09-12/\w+",
                                 f"about_code_stamp: claude/2026-09-12/{m.note_body_hash(v, rel)}", txt2),
                         encoding="utf-8")
    _nh_git(root, "add", "-A")
    d0 = _home_impact(root, "src/pay.py", {"LUMOS_IMPACT_HOME": "0"})
    by0 = {x["node"]: x for x in d0["results"]}
    check("①旋鈕關掉:不標家、不保送",
          not by0.get(rel, {}).get("home") and not by0.get(rel, {}).get("pinned"), str(by0.get(rel)))
    check("②舊的「關於命中」照舊出現", by0.get(rel, {}).get("about_hit"), str(by0.get(rel)))
    d_off = _home_impact(root, "src/pay.py", {"LUMOS_IMPACT_HOME": "0", "LUMOS_IMPACT_ABOUT": "0"})
    by_off = {x["node"]: x for x in d_off["results"]}
    check("③舊旋鈕照舊管得動它", "about_hit" not in by_off.get(rel, {}), str(by_off.get(rel)))
    d1 = _home_impact(root, "src/pay.py")
    by1 = {x["node"]: x for x in d1["results"]}
    check("④預設(旋鈕開著)走的是家那條路", by1.get(rel, {}).get("home") and by1[rel]["pinned"], str(by1.get(rel)))


def t_about_stamp_no_longer_affects_ranking():
    """[S9] 旋鈕開著時,舊的「關於命中」整段不跑:預標指紋過不過期都不影響推筆記
    (確認過的家照樣保送、沒確認的家照樣什麼都不做);指紋相關的指令與健檢提醒保留,給舊資料和回滾用。"""
    print("t_about_stamp_no_longer_affects_ranking")
    import subprocess as _sp
    root = _nh_repo()
    _nh_file(root, "src/pay.py")
    # 指紋是壞的(過期):舊制會因此不給關於命中
    _nh_node(root, "指紋過期的家", about=["src/pay.py"], body="計價在 `src/pay.py`。",
             extra="about_code_stamp: claude/2026-09-12/deadbeef")
    _nh_node(root, "指紋過期沒確認", about=["src/pay.py"], body="這篇沒寫出那支檔。",
             extra="about_code_stamp: claude/2026-09-12/deadbeef")
    _nh_git(root, "add", "-A")
    by = {x["node"]: x for x in _home_impact(root, "src/pay.py")["results"]}
    check("①指紋過期也照樣保送(指紋不再影響推筆記)",
          by.get("Systems/指紋過期的家.md", {}).get("pinned") and by["Systems/指紋過期的家.md"].get("home"),
          str(by.get("Systems/指紋過期的家.md")))
    check("②旋鈕開著時不再出現舊的關於命中標記",
          all("about_hit" not in x for x in by.values()), str(by)[:300])
    check("③沒確認的家照樣什麼都不做(指紋壞不壞都一樣)",
          not by.get("Systems/指紋過期沒確認.md", {}).get("home"), str(by.get("Systems/指紋過期沒確認.md")))
    r = _sp.run([sys.executable, GRAPHCTL, "about-code", "--help"], capture_output=True, text=True, cwd=str(root))
    check("④指紋相關的指令保留(舊資料與回滾用)",
          "restamp" in r.stdout and "revert" in r.stdout, r.stdout[:300] + r.stderr[:200])


def t_impact_home_incident_keeps_both_labels():
    """代碼審 r2:一篇同時是事故又是家時,兩個身份都要看得到。
    原本家會把事故蓋掉——事故是最高優先的安全訊號,蓋掉等於把「這裡出過事」藏起來。
    ★兩條顯示路徑都要釘★:推送前的派工鏡頭(--diff)與計劃模式的派工鏡頭(--spec)。"""
    print("t_impact_home_incident_keeps_both_labels")
    import subprocess as _sp
    root = _nh_repo()
    _nh_file(root, "src/pay.py")
    # ★要 Systems 型★:家的定義就是「狀態現行的 Systems 節點」,Issues 當不了家;
    # 一個 Systems 節點掛了事故觸發條件,就會同時是事故又是家——這正是這支測試要驗的組合。
    _nh_node(root, "出過事又管它", about=["src/pay.py"], body="出事的是 `src/pay.py`。",
             summary="FLOW:x\nKEY:出過事")
    n = root / "docs" / "kg-knowledge" / "Systems" / "出過事又管它.md"
    n.write_text(n.read_text(encoding="utf-8").replace("about_code:", "pitfall_when:\n  - glob:src/pay.py\nabout_code:"),
                 encoding="utf-8")
    _nh_git(root, "add", "-A"); _nh_git(root, "commit", "-qm", "base")
    _nh_file(root, "src/pay.py", "x = 2\n")
    _nh_git(root, "add", "-A"); _nh_git(root, "commit", "-qm", "change")
    r = _sp.run([sys.executable, GRAPHCTL, "dispatch-lens", "HEAD~1..HEAD", "--repo", str(root)],
                capture_output=True, text=True)
    line = next((l for l in r.stdout.splitlines() if "出過事又管它" in l), "")
    check("①推送前的鏡頭:事故與家兩個都印得出來", "事故" in line and "家" in line,
          repr(line) + r.stdout[:300])
    _nh_node(root, "某案_計劃", typ="project", folder="Projects", resp=None,
             summary="KEY:試", body="要改 `src/pay.py`。")
    _nh_git(root, "add", "-A"); _nh_git(root, "commit", "-qm", "plan")
    r2 = _sp.run([sys.executable, GRAPHCTL, "dispatch-lens", "--spec",
                  "docs/kg-knowledge/Projects/某案_計劃.md", "--repo", str(root)], capture_output=True, text=True)
    line2 = next((l for l in r2.stdout.splitlines() if "出過事又管它" in l), "")
    check("②計劃模式的鏡頭也一樣(這條路原本把家的身份整個丟掉)",
          "事故" in line2 and "家" in line2, repr(line2) + r2.stdout[:400])


def t_impact_home_confirms_non_ascii_path():
    """代碼審 r2:正文寫出完整路徑的判斷不能挑語言。中文資料夾與檔名在這套工具鏈服務的專案裡很常見,
    原本字元類寫死英數,對它們等於整條失效,而且沒有任何測試用中文路徑餵過。"""
    print("t_impact_home_confirms_non_ascii_path")
    root = _nh_repo()
    _nh_file(root, "來源/計價規則.py")
    # 正文寫完整路徑、不加反引號:只有「完整路徑掃描」那條路能認出它
    _nh_node(root, "中文檔的家", about=["來源/計價規則.py"], body="計價寫在 來源/計價規則.py 裡。")
    _nh_git(root, "add", "-A")
    d = _home_impact(root, "來源/計價規則.py")
    node = next((x for x in d["results"] if "中文檔的家" in x["node"]), None)
    check("①中文路徑也認得出「正文寫出了這支檔」", node is not None and node.get("home") and node["pinned"],
          str(d)[:300])


def t_home_audit_refuses_paths_outside_repo():
    """代碼審 r2:抽查腳本會照筆記裡寫的路徑讀檔。筆記是 .md,手改就能寫成 ../ 或絕對路徑,
    讀到的內容還會原樣寫進常被提交進版控的輸出——越界的一律不讀。
    ★而且其餘合法配對照印★:第一版的警告把整份報告一起吃掉了。"""
    print("t_home_audit_refuses_paths_outside_repo")
    import json as _j, subprocess as _sp
    root = _nh_repo()
    secret = root.parent / f"SECRET_{root.name}.txt"
    secret.write_text("TOP-SECRET-LINE\n", encoding="utf-8")
    try:
        _nh_file(root, "src/good.py", "# 正常的檔\n")
        _nh_node(root, "正常的家", about=["src/good.py"], body="實作在 `src/good.py`。")
        _nh_node(root, "越界的家", about=[f"../{secret.name}"], body=f"看 `../{secret.name}`。")
        _nh_git(root, "add", "-A")
        r = _sp.run([sys.executable, _HOME_AUDIT, "sample", "--vault", str(root / "docs" / "kg-knowledge"),
                     "--seed", "1", "--repo", str(root), "--lumos", GRAPHCTL], capture_output=True, text=True)
        check("①專案外的檔一個字都沒讀出來", "TOP-SECRET-LINE" not in r.stdout + r.stderr,
              (r.stdout + r.stderr)[:400])
        check("②有講出是哪一對越界、怎麼改", "跑出專案外面" in r.stderr and "about_code" in r.stderr,
              r.stderr[:400])
        check("③其餘合法配對照印(警告不該把整份報告吃掉)",
              r.returncode == 0 and "src/good.py" in r.stdout, f"rc={r.returncode}\n" + r.stdout[:300])
        d = _j.loads(r.stdout)
        bad = next((x for x in d["pairs"] if "越界" in x["node"]), None)
        check("④越界那一對留在清單上、但內容換成說明(人才看得到要修哪一篇)",
              bad is not None and "跑出專案外面" in bad["head"], str(bad)[:200])
    finally:
        secret.unlink(missing_ok=True)


def t_home_audit_tally_rejects_stray_ids():
    """代碼審 r2:人裁檔拿錯輪的,編號對不上這批配對,錯誤率會算出超過 100% 卻不報錯——
    那個數字看起來還很正常。編號不在這批就擋下。"""
    print("t_home_audit_tally_rejects_stray_ids")
    import json as _j, subprocess as _sp
    d = Path(tempfile.mkdtemp(prefix="gctl-stray-"))
    rows = [{"id": "p001", "file": "src/a.py", "node": "Systems/A.md", "key": "K", "head": "", "verdict": "是"},
            {"id": "p002", "file": "src/b.py", "node": "Systems/B.md", "key": "K", "head": "", "verdict": "否"}]
    f = d / "verdicts.json"; f.write_text(_j.dumps({"pairs": rows}, ensure_ascii=False), encoding="utf-8")
    rul = d / "ruling.json"; rul.write_text(_j.dumps({"wrong": ["p001", "p998", "p999"]}), encoding="utf-8")
    r = _sp.run([sys.executable, _HOME_AUDIT, "tally", str(f), "--ruling", str(rul)], capture_output=True, text=True)
    check("①編號對不上就擋下", r.returncode == 2, f"rc={r.returncode}")
    check("②點名是哪幾個編號", "p998" in r.stderr and "p999" in r.stderr, r.stderr[:300])
    check("③講出最常見的原因(拿錯輪)", "同一輪" in r.stderr or "同一批" in r.stderr, r.stderr[:300])
    check("④不會印出超過 100% 的錯誤率", "150" not in r.stdout, r.stdout[:300])
    rul.write_text(_j.dumps({"wrong": ["p001"]}), encoding="utf-8")
    r2 = _sp.run([sys.executable, _HOME_AUDIT, "tally", str(f), "--ruling", str(rul)], capture_output=True, text=True)
    check("⑤編號都對得上就照算", r2.returncode == 0 and "50.0%" in r2.stdout, r2.stdout[-200:])


def t_impact_diff_keeps_homes():
    """[S6] 推送前的波及計算多檔聚合:家的標記取或、記下是哪幾支檔的家(分數高的那筆整項取代也不能沖掉);
    必推名單照 事故 → 家 → 其餘照分數 排。"""
    print("t_impact_diff_keeps_homes")
    import json as _j, subprocess as _sp
    root = _nh_repo()
    _nh_file(root, "src/a.py"); _nh_file(root, "src/b.py")
    _nh_node(root, "甲的窩", about=["src/a.py"], body="這篇講 `src/a.py`。")
    _nh_node(root, "合約那篇", typ="issue", folder="Issues", resp=None,
             summary="KEY:\u2605INVARIANT\u2605 兩支檔的計價規則不准改 [test:t_x]",
             body="規則落在 `src/a.py` 與 `src/b.py`。")
    _nh_git(root, "add", "-A"); _nh_git(root, "commit", "-qm", "base")
    _nh_file(root, "src/a.py", "x = 2\n"); _nh_file(root, "src/b.py", "y = 2\n")
    _nh_git(root, "add", "-A"); _nh_git(root, "commit", "-qm", "change")
    r = _sp.run([sys.executable, GRAPHCTL, "impact", "--diff", "HEAD~1..HEAD", "--repo", str(root), "--json"],
                capture_output=True, text=True)
    d = _j.loads(r.stdout.strip().splitlines()[-1])
    res = d.get("results", [])
    home = next((x for x in res if "甲的窩" in x["node"]), None)
    other = next((x for x in res if "合約那篇" in x["node"]), None)
    check("①多檔聚合後仍帶著家的標記", home is not None and home.get("home"), str(home))
    check("②記下它是哪幾支檔的家", home is not None and home.get("home_of") == ["src/a.py"], str(home))
    check("③家進必推名單", home is not None and home.get("pinned"), str(home))
    pins = [x for x in res if x.get("pinned")]
    check("④前提:另一篇必推的分數不低於家(不然⑤等於沒驗)",
          other is not None and other.get("pinned") and other["score"] >= home["score"],
          f"家 {home and home.get('score')} / 另一篇 {other and other.get('score')}")
    check("⑤家排在其餘必推之前(不照分數)",
          [x["node"] for x in pins][:2] == [home["node"], other["node"]] if (home and other) else False,
          str([x["node"] for x in pins]))


def t_dispatch_lens_spec_includes_homes():
    """[S6] 派工鏡頭的計劃模式走不帶排序的輸出:那個輸出要多一個頂層鍵列出家,鏡頭把家收進固定席、
    照 事故 → 家 → 其餘 排(不然家會排最後、被每檔上限截成只列名)。"""
    print("t_dispatch_lens_spec_includes_homes")
    import json as _j, subprocess as _sp
    root = _nh_repo()
    _nh_file(root, "src/pay.py")
    _nh_node(root, "計價規則", about=["src/pay.py"], body="計價在 `src/pay.py`。")
    _nh_git(root, "add", "-A"); _nh_git(root, "commit", "-qm", "base")
    r = _sp.run([sys.executable, GRAPHCTL, "impact", "--file", "src/pay.py", "--repo", str(root), "--json"],
                capture_output=True, text=True)
    d = _j.loads(r.stdout.strip().splitlines()[-1])
    check("①不帶排序的輸出多一個 homes 鍵",
          [x.get("node") for x in d.get("homes", [])] == ["Systems/計價規則.md"], str(d)[:240])
    check("②家不會同時又留在直接相依那袋(重複列兩次)",
          all("計價規則" not in x.get("node", "") for x in d.get("direct", [])), str(d.get("direct"))[:200])
    _nh_node(root, "某案_計劃", typ="project", folder="Projects", resp=None,
             summary="KEY:試", body="要改 `src/pay.py`。")
    _nh_git(root, "add", "-A"); _nh_git(root, "commit", "-qm", "plan")
    r2 = _sp.run([sys.executable, GRAPHCTL, "dispatch-lens", "--spec", "docs/kg-knowledge/Projects/某案_計劃.md",
                  "--repo", str(root)], capture_output=True, text=True)
    line = next((l for l in r2.stdout.splitlines() if "計價規則" in l), "")
    check("③計劃模式的鏡頭把家列出來,而且那行標成家", "家" in line, r2.stdout[:400] + r2.stderr[:200])


def t_impact_home_uses_nodehome_definition():
    """[S1] 家對照表只有一支算法:每支檔有家從提交快照餵、推筆記從已載入的圖譜餵,兩邊拿到同一張表。
    [S2] 確認過的家:全文寫出完整路徑,或反引號裡寫出在受版控檔裡唯一的裸檔名;裸檔名不在反引號裡不算
    (沒有副檔名的程式檔,檔名是普通詞——全庫 65 篇 Systems 有 62 篇正文出現裸字 lumos)。"""
    print("t_impact_home_uses_nodehome_definition")
    m = _load_lumos_inproc()
    root = _nh_repo()
    _nh_file(root, "src/pay.py"); _nh_file(root, "src/cart.py"); _nh_file(root, "tools/runner")
    _nh_node(root, "金流", about=["src/pay.py"], body="這篇講 `src/pay.py` 的計價。")
    _nh_node(root, "購物車", about=["src/cart.py"], body="購物車的狀態機;檔在 src/cart.py。")
    _nh_node(root, "跑測試", about=["tools/runner"], body="用 `runner` 跑一次就好(裸檔名在反引號裡)。")
    _nh_node(root, "隨手塞", about=["src/cart.py"], body="這篇完全沒提到那支檔。", summary="FLOW:無關")
    _nh_node(root, "計劃型", about=["src/pay.py"], typ="project", folder="Projects", status="doing")
    _nh_git(root, "add", "-A")
    side = m._nodehome_side(root, "index", "docs/kg-knowledge")
    homes_snap, _own = m._nodehome_homes(root, side)
    env = m.Env(root / "docs" / "kg-knowledge")
    homes_env, _o2 = m._impact_home_map(env)
    check("①兩邊餵同一支純函式,拿到同一張家對照表", homes_snap == homes_env, f"{homes_snap} vs {homes_env}")
    check("②只算 Systems 與 doing/done/stale(計劃型不算家)", homes_env.get("src/pay.py") == ["Systems/金流.md"], str(homes_env))
    top = m._nodehome_top_dirs([p for p in side.all_paths if "/" in p])
    def conf(node, path):
        text = (root / "docs" / "kg-knowledge" / "Systems" / f"{node}.md").read_text(encoding="utf-8")
        return m._home_confirmed(text, path, top, side.all_paths)
    check("③反引號裡寫完整路徑 → 確認", conf("金流", "src/pay.py"), "")
    check("④正文(沒有反引號)寫出完整路徑 → 確認", conf("購物車", "src/cart.py"), "")
    check("⑤反引號裡寫唯一的裸檔名 → 確認(沒有副檔名的檔也一樣)", conf("跑測試", "tools/runner"), "")
    check("⑥完全沒提到 → 不算確認", not conf("隨手塞", "src/cart.py"), "")
    plain = root / "docs" / "kg-knowledge" / "Systems" / "裸字.md"
    _nh_node(root, "裸字", about=["tools/runner"], body="這篇散文裡只寫了 runner 這個字,沒有反引號。")
    check("⑦裸檔名不在反引號裡不算確認(普通詞會誤判)",
          not m._home_confirmed(plain.read_text(encoding="utf-8"), "tools/runner", top, side.all_paths), "")


def t_nodehome_home_definition():
    """[S2] 家:狀態 doing/done/stale 的 Systems 節點 about_code 列了它;planned/deferred/rejected/superseded 不算;
    只看欄位值、不看預標指紋;Issues 不算。"""
    print("t_nodehome_home_definition")
    m = _load_lumos_inproc()
    root = _nh_repo()
    for i, st in enumerate(("doing", "done", "stale", "planned", "deferred", "rejected", "superseded")):
        _nh_file(root, f"src/f{i}.py")
        _nh_node(root, f"N{i}", about=[f"src/f{i}.py"], status=st)
    _nh_file(root, "src/x.py")
    _nh_node(root, "Stamped", about=["src/x.py"], extra="about_code_stamp: claude/2026-09-01/deadbeef")
    _nh_file(root, "src/i.py")
    _nh_node(root, "Inc", about=["src/i.py"], typ="issue", status="open", folder="Issues")
    _nh_git(root, "add", "-A")
    side = m._nodehome_side(root, "index", "docs/kg-knowledge")
    homes, _own = m._nodehome_homes(root, side)
    got = {f"src/f{i}.py": bool(homes.get(f"src/f{i}.py")) for i in range(7)}
    check("①doing/done/stale 算家", got["src/f0.py"] and got["src/f1.py"] and got["src/f2.py"], str(got))
    check("②planned/deferred/rejected/superseded 不算", not any(got[f"src/f{i}.py"] for i in (3, 4, 5, 6)), str(got))
    check("③預標指紋對不上照樣算家(只看欄位值)", bool(homes.get("src/x.py")), str(homes.get("src/x.py")))
    check("④Issues 的 about_code 不算家", not homes.get("src/i.py"), str(homes.get("src/i.py")))


def t_nodehome_check_blocks_new_homeless_file():
    """[S3] 新增的程式檔提交後沒家 → 擋;同一個提交順手建家 → 過;改名成新路徑、about_code 沒跟上 → 擋。"""
    print("t_nodehome_check_blocks_new_homeless_file")
    root = _nh_repo()
    _nh_base(root)
    _nh_file(root, "src/c.py")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("①新增 src/c.py 沒家 → rc1,訊息講出是哪一支", rc == 1 and "c.py" in out, out[-600:])
    _nh_node(root, "C", about=["src/c.py"])
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("②同一個提交順手建家 → rc0", rc == 0, out[-600:])
    _nh_git(root, "reset", "-q", "--hard")
    _nh_git(root, "clean", "-qfd")
    _nh_git(root, "mv", "src/a.py", "src/a2.py")
    rc, out = _nh_check(root)
    check("③改名成新路徑、about_code 沒跟上 → rc1(新路徑算新增)", rc == 1 and "a2.py" in out, out[-600:])
    _nh_git(root, "reset", "-q", "--hard")
    _nh_git(root, "config", "diff.renames", "copies")      # 使用者設了「偵測複製」也一樣:檢查自己帶 -M,複製照樣標成 A
    _nh_file(root, "src/a3.py", (root / "src" / "a.py").read_text(encoding="utf-8"))
    _nh_file(root, "src/a.py", "x = 1\ny = 2\n")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("④複製一支既有的檔(同時改原檔)→ 複製出來的那支算新增、沒家 rc1", rc == 1 and "a3.py" in out, out[-600:])


def t_nodehome_check_blocks_home_removal():
    """[S4] 原本有家的檔這次變沒家 → 擋;改成 stale 不算(例行 REVISIT 標過期不會誤擋)。"""
    print("t_nodehome_check_blocks_home_removal")
    root = _nh_repo()
    _nh_base(root)
    _nh_node(root, "A", about=[], body="不再講它")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("①從 about_code 拿掉 → rc1", rc == 1 and "src/a.py" in out and "原本有家" in out, out[-600:])
    _nh_git(root, "checkout", "-q", "HEAD", "--", ".")
    _nh_node(root, "A", about=["src/a.py"], status="superseded", body="實作在 `src/a.py`。")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("②家那篇改成 superseded → rc1", rc == 1 and "src/a.py" in out, out[-600:])
    _nh_node(root, "A", about=["src/a.py"], status="stale", body="實作在 `src/a.py`。")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("③改成 stale → rc0(stale 照樣是家)", rc == 0, out[-600:])
    _nh_git(root, "checkout", "-q", "HEAD", "--", ".")
    _nh_git(root, "rm", "-q", "docs/kg-knowledge/Systems/A.md")
    rc, out = _nh_check(root)
    check("④家那篇被刪 → rc1", rc == 1 and "src/a.py" in out, out[-600:])


def t_nodehome_touched_legacy_homeless_warns_without_write_back():
    """[S5][S13b] 改到之前就沒家的舊檔:沒寫說明只提醒;有節點內容有變就擋。"""
    print("t_nodehome_touched_legacy_homeless_warns_without_write_back")
    root = _nh_repo()
    _nh_base(root)
    _nh_file(root, "src/legacy.py")
    _nh_commit(root, "legacy 沒家就進來了(模擬上線前)")
    _nh_file(root, "src/legacy.py", "x = 2\n")
    (root / "docs" / "kg-knowledge" / "Verification" / "v.md").write_text("---\ntype: verification\n---\n# v\n", encoding="utf-8")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("①只改舊檔+簿記性質的圖譜 → rc0、有提醒", rc == 0 and "還沒有家的舊檔" in out and "legacy.py" in out, out[-600:])
    _nh_file(root, "src/a.py", "x = 3\n")
    _nh_node(root, "A", about=["src/a.py"], body="實作在 `src/a.py`。也順便講 legacy 的行為")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("②同時寫了說明 → rc1,要求 legacy.py 先安家", rc == 1 and "legacy.py" in out, out[-600:])


def t_nodehome_check_message_groups_and_truncates():
    """[S6] 擋下訊息依資料夾分組、附候選家與指令樣板、最多列 10 支。"""
    print("t_nodehome_check_message_groups_and_truncates")
    root = _nh_repo()
    _nh_base(root)
    for i in range(7):
        _nh_file(root, f"src/n{i}.py")
    for i in range(6):
        _nh_file(root, f"ui/v{i}.vue", "<template/>\n")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("①擋", rc == 1, out[-300:])
    check("②依資料夾分組", "src/:" in out and "ui/:" in out, out[:1500])
    check("③列滿 10 支就截,印還有幾支", "還有 3 支沒列" in out, out[:1500])
    check("④附新開一篇的指令樣板(--code 與 --responsibility)", "lumos new system <名>" in out and "--responsibility" in out, out[:1500])
    check("⑤附候選家(同資料夾其他檔的家)", "候選家:" in out and ("A" in out.split("候選家:", 1)[1][:40]), out[:1500])


def t_nodehome_birth_commit_requires_homes():
    """[S34] 新專案第一個提交:每支檔都是新增,全部要有家。"""
    print("t_nodehome_birth_commit_requires_homes")
    root = _nh_repo()
    _nh_file(root, "src/main.js", "x\n")
    _nh_file(root, "src/App.vue", "<template/>\n")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("①第一個提交沒有任何家 → rc1", rc == 1 and "main.js" in out and "App.vue" in out, out[-600:])
    _nh_node(root, "殼", about=["src/main.js"], body="`src/main.js`")
    _nh_node(root, "畫面", about=["src/App.vue"], body="`src/App.vue`")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("②出生時就切好家 → rc0", rc == 0, out[-600:])


def t_nodehome_foreign_ref_uses_impact_extraction():
    """[S7] 「這篇寫到哪支檔」跟改檔前推筆記、refcheck 共用同一支抽取——兩邊認得的一定一樣。"""
    print("t_nodehome_foreign_ref_uses_impact_extraction")
    import ast as _ast
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    tree = _ast.parse(src)
    calls = {}
    for fn in tree.body:
        if isinstance(fn, _ast.FunctionDef):
            names = {c.func.id for c in _ast.walk(fn) if isinstance(c, _ast.Call) and isinstance(c.func, _ast.Name)}
            calls[fn.name] = names
    # refcheck 與推筆記共用抽取段 _refcheck_extract(Projects/查一支檔的筆記加速_計劃),它跟每支檔有家再共用 _node_code_ref_tokens
    for who, used in (("_refcheck_extract", "_node_code_ref_tokens"), ("_nodehome_refs", "_node_code_ref_tokens"), ("_refcheck_scan", "_refcheck_extract"),
                      ("_impact_ref_tokens", "_refcheck_extract"), ("_impact_reverse_lookup", "_impact_ref_tokens")):
        check(f"①{who} 走共用抽取 {used}", used in calls.get(who, set()), str(sorted(calls.get(who, set())))[:300])
    for who in ("_refcheck_extract", "_refcheck_scan", "_impact_ref_tokens", "_impact_reverse_lookup", "_nodehome_refs"):
        body = _ast.get_source_segment(src, next(f for f in tree.body if isinstance(f, _ast.FunctionDef) and f.name == who))
        check(f"②{who} 不再自己跑 INLINE_CODE_RE(不另寫一套)", "INLINE_CODE_RE" not in body, who)
    # 行為面:推筆記與每支檔有家對同一段文字認得的檔一樣
    root = _nh_repo()
    _nh_base(root)
    _nh_node(root, "A", about=["src/a.py"], body="實作在 `src/a.py`,也寫了 `src/b.py:12` 與裸檔名 `b.py`、`src/*.py`、`http://x/src/b.py`。")
    _nh_git(root, "add", "-A")
    m = _load_lumos_inproc()
    side = m._nodehome_side(root, "index", "docs/kg-knowledge")
    req, _bad = m._nodehome_required(root, side, m._nodehome_config(root), frozenset())
    refs = m._nodehome_refs(side.notes["Systems/A.md"]["text"], side, req)
    env = m.Env(root / "docs" / "kg-knowledge")
    hit_b = [n for n, _h in m._impact_reverse_lookup("src/b.py", env, root) if n == "Systems/A.md"]
    check("③推筆記會把 A 推給 src/b.py,每支檔有家也認得 A 寫到 src/b.py", bool(hit_b) and "src/b.py" in refs, f"{hit_b} {refs}")


def t_nodehome_foreign_ref_definition():
    """[S8] 只有需要家的檔算別人的檔;測試檔、非程式檔不算;裸檔名不唯一不算認領。"""
    print("t_nodehome_foreign_ref_definition")
    m = _load_lumos_inproc()
    root = _nh_repo()
    _nh_base(root)
    _nh_file(root, "tests/test_b.py")
    _nh_file(root, "lib/util.py")
    _nh_file(root, "app/util.py")
    _nh_node(root, "U1", about=["lib/util.py"])
    _nh_node(root, "U2", about=["app/util.py"])
    _nh_node(root, "A", about=["src/a.py"], body="`src/a.py` `tests/test_b.py` `README.md` `util.py` `b.py`")
    _nh_file(root, "README.md", "# r\n")
    _nh_git(root, "add", "-A")
    side = m._nodehome_side(root, "index", "docs/kg-knowledge")
    req, _bad = m._nodehome_required(root, side, m._nodehome_config(root), frozenset())
    refs = m._nodehome_refs(side.notes["Systems/A.md"]["text"], side, req)
    check("①測試檔、非程式檔不算", "tests/test_b.py" not in refs and "README.md" not in refs, str(refs))
    check("②裸檔名在受版控檔裡唯一(b.py)→ 認得", "src/b.py" in refs, str(refs))
    check("③裸檔名不唯一(util.py 有兩支)→ 不算認領", not ({"lib/util.py", "app/util.py"} & refs), str(refs))


def t_nodehome_check_blocks_new_foreign_ref():
    """[S9] 這篇新寫進別人的檔名 → 擋;原本就在的舊檔名只提醒、不擋;新開的節點全部算新。"""
    print("t_nodehome_check_blocks_new_foreign_ref")
    root = _nh_repo()
    _nh_file(root, "src/a.py")
    _nh_file(root, "src/b.py")
    _nh_node(root, "A", about=["src/a.py"], body="實作在 `src/a.py`,舊帳:也寫了 `src/b.py`。")
    _nh_node(root, "B", about=["src/b.py"], body="`src/b.py`")
    _nh_commit(root, "init(A 裡的 src/b.py 是舊帳)")
    _nh_node(root, "A", about=["src/a.py"], body="實作在 `src/a.py`,舊帳:也寫了 `src/b.py`。改了一句別的。")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("①舊帳留著、沒新增 → rc0", rc == 0, out[-600:])
    _nh_file(root, "src/c.py")
    _nh_node(root, "C", about=["src/c.py"], body="`src/c.py`")
    _nh_commit(root, "c 有家")
    _nh_node(root, "A", about=["src/a.py"], body="實作在 `src/a.py`,舊帳:也寫了 `src/b.py`。新寫進 `src/c.py`。")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("②新寫進別人的檔名 → rc1", rc == 1 and "src/c.py" in out and "別人的檔名" in out, out[-600:])
    _nh_git(root, "checkout", "-q", "HEAD", "--", ".")
    _nh_node(root, "D", about=["src/a.py"], body="`src/a.py` `src/b.py`")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("③新開的節點:別人的檔名全部算新 → rc1", rc == 1 and "src/b.py" in out, out[-600:])


def t_nodehome_foreign_message_points_to_home():
    """[S10] 訊息指出那支檔的家,建議改寫成節點連結;那支檔沒家就指回規則一。"""
    print("t_nodehome_foreign_message_points_to_home")
    root = _nh_repo()
    _nh_base(root)
    _nh_file(root, "src/orphan.py")
    _nh_commit(root, "舊的沒家檔")
    _nh_node(root, "A", about=["src/a.py"], body="`src/a.py` 呼叫 `src/b.py` 與 `src/orphan.py`")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("①指出家、建議 [[連結]]", "它的家是 Systems/B" in out and "[[Systems/B]]" in out, out[-800:])
    check("②沒家的指回安家", "還沒有家" in out and "orphan.py" in out, out[-800:])


def t_nodehome_route_skips_docs_only_commit():
    """[S11] 純圖譜提交(沒改需要家的檔)規則三不管。"""
    print("t_nodehome_route_skips_docs_only_commit")
    root = _nh_repo()
    _nh_base(root)
    _nh_node(root, "B", about=["src/b.py"], body="`src/b.py` 補一段說明。", summary="FLOW:y")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("①只改節點內容 → rc0", rc == 0, out[-600:])


def t_nodehome_route_content_change_definition():
    """[S12] 內容有變=摘要、決策、正文逐欄比對;只動簿記欄位不算。"""
    print("t_nodehome_route_content_change_definition")
    m = _load_lumos_inproc()
    base = m._nodehome_parse_note("---\ntype: system\nstatus: doing\nverified_by:\n  - \"[[Verification/x]]\"\nsummary: |-\n  FLOW:x\ndecisions:\n  - content: a\n    id: d1\n---\n# t\n正文\n")
    def sig(**kw):
        fm = {"vb": '  - "[[Verification/x]]"', "summary": "  FLOW:x", "dec": "  - content: a\n    id: d1", "body": "正文", "status": "doing"}
        fm.update(kw)
        t = f"---\ntype: system\nstatus: {fm['status']}\nverified_by:\n{fm['vb']}\nsummary: |-\n{fm['summary']}\ndecisions:\n{fm['dec']}\n---\n# t\n{fm['body']}\n"
        return m._nodehome_parse_note(t)["sig"]
    check("①只加驗證連結、改狀態 → 不算內容有變", sig(vb='  - "[[Verification/x]]"\n  - "[[Verification/y]]"', status="done") == base["sig"])
    check("②摘要變 → 算", sig(summary="  FLOW:y") != base["sig"])
    check("③決策變 → 算", sig(dec="  - content: b\n    id: d1") != base["sig"])
    check("④正文變 → 算", sig(body="正文改了") != base["sig"])
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    body = src.split("def _nodehome_parse_note", 1)[1].split("\ndef ", 1)[0]
    check("⑤不沿用只算正文的那支雜湊", "note_body_hash" not in body and "_body_hash_of_text" not in body)


def t_nodehome_check_blocks_write_back_to_non_home():
    """[S13] 改了程式時,內容有變的節點要是某支改動檔的家。"""
    print("t_nodehome_check_blocks_write_back_to_non_home")
    root = _nh_repo()
    _nh_base(root)
    _nh_file(root, "src/a.py", "x = 2\n")
    _nh_node(root, "B", about=["src/b.py"], body="`src/b.py` 其實在講 a 的新行為。")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("①改 a.py、說明寫進 B(不是 a 的家)→ rc1", rc == 1 and "Systems/B" in out and "不是任何一支改動檔的家" in out, out[-800:])
    _nh_git(root, "checkout", "-q", "HEAD", "--", ".")
    _nh_file(root, "src/a.py", "x = 2\n")
    _nh_node(root, "A", about=["src/a.py"], body="`src/a.py` 新行為。")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("②寫進 A(a 的家)→ rc0", rc == 0, out[-800:])
    _nh_node(root, "新篇", about=["src/b.py"], body="`src/b.py`")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("③同一個提交新開一篇、它不管任何改動檔 → rc1", rc == 1 and "新篇" in out, out[-800:])


def t_nodehome_write_back_requires_every_changed_file_homed():
    """[S13b] 有寫回時每支改動檔都要有家——堵「順帶改一支有家的檔,就把沒家檔的說明塞進同一篇」。"""
    print("t_nodehome_write_back_requires_every_changed_file_homed")
    root = _nh_repo()
    _nh_base(root)
    _nh_file(root, "ui/Screen.vue", "<template/>\n")
    _nh_commit(root, "舊的沒家畫面")
    _nh_file(root, "src/a.py", "x = 2\n")
    _nh_file(root, "ui/Screen.vue", "<template>2</template>\n")
    _nh_node(root, "A", about=["src/a.py"], body="`src/a.py` 新行為;畫面那邊也順便講一下(散文,沒反引號)。")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("①散文把沒家檔的說明塞進 A → rc1、點名 Screen.vue", rc == 1 and "Screen.vue" in out, out[-800:])
    _nh_node(root, "畫面", about=["ui/Screen.vue"], body="`ui/Screen.vue`")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("②替它安家(新開一篇管它)→ rc0", rc == 0, out[-800:])


def t_nodehome_route_message_offers_two_ways():
    """[S14] 訊息列出兩條路:寫進那些家、或把檔加進這篇管的範圍;不另開逃生口。"""
    print("t_nodehome_route_message_offers_two_ways")
    root = _nh_repo()
    _nh_base(root)
    _nh_file(root, "src/a.py", "x = 2\n")
    _nh_node(root, "B", about=["src/b.py"], body="`src/b.py` 講 a。")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("①兩條路都在", "寫進那些檔的家" in out and "lumos append <節點> about_code <檔>" in out, out[-800:])
    check("②逃生只講整道閘的開關與 --no-verify,沒有單條放行旗標", "node_home.gate" in out and "--allow" not in out, out[-800:])


def t_nodehome_sync_nudge_by_home():
    """[S15] 「該動哪篇」照家算;家超過 8 篇時只印一句。"""
    print("t_nodehome_sync_nudge_by_home")
    root = _nh_repo()
    _nh_base(root)
    _nh_file(root, "src/a.py", "x = 2\n")
    (root / "docs" / "kg-knowledge" / "Verification" / "v.md").write_text("---\ntype: verification\n---\n# v\n", encoding="utf-8")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("①改 a.py、它的家 A 沒動 → 提醒點名 A", rc == 0 and "src/a.py 改了,它的家 Systems/A 這次沒動" in out, out[-600:])
    _nh_git(root, "reset", "-q", "--hard")
    for i in range(9):
        _nh_node(root, f"H{i}", about=["src/b.py"], body="`src/b.py`")
    _nh_commit(root, "b 有九個家")
    _nh_file(root, "src/b.py", "y = 2\n")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("②家超過 8 篇 → 只印一句「有 N 個家」", "src/b.py 改了,它有 10 個家" in out and "H0" not in out, out[-600:])
    check("③這句不叫人去查計劃的 lands_in(代碼審 r1 邊界席:那是計劃的欄位,這裡沒有對應的計劃)", "lands_in" not in out, out[-600:])


def t_nodehome_route_does_not_require_content_change():
    """[S35] 規則三管寫到哪、不管有沒有寫:改了程式、沒動任何節點內容 → 不擋(有沒有寫歸既有那道閘)。"""
    print("t_nodehome_route_does_not_require_content_change")
    root = _nh_repo()
    _nh_base(root)
    _nh_file(root, "src/a.py", "x = 2\n")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("①只改程式 → rc0", rc == 0, out[-600:])


def t_nodehome_responsibility_field_validation():
    """[S16] responsibility:≥10 字、要有實字;收進純量白名單、lumos set 寫得進去。"""
    print("t_nodehome_responsibility_field_validation")
    m = _load_lumos_inproc()
    check("①十個字以上有實字 → 合格", m._nodehome_resp_ok("負責訂單金額的計算規則,不管畫面"))
    check("②太短 → 不合格", not m._nodehome_resp_ok("負責金額"))
    check("③全標點 → 不合格", not m._nodehome_resp_ok("。。。。。。。。。。。。"))
    check("④不是字串 → 不合格", not m._nodehome_resp_ok(None) and not m._nodehome_resp_ok(["x" * 20]))
    check("⑤純量白名單有 responsibility", "responsibility" in m.SCALAR_KEYS, str(m.SCALAR_KEYS))
    v = mkvault()
    write(v, "Systems/X.md", "type: system\nstatus: doing\nsummary: |-\n  FLOW:x", body="# X\n")
    r = run(v, "set", "X", "responsibility", "負責訂單金額的計算規則,不管畫面")
    txt = (v / "Systems" / "X.md").read_text(encoding="utf-8")
    check("⑥lumos set 寫得進去", r.returncode == 0 and "responsibility: 負責訂單金額的計算規則" in txt, r.stderr[-300:])


def t_nodehome_check_blocks_new_node_without_responsibility():
    """[S17] 新開的 Systems 節點沒寫負責範圍 → 擋。"""
    print("t_nodehome_check_blocks_new_node_without_responsibility")
    root = _nh_repo()
    _nh_base(root)
    _nh_node(root, "N", about=["src/b.py"], resp=None, body="`src/b.py`")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("①沒寫 → rc1", rc == 1 and "負責範圍" in out and "Systems/N" in out, out[-600:])
    _nh_node(root, "N", about=["src/b.py"], resp="太短", body="`src/b.py`")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("②太短 → rc1", rc == 1, out[-600:])
    _nh_node(root, "N", about=["src/b.py"], body="`src/b.py`")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("③寫了 → rc0", rc == 0, out[-600:])


def t_nodehome_check_blocks_growth_past_limit_without_responsibility():
    """[S18] 舊篇 about_code 變多、超過上限、沒寫負責範圍 → 擋;只數還存在的檔;上限可設、壞值退回 3。"""
    print("t_nodehome_check_blocks_growth_past_limit_without_responsibility")
    m = _load_lumos_inproc()
    root = _nh_repo()
    for f in ("a", "b", "c", "d", "e"):
        _nh_file(root, f"src/{f}.py")
    _nh_node(root, "Big", about=["src/a.py", "src/b.py", "src/c.py"], resp=None, body="`src/a.py` `src/b.py` `src/c.py`")
    _nh_node(root, "Rest", about=["src/d.py", "src/e.py"])
    _nh_commit(root, "init(Big 是舊篇、沒寫負責範圍)")
    _nh_node(root, "Big", about=["src/a.py", "src/b.py", "src/c.py", "src/d.py"], resp=None, body="`src/a.py` `src/b.py` `src/c.py` `src/d.py`")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("①3→4、沒寫 → rc1", rc == 1 and "Systems/Big" in out and "管 4 支檔" in out, out[-600:])
    _nh_node(root, "Big", about=["src/a.py", "src/b.py", "src/c.py", "src/d.py"], body="`src/a.py` `src/b.py` `src/c.py` `src/d.py`")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("②寫了負責範圍 → rc0", rc == 0, out[-600:])
    _nh_git(root, "reset", "-q", "--hard")
    _nh_node(root, "Big", about=["src/a.py", "src/b.py", "src/c.py", "src/gone.py"], resp=None, body="`src/a.py`")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("③多的那項是不存在的檔 → 不算變多 → rc0", rc == 0, out[-600:])
    for bad, want in ((True, 3), (0, 3), ("5", 3), (5, 5)):
        r2 = _nh_repo({"node_home": {"max_files": bad}})
        c = m._nodehome_config(r2)
        check(f"④max_files={bad!r} → 用 {want}" + (",並出聲" if want == 3 else ""), c["max_files"] == want and (bool(c["warnings"]) == (want == 3 and bad != 3)), str(c))


def t_nodehome_check_cli_modes():
    """[S24] --staged / --diff 兩種;沒圖譜跳過 rc0;沒帶模式 rc2;範圍在本機找不到 fail-open rc0。"""
    print("t_nodehome_check_cli_modes")
    import subprocess as sp
    root = _nh_repo()
    _nh_base(root)
    _nh_file(root, "src/c.py")
    _nh_commit(root, "c 沒家(繞過提交前檢查)")
    rc, out = _nh_check(root, "--diff", "HEAD~1..HEAD")
    check("①--diff 把範圍兩端當一次改動比 → 抓到 c.py 沒家 rc1", rc == 1 and "c.py" in out and "這次推送" in out, out[-600:])
    r = sp.run([sys.executable, GRAPHCTL, "home", "check", "--repo", str(root)], capture_output=True, text=True)
    # 2026-10-15 起沒帶模式照 --staged 查(Projects/筆記指令健檢與規格閘小修_計劃 S22;原本 rc2)
    check("②沒帶 --staged / --diff → 照 --staged 查、講用了預設", r.returncode == 0 and "照 --staged" in r.stderr, r.stderr[-300:])
    rc, out = _nh_check(root, "--diff", "deadbeef..HEAD")
    check("③起點在本機找不到、也沒有主線 → 從空樹算、照查(不再 fail-open;2026-09-28 漏網修正)", rc == 1 and "找不到" in out and "c.py" in out, out[-300:])
    # 代碼審 r1 邊界席:三個點原本被切成「HEAD~1 到 .HEAD」、找不到就放行——同一條違規完全沒擋
    for bad in ("HEAD~1...HEAD", "HEAD~1..HEAD..HEAD", "..HEAD", "HEAD~1..", ""):
        rc, out = _nh_check(root, "--diff", bad)
        check(f"③b 範圍寫法不對({bad})→ rc2、講明要兩個點兩端都有,不當成找不到放行", rc == 2 and "兩個點" in out, out[-300:])
    bare = Path(tempfile.mkdtemp(prefix="gctl-nh-novault-"))
    sp.run(["git", "init", "-q", str(bare)], capture_output=True)
    rc, out = _nh_check(bare)
    check("④沒有圖譜 → 說一句跳過 rc0", rc == 0 and "沒有圖譜" in out, out[-300:])


def t_nodehome_gate_switch():
    """[S37] node_home.gate:warn 全部改提醒、off 不跑、壞值退回 on 並出聲。"""
    print("t_nodehome_gate_switch")
    for mode, want_rc, want in (("warn", 0, "提醒(node_home.gate=warn,不擋)"), ("off", 0, "關掉了"), ("bogus", 1, "看不懂")):
        root = _nh_repo({"node_home": {"gate": mode}})
        _nh_base(root)
        _nh_file(root, "src/c.py")
        _nh_git(root, "add", "-A")
        rc, out = _nh_check(root)
        check(f"①gate={mode} → rc{want_rc}、訊息有「{want}」", rc == want_rc and want in out, out[-400:])
        if mode in ("warn", "off"):
            _rc, dout = _nh_doctor(root)
            check(f"②gate={mode} 時健檢開頭就講", f"設成 {mode}" in dout.split("[", 1)[0], dout[:300])


def t_nodehome_reads_index_not_worktree():
    """[S38] 提交前只讀提交索引:工作目錄裡另一個會談改到一半、還沒加進索引的東西不影響判定。"""
    print("t_nodehome_reads_index_not_worktree")
    root = _nh_repo()
    _nh_base(root)
    _nh_file(root, "src/c.py")
    _nh_node(root, "C", about=["src/c.py"], body="`src/c.py`")
    _nh_git(root, "add", "-A")
    _nh_node(root, "C", about=[], body="另一個會談正在搬家,還沒加進索引")
    rc, out = _nh_check(root)
    check("①索引裡 C 有管 c.py、工作目錄的過渡狀態不算 → rc0", rc == 0, out[-600:])
    _nh_node(root, "C", about=["src/c.py"], body="`src/c.py`")
    _nh_git(root, "rm", "-q", "--cached", "docs/kg-knowledge/Systems/C.md")
    rc, out = _nh_check(root)
    check("②反過來:工作目錄有、索引沒有 → 照索引判 rc1", rc == 1 and "c.py" in out, out[-600:])


def t_nodehome_check_edge_paths():
    """[S31] 非 UTF-8 檔名不炸、不算需要家的檔、給提醒;改名算新路徑新增。"""
    print("t_nodehome_check_edge_paths")
    import subprocess as sp
    root = _nh_repo()
    _nh_base(root)
    name = b"src/\xa4\xa4\xa4\xe5.py"
    blob = sp.run(["git", "-C", str(root), "hash-object", "-w", "--stdin"], input=b"y = 1\n", capture_output=True).stdout.strip()
    sp.run([b"git", b"-C", str(root).encode(), b"update-index", b"--add", b"--cacheinfo", b"100644," + blob + b"," + name], capture_output=True)
    rc, out = _nh_check(root)
    check("①非 UTF-8 檔名:不炸、不擋、提醒改名", rc == 0 and "Traceback" not in out and "不是 UTF-8" in out, out[-600:])


def t_nodehome_skips_symlinks_and_submodules():
    """[S40] 連結檔與子模組照檔案模式排除,不看副檔名。"""
    print("t_nodehome_skips_symlinks_and_submodules")
    import subprocess as sp, os as _os
    root = _nh_repo()
    _nh_base(root)
    _os.symlink("a.py", root / "src" / "link.py")
    blob = "a" * 40
    sp.run(["git", "-C", str(root), "update-index", "--add", "--cacheinfo", f"160000,{_nh_git(root, 'rev-parse', 'HEAD').stdout.strip()},vendor/sub.py"], capture_output=True)
    _nh_git(root, "add", "src/link.py")
    rc, out = _nh_check(root)
    check("①連結檔與子模組不算需要家的檔 → rc0", rc == 0 and "link.py" not in out and "sub.py" not in out, out[-600:])


def _nh_hook_repo():
    """掛鉤測試用:真的 lumos 放進 scripts/lumos(提交前、推送前掛鉤從那裡叫)。"""
    import os as _os
    root = _nh_repo()
    (root / "scripts").mkdir(exist_ok=True)
    (root / "scripts" / "lumos").symlink_to(Path(GRAPHCTL).resolve())
    return root


def _nh_run_hook(root, hook, stdin=None):
    import subprocess as sp, os as _os
    env = dict(_os.environ, GIT_DIR=str(root / ".git"))
    r = sp.run(["bash", str(Path(GRAPHCTL).resolve().parent / "hooks" / hook)], cwd=str(root),
               input=stdin, capture_output=True, text=True, env=env, timeout=180)
    return r.returncode, r.stdout + r.stderr


def t_precommit_runs_home_check():
    """[S25] 提交前掛鉤在逐篇格式檢查之後、「改程式沒動圖譜」之前呼叫 home check --staged;擋下就不提交;合併提交跳過。"""
    print("t_precommit_runs_home_check")
    hook_txt = (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-commit").read_text(encoding="utf-8")
    i_l, i_h, i_3 = hook_txt.find("# Gate L:"), hook_txt.find("home check --staged"), hook_txt.find("# Gate 3:")
    check("①位置:逐篇格式檢查之後、改程式沒動圖譜那道之前", 0 <= i_l < i_h < i_3, f"{i_l} {i_h} {i_3}")
    runs = [hook_txt.find(s) for s in ('"$REPO_ROOT/scripts/lumos" commit-checks', "_lumos_checks_block _lumos_check_run")]
    check("①檢查表併跑與一道一道跑,兩個叫它的地方都在「改程式沒動圖譜」那道之前", all(i_h < i < i_3 for i in runs), f"{i_h} {runs} {i_3}")
    calls = [l for l in hook_txt.splitlines() if "--sync-only" in l and not l.lstrip().startswith("#")]
    check("②舊的反引號點名(impact --sync-only)不再被呼叫,改由 home check 照家算", not calls, str(calls))
    root = _nh_hook_repo()
    _nh_base(root)
    _nh_file(root, "src/c.py")
    (root / "docs" / "kg-knowledge" / "Verification" / "v.md").write_text(
        "---\ntype: verification\nstatus: pass\ndate: 2026-09-11\nvalid_under: x\nrevalidate_when: x\ntags:\n  - type/verification\n  - status/pass\n---\n# v\n", encoding="utf-8")
    _nh_git(root, "add", "-A")
    rc, out = _nh_run_hook(root, "pre-commit")
    check("③新增沒家的檔、同時有圖譜筆記加進索引 → 仍然擋(不會被改程式沒動圖譜那道提早放行)", rc == 1 and "c.py" in out, out[-600:])
    _nh_node(root, "C", about=["src/c.py"], body="`src/c.py`")
    _nh_git(root, "add", "-A")
    rc, out = _nh_run_hook(root, "pre-commit")
    check("④補了家 → 放行", rc == 0, out[-600:])
    _nh_git(root, "commit", "-qm", "c 有家", "--no-verify")
    _nh_git(root, "checkout", "-qb", "side")
    _nh_file(root, "src/d.py")
    (root / "docs" / "kg-knowledge" / "Verification" / "v2.md").write_text(
        "---\ntype: verification\nstatus: pass\ndate: 2026-09-11\nvalid_under: x\nrevalidate_when: x\ntags:\n  - type/verification\n  - status/pass\n---\n# v2\n", encoding="utf-8")
    _nh_commit(root, "side 加了沒家的檔(繞過)")
    _nh_git(root, "checkout", "-q", "-")
    _nh_file(root, "src/e.py", "e\n")
    _nh_node(root, "E", about=["src/e.py"], body="`src/e.py`")
    _nh_commit(root, "main 前進")
    _nh_git(root, "merge", "--no-ff", "--no-commit", "side")
    rc, out = _nh_run_hook(root, "pre-commit")
    check("⑤合併提交跳過(推送前整段比會接住)", rc == 0 and "合併提交跳過" in out, out[-600:])


def t_prepush_runs_home_check():
    """[S26] 推送前把這次要推的範圍整段查一次;新分支起點=不在任何遠端分支上的最早提交的上一個,不從頭掃。"""
    print("t_prepush_runs_home_check")
    import subprocess as sp, os as _os
    d = Path(tempfile.mkdtemp(prefix="gctl-nh-pp-"))
    sp.run(["git", "init", "-q", str(d)], capture_output=True)
    for k, v in (("user.email", "t@t"), ("user.name", "t")):
        sp.run(["git", "-C", str(d), "config", k, v], capture_output=True)
    log = d / "argv.log"
    sd = d / "scripts"
    sd.mkdir()
    (sd / "lumos").write_text(
        "#!/usr/bin/env python3\nimport sys, json, pathlib, os\n"
        f"pathlib.Path({str(log)!r}).open('a').write(' '.join(sys.argv[1:]) + '\\n')\n"
        "c = sys.argv[1] if len(sys.argv) > 1 else ''\n"
        "if c == 'python-path':\n    print(sys.executable); sys.exit(0)\n"   # 掛鉤先問 3.14 在哪(最低 Python 3.14)
        + _HOOK_API_FAKE +   # 再握手問掛鉤介面版本
        "if c == 'impact' and '--json' in sys.argv:\n"
        "    print(json.dumps({'range': 'x', 'files': [], 'results': [], 'sync': {'touched_nodes': [], 'missing': []}, 'meta': {}}))\n"
        "elif c == 'pitfalls' and '--json' in sys.argv:\n"
        "    print(json.dumps({'tier': 'standard'}))\n"
        "if c == 'home' and os.environ.get('FAKE_HOME_RC'):\n"
        "    sys.exit(int(os.environ['FAKE_HOME_RC']))\n"
        "sys.exit(0)\n", encoding="utf-8")
    _os.chmod(sd / "lumos", 0o755)
    def commit(msg):
        (d / f"{msg}.txt").write_text(msg, encoding="utf-8")
        sp.run(["git", "-C", str(d), "add", "-A"], capture_output=True)
        sp.run(["git", "-C", str(d), "commit", "-qm", msg, "--no-verify"], capture_output=True)
        return sp.run(["git", "-C", str(d), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    def pp(stdin, **env):
        log.unlink(missing_ok=True)
        e = dict(_os.environ, GIT_DIR=str(d / ".git"), **env)
        r = sp.run(["bash", str(Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push")], cwd=str(d),
                   input=stdin, capture_output=True, text=True, env=e, timeout=180)
        lines = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
        return r.returncode, [l for l in lines if l.startswith("home check")], r.stdout + r.stderr
    z = "0" * 40
    c1 = commit("c1")
    rc, hl, out = pp(f"refs/heads/main {c1} refs/heads/main {z}\n")
    empty = sp.run(["git", "-C", str(d), "hash-object", "-t", "tree", "/dev/null"], capture_output=True, text=True).stdout.strip()
    check("①真的全新(最早的提交沒有上一個)→ 從空樹比", any(f"--diff {empty}..{c1}" in l for l in hl), "\n".join(hl) + out[-300:])
    sp.run(["git", "-C", str(d), "update-ref", "refs/remotes/origin/main", c1], capture_output=True)
    c2 = commit("c2")
    c3 = commit("c3")
    rc, hl, out = pp(f"refs/heads/main {c3} refs/heads/main {c1}\n")
    check("②一般更新 → 遠端舊值..本地新值", any(f"--diff {c1}..{c3}" in l for l in hl), "\n".join(hl))
    sp.run(["git", "-C", str(d), "checkout", "-qb", "feature"], capture_output=True)
    c4 = commit("c4")
    rc, hl, out = pp(f"refs/heads/feature {c4} refs/heads/feature {z}\n")
    check("③新分支 → 起點是不在遠端分支上的最早提交(c2)的上一個(c1),不從頭掃", any(f"--diff {c1}..{c4}" in l for l in hl), "\n".join(hl))
    rc, hl, out = pp(f"refs/heads/old {c1} refs/heads/old {z}\n")
    check("④要推的提交全都已在遠端 → 不查", not hl, "\n".join(hl))
    rc, hl, out = pp(f"refs/heads/main {c3} refs/heads/main {c1}\n", FAKE_HOME_RC="1")
    check("⑤home check 回 rc1 → 推送擋下,並講逃生路", rc == 1 and "node_home.gate" in out, out[-400:])
    rc, hl, out = pp(f"refs/heads/main {c3} refs/heads/main {c1}\n", FAKE_HOME_RC="3")
    check("⑥lumos 自己出錯(非 0/1)→ 放行", rc == 0, out[-400:])


def t_nodehome_check_gov_events_registered():
    """[S27] 擋下與放行都記進治理帳;閘名登記在已知閘名單與統計語意表;擋下事件帶(檔,節點)配對。"""
    print("t_nodehome_check_gov_events_registered")
    import json as _j
    m = _load_lumos_inproc()
    for g in ("nodehome-check", "check-s8", "check-s9", "check-s10"):
        check(f"①{g} 在已知閘名單", g in m._KNOWN_GATES)
    check("②統計語意表標明這個來源記的是檔案路徑", "nodehome-check" in m._STATS_NODE_SEMANTICS)
    root = _nh_repo()
    (root / "docs" / ".governance-log.jsonl").write_text("", encoding="utf-8")
    _nh_base(root)
    _nh_file(root, "src/a.py", "x = 2\n")
    _nh_node(root, "B", about=["src/b.py"], body="`src/b.py` 寫 a 的事")
    _nh_git(root, "add", "-A")
    rc, _out = _nh_check(root)
    evs = [_j.loads(l) for l in (root / "docs" / ".governance-log.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    ev = next((e for e in evs if e.get("gate") == "nodehome-check"), {})
    check("③擋下事件:gate=nodehome-check、kind=blocked", rc == 1 and ev.get("kind") == "blocked", str(ev)[:300])
    check("④擋下事件帶(檔,節點)配對", ["src/a.py", "Systems/B.md"] in (ev.get("pairs") or []), str(ev)[:300])
    _nh_git(root, "checkout", "-q", "HEAD", "--", ".")
    _nh_file(root, "src/a.py", "x = 3\n")
    _nh_git(root, "add", "-A")
    rc, _out = _nh_check(root)
    evs = _gov_events_all(root / "docs")      # passed 寫本機帳
    check("⑤放行也記一筆(kind=passed)", rc == 0 and any(e.get("gate") == "nodehome-check" and e.get("kind") == "passed" for e in evs), str(evs[-1:])[:300])


def t_nodehome_diff_clamps_to_golive():
    """[S26] --diff 的起點早於「提交前掛鉤第一次有這道檢查」的那個提交時,改從那裡算(上線前進來的是舊帳)。"""
    print("t_nodehome_diff_clamps_to_golive")
    root = _nh_repo()
    _nh_base(root)
    _nh_file(root, "src/old.py")
    _nh_commit(root, "上線前沒家就進來了")
    (root / "scripts" / "hooks").mkdir(parents=True)
    (root / "scripts" / "hooks" / "pre-commit").write_text('#!/bin/bash\nlumos home check --staged\n', encoding="utf-8")
    _nh_commit(root, "裝上這道檢查")
    _nh_file(root, "src/new.py")
    _nh_commit(root, "上線後沒家(繞過)")
    rc, out = _nh_check(root, "--diff", "4b825dc642cb6eb9a060e54bf8d69288fbee4904..HEAD")
    check("①從空樹比也只擋上線後新增的 new.py,不擋上線前的 old.py", rc == 1 and "new.py" in out and "old.py" not in out, out[-600:])


def _nh_doctor(root):
    import subprocess as sp
    r = sp.run([sys.executable, GRAPHCTL, "--vault", str(root / "docs" / "kg-knowledge"), "doctor", "--verbose"],
               capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def t_doctor_nodehome_sections():
    """[S28] 健檢多三段(沒家的檔、寫了別人檔名的節點、管太多沒寫負責範圍):不擋、排在合約條數那段之後、[H] 之前。"""
    print("t_doctor_nodehome_sections")
    root = _nh_repo()
    _nh_base(root)
    _nh_file(root, "src/legacy.py")
    for f in ("c", "d", "e", "f"):
        _nh_file(root, f"lib/{f}.py")
    _nh_node(root, "Big", about=[f"lib/{f}.py" for f in "cdef"], resp=None, body="`lib/c.py`")
    _nh_node(root, "A", about=["src/a.py"], body="`src/a.py` 也寫了 `src/b.py`")
    _nh_commit(root, "舊帳三種都有")
    rc, out = _nh_doctor(root)
    i7, i8, i9, i10, ih = (out.find(x) for x in ("[S7]", "[S8]", "[S9]", "[S10]", "[H]"))
    check("①三段都在,順序 S7 < S8 < S9 < S10 < H", 0 <= i7 < i8 < i9 < i10 < ih, f"{i7} {i8} {i9} {i10} {ih}")
    s8, s9, s10 = out[i8:i9], out[i9:i10], out[i10:ih]
    import re as _re2
    _lines = out.splitlines()
    _prev = {k: next((_lines[j - 1] for j, l in enumerate(_lines) if k in l and j > 0), None) for k in ("[S9]", "[S10]")}
    check("①b S9、S10 前面各空一行(代碼審 r1 邊界席:原本三段黏在一起)",
          all(v is not None and not _re2.sub(r"\x1b\[[0-9;]*m", "", v).strip() for v in _prev.values()), repr(_prev))
    check("②S8 列出沒家的舊檔", "src/legacy.py" in s8, s8[:400])
    check("③S9 列出寫了別人檔名的節點", "Systems/A" in s9 and "src/b.py" in s9, s9[:400])
    check("④S10 列出管超過上限沒寫負責範圍的節點", "Systems/Big" in s10 and "管 4 支" in s10, s10[:400])
    rc2, out2 = _nh_doctor(_nh_repo())
    check("⑤只有軟提醒時 rc 不因這三段改變(空圖譜也不炸)", "Traceback" not in out2, out2[-300:])


def t_doctor_nodehome_sections_share_check_logic():
    """[S29] 健檢三段跟 home check 共用同一套函式(需要家的檔、家、別人的檔、讀快照)。"""
    print("t_doctor_nodehome_sections_share_check_logic")
    import ast as _ast
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    tree = _ast.parse(src)
    def called(name):
        fn = next(f for f in tree.body if isinstance(f, _ast.FunctionDef) and f.name == name)
        return {c.func.id for c in _ast.walk(fn) if isinstance(c, _ast.Call) and isinstance(c.func, _ast.Name)}
    led, ev = called("_nodehome_ledger"), called("_nodehome_evaluate") | called("cmd_home_check")
    for f in ("_nodehome_side", "_nodehome_required", "_nodehome_homes", "_nodehome_refs", "_nodehome_config"):
        check(f"①健檢與提交前檢查都用 {f}", f in led and f in ev, f"led={f in led} ev={f in ev}")


def t_doctor_nodehome_splits_bypassed_from_legacy():
    """[S39] 沒家的檔分兩群:守衛上線後才新增的(有人繞過)排最前、講明;上線前就在的是舊帳。"""
    print("t_doctor_nodehome_splits_bypassed_from_legacy")
    root = _nh_repo()
    _nh_base(root)
    _nh_file(root, "src/old.py")
    _nh_commit(root, "上線前")
    (root / "scripts" / "hooks").mkdir(parents=True)
    (root / "scripts" / "hooks" / "pre-commit").write_text("#!/bin/bash\nlumos home check --staged\n", encoding="utf-8")
    _nh_commit(root, "裝上檢查")
    _nh_file(root, "src/sneak.py")
    _nh_commit(root, "繞過")
    rc, out = _nh_doctor(root)
    s8 = out[out.find("[S8]"):out.find("[S9]")]
    ib, il = s8.find("上線之後才新增"), s8.find("上線前就在")
    check("①兩群都在,繞過的那群排前面", 0 <= ib < il, s8[:600])
    check("②sneak.py 在繞過那群、old.py 在舊帳那群", "sneak.py" in s8[ib:il] and "old.py" in s8[il:], s8[:600])


def t_new_system_with_code_and_responsibility():
    """[S19] lumos new system 可以帶 --code(可多支)與 --responsibility,一次建好;全部先驗完才建檔。"""
    print("t_new_system_with_code_and_responsibility")
    import subprocess as sp
    root = _nh_repo()
    _nh_file(root, "src/a.py")
    _nh_file(root, "src/b.py")
    _nh_commit(root, "init")
    kb = root / "docs" / "kg-knowledge"
    def new(*a):
        return sp.run([sys.executable, GRAPHCTL, "--vault", str(kb), "new", *a], capture_output=True, text=True)
    r = new("system", "兩支", "--code", "src/a.py", "--code", "src/b.py", "--responsibility", "負責 a 與 b 的計算規則,不管畫面")
    txt = (kb / "Systems" / "兩支.md").read_text(encoding="utf-8") if (kb / "Systems" / "兩支.md").exists() else ""
    check("①建好了,about_code 兩支、負責範圍都寫進去", r.returncode == 0 and "  - src/a.py" in txt and "  - src/b.py" in txt
          and "responsibility: 負責 a 與 b 的計算規則" in txt, r.stdout[-300:] + r.stderr[-300:] + txt[:400])
    r = new("system", "壞路徑", "--code", "src/nope.py", "--responsibility", "負責 a 與 b 的計算規則,不管畫面")
    check("②路徑不存在 → rc2、不建檔", r.returncode == 2 and not (kb / "Systems" / "壞路徑.md").exists(), r.stderr[-300:])
    r = new("system", "太短", "--code", "src/a.py", "--responsibility", "管 a")
    check("③負責範圍太短 → rc2、不建檔", r.returncode == 2 and not (kb / "Systems" / "太短.md").exists(), r.stderr[-300:])
    r = new("project", "計劃", "--code", "src/a.py")
    check("④--code 用在計劃 → rc2", r.returncode == 2, r.stderr[-300:])
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("⑤用這個指令建出來的節點直接過每支檔有家的檢查", rc == 0, out[-400:])
    # 代碼審 r1 對答案席:條文說事故筆記也能用 --code,原本只驗了 system
    r = new("issue", "某事故", "--code", "src/b.py")
    txt = (kb / "Issues" / "某事故.md").read_text(encoding="utf-8") if (kb / "Issues" / "某事故.md").exists() else ""
    check("⑥事故筆記也能帶 --code,寫進 about_code", r.returncode == 0 and "  - src/b.py" in txt, r.stderr[-300:] + txt[:300])
    # 代碼審 r1 架構席:寫回被擋或逾時(丟例外)也要講「筆記建好了」、其餘項目照做完,跟下面回掛那兩段同一套
    import io, contextlib
    m = _load_lumos_inproc()
    real = m.cmd_append
    def boom(env, rel, key, value):
        if key == "about_code":
            raise RuntimeError("等了 60 秒還輪不到寫入")
        return real(env, rel, key, value)
    m.cmd_append = boom
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            try:
                rc = m.cmd_new(m.Env(kb), "system", "逾時", "2026-09-11", code=["src/a.py"], responsibility="負責 a 的計算規則,不管畫面")
            except RuntimeError:
                rc = "穿出去了"
    finally:
        m.cmd_append = real
    txt = (kb / "Systems" / "逾時.md").read_text(encoding="utf-8") if (kb / "Systems" / "逾時.md").exists() else ""
    check("⑦--code 寫回逾時不穿出去、rc2、印「筆記建好了」", rc == 2 and "筆記建好了" in err.getvalue(), str(rc) + err.getvalue()[-300:])
    check("⑧其餘項目照做完(負責範圍照樣寫進去)", "responsibility: 負責 a 的計算規則" in txt, txt[:400])
    check("⑨同一次失敗只印一行提醒(代碼審 r2 正確性席、邊界席:原本例外那段印一次、外層又印一次)",
          err.getvalue().count("沒寫進 about_code") == 1, err.getvalue()[-400:])
