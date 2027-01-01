# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_choice_checked:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821


# ═══ 改到的判斷沒查成就不算通過(Projects/選擇點沒查成就不放行_計劃)═══
def _ckd_guard_names(root):
    """行程內問「守的測試」與「要求哪些語言」→ (測試名集合, 要求的語言)。"""
    m = _load_lumos_inproc()
    at = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, check=True).stdout.strip()
    rng = subprocess.run(["git", "merge-base", "main", "HEAD"], cwd=root, capture_output=True, text=True, check=True).stdout.strip()
    req = m._choice_requirement_langs(Path(root), rng, at)[0]
    got, why = m._choice_guard(Path(root), rng, at)
    return ({t["name"] for t in got["tests"]} if got else why), req


def t_choice_reads_pushed_version_not_workdir():
    """守的測試清單與平台宣告照被推送的那一版算,工作目錄沒提交的改動不影響。判準來源:協調者條件 8、計劃〈範圍〉宣告與測試清單。
    翻紅釘:改回讀工作目錄 → 兩條都紅。"""
    import json as _j
    since = _os_mod.environ.get("LUMOS_CHOICE_SINCE")
    _os_mod.environ["LUMOS_CHOICE_SINCE"] = "2000-01-01"
    root, fake = _ck_repo(1, {})
    try:
        names, req = _ckd_guard_names(root)
        check("★對照★ 工作目錄跟被推版本一樣 → 兩支守的測試、要求 Kotlin", names == {"alphaCase", "bravoCase"} and req == ("kotlin",), f"{names} {req}")
        tf = Path(root) / "app/src/test/java/x/VmTest.kt"
        full = tf.read_text(encoding="utf-8")
        tf.write_text(full.replace("    @Test fun bravoCase() {}\n", ""), encoding="utf-8")
        subprocess.run(["git", "commit", "-qam", "拿掉一支測試"], cwd=root, check=True, capture_output=True)
        tf.write_text(full, encoding="utf-8")
        names, _req = _ckd_guard_names(root)
        check("被推版本沒有、只在工作目錄的測試不算守的測試", names == {"alphaCase"}, str(names))
        (Path(root) / ".lumos/config.json").write_text(_j.dumps({"test_profile": "python-pytest"}), encoding="utf-8")
        names, req = _ckd_guard_names(root)
        check("工作目錄沒提交的平台宣告不影響要不要求,也不影響找到哪些守的測試", req == ("kotlin",) and names == {"alphaCase"}, f"{req} {names}")
    finally:
        _ck_cleanup(root, fake)
        _os_mod.environ.pop("LUMOS_CHOICE_SINCE", None)
        if since is not None:
            _os_mod.environ["LUMOS_CHOICE_SINCE"] = since


def t_tty_override_only_in_test_runner():
    """指定控制終端的設定只有測試執行器認;別處執行時開的是真的 /dev/tty。判準來源:協調者條件 8、計劃〈範圍〉測試用設定。
    翻紅釘:_confirm_tty_open 直接讀環境變數 → 執行器外那條紅。"""
    import pty
    mfd, sfd = pty.openpty()
    outside = tempfile.mkdtemp(prefix="plain-tmp-")
    code = ("import importlib.machinery as M,importlib.util as U,os,sys\n"
            "l=M.SourceFileLoader('lm',sys.argv[1]);m=U.module_from_spec(U.spec_from_loader('lm',l));l.exec_module(m)\n"
            "fd=m._confirm_tty_open();print('none' if fd is None else os.ttyname(fd))\n")
    try:
        name = _os_mod.ttyname(sfd)

        def ask(**kw):
            r = subprocess.run([sys.executable, "-c", code, GRAPHCTL], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                               env={**_os_mod.environ, "LUMOS_TTY": name, "PYTHONDONTWRITEBYTECODE": "1", **kw}, start_new_session=True, timeout=60)
            return (r.stdout.strip().splitlines() or [r.stderr[-300:]])[-1]
        check("★對照★ 測試執行器裡 → 開指定的那個", ask() == name, ask())
        got = ask(TMPDIR=outside, HOME=outside)
        check("執行器外 → 不認指定的終端", got == "none", got)
    finally:
        _os_mod.close(mfd)
        _os_mod.close(sfd)
        shutil.rmtree(outside, ignore_errors=True)


_CKD_CLOUD = ("CI", "GITHUB_ACTIONS")     # 雲端變數:只准 _in_ci 讀(Projects/檢查變鬆要講出來_計劃 範圍 5)


def _ckd_reg(m):
    """登記表 → _ckd_env_scan 要的三份名單(測試用, 其他登記過的, 旋鈕)。"""
    test_only, knobs = set(m._ENV_TEST_ONLY), set(getattr(m, "_ENV_KNOB", ()))
    return test_only, (set(m._ENV_USER) | set(m._ENV_SKIP_ONCE) | set(m._ENV_INTERNAL) | set(m._ENV_NOT_SETTING) | knobs) - test_only, knobs


def _ckd_head():
    """主程式開頭那一段(含登記表與判斷雲端的那一支):種壞的案例只掃這段,整支剖一次要十幾秒,掃法是同一支。"""
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    return src[:src.index("def _sp_run_text(")]


_CKD_MAIN = {}


def _ckd_main_scan():
    """掃整支主程式,同一個程序只掃一次 → (違規清單, {環境設定名: 讀它的函式集合})。"""
    if not _CKD_MAIN:
        sites = {}
        _CKD_MAIN["got"] = (_ckd_env_scan(Path(GRAPHCTL).read_text(encoding="utf-8"), _ckd_reg(_load_lumos_inproc()), sites=sites), sites)
    return _CKD_MAIN["got"]


def _ckd_env_scan(text, reg, where="lumos", sites=None):
    """掃一份原始碼 → 違規清單(名字或位置)。reg=(測試用, 其他登記過的, 旋鈕;見 _ckd_reg)。
    sites 給一個 dict 就順便填 {環境設定名: 讀它的函式集合}(大寫常數指到的名字也算)。
    ①沒登記的 LUMOS_ 名字 ②測試用的名字被直接讀 ③在列名以外的函式用變數名讀環境(大寫常數要指到登記過的名字)
    ④在列名以外的函式把整份環境拿去用(取別名、複製、展開):那之後讀了哪個名字就看不到了。做法同 ESLint 的 no-process-env:
    整份環境一律不准碰,只放行認得的單一名字讀法。掛鉤裡(bash 或 Python)出現測試用的名字就算違規,不分寫法。
    ⑤旋鈕只准 _impact_knob 讀 ⑥雲端變數只准 _in_ci 讀,掛鉤裡一律不准讀(Projects/檢查變鬆要講出來_計劃 範圍 1、5)。"""
    import ast
    test_only, others, knobs = reg
    bad = [f"{where}: {n} 沒登記" for n in sorted(set(re.findall(r"LUMOS_[A-Z0-9_]+", text)) - set(test_only) - set(others))]
    if where != "lumos":
        names = set(re.findall(r"LUMOS_[A-Z0-9_]+", text))
        bad += [f"{where}: 掛鉤裡用了測試用的 {n}" for n in sorted(names & set(test_only))]
        bad += [f"{where}: 掛鉤裡直接讀旋鈕 {n}" for n in sorted(names & set(knobs))]
        alt = "|".join(_CKD_CLOUD)
        return bad + [f"{where}: 掛鉤裡直接讀雲端變數 {n}" for n in sorted({a or b for a, b in re.findall(
            rf"\$\{{?({alt})\b|(?:environ|getenv)[^\n]{{0,20}}[\"']({alt})[\"']", text)})]
    tree = ast.parse(text)
    consts = {t.id: x.value.value for x in tree.body if isinstance(x, ast.Assign) and isinstance(x.value, ast.Constant) and isinstance(x.value.value, str)
              for t in x.targets if isinstance(t, ast.Name)}

    def is_env(n):
        return isinstance(n, ast.Attribute) and n.attr == "environ" or isinstance(n, ast.Name) and n.id == "environ"

    def walk(node, fn, known=False):
        """known:這個節點的上一層是認得的單一名字讀法,底下那個 environ 不算整份拿去用。"""
        for ch in ast.iter_child_nodes(node):
            inner = (ch.name if fn == "<模組>" else f"{fn}.{ch.name}") if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) else fn
            key, env = None, None
            if isinstance(ch, ast.Call) and isinstance(ch.func, (ast.Attribute, ast.Name)) and ch.args:
                if isinstance(ch.func, ast.Attribute) and ch.func.attr in ("get", "setdefault", "pop") and is_env(ch.func.value):
                    key, env = ch.args[0], ch.func.value
                elif (ch.func.attr if isinstance(ch.func, ast.Attribute) else ch.func.id) == "getenv":
                    key = ch.args[0]
            elif isinstance(ch, ast.Subscript) and is_env(ch.value):
                key, env = ch.slice, ch.value
            elif isinstance(ch, ast.Compare) and len(ch.ops) == 1 and isinstance(ch.ops[0], (ast.In, ast.NotIn)) and is_env(ch.comparators[0]):
                key, env = ch.left, ch.comparators[0]
            if env is not None:
                seen.add(id(env))
            if is_env(ch) and id(ch) not in seen and fn not in _CKD_ENV_WHOLE:
                bad.append(f"第 {ch.lineno} 行({fn})把整份環境拿去用")
            if key is not None:
                name = key.value if isinstance(key, ast.Constant) else consts.get(key.id) if isinstance(key, ast.Name) else None
                if name is not None and sites is not None:
                    sites.setdefault(name, set()).add(fn)
                if name in test_only:
                    bad.append(f"第 {ch.lineno} 行直接讀測試用的 {name}")
                elif name in knobs:
                    bad.append(f"第 {ch.lineno} 行({fn})直接讀旋鈕 {name}")
                elif name in _CKD_CLOUD and fn != "_in_ci":
                    bad.append(f"第 {ch.lineno} 行({fn})直接讀雲端變數 {name}")
                elif name is None and fn not in _CKD_ENV_BY_VAR:
                    bad.append(f"第 {ch.lineno} 行({fn})用變數名讀環境")
            walk(ch, inner)
    seen = set()
    walk(tree, "<模組>")
    return bad


# 可以用變數名讀環境的函式:讀測試用設定的那兩支,與名字全部來自固定表格的
_CKD_ENV_BY_VAR = ("_env_test_only", "_env_test_only_ignored", "_impact_knob", "_env_knobs_set", "_cs_trx_run", "_ledger_drop_inherited", "_TestSlot.__init__", "_TestSlot.close",
                   "_git_entry_env", "_git_hook_env")   # 後兩支:git 入口防護,名字只來自 _GIT_ENTRY_ENV 那張表(下面驗表裡只有 GIT_ 開頭的)
# 可以把整份環境拿去用的函式:組子程序的環境、列 git 的環境變數名,與選擇點分片那幾支(參數可以換掉環境)
_CKD_ENV_WHOLE = ("_ledger_inherited", "_isolated_worktree_sweep", "cmd_bootstrap", "_SsBox.__init__", "_cd_compare", "_git_foreign_env", "cmd_dotnet_sarif", "_lens_git",
                  "_lens_spawn_warmer", "_choice_shard_cpus", "_choice_shard_may_spawn", "_choice_shard_env", "_choice_shard_scrub_env", "_choice_shard_parent.one",
                  "_git_diff_env", "_git_user_env", "_ReviewCoverBox.__init__")   # 後三支:替 git 與使用者的指令組環境,自己不看任何 LUMOS_ 設定


def t_env_names_registered():
    """新的 LUMOS_ 設定沒登記、測試用設定被直接讀、在列名以外用變數名讀環境,都會紅。判準來源:協調者條件 5。
    翻紅釘:三種各在主程式複本加一行 → 各自紅;沒改的不紅。"""
    m = _load_lumos_inproc()
    kinds = {"測試用": set(m._ENV_TEST_ONLY), "使用者可用": set(m._ENV_USER), "旋鈕": set(m._ENV_KNOB), "單次略過": set(m._ENV_SKIP_ONCE),
             "內部傳值": set(m._ENV_INTERNAL), "不是設定": set(m._ENV_NOT_SETTING)}
    names = [n for v in kinds.values() for n in v]
    check("一個名字只登記在一類", len(names) == len(set(names)), str([n for n in names if names.count(n) > 1]))
    since_like = {n for n in names if re.search(r"SINCE|CUTOFF", n)} - kinds["測試用"]
    check("名字像生效日的只准在測試用,審查等級那個是唯一例外", since_like == {"LUMOS_CODELOOP_TIER_MATCH_SINCE"}, str(since_like))
    reg = _ckd_reg(m)
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    got = _ckd_main_scan()[0]
    check("★對照★ 主程式沒有違規", got == [], str(got[:8]))
    check("列名放行的 git 入口防護只碰 GIT_ 開頭的變數,夾帶不了 lumos 的設定", m._GIT_ENTRY_ENV and all(k.startswith("GIT_") for k in (*m._GIT_ENTRY_ENV, *m._GIT_ENTRY_SAVED)),
          str((sorted(m._GIT_ENTRY_ENV), sorted(m._GIT_ENTRY_SAVED))))
    hooks = Path(GRAPHCTL).parent / "hooks"
    got = [b for f in sorted(hooks.rglob("*")) if f.is_file() and "__pycache__" not in f.parts
           for b in _ckd_env_scan(f.read_text(encoding="utf-8", errors="replace"), reg, f.name)]
    check("★對照★ 掛鉤沒有違規", got == [], str(got[:8]))
    used = set(re.findall(r"LUMOS_[A-Z0-9_]+", src)) | {n for f in hooks.rglob("*") if f.is_file() for n in re.findall(r"LUMOS_[A-Z0-9_]+", f.read_text(encoding="utf-8", errors="replace"))}
    body = src.replace(src[src.index("_ENV_TEST_ONLY = {"):src.index("def _kt_under_test_runner")], "")
    check("登記了卻沒有人用的名字要拿掉", not [n for n in names if n not in used or (n not in body and not any(
        n in f.read_text(encoding="utf-8", errors="replace") for f in hooks.rglob("*") if f.is_file()))],
          str([n for n in names if n not in body]))
    head = _ckd_head()
    check("★對照★ 開頭那一段沒有違規", _ckd_env_scan(head, reg) == [], str(_ckd_env_scan(head, reg)[:5]))
    for label, line, want in (("沒登記的生效日", 'os.environ.get("LUMOS_FOO_SINCE")', "LUMOS_FOO_SINCE"),
                              ("直接讀控制終端設定", 'os.environ.get("LUMOS_TTY", "/dev/tty")', "LUMOS_TTY"),
                              ("用變數名讀環境", "os.environ.get(n)", "用變數名讀環境"),
                              ("用中括號讀", 'os.environ["LUMOS_TTY"]', "LUMOS_TTY"),
                              ("用 getenv 讀", 'os.getenv("LUMOS_CHOICE_SINCE")', "LUMOS_CHOICE_SINCE"),
                              ("直接叫 getenv", 'getenv("LUMOS_CHOICE_SINCE")', "LUMOS_CHOICE_SINCE"),
                              ("問在不在環境裡", '"LUMOS_TTY" in os.environ', "LUMOS_TTY"),
                              ("用 pop 讀", 'os.environ.pop("LUMOS_TTY", None)', "LUMOS_TTY"),
                              ("取別名", "[e.get(n) for e in (os.environ,)]", "把整份環境拿去用"),
                              ("轉成字典", 'dict(os.environ).get("LUMOS_TTY")', "把整份環境拿去用"),
                              ("複製一份", 'os.environ.copy()["LUMOS_TTY"]', "把整份環境拿去用"),
                              ("展開", "{**os.environ}.get(n)", "把整份環境拿去用")):
        got = _ckd_env_scan(head + f"\n\ndef _planted(n):\n    return {line}\n", reg)
        check(f"{label} → 紅並指出是哪個", len(got) == 1 and want in got[0], str(got))
    for label, line in (("加大括號", 'x="${LUMOS_TTY:-}"'), ("不加大括號", "x=$LUMOS_CHOICE_SINCE"), ("掛鉤裡的 Python", 'os.environ.get("LUMOS_TTY")')):
        got = _ckd_env_scan(line + "\n", reg, "pre-push")
        check(f"掛鉤裡用測試用設定({label})→ 紅", len(got) == 1 and "掛鉤裡用了測試用的" in got[0], str(got))


def _ckd_outside(code, env=None, **kw):
    """在測試執行器以外的環境(暫存目錄與家目錄都換掉)跑一段讀主程式模組 m 的程式。"""
    out = tempfile.mkdtemp(prefix="plain-tmp-")
    head = ("import importlib.machinery as M,importlib.util as U,os,sys,json\n"
            "l=M.SourceFileLoader('lm',sys.argv[1]);m=U.module_from_spec(U.spec_from_loader('lm',l));l.exec_module(m)\n")
    try:
        return subprocess.run([sys.executable, "-c", head + code, GRAPHCTL], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60,
                              env={**_os_mod.environ, "PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": out, "HOME": out, "USERPROFILE": out, **(env or {})}, **kw)
    finally:
        shutil.rmtree(out, ignore_errors=True)


def t_test_only_env_ignored_outside_runner():
    """登記表上每一個測試用設定,在執行器以外都不生效,而且推送時逐個點名、講新的出路。判準來源:協調者條件 4、Q3。
    翻紅釘:讀法改回直接讀環境 → 第一條紅;執行器判斷只看暫存目錄名字 → 第三條紅。"""
    m = _load_lumos_inproc()
    names = sorted(m._ENV_TEST_ONLY)
    vals = {n: "2099-01-01" for n in names}
    r = _ckd_outside("print(json.dumps([[n, m._env_test_only(n), m._env_test_only(n, 'dflt')] for n in m._ENV_TEST_ONLY]))\n"
                     "print(json.dumps(m._env_test_only_notice('P')))\n"
                     "print(json.dumps([m._choice_since(), m._choice_lang_since('csharp'), m._choice_lang_since('swift'), m._expected_since(),"
                     " m._plan_sources_since(), m._scope_cover_since(), m._kt_sit_spec_since(), m._so_since(), m._es_since()]))", vals)
    lines = r.stdout.splitlines()
    import json as _j
    if len(lines) != 3:
        check("執行器外讀得到結果", False, r.stderr[-400:])
        return
    got, notice, days = (_j.loads(x) for x in lines)
    check("執行器外每一個都回預設值", len(got) == len(names) and all(v is None and d == "dflt" for _n, v, d in got), str(got))
    check("推送時逐個點名已無效", len(notice) == len(names) and all(any(n + ":" in x and "已無效" in x for x in notice) for n in names), str(notice[:3]))
    ch = [x for x in notice if "LUMOS_CHOICE_SINCE" in x]
    check("選擇點的三個講單次略過這條新出路", len(ch) == 3 and all("LUMOS_SKIP_CHOICE=1" in x for x in ch), str(ch))
    check("各道生效日照內建的日期", days == [m._CHOICE_SINCE, m._CHOICE_SINCE_CSHARP, m._CHOICE_SINCE_SWIFT, m._HIGH_RISK_EVIDENCE_SINCE,
                                    m._PLAN_SOURCES_SINCE, m._SCOPE_COVER_SINCE, m._KT_SIT_SPEC_SINCE, m._SO_SINCE, m._ES_SINCE], str(days))
    root = Path(tempfile.mkdtemp(prefix="gctl-run-"))
    try:
        (root / "home").mkdir()
        q = "print(m._kt_under_test_runner(), m._env_test_only('LUMOS_TTY'))"
        r1 = _ckd_outside(q, {"TMPDIR": str(root), "LUMOS_TTY": "x"})
        r2 = _ckd_outside(q, {"TMPDIR": str(root), "HOME": str(root / "home"), "LUMOS_TTY": "x"})
        check("只有暫存目錄名字像、家目錄不在底下 → 不算執行器", r1.stdout.strip() == "False None", r1.stdout + r1.stderr[-200:])
        check("★對照★ 兩個都對得上 → 算", r2.stdout.strip() == "True x", r2.stdout + r2.stderr[-200:])
    finally:
        shutil.rmtree(root, ignore_errors=True)


# ── 推送判定(對帳、沒查成就擋)的共用現場:C#,行程內跑;假語法樹工具照檔案內容回固定命中 ──
def _ckd_git(root, *a, ok=True):
    r = subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, check=False)
    assert r.returncode == 0 or not ok, f"git {a}: {r.stderr}"
    return r.stdout.strip()


def _ckd_put(root, files, msg="改"):
    """把檔寫進工作目錄並提交(值 None=刪掉;bytes 照寫)→ 新的頂端。"""
    for rel, body in files.items():
        p = Path(root) / rel
        if body is None:
            _ckd_git(root, "rm", "-q", "--cached", rel, ok=False)
            p.unlink(missing_ok=True)
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(body if isinstance(body, bytes) else body.encode("utf-8"))
    _ckd_git(root, "add", "-A", "-f")
    _ckd_git(root, "commit", "-qm", msg, "--allow-empty")
    return _ckd_git(root, "rev-parse", "HEAD")


def _ckd_repo(change, base=None, homes=None, **kw):
    """_cs_repo,但家節點管這次動到的每一支程式檔(計劃才會被當成「碰到」);homes 給了就照給的。"""
    if homes is None:
        homes = tuple(sorted(p for p in {**(base or {}), **change} if p.lower().endswith((".cs", ".kt", ".swift"))))
    return _cs_repo(change, base=base, homes=homes or (_CS_MAIN,), **kw)


def _ckd_push(root, fake, rng="main..HEAD", push=None, old=None, site="push", broken="", **kw):
    """行程內跑推送前那一圈 → (結果清單, 印出來的字)。"""
    got, out, err, _f = _cs_run(root, fake, lambda m: m._choice_push_round(Path(root), rng, push, site, old, broken), **kw)
    return got, out + err


def _ckd_src(n=1, tag="k", pad=""):
    """n 行比較的 C# 檔與命中;tag 讓每支檔內容不同(假工具靠內容認檔)。"""
    src = _cs_wrap(pad + "".join(f"        var {tag}{i} = a{i} > b{i};\n" for i in range(1, n + 1)))
    return src, [_choice_hit(src, "CS-1", f"a{i} > b{i}", mv={"A": f"a{i}", "B": f"b{i}"}) for i in range(1, n + 1)]


def _ckd_waive_lines(root, fake, rng="main..HEAD", extra=()):
    """把這段範圍裡要處置的行全部逐行放行並提交(extra 是另外要寫進放行檔的整筆紀錄)。"""
    import json as _j

    def keys(m):
        r = m._choice_compute(Path(root), *_cs_rng(root), None, langs=("csharp",))
        return [f"choice:{x['file']}:{x['fp']}" for x in r["lines"] if x["status"] in ("mutant", "not_unique")]
    ks = _cs_run(root, fake, keys)[0]
    rows = [{"key": k, "rule": "choice-kill", "file": "", "reason": "不適用:這是測試用的放行理由不是需求", "by": "t", "ts": "", "origin": "human", "acked": True} for k in ks]
    _ckd_put(root, {".lumos/lint-waivers.json": _j.dumps({"waivers": [*rows, *extra]}, ensure_ascii=False)}, "放行")
    return ks


def _ckd_file_row(root, rel, origin="human", reason="舊系統的編碼改不了,已經人工看過這支"):
    blob = _ckd_git(root, "rev-parse", f"HEAD:{rel}")
    return {"key": f"choice-file:{rel}:{blob}", "rule": "choice-kill", "file": rel, "reason": reason, "by": "t", "ts": "", "origin": origin, "acked": origin == "human"}


def t_choice_account_unknown_blocks():
    """[沒查成就不放行 S1] 挑行那段漏了一支檔(沒給結果也沒給理由)→ 擋,列出那支檔與「對不出去向」。判準來源:Q3 的完成條件。
    翻紅釘:拿掉收尾的對帳 → 第一條紅。"""
    m = _load_lumos_inproc()
    s1, h1 = _ckd_src(1, "k")
    s2, h2 = _ckd_src(1, "z")
    root = _ckd_repo({"src/App/A.cs": s1, "src/App/B.cs": s2})
    fake = _cs_fake_sg({s1: h1, s2: h2})
    real = m._choice_changed

    def lossy(*a, **kw):
        out, big, sk = real(*a, **kw)
        out.pop("src/App/B.cs", None)
        return out, big, sk
    try:
        _ckd_waive_lines(root, fake)
        got, out = _ckd_push(root, fake)
        check("S1 ★對照★ 兩支都挑到、都處置過 → 不擋", got == [], f"{got}\n{out}")
        got, out = _ckd_push(root, fake, patch={"_choice_changed": lossy})
        txt = "\n".join(got)
        check("S1 有一支沒有交代 → 擋,列出它與「對不出去向」", len(got) == 1 and "對不出去向" in txt and "src/App/B.cs" in txt and "src/App/A.cs" not in txt, f"{got}\n{out}")
    finally:
        _ck_cleanup(root, fake)


def t_choice_account_reasons_pass():
    """[沒查成就不放行 S2] 不用查的六種檔各有理由、查過的一支有處置 → 不擋,逐類印支數。判準來源:計劃〈正向對帳〉的表。
    翻紅釘:略過的檔不交理由 → 對不出去向而紅。"""
    s1, h1 = _ckd_src(1, "k")
    old, _h = _ckd_src(1, "q", "        // 舊\n")
    base = {"src/App/Doc.cs": _cs_wrap("        go();\n"), "src/App/Old.cs": old, "src/App/Mode.cs": _cs_wrap("        mode();\n")}
    root = _ckd_repo({}, base=base)
    try:
        _ckd_git(root, "mv", "src/App/Old.cs", "src/App/New.cs")
        (Path(root) / "src/App/Mode.cs").chmod(0o755)
        _ckd_put(root, {"src/App/A.cs": s1, "src/App.Tests/ATests.cs": s1, "src/App/Doc.cs": _cs_wrap("        // 說明\n        go();\n"), "src/App/Empty.cs": "",
                        "src/App/Client.g.cs": s1})
        fake = _cs_fake_sg({s1: h1})
        _ckd_waive_lines(root, fake)
        got, out = _ckd_push(root, fake)
        check("S2 七支檔都有去向 → 不擋", got == [], f"{got}\n{out}")
        check("S2 印出查了 1、不用查 6 與理由", "查了 1" in out and "不用查 6" in out and all(w in out for w in ("測試檔", "沒有增行", "自動產生的檔", "挑不出壞法 1")), out)
    finally:
        _ck_cleanup(root, fake)


def t_choice_no_diff_attr_still_judged():
    """[沒查成就不放行 S3] 把 *.cs 標成不顯示差異(提交的或只放本機的)→ 照樣判那一行。判準來源:2026-12-28 實測現在兩次都放行。
    翻紅釘:取差異拿掉 --text → 兩條都紅。"""
    s1, h1 = _ckd_src(1, "k")
    fake = _cs_fake_sg({s1: h1})
    root = _ckd_repo({"src/App/A.cs": s1, ".gitattributes": "*.cs -diff\n"})
    root2 = _ckd_repo({"src/App/A.cs": s1})
    try:
        for label, r in (("提交的屬性檔", root), ("只放在本機的屬性檔", root2)):
            if r is root2:
                (Path(r) / ".git/info").mkdir(exist_ok=True)
                (Path(r) / ".git/info/attributes").write_text("*.cs binary\n", encoding="utf-8")
            got, out = _ckd_push(r, fake)
            check(f"S3 {label}把 C# 標成不顯示差異 → 照判:擋在「缺紀錄」,不是沒查成", len(got) == 1 and "缺紀錄 1 行" in got[0] and "沒查成" not in got[0], f"{got}\n{out}")
    finally:
        _ck_cleanup(root, root2, fake)


def t_choice_generated_only_when_known():
    """[沒查成就不放行 S4] 手寫檔在分支上才加自動產生的檔頭 → 照一般檔判,分兩次推也一樣;主線就有檔頭、或檔名符合慣例的免查。
    判準來源:Roslyn 判自動產生檔的檔名與檔頭規則、Q3。翻紅釘:檔頭只看被推版本 → 前兩條紅。"""
    head = "// <auto-generated>\n"
    s1, h1 = _ckd_src(1, "k")
    s1h = head + s1
    h1h = [_choice_hit(s1h, "CS-1", "a1 > b1", mv={"A": "a1", "B": "b1"})]
    fake = _cs_fake_sg({s1: h1, s1h: h1h})
    plain = _cs_wrap("        go();\n")
    roots = [fake]
    try:
        root = _ckd_repo({"src/App/A.cs": s1h}, base={"src/App/A.cs": plain})
        roots.append(root)
        got, out = _ckd_push(root, fake)
        check("S4 手寫檔加檔頭同時改判斷 → 照判", len(got) == 1 and "缺紀錄 1 行" in got[0], f"{got}\n{out}")
        root = _ckd_repo({"src/App/A.cs": head + plain}, base={"src/App/A.cs": plain})
        roots.append(root)
        first = _ckd_git(root, "rev-parse", "HEAD")
        _ckd_put(root, {"src/App/A.cs": s1h})
        got, out = _ckd_push(root, fake, rng=f"{first}..HEAD")
        check("S4 第一次推只加檔頭、第二次推改判斷 → 第二次照判", len(got) == 1 and "缺紀錄 1 行" in got[0], f"{got}\n{out}")
        root = _ckd_repo({"src/App/A.cs": s1h}, base={"src/App/A.cs": head + plain})
        roots.append(root)
        got, out = _ckd_push(root, fake)
        check("S4 主線就有檔頭的檔改一行 → 免查並列出", got == [] and "自動產生" in out, f"{got}\n{out}")
        root = _ckd_repo({"src/App/X.Designer.cs": s1})
        roots.append(root)
        got, out = _ckd_push(root, fake)
        check("S4 新的 X.Designer.cs → 免查", got == [] and "自動產生" in out, f"{got}\n{out}")
        root = _ckd_repo({"src/App/Client.cs": s1h})
        roots.append(root)
        got, out = _ckd_push(root, fake)
        check("S4 新的 Client.cs 帶檔頭 → 照判", len(got) == 1 and "缺紀錄 1 行" in got[0], f"{got}\n{out}")
    finally:
        _ck_cleanup(*roots)


def t_choice_parse_error_with_hit_blocks():
    """[沒查成就不放行 S5] 改到的行有候選判斷、卻落在語法樹看不懂的區塊 → 那支檔算剖不出、擋;只有看不懂、沒有候選 → 不擋、印行數。
    判準來源:2026-12-28 量六個專案 25,627 個候選行裡 12 行。翻紅釘:丟掉的候選不交代 → 第一條紅。"""
    s1, h1 = _ckd_src(1, "k")
    err = [_choice_hit(s1, "syntax-error", "var k1 = a1 > b1;")]
    s2 = _cs_wrap("        看不懂 的 一段;\n")
    e2 = [_choice_hit(s2, "syntax-error", "看不懂 的 一段;")]
    root = _ckd_repo({"src/App/A.cs": s1})
    root2 = _ckd_repo({"src/App/B.cs": s2})
    fake = _cs_fake_sg({s1: h1 + err, s2: e2})
    try:
        got, out = _ckd_push(root, fake)
        check("S5 候選判斷落在看不懂的區塊 → 擋、原因是剖不出、列出行號", len(got) == 1 and "剖不出" in got[0] and "src/App/A.cs" in got[0] and "第 7 行" in got[0], f"{got}\n{out}")
        got, out = _ckd_push(root2, fake)
        check("S5 只有看不懂、沒有候選 → 不擋、印出 1 行看不懂", got == [] and "有 1 行落在語法樹工具看不懂的區塊" in out, f"{got}\n{out}")
    finally:
        _ck_cleanup(root, root2, fake)


def t_choice_declaration_removed_blocks():
    """[沒查成就不放行 S7] 分支把主線上的平台宣告拿掉或換掉、同時改正式碼 → 擋,訊息兩條出路;照第二條做完 → 過;主線也沒有宣告 → 過。
    判準來源:Q3 的完成條件。翻紅釘:只看被推版本的宣告 → 前兩條紅。"""
    import json as _j
    s1, h1 = _ckd_src(1, "k")
    fake = _cs_fake_sg({s1: h1})
    roots = [fake]
    try:
        for label, cfg in (("平台整個拿掉", {"x": 1}), ("換成別的測試工具", {"platforms": {"backend": {"profile": "node-vitest"}}})):
            root = _ckd_repo({"src/App/A.cs": s1, ".lumos/config.json": _j.dumps(cfg)})
            roots.append(root)
            got, out = _ckd_push(root, fake)
            check(f"S7 {label} → 擋、兩條出路都在", len(got) == 1 and "宣告與測試" in got[0] and "①" in got[0] and "②" in got[0] and "單獨" in got[0], f"{got}\n{out}")
        feat = _ckd_git(root, "rev-parse", "--abbrev-ref", "HEAD")
        _ckd_git(root, "checkout", "-q", "main")
        _ckd_put(root, {".lumos/config.json": _j.dumps(cfg)}, "主線拿掉宣告")
        _ckd_git(root, "checkout", "-q", feat)
        _ckd_git(root, "merge", "-q", "--no-edit", "main")
        got, out = _ckd_push(root, fake)
        check("S7 拿掉宣告先單獨進主線、再合回分支 → 過", got == [], f"{got}\n{out}")
        root = _ckd_repo({"src/App/A.cs": s1}, config={"x": 1})
        roots.append(root)
        got, out = _ckd_push(root, fake)
        check("S7 ★對照★ 主線也沒有宣告 → 過", got == [] and "沒有宣告 C#" in out, f"{got}\n{out}")
    finally:
        _ck_cleanup(*roots)


def t_choice_tool_missing_blocks_with_install():
    """[沒查成就不放行 S8] 語法樹工具不在、或什麼都不回的假工具 → 擋,標題那一行有安裝指令與找過的路徑;逐檔放行不收。判準來源:協調者條件 2。
    翻紅釘:拿掉對照樣本 → 假工具那兩條紅;工具不在改回只提醒 → 前兩條紅。"""
    m = _load_lumos_inproc()
    s1, _h = _ckd_src(1, "k")
    root = _ckd_repo({"src/App/A.cs": s1})
    mute = _cs_fake_sg({}, sample=False)
    none = Path(tempfile.mkdtemp(prefix="gctl-nosg-"))
    _os_mod.symlink(_ksp_sh.which("git"), none / "git")
    try:
        for label, fake, env in (("工具不在", none, {"PATH": str(none)}), ("什麼都不回的假工具", mute, {})):
            for waive in (False, True):
                if waive:
                    import json as _j
                    _ckd_put(root, {".lumos/lint-waivers.json": _j.dumps({"waivers": [_ckd_file_row(root, "src/App/A.cs")]}, ensure_ascii=False)})
                got, out = _ckd_push(root, fake, env=env)
                head = m._spec_gate_push_bad_head(got) if got else ""
                check(f"S8 {label}{'、加一筆逐檔放行' if waive else ''} → 擋、標題有安裝指令與找過的路徑",
                      len(got) == 1 and "brew install ast-grep" in head and "找過的路徑" in head and str(fake) in head and "choice-file:" not in got[0], f"{head}\n{got}\n{out}")
            _ckd_git(root, "rm", "-q", ".lumos/lint-waivers.json")
            _ckd_git(root, "commit", "-qm", "拿掉放行")
    finally:
        _ck_cleanup(root, mute, none)


def t_choice_environment_problem_blocks():
    """[沒查成就不放行 S9] 環境問題:宣告了平台而且改到 C# 的擋,只改文件與沒宣告的照舊放行。判準來源:協調者條件 9。
    翻紅釘:任一種改回只提醒 → 那一條紅。"""
    s1, h1 = _ckd_src(1, "k")
    fake = _cs_fake_sg({s1: h1})
    code = _ckd_repo({"src/App/A.cs": s1})
    docs = _ckd_repo({"README.md": "改\n"})
    nodecl = _ckd_repo({"src/App/A.cs": s1}, config={"x": 1})
    roots = [fake, code, docs, nodecl]

    def gate(root, vault=None, rng="main..HEAD", **kw):
        got, out, err, _f = _cs_run(root, fake, lambda m: m._spec_gate_push_check(m.Env(Path(vault or Path(root) / _KSP_V)), rng, repo=str(root)), **kw)
        return got, out + err
    try:
        outside = Path(tempfile.mkdtemp(prefix="gctl-out-"))
        roots.append(outside)
        _ksp_sh.copytree(Path(code) / _KSP_V, outside / "docs" / "x-knowledge")
        boom = {"_choice_spec_calc": lambda *a, **k: (None, "計劃算不出來(測試)", None)}
        cases = [("型錄不在", {"cat": None}, "型錄或規則包不在"), ("範圍寫錯", {"rng": "nope..HEAD"}, "這次要看哪一段"),
                 ("計劃算不出", {"patch": boom}, "計劃算不出來"), ("讀帳時限 0", {"patch": {"_CHOICE_GOV_BUDGET": 0.0}}, "超過"),
                 ("圖譜在 repo 外", {"vault": outside / "docs" / "x-knowledge"}, "規格閘沒有跑完")]
        for label, kw, want in cases:
            rc, out = gate(code, **kw)
            check(f"S9 {label}、宣告了而且改到 C# → 擋、講得出是哪一種", rc == 1 and want in out and "沒查成" in out, f"rc={rc}\n{out[-1500:]}")
            if label != "範圍寫錯":
                rc, out = gate(docs, **{k: v for k, v in kw.items()})
                check(f"S9 {label}、只改文件 → 放行", rc == 0, f"rc={rc}\n{out[-1500:]}")
            rc, out = gate(nodecl, **kw)
            check(f"S9 {label}、沒有宣告平台 → 放行", rc == 0, f"rc={rc}\n{out[-1500:]}")
        def crash(*_a, **_k):
            raise RuntimeError("這一道自己當掉(測試)")
        rc, out = gate(code, patch={"_choice_push_range": crash})
        check("S9 這一道自己丟例外 → 擋、講自己出錯,不當成通過", rc == 1 and "這一道自己出錯" in out and "這一道自己當掉(測試)" in out, f"rc={rc}\n{out[-1500:]}")
        for label, body in (("設定檔不是 JSON", "{壞"), ("平台寫成清單", '{"platforms": ["csharp-xunit"]}'), ("測試工具名打錯", '{"test_profile": "csharp-xunitt"}')):
            r = _ckd_repo({"src/App/A.cs": s1, ".lumos/config.json": body})
            n = _ckd_repo({"src/App/A.cs": s1, ".lumos/config.json": body}, config={"x": 1})
            d = _ckd_repo({"README.md": "改\n", ".lumos/config.json": body})
            roots += [r, n, d]
            got, out = _ckd_push(r, fake)
            check(f"S9 {label}、主線有宣告 → 擋、講讀不懂", len(got) == 1 and "讀不懂" in got[0], f"{got}\n{out}")
            got, out = _ckd_push(d, fake)
            check(f"S9 {label}、只改文件 → 放行", got == [], f"{got}\n{out}")
            got, out = _ckd_push(n, fake)
            check(f"S9 {label}、主線沒宣告 → 放行", got == [], f"{got}\n{out}")
        r = _ckd_repo({"src/App/A.cs": s1}, config=None)
        roots.append(r)
        got, out = _ckd_push(r, fake)
        check("S9 ★對照★ 沒有設定檔 → 放行", got == [], f"{got}\n{out}")
        (Path(r) / ".lumos").mkdir(exist_ok=True)
        (Path(r) / ".lumos/config.json").write_text('{"test_profile": "csharp-xunit"}', encoding="utf-8")
        got, out = _ckd_push(r, fake)
        check("S9 設定檔只在本機沒提交 → 擋、請人提交", len(got) == 1 and "提交 .lumos/config.json" in got[0], f"{got}\n{out}")
        r = _ckd_repo({"src/App/A.cs": s1, ".lumos/config.json": '{"test_profile": "csharp-xunit"}'}, base={".lumos/config.json": "{壞"})
        roots.append(r)
        _ckd_git(r, "checkout", "-q", "main")
        _ckd_put(r, {".lumos/config.json": "{壞"})
        _ckd_git(r, "checkout", "-q", "-")
        got, out = _ckd_push(r, fake)
        check("S9 主線那一版壞掉、這次修好 → 照這次的宣告判(不因為主線壞掉而擋)", len(got) == 1 and "缺紀錄 1 行" in got[0], f"{got}\n{out}")
    finally:
        _ck_cleanup(*roots)


def _ckd_big5():
    return _cs_wrap('        var s = "中文字串";\n        var k1 = a1 > b1;\n').encode("big5")


def t_choice_unreadable_file_blocks():
    """[沒查成就不放行 S10] 單一檔查不了:點名那支、列原因、擋;照訊息逐檔放行後同一次推得出去,其他檔照樣有查。判準來源:協調者條件 1。
    翻紅釘:逐檔的時限改回扣整批用掉的 → 慢檔排最後那條紅;算不出來改回只提醒 → 每一條紅。"""
    import json as _j
    m = _load_lumos_inproc()
    ok = {f"src/App/N{i}.cs": _ckd_src(1, f"n{i}x") for i in range(4)}
    odd, _h = _ckd_src(1, "odd")
    slow, slowh = _ckd_src(1, "slow")
    lost, losth = _ckd_src(1, "lost")
    table = {s: h for s, h in ok.values()}
    table.update({odd: _h, slow: slowh, lost: losth + [_choice_hit(lost, "syntax-error", "var lost1 = a1 > b1;")]})
    fake = _cs_fake_sg(table, slow={slow: 3.0}, bad=[odd])
    quick = {"_CHOICE_FILE_SECS": 1.0, "_CHOICE_BATCH_SHARE": 0.2, "_KT_SIT_BUDGET": 12.0}
    roots = [fake]
    try:
        big = _ckd_src(1, "k")[0] + "// " + "x" * m._KT_SIT_READ_MAX + "\n"
        cases = [("big5 編碼", "src/App/Z.cs", _ckd_big5(), "編碼不是 UTF-8", None), ("超過讀檔上限", "src/App/Z.cs", big, "超過讀檔上限", None),
                 ("掃描太慢", "src/App/Z.cs", slow, "超過", quick), ("只有它讓工具出錯", "src/App/Z.cs", odd, "掃描回 2", quick), ("剖不出", "src/App/Z.cs", lost, "剖不出", None),
                 ("副檔名大寫", "src/App/Up.CS", _ckd_src(1, "k")[0], "副檔名大小寫", None), ("單獨的 CR 換行", "src/App/Z.cs", _ckd_src(1, "k")[0].replace("\n", "\r"), "CR", None),
                 ("大檔指標", "src/App/Z.cs", "version https://git-lfs.github.com/spec/v1\noid sha256:0\nsize 1\n", "大檔指標", None)]
        for label, rel, body, want, patch in cases:
            root = _ckd_repo({**{r: s for r, (s, _x) in ok.items()}, rel: body})
            roots.append(root)
            got, out = _ckd_push(root, fake, patch=patch)
            one = [x for x in got if "單一檔" in x]
            check(f"S10 {label} → 擋、點名那支與原因、教逐檔放行", len(one) == 1 and rel in one[0] and want in one[0] and "choice-file:" in one[0] and "N0.cs" not in one[0], f"{got}\n{out}")
            check(f"S10 {label}:另外 4 支照樣有查(缺紀錄 4 行)", any("缺紀錄 4 行" in x for x in got), f"{got}")
            row = _ckd_file_row(root, rel)
            if label in ("big5 編碼", "掃描太慢"):   # 走一次真的放行指令
                rc, o2, e2, _f = _cs_run(root, fake, lambda mm, _r=rel: mm.cmd_lint_waive(f"choice-file:{_r}", note="舊系統產的檔案改不了編碼,人工看過", repo=str(root), diff="main..HEAD"), patch=patch)
                data = _j.loads((Path(root) / ".lumos/lint-waivers.json").read_text(encoding="utf-8"))["waivers"] if rc == 0 else []
                check(f"S10 {label}:放行指令收、鍵是路徑加內容編號", rc == 0 and [w["key"] for w in data] == [row["key"]], f"rc={rc}\n{o2}\n{e2}")
            _ckd_waive_lines(root, fake, extra=[row])
            got, out = _ckd_push(root, fake, patch=patch)
            check(f"S10 {label}:逐檔放行之後推得出去、印出是靠放行", got == [] and "靠逐檔放行過的" in out and rel in out, f"{got}\n{out}")
        # 慢檔排最後,前面 60 支正常
        many = {f"src/App/M{i:02d}.cs": _ckd_src(1, f"m{i}x")[0] for i in range(60)}
        root = _ckd_repo({**many, "src/App/zz/Slow.cs": slow})
        roots.append(root)
        got, out = _ckd_push(root, fake, patch=quick)
        check("S10 60 支正常檔、慢檔排最後 → 照樣點名慢的那支", any("單一檔" in x and "zz/Slow.cs" in x for x in got), f"{got}\n{out[-800:]}")
        # 7 支慢檔都放行:推得出去,時間用完沒重驗的寫出來
        slows = {f"src/App/S{i}.cs": _ckd_src(1, f"s{i}x") for i in range(7)}
        fake7 = _cs_fake_sg({s: h for s, h in slows.values()}, slow={s: 3.0 for s, _x in slows.values()})
        root = _ckd_repo({r: s for r, (s, _x) in slows.items()})
        roots += [fake7, root]
        _ckd_put(root, {".lumos/lint-waivers.json": _j.dumps({"waivers": [_ckd_file_row(root, r) for r in slows]}, ensure_ascii=False)})
        got, out = _ckd_push(root, fake7, patch={"_CHOICE_FILE_SECS": 1.0, "_CHOICE_EACH_TOTAL": 2.5, "_CHOICE_SAMPLE_SECS": 10.0})
        check("S10 7 支慢檔都放行 → 推得出去,帳上寫幾支沒重驗", got == [] and "7 支檔查不了" in out and got.more["choice"]["waived"]["human"] == 7
              and got.more["choice"]["waived"]["unchecked"] >= 1, f"{got}\n{out}\n{getattr(got, 'more', None)}")
        # 挑壞法超過單檔時限
        root = _ckd_repo({"src/App/N0.cs": ok["src/App/N0.cs"][0]})
        roots.append(root)
        real = m._choice_file_points

        def late(*a, **kw):
            return real(*a, **{**kw, "deadline": 0.0})
        got, out = _ckd_push(root, fake, patch={"_choice_file_points": late})
        check("S10 挑壞法超過單檔時限 → 點名那支、收逐檔放行", len(got) == 1 and "挑壞法超過時限" in got[0] and "src/App/N0.cs" in got[0] and "choice-file:" in got[0], f"{got}\n{out}")
    finally:
        _ck_cleanup(*roots)


def t_choice_file_waiver_listed():
    """[沒查成就不放行 S12] 兩支 big5 檔各一筆放行、一筆 AI 一筆主人 → 放行,訊息與帳都有 2 支、兩個來源、兩個理由。判準來源:協調者條件 1。
    翻紅釘:訊息不列來源 → 紅。"""
    import json as _j
    b1, b2 = _ckd_big5(), _ckd_big5().replace(b"k1", b"k2")
    fake = _cs_fake_sg({})
    root = _ckd_repo({"src/App/A.cs": b1, "src/App/B.cs": b2})
    try:
        rows = [_ckd_file_row(root, "src/App/A.cs", "ai", "理由甲:舊系統產的檔"), _ckd_file_row(root, "src/App/B.cs", "human", "理由乙:供應商給的檔")]
        _ckd_put(root, {".lumos/lint-waivers.json": _j.dumps({"waivers": rows}, ensure_ascii=False)})
        got, out = _ckd_push(root, fake)
        w = (getattr(got, "more", None) or {}).get("choice", {}).get("waived")
        check("S12 兩支都放行 → 不擋,訊息列 2 支、各自的原因、理由、來源", got == [] and "2 支檔查不了" in out and "理由甲" in out and "理由乙" in out
              and "AI 放的" in out and "主人放的" in out and out.count("編碼不是 UTF-8") >= 2, f"{got}\n{out}")
        check("S12 帳的欄位:主人 1、AI 1", w == {"human": 1, "ai": 1, "unchecked": 0}, str(w))
        m = _load_lumos_inproc()
        parts = m._lint_waivers_split({r["key"]: r for r in rows})
        check("S12 健檢與推送小結自成一類,不算新增告警也不算逐行放行", len(parts) == 9 and len(parts[5]) == 2 and not parts[0] and not parts[2]
              and "查不了的檔" in " ".join(m._lint_waivers_doctor_bits({r["key"]: r for r in rows})[1])
              and m._lint_waivers_ai_pending(str(root), choice_file=True) == 1 and m._lint_waivers_ai_pending(str(root)) == 0, str(parts))
    finally:
        _ck_cleanup(root, fake)


def t_choice_file_waiver_ignored_when_checkable():
    """[沒查成就不放行 S13] 查得了的檔:放行指令拒絕(離開碼 2、放行檔沒變);手寫進放行檔 → 推送照判。判準來源:協調者條件 1。
    翻紅釘:推送端先看放行再判檔 → 第二條紅;工具或型錄壞掉時照收、成功訊息原樣印檔名 → 各自那條紅。"""
    import json as _j
    s1, h1 = _ckd_src(1, "k")
    fake = _cs_fake_sg({s1: h1})
    root = _ckd_repo({"src/App/A.cs": s1})
    try:
        rc, out, err, _f = _cs_run(root, fake, lambda m: m.cmd_lint_waive("choice-file:src/App/A.cs", note="這支檔我就是想放行它過去", repo=str(root), diff="main..HEAD"))
        check("S13 指令拒絕、講這支查得了、不寫檔", rc == 2 and "查得了" in out + err and not (Path(root) / ".lumos/lint-waivers.json").exists(), f"rc={rc}\n{out}\n{err}")
        _ckd_put(root, {".lumos/lint-waivers.json": _j.dumps({"waivers": [_ckd_file_row(root, "src/App/A.cs")]}, ensure_ascii=False)})
        got, out = _ckd_push(root, fake)
        check("S13 手寫進放行檔 → 照判、講放行不算數", len(got) == 1 and "缺紀錄 1 行" in got[0] and "放行不算數" in out, f"{got}\n{out}")
        none = Path(tempfile.mkdtemp(prefix="gctl-nosg-"))
        _os_mod.symlink(_ksp_sh.which("git"), none / "git")
        rc, out, err, _f = _cs_run(root, none, lambda m: m.cmd_lint_waive("choice-file:src/App/A.cs", note="工具沒裝所以想放行這支", repo=str(root), diff="main..HEAD"), env={"PATH": str(none)})
        check("S13 工具不在時指令也拒絕(逐檔放行不收工具的問題)", rc == 2 and "工具" in out + err, f"rc={rc}\n{out}\n{err}")
        _ck_cleanup(none)
        for what, sg, say in (("對照樣本掃不成", _cs_fake_sg({s1: h1}, sample=False), "對照樣本"),
                              ("規則包回了型錄沒有的列號", _cs_fake_sg({s1: [_choice_hit(s1, "ZZ-1", "a1 > b1")]}), "先修型錄")):
            before = (Path(root) / ".lumos/lint-waivers.json").read_bytes()
            rc, out, err, _f = _cs_run(root, sg, lambda m: m.cmd_lint_waive("choice-file:src/App/A.cs", note="工具有問題所以想放行這支", repo=str(root), diff="main..HEAD"))
            check(f"S13 {what}時指令也拒絕、講是工具或型錄的問題、放行檔沒變", rc == 2 and say in out + err
                  and (Path(root) / ".lumos/lint-waivers.json").read_bytes() == before, f"rc={rc}\n{out}\n{err}")
            _ck_cleanup(sg)
        # 檔名帶控制字元:成功訊息不原樣印
        odd = _ckd_repo({"src/App/B.cs": s1})
        blob = _ckd_git(odd, "rev-parse", "HEAD:src/App/B.cs")
        name = "src/App/a\x1b]0;X\x07\n✓ ok.cs"
        subprocess.run(["git", "-C", str(odd), "update-index", "-z", "--index-info"], input=f"100644 {blob}\t{name}\0", text=True, check=True, capture_output=True)
        _ckd_git(odd, "commit", "-qm", "怪檔名")
        rc, out, err, _f = _cs_run(odd, fake, lambda m: m.cmd_lint_waive("choice-file:" + name, note="這個檔名是別的系統產的", repo=str(odd), diff="main..HEAD"))
        check("檔名帶控制字元與換行 → 放行成功的訊息清掉它們、不會多出一行假的輸出", rc == 0 and "已放行" in out and "\x1b" not in out + err and "\x07" not in out + err
              and not any(ln.startswith("✓ ok.cs") for ln in out.split("\n")), f"rc={rc}\n{out!r}\n{err!r}")
        _ck_cleanup(odd)
    finally:
        _ck_cleanup(root, fake)


def t_choice_file_waiver_bound_to_content():
    """[沒查成就不放行 S14] 放行後那支檔再加一行 → 再擋。判準來源:協調者條件 1。翻紅釘:鍵不帶內容編號 → 紅。"""
    import json as _j
    fake = _cs_fake_sg({})
    root = _ckd_repo({"src/App/A.cs": _ckd_big5()})
    try:
        _ckd_put(root, {".lumos/lint-waivers.json": _j.dumps({"waivers": [_ckd_file_row(root, "src/App/A.cs")]}, ensure_ascii=False)})
        got, out = _ckd_push(root, fake)
        check("S14 ★對照★ 內容沒變 → 過", got == [], f"{got}\n{out}")
        _ckd_put(root, {"src/App/A.cs": _ckd_big5() + b"// more\n"})
        got, out = _ckd_push(root, fake)
        check("S14 內容改了 → 再擋", len(got) == 1 and "單一檔" in got[0] and "src/App/A.cs" in got[0], f"{got}\n{out}")
    finally:
        _ck_cleanup(root, fake)


def t_choice_single_skip():
    """[沒查成就不放行 S15] LUMOS_SKIP_CHOICE:值 1 → 不擋、列出原本要補的、留一筆帳、不印 light;值 true、帳寫不進去 → 照擋。判準來源:協調者條件 7。
    翻紅釘:帳寫不進去也略過 → 第三條紅;略過後照印 light → 最後一條紅。"""
    m = _load_lumos_inproc()
    s1, h1 = _ckd_src(1, "k")
    fake = _cs_fake_sg({s1: h1})
    root = _ckd_repo({"src/App/A.cs": s1})
    try:
        got, out = _ckd_push(root, fake, env={"LUMOS_SKIP_CHOICE": "true"})
        check("S15 值 true → 照擋、講沒有生效", len(got) == 1 and "沒有生效(只認 1)" in out, f"{got}\n{out}")
        got, out = _ckd_push(root, fake, env={"LUMOS_SKIP_CHOICE": "1"}, patch={"_gate_event": lambda *a, **k: False})
        check("S15 帳寫不進去 → 照擋、講沒有紀錄就不略過", len(got) == 1 and "沒有紀錄就不略過" in out, f"{got}\n{out}")
        got, out = _ckd_push(root, fake, env={"LUMOS_SKIP_CHOICE": "1"})
        rows = _ck_gov(root, kind="skipped-env")
        check("S15 值 1 → 不擋、列出原本要補的、講本機之後不會再看與雲端沒接這一道",
              got == [] and "缺紀錄 1 行" in out and "本機不會再看第二次" in out and "雲端沒接這一道,不會替你擋" in out and "不算查過" in out, f"{got}\n{out}")
        check("S15 值 1 → 帳上多一筆略過,寫了原本會擋的原因與是誰", len(rows) == 1 and "缺紀錄" in rows[0]["note"] and rows[0].get("by") and rows[0]["choice"]["skipped"] is True, str(rows))
        got, out = _ckd_push(root, fake, broken="規格閘沒有跑完(測試)", env={"LUMOS_SKIP_CHOICE": "1"}, patch={"_choice_table_bad_text": lambda *a, **k: 1 / 0})
        check("S15 規格閘沒跑完那種也能略過", got == [] and "規格閘沒有跑完(測試)" in out, f"{got}\n{out}")
        # light 分級:全靠人驗的低風險計劃(其餘條件換成會印 light 的樣子),只差有沒有設略過
        light = {"_spec_gate_push_scan": lambda *a, **k: ([], [("Projects/選擇_計劃.md", True)]), "_spec_gate_push_candidates": lambda *a, **k: ["Projects/選擇_計劃.md"],
                 "_spec_gate_push_sources": lambda *a, **k: [], "_spec_gate_push_scope": lambda *a, **k: []}
        doc = _ckd_repo({"README.md": "改\n"})
        for val, want in ((None, True), ("1", False)):
            rc, out, _e, _f = _cs_run(doc, fake, lambda mm: mm._spec_gate_push_check(mm.Env(Path(doc) / _KSP_V), "main..HEAD", repo=str(doc)), env={"LUMOS_SKIP_CHOICE": val}, patch=light)
            check(f"S15 LUMOS_SKIP_CHOICE={val} → {'印' if want else '不印'} light", rc == 0 and ("改動風險分級:light" in out) is want, f"rc={rc}\n{out}")
        _ck_cleanup(doc)
        check("S15 擋下時那句只說略過時會講雲端會不會再查,不先保證會擋", "略過時會講雲端會不會再查" in m._CHOICE_SKIP_HOW and "雲端會擋" not in m._CHOICE_SKIP_HOW, m._CHOICE_SKIP_HOW)
    finally:
        _ck_cleanup(root, fake)


def t_choice_tiny_timeouts_still_block():
    """[沒查成就不放行 S18] 把單次 git 的時限調到極小 → 本來會擋的都仍然擋。判準來源:Q3 的完成條件。翻紅釘:清單逾時當成沒有改到 → 紅。"""
    s1, h1 = _ckd_src(1, "k")
    fake = _cs_fake_sg({s1: h1})
    root = _ckd_repo({"src/App/A.cs": s1})
    try:
        for v in ("0", "0.1", "-5"):
            got, out = _ckd_push(root, fake, env={"LUMOS_DISP_GIT_TIMEOUT": v})
            check(f"S18 LUMOS_DISP_GIT_TIMEOUT={v} → 仍然擋", len(got) >= 1, f"{got}\n{out}")
        m = _load_lumos_inproc()
        got, out = _ckd_push(root, fake, patch={"_choice_push_entries": lambda *a, **k: (_ for _ in ()).throw(m._KtSitUnverifiable("git 逾時(測試)"))})
        check("S18 清單那次 git 逾時 → 擋(算環境問題)", len(got) == 1 and "沒查成" in got[0] and "git 逾時(測試)" in got[0], f"{got}\n{out}")
    finally:
        _ck_cleanup(root, fake)


def t_choice_ledger_per_language():
    """[沒查成就不放行 S19] 帳上那一筆逐語言寫狀態、檔數、原因,不超過 4096 位元組;略過那次算有沒查到的。判準來源:Q3 的完成條件。
    翻紅釘:通過紀錄不帶 choice → 第一條紅;不截清單 → 最後一條紅。"""
    import json as _j
    s1, h1 = _ckd_src(1, "k")
    fake = _cs_fake_sg({s1: h1})
    root = _ckd_repo({"src/App/A.cs": s1})

    def gate(**kw):
        return _cs_run(root, fake, lambda m: m._spec_gate_push_check(m.Env(Path(root) / _KSP_V), "main..HEAD", repo=str(root)), **kw)[:2]

    def rows(gate_name, kind):
        out = []
        for name in (".governance-log.jsonl", ".governance-local.jsonl"):
            p = Path(root) / "docs" / name
            if p.is_file():
                out += [(ln, _j.loads(ln)) for ln in p.read_text(encoding="utf-8").splitlines() if ln.startswith("{")]
        return [(ln, d) for ln, d in out if d.get("gate") == gate_name and d.get("kind") == kind]
    try:
        rc, out = gate(env={"LUMOS_SKIP_CHOICE": "1"})
        ps = rows("spec-gate", "passed")
        check("S19 略過那次:規格閘通過那筆寫 C# 略過、沒查到的項數大於 0(總表據此不顯示成真的跑完)",
              rc == 0 and len(ps) == 1 and ps[0][1]["choice"]["langs"]["csharp"]["state"] == "略過" and ps[0][1]["undecided"] > 0, f"rc={rc}\n{out}\n{ps}")
        rc, out = _cs_run(root, fake, lambda m: m._spec_gate_push_failopen(Path(root), "main..HEAD", None, None, "圖譜讀不到"), env={"LUMOS_SKIP_CHOICE": "1"})[:2]
        fo = rows("spec-gate", "fail-open")
        check("S19 規格閘自己沒跑完、選擇點沒擋:放行那筆也帶逐語言", rc == 0 and len(fo) == 1 and fo[0][1].get("choice", {}).get("langs", {}).get("csharp", {}).get("state") == "略過", f"rc={rc}\n{out}\n{fo}")
        rc, out = gate()
        bl = rows("choice-kill", "blocked")
        check("S19 擋下那筆也帶逐語言", rc == 1 and len(bl) == 1 and bl[0][1]["choice"]["langs"]["csharp"]["files"] == 1, f"rc={rc}\n{bl}")
        _ckd_waive_lines(root, fake)
        rc, out = gate()
        ch = rows("spec-gate", "passed")[-1][1]["choice"]
        check("S19 查過而且都處置:C# 查了 1 支、另外兩個語言寫沒改到", rc == 0 and ch["langs"]["csharp"]["state"] == "查了" and ch["langs"]["csharp"]["files"] == 1
              and ch["langs"]["kotlin"]["state"] == "不用查" and ch["langs"]["kotlin"]["why"] and ch["tool"] and ch["catalog"], str(ch))
        many = {f"src/App/很長的資料夾名字{i:03d}/File{i:03d}.cs": _ckd_src(1, f"m{i}x") for i in range(300)}
        fake3 = _cs_fake_sg({s: h for s, h in many.values()})
        _ckd_put(root, {r: s for r, (s, _h) in many.items()})
        rc = _cs_run(root, fake3, lambda m: m._spec_gate_push_check(m.Env(Path(root) / _KSP_V), "main..HEAD", repo=str(root)))[0]
        ln, d = rows("choice-kill", "blocked")[-1]
        check("S19 300 多支檔:那筆不超過 4096 位元組、總數照實、截斷有標", rc == 1 and len((ln + "\n").encode("utf-8")) <= 4096 and d["choice"]["files"] == 301
              and d["choice_files_truncated"] is True and d["choice_files"], f"{len(ln.encode('utf-8'))} {d.get('choice')}")
        _ck_cleanup(fake3)
    finally:
        _ck_cleanup(root, fake)


def t_choice_missing_guard_tests_block():
    """[沒查成就不放行 S22] 計劃寫了某語言的測試、被推版本一支都找不到 → 擋、列計劃與名字;做到一半的照判;全靠人驗、沒標記號的放行並分開記。
    判準來源:2026-12-28 審查席實跑,前三個現在都是放行。翻紅釘:找不到當成只能人驗 → 前四條紅。"""
    s1, h1 = _ckd_src(1, "k")
    fake = _cs_fake_sg({s1: h1})
    roots = [fake]
    one = "- [S1] 當 x,系統 應 y [test:alphaCase]\n"

    def repo(clauses, files=None, **kw):
        r = _ckd_repo({"src/App/A.cs": s1, **(files or {})}, clauses=clauses, **kw)
        roots.append(r)
        return r
    try:
        renamed = _CS_TEST_SRC.replace("alphaCase", "alphaCase2")
        for label, r in (("唯一守的測試改名", repo(one, {_CS_TEST_FILE: renamed})), ("測試檔刪掉", None),
                         ("平台根寫錯", repo(one, config={"platforms": {"backend": {"profile": "csharp-xunit", "root": "nowhere", "run_cmd": "{python} tests/run.py {method}"}}}))):
            if r is None:
                r = repo(one)
                _ckd_put(r, {_CS_TEST_FILE: None})
            got, out = _ckd_push(r, fake)
            check(f"S22 {label} → 擋、列出計劃與測試名", len(got) == 1 and "宣告與測試" in got[0] and "alphaCase" in got[0] and "選擇_計劃#S1" in got[0], f"{got}\n{out}")
        got, out = _ckd_push(repo("- [S1] 當 x,系統 應 y [test:alphaCase]\n- [S2] 當 x,系統 應 z [test:notYet]\n"), fake)
        check("S22 做到一半:一支在、一支還沒寫 → 照逐行判,印出還找不到的名字", len(got) == 1 and "缺紀錄 1 行" in got[0] and "notYet" in out, f"{got}\n{out}")
        for label, cl, state in (("全靠人驗", "- [S1] 當 x,系統 應 y [manual:打開畫面看一眼有沒有跳]\n", "只能人驗"), ("沒標記號", "- [S1] 當 x,系統 應 y\n", "沒有指定測試")):
            got, out = _ckd_push(repo(cl), fake)
            st = got.more["choice"]["langs"]["csharp"]["state"] if hasattr(got, "more") else ""
            check(f"S22 {label} → 放行、帳上寫{state}", got == [] and st == state, f"{st} {got}\n{out}")
        r = repo("- [S1] 當 x,系統 應 y [test:android:alphaCase]\n- [S2] 當 x,系統 應 z [test:android:notYet]\n", config=_CS_BOTH)
        got, out = _ckd_push(r, fake)
        st = got.more["choice"]["langs"]["csharp"]["state"] if hasattr(got, "more") else ""
        check("S22 只改 C#、計劃的測試全是 Kotlin → 放行、寫只能人驗、印出還沒寫的名字", got == [] and st == "只能人驗" and "notYet" in out, f"{st} {got}\n{out}")
        both = _choice_wrap("        val k1 = a1 > b1\n")
        fk = _cs_fake_sg({s1: h1, both: [_choice_hit(both, "C-1", "a1 > b1", mv={"A": "a1", "B": "b1"})]})
        r = repo("- [S1] 當 x,系統 應 y [test:android:alphaCase]\n- [S2] 當 x,系統 應 z [test:api:alphaCase]\n", {_CHOICE_MAIN: both, _CS_TEST_FILE: renamed}, config=_CS_BOTH,
                 base={_CHOICE_MAIN: _choice_wrap("        go()\n")})
        roots.append(fk)
        got, out = _ckd_push(r, fk)
        check("S22 兩種語言都改、只有 C# 的測試改名 → C# 擋、Kotlin 照逐行判", len(got) == 2 and any("宣告與測試" in x and "C#" in x for x in got) and any("缺紀錄 1 行" in x for x in got), f"{got}\n{out}")
    finally:
        _ck_cleanup(*roots)


def t_choice_push_range_rules():
    """[沒查成就不放行 S23] 從哪裡算起:標籤、長期分支、分岔點查不出來、淺複製、遠端舊值本機沒有。判準來源:git 官方推送前掛鉤範例的範圍、2026-12-28 審查席實跑長期分支。
    翻紅釘:新標籤從空樹算 → 第二條紅;舊值不在時退回只查最後一個提交 → 最後一條紅。"""
    m = _load_lumos_inproc()
    s1, h1 = _ckd_src(1, "k")
    fake = _cs_fake_sg({s1: h1})
    root = _ckd_repo({"src/App/A.cs": s1}, base={"src/App/Base.cs": _ckd_src(1, "base")[0]})
    bare, shal = Path(tempfile.mkdtemp(prefix="gctl-bare-")), Path(tempfile.mkdtemp(prefix="gctl-shal-"))
    zero = "0" * 40
    try:
        _ckd_git(bare, "init", "-q", "--bare", "-b", "main")
        _ckd_git(root, "remote", "add", "origin", str(bare))
        _ckd_git(root, "push", "-q", "--no-verify", "origin", "main")
        _ckd_git(root, "fetch", "-q", "origin")
        head, main = _ckd_git(root, "rev-parse", "HEAD"), _ckd_git(root, "rev-parse", "main")

        def ask(tip, ref, old, rr=root):
            return m._choice_push_range(Path(rr), f"{old if old != zero else m._EMPTY_TREE_SHA}..{tip}", ("origin", ref), old)
        rng, _at, how = ask(main, "refs/tags/v1", zero)
        check("S23 主線提交上打新標籤 → 不適用", rng == "" and "遠端已經有" in how, f"{rng} {how}")
        rng, _at, how = ask(head, "refs/tags/v2", zero)
        check("S23 遠端沒有的提交上打標籤 → 從分岔點看起、不從空樹", rng == f"{main}..{head}", f"{rng} {how}")
        real = m._lens_git
        got, out = _ckd_push(root, fake, rng=f"{m._EMPTY_TREE_SHA}..{head}", push=("origin", "refs/tags/v3"), old=zero,
                             patch={"_lens_git": lambda rr, *a, **k: None if a[:1] == ("rev-list",) else real(rr, *a, **k)})
        check("S23 推標籤、問遠端有沒有那個提交時 git 逾時 → 擋", len(got) == 1 and "這個標籤" in got[0] and "沒查成" in got[0], f"{got}\n{out}")
        _ckd_git(root, "checkout", "-q", "-b", "release")
        for i in range(5):
            old = _ckd_put(root, {f"src/App/R{i}.cs": _ckd_src(1, f"r{i}x")[0]})
        tip = _ckd_put(root, {"src/App/Last.cs": s1})
        rng, _at, how = ask(tip, "refs/heads/release", old)
        check("S23 比主線多 5 個已推提交的分支再推 1 個 → 只看那 1 個", rng == f"{old}..{tip}", f"{rng} {how}")

        def slow(rr, *a, **k):
            return None if a[:1] == ("merge-base",) and "--all" in a else real(rr, *a, **k)
        got, out = _ckd_push(root, fake, rng=f"{old}..{tip}", push=("origin", "refs/heads/release"), old=old, patch={"_lens_git": slow})
        check("S23 算分岔點時 git 逾時 → 擋", len(got) == 1 and "這次要看哪一段" in got[0], f"{got}\n{out}")
        gone = "1" * 40
        got, out = _ckd_push(root, fake, rng=f"{tip}~1..{tip}", push=("origin", "refs/heads/main"), old=gone)   # 舊值不在本機時掛鉤給的範圍只剩最後一個提交
        check("S23 遠端舊值本機沒有、強推主線 → 擋、叫先 git fetch", len(got) == 1 and "git fetch" in got[0], f"{got}\n{out}")
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--no-local", "-b", "release", f"file://{root}", str(shal / "c")], capture_output=True, check=True)
        c = shal / "c"
        ctip = _ckd_git(c, "rev-parse", "HEAD")
        got, out = _ckd_push(c, fake, rng=f"{m._EMPTY_TREE_SHA}..{ctip}", push=("origin", "refs/heads/release"), old=zero)
        check("S23 淺複製首推、找不到共同祖先 → 擋、叫取回完整歷史", len(got) == 1 and "--unshallow" in got[0], f"{got}\n{out}")
    finally:
        _ck_cleanup(root, fake, bare, shal)


def t_choice_batch_budget_exhausted():
    """[沒查成就不放行 S24] 整批時間用完還沒輪到的檔 → 環境問題、不收逐檔放行;照訊息分幾次推 → 推得出去;對照樣本逾時 → 不叫人重裝。判準來源:協調者條件 3。
    翻紅釘:時間用完的檔當成單一檔 → 第一條紅。"""
    srcs = {f"src/App/W{i}.cs": _ckd_src(1, f"w{i}x") for i in range(5)}
    fake = _cs_fake_sg({s: h for s, h in srcs.values()}, slow={s: 2.0 for s, _h in srcs.values()})
    root = _ckd_repo({}, homes=tuple(srcs))
    tight = {"_KT_SIT_BUDGET": 30.0, "_CHOICE_BATCH_SHARE": 0.1, "_CHOICE_FILE_SECS": 6.0, "_CHOICE_EACH_TOTAL": 6.0}   # 讀檔與判計劃的時間給寬,機器忙時才不會先用完
    try:
        tips = [_ckd_git(root, "rev-parse", "main")]
        for r, (s, _h) in srcs.items():
            tips.append(_ckd_put(root, {r: s}))
        got, out = _ckd_push(root, fake, patch=tight)
        env = [x for x in got if "沒查成·環境" in x]
        check("S24 一次推 5 支 → 擋、講還沒輪到與分幾次推,不教逐檔放行", len(env) == 1 and "沒輪到" in env[0] and "分幾次推" in env[0] and not any("choice-file:" in x for x in got), f"{got}\n{out}")
        fake_all = _cs_fake_sg({s: h for s, h in srcs.values()})
        _ckd_waive_lines(root, fake_all)
        waived = _ckd_git(root, "show", "HEAD:.lumos/lint-waivers.json")
        _ckd_git(root, "checkout", "-q", "-B", "steps", "main")
        old, res = _ckd_put(root, {".lumos/lint-waivers.json": waived}), []
        for r, (s, _h) in srcs.items():
            tip = _ckd_put(root, {r: s})
            res.append(_ckd_push(root, fake, rng=f"{old}..{tip}", patch=tight)[0])
            old = tip
        check("S24 同樣的改動分 5 次推 → 每次都過", res == [[]] * 5, str(res))
        got, out = _ckd_push(root, fake_all, patch={"_CHOICE_SAMPLE_SECS": 0.0})
        check("S24 對照樣本逾時 → 擋、講機器太忙、不叫人裝工具", len(got) == 1 and "機器太忙" in got[0] and "brew install" not in got[0] + got[0].head, f"{got}\n{out}")
        _ck_cleanup(fake_all)
    finally:
        _ck_cleanup(root, fake)


def t_choice_pass_precheck_same_verdict():
    """[沒查成就不放行 S26] 提交裡拿掉宣告、同時改正式碼,工作目錄也沒有宣告 → 記代碼審通過之前就擋,原因跟推送時同一句。
    判準來源:2026-12-28 審查席讀程式。翻紅釘:預判最前面只看工作目錄的宣告 → 第一條紅。"""
    s1, h1 = _ckd_src(1, "k")
    fake = _cs_fake_sg({s1: h1})
    root = _ckd_repo({"src/App/A.cs": s1, ".lumos/config.json": '{"x": 1}'})
    bare = Path(tempfile.mkdtemp(prefix="gctl-bare-"))
    try:
        _ckd_git(bare, "init", "-q", "--bare", "-b", "main")
        _ckd_git(root, "remote", "add", "origin", str(bare))
        _ckd_git(root, "push", "-q", "--no-verify", "origin", "main")
        _ckd_git(root, "fetch", "-q", "origin")
        head = _ckd_git(root, "rev-parse", "HEAD")
        ok, out, err, _f = _cs_run(root, fake, lambda m: m._codeloop_pass_choice(str(root), head, "feat/sit"))
        got, _o = _ckd_push(root, fake, push=("origin", "refs/heads/feat/sit"), old="0" * 40)
        check("S26 預判擋下", ok is False, f"{ok}\n{out}\n{err}")
        check("S26 原因跟推送時同一句", len(got) == 1 and str(got[0]) in out, f"{got}\n{out}")
        root2 = _ckd_repo({"src/App/A.cs": s1}, config={"x": 1})
        _ckd_git(root2, "remote", "add", "origin", str(bare))
        ok, out, err, _f = _cs_run(root2, fake, lambda m: m._codeloop_pass_choice(str(root2), _ckd_git(root2, "rev-parse", "HEAD"), "feat/sit"))
        check("S26 ★對照★ 從來沒宣告的專案 → 放行、不印字", ok is True and "選擇點" not in out, f"{ok}\n{out}")
        _ck_cleanup(root2)
    finally:
        _ck_cleanup(root, fake, bare)


def t_choice_killing_test_must_exist():
    """[沒查成就不放行 S25] 帳上殺掉那一行的測試在被讀版本已經找不到 → 當過期;同一條條款裡還在的測試照算守的測試;重跑記帳之後推得出去。
    判準來源:Stryker 增量模式只在殺掉它的測試還在時沿用結果。翻紅釘:只看條款文字有沒有那個名字 → 第二條紅。"""
    s1, h1 = _ckd_src(1, "k")
    fake = _cs_fake_sg({s1: h1})
    cl = "- [S1] 當 x,系統 應 y [test:alphaCase]\n- [S2] 當 x,系統 應 z [test:bravoCase]\n"
    root = _ckd_repo({"src/App/A.cs": s1}, clauses=cl)
    both = _ckd_repo({"src/App/A.cs": s1, _CS_TEST_FILE: _CS_TEST_SRC.replace("bravoCase", "bravoCase2")},
                    clauses="- [S1] 當 x,系統 應 y [test:alphaCase] [test:bravoCase]\n")
    try:
        x = _cs_run(root, fake, lambda m: m._choice_compute(Path(root), *_cs_rng(root), None, langs=("csharp",))["lines"][0])[0]

        def killed(ref):
            idn = x["mutant"]["identity"]
            return {"ts": "2026-12-28T00:00:00+08:00", "commit": "", "gate": "choice-kill", "kind": "choice-kill", "hard": False, "nodes": [], "note": "", "file": x["file"], "fp": x["fp"],
                    "row": x["mutant"]["row"], "verdict": "killed", "killing_test": ref, "attempt": 1, "clauses": ["Projects/選擇_計劃#S1"], "plans": ["Projects/選擇_計劃"], "reason": "", "new_sha": idn["new_sha"], "old_sha": idn.get("old_sha", ""), "tests": [ref], "tests_sha": "", "line": x["line"]}
        _ckp_commit(root, [killed("alphaCase")])
        got, out = _ckd_push(root, fake)
        check("S25 ★對照★ 殺掉它的測試還在 → 過", got == [], f"{got}\n{out}")
        _ckd_put(root, {_CS_TEST_FILE: _CS_TEST_SRC.replace("alphaCase", "alphaGone")})
        got, out = _ckd_push(root, fake)
        check("S25 殺掉它的測試沒了、條款文字沒改 → 那行當過期、擋", len(got) == 1 and "過期 1 行" in got[0], f"{got}\n{out}")
        _ckp_commit(root, [killed("bravoCase")])
        got, out = _ckd_push(root, fake)
        check("S25 照訊息重跑、換還在的那支殺掉 → 過", got == [], f"{got}\n{out}")
        g, why = _cs_run(both, fake, lambda m: m._choice_guard(Path(both), *_cs_rng(both), langs=("csharp",)))[0]
        check("S25 一條條款綁兩支、一支改名 → 還在的那支照樣算守的測試", why is None and [t["name"] for t in g["tests"]] == ["alphaCase"], f"{why} {g and g['tests']}")
    finally:
        _ck_cleanup(root, both, fake)


def t_choice_guard_tests_in_submodule():
    """[沒查成就不放行 S27] 守的測試在子模組、在目錄符號連結裡 → 找得到;子模組在被推版本指到已經刪掉那支測試的提交、工作目錄還留著舊的 → 擋。
    判準來源:2026-12-28 審查席實跑。翻紅釘:子模組讀工作目錄 → 第三條紅。"""
    s1, h1 = _ckd_src(1, "k")
    fake = _cs_fake_sg({s1: h1})
    sub = Path(tempfile.mkdtemp(prefix="gctl-sub-"))
    body = _CS_TEST_SRC.replace("alphaCase", "deepCase")
    cl = "- [S1] 當 x,系統 應 y [test:deepCase]\n"
    roots = [fake, sub]
    try:
        _ckd_git(sub, "init", "-q", "-b", "main")
        for k, v in (("user.email", "t@example.com"), ("user.name", "t"), ("commit.gpgsign", "false")):
            _ckd_git(sub, "config", k, v)
        _ckd_put(sub, {"SubTests/DeepTests.cs": body})
        root = _ckd_repo({"src/App/A.cs": s1}, clauses=cl)
        roots.append(root)
        _ckd_git(root, "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(sub), "shared")
        _ckd_git(root, "commit", "-qm", "子模組")
        got, out = _ckd_push(root, fake)
        check("S27 守的測試在子模組 → 找得到,照逐行判", len(got) == 1 and "缺紀錄 1 行" in got[0], f"{got}\n{out}")
        _ckd_put(sub, {"SubTests/DeepTests.cs": body.replace("deepCase", "otherCase")})
        inner = Path(root) / "shared"
        old = _ckd_git(inner, "rev-parse", "HEAD")
        _ckd_git(inner, "-c", "protocol.file.allow=always", "fetch", "-q", "origin")
        _ckd_git(inner, "checkout", "-q", "origin/main")
        _ckd_git(root, "commit", "-qam", "子模組往前")
        _ckd_git(inner, "checkout", "-q", old)
        got, out = _ckd_push(root, fake)
        check("S27 被推版本的子模組已經沒有那支、工作目錄還有 → 擋", len(got) == 1 and "deepCase" in got[0] and "沒查成" in got[0], f"{got}\n{out}")
        _ckd_git(root, "update-index", "--cacheinfo", f"160000,{'1' * 40},shared")
        _ckd_git(root, "commit", "-qm", "子模組指到本機沒有的提交")
        got, out = _ckd_push(root, fake)
        check("S27 子模組指到的提交本機沒有 → 擋、叫先取回子模組(不說測試不見了)", len(got) == 1 and "git submodule update --init" in got[0] and "把測試補回來" not in got[0], f"{got}\n{out}")
        link = _ckd_repo({"src/App/A.cs": s1}, clauses=cl, base={"other/place/DeepTests.cs.txt": "x\n"})
        roots.append(link)
        (Path(link) / "src/real").mkdir(parents=True)
        (Path(link) / "src/real/DeepTests.cs").write_text(body, encoding="utf-8")
        _os_mod.symlink("real", Path(link) / "src/Linked")
        _ckd_git(link, "add", "-A")
        _ckd_git(link, "commit", "-qm", "連結")
        got, out = _ckd_push(link, fake)
        check("S27 在目錄符號連結裡 → 找得到,照逐行判", len(got) >= 1 and any("缺紀錄 1 行" in x for x in got) and not any("宣告與測試" in x for x in got), f"{got}\n{out}")
    finally:
        _ck_cleanup(*roots)


def t_choice_docs_no_since_advice():
    """[沒查成就不放行 S20] 主程式的提示字串與四份技能說明:沒有教人改生效日、沒有「沒裝只提醒」的舊說法,而且寫著單次略過與逐檔放行。
    判準來源:協調者條件 4。翻紅釘:任一份加回「設成未來的日期」→ 紅;手冊寫「不是 UTF-8 的檔不檢查、不擋」→ 紅。"""
    import re
    skills = Path(GRAPHCTL).resolve().parent.parent / "skills"
    docs = {r: (skills / r).read_text(encoding="utf-8") for r in ("csharp-idioms/choice-points.md", "swift-idioms/choice-points.md", "lumos-code-loop/choice-points.md",
                                                                 "lumos-project-notes/commands/06-代碼審與推送.md")}
    code = Path(GRAPHCTL).read_text(encoding="utf-8")
    since = re.compile(r"LUMOS_CHOICE_SINCE\w*[^\n]{0,40}(?:設成|設到|改成)[^\n]{0,12}(?:未來|之後)")
    for name, text in [*docs.items(), ("主程式", code)]:
        hit = [ln.strip()[:160] for ln in text.split("\n") if since.search(ln)]
        check(f"S20 {name}:沒有把生效日設成未來的建議", not hit, str(hit))
    old = re.compile(r"(?:沒裝|不在|裝不起來|算不出來)[^\n]{0,30}只提醒")
    for name, text in docs.items():
        hit = [ln.strip()[:200] for ln in text.split("\n") if "選擇點" in ln and old.search(ln) and "推送" in ln]
        check(f"S20 {name}:沒有「沒裝工具只提醒」的舊說法", not hit, str(hit))
        hit = [ln.strip()[:200] for ln in text.split("\n") if "UTF-8" in ln and not ("choice-file:" in ln or "逐檔放行" in ln)]
        check(f"S20 {name}:講到不是 UTF-8 的檔時,同一行寫著會擋的出路(逐檔放行)", not hit, str(hit))
        check(f"S20 {name}:寫著單次略過與逐檔放行", "LUMOS_SKIP_CHOICE=1" in text and "choice-file:" in text, "")
    check("S20 ★對照★ 這個樣式抓得到原本那句", since.search("先把 `LUMOS_CHOICE_SINCE_CSHARP` 設成未來的日期再推") is not None, "")


def t_prepush_choice_not_run_blocks():
    """[沒查成就不放行 S11] 規格閘沒跑完(離開碼不是 0、1)或專案沒有圖譜:真的推一次——宣告了平台而且改到 C# 的推不出去、遠端沒變;只改文件、沒宣告的推得出去;
    單次略過有效並留帳,沒有圖譜的不能略過。判準來源:協調者條件 9。翻紅釘:掛鉤拿掉後面那一問 → 第一條紅;
    列檔名不看合併提交、列不出就當沒有 → 各自那條紅。"""
    hook = (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push").read_text(encoding="utf-8")
    gits = [ln.strip() for ln in hook.splitlines() if re.search(r"\bgit (?:-\S+ (?:\S+=\S+ )?)*(?:diff|log)\b|_list=\((?:diff|log)\b", ln) and not ln.lstrip().startswith(("#", "echo"))]
    bare_gits = [ln for ln in gits if not {"--no-ext-diff", "--no-textconv", *(["--no-show-signature"] if re.search(r"\blog\b", ln) else [])} <= set(ln.split())]
    check("[沒查成就不放行 S11] 掛鉤自己比差異、看歷史,一律關掉專案指定的外部比對、文字轉換與簽章程式(同 git 入口防護的規矩)", len(gits) >= 3 and bare_gits == [], (gits, bare_gits))
    s1, _h = _ckd_src(1, "k")
    roots = []

    def world(change, config=_CS_CFG, vault=True, rc=2, ask=None, hook=hook):
        """真的掛鉤加一層假的入口:spec-gate 回 rc,選擇點那一問交給真的 lumos(ask 給了就直接回那個離開碼),其他閘一律放行。"""
        root = _ckd_repo(change, config=config)
        bare = Path(tempfile.mkdtemp(prefix="gctl-bare-"))
        roots.extend([root, bare])
        _ckd_git(bare, "init", "-q", "--bare", "-b", "main")
        _ckd_git(root, "remote", "add", "origin", str(bare))
        if not vault:
            _ckd_git(root, "rm", "-rq", "docs")
            _ckd_git(root, "commit", "-qm", "沒有圖譜")
            _ksp_sh.rmtree(Path(root) / "docs", ignore_errors=True)
        _ckd_git(root, "push", "-q", "--no-verify", "origin", "main")
        _ckd_git(root, "fetch", "-q", "origin")
        (Path(root) / "scripts").mkdir(exist_ok=True)
        (Path(root) / "scripts/lumos").write_text(
            "import subprocess, sys\na = sys.argv[1:]\n"
            f"if a[:1] == ['spec-gate']:\n    sys.exit({rc})\n"
            + (f"if '--choice-only' in a:\n    sys.exit({ask})\n" if ask is not None else "") +
            "if a[0].startswith(('hook-', 'python-')) or '--choice-only' in a:\n"   # 握手、找 Python、選擇點那一問交給真的 lumos
            f"    sys.exit(subprocess.run([sys.executable, {GRAPHCTL!r}, *a]).returncode)\n"
            "sys.exit(0)\n", encoding="utf-8")
        h = Path(root) / ".git/hooks/pre-push"
        h.parent.mkdir(exist_ok=True)
        h.write_text(hook, encoding="utf-8")
        h.chmod(0o755)
        _ckd_git(root, "config", "core.hooksPath", str(h.parent))
        (Path(root) / ".git/info").mkdir(exist_ok=True)
        (Path(root) / ".git/info/exclude").write_text("scripts/lumos\n", encoding="utf-8")
        return root, bare

    def push(root, **env):
        e = {**_os_mod.environ, "LUMOS_CHOICE_SINCE": "2000-01-01", "LUMOS_CHOICE_SINCE_CSHARP": "2000-01-01", **env}
        r = subprocess.run(["git", "-C", str(root), "push", "origin", "HEAD:refs/heads/feat"], capture_output=True, text=True, env=e, stdin=subprocess.DEVNULL, timeout=300, check=False)
        there = _ckd_git(root, "ls-remote", "origin", "refs/heads/feat")
        return r.returncode, r.stdout + r.stderr, bool(there)
    try:
        for label, kw in (("規格閘回 2", {}), ("沒有圖譜", {"vault": False, "rc": 0})):
            root, _b = world({"src/App/A.cs": s1}, **kw)
            rc, out, there = push(root)
            check(f"S11 {label}、改到 C# → 推送失敗、遠端沒變", rc != 0 and not there and "沒查成" in out, f"rc={rc}\n{out[-1800:]}")
            rc, out, there = push(root, LUMOS_SKIP_CHOICE="1")
            if kw:
                check("S11 沒有圖譜又設略過 → 仍擋、請人先建圖譜", rc != 0 and not there and "lumos init" in out, f"rc={rc}\n{out[-1800:]}")
            else:
                check("S11 規格閘回 2 又設略過 → 推得出去、帳上一筆", rc == 0 and there and len(_ck_gov(root, kind="skipped-env")) == 1, f"rc={rc}\n{out[-1800:]}")
            for what, ch, extra in (("只改文件", {"README.md": "改\n"}, {}), ("沒宣告平台", {"src/App/A.cs": s1}, {"config": {"x": 1}})):
                r2, _b = world(ch, **{**kw, **extra})
                rc, out, there = push(r2)
                check(f"S11 {label}、{what} → 推得出去", rc == 0 and there, f"rc={rc}\n{out[-1800:]}")
        for what, ch, want in (("改到 C#", {"src/App/A.cs": s1}, False), ("合併時才加 C#", {"README.md": "改\n"}, False), ("只改文件", {"README.md": "改\n"}, True)):
            r2, _b = world(ch, ask=3)
            if what == "合併時才加 C#":
                _ckd_git(r2, "checkout", "-q", "-b", "side", "main")
                _ckd_put(r2, {"docs2.md": "另一條\n"})
                _ckd_git(r2, "checkout", "-q", "-")
                _ckd_git(r2, "merge", "-q", "--no-ff", "--no-commit", "side")
                _ckd_put(r2, {"src/App/A.cs": s1})
            rc, out, there = push(r2)
            check(f"S11 連選擇點那一問都壞掉、{what} → {'推得出去' if want else '看檔名擋下、叫人重裝或更新'}",
                  (rc == 0 and there) if want else (rc != 0 and not there and "重裝或更新 Lumos" in out), f"rc={rc}\n{out[-1800:]}")
        lst = "(log --no-ext-diff "
        check("S11 前置:掛鉤裡找得到列檔名那一句", hook.count(lst) == 1, str(hook.count(lst)))
        r2, _b = world({"README.md": "改\n"}, ask=3, hook=hook.replace(lst, lst + "--no-such-flag "))   # git 列不出來
        rc, out, there = push(r2)
        check("S11 連問都壞掉、又列不出改了哪些檔 → 擋", rc != 0 and not there and "重裝或更新 Lumos" in out, f"rc={rc}\n{out[-1800:]}")
    finally:
        _ck_cleanup(*roots)


# ── 代碼審第一輪補的(每一支都先在修之前跑紅)──
def _ckd_light():
    """讓規格閘走到會印 light 的那一步:計劃低風險、全靠人驗,其餘條件換成過。"""
    plan = "Projects/選擇_計劃.md"
    return {"_spec_gate_push_scan": lambda *a, **k: ([], [(plan, True)]), "_spec_gate_push_candidates": lambda *a, **k: [plan],
            "_spec_gate_push_sources": lambda *a, **k: [], "_spec_gate_push_scope": lambda *a, **k: []}


def _ckd_gate(root, fake, rng="main..HEAD", **kw):
    """行程內跑整道推送前規格閘 → (離開碼, 印出來的字)。"""
    got, out, err, _f = _cs_run(root, fake, lambda m: m._spec_gate_push_check(m.Env(Path(root) / _KSP_V), rng, repo=str(root)), **kw)
    return got, out + err


def t_choice_scan_time_table_broken_blocks():
    """掃使用者的檔時才發現規則包回了型錄沒有的列號 → 擋下講表壞,不記成「挑不出壞法」;有逐檔放行的檔也一樣;算法漏交代一支檔也不准當成挑不出壞法。
    判準來源:計劃〈正向對帳〉(每一支都要有去向)。翻紅釘:不收掃到一半才發現的表壞 → 前三條紅;
    只看有沒有命中、不看那支檔有沒有真的算完 → 最後一條紅;表壞時照印「沒有挑得出壞法的」→ 第一條紅。"""
    import json as _j
    s1, _h = _ckd_src(1, "k")
    s2, h2 = _ckd_src(1, "z")
    fake = _cs_fake_sg({s1: [_choice_hit(s1, "ZZ-1", "a1 > b1")], s2: h2})
    root = _ckd_repo({"src/App/A.cs": s1})
    both = _ckd_repo({"src/App/A.cs": s2})
    try:
        got, out = _ckd_push(root, fake)
        check("掃描中途才發現表壞 → 擋、講選擇點表、不說挑不出壞法、不准降 light", len(got) == 1 and "選擇點表" in got[0] and not any(w in out for w in ("挑不出壞法", "挑得出壞法")) and got.no_light, f"{got}\n{out}")
        check("掃描中途才發現表壞 → 那支檔的去向是沒查成", got.more["choice"]["langs"]["csharp"]["state"] == "沒查成", str(got.more))
        _ckd_put(root, {".lumos/lint-waivers.json": _j.dumps({"waivers": [_ckd_file_row(root, "src/App/A.cs")]}, ensure_ascii=False)})
        got, out = _ckd_push(root, fake)
        check("那支檔有逐檔放行 → 照擋、不說這次查得了", len(got) == 1 and "選擇點表" in got[0] and "查得了" not in out, f"{got}\n{out}")
        real = _load_lumos_inproc()._choice_compute

        def lossy(*a, **kw):
            r = real(*a, **kw)
            return {**r, "lines": [], "done": []}
        got, out = _ckd_push(both, fake, patch={"_choice_compute": lossy})
        check("算法沒說那支算完了 → 擋、講對不出去向", len(got) == 1 and "對不出去向" in got[0] and "src/App/A.cs" in got[0], f"{got}\n{out}")
    finally:
        _ck_cleanup(root, both, fake)


def t_choice_submodule_and_odd_names_do_not_stop_batch():
    """一支怪檔不拖垮整批:子模組的路徑剛好以 .cs 結尾 → 不用查;檔名不是 UTF-8、或兩個語言裡有一個的檔全都查不了 → 點名那一支;正常的檔都照樣有查。
    判準來源:計劃 S10「其他檔照樣有查」。翻紅釘:取差異收子模組、檔名只認引號、掃描語言變少時重讀改動、手動指令照讀怪檔名、把不是英文的檔名都當怪檔名 → 各自那條紅。"""
    s1, h1 = _ckd_src(1, "k")
    fake = _cs_fake_sg({s1: h1})
    roots = [fake]
    try:
        root = _ckd_repo({"src/App/A.cs": s1})
        roots.append(root)
        _ckd_git(root, "update-index", "--add", "--cacheinfo", f"160000,{'1' * 40},Vendor/Lib.cs")
        _ckd_git(root, "commit", "-qm", "子模組")
        got, out = _ckd_push(root, fake)
        check("子模組叫 Lib.cs → 不用查,A.cs 照判", len(got) == 1 and "缺紀錄 1 行" in got[0] and "子模組的指標 1" in out, f"{got}\n{out}")
        root = _ckd_repo({"src/App/A.cs": s1})
        roots.append(root)
        blob = _ckd_git(root, "rev-parse", "HEAD:src/App/A.cs")
        subprocess.run([b"git", b"-C", str(root).encode(), b"update-index", b"--add", b"--cacheinfo", b"100644," + blob.encode() + b",src/App/B\xff.cs"], check=True, capture_output=True)
        _ckd_git(root, "commit", "-qm", "怪檔名")
        got, out = _ckd_push(root, fake)
        zh = _ckd_repo({"src/App/訂單.cs": s1})
        roots.append(zh)
        got_zh, o2 = _ckd_push(zh, fake)
        check("★對照★ 中文檔名是正常檔名 → 照判那一行,不當成查不了", len(got_zh) == 1 and "缺紀錄 1 行" in got_zh[0] and "訂單.cs" in got_zh[0], f"{got_zh}\n{o2}")
        rc, o2, e2, _f = _cs_run(root, fake, lambda m: m.cmd_choice_points(m.Env(Path(root) / _KSP_V), diff="main..HEAD", repo=str(root)))
        check("檔名不是 UTF-8 → 手動列選擇點照列 A.cs、另講那支查不了", "src/App/A.cs:" in o2 + e2 and "檔名不是 UTF-8" in o2 + e2, f"rc={rc}\n{o2}\n{e2}")
        ln = next(int(w.split(":")[1].split()[0]) for x in got for w in x.split("\n") if "src/App/A.cs:" in w)
        rc, o2, e2, _f = _cs_run(root, fake, lambda m: m.cmd_lint_waive(f"choice:src/App/A.cs:{ln}", note="等價:這一行改成別的寫法結果完全一樣", repo=str(root), diff="main..HEAD"))
        check("旁邊有檔名不是 UTF-8 的檔 → 正常那支照樣能逐行放行", rc == 0, f"rc={rc}\n{o2}\n{e2}")
        rc, o2, e2, _f = _cs_run(root, fake, lambda m: m.cmd_lint_waive("choice-file:src/App/B\udcff.cs", note="這支檔的檔名是舊系統留下來的", repo=str(root), diff="main..HEAD"))
        check("檔名不是 UTF-8 → 逐檔放行拒絕、叫人改檔名,不丟例外", rc == 2 and "改檔名" in o2 + e2, f"rc={rc}\n{o2}\n{e2}")
        check("檔名不是 UTF-8 → 點名成單一檔,A.cs 照判", len(got) == 2 and any("單一檔" in x and "檔名不是 UTF-8" in x for x in got) and any("缺紀錄 1 行" in x for x in got), f"{got}\n{out}")
        kt = _choice_wrap("        val k1 = a1 > b1\n")
        fk = _cs_fake_sg({kt: [_choice_hit(kt, "C-1", "a1 > b1", mv={"A": "a1", "B": "b1"})]})
        roots.append(fk)
        root = _ckd_repo({_CHOICE_MAIN: kt, "src/App/A.cs": _ckd_big5()}, base={_CHOICE_MAIN: _choice_wrap("        go()\n")}, config=_CS_BOTH,
                         clauses="- [S1] 當 x,系統 應 y [test:android:alphaCase]\n")
        roots.append(root)
        blob = _ckd_git(root, "rev-parse", f"HEAD:{_CHOICE_MAIN}")
        _ckd_git(root, "update-index", "--add", "--cacheinfo", f"100644,{blob},app/a\"b.kt")
        _ckd_git(root, "commit", "-qm", "引號檔名")
        real, seen = _load_lumos_inproc()._choice_changed, []

        def counted(*a, **kw):
            seen.append(kw.get("langs"))
            return real(*a, **kw)
        got, out = _ckd_push(root, fk, patch={"_choice_changed": counted})
        one = [x for x in got if "單一檔" in x]
        check("C# 的檔全都查不了、又有一支檔名帶引號 → 只點名那兩支,Kotlin 正常那支照判", len(one) == 1 and "2 支檔查不了" in one[0] and any("缺紀錄 1 行" in x for x in got)
              and not any("沒查成·環境" in x for x in got), f"{got}\n{out}")
        check("要掃的語言比要求的少 → 從讀過的那份濾,不重讀改動", len(seen) == 1, str(seen))
    finally:
        _ck_cleanup(*roots)


def t_choice_guard_outside_repo_bounded():
    """守的測試在版本庫以外:連到外面資料夾的連結不跟進去(原本就不跟)、連到外面單一檔的照讀並記進帳;平台根在外面時讀磁碟也看時限;
    測試檔太大沒讀時講太大,不說找不到。判準來源:計劃〈讀被推的那一版〉。翻紅釘:跟進外面的資料夾、讀磁碟不看時限 → 各自那條紅。"""
    m = _load_lumos_inproc()
    s1, h1 = _ckd_src(1, "k")
    fake = _cs_fake_sg({s1: h1})
    out_dir = Path(tempfile.mkdtemp(prefix="gctl-out-"))
    body = _CS_TEST_SRC.replace("alphaCase", "deepCase")
    (out_dir / "DeepTests.cs").write_text(body, encoding="utf-8")
    cl = "- [S1] 當 x,系統 應 y [test:deepCase]\n"
    roots = [fake, out_dir]

    def linked(name, target):
        r = _ckd_repo({"src/App/A.cs": s1}, clauses=cl)
        roots.append(r)
        _os_mod.symlink(target, Path(r) / name)
        _ckd_git(r, "add", "-A")
        _ckd_git(r, "commit", "-qm", "連到外面")
        return r
    try:
        got, out = _ckd_push(linked("Ext", out_dir), fake)
        check("連到外面資料夾 → 不跟進去、擋、講有連結沒跟", len(got) == 1 and "deepCase" in got[0] and "沒有跟進去" in out, f"{got}\n{out}")
        check("守的測試只在外面的資料夾連結裡 → 擋下的原因點名那個連結、修法叫人把測試放進版本庫",
              len(got) == 1 and "沒跟進去" in got[0] and "Ext" in got[0] and "搬進版本庫" in got[0], f"{got}\n{out}")
        check("外面的資料夾連結可能跟這件事無關(測試其實是改了名)→ 照樣講改名與補回來的修法",
              "一支都找不到" in got[0] and "改了名" in got[0] and "補回來" in got[0], str(got))
        got, out = _ckd_push(linked("DeepTests.cs", out_dir / "DeepTests.cs"), fake)
        check("連到外面單一檔 → 找得到,帳上記有 1 處讀的是磁碟", len(got) == 1 and "缺紀錄 1 行" in got[0] and got.more["choice"].get("outside") == 1, f"{got}\n{out}\n{getattr(got, 'more', None)}")
        plats = {"p": {"profile": m.TEST_PROFILES["csharp-xunit"], "profile_name": "csharp-xunit", "root": out_dir}}
        late = None
        try:
            m._ChoiceRefTests(roots[-1], "HEAD", plats, {"p": {"deepCase"}}, m.time.monotonic() - 1)
        except m._KtSitUnverifiable as e:
            late = str(e)
        check("平台根在外面、時限已經用完 → 丟沒查成,不讀完整棵", late is not None and "秒" in late, str(late))
        r = _ckd_repo({"src/App/A.cs": s1, "src/App.Tests/DeepTests.cs": body + "// " + "x" * m._KT_SIT_READ_MAX + "\n"}, clauses=cl)
        roots.append(r)
        got, out = _ckd_push(r, fake)
        check("守的測試檔超過讀檔上限 → 擋、講太大要拆,不說把測試補回來", len(got) == 1 and "太大" in got[0] and "把測試補回來" not in got[0], f"{got}\n{out}")
    finally:
        _ck_cleanup(*roots)


def t_choice_each_total_shared_by_languages():
    """退回逐檔那一段的合計時限是全部語言共用一份,不是每個語言各一份。判準來源:計劃〈沒查成就擋〉的合計 60 秒。翻紅釘:每個語言重新起算 → 紅。"""
    m = _load_lumos_inproc()
    srcs = {"kotlin": ("A.kt", "app/src/main/kotlin/A.kt", _choice_wrap("        go()\n")), "csharp": ("A.cs", "src/App/A.cs", _ckd_src(1, "k")[0]),
            "swift": ("A.swift", "App/A.swift", "func f() {\n    go()\n}\n")}
    given, off, clock, real = [], [0.0], m.time.monotonic, m._choice_scan_each      # 假時鐘:每掃一個語言往後撥 400 秒,跟機器快慢無關

    def slow(exe, cfg, tmp, names, texts, deadline, *a, **k):
        given.append(round((deadline - m.time.monotonic()) / 400))
        off[0] += 400
        return {r: {"choice": [], "arid": [], "error": []} for r in texts}, {}
    fake = _cs_fake_sg({})
    where = Path(tempfile.mkdtemp(prefix="gctl-empty-"))
    changed = {rel: {"text": t, "lines": [2]} for _n, rel, t in srcs.values()}
    langs = tuple(srcs)
    m.time.monotonic = lambda: clock() + off[0]
    try:
        def go(mm):
            cache = {("changed", "a..b", "b", langs): ((changed, [], []), {})}
            return mm._choice_compute(where, "a..b", "b", None, cache=cache, langs=langs, each=5.0, scan_timeout=5.0, pick_timeout=5.0)
        res = _cs_run(where, fake, go, patch={"_choice_scan_each": slow, "_CHOICE_EACH_TOTAL": 2000.0,
                                                          "_choice_lang_tables": lambda x: ({"choice": [], "categories": {}}, None, False)})[0]
        check("前置:三個語言都走到逐檔那一段", len(given) == 3 and len(res["tables_ok"]) == 3, f"{given} {res['tables_ok']}")
        check("後面的語言拿的是剩下的時間:2000、1600、1200 秒", given == [5, 4, 3], str(given))
        check("測試沒有動到真的那一支", m._choice_scan_each is real, "")
    finally:
        m.time.monotonic = clock
        _ck_cleanup(fake, where)


def t_choice_failopen_rows_fit():
    """規格閘自己沒跑完、或平台設定讀不動時留的那一筆,帶著長檔清單也不超過 4096 位元組。判準來源:計劃 S19。
    翻紅釘:量長度時少帶提交編號、或拿空的說明去量 → 紅。"""
    m = _load_lumos_inproc()
    root = _ckd_repo({"README.md": "改\n"})
    p = Path(root) / "docs"

    def sizes():
        return [len((ln + "\n").encode("utf-8")) for n in (".governance-log.jsonl", ".governance-local.jsonl") if (p / n).is_file()
                for ln in (p / n).read_text(encoding="utf-8").splitlines() if '"fail-open"' in ln]
    try:
        for n in range(20, 60, 3):
            rows = [f"src/App/{'長' * 20}{i:03d}/File.cs|查了|" for i in range(n)]
            bad = m._ChoicePushBad(more={"choice": {"files": n}, "choice_files": list(rows)})
            _mc_quiet(m._spec_gate_push_record, Path(root), False, 0, "main..HEAD", 0, bad)
            keep = m._choice_push_round
            m._choice_push_round = lambda *a, _r=rows, **k: m._ChoicePushBad(more={"choice_files": list(_r)})
            try:
                _mc_quiet(m._spec_gate_push_failopen, Path(root), "main..HEAD", None, None, "圖譜不在這個 repo 底下")
            finally:
                m._choice_push_round = keep
        got = sizes()
        check("前置:兩條路都寫了帳", len(got) == 28, str(len(got)))
        check("每一筆都不超過 4096 位元組", got and max(got) <= 4096, str(sorted(got)[-5:]))
    finally:
        _ck_cleanup(root)


def t_choice_messages_say_why():
    """訊息要對得上發生的事:只改名的推送講理由;記通過前因沒查成被擋時不說「有行沒有處置」;單獨詢問那支也講設定已無效、只給一個推送參數時回 2;
    被推設定裡的控制字元不原樣印;巢狀過深的本機設定當沒宣告。判準來源:代碼審第一輪逐條。"""
    m = _load_lumos_inproc()
    s1, _h = _ckd_src(1, "k")
    old, _x = _ckd_src(1, "q")
    roots = []
    try:
        root = _ckd_repo({}, base={"src/App/Old.cs": old})
        fake = _cs_fake_sg({})
        roots += [root, fake]
        _ckd_git(root, "mv", "src/App/Old.cs", "src/App/New.cs")
        _ckd_git(root, "commit", "-qm", "改名")
        got, out = _ckd_push(root, fake)
        check("只改名 → 印一行「這次不用處置」而且括號裡有理由", got == [] and out.count("選擇點:這次不用處置(") == 1 and "C#:沒有增行(只改名、改權限或空檔)" in out, f"{got}\n{out}")
        root = _ckd_repo({"src/App.Tests/ATests.cs": s1})
        roots.append(root)
        got, out = _ckd_push(root, fake)
        check("只改測試檔 → 印一行講 C# 為什麼不用處置", got == [] and "選擇點:這次不用處置(C#:" in out, f"{got}\n{out}")
        # 記通過前
        root = _ckd_repo({"src/App/A.cs": s1})
        bare = Path(tempfile.mkdtemp(prefix="gctl-bare-"))
        mute = _cs_fake_sg({}, sample=False)
        roots += [root, bare, mute]
        _ckd_git(bare, "init", "-q", "--bare", "-b", "main")
        _ckd_git(root, "remote", "add", "origin", str(bare))
        ok, out, err, _f = _cs_run(root, mute, lambda mm: mm._codeloop_pass_choice(str(root), _ckd_git(root, "rev-parse", "HEAD"), "feat/sit"))
        check("記通過前因沒查成被擋 → 標題講沒查成,不說有行沒有有效處置", ok is False and "這次沒查成" in err and "有行沒有有效處置" not in err, f"{ok}\n{out}\n{err}")
        odd = _cs_fake_sg({s1: [_choice_hit(s1, "ZZ-1", "a1 > b1")]})
        roots.append(odd)
        ok, out, err, _f = _cs_run(root, odd, lambda mm: mm._codeloop_pass_choice(str(root), _ckd_git(root, "rev-parse", "HEAD"), "feat/sit"))
        check("記通過前只有型錄表壞 → 標題也講沒查成", ok is False and "這次沒查成" in err and "有行沒有有效處置" not in err, f"{ok}\n{out}\n{err}")
        # 單獨詢問那一支
        r = _ckd_outside("sys.argv=['lumos','code-loop','check','--choice-only','測試','--diff','main..HEAD','--repo',os.environ['R']]\nsys.exit(m.main())",
                         {"LUMOS_CHOICE_SINCE": "2099-01-01", "R": str(root)})
        check("單獨詢問那支也講設定已無效", "LUMOS_CHOICE_SINCE:" in r.stdout and "已無效" in r.stdout, f"rc={r.returncode}\n{r.stdout[-1500:]}\n{r.stderr[-600:]}")
        r = _ckd_outside("sys.argv=['lumos','code-loop','check','--choice-only','測試','--diff','main..HEAD','--repo',os.environ['R'],'--push-remote','origin']\nsys.exit(m.main())", {"R": str(root)})
        check("只給一個推送參數 → 回 2 並講要一起給", r.returncode == 2 and "一起" in r.stderr, f"rc={r.returncode}\n{r.stdout[-800:]}\n{r.stderr[-600:]}")
        # 被推設定裡的控制字元
        cfg = {"platforms": {"a\x1b[2K": {"profile": "csharp-xunit", "root": "x\n[spec-gate 推送前] 選擇點:全部查過\x1b[2K", "exts": "\x1b[1m", "method_regex": 3}}}
        _g, out, err = _mc_quiet(m.load_platforms, Path(root), cfg=cfg)
        check("平台設定的警告不把換行與控制字元原樣印出去", "root 不存在" in err and "\x1b" not in err and not any(ln.startswith("[spec-gate") for ln in err.splitlines()), repr(err))
        (Path(root) / ".lumos/config.json").write_text('{"a":' * 200000 + "1" + "}" * 200000, encoding="utf-8")
        check("巢狀過深的本機設定 → 當沒宣告、不丟例外", m._choice_declared_here(root) == set(), "")
    finally:
        _ck_cleanup(*roots)


def t_choice_declared_reads_fail_blocks():
    """拿掉平台宣告又讀不到主線那一版(git 失敗)→ 擋;被推版本讀不懂又沒有主線可比 → 擋。判準來源:計劃 S7、S18。
    翻紅釘:_ChoicePushRun.declared 那三個條件各自改成不成立 → 各自紅。"""
    s1, h1 = _ckd_src(1, "k")
    fake = _cs_fake_sg({s1: h1})
    root = _ckd_repo({"src/App/A.cs": s1, ".lumos/config.json": '{"x": 1}'})
    broken = _ckd_repo({"src/App/A.cs": s1, ".lumos/config.json": "{壞"})
    m = _load_lumos_inproc()
    real_at, real_ref = m._choice_declared_at, m._choice_trusted_ref
    head = _ckd_git(root, "rev-parse", "HEAD")
    try:
        got, out = _ckd_push(root, fake, patch={"_choice_declared_at": lambda rr, ref, **k: (set(), "git-failed", "") if ref == head else real_at(rr, ref, **k)})
        check("讀被推版本的設定失敗 → 擋", len(got) == 1 and "被推版本的平台設定" in got[0], f"{got}\n{out}")
        got, out = _ckd_push(root, fake, patch={"_choice_declared_at": lambda rr, ref, **k: (set(), "git-failed", "") if ref != head else real_at(rr, ref, **k)})
        check("讀主線那一版的設定失敗 → 擋", len(got) == 1 and "主線那一版的平台設定" in got[0], f"{got}\n{out}")
        got, out = _ckd_push(root, fake, patch={"_choice_trusted_ref": lambda *a, **k: (None, True)})
        check("找主線那一版時 git 失敗 → 擋", len(got) == 1 and "主線那一版的平台設定" in got[0], f"{got}\n{out}")
        got, out = _ckd_push(broken, fake, patch={"_choice_trusted_ref": lambda *a, **k: (None, False)})
        check("被推版本讀不懂、沒有主線可比 → 擋", len(got) == 1 and "讀不懂" in got[0], f"{got}\n{out}")
        check("前置:換掉的兩支還原了", (m._choice_declared_at, m._choice_trusted_ref) == (real_at, real_ref), "")
    finally:
        _ck_cleanup(root, broken, fake)


def t_choice_light_not_printed_when_skipped_or_waived():
    """本來會擋、用單次略過過的,與靠逐檔放行過的,都不印 light;規格閘也會先講設定已無效。判準來源:計劃 S15、S16。
    翻紅釘:收尾那兩個 no_light 各自拿掉、推送入口不印那幾行 → 各自紅。"""
    import json as _j
    s1, h1 = _ckd_src(1, "k")
    fake = _cs_fake_sg({s1: h1})
    light = _ckd_light()
    root = _ckd_repo({"src/App/A.cs": s1})
    odd = _ckd_repo({"src/App/A.cs": _ckd_big5()})
    fine = _ckd_repo({"README.md": "改\n"})
    try:
        rc, out = _ckd_gate(fine, fake, patch=light)
        check("★對照★ 沒有東西要查 → 印 light", rc == 0 and "改動風險分級:light" in out, f"rc={rc}\n{out}")
        got = _ckd_push(root, fake, env={"LUMOS_SKIP_CHOICE": "1"})[0]
        check("略過本來會擋的 → 結果帶不准降 light", got == [] and got.no_light is True, f"{got} {got.no_light}")
        rc, out = _ckd_gate(root, fake, env={"LUMOS_SKIP_CHOICE": "1"}, patch=light)
        check("略過本來會擋的 → 不印 light", rc == 0 and "這次略過" in out and "改動風險分級:light" not in out, f"rc={rc}\n{out}")
        _ckd_put(odd, {".lumos/lint-waivers.json": _j.dumps({"waivers": [_ckd_file_row(odd, "src/App/A.cs")]}, ensure_ascii=False)})
        rc, out = _ckd_gate(odd, fake, patch=light)
        check("靠逐檔放行過的 → 不印 light", rc == 0 and "靠逐檔放行過的" in out and "改動風險分級:light" not in out, f"rc={rc}\n{out}")
        r = _ckd_outside("sys.argv=['lumos','--vault',os.environ['V'],'spec-gate','--push-check','main..HEAD','--repo',os.environ['R']]\nsys.exit(m.main())",
                         {"LUMOS_CHOICE_SINCE": "2099-01-01", "R": str(fine), "V": str(Path(fine) / _KSP_V)})
        check("推送入口會印設定已無效", "LUMOS_CHOICE_SINCE:" in r.stdout and "已無效" in r.stdout, f"rc={r.returncode}\n{r.stdout[-1200:]}\n{r.stderr[-600:]}")
    finally:
        _ck_cleanup(root, odd, fine, fake)


def t_choice_samples_hit_with_real_tool():
    """三個語言的對照樣本用真的語法樹工具都掃得到(樣本或規則包改壞時,每次推送都會被擋成「工具不能用」)。判準來源:計劃〈對照樣本〉。
    翻紅釘:樣本裡的比較改成註解 → 那個語言紅。"""
    if not _ktpack_sg():
        raise _SrcOnly("本機沒有 ast-grep,這段沒驗到(CI 有裝會照跑)")
    m = _load_lumos_inproc()
    for x in m._CHOICE_LANGS:
        ver, prob = m._choice_sample_check(Path("."), x)
        check(f"{x} 的對照樣本掃得到", bool(ver) and prob is None, f"{ver} {prob}")
    keep = m._CHOICE_LANGS["csharp"]["sample"]
    m._CHOICE_LANGS["csharp"]["sample"] = "// a < b\n"
    try:
        check("★對照★ 比較只在註解裡 → 講工具或規則不能用", (m._choice_sample_check(Path("."), "csharp")[1] or ("",))[0] == "tool", "")
    finally:
        m._CHOICE_LANGS["csharp"]["sample"] = keep


def t_choice_docs_match_block_behaviour():
    """說明跟行為對得上:兩份 README、主程式都沒有「沒裝語法樹工具就不查、只提醒」的舊說法;放行指令的說明列得出 choice-file。判準來源:計劃 S20。
    翻紅釘:任一處加回舊句 → 紅。"""
    top = Path(GRAPHCTL).resolve().parent.parent
    old = re.compile(r"when ast-grep is not installed|(?:沒裝|裝不起來|算不出來)[^\n。;]{0,30}只提醒|算不出來\(unverified\)")
    for name in ("README.md", "README.en.md"):
        hit = [ln.strip()[:200] for ln in (top / name).read_text(encoding="utf-8").split("\n") if old.search(ln)]
        check(f"{name}:沒有舊說法", not hit, str(hit))
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    seg = src[src.index("# ── 改動選擇點第三段:推送前那一道"):src.index("_CHOICE_BLANK_RE = ")]
    hit = [ln.strip()[:200] for ln in seg.split("\n") if old.search(ln)]
    check("主程式推送判定那一段:沒有舊說法", not hit, str(hit))
    r = subprocess.run([sys.executable, GRAPHCTL, "lint-waive", "--help"], capture_output=True, text=True, check=False)
    check("放行指令的說明列得出逐檔放行(放行鍵與 --diff 都寫到)", r.stdout.count("choice-file:") >= 3, r.stdout[-900:])
