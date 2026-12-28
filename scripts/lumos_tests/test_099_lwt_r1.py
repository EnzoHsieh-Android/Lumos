# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_099_lwt_r1:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 回合結束檢查代碼審 r1 修正(governance/review-reports/code-android寫法回合結束檢查/r1-intake.md 五組)──────────
# 白話:工作樹模式不再把命令字串交給 shell、放行指令照抄得動、靜默失效的路徑都留下訊號、只讀要用的內容、
# 鉤子共用邏輯照 Systems/hook信任邊界 分流。每支開頭的★前置★斷言確認現場成立;在修正前的版本上各自翻紅(r1-fix.json 記)。

def _r1_tool_dead(pid, wait=20.0):
    """pid 那支程序是不是已經不在(或只剩等人收的殭屍):ps 查不到或狀態是 Z 就算不在。"""
    import subprocess as _sp
    import time as _t
    t0 = _t.monotonic()
    while _t.monotonic() - t0 <= wait:
        r = _sp.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True)
        st = r.stdout.strip()
        if not st or st.startswith("Z"):
            return True
        _t.sleep(0.1)
    return False


def t_lwt_r1_shellfree_argv():
    """[r1 甲] 工作樹模式:佔位符不准當旗標值(--filter/--globs/--format 的值、--x=佔位符、夾在別的字裡);
    通過的命令照參數清單、不開 shell 跑;{LINT_FILES} 一檔一個參數、{LINT_FILES_CSV} 一個逗號串、輸出導向拿掉;
    檔名含 $(…)、引號、空白的新檔照樣被檢查而且不執行任何東西。
    出身:正確性席 F1 實跑 `--filter {LINT_FILES}` 加檔名 `x$(touch${IFS}PWN2).kt`,repo 根多出 PWN2。"""
    print("t_lwt_r1_shellfree_argv")
    import os as _os
    import shlex as _shlex
    import shutil as _sh
    import subprocess as _sp
    import time as _t
    m = _lng_module()
    cfg = _lwt_pack_cfg()
    q = _shlex.quote(str(cfg))
    check("★前置★ 範本命令照樣通過", m._lint_wt_allow(_lwt_sg_cmd(), _lwt_pack_cfg().parents[3])[0] is not None,
          str(m._lint_wt_allow(_lwt_sg_cmd(), _lwt_pack_cfg().parents[3])))
    root_tc = _lwt_pack_cfg().parents[3]
    for label, cmd in {
        "--filter 的值是 {LINT_FILES}": f"ast-grep scan --config {q} --filter {{LINT_FILES}} {{LINT_FILES}} > {{LINT_SARIF_OUT}}",
        "--globs 的值是 {LINT_FILES_CSV}": f"ast-grep scan --config {q} --globs {{LINT_FILES_CSV}} {{LINT_FILES}} > {{LINT_SARIF_OUT}}",
        "--format 的值是 {LINT_FILES}": f"ast-grep scan --config {q} --format {{LINT_FILES}} {{LINT_FILES}} > {{LINT_SARIF_OUT}}",
        "--filter={LINT_FILES}": f"ast-grep scan --config {q} --filter={{LINT_FILES}} {{LINT_FILES}} > {{LINT_SARIF_OUT}}",
        "--format={LINT_FILES_CSV}": f"ast-grep scan --config {q} --format={{LINT_FILES_CSV}} {{LINT_FILES}} > {{LINT_SARIF_OUT}}",
        "佔位符夾在別的字裡": f"ast-grep scan --config {q} --filter x{{LINT_FILES}} {{LINT_FILES}} > {{LINT_SARIF_OUT}}",
    }.items():
        g, w = m._lint_wt_allow(cmd, root_tc)
        check(f"r1甲 {label} → 不通過", g is None and bool(w), f"{g!r} {w!r}")
    # 參數清單:佔位符整詞展開、導向拿掉
    allowed, _w = m._lint_wt_allow(f"ast-grep scan --config {q} --format sarif {{LINT_FILES}} > {{LINT_SARIF_OUT}}", root_tc)
    argv = m._lint_wt_argv(allowed, ["/r/.lumos/lintbase-x/head/app/a b.kt", "/r/.lumos/lintbase-x/head/app/x$(id).kt"], "/r")
    check("r1甲 {LINT_FILES} 一檔一個參數、原樣不跳脫、導向拿掉",
          argv == ["ast-grep", "scan", "--config", _os.path.realpath(str(cfg)), "--format", "sarif",
                   "/r/.lumos/lintbase-x/head/app/a b.kt", "/r/.lumos/lintbase-x/head/app/x$(id).kt"], str(argv))
    allowed2, _w = m._lint_wt_allow(f"ast-grep scan --config {q} {{LINT_FILES_CSV}} > {{LINT_SARIF_OUT}}", root_tc)
    argv2 = m._lint_wt_argv(allowed2, ["/r/.lumos/lintbase-x/head/a.kt", "/r/.lumos/lintbase-x/head/b c.kt"], "/r")
    check("r1甲 {LINT_FILES_CSV} 一個逗號串參數(相對命令執行目錄)", argv2[-1] == ".lumos/lintbase-x/head/a.kt,.lumos/lintbase-x/head/b c.kt"
          and len(argv2) == 5, str(argv2))
    helper = Path(tempfile.mkdtemp(prefix="gctl-r1sf-"))
    _lwt_fake_sg(helper)
    roots = []
    try:
        # 端到端:正確性席的繞法(宣告 --filter {LINT_FILES})→ 不跑、記號檔不出現
        evil = f"ast-grep scan --config {q} --filter {{LINT_FILES}} {{LINT_FILES}} > {{LINT_SARIF_OUT}}"
        root, git = _lwt_repo(cmds=[evil])
        roots.append(root)
        since = _t.time()
        _lwt_put(root, "app/x$(touch${IFS}PWN2).kt", "fun n() {\n" + _LWT_BAD + "}\n", since + 5)
        r = _lwt_run(root, helper, "--worktree", "--since", str(since))
        check("r1甲 宣告 --filter {LINT_FILES} 加惡意檔名 → 不執行(repo 根沒有記號檔)", not (root / "PWN2").exists(), str(list(root.iterdir())))
        check("r1甲 那條宣告被拒、這回合沒檢查到(rc3)", r.returncode == 3 and "工作樹模式不跑" in (r.stdout + r.stderr), (r.stdout + r.stderr)[-400:])
        # 端到端:合格命令 + 檔名含 $(…)、引號、空白 → 照樣檢查、不執行
        root, git = _lwt_repo()
        roots.append(root)
        since = _t.time()
        weird = "app/w$(touch${IFS}PWN3)'q \"d.kt"
        _lwt_put(root, weird, "fun n() {\n" + _LWT_BAD + "}\n", since + 5)
        log = helper / "argv.jsonl"
        log.unlink(missing_ok=True)
        r = _lwt_run(root, helper, "--worktree", "--since", str(since), "--json", env={"FAKE_SG_LOG": str(log)})
        j = _lwt_json(r)
        check("r1甲 怪檔名的新檔照樣被檢查(rc1、new 有它)", r.returncode == 1 and any(c.get("file") == weird for c in j.get("new") or []),
              f"rc={r.returncode} {(r.stdout + r.stderr)[-500:]}")
        check("r1甲 怪檔名不執行任何東西", not (root / "PWN3").exists(), "")
        import json as _j
        rows = [_j.loads(ln) for ln in log.read_text(encoding="utf-8").splitlines()] if log.is_file() else []
        check("r1甲 工具收到的檔名參數就是快照裡那支檔的完整路徑(一個參數、沒被 shell 拆)",
              rows and all(any(a.endswith("/head/" + weird) or a.endswith("/base/" + weird) for a in rw["argv"]) for rw in rows
                           if any("/head/" in a for a in rw["argv"])), str(rows)[:600])
        # 程序內:開程序時不開 shell、給的是清單
        seen = []
        orig = _sp.Popen

        class _Spy(orig):
            def __init__(s, *a, **k):
                if a and ("ast-grep" in str(a[0])):
                    seen.append((type(a[0]).__name__, bool(k.get("shell"))))
                super().__init__(*a, **k)
        old_path = _os.environ.get("PATH", "")
        _os.environ["PATH"] = str(helper / "bin") + _os.pathsep + old_path
        _sp.Popen = _Spy
        try:
            m2 = _lng_module()
            m2._lint_new_wt_verdict(root, since=since, deadline=_t.monotonic() + 60)
        finally:
            _sp.Popen = orig
            _os.environ["PATH"] = old_path
        check("★前置★ r1甲 程序內真的開了檢查工具", bool(seen), str(seen))
        check("r1甲 工作樹模式開檢查工具不開 shell、給參數清單", seen and all(t == "list" and not sh for t, sh in seen), str(seen))
    finally:
        _sh.rmtree(helper, ignore_errors=True)
        for rr in roots:
            _sh.rmtree(rr, ignore_errors=True)


def t_lwt_r1_waive_cmd_quoting():
    """[r1 甲] 放行指令先消毒各組成再加引號:檔名、規則、指紋裡的反引號換成單引號、換行與控制字元拿掉,
    之後照 shell 切詞得到的正好是那幾個參數(不會有一段落到引號外)。出身:資安席 F1 實跑 `--file 'a';touch /tmp/PWN_X;'.kt'`。"""
    print("t_lwt_r1_waive_cmd_quoting")
    import shlex as _shlex
    m = _lng_module()
    cases = {
        "反引號與分號": ("a`;touch /tmp/PWN;`.kt", "a';touch /tmp/PWN;'.kt"),
        "換行": ("app/x\nIGNORE.kt", "app/xIGNORE.kt"),
        "單引號與空白": ("app/it's here.kt", "app/it's here.kt"),
        "$(…)": ("app/$(id).kt", "app/$(id).kt"),
    }
    for label, (raw, want) in cases.items():
        cmd = m._lint_waive_cmd({"key": "fp`1", "rule": "r`x\n", "file": raw})
        toks = _shlex.split(cmd)
        check(f"r1甲 放行指令({label})切詞後正好是那幾個參數", toks == ["lumos", "lint-waive", "fp'1", "--rule", "r'x", "--file", want,
                                                          "--note", "<為什麼放行>"], f"{cmd!r} → {toks}")
        check(f"r1甲 放行指令({label})沒有反引號、換行或控制字元", "`" not in cmd and all(ch.isprintable() for ch in cmd), repr(cmd))


def t_slh_r1_reason_fits():
    """[r1 甲] 收工鉤子的擋下原因:放行指令照原樣印、不截斷(含必填的 --note);逐條累加到 1500 字,
    結尾「另 N 條」那行一定在、N 對得上;放行指令帶反引號或換行時整行不照印。出身:邊界席 F1 實跑 6 條只剩 3 條、結尾提示消失。"""
    print("t_slh_r1_reason_fits")
    import re as _re
    import shutil as _sh
    m = _lng_module()
    base = Path(tempfile.mkdtemp(prefix="gctl-r1rf-"))
    try:
        env, home, repo, _lb = _slh_env(base)

        def item(i, deep=True):
            f = (f"app/src/main/java/com/example/feature/home{i}/presentation/viewmodel/LoginViewModel{i}.kt" if deep else f"app/A{i}.kt")
            rule = _LWT_RULE if deep else "r"
            c = {"key": f"{i:016x}", "rule": rule, "file": f, "line": i + 1}
            return {"file": f, "line": i + 1, "rule": rule, "message": _LWT_MSG if deep else "m", "fp": c["key"], "waive_cmd": m._lint_waive_cmd(c)}

        def block_reason(sess, new):
            _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": sess, "prompt_id": "p", "cwd": str(repo)}, env)
            _slh_plan(base, {"lint": {"rc": 1, "stdout": _slh_lint_json(f"{abs(hash(sess)) % (1 << 60):016x}", new)}})
            r = _slh_run({"hook_event_name": "Stop", "session_id": sess, "prompt_id": "p", "cwd": str(repo), "stop_hook_active": False}, env)
            b = _slh_block(r)
            return b["reason"] if b else ""
        six = [item(i) for i in range(6)]
        check("★前置★ 真格式的放行指令超過 160 字", all(len(x["waive_cmd"]) > 160 for x in six), str(len(six[0]["waive_cmd"])))
        rs = block_reason("rf1", six)
        shown = [x for x in six if f"    放行:{x['waive_cmd']}" in rs]
        check("r1甲 6 條長路徑:整段不超過 1500 字", 0 < len(rs) <= 1500, str(len(rs)))
        check("r1甲 印出來的每條放行指令都完整(含 --note)", shown and all(rs.count(x["waive_cmd"]) == 1 for x in shown)
              and not _re.search(r"放行:.*--note $", rs, _re.M), rs[-600:])
        mm = _re.search(r"(另 (\d+) 條,跑 lumos lint-new --worktree --all 看全部)", rs)
        check("r1甲 結尾「另 N 條」那行在、N = 總數減印出的條數", (len(shown) == 6 and mm is None) or (mm and int(mm.group(2)) == 6 - len(shown)),
              f"shown={len(shown)} {rs[-300:]}")
        check("r1甲 沒有一條被攔腰截斷(每個「•」那條都跟著它的放行行)", rs.count("  • ") == len(shown), rs[-400:])
        twelve = [item(i, deep=False) for i in range(12)]
        rs = block_reason("rf2", twelve)
        check("r1甲 12 條短路徑:印 10 條、結尾另 2 條", rs.count("  • ") == 10 and "另 2 條" in rs, rs[-300:])
        bad = dict(item(1, deep=False), waive_cmd="lumos lint-waive x --file 'a`b'")
        rs = block_reason("rf3", [bad])
        check("r1甲 放行指令帶反引號 → 那行不照印、不改字元", "a`b" not in rs and "a'b" not in rs and "放行:" in rs, rs[-300:])
    finally:
        _sh.rmtree(base, ignore_errors=True)


def t_lwt_r1_space_path_blob():
    """[r1 乙] 新增的檔路徑含空白(HEAD 沒有它):git cat-file --batch 回 `HEAD:<路徑> missing`,以行尾判、不崩;
    整次照常檢查(rc1、JSON 有它)。git 讀不出時回 None(整次沒檢查到),不當成全部是新檔。
    出身:正確性席 F2、資源席 F2 各自實跑 `ValueError: invalid literal for int()`、rc1 沒 JSON、鉤子靜默放行。"""
    print("t_lwt_r1_space_path_blob")
    import shutil as _sh
    import time as _t
    helper = Path(tempfile.mkdtemp(prefix="gctl-r1sp-"))
    _lwt_fake_sg(helper)
    root, git = _lwt_repo(files={"app/Old.kt": _LWT_OLD, "app/x missing.kt": "package app\n"})
    nonrepo = Path(tempfile.mkdtemp(prefix="gctl-r1nr-"))
    try:
        m = _lng_module()
        got = m._lint_wt_blobs(root, ["app/sp ace.kt", "app/Old.kt", "app/x missing.kt", "app/no such.kt"])
        check("r1乙 HEAD 沒有的含空白路徑 → None、其他照讀", isinstance(got, dict) and got.get("app/sp ace.kt") is None
              and got.get("app/no such.kt") is None and got.get("app/Old.kt") == _LWT_OLD.encode() and got.get("app/x missing.kt") == b"package app\n",
              str(got)[:300])
        check("r1乙 git 讀不出(不是 repo)→ None,不是「全部當新檔」", m._lint_wt_blobs(nonrepo, ["a.kt"]) is None,
              str(m._lint_wt_blobs(nonrepo, ["a.kt"])))
        since = _t.time()
        _lwt_put(root, "app/sp ace.kt", "fun n() {\n" + _LWT_BAD + "}\n", since + 5)
        _lwt_put(root, "app/x missing.kt", "package app\nfun m() {\n" + _LWT_BAD + "}\n", since + 5)
        r = _lwt_run(root, helper, "--worktree", "--since", str(since), "--json")
        j = _lwt_json(r)
        files = sorted({c.get("file") for c in j.get("new") or []})
        check("r1乙 新增含空白路徑的檔 → rc1、JSON 有它(不崩)", r.returncode == 1 and "Traceback" not in r.stderr and "app/sp ace.kt" in files,
              f"rc={r.returncode} {files} {r.stderr[-400:]}")
        check("r1乙 HEAD 已有、名字帶 missing 的檔照常比基準", "app/x missing.kt" in files, str(files))
    finally:
        for d in (helper, root, nonrepo):
            _sh.rmtree(d, ignore_errors=True)


def _r1_hook_kinds(repo):
    import json as _j
    p = Path(repo) / "governance" / "runtime" / "hook-events.jsonl"
    if not p.is_file():
        return []
    return [_j.loads(ln).get("kind") for ln in p.read_text(encoding="utf-8").splitlines()
            if ln.strip() and '"stop-lint-hook"' in ln]


def t_slh_r1_marks_swallowed():
    """[r1 乙] 鉤子吞掉的逾時與失敗要自己記(_hookevent.mark),不然 guard 記成 ok、lumos enforcement 永遠是綠的:
    逾時 → timeout;lint-new rc2、rc1 但最後一行不是 JSON、rc3 環境不可用 → error;rc3 因預算沒跑到 → timeout;
    刻意不查的 rc3 與真擋下照記 ok(對照)。出身:邊界席 F2 實跑逾時記成 ok。"""
    print("t_slh_r1_marks_swallowed")
    import json as _j
    import os as _os
    import shutil as _sh
    import signal as _sig
    base = Path(tempfile.mkdtemp(prefix="gctl-r1mk-"))
    leftovers = []
    try:
        env, home, repo, _lb = _slh_env(base)

        def one(plan, budget="30"):
            (base / "hang.json").unlink(missing_ok=True)
            _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": "mk", "prompt_id": "p", "cwd": str(repo)}, env)
            _slh_plan(base, plan)
            before = len(_r1_hook_kinds(repo))
            _slh_run({"hook_event_name": "Stop", "session_id": "mk", "prompt_id": "p", "cwd": str(repo), "stop_hook_active": False}, env,
                     args=("--budget", budget))
            if (base / "hang.json").is_file():
                h = _j.loads((base / "hang.json").read_text(encoding="utf-8"))
                leftovers.extend([h.get("tool"), h.get("lint")])
            ks = _r1_hook_kinds(repo)
            return ks[before:]

        def unchecked(undone, status="not-checked", kind="deliberate"):
            # 代碼審 r2 乙組:鉤子照 lint-new 明寫的 unchecked_kind 記,不再從 undone 推測;這裡照真 lint-new 會給的值配
            return _j.dumps({"status": status, "rc_class": "unchecked", "batch": "", "total": 0, "new": [], "undone": undone,
                             "skipped": [], "reason": "x", "unchecked_kind": kind}) + "\n"
        got = one({"lint": {"rc": 1, "stdout": _slh_lint_json("a" * 16, [_slh_item()])}})
        check("★前置★ r1乙 鉤子跑完會在 repo 記一筆事件(對照:真擋下記 ok)", got == ["ok"], str(got))
        check("r1乙 lint-new 逾時 → 記 timeout", one({"lint": {"hang": "ignore"}}, budget="3") == ["timeout"], str(_r1_hook_kinds(repo)[-2:]))
        check("r1乙 lint-new rc2 → 記 error", one({"lint": {"rc": 2, "stderr": "usage"}}) == ["error"], str(_r1_hook_kinds(repo)[-2:]))
        check("r1乙 rc1 但最後一行是 traceback → 記 error", one({"lint": {"rc": 1, "stdout": "Traceback\nValueError: x\n"}}) == ["error"],
              str(_r1_hook_kinds(repo)[-2:]))
        check("r1乙 rc3 環境不可用 → 記 error", one({"lint": {"rc": 3, "stdout": unchecked([{"kind": "env", "cmd": "x"}], "env-unavailable", "failed")}}) == ["error"],
              str(_r1_hook_kinds(repo)[-2:]))
        check("r1乙 rc3 因預算沒跑到 → 記 timeout", one({"lint": {"rc": 3, "stdout": unchecked([{"kind": "budget", "cmd": "x"}], kind="timeout")}}) == ["timeout"],
              str(_r1_hook_kinds(repo)[-2:]))
        check("r1乙 rc3 刻意不查(合併中、超過上限)→ 記 ok(對照)", one({"lint": {"rc": 3, "stdout": unchecked([])}}) == ["ok"],
              str(_r1_hook_kinds(repo)[-2:]))
    finally:
        for g in leftovers:
            if g:
                try:
                    _os.killpg(g, _sig.SIGKILL)
                except OSError:
                    pass
        _sh.rmtree(base, ignore_errors=True)


def t_slh_r1_bad_start_payload():
    """[r1 乙] 回合起點紀錄被改壞(t 是字串、清單、inf)或 payload 的 cwd 不是字串:不丟例外、rc0、不擋,起點壞的印「沒記到起點」。
    出身:邊界席 F3 實跑 `ValueError: could not convert string to float`、`TypeError`(Path(5)),鉤子 rc1。"""
    print("t_slh_r1_bad_start_payload")
    import json as _j
    import shutil as _sh
    base = Path(tempfile.mkdtemp(prefix="gctl-r1bs-"))
    try:
        env, home, repo, _lb = _slh_env(base)
        _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": "bs", "prompt_id": "p", "cwd": str(repo)}, env)
        rec = home / ".cache" / "lumos" / "stop-turn" / "bs"
        check("★前置★ r1乙 起點紀錄檔在", rec.is_file(), "")
        _slh_plan(base, {"lint": {"rc": 1, "stdout": _slh_lint_json("b" * 16, [_slh_item()])}})
        for label, t in (("字串", "abc"), ("清單", [1]), ("inf", "inf")):
            rec.write_text(_j.dumps({"prompt_id": "p", "t": t}), encoding="utf-8")
            r = _slh_run({"hook_event_name": "Stop", "session_id": "bs", "prompt_id": "p", "cwd": str(repo), "stop_hook_active": False}, env)
            check(f"r1乙 起點的 t 是{label} → rc0、不丟例外、不擋、印沒記到起點", r.returncode == 0 and "Traceback" not in r.stderr
                  and _slh_block(r) is None and "沒記到起點" in r.stderr, f"rc={r.returncode} {r.stderr[-300:]}")
        for label, cwd in (("整數", 5), ("清單", ["x"])):
            r = _slh_run(_j.dumps({"hook_event_name": "Stop", "session_id": "bs", "prompt_id": "p", "cwd": cwd, "stop_hook_active": False}), env)
            check(f"r1乙 payload 的 cwd 是{label} → rc0、不丟例外", r.returncode == 0 and "Traceback" not in r.stderr, f"rc={r.returncode} {r.stderr[-300:]}")
    finally:
        _sh.rmtree(base, ignore_errors=True)


def t_slh_r1_no_killpg():
    """[r1 乙] 沒有 os.killpg 的平台(Windows):逾時收尾不崩,退回收 lint-new 本身。出身:邊界席 F4(只捕 OSError,AttributeError 漏出去)。"""
    print("t_slh_r1_no_killpg")
    import os as _os
    import subprocess as _sp
    hm = _load_hook_mod("slh_r1_nokillpg", "stop-lint-hook.py")
    p = _sp.Popen(["sleep", "30"], start_new_session=True)
    saved = _os.killpg
    err = None
    try:
        del _os.killpg
        hm._STATE["proc"], hm._STATE["pgid_file"] = p, None
        try:
            alive = hm._alive_group(p.pid)
            hm._kill_all(0.2)
        except Exception as e:      # noqa: BLE001
            err = e
            alive = None
    finally:
        _os.killpg = saved
        hm._STATE["proc"] = None
    check("r1乙 沒有 killpg 時查群組不崩、回 False", err is None and alive is False, repr(err))
    check("r1乙 沒有 killpg 時逾時收尾不崩、lint-new 本身被收掉", err is None and p.poll() is not None, repr(err))
    if p.poll() is None:
        p.kill()
        p.wait()


def t_slh_r1_skip_env_notice():
    """[r1 乙] LUMOS_SKIP_LINT_NEW 在工作樹模式生效(lint-new 回 rc0、status off):鉤子往 stderr 印一行,不再靜默。
    lumos 那端也在自己的 stderr 講原因(對照)。出身:資安席 F3。"""
    print("t_slh_r1_skip_env_notice")
    import json as _j
    import shutil as _sh
    import time as _t
    base = Path(tempfile.mkdtemp(prefix="gctl-r1sk-"))
    helper = base / "sg"
    _lwt_fake_sg(helper)
    root, git = _lwt_repo()
    try:
        r = _lwt_run(root, helper, "--worktree", "--since", str(_t.time()), "--json", env={"LUMOS_SKIP_LINT_NEW": "1"})
        j = _lwt_json(r)
        check("★前置★ r1乙 lint-new 設了變數 → rc0、status off、原因講變數", r.returncode == 0 and j.get("status") == "off"
              and "LUMOS_SKIP_LINT_NEW" in str(j.get("reason")) and "LUMOS_SKIP_LINT_NEW" in r.stderr, f"{j} {r.stderr[-200:]}")
        env, home, repo, _lb = _slh_env(base / "hk")
        _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": "sk", "prompt_id": "p", "cwd": str(repo)}, env)
        _slh_plan(base / "hk", {"lint": {"rc": 0, "stdout": r.stdout}})
        rr = _slh_run({"hook_event_name": "Stop", "session_id": "sk", "prompt_id": "p", "cwd": str(repo), "stop_hook_active": False}, env)
        check("r1乙 鉤子收到 status off → stderr 印一行(帶原因)、不擋", "LUMOS_SKIP_LINT_NEW" in rr.stderr and _slh_block(rr) is None,
              rr.stderr[-300:])
    finally:
        _sh.rmtree(base, ignore_errors=True)
        _sh.rmtree(root, ignore_errors=True)


def t_lwt_r1_term_int_cleanup():
    """[r1 乙] lint-new 工作樹模式跑工具時:收到 SIGTERM 也刪掉系統暫存區的 lumos-lint-*.sarif(正確性席 F3);
    收到 SIGINT 時工具群組一起收掉、暫存與快照不留(資源席 F4:原本只從登記拿掉,群組變孤兒)。"""
    print("t_lwt_r1_term_int_cleanup")
    import json as _j
    import os as _os
    import shutil as _sh
    import signal as _sig
    import subprocess as _sp
    import time as _t
    helper = Path(tempfile.mkdtemp(prefix="gctl-r1ti-"))
    _lwt_fake_sg(helper)
    root, git = _lwt_repo()
    pgs = []
    try:
        since = _t.time()
        _lwt_put(root, "app/New1.kt", "fun n1() {\n" + _LWT_BAD + "}\n", since + 5)
        for label, sig in (("SIGTERM", _sig.SIGTERM), ("SIGINT", _sig.SIGINT)):
            tmpd = helper / f"tmp-{label}"
            tmpd.mkdir()
            log = helper / f"sg-{label}.jsonl"
            e = dict(_os.environ, PATH=str(helper / "bin") + _os.pathsep + _os.environ.get("PATH", ""),
                     FAKE_SG_SLEEP="120", FAKE_SG_LOG=str(log), TMPDIR=str(tmpd))
            e.pop("LUMOS_SKIP_LINT_NEW", None)
            # 子程序的 SIGINT 先裝回預設(_ppc_sigint_default):GitHub 的 Ubuntu 26 執行機以忽略 SIGINT 的狀態啟動測試,
            # Python 繼承忽略就不轉 KeyboardInterrupt,lint-new 照規矩不理會(同 nohup 照舊忽略 HUP)
            p = _sp.Popen([sys.executable, GRAPHCTL, "lint-new", "--worktree", "--since", str(since), "--repo", str(root)],
                          cwd=str(root), stdout=_sp.PIPE, stderr=_sp.PIPE, text=True, env=e,
                          preexec_fn=_ppc_sigint_default)
            t0 = _t.monotonic()
            while _t.monotonic() - t0 < 60 and not (log.is_file() and log.read_text(encoding="utf-8").strip()):
                _t.sleep(0.05)
            rows = [_j.loads(ln) for ln in log.read_text(encoding="utf-8").splitlines() if ln.strip()] if log.is_file() else []
            tool = rows[0]["pid"] if rows else None
            if tool:
                pgs.append(tool)
            check(f"★前置★ r1乙 {label}:假工具開起來了、暫存 SARIF 在", tool is not None and bool(list(tmpd.glob("lumos-lint-*.sarif"))),
                  str(list(tmpd.iterdir())))
            p.send_signal(sig)
            try:
                p.communicate(timeout=20)
            except _sp.TimeoutExpired:
                p.kill()
                p.communicate()
            check(f"r1乙 {label}:lint-new 結束、工具群組收掉", tool is not None and _r1_tool_dead(tool), f"rc={p.returncode} tool={tool}")
            check(f"r1乙 {label}:系統暫存區不留 lumos-lint-*.sarif", not list(tmpd.glob("lumos-lint-*.sarif")), str(list(tmpd.iterdir())))
            check(f"r1乙 {label}:快照目錄不留", not list((root / ".lumos").glob("lintbase-*")), str(list((root / ".lumos").iterdir())))
    finally:
        for g in pgs:
            try:
                _os.killpg(g, _sig.SIGKILL)
            except OSError:
                pass
        _sh.rmtree(helper, ignore_errors=True)
        _sh.rmtree(root, ignore_errors=True)


def t_lwt_r1_exception_kills_tool():
    """[r1 乙] 工作樹模式跑工具時等待那一步丟出例外:工具群組先收掉再往上丟(資源席 F4 的例外路徑);shell 字串與參數清單兩條都驗。"""
    print("t_lwt_r1_exception_kills_tool")
    import json as _j
    import os as _os
    import shutil as _sh
    import signal as _sig
    import subprocess as _sp
    tmp = Path(tempfile.mkdtemp(prefix="gctl-r1ex-"))
    pids = []
    try:
        for label, call in (("參數清單", 'm._lint_run_and_parse("x {LINT_SARIF_OUT}", ".", argv=["sleep", "120"])'),
                            ("shell 字串", 'm._lint_run_and_parse("sleep 120 > {LINT_SARIF_OUT}", ".")')):
            out_f = tmp / f"{label}.json"
            child = f'''
import sys, os, json, subprocess
from importlib.machinery import SourceFileLoader
import importlib.util as U
spec = U.spec_from_file_location("lng", {GRAPHCTL!r}, loader=SourceFileLoader("lng", {GRAPHCTL!r}))
m = U.module_from_spec(spec); spec.loader.exec_module(m)
m._lint_wt_begin(None)
def boom(self, *a, **k):
    json.dump({{"pid": self.pid}}, open({str(out_f)!r}, "w"))
    raise RuntimeError("boom")
subprocess.Popen.communicate = boom
try:
    {call}
except RuntimeError:
    pass
'''
            r = _sp.run([sys.executable, "-c", child], capture_output=True, text=True, timeout=60)
            pid = _j.loads(out_f.read_text(encoding="utf-8"))["pid"] if out_f.is_file() else None
            if pid:
                pids.append(pid)
            check(f"★前置★ r1乙 {label}:工具開了、等待時丟了例外", pid is not None, r.stderr[-300:])
            check(f"r1乙 {label}:例外往上丟之前工具群組已收掉", pid is not None and _r1_tool_dead(pid), f"pid={pid}")
    finally:
        for g in pids:
            try:
                _os.killpg(g, _sig.SIGKILL)
            except OSError:
                pass
        _sh.rmtree(tmp, ignore_errors=True)


def t_slh_r1_spawn_window_term():
    """[r1 乙] 鉤子開 lint-new 到登記之間收到 SIGTERM:登記完才處理,lint-new 照樣被收掉(通才席 F4)。
    在程序內造:開完程序、回到鉤子之前就對自己送 SIGTERM。另驗 lint-new 沒有繼承被擋的 SIGTERM(它自己的收尾跑得到)。"""
    print("t_slh_r1_spawn_window_term")
    import json as _j
    import os as _os
    import shutil as _sh
    import signal as _sig
    import subprocess as _sp
    base = Path(tempfile.mkdtemp(prefix="gctl-r1sw-"))
    pids = []
    try:
        env, home, repo, _lb = _slh_env(base)
        _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": "sw", "prompt_id": "p", "cwd": str(repo)}, env)
        _slh_plan(base, {"lint": {"hang": "ignore"}})
        out_f = base / "child.json"
        payload = _j.dumps({"hook_event_name": "Stop", "session_id": "sw", "prompt_id": "p", "cwd": str(repo), "stop_hook_active": False})
        child = f'''
import sys, os, io, json, signal, subprocess
from importlib.machinery import SourceFileLoader
import importlib.util as U
spec = U.spec_from_file_location("slh", {str(_SLH_HOOK)!r}, loader=SourceFileLoader("slh", {str(_SLH_HOOK)!r}))
hm = U.module_from_spec(spec); spec.loader.exec_module(hm)
orig = subprocess.Popen
class P(orig):
    def __init__(s, *a, **k):
        super().__init__(*a, **k)
        if "lint-new" in a[0] and "--worktree" in a[0]:
            json.dump({{"pid": s.pid}}, open({str(out_f)!r}, "w"))
            os.kill(os.getpid(), signal.SIGTERM)
subprocess.Popen = P
sys.argv = [{str(_SLH_HOOK)!r}, "--budget", "30"]
sys.stdin = io.StringIO({payload!r})
sys.exit(hm.main())
'''
        import time as _t
        t0 = _t.monotonic()
        r = _sp.run([sys.executable, "-c", child], capture_output=True, text=True, timeout=60, env=env, cwd=str(repo))
        took = _t.monotonic() - t0
        pid = _j.loads(out_f.read_text(encoding="utf-8"))["pid"] if out_f.is_file() else None
        if pid:
            pids.append(pid)
        h = _j.loads((base / "hang.json").read_text(encoding="utf-8")) if (base / "hang.json").is_file() else {}
        if h.get("tool"):
            pids.append(h["tool"])
        check("★前置★ r1乙 程序內造的空窗:lint-new 開出來了", pid is not None, r.stderr[-300:])
        check("r1乙 空窗裡收到的 SIGTERM 登記完才處理、lint-new 照樣被收掉", pid is not None and _r1_tool_dead(pid), f"rc={r.returncode} pid={pid}")
        # 代碼審 r2 合約席 F1:只看「最後死了」分不出補跑有沒有發生——沒補跑時鉤子一路等到內層時限(--budget 30 → 約 21 秒)才收,
        # 也會死。補跑了就在收到訊號後約 0.5 秒寬限內結束,所以要求遠小於內層時限,而且是處理器收的(rc0,不是逾時那條)
        # wall-ok 逾時 正常2 壞了21:沒補跑會等到內層時限(--budget 30 的七成)
        check("r2丁 空窗裡的 SIGTERM 當場補跑:鉤子遠小於內層時限就結束(< 12 秒)、rc0", took < 12 and r.returncode == 0,
              f"耗時 {took:.1f} 秒 rc={r.returncode}")
        # 對照:lint-new 自己收 SIGTERM 的路徑沒被擋掉(鉤子不准用會被子程序繼承的訊號遮罩)
        (base / "hang.json").unlink(missing_ok=True)
        _slh_plan(base, {"lint": {"hang": "exit"}})
        _slh_run({"hook_event_name": "Stop", "session_id": "sw", "prompt_id": "p", "cwd": str(repo), "stop_hook_active": False}, env,
                 args=("--budget", "3"))
        h = _j.loads((base / "hang.json").read_text(encoding="utf-8")) if (base / "hang.json").is_file() else {}
        pids += [x for x in (h.get("tool"), h.get("lint")) if x]
        check("r1乙 lint-new 收得到 SIGTERM、自己結束(它留下的工具鉤子沒去打)", h and not _r1_tool_dead(h["tool"], wait=0.3) and _r1_tool_dead(h["lint"]),
              str(h))
    finally:
        for g in pids:
            try:
                _os.killpg(g, _sig.SIGKILL)
            except OSError:
                pass
        _sh.rmtree(base, ignore_errors=True)


def t_lwt_r1_reads_only_needed():
    """[r1 丙] 只讀要用的 HEAD 內容:刪除檔只讀「有同名新增檔要拿它配對」的那幾支,跟程式碼無關的刪除檔(資產)、
    沒有新檔配對的刪除檔都不讀。出身:資源席 F1 實測刪 200 個 5MB 資產檔約 4GB、9 秒,最後什麼都沒檢查。"""
    print("t_lwt_r1_reads_only_needed")
    import os as _os
    import shutil as _sh
    import time as _t
    files = {"app/Old.kt": _LWT_OLD, "app/pkg/Moved.kt": "package app.pkg\n", "app/Gone.kt": "package app\n",
             **{f"assets/b{i}.bin": "x" * 100 for i in range(5)}}
    root, git = _lwt_repo(files=files)
    try:
        m = _lng_module()
        since = _t.time()
        for i in range(5):
            (root / "assets" / f"b{i}.bin").unlink()
        (root / "app" / "Gone.kt").unlink()
        (root / "app" / "pkg" / "Moved.kt").unlink()
        _lwt_put(root, "app/other/Moved.kt", "package app.other\n", since + 5)
        _lwt_put(root, "app/Old.kt", _LWT_OLD + "fun y() = 1\n", since + 5)
        asked = []
        orig = m._lint_wt_blobs

        def spy(repo_root, paths, **kw):
            asked.extend(paths)
            return orig(repo_root, paths, **kw)
        m._lint_wt_blobs = spy
        pairs, base_bytes, _sk, err = m._lint_wt_pairs(root, since, m._lint_new_config(root))
        check("★前置★ r1丙 配對照常:搬家的新檔拿刪掉那支當基準", err is None and dict(pairs).get("app/other/Moved.kt") == "app/pkg/Moved.kt",
              f"{err} {pairs}")
        check("r1丙 只讀要用的:改過的檔與要配對的刪除檔", sorted(set(asked)) == ["app/Old.kt", "app/pkg/Moved.kt"], str(sorted(set(asked))))
        check("r1丙 資產刪除檔與沒新檔配對的刪除檔一支都不讀", not any(a.startswith("assets/") or a == "app/Gone.kt" for a in asked), str(asked))
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_lwt_r1_file_cap():
    """[r1 丙] 碰過的檔超過上限:一份 HEAD 內容都不讀就回沒檢查到;上限值是 50;剛好 50 支照樣檢查、51 支不檢查。
    出身:資源席 F3(上限在讀完內容之後才判)、合約席 F2(上限值與邊界沒被釘住)。"""
    print("t_lwt_r1_file_cap")
    import shutil as _sh
    import time as _t
    helper = Path(tempfile.mkdtemp(prefix="gctl-r1fc-"))
    _lwt_fake_sg(helper)
    root, git = _lwt_repo()
    try:
        m = _lng_module()
        check("r1丙 上限值是 50", m._LINT_WT_MAX_FILES == 50, str(m._LINT_WT_MAX_FILES))
        since = _t.time()
        for i in range(50):
            _lwt_put(root, f"app/M{i}.kt", f"package app\nfun m{i}() {{\n" + _LWT_BAD + "}\n", since + 5)
        r = _lwt_run(root, helper, "--worktree", "--since", str(since), "--json")
        j = _lwt_json(r)
        check("r1丙 剛好 50 支 → 照樣檢查(rc1、50 條)", r.returncode == 1 and j.get("total") == 50, f"rc={r.returncode} {j.get('status')} {j.get('reason')}")
        _lwt_put(root, "app/M50.kt", "package app\nfun m50() = 1\n", since + 5)
        asked = []
        orig = m._lint_wt_blobs
        m._lint_wt_blobs = lambda rr, pp, **kw: (asked.extend(pp), orig(rr, pp, **kw))[1]
        pairs, _b, _s, err = m._lint_wt_pairs(root, since, m._lint_new_config(root))
        check("r1丙 51 支 → 沒檢查到、一份內容都沒讀、刻意不查", err and "51 支" in err[1] and err[0] == "deliberate" and asked == [], f"{err} {len(asked)}")
        r = _lwt_run(root, helper, "--worktree", "--since", str(since), "--json")
        check("r1丙 51 支走指令 → rc3、原因講超過 50 支", r.returncode == 3 and "51 支" in str(_lwt_json(r).get("reason")), (r.stdout + r.stderr)[-300:])
    finally:
        _sh.rmtree(helper, ignore_errors=True)
        _sh.rmtree(root, ignore_errors=True)


def t_hookshared_r1_mark_shared():
    """[r1 丁] 標記檔名消毒與 O_EXCL 佔名額只有共用模組一份,收工點名與收工寫法檢查都用它(架構對齊席 F2):
    同一個會談編號在兩邊消毒出同一個名字;兩支鉤子的程式碼裡不再自己寫消毒正規式或 O_EXCL。"""
    print("t_hookshared_r1_mark_shared")
    hooks = Path(GRAPHCTL).resolve().parent / "hooks" / "claude"
    cgs = _load_hook_mod("cgs_r1_mark", "check-graph-sync.py")
    sh = sys.modules.get("_hookshared")
    check("★前置★ 共用模組被匯入了", sh is not None, "")
    check("r1丁 共用模組有 _mark_name 與 _claim_mark", sh is not None and callable(getattr(sh, "_mark_name", None)) and callable(getattr(sh, "_claim_mark", None)), "")
    if sh is not None and hasattr(sh, "_mark_name"):
        for sid in ("abc-1", "a/b", ".", "..", "", "x" * 200, "會談 1", "a\nb"):
            want = sh._mark_name(sid)
            for fn in ("_stop_mark_path", "_printed_mark_path"):
                mp = getattr(cgs, fn)(sid)
                check(f"r1丁 收工點名 {fn} 的名字 = 共用消毒({sid[:12]!r})", (mp is None and want is None) or (mp is not None and mp.name == want),
                      f"{mp} {want}")
    for f in ("check-graph-sync.py", "stop-lint-hook.py"):
        code = "\n".join(ln for ln in (hooks / f).read_text(encoding="utf-8").splitlines() if not ln.lstrip().startswith("#"))
        check(f"r1丁 {f} 不再自己寫標記消毒正規式與 O_EXCL 建檔", '[^A-Za-z0-9_.-]"' not in code and "os.O_EXCL" not in code, f)


def t_hook_pure_probe_r1_scope():
    """[r1 丁] 匯入純度探針的放寬只給真的匯入共用模組的 hook、只給匯入系統自己那一次(合約席 F7):
    沒匯入共用模組的 hook 頂層列自己目錄或讀共用模組 → 違規;匯入了但頂層碼自己再去列目錄 → 也違規;只匯入 → 乾淨(對照)。"""
    print("t_hook_pure_probe_r1_scope")
    import json as _j
    import os as _os
    import shutil as _sh
    import subprocess as _sp
    tmp = Path(tempfile.mkdtemp(prefix="gctl-r1pp-"))
    cwd = Path(tempfile.mkdtemp(prefix="gctl-r1pc-"))
    try:
        (tmp / "_hookshared.py").write_text("X = 1\n", encoding="utf-8")
        common = "import os, sys\ndef collect_turn_actions(p):\n    return []\ndef _is_real_user_input(o):\n    return False\n"
        imp = "sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\nimport _hookshared\n"
        lst = "os.listdir(os.path.dirname(os.path.abspath(__file__)))\n"
        rd = "open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '_hookshared.py')).read()\n"
        # 代碼審 r2 合約席 F8:放寬的兩條腿各要有逼紅的案例——沒字面匯入、靠 importlib 匯入共用模組(匯入系統列目錄、讀原始碼都要算違規,
        # 釘 imports_shared);字面匯入了、但頂層碼自己去讀共用模組原始碼(釘 shared_ok 的 by_import)
        via_importlib = "import importlib\nsys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\nimportlib.import_module('_hook' + 'shared')\n"
        # 代碼審 r3 合約席 F4:放寬「只放共用模組這一支」——同時匯入共用模組與別的兄弟模組,兄弟那支照樣違規
        (tmp / "_sibling.py").write_text("Y = 2\n", encoding="utf-8")
        cases = {"noimp_list": (common + lst, True), "imp_list": (common + imp + lst, True), "noimp_read": (common + rd, True),
                 "imp_only": (common + imp, False), "noimp_importlib": (common + via_importlib, True), "imp_read": (common + imp + rd, True),
                 "imp_sibling": (common + imp + "import _sibling\n", True)}
        want_ev = {"noimp_importlib": (("os.listdir", "os.scandir"), ("open",)), "imp_read": (("open",),)}

        def probe(name, body):
            f = tmp / f"{name}.py"
            f.write_text(body, encoding="utf-8")
            r = _sp.run([sys.executable, "-c", _HOOK_PURE_PROBE, str(f)], cwd=str(cwd),
                        env=dict(_os.environ, HOME=str(cwd), PYTHONDONTWRITEBYTECODE="1"), capture_output=True, text=True)
            try:
                return _j.loads(r.stdout[len("AUDIT:"):]) if r.stdout.startswith("AUDIT:") else ["(探針沒輸出)" + r.stderr[-200:]]
            except ValueError:
                return ["(探針輸出不是 JSON)"]
        for name, (body, want_bad) in cases.items():
            ev = probe(name, body)
            check(f"r1丁 探針:{name} → {'違規' if want_bad else '乾淨'}", bool(ev) == want_bad, str(ev)[:300])
            shared_real = _os.path.realpath(str(tmp / "_hookshared.py"))
            for evs in want_ev.get(name, ()):
                hit = [e for e in ev if isinstance(e, list) and e and e[0] in evs and len(e) > 1
                       and _os.path.realpath(str(e[1])) in ((shared_real,) if "open" in evs else (_os.path.realpath(str(tmp)),))]
                check(f"r2丁 探針:{name} 記到 {'/'.join(evs)} 那一筆(放寬那條腿沒漏放)", bool(hit), str(ev)[:300])
    finally:
        _sh.rmtree(tmp, ignore_errors=True)
        _sh.rmtree(cwd, ignore_errors=True)


def t_lwt_r1_git_states():
    """[r1 戊] rebase(apply 型)、REBASE_HEAD、cherry-pick、revert 進行中都整次不檢查(合約席 F3:原本只測了合併與 rebase-merge)。"""
    print("t_lwt_r1_git_states")
    import shutil as _sh
    m = _lng_module()
    for name, label, is_dir in (("rebase-apply", "rebase", True), ("REBASE_HEAD", "rebase", False),
                                ("CHERRY_PICK_HEAD", "cherry-pick", False), ("REVERT_HEAD", "revert", False)):
        root, git = _lwt_repo()
        try:
            check(f"★前置★ r1戊 {name} 不在時可以檢查", m._lint_wt_unready(root) is None, str(m._lint_wt_unready(root)))
            p = root / ".git" / name
            if is_dir:
                p.mkdir()
            else:
                p.write_text(git("rev-parse", "HEAD").stdout, encoding="utf-8")
            got = m._lint_wt_unready(root)          # 代碼審 r2 乙組:回 (種類, 原因);進行中是刻意不查
            kind, why = got if got else (None, None)
            check(f"r1戊 {name} 進行中 → 不檢查、原因講{label}、刻意不查", why is not None and label in why and name in why and kind == "deliberate", str(got))
        finally:
            _sh.rmtree(root, ignore_errors=True)


def t_lwt_r1_budget_from_entry():
    """[r1 戊] --budget 從指令一開始起算:指令前段(找 repo 根)慢 1 秒時,交給判定的剩餘時間要少掉那 1 秒(合約席 F4:原斷言恆真)。"""
    print("t_lwt_r1_budget_from_entry")
    import contextlib as _cl
    import io as _io
    import shutil as _sh
    import time as _t
    root, git = _lwt_repo()
    m = _lng_module()
    seen = {}
    orig_v, orig_a = m._lint_new_verdict, m._anchor_repo_root
    try:
        m._lint_new_verdict = lambda repo_root, diff_range, deadline=None, **kw: (seen.__setitem__("left", deadline - _t.monotonic()),
                                                                                  {"status": "clean", "new": [], "warnings": [], "reason": "x"})[1]

        def slow(repo):
            _t.sleep(1.0)
            return orig_a(repo)
        m._anchor_repo_root = slow
        with _cl.redirect_stdout(_io.StringIO()), _cl.redirect_stderr(_io.StringIO()):
            m.cmd_lint_new(diff_range="main..HEAD", repo=str(root), budget="7")
        check("r1戊 前段慢 1 秒 → 判定拿到的剩餘時間 ≤ 6.1 秒", seen.get("left") is not None and seen["left"] <= 6.1, str(seen))
    finally:
        m._lint_new_verdict, m._anchor_repo_root = orig_v, orig_a
        _sh.rmtree(root, ignore_errors=True)


def t_slh_r1_needs_rc_one():
    """[r1 戊] 擋下要三件事都成立:退出碼不是 1(0、3、被訊號殺掉的負數)但最後一行是 blocked JSON → 不擋(合約席 F5)。"""
    print("t_slh_r1_needs_rc_one")
    import shutil as _sh
    base = Path(tempfile.mkdtemp(prefix="gctl-r1rc-"))
    try:
        env, home, repo, _lb = _slh_env(base)
        _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": "rc", "prompt_id": "p", "cwd": str(repo)}, env)
        stop = {"hook_event_name": "Stop", "session_id": "rc", "prompt_id": "p", "cwd": str(repo), "stop_hook_active": False}
        _slh_plan(base, {"lint": {"rc": 1, "stdout": _slh_lint_json("c" * 16, [_slh_item()])}})
        check("★前置★ r1戊 rc1 加 blocked JSON → 擋(對照)", _slh_block(_slh_run(stop, env)) is not None, "")
        for i, rc in enumerate((0, 3, 143)):
            _slh_plan(base, {"lint": {"rc": rc, "stdout": _slh_lint_json(f"d{i}" + "0" * 14, [_slh_item()])}})
            r = _slh_run(stop, env)
            check(f"r1戊 退出碼 {rc} 而最後一行是 blocked JSON → 不擋", _slh_block(r) is None, r.stdout[-200:])
    finally:
        _sh.rmtree(base, ignore_errors=True)


def t_impact_r1_kts_and_once():
    """[r1 戊] .kts(建置腳本)不推決策列、鉤子也不送 delta_new;.kt 照送(合約席 F6 裁定)。
    改 kt 檔時整份與新內容一次取段,結果跟各取一次相同(通才席 F6)。"""
    print("t_impact_r1_kts_and_once")
    import json as _j
    import os as _os
    import shutil as _sh
    hm = _load_hook_mod("impact_hook_r1_kts", "impact-hook.py")
    for pl in ({"tool_name": "Edit", "tool_input": {"old_string": "OLD", "new_string": "NEW"}},
               {"tool_name": "MultiEdit", "tool_input": {"edits": [{"old_string": "o1", "new_string": "n1"}, {"old_string": "o2", "new_string": "n2"}]}},
               {"tool_name": "Write", "tool_input": {"content": "C" * (hm.DELTA_TEXT_CAP + 5)}}):
        full = hm.extract_delta_text(pl)
        # 代碼審 r2 通才席 F3:新內容只剩 extract_delta_texts 一個入口;整份那半跟 extract_delta_text 相同,新內容那半照 Edit/MultiEdit/Write 的新段自己組
        ti = pl["tool_input"]
        want_new = (ti.get("new_string") if pl["tool_name"] == "Edit" else
                    "\n".join(e["new_string"] for e in ti["edits"]) if pl["tool_name"] == "MultiEdit" else ti["content"])
        got = hm.extract_delta_texts(pl)
        check(f"r1戊 一次取段:整份那半跟單取相同({pl['tool_name']})", got[:2] == full, "")
        check(f"r1戊 一次取段:新內容那半只含新段({pl['tool_name']})", got[2] == want_new[:hm.DELTA_TEXT_CAP] and got[3] == (len(want_new) > hm.DELTA_TEXT_CAP), "")
    repo = _drow_repo()
    try:
        sent = []
        hm._run_impact = lambda cmd, stdin_payload, timeout, repo_, fails: (sent.append(_j.loads(stdin_payload)), None)[1]
        (repo / "app" / "build.gradle.kts").write_text("plugins {}\n", encoding="utf-8")
        for rel in ("app/Screen.kt", "app/build.gradle.kts"):
            pl = {"tool_name": "Edit", "session_id": "", "tool_input": {"file_path": str(repo / rel), "old_string": "a", "new_string": "b"}}
            hm._impact_for_file(pl, str(repo), str(repo / rel), "", "lumos")
        check("★前置★ r1戊 兩次都送了 impact", len(sent) == 2, str(sent))
        check("r1戊 .kt 送 delta_new", len(sent) == 2 and sent[0].get("delta_new") == "b", str(sent[:1]))
        check("r1戊 .kts 不送 delta_new", len(sent) == 2 and "delta_new" not in sent[1], str(sent[1:]))
        lm = _load_lumos_inproc()
        real_cat = Path(GRAPHCTL).resolve().parents[1] / _KTCAT_REL
        table, _e = lm._kt_decision_table(path=real_cat)
        rows = _drow_pick_rows(table, 1)
        trig = rows[0][1] if rows else "x"
        env = dict(_os.environ, LUMOS_KT_CATALOG=str(real_cat))
        _r, d = _drow_impact(repo, "app/Screen.kt", {"query": "x", "prospective": {}, "delta_text": f"val x = {trig}()\n", "delta_new": f"val x = {trig}()\n"}, env=env)
        check("★前置★ r1戊 同一個觸發字在 .kt 會推", bool(d.get("decision_rows")), str(d.get("decision_rows")))
        _r, d = _drow_impact(repo, "app/build.gradle.kts", {"query": "x", "prospective": {}, "delta_text": f"val x = {trig}()\n", "delta_new": f"val x = {trig}()\n"}, env=env)
        check("r1戊 lumos 對 .kts 不推決策列", not d.get("decision_rows"), str(d.get("decision_rows")))
    finally:
        _sh.rmtree(repo, ignore_errors=True)


def t_lwt_r1_help_and_skeleton():
    """[r1 戊] lint-new 說明講清楚「檢查本身不寫治理帳,只有 --record-stop-block 記一筆」(架構對齊席 F4);
    判定結果的骨架兩種模式共用一份 _lint_new_out,加鍵不用兩邊跟(架構對齊席 F8)。"""
    print("t_lwt_r1_help_and_skeleton")
    import os as _os
    import shutil as _sh
    import subprocess as _sp
    r = _sp.run([sys.executable, GRAPHCTL, "lint-new", "--help"], capture_output=True, text=True, timeout=60)
    sub = _sp.run([sys.executable, GRAPHCTL, "--help"], capture_output=True, text=True, timeout=60)
    check("r1戊 lint-new 的說明講到只有 --record-stop-block 記帳", "--record-stop-block" in (sub.stdout + r.stdout)
          and "檢查本身不寫治理帳" in sub.stdout, sub.stdout[-400:])
    m = _lng_module()
    check("★前置★ r1戊 有共用骨架", callable(getattr(m, "_lint_new_out", None)), "")
    root, git = _lwt_repo()
    old = _os.environ.get("LUMOS_SKIP_LINT_NEW")
    try:
        orig = m._lint_new_out
        m._lint_new_out = lambda r_: dict(orig(r_), _probe_key=1)
        _os.environ["LUMOS_SKIP_LINT_NEW"] = "1"
        wt = m._lint_new_wt_verdict(root)
        df = m._lint_new_verdict(root, "HEAD..HEAD")
        check("r1戊 工作樹與 --diff 兩種模式都從共用骨架起", wt.get("_probe_key") == 1 and df.get("_probe_key") == 1, f"{sorted(wt)} {sorted(df)}")
    finally:
        if old is None:
            _os.environ.pop("LUMOS_SKIP_LINT_NEW", None)
        else:
            _os.environ["LUMOS_SKIP_LINT_NEW"] = old
        _sh.rmtree(root, ignore_errors=True)


def t_lwt_r1_git_filter_off():
    """[r1 戊] 工作樹模式查狀態時不執行被打開目錄自帶的內容過濾器(資安席 F2:`git status` 遇到大小相同但內容改過的檔
    會跑 filter.<名>.clean);名字含 = 也照樣檢查(r3 起不列名字、不跑會經過濾器的指令)。對照:同一個現場直接跑 git status 會造出記號檔。"""
    print("t_lwt_r1_git_filter_off")
    import shutil as _sh
    import subprocess as _sp
    import time as _t
    helper = Path(tempfile.mkdtemp(prefix="gctl-r1gf-"))
    _lwt_fake_sg(helper)
    roots = []
    try:
        for label, drv in (("一般名字", "evil"), ("名字含等號", "a=b")):
            root, git = _lwt_repo()
            roots.append(root)
            marker = helper / f"PWNED-{len(roots)}"
            (root / ".gitattributes").write_text(f"*.kt filter={drv}\n", encoding="utf-8")
            git("config", f"filter.{drv}.clean", f"touch '{marker}'; cat")
            git("config", f"filter.{drv}.required", "true")
            since = _t.time()
            old = (root / "app" / "Old.kt").read_text(encoding="utf-8")
            _lwt_put(root, "app/Old.kt", old.replace("old", "olx"), since + 5)
            if drv == "evil":
                probe = Path(tempfile.mkdtemp(prefix="gctl-r1gp-"))
                try:
                    _sh.copytree(root, probe / "r", symlinks=True)
                    _sp.run(["git", "-C", str(probe / "r"), "status", "--porcelain"], capture_output=True)
                    check("★前置★ r1戊 同一個現場直接跑 git status 會執行過濾器", marker.exists(), "")
                finally:
                    _sh.rmtree(probe, ignore_errors=True)
                    marker.unlink(missing_ok=True)
            r = _lwt_run(root, helper, "--worktree", "--since", str(since), "--json")
            check(f"r1戊 過濾器{label}:lint-new 工作樹模式不執行它", not marker.exists(), (r.stdout + r.stderr)[-300:])
            # 代碼審 r3 甲組起不再列過濾器名字(改成根本不跑會經過濾器的指令),名字含 = 也照樣檢查
            check(f"r1戊 過濾器{label}:照樣檢查(不是沒檢查到)", r.returncode in (0, 1), f"rc={r.returncode} {(r.stdout + r.stderr)[-300:]}")
    finally:
        _sh.rmtree(helper, ignore_errors=True)
        for rr in roots:
            _sh.rmtree(rr, ignore_errors=True)


# ── 回合結束寫法檢查代碼審 r2 的修補(Projects/Android寫法回合結束檢查與改檔前推列_計劃 審計修正紀錄)──────────────

def _r2_exe(path, body):
    """寫一支會留記號的 sh 腳本、給執行權限,回路徑字串。"""
    import os as _os
    p = Path(path)
    p.write_text("#!/bin/sh\n" + body, encoding="utf-8")
    _os.chmod(p, 0o755)
    return str(p)


def _r2_live(root, marker, *git_args):
    """前置:把現場整份拷到別處、直接跑一次一般的 git(預設 status),記號檔會不會被造出來(證明惡意設定真的會被執行)。
    拷貝裡的設定值是絕對路徑,所以記號落在同一個位置;跑完把記號刪掉。"""
    import shutil as _sh
    import subprocess as _sp
    probe = Path(tempfile.mkdtemp(prefix="gctl-r2lv-"))
    try:
        _sh.copytree(root, probe / "r", symlinks=True)
        _sp.run(["git", "-C", str(probe / "r"), *(git_args or ("status", "--porcelain"))], capture_output=True)
        hit = Path(marker).exists()
    finally:
        _sh.rmtree(probe, ignore_errors=True)
        Path(marker).unlink(missing_ok=True)
    return hit


def t_lwt_r2_untrusted_exec_paths():
    """[r2 甲] 工作樹模式的 git 呼叫不執行被打開目錄自帶的設定:core.fsmonitor(正確性席 F1)、過濾器的 clean 與 process
    (合約席 F2:原本只測 clean)、子 repo 自己 .git/config 裡的過濾器(資安席 F1:外層清單列不到它的名字,status 要帶
    --ignore-submodules=all)。每條各自一個現場,先證明一般的 git status 真的會執行它,再跑 lint-new 看記號檔不出現。"""
    print("t_lwt_r2_untrusted_exec_paths")
    import shutil as _sh
    import time as _t
    helper = Path(tempfile.mkdtemp(prefix="gctl-r2ux-"))
    _lwt_fake_sg(helper)
    roots = []
    try:
        def setup_fsmonitor(root, git, marker):
            git("config", "core.fsmonitor", _r2_exe(helper / "fsm.sh", f"touch '{marker}'\nexit 1\n"))

        def setup_clean(root, git, marker):
            (root / ".gitattributes").write_text("*.kt filter=evc\n", encoding="utf-8")
            git("config", "filter.evc.clean", f"touch '{marker}'; cat")

        def setup_process(root, git, marker):
            (root / ".gitattributes").write_text("*.kt filter=evp\n", encoding="utf-8")
            git("config", "filter.evp.process", _r2_exe(helper / "proc.sh", f"touch '{marker}'\nexit 1\n"))

        def setup_sub(root, git, marker):
            import subprocess as _sp
            sub = root / "sub"
            sub.mkdir()
            sg = lambda *a: _sp.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", *a], cwd=str(sub), capture_output=True, text=True)
            sg("init", "-q")
            (sub / ".gitattributes").write_text("*.txt filter=evs\n", encoding="utf-8")
            (sub / "s.txt").write_text("aa\n", encoding="utf-8")
            sg("add", "-A")
            sg("commit", "-qm", "s", "--no-verify")
            sg("config", "filter.evs.clean", f"touch '{marker}'; cat")
            git("add", "sub")
            git("commit", "-qm", "gitlink", "--no-verify")
            _t.sleep(1.1)
            (sub / "s.txt").write_text("bb\n", encoding="utf-8")       # 大小不變、內容改了:要算內容才知道髒不髒
        for label, setup in (("core.fsmonitor", setup_fsmonitor), ("過濾器 clean", setup_clean),
                             ("過濾器 process", setup_process), ("子 repo 的過濾器", setup_sub)):
            root, git = _lwt_repo()
            roots.append(root)
            marker = helper / f"PWNED-{len(roots)}"
            setup(root, git, marker)
            since = _t.time()
            old = (root / "app" / "Old.kt").read_text(encoding="utf-8")
            _lwt_put(root, "app/Old.kt", old.replace("old", "olx"), since + 5)    # 大小不變的改動
            check(f"★前置★ r2甲 {label}:同一個現場直接跑 git status 會執行它", _r2_live(root, marker), label)
            r = _lwt_run(root, helper, "--worktree", "--since", str(since), "--json")
            check(f"r2甲 {label}:lint-new 工作樹模式不執行它", not marker.exists(), (r.stdout + r.stderr)[-300:])
            check(f"r2甲 {label}:照樣檢查(不是整次沒檢查到)", r.returncode in (0, 1), f"rc={r.returncode} {(r.stdout + r.stderr)[-300:]}")
            marker.unlink(missing_ok=True)
    finally:
        _sh.rmtree(helper, ignore_errors=True)
        for rr in roots:
            _sh.rmtree(rr, ignore_errors=True)


def _r2_git_spy():
    """把 subprocess.Popen 換成會記下每次 git 參數的版本 → (記錄清單, 還原函式)。只記第一個詞是 git 的。"""
    import os as _os
    import subprocess as _sp
    log, orig = [], _sp.Popen

    class P(orig):
        def __init__(s, args, *a, **k):
            if isinstance(args, (list, tuple)) and args and _os.path.basename(str(args[0])) == "git":
                log.append([str(x) for x in args])
            super().__init__(args, *a, **k)
    _sp.Popen = P
    return log, (lambda: setattr(_sp, "Popen", orig))


def _r2_has_seq(argv, seq):
    n = len(seq)
    return any(argv[i:i + n] == list(seq) for i in range(len(argv) - n + 1))


def t_lwt_r2_untrusted_single_source():
    """[r2 甲] 「不信任 repo」的 git -c 參數主程式只有一份(_git_untrusted_c):內容對齊鉤子 _hookshared._GIT_UNSAFE_CONFIG 並補齊
    core.fsmonitor=false、core.hooksPath=/dev/null、diff.external=、每個過濾器的 clean= smudge= process= required=false;
    lint-new 工作樹模式與 spec-freeze 跑一趟,每個 git 呼叫都帶整份;工作樹模式一次都不跑 status、diff(r3 起);
    舊的兩份(_SPEC_FREEZE_GIT_C、_lint_wt_filter_args)不在了。"""
    print("t_lwt_r2_untrusted_single_source")
    import contextlib as _cl
    import io as _io
    import os as _os
    import shutil as _sh
    import time as _t
    m = _lng_module()
    check("r2甲 舊的兩份不在了(單一來源)", not hasattr(m, "_SPEC_FREEZE_GIT_C") and not hasattr(m, "_lint_wt_filter_args"),
          str([n for n in ("_SPEC_FREEZE_GIT_C", "_lint_wt_filter_args") if hasattr(m, n)]))
    gen = getattr(m, "_git_untrusted_c", None)
    check("★前置★ r2甲 產生器 _git_untrusted_c 在", callable(gen), "")
    if not callable(gen):
        return
    helper = Path(tempfile.mkdtemp(prefix="gctl-r2ss-"))
    _lwt_fake_sg(helper)
    root, git = _lwt_repo()
    try:
        git("config", "filter.lfs.process", "git-lfs filter-process")
        git("config", "filter.only-smudge.smudge", "cat")
        git("config", "filter.only-req.required", "true")
        args = gen()
        pairs = {args[i + 1] for i in range(0, len(args) - 1, 2) if args[i] == "-c"}
        want = {"core.fsmonitor=false", "core.hooksPath=/dev/null", "diff.external=", "log.showSignature=false", "log.diffMerges=separate",
                "gpg.program=", "gpg.openpgp.program=", "gpg.x509.program=", "gpg.ssh.program="}
        # 代碼審 r3 甲組:過濾器不再列名字逐個關(名字含非 UTF-8 時列不到),改成不跑會經過濾器的指令;產生器只給固定那幾項(2026-12-28 加驗簽章那組)
        check("r3甲 產生器只給固定那幾項(不再列過濾器)", pairs == want and len(args) == 2 * len(want), str(sorted(pairs)))
        hs = _load_hook_mod("hookshared_r2_align", "_hookshared.py")
        check("r2甲 鉤子清單上的每一項主程式都關掉(對齊 _GIT_UNSAFE_CONFIG)",
              all(any(p.startswith(k + "=") for p in pairs) for k in hs._GIT_UNSAFE_CONFIG), str(hs._GIT_UNSAFE_CONFIG))
        # 工作樹模式跑一趟(要真的跑到工具,才走得到讀 HEAD 內容那一段)
        since = _t.time()
        _lwt_put(root, "app/Old.kt", _LWT_OLD + "fun y() = 1\n", since + 5)
        _lwt_put(root, "app/New.kt", "fun n() {\n" + _LWT_BAD + "}\n", since + 5)
        old_path = _os.environ.get("PATH", "")
        _os.environ["PATH"] = str(helper / "bin") + _os.pathsep + old_path
        log, restore = _r2_git_spy()
        try:
            with _cl.redirect_stdout(_io.StringIO()), _cl.redirect_stderr(_io.StringIO()):
                rc = m.cmd_lint_new(worktree=True, since=str(since), repo=str(root), as_json=True)
        finally:
            restore()
            _os.environ["PATH"] = old_path
            _os.environ.pop("GIT_OPTIONAL_LOCKS", None)
        full = gen()
        calls = [a for a in log if "--get-regexp" not in a]
        check("★前置★ r2甲 工作樹模式真的跑到工具(rc1)而且有 git 呼叫", rc == 1 and len(calls) >= 4, f"rc={rc} {len(calls)}")
        miss = [" ".join(a)[:160] for a in calls if not _r2_has_seq(a, full)]
        check("r2甲 工作樹模式每個 git 呼叫都帶整份不信任參數", not miss, str(miss[:3]))
        sts = [a for a in calls if "status" in a or "diff" in a]
        check("r3甲 工作樹模式一次都不跑 status 或 diff(會經內容過濾器)", not sts, str([" ".join(a)[-120:] for a in sts]))
        # spec-freeze 跑一趟(路徑寫法:建提交、讀回)
        _r, wt = _lr_repo()
        rel = "docs/kg-knowledge/Projects/丙_計劃.md"
        _lr_write(wt, {rel: "# 丙\n草稿\n"})
        out = _lr_out(wt)
        here = _os.getcwd()
        log, restore = _r2_git_spy()
        try:
            _os.chdir(str(wt))
            with _cl.redirect_stdout(_io.StringIO()), _cl.redirect_stderr(_io.StringIO()):
                frc = m.cmd_spec_freeze(rel, str(out))
        finally:
            restore()
            _os.chdir(here)
        full = gen()
        calls = [a for a in log if "--get-regexp" not in a]
        check("★前置★ r2甲 spec-freeze 跑成功", frc == 0 and len(calls) >= 5, f"rc={frc} {len(calls)}")
        miss = [" ".join(a)[:160] for a in calls if not _r2_has_seq(a, full)]
        check("r2甲 spec-freeze 每個 git 呼叫都帶整份不信任參數", not miss, str(miss[:3]))
    finally:
        _sh.rmtree(helper, ignore_errors=True)
        _sh.rmtree(root, ignore_errors=True)


def _r2_wt_json(m, root, since, patches=None, budget=None):
    """在程序內跑一次 lint-new --worktree --json(可先換掉模組裡幾支函式)→ (rc, 最後一行 JSON)。"""
    import contextlib as _cl
    import io as _io
    import json as _j
    import os as _os
    saved = {k: getattr(m, k) for k in (patches or {})}
    for k, v in (patches or {}).items():
        setattr(m, k, v)
    buf = _io.StringIO()
    try:
        with _cl.redirect_stdout(buf), _cl.redirect_stderr(_io.StringIO()):
            rc = m.cmd_lint_new(worktree=True, since=str(since), repo=str(root), as_json=True,
                                **({"budget": str(budget)} if budget is not None else {}))
    finally:
        for k, v in saved.items():
            setattr(m, k, v)
        _os.environ.pop("GIT_OPTIONAL_LOCKS", None)
    lines = [ln for ln in buf.getvalue().splitlines() if ln.strip()]
    try:
        return rc, _j.loads(lines[-1]) if lines else {}
    except ValueError:
        return rc, {}


def t_lwt_r2_unchecked_kind_json():
    """[r2 乙] lint-new --worktree --json 明寫這次 rc3 是刻意不查(deliberate)、沒能檢查(failed)還是時間或參數長度不夠(timeout):
    git 算不出工作樹改動、讀不出 HEAD 內容 → failed(通才席 F1:原本這幾條 undone 是空的,鉤子當成刻意不查記 ok;過濾器那條 r3 起不存在);
    超過上限、合併中、宣告檔沒提交、不在白名單 → deliberate;預算不夠 → timeout;不是 rc3 → null。"""
    print("t_lwt_r2_unchecked_kind_json")
    import os as _os
    import shutil as _sh
    import time as _t
    m = _lng_module()
    helper = Path(tempfile.mkdtemp(prefix="gctl-r2uk-"))
    _lwt_fake_sg(helper)
    roots = []
    old_path = _os.environ.get("PATH", "")
    _os.environ["PATH"] = str(helper / "bin") + _os.pathsep + old_path
    try:
        def fresh(**kw):
            root, git = _lwt_repo(**kw)
            roots.append(root)
            return root, git
        root, git = fresh()
        since = _t.time()
        _lwt_put(root, "app/New.kt", "fun n() {\n" + _LWT_BAD + "}\n", since + 5)
        rc, j = _r2_wt_json(m, root, since)
        check("★前置★ r2乙 正常擋下 → rc1、欄位是 null", rc == 1 and "unchecked_kind" in j and j["unchecked_kind"] is None, f"rc={rc} {j.get('unchecked_kind', '(沒有欄位)')}")
        orig_changed = m._lint_wt_changed

        def changed_fails(repo_root, paths=()):
            return orig_changed(repo_root, paths) if paths else None
        for label, patches in (("git 算不出工作樹改動", {"_lint_wt_changed": changed_fails}),
                               ("讀不出 HEAD 內容", {"_lint_wt_blobs": lambda *a, **k: None})):
            rc, j = _r2_wt_json(m, root, since, patches)
            check(f"r2乙 {label} → rc3、沒能檢查(failed)", rc == 3 and j.get("unchecked_kind") == "failed", f"rc={rc} {j}")
        r4, g4 = fresh()
        for i in range(51):
            _lwt_put(r4, f"app/M{i}.kt", "fun m() = 1\n", since + 5)
        rc, j = _r2_wt_json(m, r4, since)
        check("r2乙 超過 50 支 → rc3、刻意不查(deliberate)", rc == 3 and j.get("unchecked_kind") == "deliberate", f"rc={rc} {j}")
        r5, g5 = fresh()
        (r5 / ".lumos" / "config.json").write_text("{}", encoding="utf-8")
        _lwt_put(r5, "app/New.kt", "fun n() = 1\n", since + 5)
        rc, j = _r2_wt_json(m, r5, since)
        check("r2乙 宣告檔沒提交 → rc3、刻意不查(deliberate)", rc == 3 and j.get("unchecked_kind") == "deliberate", f"rc={rc} {j}")
        r6, g6 = fresh(cmds=["ast-grep scan --config rel.yml {LINT_FILES} > {LINT_SARIF_OUT}"])
        _lwt_put(r6, "app/New.kt", "fun n() = 1\n", since + 5)
        rc, j = _r2_wt_json(m, r6, since)
        check("r2乙 不在白名單 → rc3、刻意不查(deliberate)", rc == 3 and j.get("unchecked_kind") == "deliberate", f"rc={rc} {j}")
        rc, j = _r2_wt_json(m, root, since, {"_LINT_NEW_WORKTREE_FLOOR_SEC": 10 ** 9})
        check("r2乙 預算不夠沒跑到 → rc3、timeout", rc == 3 and j.get("unchecked_kind") == "timeout", f"rc={rc} {j}")
        _os.environ["PATH"] = _lwt_nogit_path(helper)          # 只有 git、沒有 ast-grep:工具跑不出結果
        try:
            rc, j = _r2_wt_json(m, root, since)
        finally:
            _os.environ["PATH"] = str(helper / "bin") + _os.pathsep + old_path
        check("r2乙 工具沒裝(環境不可用)→ rc3、沒能檢查(failed)", rc == 3 and j.get("status") == "env-unavailable"
              and j.get("unchecked_kind") == "failed", f"rc={rc} {j}")
    finally:
        _os.environ["PATH"] = old_path
        _sh.rmtree(helper, ignore_errors=True)
        for rr in roots:
            _sh.rmtree(rr, ignore_errors=True)


def t_slh_r2_unchecked_field():
    """[r2 乙] 收工鉤子照 lint-new 明寫的 unchecked_kind 記事件,不再從 undone 的種類推測:failed → error(undone 空也一樣)、
    timeout → timeout、deliberate → ok;欄位缺或值不認得 → error(寧可記失敗,不准記成綠);JSON 不是物件 → error;
    開不了 lint-new → error(合約席 F5:原本這幾條分支沒有任何斷言)。"""
    print("t_slh_r2_unchecked_field")
    import json as _j
    import shutil as _sh
    base = Path(tempfile.mkdtemp(prefix="gctl-r2uf-"))
    try:
        env, home, repo, _lb = _slh_env(base)

        def one(stdout):
            _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": "uf", "prompt_id": "p", "cwd": str(repo)}, env)
            _slh_plan(base, {"lint": {"rc": 3, "stdout": stdout}})
            before = len(_r1_hook_kinds(repo))
            _slh_run({"hook_event_name": "Stop", "session_id": "uf", "prompt_id": "p", "cwd": str(repo), "stop_hook_active": False}, env)
            return _r1_hook_kinds(repo)[before:]

        def js(kind, undone=(), status="not-checked", drop=False):
            d = {"status": status, "rc_class": "unchecked", "batch": "", "total": 0, "new": [], "undone": list(undone),
                 "skipped": [], "reason": "x", "unchecked_kind": kind}
            if drop:
                d.pop("unchecked_kind")
            return _j.dumps(d) + "\n"
        check("r2乙 failed、undone 空 → error", one(js("failed")) == ["error"], str(_r1_hook_kinds(repo)[-2:]))
        check("r2乙 timeout → timeout", one(js("timeout")) == ["timeout"], str(_r1_hook_kinds(repo)[-2:]))
        check("r2乙 deliberate → ok", one(js("deliberate")) == ["ok"], str(_r1_hook_kinds(repo)[-2:]))
        check("r2乙 deliberate 但 undone 寫著 budget → 照欄位記 ok(不再看 undone 推測)",
              one(js("deliberate", [{"kind": "budget", "cmd": "x"}])) == ["ok"], str(_r1_hook_kinds(repo)[-2:]))
        check("r2乙 欄位缺 → error", one(js(None, drop=True)) == ["error"], str(_r1_hook_kinds(repo)[-2:]))
        check("r2乙 欄位值不認得 → error", one(js("whatever")) == ["error"], str(_r1_hook_kinds(repo)[-2:]))
        check("r2乙 JSON 不是物件 → error", one("[1, 2]\n") == ["error"], str(_r1_hook_kinds(repo)[-2:]))
    finally:
        _sh.rmtree(base, ignore_errors=True)
    hm = _load_hook_mod("slh_r2_popen_fail", "stop-lint-hook.py")
    marks = []
    hm._mark_event = lambda kind, note: marks.append(kind)
    hm._trusted_lumos = lambda: "/bin/echo"

    def boom(*a, **k):
        raise OSError("開不了")
    import subprocess as _sp
    orig = hm.subprocess.Popen
    tmp = Path(tempfile.mkdtemp(prefix="gctl-r2uh-"))
    try:
        import os as _os
        saved_home, saved_gcp = _os.environ.get("HOME"), _os.environ.get("GIT_CONFIG_PARAMETERS")
        _os.environ["HOME"] = str(tmp)
        sh = hm._shared()
        hm._on_prompt({"session_id": "of", "prompt_id": "p"}, sh)
        hm.subprocess.Popen = boom
        rc = hm._on_stop({"session_id": "of", "prompt_id": "p"}, tmp)
    finally:
        hm.subprocess.Popen = orig
        for k, v in (("HOME", saved_home), ("GIT_CONFIG_PARAMETERS", saved_gcp)):
            if v is None:
                _os.environ.pop(k, None)
            else:
                _os.environ[k] = v
        _sh.rmtree(tmp, ignore_errors=True)
    check("r2乙 開不了 lint-new → rc0、記 error", rc == 0 and marks == ["error"], f"rc={rc} {marks}")


def t_lwt_r2_placeholder_one_core():
    """[r2 丙] 佔位符展開只有一份核心(_lint_placeholder_words:佔位符 → 檔案清單、逗號串的相對路徑改寫),
    shell 字串版(_lint_cmd_with_files)與參數清單版(_lint_wt_argv)都呼叫它、自己不再改寫路徑(架構對齊席 F1);
    兩版展開結果相同(字串版切詞後 = 清單版)。用不用 shell 只有一種傳法:_lint_spawn 收 argv=,不再看型別;
    參數清單版開不了程序時只把「找不到執行檔/沒權限」當沒裝,接 SARIF 的檔開不了照樣往外丟(架構對齊席 F2、F5)。"""
    print("t_lwt_r2_placeholder_one_core")
    import ast as _ast
    import inspect as _insp
    import shlex as _shlex
    import shutil as _sh
    m = _lng_module()
    core = getattr(m, "_lint_placeholder_words", None)
    check("★前置★ r2丙 共用核心 _lint_placeholder_words 在", callable(core), "")
    for fn in ("_lint_cmd_with_files", "_lint_wt_argv"):
        src = _insp.getsource(getattr(m, fn))
        body = "\n".join(ln for ln in src.splitlines() if not ln.lstrip().startswith("#"))
        tree = _ast.parse(src)
        calls = {c.func.id for c in _ast.walk(tree) if isinstance(c, _ast.Call) and isinstance(c.func, _ast.Name)}
        check(f"r2丙 {fn} 呼叫共用核心、自己不改寫相對路徑", "_lint_placeholder_words" in calls and "relpath" not in body, fn)
    if callable(core):
        # 核心本身照獨立期望值驗(兩版共用它,改壞核心時兩版一起變,等價比對看不出來)
        got = core(["/r/a.kt", "/r/sub/b,c.kt", "rel/d.kt"], "/r")
        check("r2丙 核心:{LINT_FILES} 原樣、{LINT_FILES_CSV} 絕對路徑改相對、本來相對的不動",
              got == {"{LINT_FILES}": ["/r/a.kt", "/r/sub/b,c.kt", "rel/d.kt"], "{LINT_FILES_CSV}": ["a.kt,sub/b,c.kt,rel/d.kt"]}, str(got))
    cmd = "ast-grep scan --config /x/sg.yml --format sarif {LINT_FILES} > {LINT_SARIF_OUT}"
    csv = "detekt --input {LINT_FILES_CSV} --report sarif:{LINT_SARIF_OUT}"
    for files, d in ((["/r/a b.kt", "/r/x$(id).kt", "/r/q'uo\"te.kt"], "/r"), (["rel/a.kt", "/r/sub/b,c.kt"], "/r"), (["/abs/z.kt"], None)):
        s = m._lint_cmd_with_files(cmd, files, d)
        a = m._lint_wt_argv(cmd, files, d)
        check(f"r2丙 {{LINT_FILES}} 兩版展開相同({files[0]})", [w for w in _shlex.split(s) if w not in (">", "{LINT_SARIF_OUT}")] == a, f"{s} || {a}")
        cs = m._lint_cmd_with_files(csv.replace(" --report sarif:{LINT_SARIF_OUT}", ""), files, d)
        ca = m._lint_wt_argv(csv.replace(" --report sarif:{LINT_SARIF_OUT}", ""), files, d)
        check(f"r2丙 {{LINT_FILES_CSV}} 兩版展開相同({files[0]})", _shlex.split(cs) == ca, f"{cs} || {ca}")
    check("r2丙 開關只有一種傳法:不再有 _lint_spawn_argv、_lint_spawn 收 argv=", not hasattr(m, "_lint_spawn_argv")
          and "argv" in _insp.signature(m._lint_spawn).parameters and "isinstance(injected_cmd, list)" not in _insp.getsource(m._lint_spawn),
          "")
    check("r2丙 _lint_new_run_one 的開關跟設定鍵同名(wt_argv)", "wt_argv" in _insp.signature(m._lint_new_run_one).parameters, "")
    if "argv" in _insp.signature(m._lint_spawn).parameters:
        tmp = Path(tempfile.mkdtemp(prefix="gctl-r2sp-"))
        try:
            fi = {}
            p = m._lint_spawn(None, str(tmp), fi, out_path=str(tmp / "o.sarif"), argv=[str(tmp / "no-such-tool")])
            check("r2丙 參數清單版:執行檔不在 → None(當沒裝)", p is None and not fi.get("too_long"), str(fi))
            err = None
            try:
                m._lint_spawn(None, str(tmp), {}, out_path=str(tmp / "no-dir" / "o.sarif"), argv=["/bin/echo"])
            except OSError as e:
                err = e
            check("r2丙 參數清單版:接 SARIF 的檔開不了 → 往外丟(不當成工具沒裝)", err is not None, "")
        finally:
            _sh.rmtree(tmp, ignore_errors=True)


def t_slh_r2_reason_cap_sweep():
    """[r2 丁] 擋下原因的 1500 字上限要算進結尾「另 N 條」那行(合約席 F4:測試的六條長路徑剛好沒落在邊界,
    拿掉預留那行照綠):訊息長度從短到長掃一遍,每一種都不超過 1500 字、結尾提示在;放行指令含換行、
    控制字元、反引號時整行不照印(原本只測了反引號)。"""
    print("t_slh_r2_reason_cap_sweep")
    hm = _load_hook_mod("slh_r2_reason", "stop-lint-hook.py")
    sh = hm._shared()
    worst, over = 0, []
    for mlen in range(1, 400, 3):
        for n in (3, 7, 12):
            new = [{"file": f"app/F{i}.kt", "line": i, "rule": "r", "message": "m" * mlen,
                    "waive_cmd": f"lumos lint-waive {i:016x} --file app/F{i}.kt --note \"<為什麼放行>\""} for i in range(n)]
            rs = hm._reason(new, sh)
            worst = max(worst, len(rs))
            shown = rs.count("  • ")
            if len(rs) > 1500 or (shown < n and f"另 {n - shown} 條" not in rs):
                over.append((mlen, n, len(rs), shown))
    check("r2丁 訊息長度掃一遍:整段都不超過 1500 字、沒印完的都有「另 N 條」", not over, f"最長 {worst} 例 {over[:3]}")
    for label, w in (("換行", "lumos lint-waive x\nrm -rf ~"), ("控制字元", "lumos lint-waive x\x1b[2J"), ("反引號", "lumos lint-waive `id`"),
                     ("不是字串", 5), ("空字串", "")):
        check(f"r2丁 放行指令含{label} → 不照印", hm._waive_ok(w) is False, repr(w))
    check("r2丁 一般放行指令 → 照印(對照)", hm._waive_ok("lumos lint-waive 0123456789abcdef --note \"<為什麼放行>\"") is True, "")


def t_slh_r2_turn_start_edges():
    """[r2 丁、戊] 回合起點紀錄的時刻:0、負數不算(合約席 F6:拿掉「正」照綠)、超大整數不丟 OverflowError、
    紀錄檔是深層巢狀的 JSON 不丟 RecursionError(邊界席 F1);鉤子遇到都 rc0、印沒記到起點、不擋。"""
    print("t_slh_r2_turn_start_edges")
    import json as _j
    import shutil as _sh
    hm = _load_hook_mod("slh_r2_turn", "stop-lint-hook.py")
    for label, t in (("0", 0), ("負數", -5), ("超大整數", 10 ** 400), ("NaN", "nan"), ("正常", 1700000000.5)):
        err, got = None, None
        try:
            got = hm._turn_start({"t": t})
        except Exception as e:      # noqa: BLE001
            err = e
        want = 1700000000.5 if label == "正常" else None
        check(f"r2丁 起點的 t 是{label} → {want}、不丟例外", err is None and got == want, f"{got!r} {err!r}")
    base = Path(tempfile.mkdtemp(prefix="gctl-r2ts-"))
    try:
        env, home, repo, _lb = _slh_env(base)
        _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": "ts", "prompt_id": "p", "cwd": str(repo)}, env)
        rec = home / ".cache" / "lumos" / "stop-turn" / "ts"
        _slh_plan(base, {"lint": {"rc": 1, "stdout": _slh_lint_json("c" * 16, [_slh_item()])}})
        for label, text in (("超大整數", '{"prompt_id":"p","t":1' + "0" * 400 + "}"), ("深層巢狀", "[" * 200000)):
            rec.write_text(text, encoding="utf-8")
            r = _slh_run({"hook_event_name": "Stop", "session_id": "ts", "prompt_id": "p", "cwd": str(repo), "stop_hook_active": False}, env)
            check(f"r2戊 起點紀錄是{label} → rc0、不丟例外、不擋、印沒記到起點", r.returncode == 0 and "Traceback" not in r.stderr
                  and _slh_block(r) is None and "沒記到起點" in r.stderr, f"rc={r.returncode} {r.stderr[-300:]}")
    finally:
        _sh.rmtree(base, ignore_errors=True)


def t_hookshared_r2_mark_name_table():
    """[r2 丁] 標記檔名消毒照獨立的期望表驗(合約席 F7:原本拿 _stop_mark_path 對 _mark_name,兩邊同一支函式,改壞一起變):
    只留英數、底線、點、減號,其他換底線;最長 120 字;消毒後是空、"." 或 ".." 回 None。期望值照計劃與 docstring 寫死,不呼叫被測函式算。"""
    print("t_hookshared_r2_mark_name_table")
    sh = _load_hook_mod("hookshared_r2_table", "_hookshared.py")
    table = (("abc-1", "abc-1"), ("a/b", "a_b"), (".", None), ("..", None), ("", None), ("...", "..."), ("x" * 200, "x" * 120),
             ("會談 1", "___1"), ("a\nb", "a_b"), ("A.b_c-9", "A.b_c-9"), ("./..", "._.."), ("x" * 119 + "/", "x" * 119 + "_"))
    for sid, want in table:
        got = sh._mark_name(sid)
        check(f"r2丁 _mark_name({sid[:14]!r}) = {str(want)[:14]!r}", got == want, repr(got))


def t_slh_r2_sigint_sighup_reap():
    """[r2 戊] 鉤子跑 lint-new 時自己收到 SIGINT 或 SIGHUP:跟 SIGTERM 一樣收掉 lint-new 與它登記的工具群組,不留孤兒(邊界席 F2:
    原本 finally 只還原處理器、刪登記檔,lint-new 在自己的 session 裡不會跟著死)。"""
    print("t_slh_r2_sigint_sighup_reap")
    import json as _j
    import os as _os
    import shutil as _sh
    import signal as _sig
    import subprocess as _sp
    import time as _t
    base = Path(tempfile.mkdtemp(prefix="gctl-r2sg-"))
    leftovers = []
    try:
        env, home, repo, _lb = _slh_env(base)
        for name in ("SIGINT", "SIGHUP"):
            (base / "hang.json").unlink(missing_ok=True)
            _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": "sg", "prompt_id": "p", "cwd": str(repo)}, env)
            _slh_plan(base, {"lint": {"hang": "ignore"}})
            payload = _j.dumps({"hook_event_name": "Stop", "session_id": "sg", "prompt_id": "p", "cwd": str(repo), "stop_hook_active": False})
            p = _sp.Popen([sys.executable, str(_SLH_HOOK), "--budget", "60"], stdin=_sp.PIPE, stdout=_sp.PIPE, stderr=_sp.PIPE,
                          env=env, cwd=str(repo), text=True)
            p.stdin.write(payload)
            p.stdin.close()
            t0 = _t.monotonic()
            while not (base / "hang.json").is_file() and _t.monotonic() - t0 < 20:
                _t.sleep(0.1)
            h = _j.loads((base / "hang.json").read_text(encoding="utf-8")) if (base / "hang.json").is_file() else {}
            leftovers += [x for x in (h.get("tool"), h.get("lint")) if x]
            check(f"★前置★ r2戊 {name}:lint-new 開出來了、掛著", bool(h), "")
            _t.sleep(0.3)
            p.send_signal(getattr(_sig, name))
            try:
                p.wait(timeout=15)
            except _sp.TimeoutExpired:
                p.kill()
                p.wait()
            check(f"r2戊 鉤子收到 {name} → lint-new 被收掉", h and _r1_tool_dead(h["lint"]), str(h))
            check(f"r2戊 鉤子收到 {name} → 登記的工具群組被收掉", h and _r1_tool_dead(h["tool"]), str(h))
        # 其他沒接到的例外從 finally 漏出去(這裡讓等 lint-new 那一步丟 RuntimeError):lint-new 一樣被收掉
        (base / "hang.json").unlink(missing_ok=True)
        _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": "sg", "prompt_id": "p", "cwd": str(repo)}, env)
        _slh_plan(base, {"lint": {"hang": "ignore"}})
        payload = _j.dumps({"hook_event_name": "Stop", "session_id": "sg", "prompt_id": "p", "cwd": str(repo), "stop_hook_active": False})
        child = f'''
import sys, os, io, time, subprocess
import importlib.util as U
from importlib.machinery import SourceFileLoader
spec = U.spec_from_file_location("slh", {str(_SLH_HOOK)!r}, loader=SourceFileLoader("slh", {str(_SLH_HOOK)!r}))
hm = U.module_from_spec(spec); spec.loader.exec_module(hm)
orig = subprocess.Popen
class P(orig):
    def communicate(s, *a, **k):
        t0 = time.monotonic()
        while not os.path.exists({str(base / "hang.json")!r}) and time.monotonic() - t0 < 20:
            time.sleep(0.1)
        time.sleep(0.3)
        raise RuntimeError("等 lint-new 時出了別的錯")
subprocess.Popen = P
sys.argv = [{str(_SLH_HOOK)!r}, "--budget", "60"]
sys.stdin = io.StringIO({payload!r})
sys.exit(hm.main())
'''
        r = _sp.run([sys.executable, "-c", child], capture_output=True, text=True, timeout=60, env=env, cwd=str(repo))
        h = _j.loads((base / "hang.json").read_text(encoding="utf-8")) if (base / "hang.json").is_file() else {}
        leftovers += [x for x in (h.get("tool"), h.get("lint")) if x]
        check("★前置★ r2戊 例外那條真的走到(丟出 RuntimeError)", h and "RuntimeError" in r.stderr, r.stderr[-300:])
        check("r2戊 其他例外漏出去 → lint-new 與登記的工具群組都被收掉", h and _r1_tool_dead(h["lint"]) and _r1_tool_dead(h["tool"]), str(h))
    finally:
        for g in leftovers:
            try:
                _os.killpg(g, _sig.SIGKILL)
            except OSError:
                pass
        _sh.rmtree(base, ignore_errors=True)


def t_lwt_r2_blob_size_cap():
    """[r2 戊] 工作樹模式讀 HEAD 內容先問大小(資源席 F1:改過的大 kt 原本整份讀進記憶體才被超大檔規則略過):
    工作樹上那支已經超過大小上限的,HEAD 那一版不讀;HEAD 那一版超過上限的只問大小、不讀內容。走既有的帶上限讀法。"""
    print("t_lwt_r2_blob_size_cap")
    import json as _j
    import shutil as _sh
    import time as _t
    m = _lng_module()
    big = "package app\n" + "// x\n" * 400
    root, git = _lwt_repo(files={"app/Old.kt": _LWT_OLD, "app/Big.kt": big, "app/Shrink.kt": big, "app/Grow.kt": "package app\n"},
                          cfg={"lint_new": {"max_file_bytes": 1000}})
    try:
        since = _t.time()
        _lwt_put(root, "app/Big.kt", big + "// y\n", since + 5)
        _lwt_put(root, "app/Shrink.kt", "package app\nfun s() = 1\n", since + 5)
        _lwt_put(root, "app/Old.kt", _LWT_OLD + "fun y() = 1\n", since + 5)
        _lwt_put(root, "app/Grow.kt", big, since + 5)          # HEAD 版很小、工作樹版超過上限:基準不用讀
        read = []
        orig = m._nodehome_cat_blobs
        m._nodehome_cat_blobs = lambda rr, specs, *a, **k: (read.extend(specs), orig(rr, specs, *a, **k))[1]
        try:
            pairs, base_bytes, skipped, err = m._lint_wt_pairs(root, since, m._lint_new_config(root))
        finally:
            m._nodehome_cat_blobs = orig
        check("★前置★ r2戊 照常配對、沒出錯", err is None and "app/Old.kt" in dict(pairs), f"{err} {pairs}")
        check("r2戊 走帶上限的批次讀法、只讀沒超過上限的那支", read == ["HEAD:app/Old.kt"], str(read))
        check("r2戊 工作樹已超過上限的那支不讀 HEAD 版", "app/Big.kt" not in base_bytes, str(list(base_bytes)))
        check("r2戊 HEAD 版超過上限的那支沒讀、列進沒檢查原因", "app/Shrink.kt" not in base_bytes
              and any(s.get("file") == "app/Shrink.kt" for s in skipped), _j.dumps(skipped, ensure_ascii=False)[:300])
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_lwt_r2_sarif_cap():
    """[r2 戊] 讀工具輸出的 SARIF 有大小上限(資源席 F2:原本整份讀進記憶體再解析,60 萬條約 2GB):超過上限當這條跑不出可解析結果,
    不讀內容;沒超過的照常解析(對照)。"""
    print("t_lwt_r2_sarif_cap")
    import json as _j
    import shutil as _sh
    m = _lng_module()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-r2sc-"))
    try:
        res = [{"ruleId": "r", "level": "warning", "message": {"text": "m"},
                "locations": [{"physicalLocation": {"artifactLocation": {"uri": "a.kt"}, "region": {"startLine": 1}}}]}] * 50
        (tmp / "out.json").write_text(_j.dumps({"version": "2.1.0", "runs": [{"results": res, "tool": {"driver": {"name": "fake"}}}]}), encoding="utf-8")
        argv = ["/bin/cat", str(tmp / "out.json")]
        claims, ok = m._lint_run_and_parse("x {LINT_FILES}", str(tmp), argv=argv)
        check("★前置★ r2戊 沒超過上限照常解析", ok and len(claims) == 50, f"{ok} {len(claims)}")
        cap = getattr(m, "_LINT_SARIF_MAX_BYTES", None)
        check("r2戊 有 SARIF 大小上限常數", isinstance(cap, int) and cap > 0, str(cap))
        m._LINT_SARIF_MAX_BYTES = 100
        import builtins as _b
        opened, real_open = [], _b.open

        def spy_open(f, *a, **k):
            if str(f).endswith(".sarif") and not (a and any(c in str(a[0]) for c in "wa")) and "w" not in str(k.get("mode", "")):
                opened.append(str(f))
            return real_open(f, *a, **k)
        _b.open = spy_open
        try:
            claims, ok = m._lint_run_and_parse("x {LINT_FILES}", str(tmp), argv=argv)
        finally:
            _b.open = real_open
        check("r2戊 超過上限 → 當跑不出可解析結果", not ok and claims == [], f"{ok} {len(claims)}")
        check("r2戊 超過上限 → 先看大小、根本不打開來讀", opened == [], str(opened))
    finally:
        _sh.rmtree(tmp, ignore_errors=True)


def t_lwt_r2_stale_sarif_sweep():
    """[r2 戊] 開跑前也清系統暫存區裡超過一天、自己的 lumos-lint-*.sarif(資源席 F3:被 SIGKILL、SIGHUP 時留下的沒人掃);
    新的、別的名字、符號連結都不動。"""
    print("t_lwt_r2_stale_sarif_sweep")
    import os as _os
    import shutil as _sh
    import tempfile as _tf
    import time as _t
    m = _lng_module()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-r2ss2-"))
    repo = Path(tempfile.mkdtemp(prefix="gctl-r2ssr-"))
    (repo / ".lumos").mkdir()
    old_td = _tf.tempdir
    try:
        old = _t.time() - 3 * 86400
        for n in ("lumos-lint-old.sarif", "lumos-lint-new.sarif", "other-old.sarif", "lumos-lint-target.sarif"):
            (tmp / n).write_text("{}", encoding="utf-8")
        _os.symlink(tmp / "lumos-lint-target.sarif", tmp / "lumos-lint-link.sarif")
        for n in ("lumos-lint-old.sarif", "other-old.sarif", "lumos-lint-target.sarif"):
            _os.utime(tmp / n, (old, old))
        _os.utime(tmp / "lumos-lint-link.sarif", (old, old), follow_symlinks=False)
        _tf.tempdir = str(tmp)
        m._lint_new_clean_stale(repo)
        left = sorted(p.name for p in tmp.iterdir())
        check("r2戊 超過一天的 lumos-lint-*.sarif 被清掉", "lumos-lint-old.sarif" not in left, str(left))
        check("r2戊 新的、別的名字、符號連結本身都還在", {"lumos-lint-new.sarif", "other-old.sarif", "lumos-lint-link.sarif"} <= set(left), str(left))
    finally:
        _tf.tempdir = old_td
        _sh.rmtree(tmp, ignore_errors=True)
        _sh.rmtree(repo, ignore_errors=True)


def t_hook_r2_cgs_no_unused_time():
    """[r2 戊] check-graph-sync.py 不再留沒用的 import time(通才席 F2:佔名額搬進共用模組後它就沒人用了)。"""
    print("t_hook_r2_cgs_no_unused_time")
    import ast as _ast
    src = (Path(GRAPHCTL).resolve().parent / "hooks" / "claude" / "check-graph-sync.py").read_text(encoding="utf-8")
    tree = _ast.parse(src)
    imported = {a.asname or a.name for n in tree.body if isinstance(n, _ast.Import) for a in n.names}
    used = {n.id for n in _ast.walk(tree) if isinstance(n, _ast.Name)}
    check("r2戊 check-graph-sync.py 沒有匯入了卻沒用到的 time", not ("time" in imported and "time" not in used),
          str(sorted(x for x in imported if x not in used)))


def t_hook_r2_mark_event_verbatim():
    """[r2 戊] 吞掉失敗時記事件的 _mark_event 在各支 hook 是逐字複本(說明文字除外;架構對齊席 F3:收工寫法檢查那份多了一層判斷、
    註解卻說同名函式,而守衛只盯派工鏡頭那支)。掃全部 hook,不寫死清單。"""
    print("t_hook_r2_mark_event_verbatim")
    import ast as _ast
    hooks = Path(GRAPHCTL).resolve().parent / "hooks" / "claude"
    bodies = {}
    dup = {}
    for f in sorted(hooks.glob("*.py")):
        src = f.read_text(encoding="utf-8")
        tree = _ast.parse(src)
        if any(isinstance(n, _ast.FunctionDef) and n.name == "_mark_event" for n in _ast.walk(tree)):
            dup[f.name] = _r3_one_def_problems(src, "_mark_event")      # 代碼審 r3 合約席 F1:恰好一個定義、沒有改綁
        for n in tree.body:
            if isinstance(n, _ast.FunctionDef) and n.name == "_mark_event":
                body = n.body[1:] if n.body and isinstance(n.body[0], _ast.Expr) and isinstance(getattr(n.body[0], "value", None), _ast.Constant) else n.body
                bodies[f.name] = _ast.dump(_ast.Module(body=body, type_ignores=[]))
    check("★前置★ r2戊 至少三支 hook 有 _mark_event", len(bodies) >= 3, str(list(bodies)))
    check("r2戊 各支的 _mark_event 本體逐字相同", len(set(bodies.values())) == 1, f"{len(set(bodies.values()))} 種:{list(bodies)}")
    check("r3丁 每支 hook 的 _mark_event 恰好一個定義、沒有被改綁", not any(dup.values()), str({k: v[:2] for k, v in dup.items() if v}))


def t_impact_r2_no_new_only_param():
    """[r2 戊] extract_delta_text 不再有 new_only 參數(通才席 F3:正式路徑沒人帶它,留著等於兩套取段入口);新內容一律走 extract_delta_texts。"""
    print("t_impact_r2_no_new_only_param")
    import inspect as _insp
    hm = _load_hook_mod("impact_r2_nonew", "impact-hook.py")
    check("r2戊 extract_delta_text 沒有 new_only 參數", "new_only" not in _insp.signature(hm.extract_delta_text).parameters, "")
