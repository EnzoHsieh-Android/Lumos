# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_e2e_stale_build:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve。
# ruff: noqa: F821
# 端到端驗收不拿舊的 App 充數、看過紅就不留先前的通過(Issues/Android端到端驗收建置沒成也可能拿舊APK驗過;家 Systems/android-e2e-acceptance)。
# 預期照 2026-12-27 裁定:一次驗收裡看過任何一次紅,同一版先前的通過就不留;還沒看到紅就被中斷才留。

# 假 Maestro:FAKE_DIR/plan 每次呼叫吃一個字,0 通過、1 沒過、sleep 停在那裡等人中斷(先寫下自己的程序編號)
_ESB_MAESTRO = r"""#!/usr/bin/env python3
import os, sys, time
d, a = os.environ["FAKE_DIR"], sys.argv[1:]
if a[:1] == ["--version"]:
    print("2.14.0"); sys.exit(0)
if "--help" in a:
    if os.path.exists(os.path.join(d, "help_sleep")):
        open(os.path.join(d, "help_asked"), "w").write("1"); time.sleep(30)
    sys.exit(0)
np = os.path.join(d, "n")
n = int(open(np).read()) if os.path.exists(np) else 0
open(np, "w").write(str(n + 1))
plan = open(os.path.join(d, "plan")).read().split() if os.path.exists(os.path.join(d, "plan")) else []
what = plan[n] if n < len(plan) else "0"
if what == "sleep":
    open(os.path.join(d, "pid.tmp"), "w").write(str(os.getpid())); os.rename(os.path.join(d, "pid.tmp"), os.path.join(d, "pid"))
    time.sleep(60)
bad = "" if what == "0" else "<failure>x</failure>"
open(a[a.index("--output") + 1], "w").write(f'<testsuites><testsuite name="s"><testcase name="t">{bad}</testcase></testsuite></testsuites>')
sys.exit(int(what))
"""


def _esb_env(td, platform, **over):
    """兩支流程、兩個功能情境的專案,feat 分支已經改了 App 並提交 → (root, fake, env, script)。"""
    flows = {"flows": [".maestro/login.yaml", ".maestro/other.yaml"]}
    if platform == "ios":
        feats = {n: {"paths": [f"App/{p}.swift"], "cases": {c: {"flows": [f".maestro/{f}.yaml"]}}} for n, p, c, f in (("login", "A", "ok", "login"), ("other", "B", "x", "other"))}
        root, fake, env, script = _ie_env(td, files={".maestro/other.yaml": "appId: dev.lab.probe\n---\n- launchApp\n", "App/B.swift": "b\n"}, features=feats, **flows, **over)
        _e2eg_commit(root, {"App/A.swift": "a2\n", "App/B.swift": "b2\n"})
    else:
        root, fake, env, script = _e2e_feat_env(td, **over)
        _e2e_tgit(root, "branch", "-M", "main")
        _e2e_tgit(root, "checkout", "-qb", "feat")
        _e2eg_commit(root, {"app/src/main/A.kt": "a2\n", "app/src/main/B.kt": "b2\n"})
    (fake / "maestro").write_text(_ESB_MAESTRO, encoding="utf-8")
    return root, fake, env, script


def _esb_plan(fake, plan):
    (fake / "plan").write_text(plan, encoding="utf-8")
    for n in ("n", "pid"):
        (fake / n).unlink(missing_ok=True)


def _esb_cut(root, fake, env, script, sig, *args, flag="pid"):
    """跑驗收,等 fake/<flag> 出現就送訊號 → (回傳碼, 印出的字);強制結束時留下的假 Maestro 也收掉。"""
    import os
    import signal
    import subprocess
    import time
    out = fake / "out.txt"
    with open(out, "w", encoding="utf-8") as f:
        p = subprocess.Popen(["sh", str(script), *args], cwd=root, env=env, stdout=f, stderr=subprocess.STDOUT)
        end = time.monotonic() + 60
        while not (fake / flag).exists() and time.monotonic() < end and p.poll() is None:
            time.sleep(0.05)
        check("★前置★ 等到要中斷的那一刻", (fake / flag).exists(), out.read_text(encoding="utf-8"))
        p.send_signal(sig)
        p.wait(timeout=60)
    if sig == signal.SIGKILL and (fake / "pid").exists():
        try:
            os.kill(int((fake / "pid").read_text()), signal.SIGKILL)
        except ProcessLookupError:
            pass
    return p.returncode, out.read_text(encoding="utf-8")


def _esb_results(root, sel):
    """這一版紀錄裡的結果:整套是一格,按功能是兩個情境各一格。"""
    rec = _ie_recs(root)[0]
    fr = rec.get("feature_runs") or {}
    return [fr.get(k, {}).get("result") for k in ("login.ok", "other.x")] if sel else [rec["runs"]["result"]]


_ESB_SEL = ("--case", "login.ok,other.x")


def _esb_red_table(platform):
    """同一版先通過,再跑一次、途中斷掉 → 先前的通過留不留。劇本一格一格是每次呼叫 Maestro 的結果。"""
    import signal
    from concurrent.futures import ThreadPoolExecutor
    rows = (("還沒看到紅就被中斷", "0 sleep", signal.SIGTERM, True),
            ("還沒看到紅就被強制結束", "sleep", signal.SIGKILL, True),
            ("第一次沒過、重跑被中斷", "1 sleep", signal.SIGTERM, False),
            ("第一次沒過、重跑時被強制結束", "1 sleep", signal.SIGKILL, False),
            ("前一支確定沒過、後一支途中被中斷", "1 1 sleep", signal.SIGTERM, False),
            ("第一次沒過、第二次過了、後一支途中被中斷", "1 0 sleep", signal.SIGTERM, False))

    def one(row, sel):
        title, plan, sig, keep = row
        with tempfile.TemporaryDirectory() as td:
            root, fake, env, script = _esb_env(td, platform)
            args = _ESB_SEL if sel else ()
            first = _e2e_script(root, script, env, *args, "r1")
            before = _esb_results(root, sel)
            _e2e_tgit(root, "add", "-A")
            _e2e_tgit(root, "commit", "-qm", "record")
            _esb_plan(fake, plan)
            _rc, out = _esb_cut(root, fake, env, script, sig, *args, "r2")
            hist = [h.get("run_id") for h in _ie_recs(root)[0]["history"]]
            return f"{platform} {'按功能' if sel else '整套'}:{title}", keep, first.returncode, before, _esb_results(root, sel), _e2eg_check(root)[1], hist, out
    with ThreadPoolExecutor(3) as ex:
        got = list(ex.map(lambda x: one(*x), [(r, s) for r in rows for s in (False, True)]))
    for title, keep, rc1, before, after, gate, hist, out in got:
        check(f"★前置★ {title}:先前是通過", rc1 == 0 and set(before) == {"pass"}, str(before))
        check(f"{title} → 先前的通過{'留著' if keep else '不留'}", (after == before) if keep else "pass" not in after, f"{after}\n{out}")
        check(f"{title} → 推送檢查{'照放' if keep else '擋下(紀錄還沒提交也擋)'}", (gate["status"] != "blocked") if keep else gate["status"] == "blocked", str(gate)[:400])
        check(f"{title}:歷史裡一次驗收最多一筆", len(hist) == len(set(hist)), str(hist))


def t_android_e2e_red_voids_pass():
    """看過紅就不留先前的通過;還沒看到紅就被中斷才留。整套與按功能一樣;看到紅的當下就作廢,之後被強制結束也一樣。"""
    _esb_red_table("android")
    print("  ✓ t_android_e2e_red_voids_pass")


def t_ios_e2e_red_voids_pass():
    """同 t_android_e2e_red_voids_pass,iOS 那支腳本。"""
    _esb_red_table("ios")
    print("  ✓ t_ios_e2e_red_voids_pass")


def t_android_e2e_red_crosses_modes():
    """按功能跑看到紅之後斷掉,先前整套的通過也不能放行(那份的結束時間比較晚也一樣);反過來也一樣。之後重跑通過就放行。"""
    import signal
    for first, second in (((), _ESB_SEL), (_ESB_SEL, ())):
        name = "先整套通過、再按功能看到紅" if second else "先按功能通過、再整套看到紅"
        with tempfile.TemporaryDirectory() as td:
            root, fake, env, script = _esb_env(td, "android")
            _e2e_script(root, script, env, *first, "r1")
            _esb_fast_clock(root)   # 先前的通過來自時鐘快的機器:兩條路互比也不能只看時間
            check(f"★前置★ {name}:先前放得過", _e2eg_check(root)[1]["status"] != "blocked")
            _esb_plan(fake, "1 sleep")
            _esb_cut(root, fake, env, script, signal.SIGKILL, *second, "r2")
            d = _e2eg_check(root)[1]
            check(f"{name},紀錄沒提交 → 擋、說工作目錄的比較新", d["status"] == "blocked" and "提交裡沒有的驗收" in d["reason"], str(d)[:400])
            _e2eg_commit(root, {}, "record 2")
            check(f"{name},紀錄提交了 → 照樣擋", _e2eg_check(root)[1]["status"] == "blocked")
            _esb_plan(fake, "")
            r = _e2e_script(root, script, env, *second, "r3")
            _e2eg_commit(root, {}, "record 3")
            d = _e2eg_check(root)[1]
            check(f"{name},重跑通過 → 放行", r.returncode == 0 and d["status"] != "blocked", str(d)[:400])
    print("  ✓ t_android_e2e_red_crosses_modes")


def t_android_e2e_gate_worktree_record():
    """工作目錄的紀錄沒有多出來的驗收、不在:照提交的判;兩份分岔照工作目錄的判、不比時間;讀不懂或是捷徑:擋。"""
    with tempfile.TemporaryDirectory() as td:
        root, _fake, env, script = _esb_env(td, "android")
        _e2e_script(root, script, env, "r1")
        _e2eg_commit(root, {}, "record")
        p = next((root / ".lumos/e2e-records").glob("*.json"))
        good = p.read_text(encoding="utf-8")
        old = json.loads(good)
        old["runs"].update(result="fail", ended="2026-01-01T00:00:00+08:00")
        link, other = object(), Path(td) / "other.json"
        other.write_text(good, encoding="utf-8")
        away = json.loads(good)   # 推的不是現在簽出的分支:兩邊各有對方沒有的驗收
        away["runs"].update(result="fail", ended="2026-01-01T00:00:00+08:00")
        away["history"] = [{"run_id": "x", "ended": "2026-01-01T00:00:00+08:00", "result": "fail"}]
        near = json.loads(json.dumps(away).replace("2026-01-01T00:00:00+08:00", "2098-01-01T00:00:00+08:00"))
        for title, body, blocked in (("分岔、比較舊的沒過", json.dumps(away), True), ("分岔、比較新的沒過", json.dumps(near), True), ("比較舊的沒過", json.dumps(old), False), ("一樣", good, False), ("不在", None, False), ("讀不懂", "{壞", True), ("是捷徑", link, True)):
            p.unlink(missing_ok=True)
            if body is link:
                p.symlink_to(other)
            elif body is not None:
                p.write_text(body, encoding="utf-8")
            d = _e2eg_check(root)[1]
            check(f"工作目錄的紀錄{title} → {'擋' if blocked else '照提交的放行'}", (d["status"] == "blocked") is blocked, str(d)[:400])
            if title.startswith("分岔"):
                check(f"{title}:說怎麼解", "要推的那條分支上重跑" in d["reason"], str(d)[:400])
        p.unlink(missing_ok=True)
        p.write_text(good, encoding="utf-8")
        early = json.loads(good)   # 提交的是看到紅先記的那筆,同一秒內最後的結果就寫好了
        early["history"][-1].update(result="fail", unfinished=True)
        got = _load_lumos_inproc()._e2e_gate_worktree_newer(root, p.stem, early)
        again = json.loads(good)   # 對提交過的那次再判一遍:歷史多一筆一樣的
        again["history"].append(again["history"][-1])
        p.write_text(json.dumps(again), encoding="utf-8")
        got2 = _load_lumos_inproc()._e2e_gate_worktree_newer(root, p.stem, json.loads(good))
        check("同一次再判一遍 → 照工作目錄的", got2 == (again, None), str(got2)[:400])
        check("提交的是先記的那筆、同一次的最後結果在工作目錄 → 照工作目錄的", got == (json.loads(good), None), str(got)[:400])
    print("  ✓ t_android_e2e_gate_worktree_record")


def t_android_e2e_stability_red_voids_pass():
    """記憶體判定沒達標時指令照樣回 0:也算看過紅,不留先前的通過;效能沒跑成只提醒,不算。"""
    m = _load_lumos_inproc()
    ok = {"result": "unjudged"}
    for title, block, rc, runs, want in (("記憶體沒達標", "stability_judge", 0, {"result": "fail"}, True), ("記憶體沒跑成", "stability", 1, ok, True),
                                         ("截圖沒過", "visual", 1, ok, True), ("建置沒成", "build", 1, ok, True), ("逾時", "ui", None, ok, True),
                                         ("效能沒跑成", "macrobench", 1, ok, False), ("都過", "ui", 0, ok, False)):
        got = m._e2e_red_seen({"steps": [{"block": block, "rc": rc}]}, runs)
        check(f"{title} → {'算' if want else '不算'}看過紅", got is want)
    print("  ✓ t_android_e2e_stability_red_voids_pass")


def t_android_e2e_red_submit_points():
    """兩支腳本:記憶體判定(沒達標照樣回 0)每次都當下交判定,其他步驟沒回 0 才交;效能不交;自己判定沒成的那步也交。"""
    import ast
    import os
    for f in ("android-e2e-run.sh", "ios-e2e-run.sh"):
        cls = next(n for n in _ie_script_tree(f).body if isinstance(n, ast.ClassDef) and n.name == "Steps")
        cls.body = [n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name in ("step", "fail", "save")]
        got, rc = [], [0]
        ns = {"os": os, "json": json, "now": lambda: "t", "root": "/", "T_LONG": 1, "run": lambda *a, rc=rc, **k: (rc[0], "", "why"), "mark_red": got.append}
        exec(compile(ast.Module([cls], []), f, "exec"), ns)
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "logs").mkdir()
            st = ns["Steps"].__new__(ns["Steps"])
            st.run_dir, st.data = td, {"steps": []}
            for block, code, want in (("stability_judge", 0, 1), ("stability", 0, 0), ("ui", 0, 0), ("ui", 1, 1), ("ui", None, 1), ("visual", 1, 1),
                                      ("build", 1, 1), ("macrobench", 1, 0), ("macrobench_judge", 1, 0)):
                got.clear()
                rc[0] = code
                st.step(block, ["x"])
                check(f"{f} {block} 回 {code} → {'當下交判定' if want else '不交'}", len(got) == want, str(got))
            got.clear()
            st.fail("build", "why")
            check(f"{f} 自己判定沒成 → 當下交判定", len(got) == 1)
    print("  ✓ t_android_e2e_red_submit_points")


def t_android_e2e_report_red_then_cut():
    """Maestro 回 0、但報告寫沒過(不會有第二次),後一支途中被中斷 → 算看過紅,不是「第二次沒跑完」。"""
    m = _load_lumos_inproc()
    e2e = {"flows": [".maestro/a.yaml", ".maestro/b.yaml"]}
    with tempfile.TemporaryDirectory() as td:
        rep = Path(td) / "r.xml"
        for title, body, rc, want in (("回 0、報告沒過", "<failure>x</failure>", 0, "fail"), ("回 1、重跑沒跑完", "<failure>x</failure>", 1, "unjudged"), ("過了", "", 0, "pass")):
            rep.write_text(f'<testsuites><testsuite name="s"><testcase name="t">{body}</testcase></testsuite></testsuites>', encoding="utf-8")
            steps = {"interrupted": True, "ended": "2026-01-01T00:00:00+08:00", "steps": [{"block": "ui", "name": m._e2e_flow_name(e2e["flows"][0]), "attempt": 1, "rc": rc, "report": str(rep)}]}
            runs = m._e2e_evaluate(e2e, steps, Path(td))
            check(f"{title} → 這支流程 {want}", runs["blocks"]["ui"][0]["result"] == want, str(runs["blocks"]["ui"]))
            check(f"{title} → {'沒看過紅' if want == 'pass' else '看過紅'}", m._e2e_red_seen(steps, runs) is (want != "pass"))
    print("  ✓ t_android_e2e_report_red_then_cut")


def _esb_fast_clock(root):
    """把這一版的紀錄改成時鐘快很多的機器寫的,再提交。"""
    p = next((root / ".lumos/e2e-records").glob("*.json"))
    rec = json.loads(p.read_text(encoding="utf-8"))
    for x in [rec["runs"] or {}, *(rec.get("feature_runs") or {}).values(), *rec["history"]]:
        x["ended"] = "2099-01-01T00:00:00+08:00"
    p.write_text(json.dumps(rec), encoding="utf-8")
    _e2eg_commit(root, {}, "record")


def t_android_e2e_late_judge_order():
    """補判比較早結束的那次,不蓋掉比較新的結果。整套與按功能一樣。"""
    for sel in (False, True):
        name, args = "按功能" if sel else "整套", _ESB_SEL if sel else ()
        judge = ["--no-record"] if sel else []
        with tempfile.TemporaryDirectory() as td:
            root, fake, env, script = _esb_env(td, "android")
            _e2e_script(root, script, env, *args, "r1")
            next((root / ".lumos/e2e-records").glob("*.json")).unlink()   # r1 收尾那次判定沒寫成
            sj = root / ".lumos/artifacts/android/r1/steps.json"
            d = json.loads(sj.read_text(encoding="utf-8"))
            d["ended"] = "2026-01-01T00:00:00+08:00"
            sj.write_text(json.dumps(d), encoding="utf-8")
            _esb_plan(fake, "1 1 1 1")
            _e2e_script(root, script, env, *args, "r2")
            check(f"★前置★ {name}:比較新的是沒過", set(_esb_results(root, sel)) == {"fail"}, str(_esb_results(root, sel)))
            r = _e2e_run(root, "android-e2e", "judge", str(sj.parent), "--repo", str(root), *judge, env=env)
            check(f"{name}:補判比較早的通過 → 比較新的沒過留著", set(_esb_results(root, sel)) == {"fail"} and "沒寫進紀錄" in r.stdout, r.stdout + r.stderr)
            check(f"{name}:說要算數就重跑哪一行", _esb_again(sel) in r.stdout, r.stdout)
    print("  ✓ t_android_e2e_late_judge_order")


def _esb_again(sel):
    """訊息裡要出現的重跑指令。"""
    return "再跑一次:\n  sh scripts/templates/android-e2e-run.sh" + (" --case login.ok,other.x\n" if sel else "\n")


def t_android_e2e_late_red_says_why():
    """事後補判的沒過讓先前的通過作廢:說為什麼、重跑哪一行。"""
    for sel in (False, True):
        name, args = "按功能" if sel else "整套", _ESB_SEL if sel else ()
        with tempfile.TemporaryDirectory() as td:
            root, _fake, env, script = _esb_env(td, "android")
            _e2e_script(root, script, env, *args, "r1")
            check(f"★前置★ {name}:先前是通過", set(_esb_results(root, sel)) == {"pass"}, str(_esb_results(root, sel)))

            def red(st):
                st["ended"] = "2026-01-01T00:00:00+08:00"
                for x in st["steps"]:
                    if x["block"] == "ui":
                        x["rc"] = 1
            rd = _e2e_rejudge_copy(root, "r1", "r0", red)
            r = _e2e_run(root, "android-e2e", "judge", str(rd), "--repo", str(root), *(["--no-record"] if sel else []), env=env)
            check(f"{name}:先前的通過作廢", "pass" not in _esb_results(root, sel), str(_esb_results(root, sel)) + r.stdout + r.stderr)
            check(f"{name}:說為什麼、重跑哪一行", "排不出這次在它們前面還是後面" in r.stdout and "就算它其實比較新" in r.stdout and _esb_again(sel) in r.stdout, r.stdout)
    print("  ✓ t_android_e2e_late_red_says_why")


def t_android_e2e_fast_clock_record():
    """先前那筆來自時鐘比較快的機器(結束時間在未來):剛跑完的這次照看到的蓋,沒過、通過都一樣;沒提交的沒過推送檢查也擋。"""
    for sel in (False, True):
        name, args = "按功能" if sel else "整套", _ESB_SEL if sel else ()
        with tempfile.TemporaryDirectory() as td:
            root, fake, env, script = _esb_env(td, "android")
            _e2e_script(root, script, env, *args, "r1")
            _esb_fast_clock(root)
            check(f"★前置★ {name}:先前放得過", _e2eg_check(root)[1]["status"] != "blocked")
            _esb_plan(fake, "1 1 1 1")
            _e2e_script(root, script, env, *args, "r2")
            check(f"{name}:先前的通過時間比較晚,這次沒過照樣蓋掉", set(_esb_results(root, sel)) == {"fail"})
            check(f"{name}:沒提交也擋", _e2eg_check(root)[1]["status"] == "blocked")
            _esb_fast_clock(root)
            _esb_plan(fake, "")
            _e2e_script(root, script, env, *args, "r3")
            check(f"{name}:先前的沒過時間比較晚,這次重跑通過照樣蓋掉(不然一直解不開)", set(_esb_results(root, sel)) == {"pass"})
    print("  ✓ t_android_e2e_fast_clock_record")


def t_android_e2e_record_order():
    """哪些算事後補判(5 分鐘、別次在它之後結束、未來的時間不比);整套與按功能照歷史的順序比,不看時間。"""
    import datetime
    m = _load_lumos_inproc()
    now = datetime.datetime.now().astimezone()

    def at(mins):
        return (now + datetime.timedelta(minutes=mins)).isoformat(timespec="seconds")
    for title, others, mins, want in (("剛跑完", [-10], 0, False), ("很久以前結束", [-60], -20, True), ("4 分鐘前結束、之後有別次", [-2], -4, True), ("4 分鐘前結束、之後沒有別次", [-10], -4, False),
                                      ("剛跑完、別次在未來", [60], 0, False), ("很久以前結束、別次在未來", [60], -20, True), ("這一版第一次", [], -20, False)):
        rec = {"history": [{"run_id": f"o{n}", "ended": at(t)} for n, t in enumerate(others)] + [{"run_id": "me", "ended": at(-1)}]}
        check(f"{title} → {'算' if want else '不算'}補判", m._e2e_late(rec, "me", at(mins), {"ended": at(mins)}, False) is want)
    check("讀不出結束時間 → 算補判", m._e2e_late({"history": [{"run_id": "o", "ended": at(-9)}]}, "me", "x", {"ended": "x"}, False) is True)
    for red in (True, False):
        check(f"沒寫下結束時間、{'看到紅當下先記 → 不算' if red else '沒看到紅(收尾前被強制結束)→ 算'}補判", m._e2e_late({"history": [{"run_id": "o", "ended": at(-9)}]}, "me", at(0), {}, red) is not red)
    rec = {"history": [{"run_id": "1", "ended": at(60)}, {"run_id": "2", "ended": at(-1)}]}
    one, two, gone = {"run_id": "1", "ended": at(60)}, {"run_id": "2", "ended": at(-1)}, {"run_id": "3", "ended": at(-30)}
    for title, a, b, want in (("歷史在後面、時間比較早", two, one, True), ("歷史在前面、時間比較晚", one, two, False), ("歷史裡沒有就比時間", gone, two, False), ("歷史裡沒有就比時間(反過來)", two, gone, True), ("歷史裡沒有、比第一筆早", gone, one, False)):
        check(f"{title} → {'不早於' if want else '早於'}", m._e2e_red_not_before(rec, a, b) is want)
    print("  ✓ t_android_e2e_record_order")


def t_android_e2e_order_all():
    """三次驗收的每一種組合(整套或按功能、過、沒過、沒看到紅就中斷、另一個情境沒過;當場判、事後才判、判兩次;時鐘準或快一天)寫進同一份紀錄:
    最後一次有結論的是沒過 → 推送不放行(另一個情境沒過時,只擋整套那條路);最後一次是當場判的整套通過、之後沒有補判 → 放行(不會解不開)。"""
    import datetime
    import itertools
    m = _load_lumos()   # 自己載一份:下面會換掉「現在」,不能動到別支測試共用的那份
    t0, day, hour = datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc), datetime.timedelta(days=1), datetime.timedelta(hours=1)
    e2e = {"features": {"f": {"cases": {"x": {}, "y": {}}}}}
    kinds = [("full", o) for o in ("pass", "fail", "cut")] + [("feature", o) for o in ("pass", "fail", "cut", "other")]
    whole = {"complete": True, "skipped": [], "items": []}

    def judge(rec, n, run, clock):
        (path, out, _when, fast) = run
        end = (t0 + n * hour + fast * day).isoformat()
        m._e2e_now = lambda: (clock + fast * day).isoformat()
        res = {"pass": "pass", "cut": "unjudged"}.get(out, "fail")
        steps = {"run_id": str(n), "ended": end, "interrupted": out == "cut", "steps": []}
        runs = {"result": res, "run_id": str(n), "ended": end}
        if path == "full":
            m._e2e_put_full(rec, steps, runs)
        else:
            x = "pass" if out == "other" else res
            m._e2e_put_features(rec, steps, {"f.x": dict(whole, result=x), **({"f.y": dict(whole, result="fail")} if out == "other" else {})}, runs, end, {})

    def opens(rec):
        full = (rec["runs"] or {}).get("result") == "pass" and not m._e2e_reds_after_full(rec, rec["runs"])
        return full, full or not m._e2e_gate_by_feature(rec, e2e, ["f.x"])
    leak, stuck, count = [], [], 0
    for seq in itertools.product([(p, o, w, f) for p, o in kinds for w in ("now", "late", "twice") for f in (0, 1)], repeat=3):
        rec = {"runs": None, "history": []}
        for n, run in enumerate(seq):
            if run[2] != "late":
                judge(rec, n, run, t0 + n * hour)
        for n, run in enumerate(seq):
            if run[2] != "now":
                judge(rec, n, run, t0 + 9 * hour)
        full, any_way = opens(rec)
        last = next((r[1] for r in reversed(seq) if r[1] != "cut"), None)
        count += 1
        if (last == "fail" and any_way) or (last == "other" and full):
            leak.append(seq)
        if seq[-1][:3] == ("full", "pass", "now") and all(r[2] == "now" for r in seq) and not full:
            stuck.append(seq)
    check("★前置★ 組合都跑到", count == 42 ** 3, str(count))
    check("最後一次有結論的是沒過 → 都不放行", not leak, f"{len(leak)} {leak[:3]}")
    check("最後一次是當場判的整套通過 → 都放行", not stuck, f"{len(stuck)} {stuck[:3]}")
    print("  ✓ t_android_e2e_order_all")


def t_android_e2e_keep_rule():
    """寫不寫的那一條規則,逐格對照裁定:看過紅就寫;沒看到紅就中斷不寫(先前的通過完不完整都一樣);建不出來不算中斷;事後補判只寫沒過的。"""
    m = _load_lumos_inproc()
    cut, done = {"interrupted": True, "ended": "x"}, {"interrupted": False, "ended": "x"}
    full, part = {"result": "pass", "complete": True}, {"result": "pass", "complete": False}
    fail, un = {"result": "fail", "complete": True}, {"result": "unjudged", "complete": True}
    for title, old, new, late, steps, red, want in (
            ("完整的通過、沒看到紅就中斷", full, un, False, cut, False, True), ("不完整的通過、沒看到紅就中斷", part, un, False, cut, False, True),
            ("沒過、沒看到紅就中斷", fail, un, False, cut, False, True), ("完整的通過、看到紅才中斷", full, un, False, cut, True, False),
            ("不完整的通過、看到紅才中斷", part, un, False, cut, True, False), ("完整的通過、沒判完但不是中斷", full, un, False, done, False, False),
            ("先前沒判完", un, un, False, cut, False, False), ("完整的通過、這次不完整的通過", full, part, False, done, False, True),
            ("不完整的通過、這次也不完整", part, part, False, done, False, False), ("完整的通過、第二次才過", full, full, False, done, True, False),
            ("沒有先前的", {}, full, False, done, False, False), ("補判通過", un, full, True, done, False, True), ("補判通過、沒有先前的", {}, full, True, done, False, True),
            ("補判第二次才過", fail, full, True, done, True, True), ("補判沒過", full, fail, True, done, True, False),
            ("補判看到紅才中斷", full, un, True, cut, True, False), ("補判沒看到紅的沒判完", un, un, True, done, False, True)):
        got = m._e2e_keep_old(old, new, late, steps, red)
        check(f"{title} → {'照舊' if want else '寫'}", bool(got) is want)
    print("  ✓ t_android_e2e_keep_rule")


def t_android_e2e_red_with_fake_collector():
    """收集腳本換成替身時不寫查證紀錄:流程先看到紅、記憶體還沒收的那一刻也一樣。"""
    with tempfile.TemporaryDirectory() as td:
        root, fake, env, script, _json = _e2e_stab_env(td)
        (fake / "maestro").write_text(_ESB_MAESTRO, encoding="utf-8")
        _esb_plan(fake, "1 1")
        r = _e2e_script(root, script, env, "r1")
        check("★前置★ 流程看到紅、記憶體用替身收了", (fake / "n").read_text() == "2" and (fake / "collect.log").exists(), r.stdout + r.stderr)
        check("看到紅的當下與收尾都沒寫紀錄", r.returncode == 2 and _ie_recs(root) == [], r.stdout + r.stderr)
    print("  ✓ t_android_e2e_red_with_fake_collector")


def _esb_old(root):
    (root / "build").mkdir(exist_ok=True)
    (root / "build/app.apk").write_text("OLD", encoding="utf-8")


def t_android_e2e_stale_apk():
    """上次的 APK 還在、這次沒建出來 → 不給通過、不安裝、不跑流程、說原因;真的建得出來(沒改動也算)→ 照常通過。"""
    for title, build, word in (("接了管線、失敗被吃掉", "false | cat", "建完找不到"), ("產物放到別處", "mkdir -p build/x && printf apk > build/x/app.apk", "建完找不到"),
                               ("建完是捷徑", "printf apk > build/real.apk && ln -s real.apk build/app.apk", "捷徑"), ("建置回 1", "exit 1", "build 回 1")):
        with tempfile.TemporaryDirectory() as td:
            root, fake, env, script = _e2e_script_env(td, e2e={"build": build})
            _esb_old(root)
            (fake / "rcs").write_text("1 1", encoding="utf-8")
            r = _e2e_script(root, script, env, "r1")
            check(f"{title} → 沒判完、說原因", r.returncode == 1 and _ie_recs(root)[0]["runs"]["result"] == "unjudged" and word in r.stdout, r.stdout + r.stderr)
            check(f"{title} → 沒安裝、沒跑流程", not (fake / "installed.apk").exists() and not (fake / "maestro.log").exists())
            prev = root / ".lumos/artifacts/android/r1/previous.apk"
            check(f"{title} → 舊檔留著、說怎麼拿回來", prev.read_text(encoding="utf-8") == "OLD" and "mv " in r.stderr and "previous.apk" in r.stderr, r.stderr)
    with tempfile.TemporaryDirectory() as td:
        root, fake, env, script = _e2e_script_env(td)
        for n in ("r1", "r2"):   # 第二次什麼都沒改,重建出一樣的檔
            r = _e2e_script(root, script, env, n)
            check(f"{n}:建得出來 → 通過、舊檔清掉", r.returncode == 0 and not (root / f".lumos/artifacts/android/{n}/previous.apk").exists(), r.stdout + r.stderr)
    with tempfile.TemporaryDirectory() as td:   # 移不開(資料夾唯讀):不往下建
        root, fake, env, script = _e2e_script_env(td, e2e={"build": "touch \"$FAKE_DIR/built\""})
        _esb_old(root)
        (root / "build").chmod(0o555)
        try:
            r = _e2e_script(root, script, env, "r1")
        finally:
            (root / "build").chmod(0o755)
        check("移不開 → 沒判完、沒建、舊檔還在", r.returncode == 1 and "移不開" in r.stdout and not (fake / "built").exists()
              and (root / "build/app.apk").read_text(encoding="utf-8") == "OLD", r.stdout + r.stderr)
    print("  ✓ t_android_e2e_stale_apk")


def t_android_e2e_build_cut():
    """建置途中被中斷或強制結束:移開的舊檔還在、訊息說放在哪與怎麼拿回來;下一次跑不會把它當成新產物。"""
    import signal
    for title, sig in (("中斷", signal.SIGTERM), ("強制結束", signal.SIGKILL)):
        with tempfile.TemporaryDirectory() as td:
            root, fake, env, script = _e2e_script_env(td, e2e={"build": '[ ! -e "$FAKE_DIR/slow" ] || { echo $$ > "$FAKE_DIR/pid"; exec sleep 60; }; false | cat'})
            _esb_old(root)
            (fake / "slow").write_text("", encoding="utf-8")
            _rc, out = _esb_cut(root, fake, env, script, sig, "r1")
            prev = root / ".lumos/artifacts/android/r1/previous.apk"
            check(f"建置途中{title} → 舊檔在這次的產物資料夾、訊息給得出拿回來的指令", prev.read_text(encoding="utf-8") == "OLD" and f"mv {prev.resolve()}" in out, out)
            (fake / "slow").unlink()
            r = _e2e_script(root, script, env, "r2")
            check(f"{title}之後再跑、還是沒建出來 → 不拿移開的那份去驗", r.returncode == 1 and not (fake / "installed.apk").exists() and "建完找不到" in r.stdout, r.stdout + r.stderr)
            prev.rename(root / "build/app.apk")
            r = _e2e_script(root, script, env, "r3")
            check(f"{title}之後把舊檔放回去再跑 → 也不拿它去驗", r.returncode == 1 and not (fake / "installed.apk").exists(), r.stdout + r.stderr)
    print("  ✓ t_android_e2e_build_cut")


def t_android_e2e_move_across_disks():
    """產物資料夾跟原檔不在同一個磁碟:改名會失敗(EXDEV),改成複製完整才換名;複製到一半失敗時原檔還在、不留半份。"""
    import ast
    import errno
    import os
    import shutil
    from unittest import mock
    fn = next(n for n in _ie_script_tree("android-e2e-run.sh").body if isinstance(n, ast.FunctionDef) and n.name == "move_file")
    ns = {"os": os, "shutil": shutil, "errno": errno}
    exec(compile(ast.Module([fn], []), "x", "exec"), ns)
    real = os.rename
    with tempfile.TemporaryDirectory() as td:
        a, b = Path(td) / "a.apk", Path(td) / "b.apk"

        def across(s, d):
            if str(s) == str(a):
                raise OSError(errno.EXDEV, "cross-device")
            real(s, d)

        def half(s, d):
            Path(d).write_text("O", encoding="utf-8")
            raise OSError(errno.ENOSPC, "disk full")
        a.write_text("OLD", encoding="utf-8")
        with mock.patch.object(os, "rename", across):
            with mock.patch.object(shutil, "copy2", half):
                try:
                    ns["move_file"](str(a), str(b))
                    check("複製失敗要丟出來", False)
                except OSError as e:
                    check("複製到一半磁碟滿 → 丟出來、原檔還在、沒有半份", e.errno == errno.ENOSPC and a.read_text() == "OLD" and [p.name for p in Path(td).iterdir()] == ["a.apk"])
            ns["move_file"](str(a), str(b))
        check("跨磁碟 → 搬過去、原檔不在、沒有暫存檔", b.read_text() == "OLD" and [p.name for p in Path(td).iterdir()] == ["b.apk"])
    print("  ✓ t_android_e2e_move_across_disks")


def t_android_e2e_apk_path_guard():
    """apk 指到不該動的東西 → 開跑前就停、原檔不動、說怎麼改。"""
    from concurrent.futures import ThreadPoolExecutor
    ign = ".lumos/artifacts/\nbuild\nlocal.properties\n"

    def put(p):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("KEEP", encoding="utf-8")
        return p

    def link(root, out):
        (root / "build").mkdir()
        (root / "build/app.apk").symlink_to(put(out / "keep.apk"))
        return out / "keep.apk"

    def parent(root, out):
        put(out / "app.apk")
        (root / "build").symlink_to(out)
        return out / "app.apk"

    def tracked(root, out):
        p = put(root / "build/app.apk")
        _e2e_tgit(root, "add", "-f", "build/app.apk")
        return p
    rows = (("絕對路徑", "/tmp/x.apk", lambda r, o: put(o / "k"), "相對專案根"), ("跳出專案", "../out/keep.apk", lambda r, o: put(o / "keep.apk"), "跳出專案根"),
            ("本身是捷徑", "build/app.apk", link, "捷徑"), ("上層是捷徑", "build/app.apk", parent, "捷徑"), ("進了版控", "build/app.apk", tracked, "git 忽略"),
            ("沒被忽略", "out2/app.apk", lambda r, o: put(r / "out2/app.apk"), "git 忽略"), ("是資料夾", "build/app.apk", lambda r, o: put(r / "build/app.apk/x"), "資料夾"),
            ("別的忽略檔", "local.properties", lambda r, o: put(r / "local.properties"), "不是 .apk"),
            ("上架包", "build/app.aab", lambda r, o: put(r / "build/app.aab"), "assembleDebug"))

    def one(row):
        title, apk, setup, word = row
        with tempfile.TemporaryDirectory() as td:
            root, fake, env, script = _e2e_script_env(td, e2e={"apk": apk, "build": 'touch "$FAKE_DIR/built"'})
            (root / ".gitignore").write_text(ign, encoding="utf-8")
            keep = setup(root, Path(td) / "out")
            _e2e_tgit(root, "add", "-A")
            _e2e_tgit(root, "commit", "-qm", "s")
            r = _e2e_script(root, script, env, "r1")
            return title, r.returncode == 2 and word in r.stderr, keep.read_text(encoding="utf-8") == "KEEP" and not (fake / "built").exists(), r.stderr
    with ThreadPoolExecutor(3) as ex:
        for title, stopped, kept, err in ex.map(one, rows):
            check(f"apk {title} → 開跑前停、說原因", stopped, err)
            check(f"apk {title} → 原檔不動、沒建", kept, err)
    print("  ✓ t_android_e2e_apk_path_guard")


def t_android_e2e_preflight_cut():
    """還在開跑前檢查(問 Maestro 旗標)就被中斷 → 回 2、說沒寫任何東西、不印堆疊,跟說明寫的一樣。"""
    import signal
    with tempfile.TemporaryDirectory() as td:
        root, fake, env, script = _esb_env(td, "android")
        (fake / "help_sleep").write_text("", encoding="utf-8")
        rc, out = _esb_cut(root, fake, env, script, signal.SIGTERM, "r1", flag="help_asked")
        check("開跑前被中斷 → 回 2、說沒寫任何東西", rc == 2 and "還沒開跑就被中斷" in out and "Traceback" not in out, out)
        check("開跑前被中斷 → 沒有產物、沒有紀錄", not (root / ".lumos/artifacts").exists() and _ie_recs(root) == [])
    print("  ✓ t_android_e2e_preflight_cut")


def t_android_e2e_visual_cut():
    """有截圖的專案在流程途中被中斷:截圖沒跑到算沒判完(不是沒過),先前的通過留著;截圖比過而沒過照樣是沒過。"""
    import signal
    with tempfile.TemporaryDirectory() as td:
        root, fake, env, script = _esb_env(td, "android", visual=["home_visual"])
        _e2eg_commit(root, {".maestro/visual-check.sh": '#!/bin/sh\n[ ! -e "$FAKE_DIR/vbad" ] || { echo 相符率 90.0%; exit 1; }\n', ".maestro/home_visual.yaml": "appId: com.lab\n---\n- launchApp\n"})
        _e2e_script(root, script, env, "r1")
        check("★前置★ 先前是通過", _esb_results(root, False) == ["pass"])
        _esb_plan(fake, "sleep")
        rc, out = _esb_cut(root, fake, env, script, signal.SIGTERM, "r2")
        check("流程途中被中斷 → 回 2、沒判完、先前的通過留著", rc == 2 and "端到端驗收:沒判完" in out and "沒蓋掉" in out and _esb_results(root, False) == ["pass"], out)
        _esb_plan(fake, "")
        (fake / "vbad").write_text("", encoding="utf-8")
        r = _e2e_script(root, script, env, "r3")
        check("截圖比過、沒過 → 沒過、先前的通過不留", r.returncode == 1 and _esb_results(root, False) == ["fail"], r.stdout)
    print("  ✓ t_android_e2e_visual_cut")
