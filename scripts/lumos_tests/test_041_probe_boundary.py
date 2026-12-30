# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_041_probe_boundary:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


def t_probe_boundary_review1_git_shapes():
    import tempfile, subprocess, shutil
    mod = _load_probe_module("sp_boundary_r1_shapes")
    with tempfile.TemporaryDirectory(prefix="probe-boundary-r1-shapes-") as td:
        root = Path(td)
        for kind in ("case", "bare"):
            src = root / kind; _probe_boundary_repo(src)
            nested = src / "nested"; nested.mkdir()
            if kind == "case":
                subprocess.run(["git", "init", "-q", str(nested)], check=True)
                (nested / "inner.txt").write_text("inner\n")
                subprocess.run(["git", "-C", str(nested), "add", "-A"], check=True)
                subprocess.run(["git", "-C", str(nested), "-c", "user.name=t", "-c", "user.email=t@t",
                                "commit", "-qm", "inner"], check=True)
                (nested / ".git").rename(nested / ".GIT")
                check("r1 大小寫現場有.GIT", (nested / ".GIT").exists(), "")
            else:
                shutil.rmtree(nested)
                subprocess.run(["git", "init", "-q", "--bare", str(nested)], check=True)
                check("r1 bare現場有HEAD/objects/refs", (nested / "HEAD").is_file()
                      and (nested / "objects").is_dir() and (nested / "refs").is_dir(), "")
            try:
                work = mod.make_sandbox(src); rejected = False
            except RuntimeError:
                work = None; rejected = True
            if work is not None: shutil.rmtree(work.parent)
            check("r1 巢狀Git必拒絕 " + kind, rejected, str(nested))


def t_probe_boundary_review1_trace_identity():
    import tempfile, os, subprocess, shutil
    from unittest.mock import patch
    mod = _load_probe_module("sp_boundary_r1_env")
    with tempfile.TemporaryDirectory(prefix="probe-boundary-r1-env-") as td:
        src = Path(td) / "src"; _probe_boundary_repo(src)
        marker = src / "trace.txt"; marker.write_text("ORIGINAL\n")
        before = marker.read_bytes(); work = None
        with patch.dict(os.environ, {"GIT_TRACE": str(marker)}):
            try: work = mod.make_sandbox(src)
            finally: pass
        check("r1 GIT_TRACE不改來源byte", marker.read_bytes() == before, str(len(marker.read_bytes())))
        if work is not None:
            name = subprocess.run(["git", "config", "--get", "user.name"], cwd=work,
                                  env=mod._git_env(), capture_output=True, text=True).stdout.strip()
            email = subprocess.run(["git", "config", "--get", "user.email"], cwd=work,
                                   env=mod._git_env(), capture_output=True, text=True).stdout.strip()
            check("r1 副本模型提交使用假身分", (name, email) == ("probe", "probe@local"), (name, email))
            shutil.rmtree(work.parent)


def t_probe_boundary_review1_keep_retry():
    import tempfile, json, io, contextlib, shutil, threading
    from unittest.mock import patch
    mod = _load_probe_module("sp_boundary_r1_keep")
    with tempfile.TemporaryDirectory(prefix="probe-boundary-r1-keep-") as td:
        root = Path(td); source = root / "src"; source_sc = _source_probe_fixture(source)
        ordinary = {"id": "ordinary", "prompt": "q", "expect": ["Bash"]}
        q = root / "q.jsonl"; q.write_text(json.dumps(ordinary) + "\n" + json.dumps(source_sc) + "\n")
        out = root / "out.json"; paths = []
        def runner(sc, work, *_args, **_kwargs):
            paths.append((sc["id"], work))
            return {**_probe_res(sc["id"], True), "first_tool": None, "secs": 0,
                    "limit_hit": False, "source_evidence": "absent" if sc.get("source_probe") else None}
        err = io.StringIO()
        with patch.object(mod.sys, "argv", ["probe", "--repo", str(source), "--scenarios", str(q), "--keep", "--out", str(out)]), \
             patch.object(mod, "run_one", side_effect=runner), patch.object(mod, "global_skills_health", return_value=[]), \
             contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            rc = mod.main()
        check("r1 keep普通題排在讀碼題前仍留下", rc == 0 and len(paths) == 2
              and paths[0][1].exists() and not paths[1][1].exists()
              and str(paths[0][1]) in err.getvalue(), (paths, err.getvalue()[-150:]))
        if paths and paths[0][1].exists(): shutil.rmtree(paths[0][1].parent)

        q.write_text(json.dumps(ordinary) + "\n")
        calls = []
        def limit_runner(sc, work, *_args, **_kwargs):
            calls.append(work)
            threading.Event().wait(0.02)
            return {**_probe_res(sc["id"], len(calls) > 1, "ok" if len(calls) > 1 else "儀器例外: limit"),
                    "first_tool": None, "secs": 0, "limit_hit": len(calls) == 1, "source_evidence": None}
        with patch.object(mod.sys, "argv", ["probe", "--repo", str(source), "--scenarios", str(q),
                                            "--wait-on-limit", "300", "--out", str(out)]), \
             patch.object(mod, "run_one", side_effect=limit_runner), \
             patch.object(mod, "global_skills_health", return_value=[]), patch.object(mod.time, "sleep"), \
             contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            rc = mod.main()
        data = json.loads(out.read_text()); retried = data["results"][0].get("retry_attempts", [])
        check("r1 用量重試的逐場成本仍入結果", rc == 0 and len(calls) == 2 and len(retried) == 1
              and retried[0].get("model_secs", 0) >= 0.01, data)


def t_probe_boundary_review2_linked_worktree():
    import tempfile, subprocess, shutil
    mod = _load_probe_module("sp_boundary_r2_worktree")
    with tempfile.TemporaryDirectory(prefix="probe-boundary-r2-worktree-") as td:
        root = Path(td); src = root / "src"; linked = root / "linked"
        _probe_boundary_repo(src)
        subprocess.run(["git", "-C", str(src), "worktree", "add", "-q", "-b", "linked", str(linked)], check=True)
        pointer = linked / ".git"; before = pointer.read_bytes(); work = None
        check("r2 現場確有外指linked worktree", (src / ".git/worktrees").is_dir()
              and str(src / ".git/worktrees") in before.decode(), before)
        try:
            work = mod.make_sandbox(src); rejected = False
        except RuntimeError:
            rejected = True
        finally:
            if work is not None: shutil.rmtree(work.parent)
        check("r2 有linked worktree的來源在副本建立前拒絕", rejected, str(work))
        check("r2 拒絕不改真linked指標", pointer.read_bytes() == before, pointer.read_bytes())


def t_probe_boundary_review2_effective_identity():
    import tempfile, os, subprocess, shutil
    from unittest.mock import patch
    mod = _load_probe_module("sp_boundary_r2_identity")
    with tempfile.TemporaryDirectory(prefix="probe-boundary-r2-identity-") as td:
        src = Path(td) / "src"; _probe_boundary_repo(src)
        (src / "pending.txt").write_text("snapshot change\n")
        real = {"GIT_AUTHOR_NAME": "REAL PERSON", "GIT_AUTHOR_EMAIL": "real@example.test",
                "GIT_COMMITTER_NAME": "REAL PERSON", "GIT_COMMITTER_EMAIL": "real@example.test"}
        work = None
        with patch.dict(os.environ, real):
            check("r2 身分覆蓋現場成立", os.environ["GIT_AUTHOR_NAME"] == "REAL PERSON", "")
            try:
                work = mod.make_sandbox(src)
                def ident():
                    return subprocess.run(["git", "log", "-1", "--format=%an <%ae>|%cn <%ce>"], cwd=work,
                                          env=mod._git_env(), capture_output=True, text=True, check=True).stdout.strip()
                check("r2 副本快照實際提交用假身分", ident() == "probe <probe@local>|probe <probe@local>", ident())
                (work / "model.txt").write_text("model change\n")
                subprocess.run(["git", "add", "-A"], cwd=work, env=mod._git_env(), check=True)
                subprocess.run(["git", "commit", "-qm", "model"], cwd=work, env=mod._git_env(), check=True)
                check("r2 模型後續提交用假身分", ident() == "probe <probe@local>|probe <probe@local>", ident())
            finally:
                if work is not None: shutil.rmtree(work.parent)


def t_probe_boundary_review2_health_unreadable():
    import tempfile, json, io, contextlib
    from unittest.mock import patch
    mod = _load_probe_module("sp_boundary_r2_health")
    with tempfile.TemporaryDirectory(prefix="probe-boundary-r2-health-") as td:
        root = Path(td); src = root / "src"; _probe_boundary_repo(src)
        q = root / "q.jsonl"; q.write_text("\n".join(json.dumps({"id": s, "prompt": "q", "expect": ["Bash"]})
                                                   for s in ("a", "b")) + "\n")
        out = root / "out.json"; calls = []
        def runner(sc, *_args, **_kwargs):
            calls.append(sc["id"])
            return {**_probe_res(sc["id"], True), "first_tool": None, "secs": 0, "limit_hit": False}
        argv = ["probe", "--repo", str(src), "--scenarios", str(q), "--out", str(out)]
        with patch.object(mod.sys, "argv", argv), patch.object(mod, "run_one", side_effect=runner), \
             patch.object(mod, "global_skills_health", side_effect=[OSError("health unreadable"), [], []]), \
             contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            rc = mod.main()
        data = json.loads(out.read_text())
        check("r2 健康檢查讀不到即停批且標fatal", rc == 3 and calls == ["a"]
              and data["fatal"] and data["inconclusive"] and data["valid_total"] == 0, data)
        out.unlink(); calls.clear()
        with patch.object(mod.sys, "argv", argv), patch.object(mod, "run_one", side_effect=runner), \
             patch.object(mod, "global_skills_health", side_effect=[[], [], OSError("final health unreadable")]), \
             contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            try:
                rc = mod.main(); threw = False
            except OSError:
                rc = None; threw = True
        data = json.loads(out.read_text()) if out.exists() else {}
        check("r2 最終健康檢查讀不到仍寫不可判紀錄", not threw and rc == 3
              and data.get("fatal") and data.get("inconclusive") and len(data.get("results", [])) == 2,
              (threw, rc, data))


def t_probe_boundary_review4_runner_error_checks_health():
    import tempfile, json, io, contextlib
    from unittest.mock import patch
    mod = _load_probe_module("sp_boundary_r4_runner")
    with tempfile.TemporaryDirectory(prefix="probe-boundary-r4-runner-") as td:
        root = Path(td); src = root / "src"; _probe_boundary_repo(src)
        q = root / "q.jsonl"; q.write_text("\n".join(json.dumps({"id": s, "prompt": "q", "expect": ["Bash"]})
                                                   for s in ("a", "b")) + "\n")
        out = root / "out.json"; events = []
        def runner(sc, *_args, **_kwargs):
            events.append("run:" + sc["id"])
            raise RuntimeError("model output failed")
        def health():
            events.append("health")
            if len(events) == 2:
                return [("damaged", "/tmp/broken")]
            return []
        argv = ["probe", "--repo", str(src), "--scenarios", str(q), "--out", str(out)]
        with patch.object(mod.sys, "argv", argv), patch.object(mod, "run_one", side_effect=runner), \
             patch.object(mod, "global_skills_health", side_effect=health), \
             contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            rc = mod.main()
        data = json.loads(out.read_text())
        check("r4 runner拋錯也先查健康再決定後題", events[:2] == ["run:a", "health"]
              and "run:b" not in events and rc == 3 and data["fatal"] and data["inconclusive"],
              (events, rc, data))


def t_probe_boundary_review4_fatal_batch_not_reused():
    import tempfile, json, io, contextlib, importlib.util
    from unittest.mock import patch
    mod = _load_probe_module("sp_boundary_r4_final")
    spec = importlib.util.spec_from_file_location("ablation_r4", Path(__file__).resolve().parents[1]
                                                  / "governance/eval/ablation_lumos_first.py")
    ablation = importlib.util.module_from_spec(spec); spec.loader.exec_module(ablation)
    with tempfile.TemporaryDirectory(prefix="probe-boundary-r4-final-") as td:
        root = Path(td); src = root / "src"; _probe_boundary_repo(src)
        q = root / "q.jsonl"; q.write_text("\n".join(json.dumps({"id": s, "prompt": "q", "expect": ["Bash"]})
                                                   for s in ("a", "b")) + "\n")
        outdir = root / "out"; outdir.mkdir(); out = outdir / "with-q-a-1.json"
        def runner(sc, *_args, **_kwargs):
            return {**_probe_res(sc["id"], True), "first_tool": None, "secs": 0, "limit_hit": False}
        argv = ["probe", "--repo", str(src), "--scenarios", str(q), "--out", str(out)]
        with patch.object(mod.sys, "argv", argv), patch.object(mod, "run_one", side_effect=runner), \
             patch.object(mod, "global_skills_health", side_effect=[[], [], OSError("final unreadable")]), \
             contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            rc = mod.main()
        data = json.loads(out.read_text()); loaded = ablation.load_results(outdir)
        merged = ablation.merge(outdir, ["a", "b"], 1)
        poisoned = ablation.collect_skills_health(outdir)
        check("r4 現場兩場成功但最終健康不可判", rc == 3 and data["fatal"] and data["inconclusive"]
              and len(data["results"]) == 2 and all(r["reason"] == "ok" for r in data["results"]), data)
        check("r4 下游不得重用致命批次", not loaded["with"] and ablation.needed(loaded, "with", "a", 1) == 1
              and merged["arms"]["with"]["n"] == 0 and bool(poisoned),
              (loaded["with"], merged["arms"]["with"], poisoned))


def t_probe_boundary_review4_legacy_poison_not_reused():
    import tempfile, json, importlib.util
    spec = importlib.util.spec_from_file_location("ablation_r4_legacy", Path(__file__).resolve().parents[1]
                                                  / "governance/eval/ablation_lumos_first.py")
    ablation = importlib.util.module_from_spec(spec); spec.loader.exec_module(ablation)
    with tempfile.TemporaryDirectory(prefix="probe-boundary-r4-legacy-") as td:
        for name, extras in (("skills", {"skills_health_bad": [["broken", "/tmp/broken"]]}),
                             ("rowfatal", {"inconclusive": True, "skills_health_bad": []})):
            outdir = Path(td) / name; outdir.mkdir()
            rows = [{"id": "a", "passed": True, "reason": "ok", "calls": [], "n_calls": 0}]
            if name == "rowfatal":
                rows.append({"id": "b", "passed": False, "reason": "儀器例外: cleanup", "fatal": True})
            (outdir / "with-q-a-1.json").write_text(json.dumps({"arm": "with", "results": rows, **extras}))
            loaded = ablation.load_results(outdir)
            merged = ablation.merge(outdir, ["a"], 1)
            poisoned = ablation.collect_skills_health(outdir)
            check("r4 舊schema事故檔排除 " + name, not loaded["with"]
                  and ablation.needed(loaded, "with", "a", 1) == 1
                  and merged["arms"]["with"]["n"] == 0 and bool(poisoned),
                  (loaded["with"], merged["arms"]["with"], poisoned))


def t_probe_boundary_review4_existing_poison_stops_dispatch():
    import tempfile, json, io, contextlib, importlib.util
    from unittest.mock import patch
    spec = importlib.util.spec_from_file_location("ablation_r4_preflight", Path(__file__).resolve().parents[1]
                                                  / "governance/eval/ablation_lumos_first.py")
    ablation = importlib.util.module_from_spec(spec); spec.loader.exec_module(ablation)
    with tempfile.TemporaryDirectory(prefix="probe-boundary-r4-preflight-") as td:
        root = Path(td); q = root / "q.jsonl"; q.write_text('{"id":"a","prompt":"q"}\n')
        outdir = root / "out"; outdir.mkdir()
        (outdir / "with-q-a-1.json").write_text(json.dumps({"arm": "with", "fatal": True,
            "inconclusive": True, "results": [{"id": "a", "passed": True, "reason": "ok"}]}))
        argv = ["ablation", "--max-per-window", "0", "--questions", str(q), "--runs", "1", "--workers", "1",
                "--arms", "with", "--out-dir", str(outdir)]
        with patch.object(ablation.sys, "argv", argv), \
             patch.object(ablation, "run_job", side_effect=lambda arm, qid, n, *_args: (arm, qid, "stub")) as runner, \
             patch.object(ablation.subprocess, "run", return_value=type("Version", (), {"stdout": "stub"})()), \
             contextlib.redirect_stdout(io.StringIO()):
            rc = ablation.main()
        summary = json.loads((outdir / "summary.json").read_text())
        check("r4 舊失效檔在補跑前就阻止新模型", runner.call_count == 0 and rc == 3
              and summary["arms"]["with"]["n"] == 0 and summary["skills_health_poisoned"],
              (runner.call_count, rc, summary))


def t_probe_boundary_review4_partial_output_stops_batch():
    import tempfile, json, threading, importlib.util
    from unittest.mock import patch
    spec = importlib.util.spec_from_file_location("ablation_r4_partial", Path(__file__).resolve().parents[1]
                                                  / "governance/eval/ablation_lumos_first.py")
    ablation = importlib.util.module_from_spec(spec); spec.loader.exec_module(ablation)
    with tempfile.TemporaryDirectory(prefix="probe-boundary-r4-partial-") as td:
        for shape in ("missing", "partial", "schema_missing", "schema_bad", "valid"):
            outdir = Path(td) / shape; outdir.mkdir(); stop = threading.Event()
            def run(cmd, **_kwargs):
                out = Path(cmd[cmd.index("--out") + 1])
                if shape == "partial":
                    out.write_text('{"results": [')
                elif shape in ("schema_missing", "schema_bad", "valid"):
                    data = {"arm": "with", "results": [{"id": "a", "passed": False,
                                                          "reason": "ordinary failure"}]}
                    if shape == "valid":
                        data.update({"fatal": False, "inconclusive": False, "skills_health_bad": []})
                    elif shape == "schema_bad":
                        data.update({"fatal": "", "inconclusive": "", "skills_health_bad": 0})
                    out.write_text(json.dumps(data))
                return type("Done", (), {"returncode": 1})()
            with patch.object(ablation.subprocess, "run", side_effect=run):
                status = ablation.run_job("with", "a", 1, [], 1, 1, outdir, 0, stop=stop)[2]
            check("r4 缺檔半檔停批但有效失敗可續 " + shape,
                  stop.is_set() is (shape != "valid"), (shape, status, stop.is_set()))


def t_probe_boundary_review4_missing_output_main():
    import tempfile, json, io, contextlib, importlib.util
    from unittest.mock import patch
    spec = importlib.util.spec_from_file_location("ablation_r4_missing_main", Path(__file__).resolve().parents[1]
                                                  / "governance/eval/ablation_lumos_first.py")
    ablation = importlib.util.module_from_spec(spec); spec.loader.exec_module(ablation)
    with tempfile.TemporaryDirectory(prefix="probe-boundary-r4-missing-main-") as td:
        root = Path(td); q = root / "q.jsonl"; q.write_text('{"id":"a","prompt":"q"}\n')
        outdir = root / "out"
        argv = ["ablation", "--max-per-window", "0", "--questions", str(q), "--runs", "1", "--workers", "1",
                "--arms", "with", "--out-dir", str(outdir)]
        calls = []
        def run(cmd, **_kwargs):
            calls.append(cmd)
            return type("Done", (), {"returncode": 1, "stdout": "stub"})()
        with patch.object(ablation.sys, "argv", argv), patch.object(ablation.subprocess, "run", side_effect=run), \
             contextlib.redirect_stdout(io.StringIO()):
            rc = ablation.main()
        summary = json.loads((outdir / "summary.json").read_text())
        check("r4 live缺檔要讓頂層與summary一起失效", len(calls) == 2 and rc == 3
              and bool(summary["skills_health_poisoned"]), (calls, rc, summary))


def t_probe_boundary_postreview_launch_exception_summary():
    import tempfile, json, io, contextlib, importlib.util
    from unittest.mock import patch
    spec = importlib.util.spec_from_file_location("ablation_launch_failure", Path(__file__).resolve().parents[1]
                                                  / "governance/eval/ablation_lumos_first.py")
    ablation = importlib.util.module_from_spec(spec); spec.loader.exec_module(ablation)
    for failure in (FileNotFoundError("probe interpreter missing"),
                    ablation.subprocess.TimeoutExpired("probe", 1)):
        with tempfile.TemporaryDirectory(prefix="probe-launch-failure-") as td:
            root = Path(td); q = root / "q.jsonl"
            q.write_text('{"id":"a","prompt":"a"}\n{"id":"b","prompt":"b"}\n')
            outdir = root / "out"; launched = []
            argv = ["ablation", "--max-per-window", "0", "--questions", str(q), "--runs", "1", "--workers", "1",
                    "--arms", "with", "--out-dir", str(outdir)]
            def run(cmd, **_kwargs):
                if cmd == ["claude", "--version"]:
                    return type("Version", (), {"stdout": "stub"})()
                launched.append(cmd)
                if isinstance(failure, ablation.subprocess.TimeoutExpired):
                    Path(cmd[cmd.index("--out") + 1]).write_text(json.dumps({
                        "arm": "with", "results": [{"id": "a", "passed": True, "reason": "ok"}],
                        "fatal": False, "inconclusive": False, "skills_health_bad": []}))
                raise failure
            rc = None
            with patch.object(ablation.sys, "argv", argv), patch.object(ablation.subprocess, "run", side_effect=run), \
                 contextlib.redirect_stdout(io.StringIO()):
                try:
                    rc = ablation.main()
                except type(failure):
                    pass
            summary = json.loads((outdir / "summary.json").read_text()) if (outdir / "summary.json").exists() else {}
            attempts = list(outdir.glob("with-q-*.json"))
            attempt = json.loads(attempts[0].read_text()) if len(attempts) == 1 else {}
            check("探針啟動例外須留失效摘要並停下一題 " + type(failure).__name__,
                  len(launched) == 1 and rc == 3 and bool(summary.get("skills_health_poisoned"))
                  and attempt.get("fatal") is True and attempt.get("results") == []
                  and attempt.get("failure_type") == type(failure).__name__
                  and attempt.get("arm") == "with" and attempt.get("qid") == "a"
                  and attempt.get("log_path") and attempt.get("retry_policy") == "confirm-no-live-probe-then-archive-recovery-paths-and-rerun"
                  and attempt.get("candidate_path")
                  and "cmd" not in attempt and "failure_message" not in attempt,
                  (type(failure).__name__, len(launched), rc, summary, attempt))
            with patch.object(ablation.sys, "argv", argv + ["--merge-only"]), \
                 patch.object(ablation.subprocess, "run", return_value=type("Version", (), {"stdout": "stub"})()), \
                 contextlib.redirect_stdout(io.StringIO()):
                merge_rc = ablation.main()
            merged = json.loads((outdir / "summary.json").read_text())
            check("失敗嘗試在下次純合併仍不可採信 " + type(failure).__name__,
                  merge_rc == 3 and bool(merged["skills_health_poisoned"])
                  and ablation.needed(ablation.load_results(outdir), "with", "a", 1) == 1,
                  (merge_rc, merged))


def t_probe_boundary_postreview_serial_dispatch():
    import tempfile, json, io, contextlib, importlib.util
    from unittest.mock import patch
    spec = importlib.util.spec_from_file_location("ablation_serial", Path(__file__).resolve().parents[1]
                                                  / "governance/eval/ablation_lumos_first.py")
    ablation = importlib.util.module_from_spec(spec); spec.loader.exec_module(ablation)
    with tempfile.TemporaryDirectory(prefix="probe-serial-dispatch-") as td:
        root = Path(td); q = root / "q.jsonl"
        q.write_text('{"id":"a","prompt":"a"}\n{"id":"b","prompt":"b"}\n')
        outdir = root / "out"; calls = []
        argv = ["ablation", "--max-per-window", "0", "--questions", str(q), "--runs", "1", "--workers", "1",
                "--arms", "with", "--out-dir", str(outdir)]
        def runner(arm, qid, n, files, timeout, max_turns, output, wait_on_limit, model, max_per_window, stop):
            calls.append(qid)
            stop.set()
            return (arm, qid, "stub failure")
        with patch.object(ablation.sys, "argv", argv), patch.object(ablation, "run_job", side_effect=runner), \
             patch.object(ablation.subprocess, "run", return_value=type("Version", (), {"stdout": "stub"})()), \
             contextlib.redirect_stdout(io.StringIO()):
            rc = ablation.main()
        summary = json.loads((outdir / "summary.json").read_text())
        check("事故後不得再啟動下一個工作", calls == ["a"] and rc == 3
              and bool(summary["skills_health_poisoned"]), (calls, rc, summary))
    with tempfile.TemporaryDirectory(prefix="probe-parallel-reject-") as td:
        q = Path(td) / "q.jsonl"; q.write_text('{"id":"a","prompt":"a"}\n')
        for value in ("0", "-1", "2"):
            outdir = Path(td) / ("out-" + value)
            argv = ["ablation", "--max-per-window", "0", "--questions", str(q), "--workers", value, "--out-dir", str(outdir)]
            rejected = False
            with patch.object(ablation.sys, "argv", argv), \
                 patch.object(ablation.subprocess, "run", return_value=type("Version", (), {"stdout": "stub"})()), \
                 patch.object(ablation, "run_job", return_value=("with", "a", "stub")) as runner, \
                 contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                try:
                    ablation.main()
                except (SystemExit, ValueError) as exc:
                    rejected = isinstance(exc, SystemExit) and exc.code == 2
            check("live 派工拒絕無效 workers 且不改寫目錄 " + value,
                  rejected and runner.call_count == 0 and not outdir.exists(),
                  (value, rejected, runner.call_count, outdir.exists()))
        outdir = Path(td) / "merge"; argv = ["ablation", "--max-per-window", "0", "--questions", str(q),
            "--workers", "2", "--merge-only", "--out-dir", str(outdir)]
        with patch.object(ablation.sys, "argv", argv), \
             patch.object(ablation.subprocess, "run", return_value=type("Version", (), {"stdout": "stub"})()), \
             patch.object(ablation, "run_job", return_value=("with", "a", "stub")) as runner, \
             contextlib.redirect_stdout(io.StringIO()):
            merge_rc = ablation.main()
        check("純合併不因 workers 舊參數誤擋", merge_rc == 0 and runner.call_count == 0,
              (merge_rc, runner.call_count))
        default_out = Path(td) / "default"
        default_argv = ["ablation", "--max-per-window", "0", "--questions", str(q), "--runs", "1", "--arms", "with",
                        "--out-dir", str(default_out)]
        with patch.object(ablation.sys, "argv", default_argv), \
             patch.object(ablation.subprocess, "run", return_value=type("Version", (), {"stdout": "stub"})()), \
             patch.object(ablation, "run_job", return_value=("with", "a", "stub")), \
             contextlib.redirect_stdout(io.StringIO()):
            ablation.main()
        meta = json.loads((default_out / "meta.json").read_text())
        check("省略 workers 時預設單路", meta["workers"] == 1, meta)


def t_probe_boundary_postreview_cross_process_lock():
    import tempfile, json, io, contextlib, importlib.util, multiprocessing, fcntl, os
    from unittest.mock import patch
    spec = importlib.util.spec_from_file_location("ablation_process_lock", Path(__file__).resolve().parents[1]
                                                  / "governance/eval/ablation_lumos_first.py")
    ablation = importlib.util.module_from_spec(spec); spec.loader.exec_module(ablation)
    with tempfile.TemporaryDirectory(prefix="probe-process-lock-") as td:
        root = Path(td); outdir = root / "out"; outdir.mkdir()
        q = root / "q.jsonl"; q.write_text('{"id":"a","prompt":"a"}\n')
        old_meta = b'{"old":"meta"}'; old_summary = b'{"old":"summary"}'
        (outdir / "meta.json").write_bytes(old_meta); (outdir / "summary.json").write_bytes(old_summary)
        ready = multiprocessing.get_context("fork").Event(); release = multiprocessing.get_context("fork").Event()
        def hold_lock():
            with open(outdir / ".ablation.lock", "a+") as f:
                fcntl.flock(f, fcntl.LOCK_EX)
                dir_fd = os.open(outdir, os.O_RDONLY | os.O_DIRECTORY)
                try:
                    fcntl.flock(dir_fd, fcntl.LOCK_EX)
                    ready.set(); release.wait(10)
                finally:
                    os.close(dir_fd)
        child = multiprocessing.get_context("fork").Process(target=hold_lock)
        child.start()
        try:
            held = ready.wait(5)
            argv = ["ablation", "--max-per-window", "0", "--questions", str(q), "--workers", "1", "--arms", "with",
                    "--runs", "1", "--out-dir", str(outdir)]
            with patch.object(ablation.sys, "argv", argv), \
                 patch.object(ablation.subprocess, "run", return_value=type("Version", (), {"stdout": "stub"})()), \
                 patch.object(ablation, "run_job", return_value=("with", "a", "stub")) as runner, \
                 contextlib.redirect_stdout(io.StringIO()):
                rc = ablation.main() if held else None
            check("另一進程持有批次鎖時拒絕派工且不覆寫舊摘要", held and rc == 3
                  and runner.call_count == 0 and (outdir / "meta.json").read_bytes() == old_meta
                  and (outdir / "summary.json").read_bytes() == old_summary,
                  (held, rc, runner.call_count))
        finally:
            release.set(); child.join(5)
            if child.is_alive():
                child.terminate(); child.join(5)


def t_probe_boundary_postreview_lockfile_replacement():
    import tempfile, io, contextlib, importlib.util, multiprocessing, fcntl, os
    from unittest.mock import patch
    spec = importlib.util.spec_from_file_location("ablation_lock_replacement", Path(__file__).resolve().parents[1]
                                                  / "governance/eval/ablation_lumos_first.py")
    ablation = importlib.util.module_from_spec(spec); spec.loader.exec_module(ablation)
    with tempfile.TemporaryDirectory(prefix="probe-lock-replacement-") as td:
        root = Path(td); outdir = root / "out"; outdir.mkdir()
        q = root / "q.jsonl"; q.write_text('{"id":"a","prompt":"a"}\n')
        ready = multiprocessing.get_context("fork").Event(); release = multiprocessing.get_context("fork").Event()
        def hold_lock():
            with open(outdir / ".ablation.lock", "a+") as f:
                fcntl.flock(f, fcntl.LOCK_EX)
                dir_fd = os.open(outdir, os.O_RDONLY | os.O_DIRECTORY)
                try:
                    fcntl.flock(dir_fd, fcntl.LOCK_EX)
                    (outdir / ".ablation.lock").unlink()
                    ready.set(); release.wait(10)
                finally:
                    os.close(dir_fd)
        child = multiprocessing.get_context("fork").Process(target=hold_lock); child.start()
        try:
            held = ready.wait(5)
            argv = ["ablation", "--max-per-window", "0", "--questions", str(q), "--runs", "1", "--arms", "with",
                    "--out-dir", str(outdir)]
            with patch.object(ablation.sys, "argv", argv), \
                 patch.object(ablation.subprocess, "run", return_value=type("Version", (), {"stdout": "stub"})()), \
                 patch.object(ablation, "_run_locked_batch", return_value=22) as batch, \
                 contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                rc = ablation.main() if held else None
            check("鎖檔被移除後第二批仍不得進入", held and rc == 3 and batch.call_count == 0,
                  (held, rc, batch.call_count))
        finally:
            release.set(); child.join(5)
            if child.is_alive():
                child.terminate(); child.join(5)


def t_probe_boundary_postreview_legacy_lock_interop():
    import tempfile, io, contextlib, importlib.util, multiprocessing, fcntl
    from unittest.mock import patch
    spec = importlib.util.spec_from_file_location("ablation_legacy_lock", Path(__file__).resolve().parents[1]
                                                  / "governance/eval/ablation_lumos_first.py")
    ablation = importlib.util.module_from_spec(spec); spec.loader.exec_module(ablation)
    with tempfile.TemporaryDirectory(prefix="probe-legacy-lock-") as td:
        root = Path(td); outdir = root / "out"; outdir.mkdir()
        q = root / "q.jsonl"; q.write_text('{"id":"a","prompt":"a"}\n')
        ready = multiprocessing.get_context("fork").Event(); release = multiprocessing.get_context("fork").Event()
        def hold_legacy_lock():
            with open(outdir / ".ablation.lock", "a+") as f:
                fcntl.flock(f, fcntl.LOCK_EX)
                ready.set(); release.wait(10)
        child = multiprocessing.get_context("fork").Process(target=hold_legacy_lock); child.start()
        try:
            held = ready.wait(5)
            argv = ["ablation", "--max-per-window", "0", "--questions", str(q), "--runs", "1", "--arms", "with",
                    "--out-dir", str(outdir)]
            with patch.object(ablation.sys, "argv", argv), \
                 patch.object(ablation, "_run_locked_batch", return_value=22) as batch, \
                 contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                rc = ablation.main() if held else None
            check("舊版批次只持鎖檔時新版仍拒絕進入", held and rc == 3 and batch.call_count == 0,
                  (held, rc, batch.call_count))
        finally:
            release.set(); child.join(5)
            if child.is_alive():
                child.terminate(); child.join(5)


def t_probe_boundary_postreview_cli_entry_and_modes():
    import tempfile, subprocess, stat, json
    script = Path(__file__).resolve().parents[1] / "governance/eval/ablation_lumos_first.py"
    with tempfile.TemporaryDirectory(prefix="probe-cli-entry-") as td:
        root = Path(td); q = root / "q.jsonl"
        q.write_text('{"id":"a","prompt":"a"}\n')
        outdir = root / "out"; outdir.mkdir()
        for name in ("meta.json", "summary.json", "summary.md"):
            path = outdir / name; path.write_text("old"); path.chmod(0o640)
        cmd = [sys.executable, str(script), "--questions", str(q), "--merge-only", "--out-dir", str(outdir)]
        done = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        summary = json.loads((outdir / "summary.json").read_text()) if done.returncode == 0 else {}
        check("真 CLI 入口須能純合併並產出摘要", done.returncode == 0
              and summary.get("expected_ids") == ["a"],
              (done.returncode, done.stderr[-400:]))
        check("原子取代仍保留既有普通摘要權限", done.returncode == 0
              and all(stat.S_IMODE((outdir / name).stat().st_mode) == 0o640
                      for name in ("meta.json", "summary.json", "summary.md")),
              {name: oct(stat.S_IMODE((outdir / name).stat().st_mode))
               for name in ("meta.json", "summary.json", "summary.md")})


def t_probe_boundary_postreview_symlink_outputs():
    import tempfile, io, contextlib, importlib.util, json
    from unittest.mock import patch
    spec = importlib.util.spec_from_file_location("ablation_symlink_outputs", Path(__file__).resolve().parents[1]
                                                  / "governance/eval/ablation_lumos_first.py")
    ablation = importlib.util.module_from_spec(spec); spec.loader.exec_module(ablation)
    with tempfile.TemporaryDirectory(prefix="probe-symlink-outputs-") as td:
        root = Path(td); outdir = root / "out"; outdir.mkdir()
        q = root / "q.jsonl"; q.write_text('{"id":"a","prompt":"a"}\n')
        victims = {}
        for name in ("meta.json", "summary.json", "summary.md"):
            victim = root / (name + ".victim"); victim.write_text("KEEP-ME")
            (outdir / name).symlink_to(victim); victims[name] = victim
        argv = ["ablation", "--max-per-window", "0", "--questions", str(q), "--merge-only", "--out-dir", str(outdir)]
        with patch.object(ablation.sys, "argv", argv), \
             patch.object(ablation.subprocess, "run", return_value=type("Version", (), {"stdout": "stub"})()), \
             contextlib.redirect_stdout(io.StringIO()):
            rc = ablation.main()
        check("摘要落檔不得跟隨既有符號連結到目錄外", rc == 0
              and all(v.read_text() == "KEEP-ME" for v in victims.values())
              and all(not (outdir / name).is_symlink() for name in ("summary.json", "summary.md"))
              and (outdir / "meta.json").is_symlink()
              and "來源日期未知" in (outdir / "summary.md").read_text()
              and isinstance(json.loads((outdir / "summary.json").read_text()), dict),
              (rc, {k: v.read_text()[:40] for k, v in victims.items()}))


def t_probe_boundary_postreview_long_qid():
    import tempfile, io, contextlib, importlib.util, json
    from unittest.mock import patch
    spec = importlib.util.spec_from_file_location("ablation_long_qid", Path(__file__).resolve().parents[1]
                                                  / "governance/eval/ablation_lumos_first.py")
    ablation = importlib.util.module_from_spec(spec); spec.loader.exec_module(ablation)
    with tempfile.TemporaryDirectory(prefix="probe-long-qid-") as td:
        root = Path(td); qid = "q" * 220; q = root / "q.jsonl"
        q.write_text(json.dumps({"id": qid, "prompt": "a"}) + "\n")
        outdir = root / "out"
        argv = ["ablation", "--max-per-window", "0", "--questions", str(q), "--runs", "1", "--arms", "with",
                "--out-dir", str(outdir)]
        def run(cmd, **_kwargs):
            if cmd == ["claude", "--version"]:
                return type("Version", (), {"stdout": "stub"})()
            Path(cmd[cmd.index("--out") + 1]).write_text(json.dumps({
                "arm": "with", "results": [{"id": qid, "passed": True, "reason": "ok"}],
                "fatal": False, "inconclusive": False, "skills_health_bad": []}))
            return type("Done", (), {"returncode": 0})()
        with patch.object(ablation.sys, "argv", argv), patch.object(ablation.subprocess, "run", side_effect=run), \
             contextlib.redirect_stdout(io.StringIO()):
            try:
                rc = ablation.main()
            except OSError:
                rc = None
        check("長題號不使結果檔名超長且仍能寫摘要", rc == 0
              and (outdir / "summary.json").exists() and len(list(outdir.glob("with-q-*.json"))) == 1,
              (rc, list(outdir.iterdir())))


def t_probe_boundary_postreview_archive_interrupt():
    import tempfile, io, contextlib, importlib.util, json
    from unittest.mock import patch
    spec = importlib.util.spec_from_file_location("ablation_archive_interrupt", Path(__file__).resolve().parents[1]
                                                  / "governance/eval/ablation_lumos_first.py")
    ablation = importlib.util.module_from_spec(spec); spec.loader.exec_module(ablation)
    with tempfile.TemporaryDirectory(prefix="probe-archive-interrupt-") as td:
        root = Path(td); outdir = root / "out"; outdir.mkdir()
        def run(cmd, **_kwargs):
            out = Path(cmd[cmd.index("--out") + 1])
            out.write_text(json.dumps({"arm": "with", "results": [{"id": "a", "passed": True}],
                                       "fatal": False, "inconclusive": False, "skills_health_bad": []}))
            raise ablation.subprocess.TimeoutExpired("probe", 1)
        old_replace = Path.replace
        interrupted = []
        def interrupt_archive(path, target):
            if str(target).endswith(".failed"):
                interrupted.append("replace")
                raise KeyboardInterrupt()
            return old_replace(path, target)
        old_atomic = getattr(ablation, "_atomic_write_bytes", None)
        def interrupt_atomic_archive(path, data):
            if str(path).endswith(".failed"):
                interrupted.append("archive")
                raise KeyboardInterrupt()
            return old_atomic(path, data)
        with patch.object(ablation.subprocess, "run", side_effect=run), \
             patch.object(Path, "replace", interrupt_archive), \
             patch.object(ablation, "_atomic_write_bytes", side_effect=interrupt_atomic_archive, create=True):
            try:
                ablation.run_job("with", "a", 1, ["dummy"], 1, 1, outdir, 1)
            except KeyboardInterrupt:
                pass
        # 新碼會先透過 _atomic_write_text 寫 fatal，才呼叫 _atomic_write_bytes 歸檔；
        # 舊碼會在 Path.replace 原結果時中斷。兩版都在歸檔處故障。
        finals = list(outdir.glob("with-q-*.json"))
        check("歸檔注入確實發生且 fatal 已先落地", bool(interrupted) and len(finals) == 1
              and json.loads(finals[0].read_text()).get("fatal") is True
              and bool(ablation.collect_skills_health(outdir))
              and ablation.needed(ablation.load_results(outdir), "with", "a", 1) == 1,
              (interrupted, list(outdir.iterdir())))


def t_probe_boundary_formal_dispatch_fail_closed():
    """正式審查反例：子程序失敗、父程序中斷、schema、窗口與顯示都不得假綠。"""
    import tempfile, json, io, contextlib, importlib.util
    from unittest.mock import patch
    spec = importlib.util.spec_from_file_location("ablation_formal", Path(__file__).resolve().parents[1]
                                                  / "governance/eval/ablation_lumos_first.py")
    ablation = importlib.util.module_from_spec(spec); spec.loader.exec_module(ablation)
    with tempfile.TemporaryDirectory(prefix="probe-formal-") as td:
        root = Path(td); outdir = root / "out"; outdir.mkdir()
        def result(cmd, **_kwargs):
            Path(cmd[cmd.index("--out") + 1]).write_text(json.dumps({
                "arm": "with", "results": [{"id": "a", "passed": True}], "fatal": False,
                "inconclusive": False, "skills_health_bad": []}))
            return type("Result", (), {"returncode": 2})()
        with patch.object(ablation.subprocess, "run", side_effect=result):
            ablation.run_job("with", "a", 1, ["dummy"], 1, 1, outdir, 1)
        check("非零退出須留下跨執行失效紀錄", bool(ablation.collect_skills_health(outdir))
              and ablation.needed(ablation.load_results(outdir), "with", "a", 1) == 1,
              list(outdir.iterdir()))
    with tempfile.TemporaryDirectory(prefix="probe-formal-interrupt-") as td:
        outdir = Path(td)
        with patch.object(ablation.subprocess, "run", side_effect=KeyboardInterrupt):
            try:
                ablation.run_job("with", "a", 1, ["dummy"], 1, 1, outdir, 1)
            except KeyboardInterrupt:
                pass
        check("父程序中斷後仍保留未完成標記", bool(ablation.collect_skills_health(outdir)),
              list(outdir.iterdir()))
    with tempfile.TemporaryDirectory(prefix="probe-formal-enospc-") as td:
        outdir = Path(td); wrote = []
        real_write = ablation._atomic_write_text
        def fail_tombstone(path, content):
            if path.suffix == ".json":
                wrote.append("tombstone")
                raise OSError(28, "No space left on device")
            return real_write(path, content)
        def write_then_fail(cmd, **_kwargs):
            Path(cmd[cmd.index("--out") + 1]).write_text(json.dumps({
                "arm": "with", "results": [{"id": "a", "passed": True}], "fatal": False,
                "inconclusive": False, "skills_health_bad": []}))
            raise FileNotFoundError("injected launch failure")
        with patch.object(ablation.subprocess, "run", side_effect=write_then_fail), \
             patch.object(ablation, "_atomic_write_text", side_effect=fail_tombstone):
            try:
                ablation.run_job("with", "a", 1, ["dummy"], 1, 1, outdir, 1)
            except OSError:
                pass
        check("fatal 落檔二次失敗仍不得採信舊成功列", wrote == ["tombstone"]
              and bool(ablation.collect_skills_health(outdir))
              and ablation.needed(ablation.load_results(outdir), "with", "a", 1) == 1,
              (wrote, list(outdir.iterdir())))
    with tempfile.TemporaryDirectory(prefix="probe-formal-schema-") as td:
        outdir = Path(td)
        (outdir / "with-q-bad.json").write_text(json.dumps({"arm": "with", "results": [
            {"id": "a", "passed": "false"}], "fatal": False, "inconclusive": False,
            "skills_health_bad": []}))
        check("錯誤布林型別須標整批失效", bool(ablation.collect_skills_health(outdir))
              and not ablation.load_results(outdir)["with"], ablation.load_results(outdir))
        (outdir / "with-q-bad.json").write_text(json.dumps({"arm": "with", "results": [
            {"id": "a", "passed": True, "arm": "without"}], "fatal": False,
            "inconclusive": False, "skills_health_bad": []}))
        check("逐場組別不一致須標整批失效", bool(ablation.collect_skills_health(outdir))
              and not ablation.load_results(outdir)["with"], ablation.load_results(outdir))
        for bad_field in ({"n_calls": "1"}, {"answer_content_ok": "false"}, {"limit_hit": "false"}):
            (outdir / "with-q-bad.json").write_text(json.dumps({"arm": "with", "results": [
                {"id": "a", "passed": True, **bad_field}], "fatal": False,
                "inconclusive": False, "skills_health_bad": []}))
            check("錯型計分欄位拒收 " + str(bad_field), bool(ablation.collect_skills_health(outdir))
                  and not ablation.load_results(outdir)["with"], ablation.load_results(outdir))
    with tempfile.TemporaryDirectory(prefix="probe-formal-cap-") as td:
        outdir = Path(td)
        def count(cmd, **_kwargs):
            result_data = {"arm": "with", "results": [{"id": "a", "passed": True}],
                           "fatal": False, "inconclusive": False, "skills_health_bad": []}
            Path(cmd[cmd.index("--out") + 1]).write_text(json.dumps(result_data))
            return type("Result", (), {"returncode": 0})()
        ledger = outdir / "usage.sqlite3"
        ablation.attempt_ledger_remaining(ledger, 50, now=1000)
        with patch.object(ablation.subprocess, "run", side_effect=count) as run, \
             patch.object(ablation.time, "time", return_value=20000):
            ablation.run_job("with", "a", 1000, ["dummy"], 1, 1, outdir, 1, max_per_window=50, attempt_ledger=ledger)
        check("單一工作不可超過窗口剩餘額度", run.call_count == 1 and
              int(run.call_args.args[0][run.call_args.args[0].index("--runs") + 1]) <= 50
              and run.call_args.args[0][run.call_args.args[0].index("--max-attempts") + 1] == "50",
              run.call_args)
    summary = {"arms": {"with": {"m1_passed": 0, "n": 0, "m1_rate": None,
             "m2_ever": 0, "m2_n": 0, "m2_rate": None, "m3_first_idx_median": None, "m3_n": 0,
             "m4_gated_passed": 0, "m4_gated_n": 0, "m4_content_passed": 0, "m4_content_n": 0,
             "inconsistent_questions": [], "missing": 1, "limit_hits": 0, "instrument_errors": 0},
             "without": {}}, "expected_ids": ["a"], "runs": 1, "m1_delta_pp": None,
             "class_counts": {}, "per_question": {}, "skills_health_poisoned": [("bad.json", ["fatal"])]}
    summary["arms"]["without"] = summary["arms"]["with"].copy()
    md = ablation.render_md(summary, {"date": "test", "claude_version": "stub"})
    check("Markdown 摘要須直接標出整批失效", "不可採信" in md and "bad.json" in md, md[:250])


def t_probe_boundary_formal_parent_killed_child_continues():
    """真進程反例：父程序被殺後子程序仍落有效外觀結果，下一批不得採信。"""
    import tempfile, subprocess, time, json
    with tempfile.TemporaryDirectory(prefix="probe-parent-killed-") as td:
        root = Path(td); outdir = root / "out"; outdir.mkdir()
        started = root / "child-started"; probe = root / "child_probe.py"
        probe.write_text("import argparse,json,os,time\nfrom pathlib import Path\n"
                         "a=argparse.ArgumentParser(add_help=False);a.add_argument('--out');v,_=a.parse_known_args()\n"
                         f"Path({str(started)!r}).write_text(str(os.getpid()))\n"
                         "time.sleep(0.5)\n"
                         "Path(v.out).write_text(json.dumps({'arm':'with','results':[{'id':'a','passed':True}],"
                         "'fatal':False,'inconclusive':False,'skills_health_bad':[]}))\n")
        runner = Path(__file__).resolve().parents[1] / "governance/eval/ablation_lumos_first.py"
        parent_code = ("import importlib.util\nfrom pathlib import Path\n"
                       f"s=importlib.util.spec_from_file_location('ablation_kill',{str(runner)!r})\n"
                       "m=importlib.util.module_from_spec(s);s.loader.exec_module(m)\n"
                       f"m.PROBE=Path({str(probe)!r})\n"
                       f"m.run_job('with','a',1,['dummy'],1,1,Path({str(outdir)!r}),1)\n")
        proc = subprocess.Popen([sys.executable, "-c", parent_code],
                                cwd=str(Path(__file__).resolve().parents[1]),
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        deadline = time.monotonic() + 5
        try:
            while not started.exists() and proc.poll() is None and time.monotonic() < deadline:
                time.sleep(0.02)
            check("父程序中斷反例確實啟動子程序", started.exists(), proc.poll())
            proc.kill(); proc.wait(timeout=5)
            while not list(outdir.glob("*.candidate")) and time.monotonic() < deadline:
                time.sleep(0.02)
            spec = __import__("importlib.util", fromlist=["spec_from_file_location"])
            ms = spec.spec_from_file_location("ablation_kill_check", runner)
            m = spec.module_from_spec(ms); ms.loader.exec_module(m)
            check("子程序在父程序死後只留候選檔且不得抵缺場", bool(list(outdir.glob("*.candidate")))
                  and not list(outdir.glob("with-q-*.json"))
                  and bool(m.collect_skills_health(outdir))
                  and m.needed(m.load_results(outdir), "with", "a", 1) == 1,
                  list(outdir.iterdir()))
        finally:
            if proc.poll() is None:
                proc.kill(); proc.wait(timeout=5)


def t_probe_boundary_formal_input_validation():
    """不啟動模型即可判定輸入選取與路徑是否封閉。"""
    import tempfile, io, contextlib, importlib.util, subprocess, os, json
    from unittest.mock import patch
    spec = importlib.util.spec_from_file_location("ablation_formal_input", Path(__file__).resolve().parents[1]
                                                  / "governance/eval/ablation_lumos_first.py")
    ablation = importlib.util.module_from_spec(spec); spec.loader.exec_module(ablation)
    with tempfile.TemporaryDirectory(prefix="probe-formal-input-") as td:
        root = Path(td); q = root / "q.jsonl"; outdir = root / "out"
        for qid in ("", "a,b", "a\nspoof"):
            q.write_text(__import__("json").dumps({"id": qid}) + "\n")
            try:
                ids = ablation.load_ids([str(q)])
            except ValueError:
                ids = []
            check("非法題號入口須拒絕 " + repr(qid), not ids, ids)
        q.write_text('{"id":"a"}\n')
        for arms in ("with,with", "../escaped", "with,"):
            argv = ["ablation", "--max-per-window", "0", "--questions", str(q), "--arms", arms, "--out-dir", str(outdir)]
            rejected = False
            with patch.object(ablation.sys, "argv", argv), contextlib.redirect_stderr(io.StringIO()):
                try:
                    ablation.main()
                except SystemExit as exc:
                    rejected = exc.code == 2
            check("非法組別在落檔前拒絕 " + arms, rejected and not outdir.exists(),
                  (rejected, list(root.iterdir())))
        q.write_text('{"id":"a"}\n{"id":"a-extra"}\n')
        probe = Path(__file__).resolve().parents[1] / "scripts/scenario_probe.py"
        exact = subprocess.run([sys.executable, str(probe), "--scenarios", str(q),
                                "--exact-id", "a", "--dry-list"], capture_output=True, text=True)
        absent = subprocess.run([sys.executable, str(probe), "--scenarios", str(q),
                                 "--exact-id", "missing", "--dry-list"], capture_output=True, text=True)
        check("精確選題只得單一 id，缺題要拒絕", exact.returncode == 0 and exact.stdout.strip() == "a"
              and absent.returncode == 2, (exact.stdout, exact.stderr, absent.returncode))
        q.write_text('{"id":"a"}\n')
        captured = []
        def fake_run(cmd, **_kwargs):
            if cmd == ["claude", "--version"]:
                return type("Version", (), {"stdout": "stub"})()
            target = Path(cmd[cmd.index("--out") + 1]); captured.append(target)
            target.write_text(json.dumps({"arm": "with", "results": [{"id": "a", "passed": True}],
                                          "fatal": False, "inconclusive": False, "skills_health_bad": []}))
            return type("Result", (), {"returncode": 0})()
        old_cwd = Path.cwd()
        try:
            os.chdir(root)
            argv = ["ablation", "--max-per-window", "0", "--questions", str(q), "--arms", "with", "--runs", "1",
                    "--out-dir", "relative/out"]
            with patch.object(ablation.sys, "argv", argv), patch.object(ablation.subprocess, "run", side_effect=fake_run), \
                 contextlib.redirect_stdout(io.StringIO()):
                rc = ablation.main()
        finally:
            os.chdir(old_cwd)
        check("相對輸出路徑與鎖指向同一絕對目錄", rc == 0 and len(captured) == 1
              and captured[0].is_absolute() and captured[0].parent.resolve() == (root / "relative/out").resolve(),
              (rc, captured))
        meta = root / "relative/out/meta.json"
        meta.write_text(json.dumps({"date": "2025-01-02", "claude_version": "historical"}))
        with patch.object(ablation.sys, "argv", ["ablation", "--max-per-window", "0", "--questions", str(q), "--merge-only",
                                                "--out-dir", "relative/out"]), \
             patch.object(ablation.subprocess, "run", side_effect=AssertionError("merge-only must not query current CLI")), \
             contextlib.redirect_stdout(io.StringIO()):
            old_cwd = Path.cwd()
            try:
                os.chdir(root)
                merge_rc = ablation.main()
            finally:
                os.chdir(old_cwd)
        check("純合併保留來源版本，不能冒稱當前 CLI", merge_rc == 0
              and json.loads(meta.read_text())["claude_version"] == "historical"
              and "historical" in (meta.parent / "summary.md").read_text(), meta.read_text())
        meta.write_text("{}")
        with patch.object(ablation.sys, "argv", ["ablation", "--max-per-window", "0", "--questions", str(q), "--merge-only",
                                                "--out-dir", "relative/out"]), \
             patch.object(ablation.subprocess, "run", side_effect=AssertionError("merge-only must not query current CLI")), \
             contextlib.redirect_stdout(io.StringIO()):
            old_cwd = Path.cwd()
            try:
                os.chdir(root)
                unknown_rc = ablation.main()
            finally:
                os.chdir(old_cwd)
        unknown_report = (meta.parent / "summary.md").read_text()
        check("歷史 meta 空物件要明寫來源未知", unknown_rc == 0
              and meta.read_text() == "{}"
              and "來源日期未知" in unknown_report
              and "來源版本未知" in unknown_report,
              (meta.read_text(), unknown_report[:200]))


def t_probe_boundary_formal_second_round_regressions():
    """先證明事故路徑被執行，再驗歸檔、短列、錯型、題號與窗口不假綠。"""
    import tempfile, json, importlib.util, time
    from unittest.mock import patch
    spec = importlib.util.spec_from_file_location("ablation_formal_r2", Path(__file__).resolve().parents[1]
                                                  / "governance/eval/ablation_lumos_first.py")
    ablation = importlib.util.module_from_spec(spec); spec.loader.exec_module(ablation)
    with tempfile.TemporaryDirectory(prefix="probe-formal-r2-") as td:
        root = Path(td); outdir = root / "out"; outdir.mkdir()
        def success_looking(cmd, **_kwargs):
            target = Path(cmd[cmd.index("--out") + 1])
            target.write_text(json.dumps({"arm": "with", "results": [{"id": "a", "passed": True}],
                                          "fatal": False, "inconclusive": False, "skills_health_bad": []}))
            return type("Result", (), {"returncode": 2})()
        with patch.object(ablation.subprocess, "run", side_effect=success_looking) as runner:
            ablation.run_job("with", "a", 1, ["dummy"], 1, 1, outdir, 1)
        check("事故反例確實叫到子程序且留下成功外觀 byte", runner.call_count == 1
              and bool(list(outdir.glob("*.candidate")))
              and json.loads(next(outdir.glob("*.candidate")).read_text())["results"][0]["passed"],
              list(outdir.iterdir()))
        for marker in outdir.glob("*.pending"):
            marker.rename(marker.with_suffix(".archived"))
        final_json = list(outdir.glob("with-q-*.json"))
        check("只歸檔事故標記也不得讓候選列復活", bool(final_json)
              and all(json.loads(p.read_text()).get("fatal") is True for p in final_json)
              and bool(ablation.collect_skills_health(outdir))
              and ablation.needed(ablation.load_results(outdir), "with", "a", 1) == 1,
              list(outdir.iterdir()))
    with tempfile.TemporaryDirectory(prefix="probe-formal-r2-short-") as td:
        outdir = Path(td)
        def one_of_two(cmd, **_kwargs):
            Path(cmd[cmd.index("--out") + 1]).write_text(json.dumps({
                "arm": "with", "results": [{"id": "a", "passed": True}], "fatal": False,
                "inconclusive": False, "skills_health_bad": []}))
            return type("Result", (), {"returncode": 0})()
        with patch.object(ablation.subprocess, "run", side_effect=one_of_two) as runner:
            ablation.run_job("with", "a", 2, ["dummy"], 1, 1, outdir, 1)
        check("成功退出但少一列仍是整批失效", runner.call_count == 1
              and bool(ablation.collect_skills_health(outdir))
              and ablation.needed(ablation.load_results(outdir), "with", "a", 2) == 2,
              list(outdir.iterdir()))
    with tempfile.TemporaryDirectory(prefix="probe-formal-r2-schema-") as td:
        outdir = Path(td); path = outdir / "with-q-bad.json"
        base = {"arm": "with", "results": [{"id": "a", "passed": True, "reason": "ok"}],
                "fatal": False, "inconclusive": False, "skills_health_bad": []}
        for label, mutate in (
            ("reason", lambda d: d["results"][0].update(reason=["儀器例外: timeout"])),
            ("skills_health_bad", lambda d: d.update(skills_health_bad="")),
            ("fatal", lambda d: d.update(fatal=0)),
            ("inconclusive", lambda d: d.update(inconclusive=[])),
            ("non-dict row", lambda d: d["results"].append("壞元素")),
        ):
            d = json.loads(json.dumps(base)); mutate(d); path.write_text(json.dumps(d))
            check("錯型整批拒收 " + label, bool(ablation.collect_skills_health(outdir))
                  and ablation.needed(ablation.load_results(outdir), "with", "a", 1) == 1,
                  (label, ablation.collect_skills_health(outdir)))
    with tempfile.TemporaryDirectory(prefix="probe-formal-r2-unrelated-") as td:
        outdir = Path(td)
        (outdir / "notes.json").write_text('{"memo":"operator note"}')
        (outdir / "with.json").write_text('{"memo":"old unrelated export"}')
        check("非探針檔名的 JSON 不應毒化專用輸出目錄", not ablation.collect_skills_health(outdir)
              and not ablation.load_results(outdir)["with"], ablation.collect_skills_health(outdir))
    with tempfile.TemporaryDirectory(prefix="probe-formal-r2-ids-") as td:
        q = Path(td) / "q.jsonl"
        for qid in ("   ", "a\u0085spoof", "a\u202espoof"):
            q.write_text(json.dumps({"id": qid}) + "\n")
            try:
                ablation.load_ids([str(q)]); rejected = False
            except ValueError:
                rejected = True
            check("不可見題號須在派工前拒絕 " + repr(qid), rejected, qid)
        q.write_text('{"id":"a"}\n{"id":"a"}\n')
        try:
            ablation.load_ids([str(q)]); duplicate_rejected = False
        except ValueError:
            duplicate_rejected = True
        check("重複題號須在派工前拒絕", duplicate_rejected, q.read_text())
        q.write_text('{"id":"-x","prompt":"q","expect":["Bash"]}\n')
        probe = Path(__file__).resolve().parents[1] / "scripts/scenario_probe.py"
        dash = __import__("subprocess").run([sys.executable, str(probe), "--scenarios", str(q),
                                             "--exact-id=-x", "--dry-list"], capture_output=True, text=True)
        check("以短線起頭的題號可用 argparse 等號形式精確選取", dash.returncode == 0
              and dash.stdout.strip() == "-x", (dash.returncode, dash.stderr))
        with tempfile.TemporaryDirectory(prefix="probe-formal-r2-dash-out-") as out_td:
            def dash_result(cmd, **_kwargs):
                Path(cmd[cmd.index("--out") + 1]).write_text(json.dumps({
                    "arm": "with", "results": [{"id": "-x", "passed": True}], "fatal": False,
                    "inconclusive": False, "skills_health_bad": []}))
                return type("Result", (), {"returncode": 0})()
            with patch.object(ablation.subprocess, "run", side_effect=dash_result) as runner:
                ablation.run_job("with", "-x", 1, [str(q)], 1, 1, Path(out_td), 1)
            check("派工傳短線題號時使用等號形式", runner.call_count == 1
                  and "--exact-id=-x" in runner.call_args.args[0], runner.call_args)
    with tempfile.TemporaryDirectory(prefix="probe-formal-r2-window-") as td:
        outdir = Path(td)
        (outdir / "with-q-1.json").write_text(json.dumps({
            "arm": "with", "results": [{"id": "a", "passed": True,
                                          "retry_attempts": [{"reason": "limit"}, {"reason": "limit"}]}],
            "fatal": False, "inconclusive": False, "skills_health_bad": []}))
        check("窗口要把兩次重試與最後嘗試都算進去", ablation.runs_in_window(outdir, now=time.time()) == 3,
              ablation.runs_in_window(outdir, now=time.time()))
    rows = [{"id": "a", "passed": True}] * 3
    stats = ablation._arm_stats(rows, ["a", "b"], 1)
    check("別題多跑不能遮住缺題", stats["missing"] == 1, stats["missing"])


def t_probe_boundary_formal_retry_budget():
    """實跑探針控制流：用量重試必須消耗批次嘗試額度，不能多啟動模型。"""
    import tempfile, json, io, contextlib
    from unittest.mock import patch
    mod = _load_probe_module("sp_formal_retry_budget")
    with tempfile.TemporaryDirectory(prefix="probe-formal-budget-") as td:
        root = Path(td); source = root / "src"; _probe_boundary_repo(source)
        q = root / "q.jsonl"; q.write_text(json.dumps({"id": "a", "prompt": "q", "expect": ["Bash"]}) + "\n")
        out = root / "out.json"; calls = []
        def runner(sc, work, *_args, **_kwargs):
            calls.append(work)
            return {**_probe_res(sc["id"], len(calls) > 1, "ok" if len(calls) > 1 else "儀器例外: limit"),
                    "first_tool": None, "secs": 0, "limit_hit": len(calls) == 1, "source_evidence": None}
        argv = ["probe", "--repo", str(source), "--scenarios", str(q), "--runs", "2",
                "--wait-on-limit", "300", "--max-attempts", "2", "--out", str(out)]
        with patch.object(mod.sys, "argv", argv), patch.object(mod, "run_one", side_effect=runner), \
             patch.object(mod, "global_skills_health", return_value=[]), patch.object(mod.time, "sleep"), \
             contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            rc = mod.main()
        data = json.loads(out.read_text())
        check("重試確實發生且額度用盡前只叫兩次模型", len(calls) == 2
              and len(data["results"][0].get("retry_attempts", [])) == 1,
              (len(calls), data))
        check("額度用盡不能再啟動第三次且整批 fatal", rc == 3 and data["fatal"] is True
              and data["inconclusive"] is True and len(calls) == 2,
              (rc, len(calls), data))


def t_probe_boundary_persistent_ledger_stop_contracts():
    """從 CLI 結果與模型啟動數驗拒絕與重試，預期不重抄用量算法。"""
    import tempfile, json, io, contextlib
    from unittest.mock import patch
    mod = _load_probe_module("sp_persistent_stop")
    with tempfile.TemporaryDirectory(prefix="probe-ledger-stop-") as td:
        root = Path(td); source = root / "src"; _probe_boundary_repo(source)
        q = root / "q.jsonl"
        q.write_text(json.dumps({"id": "a", "prompt": "q", "expect": ["Bash"]}) + "\n")
        out = root / "out.json"; ledger = root / "usage.sqlite3"
        mod.attempt_ledger_remaining(ledger, 1, now=1000)
        mod.claim_model_attempt(ledger, 1, now=20000)
        argv = ["probe", "--repo", str(source), "--scenarios", str(q), "--runs", "2",
                "--wait-on-limit", "300", "--max-per-window", "1", "--attempt-ledger", str(ledger), "--out", str(out)]
        with patch.object(mod.sys, "argv", argv), patch.object(mod.time, "time", return_value=20001), \
             patch.object(mod.time, "sleep") as sleeping, patch.object(mod, "global_skills_health", return_value=[]), \
             contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            rc = mod.main()
        data = json.loads(out.read_text()); row = data["results"][0]
        check("claim 被拒絕產生整批不可判而非計分失敗", rc == 3 and data["fatal"] and data["inconclusive"]
              and data["valid_total"] == 0 and len(data["results"]) == 1, data)
        check("本機達限列保留零工具與非供應商上限", row["fatal"] and row["calls"] == []
              and row["n_calls"] == 0 and row["limit_hit"] is False and sleeping.call_count == 0, row)
        # 供應商回上限且 runner 已 claim 持久帳最後一格：直接停止，不能先等 300 秒。
        # 刻意不設 --max-attempts，避免批次額度先截斷而讓持久帳分支壞掉仍假綠。
        retry_ledger = root / "retry-usage.sqlite3"
        mod.attempt_ledger_remaining(retry_ledger, 1, now=1000)
        argv = ["probe", "--repo", str(source), "--scenarios", str(q), "--wait-on-limit", "300",
                "--max-per-window", "1", "--attempt-ledger", str(retry_ledger), "--out", str(out)]
        limited = {**_probe_res("a", False, "儀器例外: limit"), "first_tool": None,
                   "secs": 0, "limit_hit": True, "source_evidence": None}
        def claim_then_limit(*_args, **_kwargs):
            check("供應商回上限前已真正 claim 最後一格",
                  mod.claim_model_attempt(retry_ledger, 1, now=20000))
            return limited
        with patch.object(mod.sys, "argv", argv), patch.object(mod, "run_one", side_effect=claim_then_limit) as model, \
             patch.object(mod.time, "time", return_value=20000), patch.object(mod.time, "sleep") as sleeping, \
             patch.object(mod, "global_skills_health", return_value=[]), \
             contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            rc = mod.main()
        data = json.loads(out.read_text())
        check("最後一次撞供應商上限後零等待零重試", rc == 3 and data["fatal"]
              and model.call_count == 1 and sleeping.call_count == 0, (rc, model.call_count, sleeping.call_count, data))

        # 等待預算小於輪詢間隔時，只能睡剩餘秒數，不能把「最多等 1 秒」放大成 300 秒。
        budget_out = root / "budget.json"; calls = []
        argv = ["probe", "--repo", str(source), "--scenarios", str(q), "--wait-on-limit", "1",
                "--max-per-window", "0", "--out", str(budget_out)]
        def limit_then_pass(sc, *_args, **_kwargs):
            calls.append(sc["id"])
            return ({**limited} if len(calls) == 1 else
                    {**_probe_res("a", True, "ok"), "first_tool": None, "secs": 0,
                     "limit_hit": False, "source_evidence": None})
        with patch.object(mod.sys, "argv", argv), patch.object(mod, "run_one", side_effect=limit_then_pass), \
             patch.object(mod.time, "sleep") as sleeping, patch.object(mod, "global_skills_health", return_value=[]), \
             contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            rc = mod.main()
        check("等待總量不超過 --wait-on-limit", rc == 0 and len(calls) == 2
              and sleeping.call_args_list == [__import__("unittest").mock.call(1)],
              (rc, len(calls), sleeping.call_args_list))


def t_probe_boundary_fifth_round_output_contracts():
    """候選輸出經真 main 寫入時只能替換連結本身，不得改到連結指向的檔。"""
    import tempfile, json, io, contextlib, stat
    from unittest.mock import patch
    mod = _load_probe_module("sp_fifth_output")
    with tempfile.TemporaryDirectory(prefix="probe-r5-output-") as td:
        root = Path(td); source = root / "src"; _probe_boundary_repo(source)
        q = root / "q.jsonl"
        q.write_text(json.dumps({"id": "a", "prompt": "q", "expect": ["Bash"]}) + "\n")
        victim = root / "victim.txt"; victim.write_text("keep")
        out = root / "out.json"; out.symlink_to(victim)
        row = {**_probe_res("a", True, "ok"), "first_tool": None, "secs": 0,
               "limit_hit": False, "source_evidence": None}
        argv = ["probe", "--repo", str(source), "--scenarios", str(q), "--out", str(out)]
        with patch.object(mod.sys, "argv", argv), patch.object(mod, "run_one", return_value=row), \
             patch.object(mod, "global_skills_health", return_value=[]), \
             contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            rc = mod.main()
        check("輸出連結不改寫受害檔", rc == 0 and victim.read_text() == "keep", victim.read_text())
        check("輸出位置改成工具自己的普通 JSON 檔", stat.S_ISREG(out.lstat().st_mode)
              and json.loads(out.read_text())["passed"] == 1, out.lstat())


class _Hung(Exception):
    """_guard_hang 用的「卡住了」;刻意不是 OSError(TimeoutError 是 OSError 的子類,會被受測程式或測試裡接 OSError 的地方吞成「正常報錯」)。"""


class _guard_hang:
    """暫時借 SIGALRM 抓卡住的呼叫;結束時把測試執行器原本的逾時鬧鐘還回去(借完就關掉,後面那段卡住就沒人管)。
    用法:with _guard_hang(5) as hung: ...;卡住時 hung 變成非空、例外被吃掉。"""
    def __init__(self, secs):
        self.secs, self.hung = secs, []
    def __enter__(self):
        import signal, time
        self._t0, self._prev = time.monotonic(), signal.alarm(0)
        def _hang(*_a): raise _Hung("卡住")
        self._old = signal.signal(signal.SIGALRM, _hang)
        signal.alarm(self.secs)
        return self.hung
    def __exit__(self, et, ev, tb):
        import signal, time
        signal.alarm(0)
        signal.signal(signal.SIGALRM, self._old)
        if self._prev:
            signal.alarm(max(1, self._prev - int(time.monotonic() - self._t0)))
        if et is _Hung:
            self.hung.append(True)
            return True
        return False


def t_probe_boundary_fifth_round_output_edges():
    """輸出寫入的相鄰路徑:新檔權限照 umask、不沿用舊檔的寬權限、唯讀檔照舊拒絕、長檔名、裝置照寫;
    輸出或歷史位置有問題要在呼叫模型前擋下,不能整批跑完才炸(第五輪 r5 審查)。"""
    import tempfile, json, io, contextlib, stat, os
    from unittest.mock import patch
    mod = _load_probe_module("sp_fifth_edges")
    with tempfile.TemporaryDirectory(prefix="probe-r5-edges-") as td:
        root = Path(td); work = root / "w"; work.mkdir()
        old_umask = os.umask(0o022)
        try:
            with tempfile.NamedTemporaryFile(dir=root, delete=False) as scene:
                pass
            check("現場成立:同目錄暫存檔預設 0600,跟 umask 結果不同",
                  stat.S_IMODE(os.stat(scene.name).st_mode) == 0o600)
            new = work / "new.json"; mod._atomic_write_text(new, "{}")
            check("新建輸出檔權限照 umask", stat.S_IMODE(new.stat().st_mode) == 0o644, oct(new.stat().st_mode))
            mine = work / "mine.json"; mine.write_text("old"); os.chmod(mine, 0o640)
            mod._atomic_write_text(mine, "{}")
            check("自己擁有的既有檔照舊保留刻意設的權限", stat.S_IMODE(mine.stat().st_mode) == 0o640,
                  oct(mine.stat().st_mode))
            # 別人預先放的寬權限檔:測試機沒有第二個帳號,改讓探針的「目前使用者」回不同的 uid,走的是同一條真實判斷
            wide = work / "wide.json"; wide.write_text("old"); os.chmod(wide, 0o666)
            with patch.object(mod, "_euid", return_value=wide.stat().st_uid + 1):
                mod._atomic_write_text(wide, "{}")
            check("別人擁有的寬權限檔不把群組與他人可寫帶到新檔", stat.S_IMODE(wide.stat().st_mode) == 0o644,
                  oct(wide.stat().st_mode))
            # 硬連結能騙過擁有者判斷:別人在輸出位置放一個連到我某個寬權限檔的硬連結
            mine_wide = root / "mine-wide.json"; mine_wide.write_text("V"); os.chmod(mine_wide, 0o666)
            linked = work / "linked.json"; os.link(mine_wide, linked)
            check("現場成立:輸出位置是自己擁有、有兩個名字的檔", linked.stat().st_nlink == 2
                  and linked.stat().st_uid == os.geteuid())
            mod._atomic_write_text(linked, "{}")
            check("有多個名字的檔不沿用權限,原本那個名字內容不變",
                  stat.S_IMODE(linked.stat().st_mode) == 0o644 and mine_wide.read_text() == "V",
                  oct(linked.stat().st_mode))
            ro = work / "ro.json"; ro.write_text("keep"); os.chmod(ro, 0o444)
            try:
                mod._atomic_write_text(ro, "{}"); refused = False
            except PermissionError:
                refused = True
            if os.geteuid() == 0:
                # root 的 write_text 本來就寫得進唯讀檔,照修前行為
                check("root 下唯讀檔照修前一樣寫得進去", not refused and ro.read_text() == "{}")
            else:
                check("既有唯讀檔照舊拒絕寫入且內容不變", refused and ro.read_text() == "keep")
            # 沒人讀的 FIFO:不能卡住,照修前一樣換成普通檔
            import signal
            fifo = work / "fifo.json"; os.mkfifo(fifo)
            runner_left = signal.getitimer(signal.ITIMER_REAL)[0]
            with _guard_hang(5) as hung:
                mod._atomic_write_text(fifo, "{}")
            check("借鬧鐘抓卡住之後,測試執行器原本的逾時還在",
                  runner_left == 0 or signal.getitimer(signal.ITIMER_REAL)[0] > 0, runner_left)
            check("沒人讀的 FIFO 不會卡住,換成普通檔", not hung and stat.S_ISREG(fifo.lstat().st_mode)
                  and fifo.read_text() == "{}", hung)
            # 要沿用 0600 的檔:暫存檔從建立那一刻起就不能比 0600 寬(大檔先寫進 0644 暫存檔,別人趁空檔開檔就收不回)
            secret = work / "secret.json"; secret.write_text("old"); os.chmod(secret, 0o600)
            real_open, tmp_modes = os.open, []
            def spy_open(p, flags, *a, **k):
                fd = real_open(p, flags, *a, **k)
                if ".probe-out-" in str(p):
                    tmp_modes.append(stat.S_IMODE(os.fstat(fd).st_mode))
                return fd
            with patch.object(mod.os, "open", side_effect=spy_open):
                mod._atomic_write_text(secret, "x" * 1_000_000)
            check("現場成立:真的建了暫存檔", len(tmp_modes) == 1, tmp_modes)
            check("沿用 0600 時暫存檔一建立就不比 0600 寬", tmp_modes and tmp_modes[0] & 0o077 == 0
                  and stat.S_IMODE(secret.stat().st_mode) == 0o600, [oct(m) for m in tmp_modes])
            long = work / ("a" * 250 + ".json")
            mod._atomic_write_text(long, "{}")
            check("檔名剛好 255 bytes 仍寫得出", long.read_text() == "{}")
            mod._atomic_write_text(Path(os.devnull), "{}")
            check("裝置目標照舊直接寫入且仍是裝置", stat.S_ISCHR(os.lstat(os.devnull).st_mode))
            check("寫完不留暫存檔", sorted(p.name for p in work.iterdir())
                  == sorted(["new.json", "mine.json", "wide.json", "linked.json", "ro.json", "fifo.json",
                             "secret.json", long.name]),
                  sorted(p.name for p in work.iterdir()))
            # 專案的原子寫入原語不碰整個程序的 umask(設成 0 再設回來的那一瞬間,別的執行緒建檔會拿到錯的權限)。
            # 看行為不看字面:寫入期間誰呼叫 umask(包在別的輔助函式裡也一樣)都會炸。
            def no_umask(*_a): raise AssertionError("寫入期間呼叫了 umask")
            try:
                with patch.object(mod.os, "umask", side_effect=no_umask):
                    mod._atomic_write_text(work / "um-new.json", "{}")
                    mod._atomic_write_text(mine, "{}")
                touched = None
            except AssertionError as exc:
                touched = exc
            check("原子寫入不碰整個程序的 umask", touched is None, touched)
            (work / "um-new.json").unlink()
            # 字元裝置分支:開到的若已不是字元裝置(檢查後被換掉)就不寫——用 lstat 謊報一個普通檔是字元裝置來造現場
            decoy = work / "decoy.json"; decoy.write_text("keep")
            real_lstat = Path.lstat
            def fake_lstat(p, *a, **k):
                st = real_lstat(p, *a, **k)
                if str(p) == str(decoy):
                    return os.stat_result((stat.S_IFCHR | 0o666,) + tuple(st)[1:])
                return st
            with patch.object(Path, "lstat", fake_lstat):
                check("現場成立:檢查時把普通檔看成字元裝置", stat.S_ISCHR(decoy.lstat().st_mode))
                try:
                    mod._atomic_write_text(decoy, "NEW"); swapped = None
                except OSError as exc:
                    swapped = exc
            check("開到的不是字元裝置就不寫", swapped is not None and decoy.read_text() == "keep",
                  (swapped, decoy.read_text()))
            decoy.unlink()
            # 字元裝置用不阻塞的方式開,寫之前要改回阻塞:終端讀得慢時,大量輸出不能寫一半就丟 BlockingIOError
            import threading
            master, slave = os.openpty()
            got = bytearray()
            def drain():
                import time as _t
                while len(got) < 300_000:
                    _t.sleep(0.001)
                    try:
                        chunk = os.read(master, 4096)
                    except OSError:
                        break
                    if not chunk:
                        break
                    got.extend(chunk)
            reader = threading.Thread(target=drain, daemon=True); reader.start()
            try:
                mod._atomic_write_bytes(Path(os.ttyname(slave)), b"x" * 300_000); pty_err = None
            except OSError as exc:
                pty_err = exc
            reader.join(20)
            os.close(slave); os.close(master)
            check("終端讀得慢時大量輸出照樣寫完", pty_err is None and len(got) >= 300_000, (pty_err, len(got)))
            # 暫存檔名連續撞名的上限:固定隨機尾碼並預先放好同名檔,要報 FileExistsError、不改目標、不空轉
            capped = work / "capped.json"; capped.write_text("keep")
            jam = work / f".probe-out-{os.getpid()}-deadbeef.tmp"; jam.write_text("x")
            try:
                with patch.object(mod.secrets, "token_hex", return_value="deadbeef"):
                    mod._atomic_write_text(capped, "{}")
                cap_err = None
            except FileExistsError as exc:
                cap_err = exc
            check("暫存檔名一直撞名時報錯且目標不變", cap_err is not None and capped.read_text() == "keep", cap_err)
            jam.unlink(); capped.unlink()
            # 消融腳本用的就是這一份:新檔照 umask、長檔名寫得出(舊的本地拷貝是 0600、長檔名會爆)
            import importlib.util
            spec = importlib.util.spec_from_file_location("ablation_r6_write", Path(__file__).resolve().parents[1]
                                                          / "governance/eval/ablation_lumos_first.py")
            ablation = importlib.util.module_from_spec(spec); spec.loader.exec_module(ablation)
            abl_new = root / ("b" * 250 + ".json"); ablation._atomic_write_text(abl_new, "{}")
            check("消融腳本的原子寫入新檔照 umask、長檔名寫得出",
                  stat.S_IMODE(abl_new.stat().st_mode) == 0o644 and abl_new.read_text() == "{}")
        finally:
            os.umask(old_umask)
        source = root / "src"; _probe_boundary_repo(source)
        q = root / "q.jsonl"
        q.write_text(json.dumps({"id": "a", "prompt": "q", "expect": ["Bash"]}) + "\n")
        victim = root / "victim.txt"; victim.write_text("keep")
        hist = root / "hist.jsonl"; hist.symlink_to(victim)
        check("現場成立:歷史檔位置真的是符號連結", hist.is_symlink())
        row = {**_probe_res("a", True, "ok"), "first_tool": None, "secs": 0,
               "limit_hit": False, "source_evidence": None}
        def run(extra):
            argv = ["probe", "--repo", str(source), "--scenarios", str(q), *extra]
            with patch.object(mod.sys, "argv", argv), patch.object(mod, "run_one", return_value=row) as model, \
                 patch.object(mod, "global_skills_health", return_value=[]), \
                 contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                return mod.main(), model.call_count
        ro_dir = root / "ro-dir"; ro_dir.mkdir(); os.chmod(ro_dir, 0o555)
        hist_fifo = root / "hist-fifo"; os.mkfifo(hist_fifo)
        plain = root / "plain.txt"; plain.write_text("x")
        cases = [("輸出父目錄不存在", ["--out", str(root / "missing" / "o.json")]),
                 ("輸出位置是目錄", ["--out", str(work)]),
                 ("輸出檔名超過上限", ["--out", str(root / ("c" * 300 + ".json"))]),
                 ("輸出的父路徑是普通檔", ["--out", str(plain / "o.json")]),
                 ("歷史檔是符號連結", ["--out", str(root / "o.json"), "--history", str(hist)]),
                 ("歷史檔是 FIFO", ["--out", str(root / "o.json"), "--history", str(hist_fifo)])]
        if os.geteuid() != 0:
            cases.append(("歷史檔要建在唯讀目錄", ["--out", str(root / "o.json"), "--history", str(ro_dir / "h.jsonl")]))
        for label, extra in cases:
            rc, calls = run(extra)
            check(f"{label}:呼叫模型前就擋下", rc == 2 and calls == 0, (rc, calls))
        check("歷史連結指向的檔沒被追加", victim.read_text() == "keep", victim.read_text())
        good_hist = root / "good.jsonl"
        rc, calls = run(["--out", str(root / "o.json"), "--history", str(good_hist)])
        check("正常輸出與歷史位置照常跑完並追加", rc == 0 and calls == 1
              and len(good_hist.read_text().splitlines()) == 1, (rc, calls))
        os.chmod(ro_dir, 0o755)
        # 開跑前檢查過了,模型跑的期間才有人把歷史檔位置換成連結:追加那一步本身也不能跟過去
        victim2 = root / "victim2.txt"; victim2.write_text("keep")
        swap_hist = root / "swap.jsonl"
        def swap_then_ok(*_a, **_k):
            swap_hist.symlink_to(victim2)
            return row
        argv = ["probe", "--repo", str(source), "--scenarios", str(q), "--out", str(root / "o3.json"),
                "--history", str(swap_hist)]
        with patch.object(mod.sys, "argv", argv), patch.object(mod, "run_one", side_effect=swap_then_ok), \
             patch.object(mod, "global_skills_health", return_value=[]), \
             contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            try:
                mod.main(); swap_err = None
            except OSError as exc:
                swap_err = exc
        check("現場成立:跑的期間歷史檔位置真的被換成連結", swap_hist.is_symlink())
        check("跑的期間被換成連結時追加不跟過去", swap_err is not None and victim2.read_text() == "keep",
              (swap_err, victim2.read_text()))
        # 開跑前:歷史檔是有兩個名字的普通檔(硬連結到別的檔)也擋下
        linked_hist = root / "linked-hist.jsonl"; os.link(victim, linked_hist)
        rc, calls = run(["--out", str(root / "o.json"), "--history", str(linked_hist)])
        check("歷史檔有兩個名字:呼叫模型前就擋下", rc == 2 and calls == 0 and victim.read_text() == "keep", (rc, calls))
        # 跑的期間把歷史檔換成 FIFO(有人讀/沒人讀)或硬連結:追加開檔後要確認是一般檔案、只有一個名字,否則報錯
        def swap_case(make):
            target = root / f"swap-{len(list(root.glob('swap-*')))}.jsonl"
            def side(*_a, **_k):
                make(target)
                return row
            argv = ["probe", "--repo", str(source), "--scenarios", str(q), "--out", str(root / "o4.json"),
                    "--history", str(target)]
            err = None
            with _guard_hang(10) as hung, patch.object(mod.sys, "argv", argv), \
                 patch.object(mod, "run_one", side_effect=side), \
                 patch.object(mod, "global_skills_health", return_value=[]), \
                 contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                try:
                    mod.main()
                except OSError as exc:
                    err = exc
            return target, err, hung
        readers = []
        def fifo_with_reader(t):
            os.mkfifo(t); readers.append(os.open(t, os.O_RDONLY | os.O_NONBLOCK))
        t, err, hung = swap_case(fifo_with_reader)
        try:
            leaked = os.read(readers[0], 4096) if readers else b"?"
        except BlockingIOError:
            leaked = b""
        for r in readers:
            os.close(r)
        check("現場成立:跑的期間換成有人讀的 FIFO", stat.S_ISFIFO(t.lstat().st_mode))
        check("換成有人讀的 FIFO:報錯且讀的人拿不到紀錄", err is not None and not hung and leaked == b"", (err, hung, leaked))
        t, err, hung = swap_case(lambda t: os.mkfifo(t))
        check("換成沒人讀的 FIFO:報錯不卡住", err is not None and not hung, (err, hung))
        victim3 = root / "victim3.txt"; victim3.write_text("keep")
        t, err, hung = swap_case(lambda t: os.link(victim3, t))
        check("現場成立:跑的期間換成硬連結", t.stat().st_nlink == 2)
        check("換成硬連結:報錯且另一個名字的內容不變", err is not None and victim3.read_text() == "keep",
              (err, victim3.read_text()))


def t_probe_boundary_char_device_session():
    """字元裝置當輸出(終端、/dev/tty):在沒有控制終端的新 session 裡,開跑前就要知道開不起來,
    寫入時也不能把終端收成控制終端(lumos 的終端確認早就為同一件事加了 O_NOCTTY)。"""
    import os, subprocess, sys, textwrap
    if not hasattr(os, "openpty") or not hasattr(os, "setsid"):
        raise _SrcOnly("非 POSIX(沒有 pty 與 session),這段沒驗到")
    probe = str(Path(GRAPHCTL).resolve().parent / "scenario_probe.py")
    code = textwrap.dedent('''
        import os, sys, importlib.util
        from pathlib import Path
        spec = importlib.util.spec_from_file_location("sp_ctty", sys.argv[1])
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        def ctty():
            try:
                os.close(os.open("/dev/tty", os.O_RDWR | os.O_NOCTTY)); return True
            except OSError:
                return False
        print(f"SCENE leader={os.getsid(0) == os.getpid()} ctty={ctty()}", flush=True)
        print(f"PRE_TTY {m._output_target_problem('/dev/tty') is not None}", flush=True)
        print(f"PRE_TTY_HIST {m._output_target_problem('/dev/tty', replace=False) is not None}", flush=True)
        master, slave = os.openpty()
        m._atomic_write_bytes(Path(os.ttyname(slave)), b"{}")
        print(f"AFTER_WRITE ctty={ctty()} got={os.read(master, 16)!r}", flush=True)
        os.close(slave); os.close(master)
        print("ALIVE", flush=True)
    ''')
    try:
        p = subprocess.run([sys.executable, "-c", code, probe], capture_output=True, text=True,
                           stdin=subprocess.DEVNULL, start_new_session=True, timeout=30)
        out, rc = p.stdout, p.returncode
    except subprocess.TimeoutExpired as exc:
        out, rc = (exc.stdout or b"").decode() if isinstance(exc.stdout, bytes) else (exc.stdout or ""), "timeout"
    check("現場成立:子程序是 session leader 且沒有控制終端", "SCENE leader=True ctty=False" in out, (rc, out))
    check("沒有控制終端時 --out /dev/tty 開跑前就擋下", "PRE_TTY True" in out, out)
    check("沒有控制終端時 --history /dev/tty 開跑前就擋下", "PRE_TTY_HIST True" in out, out)
    check("寫進終端不會把它收成控制終端", "AFTER_WRITE ctty=False" in out and "ALIVE" in out and rc == 0, (rc, out))


def t_probe_boundary_wait_over_poll_interval():
    """--wait-on-limit 大於 300 時仍分段等:每次最多 300 秒,最後一段只等剩餘秒數(第五輪 r5 審查)。"""
    import tempfile, json, io, contextlib
    from unittest.mock import patch, call
    mod = _load_probe_module("sp_fifth_wait")
    with tempfile.TemporaryDirectory(prefix="probe-r5-wait-") as td:
        root = Path(td); source = root / "src"; _probe_boundary_repo(source)
        q = root / "q.jsonl"
        q.write_text(json.dumps({"id": "a", "prompt": "q", "expect": ["Bash"]}) + "\n")
        limited = {**_probe_res("a", False, "儀器例外: limit"), "first_tool": None,
                   "secs": 0, "limit_hit": True, "source_evidence": None}
        ok = {**_probe_res("a", True, "ok"), "first_tool": None, "secs": 0,
              "limit_hit": False, "source_evidence": None}
        calls = []
        def limit_twice(*_a, **_k):
            calls.append(1)
            return dict(limited) if len(calls) <= 2 else dict(ok)
        argv = ["probe", "--repo", str(source), "--scenarios", str(q), "--wait-on-limit", "301",
                "--max-per-window", "0", "--out", str(root / "o.json")]
        with patch.object(mod.sys, "argv", argv), patch.object(mod, "run_one", side_effect=limit_twice), \
             patch.object(mod.time, "sleep") as sleeping, patch.object(mod, "global_skills_health", return_value=[]), \
             contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            rc = mod.main()
        check("現場成立:真的撞了兩次上限才過", len(calls) == 3, len(calls))
        check("先等滿一段 300 秒,再只等剩下的 1 秒", rc == 0
              and sleeping.call_args_list == [call(300), call(1)], (rc, sleeping.call_args_list))


def t_probe_boundary_fourth_round_result_contracts():
    """從真合併入口驗每題權重與錯型拒收，不在測試內重抄計分算法。"""
    import tempfile, json, importlib.util
    spec = importlib.util.spec_from_file_location("ablation_r4_contracts", Path(__file__).resolve().parents[1]
                                                  / "governance/eval/ablation_lumos_first.py")
    ablation = importlib.util.module_from_spec(spec); spec.loader.exec_module(ablation)
    with tempfile.TemporaryDirectory(prefix="probe-r4-result-") as td:
        outdir = Path(td)
        a = {"id": "a", "passed": True, "calls": [["Bash", "lumos search payments"]], "n_calls": 1}
        b = {"id": "b", "passed": False, "calls": [], "n_calls": 0}
        path = outdir / "with-q-a.json"
        path.write_text(json.dumps({"arm": "with", "results": [a] * 100 + [b]}))
        check("現場確有一百筆同題成功與另一題失敗", len(ablation.load_results(outdir)["with"]) == 101)
        result = ablation.merge(outdir, ["a", "b"], 1)["arms"]["with"]
        check("同題超額列不能灌高通過率或工具使用分母", result["n"] == 2
              and result["m1_passed"] == 1 and result["m1_rate"] == 0.5
              and result["m2_n"] == 2 and result["m2_ever"] == 1, result)
        path.write_text(json.dumps({"arm": "with", "results": [a, b]}))
        normal = ablation.merge(outdir, ["a", "b"], 1)["arms"]["with"]
        check("正常一題一場仍保留二分之一與首次工具步數", normal["m1_rate"] == 0.5
              and normal["m3_first_idx_median"] == 0 and normal["missing"] == 0, normal)
        for calls in ([42], [["Bash"]], [["Bash", 42]], [[42, "lumos"]]):
            path.write_text(json.dumps({"arm": "with", "results": [{**a, "calls": calls}]}))
            check("錯型工具呼叫整批拒收而非算沒有使用工具 " + repr(calls),
                  bool(ablation.collect_skills_health(outdir))
                  and not ablation.load_results(outdir)["with"], ablation.collect_skills_health(outdir))


def t_probe_boundary_fourth_round_recovery_recipe():
    """照事故紀錄給的路徑歸檔，真健康入口須恢復且下一次能升格正式結果。"""
    import tempfile, json, importlib.util
    from unittest.mock import patch
    spec = importlib.util.spec_from_file_location("ablation_r4_recovery", Path(__file__).resolve().parents[1]
                                                  / "governance/eval/ablation_lumos_first.py")
    ablation = importlib.util.module_from_spec(spec); spec.loader.exec_module(ablation)
    with tempfile.TemporaryDirectory(prefix="probe-r4-recovery-") as td:
        outdir = Path(td)
        def fake_probe(cmd, **_kwargs):
            Path(cmd[cmd.index("--out") + 1]).write_text(json.dumps({"arm": "with",
                "results": [{"id": "a", "passed": True}], "fatal": False,
                "inconclusive": False, "skills_health_bad": []}))
            return type("Result", (), {"returncode": 2 if runner.call_count == 1 else 0})()
        with patch.object(ablation.subprocess, "run", side_effect=fake_probe) as runner:
            ablation.run_job("with", "a", 1, ["dummy"], 1, 1, outdir, 1)
            artifacts = list(outdir.glob("with-q-*"))
            marker = json.loads(next(outdir.glob("with-q-*.json")).read_text())
            expected = {str(p) for p in artifacts if p.suffix in (".json", ".candidate", ".pending")}
            check("現場失敗確有正式事故候選與未完成三檔", runner.call_count == 1
                  and len(expected) == 3 and bool(ablation.collect_skills_health(outdir)), artifacts)
            recovery = marker.get("recovery_paths", [])
            check("恢復清單列齊三檔", set(recovery) == expected, marker)
            for name in recovery:
                p = Path(name); p.rename(p.with_suffix(p.suffix + ".archived"))
            check("照紀錄完整歸檔後健康掃描恢復", not ablation.collect_skills_health(outdir),
                  ablation.collect_skills_health(outdir))
            if not ablation.collect_skills_health(outdir):
                ablation.run_job("with", "a", 1, ["dummy"], 1, 1, outdir, 1)
                check("恢复后新結果經父程序核對升格且可抵缺場", runner.call_count == 2
                      and not ablation.collect_skills_health(outdir)
                      and ablation.needed(ablation.load_results(outdir), "with", "a", 1) == 0)


def t_probe_boundary_fourth_round_report_and_provenance():
    """真純合併入口保留壞meta原始byte，報表的題號／檔名／來源不產生HTML。"""
    import tempfile, json, importlib.util, io, contextlib
    from unittest.mock import patch
    spec = importlib.util.spec_from_file_location("ablation_r4_report", Path(__file__).resolve().parents[1]
                                                  / "governance/eval/ablation_lumos_first.py")
    ablation = importlib.util.module_from_spec(spec); spec.loader.exec_module(ablation)
    with tempfile.TemporaryDirectory(prefix="probe-r4-report-") as td:
        root = Path(td); q = root / "q.jsonl"; q.write_text('{"id":"a"}\n')
        outdir = root / "out"; outdir.mkdir(); meta = outdir / "meta.json"
        for raw in (b'{"date":', b'[]', b'{}'):
            meta.write_bytes(raw)
            argv = ["ablation", "--max-per-window", "0", "--questions", str(q), "--merge-only", "--out-dir", str(outdir)]
            with patch.object(ablation.sys, "argv", argv), contextlib.redirect_stdout(io.StringIO()), \
                 patch.object(ablation.subprocess, "run", side_effect=AssertionError("merge-only must not launch model")):
                rc = ablation.main()
            check("純合併保留不可判meta原始證據 " + repr(raw), rc == 0 and meta.read_bytes() == raw,
                  (rc, meta.read_bytes()))
            report = (outdir / "summary.md").read_text()
            check("meta不可判仍在報表明寫來源未知", "來源日期未知" in report and "來源版本未知" in report, report[:200])
        attack = '<img src=x onerror=alert(1)>'
        row = {"id": attack, "passed": True}
        (outdir / "with-q-results.json").write_text(json.dumps({"arm": "with", "results": [row, {**row, "passed": False}]}))
        summary = ablation.merge(outdir, [attack], 2)
        summary["skills_health_poisoned"] = [(attack, ["failed"])]
        md = ablation.render_md(summary, {"date": attack, "claude_version": attack})
        check("現場題號真的進入不一致清單", summary["arms"]["with"]["inconsistent_questions"] == [attack])
        check("題號健康檔名與來源文字都轉成HTML文字", attack not in md and "&lt;img" in md, md)
        markdown = "![run](https://example.invalid/x) [label](https://example.invalid/y)"
        controls = "prefix\x1b]0;LUMOS\x07suffix"
        md = ablation.render_md(summary, {"date": markdown, "claude_version": controls})
        check("外部文字在 Markdown 報表只作字面文字", "![" not in md and "](" not in md, md[:240])
        check("終端控制字元不原樣進 stdout 報表", "\x1b" not in md and "\x07" not in md
              and "u001b" in md and "u0007" in md, repr(md[:240]))
        # 第五輪:GFM 會把裸網址、www、email 自動變連結,~~ 變刪除線;只擋 [] () 不夠。
        autolinks = "https://evil.example/x www.evil.example a@b.example ~~s~~"
        md = ablation.render_md(summary, {"date": autolinks, "claude_version": "v"})
        check("現場成立:裸網址真的進了報表那一行", "evil" in md, md[:240])
        check("裸網址、www、email 與刪除線不留可自動連結的原形",
              all(t not in md for t in ("https://", "www.", "a@b", "~~")), md[:240])
        # 真的控制字元與「字面寫成 \x1b 的文字」呈現不同(\x 形式)。字面寫成 \u001b 的文字會跟真控制字元一樣,
        # 那是沿用主程式 _kill_esc 寫法刻意接受的取捨(見 Systems/ablation-lumos-first 的 WHY),這裡不斷言它。
        esc_md = ablation.render_md(summary, {"date": "\x1b", "claude_version": "v"})
        lit_md = ablation.render_md(summary, {"date": "\\x1b", "claude_version": "v"})
        check("真控制字元與字面反斜線文字呈現不同", esc_md != lit_md, (esc_md[:120], lit_md[:120]))
        # 跟 lumos 主程式的 _kill_esc 同一套:只有控制、格式、行段分隔、代理這幾類寫成 \\uXXXX,其餘(含全形空白)照原樣。
        # 先直接比類別集合(主程式日後增減類別,這裡立刻紅),再拿每一類各一個字元比寫法。
        lm = _load_lumos_inproc()
        check("報表的控制字元類別跟 lumos 主程式同一組", ablation._SPECIAL_CATS == lm._PATH_SPECIAL_CATS,
              (sorted(ablation._SPECIAL_CATS), sorted(lm._PATH_SPECIAL_CATS)))
        sample = "\x01\u202e\ufeff\u2028\u2029\ud800\U000e0001\u3000\u00a0x"
        md = ablation.render_md(summary, {"date": sample, "claude_version": "v"})
        expect = lm._kill_esc(sample).replace("\\", "\\\\")
        check("報表的控制字元寫法跟 lumos 主程式的 _kill_esc 一致(Cc/Cf/Zl/Zp/Cs 各一)", expect in md, (expect, md[:200]))
        # 字面反斜線只照 Markdown 規則轉一次:渲染後跟原值一樣是一個,不能變兩個
        md = ablation.render_md(summary, {"date": "C:\\dir", "claude_version": "v"})
        check("字面反斜線渲染後仍是一個", "C\\:\\\\dir" in md and "\\\\\\\\dir" not in md, md[:200])


def t_delguard_logs_ok_too():
    """第二輪審視六修 d3:delguard 跑完也記一筆 kind=ok——之前只記 degraded,治理帳 63/63 全是超時,看起來像從沒守到(實測一般 commit 0.4 秒就跑完)。"""
    import subprocess as _sp, os, tempfile as _tf, json as _j
    root = Path(_tf.mkdtemp(prefix="gctl-dgok-")); vault = root / "docs" / "x-knowledge"; (vault / "Systems").mkdir(parents=True)
    (vault / "Systems" / "a.md").write_text("---\nname: a\n---\n# a\n呼叫 old_helper 做事。\n", encoding="utf-8")
    (root / "src").mkdir(); (root / "src" / "m.py").write_text("def old_helper():\n    return 1\n", encoding="utf-8")
    g = lambda *a: _sp.run(["git", "-C", str(root), *a], capture_output=True, text=True)
    g("init", "-q"); g("add", "-A"); g("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "i")
    (root / "src" / "m.py").write_text("def new_helper():\n    return 1\n", encoding="utf-8"); g("add", "-A")
    r = _sp.run([sys.executable, GRAPHCTL, "delguard", "--staged"], cwd=str(root), capture_output=True, text=True, timeout=120)
    log = (root / "docs" / ".governance-local.jsonl")   # delguard/ok 是例行觀察,寫本機帳;degraded 照舊進版控帳
    txt = log.read_text(encoding="utf-8") if log.exists() else ""
    oks = [l for l in txt.splitlines() if '"gate": "delguard"' in l and '"kind": "ok"' in l]
    check("delguard ok 帳: 跑完記一筆 kind=ok(帶 tokens/hits/secs)", r.returncode == 0 and len(oks) == 1 and "tokens=" in oks[0] and "hits=" in oks[0], (r.stdout[-160:], txt[-200:]))
    # 外家 r1 M2 / r2 M:「掃描被截斷回部分結果」這條路 → 帳記 degraded(reason=timeout-partial)、--json degraded=true。
    # 不能用超小 deadline 去逼(那會在 git diff 後的早期檢查點就走舊的 _degraded_json 路,測到的不是這條修法——假綠形態);
    # 改成行程內 monkeypatch:讓 vault_scan 睡過 deadline 再呼叫 deadline_check(),模擬真的被截斷。
    import io as _io2, contextlib as _cl2, time as _tm
    from unittest.mock import patch as _patch
    m = _load_lumos_module(); cwd0 = os.getcwd()
    def fake_scan(tokens, conf, gr, deadline_check=None):
        _tm.sleep(1.2)
        if deadline_check is not None and deadline_check():
            return []
        return []
    try:
        os.chdir(str(root)); buf = _io2.StringIO()
        with _patch.object(m, "_delguard_vault_scan", fake_scan), _patch.dict(os.environ, {"LUMOS_DELGUARD_DEADLINE": "1.0"}), _cl2.redirect_stdout(buf), _cl2.redirect_stderr(_io2.StringIO()):
            rc2 = m.cmd_delguard_check(as_json=True)
    finally:
        os.chdir(cwd0)
    try:
        j2 = _j.loads(buf.getvalue().strip().splitlines()[-1])
    except Exception:
        j2 = {}
    txt2 = (root / "docs" / ".governance-log.jsonl").read_text(encoding="utf-8")   # degraded 進版控帳
    partial = [l for l in txt2.splitlines() if '"gate": "delguard"' in l and "timeout-partial" in l]
    check("delguard 部分結果: 掃描被 deadline 截斷 → 帳記 degraded reason=timeout-partial 且 --json degraded=true+reason", rc2 == 0 and len(partial) == 1 and j2.get("degraded") is True and j2.get("reason") == "timeout-partial", (str(j2)[:160], txt2[-200:]))
    # 第三輪稽核:gov 呈現層要把同日多筆 delguard 帳折成 ×N(原條件要 detail 為空,永遠折不到)
    r3 = _sp.run([sys.executable, GRAPHCTL, "delguard", "--staged"], cwd=str(root), capture_output=True, text=True, timeout=120)
    g = _sp.run([sys.executable, GRAPHCTL, "gov", "--since", "1"], cwd=str(root), capture_output=True, text=True, timeout=120)
    n_ok_ledger = sum(1 for l in log.read_text(encoding="utf-8").splitlines() if '"gate": "delguard"' in l and '"kind": "ok"' in l)
    ok_rows = [l for l in g.stdout.splitlines() if "delguard/ok" in l]
    check("gov 折疊 delguard: 帳上兩筆同日 ok 在預設視圖只佔一行(折成一行,不洗版)", n_ok_ledger == 2 and len(ok_rows) == 1, (n_ok_ledger, g.stdout[-240:]))


def t_daily_governance_wrapper_is_function_wrapped():
    """第四輪稽核(2026-09-05):bash 邊讀邊執行,長跑的 wrapper 在跑時被改檔會讀到半行炸掉(當天實發生:自主迴圈 3 小時回來後 syntax error,
    後段全沒跑)。守衛三件(代碼審 r1 折入,Codex 外家席抓到首版只比三個字串、把主體搬回頂層也假綠):
    ①main() 之外只准前奏(shebang/註解/空行/set/DIR=/ts()/mkdir logs),任何呼叫子腳本或 python3 scripts/lumos 的行都必須在 main() 體內;
    ②最後一行必須是 main "$@"; exit 同一行(沒 exit → main 跑完 bash 回頭從舊 byte 位置續讀,檔長變了會讀垃圾甚至整支重跑,scratch 實驗實證);
    ③bash -n 過。"""
    import subprocess as _sp, re as _re
    p = Path(GRAPHCTL).resolve().parent.parent / "governance" / "daily-governance.sh"
    lines = p.read_text(encoding="utf-8").splitlines()
    starts = [i for i, l in enumerate(lines) if l.strip() == "main() {"]
    check("daily-governance: 恰有一個 main() {", len(starts) == 1, str(starts))
    if not starts:
        return
    ms = starts[0]
    me = next(i for i in range(ms + 1, len(lines)) if lines[i] == "}")  # 函式體結尾:頂格的 }
    body = "\n".join(lines[ms + 1:me])
    prelude_ok = _re.compile(r'^(#.*|\s*|set .*|DIR=.*|ts\(\) \{.*\}|mkdir -p "\$DIR/logs")$')
    bad_pre = [(i + 1, l) for i, l in enumerate(lines[:ms]) if not prelude_ok.match(l)]
    check("daily-governance: main() 之前只有前奏(shebang/註解/set/DIR/ts/mkdir),沒有可執行主體", not bad_pre, str(bad_pre[:3]))
    after = [(i + 1, l) for i, l in enumerate(lines[me + 1:], me + 1) if l.strip() and not l.lstrip().startswith("#") and l.strip() != 'main "$@"; exit']
    check("daily-governance: } 之後除註解只剩 main \"$@\"; exit 這一行", not after, str(after[:3]))
    check("daily-governance: 最後一行是 main \"$@\"; exit(exit 同一行,防回頭讀檔)", lines[-1].strip() == 'main "$@"; exit', lines[-1])
    calls = [l for l in lines if _re.search(r'"\$DIR/[a-z-]+\.sh"|python3 scripts/lumos', l) and not l.lstrip().startswith("#")]
    check("daily-governance: 所有子腳本/lumos 呼叫都在 main() 體內", calls and all(l in body for l in calls), f"{len(calls)} 個呼叫")
    # 通才席 r1 第二條:整步被刪也曾假綠。五步名冊釘死——要拿掉一步就得連這裡一起改(守衛的意思就是不能默默掉)。
    roster = ['"$DIR/ai-governance-research.sh"', '"$DIR/autonomous-loop.sh" --dry-run', '"$DIR/lint-watch-check.sh"', "python3 scripts/lumos doctor --ci", "python3 scripts/lumos testmap build"]
    missing = [r for r in roster if r not in body]
    check("daily-governance: 五步名冊(日報/自主迴圈/lint-watch/doctor --ci/testmap build)都在 main() 體內", not missing, str(missing))
    check("daily-governance: 收尾 echo 在體內", 'echo "[$(ts)] daily-governance wrapper 完成"' in body, "")
    r = _sp.run(["bash", "-n", str(p)], capture_output=True, text=True)
    check("daily-governance: bash -n 語法過", r.returncode == 0, r.stderr[:160])


def t_license_headers_travel_with_vendored_files():
    """授權標示必須跟著「會被複製進別人專案」的檔案走(2026-09-06 定 MIT)。

    為什麼要機械守:根目錄的 LICENSE ★刻意不在 _VENDORED_TOOLKIT 白名單裡★——deinit 會對白名單
    每一項刪檔,加進去等於在消費專案刪掉使用者自己的 LICENSE。所以合規完全靠檔頭,而檔頭是靠人手
    維持的東西,重構或 slim-gen 改寫時最容易被靜默弄丟。

    ★這支測試被打臉四次才長成現在這樣,每一次的壞例子都留在下面的斷言裡★:
      r1 外家席:白名單裡塞「含右括號的註解」→ 掃原始碼字串的版本假綠;
      r1 通才席:白名單改成「兩個 tuple 相加」→ 換成語法樹解析還是假綠;
      r1 架構對齊席:同檔 t_precommit_whitelist_drift_guard 早有更好寫法——載入模組讀執行期真值;
      合約獨立審計:①在 scripts/hooks/ 頂層(不是 claude/ 底下)新增一支沒標示的檔,會被真的複製
      出去,而手寫的清單掃不到 → 改成跟 _vendor_toolchain 同一套邏輯算;②MIT「全文」原本只比對兩
      句片語,把中段整個換掉照樣綠 → 改成跟根目錄 LICENSE 的 MIT 正文逐行比對。
    (合約 1 的「deinit 不得刪掉使用者的 LICENSE」另有端到端測試 t_deinit_never_deletes_user_license,
     因為只驗白名單內容是必要非充分——繞過白名單直接刪檔這支測試看不到,審計實測過。)"""
    import re as _re
    _spdx = _re.compile(r"^#\s*SPDX-License-Identifier:\s*MIT\s*$", _re.M)
    _who = _re.compile(r"^#\s*SPDX-FileCopyrightText:", _re.M)
    root = Path(GRAPHCTL).resolve().parent.parent
    main = (root / "scripts" / "lumos").read_text(encoding="utf-8")
    head = lambda text, n=45: "\n".join(text.splitlines()[:n])
    m = _load_lumos()

    # [KEY 2 之一] 主程式檔頭:SPDX 註解行 + MIT 正文逐行比對(不是片語比對)
    check("授權/KEY2: 主程式檔頭有 SPDX 標示(必須是註解行)",
          bool(_spdx.search(head(main))) and bool(_who.search(head(main))), head(main, 6))
    lic_path = root / "LICENSE"
    check("授權: 根目錄有 LICENSE 且是 MIT", lic_path.is_file() and "MIT License" in lic_path.read_text(encoding="utf-8"), str(lic_path))
    lic = lic_path.read_text(encoding="utf-8") if lic_path.is_file() else ""
    body = [ln.strip() for ln in lic.split("Permission is hereby granted", 1)[-1].split("---")[0].splitlines() if ln.strip()]
    hdr_txt = "\n".join(ln.lstrip("#").strip() for ln in main.splitlines()[:60])
    missing_lines = [ln for ln in body if ln not in hdr_txt]
    check("授權/KEY2: 主程式檔頭的 MIT 正文與根目錄 LICENSE 逐行相符(不是只比兩句片語)",
          bool(body) and not missing_lines, f"缺 {len(missing_lines)} 行: {missing_lines[:2]}")

    # [KEY 2 之二] 會被複製出去的檔案集合★跟生產邏輯同一套算法★,不是手寫清單
    # 安裝端 2026-09-10 起只複製這份精確清單(第三輪外家否決席:原本整個目錄 rglob,連沒進版控的檔也裝)
    targets = list(getattr(m, "_VENDORED_ALL", []))
    # 紀律模板刻意不加標頭:它會被合併進消費端自己的 CLAUDE.md/AGENTS.md,標頭會落進使用者的檔案
    exempt = {"scripts/templates/graph-discipline.md"}
    targets = sorted(set(targets) - exempt)
    check("授權/KEY2: 會被複製出去的檔案集合算得出來且非空", len(targets) >= 12, f"{len(targets)} 支")
    # 註解符號照檔案類型認:SQL 只能用 `--`(2026-10-24 代碼審 code-android-ui-kind r1 五席:.sql 範本被判成缺標示);
    # C#(.cs 與 .cs.txt 範本)只能用 `//`;其餘照舊只認 `#`——不整體放寬,.sql、.cs 寫成 `#` 也不收(那在它們裡不是註解)
    _spdx_sql = _re.compile(r"^--\s*SPDX-License-Identifier:\s*MIT\s*$", _re.M)
    _spdx_cs = _re.compile(r"^//\s*SPDX-License-Identifier:\s*MIT\s*$", _re.M)

    def spdx_for(f):
        return _spdx_sql if f.lower().endswith(".sql") else _spdx_cs if f.lower().endswith((".cs", ".cs.txt")) else _spdx
    missing = [f for f in targets if (root / f).is_file()
               and not spdx_for(f).search(head((root / f).read_text(encoding="utf-8", errors="replace")))]
    check("授權/KEY2: 每支會被複製進消費專案的檔都帶 SPDX 標示", not missing, str(missing))
    # 前置:照類型認註解符號的判斷本身(拿假檔名驗,不依賴清單裡現在有沒有 .sql——撤掉 SQL 範本時這條不該跟著紅;2026-10-24 代碼審 r2 通才席)
    check("授權/KEY2 前置:.cs.txt 認 // 不認 #,一般的 .txt 照舊認 #",
          bool(spdx_for("x.cs.txt").search("// SPDX-License-Identifier: MIT")) and not spdx_for("x.cs.txt").search("# SPDX-License-Identifier: MIT")
          and bool(spdx_for("x.txt").search("# SPDX-License-Identifier: MIT")) and not spdx_for("x.txt").search("// SPDX-License-Identifier: MIT"), "")
    check("授權/KEY2 前置:.sql 認 -- 不認 #,其餘認 # 不認 --",
          bool(spdx_for("x.sql").search("-- SPDX-License-Identifier: MIT")) and not spdx_for("x.sql").search("# SPDX-License-Identifier: MIT")
          and bool(spdx_for("x.sh").search("# SPDX-License-Identifier: MIT")) and not spdx_for("x.sh").search("-- SPDX-License-Identifier: MIT")
          # 副檔名不分大小寫(2026-10-24 代碼審 r3 邊界席)
          and bool(spdx_for("x.SQL").search("-- SPDX-License-Identifier: MIT")), "")

    # [KEY 1] 授權檔不得進白名單(讀執行期真值,不掃原始碼字串)
    wl = list(getattr(m, "_VENDORED_TOOLKIT", []))
    check("授權/KEY1: _VENDORED_TOOLKIT 讀得到且非空", bool(wl) and all(isinstance(x, str) for x in wl), str(wl)[:160])
    bad = [x for x in wl if Path(x).name in ("LICENSE", "COPYING", "NOTICE")]
    check("授權/KEY1: ★授權檔不得進 _VENDORED_TOOLKIT★(白名單內容面)", not bad, str(bad) or str(wl)[:120])


def t_deinit_never_deletes_user_license():
    """★端到端★:在消費專案跑 deinit,使用者自己的 LICENSE / COPYING / NOTICE 必須原封不動。

    出身(2026-09-06 合約獨立審計):只驗「白名單裡沒有 LICENSE」是必要非充分——審計員完全不碰
    白名單,直接在 _deinit_remove_vendored 開頭加一行刪 LICENSE,原本那支測試 6/6 全綠、什麼都
    沒發現。所以這裡不看白名單長怎樣,直接跑真的移除流程,再確認檔案還在。"""
    from pathlib import Path as _P
    m = _load_lumos()
    src = _mk_f9_src("gctl-lic-src-")
    root = _P(tempfile.mkdtemp(prefix="gctl-lic-deinit-"))
    sc = root / "scripts"
    (sc / "hooks" / "claude").mkdir(parents=True)
    (sc / "templates").mkdir(parents=True)
    (sc / "hooks" / "pre-commit").write_text("#!/bin/sh\n")
    (sc / "hooks" / "claude" / "impact-hook.py").write_text("#x\n")
    (sc / "templates" / "graph-discipline.md").write_text("tpl\n")
    for rel in m._VENDORED_TOOLKIT:
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text("x\n")
    user_files = {"LICENSE": "MIT License\n\nCopyright (c) 2026 消費專案自己的人\n",
                  "COPYING": "GPL-3.0\n", "NOTICE": "our notice\n"}
    for name, txt in user_files.items():
        (root / name).write_text(txt, encoding="utf-8")

    m._deinit_remove_vendored(root, src)

    for name, txt in user_files.items():
        p = root / name
        check(f"deinit: 使用者自己的 {name} 必須留著且內容未變", p.is_file() and p.read_text(encoding="utf-8") == txt,
              f"exists={p.exists()}")
    check("deinit: 確實有在做事(vendored 主程式已移除),不是空跑", not (sc / "lumos").exists(), "")


def t_delguard_excludes_prose_dirs():
    """delguard 不掃 governance/ 與 docs/,★但那兩夾絕對不能進 pre-commit 的硬閘豁免★
    (2026-09-06 全 repo 審視第二批;代碼審 r1 通才席判 blocker 後重寫)。

    出身:治理帳上 30% 的 delguard 執行是「逾時降級」——守衛在半盲狀態下擋人。原以為跟 token
    數有關,量出來是跟★命中行數★成正比(6 詞/835 命中=9.7 秒、10 詞/1615 命中=14 秒,而預算
    就是 15 秒)。真因是掃進了審查卷證與治理帳:四個常用詞全 repo 命中 75587 行、7.17 秒,
    排除後 7336 行、0.47 秒。

    ★blocker 的教訓:兩份清單語意不同,不可以互抄★——delguard 那份是「哪裡不算活著的程式」,
    pre-commit 的 should_exclude 是「哪些檔改了不必配圖譜」。第一版為了滿足既有的漂移守衛,
    把 governance/ 一起抄進 pre-commit,結果 governance/ 底下 28 支真程式全部從「改 code 沒動
    圖譜就擋」的硬閘掉出去(審查席在乾淨 clone 實測重現)。所以拆成兩個常數,並在這裡釘死
    「散文清單不得出現在硬閘那一行」。

    這支測試★驗行為不只驗常數★:餵一份假 diff 給真正的解析函式,確認治理目錄的改動不會被
    收成 token(r1 通才席實測:只比對常數的版本,把 excl 寫死成 False 也照樣全綠)。"""
    m = _load_lumos()
    ex = list(getattr(m, "_DELGUARD_EXCLUDE_DIRS", []))
    prose = list(getattr(m, "_DELGUARD_PROSE_DIRS", []))
    allx = list(getattr(m, "_DELGUARD_ALL_EXCLUDE_DIRS", []))
    for d in ("governance/", "docs/"):
        check(f"delguard: 散文清單含 {d}", d in prose, str(prose))
    check("delguard: 合併清單 = 建置產物 + 散文", set(allx) == set(ex) | set(prose), str(allx))
    # ★硬閘那一行不得含 governance★(docs/* 是它本來就有的,不是這次加的)
    hooks_dir = Path(GRAPHCTL).resolve().parent / "hooks"
    case_line = [l for l in (hooks_dir / "pre-commit").read_text(encoding="utf-8").splitlines()
                 if "node_modules" in l and "case" not in l][0]
    check("delguard: ★pre-commit 的硬閘豁免不得含 governance★(那底下有真程式,豁免=改 code 不配圖譜也放行)",
          "governance" not in case_line, case_line[:140])
    # 行為面:餵真的 diff 文字給解析器,治理目錄的加號行不得被收成 token
    # delguard 抽的是被★刪掉★的識別字(減號行)。餵一份兩個檔各刪一個符號的假 diff:
    # 治理目錄那個不該被抽出來,一般程式那個要照抽——這樣才驗得到排除真的在起作用。
    diff = ("diff --git a/governance/autonomous_loop/gap_select.py b/governance/autonomous_loop/gap_select.py\n"
            "--- a/governance/autonomous_loop/gap_select.py\n"
            "+++ b/governance/autonomous_loop/gap_select.py\n"
            "@@ -1,3 +1,2 @@\n"
            "-def zzzGovernanceOnlySymbol():\n"
            "diff --git a/scripts/thing.py b/scripts/thing.py\n"
            "--- a/scripts/thing.py\n"
            "+++ b/scripts/thing.py\n"
            "@@ -1,3 +1,2 @@\n"
            "-def zzzRealCodeSymbol():\n")
    toks = m._delguard_parse_diff(diff, "docs/lumos-toolchain-knowledge")["tokens"]
    check("delguard/行為: 治理目錄刪掉的符號沒被抽成 token(排除真的在起作用)",
          "zzzGovernanceOnlySymbol" not in toks, str(toks)[:200])
    check("delguard/行為: 一般程式刪掉的符號照樣抽(不是整個關掉)",
          "zzzRealCodeSymbol" in toks, str(toks)[:200])

def t_delguard_confidence_fits_deadline_on_big_files():
    """「刪掉的符號別處還有沒有人用」那一步在大檔上要在時限內跑完,而且判的結果不變
    ([[Issues/提交時查刪掉的東西會超時放行]])。

    出身:2026-12-18 量本 repo 一次真實合併的改動,十個被刪符號光這一步就 50 秒(時限 15 秒),
    整道檢查超時放行;治理帳上 11、12 月記到的 323 筆全是超時。慢的是「一次帶很多個固定字串去搜」
    這種搜法在大檔上的耗時(兩支十幾萬行以上的檔佔掉全部時間),跟提交裡有沒有大的卷證檔無關。

    做法:假專案放一支 12 萬行、每行都有常見字的檔,問 30 個符號(一半還活著、一半沒人用)。
    翻紅釘:改回一次帶多個固定字串搜 → ①紅(本機 git 2.39 量到超過時限);把路徑也算進內容、不排除散文與建置資料夾、
    不看詞界 → ②③④紅;不管時限 → ⑤紅;每次問都重給完整時限(不扣掉前面用掉的)→ ⑪紅;git 失敗當成沒命中 → ⑥紅;改看工作目錄 → ⑨紅;整批都沒人用時判成 low → ⑩紅。
    「先整批問一次」拿掉結果不變、只會變慢,由 t_delguard 裡「40 個都不存在的符號 1 秒內」那條守。"""
    print("t_delguard_confidence_fits_deadline_on_big_files")
    import shutil as _sh
    import subprocess as _sp
    import tempfile as _tf
    m = _load_lumos_inproc()
    root = Path(_tf.mkdtemp(prefix="gctl-dgbig-"))
    try:
        def git(*a):
            return _sp.run(["git", "-C", str(root), *a], capture_output=True, text=True, check=True)
        git("init", "-q")
        alive = ["module", "tree", "search", "known", "lens", "Tests", "Android", "check", "node", "path",
                 "name", "value", "result", "lines", "text"]
        dead = ["zzDeadSym%d" % i for i in range(15)]
        (root / "src").mkdir()
        (root / "src" / "big.py").write_text("".join(
            "    v%d = module.tree(search, known, lens) + Tests.Android(check, node, path, name, value, result, lines, text)  # %d\n" % (i, i)
            for i in range(120000)), encoding="utf-8")
        # 只有路徑撞名、內容沒有 → 不算還活著
        (root / "src" / "zzDeadSym0.py").write_text("x = 1\n", encoding="utf-8")
        # 只在散文、帳本、建置資料夾與圖譜裡出現 → 不算還活著
        for rel in ("governance/a.py", "docs/b.py", "kg/Systems/n.md", "node_modules/p/c.js", "build/d.py"):
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text("zzDeadSym1 zzDeadSym2\n", encoding="utf-8")
        # 只當成更長識別字的一部分出現 → 不算還活著
        (root / "src" / "sub.py").write_text("zzDeadSym3Extra = 1\nmy_zzDeadSym4 = 2\n", encoding="utf-8")
        git("add", "-A")
        # 已追蹤的檔在加進索引之後才改出來的內容不算(看的是這次要提交的快照)
        (root / "src" / "sub.py").write_text("zzDeadSym3Extra = 1\nmy_zzDeadSym4 = 2\nzzDeadSym5 = 3\n", encoding="utf-8")
        toks = [t for pair in zip(alive, dead) for t in pair]
        t0 = _cpu_now()
        conf = m._delguard_confidence(toks, str(root), "kg", timeout=120.0)     # 時限放寬到不會先到,快慢由 CPU 時間判
        secs = _cpu_now() - t0
        check("①12 萬行的檔、30 個符號,在 15 秒內判完", secs < 15.0, "花了 %.1f 秒" % secs)
        check("②還活著的 15 個都判 low", [t for t in alive if conf.get(t) != "low"] == [], str(conf))
        check("③沒人用的 15 個都判 high(含只有路徑撞名、只在散文與建置資料夾與圖譜出現的)",
              [t for t in dead if conf.get(t) != "high"] == [], str({t: conf.get(t) for t in dead}))
        check("④只是更長識別字的一部分不算還活著", conf.get("zzDeadSym3") == "high" and conf.get("zzDeadSym4") == "high", str(conf))
        try:
            m._delguard_confidence(toks, str(root), "kg", timeout=0.0001)
            check("⑤時限用完要丟逾時(呼叫端才會記成超時降級)", False, "沒丟例外")
        except _sp.TimeoutExpired:
            check("⑤時限用完要丟逾時(呼叫端才會記成超時降級)", True, "")
        nogit = Path(_tf.mkdtemp(prefix="gctl-dgbig-nogit-"))
        try:
            try:
                got = m._delguard_confidence(["zzDeadSym1"], str(nogit), "kg", timeout=15.0)
                check("⑥git 搜尋失敗要丟錯,不能當成沒命中", False, str(got))
            except RuntimeError:
                check("⑥git 搜尋失敗要丟錯,不能當成沒命中", True, "")
        finally:
            _sh.rmtree(nogit, ignore_errors=True)
        check("⑦沒有符號回空表", m._delguard_confidence([], str(root), "kg") == {}, "")
        check("⑧只問一個符號也判得對(活的 low、沒人用的 high)",
              m._delguard_confidence(["module"], str(root), "kg") == {"module": "low"}
              and m._delguard_confidence(["zzDeadSym9"], str(root), "kg") == {"zzDeadSym9": "high"}, "")
        check("⑨只在工作目錄、還沒加進索引的內容不算還活著", conf.get("zzDeadSym5") == "high", str(conf.get("zzDeadSym5")))
        check("⑩一次問兩個都沒人用的,兩個都判 high",
              m._delguard_confidence(["zzDeadSym8", "zzDeadSym9"], str(root), "kg") == {"zzDeadSym8": "high", "zzDeadSym9": "high"}, "")
        # ⑪整批問與逐個問共用同一個時限。用假時鐘(每問一次 git 就前進 0.3 秒)讓結果不看機器快慢:時限 0.5 秒,
        # 第一次問拿到 0.5、第二次只剩 0.2、第三次之前時限已經用完,要丟逾時——不是每次都重給完整的 0.5 秒
        real_run, real_mono, given = m.subprocess.run, m.time.monotonic, []

        def counted_run(cmd, *a, **kw):
            given.append(kw.pop("timeout", None))
            return real_run(cmd, *a, **kw)
        m.subprocess.run = counted_run
        m.time.monotonic = lambda: 1000.0 + 0.3 * len(given)
        try:
            try:
                got = m._delguard_confidence(["module", "tree", "search", "known"], str(root), "kg", timeout=0.5)
                raised = False
            except _sp.TimeoutExpired:
                got, raised = None, True
        finally:
            m.subprocess.run, m.time.monotonic = real_run, real_mono
        check("⑪多次問共用同一個時限:前面的問把時限用完,後面的不能再拿到完整時限",
              raised and len(given) == 2 and abs((given[0] or 0) - 0.5) < 1e-6 and abs((given[1] or 0) - 0.2) < 1e-6,
              "丟逾時=%s 各次拿到的時限=%s 結果=%s" % (raised, given, got))
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_doctor_scans_do_not_grow_with_note_count():
    """體檢(doctor)裡兩段會掃整個專案的工作,次數不隨筆記數量增加:
    ①「計劃條款寫的測試名找不找得到」整段共用一份測試索引(原本每篇計劃各建一份,每份都把專案的測試檔重掃一遍);
    ②「帶重算標記的數字」整段只走一次專案資料夾(原本每個標記各走一遍);
    ⑤條款綁的測試名找不到時,要分辨「寫錯」還是「設定認不到」得看測試檔裡有沒有那個函式定義——整份測試原文只掃一次記成名字集合
    (原本每個找不到的名字各拿一條正則把整份原文掃一遍);
    ⑥逃逸紀錄沒寫計劃風險時要回審查帳查那條迴圈的門——審查帳只讀一次(原本每筆逃逸各讀一遍、整本逐行解析)。
    做法:同一個假專案分別放 2 組與 8 組(計劃、標記、逃逸紀錄),數掃測試檔、走專案根目錄、掃函式定義、讀審查帳的次數,兩次要一樣;
    輸出照樣點出懸空的計劃、對不上的數字、逃逸按風險分的筆數。
    翻紅釘:條款那段改回每篇各建索引 → ①紅;數字那段改回每個標記各走一遍 → ②紅;共用索引時把懸空判成找得到、或少算檔案 → ③④紅;
    函式定義改回逐名掃 → ⑤紅;名字集合每個名字各重掃一次 → ⑤紅;名字集合把有定義的判成沒有 → ⑦⑨紅;門改回逐筆讀帳 → ⑥紅;門查錯迴圈、讓沒帶門的留痕蓋掉前面的、或迴圈名不先統一字形就比 → ⑧紅;檔案清單不跳過套件與建置資料夾 → ④紅;
    沒有名字集合的取原文函式不退回逐名比 → ⑩紅;迴圈不在帳裡不回風險不明 → ⑪⑫紅;給了表還回頭讀帳 → ⑬紅;不認舊欄位或不篩留痕種類 → ⑭⑧紅;
    帳不存在時去開檔、帳有壞位元組時照嚴格解碼 → ⑮紅與整支丟例外;名字集合不分平台 → ⑯紅。"""
    print("t_doctor_scans_do_not_grow_with_note_count")
    import contextlib, io, os
    import re as _re
    m = _load_lumos_inproc()

    def build(n):
        marks = "\n".join(f"第 {i} 個:{3 if i else 5} 處 <!--lumos:count={3 if i else 5} re=NEEDLE in=**/*.cs-->" for i in range(n))
        root, v = _n_repo(marks, {"src/a.cs": "NEEDLE NEEDLE\n", "src/b.cs": "NEEDLE\n",
                                  # 不掃的資料夾(套件、建置產物)裡也有同樣的字:共用的檔案清單照樣要跳過它們,實測才會還是 3
                                  "node_modules/pkg/x.cs": "NEEDLE NEEDLE NEEDLE\n", "build/out/y.cs": "NEEDLE\n",
                                  # 假專案沒有 .git,條款那段把 docs/ 當專案根,測試檔要放在它底下才掃得到
                                  "docs/tests/ATests.cs": "public class ATests {\n    [Fact]\n    public void Alpha_Works() { }\n}\n",
                                  # 這個設定認不到的寫法(Python 的 def):綁它的條款要判成「設定認不到」而不是「寫錯」
                                  "docs/tests/helper.py": "def helper_defined():\n    pass\n"})
        for i in range(n):
            # 偶數篇綁不存在的名字(寫錯),奇數篇綁得到;另有一篇綁「檔裡有定義但設定認不到」的名字
            name = "Alpha_Works" if i % 2 else "Missing_One"
            (v / "Projects" / f"計劃{i}_計劃.md").write_text(
                "---\ntype: project\nstatus: doing\ncreated: 2026-12-09\n---\n\n# 計劃\n\n## 驗收條款\n\n"
                f"- [S1] 做一件事 [test:{name}]\n", encoding="utf-8")
        (v / "Projects" / "認不到_計劃.md").write_text(
            "---\ntype: project\nstatus: doing\ncreated: 2026-12-09\n---\n\n# 計劃\n\n## 驗收條款\n\n"
            "- [S1] 做一件事 [test:helper_defined]\n", encoding="utf-8")
        # 審查帳:甲迴圈最後一次判風險低、乙迴圈風險高;逃逸紀錄都沒寫計劃風險,要回審查帳查
        # 迴圈名帶濁音假名:同一個名字有「合成一個字」與「拆成兩個字」兩種寫法,審查帳與逃逸紀錄各用一種(甲、乙方向相反),
        # 查門要當成同一條迴圈
        import unicodedata as _ud
        la_c, la_d = _ud.normalize("NFC", "審查-ガ"), _ud.normalize("NFD", "審查-ガ")
        lb_c, lb_d = _ud.normalize("NFC", "審查-ゲ"), _ud.normalize("NFD", "審查-ゲ")
        assert la_c != la_d and lb_c != lb_d   # ★前置★:兩種寫法真的不一樣
        (root / "docs" / ".canary-log.jsonl").write_bytes((
            '{"kind":"spec-gate","loop":"%s","plan_risk":"high","ts":"2026-12-01T00:00:00+08:00"}\n'
            '{"kind":"spec-gate","loop":"%s","plan_risk":"low","ts":"2026-12-02T00:00:00+08:00"}\n'
            # 之後再一筆沒帶門的留痕:不能蓋掉前面判的風險低
            '{"kind":"spec-gate","loop":"%s","ts":"2026-12-03T00:00:00+08:00"}\n'
            # 不是規格閘留痕的列就算寫了風險也不算門
            '{"kind":"review","loop":"%s","plan_risk":"high","ts":"2026-12-04T00:00:00+08:00"}\n'
            '{"kind":"spec-gate","loop":"%s","plan_risk":"high","ts":"2026-12-02T00:00:00+08:00"}\n' % (la_d, la_d, la_d, la_d, lb_c)).encode("utf-8")
            # 帳裡有不是 UTF-8 的位元組(整行壞掉的、字串裡夾一個壞位元組的):照樣讀得完,不丟例外
            + b'\xff\xfe not json\n{"kind":"spec-gate","loop":"bad\xff","plan_risk":"high"}\n')
        (root / "docs" / ".escape-log.jsonl").write_text("".join(
            '{"token":"ESC-%04d","loop":"%s","stage":"CI","severity":"minor","desc":"x","sha":"%040d"}\n'
            % (i, la_c if i % 2 == 0 else lb_d, i) for i in range(n))
            # 另一筆逃逸的迴圈在審查帳裡找不到:要分到風險不明,不能併進風險低或風險高
            + '{"token":"ESC-9999","loop":"帳上沒有的迴圈","stage":"CI","severity":"minor","desc":"x","sha":"%040d"}\n' % 9999
            # 逃逸紀錄自己寫了風險的照它自己的(不回審查帳查):甲迴圈在帳上是風險低,這兩筆自己寫風險高,各換一個階段名好認
            + '{"token":"ESC-9998","loop":"%s","stage":"自帶","severity":"minor","desc":"x","sha":"%040d","plan_risk":"high"}\n' % (la_c, 9998)
            + '{"token":"ESC-9997","loop":"%s","stage":"自帶舊","severity":"minor","desc":"x","sha":"%040d","door":"one-way"}\n' % (la_c, 9997), encoding="utf-8")
        return root, v

    def measure(n):
        root, v = build(n)
        rr = os.path.realpath(root)
        cnt = {"discover": 0, "walk": 0, "defscan": 0, "ledger": 0}
        o_disc, o_walk, o_search, o_read, o_findall = m.discover_test_methods, os.walk, _re.search, m.Path.read_text, _re.findall
        o_open = m.Path.open
        ledger = os.path.realpath(str(root / "docs" / ".canary-log.jsonl"))

        def search(pat, *a, **k):
            # 只數掃真的測試原文的(不建索引的呼叫端給的是空字串,那不是重活)
            if isinstance(pat, str) and pat.startswith("^[ \\t]*def\\s+") and a and a[0]:
                cnt["defscan"] += 1
            return o_search(pat, *a, **k)

        def findall(pat, *a, **k):
            # 記成名字集合的那一掃也算:改成每個名字各掃一次集合,次數一樣會隨篇數長
            if isinstance(pat, str) and pat.startswith("^[ \\t]*def\\s+") and a and a[0]:
                cnt["defscan"] += 1
            return o_findall(pat, *a, **k)

        def read_text(self, *a, **k):
            if os.path.realpath(str(self)) == ledger:
                cnt["ledger"] += 1
            return o_read(self, *a, **k)

        def p_open(self, *a, **k):
            # 審查帳的共用讀法是開檔逐行讀,不經 read_text;兩種讀法都算一次讀帳
            if os.path.realpath(str(self)) == ledger:
                cnt["ledger"] += 1
            return o_open(self, *a, **k)

        def disc(*a, **k):
            cnt["discover"] += 1
            return o_disc(*a, **k)

        def walk(top, *a, **k):
            if os.path.realpath(str(top)) == rr:
                cnt["walk"] += 1
            return o_walk(top, *a, **k)
        m.discover_test_methods, os.walk, _re.search, m.Path.read_text, _re.findall = disc, walk, search, read_text, findall
        m.Path.open = p_open
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
                m.run_doctor(m.Env(v), False, False, verbose=True)
        finally:
            m.discover_test_methods, os.walk, _re.search, m.Path.read_text, _re.findall = o_disc, o_walk, o_search, o_read, o_findall
            m.Path.open = o_open
        return cnt, buf.getvalue()
    c2, out2 = measure(2)
    c8, out8 = measure(8)
    assert c2["discover"] >= 1 and c2["walk"] >= 1, c2   # ★前置★:兩段都真的有跑到(不然次數相等沒有意義)
    check("①條款綁定那段:掃測試檔的次數不隨計劃篇數增加", c8["discover"] == c2["discover"], f"2 篇 {c2['discover']} 次 / 8 篇 {c8['discover']} 次")
    check("②數字重算那段:走專案根目錄的次數不隨標記個數增加", c8["walk"] == c2["walk"], f"2 個 {c2['walk']} 次 / 8 個 {c8['walk']} 次")
    for n, out in ((2, out2), (8, out8)):
        check(f"③{n} 篇:綁到不存在的測試那篇照樣被點出,綁得到的不點", "計劃0_計劃.md (1 條:S1)" in out and "計劃1_計劃.md (" not in out, out[-600:])
        check(f"④{n} 個標記:對不上的那個照樣報宣稱與實測,對得上的不報", out.count("宣稱 5 / 實測 **3**") == 1 and "宣稱 3 /" not in out, out[-600:])
        row = next((ln for ln in out.splitlines() if "認不到_計劃.md" in ln), "")
        check(f"⑦{n} 篇:檔裡有定義但設定認不到的名字,不跟寫錯的混在一起", row != "" and "計劃0_計劃.md" not in row, out[-900:])
        lines = [ln.strip() for ln in out.splitlines()]   # 整行比:筆數多一筆少一筆都要看得出來
        check(f"⑧{n} 筆逃逸:沒寫風險的照審查帳最後一次的門分到風險低與風險高",
              f"逃逸(風險低計劃)按階段:CI {n // 2}" in lines and f"逃逸(風險高計劃)按階段:CI {n // 2}、自帶 1、自帶舊 1" in lines, out[-900:])
        check(f"⑪{n} 筆逃逸之外那一筆:迴圈不在審查帳裡的分到風險不明", "逃逸(風險不明)按階段:CI 1" in lines, out[-900:])
    assert c2["defscan"] >= 1, c2   # ★前置★:真的有掃過函式定義(不然零等於零,守不住)
    check("⑤函式定義那一掃:次數不隨綁錯名字的計劃篇數增加", c8["defscan"] == c2["defscan"], f"2 篇 {c2['defscan']} 次 / 8 篇 {c8['defscan']} 次")
    # 名字集合的邊界:縮排的定義算、名字只對到前半或後半不算、帶點號的名字照舊逐名比;平台索引給的那支(查集合)
    # 跟隨手給的函式(逐名用正則比)兩條路答案要一樣
    hay = "def top():\n    def inner (x):\n        pass\ndefx nope():\nclass K:\n    def K.m():\ndef bare\n"
    root, _v = _n_repo("x", {"docs/tests/h.py": hay})
    idx_hay = m._platform_test_index(root / "docs")[4]
    plat = m.load_platforms(root / "docs")["default_platform"]
    full = idx_hay(plat)
    names = ("top", "inner", "to", "op", "nope", "K.m", "K.x", "bare")
    assert hay in full and hasattr(idx_hay, "def_names"), (len(full), dir(idx_hay))   # ★前置★:索引真的讀到這支檔、真的帶名字集合
    got = [m._hay_has_def(idx_hay, plat, n_, full) for n_ in names]
    check("⑨函式定義的認法(查集合那條路):縮排的算、只對到一半的不算、帶點號的照舊逐名比、後面沒接括號的不算", got == [True, True, False, False, False, True, False, False], got)
    got2 = [m._hay_has_def(lambda _p: full, plat, n_, full) for n_ in names]
    check("⑩隨手給的取原文函式(沒有名字集合)照舊逐名比,答案一樣", got2 == got, got2)
    assert c2["ledger"] >= 1, c2   # ★前置★:真的有回審查帳查
    check("⑥查門那段:讀審查帳的次數不隨逃逸筆數增加", c8["ledger"] == c2["ledger"], f"2 筆 {c2['ledger']} 次 / 8 筆 {c8['ledger']} 次")
    # 查門的邊界(直接叫):迴圈不在帳裡、給了讀好的表就用那張表、舊欄位 door 照認、帳不存在
    import unicodedata as _ud2
    root, v = build(2)
    env = m.Env(v)
    la = _ud2.normalize("NFC", "審查-ガ")
    led = root / "docs" / ".canary-log.jsonl"
    check("⑫查門(直接叫):帳上有的照最後一次帶門的留痕、帳上沒有的是風險不明;沒給表與給了現讀的表答案一樣",
          [m._door_for_loop(env, x) for x in (la, "帳上沒有的迴圈")] == ["low", "unknown"]
          and [m._door_for_loop(env, x, m._door_map(env)) for x in (la, "帳上沒有的迴圈")] == ["low", "unknown"],
          (m._door_map(env),))
    check("⑬查門:給了讀好的表就照那張表答(不再回頭讀帳),表裡沒有的是風險不明",
          m._door_for_loop(env, la, {la: "high"}) == "high" and m._door_for_loop(env, la, {}) == "unknown")
    led.write_text('{"kind":"spec-gate","loop":"舊甲","door":"two-way"}\n{"kind":"spec-gate","loop":"舊乙","door":"one-way"}\n'
                   '{"kind":"spec-gate","loop":"新丙","plan_risk":"low"}\n', encoding="utf-8")
    check("⑭查門:只寫舊欄位 door 的留痕照認,只寫新欄位的也認", m._door_map(env) == {"舊甲": "low", "舊乙": "high", "新丙": "low"}, m._door_map(env))
    led.unlink()
    check("⑮審查帳不存在:門的表是空的、每條迴圈都是風險不明,不丟例外", m._door_map(env) == {} and m._door_for_loop(env, la) == "unknown")
    # 多平台:名字集合各平台各記各的(甲平台的測試檔裡有的名字,不能在乙平台也算有)
    root, _v = _n_repo("x", {"docs/pa/t_a.py": "def only_a():\n    pass\ndef both():\n    pass\n",
                             "docs/pb/t_b.py": "def only_b():\n    pass\ndef both():\n    pass\n",
                             "docs/.lumos/config.json": '{"default_platform":"a","platforms":{"a":{"profile":"python","root":"pa"},'
                                                        '"b":{"profile":"python","root":"pb"}}}'})
    hf = m._platform_test_index(root / "docs")[4]
    assert "only_a" in hf("a") and "only_b" in hf("b") and "only_b" not in hf("a") and hasattr(hf, "def_names"), (hf("a"), hf("b"))   # ★前置★:兩個平台各讀到各的檔
    # 先問乙再問甲、再回頭問乙:第一個被問的平台的集合不能被拿去答別的平台
    got = [(p_, n_, m._hay_has_def(hf, p_, n_, hf(p_))) for p_, n_ in (("b", "only_a"), ("b", "only_b"), ("a", "only_a"), ("a", "only_b"), ("b", "both"), ("a", "both"), ("b", "only_b"))]
    check("⑯多平台:名字集合各平台各記各的", [g[2] for g in got] == [False, True, True, False, True, True, True], got)
