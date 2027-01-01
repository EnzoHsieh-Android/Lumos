# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_loosened:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821


# ═══ 有設定讓檢查變鬆時要講出來(Projects/檢查變鬆要講出來_計劃)═══
def _lsn_env(**kw):
    """暫時改環境變數(值 None=拿掉),離開時還原。"""
    import contextlib
    from unittest import mock

    @contextlib.contextmanager
    def cm():
        with mock.patch.dict(_os_mod.environ, {k: v for k, v in kw.items() if v is not None}):
            for k in (k for k, v in kw.items() if v is None):
                _os_mod.environ.pop(k, None)
            yield
    return cm()


def _lsn_repo():
    """合約測試的現場:Pay 寫完整路徑、Hop 只連到 Pay(隔一層)、Bare 只寫裸檔名,三篇各綁一支測試。"""
    d = _mk_bound_tests_repo(tempfile.mkdtemp(prefix="gctl-lsn-"))
    kg = Path(d) / "docs" / "x-knowledge" / "Systems"
    for name, body in (("Hop", "關聯 [[Systems/Pay]]。"), ("Bare", "入口在 `pay.py`。")):
        (kg / f"{name}.md").write_text(f"---\ntype: system\nstatus: doing\nsummary: |-\n  KEY:★INVARIANT★ {name} 的合約 [test:t_{name.lower()}] [audit:x/2026-08-22]\n---\n"
                                       f"# {name}\n{body}\n", encoding="utf-8")
    src = Path(d) / "tests" / "test_pay.py"
    src.write_text(src.read_text(encoding="utf-8") + "\n\ndef t_hop():\n    assert True\n\n\ndef t_bare():\n    assert True\n", encoding="utf-8")
    for a in (("add", "-A"), ("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "notes", "--no-verify")):
        subprocess.run(["git", "-C", str(d), *a], capture_output=True, check=True)
    app = Path(d) / "app" / "pay.py"
    app.write_text("def charge(x):\n    return x + 0\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(d), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qam", "change", "--no-verify"], capture_output=True, check=True)
    return Path(d)


def t_tuning_knobs_ignored_by_gates():
    """[檢查變鬆要講出來 S1] 推送用的檢查一律用旋鈕的內建值。判準來源:計劃預期值表 S1 六列。
    翻紅釘:讀法改回直接讀環境 → ②紅;某個旋鈕漏接 → ③紅;靜態檢查拿掉 → ⑤紅。"""
    m = _load_lumos_inproc()
    knobs = sorted(getattr(m, "_ENV_KNOB", ()))
    check("S1 登記表讀得到旋鈕(讀到 0 個等於沒測)", len(knobs) == 16, str(knobs))
    root = _lsn_repo()

    def picked():
        items, why = m._bound_tests_for_diff(root, "HEAD~1..HEAD")
        return sorted(i[2] for i in items or []), why
    try:
        base = picked()
        check("★前置★ 現場選到隔一層與裸檔名那兩支", base[0] == ["t_bare", "t_hop", "t_pay_ok"], str(base))
        bad = []
        for k in knobs:
            for v in ("0", "99"):
                with _lsn_env(**{k: v}):
                    if picked() != base:
                        bad.append((k, v, picked()))
        check("S1 每個旋鈕設成 0 與 99,選到的測試跟沒設時一樣", bool(knobs) and not bad, str(bad[:4]))
        for k, gone in (("LUMOS_IMPACT_PIN_HOP", "t_hop"), ("LUMOS_IMPACT_BASENAME_MATCH", "t_bare")):
            with _lsn_env(**{k: "0"}), m._knobs_from_env():
                got = picked()
            check(f"★對照★ 打開開關再設 {k}=0 → 少了 {gone}(現場真的受影響)", gone not in got[0], str(got))
        for k in knobs:
            with _lsn_env(**{k: "7"}):
                off = m._impact_knob(k, 3)
                with m._knobs_from_env():
                    on = m._impact_knob(k, 3)
                check(f"S1 {k}:開關關著回內建值、打開回設的值、離開後又關著", (off, on, m._impact_knob(k, 3)) == (3, 7, 3), f"{off} {on}")
        try:
            m._impact_knob("LUMOS_IMPACT_NOPE", 1)
            unknown = "沒擋"
        except KeyError:
            unknown = "擋"
        check("S1 沒登記的旋鈕名直接丟例外", unknown == "擋", unknown)
    finally:
        shutil.rmtree(root, ignore_errors=True)
    # 每支檔有家:筆記用裸檔名寫了別人家的檔
    root = _nh_repo({"node_home": {"gate": "on"}})
    try:
        _nh_file(root, "src/pay.py")
        _nh_file(root, "src/other.py")
        _nh_node(root, "Pay", about=["src/pay.py"], body="在 `src/pay.py`。")
        _nh_node(root, "Other", about=["src/other.py"], body="在 `src/other.py`。")
        _nh_commit(root, "init")
        _nh_node(root, "Other", about=["src/other.py"], body="在 `src/other.py`,收款看 `pay.py`。")
        _nh_commit(root, "bare")

        def home(**kw):
            r = subprocess.run([sys.executable, GRAPHCTL, "home", "check", "--diff", "HEAD~1..HEAD", "--repo", str(root)], capture_output=True, text=True,
                               env={**_os_mod.environ, **kw})
            return r.returncode, "pay.py" in r.stdout + r.stderr, (r.stdout + r.stderr)[-500:]
        knobs = sorted(_load_lumos_inproc()._ENV_KNOB)
        a, b = home(), home(LUMOS_IMPACT_BASENAME_MATCH="0")
        for v in ("0", "99"):
            c = home(**dict.fromkeys(knobs, v))
            check(f"S1 {len(knobs)} 個旋鈕一起設成 {v} → 每支檔有家照樣擋下", len(knobs) > 0 and c[0] == 1 and c[1], str(c))
        check("★前置★ 裸檔名寫別人家的檔 → 每支檔有家擋下", a[0] == 1 and a[1], str(a))
        check("S1 設了 LUMOS_IMPACT_BASENAME_MATCH=0 → 照樣擋下", b[0] == 1 and b[1], str(b))
    finally:
        shutil.rmtree(root, ignore_errors=True)
    head = _ckd_head()
    for label, line in (("用 get 讀", 'os.environ.get("LUMOS_IMPACT_HOME", 1)'), ("用中括號讀", 'os.environ["LUMOS_RANK_MOC_MULT"]')):
        got = _ckd_env_scan(head + f"\n\ndef _planted(n):\n    return {line}\n", _ckd_reg(m))
        check(f"S1 別的函式直接讀旋鈕({label})→ 紅並指出哪一行", len(got) == 1 and "直接讀旋鈕" in got[0] and "行" in got[0], str(got))


def t_tuning_knobs_work_offline():
    """[檢查變鬆要講出來 S2] 離線評分走的三個入口照環境的旋鈕算。判準來源:計劃預期值表 S2。
    翻紅釘:指令分派拿掉打開開關那一層 → 那個入口的那條紅。"""
    import json as _j
    root = _lsn_repo()
    try:
        def ask(*a, **kw):
            r = subprocess.run([sys.executable, GRAPHCTL, *a], capture_output=True, text=True, cwd=str(root), env={**_os_mod.environ, **kw})
            return _j.loads(r.stdout.strip().splitlines()[-1])
        imp = ("impact", "--file", "app/pay.py", "--ranked", "--json", "--repo", str(root))

        def pins(d):
            return sorted(x["node"] for x in d["results"] if x.get("pinned"))
        a, b = pins(ask(*imp)), pins(ask(*imp, LUMOS_IMPACT_PIN_HOP="0"))
        check("S2 impact --file 設了 LUMOS_IMPACT_PIN_HOP=0 → 隔一層那篇不再是必看", any("Hop" in x for x in a) and not any("Hop" in x for x in b), f"{a}\n{b}")
        kg = root / "docs" / "x-knowledge"
        (kg / "MOC").mkdir()
        (kg / "MOC" / "收款.md").write_text("---\ntype: moc\n---\n# 收款索引\n", encoding="utf-8")

        def score(**kw):
            return [x["score"] for x in ask("search", "收款索引", "--json", **kw)["results"] if "收款" in x["node"]]
        a, b = score(), score(LUMOS_RANK_MOC_MULT="1.0")
        check("S2 search 設了 LUMOS_RANK_MOC_MULT=1.0 → 索引頁分數變高", bool(a) and bool(b) and b[0] > a[0], f"{a} {b}")
        (kg / "Systems" / "收款甲.md").write_text("---\ntype: system\n---\n# 收款甲\n看 [[MOC/收款]]。\n", encoding="utf-8")

        def reco(**kw):
            return [x["score"] for x in ask("context", "Systems/收款甲", "--recommend", "--json", "--min-score", "0", **kw)["recommend"] if "收款" in str(x.get("node", x))]
        a, b = reco(), reco(LUMOS_RANK_MOC_MULT="0")
        check("S2 context --recommend 設了 LUMOS_RANK_MOC_MULT=0 → 索引頁分數變低", bool(a) and (not b or b[0] < a[0]), f"{a} {b}")
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _lsn_gov(root, gate="env-setting"):
    """→ (進版控那本的事件, 只留本機那本的事件),只取這個閘名。"""
    import json as _j

    def rows(name):
        p = Path(root) / "docs" / name
        return [e for e in (_j.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()) if e.get("gate") == gate] if p.is_file() else []
    return rows(".governance-log.jsonl"), rows(".governance-local.jsonl")


def _lsn_push_cmds(root):
    """推送前會點名的兩條路:規格閘那一步、沒有圖譜時改走的那一步。"""
    rng = ("HEAD~1..HEAD",)
    return (("規格閘", ("spec-gate", "--push-check", *rng, "--repo", str(root))),
            ("只問選擇點", ("code-loop", "check", "--choice-only", "測試", "--diff", *rng, "--repo", str(root))))


def t_tuning_knobs_named_on_push():
    """[檢查變鬆要講出來 S3] 推送時旋鈕有設 → 點名、只留本機的治理帳一筆、進版控那本沒有。判準來源:計劃預期值表 S3。
    翻紅釘:兩條路任一條漏叫 → 那一條紅;帳沒登記成只留本機 → 進版控那條紅。"""
    root = _lsn_repo()
    clean = {k: v for k, v in _os_mod.environ.items() if not k.startswith(("LUMOS_IMPACT_", "LUMOS_RANK_")) and k != "LUMOS_TEST_TIMEOUT"}
    try:
        for i, (label, cmd) in enumerate(_lsn_push_cmds(root), 1):
            r = subprocess.run([sys.executable, GRAPHCTL, *cmd], capture_output=True, text=True, cwd=str(root), env=clean)
            check(f"★對照★ {label}:沒設旋鈕 → 不點名、不記帳", "旋鈕" not in r.stdout and len(_lsn_gov(root)[1]) == i - 1, r.stdout + r.stderr[-300:])
            r = subprocess.run([sys.executable, GRAPHCTL, *cmd], capture_output=True, text=True, cwd=str(root), env={**clean, "LUMOS_IMPACT_PIN_HOP": "0", "LUMOS_RANK_MOC_MULT": "1"})
            tracked, local = _lsn_gov(root)
            line = [x for x in r.stdout.splitlines() if "LUMOS_IMPACT_PIN_HOP" in x]
            check(f"S3 {label}:一行點名設了的那兩個、講推送不認", len(line) == 1 and "LUMOS_RANK_MOC_MULT" in line[0] and "不認" in line[0] and "已記進本機帳" in line[0] and "LUMOS_IMPACT_HOME" not in line[0], r.stdout + r.stderr[-300:])
            check(f"S3 {label}:只留本機的帳多一筆 ignored、進版控那本沒有",
                  len(local) == i and local[-1]["kind"] == "ignored" and "LUMOS_IMPACT_PIN_HOP" in local[-1]["note"] and not tracked, f"{local}\n{tracked}")
        shutil.rmtree(root / "docs")
        r = subprocess.run([sys.executable, GRAPHCTL, *cmd], capture_output=True, text=True, cwd=str(root), env={**clean, "LUMOS_IMPACT_PIN_HOP": "0", "LUMOS_TEST_TIMEOUT": "600"})
        check("S3 沒有 docs/ → 旋鈕與逾時各點名一次,都講沒有留下紀錄", r.stdout.count("沒有留下紀錄") == 2 and "已記進" not in r.stdout, r.stdout + r.stderr[-300:])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_cloud_env_single_reader():
    """[檢查變鬆要講出來 S7] 主程式與掛鉤裡,雲端變數只准從判斷雲端的那一支讀。判準來源:計劃預期值表 S7。
    翻紅釘:掃描不看雲端變數 → 種壞的幾條全紅。"""
    m = _load_lumos_inproc()
    reg = _ckd_reg(m)
    got = [x for x in _ckd_main_scan()[0] if "雲端變數" in x]
    check("★對照★ 主程式只有判斷雲端的那一支在讀", got == [], str(got))
    head = _ckd_head()
    check("★前置★ 開頭那一段含判斷雲端的那一支、沒有違規", "def _in_ci(" in head and _ckd_env_scan(head, reg) == [], "")
    for label, line in (("用 get 讀 CI", 'os.environ.get("CI")'), ("用中括號讀", 'os.environ["GITHUB_ACTIONS"]'), ("問在不在", '"CI" in os.environ')):
        got = _ckd_env_scan(head + f"\n\ndef _planted(n):\n    return {line}\n", reg)
        check(f"S7 別的函式直接讀({label})→ 紅並指出哪一行", len(got) == 1 and "雲端變數" in got[0] and "行" in got[0], str(got))
    for label, line in (("殼層", 'if [ -n "${CI:-}" ]; then'), ("殼層不加大括號", 'x="$GITHUB_ACTIONS"'), ("掛鉤裡的 Python", 'os.environ.get("CI")')):
        got = _ckd_env_scan(line + "\n", reg, "pre-push")
        check(f"S7 掛鉤裡直接讀({label})→ 紅", len(got) == 1 and "雲端變數" in got[0], str(got))


def _lsn_bound(root, method, **env):
    """真的跑一次合約測試的執行函式 → (判定, 說明, 印到錯誤輸出的字)。"""
    import contextlib
    import io
    m, err = _load_lumos_inproc(), io.StringIO()
    items = [i for i in m._bound_tests_for_diff(root, "HEAD~1..HEAD")[0] or [] if i[2] == method]   # 平台名照選測試的那支給的,不自己猜
    with _lsn_env(**env), contextlib.redirect_stderr(err):
        res, why = m._run_bound_tests(str(root), items)
    return res[0][3] if res else None, (res[0][4] if res else why), err.getvalue()


def t_test_timeout_override_visible():
    """[檢查變鬆要講出來 S9] 單支時限兩邊同一個讀法;放寬會講並記帳,縮短只講,寫錯照預設、不當掉。判準來源:計劃預期值表 S9 六列。
    翻紅釘:讀法改回 int 或 float(... or 0) → 小數、空字串、寫錯那幾列紅;執行器改回自己讀 → 最後一段紅。"""
    m = _load_lumos_inproc()
    rows = (("0", 0, True, True), ("600", 600, True, True), ("180.5", 180.5, True, True), ("1e3", 1000, True, True), ("86400", 86400, True, True),
            ("", 180, False, False), ("180", 180, False, False), (" 180 ", 180, False, False),
            ("0.5", 0.5, True, False), ("5", 5, True, False),
            ("abc", 180, True, False), ("nan", 180, True, False), ("inf", 180, True, False), ("-5", 180, True, False), ("10000000000", 180, True, False))
    for raw, secs, says, wide in rows:
        with _lsn_env(LUMOS_TEST_TIMEOUT=raw):
            got = m._test_timeout()
        check(f"S9 設成 {raw!r} → {secs:g} 秒、{'講' if says else '不講'}、{'算放寬' if wide else '不算放寬'}", (got[0], bool(got[1]), got[2]) == (secs, says, wide), str(got))
    with _lsn_env(LUMOS_TEST_TIMEOUT=None):
        check("★對照★ 沒設 → 180 秒、不講,跟執行器的預設同一個數", m._test_timeout() == (180.0, "", False) and m._TEST_TIMEOUT_DEFAULT == 180, str(m._test_timeout()))

    root = _lsn_repo()
    clean = {k: v for k, v in _os_mod.environ.items() if not k.startswith(("LUMOS_IMPACT_", "LUMOS_RANK_")) and k != "LUMOS_TEST_TIMEOUT"}
    try:
        n = 0
        for label, cmd in _lsn_push_cmds(root):
            for raw, wide, word in (("0", True, "不限時"), ("600", True, "寬"), ("5", False, "短"), ("abc", False, "照預設"), ("-5", False, "照預設"), ("180", False, None)):
                r = subprocess.run([sys.executable, GRAPHCTL, *cmd], capture_output=True, text=True, cwd=str(root), env={**clean, "LUMOS_TEST_TIMEOUT": raw})
                n += wide
                line = [x for x in r.stdout.splitlines() if "LUMOS_TEST_TIMEOUT" in x]
                tracked = _lsn_gov(root)[0]
                check(f"S9 {label}、設成 {raw} → {'講一句' if word else '不講'}、{'進版控的帳多一筆 loosened' if wide else '不記帳'}",
                      len(line) == (1 if word else 0) and (not word or word in line[0]) and ("已記進治理帳" in r.stdout) is wide and len(tracked) == n and all(e["kind"] == "loosened" for e in tracked)
                      and ("Traceback" not in r.stderr), f"rc={r.returncode} {line} {tracked}\n{r.stderr[-300:]}")
        # 合約測試真的照那個秒數判
        slow = root / "tests" / "run.py"
        slow.write_text("import sys, time\ntime.sleep(3 if sys.argv[1] == 't_hop' else 0)\nprint('1 passed in 0.01s')\n", encoding="utf-8")
        with _lsn_env(LUMOS_TEST_TIMEOUT=None):
            check("★對照★ 沒設 → 睡 3 秒的那支判綠", _lsn_bound(root, "t_hop")[0] == "green", str(_lsn_bound(root, "t_hop")))
        got = _lsn_bound(root, "t_hop", LUMOS_TEST_TIMEOUT="0.5")
        check("S9 設成 0.5 → 睡 3 秒的那支逾時判紅,不是不限時", got[0] == "red" and "超時" in got[1] and "LUMOS_TEST_TIMEOUT" in got[2], str(got))
        got = _lsn_bound(root, "t_hop", LUMOS_TEST_TIMEOUT="abc")
        check("S9 設成 abc → 照跑、判綠、講一句", got[0] == "green" and "照預設" in got[2], str(got))
        # 整套一起跑的指令:單支設 0.5 時仍至少 600 秒
        cfg = root / ".lumos" / "config.json"
        cfg.write_text(cfg.read_text(encoding="utf-8").replace("python3 tests/run.py {method}", "python3 tests/run.py t_hop"), encoding="utf-8")
        got = _lsn_bound(root, "t_hop", LUMOS_TEST_TIMEOUT="0.5")
        check("S9 整套一起跑的指令不受 0.5 影響(睡 3 秒照樣判綠)", got[0] == "green", str(got))
    finally:
        shutil.rmtree(root, ignore_errors=True)

    # 測試執行器:真的開一個,裡面放一支睡 3 秒的測試
    box = Path(tempfile.mkdtemp(prefix="gctl-lsn-runner-"))
    try:
        (box / "scripts" / "lumos_tests").mkdir(parents=True)
        shutil.copy(GRAPHCTL, box / "scripts" / "lumos")
        entry = box / "scripts" / "test_lumos.py"
        shutil.copy(Path(GRAPHCTL).resolve().parent / "test_lumos.py", entry)
        (box / "scripts" / "lumos_tests" / "test_zz.py").write_text("# ruff: noqa: F821\n_SIT_FROZEN_CATALOG = ''\n\n\ndef t_zz_slow():\n    import time\n    time.sleep(3)\n    check('睡完了', True)\n", encoding="utf-8")

        def go(raw):
            env = {**clean, **({} if raw is None else {"LUMOS_TEST_TIMEOUT": raw})}
            r = subprocess.run([sys.executable, str(entry), "-k", "t_zz_slow"], capture_output=True, text=True, env=env, timeout=120)
            return r.returncode, r.stdout + r.stderr
        rc, out = go(None)
        check("★對照★ 執行器沒設 → 過、上限印 180s、不講", rc == 0 and "超時上限 180s" in out and "LUMOS_TEST_TIMEOUT" not in out, out[-600:])
        rc, out = go("0.5")
        check("S9 執行器設成 0.5 → 逾時判紅(不是取整變成不限時)、講一句", rc == 1 and "超過 0.5s" in out and "LUMOS_TEST_TIMEOUT=0.5" in out, out[-600:])
        from concurrent.futures import ThreadPoolExecutor
        cases = (("180.5", "180.5s"), ("1e3", "1000s"), ("0", "0s"), ("abc", "180s"), ("-5", "180s"), ("10000000000", "180s"), ("", "180s"))
        with ThreadPoolExecutor(3) as pool:
            ran = list(pool.map(lambda c: go(c[0]), cases))
        for (raw, lim), (rc, out) in zip(cases, ran):
            check(f"S9 執行器設成 {raw!r} → 上限 {lim}、照跑、不當掉", rc == 0 and f"超時上限 {lim}" in out and "Traceback" not in out and ("LUMOS_TEST_TIMEOUT" in out) is bool(raw), out[-600:])
        (box / "scripts" / "lumos").write_text("這不是 Python(\n", encoding="utf-8")
        rc, out = go("0")
        check("S9 主程式壞掉時設成 0 → 照預設 180 秒,不變成不限時", "超時上限 180s" in out and "沒有用上" in out, out[-600:])
    finally:
        shutil.rmtree(box, ignore_errors=True)


def _lsn_stop_box(base):
    """收工兩支掛鉤的現場 → {掛鉤名: (跑一次收工的函式, repo 根, 假家目錄)}。
    寫法檢查:假 lumos 回「有一條新增告警」(沒關就會擋);筆記同步:程式檔改了、筆記沒動(沒關就會擋)。"""
    import json as _j
    env, home, repo, _lb = _slh_env(base / "lint")
    env.pop("LUMOS_SKIP_LINT_NEW", None)

    def lint(sid, env_extra=None, shell_tail=None, home_=None):
        e = dict(env, **(env_extra or {}), **({"HOME": str(home_)} if home_ else {}))
        _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": sid, "prompt_id": "p", "cwd": str(repo)}, dict(env, **({"HOME": str(home_)} if home_ else {})))
        _slh_plan(base / "lint", {"lint": {"rc": 1, "stdout": _slh_lint_json(("b" + sid + "0" * 16)[:16], [_slh_item()])}})
        return stop(_SLH_HOOK, {"hook_event_name": "Stop", "session_id": sid, "prompt_id": "p", "cwd": str(repo), "stop_hook_active": False}, e, repo, shell_tail)

    def stop(hook, payload, e, cwd, shell_tail):
        if shell_tail == "broken":      # 標準輸出是讀端已關的管線:寫進緩衝區不會出錯,送出去才會
            rd, wr = _os_mod.pipe()
            _os_mod.close(rd)
            try:
                return subprocess.run([sys.executable, str(hook)], input=_j.dumps(payload), stdout=wr, stderr=subprocess.PIPE, text=True, env=e, cwd=str(cwd), timeout=60)
            finally:
                _os_mod.close(wr)
        cmd = [sys.executable, str(hook)] if not shell_tail else ["/bin/sh", "-c", f'exec "$0" "$1" {shell_tail}', sys.executable, str(hook)]
        return subprocess.run(cmd, input=_j.dumps(payload), capture_output=True, text=True, env=e, cwd=str(cwd), timeout=60)

    sync = Path(base) / "sync"
    (sync / "docs" / "x-knowledge" / "Systems").mkdir(parents=True)
    (sync / "docs" / "x-knowledge" / "Systems" / "a.md").write_text("---\nname: a\n---\n", encoding="utf-8")
    (sync / "src").mkdir()
    (sync / "src" / "app.py").write_text("x=1\n", encoding="utf-8")
    for a in (("init", "-q"), ("add", "-A"), ("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "i")):
        subprocess.run(["git", "-C", str(sync), *a], capture_output=True, check=True)
    (sync / "src" / "app.py").write_text("x=2\n", encoding="utf-8")
    tp = Path(base) / "turn.jsonl"
    tp.write_text("\n".join(_j.dumps(x) for x in (
        {"type": "user", "message": {"role": "user", "content": "go"}},
        {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "tool_use", "name": "Edit", "input": {"file_path": str(sync / "src" / "app.py")}}]}})) + "\n", encoding="utf-8")
    hook = Path(GRAPHCTL).resolve().parent / "hooks" / "claude" / "check-graph-sync.py"

    def graph(sid, env_extra=None, shell_tail=None, home_=None):
        e = dict(env, **(env_extra or {}), HOME=str(home_ or home))
        return stop(hook, {"hook_event_name": "Stop", "session_id": sid, "transcript_path": str(tp), "cwd": str(sync), "stop_hook_active": False}, e, sync, shell_tail)
    return {"stop-lint-hook": (lint, repo, home), "stop-graph-sync-hook": (graph, sync, home)}


def _lsn_events(root, hook):
    import json as _j
    f = Path(root) / "governance" / "runtime" / "hook-events.jsonl"
    rows = [_j.loads(x) for x in f.read_text(encoding="utf-8").splitlines()] if f.is_file() else []
    return [(e["kind"], e.get("note", "")) for e in rows if e["hook"] == hook]


def _lsn_said(r):
    """收工輸出 → (標準輸出的 JSON 清單, 給使用者看的那句或空)。"""
    import json as _j
    out = [_j.loads(x) for x in r.stdout.splitlines() if x.strip()]
    return out, "".join(d.get("systemMessage", "") for d in out)


def t_stop_switches_say_so():
    """[檢查變鬆要講出來 S4] 收工檢查被開關關掉時講一句、記 off;同掛鉤同開關同工作階段只講一次,認不出或寫不進去就每次講。判準來源:計劃預期值表 S4 七列。
    翻紅釘:拿掉「帳寫不進去照講」「標記佔不到照講」「輸出失敗刪標記」「記過 off 不再記 ok」「例外照記」任一個 → 對應那條紅。"""
    import json as _j
    base = Path(tempfile.mkdtemp(prefix="gctl-lsn-stop-"))
    try:
        box = _lsn_stop_box(base)
        cases = [("stop-lint-hook", s) for s in ("LUMOS_STOP_LINT_OFF", "LUMOS_STOP_BLOCK_OFF", "LUMOS_SKIP_LINT_NEW")] + [("stop-graph-sync-hook", "LUMOS_STOP_BLOCK_OFF")]
        for hook, (run, root, _home) in box.items():
            out, said = _lsn_said(run("base"))
            check(f"★前置★ {hook} 沒關 → 真的擋停、不講被關掉", [d.get("decision") for d in out] == ["block"] and not said, str(out)[:300])
        for i, (hook, sw) in enumerate(cases):
            run, root, _home = box[hook]
            n = len([e for e in _lsn_events(root, hook) if e[0] == "off"])
            a, b = run(f"once{i}", {sw: "1"}), run(f"once{i}", {sw: "1"})
            oa, sa = _lsn_said(a)
            ob, sb = _lsn_said(b)
            check(f"S4 {hook} 設 {sw}:第一次講出開關名(畫面與除錯日誌都有)、標準輸出只有一個 JSON、不擋",
                  sw in sa and sw in a.stderr and len(oa) == 1 and "decision" not in oa[0] and a.returncode == 0, f"{a.stdout[:300]} {a.stderr[-300:]}")
            check(f"S4 {hook} 設 {sw}:同一工作階段第二次不講、照樣不擋", ob == [] and b.returncode == 0, b.stdout[:300])
            check(f"S4 {hook} 設 {sw}:兩次收工各一筆、都是 off、寫得出開關名", [e for e in _lsn_events(root, hook) if e[0] != "ok"][n:] == [("off", sw)] * 2, str(_lsn_events(root, hook)[-6:]))
        for hook, first, second in (("stop-lint-hook", "LUMOS_STOP_LINT_OFF", "LUMOS_SKIP_LINT_NEW"),):
            run = box[hook][0]
            run("swap", {first: "1"})
            check("S4 同一工作階段改設另一個開關 → 第二個照講", second in _lsn_said(run("swap", {second: "1"}))[1], "")
            both = _lsn_said(run("both", {first: "1", second: "1"}))[1]
            check("S4 兩個開關同時設 → 兩個都點名,講要全部拿掉", f"{first}=1、{second}=1" in both and "這 2 個" in both, both)
        for i, (hook, sw) in enumerate(cases):
            for v in ("0", "true", ""):
                out, said = _lsn_said(box[hook][0](f"val{i}{v}", {sw: v}))
                check(f"S4 {hook} 設 {sw}={v!r}(不是 1)→ 照擋停、只有一個 JSON、不講被關掉", [d.get("decision") for d in out] == ["block"] and not said, str(out)[:300])
        run, sync, home = box["stop-graph-sync-hook"]
        rows = len(_lsn_events(sync, "stop-graph-sync-hook"))
        r = run("lintoff", {"LUMOS_STOP_LINT_OFF": "1"})
        out, said = _lsn_said(r)
        check("S4 筆記同步檢查只設 LUMOS_STOP_LINT_OFF → 照擋停、只有一個 JSON、不講被關掉、記 ok",
              [d.get("decision") for d in out] == ["block"] and not said and _lsn_events(sync, "stop-graph-sync-hook")[rows:] == [("ok", "")], f"{r.stdout[:300]} {r.stderr[-200:]}")
        check("S4 筆記同步檢查被關掉時,原本的提醒照印", "知識筆記沒有跟著動" in run("still", {"LUMOS_STOP_BLOCK_OFF": "1"}).stderr, "")
        for hook, (run, root, home) in box.items():
            sw = {"LUMOS_STOP_BLOCK_OFF": "1"}
            check(f"S4 {hook} 沒有工作階段編號 → 兩次都講", all(_lsn_said(run("", sw))[1] for _ in range(2)), "")
            bad_home = base / f"home-{hook}"
            bad_home.mkdir()
            (bad_home / ".cache").write_text("不是資料夾", encoding="utf-8")
            check(f"S4 {hook} 標記寫不進去 → 兩次都講", all(_lsn_said(run("nomark", sw, home_=bad_home))[1] for _ in range(2)), "")
            _r = run("closed", sw, shell_tail=">&-")
            check(f"S4 {hook} 第一次輸出寫不出去 → 不當掉,再收工一次照講", _r.returncode == 0 and _lsn_said(run("closed", sw))[1] != "", f"{_r.returncode} {_r.stderr[-300:]}")
            run("broken", sw, shell_tail="broken")
            check(f"S4 {hook} 第一次輸出送到斷掉的管線 → 再收工一次照講", _lsn_said(run("broken", sw))[1] != "", "")
            box_dir = home / ".cache" / "lumos" / "stop-switch"
            before = set(box_dir.iterdir())
            run("own", sw)
            new = sorted(set(box_dir.iterdir()) - before)
            check(f"★前置★ {hook} 講過之後多一個標記檔", len(new) == 1 and new[0].is_file(), str(new))
            real = base / f"real-{hook}"
            real.write_text("別處的檔", encoding="utf-8")
            for label, put in (("資料夾", lambda p: p.mkdir()), ("連結", lambda p: p.symlink_to(real)), ("斷掉的連結", lambda p: p.symlink_to(base / "沒有這個檔"))):
                new[0].unlink()
                put(new[0])
                check(f"S4 {hook} 標記的位置是{label},不是自己的標記檔 → 兩次都講", all(_lsn_said(run("own", sw))[1] for _ in range(2)), "")
                if label == "資料夾":
                    new[0].rmdir()
                    new[0].write_text("", encoding="utf-8")
            check(f"S4 {hook} 沒有順著連結寫出去", real.read_text(encoding="utf-8") == "別處的檔" and not (base / "沒有這個檔").exists(), "")
            check(f"S4 {hook} 標記放自己的目錄,不混進擋停的標記", box_dir.is_dir() and any(box_dir.iterdir()) and not any("SWITCH" in x.name or "_OFF" in x.name for x in (home / ".cache" / "lumos" / "stop-block").iterdir()), "")
            shutil.rmtree(root / "governance", ignore_errors=True)
            (root / "governance").write_text("不是資料夾", encoding="utf-8")
            check(f"S4 {hook} 事件檔寫不進去 → 兩次都講", all(_lsn_said(run("nolog", sw))[1] for _ in range(2)), "")
            (root / "governance").unlink()

        import ast as _ast
        same = [[_ast.dump(n) for n in _ast.parse((Path(GRAPHCTL).resolve().parent / "hooks" / "claude" / f).read_text(encoding="utf-8")).body if isinstance(n, _ast.FunctionDef) and n.name == "_record_off"]
                for f in ("stop-lint-hook.py", "check-graph-sync.py")]
        check("S4 兩支鉤子請人記 off 的那支逐字相同", len(same[0]) == 1 and same[0] == same[1], str([len(x) for x in same]))
        import types as _ty
        from unittest import mock as _mock

        def boom(_switch):
            raise RuntimeError("壞了")
        ok_, bad = _ty.ModuleType("_hookevent"), _ty.ModuleType("_hookevent")
        ok_.record_off, bad.record_off = (lambda _switch: True), boom
        for f in ("stop-lint-hook.py", "check-graph-sync.py"):
            for label, stand_in, want in (("★前置★ 記得成", ok_, True), ("寫事件的那支讀不進來", None, False), ("寫事件的那支丟例外", bad, False)):
                with _mock.patch.dict(sys.modules, {"_hookevent": stand_in}), _mock.patch.object(sys, "path", list(sys.path)):
                    got = _load_hook_mod("lsn_off_" + f[:4], f)._record_off("LUMOS_X_OFF")
                check(f"S4 {f} {label} → 回{'記到' if want else '「沒記到」,每次都講'}", got is want, str(got))
        # 記了 off 之後丟例外、逾時:照樣另記一筆,不被 off 蓋掉
        import contextlib
        import io
        for tail, want in (("raise", ["off", "error"]), ("timeout", ["off", "timeout"]), ("", ["off"])):
            ev = _load_hook_mod("lsn_ev_" + (tail or "ok"), "_hookevent.py")
            root = base / ("ev-" + (tail or "ok"))
            root.mkdir()
            ev._root_from_cwd = lambda root=root: str(root)

            def main(ev=ev, tail=tail):
                ok = ev.record_off("LUMOS_X_OFF")
                if tail == "raise":
                    raise RuntimeError("壞了")
                if tail == "timeout":
                    ev.mark("timeout", "太久")
                return 0 if ok else 9
            with contextlib.redirect_stderr(io.StringIO()):
                rc = ev.guard("H", None, main, swallow=True)
            check(f"S4 記了 off 之後{ {'raise': '丟例外', 'timeout': '逾時'}.get(tail, '正常結束')} → 事件檔 {want}", [k for k, _ in _lsn_events(root, "H")] == want and rc == 0, str(_lsn_events(root, "H")))
        ev = _load_hook_mod("lsn_ev_bare", "_hookevent.py")
        check("S4 不是由 guard 帶起來的(不知道專案在哪)→ 回「沒記到」,呼叫端就會每次講", ev.record_off("LUMOS_X_OFF") is False, "")

        # 兩處讀法:中間夾了 ok,仍寫得出次數與開關名
        run, repo, _home = box["stop-lint-hook"]
        shutil.rmtree(repo / "governance", ignore_errors=True)
        for sid in ("r1", "r2"):
            run(sid, {"LUMOS_STOP_LINT_OFF": "1"})
        _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": "r2", "prompt_id": "p2", "cwd": str(repo)}, dict(_os_mod.environ, HOME=str(_home)))
        kinds = [k for k, _ in _lsn_events(repo, "stop-lint-hook")]
        check("★前置★ 最近一筆是 ok,off 在前面", kinds[-1] == "ok" and kinds.count("off") == 2, str(kinds))
        with open(repo / "governance" / "runtime" / "hook-events.jsonl", "a", encoding="utf-8") as fh:
            fh.write('[]\nnull\n"x"\n5\n')      # 是 JSON、卻不是一筆事件的行:下面兩處讀法要跳過,不能當掉
        verdict, note = _load_lumos_inproc()._hook_recent_ok(repo, "stop-lint-hook", _SLH_HOOK)
        check("S4 防護狀態寫得出被關掉的次數、開關名與最近時間", verdict == "ok" and "其中 2 次因為 LUMOS_STOP_LINT_OFF 沒做,最近一次" in note, f"{verdict} {note}")
        (repo / "docs" / "x-knowledge" / "Systems").mkdir(parents=True, exist_ok=True)
        (repo / "docs" / ".governance-log.jsonl").write_text('{"ts":"2026-06-01T09:00:00","commit":"a","gate":"check-s","kind":"warned","hard":false,"nodes":["N"]}\n', encoding="utf-8")   # 帳是空的時整張統計提前結束
        r = globals()["run"](repo / "docs" / "x-knowledge", "gov", "--since", "9999", "--stats", expect_rc=0)
        line = [x for x in r.stdout.splitlines() if "stop-lint-hook:" in x]
        check("S4 治理統計有「被關掉」次數與開關名", len(line) == 1 and "被關掉 2(LUMOS_STOP_LINT_OFF)" in line[0], f"{line} {r.stdout[-400:]} {r.stderr[-300:]}")
        f = repo / "governance" / "runtime" / "hook-events.jsonl"
        f.write_text("".join(_j.dumps({**_j.loads(x), "kind": "off", "note": "LUMOS_A_OFF"}) + "\n" if '"off"' in x else "" for x in f.read_text(encoding="utf-8").splitlines()), encoding="utf-8")
        verdict, note = _load_lumos_inproc()._hook_recent_ok(repo, "stop-lint-hook", _SLH_HOOK)
        check("S4 只有 off、沒有 ok → 不算跑過,照樣寫出被關掉", verdict == "stale" and "2 次因為 LUMOS_A_OFF 沒做" in note, f"{verdict} {note}")
        import datetime as _dt
        now, one = _dt.datetime.now().astimezone(), _j.loads(f.read_text(encoding="utf-8").splitlines()[0])
        ages = (_dt.timedelta(hours=3), _dt.timedelta(hours=1), _dt.timedelta(hours=2), _dt.timedelta(days=30))
        f.write_text("".join(_j.dumps({**one, "ts": (now - a).isoformat(timespec="seconds")}) + "\n" for a in ages), encoding="utf-8")
        verdict, note = _load_lumos_inproc()._hook_recent_ok(repo, "stop-lint-hook", _SLH_HOOK)
        check("S4 七天以前的不算;「最近一次」是最新那筆的時間", "其中 3 次" in note and (now - ages[1]).strftime("最近一次 %Y-%m-%d %H:%M") in note, note)
    finally:
        shutil.rmtree(base, ignore_errors=True)


# 單次略過的讀取點裡,不配現場的:{(設定名, 讀它的函式): 理由}
_LSN_ONCE_EXEMPT = {
    ("LUMOS_SKIP_LINT_NEW", "_lint_new_wt_verdict"): "工作目錄模式只有收工掛鉤會叫;掛鉤在叫它之前就讀同一個開關、講完返回(t_stop_switches_say_so 守)",
    ("LUMOS_SKIP_CHOICE", "_choice_ci_judge"): "雲端補查不認單次略過,設了反而擋下(t_choice_ci_no_skip_no_write 守)",
    ("LUMOS_SKIP_CHOICE", "_ChoicePushRun.close"): "只影響測試範圍要不要縮小,沒有略過檢查;真的略過在 skip_once",
}
# 名字帶 SKIP 或以 _OFF 結尾、卻不是「單次略過一道檢查」的
_LSN_NAME_EXEMPT = {
    "LUMOS_ENTRY_HOOK_OFF": "只關開場提醒,不是檢查",
    "LUMOS_STOP_BLOCK_OFF": "收工開關,t_stop_switches_say_so 守", "LUMOS_STOP_LINT_OFF": "收工開關,t_stop_switches_say_so 守",
    "LUMOS_SKIP_CHOICE_MERGE": "只關加速", "LUMOS_SKIP_CHOICE_CS_REUSE": "只關加速", "LUMOS_SKIP_CHOICE_INFECT": "只關觀測",
    "LUMOS_SKIP_CLAUDE_PLUGIN": "只是不裝外掛",
    "LUMOS_SKIP": "不是設定:字首", "LUMOS_SKIP_": "不是設定:字首", "LUMOS_SKIP_MARK": "不是設定:shell 變數",
}


def _lsn_once_gaps(names, sites, scenes, exempt):
    """單次略過的登記、讀取點、現場三邊對不上的地方。"""
    want = {(n, fn) for n in names for fn in sites.get(n, ())}
    return ([f"{n}:主程式裡找不到讀它的地方" for n in sorted(names) if not sites.get(n)]
            + [f"{n} 在 {fn} 被讀,沒有現場也不在例外表" for n, fn in sorted(want - set(scenes) - set(exempt))]
            + [f"{n} 在 {fn}:現場或例外表寫了,主程式已經沒有這個讀取點" for n, fn in sorted((set(scenes) | set(exempt)) - want)])


def _lsn_name_gaps(others):
    """單次略過以外的登記裡,名字看起來像略過開關、例外表沒寫理由的;例外表多寫的也算。"""
    like = {n for n in others if "SKIP" in n or n.endswith("_OFF")}
    return sorted(like ^ set(_LSN_NAME_EXEMPT))


def _lsn_once_scenes(td):
    """{(設定名, 讀它的函式): 建現場的函式};建出來是 (專案根, 帳上的閘名, 推送掛鉤用哪個子命令叫它或 None, 跑一次(env) → (擋了嗎, 輸出))。
    每個現場不略過時都真的會擋。"""
    def cli(*args, cwd, env):
        r = subprocess.run([sys.executable, GRAPHCTL, *args], capture_output=True, text=True, cwd=str(cwd), env=_e2eg_env(env), timeout=150)
        return r.returncode == 1, r.stdout + r.stderr

    def bound():
        root = Path(_mk_bound_tests_repo(tempfile.mkdtemp(prefix="bt-", dir=td)))
        (root / "tests" / "RED").write_text("", encoding="utf-8")
        return root, "bound-tests", "code-loop", lambda env: cli("code-loop", "check", "--diff", "HEAD~1..HEAD", cwd=root, env=env)

    def marker():
        root = Path(_mk_bound_tests_repo(tempfile.mkdtemp(prefix="cl-", dir=td)))
        (root / "app" / "pay.py").write_text("def charge(x):\n    f = open('/dev/null')\n    return abs(x)\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qam", "high", "--no-verify"], capture_output=True, check=True)
        return root, "code-loop", "code-loop", lambda env: cli("code-loop", "check", "--diff", "HEAD~1..HEAD", cwd=root, env=env)

    def lint():
        root, git = _lng_repo()
        _lng_declare(root, [_lng_fake_linter(Path(tempfile.mkdtemp(prefix="ln-", dir=td)), "k.py", [["BAD", "R", "x"]])])
        (root / "docs" / "x-knowledge").mkdir(parents=True)
        (root / "docs" / "x-knowledge" / ".keep").write_text("", encoding="utf-8")
        for body in ("a = 1\n", "a = 1\nBAD = 2\n"):
            (root / "app.py").write_text(body, encoding="utf-8")
            git("add", "-A")
            git("commit", "-m", "c")
        return root, "lint-new", "code-loop", lambda env: cli("code-loop", "check", "--diff", "HEAD~1..HEAD", cwd=root, env=env)

    def e2e():
        root = _e2eg_proj(tempfile.mkdtemp(prefix="e2-", dir=td), vault=True)
        _e2eg_commit(root, {"app/src/main/A.kt": "a2\n"})
        return root, "android-e2e", "code-loop", lambda env: cli("code-loop", "check", "--keep-going", "--at-sha", "HEAD", "--branch", "feat", "--diff", "main..HEAD", cwd=root, env=env)

    def fix():
        root, v, base, _head = _fc_env()
        _fc_ledger(root, v)
        _fc_record(root, base, [_fc_group(tests=["t_nosuch"])])

        def go(env):
            r = _fc_check(root, v, env_extra=env)
            return r.returncode == 1, r.stdout + r.stderr
        return root, "fix-check", None, go

    def room():
        root = _rg_repo()
        _rg_v2(root, mig=None)
        _nh_commit(root, "bad")
        return root, "room-guard", "room-guard", lambda env: _lsn_rc1(_rg(root, env=env))

    def shape():
        root = _ns_repo()
        _ns_note(root, summary="FACT:現在有三支程式")
        _ns_stage(root)
        return root, "note-shape", "note-shape", lambda env: _lsn_rc1(_ns(root, env=env))

    def audit():
        root, base = _na_repo(cfg={"note_audit": {"gate": "block"}})
        _na_body(root, ["甲行"])
        _nh_commit(root, "add")
        return root, "note-audit", "note-audit", lambda env: _lsn_rc1(_na(root, "check", "--diff", f"{base}..HEAD", env=env))

    def reread():
        root, base = _rr_repo()
        _rr_touch(root, "src/a.py", "a21 = 21")
        _rr_touch(root, _rr_note("A"), "A 追加")
        _nh_commit(root, "c")

        def go(env):
            rc, o, e, _ev = _rrb_check(root, "--gate", rng=f"{base}..{_na_head(root)}", env=env)
            return rc == 1, o + e
        return root, "note-reread", "note-audit", go

    def drift():
        root = _dr_repo(cfg={"drift_check": {"gate": "block"}})
        g = root / _DR_VAULT / "Verification" / "G.md"
        g.parent.mkdir(exist_ok=True)
        g.write_text(_dr_guard_text("pending"), encoding="utf-8")
        _nh_commit(root, "base")
        g.write_text(_dr_guard_text("pass"), encoding="utf-8")
        _nh_commit(root, "settle")
        return root, "drift-check", "drift", lambda env: _lsn_rc1(_dr(root, "check", "--diff", "HEAD~1..HEAD", env=env))

    def secret(broken=False):
        root, helper = _ss_repo("block"), _ss_helper()
        sha, _tok = _ss_leak(root)
        if not broken:
            _ss_plan(helper, scanned=1, hits=[_ss_hit(sha, "conf/app.env", 1)])
            return root, "secret-scan", "secret-scan", lambda env: _lsn_rc1(_ss_run(root, *_ss_push(root), helper=helper, env=env))
        m, args = _load_lumos_module(), _ss_push(root)

        def crash(_r, _g, _p, _f, _s, ctx):
            ctx["mode"] = "block"
            raise KeyError("判到一半當掉")
        m._ss_main = crash
        return root, "secret-scan", "secret-scan", lambda env: _lsn_rc1(_ss_inproc(m, root, helper=helper, env=env, diff_range=args[1], push_remote="origin", pushed_ref="refs/heads/feat"))

    def contract(broken=False):
        root, helper = _cd_repo(), _cd_helper()
        _cd_change(root)
        _cd_plan(helper, rc=1, out=[_cd_item()])
        if not broken:
            return root, "contract-diff", "contract-diff", lambda env: _lsn_rc1(_cd_run(root, *_ss_push(root), helper=helper, env=env))
        m = _load_lumos_module()

        def crash(_r, _g, _p, _f, _s, ctx):
            ctx["mode"] = "block"
            raise KeyError("判到一半當掉")
        m._cd_main = crash
        return root, "contract-diff", "contract-diff", lambda env: _lsn_rc1(_cd_inproc(m, root, helper=helper, env=env, **_cd_pkw(root)))

    def efguard(broken=False):
        p = _Efg()
        p.db["owed"] = [_efg_op("AddColumn Customer.Phone")]      # 模型改了、沒產升級檔
        p.write({"ShopDb.cs": "using Microsoft.EntityFrameworkCore;\nnamespace Shop;\npublic class ShopDb : DbContext { public int Phone; }\n"})
        p.commit("model")

        def go(env):
            if not broken:
                r = subprocess.run([sys.executable, GRAPHCTL, *p.argv()], capture_output=True, text=True, cwd=str(p.root), env=p.env(**env), timeout=150)
                return r.returncode == 1, r.stdout + r.stderr
            import contextlib
            import io
            from unittest import mock
            m, buf, a = _load_lumos_module(), io.StringIO(), p.argv()

            def crash(_r, _g, _p, _f, _s, ctx):
                ctx["mode"] = "block"
                raise KeyError("判到一半當掉")
            m._efg_main = crash
            with mock.patch.dict(_os_mod.environ, p.env(**env), clear=True), contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                rc = m.cmd_ef_guard(repo=str(p.root), diff_range=a[2], push_remote=a[4], pushed_ref=a[6])
            return rc == 1, buf.getvalue()
        return p.root, "ef-guard", "ef-guard", go

    def dotnet(cmd):
        files = {"src/App/App.csproj": _css_proj(vulns=[_css_vuln()])} if cmd == "vuln-scan" else _css_app(red={_CSS_T[0]: ["api:公開:GET /x → 沒登入也打得到"]})
        root = _css_repo(files, **{"vuln" if cmd == "vuln-scan" else "checks": "block"})
        tool = _css_tool()
        return root, cmd, cmd, lambda env: _lsn_rc1(_css_run(cmd, root, tool, push=True, env=env))

    def choice():
        s1, h1 = _ckd_src(1, "k")
        fake = _cs_fake_sg({s1: h1})
        root = _ckd_repo({"src/App/A.cs": s1})

        def go(env):
            got, out = _ckd_push(root, fake, env=env)
            return bool(got), out + "\n".join(str(x) for x in got or [])      # 擋下的說明在回傳值裡,不在印出來的字裡
        return root, "choice-kill", "spec-gate", go
    return {("LUMOS_SKIP_BOUND_TESTS", "_bound_tests_check"): bound, ("LUMOS_SKIP_CODE_LOOP", "_codeloop_marker_skipped"): marker,
            ("LUMOS_SKIP_LINT_NEW", "_lint_new_verdict"): lint, ("LUMOS_SKIP_ANDROID_E2E", "_e2e_gate_escape"): e2e,
            ("LUMOS_SKIP_FIX_CHECK", "cmd_loop_fix_check"): fix, ("LUMOS_SKIP_ROOM_GUARD", "_rg_precheck"): room,
            ("LUMOS_SKIP_NOTE_SHAPE", "cmd_note_shape"): shape, ("LUMOS_SKIP_NOTE_AUDIT", "cmd_note_audit_check"): audit,
            ("LUMOS_SKIP_REREAD_CHECK", "cmd_note_audit_reread_check"): reread, ("LUMOS_SKIP_DRIFT_CHECK", "cmd_drift_check"): drift,
            ("LUMOS_SKIP_SECRET_SCAN", "_ss_main"): secret, ("LUMOS_SKIP_SECRET_SCAN", "_ss_guarded"): lambda: secret(True),
            ("LUMOS_SKIP_CONTRACT_DIFF", "_cd_main"): contract, ("LUMOS_SKIP_CONTRACT_DIFF", "cmd_contract_diff"): lambda: contract(True),
            ("LUMOS_SKIP_EF_GUARD", "_efg_main"): efguard, ("LUMOS_SKIP_EF_GUARD", "cmd_ef_guard"): lambda: efguard(True),
            ("LUMOS_SKIP_VULN_SCAN", "_dn_skip_once"): lambda: dotnet("vuln-scan"), ("LUMOS_SKIP_DOTNET_CHECKS", "_dn_skip_once"): lambda: dotnet("dotnet-checks"),
            ("LUMOS_SKIP_CHOICE", "_ChoicePushRun.skip_once"): choice}


def _lsn_rc1(got):
    return got[0] == 1, got[1]


def t_skip_once_all_say_and_log():
    """[檢查變鬆要講出來 S6] 每一個單次略過、每一個讀它的地方:設了就不擋、畫面講是哪個設定、治理帳多一筆;那句話經過真的推送掛鉤還在。
    新加的略過沒登記現場就紅。判準來源:計劃預期值表 S6 與協調者條件 4。
    翻紅釘:任一道的那句話或那筆帳拿掉 → 對應那條紅;掛鉤轉印樣式拿掉代碼審留痕那一段 → 掛鉤那條紅。"""
    import json as _j
    m = _load_lumos_inproc()
    names, sites = set(m._ENV_SKIP_ONCE), _ckd_main_scan()[1]
    td = Path(tempfile.mkdtemp(prefix="gctl-lsn-once-"))
    try:
        scenes = _lsn_once_scenes(td)
        gaps = _lsn_once_gaps(names, sites, scenes, _LSN_ONCE_EXEMPT)
        check("S6 登記表讀得到單次略過(讀到 0 個等於沒測)", len(names) == 16, str(sorted(names)))
        check("S6 每個略過、每個讀取點都有現場或寫了理由的例外", gaps == [], str(gaps))
        others = set(m._ENV_TEST_ONLY) | set(m._ENV_USER) | set(m._ENV_KNOB) | set(m._ENV_INTERNAL) | set(m._ENV_NOT_SETTING)
        check("S6 名字像略過開關卻登記在別類的,都寫了理由", _lsn_name_gaps(others) == [], str(_lsn_name_gaps(others)))

        # 種壞的:漏了就要抓得到
        check("S6 種壞:多登記一個沒人讀的略過 → 抓到", _lsn_once_gaps(names | {"LUMOS_SKIP_ZZ"}, sites, scenes, _LSN_ONCE_EXEMPT) == ["LUMOS_SKIP_ZZ:主程式裡找不到讀它的地方"], "")
        check("S6 種壞:略過開關登記到「使用者可以設」那一類 → 抓到", _lsn_name_gaps(others | {"LUMOS_SKIP_ZZ"}) == ["LUMOS_SKIP_ZZ"] and _lsn_name_gaps(others | {"LUMOS_ZZ_OFF"}) == ["LUMOS_ZZ_OFF"], "")
        for label, more in (("直接寫名字", "    return os.environ.get('LUMOS_SKIP_CHOICE')\n"), ("透過大寫常數", "    return os.environ.get(_ZZ)\n")):
            seen = {}
            _ckd_env_scan(_ckd_head() + "\n_ZZ = 'LUMOS_SKIP_CHOICE'\n\n\ndef zz_new_skip():\n" + more, _ckd_reg(m), sites=seen)
            grown = {**sites, "LUMOS_SKIP_CHOICE": sites["LUMOS_SKIP_CHOICE"] | seen.get("LUMOS_SKIP_CHOICE", set())}
            check(f"S6 種壞:多一個讀取點沒配現場({label})→ 抓到", _lsn_once_gaps(names, grown, scenes, _LSN_ONCE_EXEMPT) == ["LUMOS_SKIP_CHOICE 在 zz_new_skip 被讀,沒有現場也不在例外表"], str(seen))

        said = {}
        def play(key):
            root, gate, hook_cmd, go = scenes[key]()
            first = go({})
            before = len([e for e in _lsn_gov(root, gate)[0] if e["kind"] == "skipped-env"])
            second = go({key[0]: "1"})
            rows = [e for e in _lsn_gov(root, gate)[0] if e["kind"] == "skipped-env"]
            return first, second, rows, len(rows) - before, hook_cmd
        # 會在程序內換環境變數或標準輸出的七個排在後面一個一個跑,其餘都是獨立子程序,同時跑
        from concurrent.futures import ThreadPoolExecutor
        apart = [k for k in sorted(scenes) if k[1] not in ("_ChoicePushRun.skip_once", "_cd_main", "cmd_contract_diff", "_ss_guarded", "_dn_skip_once", "cmd_ef_guard")]
        with ThreadPoolExecutor(4) as pool:
            got = dict(zip(apart, pool.map(play, apart)))
        for (sw, fn) in sorted(scenes):
            (blocked, out), (blocked2, out2), rows, more, hook_cmd = got.get((sw, fn)) or play((sw, fn))
            check(f"★前置★ {sw}({fn}):不略過時真的會擋", blocked, out[-500:])
            # 要是「這次跳過了」那句:講得出設定名、有跳過的意思,而且不略過時沒有(教人怎麼略過的提示平常就會印,不算)
            line = next((x for x in out2.splitlines() if re.search(sw + r"(?![A-Z_])", x) and re.search("跳過|略過|不跑|沒跑|沒檢查", x) and x.strip(" •-") not in out), "")
            check(f"S6 {sw}({fn}):不擋,畫面講出是哪個設定", not blocked2 and line != "", out2[-700:])
            check(f"S6 {sw}({fn}):進版控的治理帳多一筆", more == 1, str(rows)[-400:])
            if hook_cmd and line:
                said.setdefault(hook_cmd, []).append((sw, fn, line, out2))
        # 那句話經過真的推送掛鉤(換成假主程式照印)還看不看得到
        root, base, head = _ppc_repo()
        say = td / "say.json"
        say.write_text(_j.dumps({c: "\n".join(x[3] for x in rows) for c, rows in said.items()}, ensure_ascii=False), encoding="utf-8")
        _rc, calls, out = _ppc_run(root, f"refs/heads/x {head} refs/heads/x {base}\n", FAKE_SAY=str(say))
        for c, rows in sorted(said.items()):
            check(f"★前置★ 掛鉤真的叫了 {c}", any(x.split()[:1] == [c] for x in calls), str(calls)[-400:])
            for sw, fn, line, _o in rows:
                check(f"S6 {sw}({fn}):那句話經過推送掛鉤還在", line.strip() in out, f"要找:{line}\n{out[-900:]}")
    finally:
        shutil.rmtree(td, ignore_errors=True)


_LSN_SINCE_PROBE = """
def _probe(m, root, rows):
    ts = "2026-12-28T10:00:00+08:00"
    rec = {"ts": ts, "findings_set": ["f1"], "refuted_set": []}
    return {
        "LUMOS_FINDING_SEAT_SINCE": m._finding_seat_required_block(root, "code-x", "s1", rec, []),
        "LUMOS_FIX_RECHECK_SINCE": m._fix_recheck_decide(root, "code-x", rows)["verdict"],
        "LUMOS_REVIEW_BASIS_SINCE": m._review_basis_since_ok(root, "code-x", "s1", rec, []),
        "LUMOS_PANEL_K2_CUTOFF": m._panel_k2_active([{"ts": "2026-08-10T10:00:00"}]),
        "LUMOS_PANEL_RETIRE_CUTOFF": m._panel_retired_for([{"ts": "2026-08-28T10:00:00"}]),
    }
"""


def t_since_five_ignored_outside_runner():
    """[檢查變鬆要講出來 S8] 五個生效日設定延到 2099:在測試執行器以外,五道檢查照內建日期判;執行器裡設了才會變。判準來源:計劃預期值表 S8,內建日期照各常數。
    翻紅釘:讀法改回直接讀環境(不看是不是在執行器裡)→ 五條各自紅。"""
    import contextlib
    import io
    import json as _j
    want = {"LUMOS_FINDING_SEAT_SINCE": 2, "LUMOS_FIX_RECHECK_SINCE": "recheck", "LUMOS_REVIEW_BASIS_SINCE": True, "LUMOS_PANEL_K2_CUTOFF": True, "LUMOS_PANEL_RETIRE_CUTOFF": True}
    late = {"LUMOS_FINDING_SEAT_SINCE": None, "LUMOS_FIX_RECHECK_SINCE": "not-applicable", "LUMOS_REVIEW_BASIS_SINCE": False, "LUMOS_PANEL_K2_CUTOFF": False, "LUMOS_PANEL_RETIRE_CUTOFF": False}
    c = _frc_repo((("major", 2),), ts="2026-12-28T10:00:00+08:00")
    root, rows = str(c["root"]), c["loops"]["code-x"]["rows"]
    box = Path(tempfile.mkdtemp(prefix="gctl-lsn-since-"))
    try:
        (box / "rows.json").write_text(_j.dumps(rows), encoding="utf-8")
        code = _LSN_SINCE_PROBE + f"\nimport pathlib\nprint('GOT ' + json.dumps(_probe(m, pathlib.Path({root!r}), json.load(open({str(box / 'rows.json')!r}, encoding='utf-8')))))\n"

        def outside(env):
            r = _ckd_outside(code, env)
            line = next((x for x in r.stdout.splitlines() if x.startswith("GOT ")), "GOT null")
            return _j.loads(line[4:]), r.stderr[-400:]
        bare = {k: "" for k in want}
        got, err = outside(bare)
        check("★前置★ 執行器以外、沒設 → 五道都照內建日期判要做", got == want, f"{got} {err}")
        ns = {}
        exec(_LSN_SINCE_PROBE, ns)
        m = _load_lumos_inproc()
        for name in want:
            with _lsn_env(**{**dict.fromkeys(want), name: "2099-01-01"}), contextlib.redirect_stderr(io.StringIO()):
                inside = ns["_probe"](m, Path(root), rows)
            # 退役日延後會連動複看:_cap_hint_scope 把退役日以前開的迴圈當舊迴圈,不適用複看
            also = {"LUMOS_FIX_RECHECK_SINCE": "not-applicable"} if name == "LUMOS_PANEL_RETIRE_CUTOFF" else {}
            check(f"★對照★ {name}:執行器裡延到 2099 → 那一道變成不做(現場真的受影響)", inside == {**want, **also, name: late[name]}, str(inside))
        got, err = outside(dict.fromkeys(want, "2099-01-01"))
        for name in want:
            check(f"S8 {name}:執行器以外延到 2099 → 照內建日期判", (got or {}).get(name) == want[name], f"{got} {err}")
    finally:
        shutil.rmtree(box, ignore_errors=True)
