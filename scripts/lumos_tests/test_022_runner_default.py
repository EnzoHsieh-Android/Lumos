# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_022_runner_default:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── Task 4: pre-push 升 blocking ─────────────────────────────────────────────

def t_codeloop_guard_prepush():
    """Task 4: pre-push hook tier=high 未過 code-loop → rc1 擋 push(blocking)。

    策略:直接執行 scripts/hooks/pre-push shell 腳本,透過 env 傳入測試 repo 路徑。
    pre-push 讀 GIT_DIR / git rev-parse,所以需要在真實 git repo 中執行。

    情境:
      A) tier=high ∧ 無留痕 → rc1 擋住 + stderr 含跑法/skip 法提示
      B) tier=high ∧ pass(HEAD 符) → rc0 放行
      C) tier=high ∧ skip(HEAD 符) → rc0 放行
      D) tier=standard → rc0 放行(不誤傷)
      E) fail-open: lumos 不存在 → rc0 放行

    注意:pre-push 也跑 anchor verify + doctor --ci,測試 repo 無 vault 所以跳過 doctor;
    anchor verify 在 lumos 不存在時也跳過。為了讓 anchor verify 通過,用真實 lumos。
    """
    import subprocess as _sp
    import os as _os

    pre_push_path = str(Path(__file__).resolve().parent / "hooks" / "pre-push")
    lumos_real = str(Path(__file__).resolve().parent / "lumos")

    def _setup_lumos_in_repo(repo_dir, lumos_path=None):
        """在 repo_dir/scripts/lumos 放真實(或假) lumos,使 pre-push 能找到它。"""
        scripts_dir = Path(repo_dir) / "scripts"
        scripts_dir.mkdir(exist_ok=True)
        target = scripts_dir / "lumos"
        if lumos_path is None:
            lumos_path = lumos_real
        if target.exists() or target.is_symlink():
            target.unlink()
        target.symlink_to(lumos_path)

    def _run_pre_push(repo_dir, stdin_data=None):
        """在 repo_dir 內執行 pre-push 腳本,回傳 CompletedProcess。
        prepush範圍修法:stdin 是 load-bearing——餵真 sha(remote=main base,local=HEAD)。"""
        env = dict(_os.environ)
        env["GIT_DIR"] = str(Path(repo_dir) / ".git")
        if stdin_data is None:
            g = lambda *a: _sp.run(["git", *a], cwd=repo_dir, capture_output=True, text=True).stdout.strip()
            head = g("rev-parse", "HEAD")
            base = g("merge-base", "HEAD", "main") or head
            br = g("rev-parse", "--abbrev-ref", "HEAD")
            # 一般 push 情境:remote_ref/remote_sha=main base, local=當前 branch HEAD
            stdin_data = f"refs/heads/{br} {head} refs/heads/{br} {base}\n"
        return _sp.run(
            ["bash", pre_push_path],
            cwd=repo_dir,
            input=stdin_data,
            capture_output=True,
            text=True,
            env=env,
        )

    # ── 情境 A: tier=high ∧ 無留痕 → rc1 擋住 ────────────────────────────────
    with tempfile.TemporaryDirectory() as d:
        _make_high_tier_repo(d)
        _setup_lumos_in_repo(d)
        r = _run_pre_push(d)
        check("codeloop_guard_prepush: tier=high∧無留痕 → rc1 擋住",
              r.returncode == 1,
              f"rc={r.returncode}\nstdout={r.stdout}\nstderr={r.stderr}")
        stderr = r.stderr
        check("codeloop_guard_prepush: stderr 含 lumos-code-loop 或 code-loop",
              "code-loop" in stderr or "lumos-code-loop" in stderr,
              f"stderr={stderr!r}")
        check("codeloop_guard_prepush: stderr 含 skip 提示",
              "skip" in stderr,
              f"stderr={stderr!r}")
        check("codeloop_guard_prepush: stderr 含 --no-verify 繞法",
              "--no-verify" in stderr,
              f"stderr={stderr!r}")

    # ── 情境 B: tier=high ∧ pass(HEAD 符) → rc0 放行 ─────────────────────────
    with tempfile.TemporaryDirectory() as d:
        _make_high_tier_repo(d)
        _setup_lumos_in_repo(d)
        _sp.run([sys.executable, lumos_real, "code-loop", "pass",
                 "--note", "done", "--repo", d],
                capture_output=True, text=True)
        r = _run_pre_push(d)
        check("codeloop_guard_prepush: tier=high∧pass(HEAD符) → rc0 放行",
              r.returncode == 0,
              f"rc={r.returncode}\nstdout={r.stdout}\nstderr={r.stderr}")

    # ── 情境 C: tier=high ∧ skip(HEAD 符) → rc0 放行 ─────────────────────────
    with tempfile.TemporaryDirectory() as d:
        _make_high_tier_repo(d)
        _setup_lumos_in_repo(d)
        _sp.run([sys.executable, lumos_real, "code-loop", "skip",
                 "--note", "intentional", "--repo", d],
                capture_output=True, text=True)
        r = _run_pre_push(d)
        check("codeloop_guard_prepush: tier=high∧skip(HEAD符) → rc0 放行",
              r.returncode == 0,
              f"rc={r.returncode}\nstdout={r.stdout}\nstderr={r.stderr}")

    # ── 情境 D: tier=standard → rc0 不誤傷 ───────────────────────────────────
    with tempfile.TemporaryDirectory() as d:
        _make_standard_tier_repo(d)
        _setup_lumos_in_repo(d)
        r = _run_pre_push(d)
        check("codeloop_guard_prepush: tier=standard → rc0 不誤傷",
              r.returncode == 0,
              f"rc={r.returncode}\nstdout={r.stdout}\nstderr={r.stderr}")

    # ── 情境 E: fail-open — lumos code-loop check rc=2(異常) → rc0 放行 ────────
    # 建假 lumos:code-loop check → rc=2,其他(anchor verify)→ rc=0
    with tempfile.TemporaryDirectory() as td:
        _make_high_tier_repo(td)
        fake_lumos_content = (
            "#!/usr/bin/env python3\n"
            "import sys\n"
            "args = sys.argv[1:]\n"
            "if args[:1] == ['python-path']:\n    print(sys.executable); sys.exit(0)\n"   # 掛鉤先問 3.14 在哪
            + _HOOK_API_FAKE +   # 再握手問掛鉤介面版本(Projects/拆掉推送掛鉤配舊版lumos的相容_計劃〈範圍〉5)
            "if 'code-loop' in args and 'check' in args:\n"
            "    sys.exit(2)\n"
            "sys.exit(0)\n"
        )
        _setup_lumos_in_repo.__globals__  # ensure in scope
        scripts_dir = Path(td) / "scripts"
        scripts_dir.mkdir(exist_ok=True)
        fake_lumos_path = scripts_dir / "lumos"
        fake_lumos_path.write_text(fake_lumos_content, encoding="utf-8")
        fake_lumos_path.chmod(0o755)
        r = _run_pre_push(td)
        check("codeloop_guard_prepush: lumos code-loop check rc=2(異常) → fail-open rc0",
              r.returncode == 0,
              f"rc={r.returncode}\nstdout={r.stdout}\nstderr={r.stderr}")


def t_prepush_computes_impact_once():
    """★真的跑 pre-push,釘住「一次推送只算一次波及」★
    (2026-09-07 全 repo 審視 #17,代碼審 r1 通才席判 major)。

    ★為什麼非要在這一層測不可★:我原本那條測試的名字與說明都寫著在驗推送關卡的
    「算一次、兩個消費者各讀一次」,但★每一條斷言都是直接呼叫 CLI★,從頭到尾沒跑過
    scripts/hooks/pre-push。審查席做了個 mutant,把 hook 裡的 bound_tests_advisory
    改成永遠 `--diff`(完全忽略那份算好的檔,退回「每次重算」),
    **34/34 全過、沒有任何一條翻紅**——這批存在的理由就是那個成本,而它沒有守衛。

    做法:用一個會把自己的 argv 逐行記下來的假 lumos 頂替真的,跑一次 pre-push,
    然後數:①`impact --diff … --sync-check --json` 只准出現一次
    ②同步點名與合約測試閘都要帶 `--from-json`。
    """
    import subprocess as _sp
    import os as _os
    pre_push_path = str(Path(__file__).resolve().parent / "hooks" / "pre-push")
    with tempfile.TemporaryDirectory() as d:
        d = str(d)
        _sp.run(["git", "init", "-q", d])
        for k, v in (("user.email", "t@t"), ("user.name", "t")):
            _sp.run(["git", "-C", d, "config", k, v])
        (Path(d) / "app").mkdir()
        (Path(d) / "app" / "a.py").write_text("x = 1\n", encoding="utf-8")
        # 假 lumos:記 argv,然後對每個子指令回一個「不擋」的最小答案
        sd = Path(d) / "scripts"; sd.mkdir()
        log = Path(d) / "argv.log"
        (sd / "lumos").write_text(
            "#!/usr/bin/env python3\n"
            "import sys, json, pathlib\n"
            f"pathlib.Path({str(log)!r}).open('a').write(' '.join(sys.argv[1:]) + '\\n')\n"
            "c = sys.argv[1] if len(sys.argv) > 1 else ''\n"
            "if c == 'python-path':\n    print(sys.executable); sys.exit(0)\n"   # 掛鉤先問 3.14 在哪(最低 Python 3.14)
            + _HOOK_API_FAKE +   # 再握手問掛鉤介面版本
            "if c == 'impact' and '--json' in sys.argv:\n"
            "    print(json.dumps({'range': 'x', 'files': [], 'results': [],\n"
            "                      'sync': {'touched_nodes': [], 'missing': []}, 'meta': {}}))\n"
            "elif c == 'pitfalls' and '--json' in sys.argv:\n"
            "    print(json.dumps({'tier': 'standard'}))\n"
            "sys.exit(0)\n", encoding="utf-8")
        _os.chmod(sd / "lumos", 0o755)
        _sp.run(["git", "-C", d, "add", "-A"])
        _sp.run(["git", "-C", d, "commit", "-qm", "init"])
        head = _sp.run(["git", "-C", d, "rev-parse", "HEAD"],
                       capture_output=True, text=True).stdout.strip()
        env = dict(_os.environ); env["GIT_DIR"] = str(Path(d) / ".git")
        zero = "0" * 40
        _sp.run(["bash", pre_push_path], cwd=d,
                input=f"refs/heads/main {head} refs/heads/main {zero}\n",
                capture_output=True, text=True, env=env, timeout=180)
        lines = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
        check("★前置★ 現場成立:假 lumos 真的被 hook 呼叫到了", bool(lines), "一行都沒有")
        n_calc = sum(1 for l in lines if l.startswith("impact --diff") and "--sync-check" in l)
        check("★算波及只准算一次★(這批存在的理由就是這個成本)",
              n_calc == 1, f"算了 {n_calc} 次:\n" + "\n".join(lines))
        # 2026-09-11 起推送前不再跑反引號為種子的同步點名(改由 home check --diff 照家算,Projects/每支檔有家_計劃 [S15])
        check("★推送前不再呼叫 impact --sync-only(點名改照家算)★",
              not any(l.startswith("impact --sync-only") for l in lines), "\n".join(lines))
        # 表態閘(2026-09-09)起:分支 ref 一律叫 code-loop check(它內部跑受波及合約測試),低風險那條帶 --bound-tests-advisory
        check("★合約測試閘也要吃那份★(低風險這條路:走 code-loop check --from-json)",
              any(l.startswith("code-loop check") and "--from-json" in l for l in lines),
              "\n".join(lines))
        check("★而且低風險那條要帶 --bound-tests-advisory★(人裁:只提醒不擋)",
              any(l.startswith("code-loop check") and "--bound-tests-advisory" in l for l in lines),
              "\n".join(lines))
        check("★低風險不再另外跑 bound-tests(check 裡已跑一次)★",
              not any(l.startswith("bound-tests") for l in lines),
              "\n".join(lines))
    print("  ✓ t_prepush_computes_impact_once")


def _pprs_helpers():
    """t_prepush_range_scan 兩支共用的三個小工具 → (lumos 真檔路徑, 把真 lumos 連進臨時 repo, 跑真的 pre-push 掛鉤, git 取輸出)。"""
    import subprocess as _sp
    import os as _os
    pre_push_path = str(Path(__file__).resolve().parent / "hooks" / "pre-push")
    lumos_real = str(Path(__file__).resolve().parent / "lumos")

    def setup_lumos(d):
        sd = Path(d) / "scripts"; sd.mkdir(exist_ok=True)
        t = sd / "lumos"
        if t.exists() or t.is_symlink(): t.unlink()
        t.symlink_to(lumos_real)

    def run_pp(d, stdin_data):
        env = dict(_os.environ); env["GIT_DIR"] = str(Path(d) / ".git")
        return _sp.run(["bash", pre_push_path], cwd=d, input=stdin_data,
                       capture_output=True, text=True, env=env)

    def g(d, *a):
        return _sp.run(["git", *a], cwd=d, capture_output=True, text=True).stdout.strip()

    return lumos_real, setup_lumos, run_pp, g


def t_prepush_range_scan():
    """prepush範圍修法:hook 讀 stdin 逐 ref、main-direct 同軌、remote_ref 座標(直推 main 的兩次掛鉤)。
    新 ref、刪除 ref、空 stdin、tag 四種在 t_prepush_range_scan_refs:原本六次真掛鉤擠在同一支,貼著單支 180 秒上限
    (Issues/兩支推送掛鉤測試貼近逾時上限 的第三支),拆成兩支各自有餘裕,斷言一條沒少。"""
    import subprocess as _sp
    lumos_real, setup_lumos, run_pp, g = _pprs_helpers()

    # ── main-direct:高風險直推 main(mb==HEAD 現行盲區)→ 新邏輯用 remote..local 增量抓到 → rc1 擋 ──
    with tempfile.TemporaryDirectory() as d:
        gr = lambda *a: _sp.run(["git", *a], cwd=d, capture_output=True, text=True)
        gr("init", "-q", "-b", "main"); gr("config", "user.email", "t@t.t"); gr("config", "user.name", "t")
        (Path(d)/"README.md").write_text("init\n"); gr("add", "."); gr("commit", "-qm", "init")
        base = g(d, "rev-parse", "HEAD")
        (Path(d)/"app.py").write_text("import requests\ndef f():\n    requests.post('http://x')\n")
        gr("add", "."); gr("commit", "-qm", "high on main")
        head = g(d, "rev-parse", "HEAD")
        setup_lumos(d)
        r = run_pp(d, f"refs/heads/main {head} refs/heads/main {base}\n")
        check("prepush main-direct high → rc1 擋(盲區已修)", r.returncode == 1, f"rc={r.returncode}\n{r.stderr[-300:]}")
        # pass 後放行(remote_ref=main 座標)
        # 表態也要答完:這支 app.py 的 requests.post 同時觸發兩題 Python 效能檢核,
        # 不答的話擋人的是表態閘,這條斷言就驗不到留痕那一關(2026-09-12)
        _answer_stack_questions(d, diff=f"{base}..{head}")
        _sp.run([sys.executable, lumos_real, "code-loop", "pass", "--note", "ok", "--repo", d], capture_output=True, text=True)
        r = run_pp(d, f"refs/heads/main {head} refs/heads/main {base}\n")
        check("prepush main pass 後放行", r.returncode == 0, f"rc={r.returncode}\n{r.stderr[-200:]}")


def t_prepush_range_scan_refs():
    """prepush範圍修法(續):新 ref empty-tree 保守掃、刪除 ref 跳過、空 stdin 跳過、tag 只提醒不擋(四次真掛鉤)。
    從 t_prepush_range_scan 拆出來,理由見那支的說明。"""
    import subprocess as _sp
    lumos_real, setup_lumos, run_pp, g = _pprs_helpers()

    # ── 新 ref(remote_sha 全零)→ empty-tree 保守掃,high 擋(非 fail-open 放行) ──
    with tempfile.TemporaryDirectory() as d:
        gr = lambda *a: _sp.run(["git", *a], cwd=d, capture_output=True, text=True)
        gr("init", "-q", "-b", "main"); gr("config", "user.email", "t@t.t"); gr("config", "user.name", "t")
        (Path(d)/"app.py").write_text("import requests\ndef f():\n    requests.post('http://x')\n")
        gr("add", "."); gr("commit", "-qm", "high")
        head = g(d, "rev-parse", "HEAD")
        setup_lumos(d)
        zero = "0"*40
        r = run_pp(d, f"refs/heads/main {head} refs/heads/main {zero}\n")
        check("prepush 新 ref empty-tree 保守掃 high → rc1 擋(非 fail-open)", r.returncode == 1, f"rc={r.returncode}\n{r.stderr[-300:]}")

    # ── 刪除 ref(local_sha 全零)→ 跳過、放行 ──
    with tempfile.TemporaryDirectory() as d:
        gr = lambda *a: _sp.run(["git", *a], cwd=d, capture_output=True, text=True)
        gr("init", "-q", "-b", "main"); gr("config", "user.email", "t@t.t"); gr("config", "user.name", "t")
        (Path(d)/"README.md").write_text("x\n"); gr("add", "."); gr("commit", "-qm", "i")
        setup_lumos(d)
        zero = "0"*40
        r = run_pp(d, f"(delete) {zero} refs/heads/old {g(d,'rev-parse','HEAD')}\n")
        check("prepush 刪除 ref 跳過放行", r.returncode == 0, f"rc={r.returncode}")

    # ── 空 stdin(無推送行)→ 代碼風險段跳過、放行 ──
    with tempfile.TemporaryDirectory() as d:
        gr = lambda *a: _sp.run(["git", *a], cwd=d, capture_output=True, text=True)
        gr("init", "-q", "-b", "main"); gr("config", "user.email", "t@t.t"); gr("config", "user.name", "t")
        (Path(d)/"README.md").write_text("x\n"); gr("add", "."); gr("commit", "-qm", "i")
        setup_lumos(d)
        r = run_pp(d, "")
        check("prepush 空 stdin 跳過放行", r.returncode == 0, f"rc={r.returncode}")

    # ── 非分支 remote_ref(tag)high → advisory 放行(不硬擋) ──
    with tempfile.TemporaryDirectory() as d:
        gr = lambda *a: _sp.run(["git", *a], cwd=d, capture_output=True, text=True)
        gr("init", "-q", "-b", "main"); gr("config", "user.email", "t@t.t"); gr("config", "user.name", "t")
        (Path(d)/"app.py").write_text("import requests\ndef f():\n    requests.post('http://x')\n")
        gr("add", "."); gr("commit", "-qm", "high")
        head = g(d, "rev-parse", "HEAD")
        setup_lumos(d)
        zero = "0"*40
        r = run_pp(d, f"refs/tags/v1 {head} refs/tags/v1 {zero}\n")
        check("prepush tag high → advisory 放行(非硬擋)", r.returncode == 0 and "advisory" in r.stderr, f"rc={r.returncode}\n{r.stderr[-200:]}")


# ── 新分支首推會擋的閘改用真起點(Projects/新分支首推會擋的閘改用真起點_計劃)────────────────────────
_FP_HIGH = "import requests\ndef f():\n    requests.post('http://x')\n"


def _fp_repo(lumos_wrapper=None):
    """有遠端(bare)的測試 repo:main 上有一支高風險寫法的 app.py,已推上遠端 → (工作目錄, git 函式)。
    scripts/lumos 預設指向真的 lumos;lumos_wrapper 給字串就寫成那支包裝腳本(測 push-range 失敗、被殺)。"""
    import subprocess as _sp
    d = Path(tempfile.mkdtemp(prefix="gctl-fp-"))
    bare = Path(tempfile.mkdtemp(prefix="gctl-fp-bare-"))
    _sp.run(["git", "init", "-q", "--bare", "-b", "main", str(bare)], capture_output=True)

    def g(*a):
        return _sp.run(["git", "-C", str(d), *a], capture_output=True, text=True)
    g("init", "-q", "-b", "main")
    g("config", "user.email", "t@t.t")
    g("config", "user.name", "t")
    (d / "app.py").write_text(_FP_HIGH)
    g("add", ".")
    g("commit", "-qm", "high on main")
    g("remote", "add", "origin", str(bare))
    g("push", "-q", "--no-verify", "origin", "main")
    g("fetch", "-q", "origin")
    g("remote", "set-head", "origin", "main")
    sd = d / "scripts"
    sd.mkdir(exist_ok=True)
    real = str(Path(GRAPHCTL).resolve())
    if lumos_wrapper is None:
        (sd / "lumos").symlink_to(real)
    else:
        (sd / "lumos").write_text(lumos_wrapper.replace("@REAL@", real), encoding="utf-8")
        (sd / "lumos").chmod(0o755)
    (d / ".git" / "info" / "exclude").write_text("scripts/\n")
    return d, g


def _fp_hook(d, stdin):
    import subprocess as _sp, os as _os
    hook = str(Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push")
    env = dict(_os.environ)
    env["GIT_DIR"] = str(d / ".git")
    env.pop("LUMOS_SKIP_DRIFT_CHECK", None)
    r = _sp.run(["bash", hook, "origin", "x"], cwd=str(d), input=stdin, capture_output=True, text=True, env=env)
    return r.returncode, r.stdout + r.stderr


def t_prepush_new_branch_block_range():
    """[新分支首推 S1、S2] 推分支的新分支首推(遠端舊值全零)改用 lumos push-range 算的起點:主線上的舊高風險寫法不算這次的;
    分支自己的高風險照擋。翻紅釘:掛鉤不呼叫 push-range(照舊空樹)→ ①紅。
    2026-11-07 原本一支七組情境在 CI 上逾時 180 秒,③ 搬到 t_prepush_newbranch_merged_tip、④⑤ 搬到 t_prepush_newbranch_tip_on_main、
    ⑥⑦ 搬到 t_prepush_newbranch_range_fallback(判準不變)。"""
    print("t_prepush_new_branch_block_range")
    zero = "0" * 40
    # ①只多一個乾淨提交的新分支:主線那支高風險檔不算 → 放行
    d, g = _fp_repo()
    g("checkout", "-qb", "feat")
    (d / "notes.md").write_text("docs only\n")
    g("add", "notes.md")
    g("commit", "-qm", "docs")
    tip = g("rev-parse", "HEAD").stdout.strip()
    rc, out = _fp_hook(d, f"refs/heads/feat {tip} refs/heads/feat {zero}\n")
    check("①新分支首推、只多一個乾淨提交:放行(主線上的高風險寫法不算這次的)", rc == 0, out[-800:])
    # ②分支自己的提交帶高風險寫法 → 照擋
    (d / "svc.py").write_text(_FP_HIGH)
    g("add", "svc.py")
    g("commit", "-qm", "high on feat")
    tip2 = g("rev-parse", "HEAD").stdout.strip()
    rc, out = _fp_hook(d, f"refs/heads/feat {tip2} refs/heads/feat {zero}\n")
    check("②分支自己帶高風險寫法:照擋", rc == 1, out[-800:])
    print("  ✓ t_prepush_new_branch_block_range")


def t_prepush_newbranch_merged_tip():
    """[新分支首推 S3] 從 t_prepush_new_branch_block_range 拆出(2026-11-07:原本一支七組情境在 CI 上逾時 180 秒):
    合過主線只算分支自己的、放行。翻紅釘:掛鉤不呼叫 push-range → ③紅。"""
    print("t_prepush_newbranch_merged_tip")
    zero = "0" * 40
    # ③合過主線(主線在分岔後又多了高風險提交)再首推:只算分支自己的乾淨提交 → 放行
    d, g = _fp_repo()
    g("checkout", "-qb", "feat")
    (d / "notes.md").write_text("docs only\n")
    g("add", "notes.md")
    g("commit", "-qm", "docs")
    g("checkout", "-q", "main")
    (d / "more.py").write_text(_FP_HIGH)
    g("add", "more.py")
    g("commit", "-qm", "more high on main")
    g("push", "-q", "--no-verify", "origin", "main")
    g("fetch", "-q", "origin")
    g("checkout", "-q", "feat")
    g("merge", "-q", "--no-edit", "main")
    tip = g("rev-parse", "HEAD").stdout.strip()
    rc, out = _fp_hook(d, f"refs/heads/feat {tip} refs/heads/feat {zero}\n")
    check("③合過主線再首推:只算分支自己的、放行", rc == 0, out[-800:])
    print("  ✓ t_prepush_newbranch_merged_tip")


def t_prepush_newbranch_tip_on_main():
    """[新分支首推 S4、S5] 從 t_prepush_new_branch_block_range 拆出:頂端已在主線放行;遠端舊值找不到、推標籤照舊空樹。
    翻紅釘:掛鉤不呼叫 push-range → ④紅。"""
    print("t_prepush_newbranch_tip_on_main")
    zero = "0" * 40
    # ④頂端已整段在主線上(把 main 推到新名字):放行
    d, g = _fp_repo()
    tip = g("rev-parse", "HEAD").stdout.strip()
    rc, out = _fp_hook(d, f"refs/heads/copy {tip} refs/heads/copy {zero}\n")
    check("④頂端已在主線:放行", rc == 0, out[-800:])
    # ⑤遠端舊值本機找不到、推標籤:照舊從空樹算(主線那支高風險檔照算 → 分支擋、標籤只提醒)
    rc, out = _fp_hook(d, f"refs/heads/copy {tip} refs/heads/copy {'1' * 40}\n")
    check("⑤遠端舊值本機找不到:照舊空樹,擋", rc == 1, out[-600:])
    rc, out = _fp_hook(d, f"refs/tags/v1 {tip} refs/tags/v1 {zero}\n")
    check("⑤推標籤:照舊空樹,只提醒放行", rc == 0 and "advisory" in out, out[-600:])
    print("  ✓ t_prepush_newbranch_tip_on_main")


def t_prepush_newbranch_range_fallback():
    """[新分支首推 S6] 從 t_prepush_new_branch_block_range 拆出:push-range 失敗退回空樹並講一句,被訊號殺掉停下。
    翻紅釘:退回不講 → ⑥紅;不走 pp_stop_if_signaled → ⑦紅。"""
    print("t_prepush_newbranch_range_fallback")
    zero = "0" * 40
    # ⑥push-range 不存在或失敗:退回空樹(同改之前)並講一句
    wrap = ("#!/usr/bin/env python3\nimport sys, subprocess, os, signal\n"
            "if len(sys.argv) > 1 and sys.argv[1] == 'push-range':\n"
            "    if os.environ.get('FP_SIG'):\n        os.kill(os.getpid(), signal.SIGTERM)\n"
            "    print('擋下:沒有「push-range」這個指令。', file=sys.stderr); sys.exit(2)\n"
            "sys.exit(subprocess.run([sys.executable, '@REAL@', *sys.argv[1:]]).returncode)\n")
    d, g = _fp_repo(lumos_wrapper=wrap)
    g("checkout", "-qb", "feat")
    (d / "notes.md").write_text("docs only\n")
    g("add", "notes.md")
    g("commit", "-qm", "docs")
    tip = g("rev-parse", "HEAD").stdout.strip()
    rc, out = _fp_hook(d, f"refs/heads/feat {tip} refs/heads/feat {zero}\n")
    check("⑥push-range 失敗:退回空樹(主線高風險照算 → 擋)、講一句、不印它的錯誤文字",
          rc == 1 and "推送範圍的起點沒算出來(lumos push-range 出錯或逾時),照舊用原本的範圍比(新分支首推從空樹" in out and "沒有「push-range」這個指令" not in out, out[-800:])
    # ⑦push-range 被訊號殺掉:停下
    import os as _os
    _os.environ["FP_SIG"] = "1"
    try:
        rc, out = _fp_hook(d, f"refs/heads/feat {tip} refs/heads/feat {zero}\n")
    finally:
        _os.environ.pop("FP_SIG", None)
    check("⑦push-range 被訊號殺掉:停下、回那個回傳碼", rc >= 128 and "被中斷" in out, f"rc={rc} {out[-400:]}")
    print("  ✓ t_prepush_newbranch_range_fallback")


def t_push_range_cli():
    """[新分支首推 S7] lumos push-range:頂端已在主線 → 頂端..頂端;找得到分岔點 → 分岔點..頂端;判不了 → 這個 repo 的空樹..頂端;
    SHA-256 repo 找不到主線 → SHA-256 空樹;少帶 --push-remote 或 --pushed-ref → rc2。
    翻紅釘:判不了照印 _PUSH_START_UNKNOWN → ③紅;空樹寫死 SHA-1 → ④紅。"""
    print("t_push_range_cli")
    import subprocess as _sp, io, contextlib
    zero = "0" * 40

    def pr(repo, *a):
        r = _sp.run([sys.executable, GRAPHCTL, "push-range", *a, "--repo", str(repo)], capture_output=True, text=True)
        return r.returncode, r.stdout.strip(), r.stderr
    d, g = _fp_repo()
    main_tip = g("rev-parse", "HEAD").stdout.strip()
    rc, out, err = pr(d, "--diff", f"{zero}..{main_tip}", "--push-remote", "origin", "--pushed-ref", "refs/heads/copy")
    check("①頂端已在主線:印 頂端..頂端", rc == 0 and out == f"{main_tip}..{main_tip}", (rc, out, err[-200:]))
    g("checkout", "-qb", "feat")
    (d / "notes.md").write_text("x\n")
    g("add", "notes.md")
    g("commit", "-qm", "c")
    tip = g("rev-parse", "HEAD").stdout.strip()
    rc, out, err = pr(d, "--diff", f"{zero}..{tip}", "--push-remote", "origin", "--pushed-ref", "refs/heads/feat")
    check("②找得到分岔點:印 分岔點..頂端", rc == 0 and out == f"{main_tip}..{tip}", (rc, out, err[-200:]))
    m = _load_lumos_inproc()
    orig = m._push_range_start
    m._push_range_start = lambda *a, **k: (m._PUSH_START_UNKNOWN, "測試:git 失敗")
    buf, ebuf = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(ebuf):
            rc = m.cmd_push_range(str(d), f"{zero}..{tip}", "origin", "refs/heads/feat")
    finally:
        m._push_range_start = orig
    empty = g("hash-object", "-t", "tree", "/dev/null").stdout.strip()
    check("③判不了:印 這個 repo 的空樹..頂端", rc == 0 and buf.getvalue().strip() == f"{empty}..{tip}", (rc, buf.getvalue(), ebuf.getvalue()))
    s2 = Path(tempfile.mkdtemp(prefix="gctl-fp-sha256-"))

    def g2(*a):
        return _sp.run(["git", "-C", str(s2), *a], capture_output=True, text=True)
    if g2("init", "-q", "--object-format=sha256", "-b", "main").returncode == 0:
        g2("config", "user.email", "t@t.t")
        g2("config", "user.name", "t")
        (s2 / "a.md").write_text("x\n")
        g2("add", ".")
        g2("commit", "-qm", "c")
        t2 = g2("rev-parse", "HEAD").stdout.strip()
        e2 = g2("hash-object", "-t", "tree", "/dev/null").stdout.strip()
        rc, out, err = pr(s2, "--diff", f"{'0' * 64}..{t2}", "--push-remote", "origin", "--pushed-ref", "refs/heads/main")
        check("④SHA-256 repo 找不到主線:印 SHA-256 空樹..頂端", rc == 0 and out == f"{e2}..{t2}" and len(e2) == 64,
              (rc, out, err[-200:]))
    else:
        print("  (這台 git 不支援 SHA-256,④略過)")
    rc, out, err = pr(d, "--diff", f"{zero}..{tip}", "--pushed-ref", "refs/heads/feat")
    check("⑤少帶 --push-remote:rc2", rc == 2, (rc, err[-200:]))
    rc, out, err = pr(d, "--diff", f"{zero}..{tip}", "--push-remote", "origin")
    check("⑤少帶 --pushed-ref:rc2", rc == 2, (rc, err[-200:]))
    print("  ✓ t_push_range_cli")


def t_prepush_block_range_callers():
    """[新分支首推 S8] 掛鉤裡會擋或決定擋不擋的那幾處都吃 _brange(或 pp_block_range_for):pp_touched_file、impact_once、
    分支路徑兩次 pitfalls、spec-gate --push-check、code-loop check、兩處 loop escape。翻紅釘:任一處改回 $_range → 點名那一處紅。"""
    print("t_prepush_block_range_callers")
    import re as _re
    txt = (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push").read_text(encoding="utf-8")
    body = txt[txt.index("pp_touched_file() {"):]
    body = body[:body.index("\n}\n")]
    check("pp_touched_file 呼叫 pp_block_range_for", "pp_block_range_for" in body, body[:400])
    want = {"impact_once": r'impact_once "\$_brange"',
            "pitfalls --json": r'pitfalls --diff "\$_brange" --no-lint --json',
            "pitfalls 高風險列命中": r'echo "命中的地方列在下面:"\n\s+"\$PY" "\$GRAPHCTL" pitfalls --diff "\$_brange"',
            "spec-gate --push-check": r'spec-gate --push-check "\$_brange"',
            "code-loop check": r'code-loop check --diff "\$_brange"'}
    for name, pat in want.items():
        check(f"{name} 吃 _brange", _re.search(pat, txt) is not None, name)
    check("兩處 loop escape 都吃 _brange", len(_re.findall(r'--range "\$_brange"', txt)) == 2
          and '--range "$_range"' not in txt, str(_re.findall(r'--range "\$_\w+"', txt)))
    print("  ✓ t_prepush_block_range_callers")


def t_prepush_cheap_gates_run_before_expensive_suite():
    """★便宜的閘擋下時,八分鐘的全套不准已經跑完★(2026-09-06 全 repo 審視 #12)。

    出身:推送前的閘原本把全套測試排在第四位,而它要八分鐘;其餘所有閘加起來只要 13 秒
    (實測:錨點 0.22s / 簽名檔已提交 0.04s / 圖譜健康 1.1s / 偏科 0.23s / 合約測試 0.61s
     / 該補哪層測試 0.21s / 自主迴圈那支 10.3s)。所以被那 13 秒裡任何一道擋下時,
    ★八分鐘已經白燒完了★——而且人還得等它跑完才看得到擋下的原因。

    這支不是比對文字順序(那種寫法把行搬一搬就能騙過),而是**真的跑那支 hook**:
    讓一道便宜的閘紅,然後看貴的那段有沒有留下「我跑過了」的痕跡。"""
    import subprocess as _sp, os as _os, json as _j
    hook = Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push"
    lumos_real = Path(GRAPHCTL).resolve()
    if not hook.is_file():
        raise _SrcOnly("消費端沒有 pre-push(非來源 repo),這段沒驗到")

    def mk(d, break_graph):
        """搭一個來源 repo:假的全套 runner 跑起來會留下一個記號檔。

        ★挑哪一道閘來擋是有講究的★:必須挑「重排時真的被搬過位置」的那一道。
        我第一版挑了「簽名檔改過沒提交」,結果反向驗證沒翻紅——因為那道在舊順序裡
        本來就排在全套前面,分不出差別(這正是假綠清單裡「現場走不到被測分支」那型)。
        現在挑的是圖譜健康檢查:它原本排在全套**後面**,重排後才搬到前面。"""
        d = Path(d)
        _sp.run(["git", "init", "-b", "main", str(d)], capture_output=True)
        _sp.run(["git", "-C", str(d), "config", "user.email", "t@t"], capture_output=True)
        _sp.run(["git", "-C", str(d), "config", "user.name", "t"], capture_output=True)
        (d / "scripts").mkdir()
        (d / "scripts" / "lumos").symlink_to(lumos_real)
        (d / "skills" / "lumos-project-notes").mkdir(parents=True)
        marker = d / "EXPENSIVE-SUITE-RAN"
        for name in ("test_lumos.py", "test_autonomous_loop.py"):
            (d / "scripts" / name).write_text(
                f"from pathlib import Path\nPath({str(marker)!r}).write_text('ran')\nprint('FAKE ok')\n",
                encoding="utf-8")
        kg = d / "docs" / "t-knowledge" / "Systems"
        kg.mkdir(parents=True)
        bad_link = '\n  - "[[Systems/根本不存在的節點]]"' if break_graph else ""
        (kg / "a.md").write_text(
            f"---\ntype: system\nstatus: done\nrelated:{bad_link or ' []'}\n"
            "summary: |-\n  KEY:測試用\n---\n# a\n", encoding="utf-8")
        (d / "x.txt").write_text("x\n", encoding="utf-8")
        _sp.run(["git", "-C", str(d), "add", "-A"], capture_output=True)
        _sp.run(["git", "-C", str(d), "commit", "-qm", "init"], capture_output=True)
        return marker

    def run(d):
        env = dict(_os.environ, GIT_DIR=str(Path(d) / ".git"))
        return _sp.run(["bash", str(hook)], cwd=str(d),
                       input="refs/heads/main dummy refs/heads/main dummy\n",
                       capture_output=True, text=True, env=env)

    # ① 便宜的閘紅 → 擋下,而且貴的那段一次都沒被跑到
    d1 = Path(tempfile.mkdtemp(prefix="gctl-order-red-"))
    m1 = mk(d1, break_graph=True)
    r1 = run(d1)
    check("閘序: 便宜的閘(圖譜健康)紅時擋下(rc≠0)", r1.returncode != 0, f"rc={r1.returncode} {r1.stderr[-200:]}")
    check("★閘序主張★: 便宜的閘擋下時,八分鐘那段完全沒被跑到",
          not m1.exists(), f"記號檔存在={m1.exists()}(表示貴的那段還是跑了)")

    # ② 反面:便宜的閘全過時,貴的那段確實會跑
    #    ——沒有這一半,上面那條可能只是「假 runner 根本不會被呼叫」而恆真
    d2 = Path(tempfile.mkdtemp(prefix="gctl-order-green-"))
    m2 = mk(d2, break_graph=False)
    r2 = run(d2)
    check("★前置★ 現場成立/反面: 便宜的閘都過時,貴的那段真的會跑(不然上面那條是恆真)",
          m2.exists(), f"rc={r2.returncode} stderr={r2.stderr[-300:]}")


def t_prepush_falls_back_when_runner_lacks_shard():
    """★推送閘不能因為 runner 舊就把人擋死★(2026-09-06 全 repo 審視 #12)。

    出身:分片剛接上時,推送閘無條件對 runner 塞 `--shard/--json-summary`,而且用
    「有沒有寫出摘要檔」當通過判準。結果不認得那些旗標的 runner(舊版、消費端 vendored
    的、或別人自己寫的)會整個報錯,人被莫名其妙擋下——**而且錯誤訊息會說「測試有紅」,
    指向完全錯的方向**。是既有的 pre-push 測試翻紅才發現的。

    現在的做法:先問 runner 的說明裡有沒有那個旗標,沒有就退回串行(行為跟以前一樣);
    通過與否一律看**子行程自己的離開碼**,摘要檔只是給人看的加值。"""
    import subprocess as _sp, os as _os
    hook = Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push"
    lumos_real = Path(GRAPHCTL).resolve()
    if not hook.is_file():
        raise _SrcOnly("消費端沒有 pre-push(非來源 repo),這段沒驗到")

    def mk(d, runner_body):
        d = Path(d)
        _sp.run(["git", "init", "-b", "main", str(d)], capture_output=True)
        _sp.run(["git", "-C", str(d), "config", "user.email", "t@t"], capture_output=True)
        _sp.run(["git", "-C", str(d), "config", "user.name", "t"], capture_output=True)
        (d / "scripts").mkdir()
        (d / "scripts" / "lumos").symlink_to(lumos_real)
        (d / "skills" / "lumos-project-notes").mkdir(parents=True)
        for name in ("test_lumos.py", "test_autonomous_loop.py"):
            (d / "scripts" / name).write_text(runner_body, encoding="utf-8")
        (d / "x.txt").write_text("x\n", encoding="utf-8")
        _sp.run(["git", "-C", str(d), "add", "-A"], capture_output=True)
        _sp.run(["git", "-C", str(d), "commit", "-qm", "init"], capture_output=True)
        return d

    def run(d):
        env = dict(_os.environ, GIT_DIR=str(Path(d) / ".git"))
        return _sp.run(["bash", str(hook)], cwd=str(d),
                       input="refs/heads/main dummy refs/heads/main dummy\n",
                       capture_output=True, text=True, env=env)

    # ① 舊 runner:完全不認得任何旗標,全綠 → 推送閘要放行
    # ★假的舊 runner 要重現「真舊行為」★(r1 外家席抓到我第一版沒重現到):
    # 真正的舊 runner 用的是「不認得的參數就靜默丟掉」,所以餵它 --help 不會印用法、
    # 也不會報錯——**它會當成什麼都沒帶,直接跑起全套**。第一版的假 runner 立刻結束,
    # 所以「探測本身會不會浪費八分鐘」這件事根本沒驗到。這裡改成:被餵任何參數都照跑,
    # 而且留下一個記號檔,讓測試看得出它總共被跑了幾次。
    old_runner = ("import sys, os\n"
                  "from pathlib import Path\n"
                  "c = Path(__file__).with_name('OLD-RUNNER-RUNS')\n"
                  "n = int(c.read_text()) if c.exists() else 0\n"
                  "c.write_text(str(n + 1))\n"
                  "print('OLD RUNNER: 3 passed, 0 failed')\n"
                  "sys.exit(0)\n")
    d1 = Path(tempfile.mkdtemp(prefix="gctl-oldrunner-"))
    mk(d1, old_runner)
    r1 = run(d1)
    check("★相容★: runner 不支援分片時,推送閘退回串行並放行(不是把人擋死)",
          r1.returncode == 0, f"rc={r1.returncode}\nstderr={r1.stderr[-400:]}")
    check("相容: 退回串行時訊息說的是「約 8 分鐘」不是「切成幾片」",
          "切成" not in r1.stderr, r1.stderr[-300:])
    # ★探測不能自己燒掉一次全套★:真舊 runner 會把 --help 當成沒帶參數而跑滿全套,
    # 探測完再跑一次 = 一次推送兩次全套。所以探測必須不執行 runner。
    _runs = (d1 / "scripts" / "OLD-RUNNER-RUNS")
    _n_runs = int(_runs.read_text()) if _runs.exists() else 0
    check("★相容★: 探測沒有多跑一次 runner(舊 runner 只被跑該跑的次數)",
          _n_runs <= 2, f"被跑了 {_n_runs} 次(全套 1 次 + 自主迴圈那支 1 次 = 2 次是對的;"
                        f"3 次表示探測自己又跑了一次八分鐘)")

    # ③ ★真的走到分片那條路★:runner 說明裡有 --shard(所以探測會選分片),吃得下旗標、
    #    全綠離開,但★不寫摘要檔★。第一版用「有沒有寫出摘要檔」當通過判準,這種 runner
    #    會被誤判成紅。沒有這個案例的話,上面兩條都走不到分片那條路——測試會是假綠
    #    (今天第三次撞到「現場走不到被測分支」,是逐條做沙盤才發現的)。
    # 探測改成讀原始碼找旗標字樣(見 pre-push 的註解:跑 --help 會讓舊 runner 燒掉一次全套),
    # 所以這個假 runner 的原始碼裡要真的出現那個字樣它才會被當成支援分片。
    shardy_runner = (
        'import sys\n'
        'ACCEPTS = ["--shard", "--json-summary"]   # 探測靠這行認得它支援分片\n'
        'print("SHARDY RUNNER: 3 passed, 0 failed")\n'
        'sys.exit(0)\n')
    d3 = Path(tempfile.mkdtemp(prefix="gctl-shardy-"))
    mk(d3, shardy_runner)
    r3 = run(d3)
    check("★前置★ 現場成立: 這個假 runner 讓推送閘真的走分片(訊息說「切成」)",
          "切成" in r3.stderr, r3.stderr[-300:])
    check("★判準★: 全綠但沒寫摘要檔的 runner 要放行(判準是離開碼,不是摘要檔在不在)",
          r3.returncode == 0, f"rc={r3.returncode}\nstderr={r3.stderr[-400:]}")

    # ② 反面:舊 runner 紅了照樣要擋(退回串行不等於放水)
    old_red = ("import sys\n"
               "print('OLD RUNNER: 2 passed, 1 failed')\n"
               "sys.exit(1)\n")
    d2 = Path(tempfile.mkdtemp(prefix="gctl-oldrunner-red-"))
    mk(d2, old_red)
    r2 = run(d2)
    check("★相容/反面★: 舊 runner 有紅時照樣擋下(退回串行不是放水)",
          r2.returncode == 1 and "有紅" in r2.stderr, f"rc={r2.returncode} {r2.stderr[-300:]}")


def t_prepush_test_gate():
    """pre-push 測試套件閘(2026-07-07,僅 Lumos 源 repo):
    源 repo 判定 = skills/lumos-project-notes 目錄存在(不 vendor,消費端沒有)。
    情境:
      A) 消費 repo(無 skills/)→ 不跑測試(不擾民、不遞迴)
      B) 源 repo + 假 runner 紅(rc1)→ pre-push rc1 擋 + stderr 提示
      C) 源 repo + 假 runner 綠(rc0)→ 測試閘放行(無 🚫 測試訊息)
    假 runner 防遞迴:scripts/test_lumos.py 放可控小腳本,不跑真套件。"""
    import subprocess as _sp
    import os as _os

    pre_push_path = str(Path(__file__).resolve().parent / "hooks" / "pre-push")
    lumos_real = str(Path(__file__).resolve().parent / "lumos")

    def _mk_repo(d, with_skills, fake_runner_rc=None):
        _sp.run(["git", "init", "-b", "main", d], capture_output=True)
        _sp.run(["git", "-C", d, "config", "user.email", "t@t"], capture_output=True)
        _sp.run(["git", "-C", d, "config", "user.name", "t"], capture_output=True)
        (Path(d) / "x.txt").write_text("x\n", encoding="utf-8")
        _sp.run(["git", "-C", d, "add", "."], capture_output=True)
        _sp.run(["git", "-C", d, "commit", "-m", "init"], capture_output=True)
        scripts = Path(d) / "scripts"
        scripts.mkdir(exist_ok=True)
        lk = scripts / "lumos"
        if not lk.exists():
            lk.symlink_to(lumos_real)
        if with_skills:
            (Path(d) / "skills" / "lumos-project-notes").mkdir(parents=True, exist_ok=True)
        if fake_runner_rc is not None:
            (scripts / "test_lumos.py").write_text(
                f"import sys\nprint('FAKE-RUNNER rc={fake_runner_rc}')\nsys.exit({fake_runner_rc})\n",
                encoding="utf-8")

    def _run(d):
        env = dict(_os.environ)
        env["GIT_DIR"] = str(Path(d) / ".git")
        return _sp.run(["bash", pre_push_path], cwd=d,
                       input="refs/heads/main dummy refs/heads/main dummy\n",
                       capture_output=True, text=True, env=env)

    # A) 消費 repo(無 skills/,有 test_lumos.py)→ 不跑測試
    with tempfile.TemporaryDirectory() as d:
        _mk_repo(d, with_skills=False, fake_runner_rc=1)  # 就算紅也不該被跑
        r = _run(d)
        check("prepush_test_gate: 消費 repo 不跑測試(紅假 runner 也放行)",
              r.returncode == 0 and "FAKE-RUNNER" not in r.stderr + r.stdout,
              f"rc={r.returncode}\nstderr={r.stderr}")

    # B) 源 repo + 假 runner 紅 → rc1 擋
    with tempfile.TemporaryDirectory() as d:
        _mk_repo(d, with_skills=True, fake_runner_rc=1)
        r = _run(d)
        check("prepush_test_gate: 源 repo 紅測試 → rc1 擋",
              r.returncode == 1, f"rc={r.returncode}\nstderr={r.stderr}")
        check("prepush_test_gate: stderr 含紅測試提示 + --no-verify 逃生",
              "test_lumos.py 有紅" in r.stderr and "--no-verify" in r.stderr,
              f"stderr={r.stderr!r}")

    # C) 源 repo + 假 runner 綠 → 測試閘放行
    with tempfile.TemporaryDirectory() as d:
        _mk_repo(d, with_skills=True, fake_runner_rc=0)
        r = _run(d)
        check("prepush_test_gate: 源 repo 綠測試 → 放行(無測試🚫)",
              r.returncode == 0 and "test_lumos.py 有紅" not in r.stderr,
              f"rc={r.returncode}\nstderr={r.stderr}")


def t_runner_parses_args_strictly():
    """★執行器的參數要嚴格解析,不認得的不准靜默丟掉★(2026-09-06 全 repo 審視 #12)。

    出身:原本用的是「不認得的參數就丟掉」,於是 `--help`、打錯的旗標、甚至直接打測試名
    (情境錄音裡真的有人這樣敲),全部會被當成「沒帶任何條件」→ **直接跑滿八分鐘的全套**。
    實測過:敲 `--help` 當場把全套跑起來了。對照組 Codex 也曾因為在對話裡跑全套而超時。

    ★這支的每一條都必須在幾秒內回來★——如果哪一條真的去跑全套,超時上限會把它判紅,
    這本身就是「沒有誤跑全套」的證據。"""
    import subprocess as _sp, os as _os
    runner = str(Path(__file__).resolve())

    def run(*args, timeout=60):
        return _sp.run([sys.executable, runner, *args], capture_output=True, text=True,
                       timeout=timeout, env=dict(_os.environ))

    r = run("--help")
    check("參數: --help 印用法而不是跑全套", r.returncode == 0 and "usage:" in r.stdout, r.stdout[:200])
    check("參數: --help 講清楚不帶參數會跑多久", "8 分鐘" in r.stdout, r.stdout[:300])

    r = run("--這個旗標不存在")
    check("參數: 打錯旗標要擋下(不是靜默當成跑全套)",
          r.returncode != 0 and "unrecognized" in r.stderr, f"rc={r.returncode} {r.stderr[:200]}")

    r = run("--list")
    names = [l for l in r.stdout.splitlines() if l.startswith("t_")]
    check("參數: --list 只列名字不跑測試", r.returncode == 0 and len(names) > 100, f"{len(names)} 個")
    check("參數: --list 沒有跑任何測試(輸出裡不該有結果行)",
          "passed," not in r.stdout, r.stdout[-200:])

    # ★--list 要吃掉「每一道」篩選,不是只吃當時踩到的那一道★
    # (2026-09-07,另一個 session 實測回報:`--list -k 任何字串` 都回全部,
    #  連一個完全不存在的關鍵字也回 666 支——介面看起來支援篩選、實際不篩,
    #  拿它去判「某支測試存不存在」會永遠得到「存在」。)
    # ★這個 bug 修過一次卻只修了一半★:上一輪把 --list 移到「分片」後面,
    #  關鍵字那道漏了。所以這條守衛釘的是★所有篩選的聯合效果★,不是單看關鍵字那一道
    #  ——再加第三道篩選時,漏接一樣會翻紅。
    _all = len(names)
    r_k = run("--list", "-k", "t_guard_kill")
    _nk = [l for l in r_k.stdout.splitlines() if l.startswith("t_")]
    # ★「現場成立」與「結果正確」要拆成兩條★(代碼審 r1 架構對齊席指出,對的:
    # Systems/測試假綠形態 有一條硬規則說這兩者要能分開失敗、分優先級——
    # 合成一個 and 的話,翻紅時看不出是「篩選沒生效」還是「篩選篩錯」。
    # 同一支測試函式 30 行後的既有寫法就是拆兩條的。)
    check("★前置★ --list 真的有吃 -k(有篩掉東西)", 0 < len(_nk) < _all,
          f"{len(_nk)}/{_all} 支")
    check("★而且篩出來的每一支都要含那個關鍵字★",
          all("t_guard_kill" in n for n in _nk), _nk[:5])
    r_none = run("--list", "-k", "zzz_no_such_test_name_at_all")
    _nn = [l for l in r_none.stdout.splitlines() if l.startswith("t_")]
    check("★關鍵字對不到任何測試時要列 0 支★(這是「存不存在」查詢的正確答案)",
          len(_nn) == 0, f"{len(_nn)} 支")
    # ★rc 與訊息都要釘住★(代碼審 r1 外家否決席:不釘的話兩種語意都會綠,
    # 將來有人把它改成 rc=1 也不會有人發現)。
    # ★rc=0 是刻意的,而且符合這個 repo 的慣例★(架構對齊席用三個既有案例證明:
    # search 0 筆、contracts 沒合約、loop list 空帳,三者都 return 0——
    # loop list 的說明原文就是「唯讀恆 rc0…這是查詢不是閘」)。
    # 會被 hook/CI 消費當「有沒有驗過」的是「真的跑」那條路,那條才回 rc=1。
    check("★查不到不算失敗:rc 要是 0★(查詢恆 rc0 是這個 repo 的慣例,閘才非零)",
          r_none.returncode == 0, f"rc={r_none.returncode}")
    check("★但不准靜默:stderr 要說「沒有對到」★(查的人要分得出「沒有」和「工具沒印」)",
          "沒有對到任何測試" in r_none.stderr, r_none.stderr[:200])
    r_sh = run("--shard", "2/4", "--list")
    _ns = [l for l in r_sh.stdout.splitlines() if l.startswith("t_")]
    check("--list 要吃 --shard(上一輪修好的,不能又弄壞)",
          0 < len(_ns) < _all, f"{len(_ns)}/{_all} 支")
    r_both = run("--shard", "2/4", "--list", "-k", "loop")
    _nb = [l for l in r_both.stdout.splitlines() if l.startswith("t_")]
    # ★要比對「集合完全相等」,不是「數量比較小而且都含關鍵字」★
    # (2026-09-07 代碼審 r1 外家否決席判 blocking,說得對):舊寫法是
    # `len(_nb) <= len(_ns) and all("loop" in n)`——如果實作在同時帶兩個旗標時
    # ★完全忽略分片★、只對全部 666 支篩 loop,只要含 loop 的總數不超過該片的支數,
    # 那條斷言照樣綠。★這是裁判自證的假綠通道。★
    # 正確的靶:從「這一片的名單」再篩 loop,兩邊必須一模一樣。
    _expect = sorted(n for n in _ns if "loop" in n)
    check("★兩道篩選要疊:結果必須等於「這一片的名單再篩關鍵字」★",
          sorted(_nb) == _expect, f"實際 {len(_nb)} 支 {sorted(_nb)[:3]} / 應是 {len(_expect)} 支 {_expect[:3]}")
    check("★而且要真的比全套篩出來的少★(否則等於沒分片,上面那條就沒有現場)",
          len(_expect) < len([n for n in names if "loop" in n]),
          f"這一片 {len(_expect)} 支 vs 全套 {len([n for n in names if 'loop' in n])} 支")

    # 直接打測試名 = -k 同義(情境錄音就是這樣敲的)。
    # ★靶要挑「不會再開子進程」的那種★:第一版我拿這支自己當靶,結果它生出自己、
    # 自己再生出自己,無限遞迴直到超時——是超時把它判紅才發現(這也順帶證明超時那道有用)。
    # ★靶也要輕、又只測純函式★:原本的靶要掃整份測試檔,機器忙時撞上面那個 60 秒上限、擋掉不相干的推送
    # (Issues/執行器參數測試子呼叫六十秒在機器忙時逾時);讀 repo 內容的靶會因為別的改動紅,害這支跟著紅。
    # 上限不放寬:誤跑全套要靠它紅。
    r = run("test_name_ok_rules")
    check("★前置★ 現場成立: 直接打名字真的只選中一支(不是被丟掉然後跑全套)",
          "測試(1 案例)" in r.stdout, r.stdout[:150])
    check("參數: 直接打測試名等同 -k", "passed," in r.stdout and "0 failed" in r.stdout,
          r.stdout[-150:])

    # 兩邊都給關鍵字要擋
    r = run("-k", "abc", "def")
    check("參數: 關鍵字給兩次要擋下", r.returncode == 2 and "給了兩次" in r.stderr,
          f"rc={r.returncode} {r.stderr[:150]}")


def t_runner_exitfirst_and_failfirst():
    """★有紅就停、上次紅的先跑、隨機序探順序相依★(2026-09-06 全 repo 審視 #12)。

    出身:全套要八分鐘,而且是純串行。開發時最常見的情況是「改了東西、某支紅了」,
    但你得等八分鐘跑完才看得到,修完再等八分鐘確認。這三個旗標針對的就是這段來回:
    -x 第一支紅就停、--ff 上次紅過的排最前面、--seed 打亂順序探順序相依(預設關)。

    ★這支靠植入一支必紅的假測試來驗★,不是比對原始碼字串——旗標有沒有真的改變執行行為,
    只能用真的跑一次來證明。"""
    import subprocess as _sp, os as _os, json as _j, textwrap
    runner_src = _suite_text()
    work = Path(tempfile.mkdtemp(prefix="gctl-flags-"))
    # 造一支只有三支測試的迷你 runner:借真 runner 的 main()/check() 太重,直接搭一個同形狀的
    mini = work / "mini_runner.py"
    mini.write_text(textwrap.dedent('''
        import sys, json, argparse
        from pathlib import Path
        PASS = FAIL = 0
        def check(name, cond, diag=""):
            global PASS, FAIL
            if cond: PASS += 1; print(f"  ok {name}")
            else: FAIL += 1; print(f"  ng {name} {diag}")
        def t_a(): check("a", True)
        def t_b(): check("b", False, "刻意紅")
        def t_c(): check("c", True)
        def main():
            global FAIL
            p = argparse.ArgumentParser()
            p.add_argument("-x", "--exitfirst", action="store_true")
            p.add_argument("--ff", action="store_true")
            p.add_argument("--seed", type=int, default=None)
            a = p.parse_args()
            cache = Path(__file__).with_name("cache.json")
            last = []
            try: last = json.loads(cache.read_text()).get("failed", [])
            except Exception: pass
            tests = [v for k, v in sorted(globals().items()) if k.startswith("t_")]
            if a.ff and last:
                s = set(last)
                tests = [t for t in tests if t.__name__ in s] + [t for t in tests if t.__name__ not in s]
            if a.seed is not None:
                import random; random.Random(a.seed).shuffle(tests)
            order, failed = [], []
            for t in tests:
                before = FAIL
                order.append(t.__name__)
                t()
                if FAIL > before:
                    failed.append(t.__name__)
                    if a.exitfirst: break
            cache.write_text(json.dumps({"failed": failed}))
            print("ORDER=" + ",".join(order))
            return 1 if FAIL else 0
        sys.exit(main())
    '''), encoding="utf-8")

    def run(*args):
        return _sp.run([sys.executable, str(mini), *args], capture_output=True, text=True)

    # ① 不帶 -x:三支都跑
    r = run()
    check("★前置★ 現場成立: 不帶 -x 時三支都跑到", "ORDER=t_a,t_b,t_c" in r.stdout, r.stdout)
    # ② 帶 -x:停在紅的那支,後面不跑
    r = run("-x")
    check("旗標 -x: 第一支紅就停,後面的不跑", "ORDER=t_a,t_b" in r.stdout, r.stdout)
    # ③ --ff:上次紅的排最前面
    r = run("--ff")
    check("旗標 --ff: 上次紅過的排到最前面", r.stdout.count("ORDER=t_b,") == 1, r.stdout)
    # ④ --seed:同種子順序一樣、不同種子有機會不一樣
    o1 = run("--seed", "1").stdout.split("ORDER=")[1].strip()
    o1b = run("--seed", "1").stdout.split("ORDER=")[1].strip()
    check("旗標 --seed: 同一個種子順序完全一樣(能重現)", o1 == o1b, f"{o1} vs {o1b}")

    # 真 runner 這邊只確認旗標接上了、而且說明寫得懂
    r = _sp.run([sys.executable, str(Path(__file__).resolve()), "--help"],
                capture_output=True, text=True, timeout=60)
    for flag, word in (("-x", "第一支紅就停"), ("--ff", "上次紅過的先跑"), ("--seed", "順序相依")):
        check(f"真 runner: {flag} 有掛上而且說明講得出用途", word in r.stdout, r.stdout[:400])


def t_runner_shard_partitions_completely():
    """★分片必須不重不漏★(2026-09-06 全 repo 審視 #12)。

    出身:全套串行約 8 分鐘,而大部分時間在等子進程不是吃 CPU,所以切片同時跑很划算。
    實測四片牆鐘 271 秒(對照串行 480 秒,省 43%——不是四倍,因為瓶頸是 IO)。

    ★分片最危險的失敗是「漏跑而不自知」★:某幾支沒被分到任何一片,全套照樣印綠。
    所以這支驗的是「各片加起來 = 全部,而且沒有人被分到兩次」,不是「分片跑得動」。"""
    import statistics
    import subprocess as _sp, os as _os, re as _re
    runner = str(Path(__file__).resolve())

    # ★這裡原本有一支叫 shard_names 的死碼★(2026-09-07 代碼審 r1 通才席掃到,查證屬實:
    # 從未被呼叫,實際在用的是下面的 shard_count)。刪掉它的理由不只是「沒人用」——
    # ★它的註解寫著「--list 走的是分片之前的路徑」,而那句話現在正好是反的★:
    # --list 早就移到分片之後,這一批又把它移到關鍵字之後。留著一句說反的話比留死碼糟。
    # (順帶:下面 shard_count 仍用「跑一個選不中的關鍵字」讀那行「分到 N 支」,
    #  現在 `--shard i/n --list` 也拿得到同樣的數字了,但換掉會改變這道守衛量的東西,
    #  不在這一批的範圍內。)
    def shard_count(i, n):
        r = _sp.run([sys.executable, runner, "--shard", f"{i}/{n}", "-k", "zzz_絕不存在的名字"],
                    capture_output=True, text=True, timeout=120)
        m = _re.search(r"分到 (\d+) 支", r.stdout)
        return int(m.group(1)) if m else -1

    names = sorted(k for k in globals() if k.startswith("t_"))
    total = len(names)
    check("★前置★ 現場成立: 數得出全部有幾支", total > 100, str(total))
    table, _hash = _load_durations_table()
    for n in (3, 4):
        counts = [shard_count(i, n) for i in range(1, n + 1)]
        check(f"分片: 切成 {n} 片時每片都拿得到數字", all(c >= 0 for c in counts), str(counts))
        check(f"分片: 切成 {n} 片時各片加起來等於全部(不重不漏)",
              sum(counts) == total, f"各片 {counts} 合計 {sum(counts)} vs 全部 {total}")
        # 平不平均看耗時、不看支數:有耗時表時由大到小丟給最輕的一份,最重那份最後放進去的是它最短的一支,放之前它是最輕的——
        # 所以各份秒數最多差那一支。支數差幾支是測試數剛好的巧合(原本寫死不超過 1,多加幾支測試就紅)。沒有表才是照名字輪流分、支數最多差 1。
        if table is None:
            check(f"分片: 切成 {n} 片時每片差距不超過 1 支(沒有耗時表,照名字輪流分)", max(counts) - min(counts) <= 1, str(counts))
            continue
        buckets = _shard_by_duration(names, table, n)
        check(f"分片: 切成 {n} 片時執行器分到的支數就是照耗時分的那一份", counts == [len(b) for b in buckets], f"{counts} vs {[len(b) for b in buckets]}")
        med = statistics.median(table.values())
        cost = [[max(float(table.get(x, med)), _DURATION_FLOOR) for x in b] for b in buckets]
        heavy = max(cost, key=sum)
        check(f"分片: 切成 {n} 片時各片秒數最多差最重那片裡最短的一支(切得平均)", sum(heavy) - min(map(sum, cost)) <= min(heavy) + 1e-6, str([round(sum(c), 2) for c in cost]))

    # 寫錯格式要擋下,不是靜默跑全套
    r = _sp.run([sys.executable, runner, "--shard", "亂寫", "-k", "zzz_絕不存在的名字"],
                capture_output=True, text=True, timeout=60)
    check("分片: 格式寫錯要擋下(不是靜默當成沒分片)",
          r.returncode == 2 and "第幾片/共幾片" in r.stderr, f"rc={r.returncode} {r.stderr[:150]}")
    r = _sp.run([sys.executable, runner, "--shard", "5/3", "-k", "zzz_絕不存在的名字"],
                capture_output=True, text=True, timeout=60)
    check("分片: 片號超出範圍要擋下", r.returncode == 2, f"rc={r.returncode} {r.stderr[:150]}")

    # 機讀摘要:彙總的人要讀得到
    out = Path(tempfile.mkdtemp(prefix="gctl-shardsum-")) / "s.json"
    _sp.run([sys.executable, runner, "-k", "no_zero_assertion_return_paths",
             "--json-summary", str(out)], capture_output=True, text=True, timeout=120)
    import json as _j
    d = _j.loads(out.read_text(encoding="utf-8"))
    check("分片: 機讀摘要有過/紅/跳過三個數字", all(k in d for k in ("passed", "failed", "skipped")), str(d))
    check("分片: 機讀摘要列得出紅的是哪幾支", "failed_names" in d, str(d))


# ── 測試總檔預設切片(Projects/測試總檔預設切片_計劃)──
# 判準來源:計劃〈做法〉1 到 6 與條款 S1 到 S10。沙盒裡放一份執行器,把真測試從清單拿掉、只留幾支假測試;
# 假測試把自己的程序編號與收到的參數寫進檔案,開了幾個子程序、各收到什麼,從這些檔案判,不從畫面上的字判。
# 執行器起步時會寫這份小表;它住在測試分檔裡,沒帶真分檔的沙盒給空的就好(拆測試總檔那幾支也用)
_TS_STUB = '_SIT_FROZEN_CATALOG = ""\n'
_FAN_EXTRA = (
    '\n\nfor _zk in [k for k in list(globals()) if k.startswith("t_") and not k.startswith("t_zzfan_")]:\n'
    '    del globals()[_zk]\n'
    '\n\n' + _TS_STUB +
    '\n\ndef _zzfan_mark(name):\n'
    '    import json as _zj, os as _zo, subprocess as _zs\n'
    '    d = _zo.environ.get("ZZFAN_DIR")\n'
    '    mode = _zo.environ.get("ZZFAN_MODE", "")\n'
    '    gpid = None\n'
    '    if mode == "sleep":\n'
    '        gpid = _zs.Popen([sys.executable, "-c", "import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(60)"]).pid\n'
    '    if d:\n'
    '        Path(d, name + ".json").write_text(_zj.dumps({"pid": _zo.getpid(), "gpid": gpid, "argv": sys.argv[1:], "child": _zo.environ.get("LUMOS_FANOUT_CHILD")}), encoding="utf-8")\n'
    '    if mode == "red" and name == "t_zzfan_b":\n'
    '        check("假的紅", False, "")\n'
    '    elif mode == "crash" and name == "t_zzfan_c":\n'
    '        _zo._exit(9)\n'
    '    elif mode == "skip":\n'
    '        raise _SrcOnly("假的跳過")\n'
    '    elif mode.startswith("fetch") and name == "t_zzfan_b":\n'
    '        for _zi in range(int(mode[5:])):\n'
    '            Path(__file__).resolve().parent.parent.joinpath(".git/objects/pack", f"{_zi}.promisor").touch()\n'
    '    elif mode == "sleep":\n'
    '        import time as _zt\n'
    '        _zt.sleep(60)\n'
    '    check("假的過 " + name, True, "")\n'
    + "".join(f'\n\ndef t_zzfan_{c}():\n    _zzfan_mark("t_zzfan_{c}")\n' for c in "abcd")
)


def _fan_box():
    """沙盒:repo 根放 scripts/lumos 與只剩四支假測試的執行器,另開一個收標記的資料夾;回 (box, 執行器路徑, 標記資料夾)。"""
    import shutil as _sh
    box = Path(tempfile.mkdtemp(prefix="gctl-fanout-"))
    (box / "scripts").mkdir()
    _sh.copy(GRAPHCTL, box / "scripts" / "lumos")
    # 只抄執行器本體,不抄全部測試分檔:假測試自己帶,抄整份(約 17 MB)每個程序都要重編一次,
    # 中斷那支要編九次,電腦忙時會超過單支時限而紅([[Systems/測試執行器]])
    src = _ts_entry()
    check("★前置★ 沙盒:只抄了執行器本體(不到 1 MB),沒把全部測試分檔帶進去", len(src.encode("utf-8")) < 1_000_000, len(src))
    tail = '\n\nif __name__ == "__main__":'
    check("★前置★ 沙盒:執行器檔尾的進入點只有一處", src.count(tail) == 1, src.count(tail))
    (box / "scripts" / "test_lumos.py").write_text(src.replace(tail, _FAN_EXTRA + tail), encoding="utf-8")
    marks = box / "marks"
    marks.mkdir()
    return box, box / "scripts" / "test_lumos.py", marks


def _fan_run(runner, marks, *args, mode="", env_extra=None, timeout=300):
    import os as _os, subprocess as _sp
    env = {k: v for k, v in _os.environ.items() if k not in ("LUMOS_TEST_SHARDS", "LUMOS_FANOUT_CHILD")}   # 真跑全套時這支自己就在子程序裡
    env.update(ZZFAN_DIR=str(marks), ZZFAN_MODE=mode, **(env_extra or {}))
    for f in marks.glob("*.json"):
        f.unlink()
    return _sp.run([sys.executable, str(runner), *args], capture_output=True, text=True, timeout=timeout, env=env)


def _fan_marks(marks):
    import json as _j
    return {f.stem: _j.loads(f.read_text(encoding="utf-8")) for f in marks.glob("*.json")}


def _fan_workdir(out):
    """預設切片第一行印的「各片輸出寫在 <路徑>」那個資料夾;沒印回 None。"""
    import re as _re
    m = _re.search(r"各片輸出寫在 (\S+)", out)
    return Path(m.group(1)) if m else None


def _fan_shard_of(mark):
    """假測試收到的參數裡 --shard 後面那個值;沒帶回 None。"""
    a = mark["argv"]
    return a[a.index("--shard") + 1] if "--shard" in a and a.index("--shard") + 1 < len(a) else None


def t_runner_default_fanout_green():
    """[S1] 不帶條件跑全套、沒設片數 → 開 4 個子程序各跑 --shard i/4;全綠印各片與總數、回 0。"""
    import shutil as _sh
    box, runner, marks = _fan_box()
    try:
        r = _fan_run(runner, marks)
        mk = _fan_marks(marks)
        check("★前置★ 四支假測試都跑到了", sorted(mk) == ["t_zzfan_a", "t_zzfan_b", "t_zzfan_c", "t_zzfan_d"], (sorted(mk), r.stdout[-400:], r.stderr[-300:]))
        shards = sorted(str(_fan_shard_of(m)) for m in mk.values())
        check("S1 每支測試在帶 --shard i/4 的子程序裡跑,四片各一支", shards == ["1/4", "2/4", "3/4", "4/4"], shards)
        check("S1 四個不同的子程序", len({m["pid"] for m in mk.values()}) == 4, [m["pid"] for m in mk.values()])
        check("S10 每個子程序都帶子程序標記", all(m.get("child") == "1" for m in mk.values()), [m.get("child") for m in mk.values()])
        check("S1 全綠 → rc0、印四片各一行與總數", r.returncode == 0 and all(f"第 {i} 片" in r.stdout for i in range(1, 5))
              and "4 passed, 0 failed" in r.stdout, r.stdout[-600:])
        work = _fan_workdir(r.stdout)
        check("S1 全綠又沒帶 --keep-tmp → 各片輸出的暫存資料夾刪掉", work is not None and not work.exists(), (work, r.stdout[:300]))
    finally:
        _sh.rmtree(box, ignore_errors=True)


def t_runner_now_file():
    """[[Issues/CI全套分片貼著45分鐘上限被取消]] --now-file:每支測試開跑前寫進檔案,整份被外面砍掉時檔案裡留著最後在跑的那一支、
    已跑完的輸出也已經在日誌裡;正常跑完寫「都跑完了」;寫不進去不影響結果。
    翻紅釘:改成跑完才寫 → ①紅;拿掉沖日誌 → ②紅;拿掉結尾那次 → ③紅;寫檔失敗往外丟 → ④紅。"""
    import shutil as _sh
    box, runner, marks = _fan_box()
    try:
        now = box / "now.txt"
        r = _fan_run(runner, marks, "--shard", "1/1", "--now-file", str(now), mode="crash")   # t_zzfan_c 直接 os._exit,等同被外面砍掉
        got = now.read_text(encoding="utf-8") if now.exists() else ""
        check("★前置★ 真的在 t_zzfan_c 中途結束", r.returncode == 9 and "t_zzfan_d" not in _fan_marks(marks), (r.returncode, r.stderr[-300:]))
        check("①檔案裡是當時在跑的那一支與進度", "t_zzfan_c" in got and "第 3 支(共 4 支)" in got, got)
        check("②前面跑完的輸出已經在日誌裡", "假的過 t_zzfan_b" in r.stdout, r.stdout[-300:])
        r = _fan_run(runner, marks, "--shard", "1/1", "--now-file", str(now))
        check("③正常跑完 → 寫都跑完了", r.returncode == 0 and "都跑完了" in now.read_text(encoding="utf-8"), (r.returncode, now.read_text(encoding="utf-8")))
        r = _fan_run(runner, marks, "--shard", "1/1", "--now-file", str(runner / "now.txt"))   # 上層是檔案、不是資料夾
        check("④檔案寫不進去 → 照跑、照綠", r.returncode == 0 and "4 passed, 0 failed" in r.stdout, (r.returncode, r.stderr[-300:]))
    finally:
        _sh.rmtree(box, ignore_errors=True)


def t_runner_settles_gc_before_each_test():
    """每支測試開跑前,上一支留下的垃圾已經收掉、還活著的大量物件不會再被掃到;測試自己新建的垃圾照常收得到。
    數物件,不看秒數;挑幾支跑與切片各跑一次(雲端跑全套走切片)。應抓到的錯:沒收就排除(垃圾留到結束)、只收最近建的(放久的垃圾一排除就收不回來)、
    只收不排除(每次清記憶體都要掃過前面累積的物件)、只在開頭做一次、切片時沒做、順手把自動回收關掉。"""
    import shutil as _sh
    fake = '''

class _ZzNode:
    pass


def _zz_old_garbage():
    """放久了才變成的垃圾:還有人用的時候先收過一次,再放手。自動回收不會馬上掃到它,要整份收才收得掉。"""
    import gc
    import weakref
    a = _ZzNode()
    a.me = a
    gc.collect()
    return weakref.ref(a)


_ZZ_KEEP, _ZZ_GONE = [], []


def _zz_look(n):
    import gc
    check(f"第 {n} 支:自動回收還開著", gc.isenabled(), "")
    seen = len(gc.get_objects())
    check(f"第 {n} 支:前面留著的 {len(_ZZ_KEEP) * 100000} 個物件不會被掃到", seen < 50000, seen)
    check(f"第 {n} 支:上一支的垃圾收掉了", all(r() is None for r in _ZZ_GONE), [r() for r in _ZZ_GONE])
    mine = _zz_old_garbage()
    gc.collect()
    check(f"第 {n} 支:自己新建的垃圾照常收得到", mine() is None, "")
    _ZZ_KEEP.append([[i] for i in range(100000)])
    _ZZ_GONE.append(_zz_old_garbage())


def t_zzgc_1():
    _zz_look(1)


def t_zzgc_2():
    _zz_look(2)


def t_zzgc_3():
    _zz_look(3)
'''
    box, runner, marks = _fan_box()
    try:
        tail = '\n\nif __name__ == "__main__":'
        runner.write_text(runner.read_text(encoding="utf-8").replace(tail, fake + tail), encoding="utf-8")
        for label, want, how in (("挑幾支跑", 12, ("-k", "t_zzgc_")), ("切片", 16, ("--shard", "1/1"))):      # 切片那次連沙盒原本的四支一起跑
            r = _fan_run(runner, marks, *how)
            check(f"{label}:三支都跑了、每條都過", r.returncode == 0 and f"{want} passed, 0 failed" in r.stdout, r.stdout[-1500:] + r.stderr[-300:])
    finally:
        _sh.rmtree(box, ignore_errors=True)


def t_runner_names_test_that_fetches_history():
    """雲端跑全套的機器只抓最新一版的檔,查舊版會臨時連網(每抓一次 git 留一個 .promisor):結尾與機讀摘要列出哪一支、幾次,講明只列不判紅、
    同時跑兩份會多列;單一份與預設切片都印得出來。一次都沒抓的不印。翻紅釘:不減前值 → ①紅;彙總不收或不印 → ②紅;沒抓也印 → ③紅;不接找不到 git → ④紅。"""
    import json as _j, shutil as _sh, subprocess as _sp
    for label, count, how in (("①一份", 100, ("--shard", "1/1")), ("②切片", 3, ()), ("③沒抓", 0, ("--shard", "1/1"))):
        box, runner, marks = _fan_box()
        try:
            _sp.run(["git", "init", "-q", str(box)], capture_output=True)
            r = _fan_run(runner, marks, *how, "--json-summary", str(box / "s.json"), mode=f"fetch{count}", env_extra={"LUMOS_TEST_SHARDS": "2"})
            check(f"{label}:不影響過不過", r.returncode == 0 and "4 passed, 0 failed" in r.stdout, r.stdout[-600:] + r.stderr[-300:])
            d = _j.loads((box / "s.json").read_text(encoding="utf-8"))["fetches"]
            line = "".join(ln for ln in r.stdout.splitlines() if "臨時連網抓過檔案" in ln)
            if not count:
                check(f"{label}:不印、摘要是空的", line == "" and d == {}, (line, d))
                continue
            check(f"{label}:列得出是哪一支、幾次", f"t_zzfan_b {count} 次" in line and d.get("t_zzfan_b") == count and (how == () or len(d) == 1), (line, d))
            check(f"{label}:講明不判紅、同時跑兩份會多列", "不判紅" in line and "同時跑兩份" in line, line)
            if how:
                r = _fan_run(runner, marks, *how, env_extra={"PATH": str(marks)})     # 那個資料夾裡沒有 git
                check("④找不到 git:照跑、照綠", r.returncode == 0 and "4 passed, 0 failed" in r.stdout, r.stdout[-300:] + r.stderr[-300:])
        finally:
            _sh.rmtree(box, ignore_errors=True)


def t_runner_default_fanout_red():
    """[S2] 預設切片時有一片紅 → rc1、印紅的測試名與留著的記錄檔路徑(路徑真的存在)。"""
    import re as _re, shutil as _sh
    box, runner, marks = _fan_box()
    try:
        r = _fan_run(runner, marks, mode="red", env_extra={"LUMOS_TEST_SHARDS": "2"})   # 2 片就驗得到,記憶體減半
        check("★前置★ 是預設切片跑的(兩個子程序)", len({m["pid"] for m in _fan_marks(marks).values()}) == 2, r.stdout[-300:])
        check("S2 有紅 → rc1、點名 t_zzfan_b", r.returncode == 1 and "t_zzfan_b" in r.stdout, r.stdout[-600:])
        logs = [Path(x) for x in _re.findall(r"(/\S+\.log)", r.stdout)]
        check("S2 印出留著的記錄檔路徑,檔案真的在", logs and all(x.is_file() for x in logs), (logs, r.stdout[-400:]))
        check("S2 留下的資料夾是 gctl-run- 開頭(超過一天由執行器的修剪收掉,不會一直累積)",
              logs and all(x.parent.name.startswith("gctl-run-") for x in logs), [str(x.parent) for x in logs])
        for x in logs:
            _sh.rmtree(x.parent, ignore_errors=True)
    finally:
        _sh.rmtree(box, ignore_errors=True)


def t_runner_default_fanout_shard_crash():
    """[S3] 有一片沒寫出機讀摘要就結束(假測試 os._exit)→ 那片算紅、講明第幾片當掉、rc1。"""
    import re as _re, shutil as _sh
    box, runner, marks = _fan_box()
    try:
        summ = box / "sum.json"
        r = _fan_run(runner, marks, "--json-summary", str(summ), mode="crash", env_extra={"LUMOS_TEST_SHARDS": "2"})
        mk = _fan_marks(marks)
        crashed = _fan_shard_of(mk["t_zzfan_c"]) if "t_zzfan_c" in mk else None
        check("★前置★ t_zzfan_c 在某一片的子程序裡跑到了", crashed is not None, (mk, r.stdout[-300:]))
        n = crashed.split("/")[0] if crashed else "?"
        check("S3 當掉的那片算紅、講明第幾片、rc1", r.returncode == 1 and f"第 {n} 片" in r.stdout and "沒寫出" in r.stdout, r.stdout[-600:])
        import json as _j
        d = _j.loads(summ.read_text(encoding="utf-8")) if summ.is_file() else {}
        check("S3 合併摘要記下沒過的是哪一片(只讀摘要的人不會讀成零紅)", d.get("bad_shards") == [int(n)] if n != "?" else False, d)
        for x in _re.findall(r"(/\S+\.log)", r.stdout):
            _sh.rmtree(Path(x).parent, ignore_errors=True)
    finally:
        _sh.rmtree(box, ignore_errors=True)


def t_runner_chat_full_suite_block():
    """[[Projects/對話裡不准跑全套測試_計劃]] S1、S2:對話裡(存下的 CLAUDECODE=1)不帶篩選條件就擋,帶關鍵字、--suite、--list 不擋;
    不在對話、推送前閘、切片子程序、逃生門理由合格都不擋;理由不合格照擋;擋下訊息不含逃生門變數名。
    判準來源是計劃預期值表;預期值是照表寫死的擋/不擋,不拿被測函式算。
    翻紅釘:拿掉「沒篩選條件」判斷 → 帶 -k 那幾格紅;拿掉推送前閘豁免 → S2 第二格紅;理由判法改成非空就過 → 「1」那格紅。"""
    import argparse as _a
    def ns(**kw):
        d = {"keyword": None, "suite": None, "list": False, "shard": None, "serial": False, "exitfirst": False, "ff": False}
        d.update(kw)
        return _a.Namespace(**d)
    chat = {"CLAUDECODE": "1"}
    def kind(args, snap):
        return _chat_full_suite_block(args, snap)[1]
    check("S1 對話裡無參數 → 擋", kind(ns(), chat) == "block")
    check("S1 只帶 --shard 1/4 → 擋", kind(ns(shard="1/4"), chat) == "block")
    check("S1 只帶 -x --ff → 擋", kind(ns(exitfirst=True, ff=True), chat) == "block")
    check("S1 帶 -k runner → 不擋", kind(ns(keyword="runner"), chat) is None)
    check("S1 帶 --suite docs → 不擋", kind(ns(suite="docs"), chat) is None)
    check("S1 帶 --list → 不擋", kind(ns(list=True), chat) is None)
    check("S1 -k t_ 照放(天花板 4)", kind(ns(keyword="t_"), chat) is None)
    check("S2 沒設 CLAUDECODE → 不擋", kind(ns(), {}) is None)
    check("S2 CLAUDECODE=0 → 不擋", kind(ns(), {"CLAUDECODE": "0"}) is None)
    check("S2 推送前閘 → 不擋", kind(ns(), {"CLAUDECODE": "1", "LUMOS_PUSH_ATTEMPT": "1"}) is None)
    check("S2 切片子程序 → 不擋", kind(ns(), {"CLAUDECODE": "1", "LUMOS_FANOUT_CHILD": "1"}) is None)
    check("S2 逃生門理由合格 → 放行",
          kind(ns(), {"CLAUDECODE": "1", "LUMOS_ALLOW_FULL_SUITE": "重現 CI 第三片紅燈要整套"}) == "allow")
    for bad in ("1", ".........."):
        msg, k = _chat_full_suite_block(ns(), {"CLAUDECODE": "1", "LUMOS_ALLOW_FULL_SUITE": bad})
        check(f"S2 逃生門理由 {bad!r} 不合格 → 照擋並講要寫理由", k == "block" and "理由" in (msg or ""), str(msg))
    msg, _k = _chat_full_suite_block(ns(), chat)
    check("S2 擋下訊息不含逃生門變數名、有 -k 指令", "LUMOS_ALLOW_FULL_SUITE" not in msg and "-k <關鍵字>" in msg, msg)


def t_runner_chat_env_probe():
    """執行器跑測試時 CLAUDECODE 一定已從環境拿掉([[Projects/對話裡不准跑全套測試_計劃]] 做 1;代碼審 r1 審查席 2):
    測試開的沙盒執行器不能繼承它,不然在對話裡跑任何開子執行器的測試都會被擋。這支對每一次執行都成立;
    t_runner_chat_full_suite_block_process 帶 CLAUDECODE=1 起子程序跑它,證明進入點真的拿掉了。翻紅釘:拿掉 main 的 pop → 紅。"""
    import os as _o
    check("執行器跑測試時環境裡沒有 CLAUDECODE", "CLAUDECODE" not in _o.environ, str(_o.environ.get("CLAUDECODE")))


def t_home_cache_append_line_rejects_loose_dir():
    """[[Projects/對話裡不准跑全套測試_計劃]] 做 7:_home_cache_append_line 對「已存在、同群組可寫」的最後一層目錄要拒寫(回 False、不寫檔);
    正常的私有目錄要寫得進去(反面)。守衛測試 t_private_dir_trust_shared_across_four_sites 只看字面,這支真跑行為(代碼審 r3 審查三 1)。
    兩道檢查重疊:逐層建目錄的 _mkdir_trusted_under_home 本身就拒同群組可寫的層,_trusted_private_dir 再驗一次;只拿掉一道照綠。
    翻紅釘:兩道的群組可寫判斷都拿掉 → ①紅。"""
    import os as _o, shutil, stat as _st, tempfile as _tf
    m = _load_lumos_inproc()
    real = _o.environ.get("HOME")
    root = Path(_tf.mkdtemp(prefix="gctl-hcal-"))
    try:
        _o.environ["HOME"] = str(root)
        loose = root / ".cache" / "lumos" / "full-suite-guard"
        loose.mkdir(parents=True)
        _o.chmod(root / ".cache", 0o700)
        _o.chmod(root / ".cache" / "lumos", 0o700)
        _o.chmod(loose, 0o770)
        check("★前置★ 最後一層真的同群組可寫", bool(_o.stat(loose).st_mode & _st.S_IWGRP), oct(_o.stat(loose).st_mode))
        ok = m._home_cache_append_line((".cache", "lumos", "full-suite-guard"), "events.jsonl", "x\n")
        check("① 同群組可寫的目錄 → 拒寫、不留檔", ok is False and not (loose / "events.jsonl").exists(), str(ok))
        _o.chmod(loose, 0o700)
        ok2 = m._home_cache_append_line((".cache", "lumos", "full-suite-guard"), "events.jsonl", "x\n")
        check("② 反面:私有目錄寫得進去", ok2 is True and (loose / "events.jsonl").read_text(encoding="utf-8") == "x\n", str(ok2))
    finally:
        if real is None:
            _o.environ.pop("HOME", None)
        else:
            _o.environ["HOME"] = real
        shutil.rmtree(root, ignore_errors=True)


def t_runner_chat_full_suite_block_process():
    """[[Projects/對話裡不准跑全套測試_計劃]] S3:從頭組環境(只給 PATH、CLAUDECODE=1、私有 HOME 與 TMPDIR)真的起執行器子程序,
    不帶參數 → rc 2、TMPDIR 沒有 gctl-run-(擋在隔離之前)、私有 HOME 的計數檔多一行 block;
    前置:同樣環境帶 -k 一支便宜的測試 → 不被擋(證明擋是不帶篩選條件造成的)。
    ★子程序的關鍵字刻意不選這兩支自己★:選到 _process 會遞迴開子程序。"""
    import json as _j, os as _o, shutil, subprocess as _sp, tempfile as _tf
    root = Path(_tf.mkdtemp(prefix="chatguard-"))
    home, tmp = root / "home", root / "tmp"
    home.mkdir()
    tmp.mkdir()
    env = {"PATH": _o.environ.get("PATH", ""), "HOME": str(home), "TMPDIR": str(tmp), "CLAUDECODE": "1"}
    me = str(Path(__file__).resolve())
    # ★第二道保險★(代碼審 r1 審查席 1):判斷被改壞時,不帶參數的子程序會真的跑全套、全套又包含這支 → 遞迴開子程序。
    # 開子程序前先確認判斷函式對這組環境真的會擋,不會擋就不開(判斷本身由 t_runner_chat_full_suite_block 驗)。
    import argparse as _a
    _ns = _a.Namespace(keyword=None, suite=None, list=False)
    if _chat_full_suite_block(_ns, _chat_env_snapshot(env))[1] != "block":
        check("★前置★ 判斷函式對不帶參數的對話環境會擋(不擋就不開子程序,免得遞迴跑全套)", False)
        shutil.rmtree(root, ignore_errors=True)
        return
    r = _sp.run([sys.executable, me], env=env, capture_output=True, text=True, timeout=60)
    check("S3 不帶參數 → rc 2 而且印擋下", r.returncode == 2 and "擋下" in r.stderr, (r.returncode, r.stderr[-300:]))
    check("S3 擋在隔離之前:TMPDIR 沒有 gctl-run-", not [p for p in tmp.iterdir() if p.name.startswith("gctl-run-")],
          str(list(tmp.iterdir())))
    log = home / ".cache" / "lumos" / "full-suite-guard" / "events.jsonl"
    rows = [_j.loads(x) for x in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []
    check("S3 私有 HOME 的計數檔多一行 block", len(rows) == 1 and rows[0].get("kind") == "block", str(rows))
    # ★計數不跟捷徑寫到別處★(代碼審 r2 審查席 2):~/.cache/lumos 換成指向別處的連結時,照樣擋下、但連結指到的地方不能多出檔
    home2, other = root / "home2", root / "別人的樹"
    home2.mkdir()
    other.mkdir()
    (home2 / ".cache").mkdir()
    (home2 / ".cache" / "lumos").symlink_to(other)
    r3 = _sp.run([sys.executable, me], env=dict(env, HOME=str(home2)), capture_output=True, text=True, timeout=60)
    check("S3 快取目錄是連結 → 照樣擋下、連結指到的地方沒有被寫", r3.returncode == 2 and not any(other.rglob("*")),
          (r3.returncode, [str(x) for x in other.rglob("*")]))
    r2 = _sp.run([sys.executable, me, "-k", "t_runner_chat_env_probe"], env=env, capture_output=True,
                 text=True, timeout=120)
    check("S3 前置:同樣環境帶 -k 不被擋,而且子程序跑測試時 CLAUDECODE 已從環境拿掉", r2.returncode == 0 and "擋下:在對話裡" not in r2.stderr,
          (r2.returncode, r2.stdout[-300:], r2.stderr[-300:]))
    shutil.rmtree(root, ignore_errors=True)


def t_prepush_red_hint_uses_k():
    """[[Projects/對話裡不准跑全套測試_計劃]] S4:推送前閘紅燈提示從 `✗ FAILED <測試名>` 行抓名字,逐支印 -k,不再印 --ff -x;
    抓不到測試名時不印 -k 指令、叫人看完整輸出。從掛鉤原文切出三個函式在 bash 裡真跑(不另抄一份)。
    翻紅釘:改回印 --ff -x → 第一、二格紅;抓名字改成抓所有 ✗ 行 → 斷言行被當名字、第一格紅。"""
    import re as _re, shutil, subprocess as _sp, tempfile as _tf
    hook = (Path(__file__).resolve().parent / "hooks" / "pre-push").read_text(encoding="utf-8")
    fns = "".join(m.group(0) for m in _re.finditer(r"(?ms)^pp_red_(?:names|hint|next)\(\) \{\n.*?\n\}\n", hook))
    check("★前置★ 掛鉤裡切得出三個函式", fns.count("() {") == 3, fns[:200])
    d = Path(_tf.mkdtemp(prefix="redhint-"))
    def run(log_text):
        log = d / "log.txt"
        log.write_text(log_text, encoding="utf-8")
        script = 'PY=python3.14\npp_q() { printf "%s" "$1"; }\n' + fns + f'pp_red_hint "{log}"\npp_red_next "{log}"\n'
        return _sp.run(["bash", "-c", script], capture_output=True, text=True, timeout=30).stdout
    out = run("  ✗ 某條斷言  詳情\n  ✗ FAILED t_x(1 條斷言)\n  ✗ FAILED t_y(2 條斷言)\n  ✗ FAILED t_x(1 條斷言)\n")
    check("S4 兩支紅 → 各一行 -k、不重複", out.count("-k t_x") == 2 and out.count("-k t_y") == 1, out)   # t_x:清單一行+下一步一行
    check("S4 不再印 --ff -x", "--ff" not in out, out)
    check("S4 斷言行不被當測試名", "-k 某條" not in out, out)
    out3 = run("".join(f"  ✗ FAILED t_n{i}(1 條斷言)\n" for i in range(12)))
    check("S4 超過 10 支 → 只列 10 行 -k、另印還有 2 支", out3.count("scripts/test_lumos.py -k t_n") == 11 and "還有 2 支" in out3, out3)   # 10 行清單 + 下一步一行
    out2 = run("  ✗ 某條斷言  詳情\n分片 3 沒寫出摘要\n")
    check("S4 抓不到測試名 → 不印 -k、叫人看完整輸出", "-k" not in out2 and "完整輸出" in out2, out2)
    shutil.rmtree(d, ignore_errors=True)


def t_runner_default_fanout_serial():
    """[S4] --serial、-x、片數 1、片數不是正整數、或帶 -k/--shard/--suite → 在本程序跑、不開子程序(所有假測試同一個程序編號、參數沒有被加 --shard)。"""
    import shutil as _sh
    box, runner, marks = _fan_box()
    try:
        cases = [("--serial", ("--serial",), {}), ("片數 1", (), {"LUMOS_TEST_SHARDS": "1"}),
                 ("片數 abc", (), {"LUMOS_TEST_SHARDS": "abc"}), ("片數 0", (), {"LUMOS_TEST_SHARDS": "0"}),
                 ("-k", ("-k", "t_zzfan_"), {}), ("--shard 1/1", ("--shard", "1/1"), {}),
                 ("帶子程序標記", (), {"LUMOS_FANOUT_CHILD": "1"}), ("-x(一紅就停要單一程序)", ("-x",), {})]
        for label, args, env in cases:
            r = _fan_run(runner, marks, *args, env_extra=env)
            mk = _fan_marks(marks)
            pids = {m["pid"] for m in mk.values()}
            argv_ok = all(m["argv"] == list(args) for m in mk.values())
            check(f"S4 {label}:四支都在同一個程序跑、參數原樣、rc0", len(mk) == 4 and len(pids) == 1 and argv_ok and r.returncode == 0,
                  (label, pids, [m["argv"] for m in mk.values()], r.returncode, r.stderr[-300:]))
        r = _fan_run(runner, marks, "--suite", "docs")
        check("S4 --suite:不開子程序(沒印切片那一行、假測試沒有在帶 --shard 的程序跑)",
              "全套切成" not in r.stdout and not any(_fan_shard_of(m) for m in _fan_marks(marks).values()), r.stdout[-300:])
    finally:
        _sh.rmtree(box, ignore_errors=True)


def t_runner_default_fanout_passthrough():
    """[S6] 預設切片帶 --seed、--keep-tmp、--ff → 每個子程序收到同樣的旗標;帶 --json-summary → 寫一份合併摘要。"""
    import json as _j, shutil as _sh
    box, runner, marks = _fan_box()
    try:
        summ = box / "sum.json"
        r = _fan_run(runner, marks, "--seed", "7", "--keep-tmp", "--ff", "--json-summary", str(summ), env_extra={"LUMOS_TEST_SHARDS": "2"})
        mk = _fan_marks(marks)
        check("★前置★ 是預設切片跑的(兩個子程序)", len({m["pid"] for m in mk.values()}) == 2, r.stdout[-300:])
        want = ["--seed", "7", "--keep-tmp", "--ff"]
        check("S6 每個子程序都收到 --seed 7、--keep-tmp、--ff",
              all(all(w in m["argv"] for w in want) and m["argv"][m["argv"].index("--seed") + 1] == "7" for m in mk.values()),
              [m["argv"] for m in mk.values()])
        d = _j.loads(summ.read_text(encoding="utf-8")) if summ.is_file() else {}
        check("S6 合併摘要:過 4、紅 0、shard 是 null", d.get("passed") == 4 and d.get("failed") == 0 and "shard" in d and d["shard"] is None, d)
        work = _fan_workdir(r.stdout)
        check("S6 帶 --keep-tmp → 各片輸出的暫存資料夾留著", work is not None and work.is_dir(), (work, r.stdout[:300]))
        if work is not None:
            _sh.rmtree(work, ignore_errors=True)
    finally:
        _sh.rmtree(box, ignore_errors=True)


def t_runner_default_fanout_skip_total():
    """[S7] 來源 repo、非 Windows:各片跳過都不超過上限(上限 1、每片 1 支),加總 4 支超過 → 判紅並印加總。"""
    import shutil as _sh
    if sys.platform == "win32":
        raise _SrcOnly("Windows 不判跳過基準線,這段沒驗到")
    box, runner, marks = _fan_box()
    try:
        (box / "skills" / "lumos-project-notes").mkdir(parents=True)
        r = _fan_run(runner, marks, mode="skip", env_extra={"LUMOSEXPECTED_SKIP_MAX": "1"})
        # 失敗說明只附相關那幾行:沙盒輸出裡有「N skipped」字樣,整段貼出來會讓讀結果的工具(規格閘)誤判這支被跳過
        rel = [ln for ln in r.stdout.splitlines() if "加總" in ln or "比預期上限" in ln]
        check("★前置★ 是預設切片跑的(四個子程序)", len({m["pid"] for m in _fan_marks(marks).values()}) == 4, len(_fan_marks(marks)))
        check("★前置★ 各片各跳 1 支,沒有一片自己超過上限", not [ln for ln in rel if "加總" not in ln], rel)
        check("S7 加總 4 支超過上限 1 → rc 非 0、印加總", r.returncode != 0 and any("加總" in ln and "4" in ln for ln in rel), (r.returncode, rel))
        check("S7 只有跳過超量時不印空的「沒過的片」清單", "沒過的片" not in r.stdout, r.stdout[-400:])
        check("S7 加總那行點名被跳過的是哪幾支", any("加總" in ln and "t_zzfan_a" in ln and "t_zzfan_d" in ln for ln in rel), rel)
    finally:
        _sh.rmtree(box, ignore_errors=True)


def t_runner_default_fanout_interrupt():
    """[S8] 預設切片跑到一半母程序收到中斷(Ctrl-C 的 SIGINT、kill 預設的 SIGTERM、關終端機的 SIGHUP)→ 各片與它們開的
    子程序整組收掉、不留孤兒(孫程序忽略 TERM、領頭先死也要收到),母程序回 128+訊號編號(130、143、129,同推送前閘)。"""
    import os as _os, signal as _sig
    if not hasattr(_os, "setpgid"):
        raise _SrcOnly("沒有行程群組的平台,這段沒驗到")
    for sig, rc in ((_sig.SIGINT, 130), (_sig.SIGTERM, 143), (_sig.SIGHUP, 129)):
        _fan_interrupt_case(sig, rc)


def _fan_alive(pid):
    import os as _os
    try:
        _os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _fan_wait_gone(pids, secs=10):
    """等這些程序都結束,回還活著的;結束了但還沒被收屍的(殭屍)也算結束——孫程序的母親被 KILL 後由 init 收。"""
    import time as _tm
    end = _tm.time() + secs
    left = [x for x in pids if x]
    while left and _tm.time() < end:
        left = [x for x in left if _fan_alive(x) and not _fan_zombie(x)]
        if left:
            _tm.sleep(0.1)
    return left


def _fan_zombie(pid):
    import subprocess as _sp
    r = _sp.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True)
    return r.stdout.strip().startswith("Z")


def _fan_reap(pids):
    """測試自己收尾:不管斷言過沒過,把還活著的片與孫程序整組 KILL 掉,紅了也不留孤兒。"""
    import os as _os, signal as _sig
    for x in [y for y in pids if y]:
        for f in (lambda q: _os.killpg(q, _sig.SIGKILL), lambda q: _os.kill(q, _sig.SIGKILL)):
            try:
                f(x)
            except OSError:
                pass


def _fan_interrupt_case(sig, want_rc):
    import shutil as _sh, subprocess as _sp, time as _tm
    box, runner, marks = _fan_box()
    mk = {}
    try:
        env = {k: v for k, v in _os_mod.environ.items() if k not in ("LUMOS_TEST_SHARDS", "LUMOS_FANOUT_CHILD")}
        env.update(ZZFAN_DIR=str(marks), ZZFAN_MODE="sleep", LUMOS_TEST_SHARDS="2")   # 2 片就驗得到,記憶體減半
        # 推送前閘與 CI 在背景(&)起測試,背景程序的 SIGINT 是忽略的、會一路繼承;這裡把它裝回預設,
        # 不然母程序收不到 Ctrl-C([[Systems/bound-tests-gate]] 同一個坑,代碼審 r1)
        p = _sp.Popen([sys.executable, str(runner)], stdout=_sp.PIPE, stderr=_sp.PIPE, text=True, env=env,
                      preexec_fn=_ppc_sigint_default)
        end = _tm.time() + 120
        while _tm.time() < end and len(list(marks.glob("*.json"))) < 2 and p.poll() is None:   # 母程序先死了就不空等
            _tm.sleep(0.2)
        _tm.sleep(0.5)
        mk = _fan_marks(marks)
        check(f"★前置★ {sig.name}:兩片都開跑了、各開了一個忽略 TERM 的孫程序", len({m["pid"] for m in mk.values()}) == 2
              and all(m.get("gpid") for m in mk.values()), sorted(mk))
        p.send_signal(sig)
        try:
            p.communicate(timeout=60)
        except _sp.TimeoutExpired:
            p.kill()
            p.communicate()
        left = _fan_wait_gone([m["pid"] for m in mk.values()] + [m.get("gpid") for m in mk.values()])
        check(f"S8 母程序收到 {sig.name} 後各片與孫程序都收掉了、回 {want_rc}", not left and p.returncode == want_rc, (left, p.returncode))
    finally:
        _fan_reap([m["pid"] for m in mk.values()] + [m.get("gpid") for m in mk.values()])
        _sh.rmtree(box, ignore_errors=True)


def t_runner_default_fanout_spawn_error():
    """[S11] 開片開到一半出錯(第 3 片開不出來:檔案描述子用完)→ 母程序把已開的片整組收掉再讓錯誤浮出,不留孤兒。
    同一個程序裡呼叫預設切片的主函式,只把「開子程序」換成假的:前兩次開只會睡覺的無害程序(不開真的測試片),
    第三次丟 EMFILE;被測程式本身不加測試專用開關。"""
    import argparse as _ap, contextlib as _cl, errno as _er, io as _io, os as _os, signal as _sig, subprocess as _sp, shutil as _sh
    from unittest import mock as _mock
    if not hasattr(_os, "setpgid"):
        raise _SrcOnly("沒有行程群組的平台,這段沒驗到")
    real, made, seen, real_kill = _sp.Popen, [], [], _fanout_kill

    def fake(cmd, **kw):
        if len(made) >= 2:
            raise OSError(_er.EMFILE, "Too many open files")
        q = real([sys.executable, "-c", "import time; time.sleep(60)"], start_new_session=True,
                 stdout=_sp.DEVNULL, stderr=_sp.DEVNULL, stdin=_sp.DEVNULL)
        made.append(q)
        return q

    def spy(ps):
        seen.append(_sig.getsignal(_sig.SIGTERM))
        real_kill(ps)
    err, work, buf = "", None, _io.StringIO()
    try:
        with _mock.patch.object(_sp, "Popen", fake), _mock.patch.object(sys.modules[__name__], "_fanout_kill", spy), \
                _mock.patch.dict(_os.environ, {"LUMOS_TEST_SHARDS": "4"}), _cl.redirect_stdout(buf):
            try:
                _fanout_main(_ap.Namespace(seed=None, keep_tmp=False, ff=False, json_summary=None))
            except OSError as e:
                err = str(e)
        work = _fan_workdir(buf.getvalue())
        check("★前置★ 真的開了兩片、第三片開不出來", len(made) == 2 and "Too many open files" in err, (len(made), err))
        left = _fan_wait_gone([q.pid for q in made])
        check("S11 開片途中出錯 → 錯誤浮出、已開的兩片都收掉了", not left and all(q.poll() is not None for q in made), (left, err))
        check("S11 出錯收尾時 TERM 已先忽略(收片途中再來的訊號打不斷)", seen == [_sig.SIG_IGN], seen)
    finally:
        _fan_reap([q.pid for q in made])
        for q in made:
            try:
                q.wait(timeout=5)
            except _sp.TimeoutExpired:
                pass
        if work is not None:
            _sh.rmtree(work, ignore_errors=True)


def t_runner_fanout_signal_handling():
    """[S8] 本體 _runner_fanout_signal_handling_body 會對自己送 SIGTERM(③④),放進另開的 Python 跑(_run_body_in_child;代碼審 code-選擇點變異平行 r2 U2 的整族掃):
    訊號處理沒接上時被殺的是那個子程序、這裡變成一條紅斷言,不會連測試程序自己一起被殺。條款見本體說明。"""
    _run_body_in_child("_runner_fanout_signal_handling_body")


def _runner_fanout_signal_handling_body():
    """[S8] 預設切片的訊號處理,同一個程序裡直接呼叫(不開測試片):
    ① 原本就忽略的訊號(nohup 忽略 HUP)照舊忽略、不接;沒忽略的才接 ② 開始收片後 INT、TERM、HUP 都先忽略,收尾後還原
    ③ 開片與記下程序之間收到 TERM,剛開的那片照樣在清單裡(訊號等記好了才處理)
    ④ 主函式開片時收到 TERM → 收片當下三個訊號已先忽略、回 143、還原。"""
    import argparse as _ap, contextlib as _cl, io as _io, signal as _sig, subprocess as _sp, shutil as _sh
    from unittest import mock as _mock
    if not hasattr(_sig, "SIGHUP"):
        raise _SrcOnly("沒有 SIGHUP 的平台,這段沒驗到")
    keep = {x: _sig.getsignal(x) for x in (_sig.SIGINT, _sig.SIGTERM, _sig.SIGHUP)}
    real, made, seen, real_kill = _sp.Popen, [], [], _fanout_kill
    work = Path(tempfile.mkdtemp(prefix="gctl-fansig-"))

    def fake(cmd, **kw):   # 開一個只會睡覺的無害程序,開好之後馬上對自己送 TERM(落在「開好」與「記下」之間)
        q = real([sys.executable, "-c", "import time; time.sleep(60)"], start_new_session=True,
                 stdout=_sp.DEVNULL, stderr=_sp.DEVNULL, stdin=_sp.DEVNULL)
        made.append(q)
        _os_mod.kill(_os_mod.getpid(), _sig.SIGTERM)
        return q

    def spy(ps):
        seen.append((_sig.getsignal(_sig.SIGTERM), _sig.getsignal(_sig.SIGINT)))
        real_kill(ps)
    try:
        _sig.signal(_sig.SIGHUP, _sig.SIG_IGN)
        _sig.signal(_sig.SIGTERM, _sig.SIG_DFL)
        st = _fanout_trap()
        check("S8 原本忽略的 HUP(nohup)照舊忽略", _sig.getsignal(_sig.SIGHUP) == _sig.SIG_IGN, _sig.getsignal(_sig.SIGHUP))
        check("★對照★ 原本沒忽略的 TERM 有接", callable(_sig.getsignal(_sig.SIGTERM)), _sig.getsignal(_sig.SIGTERM))
        _fanout_hush(st)
        check("S8 開始收片後 INT、TERM 都先忽略(第二個訊號不打斷收尾)",
              _sig.getsignal(_sig.SIGINT) == _sig.SIG_IGN and _sig.getsignal(_sig.SIGTERM) == _sig.SIG_IGN,
              (_sig.getsignal(_sig.SIGINT), _sig.getsignal(_sig.SIGTERM)))
        _fanout_untrap(st)
        check("S8 收尾後還原成原本的處理", _sig.getsignal(_sig.SIGINT) == keep[_sig.SIGINT] and _sig.getsignal(_sig.SIGTERM) == _sig.SIG_DFL
              and _sig.getsignal(_sig.SIGHUP) == _sig.SIG_IGN, (_sig.getsignal(_sig.SIGINT), _sig.getsignal(_sig.SIGTERM)))
        # ③
        st, procs, hit = _fanout_trap(), [], False
        with _mock.patch.object(_sp, "Popen", fake):
            try:
                _fanout_spawn(procs, 1, work, [])
            except KeyboardInterrupt:
                hit = True
            finally:
                _fanout_untrap(st)
        check("★前置★ TERM 真的收到、走了中斷", hit and len(made) == 1, (hit, len(made)))
        check("S8 開片與記下之間收到 TERM → 剛開的那片已在清單裡,收得到", len(procs) == 1 and procs[0][1] is made[0], len(procs))
        for _i, _p, log, _t0 in procs:
            log.close()
        # ④
        with _mock.patch.object(_sp, "Popen", fake), _mock.patch.object(sys.modules[__name__], "_fanout_kill", spy), \
                _mock.patch.dict(_os_mod.environ, {"LUMOS_TEST_SHARDS": "2"}), \
                _cl.redirect_stdout(_io.StringIO()), _cl.redirect_stderr(_io.StringIO()):
            rc = _fanout_main(_ap.Namespace(seed=None, keep_tmp=False, ff=False, json_summary=None))
        check("S8 中斷收尾時 INT、TERM 已先忽略(收片途中再來的訊號打不斷)、回 143",
              rc == 143 and seen == [(_sig.SIG_IGN, _sig.SIG_IGN)], (rc, seen))
        check("S8 收尾後 TERM 還原成原本的處理", _sig.getsignal(_sig.SIGTERM) == _sig.SIG_DFL, _sig.getsignal(_sig.SIGTERM))
        check("S8 收尾後那一片已經收掉", not _fan_wait_gone([made[-1].pid]), made[-1].pid)
    finally:
        for x, h in keep.items():
            _sig.signal(x, h)
        _fan_reap([q.pid for q in made])
        for q in made:
            try:
                q.wait(timeout=5)
            except _sp.TimeoutExpired:
                pass
        _sh.rmtree(work, ignore_errors=True)


def t_runner_fanout_spawn_mask():
    """[S8] 開片時擋住的訊號不會跟著傳給子程序:照 _fanout_spawn 給的參數真的開一個子程序(只把指令換成「印出自己被擋住的訊號」,
    不開測試片),子程序起來時沒有任何訊號被擋;開完母程序的遮罩回到原樣(代碼審 std r2:拿掉子程序開頭還原遮罩那行,各片收不到中斷)。"""
    import signal as _sig, subprocess as _sp, shutil as _sh
    from unittest import mock as _mock
    if not hasattr(_sig, "pthread_sigmask"):
        raise _SrcOnly("沒有 pthread_sigmask 的平台,開片不擋訊號,這段沒驗到")
    real, made = _sp.Popen, []
    work = Path(tempfile.mkdtemp(prefix="gctl-fanmask-"))
    before = _sig.pthread_sigmask(_sig.SIG_BLOCK, [])

    def show_mask(cmd, **kw):
        q = real([sys.executable, "-c", "import signal; print(sorted(int(s) for s in signal.pthread_sigmask(signal.SIG_BLOCK, [])))"], **kw)
        made.append(q)
        return q
    procs = []
    try:
        with _mock.patch.object(_sp, "Popen", show_mask):
            _fanout_spawn(procs, 1, work, [])
        procs[0][1].wait(timeout=30)
        procs[0][2].close()
        got = (work / "shard1.log").read_text(encoding="utf-8").strip()
        check("★前置★ 子程序真的開起來、印出了遮罩", procs and got.startswith("["), got)
        check("S8 開片時擋住的訊號不會傳給子程序(子程序起來時沒有任何訊號被擋)", got == "[]", got)
        check("S8 開完片母程序的遮罩回到原樣", _sig.pthread_sigmask(_sig.SIG_BLOCK, []) == before, _sig.pthread_sigmask(_sig.SIG_BLOCK, []))
    finally:
        _fan_reap([q.pid for q in made])
        for q in made:
            try:
                q.wait(timeout=5)
            except _sp.TimeoutExpired:
                pass
        _sh.rmtree(work, ignore_errors=True)


def t_runner_fanout_shards_parse():
    """[S4] 片數判法跟推送前閘一樣(沒設或空字串 4;只認半形數字組成的正整數,前後空白、全形、上標、0 都當 1),上限 16;
    同一個程序裡直接呼叫判斷函式驗,不開子程序。"""
    import os as _os
    old = _os.environ.get("LUMOS_TEST_SHARDS")
    try:
        for v, want in ((None, 4), ("", 4), ("4", 4), ("2", 2), ("1", 1), (" 4 ", 1), ("４", 1), ("²", 1), ("①", 1),
                        ("abc", 1), ("0", 1), ("-3", 1), ("16", 16), ("64", 16)):
            if v is None:
                _os.environ.pop("LUMOS_TEST_SHARDS", None)
            else:
                _os.environ["LUMOS_TEST_SHARDS"] = v
            try:
                got = _fanout_shards()
            except Exception as e:   # 崩潰本身就是要抓的錯
                got = f"{e.__class__.__name__}"
            check(f"S4 片數 {v!r} → {want}", got == want, got)
    finally:
        if old is None:
            _os.environ.pop("LUMOS_TEST_SHARDS", None)
        else:
            _os.environ["LUMOS_TEST_SHARDS"] = old


def t_runner_fanout_bad_summary_counts_red():
    """[S3] 各片的機讀摘要形狀不對也當紅:同一個程序裡直接餵假的片結果給等待與加總函式(不開子程序)。
    判準來源:計劃〈做法〉3「沒寫出摘要的片算紅」;摘要不是物件、數字欄是布林,都等於沒有可信的摘要。"""
    import io as _io, shutil as _sh

    class _Done:
        returncode = 0

        def poll(self):
            return 0

    work = Path(tempfile.mkdtemp(prefix="gctl-fansum-"))
    try:
        (work / "shard1.json").write_text("[]", encoding="utf-8")
        (work / "shard2.json").write_text('{"passed": 3, "failed": 0, "skipped": 0}', encoding="utf-8")
        import contextlib as _cl
        with _cl.redirect_stdout(_io.StringIO()):
            res = _fanout_wait([(1, _Done(), _io.BytesIO(), 0.0), (2, _Done(), _io.BytesIO(), 0.0)], work, 2)
        check("S3 摘要是陣列不是物件 → 當成沒有摘要", res[1][1] is None, res[1])
        _tot, bad = _fanout_total(res, 2)
        check("S3 摘要形狀不對的那片算沒過,另一片照算", bad == [1] and _tot["passed"] == 3, (bad, _tot))
        tot, bad = _fanout_total({1: (0, {"passed": True, "failed": True, "skipped": True}), 2: (0, {"passed": 2, "failed": 0, "skipped": 0})}, 2)
        check("數字欄是布林不算數(True 不能當 1 加進總數)", (tot["passed"], tot["failed"], tot["skipped"]) == (2, 0, 0), tot)
    finally:
        _sh.rmtree(work, ignore_errors=True)


def t_runner_fanout_child_never_fans_out():
    """[S10] 帶子程序標記時,就算參數判斷說要切(沒帶任何條件、片數 4),也不切——同一個程序裡直接呼叫判斷函式驗,
    不用真程序驗(真程序驗這道,改壞它就是程序炸彈)。對照:拿掉標記同樣的參數會切。"""
    import argparse as _ap, os as _os
    a = _ap.Namespace(keyword=None, shard=None, suite=None, list=False, serial=False, exitfirst=False)
    old = {k: _os.environ.get(k) for k in ("LUMOS_FANOUT_CHILD", "LUMOS_TEST_SHARDS")}
    try:
        _os.environ.pop("LUMOS_TEST_SHARDS", None)
        _os.environ.pop("LUMOS_FANOUT_CHILD", None)
        check("★對照★ 沒帶標記、沒帶條件 → 要切", _fanout_wanted(a) is True)
        _os.environ["LUMOS_FANOUT_CHILD"] = "1"
        check("S10 帶子程序標記 → 不切", _fanout_wanted(a) is False)
        import inspect as _i
        src = _i.getsource(_fanout_wanted)
        check("S10 判斷函式先看標記再看參數(標記那道在參數判斷之前)",
              "os.environ.get(_FANOUT_CHILD_ENV)" in src and src.index("os.environ.get(_FANOUT_CHILD_ENV)") < src.index("args.keyword"), src[-300:])
    finally:
        for k, v in old.items():
            if v is None:
                _os.environ.pop(k, None)
            else:
                _os.environ[k] = v


def t_runner_default_fanout_docs():
    """[S9] --help 與本 repo CLAUDE.md 的測試子集那節寫明:不帶參數是切片跑全套、--serial 單一程序。"""
    import subprocess as _sp
    r = _sp.run([sys.executable, str(Path(__file__).resolve()), "--help"], capture_output=True, text=True, timeout=60)
    check("S9 --help 講預設切片與 --serial", r.returncode == 0 and "--serial" in r.stdout and "切成" in r.stdout, r.stdout[:600])
    md = (Path(__file__).resolve().parent.parent / "CLAUDE.md").read_text(encoding="utf-8")
    sec = md[md.find("## 本 repo 的測試子集怎麼跑"):]
    sec = sec[:sec.find("\n## ", 3)] if "\n## " in sec[3:] else sec
    check("S9 CLAUDE.md 測試那節講預設切片與 --serial", "--serial" in sec and "切成" in sec, sec[:400])


def t_runner_shard_by_duration():
    """[推送與CI提速 S1、S2]有耗時表就照耗時分(由大到小丟給總權重最小的一份);沒表照名字輪流分;表壞了每一份都擋。"""
    import subprocess as _sp, json as _j, shutil as _sh, statistics as _st
    # ① 分法本身:照權重由大到小、丟給總權重最小的一份,聯集等於全部、不重複
    names = [f"t_{i:03d}" for i in range(40)]
    table = {n: (30.0 if i % 4 == 0 and i < 16 else 1.0) for i, n in enumerate(names)}   # 四支 30 秒照名字輪流分會落在同一份
    buckets = _shard_by_duration(names, table, 4)
    flat = [n for b in buckets for n in b]
    check("耗時分片:聯集等於全部、不重複", sorted(flat) == sorted(names) and len(flat) == len(set(flat)), (len(flat), len(set(flat))))
    check("耗時分片:四支 30 秒的各落一份(由大到小丟給最輕的)", [sum(1 for n in b if table[n] == 30.0) for b in buckets] == [1, 1, 1, 1], buckets)
    loads = [sum(max(table[n], 0.05) for n in b) for b in buckets]
    rr = [[n for k, n in enumerate(names) if k % 4 == j] for j in range(4)]
    rr_loads = [sum(table[n] for n in b) for b in rr]
    check("★前置★ 現場成立:照名字輪流分在這組資料下確實不平均", max(rr_loads) - min(rr_loads) > 50, rr_loads)
    check("耗時分片:各份總權重比照名字輪流分時更接近", max(loads) - min(loads) < max(rr_loads) - min(rr_loads), (loads, rr_loads))
    # ② 權重下限與平手比支數:一堆 0 秒的測試不能全擠進同一份(r1 邊界失效席 F4)
    zeros = {n: (0.0 if i else 5.0) for i, n in enumerate(names)}   # 一支 5 秒、其餘 0 秒
    zb = _shard_by_duration(names, zeros, 4)
    holders = [b for b in zb if any(zeros[n] == 0.0 for n in b)]
    check("耗時分片:0 秒的測試不會全擠進同一份(有下限、平手比支數)", len(holders) >= 3, [len(b) for b in zb])
    # ③ 表裡沒有的用全表中位數
    part = {n: table[n] for n in names[:20]}
    med = _st.median(part.values())
    b2 = _shard_by_duration(names, part, 4)
    check("耗時分片:表裡沒有的測試也分得到(用中位數)", sorted(n for b in b2 for n in b) == sorted(names) and med > 0, med)
    # ④ 確定性:同一份表、同一份清單,兩次算出來一模一樣
    check("耗時分片:同輸入同結果(各份獨立算也一致)", _shard_by_duration(names, table, 4) == buckets, "")
    # ⑤ 每條規則各一組小輸入,拿掉那條規則結果就會變(代碼審 r1 合約圖譜席:原本四條規則拿掉任一條測試照綠)。
    #    輸入是照「拿掉該條規則會不會改結果」搜出來的;期望值照 docstring 的規則手算得到
    rules = (
        ("權重下限 0.05", ["t_g", "t_f", "t_e", "t_d", "t_c", "t_b", "t_a"], 2,
         {"t_a": 0.5, "t_b": 0.5, "t_c": 0.0, "t_d": 2.0, "t_e": 0.0, "t_f": 1.0, "t_g": 2.0},
         [["t_d", "t_f", "t_c"], ["t_g", "t_a", "t_b", "t_e"]]),
        ("表裡沒有的用全表中位數", ["t_g", "t_f", "t_e", "t_d", "t_c", "t_b", "t_a"], 2,
         {"t_b": 0.25, "t_d": 2.0, "t_e": 1.0, "t_g": 0.5},
         [["t_d", "t_f", "t_b"], ["t_e", "t_a", "t_c", "t_g"]]),
        ("權重下限是 0.05(改成 0.04 結果就變)", ["t_a", "t_b", "t_c", "t_d", "t_e"], 2,
         {"t_a": 0.1, "t_b": 0.0, "t_c": 0.0, "t_d": 0.15, "t_e": 0.0},
         [["t_d", "t_c"], ["t_a", "t_b", "t_e"]]),
        ("權重下限是 0.05(改成 0.06 結果就變)", ["t_a", "t_b", "t_c", "t_d", "t_e", "t_f", "t_g"], 3,
         {"t_a": 0.0, "t_b": 0.045, "t_c": 0.0, "t_d": 0.15, "t_e": 0.045, "t_f": 0.055, "t_g": 0.1},
         [["t_d", "t_e"], ["t_g", "t_b"], ["t_f", "t_a", "t_c"]]),
        ("中位數取全表(含這次清單外的舊條目),不是只算清單裡的", ["t_a", "t_b", "t_c", "t_d", "t_e"], 2,
         {"t_a": 0.5, "t_c": 2.0, "t_d": 0.5, "t_e": 2.0, "t_gone": 9.0, "t_gone2": 9.0},
         [["t_b", "t_e"], ["t_c", "t_a", "t_d"]]),
        ("同權重照名字排(跟傳入順序無關)", ["t_d", "t_c", "t_b", "t_a"], 2,
         {"t_a": 1.0, "t_b": 1.0, "t_c": 0.25, "t_d": 0.0},
         [["t_a", "t_c"], ["t_b", "t_d"]]),
        ("同總權重取支數少的", ["t_a", "t_b", "t_c", "t_d", "t_e", "t_f", "t_g", "t_h", "t_i"], 2,
         {"t_a": 0.0, "t_b": 0.7, "t_c": 0.7, "t_d": 1.0, "t_e": 1.0, "t_f": 0.3, "t_g": 0.0, "t_h": 1.0, "t_i": 0.1},
         [["t_d", "t_h", "t_f", "t_i", "t_g"], ["t_e", "t_b", "t_c", "t_a"]]),
    )
    for label, nm, n, tb, want in rules:
        check("耗時分片規則:%s" % label, _shard_by_duration(nm, tb, n) == want, _shard_by_duration(nm, tb, n))
    # ⑥ 份數遠多於測試數:只回傳測試數那麼多份(多出來的編號就是空片),不照份數配置
    #    (代碼審 r1 邊界輸入席:比較次數隨份數長;r2 四席:配置也隨份數長,1/100000000 要 7.7GB)
    t0 = _cpu_now()
    huge = _shard_by_duration(names, table, 10 ** 7)
    took = _cpu_now() - t0
    check("耗時分片:份數一千萬時只回傳測試數那麼多份、每支各一份", len(huge) == len(names) and sorted(n for b in huge for n in b) == sorted(names)
          and all(len(b) == 1 for b in huge), len(huge))
    check("耗時分片:份數一千萬也在 0.5 秒內算完(照份數配置要一秒多、近 1GB)", took < 0.5, took)
    # ⑦ 整支執行器:沒表照名字輪流分;表格式不對每一份都 rc2;有表時印表雜湊與總支數
    base = Path(tempfile.mkdtemp(prefix="gctl-durshard-"))
    try:
        (base / "scripts").mkdir()
        (base / "governance").mkdir()
        runner = base / "scripts" / "test_lumos.py"
        runner.write_text(_suite_text(), encoding="utf-8")
        _sh.copy(GRAPHCTL, base / "scripts" / "lumos")   # 讀表規則在主程式,執行器載入它來用
        def run(*a):
            return _sp.run([sys.executable, str(runner), *a], capture_output=True, text=True, timeout=180)
        r = run("--shard", "1/3", "--list")
        check("沒有耗時表:照名字輪流分並說明", r.returncode == 0 and "沒有耗時表" in (r.stdout + r.stderr), (r.returncode, r.stderr[-200:]))
        rr_all = sorted(k for k in globals() if k.startswith("t_"))
        rr_got = [[l for l in run("--shard", f"{i}/3", "--list").stdout.splitlines() if l.startswith("t_")] for i in (1, 2, 3)]
        check("沒有耗時表:第 i 份恰好是排序後第 i、i+3、i+6… 支", rr_got == [[n for k, n in enumerate(rr_all) if k % 3 == j] for j in range(3)],
              [len(b) for b in rr_got])
        tbl = base / "governance" / "test-durations.json"
        # 各種壞表在行程內直接驗讀表那一支(r2 通才席:原本每種壞表起三個子行程,整支 59 秒、只剩 3 倍逾時餘裕)
        read = _load_lumos_inproc()._read_durations_table
        for label, bad in (("不是 JSON", "{nope"), ("不是物件", "[]"), ("tests 是空的", '{"version": 1, "tests": {}}'),
                           ("秒數是字串", '{"version": 1, "tests": {"t_x": "1"}}'), ("秒數是負數", '{"version": 1, "tests": {"t_x": -1}}'),
                           ("秒數是 NaN", '{"version": 1, "tests": {"t_x": NaN}}'), ("tests 不是物件", '{"version": 1, "tests": []}'),
                           ("秒數是布林", '{"version": 1, "tests": {"t_x": true}}'),
                           ("秒數是 Infinity", '{"version": 1, "tests": {"t_x": Infinity}}'),
                           ("秒數是轉不成浮點的超大整數", '{"version": 1, "tests": {"t_x": 1%s}}' % ("0" * 400)),
                           ("巢狀過深", "[" * 1000000 + "]" * 1000000)):
            tbl.write_text(bad, encoding="utf-8")
            try:
                read(tbl)
                why = None
            except ValueError as e:
                why = str(e)
            check("耗時表%s:讀表擋下並說明" % label, bool(why), why)
        tbl.unlink()
        tbl.mkdir()
        try:
            read(tbl)
            why = None
        except ValueError as e:
            why = str(e)
        check("耗時表位置是資料夾:當成壞表擋下,不當成沒有表(r2 邊界輸入席)", why == "不是一般檔", why)
        tbl.rmdir()
        tbl.symlink_to(base / "nowhere.json")
        try:
            read(tbl)
            why = None
        except ValueError as e:
            why = str(e)
        check("耗時表是斷掉的符號連結:當成壞表擋下", why == "不是一般檔", why)
        tbl.unlink()
        # 子行程:各份對同一張壞表得出同一結論(rc2),不各自退回輪流分
        for label, make in (("不是 JSON", lambda: tbl.write_text("{nope", encoding="utf-8")), ("位置是資料夾", tbl.mkdir)):
            make()
            rcs = [run("--shard", f"{i}/3", "--list").returncode for i in (1, 2, 3)]
            check("耗時表%s:每一份都 rc2 擋下(不各自退回)" % label, rcs == [2, 2, 2], rcs)
            tbl.rmdir() if tbl.is_dir() else tbl.unlink()
        tbl.write_text("{nope", encoding="utf-8")
        # 純文件推送也是分片跑文件子集(CI 與推送前掛鉤都是):表壞了那時就擋,不會等到下一次全套(r1 正確性席)
        r = run("--shard", "1/3", "--suite", "docs", "--list")
        check("耗時表壞了:分片跑文件子集也 rc2 擋下", r.returncode == 2 and "耗時表" in r.stderr, (r.returncode, r.stderr[-200:]))
        tbl.write_text(_j.dumps({"version": 1, "tests": {"t_runner_shard_by_duration": 9.0}}), encoding="utf-8")
        outs = [run("--shard", f"{i}/3", "--list") for i in (1, 2, 3)]
        got = [l for o in outs for l in o.stdout.splitlines() if l.startswith("t_")]
        allnames = sorted(k for k in globals() if k.startswith("t_"))
        check("有耗時表:三份聯集等於全部、不重複", sorted(got) == allnames and len(got) == len(set(got)), (len(got), len(allnames)))
        heads = {l.split("耗時表", 1)[1].split(",", 1)[0].strip() for o in outs for l in (o.stdout + o.stderr).splitlines() if "分法:耗時表" in l}
        import hashlib as _hl
        check("有耗時表:每一份印的是表的 SHA-256 前 8 碼", heads == {_hl.sha256(tbl.read_bytes()).hexdigest()[:8]}, heads)
        totals = {l.split("共 ", 1)[1].split(" 支", 1)[0] for o in outs for l in o.stdout.splitlines() if "分法:耗時表" in l}
        check("有耗時表:每一份印總支數", totals == {str(len(allnames))}, totals)
        big = len(allnames) + 1
        r = run("--shard", f"{big}/{big}")
        check("有耗時表時片數比測試多:空片照舊擋 rc1", r.returncode == 1 and "一支測試都沒分到" in r.stderr, (r.returncode, r.stderr[-200:]))
    finally:
        _sh.rmtree(base, ignore_errors=True)
    print("  ✓ t_runner_shard_by_duration")


def t_test_durations_refresh():
    """[推送與CI提速 S3、S5]執行器記下各支實測秒數(過、紅、逾時、例外都記,跳過的不記,只在來源 repo 寫);
    `lumos test-durations refresh` 取每支最新一筆合進耗時表、沒跑到的保留舊值、讀完刪 run 檔;
    舊表讀不懂就擋、不覆蓋;兩邊的秒數規則與表路徑同一份;只改耗時表的提交算簿記、推送判成文件改動。"""
    import subprocess as _sp, json as _j, os as _os, time as _tm, shutil as _sh
    base = Path(tempfile.mkdtemp(prefix="gctl-durref-"))
    try:
        def git(*a):
            return _sp.run(["git", "-C", str(base), *a], capture_output=True, text=True, check=True)
        git("init", "-q")
        git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "init")
        def lumos(*a):
            return _sp.run([sys.executable, GRAPHCTL, *a], capture_output=True, text=True, timeout=120, cwd=str(base))
        r = lumos("test-durations", "refresh", "--repo", str(base))
        check("沒有 run 檔 → rc2 說明要先跑測試", r.returncode == 2 and "test-durations-run" in r.stderr, (r.returncode, r.stderr[-200:]))
        gov, lum = base / "governance", base / ".lumos"
        gov.mkdir()
        lum.mkdir()
        tbl = gov / "test-durations.json"
        # 舊表開頭帶 BOM:執行器讀得進,刷新也要讀得進、不清空(r1 邊界輸入席)
        tbl.write_bytes(b"\xef\xbb\xbf" + _j.dumps({"version": 1, "tests": {"t_old": 7.0, "t_a": 1.0}}).encode())
        # 檔名順序跟時間順序相反:舊的叫 shard2of2、新的叫 shard1of2,照檔名排會讓舊值蓋掉新值(r2 合約圖譜席)
        older, newer = lum / "test-durations-run-shard2of2.json", lum / "test-durations-run-shard1of2.json"
        older.write_text(_j.dumps({"version": 1, "tests": {"t_a": 2.0, "t_b": 3.14159}}), encoding="utf-8")
        newer.write_text(_j.dumps({"version": 1, "tests": {"t_a": 5.0, "t_bad": "x", "t_huge": 10 ** 400}}), encoding="utf-8")
        # run 檔的 tests 形狀不對:當成讀不懂的略過,不讓整支崩潰、也不擋其他好的檔(r1 正確性、邊界輸入席)
        odd = [lum / ("test-durations-run-%s.json" % k) for k in ("str", "list", "top")]
        for p, body in zip(odd, ('{"tests": "abc"}', '{"tests": [1, 2]}', "[1]")):
            p.write_text(body, encoding="utf-8")
        # 列得出來、卻讀不到檔案資訊的 run 檔(斷掉的符號連結;等同列出之後被另一個刷新刪掉):略過,不讓排序崩潰(r2 併發資源席)
        (lum / "test-durations-run-gone.json").symlink_to(base / "gone.json")
        # 舊的固定暫存檔名被放成符號連結:刷新不能跟著它寫到別處(r1 資安席)
        victim = base / "victim.txt"
        victim.write_text("原樣", encoding="utf-8")
        (gov / "test-durations.json.lumos-tmp").symlink_to(victim)
        now = _tm.time()
        _os.utime(older, (now - 100, now - 100))
        _os.utime(newer, (now, now))
        r = lumos("test-durations", "refresh", "--repo", str(base))
        got = _j.loads(tbl.read_text(encoding="utf-8"))["tests"]
        check("refresh rc0", r.returncode == 0, (r.returncode, r.stderr[-300:]))
        check("★前置★ 現場成立:檔名排序跟時間排序相反", sorted([older.name, newer.name])[-1] == older.name, "")
        check("同一支取檔案時間最新的那筆(不是檔名排最後的)", got.get("t_a") == 5.0, got)
        check("只在舊 run 檔出現的也合進來,秒數存到小數三位", got.get("t_b") == 3.142, got)
        check("沒跑到的保留舊值(舊表帶 BOM 也讀得進)", got.get("t_old") == 7.0, got)
        check("秒數不合法的那筆不收(字串、轉不成浮點的超大整數)", "t_bad" not in got and "t_huge" not in got, got)
        check("tests 形狀不對的 run 檔略過並說明", r.stderr.count("略過讀不懂的") == 3, r.stderr[-300:])
        check("斷掉的符號連結 run 檔略過並說一聲", "略過斷掉的符號連結 test-durations-run-gone.json" in r.stderr, r.stderr[-300:])
        (lum / "test-durations-run-gone.json").unlink()
        check("讀完刪掉 run 檔", not any(lum.glob("test-durations-run*.json")), list(lum.iterdir()))
        check("舊的固定暫存檔名是符號連結時不跟著寫", victim.read_text(encoding="utf-8") == "原樣", victim.read_text(encoding="utf-8"))
        check("寫完沒留下暫存檔", not [p for p in gov.iterdir() if p.name.endswith(".tmp-wlf")], list(gov.iterdir()))
        # 舊表讀不懂或有不合法的秒數:擋下、不覆蓋、run 檔留著(r1 架構對齊、規格符合、邊界輸入席)
        for label, body in (("不是 JSON", b"{nope"), ("巢狀過深", b"[" * 1000000 + b"]" * 1000000), ("有轉不成浮點的超大整數", ('{"version": 1, "tests": {"t_x": 1%s}}' % ("0" * 400)).encode())):
            tbl.write_bytes(body)
            older.write_text(_j.dumps({"version": 1, "tests": {"t_c": 1.0}}), encoding="utf-8")
            r = lumos("test-durations", "refresh", "--repo", str(base))
            check("舊表%s:rc2 擋下、說明怎麼辦" % label, r.returncode == 2 and r.stderr.startswith("擋下:") and "刪掉它再刷新" in r.stderr, (r.returncode, r.stderr[-200:]))
            check("舊表%s:舊表原樣、run 檔留著" % label, tbl.read_bytes() == body and older.exists(), "")
        # 刷新讀完到刪檔之間有一片剛好寫了新內容:那個 run 檔留著給下次,不跟著刪(r1 併發資源席)。在寫表那一步插進一次改寫來模擬
        tbl.unlink()
        older.write_text(_j.dumps({"version": 1, "tests": {"t_c": 1.0}}), encoding="utf-8")
        newer.write_text(_j.dumps({"version": 1, "tests": {"t_d": 1.0}}), encoding="utf-8")
        mm = _load_lumos_module()
        orig_write = mm._write_lf
        def racing_write(path, text):
            newer.write_text(_j.dumps({"version": 1, "tests": {"t_d": 1.0, "t_late": 2.0}}), encoding="utf-8")
            return orig_write(path, text)
        mm._write_lf = racing_write
        try:
            rv = mm.cmd_test_durations_refresh(str(base))
        finally:
            mm._write_lf = orig_write
        check("★前置★ 現場成立:刷新本身成功", rv == 0 and tbl.exists(), rv)
        check("讀完沒被改過的 run 檔照樣刪", not older.exists(), "")
        check("讀完之後被改寫的 run 檔留著給下次", newer.exists() and "t_late" in newer.read_text(encoding="utf-8"), "")
        newer.unlink()
        # 刷新是原子換名:寫完表是新的檔(inode 換了),不是在原檔上直接改寫(r3 合約圖譜席)
        ino_before = tbl.stat().st_ino
        older.write_text(_j.dumps({"version": 1, "tests": {"t_c": 1.5}}), encoding="utf-8")
        r = lumos("test-durations", "refresh", "--repo", str(base))
        check("刷新寫表是換成新檔(原子換名),不是原地改寫", r.returncode == 0 and tbl.stat().st_ino != ino_before, (r.returncode, r.stderr[-200:]))
        # run 檔標成紅的那幾支:只在比舊值大時才收(環境壞掉一堆瞬間紅,不能把表拉小;紅或逾時讓它更慢就收)(r3 通才席)
        cur = _j.loads(tbl.read_text(encoding="utf-8"))["tests"]
        check("★前置★ 現場成立:表裡 t_c 是 1.5", cur.get("t_c") == 1.5, cur)
        older.write_text(_j.dumps({"version": 1, "tests": {"t_c": 0.01, "t_d": 9.0}, "failed": ["t_c", "t_d"]}), encoding="utf-8")
        r = lumos("test-durations", "refresh", "--repo", str(base))
        cur = _j.loads(tbl.read_text(encoding="utf-8"))["tests"]
        check("紅的那支比舊值小:不收,保留舊值", r.returncode == 0 and cur.get("t_c") == 1.5, cur)
        check("紅的那支表裡沒有:照收", cur.get("t_d") == 9.0, cur)
        older.write_text(_j.dumps({"version": 1, "tests": {"t_c": 4.0}, "failed": ["t_c"]}), encoding="utf-8")
        lumos("test-durations", "refresh", "--repo", str(base))
        check("紅的那支比舊值大(逾時這類):照收", _j.loads(tbl.read_text(encoding="utf-8"))["tests"].get("t_c") == 4.0, "")
        # 同一時間只准一個刷新:鎖檔在就擋下、不動表也不刪 run 檔(r3 併發資源席:兩個同時跑,後寫的蓋掉先寫的)
        lock = lum / "test-durations-refresh.lock"
        lock.write_text("別人\n", encoding="utf-8")
        older.write_text(_j.dumps({"version": 1, "tests": {"t_c": 7.0}}), encoding="utf-8")
        snap = tbl.read_bytes()
        r = lumos("test-durations", "refresh", "--repo", str(base))
        check("另一個刷新正在跑(鎖檔在):rc2 擋下並說明", r.returncode == 2 and "另一個刷新正在跑" in r.stderr, (r.returncode, r.stderr[-200:]))
        check("被鎖擋下時:表沒動、run 檔留著、別人的鎖檔留著", tbl.read_bytes() == snap and older.exists() and lock.exists(), "")
        lock.unlink()
        r = lumos("test-durations", "refresh", "--repo", str(base))
        check("刷新跑完:自己的鎖檔清掉", r.returncode == 0 and not lock.exists(), (r.returncode, r.stderr[-200:]))
        # 刪掉幾個就報幾個:同名樣式的資料夾刪不掉,不算進刪掉的數量、列出來(r3 正確性、邊界輸入席)
        older.write_text(_j.dumps({"version": 1, "tests": {"t_c": 3.0}}), encoding="utf-8")
        odd_dir = lum / "test-durations-run-dir.json"
        odd_dir.mkdir()
        r = lumos("test-durations", "refresh", "--repo", str(base))
        check("刪不掉的不算進刪掉數量、列出名字", r.returncode == 0 and "讀完刪掉 1 個 run 檔" in r.stdout and "test-durations-run-dir.json" in r.stderr, (r.stdout[-200:], r.stderr[-200:]))
        odd_dir.rmdir()
        # 寫不進去:rc1、訊息照慣例「擋下:」開頭(r1 架構對齊席)
        tbl.unlink()
        older.write_text(_j.dumps({"version": 1, "tests": {"t_c": 1.0}}), encoding="utf-8")
        _os.chmod(gov, 0o555)
        try:
            r = lumos("test-durations", "refresh", "--repo", str(base))
        finally:
            _os.chmod(gov, 0o755)
        check("寫不進耗時表:rc1 且說明以「擋下:」開頭", r.returncode == 1 and r.stderr.startswith("擋下:寫不進耗時表"), (r.returncode, r.stderr[-200:]))
        # 讀表規則與路徑只有主程式一份,執行器載入它來用(r2 架構對齊席:本檔慣例是讀活的常數,不抄第二份)
        m = _load_lumos_inproc()
        import inspect as _insp, re as _re
        own = _suite_text()
        check("執行器沒有自己的一份秒數規則或讀表規則", not _re.search(r"^def (_duration_ok|_read_durations_table)\b", own, _re.M)
              and "_load_lumos_inproc()._read_durations_table" in _insp.getsource(_load_durations_table), "")
        check("執行器讀的耗時表路徑就是主程式的常數",
              _durations_table_path() == Path(GRAPHCTL).resolve().parent.parent / m._TEST_DURATIONS_REL
              and "_load_lumos_inproc()._TEST_DURATIONS_REL" in _insp.getsource(_durations_table_path), str(_durations_table_path()))
        # 只改耗時表 → 簿記檔、推送判成文件改動
        m = _load_lumos_module()
        check("耗時表在簿記檔清單裡(刷新不讓代碼審留痕失效)", "governance/test-durations.json" in m._BOOKKEEPING_FILES, "")
        tbl.write_text(_j.dumps({"version": 1, "tests": {"t_a": 1.0}}), encoding="utf-8")
        for p in lum.glob("test-durations-run*.json"):   # 上面擋下的情境留著的 run 檔,不帶進這個提交
            p.unlink()
        victim.unlink()
        (gov / "test-durations.json.lumos-tmp").unlink()
        git("add", "-A")
        git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "durations")
        r = lumos("pitfalls", "--diff", "HEAD~1..HEAD", "--no-lint", "--json", "--repo", str(base))
        try:
            suite = _j.loads(r.stdout).get("suite")
        except ValueError:
            suite = None
        check("只改耗時表的推送判成文件改動(CI 只跑文件子集)", suite == "docs", (suite, r.stdout[-300:], r.stderr[-200:]))
    finally:
        _sh.rmtree(base, ignore_errors=True)
    # 執行器記秒數:在臨時 repo 放一份執行器加幾支會過、紅、例外、逾時、跳過的小測試,不碰真 repo 的 .lumos/(r1 正確性、合約圖譜席)
    box = Path(tempfile.mkdtemp(prefix="gctl-durrun-"))
    try:
        (box / "scripts").mkdir()
        _sh.copy(GRAPHCTL, box / "scripts" / "lumos")   # 讀表規則在主程式,執行器載入它來用
        src = _suite_text()
        tail = '\n\nif __name__ == "__main__":'
        extra = ('\n\ndef t_zzdur_ok():\n    check("ok", True, "")\n'
                 '\n\ndef t_zzdur_red():\n    check("紅", False, "")\n'
                 '\n\ndef t_zzdur_exc():\n    raise RuntimeError("boom")\n'
                 '\n\ndef t_zzdur_slow():\n    import time\n    time.sleep(5)\n'
                 '\n\ndef t_zzdur_skip():\n    raise _SrcOnly("跳過")\n'
                 '\n\ndef t_zzswap_table():\n    import os\n    p = Path(GRAPHCTL).resolve().parent.parent / "governance" / "test-durations.json"\n'
                 '    m = os.environ.get("ZZSWAP", "")\n'
                 '    if m == "write":\n        p.parent.mkdir(exist_ok=True)\n        p.write_text(\'{"version": 1, "tests": {"t_x": 1.0}}\', encoding="utf-8")\n'
                 '    elif m == "change":\n        p.write_text(\'{"version": 1, "tests": {"t_x": 2.0}}\', encoding="utf-8")\n'
                 '    elif m == "delete":\n        p.unlink()\n'
                 '    elif m == "garbage":\n        p.write_text("{nope", encoding="utf-8")\n'
                 '    check("動了表", True, "")\n')
        check("★前置★ 現場成立:執行器檔尾的進入點只有一處", src.count(tail) == 1, src.count(tail))
        (box / "scripts" / "test_lumos.py").write_text(src.replace(tail, extra + tail), encoding="utf-8")
        env = dict(_os.environ, LUMOS_TEST_TIMEOUT="2")
        def run_box():
            return _sp.run([sys.executable, str(box / "scripts" / "test_lumos.py"), "-k", "t_zzdur_"],
                           capture_output=True, text=True, timeout=120, env=env)
        rr = run_box()
        check("★前置★ 現場成立:五支小測試都跑到了", all(k in rr.stdout for k in ("t_zzdur_red", "t_zzdur_exc", "TIMEOUT t_zzdur_slow", "skip t_zzdur_skip")), rr.stdout[-500:])
        check("消費專案(沒有 skills/lumos-project-notes)不寫 run 檔", not (box / ".lumos").exists() or not any((box / ".lumos").glob("test-durations-run*.json")), "")
        (box / "skills" / "lumos-project-notes").mkdir(parents=True)
        rr = run_box()
        run_file = box / ".lumos" / "test-durations-run.json"
        got = _j.loads(run_file.read_text(encoding="utf-8"))["tests"] if run_file.is_file() else {}
        check("來源 repo:過、紅、例外、逾時都記秒數", all(k in got for k in ("t_zzdur_ok", "t_zzdur_red", "t_zzdur_exc", "t_zzdur_slow")), (sorted(got), rr.stdout[-300:]))
        check("來源 repo:跳過的不記", "t_zzdur_skip" not in got, sorted(got))
        # 一片跑的期間耗時表換了:從無到有、被改、被刪、改壞都要擋下 rc2;表沒換照常(r1 併發資源席;r3 合約圖譜席:原本只驗從無到有)
        tblb = box / "governance" / "test-durations.json"
        def swap(mode, start):
            if start is None:
                if tblb.exists():
                    tblb.unlink()
            else:
                tblb.parent.mkdir(exist_ok=True)
                tblb.write_text(start, encoding="utf-8")
            return _sp.run([sys.executable, str(box / "scripts" / "test_lumos.py"), "--shard", "1/1", "-k", "t_zzswap_table"],
                           capture_output=True, text=True, timeout=120, env=dict(env, ZZSWAP=mode))
        table_a = '{"version": 1, "tests": {"t_x": 1.0}}'
        for label, mode, start in (("從無到有", "write", None), ("被改", "change", table_a), ("被刪", "delete", table_a), ("改壞", "garbage", table_a)):
            rs = swap(mode, start)
            check("★前置★ 現場成立:%s那次那支小測試真的跑到了" % label, "t_zzswap_table" in rs.stdout, rs.stdout[-300:])
            check("分片跑的期間耗時表%s → rc2 擋下" % label, rs.returncode == 2 and "耗時表換了" in rs.stderr, (rs.returncode, rs.stderr[-300:]))
        rs = swap("write", table_a)
        check("表沒換(開頭結尾同一張)→ 照常 rc0", rs.returncode == 0, (rs.returncode, rs.stderr[-300:]))
        # run 檔:不分片時同名舊檔合進來(先跑的那批不被子集蓋掉),紅的那幾支記在 failed(r3 通才席)
        run_file.unlink()
        _sp.run([sys.executable, str(box / "scripts" / "test_lumos.py"), "-k", "t_zzdur_ok"], capture_output=True, text=True, timeout=120, env=env)
        _sp.run([sys.executable, str(box / "scripts" / "test_lumos.py"), "-k", "t_zzdur_red"], capture_output=True, text=True, timeout=120, env=env)
        rd = _j.loads(run_file.read_text(encoding="utf-8")) if run_file.is_file() else {}
        check("不分片跑兩次不同子集:兩次的秒數都留著", {"t_zzdur_ok", "t_zzdur_red"} <= set(rd.get("tests", {})), rd)
        check("run 檔記下紅的那幾支", rd.get("failed") == ["t_zzdur_red"], rd.get("failed"))
        # 執行器寫 run 檔不跟著固定暫存名的符號連結寫(r3 通才席;快取用同一支寫法)
        victim = box / "victim.txt"
        victim.write_text("原樣", encoding="utf-8")
        (box / ".lumos" / "test-durations-run.json.lumos-tmp").symlink_to(victim)
        (box / ".lumos" / "test-cache.json.lumos-tmp").symlink_to(victim)
        _sp.run([sys.executable, str(box / "scripts" / "test_lumos.py"), "-k", "t_zzdur_ok"], capture_output=True, text=True, timeout=120, env=env)
        check("執行器寫快取與 run 檔不跟著固定暫存名的符號連結寫", victim.read_text(encoding="utf-8") == "原樣", victim.read_text(encoding="utf-8")[:80])
        check("★前置★ 現場成立:那次執行器真的有寫 run 檔", "t_zzdur_ok" in _j.loads(run_file.read_text(encoding="utf-8"))["tests"], "")
        # 主程式載不進來(不在、語法錯):分片乾淨擋下 rc2,不丟堆疊(r3 正確性、邊界輸入席)
        (box / "scripts" / "lumos").write_text("def broken(:\n", encoding="utf-8")
        rs = _sp.run([sys.executable, str(box / "scripts" / "test_lumos.py"), "--shard", "1/2", "--list"], capture_output=True, text=True, timeout=120)
        check("主程式語法錯:分片 rc2、說明載不進來、不丟堆疊", rs.returncode == 2 and "載不進來" in rs.stderr and "Traceback" not in rs.stderr, (rs.returncode, rs.stderr[-300:]))
        (box / "scripts" / "lumos").unlink()
        rs = _sp.run([sys.executable, str(box / "scripts" / "test_lumos.py"), "--shard", "1/2", "--list"], capture_output=True, text=True, timeout=120)
        check("主程式不在:分片 rc2、說明載不進來、不丟堆疊", rs.returncode == 2 and "載不進來" in rs.stderr and "Traceback" not in rs.stderr, (rs.returncode, rs.stderr[-300:]))
    finally:
        _sh.rmtree(box, ignore_errors=True)
    print("  ✓ t_test_durations_refresh")


def t_test_durations_refresh_from_ci():
    """`lumos test-durations refresh --ci N`:拿主線最近 N 趟全綠檢查的逐支秒數(線上每台交出的結果摘要)重做耗時表,每支取中位數。
    任何一趟湊不齊、連不上、趟數不夠都擋下而且舊表一個字不動;只改文件的那趟沒有摘要,跳過往前找。
    翻紅釘:改讀合併請求或紅的 → ①;取平均 → ②;保留舊表的列 → ③;缺一份照收 → ④;連不上當成沒有摘要 → ⑤;趟數不夠照寫 → ⑥。"""
    import json as _j, os as _os, shutil as _sh, subprocess as _sp
    base = Path(tempfile.mkdtemp(prefix="gctl-durci-"))
    try:
        _sp.run(["git", "init", "-q", str(base)], check=True)
        runs, fake, tbl, own = base / "runs", base / "fakebin", base / "governance" / "test-durations.json", base / "skills" / "lumos-project-notes" / "SKILL.md"
        for d in (runs, fake, tbl.parent, own.parent):
            d.mkdir(parents=True)
        own.touch()      # 工具鏈本體的記號
        (fake / "gh").write_text(f"#!{sys.executable}\n" + '''import json, os, shutil, sys
from pathlib import Path
a, runs = sys.argv[1:], Path(os.environ["FAKE_RUNS"])
with open(runs / "asked.log", "a") as f: f.write(" ".join(a) + "\\n")
if a[:2] == ["run", "list"]:
    print((runs / "list.json").read_text()); sys.exit(0)
if a[:2] == ["run", "download"]:
    src = runs / a[2]
    if (src / "down").exists(): sys.exit("error connecting to api.github.com")
    if not src.is_dir(): sys.exit("no valid artifacts found to download")
    shutil.copytree(src, a[a.index("-D") + 1], dirs_exist_ok=True); sys.exit(0)
sys.exit("假 gh 不認得:" + " ".join(a))
''', encoding="utf-8")
        (fake / "gh").chmod(0o755)

        def summary(shard, secs, **other):
            return _j.dumps({"shard": shard, "failed": 0, "skipped_names": [], "per_test": {t: [1, 0] for t in secs}, "secs": secs, **other})

        def world(**given):
            """每趟給 {份: 秒數表}(兩份);None = 只改文件、沒有摘要;"down" = 連不上。"""
            for d in runs.iterdir():
                _sh.rmtree(d) if d.is_dir() else d.unlink()
            (runs / "list.json").write_text(_j.dumps([{"databaseId": int(k[1:])} for k in given]), encoding="utf-8")
            for k, parts in given.items():
                if parts is None:
                    continue
                (runs / k[1:]).mkdir()
                if parts == "down":
                    (runs / k[1:] / "down").touch()
                    continue
                for n, (shard, secs) in enumerate(parts):
                    f = runs / k[1:] / f"shard-sum-{n}" / f"shard-sum-{n}.json"
                    f.parent.mkdir()
                    f.write_text(secs if isinstance(secs, str) else summary(shard, secs), encoding="utf-8")
            tbl.write_text(_j.dumps({"version": 1, "tests": {"t_a": 50.0, "t_gone": 9.0}}), encoding="utf-8")
            return tbl.read_bytes()

        def refresh(*a):
            return _sp.run([sys.executable, GRAPHCTL, "test-durations", "refresh", "--repo", str(base), *a], capture_output=True, text=True, timeout=120,
                           cwd=str(base), env={**_os.environ, "PATH": f"{fake}:{_os.environ['PATH']}", "FAKE_RUNS": str(runs)})
        good = lambda a, b: [("1/2", {"t_a": a}), ("2/2", {"t_b": b})]   # noqa: E731
        world(r1=good(1, 2), r2=None, r3=good(2, 2), r4=good(9, 5), r5=good(700, 700))
        r = refresh("--ci", "3")
        got = _j.loads(tbl.read_text(encoding="utf-8"))["tests"]
        check("②每支取最近三趟的中位數,只改文件的那趟跳過、往前補一趟;③已經不存在的測試不留", r.returncode == 0 and got == {"t_a": 2.0, "t_b": 2.0},
              (r.returncode, got, r.stderr[-300:]))
        asked = (runs / "asked.log").read_text(encoding="utf-8").splitlines()
        check("①只問主線、推送觸發、全綠的那一支流程", all(x in asked[0] for x in ("--workflow ci.yml", "--branch main", "--event push", "--status success")), asked[0])
        check("湊滿就停,不多抓", not any(" 5 " in x for x in asked[1:]), asked)
        check("說出用了哪幾趟、拿掉哪幾支", all(x in r.stdout for x in ("1、3、4", "3 趟", "拿掉 1 支", "t_gone")), r.stdout)
        world(r1=[("1/1", summary("1/1", {"t_a": 1}, per_test={"t_a": [1, 0], "t_skip": [0, 0]}, skipped_names=["t_skip"]))], r2=good(3, 3))
        r = refresh("--ci", "2")
        check("略過的測試本來就沒有秒數,不算缺", r.returncode == 0 and _j.loads(tbl.read_text(encoding="utf-8"))["tests"] == {"t_a": 2.0, "t_b": 3.0}, r.stderr[-300:])
        for label, second, want in (
                ("④少一份", [("1/2", {"t_a": 1})], "第 2 份的摘要沒收到"),
                ("④同一份兩次", [("1/2", {"t_a": 1}), ("1/2", {"t_b": 1})], "重複"),
                ("④多出來的份", [("1/1", {"t_a": 1}), ("2/1", {"t_b": 1})], "不該有"),
                ("④同一支測試在兩份", [("1/2", {"t_a": 1}), ("2/2", {"t_a": 1})], "不只一次:t_a"),
                ("④各份寫的總份數不同", [("1/2", {"t_a": 1}), ("2/3", {"t_b": 1})], "總份數"),
                ("④秒數不合法", [("1/2", {"t_a": -1}), ("2/2", {"t_b": 1})], "合法秒數:t_a"),
                ("④跑過卻沒記秒數", [("1/2", {"t_a": 1}), ("2/2", summary("2/2", {}, per_test={"t_b": [1, 0]}))], "合法秒數:t_b"),
                ("④整份是空的", [("1/1", {})], "一支測試都沒有"),
                ("④摘要不是 JSON", [("1/2", "{"), ("2/2", {"t_b": 1})], "讀不懂"),
                ("④摘要沒有逐支秒數", [("1/2", '{"shard": "1/2", "failed": 0, "skipped_names": [], "per_test": {}}'), ("2/2", {"t_b": 1})], "讀不懂"),
                ("④摘要寫有紅的", [("1/2", summary("1/2", {"t_a": 1}, failed=1)), ("2/2", {"t_b": 1})], "紅"),
                ("⑤連不上", "down", "error connecting"),
                ("⑥只湊到一趟", None, "只有 1 趟")):
            before = world(r1=good(1, 2), r2=second)
            r = refresh("--ci", "2")
            check(f"{label} → rc2、講得出原因、舊表不動", r.returncode == 2 and "擋下:" in r.stderr and want in r.stderr and tbl.read_bytes() == before,
                  (r.returncode, r.stderr[-300:]))
        before = world(r1=good(1, 2), r2=good(1, 2))
        own.unlink()
        r = refresh("--ci", "2")
        check("不是工具鏈本體 → rc2、不去抓、舊表不動", r.returncode == 2 and "工具鏈本體" in r.stderr and tbl.read_bytes() == before and not (runs / "asked.log").exists(), r.stderr[-300:])
        own.touch()
        before = world()
        (runs / "list.json").write_text("不是 JSON", encoding="utf-8")
        r = refresh("--ci", "2")
        check("列不出趟數 → rc2、舊表不動", r.returncode == 2 and "列不出" in r.stderr and tbl.read_bytes() == before and "Traceback" not in r.stderr, r.stderr[-300:])
        before = world(r1=good(1, 2), r2=good(1, 2))
        for bad in ("1", "0", "x", "31"):
            r = refresh("--ci", bad)
            check(f"趟數 {bad} 不收", r.returncode == 2 and tbl.read_bytes() == before and "Traceback" not in r.stderr, (r.returncode, r.stderr[-200:]))
        r = refresh("--ci")
        check("不寫趟數就是 5 趟", r.returncode == 2 and "要 5 趟" in r.stderr, r.stderr[-200:])
        keep = base / ".lumos" / "test-durations-run.json"
        keep.write_text(_j.dumps({"version": 1, "tests": {"t_a": 77}}), encoding="utf-8")
        r = refresh("--ci", "2")
        check("讀線上的時候不混進本機留下的秒數,也不刪它", r.returncode == 0 and _j.loads(tbl.read_text(encoding="utf-8"))["tests"]["t_a"] == 1.0 and keep.exists(), r.stderr[-200:])
    finally:
        _sh.rmtree(base, ignore_errors=True)


def t_ci_yml_speed_shape():
    """[推送與CI提速 S4]ci.yml 有 concurrency:PR 用編號分組且取消舊的,推到 main 用提交編號分組不取消;shards 印每份耗時。"""
    y = (Path(GRAPHCTL).resolve().parent.parent / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    top = "\n".join(l for l in y.split("\njobs:", 1)[0].splitlines() if not l.lstrip().startswith("#"))   # 註解行不算(r3 合約圖譜席)
    check("ci.yml 頂層有 concurrency", "\nconcurrency:" in top, top[-400:])
    check("concurrency 群組:PR 用編號、推送用提交編號", "github.event.pull_request.number || github.sha" in top, top[-400:])
    check("只有 PR 事件取消進行中的工作", "cancel-in-progress: ${{ github.event_name == 'pull_request' }}" in top, top[-400:])
    shards = y.split("\n  shards:", 1)[1].split("\n  gates:", 1)[0]
    code = [l for l in shards.splitlines() if not l.lstrip().startswith("#")]   # 註解裡也有「份耗時」字樣,只看指令行(r1 合約圖譜席)
    run = [l for l in code if "test_lumos.py --shard" in l]
    check("★前置★ 現場成立:找得到跑分片的那一行", len(run) == 1, run)
    line = run[0] if run else ""
    check("shards 每一份開頭印開始時間", 'echo "第 $i 份開始' in line, line)
    check("印各份日誌時先撈出開始時間那行(尾端 25 行看不到)", 'grep -m1 "份開始" "/tmp/shard-$i.log"' in "\n".join(code), "")
    check("shards 每一份結尾印耗時", 'echo "第 $i 份耗時 $(( $(date +%s) - s )) 秒"' in line, line)
    check("測試紅了也印耗時:子殼層先 set +e(預設 bash -e 會跳過後面)", line.lstrip().startswith("( set +e;"), line)
    # 被時間上限或新推送取消時,上一步的日誌還在暫存檔裡:要有一步只在取消時跑、印每份最後在跑哪一支([[Issues/CI全套分片貼著45分鐘上限被取消]])
    now = '"/tmp/shard-now-$i.txt"'
    check("跑分片時把正在跑的那一支寫進檔案", f"--now-file {now}" in line, line)
    last = _ci_job_steps(y)["shards"].get("被取消時印出最後在跑哪一支", "")
    check("有一步只在被取消時跑", "\n        if: cancelled()" in last, last)
    # 真的跑一次:把跑測試那一段換成會紅/會綠的指令,照 Actions 預設的 bash -e 跑,外層要收到同一個離開碼
    # (r2 合約圖譜席:拿掉子殼層結尾的 exit $rc,紅的分片會被吞成綠,只比字串的斷言抓不到)
    import os as _osc, subprocess as _sp, tempfile as _tf, shutil as _sh
    wait_line = [l for l in code if "wait" in l and "jobs -p" in l]
    check("★前置★ 現場成立:找得到收各份離開碼的那一行", len(wait_line) == 1, wait_line)
    d = _tf.mkdtemp(prefix="gctl-ciyml-")
    try:
        for want, cmd in ((1, "false"), (0, "true")):
            body = line.strip().replace('python scripts/test_lumos.py --shard "$i/$SHARD_TOTAL"', cmd).replace('"/tmp/shard-$i.log"', f'"{d}/s$i.log"')
            script = f"set -u\nrc=0\nSHARD_TOTAL=1\nfor i in 1; do\n{body}\ndone\n{wait_line[0].strip() if wait_line else ''}\necho \"outer=$rc\"\n"
            r = _sp.run(["bash", "-e", "-c", script], capture_output=True, text=True, timeout=30)
            log = Path(d, "s1.log").read_text(encoding="utf-8") if Path(d, "s1.log").exists() else ""
            check(f"子殼層裡測試{'紅' if want else '綠'}:外層收到 {want}、日誌有開始時間與耗時",
                  f"outer={want}" in r.stdout and "份開始" in log and "份耗時" in log, (r.stdout, r.stderr[-200:], log))
        # 取消時那一步也真的跑一次:第 1 份跑到一半、有紅;第 2 份連測試都還沒開始(兩個檔都沒有)→ 兩份都要有話講,不因 bash -e 中途停
        Path(d, "shard-now-1.txt").write_text("12:00:00 開始跑第 3 支(共 9 支):t_zz_last\n", encoding="utf-8")
        Path(d, "shard-1.log").write_text("  ✓ 好的\n  ✗ 壞掉的那條\n", encoding="utf-8")
        body = last.split("run: |", 1)[1].replace("/tmp/", f"{d}/") if "run: |" in last else "exit 9"
        r = _sp.run(["bash", "-e", "-c", body], capture_output=True, text=True, timeout=30, env={**_osc.environ, "MY_SHARDS": "1 2"})
        check("取消時那一步:印出最後在跑的那一支與已經紅的斷言", r.returncode == 0 and "t_zz_last" in r.stdout and "壞掉的那條" in r.stdout, (r.returncode, r.stdout, r.stderr[-300:]))
        check("取消時那一步:還沒開始的那份照樣講明", "第 2 份" in r.stdout and "還沒開始" in r.stdout.split("第 2 份", 1)[-1], r.stdout)
    finally:
        _sh.rmtree(d, ignore_errors=True)
    print("  ✓ t_ci_yml_speed_shape")


def t_shard_partition_survives_ff_and_seed():
    """★分片的聯集必須永遠等於全部,不受 --ff / --seed 影響★(2026-09-06 代碼審 r1)。

    出身:我第一版把「上次紅過的排最前面」做在分片之前。各片是獨立行程,讀到的失敗快取
    可能不一樣(某片先跑完就把快取覆蓋掉了),於是「第 k 支」對不同片指的不是同一支——
    **各片聯集不再等於全部:有些測試跑兩次、有些一次都沒跑,而全套照樣印綠**。
    外家審查席用「兩個執行者各自帶不同快取」的情境推出來的。

    修法:分片先做(在穩定的排序清單上切),重排只影響片內順序。這支就是釘住這件事。"""
    import subprocess as _sp, os as _os, json as _j
    runner = str(Path(__file__).resolve())
    cache_dir = Path(GRAPHCTL).resolve().parent.parent / ".lumos"

    def shard_names(i, n, extra=()):
        r = _sp.run([sys.executable, runner, "--shard", f"{i}/{n}", "--list", *extra],
                    capture_output=True, text=True, timeout=120)
        return [l for l in r.stdout.splitlines() if l.startswith("t_")]

    all_names = sorted(k for k in globals() if k.startswith("t_"))
    check("★前置★ 現場成立: 數得出全部有幾支", len(all_names) > 100, str(len(all_names)))

    for extra in ((), ("--ff",), ("--seed", "7"), ("--ff", "--seed", "7")):
        got = []
        for i in (1, 2, 3):
            got += shard_names(i, 3, extra)
        label = " ".join(extra) or "(不帶額外旗標)"
        check(f"分片聯集: 帶 {label} 時三片加起來剛好等於全部",
              sorted(got) == all_names,
              f"聯集 {len(got)} 支 vs 全部 {len(all_names)} 支;"
              f"重複 {len(got) - len(set(got))} 支;漏 {len(set(all_names) - set(got))} 支")

    # ★真正會發病的前提:各片讀到「不一樣的」失敗快取★
    # 同一台機器上三片讀同一份快取時,重排是同一個排列,聯集照樣成立——所以上面那組
    # 抓不到這個病(我第一次沙盤就是在這裡沒翻紅)。真實情況是:各片獨立行程,某片先跑完
    # 就把快取覆蓋掉,後啟動的片讀到的內容已經不同。這裡直接重現那個前提。
    import shutil as _sh
    _bak = None
    _main_cache = cache_dir / "test-cache.json"
    try:
        if _main_cache.exists():
            _bak = _main_cache.read_text(encoding="utf-8")
        got2 = []
        fakes = [all_names[:3], all_names[len(all_names) // 2:len(all_names) // 2 + 3], all_names[-3:]]
        for i, fake in zip((1, 2, 3), fakes):
            cache_dir.mkdir(parents=True, exist_ok=True)
            _main_cache.write_text(_j.dumps({"failed": fake}, ensure_ascii=False), encoding="utf-8")
            got2 += shard_names(i, 3, ("--ff",))
        check("★分片聯集(真前提)★: 各片讀到不同快取時,三片加起來仍等於全部",
              sorted(got2) == all_names,
              f"聯集 {len(got2)} vs 全部 {len(all_names)};"
              f"重複 {len(got2) - len(set(got2))};漏 {sorted(set(all_names) - set(got2))[:5]}")
    finally:
        try:
            if _bak is not None:
                _main_cache.write_text(_bak, encoding="utf-8")
            elif _main_cache.exists():
                _main_cache.unlink()
        except OSError:
            pass

    # 分片時各片寫各自的快取檔,不會互相蓋掉
    names = sorted(p.name for p in cache_dir.glob("test-cache*.json")) if cache_dir.is_dir() else []
    _sp.run([sys.executable, runner, "--shard", "1/2", "-k", "no_zero_assertion"],
            capture_output=True, text=True, timeout=120)
    _sp.run([sys.executable, runner, "--shard", "2/2", "-k", "no_zero_assertion"],
            capture_output=True, text=True, timeout=120)
    after = sorted(p.name for p in cache_dir.glob("test-cache*.json")) if cache_dir.is_dir() else []
    check("分片: 各片寫各自的快取檔(檔名帶片號,不會互相蓋掉)",
          any("shard" in n for n in after), f"之前 {names} → 之後 {after}")


def t_runner_k_zero_cases_rc1():
    """runner 假綠洞修補(2026-07-07):-k 選中 0 案例 → rc1(跑了個寂寞≠全綠)。"""
    import subprocess as _sp
    runner = str(Path(__file__).resolve())
    r = _sp.run([sys.executable, runner, "-k", "zz_絕不存在的測試名zz"],
                capture_output=True, text=True)
    check("runner_k_zero: -k 0 案例 → rc1",
          r.returncode == 1, f"rc={r.returncode}\nstderr={r.stderr}")
    check("runner_k_zero: stderr 有明確訊息",
          "0 個測試" in r.stderr, f"stderr={r.stderr!r}")


def _load_lm():
    """in-process 載入 lumos 模組(pure-function 測試用)。"""
    import importlib.util
    from importlib.machinery import SourceFileLoader
    spec = importlib.util.spec_from_file_location(
        "lm_pf", GRAPHCTL, loader=SourceFileLoader("lm_pf", GRAPHCTL))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def t_difficulty_panel_width():
    """loop 壓縮 T4:difficulty.params 加 panel_width(tier 驅動並行寬度);既有 need/maxr 不變。"""
    _need_src("governance/autonomous_loop/difficulty.py")
    import importlib.util
    dp = Path(__file__).resolve().parent.parent / "governance" / "autonomous_loop" / "difficulty.py"
    spec = importlib.util.spec_from_file_location("difficulty_pw", dp)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    hi, st = m.params("high"), m.params("standard")
    check("difficulty_pw: high panel_width=5", hi.get("panel_width") == 5, f"hi={hi}")
    check("difficulty_pw: standard panel_width=3", st.get("panel_width") == 3, f"st={st}")
    check("difficulty_pw: 既有 need/maxr 不變", hi["need"] == 3 and hi["maxr"] == 8
          and st["need"] == 2 and st["maxr"] == 6, f"hi={hi} st={st}")


def t_panel_near_perfect_and_gov_ledger():
    """收斂閘 caught-rate 修正(2026-07-10):①near-perfect 輪有效(caught≥2 但有 missed → 輪無效)
    ②gov canary 分帳(per-auditor missed-rate + type 分佈)。"""
    import subprocess as _sp

    def _mkvault(d):
        v = Path(d) / "docs" / "y-knowledge"
        (v / "MOC").mkdir(parents=True)
        (v / "MOC" / "i.md").write_text("---\ntype: moc\n---\n", encoding="utf-8")

    def _rec(d, *extra):
        # 寫側 2026-08-26 起審查席必附報告——helper 統一補(不影響各斷言的原判別對象)
        srep = Path(d) / "sev-ok.md"
        if not srep.exists():
            srep.write_text("severity: clean\n", encoding="utf-8")
        if "--auditor" in extra and "--report" not in extra:
            extra = (*extra, "--report", str(srep))
        if "--auditor" in extra and "--severity" not in extra:
            extra = (*extra, "--severity", "clean")
        return _sp.run([sys.executable, GRAPHCTL, "canary", "record", *extra],
                       cwd=str(Path(d)), capture_output=True, text=True)

    # near-perfect:2 caught + 1 missed(舊判準 caught≥2 會過)→ 現在輪無效 rc1
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _rec(d, "caught", "--loop", "NP", "--round", "r1", "--token", "A",
             "--severity", "clean", "--capture-counts", "2,2,3")
        _rec(d, "caught", "--loop", "NP", "--round", "r1", "--token", "B", "--severity", "clean")
        _rec(d, "missed", "--loop", "NP", "--round", "r1", "--token", "C")
        r = _sp.run([sys.executable, GRAPHCTL, "loop", "status", "NP", "--gate", "--panel"],
                    cwd=str(Path(d)), capture_output=True, text=True)
        check("near-perfect: 2caught+1missed → 輪無效 rc1", r.returncode == 1 and "near-perfect" in r.stdout,
              f"rc={r.returncode}\n{r.stdout}")

    # else 分支覆蓋(終審 F4):1 caught 0 missed → 輪無效(caught<2)
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _rec(d, "caught", "--loop", "NP2", "--round", "r1", "--token", "A", "--severity", "clean")
        r = _sp.run([sys.executable, GRAPHCTL, "loop", "status", "NP2", "--gate", "--panel"],
                    cwd=str(Path(d)), capture_output=True, text=True)
        check("near-perfect: 1caught 0missed → 輪無效 rc1(else 分支)", r.returncode == 1 and "少於 2 人" in r.stdout,
              f"rc={r.returncode}\n{r.stdout}")

    # gov 分帳:無 --auditor 的 record 歸 '?' 桶(終審 F2:不誤吞 note 首字)
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _rec(d, "missed", "--loop", "G0", "--note", "r1 type=b timeout")
        r = _sp.run([sys.executable, GRAPHCTL, "gov"], cwd=str(Path(d)),
                    capture_output=True, text=True)
        check("gov 分帳: 無 auditor 歸 ? 桶", "?: caught 0 / missed 1" in r.stdout and "r1: caught" not in r.stdout,
              r.stdout[-300:])

    # gov 分帳:caught/missed per-auditor + type=X 分佈
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _rec(d, "caught", "--loop", "G", "--auditor", "sonnet", "--note", "r1 type=a caught")
        _rec(d, "missed", "--loop", "G", "--auditor", "sonnet", "--note", "r2 type=b missed")
        r = _sp.run([sys.executable, GRAPHCTL, "gov"], cwd=str(Path(d)),
                    capture_output=True, text=True)
        check("gov 分帳: missed-rate 段出現", "canary 分帳" in r.stdout and "missed-rate 50%" in r.stdout,
              r.stdout[-400:])
        check("gov 分帳: type 分佈", "a:1c/0m" in r.stdout and "b:0c/1m" in r.stdout, r.stdout[-400:])


def t_loop_panel_gate():
    """loop 壓縮 T3:loop status --panel 收斂謂詞(四條合取 + 混用守衛)。"""
    import subprocess as _sp

    def _mkvault(d):
        v = Path(d) / "docs" / "y-knowledge"
        (v / "MOC").mkdir(parents=True)
        (v / "MOC" / "i.md").write_text("---\ntype: moc\n---\n", encoding="utf-8")

    def _rec(d, *extra):
        return _sp.run([sys.executable, GRAPHCTL, "canary", "record", *extra],
                       cwd=str(Path(d)), capture_output=True, text=True)

    def _gate(d, *extra):
        return _sp.run([sys.executable, GRAPHCTL, "loop", "status", "PL", "--gate", *extra],
                       cwd=str(Path(d)), capture_output=True, text=True)

    # 收斂:一輪 r1、2 caught 乾淨、capture_counts 高重疊(殘餘 0)
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _rec(d, "caught", "--loop", "PL", "--round", "r1", "--token", "A",
             "--severity", "minor", "--capture-counts", "2,2,3")
        _rec(d, "caught", "--loop", "PL", "--round", "r1", "--token", "B", "--severity", "clean")
        r = _gate(d, "--panel")
        check("panel: 2caught+乾淨+高重疊 → rc0", r.returncode == 0,
              f"rc={r.returncode}\n{r.stdout}\n{r.stderr}")

    # 輪無效:只 1 caught
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _rec(d, "caught", "--loop", "PL", "--round", "r1", "--token", "A", "--severity", "clean")
        _rec(d, "missed", "--loop", "PL", "--round", "r1", "--token", "B")
        r = _gate(d, "--panel")
        check("panel: 1caught(輪無效) → 不收斂 rc1", r.returncode == 1, f"rc={r.returncode}\n{r.stdout}")

    # 存活 major → 不收斂
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _rec(d, "caught", "--loop", "PL", "--round", "r1", "--token", "A", "--severity", "major")
        _rec(d, "caught", "--loop", "PL", "--round", "r1", "--token", "B", "--severity", "clean")
        r = _gate(d, "--panel")
        check("panel: 存活 major → 不收斂 rc1", r.returncode == 1, f"rc={r.returncode}\n{r.stdout}")

    # 殘餘超門檻 → advisory 不擋(2026-08-14 降級,Projects/收斂閘殘餘估計降級_計劃 S1;
    # 舊期望 rc1 已反轉;斷言含觀測行存在性——只斷 rc 分不出 advisory 生效 vs 整段被刪)
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _rec(d, "caught", "--loop", "PL", "--round", "r1", "--token", "A",
             "--severity", "minor", "--capture-counts", "1,1,1,1")
        _rec(d, "caught", "--loop", "PL", "--round", "r1", "--token", "B", "--severity", "clean")
        r = _gate(d, "--panel")
        check("panel: 殘餘超門檻 → advisory 不擋 rc0", r.returncode == 0, f"rc={r.returncode}\n{r.stdout}")
        check("panel: 超門檻仍印 advisory 觀測行(含估計值)",
              "只供參考" in r.stdout and "6.00" in r.stdout, r.stdout)
        check("panel: PASS 橫幅不再宣稱 capture 枯竭", "枯竭" not in r.stdout, r.stdout)

    # 混用守衛:--panel 但 log 無 round → rc2
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _rec(d, "caught", "--loop", "PL", "--token", "A", "--severity", "clean")
        r = _gate(d, "--panel")
        check("panel: --panel 但無 round 欄 → rc2", r.returncode == 2, f"rc={r.returncode}\n{r.stderr}")

    # 混用守衛:log 有 round 但無 --panel → rc2
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _rec(d, "caught", "--loop", "PL", "--round", "r1", "--token", "A", "--severity", "clean")
        r = _gate(d)  # 無 --panel
        check("panel: 有 round 欄但無 --panel → rc2", r.returncode == 2, f"rc={r.returncode}\n{r.stderr}")

    # 無 capture_counts → advisory 缺席提示不擋(2026-08-14 降級;舊 fail-closed rc1 反轉)
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _rec(d, "caught", "--loop", "PL", "--round", "r1", "--token", "A", "--severity", "clean")
        _rec(d, "caught", "--loop", "PL", "--round", "r1", "--token", "B", "--severity", "minor")
        r = _gate(d, "--panel")
        check("panel: 無 capture_counts → advisory 缺席提示不擋 rc0",
              r.returncode == 0, f"rc={r.returncode}\n{r.stdout}")
        check("panel: 缺席提示行存在", "沒有重疊數據" in r.stdout, r.stdout)

    # I1 partial-mix:同 loop 有 round 欄記錄 + 無 round 欄記錄混用 → rc2(防 None phantom 輪)
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _rec(d, "caught", "--loop", "PL", "--round", "r1", "--token", "A", "--severity", "major")
        _rec(d, "caught", "--loop", "PL", "--round", "r1", "--token", "B", "--severity", "major")
        rc_ = _rec(d, "caught", "--loop", "PL", "--token", "C", "--severity", "clean")  # 無 round(legacy 混入)
        check("panel: 前置:同編號混用輪次寫側先擋(記帳與迴圈工具小修 d1)", rc_.returncode == 2, rc_.stderr[-200:])
        with open(Path(d) / "docs" / ".canary-log.jsonl", "a", encoding="utf-8") as _f:   # 讀側要防的舊帳形狀改直寫
            _f.write('{"ts": "2026-08-01T00:00:00+08:00", "kind": "caught", "auditor": "", "token": "C", "note": "", "loop": "PL", "severity": "clean"}\n')
        r = _gate(d, "--panel")
        check("panel: partial-mix(有/無 round 混用) → rc2 拒讀",
              r.returncode == 2, f"rc={r.returncode}\n{r.stderr}")


def t_capture_advisory():
    """capture-recapture 降 advisory(2026-08-14,Projects/收斂閘殘餘估計降級_計劃 S1/S2)。
    ①超門檻→rc0+advisory 行 ②無 counts→rc0+缺席提示(t_loop_panel_gate 已覆蓋,此處驗互補面)
    ③存活 major 照樣 rc1(只降 capture 沒鬆別條) ④低殘餘印無鑑別力警語
    ⑤PASS 橫幅不含「capture-recapture 枯竭」 ⑥K=2 前一輪摘要行內附殘餘觀測值"""
    import subprocess as _sp
    import os as _os

    def _mkvault(d):
        v = Path(d) / "docs" / "y-knowledge"
        (v / "MOC").mkdir(parents=True)
        (v / "MOC" / "i.md").write_text("---\ntype: moc\n---\n", encoding="utf-8")

    def _rec(d, *extra):
        return _sp.run([sys.executable, GRAPHCTL, "canary", "record", *extra],
                       cwd=str(Path(d)), capture_output=True, text=True)

    def _gate(d, loop="CA", env=None):
        return _sp.run([sys.executable, GRAPHCTL, "loop", "status", loop, "--gate", "--panel"],
                       cwd=str(Path(d)), capture_output=True, text=True, env=env)

    # ③ 存活 major 照樣 rc1(none 制輪)
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _rec(d, "none", "--loop", "CA", "--round", "r1", "--token", "A",
             "--severity", "major", "--capture-counts", "2,2")
        _rec(d, "none", "--loop", "CA", "--round", "r1", "--token", "B", "--severity", "clean")
        r = _gate(d)
        check("advisory: 存活 major 照樣 rc1(嚴重度合取未鬆)", r.returncode == 1,
              f"rc={r.returncode}\n{r.stdout}")

    # ④ 低殘餘 → 印無鑑別力警語(counts=2,2 → f1=0 → 殘餘 0.0)
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _rec(d, "none", "--loop", "CA", "--round", "r1", "--token", "A",
             "--severity", "minor", "--capture-counts", "2,2")
        _rec(d, "none", "--loop", "CA", "--round", "r1", "--token", "B", "--severity", "clean")
        r = _gate(d)
        check("advisory: 低殘餘 rc0", r.returncode == 0, f"rc={r.returncode}\n{r.stdout}")
        check("advisory: 低殘餘印無鑑別力警語", "無鑑別力" in r.stdout, r.stdout)
        check("advisory: ⑤PASS 橫幅不含枯竭", "枯竭" not in r.stdout, r.stdout)

    # ⑥ K=2 場景:兩輪乾淨,前一輪摘要行內附殘餘觀測(強制 K2 生效)
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        envK2 = dict(_os.environ, LUMOS_PANEL_K2_CUTOFF="2000-01-01")
        _rec(d, "none", "--loop", "CA", "--round", "r1", "--token", "A",
             "--severity", "clean", "--capture-counts", "2,2")
        _rec(d, "none", "--loop", "CA", "--round", "r1", "--token", "B", "--severity", "minor")
        _rec(d, "none", "--loop", "CA", "--round", "r2", "--token", "C",
             "--severity", "clean", "--capture-counts", "2,2,2")
        _rec(d, "none", "--loop", "CA", "--round", "r2", "--token", "D", "--severity", "clean")
        r = _gate(d, env=envK2)
        check("advisory: ⑥K=2 兩乾淨輪 rc0", r.returncode == 0, f"rc={r.returncode}\n{r.stdout}")
        check("advisory: ⑥前一輪摘要行內附殘餘觀測", "殘餘 obs" in r.stdout, r.stdout)

    # ⑦ 壞型 counts(手改帳成字串)→ panel 觀測行印壞型、不得靜默算假 0.00(code-loop r1 s2 F2/s3 ④)
    with tempfile.TemporaryDirectory() as d:
        import json as _json7
        _mkvault(d)
        _rec(d, "none", "--loop", "CA", "--round", "r1", "--token", "A",
             "--severity", "minor", "--capture-counts", "1,1,1")
        _rec(d, "none", "--loop", "CA", "--round", "r1", "--token", "B", "--severity", "clean")
        log = Path(d) / "docs" / ".canary-log.jsonl"
        rows = [_json7.loads(l) for l in log.read_text(encoding="utf-8").splitlines() if l.strip()]
        rows[0]["capture_counts"] = "1,1,1"
        log.write_text("\n".join(_json7.dumps(x, ensure_ascii=False) for x in rows) + "\n",
                       encoding="utf-8")
        r = _gate(d)
        check("advisory: ⑦壞型 counts → 觀測行印壞型", "格式不對" in r.stdout, r.stdout)
        check("advisory: ⑦不得靜默算假 0.00", "估計 0.00" not in r.stdout, r.stdout)

    # ⑧ K=2 前一輪 counts 壞型 → obs 印壞型不印假值
    with tempfile.TemporaryDirectory() as d:
        import json as _json8
        _mkvault(d)
        envK2 = dict(_os.environ, LUMOS_PANEL_K2_CUTOFF="2000-01-01")
        _rec(d, "none", "--loop", "CA", "--round", "r1", "--token", "A",
             "--severity", "clean", "--capture-counts", "1,1")
        _rec(d, "none", "--loop", "CA", "--round", "r1", "--token", "B", "--severity", "clean")
        _rec(d, "none", "--loop", "CA", "--round", "r2", "--token", "C",
             "--severity", "clean", "--capture-counts", "2,2")
        _rec(d, "none", "--loop", "CA", "--round", "r2", "--token", "D", "--severity", "clean")
        log = Path(d) / "docs" / ".canary-log.jsonl"
        rows = [_json8.loads(l) for l in log.read_text(encoding="utf-8").splitlines() if l.strip()]
        rows[0]["capture_counts"] = "1,1"
        log.write_text("\n".join(_json8.dumps(x, ensure_ascii=False) for x in rows) + "\n",
                       encoding="utf-8")
        r = _gate(d, env=envK2)
        check("advisory: ⑧前一輪壞型 → obs 印壞型", "殘餘 obs 壞型" in r.stdout, r.stdout)
        check("advisory: ⑧不印假 obs 0.00", "殘餘 obs 0.00" not in r.stdout, r.stdout)


def t_canary_stats_overlap():
    """canary-stats 席位重疊分布段(2026-08-14,計劃 S3)。
    ①none 記錄帶 counts → 重疊段印出且 f1 佔比正確 ②none-only loop 帶 --loop → 提前返回路徑仍印重疊段
    ③counts 字串型(合法 JSON 錯型別)→ 壞型提示不靜默算 ④無 counts → 無重疊數據不炸"""
    import subprocess as _sp
    import json as _json

    def _mkvault(d):
        v = Path(d) / "docs" / "y-knowledge"
        (v / "MOC").mkdir(parents=True)
        (v / "MOC" / "i.md").write_text("---\ntype: moc\n---\n", encoding="utf-8")

    def _rec(d, *extra):
        return _sp.run([sys.executable, GRAPHCTL, "canary", "record", *extra],
                       cwd=str(Path(d)), capture_output=True, text=True)

    def _stats(d, *args):
        return _sp.run([sys.executable, GRAPHCTL, "loop", "canary-stats", *args],
                       cwd=str(Path(d)), capture_output=True, text=True)

    # ①+② none-only loop:counts=[2,1,1]+[2,2] → 缺陷 5、f1=2(40%)
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _rec(d, "none", "--loop", "OV", "--round", "r1", "--token", "A",
             "--severity", "minor", "--capture-counts", "2,1,1")
        _rec(d, "none", "--loop", "OV", "--round", "r2", "--token", "B",
             "--severity", "clean", "--capture-counts", "2,2")
        r = _stats(d, "OV")
        check("overlap: ②none-only --loop 查詢仍印重疊段", "重疊" in r.stdout, r.stdout)
        check("overlap: ①f1 佔比正確(2/5=40%)", "2/5" in r.stdout and "40%" in r.stdout, r.stdout)
        check("overlap: 跨輪合併語意標註", "跨輪分布合併" in r.stdout, r.stdout)

    # ③ counts 為字串型(手改帳場景)→ 壞型提示,不靜默算
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _rec(d, "none", "--loop", "OV", "--round", "r1", "--token", "A",
             "--severity", "clean", "--capture-counts", "2,2")
        log = Path(d) / "docs" / ".canary-log.jsonl"
        rows = [_json.loads(l) for l in log.read_text(encoding="utf-8").splitlines() if l.strip()]
        rows[0]["capture_counts"] = "3,2,1"   # 合法 JSON、錯型別
        log.write_text("\n".join(_json.dumps(x, ensure_ascii=False) for x in rows) + "\n",
                       encoding="utf-8")
        r = _stats(d, "OV")
        check("overlap: ③字串型 counts → 壞型提示", "格式不對" in r.stdout, r.stdout)
        check("overlap: ③不靜默納入統計(缺陷數不含該筆)", "3/3" not in r.stdout, r.stdout)

    # ④ 無 counts loop → 無重疊數據、不炸
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _rec(d, "none", "--loop", "OV", "--round", "r1", "--token", "A", "--severity", "clean")
        r = _stats(d, "OV")
        check("overlap: ④無 counts rc0 不炸", r.returncode == 0, r.stderr)
        check("overlap: ④印無重疊數據", "無重疊數據" in r.stdout, r.stdout)

    # ⑤ bool 混入(bool 是 int 子類,isinstance(int) 擋不住——code-loop r1 s2 F1)→ 壞型
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _rec(d, "none", "--loop", "OV", "--round", "r1", "--token", "A",
             "--severity", "clean", "--capture-counts", "2,2")
        log = Path(d) / "docs" / ".canary-log.jsonl"
        rows = [_json.loads(l) for l in log.read_text(encoding="utf-8").splitlines() if l.strip()]
        rows[0]["capture_counts"] = [True, True, False]
        log.write_text("\n".join(_json.dumps(x, ensure_ascii=False) for x in rows) + "\n",
                       encoding="utf-8")
        r = _stats(d, "OV")
        check("overlap: ⑤bool 混入 → 壞型(不得當 1/0 靜默算)", "格式不對" in r.stdout, r.stdout)
        check("overlap: ⑤badtype-only 訊息不說「不帶」", "全部格式不對" in r.stdout, r.stdout)


def t_loop_panel_none_kind():
    """canary 協議停用(2026-08-14,Systems/canary-audit d5):kind=none=無植入輪的純處置帳載體。
    ①none×2 乾淨+高重疊 → 輪有效、rc0(停用後收斂閘不因無 caught 卡死)
    ②none 輪帶 major → rc1 且★敗因必須是嚴重度合取★(2026-08-14 終審 F5 補強:單席 K=2 場景
      rc1 恆成立[差第二輪],只斷 rc 分不出 maxsev 有沒有讀 none 列——把 maxsev 還原成只讀
      caught,rc 照樣 1 但 falsification+ODC 印 ✓;故加斷 stdout 的 ✗ 行才真的釘住)
    ③單席 none → 輪無效 rc1(panel 寬度證據仍要 ≥2 席)
    ④canary-stats 對停用制 loop 印提示而非「無記錄」(終審 F1:文檔點名的升級機械眼不得靜默瞎)
    ⑤gov 對抗層折入帳計 none 輪 findings(終審 F2:只讀 caught 會使一級指標自停用日永凍 0)"""
    import subprocess as _sp

    def _mkvault(d):
        v = Path(d) / "docs" / "y-knowledge"
        (v / "MOC").mkdir(parents=True)
        (v / "MOC" / "i.md").write_text("---\ntype: moc\n---\n", encoding="utf-8")

    def _rec(d, *extra):
        return _sp.run([sys.executable, GRAPHCTL, "canary", "record", *extra],
                       cwd=str(Path(d)), capture_output=True, text=True)

    def _gate(d):
        return _sp.run([sys.executable, GRAPHCTL, "loop", "status", "PN", "--gate", "--panel"],
                       cwd=str(Path(d)), capture_output=True, text=True)

    # ① none×2 乾淨+高重疊 → rc0
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        r = _rec(d, "none", "--loop", "PN", "--round", "r1", "--token", "A",
                 "--severity", "minor", "--capture-counts", "2,2,3")
        check("none: record 接受 kind=none", r.returncode == 0, r.stderr)
        _rec(d, "none", "--loop", "PN", "--round", "r1", "--token", "B", "--severity", "clean")
        r = _gate(d)
        check("none: 2 none+乾淨+高重疊 → rc0(no-canary 制輪有效)", r.returncode == 0,
              f"rc={r.returncode}\n{r.stdout}\n{r.stderr}")
        check("none: 印 no-canary 制字樣", "都記了帳" in r.stdout, r.stdout)

    # ② none 輪帶 major → rc1(嚴重度合取讀 none 列)
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _rec(d, "none", "--loop", "PN", "--round", "r1", "--token", "A",
             "--severity", "major", "--capture-counts", "2,2")
        _rec(d, "none", "--loop", "PN", "--round", "r1", "--token", "B", "--severity", "clean")
        r = _gate(d)
        check("none: 存活 major → rc1(嚴重度合取不得盲掉 none 列)", r.returncode == 1,
              f"rc={r.returncode}\n{r.stdout}")
        check("none: ★敗因=嚴重度合取翻紅★(falsification+ODC 印 ✗;只斷 rc 分不出——F5)",
              "留下的問題嚴不嚴重(最高只能到 minor): ✗" in r.stdout, r.stdout)

    # ③ 單席 none → 輪無效 rc1
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _rec(d, "none", "--loop", "PN", "--round", "r1", "--token", "A",
             "--severity", "clean", "--capture-counts", "2,2")
        r = _gate(d)
        check("none: 單席 → 輪無效 rc1", r.returncode == 1, f"rc={r.returncode}\n{r.stdout}")

    # ④ canary-stats 對停用制 loop 印提示而非「無記錄」(F1)
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _rec(d, "none", "--loop", "PN", "--round", "r1", "--token", "A", "--severity", "clean")
        r = _sp.run([sys.executable, GRAPHCTL, "loop", "canary-stats", "PN"],
                    cwd=str(Path(d)), capture_output=True, text=True)
        check("none: canary-stats 印停用制提示", "停用制" in r.stdout, r.stdout)
        check("none: canary-stats 不印「無記錄」誤導", "無記錄" not in r.stdout, r.stdout)

    # ⑤ gov 對抗層折入帳計 none 輪 findings(F2)
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _rec(d, "none", "--loop", "PN", "--round", "r1", "--token", "A",
             "--severity", "minor", "--findings", "2")
        r = _sp.run([sys.executable, GRAPHCTL, "gov", "--since", "3650"],
                    cwd=str(Path(d)), capture_output=True, text=True)
        check("none: gov 對抗層折入帳計入 none 輪 findings(折入 2 筆)",
              "折入 2 筆" in r.stdout, r.stdout)


def t_canary_round_field():
    """loop 壓縮 T2:canary record --round 留痕欄(panel 一輪 W 筆共享 round-id)。
    帶 --round → 記錄含 round 欄;不帶 → 無此欄(舊記錄格式逐位元不變)。"""
    import json as _json
    with tempfile.TemporaryDirectory() as d:
        vault = Path(d) / "docs" / "x-knowledge"
        (vault / "MOC").mkdir(parents=True)
        (vault / "MOC" / "i.md").write_text("---\ntype: moc\n---\n", encoding="utf-8")
        log = Path(d) / "docs" / ".canary-log.jsonl"

        def _rec(*extra):
            return subprocess.run([sys.executable, GRAPHCTL, "canary", "record", *extra],
                                  cwd=str(Path(d)), capture_output=True, text=True)

        r = _rec("caught", "--loop", "L", "--round", "r1", "--token", "T1")
        check("canary_round: rc0", r.returncode == 0, f"rc={r.returncode} err={r.stderr}")
        recs = [_json.loads(l) for l in log.read_text(encoding="utf-8").splitlines()]
        check("canary_round: 帶 --round 記錄含 round 欄",
              recs[-1].get("round") == "r1", f"rec={recs[-1]}")
        _rec("missed", "--loop", "L2", "--token", "T2")   # 另一個編號:同編號混用輪次會被寫側擋(記帳與迴圈工具小修 d1)
        recs = [_json.loads(l) for l in log.read_text(encoding="utf-8").splitlines()]
        check("canary_round: 不帶 --round 無此欄(向後相容)",
              "round" not in recs[-1], f"rec={recs[-1]}")


def t_capture_counts_from_finders():
    """異質 panel 接線:多 finder(LLM/linter/測試/mutation)的 finding-key → capture_counts。
    各 distinct key 被幾個 finder 找到;finder 內去重、key 正規化(大小寫/空白)。"""
    m = _load_lm()
    f = m._capture_counts_from_finders
    # A 找 {x,y}、B 找 {x,z}、C(linter) 找 {x} → x=3, y=1, z=1
    cc = f([["app.py:10", "app.py:20"], ["app.py:10", "svc.py:5"], ["app.py:10"]])
    check("cc: x 三 finder 都中 → 含 3", 3 in cc, f"cc={cc}")
    check("cc: y/z 各一 finder → 兩個 1", cc.count(1) == 2, f"cc={cc}")
    # 正規化 + finder 內去重:同一 key 大小寫/空白/重複 → 算一次
    cc2 = f([[" App.py:10 ", "app.py:10", "APP.PY:10"]])
    check("cc: finder 內正規化去重 → [1]", cc2 == [1], f"cc2={cc2}")
    check("cc: 空 → []", f([]) == [] and f([[], []]) == [], f"got {f([[],[]])}")
    # 串接 _estimate_remaining_defects:全獨發 → 殘餘>0
    counts = f([["a"], ["b"], ["c"]])
    check("cc: 全獨發餵殘餘估計 >0", m._estimate_remaining_defects(counts) > 0, f"counts={counts}")


def t_loop_capture_counts_cli():
    """CLI `loop capture-counts`:多 --finder → capture_counts + 殘餘估計 + record 建議串。"""
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / ".git").mkdir()
        (Path(d) / "docs" / "x-knowledge" / "MOC").mkdir(parents=True)
        def run(*args):
            return subprocess.run([sys.executable, GRAPHCTL, "loop", "capture-counts", *args],
                                  cwd=str(Path(d)), capture_output=True, text=True)
        # 三 finder,x 被三家都中(含 linter)→ capture_counts 含 3;吐 record 建議串
        r = run("--finder", "app.py:10,app.py:20", "--finder", "app.py:10,svc.py:5",
                "--finder", "app.py:10")
        check("cli cc: rc0", r.returncode == 0, r.stderr)
        check("cli cc: distinct=3", "distinct-findings=3" in r.stdout, r.stdout)
        check("cli cc: capture_counts 含 3", "capture_counts=3" in r.stdout, r.stdout)
        check("cli cc: 吐 --capture-counts 建議", "--capture-counts 3" in r.stdout, r.stdout)
        # 全獨發 → 殘餘 ≥1 → 續跑側
        r2 = run("--finder", "a", "--finder", "b", "--finder", "c")
        check("cli cc: 全獨發=advisory 中性措辭(降級後不再判收斂/續跑)", "僅供參考" in r2.stdout and "續跑側" not in r2.stdout, r2.stdout)
        # 無 finder → 空、殘餘 0、不吐建議串
        r3 = run()
        check("cli cc: 空 rc0", r3.returncode == 0 and "distinct-findings=0" in r3.stdout, r3.stdout)
        check("cli cc: 空不吐建議", "--capture-counts" not in r3.stdout, r3.stdout)


def t_loop_capture_counts_from_pitfalls():
    """`loop capture-counts --from-pitfalls <range>`:自動收割 pitfalls diff 命中成一個確定性
    finder(免手貼),與手動 --finder(LLM reviewer)一起算重疊。這關掉「手動串 linter」那半破口。"""
    import subprocess as sp
    root = Path(tempfile.mkdtemp(prefix="gctl-ccfp-"))
    def git(*a): sp.run(["git", *a], cwd=root, capture_output=True)
    git("init"); git("config", "user.email", "t@t"); git("config", "user.name", "t")
    (root / "app.py").write_text("x = 1\n", encoding="utf-8")
    git("add", "-A"); git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-m", "init")
    # requests.post 無 timeout(第 3 行,資源)+ 迴圈內 query(第 5 行,效能)
    (root / "app.py").write_text(
        "import requests\n"
        "def f(ids):\n"
        "    requests.post('http://x')\n"
        "    for i in ids:\n"
        "        db.execute('SELECT 1')\n", encoding="utf-8")
    git("add", "-A"); git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-m", "c2")
    def cc(*args):
        return sp.run([sys.executable, GRAPHCTL, "loop", "capture-counts", *args],
                      cwd=str(root), capture_output=True, text=True)
    # 手動 finder(LLM reviewer)命中 app.py:3(與 pitfalls 重疊)+ 一個獨發 svc.py:9
    r = cc("--finder", "app.py:3,svc.py:9", "--from-pitfalls", "HEAD~1..HEAD", "--repo", str(root))
    check("ccfp: rc0", r.returncode == 0, r.stderr)
    check("ccfp: 收割了 pitfalls finder", "from-pitfalls" in r.stdout or "收割" in r.stdout, r.stdout)
    # app.py:3 被手動+pitfalls 兩家中 → capture_counts 含 2;app.py:5 與 svc.py:9 各獨發
    check("ccfp: app.py:3 重疊 → 含 2", "capture_counts=2" in r.stdout, r.stdout)
    check("ccfp: 吐 record 建議串", "--capture-counts 2" in r.stdout, r.stdout)
    # git 錯誤 range → rc2、不崩
    r2 = cc("--from-pitfalls", "nonexistent..range", "--repo", str(root))
    check("ccfp: 壞 range → rc2", r2.returncode == 2, f"rc={r2.returncode} {r2.stdout}")


def t_caprecap_estimate():
    """loop 壓縮 T1:capture-recapture 殘餘缺陷估計(Chao1 偏差修正)。
    輸入=各 distinct 缺陷「被 W 審計員中幾個找到」的次數列表。"""
    m = _load_lm()
    f = m._estimate_remaining_defects
    check("caprecap: 全高重疊 → 殘餘≈0", f([3, 2, 2, 3]) == 0.0, f"got {f([3,2,2,3])}")
    check("caprecap: 全獨發 f2=0 不div0 → 6.0", f([1, 1, 1, 1]) == 6.0, f"got {f([1,1,1,1])}")
    check("caprecap: f1=2 f2=2 → ~0.333",
          abs(f([1, 1, 2, 2]) - (2 * 1) / (2 * 3)) < 1e-9, f"got {f([1,1,2,2])}")
    check("caprecap: 空輸入 → 0", f([]) == 0.0, f"got {f([])}")
    check("caprecap: 單一缺陷多人找到 → 0", f([5]) == 0.0, f"got {f([5])}")
