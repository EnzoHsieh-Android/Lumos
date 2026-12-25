# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_087_lint_new:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── Android 的 detekt 推送前真的擋(Projects/Android的detekt推送前真的擋_計劃,2026-11-06)──────────
# 白話:detekt 的 --input 只收逗號分隔的一個值,多檔用空白串會拒跑;新增 {LINT_FILES_CSV} 讓它真的跑、真的擋。
# 判準來源是計劃的驗收條款 S1 到 S8 與 detekt 1.23.8 實測(--input a.kt b.kt 拒跑、--input a.kt,b.kt 有結果),
# 不是照實作抄。


def _lng_fake_detekt(helper_dir):
    """假 detekt:照 detekt 1.23.8 指令列的形狀收參數——`--input` 只收一個值、用逗號或分號分隔多檔,
    多出來的位置參數或檔不存在就拒跑、不產結果(跟真的一樣,2026-11-04 實測);`--files` 之後的全部當檔
    (給「舊佔位符不分批」的對照用)。每支檔每遇到 `GlobalScope.` 報一條 GlobalCoroutineUsage,SARIF 照真
    detekt 的形狀(絕對 file:// 路徑、ruleId 帶規則集,2026-11-06 本機 detekt 1.23.8 輸出抄來)。
    每跑一次在記錄檔加一行(參數與執行目錄),測試拿來數跑了幾次、看收到什麼。回 (執行檔路徑, 記錄檔路徑)。"""
    import json as _j
    import os as _os
    import sys as _s
    d = Path(helper_dir) / "bin"
    d.mkdir(parents=True, exist_ok=True)
    log = Path(helper_dir) / "calls.jsonl"
    script = d / "detekt"
    script.write_text(
        f"#!{_s.executable}\n"
        "import sys, os, json, re\n"
        f"LOG = {_j.dumps(str(log))}\n"
        "argv = sys.argv[1:]\n"
        "with open(LOG, 'a', encoding='utf-8') as fh:\n"
        "    fh.write(json.dumps({'argv': argv, 'cwd': os.getcwd()}) + '\\n')\n"
        "out, inputs, extra, i = None, None, [], 0\n"
        "while i < len(argv):\n"
        "    a = argv[i]\n"
        "    if a == '--report' and i + 1 < len(argv):\n"
        "        out = argv[i + 1].split(':', 1)[1]; i += 2\n"
        "    elif a in ('--input', '-i') and i + 1 < len(argv):\n"
        "        inputs = [p for p in re.split('[,;]', argv[i + 1]) if p]; i += 2\n"
        "    elif a in ('--config', '-c') and i + 1 < len(argv):\n"
        "        i += 2\n"
        "    elif a == '--build-upon-default-config':\n"
        "        i += 1\n"
        "    elif a == '--files':\n"
        "        inputs = argv[i + 1:]; break\n"
        "    else:\n"
        "        extra.append(a); i += 1\n"
        "if extra or not inputs or out is None:\n"
        "    sys.exit(1)\n"
        "res = []\n"
        "for p in inputs:\n"
        "    fp = os.path.abspath(p)\n"
        "    if not os.path.isfile(fp):\n"
        "        sys.exit(1)\n"
        "    for n, ln in enumerate(open(fp, encoding='utf-8').read().splitlines(), 1):\n"
        "        if 'GlobalScope.' in ln:\n"
        "            res.append({'ruleId': 'detekt.coroutines.GlobalCoroutineUsage', 'level': 'warning',\n"
        "                        'message': {'text': 'This use of GlobalScope should be replaced by `CoroutineScope` or `coroutineScope`.'},\n"
        "                        'locations': [{'physicalLocation': {'artifactLocation': {'uri': 'file://' + fp},\n"
        "                                       'region': {'startLine': n, 'endLine': n, 'startColumn': 5, 'endColumn': 30}}}]})\n"
        "json.dump({'version': '2.1.0', 'runs': [{'tool': {'driver': {'name': 'detekt', 'version': '1.23.8'}},\n"
        "           'results': res}]}, open(out, 'w'))\n"
        "sys.exit(2 if res else 0)\n", encoding="utf-8")
    _os.chmod(script, 0o755)
    return str(script), log


def _lng_fake_detekt_calls(log):
    """假 detekt 的呼叫紀錄 → [{argv, cwd}…];沒跑過回空清單。"""
    import json as _j
    if not Path(log).is_file():
        return []
    return [_j.loads(ln) for ln in Path(log).read_text(encoding="utf-8").splitlines() if ln.strip()]


def _lng_inputs(call):
    """一次呼叫的 --input 值切成檔清單(逗號、分號都切,跟 detekt 一樣)。"""
    import re as _re
    a = call["argv"]
    return [p for p in _re.split("[,;]", a[a.index("--input") + 1]) if p] if "--input" in a else []


def t_lint_files_csv_substitution():
    """[S1] 唯一替換函式多認 {LINT_FILES_CSV}:多檔用逗號串成一個字串、整串交給 shlex.quote;給了命令執行目錄時
    絕對路徑改成相對;兩個佔位符同時在時各照各的串法、一次掃完(換進去的路徑含佔位符字樣也不再被換);
    檔清單空時原樣;只給兩個參數的既有呼叫行為不變。"""
    import shlex as _shlex
    m = _lng_module()
    f = m._lint_cmd_with_files
    check("S1 兩支檔用逗號串成一個參數",
          f("detekt --input {LINT_FILES_CSV}", ["a/X.kt", "b/Y.kt"]) == "detekt --input a/X.kt,b/Y.kt",
          f("detekt --input {LINT_FILES_CSV}", ["a/X.kt", "b/Y.kt"]))
    got = f("detekt --input {LINT_FILES_CSV}", ["a b/X.kt", "c.kt"])
    check("S1 整串交給 shlex.quote(含空白時整串一個引號,不是各自引號)",
          got == "detekt --input " + _shlex.quote("a b/X.kt,c.kt") and _shlex.split(got)[-1] == "a b/X.kt,c.kt", got)
    got = f("detekt --input {LINT_FILES_CSV}", ["/r/p/a/X.kt", "/r/p/b/Y.kt"], "/r/p")
    check("S1 給了命令執行目錄:那個目錄底下的絕對路徑換成相對路徑", got == "detekt --input a/X.kt,b/Y.kt", got)
    got = f("detekt --input {LINT_FILES_CSV}", ["a/X.kt", "/r/p/b/Y.kt"], "/r/p")
    check("S1 本來就是相對路徑的照原樣", got == "detekt --input a/X.kt,b/Y.kt", got)
    got = f("detekt --input {LINT_FILES_CSV}", ["/r/p/a/X.kt"])
    check("S1 沒給命令執行目錄:絕對路徑照原樣", got == "detekt --input /r/p/a/X.kt", got)
    got = f("x {LINT_FILES} y {LINT_FILES_CSV}", ["a.kt", "b c.kt"])
    check("S1 兩個佔位符同時在:各照各的串法",
          got == "x a.kt 'b c.kt' y " + _shlex.quote("a.kt,b c.kt"), got)
    # 換進去的路徑含另一個佔位符的字樣:不管先換哪個,連續兩次字串替換都會重掃到第一次換進去的文字
    nasty = "p{LINT_FILES}{LINT_FILES_CSV}q.kt"
    got = f("A {LINT_FILES} B {LINT_FILES_CSV}", [nasty])
    check("S1 換進去的路徑含佔位符字樣也不再被換(一次掃完)",
          got == "A " + _shlex.quote(nasty) + " B " + _shlex.quote(nasty), got)
    got = f("B {LINT_FILES_CSV} A {LINT_FILES}", [nasty])
    check("S1 佔位符順序反過來也一樣不重掃",
          got == "B " + _shlex.quote(nasty) + " A " + _shlex.quote(nasty), got)
    check("S1 檔清單空時原樣回傳", f("detekt --input {LINT_FILES_CSV}", []) == "detekt --input {LINT_FILES_CSV}")
    check("S1 只給兩個參數的既有呼叫:{LINT_FILES} 照舊各自跳脫、空白相接",
          f("lint {LINT_FILES}", ["a b.py", "c.py"]) == "lint 'a b.py' c.py", f("lint {LINT_FILES}", ["a b.py", "c.py"]))
    check("S1 既有呼叫:給了命令執行目錄也不影響 {LINT_FILES}(舊佔位符行為不變)",
          f("lint {LINT_FILES}", ["/r/p/a.py"], "/r/p") == "lint /r/p/a.py", f("lint {LINT_FILES}", ["/r/p/a.py"], "/r/p"))
    check("S1 沒有佔位符的命令原樣回傳", f("lint --all", ["a.kt"]) == "lint --all")
    print("  ✓ t_lint_files_csv_substitution")


# ── 改動檔的路徑長得像佔位符(2026-12-23 [[Projects/小缺口第一批_計劃]] 範圍 1)──────────────────────
_LNG_ODD_NAMES = ("x{LINT_FILES}", "y{LINT_FILES_CSV}", "z{LINT_SARIF_OUT}", "w{LINT_SARIF_DIR}")


def _lng_arg_recorder():
    """假檢查工具:把收到的檔案參數一行一個附加進紀錄檔、交一份空的 SARIF → (命令前段, 讀紀錄的函式)。"""
    helper = Path(tempfile.mkdtemp(prefix="gctl-lngargs-"))
    log = helper / "args.txt"
    (helper / "rec.py").write_text(
        "import json, sys\n"
        f"open({str(log)!r}, 'a', encoding='utf-8').write(''.join(a + '\\n' for a in sys.argv[2:]))\n"
        "json.dump({'version': '2.1.0', 'runs': [{'tool': {'driver': {'name': 'Rec'}}, 'results': []}]}, open(sys.argv[1], 'w'))\n",
        encoding="utf-8")

    def take():
        got = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
        log.unlink(missing_ok=True)
        return got
    return f"{sys.executable} {helper / 'rec.py'} {{LINT_SARIF_OUT}}", take


def t_lint_run_path_looks_like_placeholder():
    """[小缺口第一批 S1] 改動檔的路徑含任何一種佔位符字樣 → 檢查命令照常跑、路徑原樣交給工具;四個呼叫端都一樣。
    判準來源:Issues/detekt逗號佔位符代碼審放行的小問題〈什麼條件算修好〉第 1 條(不對換好檔名的成品判佔位符)。
    翻紅釘:執行入口改回對成品命令判、檔名改成先換、任一個呼叫端改回先換好檔名再交,各自會紅。"""
    import contextlib
    import io
    import json as _j
    m = _lng_module()
    head, take = _lng_arg_recorder()
    root, git = _lng_repo("gctl-lngodd-")
    for tok in ("{LINT_FILES}", "{LINT_FILES_CSV}"):
        cmd = f"{head} {tok}"
        for name in _LNG_ODD_NAMES:
            claims, ok = m._lint_run_and_parse(cmd, root, files=[f"src/{name}.kt"])
            got = take()
            check(f"S1 執行入口 {tok}、檔名 {name}.kt → 有跑、參數等於原檔名", ok is True and got == [f"src/{name}.kt"], f"{ok} {got}")
    both = f"{head} {{LINT_FILES}} {{LINT_FILES_CSV}}"
    names = [f"{n} a'b.kt" for n in _LNG_ODD_NAMES]
    _c, ok = m._lint_run_and_parse(both, root, files=names)
    got = take()
    check("S1 兩種佔位符同時有、檔名含空白與引號 → 都原樣", ok is True and got == [*names, ",".join(names)], f"{ok} {got}")

    cmd = f"{head} {{LINT_FILES}}"
    _lng_declare(root, [cmd], ext="kt")
    (root / "src").mkdir()
    (root / "src" / "keep.txt").write_text("x\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-m", "base")
    base = git("rev-parse", "HEAD").stdout.strip()
    for name in _LNG_ODD_NAMES:
        (root / "src" / f"{name}.kt").write_text("fun a() = 1\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-m", "head")
    want = sorted(f"{n}.kt" for n in _LNG_ODD_NAMES)

    def tails(rows):
        return sorted(Path(x).name for x in rows)
    v = m._lint_new_verdict(root, f"{base}..HEAD")
    got = take()
    check("S1 新增告警閘:命令有跑、四支檔都交到工具", v["ran"] == [cmd] and tails(got) == want, f"ran={v['ran']} got={got} {v.get('reason')}")
    d = m._pitfall_diff_collect(f"{base}..HEAD", root) or {}
    got = take()
    check("S1 風險分級:命令有跑、四支檔都交到工具", cmd in d.get("lint_ran", []) and tails(got) == want, f"{d.get('lint_ran')} got={got}")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = m.cmd_lint_check(repo=str(root), smoke=True)
    got = take()
    check("S1 冒煙:取到的檔原樣交給工具、不報壞掉",
          rc == 0 and "冒煙失敗" not in buf.getvalue() and len(got) == 3 and set(tails(got)) <= set(want), f"rc={rc} got={got}\n{buf.getvalue()[-400:]}")

    rr = _lng_rule_repo(fire=True)
    rules = rr / ".lumos" / "rules"
    idx = rules / "index.json"
    data = _j.loads(idx.read_text(encoding="utf-8"))
    for name in _LNG_ODD_NAMES:
        (rules / "samples" / f"{name}.txt").write_text("BAD\n", encoding="utf-8")
        data["rules"] = {"no-bad": f"samples/{name}.txt"}
        idx.write_text(_j.dumps(data), encoding="utf-8")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = m.cmd_rule_check(repo=str(rr))
        check(f"S1 規則索引:樣本檔名 {name}.txt → 規則跑得動、抓得到", rc == 0 and "每條都有樣本" in buf.getvalue(), f"rc={rc} {buf.getvalue()[-300:]}")


def t_lint_run_declared_placeholder_without_files():
    """[小缺口第一批 S2] 宣告的命令有檔案佔位符而沒有檔可換 → 不執行、回沒跑;沒有佔位符的命令不給檔照跑;整專案命令照舊不跑。
    判準來源:佔位符沒換掉就不跑是既有規則(Systems/lint-declaration-health)。"""
    m = _lng_module()
    head, take = _lng_arg_recorder()
    root, _git = _lng_repo("gctl-lngnof-")
    for tok in ("{LINT_FILES}", "{LINT_FILES_CSV}"):
        for label, kw in (("沒給檔清單", {}), ("給空清單", {"files": []})):
            claims, ok = m._lint_run_and_parse(f"{head} ran {tok}", root, **kw)
            got = take()
            check(f"S2 {tok} {label} → 回沒跑、工具沒被叫起來", ok is False and claims == [] and got == [], f"{ok} {claims} {got}")
    _c, ok = m._lint_run_and_parse(f"{head} ran", root)
    check("S2 對照:沒有檔案佔位符的命令不給檔照跑", ok is True and take() == ["ran"], str(ok))
    _c, ok = m._lint_run_and_parse(f"{head} {{LINT_SARIF_DIR}} {{LINT_FILES}}", root, files=["a.kt"])
    got = take()
    check("S2 對照:整專案命令給了檔也不在這裡跑", ok is False and got == [], f"{ok} {got}")
    # 工作樹模式的參數清單是空的 = 沒有東西可執行:不開程序(空清單交給開程序會丟例外)
    _c, ok = m._lint_run_and_parse(f"{head} {{LINT_FILES}}", root, files=["a.kt"], argv=[])
    got = take()
    check("S2 參數清單是空的 → 回沒跑、工具沒被叫起來", ok is False and got == [], f"{ok} {got}")


def t_lint_files_csv_recognized_everywhere():
    """[S2] 命令只含 {LINT_FILES_CSV} 時,新增告警閘、執行入口、冒煙、風險分級、規則索引、說實話判定都把它當成有檔案佔位符;
    執行入口收到沒換掉的 {LINT_FILES_CSV} 時不執行、回沒跑。"""
    import contextlib
    import io
    import json as _j
    m = _lng_module()
    csv_only = "detekt --input {LINT_FILES_CSV} --report sarif:{LINT_SARIF_OUT}"
    check("S2 共用判斷:只有逗號佔位符也算接得住", m._lint_gate_covers(csv_only) is True)
    check("★對照★ 沒有任何佔位符的不算", m._lint_gate_covers("detekt --input src --report sarif:{LINT_SARIF_OUT}") is False)
    # 執行入口:佔位符沒換掉就不跑(跑了會在專案裡留下記號檔)
    root, git = _lng_repo("gctl-lncsvrec-")
    marker = root / "ran-marker"
    claims, ok = m._lint_run_and_parse(f"touch {marker} && echo {{LINT_FILES_CSV}} > {{LINT_SARIF_OUT}}", root)
    check("S2 執行入口:沒換掉的 {LINT_FILES_CSV} 回沒跑", ok is False and claims == [], str(claims))
    check("S2 執行入口:而且真的沒執行", not marker.exists(), "記號檔被建出來了")
    # 新增告警閘:真的跑,不是降級成只報不擋
    helper = Path(tempfile.mkdtemp(prefix="gctl-lncsvrec-h-"))
    det, _log = _lng_fake_detekt(helper)
    cmd = f"{det} --input {{LINT_FILES_CSV}} --report sarif:{{LINT_SARIF_OUT}}"
    _lng_declare(root, [cmd], ext="kt")
    (root / "src").mkdir()
    (root / "src" / "A.kt").write_text("fun a() = 1\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-m", "base")
    base = git("rev-parse", "HEAD").stdout.strip()
    (root / "src" / "A.kt").write_text("fun a() = 1\nfun b() { GlobalScope.launch { } }\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-m", "head")
    v = m._lint_new_verdict(root, f"{base}..HEAD")
    check("S2 新增告警閘:逗號佔位符的命令有跑、不是只報不擋", v["ran"] == [cmd] and v["report_only"] == [],
          f"ran={v['ran']} report_only={v['report_only']}")
    check("S2 新增告警閘:擋下新增的那一條", v["blocked"] is True and len(v["new"]) == 1, str(v.get("reason")))
    # 冒煙:換成專案裡真的檔
    picked = m._lintcheck_smoke_files(cmd, "kt", root)
    check("S2 冒煙:逗號佔位符也取得到專案裡真的檔", picked == ["src/A.kt"], str(picked))
    # 風險分級:跑了,而且標成推送閘接得住
    d = m._pitfall_diff_collect(f"{base}..HEAD", root)
    check("S2 風險分級:逗號佔位符的命令有跑", cmd in (d or {}).get("lint_ran", []), str((d or {}).get("lint_ran")))
    # 規則索引:形狀檢查認得、實跑換成真的樣本
    rr = _lng_rule_repo(fire=True)
    idx = rr / ".lumos" / "rules" / "index.json"
    data = _j.loads(idx.read_text(encoding="utf-8"))
    data["cmd"] = data["cmd"].replace("{LINT_FILES}", "{LINT_FILES_CSV}")
    idx.write_text(_j.dumps(data), encoding="utf-8")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = m.cmd_rule_check(repo=str(rr))
    check("S2 規則索引:逗號佔位符的 cmd 不報形狀問題、樣本真的被抓到", rc == 0 and "每條都有樣本" in buf.getvalue(),
          f"rc={rc} {buf.getvalue()[:200]}")
    # 說實話判定:推送時接得住,不印 P1
    check("S2 說實話判定:帶逗號佔位符不印 P1",
          "P1" not in m._lint_detekt_codes("detekt --input {LINT_FILES_CSV} -cp a --jdk-home j --report sarif:{LINT_SARIF_OUT}"),
          str(m._lint_detekt_codes("detekt --input {LINT_FILES_CSV} -cp a --jdk-home j --report sarif:{LINT_SARIF_OUT}")))
    print("  ✓ t_lint_files_csv_recognized_everywhere")


# ── 少了開頭斜線的檔案位置(2026-12-18 [[Projects/閘認回少了開頭斜線的檔案位置_計劃]])──────────────────────
# 白話:SwiftLint 0.65.1 在整專案模式下工作目錄的真實路徑落在 /private 底下、或逐檔模式下收到的檔名經過捷徑時,把位置寫成「絕對路徑拿掉開頭斜線」的一串(macOS 上還可能先拿掉 /private)。
# 閘把它當成相對路徑,兩版的暫存資料夾名字不同,所以舊告警全被當成新增。
def _lsl_dirs():
    """造一個真實路徑的資料夾與一條指向它的捷徑 → (真實路徑, 捷徑路徑),兩個都是字串、結尾沒有斜線。"""
    import os as _os
    base = _os.path.realpath(tempfile.mkdtemp(prefix="gctl-lsl-"))
    real = _os.path.join(base, "real", "proj")
    _os.makedirs(real)
    link = _os.path.join(base, "link")
    _os.symlink(real, link)
    return real, link


def _lsl_std(path):
    """照 macOS 的路徑標準化:開頭的 /private 拿掉後仍然存在就拿掉(Apple 文件 standardizingPath 的規則)。"""
    import os as _os
    return path[len("/private"):] if path.startswith("/private/") and _os.path.exists(path[len("/private"):]) else path


def t_lint_rel_to_root_slashless_abs():
    """[S1] 報告裡的位置是「這棵樹的絕對路徑拿掉開頭斜線」時,還原成相對這棵樹的路徑。樹的絕對路徑有三種寫法都要認:
    呼叫端給的字面寫法、真實路徑、真實路徑照 macOS 標準化(拿掉開頭的 /private)之後的寫法。位置是 URI 時先解百分號跳脫。
    預期值來自計劃〈預期值表〉S1(2026-12-18 真的 SwiftLint 在三種情況寫出的位置)。"""
    import urllib.parse as _up
    m = _lng_module()
    f = m._lint_rel_to_root
    real, link = _lsl_dirs()
    std = _lsl_std(real)
    got = f(real.lstrip("/") + "/a/b.py", real)
    check("S1 真實路徑拿掉開頭斜線 → 相對路徑", got == "a/b.py", got)
    got = f(link.lstrip("/") + "/a/b.py", link)
    check("S1 樹是經過捷徑的字面寫法、位置也是那個寫法拿掉斜線 → 相對路徑", got == "a/b.py", got)
    got = f(real.lstrip("/") + "/a/b.py", link)
    check("S1 樹給的是捷徑寫法、位置是真實路徑拿掉斜線 → 相對路徑", got == "a/b.py", got)
    if std != real:
        got = f(std.lstrip("/") + "/a/b.py", real)
        check("S1 位置是標準化(拿掉 /private)後再拿掉斜線 → 相對路徑", got == "a/b.py", got)
        got = f(std.lstrip("/") + "/a/b.py", std)
        check("S1 樹給的就是標準化的寫法 → 相對路徑", got == "a/b.py", got)
    else:
        check("S1 這台機器的暫存位置不在 /private 底下,標準化那兩格不適用(在 macOS 上會跑)", sys.platform != "darwin", real)
    got = f(_up.quote(real.lstrip("/") + "/Sources/My App/S 中.swift"), real)
    check("S1 位置是 URI(空白與中文用百分號跳脫)→ 解開後的相對路徑", got == "Sources/My App/S 中.swift", got)
    got = f(real.lstrip("/") + "/a/b.py", real + "/")
    check("S1 樹的路徑結尾多一個斜線也一樣", got == "a/b.py", got)
    got = f(real.lstrip("/") + "/a/b.py", real, uri=False)
    check("S1 涵蓋清單那種一般路徑(不解跳脫)也一樣還原", got == "a/b.py", got)
    # 固定樣本(預期不靠測試輔助算):macOS 的 /tmp 是指向 /private/tmp 的捷徑,樹在 /private/tmp 底下時工具寫 tmp 開頭
    import os as _os
    import shutil as _sh
    if _os.path.realpath("/tmp") == "/private/tmp":
        d = tempfile.mkdtemp(prefix="gctl-lslfix-", dir="/private/tmp")
        try:
            name = _os.path.basename(d)
            got = f("tmp/" + name + "/a/b.py", "/private/tmp/" + name)
            check("S1 固定樣本:樹是 /private/tmp/<名>、位置是 tmp/<名>/a/b.py → a/b.py", got == "a/b.py", got)
            got = f("private/tmp/" + name + "/a/b.py", "/tmp/" + name)
            check("S1 固定樣本:樹是 /tmp/<名>、位置是 private/tmp/<名>/a/b.py → a/b.py", got == "a/b.py", got)
        finally:
            _sh.rmtree(d, ignore_errors=True)
    # 樹給相對路徑:真實路徑跟著工作目錄走,換了工作目錄不能拿到上一次記住的結果
    base2 = _os.path.dirname(_os.path.dirname(real))
    for sub_ in ("cwd-a", "cwd-b"):
        _os.makedirs(_os.path.join(base2, sub_, "proj"))
    keep = _os.getcwd()
    try:
        outs = []
        for sub_ in ("cwd-a", "cwd-b"):
            _os.chdir(_os.path.join(base2, sub_))
            outs.append(f(_os.path.join(base2, sub_, "proj").lstrip("/") + "/x.py", "proj"))
    finally:
        _os.chdir(keep)
    check("S1 樹給相對路徑、中途換工作目錄:兩次都照當時的工作目錄還原", outs == ["x.py", "x.py"], str(outs))
    try:
        got = f(real.lstrip("/") + "/a/b.py", Path(real))
    except Exception as e:
        got = f"丟例外 {type(e).__name__}: {e}"
    check("S1 樹給的是路徑物件也一樣(既有的絕對路徑那條路兩種都收)", got == "a/b.py", got)


def t_lint_rel_to_root_keeps_real_relative():
    """[S2] 真的相對路徑照原樣:一般相對路徑;開頭只是「長得像」樹的路徑、但沒有落在資料夾邊界上的;開頭是別棵樹的路徑的;
    以及樹裡真的有一支檔的相對路徑剛好長成那一串的(那是真的相對路徑,不能被改掉;真實路徑與標準化兩種寫法各驗一格)。
    樹給的是相對路徑時不拿它的字面寫法去對;樹是根目錄時不對上任何位置。絕對路徑的既有行為不變。"""
    import os as _os
    m = _lng_module()
    f = m._lint_rel_to_root
    real, link = _lsl_dirs()
    check("S2 一般相對路徑照原樣", f("src/a.py", real) == "src/a.py", f("src/a.py", real))
    check("S2 巢在子資料夾的相對路徑照原樣", f("Sources/My%20App/S.swift", real) == "Sources/My App/S.swift", "")
    near = real.lstrip("/") + "x/a.py"
    check("S2 開頭長得像樹的路徑、但不在資料夾邊界(proj 對 projx):照原樣", f(near, real) == near, f(near, real))
    other = _os.path.dirname(real).lstrip("/") + "/other/a.py"
    check("S2 開頭是別棵樹的路徑:照原樣", f(other, real) == other, f(other, real))
    only = real.lstrip("/")
    check("S2 位置剛好等於樹的路徑本身(後面沒有檔名):照原樣", f(only, real) == only, f(only, real))
    check("S2 位置是樹的路徑本身結尾多一個斜線、後面沒有檔名:照原樣", f(only + "/", real) == only + "/", f(only + "/", real))
    inner = real.lstrip("/") + "/a/b.py"
    _os.makedirs(_os.path.dirname(_os.path.join(real, inner)))
    open(_os.path.join(real, inner), "w").close()
    check("S2 樹裡真的有一支檔的相對路徑就是那一串:照原樣(真的相對路徑優先)", f(inner, real) == inner, f(inner, real))
    std = _lsl_std(real)
    if std != real:
        inner2 = std.lstrip("/") + "/a/c.py"
        _os.makedirs(_os.path.dirname(_os.path.join(real, inner2)))
        open(_os.path.join(real, inner2), "w").close()
        check("S2 樹裡真的有一支檔的相對路徑是「標準化寫法拿掉斜線」那一串:照原樣", f(inner2, real) == inner2, f(inner2, real))
    reltree = _os.path.relpath(real)
    if reltree.startswith(".."):
        loc = reltree + "/a/b.py"
        check("S2 樹給的是相對路徑、位置是開頭跟它一樣的真的相對路徑:照原樣(字面寫法只在樹是絕對路徑時才算)",
              f(loc, reltree) == loc, f(loc, reltree))
    else:
        check("S2 工作目錄剛好在樹的上層,相對的樹那一格不適用(測試的工作目錄在 repo 裡、樹在暫存位置,正常不會走到)", False, reltree)
    check("S2 樹是根目錄:一般相對路徑照原樣", f("a/b.py", "/") == "a/b.py", f("a/b.py", "/"))
    dang = real.lstrip("/") + "/a/dangling.py"
    _os.symlink("沒有這個目標", _os.path.join(real, dang))
    check("S2 樹裡那一串是一條斷掉的捷徑:也算樹裡有東西,照原樣", f(dang, real) == dang, f(dang, real))
    # 拿掉 /private 的寫法只在拿掉之後的路徑還存在時才認(Apple 的規則):換一棵新樹,把「存在」換成對那條路徑答不在
    real3, _l3 = _lsl_dirs()
    std3 = _lsl_std(real3)
    if std3 != real3:
        orig_exists = m.os.path.exists
        m.os.path.exists = lambda q, *a, **k: False if str(q) == std3 else orig_exists(q, *a, **k)
        try:
            loc3 = std3.lstrip("/") + "/a/b.py"
            got3 = f(loc3, real3)
        finally:
            m.os.path.exists = orig_exists
        check("S2 拿掉 /private 之後的路徑不存在:那種寫法不認,照原樣", got3 == loc3, got3)
        check("S2 前置:換掉的存在檢查已還原", m.os.path.exists is orig_exists, "")
    check("S2 絕對路徑照舊對樹算相對", f(real + "/a/b.py", real) == "a/b.py", f(real + "/a/b.py", real))
    check("S2 絕對路徑、樹是捷徑寫法:照舊靠真實路徑算回來", f(real + "/a/b.py", link) == "a/b.py", f(real + "/a/b.py", link))


def t_lint_rel_to_root_no_fs_per_result():
    """[S5] 一般的相對路徑不為每一條結果碰檔案系統:認「少了斜線的絕對路徑」要用到的樹的各種寫法,每棵樹只算一次
    (整專案報告可以有十幾萬條結果,逐條取真實路徑要十秒級)。量法:把 os.path 會碰檔案系統的幾支換成計數版,
    對同一棵樹還原一千條一般相對路徑,計數不隨條數增加。"""
    import os as _os
    m = _lng_module()
    real, _link = _lsl_dirs()
    calls = {"n": 0}
    names = ("realpath", "exists", "lexists", "isfile", "isdir", "islink", "getsize", "samefile", "ismount")
    os_names = ("stat", "lstat", "access", "scandir", "listdir", "readlink")
    orig = {n: getattr(m.os.path, n) for n in names}
    os_orig = {n: getattr(m.os, n) for n in os_names}

    def wrap(fn):
        def inner(*a, **k):
            calls["n"] += 1
            return fn(*a, **k)
        return inner
    try:
        for n in names:
            setattr(m.os.path, n, wrap(orig[n]))
        for n in os_names:
            setattr(m.os, n, wrap(os_orig[n]))
        m._lint_rel_to_root("warm/up.py", real)
        calls["n"] = 0
        got = [m._lint_rel_to_root(f"src/d{i % 7}/f{i}.py", real) for i in range(1000)]
        n_plain = calls["n"]
    finally:
        for n in names:
            setattr(m.os.path, n, orig[n])
        for n in os_names:
            setattr(m.os, n, os_orig[n])
    check("S5 前置:換成計數版的函式都已還原",
          all(getattr(m.os.path, n) is orig[n] for n in names) and all(getattr(m.os, n) is os_orig[n] for n in os_names), "")
    check("S5 前置:一千條都照原樣回來", got[0] == "src/d0/f0.py" and got[999] == "src/d5/f999.py" and len(set(got)) == 1000, str(got[:2]))
    check("S5 一千條一般相對路徑:碰檔案系統的次數是 0(樹的寫法已在第一條算好)", n_plain == 0, str(n_plain))


def t_lint_new_slashless_locations_same_verdict():
    """[S3] 逐檔的新增告警判定:工具把位置寫成少了開頭斜線的絕對路徑時,判定與檔名跟工具寫對時一樣。
    三個入口都驗(都走同一支判定):直接呼叫判定(專案根是沒解過捷徑的暫存路徑)、`lint-new --repo <捷徑>`、`code-loop check --repo <捷徑>`。
    預期值來自計劃〈預期值表〉S3(2026-12-18 真的 SwiftLint 在 /tmp 與 /private/tmp 的對照、審查席對代碼審入口的實跑)。"""
    import json as _j
    import subprocess as _sp
    m = _lng_module()
    helper = Path(tempfile.mkdtemp(prefix="gctl-lslv-h-")).resolve()
    cmd = _lng_fake_linter(helper, "sl.py", [["BAD", "R1", "no"]], uri_mode="slashless")
    # ① 沒有新增告警的提交(既有的一條兩版都在)
    root, sha, _git = _lnc_repo(helper, [cmd], {"app.py": "BAD = 1\na = 2\n"}, base={"app.py": "BAD = 1\na = 1\n"})
    rng = f"{sha}..HEAD"
    real = root.resolve()
    import os as _os
    link = helper / "link"
    _os.symlink(str(real), str(link))
    v_real = m._lint_new_verdict(real, rng)
    check("S3 前置:專案根給真實路徑是乾淨", v_real.get("status") == "clean", str(v_real)[:300])
    if str(root) != str(real):
        v = m._lint_new_verdict(root, rng)
        check("S3 直接呼叫判定、專案根是沒解過捷徑的暫存路徑:一樣乾淨", v.get("status") == "clean", str(v)[:400])
    v = m._lint_new_verdict(link, rng)
    check("S3 直接呼叫判定、專案根是捷徑:一樣乾淨", v.get("status") == "clean", str(v)[:400])
    r = _lnc_run(helper, "--diff", rng, "--repo", str(link))
    o = r.stdout + r.stderr
    check("S3 lint-new --repo <捷徑>:乾淨、輸出沒有快照資料夾的名字", r.returncode == 0 and "lintbase-" not in o, f"rc={r.returncode} {o[-500:]}")
    cl = _sp.run([sys.executable, GRAPHCTL, "code-loop", "check", "--diff", rng, "--json", "--repo", str(link)],
                 capture_output=True, text=True, timeout=180)
    cv = _j.loads(cl.stdout.strip().splitlines()[-1]) if cl.stdout.strip() else {}
    # 這個入口的 JSON 只在新增告警那一道擋下時才帶 lint_new 明細;乾淨時沒有這個鍵,所以驗「判定有跑出來、而且沒有這一道的擋下」
    kinds = [x.get("reason_kind") for x in cv.get("blocks") or []]
    check("S3 code-loop check --repo <捷徑>:新增告警那一道沒有擋",
          "tier" in cv and "lint_new" not in cv and "lint_new" not in kinds and cv.get("reason_kind") != "lint_new",
          f"{str(cv)[:400]} {cl.stderr[-300:]}")
    # ② 真的有新增:只擋那一條、檔名是專案相對路徑
    root2, sha2, _g2 = _lnc_repo(helper, [cmd], {"app.py": "BAD = 1\nBAD2 = 2\n"}, base={"app.py": "BAD = 1\n"})
    link2 = helper / "link2"
    _os.symlink(str(root2.resolve()), str(link2))
    v2 = m._lint_new_verdict(link2, f"{sha2}..HEAD")
    got = [(c["file"], c["line"]) for c in v2.get("new") or []]
    check("S3 真的新增一條:專案根是捷徑時恰擋那一條、檔名是專案相對路徑",
          v2.get("blocked") is True and got == [("app.py", 2)], f"{got} {str(v2)[:300]}")


def t_lint_project_slashless_locations_not_new():
    """[S4] 整專案檢查(在整棵取出的暫存樹裡跑):工具把位置寫成「暫存樹的絕對路徑照 macOS 標準化後再拿掉開頭斜線」時,
    既有的告警兩版對得上、不算新增;新增的那一條檔名是專案相對路徑。兩版的暫存樹名字不同,認不回來的話每一條舊告警都會被當成新增。
    預期值來自計劃〈預期值表〉S4(2026-12-18 真的 SwiftLint 在一個 431 支 Swift 檔的開源 App 上:認不回來時 77 條舊告警全算新增)。"""
    m = _lng_module()
    root, git = _lng_repo("gctl-lslp-")
    helper = Path(tempfile.mkdtemp(prefix="gctl-lslp-h-"))
    # 假工具自己寫一支:既有的整專案假工具(_CSG_FAKE)照控制檔吐固定結果、不看檔案內容,這裡要看內容才分得出
    # 「兩版都有」與「這次新增」,而且位置要照工具的工作目錄算
    fake = helper / "whole.py"
    fake.write_text(
        "import sys, json, os\n"
        "outdir = sys.argv[1]\n"
        "cwd = os.getcwd()\n"
        "std = cwd[len('/private'):] if cwd.startswith('/private/') and os.path.exists(cwd[len('/private'):]) else cwd\n"
        "res = []\n"
        "for dp, dns, fns in os.walk(cwd):\n"
        "    dns[:] = sorted(d for d in dns if not d.startswith('.'))\n"
        "    for fn in sorted(fns):\n"
        "        if not fn.endswith('.py'):\n"
        "            continue\n"
        "        rel = os.path.relpath(os.path.join(dp, fn), cwd)\n"
        "        for i, ln in enumerate(open(os.path.join(dp, fn), encoding='utf-8').read().splitlines(), 1):\n"
        "            if 'BAD' in ln:\n"
        "                res.append({'ruleId': 'R1', 'level': 'warning', 'message': {'text': 'no'}, 'locations': [{'physicalLocation': {\n"
        "                    'artifactLocation': {'uri': (std + '/' + rel).lstrip('/')}, 'region': {'startLine': i, 'endLine': i}}}]})\n"
        "json.dump({'version': '2.1.0', 'runs': [{'tool': {'driver': {'name': 'Fake'}}, 'results': res}]},\n"
        "          open(os.path.join(outdir, 'w.sarif'), 'w'))\n",
        encoding="utf-8")
    _csg_declare(root, [f"{sys.executable} {fake} {{LINT_SARIF_DIR}}"], ext="py")
    (root / "src").mkdir()
    (root / "src" / "old.py").write_text("BAD = 1\nBAD = 2\n", encoding="utf-8")
    (root / "src" / "我 的.py").write_text("x = 1\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-m", "base")
    base = git("rev-parse", "HEAD").stdout.strip()
    (root / "src" / "我 的.py").write_text("x = 1\nBAD = 3\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-m", "加一條")
    v = m._lint_new_verdict(root, f"{base}..HEAD")
    got = sorted((c["file"], c["line"]) for c in v.get("new") or [])
    check("S4 整專案檢查:既有的兩條不算新增,新增的那一條檔名是專案相對路徑(含空白與中文)",
          v.get("blocked") is True and got == [("src/我 的.py", 2)], f"{got} {str(v)[:400]}")
    # 沒有新增的提交:乾淨
    (root / "README.txt").write_text("hi\n", encoding="utf-8")
    (root / "src" / "new.py").write_text("y = 1\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-m", "沒有新告警")
    v2 = m._lint_new_verdict(root, "HEAD~1..HEAD")
    check("S4 整專案檢查:沒有新增告警的提交是乾淨(舊的三條兩版對得上)", v2.get("status") == "clean", str(v2)[:400])


def t_lint_new_csv_separator_path():
    """[S3] 要檢查的檔路徑含逗號或分號(detekt 拿這兩個字分 --input):新增告警閘把那幾支從逗號佔位符的命令拿掉、
    其餘照跑;那幾支列進「沒檢查」並擋下,訊息點名檔與放行指令;放行後不擋、列成放行過沒檢查;
    一條命令的檔全被拿掉時不判成乾淨。舊 {LINT_FILES} 的命令不受影響。"""
    import contextlib
    import hashlib as _hl
    import io
    m = _lng_module()
    root, git = _lng_repo("gctl-lncsvsep-")
    helper = Path(tempfile.mkdtemp(prefix="gctl-lncsvsep-h-"))
    det, log = _lng_fake_detekt(helper)
    cmd = f"{det} --input {{LINT_FILES_CSV}} --report sarif:{{LINT_SARIF_OUT}}"
    _lng_declare(root, [cmd], ext="kt")
    names = ["src/ok/A.kt", "src/x,y/B.kt", "src/p;q/C.kt"]
    for n in names:
        (root / n).parent.mkdir(parents=True, exist_ok=True)
        (root / n).write_text("fun a() = 1\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-m", "base")
    base = git("rev-parse", "HEAD").stdout.strip()
    for n in names:
        (root / n).write_text("fun a() = 1\nfun b() = 2\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-m", "head")
    v = m._lint_new_verdict(root, f"{base}..HEAD")
    sep = sorted((o for o in v["oversize"] if o.get("kind") == "separator"), key=lambda o: o["file"])
    check("S3 兩支分隔字元路徑列進沒檢查", [o["file"] for o in sep] == ["src/p;q/C.kt", "src/x,y/B.kt"], str(v["oversize"]))
    check("S3 放行指紋跟大檔同形:sha256(separator-path + 分隔字元 + 路徑) 取前 16 碼",
          all(o["key"] == _hl.sha256(("separator-path" + "\x00" + o["file"]).encode("utf-8")).hexdigest()[:16] for o in sep),
          str(sep))
    check("S3 閘設成擋時擋下", v["blocked"] is True and v["autopass"] is False, str(v.get("reason")))
    calls = _lng_fake_detekt_calls(log)
    got_inputs = [p for c in calls for p in _lng_inputs(c)]
    check("S3 其餘照跑:命令有跑(不是環境不可用),只收到沒有分隔字元的那支",
          v["ran"] == [cmd] and calls and all(p.endswith("src/ok/A.kt") for p in got_inputs), str(got_inputs))
    check("S3 逗號佔位符換成相對路徑(專案所在目錄名含逗號也不會拒跑)",
          got_inputs and not any(p.startswith("/") for p in got_inputs), str(got_inputs))
    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
        m._cl_say_lint_block(v["reason"], {"lint_new": v}, "b", "0" * 40)
    msg = buf.getvalue()
    check("S3 擋下訊息點名那支檔、印放行指令(指紋填好)、說明改檔名也行",
          "src/x,y/B.kt" in msg and "src/p;q/C.kt" in msg and all(f"lint-waive {o['key']}" in msg for o in sep)
          and "改檔名" in msg, msg[-900:])
    check("S3 擋下理由講的是分隔字元,不是檔太大", "逗號或分號" in v["reason"] and "太大" not in v["reason"], v["reason"])
    for o in sep:
        ok, err = m._lint_waivers_add(root, o["key"], "", o["file"], "目錄名本來就帶逗號", "tester")
        check(f"S3 放行登記得進去:{o['file']}", ok is True, str(err))
    v2 = m._lint_new_verdict(root, f"{base}..HEAD")
    check("S3 放行後不再擋", v2["blocked"] is False and not [o for o in v2["oversize"] if o.get("kind") == "separator"],
          str(v2.get("reason")))
    check("S3 放行後列成放行過、沒檢查",
          sorted(o["file"] for o in v2["oversize_waived"] if o.get("kind") == "separator") == ["src/p;q/C.kt", "src/x,y/B.kt"],
          str(v2["oversize_waived"]))
    # 一條命令的檔全被拿掉(放行過):不准說乾淨
    base2 = git("rev-parse", "HEAD").stdout.strip()
    (root / "src/x,y/B.kt").write_text("fun a() = 1\nfun b() = 3\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-m", "only-sep")
    v3 = m._lint_new_verdict(root, f"{base2}..HEAD")
    check("S3 一條命令所有檔都被拿掉時不判成乾淨", v3["status"] == "not-checked" and v3["blocked"] is False,
          f"{v3['status']} {v3.get('reason')}")
    # ★對照★ 舊 {LINT_FILES} 的命令:不拿檔、不列分隔字元(舊佔位符行為不變)
    _lng_declare(root, [f"{det} --report sarif:{{LINT_SARIF_OUT}} --files {{LINT_FILES}}"], ext="kt")
    v4 = m._lint_new_verdict(root, f"{base}..HEAD")
    check("★對照★ 舊 {LINT_FILES} 不拿掉分隔字元路徑", not [o for o in v4["oversize"] + v4["oversize_waived"]
                                                     if o.get("kind") == "separator"] and v4["ran"], str(v4))
    print("  ✓ t_lint_new_csv_separator_path")


def t_lint_new_detekt_csv_blocks_new():
    """[S4] detekt 指令列帶逗號佔位符、一次提交改兩支 kt 檔:基準版沒有 GlobalScope 裸用、現在版新增一處的那支擋下;
    基準版已有的同一處不擋(用假 detekt)。對照:同一條換成舊 {LINT_FILES} 時假 detekt 像真的一樣拒跑。"""
    m = _lng_module()
    root, git = _lng_repo("gctl-lncsvdet-")
    helper = Path(tempfile.mkdtemp(prefix="gctl-lncsvdet-h-"))
    det, _log = _lng_fake_detekt(helper)
    cfg = Path(GRAPHCTL).resolve().parents[1] / "configs" / "detekt" / "android.yml"
    cmd = f"{det} --input {{LINT_FILES_CSV}} --build-upon-default-config --config {cfg} --report sarif:{{LINT_SARIF_OUT}}"
    _lng_declare(root, [cmd], ext="kt")
    src = root / "app" / "src" / "main" / "kotlin"
    src.mkdir(parents=True)
    old_a = "fun startA() {\n    GlobalScope.launch { }\n}\n"
    (src / "A.kt").write_text(old_a, encoding="utf-8")
    (src / "B.kt").write_text("fun ok() = 1\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-m", "base")
    base = git("rev-parse", "HEAD").stdout.strip()
    (src / "A.kt").write_text(old_a + "\nfun touched() = 2\n", encoding="utf-8")
    (src / "B.kt").write_text("fun ok() = 1\n\nfun startB() {\n    GlobalScope.launch { }\n}\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-m", "新增一處")
    v = m._lint_new_verdict(root, f"{base}..HEAD")
    files = sorted(c["file"] for c in v["new"])
    check("S4 擋下那一條", v["blocked"] is True and v["ran"] == [cmd] and not v["autopass"], str(v.get("reason")))
    check("S4 只擋新增那一處(B.kt);基準版已有的 A.kt 不擋", files == ["app/src/main/kotlin/B.kt"], str(files))
    check("S4 擋的是 GlobalCoroutineUsage", all(c["rule"].endswith("GlobalCoroutineUsage") for c in v["new"]), str(v["new"][:1]))
    _lng_declare(root, [cmd.replace("{LINT_FILES_CSV}", "{LINT_FILES}")], ext="kt")
    v2 = m._lint_new_verdict(root, f"{base}..HEAD")
    check("★對照★ 舊 {LINT_FILES} 兩支檔用空白串:假 detekt 拒跑、閘照環境問題放行(這就是本案要修的)",
          v2["status"] == "env-unavailable" and v2["blocked"] is False, f"{v2['status']} {v2.get('reason')}")
    print("  ✓ t_lint_new_detekt_csv_blocks_new")


def t_lint_new_csv_batches():
    """[S5] 逗號佔位符換完後命令超過上限(100,000 位元組)時分批跑、合併結果,結果跟不分批時相同;
    舊 {LINT_FILES} 不分批;開程序丟「參數太長」時記成那條命令沒跑到並擋,不變成整道閘例外放行。"""
    m = _lng_module()
    check("S5 上限是 100,000 位元組", m._LINT_CSV_MAX_BYTES == 100000, str(getattr(m, "_LINT_CSV_MAX_BYTES", None)))
    root, git = _lng_repo("gctl-lncsvbat-")
    helper = Path(tempfile.mkdtemp(prefix="gctl-lncsvbat-h-"))
    det, log = _lng_fake_detekt(helper)
    cmd = f"{det} --input {{LINT_FILES_CSV}} --report sarif:{{LINT_SARIF_OUT}}"
    _lng_declare(root, [cmd], ext="kt")
    names = [f"src/m{i:02d}/F{i:02d}.kt" for i in range(12)]
    for n in names:
        (root / n).parent.mkdir(parents=True, exist_ok=True)
        (root / n).write_text("fun a() = 1\n", encoding="utf-8")
    (root / names[3]).write_text("fun a() = 1\nfun old() { GlobalScope.launch { } }\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-m", "base")
    base = git("rev-parse", "HEAD").stdout.strip()
    for i, n in enumerate(names):
        body = (root / n).read_text(encoding="utf-8") + "fun b() = 2\n"
        if i in (0, 5, 11):
            body += "fun c() { GlobalScope.launch { } }\n"
        (root / n).write_text(body, encoding="utf-8")
    git("add", "-A")
    git("commit", "-m", "head")

    def key(v):
        return sorted((c["file"], c["line"], c["rule"]) for c in v["new"])
    v1 = m._lint_new_verdict(root, f"{base}..HEAD")
    n1 = len(_lng_fake_detekt_calls(log))
    check("★前置★ 不分批時兩邊各跑一次", n1 == 2, str(n1))
    saved = m._LINT_CSV_MAX_BYTES
    try:
        m._LINT_CSV_MAX_BYTES = len(cmd.encode("utf-8")) + 200       # 一批大約只裝得下三四支
        v2 = m._lint_new_verdict(root, f"{base}..HEAD")
        calls = _lng_fake_detekt_calls(log)[n1:]
        check("S5 超過上限就分批:兩邊合起來跑了不止兩次", len(calls) > 2, str(len(calls)))
        per_side = {}
        for c in calls:
            for p in _lng_inputs(c):
                side = "base" if "/base/" in p else "head"
                per_side.setdefault(side, []).append(p.split(f"/{side}/", 1)[1])
        check("S5 每一邊每支檔都剛好跑到一次", all(sorted(per_side.get(s, [])) == sorted(names) for s in ("base", "head")),
              str(per_side))
        check("S5 每一批換完的命令都在上限內",
              all(len(m._lint_cmd_with_files(cmd, [str(Path(c['cwd']) / p) for p in _lng_inputs(c)], c["cwd"]).encode("utf-8"))
                  <= m._LINT_CSV_MAX_BYTES for c in calls), "")
        check("S5 合併後的結果跟不分批時相同", key(v2) == key(v1) and v2["blocked"] == v1["blocked"] is True,
              f"{key(v2)} vs {key(v1)}")
        # 舊 {LINT_FILES}:不分批
        old_cmd = f"{det} --report sarif:{{LINT_SARIF_OUT}} --files {{LINT_FILES}}"
        _lng_declare(root, [old_cmd], ext="kt")
        n2 = len(_lng_fake_detekt_calls(log))
        v3 = m._lint_new_verdict(root, f"{base}..HEAD")
        check("S5 舊 {LINT_FILES} 不分批:兩邊各一次", len(_lng_fake_detekt_calls(log)) - n2 == 2 and v3["ran"],
              str(len(_lng_fake_detekt_calls(log)) - n2))
    finally:
        m._LINT_CSV_MAX_BYTES = saved
    # 開程序丟「參數太長」:真的造一條超過系統上限的命令(macOS 整體 1 MB、Linux 單一參數 128 KB)
    fi = {}
    try:
        _claims, ok = m._lint_run_and_parse("true " + "x" * 3000000 + " > {LINT_SARIF_OUT}", root, fail_info=fi)
        raised = None
    except OSError as e:
        _claims, ok, raised = [], True, e
    check("S5 執行入口接住「參數太長」、回沒跑而不是丟例外", raised is None and ok is False and fi.get("too_long") is True,
          f"raised={raised!r} fi={fi}")
    _lng_declare(root, [cmd + " # " + "x" * 3000000], ext="kt")
    v4 = m._lint_new_verdict(root, f"{base}..HEAD")
    check("S5 閘:參數太長記成那條命令沒跑到並擋,不是自動放行",
          v4["blocked"] is True and v4["autopass"] is False and any(u["kind"] == "too-long" for u in v4["undone"]),
          f"{v4['status']} {v4.get('reason')} {v4['undone']}")
    print("  ✓ t_lint_new_csv_batches")


def t_lintcheck_smoke_csv():
    """[S6] lint-check --smoke 遇到帶逗號佔位符的命令:取樣時跳過分隔字元路徑,用其餘 kt 檔換成逗號串跑。"""
    import subprocess as sp
    import sys as _s
    root, git = _lng_repo("gctl-smokecsv-")
    helper = Path(tempfile.mkdtemp(prefix="gctl-smokecsv-h-"))
    det, log = _lng_fake_detekt(helper)
    _lng_declare(root, [f"{det} --input {{LINT_FILES_CSV}} --report sarif:{{LINT_SARIF_OUT}}"], ext="kt")
    (root / "src").mkdir()
    for n in ("a,b.kt", "c;d.kt", "ok.kt", "ok2.kt"):      # 照檔名排序,分隔字元路徑排在前面:不跳過就會被取樣
        (root / "src" / n).write_text("fun a() = 1\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-m", "x")
    r = sp.run([_s.executable, GRAPHCTL, "lint-check", "--repo", str(root), "--smoke"], capture_output=True, text=True, timeout=60)
    calls = _lng_fake_detekt_calls(log)
    check("S6 冒煙通過", r.returncode == 0, r.stdout[-300:] + r.stderr[-200:])
    check("S6 用其餘 kt 檔換成逗號串(跳過分隔字元路徑)",
          len(calls) == 1 and calls[0]["argv"][calls[0]["argv"].index("--input") + 1] == "src/ok.kt,src/ok2.kt", str(calls))
    print("  ✓ t_lintcheck_smoke_csv")


def t_lint_detekt_advice_csv_and_ci():
    """[S7] 帶逗號佔位符的 detekt 指令列:lint-check 與健檢不印 P1、P2;只帶舊 {LINT_FILES} 時 P2 指向 {LINT_FILES_CSV};
    T1 指向 CI 型別檢查範本;共用設定開了型別規則而 .github/workflows/ 沒有 detekt<變體> 任務字樣時印「型別規則哪裡都沒擋」,
    有就不印(計劃寫 T3,但 T3 這個代號已經是「等號寫法」,新的這則用 T4);逗號佔位符單獨被引號包住時
    lint-check 記成格式問題退出碼 1,sh -c '…' 整段包裝不算。"""
    import json as _j
    import shutil as _sh
    import subprocess as sp
    import sys as _s
    m = _lng_module()
    csv_cmd = "detekt --input {LINT_FILES_CSV} --build-upon-default-config --config a.yml --report sarif:{LINT_SARIF_OUT}"
    check("S7 帶逗號佔位符:只剩 T1(沒有 P1、P2)", m._lint_detekt_codes(csv_cmd) == {"T1"}, str(m._lint_detekt_codes(csv_cmd)))
    check("S7 sh -c 包住也一樣不印 P1、P2", m._lint_detekt_codes(f"sh -c '{csv_cmd}'") == {"T1"},
          str(m._lint_detekt_codes(f"sh -c '{csv_cmd}'")))
    old = csv_cmd.replace("{LINT_FILES_CSV}", "{LINT_FILES}")
    check("★對照★ 只帶舊 {LINT_FILES}:照舊印 P2", "P2" in m._lint_detekt_codes(old), str(m._lint_detekt_codes(old)))
    check("S7 P2 的文字指向 {LINT_FILES_CSV}", "{LINT_FILES_CSV}" in m._DETEKT_ADVICE_TEXT["P2"], m._DETEKT_ADVICE_TEXT["P2"])
    t1 = m._DETEKT_ADVICE_TEXT["T1"]
    check("S7 T1 的文字指向 CI 型別檢查範本(不再說沒有現成取法)",
          "CI" in t1 and "基準線" in t1 and "linter 目錄" in t1 and "沒有現成取法" not in t1, t1)

    def lc(td, *extra):
        return sp.run([_s.executable, GRAPHCTL, "lint-check", "--repo", str(td), *extra],
                      cwd=str(td), capture_output=True, text=True, timeout=60)
    root, _git = _lng_repo("gctl-lncsvadv-")
    _lng_declare(root, [csv_cmd], ext="kt")
    r = lc(root)
    check("S7 lint-check:不印 P1、P2,印 T1", "P1:" not in r.stdout and "P2:" not in r.stdout and "T1:" in r.stdout, r.stdout)
    check("S7 lint-check:沒有任何 workflow → 印「型別規則哪裡都沒擋」", "T4:" in r.stdout and "哪裡都沒擋" in r.stdout, r.stdout)
    wf = root / ".github" / "workflows"
    wf.mkdir(parents=True)
    (wf / "ci.yml").write_text("jobs:\n  a:\n    steps:\n      - run: ./gradlew detektBaselineDebug assembleDebug\n", encoding="utf-8")
    r = lc(root)
    check("S7 只有 detektBaseline<變體>(產基準線、不是檢查)還是印", "T4:" in r.stdout, r.stdout)
    (wf / "android.yaml").write_text("jobs:\n  a:\n    steps:\n      - run: ./gradlew :app:detektProdDebug\n", encoding="utf-8")
    r = lc(root)
    check("S7 workflow 有 detekt<變體> 任務字樣 → 不印", "T4:" not in r.stdout and r.returncode == 0, r.stdout)
    rj = _j.loads(lc(root, "--json").stdout)
    check("S7 --json 的 advisories 也不帶 P1、P2", not any(" P1:" in a or " P2:" in a for a in rj["advisories"]), str(rj))
    # 健檢 F 段:同一份宣告,不印 P1、P2;沒有 workflow 時印 T4
    src = mkvault()
    repo_root = Path(tempfile.mkdtemp(prefix="gctl-lncsvadv-doc-")) / "repo"
    vault = repo_root / "docs" / "proj-knowledge"
    vault.parent.mkdir(parents=True)
    _sh.copytree(src, vault)
    (repo_root / ".git").mkdir()
    (repo_root / ".lumos").mkdir()
    (repo_root / ".lumos" / "lint.json").write_text(_j.dumps({"kt": [csv_cmd]}), encoding="utf-8")
    rd = run(vault, "doctor", "--ci")
    fsec = rd.stdout[rd.stdout.find("[F]"):]
    check("S7 健檢:不印 P1、P2,印 T1 與 T4", "P1:" not in fsec and "P2:" not in fsec and "T1:" in fsec and "T4:" in fsec,
          fsec[:900])
    # 引號單獨包住逗號佔位符 → 格式問題
    for q in ('"', "'"):
        _lng_declare(root, [f"detekt --input {q}{{LINT_FILES_CSV}}{q} --report sarif:{{LINT_SARIF_OUT}}"], ext="kt")
        r = lc(root)
        check(f"S7 {q}{{LINT_FILES_CSV}}{q} → 格式問題、退出碼 1", r.returncode == 1 and "引號" in r.stdout, r.stdout[-400:])
    _lng_declare(root, ["sh -c 'detekt --input {LINT_FILES_CSV} --report sarif:{LINT_SARIF_OUT}'"], ext="kt")
    r = lc(root)
    check("S7 sh -c '…' 整段包裝不算格式問題", r.returncode == 0, r.stdout[-400:])
    print("  ✓ t_lint_detekt_advice_csv_and_ci")



def _android_adv(td, *extra):
    """跑 lint-check(--json),回 advisories 清單裡 A1/A2/A3 那幾則。"""
    import json as _j
    r = run_inproc("lint-check", "--repo", td, "--json", *extra, cwd=td)
    try:
        adv = _j.loads(r.stdout).get("advisories", [])
    except ValueError:
        adv = ["<非 JSON>" + r.stdout[-300:]]
    return r.returncode, [a for a in adv if " A1:" in a or " A2:" in a or " A3:" in a]


def t_lint_android_ci_advice():
    """[[Projects/Android現成檢查接上CI與推送前_計劃]] S1、S2:宣告有 kt 棧的 Android 專案,CI 設定檔沒有 Android Lint 任務印 A1、
    沒接任何 Compose 規則印 A2、宣告的 --plugins 檔不在印 A3;只看字面、不改退出碼;T4 改用共用讀檔函式後判定不變。"""
    import subprocess as sp
    import sys as _s
    m = _lng_module()
    det = "detekt --input {LINT_FILES_CSV} --build-upon-default-config --config a.yml --report sarif:{LINT_SARIF_OUT}"

    def fresh(build='plugins { id("com.android.application") }\n', cmds=None, ext="kt"):
        root, _git = _lng_repo("gctl-andci-")
        _lng_declare(root, cmds or [det], ext=ext)
        if build is not None:
            (root / "build.gradle.kts").write_text(build, encoding="utf-8")
        return root

    def codes(root):
        rc, adv = _android_adv(root)
        return rc, {c for c in ("A1", "A2", "A3") if any(f" {c}:" in a for a in adv)}, adv

    def wf(root, name, text):
        p = root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    root = fresh()
    rc, cs, adv = codes(root)
    check("S1 Android 專案、沒有 CI 設定檔 → 印 A1", "A1" in cs, str(adv))
    check("S1 A1 的條目格式是 [CI] A1:", any(a.startswith("[CI] A1:") for a in adv), str(adv))
    check("S1 退出碼不因提醒改變(宣告本身健康 → 0)", rc == 0, str(rc))
    for line in ("./gradlew lintDebug", "./gradlew --no-daemon assembleDebug lintDebug", "./gradlew :app:lint",
                 "./gradlew check", "with:\n          arguments: lintDebug"):
        root = fresh()
        wf(root, ".github/workflows/ci.yml", f"jobs:\n  a:\n    steps:\n      - run: {line}\n")
        _rc, cs, adv = codes(root)
        check(f"S1 workflow 有 {line.splitlines()[-1].strip()!r} → 不印 A1", "A1" not in cs, str(adv))
    for line in ("./gradlew lintKotlin", "./gradlew lintFix", "./gradlew lintVitalRelease",
                 "./gradlew updateLintBaseline", "./gradlew ktlintCheck"):
        root = fresh()
        wf(root, ".github/workflows/ci.yml", f"jobs:\n  a:\n    steps:\n      - run: {line}\n")
        _rc, cs, adv = codes(root)
        check(f"S1 workflow 只有 {line!r} → 照印 A1", "A1" in cs, str(adv))
    root = fresh()
    wf(root, ".gitlab-ci.yml", "lint:\n  script:\n    - ./gradlew lintDebug\n")
    check("S1 只在 .gitlab-ci.yml 寫 lintDebug → 不印 A1", "A1" not in codes(root)[1], str(codes(root)[2]))
    root = fresh(build="plugins {\n    alias(libs.plugins.androidApplication)\n}\n")
    check("S1 camelCase 版本目錄別名 → 認成 Android", "A1" in codes(root)[1], str(codes(root)[2]))
    root = fresh(build=None)
    wf(root, "apps/android/app/build.gradle.kts", 'plugins { id("com.android.application") }\n')
    check("S1 Android 模組在第三層 → 認得", "A1" in codes(root)[1], str(codes(root)[2]))
    root = fresh(build=None)
    wf(root, "a/b/c/d/build.gradle.kts", 'plugins { id("com.android.application") }\n')
    check("S1 Android 模組在第四層 → 不掃(最多三層)", codes(root)[1] == set(), str(codes(root)[2]))
    root = fresh(build='plugins { kotlin("jvm") version "2.2.0"; id("org.jetbrains.kotlin.jvm") }\ncompose = true\n')
    check("S1 不是 Android 專案 → 不印 A1、A2、A3", codes(root)[1] == set(), str(codes(root)[2]))
    root = fresh(cmds=["ruff check {LINT_FILES} --output-format sarif > {LINT_SARIF_OUT}"], ext="py")
    check("S1 宣告沒有 kt 棧 → 不印", codes(root)[1] == set(), str(codes(root)[2]))
    root = fresh(build=None)
    (root / "build.gradle").write_bytes(b"// \xb5\xf9\xb8\xd1 big5\napply plugin: 'com.android.application'\n")
    rc, cs, adv = codes(root)
    check("S1 建置檔有非 UTF-8 位元組 → 照判、不出錯", "A1" in cs and rc == 0, f"{rc} {adv}")
    # T4 改用共用讀檔函式後判定不變
    root = fresh()
    check("S1 T4:沒有 workflow → 沒有 detekt<變體>", m._detekt_ci_has_typed_task(root) is False)
    wf(root, ".github/workflows/a.yaml", "steps:\n  - run: ./gradlew detektBaselineDebug\n")
    check("S1 T4:只有 detektBaseline<變體> → 還是沒有", m._detekt_ci_has_typed_task(root) is False)
    wf(root, ".github/workflows/b.yml", "steps:\n  - run: ./gradlew :app:detektProdDebug\n")
    check("S1 T4:有 detekt<變體> → 有", m._detekt_ci_has_typed_task(root) is True)
    wf(root, ".gitlab-ci.yml", "x:\n  script: ./gradlew detektDebug\n")
    root2 = fresh()
    wf(root2, ".gitlab-ci.yml", "x:\n  script: ./gradlew detektDebug\n")
    check("S1 T4:檔案範圍照舊只看 .github/workflows/", m._detekt_ci_has_typed_task(root2) is False)

    # ── 代碼審 r1、r2 折入:A1 改成證據模型(找到任何 lint 跡象就不印),走真實的讀檔與去註解路徑 ──
    ci_dir = Path(tempfile.mkdtemp(prefix="gctl-andci-ci-"))

    def has(texts, name=None):
        """照 lumos 的讀法:寫成暫存 CI 檔(name 給 "Jenkinsfile" 時放進子資料夾、檔名照給),經既有 _ci_workflow_texts
        去註解,再判有沒有 lint 跡象。"""
        paths = []
        for i, tx in enumerate(texts):
            if name:
                d = ci_dir / f"j{len(list(ci_dir.iterdir()))}_{i}"
                d.mkdir()
                f = d / name
            else:
                f = ci_dir / f"w{len(list(ci_dir.iterdir()))}_{i}.yml"
            f.write_text(tx, encoding="utf-8")
            paths.append(f)
        return m._android_ci_lint_evidence(m._ci_workflow_texts(paths))
    for txt in ("run: |\n  ./gradlew assembleDebug \\\n    lintDebug\n",
                "run: |\n  ./gradlew \\\n    --no-daemon \\\n    :app:lintDebug\n",
                "run: |\n  ./gradlew \\\n    --no-daemon \\\n    check\n",
                "- uses: gradle/actions/setup-gradle@v4\n  with:\n    arguments: |\n      assembleDebug\n      lint\n",
                "sh './gradlew lintDebug'\n", "./gradlew lintFixtureDebug\n", "./gradlew lintReportingDebug\n",
                "strategy:\n  matrix:\n    task: [lint, test]\nsteps:\n  - run: ./gradlew ${{ matrix.task }}\n",
                "- run: ./gradlew test && ./gradlew lintDebug\n",
                "workflows:\n  primary:\n    steps:\n    - gradle-runner@2:\n        inputs:\n        - gradle_task: lint\n",
                "steps:\n- android-lint@0.9:\n    inputs: []\n",
                "- run: ./gradlew --no-daemon build\n", "- run: gradle check\n", "- run: .\\gradlew.bat build\n",
                "- run: ./gradlew \\\r\n    check\r\n"):
        check(f"r2 折入 A1 找得到跡象:{txt.strip().splitlines()[-1][:40]!r}", has([txt]) is True, txt)
    for txt in ("# ./gradlew lintDebug\n", "- run: ./gradlew detekt  # TODO add lint check later\n",
                "sh ci/run.sh   # runs gradlew lintDebug\n", "detekt check\n", "./gradlew lintKotlin\n",
                "./gradlew lintFixDebug\n",
                "- run: ./gradlew assembleDebug && cp app/build/outputs/apk/debug/app-debug.apk out/\n",
                "- run: ./gradlew assembleDebug -Dkotlin.build.report.output=f -Pci.check=true\n",
                "- run: ./gradlew assembleDebug --init-script ci/check.gradle\n"):
        check(f"r2 折入 A1 找不到跡象:{txt.strip()[:40]!r}", has([txt]) is False, txt)
    # 已知天花板(證據模型刻意接受的少印):寫了 lint 字樣、或 gradle 同一行寫了 check/build 卻沒真的跑,判成有跡象
    for txt in ("./gradlew build -x lint\n", "echo gradlew build later\n", "echo lint\n"):
        check(f"天花板 A1 寫了字樣就算有跡象:{txt.strip()[:40]!r}", has([txt]) is True, txt)
    # ── 代碼審 r3 折入:check/build 只在同一邏輯行(續行合併後)有 gradle 呼叫詞時才算;整檔有 gradle 字樣不算 ──
    for txt in ("jobs:\n  build:\n    steps:\n      - uses: actions/setup-java@v4\n        with:\n          cache: gradle\n"
                "      - run: ./gradlew assembleDebug\n  release:\n    needs: build\n    steps:\n      - run: echo done\n",
                "stages: [build]\nassemble:\n  stage: build\n  image: gradle:8\n  script:\n    - ./gradlew assemble\n",
                "jobs:\n  a:\n    name: build\n    steps:\n      - run: ./gradlew assembleDebug\n",
                "- uses: gradle/actions/setup-gradle@v4\n- run: test -f check && ./build.sh\n",
                "- uses: gradle/actions/setup-gradle@v4\n  with:\n    build-scan-publish: true\n    gradle-version: build\n",
                "- run:\n    command: ./gradlew assembleDebug\n"):
        check(f"r3 折入 A1 check/build 不在 gradle 那一行 → 找不到跡象:{txt.strip().splitlines()[-1][:40]!r}",
              has([txt]) is False, txt)
    # ── 代碼審 r4 折入:tasks:、arguments:、command:、gradle_task: 這四個已知欄位的值視同 gradle 任務列 ──
    # (Azure Gradle 任務、gradle/actions 的 arguments、CircleCI gradle orb、Bitrise gradle-runner;值可以是單行、引號、YAML 清單或多行)
    for txt in ("steps:\n- task: Gradle@2\n  inputs:\n    tasks: 'clean build test'\n",
                "steps:\n- task: Gradle@3\n  inputs:\n    tasks: check\n",
                "- uses: gradle/gradle-build-action@v3\n  with:\n    arguments: build\n",
                "- uses: gradle/actions/setup-gradle@v4\n  with:\n    arguments: \"--no-daemon check\"\n",
                "- uses: gradle/gradle-build-action@v3\n  with:\n    arguments: |\n      assembleDebug\n      build\n",
                "workflows:\n  primary:\n    steps:\n    - gradle-runner@2:\n        inputs:\n        - gradle_task: build\n",
                "inputs:\n  tasks:\n  - assemble\n  - check\n",
                "inputs:\n  tasks: [assemble, check]\n"):
        check(f"r4 折入 A1 已知欄位的值當 gradle 任務:{txt.strip().splitlines()[-1][:40]!r}", has([txt]) is True, txt)
    for txt in ("jobs:\n  a:\n    needs: build\n    steps:\n      - run: ./gradlew assembleDebug\n",
                "a:\n  stage: build\n  script:\n    - ./gradlew assemble\n",
                "jobs:\n  a:\n    name: build\n    steps:\n      - uses: gradle/actions/setup-gradle@v4\n",
                "inputs:\n  tasks: |\n    assemble\nnext:\n  name: build\n",
                "inputs:\n  tasks: |\n    assemble\nnext:\n  needs:\n    - build\n",
                "- gradle/run:\n    command: assembleDebug\n    name: check\n"):
        check(f"r4 折入 A1 其他欄位的 build/check 照舊不算:{txt.strip().splitlines()[-1][:40]!r}", has([txt]) is False, txt)
    # ── 代碼審 r5 折入:command: 是 CircleCI run 的通用欄位,不算 gradle 任務列;同欄兄弟鍵結束欄位值;區塊純量標記 ──
    for txt in ("jobs:\n  b:\n    steps:\n      - run:\n          command: npm run build\n      - run: ./gradlew assembleDebug\n",
                "jobs:\n  b:\n    steps:\n      - run:\n          command: |\n            make build\n            ./gradlew assembleDebug\n",
                "- uses: gradle/gradle-build-action@v3\n  with:\n    arguments: |\n      assembleDebug\n    name: build\n"):
        check(f"r5 折入 A1 找不到跡象:{txt.strip().splitlines()[-2:]!r}", has([txt]) is False, txt)
    for mark in (">", ">-", "|-"):
        txt = f"- uses: gradle/gradle-build-action@v3\n  with:\n    arguments: {mark}\n      assembleDebug\n      build\n"
        check(f"r5 折入 A1 區塊純量 {mark} 的欄位值照認", has([txt]) is True, txt)
    # 天花板(已知會多印):CircleCI gradle orb 的 command: build 會跑 build,但 command 是通用欄位、不收
    orb = "orbs:\n  gradle: circleci/gradle@3\nworkflows:\n  w:\n    jobs:\n      - gradle/run:\n          command: build\n"
    check("天花板 A1 CircleCI gradle orb 的 command: build 認不得(已知會多印)", has([orb]) is False, orb)
    # Jenkinsfile 照 Groovy 剝 /* */ 區塊與行尾 //,字串裡的 // 不算註解
    for txt, want in (("/*\n sh './gradlew lint'\n*/\nsh './gradlew assemble'\n", False),
                      ("sh './gradlew assembleDebug' // lint later\n", False),
                      ("// sh './gradlew lintDebug'\nsh './gradlew assembleDebug'\n", False),
                      ("sh 'curl -o x https://h/a && ./gradlew lintDebug'\n", True),
                      ("sh \"echo http://x\" /* c */ ; sh './gradlew check'\n", True)):
        check(f"r3 折入 A1 Jenkinsfile 剝 Groovy 註解:{txt.strip()[:40]!r} → {want}", has([txt], name="Jenkinsfile") is want, txt)
    def quick(root):
        """直接呼叫 _lint_android_ci_advisories(不起 lint-check 子程序,壓測試耗時;端到端另有一條)。"""
        adv = m._lint_android_ci_advisories({"kt": [det]}, root)
        return {c for c in ("A1", "A2", "A3") if any(f" {c}:" in a for a in adv)}
    # 建置檔的 lint { } 區塊與 lint-baseline.xml 是範本第 1、2 步的痕跡、不代表 CI 有跑:不再算跡象,照印 A1
    root = fresh(build='plugins { id("com.android.application") }\nandroid {\n    lint {\n        baseline = file("lint-baseline.xml")\n    }\n}\n')
    check("r3 折入 建置檔只有 lint { } 區塊、沒有 CI → 照印 A1", "A1" in quick(root), str(quick(root)))
    root = fresh(build='plugins { id("com.android.application") }\nandroid {\n    lintOptions {\n        abortOnError false\n    }\n}\n')
    check("r3 折入 建置檔只有 lintOptions { } 區塊、沒有 CI → 照印 A1", "A1" in quick(root), str(quick(root)))
    root = fresh()
    wf(root, "app/lint-baseline.xml", "<issues/>\n")
    check("r3 折入 只有 lint-baseline.xml、沒有 CI → 照印 A1", "A1" in quick(root), str(quick(root)))
    root = fresh()
    wf(root, ".github/workflows/ci.yml", "jobs:\n  build:\n    steps:\n      - uses: actions/setup-java@v4\n        with:\n"
                                         "          cache: gradle\n      - run: ./gradlew assembleDebug\n  release:\n"
                                         "    needs: build\n    steps:\n      - run: echo done\n")
    check("r3 折入 needs: build 加 cache: gradle 加 ./gradlew assembleDebug → 照印 A1(端到端)", "A1" in codes(root)[1], str(codes(root)[2]))
    root = fresh()
    wf(root, ".gitlab-ci.yml", "stages: [build]\nassemble:\n  stage: build\n  script:\n    - ./gradlew assemble\n")
    check("r3 折入 GitLab stage: build 加 ./gradlew assemble → 照印 A1", "A1" in quick(root), str(quick(root)))
    root = fresh()
    wf(root, ".github/workflows/ci.yml", "jobs:\n  a:\n    steps:\n      - run: ./gradlew check\n")
    check("r3 折入 ./gradlew check → 不印 A1", "A1" not in quick(root), str(quick(root)))
    # 解析後落在 repo 外的符號連結略過、repo 內的照讀(建置檔與 CI 設定檔都是;資安席縱深防禦,r4 改成看真實路徑)
    import os as _os
    import shutil as _sh
    made = []

    def fresh_t(**kw):
        """同 fresh,另記下來、這一段用完刪(代碼審 r5 通才席:暫存用完要刪)。"""
        made.append(fresh(**kw))
        return made[-1]
    outside = Path(tempfile.mkdtemp(prefix="gctl-andci-out-"))
    (outside / "b.kts").write_text('plugins { id("com.android.application") }\n', encoding="utf-8")
    (outside / "ci.yml").write_text("jobs:\n  a:\n    steps:\n      - run: ./gradlew lintDebug\n", encoding="utf-8")
    root = fresh_t(build=None)
    _os.symlink(outside / "b.kts", root / "build.gradle.kts")
    check("r3 折入 建置檔是指到 repo 外的符號連結 → 略過(不認成 Android)", quick(root) == set(), str(quick(root)))
    root = fresh_t()
    (root / ".github" / "workflows").mkdir(parents=True)
    _os.symlink(outside / "ci.yml", root / ".github" / "workflows" / "ci.yml")
    check("r3 折入 CI 設定檔是指到 repo 外的符號連結 → 略過(照印 A1)", "A1" in quick(root), str(quick(root)))
    check("r3 折入 _ci_config_paths 不列指到 repo 外的符號連結", m._ci_config_paths(root) == [], str(m._ci_config_paths(root)))
    root = fresh_t()
    _os.symlink(outside / "ci.yml", root / ".gitlab-ci.yml")
    check("r3 折入 .gitlab-ci.yml 是指到 repo 外的符號連結 → 略過(照印 A1)", "A1" in quick(root), str(quick(root)))
    # r4 折入:資料夾是連結也看真實路徑;repo 內的連結照讀(T4 不誤印、建置檔照認)
    odir = Path(tempfile.mkdtemp(prefix="gctl-andci-odir-"))
    (odir / "ci.yml").write_text("jobs:\n  a:\n    steps:\n      - run: ./gradlew lintDebug detektDebug\n", encoding="utf-8")
    (odir / "config.yml").write_text("jobs:\n  a:\n    steps:\n      - run: ./gradlew lintDebug\n", encoding="utf-8")
    root = fresh_t()
    (root / ".github").mkdir()
    _os.symlink(odir, root / ".github" / "workflows")
    check("r4 折入 .github/workflows 是指到 repo 外的資料夾連結 → 略過(照印 A1)", "A1" in quick(root), str(quick(root)))
    check("r4 折入 T4 也不讀 repo 外的資料夾連結", m._detekt_ci_has_typed_task(root) is False)
    root = fresh_t()
    _os.symlink(odir, root / ".circleci")
    check("r4 折入 .circleci 是指到 repo 外的資料夾連結 → 略過", m._ci_config_paths(root) == [], str(m._ci_config_paths(root)))
    root = fresh_t()
    wf(root, "ci/real.yml", "jobs:\n  a:\n    steps:\n      - run: ./gradlew lintDebug detektDebug\n")
    (root / ".github" / "workflows").mkdir(parents=True)
    _os.symlink("../../ci/real.yml", root / ".github" / "workflows" / "ci.yml")
    check("r4 折入 workflow 是指到 repo 內的檔案連結 → 照讀(T4 認得 detektDebug)", m._detekt_ci_has_typed_task(root) is True)
    check("r4 折入 workflow 是指到 repo 內的檔案連結 → 照讀(不印 A1)", "A1" not in quick(root), str(quick(root)))
    root = fresh_t(build=None)
    wf(root, "gradle/real.kts", 'plugins { id("com.android.application") }\n')
    _os.symlink("gradle/real.kts", root / "build.gradle.kts")
    check("r4 折入 建置檔是指到 repo 內的連結 → 照讀(認成 Android、印 A1)", "A1" in quick(root), str(quick(root)))
    # r5 折入:連結迴圈——Python 3.14 的非嚴格 resolve() 遇到迴圈不丟例外、回原路徑,迴圈留在 repo 內就判在;
    # 後面 is_file() 為假,CI 設定檔清單照樣不列、不會讀到 repo 外
    root = fresh_t()
    _os.symlink("loop2", root / "loop1")
    _os.symlink("loop1", root / "loop2")
    check("r5 折入 repo 內的連結迴圈 → 判在 repo 內(非嚴格解析不丟例外)", m._path_resolves_in_root(root, root / "loop1") is True)
    _os.symlink(".gitlab-ci.yml", root / ".gitlab-ci.yml")
    check("r5 折入 自指的 .gitlab-ci.yml 不是一般檔 → 不列、照印 A1",
          m._ci_config_paths(root) == [] and "A1" in quick(root), str(m._ci_config_paths(root)))
    # r5 折入:事件帳路徑守衛改呼叫 _path_resolves_in_root。逐層 is_symlink 先擋一般連結;逐層看不出來的連結
    # (Windows junction 這類)靠最後的真實路徑判定——拿 is_symlink 永遠回假模擬
    root = fresh_t()
    (outside / "ev").mkdir()
    _os.symlink(outside / "ev", root / "governance")
    base = root / "governance" / "runtime" / "events"
    check("r5 折入 事件帳路徑上層是連結 → 逐層擋下", m._events_path_safe(root, base) is False)
    real_isl = m.Path.is_symlink
    m.Path.is_symlink = lambda self: False
    try:
        got = m._events_path_safe(root, base)
    finally:
        m.Path.is_symlink = real_isl
    check("r5 折入 事件帳路徑:逐層看不出連結時,真實路徑判定照樣擋(模擬 junction)", got is False, str(got))
    for d in (outside, odir, *made):
        _sh.rmtree(d, ignore_errors=True)
    root = fresh(build=None)
    wf(root, "build.gradle.kts", 'plugins { kotlin("jvm") }\n')
    wf(root, "gradle/libs.versions.toml", '# android-application = { id = "com.android.application" }\n[versions]\n')
    check("r2 折入 版本目錄 # 註解裡的 Android 外掛不算 Android", codes(root)[1] == set(), str(codes(root)[2]))
    # ── 代碼審 r1 折入:建置檔掃描沿用既有跳過名單與剝註解、不開非一般檔、根目錄優先 ──
    import os as _os
    root = fresh(build=None)
    wf(root, "Pods/x/build.gradle.kts", 'plugins { id("com.android.application") }\n')
    wf(root, "vendor/build.gradle.kts", 'plugins { id("com.android.application") }\n')
    check("r1 折入 沿用 _stack_scan_skip:Pods/、vendor/ 底下不算", codes(root)[1] == set(), str(codes(root)[2]))
    root = fresh(build='// plugins { id("com.android.application") }\nplugins { kotlin("jvm") }\n')
    check("r1 折入 註解裡的 com.android. 不算 Android", codes(root)[1] == set(), str(codes(root)[2]))
    root = fresh(build='plugins { id("com.android.application") }\nandroid { buildFeatures { compose = true } }\n'
                       '// TODO add compose-lint-checks\n')
    check("r1 折入 註解裡的 compose-lint-checks 不算接上 → 印 A2", "A2" in codes(root)[1], str(codes(root)[2]))
    root = fresh(build=None)
    _os.mkfifo(root / "build.gradle")
    wf(root, "app/build.gradle.kts", 'plugins { id("com.android.application") }\n')
    r = sp.run([_s.executable, GRAPHCTL, "lint-check", "--repo", str(root), "--json"], cwd=str(root),
               capture_output=True, text=True, timeout=30)
    check("r1 折入 建置檔是具名管道時不卡住、照判其他檔", r.returncode == 0 and " A1:" in r.stdout, r.stdout[-300:])
    root = fresh(build='dependencies { lintChecks("com.slack.lint.compose:compose-lint-checks:1.6.1") }\n')
    wf(root, "a000/build.gradle.kts", 'plugins { id("com.android.application") }\nandroid { buildFeatures { compose = true } }\n')
    for i in range(1, 205):
        wf(root, f"a{i:03d}/build.gradle.kts", 'plugins { id("com.android.library") }\n')
    check("r1 折入 超過 200 支時根目錄的建置檔優先讀(不被子模組擠掉)", "A2" not in codes(root)[1], str(codes(root)[2]))
    root = fresh(build=None)
    wf(root, ".hidden/build.gradle.kts", 'plugins { id("com.android.application") }\n')
    check("r1 折入 隱藏資料夾不進", codes(root)[1] == set(), str(codes(root)[2]))
    real = Path(tempfile.mkdtemp(prefix="gctl-andci-real-"))
    (real / "build.gradle.kts").write_text('plugins { id("com.android.application") }\n', encoding="utf-8")
    root = fresh(build=None)
    _os.symlink(real, root / "linked")
    check("r1 折入 不跟符號連結進資料夾", codes(root)[1] == set(), str(codes(root)[2]))
    root = fresh(build=None)
    wf(root, "gradle/libs.versions.toml", 'android-application = { id = "com.android.application" }\n')
    check("r1 折入 只有 gradle/libs.versions.toml 寫外掛也認得", "A1" in codes(root)[1], str(codes(root)[2]))
    root = fresh(build=None)
    wf(root, "settings.gradle.kts", 'plugins { id("com.android.settings") }\n')
    check("r1 折入 settings.gradle.kts 也掃", "A1" in codes(root)[1], str(codes(root)[2]))
    root = fresh(build=('// x\n' * 10) + "x" * (1 << 20) + '\nplugins { id("com.android.application") }\n')
    check("r1 折入 每支只讀前 1 MB(超過的部分不算)", codes(root)[1] == set(), str(codes(root)[2]))
    for name in ("bitrise.yml", ".circleci/config.yml", "Jenkinsfile", "azure-pipelines.yml"):
        root = fresh()
        wf(root, name, "x:\n  - ./gradlew lintDebug\n")
        check(f"r1 折入 {name} 也算 CI 設定檔", "A1" not in codes(root)[1], str(codes(root)[2]))
    # ── S2:A2 與 A3 ──
    comp = 'plugins { id("com.android.application") }\nandroid { buildFeatures { compose = true } }\n'
    root = fresh(build=comp)
    check("S2 用 Compose、沒有任何 Compose 規則 → 印 A2", "A2" in codes(root)[1], str(codes(root)[2]))
    root = fresh(build=comp + 'dependencies { lintChecks("com.slack.lint.compose:compose-lint-checks:1.6.1") }\n')
    check("S2 建置檔有 compose-lint-checks → 不印 A2", "A2" not in codes(root)[1], str(codes(root)[2]))
    root = fresh(build=comp + 'dependencies { detektPlugins("io.nlopez.compose.rules:detekt:0.4.28") }\n')
    check("S2 建置檔有 io.nlopez.compose.rules → 不印 A2", "A2" not in codes(root)[1], str(codes(root)[2]))
    for ver in ("0.4.28", "0.5.0"):
        jar = Path(tempfile.mkdtemp(prefix="gctl-andci-jar-")) / f"detekt-compose-{ver}-all.jar"
        jar.write_bytes(b"x")
        root = fresh(build=comp, cmds=[det, f"detekt --input {{LINT_FILES_CSV}} --disable-default-rulesets --plugins {jar} "
                                            "--build-upon-default-config --config c.yml --report sarif:{LINT_SARIF_OUT}"])
        _rc, cs, adv = codes(root)
        check(f"S2 宣告帶 detekt-compose-{ver}-all.jar(檔在)→ 不印 A2、A3", not ({"A2", "A3"} & cs), str(adv))
        jar.unlink()
        _rc, cs, adv = codes(root)
        check(f"S2 同一條({ver})、外掛檔不在 → 印 A3", "A3" in cs, str(adv))
        check(f"r1 折入 A3 標成第幾條、不印命令裡的檔名({ver})",
              any(a.startswith("[kt 第 2 條] A3:") for a in adv) and not any(jar.name in a for a in adv), str(adv))
    # ── 代碼審 r1、r2 折入:A3 沿用 detekt 判定的走訪、照 shell 展開、相對路徑對 repo 根、判不了不印、同一條只印一次 ──
    # (r2:直接呼叫函式,不再每例起一個 lint-check 子程序,壓測試耗時;端到端那條上面 S2 已驗)
    import os as _os
    home = Path(tempfile.mkdtemp(prefix="gctl-andci-home-"))
    (home / "p").mkdir()
    (home / "p" / "c.jar").write_bytes(b"x")
    rroot = fresh(build=comp)
    (rroot / "tools").mkdir()
    (rroot / "tools" / "p.jar").write_bytes(b"x")
    saved = {k: _os.environ.get(k) for k in ("HOME", "LUMOS_T_PLUG", "LUMOS_T_UNSET_X")}
    _os.environ["HOME"] = str(home)
    _os.environ["LUMOS_T_PLUG"] = str(home / "p")
    _os.environ.pop("LUMOS_T_UNSET_X", None)
    old_cwd = _os.getcwd()
    try:
        _os.chdir("/")
        tail = " --build-upon-default-config --config c.yml --report sarif:{LINT_SARIF_OUT}"
        base = "detekt --input {LINT_FILES_CSV} --disable-default-rulesets --plugins "
        miss = lambda c: m._android_plugin_missing(c, rroot)  # noqa: E731
        check("r1 折入 A3:$HOME 照 shell 展開,檔在 → 不缺", miss(base + "$HOME/p/c.jar" + tail) is False)
        check("r1 折入 A3:${HOME} 與 ~ 也展開", miss(base + "${HOME}/p/c.jar" + tail) is False and miss(base + "~/p/c.jar" + tail) is False)
        check("r1 折入 A3:其他環境變數照 shell 展開", miss(base + "$LUMOS_T_PLUG/c.jar" + tail) is False)
        check("r1 折入 A3:沒設的環境變數判不了 → 不算缺", miss(base + "$LUMOS_T_UNSET_X/c.jar" + tail) is False)
        check("r1 折入 A3:相對路徑對 repo 根解析(工作目錄在 / 也一樣)", miss(base + "tools/p.jar" + tail) is False)
        check("r1 折入 A3:sh -c 包住也看得到", miss("sh -c '" + base + "$HOME/nope.jar" + tail + "'") is True)
        check("r1 折入 A3:--plugins= 等號寫法與 -p 也認", miss(base.replace("--plugins ", "--plugins=") + "$HOME/n.jar" + tail) is True
              and miss(base.replace("--plugins ", "-p ") + "$HOME/n.jar" + tail) is True)
        check("r2 折入 A3:反引號命令替換判不了 → 不算缺", miss(base + "`echo $HOME/p/c.jar`" + tail) is False)
        check("r2 折入 A3:萬用字元判不了 → 不算缺", miss(base + "tools/*.jar" + tail) is False)
        check("r3 折入 A3:大括號展開判不了 → 不算缺", miss(base + "tools/{p,q}.jar" + tail) is False)
        check("r3 折入 A3:${HOME} 展開後沒有大括號,照判(檔不在 → 缺)", miss(base + "${HOME}/nope.jar" + tail) is True)
    finally:
        _os.chdir(old_cwd)
        for k, v in saved.items():
            if v is None:
                _os.environ.pop(k, None)
            else:
                _os.environ[k] = v
    two = fresh(build=comp, cmds=[det, base + "/nonexist/n1.jar,/nonexist/n2.jar" + tail])
    _rc, _cs, adv = codes(two)
    check("r1 折入 A3:一條命令裡兩支都不在 → 只印一則", sum(" A3:" in a for a in adv) == 1, str(adv))
    root = fresh(build='plugins { id("com.android.application") }\n')
    check("S2 不用 Compose → 不印 A2", "A2" not in codes(root)[1], str(codes(root)[2]))
    root = fresh()
    wf(root, "app/build/intermediates/build.gradle.kts", comp)
    check("S2 build/ 底下的建置檔不算 → 不印 A2", "A2" not in codes(root)[1], str(codes(root)[2]))
    root = fresh(build=None)
    for i in range(200):
        wf(root, f"m{i:03d}/build.gradle.kts", 'plugins { id("com.android.library") }\n')
    wf(root, "z999/build.gradle.kts", comp)
    check("S2 第 201 支(依路徑排序)以後才有 Compose 字樣 → 不算", "A2" not in codes(root)[1], str(codes(root)[2]))
    # 健檢 F 段:同一份 Android 宣告印 A1(另起一則提醒)
    import json as _j
    import shutil as _sh
    src = mkvault()
    repo_root = Path(tempfile.mkdtemp(prefix="gctl-andci-doc-")) / "repo"
    vault = repo_root / "docs" / "proj-knowledge"
    vault.parent.mkdir(parents=True)
    _sh.copytree(src, vault)
    (repo_root / ".git").mkdir()
    (repo_root / ".lumos").mkdir()
    (repo_root / ".lumos" / "lint.json").write_text(_j.dumps({"kt": [det]}), encoding="utf-8")
    (repo_root / "build.gradle.kts").write_text('plugins { id("com.android.application") }\n', encoding="utf-8")
    rd = run(vault, "doctor", "--ci")
    fsec = rd.stdout[rd.stdout.find("[F]"):]
    check("S1 健檢 F 段另起一則「Android 現成檢查有沒有接上」並印 A1",
          "Android 現成檢查有沒有接上" in fsec and "A1:" in fsec, fsec[:1200])
    r = sp.run([_s.executable, GRAPHCTL, "lint-check", "--repo", str(repo_root)], cwd=str(repo_root),
               capture_output=True, text=True, timeout=60)
    check("S1 lint-check 文字輸出另起標題", "Android 現成檢查有沒有接上" in r.stdout and "A1:" in r.stdout, r.stdout[-800:])
    print("  ✓ t_lint_android_ci_advice")
