# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_keeps_existing:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ═══ 標成既有行為的條款(Projects/既有行為測試比兩版清單_計劃)═══
_KEP_RED = "- [S9] 系統應存檔 [test:{}]"


def _kep_git(d, *a):
    r = subprocess.run(["git", "-c", "protocol.file.allow=always", "-c", "user.email=t@t", "-c", "user.name=t", "-C", str(d), *a],
                       capture_output=True, text=True, check=False)
    assert r.returncode == 0, f"git {a}: {r.stderr}"
    return r.stdout.strip()


def _kep_write(d, files):
    for f, t in files.items():
        (Path(d) / f).parent.mkdir(parents=True, exist_ok=True)
        (Path(d) / f).write_text(t, encoding="utf-8")


def _kep_commit(d, msg):
    _kep_git(d, "add", "-A")
    _kep_git(d, "commit", "-qm", msg, "--no-verify")


def _kep_repo(cfg, old):
    """計劃建立前那一版:設定、假 runner(名字含 red 的紅、其他綠)、old 的檔 → (資料夾, 圖譜)。之後的檔與計劃由各測試自己加。"""
    import json as _j
    d = Path(tempfile.mkdtemp(prefix="gctl-kep-")) / "r"
    d.mkdir()
    _kep_git(d, "init", "-q", "-b", "main")
    run_py = ("import sys\nbad = 'red' in sys.argv[1]\nprint('lumos 測試(1 案例)')\nprint('0 passed, 1 failed' if bad else '1 passed, 0 failed')\nsys.exit(bad)\n")
    _kep_write(d, {".lumos/config.json": _j.dumps(cfg).replace("@RUN@", str(d / "run_it.py")), "run_it.py": run_py, "docs/x-knowledge/Projects/.keep": "", **old})
    _kep_commit(d, "old")
    return d, d / "docs" / "x-knowledge"


def _kep_py(root):
    return {"platforms": {"py": {"profile": "python", "root": root, "run_cmd": "python3 @RUN@ {method}"}}, "default_platform": "py"}


def _kep_def(*names):
    return "\n\n".join(f"def {n}():\n    pass" for n in names) + "\n"


def _kep_line(out, *words):
    return next((ln for ln in out.splitlines() if all(w in ln for w in words)), "")


def _kep_low(r):
    """真的走風險低那條路(判成高的話規格閘不驗、離開碼也是 0,斷言會白綠)。"""
    return "計劃風險: 低" in r.stdout


def _kep_rm(*dirs):
    import shutil
    for d in dirs:
        shutil.rmtree(Path(d).parent, ignore_errors=True)


def t_choice_keeps_is_guard():
    """[既有行為測試 S1] 標了既有行為又綁測試的條款,它的測試也守選擇點:S1 沒標、抓不到壞法;S2 標了、抓得到 → 判殺掉、帳上條款是 S2。
    判準來源:計劃預期值表 S1 列。應抓到的錯:照舊跳過標了的條款 → 存活。"""
    roots = []
    try:
        root, fake = _ck_repo(1, {"bravoCase": {"kill": [1]}}, clauses=_CK_CLAUSES.replace("[test:bravoCase]", "[test:bravoCase] [keeps]"))
        roots += [root, fake]
        r = _ck_run(root, fake)
        evs = _ck_gov(root, kind="choice-kill")
        check("S1 判殺掉、條款只有 S2", [(e["verdict"], e["clauses"]) for e in evs] == [("killed", ["Projects/選擇_計劃#S2"])], f"{evs}\n{r.stdout[-800:]}{r.stderr[-500:]}")
    finally:
        _ck_cleanup(*roots)


def t_choice_all_keeps_still_runs():
    """[既有行為測試 S2] 條款全標既有行為又綁了測試:推送前沒有紀錄就擋(缺紀錄)、choice-kill 照跑並記帳;C# 與 Swift 看守的測試。
    判準來源:計劃預期值表 S2 列。應抓到的錯:當成沒有可守的測試 → 只印只能人驗、不擋不跑。"""
    roots = []
    try:
        root, fake = _ck_repo(1, {"alphaCase": {"kill": [1]}}, clauses="- [S1] 當使用者開啟頁面,系統 應 顯示輸入框 [test:alphaCase] [keeps]\n",
                              extra={"docs/.governance-log.jsonl": ""})
        roots += [root, fake]
        p = _ckp_push(root, fake)
        check("S2 還沒跑就推 → 擋、原因是缺紀錄", p.returncode == 1 and "缺紀錄 1 行" in p.stdout and "只能人驗" not in p.stdout, p.stdout[-900:])
        r = _ck_run(root, fake)
        check("S2 choice-kill 跑了並記一筆殺掉", [e["verdict"] for e in _ck_gov(root, kind="choice-kill")] == ["killed"], r.stdout[-800:] + r.stderr[-500:])
        cs_src, cs_hits = _cs_cmp(1)
        cfake = _cs_fake_sg({cs_src: cs_hits})
        croot = _cs_repo({_CS_MAIN: cs_src}, config=_CS_BOTH, clauses="- [S1] 當沒有結果,系統 應 顯示空狀態 [test:api:bravoCase] [keeps]\n")
        roots += [croot, cfake]
        guard, _blobs = _cs_guard(croot, cfake)
        check("S2 C# 的同一種條款也算守的測試", [(t["plat"], t["name"]) for t in guard["tests"]] == [("api", "bravoCase")], str(guard["tests"]))
        sbin = _sw_bin()
        sroot = _sw_repo(clauses="- [S1] 當使用者開啟頁面,系統 應 顯示輸入框 [test:alphaCase] [keeps]\n")
        roots += [sroot, sbin]
        guard, _blobs = _cs_guard(sroot, sbin, langs=("swift",))
        check("S2 Swift 的同一種條款也算守的測試", [t["name"] for t in guard["tests"]] == ["alphaCase"], str(guard["tests"]))
    finally:
        _ck_cleanup(*roots)


def t_choice_layer_accepts_keeps():
    """[既有行為測試 S3] 存活判成第 3 層、引標了既有行為的條款 → 收下;每一個教人怎麼處置的地方都講另開一條不標的條款,不叫人把新測試綁到那一條
    (choice-points 的〈要人處理的〉與草擬、推送前、整條放行)。判準來源:計劃預期值表 S3 列。
    應抓到的錯:拒收;照一般條款叫人綁到那一條(規格閘會因為測試不是早就有而擋)。"""
    roots = []
    try:
        clause = "- [S1] 當使用者開啟頁面,系統 應 顯示輸入框 [test:alphaCase] [keeps]\n"
        root, fake = _ck_repo(1, {}, clauses=clause)
        roots += [root, fake]
        _ck_run(root, fake)
        t = _ckl_cmd(root, fake, "--template", "--diff", "main..HEAD")
        rec = _ckl_cmd(root, fake, str(_ckl_write(root, _ckl_ans(1, {1: 3}))), "--list", _ckl_lid(t))
        docs = list(_cklm_judgments(root).values())
        check("S3 收下、存進判讀檔", rec.returncode == 0 and [d["layer"] for d in docs] == [3], f"{rec.stderr[-500:]} {docs}")
        cp, at = _ckc_points(root, fake)
        check("S3 choice-points 那行印第 3 層", "第 3 層" in at.get(_ck_loc(1), ""), str(at))
        head = _kep_line(cp.stdout, "條款 Projects/選擇_計劃#S1(")
        check("S3 那一組標明是既有行為、處置講另開一條", "既有行為" in head and _kep_line(cp.stdout, "→ 這一條標了既有行為", "另開一條", "choice-kill --only"), cp.stdout[-2500:])
        check("S3 整份輸出沒有叫人綁到那一條", "綁到這一條" not in cp.stdout and "在 S1 那一行加上" not in cp.stdout, cp.stdout[-2500:])
        _ckcc_commit(root, msg="帳與判讀")
        p = _ckp_push(root, fake)
        check("S3 推送前照第 3 層擋、那一組標既有行為、處置講另開一條", p.returncode == 1 and "存活·第3層" in p.stdout and _kep_line(p.stdout, "#S1(", "既有行為")
              and "另開一條" in p.stdout, p.stdout[-2500:])
        w = _cpl_waive(root, fake, "choice-clause:Projects/選擇_計劃#S1", _CPL_NOTE, "--diff", "main..HEAD")
        check("S3 整條放行 → 擋,講另開一條或逐行放行", w.returncode == 2 and "另開一條" in w.stderr and "綁到這一條" not in w.stderr, w.stdout + w.stderr)
        g = _sub_sr(root, fake, "--point", _ck_loc(1), "--parent", "none", clause=_sub_clause_n(1))
        check("S3 寫回指令照第 3 層擋,講另開一條、不叫人綁到那一條", g.returncode == 2 and "第 3 層" in g.stderr and "另開一條不標 [keeps]" in g.stderr
              and "在那條條款補" not in g.stderr, g.stdout[-600:] + g.stderr[-600:])
    finally:
        _ck_cleanup(*roots)


def t_keeps_existed_low_passes():
    """[既有行為測試 S4] 測試在計劃建立前就有 → 規格閘往下走:C# 綁「類別.方法」、Jest 名字帶星號與引號而且平台資料夾帶方括號、
    計劃在合併提交裡才加入而測試只在被併進來那一側。判準來源:計劃預期值表 S4 列。
    應抓到的錯:只看第一個上一版、git log 不看合併提交、方括號沒跳脫、沒拆出方法段。"""
    dirs = []
    try:
        d, kg = _kep_repo({"test_profile": "csharp-xunit"},
                          {"t/OrderTests.cs": "public class OrderTests {\n [Fact] public void Total_ok() {}\n [Fact] public void 計算總額() {}\n}\n"})
        dirs.append(d)
        _kep_write(d, {"t/NewTests.cs": "public class NewTests { [Fact] public void Brand_new() {} }\n"})
        _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:OrderTests.Total_ok] [keeps]", "- [S2] 系統應記帳 [test:OrderTests.計算總額] [keeps]", _KEP_RED.format("NewTests.Brand_new")])
        _kep_commit(d, "plan")
        r = run(kg, "spec-gate", "Projects/甲_計劃", "--no-run")
        check("S4 C# 類別.方法 → 往下走", _kep_low(r) and r.returncode == 0 and "沒驗" not in r.stdout, r.stdout[-700:])

        d, kg = _kep_repo({"platforms": {"web": {"profile": "node-jest", "root": "a[b]"}}, "default_platform": "web"},
                          {"a[b]/x.test.js": "test('a * b', () => {});\ntest('don\\'t pay', () => {});\n"})
        dirs.append(d)
        _kep_write(d, {"a[b]/y.test.js": "test('brand new', () => {});\n"})
        _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:a * b] [keeps]", "- [S2] 系統應記帳 [test:don't pay] [keeps]", _KEP_RED.format("brand new")])
        _kep_commit(d, "plan")
        r = run(kg, "spec-gate", "Projects/甲_計劃", "--no-run")
        check("S4 Jest 星號、引號、方括號資料夾 → 往下走", _kep_low(r) and r.returncode == 0 and "沒驗" not in r.stdout, r.stdout[-700:])

        d, kg = _kep_repo(_kep_py("tests"), {"tests/test_a.py": _kep_def("test_old")})
        dirs.append(d)
        _kep_git(d, "checkout", "-qb", "side")
        _kep_write(d, {"tests/test_side.py": _kep_def("test_side")})
        _kep_commit(d, "side")
        _kep_git(d, "checkout", "-q", "main")
        _kep_write(d, {"tests/test_m.py": _kep_def("test_red_new")})
        _kep_commit(d, "main")
        _kep_git(d, "merge", "-q", "--no-ff", "--no-commit", "side")
        _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:test_side] [keeps]", _KEP_RED.format("test_red_new")])
        _kep_commit(d, "merge with plan")
        check("S4 前置:計劃是合併提交加入的", len(_kep_git(d, "rev-list", "--parents", "-n1", "HEAD").split()) == 3)
        r = run(kg, "spec-gate", "Projects/甲_計劃", "--no-run")
        check("S4 合併提交裡加入、測試只在被併進來那一側 → 往下走", _kep_low(r) and r.returncode == 0 and "沒驗" not in r.stdout, r.stdout[-700:])
    finally:
        _kep_rm(*dirs)


def t_keeps_absent_low_blocks():
    """[既有行為測試 S5] 名字在計劃建立前只出現在筆記、治理帳、別的副檔名的檔,或只在隔壁名字相似的資料夾 → 擋、不留放行紀錄、講三條出路。
    判準來源:計劃預期值表 S5 列。應抓到的錯:照舊找整棵樹的字而放行;方括號當萬用字元、把隔壁資料夾一起找。"""
    dirs = []
    try:
        d, kg = _kep_repo(_kep_py("tests"), {"tests/test_a.py": _kep_def("test_old"), "docs/n.md": "test_note\n", "governance/l.jsonl": "test_note\n",
                                             "tests/readme.txt": "test_note\n", "src/other.py": "# test_note\n"})
        dirs.append(d)
        _kep_write(d, {"tests/test_b.py": _kep_def("test_note", "test_never", "test_red_new")})
        _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:test_note] [keeps]", "- [S2] 系統應記帳 [test:test_never] [keeps]",
                            "- [S3] 系統應列印 [test:test_old] [keeps]", _KEP_RED.format("test_red_new")])
        _kep_commit(d, "plan")
        r = run(kg, "spec-gate", "Projects/甲_計劃")
        ln = _kep_line(r.stdout, "建立前", "S1 test_note")
        check("S5 只在筆記與帳裡出現過、從沒出現過 → 擋並點名,早就有的不點名", r.returncode == 1 and "S2 test_never" in ln and "test_old" not in ln, r.stdout[-900:])
        check("S5 講三條出路:別標、plan_risk: high、靠人驗", all(w in r.stdout for w in ("別標", "plan_risk: high", "[manual:")), r.stdout[-900:])
        check("S5 沒有放行紀錄", _sg_records(kg) == [], str(_sg_records(kg)))

        for mine, near in (("a[b]", "ab"), ("c*d", "cxd"), ("e?f", "exf")):
            d, kg = _kep_repo({"platforms": {"web": {"profile": "node-jest", "root": mine}}, "default_platform": "web"},
                              {f"{near}/x.test.js": "test('it\\'s new', () => {});\n", f"{mine}/z.test.js": "test('old one', () => {});\n"})
            dirs.append(d)
            _kep_write(d, {f"{mine}/y.test.js": "test('it\\'s new', () => {});\ntest('red new', () => {});\n"})
            _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:it's new] [keeps]", "- [S2] 系統應記帳 [test:old one] [keeps]", _KEP_RED.format("red new")])
            _kep_commit(d, "plan")
            r = run(kg, "spec-gate", "Projects/甲_計劃", "--no-run")
            ln = _kep_line(r.stdout, "建立前")
            check(f"S5 平台資料夾 {mine},只有隔壁 {near} 有同名的 → 擋;自己資料夾裡早就有的不點名", r.returncode == 1 and "S1 it's new" in ln and "old one" not in ln, r.stdout[-900:])

        # 字串標題的名字帶點號:整個名字就是測試名,只有後半截的字早就出現過不算(C# 的「類別.方法」才拆,見 S4)
        d, kg = _kep_repo({"platforms": {"web": {"profile": "node-jest", "root": "web"}}, "default_platform": "web"},
                          {"web/x.test.js": "const total = 0;\ntest('cart.count', () => {});\n"})
        dirs.append(d)
        _kep_write(d, {"web/y.test.js": "test('cart.total', () => {});\ntest('red new', () => {});\n"})
        _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:cart.total] [keeps]", "- [S2] 系統應記帳 [test:cart.count] [keeps]", _KEP_RED.format("red new")])
        _kep_commit(d, "plan")
        r = run(kg, "spec-gate", "Projects/甲_計劃", "--no-run")
        ln = _kep_line(r.stdout, "建立前")
        check("S5 Jest 名字帶點號,舊版本只有後半截的字 → 擋;整個名字早就有的不點名", r.returncode == 1 and "S1 cart.total" in ln and "cart.count" not in ln, r.stdout[-900:])

        d, kg = _kep_repo(_kep_py("tests"), {"tests/test_a.py": _kep_def("test_old")})
        dirs.append(d)
        plan = _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:test_late] [keeps]", _KEP_RED.format("test_red_new")])
        body = plan.read_text(encoding="utf-8")
        _kep_commit(d, "plan")
        plan.unlink()
        _kep_write(d, {"tests/test_b.py": _kep_def("test_late", "test_red_new")})
        _kep_commit(d, "drop plan, add test")
        plan.write_text(body, encoding="utf-8")
        _kep_commit(d, "plan again")
        r = run(kg, "spec-gate", "Projects/甲_計劃", "--no-run")
        check("S5 計劃刪掉再加回來,測試是中間寫的 → 照第一次提交算,擋", r.returncode == 1 and "S1 test_late" in _kep_line(r.stdout, "建立前"), r.stdout[-900:])

        d = Path(tempfile.mkdtemp(prefix="gctl-kep-")) / "r"
        dirs.append(d)
        d.mkdir()
        _kep_git(d, "init", "-q")
        import json as _j
        _kep_write(d, {".lumos/config.json": _j.dumps(_kep_py("tests")), "tests/test_a.py": _kep_def("test_a", "test_red_new")})
        kg = d / "docs" / "x-knowledge"
        (kg / "Projects").mkdir(parents=True)
        _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:test_a] [keeps]", _KEP_RED.format("test_red_new")])
        r = run(kg, "spec-gate", "Projects/甲_計劃", "--no-run")
        check("S5 一個提交都沒有 → 擋、叫人先提交計劃,並全部列出", r.returncode == 1 and "先提交計劃" in r.stdout and "S1 test_a" in _kep_line(r.stdout, "已提交的樹裡沒有"), r.stdout[-900:])

        # 找得到的那支跟找不到的在不同平台:各照自己的平台根找
        d, kg = _kep_repo({"platforms": {n: {"profile": "python", "root": n} for n in ("one", "two")}, "default_platform": "one"},
                          {"one/test_a.py": _kep_def("test_x"), "two/test_a.py": _kep_def("test_y")})
        dirs.append(d)
        _kep_write(d, {"two/test_b.py": _kep_def("test_x", "test_red_new")})
        _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:two:test_x] [keeps]", _KEP_RED.format("two:test_red_new")])
        _kep_commit(d, "plan")
        r = run(kg, "spec-gate", "Projects/甲_計劃", "--no-run")
        check("S5 名字只在另一個平台有過 → 擋", r.returncode == 1 and "S1 test_x" in _kep_line(r.stdout, "建立前"), r.stdout[-900:])
    finally:
        _kep_rm(*dirs)


def t_keeps_unverified_low_blocks():
    """[既有行為測試 S6] 這次沒驗成:只抓一個提交的複製品;找第一次提交、列上一版、找測試、列子模組各失敗一次;找測試逾時一次 → 都擋、講哪一步與怎麼辦,
    不講成當時沒有、不叫人先提交計劃;逾時之後剩下的不再問。判準來源:計劃預期值表 S6 列。
    應抓到的錯:git 失敗當成沒進歷史或找不到、淺複製當成計劃前是空的。"""
    import contextlib
    import io
    import shutil
    d = tmp = None
    try:
        d, kg = _kep_repo(_kep_py("tests"), {"tests/test_a.py": _kep_def("test_old", "test_old2")})
        _kep_write(d, {"tests/test_b.py": _kep_def("test_fresh", "test_red_new")})
        _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:test_old] [keeps]", "- [S2] 系統應記帳 [test:test_old2] [keeps]", _KEP_RED.format("test_red_new")])
        _sg_plan2(kg, "乙", ["- [S1] 系統應回 200 [test:test_fresh] [keeps]", _KEP_RED.format("test_red_new")])
        _kep_commit(d, "plan")
        bad_words = ("建立前的提交樹裡不存在", "先提交計劃")
        sh = d.parent / "shallow"
        _kep_git(d.parent, "clone", "-q", "--depth", "1", d.as_uri(), str(sh))
        r = run(sh / "docs" / "x-knowledge", "spec-gate", "Projects/甲_計劃", "--no-run")
        check("S6 只抓一個提交 → 擋、講歷史沒抓全與補抓指令", r.returncode == 1 and "S1 test_old" in _kep_line(r.stdout, "這次沒驗成")
              and "git fetch --unshallow" in r.stdout and not any(w in r.stdout for w in bad_words), r.stdout[-900:])

        tmp = Path(tempfile.mkdtemp(prefix="gctl-kepg-"))
        real = shutil.which("git")
        (tmp / "git").write_text(f'#!/bin/sh\ncase " $* " in *"$KEP_BAD"*) if [ -n "$KEP_SLEEP" ]; then echo x >> "$KEP_SLEEP"; exec sleep 30; fi; echo boom >&2; exit 128;; esac\n'
                                 f'exec {real} "$@"\n', encoding="utf-8")
        (tmp / "git").chmod(0o755)
        path = str(tmp) + _os_mod.pathsep + _os_mod.environ.get("PATH", "")
        for label, plan, pat, word, rows in (("找計劃第一次提交", "甲", " --diff-filter=A ", "找這份計劃第一次提交", 2), ("列上一版", "甲", " rev-list --parents ", "列上一版", 2),
                                             ("找測試", "甲", " grep -w -F -q ", "找測試", 2), ("列子模組", "乙", " ls-tree -r -z ", "列子模組", 1),
                                             ("問歷史抓全了沒", "乙", " --is-shallow-repository ", "歷史抓全", 1)):
            r = subprocess.run([sys.executable, GRAPHCTL, "--vault", str(kg), "spec-gate", f"Projects/{plan}_計劃", "--no-run"], capture_output=True, text=True,
                               check=False, env=dict(_os_mod.environ, PATH=path, KEP_BAD=pat))
            ln = _kep_line(r.stdout, "這次沒驗成")
            check(f"S6 {label}的 git 失敗 → 擋、講是哪一步、叫人重跑", r.returncode == 1 and word in ln and ln.count("test_") == rows and "重跑" in r.stdout
                  and not any(w in r.stdout for w in bad_words), r.stdout[-900:])

        m = _load_lumos_inproc()
        cnt = tmp / "calls"
        old, o_env, o_cwd = m._NS_TR_GREP_CAP, dict(_os_mod.environ), _os_mod.getcwd()
        out = io.StringIO()
        try:
            m._NS_TR_GREP_CAP = 0.6
            _os_mod.environ.update(PATH=path, KEP_BAD=" grep -w -F -q ", KEP_SLEEP=str(cnt))
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                rc = m.cmd_spec_gate(m.Env(kg), "Projects/甲_計劃", no_run=True)
        finally:
            m._NS_TR_GREP_CAP = old
            _os_mod.chdir(o_cwd)
            _os_mod.environ.clear()
            _os_mod.environ.update(o_env)
        ln = _kep_line(out.getvalue(), "這次沒驗成")
        check("S6 找測試的 git 逾時 → 擋、兩條都算沒驗成、只問過一次", rc == 1 and "超過" in ln and "S1 test_old" in ln and "S2 test_old2" in ln
              and cnt.read_text().count("x") == 1 and not any(w in out.getvalue() for w in bad_words), out.getvalue()[-900:])
    finally:
        _kep_rm(*([d] if d else []))
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)


def t_keeps_uncheckable_low_warns():
    """[既有行為測試 S7] 使用者做什麼都驗不了的三種:平台根跟子模組有關(根就是子模組、根是整個 repo 而裡面有子模組)、平台根在隔壁 repo、
    平台根在沒登記的內層 repo → 印沒驗與條款編號、照舊往下跑測試放行。判準來源:計劃預期值表 S7 列。
    應抓到的錯:講成當時沒有而擋;內層 repo 沒認出來。"""
    dirs = []
    try:
        base = Path(tempfile.mkdtemp(prefix="gctl-kep-")) / "sub"
        base.mkdir()
        dirs.append(base)
        _kep_git(base, "init", "-q", "-b", "main")
        _kep_write(base, {"test_s.py": _kep_def("test_in_sub", "test_red_sub")})
        _kep_commit(base, "s")
        for label, root, kind in (("平台根是子模組", "mod", "sub"), ("平台根是整個 repo、裡面有子模組", ".", "sub"),
                                  ("平台根在隔壁 repo", "../side", "side"), ("平台根在沒登記的內層 repo", "inner/tests", "inner")):
            cfg = _kep_py(root)
            d, kg = _kep_repo(cfg, {".gitignore": "inner/\n"})
            dirs.append(d)
            if kind == "sub":
                _kep_git(d, "submodule", "add", "-q", str(base), "mod")
                _kep_commit(d, "sub")
            else:
                other = d.parent / "side" if kind == "side" else d / "inner"
                _kep_git(d.parent, "clone", "-q", str(base), str(other))
                if kind == "inner":
                    _kep_write(other, {"tests/test_s.py": (other / "test_s.py").read_text(encoding="utf-8")})
            _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:test_in_sub] [keeps]", _KEP_RED.format("test_red_sub")])
            _kep_commit(d, "plan")
            # 子模組在工作目錄被拿掉登記的樣子不在這裡:看的是計劃第一次提交那一版的樹
            r = run(kg, "spec-gate", "Projects/甲_計劃")
            check(f"S7 {label} → 印沒驗與條款編號、放行", r.returncode == 0 and "S1 test_in_sub" in _kep_line(r.stdout, "沒驗") and "PASS(風險低)" in r.stdout,
                  r.stdout[-900:] + r.stderr[-300:])
            if kind == "side":      # 驗不了排在沒驗成前面:歷史補抓了也一樣驗不了
                sh = d.parent / "shallow"
                _kep_git(d.parent, "clone", "-q", "--depth", "1", d.as_uri(), str(sh))
                r = run(sh / "docs" / "x-knowledge", "spec-gate", "Projects/甲_計劃", "--no-run")
                check("S7 平台根在隔壁 repo、歷史也沒抓全 → 算驗不了、不擋", r.returncode == 0 and "S1 test_in_sub" in _kep_line(r.stdout, "沒驗"), r.stdout[-900:])
        m = _load_lumos_inproc()
        for root, want in (("mod", True), ("mod/tests", True), (".", True), ("mo", False), ("mod2", False), ("a", True), ("a/bc", False)):
            got = m._root_on_gitlink("/r", "/r/" + root, ["mod", "a/b"])
            check(f"S7 平台根 {root} 跟子模組 mod、a/b {'有' if want else '沒有'}關係", got is want, str(got))
    finally:
        _kep_rm(*dirs)


def t_keeps_high_only_reminds():
    """[既有行為測試 S8] 風險高的計劃:標了既有行為而當時沒有、或計劃還沒提交 → 只印提醒與條款編號,離開碼 0,帶不帶 --no-run 都一樣;早就有的不印。
    判準來源:計劃預期值表 S8 列。應抓到的錯:不印、擋下、把早就有的也點名。"""
    d = None
    try:
        d, kg = _kep_repo(_kep_py("tests"), {"tests/test_a.py": _kep_def("test_old"), "docs/n.md": "test_note\n"})
        _kep_write(d, {"tests/test_b.py": _kep_def("test_note", "test_red_new")})
        text = _hre_text(clauses=["## 驗收條款", "", "- [S1] 當單筆消費滿 1000 元,系統應折扣一成 [test:test_red_new]", "- [S2] 當顧客查詢訂單,系統應照舊顯示 [keeps] [test:test_note]",
                                  "- [S3] 當收銀員打開結帳畫面,系統應顯示折扣列 [manual:人工打開畫面看折扣列]", "- [S4] 當顧客列印,系統應照舊出單 [keeps] [test:test_old]"])
        body = "---\ntype: project\nstatus: doing\n---\n" + text + _SG_ROLLBACK
        _kep_write(kg, {"Projects/甲_計劃.md": body})
        _kep_commit(d, "plan")
        _kep_write(kg, {"Projects/乙_計劃.md": body})
        for args in (("--no-run",), ()):
            r = run(kg, "spec-gate", "Projects/甲_計劃", *args)
            ln = _kep_line(r.stdout, "S2 test_note")
            check(f"S8 {args or '真的跑'}:離開碼 0、提醒當時沒有、早就有的不點名", r.returncode == 0 and "建立前" in ln and "拿掉" in r.stdout and "test_old" not in ln and "✗" not in ln,
                  r.stdout[-1200:])
            r = run(kg, "spec-gate", "Projects/乙_計劃", *args)
            ln = _kep_line(r.stdout, "提交", "S2")
            check(f"S8 {args or '真的跑'}:還沒提交 → 離開碼 0、提醒先提交才驗得了", r.returncode == 0 and "還沒進 git 歷史" in ln and "S4" in ln, r.stdout[-1200:])
        sh = d.parent / "shallow"
        _kep_git(d.parent, "clone", "-q", "--depth", "1", d.as_uri(), str(sh))
        r = run(sh / "docs" / "x-knowledge", "spec-gate", "Projects/甲_計劃", "--no-run")
        check("S8 歷史沒抓全 → 離開碼 0、提醒這次沒驗成", r.returncode == 0 and "S4 test_old" in _kep_line(r.stdout, "這次沒驗成", "git fetch --unshallow"), r.stdout[-1200:])
        side = d.parent / "tests2"
        _kep_write(side, {"test_a.py": _kep_def("test_note", "test_old", "test_red_new")})
        cfg = d / ".lumos" / "config.json"
        cfg.write_text(cfg.read_text(encoding="utf-8").replace('"root": "tests"', '"root": "../tests2"'), encoding="utf-8")
        r = run(kg, "spec-gate", "Projects/甲_計劃", "--no-run")
        check("S8 平台根在 repo 外 → 離開碼 0、提醒驗不了", r.returncode == 0 and "S2 test_note" in _kep_line(r.stdout, "驗不了", "repo 外面"), r.stdout[-1200:])
    finally:
        _kep_rm(*([d] if d else []))
