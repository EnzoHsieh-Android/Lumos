# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_e2e_cloud_env:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
"""端到端驗收:本機推送時殘留雲端變數也照判,雲端流程的結果不變(條款與預期值在圖譜 Projects/端到端驗收推送時照判_計劃)。

跑真的 git push 加真的推送前掛鉤:拋棄式 repo 的 core.hooksPath 指到這份 scripts/hooks,遠端是本機的空倉庫。"""
import concurrent.futures as _ql_cf
import json as _ql_json
import os as _ql_os
import re as _ql_re
import subprocess as _ql_sp

_QL_KG = "docs/kg-knowledge"


def _ql_env(box, extra=None):
    """像使用者自己的終端:沒有測試總檔預設的環境變數,也沒有雲端變數。"""
    e = _e2e_isolated_env({k: v for k, v in _ql_os.environ.items() if not k.startswith(("LUMOS_", "GIT_", "GITHUB_", "RUNNER_")) and k != "CI"})
    for d in ("home", "plain-tmp"):
        (box / d).mkdir(exist_ok=True)
    e.update(LUMOS_PUSH_QUEUE_HELD="1", LUMOS_SKIP_CLAUDE_PLUGIN="1", HOME=str(box / "home"), TMPDIR=str(box / "plain-tmp"))
    e.update(extra or {})
    return e


def _ql_git(root, *args, ok=True, env=None):
    r = _ql_sp.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *args],
                   capture_output=True, text=True, errors="replace", env=_ql_env(root.parent, env), stdin=_ql_sp.DEVNULL, timeout=600)
    if ok and r.returncode:
        raise RuntimeError(f"git {args}:{r.stderr[-400:]}")
    return r


def _ql_write(root, files):
    for rel, body in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")


def _ql_node(name, about=(), typ="system", extra="", body=""):
    ab = "about_code:\n" + "".join(f"  - {a}\n" for a in about) if about else "about_code: []\n"
    return (f"---\ntype: {typ}\nstatus: doing\ncreated: 2026-12-28\nupdated: 2026-12-28\naliases: []\ntags:\n  - type/{typ}\n  - status/doing\n{ab}{extra}"
            f"responsibility: 負責這一塊的程式規則,不管畫面長怎樣\nsummary: |-\n  SEE:[[index]]\n---\n# {name}\n{body}\n")


def _ql_repo(root, code):
    """有圖譜、有本機遠端的小專案,主線已推上去,停在 feat 分支。"""
    root.mkdir(parents=True)
    _ql_git(root, "init", "-q", "-b", "main")
    _ql_write(root, {f"{_QL_KG}/{s}/.keep": "" for s in ("Systems", "Projects", "Verification", "Issues")})
    _ql_write(root, {f"{_QL_KG}/MOC/index.md": "---\ntype: moc\n---\n# 索引\n[[App]]\n", f"{_QL_KG}/Systems/App.md": _ql_node("App", [next(iter(code))]),
                     ".gitignore": "docs/.governance-local.jsonl\n/scripts/lumos\nscripts/__pycache__/\nbuild/\n.lumos/artifacts/\n", **code})
    (root / "scripts").mkdir(exist_ok=True)
    _ql_os.symlink(Path(GRAPHCTL).resolve(), root / "scripts" / "lumos")
    _ql_save(root, "base")
    bare = root.with_name(root.name + ".git")
    _ql_git(root, "init", "-q", "--bare", "-b", "main", str(bare))
    _ql_git(root, "remote", "add", "origin", str(bare))
    _ql_git(root, "push", "-q", "-u", "origin", "main")
    _ql_git(root, "config", "core.hooksPath", str(Path(GRAPHCTL).resolve().parent / "hooks"))
    _ql_git(root, "checkout", "-qb", "feat")


def _ql_save(root, msg):
    """造現場的提交,不經提交前檢查(這裡驗的是推送前)。"""
    _ql_git(root, "add", "-A")
    _ql_git(root, "-c", f"core.hooksPath={_ql_os.devnull}", "commit", "-qm", msg)


def _ql_e2e_repo(root, proven=False):
    """宣告了端到端驗收、改了 App 程式;proven=True 另放一份這一版整套通過的紀錄。"""
    feats = {"login": {"paths": ["app/src/main/A.kt"], "cases": {"ok": {"flows": [".maestro/login.yaml"]}}}}
    cfg = {"e2e": {"app_dirs": ["app"], "package": "com.lab", "build": "true", "apk": "build/app.apk", "flows": [".maestro/login.yaml"], "features": feats}}
    _ql_repo(root, {"app/src/main/A.kt": "val a = 1\n", ".maestro/login.yaml": "appId: com.lab\n---\n- launchApp\n",
                    ".lumos/macrobench.json": _ql_json.dumps(cfg, ensure_ascii=False)})
    _ql_write(root, {"app/src/main/A.kt": "val a = 2\n"})
    _ql_save(root, "change")
    if proven:
        got = _ql_sp.run([sys.executable, GRAPHCTL, "android-e2e", "check", "--repo", str(root)], cwd=root, env=_ql_env(root.parent),
                         capture_output=True, text=True, stdin=_ql_sp.DEVNULL)
        fp = _ql_json.loads(got.stdout)["fp"]
        rec = {"schema": 1, "fingerprint": fp, "runs": _e2eg_runs(flows=(".maestro/login.yaml",)), "history": [], "waivers": [], "feature_runs": {}}
        _ql_write(root, {f".lumos/e2e-records/{fp}.json": _ql_json.dumps(rec, ensure_ascii=False)})
        _ql_save(root, "record")


def _ql_push(box, i, make, env):
    """真的推一次 → (回傳碼, 東西有沒有上去, 畫面, repo)。"""
    root = box / f"p{i}"
    make(root)
    r = _ql_git(root, "push", "origin", "feat", ok=False, env=env)
    return r.returncode, bool(_ql_git(root, "ls-remote", "origin", "refs/heads/feat").stdout.strip()), r.stdout + r.stderr, root


def _ql_pushes(cases):
    """cases:[(造現場, 環境變數)…],同時推 → 各自的結果(照順序)。"""
    _need_src("scripts/hooks/pre-push")
    box = Path(tempfile.mkdtemp(prefix="gctl-ql-"))
    with _ql_cf.ThreadPoolExecutor(3) as ex:
        return list(ex.map(lambda a: _ql_push(box, a[0], *a[1]), enumerate(cases)))


def t_e2e_cloud_env_real_push():
    """[推送時照判 S1] 真的推送時,本機殘留雲端變數:沒驗收過照擋;驗收過的照樣推得上去。
    翻紅釘:掛鉤哪天不帶認它的那個旗標 → 前兩條紅;判斷拿掉、一律當雲端 → 同樣紅。"""
    todo, done = _ql_e2e_repo, lambda r: _ql_e2e_repo(r, proven=True)
    a, b, c = _ql_pushes([(todo, {"CI": "true"}), (todo, {"GITHUB_ACTIONS": "true"}), (done, {"CI": "true"})])
    for name, got in (("CI=true", a), ("GITHUB_ACTIONS=true", b)):
        check(f"S1 沒驗收、{name} → 照擋、東西沒上去、帳上記的是擋下", got[0] != 0 and not got[1]
              and [e["kind"] for e in _e2eg_events(got[3])] == ["blocked"], f"rc={got[0]} landed={got[1]}\n{got[2][-1500:]}")
    check("S1 驗收過、CI=true → 推得上去", c[0] == 0 and c[1], f"rc={c[0]} landed={c[1]}\n{c[2][-2500:]}")


def _ql_check(root, env, *flags):
    base, head = (_e2e_tgit(root, "rev-parse", x).strip() for x in ("main", "HEAD"))
    return _e2e_run(root, "code-loop", "check", *flags, "--diff", f"{base}..{head}", "--at-sha", head, "--branch", "main", env=_e2eg_env(env))


def t_e2e_cloud_result_unchanged():
    """[推送時照判 S2] 雲端流程檔的兩種叫法(舊檔不帶嚴格旗標、新檔帶)在雲端裡照舊不判、記一筆 ci、講一句;
    同樣的叫法只把變數明寫成 false 或 0(不分大小寫)就不算雲端。判準來源:改動前逐列實跑的結果,與計劃〈預期值表〉。"""
    with tempfile.TemporaryDirectory() as td:
        root = _e2eg_proj(td, vault=True)
        _e2eg_commit(root, {"app/src/main/A.kt": "a2\n"})
        n = 0
        for flags in ((), ("--strict",)):
            for env in ({"CI": "true"}, {"CI": "1"}, {"CI": "yes"}, {"GITHUB_ACTIONS": "true"}, {"CI": "true", "GITHUB_ACTIONS": "true"}, {"CI": "false", "GITHUB_ACTIONS": "true"}):
                r = _ql_check(root, env, *flags)
                n += 1
                check(f"S2 雲端叫法 {flags} {env} → 照舊不判、多記一筆 ci、講一句", len(_e2eg_events(root, "ci")) == n and "提醒" in r.stdout and "推送時會照判" in r.stdout
                      and "這一版沒有查證紀錄" not in r.stdout + r.stderr, f"rc={r.returncode} {(r.stdout + r.stderr)[-500:]}")
            for env in ({}, {"CI": "false"}, {"CI": "False"}, {"CI": " FALSE "}, {"CI": "0"}, {"GITHUB_ACTIONS": "false"}):
                r = _ql_check(root, env, *flags)
                check(f"S2 {flags} {env} 不算雲端 → 照判、擋下", r.returncode == 1 and "這一版沒有查證紀錄" in r.stdout + r.stderr and len(_e2eg_events(root, "ci")) == n,
                      f"rc={r.returncode} {(r.stdout + r.stderr)[-500:]}")


def t_in_ci_values():
    """[推送時照判 S2] 判斷雲端的那一支:沒設、空字串、明寫 false 或 0 不算;其他值照舊算,免得改到真雲端。兩個變數各看各的。"""
    m = _load_lumos_inproc()
    for v, want in ((None, False), ("", False), ("false", False), ("FALSE", False), (" False ", False), ("0", False), ("true", True), ("1", True), ("no", True), ("off", True), ("x", True)):
        for name, other in (("CI", "GITHUB_ACTIONS"), ("GITHUB_ACTIONS", "CI")):
            env = {} if v is None else {name: v}
            got = _with_env(env, m._in_ci, drop=(other, *([name] if v is None else [])))
            check(f"S2 {name}={v!r} → {'算' if want else '不算'}雲端", got is want, str(got))
            got = _with_env({**env, other: "true"}, m._in_ci, drop=[name] if v is None else [])
            check(f"S2 {name}={v!r}、{other}=true → 算雲端", got is True, str(got))


def t_e2e_standalone_check_says_push_judges():
    """[推送時照判 S2] 單獨跑端到端檢查又帶雲端變數:照舊不判,但要講推送時會照判。"""
    with tempfile.TemporaryDirectory() as td:
        root = _e2eg_proj(td)
        _e2eg_commit(root, {"app/src/main/A.kt": "a2\n"})
        rc, d = _e2eg_check(root, env={"CI": "true"})
        check("S2 單獨跑、CI=true → 不判,原因講推送時會照判、怎麼先看", rc == 0 and d["status"] == "ci" and "推送時會照判" in d["reason"] and "清掉" in d["reason"], str(d))
        rc, d = _e2eg_check(root)
        check("S2 ★對照★ 單獨跑、沒有雲端變數 → 照判", rc == 1 and d["status"] == "blocked", str(d))


def t_keep_going_marks_hook():
    """[推送時照判 S5] 端到端那道靠 --keep-going 認推送前掛鉤:掛鉤的判定與它印的重跑指令都要帶,雲端流程檔(本倉庫的、給新專案的)都不准帶,旗標說明要寫兩個用途。
    翻紅釘:掛鉤拿掉旗標 → 第一條紅(真的推送那支也紅)。"""
    _need_src("scripts/hooks/pre-push", ".github/workflows/ci.yml")
    root = Path(GRAPHCTL).resolve().parent.parent
    hook = (root / "scripts/hooks/pre-push").read_text(encoding="utf-8").replace("\\\n", " ")
    calls = [ln for ln in hook.splitlines() if _ql_re.search(r"code-loop check --diff", ln) and not ln.lstrip().startswith("#")]
    check("S5 掛鉤帶範圍叫判定的那支與印出來的重跑指令都帶 --keep-going", len(calls) == 2 and all("--keep-going" in ln for ln in calls), "\n".join(calls))
    m = _load_lumos_inproc()
    wf = root / ".github/workflows"
    flows = "\n".join(ln for _p, ls in m._ci_workflow_texts(sorted([*wf.glob("*.yml"), *wf.glob("*.yaml")])) for ln in ls)
    # 整份都不准出現,不去猜它接在哪個指令後面:換行續寫、YAML 摺疊、放進變數、旗標縮寫(argparse 收開頭相同的)都會漏;前面緊接什麼字也不看,${X:---keep-going} 會漏(代碼審 r1、r2、r3)
    steps = {n: v for n, v in vars(m).items() if n.endswith("_CI_STEP") and isinstance(v, str)}
    check("S5 叫判定的流程檔與兩段範本都看到了", all("code-loop check --" in t for t in (flows, steps["_REVIEW_CI_STEP"], steps["_SECEV_CI_STEP"])), str(sorted(steps)))
    for name, text in (("本倉庫的雲端流程檔", flows), *sorted(steps.items())):
        got = _ql_re.findall(r"--k[a-z-]*", text)
        check(f"S5 {name}整份沒有 --keep-going(含縮寫)", not got, str(got))
    h = _ql_sp.run([sys.executable, GRAPHCTL, "code-loop", "check", "--help"], capture_output=True, text=True, stdin=_ql_sp.DEVNULL).stdout
    part = "".join(h[h.rindex("--keep-going"):].split())
    check("S5 旗標說明寫了兩個用途", "都跑完" in part and "端到端驗收" in part and "推送前掛鉤" in part and "雲端" in part, part[:400])
