# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_135_guard_kill:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ───────────── 選擇點與人裁依模組換指令(Projects/選擇點與人裁依模組換指令_計劃):「例設定」的選擇點端到端固定件(_mcx_)─────────────
# 計劃〈預期值表〉開頭的「例設定」:平台 android(kotlin-junit、平台根是專案根)、run_cmd 指 :app:testDebugUnitTest、表三列(core/money 是單純的 test 任務)、
# 五個模組、十支測試(zeroIsRejected 在 core/money 與 feature/checkout/impl 各一份)、假 gradlew、另一個平台 android2。
#
# ★先讀這一段:「這一行被哪幾支測試守著」在程式裡不是逐行的★
# 選擇點的守衛測試是「這次改動碰到的進行中計劃,條款綁的全部測試」(_choice_guard),同一次執行裡每一行(同語言)都由同一份守衛測試守
# (_choice_test_order 只排順序、不篩)。所以 _mcx_repo 的守衛測試是 lines 各項 tests 的聯集(或 tests= 明給);
# 要做出「甲行只被 A 守、乙行只被 B 守」只能分成兩個 repo 各跑一次。預期值表裡一次執行有兩種守法的列(例:六行被 checkout 兩支守、
# 兩行被 cart 兩支守)照程式做出來是「八行都被四支守」。
#
# 怎麼用(三種跑法都吃同一個 repo):
#   root, fake, info = _mcx_repo([_mcx_line(_MCX_M, tests=("moneyOnly",), kill=("moneyOnly",))])
#   子程序:  r = _mcx_run(root, fake, info)                      # 等於 _ck_run(root, fake, runlog=info.log);多個同時跑用
#                                                              # _ckm_run_many([(root, fake, args, info.log, "3", {環境})…])
#   行程內:  rc, out, err = _ckm_inproc(root, fake, lambda m: m.cmd_choice_kill(m.Env(info.kg), diff="main..HEAD"), log=info.log)
#   直叫引擎:rc, out, err = _mcx_gk(root, fake, info, [_mcx_recipe(info, 1, "moneyOnly")], result_out=box, on_row=rows.append)
#   讀結果:  _mcx_calls(info.log)(假 gradlew 的呼叫)、_ck_gov(root, kind="choice-kill")(判定事件)、_ck_gov(root, kind="run")(run 事件)
#   收尾:    _mcx_cleanup(root, fake, info)
# 感染觀測預設關(_ck_env 帶 LUMOS_SKIP_CHOICE_INFECT=1),要開就傳 LUMOS_SKIP_CHOICE_INFECT=""。
_MCX_PLAT = "android"
_MCX_PLAT2 = "android2"
_MCX_APP_CMD = "gradlew :app:testDebugUnitTest --tests '*{method}'"
_MCX_TABLE = {"core/money": "gradlew :core:money:test --tests '*{method}'",
              "feature/checkout/impl": "gradlew :feature:checkout:impl:testDebugUnitTest --tests '*{method}'",
              "feature/cart": "gradlew :feature:cart:testDebugUnitTest --tests '*{method}'"}
_MCX_APP, _MCX_M, _MCX_C, _MCX_CART, _MCX_EXTRA = "app", "core/money", "feature/checkout/impl", "feature/cart", "lib/extra"
_MCX_MODS = (_MCX_APP, _MCX_M, _MCX_C, _MCX_CART, _MCX_EXTRA)
_MCX_CLS = {_MCX_APP: "App", _MCX_M: "Money", _MCX_C: "Checkout", _MCX_CART: "Cart", _MCX_EXTRA: "Extra"}
_MCX_TESTS = {_MCX_APP: ("appOnly", "appTwo"), _MCX_M: ("moneyOnly", "moneyTwo", "zeroIsRejected"),
              _MCX_C: ("checkoutOnly", "checkoutTwo", "zeroIsRejected"), _MCX_CART: ("cartOnly", "cartTwo"), _MCX_EXTRA: ("extraOnly",)}
_MCX_PLAN = "Projects/選擇_計劃"
_MCX_N2 = 90                                   # android2 那個 repo 正式碼裡唯一一行的壞法編號(_mcx_recipe(info, _MCX_N2, "otherOnly"))
_MCX_TESTS2 = ("otherOnly", "otherTwo")        # android2 的測試(在另一個 repo 的 app 模組)
_MCX_FILE2 = "app/src/main/java/y/Other.kt"    # android2 那一行所在檔(相對那個 repo 的最上層)

# 假 gradlew。認得的呼叫:gradlew [-p <資料夾>] <:專案路徑:任務> [--tests '*<名>']… [--init-script <檔>]… [-P…]
# ・任務的模組資料夾 = 專案路徑各段接起來(`:feature:cart` → feature/cart;任意路徑都認),行為檔的 __dirs__ {專案路徑: 資料夾} 可覆寫
#   (Gradle 路徑與資料夾不一致的那一列,例 {":checkout": "feature/checkout/impl"});資料夾底下沒有 build.gradle.kts → 照 Gradle 回
#   「Project … not found」rc 1。
# ・測試在不在這個模組:掃 <模組資料夾>/src/test 底下 .kt 的 `fun <名>(`。帶了 --tests 而一支都不在 → 照 Gradle 印
#   「No tests found for given includes」rc 1(記錄檔多一筆 notests);部分在 → 只跑在的那幾支(真 Gradle 也不報錯)。
# ・壞法狀態:掃工作樹裡所有 */src/main/**/*.kt 找 `a<n> !== b<n>`(也認 == 與 !=);沒有就是 base,有就是最小檔序的那個編號。
# ・結果檔:<模組資料夾>/build/test-results/<任務名>/TEST-<套件.類別>.xml(每個測試類別一份;寫之前清掉舊的 TEST-*.xml)。
# ・覆蓋(帶 lumos-cov 初始化腳本的單支呼叫;任務是 test<變體>UnitTest 才寫):
#   <模組資料夾>/build/outputs/unit_test_code_coverage/<變體>UnitTest/test<變體>UnitTest.exec;分析任務 <專案路徑>:lumosCovAnalyze 讀清單回 JSON。
# ・記錄檔(環境變數 CK_RUNLOG;每筆一行、tab 分六欄):測試名逗號串、狀態(base 或壞法編號)、標籤、任務、工作目錄、附註。
#   標籤:start(每次測試呼叫開始)、end(結束)、notests、noproject、init(帶任何初始化腳本)、cov(帶覆蓋初始化腳本;在 start 之後)、
#   compile(compile* 任務;附註是樹上套著的壞法「編號:運算子」逗號串)、analyze(分析任務)、infect(樹上套了觀測式而且 __infect_log__ 為真;附註是「觀測編號:壞法編號」)。
# ・行為檔 tests/beh.json(跟著提交進 repo,隔離工作樹裡讀得到;鍵沿用 _CKM_GRADLE、_CKC_GRADLE 的):
#   <測試名>: {"kill": [壞法編號…], "hang": […], "compile": […], "weak": […](紅但輸出沒有測試名), "base_red": true}
#   __merge__ {狀態: 模式}、__merge_by__ {測試名逗號串: {狀態: 模式}}(合併呼叫的怪樣子;模式 hang、compile、noxml、zero、big、fail、rc1、misname)、
#   __mfail__ {狀態: [紅的測試名…]}、__mfail_by__ {測試名逗號串: {狀態: […]}}、__msleep__ {狀態: 秒}、
#   __mark__ {"names": 逗號串, "state": 狀態, "sleep": 秒, "infect": 只在套了觀測式那次, "task": 只在這個任務}(對到就寫 CK_MARK 指的檔再睡)、
#   __base_sleep__ 秒、__base_sleep_by__ {測試名: 秒}(單支基準)、__events__ {狀態: [[測試名, 事件字]…]}、__init_reject__、
#   __compile__ {"bad": [字樣…], "base_red", "stray", "batch_only": [編號…], "trunc", "mark", "sleep"}(compile* 任務;環境變數 CK_COMPILE 指的 JSON 優先)、
#   __cov__ {"pass": {測試名: [經過的壞法編號…]}, "nolines": [編號…], "noexec": [名…], "red": [名…], "zero": [名…], "robo": [名…], "mark": 名,
#            "mark_sleep", "analyze_fail", "drop_hits": [名…], "noclasses", "omit_keys", "cls"}、
#   __infect__ {測試名: {壞法編號字串: "R"|"D"}}、__infect_log__、__dirs__ {專案路徑: 資料夾}(本檔新增)。
_MCX_GRADLE = r'''import json, os, re, sys, time
args = sys.argv[1:]
names, tasks, inits, pdir, i = [], [], [], "", 0
while i < len(args):
    a = args[i]
    if a in ("--tests", "--init-script", "-p", "--project-dir") and i + 1 < len(args):
        if a == "--tests":
            names.append(args[i + 1].lstrip("*"))
        elif a == "--init-script":
            inits.append(args[i + 1])
        else:
            pdir = args[i + 1]
        i += 2
        continue
    if a.startswith("--tests="):
        names.append(a[len("--tests="):].lstrip("*"))
    elif not a.startswith("-"):
        tasks.append(a)
    i += 1
top = os.getcwd()
while not os.path.exists(os.path.join(top, "tests", "beh.json")):
    top = os.path.dirname(top)
beh = json.load(open(os.path.join(top, "tests", "beh.json"), encoding="utf-8"))
task = tasks[0] if tasks else ""
ppath, _sep, tname = task.rpartition(":")
folder = (beh.get("__dirs__") or {}).get(ppath or ":")
if folder is None:
    folder = ppath.strip(":").replace(":", "/")
moddir = os.path.normpath(os.path.join(os.getcwd(), pdir, folder))


def prod_files():
    out = []
    for d, subs, files in os.walk(top):
        subs[:] = sorted(s for s in subs if s not in (".git", "build", "docs", "tests", ".lumos", ".gradle"))
        if "/src/main/" in d.replace(os.sep, "/") + "/":
            out += [os.path.join(d, f) for f in sorted(files) if f.endswith(".kt")]
    return out


srcs = {p: open(p, encoding="utf-8").read() for p in prod_files()}
src = "\n".join(srcs.values())
muts = [int(x) for x in re.findall(r"a(\d+) (?:!==|==|!=) b\1", src)]
mut = muts[0] if muts else None
merged = len(names) > 1
state = "base" if mut is None else str(mut)
log = os.environ.get("CK_RUNLOG")


def note(tag, extra=""):
    if log:
        with open(log, "a", encoding="utf-8") as fh:
            fh.write("\t".join([",".join(names), state, tag, task, os.getcwd(), extra]) + "\n")


if not os.path.isfile(os.path.join(moddir, "build.gradle.kts")):
    note("noproject")
    print("FAILURE: Build failed with an exception.\n\n* What went wrong:\nProject '%s' not found in root project." % ppath.lstrip(":"))
    sys.exit(1)
@@JX@@
if tname.startswith("compile"):
    cc = beh.get("__compile__") or {}
    if os.environ.get("CK_COMPILE") and os.path.isfile(os.environ["CK_COMPILE"]):
        cc = json.load(open(os.environ["CK_COMPILE"], encoding="utf-8"))
    note("compile", ",".join(f"{k}:{o}" for k, o in re.findall(r"a(\d+) (\S+) b\1", src) if o != "==="))
    if muts and cc.get("mark") and os.environ.get("CK_MARK"):
        open(os.environ["CK_MARK"], "w").close()
        time.sleep(60)
    time.sleep(cc.get("sleep", 0))
    errs = []
    if cc.get("base_red") and srcs:
        errs.append(f"e: file://{sorted(srcs)[0]}:1:1 Unresolved reference: 環境壞了")
    for path, text in srcs.items():
        lines = text.split("\n")
        for no, line in enumerate(lines, 1):
            for pat in cc.get("bad", []):
                if pat in line:
                    errs.append(f"e: file://{path}:{no}:{line.index(pat) + 1} Unresolved reference: {pat}")
        if len(muts) >= 2:
            for k in cc.get("batch_only", []):
                no = next((j for j, ln in enumerate(lines, 1) if re.search(r"a%d (?:!==|==|!=) b%d" % (k, k), ln)), None)
                if no:
                    errs.append(f"e: file://{path}:{no}:9 Type mismatch: 只在合批時")
    if cc.get("stray") and muts:
        errs.append(f"e: file://{os.path.join(moddir, 'src/main/java/x/Stray.kt')}:1:1 Unresolved reference: 跟壞法無關")
    if cc.get("trunc") and errs:
        print(("w: 雜訊 " + "x" * 200 + "\n") * 1501, end="")
    for e in errs:
        print(e)
    if cc.get("trunc") and errs:
        print("e: file:///elsewhere/Noise.kt:1:1 雜訊\n" * 2100, end="")
        print(("w: 雜訊 " + "x" * 200 + "\n") * 1500, end="")
    sys.exit(1 if errs else 0)
if tname == "lumosCovAnalyze":
    cov = beh.get("__cov__") or {}
    note("analyze")
    mf = next((a.split("=", 1)[1] for a in args if a.startswith("-PlumosCovManifest=")), "")
    man = json.load(open(mf, encoding="utf-8"))
    if cov.get("analyze_fail"):
        print("FAILURE: analyze")
        sys.exit(1)

    def k_of(mm):
        try:
            ln = open(os.path.join(top, mm["file"]), encoding="utf-8").read().split("\n")[mm["first"] - 1]
        except (OSError, IndexError, KeyError):
            return None
        got = re.findall(r"a(\d+) \S+ b\1", ln)
        return int(got[0]) if got else None
    hits = {}
    for ti, path in man["execs"]:
        sid = _jx_sid(path)
        if sid in cov.get("drop_hits", []):
            continue
        ks = (cov.get("pass") or {}).get(sid, [])
        hits[str(ti)] = [mm["i"] for mm in man["mutants"] if k_of(mm) in ks]
    nol = [mm["i"] for mm in man["mutants"] if k_of(mm) in cov.get("nolines", [])]
    with open(man["out"], "w", encoding="utf-8") as fh:
        out = {"hits": hits, "nolines": nol, "noclasses": bool(cov.get("noclasses"))}
        json.dump({k: v for k, v in out.items() if k not in cov.get("omit_keys", [])}, fh)
    sys.exit(0)


def module_tests():
    found = {}
    for d, _subs, files in os.walk(os.path.join(moddir, "src", "test")):
        for f in sorted(files):
            if not f.endswith(".kt"):
                continue
            text = open(os.path.join(d, f), encoding="utf-8").read()
            pkg = (re.findall(r"(?m)^package ([\w.]+)", text) or [""])[0]
            cls = (re.findall(r"(?m)^(?:abstract |open )?class (\w+)", text) or ["T"])[0]
            for n in re.findall(r"\bfun (\w+)\(", text):
                found.setdefault(n, (pkg + "." if pkg else "") + cls)
    return found


note("start")
have = module_tests()
ran = [n for n in names if n in have]
cls0 = have[ran[0]] if ran else "x.T"


def done(rc):
    note("end")
    sys.exit(rc)


if names and not ran:
    note("notests")
    print("FAILURE: Build failed with an exception.\n\n* What went wrong:\nExecution failed for task '%s'.\n"
          "> No tests found for given includes: [%s](--tests filter)" % (task, ", ".join("*" + n for n in names)))
    done(1)
if any("lumos-cov" in os.path.basename(p) for p in inits):
    cov = beh.get("__cov__") or {}
    n0 = names[0] if names else ""
    note("cov")
    if os.environ.get("CK_MARK") and cov.get("mark") == n0:
        open(os.environ["CK_MARK"], "w").close()
        time.sleep(cov.get("mark_sleep", 60))
    if n0 in cov.get("red", []):
        print(n0 + " FAILED")
        done(1)
    _mv = re.fullmatch(r"test([A-Z]\w*)UnitTest", tname)
    if _mv and n0 not in cov.get("noexec", []):
        _var = _mv.group(1)[0].lower() + _mv.group(1)[1:]
        ed = os.path.join(moddir, "build", "outputs", "unit_test_code_coverage", _var + "UnitTest")
        os.makedirs(ed, exist_ok=True)
        _jx_write(os.path.join(ed, tname + ".exec"), n0, [(cov.get("cls", "x/Vm"), [False, n0 not in cov.get("zero", [])]), ("org/junit/Assert", [True])]
                  + [("org/robolectric/internal/SandboxTestRunner", [True])]
                  + ([("org/robolectric/android/internal/AndroidTestEnvironment", [True])] if n0 in cov.get("robo", []) else []))
_inf = re.findall(r'java\.io\.File\(("(?:[^"\\]|\\.)*")\)\.appendText\(s\) \}; __lumosW\("lumos\.infect\.R (i\d+)".*?val __lumosO = try \{ \((.*?)\) \} catch', src)
if _inf:
    _seen = set()
    for _lit, _iid, _old in _inf:
        _k = (re.findall(r"a(\d+)", _old) or ["?"])[0]
        _path = json.loads(_lit.replace("\\$", "$"))
        for _n in ran:
            _how = ((beh.get("__infect__") or {}).get(_n) or {}).get(_k)
            for _tag in (("R", "D") if _how == "D" else ("R",) if _how == "R" else ()):
                if (_tag, _iid) not in _seen:
                    _seen.add((_tag, _iid))
                    with open(_path, "a", encoding="utf-8") as _fh:
                        _fh.write(f"{_tag} {_iid}\n")
    if beh.get("__infect_log__"):
        note("infect", ",".join(f"{i}:{(re.findall(r'a(\d+)', o) or ['?'])[0]}" for _l, i, o in _inf))
if inits:
    note("init")
if merged and inits:
    for ev_name, ev in (beh.get("__events__") or {}).get(state, []):
        print(f"{have.get(ev_name, cls0)} > {ev_name} {ev}", flush=True)
    if beh.get("__init_reject__"):
        print("FAILURE: Build failed with an exception (init script)", flush=True)
        done(1)
if mut is None and len(names) == 1:
    time.sleep(beh.get("__base_sleep__", 0) + (beh.get("__base_sleep_by__") or {}).get(names[0], 0))
if merged:
    time.sleep((beh.get("__msleep__") or {}).get(state, 0))
mode = ((beh.get("__merge_by__") or {}).get(",".join(names)) or beh.get("__merge__") or {}).get(state) if merged else None
mark = beh.get("__mark__") or {}
if (os.environ.get("CK_MARK") and mark.get("names") == ",".join(names) and mark.get("state") == state and (not mark.get("infect") or _inf)
        and (not mark.get("task") or mark["task"] == task)):
    open(os.environ["CK_MARK"], "w").close()
    time.sleep(mark.get("sleep", 2))
rdir = os.path.join(moddir, "build", "test-results", tname)


def clear():
    os.makedirs(rdir, exist_ok=True)
    for f in os.listdir(rdir):
        if f.startswith("TEST-") and f.endswith(".xml"):
            os.unlink(os.path.join(rdir, f))


def write(cls, body):
    with open(os.path.join(rdir, "TEST-%s.xml" % cls), "w", encoding="utf-8") as fh:
        fh.write(body)


if mode == "hang" or (not merged and mut is not None and mut in beh.get(names[0], {}).get("hang", [])):
    time.sleep(60)
if mode == "compile" or (mut is not None and any(mut in beh.get(n, {}).get("compile", []) for n in ran)):
    print("e: file:///w/app/src/main/java/x/Vm.kt:5:20 Unresolved reference: !==")
    done(1)
if not merged and mut is not None and mut in beh.get(names[0], {}).get("weak", []):
    print("AssertionError: 有東西壞了")
    done(1)
if mode == "noxml":
    done(0)
if mode == "zero":
    clear()
    write(cls0, '<testsuite name="%s" tests="0"/>' % cls0)
    done(0)
if mode == "big":
    clear()
    write(cls0, '<testsuite name="%s" tests="%d">%s<system-out>%s</system-out></testsuite>'
          % (cls0, len(ran), "".join('<testcase name="%s" classname="%s"/>' % (n, have[n]) for n in ran), "x" * (9 * 1048576)))
    done(0)
fails = [n for n in ran if (mut is None and beh.get(n, {}).get("base_red")) or (mut is not None and mut in beh.get(n, {}).get("kill", []))]
if mode == "fail":
    fails = fails or ran[:1]
mf = (beh.get("__mfail__") or {}).get(state) if merged else None
if mf is not None:
    fails = list(mf)
mfb = ((beh.get("__mfail_by__") or {}).get(",".join(names)) or {}).get(state) if merged else None
if mfb is not None:
    fails = list(mfb)
extra = [f for f in fails if f not in ran]
by_cls = {}
for k, n in enumerate(ran + extra):
    by_cls.setdefault(have.get(n, cls0), []).append((n, n + ("X" if mode == "misname" and k == 0 else "")))
clear()
for cls, rows in by_cls.items():
    cases = "".join('<testcase name="%s" classname="%s">%s</testcase>'
                    % (s, cls, '<failure message="boom" type="java.lang.AssertionError">boom</failure>' if n in fails else "") for n, s in rows)
    write(cls, '<?xml version="1.0" encoding="UTF-8"?><testsuite name="%s" tests="%d" failures="%d" errors="0" skipped="0">%s</testsuite>'
          % (cls, len(rows), len([1 for n, _s in rows if n in fails]), cases))
for n in ran:
    print(n + (" FAILED" if n in fails else " PASSED"))
done(1 if fails or mode == "rc1" else 0)
'''.replace("@@JX@@", _CKC_JX)


def _mcx_cfg(table=None, run_cmd=_MCX_APP_CMD, second=None, **kw):
    """例設定(.lumos/config.json 的內容)。table:None 是例設定那三列;_MC_NONE 是「拿掉表」(不寫 module_cmds 這個鍵);給字典就照用
    (「表多一個壞鍵」:{**_MCX_TABLE, "nope": "…"};「某條指令改掉」:{**_MCX_TABLE, "core/money": "…"})。run_cmd:平台的指令。
    kw:平台那一格多帶的鍵(coverage=True 開逐測試覆蓋、compile_check=True 開合批編譯;模組平台資料會沿用 coverage、compile_check 由載入時依那條指令重算)。
    second:另一個平台 android2 的平台根(絕對路徑);給了就加 android2(沒有表、run_cmd 同 _MCX_APP_CMD)並寫 default_platform: android。
    _mcx_repo(second=True) 會自己補這一格,一般不用手給。"""
    spec = {"profile": "kotlin-junit", "root": ".", "run_cmd": run_cmd, **kw}
    if table is not _MC_NONE:
        spec["module_cmds"] = dict(_MCX_TABLE if table is None else table)
    cfg = {"platforms": {_MCX_PLAT: spec}}
    if second:
        cfg["default_platform"] = _MCX_PLAT
        cfg["platforms"][_MCX_PLAT2] = {"profile": "kotlin-junit", "root": str(second), "run_cmd": _MCX_APP_CMD}
    return cfg


def _mcx_line(mod=_MCX_APP, tests=(), kill=(), hang=(), weak=(), compile=(), file=None, n=None):
    """_mcx_repo 的 lines 一項:這次改動的一行。mod:落在哪個模組的正式碼(_MCX_M 是「行 M」、_MCX_C 是「行 C」,另可 _MCX_APP、_MCX_CART、_MCX_EXTRA);
    tests:守這一行的測試(見檔頭:實際是整次執行各行 tests 的聯集;android2 的寫 "android2:otherOnly");
    kill / hang / weak / compile:這一行的壞法會被哪幾支測試殺掉 / 讓哪幾支逾時 / 讓哪幾支紅但輸出沒有測試名(弱證據)/ 讓哪幾支編不過
    (沒列的就是存活);file:指定正式碼檔(預設每個模組一支 <模組>/src/main/java/x/<名>.kt,同模組的行都在同一支);n:壞法編號(預設依 lines 的順序 1 起)。"""
    return {"mod": mod, "tests": tuple(tests), "kill": tuple(kill), "hang": tuple(hang), "weak": tuple(weak), "compile": tuple(compile), "file": file, "n": n}


def _mcx_prod(mod):
    return f"{mod}/src/main/java/x/{_MCX_CLS.get(mod, 'Mod')}.kt"


def _mcx_git(cwd, *a):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t.t", *a], cwd=cwd, capture_output=True, text=True)


def _mcx_put(root, files):
    for rel, txt in files.items():
        p = Path(root) / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(txt, encoding="utf-8")


def _mcx_repo(lines, beh=None, cfg=None, tests=None, builds=None, tree_tests=None, second=False, beh2=None, extra=None, status="doing"):
    """「例設定」的臨時專案 → (root, fake, info)。
    root:git repo(main 上:五個模組各一支建置檔、一支正式碼(本體只有 go())、一支測試檔,圖譜計劃與家節點,.lumos/config.json,tests/beh.json;
          feat/sit 上(HEAD):lines 每一項在它的正式碼檔加一行 `val k<n> = a<n> === b<n>`,壞法是型錄 C-7 把 === 換成 !==)。圖譜在 root/docs/t-knowledge。
    fake:假工具的 PATH 目錄(假 ast-grep、git 的連結、假 gradlew(_MCX_GRADLE));交給 _ck_run、_ckm_run_many、_ckm_inproc、_mcx_run、_mcx_gk。
    info(SimpleNamespace):top(這個固定件的暫存資料夾,root 與 android2 的 repo 都在裡面)、log(假 gradlew 的記錄檔路徑,在 top 底下)、
          kg(圖譜路徑)、plan(計劃節點名,直叫引擎時當 node)、cfg(寫進去的設定)、tests(守衛測試名,依條款順序;android2 的帶前綴)、
          lines([{"n", "mod", "file", "line", "loc"(<檔>:<行>), "fp"(行指紋)}…] 依 lines 的順序)、by_n({壞法編號: 那一項};second 時另有 _MCX_N2 那一項,
          它的 file 相對 android2 的 repo、多一格 "plat")、other(android2 的 repo 根或 None)、beh(寫進去的行為檔內容)。
    參數:
      lines  [_mcx_line(…)…]:這次改動的每一行(至少一項)。
      beh    行為檔的其他鍵(_MCX_GRADLE 檔頭列的 __merge__ 等),也可直接給 {測試名: {…}};跟 lines 推出來的逐測試行為合併(同一支測試的鍵以 beh 為準)。
      cfg    設定(_mcx_cfg(…));預設例設定。
      tests  守衛測試(計劃條款綁的測試,一支一條);預設是 lines 各項 tests 的聯集(依第一次出現的順序)。
      builds {模組資料夾: 建置檔內容}:覆寫某個模組的 build.gradle.kts(預設 "// build";Android 任務檢查那一列給含 com.android.library 的內容)。
      tree_tests {模組資料夾: (測試名…)}:覆寫某個模組測試檔裡的測試(預設 _MCX_TESTS)。
      second 真:另建一個 repo 當平台 android2 的平台根(app 模組、測試 _MCX_TESTS2、正式碼 _MCX_FILE2 有壞法編號 _MCX_N2 那一行、行為檔是 beh2),
             cfg 沒有 android2 時自動補上。
      extra  {相對路徑: 內容}:main 上多提交的檔。 status:計劃的狀態。"""
    import json as _j
    import types
    assert lines, "lines 至少一項"
    top = Path(tempfile.mkdtemp(prefix="gctl-mcx-")).resolve()
    root, other = top / "proj", (top / "other" if second else None)
    root.mkdir()
    if cfg is None:
        cfg = _mcx_cfg()
    if second and _MCX_PLAT2 not in cfg.get("platforms", {}):
        cfg = _j.loads(_j.dumps(cfg))
        cfg["default_platform"] = _MCX_PLAT
        cfg["platforms"][_MCX_PLAT2] = {"profile": "kotlin-junit", "root": str(other), "run_cmd": _MCX_APP_CMD}
    rows, bodies, fbeh = [], {}, {}
    for i, ln in enumerate(lines, 1):
        n = ln.get("n") or i
        rel = ln.get("file") or _mcx_prod(ln.get("mod") or _MCX_APP)
        bodies.setdefault(rel, []).append(n)
        rows.append({"n": n, "mod": ln.get("mod") or _MCX_APP, "file": rel, "line": 4 + len(bodies[rel])})
        for key in ("kill", "hang", "weak", "compile"):
            for t in ln.get(key) or ():
                fbeh.setdefault(t.split(":")[-1], {}).setdefault(key, []).append(n)
    for k, v in (beh or {}).items():
        fbeh[k] = {**fbeh[k], **v} if isinstance(v, dict) and isinstance(fbeh.get(k), dict) else v
    if tests is None:
        tests = list(dict.fromkeys(t for ln in lines for t in ln.get("tests") or ()))
    tests = list(tests)
    tt = {**_MCX_TESTS, **(tree_tests or {})}
    prods = sorted({_mcx_prod(mod) for mod in _MCX_MODS} | set(bodies))
    v = _KSP_V
    clauses = "".join(f"- [S{i}] 當使用者給第 {i} 種輸入,系統 應 顯示第 {i} 種結果 [test:{t}]\n" for i, t in enumerate(tests, 1))
    home = "---\ntype: system\nstatus: doing\nabout_code:\n" + "".join(f"  - {p}\n" for p in prods) + "---\n# 選擇\n"
    base = {f"{v}/{_MCX_PLAN}.md": _CK_PLAN.format(status=status, clauses=clauses), f"{v}/Systems/選擇.md": home,
            "settings.gradle.kts": "// settings\n", "README.md": "x\n", "tests/beh.json": _j.dumps(fbeh, ensure_ascii=False),
            ".lumos/config.json": _j.dumps(cfg, ensure_ascii=False)}
    for mod in _MCX_MODS:
        base[f"{mod}/build.gradle.kts"] = (builds or {}).get(mod, "// build\n")
        base[f"{mod}/src/test/java/x/{_MCX_CLS[mod]}Test.kt"] = _ckc_kt(f"{_MCX_CLS[mod]}Test", list(tt.get(mod) or ()), False)
    for mod, text in (builds or {}).items():
        base.setdefault(f"{mod}/build.gradle.kts", text)
    for rel in prods:
        base[rel] = _choice_wrap("        go()\n")
    change, hits = {}, {}
    for rel, ns in bodies.items():
        src = _choice_wrap("".join(f"        val k{n} = a{n} === b{n}\n" for n in ns))
        change[rel] = src
        hits[src] = [_choice_hit(src, "C-7", f"a{n} === b{n}", mv={"A": f"a{n}", "B": f"b{n}"}) for n in ns]
    if second:
        other.mkdir()
        _mcx_git(other, "init", "-q", "-b", "main")
        _mcx_put(other, {"settings.gradle.kts": "// settings\n", "app/build.gradle.kts": "// build\n", "tests/beh.json": _j.dumps(beh2 or {}, ensure_ascii=False),
                         "app/src/test/java/y/OtherTest.kt": _ckc_kt("OtherTest", list(_MCX_TESTS2), False).replace("package x", "package y"),
                         _MCX_FILE2: _choice_wrap(f"        val k{_MCX_N2} = a{_MCX_N2} === b{_MCX_N2}\n").replace("package x", "package y")})
        _mcx_git(other, "add", "-A")
        _mcx_git(other, "commit", "-qm", "init")
    _mcx_git(root, "init", "-q", "-b", "main")
    (root / "docs").mkdir()
    _mcx_put(root, {**(extra or {}), **base})
    _mcx_git(root, "add", "-A")
    _mcx_git(root, "commit", "-qm", "init")
    _mcx_git(root, "checkout", "-q", "-b", "feat/sit")
    _mcx_put(root, change)
    _mcx_git(root, "add", "-A")
    _mcx_git(root, "commit", "-qm", "change")
    fake = _choice_fake_sg(hits)
    (Path(fake) / "gradlew").write_text(f"#!{sys.executable}\n" + _MCX_GRADLE, encoding="utf-8")
    (Path(fake) / "gradlew").chmod(0o755)
    m = _load_lumos_inproc()
    for r in rows:
        r["loc"] = f"{r['file']}:{r['line']}"
        r["fp"] = m._choice_fp(r["file"], change[r["file"]].split("\n"), r["line"])
    by_n = {r["n"]: r for r in rows}
    if second:
        by_n[_MCX_N2] = {"n": _MCX_N2, "mod": _MCX_APP, "file": _MCX_FILE2, "line": 5, "loc": f"{_MCX_FILE2}:5", "plat": _MCX_PLAT2}
    return root, fake, types.SimpleNamespace(top=top, log=top / "run.log", kg=root / v, plan=_MCX_PLAN, cfg=cfg, tests=tests, lines=rows, by_n=by_n,
                                             other=other, beh=fbeh)


def _mcx_set_cfg(root, cfg, commit=True):
    """換掉專案的設定檔(預設順手提交:工作目錄有未提交變更時引擎會多印一行提醒)。舊帳那幾列「把表拿掉再跑」「把那條指令改掉再跑」用。"""
    import json as _j
    (Path(root) / ".lumos" / "config.json").write_text(_j.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    if commit:
        _mcx_git(root, "add", "-A")
        _mcx_git(root, "commit", "-qm", "cfg")


def _mcx_run(root, fake, info, *args, **kw):
    """子程序跑一次 lumos choice-kill --diff main..HEAD(_ck_run;假 gradlew 的記錄寫到 info.log)→ CompletedProcess。kw 是多帶的環境變數
    (LUMOS_SKIP_CHOICE_INFECT="" 開感染觀測、CK_MARK=<檔> 等)與 _ck_run 的 floor、diff。"""
    return _ck_run(root, fake, *args, runlog=info.log, **kw)


def _mcx_recipe(info, n, test, **kw):
    """直叫引擎用的臨時配方:壞法編號 n 那一行(=== 換成 !==)綁測試 test(形狀同 _ChoiceKillRun 組的:invariant <定位>|<測試名>、group <定位>)。
    n 是 _MCX_N2 時是 android2 那個 repo 的那一行(自動帶 platform: android2)。kw 蓋掉或多帶欄位(例 module="feature/checkout/impl")。"""
    ln = info.by_n[n]
    old = f"        val k{n} = a{n} === b{n}"
    return {"invariant": f"{ln['loc']}|{test}", "test": test, "file": ln["file"], "old": old, "new": old.replace("===", "!=="), "group": ln["loc"],
            **({"platform": ln["plat"]} if ln.get("plat") else {}), **kw}


def _mcx_gk(root, fake, info, recipes, **kw):
    """行程內直叫引擎:m.cmd_guard_kill(m.Env(info.kg), info.plan, recipes_override=recipes, **kw)(cwd 是 root、環境照 _ck_env、記錄寫 info.log)
    → (rc, 標準輸出, 標準錯誤)。kw 常用:result_out=<dict>、on_row=<函式>、source=m._CHOICE_KILL_GATE(要用模組常數時自己 _load_lumos_inproc())、
    stop_group_on、keep_worktree。要在行程內跑別的(m.cmd_choice_kill、換掉 m._isolated_worktree 當探針)直接用 _ckm_inproc(root, fake, fn, log=info.log)。"""
    return _ckm_inproc(root, fake, lambda m: m.cmd_guard_kill(m.Env(info.kg), info.plan, recipes_override=list(recipes), **kw), log=info.log)


def _mcx_calls(log, tag="start", clear=False):
    """假 gradlew 的記錄 → [SimpleNamespace(names=[測試名…], state="base" 或壞法編號字串, tag, task, cwd, extra)…](依寫入順序)。
    tag:只取這個標籤的(預設 start:每次測試呼叫一筆;None 是全部;標籤見 _MCX_GRADLE 檔頭)。clear:讀完刪掉記錄檔。"""
    import types
    p = Path(log)
    out = []
    for ln in (p.read_text(encoding="utf-8").splitlines() if p.is_file() else []):
        x = (ln.split("\t") + [""] * 6)[:6]
        if tag is None or x[2] == tag:
            out.append(types.SimpleNamespace(names=[n for n in x[0].split(",") if n], state=x[1], tag=x[2], task=x[3], cwd=x[4], extra=x[5]))
    if clear:
        p.unlink(missing_ok=True)
    return out


def _mcx_tasks(log, tag="start"):
    """假 gradlew 被叫到的任務(依序、含重複)。"""
    return [c.task for c in _mcx_calls(log, tag)]


def _mcx_H(m, cfg, folder, plat=_MCX_PLAT):
    """預期值表的 H(資料夾):設定裡那個平台的表、那個模組那條指令字串的短雜湊(m._choice_sha(指令, 8))。"""
    return m._choice_sha(cfg["platforms"][plat]["module_cmds"][folder], 8)


def _mcx_ev(root, n_or_fp=None, info=None, kind="choice-kill"):
    """治理帳裡 choice-kill 閘某一種事件(預設判定事件)→ 清單;給 info 與壞法編號就只留那一行的(比行指紋)。"""
    evs = _ck_gov(root, kind=kind)
    if n_or_fp is None:
        return evs
    fp = info.by_n[n_or_fp]["fp"] if info is not None else n_or_fp
    return [e for e in evs if e.get("fp") == fp]


def _mcx_cleanup(*things):
    """收尾:root、fake、info(刪 info.top)或任何路徑都可以丟進來;None 略過。root 在 info.top 底下,給 info 就一起刪了。"""
    for x in things:
        if x is None:
            continue
        _ksp_sh.rmtree(getattr(x, "top", x), ignore_errors=True)


def _mcc_try(label, fn, default=None):
    """叫計劃點名、現在可能還不存在的函式或參數:丟例外(AttributeError、TypeError…)就記一條失敗的 check(例外文字放細節)、回 default,
    讓整支測試跑得到底;實作後這裡真的丟例外一樣會紅,不會被吃掉。"""
    try:
        return fn()
    except Exception as e:   # noqa: BLE001 還沒實作時是 AttributeError/TypeError;實作後任何例外都要紅
        check(f"{label}(呼叫丟例外)", False, f"{type(e).__name__}: {e}")
        return default


def _mcc_h(cmd):
    """預期值表的 H:指令字串 sha256 的前 8 碼(不經被測程式,自己算)。"""
    import hashlib
    return hashlib.sha256(cmd.encode("utf-8")).hexdigest()[:8]


def _mcc_block(err):
    """標準錯誤裡「擋下:」開頭的那一行(沒有回空字串)。"""
    return next((ln for ln in err.splitlines() if ln.startswith("擋下:")), "")


def _mcc_gov_lines(root):
    p = Path(root) / "docs" / ".governance-log.jsonl"
    return [ln for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()] if p.is_file() else []


def _mcc_tk(name, plat=_MCX_PLAT, s=1):
    """手造的守衛測試一項(形狀同 _choice_guard 的 tests)。"""
    return {"plat": plat, "name": name, "ref": name, "clauses": [f"{_MCX_PLAN}#S{s}"], "plans": [f"{_MCX_PLAN}.md"], "keys": [(f"{_MCX_PLAN}.md", s)]}


def _mcc_kr(m, guard, file, order, rows=None, plats=(), cov=None):
    """手造一個只有一行的 _ChoiceKillRun(照 t_choice_kill_same_name_two_platforms 的做法)→ (kr, 定位, 記帳收集清單的還原函式用的 saved)。
    order:[測試鍵…];rows:預先放進這一行的列;plats:這一行的組(組鍵的集合);cov:{組鍵: 覆蓋分類那一筆}。"""
    import io
    import types
    loc = f"{file}:5"
    ident = {"file": file, "fp": "f" * 16, "row": "C-7", "old": "o", "new": "n", "new_sha": "a" * 16}
    kr = m._ChoiceKillRun(types.SimpleNamespace(find=lambda _n: f"{_MCX_PLAN}.md"), Path("/nonexistent"), "d" * 40, guard, {}, "s" * 16, 60)
    kr.out = io.StringIO()
    x = {"file": file, "line": 5, "fp": "f" * 16, "status": "mutant", "mutant": {"row": "C-7", "identity": ident, "category": "ROR"}}
    by = {(t["plat"], t["name"]): t for t in guard["tests"]}
    kr.plan_of[loc] = {"x": x, "order": list(order), "full_n": len(order), "tests": {tk: by[tk] for tk in order}, "rows": dict(rows or {}), "done": False,
                       "plats": set(plats), "cov": dict(cov or {})}
    return kr, loc


def _mcc_feed(m, kr, loc, file, feed):
    """跑手造批次的 run():cmd_guard_kill 換成「照 feed {測試名: 多帶的欄位} 逐條交列」的替身、_choice_record 換成收集 → 記下的事件清單。"""
    import contextlib
    import io
    kr.recipes = [{"invariant": f"{loc}|{n}", "test": n, "platform": _MCX_PLAT, "file": file, "old": "o", "new": "n", "group": loc} for n in feed]
    got = []

    def fake_gk(env, node, recipes_override=None, on_row=None, **_kw):
        for r in recipes_override:
            on_row({"recipe_id": m._kill_recipe_id(f"{_MCX_PLAN}.md", r), "platform": r["platform"], "group": r["group"], "weak": False, "weak_why": [],
                    "detail": "", "compile_error": False, "fail_excerpt": "", **feed[r["test"]]})
        return 0
    saved = (m.cmd_guard_kill, m._choice_record)
    m.cmd_guard_kill, m._choice_record = fake_gk, (lambda _rr, _h, extra: got.append(extra) or True)
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            kr.run()
    finally:
        m.cmd_guard_kill, m._choice_record = saved
    return got


def _mcc_cfg_tree(tag, cfg_text, base=""):
    """只給 _choice_gkeys 用的小專案(不用 git 提交):top/<base> 底下放例設定的五個模組(建置檔與測試檔)、.lumos/config.json(內容照給的字串)、
    docs/kg-knowledge 圖譜 → (top, 專案根, 圖譜)。base 給了時 top 自己是 git repo 的最上層(圖譜在 repo 的子資料夾那種佈局)。"""
    top = _mc_tmp(tag)
    proj = top / base if base else top
    files = {"settings.gradle.kts": "// settings\n", ".lumos/config.json": cfg_text, "docs/kg-knowledge/MOC/i.md": "---\ntype: moc\n---\n"}
    for mod in _MCX_MODS:
        files[f"{mod}/build.gradle.kts"] = "// build\n"
        files[f"{mod}/src/test/java/x/{_MCX_CLS[mod]}Test.kt"] = _ckc_kt(f"{_MCX_CLS[mod]}Test", list(_MCX_TESTS[mod]), False)
    _mcx_put(proj, files)
    for sub in ("Systems", "Projects"):
        (proj / "docs" / "kg-knowledge" / sub).mkdir(parents=True, exist_ok=True)
    if base:
        _mcx_git(top, "init", "-q", "-b", "main")
    return top, proj, proj / "docs" / "kg-knowledge"


def t_choice_kill_module_cmd():
    """[選擇點與人裁依模組換指令 S1、S3] lumos choice-kill 依守衛測試所在的模組換指令,與開跑前的檢查。
    涵蓋(預期值表 S1 六列、S3 十一列,每列至少一條斷言,說明開頭標條款與列):
    S1 ①行 M 被 moneyOnly 守 → 基準與壞法都用 :core:money:test、判殺掉、判定事件帶 killing_module 與 modules;②守衛測試在沒列進表的模組 → 用平台指令、
       事件沒有三個模組欄位;③直叫引擎、臨時配方自帶錯的 module → 交回的列是引擎分到的模組;④逐列回呼的字典帶當前那一組的模組、無模組組不帶這一鍵;
       ⑤感染觀測那一次引擎呼叫同樣依模組分組;⑥單純 test 任務的模組組:合併快篩照常、不做合批編譯、覆蓋資料檔位置回 None、不觀測、module_merge_kind 記 pass。
    S3 ①表有錯 → rc 2、不寫帳、不跑;②模組那條指令沒有 {method} → 擋下、設定鍵指到表的那一列;③Android 任務檢查讀表的鍵那個資料夾的建置檔、訊息點名模組;
       ④同名測試落在多個模組 → 不擋、印一行提醒、判跑不出結果(原因以「模組指令表:」開頭)、不替它跑;⑤被別支測試殺掉照樣算殺掉;
       ⑥逐列回呼帶回的模組跟開跑前算的不一樣 → 那一列不採計、記錯誤列;⑦圖譜在 repo 子資料夾時算組鍵用的設定跟引擎同一個根;
       ⑧設定讀不了時算組鍵這一步不擋、不印;⑨⑩開了覆蓋、有守衛測試被表拒絕的行不走依覆蓋判存活的捷徑(reach_done 與 _resolve 兩個呼叫點);⑪對照:沒有被拒的測試時照舊依覆蓋判存活。
    判準來源:Projects/選擇點與人裁依模組換指令_計劃〈預期值表〉S1、S3 各列(輸入照抄、預期照抄)與〈做法〉組鍵、選擇點端、治理帳。H(資料夾)在測試裡自己用 sha256 算。
    應抓到的錯:臨時配方照舊不分組(全部用 :app:testDebugUnitTest);配方自帶的 module 被當真;逐列回呼從結果列取 module(交列當下還沒蓋);感染觀測那次沒分組;
    模組組用 Gradle 路徑各段當資料夾;表有錯時半跑半寫帳;{method} 檢查仍看平台指令;Android 任務檢查讀錯資料夾;同名時替使用者挑一支跑或整次擋下;
    被拒的測試沒量過覆蓋卻被記成依覆蓋判的存活;算組鍵用另一個根載入設定。"""
    import types
    m = _load_lumos_inproc()
    M, C, CART = _MCX_M, _MCX_C, _MCX_CART
    hm, hc = _mcc_h(_MCX_TABLE[M]), _mcc_h(_MCX_TABLE[C])
    tag = "模組指令表:"
    fx, tops = {}, []
    try:
        lib = 'plugins { id("com.android.library") }\n'
        specs = {
            "s1a": (dict(lines=[_mcx_line(M, ("moneyOnly",), kill=("moneyOnly",))]), (), {}),
            "s1b": (dict(lines=[_mcx_line(_MCX_EXTRA, ("extraOnly",), kill=("extraOnly",))]), (), {}),
            "s1e": (dict(lines=[_mcx_line(C, ("checkoutOnly", "checkoutTwo"))], beh={"__infect__": {"checkoutOnly": {"1": "D"}}, "__infect_log__": True}),
                    (), {"LUMOS_SKIP_CHOICE_INFECT": ""}),
            "s1f": (dict(lines=[_mcx_line(M, ("moneyOnly", "moneyTwo"))], cfg=_mcx_cfg(coverage=True, compile_check=True)),
                    ("--cov-audit", "0"), {"LUMOS_SKIP_CHOICE_INFECT": ""}),
            "s3a": (dict(lines=[_mcx_line(M, ("moneyOnly",), kill=("moneyOnly",))], cfg=_mcx_cfg(table={**_MCX_TABLE, "nope": "gradlew :nope:test --tests '*{method}'"})),
                    (), {}),
            "s3b": (dict(lines=[_mcx_line(M, ("moneyOnly",), kill=("moneyOnly",))], cfg=_mcx_cfg(table={**_MCX_TABLE, M: "gradlew :core:money:test"})), (), {}),
            "s3m": (dict(lines=[_mcx_line(M, ("moneyOnly",), kill=("moneyOnly",))], cfg=_mcx_cfg(run_cmd="gradlew :app:testDebugUnitTest")), (), {}),
            "s3c": (dict(lines=[_mcx_line(CART, ("cartOnly",), kill=("cartOnly",))], builds={CART: lib},
                         cfg=_mcx_cfg(table={**_MCX_TABLE, CART: "gradlew :cart:test --tests '*{method}'"})), (), {}),
            "s3d": (dict(lines=[_mcx_line(M, ("zeroIsRejected",))]), (), {}),
            "s3e": (dict(lines=[_mcx_line(M, ("zeroIsRejected", "moneyOnly"), kill=("moneyOnly",))]), (), {}),
            "s3i": (dict(lines=[_mcx_line(C, ("zeroIsRejected", "checkoutOnly"))], cfg=_mcx_cfg(coverage=True), beh={"__cov__": {"pass": {}}}), ("--cov-audit", "0"), {}),
            "s3j": (dict(lines=[_mcx_line(C, ("zeroIsRejected", "checkoutOnly")), _mcx_line(C, ("zeroIsRejected", "checkoutOnly"))], cfg=_mcx_cfg(coverage=True),
                         beh={"__cov__": {"pass": {}}}), ("--cov-audit", "1"), {}),
            "s3k": (dict(lines=[_mcx_line(C, ("checkoutOnly", "checkoutTwo"))], cfg=_mcx_cfg(coverage=True), beh={"__cov__": {"pass": {}}}), ("--cov-audit", "0"), {}),
        }
        for k, (kw, _a, _e) in specs.items():
            fx[k] = _mcx_repo(**kw)
        keys = list(specs)
        res = {}
        for part in (keys[:6], keys[6:]):   # 分兩批同時跑(各自的臨時 repo,互不相干)
            outs = _ckm_run_many([(fx[k][0], fx[k][1], specs[k][1], fx[k][2].log, "3", specs[k][2]) for k in part])
            res.update(dict(zip(part, outs)))

        def tail(k):
            return f"rc={res[k].returncode}\n{res[k].stdout[-500:]}\n{res[k].stderr[-500:]}"

        # ── S1 第 1 列:行 M 被 moneyOnly 守 ──
        root, _fake, info = fx["s1a"]
        calls = _mcx_calls(info.log)
        mine = [(c.state, c.task) for c in calls if c.names == ["moneyOnly"]]
        ev = (_mcx_ev(root, 1, info) or [{}])[-1]
        check("S1 ★前置★ 假腳本真的被叫到(有帶 moneyOnly 的測試呼叫)", len(mine) >= 1, f"{calls}\n{tail('s1a')}")
        check("S1 行 M 被 moneyOnly 守 → 基準與壞法兩次都是 :core:money:test", mine == [("base", ":core:money:test"), ("1", ":core:money:test")], f"{mine}\n{tail('s1a')}")
        check("S1 行 M 被 moneyOnly 守 → 沒有 :app:testDebugUnitTest", bool(calls) and ":app:testDebugUnitTest" not in _mcx_tasks(info.log, None), str(_mcx_tasks(info.log, None)))
        check("S1 行 M 被 moneyOnly 守 → 判殺掉、killing_test 是 android:moneyOnly", ev.get("verdict") == "killed" and ev.get("killing_test") == "android:moneyOnly", str(ev))
        check("S1 行 M 被 moneyOnly 守 → 判定事件 killing_module 是 core/money", ev.get("killing_module") == M, str(ev))
        check("S1 行 M 被 moneyOnly 守 → 判定事件 modules 是 [[core/money, H(core/money)]]", ev.get("modules") == [[M, hm]], f"{ev.get('modules')} 預期 {[[M, hm]]}")
        check("S1 ★固定件對照★ _mcx_H 跟自己算的 H 相同(8 碼十六進位)", _mcx_H(m, info.cfg, M) == hm and len(hm) == 8 and hm != hc, f"{hm} {hc}")

        # ── S1 第 2 列:守衛測試在沒列進表的模組 ──
        rootb, _fb, infob = fx["s1b"]
        tb = [c.task for c in _mcx_calls(infob.log) if c.names == ["extraOnly"]]
        evb = _mcx_ev(rootb, 1, infob)
        check("S1 一行被 extraOnly 守(模組沒列進表)→ 假腳本記到 :app:testDebugUnitTest(用平台的 run_cmd)", bool(tb) and set(tb) == {":app:testDebugUnitTest"},
              f"{tb}\n{tail('s1b')}")
        check("S1 extraOnly 那一行的判定事件沒有 killing_module、modules、module_merge_kind 三鍵",
              len(evb) == 1 and not ({"killing_module", "modules", "module_merge_kind"} & set(evb[0])), str(evb))

        # ── S1 第 3、4 列:直接叫引擎(沿用第 1 列的專案;行 1 在 core/money,moneyOnly 會殺掉它)──
        _mcx_calls(info.log, clear=True)
        box = {}
        rc, out, err = _mcx_gk(root, _fake, info, [_mcx_recipe(info, 1, "moneyOnly", module=C)], result_out=box)
        rows = box.get("rows") or []
        gt = [c.task for c in _mcx_calls(info.log, clear=True) if c.names == ["moneyOnly"]]
        check("S1 ★前置★ 直叫引擎、臨時配方綁 moneyOnly → 交回恰好一列", len(rows) == 1, f"rc={rc} {box}\n{out[-300:]}\n{err[-300:]}")
        check("S1 臨時配方自帶 module 是 feature/checkout/impl → 交回的那一列 module 是 core/money(以引擎分組為準)", len(rows) == 1 and rows[0].get("module") == M, str(rows))
        check("S1 臨時配方自帶 module → 假腳本記到 :core:money:test(不是自帶的那個模組、也不是平台指令)", bool(gt) and set(gt) == {":core:money:test"}, str(gt))
        got = []
        rc, out, err = _mcx_gk(root, _fake, info, [_mcx_recipe(info, 1, "moneyOnly"), _mcx_recipe(info, 1, "appOnly")], on_row=got.append,
                               source=m._CHOICE_KILL_GATE)
        _mcx_calls(info.log, clear=True)
        by = {r.get("test"): r for r in got}
        check("S1 ★前置★ 逐列回呼收到 moneyOnly 與 appOnly 兩列", set(by) == {"moneyOnly", "appOnly"} and len(got) == 2, f"rc={rc} {got}\n{err[-300:]}")
        check("S1 逐列回呼:moneyOnly 那一列的字典 module 是 core/money(取自當前那一組的標記)", (by.get("moneyOnly") or {}).get("module") == M, str(by.get("moneyOnly")))
        check("S1 逐列回呼:appOnly 那一列的字典沒有 module 這一鍵", "appOnly" in by and "module" not in by["appOnly"], str(by.get("appOnly")))

        # ── S1 第 5 列:感染觀測那一次引擎呼叫同樣分組 ──
        roote, _fe, infoe = fx["s1e"]
        alle = _mcx_calls(infoe.log, None)
        cwds = list(dict.fromkeys(c.cwd for c in alle))
        obs = [c for c in alle if c.cwd == cwds[-1]] if len(cwds) >= 2 else []   # 觀測另開一棵樹:最後一個工作目錄的呼叫就是觀測那一次
        eve = (_mcx_ev(roote, 1, infoe) or [{}])[-1]
        check("S1 ★前置★ 行 C 被 checkoutOnly、checkoutTwo 守、兩支都沒抓到 → 判存活", eve.get("verdict") == "survived", f"{eve}\n{tail('s1e')}")
        check("S1 ★前置★ 觀測那一次真的跑了(另一棵樹裡有套了觀測式的合併呼叫)", any(c.tag == "infect" for c in obs), f"{[(c.tag, c.task, c.cwd[-12:]) for c in alle]}")
        check("S1 感染觀測那一次假腳本記到的任務都以 :feature:checkout:impl: 開頭、沒有 :app: 開頭的",
              bool(obs) and all(c.task.startswith(":feature:checkout:impl:") for c in obs) and not any(c.task.startswith(":app:") for c in obs),
              str([(c.tag, c.task) for c in obs]))
        check("S1 這一行有一筆感染觀測事件", len(_mcx_ev(roote, 1, infoe, kind="infect")) == 1, str(_ck_gov(roote, kind="infect")))
        check("S1 ★對照★ test<變體>UnitTest 形狀的組收得到 compile 開頭的任務(假腳本記得到合批編譯)",
              any(c.task.rpartition(":")[2].startswith("compile") for c in alle), str([c.task for c in alle]))
        check("S1 模組組的合批編譯檢查有做:跑壞法的那棵樹(第一個工作目錄,不是觀測那棵)裡有 :feature:checkout:impl: 的 compile 任務",
              len(cwds) >= 2 and any(c.cwd == cwds[0] and c.task.startswith(":feature:checkout:impl:") and c.task.rpartition(":")[2].startswith("compile")
                                     for c in alle), str([(c.task, c.cwd[-12:]) for c in alle]))

        # ── S1 第 6 列:任務是單純 test 的模組組(開覆蓋與合批編譯)──
        rootf, _ff, infof = fx["s1f"]
        allf = _mcx_calls(infof.log, None)
        evf = (_mcx_ev(rootf, 1, infof) or [{}])[-1]
        inf = _mcx_ev(rootf, 1, infof, kind="infect")
        check("S1 單純 test 的模組組:假腳本收到過同時帶 moneyOnly 與 moneyTwo 的 :core:money:test 呼叫(合併快篩有啟動)",
              any(c.tag == "start" and c.names == ["moneyOnly", "moneyTwo"] and c.task == ":core:money:test" for c in allf),
              f"{[(c.tag, c.task, c.names) for c in allf]}\n{tail('s1f')}")
        check("S1 單純 test 的模組組:沒有收到任何 compile 開頭的任務", bool(allf) and not any(c.task.rpartition(":")[2].startswith("compile") for c in allf),
              str([c.task for c in allf]))
        check("S1 單純 test 的模組組:感染觀測結果是不觀測(unobserved)", len(inf) == 1 and inf[0].get("infect") == "unobserved", f"{inf}\n{tail('s1f')}")
        check("S1 單純 test 的模組組:判定是存活", evf.get("verdict") == "survived", str(evf))
        mk = [x for x in evf.get("module_merge_kind") or [] if isinstance(x, dict) and x.get("module") == M]
        check("S1 單純 test 的模組組:判定事件 module_merge_kind 那一項的 kind 是 pass",
              len(mk) == 1 and mk[0].get("kind") == "pass" and mk[0].get("platform") == _MCX_PLAT, f"{evf.get('module_merge_kind')}")
        sc = _mc_tmp("mcc-ep")
        tops.append(sc)
        shm, shc = m._choice_merge_shape(_MCX_TABLE[M]), m._choice_merge_shape(_MCX_TABLE[C])
        site = types.SimpleNamespace(plat=_MCX_PLAT, gkey=(_MCX_PLAT, M), module=M, run_dir=str(sc), wt=str(sc))
        ep = _mcc_try("S1 問覆蓋資料檔的位置", lambda: m._choice_cov_exec_path(site, shm), default="丟例外")
        check("S1 單純 test 的模組組:問覆蓋資料檔的位置回 None", shm is not None and ep is None, f"{shm} {ep}")
        site_c = types.SimpleNamespace(plat=_MCX_PLAT, gkey=(_MCX_PLAT, C), module=C, run_dir=str(sc), wt=str(sc))
        epc = _mcc_try("S1 對照:問 test<變體>UnitTest 那一組的覆蓋資料檔位置", lambda: m._choice_cov_exec_path(site_c, shc))
        check("S1 ★對照★ 同一問法對 testDebugUnitTest 的模組組回得出位置(在 feature/checkout/impl 底下)",
              bool(epc) and str(epc[0]).startswith(str(sc / C) + "/") and str(epc[0]).endswith("testDebugUnitTest.exec"), str(epc))

        # ── S3 第 1 列:表有錯 ──
        roota, _fa, infoa = fx["s3a"]
        ra = res["s3a"]
        pda = _mc_quiet(m.load_platforms, roota)[0]
        ln = _mcc_block(ra.stderr)
        check("S3 ★前置★ 表多一個沒有建置檔的鍵 nope → 載入時這個平台記了表的錯", bool(pda["platforms"][_MCX_PLAT].get("module_cmds_error")), str(pda["platforms"][_MCX_PLAT]))
        check("S3 表有錯 → 結束碼 2", ra.returncode == 2, tail("s3a"))
        check("S3 表有錯 → 標準錯誤那一句以「擋下:模組指令表:平台 android 的 module_cmds 有錯——」開頭",
              ln.startswith("擋下:模組指令表:平台 android 的 module_cmds 有錯——"), ra.stderr[-600:])
        check("S3 表有錯 → 那一句含「選擇點沒跑,帳沒動」與 platforms.android.module_cmds", "選擇點沒跑,帳沒動" in ln and "platforms.android.module_cmds" in ln, ln)
        check("S3 表有錯 → 治理帳沒有新增任何一筆", _mcc_gov_lines(roota) == [], str(_mcc_gov_lines(roota))[:300])
        check("S3 表有錯 → 假腳本沒被叫過", _mcx_calls(infoa.log, None) == [], str(_mcx_tasks(infoa.log, None)))

        # ── S3 第 2 列:模組那條指令沒有 {method} ──
        rb = res["s3b"]
        pdb = _mc_quiet(m.load_platforms, fx["s3b"][0])[0]
        check("S3 ★前置★ core/money 那條指令拿掉 {method} 不算表有錯(表照樣載入)", not pdb["platforms"][_MCX_PLAT].get("module_cmds_error")
              and (pdb["platforms"][_MCX_PLAT].get("module_cmds") or {}).get(M) == "gradlew :core:money:test", str(pdb["platforms"][_MCX_PLAT])[:300])
        check("S3 core/money 那條指令沒有 {method} → 結束碼 2", rb.returncode == 2, tail("s3b"))
        check("S3 core/money 那條指令沒有 {method} → 標準錯誤那一句逐字(設定鍵指到表的那一列)",
              _mcc_block(rb.stderr) == '擋下:.lumos/config.json 的 platforms.android.module_cmds["core/money"] 要是含 {method} 的字串(只跑那一支測試);整套一起跑判不出是哪支守住這一行',
              rb.stderr[-600:])
        check("S3 core/money 那條指令沒有 {method} → 一個壞法都沒跑(治理帳沒有判定事件)", _ck_gov(fx["s3b"][0], kind="choice-kill") == [], str(_mcc_gov_lines(fx["s3b"][0]))[:300])

        evm = (_mcx_ev(fx["s3m"][0], 1, fx["s3m"][2]) or [{}])[-1]
        check("S3 ★對照★ 反過來:平台的 run_cmd 沒有 {method}、守的測試全在表內模組(用不到平台那條)→ 不擋、照跑、判殺掉({method} 逐組查那一組實際用的指令)",
              res["s3m"].returncode != 2 and evm.get("verdict") == "killed" and evm.get("killing_module") == M, f"rc={res['s3m'].returncode} {evm}\n{tail('s3m')}")

        # ── S3 第 3 列:Android 任務檢查讀表的鍵那個資料夾的建置檔 ──
        rootc, _fc, infoc = fx["s3c"]
        rcc = res["s3c"]
        pdc = _mc_quiet(m.load_platforms, rootc)[0]
        check("S3 ★前置★ feature/cart 的建置檔含 com.android.library、專案裡沒有 cart 資料夾、表沒有錯",
              "com.android.library" in (rootc / CART / "build.gradle.kts").read_text(encoding="utf-8") and not (rootc / "cart").exists()
              and not pdc["platforms"][_MCX_PLAT].get("module_cmds_error"), str(pdc["platforms"][_MCX_PLAT])[:300])
        check("S3 feature/cart 的指令寫成 :cart:test → 擋下、結束碼 2、沒跑", rcc.returncode == 2 and _mcx_calls(infoc.log, None) == [], tail("s3c"))
        check("S3 Android 任務檢查:標準錯誤第一行以「擋下:模組 feature/cart 的測試指令跑不了單支 Android 單元測試」開頭",
              _mcc_block(rcc.stderr).startswith("擋下:模組 feature/cart 的測試指令跑不了單支 Android 單元測試"), rcc.stderr[-800:])
        check("S3 Android 任務檢查:整段不含「預設平台的 run_cmd」、不含「模組候選」", bool(_mcc_block(rcc.stderr)) and "預設平台的 run_cmd" not in rcc.stderr
              and "模組候選" not in rcc.stderr, rcc.stderr[-800:])
        check('S3 Android 任務檢查:有一行含 platforms.android.module_cmds["feature/cart"]',
              any('platforms.android.module_cmds["feature/cart"]' in x for x in rcc.stderr.splitlines()), rcc.stderr[-800:])
        check("S3 Android 任務檢查:有一行以「  模組:feature/cart」開頭", any(x.startswith("  模組:feature/cart") for x in rcc.stderr.splitlines()), rcc.stderr[-800:])

        # ── S3 第 4 列:一行只被同名落在多個模組的 zeroIsRejected 守 ──
        rootd, _fd, infod = fx["s3d"]
        rd = res["s3d"]
        evd = _mcx_ev(rootd, 1, infod)
        reason = str((evd or [{}])[-1].get("reason") or "")
        check("S3 同名測試落在多個模組 → 不擋整次執行(這一行有一筆判定事件)", len(evd) == 1 and not _mcc_block(rd.stderr), f"{evd}\n{tail('s3d')}")
        check("S3 同名測試落在多個模組 → 標準錯誤有一行以「⚠ 模組指令表:有 1 支守衛測試同名落在多個模組」開頭",
              any(x.startswith("⚠ 模組指令表:有 1 支守衛測試同名落在多個模組") for x in rd.stderr.splitlines()), rd.stderr[-600:])
        check("S3 同名測試落在多個模組 → 這一行判跑不出結果、reason 以「模組指令表:」開頭並含 core/money 與 feature/checkout/impl",
              len(evd) == 1 and evd[0].get("verdict") == "no_result" and reason.startswith(tag) and M in reason and C in reason, str(evd))
        check("S3 同名測試落在多個模組 → 假腳本沒有收到 zeroIsRejected(不替它挑一支跑)",
              not any("zeroIsRejected" in c.names for c in _mcx_calls(infod.log, None)), str([(c.task, c.names) for c in _mcx_calls(infod.log, None)]))

        # ── S3 第 5 列:被別支測試殺掉的照樣判殺掉 ──
        roote2, _fe2, infoe2 = fx["s3e"]
        eve2 = (_mcx_ev(roote2, 1, infoe2) or [{}])[-1]
        ce2 = _mcx_calls(infoe2.log, None)
        check("S3 ★對照★ 同一種專案、moneyOnly 也守這一行時假腳本有被叫到(上一列的「沒收到」不是因為整次沒跑)", any(c.names == ["moneyOnly"] for c in ce2),
              f"{[(c.task, c.names) for c in ce2]}\n{tail('s3e')}")
        check("S3 行 M 被 zeroIsRejected 與 moneyOnly 守、壞法讓 moneyOnly 紅 → 判殺掉、killing_test 是 android:moneyOnly",
              eve2.get("verdict") == "killed" and eve2.get("killing_test") == "android:moneyOnly", f"{eve2}\n{tail('s3e')}")
        check("S3 同上:假腳本沒有收到 zeroIsRejected", bool(ce2) and not any("zeroIsRejected" in c.names for c in ce2), str([(c.task, c.names) for c in ce2]))

        # ── S3 第 6 列:逐列回呼帶回的模組跟開跑前算的不一樣(手造批次)──
        kpd = _mc_quiet(m.load_platforms, root)[0]   # 例設定載入的那一份(含模組平台資料)
        mfile = info.lines[0]["file"]
        tkm = (_MCX_PLAT, "moneyOnly")
        mis = "模組指令表:這支測試開跑前後分到的模組不一樣"
        for label, feed in (("沒有 module 鍵", {"verdict": "killed"}), ("module 是別的模組", {"verdict": "killed", "module": C})):
            guard = {"tests": [_mcc_tk("moneyOnly")], "live": [f"{_MCX_PLAN}.md"], "pdata": kpd, "kpdata": kpd, "gkeys": {tkm: ((_MCX_PLAT, M), None)}}
            kr, loc = _mcc_kr(m, guard, mfile, [tkm], plats={(_MCX_PLAT, M)})
            recs = _mcc_try(f"S3 逐列回呼核對({label})", lambda kr=kr, loc=loc, feed=feed: _mcc_feed(m, kr, loc, mfile, {"moneyOnly": feed}), default=[])
            row = kr.plan_of[loc]["rows"].get(tkm) or {}
            check(f"S3 gkeys 記 moneyOnly 在 (android, core/money)、回呼收到{label}的殺掉列 → 這一列不採計(沒有判成殺掉)",
                  len(recs) == 1 and recs[0].get("verdict") != "killed" and not recs[0].get("killing_test"), str(recs)[:400])
            check(f"S3 同上({label})→ 記成錯誤列,說明以「{mis}」開頭",
                  row.get("verdict") == "error" and str(row.get("detail") or "").startswith(mis), str(row)[:300])
        guard = {"tests": [_mcc_tk("moneyOnly")], "live": [f"{_MCX_PLAN}.md"], "pdata": kpd, "kpdata": kpd, "gkeys": {tkm: ((_MCX_PLAT, M), None)}}
        kr, loc = _mcc_kr(m, guard, mfile, [tkm], plats={(_MCX_PLAT, M)})
        recs = _mcc_try("S3 逐列回呼核對(對照)", lambda: _mcc_feed(m, kr, loc, mfile, {"moneyOnly": {"verdict": "killed", "module": M}}), default=[])
        check("S3 ★對照★ 回呼收到的列 module 等於開跑前算的 core/money → 照常採計、判殺掉 by android:moneyOnly",
              len(recs) == 1 and recs[0].get("verdict") == "killed" and recs[0].get("killing_test") == "android:moneyOnly", str(recs)[:400])

        # ── S3 第 7 列:圖譜在 repo 的子資料夾,算組鍵用的設定跟引擎同一個根 ──
        import json as _j
        top7, proj7, kg7 = _mcc_cfg_tree("mcc-sub", _j.dumps(_mcx_cfg(), ensure_ascii=False), base="sub")
        tops.append(top7)
        env7 = m.Env(kg7)
        check("S3 ★前置★ 引擎取的根是 sub、往上找 .git 的根是 repo 最上層,而且最上層沒有設定檔(兩個根載入的設定不同)",
              Path(m._repo_root_from_env(env7)).resolve() == proj7.resolve() and Path(m._vault_repo_root(env7)).resolve() == top7.resolve()
              and not (top7 / ".lumos").exists(), f"{m._repo_root_from_env(env7)} {m._vault_repo_root(env7)}")
        g7 = {"tests": [_mcc_tk("moneyOnly")], "live": [f"{_MCX_PLAN}.md"], "pdata": _mc_quiet(m.load_platforms, top7)[0]}
        got7 = _mcc_try("S3 圖譜在子資料夾時叫 _choice_gkeys", lambda: _mc_quiet(m._choice_gkeys, env7, g7), default=("丟例外", "", ""))
        v7 = (g7.get("gkeys") or {}).get(tkm) or (None, None)
        check("S3 圖譜在 sub/docs/ 底下、sub/.lumos/config.json 是例設定 → moneyOnly 的組鍵是 (android, core/money)",
              got7[0] is None and v7[0] is not None and tuple(v7[0]) == (_MCX_PLAT, M) and v7[1] is None, f"{got7} {g7.get('gkeys')}")

        # ── S3 第 8 列:設定讀不了時算組鍵這一步不擋、不印 ──
        two = {"platforms": {"a": {"profile": "kotlin-junit", "root": ".", "run_cmd": _MCX_APP_CMD}, "b": {"profile": "kotlin-junit", "root": ".", "run_cmd": _MCX_APP_CMD}}}
        for label, text, plat, none_cfg in (("設定檔是壞的 JSON", "{這不是 JSON", _MCX_PLAT, False),
                                            ("設定會讓載入丟 ValueError(兩個平台、沒寫預設平台)", _j.dumps(two), "a", True)):
            top8, proj8, kg8 = _mcc_cfg_tree("mcc-bad", text)
            tops.append(top8)
            env8 = m.Env(kg8)
            pre = _mc_quiet(m._guard_kill_cfg, env8)
            check(f"S3 ★前置★ {label}:引擎那一支載入時會往標準錯誤印字" + (",而且設定回 None" if none_cfg else ""),
                  bool(pre[2].strip()) and ((pre[0][1] is None) if none_cfg else (pre[0][1] is not None)), f"{pre[0][1] is None} {pre[2][:200]}")
            g8 = {"tests": [_mcc_tk("moneyOnly", plat=plat)], "live": [f"{_MCX_PLAN}.md"], "pdata": {"platforms": {}, "multiplatform": False, "default_platform": plat}}
            got8 = _mcc_try(f"S3 {label}時叫 _choice_gkeys", lambda env8=env8, g8=g8: _mc_quiet(m._choice_gkeys, env8, g8), default=("丟例外", "?", "?"))
            check(f"S3 {label} → _choice_gkeys 回 None(不擋)", got8[0] is None, str(got8)[:300])
            check(f"S3 {label} → 這一步沒有往標準錯誤或標準輸出印任何字", got8[1] == "" and got8[2] == "", f"out={got8[1]!r} err={got8[2]!r}")
            v8 = (g8.get("gkeys") or {}).get((plat, "moneyOnly")) or (None, "沒有這一項")
            check(f"S3 {label} → 守衛測試的組鍵是 ({plat}, 無)", v8[0] is not None and tuple(v8[0]) == (plat, None) and v8[1] is None, str(g8.get("gkeys")))

        # ── S3 第 9 列:開覆蓋、行 C 被 zeroIsRejected 與 checkoutOnly 守、checkoutOnly 沒經過(reach_done 那個呼叫點)──
        rooti, _fi, infoi = fx["s3i"]
        evi = _mcx_ev(rooti, 1, infoi)
        rei = _mcx_ev(rooti, 1, infoi, kind="reach")
        check("S3 ★前置★ 覆蓋量到 checkoutOnly 沒有經過這一行(覆蓋分類是沒有測試經過)", len(rei) == 1 and rei[0].get("reach") == "none", f"{rei}\n{tail('s3i')}")
        check("S3 有守衛測試被表拒絕的行 → 沒有 via 是 cov 的存活事件", bool(evi) and not any(e.get("via") == "cov" for e in evi), str(evi)[:400])
        check("S3 有守衛測試被表拒絕的行 → 判跑不出結果、reason 以「模組指令表:」開頭",
              len(evi) == 1 and evi[0].get("verdict") == "no_result" and str(evi[0].get("reason") or "").startswith(tag), str(evi)[:400])

        # ── S3 第 10 列:同上但這一行等抽查結果才判(_resolve 那個呼叫點)──
        rootj, _fj, infoj = fx["s3j"]
        evj = [_mcx_ev(rootj, n, infoj) for n in (1, 2)]
        rej = _ck_gov(rootj, kind="reach")
        check("S3 ★前置★ 開抽查、兩行的覆蓋分類都是沒有測試經過", len(rej) == 2 and all(e.get("reach") == "none" for e in rej), f"{rej}\n{tail('s3j')}")
        check("S3 開抽查(一行被抽到、另一行等抽查結果)→ 兩行都沒有依覆蓋判的存活事件",
              all(evj) and not any(e.get("via") == "cov" for es in evj for e in es), str(evj)[:500])
        check("S3 開抽查 → 兩行都判跑不出結果、原因以「模組指令表:」開頭",
              all(len(es) == 1 and es[0].get("verdict") == "no_result" and str(es[0].get("reason") or "").startswith(tag) for es in evj), str(evj)[:500])
        # 直接走 _resolve:手造一行等著抽查結果(deferred)、覆蓋分類是沒有測試經過、rows 裡有一列被表拒絕的預先錯誤列
        tkz, tkc = (_MCX_PLAT, "zeroIsRejected"), (_MCX_PLAT, "checkoutOnly")
        cfile = infoi.lines[0]["file"]
        why_z = f"{tag}平台 android 的測試 zeroIsRejected 在多個表內的模組各有一份、用的指令不同"
        pre_row = {"verdict": "error", "weak": False, "compile_error": False, "weak_why": [], "detail": why_z, "fail_excerpt": "", "pre": True}
        for label, rows0, order in (("有被表拒絕的預先錯誤列", {tkz: pre_row}, [tkz]), ("★對照★ 沒有被拒的測試", {}, [])):
            guard = {"tests": [_mcc_tk("zeroIsRejected"), _mcc_tk("checkoutOnly", s=2)], "live": [f"{_MCX_PLAN}.md"], "pdata": kpd, "kpdata": kpd,
                     "gkeys": {tkz: (None, why_z), tkc: ((_MCX_PLAT, C), None)}}
            kr, loc = _mcc_kr(m, guard, cfile, order, rows=rows0, plats={(_MCX_PLAT, C)},
                              cov={(_MCX_PLAT, C): {"cls": "none", "why": "", "keep": set(), "pass": set()}})
            kr.deferred = {loc}
            recs, saved = [], m._choice_record
            m._choice_record = lambda _rr, _h, extra, recs=recs: recs.append(extra) or True
            try:
                _mcc_try(f"S3 直接叫 _resolve({label})", kr._resolve)
            finally:
                m._choice_record = saved
            if rows0:
                check("S3 等抽查結果的行(_resolve 呼叫點)有被表拒絕的預先錯誤列 → 沒有依覆蓋判的存活事件", bool(recs) and not any(e.get("via") == "cov" for e in recs),
                      str(recs)[:400])
                check("S3 同上 → 判跑不出結果、原因以「模組指令表:」開頭",
                      len(recs) == 1 and recs[0].get("verdict") == "no_result" and str(recs[0].get("reason") or "").startswith(tag), str(recs)[:400])
            else:
                check("S3 ★對照★ _resolve 呼叫點、這一行沒有被拒的測試 → 照舊記一筆依覆蓋判的存活(via cov)",
                      len(recs) == 1 and recs[0].get("verdict") == "survived" and recs[0].get("via") == "cov", str(recs)[:400])

        # ── S3 第 11 列 ★對照★:行 C 只被 checkoutOnly、checkoutTwo 守,兩支都沒經過 ──
        rootk, _fk, infok = fx["s3k"]
        evk = _mcx_ev(rootk, 1, infok)
        check("S3 ★對照★ 沒有被拒的測試、兩支都沒經過這一行 → 照舊記一筆依覆蓋判的存活(via 是 cov)",
              len(evk) == 1 and evk[0].get("verdict") == "survived" and evk[0].get("via") == "cov", f"{evk}\n{tail('s3k')}")
        check("S3 ★對照★ 那一筆的 modules 是 [[feature/checkout/impl, H(feature/checkout/impl)]]", len(evk) == 1 and evk[0].get("modules") == [[C, hc]],
              f"{(evk or [{}])[-1].get('modules')} 預期 {[[C, hc]]}")
    finally:
        for x in fx.values():
            _mcx_cleanup(*x)
        _mc_cleanup(*tops)
    print("  ✓ t_choice_kill_module_cmd")


# ───────────── 選擇點與人裁依模組換指令(Projects/選擇點與人裁依模組換指令_計劃)S8、S9、S12:引擎與共用查法這一層 ─────────────
# 例設定(計劃〈預期值表〉開頭)用 _mc_ 的標籤式假指令表達:平台 android 的 run_cmd 是 app 標籤,表三列 core/money → money、
# feature/checkout/impl → checkout、feature/cart → cart;lib/extra 有建置檔但沒列進表。zeroIsRejected 在 core/money 與 feature/checkout/impl 各一份。
_MCB_BUILDS = ("app", "core/money", "feature/checkout/impl", "feature/cart", "lib/extra")
_MCB_TESTS = {"app/src/test/kotlin/AppTest.kt": ("appOnly", "appTwo"),
              "core/money/src/test/kotlin/MoneyTest.kt": ("moneyOnly", "moneyTwo", "zeroIsRejected"),
              "feature/checkout/impl/src/test/kotlin/CheckoutTest.kt": ("checkoutOnly", "checkoutTwo", "zeroIsRejected"),
              "feature/cart/src/test/kotlin/CartTest.kt": ("cartOnly", "cartTwo"),
              "lib/extra/src/test/kotlin/ExtraTest.kt": ("extraOnly",)}
_MCB_CART_KT = "feature/cart/src/main/kotlin/Cart.kt"
_MCB_LIB2_KT = "lib2/src/main/kotlin/Lib2.kt"
_MCB_DIRS = {"app": "app", "money": "core/money", "checkout": "feature/checkout/impl", "cart": "feature/cart", "other2": "lib2"}
_MCB_PROD = {"app": _MC_APP_KT, "money": _MC_MONEY_KT, "cart": _MCB_CART_KT, "other2": _MCB_LIB2_KT}
_MCB_ANDROID_TAGS = ("app", "money", "checkout", "cart")
_MCB_WARN = "有未提交變更"
# 假的測試指令(_MC_RUNNER 的加長版,那一份不動):python3 run.py <標籤> <測試名>。除了在 CTL/log 記「標籤 測試名」,另外
# ①在 CTL/cwd 記「標籤<TAB>測試名<TAB>工作目錄」(判斷這次呼叫跑在哪一棵隔離樹裡);②在工作目錄的 <模組資料夾>/build/ 留一支產物檔
# (沒有版控,模擬建置產物);③標籤列在 CTL/DIRTY 裡時,把工作目錄裡有版控的 prod.py 改掉一次(模擬還原沒成功,樹變髒)。
_MCB_RUNNER = '''import os
import sys
CTL = %r
DIRS = %r
PROD = %r
tag = sys.argv[1] if len(sys.argv) > 1 else ""
name = sys.argv[2] if len(sys.argv) > 2 else ""
cwd = os.path.realpath(os.getcwd())
with open(os.path.join(CTL, "log"), "a", encoding="utf-8") as fh:
    fh.write(tag + " " + name + "\\n")
with open(os.path.join(CTL, "cwd"), "a", encoding="utf-8") as fh:
    fh.write(tag + "\\t" + name + "\\t" + cwd + "\\n")


def on(flag):
    p = os.path.join(CTL, flag)
    return os.path.exists(p) and tag in open(p, encoding="utf-8").read().split()


print("ARGS", tag, name)
out = os.path.join(DIRS.get(tag, "."), "build")
os.makedirs(out, exist_ok=True)
with open(os.path.join(out, "lumos-fake-" + tag + ".txt"), "w", encoding="utf-8") as fh:
    fh.write(name + "\\n")
mark = os.path.join(CTL, "dirtied")
if on("DIRTY") and os.path.exists("prod.py") and not os.path.exists(mark):
    with open("prod.py", "a", encoding="utf-8") as fh:
        fh.write("# dirty\\n")
    with open(mark, "w", encoding="utf-8") as fh:
        fh.write(cwd)
p = PROD.get(tag)
broken = bool(p) and os.path.exists(p) and "BROKEN" in open(p, encoding="utf-8").read()
if on("FAIL") or broken:
    print(name, "> AssertionError: expected")
    sys.exit(1)
print("BUILD SUCCESSFUL")
'''


def _mcb_table():
    return {"core/money": _mc_cmd("money"), "feature/checkout/impl": _mc_cmd("checkout"), "feature/cart": _mc_cmd("cart")}


def _mcb_cfg(table=None, two=None):
    """例設定(標籤式假指令);table 給 _MC_NONE 是沒寫表。two 給另一個 repo 的路徑就多一個平台 android2(沒有表、平台根在那個 repo)。"""
    plats = _mc_cfg(table=_mcb_table() if table is None else table, run_cmd=_mc_cmd("app"))["platforms"]
    if two is None:
        return {"platforms": plats}
    return {"default_platform": "android", "platforms": {**plats, "android2": {"profile": "kotlin-junit", "root": str(two), "run_cmd": _mc_cmd("other2")}}}


def _mcb_repo(tag, two=False):
    """例設定的 git 專案(_mc_repo 造好之後換上會記工作目錄的假指令)→ (專案根, 圖譜, 控制資料夾, 第二個 repo 或 None)。
    two=True 時在旁邊另造一個獨立的 git repo(proj2:模組 lib2、測試 otherOnly),設定多一個平台 android2 指到它。"""
    proj, kg, ctl = _mc_repo(cfg=_mcb_cfg(two="../proj2" if two else None), tests=_MCB_TESTS, builds=_MCB_BUILDS, tag=tag)
    runner = _MCB_RUNNER % (str(ctl), _MCB_DIRS, _MCB_PROD)
    (proj / "run.py").write_text(runner, encoding="utf-8")
    (proj / _MCB_CART_KT).parent.mkdir(parents=True, exist_ok=True)
    (proj / _MCB_CART_KT).write_text("val CART = 3 >= 2\n", encoding="utf-8")
    _mc_kill_note(proj, kg, [_mc_recipe()])   # 引擎要先找得到 Systems/Limit 這篇筆記(連同上面兩支檔一起提交)
    proj2 = None
    if two:
        proj2 = proj.parent / "proj2"
        proj2.mkdir()
        _kr_init_repo(proj2)
        _mc_tree(proj2, builds=("lib2",), tests={"lib2/src/test/kotlin/Lib2Test.kt": ("otherOnly",)})
        (proj2 / "run.py").write_text(runner, encoding="utf-8")
        (proj2 / _MCB_LIB2_KT).parent.mkdir(parents=True, exist_ok=True)
        (proj2 / _MCB_LIB2_KT).write_text("val LIB = 5 >= 4\n", encoding="utf-8")
        _kr_commit(proj2, "base")
    return proj, kg, ctl, proj2


def _mcb_recipes(*names):
    """臨時配方:每個測試名一條(壞法改那個模組的正式碼;otherOnly 那一條平台是 android2、檔在第二個 repo)。"""
    spec = {"appOnly": (_MC_APP_KT, "1 >= 0", "1 > 0 /*BROKEN*/"), "moneyOnly": (_MC_MONEY_KT, "100 >= 99", "100 > 99 /*BROKEN*/"),
            "moneyTwo": (_MC_MONEY_KT, "FEE = 7", "FEE = 8 /*BROKEN*/"), "zeroIsRejected": (_MC_MONEY_KT, "FEE = 7", "FEE = 8 /*BROKEN*/"),
            "cartOnly": (_MCB_CART_KT, "3 >= 2", "3 > 2 /*BROKEN*/"), "otherOnly": (_MCB_LIB2_KT, "5 >= 4", "5 > 4 /*BROKEN*/")}
    return [_mc_recipe(test=n, file=spec[n][0], old=spec[n][1], new=spec[n][2], **({"platform": "android2"} if n == "otherOnly" else {})) for n in names]


def _mcb_wt_list(repo):
    """git worktree list → 主工作目錄以外還登記著的工作樹路徑(解析過的絕對路徑)。"""
    import os
    main = os.path.realpath(str(repo))
    out = _kr_git(repo, "worktree", "list", "--porcelain").stdout
    paths = [os.path.realpath(ln[len("worktree "):]) for ln in out.splitlines() if ln.startswith("worktree ")]
    return [p for p in paths if p != main]


def _mcb_calls(ctl):
    """假腳本記到的每一次呼叫 → [(標籤, 測試名, 工作目錄)]。"""
    p = ctl / "cwd"
    return [tuple(ln.split("\t")) for ln in p.read_text(encoding="utf-8").splitlines() if ln.count("\t") == 2] if p.exists() else []


class _McbSpy:
    """探針(with 區塊,離開時一定還原):換掉 m._isolated_worktree 與 m._dirty_non_bookkeeping。
    隔離工作樹:照原本的開與收,只多記事件——開好的那一刻記 ("open", 樹路徑)、收完之後記 ("close", 樹路徑);每個事件另記當下各 repo 的
    git worktree list(主工作目錄以外的)與假腳本到當下為止被叫過的標籤;開的事件再記是對哪個 repo 開的、樹的 HEAD。
    簿記判法:dirty 不給就照原本的跑、只記(路徑, 有沒有帶 untracked, 回傳, 當下已有幾個開收事件, 當下假腳本已被叫過幾次);給了就是 dirty(探針, 解析過的路徑, 叫原本那支的函式) → 回傳值
    (依傳入的路徑分流,不靠第幾次呼叫;計劃〈共用工作樹〉寫法)。"""

    def __init__(self, m, ctl, repos, dirty=None):
        import os
        self.m, self.ctl, self.dirty = m, ctl, dirty
        self.repos = [os.path.realpath(str(r)) for r in repos]
        self.events, self.dirty_calls = [], []

    def __enter__(self):
        self._keep = (self.m._isolated_worktree, self.m._dirty_non_bookkeeping)
        self.m._isolated_worktree, self.m._dirty_non_bookkeeping = self._wt, self._dnb
        return self

    def __exit__(self, *exc):
        self.m._isolated_worktree, self.m._dirty_non_bookkeeping = self._keep
        return False

    def _event(self, kind, path, **more):
        self.events.append({"kind": kind, "path": path, "lists": {r: _mcb_wt_list(r) for r in self.repos},
                            "tags": [ln.split(" ")[0] for ln in _mc_log(self.ctl)], **more})

    def _wt(self, *a, **k):
        import contextlib
        import os
        inner = self._keep[0](*a, **k)
        where = os.path.realpath(str(a[0] if a else k.get("where")))

        @contextlib.contextmanager
        def _cm():
            path = None
            try:
                with inner as iw:
                    if iw.ok:
                        path = os.path.realpath(iw.path)
                        self._event("open", path, where=where, head=_kr_git(path, "rev-parse", "HEAD").stdout.strip())
                    yield iw
            finally:
                if path is not None:
                    self._event("close", path)
        return _cm()

    def _dnb(self, rr, *a, **k):
        import os
        rp = os.path.realpath(str(rr))

        def real():
            return self._keep[1](rr, *a, **k)
        got = real() if self.dirty is None else self.dirty(self, rp, real)
        self.dirty_calls.append({"path": rp, "untracked": bool(a[0] if a else k.get("untracked", False)), "got": got, "at": len(self.events),
                                 "ran": len(_mc_log(self.ctl))})
        return got

    @property
    def opens(self):
        return [e for e in self.events if e["kind"] == "open"]

    @property
    def trees(self):
        return [e["path"] for e in self.opens]

    @property
    def order(self):
        return [(e["kind"], e["path"]) for e in self.events]


def _mcb_new(tag, scs, two=False):
    """開一個全新的場景(專案)並登記進 scs(測試結尾統一清)。"""
    import os
    import types
    proj, kg, ctl, proj2 = _mcb_repo(tag, two)
    sc = types.SimpleNamespace(proj=proj, kg=kg, ctl=ctl, proj2=proj2, top=proj.parent, repos=[proj] + ([proj2] if two else []),
                               P=os.path.realpath(str(proj)), P2=os.path.realpath(str(proj2)) if two else "")
    scs.append(sc)
    return sc


def _mcb_go(m, sc, names, dirty=None, as_json=False, **kw):
    """在場景裡直接叫引擎跑這幾條臨時配方(帶探針)。結果掛回場景:rc、out(as_json 時是結果列)、err、exc(引擎丟出來的例外文字,沒有是空字串)、
    spy(探針)、calls(假腳本的呼叫)、left(引擎回來之後各 repo 還登記著的工作樹)。t 是「開過的樹路徑」後面補三個 None(取第幾棵時不用先量長度)。"""
    with _McbSpy(m, sc.ctl, sc.repos, dirty) as spy:
        sc.spy, sc.exc = spy, ""
        try:
            fn = _mc_gk_json if as_json else _mc_gk
            sc.rc, sc.out, sc.err = fn(m, sc.kg, recipes_override=_mcb_recipes(*names), **kw)
        except Exception as ex:   # 引擎不該丟例外的場景由各自的前置斷言把這段文字印出來
            sc.rc, sc.out, sc.err, sc.exc = None, ([] if as_json else ""), "", f"{type(ex).__name__}: {ex}"
    sc.calls = _mcb_calls(sc.ctl)
    sc.left = [p for r in sc.repos for p in _mcb_wt_list(r)]
    sc.t = [*spy.trees, None, None, None]
    _mc_kill_log(sc.kg, clear=True)
    return sc


def _mcb_cwds(sc, *tags):
    """這幾個標籤的假腳本呼叫跑在哪些工作目錄(集合)。"""
    return {c[2] for c in sc.calls if c[0] in tags}


def _mcb_tags(sc):
    return {c[0] for c in sc.calls}


def _mcb_dump(sc):
    """斷言失敗時印的現場(樹路徑縮寫成 T1、T2…):例外、開收的先後、假腳本的呼叫、留下的樹、簿記判法被叫的紀錄。"""
    short = {t: f"T{i + 1}" for i, t in enumerate(dict.fromkeys(sc.spy.trees))}

    def nm(p):
        return short.get(p, {sc.P: "專案", sc.P2: "第二個repo"}.get(p, p))
    return (f"exc={sc.exc!r} rc={sc.rc} 開收={[k + ':' + nm(p) for k, p in sc.spy.order]} 呼叫={[c[0] + ':' + c[1] + '@' + nm(c[2]) for c in sc.calls]} "
            f"留下={[nm(p) for p in sc.left]} 簿記判法={[(nm(d['path']), d['untracked'], d['got']) for d in sc.spy.dirty_calls]} err={str(sc.err)[-200:]!r}")


def _mcb_drop(scs):
    """測試結尾:收掉各場景還登記著的隔離工作樹(--keep-worktree 那一列刻意留的、與沒實作好時漏收的)連同它的暫存資料夾,再刪場景。"""
    import os
    for sc in scs:
        for repo in sc.repos:
            for p in _mcb_wt_list(repo):
                _kr_git(repo, "worktree", "remove", "--force", p)
                parent = os.path.dirname(p)
                if os.path.basename(parent).startswith("lumos-kill-"):   # 只刪引擎建的暫存資料夾
                    _ksp_sh.rmtree(parent, ignore_errors=True)
            _kr_git(repo, "worktree", "prune")
        _mc_cleanup(sc.top)


def _mcb_s12_share(m, scs):
    """預期值表 603、604、605 三列:同平台三組共用一棵;樹髒了另開;簿記判法回查不到另開、兩種呼叫依路徑分流。"""
    import os
    three = ("appOnly", "moneyOnly", "cartOnly")
    sc = _mcb_go(m, _mcb_new("mcb12a", scs), three)
    check("S12 ★前置★ 例設定、臨時配方三條 → 引擎沒丟例外,真的分成三組各用自己的指令跑(假腳本收到 app、money、cart 三種標籤)",
          not sc.exc and _mcb_tags(sc) == {"app", "money", "cart"}, _mcb_dump(sc))
    check("S12 同一個平台三個組 → 隔離工作樹只開了一棵", len(sc.spy.trees) == 1, _mcb_dump(sc))
    check("S12 三組(app、money、cart)的假腳本呼叫都在同一個樹路徑底下,就是開的那一棵",
          _mcb_tags(sc) == {"app", "money", "cart"} and {c[2] for c in sc.calls} == set(sc.spy.trees) and len(sc.spy.trees) == 1, _mcb_dump(sc))
    check("S12 引擎回來之後那棵樹已經收掉(git worktree list 只剩主工作目錄、樹的資料夾不在、最後一個事件是收)",
          bool(sc.spy.trees) and sc.left == [] and not any(os.path.exists(t) for t in sc.spy.trees) and sc.spy.order[-1][0] == "close", _mcb_dump(sc))

    # 第一組跑的時候假腳本把樹裡有版控的 prod.py 改掉(模擬還原沒成功):第二組不能沿用
    sc = _mcb_new("mcb12b", scs)
    _mc_flag(sc.ctl, "DIRTY", "app")
    _mcb_go(m, sc, three)
    mark = sc.ctl / "dirtied"
    seen = [d for d in sc.spy.dirty_calls if d["path"] == sc.t[0]]
    check("S12 ★前置★ 第一組跑的時候,第一棵樹裡有版控的檔真的被改掉了(假腳本留了記號、記的就是第一棵樹)",
          not sc.exc and mark.exists() and mark.read_text(encoding="utf-8") == sc.t[0], _mcb_dump(sc))
    check("S12 乾淨與否用 _dirty_non_bookkeeping 判:它對第一棵樹的路徑被叫過、回的清單含被改掉的 prod.py",
          bool(seen) and all(isinstance(d["got"], list) and "prod.py" in d["got"] for d in seen), _mcb_dump(sc))
    check("S12 樹被改髒 → 第二組用的是另一棵新開的樹", sc.t[1] is not None and sc.t[1] != sc.t[0] and _mcb_cwds(sc, "money") == {sc.t[1]}, _mcb_dump(sc))
    check("S12 樹被改髒 → 前一棵已收掉(第二棵開好的那一刻 git worktree list 看不到第一棵)",
          len(sc.spy.opens) >= 2 and sc.t[0] not in sc.spy.opens[1]["lists"][sc.P] and sc.spy.order[:3] == [("open", sc.t[0]), ("close", sc.t[0]), ("open", sc.t[1])],
          _mcb_dump(sc))
    check("S12 樹被改髒 → 第三組沿用第二組那一棵(乾淨),總共開了兩棵", len(sc.spy.trees) == 2 and _mcb_cwds(sc, "cart") == {sc.t[1]}, _mcb_dump(sc))
    check("S12 樹被改髒 → 引擎回來之後沒有留下任何一棵", len(sc.spy.trees) >= 2 and sc.left == [] and not any(os.path.exists(t) for t in sc.spy.trees), _mcb_dump(sc))

    # 簿記判法換成依路徑分流的替身:平台根回空清單、第一棵樹回 None、其餘回空清單。平台根實際上有一支沒被追蹤的檔(現在的寫法會印警告)
    sc = _mcb_new("mcb12c", scs)
    (sc.proj / "untracked.txt").write_text("x\n", encoding="utf-8")

    def route(spy, rp, _real):
        return None if spy.trees and rp == spy.trees[0] else []
    _mcb_go(m, sc, three, dirty=route)
    root_calls = [d for d in sc.spy.dirty_calls if d["path"] == sc.P]
    tree_calls = [d for d in sc.spy.dirty_calls if d["path"] in sc.spy.trees]
    check("S12 ★前置★ 替身場景:引擎沒丟例外、三組都有跑", not sc.exc and _mcb_tags(sc) == {"app", "money", "cart"}, _mcb_dump(sc))
    check("S12 替身對平台根回空清單 → 沒有印未提交警告(平台根實際上有沒被追蹤的檔:警告是照替身的回傳決定的)",
          not sc.exc and _MCB_WARN not in str(sc.out) + str(sc.err), f"{sc.out} {_mcb_dump(sc)}")
    check("S12 對平台根的那一種呼叫:只叫一次、帶 untracked=True、在開第一棵樹之前",
          len(root_calls) == 1 and root_calls[0]["untracked"] is True and root_calls[0]["at"] == 0 and root_calls[0]["ran"] == 0, _mcb_dump(sc))
    check("S12 對樹的路徑的那一種呼叫:有叫、都不帶 untracked,而且第一組開跑前沒有對樹叫過(第一組只有對平台根那一種)",
          bool(tree_calls) and all(d["untracked"] is False and d["at"] >= 1 and d["ran"] > 0 for d in tree_calls), _mcb_dump(sc))
    check("S12 替身對第一棵樹回 None(查不到)→ 當不乾淨:第二組用的是另一棵新開的樹",
          sc.t[1] is not None and sc.t[1] != sc.t[0] and _mcb_cwds(sc, "money") == {sc.t[1]} and _mcb_cwds(sc, "app") == {sc.t[0]}, _mcb_dump(sc))
    check("S12 替身對其餘路徑回空清單 → 第三組沿用第二組那一棵;總共開了兩棵", len(sc.spy.trees) == 2 and _mcb_cwds(sc, "cart") == {sc.t[1]}, _mcb_dump(sc))


def _mcb_s12_head_keep_stop(m, scs):
    """預期值表 606、607、608 三列:起點提交變了另開;--keep-worktree 每個平台留一棵;中途喊停或丟例外不留樹。"""
    import os
    import subprocess
    three = ("appOnly", "moneyOnly", "cartOnly")
    # 取起點提交的那一步(引擎對平台根問 git rev-parse HEAD)換成替身:假腳本還沒被叫過(第一組開跑前)回舊的提交,之後照真的回(新的提交)
    sc = _mcb_new("mcb12d", scs)
    head_a = _kr_git(sc.proj, "rev-parse", "HEAD").stdout.strip()
    (sc.proj / "bump.txt").write_text("b\n", encoding="utf-8")
    _kr_commit(sc.proj, "bump")
    head_b = _kr_git(sc.proj, "rev-parse", "HEAD").stdout.strip()
    keep_run, hits = subprocess.run, []

    def fake_run(cmd, *a, **k):
        if isinstance(cmd, (list, tuple)) and [str(x) for x in cmd[-2:]] == ["rev-parse", "HEAD"] and not _mc_log(sc.ctl):
            where = cmd[list(cmd).index("-C") + 1] if "-C" in cmd else (k.get("cwd") or "")
            if where and os.path.realpath(str(where)) == sc.P:
                hits.append(1)
                text = k.get("text") or k.get("universal_newlines") or k.get("encoding") or k.get("errors")
                return subprocess.CompletedProcess(cmd, 0, head_a + "\n" if text else (head_a + "\n").encode(), "" if text else b"")
        return keep_run(cmd, *a, **k)
    subprocess.run = fake_run
    try:
        _mcb_go(m, sc, three)
    finally:
        subprocess.run = keep_run
    heads = [e["head"] for e in sc.spy.opens] + [None, None]
    check("S12 ★前置★ 兩個提交不同、取起點提交的替身真的被問到、第一棵樹的起點是舊的那個提交;三組都有跑",
          not sc.exc and head_a and head_b and head_a != head_b and bool(hits) and heads[0] == head_a and _mcb_tags(sc) == {"app", "money", "cart"},
          f"hits={len(hits)} heads={heads} a={head_a} b={head_b} {_mcb_dump(sc)}")
    check("S12 第二組取到的起點提交變了 → 第二組用的是另一棵新開的樹、起點是新的那個提交",
          sc.t[1] is not None and sc.t[1] != sc.t[0] and _mcb_cwds(sc, "money") == {sc.t[1]} and heads[1] == head_b, f"heads={heads} {_mcb_dump(sc)}")
    check("S12 起點提交變了 → 第三組沿用第二組那一棵(起點相同),總共開了兩棵", len(sc.spy.trees) == 2 and _mcb_cwds(sc, "cart") == {sc.t[1]}, _mcb_dump(sc))
    check("S12 起點提交變了 → 前一棵已收掉(第二棵開好的那一刻看不到第一棵;引擎回來之後一棵都不剩)",
          len(sc.spy.opens) >= 2 and sc.t[0] not in sc.spy.opens[1]["lists"][sc.P] and sc.left == [], _mcb_dump(sc))

    # --keep-worktree(參數 keep_worktree=True)
    sc = _mcb_go(m, _mcb_new("mcb12e", scs), three, keep_worktree=True)
    kept = sc.left[0] if sc.left else ""
    check("S12 ★前置★ --keep-worktree 場景:引擎沒丟例外、三組都有跑", not sc.exc and _mcb_tags(sc) == {"app", "money", "cart"}, _mcb_dump(sc))
    check("S12 --keep-worktree → 引擎回來之後留下一棵樹(不是三棵),就是這個平台開的那一棵",
          len(sc.left) == 1 and sc.spy.trees == sc.left and os.path.isdir(kept), _mcb_dump(sc))
    check("S12 --keep-worktree → 「現場保留」那一行印一次", str(sc.out).count("(--keep-worktree) 現場保留") == 1, str(sc.out))
    check("S12 --keep-worktree → 那棵樹的暫存資料夾裡有保留標記",
          bool(kept) and os.path.exists(os.path.join(os.path.dirname(kept), m._ISOLATED_WT_KEEP_MARK)), _mcb_dump(sc))
    prods = {tag: os.path.exists(os.path.join(kept, _MCB_DIRS[tag], "build", f"lumos-fake-{tag}.txt")) for tag in ("app", "money", "cart")} if kept else {}
    check("S12 --keep-worktree → 留下的樹裡同時有 app、core/money、feature/cart 三個模組的假腳本產物", bool(prods) and all(prods.values()), f"{prods} {_mcb_dump(sc)}")

    # 第二組(money 那一組有兩條配方)跑到一半喊停:逐列回呼收到 moneyOnly 那一列就立旗、should_stop 回真(既有測試讓引擎停下的寫法)
    four = ("appOnly", "moneyOnly", "moneyTwo", "cartOnly")
    flag = [False]

    def row_stop(row):
        if "moneyOnly" in str(row.get("test")):
            flag[0] = True
    sc = _mcb_go(m, _mcb_new("mcb12f", scs), four, on_row=row_stop, should_stop=lambda: flag[0])
    ran = {(c[0], c[1]) for c in sc.calls}
    check("S12 ★前置★ 停在第二組中途:money 那一組的 moneyOnly 跑過、同組的 moneyTwo 與後面的 cart 那一組都沒跑",
          not sc.exc and flag[0] and ("money", "moneyOnly") in ran and "cart" not in _mcb_tags(sc) and not any(c[1] == "moneyTwo" for c in sc.calls), _mcb_dump(sc))
    check("S12 第二組跑到一半逐列回呼喊停 → 引擎回來之後沒有留下任何一棵樹(git worktree list 只有主工作目錄)",
          bool(sc.spy.trees) and sc.left == [] and not any(os.path.exists(t) for t in sc.spy.trees)
          and sorted(p for k, p in sc.spy.order if k == "close") == sorted(sc.spy.trees), _mcb_dump(sc))

    def row_boom(row):
        if "moneyOnly" in str(row.get("test")):
            raise RuntimeError("mcb 丟例外")
    sc = _mcb_go(m, _mcb_new("mcb12g", scs), four, on_row=row_boom)
    check("S12 ★前置★ 第二組跑到一半逐列回呼丟例外:例外真的穿出引擎、money 那一組跑過、cart 那一組沒跑",
          "mcb 丟例外" in sc.exc and "money" in _mcb_tags(sc) and "cart" not in _mcb_tags(sc), _mcb_dump(sc))
    check("S12 走訪中途丟例外 → 沒有留下沒收的樹", bool(sc.spy.trees) and sc.left == [] and not any(os.path.exists(t) for t in sc.spy.trees), _mcb_dump(sc))


def _mcb_s12_two_platforms(m, scs):
    """預期值表 609、610、611 三列:沒用到樹的組是最後一個組也要收;平台之間不共用;平台交錯時先開的那棵留到它的最後一個組。"""
    # android 的最後一個組是同名那一組(不用樹),接著才輪到 android2
    sc = _mcb_go(m, _mcb_new("mcb12h", scs, two=True), ("moneyOnly", "cartOnly", "zeroIsRejected", "otherOnly"), as_json=True)
    rows = sc.out if isinstance(sc.out, list) else []
    a_opens = [e for e in sc.spy.opens if e["where"] == sc.P]
    b_opens = [e for e in sc.spy.opens if e["where"] == sc.P2]
    check("S12 ★前置★ 兩個平台兩個 repo:引擎沒丟例外,money、cart、other2 三條指令都有跑,android2 的樹開在第二個 repo",
          not sc.exc and {"money", "cart", "other2"} <= _mcb_tags(sc) and len(b_opens) == 1, _mcb_dump(sc))
    check("S12 android 兩個用樹的組(money、cart)只開一棵樹",
          len(a_opens) == 1 and _mcb_cwds(sc, "money") == _mcb_cwds(sc, "cart") == {a_opens[0]["path"]}, _mcb_dump(sc))
    z = [r for r in rows if r.get("test") == "zeroIsRejected"]
    check("S12 同名那一條記一列錯誤(說明以「模組指令表:」開頭)、沒有為它跑任何指令",
          len(z) == 1 and z[0].get("verdict") == "error" and str(z[0].get("detail", "")).startswith("模組指令表:")
          and not any(c[1] == "zeroIsRejected" for c in sc.calls), f"{rows} {_mcb_dump(sc)}")
    check("S12 同名組(不用樹)是 android 的最後一個組 → android2 的樹開起來的那一刻,android 的樹已經收掉(git worktree list 看不到)",
          len(a_opens) == 1 and len(b_opens) == 1 and b_opens[0]["lists"][sc.P] == []
          and sc.spy.order.index(("close", a_opens[0]["path"])) < sc.spy.order.index(("open", b_opens[0]["path"])), _mcb_dump(sc))
    check("S12 引擎回來之後兩個 repo 都沒有留下樹", bool(sc.spy.trees) and sc.left == [], _mcb_dump(sc))

    # 兩個平台各一條
    sc = _mcb_go(m, _mcb_new("mcb12i", scs, two=True), ("moneyOnly", "otherOnly"))
    op = [*sc.spy.opens, {}, {}]
    check("S12 ★前置★ 兩個平台各一條:引擎沒丟例外、兩邊都有跑", not sc.exc and "other2" in _mcb_tags(sc) and bool(_mcb_tags(sc) & set(_MCB_ANDROID_TAGS)), _mcb_dump(sc))
    check("S12 兩個平台各一條 → 開了兩棵樹,各在自己的平台根所在 repo 底下(開好的那一刻登記在各自 repo 的 git worktree list)",
          len(sc.spy.trees) == 2 and op[0].get("where") == sc.P and sc.t[0] in op[0]["lists"][sc.P] and sc.t[0] not in op[0]["lists"][sc.P2]
          and op[1].get("where") == sc.P2 and sc.t[1] in op[1]["lists"][sc.P2] and sc.t[1] not in op[1]["lists"][sc.P], _mcb_dump(sc))
    check("S12 沒有一棵被兩個平台用到(android 的呼叫只在第一棵、android2 的只在第二棵)",
          len(sc.spy.trees) == 2 and _mcb_cwds(sc, *_MCB_ANDROID_TAGS) == {sc.t[0]} and _mcb_cwds(sc, "other2") == {sc.t[1]}, _mcb_dump(sc))
    check("S12 android 的樹收掉之後才開 android2 的;引擎回來之後都收掉",
          sc.spy.order == [("open", sc.t[0]), ("close", sc.t[0]), ("open", sc.t[1]), ("close", sc.t[1])] and sc.left == [], _mcb_dump(sc))

    # 平台交錯:android(app)→ android2 → android(money)
    sc = _mcb_go(m, _mcb_new("mcb12j", scs, two=True), ("appOnly", "otherOnly", "moneyOnly"))
    op = [*sc.spy.opens, {}, {}]
    closes = {e["path"]: e for e in sc.spy.events if e["kind"] == "close"}
    check("S12 ★前置★ 平台交錯:引擎沒丟例外,app、other2、money 三條指令都有跑,而且順序是 app → other2 → money",
          not sc.exc and _mcb_tags(sc) == {"app", "other2", "money"}
          and [t for i, t in enumerate(c[0] for c in sc.calls) if i == 0 or t != sc.calls[i - 1][0]] == ["app", "other2", "money"], _mcb_dump(sc))
    check("S12 平台交錯 → 總共開兩棵樹(android 一棵、android2 一棵)",
          len(sc.spy.trees) == 2 and op[0].get("where") == sc.P and op[1].get("where") == sc.P2, _mcb_dump(sc))
    check("S12 平台交錯 → android2 那一組在跑的時候 android 的樹還開著(android2 的樹開好的那一刻,android 的樹還登記著:同時兩棵)",
          len(sc.spy.trees) == 2 and op[1].get("where") == sc.P2 and op[1]["lists"][sc.P] == [sc.t[0]] and op[1]["lists"][sc.P2] == [sc.t[1]], _mcb_dump(sc))
    check("S12 平台交錯 → android2 的樹在它那一組跑完就收(收的當下 money 那一組還沒開跑,而且比 android 的樹早收)",
          sc.t[1] in closes and "other2" in closes[sc.t[1]]["tags"] and "money" not in closes[sc.t[1]]["tags"] and "money" in _mcb_tags(sc)
          and sc.t[0] in closes and sc.spy.order.index(("close", sc.t[1])) < sc.spy.order.index(("close", sc.t[0])), _mcb_dump(sc))
    check("S12 平台交錯 → appOnly 與 moneyOnly 兩組的假腳本呼叫在同一個樹路徑底下",
          bool(sc.t[0]) and _mcb_cwds(sc, "app") == _mcb_cwds(sc, "money") == {sc.t[0]}, _mcb_dump(sc))
    check("S12 平台交錯 → 引擎回來之後兩個 repo 都沒有留下樹", bool(sc.spy.trees) and sc.left == [], _mcb_dump(sc))


def t_guard_kill_shared_tree():
    """[選擇點與人裁依模組換指令 S12] 同一次引擎呼叫(cmd_guard_kill 帶臨時配方)裡,同一個平台、起點提交相同而且樹乾淨的各組依序共用一棵隔離工作樹、
    只換指令;樹在那個平台最後一個組跑完時收(最後一個組沒用到樹也一樣);乾淨與否用 _dirty_non_bookkeeping 判,回非空清單、回 None 或起點提交變了
    就收掉舊樹另開;平台交錯時先開的那棵留到它的最後一個組;--keep-worktree 每個平台留一棵;中途喊停或丟例外不留樹;不同平台不共用。
    判準來源:計劃〈共用工作樹〉寫法各條與〈預期值表〉S12 九列。觀察手段:包一層的 _isolated_worktree(記開與收的先後、當下的 git worktree list)、
    假腳本記到的工作目錄、引擎回來之後的 git worktree list;_dirty_non_bookkeeping 的替身依傳入路徑分流。
    應抓到的錯:臨時配方不分組或每組各開一棵、樹髒了或起點變了還沿用、把「查不到」當乾淨、未提交警告那一次呼叫被當成樹的乾淨檢查、
    不用樹的最後一組沒把樹收掉(拖到整次結束才收)、平台交錯時提早收或共用別的平台的樹、喊停或例外時漏收、--keep-worktree 仍然每組留一棵。"""
    m = _load_lumos_module()
    scs = []
    try:
        _mcb_s12_share(m, scs)
        _mcb_s12_head_keep_stop(m, scs)
        _mcb_s12_two_platforms(m, scs)
    finally:
        _mcb_drop(scs)
    print("  ✓ t_guard_kill_shared_tree")


def t_guard_kill_dirty_gov_only():
    """[選擇點與人裁依模組換指令 S9] 殺傷力驗證的「有未提交變更」警告改用既有的簿記判法(_dirty_non_bookkeeping(平台根, untracked=True)):
    平台根所在 repo 沒提交的只有簿記檔(治理帳、用量帳、代碼審留痕資料夾)時不印;還有別的檔(含沒被追蹤的)照印、句子不變;
    它回查不到(None)時不印。對照:留痕資料夾的上層整個沒被追蹤時 git 只回上層那一行、對不上簿記清單,警告照印(既有函式的限制)。
    判準來源:計劃〈問題單 13 點處置〉只有簿記檔改過那一段與〈預期值表〉S9 五列;固定件的路徑照主程式的 _BOOKKEEPING_FILES、_BOOKKEEPING_DIRS。
    應抓到的錯:仍然自己跑 git status 讀原文(只有治理帳改過也警告)、只扣治理帳一支、沒被追蹤的檔不算了、回 None 時當成有變更、警告句子被改。"""
    import os
    m = _load_lumos_module()
    tops = []
    sent = "⚠ android repo 有未提交變更——不會進沙盒(kill 以 HEAD 為基準),配方/測試需先 commit"
    try:
        proj, kg, ctl = _mc_kill_repo([_mc_recipe()], tag="mcb9")
        tops.append(proj.parent)
        gov, usage = proj / "docs" / ".governance-log.jsonl", proj / "docs" / ".usage-log.jsonl"
        trail = proj / "governance" / "code-loop" / "L1" / "r1-seat.json"
        gov.write_text('{"gate": "bound-tests"}\n', encoding="utf-8")
        _kr_commit(proj, "gov log")
        check("S9 ★前置★ 固定件的路徑真的在簿記清單裡(治理帳、用量帳是清單裡的檔,代碼審留痕資料夾是清單裡的資料夾)",
              "docs/.governance-log.jsonl" in m._BOOKKEEPING_FILES and "docs/.usage-log.jsonl" in m._BOOKKEEPING_FILES
              and "governance/code-loop/" in m._BOOKKEEPING_DIRS, f"{m._BOOKKEEPING_FILES} {m._BOOKKEEPING_DIRS}")

        def status():
            return sorted(ln for ln in _kr_git(proj, "status", "--porcelain").stdout.splitlines() if ln.strip())

        def run(**kw):
            """跑一次一般殺傷力驗證(筆記登記的配方)→ (跑之前的 git status, rc, 輸出, 假腳本有沒有被叫到);跑完清掉它自己寫的殺傷力帳本。"""
            before = status()
            rc, out, err = _mc_gk(m, kg, **kw)
            _mc_kill_log(kg, clear=True)
            return before, rc, out + err, bool(_mc_log(ctl, clear=True))

        def gov_dirty():
            gov.write_text('{"gate": "bound-tests"}\n{"gate": "choice-kill"}\n', encoding="utf-8")

        before, rc, out, ran = run()
        check("S9 ★前置★ 工作目錄乾淨 → 殺傷力照跑(假腳本被叫到、判殺掉)、沒有警告", before == [] and rc == 0 and ran and _MCB_WARN not in out, f"{before} rc={rc} {out}")

        gov_dirty()
        before, rc, out, ran = run()
        check("S9 ★前置★ 沒提交的只有治理帳那一支(已追蹤、改了沒暫存);殺傷力照跑", before == [" M docs/.governance-log.jsonl"] and rc == 0 and ran, f"{before} rc={rc}")
        check("S9 只有治理帳有沒提交的改動 → 輸出沒有「有未提交變更」", before == [" M docs/.governance-log.jsonl"] and _MCB_WARN not in out, out)

        # ★對照★ governance/ 整個資料夾還沒被追蹤:git 只回上層那一行,對不上簿記清單
        _kr_git(proj, "checkout", "--", "docs/.governance-log.jsonl")
        trail.parent.mkdir(parents=True)
        trail.write_text("{}\n", encoding="utf-8")
        before, rc, out, ran = run()
        check("S9 ★對照★ governance/ 整個沒被追蹤、沒提交的只有它底下留痕資料夾的一支新檔 → git 只回 governance/ 一行,警告照印",
              before == ["?? governance/"] and ran and out.count(sent) == 1, f"{before} {out}")

        # governance/ 底下有提交過的檔之後,git 才會回到留痕資料夾那一層
        trail.unlink()
        (proj / "governance" / "README.md").write_text("gov\n", encoding="utf-8")
        _kr_commit(proj, "governance has a tracked file")
        trail.parent.mkdir(parents=True, exist_ok=True)
        trail.write_text("{}\n", encoding="utf-8")
        usage.write_text('{"cmd": "search"}\n', encoding="utf-8")
        before, rc, out, ran = run()
        check("S9 ★前置★ governance/ 有已追蹤的檔時,git 回的是用量帳與留痕資料夾那一層(兩行都在簿記清單裡)",
              before == ["?? docs/.usage-log.jsonl", "?? governance/code-loop/"] and rc == 0 and ran, f"{before} rc={rc}")
        check("S9 沒提交的只有用量帳與代碼審留痕資料夾裡一支沒被追蹤的新檔 → 輸出沒有「有未提交變更」(扣的是整份簿記清單)",
              before == ["?? docs/.usage-log.jsonl", "?? governance/code-loop/"] and _MCB_WARN not in out, out)
        usage.unlink()
        _ksp_sh.rmtree(proj / "governance" / "code-loop")

        # 除了治理帳還有別的檔
        gov_dirty()
        (proj / "prod.py").write_text("def clamp(n):\n    return n  # edited\n", encoding="utf-8")
        before, rc, out, ran = run()
        check("S9 除了治理帳還有一支正式碼沒提交 → 有警告,句子逐字同改之前、只印一次",
              before == [" M docs/.governance-log.jsonl", " M prod.py"] and ran and out.count(sent) == 1 and out.count(_MCB_WARN) == 1, f"{before} {out}")
        _kr_git(proj, "checkout", "--", "prod.py")
        (proj / "scratch-note.txt").write_text("x\n", encoding="utf-8")
        before, rc, out, ran = run()
        check("S9 除了治理帳只多一支不在簿記清單裡、沒被追蹤的新檔 → 一樣有警告(沒被追蹤的檔照算)",
              before == [" M docs/.governance-log.jsonl", "?? scratch-note.txt"] and ran and out.count(sent) == 1 and out.count(_MCB_WARN) == 1, f"{before} {out}")

        # 換成替身:對平台根回指定的值(其餘路徑——隔離工作樹——回空清單)。工作目錄的實況刻意跟替身的回傳相反,看得出警告是照替身決定的
        real_p = os.path.realpath(str(proj))

        def stubbed(val):
            with _McbSpy(m, ctl, [proj], dirty=lambda _spy, rp, _real: val if rp == real_p else []) as spy:
                before, _rc, out, ran = run()
            return before, out, ran, [d for d in spy.dirty_calls if d["path"] == real_p]
        (proj / "scratch-note.txt").unlink()
        _kr_git(proj, "checkout", "--", "docs/.governance-log.jsonl")
        before, out, ran, calls = stubbed(["core/Changed.kt"])
        check("S9 替身回一項路徑的清單(工作目錄實際上是乾淨的)→ 有警告、句子不變", before == [] and ran and out.count(sent) == 1, f"{before} {out}")
        check("S9 判斷走 _dirty_non_bookkeeping:對平台根叫、帶 untracked=True、同一個平台只叫一次",
              len(calls) == 1 and calls[0]["untracked"] is True, str(calls))
        (proj / "scratch-note.txt").write_text("x\n", encoding="utf-8")
        for label, val in (("空清單", []), ("None(查不到)", None)):
            before, out, ran, calls = stubbed(val)
            check(f"S9 替身回{label}(工作目錄實際上有沒被追蹤的檔)→ 沒有警告",
                  before == ["?? scratch-note.txt"] and ran and bool(calls) and _MCB_WARN not in out, f"{before} calls={calls} {out}")
    finally:
        _mc_cleanup(*tops)
    print("  ✓ t_guard_kill_dirty_gov_only")


def _mcb_tg(m, pd, name, plat="android", cache=None):
    """叫共用查法 → (清單, 錯誤, 例外文字);例外不往外丟(S8 有一列就是在看例外有沒有穿出來)。"""
    try:
        lst, err = m._module_cmd_targets(pd, plat, name, m._ModuleCmdCache() if cache is None else cache)
        return lst, err, ""
    except Exception as ex:
        return None, None, f"{type(ex).__name__}: {ex}"


def _mcb_s8_unlistable(m, proj, ctl, hidden, rel):
    """t_module_cmd_index_gaps 的一段:core/money 放測試的資料夾已經改成能進不能列(呼叫端負責改回來)。預期值表 592、593、594 三列與計劃點名的兩個機制。"""
    import os
    app, checkout = _mc_cmd("app"), _mc_cmd("checkout")
    pd = _mc_load(m, proj, _mcb_cfg())[0]
    pd0 = _mc_load(m, proj, _mcb_cfg(table=_MC_NONE))[0]
    listed, inside = True, ""
    try:
        os.listdir(hidden)
    except PermissionError:
        listed = False
    try:
        inside = (hidden / "MoneyTest.kt").read_text(encoding="utf-8")
    except OSError as ex:
        inside = f"讀不到:{ex}"
    check("S8 ★前置★ 那個資料夾真的是能進不能列(列不出來,但裡面的測試檔指名還讀得到)", not listed and "moneyOnly" in inside, f"listed={listed} {inside[:80]}")

    lst, err, exc = _mcb_tg(m, pd, "moneyOnly")
    check("S8 有表的平台底下有資料夾列不出來、查的 moneyOnly 不在索引裡 → 共用查法回錯誤、不回指令(不退回平台指令)",
          not exc and lst == [] and err is not None, f"{lst} {err} {exc}")
    check("S8 那句錯誤點名平台、含「列不出來」與那個資料夾、講索引不完整與測試名",
          str(err).startswith("平台 android 底下有資料夾列不出來(") and rel in str(err)
          and str(err).endswith("),測試檔的索引不完整,分不出測試 moneyOnly 在哪個模組;請修好資料夾權限"), str(err))
    _mc_log(ctl, clear=True)
    try:
        res = _mc_quiet(m._run_bound_tests, proj, [("Systems/Pay.md", "android", "moneyOnly", "real")])[0][0]
    except Exception as ex:
        res = [("", "", "", f"例外 {type(ex).__name__}: {ex}", "", 0)]
    log = _mc_log(ctl, clear=True)
    check("S8 合約測試閘對它判證不出、說明講列不出來,沒有任何指令是為它跑的(不是用平台那條 app 指令跑)",
          len(res) == 1 and res[0][3] == "unproven" and "列不出來" in str(res[0][4]) and str(res[0][4]).startswith("模組指令表:") and log == [], f"{res} {log}")

    got = _mcb_tg(m, pd, "appOnly")
    check("S8 同樣的權限、查 appOnly(在索引裡)→ 回一項、指令是平台的 run_cmd", got == ([("app", app, False)], None, ""), str(got))
    got = _mcb_tg(m, pd, "zeroIsRejected")
    check("S8 同樣的權限、查 zeroIsRejected(列得出的那一份在索引裡)→ 照索引回查得到的那一份(feature/checkout/impl 那條)",
          got == ([("feature/checkout/impl", checkout, True)], None, ""), str(got))

    keep_idx, idx_calls = m._platform_name_files, []

    def counting_idx(*a, **k):
        idx_calls.append(1)
        return keep_idx(*a, **k)
    m._platform_name_files = counting_idx
    try:
        got = _mcb_tg(m, pd0, "moneyOnly")
        with_table = _mcb_tg(m, pd, "appOnly")
    finally:
        m._platform_name_files = keep_idx
    check("S8 沒寫表的設定、同樣的權限、查 moneyOnly → 回一項平台的 run_cmd(跟改之前相同)", got == ([(None, app, False)], None, ""), str(got))
    check("S8 沒有表的平台不建索引(計數的對照:有表的那次查詢建了一次,沒有表的那次是零次)", with_table[2] == "" and len(idx_calls) == 1, f"{len(idx_calls)} {with_table}")

    # 計劃點名的兩個機制:_walk_test_files 的 on_error、快取多一本 gaps
    prof, errs, files, why = pd["platforms"]["android"]["profile"], [], None, ""
    try:
        files = [os.path.relpath(p, str(proj)).replace(os.sep, "/") for p, _t in m._walk_test_files(str(proj), prof, with_path=True, on_error=errs.append)]
    except TypeError as ex:
        why = f"TypeError: {ex}"
    check("S8 _walk_test_files 帶 on_error → 列不出的資料夾交給它(一個 OSError、指著那個資料夾),其他測試檔照樣吐出來",
          files is not None and len(errs) == 1 and isinstance(errs[0], OSError) and os.path.realpath(str(errs[0].filename)) == os.path.realpath(str(hidden))
          and "app/src/test/kotlin/AppTest.kt" in files and f"{rel}/MoneyTest.kt" not in files, f"{why} errs={errs} files={files}")
    plain = [os.path.relpath(p, str(proj)).replace(os.sep, "/") for p, _t in m._walk_test_files(str(proj), prof, with_path=True)]
    check("S8 _walk_test_files 不帶 on_error → 行為不變:列不出的資料夾安靜跳過、不丟例外", "app/src/test/kotlin/AppTest.kt" in plain and f"{rel}/MoneyTest.kt" not in plain, str(plain))
    cache = m._ModuleCmdCache()
    _mcb_tg(m, pd, "appOnly", cache=cache)
    gaps = getattr(cache, "gaps", None)
    key = (os.path.abspath(str(pd["platforms"]["android"]["root"])), "android")
    check("S8 快取多一本 gaps:跟 index 同一個鍵 → 列不出的資料夾相對路徑清單",
          isinstance(gaps, dict) and key in cache.index and list(gaps.get(key) or []) == [rel], f"gaps={gaps} index={list(cache.index)}")


def t_module_cmd_index_gaps():
    """[選擇點與人裁依模組換指令 S8] 共用查法(_module_cmd_targets)對索引不完整與取不到絕對路徑的處理:有表的平台底下有資料夾列不出來、
    而查的測試名不在索引裡 → 不退回平台指令、回一句點名資料夾的錯誤(合約測試閘因此判證不出);測試名在索引裡照索引回;沒有表的平台不受影響;
    平台根是相對路徑、取絕對路徑丟 FileNotFoundError → 回錯誤、例外不穿出去。
    判準來源:計劃〈問題單 13 點處置〉索引不完整、取不到絕對路徑兩段與〈預期值表〉S8 四列。
    應抓到的錯:列不出的資料夾被安靜跳過(測試改用平台指令跑)、有缺口就把索引裡查得到的也一起擋掉、沒有表的平台也開始掃檔、取絕對路徑的例外穿出共用查法。
    權限那幾列以 root 身分跑時略過(權限擋不住);改過的權限在 finally 改回來。"""
    import contextlib
    import io
    import os
    m = _load_lumos_module()
    # 選擇點開跑的提醒:被表拒絕的守衛測試分兩種講——同名落在多個模組的叫人改名,共用查法回錯誤(索引不完整)的不叫人改名
    old_order = m._choice_test_order
    m._choice_test_order = lambda guard, rel_: [{"plat": "android", "name": n} for n in ("dupName", "gapName", "okName")]
    try:
        g = {"gkeys": {("android", "dupName"): (None, "模組指令表:平台 android 的測試 dupName 在多個表內的模組各有一份;不替你挑一支跑——請把其中一支改名"),
                       ("android", "gapName"): (None, "模組指令表:資料夾列不出來;殺傷力驗證要一支明確的測試,不替你挑一支跑"),
                       ("android", "okName"): (("android", "core/money"), None)}}
        eb, ob = io.StringIO(), io.StringIO()
        with contextlib.redirect_stderr(eb), contextlib.redirect_stdout(ob):
            m._choice_kill_group_say(g, [{"file": "a.kt"}])
        el = [ln for ln in eb.getvalue().splitlines() if ln.startswith("⚠ 模組指令表:")]
        check("S8 選擇點開跑提醒:同名的那一支單獨一句、叫人改名,不把索引不完整的那一支算進去",
              sum(1 for ln in el if "有 1 支守衛測試同名落在多個模組" in ln and "dupName" in ln and "gapName" not in ln and "改名" in ln) == 1, eb.getvalue())
        check("S8 選擇點開跑提醒:索引不完整而被拒的那一支另一句、講查不出所屬的模組、不叫人改名",
              sum(1 for ln in el if "有 1 支守衛測試查不出所屬的模組" in ln and "gapName" in ln and "dupName" not in ln and "改名" not in ln) == 1, eb.getvalue())
        check("S8 同上:提醒恰兩句,分組說明照印分到模組的那一支", len(el) == 2 and "模組 core/money 1 支測試" in ob.getvalue(), eb.getvalue() + ob.getvalue())
        g["gkeys"].pop(("android", "gapName"))
        m._choice_test_order = lambda guard, rel_: [{"plat": "android", "name": n} for n in ("dupName", "okName")]
        eb2 = io.StringIO()
        with contextlib.redirect_stderr(eb2), contextlib.redirect_stdout(io.StringIO()):
            m._choice_kill_group_say(g, [{"file": "a.kt"}])
        check("S8 ★對照★ 只有同名的那一支時不印「查不出所屬的模組」那一句", "查不出所屬的模組" not in eb2.getvalue() and "同名落在多個模組" in eb2.getvalue(), eb2.getvalue())
    finally:
        m._choice_test_order = old_order
    tops = []
    app, money = _mc_cmd("app"), _mc_cmd("money")
    rel = "core/money/src/test/kotlin"
    try:
        proj, _kg, ctl = _mc_repo(cfg=_mcb_cfg(), tests=_MCB_TESTS, builds=_MCB_BUILDS, tag="mcb8")
        tops.append(proj.parent)
        hidden = proj / rel
        pd = _mc_load(m, proj, _mcb_cfg())[0]
        got = _mcb_tg(m, pd, "moneyOnly")
        res = _mc_quiet(m._run_bound_tests, proj, [("Systems/Pay.md", "android", "moneyOnly", "real")])[0][0]
        check("S8 ★前置★ 權限正常時 moneyOnly 查到 core/money 那條,合約測試閘用它跑到綠",
              got == ([("core/money", money, True)], None, "") and [r[3] for r in res] == ["green"] and _mc_log(ctl, clear=True) == ["money moneyOnly"], f"{got} {res}")
        if os.geteuid() == 0:
            print("  (S8 權限那幾列略過:以 root 身分跑,權限擋不住任何查詢,造不出列不出來的資料夾)")
        else:
            os.chmod(hidden, 0o300)   # 能進、不能列
            try:
                _mcb_s8_unlistable(m, proj, ctl, hidden, rel)
            finally:
                os.chmod(hidden, 0o755)   # 一定改回來,不然臨時目錄刪不掉
            got = _mcb_tg(m, pd, "moneyOnly")
            check("S8 ★對照★ 權限改回來之後(新的一份快取)moneyOnly 又查得到 core/money 那條:前面的錯誤是列不出來造成的",
                  got == ([("core/money", money, True)], None, ""), str(got))

        # 平台根是相對路徑(單平台寫法:根是呼叫端傳的原樣)、取絕對路徑丟 FileNotFoundError(工作目錄被刪時的實況)
        rel_cfg = {"test_profile": "kotlin-junit", "test": {"run_cmd": app, "module_cmds": {"core/money": money}}}
        cwd0, keep_abs, hits = os.getcwd(), os.path.abspath, []

        def gone(p):
            if not os.path.isabs(os.fspath(p)):
                hits.append(os.fspath(p))
                raise FileNotFoundError(2, "No such file or directory")
            return keep_abs(p)
        os.chdir(proj)
        try:
            pr = _mc_load(m, Path("."), rel_cfg)[0]
            root_rel = not os.path.isabs(str(pr["platforms"]["kotlin-junit"]["root"]))
            before = _mcb_tg(m, pr, "moneyOnly", plat="kotlin-junit")
            os.path.abspath = gone
            try:
                lst, err, exc = _mcb_tg(m, pr, "moneyOnly", plat="kotlin-junit")
            finally:
                os.path.abspath = keep_abs
        finally:
            os.chdir(cwd0)
        check("S8 ★前置★ 平台根是相對路徑、沒換替身時 moneyOnly 查得到 core/money 那條;換上替身後取絕對路徑真的被叫到",
              root_rel and before == ([("core/money", money, True)], None, "") and bool(hits), f"rel={root_rel} {before} hits={hits}")
        check("S8 取絕對路徑丟 FileNotFoundError → 沒有例外穿出共用查法", exc == "", exc)
        check("S8 取絕對路徑丟 FileNotFoundError → 回錯誤、不回指令,錯誤點名平台、含「取不到絕對路徑」、講這次判不出用哪條指令",
              lst == [] and str(err).startswith("平台 kotlin-junit 的平台根取不到絕對路徑") and str(err).endswith("這支測試這次判不出用哪條指令"), f"{lst} {err} {exc}")
    finally:
        _mc_cleanup(*tops)
    print("  ✓ t_module_cmd_index_gaps")
