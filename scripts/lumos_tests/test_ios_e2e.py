# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_ios_e2e:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve。
# ruff: noqa: F821
# iOS 端到端驗收(Projects/iOS端到端驗收_計劃)。預期照計劃〈預期值表〉,寫死字面。
# 假的 xcrun、xcodebuild、xcode-select、maestro 放在 PATH 最前面,Linux 也跑得動;simctl 的 JSON 形狀是
# 2026-12-26 在 Xcode 27.3 實跑 `xcrun simctl list devices booted -j` 與 `list runtimes -j` 抄下來的。

_IE_RUN = "sh scripts/templates/ios-e2e-run.sh"
_IE_IPHONE = {"udid": "AAAA-1", "name": "iPhone 17", "state": "Booted"}
_IE_IPHONE_B = {"udid": "AAAA-2", "name": "iPhone 17", "state": "Booted"}
_IE_IPAD = {"udid": "BBBB-1", "name": "iPad mini", "state": "Booted"}
_IE_PRO = {"udid": "AAAA-3", "name": "iPhone 17 Pro", "state": "Booted"}
_IE_BOOTING = {"udid": "AAAA-4", "name": "iPhone 16", "state": "Booting"}
_IE_WATCH = {"udid": "CCCC-1", "name": "Apple Watch Ultra 3", "state": "Booted"}
_IE_OS, _IE_WOS = "com.apple.CoreSimulator.SimRuntime.iOS-27-3", "com.apple.CoreSimulator.SimRuntime.watchOS-27-3"
_IE_FEATS = {"login": {"paths": ["App/A.swift"], "cases": {"ok": {"flows": [".maestro/login.yaml"]}}}}

_IE_ANDROID_FP = "abe6af78081d02b2a8cb9d713128d49d11816cbc628861cdbc781ec07acee4c8"   # 2026-12-26 用加平台之前的程式量 t_ios_e2e_android_unchanged 那個專案得到的指紋

# 建置指令:做出一個套件夾,內容跟著 App/A.swift 走(改了程式就換一份 App)
_IE_BUILD = ("mkdir -p build/Lab.app/Frameworks && cp App/A.swift build/Lab.app/Lab && chmod +x build/Lab.app/Lab && cp App/Info.plist build/Lab.app/Info.plist"
             " && printf res > build/Lab.app/res.txt && ln -sf ../res.txt build/Lab.app/Frameworks/link"
             " && printf lib > build/Lab.app/Lab.debug.dylib && chmod +x build/Lab.app/Lab.debug.dylib")
_IE_PLIST = ('<?xml version="1.0" encoding="UTF-8"?>\n<plist version="1.0"><dict><key>CFBundleIdentifier</key><string>dev.lab.probe</string></dict></plist>\n')

_IE_FAKE_XCRUN = r"""#!/usr/bin/env python3
import json, os, shutil, sys
d = os.environ["FAKE_DIR"]
a = sys.argv[1:]
open(os.path.join(d, "xcrun.log"), "a").write(" ".join(a) + "\n")
def has(n):
    return os.path.exists(os.path.join(d, n))
if has("simctl_broken") and a[:1] == ["simctl"]:
    print("xcrun: error: unable to find utility \"simctl\"", file=sys.stderr); sys.exit(72)
if a[:3] == ["simctl", "list", "devices"]:
    print(open(os.path.join(d, "devices.json")).read()); sys.exit(0)
if a[:3] == ["simctl", "list", "runtimes"]:
    print(json.dumps({"runtimes": [{"identifier": "com.apple.CoreSimulator.SimRuntime.iOS-27-3", "version": "27.3", "buildversion": "24C64"}]})); sys.exit(0)
inst = os.path.join(d, f"installed-{a[2]}.app") if len(a) > 2 else ""   # 每台模擬器各裝各的:問錯台就讀不到
if a[:2] == ["simctl", "install"]:
    if has("install_broken"):   # 裝不進去,模擬器上留著上次裝的
        os.makedirs(inst, exist_ok=True)
        print("An error was encountered processing the command", file=sys.stderr); sys.exit(22)
    shutil.rmtree(inst, ignore_errors=True)
    shutil.copytree(a[3], inst, symlinks=True)
    lib = os.path.join(inst, "Lab.debug.dylib")
    if os.path.exists(lib):   # 真的 simctl install 會拿掉動態函式庫的可執行權限(2026-12-26 在 iOS 27.3 模擬器上量到)
        os.chmod(lib, 0o644)
    if has("drop_file"):
        os.unlink(os.path.join(inst, "res.txt"))
    sys.exit(0)
if a[:2] == ["simctl", "get_app_container"]:
    if a[3] != "dev.lab.probe" or not os.path.isdir(inst):
        print("No such file or directory", file=sys.stderr); sys.exit(2)
    print(inst); sys.exit(0)
print("unknown", a, file=sys.stderr); sys.exit(64)
"""

_IE_FAKE_MAESTRO = r"""#!/usr/bin/env python3
import os, sys, time
d = os.environ["FAKE_DIR"]
a = sys.argv[1:]
def has(n):
    return os.path.exists(os.path.join(d, n))
if a == ["--version"]:
    if has("version_sleep"):
        open(os.path.join(d, "version_asked"), "w").close()
        time.sleep(60)
    print(open(os.path.join(d, "maestro_version")).read() if has("maestro_version") else "2.14.0", end=""); sys.exit(0)
if a[:2] == ["test", "--help"]:
    print("Usage: maestro test [--debug-output=<debugOutput>] [--flatten-debug-output] [--test-output-dir=<testOutputDir>]"); sys.exit(0)
open(os.path.join(d, "maestro.log"), "a").write(" ".join(a) + "\n")
open(os.path.join(d, "locks.log"), "a").write("maestro " + ",".join(os.listdir(os.environ["LUMOS_E2E_LOCK_DIR"])) + "\n")
if has("maestro_sleep"):
    open(os.path.join(d, "maestro_pid"), "w").write(str(os.getpid()))
    time.sleep(60)
rep, ev = a[a.index("--output") + 1], a[a.index("--test-output-dir") + 1]
os.makedirs(ev, exist_ok=True)
seq = open(os.path.join(d, "rcs")).read().split() if has("rcs") else ["0"]
n = int(open(os.path.join(d, "maestro.n")).read()) if has("maestro.n") else 0
open(os.path.join(d, "maestro.n"), "w").write(str(n + 1))
rc = int(seq[min(n, len(seq) - 1)])
if rc and has("crashes"):
    os.makedirs(os.path.join(ev, "x"), exist_ok=True)
    open(os.path.join(ev, "x", "crash-report.txt"), "w").write("Exception Type: EXC_CRASH\n")
if has("swap_after"):
    open(os.path.join(d, f"installed-{a[1]}.app", "Lab"), "w").write("other app")
open(rep, "w").write('<testsuites><testsuite name="s"><testcase name="t">' + ('<failure>x</failure>' if rc else '') + '</testcase></testsuite></testsuites>')
sys.exit(rc)
"""

_IE_VISUAL = ('#!/bin/sh\nprintf "%s|%s|%s|%s\\n" "$1" "$MAESTRO_UDID" "$DEVELOPER_DIR" "$THRESHOLD" >> "$FAKE_DIR/visual.log"\n'
              'command -v maestro >> "$FAKE_DIR/visual_maestro.log"\necho "visual $(ls "$LUMOS_E2E_LOCK_DIR")" >> "$FAKE_DIR/locks.log"\n'
              '[ ! -e "$FAKE_DIR/swap_in_visual" ] || echo other > "$FAKE_DIR/installed-$MAESTRO_UDID.app/Lab"\nexit 0\n')


def _ie_cfg(**over):
    e = {"platform": "ios", "bundle_id": "dev.lab.probe", "app": "build/Lab.app", "build": _IE_BUILD, "app_dirs": ["App"], "flows": [".maestro/login.yaml"]}
    e.update(over)
    return {k: v for k, v in e.items() if v is not None}


def _ie_proj(td, files=None, top=None, vault=False, **over):
    """iOS 專案:main 上有 App/、一支流程、驗收設定;回到 feat 分支、還沒改。"""
    import json
    root = Path(td) / "proj"
    base = {"App/A.swift": "a\n", "App/Info.plist": _IE_PLIST, ".maestro/login.yaml": "appId: dev.lab.probe\n---\n- launchApp\n", "README.md": "r\n",
            ".gitignore": ".lumos/artifacts/\nbuild/\n", ".lumos/macrobench.json": json.dumps({"e2e": _ie_cfg(**over), **(top or {})}, ensure_ascii=False)}
    if vault:
        base["docs/t-knowledge/.keep"] = ""
    for rel, body in {**base, **(files or {})}.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(body, encoding="utf-8")
    _e2e_tgit(root, "init", "-q")
    _e2e_tgit(root, "add", "-A")
    _e2e_tgit(root, "commit", "-qm", "init")
    _e2e_tgit(root, "branch", "-M", "main")
    _e2e_tgit(root, "checkout", "-qb", "feat")
    return root


def _ie_devices(fake, *devs):
    """假 simctl 開著的模擬器:手錶放在 watchOS 那一組。"""
    import json
    (fake / "devices.json").write_text(json.dumps({"devices": {_IE_OS: [d for d in devs if d is not _IE_WATCH], _IE_WOS: [d for d in devs if d is _IE_WATCH]}}),
                                       encoding="utf-8")


def _ie_env(td, *devs, files=None, xcode="/Applications/Xcode.app/Contents/Developer", **over):
    """跑執行腳本要的一整套 → (root, fake, env, script)。devs 不給就開一台 iPhone 17。"""
    import os
    root = _ie_proj(td, files=files, **over)
    fake = Path(td) / "fake"
    fake.mkdir()
    for name, body in (("xcrun", _IE_FAKE_XCRUN), ("maestro", _IE_FAKE_MAESTRO), ("xcodebuild", "#!/bin/sh\nprintf 'Xcode 27.3\\nBuild version 27C47\\n'\n"),
                       ("xcode-select", f"#!/bin/sh\necho {xcode}\n")):
        (fake / name).write_text(body, encoding="utf-8")
        (fake / name).chmod(0o755)
    _ie_devices(fake, *(devs or (_IE_IPHONE,)))
    env = _e2e_isolated_env(_e2eg_env({"FAKE_DIR": str(fake), "PATH": f"{fake}{os.pathsep}{os.environ['PATH']}", "MAESTRO": str(fake / "maestro"),
                                       "LUMOS_E2E_LOCK_DIR": str(Path(td) / "locks"), "LUMOS_E2E_STOP_GRACE": "5"}))
    for k in ("LUMOS_E2E_SIMULATOR", "DEVELOPER_DIR", "MAESTRO_UDID"):
        env.pop(k, None)
    return root, fake, env, Path(GRAPHCTL).resolve().parent / "templates" / "ios-e2e-run.sh"


def _ie_visual_files():
    return {".maestro/visual-check.sh": _IE_VISUAL, ".maestro/visual-env.sh": "PLATFORM=ios\n", ".maestro/home_visual.yaml": "appId: dev.lab.probe\n---\n- launchApp\n", ".maestro/baseline/home_visual.png": "png\n"}


def _ie_recs(root):
    import json
    d = root / ".lumos" / "e2e-records"
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(d.glob("*.json"))] if d.exists() else []


def _ie_err(top=None, **over):
    """設定檢查 → 錯誤訊息或 None(行程內)。"""
    m = _load_lumos_inproc()
    return m._e2e_cfg_err(_ie_cfg(**over), (top or {}).get("stability"), bool((top or {}).get("results_dirs")))


def _ie_eval(root, m=None, sha="HEAD"):
    return _e2eg_eval(root, m=m, sha=sha)


def _ie_set(root, msg="cfg", **over):
    """改 e2e 段(值給 None 就拿掉那個鍵)並提交。"""
    def mut(c):
        for k, v in over.items():
            c["e2e"].pop(k, None) if v is None else c["e2e"].update({k: v})
    _e2e_set_cfg(root, mut, commit=msg)


def _ie_clean_words(text):
    """拿掉指令名、環境變數名與技能名(都只有一個名字、兩個平台共用)之後,剩下的字裡不該有 Android、實機、APK → 找到的字。"""
    for w in ("lumos-android-evidence", "lumos android-e2e", "LUMOS_SKIP_ANDROID_E2E", "android_e2e"):
        text = text.replace(w, "")
    return [w for w in ("Android", "android", "實機", "APK", "apk") if w in text]


def _ie_steps(root, rid="r1", platform="ios", selection=None, apk=("aa", "aa", "aa"), rc=0, sub="ios"):
    """自己造一份 steps.json(不經執行腳本)→ run 目錄。"""
    import json
    rd = root / ".lumos" / "artifacts" / sub / rid
    (rd / "ui").mkdir(parents=True, exist_ok=True)
    (rd / "ui" / "l.xml").write_text(_E2E_JUNIT_OK if rc == 0 else _E2E_JUNIT_FAIL, encoding="utf-8")
    d = {"schema": 1, "run_id": rid, "start_head": _e2e_tgit(root, "rev-parse", "HEAD").strip(), "started": _E2EG_T1, "ended": _E2EG_T2, "interrupted": False, "dirty": False,
         "platform": platform, "device": {"kind": "simulator", "udid": "AAAA-1", "name": "iPhone 17"},
         "apk": dict(zip(("built_sha256", "installed_sha256_before", "installed_sha256_after"), apk)),
         "steps": [{"block": "build", "rc": 0}, {"block": "install", "rc": 0}]
         + [{"block": "ui", "name": ".maestro__login", "attempt": i, "rc": rc, "report": str(rd / "ui" / "l.xml")} for i in ((1,) if rc == 0 else (1, 2))]}
    if platform is None:
        del d["platform"]
    if selection:
        d["selection"] = selection
    (rd / "steps.json").write_text(json.dumps(d), encoding="utf-8")
    return rd


_IE_SEL = {"mode": "case", "cases": ["login.ok"], "flows": [".maestro/login.yaml"], "visual": [], "macrobench": [], "stability": []}


def t_ios_e2e_config_keys():
    """[iOS端到端驗收 S1 S2] iOS 設定齊全 → 合格;缺鍵、寫法不對、platform 不認得 → 擋並點名鍵。"""
    check("S1 iOS 的鍵齊全 → 合格", _ie_err() is None, str(_ie_err()))
    check("S1 有截圖也寫了 simulator → 合格", _ie_err(visual=["home_visual"], simulator="iPhone 17") is None, str(_ie_err(visual=["home_visual"], simulator="iPhone 17")))
    for title, over, key in (("識別碼有空白", {"bundle_id": "dev lab"}, "bundle_id"), ("識別碼沒寫", {"bundle_id": None}, "bundle_id"),
                             ("識別碼有底線", {"bundle_id": "dev.lab_x"}, "bundle_id"), ("識別碼像旗標", {"bundle_id": "-x"}, "bundle_id"),
                             ("app 不是 .app", {"app": "build/Lab.apk"}, "app"), ("app 是絕對路徑", {"app": "/tmp/Lab.app"}, "app"), ("app 沒寫", {"app": None}, "app"),
                             ("app 結尾是 app 但沒有點", {"app": "build/Labapp"}, "app"), ("simulator 帶看不見的字元", {"simulator": "iPhone\u200b 17"}, "simulator"),
                             ("build 沒寫", {"build": None}, "build"), ("build 空白", {"build": "  "}, "build"),
                             ("有截圖沒寫 simulator", {"visual": ["home_visual"]}, "simulator"), ("simulator 空白", {"simulator": " "}, "simulator"),
                             ("simulator 不是字串", {"simulator": 17}, "simulator"),
                             ("platform 不認得", {"platform": "windows"}, "platform"), ("platform 是清單", {"platform": ["ios"]}, "platform")):
        err = _ie_err(**over)
        check(f"S2 {title} → 擋、點名 {key}", err is not None and err.startswith(key), str(err))
    m = _load_lumos_inproc()
    err = m._e2e_cfg_err({**_ie_cfg(), "platform": None}, None, False)
    check("S2 platform: null → 擋、點名", err is not None and err.startswith("platform"), str(err))
    with tempfile.TemporaryDirectory() as td:
        r = _e2e_run(_ie_proj(td), "macrobench", "--check-config")
        check("S1 指令入口:--check-config 回 0", r.returncode == 0, r.stdout + r.stderr)
    print("  ✓ t_ios_e2e_config_keys")


def t_ios_e2e_config_rejects_device_only():
    """[iOS端到端驗收 S3] 要實體 iPhone 的鍵寫了就擋;Android 的鍵說改用哪個;最外層另外兩個指令的設定不受影響。"""
    need = "實體 iPhone"
    bench = {"login": {"paths": ["App/A.swift"], "cases": {"ok": {"flows": [".maestro/login.yaml"], "macrobench": ["A.b"]}}}}
    mem = {"login": {"paths": ["App/A.swift"], "cases": {"ok": {"flows": [".maestro/login.yaml"], "stability": []}}}}
    for title, over, key in (("stability: false", {"stability": False}, "stability"), ("macrobench: false", {"macrobench": False}, "macrobench"),
                             ("macrobench_cmd", {"macrobench_cmd": "x"}, "macrobench_cmd"), ("stability_checks", {"stability_checks": ["exits"]}, "stability_checks"),
                             ("情境裡的 macrobench", {"features": bench}, "macrobench"), ("情境裡空的 stability", {"features": mem}, "stability")):
        err = _ie_err(**over)
        check(f"S3 {title} → 擋、說要實體 iPhone、點名", err is not None and need in err and key in err, str(err))
    for key, val, words in (("package", "a.b", ("bundle_id",)), ("apk", "a.apk", ("app",)), ("adb_serial", "X", ("simulator", "LUMOS_E2E_SIMULATOR"))):
        err = _ie_err(**{key: val})
        check(f"S3 {key} → 擋、說 iOS 用什麼", err is not None and err.startswith(key) and all(w in err for w in words) and need not in err, str(err))
        err = _ie_err(**{key: False})
        check(f"S3 {key}: false → 一樣擋", err is not None and err.startswith(key), str(err))
    for bad in ("x", {"login": 1}, {"login": {"cases": 1}}, {"login": {"cases": {"ok": 1}}}):
        err = _ie_err(features=bad)
        check(f"S3 對照表形狀不對({bad!r:.40})→ 擋、不出錯", isinstance(err, str) and need not in err, str(err))
    with tempfile.TemporaryDirectory() as td:
        stab = {"package": "com.lab", "scenario": "pkg.Leak#cycle", "driver": "true", "warmup": 1, "cycles": 2}
        r = _e2e_run(_ie_proj(td, top={"results_dirs": ["a"], "stability": stab}), "macrobench", "--check-config")
        check("S3 最外層 results_dirs 與 stability、e2e 段是合格的 iOS → 合格", r.returncode == 0, r.stdout + r.stderr)
    with tempfile.TemporaryDirectory() as td:
        root = _ie_proj(td)
        _ie_set(root, stability=True)
        d = _ie_eval(root)
        check("S3 推送前:提交裡帶 stability: true → 擋、說要實體 iPhone", d["status"] == "blocked" and need in d["reason"], str(d)[:300])
    print("  ✓ t_ios_e2e_config_rejects_device_only")


def t_ios_e2e_android_unchanged():
    """[iOS端到端驗收 S4] 沒寫 platform 的設定:指紋是改動前量到的那一串,明寫 android 也合格,訊息照舊講 Android。
    應抓到的錯:指紋多接了欄位、預設排除對 Android 也關掉、共用訊息漏了平台。"""
    m = _load_lumos_inproc()
    with tempfile.TemporaryDirectory() as td:
        root = _e2eg_proj(td)
        (root / "app" / "src" / "testDebug").mkdir(parents=True)
        (root / "app" / "src" / "testDebug" / "X.kt").write_text("x\n", encoding="utf-8")
        _e2e_tgit(root, "add", "-A")
        _e2e_tgit(root, "commit", "-qm", "t")
        import json
        e2e = json.loads((root / ".lumos" / "macrobench.json").read_text(encoding="utf-8"))["e2e"]
        fp, err = m._e2e_fingerprint(root, "HEAD", e2e)
        check("S4 指紋跟改動前一樣", err is None and fp == _IE_ANDROID_FP, f"{fp} {err}")
        check("S4 明寫 platform: android → 合格", m._e2e_cfg_err({**e2e, "platform": "android"}, None, False) is None)
        _e2eg_commit(root, {"app/src/main/A.kt": "a2\n"})
        d = _e2eg_eval(root)
        base = _e2e_tgit(root, "rev-parse", "HEAD").strip()
        _ie_submodule(root, "sub", ignore=True)
        listed = {k: m._e2e_gate_changed(root, base, "HEAD", None, {"platform": k}) for k in ("android", "ios")}
        check("S4 設成不列出差異的子模組:Android 照舊看不到、iOS 看得到", listed == {"android": [".gitmodules"], "ios": [".gitmodules", "sub"]}, str(listed))
        check("S4 判定結果不多帶平台欄", d["status"] == "blocked" and "platform" not in d, str(d)[:300])
        say = _tqg_say(m._cl_say_e2e_block, {"android_e2e": d})
        check("S4 擋下訊息照舊", "擋下:Android 端到端驗收——" in say and "實機驗收紀錄" in say and "sh scripts/templates/android-e2e-run.sh" in say, say)
        rd = _e2e_steps(root, _E2E_BASE_STEPS, apk=("aa", "bb", "aa"))
        r, rec = _e2e_judge(root, rd)
        check("S4 判定訊息照舊、紀錄不多寫平台欄", "裝置上的 APK 跟建出來的不同" in r.stdout and "platform" not in rec["runs"] and "device" not in rec["runs"]
              and rec["runs"]["android_release"] == "14", r.stdout + str(rec)[:300])
    print("  ✓ t_ios_e2e_android_unchanged")


def t_ios_e2e_no_default_exclude():
    """[iOS端到端驗收 S17] iOS 沒寫 exclude 時,App/src/testSupport 照樣算進指紋、挑功能與推送前;Android 照舊略過。"""
    m = _load_lumos_inproc()
    feats = {"sup": {"paths": ["App/src/testSupport"], "cases": {"ok": {"flows": [".maestro/login.yaml"]}}}}
    with tempfile.TemporaryDirectory() as td:
        root = _ie_proj(td, files={"App/src/testSupport/A.swift": "a\n"}, features=feats)
        e = _ie_cfg(features=feats)
        before = m._e2e_fingerprint(root, "HEAD", e)[0]
        _e2eg_commit(root, {"App/src/testSupport/A.swift": "b\n"})
        check("S17 指紋改變", m._e2e_fingerprint(root, "HEAD", e)[0] != before)
        d = _ie_eval(root)
        check("S17 推送前要求重驗、挑得到那個功能", d["status"] == "blocked" and d.get("cases") == ["sup.ok"], str(d)[:300])
        r = _e2e_run(root, "android-e2e", "select", "--repo", str(root), "--changed")
        check("S17 按功能挑也挑得到", r.returncode == 0 and '"sup.ok"' in r.stdout, r.stdout + r.stderr)
    check("S17 寫了 exclude 就扣掉", m._e2e_scope_hit("App/src/testSupport/A.swift", _ie_cfg(exclude=["App/src/testSupport"]))[1] is False)
    check("S17 Android 寫了 exclude 就只扣寫的那幾個", m._e2e_scope_hit("App/src/testSupport/A.swift", {"app_dirs": ["App"], "flows": [], "exclude": ["App/x"]})[1] is True)
    check("S17 Android 照舊略過", m._e2e_scope_hit("App/src/testSupport/A.swift", {"app_dirs": ["App"], "flows": []})[1] is False)
    print("  ✓ t_ios_e2e_no_default_exclude")


def t_ios_e2e_tests_dir_hint():
    """[iOS端到端驗收 S5] app_dirs 底下名字以 Tests 結尾、沒被 exclude 包住的資料夾:提醒、回 0;只列最外層、最多 10 個附總數;沒追蹤的不算。"""
    def hint(td, files, **over):
        root = _ie_proj(td, files=files, **over)
        r = _e2e_run(root, "macrobench", "--check-config")
        return root, r.returncode, next((ln for ln in r.stdout.splitlines() if ln.startswith("提醒:")), "")
    with tempfile.TemporaryDirectory() as td:
        _r, rc, ln = hint(td, {"App/AppUITests/T.swift": "t\n"})
        check("S5 有沒包住的測試資料夾 → 提醒列出、回 0", rc == 0 and "App/AppUITests" in ln and "exclude" in ln, ln)
    with tempfile.TemporaryDirectory() as td:
        root = _ie_proj(td, files={"Packages/Pay/P.swift": "p\n"}, app_dirs=["Packages"])
        p = root / "Packages/Pay/.build/checkouts/X/Tests/T.swift"
        p.parent.mkdir(parents=True)
        p.write_text("t\n", encoding="utf-8")
        r = _e2e_run(root, "macrobench", "--check-config")
        check("S5 沒追蹤的測試資料夾 → 不提醒", r.returncode == 0 and "提醒:" not in r.stdout, r.stdout)
    with tempfile.TemporaryDirectory() as td:
        _r, rc, ln = hint(td, {"App/FooTests/BarTests/T.swift": "t\n", "App/FooTests/A.swift": "t\n", "App/BazTests/T.swift": "t\n"}, exclude=["App/BazTests"])
        check("S5 巢狀只列最外層、被 exclude 的不列", rc == 0 and "App/FooTests" in ln and "BarTests" not in ln and "BazTests" not in ln, ln)
    with tempfile.TemporaryDirectory() as td:
        _r, rc, ln = hint(td, {f"App/M{i:02d}Tests/T.swift": "t\n" for i in range(12)})
        check("S5 十二個 → 列十個、寫共 12 個", rc == 0 and ln.count("Tests、") + ln.count("Tests(") == 10 and "M09Tests" in ln and "M10Tests" not in ln and "共 12 個" in ln, ln)
    with tempfile.TemporaryDirectory() as td:   # 檔名(不是資料夾)以 Tests 結尾、app_dirs 那一項自己以 Tests 結尾:都不提醒
        _r, rc, ln = hint(td, {"App/RunTests": "x\n", "KitTests/A.swift": "x\n", "App/TestsSupport/A.swift": "x\n"}, app_dirs=["App", "KitTests"])
        check("S5 檔名、app_dirs 自己那一項、只是名字裡有 Tests 的資料夾都不算", rc == 0 and ln == "", ln)
    with tempfile.TemporaryDirectory() as td:
        root, _fake, env, script = _ie_env(td, files={"App/AppUITests/T.swift": "t\n"})
        r = _e2e_script(root, script, env, "--preflight")
        check("S5 執行腳本開跑時印出同一行", r.returncode == 0 and any(ln.startswith("提醒:") and "App/AppUITests" in ln for ln in r.stderr.splitlines()), r.stdout + r.stderr)
    with tempfile.TemporaryDirectory() as td:   # Android 專案不多一行
        root = _e2e_proj(td)
        _e2eg_commit(root, {"app/FooTests/T.kt": "t\n"})
        r = _e2e_run(root, "macrobench", "--check-config")
        check("S5 Android 專案不提醒", r.returncode == 0 and "提醒:" not in r.stdout, r.stdout)
    print("  ✓ t_ios_e2e_tests_dir_hint")


def t_ios_e2e_run_pass():
    """[iOS端到端驗收 S6] 一台開著的模擬器:建置、安裝、流程、截圖都過 → 回 0,紀錄帶 platform 與裝置欄。"""
    import json
    with tempfile.TemporaryDirectory() as td:
        root, fake, env, script = _ie_env(td, files=_ie_visual_files(), visual=["home_visual"], simulator="iPhone 17")
        r = _e2e_script(root, script, env, "run-1")
        recs = _ie_recs(root)
        runs = (recs[0] if recs else {}).get("runs") or {}
        check("S6 回 0、整套通過", r.returncode == 0 and runs.get("result") == "pass", r.stdout + r.stderr)
        check("S6 紀錄帶 platform 與裝置欄、不寫 android_release", runs.get("platform") == "ios" and runs.get("device") == {
            "kind": "simulator", "udid": "AAAA-1", "name": "iPhone 17", "os": "27.3", "os_build": "24C64", "xcode": "27.3 (27C47)"} and "android_release" not in runs, str(runs)[:500])
        log = (fake / "xcrun.log").read_text(encoding="utf-8")
        check("S6 裝到那一台", f"simctl install AAAA-1 {root / 'build/Lab.app'}" in log.replace(str(root.resolve()), str(root)), log)
        flow = (fake / "maestro.log").read_text(encoding="utf-8")
        check("S6 流程用那一台、留現場", flow.startswith("--udid AAAA-1 test --format junit ") and "--test-output-dir" in flow and flow.rstrip().endswith(".maestro/login.yaml"), flow)
        check("S6 截圖用那一台", (fake / "visual.log").read_text(encoding="utf-8").startswith("home_visual|AAAA-1|"), (fake / "visual.log").read_text(encoding="utf-8"))
        steps = json.loads((root / ".lumos/artifacts/ios/run-1/steps.json").read_text(encoding="utf-8"))
        check("S6 steps.json:平台與三份雜湊相同", steps["platform"] == "ios" and len(set(steps["apk"].values())) == 1 and len(steps["apk"]) == 3, str(steps["apk"]))
        held = (fake / "locks.log").read_text(encoding="utf-8").splitlines()
        check("S9 跑流程與截圖時鎖還拿著", held == ["maestro AAAA-1", "visual AAAA-1"], str(held))
        check("S6 鎖放掉了", not any((Path(td) / "locks").iterdir()))
        check("S6 印出的字不講 Android", _ie_clean_words(r.stdout + r.stderr) == [], r.stdout + r.stderr)
    print("  ✓ t_ios_e2e_run_pass")


def t_ios_e2e_run_fail_and_flaky():
    """[iOS端到端驗收 S7] 第二次才過 → 通過並標不穩;兩次都沒過 → 沒過、回 1;閃退紀錄用 Maestro 放進現場的那一份。"""
    import json
    with tempfile.TemporaryDirectory() as td:
        root, fake, env, script = _ie_env(td)
        (fake / "rcs").write_text("1 0", encoding="utf-8")
        r = _e2e_script(root, script, env, "run-1")
        ui = (_ie_recs(root)[0]["runs"]["blocks"]["ui"] if _ie_recs(root) else [{}])[0]
        check("S7 第二次才過 → 通過、標不穩", r.returncode == 0 and ui.get("result") == "pass" and ui.get("flaky") is True, r.stdout + r.stderr)
    with tempfile.TemporaryDirectory() as td:
        root, fake, env, script = _ie_env(td)
        (fake / "rcs").write_text("1", encoding="utf-8")
        (fake / "crashes").write_text("", encoding="utf-8")
        r = _e2e_script(root, script, env, "run-1")
        check("S7 兩次都沒過 → 回 1、記成沒過、只跑兩次", r.returncode == 1 and _ie_recs(root)[0]["runs"]["result"] == "fail"
              and (fake / "maestro.n").read_text() == "2", r.stdout + r.stderr)
        steps = json.loads((root / ".lumos/artifacts/ios/run-1/steps.json").read_text(encoding="utf-8"))
        crash = [s["evidence"]["crash"] for s in steps["steps"] if s["block"] == "ui"]
        check("S7 閃退紀錄指到現場裡那一份", len(crash) == 2 and all(c and c.endswith("crash-report.txt") and Path(c).is_file() for c in crash), str(crash))
        check("S7 結果印得出閃退紀錄", "閃退紀錄" in r.stdout and "crash-report.txt" in r.stdout, r.stdout)
    print("  ✓ t_ios_e2e_run_fail_and_flaky")


def t_ios_e2e_app_identity():
    """[iOS端到端驗收 S8] 裝上的少一個檔、跑完內容換了、識別碼不同、執行權限或連結變了 → 沒判完,不給通過。"""
    for title, flag, word in (("裝上的少一個檔", "drop_file", "模擬器上的 App 跟建出來的不同"), ("跑到一半內容換了", "swap_after", "模擬器上的 App 跟建出來的不同")):
        with tempfile.TemporaryDirectory() as td:
            root, fake, env, script = _ie_env(td)
            (fake / flag).write_text("", encoding="utf-8")
            r = _e2e_script(root, script, env, "run-1")
            check(f"S8 {title} → 回 1、沒判完", r.returncode == 1 and _ie_recs(root)[0]["runs"]["result"] == "unjudged" and word in r.stdout, r.stdout + r.stderr)
    with tempfile.TemporaryDirectory() as td:
        root, fake, env, script = _ie_env(td, files={"App/Info.plist": _IE_PLIST.replace("dev.lab.probe", "dev.lab.other")})
        r = _e2e_script(root, script, env, "run-1")
        check("S8 識別碼跟設定不同 → 沒判完、講兩個識別碼、沒有安裝", r.returncode == 1 and _ie_recs(root)[0]["runs"]["result"] == "unjudged"
              and "dev.lab.other" in r.stdout and "dev.lab.probe" in r.stdout and "simctl install" not in (fake / "xcrun.log").read_text(encoding="utf-8"), r.stdout + r.stderr)
        check("S8 裝不成就不拿舊的 App 跑流程", not (fake / "maestro.log").exists(), r.stdout)
    with tempfile.TemporaryDirectory() as td:
        root, fake, env, script = _ie_env(td, build="true")
        r = _e2e_script(root, script, env, "run-1")
        check("S8 建完找不到 App → 沒判完、講找不到", r.returncode == 1 and _ie_recs(root)[0]["runs"]["result"] == "unjudged" and "build/Lab.app" in r.stdout, r.stdout + r.stderr)
    with tempfile.TemporaryDirectory() as td:
        root, fake, env, script = _ie_env(td, build=f"{{ {_IE_BUILD}; }} && exit 65")
        r = _e2e_script(root, script, env, "run-1")
        check("S8 建置失敗但舊的 App 還在 → 回 1、不安裝、不跑流程", r.returncode == 1 and (root / "build/Lab.app").is_dir()
              and "simctl install" not in (fake / "xcrun.log").read_text(encoding="utf-8") and not (fake / "maestro.log").exists(), r.stdout + r.stderr)
    with tempfile.TemporaryDirectory() as td:
        root, fake, env, script = _ie_env(td)
        (fake / "install_broken").write_text("", encoding="utf-8")
        r = _e2e_script(root, script, env, "run-1")
        check("S8 安裝失敗、模擬器上留著舊的 → 回 1、不跑流程", r.returncode == 1 and "simctl install" in (fake / "xcrun.log").read_text(encoding="utf-8")
              and not (fake / "maestro.log").exists(), r.stdout + r.stderr)
    with tempfile.TemporaryDirectory() as td:
        root, fake, env, script = _ie_env(td, files=_ie_visual_files(), visual=["home_visual"], simulator="iPhone 17")
        (fake / "swap_in_visual").write_text("", encoding="utf-8")
        r = _e2e_script(root, script, env, "run-1")
        check("S8 截圖那時內容換了 → 回 1、沒判完", r.returncode == 1 and _ie_recs(root)[0]["runs"]["result"] == "unjudged" and "模擬器上的 App 跟建出來的不同" in r.stdout, r.stdout + r.stderr)
    # 套件夾雜湊:直接抽出那支函式比
    fn = _ie_script_fn("bundle_sha")
    with tempfile.TemporaryDirectory() as td:
        def mk(name, body="x", mode=0o755, link="a"):
            import os
            d = Path(td) / name
            (d / "Sub").mkdir(parents=True)
            (d / "a").write_text(body, encoding="utf-8")
            (d / "a").chmod(mode)
            os.symlink(link, d / "Sub" / "l")
            return fn(str(d))
        same = mk("one")
        check("S8 內容一樣 → 雜湊一樣", same is not None and mk("two") == same)
        check("S8 內容、連結指向各自改變雜湊", len({same, mk("body", body="y"), mk("link", link="b")}) == 3)
        check("S8 指到資料夾的連結也算進雜湊", fn(str(Path(td) / "one")) and mk("dl1", link="..") != mk("dl2", link="../Sub"))
        check("S8 只差執行權限 → 雜湊一樣(安裝時會拿掉函式庫的)", mk("mode", mode=0o644) == same)
        check("S8 不是資料夾 → 沒有雜湊", fn(str(Path(td) / "nope")) is None)
    print("  ✓ t_ios_e2e_app_identity")


def _ie_old_app(root):
    """上次建好、還留在 build/ 裡的 App(識別碼對得上,多一個這次不會有的檔)。"""
    d = root / "build/Lab.app"
    d.mkdir(parents=True)
    (d / "Info.plist").write_text(_IE_PLIST, encoding="utf-8")
    (d / "Lab").write_text("old\n", encoding="utf-8")
    (d / "old.txt").write_text("old\n", encoding="utf-8")


def t_ios_e2e_stale_app():
    """[iOS端到端驗收 S8] 上次建好的 App 還在、這次其實沒建出來(指令照樣回 0)→ 不拿舊的去驗;這次真的建得出來 → 照常通過。"""
    # 上次建好的 App 還在,這次其實沒建出來:建置指令回 0 也不能拿舊的去驗
    for title, build, word in (("接了管線、失敗被吃掉", "false | cat", "建完找不到"), ("產物放到別處", _IE_BUILD.replace("build/", "build2/"), "建完找不到"),
                               ("只建出半個套件夾", "mkdir -p build/Lab.app/Frameworks | cat", "不是完整的 App")):
        with tempfile.TemporaryDirectory() as td:
            root, fake, env, script = _ie_env(td, build=build, files={".gitignore": ".lumos/artifacts/\nbuild/\nbuild2/\n"})
            _ie_old_app(root)
            r = _e2e_script(root, script, env, "run-1")
            check(f"S8 舊的 App 還在、{title} → 沒判完、不安裝、說原因", r.returncode == 1 and _ie_recs(root)[0]["runs"]["result"] == "unjudged" and word in r.stdout and "logs/build-1.out" in r.stdout
                  and "simctl install" not in (fake / "xcrun.log").read_text(encoding="utf-8") and not (fake / "maestro.log").exists(), r.stdout + r.stderr)
    with tempfile.TemporaryDirectory() as td:   # 清不掉(資料夾唯讀):不往下建、不拿舊的去驗
        root, fake, env, script = _ie_env(td, build="true")
        _ie_old_app(root)
        (root / "build").chmod(0o555)
        (root / "build/Lab.app").chmod(0o555)
        try:
            r = _e2e_script(root, script, env, "run-1")
        finally:
            (root / "build").chmod(0o755)
            (root / "build/Lab.app").chmod(0o755)
        check("S8 舊的 App 清不掉 → 沒判完、不安裝、說清不掉", r.returncode == 1 and _ie_recs(root)[0]["runs"]["result"] == "unjudged" and "清不掉" in r.stdout
              and "simctl install" not in (fake / "xcrun.log").read_text(encoding="utf-8"), r.stdout + r.stderr)
    with tempfile.TemporaryDirectory() as td:
        root, fake, env, script = _ie_env(td)
        _ie_old_app(root)
        r = _e2e_script(root, script, env, "run-1")
        check("S8 舊的 App 還在、這次建得出來 → 通過、舊檔沒混進去", r.returncode == 0 and not (root / "build/Lab.app/old.txt").exists(), r.stdout + r.stderr)
    print("  ✓ t_ios_e2e_stale_app")


def _ie_script_tree(name):
    """範本腳本裡那段 Python 的語法樹。"""
    import ast
    src = (Path(GRAPHCTL).resolve().parent / "templates" / name).read_text(encoding="utf-8")
    return ast.parse(src.split("<<'PY'\n", 1)[1].rsplit("\nPY\n", 1)[0])


def _ie_script_fn(name):
    """從 iOS 執行腳本抽出一支只用標準庫的函式。"""
    import ast
    ns = {}
    exec("import hashlib, os, stat, re, json, plistlib", ns)
    exec(compile(ast.Module([n for n in _ie_script_tree("ios-e2e-run.sh").body if isinstance(n, ast.FunctionDef) and n.name == name], []), "x", "exec"), ns)
    return ns[name]


def _ie_blocked_before_build(root, fake, r, *words):
    return (r.returncode == 2 and r.stderr.count("擋下:") == 1 and all(w in r.stderr for w in words) and not (root / "build").exists()
            and not (fake / "maestro.log").exists() and "simctl install" not in ((fake / "xcrun.log").read_text(encoding="utf-8") if (fake / "xcrun.log").exists() else ""))


def t_ios_e2e_pick_simulator_refused():
    """[iOS端到端驗收 S9] 挑不出一台模擬器、或那一台有人在用 → 建置前擋下並說怎麼辦。"""
    import os
    for title, devs, over, extra, words in (
            ("兩台、沒寫 simulator", (_IE_IPHONE, _IE_IPAD), {}, {}, ("iPhone 17", "iPad mini", "simulator")),
            ("同名兩台、設定寫那個名字", (_IE_IPHONE, _IE_IPHONE_B), {"simulator": "iPhone 17"}, {}, ("LUMOS_E2E_SIMULATOR", "AAAA-1", "AAAA-2")),
            ("只開 iPad、設定寫 iPhone 17", (_IE_IPAD,), {"simulator": "iPhone 17"}, {}, ("iPhone 17", "iPad mini")),
            ("只開 iPhone 17 Pro、設定寫 iPhone 17", (_IE_PRO,), {"simulator": "iPhone 17"}, {}, ("iPhone 17 Pro", "xcrun simctl boot 'iPhone 17'")),
            ("只開手錶", (_IE_WATCH,), {}, {}, ("xcrun simctl boot",)),
            ("那一台還在開機", (_IE_BOOTING,), {}, {}, ("xcrun simctl boot",)),
            ("環境變數那台名字不同", (_IE_IPHONE, _IE_IPAD), {"simulator": "iPhone 17"}, {"LUMOS_E2E_SIMULATOR": "BBBB-1"}, ("iPad mini", "iPhone 17")),
            ("環境變數那台沒開", (_IE_IPHONE,), {}, {"LUMOS_E2E_SIMULATOR": "ZZZZ"}, ("ZZZZ", "LUMOS_E2E_SIMULATOR"))):
        with tempfile.TemporaryDirectory() as td:
            root, fake, env, script = _ie_env(td, *devs, **over)
            r = _e2e_script(root, script, dict(env, **extra))
            check(f"S9 {title} → 建置前擋下、說怎麼辦", _ie_blocked_before_build(root, fake, r, *words), r.stdout + r.stderr)
    with tempfile.TemporaryDirectory() as td:
        root, fake, env, script = _ie_env(td, simulator="iPhone 17")
        _ie_devices(fake)
        r = _e2e_script(root, script, env)
        check("S9 一台都沒開 → 印開機指令(照設定的名字)", _ie_blocked_before_build(root, fake, r, "xcrun simctl boot 'iPhone 17'"), r.stdout + r.stderr)
    with tempfile.TemporaryDirectory() as td:
        root, fake, env, script = _ie_env(td)
        (Path(td) / "locks").mkdir()
        (Path(td) / "locks" / "AAAA-1").write_text(str(os.getpid()), encoding="utf-8")
        r = _e2e_script(root, script, env)
        rp = _e2e_script(root, script, env, "--preflight")
        check("S9 同一台有另一次驗收在跑:只做開跑前檢查也擋", _ie_blocked_before_build(root, fake, rp, "另一次驗收在跑"), rp.stdout + rp.stderr)
        check("S9 同一台有另一次驗收在跑 → 擋下", _ie_blocked_before_build(root, fake, r, "另一次驗收在跑"), r.stdout + r.stderr)
    print("  ✓ t_ios_e2e_pick_simulator_refused")


def t_ios_e2e_pick_simulator_ok():
    """[iOS端到端驗收 S22] 挑得出來的幾種:安裝、流程、截圖都用挑中的那一台,截圖用同一套 Xcode。"""
    import os
    beta = "/Applications/Xcode-beta.app/Contents/Developer"
    for title, devs, over, extra, want in (
            ("兩台、名字對得上一台", (_IE_IPAD, _IE_IPHONE), {"simulator": "iPhone 17"}, {}, "AAAA-1"),
            ("名字開頭相同的兩台、只認整個名字", (_IE_PRO, _IE_IPHONE), {"simulator": "iPhone 17"}, {}, "AAAA-1"),
            ("一台 iPhone 加一台手錶", (_IE_WATCH, _IE_IPHONE), {}, {}, "AAAA-1"),
            ("同名兩台、環境變數指定", (_IE_IPHONE, _IE_IPHONE_B), {"simulator": "iPhone 17"}, {"LUMOS_E2E_SIMULATOR": "AAAA-2"}, "AAAA-2")):
        with tempfile.TemporaryDirectory() as td:
            over = {"simulator": "iPhone 17", **over}
            root, fake, env, script = _ie_env(td, *devs, files=_ie_visual_files(), xcode=beta, visual=["home_visual"], **over)
            r = _e2e_script(root, script, dict(env, **extra), "run-1")
            log = {k: (fake / k).read_text(encoding="utf-8") if (fake / k).exists() else "" for k in ("xcrun.log", "maestro.log", "visual.log")}
            check(f"S22 {title} → 挑中 {want},安裝、流程、截圖都用它", r.returncode == 0 and f"simctl install {want} " in log["xcrun.log"]
                  and log["maestro.log"].startswith(f"--udid {want} ") and log["visual.log"].startswith(f"home_visual|{want}|{beta}|99.5"), r.stdout + r.stderr + str(log))
    with tempfile.TemporaryDirectory() as td:   # MAESTRO= 指到 PATH 以外的那一份:截圖工具包自己叫 maestro,也要叫到同一份
        root, fake, env, script = _ie_env(td, files=_ie_visual_files(), visual=["home_visual"], simulator="iPhone 17")
        own = Path(td) / "own"
        own.mkdir()
        (fake / "maestro").replace(own / "maestro")
        r = _e2e_script(root, script, dict(env, MAESTRO=str(own / "maestro")), "run-1")
        used = (fake / "visual_maestro.log").read_text(encoding="utf-8").strip() if (fake / "visual_maestro.log").exists() else ""
        check("S22 截圖跟流程用同一份 Maestro", r.returncode == 0 and used == str(own / "maestro"), used + r.stdout + r.stderr)
    with tempfile.TemporaryDirectory() as td:   # PATH 上本來就是同一份:不動 PATH,同資料夾的別的工具不能蓋過使用者排在前面的
        files = {**_ie_visual_files(), ".maestro/visual-check.sh": '#!/bin/sh\ncommand -v helper > "$FAKE_DIR/helper.log"\nexit 0\n'}
        root, fake, env, script = _ie_env(td, files=files, visual=["home_visual"], simulator="iPhone 17")
        front = Path(td) / "front"
        front.mkdir()
        for d in (front, fake):
            (d / "helper").write_text("#!/bin/sh\n", encoding="utf-8")
            (d / "helper").chmod(0o755)
        r = _e2e_script(root, script, dict(env, PATH=f"{front}{os.pathsep}{env['PATH']}"), "run-1")
        used = (fake / "helper.log").read_text(encoding="utf-8").strip() if (fake / "helper.log").exists() else ""
        check("S22 PATH 上就是同一份 Maestro → 截圖工具看到的 PATH 順序不變", r.returncode == 0 and used == str(front / "helper"), used + r.stdout + r.stderr)
    with tempfile.TemporaryDirectory() as td:   # 沒寫 simulator、只有一台是 iOS
        root, fake, env, script = _ie_env(td, _IE_WATCH, _IE_IPHONE)
        r = _e2e_script(root, script, env, "--preflight")
        check("S22 沒寫 simulator、只有一台是 iOS → 挑它", r.returncode == 0 and "iPhone 17" in r.stdout and "AAAA-1" in r.stdout, r.stdout + r.stderr)
    print("  ✓ t_ios_e2e_pick_simulator_ok")


def t_ios_e2e_preflight():
    """[iOS端到端驗收 S10] 工具跑不起來、Maestro 太舊或讀不出版本、工具包不是 iOS 版、產物沒被忽略 → 建置前擋下。"""
    vis = {"visual": ["home_visual"], "simulator": "iPhone 17"}
    for title, files, over, flags, words in (
            ("工具包是 Android 版", {**_ie_visual_files(), ".maestro/visual-env.sh": "PLATFORM=android\n"}, vis, {}, ("visual-env.sh", "--platform ios")),
            ("沒裝工具包", {k: v for k, v in _ie_visual_files().items() if k != ".maestro/visual-env.sh"}, vis, {}, ("visual-env.sh",)),
            ("缺基準圖", {k: v for k, v in _ie_visual_files().items() if not k.endswith(".png")}, vis, {}, ("home_visual.png",)),
            ("產物沒被忽略", {".gitignore": "build/\n"}, {}, {}, (".lumos/artifacts/",)),
            ("simctl 跑不起來", None, {}, {"simctl_broken": ""}, ("xcrun simctl",)),
            ("Maestro 2.11.0", None, {}, {"maestro_version": "2.11.0\n"}, ("2.11.0", "2.12")),
            ("Maestro 2.9.0(字串比會放過)", None, {}, {"maestro_version": "2.9.0\n"}, ("2.9.0", "2.12")),
            ("Maestro 1.40.0", None, {}, {"maestro_version": "1.40.0\n"}, ("1.40.0", "2.12")),
            ("Maestro 印空的", None, {}, {"maestro_version": ""}, ("讀不懂",))):
        with tempfile.TemporaryDirectory() as td:
            root, fake, env, script = _ie_env(td, files=files, **over)
            for n, body in flags.items():
                (fake / n).write_text(body, encoding="utf-8")
            r = _e2e_script(root, script, env)
            check(f"S10 {title} → 建置前擋下", _ie_blocked_before_build(root, fake, r, *words), r.stdout + r.stderr)
    for ver in ("2.12\n", "2.12.0\n", "3.0\n", "Checking for updates...\n2.14.0\n"):
        with tempfile.TemporaryDirectory() as td:
            root, fake, env, script = _ie_env(td)
            (fake / "maestro_version").write_text(ver, encoding="utf-8")
            r = _e2e_script(root, script, env, "--preflight")
            check(f"S10 Maestro 印 {ver!r} → 過", r.returncode == 0, r.stdout + r.stderr)
    with tempfile.TemporaryDirectory() as td:
        root, fake, env, script = _ie_env(td)
        for args, word in ((("--no-perf",), "--no-perf"), (("--case", "x.y", "--no-memory"), "--no-memory"), (("a", "b"), "多出來"), (("history.jsonl",), "history.jsonl"),
                           (("History.JSONL",), "本機檢測總表")):
            r = _e2e_script(root, script, env, *args)
            check(f"S10 參數 {args} → 擋下", _ie_blocked_before_build(root, fake, r, word), r.stdout + r.stderr)
        old = root / ".lumos/artifacts/ios/used/steps.json"
        old.parent.mkdir(parents=True)
        old.write_text("old", encoding="utf-8")
        r = _e2e_script(root, script, env, "used")
        check("S10 run-id 用過 → 擋下、上次的現場不動", r.returncode == 2 and "used" in r.stderr and old.read_text(encoding="utf-8") == "old"
              and not (root / "build").exists(), r.stdout + r.stderr)
        (root / "App/A.swift").write_text("dirty\n", encoding="utf-8")
        r = _e2e_script(root, script, env)
        check("S10 工作目錄有沒提交的改動 → 擋下", _ie_blocked_before_build(root, fake, r), r.stdout + r.stderr)
    print("  ✓ t_ios_e2e_preflight")


def t_ios_e2e_preflight_target():
    """[iOS端到端驗收 S10] 驗的不會是這個 App、或舊的 App 清不得 → 建置前擋下;合理的寫法不誤擋。"""
    import os
    vis = {"visual": ["home_visual"], "simulator": "iPhone 17"}
    for title, files, over, words in (
            ("App 套件夾沒被忽略(建置前要清掉它)", {".gitignore": ".lumos/artifacts/\n"}, {}, ("build/Lab.app", ".gitignore")),
            ("流程檔開頭先寫一行 ---、開的是別的 App", {".maestro/login.yaml": "# 登入\n---\nappId: dev.lab.other\n---\n- launchApp\n"}, {}, (".maestro/login.yaml", "dev.lab.other")),
            ("流程開的是別的 App", {".maestro/login.yaml": "name: x\nappId: 'dev.lab.other'  # 舊的\n---\n- launchApp\n"}, {}, (".maestro/login.yaml", "dev.lab.other", "dev.lab.probe")),
            ("截圖流程開的是別的 App", {**_ie_visual_files(), ".maestro/home_visual.yaml": "appId: dev.lab.other\n---\n- launchApp\n"}, vis, (".maestro/home_visual.yaml", "dev.lab.other"))):
        with tempfile.TemporaryDirectory() as td:
            root, fake, env, script = _ie_env(td, files=files, **over)
            r = _e2e_script(root, script, env)
            check(f"S10 {title} → 建置前擋下", _ie_blocked_before_build(root, fake, r, *words), r.stdout + r.stderr)
    for title, body in (("加引號與註解", 'appId: "dev.lab.probe" # x\n---\n- launchApp\n'), ("用變數", "appId: ${APP_ID}\n---\n- launchApp\n"),
                        ("步驟裡另開別的 App", "appId: dev.lab.probe\n---\n- launchApp:\n    appId: com.apple.Preferences\n"), ("沒寫", "name: x\n---\n- launchApp\n"),
                        ("沒寫、檔頭先寫一行 ---", "---\nname: x\n---\n- launchApp:\n    appId: com.apple.Preferences\n")):
        with tempfile.TemporaryDirectory() as td:
            root, _fake, env, script = _ie_env(td, files={".maestro/login.yaml": body})
            r = _e2e_script(root, script, env, "--preflight")
            check(f"S10 流程的 appId {title} → 不誤擋", r.returncode == 0, r.stdout + r.stderr)
    for title, vis_on, want in (("有截圖 → 擋", True, 2), ("沒有截圖 → 不擋", False, 0)):   # 工具包固定叫 maestro 這個名字
        with tempfile.TemporaryDirectory() as td:
            root, fake, env, script = _ie_env(td, **({"files": _ie_visual_files(), **vis} if vis_on else {}))
            (fake / "maestro").rename(fake / "maestro-beta")
            r = _e2e_script(root, script, dict(env, MAESTRO=str(fake / "maestro-beta")), "--preflight")
            check(f"S10 MAESTRO= 指的檔名不叫 maestro、{title}", r.returncode == want and ("maestro-beta" in r.stderr) == vis_on, r.stdout + r.stderr)
    with tempfile.TemporaryDirectory() as td:   # 忽略規則只蓋到 Info.plist:同資料夾進版控的檔不能被建置前的清除刪掉
        root, fake, env, script = _ie_env(td, files={".gitignore": ".lumos/artifacts/\nInfo.plist\n", "build/Lab.app/keep.txt": "x\n"})
        r = _e2e_script(root, script, env)
        check("S10 App 套件夾底下有進版控的檔 → 建置前擋下、那支檔還在", r.returncode == 2 and "build/Lab.app" in r.stderr and "進版控" in r.stderr
              and (root / "build/Lab.app/keep.txt").is_file(), r.stdout + r.stderr)
    with tempfile.TemporaryDirectory() as td:   # App 套件夾是捷徑:清不得、也分不出這次建的是哪一份
        root, fake, env, script = _ie_env(td)
        keep = Path(td) / "keep.app"
        keep.mkdir()
        (keep / "Info.plist").write_text(_IE_PLIST, encoding="utf-8")
        (root / "build").mkdir()
        os.symlink(keep, root / "build/Lab.app")
        r = _e2e_script(root, script, env)
        check("S10 App 套件夾是捷徑 → 建置前擋下、原本那份不動", r.returncode == 2 and "build/Lab.app" in r.stderr and (keep / "Info.plist").is_file()
              and "simctl install" not in (fake / "xcrun.log").read_text(encoding="utf-8"), r.stdout + r.stderr)
    print("  ✓ t_ios_e2e_preflight_target")


def _ie_term_when(root, fake, env, script, flag, *args):
    """跑執行腳本,等 fake/<flag> 出現(假工具寫的)就送 TERM → (回傳碼, 印出的字, 有沒有等到)。"""
    import signal, subprocess, time
    p = subprocess.Popen(["sh", str(script), *args], cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    end = time.monotonic() + 60
    while not (fake / flag).exists() and time.monotonic() < end and p.poll() is None:
        time.sleep(0.05)
    seen = (fake / flag).exists()
    time.sleep(0.2)
    p.send_signal(signal.SIGTERM)
    out, _ = p.communicate(timeout=60)
    return p.returncode, out, seen


def t_ios_e2e_interrupt():
    """[iOS端到端驗收 S11] 第一支流程跑到一半送 TERM → 子程序收掉、鎖放掉、記成沒判完、回 2;有截圖的專案、還沒開跑時也一樣。"""
    import os, time
    vis = {"files": _ie_visual_files(), "visual": ["home_visual"], "simulator": "iPhone 17"}
    for title, over in (("沒有截圖", {}), ("有截圖", vis)):
        with tempfile.TemporaryDirectory() as td:
            root, fake, env, script = _ie_env(td, **over)
            (fake / "maestro_sleep").write_text("", encoding="utf-8")
            rc, out, seen = _ie_term_when(root, fake, env, script, "maestro_pid", "run-1")
            check(f"★前置★ {title}:流程跑到一半", seen)
            check(f"S11 {title}:回 2、記成沒判完", rc == 2 and _ie_recs(root)[0]["runs"]["result"] == "unjudged" and "這次驗收被中斷" in out, out)
            check(f"S11 {title}:鎖放掉了", not any((Path(td) / "locks").iterdir()))
            pid, gone = int((fake / "maestro_pid").read_text()), False
            for _ in range(100):
                try:
                    os.kill(pid, 0)
                except ProcessLookupError:
                    gone = True
                    break
                time.sleep(0.05)
            check(f"S11 {title}:流程的子程序不在了", gone)
    with tempfile.TemporaryDirectory() as td:   # 截圖真的比過而且沒過:照舊是沒過,不能跟著變成沒判完
        root, fake, env, script = _ie_env(td, **{**vis, "files": {**_ie_visual_files(), ".maestro/visual-check.sh": "#!/bin/sh\necho 相符率 90.0%\nexit 1\n"}})
        r = _e2e_script(root, script, env, "run-1")
        check("S11 截圖比過、沒過 → 照舊記成沒過", r.returncode == 1 and _ie_recs(root)[0]["runs"]["result"] == "fail", r.stdout + r.stderr)
    with tempfile.TemporaryDirectory() as td:   # 還在開跑前檢查(問 Maestro 版本)就被中斷
        root, fake, env, script = _ie_env(td)
        (fake / "version_sleep").write_text("", encoding="utf-8")
        rc, out, seen = _ie_term_when(root, fake, env, script, "version_asked", "run-1")
        check("S11 還沒開跑就被中斷 → 回 2、說沒寫任何東西、不印堆疊", seen and rc == 2 and "還沒開跑就被中斷" in out and "Traceback" not in out and _ie_recs(root) == []
              and not (root / ".lumos/artifacts/ios").exists(), out)
    print("  ✓ t_ios_e2e_interrupt")


_IE_SHARED = ("say", "die", "Terminated", "stop_listening", "on_term", "on_int", "signal_group", "kill_group", "run", "lumos", "pid_alive", "lock_path", "lock_holder",
              "take_lock", "flows_to_run", "screens_to_run", "judge", "drop_lock", "clear_toolkit_lock", "select", "maestro_has_evidence_flags", "threshold_arg", "now", "mark_red")


def _ie_units(tree):
    """語法樹 → {名字: 去掉說明文字的樹};Steps 只收 save 與 step。"""
    import ast
    out = {}
    for n in tree.body:
        if isinstance(n, ast.ClassDef) and n.name == "Steps":
            out.update({f"Steps.{x.name}": x for x in n.body if isinstance(x, ast.FunctionDef) and x.name in ("save", "step", "fail")})
        elif isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            out[n.name] = n
    for n in out.values():
        if ast.get_docstring(n) is not None:
            n.body = n.body[1:]
    return {k: ast.dump(n) for k, n in out.items()}


def _ie_diff(ios, android):
    want = (*_IE_SHARED, "Steps.save", "Steps.step", "Steps.fail")
    return [k for k in want if k not in ios or k not in android or ios[k] != android[k]]


def t_ios_e2e_shared_helpers_same():
    """[iOS端到端驗收 S12] 兩支執行腳本照抄的函式要一樣(去掉說明文字比語法樹);改掉其中一行時點得出是哪一支。"""
    import ast
    a, i = _ie_script_tree("android-e2e-run.sh"), _ie_script_tree("ios-e2e-run.sh")
    ua = _ie_units(a)
    check("S12 兩邊一樣", _ie_diff(_ie_units(i), ua) == [], str(_ie_diff(_ie_units(i), ua)))
    src = (Path(GRAPHCTL).resolve().parent / "templates" / "ios-e2e-run.sh").read_text(encoding="utf-8")
    body = src.split("<<'PY'\n", 1)[1].rsplit("\nPY\n", 1)[0]
    line = "        f.write(str(os.getpid()))"
    check("★前置★ 拿來改的那一行只有一處", body.count(line.strip()) == 1)
    got = _ie_diff(_ie_units(ast.parse(body.replace("f.write(str(os.getpid()))", "f.write(\"1\")"))), ua)
    check("S12 改掉 take_lock 一行 → 點名 take_lock", got == ["take_lock"], str(got))
    print("  ✓ t_ios_e2e_shared_helpers_same")


def t_ios_e2e_platform_mismatch():
    """[iOS端到端驗收 S13] 腳本跟設定的平台不同 → 回 2、不寫紀錄、說改用哪一支;兩個方向、兩段判定都要。"""
    with tempfile.TemporaryDirectory() as td:
        root, _fake, env, _s = _ie_env(td)
        sh = Path(GRAPHCTL).resolve().parent / "templates" / "android-e2e-run.sh"
        r = _e2e_script(root, sh, env)
        check("S13 iOS 設定配 Android 腳本 → 回 2、說改用 iOS 那支", r.returncode == 2 and "ios-e2e-run.sh" in r.stderr and _ie_recs(root) == [], r.stdout + r.stderr)
        r = _e2e_run(root, "android-e2e", "judge", str(_ie_steps(root, platform=None)), "--repo", str(root), "--history")
        check("S13 steps.json 沒有 platform、設定是 iOS → 回 2、不寫、說改用 iOS 那支", r.returncode == 2 and "ios-e2e-run.sh" in r.stderr and _ie_recs(root) == [], r.stdout + r.stderr)
        r = _e2e_run(root, "android-e2e", "judge", str(_ie_steps(root, "r2", platform=["ios"])), "--repo", str(root))
        check("S13 platform 欄形狀不對 → 回 2、不出錯", r.returncode == 2 and "Traceback" not in r.stderr and _ie_recs(root) == [], r.stderr)
    with tempfile.TemporaryDirectory() as td:
        root = _e2e_proj(td)
        r = _e2e_script(root, Path(GRAPHCTL).resolve().parent / "templates" / "ios-e2e-run.sh", _e2eg_env())
        check("S13 Android 設定配 iOS 腳本 → 回 2、說改用 Android 那支", r.returncode == 2 and "android-e2e-run.sh" in r.stderr, r.stdout + r.stderr)
        rd = _ie_steps(root, sub="android")
        r = _e2e_run(root, "android-e2e", "judge", str(rd), "--repo", str(root))
        check("S13 iOS 的結果配 Android 設定 → 回 2、不寫、說改用 Android 那支", r.returncode == 2 and "android-e2e-run.sh" in r.stderr and _ie_recs(root) == [], r.stdout + r.stderr)
    print("  ✓ t_ios_e2e_platform_mismatch")


def t_ios_e2e_by_feature():
    """[iOS端到端驗收 S20] 按功能跑:每一筆帶 platform 與裝置欄,推送靠它不擋;平台不符同樣拒寫。"""
    with tempfile.TemporaryDirectory() as td:
        root, _fake, env, script = _ie_env(td, features=_IE_FEATS)
        _e2eg_commit(root, {"App/A.swift": "a2\n"})
        r = _e2e_script(root, script, env, "--feature", "login", "run-1")
        fr = (_ie_recs(root)[0].get("feature_runs") or {}).get("login.ok") or {} if _ie_recs(root) else {}
        check("S20 那一筆有 platform 與裝置欄", r.returncode == 0 and fr.get("platform") == "ios" and (fr.get("device") or {}).get("kind") == "simulator"
              and fr.get("result") == "pass", r.stdout + r.stderr)
        check("S20 印的提交指令講 iOS", "記錄 iOS 端到端驗收" in r.stdout and _ie_clean_words(r.stdout + r.stderr) == [], r.stdout)
        _e2e_tgit(root, "add", "-A")
        _e2e_tgit(root, "commit", "-qm", "rec")
        d = _ie_eval(root)
        check("S20 推送靠它不擋", d["status"] == "pass-by-feature", str(d)[:300])
    with tempfile.TemporaryDirectory() as td:
        root = _ie_proj(td, features=_IE_FEATS)
        r = _e2e_run(root, "android-e2e", "judge", str(_ie_steps(root, platform=None, selection=_IE_SEL)), "--repo", str(root), "--no-record")
        check("S20 按功能跑、沒有 platform、設定是 iOS → 回 2、不寫", r.returncode == 2 and "ios-e2e-run.sh" in r.stderr and _ie_recs(root) == [], r.stdout + r.stderr)
    with tempfile.TemporaryDirectory() as td:   # Android 的那一筆不多寫
        root, _fake, env, script = _e2e_feat_env(td)
        r = _e2e_script(root, script, env, "--case", "login.ok", "run-1")
        fr = _ie_recs(root)[0]["feature_runs"]["login.ok"]
        check("S20 Android 那一筆不多寫兩欄", r.returncode == 0 and "platform" not in fr and "device" not in fr, str(fr))
    print("  ✓ t_ios_e2e_by_feature")


def t_ios_e2e_history_place():
    """[iOS端到端驗收 S21] iOS 專案的總表寫在、也讀自 iOS 產物資料夾;Android 專案照舊;設定讀不懂用 Android 的。"""
    import json
    with tempfile.TemporaryDirectory() as td:
        root, fake, env, script = _ie_env(td)
        (fake / "rcs").write_text("1 0", encoding="utf-8")
        _e2e_script(root, script, env, "run-1")
        p = root / ".lumos/artifacts/ios/history.jsonl"
        rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []
        check("S21 iOS 的總表多一行、證據也在 ios 底下", len(rows) == 1 and rows[0]["evidence"] == ".lumos/artifacts/ios/run-1", str(rows))
        check("S21 沒有 Android 的產物資料夾", not (root / ".lumos/artifacts/android").exists())
        r = _e2e_run(root, "android-e2e", "history", "--repo", str(root))
        check("S21 history 讀得到、不講 Android", r.returncode == 0 and "run-1" in r.stdout and _ie_clean_words(r.stdout + r.stderr) == [], r.stdout + r.stderr)
        r = _e2e_run(root, "android-e2e", "history", "--repo", str(root), "--flaky")
        check("S21 不穩帳讀得到", r.returncode == 0 and "login" in r.stdout, r.stdout + r.stderr)
        (root / ".lumos/macrobench.json").write_text("{壞", encoding="utf-8")
        r = _e2e_run(root, "android-e2e", "history", "--repo", str(root))
        check("S21 設定讀不懂 → 照舊找 Android 的、不出錯", r.returncode == 0 and "還沒有檢測紀錄" in r.stdout, r.stdout + r.stderr)
    with tempfile.TemporaryDirectory() as td:
        root = _e2e_proj(td)
        ui, files = _e2e_ui(0, _E2E_JUNIT_OK)
        _e2e_run(root, "android-e2e", "judge", str(_e2e_steps(root, _E2E_BASE_STEPS + ui, files=files)), "--repo", str(root), "--history")
        rows = [json.loads(x) for x in (root / ".lumos/artifacts/android/history.jsonl").read_text(encoding="utf-8").splitlines()]
        check("S21 Android 照舊", rows[0]["evidence"] == ".lumos/artifacts/android/r1" and not (root / ".lumos/artifacts/ios").exists(), str(rows))
    print("  ✓ t_ios_e2e_history_place")


def t_ios_e2e_wording():
    """[iOS端到端驗收 S26] 判定、放行、查歷史、涵蓋報告印的字講 iOS,不出現 Android、實機、APK。"""
    with tempfile.TemporaryDirectory() as td:
        root = _ie_proj(td, vault=True)
        outs = {}
        for name, args in (("雜湊不同", ("judge", str(_ie_steps(root, "r1", apk=("a", "b", "a"))))), ("雜湊沒記全", ("judge", str(_ie_steps(root, "r2", apk=("a", None, "a"))))),
                           ("沒給目錄", ("judge",)), ("放行", ("waive", "--note", "流程本身沒問題,是測試機器的事")), ("放行清單", ("waive", "--list")),
                           ("歷史", ("history",)), ("涵蓋", ("coverage",)), ("兩種說法", ("check",))):
            r = _e2eg_run(root, "android-e2e", *args, "--repo", str(root))
            outs[name] = r.stdout + r.stderr
            check(f"S26 {name}:不出現 Android、實機、APK", outs[name] and _ie_clean_words(outs[name]) == [], outs[name])
        check("S26 雜湊不同講模擬器上的 App", "模擬器上的 App 跟建出來的不同" in outs["雜湊不同"] and "iOS 端到端驗收" in outs["雜湊不同"], outs["雜湊不同"])
        check("S26 沒給目錄時指到 ios 產物資料夾", ".lumos/artifacts/ios/" in outs["沒給目錄"], outs["沒給目錄"])
        check("S26 放行的提交訊息講 iOS", "放行 iOS 端到端驗收" in outs["放行"], outs["放行"])
    with tempfile.TemporaryDirectory() as td:   # 有功能對照表:涵蓋報告走得到正文,不是停在「沒有 features」
        root = _ie_proj(td, vault=True, features=_IE_FEATS)
        r = _e2eg_run(root, "android-e2e", "coverage", "--repo", str(root))
        out = r.stdout + r.stderr
        check("S26 涵蓋報告正文:不出現 Android、實機、APK", "login" in out and _ie_clean_words(out) == [], out)
    print("  ✓ t_ios_e2e_wording")


def t_ios_e2e_gate_no_record():
    """[iOS端到端驗收 S14] 改了 App 沒有通過的紀錄 → 擋,訊息講 iOS、模擬器與 iOS 的腳本;補上紀錄 → 不擋。"""
    m = _load_lumos()
    with tempfile.TemporaryDirectory() as td:
        root = _ie_proj(td)
        _e2eg_commit(root, {"App/A.swift": "a2\n"})
        d = _ie_eval(root, m)
        say = _tqg_say(m._cl_say_e2e_block, {"android_e2e": d})
        check("S14 沒紀錄 → 擋", d["status"] == "blocked" and d.get("platform") == "ios", str(d)[:300])
        check("S14 訊息講 iOS、模擬器、iOS 的腳本", "擋下:iOS 端到端驗收——" in say and "模擬器" in say and _IE_RUN in say, say)
        check("S14 訊息不出現 Android、實機、APK", _ie_clean_words(say + d["reason"]) == [], say)
        fp = _e2eg_fp(root)
        _e2eg_rec(root, fp, runs=_e2eg_runs(flows=(".maestro/login.yaml",)), commit=False)
        say = _tqg_say(m._cl_say_e2e_block, {"android_e2e": _ie_eval(root, m)})
        check("S14 紀錄還沒提交 → 印的提交訊息講 iOS", "記錄 iOS 端到端驗收" in say and _ie_clean_words(say) == [], say)
        _e2e_tgit(root, "add", "-A")
        _e2e_tgit(root, "commit", "-qm", "rec")
        check("S14 有通過的紀錄 → 不擋", _ie_eval(root, m)["status"] == "pass", str(_ie_eval(root, m))[:300])
        r = _e2eg_cl(root)
        check("S14 推送檢查放行、那一行講 iOS", r.returncode == 0 and "iOS 端到端驗收:" in r.stdout and "Android 端到端驗收" not in r.stdout, r.stdout + r.stderr)
        for env in ({"CI": "1"}, {"LUMOS_SKIP_ANDROID_E2E": "1"}):
            r = _e2eg_cl(root, env, hook="CI" not in env)   # 雲端那個出口只有雲端的叫法走得到
            check(f"S14 {next(iter(env))} 時的提醒行講 iOS", "iOS 端到端驗收" in r.stdout + r.stderr and "Android 端到端驗收" not in r.stdout + r.stderr, r.stdout + r.stderr)
    with tempfile.TemporaryDirectory() as td:   # 按功能那條路與零檢查以外的「接下來」:也用 iOS 的腳本
        root = _ie_proj(td, features=_IE_FEATS)
        _e2eg_commit(root, {"App/A.swift": "a2\n"})
        say = _tqg_say(m._cl_say_e2e_block, {"android_e2e": _ie_eval(root, m)})
        check("S14 按功能的指令也是 iOS 的腳本", f"{_IE_RUN} --case login.ok" in say and _ie_clean_words(say) == [], say)
    with tempfile.TemporaryDirectory() as td:   # 設定檔在這一版讀不懂:還沒認出平台就擋下,字一樣要講 iOS
        root = _ie_proj(td)
        _e2eg_commit(root, {".lumos/macrobench.json": "{壞"})
        for title, wt in (("工作目錄也壞", None), ("工作目錄已經修好", True)):
            if wt:
                _e2e_tgit(root, "checkout", "-q", "main", "--", ".lumos/macrobench.json")
            d = _ie_eval(root, m)
            say = _tqg_say(m._cl_say_e2e_block, {"android_e2e": d})
            check(f"S14 設定檔讀不懂、{title} → 擋、講 iOS", d["status"] == "blocked" and "iOS 端到端驗收" in say and _ie_clean_words(say) == [], say)
        say = _tqg_say(m._cl_say_e2e_block, {"android_e2e": _ie_eval(root, m, "f" * 40)})
        check("S14 連要推的提交都讀不到 → 講 iOS", "擋下:iOS 端到端驗收——讀不到" in say and _ie_clean_words(say) == [], say)
    with tempfile.TemporaryDirectory() as td:   # 這一版刪掉驗收設定:字照主線的平台
        root = _ie_proj(td)
        _e2e_set_cfg(root, lambda c: (c.pop("e2e"), c.update(results_dirs=["a"])), commit="drop")
        d = _ie_eval(root, m)
        say = _tqg_say(m._cl_say_e2e_block, {"android_e2e": d})
        check("S14 刪掉驗收設定 → 講 iOS", d.get("removed") and "iOS 端到端驗收" in say and _ie_clean_words(say) == [], say)
    print("  ✓ t_ios_e2e_gate_no_record")


def t_ios_e2e_push_hook_wording():
    """[iOS端到端驗收 S24] 擋下時 git push 掛鉤印的整段(含最後的逃生路)不講 Android 端到端驗收。"""
    import re
    hook = (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push").read_text(encoding="utf-8")
    esc = next((ln for ln in hook.splitlines() if "逃生路依上面" in ln), "")
    said = [ln for ln in hook.splitlines() if "Android" in ln and not ln.lstrip().startswith("#")]
    check("S24 掛鉤自己印的字沒有一行講 Android", said == [], str(said)[:300])
    check("S24 逃生路那段用不分平台的字", "端到端驗收 →" in esc and "Android 端到端驗收" not in esc and "lumos android-e2e waive" in esc, esc[-300:])
    with tempfile.TemporaryDirectory() as td:
        root = _ie_proj(td)
        _e2eg_commit(root, {"App/A.swift": "a2\n"})
        r = _e2eg_cl(root)
        out = r.stdout + r.stderr
        shown = re.sub(r"\s+", " ", out + esc)
        check("S24 掛鉤轉印的內容加逃生路 → 有端到端驗收、沒有 Android 端到端驗收", r.returncode == 1 and "端到端驗收" in shown and "Android 端到端驗收" not in shown, out)
        r = _e2eg_cl(root, {"LUMOS_SKIP_ANDROID_E2E": "1"})
        check("★前置★ 只有這一道擋", r.returncode == 0, r.stdout + r.stderr)
    entry = (Path(GRAPHCTL).resolve().parent / "hooks" / "claude" / "lumos-entry-hook.py").read_text(encoding="utf-8")
    check("S24 開場掛鉤的提醒行不分平台", "筆端到端驗收的 AI 放行還沒人看過" in entry and "Android 端到端驗收" not in entry)
    print("  ✓ t_ios_e2e_push_hook_wording")


def _ie_unc(root, m=None):
    """→ (整份結果, 沒涵蓋的檔清單或 None)。"""
    d = _ie_eval(root, m)
    return d, d.get("uncovered_files")


def _ie_submodule(root, path, sha="1" * 40, ignore=False, base=False):
    """放一個子模組指標(只有指標,不真的有那個 repo)並提交。"""
    if ignore:
        (root / ".gitmodules").write_text(f'[submodule "x"]\n\tpath = {path}\n\turl = ./x\n\tignore = all\n', encoding="utf-8")
        _e2e_tgit(root, "add", ".gitmodules")
    _e2e_tgit(root, "update-index", "--add", "--cacheinfo", f"160000,{sha},{path}")
    _e2e_tgit(root, "commit", "-qm", "sub")
    if base:
        _e2e_tgit(root, "branch", "-f", "main", "HEAD")


def t_ios_e2e_gate_uncovered_blocks():
    """[iOS端到端驗收 S15] 改到驗收設定沒涵蓋的檔 → 擋、分組列、講兩條出路;不論副檔名,含子模組指標。"""
    m = _load_lumos()
    for title, files, groups in (
            ("本地套件", {"Packages/Pay/Sources/Pay/Pay.swift": "p\n"}, ["Packages"]),
            ("根層的建置與相依檔", {"Podfile.lock": "x\n", "project.yml": "y\n"}, ["Podfile.lock", "project.yml"]),
            ("JS 與 Kotlin", {"Shared/Resources/bridge.js": "x\n", "common/src/A.kt": "y\n"}, ["Shared", "common"]),
            ("專案檔與圖片", {"App.xcodeproj/project.pbxproj": "x\n", "Shared/Icons.xcassets/a.imageset/a.png": "y\n"}, ["App.xcodeproj", "Shared"])):
        with tempfile.TemporaryDirectory() as td:
            root = _ie_proj(td)
            _e2eg_commit(root, files)
            d, got = _ie_unc(root, m)
            check(f"S15 {title} → 擋、清單完整", d["status"] == "blocked" and got == sorted(files) and d.get("gate_code") == "uncovered-file" and d.get("gate_classes") == ["uncovered-file"], str(d)[:400])
            check(f"S15 {title} → 原因點名每一組與兩條出路", all(g in d["reason"] for g in groups) and "e2e.app_dirs" in d["reason"] and "e2e.non_app_dirs" in d["reason"], d["reason"])
    say = _tqg_say(m._cl_say_e2e_block, {"android_e2e": d})
    check("S15 擋下訊息:在意的原因與接下來", "工具分不出" in say and "會進 App:" in say and "不進 App" in say and "git merge <主線>" in say and "waive" not in say and _ie_clean_words(say) == [], say)
    with tempfile.TemporaryDirectory() as td:
        root = _ie_proj(td, files={"Packages/Pay/Package.swift": "x\n"})
        _e2eg_commit(root, {"Packages/Pay/Sources/Pay/Pay.swift": "p\n"})
        d, _g = _ie_unc(root, m)
        check("S15 有 Package.swift 的套件 → 列套件資料夾", "Packages/Pay(" in d["reason"], d["reason"])
    for title, kw in (("子模組換指標", {}), ("子模組換指標、另寫 ignore = all", {"ignore": True})):
        with tempfile.TemporaryDirectory() as td:
            root = _ie_proj(td)
            _e2e_tgit(root, "checkout", "-q", "main")
            _ie_submodule(root, "Packages/Pay", **kw)
            _e2e_tgit(root, "checkout", "-q", "feat")
            _e2e_tgit(root, "reset", "-q", "--hard", "main")
            _e2e_tgit(root, "update-index", "--cacheinfo", f"160000,{'2' * 40},Packages/Pay")
            _e2e_tgit(root, "commit", "-qm", "bump")
            d, got = _ie_unc(root, m)
            check(f"S15 {title} → 擋、列 Packages/Pay", d["status"] == "blocked" and got == ["Packages/Pay"] and "Packages/Pay" in d["reason"], str(d)[:400])
    with tempfile.TemporaryDirectory() as td:
        root = _ie_proj(td)
        _e2eg_commit(root, {**{f"A/f{i:02d}.swift": "x\n" for i in range(30)}, "B/b.swift": "x\n", "C/c.swift": "x\n"})
        d, got = _ie_unc(root, m)
        check("S15 三組都列、A 標 30 支", all(w in d["reason"] for w in ("A(30 支", "B(例:B/b.swift", "C(例:C/c.swift")) and len(got) == 32, d["reason"])
    with tempfile.TemporaryDirectory() as td:
        root = _ie_proj(td)
        _e2eg_commit(root, {f"D{i:02d}/x.swift": "x\n" for i in range(12)})
        d, got = _ie_unc(root, m)
        check("S15 十二組 → 列十組、寫共 12 組、清單完整", "D09(" in d["reason"] and "D10(" not in d["reason"] and "共 12 組" in d["reason"] and len(got) == 12, d["reason"])
    with tempfile.TemporaryDirectory() as td:
        root = _ie_proj(td)
        _e2eg_commit(root, {"Odd*Dir/x.swift": "x\n", "B/b.swift": "x\n"})
        d, _g = _ie_unc(root, m)
        say = _tqg_say(m._cl_say_e2e_block, {"android_e2e": d})
        check("S15 路徑寫不進設定的另外點名", d.get("unlistable_files") == ["Odd*Dir"] and "先改檔名或搬位置再推" in d["reason"] and "先改檔名或搬位置再推" in say, str(d)[:500])
    with tempfile.TemporaryDirectory() as td:   # 列不出檔案樹:判不清就擋
        root = _ie_proj(td)
        _e2eg_commit(root, {"B/b.swift": "x\n"})
        m2 = _load_lumos()
        m2._e2e_ios_tree = lambda *a, **k: None
        d, _g = _ie_unc(root, m2)
        check("S15 列不出檔案樹 → 擋", d["status"] == "blocked" and "git 失敗或逾時" in d["reason"] and _g is None, str(d)[:300])
    print("  ✓ t_ios_e2e_gate_uncovered_blocks")


def t_ios_e2e_gate_uncovered_skips():
    """[iOS端到端驗收 S25] 說明檔、點開頭的設定、non_app_dirs 包住的檔 → 不因沒涵蓋而擋;Gradle 那兩條不跑。"""
    for title, over, files in (
            ("說明與點開頭", {}, {"README.md": "r2\n", "Notes/x.MARKDOWN": "r\n", ".github/workflows/ci.yml": "x\n", ".lumos/vendored.json": "{}\n", ".swiftlint.yml": "x\n"}),
            ("工具資料夾", {"non_app_dirs": ["Tools", "governance"]}, {"Tools/gen.swift": "x\n", "governance/a/b.json": "{}\n"}),
            ("單一檔", {"non_app_dirs": ["Gemfile"]}, {"Gemfile": "x\n"}),
            ("Android 子專案", {"non_app_dirs": ["android"]}, {"android/app/build.gradle": "x\n", "android/settings.gradle": "x\n", "android/build.gradle": "x\n"}),
            ("被 exclude 扣掉的", {"exclude": ["App/AppTests"]}, {"App/AppTests/T.swift": "t\n"})):
        with tempfile.TemporaryDirectory() as td:
            root = _ie_proj(td, **over)
            _e2eg_commit(root, files)
            d, got = _ie_unc(root)
            check(f"S25 {title} → 不要求", got is None and d["status"] == "not-required", str(d)[:300])
    with tempfile.TemporaryDirectory() as td:   # 驗收流程不放在點開頭的資料夾:它是驗收素材,改了要重驗,但不算沒涵蓋
        root = _ie_proj(td, files={"flows/login.yaml": "a\n"}, flows=["flows/login.yaml"])
        _e2eg_commit(root, {"flows/login.yaml": "b\n"})
        d, got = _ie_unc(root)
        check("S25 改驗收流程 → 要求重驗、不說沒涵蓋", got is None and d["status"] == "blocked" and d.get("need") == "full", str(d)[:300])
    with tempfile.TemporaryDirectory() as td:   # 只有第一段以點開頭才略過:埋在別的資料夾裡的點開頭路徑照樣要歸類
        root = _ie_proj(td)
        _e2eg_commit(root, {"Shared/.config/x.json": "{}\n", "Shared/.swiftlint.yml": "x\n"})
        d, got = _ie_unc(root)
        check("S25 點開頭的在別的資料夾底下 → 照樣擋", d["status"] == "blocked" and got == ["Shared/.config/x.json", "Shared/.swiftlint.yml"], str(d)[:300])
    print("  ✓ t_ios_e2e_gate_uncovered_skips")


def t_ios_e2e_gate_non_app_boundary():
    """[iOS端到端驗收 S18] non_app_dirs 的一項停在下一個 Package.swift 或子模組。"""
    pkg = {"Packages/Pay/Package.swift": "x\n", "Packages/Pay/Sources/Pay/Pay.swift": "p\n", "Packages/notes.txt": "n\n"}
    for title, non, files, want in (
            ("外層資料夾", ["Packages"], {"Packages/Pay/Sources/Pay/Pay.swift": "p2\n"}, ["Packages/Pay/Sources/Pay/Pay.swift"]),
            ("套件自己", ["Packages/Pay"], {"Packages/Pay/Sources/Pay/Pay.swift": "p2\n"}, None),
            ("套件裡的測試資料夾", ["Packages/Pay/Tests"], {"Packages/Pay/Tests/T.swift": "t\n"}, None),
            ("套件裡測試以外的", ["Packages/Pay/Tests"], {"Packages/Pay/Sources/Pay/Pay.swift": "p2\n"}, ["Packages/Pay/Sources/Pay/Pay.swift"]),
            ("不屬於套件的檔", ["Packages"], {"Packages/notes.txt": "n2\n"}, None),
            ("Package.swift 自己", ["Packages"], {"Packages/Pay/Package.swift": "y\n"}, ["Packages/Pay/Package.swift"])):
        with tempfile.TemporaryDirectory() as td:
            root = _ie_proj(td, files=pkg, non_app_dirs=non)
            _e2eg_commit(root, files)
            d, got = _ie_unc(root)
            check(f"S18 {title} → {want}", got == want, str(d)[:300])
            if title == "外層資料夾":
                check("S18 講明外層列了不算", "Packages/Pay" in d["reason"] and "外層" in d["reason"], d["reason"])
    with tempfile.TemporaryDirectory() as td:   # 檔名只是結尾像 Package.swift:不是套件的邊界
        root = _ie_proj(td, files={"Tools/gen/MyPackage.swift": "x\n"}, non_app_dirs=["Tools"])
        _e2eg_commit(root, {"Tools/gen/a.swift": "a\n"})
        d, got = _ie_unc(root)
        check("S18 MyPackage.swift 不算套件邊界 → 外層那一項照樣管得到", got is None and d["status"] == "not-required", str(d)[:300])
    with tempfile.TemporaryDirectory() as td:   # 資料夾換成子模組:原本的檔(刪掉了)也歸在那個子模組,外層那一項管不到
        root = _ie_proj(td, files={"Packages/notes.txt": "n\n", "Packages/Pay/P.swift": "p\n"})
        _e2e_set_cfg(root, lambda c: c["e2e"].update(non_app_dirs=["Packages"]), commit="cfg")
        _e2e_tgit(root, "rm", "-rq", "Packages/Pay")
        _ie_submodule(root, "Packages/Pay")
        d, got = _ie_unc(root)
        check("S18 資料夾換成子模組 → 指標與刪掉的檔都列", got == ["Packages/Pay", "Packages/Pay/P.swift"], str(d)[:300])
    for non, want in ((["Packages"], ["Packages/Pay"]), (["Packages/Pay"], None)):
        with tempfile.TemporaryDirectory() as td:
            root = _ie_proj(td, files={"Packages/notes.txt": "n\n"}, non_app_dirs=non)
            _ie_submodule(root, "Packages/Pay")
            _d, got = _ie_unc(root)
            check(f"S18 子模組、non_app_dirs {non} → {want}", got == want, str(_d)[:300])
    print("  ✓ t_ios_e2e_gate_non_app_boundary")


def t_ios_e2e_gate_deleted():
    """[iOS端到端驗收 S19] 刪掉的檔:上層還有資料夾留著就擋並講那一層;一層都沒留下、或照分岔點的設定歸過類就不因此擋。"""
    two = {"Packages/Pay/Package.swift": "x\n", "Packages/Pay/P.swift": "p\n", "Packages/Kit/Package.swift": "x\n", "Packages/Kit/K.swift": "k\n"}
    gone = {"Packages/Pay/Package.swift": None, "Packages/Pay/P.swift": None}
    apps = ["App", "Packages/Pay", "Packages/Kit"]
    with tempfile.TemporaryDirectory() as td:
        root = _ie_proj(td, files=two, app_dirs=apps)
        _e2eg_commit(root, gone)
        _ie_set(root, app_dirs=["App", "Packages/Kit"])
        d, got = _ie_unc(root)
        check("S19 刪掉列過的套件並拿掉那一項 → 不因此擋、照樣要求重驗", got is None and d["status"] == "blocked" and d.get("need") == "full", str(d)[:400])
    with tempfile.TemporaryDirectory() as td:
        root = _ie_proj(td, files=two, app_dirs=apps)
        _e2eg_commit(root, {**gone, "Packages/Payments/Package.swift": "x\n", "Packages/Payments/P.swift": "p\n"})
        _ie_set(root, app_dirs=["App", "Packages/Payments", "Packages/Kit"])
        d, got = _ie_unc(root)
        check("S19 改名並改那一項 → 不因此擋、照樣要求重驗", got is None and d["status"] == "blocked" and d.get("need") == "full", str(d)[:400])
    note = {**two, "Packages/notes.txt": "n\n"}
    with tempfile.TemporaryDirectory() as td:
        root = _ie_proj(td, files=note, non_app_dirs=["Packages", "Packages/Kit"])
        _e2eg_commit(root, gone)
        _ie_set(root, non_app_dirs=["Packages/Kit"])
        d, got = _ie_unc(root)
        check("S19 分岔點時就沒被免除、這次又拿掉外層那一項 → 擋、講 Packages", got == sorted(gone) and "Packages(" in d["reason"] and "刪掉" in d["reason"], str(d)[:400])
    with tempfile.TemporaryDirectory() as td:
        root = _ie_proj(td, files=note, non_app_dirs=["Packages", "Packages/Kit"])
        _e2eg_commit(root, gone)
        d, got = _ie_unc(root)
        check("S19 同上、外層那一項還在 → 不擋(已經列了,再叫人列也解不開)", got is None and d["status"] == "not-required", str(d)[:400])
    with tempfile.TemporaryDirectory() as td:   # 分岔點的設定自己不合格(主線後來修好了):它的歸類不算數
        root = _ie_proj(td, files={"Tools/a.txt": "a\n", "Tools/b.txt": "b\n"}, non_app_dirs=["Tools/a.txt", "Tools/b.txt"], bundle_id="bad id")
        _e2e_tgit(root, "checkout", "-q", "main")
        _ie_set(root, bundle_id="dev.lab.probe")
        _e2e_tgit(root, "checkout", "-q", "feat")
        _e2eg_commit(root, {"Tools/a.txt": None})
        _ie_set(root, non_app_dirs=["Tools/b.txt"], bundle_id="dev.lab.probe")
        d, got = _ie_unc(root)
        check("S19 分岔點的設定不合格 → 當沒歸過類、擋", got == ["Tools/a.txt"], str(d)[:400])
    two_flows = {"flows/a.yaml": "a\n", "flows/b.yaml": "b\n"}
    for title, files, over, rel, after, want in (   # 分岔點用哪一種方式歸過類都算:不進 App、被 exclude 扣掉、驗收流程
            ("不進 App 的一項", {"Tools/a.txt": "a\n", "Tools/b.txt": "b\n"}, {"non_app_dirs": ["Tools/a.txt", "Tools/b.txt"]}, "Tools/a.txt", {"non_app_dirs": ["Tools/b.txt"]}, "not-required"),
            ("被 exclude 扣掉的", {"Kit/KitTests/T.swift": "t\n", "Kit/K.txt": "k\n"}, {"app_dirs": ["App", "Kit"], "exclude": ["Kit/KitTests"]}, "Kit/KitTests/T.swift",
             {"app_dirs": ["App"], "exclude": None}, "blocked"),
            ("驗收流程", two_flows, {"flows": ["flows/a.yaml", "flows/b.yaml"]}, "flows/a.yaml", {"flows": ["flows/b.yaml"]}, "blocked")):
        with tempfile.TemporaryDirectory() as td:
            root = _ie_proj(td, files=files, **over)
            _e2eg_commit(root, {rel: None})
            _ie_set(root, **after)
            d, got = _ie_unc(root)
            check(f"S19 刪掉{title}、設定那一項也拿掉 → 不因沒涵蓋擋", got is None and d["status"] == want, str(d)[:400])
    with tempfile.TemporaryDirectory() as td:
        root = _ie_proj(td, files={"Shared/Old/A.swift": "a\n", "Shared/B.swift": "b\n"})
        _e2eg_commit(root, {"Shared/Old/A.swift": None})
        d, got = _ie_unc(root)
        check("S19 上層還在 → 擋、講 Shared", got == ["Shared/Old/A.swift"] and "Shared(" in d["reason"], str(d)[:400])
    with tempfile.TemporaryDirectory() as td:
        root = _ie_proj(td, files={"Legacy/L.swift": "legacy code\n", "Old.txt": "o\n"})
        _e2eg_commit(root, {"Legacy/L.swift": None, "Old.txt": None, "App/Legacy/L.swift": "legacy code\n"})
        d, got = _ie_unc(root)
        check("S19 整個搬進 App、根層的檔刪掉 → 不因沒涵蓋擋、照樣要求重驗", got is None and d["status"] == "blocked" and d.get("need") == "full", str(d)[:400])
    print("  ✓ t_ios_e2e_gate_deleted")


def t_ios_e2e_platform_switch():
    """[iOS端到端驗收 S23] 兩端都有驗收設定而平台不同 → 擋、說換了平台;有一端沒有就照既有的判。"""
    import json
    m = _load_lumos()

    def swap(root, e2e, msg):
        _e2e_set_cfg(root, lambda c: c.update(e2e=e2e) if e2e else c.pop("e2e", None), commit=msg)
    with tempfile.TemporaryDirectory() as td:
        root = _e2eg_proj(td)
        android = json.loads((root / ".lumos/macrobench.json").read_text(encoding="utf-8"))["e2e"]
        _e2eg_commit(root, {"App/A.swift": "a\n", "Other/x.swift": "x\n"})
        swap(root, _ie_cfg(), "to ios")
        d = _ie_eval(root, m)
        say = _tqg_say(m._cl_say_e2e_block, {"android_e2e": d})
        check("S23 換平台 → 擋、說換了平台、用環境變數關", d["status"] == "blocked" and d.get("platform_switched") and "換了平台" in d["reason"] and "LUMOS_SKIP_ANDROID_E2E=1" in say
              and "uncovered_files" not in d, str(d)[:400])
        check("S23 訊息不叫人改回去、不叫人跑腳本", "改回" not in say and "e2e-run.sh" not in say, say)
        r = _e2eg_cl(root, {"LUMOS_SKIP_ANDROID_E2E": "1"})
        check("S23 那一次用環境變數關得掉", r.returncode == 0, r.stdout + r.stderr)
    with tempfile.TemporaryDirectory() as td:   # 反方向:iOS 換成 Android
        root = _ie_proj(td, files={"app/src/main/A.kt": "a\n"})
        swap(root, android, "to android")
        d = _ie_eval(root, m)
        check("S23 iOS 換成 Android → 一樣擋、說換了平台", d["status"] == "blocked" and d.get("platform_switched") and "換了平台" in d["reason"], str(d)[:400])
    with tempfile.TemporaryDirectory() as td:
        root = _e2eg_proj(td)
        swap(root, {**android, "platform": "android"}, "explicit")
        d = _ie_eval(root, m)
        check("S23 沒寫 → 明寫 android:不說換平台", not d.get("platform_switched") and "換了平台" not in d.get("reason", ""), str(d)[:300])

    def old(td, files):
        root = _ie_proj(td, files=files)
        _e2e_tgit(root, "checkout", "-q", "main")
        swap(root, None, "before")
        _e2e_tgit(root, "branch", "-f", "feat", "main")
        swap(root, _ie_cfg(), "main adopts")
        _e2e_tgit(root, "checkout", "-q", "feat")
        return root
    with tempfile.TemporaryDirectory() as td:
        root = old(td, None)
        _e2eg_commit(root, {"README.md": "r2\n"})
        d = _ie_eval(root, m)
        check("S23 兩端都沒有、主線有、只改 README → 不要求", d["status"] == "not-required", str(d)[:300])
        swap(root, _ie_cfg(), "me too")
        d = _ie_eval(root, m)
        check("S23 分岔點沒有、這裡與主線都有 → 不說換平台、照一般的判", not d.get("platform_switched") and d.get("need") == "full", str(d)[:300])
    with tempfile.TemporaryDirectory() as td:
        root = _ie_proj(td)
        swap(root, None, "drop")
        d = _ie_eval(root, m)
        check("S23 整段刪掉 → 說拿掉了驗收設定", d.get("removed") and "拿掉了 e2e 段" in d["reason"] and not d.get("platform_switched"), str(d)[:300])
    with tempfile.TemporaryDirectory() as td:   # 主線先換成 iOS、這個分支還是 Android
        root = _e2eg_proj(td)
        _e2e_tgit(root, "checkout", "-q", "main")
        _e2eg_commit(root, {"App/A.swift": "a\n"})
        swap(root, _ie_cfg(), "main to ios")
        _e2e_tgit(root, "checkout", "-q", "feat")
        _e2eg_commit(root, {"app/src/main/A.kt": "a2\n"})
        d = _ie_eval(root, m)
        check("S23 主線先換、分支改 Android 範圍 → 照 Android 驗收判:沒紀錄擋", d["status"] == "blocked" and not d.get("platform_switched") and d.get("cases") == ["login.ok"]
              and "platform" not in d, str(d)[:300])
        _e2eg_rec(root, _e2eg_fp(root), feature_runs={"login.ok": _e2eg_fr()})
        check("S23 跑過 → 不擋", _ie_eval(root, m)["status"] == "pass-by-feature", str(_ie_eval(root, m))[:300])
    print("  ✓ t_ios_e2e_platform_switch")
