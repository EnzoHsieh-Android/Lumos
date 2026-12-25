# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_136_situation_rule:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ───────────── 選擇點與人裁依模組換指令(Projects/選擇點與人裁依模組換指令_計劃)S5:人裁 ─────────────
# 例設定(計劃〈預期值表〉開頭):平台 android(kotlin-junit、平台根是專案根)、run_cmd 指 app、表列 core/money、feature/checkout/impl、feature/cart。
# 假 gradlew(提交進專案、在隔離工作樹裡被叫):任務名去掉最後一段就是模組資料夾,只有那個資料夾的測試檔裡有那支測試才「找得到」(找不到回 1,
# 像真的 Gradle 的 No tests found);正式碼被套了壞法(Screen.kt 換成 flatMapConcat、Vm.kt 的 === 換成 !==)而且測試名列在 KILL 裡就紅。
# 每次被叫在控制資料夾(專案外)的 log 記一行「任務<TAB>測試名<TAB>base|mut<TAB>found|missing」。
_MCS_GRADLEW = r'''import os
import re
import sys
CTL = %r
KILL = %r
args = sys.argv[1:]
names, tasks, i = [], [], 0
while i < len(args):
    a = args[i]
    if a == "--tests" and i + 1 < len(args):
        names.append(args[i + 1].lstrip("*"))
        i += 2
        continue
    if not a.startswith("-"):
        tasks.append(a)
    i += 1
task = tasks[0] if tasks else ""
name = names[0] if names else ""
mod = "/".join(task.strip(":").split(":")[:-1])


def read(rel):
    try:
        with open(rel, encoding="utf-8") as fh:
            return fh.read()
    except OSError:
        return ""


found = False
for base, _dirs, files in os.walk(os.path.join(mod, "src", "test")):
    for fn in files:
        if re.search(r"\bfun %%s\(" %% re.escape(name), read(os.path.join(base, fn))):
            found = True
mut = "flatMapConcat { search" in read(%r) or "!==" in read(%r)
with open(os.path.join(CTL, "log"), "a", encoding="utf-8") as fh:
    fh.write("\t".join([task, name, "mut" if mut else "base", "found" if found else "missing"]) + "\n")
if not found:
    print("FAILURE: Build failed with an exception.")
    print("No tests found for given includes: [*" + name + "](--tests filter)")
    sys.exit(1)
if mut and name in KILL:
    print("x.T > " + name + " FAILED")
    print("    java.lang.AssertionError: expected:<1> but was:<2>")
    sys.exit(1)
print("x.T > " + name + " PASSED")
print("BUILD SUCCESSFUL in 1s")
'''
_MCS_APP_CMD = "./gradlew :app:testDebugUnitTest --tests '*{method}'"
_MCS_TABLE = {"core/money": "./gradlew :core:money:test --tests '*{method}'",
              "feature/checkout/impl": "./gradlew :feature:checkout:impl:testDebugUnitTest --tests '*{method}'",
              "feature/cart": "./gradlew :feature:cart:testDebugUnitTest --tests '*{method}'"}
_MCS_TESTS = {"app/src/test/kotlin/AppTest.kt": ("appOnly", "appTwo"),
              "core/money/src/test/kotlin/MoneyTest.kt": ("moneyOnly", "moneyTwo", "zeroIsRejected"),
              "feature/checkout/impl/src/test/kotlin/CheckoutTest.kt": ("checkoutOnly", "checkoutTwo", "zeroIsRejected"),
              "feature/cart/src/test/kotlin/CartTest.kt": ("cartOnly", "cartTwo"),
              "lib/extra/src/test/kotlin/ExtraTest.kt": ("extraOnly",)}
_MCS_SCREEN = "core/money/src/main/kotlin/app/Screen.kt"   # 情境段那條路改壞的檔(第 4 行的 flatMapLatest)
_MCS_VM = "core/money/src/main/java/x/Vm.kt"               # 選擇點那條路改壞的檔(第 5、6 行各一個 === 的選擇點)
_MCS_PLAN = "Projects/搜尋_計劃"
_MCS_TABLE_ADVICE = "照上面那句修模組指令表,或把同名的測試改名;修好、提交後再跑"
_MCS_OLD_ABORT_ADVICE = ("先讓綁定的那支在原碼上真的跑到而且綠:被跳過的(例如沒設連線字串的 SkippableFact)要讓它能跑,篩選沒選到要改 run_cmd 或綁定名,"
                         "同名分不清就改綁含命名空間的全名;是逾時就放寬時限")


def _mcs_cfg(table=None, **more):
    """例設定(多平台寫法、一個平台 android);table 換掉整張表,more 併進表。"""
    return {"platforms": {"android": {"profile": "kotlin-junit", "root": ".", "run_cmd": _MCS_APP_CMD,
                                      "module_cmds": {**(dict(_MCS_TABLE) if table is None else table), **more}}}}


def _mcs_repo(kill=("moneyOnly", "appTwo")):
    """人裁兩條路共用的專案:main 上是例設定的樹(五個模組各一支建置檔,feature/cart 的是 Android 函式庫)、測試檔、假 gradlew、計劃與家節點;
    feat/sit 上加 Screen.kt(情境段)與 Vm.kt 的兩行選擇點。→ (專案根, 假 ast-grep 目錄, 控制資料夾)。"""
    ctl = _mc_tmp("mcs-ctl")
    v = _KSP_V
    kt = {rel: "import org.junit.Test\n\nclass T {\n" + "".join(f"    @Test\n    fun {n}() {{\n    }}\n\n" for n in names) + "}\n"
          for rel, names in _MCS_TESTS.items()}
    builds = {f"{d}/build.gradle.kts": ('plugins {\n    id("com.android.library")\n}\n' if d == "feature/cart" else "// build\n")
              for d in ("app", "core/money", "feature/checkout/impl", "feature/cart", "lib/extra")}
    base = {f"{v}/{_MCS_PLAN}.md": _SRL_PLAN.format(accept=_SRL_ACCEPT),
            f"{v}/Systems/搜尋.md": _KSP_HOME.format(code=_MCS_SCREEN + "\n  - " + _MCS_VM),
            "settings.gradle.kts": "// settings\n", "gradlew": f"#!{sys.executable}\n" + _MCS_GRADLEW % (str(ctl), tuple(kill), _MCS_SCREEN, _MCS_VM),
            _MCS_VM: _choice_wrap("        go()\n"), **kt, **builds}
    src, hits = _ck_hits(2)
    root = _sit_repo(base, {_MCS_SCREEN: _SRL_KT, _MCS_VM: src}, config=_mcs_cfg())
    (root / "gradlew").chmod(0o755)
    subprocess.run(["git", "update-index", "--chmod=+x", "gradlew"], cwd=root, capture_output=True)
    subprocess.run(["git", "commit", "-qm", "gradlew 可執行"], cwd=root, capture_output=True)
    return root, _choice_fake_sg({src: hits}), ctl


def _mcs_commit(root, cfg=None, msg="c"):
    """(選填)換設定,然後把工作目錄全部提交(人裁要求簿記檔以外乾淨)。"""
    import json as _j
    if cfg is not None:
        (Path(root) / ".lumos" / "config.json").write_text(_j.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=root, capture_output=True)
    subprocess.run(["git", "commit", "-qm", msg], cwd=root, capture_output=True)


def _mcs_log(ctl, clear=True):
    """假 gradlew 的紀錄 → [[任務, 測試名, base|mut, found|missing]…];預設讀完清掉。"""
    p = Path(ctl) / "log"
    rows = [ln.split("\t") for ln in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []
    if clear and p.exists():
        p.unlink()
    return rows


def _mcs_seg(root, cat, test, clause=_SRL_CLAUSE):
    """情境段那條路:真的指令入口(子程序 lumos situation-rule --seg …),段身分照這次範圍(main..HEAD)現算。"""
    m = _load_lumos_inproc()
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
    rows, _e = m._kt_decision_table(cat)
    seg = next((s["seg"] for s in m._kt_situation_segments(root, "main..HEAD", sha, table=rows) if s["file"] == _MCS_SCREEN), None)
    return _srl_run(root, cat, *_srl_args(seg or "x", **{"--file": _MCS_SCREEN, "--test": test, "--clause": clause}))


def _mcs_point(root, fake, line, test, clause=_CK_POINT_CLAUSE):
    """選擇點那條路:真的指令入口(子程序 lumos situation-rule --point …)。"""
    return subprocess.run([sys.executable, GRAPHCTL, "--vault", str(Path(root) / _KSP_V), "situation-rule", "--point", f"{_MCS_VM}:{line}",
                           "--plan", _MCS_PLAN, "--clause", clause, "--test", test, "--consent", "好,照這條寫回", "--diff", "main..HEAD",
                           "--gap", "spec-missing", "--parent", "none"], cwd=root, capture_output=True, text=True,
                          env=_ck_env(fake, floor="5"), stdin=subprocess.DEVNULL)


def _mcs_block_line(r):
    """標準錯誤裡「擋下:」開頭的那一行(沒有回空字串)。"""
    return next((ln for ln in r.stderr.splitlines() if ln.startswith("擋下:")), "")


def t_situation_rule_module_cmd():
    """[選擇點與人裁依模組換指令 S5] 人裁(lumos situation-rule)綁的測試在表內模組時,兩條路(情境段 --seg、選擇點 --point)的事前檢查看那個模組的指令、
    殺傷力用那條指令量基準(原碼上綠)並跑壞法,訊息不再有空窗期提示,選擇點那條路寫的帳帶引擎交回的模組;表有錯、同名跨模組在叫引擎之前拒絕
    (結束碼 2、計劃不動、訊息以「擋下:模組指令表:」開頭);Android 任務檢查點名模組、指到表的那一列、不印模組候選;引擎回的錯誤列說明以
    「模組指令表:」開頭時下一步建議是修表或改名;_situation_rule_kill_advice 只收一個參數,兩句空窗期常數與 _situation_rule_module_gap 不在了。
    判準來源:計劃〈人裁〉、〈選擇點端〉Android 任務檢查與〈預期值表〉S5 七列(581–587 行)。
    應抓到的錯:人裁仍用平台的 run_cmd(基準找不到表內模組的測試)、帳上的模組取自事前檢查而不是引擎交回的列、表有錯或同名時照跑引擎、
    Android 任務檢查讀 Gradle 路徑拼出來的資料夾(不是表的鍵)、空窗期提示沒拿乾淨。"""
    import inspect
    m = _load_lumos_inproc()
    cat = _srl_cat()
    root = fake = ctl = None
    try:
        root, fake, ctl = _mcs_repo()
        plan = Path(root) / _KSP_V / (_MCS_PLAN + ".md")
        plan0 = plan.read_bytes()

        # 584 行:同名跨模組(zeroIsRejected 在 core/money 與 feature/checkout/impl 各一份,兩個都在表內、指令不同)→ 兩條路都在叫引擎之前拒絕
        for label, run in (("情境段", lambda: _mcs_seg(root, cat, "zeroIsRejected")), ("選擇點", lambda: _mcs_point(root, fake, 5, "android:zeroIsRejected"))):
            r = run()   # 一條路跑完就讀假腳本的紀錄,再跑下一條(先兩條都跑完,第二條會讀到被清掉的空紀錄)
            line = _mcs_block_line(r)
            check(f"S5 {label}那條路、人裁綁 zeroIsRejected → 結束碼 2,標準錯誤那一句以「擋下:模組指令表:」開頭、含兩個資料夾、以「殺傷力沒跑,計劃沒動」結尾",
                  r.returncode == 2 and line.startswith("擋下:模組指令表:") and "core/money" in line and "feature/checkout/impl" in line
                  and line.endswith("殺傷力沒跑,計劃沒動"), f"rc={r.returncode} {r.stderr[-600:]}")
            check(f"S5 {label}那條路、綁 zeroIsRejected → 假腳本沒被叫過、計劃沒動", _mcs_log(ctl) == [] and plan.read_bytes() == plan0, r.stderr[-300:])

        # ★對照★ 綁不在表內模組的 appTwo(假腳本設定成壞法下會紅):照舊用平台的 run_cmd、判殺掉、寫回——這一組現在就該綠,
        # 證明這份夾具的假腳本分得出任務、殺得掉壞法(下面 moneyOnly 那幾條紅不是夾具壞掉)
        r = _mcs_seg(root, cat, "appTwo", clause=_SRL_CLAUSE.replace("丟掉", "蓋掉"))
        log = _mcs_log(ctl)
        app_kl = [x for x in _srl_kill(root) if x.get("test") == "appTwo"]
        check("S5 ★對照★ 情境段那條路綁 appTwo(不在表內的模組)→ 假腳本記到的基準與壞法都是 :app:testDebugUnitTest、基準找得到而且綠;判殺掉、條款寫回",
              r.returncode == 0 and log == [[":app:testDebugUnitTest", "appTwo", "base", "found"], [":app:testDebugUnitTest", "appTwo", "mut", "found"]]
              and "[test:appTwo]" in plan.read_text(encoding="utf-8"), f"rc={r.returncode} {log} {r.stderr[-400:]}")
        check("S5 ★對照★ 同上:殺傷力帳本那一筆是 killed、沒有弱證據、沒有 module 欄(無模組組)",
              len(app_kl) == 1 and app_kl[0].get("verdict") == "killed" and app_kl[0].get("weak") is False and "module" not in app_kl[0], str(app_kl)[:400])
        _mcs_commit(root, msg="對照寫回")
        plan0 = plan.read_bytes()

        # 581 行:情境段那條路綁 moneyOnly
        r = _mcs_seg(root, cat, "moneyOnly")
        log = _mcs_log(ctl)
        both = r.stdout + r.stderr
        check("S5 情境段那條路綁 moneyOnly → 假腳本記到的基準是 :core:money:test、原碼上是綠(找得到那支測試)",
              bool(log) and log[0] == [":core:money:test", "moneyOnly", "base", "found"], f"{log} {r.stderr[-400:]}")
        check("S5 情境段那條路綁 moneyOnly → 壞法也用 :core:money:test 跑、沒有任何一次是 :app:testDebugUnitTest",
              [x[2] for x in log] == ["base", "mut"] and all(x[0] == ":core:money:test" for x in log), str(log))
        check("S5 情境段那條路綁 moneyOnly → 判殺掉(結束碼 0、條款寫回計劃、綁 moneyOnly)",
              r.returncode == 0 and f"{_SRL_CLAUSE} [test:moneyOnly]" in plan.read_text(encoding="utf-8"), f"rc={r.returncode} {r.stderr[-500:]}")
        check("S5 情境段那條路綁 moneyOnly → 輸出不含「還不會依模組換指令」(空窗期提示拿掉了)", "還不會依模組換指令" not in both and "不要為此改 run_cmd" not in both,
              both[-500:])
        seg_kl = [x for x in _srl_kill(root) if x.get("test") == "moneyOnly"]
        check("S5 情境段那條路綁 moneyOnly → 殺傷力帳本那一筆是 killed、平台欄 android、module 是 core/money(引擎自己分到模組組)",
              len(seg_kl) == 1 and seg_kl[0].get("verdict") == "killed" and seg_kl[0].get("platform") == "android" and seg_kl[0].get("module") == "core/money",
              str(seg_kl)[:400])
        _mcs_commit(root, msg="情境段寫回")

        # 582 行:選擇點那條路(--point),--test 是 android:moneyOnly
        r = _mcs_point(root, fake, 5, "android:moneyOnly")
        log = _mcs_log(ctl)
        ck = [e for e in _ck_gov(root, kind="choice-kill") if e.get("via") == "situation-rule"]
        check("S5 選擇點那條路 --test android:moneyOnly → 假腳本記到的基準是 :core:money:test(找得到、綠),壞法同一條",
              [x[:1] + x[2:] for x in log] == [[":core:money:test", "base", "found"], [":core:money:test", "mut", "found"]]
              and all(x[1] == "moneyOnly" for x in log), f"{log} {r.stderr[-400:]}")
        check("S5 選擇點那條路 → 判殺掉(結束碼 0、帳上一筆 choice-kill killed、via situation-rule)",
              r.returncode == 0 and len(ck) == 1 and ck[0].get("verdict") == "killed", f"rc={r.returncode} {ck} {r.stderr[-500:]}")
        check("S5 選擇點那條路寫的那筆帳:killing_test 是 android:moneyOnly、killing_module 是 core/money(引擎交回的模組)",
              len(ck) == 1 and ck[0].get("killing_test") == "android:moneyOnly" and ck[0].get("killing_module") == "core/money", str(ck)[:500])
        check("S5 選擇點那條路寫的那筆帳不帶 modules(人裁只知道自己綁的那一支)", len(ck) == 1 and "modules" not in ck[0], str(ck)[:500])
        check("S5 選擇點那條路 → 輸出不含「還不會依模組換指令」", "還不會依模組換指令" not in r.stdout + r.stderr, (r.stdout + r.stderr)[-400:])
        _mcs_commit(root, msg="選擇點寫回")

        # ★對照★ 選擇點那條路綁不在表內模組的 appOnly:那筆帳不帶 killing_module(這一條的前半「用平台指令」現在就綠)
        r = _mcs_point(root, fake, 6, "android:appOnly", clause=_CK_POINT_CLAUSE + "(對照)")
        log = _mcs_log(ctl)
        check("S5 ★對照★ 選擇點那條路綁 appOnly → 用 :app:testDebugUnitTest 跑(基準綠、壞法沒被抓到)、不寫帳",
              r.returncode == 2 and [x[0] for x in log] == [":app:testDebugUnitTest"] * 2 and "殺傷力判定是 survived" in r.stderr
              and len([e for e in _ck_gov(root, kind="choice-kill") if e.get("via") == "situation-rule"]) == len(ck), f"rc={r.returncode} {log} {r.stderr[-300:]}")

        # 583 行:表有錯(多一個鍵 nope,沒有建置檔)→ 兩條路都在叫引擎之前拒絕
        _mcs_commit(root, cfg=_mcs_cfg(nope="./gradlew :nope:test --tests '*{method}'"), msg="表有錯")
        plan1 = plan.read_bytes()
        for label, run in (("情境段", lambda: _mcs_seg(root, cat, "moneyOnly", clause=_SRL_CLAUSE.replace("丟掉", "不顯示"))),
                           ("選擇點", lambda: _mcs_point(root, fake, 6, "android:moneyOnly", clause=_CK_POINT_CLAUSE + "(表有錯)"))):
            r = run()   # 一條路跑完就讀假腳本的紀錄,再跑下一條(先兩條都跑完,第二條會讀到被清掉的空紀錄)
            line = _mcs_block_line(r)
            check(f"S5 表有錯、{label}那條路綁 moneyOnly → 結束碼 2,標準錯誤那一句以「擋下:模組指令表:平台 android 的 module_cmds 有錯——」開頭、"
                  "以「殺傷力沒跑,計劃沒動」結尾", r.returncode == 2 and line.startswith("擋下:模組指令表:平台 android 的 module_cmds 有錯——")
                  and line.endswith("殺傷力沒跑,計劃沒動"), f"rc={r.returncode} {r.stderr[-600:]}")
            check(f"S5 表有錯、{label}那條路 → 計劃檔沒被改、假腳本沒被叫過", plan.read_bytes() == plan1 and _mcs_log(ctl) == [], r.stderr[-300:])

        # 585 行:feature/cart 的指令寫成 :cart:test(專案裡沒有 cart 資料夾),feature/cart 的建置檔是 Android 函式庫 → Android 任務檢查擋下、點名模組
        check("S5 ★前置★ 專案裡沒有 cart 資料夾、feature/cart 的建置檔含 com.android.library",
              not (Path(root) / "cart").exists() and "com.android.library" in (Path(root) / "feature/cart/build.gradle.kts").read_text(encoding="utf-8"))
        _mcs_commit(root, cfg=_mcs_cfg(**{"feature/cart": "./gradlew :cart:test --tests '*{method}'"}), msg="cart 指令不對")
        for label, run in (("情境段", lambda: _mcs_seg(root, cat, "cartOnly", clause=_SRL_CLAUSE.replace("丟掉", "略過"))),
                           ("選擇點", lambda: _mcs_point(root, fake, 6, "android:cartOnly", clause=_CK_POINT_CLAUSE + "(cart)"))):
            r = run()   # 一條路跑完就讀假腳本的紀錄,再跑下一條(先兩條都跑完,第二條會讀到被清掉的空紀錄)
            # 測試執行器裡情境段那條路會先印一行「情境題型錄:LUMOS_KT_CATALOG 指定的…」(只在執行器裡才有),所以取第一個「擋下:」開頭的那一行
            first = _mcs_block_line(r)
            check(f"S5 cart 指令是 Android 的 test 任務、{label}那條路綁 cartOnly → 結束碼 2,標準錯誤第一行以「擋下:模組 feature/cart 的測試指令跑不了單支 Android 單元測試」開頭",
                  r.returncode == 2 and first.startswith("擋下:模組 feature/cart 的測試指令跑不了單支 Android 單元測試"), f"rc={r.returncode} {r.stderr[-700:]}")
            check(f"S5 同上({label})→ 整段不含「模組候選」、不含「預設平台的 run_cmd」;有一行指到表的那一列、有一行以「  模組:feature/cart」開頭",
                  r.returncode == 2 and "模組候選" not in r.stderr and "預設平台的 run_cmd" not in r.stderr
                  and any('platforms.android.module_cmds["feature/cart"]' in ln for ln in r.stderr.splitlines())
                  and any(ln.startswith("  模組:feature/cart") for ln in r.stderr.splitlines()), r.stderr[-700:])
            check(f"S5 同上({label})→ 假腳本沒被叫過、計劃沒動", _mcs_log(ctl) == [] and plan.read_bytes() == plan1, r.stderr[-300:])
        # ★對照★ 同一份設定、綁 moneyOnly(它的模組指令沒問題):Android 任務檢查不擋(擋的是那支測試所在模組的指令,不是整張表)
        r = _mcs_seg(root, cat, "moneyTwo", clause=_SRL_CLAUSE.replace("丟掉", "忽略"))
        log = _mcs_log(ctl)
        check("S5 ★對照★ cart 指令不對時綁 core/money 的 moneyTwo → 不被 Android 任務檢查擋、照跑殺傷力(用 :core:money:test)",
              "跑不了單支 Android 單元測試" not in r.stderr and bool(log) and all(x[0] == ":core:money:test" for x in log), f"rc={r.returncode} {log} {r.stderr[-400:]}")

        # 586 行:下一步建議
        adv = m._situation_rule_kill_advice
        try:
            got = adv({"verdict": "error", "detail": "模組指令表:平台 android 的測試 zeroIsRejected 在多個表內的模組各有一份"})
        except Exception as e:   # 還沒實作時不該丟;丟了就照紅記
            got = f"例外:{e!r}"
        check("S5 下一步建議:判定是錯誤、說明以「模組指令表:」開頭 → 修表或改名那一句", got == _MCS_TABLE_ADVICE, str(got))
        check("S5 那一句就是常數 _SITUATION_RULE_MODULE_TABLE_ADVICE", getattr(m, "_SITUATION_RULE_MODULE_TABLE_ADVICE", None) == _MCS_TABLE_ADVICE,
              str(getattr(m, "_SITUATION_RULE_MODULE_TABLE_ADVICE", None)))
        check("S5 下一步建議:判定是基準不綠 → 改之前那一句(逐字)", adv({"verdict": "abort"}) == _MCS_OLD_ABORT_ADVICE, adv({"verdict": "abort"}))
        check("S5 ★對照★ 判定是錯誤、說明不是「模組指令表:」開頭 → 照舊那一句(新分支只認這個開頭)",
              adv({"verdict": "error", "detail": "平台 'x' 不在 config"}) == _MCS_OLD_ABORT_ADVICE, adv({"verdict": "error", "detail": "平台 'x' 不在 config"}))
        params = list(inspect.signature(adv).parameters)
        check("S5 _situation_rule_kill_advice 只收一個參數", len(params) == 1, str(params))

        # 587 行:工具主程式原文裡三個名字都不在了
        src = Path(GRAPHCTL).read_text(encoding="utf-8")
        counts = {n: src.count(n) for n in ("_SITUATION_RULE_MODULE_GAP_HINT", "_SITUATION_RULE_MODULE_GAP_ADVICE", "_situation_rule_module_gap")}
        check("S5 主程式原文裡 _SITUATION_RULE_MODULE_GAP_HINT、_SITUATION_RULE_MODULE_GAP_ADVICE、_situation_rule_module_gap 出現次數都是 0",
              all(v == 0 for v in counts.values()), str(counts))
        check("S5 ★對照★ 讀到的確實是主程式(原文裡有 _situation_rule_kill_advice 的定義)", src.count("def _situation_rule_kill_advice(") == 1)
    finally:
        _ck_cleanup(root, fake, ctl)
        _ksp_sh.rmtree(cat.parent, ignore_errors=True)
    print("  ✓ t_situation_rule_module_cmd")


# ───────────── 選擇點與人裁依模組換指令 S6:沒寫表的專案不變 ─────────────
# 對照的字面值(_MCN_EXPECT_*)是 2026-12-16 在沒改過的程式上量的;之後不准為了讓測試過而改,真的要改(別的計劃改了輸出)要在實作紀錄寫原因。
_MCN_CFG = {"default_platform": "app",
            "platforms": {"app": {"profile": "kotlin-junit", "root": ".", "run_cmd": _CKM_CMD},
                          "lib": {"profile": "kotlin-junit", "root": ".", "run_cmd": _CKM_CMD}}}
_MCN_CLAUSES = ("- [S1] 當使用者給第 1 種輸入,系統 應 顯示第 1 種結果 [test:alphaCase]\n"
                "- [S2] 當使用者給第 2 種輸入,系統 應 顯示第 2 種結果 [test:bravoCase]\n"
                "- [S3] 當使用者給第 3 種輸入,系統 應 顯示第 3 種結果 [test:lib:kiloCase]\n"
                "- [S4] 當使用者給第 4 種輸入,系統 應 顯示第 4 種結果 [test:lib:limaCase]\n")
_MCN_BEH = {"alphaCase": {"kill": [1]}, "limaCase": {"base_red": True}, "deltaCase": {"kill": [3]}}
_MCN_NORM_KEYS = ("ts", "commit", "head_sha", "token", "run_id", "attempt_id", "catalog")


def _mcn_repo(beh=None, config=None, clauses=_MCN_CLAUSES, more=("kiloCase", "limaCase", "deltaCase"), n=3, gradle=None):
    """沒寫表的兩平台專案(app、lib 兩個 kotlin-junit 平台,平台根都是專案根,指令是 Gradle 單元測試任務、假 Gradle 放在 PATH 目錄):
    alphaCase、bravoCase 綁在 app(預設平台),kiloCase、limaCase 綁在 lib;deltaCase 在測試檔裡但沒綁條款(留給人裁)。
    Vm.kt 改 n 行,每行一個 === 的選擇點 → (專案根, PATH 目錄)。"""
    extra = {"app/src/test/java/x/MoreTest.kt": "package x\n\nimport org.junit.Test\n\nclass MoreTest {\n"
             + "".join(f"    @Test fun {t}() {{}}\n" for t in more) + "}\n"}
    root, fake = _ck_repo(n, _MCN_BEH if beh is None else beh, config=config or _MCN_CFG, clauses=clauses, extra=extra)
    (Path(fake) / "gradlew").write_text(f"#!{sys.executable}\n" + (gradle or _CKM_GRADLE), encoding="utf-8")
    (Path(fake) / "gradlew").chmod(0o755)
    # 專案根交出去之前先解掉符號連結(同 _mcx_repo、_mcn_cov_repo 的 .resolve()):這幾個專案之後當子程序的工作目錄與 --vault 傳進去,
    # 暫存資料夾本身是符號連結時(macOS 預設的 /var/folders、/tmp),人裁印的「git add -- <計劃相對路徑>」會是一串 ../,逐字比對假紅
    # (代碼審 選擇點與人裁依模組換指令 r1 測試丙席 cb1;主程式行為沒變,改之前的程式在這種路徑下印的也是那一串)
    return type(root)(_os_mod.path.realpath(str(root))), fake


def _mcn_text(s, roots=()):
    """輸出文字的正規化:專案根與暫存資料夾路徑、秒數、短提交編號換成固定字樣。"""
    for i, r in enumerate(roots):
        for x in dict.fromkeys((_os_mod.path.realpath(str(r)), str(r))):
            s = s.replace(x, f"<ROOT{i}>")
    s = _ckm_re.sub(r"(?:/private)?(?:/var/folders|/tmp|/var/tmp)[^\s'\"、)]*", "<TMP>", s)
    s = _ckm_re.sub(r"\d+(?:\.\d+)? ?秒", "N 秒", s)
    s = _ckm_re.sub(r"\b\d+(?:\.\d+)?s\b", "Ns", s)
    return s


def _mcn_norm(x, roots=()):
    """帳與結果列的正規化(計劃〈沒寫表的專案不變怎麼釘〉):ts、commit、head_sha、token、run_id、attempt_id、catalog 與名字以 secs 結尾的欄位
    換成固定字樣(欄位還在、值不比);字串裡的路徑與秒數照 _mcn_text。"""
    if isinstance(x, dict):
        return {k: (f"<{k}>" if k in _MCN_NORM_KEYS else "<secs>" if k.endswith("secs") else _mcn_norm(v, roots)) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_mcn_norm(v, roots) for v in x]
    return _mcn_text(x, roots) if isinstance(x, str) else x


def _mcn_jsonl(path):
    import json as _j
    p = Path(path)
    return [_j.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip().startswith("{")] if p.is_file() else []


_MCN_INV = "判等含邊界"
_MCN_NOTE = "Systems/判等"


def _mcn_recipe(test, plat, i):
    """一條配方:把 Vm.kt 第 i 個選擇點的 === 換成 !==,綁平台 plat 的測試 test。"""
    old = f"        val k{i} = a{i} === b{i}"
    return {"invariant": _MCN_INV, "test": test, "platform": plat, "file": _CHOICE_MAIN, "old": old, "new": old.replace("===", "!=="), "note": ""}


def _mcn_engine_repo():
    """引擎那幾組用的專案:_mcn_repo 加一篇登記了三條配方的筆記(app:alphaCase 改第 1 行 → 殺掉;lib:limaCase 改第 2 行 → 基準不綠;
    app:bravoCase 改第 2 行 → 存活),提交好(工作目錄乾淨)。"""
    root, fake = _mcn_repo()
    note = Path(root) / _KSP_V / (_MCN_NOTE + ".md")
    note.write_text(_kr_note([_mcn_recipe("alphaCase", "app", 1), _mcn_recipe("limaCase", "lib", 2), _mcn_recipe("bravoCase", "app", 2)],
                             inv_lines=[f"KEY:★INVARIANT★ {_MCN_INV} [test:alphaCase] [kill:recipes]"]), encoding="utf-8")
    _kr_commit(root, "recipes")
    return root, fake


def _mcn_cov_repo():
    """依覆蓋判存活那一組的專案:沒寫表、app 開覆蓋;第二個平台 ext 的平台根在另一個 git 專案(所以改到的檔不在 ext 所在的 repo 裡)。
    守衛測試:app:alphaCase(覆蓋資料裡沒有經過改到的行)與 ext:extCase → (專案根, PATH 目錄, ext 專案根)。"""
    ext = Path(tempfile.mkdtemp(prefix="gctl-mcn-ext-")).resolve()
    _kr_init_repo(ext)
    (ext / "src" / "test" / "java" / "x").mkdir(parents=True)
    (ext / "src" / "test" / "java" / "x" / "ExtTest.kt").write_text("package x\n\nimport org.junit.Test\n\nclass ExtTest {\n    @Test fun extCase() {}\n}\n",
                                                                     encoding="utf-8")
    _kr_commit(ext, "ext")
    cfg = {"default_platform": "app",
           "platforms": {"app": {"profile": "kotlin-junit", "root": ".", "run_cmd": _CKM_CMD, "coverage": True},
                         "ext": {"profile": "kotlin-junit", "root": "../" + ext.name, "run_cmd": _CKM_CMD}}}
    clauses = ("- [S1] 當使用者給第 1 種輸入,系統 應 顯示第 1 種結果 [test:alphaCase]\n"
               "- [S2] 當使用者給第 2 種輸入,系統 應 顯示第 2 種結果 [test:ext:extCase]\n")
    root, fake = _mcn_repo(beh={"__cov__": {"pass": {}}}, config=cfg, clauses=clauses, more=("kiloCase",), n=1, gradle=_CKC_GRADLE)
    return root, fake, ext


def _mcn_popen(root, fake, *args):
    return subprocess.Popen([sys.executable, GRAPHCTL, "--vault", str(Path(root) / _KSP_V), *args], cwd=root, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, env=_ck_env(fake, floor="5"), stdin=subprocess.DEVNULL)


def _mcn_lines(out):
    """choice-kill 標準輸出裡每行的判定那幾句(「  <檔>:<行>  <列>  <判定…>」)。"""
    return [ln for ln in out.splitlines() if _ckm_re.match(r"  \S+:\d+  \S+  ", ln)]


def _mcn_measure():
    """把 S6 要比的東西全部量一次 → (got 字典, 要清掉的資料夾清單)。每一段各自包起來:哪一段丟例外就在 got 記「<段>_exc」,其餘照量。
    A 選擇點(殺掉 1 行、存活 2 行)接人裁;A2 選擇點(守衛測試的基準全部不綠 → 跑不出結果);B 引擎(登記的配方走 --json、臨時配方走行程內);C 依覆蓋判存活。"""
    import contextlib
    import json as _j
    got, junk = {}, []
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-mcn-"))
    junk.append(tmp)

    def seg(name, fn):
        try:
            fn()
        except Exception as e:
            got[name + "_exc"] = f"{type(e).__name__}: {e}"[:400]

    ra = rb = rc_ = rn = None

    def mk():
        nonlocal ra, rb, rc_, rn
        ra = _mcn_repo()
        junk.extend(ra)
        rn = _mcn_repo(beh={t: {"base_red": True} for t in ("alphaCase", "bravoCase", "kiloCase", "limaCase")}, n=1)
        junk.extend(rn)
        rb = _mcn_engine_repo()
        junk.extend(rb)
        rc_ = _mcn_cov_repo()
        junk.extend(rc_)
    seg("mk", mk)
    if "mk_exc" in got:
        return got, junk
    gk = _mcn_popen(rb[0], rb[1], "guard", "kill", _MCN_NOTE, "--json")
    try:
        rs = _ckm_run_many([(ra[0], ra[1], [], None, "3", {}), (rn[0], rn[1], [], None, "3", {}), (rc_[0], rc_[1], ["--cov-audit", "0"], None, "3", {})])
    except Exception as e:
        got["ck_exc"] = f"{type(e).__name__}: {e}"[:400]
        rs = []
    try:
        gko, gke = gk.communicate(timeout=300)
    except Exception as e:
        got["gk_exc"] = f"{type(e).__name__}: {e}"[:400]
        gko = gke = ""
    gov_a = Path(ra[0]) / "docs" / ".governance-log.jsonl"
    n_a = len(_mcn_jsonl(gov_a))
    sr = _mcn_popen(ra[0], ra[1], "situation-rule", "--point", f"{_CHOICE_MAIN}:7", "--plan", "Projects/選擇_計劃", "--clause", _CK_POINT_CLAUSE,
                    "--test", "lib:deltaCase", "--consent", "好,照這條寫回", "--diff", "main..HEAD", "--gap", "spec-missing", "--parent", "none")

    def choice():
        for tag, r, root in (("ck", rs[0], ra[0]), ("red", rs[1], rn[0]), ("cov", rs[2], rc_[0])):
            roots = (root, rc_[2]) if tag == "cov" else (root,)
            got[tag + "_rc"] = r.returncode
            got[tag + "_out"] = _mcn_text(r.stdout, roots)
            got[tag + "_err"] = _mcn_text(r.stderr, roots)
            got[tag + "_lines"] = _mcn_lines(got[tag + "_out"])
            got[tag + "_gov"] = _mcn_norm(_mcn_jsonl(gov_a if tag == "ck" else Path(root) / "docs" / ".governance-log.jsonl")[:n_a if tag == "ck" else None], roots)
    seg("choice", choice)

    def gkjson():
        root = rb[0]
        got["gk_rc"] = gk.returncode
        lines = [ln for ln in gko.splitlines() if ln.strip()]
        got["gk_out_n"] = len(lines)
        got["gk_json"] = _mcn_norm(_j.loads(lines[-1]) if lines else None, (root,))
        got["gk_err"] = _mcn_text(gke, (root,))
        got["gk_kl"] = _mcn_norm(_mcn_jsonl(Path(root) / "docs" / ".kill-log.jsonl"), (root,))
    seg("gkjson", gkjson)

    def engine():
        """臨時配方三條、平台交錯(app、lib、app):交回呼叫端的結果列、逐條交出的列、開樹與收樹的先後。先把帳本提交(工作目錄乾淨,不碰未提交警告)。"""
        root, fake = rb
        _kr_commit(root, "ledger")
        log, ev, live, rows, out = tmp / "tree.log", [], [0, 0], [], {}
        orig = m._isolated_worktree

        @contextlib.contextmanager
        def spy(*a, **kw):
            n0 = len(_ck_log(log))
            live[0] += 1
            live[1] = max(live[1], live[0])
            ev.append(["open"])
            try:
                with orig(*a, **kw) as iw:
                    yield iw
            finally:
                live[0] -= 1
                ev.append(["close", sorted({n for x in _ck_log(log)[n0:] for n in x[0].split(",") if n})])
        m._isolated_worktree = spy
        try:
            rc, o, e = _ckm_inproc(root, fake, lambda mm: mm.cmd_guard_kill(
                mm.Env(Path(root) / _KSP_V), _MCN_NOTE, recipes_override=[_mcn_recipe("alphaCase", "app", 1), _mcn_recipe("kiloCase", "lib", 1),
                                                                         _mcn_recipe("bravoCase", "app", 2)],
                result_out=out, on_row=rows.append), log=log, LUMOS_KILL_TIMEOUT_FLOOR="5")
        finally:
            m._isolated_worktree = orig
        got["en_rc"], got["en_out"], got["en_err"] = rc, _mcn_text(o, (root,)), _mcn_text(e, (root,))
        got["en_rows"] = _mcn_norm(out.get("rows"), (root,))
        got["en_onrow"] = _mcn_norm(rows, (root,))
        got["en_tree"], got["en_peak"] = ev, live[1]
        got["en_kl"] = _mcn_norm(_mcn_jsonl(Path(root) / "docs" / ".kill-log.jsonl")[len(got.get("gk_kl") or []):], (root,))
    seg("engine", engine)

    def noread():
        """沒有表的平台分組時不建索引、不讀檔:建索引與查建置檔的兩支函式換成一叫就丟錯的替身,跑一條臨時配方要照常跑完。"""
        root, fake = rb
        _kr_commit(root, "ledger2")
        calls, out = [], {}
        saved = (m._platform_name_files, m._gradle_build_dirs_fs)

        def boom(*_a, **_kw):
            calls.append(1)
            raise AssertionError("沒有表的平台不該建測試檔索引")
        m._platform_name_files = m._gradle_build_dirs_fs = boom
        try:
            rc, _o, e = _ckm_inproc(root, fake, lambda mm: mm.cmd_guard_kill(
                mm.Env(Path(root) / _KSP_V), _MCN_NOTE, recipes_override=[_mcn_recipe("alphaCase", "app", 1)], result_out=out),
                LUMOS_KILL_TIMEOUT_FLOOR="5")
        finally:
            m._platform_name_files, m._gradle_build_dirs_fs = saved
        got["nr_rc"], got["nr_calls"], got["nr_verdicts"], got["nr_err"] = rc, len(calls), [r.get("verdict") for r in out.get("rows") or []], e[-300:]
    seg("noread", noread)

    def cache():
        """續跑快取檔名:照新簽名(第一個參數是組鍵)叫;沒有模組的組要算出跟改之前逐字相同的檔名。"""
        kp = m._KillPrep(0.0, set(), {}, None, cache="/c", blob_of={("app", "alphaCase"): "sig-1"})
        got["cache_name"] = _os_mod.path.basename(str(kp._cache_path(("app", None), "alphaCase")))
    seg("cache", cache)

    def rule():
        o, e = sr.communicate(timeout=300)
        root = ra[0]
        o = _mcn_text(o, (root,))
        got["sr_rc"], got["sr_err"] = sr.returncode, _mcn_text(e, (root,))
        got["sr_dirty"] = "有未提交變更" in o + e
        got["sr_out"] = "".join(ln for ln in o.splitlines(True) if "有未提交變更" not in ln)
        got["sr_gov"] = _mcn_norm(_mcn_jsonl(gov_a)[n_a:], (root,))
        got["sr_kl"] = _mcn_norm(_mcn_jsonl(Path(root) / "docs" / ".kill-log.jsonl"), (root,))
    seg("rule", rule)
    if sr.poll() is None:
        sr.kill()
        sr.communicate()
    return got, junk


# 對照的字面值:2026-12-16 在沒改過的程式上量三次(每次都是新建的專案),正規化後三次逐字相同。鍵 = _mcn_measure 交回的 got 的鍵。
# 2026-12-19 照 Projects/測試沒跑或跑壞時輸出講原因_計劃 範圍 4 刻意改了選擇點基準不綠那幾處(部分不綠多印一行原因、帳上多 base_red_why;
# 全部不綠而且不只一組時原因依組各講一段——這個例子 app、lib 是兩個平台,算兩組),其餘照舊。
# sr_out 已拿掉「有未提交變更」那一句(計劃寫明的唯一例外);cache_name 是用改之前的簽名 _cache_path("app", "alphaCase") 量的。
_MCN_EXPECT_CK_RC = 1
_MCN_EXPECT_CK_OUT = (
    ('choice-kill:3 個壞法 × 最多 4 支測試(基準每條測試指令只跑一次、最長 N 秒;壞法最長基準耗時的 5 倍、至少 N 秒;總時限 N 秒,到了就停在配方之間)\n'
     '  app/src/main/java/x/Vm.kt:5  C-7  殺掉 by alphaCase(Projects/選擇_計劃#S1)\n'
     '  app/src/main/java/x/Vm.kt:6  C-7  存活:跑了 3 支守的測試都沒抓到這個壞法(基準不綠沒跑:limaCase)\n'
     '    基準不綠的原因:lib:limaCase FAILED\n'
     '      為什麼行為不同:相等與不相等對調,判斷結果整個反過來\n'
     '      怎麼殺掉它:造一筆兩邊相等、一筆兩邊不相等的輸入,斷言兩筆的結果不同\n'
     '  app/src/main/java/x/Vm.kt:7  C-7  存活:跑了 3 支守的測試都沒抓到這個壞法(基準不綠沒跑:limaCase)\n'
     '    基準不綠的原因:lib:limaCase FAILED\n'
     '      為什麼行為不同:相等與不相等對調,判斷結果整個反過來\n'
     '      怎麼殺掉它:造一筆兩邊相等、一筆兩邊不相等的輸入,斷言兩筆的結果不同\n'
     '統計:改到的行 3、有壞法的行 3、這次跑 3 個(殺掉 1、存活 2、跑不出結果 0)、已有有效處置 0 行、耗時 N 秒\n'
     '下一步:提交治理帳(docs/.governance-log.jsonl;推送閘只讀被推送版本的帳)\n'
     '有存活:規格沒寫或正文寫了條款沒收(需求缺口)→ lumos situation-rule --point <檔>:<行> … [--parent S<n>];測試太弱 → 補測試後重跑;換了一樣、不是需求、壞法不適用 → lumos lint-waive choice:<檔>:<行> '
     '--note "<等價|不是需求|不適用>:<理由>"\n'
     '存活與分類(2 行;判讀:lumos choice-layer --template):\n'
     '    app/src/main/java/x/Vm.kt:6  C-7  未分類\n'
     '      怎麼殺掉它:造一筆兩邊相等、一筆兩邊不相等的輸入,斷言兩筆的結果不同\n'
     '      觀測:還沒觀測(choice-kill --only app/src/main/java/x/Vm.kt:6 補)\n'
     '    app/src/main/java/x/Vm.kt:7  C-7  未分類\n'
     '      怎麼殺掉它:造一筆兩邊相等、一筆兩邊不相等的輸入,斷言兩筆的結果不同\n'
     '      觀測:還沒觀測(choice-kill --only app/src/main/java/x/Vm.kt:7 補)\n')
)
_MCN_EXPECT_CK_ERR = '⚠ lib:這次不合併(合併道不足 2 支),照逐支跑\n'
_MCN_EXPECT_CK_LINES = ['  app/src/main/java/x/Vm.kt:5  C-7  殺掉 by alphaCase(Projects/選擇_計劃#S1)',
 '  app/src/main/java/x/Vm.kt:6  C-7  存活:跑了 3 支守的測試都沒抓到這個壞法(基準不綠沒跑:limaCase)',
 '  app/src/main/java/x/Vm.kt:7  C-7  存活:跑了 3 支守的測試都沒抓到這個壞法(基準不綠沒跑:limaCase)']
_MCN_EXPECT_CK_GOV = [{'ts': '<ts>',
  'commit': '<commit>',
  'gate': 'choice-kill',
  'kind': 'choice-kill',
  'hard': False,
  'nodes': [],
  'note': '選擇點 app/src/main/java/x/Vm.kt C-7 killed',
  'detail': '選擇點 app/src/main/java/x/Vm.kt C-7 killed',
  'head_sha': '<head_sha>',
  'file': 'app/src/main/java/x/Vm.kt',
  'fp': '5f5f22750aa5d265',
  'row': 'C-7',
  'new_sha': '9d58d4f5acf0f0d1',
  'verdict': 'killed',
  'killing_test': 'app:alphaCase',
  'clauses': ['Projects/選擇_計劃#S1'],
  'plans': ['Projects/選擇_計劃'],
  'tests_sha': '500f5c243f4fde39',
  'reason': '',
  'via': 'run',
  'attempt': 1,
  'run_id': '<run_id>',
  'catalog': '<catalog>',
  'token': '<token>',
  'judged': 'single',
  'merge_kind': {'app': 'fail', 'lib': 'none'},
  'single_runs': 1},
 {'ts': '<ts>',
  'commit': '<commit>',
  'gate': 'choice-kill',
  'kind': 'choice-kill',
  'hard': False,
  'nodes': [],
  'note': '選擇點 app/src/main/java/x/Vm.kt C-7 survived',
  'detail': '選擇點 app/src/main/java/x/Vm.kt C-7 survived',
  'head_sha': '<head_sha>',
  'file': 'app/src/main/java/x/Vm.kt',
  'fp': '513e5103cdab279d',
  'row': 'C-7',
  'new_sha': '8b7abf87c323b427',
  'verdict': 'survived',
  'killing_test': '',
  'clauses': [],
  'plans': ['Projects/選擇_計劃'],
  'tests_sha': '500f5c243f4fde39',
  'reason': '',
  'via': 'run',
  'attempt': 1,
  'run_id': '<run_id>',
  'catalog': '<catalog>',
  'token': '<token>',
  'aborted': ['limaCase'],
  'base_red_why': 'lib:limaCase FAILED',
  'judged': 'single',
  'merge_kind': {'app': 'pass', 'lib': 'none'},
  'single_runs': 1},
 {'ts': '<ts>',
  'commit': '<commit>',
  'gate': 'choice-kill',
  'kind': 'choice-kill',
  'hard': False,
  'nodes': [],
  'note': '選擇點 app/src/main/java/x/Vm.kt C-7 survived',
  'detail': '選擇點 app/src/main/java/x/Vm.kt C-7 survived',
  'head_sha': '<head_sha>',
  'file': 'app/src/main/java/x/Vm.kt',
  'fp': '4c299fe03aceaf1b',
  'row': 'C-7',
  'new_sha': '6919713cca459a6c',
  'verdict': 'survived',
  'killing_test': '',
  'clauses': [],
  'plans': ['Projects/選擇_計劃'],
  'tests_sha': '500f5c243f4fde39',
  'reason': '',
  'via': 'run',
  'attempt': 1,
  'run_id': '<run_id>',
  'catalog': '<catalog>',
  'token': '<token>',
  'aborted': ['limaCase'],
  'base_red_why': 'lib:limaCase FAILED',
  'judged': 'single',
  'merge_kind': {'app': 'pass', 'lib': 'none'},
  'single_runs': 1},
 {'ts': '<ts>',
  'commit': '<commit>',
  'gate': 'choice-kill',
  'kind': 'run',
  'hard': False,
  'nodes': [],
  'note': 'choice-kill 跑了 3 個壞法(殺掉 1、存活 2、跑不出結果 0)',
  'detail': 'choice-kill 跑了 3 個壞法(殺掉 1、存活 2、跑不出結果 0)',
  'head_sha': '<head_sha>',
  'run_id': '<run_id>',
  'changed': 3,
  'points': 3,
  'mutant_lines': 3,
  'ran': 3,
  'counts': {'killed': 1, 'survived': 2, 'no_result': 0},
  'secs': '<secs>',
  'ast_grep': '0.51.2',
  'tests': [['app', 'alphaCase', '7777d72be4aece805cd0d7bd367680db70c36d84'],
            ['app', 'bravoCase', '7777d72be4aece805cd0d7bd367680db70c36d84'],
            ['lib', 'kiloCase', '41932cf145e8344c50315eb6e9da0a9c182363e5'],
            ['lib', 'limaCase', '41932cf145e8344c50315eb6e9da0a9c182363e5']],
  'interrupted': False,
  'tests_sha': '500f5c243f4fde39',
  'token': '<token>',
  'merged': 0,
  'single': 3,
  'cov_judged': 0,
  'merge_tripped': False,
  'base_secs': '<secs>',
  'merge_unclean': {},
  'merge_off': {'lib': '合併道不足 2 支'},
  'merge_trips': {},
  'merge_reopen': {},
  'merge_init_off': {},
  'merge_isolated': {},
  'cov': 'off',
  'cov_secs': '<secs>',
  'cov_skipped': 0,
  'cov_selected': 0,
  'cov_full': 0,
  'compile': 'on',
  'compile_batches': 2,
  'invalid_n': 0,
  'exhausted_n': 0,
  'infect': 'off',
  'infect_secs': '<secs>'}]
_MCN_EXPECT_RED_RC = 2
_MCN_EXPECT_RED_OUT = (
    ('choice-kill:1 個壞法 × 最多 4 支測試(基準每條測試指令只跑一次、最長 N 秒;壞法最長基準耗時的 5 倍、至少 N 秒;總時限 N 秒,到了就停在配方之間)\n'
     '  app/src/main/java/x/Vm.kt:5  C-7  跑不出結果:基準不綠沒跑:app:alphaCase FAILED;lib:kiloCase FAILED(基準不綠沒跑:alphaCase、bravoCase、kiloCase、limaCase)\n'
     '統計:改到的行 1、有壞法的行 1、這次跑 1 個(殺掉 0、存活 0、跑不出結果 1)、已有有效處置 0 行、耗時 N 秒\n'
     '下一步:提交治理帳(docs/.governance-log.jsonl;推送閘只讀被推送版本的帳)\n')
)
_MCN_EXPECT_RED_ERR = '⚠ app:這次不合併(合併道不足 2 支),照逐支跑\n⚠ lib:這次不合併(合併道不足 2 支),照逐支跑\n'
_MCN_EXPECT_RED_LINES = ['  app/src/main/java/x/Vm.kt:5  C-7  跑不出結果:基準不綠沒跑:app:alphaCase FAILED;lib:kiloCase FAILED(基準不綠沒跑:alphaCase、bravoCase、kiloCase、limaCase)']
_MCN_EXPECT_RED_GOV = [{'ts': '<ts>',
  'commit': '<commit>',
  'gate': 'choice-kill',
  'kind': 'choice-kill',
  'hard': False,
  'nodes': [],
  'note': '選擇點 app/src/main/java/x/Vm.kt C-7 no_result',
  'detail': '選擇點 app/src/main/java/x/Vm.kt C-7 no_result',
  'head_sha': '<head_sha>',
  'file': 'app/src/main/java/x/Vm.kt',
  'fp': '0720d0569791fee2',
  'row': 'C-7',
  'new_sha': '9d58d4f5acf0f0d1',
  'verdict': 'no_result',
  'killing_test': '',
  'clauses': [],
  'plans': ['Projects/選擇_計劃'],
  'tests_sha': '500f5c243f4fde39',
  'reason': '基準不綠沒跑:app:alphaCase FAILED;lib:kiloCase FAILED',
  'via': 'run',
  'attempt': 1,
  'run_id': '<run_id>',
  'catalog': '<catalog>',
  'token': '<token>',
  'aborted': ['alphaCase', 'bravoCase', 'kiloCase', 'limaCase'],
  'judged': 'single',
  'merge_kind': {'app': 'none', 'lib': 'none'},
  'single_runs': 0},
 {'ts': '<ts>',
  'commit': '<commit>',
  'gate': 'choice-kill',
  'kind': 'run',
  'hard': False,
  'nodes': [],
  'note': 'choice-kill 跑了 1 個壞法(殺掉 0、存活 0、跑不出結果 1)',
  'detail': 'choice-kill 跑了 1 個壞法(殺掉 0、存活 0、跑不出結果 1)',
  'head_sha': '<head_sha>',
  'run_id': '<run_id>',
  'changed': 1,
  'points': 1,
  'mutant_lines': 1,
  'ran': 1,
  'counts': {'killed': 0, 'survived': 0, 'no_result': 1},
  'secs': '<secs>',
  'ast_grep': '0.51.2',
  'tests': [['app', 'alphaCase', '7777d72be4aece805cd0d7bd367680db70c36d84'],
            ['app', 'bravoCase', '7777d72be4aece805cd0d7bd367680db70c36d84'],
            ['lib', 'kiloCase', '41932cf145e8344c50315eb6e9da0a9c182363e5'],
            ['lib', 'limaCase', '41932cf145e8344c50315eb6e9da0a9c182363e5']],
  'interrupted': False,
  'tests_sha': '500f5c243f4fde39',
  'token': '<token>',
  'merged': 0,
  'single': 1,
  'cov_judged': 0,
  'merge_tripped': False,
  'base_secs': '<secs>',
  'merge_unclean': {},
  'merge_off': {'app': '合併道不足 2 支', 'lib': '合併道不足 2 支'},
  'merge_trips': {},
  'merge_reopen': {},
  'merge_init_off': {},
  'merge_isolated': {},
  'cov': 'off',
  'cov_secs': '<secs>',
  'cov_skipped': 0,
  'cov_selected': 0,
  'cov_full': 0,
  'compile': 'on',
  'compile_batches': 2,
  'invalid_n': 0,
  'exhausted_n': 0,
  'infect': 'off',
  'infect_secs': '<secs>'}]
_MCN_EXPECT_COV_RC = 1
_MCN_EXPECT_COV_OUT = (
    ('choice-kill:1 個壞法 × 最多 2 支測試(基準每條測試指令只跑一次、最長 N 秒;壞法最長基準耗時的 5 倍、至少 N 秒;總時限 N 秒,到了就停在配方之間)\n'
     '  app/src/main/java/x/Vm.kt:5  C-7  存活:沒有條款綁的測試經過這一行(依覆蓋判,沒跑壞法)\n'
     '      為什麼行為不同:相等與不相等對調,判斷結果整個反過來\n'
     '      怎麼殺掉它:造一筆兩邊相等、一筆兩邊不相等的輸入,斷言兩筆的結果不同\n'
     '統計:改到的行 1、有壞法的行 1、這次跑 1 個(殺掉 0、存活 1、跑不出結果 0)、已有有效處置 0 行、耗時 N 秒\n'
     '下一步:提交治理帳(docs/.governance-log.jsonl;推送閘只讀被推送版本的帳)\n'
     '有存活:規格沒寫或正文寫了條款沒收(需求缺口)→ lumos situation-rule --point <檔>:<行> … [--parent S<n>];測試太弱 → 補測試後重跑;換了一樣、不是需求、壞法不適用 → lumos lint-waive choice:<檔>:<行> '
     '--note "<等價|不是需求|不適用>:<理由>"\n'
     '存活與分類(1 行;判讀:lumos choice-layer --template):\n'
     '    app/src/main/java/x/Vm.kt:5  C-7  未分類\n'
     '      怎麼殺掉它:造一筆兩邊相等、一筆兩邊不相等的輸入,斷言兩筆的結果不同\n'
     '      觀測:還沒觀測(choice-kill --only app/src/main/java/x/Vm.kt:5 補)\n')
)
_MCN_EXPECT_COV_ERR = '⚠ 守的測試 ext:extCase 在測試路徑裡找不到所在檔,守的測試雜湊標成不明:上次存活的行這次一律重跑\n⚠ app:這次不合併(合併道不足 2 支),照逐支跑\n'
_MCN_EXPECT_COV_LINES = ['  app/src/main/java/x/Vm.kt:5  C-7  存活:沒有條款綁的測試經過這一行(依覆蓋判,沒跑壞法)']
_MCN_EXPECT_COV_GOV = [{'ts': '<ts>',
  'commit': '<commit>',
  'gate': 'choice-kill',
  'kind': 'reach',
  'hard': False,
  'nodes': [],
  'note': '選擇點覆蓋分類 app/src/main/java/x/Vm.kt C-7 none',
  'detail': '選擇點覆蓋分類 app/src/main/java/x/Vm.kt C-7 none',
  'head_sha': '<head_sha>',
  'file': 'app/src/main/java/x/Vm.kt',
  'fp': '0720d0569791fee2',
  'new_sha': '9d58d4f5acf0f0d1',
  'reach': 'none',
  'reach_clauses': [],
  'reach_n': 0,
  'reach_why': '',
  'cov_sha': '',
  'run_id': '<run_id>',
  'token': '<token>'},
 {'ts': '<ts>',
  'commit': '<commit>',
  'gate': 'choice-kill',
  'kind': 'choice-kill',
  'hard': False,
  'nodes': [],
  'note': '選擇點 app/src/main/java/x/Vm.kt C-7 survived',
  'detail': '選擇點 app/src/main/java/x/Vm.kt C-7 survived',
  'head_sha': '<head_sha>',
  'file': 'app/src/main/java/x/Vm.kt',
  'fp': '0720d0569791fee2',
  'row': 'C-7',
  'new_sha': '9d58d4f5acf0f0d1',
  'verdict': 'survived',
  'killing_test': '',
  'clauses': [],
  'plans': ['Projects/選擇_計劃'],
  'tests_sha': 'cov:2401ff1558fe85f4?',
  'reason': '',
  'via': 'cov',
  'attempt': 1,
  'run_id': '<run_id>',
  'catalog': '<catalog>',
  'token': '<token>',
  'judged': 'cov',
  'cov_sha': ''},
 {'ts': '<ts>',
  'commit': '<commit>',
  'gate': 'choice-kill',
  'kind': 'run',
  'hard': False,
  'nodes': [],
  'note': 'choice-kill 跑了 1 個壞法(殺掉 0、存活 1、跑不出結果 0)',
  'detail': 'choice-kill 跑了 1 個壞法(殺掉 0、存活 1、跑不出結果 0)',
  'head_sha': '<head_sha>',
  'run_id': '<run_id>',
  'changed': 1,
  'points': 1,
  'mutant_lines': 1,
  'ran': 1,
  'counts': {'killed': 0, 'survived': 1, 'no_result': 0},
  'secs': '<secs>',
  'ast_grep': '0.51.2',
  'tests': [['app', 'alphaCase', '7777d72be4aece805cd0d7bd367680db70c36d84'], ['ext', 'extCase', '?']],
  'interrupted': False,
  'tests_sha': '2401ff1558fe85f4?',
  'token': '<token>',
  'merged': 0,
  'single': 0,
  'cov_judged': 1,
  'merge_tripped': False,
  'base_secs': '<secs>',
  'merge_unclean': {},
  'merge_off': {'app': '合併道不足 2 支'},
  'merge_trips': {},
  'merge_reopen': {},
  'merge_init_off': {},
  'merge_isolated': {},
  'cov': 'on',
  'cov_secs': '<secs>',
  'cov_skipped': 1,
  'cov_selected': 0,
  'cov_full': 2,
  'cov_cached': 0,
  'compile': 'on',
  'compile_batches': 1,
  'invalid_n': 0,
  'exhausted_n': 0,
  'infect': 'off',
  'infect_secs': '<secs>'}]
_MCN_EXPECT_GK_RC = 1
_MCN_EXPECT_GK_OUT_N = 1
_MCN_EXPECT_GK_JSON = {'results': [{'invariant': '判等含邊界',
              'test': 'alphaCase',
              'platform': 'app',
              'file': 'app/src/main/java/x/Vm.kt',
              'old': '        val k1 = a1 === b1',
              'new': '        val k1 = a1 !== b1',
              'note': '',
              'verdict': 'killed',
              'attr_excerpt': 'alphaCase FAILED',
              'head_sha': '<head_sha>',
              'recipe_id': 'a5f588d413593181036849f05c5bd3e17446e393feb5c48d84c7c57a87c371e4',
              'covers': [],
              'weak': False},
             {'invariant': '判等含邊界',
              'test': 'bravoCase',
              'platform': 'app',
              'file': 'app/src/main/java/x/Vm.kt',
              'old': '        val k2 = a2 === b2',
              'new': '        val k2 = a2 !== b2',
              'note': '',
              'verdict': 'survived',
              'tail': 'bravoCase PASSED\n',
              'head_sha': '<head_sha>',
              'recipe_id': '729101cdbe3aa5a9259cb2c3d9d63a17b9b215eb339b7cef36b245397f447b11',
              'covers': [],
              'weak': False},
             {'invariant': '判等含邊界',
              'test': 'limaCase',
              'platform': 'lib',
              'file': 'app/src/main/java/x/Vm.kt',
              'old': '        val k2 = a2 === b2',
              'new': '        val k2 = a2 !== b2',
              'note': '',
              'verdict': 'abort',
              'detail': 'baseline 非綠(rc=1)',
              'tail': 'limaCase FAILED\n',
              'fail_excerpt': 'limaCase FAILED',
              'head_sha': '<head_sha>',
              'recipe_id': '729101cdbe3aa5a9259cb2c3d9d63a17b9b215eb339b7cef36b245397f447b11',
              'covers': [],
              'weak': False}]}
_MCN_EXPECT_GK_ERR = '✗ 有配方 SURVIVED——綁定測試接不住宣告的壞法(稻草人證據),補強測試\n'
_MCN_EXPECT_GK_KL = [{'ts': '<ts>',
  'node': 'Systems/判等.md',
  'commit': '<commit>',
  'invariant': '判等含邊界',
  'test': 'alphaCase',
  'platform': 'app',
  'verdict': 'killed',
  'note': '',
  'flaky_risk': False,
  'tail': '',
  'covers': [],
  'recipe_id': 'a5f588d413593181036849f05c5bd3e17446e393feb5c48d84c7c57a87c371e4',
  'head_sha': '<head_sha>',
  'weak': False},
 {'ts': '<ts>',
  'node': 'Systems/判等.md',
  'commit': '<commit>',
  'invariant': '判等含邊界',
  'test': 'bravoCase',
  'platform': 'app',
  'verdict': 'survived',
  'note': '',
  'flaky_risk': False,
  'tail': 'bravoCase PASSED\n',
  'covers': [],
  'recipe_id': '729101cdbe3aa5a9259cb2c3d9d63a17b9b215eb339b7cef36b245397f447b11',
  'head_sha': '<head_sha>',
  'weak': False},
 {'ts': '<ts>',
  'node': 'Systems/判等.md',
  'commit': '<commit>',
  'invariant': '判等含邊界',
  'test': 'limaCase',
  'platform': 'lib',
  'verdict': 'abort',
  'note': '',
  'flaky_risk': False,
  'tail': 'limaCase FAILED\n',
  'covers': [],
  'recipe_id': '729101cdbe3aa5a9259cb2c3d9d63a17b9b215eb339b7cef36b245397f447b11',
  'head_sha': '<head_sha>',
  'weak': False,
  'fail_excerpt': 'limaCase FAILED'}]
_MCN_EXPECT_EN_RC = 1
_MCN_EXPECT_EN_OUT = '✓ killed    id=a5f588d41359 判等含邊界 [alphaCase] \n✗ survived  id=729101cdbe3a 判等含邊界 [bravoCase] \n✗ survived  id=a5f588d41359 判等含邊界 [kiloCase] \n'
_MCN_EXPECT_EN_ERR = '✗ 有配方 SURVIVED——綁定測試接不住宣告的壞法(稻草人證據),補強測試\n'
_MCN_EXPECT_EN_ROWS = [{'recipe_id': 'a5f588d413593181036849f05c5bd3e17446e393feb5c48d84c7c57a87c371e4',
  'short': 'a5f588d41359',
  'verdict': 'killed',
  'weak': False,
  'detail': '',
  'weak_why': [],
  'log_recipe_id': 'a5f588d413593181036849f05c5bd3e17446e393feb5c48d84c7c57a87c371e4',
  'fail_excerpt': '',
  'compile_error': False},
 {'recipe_id': '729101cdbe3aa5a9259cb2c3d9d63a17b9b215eb339b7cef36b245397f447b11',
  'short': '729101cdbe3a',
  'verdict': 'survived',
  'weak': False,
  'detail': '',
  'weak_why': [],
  'log_recipe_id': '729101cdbe3aa5a9259cb2c3d9d63a17b9b215eb339b7cef36b245397f447b11',
  'fail_excerpt': '',
  'compile_error': False},
 {'recipe_id': 'a5f588d413593181036849f05c5bd3e17446e393feb5c48d84c7c57a87c371e4',
  'short': 'a5f588d41359',
  'verdict': 'survived',
  'weak': False,
  'detail': '',
  'weak_why': [],
  'log_recipe_id': 'a5f588d413593181036849f05c5bd3e17446e393feb5c48d84c7c57a87c371e4',
  'fail_excerpt': '',
  'compile_error': False}]
_MCN_EXPECT_EN_ONROW = [{'recipe_id': 'a5f588d413593181036849f05c5bd3e17446e393feb5c48d84c7c57a87c371e4',
  'group': None,
  'invariant': '判等含邊界',
  'test': 'alphaCase',
  'platform': 'app',
  'verdict': 'killed',
  'weak': False,
  'weak_why': [],
  'detail': '',
  'compile_error': False,
  'fail_excerpt': '',
  'ran_solo': True},
 {'recipe_id': '729101cdbe3aa5a9259cb2c3d9d63a17b9b215eb339b7cef36b245397f447b11',
  'group': None,
  'invariant': '判等含邊界',
  'test': 'bravoCase',
  'platform': 'app',
  'verdict': 'survived',
  'weak': False,
  'weak_why': [],
  'detail': '',
  'compile_error': False,
  'fail_excerpt': '',
  'ran_solo': True},
 {'recipe_id': 'a5f588d413593181036849f05c5bd3e17446e393feb5c48d84c7c57a87c371e4',
  'group': None,
  'invariant': '判等含邊界',
  'test': 'kiloCase',
  'platform': 'lib',
  'verdict': 'survived',
  'weak': False,
  'weak_why': [],
  'detail': '',
  'compile_error': False,
  'fail_excerpt': '',
  'ran_solo': True}]
_MCN_EXPECT_EN_TREE = [['open'], ['close', ['alphaCase', 'bravoCase']], ['open'], ['close', ['kiloCase']]]
_MCN_EXPECT_EN_PEAK = 1
_MCN_EXPECT_EN_KL = [{'ts': '<ts>',
  'node': 'Systems/判等.md',
  'commit': '<commit>',
  'invariant': '判等含邊界',
  'test': 'alphaCase',
  'platform': 'app',
  'verdict': 'killed',
  'note': '',
  'flaky_risk': False,
  'tail': '',
  'covers': [],
  'recipe_id': 'a5f588d413593181036849f05c5bd3e17446e393feb5c48d84c7c57a87c371e4',
  'head_sha': '<head_sha>',
  'weak': False,
  'source': 'situation-rule'},
 {'ts': '<ts>',
  'node': 'Systems/判等.md',
  'commit': '<commit>',
  'invariant': '判等含邊界',
  'test': 'bravoCase',
  'platform': 'app',
  'verdict': 'survived',
  'note': '',
  'flaky_risk': False,
  'tail': 'bravoCase PASSED\n',
  'covers': [],
  'recipe_id': '729101cdbe3aa5a9259cb2c3d9d63a17b9b215eb339b7cef36b245397f447b11',
  'head_sha': '<head_sha>',
  'weak': False,
  'source': 'situation-rule'},
 {'ts': '<ts>',
  'node': 'Systems/判等.md',
  'commit': '<commit>',
  'invariant': '判等含邊界',
  'test': 'kiloCase',
  'platform': 'lib',
  'verdict': 'survived',
  'note': '',
  'flaky_risk': False,
  'tail': 'kiloCase PASSED\n',
  'covers': [],
  'recipe_id': 'a5f588d413593181036849f05c5bd3e17446e393feb5c48d84c7c57a87c371e4',
  'head_sha': '<head_sha>',
  'weak': False,
  'source': 'situation-rule'}]
_MCN_EXPECT_NR_RC = 0
_MCN_EXPECT_NR_CALLS = 0
_MCN_EXPECT_NR_VERDICTS = ['killed']
_MCN_EXPECT_CACHE_NAME = 'cbe612370b23a1c731c6d88a.exec'
_MCN_EXPECT_SR_RC = 0
_MCN_EXPECT_SR_ERR = ''
_MCN_EXPECT_SR_DIRTY = False
_MCN_EXPECT_SR_OUT = (
    ('殺傷力驗證開跑:隔離工作樹裡基準跑一次、套壞法再跑一次(基準每次最長 N 秒,壞法最長基準耗時的 5 倍、至少 N 秒);Android 專案的 Gradle 可能十幾分鐘,超過對話裡跑指令的上限,建議放背景跑\n'
     '✓ killed    id=735695190e0a S5 [lib:deltaCase] \n'
     '✓ 全部 killed(1 配方)——綁定測試咬得住\n'
     '人裁要寫回計劃的內容(選擇點):\n'
     '  選擇點 app/src/main/java/x/Vm.kt:7(C-7 ROR)\n'
     '  壞法   val k3 = a3 === b3 → val k3 = a3 !== b3\n'
     '  計劃   Projects/選擇_計劃(〈驗收條款〉節最後一條之後;編號寫入時在鎖內重算,現在看是 S5)\n'
     '  需求缺口 規格沒寫(人裁定)\n'
     '  條款   當使用者連續輸入,搜尋結果 應 只顯示最後一次查詢的結果\n'
     '  測試   lib:deltaCase\n'
     '  殺傷力 killed(沒有弱證據:套上這個壞法,綁的測試紅了)\n'
     '✓ 已寫回 Projects/選擇_計劃 的 S5(AI 依對話核可代跑),治理帳記了一筆 situation-rule(帶 point)與一筆 choice-kill killed(via situation-rule)\n'
     '接下來:\n'
     "  1. 提交計劃與治理帳:git add -- 'docs/t-knowledge/Projects/選擇_計劃.md' docs/.governance-log.jsonl(推送前那一道只讀被推送版本的帳)\n"
     '  2. lumos choice-points 看這一行現在是「殺掉 by C-7」;其他存活的行照樣處置\n'
     '  3. 計劃不是簿記檔:提交後作者表態與已過的代碼審留痕都失效——choice-kill 與處置放在代碼審通過之前做\n'
     "  4. 計劃的規格閘留痕要重跑(條款雜湊變了):lumos spec-gate '選擇_計劃'\n"
     '  5. 計劃是風險高而且有預期值表時,新條款要補一列並重簽(lumos spec-gate 會講)\n')
)
_MCN_EXPECT_SR_GOV = [{'ts': '<ts>',
  'commit': '<commit>',
  'gate': 'situation-rule',
  'kind': 'situation-rule',
  'hard': False,
  'nodes': ['Projects/選擇_計劃.md'],
  'note': '人裁寫回 Projects/選擇_計劃.md S5(選擇點 app/src/main/java/x/Vm.kt:7)',
  'detail': '人裁寫回 Projects/選擇_計劃.md S5(選擇點 app/src/main/java/x/Vm.kt:7)',
  'head_sha': '<head_sha>',
  'point': 'app/src/main/java/x/Vm.kt:7',
  'file': 'app/src/main/java/x/Vm.kt',
  'fp': '4c299fe03aceaf1b',
  'new_sha': '6919713cca459a6c',
  'plan': 'Projects/選擇_計劃.md',
  'clause_id': 'S5',
  'clause_text': '當使用者連續輸入,搜尋結果 應 只顯示最後一次查詢的結果',
  'clause_sha': '8e4d08c33baac1a97928001d498d630b06aad52e1f0c5ba96ff769b24115f7f6',
  'test_name': 'lib:deltaCase',
  'origin': 'ai',
  'consent': '好,照這條寫回',
  'kill_verdict': 'killed',
  'recipe_id': '735695190e0a615c591637d5bff90167ef6a69d7a96d1fc3661921387c7953bd',
  'imports': [],
  'parent_via': 'none-flag',
  'parent_cands': 'none',
  'gap': 'spec-missing',
  'gap_via': 'flag',
  'gap_layer': None},
 {'ts': '<ts>',
  'commit': '<commit>',
  'gate': 'choice-kill',
  'kind': 'choice-kill',
  'hard': False,
  'nodes': [],
  'note': '選擇點 app/src/main/java/x/Vm.kt C-7 killed',
  'detail': '選擇點 app/src/main/java/x/Vm.kt C-7 killed',
  'head_sha': '<head_sha>',
  'file': 'app/src/main/java/x/Vm.kt',
  'fp': '4c299fe03aceaf1b',
  'row': 'C-7',
  'new_sha': '6919713cca459a6c',
  'verdict': 'killed',
  'killing_test': 'lib:deltaCase',
  'clauses': ['Projects/選擇_計劃#S5'],
  'plans': ['Projects/選擇_計劃'],
  'tests_sha': '',
  'reason': '',
  'via': 'situation-rule',
  'attempt': 2,
  'run_id': '<run_id>',
  'catalog': '<catalog>',
  'token': '<token>'}]
_MCN_EXPECT_SR_KL = [{'ts': '<ts>',
  'node': 'Projects/選擇_計劃.md',
  'commit': '<commit>',
  'invariant': 'S5',
  'test': 'lib:deltaCase',
  'platform': 'lib',
  'verdict': 'killed',
  'note': '人裁(lumos situation-rule)',
  'flaky_risk': False,
  'tail': '',
  'covers': [],
  'recipe_id': '735695190e0a615c591637d5bff90167ef6a69d7a96d1fc3661921387c7953bd',
  'head_sha': '<head_sha>',
  'weak': False,
  'source': 'situation-rule'}]


def _mcn_diff(got, exp):
    """兩個值第一個不同的地方(給斷言的細節用,不影響判定)。"""
    if isinstance(got, str) and isinstance(exp, str):
        i = next((k for k, (a, b) in enumerate(zip(got, exp)) if a != b), min(len(got), len(exp)))
        return f"第 {i} 字起 實際 {got[max(0, i - 40):i + 80]!r} 預期 {exp[max(0, i - 40):i + 80]!r}"
    if isinstance(got, list) and isinstance(exp, list):
        if len(got) != len(exp):
            return f"筆數 實際 {len(got)} 預期 {len(exp)}:{str(got)[:300]}"
        return next((f"第 {k} 筆 " + _mcn_diff(a, b) for k, (a, b) in enumerate(zip(got, exp)) if a != b), "")
    if isinstance(got, dict) and isinstance(exp, dict):
        ks = [k for k in dict.fromkeys([*exp, *got]) if got.get(k, _MC_NONE) != exp.get(k, _MC_NONE)]
        return f"不同的鍵 {ks}:" + ";".join(f"{k} 實際 {got.get(k, '(沒有)')!r} 預期 {exp.get(k, '(沒有)')!r}" for k in ks[:4])[:500]
    return f"實際 {got!r} 預期 {exp!r}"[:500]


# (got 的鍵, 斷言說明);對照值是同名的 _MCN_EXPECT_<鍵大寫>
_MCN_ROWS = (
    ("ck_rc", "選擇點(一行殺掉、兩行存活):回傳碼"),
    ("ck_lines", "選擇點:每行的判定(殺掉 by app 的測試、存活兩行都帶 lib 那支基準不綠沒跑)"),
    ("ck_out", "選擇點:標準輸出逐字"),
    ("ck_err", "選擇點:標準錯誤逐字"),
    ("ck_gov", "選擇點:治理帳每一筆的鍵與值(平台欄與以平台名為鍵的物件照舊是平台名字串,沒有多的欄位)"),
    ("red_rc", "選擇點(守衛測試基準全部不綠的那一行):回傳碼"),
    ("red_lines", "選擇點:基準不綠的那一行判跑不出結果"),
    ("red_out", "選擇點(基準不綠):標準輸出逐字"),
    ("red_err", "選擇點(基準不綠):標準錯誤逐字"),
    ("red_gov", "選擇點(基準不綠):治理帳每一筆的鍵與值"),
    ("sr_rc", "人裁(選擇點寫過治理帳後接著跑):回傳碼"),
    ("sr_out", "人裁:標準輸出逐字(唯一的例外「有未提交變更」那一句已從兩邊拿掉)"),
    ("sr_err", "人裁:標準錯誤逐字"),
    ("sr_gov", "人裁:治理帳新增的兩筆(situation-rule 與 choice-kill via situation-rule)的鍵與值"),
    ("sr_kl", "人裁:殺傷力帳本那一列"),
    ("gk_rc", "引擎 --json(登記的配方:殺掉、基準不綠、存活各一條):回傳碼"),
    ("gk_out_n", "引擎 --json:標準輸出只有一行"),
    ("gk_json", "引擎 --json:輸出的每一列的鍵與值、列的順序"),
    ("gk_err", "引擎 --json:標準錯誤逐字"),
    ("gk_kl", "引擎 --json:殺傷力帳本每一列"),
    ("en_rc", "引擎(臨時配方三條、平台交錯 app、lib、app):回傳碼"),
    ("en_out", "引擎(臨時配方):標準輸出逐字"),
    ("en_err", "引擎(臨時配方):標準錯誤逐字"),
    ("en_rows", "引擎(臨時配方):交回呼叫端的結果列 result_out[\"rows\"]"),
    ("en_onrow", "引擎(臨時配方):逐條交出的列(on_row)的鍵與值、先後"),
    ("en_kl", "引擎(臨時配方):殺傷力帳本每一列"),
)


def t_choice_kill_no_table_same():
    """[選擇點與人裁依模組換指令 S6] 設定沒有 module_cmds 時,choice-kill、situation-rule、guard kill 的判定、終端輸出、治理帳每一筆的鍵與值、
    殺傷力帳本的列、--json 輸出、交回呼叫端的結果列、續跑快取檔名、開樹與收樹的次數與先後跟改之前相同;沒有表的平台分組時不讀任何檔。
    判準來源:計劃〈沒寫表的專案不變怎麼釘〉逐點;對照值(_MCN_EXPECT_*)是動程式之前在沒改過的程式上量到、正規化後寫死的字面值
    (正規化:ts、commit、head_sha、token、run_id、attempt_id、catalog、名字以 secs 結尾的欄位換成固定字樣;輸出裡的秒數、專案根與暫存資料夾路徑換掉)。
    唯一的例外:選擇點寫過治理帳後接著跑人裁,引擎不再印「有未提交變更」——對照值拿掉那一句,另一條斷言釘「人裁的輸出不出現它」。
    簽名會變的地方照新簽名叫(_KillPrep._cache_path 第一個參數給組鍵),期望值是舊程式量到的。
    應抓到的錯:平台欄或以平台名為鍵的物件被寫成兩格的鍵、沒寫表的專案多出模組欄位、輸出字樣變了、組的順序變了、無模組組的續跑快取檔名變了(舊快取全失效)、
    沒有表也去掃測試檔、一個平台開了兩棵樹或兩棵同時開著、依覆蓋判存活被新加的拒絕擋掉。"""
    got, junk = {}, []
    try:
        got, junk = _mcn_measure()
    except Exception as e:
        got["measure_exc"] = f"{type(e).__name__}: {e}"[:400]
    finally:
        _ck_cleanup(*junk)
    excs = {k: v for k, v in got.items() if k.endswith("_exc")}
    g = globals()
    for key, what in _MCN_ROWS:
        exp = g["_MCN_EXPECT_" + key.upper()]
        check(f"S6 {what}跟改之前相同", key in got and got[key] == exp, _mcn_diff(got.get(key), exp) + f" {excs or ''}")
    check("S6 ★唯一的例外★ 選擇點寫過治理帳(只有簿記檔沒提交)後接著跑人裁:輸出不出現「有未提交變更」", got.get("sr_dirty") is _MCN_EXPECT_SR_DIRTY,
          f"sr_dirty={got.get('sr_dirty')} {excs or ''}")
    check("S6 續跑快取檔名:沒有模組的組(組鍵第二格是無)算出的檔名跟改之前用平台名算的逐字相同", got.get("cache_name") == _MCN_EXPECT_CACHE_NAME,
          f"實際 {got.get('cache_name')!r} 預期 {_MCN_EXPECT_CACHE_NAME!r} {excs or ''}")
    check("S6 不讀檔:建測試檔索引與查建置檔的函式換成一叫就丟錯的替身,沒有表的平台跑一條臨時配方照常跑完(殺掉、rc 0、替身一次都沒被叫)",
          (got.get("nr_rc"), got.get("nr_calls"), got.get("nr_verdicts")) == (_MCN_EXPECT_NR_RC, _MCN_EXPECT_NR_CALLS, _MCN_EXPECT_NR_VERDICTS),
          f"rc={got.get('nr_rc')} 叫了 {got.get('nr_calls')} 次 {got.get('nr_verdicts')} {got.get('nr_err')} {excs or ''}")
    check("S6 開樹與收樹:臨時配方 app、lib、app → 每個平台各開一棵(app 的兩條在同一棵),前一棵收掉才開下一棵",
          got.get("en_tree") == _MCN_EXPECT_EN_TREE, f"{got.get('en_tree')} {excs or ''}")
    check("S6 開樹與收樹:任何時刻開著的不超過一棵", got.get("en_peak") == _MCN_EXPECT_EN_PEAK, f"同時最多 {got.get('en_peak')} 棵 {excs or ''}")
    cov = [e for e in got.get("cov_gov") or [] if e.get("kind") == "choice-kill"]
    check("S6 依覆蓋判存活的捷徑:一支守衛測試的檔不在平台的 repo、其餘沒有測試經過 → 照舊恰一筆存活、via 與 judged 都是 cov",
          [(e.get("verdict"), e.get("via"), e.get("judged")) for e in cov] == [("survived", "cov", "cov")], f"{cov} {excs or ''}")
    check("S6 依覆蓋判存活那一次:回傳碼、每行判定、標準輸出、標準錯誤、治理帳每一筆跟改之前相同",
          all(k in got and got[k] == g["_MCN_EXPECT_" + k.upper()] for k in ("cov_rc", "cov_lines", "cov_out", "cov_err", "cov_gov")),
          "; ".join(f"{k}: " + _mcn_diff(got.get(k), g["_MCN_EXPECT_" + k.upper()]) for k in ("cov_rc", "cov_lines", "cov_out", "cov_err", "cov_gov")
                    if got.get(k) != g["_MCN_EXPECT_" + k.upper()])[:800] + f" {excs or ''}")
    print("  ✓ t_choice_kill_no_table_same")
