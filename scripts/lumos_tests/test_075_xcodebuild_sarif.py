# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_075_xcodebuild_sarif:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 編譯器告警轉接指令 lumos xcodebuild-sarif(Projects/iOS編譯器告警進新增告警閘_計劃)──
_XCB_FAKE = r'''#!@PY@
import json, os, re, sys, unicodedata, urllib.parse
from pathlib import Path
cfg = json.loads(os.environ.get("FAKE_XCB") or "{}")
a = sys.argv[1:]
if os.path.basename(sys.argv[0]) == "xcrun":
    if a[0] == "swift-demangle":
        for n in a[1:]:
            print(n + " ---> " + (cfg.get("demangle") or {}).get(n, n))
    else:
        sys.stdout.write(Path(a[a.index("--path") + 1]).read_text(encoding="utf-8"))
    sys.exit(0)
def opt(n):
    return a[a.index(n) + 1]
dd, bundle = opt("-derivedDataPath"), opt("-resultBundlePath")
with open(os.environ["FAKE_XCB_LOG"], "a", encoding="utf-8") as fh:
    fh.write(json.dumps({"argv": a, "dd": dd, "dd_fresh": not os.path.exists(dd), "git": sorted(k for k in os.environ if k.startswith("GIT_"))}) + "\n")
print("XCB-STDOUT-LINE")
if cfg.get("block"):     # 建置跑完、轉接指令要寫報告之前,把其中一個檔名占成資料夾:寫到那一個會失敗
    (Path(dd).parents[1] / cfg["block"] / "x").mkdir(parents=True)
lists, warns, errs, rc = cfg.get("lists", {}), list(cfg.get("warnings", [])), list(cfg.get("errors", [])), cfg.get("rc", 0)
def quote(p):
    return re.sub(r"([^\w@%+=:,./#\-\u0080-\U0010ffff])", r"\\\1", p)
if cfg.get("scan"):      # 照工作目錄裡的標記造結果:// XW:類別 訊息、// XE:類別 訊息;清單列 App/ 底下全部的檔
    fs = sorted(Path.cwd().glob("App/**/*.swift"))
    lists = {"arm64/App": [str(f) for f in fs]}
    for f in fs:
        for i, ln in enumerate(f.read_text(encoding="utf-8").splitlines()):
            for k, rule, msg in re.findall(r"// (XW|XE):(\w+) (\w+)", ln):
                (warns if k == "XW" else errs).append({"issueType": rule, "message": msg, "sourceURL": "file://" + urllib.parse.quote(unicodedata.normalize("NFD", str(f))) + f"#StartingLineNumber={i}"})
    if errs:
        rc, warns = 65, []
for name, paths in lists.items():
    p = Path(dd) / "Build" / "Intermediates.noindex" / (name + ".SwiftFileList")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join((x if cfg.get("raw_lists") else quote(x.replace("@DD@", dd))) + "\n" for x in paths), encoding="utf-8")
if not cfg.get("no_bundle"):
    body = cfg.get("raw") or json.dumps({"status": "failed" if rc else "succeeded", "warnings": warns, "errors": errs})
    Path(bundle).write_text(body.replace("@DD@", dd), encoding="utf-8")
sys.exit(rc)
'''


def _xcb_env(work):
    """假的 xcodebuild 與 xcrun(輸出形狀抄 2026-12-23 用 Xcode 27.3 實測到的)→ (執行檔資料夾, 執行紀錄檔)。"""
    bindir = Path(work) / "bin"
    bindir.mkdir()
    for name in ("xcodebuild", "xcrun"):
        (bindir / name).write_text(_XCB_FAKE.replace("@PY@", sys.executable), encoding="utf-8")
        (bindir / name).chmod(0o755)
    return bindir, Path(work) / "xcb.log"


def _xcb_issue(path, line, msg, rule="NoUsage"):
    """結果檔裡的一條:位置是網址、行號從 0 起算、檔名用拆開的寫法(2026-12-23 用 Xcode 27.3 實測:清單是合併寫法,位置網址是 NFD)。path 給 None = 沒有位置。"""
    import urllib.parse
    it = {"issueType": rule, "message": msg, "targetName": "App"}
    if path is not None:
        it["sourceURL"] = "file://" + urllib.parse.quote(unicodedata.normalize("NFD", str(path)), safe="/@") + f"#EndingColumnNumber=3&EndingLineNumber={line - 1}&StartingColumnNumber=3&StartingLineNumber={line - 1}&Timestamp=1.5"
    return it


def _xcb_run(cfg, *extra, out=None, args=("--scheme", "App"), path=None, work=None, more=None):
    """真的跑一次轉接指令 → {rc, err, out(標準輸出), res:[(等級, 規則, 檔, 行, 訊息)], driver, covered, runs, dir, sarif}。"""
    import urllib.parse
    work = Path(work or tempfile.mkdtemp(prefix="gctl-xcb-")).resolve()
    bindir, log = (work / "bin", work / "xcb.log") if (work / "bin").exists() else _xcb_env(work)
    out = Path(out or work / "out")
    env = dict(os.environ, PATH=path if path is not None else f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}",
               FAKE_XCB=json.dumps(cfg), FAKE_XCB_LOG=str(log), **(more or {}))
    r = subprocess.run([sys.executable, GRAPHCTL, "xcodebuild-sarif", *args, "--out-dir", str(out), *extra],
                       capture_output=True, text=True, env=env, cwd=str(work), stdin=subprocess.DEVNULL)
    sarif, cov = out / "xcodebuild.sarif", out / "xcodebuild.covered"
    got = {"rc": r.returncode, "err": r.stderr, "out": r.stdout, "res": None, "driver": None, "covered": None, "dir": out,
           "runs": [json.loads(ln) for ln in log.read_text(encoding="utf-8").splitlines()] if log.exists() else [],
           "sarif": sarif.read_text(encoding="utf-8") if sarif.exists() else None}
    if got["sarif"] is not None:
        run0 = json.loads(got["sarif"])["runs"][0]
        got["driver"] = run0["tool"]["driver"]["name"]
        got["res"] = []
        for x in run0["results"]:
            ph = x["locations"][0]["physicalLocation"] if x.get("locations") else None
            got["res"].append((x["level"], x["ruleId"], urllib.parse.unquote(ph["artifactLocation"]["uri"][7:]) if ph else None,
                               ph["region"]["startLine"] if ph else None, x["message"]["text"]))
    if cov.is_file():
        got["covered"] = cov.read_text(encoding="utf-8").splitlines()
    return got


def _xcb_blocked(r):
    return r["rc"] == 2 and any(ln.startswith("擋下:") for ln in r["err"].splitlines())


def t_xcodebuild_sarif_results():
    """[編譯器告警 S1][S2] 告警轉成報告:工具名、類別當規則、warning 級、行號加 1、網址解得回路徑;同一條只留一次、不同訊息各留。
    翻紅:行號不加 1、工具名沒寫、網址沒解碼、不去重、去重不看訊息、/tmp 與 /private/tmp 不當同一處、沒位置的告警照收 → 各自紅。"""
    d = Path(tempfile.mkdtemp(prefix="gctl-xcbsrc-")).resolve()
    f = d / "中 文#a%41.swift"
    f.write_text("\n" * 9, encoding="utf-8")
    link = d.parent / (d.name + "-link")
    link.symlink_to(d)
    try:
        r = _xcb_run({"warnings": [_xcb_issue(f, 7, "舊介面", "DeprecatedDeclaration"), _xcb_issue(f, 7, "舊介面", "DeprecatedDeclaration"),
                                   _xcb_issue(link / f.name, 7, "舊介面", "DeprecatedDeclaration"), _xcb_issue(f, 7, "另一句", "DeprecatedDeclaration"),
                                   _xcb_issue(None, 0, "沒位置的告警")]})
    finally:
        link.unlink()
    check("S1 回 0、報告帶工具名", r["rc"] == 0 and r["driver"] == "xcodebuild", (r["rc"], r["driver"], r["err"][-400:]))
    check("S1、S2 同一條(含經過捷徑的寫法)只留一次、訊息不同各留一條;類別當規則、第 7 行、路徑解得回來;沒位置的告警不收",
          sorted(r["res"] or []) == sorted([("warning", "DeprecatedDeclaration", str(f), 7, "舊介面"), ("warning", "DeprecatedDeclaration", str(f), 7, "另一句")]), r["res"])
    check("S1 建置輸出轉到標準錯誤、標準輸出是空的", "XCB-STDOUT-LINE" in r["err"] and r["out"].strip() == "", r["out"])


def t_xcodebuild_sarif_covered():
    """[編譯器告警 S3] 涵蓋清單:每種處理器各一份的去重、解掉跳脫;建置失敗或一份都沒有時是空檔(不是沒有檔)。
    翻紅:不解跳脫、不去重、失敗時照列、沒有清單時不寫檔 → 各自紅。"""
    a, b = "/a/My App/W it's.swift", '/a/q"x $y&z;[1].swift'
    r = _xcb_run({"lists": {"arm64/App": [a, b], "x86_64/App": [a, b]}})
    check("S3 兩種處理器各一份:2 行、空白與引號還原", r["rc"] == 0 and r["covered"] == sorted([a, b]), (r["covered"], r["err"][-300:]))
    r = _xcb_run({"raw_lists": True, "lists": {"arm64/App": ["/a/My\\ App/W\\ it\\'s.swift"]}})
    check("S3 實測抄來的那一行還原得回來", r["covered"] == [a], r["covered"])
    r = _xcb_run({"raw_lists": True, "lists": {"arm64/App": ["/a/it's.swift", "/a/B.swift"]}})
    check("S3 引號不成對的一行照原樣用、其他行不受影響、沒當掉", r["rc"] == 0 and r["covered"] == ["/a/B.swift", "/a/it's.swift"], (r["covered"], r["err"][-300:]))
    r = _xcb_run({"lists": {"arm64/App": ["/a/B.swift", "@DD@/Build/Gen.swift"]}})
    check("S3 建置資料夾裡產生的檔不列進清單", r["covered"] == ["/a/B.swift"], r["covered"])
    r = _xcb_run({"rc": 65, "lists": {"arm64/B": ["/a/B.swift"]}, "errors": [_xcb_issue("/a/A.swift", 1, "型別錯")]})
    check("S3 建置失敗:清單列著也寫空檔", r["rc"] == 0 and r["covered"] == [], (r["rc"], r["covered"]))
    r = _xcb_run({})
    check("S3 建置成功但一份清單都沒有:寫空檔", r["rc"] == 0 and r["covered"] == [] and r["res"] == [], (r["covered"], r["res"]))


def t_xcodebuild_sarif_name_forms():
    """[編譯器告警 S3] 檔名含拆得開的字(é、日文濁音、韓文):位置網址是拆開的寫法、清單與 git 是合併的寫法,報告裡要寫清單那一種。
    翻紅:照網址的寫法寫進報告、不在清單裡的不合併、巨集那條路照字面比檔名 → 各自紅。"""
    names = [unicodedata.normalize("NFC", f"/a/{n}.swift") for n in ("Café", "ビュー", "한글")]
    check("★前置★ 這三個檔名兩種寫法真的不同", all(unicodedata.normalize("NFD", n) != n for n in names), names)
    r = _xcb_run({"lists": {"arm64/App": names}, "warnings": [_xcb_issue(n, 2, "w") for n in names]})
    check("S3 告警的檔跟清單一字不差", sorted(x[2] for x in r["res"]) == sorted(names) == r["covered"], (r["res"], r["covered"]))
    split = [unicodedata.normalize("NFD", n) for n in names]
    r = _xcb_run({"lists": {"arm64/App": split}, "warnings": [_xcb_issue(n, 2, "w") for n in names]})
    check("S3 清單本來就是拆開的寫法:照清單", sorted(x[2] for x in r["res"]) == sorted(split) == r["covered"], (r["res"], r["covered"]))
    r = _xcb_run({"lists": {"arm64/App": ["/a/B.swift"]}, "warnings": [_xcb_issue(names[0], 2, "w")]})
    check("S3 不在清單裡的檔:寫成合併的寫法", [x[2] for x in r["res"]] == names[:1], r["res"])
    key = "3App0012MacroPreviewfMf_"
    at = _xcb_issue(f"/x/swift-generated-sources/@__swiftmacro_{key}.swift", 9, "q")
    for told in (names[0], split[0]):
        r = _xcb_run({"lists": {"arm64/App": split}, "warnings": [at],
                      "demangle": {"$s" + key: "expansion #1 of Preview(in _A) in module App file " + os.path.basename(told) + " line 5 column 1"}})
        check("S3 巨集寫在這種檔裡:還原工具講哪一種寫法都認得回來", [(x[2], x[3]) for x in r["res"]] == [(split[0], 5)], (ascii(told), r["res"], r["err"][-300:]))


def t_xcodebuild_sarif_git_env():
    """[編譯器告警 S12] 推送掛鉤在附加工作樹裡會帶著 GIT_DIR:傳下去的話 Xcode 解套件時的 git 會跑到使用者的 repo,每次都建置失敗、等於沒檢查。
    翻紅:照原樣把環境傳給 xcodebuild、把所有 GIT_ 開頭的都拿掉、連用環境變數帶的 git 設定也拿掉(連線設定要留) → 各自紅。"""
    keep = {"GIT_SSH_COMMAND": "ssh -o BatchMode=yes", "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "url.https://mirror.invalid/.insteadOf",
            "GIT_CONFIG_VALUE_0": "https://example.invalid/", "GIT_CONFIG_PARAMETERS": "'http.proxy=http://p.invalid'"}
    more = {"GIT_DIR": "/no/such/.git", "GIT_WORK_TREE": "/no/such", "GIT_INDEX_FILE": "/no/such/index", **keep}
    r = _xcb_run({"lists": {"arm64/App": ["/a/A.swift"]}}, more=more)
    got = r["runs"][-1]["git"] if r["runs"] else None
    check("S12 指到某個 repo 的變數不傳下去", r["rc"] == 0 and got is not None and not set(got) & {"GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"}, (r["rc"], got, r["err"][-300:]))
    check("S12 連線用的設定照傳(含用環境變數帶的 git 設定:鏡像位址、代理、認證)", got is not None and set(keep) <= set(got), got)


def t_xcodebuild_sarif_write_order():
    """[編譯器告警 S5] 寫到一半失敗:不能只剩報告沒有涵蓋清單(閘會當成這條命令沒交清單、不核對涵蓋、說成乾淨)。翻紅:先寫報告再寫清單 → 紅。"""
    ok = {"lists": {"arm64/App": ["/a/A.swift"]}}
    r = _xcb_run(dict(ok, block="xcodebuild.covered"))
    check("S5 涵蓋清單寫不進去:回 2、資料夾裡沒有報告", _xcb_blocked(r) and len(r["runs"]) == 1 and r["sarif"] is None, (r["rc"], r["err"][-300:], r["sarif"]))


def t_xcodebuild_sarif_build_failure():
    """[編譯器告警 S4] 建置失敗:錯誤是 error 級、有位置;沒有任何錯誤、沒有結果檔、結果檔讀不懂時補一條沒有位置的錯誤。
    翻紅:錯誤寫成 warning、不補那一條、沒有結果檔時不寫報告或回 0 → 各自紅。"""
    r = _xcb_run({"rc": 65, "errors": [_xcb_issue("/a/A.swift", 3, "型別錯", "Swift Compiler Error"), _xcb_issue(None, 0, "找不到方案", "Error")]})
    check("S4 錯誤是 error 級、位置在那支檔;沒位置的照收;不另補", r["rc"] == 0 and sorted(r["res"], key=str) == sorted(
        [("error", "Swift Compiler Error", "/a/A.swift", 3, "型別錯"), ("error", "Error", None, None, "找不到方案")], key=str), r["res"])
    r = _xcb_run({"rc": 65, "warnings": [_xcb_issue("/a/A.swift", 3, "w")]})
    synth = [x for x in r["res"] or [] if x[0] == "error"]
    check("S4 離開碼 65、錯誤 0 條:補恰 1 條沒有位置的 error、回 0", r["rc"] == 0 and len(synth) == 1 and synth[0][2] is None, r["res"])
    for what, cfg in (("沒有結果檔", {"rc": 70, "no_bundle": True}), ("結果檔讀不懂", {"rc": 70, "raw": "not json"}), ("結果檔不是物件", {"rc": 70, "raw": "[]"})):
        r = _xcb_run(cfg)
        check(f"S4 建置失敗而{what}:寫 1 條沒有位置的 error 與空的涵蓋清單、回 2 並以「擋下:」開頭",
              _xcb_blocked(r) and [(x[0], x[2]) for x in r["res"] or []] == [("error", None)] and r["covered"] == [], (r["rc"], r["res"], r["covered"]))


def t_xcodebuild_sarif_refuses():
    """[編譯器告警 S5] 不該跑或讀不到:回 2、「擋下:」開頭、不留下報告(上次的也刪掉)。
    翻紅:兩個專案參數都給照跑、重複的建置資料夾參數沒擋、讀不懂當乾淨、上次的報告沒清 → 各自紅。"""
    empty = Path(tempfile.mkdtemp(prefix="gctl-xcbnone-"))
    only = {}
    for name in ("xcodebuild", "xcrun"):
        only[name] = _xcb_env(Path(tempfile.mkdtemp(prefix="gctl-xcbonly-")))[0]
        (only[name] / ({"xcodebuild", "xcrun"} - {name}).pop()).unlink()
    ok = {"lists": {"arm64/App": ["/a/A.swift"]}}
    both = ("--scheme", "App", "--project", "A.xcodeproj", "--workspace", "A.xcworkspace")
    for what, cfg, kw, extra, ran in (("找不到 xcodebuild 與 xcrun", ok, {"path": str(empty)}, (), 0), ("找不到 xcodebuild", ok, {"path": str(only["xcrun"])}, (), 0),
                                      ("找不到 xcrun", ok, {"path": str(only["xcodebuild"])}, (), 0), ("專案檔與工作區都給", ok, {"args": both}, (), 0),
                                      ("額外參數有建置資料夾", ok, {}, ("--", "-derivedDataPath", "x"), 0), ("額外參數有結果檔", ok, {}, ("--", "-resultBundlePath", "x"), 0),
                                      ("建置成功但結果檔讀不懂", dict(ok, raw="oops"), {}, (), 1), ("建置成功但沒有結果檔", dict(ok, no_bundle=True), {}, (), 1),
                                      ("建置成功但結果檔不是那個形狀", dict(ok, raw="{}"), {}, (), 1)):
        work = Path(tempfile.mkdtemp(prefix="gctl-xcb-"))
        first = _xcb_run(ok, work=work)
        r = _xcb_run(cfg, *extra, work=work, **kw)
        check(f"★前置★ {what}:上一次有留下報告", first["rc"] == 0 and first["sarif"] is not None, first["err"][-300:])
        check(f"S5 {what}:回 2、「擋下:」、報告與涵蓋清單都不在、假 xcodebuild {'有' if ran else '沒有'}開跑",
              _xcb_blocked(r) and r["sarif"] is None and r["covered"] is None and len(r["runs"]) == 1 + ran, (r["rc"], r["err"][-300:], len(r["runs"])))
        if what.startswith("找不到"):
            check(f"S5 {what}:講要裝 Xcode", "要裝 Xcode" in r["err"], r["err"][-300:])
    blocker = Path(tempfile.mkdtemp(prefix="gctl-xcb-")) / "file"
    blocker.write_text("x", encoding="utf-8")
    r = _xcb_run(ok, out=blocker)
    check("S5 報告資料夾建不起來:回 2、「擋下:」", _xcb_blocked(r) and "報告資料夾準備不了" in r["err"] and "Traceback" not in r["err"], r["err"][-300:])
    work = Path(tempfile.mkdtemp(prefix="gctl-xcb-"))
    broken = _xcb_env(work)[0] / "xcodebuild"
    broken.write_text("#!/no/such/interpreter\n", encoding="utf-8")
    r = _xcb_run(ok, work=work, path=str(broken.parent))   # 只給這個資料夾:後面還有別的路徑時,系統會跳過它去跑真的那支
    check("S5 xcodebuild 在卻啟動不了:回 2、「擋下:」、沒有報告、不留建置資料夾",
          _xcb_blocked(r) and "跑不起來" in r["err"] and "Traceback" not in r["err"] and list(r["dir"].iterdir()) == [], (r["rc"], r["err"][-300:]))


def t_xcodebuild_sarif_fresh_build_dir():
    """[編譯器告警 S6] 連跑兩次:建置資料夾每次都新、放在報告資料夾底下、跑完不留;失敗也不留。翻紅:固定資料夾名、跑完不刪 → 各自紅。"""
    work = Path(tempfile.mkdtemp(prefix="gctl-xcb-")).resolve()
    ok = {"lists": {"arm64/App": ["/a/A.swift"]}}
    _xcb_run(ok, work=work)
    r = _xcb_run(ok, work=work)
    dds = [x["dd"] for x in r["runs"]]
    check("S6 兩次都是新的、不同的資料夾,都在報告資料夾底下", len(set(dds)) == 2 and all(x["dd_fresh"] for x in r["runs"])
          and all(Path(d).resolve().is_relative_to(r["dir"].resolve()) for d in dds), dds)
    left = sorted(p.name for p in r["dir"].iterdir())
    check("S6 跑完只剩報告與涵蓋清單", left == ["xcodebuild.covered", "xcodebuild.sarif"], left)
    r = _xcb_run({"rc": 70, "no_bundle": True, "lists": {"arm64/App": ["/a/A.swift"]}}, work=work)
    left = sorted(p.name for p in r["dir"].iterdir())
    check("S6 建置失敗也不留建置資料夾", left == ["xcodebuild.covered", "xcodebuild.sarif"], left)


def t_xcodebuild_sarif_build_dir_paths():
    """[編譯器告警 S10] 位置或訊息落在建置資料夾裡:告警不收、錯誤改成沒有位置(訊息前面有檔名)、路徑換固定字樣 → 兩次報告一字不差。
    翻紅:訊息沒換字樣、位置照寫、拿掉 /private 的寫法沒換 → 各自紅。"""
    base = Path("/private/tmp") if Path("/private/tmp").is_dir() else Path(tempfile.gettempdir())
    work = Path(tempfile.mkdtemp(prefix="gctl-xcb-", dir=str(base)))
    try:
        inside = "@DD@/SourcePackages/checkouts/Kit/K.swift"
        cfg = {"rc": 65, "warnings": [_xcb_issue(inside, 2, "套件的告警")],
               "errors": [_xcb_issue(inside, 5, "壞在 @DD@/SourcePackages/x"), _xcb_issue("/a/A.swift", 1, "看 @DD@/Build/y")]}
        r1, r2 = _xcb_run(cfg, work=work), _xcb_run(cfg, work=work)
        check("S10 兩次的報告一字不差", r1["sarif"] is not None and r1["sarif"] == r2["sarif"], (r1["sarif"], r2["sarif"]))
        res = sorted(r1["res"] or [], key=str)
        check("S10 套件的告警不收;套件的錯誤沒有位置、訊息前面有檔名;路徑換成固定字樣", len(res) == 2 and all(x[0] == "error" and "<建置資料夾>" in x[4] for x in res)
              and any(x[2] is None and x[4].startswith("K.swift") for x in res) and any(x[2] == "/a/A.swift" for x in res), res)
        for form in ("NFC", "NFD"):
            r = _xcb_run(cfg, work=work, out=work / unicodedata.normalize(form, "Café"))
            check(f"S10 報告資料夾的名字含拆得開的字({form}):結果一樣", sorted(r["res"] or [], key=str) == res, r["res"])
            r = _xcb_run(dict(cfg, lists={"arm64/Kit": [inside]}), work=work, out=work / unicodedata.normalize(form, "Café"))
            check(f"S10 建置資料夾裡的檔也列在原始檔清單裡({form}):告警照樣不收", sorted(r["res"] or [], key=str) == res, r["res"])
        m = _load_lumos_module()
        check("S10 建置資料夾是 /private/tmp/…、訊息裡印 /tmp/…:一樣換掉", m._xcb_mask("看 /tmp/x1/Build/y 與 /private/tmp/x1/z", m._lint_tree_prefixes("/private/tmp/x1"))
              == "看 <建置資料夾>/Build/y 與 <建置資料夾>/z", "")
        check("S10 名字只是開頭一樣的別的資料夾不換", m._xcb_mask("/private/tmp/x10/y", m._lint_tree_prefixes("/private/tmp/x1")) == "/private/tmp/x10/y", "")
    finally:
        shutil.rmtree(work, ignore_errors=True)


def t_xcodebuild_sarif_args():
    """[編譯器告警 S12] 傳給 xcodebuild 的參數。翻紅:預設目的地、關簽署、專案檔、工作區漏給,或額外參數不在最後 → 各自紅。"""
    argv = _xcb_run({}, "--", "-quiet")["runs"][-1]["argv"]

    def pair(k, a):
        return a[a.index(k) + 1] if k in a else None
    check("S12 只給方案:build、方案、通用模擬器、關簽署,額外參數在最後,沒有專案參數", "build" in argv and pair("-scheme", argv) == "App"
          and pair("-destination", argv) == "generic/platform=iOS Simulator" and "CODE_SIGNING_ALLOWED=NO" in argv and argv[-1] == "-quiet"
          and "-project" not in argv and "-workspace" not in argv, argv)
    argv = _xcb_run({}, args=("--scheme", "App", "--project", "A B.xcodeproj", "--destination", "platform=macOS"))["runs"][-1]["argv"]
    check("S12 專案檔與目的地照給", pair("-project", argv) == "A B.xcodeproj" and pair("-destination", argv) == "platform=macOS", argv)
    argv = _xcb_run({}, args=("--scheme", "App", "--workspace", "A.xcworkspace"))["runs"][-1]["argv"]
    check("S12 工作區照給", pair("-workspace", argv) == "A.xcworkspace", argv)


def t_xcodebuild_sarif_macro():
    """[編譯器告警 S13] 告警落在巨集展開檔:改寫成寫那個巨集的檔與行;對不回去時不收、標準錯誤講幾條;錯誤對不回去時照收、沒有位置。
    翻紅:還原前綴沒去、只拿模組名比清單名、同名檔不分模組、對不回去就安靜 → 各自紅。"""
    gen = "/var/folders/x/T/swift-generated-sources/"
    key = "6my_lib0012Bswift_PreviewfMf_"

    def dem(mod, f, n):
        return f"freestanding macro expansion #1 of Preview(in _AB73) in module {mod} file {f} line {n} column 1"
    at = _xcb_issue(gen + f"@__swiftmacro_{key}.swift", 19, "q 沒用到")
    one = {"lists": {"arm64/my-lib": ["/s/my-lib/B.swift", "/s/my-lib/C.swift"], "x86_64/my-lib": ["/s/my-lib/B.swift", "/s/my-lib/C.swift"]},
           "warnings": [at], "demangle": {"$s" + key: dem("my_lib", "B.swift", 5)}}
    r = _xcb_run(one)
    check("S13 目標叫 my-lib、模組 my_lib:改寫成 B.swift 第 5 行", r["res"] == [("warning", "NoUsage", "/s/my-lib/B.swift", 5, "q 沒用到")], (r["res"], r["err"][-300:]))
    check("S13 對得回去的不印「對不回原始檔」", "對不回原始檔" not in r["err"], r["err"][-300:])
    two = dict(one, lists={"arm64/my-lib": ["/s/my-lib/B.swift"], "arm64/Other": ["/s/other/B.swift"]})
    r = _xcb_run(two)
    check("S13 兩個模組各有一支 B.swift:選還原出來的那個模組", [x[2] for x in r["res"]] == ["/s/my-lib/B.swift"], r["res"])
    for what, cfg in (("還原工具沒講檔名", dict(one, demangle={})), ("清單裡沒有那支檔", dict(one, lists={"arm64/my-lib": ["/s/my-lib/C.swift"]})),
                      ("好幾支同名、清單名都不是那個模組", dict(one, lists={"arm64/P": ["/p/B.swift"], "arm64/Q": ["/q/B.swift"]})),
                      ("好幾支同名、清單名換成模組寫法都一樣", dict(one, lists={"arm64/my-lib": ["/p/B.swift"], "arm64/my_lib": ["/q/B.swift"]}))):
        r = _xcb_run(cfg)
        say = [ln for ln in r["err"].splitlines() if "1 條" in ln and "巨集" in ln]
        check(f"S13 {what}:不收、標準錯誤講 1 條對不回去", r["rc"] == 0 and r["res"] == [] and len(say) == 1, (r["res"], r["err"][-300:]))
    here, other = gen + f"@__swiftmacro_{key}.swift", gen + "@__swiftmacro_3App0012MacroPreviewfMf_.swift"
    r = _xcb_run(dict(one, warnings=[at, dict(at), _xcb_issue(here, 20, "q 沒用到"), _xcb_issue(here, 19, "z 沒用到"), _xcb_issue(here, 19, "q 沒用到", "DeprecatedDeclaration"),
                                     _xcb_issue(other, 19, "q 沒用到")], demangle={}))
    check("S13 同一條因為兩種處理器出現兩次:只算一條;只有行、訊息、類別或檔不同的各算一條(共 5 條)", "有 5 條巨集" in r["err"], r["err"][-300:])
    r = _xcb_run(dict(one, rc=65, warnings=[], errors=[at], demangle={}))
    check("S13 對不回去的是錯誤:有寫進報告,不印「沒有寫進報告」那句", "對不回原始檔" not in r["err"], r["err"][-300:])
    check("S13 錯誤對不回去:照收、沒有位置", [(x[0], x[2]) for x in r["res"]] == [("error", None)] and "q 沒用到" in r["res"][0][4], r["res"])


def t_xcodebuild_sarif_docs():
    """[編譯器告警 S8] 技能文件、指令說明表、棧別建議句都講到這支指令;沒檢查到、看不到、並列時會擋的情形列齊。翻紅:拿掉任何一種情形 → 紅。"""
    m = _load_lumos_module()
    check("S8 指令說明表與 swift 的棧別建議句都有這支指令", "xcodebuild-sarif" in m.HELP_WHEN and "xcodebuild-sarif" in m._LINT_STACK_ADVICE["swift"], "")
    _need_src(str(_SWGATES_REL))
    skill = (_cspack_repo() / _SWGATES_REL).read_text(encoding="utf-8")
    sect = skill.split("\n### 編譯器告警", 1)[-1] if "\n### 編譯器告警" in skill else ""
    sect = sect.split("\n## ", 1)[0]
    miss = [w for w in ("xcodebuild-sarif", "lint_new.budget_sec", "三倍", "十分鐘", "建置失敗", "逾時", "沒被編到", "Package.swift", "沒進版控", "會被擋",
                        "把告警關掉", "沒改到的檔", "Objective-C", "巨集", "信任") if w not in sect]
    check("S8 技能文件那一小節:時限與各種情形都在", bool(sect) and miss == [], miss)
    check("S8 小節放在〈檢查閘接法〉裡", "\n### 編譯器告警" in skill.split("\n## 檢查閘接法", 1)[-1], "")
    blocks = [json.loads(b.split("```", 1)[0]) for b in sect.split("```json\n")[1:]]
    decl = [b for b in blocks if "swift" in b]
    check("S8 文件裡的宣告過整專案宣告的格式校驗、只列這一條命令", len(decl) == 1 and m._lintproject_validate(decl[0]) == []
          and len(decl[0]["swift"]) == 1 and "xcodebuild-sarif" in decl[0]["swift"][0], blocks)
    cfg = [b for b in blocks if "lint_new" in b]
    check("S8 文件裡的時限設定真的有效", len(cfg) == 1 and m._lint_new_config(".", json.dumps(cfg[0]).encode(), from_snapshot=True)["budget_sec"] == cfg[0]["lint_new"]["budget_sec"], cfg)


def t_lint_new_xcodebuild_bridge():
    """[編譯器告警 S7] 用假的 xcodebuild 走完整道閘:舊告警不算、新告警擋恰 1 條;改到的檔沒被編到、兩版同一條建置錯誤時講沒檢查到、不說乾淨。
    翻紅:報告沒寫工具名、涵蓋清單在失敗時照列 → 紅。"""
    m = _lng_module()
    work = Path(tempfile.mkdtemp(prefix="gctl-xcb-"))
    bindir, log = _xcb_env(work)
    saved = {k: os.environ.get(k) for k in ("PATH", "FAKE_XCB", "FAKE_XCB_LOG")}
    os.environ.update(PATH=f"{bindir}{os.pathsep}{saved['PATH'] or ''}", FAKE_XCB='{"scan": true}', FAKE_XCB_LOG=str(log))
    cmd = "{LUMOS} xcodebuild-sarif --scheme App --out-dir {LINT_SARIF_DIR}"

    def go(base_f, head_f):
        root, base, commit = _tqg_repo(base_f)
        head = commit(head_f)
        _csg_declare(root, [cmd], ext="swift")
        return _csg_verdict(m, root, f"{base}..{head}")[0]
    try:
        old = {"App/My Old.swift": "let a = 1 // XW:NoUsage a\n", "App/B.swift": "let b = 1\n", "Kit/K.swift": "let k = 1\n", "App/Café.swift": "let b = 1\n"}
        v = go(old, {"App/Café.swift": "let b = 1\nlet c = 2 // XW:NoUsage c\n"})
        check("S7 檔名含 é:新告警照擋", v["status"] == "blocked" and [(c["file"], c["line"]) for c in v["new"]] == [("App/Café.swift", 2)], (v["status"], v["new"], v["uncovered"]))
        v = go(old, {"App/B.swift": "let b = 1\nlet c = 2 // XW:NoUsage c\n", "App/My Old.swift": "\nlet a = 1 // XW:NoUsage a\n"})
        check("S7 擋下恰那一條(舊告警換行不算、路徑帶空白照算有檢查)", v["status"] == "blocked" and [(c["file"], c["line"], c["rule"]) for c in v["new"]] == [("App/B.swift", 2, "NoUsage")]
              and v["uncovered"] == [], (v["status"], v["new"], v["uncovered"], v["undone"]))
        v = go(old, {"Kit/K.swift": "let k = 2 // XW:NoUsage k\n"})
        check("S7 改到的檔不在方案裡:沒檢查到、不說乾淨", v["status"] == "not-checked" and [u["file"] for u in v["uncovered"]] == ["Kit/K.swift"], (v["status"], v["uncovered"]))
        broken = dict(old, **{"App/E.swift": "let e = x // XE:Err e\n"})
        v = go(broken, {"App/B.swift": "let b = 1\nlet c = 2 // XW:NoUsage c\n"})
        check("S7 兩版同一條建置錯誤:改到的檔列成沒檢查到、不說乾淨", v["status"] == "not-checked" and [u["file"] for u in v["uncovered"]] == ["App/B.swift"], (v["status"], v["uncovered"], v["new"]))
        v = go(old, {"App/B.swift": "let b = x // XE:Err b\n"})
        check("S7 這次才編不過:擋", v["status"] == "blocked" and [c["rule"] for c in v["new"]] == ["Err"], (v["status"], v["new"]))
    finally:
        for k, val in saved.items():
            os.environ.pop(k, None) if val is None else os.environ.__setitem__(k, val)


def t_lint_new_xcodebuild_real():
    """[編譯器告警 S7] 真的 Xcode:路徑帶空白的小套件,已有一條舊告警,這次在另一支檔加一個沒用到的變數、另在預覽區塊加一個 → 擋恰這兩條、落在原始檔。
    沒有 Xcode 的機器(Linux 的線上檢查)照樣跑同一個專案,改驗閘講明沒檢查到、不說乾淨;不走跳過通道(來源 repo 不准多出跳過),做法同 _swiftlint_real。"""
    found = bool(shutil.which("xcodebuild") and shutil.which("xcrun"))
    ok = found and subprocess.run(["xcodebuild", "-version"], capture_output=True).returncode == 0
    m = _lng_module()
    pkg = ('// swift-tools-version:5.9\nimport PackageDescription\nlet package = Package(name: "Pk", platforms: [.iOS(.v17)], '
           'products: [.library(name: "my-lib", targets: ["my-lib"])], targets: [.target(name: "my-lib", path: "My Src")])\n')
    ui = "import SwiftUI\nstruct V: View { var body: some View { Text(\"x\") } }\n"
    root, base, commit = _tqg_repo({"Package.swift": pkg, "My Src/A.swift": "func a() { let old = 1 }\n", "My Src/B.swift": ui})
    head = commit({"My Src/A.swift": "// 改一行\nfunc a() { let old = 1 }\n", "My Src/B.swift": ui + "func b() { let fresh = 1 }\n#Preview { let q = 3; return V() }\n"})
    scheme = "my-lib"
    if ok:
        names = json.loads(subprocess.run(["xcodebuild", "-list", "-json"], cwd=str(root), capture_output=True, text=True).stdout)
        scheme = (names.get("workspace") or names.get("project"))["schemes"][0]
    _csg_declare(root, ["{LUMOS} xcodebuild-sarif --scheme " + scheme + " --out-dir {LINT_SARIF_DIR}"], ext="swift")
    v = _csg_verdict(m, root, f"{base}..{head}")[0]
    if not ok:
        print("    (這台機器沒有 Xcode,略過真建置)")
        want, where, said = ("not-checked", "uncovered", "建置失敗") if found else ("env-unavailable", "undone", "找不到 xcodebuild")   # 找得到但跑不起來=只裝了命令列工具
        check("S7 沒有 Xcode:講明沒檢查到,不說乾淨也不亂擋", v["status"] == want and v["new"] == [] and said in str(v[where]),
              (v["status"], v["new"], v["uncovered"], v["undone"]))
        return
    check("S7 真 Xcode:擋下恰這次新增的兩條、位置在原始檔、舊的不算", v["status"] == "blocked" and v["uncovered"] == []
          and sorted((c["file"], c["line"], c["rule"]) for c in v["new"]) == [("My Src/B.swift", 3, "NoUsage"), ("My Src/B.swift", 4, "NoUsage")],
          (v["status"], v["new"], v["uncovered"], v["undone"]))


def t_lint_project_uncovered_other_command():
    """[編譯器告警 S9] 同一個副檔名並列一條有交涵蓋清單、一條沒交:改到的檔不在清單裡時,沒交清單那條報的新告警照擋,那支檔照樣點名沒檢查到;
    有交清單那條在清單外的告警照舊不算。翻紅:沒交清單的也套清單 → ①紅;全部不套 → ②紅;只看其中一版有沒有交 → ③紅。"""
    m = _lng_module()
    root, base, commit = _tqg_repo({"A/A.cs": "class A {\n}\n", "B/B.cs": "class B {\n}\n"})
    head = commit({"B/B.cs": "class B {\n    int b; // WARN:CS0168 n\n}\n"})
    listed, _l1 = _csg_cmd(base, projects=["A"])
    script = Path(tempfile.mkdtemp(prefix="gctl-xcb-")) / "nolist.py"
    script.write_text("import json, sys\nfrom pathlib import Path\nres = []\n"
                      "for f in sorted(Path('.').glob('*/*.cs')):\n"
                      "    for i, ln in enumerate(f.read_text(encoding='utf-8').splitlines(), 1):\n"
                      "        if 'WARN:' in ln:\n"
                      "            res.append({'ruleId': 'nolist', 'level': 'warning', 'message': {'text': 'm'}, 'locations': [{'physicalLocation': {'artifactLocation': {'uri': str(f)}, 'region': {'startLine': i}}}]})\n"
                      "p = Path(sys.argv[1])\n(p / 'n.sarif').write_text(json.dumps({'version': '2.1.0', 'runs': [{'tool': {'driver': {'name': 'N'}}, 'results': res}]}))\n"
                      "if len(sys.argv) > 2 and sys.argv[2] in ('listed', 'head' if res else 'base'):\n    (p / 'n.covered').write_text(str(Path('A/A.cs').resolve()) + '\\n')\n", encoding="utf-8")
    nolist = f"{sys.executable} {script} {{LINT_SARIF_DIR}}"
    for order in ([listed, nolist], [nolist, listed]):
        _csg_declare(root, order)
        v = _csg_verdict(m, root, f"{base}..{head}")[0]
        check("①沒交清單那條的新告警照擋、那支檔也點名沒檢查到", v["status"] == "blocked" and [(c["file"], c["rule"]) for c in v["new"]] == [("B/B.cs", "nolist")]
              and [u["file"] for u in v["uncovered"]] == ["B/B.cs"], (v["status"], v["new"], v["uncovered"], v["undone"]))
    _csg_declare(root, [listed, nolist + " listed"])
    v = _csg_verdict(m, root, f"{base}..{head}")[0]
    check("②兩條都有交清單:清單外的告警照舊不算、只講沒檢查到", v["status"] == "not-checked" and v["new"] == [] and [u["file"] for u in v["uncovered"]] == ["B/B.cs"],
          (v["status"], v["new"], v["uncovered"]))
    for side in ("base", "head"):
        _csg_declare(root, [listed, nolist + " " + side])
        v = _csg_verdict(m, root, f"{base}..{head}")[0]
        check(f"③只有一版交過清單({side}):也算有交,清單外的告警不算、點名沒檢查到", v["status"] == "not-checked" and v["new"] == []
              and [u["file"] for u in v["uncovered"]] == ["B/B.cs"], (v["status"], v["new"], v["uncovered"]))


def t_swift_lint_unwired_xcodebuild_only():
    """[編譯器告警 S14] 整專案宣告的 swift 只有編譯器轉接指令:照樣講 SwiftLint 沒接、印範本,init 也講;清單裡有別的命令、空清單、不是清單照舊算接了。
    翻紅:有 swift 鍵就當接了 → ①紅;連別的工具也當沒接 → ②紅。"""
    x = "{LUMOS} xcodebuild-sarif --scheme App --out-dir {LINT_SARIF_DIR}"
    sl = "swiftlint lint --reporter sarif --output {LINT_SARIF_DIR}/s.sarif"
    for what, val, want in (("只有轉接指令", [x], True), ("兩條都是轉接指令", [x, x + " -- -quiet"], True), ("另有 swiftlint", [sl, x], False),
                            ("同一條裡兩個都跑", [x + "; " + sl], False), ("另有別的工具", [x, "periphery scan > {LINT_SARIF_DIR}/p.sarif"], False),
                            ("空清單", [], False), ("不是清單", 1, False)):
        r, f = _doctor_f_section(_lint_hint_repo({**_SWIFT_SRC, ".lumos/lint-project.json": json.dumps({"swift": val})})[1])
        check(f"{'①' if want else '②'}{what} → {'照講' if want else '不講'}、健檢沒當掉", (_SWIFT_HINT in f) is want and "Traceback" not in r.stdout + r.stderr, f[:600])
        if want:
            check("①範本照印,建議講已經有 swift 鍵時加在清單最前面", any("swiftlint" in str(t) for t in _printed_lint_templates(f)) and "加在清單最前面" in f, f[:1800])
            check("①理由講的是沒有 SwiftLint 的命令,不說沒有 swift 宣告", "沒有 SwiftLint 的命令" in f and "沒有 swift 宣告" not in f, f[:600])
    d = _swift_skeleton({".lumos/lint-project.json": json.dumps({"swift": [x]})})
    r = subprocess.run([sys.executable, GRAPHCTL, "init", "--name", "demo", "--no-hooks"], cwd=str(d), capture_output=True, text=True)
    check("①init 收尾也講", _SWIFT_HINT in r.stdout + r.stderr, (r.stdout + r.stderr)[-800:])


# ── 測試轉接指令 lumos xcodebuild-test(Projects/iOS測試照名字自動對到完整名稱_計劃)──
_XCT_FAKE = r'''#!@PY@
import json, os, sys
from pathlib import Path
cfg = json.loads(os.environ.get("FAKE_XCT") or "{}")
a = sys.argv[1:]
who = os.path.basename(sys.argv[0])
with open(os.environ["FAKE_XCT_LOG"], "a", encoding="utf-8") as fh:
    fh.write(json.dumps({"who": who, "argv": a, "git": sorted(k for k in os.environ if k.startswith("GIT_"))}) + "\n")
def put(path, body):
    if body is not None:
        Path(path).write_text(body if isinstance(body, str) else json.dumps(body, ensure_ascii=False), encoding="utf-8")
if who == "xcrun":
    if a[:1] == ["--find"]:
        sys.exit(cfg.get("find_rc", 0))
    p = Path(a[a.index("--path") + 1])
    if not p.exists():
        sys.exit(1)
    sys.stdout.write(p.read_text(encoding="utf-8"))
    sys.exit(cfg.get("read_rc", 0))
if a == ["-version"]:
    print("Xcode 27.3")
    sys.exit(cfg.get("version_rc", 0))
step = cfg.get("list" if "-enumerate-tests" in a else "run") or {}
sys.stdout.write(step.get("out", ""))
sys.stdout.flush()
sys.stderr.write(step.get("err", ""))
if "-enumerate-tests" in a:
    put(a[a.index("-test-enumeration-output-path") + 1], step.get("json"))
else:
    put(a[a.index("-resultBundlePath") + 1], step.get("json"))
sys.exit(step.get("rc", 0))
'''
# 清單與摘要的形狀抄 2026-12-24 用 Xcode 27.3 實跑到的
_XCT_NAMES = ("OtherTests/OtherX/testPay()", "PayTests/PayX/testPay()", "PayTests/PayX/testPayLater()", "PayTests/S/Inner/deep()", "PayTests/S/arg(n:m:)",
              "PayTests/支付成功()", "PayTests/`raw name with space`()", "PayTests/`pay (x)`()", "PayTests/Old/testOld")


def _xct_list(on=_XCT_NAMES, off=(), errors=(), more=()):
    """列測試的清單檔內容;more 是另外的測試計劃,每份給 (開的, 關的)。"""
    return {"errors": list(errors), "values": [{"testPlan": f"P{i}", "enabledTests": [{"identifier": x} for x in e], "disabledTests": [{"identifier": x} for x in d]}
                                               for i, (e, d) in enumerate([(on, off), *more])]}


def _xct_sum(p=0, f=0, s=0, k=0, per=None):
    """結果檔的摘要:通過、失敗、跳過、預期失敗;per 是每個裝置與設定各自的四個數,不給就跟最上層一樣。"""
    keys = ("passedTests", "failedTests", "skippedTests", "expectedFailures")
    return {**dict(zip(keys, (p, f, s, k))), "result": "Failed" if f else "Passed", "totalTestCount": p + f + s + k,
            "devicesAndConfigurations": [{**dict(zip(keys, x)), "device": {"deviceName": "My Mac"}} for x in (per or [(p, f, s, k)])]}


def _xct_run(cfg, name="testPay", *extra, args=("--scheme", "App", "--destination", "platform=macOS"), work=None, more=None, path=None):
    """真的跑一次轉接指令(兩個輸出合在一起讀,跟閘一樣)→ {rc, out, last, runs(叫 xcodebuild test 的那幾次), all, only(每次的 -only-testing)}。"""
    work = Path(work or tempfile.mkdtemp(prefix="gctl-xct-")).resolve()
    bindir, log, tmp = work / "bin", work / "xct.log", work / "tmp"
    if not bindir.exists():
        bindir.mkdir()
        tmp.mkdir()
        for n in ("xcodebuild", "xcrun"):
            (bindir / n).write_text(_XCT_FAKE.replace("@PY@", sys.executable), encoding="utf-8")
            (bindir / n).chmod(0o755)
    cfg = {"list": {"json": _xct_list()}, "run": {"json": _xct_sum(2)}, **cfg}
    env = dict(os.environ, PATH=path if path is not None else f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}", FAKE_XCT=json.dumps(cfg),
               FAKE_XCT_LOG=str(log), TMPDIR=str(tmp), **(more or {}))
    r = subprocess.run([sys.executable, GRAPHCTL, "xcodebuild-test", *args, *(("--test", name) if name is not None else ()), *extra],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env, cwd=str(work), stdin=subprocess.DEVNULL)
    rows = [json.loads(ln) for ln in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []
    runs = [x for x in rows if x["who"] == "xcodebuild" and x["argv"] != ["-version"]]
    return {"rc": r.returncode, "out": r.stdout, "last": (r.stdout.splitlines() or [""])[-1], "runs": runs, "all": rows, "tmp": tmp,
            "only": [[a[len("-only-testing:"):] for a in x["argv"] if a.startswith("-only-testing")] for x in runs]}


_XCT_HEAD = "擋下:xcodebuild-test 沒跑成:"


def _xct_not_run(r, *words):
    return r["rc"] == 2 and r["last"].startswith(_XCT_HEAD) and all(w in r["last"] for w in words)


def t_xcodebuild_test_selects():
    """[iOS 完整名稱 S1] 方法名對到完整名稱:同名全選、原樣交給 Xcode、只跑那些;片段與類別名不算;兩份測試計劃都列同一支只給一次。
    翻紅:只選第一支、用開頭或包含比、切斜線與括號時不管反引號、不去重、把名稱改寫(去括號、去反引號)再交出去 → 各自紅。"""
    r = _xct_run({})
    check("S1 同名的兩支都選、不選名字更長的,第一次只列測試", r["rc"] == 0 and r["only"] == [[], ["OtherTests/OtherX/testPay()", "PayTests/PayX/testPay()"]], (r["rc"], r["only"], r["out"][-300:]))
    for name, full in (("deep", "PayTests/S/Inner/deep()"), ("arg", "PayTests/S/arg(n:m:)"), ("支付成功", "PayTests/支付成功()"),
                       ("raw name with space", "PayTests/`raw name with space`()"), ("pay (x)", "PayTests/`pay (x)`()"), ("testOld", "PayTests/Old/testOld")):
        r = _xct_run({"run": {"json": _xct_sum(1)}}, name)
        check(f"S1 {name} → 恰好一支、完整名稱逐字照清單", r["rc"] == 0 and r["only"][-1:] == [[full]], (r["rc"], r["only"], r["out"][-300:]))
    for name in ("Pay", "S", "pay", "testPay()", ""):
        r = _xct_run({}, name)
        check(f"S1 {name or '空字串'} 不是任何一支的名字 → 沒對到、不往下跑", _xct_not_run(r, "沒對到") and len(r["runs"]) == 1, (r["rc"], r["last"], r["only"]))
    r = _xct_run({"list": {"json": _xct_list(more=[(_XCT_NAMES, ())])}}, "testOld")
    check("S1 兩份測試計劃都列同一支 → 只給一次", r["only"][-1:] == [["PayTests/Old/testOld"]], r["only"])
    r = _xct_run({"list": {"json": _xct_list(["PayTests/`a/b`()", "PayTests/a/`b`()"])}, "run": {"json": _xct_sum(1)}}, "b")
    check("S1 斜線在反引號裡不切", r["only"][-1:] == [["PayTests/a/`b`()"]], r["only"])


def t_xcodebuild_test_args():
    """[iOS 完整名稱 S2] 兩次叫 Xcode 用同一組方案、專案或工作區、目的地、額外參數,環境沒有指到使用者 repo 的 git 變數,印的東西原樣放行;
    回 0 時多印一行合約測試閘認得的支數。翻紅:其中一次少帶、環境照傳、吃掉輸出、不印支數、改用 test-without-building → 各自紅。"""
    m = _load_lumos_inproc()
    keep = {"GIT_SSH_COMMAND": "ssh -o BatchMode=yes", "GIT_CONFIG_COUNT": "0"}
    r = _xct_run({"list": {"json": _xct_list(), "out": "列測試印的\n"}, "run": {"json": _xct_sum(2), "out": "Test case 'A.testPay()' passed on 'My Mac'\n", "err": "錯誤輸出那一行\n"}},
                 "testPay", "--", "-skipMacroValidation", "-testPlan", "P 1", args=("--scheme", "App", "--destination", "platform=macOS", "--workspace", "A.xcworkspace"),
                 more={"GIT_DIR": "/no/such/.git", "GIT_INDEX_FILE": "/no/such/index", **keep})
    want = ["-workspace", "A.xcworkspace", "-scheme", "App", "-destination", "platform=macOS"]
    tail = ["-skipMacroValidation", "-testPlan", "P 1"]
    av = [x["argv"] for x in r["runs"]]
    check("S2 兩次都是 xcodebuild test,帶同一組方案、工作區、目的地與額外參數",
          r["rc"] == 0 and len(av) == 2 and all(a[0] == "test" and a[1:7] == want and a[-3:] == tail for a in av), (r["rc"], av, r["out"][-300:]))
    check("S2 指到某個 repo 的變數不傳下去、連線設定照傳", all(not set(x["git"]) & {"GIT_DIR", "GIT_INDEX_FILE"} and set(keep) <= set(x["git"]) for x in r["runs"]), r["runs"])
    check("S2 兩次印的東西(含錯誤輸出)都看得到", all(w in r["out"] for w in ("列測試印的\n", "Test case 'A.testPay()' passed on 'My Mac'\n", "錯誤輸出那一行\n")), r["out"])
    check("S2 平行跑時 Xcode 不印支數 → 自己印一行,合約測試閘認得", "Executed 2 tests" in r["out"] and m._ran_evidence_check("swift-xctest", r["out"])[0] is True, r["out"])
    check("★前置★ 少了那一行,合約測試閘不認", m._ran_evidence_check("swift-xctest", r["out"].replace("Executed 2 tests", ""))[0] is False, "")
    r = _xct_run({"run": {"json": _xct_sum(3)}})
    check("S2 印的是結果檔的通過數,不是選到幾支", r["rc"] == 0 and "Executed 3 tests" in r["out"], (r["rc"], r["out"]))
    r = _xct_run({}, args=("--scheme", "App", "--destination", "platform=macOS", "--project", "A.xcodeproj"))
    check("S2 給專案檔時兩次都帶", len(r["runs"]) == 2 and all(x["argv"][1:3] == ["-project", "A.xcodeproj"] for x in r["runs"]), r["runs"])
    r = _xct_run({})
    check("S2 都不給時不帶", len(r["runs"]) == 2 and not any({"-project", "-workspace"} & set(x["argv"]) for x in r["runs"]), r["runs"])


def t_xcodebuild_test_exit_codes():
    """[iOS 完整名稱 S3] Xcode 結束碼非 0、而且有失敗的證據 → 回同一個結束碼;列測試失敗時不再叫第二次。
    翻紅:路徑有空白或中文不認、fatal error 不認、色碼蓋住就不認、列測試失敗還往下跑、固定回 1、不看結果檔的失敗數 → 各自紅。"""
    for what, line in (("路徑有空白與中文", "/a b/中文/T.swift:3:26: error: cannot find 'x'"), ("C 檔的 fatal error", "/a/c.c:1:10: fatal error: 'x.h' file not found"),
                       ("一般編譯錯誤", "/a/T.swift:3:26: error: cannot find 'x' in scope"), ("帶色碼", "\x1b[1m/a/T.swift:3:26: \x1b[31merror: \x1b[0mcannot find 'x'")):
        r = _xct_run({"list": {"rc": 65, "out": f"前面\n{line}\n** TEST FAILED **\n"}})
        check(f"S3 列測試編譯失敗({what}) → 回 65、只叫一次、沒有固定開頭", r["rc"] == 65 and len(r["runs"]) == 1 and _XCT_HEAD not in r["out"], (r["rc"], r["out"][-300:]))
    r = _xct_run({"run": {"rc": 65, "json": _xct_sum(1, 1), "out": "✘ Test testPay() failed\n"}})
    check("S3 有一支失敗 → 回 65、不印支數", r["rc"] == 65 and _XCT_HEAD not in r["out"] and "Executed" not in r["out"], (r["rc"], r["out"][-300:]))
    r = _xct_run({"run": {"rc": 74, "json": None, "out": "/a/T.swift:3:26: error: cannot find 'x'\n"}})
    check("S3 跑測試那次補建置才編譯失敗 → 回 Xcode 的結束碼", r["rc"] == 74, (r["rc"], r["out"][-300:]))


def t_xcodebuild_test_not_run():
    """[iOS 完整名稱 S4] 不是每一支都通過、又沒有失敗的證據 → 回 2,合在一起讀的最後一行以固定開頭講是哪一種。
    翻紅:結束碼非 0 一律照回、Package.swift 或沒有欄的當編譯錯誤、只看最上層的跳過、通過數不比支數、讀不懂當成通過、不看清單的 errors、
    關掉的那支不管、只看指令在不在、參數錯走原本的出口、最後一行接在別的字後面、時間當成編譯錯誤、暫存資料夾建不起來就噴追蹤訊息 → 各自紅。"""
    import contextlib
    import io
    from unittest import mock
    for what, rc, out, words in (("方案名打錯", 65, 'xcodebuild: error: The project named "App" does not contain a scheme named "Nope".\n', ("65", "does not contain a scheme")),
                                 ("找不到目的地", 70, "xcodebuild: error: Unable to find a device matching the provided destination specifier:\n\t\t{ name:NoMac }\n", ("找不到目的地", "70", "Unable to find")),
                                 ("建置資料夾被鎖", 65, "error: unable to attach DB: error: accessing build database: database is locked\n", ("65", "database is locked")),
                                 ("連結失敗", 65, "Undefined symbols for architecture arm64:\nclang: error: linker command failed with exit code 1\n** TEST FAILED **\n", ("65", "linker command failed")),
                                 ("Package.swift 寫錯", 74, "/a/Package.swift:3:42: error: cannot find 'x'\n", ("74", "Package.swift")),
                                 ("指定工具版本的 Package 檔寫錯", 74, "/a/Package@swift-6.1.swift:3:42: error: cannot find 'x'\n", ("74",)),
                                 ("只有行沒有欄", 65, "/a/T.swift:31: error: x\n", ("65",)), ("編譯錯誤的樣子不在行首", 65, "note: see /a/T.swift\n  x /a/T.swift:3:1 error: y\n", ("65",)),
                                 ("帶時間的紀錄行", 65, "2026-12-24 10:12:33: error: net down\n", ("65", "net down")),
                                 ("什麼都沒印", 65, "", ("65",)), ("最後沒換行", 65, "沒有換行的尾巴", ("65",))):
        r = _xct_run({"list": {"rc": rc, "out": out}})
        check(f"S4 列測試失敗:{what} → 回 2、講結束碼與錯誤那一行、不往下跑", _xct_not_run(r, *words) and len(r["runs"]) == 1, (r["rc"], r["last"]))
    r = _xct_run({"version_rc": 1})
    check("S4 只裝命令列工具(指令在、-version 回 1)→ 找不到 Xcode、沒有列測試", _xct_not_run(r, "找不到 Xcode") and r["runs"] == [], (r["rc"], r["last"], r["runs"]))
    r = _xct_run({"find_rc": 72})
    check("S4 找不到讀結果檔的工具 → 找不到 Xcode、沒有列測試", _xct_not_run(r, "找不到 Xcode") and r["runs"] == [], (r["rc"], r["last"], r["runs"]))
    r = _xct_run({}, path="/no/such/bin")
    check("S4 連指令都沒有 → 找不到 Xcode", _xct_not_run(r, "找不到 Xcode"), (r["rc"], r["last"]))
    r = _xct_run({"list": {"json": _xct_list(errors=["test runner crashed\nbefore loading"])}})
    check("S4 清單說有測試包壞掉 → 印出那一句、不往下跑", _xct_not_run(r, "test runner crashed") and len(r["runs"]) == 1, (r["rc"], r["last"]))
    r = _xct_run({}, "nope")
    check("S4 名字沒對到 → 講是哪個名字、不往下跑", _xct_not_run(r, "nope", "沒對到") and len(r["runs"]) == 1, (r["rc"], r["last"]))
    r = _xct_run({"list": {"json": _xct_list(["PayTests/x()"], ["PayTests/PayX/testPay()"])}})
    check("S4 只在關掉的清單裡 → 列出是哪一支", _xct_not_run(r, "關掉", "PayTests/PayX/testPay()") and len(r["runs"]) == 1, (r["rc"], r["last"]))
    r = _xct_run({"list": {"json": _xct_list(["PayTests/PayX/testPay()"], ["OtherTests/OtherX/testPay()"])}})
    check("S4 一支開、同名另一支關 → 也算沒跑成、列關掉的那支", _xct_not_run(r, "關掉", "OtherTests/OtherX/testPay()") and len(r["runs"]) == 1, (r["rc"], r["last"]))
    for what, name, cfg, words in (
            ("一支被跳過", "deep", {"json": _xct_sum(0, 0, 1)}, ("跳過",)), ("一支通過一支跳過", "testPay", {"json": _xct_sum(1, 0, 1)}, ("跳過", "OtherTests/OtherX/testPay()", "PayTests/PayX/testPay()")),
            ("兩支只通過一支", "testPay", {"json": _xct_sum(1)}, ("1", "2")), ("預期失敗", "deep", {"json": _xct_sum(0, 0, 0, 1)}, ("已知問題",)),
            ("通過數夠但有一支預期失敗", "deep", {"json": _xct_sum(1, 0, 0, 1)}, ("已知問題",)),
            ("其中一個設定跳過", "deep", {"json": _xct_sum(1, per=[(1, 0, 0, 0), (0, 0, 1, 0)])}, ("跳過",)),
            ("最上層跳過、分設定的沒寫", "deep", {"json": _xct_sum(1, 0, 1, per=[(1, 0, 0, 0)])}, ("跳過",)),
            ("其中一個設定預期失敗", "deep", {"json": _xct_sum(1, per=[(1, 0, 0, 0), (0, 0, 0, 1)])}, ("已知問題",)),
            ("結束碼 0 但摘要有失敗", "testPay", {"json": _xct_sum(2, 1)}, ("失敗",)), ("結束碼非 0 但沒有失敗", "deep", {"rc": 65, "json": _xct_sum(1), "out": "xcodebuild: error: lost connection\n"}, ("65", "lost connection")),
            ("沒有結果檔", "deep", {"json": None}, ("結果檔",)), ("結果檔不是 JSON", "deep", {"json": "not json"}, ("結果檔",)), ("摘要缺數字", "deep", {"json": {"passedTests": 1}}, ("結果檔",)),
            ("摘要的數字是字串", "deep", {"json": {**_xct_sum(1), "skippedTests": "0"}}, ("結果檔",)), ("摘要是清單", "deep", {"json": []}, ("結果檔",)),
            ("沒有分裝置那一段", "deep", {"json": {**_xct_sum(1), "devicesAndConfigurations": None}}, ("結果檔",))):
        r = _xct_run({"run": cfg}, name)
        check(f"S4 跑完:{what} → 回 2、不印支數", _xct_not_run(r, *words) and "Executed" not in r["out"], (r["rc"], r["last"]))
    for what, body in (("沒有清單檔", None), ("清單不是 JSON", "x{"), ("清單是陣列", [1]), ("清單是字串", '"x"'), ("清單沒有 values", {"errors": []}), ("values 裡不是物件", {"errors": [], "values": [1]}),
                       ("測試不是物件", {"errors": [], "values": [{"enabledTests": ["a"], "disabledTests": []}]}),
                       ("測試沒有名稱", {"errors": [], "values": [{"enabledTests": [{"id": 1}], "disabledTests": []}]}), ("名稱不是字串", {"errors": [], "values": [{"enabledTests": [{"identifier": 1}]}]})):
        r = _xct_run({"list": {"json": body}})
        check(f"S4 {what} → 回 2、不往下跑", _xct_not_run(r, "讀不懂 Xcode 列出的測試清單") and len(r["runs"]) == 1, (r["rc"], r["last"]))
    ok = ("--scheme", "App", "--destination", "platform=macOS")
    for what, name, args, extra, word in (("少給目的地", "testPay", ("--scheme", "App"), (), "--destination"), ("旗標打錯", None, ok, ("--tset", "testPay"), "--test"),
                                          ("必填都給、多一個不認得的", None, (*ok, "--test", "testPay", "--workspce", "A"), (), "--workspce"),
                                          ("專案與工作區都給", "testPay", (*ok, "--project", "a", "--workspace", "b"), (), "--workspace")):
        r = _xct_run({}, name, *extra, args=args)
        check(f"S4 {what} → 回 2、最後一行有固定開頭、沒有叫 Xcode", _xct_not_run(r, word) and r["runs"] == [], (r["rc"], r["out"][-400:]))
    for bad in (("-only-testing:X/Y",), ("-only-testing", "X/Y"), ("-skip-testing:X/Y",), ("-enumerate-tests",), ("-test-enumeration-style", "flat"), ("-resultBundlePath", "x"),
                ("-destination", "x"), ("-scheme", "x"), ("-project", "x"), ("-workspace", "x"), ("-quiet",)):
        r = _xct_run({}, "testPay", "--", *bad)
        check(f"S4 額外參數有 {bad[0]} → 回 2、講是哪一個、沒有叫 Xcode", _xct_not_run(r, bad[0].split(":")[0]) and r["all"] == [], (r["rc"], r["last"]))
    r = _xct_run({}, "testPay", "--", "-skipMacroValidation", "-only-test-configuration", "A")
    check("S4 名字只是像的額外參數照收", r["rc"] == 0, (r["rc"], r["last"]))
    m, err, boom = _load_lumos_inproc(), io.StringIO(), OSError(28, "No space left on device", "/tmp/x")
    with mock.patch.object(m, "_xct_xcode_missing", return_value=""), mock.patch("tempfile.mkdtemp", side_effect=boom), contextlib.redirect_stderr(err):
        rc = m.cmd_xcodebuild_test("App", "platform=macOS", "testPay")
    check("S4 暫存資料夾建不起來 → 回 2、講原因", rc == 2 and err.getvalue().splitlines()[-1].startswith(_XCT_HEAD) and "寫不進暫存資料夾" in err.getvalue(), (rc, err.getvalue()))
    r2 = run(mkvault(), "search", "xcodebuild-test", "--nope")
    check("S4 別的子命令打錯旗標不多印這一行", r2.returncode == 2 and _XCT_HEAD not in r2.stderr, r2.stderr)


def _xct_gate_repo(tag, table):
    """Swift 平台的規格閘 fixture:假測試指令照 out.json 的表印東西、回結束碼 → (根, 圖譜, 改表的函式)。"""
    d = mkvault().parent.parent / tag
    subprocess.run(["git", "init", "-q", str(d)])
    (d / "run.py").write_text("import json, sys\nout, rc = json.load(open('out.json', encoding='utf-8'))[sys.argv[1]]\nprint(out)\nsys.exit(rc)\n", encoding="utf-8")
    (d / ".gitignore").write_text("out.json\n", encoding="utf-8")
    (d / ".lumos").mkdir()
    (d / ".lumos" / "config.json").write_text(json.dumps({"test_profile": "swift-xctest", "test": {"run_cmd": "python3 run.py {method}"}}), encoding="utf-8")
    (d / "AppTests").mkdir()
    (d / "AppTests" / "T.swift").write_text("import Testing\n" + "".join(f"@Test func {n}() {{ #expect(false) }}\n" for n in table), encoding="utf-8")
    kg = d / "docs" / "x-knowledge"
    (kg / "Projects").mkdir(parents=True)
    (d / "docs" / ".governance-log.jsonl").write_text(_RB_LEDGER0 + "\n", encoding="utf-8")

    def put(t):
        (d / "out.json").write_text(json.dumps(t), encoding="utf-8")
    put(table)
    _sg_commit(d, "base")
    return d, kg, put


def t_xcodebuild_test_spec_gate_weak():
    """[iOS 完整名稱 S5] 規格閘看得懂「沒跑成」:證不出、看得到原因,推送前照擋並記漏網;機器問題(找不到 Xcode、目的地)照擋、不記;真的失敗照舊紅。
    翻紅:_run_no_result 不認固定開頭、只要輸出任何地方有那幾個字就認、機器問題沒進環境那張表、停用的測試也進環境那張表 → 各自紅。"""
    m = _load_lumos_inproc()
    red, red2 = ("✘ Test redOne() failed after 0.001 seconds", 65), ("/a/T.swift:3:1: error: cannot find 'x' in scope", 65)
    nr = m._run_no_result
    check("S5 行首有固定開頭 → 沒有測試結果", nr("swift-xctest", "前面\n" + _XCT_HEAD + "名字 nope 沒對到\n") is True, "")
    check("S5 帶色碼照認", nr("swift-xctest", "\x1b[31m" + _XCT_HEAD + "名字 nope 沒對到\x1b[0m\n") is True, "")
    check("S5 不在行首(測試自己印的字)→ 不認", nr("swift-xctest", "log: " + _XCT_HEAD + "x\n") is False, "")
    check("S5 別的測試格式不看這個", nr("node-jest", _XCT_HEAD + "x\n") is False, "")
    for why in ("找不到 Xcode", "找不到目的地"):
        check(f"S5 {why} 歸環境、不歸沒有結果", nr("swift-xctest", _XCT_HEAD + why + "\n") is False and m._env_missing_why("swift-xctest", _XCT_HEAD + why + "\n") in m._ENV_MISSING_WHYS, "")
    check("S5 別的原因不歸環境", m._env_missing_why("swift-xctest", _XCT_HEAD + "名字「找不到 Xcode」沒對到\n") is None, "")
    d, kg, put = _xct_gate_repo("xctgate", {"redOne": red, "redTwo": red2})
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:redOne]", "- [S2] 系統應回 201 [test:redTwo]"])
    put({"redOne": ("some log\n" + _XCT_HEAD + "名字 nope 沒對到任何測試", 2), "redTwo": red2})
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    check("S5 沒跑成 → 證不出、看得到原因、不放行", r.returncode == 1 and "S1 弱證據" in r.stdout and "nope" in r.stdout and "S2 紅" in r.stdout and _sg_records(kg) == [], r.stdout[-900:])
    put({"redOne": red, "redTwo": red2})
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    check("S5 斷言失敗與編譯失敗照舊是紅、放行", r.returncode == 0 and "S1 紅" in r.stdout and "S2 紅" in r.stdout and len(_sg_records(kg)) == 1, r.stdout[-900:])
    _sg_commit(d, "plan")
    ok = ("Executed 1 tests", 0)
    for why in ("找不到 Xcode(xcodebuild -version 回 1)", "找不到目的地(Xcode 結束碼 70)"):
        n0 = _xct_escapes(kg)
        put({"redOne": (_XCT_HEAD + why, 2), "redTwo": ok})
        r = _mp_push(d, kg)
        check(f"S5 推送前 {why[:8]}:照擋、講環境沒跑起來、不記漏網", r.returncode == 1 and "環境沒跑起來" in r.stdout and _xct_escapes(kg) == n0, (r.returncode, r.stdout[-600:], n0))
    n0 = _xct_escapes(kg)
    put({"redOne": (_XCT_HEAD + "選到的測試有 1 支被跳過", 2), "redTwo": ok})
    r = _mp_push(d, kg)
    check("S5 推送前測試被停用:照擋、看得到原因、記一筆漏網", r.returncode == 1 and "被跳過" in r.stdout and _xct_escapes(kg) == n0 + 1, (r.returncode, r.stdout[-600:], n0))


def _xct_escapes(kg):
    """逃逸帳有幾筆。"""
    p = kg.parent / ".escape-log.jsonl"
    return len(p.read_text(encoding="utf-8").splitlines()) if p.exists() else 0


def t_run_cmd_lumos_token():
    """[iOS 完整名稱 S6] 測試指令的 {LUMOS} 換成這個 Python 與這支主程式兩個詞,路徑有空白不拆開;沒有時輸出不變;包了引號健檢會點名。
    翻紅:不換、整串當一個詞、路徑不加引號、整套跑(沒有測試名)時不換、Windows 用單引號、健檢不看模組指令表 → 各自紅。"""
    import shlex
    m = _load_lumos_inproc()
    old, win = m.__file__, m._IS_WIN
    try:
        m.__file__ = "/a b/中文/lumos"
        me = [sys.executable, str(Path("/a b/中文/lumos").resolve())]
        got = shlex.split(m._run_cmd_expand("{LUMOS} xcodebuild-test --test {method}", "pay (x)"))
        check("S6 切詞後是 Python、主程式、其餘照舊", got == [*me, "xcodebuild-test", "--test", "pay (x)"], got)
        check("S6 整套跑(沒有測試名)也換", shlex.split(m._run_cmd_expand("{LUMOS} x"))[:2] == me, "")
        m._IS_WIN = True
        got = m._run_cmd_expand("{LUMOS} x", "t")
        check("S6 Windows 用雙引號", f'"{me[1]}"' in got and "'" not in got, got)
    finally:
        m.__file__, m._IS_WIN = old, win
    for cmd in ("swift build && ./t '{method}'", "./gradlew test --tests '*{method}'", "echo {LUMOSX} {method}"):
        check(f"S6 沒有這個佔位符的指令不變:{cmd}", m._run_cmd_expand(cmd, "testA") == cmd.replace("'{method}'", "'testA'").replace("{method}", "testA"), m._run_cmd_expand(cmd, "testA"))
    v = mkvault()
    root = v.parent   # 再往上一層就是整個暫存夾,在那裡建 git 會害別的測試以為自己在 git 專案裡
    subprocess.run(["git", "init", "-q", str(root)])
    (root / ".lumos").mkdir()

    (root / "Packages" / "Pay").mkdir(parents=True)
    (root / "Packages" / "Pay" / "Package.swift").write_text("// swift-tools-version: 6.0\n", encoding="utf-8")

    def doc(cfg):
        (root / ".lumos" / "config.json").write_text(json.dumps(cfg), encoding="utf-8")
        return run(v, "doctor", "--verbose").stdout.partition("[S25]")[2].partition("\n[")[0]
    base = "xcodebuild-test --scheme A --destination x --test {method}"
    for q in ("'", '"'):
        s = doc({"test_profile": "swift-xctest", "test": {"run_cmd": f"{q}{{LUMOS}}{q} {base}"}})
        check(f"S6 健檢點名 {q} 包住的佔位符", "test.run_cmd" in s and "引號" in s, s)
    s = doc({"platforms": {"ios": {"profile": "swift-xctest", "root": ".", "run_cmd": "{LUMOS} " + base, "module_cmds": {"Packages/Pay": "'{LUMOS}' " + base}}}})
    check("S6 健檢也看模組指令表,而且只點名那一列", "module_cmds" in s and "Packages/Pay" in s and "run_cmd 把" not in s, s)
    s = doc({"platforms": {"ios": {"profile": "swift-xctest", "root": ".", "run_cmd": "'{LUMOS}' " + base}}})
    check("S6 健檢也看多平台設定的 run_cmd", "platforms.ios.run_cmd" in s and "引號" in s, s)
    s = doc({"test_profile": "swift-xctest", "test": {"run_cmd": "{LUMOS} " + base}})
    check("S6 寫對時不點名", "✓" in s and "引號:" not in s, s)


def t_swift_test_re_forms():
    """[iOS 完整名稱 S8] Swift 測試的認法:標記括號巢狀與字串、夾屬性、中文與反引號名、泛型都認得、名稱正確;不是測試的不收;大輸入線性。
    翻紅:括號只收一層、字串裡的括號當真、屬性不收、名稱只收英數、泛型不收、把 @Test 自己當屬性(連續很多個時平方級)、量詞改成會回溯、標記括號碰到下一個 @Test 不放棄(後面的測試被吞掉)、把 @TestActor 也當成 @Test → 各自紅。"""
    m = _load_lumos_inproc()
    rx = m._profile_copy("swift-xctest")["method_re"]

    def names(src):
        t = m._strip_test_comments(src, "c-style")
        return [m._test_name_of_match(x) for x in rx.finditer(t)]
    for src, want in (("@Test(arguments: zip([1], [2])) func a(x: Int, y: Int) {}", "a"), ('@Test("pay (x)") func b() {}', "b"), ("@Test @MainActor func c() {}", "c"),
                      ("@Test @available(iOS 17, *) func d() {}", "d"), ("@Test func 支付成功() {}", "支付成功"), ("@Test func `raw name`() {}", "raw name"), ("@Test func g<T>(x: T) {}", "g"),
                      ("@Test(\n  .tags(.pay),\n  arguments: [1,\n 2]\n)\nfunc multi(\n  n: Int\n) {}", "multi"), ("@Test(arguments: [(1, (2, 3))]) func h(x: Int) {}", "h"), ("@Testing.Test func i() {}", "i"), ("@Test(arguments: [(1, (2, (3, (4, 5))))]) func deep5(x: Int) {}", "deep5"),
                      ('@Test("""\na (\n""") func l() {}', "l"), ('@Test(#"a "b" ("#) func j() {}', "j"), ("@Test func k<T: Sequence<Int>>(x: T) {}", "k"),
                      ("func testPay() {}", "testPay"), ("@Test static func s() async throws {}", "s"), ("func `testRaw x`() {}", "testRaw x"), ("func testGen<T>(x: T) {}", "testGen"),
                      ("@Test nonisolated(unsafe) func n() {}", "n"), ('@Test(arguments: [#"""\n{"a": "f(x)"}\n"""#])\nfunc rawMulti(j: String) {}', "rawMulti"),
                      ('@Test(arguments: [#"' + "a" * 1100 + '"#]) func rawLong(x: String) {}', "rawLong"), ('@Test(arguments: [#"""\n' + '{"a": 1}\n' * 600 + '"""#]) func rawMultiLong(x: String) {}', "rawMultiLong"),
                      ('@Test(arguments: [/a"b/]) func regexQuote(x: R) {}', "regexQuote"), ('@Test(#""#) func rawEmpty() {}', "rawEmpty"), ('@Test(arguments: [(1, #""""#), (2, #""1""#)]) func rawQuotes(x: String) {}', "rawQuotes"),
                      ('@Test(#"' + "a" * 900 + ')"#) func rawParenFar(x: String) {}', "rawParenFar"), ('@Test(#"""\n' + "a" * 1900 + ')\n"""#) func rawMultiParenFar(x: String) {}', "rawMultiParenFar"), ("@Test(.bug(\"x\", id: 1)) @MainActor private final func p() {}", "p"), ('@Test("a \\" ( b") func q() {}', "q")):
        check(f"S8 認得:{src[:44]!r}", names(src) == [want], names(src))
    two = '@Test(arguments: [#""""#, "x"]) func rA() {}\n@Test(#"""\n)\n"""#) func rB() {}'
    check("S8 內容是兩個引號的原始字串不會被當成多行的開頭、把後面那支吞掉", names(two) == ["rA", "rB"], names(two))
    odd = '@Test(arguments: [/\\(/]) func openParen(x: R) {}\n%s\n@Test(arguments: [/\\)/]) func closeParen(x: R) {}'
    for what, mid, want in (("中間是 @Test", "@Test func middle() {}", "middle"), ("中間是 XCTest", "func testMiddle() {}", "testMiddle"), ("中間是 @Testing.Test", "@Testing.Test\nfunc middle() {}", "middle")):
        got = names(odd % mid)
        check(f"S8 正規式字面值有單邊括號時不會把後面的測試吞掉:{what}", got[:2] == ["openParen", want], got)
    for mark in ("@Test", "@Testing.Test"):
        got = names('@Test(arguments: [/"/]) func quote(x: R) { let q = /"/ }\n%s(arguments: [/\\)/]) func closeParen(x: R) { let r = /\\(/ }' % mark)
        check(f"S8 引號把自己的 func 蓋住時,碰到下一個 {mark} 也要放棄", got[:1] == ["quote"], got)
    got = names('@Test(arguments: [#/a(b)c/#]) func hashRegex(x: R) {}')
    check("S8 前後帶井號的正規式字面值,括號成對就認得", got == ["hashRegex"], got)
    got = names('@Test(arguments: [Foo.f(of: "x", @MainActor { $0 })], [{ @TestActor in f(1) }], funcs) func others(x: R) {}')
    check("S8 引數裡有 f 開頭的字、別的 @ 屬性照樣認得", got == ["others"], got)
    got = names('@Test("""\npay (x) \\\nmore\n""") func contLine() {}')
    check("S8 多行字串用行尾反斜線接行照樣認得", got == ["contLine"], got)
    for word in ("public", "package", "open", "private", "internal", "fileprivate", "static", "class", "final", "mutating", "override", "nonisolated"):
        check(f"S8 認得修飾詞:{word}", names(f"@Test {word} func a() {{}}") == ["a"], names(f"@Test {word} func a() {{}}"))
    for src in ("func helper() {}", "@Testable func x() {}", "@Test struct Y {}", "// @Test func z() {}", "/* @Test func z() {} */", "@Test\nstruct S { func helper() {} }", "myfunc testX()"):
        check(f"S8 不收:{src[:40]!r}", names(src) == [], names(src))
    check("S8 一支檔好幾支、順序照原樣", names("@Test func a() {}\n@Test @MainActor func b() {}\nfunc testC() {}\nfunc no() {}\n@Test(\"x\") func d() {}\n") == ["a", "b", "testC", "d"], "")
    for what, src in (("二十萬個左括號", "@Test(" + "(" * 200000), ("沒關的字串", '@Test("' + "a" * 200000), ("沒關的多行字串", '@Test("""' + 'a"' * 100000), ("沒關的標記重複五千次", '@Test("x", (1, ' * 5000),
                      ("五萬個不接函式的標記", "@Test " * 50000), ("兩萬組標記接屬性", "@Test @MainActor " * 20000), ("兩萬組帶括號的標記", "@Test(1) @A(2) " * 20000),
                      ("很長的泛型", "@Test func a<" + "T, " * 60000), ("很多個井字", "@Test(" + "#" * 200000), ("很多修飾詞", "@Test " + "public " * 50000),
                      ("沒關的原始字串重複兩萬次", '@Test(#"a ' * 20000), ("沒關的泛型重複兩萬次", "func testA<T, " * 20000), ("沒關的多行原始字串重複兩萬次", '@Test(#"""a\n' * 20000), ("沒關的標記夾別的字重複六萬次", "@Test(x, " * 60000), ("標記後面很多空白", "@Test" + " " * 200000),
                      ("很長的名字後面沒有括號", "func test" + "a" * 200000), ("名字後面很多空白", "func testA" + " " * 200000)):
        t0 = _cpu_now()
        list(rx.finditer(src))
        check(f"S8 大輸入兩秒內:{what}", _cpu_now() - t0 < 2, round(_cpu_now() - t0, 2))


def t_xcodebuild_test_guard_kill_not_run():
    """[iOS 完整名稱 S11] 壞法讓測試變成跳過時,轉接指令回 2 又印「0 failures」:記 error、帶那一行,不算抓到。真的失敗照舊歸因;別的測試格式不看這一行。
    翻紅:不看固定開頭 → 「0 failures」含 FAIL,被當成抓到。"""
    skipped = "print('testPay skipped')\n    print('TestLimitFive: 1 test skipped and 0 failures')\n    "
    for what, prof, tail, want in (("跳過", "swift-xctest", skipped + "print('" + _XCT_HEAD + "選到的測試有 1 支被跳過'); sys.exit(2)", "error"),
                                   ("真的失敗", "swift-xctest", "print('✘ Test TestLimitFive() failed after 0.001 seconds with 1 issue.'); sys.exit(65)", "killed"),
                                   ("別的測試格式", "python", skipped + "print('" + _XCT_HEAD + "x'); sys.exit(2)", "killed")):
        root, v = _mk_attr_env("import prod, sys\nif prod.LIMIT != 5:\n    " + tail + "\nprint('Executed 1 test')\n")
        (root / ".lumos" / "config.json").write_text(json.dumps({"test_profile": prof, "test": {"run_cmd": "python3 fake_runner.py"}}), encoding="utf-8")
        (root / "AppTests").mkdir()
        (root / "AppTests" / "T.swift").write_text("import Testing\n@Test func TestLimitFive() {}\n", encoding="utf-8")
        (root / "tests").mkdir()
        (root / "tests" / "test_x.py").write_text("def TestLimitFive():\n    pass\n", encoding="utf-8")
        _sg_commit(root, "swift")
        a = run(v, "guard", "kill-add", "Systems/Limit", "上限恆為5", "--file", "prod.py", "--old", "LIMIT = 5", "--new", "LIMIT = 99")
        r = run(v, "guard", "kill", "Systems/Limit", "--json")
        got = json.loads(r.stdout.strip().splitlines()[-1])["results"][0] if r.stdout.strip() else {}
        check(f"S11 {what} → {want}", got.get("verdict") == want, (got, a.stderr[-200:], r.stderr[-300:]))
        if want == "error":
            check("S11 說明帶那一行", "被跳過" in got.get("detail", ""), got)


def t_swift_test_filter_escapes_name():
    """[iOS 完整名稱 S12] 指令含 swift test 時名稱裡的正規式字元跳脫(不跳脫 `pay a|b` 會跑到 otherb);轉接指令要逐字比,不跳脫。
    翻紅:不跳脫、所有 Swift 指令都跳脫、swift 與 test 中間多空白就不認 → 各自紅。"""
    import shlex
    m = _load_lumos_inproc()
    pkg = m._SWIFT_PKG_SKELETON_RUN_CMD
    pat = lambda cmd, n, prof="swift-xctest": shlex.split(m._run_cmd_expand(cmd, n, name_filter=m.TEST_PROFILES[prof].get("name_filter", "ident")))[-1]
    raw = shlex.split(pkg)[-1]
    check("S12 直線前面多一個反斜線,其他字不變", pat(pkg, "pay a|b") == raw.replace("{method}", "pay a\\|b"), pat(pkg, "pay a|b"))
    for f, want in (("PayTests.`pay a|b`()", True), ("PayTests.otherb()", False)):
        check(f"S12 代入後對 {f} {'對得到' if want else '對不到'}", (re.search(pat(pkg, "pay a|b"), f) is not None) is want, pat(pkg, "pay a|b"))
    check("S12 一般名稱不變", pat(pkg, "testPay_2") == raw.replace("{method}", "testPay_2"), "")
    check("S12 中間空白多一點、帶路徑也認", pat("cd P && xcrun swift  test --filter '{method}'", "a.b") == "a\\.b", "")
    for cmd in ("{LUMOS} xcodebuild-test --scheme A --destination x --test {method}", "xcodebuild test -only-testing:A/B/{method}"):
        check(f"S12 其他指令原樣代入:{cmd[:30]}", pat(cmd, "pay (x)").endswith("pay (x)"), pat(cmd, "pay (x)"))
    check("S12 別的測試格式不看指令裡有沒有 swift test", pat("./swift test '{method}'", "a.b", "python") == "a.b", "")


def t_xcodebuild_test_tempdir():
    """[iOS 完整名稱 S13] 清單與結果檔都在自己的暫存資料夾、跑完刪;開跑前清超過一天的同開頭資料夾,一天內的不動。翻紅:不刪、不清、連新的也清 → 各自紅。"""
    work = Path(tempfile.mkdtemp(prefix="gctl-xct-")).resolve()
    _xct_run({}, work=work)
    tmp = work / "tmp"
    for name, age in (("lumos-xctest-old", 2 * 86400), ("lumos-xctest-new", 60), ("other-old", 2 * 86400)):
        (tmp / name).mkdir()
        os.utime(tmp / name, (time.time() - age,) * 2)
    r = _xct_run({}, work=work)
    left = sorted(p.name for p in tmp.iterdir())
    check("S13 自己的刪了、兩天前的清了、剛建的與別人的還在", r["rc"] == 0 and left == ["lumos-xctest-new", "other-old"], (r["rc"], left))
    paths = [x["argv"][x["argv"].index(k) + 1] for x in r["runs"] for k in ("-resultBundlePath", "-test-enumeration-output-path") if k in x["argv"]]
    check("S13 清單與兩次的結果檔都在專用資料夾裡、路徑都不同", len(paths) == len(set(paths)) and len(paths) >= 6 and all("/tmp/lumos-xctest-" in p for p in paths), paths)
    for cfg in ({"list": {"rc": 65}}, {"run": {"rc": 65, "json": _xct_sum(0, 1)}}, {"list": {"json": "x"}}):
        _xct_run(cfg, work=work)
    left = sorted(p.name for p in tmp.iterdir())
    check("S13 失敗也不留", left == ["lumos-xctest-new", "other-old"], left)


def t_swift_package_hint_matches_raw_names():
    """[iOS 完整名稱 S14] 純套件提示的 swift test 指令:一般名稱、帶參數、反引號名、XCTest 都對得到,不連到名字更長的。翻紅:拿掉反引號那一段、結尾不錨 → 紅。"""
    import shlex
    m = _load_lumos_inproc()
    hit = lambda n, full: re.search(shlex.split(m._run_cmd_expand(m._SWIFT_PKG_SKELETON_RUN_CMD, n, name_filter="swift"))[-1], full) is not None
    for n, full in (("testPay", "PayTests.testPay()"), ("arg", "PayTests.S/arg(n:)"), ("raw name", "PayTests.`raw name`()"), ("testPay", "PayTests.PayX/testPay"), ("pay (x)", "PayTests.S/`pay (x)`(n:)")):
        check(f"S14 {n} 對得到 {full}", hit(n, full), m._SWIFT_PKG_SKELETON_RUN_CMD)
    for n, full in (("testPay", "PayTests.testPayLater()"), ("testPay", "PayTests.mytestPay()"), ("raw name", "PayTests.`raw name 2`()"), ("raw", "PayTests.`raw name`()")):
        check(f"S14 {n} 對不到 {full}", not hit(n, full), m._SWIFT_PKG_SKELETON_RUN_CMD)


# ── 前端分層目標架構範本(2026-10-15,Projects/前端框架從vue分出_計劃 F7;形狀照 DDD 範本那三支)──
_FE_TEMPLATE = "skills/lumos-project-notes/commands/target-arch-frontend-template.md"


def _fe_template_block():
    _need_src(_FE_TEMPLATE)
    text = (Path(GRAPHCTL).resolve().parent.parent / _FE_TEMPLATE).read_text(encoding="utf-8")
    section = text.split("\n## 範本\n", 1)[1].split("\n## ", 1)[0] if "\n## 範本\n" in text else ""
    body = section.split("```markdown\n", 1)[1].split("\n```", 1)[0] if "```markdown\n" in section else ""
    check("前置:「## 範本」那一節有一個 markdown 圍欄", bool(body), section[:200])
    return body


def t_arch_target_frontend_template_valid():
    """[S20]前端範本日期佔位換成實際日期存成節點:lint 0 問題、目標架構規則讀法讀到五條有效 RULE 行;沒換佔位照抄時 lint 印日期格式警告。
    翻紅:範本任一條 RULE 少了必有鍵 → 規則數或 lint 翻紅。"""
    import datetime as _dt
    block = _fe_template_block()
    today = _dt.datetime.now(_dt.timezone.utc).astimezone().date()
    filled = block.replace("<採用日>", today.isoformat()).replace("<回頭日>", (today + _dt.timedelta(days=365)).isoformat())
    v = mkvault()
    (v / "Systems" / "前端分層目標架構.md").write_text(filled, encoding="utf-8")
    r = run(v, "lint", "Systems/前端分層目標架構")
    check("S20:換好日期後 lint 0 問題", r.returncode == 0 and "0 問題" in r.stdout, r.stdout[-500:])
    m = _load_lumos_inproc()
    rules = m._arch_target_note_rules(m._note_from_text("Systems/前端分層目標架構.md", filled))
    check("S20:讀到五條有效規則、沒有一條算過期", len(rules) == 5 and not any(e for _t, e in rules), str(rules)[:300])
    (v / "Systems" / "前端分層目標架構.md").write_text(block, encoding="utf-8")
    r2 = run(v, "lint", "Systems/前端分層目標架構")
    check("S20:沒換佔位照抄 → 印日期格式警告", "[since:<採用日>] 日期要寫成 YYYY-MM-DD" in r2.stdout, r2.stdout[-400:])


def t_arch_target_frontend_template_linked_from_usage():
    """[S21]使用說明 06 的 arch_targets 那一列同時提到 DDD 與前端兩份範本;技能首頁也指到前端範本。"""
    _need_src("skills/lumos-project-notes/commands/06-代碼審與推送.md", "skills/lumos-project-notes/SKILL.md")
    base = Path(GRAPHCTL).resolve().parent.parent / "skills" / "lumos-project-notes"
    six = (base / "commands" / "06-代碼審與推送.md").read_text(encoding="utf-8")
    rows = [ln for ln in six.split("\n") if ln.startswith("|") and "arch_targets" in ln]
    check("S21:06 的 arch_targets 那一列兩份範本都提到",
          any("target-arch-ddd-template.md" in ln and "target-arch-frontend-template.md" in ln for ln in rows), str(rows)[:300])
    check("S21:技能首頁指到前端範本", "target-arch-frontend-template.md" in (base / "SKILL.md").read_text(encoding="utf-8"), "")



# ── Android 目標架構範本(2026-10-29 起;2026-10-30 起內容改由產生器 lumos arch-template android 提供,
#    Projects/Android目標架構開關與舊檔畢業_計劃〈做法〉10:舊兩支改測產生器在 single、all、required、full、deep、any 這一組的產出)──
_ANDROID_TEMPLATE = "skills/lumos-project-notes/commands/target-arch-android-template.md"
_ARCH_TPL_DEFAULT = {"modules": "single", "legacy": "all", "usecase": "required", "ddd": "full", "interfaces": "deep", "ui_state": "any"}
_ARCH_TPL_SCOPE = "app/src/main/java/com/ex/app"
_ARCH_TPL_SCOPE2 = "core/domain/src/main/java/com/ex/app"
_ARCH_TPL_CONVENTIONS = {"viewModelsAreNamedAndPlaced"}   # 判準:命名慣例,不對應任何 RULE 行(範本 2026-10-29 的對照表就這樣標)


def _arch_tpl_repo():
    """產生器用的臨時 repo:兩個範圍目錄各有正式程式,另有測試目錄的檔(不該進舊檔清單)。回 (d, g, w, c)。"""
    d, g, w, c = _role_git_repo()
    w(f"{_ARCH_TPL_SCOPE}/domain/Order.kt", "package com.ex.app.domain\n\nclass Order\n")
    w(f"{_ARCH_TPL_SCOPE}/presentation/CartViewModel.kt", "package com.ex.app.presentation\n\nclass CartViewModel\n")
    w("app/src/test/java/com/ex/app/OrderTest.kt", "class OrderTest\n")
    w(f"{_ARCH_TPL_SCOPE2}/domain/Money.kt", "package com.ex.app.domain\n\nclass Money\n")
    c("init")
    return d, g, w, c


def _arch_tpl_call(m, repo, sw, scopes=(_ARCH_TPL_SCOPE,), section=None, node="Systems/Android目標架構", root="com.ex.app", stack="android", contexts=()):
    """在同一個程序裡叫產生器(cwd 切到 repo、收 stdout 與 stderr)→ (rc, out, err)。64 種組合各起一次子程序太慢。
    contexts(業務模組名)只在有給時才傳,沒給時呼叫寫法跟加這個參數之前一樣(Projects/CSharp模組邊界守衛_計劃 範圍 3)。"""
    import contextlib, io, os
    out, err, old = io.StringIO(), io.StringIO(), os.getcwd()
    os.chdir(repo)
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = m.cmd_arch_template(stack, root, list(scopes), dict(sw), node=node, section=section, **({"contexts": tuple(contexts)} if contexts else {}))
    finally:
        os.chdir(old)
    return rc, out.getvalue(), err.getvalue()


def _arch_tpl_kotlin_legacy_reader(test_text):
    """從產出的 Kotlin 架構測試抽出讀舊檔清單的兩條正規式原文,編成 Python 的讀法 → 函式(文字 → 路徑集合或 None=不認)。
    那兩條只用 Java 與 Python 意思相同的語法(資料檔註解寫明);Kotlin 那邊讀檔後原樣交給正規式(BOM 在正規式裡處理),這裡也原樣跑。
    Java 跟 Python 在資源上的差別(重複群組遞迴)這裡看不到,另由 _arch_tpl_java_legacy_read 用真的 Java 跑。"""
    import re
    pats = _arch_tpl_kotlin_legacy_patterns(test_text)
    if pats is None:
        return None
    doc, item = re.compile(pats[0]), re.compile(pats[1])

    def read(text):
        m = doc.search(text)
        return None if m is None else {unicodedata.normalize("NFC", x) for x in item.findall(m.group(1))}
    return read


def _arch_tpl_kotlin_legacy_patterns(test_text):
    import re
    pats = re.findall(r'val legacy(?:Doc|Item) = Regex\("""(.*?)"""\)', test_text)
    return pats if len(pats) == 2 else None


_ARCH_TPL_JAVA_READER = """import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.regex.*;
public class LegacyRead {
  static byte[] unhex(String h) { byte[] b = new byte[h.length() / 2];
    for (int i = 0; i < b.length; i++) b[i] = (byte) Integer.parseInt(h.substring(2 * i, 2 * i + 2), 16); return b; }
  static String hex(byte[] b) { StringBuilder sb = new StringBuilder(); for (byte x : b) sb.append(String.format("%02x", x & 0xff)); return sb.toString(); }
  public static void main(String[] a) throws Exception {
    Pattern doc = Pattern.compile(new String(Files.readAllBytes(Paths.get(a[0])), StandardCharsets.UTF_8));
    Pattern item = Pattern.compile(new String(Files.readAllBytes(Paths.get(a[1])), StandardCharsets.UTF_8));
    for (String line : Files.readAllLines(Paths.get(a[2]))) {
      String s = new String(unhex(line), StandardCharsets.UTF_8);
      try {
        Matcher m = doc.matcher(s);
        if (!m.find()) { System.out.println("N"); continue; }
        List<String> out = new ArrayList<>(); Matcher it = item.matcher(m.group(1));
        while (it.find()) out.add(it.group(1));
        System.out.println("Y " + hex(String.join("\\n", out).getBytes(StandardCharsets.UTF_8)));
      } catch (StackOverflowError e) { System.out.println("SOE"); }
    }
  }
}
"""


def _arch_tpl_java_legacy_read(test_text, inputs):
    """用真的 Java(java.util.regex,Kotlin 的 Regex 底下就是它)跑產出 Kotlin 裡那兩條正規式 → [None(不認)| 路徑集合 | "SOE"];
    機器上沒有能用的 java(找不到、java -version 跑不起來——例如 macOS 沒裝 JDK 時的存根——或版本低於 11)回 None,呼叫端印一行「沒驗到」;
    找得到、能用,之後編譯或執行失敗、逾時都回一筆失敗訊息讓斷言紅,不當成沒有 java(代碼審 r4 F52)。
    Java 程式只用 Java 11 就有的 API(r4 F43:HexFormat 要 17);輸入逐筆轉十六進位一行,避開換行與編碼問題。"""
    import re
    import shutil
    java = shutil.which("java")
    pats = _arch_tpl_kotlin_legacy_patterns(test_text)
    if not java or pats is None:
        return None
    try:
        v = subprocess.run([java, "-version"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    major = re.search(r'version "(?:1\.)?(\d+)', v.stderr + v.stdout) if v.returncode == 0 else None
    if major is None or int(major.group(1)) < 11:   # `java 檔名.java` 單檔執行要 Java 11 起
        return None
    d = Path(tempfile.mkdtemp(prefix="gctl-java-"))
    (d / "doc.txt").write_text(pats[0], encoding="utf-8")
    (d / "item.txt").write_text(pats[1], encoding="utf-8")
    (d / "in.txt").write_text("".join(t.encode("utf-8").hex() + "\n" for t in inputs), encoding="ascii")
    (d / "LegacyRead.java").write_text(_ARCH_TPL_JAVA_READER, encoding="utf-8")
    try:
        r = subprocess.run([java, str(d / "LegacyRead.java"), str(d / "doc.txt"), str(d / "item.txt"), str(d / "in.txt")],
                           capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as e:
        return [f"java 跑不完:{type(e).__name__}"]
    finally:
        shutil.rmtree(d, ignore_errors=True)
    if r.returncode != 0:
        return ["java 失敗:" + r.stderr[-300:]]
    out = []
    for ln in r.stdout.splitlines():
        if ln == "N":
            out.append(None)
        elif ln == "SOE":
            out.append("SOE")
        else:
            raw = bytes.fromhex(ln[2:]).decode("utf-8")
            out.append({unicodedata.normalize("NFC", x) for x in raw.split("\n")} if raw else set())
    return out


def _arch_tpl_rule_lines(node_text):
    import re
    return [ln.strip() for ln in node_text.split("\n") if re.match(r"\s+RULE:", ln)]


def _arch_tpl_funs(test_text):
    import re
    return set(re.findall(r"@Test\s+fun (\w+)\(\)", test_text))


def t_arch_target_android_template_valid():
    """[Projects/Android的MVVM與DDD目標架構範本_計劃 S1] 產生器在 single、all、required、full、deep、any 這組的節點:lint 0 問題、
    規則讀法讀到十二條有效 RULE 行、沒有一條算過期、沒有留下日期佔位。
    翻紅:資料檔任一條 RULE 少了必有鍵或條件寫錯 → 規則數或 lint 翻紅;產生器不填日期 → 佔位檢查翻紅。"""
    m = _load_lumos_inproc()
    d, _g, _w, _c = _arch_tpl_repo()
    rc, node, err = _arch_tpl_call(m, d, _ARCH_TPL_DEFAULT, section="node")
    check("前置:產生器印得出節點", rc == 0 and node.startswith("---\n"), err[-300:])
    check("S1:產出沒有留下佔位字", "{{" not in node and "<採用日>" not in node, node[:300])
    v = mkvault()
    (v / "Systems" / "Android目標架構.md").write_text(node, encoding="utf-8")
    r = run(v, "lint", "Systems/Android目標架構")
    check("S1:lint 0 問題", r.returncode == 0 and "0 問題" in r.stdout, r.stdout[-500:])
    rules = m._arch_target_note_rules(m._note_from_text("Systems/Android目標架構.md", node))
    check("S1:讀到十二條有效規則、沒有一條算過期", len(rules) == 12 and not any(e for _t, e in rules), str(rules)[:300])


def t_arch_target_android_template_linked_from_usage():
    """[Projects/Android的MVVM與DDD目標架構範本_計劃 S2] 06 的 arch_targets 那一列同時提到三份範本;技能首頁指到 Android 範本。"""
    _need_src("skills/lumos-project-notes/commands/06-代碼審與推送.md", "skills/lumos-project-notes/SKILL.md")
    base = Path(GRAPHCTL).resolve().parent.parent / "skills" / "lumos-project-notes"
    six = (base / "commands" / "06-代碼審與推送.md").read_text(encoding="utf-8")
    rows = [ln for ln in six.split("\n") if ln.startswith("|") and "arch_targets" in ln]
    names = ("target-arch-ddd-template.md", "target-arch-frontend-template.md", "target-arch-android-template.md")
    check("S2:06 的 arch_targets 那一列三份範本都提到", any(all(n in ln for n in names) for ln in rows), str(rows)[:300])
    check("S2:技能首頁指到 Android 範本", "target-arch-android-template.md" in (base / "SKILL.md").read_text(encoding="utf-8"), "")


def t_arch_target_android_template_konsist_names_match():
    """[Projects/Android的MVVM與DDD目標架構範本_計劃 S3] 產生器在預設那組的節點與架構測試兩邊一致:RULE 行綁的測試名都有同名 @Test 函式、
    每支 @Test 函式都被 RULE 行或命名慣例認領,而且八支以上。
    翻紅:改了資料檔裡的測試名沒同步 RULE 行的 [test:](或反過來)→ 兩個集合不等。"""
    import re
    m = _load_lumos_inproc()
    d, _g, _w, _c = _arch_tpl_repo()
    _rc, node, _e = _arch_tpl_call(m, d, _ARCH_TPL_DEFAULT, section="node")
    _rc, test, _e = _arch_tpl_call(m, d, _ARCH_TPL_DEFAULT, section="test")
    bound = {t for ln in _arch_tpl_rule_lines(node) for t in re.findall(r"\[test:(\w+)\]", ln)}
    defined = _arch_tpl_funs(test)
    check("前置:兩邊都讀得到七支以上", len(bound) >= 7 and len(defined) >= 8, f"{bound} / {defined}")
    check("S3:RULE 行綁的測試名與 @Test 函式一致(差的只有命名慣例)", defined == bound | _ARCH_TPL_CONVENTIONS,
          f"只在規則 {bound - defined};只在測試 {defined - bound - _ARCH_TPL_CONVENTIONS}")


def t_arch_template_android_all_combos():
    """[Projects/Android目標架構開關與舊檔畢業_計劃 S1] 六個開關 64 種組合逐一產出:節點 lint 0 問題、
    有效 RULE 行數=9 條共通+ddd=full 的 3 條+modules=multi 的 1 條、沒有過期;RULE 綁的測試都在同份 Konsist 檔、
    Konsist 檔的測試都被 RULE 或命名慣例認領;arch_targets 經讀宣告的函式讀出的條數=--scope 個數(multi 給兩個範圍)。
    判準:規則數由計劃〈做法〉9 的開關語意推出(lite 拿掉三條聚合類、multi 多一條模組依賴,其餘開關只換寫法不增減)。
    lint 一次只收一篇、64 篇各起一次子程序太慢:各組合的節點只差 RULE 行與正文的標題、開關註記,所以把 64 組出現過的 RULE 行
    聯集放進預設組的框架 lint 一次(每一行都被 lint 看過),另把預設組與六個開關全部反過來那組整篇各 lint 一次。
    翻紅:資料檔某塊條件寫錯(兩塊同時收或都不收)→ 該組合的規則數或測試名對不上;某條 RULE 缺必有鍵 → 聯集那篇 lint 翻紅。"""
    import itertools, json as _j, re
    m = _load_lumos_inproc()
    d, _g, _w, _c = _arch_tpl_repo()
    keys = list(_ARCH_TPL_DEFAULT)
    opts = {"modules": ("single", "multi"), "legacy": ("all", "new-only"), "usecase": ("required", "optional"),
            "ddd": ("full", "lite"), "interfaces": ("deep", "always"), "ui_state": ("single", "any")}
    v = mkvault()
    bad, n, union, full = [], 0, [], {}
    for vals in itertools.product(*(opts[k] for k in keys)):
        sw = dict(zip(keys, vals))
        scopes = (_ARCH_TPL_SCOPE, _ARCH_TPL_SCOPE2) if sw["modules"] == "multi" else (_ARCH_TPL_SCOPE,)
        name = f"Systems/Android目標架構{n}"
        got = {s: _arch_tpl_call(m, d, sw, scopes=scopes, section=s, node=name) for s in ("node", "targets", "test")}
        if any(rc != 0 for rc, _o, _e in got.values()):
            bad.append((sw, "產生器失敗", [e for _r, _o, e in got.values()]))
            continue
        node, test = got["node"][1], got["test"][1]
        n += 1
        union += [ln for ln in _arch_tpl_rule_lines(node) if ln not in union]
        if all(sw[k] == _ARCH_TPL_DEFAULT[k] for k in keys) or all(sw[k] != _ARCH_TPL_DEFAULT[k] for k in keys):
            full[name] = node
        rules = m._arch_target_note_rules(m._note_from_text(f"{name}.md", node))
        want = 9 + (3 if sw["ddd"] == "full" else 0) + (1 if sw["modules"] == "multi" else 0)
        if len(rules) != want or any(e for _t, e in rules):
            bad.append((sw, f"規則 {len(rules)} 條,應為 {want}"))
        bound = {t for ln in _arch_tpl_rule_lines(node) for t in re.findall(r"\[test:(\w+)\]", ln)}
        funs = _arch_tpl_funs(test)
        if not bound <= funs or not funs <= bound | _ARCH_TPL_CONVENTIONS:
            bad.append((sw, f"規則綁了沒定義 {bound - funs};定義了沒人認領 {funs - bound - _ARCH_TPL_CONVENTIONS}"))
        t_rules, t_warns = m._arch_targets_config(_j.loads(got["targets"][1]))
        if t_warns or len(t_rules) != len(scopes):
            bad.append((sw, f"宣告讀出 {len(t_rules)} 條、警告 {t_warns}"))
    check("S1:64 種組合都產得出來、規則數與測試名都對得上", n == 64 and not bad, str(bad[:3]))
    check("前置:整篇 lint 的兩組都產出了、聯集至少二十條", len(full) == 2 and len(union) >= 20, f"{list(full)} / {len(union)}")
    frame = next(iter(full.values())).split("\n")
    head = [ln for ln in frame[:frame.index("summary: |-") + 1]]
    tail = frame[frame.index("---", 1):]
    full["Systems/Android目標架構聯集"] = "\n".join(head + ["  " + ln for ln in union] + tail)
    for name, text in full.items():
        (v / f"{name}.md").write_text(text, encoding="utf-8")
        r = run(v, "lint", name)
        check(f"S1:{name.split('/')[-1]} lint 0 問題", r.returncode == 0 and "0 問題" in r.stdout, r.stdout[-600:])


def t_arch_template_android_switch_effects():
    """[Projects/Android目標架構開關與舊檔畢業_計劃 S2] 從預設組只切一個開關,產出只在那個開關負責的地方不同。
    判準來自計劃〈做法〉9:usecase=optional 換掉用例與 ViewModel 建構子兩條、測試不再擋 Repository 結尾而改擋 data 層四種結尾;
    ddd=lite 少三條規則與三支聚合類測試、RULE 行沒有「聚合」;interfaces=always 換掉深模組那條、用例測試認 UseCaseImpl、多一支介面測試;
    ui_state=single 換掉唯讀狀態那條與它的測試;modules=multi 只多一條模組依賴、測試檔除了開頭的開關註記一字不差。
    翻紅:任一開關多換或少換一條規則或一支測試 → 對應的差集條數翻紅。"""
    import re
    m = _load_lumos_inproc()
    d, _g, _w, _c = _arch_tpl_repo()

    def gen(**flip):
        sw = dict(_ARCH_TPL_DEFAULT, **flip)
        node = _arch_tpl_call(m, d, sw, section="node")[1]
        test = _arch_tpl_call(m, d, sw, section="test")[1]
        return set(_arch_tpl_rule_lines(node)), test, _arch_tpl_funs(test)
    b_rules, b_test, b_funs = gen()
    check("前置:預設組十二條規則、九支測試", len(b_rules) == 12 and len(b_funs) == 9, f"{len(b_rules)} / {b_funs}")
    req = re.search(r"fun viewModelDependsOnUseCasesNotFrameworkOrRepository\(\)\s*\{.*?\n    \}", b_test, re.S)
    check("S2:usecase=required 的 ViewModel 測試不比 optional 鬆:Repository 之外也擋 RepositoryImpl、DataSource、Dao、Api(代碼審 r1 F5)",
          bool(req) and all(f'"{x}"' in req.group(0) for x in ("Repository", "RepositoryImpl", "DataSource", "Dao", "Api"))
          and "dataSuffixes.any { type.endsWith(it) }" in req.group(0), "")

    rules, test, funs = gen(usecase="optional")
    gone, new = b_rules - rules, rules - b_rules
    check("S2:usecase=optional 只換用例與 ViewModel 建構子兩條",
          len(gone) == 2 and len(new) == 2 and all(("用例" in x or "建構子" in x) for x in gone | new), str(new)[:300])
    vm_rule = next((x for x in new if "建構子" in x), "")
    check("S2:usecase=optional 的 ViewModel 規則收 Repository 介面、只禁 data 層實作與資料來源",
          "Repository 介面" in vm_rule and "不直接收 Repository" not in vm_rule and "RepositoryImpl" in vm_rule, vm_rule)
    vm_fun = re.search(r"fun viewModelDependsOn\w+\(\)\s*\{.*?\n    \}", test, re.S)
    body = vm_fun.group(0) if vm_fun else ""
    check("S2:usecase=optional 的 ViewModel 測試不再擋 Repository 結尾,改擋 RepositoryImpl、DataSource、Dao、Api",
          'endsWith("Repository")' not in body and all(f'"{s}"' in body for s in ("RepositoryImpl", "DataSource", "Dao", "Api")), body[:400])

    rules, test, funs = gen(ddd="lite")
    check("S2:ddd=lite 剩九條、RULE 行不含「聚合」", len(rules) == 9 and not any("聚合" in x for x in rules), str([x for x in rules if "聚合" in x])[:200])
    check("S2:ddd=lite 少的正好是三支聚合類測試",
          b_funs - funs == {"aggregateRootsHideMutableState", "aggregatesReferenceOthersByIdOnly", "valueObjectsAreImmutable"} and funs <= b_funs,
          str(b_funs - funs))

    rules, test, funs = gen(interfaces="always")
    gone, new = b_rules - rules, rules - b_rules
    check("S2:interfaces=always 拿掉深模組那條、換成一律介面那條",
          len(gone) == 1 and "深模組" in next(iter(gone)) and len(new) == 1 and "一律寫成介面" in next(iter(new)), str(new)[:200])
    uc = re.search(r"fun useCasesExposeSingleInvoke\(\)\s*\{.*?\n    \}", test, re.S)
    check("S2:interfaces=always 的用例測試篩選認 UseCaseImpl", bool(uc) and 'endsWith("UseCaseImpl")' in uc.group(0), "")
    check("S2:interfaces=always 多一支介面測試", funs - b_funs == {"implementationsImplementSameNameInterface"} and b_funs <= funs, str(funs - b_funs))

    rules, test, funs = gen(ui_state="single")
    gone, new = b_rules - rules, rules - b_rules
    check("S2:ui_state=single 換成單一 uiState 那條", len(gone) == 1 and len(new) == 1 and "只公開一個 uiState" in next(iter(new)), str(new)[:200])
    check("S2:ui_state=single 的測試跟著換", funs ^ b_funs == {"viewModelExposesReadOnlyState", "viewModelExposesSingleUiState"}, str(funs ^ b_funs))

    rules, test, funs = gen(modules="multi")
    check("S2:modules=multi 只多一條模組依賴規則", rules > b_rules and len(rules - b_rules) == 1 and "模組依賴" in next(iter(rules - b_rules)), "")

    def strip(t):
        return "\n".join(ln for ln in t.split("\n") if "開關:" not in ln)
    check("S2:modules=multi 的測試檔只差開頭的開關註記(分層與 Android 匯入兩支照留)",
          strip(test) == strip(b_test) and {"layersDependOnlyInward", "domainHasNoAndroidImports"} <= funs, "")


def t_arch_template_android_legacy_modes():
    """[Projects/Android目標架構開關與舊檔畢業_計劃 S3] legacy=new-only 的舊檔清單是 {"files": [...]}:列出範圍底下 git 已追蹤、
    架構對齊會拿來審或架構測試會掃的每支檔(含 xml、gradle 腳本、圖片、androidTest、testFixtures、integrationTest、src/main 底下 test/ 段的 .kt;
    兩邊都不看的 src/test、.md 不收),
    不含前綴相同的鄰目錄,轉 NFC、依字典序,方括號與星號照字面;檔名含雙引號、反斜線或控制字元時拒絕;legacy=all 不產清單。
    判準:期望清單在這裡逐支手寫;另對範圍內每支檔比對「在清單上」⇔「架構對齊分目標時會命中這條宣告」(代碼審 r1 正確性席 F4:
    清單漏收的舊檔採用後一碰就照目標審)。
    翻紅:清單改用自訂的測試目錄排除 → androidTest、testFixtures 那兩支漏掉;只照架構對齊的判定 → mysrc/test/Q.kt 漏掉(代碼審 r2);
    不轉 NFC → Café 那支對不上;範圍比對不以斜線為界 → cartx 混進來。"""
    import json as _j
    import re
    m = _load_lumos_inproc()
    d, g, w, c = _role_git_repo()
    g("config", "core.precomposeunicode", "false")   # macOS 的 git 預設把 NFD 檔名轉成 NFC 再印,關掉才跟 Linux 一樣吐 NFD、守得到產生器自己的 NFC
    sc = "feature/cart"
    cafe_nfd = unicodedata.normalize("NFD", f"{sc}/src/main/java/x/Café.kt")
    for rel in (f"{sc}/src/main/java/x/A.kt", f"{sc}/src/main/res/layout/b.xml", f"{sc}/build.gradle.kts",
                f"{sc}/src/main/java/x/a[1]*.kt", cafe_nfd, f"{sc}/src/main/java/mysrc/test/Q.kt",
                f"{sc}/src/test/java/x/ATest.kt", f"{sc}/src/androidTest/java/x/B.kt", f"{sc}/src/testFixtures/java/x/F.kt",
                f"{sc}/src/main/res/drawable/p.png", f"{sc}/README.md", f"{sc}/src/integrationTest/java/x/I.kt",
                f"{sc}/src/androidTest/java/x/test/H.kt", f"{sc}/src/main/java/x/src/test/Z.kt", "feature/cartx/src/main/java/x/Z.kt"):
        w(rel, "x\n")
    c("init")
    sw = dict(_ARCH_TPL_DEFAULT, legacy="new-only")
    rc, out, err = _arch_tpl_call(m, d, sw, scopes=(sc,), section="legacy")
    want = sorted([f"{sc}/build.gradle.kts", f"{sc}/src/main/java/x/A.kt", f"{sc}/src/main/java/mysrc/test/Q.kt",
                   f"{sc}/src/main/java/x/src/test/Z.kt",
                   f"{sc}/src/integrationTest/java/x/I.kt",
                   unicodedata.normalize("NFC", f"{sc}/src/main/java/x/Café.kt"), f"{sc}/src/main/java/x/a[1]*.kt",
                   f"{sc}/src/main/res/layout/b.xml", f"{sc}/src/main/res/drawable/p.png",
                   f"{sc}/src/androidTest/java/x/B.kt", f"{sc}/src/testFixtures/java/x/F.kt"])
    try:
        got = _j.loads(out)
    except ValueError:
        got = None
    check("S3:new-only 印出 {\"files\": [...]} 的 JSON", rc == 0 and isinstance(got, dict) and list(got) == ["files"], (out + err)[-300:])
    check("S3:清單正好是範圍內架構對齊會審或架構測試會掃的檔(含 xml、gradle、圖片、androidTest、testFixtures、integrationTest、src/main 底下 test/ 段的 .kt;不含 src/test、.md、鄰目錄),NFC、字典序、方括號星號照字面",
          (got or {}).get("files") == want, f"{(got or {}).get('files')} ≠ {want}")
    listed = set((got or {}).get("files") or [])
    tracked = [unicodedata.normalize("NFC", x) for x in g("ls-files", "-z").stdout.split("\0") if x.startswith(sc + "/")]
    rules = [(sc + "/**", "Systems/Android目標架構")]
    # 判準:架構對齊那頭問審查用的函式;架構測試那頭照 Konsist 0.17.3 的算法在這裡用另一種寫法重寫
    # (第一個 src/ 段之後那段是原始碼集名稱,取第一個冒號之後、轉小寫含 test 就是測試;沒有 src/ 段時名稱是空字串)
    def konsist_scans(f):
        m = re.match(r"(?:[^/]*/)*?src/([^/]*)/", f)
        name = m.group(1).partition(":")[2] or m.group(1) if m else ""
        return f.endswith(".kt") and "test" not in name.lower()
    odd = [f for f in tracked if (f in listed) != (m._arch_target_rule_index(f, rules) is not None or konsist_scans(f))]
    check("S3:範圍內每支檔「在清單上」⇔「架構對齊會審或架構測試會掃」", len(tracked) == 14 and not odd, f"{len(tracked)} / {odd}")
    # 代碼審 r4 F41、F51、F42:Konsist 判法只有在多個 src/ 段、沒有 src/ 段、多個冒號時跟簡化寫法不同,逐案直接問
    cases = {"feature/cart/src/main/java/x/src/test/Z.kt": False, "tests/app/N.kt": False, "app/src/androidTest/x/A.kt": True,
             "app/src/x:test:main/y/A.kt": True, "app/src/x:main:test/y/A.kt": True, "app/src/a:b/y/test/A.kt": False}
    wrong = {f: m._arch_tpl_konsist_test(f) for f, want_t in cases.items() if m._arch_tpl_konsist_test(f) != want_t}
    check("S3:Konsist 判測試原始碼集照它的算法(第一個 src/ 段、沒有 src/ 是空字串、第一個冒號之後)", not wrong, str(wrong))
    test_new = _arch_tpl_call(m, d, sw, scopes=(sc,), section="test")[1]
    reader = _arch_tpl_kotlin_legacy_reader(test_new)
    check("S3:產生器寫出的清單,產出的架構測試讀得進去、讀出同一份", reader is not None and reader(out) == set(want), "")
    rc_all, out_all, err_all = _arch_tpl_call(m, d, _ARCH_TPL_DEFAULT, scopes=(sc,), section="legacy")
    rc_pv, pv, _e = _arch_tpl_call(m, d, _ARCH_TPL_DEFAULT, scopes=(sc,))
    check("S3:legacy=all 不產舊檔清單(--print legacy 拒絕、預覽沒有 files)",
          rc_all == 2 and not out_all and "不產舊檔清單" in err_all and rc_pv == 0 and '"files"' not in pv, err_all[-200:])
    for label, bad_name in (("雙引號", 'q"x.kt'), ("反斜線", "b\\x.kt"), ("控制字元", "c\x01x.kt")):
        g("checkout", "-q", "-b", f"bad{label}", "main")
        w(f"{sc}/src/main/java/x/{bad_name}", "x\n")
        c(f"add {label}")
        rc_b, out_b, err_b = _arch_tpl_call(m, d, sw, scopes=(sc,), section="legacy")
        check(f"S3:檔名含{label}時拒絕並列出那支", rc_b == 2 and not out_b and repr(f"{sc}/src/main/java/x/{bad_name}") in err_b, err_b[-300:])
        g("checkout", "-q", "main")


def t_arch_template_android_scope_and_print():
    """[Projects/Android目標架構開關與舊檔畢業_計劃 S4] --scope 不合法(空、點號、./ 或 / 開頭、反斜線、控制字元、萬用字元、空段或 .. 段、
    少於兩段、底下沒有 git 已追蹤的檔)一律 rc 2 說明;結尾斜線去掉;--print 只印那一段原文;跑完專案裡沒有多出或改動任何檔(走子程序)。
    翻紅:拿掉任一道 --scope 檢查 → 對應那一行 rc 變 0;--print 混進標題 → 原文檢查翻紅。"""
    import json as _j
    m = _load_lumos_inproc()
    d, g, _w, _c = _arch_tpl_repo()
    # 每個壞範圍除了要測的那一項,其他都合法(至少兩段、底下有檔);比對拒絕原因,同一個輸入被別道檢查擋下也算沒守住
    glob_bad = "以 ./ 或 / 開頭,或有反斜線"
    for s, why in (("", glob_bad), ("  ", glob_bad), (".", "是點號"), ("./app/src", glob_bad), ("/app/src", glob_bad),
                   ("app\\src/main", glob_bad), ("app/s\x01rc", "控制字元"), ("app/src/*", "萬用字元"), ("app/sr?", "萬用字元"),
                   ("app/[s]rc", "萬用字元"), ("app//src", "空段"), ("app/../app/src", "空段"), ("app/./src", "空段"),
                   ("app", "少於兩段"), ("nothere/src", "沒有任何 git 已追蹤的檔")):
        rc, out, err = _arch_tpl_call(m, d, _ARCH_TPL_DEFAULT, scopes=(s,), section="targets")
        check(f"S4:--scope {s!r} 拒絕並說明「{why}」", rc == 2 and not out and "--scope" in err and why in err, f"rc={rc} {err[-200:]}")
    rc, out, _e = _arch_tpl_call(m, d, _ARCH_TPL_DEFAULT, scopes=(_ARCH_TPL_SCOPE + "/",), section="targets")
    check("S4:結尾斜線去掉", rc == 0 and _j.loads(out)["arch_targets"][0]["path"] == _ARCH_TPL_SCOPE + "/**", out[:200])
    before = g("status", "--porcelain", "--untracked-files=all", "--ignored").stdout
    flags = ["arch-template", "android", "--root", "com.ex.app", "--scope", _ARCH_TPL_SCOPE] + \
            [x for k, v in _ARCH_TPL_DEFAULT.items() for x in ("--" + k.replace("_", "-"), v)]
    outs = {}
    for sec in ("node", "targets", "test", None):
        r = subprocess.run([sys.executable, GRAPHCTL, *flags, *(["--print", sec] if sec else [])], capture_output=True, text=True, cwd=str(d))
        outs[sec] = r
    check("S4:四次子程序都 rc 0", all(r.returncode == 0 for r in outs.values()), str({k: r.stderr[-200:] for k, r in outs.items() if r.returncode}))
    check("S4:--print node 只印節點原文", outs["node"].stdout.startswith("---\n") and "── " not in outs["node"].stdout, outs["node"].stdout[:120])
    check("S4:--print targets 只印宣告原文(整段讀得成 JSON)", list(_j.loads(outs["targets"].stdout)) == ["arch_targets"], outs["targets"].stdout[:120])
    check("S4:--print test 只印架構測試原文", outs["test"].stdout.startswith("// 架構規則測試") and outs["test"].stdout.rstrip().endswith("}")
          and "── " not in outs["test"].stdout, outs["test"].stdout[:120])
    check("S4:不帶 --print 印四段預覽,每段標存放位置",
          all(f"── {k}:" in outs[None].stdout for k in ("node", "targets", "legacy", "test")) and ".lumos/config.json" in outs[None].stdout, outs[None].stdout[:300])
    after = g("status", "--porcelain", "--untracked-files=all", "--ignored").stdout
    check("S4:跑完專案裡沒有多出或改動任何檔", before == after == "", after[:300])


def t_arch_template_android_doc_matches_switches():
    """[Projects/Android目標架構開關與舊檔畢業_計劃 S7] 技能文件〈開關〉表列的旗標與選項,跟產生器 --help 實際收的完全一致。
    判準:兩邊各自從原文讀(文件表格、argparse 印的 {選項}),不從產生器的開關表抄。
    翻紅:文件改了一個選項名、或產生器加了開關沒寫進文件 → 兩個 dict 不等。"""
    import re
    _need_src(_ANDROID_TEMPLATE)
    text = (Path(GRAPHCTL).resolve().parent.parent / _ANDROID_TEMPLATE).read_text(encoding="utf-8")
    doc = _arch_doc_switch_table(text)
    r = subprocess.run([sys.executable, GRAPHCTL, "arch-template", "--help"], capture_output=True, text=True)
    helped = {f"--{k}": set(v.split(",")) for k, v, who in
              re.findall(r"^  --([a-z-]+) \{([a-z,-]+)\}\s+開關[^;]*;\s*([a-z、\s]+?)\s*收", r.stdout, re.MULTILINE) if "android" in who}
    check("前置:文件表與 --help 都讀到六個開關", len(doc) == 6 and len(helped) == 6, f"{doc} / {helped}")
    check("S7:文件的開關與選項跟產生器實際收的一致", doc == helped, f"文件 {doc} ≠ 產生器 {helped}")


_CSHARP_ARCH_DOC = "skills/lumos-project-notes/commands/target-arch-csharp-template.md"


def _arch_doc_section(text, title):
    """目標架構採用文件裡一個二級標題底下的內文(到下一個二級標題為止);沒有那一節回空字串。各棧的採用文件共用。"""
    mark = f"\n## {title}\n"
    return text.split(mark, 1)[1].split("\n## ", 1)[0] if mark in text else ""


def _arch_doc_switch_table(text):
    """採用文件〈開關〉表讀成 {旗標: 選項集合}:第一格取反引號包的 --旗標,第二格取反引號包的選項。各棧的採用文件共用。"""
    import re
    doc = {}
    for ln in _arch_doc_section(text, "開關").split("\n"):
        cells = ln.split("|")
        if not ln.startswith("|") or len(cells) < 4:
            continue
        flag = re.findall(r"`(--[a-z-]+)`", cells[1])
        if flag:
            doc[flag[0]] = set(re.findall(r"`([a-z-]+)`", cells[2]))
    return doc


def t_arch_template_stack_guard_edges():
    """[Projects/CSharp架構守衛_計劃 S5、S30] 產生器幾道判斷的邊界(派代碼審前逐條改壞時照綠的五處;各補一個只有那一處改壞才會紅的輸入)。
    翻紅:塊頭同一個開關寫兩次不擋;資料檔沒有任何塊回空清單不報;範圍裡是別的棧的檔又缺層專案檔時先報缺層(看不到「改用哪個棧」的建議);
    重疊的範圍把同一支層專案檔算成兩支;範圍裡除了別的棧的原始碼還有文件檔時硬套防呆不報。"""
    m = _load_lumos_inproc()
    sw = m._ARCH_TPL_STACKS["csharp"]["switches"]
    got = m._arch_tpl_blocks("=== node ddd=full,ddd=full\nx\n", sw)
    check("資料檔:塊頭同一個開關寫兩次 → 拒絕", got[0] is None and "塊頭的條件寫錯" in str(got[1]), str(got))
    got = m._arch_tpl_blocks("只有散文沒有塊頭\n", sw)
    check("資料檔:沒有任何塊 → 拒絕(不回空清單)", got == (None, "沒有任何塊"), str(got))
    why = m._arch_tpl_scope_fit("csharp", "Shop", {"src/Shop.Domain": ["src/Shop.Domain/A.kt"]})
    check("S5:別的棧的檔又缺層專案檔 → 先報硬套防呆(建議改用 android),不是先報缺四層",
          why is not None and why.startswith("這些 --scope 底下有別的棧的原始碼檔") and "lumos arch-template android" in why, str(why))
    why = m._arch_tpl_stack_mismatch("csharp", {"src/app": ["src/app/A.kt", "src/app/README.md", "src/app/res/a.xml"]})
    check("S5:範圍裡是 .kt 加文件與資源檔 → 照樣擋下並建議 android(認棧只要有一支對得上)", why is not None and "lumos arch-template android" in why, str(why))
    layers = [f"src/app/Shop.{x}/Shop.{x}.csproj" for x in ("Domain", "Application", "Infrastructure", "Api")]
    under = {"src/app": layers + ["src/app/Shop.Api/Program.cs"], "src/app/Shop.Api": ["src/app/Shop.Api/Shop.Api.csproj", "src/app/Shop.Api/Program.cs"]}
    why = m._arch_tpl_layers_csharp("Shop", under)
    check("S30:兩個重疊的範圍、同一支層專案檔落在兩邊 → 只算一支、放行", why is None, str(why))
    under["src/other"] = ["src/other/Shop.Api.csproj"]
    why = m._arch_tpl_layers_csharp("Shop", under)
    check("S30:真的有第二支同名的層專案檔 → 點名兩支", why is not None and "Shop.Api.csproj(2 支)" in why, str(why))


def t_arch_target_csharp_template_linked_from_usage():
    """[Projects/CSharp架構守衛_計劃 S29] 06 的 arch_targets 那一列與技能首頁都指到 C# 採用文件,而且那支檔真的在。
    翻紅:06 那一列或技能首頁拿掉 C# 範本的檔名、或檔改名沒同步 → 各自那一行紅。"""
    _need_src("skills/lumos-project-notes/commands/06-代碼審與推送.md", "skills/lumos-project-notes/SKILL.md", _CSHARP_ARCH_DOC)
    base = Path(GRAPHCTL).resolve().parent.parent / "skills" / "lumos-project-notes"
    six = (base / "commands" / "06-代碼審與推送.md").read_text(encoding="utf-8")
    rows = [ln for ln in six.split("\n") if ln.startswith("|") and "arch_targets" in ln]
    check("S29:06 的 arch_targets 那一列連到 C# 範本", any("(target-arch-csharp-template.md)" in ln for ln in rows), str(rows)[:300])
    check("S29:技能首頁指到 C# 範本", "commands/target-arch-csharp-template.md" in (base / "SKILL.md").read_text(encoding="utf-8"), "")
    check("S29:被指到的那支檔存在", (base / "commands" / "target-arch-csharp-template.md").is_file(), "")


def t_arch_template_csharp_doc_matches_switches():
    """[Projects/CSharp架構守衛_計劃 S12] C# 採用文件〈開關〉表列的旗標與選項,跟產生器棧別表的 csharp 那一列完全一致。
    判準:文件那一邊從表格原文讀;產生器那一邊讀棧別表(--help 的選項是各棧聯集,modules 會多出 csharp 不收的 single,不能拿來比)。
    翻紅:文件改了一個選項名、多寫 csharp 不收的選項、或產生器加了開關沒寫進文件 → 兩個 dict 不等。"""
    import re
    _need_src(_CSHARP_ARCH_DOC)
    text = (Path(GRAPHCTL).resolve().parent.parent / _CSHARP_ARCH_DOC).read_text(encoding="utf-8")
    doc = _arch_doc_switch_table(text)
    m = _load_lumos_inproc()
    want = {f"--{k}": set(v) for k, v in m._ARCH_TPL_STACKS["csharp"]["switches"].items()}
    check("前置:文件表與棧別表都讀到四個開關", len(doc) == 4 and len(want) == 4, f"{doc} / {want}")
    check("S12:文件的開關與選項跟產生器棧別表的 csharp 列一致", doc == want, f"文件 {doc} ≠ 產生器 {want}")
    # Projects/CSharp模組邊界守衛_計劃 範圍 4:--context 不是開關、不列進開關表,另寫在〈有業務模組時〉
    check("模組邊界:--context 不在開關表、寫在〈有業務模組時〉", "--context" not in doc and "--context" in (_arch_doc_section(text, "有業務模組時") or ""), "")


def t_arch_template_csharp_doc_adoption_steps():
    """[Projects/CSharp架構守衛_計劃 S26、S39] C# 採用文件寫明三個步驟與 G03–G05 不豁免(S26),以及第一輪折入的八項(S39)。
    判準:每一項在它該在的那一節裡找那一項特有的字(指令、檔名、規則代號),不在整份文件裡找泛用字。
    翻紅:刪掉某一步或某一項、或把它搬到別節 → 那一項自己的那一行紅。"""
    import re
    _need_src(_CSHARP_ARCH_DOC)
    text = (Path(GRAPHCTL).resolve().parent.parent / _CSHARP_ARCH_DOC).read_text(encoding="utf-8")
    fit, steps, legacy, gaps, ask = (_arch_doc_section(text, n) for n in
                                     ("先確認用不用得了", "採用步驟", "舊檔清單管得到什麼", "規則看不到、要自己補的地方", "先問人三題"))
    check("前置:五節都讀得到", all((fit, steps, legacy, gaps, ask)), [bool(x) for x in (fit, steps, legacy, gaps, ask)])
    bold = set(re.findall(r"^\d+\. \*\*([^*]+?)。?\*\*", steps, re.MULTILINE))
    for step in ("拆檔", "移開重複套件", "改 `Anchors`"):
        check(f"S26:採用步驟有「{step}」這一步", step in bold, sorted(bold))
    check("S26:拆檔那一步講檔界標頭", "檔界標頭" in steps and "// ── 檔案:" in steps, "")
    check("S26:移開重複套件那一步講 Directory.Build.props", "`Directory.Build.props`" in steps, "")
    check("S26:G03–G05 不豁免寫在舊檔清單那一節", "**G03–G05 不豁免。**" in legacy and "`--ddd lite`" in legacy, "")
    eight = (
        ("四層各一個範圍", steps.count("--scope src/Shop.") == 4 and "四層都要給" in steps),
        ("不支援 repo 根", "專案目錄不能直接放在 repo 根" in fit),
        ("加進方案檔並確認測試數不是零", "`dotnet sln add tests/<根>.Architecture.Tests`" in steps and "測試數不是零" in steps),
        ("中央套件管理", "`ManagePackageVersionsCentrally`" in steps and "NU1008" in steps),
        ("測試專案放 tests/", "**測試專案放在 `tests/` 底下**" in steps),
        ("框架前綴清單自己補", "**框架前綴清單自己補。**" in gaps and "`FrameworkNamespaces`" in gaps),
        ("名字結尾類規則會空轉", "**名字結尾類的規則會空轉。**" in gaps and "N01" in gaps and "N02" in gaps),
        ("L00 紅怎麼處理", "**L00 紅怎麼處理。**" in legacy and "`#if`" in legacy),
        ("有事件不走 outbox", "有領域事件但不走 outbox 的專案選 `outbox`" in ask and "T02、T03" in ask),
    )
    for name, ok in eight:
        check(f"S39:寫明「{name}」", ok, "")


def t_arch_template_android_konsist_legacy_shape():
    """[Projects/Android目標架構開關與舊檔畢業_計劃 S8] 產出的 Konsist 檔:往上找 .lumos/config.json、找不到就 error;範圍目錄寫成常數;
    聚合根名單取自全部正式程式(all)、受檢查的是過濾後的範圍(scope);new-only 讀舊檔清單的 files 陣列、檔不存在或取不出就失敗;
    all 不碰舊檔清單。翻紅:聚合根名單改從 scope 算、new-only 不讀清單、all 也讀清單 → 各自那一行翻紅。"""
    import re
    m = _load_lumos_inproc()
    d, _g, _w, _c = _arch_tpl_repo()
    new = _arch_tpl_call(m, d, dict(_ARCH_TPL_DEFAULT, legacy="new-only"), scopes=(_ARCH_TPL_SCOPE, _ARCH_TPL_SCOPE2), section="test")[1]
    old = _arch_tpl_call(m, d, _ARCH_TPL_DEFAULT, section="test")[1]
    for label, t in (("new-only", new), ("all", old)):
        check(f"S8:{label} 往上找 .lumos/config.json 當根、找不到就 error",
              re.search(r'generateSequence\(File\(System\.getProperty\("user\.dir"\)\)[^\n]*\n[^\n]*\.lumos/config\.json[^\n]*\n\s*\?: error\(', t) is not None, "")
        check(f"S8:{label} 聚合根名單取自全部正式程式、檢查的是範圍內的", "val rootNames = all.classes()" in t
              and "scope.classes().filter { it.hasAnnotationWithName(\"AggregateRoot\") }.forEach" in t and "val scope = all.slice" in t, "")
    check("S8:範圍目錄寫成常數(兩個範圍都在)", f'private val scopeDirs = listOf("{_ARCH_TPL_SCOPE}", "{_ARCH_TPL_SCOPE2}")' in new, "")
    check("S8:new-only 讀舊檔清單的 files 陣列,檔不存在或取不出就失敗",
          'readLegacyFiles(File(repoRoot, ".lumos/arch-legacy.json"))' in new and "check(f.isFile)" in new
          and '?: error("舊檔清單 ${f.path} 的形狀架構測試不認' in new and "rel !in legacyFiles" in new, "")
    check("S8:all 的產出不讀舊檔清單", "arch-legacy" not in old and "legacyFiles" not in old, "")
    # 代碼審 r1 正確性席 F1:Kotlin 那邊判範圍與清單的幾行要跟 lumos 一致(斜線為界、兩邊轉 NFC);工具鏈 repo 編譯不到 Kotlin,只能釘原文
    for label, t in (("new-only", new), ("all", old)):
        check(f"S8:{label} 範圍以斜線為界、相對路徑轉 NFC、範圍常數也轉 NFC",
              'scopeDirs.any { rel == it || rel.startsWith("$it/") }' in t
              and "nfc(File(path).canonicalFile.relativeTo(repoRoot).invariantSeparatorsPath)" in t
              and ".map { nfc(it) }" in t, "")
    check("S8:new-only 清單的每個字串轉 NFC 再比", ".map { nfc(it.groupValues[1]) }" in new, "")
    dom = re.search(r"fun domainHasNoAndroidImports\(\)\s*\{.*?\n    \}", new, re.S)
    check("S8:領域層測試照 RULE 寫的範圍擋 Android、AndroidX、Retrofit 與常見序列化框架的 import(代碼審 r3 F24)",
          bool(dom) and all(f'"{x}"' in dom.group(0) for x in ("android.", "androidx.", "retrofit2.", "kotlinx.serialization.",
                                                               "com.squareup.moshi.", "com.google.gson.", "com.fasterxml.jackson."))
          and "frameworkPrefixes.any { imp.name.startsWith(it) }" in dom.group(0), "")
    # 代碼審 r2 F11:Kotlin 讀清單原本只比對原文,改壞照綠。改成兩條 Java 與 Python 同義的正規式,這裡抽出來實際跑,
    # 判準是標準 JSON(lumos 讀清單用的就是它):Kotlin 讀得進去的,JSON 一定也讀得進去而且讀出同一份;產生器寫得出的形狀一定讀得進去
    import json as _j
    read = _arch_tpl_kotlin_legacy_reader(new)
    check("前置:產出的 Kotlin 抽得到兩條讀清單的正規式", read is not None, "")
    must_read = {
        '{"files": []}': set(), '{\n  "files": []\n}\n': set(), '{"files":["a.kt"]}': {"a.kt"},
        '{\r\n  "files": [\r\n    "a/b.kt",\r\n    "c[1]*.kt"\r\n  ]\r\n}\r\n': {"a/b.kt", "c[1]*.kt"},
        '\ufeff{"files": ["é.kt"]}': {"é.kt"}, '{"files": ["e\u0301.kt"]}': {"é.kt"},
    }
    must_reject = ['{"files": ["a.kt",]}', '{"files": [,"a.kt"]}', '{"files": ["a.kt" "b.kt"]}', '{"files": ["a.kt"]',
                   '{"files": ["a.kt"]}}', '{"x": 1, "files": ["a.kt"]}', '{"files": ["a.kt"], "x": 1}', '["a.kt"]',
                   '{"meta": {"files": ["a.kt"]}}', '{"files": ["a\\u0041.kt"]}', '{"files": ["a\x01.kt"]}',
                   '{"files": [1]}', '{"files":\u00a0["a.kt"]}', '{"files": "a.kt"}', '', '{"files": ["a.kt"]} x',
                   # 代碼審 r3:開頭有雜字(F31);檔尾是 Java 的 $ 會跳過、Python 的不會的行終止符(F22、F32);BOM 不在最前面
                   'x{"files": ["a.kt"]}', '{"files": ["a.kt"]}\u0085', '{"files": ["a.kt"]}\u2028', '{"files": ["a.kt"]}\u2029',
                   ' \ufeff{"files": []}']
    bad_read = {t: read(t) for t in must_read if read and read(t) != must_read[t]}
    bad_rej = [t for t in must_reject if read and read(t) is not None]
    check("S8:產生器寫得出的形狀(空陣列、CRLF、BOM、方括號星號、NFD)Kotlin 都讀得進去、讀出 NFC", read is not None and not bad_read, str(bad_read)[:300])
    check("S8:尾逗號、少逗號、少括號、多欄位、巢狀、跳脫、控制字元、非字串、不換行空白、尾巴多字 Kotlin 都不認", read is not None and not bad_rej, str(bad_rej)[:300])

    def json_files(t):
        try:
            d = _j.loads(t.removeprefix("\ufeff"))
        except ValueError:
            return None
        fs = d.get("files") if isinstance(d, dict) else None
        return {unicodedata.normalize("NFC", x) for x in fs} if isinstance(fs, list) and all(isinstance(x, str) for x in fs) else None
    looser = [t for t in list(must_read) + must_reject if read and read(t) is not None and read(t) != json_files(t)]
    check("S8:Kotlin 讀得進去的,標準 JSON 也讀得進去而且讀出同一份(只會比 lumos 嚴、不會比它寬)", read is not None and not looser, str(looser)[:300])
    # 代碼審 r3 F21:Java 對一般的重複群組逐次遞迴,清單兩千多條就堆疊溢位,Python 的 re 看不到;有 java 就用真的 Java 跑同一批
    big = "{\n  \"files\": [\n" + ",\n".join(f'    "feature/cart/src/main/java/com/ex/C{i}.kt"' for i in range(50000)) + "\n  ]\n}\n"
    inputs = list(must_read) + must_reject + [big]
    want_java = [must_read[t] for t in must_read] + [None] * len(must_reject) + [{f"feature/cart/src/main/java/com/ex/C{i}.kt" for i in range(50000)}]
    got_java = _arch_tpl_java_legacy_read(new, inputs)
    if got_java is None:
        print("  ⚠ S8:這台機器沒有能用的 java,「用真的 Java 跑讀清單正規式」那幾條這次沒驗到(CI 的 ubuntu 有 java)")
    else:
        bad_java = [(inputs[i][:40], (got_java[i] if not isinstance(got_java[i], set) else len(got_java[i])) if i < len(got_java) else "沒有結果")
                    for i in range(len(inputs)) if i >= len(got_java) or got_java[i] != want_java[i]]
        check("S8:真的 Java 跑同一批輸入,判法跟上面一樣;5 萬條的清單讀得進去、不堆疊溢位", len(got_java) == len(inputs) and not bad_java,
              (str(got_java[:1]) if len(got_java) != len(inputs) else str(bad_java))[:300])
    # F2:範圍路徑裡的 $ 在 Kotlin 字串會被當樣板
    d2, _g2, w2, c2 = _role_git_repo()
    w2("feature/$gen/src/main/X.kt", "x\n")
    c2("init")
    t2 = _arch_tpl_call(m, d2, _ARCH_TPL_DEFAULT, scopes=("feature/$gen",), section="test")[1]
    check("S8:範圍路徑的 $ 在 Kotlin 字串裡跳脫成 \\$", 'listOf("feature/\\$gen")' in t2, t2[:0] + str([ln for ln in t2.split("\n") if "scopeDirs =" in ln]))
    # 2026-10-30 在 macrobench-lab 實測:Konsist 的 assertArchitecture 只要有一層在範圍內一支檔都沒有就直接失敗,new-only 剛採用時整支紅
    check("S8:分層不用 assertArchitecture(空的層會讓它直接失敗)", all(".assertArchitecture" not in t and "KoArchitectureCreator" not in t for t in (new, old)), "")


def t_arch_template_android_rejects_bad_input():
    """產生器的其他拒絕(計劃〈做法〉1、2;條款外的補充):六個開關少一個、--root 不是 Kotlin 套件名、開關資料檔本身寫壞
    (看不懂的塊頭、條件裡的開關或選項打錯字、同一組開關收進兩支同名測試、資料檔有產生器不認得的佔位字)一律 rc 2 不印產出;
    專案自己放的資料檔優先於工具安裝的那份(同既有範本讀法)。
    翻紅:拿掉條件的開關名檢查 → 打錯字那塊被靜默略過、rc 0;拿掉佔位字檢查 → {{OOPS}} 原樣漏進產出、rc 0。"""
    m = _load_lumos_inproc()
    d, _g, w, _c = _arch_tpl_repo()
    for k in _ARCH_TPL_DEFAULT:
        sw = {x: v for x, v in _ARCH_TPL_DEFAULT.items() if x != k}
        sw[k] = None
        rc, out, err = _arch_tpl_call(m, d, sw, section="node")
        check(f"少給 {k} → 拒絕並點名", rc == 2 and not out and "--" + k.replace("_", "-") in err, err[-200:])
    for root in ("", "com..ex", "1com.ex", "com.ex-app", "com.ex;x", "com.ex\nimport"):
        rc, out, err = _arch_tpl_call(m, d, _ARCH_TPL_DEFAULT, section="test", root=root)
        check(f"--root {root!r} 拒絕", rc == 2 and not out and "--root" in err, err[-200:])
    rc, out, err = _arch_tpl_call(m, d, _ARCH_TPL_DEFAULT, section="targets", node="Notes/X")
    check("--node 不是 Systems/<名> → 產出的宣告讀不進去、拒絕", rc == 2 and not out and "讀不進去" in err, err[-200:])
    # [Projects/CSharp架構守衛_計劃 S32] 產生器改成「沒給 --node 用那個棧的預設」之後,空字串不能被當成沒給(主線是擋下;腳本變數沒設好時會傳進空字串)
    rc, out, err = _arch_tpl_call(m, d, _ARCH_TPL_DEFAULT, section="targets", node="")
    check("S32:--node 給空字串 → 照舊擋下,不靜默換成預設節點", rc == 2 and not out and "讀不進去" in err, f"rc={rc} {out[:80]} {err[-200:]}")
    r = subprocess.run([sys.executable, GRAPHCTL, "arch-template", "android", "--root", "com.ex.app", "--scope", _ARCH_TPL_SCOPE, "--node", "", "--print", "targets"]
                       + [x for k, v in _ARCH_TPL_DEFAULT.items() for x in ("--" + k.replace("_", "-"), v)], capture_output=True, text=True, cwd=str(d), check=False)
    check("S32:指令列 --node '' 也擋", r.returncode == 2 and not r.stdout and "讀不進去" in r.stderr, f"rc={r.returncode} {r.stderr[-200:]}")
    rc, out, err = _arch_tpl_call(m, d, _ARCH_TPL_DEFAULT, section="targets", node="none")
    check("S32:--node none → 擋下(宣告裡 none 是「不套目標架構」,不是節點名)", rc == 2 and not out and "不套目標架構" in err, f"rc={rc} {out[:80]} {err[-200:]}")
    rc, out, err = _arch_tpl_call(m, d, _ARCH_TPL_DEFAULT, section="targets", node="Systems/none")
    check("S32:★對照★ 節點名剛好叫 Systems/none 照收", rc == 0 and '"node": "Systems/none"' in out, f"rc={rc} {err[-200:]}")
    rc, out, err = _arch_tpl_call(m, d, _ARCH_TPL_DEFAULT, scopes=("app",), section="targets")
    check("S30:★對照★ android 一段的範圍,擋下的字樣不變", rc == 2 and err == "擋下:--scope 'app' 少於兩段(一段的範圍太寬,寫到模組或套件那層)\n", err)
    rc, out, err = _arch_tpl_call(m, d, _ARCH_TPL_DEFAULT, scopes=(_ARCH_TPL_SCOPE, _ARCH_TPL_SCOPE + "/"), section="targets")
    check("同一個 --scope 給兩次(含結尾斜線寫法)→ 拒絕", rc == 2 and not out and "兩次" in err, err[-200:])
    head = "=== node *\n---\ntype: system\nsummary: |-\n=== rule *\nRULE:x {{FIELDS}}\n=== node *\n---\n# {{NODE_TITLE}}\n=== code *\nclass T {\n"
    tail = "=== code *\n}\n"
    ok_test = "=== test *\n    @Test\n    fun a() {}\n"
    cases = (
        ("自己的資料檔優先", head + ok_test + tail, 0, ""),
        ("看不懂的塊頭", head + "=== tests *\n" + tail, 2, "看不懂的塊頭"),
        ("條件的開關打錯字", head + "=== test dddd=full\n    @Test\n    fun b() {}\n" + tail, 2, "條件寫錯"),
        ("條件的選項打錯字", head + "=== test ddd=ful\n    @Test\n    fun b() {}\n" + tail, 2, "條件寫錯"),
        ("同一組收進兩支同名測試", head + ok_test + "=== test ddd=full\n    @Test\n    fun a() {}\n" + tail, 2, "同名"),
        ("一塊測試沒有 @Test 函式", head + ok_test + "=== test *\n    fun helper() {}\n" + tail, 2, "剛好一支"),
        ("不認得的佔位字", head + "=== test *\n    // {{OOPS}}\n    @Test\n    fun a() {}\n" + tail, 2, "OOPS"),
    )
    for label, text, want_rc, want_err in cases:
        w("scripts/templates/android-arch-target.md", text)
        rc, out, err = _arch_tpl_call(m, d, _ARCH_TPL_DEFAULT, section="test")
        if want_rc == 0:
            check(f"資料檔:{label}(產出照專案那份)", rc == 0 and "fun a()" in out and "Konsist" not in out, (out + err)[-200:])
        else:
            check(f"資料檔:{label} → 拒絕", rc == 2 and not out and want_err in err, err[-200:])
