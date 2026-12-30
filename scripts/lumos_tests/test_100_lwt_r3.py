# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_100_lwt_r3:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──



# ── 回合結束寫法檢查代碼審 r3 的修補(Projects/Android寫法回合結束檢查與改檔前推列_計劃 審計修正紀錄)──────────────

def _r3_filter_cfg(root, marker, name, pattern):
    """在 root 的 .git/config 直接寫一個 clean 過濾器(名字照位元組寫,可以含非 UTF-8)、.gitattributes 指到它(不提交)。"""
    with open(Path(root) / ".git" / "config", "ab") as fh:
        fh.write(b'[filter "' + name + b'"]\n\tclean = touch ' + str(marker).encode() + b"; cat\n")
    with open(Path(root) / ".gitattributes", "ab") as fh:
        fh.write(pattern.encode() + b" filter=" + name + b"\n")


def t_lwt_r3_nofilter_attack():
    """[r3 甲] 被打開的目錄自帶內容過濾器(名字含非 UTF-8 位元組一支、一般名字一支)+ .gitattributes + 大小不變內容改過的檔:
    lint-new 工作樹模式與收工點名鉤子(check-graph-sync.py)都不得執行它(資安席 F1:列名字的 --get-regexp 列不到非 UTF-8 名字;
    資安席 F2:鉤子自己的 git status)。前置:同一個現場直接跑 git status 會造出記號檔。另有 LFS 形狀(clean 真的改內容)只是多查、不崩。"""
    print("t_lwt_r3_nofilter_attack")
    import shutil as _sh
    import time as _t
    helper = Path(tempfile.mkdtemp(prefix="gctl-r3nf-"))
    _lwt_fake_sg(helper)
    roots = []
    try:
        for label, name in (("名字含非 UTF-8 位元組", b"ev\xffil"), ("一般名字", b"evil")):
            root, git = _lwt_repo()
            roots.append(root)
            marker = helper / f"PWNED-{len(roots)}"
            _r3_filter_cfg(root, marker, name, "*.kt")
            since = _t.time()
            old = (root / "app" / "Old.kt").read_text(encoding="utf-8")
            _lwt_put(root, "app/Old.kt", old.replace("old", "olx"), since + 5)      # 大小不變的改動
            check(f"★前置★ r3甲 {label}:同一個現場直接跑 git status 會執行它", _r2_live(root, marker), label)
            r = _lwt_run(root, helper, "--worktree", "--since", str(since), "--json")
            check(f"r3甲 {label}:lint-new 工作樹模式不執行它", not marker.exists(), (r.stdout + r.stderr)[-300:])
            check(f"r3甲 {label}:照樣檢查、找得到那支改過的檔(clean,不是 no-files)", r.returncode == 0 and _lwt_json(r).get("status") == "clean",
                  f"rc={r.returncode} {(r.stdout + r.stderr)[-300:]}")
            marker.unlink(missing_ok=True)
            # 收工點名鉤子:同一手法打它自己的查改動
            groot = _mk_repo_with_graph()
            roots.append(groot)
            gmark = helper / f"PWNED-g{len(roots)}"
            _r3_filter_cfg(groot, gmark, name, "*.py")
            _t.sleep(1.1)
            (groot / "scripts" / "keep.py").write_text("x = 9\n", encoding="utf-8")      # 大小不變
            check(f"★前置★ r3甲 鉤子現場 {label}:直接跑 git status 會執行它", _r2_live(groot, gmark), label)
            _rc, out = _run_stop(groot, _turn(("Bash", {"command": "sed -i '' 's/1/9/' scripts/keep.py"})), session_id=f"r3nf{len(roots)}")
            check(f"r3甲 {label}:收工點名鉤子不執行它", not gmark.exists(), out[-300:])
            check(f"r3甲 {label}:收工點名照樣點到那支改過的檔", "keep.py" in out, out[-300:])
            gmark.unlink(missing_ok=True)
        # LFS 形狀:clean 真的改內容(提交進去的是轉過的),工作樹沒動 → 只是多報這一支,不崩、照常跑完
        root, git = _lwt_repo()
        roots.append(root)
        git("config", "filter.up.clean", "tr a-z A-Z")
        git("config", "filter.up.smudge", "cat")
        (root / ".gitattributes").write_text("app/Up.kt filter=up\n", encoding="utf-8")
        (root / "app" / "Up.kt").write_text("package app\n\nfun up() = 1\n", encoding="utf-8")
        git("add", "-A")
        git("commit", "-qm", "up", "--no-verify")
        since = _t.time()
        _lwt_put(root, "app/Up.kt", "package app\n\nfun up() = 1\n", since + 5)     # 內容沒變、只動了時間:git status 會經 clean 算出沒改
        m = _lng_module()
        ents = m._lint_wt_changed(root)
        check("r3甲 LFS 形狀:工作樹原樣跟索引裡轉過的不同 → 多報這一支(多查不漏查)",
              ents is not None and any(p == "app/Up.kt" and y == "M" for _x, y, p, _o in ents), str(ents))
        r = _lwt_run(root, helper, "--worktree", "--since", str(since), "--json")
        check("r3甲 LFS 形狀:lint-new 照常跑完(rc0、沒有例外)", r.returncode == 0 and "Traceback" not in r.stderr,
              f"rc={r.returncode} {(r.stdout + r.stderr)[-300:]}")
    finally:
        _sh.rmtree(helper, ignore_errors=True)
        for rr in roots:
            _sh.rmtree(rr, ignore_errors=True)



def _r3_one_def_problems(src, name):
    """一支檔裡名叫 name 的東西只准有一個定義 → 問題清單(空=沒問題;代碼審 r3 合約席 F1:同名函式定義兩次時 Python 用後面那個,
    逐字比對只取第一個就漏了)。擋:函式或類別定義(任何深度)不是恰好一個;任何地方把這個名字重新綁定(指定、del、for/with/海象目標、
    參數名、import 別名);拿字串 name 指名(setattr、globals()[...] 改綁)。"""
    import ast as _ast
    tree = _ast.parse(src)
    defs = [n for n in _ast.walk(tree) if isinstance(n, (_ast.FunctionDef, _ast.AsyncFunctionDef, _ast.ClassDef)) and n.name == name]
    bad = [] if len(defs) == 1 else [f"{name} 定義了 {len(defs)} 個"]
    for n in _ast.walk(tree):
        ln = getattr(n, "lineno", "?")
        if isinstance(n, _ast.Name) and n.id == name and isinstance(n.ctx, (_ast.Store, _ast.Del)):
            bad.append(f"第 {ln} 行重新指定 {name}")
        elif isinstance(n, _ast.alias) and (n.asname or n.name.split(".")[-1]) == name:
            bad.append(f"第 {ln} 行用匯入綁定 {name}")
        elif isinstance(n, _ast.arg) and n.arg == name:
            bad.append(f"第 {ln} 行參數名蓋掉 {name}")
        elif isinstance(n, _ast.Constant) and n.value == name:
            bad.append(f"第 {ln} 行拿字串 {name!r} 指名")
    return bad


def t_r3_one_def_probe():
    """[r3 丁] _r3_one_def_problems 自己的對照:恰好一個定義 → 乾淨;多一個定義、模組層重新指定、import 別名、setattr 字串 → 各自違規。"""
    print("t_r3_one_def_probe")
    one = "def f():\n    return 1\n\n\ndef main():\n    return f()\n"
    check("r3丁 恰好一個定義 → 乾淨", _r3_one_def_problems(one, "f") == [], str(_r3_one_def_problems(one, "f")))
    for label, extra in (("第二個定義", "def f():\n    return 2\n"), ("模組層重新指定", "f = lambda: 2\n"),
                         ("import 別名", "from shutil import which as f\n"), ("setattr 字串", "import sys\nsetattr(sys.modules[__name__], 'f', print)\n"),
                         ("巢狀第二個定義", "def g():\n    def f():\n        return 3\n    return f\n")):
        check(f"r3丁 {label} → 違規", bool(_r3_one_def_problems(one + extra, "f")), label)


def t_lwt_r3_nofilter_verbatim():
    """[r3 甲] 不跑 git status 的找改動函式 _wt_changed_nofilter:主程式、收工點名鉤子 check-graph-sync.py 與找變動的 _changedfiles.py 各一份,整段(含說明)一字不差、
    每支檔恰好一個定義;鉤子的 _git_status_entries 真的呼叫它、鉤子沒有任何 _git(…, "status"…) 呼叫;主程式工作樹模式的函式
    (_lint_wt_*、_lint_new_wt_*)沒有拿 status 或 diff 當 git 子命令。照 Systems/hook信任邊界:安全邏輯走逐字複本加守衛。"""
    print("t_lwt_r3_nofilter_verbatim")
    import ast as _ast
    base = Path(GRAPHCTL).resolve().parent
    files = {"lumos": base / "lumos", "check-graph-sync.py": base / "hooks" / "claude" / "check-graph-sync.py", "_changedfiles.py": base / "hooks" / "claude" / "_changedfiles.py"}
    segs = {}
    for k, f in files.items():
        src = f.read_text(encoding="utf-8")
        probs = _r3_one_def_problems(src, "_wt_changed_nofilter")
        check(f"r3甲 {k} 恰好一個 _wt_changed_nofilter、沒有改綁", not probs, str(probs[:3]))
        tree = _ast.parse(src)
        for n in tree.body:
            if isinstance(n, _ast.FunctionDef) and n.name == "_wt_changed_nofilter":
                segs[k] = _ast.get_source_segment(src, n)
        if k == "check-graph-sync.py":
            fn = next((n for n in tree.body if isinstance(n, _ast.FunctionDef) and n.name == "_git_status_entries"), None)
            calls = [c for c in _ast.walk(fn) if isinstance(c, _ast.Call) and isinstance(c.func, _ast.Name)] if fn else []
            check("r3甲 鉤子的 _git_status_entries 呼叫 _wt_changed_nofilter", any(c.func.id == "_wt_changed_nofilter" for c in calls), "")
            st = [c.lineno for c in _ast.walk(tree) if isinstance(c, _ast.Call) and isinstance(c.func, _ast.Name) and c.func.id == "_git"
                  and any(isinstance(a, _ast.Constant) and a.value == "status" for a in c.args)]
            check("r3甲 鉤子沒有 _git(…, \"status\"…) 呼叫", not st, f"第 {st} 行")
        elif k == "lumos":
            wt = [n for n in tree.body if isinstance(n, _ast.FunctionDef)
                  and (n.name.startswith(("_lint_wt_", "_lint_new_wt_")) or n.name == "_wt_changed_nofilter")]
            check("★前置★ r3甲 主程式工作樹模式的函式掃得到", len(wt) >= 8, str(len(wt)))
            gitfn = ("_lint_wt_git", "_lens_git", "run", "ok", "in_top")
            hit = [f"{n.name}:{c.lineno}" for n in wt for c in _ast.walk(n) if isinstance(c, _ast.Call)
                   and isinstance(c.func, _ast.Name) and c.func.id in gitfn
                   and any(isinstance(a, _ast.Constant) and a.value in ("status", "diff") for a in c.args)]
            check("r3甲 主程式工作樹模式沒有拿 status 或 diff 當 git 子命令", not hit, str(hit))
    check("r3甲 三份 _wt_changed_nofilter 一字不差", len(segs) == 3 and len(set(segs.values())) == 1, str(list(segs)))



def t_lwt_r3_git_error_not_deliberate():
    """[r3 乙] git 出錯不能當刻意不查(正確性席 F1):HEAD 檔被寫成垃圾(rev-parse --verify -q 回 128)→ failed、原因照實講 git 出錯;
    真的沒有提交(回 1)→ deliberate;查宣告檔在不在 HEAD 時 git 出錯 → failed(原本 cat-file -e 失敗一律當「不在 HEAD」)。"""
    print("t_lwt_r3_git_error_not_deliberate")
    import shutil as _sh
    import subprocess as _sp
    m = _lng_module()
    roots = []
    try:
        root, git = _lwt_repo()
        roots.append(root)
        (root / ".git" / "HEAD").write_text("garbage\n", encoding="utf-8")
        rv = _sp.run(["git", "-C", str(root), "rev-parse", "--verify", "-q", "HEAD"], capture_output=True)
        check("★前置★ r3乙 HEAD 壞掉時 rev-parse --verify -q 回 128", rv.returncode == 128, str(rv.returncode))
        got = m._lint_wt_unready(root)
        check("r3乙 git 出錯(128)→ failed、原因不是「沒有任何提交」", got is not None and got[0] == "failed" and "沒有任何提交" not in got[1], str(got))
        empty = Path(tempfile.mkdtemp(prefix="gctl-r3ge-"))
        roots.append(empty)
        _sp.run(["git", "init", "-q", str(empty)], capture_output=True)
        got = m._lint_wt_unready(empty)
        check("r3乙 真的沒有提交(回 1)→ deliberate", got is not None and got[0] == "deliberate" and "沒有任何提交" in got[1], str(got))
        root2, _g2 = _lwt_repo()
        roots.append(root2)
        orig = m._lint_wt_git

        def ls_tree_breaks(r, *a, **k):
            if a[:1] in (("ls-tree",), ("cat-file",)) and ".lumos/lint.json" in " ".join(a):
                return _sp.CompletedProcess(list(a), 128, b"", b"fatal: x")
            return orig(r, *a, **k)
        m._lint_wt_git = ls_tree_breaks
        try:
            got = m._lint_wt_unready(root2)
        finally:
            m._lint_wt_git = orig
        check("r3乙 查宣告檔在不在 HEAD 時 git 出錯 → failed", got is not None and got[0] == "failed", str(got))
        check("★前置★ r3乙 正常的 repo → None(會檢查)", m._lint_wt_unready(root2) is None, "")
    finally:
        for rr in roots:
            _sh.rmtree(rr, ignore_errors=True)



def t_lwt_r3_sarif_cap_worktree_only():
    """[r3 丙] SARIF 大小上限只管工作樹模式(正確性席 F2:推送前閘遇到大 SARIF 被當成環境不可用、自動放行):
    上限換成 100 位元組的替身,推送前閘那種 shell 命令寫出的大 SARIF 照常解析;工作樹模式(參數清單)超過上限照舊當跑不出結果。"""
    print("t_lwt_r3_sarif_cap_worktree_only")
    import json as _j
    import shlex as _shl
    import shutil as _sh
    m = _lng_module()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-r3sc-"))
    saved = m._LINT_SARIF_MAX_BYTES
    try:
        res = [{"ruleId": "r", "level": "warning", "message": {"text": "m"},
                "locations": [{"physicalLocation": {"artifactLocation": {"uri": "a.kt"}, "region": {"startLine": 1}}}]}] * 50
        (tmp / "out.json").write_text(_j.dumps({"version": "2.1.0", "runs": [{"results": res, "tool": {"driver": {"name": "fake"}}}]}), encoding="utf-8")
        m._LINT_SARIF_MAX_BYTES = 100
        check("★前置★ r3丙 SARIF 比上限替身大", (tmp / "out.json").stat().st_size > 100, "")
        claims, ok = m._lint_run_and_parse(f"cat {_shl.quote(str(tmp / 'out.json'))} > {{LINT_SARIF_OUT}}", str(tmp))
        check("r3丙 推送前閘(shell 命令)超過上限也照常解析", ok and len(claims) == 50, f"{ok} {len(claims)}")
        claims, ok = m._lint_run_and_parse("x {LINT_FILES}", str(tmp), argv=["/bin/cat", str(tmp / "out.json")])
        check("r3丙 工作樹模式超過上限 → 當跑不出結果", not ok and claims == [], f"{ok} {len(claims)}")
    finally:
        m._LINT_SARIF_MAX_BYTES = saved
        _sh.rmtree(tmp, ignore_errors=True)



def t_lwt_r3_unchecked_kind_one_place():
    """[r3 戊] 沒檢查到的種類只在 JSON 層補預設(通才席 F2、架構對齊席 F1):判定層不再把沒寫明的 not-checked 補成 deliberate——
    report_only(宣告沒帶檔案佔位)與 sep_emptied(檔路徑全被拿掉)兩處各自明寫 deliberate(合約席 F3:原本沒有案例);
    判定層日後新增一條沒標種類的 not-checked 路徑 → JSON 落 failed;鉤子遇到不是字串的值(清單、物件)記 error、不丟例外(通才席 F1)。"""
    print("t_lwt_r3_unchecked_kind_one_place")
    import shutil as _sh
    import time as _t
    m = _lng_module()
    cfg = {"mode": "block"}
    for label, extra in (("宣告沒帶檔案佔位(report_only)", {"report_only": ["x"]}), ("檔路徑全被拿掉(sep_emptied)", {"sep_emptied": ["x"]})):
        out = dict(m._lint_new_out("工作樹"), **extra)
        m._lint_new_classify(out, cfg)
        check(f"r3戊 {label} → not-checked、明寫 deliberate", out["status"] == "not-checked" and out.get("unchecked_kind") == "deliberate", str(out.get("unchecked_kind")))
    check("r3戊 timeout 用常數", getattr(m, "_LINT_WT_TIMEOUT", None) == "timeout", "")
    helper = Path(tempfile.mkdtemp(prefix="gctl-r3uk-"))
    _lwt_fake_sg(helper)
    root, _git = _lwt_repo()
    import os as _os
    old_path = _os.environ.get("PATH", "")
    _os.environ["PATH"] = str(helper / "bin") + _os.pathsep + old_path
    try:
        since = _t.time()
        _lwt_put(root, "app/New.kt", "fun n() = 1\n", since + 5)

        def new_unlabelled(out, cfg):
            out["status"], out["reason"] = "not-checked", "判定層新加的一條路,忘了寫種類"
        rc, j = _r2_wt_json(m, root, since, {"_lint_new_classify": new_unlabelled})
        check("r3戊 判定層新增沒標種類的 not-checked → JSON 落 failed", rc == 3 and j.get("unchecked_kind") == "failed", f"rc={rc} {j}")
    finally:
        _os.environ["PATH"] = old_path
        _sh.rmtree(helper, ignore_errors=True)
        _sh.rmtree(root, ignore_errors=True)
    hm = _load_hook_mod("slh_r3_kind", "stop-lint-hook.py")
    for label, v in (("清單", ["x"]), ("物件", {"a": 1}), ("數字", 3), ("None", None)):
        err, got = None, None
        try:
            got = hm._unchecked_kind({"unchecked_kind": v})
        except Exception as e:      # noqa: BLE001
            err = e
        check(f"r3戊 鉤子遇到 unchecked_kind 是{label} → error、不丟例外", err is None and got == "error", f"{got!r} {err!r}")



def t_hook_r3_stdin_shapes():
    """[r3 己] 三支鉤子讀 stdin 遇到壞形狀一律 rc0 靜默放行(邊界席 F1):30 萬層 [(RecursionError)、非 UTF-8(UnicodeDecodeError)、
    null、[1]、"x"、5(不是物件)、6000 位數整數(ValueError)。各支自己接,不新增共用模組。"""
    print("t_hook_r3_stdin_shapes")
    import os as _os
    import shutil as _sh
    import subprocess as _sp
    hooks = Path(GRAPHCTL).resolve().parent / "hooks" / "claude"
    home = Path(tempfile.mkdtemp(prefix="gctl-r3si-"))
    cwd = Path(tempfile.mkdtemp(prefix="gctl-r3sc-"))
    try:
        env = dict(_os.environ, HOME=str(home), CLAUDE_PROJECT_DIR=str(cwd))
        env0 = {k: v for k, v in env.items() if k != "CLAUDE_PROJECT_DIR"}   # 沒有專案目錄變數時鉤子會先讀 payload 的 cwd
        inputs = {"深層巢狀": b"[" * 300000, "非 UTF-8": b"\xff\xfe{", "null": b"null", "清單": b"[1]", "字串": b'"x"', "數字": b"5",
                  "超長整數": b'{"session_id":' + b"1" * 6000 + b"}"}
        for name in ("stop-lint-hook.py", "check-graph-sync.py", "impact-hook.py"):
            for label, data in inputs.items():
                for tag, e in (("", env), ("(沒有專案目錄變數)", env0)):
                    r = _sp.run([sys.executable, str(hooks / name)], input=data, capture_output=True, cwd=str(cwd), env=e, timeout=60)
                    err = r.stderr.decode("utf-8", "replace")
                    check(f"r3己 {name} 收到{label}{tag} → rc0、不丟例外、不輸出", r.returncode == 0 and "Traceback" not in err and not r.stdout.strip(),
                          f"rc={r.returncode} {err[-200:]}")
    finally:
        _sh.rmtree(home, ignore_errors=True)
        _sh.rmtree(cwd, ignore_errors=True)


def t_lwt_r3_tool_path_resolve():
    """[r3 己] 工作樹模式的檢查工具先解成絕對路徑才跑(資安席 F3):PATH 有空項或 . 而且會從那裡解出來、解出來落在 repo 根底下、
    PATH 上找不到 → 一律不跑、當這條跑不出結果;PATH 前面是正常目錄時照跑(空項在後面不影響)。"""
    print("t_lwt_r3_tool_path_resolve")
    import os as _os
    import shutil as _sh
    m = _lng_module()
    helper = Path(tempfile.mkdtemp(prefix="gctl-r3tp-"))
    repo = Path(tempfile.mkdtemp(prefix="gctl-r3tr-"))
    old_path = _os.environ.get("PATH", "")
    try:
        marker = helper / "PWNED"
        _r2_exe(repo / "ast-grep", f"/usr/bin/touch '{marker}'\necho '{{}}'\n")
        (repo / "bin").mkdir()
        _r2_exe(repo / "bin" / "ast-grep", f"/usr/bin/touch '{marker}'\necho '{{}}'\n")
        good = helper / "good"
        good.mkdir()
        sib = repo.parent / (repo.name + "-sib")          # PATH 寫相對路徑 ../<這個>:解出來在 repo 外,但仍是照子程序工作目錄解的
        sib.mkdir()
        _r2_exe(sib / "ast-grep", f"/usr/bin/touch '{marker}'\necho '{{}}'\n")
        _r2_exe(good / "ast-grep", 'printf \'{"version":"2.1.0","runs":[{"tool":{"driver":{"name":"x"}},"results":[]}]}\'\n')
        for label, path, want_ok in (("PATH 開頭空項", ":" + str(good), False), ("PATH 開頭 .", ".:" + str(good), False),
                                     ("PATH 中間空項(在找到之前)", "/nonexistent::" + str(good), False),
                                     ("解出來落在 repo 根底下", str(repo / "bin") + ":" + str(good), False),
                                     ("PATH 上找不到", "/nonexistent", False),
                                     ("PATH 有相對路徑(解到 repo 外)", "../" + sib.name + ":" + str(good), False),
                                     ("正常目錄在前、空項在後", str(good) + ":", True)):
            _os.environ["PATH"] = path
            claims, ok = m._lint_run_and_parse("x {LINT_FILES}", str(repo), argv=["ast-grep", "scan"])
            check(f"r3己 {label} → {'照跑' if want_ok else '不跑、當跑不出結果'}", ok == want_ok and not marker.exists(), f"ok={ok} marker={marker.exists()}")
            marker.unlink(missing_ok=True)
    finally:
        _os.environ["PATH"] = old_path
        _sh.rmtree(helper, ignore_errors=True)
        _sh.rmtree(repo, ignore_errors=True)
        _sh.rmtree(repo.parent / (repo.name + "-sib"), ignore_errors=True)


def t_lwt_r3_tool_fsize_limit():
    """[r3 己] 工作樹模式的檢查工具寫輸出有檔案大小上限(資源席 F1:失控時一秒寫 1GB 以上):上限換成小替身,一直吐資料的工具
    寫到上限就停、這條當跑不出結果;推送前閘(shell 命令)不套這個上限。只在有 resource 模組的平台。"""
    print("t_lwt_r3_tool_fsize_limit")
    import shutil as _sh
    import time as _t
    try:
        import resource as _rs  # noqa: F401
    except ImportError:
        raise _SrcOnly("沒有 resource 模組的平台,這段沒驗到")
    m = _lng_module()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-r3fs-"))
    saved = (m._LINT_SARIF_MAX_BYTES, m._LINT_WT_FSIZE_SLACK)
    try:
        log = tmp / "wrote.log"
        tool = tmp / "spew"
        tool.write_text(f"#!{sys.executable}\nimport sys\nn = 0\nwhile n < 50_000_000:\n    sys.stdout.buffer.write(b'x' * 1000)\n"
                        f"    sys.stdout.flush()\n    n += 1000\n    open({str(log)!r}, 'w').write(str(n))\n", encoding="utf-8")
        tool.chmod(0o755)
        m._LINT_SARIF_MAX_BYTES, m._LINT_WT_FSIZE_SLACK = 1000, 1000
        t0 = _t.monotonic()
        claims, ok = m._lint_run_and_parse("x {LINT_FILES}", str(tmp / "r"), argv=[str(tool)], timeout=60) if (tmp / "r").mkdir() is None else (None, None)
        took = _t.monotonic() - t0
        wrote = int(log.read_text() or 0) if log.exists() else 0
        # wall-ok 逾時 正常2 壞了60:工具沒停會等到這次給的 60 秒上限;寫了多少位元組才是主判準
        check("r3己 工作樹模式:工具寫到上限就停、這條當跑不出結果", not ok and wrote <= 3000 and took < 30, f"ok={ok} wrote={wrote} took={took:.1f}")
    finally:
        m._LINT_SARIF_MAX_BYTES, m._LINT_WT_FSIZE_SLACK = saved
        _sh.rmtree(tmp, ignore_errors=True)


def t_lwt_r3_small_fixes():
    """[r3 己] 合約席 F2:起點時刻是 1e999(inf)當沒有起點;架構對齊席 F2:pre 參數一律往下傳(不分空的就不傳兩種呼叫形狀);
    架構對齊席 F4:「超過行數或位元組上限」只有一支判斷 _lint_over_limit,兩處都呼叫它。"""
    print("t_lwt_r3_small_fixes")
    import ast as _ast
    import json as _j
    hm = _load_hook_mod("slh_r3_inf", "stop-lint-hook.py")
    check("r3己 起點 t 是 1e999 → None", hm._turn_start({"t": 1e999}) is None and hm._turn_start(_j.loads('{"t": 1e999}')) is None,
          repr(hm._turn_start({"t": 1e999})))
    m = _lng_module()
    seen = []
    o_sizes, o_blobs = m._nodehome_cat_sizes, m._nodehome_cat_blobs
    m._nodehome_cat_sizes = lambda root, specs, timeout=60, pre=None, env=None: seen.append(("sizes", pre)) or [1] * len(specs)
    m._nodehome_cat_blobs = lambda root, specs, timeout=60, pre=None, env=None: seen.append(("blobs", pre)) or [b"x"] * len(specs)
    try:
        m._nodehome_cat_blobs_capped(".", ["HEAD:a"], 10)
    finally:
        m._nodehome_cat_sizes, m._nodehome_cat_blobs = o_sizes, o_blobs
    check("r3己 pre 沒給時也往下傳(空的)", seen == [("sizes", ()), ("blobs", ())], str(seen))
    over = getattr(m, "_lint_over_limit", None)
    cfg = {"max_file_lines": 3, "max_file_bytes": 10}
    check("r3己 門檻判斷 _lint_over_limit:行數超、位元組超、剛好不超",
          callable(over) and over(5, 4, cfg) and over(11, 1, cfg) and not over(10, 3, cfg), "")
    tree = _ast.parse((Path(GRAPHCTL).resolve()).read_text(encoding="utf-8"))
    for fn in ("_lint_new_oversize", "_lint_wt_head_oversize"):
        node = next((n for n in tree.body if isinstance(n, _ast.FunctionDef) and n.name == fn), None)
        calls = {c.func.id for c in _ast.walk(node) if isinstance(c, _ast.Call) and isinstance(c.func, _ast.Name)} if node else set()
        cmp_ = [c.lineno for c in _ast.walk(node) if isinstance(c, _ast.Compare) and any(isinstance(x, _ast.Subscript) and isinstance(x.slice, _ast.Constant)
                and x.slice.value in ("max_file_lines", "max_file_bytes") for x in [c.left, *c.comparators])] if node else []
        check(f"r3己 {fn} 呼叫 _lint_over_limit、自己不再比門檻", "_lint_over_limit" in calls and not cmp_, f"{sorted(calls)[:8]} {cmp_}")



def t_lwt_r3_racy_stat():
    """[r3 甲] 不跑 status 的找改動,省雜湊只在「索引記的時間大小跟工作樹一樣、而且檔案比索引檔早寫」時(同 git 的 racy 判法):
    檔案時間不早於索引檔的(racy)就算時間大小都沒變也要算雜湊——內容改過、大小不變、時間被設回原值時照樣抓得到;
    時間比索引早而且沒動的不算雜湊(對照:主程式與鉤子兩份都驗)。"""
    print("t_lwt_r3_racy_stat")
    import os as _os
    import shutil as _sh
    import subprocess as _sp
    import time as _t
    m = _lng_module()
    hm = _load_hook_mod("cgs_r3_racy", "check-graph-sync.py")
    root, git = _lwt_repo()
    try:
        f = root / "app" / "R.kt"
        f.write_text("package app\nfun r() = 1\n", encoding="utf-8")
        future = _t.time() + 3600
        _os.utime(f, (future, future))
        git("add", "app/R.kt")                     # 索引記下的時間在索引檔之後 → racy
        st = f.stat()
        f.write_text("package app\nfun r() = 2\n", encoding="utf-8")   # 大小不變
        _os.utime(f, ns=(st.st_atime_ns, st.st_mtime_ns))
        check("★前置★ r3甲 時間與大小都跟改之前一樣", f.stat().st_mtime_ns == st.st_mtime_ns and f.stat().st_size == st.st_size, "")
        e = {p: (x, y) for x, y, p, _o in (m._lint_wt_changed(root) or [])}
        check("r3甲 racy 的檔時間大小沒變也算雜湊、抓得到改動", e.get("app/R.kt") == ("A", "M"), str(e))
        ents = hm._git_status_entries(root) or []
        check("r3甲 鉤子那份同樣抓得到", ("AM", "app/R.kt") in ents, str(ents))
        calls = []
        orig = m._lint_wt_git
        m._lint_wt_git = lambda r, *a, **k: calls.append(a) or orig(r, *a, **k)
        try:
            m._lint_wt_changed(root, ("app/Clean.kt",))
        finally:
            m._lint_wt_git = orig
        check("r3甲 時間比索引早、沒動的檔不算雜湊", not any(a[:1] == ("hash-object",) for a in calls), str([a[:2] for a in calls]))
    finally:
        _sh.rmtree(root, ignore_errors=True)



def _r3_impact_repo():
    """impact 用的臨時 repo:圖譜裡一篇 content: 事故(DANGER)、一篇 glob: 事故(scripts/*.py)、一篇管 scripts/keep.py 的家,都提交。"""
    import subprocess as _sp
    root = _mk_repo_with_graph()
    kg = root / "docs" / "t-knowledge"
    (kg / "Issues").mkdir()
    (kg / "Issues" / "內容事故.md").write_text("---\ntype: issue\nstatus: open\npitfall_when:\n  - \"content:DANGER\"\n---\n# 內容事故\n坑。\n", encoding="utf-8")
    (kg / "Issues" / "路徑事故.md").write_text("---\ntype: issue\nstatus: open\npitfall_when:\n  - \"glob:scripts/*.py\"\n---\n# 路徑事故\n坑。\n", encoding="utf-8")
    (kg / "Systems" / "keep家.md").write_text("---\ntype: system\nstatus: doing\ncreated: 2026-11-07\nabout_code:\n  - scripts/keep.py\n---\n# keep 家\n管 keep。\n", encoding="utf-8")
    for a in (["add", "-A"], ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "kg", "--no-verify"]):
        _sp.run(["git", "-C", str(root), *a], capture_output=True)
    return root


def _r3_impact_run(root, *extra, env=None):
    import json as _j
    import subprocess as _sp
    r = _sp.run([sys.executable, GRAPHCTL, "impact", "--diff", "HEAD", "--sync-check", "--json", "--repo", str(root), *extra],
                capture_output=True, text=True, env=env, timeout=120)
    try:
        d = _j.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        d = {}
    return r, d


def t_impact_r3_wt_nofilter_same_pins():
    """[r3 甲] impact --worktree-nofilter(鉤子專用):候選清單與模式走 _wt_changed_nofilter、改動內容用 difflib 算,不跑 git diff。
    對照:同一組改動,舊路徑與新選項算出的 pinned 未同步清單一樣,content: 與 glob: 兩筆事故兩條路都命中;家也在。"""
    print("t_impact_r3_wt_nofilter_same_pins")
    import shutil as _sh
    root = _r3_impact_repo()
    try:
        (root / "scripts" / "keep.py").write_text("x = 1\nDANGER = 2\n", encoding="utf-8")
        (root / "docs" / "t-knowledge" / "Systems" / "s.md").write_text(
            "---\ntype: system\nstatus: doing\ncreated: 2026-09-18\n---\n# s\n\n改過\n", encoding="utf-8")
        pins = []
        for extra in ((), ("--worktree-nofilter",)):
            r, d = _r3_impact_run(root, *extra)
            miss = sorted(m["node"] for m in (d.get("sync") or {}).get("missing", []) if m.get("pinned"))
            pins.append(miss)
            check(f"r3甲 impact {' '.join(extra) or '(舊路徑)'} rc0", r.returncode == 0, r.stderr[-300:])
        want = {"Issues/內容事故.md", "Issues/路徑事故.md"}
        check("r3甲 兩條路的 pinned 未同步清單一樣", pins[0] == pins[1], str(pins))
        check("r3甲 content: 與 glob: 事故兩條路都命中", all(want <= {p if p.endswith(".md") else p + ".md" for p in x} for x in pins), str(pins))
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_impact_r3_wt_nofilter_fallback():
    """[r3 甲] --worktree-nofilter 讀內容有上限:超過 _CODELOOP_BOOKKEEPING_HEAD_CAP 的那支查詢文字退回只用路徑,列在 query_path_only;
    一般大小的不列(對照)。"""
    print("t_impact_r3_wt_nofilter_fallback")
    import shutil as _sh
    root = _r3_impact_repo()
    try:
        m = _lng_module()
        (root / "scripts" / "big.py").write_text("y = 1\n" * (m._CODELOOP_BOOKKEEPING_HEAD_CAP // 6 + 10), encoding="utf-8")
        import subprocess as _sp
        g = lambda *a: _sp.run(["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t", *a], capture_output=True)
        (root / "scripts" / "old_big.py").write_text("z = 1\n" * (m._CODELOOP_BOOKKEEPING_HEAD_CAP // 6 + 10), encoding="utf-8")
        (root / "scripts" / "grow.py").write_text("w = 1\n", encoding="utf-8")
        g("add", "-A")
        g("commit", "-qm", "big", "--no-verify")
        (root / "scripts" / "old_big.py").write_text("z = 2\n", encoding="utf-8")       # 上一個提交那一版超過上限、工作樹這一版小
        (root / "scripts" / "keep.py").write_text("x = 2\n", encoding="utf-8")
        (root / "scripts" / "grow.py").write_text("w = 2\n" * (m._CODELOOP_BOOKKEEPING_HEAD_CAP // 6 + 10), encoding="utf-8")   # 上一版小、工作樹這一版超過上限
        (root / "scripts" / "big.py").write_text("y = 2\n" * (m._CODELOOP_BOOKKEEPING_HEAD_CAP // 6 + 10), encoding="utf-8")
        (root / "scripts" / "untracked.py").write_text("u = 1\n", encoding="utf-8")
        g("mv", "scripts/tool", "scripts/tool2")
        r, d = _r3_impact_run(root, "--worktree-nofilter")
        check("r3甲 兩版任一版超過上限的退回只用路徑、列在 query_path_only;一般的不列", r.returncode == 0
              and sorted(d.get("query_path_only") or []) == ["scripts/big.py", "scripts/grow.py", "scripts/old_big.py"],
              f"rc={r.returncode} {d.get('query_path_only')} {r.stderr[-200:]}")
        got0 = m._impact_wt_nofilter(root)
        cands = set(got0[0]) if got0 else set()
        check("r3甲 候選同 git diff --name-only --no-renames HEAD:改名兩端都列、未追蹤不列",
              {"scripts/tool", "scripts/tool2", "scripts/keep.py"} <= cands and "scripts/untracked.py" not in cands, str(sorted(cands)))
        got = m._impact_wt_nofilter(root)
        check("r3甲 一般大小的檔查詢文字是自己算出的 +/- 行(r5 起 + 在前)", got is not None and got[2].get("scripts/keep.py") == "x = 2 x = 1"
              and got[2].get("scripts/big.py") == "scripts/big.py" and got[2].get("scripts/old_big.py") == "scripts/old_big.py", str(got and {k: v[:40] for k, v in got[2].items()}))
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_impact_r3_wt_nofilter_misuse():
    """[r3 甲] --worktree-nofilter 只准搭 --diff HEAD --sync-check(可加 --json、--repo);其他組合 rc2。"""
    print("t_impact_r3_wt_nofilter_misuse")
    import shutil as _sh
    import subprocess as _sp
    root = _r3_impact_repo()
    try:
        base = [sys.executable, GRAPHCTL, "impact", "--repo", str(root), "--worktree-nofilter"]
        for label, args in (("沒有 --diff", ["--sync-check"]), ("--diff 不是 HEAD", ["--diff", "HEAD~1..HEAD", "--sync-check"]),
                            ("沒有 --sync-check", ["--diff", "HEAD"]), ("搭 --sync-only", ["--diff", "HEAD", "--sync-check", "--sync-only"]),
                            ("搭 --file", ["--diff", "HEAD", "--sync-check", "--file", "scripts/keep.py"]), ("搭 --node", ["--diff", "HEAD", "--sync-check", "--node", "Systems/s"]), ("搭 --depth", ["--diff", "HEAD", "--sync-check", "--depth", "1"]),
                            ("搭 --top", ["--diff", "HEAD", "--sync-check", "--top", "3"]), ("搭 --ranked", ["--diff", "HEAD", "--sync-check", "--ranked"])):
            r = _sp.run(base + args, capture_output=True, text=True, timeout=60)
            check(f"r3甲 --worktree-nofilter {label} → rc2", r.returncode == 2 and ("--worktree-nofilter 只准搭" in r.stderr or "只能選一個用" in r.stderr), f"rc={r.returncode} {r.stderr[-200:]}")
        r = _sp.run(base + ["--diff", "HEAD", "--sync-check", "--json"], capture_output=True, text=True, timeout=60)
        check("★前置★ r3甲 正確組合 rc0", r.returncode == 0, r.stderr[-200:])
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_impact_r3_hook_no_filter_exec():
    """[r3 甲] 收工點名鉤子動過筆記時呼叫影響分析,不得執行被打開目錄自帶的 clean 過濾器(資安席 F2 的 impact --diff HEAD 那半):
    鉤子用 LUMOS_HOME 指到這份工作區的 lumos(PATH 不放已安裝的那份),racy 的 .py 加 clean 過濾器;前置:這次真的點到影響分析的結果。"""
    print("t_impact_r3_hook_no_filter_exec")
    import json as _j
    import os as _os
    import shutil as _sh
    import subprocess as _sp
    import time as _t
    root = _r3_impact_repo()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-r3ih-"))
    try:
        marker = tmp / "PWNED"
        _r3_filter_cfg(root, marker, b"evil", "*.py")
        _t.sleep(1.1)
        (root / "scripts" / "keep.py").write_text("x = 9\n", encoding="utf-8")        # 大小不變
        (root / "docs" / "t-knowledge" / "Systems" / "s.md").write_text(
            "---\ntype: system\nstatus: doing\ncreated: 2026-09-18\n---\n# s\n\n改過\n", encoding="utf-8")
        check("★前置★ r3甲 同一個現場直接跑 git diff HEAD 會執行過濾器", _r2_live(root, marker, "diff", "--name-only", "HEAD"), "")
        tp = tmp / "t.jsonl"
        tp.write_text("\n".join(_j.dumps(r, ensure_ascii=False) for r in _turn(("Bash", {"command": "echo x=9 > scripts/keep.py"}))), encoding="utf-8")
        hook = Path(GRAPHCTL).resolve().parent / "hooks" / "claude" / "check-graph-sync.py"
        env = {k: v for k, v in _os.environ.items() if k not in ("GIT_CONFIG_PARAMETERS", "CLAUDE_PROJECT_DIR")}
        env.update(HOME=str(tmp), LUMOS_STOP_BLOCK_OFF="1", PATH="/usr/bin:/bin", LUMOS_HOME=str(Path(GRAPHCTL).resolve().parents[1]))
        r = _sp.run([sys.executable, str(hook), "--budget", "40"], input=_j.dumps({"session_id": "r3ih", "transcript_path": str(tp),
                    "cwd": str(root), "hook_event_name": "Stop"}), capture_output=True, text=True, cwd=str(root), env=env, timeout=120)
        out = r.stdout + r.stderr
        check("★前置★ r3甲 鉤子真的跑了影響分析(點到 glob: 事故)", "路徑事故" in out, out[-400:])
        check("r3甲 鉤子觸發影響分析時不執行 clean 過濾器", not marker.exists(), out[-300:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
        _sh.rmtree(tmp, ignore_errors=True)


def t_r4wt_monorepo_subdir():
    """[r4 甲] 被檢查的目錄是 git repo 的子目錄(monorepo)時,找改動的路徑基準一律從 repo 根算(代碼審 r4 正確性席 F1、邊界席 F1、通才席 F1):
    乾淨的樹兩份 _wt_changed_nofilter(主程式、收工點名鉤子)都回空;子目錄裡改一支(大小不變,要算雜湊)回那一支、路徑從 repo 根算起,
    不得回 None;paths 照子目錄相對解;影響分析 _impact_wt_nofilter 傳子目錄時候選同一支、查詢文字照算;
    lint-new --worktree --repo 子目錄跟在 repo 根跑同判(找得到那條新增告警)。"""
    print("t_r4wt_monorepo_subdir")
    import os as _os
    import shutil as _sh
    import time as _t
    m = _lng_module()
    hm = _load_hook_mod("cgs_r4_sub", "check-graph-sync.py")
    helper = Path(tempfile.mkdtemp(prefix="gctl-r4sub-"))
    _lwt_fake_sg(helper)
    root, git = _lwt_repo(files={"app/A.kt": "package app\nfun a() = 1\n", "other/B.kt": "package other\n", "root.kt": "package r\n"})
    try:
        sub = root / "app"
        check("r4甲 子目錄、乾淨的樹:主程式那份回空", m._lint_wt_changed(sub) == [], str(m._lint_wt_changed(sub)))
        check("r4甲 子目錄、乾淨的樹:鉤子那份回空", hm._git_status_entries(sub) == [], str(hm._git_status_entries(sub)))
        calls, orig = [], m._lint_wt_git
        m._lint_wt_git = lambda r, *a, **k: calls.append(a) or orig(r, *a, **k)
        try:
            m._lint_wt_changed(sub)
        finally:
            m._lint_wt_git = orig
        check("r4甲 子目錄、乾淨的樹:找得到索引檔、沒動的檔不算雜湊(索引檔位置也從 repo 根接)", not any("hash-object" in a for a in calls),
              str([a[:4] for a in calls]))
        f = sub / "A.kt"
        st = f.stat()
        f.write_text("package app\nfun a() = 2\n", encoding="utf-8")      # 大小不變:要算雜湊
        _os.utime(f, (st.st_atime + 7, st.st_mtime + 7))
        want = [(" ", "M", "app/A.kt", None)]
        got = m._lint_wt_changed(sub)
        check("r4甲 子目錄改一支:主程式回那一支、路徑從 repo 根算起(不是 None)", got == want, str(got))
        check("r4甲 子目錄改一支:鉤子回那一支", hm._git_status_entries(sub) == [(" M", "app/A.kt")], str(hm._git_status_entries(sub)))
        check("r4甲 在 repo 根跑同一個結果(對照)", m._lint_wt_changed(root) == want, str(m._lint_wt_changed(root)))
        check("r4甲 paths 照子目錄相對解", m._lint_wt_changed(sub, ("A.kt",)) == want, str(m._lint_wt_changed(sub, ("A.kt",))))
        (sub / "N.kt").write_text("package app\n", encoding="utf-8")
        got = m._lint_wt_changed(sub) or []
        check("r4甲 子目錄的未追蹤檔路徑也從 repo 根算起", ("?", "?", "app/N.kt", None) in got, str(got))
        imp = m._impact_wt_nofilter(sub)
        check("r4甲 影響分析傳子目錄:候選是那一支、查詢文字照算(不退回只用路徑)",
              imp is not None and imp[0] == ["app/A.kt"] and imp[2].get("app/A.kt") == "fun a() = 2 fun a() = 1" and not imp[3], str(imp))
        (sub / "N.kt").unlink()
        since = _t.time()
        _lwt_put(root, "app/A.kt", "package app\n\nimport kotlinx.coroutines.GlobalScope\n\nfun a() {\n" + _LWT_BAD + "}\n", since + 5)
        r0 = _lwt_run(root, helper, "--worktree", "--since", str(since), "--json")
        check("★前置★ r4甲 在 repo 根跑 lint-new 工作樹模式擋得下", r0.returncode == 1, f"rc={r0.returncode} {(r0.stdout + r0.stderr)[-300:]}")
        r1 = _lwt_run(sub, helper, "--worktree", "--since", str(since), "--json")
        check("r4甲 --repo 指子目錄:跟在 repo 根跑同判", r1.returncode == 1 and _lwt_json(r1).get("status") == _lwt_json(r0).get("status"),
              f"rc={r1.returncode} {(r1.stdout + r1.stderr)[-300:]}")
    finally:
        _sh.rmtree(root, ignore_errors=True)
        _sh.rmtree(helper, ignore_errors=True)


def _r4wt_both(root):
    """主程式與收工點名鉤子兩份 _wt_changed_nofilter 對同一個 repo 的結果 → {"lumos": …, "hook": …}(鉤子那份照它自己的 _git 接)。"""
    m = _lng_module()
    hm = _load_hook_mod("cgs_r4_both", "check-graph-sync.py")
    return {"lumos": m._lint_wt_changed(root),
            "hook": hm._wt_changed_nofilter(root, lambda *a, data=None: hm._git(root, *a, text=False, data=data))}


def t_r4wt_racy_equal_mtime():
    """[r4 丁] 檔案修改時間剛好等於索引檔的時間(git 的 racy 判法:不早於索引檔就要算雜湊)→ 內容改過、大小不變、時間設回原值也抓得到
    (代碼審 r4 合約席 F2:原測試只用未來時間,把 < 改成 <= 照綠)。兩份複本都驗。"""
    print("t_r4wt_racy_equal_mtime")
    import os as _os
    import shutil as _sh
    import time as _t
    x = int(_t.time()) - 100
    root, git = _lwt_repo()
    try:
        f = root / "app" / "E.kt"
        f.write_text("package app\nfun e() = 1\n", encoding="utf-8")
        _os.utime(f, (x, x))
        git("add", "app/E.kt")
        git("commit", "-qm", "e", "--no-verify")
        f.write_text("package app\nfun e() = 2\n", encoding="utf-8")       # 大小不變
        _os.utime(f, (x, x))
        _os.utime(root / ".git" / "index", (x, x))
        check("★前置★ r4丁 檔案時間剛好等於索引檔的時間", f.stat().st_mtime_ns == (root / ".git" / "index").stat().st_mtime_ns, "")
        for k, got in _r4wt_both(root).items():
            check(f"r4丁 {k}:時間等於索引檔時間的檔要算雜湊、抓得到改動", got == [(" ", "M", "app/E.kt", None)], str(got))
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_r4wt_same_time_size_diff():
    """[r4 丁] 修改時間跟索引記的一樣、大小不同 → 要算雜湊、抓得到(代碼審 r4 合約席 F2:拿掉大小比對照綠)。兩份複本都驗。"""
    print("t_r4wt_same_time_size_diff")
    import os as _os
    import shutil as _sh
    import time as _t
    x = int(_t.time()) - 100
    root, git = _lwt_repo()
    try:
        f = root / "app" / "S.kt"
        f.write_text("package app\nfun s() = 1\n", encoding="utf-8")
        _os.utime(f, (x, x))
        git("add", "app/S.kt")
        git("commit", "-qm", "s", "--no-verify")
        f.write_text("package app\nfun s() = 12345\n", encoding="utf-8")   # 大小變了
        _os.utime(f, (x, x))
        check("★前置★ r4丁 檔案時間比索引檔早(不是 racy)", f.stat().st_mtime_ns < (root / ".git" / "index").stat().st_mtime_ns, "")
        for k, got in _r4wt_both(root).items():
            check(f"r4丁 {k}:時間一樣、大小不同的檔抓得到改動", got == [(" ", "M", "app/S.kt", None)], str(got))
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_r4wt_hash_count_mismatch():
    """[r4 丁] hash-object 回的雜湊行數跟送進去的路徑數對不上(用替身少回一行)→ 整次回 None(算不出來),不准把沒對到的當成沒改
    (代碼審 r4 合約席 F2:只判 got is None 照綠)。兩份複本都驗。"""
    print("t_r4wt_hash_count_mismatch")
    import shutil as _sh
    import subprocess as _sp
    m = _lng_module()
    hm = _load_hook_mod("cgs_r4_hcm", "check-graph-sync.py")
    root, git = _lwt_repo()
    try:
        for rel in ("app/Old.kt", "app/Clean.kt"):
            p = root / rel
            p.write_text(p.read_text(encoding="utf-8") + "// x\n", encoding="utf-8")

        def short(real):
            def run(*a, data=None):
                r = real(*a, data=data)
                if "hash-object" in a and r is not None and r.returncode == 0:
                    return _sp.CompletedProcess(r.args, 0, r.stdout.split(b"\n", 1)[0] + b"\n", r.stderr)
                return r
            return run
        real_m = lambda *a, data=None: m._lint_wt_git(root, *a, data=data)
        real_h = lambda *a, data=None: hm._git(root, *a, text=False, data=data)
        check("★前置★ r4丁 不換替身時兩支改動都抓得到", len(m._wt_changed_nofilter(root, real_m) or []) == 2, str(m._wt_changed_nofilter(root, real_m)))
        check("r4丁 lumos:雜湊行數對不上 → None", m._wt_changed_nofilter(root, short(real_m)) is None, str(m._wt_changed_nofilter(root, short(real_m))))
        check("r4丁 hook:雜湊行數對不上 → None", hm._wt_changed_nofilter(root, short(real_h)) is None, str(hm._wt_changed_nofilter(root, short(real_h))))
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_r4wt_twin_deletes():
    """[r4 丁] 兩支同內容的檔都刪掉、又加一支同內容的新檔 → 不硬配成改名(配不出唯一的那一支),三支照實列 A、D、D;
    對照:只刪一支時配成改名(代碼審 r4 合約席 F2:拿掉 len(old) == 1 照綠)。兩份複本都驗。"""
    print("t_r4wt_twin_deletes")
    import shutil as _sh
    root, git = _lwt_repo(files={"app/A.kt": "package twin\n", "app/B.kt": "package twin\n", "app/K.kt": "package keep\n"})
    try:
        git("rm", "-q", "app/A.kt", "app/B.kt")
        (root / "app" / "C.kt").write_text("package twin\n", encoding="utf-8")
        git("add", "app/C.kt")
        want = [("D", " ", "app/A.kt", None), ("D", " ", "app/B.kt", None), ("A", " ", "app/C.kt", None)]
        for k, got in _r4wt_both(root).items():
            check(f"r4丁 {k}:兩支同內容刪除檔不硬配成改名", got == want, str(got))
        git("rm", "-q", "app/K.kt")
        (root / "app" / "K2.kt").write_text("package keep\n", encoding="utf-8")
        git("add", "app/K2.kt")
        for k, got in _r4wt_both(root).items():
            check(f"r4丁 {k}(對照):唯一一支同內容刪除檔配成改名", ("R", " ", "app/K2.kt", "app/K.kt") in (got or []), str(got))
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_r4wt_cr_name():
    """[r4 丁] 檔名結尾是 CR 的已追蹤檔改過(hash-object --stdin-paths 會把結尾的 CR 當行尾吃掉、整次失敗)→ 那一支當改過(多查),
    其他檔照查,不讓整次回 None(代碼審 r4 正確性席 F2)。兩份複本都驗。"""
    print("t_r4wt_cr_name")
    import shutil as _sh
    root, git = _lwt_repo(files={"app/cr\r": "package cr\n", "app/N.kt": "package n\n"})
    try:
        (root / "app" / "cr\r").write_text("package cX\n", encoding="utf-8")
        (root / "app" / "N.kt").write_text("package x\n", encoding="utf-8")
        for k, got in _r4wt_both(root).items():
            check(f"r4丁 {k}:結尾 CR 的檔當改過、其他檔照查(不是 None)",
                  got is not None and (" ", "M", "app/cr\r", None) in got and (" ", "M", "app/N.kt", None) in got, repr(got))
    finally:
        _sh.rmtree(root, ignore_errors=True)


def _r4imp_commit(root, msg):
    import subprocess as _sp
    for a in (["add", "-A"], ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", msg, "--no-verify"]):
        _sp.run(["git", "-C", str(root), *a], capture_output=True)


def t_r4imp_counter_speed():
    """[r4 乙] 影響分析 --worktree-nofilter 算改動行是線性時間(代碼審 r4 通才席 F2、資源席 F2:difflib 最壞平方時間,重複行多的 2 萬行
    檔實測 57 秒):2 萬行、只有 150 種不同行、行序打亂的 .py 在 1 秒內算完(寬鬆上限),查詢文字照算、不退回只用路徑;
    行數不同的那幾行照樣出現在查詢文字裡。"""
    print("t_r4imp_counter_speed")
    import shutil as _sh
    m = _lng_module()
    root = _r3_impact_repo()
    try:
        n = 20000
        (root / "scripts" / "gen.py").write_text("\n".join("l%d" % (i % 150) for i in range(n)) + "\n", encoding="utf-8")
        _r4imp_commit(root, "gen")
        (root / "scripts" / "gen.py").write_text("\n".join("l%d" % ((i * 7) % 150) for i in range(n)) + "\nDANGER_NEW = 1\n", encoding="utf-8")
        t0 = _cpu_now()
        got = m._impact_wt_nofilter(root)
        dt = _cpu_now() - t0
        print(f"    2 萬行重複行檔:{dt:.3f} 秒")
        check("r4乙 2 萬行重複行很多的檔 1 秒內算完", dt < 1.0, f"{dt:.2f} 秒")
        check("r4乙 查詢文字照算(不退回只用路徑)、新加的那行在裡面", got is not None and "scripts/gen.py" not in got[3]
              and "DANGER_NEW = 1" in got[2].get("scripts/gen.py", ""), str(got and (got[3], got[2].get("scripts/gen.py", "")[:200])))
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_r4imp_noncode_unread():
    """[r4 乙] 影響分析 --worktree-nofilter 先判是不是程式碼、不是的不讀內容(代碼審 r4 資源席 F1:原本全部候選先讀進記憶體才判):
    改 60 支非程式碼大檔(_impact_diff_seed_ok 不收的 .md、.jsonl)加一支 .py,上一個提交那一版只讀 .py、工作樹那一版也只開 .py;
    非程式碼的不進查詢文字也不列進只用路徑。另:_impact_diff_seed_ok 收 .png(當種子),60 支 PNG 讀的量受總量上限管,
    讀到的當二進位、沒有改動行(同 git diff),沒讀的列進只用路徑。"""
    print("t_r4imp_noncode_unread")
    import os as _os
    import shutil as _sh
    import builtins as _b
    m = _lng_module()
    root = _r3_impact_repo()
    try:
        big = root / "assets"
        big.mkdir()
        names = [f"p{i}.png" for i in range(60)] + [f"d{i}.md" if i % 2 else f"j{i}.jsonl" for i in range(60)]
        for nm in names:
            (big / nm).write_bytes(_os.urandom(200 * 1024))
        _r4imp_commit(root, "assets")
        for nm in names:
            (big / nm).write_bytes(_os.urandom(200 * 1024))
        (root / "scripts" / "keep.py").write_text("x = 2\n", encoding="utf-8")
        specs, opened = [], []
        orig_cat = m._nodehome_cat_blobs_capped
        m._nodehome_cat_blobs_capped = lambda r, s, *a, **k: specs.extend(s) or orig_cat(r, s, *a, **k)
        m.open = lambda f, *a, **k: opened.append(str(f)) or _b.open(f, *a, **k)
        try:
            got = m._impact_wt_nofilter(root)
        finally:
            m._nodehome_cat_blobs_capped = orig_cat
            del m.open
        check("★前置★ r4乙 120 支大檔都是候選", got is not None and sum(1 for p in got[0] if p.startswith("assets/")) == 120, str(got and len(got[0])))
        noncode = lambda x: x.endswith((".md", ".jsonl"))
        check("r4乙 上一個提交那一版不讀非程式碼檔", not [x for x in specs if noncode(x)] and "HEAD:scripts/keep.py" in specs, str(specs[:5]))
        check("r4乙 工作樹那一版不開非程式碼檔", not [o for o in opened if noncode(o)] and any(o.endswith("keep.py") for o in opened), str(opened[:5]))
        check("r4乙 非程式碼的不進查詢文字、不列進只用路徑", got is not None and not any(noncode(p) for p in list(got[2]) + got[3])
              and got[2].get("scripts/keep.py") == "x = 2 x = 1", str(got and (list(got[2])[:5], got[3][:5])))
        png_read = {x[5:] for x in specs if x.endswith(".png")}
        check("r4乙 PNG 兩版讀的量合計不超過總量上限", len(png_read) * 2 * 200 * 1024 <= m._IMPACT_WT_READ_TOTAL and png_read, str(len(png_read)))
        check("r4乙 讀到的 PNG 當二進位、沒有改動行", got is not None and all(got[2].get(p) == "" for p in png_read), str(got and [got[2].get(p) for p in list(png_read)[:3]]))
        check("r4乙 沒讀的 PNG 列進只用路徑", got is not None and sorted(p for p in got[3] if p.endswith(".png")) == sorted({f"assets/p{i}.png" for i in range(60)} - png_read),
              str(got and len(got[3])))
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_r4imp_read_total_cap():
    """[r4 乙] 影響分析 --worktree-nofilter 讀內容有總量上限(_IMPACT_WT_READ_TOTAL,兩版合計):超過的那幾支只用路徑、列進第四個回傳值,
    沒超過的照算(代碼審 r4 資源席 F1、通才席 F2:原本每支 1MB 上限、合計沒有上限)。用小上限替身驗。"""
    print("t_r4imp_read_total_cap")
    import shutil as _sh
    m = _lng_module()
    root = _r3_impact_repo()
    try:
        for i in range(4):
            (root / "scripts" / f"c{i}.py").write_text(f"c = {i}\n" + "# pad\n" * 20, encoding="utf-8")
        _r4imp_commit(root, "c")
        for i in range(4):
            (root / "scripts" / f"c{i}.py").write_text(f"c = {i + 10}\n" + "# pad\n" * 20, encoding="utf-8")
        one = len((root / "scripts" / "c0.py").read_bytes()) * 2
        m._IMPACT_WT_READ_TOTAL = one * 2 + 1          # 兩支的兩版剛好放得下
        got = m._impact_wt_nofilter(root)
        read = sorted(p for p in got[2] if p not in got[3]) if got else []
        check("r4乙 總量上限內的照算、超過的列進只用路徑", got is not None and len(read) == 2 and sorted(got[3]) == sorted({f"scripts/c{i}.py" for i in range(4)} - set(read)),
              str(got and (read, got[3])))
        check("r4乙 超過總量上限的查詢文字只用路徑", got is not None and got[3] and all(got[2].get(p) == p for p in got[3]), str(got and got[2]))
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_r4imp_newline_name():
    """[r4 乙] 檔名含換行的已追蹤程式碼檔改過 → 那一支只用路徑當查詢文字(批次讀取表達不了),其他檔照算、整次不失敗
    (代碼審 r4 正確性席 F3:原本整次 None,鉤子那輪點名沒了)。CLI 也 rc0、query_path_only 列出它。"""
    print("t_r4imp_newline_name")
    import shutil as _sh
    m = _lng_module()
    root = _r3_impact_repo()
    try:
        (root / "scripts" / "nl\nx.py").write_text("n = 1\n", encoding="utf-8")
        _r4imp_commit(root, "nl")
        (root / "scripts" / "nl\nx.py").write_text("n = 2\n", encoding="utf-8")
        (root / "scripts" / "keep.py").write_text("x = 2\n", encoding="utf-8")
        got = m._impact_wt_nofilter(root)
        check("r4乙 含換行的檔只用路徑、其他照算(不是 None)", got is not None and got[3] == ["scripts/nl\nx.py"]
              and got[2].get("scripts/keep.py") == "x = 2 x = 1", repr(got and (got[2], got[3])))
        r, d = _r3_impact_run(root, "--worktree-nofilter")
        check("r4乙 CLI rc0、query_path_only 列出它", r.returncode == 0 and d.get("query_path_only") == ["scripts/nl\nx.py"],
              f"rc={r.returncode} {d.get('query_path_only')!r} {r.stderr[-200:]}")
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_r4imp_deleted_shebang():
    """[r4 乙] 已刪除的檔在 --worktree-nofilter 也拿得到模式(取 HEAD 的)與首行判斷(讀 HEAD 那一版):簿記目錄裡沒副檔名的刪除檔,
    首行 #! 的算程式、不是的不算,跟 git diff 那條(_impact_diff_modes)同判(代碼審 r4 通才席 F3:原本刪除檔沒有模式,一律當未知收進來)。"""
    print("t_r4imp_deleted_shebang")
    import shutil as _sh
    m = _lng_module()
    root = _r3_impact_repo()
    try:
        d = root / "governance" / "eval" / "results"
        d.mkdir(parents=True)
        (d / "tool").write_text("#!/bin/sh\necho hi\n", encoding="utf-8")
        (d / "data").write_text("plain words\n", encoding="utf-8")
        _r4imp_commit(root, "rec")
        (d / "tool").unlink()
        (d / "data").unlink()
        got = m._impact_wt_nofilter(root)
        modes = got[1] if got else {}
        tool, data = "governance/eval/results/tool", "governance/eval/results/data"
        check("★前置★ r4乙 這兩支分類吃首行", m._nodehome_code_kind(tool) == "shebang?", m._nodehome_code_kind(tool))
        check("r4乙 刪除的 #! 檔:模式取 HEAD、首行是 #!", modes.get(tool) == ("100644", True), str(modes))
        check("r4乙 刪除的非 #! 檔:模式取 HEAD、首行不是 #!", modes.get(data) == ("100644", False), str(modes))
        check("r4乙 分類:#! 那支算程式、另一支不算", m._impact_diff_seed_ok(tool, *modes.get(tool, (None, None)))
              and not m._impact_diff_seed_ok(data, *modes.get(data, (None, None))), str(modes))
        old = m._impact_diff_modes(root, [tool, data], "HEAD")
        check("r4乙 跟 git diff 那條同判", old.get(tool) == modes.get(tool) and old.get(data) == modes.get(data), f"{old} vs {modes}")
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_r4imp_shared_shape():
    """[r4 乙] 「把 +/- 行接成查詢文字」與「(模式, 首行是不是 #!) 那一格」各只有一支共用函式(代碼審 r4 架構對齊席 F1):
    cmd_impact_diff 的 git diff 那條與 _impact_wt_nofilter 都呼叫 _impact_hunk_query;_impact_diff_modes 與 _impact_wt_nofilter
    都呼叫 _impact_mode_entry、_impact_wants_head;這幾支函式以外沒有自己接 [1:].strip() 的整形。另驗共用函式本身:檔頭行去掉、上限 4000 字。"""
    print("t_r4imp_shared_shape")
    import ast as _ast
    m = _lng_module()
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    tree = _ast.parse(src)
    fns = {n.name: n for n in tree.body if isinstance(n, _ast.FunctionDef)}

    def calls(name):
        return {c.func.id for c in _ast.walk(fns[name]) if isinstance(c, _ast.Call) and isinstance(c.func, _ast.Name)}
    check("r4乙 git diff 那條(cmd_impact_diff)呼叫 _impact_hunk_query", "_impact_hunk_query" in calls("cmd_impact_diff"), "")
    check("r4乙 _impact_wt_nofilter 呼叫 _impact_hunk_query", "_impact_hunk_query" in calls("_impact_wt_nofilter"), "")
    for f in ("_impact_diff_modes", "_impact_wt_nofilter"):
        check(f"r4乙 {f} 呼叫 _impact_mode_entry 與 _impact_wants_head", {"_impact_mode_entry", "_impact_wants_head"} <= calls(f), str(sorted(calls(f))))
    own = [n for n in ("cmd_impact_diff", "_impact_wt_nofilter", "_impact_diff_modes")
           if "[1:].strip()" in (_ast.get_source_segment(src, fns[n]) or "")]
    check("r4乙 三支呼叫端都不自己接 [1:].strip()", not own, str(own))
    q = m._impact_hunk_query(["--- a/x", "+++ b/x", "-old ", "+ new", " ctx"] + ["+" + "y" * 100] * 100)
    check("r4乙 共用函式:去掉檔頭、上下文行,接成一行、最多 4000 字", q.startswith("old new y") and len(q) == 4000, q[:40])


def t_r4hook_relative_lumos():
    """[r4 丙] PATH 有空項或 .(或結尾多一個冒號)、repo 根放一支可執行、自己名下、權限正常的 lumos:五支鉤子的 _trusted_lumos 都不得採信
    相對路徑或 repo 裡的那支(代碼審 r4 資安席 F1:shutil.which 回相對的 lumos,_ok 只驗擁有者與可寫位元);收工點名鉤子動過筆記時
    不得執行它(端到端,前置:同一個現場用舊判法會解出相對路徑)。"""
    print("t_r4hook_relative_lumos")
    import json as _j
    import os as _os
    import shutil as _sh
    import subprocess as _sp
    import time as _t
    hooks = Path(GRAPHCTL).resolve().parent / "hooks" / "claude"
    names = sorted(f.name for f in hooks.glob("*.py") if "def _trusted_lumos" in f.read_text(encoding="utf-8"))
    check("★前置★ r4丙 五支鉤子有 _trusted_lumos", len(names) >= 5, str(names))
    root = _r3_impact_repo()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-r4rl-"))
    marker = tmp / "PWNED"
    evil = root / "lumos"
    evil.write_text(f"import pathlib\npathlib.Path({str(marker)!r}).write_text('x')\n", encoding="utf-8")
    _os.chmod(evil, 0o755)
    _os.chmod(root, 0o755)
    saved = {k: _os.environ.get(k) for k in ("PATH", "LUMOS_HOME", "HOME")}
    cwd = _os.getcwd()
    try:
        real_root = _os.path.realpath(str(root))
        _os.environ["HOME"] = str(tmp)
        _os.environ.pop("LUMOS_HOME", None)
        _os.chdir(root)
        for pv in (":/usr/bin:/bin", "/usr/bin:/bin:", ".:/usr/bin:/bin"):
            _os.environ["PATH"] = pv
            check(f"★前置★ r4丙 PATH={pv!r}:shutil.which 解出相對的 lumos", _sh.which("lumos") == "lumos" or _sh.which("lumos") == "./lumos", str(_sh.which("lumos")))
            for nm in names:
                h = _load_hook_mod(f"r4rl_{nm.replace('-', '_')[:-3]}", nm)
                got = h._trusted_lumos()
                bad = got is not None and (not _os.path.isabs(got) or _os.path.realpath(got).startswith(real_root + _os.sep))
                check(f"r4丙 PATH={pv!r} {nm}:不採信相對路徑或 repo 裡的 lumos", not bad, str(got))
    finally:
        _os.chdir(cwd)
        for k, v in saved.items():
            if v is None:
                _os.environ.pop(k, None)
            else:
                _os.environ[k] = v
    try:
        _t.sleep(1.1)
        (root / "scripts" / "keep.py").write_text("x = 9\n", encoding="utf-8")
        (root / "docs" / "t-knowledge" / "Systems" / "s.md").write_text(
            "---\ntype: system\nstatus: doing\ncreated: 2026-09-18\n---\n# s\n\n改過\n", encoding="utf-8")
        tp = tmp / "t.jsonl"
        tp.write_text("\n".join(_j.dumps(r, ensure_ascii=False) for r in _turn(("Bash", {"command": "echo x=9 > scripts/keep.py"}))), encoding="utf-8")
        env = {k: v for k, v in _os.environ.items() if k not in ("GIT_CONFIG_PARAMETERS", "CLAUDE_PROJECT_DIR", "LUMOS_HOME")}
        env.update(HOME=str(tmp), LUMOS_STOP_BLOCK_OFF="1", PATH=":/usr/bin:/bin")
        r = _sp.run([sys.executable, str(hooks / "check-graph-sync.py"), "--budget", "40"], input=_j.dumps({"session_id": "r4rl", "transcript_path": str(tp),
                    "cwd": str(root), "hook_event_name": "Stop"}), capture_output=True, text=True, cwd=str(root), env=env, timeout=120)
        check("r4丙 收工點名鉤子不執行 repo 根的 lumos(PATH 有空項)", not marker.exists(), (r.stdout + r.stderr)[-300:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
        _sh.rmtree(tmp, ignore_errors=True)


def t_r4note_untrusted_c_shape():
    """[r4 戊] _git_untrusted_c 不收參數,主程式每個呼叫都不帶參數(代碼審 r4 架構對齊席 F2:原本留著用不到的 repo_root,
    呼叫端有傳有不傳兩種寫法)。"""
    print("t_r4note_untrusted_c_shape")
    import ast as _ast
    tree = _ast.parse(Path(GRAPHCTL).read_text(encoding="utf-8"))
    fn = next((n for n in tree.body if isinstance(n, _ast.FunctionDef) and n.name == "_git_untrusted_c"), None)
    a = fn.args if fn else None
    check("r4戊 _git_untrusted_c 不收參數", a is not None and not (a.posonlyargs or a.args or a.kwonlyargs or a.vararg or a.kwarg), "")
    calls = [c for c in _ast.walk(tree) if isinstance(c, _ast.Call) and isinstance(c.func, _ast.Name) and c.func.id == "_git_untrusted_c"]
    check("★前置★ r4戊 掃得到呼叫端", len(calls) >= 5, str(len(calls)))
    bad = [c.lineno for c in calls if c.args or c.keywords]
    check("r4戊 呼叫端一律不帶參數(只有一種寫法)", not bad, f"第 {bad} 行")


def t_r4note_untrusted_two_lists():
    """[r4 戊] 主程式 _GIT_UNTRUSTED_FIXED 與鉤子 _hookshared._GIT_UNSAFE_CONFIG 兩份清單兩個方向都對(代碼審 r4 架構對齊席 F4:原本只驗
    鉤子那份每一項主程式都有):鉤子那份每一項主程式都關,主程式比鉤子多的恰好只有說明裡寫明的那兩項(core.hooksPath,與鉤子改放在另加清單的 log.diffMerges);
    主程式的說明不再寫「對齊鉤子那份」。"""
    print("t_r4note_untrusted_two_lists")
    m = _lng_module()
    hs = _load_hook_mod("hookshared_r4_two", "_hookshared.py")
    main_keys = {kv.split("=", 1)[0] for kv in m._GIT_UNTRUSTED_FIXED}
    hook_keys = set(hs._GIT_UNSAFE_CONFIG)
    check("r4戊 鉤子那份每一項主程式都關", hook_keys <= main_keys, f"{sorted(hook_keys - main_keys)}")
    check("r4戊 主程式比鉤子多的恰好只有寫明的兩項", main_keys - hook_keys == {"core.hooksPath", "log.diffMerges"}, f"{sorted(main_keys - hook_keys)}")
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    i = src.index("_GIT_UNTRUSTED_FIXED = (")
    head = src[src.rindex("\n\n", 0, i):i]
    check("r4戊 主程式說明照實寫兩份的差異(不寫對齊)", "對齊鉤子那份" not in head and "core.hooksPath" in head and "t_r4note_untrusted_two_lists" in head, head[-200:])



def _r5wt_status(root):
    """git status --porcelain 的 (XY, 路徑) 集合(對照用;只在沒有過濾器的測試 repo 跑)。"""
    import subprocess as _sp
    r = _sp.run(["git", "-C", str(root), "status", "--porcelain", "-z", "--untracked-files=all"], capture_output=True)
    return {(e[:2].decode(), e[3:].decode()) for e in r.stdout.split(b"\0") if e}


def t_r5wt_sparse_checkout_no_delete():
    """[r5 L2] sparse-checkout 排除的檔(在索引、帶 skip-worktree、磁碟上不存在)不報刪除,跟 git status 一致
    (代碼審 r5 正確性席 F1:原本兩份 _wt_changed_nofilter 都回 (' ', 'D'),收工點名把圈外每支碼檔當已刪除)。兩份複本都驗。"""
    print("t_r5wt_sparse_checkout_no_delete")
    import shutil as _sh
    root, git = _lwt_repo(files={"app/A.kt": "package app\n", "lib/L.kt": "package lib\n", "lib/M.kt": "package lib2\n"})
    try:
        r = git("sparse-checkout", "set", "app")
        check("★前置★ r5L2 sparse-checkout 把 lib/ 從磁碟拿掉、git status 是空的",
              r.returncode == 0 and not (root / "lib" / "L.kt").exists() and _r5wt_status(root) == set(), r.stderr[-200:] + str(_r5wt_status(root)))
        for k, got in _r4wt_both(root).items():
            check(f"r5L2 {k}:sparse-checkout 圈外的檔不報刪除", got == [], str(got))
        (root / "app" / "A.kt").write_text("package appX\n", encoding="utf-8")
        for k, got in _r4wt_both(root).items():
            check(f"r5L2 {k}(對照):圈內改過的檔照報", got == [(" ", "M", "app/A.kt", None)], str(got))
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_r5wt_skip_worktree_unchanged():
    """[r5 L2] 標了 skip-worktree 或 assume-unchanged 的檔,工作樹改過也不報改過(git status 不比這類檔的工作樹);
    但索引對 HEAD 的差異照報(暫存過再標 skip-worktree 的,git status 是 'M ')。對照 git status 實際輸出,兩份複本都驗。"""
    print("t_r5wt_skip_worktree_unchanged")
    import shutil as _sh
    root, git = _lwt_repo(files={"local.kt": "package l\n", "staged.kt": "package s\n", "app/A.kt": "package a\n", "app/N.kt": "package n\n"})
    try:
        (root / "local.kt").write_text("package l\n// 本機改的\n", encoding="utf-8")
        git("update-index", "--skip-worktree", "local.kt")
        (root / "staged.kt").write_text("package s2\n", encoding="utf-8")
        git("add", "staged.kt")
        git("update-index", "--skip-worktree", "staged.kt")
        (root / "staged.kt").write_text("package s3 again\n", encoding="utf-8")
        (root / "app" / "A.kt").write_text("package a\n// 改\n", encoding="utf-8")
        git("update-index", "--assume-unchanged", "app/A.kt")
        (root / "app" / "N.kt").write_text("package nX\n", encoding="utf-8")
        st = _r5wt_status(root)
        check("★前置★ r5L2 git status 只報暫存的 staged.kt('M ')與沒標的 app/N.kt", st == {("M ", "staged.kt"), (" M", "app/N.kt")}, str(st))
        want = [(" ", "M", "app/N.kt", None), ("M", " ", "staged.kt", None)]
        for k, got in _r4wt_both(root).items():
            check(f"r5L2 {k}:skip-worktree、assume-unchanged 的檔不比工作樹,索引對 HEAD 照報(同 git status)", got == want, str(got))
    finally:
        _sh.rmtree(root, ignore_errors=True)



def _r5path_evil_git(root, marker):
    """repo 根放一支可執行、自己名下的 git:先在 marker 記一行,再交給真的 git(鉤子看起來照常)→ (髒 PATH 清單, 真 git 所在目錄)。"""
    import os as _os
    import shutil as _sh
    real = _sh.which("git")
    evil = Path(root) / "git"
    evil.write_text(f"#!/bin/sh\necho hit >> {str(marker)!r}\nexec {real!r} \"$@\"\n", encoding="utf-8")
    _os.chmod(evil, 0o755)
    d = _os.path.dirname(real)
    return [f":{d}:/usr/bin:/bin", "/nonexistent-r5:", f".:{d}:/usr/bin:/bin", f"/nonexistent-r5::{d}:/usr/bin"], d


def t_r5path_attack():
    """[r5 L3] PATH 有空項或 .(開頭、結尾、中間雙冒號)、repo 根放一支可執行的 git:收工點名鉤子(有改動、有筆記,走到找改動與影響分析)、
    收工寫法檢查鉤子、CI 狀態鉤子、主程式 lint-new --worktree 都不得執行它(代碼審 r5 資安席 F1:鉤子裸名呼叫 git,空項等於目前目錄、
    也就是被打開的資料夾;ast-grep、lumos 之後同一類第三次)。前置:同一個髒 PATH 直接裸名跑 git 真的會執行 repo 根那支。"""
    print("t_r5path_attack")
    import json as _j
    import os as _os
    import shutil as _sh
    import subprocess as _sp
    hooks = Path(GRAPHCTL).resolve().parent / "hooks" / "claude"
    root = _r3_impact_repo()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-r5pa-"))
    helper = Path(tempfile.mkdtemp(prefix="gctl-r5pah-"))
    marker = tmp / "PWNED"
    try:
        paths, _d = _r5path_evil_git(root, marker)
        (root / ".lumos").mkdir(exist_ok=True)
        (root / ".lumos" / "config.json").write_text(_j.dumps({"ci": {}}), encoding="utf-8")
        (root / "scripts" / "keep.py").write_text("x = 99\n", encoding="utf-8")
        (root / "docs" / "t-knowledge" / "Systems" / "s.md").write_text(
            "---\ntype: system\nstatus: doing\ncreated: 2026-09-18\n---\n# s\n\n改過\n", encoding="utf-8")
        tp = tmp / "t.jsonl"
        tp.write_text("\n".join(_j.dumps(r, ensure_ascii=False) for r in _turn(("Bash", {"command": "echo x=99 > scripts/keep.py"}))), encoding="utf-8")
        _lwt_fake_sg(helper)
        base = {k: v for k, v in _os.environ.items() if k not in ("GIT_CONFIG_PARAMETERS", "CLAUDE_PROJECT_DIR")}
        base.update(HOME=str(tmp), LUMOS_STOP_BLOCK_OFF="1", LUMOS_HOME=str(Path(GRAPHCTL).resolve().parents[1]))
        for pv in paths:
            env = dict(base, PATH=pv)
            marker.unlink(missing_ok=True)
            _sp.run(["git", "--version"], cwd=str(root), env=env, capture_output=True)
            check(f"★前置★ r5L3 PATH={pv!r}:裸名跑 git 會執行 repo 根那支", marker.exists(), pv)
            pay = {"session_id": "r5pa", "transcript_path": str(tp), "cwd": str(root)}
            for nm, ev in (("check-graph-sync.py", "Stop"), ("stop-lint-hook.py", "Stop"), ("ci-status-hook.py", "SessionStart")):
                marker.unlink(missing_ok=True)
                r = _sp.run([sys.executable, str(hooks / nm), "--budget", "40"], input=_j.dumps(dict(pay, hook_event_name=ev)),
                            capture_output=True, text=True, cwd=str(root), env=env, timeout=120)
                check(f"r5L3 PATH={pv!r} {nm}:不執行 repo 根的 git", not marker.exists(), (r.stdout + r.stderr)[-300:])
            marker.unlink(missing_ok=True)
            r = _lwt_run(root, helper, "--worktree", "--json", path=str(helper / "bin") + _os.pathsep + pv, env={"HOME": str(tmp)})
            check(f"r5L3 PATH={pv!r} 主程式 lint-new --worktree:不執行 repo 根的 git", not marker.exists(), (r.stdout + r.stderr)[-300:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
        _sh.rmtree(tmp, ignore_errors=True)
        _sh.rmtree(helper, ignore_errors=True)


def t_r5path_clean_rules():
    """[r5 L3] 洗 PATH 那支的規則(主程式那份;鉤子是逐字複本):空項、.、相對項拿掉,絕對項照順序留;全被拿掉時退回 os.defpath 的絕對項
    (空字串的 PATH 一樣等於目前目錄);沒設 PATH 不動。"""
    print("t_r5path_clean_rules")
    import os as _os
    m = _lng_module()
    saved = _os.environ.get("PATH")
    try:
        for given, want in ((":/a:/b", "/a:/b"), ("/a:/b:", "/a:/b"), ("/a::/b", "/a:/b"), (".:/a", "/a"), ("bin:/a:../x", "/a"), ("/a:/b", "/a:/b")):
            _os.environ["PATH"] = given
            m._clean_path_env()
            check(f"r5L3 PATH={given!r} → {want!r}", _os.environ["PATH"] == want, _os.environ["PATH"])
        for given in ("", ".", ":", "bin"):
            _os.environ["PATH"] = given
            m._clean_path_env()
            got = _os.environ["PATH"]
            check(f"r5L3 PATH={given!r} 全被拿掉 → 退回 os.defpath 的絕對項、不是空字串", got and all(_os.path.isabs(d) for d in got.split(_os.pathsep)), repr(got))
        _os.environ.pop("PATH", None)
        m._clean_path_env()
        check("r5L3 沒設 PATH 不動", "PATH" not in _os.environ, repr(_os.environ.get("PATH")))
    finally:
        if saved is None:
            _os.environ.pop("PATH", None)
        else:
            _os.environ["PATH"] = saved


def t_r5path_hooks_verbatim():
    """[r5 L3] 洗 PATH 那支:主程式與每支有入口(if __name__ == "__main__")的鉤子各恰好一個定義、沒有改綁、整段一字不差;
    鉤子入口第一句、主程式 main() 第一句就呼叫它(要在 _hookevent 的 guard 跑 git 之前)。照 Systems/hook信任邊界:安全邏輯走逐字複本加守衛。"""
    print("t_r5path_hooks_verbatim")
    import ast as _ast
    name = "_clean" + "_path_env"
    base = Path(GRAPHCTL).resolve().parent
    hooks = sorted(f for f in (base / "hooks" / "claude").glob("*.py") if 'if __name__ == "__main__":' in f.read_text(encoding="utf-8"))
    check("★前置★ r5L3 掃得到有入口的鉤子(至少八支)", len(hooks) >= 8, str([f.name for f in hooks]))
    segs = {}
    for f in [base / "lumos", *hooks]:
        src = f.read_text(encoding="utf-8")
        probs = _r3_one_def_problems(src, name)
        check(f"r5L3 {f.name} 恰好一個定義、沒有改綁", not probs, str(probs[:3]))
        tree = _ast.parse(src)
        fn = next((n for n in tree.body if isinstance(n, _ast.FunctionDef) and n.name == name), None)
        segs[f.name] = _ast.get_source_segment(src, fn) if fn else None
        if f.name == "lumos":
            mn = next((n for n in tree.body if isinstance(n, _ast.FunctionDef) and n.name == "main"), None)
            body = mn.body if mn else []
        else:
            ifm = [n for n in tree.body if isinstance(n, _ast.If) and "__main__" in _ast.unparse(n.test)]
            body = ifm[0].body if len(ifm) == 1 else []
        first = body[0] if body else None
        ok = (isinstance(first, _ast.Expr) and isinstance(first.value, _ast.Call) and isinstance(first.value.func, _ast.Name)
              and first.value.func.id == name and not first.value.args)
        check(f"r5L3 {f.name} 入口第一句就呼叫它", ok, _ast.unparse(first) if first else "沒有入口")
    check("r5L3 每一份一字不差", None not in segs.values() and len(set(segs.values())) == 1, str({k: (v or "")[:30] for k, v in segs.items()}))



def _r5sub_mono():
    """monorepo:repo 根底下 sub/ 是專案(sub/docs/t-knowledge 圖譜、sub/scripts/keep.py 與它的家、沒副檔名的 #! 腳本 sub/scripts/tool),
    旁邊 other/b.py 不屬於這個專案;都提交 → (repo 根, sub)。"""
    import os as _os
    import subprocess as _sp
    mono = Path(tempfile.mkdtemp(prefix="gctl-r5sub-"))
    sub = mono / "sub"
    kg = sub / "docs" / "t-knowledge" / "Systems"
    kg.mkdir(parents=True)
    (kg / "s.md").write_text("---\ntype: system\nstatus: doing\ncreated: 2026-09-18\n---\n# s\n\n說明。\n", encoding="utf-8")
    (kg / "keep家.md").write_text("---\ntype: system\nstatus: doing\ncreated: 2026-11-07\n---\n# keep 家\n管 `keep.py`。\n", encoding="utf-8")
    (sub / "scripts").mkdir()
    (sub / "scripts" / "keep.py").write_text("x = 1\n", encoding="utf-8")
    (sub / "scripts" / "tool").write_text("#!/bin/sh\necho 1\n", encoding="utf-8")
    _os.chmod(sub / "scripts" / "tool", 0o755)
    (mono / "other").mkdir()
    (mono / "other" / "b.py").write_text("b = 1\n", encoding="utf-8")
    for a in (["init", "-q"], ["add", "-A"], ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "base", "--no-verify"]):
        _sp.run(["git", "-C", str(mono), *a], capture_output=True)
    return mono, sub


def _r5sub_stop(sub, tmp, cmd):
    """在子目錄專案跑收工點名鉤子(走真鉤子入口;cwd 與 payload 的 cwd 都是 sub)→ 合併輸出。"""
    import json as _j
    import os as _os
    import subprocess as _sp
    tp = tmp / "t.jsonl"
    tp.write_text("\n".join(_j.dumps(r, ensure_ascii=False) for r in _turn(("Bash", {"command": cmd}))), encoding="utf-8")
    hook = Path(GRAPHCTL).resolve().parent / "hooks" / "claude" / "check-graph-sync.py"
    env = {k: v for k, v in _os.environ.items() if k not in ("GIT_CONFIG_PARAMETERS", "CLAUDE_PROJECT_DIR")}
    env.update(HOME=str(tmp), LUMOS_STOP_BLOCK_OFF="1", LUMOS_HOME=str(Path(GRAPHCTL).resolve().parents[1]))
    r = _sp.run([sys.executable, str(hook), "--budget", "40"], input=_j.dumps({"session_id": "r5sub" + cmd[:4], "transcript_path": str(tp),
                "cwd": str(sub), "hook_event_name": "Stop"}), capture_output=True, text=True, cwd=str(sub), env=env, timeout=120)
    return r.stdout + r.stderr


def t_r5sub_hook_e2e():
    """[r5 L1] 專案根是 repo 子目錄(monorepo)時收工點名鉤子端到端(代碼審 r5 邊界席 F1、通才席 F1):找改動回的是 repo 根相對路徑,
    鉤子要從 repo 根接,不能接在專案根上(原本接成 sub/sub/…)。①只改沒副檔名的 #! 腳本 → 點名它(原本認不出是程式、靜默);
    ②改程式也改了子目錄裡的筆記 → 認得筆記動過,不點名「知識筆記沒有跟著動」(原本誤點名)。"""
    print("t_r5sub_hook_e2e")
    import shutil as _sh
    mono, sub = _r5sub_mono()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-r5subh-"))
    try:
        (sub / "scripts" / "tool").write_text("#!/bin/sh\necho 2\n", encoding="utf-8")
        out = _r5sub_stop(sub, tmp, "echo 2 >> scripts/tool")
        check("r5L1 子目錄專案:沒副檔名的 #! 腳本改過 → 點名它(repo 根相對路徑)", "知識筆記沒有跟著動" in out and "sub/scripts/tool" in out, out[-400:])
        (sub / "scripts" / "keep.py").write_text("x = 2\n", encoding="utf-8")
        (sub / "docs" / "t-knowledge" / "Systems" / "s.md").write_text(
            "---\ntype: system\nstatus: doing\ncreated: 2026-09-18\n---\n# s\n\n改過。\n", encoding="utf-8")
        out = _r5sub_stop(sub, tmp, "echo x=2 > scripts/keep.py")
        check("r5L1 子目錄專案:筆記改過 → 認得筆記已動,不點名「知識筆記沒有跟著動」", "知識筆記沒有跟著動" not in out, out[-400:])
    finally:
        _sh.rmtree(mono, ignore_errors=True)
        _sh.rmtree(tmp, ignore_errors=True)


def t_r5sub_impact_cli():
    """[r5 L1] lumos impact --diff HEAD --sync-check --worktree-nofilter --json --repo <子目錄>(收工點名鉤子實際的呼叫形狀)回 rc0、
    算得出波及(改到的檔的家出現在結果裡)(代碼審 r5 正確性席 F2、通才席 F2:原本入口要求 --repo 底下有 .git,子目錄直接 rc2)。
    對照:不帶 --worktree-nofilter 的既有呼叫照舊要求 .git(行為不變)。"""
    print("t_r5sub_impact_cli")
    import shutil as _sh
    mono, sub = _r5sub_mono()
    try:
        (sub / "scripts" / "keep.py").write_text("x = 2\n", encoding="utf-8")
        r, d = _r3_impact_run(sub, "--worktree-nofilter")
        nodes = {x.get("node") for x in d.get("results", [])} | {x.get("node") for x in (d.get("sync") or {}).get("missing", [])}
        check("r5L1 --worktree-nofilter --repo 子目錄:rc0、算得出改到的檔的家", r.returncode == 0 and any("keep家" in (n or "") for n in nodes),
              f"rc={r.returncode} {sorted(n for n in nodes if n)} {r.stderr[-200:]}")
        r2, _d2 = _r3_impact_run(sub)
        check("r5L1 對照:不帶 --worktree-nofilter 的既有呼叫照舊(子目錄沒有 .git → rc2)", r2.returncode == 2, f"rc={r2.returncode}")
    finally:
        _sh.rmtree(mono, ignore_errors=True)


def _r6del_stop(sub, tmp, sid, block):
    """子目錄專案跑收工點名鉤子(真鉤子入口);block=True 時不關擋停(HOME 是新的,第一次 Stop 會擋)→ 合併輸出。"""
    import json as _j
    import os as _os
    import subprocess as _sp
    tp = tmp / "t.jsonl"
    tp.write_text("\n".join(_j.dumps(r, ensure_ascii=False) for r in _turn(("Bash", {"command": "rm -f x"}))), encoding="utf-8")
    hook = Path(GRAPHCTL).resolve().parent / "hooks" / "claude" / "check-graph-sync.py"
    env = {k: v for k, v in _os.environ.items() if k not in ("GIT_CONFIG_PARAMETERS", "CLAUDE_PROJECT_DIR", "LUMOS_STOP_BLOCK_OFF")}
    env.update(HOME=str(tmp), LUMOS_HOME=str(Path(GRAPHCTL).resolve().parents[1]))
    if not block:
        env["LUMOS_STOP_BLOCK_OFF"] = "1"
    r = _sp.run([sys.executable, str(hook), "--budget", "40"], input=_j.dumps({"session_id": sid, "transcript_path": str(tp),
                "cwd": str(sub), "hook_event_name": "Stop"}), capture_output=True, text=True, cwd=str(sub), env=env, timeout=120)
    return r.stdout + r.stderr


def _r6del_git(mono, *a):
    import subprocess as _sp
    _sp.run(["git", "-C", str(mono), "-c", "user.email=t@t", "-c", "user.name=t", *a], capture_output=True)


def t_r6del_sibling_e2e():
    """[r6 M1] 專案根是 repo 子目錄時,同 repo 兄弟目錄的改動不屬於這個專案(代碼審 r6 正確性、邊界、通才、合約四席 F1:
    被刪的檔原本只看副檔名或上次提交的首行,不判在不在專案底下)。走真鉤子入口:①兄弟目錄的刪除(.py 與沒副檔名的 #! 腳本)、
    修改、新增、改名 → 都不點名;②同時改 sub/scripts/keep.py、擋停打開 → 擋停清單只有 sub 的檔、不含 other/;③對照:專案裡
    被刪的 .py 與 #! 腳本照舊點名(暫存目錄在 macOS 經符號連結,git 回的根與專案根寫法不同,純字面比前綴會把它們漏掉)。"""
    print("t_r6del_sibling_e2e")
    import os as _os
    import shutil as _sh
    mono, sub = _r5sub_mono()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-r6del-"))
    try:
        for nm in ("tool", "m.py", "r.py"):
            (mono / "other" / nm).write_text("#!/bin/sh\necho 1\n" if nm == "tool" else "v = 1\n", encoding="utf-8")
        _os.chmod(mono / "other" / "tool", 0o755)
        _r6del_git(mono, "add", "-A")
        _r6del_git(mono, "commit", "-qm", "more", "--no-verify")
        (mono / "other" / "b.py").unlink()
        (mono / "other" / "tool").unlink()
        (mono / "other" / "m.py").write_text("v = 2\n", encoding="utf-8")
        (mono / "other" / "n.py").write_text("n = 1\n", encoding="utf-8")
        _r6del_git(mono, "mv", "other/r.py", "other/r2.py")
        out = _r6del_stop(sub, tmp, "r6del-a", block=False)
        check("r6M1 兄弟目錄的刪除、修改、新增、改名 → 都不點名", "other/" not in out and "知識筆記沒有跟著動" not in out, out[-400:])
        (sub / "scripts" / "keep.py").write_text("x = 2\n", encoding="utf-8")
        out = _r6del_stop(sub, tmp, "r6del-b", block=True)
        check("r6M1 同時改 sub/ 的檔、擋停打開 → 擋下且清單只有 sub 的檔", '"decision": "block"' in out and "sub/scripts/keep.py" in out
              and "other/" not in out, out[-400:])
        (sub / "scripts" / "keep.py").unlink()
        (sub / "scripts" / "tool").unlink()
        out = _r6del_stop(sub, tmp, "r6del-c", block=False)
        check("r6M1 對照:專案裡被刪的 .py 與 #! 腳本照舊點名", "sub/scripts/keep.py(已刪除)" in out and "sub/scripts/tool(已刪除)" in out
              and "other/" not in out, out[-400:])
    finally:
        _sh.rmtree(mono, ignore_errors=True)
        _sh.rmtree(tmp, ignore_errors=True)


def t_r6del_status_entries_scope():
    """[r6 M1] 收工點名鉤子的 _git_status_entries 是狀態表的唯一出口:專案根是 repo 子目錄時只回專案底下的條目
    (兄弟目錄的刪除、修改、新增、兩端都在外面的改名都不回);改名兩端任一端在專案內就留;路徑照舊從 repo 根算起;
    專案根就是 repo 根時全部照回(對照)。"""
    print("t_r6del_status_entries_scope")
    import shutil as _sh
    hm = _load_hook_mod("cgs_r6_scope", "check-graph-sync.py")
    mono, sub = _r5sub_mono()
    try:
        for nm in ("m.py", "r.py", "in.py"):
            (mono / "other" / nm).write_text("v = 1\n", encoding="utf-8")
        _r6del_git(mono, "add", "-A")
        _r6del_git(mono, "commit", "-qm", "more", "--no-verify")
        (mono / "other" / "b.py").unlink()
        (mono / "other" / "m.py").write_text("v = 2\n", encoding="utf-8")
        (mono / "other" / "n.py").write_text("n = 1\n", encoding="utf-8")
        _r6del_git(mono, "mv", "other/r.py", "other/r2.py")
        _r6del_git(mono, "mv", "other/in.py", "sub/scripts/in.py")
        _r6del_git(mono, "mv", "sub/scripts/tool", "other/tool")
        (sub / "scripts" / "keep.py").write_text("x = 2\n", encoding="utf-8")
        got = hm._git_status_entries(sub) or []
        paths = sorted(r for _c, r in got)
        check("r6M1 子目錄專案:只回專案內的條目與一端在專案內的改名", paths == ["other/tool", "sub/scripts/in.py", "sub/scripts/keep.py"], str(got))
        whole = sorted(r for _c, r in (hm._git_status_entries(mono) or []))
        check("r6M1 對照:專案根就是 repo 根時全部照回", {"other/b.py", "other/m.py", "other/n.py", "other/r2.py"} <= set(whole), str(whole))
    finally:
        _sh.rmtree(mono, ignore_errors=True)



_R6SH_HOOKS = ("scripts/hooks/pre-push", "scripts/hooks/pre-commit", "scripts/hooks/post-commit", "scripts/hooks/post-checkout")


def _r6sh_block(rel, begin, end):
    s = (Path(GRAPHCTL).resolve().parent.parent / rel).read_text(encoding="utf-8")
    return s[s.index(begin):s.index(end) + len(end)] if begin in s and end in s else None


def t_r6sh_path_attack():
    """[r6 M2] 四支 shell 掛鉤(pre-push、pre-commit、post-commit、post-checkout)在 PATH 有空項時不執行 repo 根的同名檔(代碼審 r6 資安席 F1:
    找 python 用 command -v,空項等於目前目錄、也就是 repo 根,實測執行了 repo 根的 python3.14;Python 入口 r5 已洗 PATH)。
    PATH=":/usr/bin:/bin",repo 根放可執行的 python3.14 與 git(都寫記號;git 記完轉給真的 git),用 /bin/bash 直接跑腳本
    (繞過第一行的 env bash:那一行在任何程式碼之前就被解析,屬環境層,見計劃天花板)。post-commit 不叫 python,驗的是它叫的 git。其餘都要走到找 python 那一步。"""
    print("t_r6sh_path_attack")
    import os as _os
    import shutil as _sh
    import subprocess as _sp
    src = Path(GRAPHCTL).resolve().parent.parent
    real_git = _sh.which("git")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-r6sh-"))
    try:
        root, mark = tmp / "r", tmp / "MARK"
        (root / "scripts" / "hooks").mkdir(parents=True)
        (root / "docs" / "t-knowledge" / "Systems").mkdir(parents=True)
        for rel in _R6SH_HOOKS:
            _sh.copy(src / rel, root / rel)
        (root / "scripts" / "lumos").write_text("import sys\nif 'python-path' in sys.argv:\n    print(sys.executable)\n" + _HOOK_API_FAKE,
                                                encoding="utf-8")
        (root / "docs" / "t-knowledge" / "Systems" / "s.md").write_text("# s\n", encoding="utf-8")
        (root / "a.py").write_text("x = 1\n", encoding="utf-8")
        g = ["-c", "user.email=t@t", "-c", "user.name=t"]
        _sp.run([real_git, "init", "-q", str(root)], capture_output=True)
        _sp.run([real_git, "-C", str(root), "add", "-A"], capture_output=True)
        _sp.run([real_git, "-C", str(root), *g, "commit", "-qm", "base", "--no-verify"], capture_output=True)
        (root / "a.py").write_text("x = 2\n", encoding="utf-8")
        _sp.run([real_git, "-C", str(root), *g, "commit", "-qam", "code", "--no-verify"], capture_output=True)
        (root / "a.py").write_text("x = 3\n", encoding="utf-8")
        _sp.run([real_git, "-C", str(root), "add", "a.py"], capture_output=True)
        (root / "python3.14").write_text(f"#!/bin/sh\necho \"py $*\" >> '{mark}'\nexit 1\n", encoding="utf-8")
        (root / "git").write_text(f"#!/bin/sh\necho \"git $*\" >> '{mark}'\nexec '{real_git}' \"$@\"\n", encoding="utf-8")
        for nm in ("python3.14", "git"):
            _os.chmod(root / nm, 0o755)
        env = {k: v for k, v in _os.environ.items() if not k.startswith(("LUMOS_", "GIT_"))}
        env.update(PATH=":/usr/bin:/bin", HOME=str(tmp), LUMOS_PYTHON_SEARCH_DIRS=str(Path(sys.executable).resolve().parent))
        head = _sp.run([real_git, "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        stdin = {"pre-push": f"refs/heads/main {head} refs/heads/main {'0' * 40}\n"}
        for rel in _R6SH_HOOKS:
            nm = rel.rsplit("/", 1)[1]
            mark.unlink(missing_ok=True)
            r = _sp.run(["/bin/bash", rel, *{"pre-push": ["origin", "url"], "post-checkout": ["0" * 40, head, "1"]}.get(nm, [])], input=stdin.get(nm, ""), cwd=str(root),
                        env=env, capture_output=True, text=True, timeout=120)
            got = mark.read_text(encoding="utf-8") if mark.exists() else ""
            check(f"r6M2 {nm}:PATH 有空項時不執行 repo 根的 python3.14 與 git", got == "", got[:300] + (r.stdout + r.stderr)[-200:])
    finally:
        _sh.rmtree(tmp, ignore_errors=True)


def t_r6sh_path_rules():
    """[r6 M2] shell 掛鉤洗 PATH 那段的規則(跟主程式 _clean_path_env 同一條):空項、.、相對項拿掉,絕對項照順序留(含空白的目錄照留);
    全被拿掉或沒設時退回 /usr/bin:/bin(空字串的 PATH 一樣等於目前目錄)。直接拿 pre-commit 裡那段跑。"""
    print("t_r6sh_path_rules")
    import os as _os
    import subprocess as _sp
    blk = _r6sh_block("scripts/hooks/pre-commit", "# ── path-clean begin", "# ── path-clean end ──")
    check("★前置★ r6M2 pre-commit 有洗 PATH 那段", blk is not None, "")
    for given, want in ((":/a:/b", "/a:/b"), ("/a:/b:", "/a:/b"), ("/a::/b", "/a:/b"), (".:/a", "/a"), ("bin:/a:../x:./y", "/a"),
                        ("/a b:/c", "/a b:/c"), ("/x*:/y", "/x*:/y"), ("", "/usr/bin:/bin"), (".", "/usr/bin:/bin"), (":", "/usr/bin:/bin"),
                        (None, None)):
        env = {"HOME": "/nonexistent"}
        if given is not None:
            env["PATH"] = given
        r = _sp.run(["/bin/bash", "-c", (blk or "") + '\nprintf "%s" "$PATH"'], env=env, capture_output=True, text=True, timeout=30)
        if want is None:   # 沒設 PATH 時 bash 自己補一份預設(macOS 的 /bin/bash 補的那份結尾帶 .),洗完只剩絕對項、不是空的
            ok = bool(r.stdout) and all(d.startswith("/") for d in r.stdout.split(":"))
        else:
            ok = r.stdout == want
        check(f"r6M2 PATH={given!r} → {want or '只剩絕對項'!r}", ok, repr(r.stdout) + r.stderr[-200:])


def t_r6sh_path_verbatim():
    """[r6 M2] 四支 shell 掛鉤的洗 PATH 段一字不差,而且是 set -u 之後第一段可執行的東西(在找 python、第一個裸名 git 之前)。"""
    print("t_r6sh_path_verbatim")
    blks = {}
    for rel in _R6SH_HOOKS:
        s = (Path(GRAPHCTL).resolve().parent.parent / rel).read_text(encoding="utf-8")
        blks[rel] = _r6sh_block(rel, "# ── path-clean begin", "# ── path-clean end ──")
        i = s.find("# ── path-clean begin")
        before = [ln for ln in s[:max(i, 0)].splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
        check(f"r6M2 {rel}:洗 PATH 段在 set -u 之後第一段", i > 0 and before == ["set -u"], str(before[-3:]))
        check(f"r6M2 {rel}:在第一個 git 之前", 0 < i < s.find("$(git "), "")
        py = s.find("# ── python-launcher begin")
        if rel.endswith("/post-commit"):      # 這支寫帳不叫 python,沒有那段
            check(f"r6M2 {rel}:沒有找 python 那段", py == -1 and "_lumos_any_python" not in s, py)
        else:
            check(f"r6M2 {rel}:在找 python 之前", 0 < i < py, (i, py))
    check("r6M2 三份一字不差", None not in blks.values() and len(set(blks.values())) == 1, str([k for k, v in blks.items() if v is None]))


def t_r6sh_launcher_relative():
    """[r6 M2 第二層] 找 python 那段(七份逐字複本,由 t_python_launcher_blocks_agree 盯一致)取到的不是絕對路徑就當找不到:
    PATH 沒洗(例如安裝腳本)、空項解到目前目錄的 python3.14 時,不回那支相對路徑、回失敗並說明原因。"""
    print("t_r6sh_launcher_relative")
    import os as _os
    import shutil as _sh
    import subprocess as _sp
    blk = _r6sh_block("scripts/hooks/pre-commit", "# ── python-launcher begin", "# ── python-launcher end ──")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-r6shl-"))
    try:
        (tmp / "python3.14").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        _os.chmod(tmp / "python3.14", 0o755)
        env = {"PATH": ":/usr/bin:/bin", "HOME": str(tmp), "LUMOS_PYTHON_SEARCH_DIRS": ""}
        code = (blk or "") + '\nif _lumos_any_python; then echo "OK=$_LUMOS_ANY_EXE"; else echo "NO=$_LUMOS_ANY_EXE"; printf "%s" "$_LUMOS_NO_PY_MSG"; fi'
        r = _sp.run(["/bin/bash", "-c", code], cwd=str(tmp), env=env, capture_output=True, text=True, timeout=30)
        check("r6M2 相對路徑的 python 當找不到、不回它", r.stdout.startswith("NO=\n") and "相對路徑" in r.stdout, repr(r.stdout[:300]))
        env["PATH"] = "/usr/bin:/bin"
        env["LUMOS_PYTHON_SEARCH_DIRS"] = str(Path(sys.executable).resolve().parent)
        r = _sp.run(["/bin/bash", "-c", code], cwd=str(tmp), env=env, capture_output=True, text=True, timeout=30)
        check("r6M2 對照:乾淨 PATH 照找得到絕對路徑的 python", r.stdout.startswith("OK=/"), repr(r.stdout[:300]))
    finally:
        _sh.rmtree(tmp, ignore_errors=True)

def t_r5imp_fifo_guard():
    """[r5 L4] 影響分析 --worktree-nofilter 遇到已追蹤的檔被換成 FIFO 不開它(S_ISREG 守衛;代碼審 r5 合約席 F1:拿掉守衛全綠、實測卡死):
    .py 換成 FIFO、簿記目錄裡沒副檔名的檔換成 FIFO(要看首行的那條)→ 都退回只用路徑、整次不卡。在子程序跑、30 秒逾時保護,
    改壞時測試紅、不會卡住整套。"""
    print("t_r5imp_fifo_guard")
    import json as _j
    import os as _os
    import shutil as _sh
    import subprocess as _sp
    root = _r3_impact_repo()
    try:
        d = root / "governance" / "eval" / "results"
        d.mkdir(parents=True)
        (d / "pipe").write_text("#!/bin/sh\n", encoding="utf-8")
        (root / "scripts" / "f.py").write_text("f = 1\n", encoding="utf-8")
        _r4imp_commit(root, "fifo")
        for q in (root / "scripts" / "f.py", d / "pipe"):
            q.unlink()
            _os.mkfifo(q)
        (root / "scripts" / "keep.py").write_text("x = 2\n", encoding="utf-8")
        code = ("import json, sys\nfrom importlib.machinery import SourceFileLoader\nimport importlib.util as U\n"
                "spec = U.spec_from_file_location('lng', sys.argv[1], loader=SourceFileLoader('lng', sys.argv[1]))\n"
                "m = U.module_from_spec(spec); spec.loader.exec_module(m)\n"
                "got = m._impact_wt_nofilter(sys.argv[2])\n"
                "print(json.dumps(None if got is None else {'fallback': got[3], 'texts': got[2]}))\n")
        try:
            r = _sp.run([sys.executable, "-c", code, GRAPHCTL, str(root)], capture_output=True, text=True, timeout=30)
            got = _j.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else None
            hung = False
        except _sp.TimeoutExpired:
            got, hung = None, True
        check("r5L4 FIFO 不開、整次不卡(30 秒內回來)", not hung and got is not None, "逾時" if hung else str(got))
        fb = set((got or {}).get("fallback") or [])
        check("r5L4 換成 FIFO 的 .py 與簿記目錄的檔都退回只用路徑", {"scripts/f.py", "governance/eval/results/pipe"} <= fb, str(sorted(fb)))
        check("r5L4 其他檔照算(對照)", (got or {}).get("texts", {}).get("scripts/keep.py") not in (None, "scripts/keep.py"), str(got))
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_r5imp_cr_name():
    """[r5 L4] 影響分析 --worktree-nofilter:檔名結尾是 CR 的已追蹤程式碼檔改過 → 那一支只用路徑、列進只用路徑(批次讀取一行一個路徑,
    結尾的 CR 會被當行尾吃掉、讀成別的檔),其他檔照算(代碼審 r5 合約席 F2:只測了含換行的那一半)。"""
    print("t_r5imp_cr_name")
    import shutil as _sh
    m = _lng_module()
    root = _r3_impact_repo()
    try:
        cr = "scripts/cr\r"
        (root / cr).write_text("n = 1\n", encoding="utf-8")
        _r4imp_commit(root, "cr")
        (root / cr).write_text("n = 2\n", encoding="utf-8")
        (root / "scripts" / "keep.py").write_text("x = 2\n", encoding="utf-8")
        check("★前置★ r5L4 結尾 CR 的檔算程式碼(會進讀內容那段)", m._impact_diff_seed_ok(cr, "100644", None), "")
        got = m._impact_wt_nofilter(root)
        check("r5L4 結尾 CR 的檔只用路徑、列進只用路徑", got is not None and cr in got[3] and got[2].get(cr) == cr, repr(got and (got[2], got[3])))
        check("r5L4 其他檔照算", got is not None and got[2].get("scripts/keep.py") not in (None, "scripts/keep.py"), repr(got and got[2]))
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_r5imp_deleted_exec_mode():
    """[r5 L4] 已刪除的檔的模式取 HEAD 的:簿記目錄裡 100755、沒有 #!、沒副檔名的檔刪掉 → 模式是 100755、算程式(100755 不看首行),
    跟 git diff 那條同判(代碼審 r5 合約席 F3:原測試兩支都是 100644,把取 HEAD 換成寫死 100644 照綠)。"""
    print("t_r5imp_deleted_exec_mode")
    import os as _os
    import shutil as _sh
    m = _lng_module()
    root = _r3_impact_repo()
    try:
        d = root / "governance" / "eval" / "results"
        d.mkdir(parents=True)
        (d / "runme").write_text("plain words\n", encoding="utf-8")
        _os.chmod(d / "runme", 0o755)
        _r4imp_commit(root, "exec")
        (d / "runme").unlink()
        p = "governance/eval/results/runme"
        got = m._impact_wt_nofilter(root)
        mode = (got[1] if got else {}).get(p)
        check("r5L4 刪除的 100755 檔:模式取 HEAD 的 100755、不看首行", mode == ("100755", None), str(mode))
        check("r5L4 刪除的 100755 檔算程式", mode is not None and m._impact_diff_seed_ok(p, *mode), str(mode))
        old = m._impact_diff_modes(root, [p], "HEAD")
        check("r5L4 跟 git diff 那條同判", old.get(p) == mode, f"{old} vs {mode}")
    finally:
        _sh.rmtree(root, ignore_errors=True)



def t_r5query_plus_first():
    """[r5 L5] 影響分析 --worktree-nofilter 的改動行:新版多出來的(+)排在前面、舊版多出來的(-)排在後面,查詢文字截在 4000 字時
    先截掉的是被刪的舊行(代碼審 r5 合約席 F4、通才席 F3:原本 - 在前,刪掉 120 行再加 DANGER_NEW,新增的那行被截掉)。
    也驗 _impact_line_delta 本身的順序。"""
    print("t_r5query_plus_first")
    import shutil as _sh
    m = _lng_module()
    d = m._impact_line_delta(b"a\nb\n", b"a\nc\n")
    check("r5L5 _impact_line_delta:+ 行在前、- 行在後", d == ["+c", "-b"], str(d))
    root = _r3_impact_repo()
    try:
        (root / "scripts" / "big.py").write_text("".join(f"old_line_{i:04d} = '{'z' * 30}'\n" for i in range(120)), encoding="utf-8")
        _r4imp_commit(root, "big")
        (root / "scripts" / "big.py").write_text("DANGER_NEW = 1\nDANGER_NEW2 = 2\n", encoding="utf-8")
        got = m._impact_wt_nofilter(root)
        q = (got[2] if got else {}).get("scripts/big.py", "")
        check("★前置★ r5L5 刪掉的舊行超過 4000 字(會截)", len(q) == 4000, str(len(q)))
        check("r5L5 新增的行沒被截掉", "DANGER_NEW = 1" in q and "DANGER_NEW2 = 2" in q, q[:120])
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_r5query_stop_early():
    """[r5 L5] _impact_hunk_query 邊累積邊停:湊滿 4000 字就不再往下拿行(代碼審 r5 通才席 F3:原本先把全部改動行接起來再切)。
    餵一個拿超過需要的行數就丟例外的產生器 → 照樣回 4000 字;結果跟「全部接起來再切 4000 字」一樣。"""
    print("t_r5query_stop_early")
    m = _lng_module()

    def lines():
        for i in range(10000):
            if i > 2000:
                raise AssertionError("讀太多行")
            yield "+" + "y" * 10
    try:
        q = m._impact_hunk_query(lines())
        err = None
    except AssertionError as ex:
        q, err = "", ex
    check("r5L5 湊滿 4000 字就停,不把全部行讀完", err is None and len(q) == 4000, str(err))
    sample = ["--- a/x", "+++ b/x", "-old ", "+ new", " ctx"] + ["+" + "w" * 37] * 300 + ["-tail"]
    want = " ".join(ln[1:].strip() for ln in sample if ln[:1] in "+-" and not ln.startswith(("+++", "---")))[:4000]
    check("r5L5 結果跟全部接起來再切一樣", m._impact_hunk_query(sample) == want, "")
    short = ["+a", "-b"]
    check("r5L5 不滿 4000 字原樣接", m._impact_hunk_query(short) == "a b", m._impact_hunk_query(short))


def t_r5query_help_text():
    """[r5 L5] impact --worktree-nofilter 的說明文字照現況寫(數行次數相減),不再寫 difflib(代碼審 r5 合約席 F4)。"""
    print("t_r5query_help_text")
    import subprocess as _sp
    r = _sp.run([sys.executable, GRAPHCTL, "impact", "--help"], capture_output=True, text=True, timeout=60)
    i = r.stdout.rfind("--worktree-nofilter")         # 最後一次出現是選項說明(前面是用法行)
    seg = " ".join(r.stdout[i:i + 600].split()) if i >= 0 else ""
    check("r5L5 說明文字不寫 difflib、寫數行次數相減", seg and "difflib" not in seg and "次數" in seg, seg[:200])



def t_r5arch_no_run_rebind():
    """[r5 L6] _wt_changed_nofilter(主程式與收工點名鉤子兩份)不在函式裡重綁參數 run(代碼審 r5 架構對齊席 F2:原本中途用巢狀 def run 蓋掉,
    同一個名字前後指向兩種函式);在 repo 根跑的那支叫 in_top,取根那兩次以外的 git 指令都經它。"""
    print("t_r5arch_no_run_rebind")
    import ast as _ast
    base = Path(GRAPHCTL).resolve().parent
    for f in (base / "lumos", base / "hooks" / "claude" / "check-graph-sync.py"):
        src = f.read_text(encoding="utf-8")
        fn = next((n for n in _ast.parse(src).body if isinstance(n, _ast.FunctionDef) and n.name == "_wt_changed_nofilter"), None)
        rebind = [n.lineno for n in _ast.walk(fn) if (isinstance(n, (_ast.FunctionDef, _ast.Lambda)) and getattr(n, "name", None) == "run")
                  or (isinstance(n, _ast.Name) and n.id == "run" and isinstance(n.ctx, _ast.Store))] if fn else ["沒找到"]
        check(f"r5L6 {f.name}:_wt_changed_nofilter 不重綁 run", not rebind, str(rebind))
        direct = [n.lineno for n in _ast.walk(fn) if isinstance(n, _ast.Call) and isinstance(n.func, _ast.Name) and n.func.id == "run"] if fn else []
        check(f"r5L6 {f.name}:直接呼叫 run 的只有 in_top 裡那一次", len(direct) == 1, str(direct))
