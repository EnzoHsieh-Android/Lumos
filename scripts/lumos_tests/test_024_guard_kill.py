# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_024_guard_kill:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


def t_canary_record_persist():
    """[S1] record 落盤自驗:印絕對路徑/token 讀回相符/readback 失敗 rc2 不印 ✓。"""
    import json as _json
    v = mkvault()
    log = v.parent / ".canary-log.jsonl"
    r = run(v, "canary", "record", "caught", "--report", _sevrep(v.parent), "--severity", "clean", "--loop", "L1", "--auditor", "sonnet")
    check("record rc0", r.returncode == 0, r.stderr)
    check("輸出含 log 絕對路徑", str(log) in r.stdout, r.stdout)
    tok = [w for w in r.stdout.split() if w.startswith("CANARY-")][0].rstrip(":")
    rows = [_json.loads(l) for l in log.read_text(encoding="utf-8").splitlines() if l.strip()]
    check("token 落盤且相符", any(x.get("token") == tok for x in rows), rows)
    r = run(v, "canary", "record", "caught", "--report", _sevrep(v.parent), "--loop", "L1")
    check("--auditor 未給時無 auditor 段", "auditor=" not in r.stdout, r.stdout)
    # 2b. readback 失敗誘發:log 指向 /dev/null(append 成功、讀回恆空)
    log.unlink()
    log.symlink_to("/dev/null")
    r = run(v, "canary", "record", "missed", "--report", _sevrep(v.parent), "--severity", "clean", "--loop", "L1", "--auditor", "x")
    check("readback 失敗 rc2", r.returncode == 2, f"rc={r.returncode} {r.stdout}")
    check("readback 失敗訊息", "落盤自驗失敗" in r.stderr, r.stderr)
    check("readback 失敗不印 ✓", "✓" not in r.stdout, r.stdout)


def t_canary_second():
    """[S2] 第二判者:自身 token/ref/gov 可見/不進 gate/參數守衛。"""
    import json as _json
    v = mkvault()
    log = v.parent / ".canary-log.jsonl"
    r = run(v, "canary", "record", "caught", "--loop", "L2", "--round", "r1",
            "--auditor", "sonnet", "--severity", "minor", "--findings", "0",
            "--capture-counts", "1", "--report", _sevrep(v.parent))
    tok = [w for w in r.stdout.split() if w.startswith("CANARY-")][0].rstrip(":")
    base_status = run(v, "loop", "status", "L2", "--gate", "--panel", "--min-seats", "1")
    r = run(v, "canary", "second", "--id", tok, "--verdict", "agree",
            "--auditor", "opus", "--note", "覆核同意")
    check("second rc0", r.returncode == 0, f"{r.returncode} {r.stderr}")
    rows = [_json.loads(l) for l in log.read_text(encoding="utf-8").splitlines() if l.strip()]
    sec = [x for x in rows if x.get("kind") == "second"]
    check("second 一次寫一行(單源不雙寫)", len(sec) == 1, sec)
    check("second 帶自身 token 且 != ref", sec[0].get("token", "").startswith("CANARY-")
          and sec[0]["token"] != tok and sec[0].get("ref") == tok, sec[0])
    check("second note 落盤", sec[0].get("note") == "覆核同意", sec[0])
    check("second 成功行印自身 token", sec[0]["token"] in r.stdout, r.stdout)
    after = run(v, "loop", "status", "L2", "--gate", "--panel", "--min-seats", "1")
    check("second 不影響 gate(輸出+rc 逐字節同)",
          after.stdout == base_status.stdout and after.returncode == base_status.returncode,
          f"{after.returncode}/{base_status.returncode}")
    # 多筆 second 不被 gov dedup 吞 + verdict 可見
    run(v, "canary", "second", "--id", tok, "--verdict", "overturn", "--auditor", "codex")
    g = run(v, "gov")
    check("gov 見得到 second 且不吞(2 筆)", g.stdout.count("second") >= 2, g.stdout[-400:])
    check("gov 見得到 verdict", "overturn" in g.stdout and "agree" in g.stdout, g.stdout[-400:])
    # 守衛
    r = run(v, "canary", "second", "--id", "CANARY-nope", "--verdict", "agree", "--auditor", "x")
    check("second --id 不存在 rc2", r.returncode == 2, str(r.returncode))
    r = run(v, "canary", "second", "--id", tok, "--verdict", "maybe", "--auditor", "x")
    check("second verdict 亂值 rc2", r.returncode == 2, str(r.returncode))
    r = run(v, "canary", "second", "--id", tok, "--verdict", "agree")
    check("second 缺 --auditor rc2", r.returncode == 2, str(r.returncode))
    # second 不得同人自覆核(分權核心;終審 Codex 抓到)
    r0 = run(v, "canary", "record", "caught", "--report", _sevrep(v.parent), "--severity", "clean", "--loop", "L3", "--auditor", "opus")
    tok3 = [w for w in r0.stdout.split() if w.startswith("CANARY-")][0].rstrip(":")
    r = run(v, "canary", "second", "--id", tok3, "--verdict", "agree", "--auditor", "opus")
    check("second 同判者自覆核 rc2", r.returncode == 2 and "分權" in r.stderr,
          f"{r.returncode} {r.stderr[:120]}")
    r = run(v, "canary", "second", "--id", tok3, "--verdict", "agree", "--auditor", "codex")
    check("second 不同判者放行", r.returncode == 0, r.stderr)
    # second 走同一自驗 helper 的證據:壞行(半截多位元組)不炸、仍能寫入並讀回
    with open(log, "ab") as fh:
        fh.write(b'{"kind":"record","token":"CANARY-broken","note":"\xe4\xb8')
        fh.write(b"\n")
    r = run(v, "canary", "second", "--id", tok3, "--verdict", "overturn", "--auditor", "qwen")
    check("second 對壞行容錯不炸(rc0)", r.returncode == 0, f"{r.returncode} {r.stderr[:150]}")


def _mk_attr_env(runner_body, method="TestLimitFive"):
    """合成 kill 環境但 run_cmd 指向可控輸出的假 runner(歸因測試用)。"""
    import subprocess as sp
    root, v = _mk_kill_env()
    (root / "fake_runner.py").write_text(runner_body, encoding="utf-8")
    (root / ".lumos" / "config.json").write_text(
        '{"test": {"run_cmd": "python3 fake_runner.py"}}', encoding="utf-8")
    sp.run(["git", "-C", str(root), "add", "-A"], capture_output=True)
    sp.run(["git", "-C", str(root), "commit", "-qm", "fake"], capture_output=True)
    return root, v


def t_guard_kill_rc_precedence():
    """[合約] rc 優先序三格窮盡 + 混批次優先(審計打回:原綁定只覆蓋 1/3 格)。"""
    import subprocess as sp, os, json as _json
    def lum(root, v, *a):
        e = dict(os.environ); e["LUMOS_KILL_TIMEOUT_FLOOR"] = "5"
        return sp.run([sys.executable, GRAPHCTL, "--vault", str(v), *a],
                      capture_output=True, text=True, cwd=root, env=e)
    # survived → rc1
    root, v = _mk_attr_env("print('ok')\n")   # 永遠綠=殺不掉
    lum(root, v, "guard", "kill-add", "Systems/Limit", "上限恆為5",
        "--file", "prod.py", "--old", "LIMIT = 5", "--new", "LIMIT = 99")
    r = lum(root, v, "guard", "kill", "Systems/Limit")
    check("rc格1 survived→rc1", r.returncode == 1, f"{r.returncode} {r.stdout}")
    # drifted → rc2
    root, v = _mk_attr_env("import prod, sys\nsys.exit(0 if prod.LIMIT == 5 else 1)\n")
    lum(root, v, "guard", "kill-add", "Systems/Limit", "上限恆為5",
        "--file", "prod.py", "--old", "NOT_THERE", "--new", "X")
    r = lum(root, v, "guard", "kill", "Systems/Limit")
    check("rc格2 drifted→rc2", r.returncode == 2, f"{r.returncode} {r.stdout}")
    # 混批次:survived + drifted 同批 → survived 優先 rc1
    root, v = _mk_attr_env("print('ok')\n")
    lum(root, v, "guard", "kill-add", "Systems/Limit", "上限恆為5",
        "--file", "prod.py", "--old", "LIMIT = 5", "--new", "LIMIT = 99")
    lum(root, v, "guard", "kill-add", "Systems/Limit", "上限恆為5",
        "--file", "prod.py", "--old", "NOT_THERE", "--new", "X")
    r = lum(root, v, "guard", "kill", "Systems/Limit")
    check("rc優先序 survived勝drifted→rc1", r.returncode == 1, f"{r.returncode} {r.stdout}")
    # 弱證據不放行執行錯誤:timeout + drifted 同批 → rc2
    root, v = _mk_attr_env("import prod, time\nif prod.LIMIT != 5:\n    time.sleep(60)\nprint('ok')\n")
    lum(root, v, "guard", "kill-add", "Systems/Limit", "上限恆為5",
        "--file", "prod.py", "--old", "LIMIT = 5", "--new", "LIMIT = 99")
    lum(root, v, "guard", "kill-add", "Systems/Limit", "上限恆為5",
        "--file", "prod.py", "--old", "NOT_THERE", "--new", "X")
    r = lum(root, v, "guard", "kill", "Systems/Limit")
    check("rc優先序 弱證據不蓋過drifted→rc2", r.returncode == 2, f"{r.returncode} {r.stdout}")


def t_guard_kill_json_purity():
    """[合約] --json 成功路徑 stdout 恰一行純 JSON:dirty repo/多平台 legacy 警告兩情境。"""
    import subprocess as sp, os, json as _json
    def lum(root, v, *a):
        e = dict(os.environ); e["LUMOS_KILL_TIMEOUT_FLOOR"] = "5"
        return sp.run([sys.executable, GRAPHCTL, "--vault", str(v), *a],
                      capture_output=True, text=True, cwd=root, env=e)
    def one_line(r, label):
        lines = [l for l in r.stdout.splitlines() if l.strip()]
        check(f"{label} stdout 恰一行", len(lines) == 1, r.stdout[:300])
        if len(lines) == 1:
            check(f"{label} 該行合法 JSON", bool(_json.loads(lines[0])), lines[0][:120])
    # 情境1:dirty worktree
    root, v = _mk_attr_env("import prod, sys\nsys.exit(0 if prod.LIMIT == 5 else 1)\n")
    lum(root, v, "guard", "kill-add", "Systems/Limit", "上限恆為5",
        "--file", "prod.py", "--old", "LIMIT = 5", "--new", "LIMIT = 99")
    (root / "dirty.txt").write_text("x", encoding="utf-8")
    one_line(lum(root, v, "guard", "kill", "Systems/Limit", "--json"), "dirty")
    # 情境2:多平台 config 同時留 legacy test.run_cmd(審計打回的漏網分支)
    root, v = _mk_attr_env("import prod, sys\nsys.exit(0 if prod.LIMIT == 5 else 1)\n")
    (root / ".lumos" / "config.json").write_text(_json.dumps({
        "test": {"run_cmd": "python3 fake_runner.py"},
        "platforms": {"py": {"run_cmd": "python3 fake_runner.py", "profile": "python"}}},
        ensure_ascii=False), encoding="utf-8")
    sp.run(["git", "-C", str(root), "add", "-A"], capture_output=True)
    sp.run(["git", "-C", str(root), "commit", "-qm", "mp"], capture_output=True)
    lum(root, v, "guard", "kill-add", "Systems/Limit", "上限恆為5",
        "--file", "prod.py", "--old", "LIMIT = 5", "--new", "LIMIT = 99", "--platform", "py")
    one_line(lum(root, v, "guard", "kill", "Systems/Limit", "--json"), "multiplatform-legacy")
    # 情境3:--keep-worktree 現場保留訊息(複審指出的第三個 gate 點)
    one_line(lum(root, v, "guard", "kill", "Systems/Limit", "--json", "--keep-worktree"),
             "keep-worktree")


def t_kill_run_tree_freezes_between_rounds():
    """收子孫時邊列邊長出來的也要收到:每列到新的就先停住、再列一次,到沒有新的為止。
    程序表用假的三份(第二次列才看得到孫程序、第三次沒有新的),時間差才每次都重現。翻紅:只列一輪、不停住 → 各自紅。"""
    import signal
    m = _load_lumos_module()
    tables, sent = ["  71 70\n  99 1\n", "  71 70\n  72 71\n  99 1\n", "  71 70\n  72 71\n  99 1\n"], []
    got, real_run, real_kill = [], subprocess.run, os.kill
    subprocess.run = lambda *a, **k: subprocess.CompletedProcess(a, 0, tables.pop(0), "")
    os.kill = lambda pid, sig: sent.append((pid, sig))
    try:
        m._kill_freeze_tree(70, got)
    finally:
        subprocess.run, os.kill = real_run, real_kill
    check("第二次列才出現的孫程序也在清單裡、不相干的不在", got == [71, 72], got)
    check("自己與每一支子孫都先停住,各停一次", sent == [(p, signal.SIGSTOP) for p in (70, 71, 72)], sent)


def t_kill_run_tree_interrupted_still_kills():
    """收子孫收到一半又來一次 Ctrl-C(第二次列程序表時):已經停住的那幾支照樣殺掉再往上丟,不留停在暫停狀態、沒人收的程序。
    翻紅:停住與動手殺之間沒有保底、只殺自己不殺已經列到的子孫 → 各自紅。"""
    import signal
    m = _load_lumos_module()
    sent, calls = [], []

    def ps(*a, **k):
        calls.append(a)
        if len(calls) > 1:
            raise KeyboardInterrupt
        return subprocess.CompletedProcess(a, 0, "  71 70\n", "")
    proc = type("P", (), {"pid": 70, "_lumos_tree": True, "kill": lambda self: sent.append(("kill", 70))})()
    real = subprocess.run, os.kill, os.killpg
    subprocess.run, os.kill = ps, lambda pid, sig: sent.append((pid, sig))
    os.killpg = lambda pid, sig: sent.append(("group", pid, sig))
    try:
        m._kill_proc_group(proc)
        got = "沒有往上丟"
    except KeyboardInterrupt:
        got = "往上丟"
    finally:
        subprocess.run, os.kill, os.killpg = real
    check("★前置★ 真的停住了子程序、第二次列時被打斷", (71, signal.SIGSTOP) in sent and len(calls) == 2, (sent, calls))
    check("被打斷也殺:自己那一組與已經停住的子程序都收到強制結束,打斷照樣往上丟",
          got == "往上丟" and ("group", 70, signal.SIGKILL) in sent and (71, signal.SIGKILL) in sent, (got, sent))


def t_kill_run_tree_kills_other_groups():
    """整專案檢查命令逾時或中斷:另開程序群組的子孫(Xcode 的編譯程序各自一組)也一起收掉;別的呼叫端照舊只收自己那一組。
    翻紅:只殺程序群組、先殺再列子孫、tree 沒從整專案檢查那邊傳進來 → 各自紅。"""
    import shlex
    import time
    m = _load_lumos_module()
    work = Path(tempfile.mkdtemp(prefix="gctl-kt-"))
    (work / "leaf.py").write_text("import os,sys,time\nopen(sys.argv[1],'w').write(str(os.getpid()))\ntime.sleep(60)\n", encoding="utf-8")
    (work / "mid.py").write_text("import subprocess,sys,time\nfor i in (1, 2):\n    subprocess.Popen([sys.executable, sys.argv[1], sys.argv[2] + str(i)], start_new_session=True)\ntime.sleep(60)\n", encoding="utf-8")
    (work / "top.py").write_text("import subprocess,sys\nsubprocess.Popen([sys.executable, *sys.argv[1:]], start_new_session=True).wait()\n", encoding="utf-8")

    def pids(tag):
        return [int(p.read_text()) for p in sorted(work.glob(tag + "[12]")) if p.read_text()]

    def alive(ps):
        end = time.time() + 5
        left = ps
        while left and time.time() < end:
            left = [p for p in left if subprocess.run(["ps", "-o", "stat=", "-p", str(p)], capture_output=True, text=True).stdout.strip()[:1] not in ("", "Z")]
            time.sleep(0.1)
        return left

    def cmd(tag):
        return " ".join(shlex.quote(str(x)) for x in (sys.executable, work / "top.py", work / "mid.py", work / "leaf.py", work / tag))
    left = []
    try:
        to = m._kill_run(cmd("a"), str(work), 4, tree=True)[3]
        ps = pids("a")
        check("★前置★ 兩支另開群組的孫程序真的跑起來、命令真的逾時", to is True and len(ps) == 2, (to, ps))
        left = alive(ps)
        check("逾時:孫程序都收掉", left == [], left)
        out = {"undone": [], "ran": []}
        job = {"cmd": cmd("b"), "ext": "swift", "scan": set(), "dead": False, "sides": {}}
        m._lint_project_run_one(job, str(work), str(work), "head", {}, out, time.monotonic() + 4)
        ps = pids("b")
        check("★前置★ 整專案檢查命令逾時、孫程序跑起來過", len(ps) == 2 and any("逾時" in str(u) for u in out["undone"]), (ps, out))
        left += alive(ps)
        check("整專案檢查命令逾時:孫程序都收掉", left == [], left)
        m._kill_run(cmd("c"), str(work), 4)
        ps = pids("c")
        stay = [p for p in ps if subprocess.run(["ps", "-o", "stat=", "-p", str(p)], capture_output=True, text=True).stdout.strip()]
        check("別的呼叫端不變:只收自己那一組", len(ps) == 2 and stay == ps, (ps, stay))
        left += ps
    finally:
        for p in left:
            try:
                os.kill(p, 9)
            except OSError:
                pass


def t_kill_run_disables_gradle_watch():
    """[S1][S2] _kill_run 預設在 JAVA_OPTS 與 GRADLE_OPTS 後面接關監看;nowatch=False 時兩個變數照環境原值(殺傷力驗證Gradle沿用舊編譯_計劃)。"""
    m = _load_lumos_module()
    import os, tempfile, shutil
    flag = "-Dorg.gradle.vfs.watch=false"
    d = Path(tempfile.mkdtemp(prefix="gctl-nowatch-"))
    try:
        _t_kill_run_disables_gradle_watch_body(m, d, flag, os)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def _t_kill_run_disables_gradle_watch_body(m, d, flag, os):
    cmd = 'printf "%s|%s" "$GRADLE_OPTS" "$JAVA_OPTS" > out.txt'

    def run(env, **kw):
        saved = {k: os.environ.get(k) for k in ("GRADLE_OPTS", "JAVA_OPTS")}
        try:
            for k in saved:
                os.environ.pop(k, None)
            os.environ.update(env)
            m._kill_run(cmd, d, 30, **kw)
        finally:
            for k, val in saved.items():
                if val is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = val
        return (d / "out.txt").read_text()

    check("S1 環境沒有兩個變數 → 兩個都恰好是關監看", run({}) == f"{flag}|{flag}", run({}))
    got = run({"GRADLE_OPTS": "   ", "JAVA_OPTS": ""})
    check("S1 原值只有空白或空字串 → 只放關監看、前面沒空白", got == f"{flag}|{flag}", got)
    got = run({"GRADLE_OPTS": "-Xmx1g", "JAVA_OPTS": "-Xss1m"}, nowatch=False)
    check("S1 nowatch=False → 兩個變數照原值", got == "-Xmx1g|-Xss1m", got)
    got = run({"GRADLE_OPTS": "-Xmx1g"})
    check("S2 原值 -Xmx1g → 原值接空白接關監看", got == f"-Xmx1g {flag}|{flag}", got)
    got = run({"GRADLE_OPTS": "-Xmx1g"}, extra_env={"GRADLE_OPTS": "-Xmx2g"})
    check("S2 呼叫端額外給的值取代環境原值再接上", got == f"-Xmx2g {flag}|{flag}", got)
    got = run({"GRADLE_OPTS": "-Xmx1g"}, extra_env={"GRADLE_OPTS": None})
    check("S2 呼叫端額外給 None → 當成原值沒有", got == f"{flag}|{flag}", got)
    check("S1 呼叫後父程序環境不被改", os.environ.get("GRADLE_OPTS") != f"-Xmx1g {flag}")


def t_kill_nowatch_only_kill_sites():
    """[S3] 殺傷力驗證基準與壞法那次都關監看;合約測試閘(一般與 C# 兩條)、專案層程式檢查、冒煙探針明講不關;替身不收新參數也不炸。"""
    m = _load_lumos_module()
    import shutil, tempfile
    tmps = []
    try:
        _t_kill_nowatch_only_kill_sites_body(m, tmps, tempfile)
    finally:
        for t in tmps:
            shutil.rmtree(t, ignore_errors=True)


def _t_kill_nowatch_only_kill_sites_body(m, tmps, tempfile):
    import subprocess as sp, os, ast as _ast
    log = Path(tempfile.mkdtemp(prefix="gctl-nowatch-log-")) / "env.log"
    tmps.append(log.parent)
    body = ("import os, sys, prod\n"
            f"open({str(log)!r}, 'a').write(os.environ.get('GRADLE_OPTS', '') + '|' + os.environ.get('JAVA_OPTS', '') + '\\n')\n"
            "sys.exit(0 if prod.LIMIT == 5 else 1)\n")
    root, v = _mk_attr_env(body)
    tmps.append(root)
    e = dict(os.environ); e["LUMOS_KILL_TIMEOUT_FLOOR"] = "5"
    e.pop("GRADLE_OPTS", None); e.pop("JAVA_OPTS", None)
    sp.run([sys.executable, GRAPHCTL, "--vault", str(v), "guard", "kill-add", "Systems/Limit", "上限恆為5",
            "--file", "prod.py", "--old", "LIMIT = 5", "--new", "LIMIT = 99"], capture_output=True, text=True, cwd=root, env=e)
    r = sp.run([sys.executable, GRAPHCTL, "--vault", str(v), "guard", "kill", "Systems/Limit", "--json"],
               capture_output=True, text=True, cwd=root, env=e)
    lines = log.read_text().splitlines() if log.exists() else []
    check("S3 guard kill 基準與壞法兩次都跑到", len(lines) >= 2, f"{r.returncode} {lines} {r.stdout[-200:]}")
    check("S3 每一次兩個變數都含關監看", bool(lines) and all(l.count("vfs.watch=false") == 2 for l in lines), lines)

    # 冒煙探針打真的 _kill_run:測試指令把 GRADLE_OPTS 寫進檔,寫下的值不含 vfs.watch
    pr = Path(tempfile.mkdtemp(prefix="gctl-nowatch-probe-"))
    tmps.append(pr)
    saved = os.environ.get("GRADLE_OPTS")
    os.environ["GRADLE_OPTS"] = "-Xmx1g"
    try:
        m._bound_tests_filter_probe(pr, 'printf "%s" "$GRADLE_OPTS" > probe.txt; exit 1 # {method}', timeout=30)
    finally:
        if saved is None:
            os.environ.pop("GRADLE_OPTS", None)
        else:
            os.environ["GRADLE_OPTS"] = saved
    got = (pr / "probe.txt").read_text() if (pr / "probe.txt").exists() else "<沒跑>"
    check("S3 冒煙探針不關監看", got == "-Xmx1g", got)

    # _cs_trx_run:吃預設時不把 nowatch 傳給替身;合約測試閘傳 False 時原樣轉傳
    orig = m._kill_run
    seen = []

    def bare_kr(cmd, cwd, timeout, keep_re=None, extra_env=None):
        return 0, "", 0.0, False

    def spy_kr(cmd, cwd, timeout, **kw):
        seen.append(kw.get("nowatch", "預設"))
        return 0, "", 0.0, False
    cs = Path(tempfile.mkdtemp(prefix="gctl-nowatch-cs-"))
    tmps.append(cs)
    try:
        m._kill_run = bare_kr
        try:
            out = m._cs_trx_run("x", cs, 5, None, {"run_env": {}}, "lumos-t-", read=False)
            ok = out[0] == 0
        except TypeError as ex:
            ok, out = False, ex
        check("S3 替身不收 nowatch 時 C# 跑法照常跑完", ok, out)
        m._kill_run = spy_kr
        m._cs_trx_run("x", cs, 5, None, {"run_env": {}}, "lumos-t-", read=False)
        m._cs_trx_run("x", cs, 5, None, {"run_env": {}}, "lumos-t-", read=False, nowatch=False)
        check("S3 C# 跑法吃預設時不傳、傳 False 時轉傳", seen == ["預設", False], seen)
    finally:
        m._kill_run = orig

    # 原始碼(語法樹,不看排版):任何呼叫帶 nowatch 關鍵字參數(含換行寫法、partial 或 lambda 包一層)都算;
    # 值一律是字面 False,而且恰好在合約測試閘(兩條)、專案層程式檢查、冒煙探針(一般路徑合併快篩、合批編譯、覆蓋、感染觀測吃預設)
    found = _kill_nowatch_kw_sites(Path(GRAPHCTL).read_text(encoding="utf-8"))
    check("S3 帶 nowatch 參數的呼叫值都是字面 False", all(val == "False" for _, val in found), found)
    check("S3 明寫不關監看的恰好是四處", sorted(fn for fn, _ in found) == sorted(
        ["_lint_project_run_one", "_bound_tests_filter_probe", "_run_bound_tests._one", "_run_bound_tests._one"]), found)
    fake = ("def _a():\n    r = _kill_run(cmd, cwd, t,\n                  nowatch=False)\n"
            "def _b():\n    run = functools.partial(_kill_run, nowatch=False)\n"
            "def _c():\n    _kill_run(cmd, cwd, t, nowatch=flag)\n"
            "_RUN = functools.partial(_kill_run, nowatch=False)\n")
    check("S3 掃描認得換行寫法、partial 包裝、非字面值與模組層", _kill_nowatch_kw_sites(fake) == [("_a", "False"), ("_b", "False"), ("_c", "flag"), ("<模組層>", "False")],
          _kill_nowatch_kw_sites(fake))


def _kill_nowatch_kw_sites(source):
    """回 [(所在函式的完整名(外層.內層), 值的原始碼)]:每個帶 nowatch= 關鍵字參數的呼叫,依出現順序。"""
    import ast as _ast
    out = []

    def walk(node, fn):
        for ch in _ast.iter_child_nodes(node):
            name = (f"{fn}.{ch.name}" if fn else ch.name) if isinstance(ch, (_ast.FunctionDef, _ast.AsyncFunctionDef)) else fn
            if isinstance(ch, _ast.Call):
                out.extend((name or "<模組層>", _ast.unparse(k.value)) for k in ch.keywords if k.arg == "nowatch")
            walk(ch, name)
    walk(_ast.parse(source), None)
    return out


def t_kill_nowatch_problem_is_error():
    """[S4] 測試指令硬開監看、或兩個環境變數都改寫:工具關不掉 → 那組配方記 error;寫明關監看或只改寫一個照常跑。"""
    m = _load_lumos_module()
    import subprocess as sp, os, json as _json
    blocked = ["./gradlew --watch-fs test --tests {method}",
               "./gradlew -Dorg.gradle.vfs.watch=TRUE test",
               "./gradlew -Dorg.gradle.vfs.watch=true test",
               "JAVA_OPTS=-Xmx1g GRADLE_OPTS=-Xmx1g ./gradlew test",
               'sh -c "./gradlew --watch-fs test"',
               "./gradlew -Dorg.gradle.vfs.watch= test",
               "./gradlew -Dorg.gradle.vfs.watch=falsex test",
               "./gradlew --WATCH-FS test",
               "./gradlew -Porg.gradle.vfs.watch:true test",
               'sh -c "./gradlew -Dorg.gradle.vfs.watch=\\"true\\" test"']
    passed = ["GRADLE_OPTS=-Xmx2g ./gradlew --no-watch-fs test --tests {method}",
              "./gradlew -Dorg.gradle.vfs.watch=false test",
              "sh -c \"./gradlew -Dorg.gradle.vfs.watch='false' test\"",
              './gradlew -Dorg.gradle.vfs.watch="FALSE" test',
              "JAVA_OPTS=-Xmx1g ./gradlew test",
              "python3 -m pytest -k {method}",
              "./gradlew -Dorg.gradle.vfs.watchx=true test",
              'sh -c "./gradlew -Dorg.gradle.vfs.watch=\\"false\\" test"']
    for c in blocked:
        why = m._kill_nowatch_problem(c)
        check(f"S4 擋:{c}", isinstance(why, str) and "工具關不掉" in why, why)
    for c in passed:
        check(f"S4 放行:{c}", m._kill_nowatch_problem(c) is None, m._kill_nowatch_problem(c))
    why = m._kill_nowatch_problem('sh -c "./gradlew -Dorg.gradle.vfs.watch=\\"true\\" test"')
    check("S4 跳脫引號包著的值照實印在訊息裡", isinstance(why, str) and "設成「true」" in why, why)
    for c in ("", None, ["./gradlew", "--watch-fs"]):
        check(f"S4 非字串或空 → None:{c!r}", m._kill_nowatch_problem(c) is None)
    import shutil
    root, v = _mk_attr_env("import prod, sys\nsys.exit(0 if prod.LIMIT == 5 else 1)\n")
    try:
        _t_kill_nowatch_problem_guard_kill(root, v, sp, os)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _t_kill_nowatch_problem_guard_kill(root, v, sp, os):
    (root / ".lumos" / "config.json").write_text('{"test": {"run_cmd": "python3 fake_runner.py --watch-fs"}}', encoding="utf-8")
    sp.run(["git", "-C", str(root), "add", "-A"], capture_output=True)
    sp.run(["git", "-C", str(root), "commit", "-qm", "watch"], capture_output=True)
    e = dict(os.environ); e["LUMOS_KILL_TIMEOUT_FLOOR"] = "5"
    sp.run([sys.executable, GRAPHCTL, "--vault", str(v), "guard", "kill-add", "Systems/Limit", "上限恆為5",
            "--file", "prod.py", "--old", "LIMIT = 5", "--new", "LIMIT = 99"], capture_output=True, text=True, cwd=root, env=e)
    r = sp.run([sys.executable, GRAPHCTL, "--vault", str(v), "guard", "kill", "Systems/Limit", "--json"],
               capture_output=True, text=True, cwd=root, env=e)
    check("S4 guard kill 硬開監看 → rc2", r.returncode == 2, f"{r.returncode} {r.stdout[-300:]} {r.stderr[-300:]}")
    check("S4 結果列記 error 且 detail 含工具關不掉", '"error"' in r.stdout and "工具關不掉" in r.stdout, r.stdout[-400:])


def t_guard_kill_attribution():
    """[S3] 歸因四型 + rc 優先序 + json 純度 + 名字偽強殺反例。"""
    import subprocess as sp, json as _json, os

    def lum(root, v, *a):
        e = dict(os.environ); e["LUMOS_KILL_TIMEOUT_FLOOR"] = "5"
        return sp.run([sys.executable, GRAPHCTL, "--vault", str(v), *a],
                      capture_output=True, text=True, cwd=root, env=e)

    def prep(root, v):
        r = lum(root, v, "guard", "kill-add", "Systems/Limit", "上限恆為5",
                "--file", "prod.py", "--old", "LIMIT = 5", "--new", "LIMIT = 99")
        assert r.returncode == 0, r.stderr

    # (a) 具名失敗 → killed 強歸因;摘錄含命中段
    root, v = _mk_attr_env(
        "import prod, sys\n"
        "print('collected 1 item')\n"
        "if prod.LIMIT != 5:\n"
        "    print('FAILURES')\n    print('TestLimitFive')\n    print('  x' * 200)\n"
        "    print('E   assert 99 == 5')\n    print('t.py:2: AssertionError')\n    sys.exit(1)\n"
        "print('ok')\n")
    prep(root, v)
    r = lum(root, v, "guard", "kill", "Systems/Limit", "--json")
    d = _json.loads(r.stdout.strip().splitlines()[-1])
    check("(a) killed 強歸因", d["results"][0]["verdict"] == "killed", d)
    check("(a) 帶歸因摘錄", "attr_excerpt" in d["results"][0], d["results"][0])
    check("(a) 摘錄截 200 字", len(d["results"][0].get("attr_excerpt", "")) <= 200,
          len(d["results"][0].get("attr_excerpt", "")))

    # (b) 匿名 crash → killed_unattributed + 警告
    root, v = _mk_attr_env(
        "import prod, sys\n"
        "if prod.LIMIT != 5:\n    print('Traceback: ImportError boom'); sys.exit(1)\n"
        "print('ok')\n")
    prep(root, v)
    r = lum(root, v, "guard", "kill", "Systems/Limit")
    check("(b) unattributed", "killed_unattributed" in r.stdout, r.stdout)
    check("(b) 印警告建議 filter", "filter" in r.stdout + r.stderr, r.stdout)
    check("(b) 非強殺措辭", "咬得住" not in r.stdout, r.stdout)
    check("(b) icon 非 ?", "? killed_unattributed" not in r.stdout, r.stdout)

    # (c) 逾時 → timed_out_weak,不計 killed
    root, v = _mk_attr_env(
        "import prod, time\n"
        "if prod.LIMIT != 5:\n    time.sleep(60)\n"
        "print('ok')\n")
    prep(root, v)
    r = lum(root, v, "guard", "kill", "Systems/Limit")
    check("(c) timed_out_weak", "timed_out_weak" in r.stdout, r.stdout)
    check("(c) 摘要印弱證據", "弱" in r.stdout, r.stdout)
    check("(c) icon timed_out_weak 非 ?", "? timed_out_weak" not in r.stdout, r.stdout)
    check("(c) 全弱證據 rc1(不 fail-open)", r.returncode == 1, str(r.returncode))

    # (c2) 鄰近他測失敗不得誤歸因給綁定測試(終審 Codex 反例)
    root, v = _mk_attr_env(
        "import prod, sys\n"
        "print('TestLimitFive PASSED')\n"
        "if prod.LIMIT != 5:\n    print('TestOther FAILED'); sys.exit(1)\n"
        "print('ok')\n")
    prep(root, v)
    sp.run(["git", "-C", str(root), "add", "-A"], capture_output=True)
    sp.run(["git", "-C", str(root), "commit", "-qm", "c2"], capture_output=True)
    r = lum(root, v, "guard", "kill", "Systems/Limit")
    check("(c2) 鄰近他測失敗→unattributed", "killed_unattributed" in r.stdout, r.stdout)

    # (d) 名字自帶標記 → 不得偽造強殺
    root, v = _mk_attr_env(
        "import prod, sys\n"
        "print('running TestFAILEDCase')\n"
        "if prod.LIMIT != 5:\n    sys.exit(1)\n"
        "print('ok')\n")
    sp.run(["git", "-C", str(root), "add", "-A"], capture_output=True)
    (v / "Systems" / "Limit.md").write_text(
        "---\ntype: system\nstatus: done\nsummary: |-\n"
        "  KEY:★INVARIANT★ 上限恆為5,超過必拒 [test:TestFAILEDCase]\n---\n# Limit\n",
        encoding="utf-8")
    prep(root, v)
    r = lum(root, v, "guard", "kill", "Systems/Limit")
    check("(d) 名字自帶 FAILED 不算強殺", "killed_unattributed" in r.stdout, r.stdout)

    # (e) json 純度:dirty worktree 下 stdout 恰一行合法 JSON
    root, v = _mk_attr_env("import prod, sys\nsys.exit(0 if prod.LIMIT == 5 else 1)\n")
    prep(root, v)
    (root / "dirty.txt").write_text("x", encoding="utf-8")
    r = lum(root, v, "guard", "kill", "Systems/Limit", "--json")
    lines = [l for l in r.stdout.splitlines() if l.strip()]
    check("(e) dirty×json stdout 恰一行", len(lines) == 1, r.stdout[:300])
    check("(e) 該行可 parse", _json.loads(lines[0]) if lines else False, "")


def _mk_kill_env():
    """合成 git repo + vault + 一條綁 [test:] 的 INVARIANT + python run_cmd。
    prod.py 的 LIMIT 是被守衛行為;test_guard.py 斷言之。"""
    import subprocess as sp
    root = Path(tempfile.mkdtemp(prefix="gctl-kill-"))
    def g(*a):
        sp.run(["git", "-C", str(root), *a], capture_output=True, text=True)
    g("init", "-q"); g("config", "user.email", "t@t.t"); g("config", "user.name", "t")
    (root / "prod.py").write_text("LIMIT = 5\n\ndef check(n):\n    return n <= LIMIT\n", encoding="utf-8")
    (root / "test_guard.py").write_text(
        "import sys, prod\n"
        "def TestLimitFive():\n"
        "    assert prod.check(5) and not prod.check(6)\n"
        "TestLimitFive()\nprint('ok')\n", encoding="utf-8")
    (root / ".lumos").mkdir()
    (root / ".lumos" / "config.json").write_text(
        '{"test": {"run_cmd": "python3 test_guard.py"}}', encoding="utf-8")
    v = root / "docs" / "kg-knowledge"
    (v / "Systems").mkdir(parents=True)
    (v / "MOC").mkdir()
    (v / "MOC" / "i.md").write_text("---\ntype: moc\n---\n", encoding="utf-8")
    (v / "Systems" / "Limit.md").write_text(
        "---\ntype: system\nstatus: done\nsummary: |-\n"
        "  KEY:★INVARIANT★ 上限恆為5,超過必拒 [test:TestLimitFive]\n---\n# Limit\n",
        encoding="utf-8")
    g("add", "-A"); g("commit", "-qm", "init")
    return root, v


def t_guard_kill():
    import subprocess as sp, json, os
    root, v = _mk_kill_env()
    def lum(*a, env_extra=None):
        e = dict(os.environ)
        e["LUMOS_KILL_TIMEOUT_FLOOR"] = "3"
        if env_extra:
            e.update(env_extra)
        return sp.run([sys.executable, GRAPHCTL, "--vault", str(v), *a],
                      capture_output=True, text=True, cwd=root, env=e)

    # kill-add:寫後自驗 + KEY 行標記
    r = lum("guard", "kill-add", "Systems/Limit", "上限恆為5",
            "--file", "prod.py", "--old", "LIMIT = 5", "--new", "LIMIT = 99",
            "--note", "上限被放寬,超賣風險")
    check("kill-add rc0", r.returncode == 0, r.stderr)
    txt = (v / "Systems" / "Limit.md").read_text(encoding="utf-8")
    check("kill-add 寫入 kill_recipes+標記", "kill_recipes" in txt and "[kill:recipes]" in txt, txt[:400])
    # 重複配方拒絕
    r = lum("guard", "kill-add", "Systems/Limit", "上限恆為5",
            "--file", "prod.py", "--old", "LIMIT = 5", "--new", "LIMIT = 0")
    check("kill-add 重複拒絕 rc2", r.returncode == 2, str(r.returncode))
    # naked 合約 0 ref → rc2
    (v / "Systems" / "Naked.md").write_text(
        "---\ntype: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ 裸合約無綁定\n---\n# N\n",
        encoding="utf-8")
    r = lum("guard", "kill-add", "Systems/Naked", "裸合約",
            "--file", "prod.py", "--old", "x", "--new", "y")
    check("kill-add naked rc2", r.returncode == 2, str(r.returncode))

    # kill:killed happy path(壞法讓測試翻紅)
    r = lum("guard", "kill", "Systems/Limit", "--json")
    check("kill killed rc0", r.returncode == 0, f"rc={r.returncode} {r.stdout[:200]} {r.stderr[:200]}")
    data = json.loads(r.stdout.strip().splitlines()[-1])
    check("kill verdict=killed", data["results"][0]["verdict"] == "killed", str(data))
    # 留痕
    klog = v.parent / ".kill-log.jsonl"
    check("kill-log 留痕", klog.exists() and "killed" in klog.read_text(encoding="utf-8"), "")
    # gov 第 5 支 load
    r = lum("gov")
    check("gov 撈得到 kill", "kill/killed" in r.stdout, r.stdout[-300:])

    # survived:綁一個不斷言的測試
    import subprocess as sp2
    (root / "test_straw.py").write_text("print('ok')\n", encoding="utf-8")
    (v / "Systems" / "Straw.md").write_text(
        "---\ntype: system\nstatus: done\nsummary: |-\n"
        "  KEY:★INVARIANT★ 稻草人示範 [test:TestStraw]\n---\n# S\n", encoding="utf-8")
    sp2.run(["git", "-C", str(root), "add", "-A"], capture_output=True)
    sp2.run(["git", "-C", str(root), "commit", "-qm", "straw"], capture_output=True)
    # 用 config 覆寫 run_cmd 指向稻草人測試
    (root / ".lumos" / "config.json").write_text(
        '{"test": {"run_cmd": "python3 test_straw.py"}}', encoding="utf-8")
    r = lum("guard", "kill-add", "Systems/Straw", "稻草人示範",
            "--file", "prod.py", "--old", "LIMIT = 5", "--new", "LIMIT = 99")
    check("straw kill-add rc0", r.returncode == 0, r.stderr)
    r = lum("guard", "kill", "Systems/Straw")
    check("kill survived rc1(稻草人)", r.returncode == 1, f"rc={r.returncode} {r.stdout}")

    # drifted:old 漂移
    (root / ".lumos" / "config.json").write_text(
        '{"test": {"run_cmd": "python3 test_guard.py"}}', encoding="utf-8")
    (v / "Systems" / "Drift.md").write_text(
        "---\ntype: system\nstatus: done\nsummary: |-\n"
        "  KEY:★INVARIANT★ 漂移示範 [test:TestLimitFive]\n---\n# D\n", encoding="utf-8")
    r = lum("guard", "kill-add", "Systems/Drift", "漂移示範",
            "--file", "prod.py", "--old", "LIMIT = 42", "--new", "LIMIT = 99")
    check("drift kill-add rc0", r.returncode == 0, r.stderr)
    r = lum("guard", "kill", "Systems/Drift")
    check("kill drifted rc2", r.returncode == 2, f"rc={r.returncode} {r.stdout}")

    # abort:baseline 紅(壞 run_cmd)
    (root / ".lumos" / "config.json").write_text(
        '{"test": {"run_cmd": "python3 -c \\"import sys;sys.exit(1)\\""}}', encoding="utf-8")
    r = lum("guard", "kill", "Systems/Limit")
    check("kill abort rc2(baseline紅)", r.returncode == 2, f"rc={r.returncode} {r.stdout}")

    # timed_out:壞法造成無窮迴圈 → 歸 killed 類 rc0
    (root / ".lumos" / "config.json").write_text(
        '{"test": {"run_cmd": "python3 test_guard.py"}}', encoding="utf-8")
    (v / "Systems" / "Hang.md").write_text(
        "---\ntype: system\nstatus: done\nsummary: |-\n"
        "  KEY:★INVARIANT★ 掛死示範 [test:TestLimitFive]\n---\n# H\n", encoding="utf-8")
    r = lum("guard", "kill-add", "Systems/Hang", "掛死示範",
            "--file", "prod.py", "--old", "def check(n):",
            "--new", "import time\ndef check(n):\n    time.sleep(60)")
    check("hang kill-add rc0", r.returncode == 0, r.stderr)
    r = lum("guard", "kill", "Systems/Hang", "--json")
    check("kill timeout-only rc1(S3 刻意變更:全弱證據不 fail-open)", r.returncode == 1, f"rc={r.returncode} {r.stdout[:200]}")
    dd = json.loads(r.stdout.strip().splitlines()[-1])
    check("verdict=timed_out_weak(S3 刻意降級:timeout 不再計 killed)",
          dd["results"][0]["verdict"] == "timed_out_weak", str(dd))

    # 缺 run_cmd rc2
    (root / ".lumos" / "config.json").write_text('{}', encoding="utf-8")
    r = lum("guard", "kill", "Systems/Limit")
    check("kill 缺 run_cmd rc2", r.returncode == 2, str(r.returncode))
    (root / ".lumos" / "config.json").write_text(
        '{"test": {"run_cmd": "python3 test_guard.py"}}', encoding="utf-8")

    # 路徑圍欄:file 逃逸
    (v / "Systems" / "Esc.md").write_text(
        "---\ntype: system\nstatus: done\nsummary: |-\n"
        "  KEY:★INVARIANT★ 逃逸示範 [test:TestLimitFive]\n---\n# E\n", encoding="utf-8")
    r = lum("guard", "kill-add", "Systems/Esc", "逃逸示範",
            "--file", "../../etc/hosts", "--old", "localhost", "--new", "evil")
    check("esc kill-add rc0(宣告不擋,跑時擋)", r.returncode == 0, r.stderr)
    r = lum("guard", "kill", "Systems/Esc")
    check("kill 圍欄擋逃逸 rc2(error)", r.returncode == 2 and "逃逸" in r.stdout, f"rc={r.returncode} {r.stdout}")

    # drifted:old 命中 2 次(殺 M1:cnt!=1 弱化成 cnt<1)
    (v / "Systems" / "Multi.md").write_text(
        "---\ntype: system\nstatus: done\nsummary: |-\n"
        "  KEY:★INVARIANT★ 多重命中示範 [test:TestLimitFive]\n---\n# M\n", encoding="utf-8")
    r = lum("guard", "kill-add", "Systems/Multi", "多重命中示範",
            "--file", "prod.py", "--old", "n", "--new", "m")
    check("multi kill-add rc0", r.returncode == 0, r.stderr)
    r = lum("guard", "kill", "Systems/Multi", "--json")
    dd2 = json.loads(r.stdout.strip().splitlines()[-1])
    check("kill old 多重命中 → drifted(殺 M1)", dd2["results"][0]["verdict"] == "drifted"
          and "命中" in dd2["results"][0].get("detail", ""), str(dd2))

    # 圍欄:兄弟目錄前綴(../wt-x → startswith 無 sep 會誤放;殺 M2)
    (v / "Systems" / "Sib.md").write_text(
        "---\ntype: system\nstatus: done\nsummary: |-\n"
        "  KEY:★INVARIANT★ 兄弟前綴示範 [test:TestLimitFive]\n---\n# Sib\n", encoding="utf-8")
    r = lum("guard", "kill-add", "Systems/Sib", "兄弟前綴示範",
            "--file", "../wt-evil/f.py", "--old", "x", "--new", "y")
    check("sib kill-add rc0", r.returncode == 0, r.stderr)
    r = lum("guard", "kill", "Systems/Sib", "--json")
    dd3 = json.loads(r.stdout.strip().splitlines()[-1])
    check("kill 兄弟前綴 → error 圍欄擋(殺 M2)", dd3["results"][0]["verdict"] == "error"
          and "逃逸" in dd3["results"][0].get("detail", ""), str(dd3))

    # worktree 清理:無殘留
    r = sp.run(["git", "-C", str(root), "worktree", "list"], capture_output=True, text=True)
    check("worktree 無殘留", r.stdout.strip().count("\n") == 0, r.stdout)

    # dirty 警告
    (root / "prod.py").write_text("LIMIT = 5\n\ndef check(n):\n    return n <= LIMIT\n# dirty\n", encoding="utf-8")
    r = lum("guard", "kill", "Systems/Limit")
    check("dirty 警告出現", "未提交變更" in r.stdout, r.stdout[:300])
    import shutil
    shutil.rmtree(root, ignore_errors=True)


def t_spec_trace_and_signoff():
    import subprocess as sp, json
    with tempfile.TemporaryDirectory() as d:
        v = Path(d) / "docs" / "x-knowledge"
        for sub_ in ("Projects", "Verification", "MOC"):
            (v / sub_).mkdir(parents=True)
        (v / "MOC" / "i.md").write_text("---\ntype: moc\n---\n", encoding="utf-8")
        (v / "Projects" / "P_計劃.md").write_text(
            "---\ntype: project\nstatus: doing\n---\n# P\n\n## 變更規格\n"
            "- [S1] 做 A\n- [S2] 做 B\n- [S3] 做 C\n", encoding="utf-8")
        (v / "Verification" / "V1.md").write_text(
            "---\ntype: verification\nstatus: pass\nplan_refs:\n  - \"[[P_計劃]]\"\n---\n"
            "# V1\n驗了 [S1] 與 [S2]。\n", encoding="utf-8")
        # 沒回指的 Verification 提及 S3 → 不算認領
        (v / "Verification" / "V2.md").write_text(
            "---\ntype: verification\nstatus: pass\n---\n# V2\n順帶提到 [S3]。\n", encoding="utf-8")
        def lum(*a):
            return sp.run([sys.executable, GRAPHCTL, "--vault", str(v), *a],
                          capture_output=True, text=True)
        r = lum("spec-trace", "Projects/P_計劃", "--json")
        check("spec-trace 未認領 rc1", r.returncode == 1, f"rc={r.returncode} {r.stderr}")
        dd = json.loads(r.stdout.strip().splitlines()[-1])
        check("spec-trace S3 未認領(無回指不算)", dd["unclaimed"] == ["S3"], str(dd))
        check("spec-trace S1 認領者=V1", dd["clauses"]["S1"] == ["Verification/V1.md"], str(dd))
        # 補認領 → rc0
        (v / "Verification" / "V3.md").write_text(
            "---\ntype: verification\nstatus: pass\nplan_refs:\n  - \"[[P_計劃]]\"\n---\n"
            "# V3\n[S3] 落地。\n", encoding="utf-8")
        r = lum("spec-trace", "Projects/P_計劃", "--json")
        dd = json.loads(r.stdout.strip().splitlines()[-1])
        check("spec-trace 舊制欄:全認領後 unclaimed 空(欄照印,只當對照)", dd["unclaimed"] == [] and dd["ruling"] == "binding", str(dd))
        check("spec-trace ★裁決改綁定★:舊制全認領但條款沒標仍 rc1", r.returncode == 1 and dd["untagged"] == ["S1", "S2", "S3"], f"rc={r.returncode} {dd}")
        (v / "Projects" / "P_計劃.md").write_text(
            "---\ntype: project\nstatus: doing\n---\n# P\n\n## 變更規格\n"
            "- [S1] 做 A [manual:人跑一次]\n- [S2] 做 B [manual:看畫面對不對]\n- [S3] 做 C [manual:對帳一次]\n", encoding="utf-8")
        r = lum("spec-trace", "Projects/P_計劃")
        check("spec-trace 三條都標 [manual:] → rc0", r.returncode == 0 and "靠人 3" in r.stdout, r.stdout)
        # opt-in 未啟用
        (v / "Projects" / "Q_計劃.md").write_text(
            "---\ntype: project\nstatus: doing\n---\n# Q\n無標記。\n", encoding="utf-8")
        r = lum("spec-trace", "Projects/Q_計劃")
        check("spec-trace 無標記 rc0+提示", r.returncode == 0 and "opt-in" in r.stdout, r.stdout)

        # signoff
        r = lum("signoff", "Projects/P_計劃", "--note", "業務規則已對過帳", "--by", "enzo")
        check("signoff rc0", r.returncode == 0, r.stderr)
        txt = (v / "Projects" / "P_計劃.md").read_text(encoding="utf-8")
        check("signoff frontmatter 戳記", "signed_off:" in txt, txt[:200])
        slog = v.parent / ".signoff-log.jsonl"
        check("signoff ledger 一筆", slog.exists() and "enzo" in slog.read_text(encoding="utf-8"), "")
        r = lum("gov")
        check("gov 撈得到 signoff", "signoff/signed" in r.stdout, r.stdout[-300:])
        # 空 note 拒絕(殺 M3:必填弱化)
        r = lum("signoff", "Projects/P_計劃", "--note", "  ")
        check("signoff 空 note rc2(殺 M3)", r.returncode == 2, str(r.returncode))
        # 重簽:ledger 累加
        r = lum("signoff", "Projects/P_計劃", "--note", "第二次確認")
        check("signoff 重簽 rc0", r.returncode == 0, r.stderr)
        check("ledger 兩筆", slog.read_text(encoding="utf-8").count("\n") == 2, "")


def _mk_rank_vault():
    """檢索排序測試 vault:標題命中 vs body 命中、中文 bigram、欄位權重。"""
    d = Path(tempfile.mkdtemp(prefix="gctl-rank-"))
    v = d / "docs" / "r-knowledge"
    for sub_ in ("Systems", "MOC"):
        (v / sub_).mkdir(parents=True)
    (v / "MOC" / "i.md").write_text("---\ntype: moc\n---\n", encoding="utf-8")
    # A:標題含「檢索」;B:只有 body 深處含「檢索」×1;C:body 含「檢索」×5(飽和測試)
    (v / "Systems" / "檢索引擎.md").write_text(
        "---\ntype: system\nstatus: done\nsummary: |-\n  KEY:排序核心\ntags:\n  - type/system\n---\n# 檢索引擎\n無關內文。\n",
        encoding="utf-8")
    (v / "Systems" / "Alpha.md").write_text(
        "---\ntype: system\nstatus: done\nsummary: |-\n  KEY:別的\n---\n# Alpha\n這裡提到檢索一次。\n",
        encoding="utf-8")
    (v / "Systems" / "Beta.md").write_text(
        "---\ntype: system\nstatus: done\nsummary: |-\n  KEY:別的\n---\n# Beta\n"
        + "檢索兩次:檢索。\n", encoding="utf-8")   # tf=2<標題權重4(spec 只保證同 tf 標題勝;洗詞歸評測調參)
    (v / "Systems" / "Mixed.md").write_text(
        "---\ntype: system\nstatus: done\nsummary: |-\n  KEY:impact_hook 相關\n---\n# Mixed\nimpact_hook 出現處。\n",
        encoding="utf-8")
    # MOC hub:標題也含「檢索」——A1 型別先驗該把它壓到 system 標題命中之下
    (v / "MOC" / "檢索索引.md").write_text(
        "---\ntype: moc\n---\n# 檢索索引\n檢索相關節點列表。\n", encoding="utf-8")
    return d, v


def t_doctor_flags_unclosed_frontmatter():
    """★2026-08-03 code-loop r4 抓到的既有 major★:`split_frontmatter` 假設 frontmatter
    成對——少一個收尾 `---` 就回 `(None, 整份檔)`,於是★整份檔(含 frontmatter)當 body
    索引★。實測後果有三:

      ① 該節點的 ★INVARIANT★ ★從 contracts 完全消失★(合約登記簿靜默少一條)
      ② block scalar 裡的 `[[wikilink]]` 變成★真的圖譜邊★(frontmatter 鐵則 2 靜默失效)
      ③ `doctor` 輸出★完全不提這個檔★——連 Check S 的清單都沒有它(讀不到 type)

    ★寫入端 `load_raw_for_edit` 對同一狀態明確 `raise ValueError("frontmatter 未閉合")`,
    讀取端卻默默照收★。修法不動解析語意(那會牽動一堆讀取端),而是★把讀取端的沉默
    補成響亮★:doctor 新增一道檢查,且放★硬 issue★——它會讓 pre-push 的 `doctor --ci`
    擋下來,因為「靜默少一條合約」正是本工具最不能接受的事。

    ★翻紅釘★:把該段檢查整段移除 → 三條主斷言翻紅。"""
    import subprocess as sp, tempfile as _tf
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-fmbroken-"))
    v = root / "docs" / "demo-knowledge"
    for sub in ("Systems", "Projects", "Issues", "Verification", "MOC"):
        (v / sub).mkdir(parents=True, exist_ok=True)
    def lum(*a):
        return sp.run([sys.executable, GRAPHCTL, "--vault", str(v), *a],
                      capture_output=True, text=True)

    (v / "Systems/good.md").write_text(
        "---\ntype: system\nstatus: done\ntags:\n  - type/system\n"
        "summary: |-\n  KEY:★INVARIANT★ 正常節點的硬合約 [test:t_ok]\n---\n# good\n正常。\n",
        encoding="utf-8")
    # ★未閉合★:少了收尾的 ---
    (v / "Systems/broken.md").write_text(
        "---\ntype: system\nstatus: done\ntags:\n  - type/system\n"
        "summary: |-\n  KEY:★INVARIANT★ 這條會不會蒸發 [test:t_ghost]\n"
        "# broken\n提到 [[Systems/good]]。\n", encoding="utf-8")

    # ★前置★ 現場成立:三個症狀都要真的發生,否則這條測試在測一個不存在的問題
    rc_ = lum("contracts")
    check("★前置★ 現場成立:broken 的硬合約確實從 contracts 蒸發了",
          "t_ghost" not in rc_.stdout and "t_ok" in rc_.stdout, rc_.stdout)
    rb = lum("backlinks", "Systems/good")
    check("★前置★ 現場成立:block scalar 裡的連結確實變成了真邊",
          "broken" in rb.stdout, rb.stdout)

    rd = lum("doctor")
    check("★doctor 必須指名道姓點出未閉合的那一篇(不得靜默)★",
          "broken.md" in rd.stdout, rd.stdout)
    check("★而且要講清楚後果(不是只說格式錯)★",
          "合約" in rd.stdout and "連結" in rd.stdout, rd.stdout)
    rci = lum("doctor", "--ci")
    check("★必須是硬 issue——pre-push 的 doctor --ci 要擋得下來★",
          rci.returncode != 0, f"rc={rci.returncode}\n{rci.stdout[-400:]}")

    # 正常 vault 不得誤報
    (v / "Systems/broken.md").unlink()
    rd2 = lum("doctor")
    check("★正常 vault 不得誤報(沒 frontmatter 的檔也不算)★",
          "沒有未閉合的 frontmatter" in rd2.stdout, rd2.stdout)


def t_indented_closing_fence_never_swallows_real_claims():
    """★2026-08-03 code-loop r4 潛伏缺陷獵人席抓到的既有 major★:
    `FENCE_RE = re.compile(r"^```.*?^```", re.S|re.M)` ★錨在第 0 欄★——收尾圍欄
    只要縮排一格,就會跟★下一個區塊的開頭★錯配,把中間的真散文★整段當程式碼吞掉★。

    ★為什麼比未閉合圍欄那條更嚴重★:它餵的是治理機制本身——
      `_refcheck_scan` → `loop status --gate` 的 **G1 硬閘**
      `_impact_reverse_lookup` → **Edit/Write 前自動注入「必看合約」的 hook**
    ★一個縮排的 ``` 就能把某節點的鐵則警告靜默關掉,或讓 G1 對著真的有壞引用的
    spec 宣告通過★。

    ★修法約束(非顯然)★:不能用 `_strip_code_text`——它連 inline code 一起剝,而
    refcheck 要抽的路徑宣稱★正是寫在 inline code 裡★。故另立 `_strip_fences_text`
    (只剝圍欄、留 inline),兩者共用唯一的 `_visible_lines` fence 判定。

    ★翻紅釘★:把 `_refcheck_scan` 改回成對正則 `re.sub(r"(?ms)^```.*?^```","",text)`
    → 「縮排收尾之後的宣稱也要被看到」翻紅(只會抽到第一條)。"""
    import subprocess as sp, tempfile as _tf
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-fence2-"))
    v = root / "docs" / "demo-knowledge"
    for sub in ("Systems", "Projects", "Issues", "Verification", "MOC"):
        (v / sub).mkdir(parents=True, exist_ok=True)
    (root / "scripts").mkdir(parents=True, exist_ok=True)
    (root / "scripts" / "real.py").write_text("x = 1\n", encoding="utf-8")
    sp.run(["git", "init", "-q", "."], cwd=root, capture_output=True)

    # ★關鍵現場★:第一個圍欄開在第 0 欄、★收尾縮排 2 格★
    spec = v / "Systems/payA.md"
    spec.write_text(
        "---\ntype: system\nstatus: done\ntags:\n  - type/system\n---\n"
        "# payA\n正文提到 `scripts/real.py` 這個檔。\n"
        "```\n示範程式碼\n  ```\n"
        "真散文提到 `scripts/ghost.py` 這個不存在的檔。\n"
        "```\n另一段\n```\n", encoding="utf-8")
    r = sp.run([sys.executable, GRAPHCTL, "--vault", str(v), "refcheck", str(spec),
                "--repo", str(root)], capture_output=True, text=True)

    check("★前置★ 現場成立:第一個圍欄的收尾★真的是縮排的★(否則測不到錯配)",
          "\n  ```\n" in spec.read_text(encoding="utf-8"), spec.read_text(encoding="utf-8"))
    check("★前置★ 現場成立:圍欄★之前★那條宣稱本來就抽得到(基準)",
          "scripts/real.py" in r.stdout, r.stdout)
    check("★縮排收尾★之後★的真宣稱也必須被看到(舊實作會整段吞掉)★",
          "scripts/ghost.py" in r.stdout, r.stdout)
    check("★而且要正確判定它 missing(不是靜默略過)★",
          "missing" in r.stdout and "ghost.py" in r.stdout, r.stdout)


def t_unclosed_fence_never_leaks_into_graph_or_evidence():
    """★2026-08-03 code-loop r2 全局哨兵抓到的兩條既有 major★——同一個「未閉合 ``` 圍欄」
    的坑,原本散在四處實作,其中兩處後果比 search 嚴重得多:

    ① `load_vault()`:未閉合圍欄裡的 `[[wikilink]]` 被當成★真的圖譜邊★索引進去
       → 幽靈連結進入持久化的圖結構(`backlinks` 會多報一條)。
    ② `cmd_guard_trace()`:未閉合圍欄裡的測試名被當成★合約的真實佐證★
       → 污染 ★INVARIANT★→[test:]→Verification 證據鏈,打臉該指令自己的保證。

    根因都是 `FENCE_RE` 是成對非貪婪比對,★看不見未閉合的圍欄★。修法=改用
    `_strip_code_text`(與主搜尋共用逐行 toggle 的單一實作)。

    ★爆炸半徑實測=0★:修的當下全庫 220 篇沒有任何一篇有未閉合圍欄,現有的邊與
    證據鏈一個字都不會變——這是純防未來。因此本測試必須★自己造一篇未閉合圍欄的
    節點★當現場,否則什麼都驗不到(第⑤型:fixture 產不出有鑑別力的值)。

    ★翻紅釘★:把兩處改回 `INLINE_CODE_RE.sub("", FENCE_RE.sub("", ...))` → 兩條主斷言各翻紅。"""
    import subprocess as sp, tempfile as _tf
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-fence-"))
    v = root / "docs" / "demo-knowledge"
    for sub in ("Systems", "Projects", "Issues", "Verification", "MOC"):
        (v / sub).mkdir(parents=True, exist_ok=True)
    def lum(*a):
        return sp.run([sys.executable, GRAPHCTL, "--vault", str(v), *a],
                      capture_output=True, text=True)

    (v / "Systems/target.md").write_text(
        "---\ntype: system\nstatus: done\ntags:\n  - type/system\n---\n# target\n目標節點。\n",
        encoding="utf-8")
    # ★未閉合圍欄★——圍欄之後的 [[target]] 只是貼進來的程式碼範例,不是真的連結
    (v / "Systems/leaky.md").write_text(
        "---\ntype: system\nstatus: done\ntags:\n  - type/system\n---\n"
        "# leaky\n下面貼一段範例,忘了收尾:\n```\n這行是範例: [[target]]\n",
        encoding="utf-8")

    r = lum("backlinks", "Systems/target.md")
    check("★前置★ 現場成立:leaky.md 真的有未閉合圍欄(奇數個 ``` 標記)",
          (v / "Systems/leaky.md").read_text(encoding="utf-8").count("```") % 2 == 1,
          (v / "Systems/leaky.md").read_text(encoding="utf-8"))
    check("★① 未閉合圍欄裡的 [[wikilink]] 不得被當成真的圖譜邊(幽靈連結)★",
          "leaky" not in r.stdout, r.stdout)

    # ② guard trace:未閉合圍欄裡的測試名不得被當成合約佐證
    (v / "Systems/guarded.md").write_text(
        "---\ntype: system\nstatus: done\ntags:\n  - type/system\n"
        "summary: |-\n  KEY:★INVARIANT★ 示範用硬合約 [test:t_demo_guard_xyz]\n---\n"
        "# guarded\n內文。\n", encoding="utf-8")
    (v / "Verification/2026-08-03_demo.md").write_text(
        "---\ntype: verification\nstatus: pass\ndate: 2026-08-03\ntags:\n  - type/verification\n---\n"
        "# demo\n這篇★沒有★真的驗過那個守衛,只是貼了一段忘了收尾的 log:\n"
        "```\n某段輸出提到 t_demo_guard_xyz 這個名字\n", encoding="utf-8")
    # ★這裡第一版是假綠(第 13 次),記為教訓★:原本呼叫 `guard trace t_demo_guard_xyz`
    # ——但該指令吃的是★節點★不是測試名,實際回「ERROR: 找不到節點」,Verification
    # 掃描那條路★一次都沒跑到★,把修法還原成 FENCE_RE 照樣全綠。
    # ★通則(第④型的又一個面貌)★:現場不成立的原因可以只是「指令用法就錯了」——
    # 而錯用法的輸出(ERROR)剛好也不含斷言要找的字串,於是斷言「碰巧」成立。
    # 修法:①改用正確的節點參數 ②前置斷言必須確認★那條路真的產出了證據鏈輸出★
    #      (看得到 `[test:...]  →` 這個箭頭),而不只是「fixture 檔案裡有那個字」。
    r2 = lum("guard", "trace", "Systems/guarded")
    check("★前置★ 現場成立:guard trace 真的跑到了證據鏈掃描(輸出有 [test:…] → 這一段)",
          "[test:t_demo_guard_xyz]" in r2.stdout and "→" in r2.stdout, r2.stdout)
    check("★② 未閉合圍欄裡的測試名不得被當成合約的真實佐證★",
          "2026-08-03_demo" not in r2.stdout, r2.stdout)
    check("★② 且必須明講「無 Verification 提到此守衛」(而不是靜默空白)★",
          "無 Verification 提到此守衛" in r2.stdout, r2.stdout)


def t_search_multiword_fallback_scope_message_covers_path_and_superseded():
    """★2026-08-03 code-loop r2(codex minor / seatA major,依規矩取高)★:
    回退訊息宣稱的範圍★不得大於實際檢查的範圍★。

    同一個錯當天被抓到★三次★:
      r1:片語只在作廢節點時說「全庫無命中」(其實有,只是被藏)
      r2:`--path` 限定時仍說「未作廢的節點裡/全庫」(其實只掃了那個子集)
      r2:第二句硬寫的「有詞在★全庫★ 0 命中」同一個毛病
    ★用一個維度描述範圍,另一個維度就不在視野裡★——本測試把兩個維度都釘住。

    ★翻紅釘★:把 `_sc` 的 path_prefix 那半拿掉 → ★只有「必須揭露路徑範圍」那一條翻紅★。
    (原 docstring 寫「那兩條翻紅」是★過度宣稱★,r3 審查員實跑打臉:另一條
    「不得宣稱全庫」在突變後照樣綠——因為拿掉 path 那半之後訊息仍然沒說「全庫」。
    ★同一天第 N 次:宣稱的東西比實際驗過的多。連翻紅釘的條數都要實跑過再寫。★)"""
    import subprocess as sp, tempfile as _tf
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-scope-"))
    v = root / "docs" / "demo-knowledge"
    for sub in ("Systems", "Projects", "Issues", "Verification", "MOC"):
        (v / sub).mkdir(parents=True, exist_ok=True)
    def note(rel, body):
        (v / rel).write_text("---\ntype: system\nstatus: done\ntags:\n  - type/system\n---\n" + body,
                             encoding="utf-8")
    note("Systems/s1.md", "# s1\n這裡談子丑,也談寅卯。\n")
    note("Projects/p1.md", "# p1\n這裡只談子丑。\n")
    def lum(*a):
        return sp.run([sys.executable, GRAPHCTL, "--vault", str(v), *a],
                      capture_output=True, text=True)

    r = lum("search", "子丑 寅卯", "--path", "Projects", "--files-only")
    check("★前置★ 現場成立:限定 Projects 後回退真的觸發了", "多詞回退" in r.stderr, r.stderr)
    check("★前置★ 現場成立:「寅卯」在 Systems 找得到——所以「全庫 0 命中」會是假話",
          "s1.md" in lum("search", "寅卯", "--files-only").stdout, "fixture 壞了")
    check("★--path 限定時,訊息必須揭露路徑範圍★",
          "Projects" in r.stderr, r.stderr)
    check("★--path 限定時不得宣稱「全庫」★", "全庫" not in r.stderr, r.stderr)
    r2 = lum("search", "子丑 寅卯", "--files-only")
    check("★沒有 --path 時,訊息不得憑空冒出路徑範圍★",
          "底下" not in r2.stderr and "未作廢的節點的可見文字裡找不到完全一致" in r2.stderr, r2.stderr)

    # ★第四個維度:--code(r3 抓到)★——預設不搜程式碼區塊,說「節點裡無命中」不精確。
    # ★這段第一版是假綠(第 14 次,r4 Codex 實跑打臉)★:原 fixture 讓完整片語在
    # code fence 裡★找得到★,於是加 --code 後根本★不觸發回退★,`(含程式碼區塊)`
    # 那個分支一次都沒執行;斷言只檢查「成功搜尋的 stderr 不含可見文字」——那必然
    # 成立,因為壓根沒有回退訊息。★又是第④型,而且是我為了修上一輪 finding 剛寫的。★
    # 修法:現場改成「即使含程式碼區塊,片語仍不連續」,回退在兩種模式下都會觸發,
    # 只有★範圍措辭★與★逐詞覆蓋數★會變——後者(午未 0→1)是額外的鑑別力來源。
    note("Systems/s2.md", "# s2\n一般文字提到辰巳。\n")
    note("Systems/s3.md", "# s3\n這裡是程式碼:\n```\n午未 只出現在程式碼區塊\n```\n")
    r3 = lum("search", "辰巳 午未", "--files-only")
    check("★前置★ 現場成立:預設時回退觸發", "多詞回退" in r3.stderr, r3.stderr)
    check("★前置★ 現場成立:預設看不見程式碼區塊,故「午未」覆蓋為 0",
          "★午未:0★" in r3.stderr, r3.stderr)
    check("★預設時必須講明範圍是「可見文字」(程式碼區塊不算)★",
          "可見文字" in r3.stderr, r3.stderr)
    r4 = lum("search", "辰巳 午未", "--code", "--files-only")
    check("★前置★ 現場成立:加 --code 後★仍然觸發回退★(片語依然不連續)——"
          "這才走得到 include_code 那個分支", "多詞回退" in r4.stderr, r4.stderr)
    check("★前置★ 現場成立:加 --code 後「午未」看得見了(覆蓋 0→1),證明 --code 真的生效",
          "午未:1" in r4.stderr and "★午未:0★" not in r4.stderr, r4.stderr)
    check("★加 --code 時範圍必須說「(含程式碼區塊)」★",
          "(含程式碼區塊)" in r4.stderr, r4.stderr)
    check("★加 --code 時不得再說「可見文字」★", "可見文字" not in r4.stderr, r4.stderr)


def t_search_multiword_fallback_r1_three_majors():
    """★2026-08-03 code-loop r1 抓到的三條 major,一條一組斷言★。

    ①「全庫無命中」措辭自相矛盾(slot3 major / slot2 minor,依規矩取高):
      預檢刻意跳過 superseded(對的),但片語★只★在一篇作廢節點裡時,舊措辭印
      「整串片語全庫無命中」,緊接著又印「已隱藏 1 筆作廢結果」——★兩行打架★,
      使用者只看第一行會斷定「圖譜沒這東西」→ 可能重造一個已存在的節點。

    ②未閉合 ``` 圍欄下,預檢與主迴圈判斷分岔(slot3,附實測):兩份實作——主迴圈逐行
      toggle(圍欄後全隱形)、預檢整段 regex(剝不掉懸空半段)。後果是★逐詞覆蓋虛報
      非零★,直接打臉 M1.5「告訴你哪個詞 0 命中」的存在理由。修法=抽 `_search_visible_lines`
      給兩邊共用,★不是補正則★。

    ③(在 governance/eval/retrieval_eval_multiword.py,非本檔範圍)對照臂要顯式 --no-any。

    ★翻紅釘★:①把 `_scope_txt` 改回寫死「全庫無命中」→ ① 翻紅;
    ②把預檢改回自己 regex 剝 fence → ② 翻紅。"""
    import subprocess as sp, tempfile as _tf
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-mwr1-"))
    v = root / "docs" / "demo-knowledge"
    for sub in ("Systems", "Projects", "Issues", "Verification", "MOC"):
        (v / sub).mkdir(parents=True, exist_ok=True)
    def note(rel, body, status="done"):
        (v / rel).write_text(f"---\ntype: system\nstatus: {status}\ntags:\n  - type/system\n---\n" + body,
                             encoding="utf-8")
    def lum(*a):
        return sp.run([sys.executable, GRAPHCTL, "--vault", str(v), *a],
                      capture_output=True, text=True)

    # ── ① 片語只在作廢節點 ──
    note("Systems/dead.md", "# dead\n這裡有 壬癸 甲乙 這個片語。\n", status="superseded")
    note("Systems/live1.md", "# live1\n這裡只提到壬癸。\n")
    note("Systems/live2.md", "# live2\n這裡只提到甲乙。\n")
    r = lum("search", "壬癸 甲乙", "--files-only")
    check("★前置★ 現場成立:回退真的觸發了", "多詞回退" in r.stderr, r.stderr)
    check("★前置★ 現場成立:確實有 1 筆被當作廢藏起來(否則①在測不成立的現場)",
          "已隱藏 1 筆作廢結果" in r.stderr, r.stderr)
    check("★① 不得宣稱「全庫無命中」——片語其實存在,只是被歸檔了★",
          "全庫無命中" not in r.stderr, r.stderr)
    check("★① 必須講清楚範圍是「未作廢的節點」★",
          "未作廢的節點" in r.stderr and "找不到完全一致" in r.stderr, r.stderr)
    # --include-superseded 時範圍才真的是全庫
    r2 = lum("search", "壬癸 甲乙", "--include-superseded", "--files-only")
    check("★① --include-superseded 時片語找得到,不該回退★",
          "多詞回退" not in r2.stderr and "dead.md" in r2.stdout, f"OUT:{r2.stdout}\nERR:{r2.stderr}")

    # ── ② 未閉合圍欄:覆蓋數必須與逐詞搜尋一致 ──
    root2 = _P(_tf.mkdtemp(prefix="gctl-mwr1b-"))
    v2 = root2 / "docs" / "demo-knowledge"
    for sub in ("Systems", "Projects", "Issues", "Verification", "MOC"):
        (v2 / sub).mkdir(parents=True, exist_ok=True)
    # 未閉合圍欄之後才出現「戊己」——主迴圈視為 code(搜不到)
    (v2 / "Systems/fence.md").write_text(
        "---\ntype: system\nstatus: done\ntags:\n  - type/system\n---\n"
        "# fence\n這裡提到庚辛。\n```\n戊己 在未閉合圍欄之後\n", encoding="utf-8")
    (v2 / "Systems/plain.md").write_text(
        "---\ntype: system\nstatus: done\ntags:\n  - type/system\n---\n"
        "# plain\n這裡提到庚辛。\n", encoding="utf-8")
    def lum2(*a):
        return sp.run([sys.executable, GRAPHCTL, "--vault", str(v2), *a],
                      capture_output=True, text=True)
    n_alone = lum2("search", "戊己", "--files-only").stdout.count(".md")
    check("★前置★ 現場成立:「戊己」在未閉合圍欄之後,單獨搜必須是 0 篇"
          "(否則②在測一個不成立的現場)", n_alone == 0,
          f"單獨搜「戊己」={n_alone} 篇\n{lum2('search','戊己','--files-only').stdout}")
    r3 = lum2("search", "庚辛 戊己", "--files-only")
    check("★前置★ 現場成立:回退觸發了(才有覆蓋可看)", "多詞回退" in r3.stderr, r3.stderr)
    check("★② 覆蓋數不得虛報:單獨搜 0 篇的詞,覆蓋也必須是 0★",
          "★戊己:0★" in r3.stderr, r3.stderr)


def t_search_multiword_fallback_reports_per_term_coverage():
    """★M1.5(2026-08-02,Landmark 284 篇真庫實測逼出來的)★:回退觸發時,把逐詞覆蓋
    印到 stderr。

    ★為什麼需要★:回退之後搜尋★幾乎不可能再回 0★——你永遠會拿到看起來合理的東西,
    而那可能只是常見詞的噪音。今天「0 筆」至少有時候代表「這個概念不在圖譜裡」,
    回退把那個訊號吃掉了。實例:Landmark 上查「續會 門檻 計算」第一名是「停車折抵」,
    看起來像排序爛——其實是「續會」全庫 0 篇(我查詢用詞猜錯),剩下兩個常見詞
    (門檻 50/計算 35)把結果洗走。逐詞覆蓋一印就當場看穿。
    ★這條買的是「把消失的訊號用另一種形式還回來」,不是「排序變準」。★

    ★最強的一條斷言是「覆蓋數必須與逐詞搜尋一致」★:預檢那圈與主迴圈是兩份實作,
    很容易漂移。實測就抓到一次——預檢原本沒套用「隱藏作廢節點」的過濾,覆蓋數
    比實際搜得到的多(門檻 55 vs 50,差在 7 筆 superseded)。★覆蓋數若>實際,使用者
    會以為「這個詞有東西」而其實搜不到,誤導方向與本功能要解的問題正好相反。★

    ★翻紅釘★:拿掉覆蓋輸出 → ①②翻紅;拿掉預檢的 superseded 過濾 → ④翻紅。"""
    import subprocess as sp, tempfile as _tf
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-mwcov-"))
    v = root / "docs" / "demo-knowledge"
    for sub in ("Systems", "Projects", "Issues", "Verification", "MOC"):
        (v / sub).mkdir(parents=True, exist_ok=True)
    def note(rel, body, status="done"):
        (v / rel).write_text(f"---\ntype: system\nstatus: {status}\ntags:\n  - type/system\n---\n" + body,
                             encoding="utf-8")
    # 「戊」出現在 3 篇,★其中 1 篇是 superseded(該被排除)★;「己」1 篇;「庚」0 篇
    note("Systems/n1.md", "# n1\n這裡談戊。\n")
    note("Systems/n2.md", "# n2\n這裡也談戊。\n")
    note("Systems/n3.md", "# n3\n這篇談戊但已作廢。\n", status="superseded")
    note("Systems/n4.md", "# n4\n這裡談己。\n")
    def lum(*a):
        return sp.run([sys.executable, GRAPHCTL, "--vault", str(v), *a],
                      capture_output=True, text=True)

    r = lum("search", "戊 己 庚", "--any", "--files-only")
    check("★前置★ 現場成立:回退真的觸發了(否則以下都在測沒發生的事)",
          "多詞回退" in r.stderr, f"OUT:{r.stdout}\nERR:{r.stderr}")
    # ① 有印覆蓋
    check("★① 回退觸發時要印逐詞覆蓋★", "逐詞覆蓋" in r.stderr, r.stderr)
    # ② 0 命中的詞要標星 + 額外提示
    check("★② 全庫 0 命中的詞要標記出來(這是本功能的核心價值)★",
          "★庚:0★" in r.stderr, r.stderr)
    check("★② 並提醒「多半是用詞不一致」,別把結果當「圖譜沒有」★",
          "跟圖譜裡的說法不一樣" in r.stderr, r.stderr)
    # ③ 走 stderr,不得污染 stdout
    check("★③ 覆蓋資訊只走 stderr,stdout 一個字都不能有★",
          "逐詞覆蓋" not in r.stdout and "多詞回退" not in r.stdout, r.stdout)
    # ④ ★覆蓋數必須與逐詞搜尋一致(superseded 要被排除)★
    n_wu = lum("search", "戊", "--files-only").stdout.count(".md")
    check("★前置★ 現場成立:「戊」有 superseded 篇存在,逐詞搜尋才會與未過濾版不同",
          n_wu == 2, f"單獨搜「戊」= {n_wu} 篇(期望 2:n1/n2,n3 已作廢被藏)")
    check("★④ 覆蓋數必須與逐詞搜尋完全一致(預檢與主迴圈是兩份實作,會漂移)★",
          f"戊:{n_wu}" in r.stderr, f"逐詞搜尋={n_wu}\nstderr:{r.stderr}")

    # ⑤ 回退沒觸發時不得印(片語存在)
    note("Systems/n5.md", "# n5\n這裡有連續的 辛 壬 片語。\n")
    r2 = lum("search", "辛 壬", "--any", "--files-only")
    check("★前置★ 現場成立:片語「辛 壬」真的找得到(回退不該觸發)",
          "n5.md" in r2.stdout, r2.stdout)
    check("★⑤ 回退沒觸發時,一個字都不該印★",
          "逐詞覆蓋" not in r2.stderr and "多詞回退" not in r2.stderr, r2.stderr)


def t_loop_next_shows_reviewed_spec():
    """★loop next 要告訴接手的人「這個迴圈在審哪份東西」★(2026-09-07)。

    缺口:一個只拿到編號的新 session,`loop next` 給的東西已經夠它直接派工——
    現在狀態、分級、第幾輪、幾個人、席位各自的家族全都有。★唯一斷掉的一步是「在審什麼」★,
    而那個資訊本來就在帳上,只是沒印出來,接手的人得自己去 tail 帳本。

    ★這條守四件事★:
    ① 有記就印,而且要帶輪次(說「接下來第 N 輪」的同時,帳上那筆是第 N-1 輪的材料,
       不帶輪次會讓人以為那就是下一輪要審的東西)
    ② ★取「最後一筆有值的」,不是「最後一筆」★——spec_path 是選配欄位,r1 記了 r2 沒記時,
       取最後一筆會印「沒記」,而接手的人會誤解成「這個迴圈從來沒記過」。兩種語意不能共用一句話。
    ③ 完全沒記就★明講★,不要靜默省略(省略的話分不出是「帳上沒記」還是「工具沒印」)
    ④ 帳上有記但檔案已經不在,要講出來(不要遞一條死路給人)

    ★帳本用真的指令產生,不手刻★:這本帳有多個寫入端、欄位語意不同,
    手刻的 fixture 驗的是「我以為的形狀」不是真的形狀——同檔既有測試也是這樣寫的。
    """
    import json as _j
    import subprocess as sp
    import tempfile as _tf
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-loopspec-"))
    v = root / "docs" / "demo-knowledge"
    (v / "Systems").mkdir(parents=True)
    (v / "Systems" / "x.md").write_text("---\ntype: system\nstatus: done\ntags:\n  - type/system\n---\n內容\n",
                                        encoding="utf-8")
    rep = root / "r1-通才.md"
    rep.write_text("severity: minor\n\nseverity: minor\n一條\n  引句:「這是一句夠長的逐字引句拿來當錨」\n  blocking:否\n",
                   encoding="utf-8")
    snap = root / "r1-snapshot.patch"
    snap.write_text("這是一句夠長的逐字引句拿來當錨\n", encoding="utf-8")
    snap2 = root / "r1-esc.patch"
    snap2.write_text("這是一句夠長的逐字引句拿來當錨\n", encoding="utf-8")
    def lum(*a):
        return sp.run([sys.executable, GRAPHCTL, "--vault", str(v), *a],
                      capture_output=True, text=True)
    def rec(loop, rnd, with_spec):
        args = ["canary", "record", "none", "--loop", loop, "--round", rnd,
                "--auditor", "通才", "--severity", "minor", "--findings", "1",
                "--report", str(rep), "--tier", "standard", "--orchestrator", "claude"]
        if with_spec:
            # ★--spec 必須配 --reviewed★:記帳指令自己會擋(手刻 fixture 不會有這道檢查,
            # 這就是「帳本要用真指令產生」的價值)
            import hashlib as _h
            args += ["--spec", str(snap), "--snapshot", str(snap),
                     "--reviewed", _h.sha256(snap.read_bytes()).hexdigest()]
        return lum(*args)

    # ① 有記就印,帶輪次
    r = rec("t-spec-a", "r1", True)
    check("★前置★ 現場成立:記帳真的成功了(不是在測一本空帳)", r.returncode == 0, r.stdout + r.stderr)
    o = lum("loop", "next", "t-spec-a")
    check("★有記就要印出在審哪份東西★", "審查材料" in o.stdout, o.stdout)
    check("★而且要帶輪次★(不帶的話會被當成下一輪要審的東西)",
          "r1" in o.stdout.split("審查材料")[1][:40], o.stdout)
    check("要提醒下一輪得自己凍一份新的", "自己凍一份新的" in o.stdout, o.stdout)

    # ② 最後一筆沒記、前面有記 → 仍要印前面那筆(這是本條最重要的鑑別力)
    r2 = rec("t-spec-a", "r2", False)
    check("★前置★ 現場成立:第二筆真的沒帶 spec", r2.returncode == 0, r2.stdout + r2.stderr)
    o2 = lum("loop", "next", "t-spec-a")
    check("★r1 有記、r2 沒記 → 仍要印 r1 那筆★(取最後一筆會變成「沒記」,語意完全不同)",
          "審查材料" in o2.stdout and "沒記這個迴圈在審什麼" not in o2.stdout, o2.stdout)
    # ★但要講清楚那不是最後一輪的東西★(代碼審 r1 外家否決席判 major:
    # 第一版照樣說「要判上一輪過不過關就用它」,而拿 r1 的材料去判 r2 是明確錯誤的輸入。
    # 我原本的斷言只驗「有印出來」,沒驗「有沒有講對」——席位這一點說對了。)
    check("★最後一輪自己沒記時,要講明這一份不是它審的東西★",
          "不是最後一輪審的東西" in o2.stdout, o2.stdout)
    check("★而且不准把判閘指令補完★(拿更早輪次的材料去判最後一輪是錯的輸入,不是保守退化)",
          "指令補不完" in o2.stdout and "直接用:lumos loop status" not in o2.stdout, o2.stdout)

    # ③ 完全沒記 → 明講
    rec("t-spec-b", "r1", False)
    o3 = lum("loop", "next", "t-spec-b")
    # ★斷言要咬到「那一段」,不是咬到任何含這句話的地方★:同一句也出現在「少了 --spec」
    # 的提示裡,只用子字串比對會被那一句滿足——翻紅釘實測:把整段拿掉,測試照樣全綠。
    # 今天第四次同型(前三次在別批),所以這裡比對的是★行首那一段★。
    check("★完全沒記要明講,不准靜默省略★(省略的話分不出是帳上沒記還是工具沒印)",
          any(l.startswith("  帳上沒記這個迴圈在審什麼") for l in o3.stdout.splitlines()),
          o3.stdout)

    # ④ 檔案不在了 → 要講出來
    snap.unlink()
    o4 = lum("loop", "next", "t-spec-a")
    check("★帳上有記但檔案不在了,要講出來★(不要遞一條死路給人)",
          "不在了" in o4.stdout, o4.stdout)

    # ★終止狀態不准說「下一輪要自己凍一份新的」★(同席 major,實測 escalate 狀態下
    # 會同時印「停掉這個編號」和「下一輪要自己凍」,兩句直接打架)。
    # light 帳抓到 major 就永久進 escalate,拿來當現場。
    rep_major = root / "r1-major.md"
    rep_major.write_text("severity: major\n\nseverity: major\n一條\n  引句:「這是一句夠長的逐字引句拿來當錨」\n  blocking:是\n",
                         encoding="utf-8")
    import hashlib as _h
    lum("canary", "record", "none", "--loop", "t-spec-esc", "--auditor", "通才",
        "--severity", "major", "--findings", "1", "--report", str(rep_major),
        "--tier", "light", "--orchestrator", "claude",
        "--spec", str(snap2), "--snapshot", str(snap2),
        "--reviewed", _h.sha256(snap2.read_bytes()).hexdigest())
    oe = lum("loop", "next", "t-spec-esc")
    check("★前置★ 現場成立:真的進了 escalate", "escalate" in oe.stdout, oe.stdout[:300])
    check("★終止狀態不准說「下一輪要自己凍一份新的」★(會跟「停掉這個編號」打架)",
          "自己凍一份新的" not in oe.stdout, oe.stdout)
    check("要改說沒有下一輪", "沒有下一輪" in oe.stdout, oe.stdout)

    # ★相對路徑要以 vault 所屬的 repo 根為錨,不是 cwd★(同席 major,實測:
    # 從 governance/ 底下不帶 --repo 呼叫,對一個確實存在的檔案印「這個檔案現在不在了」。
    # ★我原本的測試只用絕對暫存路徑,正好避開這個現場——席位說那是假綠覆蓋,對的。★)
    (root / ".git").mkdir(exist_ok=True)
    (root / "sub").mkdir(exist_ok=True)
    relsnap = root / "materials"
    relsnap.mkdir(exist_ok=True)
    (relsnap / "r1.patch").write_text("這是一句夠長的逐字引句拿來當錨\n", encoding="utf-8")
    # ★記帳要在 root 底下跑★:--spec 是相對路徑,記帳指令會去讀它算指紋,
    # 在別的 cwd 跑會讀不到而整筆失敗(現場搭不起來,測試就變成在測空氣)。
    rrel = sp.run([sys.executable, GRAPHCTL, "--vault", str(v), "canary", "record", "none",
                   "--loop", "t-spec-rel", "--round", "r1", "--auditor", "通才",
                   "--severity", "minor", "--findings", "1", "--report", str(rep),
                   "--tier", "standard", "--orchestrator", "claude",
                   "--spec", "materials/r1.patch", "--snapshot", "materials/r1.patch",
                   "--reviewed", _h.sha256((relsnap / "r1.patch").read_bytes()).hexdigest()],
                  capture_output=True, text=True, cwd=str(root))
    check("★前置★ 現場成立:相對路徑那筆真的記進去了", rrel.returncode == 0,
          rrel.stdout + rrel.stderr)
    orel = sp.run([sys.executable, GRAPHCTL, "--vault", str(v), "loop", "next", "t-spec-rel"],
                  capture_output=True, text=True, cwd=str(root / "sub"))
    check("★從子目錄、不帶 --repo,相對路徑不准誤報「檔案不見了」★",
          "審查材料" in orel.stdout and "不在了" not in orel.stdout, orel.stdout)

    # ★畸形的 spec_path 不准變成不能執行的指令★(代碼審 r1 通才席附註實測:
    # 帳裡那個欄位若是 list,會被直接塞進 f-string,印出 `--spec [1, 2, 3]`
    # ——不會炸,但「幫你補完指令」的承諾是空話。)
    led = v.parent / ".canary-log.jsonl"
    _lines = led.read_text(encoding="utf-8").splitlines()
    _lines.append(_j.dumps({"loop": "t-spec-bad", "round": "r1", "kind": "none",
                            "severity": "minor", "findings": 1, "tier": "standard",
                            "orchestrator": "claude", "spec_path": [1, 2, 3]},
                           ensure_ascii=False))
    led.write_text("\n".join(_lines) + "\n", encoding="utf-8")
    obad = lum("loop", "next", "t-spec-bad")
    check("★畸形的材料欄位不准被當成路徑印出去★",
          "[1, 2, 3]" not in obad.stdout, obad.stdout[:400])
    check("★而且要講「讀不動」不是「沒記」★(那兩件事使用者要分得出來)",
          "讀不動" in obad.stdout or "沒記這個迴圈在審什麼" in obad.stdout, obad.stdout[:400])

    # 機讀輸出也要有
    o5 = lum("loop", "next", "t-spec-a", "--json")
    d = _j.loads(o5.stdout)
    check("機讀輸出要有 reviewed_spec 三個欄位",
          set(("path", "round", "exists")) <= set(d.get("reviewed_spec", {})), o5.stdout[:300])
    check("檔案不在時 exists 要是 False", d["reviewed_spec"]["exists"] is False, o5.stdout[:300])
    import shutil as _sh
    _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_loop_next_shows_reviewed_spec")


def t_search_cjk_loose_fallback():
    """★2026-09-07:沒有空白的中文查詢,退成相鄰兩字一組★(Projects/中文無空白查詢回退_計劃)。

    背景:一串沒有空白的中文★結構上永遠查不到★——多詞回退要求「超過一個詞」,
    而沒有空白就是一個詞。CLAUDE.md 第一條紀律就是在教這件事,而一條紀律存在,
    就代表這個坑一直有人踩,踩的人是每個新 session 的 AI。

    ★這條守的是六件事★:
    ① 現場成立:沒有空白的中文查詢預設真的回 0(否則下面在測一個不存在的問題)
    ② ★預設關★——不帶旗標時行為必須一行不變。這是整個設計的安全前提:
       預設關的時候沒有任何呼叫端的行為改變,這點要機械可證,不是用嘴保證的。
    ③ 帶 --cjk-loose 才救得回來
    ④ ★不共用 --no-any★:那支旗標的語意有硬合約釘住只管多詞查詢。
       `--no-any --cjk-loose` 一起下,字對回退仍然要動。
    ⑤ ★fallback-only★:整串真的找得到時絕不回退(理由同多詞那條——
       打分以候選集為語料,擴召回會擾動所有既有查詢的排序)
    ⑥ ★字元域分兩件裁★:跑不跑回退只認漢字(假名/諺文在切詞器裡產不出字對);
       印不印「加空白」建議照舊涵蓋日韓——統一成漢字判定會靜默拿掉日韓查詢
       今天就有的那句提示,那是行為退步。

    ★翻紅釘★:把 `_fb_kind = "chars"` 那段拿掉 → ③ 翻紅;把預設值改成開 → ② 翻紅;
    把觸發條件改成 `any_terms and ...` → ④ 翻紅;把長度下限拿掉 → ⑥ 的短段那條翻紅;
    把字元域放寬到假名 → ⑥ 的純假名那條翻紅。
    """
    import subprocess as sp, tempfile as _tf
    import json as _j
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-cjkloose-"))
    v = root / "docs" / "demo-knowledge"
    for sub in ("Systems", "Projects"):
        (v / sub).mkdir(parents=True, exist_ok=True)
    def note(rel, body):
        (v / rel).write_text("---\ntype: system\nstatus: done\ntags:\n  - type/system\n---\n" + body,
                             encoding="utf-8")
    # 現場:查「訂單作廢點數」——整串不存在,但「訂單」「作廢」「點數」各自散在不同篇。
    # 這正是設計要處理的形態:概念都在圖譜裡,只是使用者黏成一串。
    note("Systems/alpha.md", "# alpha\n這篇講訂單怎麼建立。\n")
    note("Systems/beta.md", "# beta\n這篇講作廢的流程。\n")
    note("Systems/gamma.md", "# gamma\n這篇講點數怎麼算。\n")
    # 整串真的存在的一篇(⑤ 的現場)
    note("Systems/whole.md", "# whole\n這裡有一整串發票補登流程說明。\n")
    def lum(*a):
        return sp.run([sys.executable, GRAPHCTL, "--vault", str(v), *a],
                      capture_output=True, text=True)

    # ① 現場成立
    r0 = lum("search", "訂單作廢點數", "--files-only")
    check("★前置★ 現場成立:沒有空白的中文查詢預設真的回 0",
          ".md" not in r0.stdout, r0.stdout)
    check("★前置★ 現場成立:那幾個概念各自查得到(不是圖譜真的沒有)",
          all(".md" in lum("search", w, "--files-only").stdout for w in ("訂單", "作廢", "點數")),
          "有詞單獨查也是 0,那這題測不出東西")

    # ② 預設關:行為一行不變
    # ★這裡守的是「候選集與結果不變」,不是「行為一行不變」★
    # (代碼審 r1 外家否決席判 major,查證屬實:同一批還改了那句提示的措辭、
    #  以及全形空白分詞時不再印它——那兩個都在預設路徑上。舊寫法把宣稱寫得
    #  涵蓋不了自己的改動,而測試只檢查「加空白」還在,對那個宣稱沒有鑑別力。)
    check("★預設關:候選集與結果不變(一筆都不該回)★",
          ".md" not in r0.stdout and "放寬條件" not in r0.stderr, r0.stdout + r0.stderr)
    r0h = lum("search", "訂單作廢點數")   # 不帶 --files-only:機器消費端本來就不印提示
    check("預設關時,原本那句「加空白」的建議照舊要印", "加空白" in r0h.stderr, r0h.stderr[-300:])

    # ③ 帶旗標才動
    r1 = lum("search", "訂單作廢點數", "--cjk-loose", "--files-only")
    check("★帶 --cjk-loose 才救得回來★", ".md" in r1.stdout, r1.stdout + r1.stderr[-300:])
    check("★要明示整串一筆都沒有★(不講清楚就等於把「圖譜沒這東西」這個訊號吃掉)",
          "一筆都沒有" in r1.stderr, r1.stderr[-400:])

    # ④ 不共用 --no-any
    r2 = lum("search", "訂單作廢點數", "--cjk-loose", "--no-any", "--files-only")
    check("★--no-any 不准把字對回退一起關掉★(那支旗標的合約只管多詞查詢)",
          r2.stdout == r1.stdout, f"帶 --no-any:\n{r2.stdout}\n不帶:\n{r1.stdout}")

    # ⑤ fallback-only
    r3 = lum("search", "發票補登流程", "--cjk-loose", "--files-only")
    check("★前置★ 現場成立:整串「發票補登流程」本來就找得到",
          "whole.md" in r3.stdout, r3.stdout)
    check("★整串找得到就不准回退★(回退會擾動所有既有查詢的排序)",
          "放寬條件" not in r3.stderr, r3.stderr[-300:])

    # ⑥ 字元域:兩件事分開裁
    # ★不帶 --files-only★:那是機器消費端,提示本來就不印(既有慣例)
    rk = lum("search", "ひらがなだけのてすと", "--cjk-loose")
    check("★純假名不跑字對回退★(切詞器根本產不出字對,跑了只生永遠 0 命中的雜訊)",
          "放寬條件" not in rk.stderr, rk.stderr[-300:])
    check("★但純假名照舊要拿到「加空白」的建議★"
          "(那是跟文字系統無關的操作建議,拿掉是行為退步)",
          "加空白" in rk.stderr, rk.stderr[-300:])
    rh = lum("search", "한국어테스트입니다", "--cjk-loose")
    check("純諺文同上:不回退", "放寬條件" not in rh.stderr, rh.stderr[-300:])
    check("純諺文同上:建議照印", "加空白" in rh.stderr, rh.stderr[-300:])
    rs = lum("search", "訂單點", "--cjk-loose", "--files-only")
    check("★太短的漢字段不觸發★(兩三個字只切得出一兩組,一命中就爆量——"
          "跟「單字全庫召回」是同一種病)",
          "放寬條件" not in rs.stderr, rs.stderr[-300:])
    rm = lum("search", "日本語のテスト訂單作廢點數", "--cjk-loose", "--files-only")
    check("日文漢字假名混寫:只要有夠長的漢字段就回退,假名那幾段忽略",
          "放寬條件" in rm.stderr, rm.stderr[-300:])

    # 機讀三欄 + 比率
    rj = lum("search", "訂單作廢點數", "--cjk-loose", "--json")
    d = _j.loads(rj.stdout)
    check("★機讀輸出要直接給整串命中數★(機器端不必去解析提示文字)",
          d.get("phrase_hits") == 0, rj.stdout[:300])
    check("機讀輸出要說有沒有用到回退", d.get("loose_cjk_fallback") is True, rj.stdout[:300])
    check("機讀輸出要給每一組的覆蓋數",
          isinstance(d.get("char_pair_coverage"), dict) and d["char_pair_coverage"], rj.stdout[:300])
    check("★每筆結果要有「幾組裡命中幾組」★(查詢內可比;分數是以候選集為語料算的,不可跨查詢比)",
          all("char_pairs_hit" in r and "char_pairs_total" in r for r in d["results"]),
          rj.stdout[:300])
    rp = lum("search", "訂單作廢點數", "--cjk-loose")
    check("給人看的輸出也要有那個比率", "組裡命中" in rp.stdout, rp.stdout[:400])

    # ★切詞只准有一份實作★(代碼審 r1 架構對齊席判 blocking;規矩寫在 _el_query_tokens
    # 的說明裡:「重用 _rank_tokenize(禁第二份切詞實作)」)。這條用結構掃,不靠人自律。
    _src = (_P(GRAPHCTL).resolve().parent.parent / "scripts" / "lumos").read_text(encoding="utf-8")
    _i = _src.index("def _cjk_bigrams(")
    _body = _src[_i:_src.index("\n\n\n", _i)]
    check("★切字對要呼叫既有的切詞器,不准自己再切一份★",
          "_rank_tokenize(" in _body, _body[-400:])
    check("★而且不准留下手工滑窗的痕跡★(seg[i:i+2] 這種)",
          "[i:i + 2]" not in _body and "[i:i+2]" not in _body, _body[-400:])

    # ★--files-only 的格式不准被塞東西★(代碼審 r1 外家否決席:設計寫「每筆結果顯示比率」,
    # 而這條路沒有——它是機器消費端,有呼叫端在解析 `節點 (數字)`。宣稱因此縮窄成
    # 「給人看的兩種輸出有比率」,這條測試把「不准塞」釘住。)
    rf = lum("search", "訂單作廢點數", "--cjk-loose", "--files-only")
    check("★--files-only 是機器消費端,不准把比率塞進去★",
          "組裡命中" not in rf.stdout, rf.stdout[:300])
    for _ln in [x for x in rf.stdout.splitlines() if x.strip()]:
        check("--files-only 每行仍是「節點 (數字)」的老格式",
              _ln.rstrip().endswith(")") and ".md (" in _ln, _ln)
        break

    # ★擴充 B 以上不涵蓋,而說明文字要說到做到★(同席 minor)
    rext = lum("search", "𠀀𠀁𠀂𠀃", "--cjk-loose")
    check("★擴充 B 的漢字不進回退(跟排序切詞器共用同一條字元域規則,擴了會動到排序)★",
          "放寬條件" not in rext.stderr, rext.stderr[-300:])
    rhelp = lum("search", "--help")
    check("★旗標說明不准說「中文」★(宣稱的範圍不得大於實際做到的;擴充 B 沒涵蓋)",
          "漢字" in rhelp.stdout and "沒有空白的中文查不到" not in rhelp.stdout,
          [l for l in rhelp.stdout.splitlines() if "cjk-loose" in l])

    # ★長查詢要擋下來,而且要說為什麼★(代碼審 r1 通才席判 major,兩邊各自量過:
    # 成本是 O(字對數 × 篇數 × 篇幅),本庫 441 篇實測 300 字要 5 秒、3000 字要 48 秒,
    # 而這支旗標是給短問句用的。不做無聲截斷——那會讓人以為查完了。)
    _long = "".join(chr(0x4e00 + i) for i in range(200))
    rlong = lum("search", _long, "--cjk-loose")
    check("★太長的查詢不跑放寬比對★(成本隨字對數線性長,貼一整段會像掛住)",
          "放寬條件" not in rlong.stderr, rlong.stderr[-300:])
    check("★而且要講清楚是「太長」不是「查不到」★(無聲截斷會讓人以為查完了)",
          "太長" in rlong.stderr, rlong.stderr[-300:])

    # ★零寬字元不准讓兩條路同時無聲失效★(同席 minor,實測:夾一個 U+200B,
    # split() 不當它是空白(多詞回退不退),而「有沒有空白」若把它算成空白,
    # 字對回退的閘也被擋掉——使用者拿到沉默的 0 筆,連提示都沒有。)
    rz = lum("search", "訂單\u200b作廢點數", "--cjk-loose")
    check("★夾了看不見的零寬字元,仍要走得到放寬比對★(不然是沉默的 0 筆)",
          "放寬條件" in rz.stderr, rz.stderr[-300:])
    # ★這一條咬的是另一層★:零寬字元夾在中間會把連續漢字段★切斷★,兩半都不到長度下限
    # 就切不出任何一組。上面那條只驗得到「閘沒被擋掉」——實測拆掉切字對那一層它照樣綠,
    # 所以要一個「兩半都太短」的現場才有鑑別力(這是本批第三次發現斷言沒咬到目標層)。
    rz2 = lum("search", "訂單作\u200b廢點數", "--cjk-loose")
    check("★零寬字元把漢字段切成兩個太短的半段時,也要能切出組★",
          "放寬條件" in rz2.stderr, rz2.stderr[-300:])

    # ★同一個建議不准印兩次★(同席 minor:字對回退觸發但每組覆蓋都 0 時,
    # 結果是 0 筆,於是「加空白」那句又被印一次,連指令範例都一模一樣。)
    rdup = lum("search", "龘靐齉爩鬱麤", "--cjk-loose")
    check("★「加空白」的建議最多印一次★", rdup.stderr.count("加空白") <= 1,
          f"印了 {rdup.stderr.count('加空白')} 次\n{rdup.stderr[-400:]}")

    # 順手修的既有洞:全形空白
    rw = lum("search", "訂單　作廢　點數")
    check("★全形空白分詞的查詢,不准同時說「已經分詞查過」又說「你沒有空白」★"
          "(這兩行互相矛盾;不是本案造成的,但既然動同一個判準就順手修)",
          not ("多詞回退" in rw.stderr and "沒有空白" in rw.stderr), rw.stderr[-400:])
    import shutil as _sh
    _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_search_cjk_loose_fallback")


def t_search_multiword_fallback_is_default_and_only_on_zero():
    """★2026-08-02:多詞查詢回退(Projects/檢索多詞回退_計劃 M1)★。

    背景:候選階段是整串子字串比對,`search "甲 乙 丙"` 只要那三個字沒連在一起出現過
    就是 0 候選——而 BM25F 本身完全會處理多詞,壞的是前面撈候選那道關卡。

    ★2026-08-03 人裁翻預設★:回退改為預設開,`--no-any` 逃生。證據見
    Projects/檢索多詞回退_計劃 M4(nDCG@5 0→0.767、MRR 0.95、第一名必看 7/10;
    對照組 5 題逐檔完全相同)。★本測試的 ② 因此從「預設必須維持 0」改成
    「`--no-any` 必須維持 0」——★方向相反,是刻意的行為變更,不是弱化★。

    ★這條測試守的是三件事,缺一不可★:
    ① 預設能把「原本 0 候選」的多詞查詢救回來(修好了沒)
    ② ★`--no-any` 必須回到舊行為(0 候選)★——逃生口要真的逃得掉
    ③ ★fallback-only:片語真的存在時,回退絕不能觸發★
       這條最重要。若寫成「永遠 OR」,`_rank_score_candidates` 的 N/df/avgdl
       ★以候選集為語料★,擴召回會擾動所有既有查詢的排序——零回歸就不成立了。

    ★翻紅釘★:拿掉回退整段 → ① 翻紅;把 `if not _fb_seen:` 拿掉(變成永遠 OR)
    → ③ 翻紅(存在片語的查詢會多撈到只含單詞的檔);把 `--no-any` 接線拿掉
    → ② 翻紅(逃生口失效)。"""
    import subprocess as sp, tempfile as _tf
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-mwfb-"))
    v = root / "docs" / "demo-knowledge"
    for sub in ("Systems", "Projects", "Issues", "Verification", "MOC"):
        (v / sub).mkdir(parents=True, exist_ok=True)
    def note(rel, body):
        (v / rel).write_text("---\ntype: system\nstatus: done\ntags:\n  - type/system\n---\n" + body,
                             encoding="utf-8")
    # alpha 有「甲」與「乙」但★不相鄰★;beta 只有「甲」(→ ① 的現場)
    # gamma 含★多詞且連續★的片語「丙 丁」;delta 只含「丙」(→ ③ 的現場)
    # ★③ 的現場第一版是錯的,記為教訓(本專案第 12 次撞「測試假綠」)★:原本用「丙丁」
    # (單一 token、中間無空白)當片語,於是 `len(_fb_terms) > 1` 這道閘直接判假、
    # OR 路徑★一次都沒被執行★——把 fallback-only 守衛拿掉(改成永遠 OR)那個翻紅釘
    # ★照樣全綠★。這正是 Systems/測試假綠形態 第④型「現場走不到被測分支」,
    # 而且是這條測試自己犯的。要驗「不得偷偷 OR」,現場必須★真的是多詞★,
    # 而且要存在一個「只含其中一詞」的檔可被誤撈,否則沒有鑑別力。
    note("Systems/alpha.md", "# alpha\n甲的說明在這裡。\n另一段講乙的事。\n")
    note("Systems/beta.md", "# beta\n只提到甲,沒有別的。\n")
    note("Systems/gamma.md", "# gamma\n這裡有連續的 丙 丁 片語。\n")
    note("Systems/delta.md", "# delta\n這裡只提到丙,沒有另一個字。\n")
    def lum(*a):
        return sp.run([sys.executable, GRAPHCTL, "--vault", str(v), *a],
                      capture_output=True, text=True)

    # ★前置★ 現場成立:單詞查詢本來就找得到(否則下面在測一個壞掉的 vault)
    r = lum("search", "甲", "--files-only")
    check("★前置★ 現場成立:單詞「甲」找得到 2 篇", r.stdout.count(".md") == 2, r.stdout)

    # ② --no-any 逃生:回到舊行為
    r = lum("search", "甲 乙", "--no-any", "--files-only")
    check("★--no-any 必須回到舊行為(0 候選)——逃生口要真的逃得掉★",
          "候選 0" in r.stdout or ".md" not in r.stdout, r.stdout)

    # ① 預設就救得回來(2026-08-03 起)
    r = lum("search", "甲 乙", "--files-only")
    check("★預設:原本 0 候選的多詞查詢救得回來★", "alpha.md" in r.stdout, r.stdout)
    check("★用 OR 不是 AND(只含「甲」的 beta 也該進候選)★", "beta.md" in r.stdout, r.stdout)
    r_flag = lum("search", "甲 乙", "--any", "--files-only")
    check("★`--any` 保留相容:帶不帶結果必須一樣(它已是預設,不得變成別的意思)★",
          r_flag.stdout == r.stdout, f"預設:\n{r.stdout}\n--any:\n{r_flag.stdout}")

    # ③ ★fallback-only★:片語真的存在時不得回退
    r_plain = lum("search", "丙 丁", "--no-any", "--files-only")
    check("★前置★ 現場成立:多詞片語「丙 丁」本來就找得到(否則③在測一個不成立的現場)",
          "gamma.md" in r_plain.stdout, r_plain.stdout)
    check("★前置★ 現場成立:它★真的是多詞★——存在一個只含單詞的 delta,"
          "若偷偷 OR 就會被誤撈進來,這樣③才驗得出東西",
          "delta.md" not in r_plain.stdout, r_plain.stdout)
    r_any = lum("search", "丙 丁", "--files-only")
    check("★fallback-only:片語存在時,結果必須與關掉回退完全相同(沒有偷偷擴召回)★",
          sorted(l for l in r_any.stdout.splitlines() if ".md" in l)
          == sorted(l for l in r_plain.stdout.splitlines() if ".md" in l),
          f"plain:\n{r_plain.stdout}\nany:\n{r_any.stdout}")

    # 單詞:無多詞可拆,開關都不影響
    r1 = lum("search", "甲", "--files-only")
    r2 = lum("search", "甲", "--no-any", "--files-only")
    check("★單詞查詢開不開回退都一樣(沒有多詞可拆)★", r1.stdout == r2.stdout,
          f"{r1.stdout}\n---\n{r2.stdout}")

    # --regex 不受影響
    r = lum("search", "甲|乙", "--regex", "--files-only")
    check("★--regex 不得走回退(候選語意不同)★",
          r.returncode == 0 and "多詞回退" not in r.stderr, f"rc={r.returncode}\n{r.stderr[:200]}")


def t_impact_contract_risk_axis():
    """[標籤結構優化 2026-08-05]risk/ 家族接 impact 固定席——risk 標(金流/對外送出/不可逆/
    守衛面)的節點被 diff 碰到時分類(★2026-08-24 起 RISK 類 indirect 不再保送——見 t_impact_hard_pin_lane★);本測試只驗 _impact_contract 分類值席(★RISK·值★),light 硬否決的 honor-system 有了
    機械眼線。軸序:IRREVERSIBLE > INVARIANT > RISK(合約仍優先)。
    翻紅釘:拔 risk 軸 → ①翻紅。"""
    m = _load_lumos_module()
    class _N:
        def __init__(self, fields):
            self.fields = fields
            self.stem = "x"
    # 只有 risk 標 → contract=RISK·金流
    n1 = _N({"tags": ["type/system", "risk/金流"], "summary": "KEY:x"})
    c1, _ = m._impact_contract(n1)
    check("★risk 標節點=固定席資格(RISK·金流)★", c1 == "RISK·金流", repr(c1))
    # INVARIANT 優先於 risk
    n2 = _N({"tags": ["type/system", "risk/金流"],
             "summary": "KEY:★INVARIANT★ 某合約 [test:t_x]"})
    c2, _ = m._impact_contract(n2)
    check("合約軸優先於 risk 軸", c2 == "INVARIANT", repr(c2))
    # 無任何標 → None(行為不變)
    n3 = _N({"tags": ["type/system"], "summary": "KEY:x"})
    c3, _ = m._impact_contract(n3)
    check("無標節點行為不變(None)", c3 is None, repr(c3))


def t_context_header_extra_tag_families():
    """[標籤結構優化 2026-08-05,Enzo:「是給你看的」]context 頭部顯示 type/status 以外的
    tag 家族(priority/scope/feature/area/flag/risk)——實測 gap:節點標了 priority/P1,
    進場 context 頭部完全不顯,寫給 AI 看的資訊在 AI 的主要讀路徑上隱形。
    翻紅釘:拔頭部彙總 → ①翻紅。"""
    v = mkvault()
    (v / "Issues").mkdir(exist_ok=True)
    (v / "Issues" / "標籤展示.md").write_text(
        "---\ntype: issue\nstatus: open\ncreated: 2026-08-01\nupdated: 2026-08-01\n"
        "tags:\n  - type/issue\n  - status/open\n  - priority/P1\n  - scope/pointsmall\n"
        "  - flag/do-not-modify\nsummary: |-\n  KEY:x\n---\n# 標籤展示\n", encoding="utf-8")
    r = run(v, "context", "Issues/標籤展示", "--brief")
    head = "\n".join(r.stdout.splitlines()[:4])
    check("★context 頭部顯示 priority/scope/flag 家族★",
          "priority:P1" in head and "scope:pointsmall" in head and "flag:do-not-modify" in head,
          head)
    (v / "Issues" / "素節點.md").write_text(
        "---\ntype: issue\nstatus: open\ncreated: 2026-08-01\nupdated: 2026-08-01\n"
        "tags:\n  - type/issue\n  - status/open\nsummary: |-\n  KEY:x\n---\n# 素節點\n",
        encoding="utf-8")
    r2 = run(v, "context", "Issues/素節點", "--brief")
    check("無額外家族時頭部不變(零噪音)", r2.returncode == 0
          and "priority" not in r2.stdout.splitlines()[1], r2.stdout[:150])


def t_lint_tag_value_enums():
    """[標籤結構優化 2026-08-05]值域執法——Landmark 實測野化(status 13 值/FLAG 50+ 自由文字)。
    cutoff 制(同 aliases 宣告制,created ≥ 2026-08-06 的新節點才擋,舊帳不回溯):
    ①status 依 type 給合法值集 ②summary FLAG: 行收回 TECHNICAL/DECISION/ORIGIN 三值
    ③priority tag 只認 P0-P3 ④risk tag 只認 金流/對外送出/不可逆/守衛面。
    翻紅釘:拔 enum 檢查 → 各斷言翻紅。"""
    v = mkvault()
    def mk(name, fm_extra, summary="  KEY:x"):
        (v / "Systems" / f"{name}.md").write_text(
            f"---\ntype: system\nstatus: doing\ncreated: 2026-08-06\nupdated: 2026-08-06\n"
            f"aliases: []\n{fm_extra}tags:\n  - type/system\nsummary: |-\n{summary}\n---\n# {name}\n",
            encoding="utf-8")
    # status 非法值
    (v / "Systems" / "壞status.md").write_text(
        "---\ntype: system\nstatus: shipping\ncreated: 2026-08-06\nupdated: 2026-08-06\n"
        "aliases: []\ntags:\n  - type/system\nsummary: |-\n  KEY:x\n---\n# 壞status\n", encoding="utf-8")
    r = run(v, "lint", "壞status")
    check("★新節點 status 非法值=lint error★", r.returncode == 1 and "status" in r.stdout, r.stdout[:200])
    # FLAG 野值(issue)
    (v / "Issues").mkdir(exist_ok=True)
    (v / "Issues" / "壞FLAG.md").write_text(
        "---\ntype: issue\nstatus: open\ncreated: 2026-08-06\nupdated: 2026-08-06\n"
        "aliases: []\ntags:\n  - type/issue\nsummary: |-\n  FLAG:P2已解決\n  KEY:x\n---\n# 壞FLAG\n",
        encoding="utf-8")
    r2 = run(v, "lint", "壞FLAG")
    check("★新節點 FLAG 野值=lint error(收回三值,內容移 KEY 行)★",
          r2.returncode == 1 and "FLAG" in r2.stdout, r2.stdout[:200])
    # priority 野值
    mk("壞priority", "")
    p = v / "Systems" / "壞priority.md"
    p.write_text(p.read_text(encoding="utf-8").replace("  - type/system", "  - type/system\n  - priority/urgent"), encoding="utf-8")
    r3 = run(v, "lint", "壞priority")
    check("★priority 只認 P0-P3★", r3.returncode == 1 and "priority" in r3.stdout, r3.stdout[:200])
    # 合法組合全過
    mk("好節點", "")
    g = v / "Systems" / "好節點.md"
    g.write_text(g.read_text(encoding="utf-8").replace("  - type/system", "  - type/system\n  - priority/P1\n  - risk/金流\n  - scope/points"), encoding="utf-8")
    check("合法值全過(priority/P1+risk/金流+scope 自由值)", run(v, "lint", "好節點").returncode == 0, "")
    # 舊帳不回溯
    (v / "Systems" / "舊野值.md").write_text(
        "---\ntype: system\nstatus: shipping\ncreated: 2026-08-01\nupdated: 2026-08-01\n"
        "tags:\n  - type/system\nsummary: |-\n  FLAG:隨便寫\n  KEY:x\n---\n# 舊野值\n", encoding="utf-8")
    check("舊帳(cutoff 前)不回溯", run(v, "lint", "舊野值").returncode == 0, "")


def t_lint_scope_policy():
    """[工具分類 2026-09-08]scope 家族值域宣告制——工具鏈自己按「研究方向」分九類,每篇節點掛一個
    scope/<類> 主標籤。守衛只在專案於 .lumos/config.json 宣告 scope 區塊時才唸(消費專案沒宣告=
    零噪音,行為不變),而且只 warning 不擋:沒掛(required)/值不在表內/掛超過兩個;MOC 豁免;
    不走 created cutoff(全圖已回填,新節點漏掛就該被唸)。翻紅釘:拔 _scope_policy 檢查 → ①③④翻紅。"""
    import json as _j
    v = mkvault()

    def mk(name, tags=""):
        (v / "Systems" / f"{name}.md").write_text(
            f"---\ntype: system\nstatus: doing\ncreated: 2026-09-08\nupdated: 2026-09-08\n"
            f"aliases: []\ntags:\n  - type/system\n{tags}summary: |-\n  KEY:x\n---\n# {name}\n",
            encoding="utf-8")

    mk("沒掛")
    r0 = run(v, "lint", "沒掛")
    check("沒宣告 scope 區塊=零噪音(消費專案行為不變)", r0.returncode == 0 and "scope/" not in r0.stdout, r0.stdout[:200])
    (v.parent / ".lumos").mkdir(exist_ok=True)
    cfg = v.parent / ".lumos" / "config.json"
    cfg.write_text(_j.dumps({"scope": {"values": ["retrieval", "evals", "platform"], "required": True}}), encoding="utf-8")
    r1 = run(v, "lint", "沒掛")
    check("★宣告後沒掛 scope=warning、rc 仍 0★", r1.returncode == 0 and "沒掛 scope/" in r1.stdout, r1.stdout[:300])
    mk("野值", "  - scope/whatever\n")
    r2 = run(v, "lint", "野值")
    check("★值不在宣告表=warning★", r2.returncode == 0 and "whatever" in r2.stdout and "宣告的值域" in r2.stdout, r2.stdout[:300])
    mk("三個", "  - scope/retrieval\n  - scope/evals\n  - scope/platform\n")
    r3 = run(v, "lint", "三個")
    check("★掛超過兩個=warning(一篇一個主類)★", r3.returncode == 0 and "3 個 scope/" in r3.stdout, r3.stdout[:300])
    mk("剛好", "  - scope/retrieval\n")
    r4 = run(v, "lint", "剛好")
    check("合法一個=零警告", r4.returncode == 0 and "scope/" not in r4.stdout, r4.stdout[:200])
    mk("兩個橫跨", "  - scope/retrieval\n  - scope/evals\n")
    r5 = run(v, "lint", "兩個橫跨")
    check("兩個(真橫跨)放行不唸", r5.returncode == 0 and "scope/" not in r5.stdout, r5.stdout[:200])
    r6 = run(v, "lint", "MOC/idx")
    check("MOC 豁免", r6.returncode == 0 and "scope/" not in r6.stdout, r6.stdout[:200])
    cfg.write_text(_j.dumps({"scope": {"values": ["retrieval"], "required": False}}), encoding="utf-8")
    r7 = run(v, "lint", "沒掛")
    check("required:false 時沒掛不唸", r7.returncode == 0 and "沒掛 scope/" not in r7.stdout, r7.stdout[:200])
    r8 = run(v, "lint", "野值")
    check("required:false 仍唸野值", r8.returncode == 0 and "whatever" in r8.stdout, r8.stdout[:200])


def t_canary_type_probe_fields():
    """[D 前置 2026-08-05,Enzo 裁]植入型別與探針結果結構化——原散文 note 不可重算,
    攢十輪也是考古材料。record 加 --canary-type/--probe 選配欄(T1 慣例:不給不寫鍵、
    行為不變);canary-stats 加型別×探針×caught 表。D 本體開工條件=帶型別記錄攢滿 15 筆
    (可重算,同防浮動條款款式)。翻紅釘:拔欄位寫入 → 落帳斷言翻紅。"""
    import json as _j
    v = mkvault()
    lid = f"ct-{_M1U}"
    run(v, "canary", "record", "caught", "--report", _sevrep(v.parent), "--loop", lid, "--auditor", "s1", "--severity", "minor",
        "--canary-type", "resource", "--probe", "recraft2-fail", expect_rc=0)
    run(v, "canary", "record", "missed", "--report", _sevrep(v.parent), "--loop", lid, "--auditor", "s2", "--severity", "minor",
        "--canary-type", "off-by-one", "--probe", "pass", expect_rc=0)
    run(v, "canary", "record", "caught", "--report", _sevrep(v.parent), "--loop", lid, "--auditor", "s3", "--severity", "minor", expect_rc=0)
    recs = [_j.loads(l) for l in (v.parent / ".canary-log.jsonl").read_text(encoding="utf-8").splitlines()
            if l.strip() and _j.loads(l).get("loop") == lid]
    check("★--canary-type/--probe 落帳★", recs[0].get("canary_type") == "resource"
          and recs[0].get("probe") == "recraft2-fail", str(recs[0])[:200])
    check("★不給不寫鍵(相容鐵則)★", "canary_type" not in recs[2] and "probe" not in recs[2],
          str(recs[2])[:200])
    r = run(v, "loop", "canary-stats", lid)
    check("★canary-stats 型別表:型別×探針×caught 可讀★", r.returncode == 0
          and "resource" in r.stdout and "recraft2-fail" in r.stdout and "off-by-one" in r.stdout,
          r.stdout[:400])


def t_panel_k2_and_probe():
    """[A 案落地](plan:Projects/panel收斂判準改革_計劃;design-loop r1+r2 已收斂)

    ①K=2:cutoff(2026-08-06,env LUMOS_PANEL_K2_CUTOFF 可覆寫)起的新 panel loop,
      收斂=★最後兩輪各自★過三條合取;單一乾淨輪 FAIL(訊息帶 K=2)。
    ②舊帳不回溯:首筆 ts < cutoff 的 loop 沿 K=1(env 拉高 cutoff 模擬)。
    ③抽查判定(e'):PASS 時印決定性判定——sha256(loop_id+判定輪 token 集)%2,
      任何人可重算;兩次呼叫同值(冪等)。
    ④撤銷自動化:PASS 後抽查輪(probe-*)冒 major → 重問 gate 自然 FAIL(K=2 窗滑入髒輪)。
    翻紅釘:拔 K=2 窗 → ①翻紅;拔 cutoff 判定 → ②翻紅。"""
    import subprocess as _sp
    import os as _os
    v = mkvault()
    envK2 = dict(_os.environ, LUMOS_PANEL_K2_CUTOFF="2000-01-01")   # 讓「今天的 loop」吃新制
    def runk2(*a):
        return _sp.run([sys.executable, GRAPHCTL, "--vault", str(v), *a],
                       capture_output=True, text=True, env=envK2)
    lid = f"k2a-{_M1U}"
    def clean_round(rid):
        for aud in ("s1", "s2"):
            r = runk2("canary", "record", "caught", "--loop", lid, "--round", rid,
                      "--auditor", aud, "--severity", "minor", "--report", _sevrep(v.parent),
                      *((("--capture-counts", "1"),)[0] if aud == "s1" else ()))
            assert r.returncode == 0, r.stderr
    clean_round("r1")
    g1 = runk2("loop", "status", lid, "--gate", "--panel", "--repo", str(v.parent))
    check("★K=2:單一乾淨輪 FAIL 且訊息帶 K=2★", g1.returncode == 1 and "K=2" in g1.stdout,
          f"rc={g1.returncode}\n{g1.stdout[:400]}")
    clean_round("r2")
    g2 = runk2("loop", "status", lid, "--gate", "--panel", "--repo", str(v.parent))
    check("★K=2:連續兩乾淨輪 PASS★", g2.returncode == 0, f"rc={g2.returncode}\n{g2.stdout[:400]}")
    check("★PASS 印決定性抽查判定(應抽/免抽)★", "抽查" in g2.stdout, g2.stdout[:400])
    g2b = runk2("loop", "status", lid, "--gate", "--panel", "--repo", str(v.parent))
    line = [l for l in g2.stdout.splitlines() if "抽查" in l]
    lineb = [l for l in g2b.stdout.splitlines() if "抽查" in l]
    check("抽查判定冪等(兩次呼叫同值=可重算)", line and line == lineb, f"{line} vs {lineb}")
    # ④ 撤銷自動化:抽查輪冒 major → 窗滑入 → FAIL
    r = runk2("canary", "record", "caught", "--loop", lid, "--round", "probe-r3",
              "--auditor", "s1", "--severity", "major", "--capture-counts", "1",
              "--report", _sevrep(v.parent))
    assert r.returncode == 0, r.stderr
    r2 = runk2("canary", "record", "caught", "--loop", lid, "--round", "probe-r3",
               "--auditor", "s2", "--severity", "minor", "--report", _sevrep(v.parent))
    g3 = runk2("loop", "status", lid, "--gate", "--panel", "--repo", str(v.parent))
    check("★抽查輪冒 major → gate 自然撤銷 PASS(FAIL)★", g3.returncode == 1,
          f"rc={g3.returncode}\n{g3.stdout[:300]}")
    # ② 舊帳不回溯(cutoff 拉到未來 → 今天的 loop=舊制 K=1)
    envOld = dict(_os.environ, LUMOS_PANEL_K2_CUTOFF="9999-12-31")
    lid2 = f"k2b-{_M1U}"
    for aud, extra in (("s1", ("--capture-counts", "1")), ("s2", ())):
        _sp.run([sys.executable, GRAPHCTL, "--vault", str(v), "canary", "record", "caught",
                 "--loop", lid2, "--round", "r1", "--auditor", aud, "--severity", "minor",
                 "--report", _sevrep(v.parent), *extra],
                capture_output=True, text=True, env=envOld)
    gold = _sp.run([sys.executable, GRAPHCTL, "--vault", str(v), "loop", "status", lid2,
                    "--gate", "--panel", "--repo", str(v.parent)],
                   capture_output=True, text=True, env=envOld)
    check("★舊帳不回溯:cutoff 前 loop 單乾淨輪照舊 PASS(K=1)★", gold.returncode == 0,
          f"rc={gold.returncode}\n{gold.stdout[:300]}")


def t_pitfalls_diff_skips_review_report_artifacts():
    """[2026-08-05 C 慣例實戰首擋]歸檔的審計證物(governance/review-reports/ 下的席報告與
    canary 快照 .patch——裡面★故意★埋著資源/併發 bug)被 pitfalls --diff 當成代碼掃,
    tier 直接 high、push 被自己的留痕擋下。修=掃描排除 governance/review-reports/ 路徑
    (證物是文字紀錄,不是要合入的碼)。收緊釘:review-reports 外的同型 .patch/.py 照掃。"""
    import subprocess as _sp
    with tempfile.TemporaryDirectory() as d:
        g = lambda *a: _sp.run(["git", *a], cwd=d, capture_output=True, text=True)
        g("init", "-q", "-b", "main")
        g("config", "user.email", "t@t.t")
        g("config", "user.name", "t")
        (Path(d) / "README.md").write_text("init\n", encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "init")
        g("checkout", "-qb", "feat")
        rr = Path(d) / "governance" / "review-reports" / "code-x"
        rr.mkdir(parents=True)
        (rr / "r1-snapshot.patch").write_text(
            "+++ b/app.py\n+import requests\n+fh = open('x')\n+requests.post('http://x')\n",
            encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "archive artifacts")
        r = _sp.run([sys.executable, GRAPHCTL, "pitfalls", "--diff", "main..HEAD",
                     "--no-lint", "--json", "--repo", d], capture_output=True, text=True)
        import json as _j
        data = _j.loads([l for l in r.stdout.splitlines() if l.strip().startswith("{")][0])
        check("★review-reports 下的證物不掃(tier 不因歸檔變 high)★",
              data.get("tier") != "high" and not data.get("claims"),
              f"tier={data.get('tier')} claims={data.get('claims')}")
        # 收緊釘:同內容放在 review-reports 外照掃
        (Path(d) / "app_real.py").write_text("import requests\nrequests.post('http://x')\n",
                                             encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "real code")
        r2 = _sp.run([sys.executable, GRAPHCTL, "pitfalls", "--diff", "main..HEAD",
                      "--no-lint", "--json", "--repo", d], capture_output=True, text=True)
        data2 = _j.loads([l for l in r2.stdout.splitlines() if l.strip().startswith("{")][0])
        check("★收緊釘:真代碼照掃(排除不外溢)★", data2.get("tier") == "high",
              f"tier={data2.get('tier')}")


def t_pitfalls_diff_skips_bookkeeping_ledgers():
    """[2026-08-11 遞迴誤判實錄]簿記帳(docs/.governance-log.jsonl 等)被 pitfalls --diff
    當代碼掃——治理帳裡記的 skip 理由本身在★描述★「pitfalls 命中 open(...)」,掃描器
    掃到自己的歷史紀錄再次命中,tier 變 high 擋 push,只好再 skip 一次、再寫一行理由進
    治理帳……自我餵食的迴圈,實測已誤觸發 9 次。修=比照 review-reports 排除簿記檔白名單
    (與 code-loop 留痕豁免共用 _BOOKKEEPING_* 常數,避免兩處漂移)。收緊釘:同內容在白名單
    外照掃。"""
    import subprocess as _sp
    with tempfile.TemporaryDirectory() as d:
        g = lambda *a: _sp.run(["git", *a], cwd=d, capture_output=True, text=True)
        g("init", "-q", "-b", "main")
        g("config", "user.email", "t@t.t")
        g("config", "user.name", "t")
        (Path(d) / "README.md").write_text("init\n", encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "init")
        g("checkout", "-qb", "feat")
        led = Path(d) / "docs"
        led.mkdir(parents=True)
        # 治理帳一行:理由文字裡引用了會觸發 [資源] pattern 的字樣(真實形態)
        (led / ".governance-log.jsonl").write_text(
            '{"gate": "code-loop", "kind": "skipped", "detail": "假陽性:命中 fh = open(\'x\') '
            '——one-shot 程序退出即釋放"}\n', encoding="utf-8")
        (Path(d) / "governance" / "code-loop").mkdir(parents=True)
        (Path(d) / "governance" / "code-loop" / "main.json").write_text(
            '{"note": "fh = open(\'y\') 假陽"}\n', encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "ledger append")
        r = _sp.run([sys.executable, GRAPHCTL, "pitfalls", "--diff", "main..HEAD",
                     "--no-lint", "--json", "--repo", d], capture_output=True, text=True)
        import json as _j
        data = _j.loads([l for l in r.stdout.splitlines() if l.strip().startswith("{")][0])
        check("★簿記帳不掃(治理帳/code-loop 留痕不該把自己的理由掃成新命中)★",
              data.get("tier") != "high" and not data.get("claims"),
              f"tier={data.get('tier')} claims={data.get('claims')}")
        # 收緊釘:同內容在白名單外照掃
        (Path(d) / "app_real.py").write_text("fh = open('x')\n", encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "real code")
        r2 = _sp.run([sys.executable, GRAPHCTL, "pitfalls", "--diff", "main..HEAD",
                      "--no-lint", "--json", "--repo", d], capture_output=True, text=True)
        data2 = _j.loads([l for l in r2.stdout.splitlines() if l.strip().startswith("{")][0])
        check("★收緊釘:真代碼照掃(排除不外溢)★",
              any(c.get("file") == "app_real.py" for c in (data2.get("claims") or [])),
              f"claims={data2.get('claims')}")


def t_lint_decisions_nested_list_not_false_positive():
    """[Landmark 回填實戰抓到 2026-08-05]lint 的 decisions 結構守衛把 alternatives_considered
    ★巢狀清單★的 - 項也算進原始條數(raw=5 vs parsed=2)→照 ADR 規範寫 alternatives 清單
    反而被誤報「結構壞損」。修=原始計數只認 entry 縮排層(^␣␣-),巢狀(≥4 空格)不計。
    收緊釘:真壞型(sibling 被吞成 content 空)照樣要抓。"""
    v = mkvault()
    (v / "Systems" / "正規ADR.md").write_text(
        "---\ntype: system\nstatus: done\ncreated: 2026-08-01\nupdated: 2026-08-01\n"
        "tags:\n  - type/system\nsummary: |-\n  KEY:x\n"
        "decisions:\n"
        "  - content: 選 A 方案\n"
        "    context: 背景\n"
        "    alternatives_considered:\n"
        "      - B 方案:太貴\n"
        "      - C 方案:太慢\n"
        "      - D 方案:不相容\n"
        "    why_chosen: 便宜\n"
        "    trade_offs: 要維護\n"
        "    decided: 2026-08-01\n"
        "    valid: true\n"
        "  - content: 第二條決策\n"
        "    decided: 2026-08-01\n"
        "    valid: true\n"
        "---\n# 正規ADR\n", encoding="utf-8")
    r = run(v, "lint", "正規ADR")
    check("★照 ADR 規範的巢狀 alternatives 清單不得誤報結構壞損★", r.returncode == 0,
          f"rc={r.returncode}\n{r.stdout[:300]}")
    # 收緊釘:真壞型(id 縮排吞進 content block→content 空)照樣抓
    (v / "Systems" / "真壞型.md").write_text(
        "---\ntype: system\nstatus: done\ncreated: 2026-08-01\nupdated: 2026-08-01\n"
        "tags:\n  - type/system\nsummary: |-\n  KEY:x\n"
        "decisions:\n"
        "  - 純字串不是dict\n"
        "  - content: 好的\n"
        "    decided: 2026-08-01\n"
        "    valid: true\n"
        "---\n# 真壞型\n", encoding="utf-8")
    r2 = run(v, "lint", "真壞型")
    check("★收緊釘:entry 非 dict 被靜默丟(raw 2/parsed 1)照樣報★", r2.returncode == 1
          and "decisions" in r2.stdout, f"rc={r2.returncode}\n{r2.stdout[:200]}")


def _nl_vault(gate=None, raw_cfg=None):
    """筆記欄位關卡補齊的測試圖譜:設定檔放在圖譜上一層(standalone 圖譜的 repo 根)。
    gate=None 且 raw_cfg=None → 不寫設定檔(沒設)。raw_cfg 直接寫進 config.json 原文。"""
    import json as _j
    v = mkvault()
    root = v.parent
    if raw_cfg is not None or gate is not None:
        (root / ".lumos").mkdir(exist_ok=True)
        txt = raw_cfg if raw_cfg is not None else _j.dumps({"note_lint": {"gate": gate}})
        (root / ".lumos" / "config.json").write_text(txt, encoding="utf-8")
    return v


def _nl_note(v, sub, name, fm):
    """寫一篇筆記;fm 是開頭欄位(不含 ---)。"""
    (v / sub / f"{name}.md").write_text(f"---\n{fm}---\n# {name}\n", encoding="utf-8")


_NL_OK_SYS = ("type: system\nstatus: doing\ncreated: 2026-09-26\nupdated: 2026-09-26\naliases: []\n"
              "tags:\n  - type/system\n  - status/doing\nsummary: |-\n  KEY:x\n")


def t_lint_status_required():
    """[S6] 筆記欄位關卡補齊:system/project/verification/issue 沒填 status 或寫成空字串 → 新規則報出來、講允許的值。
    出身:2026-09-25 盤點——status 沒填完全不擋(值域檢查只在有值時比)。翻紅釘:拿掉 status 必填 → ②紅。"""
    print("t_lint_status_required")
    v = _nl_vault("on")
    _nl_note(v, "Systems", "有狀態", _NL_OK_SYS)
    check("① 現場成立:欄位齊全的 system 通過", run(v, "lint", "有狀態").returncode == 0, run(v, "lint", "有狀態").stdout[-300:])
    _nl_note(v, "Systems", "沒狀態", _NL_OK_SYS.replace("status: doing\n", "").replace("  - status/doing\n", ""))
    r = run(v, "lint", "沒狀態")
    check("② 沒填 status → 報錯並列出允許的值", r.returncode == 1 and "status" in r.stdout and "doing" in r.stdout, r.stdout[-400:])
    _nl_note(v, "Systems", "空狀態", _NL_OK_SYS.replace("status: doing\n", "status: \"  \"\n").replace("  - status/doing\n", ""))
    r = run(v, "lint", "空狀態")
    check("③ status 寫成空白字串也算沒填", r.returncode == 1 and "status" in r.stdout, r.stdout[-400:])
    for t in ("project", "verification", "issue"):
        sub = {"project": "Projects", "verification": "Verification", "issue": "Systems"}[t]
        _nl_note(v, sub, f"沒狀態{t}", f"type: {t}\ncreated: 2026-09-26\nupdated: 2026-09-26\naliases: []\ntags:\n  - type/{t}\nsummary: |-\n  KEY:x\n")
        r = run(v, "lint", f"沒狀態{t}")
        check(f"④ {t} 沒填 status 也報", r.returncode == 1 and "status" in r.stdout, r.stdout[-300:])


def t_lint_date_fields_format():
    """[S7] 建立日、更新日、日期、決策日期、結束日要是年-月-日(而且是真的日期)。翻紅釘:拿掉日期格式檢查 → ②③紅。"""
    print("t_lint_date_fields_format")
    v = _nl_vault("on")
    _nl_note(v, "Systems", "壞建立日", _NL_OK_SYS.replace("created: 2026-09-26", "created: 2026/09/26"))
    r = run(v, "lint", "壞建立日")
    check("② 建立日寫成斜線 → 報錯", r.returncode == 1 and "created" in r.stdout, r.stdout[-300:])
    _nl_note(v, "Systems", "不存在的日", _NL_OK_SYS.replace("updated: 2026-09-26", "updated: 2026-13-40"))
    r = run(v, "lint", "不存在的日")
    check("③ 格式對但不是真的日期(13 月 40 日)→ 報錯", r.returncode == 1 and "updated" in r.stdout, r.stdout[-300:])
    dec = ("decisions:\n  - content: 一條決策\n    id: d1\n    decided: 2026-9-5\n    valid: true\n")
    _nl_note(v, "Systems", "壞決策日", _NL_OK_SYS + dec)
    r = run(v, "lint", "壞決策日")
    check("④ 決策日期少了補零 → 報錯", r.returncode == 1 and "decided" in r.stdout, r.stdout[-300:])
    dec_ok = dec.replace("2026-9-5", "2026-09-05") + "    ended: 2026-09-20\n"
    _nl_note(v, "Systems", "好決策日", _NL_OK_SYS + dec_ok)
    check("⑤ 格式都對 → 通過", run(v, "lint", "好決策日").returncode == 0, run(v, "lint", "好決策日").stdout[-300:])


def t_lint_decision_valid_boolean():
    """[S8] 決策有寫 valid 就只能是 true/false(不分大小寫);沒寫不算錯(讀的地方把沒寫當 true)。
    出身:讀的地方只比 "false",寫成 no、0 會被當成仍有效。翻紅釘:拿掉 valid 檢查 → ②紅。"""
    print("t_lint_decision_valid_boolean")
    v = _nl_vault("on")
    base = "decisions:\n  - content: 一條決策\n    id: d1\n    decided: 2026-09-05\n"
    _nl_note(v, "Systems", "寫no", _NL_OK_SYS + base + "    valid: no\n")
    r = run(v, "lint", "寫no")
    check("② valid: no → 報錯", r.returncode == 1 and "valid" in r.stdout, r.stdout[-300:])
    _nl_note(v, "Systems", "大寫", _NL_OK_SYS + base + "    valid: FALSE\n")
    check("③ valid: FALSE 不算錯", run(v, "lint", "大寫").returncode == 0, run(v, "lint", "大寫").stdout[-300:])
    _nl_note(v, "Systems", "沒寫", _NL_OK_SYS + base)
    check("④ 沒寫 valid 不算錯", run(v, "lint", "沒寫").returncode == 0, run(v, "lint", "沒寫").stdout[-300:])


def t_lint_about_code_must_exist():
    """[S9] about_code 每一項要是磁碟上的檔、而且不在圖譜資料夾裡;寫成單一字串當一項。翻紅釘:拿掉 about_code 檢查 → ②③紅。"""
    print("t_lint_about_code_must_exist")
    v = _nl_vault("on")
    root = v.parent
    (root / "src").mkdir()
    (root / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
    _nl_note(v, "Systems", "有檔", _NL_OK_SYS + "about_code:\n  - src/a.py\n")
    check("① 現場成立:指到存在的程式檔 → 通過", run(v, "lint", "有檔").returncode == 0, run(v, "lint", "有檔").stdout[-300:])
    _nl_note(v, "Systems", "沒檔", _NL_OK_SYS + "about_code:\n  - src/nope.py\n")
    r = run(v, "lint", "沒檔")
    check("② 指到不存在的檔 → 報錯", r.returncode == 1 and "about_code" in r.stdout, r.stdout[-300:])
    _nl_note(v, "Systems", "指筆記", _NL_OK_SYS + "about_code:\n  - kg/Systems/有檔.md\n")
    r = run(v, "lint", "指筆記")
    check("③ 指到圖譜資料夾裡的筆記 → 報錯", r.returncode == 1 and "about_code" in r.stdout, r.stdout[-300:])
    _nl_note(v, "Systems", "字串寫法", _NL_OK_SYS + "about_code: src/a.py\n")
    check("④ 寫成單一字串、指到存在的檔 → 通過", run(v, "lint", "字串寫法").returncode == 0, run(v, "lint", "字串寫法").stdout[-300:])
    _nl_note(v, "Systems", "字串壞", _NL_OK_SYS + "about_code: src/nope.py\n")
    check("⑤ 寫成單一字串、指到不存在的檔 → 報錯", run(v, "lint", "字串壞").returncode == 1, run(v, "lint", "字串壞").stdout[-300:])


def t_lint_plan_requires_lands_in():
    """[S10] type project、檔名以 _計劃 結尾、建立日 ≥ 2026-09-12 的要有 lands_in,每項是 Systems/<名> 純字串;
    指到還不存在的節點不算錯;_調研 與更早的不管。翻紅釘:拿掉落點規則 → ②③紅。"""
    print("t_lint_plan_requires_lands_in")
    v = _nl_vault("on")
    fm = "type: project\nstatus: doing\ncreated: {c}\nupdated: {c}\ntags:\n  - type/project\n  - status/doing\n"
    _nl_note(v, "Projects", "新_計劃", fm.format(c="2026-09-12"))
    r = run(v, "lint", "新_計劃")
    check("② 09-12 建立的計劃沒寫 lands_in → 報錯", r.returncode == 1 and "lands_in" in r.stdout, r.stdout[-300:])
    _nl_note(v, "Projects", "連結_計劃", fm.format(c="2026-09-20") + 'lands_in:\n  - "[[Systems/某篇]]"\n')
    r = run(v, "lint", "連結_計劃")
    check("③ lands_in 寫成 [[連結]] → 報錯", r.returncode == 1 and "lands_in" in r.stdout, r.stdout[-300:])
    _nl_note(v, "Projects", "新開_計劃", fm.format(c="2026-09-20") + "lands_in:\n  - Systems/還沒開的篇\n")
    check("④ 指到還不存在的節點不算錯", run(v, "lint", "新開_計劃").returncode == 0, run(v, "lint", "新開_計劃").stdout[-300:])
    _nl_note(v, "Projects", "舊_計劃", fm.format(c="2026-09-11"))
    check("⑤ 09-11 建立的不回溯", run(v, "lint", "舊_計劃").returncode == 0, run(v, "lint", "舊_計劃").stdout[-300:])
    _nl_note(v, "Projects", "某題_調研", fm.format(c="2026-09-20"))
    check("⑥ _調研 不受影響", run(v, "lint", "某題_調研").returncode == 0, run(v, "lint", "某題_調研").stdout[-300:])
