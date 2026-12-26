# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_pr_gate:合併請求在線上也查後盾(Projects/合併前查審查留痕_計劃)。由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve。
# ruff: noqa: F821

_PRG_FEAT = "feat/x"
_PRG_HIGH = "import requests\ndef f():\n    requests.post('http://x')\n"                     # 高風險、有題要表態
_PRG_STD = "async def f(xs, g):\n    for x in xs:\n        await g(x)\n"                          # 標準級、有題要表態
_PRG_PLAIN = "def add(a, b):\n    return a + b\n"                                                 # 標準級、沒有題
_PRG_FOUR = ("code-loop gate", "note-shape gate", "drift check", "note reread reminder")
_PRG_ZERO = "0" * 40


def _prg_lumos(args):
    return subprocess.run([sys.executable, GRAPHCTL, *args], capture_output=True, text=True)


def _prg_write(d, files):
    for rel, text in files.items():
        p = Path(d) / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")


def _prg_init(d):
    for a in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t.t"), ("config", "user.name", "t")):
        _mp_git(d, *a)
    _prg_write(d, {"README.md": "init\n", "shared.py": "A = 1\n\n\n\n\n\nB = 1\n", "docs/demo-knowledge/Systems/說明.md": "# 說明\n"})
    _mp_commit_all(d, "init")


def _prg_record(d, answer=True, review=True, commit=True):
    """照真實流程在目前分支記表態與審查留痕,再把帳本提交。"""
    if answer:
        _answer_stack_questions(d)
    if review:
        r = _prg_lumos(["code-loop", "pass", "--note", "審過了", "--repo", str(d)])
        assert r.returncode == 0, r.stdout + r.stderr
    if commit and _mp_git(d, "status", "--porcelain"):
        _mp_commit_all(d, "chore(lumos): 記錄代碼審通過")


def _prg_branch(d, files, name=_PRG_FEAT, **rec):
    _mp_git(d, "checkout", "-q", "-b", name, "main")
    _prg_write(d, files)
    _mp_commit_all(d, "feat: 改程式")
    if rec.pop("record", True):
        _prg_record(d, **rec)


def _prg_mainline(d, files):
    """主線多一個提交,回到分支。"""
    _mp_git(d, "checkout", "-q", "main")
    _prg_write(d, files)
    sha = _mp_commit_all(d, "主線前進")
    _mp_git(d, "checkout", "-q", _PRG_FEAT)
    return sha


def _prg_ci(d, event="pull_request", base="main"):
    """照 GitHub 的做法:把分支合進目標得到合併提交,開一份乾淨複本取出它 → (複本, 事件內容)。
    event="push":同一個合併提交已經是遠端主線的頂端。"""
    head, p1 = _mp_git(d, "rev-parse", _PRG_FEAT), _mp_git(d, "rev-parse", base)
    _mp_git(d, "checkout", "-q", "--detach", base)
    _mp_git(d, "merge", "-q", "--no-ff", "-m", "Merge pull request", head)
    m = _mp_git(d, "rev-parse", "HEAD")
    assert _mp_git(d, "rev-list", "--parents", "-n", "1", m).split() == [m, p1, head], "前置:合併提交的兩個母不對"
    if event == "push":
        _mp_git(d, "update-ref", f"refs/heads/{base}", m)
    c = tempfile.mkdtemp(prefix="gctl-prgate-")
    subprocess.run(["git", "clone", "-q", str(d), c], capture_output=True, check=True)
    _mp_git(c, "checkout", "-q", "--detach", m)
    for b in _mp_git(c, "for-each-ref", "--format=%(refname:short)", "refs/heads").split():
        _mp_git(c, "branch", "-q", "-D", b)
    _mp_git(c, "branch", "-q", "--track", base, f"origin/{base}")
    _prg_link(c)
    pr = event == "pull_request"
    return c, {"github.event_name": event, "github.ref_type": "branch", "github.sha": m, "github.event.before": "" if pr else p1,
               "github.ref_name": "7/merge" if pr else base, "github.event.pull_request.head.sha": head if pr else "",
               "github.base_ref": base if pr else "", "github.event.repository.default_branch": base,
               "GITHUB_REF": "refs/pull/7/merge" if pr else f"refs/heads/{base}"}


def _prg_link(c):
    """複本裡放一支指向受測主程式的連結(不進版控)。"""
    (Path(c) / "scripts").mkdir(exist_ok=True)
    if not (Path(c) / "scripts" / "lumos").exists():
        (Path(c) / "scripts" / "lumos").symlink_to(GRAPHCTL)
    with (Path(c) / ".git" / "info" / "exclude").open("a", encoding="utf-8") as fh:
        fh.write("/scripts/lumos\n")


def _prg_ci_text():
    _need_src(".github/workflows/ci.yml")
    return (Path(GRAPHCTL).resolve().parent.parent / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")


def _prg_expr(expr, ctx):
    """流程檔的 ${{ }} 或 if 裡的運算式 → 值。只認這裡用到的寫法,認不得就丟例外。"""
    import re as _re
    py = _re.sub(r"(?:github|steps)\.[A-Za-z_.]+", lambda m: f"ctx[{m.group(0)!r}]", expr.strip())
    py = py.replace("&&", " and ").replace("||", " or ")
    return eval(py, {"__builtins__": {}}, {"ctx": ctx})      # 內容是自己 repo 的流程檔


def _prg_step_parts(block):
    """一個步驟的原文 → {id, if, env, run, 其他鍵…}(步驟縮排不拘,鍵比步驟深 2 格、內容再深 2 格)。"""
    import re as _re
    import textwrap as _tw
    lines = block.split("\n")
    ind = len(lines[0]) - len(lines[0].lstrip()) + 2
    out, i = {"env": {}}, 0
    lines[0] = " " * ind + lines[0].lstrip()[2:]
    while i < len(lines):
        m = _re.match(r" {%d}([A-Za-z-]+):\s*(.*)$" % ind, lines[i])
        i += 1
        if not m:
            continue
        kids = []
        while i < len(lines) and (not lines[i].strip() or len(lines[i]) - len(lines[i].lstrip()) > ind):
            kids.append(lines[i])
            i += 1
        if m.group(1) == "env":
            for k in kids:
                e = _re.match(r"\s+([A-Z_]+):\s*(.*?)(?:\s+#.*)?$", k)
                if e:
                    out["env"][e.group(1)] = e.group(2).strip().strip('"')
        elif m.group(1) == "run":
            out["run"] = _tw.dedent("\n".join(kids)) if m.group(2).strip() == "|" else m.group(2)
        else:
            out[m.group(1)] = m.group(2).strip()
    return out


def _prg_gate_steps():
    """真的流程檔後盾工作裡,算範圍那步與四道後盾 → [(名稱, 步驟內容)…](照檔裡的順序)。"""
    jobs = _ci_job_steps(_prg_ci_text())
    want = ("range", *_PRG_FOUR)
    got = [(n, _prg_step_parts(jobs["gates"][n])) for n in jobs["gates#order"]]
    return [(n, p) for n, p in got if p.get("id") == "range" or n.startswith(want)]


def _prg_run(c, ctx, steps=None, only=None, env=None):
    """在複本裡照順序跑步驟的原文,紅了就停(跟 Actions 一樣) → {步驟簡稱: (離開碼, 輸出)}。"""
    import os as _os
    ctx, res = dict(ctx), {}
    shim = Path(tempfile.mkdtemp(prefix="gctl-prgate-py-"))
    for n in ("python", "python3"):
        (shim / n).write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n', encoding="utf-8")
        (shim / n).chmod(0o755)
    base = {k: v for k, v in _os.environ.items() if not k.startswith(("GIT_", "LUMOS_SKIP"))}
    base.update(PATH=f"{shim}:{base.get('PATH', '')}", GITHUB_REF=ctx["GITHUB_REF"], CI="true", GITHUB_ACTIONS="true", **(env or {}))
    for name, p in (steps if steps is not None else _prg_gate_steps()):
        short = "range" if p.get("id") == "range" else next((w for w in _PRG_FOUR if name.startswith(w)), name)
        if only and short not in only:
            continue
        if "if" in p and not _prg_expr(p["if"], ctx):
            res[short] = (None, "略過")
            continue
        out_file = shim / "out"
        out_file.write_text("", encoding="utf-8")
        e = dict(base, GITHUB_OUTPUT=str(out_file))
        for k, v in p["env"].items():
            e[k] = str(_prg_expr(v[3:-2], ctx)) if v.startswith("${{") else v
        r = subprocess.run(["bash", "-e", "-c", p["run"]], cwd=c, capture_output=True, text=True, env=e, timeout=120)
        res[short] = (r.returncode, r.stdout + r.stderr)
        if p.get("id"):
            for ln in out_file.read_text(encoding="utf-8").splitlines():
                k, _, v = ln.partition("=")
                ctx[f"steps.{p['id']}.outputs.{k}"] = v
        if r.returncode != 0 and p.get("continue-on-error") != "true":
            break
    return res


def _prg_review(d, **kw):
    """合併請求形狀,只跑到審查留痕那一步 → (離開碼, 輸出)。算範圍那步紅了就回它的。"""
    c, ctx = _prg_ci(d, **kw)
    res = _prg_run(c, ctx, only=("range", "code-loop gate"))
    if "code-loop gate" not in res:
        return 99, "沒跑到審查留痕那一步:" + str(res)
    return res["code-loop gate"]


def _prg_order(out, *words):
    """這幾個詞照順序出現。"""
    at = -1
    for w in words:
        at = out.find(w, at + 1)
        if at < 0:
            return False
    return True


def t_pr_gate_review_record():
    """[合併前查審查留痕 S1] 合併請求形狀跑流程檔原文:缺留痕 → 紅並講缺什麼;紀錄齊全 → 過。
    翻紅釘:那步加回只在推送跑 → ①紅;候選不濾主線舊紀錄 → ①紅。"""
    print("t_pr_gate_review_record")
    with tempfile.TemporaryDirectory() as d:
        _prg_init(d)
        _prg_branch(d, {"old.py": _PRG_HIGH}, name="feat/old")       # 主線上有別的合併請求的舊紀錄
        _mp_git(d, "checkout", "-q", "main")
        _mp_git(d, "merge", "-q", "--ff-only", "feat/old")          # 快轉:舊紀錄那版落在這個分支往回 20 個提交內
        _prg_branch(d, {"app.py": _PRG_HIGH}, review=False)
        rc, out = _prg_review(d)
        check("①高風險、沒有留痕 → 紅、講找不到紀錄與要跑的指令、不拿別人的舊紀錄講", rc == 1 and "找不到紀錄" in out and "lumos code-loop pass" in out
              and "feat/old" not in out and "過時" not in out and _prg_order(out, "lumos code-loop pass", "提交帳本"), f"{rc} {out[-1500:]}")
        _mp_git(d, "checkout", "-q", _PRG_FEAT)
        _prg_record(d, answer=False)
        rc, out = _prg_review(d)
        check("②補上留痕 → 過", rc == 0, f"{rc} {out[-1500:]}")


def t_pr_gate_ledger_uncommitted():
    """[合併前查審查留痕 S1] 留痕記了、帳本沒提交 → 紅,第一個可能就講帳本沒提交。"""
    print("t_pr_gate_ledger_uncommitted")
    with tempfile.TemporaryDirectory() as d:
        _prg_init(d)
        _prg_branch(d, {"app.py": _PRG_HIGH}, commit=False)
        _mp_git(d, "stash", "-q", "--include-untracked")
        rc, out = _prg_review(d)
        check("③記了但帳本沒提交 → 紅、第一個可能就是帳本沒提交", rc == 1 and _prg_order(out, "找不到紀錄", "帳本沒提交", "沒記過"), f"{rc} {out[-1500:]}")


def t_pr_gate_tiers_need_record():
    """[合併前查審查留痕 S1] 沒有紀錄時照等級分:沒有題的標準級、只改文件 → 過;標準級有題 → 紅、只叫人做表態。"""
    print("t_pr_gate_tiers_need_record")
    for label, files, rec, want in (("④沒有題的標準級 → 過", {"add.py": _PRG_PLAIN}, False, 0), ("⑤只改文件 → 過", {"README.md": "改\n"}, False, 0),
                                    ("⑥標準級有題、沒表態 → 紅", {"job.py": _PRG_STD}, False, 1)):
        with tempfile.TemporaryDirectory() as d:
            _prg_init(d)
            _prg_branch(d, files, record=rec)
            rc, out = _prg_review(d)
            check(label, rc == want, f"{rc} {out[-1200:]}")
            if want:
                check("⑥b 標準級只叫人做表態,不叫人走審查", "--dispositions-template" in out and "code-loop pass" not in out, out[-1500:])
    with tempfile.TemporaryDirectory() as d:
        _prg_init(d)
        _prg_write(d, {".lumos/risk-paths.json": '{"paths": ["core/**"]}'})
        _mp_commit_all(d, "宣告敏感路徑")
        _prg_branch(d, {"core/add.py": _PRG_PLAIN}, record=False)
        rc, out = _prg_review(d)
        check("⑦高風險、沒有題 → 紅、只叫人走審查,不叫人做表態", rc == 1 and "code-loop pass" in out and "--dispositions-template" not in out, f"{rc} {out[-1500:]}")


def t_pr_gate_code_after_review():
    """[合併前查審查留痕 S2] 留痕之後自己又改了程式 → 紅、講審過後程式又改、只點名自己改的檔(主線帶來的不列)。
    翻紅釘:自己改的檔改用內容比主線 → ②④紅。"""
    print("t_pr_gate_code_after_review")

    def only_app(rc, out, name="app.py"):
        return rc == 1 and "審過後程式又改" in out and name in out and "main_only.py" not in out and _prg_order(out, "重審", "提交帳本")
    with tempfile.TemporaryDirectory() as d:
        _prg_init(d)
        _prg_branch(d, {"app.py": _PRG_HIGH})
        _prg_write(d, {"app.py": _PRG_HIGH + "    return 1\n"})
        _mp_commit_all(d, "又改")
        rc, out = _prg_review(d)
        check("①審完又改一支", only_app(rc, out), f"{rc} {out[-1500:]}")
        _mp_git(d, "checkout", "-q", _PRG_FEAT)
        _prg_mainline(d, {"main_only.py": "M = 1\n", "shared.py": "A = 2\n\n\n\n\n\nB = 1\n"})
        _mp_git(d, "merge", "-q", "--no-edit", "main")
        rc, out = _prg_review(d)
        check("②又接了主線 → 照樣只點名自己改的", only_app(rc, out) and "shared.py" not in out, f"{rc} {out[-1500:]}")
        _mp_git(d, "checkout", "-q", _PRG_FEAT)
        _prg_record(d, review=False)
        rc, out = _prg_review(d)
        check("③只重做表態沒重記留痕 → 照樣講審過後又改", only_app(rc, out), f"{rc} {out[-1500:]}")
    with tempfile.TemporaryDirectory() as d:
        _prg_init(d)
        _prg_branch(d, {"app.py": _PRG_HIGH, "shared.py": "A = 1\n\n\n\n\n\nB = 9\n"})
        _mp_git(d, "checkout", "-q", "main", "--", "shared.py")
        _mp_commit_all(d, "退回主線版")
        rc, out = _prg_review(d)
        check("④記完後把一支檔退回主線版本 → 點名那支", only_app(rc, out, "shared.py"), f"{rc} {out[-1500:]}")


def t_pr_gate_case_picks_latest_of_kind():
    """[合併前查審查留痕 S2] 有好幾筆紀錄時,拿被擋那一道自己的最新一筆比:重做過表態之後才改的檔才點名;git 太舊或出錯時照實講分不出、判不清。
    翻紅釘:改拿最舊一筆、或不分種類 → ①紅;舊版 git 那條改成其他 → ②紅。"""
    print("t_pr_gate_case_picks_latest_of_kind")
    m = _load_lumos_inproc()
    with tempfile.TemporaryDirectory() as d:
        _prg_init(d)
        _prg_branch(d, {"app.py": _PRG_HIGH})
        _prg_write(d, {"early.py": "E = 1\n"})
        _mp_commit_all(d, "先改一支")
        _prg_record(d, review=False)
        _prg_write(d, {"late.py": "L = 1\n"})
        _mp_commit_all(d, "再改一支")
        c, ctx = _prg_ci(d)
        rng, sha = f"{_mp_git(d, 'rev-parse', 'main')}..{ctx['github.sha']}", ctx["github.sha"]

        def case(kind, git=None):
            real = m._lens_git
            m._lens_git = git(real) if git else real
            try:
                return m._codeloop_merge_case(c, sha, rng, "main", {"reason_kind": kind, "tier": "high"})
            finally:
                m._lens_git = real

        def broken(rc, err):
            def make(real):
                return lambda root, *a, **k: (subprocess.CompletedProcess(a, rc, b"", err) if a[0] == "log" else real(root, *a, **k))
            return make
        got = case("dispositions")
        check("①表態擋下 → 只點名最後一次表態之後改的檔", got["case"] == "changed" and got["files"] == ["late.py"], str(got))
        got = case("review")
        check("①b 留痕擋下 → 從留痕那版算,兩支都點名", got["files"] == ["early.py", "late.py"], str(got))
        got = case("review", broken(128, b"fatal: unrecognized argument: --remerge-diff"))
        check("②git 太舊 → 講分不出是自己改的還是主線帶來的", got["case"] == "changed_unknown" and "分不出" in m._cl_case_head(got), str(got))
        got = case("review", broken(128, b"fatal: bad object"))
        check("③git 出錯 → 講判不清、不猜種類", got["case"] == "undecided" and "判不清" in m._cl_case_head(got), str(got))
        def no_refs(real):
            return lambda root, *a, **k: (None if a[0] == "for-each-ref" else real(root, *a, **k))
        got = case("review", no_refs)
        check("③b 讀不到遠端主線 → 講判不清,不當成還沒合進去", got["case"] == "undecided" and "主線" in str(got["why"]), str(got))
        check("④擋下的是別道 → 不分類", case("lint_new") is None, "")
        for n in ("s1", "s2"):
            _mp_git(d, "checkout", "-q", "-b", n, _PRG_FEAT)
            _prg_write(d, {f"{n}.py": "S = 1\n"})
            _mp_commit_all(d, n)
        _mp_git(d, "checkout", "-q", _PRG_FEAT)
        tree = _mp_git(d, "rev-parse", "s2^{tree}")
        octo = _mp_git(d, "commit-tree", tree, "-p", _PRG_FEAT, "-p", "s1", "-p", "s2", "-m", "一次合兩個分支")
        _mp_git(d, "reset", "-q", "--hard", octo)
        c, ctx = _prg_ci(d)
        rng, sha = f"{_mp_git(d, 'rev-parse', 'main')}..{ctx['github.sha']}", ctx["github.sha"]
        got = case("review")
        check("⑤一次合了三個以上的分支 → 講分不出,不把 git 的警告當檔名", got["case"] == "changed_unknown", str(got))


def t_pr_gate_other_reason_commands():
    """[合併前查審查留痕 S4] 紀錄在、也跟上主線,但那一道本身沒過(證據寫錯、留痕被判不算數)→ 講原本的原因,指令照樣用使用者照得做的寫法。
    翻紅釘:不像那幾種時退回印原本的訊息 → 紅。"""
    print("t_pr_gate_other_reason_commands")
    m = _load_lumos_inproc()
    with tempfile.TemporaryDirectory() as d:
        _prg_init(d)
        _prg_branch(d, {"job.py": _PRG_STD}, record=False)
        r = _prg_lumos(["pitfalls", "--diff", "main..HEAD", "--dispositions-template", "--repo", d])
        ans = __import__("json").loads(r.stdout)
        for v in ans.values():
            if isinstance(v, dict) and v.get("status") == "":
                v.update(status="satisfied", evidence="nofile.py:99")
        with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8") as fh:
            __import__("json").dump(ans, fh)
            fh.flush()
            r = _prg_lumos(["code-loop", "dispositions", fh.name, "--repo", d])
        assert r.returncode == 0, r.stdout + r.stderr
        _mp_commit_all(d, "記表態")
        rc, out = _prg_review(d)
        merge = _prg_ci(d)[1]["github.sha"]
        check("①表態的證據寫錯 → 紅、講是哪一個證據", rc == 1 and "nofile.py:99" in out, f"{rc} {out[-1800:]}")
        tail = out[out.find("擋下:"):]
        check("①b 指令用佔位寫法,不叫人拿合併提交、不記到主線名下", "<遠端>/main..HEAD --dispositions-template" in tail and "--branch" not in tail
              and merge[:12] not in tail and _prg_order(tail, "--dispositions-template", "提交帳本"), tail[-1800:])
        check("①c 標準級不叫人走審查", "code-loop pass" not in tail, tail[-1800:])
    with tempfile.TemporaryDirectory() as d:
        _prg_init(d)
        _prg_branch(d, {"app.py": _PRG_HIGH})
        c, ctx = _prg_ci(d)
        rng = f"{_mp_git(d, 'rev-parse', 'main')}..{ctx['github.sha']}"
        got = m._codeloop_merge_case(c, ctx["github.sha"], rng, "main", {"reason_kind": "review", "tier": "high", "reason": "留痕綁的判定沒過\n::x"})
        check("②留痕那一道 → 講原本的原因、叫人重記留痕", got["case"] == "other" and "留痕綁的判定沒過" in m._cl_case_head(got)
              and "\n" not in m._cl_case_head(got) and "code-loop pass" in str(m._cl_case_record_steps(got)), str(got))
        got = m._codeloop_merge_case(c, ctx["github.sha"], rng, "main", {"reason_kind": "dispositions", "tier": "high", "reason": "表態不完整"})
        check("③高風險、只有表態那一道沒過 → 不叫人重記留痕", got["case"] == "other" and "code-loop pass" not in str(m._cl_case_record_steps(got)), str(got))


def t_pr_gate_answers_and_review_both_missing():
    """[合併前查審查留痕 S1] 高風險、擋下的是表態那一道,而留痕也沒有或已經過時 → 一次把兩件都叫人做,不要修完一個又紅一個。
    翻紅釘:表態那一道沒過就一律不提留痕 → ①③④紅;一律提 → ②紅;不看留痕那版有沒有包含主線 → ③紅;不看之後改了什麼 → ④紅。"""
    print("t_pr_gate_answers_and_review_both_missing")
    m = _load_lumos_inproc()
    m._codeloop_guard_verdict.last_dispositions = {"applicable": 1, "problems": []}
    with tempfile.TemporaryDirectory() as d:
        _prg_init(d)

        def _look(label, review):
            c, ctx = _prg_ci(d)
            got = m._codeloop_merge_case(c, ctx["github.sha"], f"{_mp_git(d, 'rev-parse', 'main')}..{ctx['github.sha']}", "main",
                                         {"reason_kind": "dispositions", "tier": "high", "reason": "表態不完整"})
            _mp_git(d, "checkout", "-q", _PRG_FEAT)
            steps = str(m._cl_case_record_steps(got))
            check(label, got["case"] == "other" and ("code-loop pass" in steps) == review
                  and _prg_order(steps, "--dispositions-template", *(["走審查迴圈", "code-loop pass"] if review else []), "提交帳本"), str(got) + steps)
        _prg_branch(d, {"app.py": _PRG_HIGH}, review=False)
        _look("①沒有留痕 → 表態與審查都叫人做", True)
        _prg_record(d, answer=False)
        reviewed = _mp_git(d, "rev-parse", "HEAD")
        _look("②留痕還有效 → 只叫人做表態", False)
        _prg_mainline(d, {"other.txt": "主線前進\n"})
        _mp_git(d, "merge", "-q", "--no-edit", "main")
        _prg_record(d, review=False)
        _look("③留痕之後接了主線、只重做表態 → 兩件都叫人做", True)
        _mp_git(d, "checkout", "-q", "main")
        _mp_git(d, "reset", "-q", "--hard", "HEAD~1")
        _mp_git(d, "checkout", "-q", "-B", _PRG_FEAT, reviewed)
        _prg_write(d, {"app.py": _PRG_HIGH + "\n\nX = 1\n"})
        _mp_commit_all(d, "再改一次")
        _prg_record(d, review=False)
        _look("④留痕之後改過程式、只重做表態 → 兩件都叫人做", True)


def t_pr_gate_mainline_merged_needs_rerecord():
    """[合併前查審查留痕 S3] 留痕之後只接了主線 → 照舊紅,講是接主線造成的、要重做表態與重記;接的時候手動多改一行就算自己改的。
    翻紅釘:只接主線改成放行 → ①紅。"""
    print("t_pr_gate_mainline_merged_needs_rerecord")
    with tempfile.TemporaryDirectory() as d:
        _prg_init(d)
        _prg_branch(d, {"app.py": _PRG_HIGH, "shared.py": "A = 1\n\n\n\n\n\nB = 9\n"})
        _prg_mainline(d, {"shared.py": "A = 2\n\n\n\n\n\nB = 1\n", "main_only.py": "M = 1\n"})
        _mp_git(d, "merge", "-q", "--no-edit", "main")
        rc, out = _prg_review(d)
        check("①只接主線(兩邊都改過同一支檔)→ 紅、講是接主線、印重做表態與重記", rc == 1 and "記完後只接了主線" in out and "審過後程式又改" not in out
              and _prg_order(out, "--dispositions-template", "code-loop pass", "提交帳本"), f"{rc} {out[-1800:]}")
        _mp_git(d, "checkout", "-q", _PRG_FEAT)
        _prg_write(d, {"shared.py": "A = 2\n\n\nX = 1\n\n\nB = 9\n"})
        _mp_git(d, "commit", "-q", "-a", "--amend", "--no-edit")
        rc, out = _prg_review(d)
        check("②接主線時手動多改一行 → 算自己改的、點名那支", rc == 1 and "審過後程式又改" in out and "shared.py" in out and "main_only.py" not in out,
              f"{rc} {out[-1500:]}")


def t_pr_gate_range_unresolved():
    """[合併前查審查留痕 S4] 取出的提交對不上、歷史不完整、目標不是主線、事件不認得 → 算範圍那步紅、講是哪一條、標準輸出是空的。
    翻紅釘:逐條拿掉 ci-range 的核對 → 對應那列紅。"""
    print("t_pr_gate_range_unresolved")
    with tempfile.TemporaryDirectory() as d:
        _prg_init(d)
        _prg_branch(d, {"app.py": _PRG_PLAIN}, record=False)
        c, ctx = _prg_ci(d)
        m, head, p1 = ctx["github.sha"], ctx["github.event.pull_request.head.sha"], _mp_git(d, "rev-parse", "main")

        def ask(repo=c, **over):
            a = {"event": "pull_request", "ref-type": "branch", "sha": m, "before": "", "branch": "7/merge", "pr-head": head, "base-ref": "main",
                 "mainline": "main", **{k.replace("_", "-"): v for k, v in over.items()}}
            return _prg_lumos(["ci-range", "--repo", str(repo), *[x for k, v in a.items() if v is not None for x in (f"--{k}", v)]])
        r = ask()
        check("①對得上 → 三行:起點是第一個母、版本是合併提交、分支是主線", r.returncode == 0
              and r.stdout.split("\n") == [f"before={p1}", f"sha={m}", "branch=main", ""], r.stdout + r.stderr)
        r = ask(event="push", sha=m, before="", branch="main", pr_head="", base_ref="")
        check("②推主線、沒有前一版 → 起點 40 個 0", r.returncode == 0 and r.stdout == f"before={_PRG_ZERO}\nsha={m}\nbranch=main\n", r.stdout + r.stderr)
        sh = tempfile.mkdtemp(prefix="gctl-prgate-sh-")
        subprocess.run(["git", "clone", "-q", "--depth", "1", f"file://{d}", sh], capture_output=True, check=True)
        _prg_link(sh)
        wrong = _mp_git(d, "rev-parse", f"{_PRG_FEAT}^")
        _mp_git(c, "update-ref", "refs/remotes/origin/main", wrong + "^0")
        cases = [("淺層複本", ask(repo=sh), "歷史"), ("第二個母不是這個合併請求的頂端", ask(pr_head=wrong), "頂端"),
                 ("事件不認得", ask(event="schedule"), "事件"), ("標籤推送", ask(event="push", ref_type="tag", branch="v1"), "標籤"),
                 ("推的不是主線", ask(event="push", branch="feat/x"), "主線"), ("目標不是主線", ask(base_ref="dev"), "關掉再重開"),
                 ("取出的不是事件講的提交", ask(sha=head), "不是這次事件講的")]
        _mp_git(c, "update-ref", "refs/remotes/origin/main", _mp_git(c, "commit-tree", f"{m}^{{tree}}", "-m", "別的歷史"))
        cases.append(("第一個母不在主線歷史裡", ask(), "主線"))
        _mp_git(c, "update-ref", "refs/remotes/origin/main", p1)
        _mp_git(c, "checkout", "-q", "--detach", head)
        cases.append(("只有一個母", ask(sha=head), "兩個母"))
        tree = f"{m}^{{tree}}"
        oct_ = _mp_git(c, "commit-tree", tree, "-p", p1, "-p", head, "-p", f"{m}^1", "-m", "三個母")
        if len(_mp_git(c, "rev-list", "--parents", "-n", "1", oct_).split()) != 4:      # git 會去掉重複的母
            extra = _mp_git(c, "commit-tree", tree, "-m", "根")
            oct_ = _mp_git(c, "commit-tree", tree, "-p", p1, "-p", head, "-p", extra, "-m", "三個母")
        _mp_git(c, "checkout", "-q", "--detach", oct_)
        cases.append(("三個母", ask(sha=oct_), "兩個母"))
        for label, r, word in cases:
            check(f"③{label} → 1、講是哪一條、標準輸出是空的", r.returncode == 1 and r.stdout == "" and word in r.stderr, f"{r.returncode} {r.stdout}{r.stderr}")
        for label, r in (("合併請求少了頂端", ask(pr_head="")), ("合併請求少了目標", ask(base_ref="")), ("推送少了版本", ask(event="push", sha=""))):
            check(f"④{label} → 2", r.returncode == 2 and r.stdout == "", f"{r.returncode} {r.stdout}{r.stderr}")
        res = _prg_run(sh, ctx)
        check("⑤流程檔那一步紅了,後面四步不跑", list(res) == ["range"] and res["range"][0] == 1, str(res)[-800:])


def _prg_wiring_step(name, step):
    """四步與算範圍那步共同的條件:沒有 if、失敗要紅(只提醒的那步除外)→ 問題清單。"""
    soft = name.startswith("note reread")
    out = [f"{name} 有條件"] if "if" in step else []
    if soft:
        return out
    if "continue-on-error" in step:
        out.append(f"{name} 失敗也算過")
    fake = tempfile.mkdtemp(prefix="gctl-prgate-fake-")
    (Path(fake) / "python").write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    (Path(fake) / "python").chmod(0o755)
    _mp_git(fake, "init", "-q")
    r = subprocess.run(["bash", "-e", "-c", step["run"].replace("git fetch", "true ")], cwd=fake, capture_output=True, text=True,
                       env={"PATH": f"{fake}:{_os_mod.environ['PATH']}", "GITHUB_OUTPUT": "/dev/null", "GITHUB_REF": "x"}, timeout=30)
    if r.returncode == 0:
        out.append(f"{name} 指令失敗卻是綠的")
    return out


def _prg_wiring_values(names, steps):
    """各步從哪裡拿值 → 問題清單。names[0] 是算範圍那步,names[1] 是審查留痕那步。"""
    run, out = steps[names[0]].get("run", ""), []
    if "ci-range" not in run or "GITHUB_OUTPUT" not in run:
        out.append("算範圍那步沒叫 ci-range 或沒交出結果")
    if "${{" in run:
        out.append("事件字串直接拼進指令")
    want = {"BEFORE": "${{ steps.range.outputs.before }}", "SHA": "${{ steps.range.outputs.sha }}"}
    out += [f"{n} 不從算範圍那步拿值" for n in names[1:] if any(steps[n]["env"].get(k) != v for k, v in want.items())]
    if steps[names[1]]["env"].get("BRANCH") != "${{ steps.range.outputs.branch }}" or "--strict" not in steps[names[1]]["run"]:
        out.append("審查留痕那步沒帶分支或嚴格旗標")
    return out


def _prg_wiring_problems(text):
    """流程檔原文 → 後盾接線的問題清單(空的=沒問題)。"""
    import re as _re
    jobs = _ci_job_steps(text)
    order, steps = jobs["gates#order"], {n: _prg_step_parts(b) for n, b in jobs["gates"].items()}
    job = text[text.index("\n  gates:\n"):text.index("\n  all-green:\n")]
    out = [w for w in ("defaults:", "shell:") if _re.search(rf"(?m)^\s*{w}", job) or _re.search(rf"(?m)^{w}", text)]
    hits = [[n for n in order if steps[n].get("id") == "range"], *([n for n in order if n.startswith(w)] for w in _PRG_FOUR)]
    if any(len(h) != 1 for h in hits):
        return [*out, f"算範圍那步或四道後盾不是剛好一個:{hits}"]
    names = [h[0] for h in hits]
    if [order.index(n) for n in names] != sorted(order.index(n) for n in names):
        out.append("順序不對")
    return out + _prg_wiring_values(names, steps) + [p for n in names for p in _prg_wiring_step(n, steps[n])]


def t_pr_gate_wiring():
    """[合併前查審查留痕 S6] 真的流程檔:算範圍那步在四步之前,四步兩種事件都跑、都從它拿值,除了只提醒的那步,失敗會讓後盾工作紅、檢查全綠也紅。
    每一種接錯都要抓得到(改壞副本)。"""
    print("t_pr_gate_wiring")
    ci = _prg_ci_text()

    problems = _prg_wiring_problems
    check("①真的流程檔接線沒問題", problems(ci) == [], str(problems(ci)))
    cl = "      - name: code-loop gate"
    head = ci.index(cl)
    line = ci[head:ci.index("\n", head)]
    rng = "BEFORE: ${{ steps.range.outputs.before }}"
    breaks = [("加回只在推送跑", ci.replace(line, line + "\n        if: github.event_name == 'push'")),
              ("失敗也算過", ci.replace(line, line + "\n        continue-on-error: true")),
              ("換掉執行外殼", ci.replace(line, line + "\n        shell: bash {0}")),
              ("不從算範圍那步拿值", ci.replace(rng, "BEFORE: ${{ github.event.before }}", 1)),
              ("拿掉嚴格旗標", ci.replace("code-loop check --strict ", "code-loop check ")),
              ("指令失敗被吞掉", ci.replace("|| {", "|| true || {")),
              ("算範圍那步改名", ci.replace("        id: range\n", ""))]
    for label, bad in breaks:
        check(f"②改壞「{label}」有套上而且抓得到", bad != ci and problems(bad) != [], str(problems(bad)))
    import importlib.util as _iu
    spec = _iu.spec_from_file_location("_prg_ag", Path(GRAPHCTL).resolve().parent / "ci_all_green.py")
    ag = _iu.module_from_spec(spec)
    spec.loader.exec_module(ag)
    ok = {"security_tag": "skipped", "prep": "success", "shards": "success", "gates": "success"}

    def green(**over):
        needs = {k: {"result": v, "outputs": {"suite": "full"} if k == "prep" else {}} for k, v in dict(ok, **over).items()}
        return ag.problems(ag.read_jobs(Path(GRAPHCTL).resolve().parent.parent / ".github/workflows/ci.yml"), needs, "pull_request", "branch")
    check("③後盾工作紅 → 檢查全綠紅", green() == [] and any("gates" in x for x in green(gates="failure")), str(green()) + str(green(gates="failure")))


def t_pr_gate_behind_mainline():
    """[合併前查審查留痕 S9] 沒跟上主線 → 紅,一次講完接主線到提交帳本;沒有紀錄、標準級有題、已經在主線上三種說法各不同。
    翻紅釘:沒跟上不排第一 → ②紅。"""
    print("t_pr_gate_behind_mainline")
    with tempfile.TemporaryDirectory() as d:
        _prg_init(d)
        _prg_branch(d, {"app.py": _PRG_HIGH})
        miss = _prg_mainline(d, {"main_only.py": "M = 1\n"})
        rc, out = _prg_review(d)
        check("①有紀錄 → 講缺哪個主線提交、完整順序、舊紀錄會失效", rc == 1 and "沒跟上主線" in out and miss[:8] in out and "失效" in out
              and _prg_order(out, "git merge", "--dispositions-template", "code-loop pass", "提交帳本"), f"{rc} {out[-1800:]}")
        rc, out = _prg_review(d, event="push")
        check("①b 已經合進主線 → 種類照講,下一步是補審、有問題另開合併請求", rc == 1 and "沒跟上主線" in out and "已經合進主線" in out
              and "另開合併請求" in out and "git merge" not in out, f"{rc} {out[-1800:]}")
    with tempfile.TemporaryDirectory() as d:
        _prg_init(d)
        _prg_branch(d, {"app.py": _PRG_HIGH}, record=False)
        _prg_mainline(d, {"main_only.py": "M = 1\n"})
        rc, out = _prg_review(d)
        check("②沒有紀錄 → 講沒跟上主線、接完再走審查、不說舊紀錄失效", rc == 1 and "沒跟上主線" in out and "失效" not in out
              and _prg_order(out, "git merge", "code-loop pass", "提交帳本"), f"{rc} {out[-1800:]}")
    with tempfile.TemporaryDirectory() as d:
        _prg_init(d)
        _prg_branch(d, {"job.py": _PRG_STD}, review=False)
        _prg_mainline(d, {"main_only.py": "M = 1\n"})
        rc, out = _prg_review(d)
        check("③標準級有題、表態齊 → 紅、只叫人接主線與重做表態", rc == 1 and "沒跟上主線" in out and "code-loop pass" not in out
              and _prg_order(out, "git merge", "--dispositions-template", "提交帳本"), f"{rc} {out[-1800:]}")


def t_pr_gate_low_tiers_pass_when_behind():
    """[合併前查審查留痕 S10] 沒跟上主線,但不是高風險、也沒有題要表態 → 過。"""
    print("t_pr_gate_low_tiers_pass_when_behind")
    for label, files in (("沒有題的標準級", {"add.py": _PRG_PLAIN}), ("只改測試", {"tests/test_a.py": "def test_a():\n    assert 1\n"}),
                         ("只改文件", {"README.md": "改\n"})):
        with tempfile.TemporaryDirectory() as d:
            _prg_init(d)
            _prg_branch(d, files, record=False)
            _prg_mainline(d, {"main_only.py": "M = 1\n"})
            rc, out = _prg_review(d)
            check(f"{label}、沒跟上主線 → 過", rc == 0, f"{rc} {out[-1200:]}")


def t_pr_gate_mainline_name_is_readonly():
    """[合併前查審查留痕 S11] 合併請求那趟跑完四步:兩邊都沒有新提交、新標籤、改動的遠端分支;分支名只有審查留痕那步拿;權限唯讀;略過留痕的環境變數無效。
    翻紅釘:別的步驟也拿分支名 → ②紅;略過變數生效 → ④紅。"""
    print("t_pr_gate_mainline_name_is_readonly")
    with tempfile.TemporaryDirectory() as d:
        _prg_init(d)
        _prg_branch(d, {"app.py": _PRG_HIGH})
        c, ctx = _prg_ci(d)

        def snap():
            return [_mp_git(x, *a) for x in (d, c) for a in (("for-each-ref",), ("rev-list", "--all", "--count"), ("status", "--porcelain", "-uno"))]
        # 筆記形狀那步會補抓遠端分支、漂移那步會補 origin/HEAD:兩樣先做好,剩下的不該再變
        _mp_git(c, "remote", "set-head", "origin", "main")
        before = snap()
        res = _prg_run(c, ctx)
        check("①四步都跑了而且都過", list(res) == ["range", *_PRG_FOUR] and all(r[0] == 0 for r in res.values()), str(res)[-2500:])
        after = snap()
        check("①b 沒有新提交、新標籤、沒有推送", before[:5] == after[:5], f"{before}\n{after}")
        used = [n for n, p in _prg_gate_steps() if any("range.outputs.branch" in v for v in p["env"].values())]
        check("②分支名只有審查留痕那步拿", len(used) == 1 and used[0].startswith("code-loop gate"), str(used))
        ci = _prg_ci_text()
        check("③權限唯讀、沒有別處放寬", ci.count("permissions:") == 1 and "permissions:\n  contents: read\n" in ci, "")
    with tempfile.TemporaryDirectory() as d:
        _prg_init(d)
        _prg_branch(d, {"app.py": _PRG_HIGH}, review=False)
        c, ctx = _prg_ci(d)
        rc, out = _prg_run(c, ctx, only=("range", "code-loop gate"), env={"LUMOS_SKIP_CODE_LOOP": "1"})["code-loop gate"]
        check("④線上設了略過留痕的環境變數 → 照樣紅", rc == 1, out[-1200:])


def _prg_strict(d, *extra, rng="main..HEAD", strict=True, env=None, sha=None, branch="main"):
    """直接叫檢查指令 → (離開碼, 輸出, 這次新增的帳)。"""
    import json as _j
    import os as _os

    def led():
        out = []
        for p in [Path(d) / "docs" / ".governance-log.jsonl", *sorted((Path(d) / "docs").rglob("*.jsonl"))]:
            if p.is_file():
                out += [ln for ln in p.read_text(encoding="utf-8").splitlines() if ln.startswith("{") and ln not in out]
        return out
    old = led()
    r = subprocess.run([sys.executable, GRAPHCTL, "code-loop", "check", *(["--strict"] if strict else []), "--diff", rng, "--at-sha",
                        sha or _mp_git(d, "rev-parse", "HEAD"), "--branch", branch, "--repo", str(d), *extra], capture_output=True, text=True,
                       env={**{k: v for k, v in _os.environ.items() if not k.startswith(("GIT_", "LUMOS_SKIP"))}, "LUMOS_SKIP_BOUND_TESTS": "1", **(env or {})})
    return r.returncode, r.stdout + r.stderr, [_j.loads(x) for x in led() if x not in old]


def _prg_plain_repo(d, lint=None, name="lint.json", files=None):
    """主線一個提交、分支改一支沒有題的程式;lint 給了就在主線放那支宣告檔。"""
    _prg_init(d)
    if lint is not None:
        _prg_write(d, {f".lumos/{name}": lint if isinstance(lint, str) else __import__("json").dumps(lint)})
        _mp_commit_all(d, "宣告")
    _prg_branch(d, files or {"add.py": _PRG_PLAIN}, record=False)


def t_codeloop_strict_undecided():
    """[合併前查審查留痕 S5] --strict:版本、範圍、分級、表態、新增告警判不清 → 擋、講判不清什麼、只記一筆擋下的帳;不帶時照舊放行。
    工具確定沒裝、起點全零照舊不紅。翻紅釘:逐個出口拿掉 → 對應那列紅。"""
    print("t_codeloop_strict_undecided")
    with tempfile.TemporaryDirectory() as d:
        _prg_plain_repo(d)
        rc, out, _l = _prg_strict(d)
        check("①判得清 → 過", rc == 0, out[-800:])
        gone = "de" * 20
        for label, kw, say in (("被查版本不存在", {"sha": gone}, "要查的版本"), ("範圍終點不是提交", {"rng": f"main..{gone}"}, "範圍的終點"),
                               ("範圍起點讀不懂", {"rng": "no-such-ref..HEAD"}, "範圍的起點")):
            rc, out, led = _prg_strict(d, **kw)
            kinds = [e.get("kind") for e in led if e.get("gate") in ("code-loop", "pitfalls", "lint-new")]
            check(f"②{label} → 擋、講判不清、只記一筆擋下", rc == 1 and f"判不清:{say}" in out and "還不能推" not in out and kinds == ["blocked"], f"{rc} {kinds} {out[-900:]}")
            rc, out, _l = _prg_strict(d, strict=False, **kw)
            check(f"②b {label}、不帶嚴格 → 照舊放行", rc == 0 and "判不清" not in out, f"{rc} {out[-600:]}")
        rc, out, _l = _prg_strict(d, rng=f"{_PRG_ZERO}..HEAD")
        check("③起點 40 個 0 → 照現有規則換起點、不因此紅", rc == 0, out[-800:])
        rc, out, _l = _prg_strict(d, rng=f"{gone}..HEAD")
        check("③b 起點是找不到的舊頂端(強制推送過) → 一樣換起點、不因此紅", rc == 0, out[-800:])
        r = _prg_lumos(["code-loop", "check", "--strict", "--diff", "main..HEAD", "--repo", d])
        check("④帶嚴格卻沒給主線名 → 2", r.returncode == 2 and "--branch" in r.stderr, r.stdout + r.stderr)
    _prg_strict_inproc()


def _prg_strict_inproc():
    """分級失敗、表態例外與超時、新增告警例外:在同一個程序裡換掉那一支。"""
    m = _load_lumos_inproc()
    with tempfile.TemporaryDirectory() as d:
        _prg_plain_repo(d)
        tip = _mp_git(d, "rev-parse", "HEAD")

        def verdict(strict, name, fake):
            saved = getattr(m, name)
            setattr(m, name, fake)
            try:
                return m._codeloop_guard_verdict(d, diff_range=f"main..{tip}", at_sha=tip, branch="main", skip_bound=True, skip_note="測試", strict=strict)
            finally:
                setattr(m, name, saved)

        def boom(*_a, **_k):
            raise RuntimeError("故意弄壞")
        real_disp = m._dispositions_verdict
        rows = (("分級工具失敗", "_codeloop_pitfalls_tier", lambda *_a: (None, "unknown", {"blocked": False, "reason": "pitfalls 失敗(fail-open)", "tier": "unknown"})),
                ("表態核對出例外", "_dispositions_verdict", boom),
                ("表態核對超時", "_dispositions_verdict", lambda *a, **k: dict(real_disp(*a, **k), over_budget=True)),
                ("分級工具的錯誤帶控制碼", "_codeloop_pitfalls_tier",
                 lambda *_a: (None, "unknown", {"blocked": False, "reason": "pitfalls 失敗: a\n::error::b\x1b[2J", "tier": "unknown"})),
                ("重跑分級失敗", "_codeloop_disp_range", lambda *_a: (False, "no-such-ref..HEAD")),
                ("新增告警出例外", "_lint_new_verdict_or_exit", boom))
        for label, name, fake in rows:
            v = verdict(True, name, fake)
            check(f"⑤{label} → 擋、種類是判不清", v["blocked"] and v.get("reason_kind") == "not_judged", str(v)[:600])
            check(f"⑤c {label} → 原因裡沒有換行與控制碼", v["reason"].isprintable(), repr(v["reason"])[:300])
            v = verdict(False, name, fake)
            check(f"⑤b {label}、不帶嚴格 → 照舊放行", not v["blocked"], str(v)[:600])


def t_codeloop_strict_lint_undecided():
    """[合併前查審查留痕 S5] --strict:新增告警那道的各種「沒能檢查」→ 擋、講判不清;工具確定沒裝、設成只提醒照舊不紅。
    逐列直接叫那一道(整支指令一次要好幾秒),⑧⑨ 走整支指令。翻紅釘:逐個出口拿掉 → 對應那列紅。"""
    print("t_codeloop_strict_lint_undecided")
    m = _load_lumos_inproc()

    def step(d, strict=True, rng=None):
        v = m._codeloop_lint_new_step(str(d), rng or f"main..{_mp_git(d, 'rev-parse', 'HEAD')}", "standard", strict)
        return (1, v.get("reason_kind"), v["reason"]) if v else (0, "", "")
    ok = {"py": ["true {LINT_FILES} > {LINT_SARIF_OUT}"]}       # 跑得起來但沒有報告
    empty = "printf '{\"version\":\"2.1.0\",\"runs\":[]}' > {LINT_SARIF_OUT}; true {LINT_FILES}"
    proj = {"py": ["{LUMOS} dotnet-sarif --project A.sln --out-dir {LINT_SARIF_DIR}"]}
    build = ("printf '%s' '{\"version\":\"2.1.0\",\"runs\":[{\"tool\":{\"driver\":{\"name\":\"t\"}},\"results\":[{\"ruleId\":\"E1\",\"level\":\"error\","
             "\"message\":{\"text\":\"建置失敗\"}}]}]}' > {LINT_SARIF_DIR}/a.sarif; : > {LINT_SARIF_DIR}/a.covered")
    rows = [("檢查命令沒有報告", ok, "lint.json", 1), ("命令正常", {"py": [empty]}, "lint.json", 0),
            ("工具沒裝、結尾吞掉離開碼", {"py": ["no-such-tool-x {LINT_FILES} > {LINT_SARIF_OUT} 2>/dev/null || true"]}, "lint.json", 0),
            ("前面有環境變數、工具沒裝", {"py": ["A_B=1 no-such-tool-x {LINT_FILES} > {LINT_SARIF_OUT} 2>/dev/null || true"]}, "lint.json", 0),
            *((f"看不準是不是沒裝:{c}", {"py": [c + " {LINT_FILES} > {LINT_SARIF_OUT}"]}, "lint.json", 1) for c in (
                "PATH=./tools:$PATH no-such-tool-x", "PATH=/no-such-dir no-such-tool-x", "ROOT=$(git rev-parse --show-toplevel) && no-such-tool-x",
                "no-such-env-x .venv/bin/activate && true", "no-such-env-x .venv/bin/activate; true", "no-such-env-x\ntrue",
                "no-such-env-x || true", "no-such-env-x & true")),
            ("沒裝、結尾冒號", {"py": ["no-such-tool-x {LINT_FILES} > {LINT_SARIF_OUT} || :"]}, "lint.json", 0),
            ("沒裝、前面有環境變數、結尾 exit 0", {"py": ["A='b c' D=\"$HOME\" no-such-tool-x {LINT_FILES} 2>&1 | cat > {LINT_SARIF_OUT}; exit 0"]}, "lint.json", 0),
            ("config.json 開頭有 BOM", "\ufeff{}", "config.json", 0),
            ("殼層內建詞開頭", {"py": ["cd . && no-such-tool-x {LINT_FILES} > {LINT_SARIF_OUT}"]}, "lint.json", 1),
            ("括號開頭", {"py": ["(no-such-tool-x {LINT_FILES}) > {LINT_SARIF_OUT}"]}, "lint.json", 1),
            ("帶路徑的詞", {"py": ["./no-such-tool-x {LINT_FILES} > {LINT_SARIF_OUT}"]}, "lint.json", 1),
            ("命令忘了中括號", {"py": "ruff {LINT_FILES} > {LINT_SARIF_OUT}"}, "lint.json", 1),
            ("lint.json 壞掉", '{"py":[],}', "lint.json", 1), ("lint-deps.json 壞掉", "{,}", "lint-deps.json", 1),
            ("lint-project.json 壞掉", "{,}", "lint-project.json", 1), ("config.json 壞掉", "{,}", "config.json", 1)]
    with tempfile.TemporaryDirectory() as d:
        _prg_plain_repo(d)
        for label, decl, name, want in rows:      # 宣告檔讀的是工作目錄,各列共用一個專案、換掉那一支
            _prg_write(d, {f".lumos/{name}": decl if isinstance(decl, str) else __import__("json").dumps(decl)})
            got = step(d)
            check(f"⑥{label} → {want}", got[0] == want and (want == 0 or (got[1] == "not_judged" and "判不清" in got[2])), str(got)[:900])
            got = step(d, strict=False)
            check(f"⑥b {label}、不帶嚴格 → 照舊放行", got[0] == 0, str(got)[:600])
            (Path(d) / ".lumos" / name).unlink()
    for name in ("lint.json", "lint-deps.json", "lint-project.json", "config.json"):
        with tempfile.TemporaryDirectory() as d:
            _prg_plain_repo(d, '{"py":[],}', name, files={"README.md": "改\n"})
            got = step(d)
            check(f"⑦{name} 早就壞著、只改文件 → 照樣講判不清", got[1] == "not_judged" and name in got[2], str(got)[:600])
    with tempfile.TemporaryDirectory() as d:
        _prg_plain_repo(d, {"py": ["no-such-tool-x {LINT_FILES} > {LINT_SARIF_OUT}"]})
        _prg_write(d, {".lumos/lint-project.json": "{,}"})
        got = step(d)
        check("⑦a 一條沒裝、整專案宣告檔壞著 → 沒裝的那條不蓋掉宣告檔壞掉", got[1] == "not_judged" and "lint-project.json" in got[2], str(got)[:600])
    with tempfile.TemporaryDirectory() as d:
        _prg_plain_repo(d, {"py": [empty]})
        got = step(d, rng="main..no-such-ref")
        check("⑦b 範圍的終點算不出版本、整道自動放行 → 判不清", got[1] == "not_judged" and "算不出" in got[2], str(got)[:600])
    with tempfile.TemporaryDirectory() as d:
        _prg_plain_repo(d, ok)
        _prg_write(d, {".lumos/config.json": '{"lint_new": {"gate": "warn"}}'})
        got = step(d)
        check("⑦c 這道設成只提醒 → 沒檢查成也不因此紅", got[0] == 0, str(got)[:600])
        for gate in ("warn", "off"):
            for label, extra in (("檢查命令沒有報告", {}), ("宣告檔壞掉", {".lumos/lint.json": "{,}"})):
                _prg_write(d, {".lumos/config.json": f'{{"lint_new": {{"gate": "{gate}"}}}}', **extra})
                _mp_commit_all(d, "放寬")
                got = step(d)
                check(f"⑦d 同一批改動把這道放寬成 {gate}、{label} → 照放寬前判,判不清", got[1] == "not_judged", str(got)[:600])
    import shutil as _sh
    with tempfile.TemporaryDirectory() as d:
        _prg_plain_repo(d, proj, "lint-project.json")
        bare = tempfile.mkdtemp(prefix="gctl-prgate-bare-")      # 只放用得到的工具:有的機器 dotnet 跟 git 同一個資料夾,不能整個資料夾拿掉
        for tool in ("git", "sh", "bash", "env", "cat"):
            (Path(bare) / tool).symlink_to(_sh.which(tool))
        rc, out, _l = _prg_strict(d, env={"PATH": bare})
        check("⑧整專案命令轉接的工具沒裝 → 不因此紅", rc == 0, f"{rc} {out[-900:]}")
        fake = tempfile.mkdtemp(prefix="gctl-prgate-dn-")
        (Path(fake) / "dotnet").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        (Path(fake) / "dotnet").chmod(0o755)
        rc, out, _l = _prg_strict(d, env={"PATH": f"{fake}:{bare}"})
        check("⑨工具在、卻沒有報告 → 判不清", rc == 1 and "判不清" in out, f"{rc} {out[-900:]}")
        _sh.rmtree(fake, ignore_errors=True)
        _sh.rmtree(bare, ignore_errors=True)
    with tempfile.TemporaryDirectory() as d:
        _prg_plain_repo(d, {"py": [build]}, "lint-project.json")
        _mp_git(d, "checkout", "-q", "main")
        _prg_write(d, {".lumos/lint.json": __import__("json").dumps({"py": ["no-such-tool-x {LINT_FILES} > {LINT_SARIF_OUT}"]})})
        _mp_commit_all(d, "再加一條沒裝的")
        _mp_git(d, "checkout", "-q", _PRG_FEAT)
        _mp_git(d, "merge", "-q", "--no-edit", "main")
        got = step(d)
        check("⑩一條沒裝、另一條建置失敗 → 講建置失敗的那支檔", got[1] == "not_judged" and "add.py" in got[2], str(got)[:900])


def t_doctor_ci_review_step_hint():
    """[合併前查審查留痕 S7] 專案有流程檔卻沒接審查留痕 → 健檢印可以直接貼的步驟;貼上去在合併請求與推主線都跑得動,推功能分支、別的目標、排程、標籤略過;
    呼叫那兩行跟本專案流程檔逐字相同(直譯器名除外)。翻紅釘:範本拿掉條件 → ③紅;拿掉嚴格旗標 → ④紅。"""
    print("t_doctor_ci_review_step_hint")
    import re as _re
    import textwrap as _tw
    m = _load_lumos_inproc()
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        check("①沒有流程檔 → 不唸", m._codeloop_ci_doctor_lines(root) == [], "")
        _prg_write(d, {".github/workflows/ci.yml": "jobs:\n  t:\n    steps:\n      # - run: lumos code-loop check --diff x\n      - run: echo\n"})
        lines = m._codeloop_ci_doctor_lines(root)
        check("②沒接 → 唸一則(註解掉的不算接了)", len(lines) == 1 and "code-loop check --diff" in lines[0], str(lines))
        _prg_write(d, {".github/workflows/ci.yml": "jobs:\n  t:\n    steps:\n      - run: python3 scripts/lumos code-loop check --diff a..b\n"})
        check("②b 接了 → 不唸", m._codeloop_ci_doctor_lines(root) == [], "")
        _prg_write(d, {".github/workflows/ci.yml": "jobs:\n  t:\n    steps:\n      - run: |\n          lumos code-loop check --strict \\\n            --diff a..b\n"})
        check("②c 用反斜線換行接的 → 也不唸", m._codeloop_ci_doctor_lines(root) == [], "")
    text = _tw.dedent("\n".join(lines[0].split("\n")[1:]) if lines else "")
    steps = [(p.get("name", ""), p) for p in (_prg_step_parts(b.rstrip()) for b in _re.split(r"\n(?=- )", text.strip("\n")) if b.startswith("- "))]
    steps = [("code-loop gate" if "code-loop check" in p.get("run", "") else n, p) for n, p in steps]
    for word in ("fetch-depth: 0", "3.14", "一般合併"):
        check(f"③說明有講 {word}", word in text, text[-800:])

    def calls(s):
        return sorted(_re.sub(r"\s*(\|\| \{)?$", "", ln.strip()).split("scripts/lumos ", 1)[1] for ln in s.splitlines()
                      if _re.search(r"scripts/lumos (ci-range|code-loop check --strict)", ln))
    check("④呼叫那兩行跟本專案流程檔逐字相同", len(calls(text)) == 2 and calls(text) == calls(_prg_ci_text()), f"{calls(text)}\n{calls(_prg_ci_text())}")
    for base in ("main", "develop"):
        with tempfile.TemporaryDirectory() as d:
            _prg_init(d)
            _prg_branch(d, {"app.py": _PRG_HIGH})
            if base != "main":
                _mp_git(d, "branch", "-q", "-m", "main", base)
            for ev in ("pull_request", "push"):
                c, ctx = _prg_ci(d, event=ev, base=base)
                _mp_git(c, "branch", "-q", "-D", base)          # 範本自己補本機主線
                res = _prg_run(c, ctx, steps=steps)
                check(f"⑤預設分支 {base}、{ev}、紀錄齊 → 兩步都跑、都過", len(res) == 2 and all(r[0] == 0 for r in res.values()), str(res)[-1500:])
                for label, over in (("推功能分支", {"github.event_name": "push", "github.ref_name": "feat/x"}),
                                    ("目標是別的分支", {"github.event_name": "pull_request", "github.base_ref": "release"}),
                                    ("排程", {"github.event_name": "schedule", "github.base_ref": ""}),
                                    ("標籤", {"github.event_name": "push", "github.ref_type": "tag", "github.ref_name": "v1"})):
                    res = _prg_run(c, dict(ctx, **over), steps=steps)
                    check(f"⑥{label} → 整段略過", len(res) == 2 and all(r[0] is None for r in res.values()), str(res)[-600:])
