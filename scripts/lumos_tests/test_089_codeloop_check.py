# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_089_codeloop_check:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 代碼審記通過前先跑機械檢查(Projects/Android寫法寫完當下自動檢查_計劃)────────────────────────
# 判準來源是計劃〈驗收條款〉S1、S2 的字面;預期值來自情境本身(造了什麼現場就該判成哪一種),
# 不拿被測函式算預期。假檢查工具沿用 _lng_fake_linter(照真的 SARIF 形狀吐),現場用 _lng_repo 建。

def _lnc_run(cwd, *args):
    """在 cwd 跑 `lumos lint-new …` → CompletedProcess(輸出合併看:有的狀態印 stdout、有的印 stderr)。"""
    import subprocess as _sp
    return _sp.run([sys.executable, GRAPHCTL, "lint-new", *args], cwd=str(cwd), capture_output=True, text=True, timeout=180)


def _lnc_repo(helper, cmds, head, base=None, cfg=None, branch=None):
    """臨時 repo:docs/ 在(治理帳寫得進去,才驗得到「不寫帳」)、cmds 是宣告的檢查命令(None=不宣告)、
    cfg 是 .lumos/config.json 的 lint_new 段;base / head 是兩個提交的 {檔: 內容} → (root, 起點 sha, git)。
    branch 給了:起點那個提交留在 main,第二個提交開在 branch 上(code-loop pass 要算得出分岔點)。"""
    import json as _j
    root, git = _lng_repo("gctl-lnc-")
    git("checkout", "-q", "-b", "main")
    (root / "docs").mkdir()
    if cmds is not None:
        _lng_declare(root, cmds)
    if cfg is not None:
        (root / ".lumos").mkdir(exist_ok=True)
        (root / ".lumos" / "config.json").write_text(_j.dumps({"lint_new": cfg}), encoding="utf-8")
    for f, t in (base or {"app.py": "a = 1\n"}).items():
        (root / f).write_text(t, encoding="utf-8")
    git("add", "-A")
    git("commit", "-qm", "base", "--no-verify")
    sha = git("rev-parse", "HEAD").stdout.strip()
    if branch:
        git("checkout", "-q", "-b", branch)
    for f, t in head.items():
        (root / f).write_text(t, encoding="utf-8")
    git("add", "-A")
    git("commit", "-qm", "two", "--no-verify")
    return root, sha, git


def _lnc_gov(root, gate=None):
    import json as _j
    p = Path(root) / "docs" / ".governance-log.jsonl"
    if not p.is_file():
        return []
    evs = [_j.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]
    return [e for e in evs if gate is None or e.get("gate") == gate]


def t_lint_new_no_config_says_nothing_machine_checked():
    """沒宣告檢查工具時 lint-new 照舊 rc0(刻意不查,Projects/Android寫法寫完當下自動檢查_計劃 的既有決定),
    但輸出要明講「沒有任何類別被機器檢查,派審時要在派工詞寫明」;代碼審手冊步驟 1 也要寫這種情況怎麼處理
    (Issues/沒宣告檢查工具時新增告警閘回成功碼)。對照:檢查過且乾淨的不印這句(不能每種 rc0 都印,變成噪音)。"""
    import re as _re
    helper = Path(tempfile.mkdtemp(prefix="gctl-lnnc-"))
    bad_cmd = _lng_fake_linter(helper, "fake.py", [["BAD", "R1", "不准用 BAD"]])
    nroot, nsha, _g = _lnc_repo(helper, None, {"app.py": "a = 1\nBAD = 2\n"})
    r = _lnc_run(nroot, "--diff", f"{nsha}..HEAD")
    o = r.stdout + r.stderr
    check("沒宣告:退出碼照舊 0(不改推送行為)", r.returncode == 0, f"rc={r.returncode} {o[-400:]}")
    check("★前置★ 走的是沒宣告那條(狀態 no-config)", "狀態 no-config" in o, o[-400:])
    check("沒宣告:明講沒有任何類別被機器檢查、派審時要在派工詞寫明",
          "沒有任何類別被機器檢查" in o and "派工詞寫明" in o, o[-400:])
    croot, csha, _g2 = _lnc_repo(helper, [bad_cmd], {"app.py": "a = 2\n"})
    rc_ = _lnc_run(croot, "--diff", f"{csha}..HEAD")
    oc = rc_.stdout + rc_.stderr
    check("★前置★ 對照組是檢查過且乾淨(狀態 clean)", rc_.returncode == 0 and "狀態 clean" in oc, oc[-400:])
    check("對照:檢查過且乾淨的不印「沒有任何類別被機器檢查」", "沒有任何類別被機器檢查" not in oc, oc[-400:])


def t_code_loop_skill_says_how_to_handle_no_config():
    """代碼審手冊步驟 1 要寫沒宣告檢查工具時怎麼處理(Issues/沒宣告檢查工具時新增告警閘回成功碼)。
    手冊只在來源 repo 有(消費專案沒有 skills/),所以從上一支拆出來掛 _need_src(代碼審 r1 通才席;筆記內容閘的既有 PITFALL)。"""
    import re as _re
    _need_src("skills/lumos-code-loop/SKILL.md")
    skill = _skill_doc_text(Path(GRAPHCTL).resolve().parent.parent, "skills/lumos-code-loop/SKILL.md")
    step = next((ln for ln in skill.splitlines() if "派審查員前先機械查" in ln), "")
    check("手冊步驟 1 寫了沒宣告檢查工具時怎麼處理(派工詞寫明沒有類別被機器檢查)",
          "沒宣告" in step and _re.search(r"沒宣告[^。]*派工詞", step) is not None, step[:600])


def t_lint_new_cli_status_codes():
    """[S1] `lumos lint-new --diff <範圍>`:狀態跟推送前閘同一支判定;擋 rc1、乾淨或刻意不查 rc0、沒檢查到 rc3;
    沒給 --diff rc2;只給一個版本 rc3 並提醒給兩端;沒裝工具 rc3 並印「沒裝 <工具>」;--repo 指到另一個 repo 判那個 repo;
    不寫治理帳。預期狀態來自造的現場(八種各造一個),再拿推送前閘那支判定在同一範圍的狀態對照「相同」。
    翻紅釘:退出碼對照表任一格改掉 → 那一格紅;第一個詞找得到也印「沒裝」→ ⑨b紅;擋下不印指紋 → ②紅(放行後重跑才會變 rc0)。"""
    print("t_lint_new_cli_status_codes")
    import json as _j
    import shutil as _sh
    import subprocess as _sp
    m = _lng_module()
    helper = Path(tempfile.mkdtemp(prefix="gctl-lnch-"))
    roots = []
    bad_cmd = _lng_fake_linter(helper, "fake.py", [["BAD", "R1", "不准用 BAD"]])
    try:
        def mk(cmds, head, **kw):
            root, sha, _git = _lnc_repo(helper, cmds, head, **kw)
            roots.append(root)
            return root, f"{sha}..HEAD"

        def out(r):
            return r.stdout + r.stderr

        def status_of(r):
            import re as _re
            mm = _re.search(r"狀態 ([a-z-]+)", out(r))
            return mm.group(1) if mm else None

        # ① 沒給 --diff → rc2 印用法
        r0root, _rng0 = mk([bad_cmd], {"app.py": "a = 2\n"})
        r = _lnc_run(r0root)
        check("①沒給 --diff → rc2、印用法", r.returncode == 2 and "--diff" in out(r) and "用法" in out(r), out(r)[-400:])
        r = _lnc_run(r0root, "--help")
        check("①--help 講明 rc3 在這支指令的意思是沒檢查到", r.returncode == 0 and "3" in r.stdout and "沒檢查到" in r.stdout,
              r.stdout[-600:])

        # ② blocked → rc1,每條印「檔:行、規則訊息、放行用的指紋」;狀態跟推送前閘(code-loop check)相同
        broot, brng = mk([bad_cmd], {"app.py": "a = 1\nBAD = 2\n"})
        r = _lnc_run(broot, "--diff", brng)
        o = out(r)
        check("②blocked → rc1", r.returncode == 1, f"rc={r.returncode} {o[-600:]}")
        check("②印檔:行與規則訊息", "app.py:2" in o and "R1" in o and "不准用 BAD" in o, o[-600:])
        check("②不寫治理帳(帳檔沒被建出來)", _lnc_gov(broot) == [], str(_lnc_gov(broot))[:300])
        cl = _sp.run([sys.executable, GRAPHCTL, "code-loop", "check", "--diff", brng, "--json", "--repo", str(broot)],
                     capture_output=True, text=True, timeout=180)
        v = _j.loads(cl.stdout.strip().splitlines()[-1]) if cl.stdout.strip() else {}
        check("②狀態跟推送前閘相同(code-loop check 同一範圍判 blocked)",
              (v.get("lint_new") or {}).get("status") == "blocked" == status_of(r), f"{status_of(r)} {str(v)[:400]}")
        import re as _re
        keys = _re.findall(r"lumos lint-waive (\S+)", o)
        check("②印放行用的指紋(照抄得到的 lint-waive 指令)", len(keys) == 1, o[-600:])
        if keys:
            w = _sp.run([sys.executable, GRAPHCTL, "lint-waive", keys[0].strip("'"), "--note", "測試:這條是誤報要放行",
                         "--repo", str(broot)], capture_output=True, text=True, timeout=60, stdin=_sp.DEVNULL)
            r2 = _lnc_run(broot, "--diff", brng)
            check("②印的指紋就是推送前閘認的那個:放行後重跑 → rc0", w.returncode == 0 and r2.returncode == 0,
                  f"waive rc={w.returncode} {w.stderr[-200:]} / rc={r2.returncode} {out(r2)[-300:]}")

        # ③ 超過 20 條:印 20 條、其餘印條數
        many = "a = 1\n" + "".join(f"BAD{i} = {i}\n" for i in range(25))
        mroot, mrng = mk([bad_cmd], {"app.py": many})
        r = _lnc_run(mroot, "--diff", mrng)
        shown = [ln for ln in out(r).splitlines() if "app.py:" in ln]
        check("③25 條新增 → 只印 20 條、其餘印條數", r.returncode == 1 and len(shown) == 20 and "5 條" in out(r),
              f"rc={r.returncode} 印了 {len(shown)} 條 {out(r)[-300:]}")
        # 代碼審 r1 折入:「看全部」指回同一支唯讀指令的 --all,不指去會寫治理帳的 code-loop check
        check("③看全部的提示是 lint-new --all、不是 code-loop check", "--all" in out(r) and "code-loop check" not in out(r),
              out(r)[-300:])
        gov_before = _lnc_gov(mroot)
        ra = _lnc_run(mroot, "--diff", mrng, "--all")
        shown_all = [ln for ln in out(ra).splitlines() if "app.py:" in ln]
        check("③--all 全部 25 條都印、照樣不寫治理帳", ra.returncode == 1 and len(shown_all) == 25 and _lnc_gov(mroot) == gov_before,
              f"rc={ra.returncode} 印了 {len(shown_all)} 條")

        # ④ rc0 的五種:每種各一句講明是哪一種
        cases = (("clean", dict(cmds=[bad_cmd], head={"app.py": "a = 2\n"}), "沒有新增的告警"),
                 ("warn", dict(cmds=[bad_cmd], head={"app.py": "a = 1\nBAD = 2\n"}, cfg={"gate": "warn"}), "只報告"),
                 ("off", dict(cmds=[bad_cmd], head={"app.py": "a = 1\nBAD = 2\n"}, cfg={"gate": "off"}), "off"),
                 ("no-config", dict(cmds=None, head={"app.py": "a = 1\nBAD = 2\n"}), "沒有宣告"),
                 ("no-files", dict(cmds=[bad_cmd], head={"notes.md": "BAD\n"}), "沒有要掃"))
        for want, kw, word in cases:
            root, rng = mk(kw.pop("cmds"), kw.pop("head"), **kw)
            r = _lnc_run(root, "--diff", rng)
            push = m._lint_new_verdict(root, rng)["status"]
            check(f"④{want} → rc0、狀態 {want}、跟推送前閘同判、講明是哪一種",
                  r.returncode == 0 and status_of(r) == want == push and word in out(r), f"rc={r.returncode} 推送前閘={push} {out(r)[-400:]}")
            if want == "warn":
                check("④warn 照印新增告警", "app.py:2" in out(r) and "R1" in out(r), out(r)[-400:])

        # ⑤ rc3 的兩種:印哪條沒跑、為什麼,結尾「這次沒有被檢查,不算乾淨」與 rc3 的意思
        nroot, nrng = mk(["echo x > {LINT_SARIF_OUT}"], {"app.py": "a = 1\nBAD = 2\n"})
        r = _lnc_run(nroot, "--diff", nrng)
        last = (out(r).strip().splitlines() or [""])[-1]
        check("⑤not-checked → rc3、跟推送前閘同判", r.returncode == 3 and status_of(r) == "not-checked" == m._lint_new_verdict(nroot, nrng)["status"],
              f"rc={r.returncode} {out(r)[-400:]}")
        check("⑤not-checked 印哪條沒跑", "echo x" in out(r), out(r)[-400:])
        check("⑤結尾一句不算乾淨、講明 rc3 在這裡的意思", "這次沒有被檢查,不算乾淨" in last and "3" in last, last)
        eroot, erng = mk(["lumos-no-such-tool-xyz {LINT_SARIF_OUT} {LINT_FILES}"], {"app.py": "a = 1\nBAD = 2\n"})
        r = _lnc_run(eroot, "--diff", erng)
        last = (out(r).strip().splitlines() or [""])[-1]
        check("⑥沒裝工具 → rc3、狀態 env-unavailable、跟推送前閘同判",
              r.returncode == 3 and status_of(r) == "env-unavailable" == m._lint_new_verdict(eroot, erng)["status"],
              f"rc={r.returncode} {out(r)[-400:]}")
        check("⑥印「沒裝 <工具>」", "沒裝 lumos-no-such-tool-xyz" in out(r), out(r)[-400:])
        check("⑥結尾一句不算乾淨", "這次沒有被檢查,不算乾淨" in last, last)
        check("⑥不寫治理帳(推送前閘在這裡會記自動放行)", _lnc_gov(eroot) == [], str(_lnc_gov(eroot))[:300])
        fail_cmd = f"{sys.executable} -c 'import sys; sys.exit(1)' {{LINT_SARIF_OUT}} {{LINT_FILES}}"
        froot, frng = mk([fail_cmd], {"app.py": "a = 1\nBAD = 2\n"})
        r = _lnc_run(froot, "--diff", frng)
        check("⑥b工具裝了但跑不出結果 → rc3、不說「沒裝 <工具>」(通用說明的「工具沒裝/逾時」照印)、印那條命令(推送前閘記帳時截到 80 字,印的是同一段)",
              r.returncode == 3 and "沒裝 " not in out(r) and "-c 'import sys" in out(r), out(r)[-400:])
        check("⑥b不寫帳就不說「已記帳」", "記帳" not in out(r), out(r)[-400:])

        # ⑦ 只給一個版本 → rc3 並提醒要給兩端
        r = _lnc_run(broot, "--diff", "HEAD")
        check("⑦只給一個版本 → rc3、提醒給兩端", r.returncode == 3 and "兩端" in out(r), f"rc={r.returncode} {out(r)[-400:]}")

        # ⑧ --repo 指到另一個 repo:判那個 repo;不給時從目前目錄往上找 git 根
        r = _lnc_run(r0root, "--diff", mrng, "--repo", str(mroot))
        check("⑧在乾淨的 repo 裡用 --repo 指到有新增告警的 repo → 判那個(rc1)", r.returncode == 1 and "app.py:" in out(r),
              f"rc={r.returncode} {out(r)[-300:]}")
        sub = mroot / "deep" / "er"
        sub.mkdir(parents=True)
        r = _lnc_run(sub, "--diff", mrng)
        check("⑧不給 --repo:從子目錄往上找到 git 根", r.returncode == 1 and "app.py:" in out(r), f"rc={r.returncode} {out(r)[-300:]}")
    finally:
        _sh.rmtree(helper, ignore_errors=True)
        for x in roots:
            _sh.rmtree(x, ignore_errors=True)


def _lcp_pass(root, *args, sub="pass"):
    import subprocess as _sp
    return _sp.run([sys.executable, GRAPHCTL, "code-loop", sub, "--note", "n", "--repo", str(root), *args],
                   capture_output=True, text=True, timeout=300)


def _lcp_inproc(root, subcmd, **sc):
    """在行程內跑 code-loop pass / skip / check(沿用 _ClkgFakes:表態、新增告警、pitfalls 換成假的),
    另把安全證據、端到端驗收兩道換成只記呼叫的假的,並記下判定函式被叫時帶的參數 → (rc, stdout, stderr, 呼叫紀錄, 判定函式參數)。"""
    import io, contextlib, subprocess as _sp
    m = _load_lumos_inproc()
    head = _na_head(root)
    full = {"bt": "green", "tier": "standard", "disp": False, "lint": False, "pf": "ok", "marker": None, "merge_pass": False}
    full.update(sc)
    fk = _ClkgFakes(head, full)
    seen = []
    real_verdict = m._codeloop_guard_verdict

    def verdict(*a, **kw):
        seen.append(kw)
        return real_verdict(*a, **kw)
    for k in ("last_bound", "last_dispositions", "last_lint_new", "last_arch", "last_security", "last_e2e"):
        setattr(verdict, k, None)
    swaps = {"_bound_tests_check": fk.bt, "_dispositions_verdict": fk.disp, "_lint_new_verdict": fk.lint,
             "_lint_new_config": lambda repo_root, **k: {"budget_sec": 5, "mode": "block"},
             "_codeloop_read": fk.read, "_mainline_ref": lambda repo_root, remote_only=False, **_k: None,
             "_arch_target_check_lines": lambda r, d, g: [],
             "_codeloop_security_step": lambda *a, **k: fk.calls.append(("security",)),
             "_codeloop_e2e_step": lambda *a, **k: fk.calls.append(("e2e",))}
    saved = {k: getattr(m, k) for k in swaps}
    out, err = io.StringIO(), io.StringIO()
    try:
        for k, v in swaps.items():
            setattr(m, k, v)
        _sp.run = fk.run
        # 判定函式換成記參數的包裝:判定函式與它叫的各道都用模組全域名寫 last_*,所以那些屬性落在包裝上,讀的一方也讀包裝
        m._codeloop_guard_verdict = verdict
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            kw = {"keep_going": True} if subcmd == "check" else {}
            rc = m.cmd_code_loop(subcmd, note="n", repo=str(root), **kw)
    finally:
        _sp.run = fk.real_run
        m._codeloop_guard_verdict = real_verdict
        for k, v in saved.items():
            setattr(m, k, v)
    return rc, out.getvalue(), err.getvalue(), fk.calls, seen


# ── 高風險改動要高風險審查留痕(Projects/高風險改動要高風險審查留痕_計劃)────────────────
# 紀錄與治理帳事件都手寫:判準來自計劃的預期值表(分級 high 時通過紀錄要帶迴圈編號、定錨剛好 high),不呼叫被測程式算預期。
# 規則靠環境變數設成過去的日期生效(測試總開關預設停在遠期);要比常數的那幾組用寫死在 2090 年的紀錄時間,哪一天跑都一樣。

_TM_BRANCH = "feat/codeloop-guard-test"
_TM_ON = "2020-01-01"
_TM_TS = "2090-01-01T00:00:00+08:00"


class _tm_since:
    """暫時改 LUMOS_CODELOOP_TIER_MATCH_SINCE;離開時還原測試總檔的預設。"""
    def __init__(self, val):
        self.val = val

    def __enter__(self):
        self.old = _os_mod.environ.get("LUMOS_CODELOOP_TIER_MATCH_SINCE")
        _os_mod.environ["LUMOS_CODELOOP_TIER_MATCH_SINCE"] = self.val
        return self

    def __exit__(self, *a):
        if self.old is None:
            _os_mod.environ.pop("LUMOS_CODELOOP_TIER_MATCH_SINCE", None)
        else:
            _os_mod.environ["LUMOS_CODELOOP_TIER_MATCH_SINCE"] = self.old


def _tm_marker(d, drop=(), **fields):
    """手寫一筆本機通過紀錄(綁目前 HEAD);fields 蓋掉或新增欄位,drop 列的欄位拿掉。"""
    import json as _j
    rec = {"head_sha": _mp_git(d, "rev-parse", "HEAD"), "status": "passed", "note": "n", "ts": _TM_TS}
    rec.update(fields)
    for k in drop:
        rec.pop(k, None)
    p = Path(d) / "governance" / "code-loop" / (_TM_BRANCH.replace("/", "__") + ".json")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(_j.dumps(rec, ensure_ascii=False), encoding="utf-8")


def _tm_event(d, sha, kind="passed", loop=None, anchor=None, ts=_TM_TS, branch=_TM_BRANCH):
    """手寫一筆治理帳的代碼審事件(CI 與合併那一側讀的那種)。"""
    import json as _j
    ev = {"ts": ts, "commit": sha[:7], "gate": "code-loop", "kind": kind, "hard": False, "nodes": [loop] if loop else [],
          "detail": "n", "branch": branch, "head_sha": sha}
    if anchor is not None:
        ev["anchor_tier"] = anchor
    p = Path(d) / "docs" / ".governance-log.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        f.write(_j.dumps(ev, ensure_ascii=False) + "\n")


def _tm_check(d, *extra, env=None):
    """跑一次推送檢查(不帶 --json)→ (rc, stdout+stderr, stdout, stderr)。"""
    e = dict(_os_mod.environ)
    e.update(env or {})
    r = subprocess.run([sys.executable, GRAPHCTL, "code-loop", "check", "--repo", str(d), *extra], capture_output=True, text=True, env=e)
    return r.returncode, r.stdout + r.stderr, r.stdout, r.stderr


def _tm_high(d, **marker):
    """高風險假專案加一筆手寫紀錄。"""
    _make_high_tier_repo(d)
    if marker:
        _tm_marker(d, **marker)


def t_codeloop_check_high_blocks_light_anchored_pass():
    """[S1] 分級 high、通過紀錄的迴圈定錨 light → 擋下,訊息含編號、定錨分級與用新編號開 high 迴圈的指令。
    應抓到:推送閘只看有沒有紀錄、不比審查等級(這個洞本身)。"""
    print("t_codeloop_check_high_blocks_light_anchored_pass")
    with tempfile.TemporaryDirectory() as d, _tm_since(_TM_ON):
        _tm_high(d, loop="code-x", anchor_tier="light")
        rc, out, _o, _e = _tm_check(d)
        check("定錨 light 的通過紀錄 → 擋下", rc == 1 and "BLOCKED" in out, out[-600:])
        check("訊息含編號、定錨分級與 -high 新編號的指令", "code-x" in out and "light" in out
              and "lumos loop next code-x-high --tier high" in out, out[-600:])
        _tm_marker(d, loop="code-x-high", anchor_tier="light")
        rc, out, _o, _e = _tm_check(d)
        check("原編號本來就以 -high 結尾 → 新編號照樣再接一次", rc == 1 and "lumos loop next code-x-high-high --tier high" in out, out[-600:])
    print("  ✓ t_codeloop_check_high_blocks_light_anchored_pass")


def t_codeloop_check_high_blocks_standard_anchored_pass():
    """[S2] 分級 high、通過紀錄的迴圈定錨 standard → 擋下。應抓到:只擋 light、放過 standard(standard 編制沒有必派的資安席)。"""
    print("t_codeloop_check_high_blocks_standard_anchored_pass")
    with tempfile.TemporaryDirectory() as d, _tm_since(_TM_ON):
        _tm_high(d, loop="code-x", anchor_tier="standard")
        rc, out, _o, _e = _tm_check(d)
        check("定錨 standard 的通過紀錄 → 擋下,講定錨分級", rc == 1 and "standard" in out and "不是 high" in out, out[-600:])
    print("  ✓ t_codeloop_check_high_blocks_standard_anchored_pass")


def t_codeloop_check_high_accepts_high_anchored_pass():
    """[S3] 分級 high、通過紀錄的迴圈定錨 high → 放行。應抓到:新規則把照規矩用 high 迴圈審過的推送也擋掉。"""
    print("t_codeloop_check_high_accepts_high_anchored_pass")
    with tempfile.TemporaryDirectory() as d, _tm_since(_TM_ON):
        _tm_high(d, loop="code-x", anchor_tier="high")
        rc, out, _o, _e = _tm_check(d)
        check("定錨 high 的通過紀錄 → 放行", rc == 0 and "有效留痕" in out, out[-600:])
    print("  ✓ t_codeloop_check_high_accepts_high_anchored_pass")


def t_codeloop_check_high_skip_record_still_valid():
    """[S4] 分級 high、狀態 skipped 的紀錄照舊算數(本機紀錄一次、合併那一側的事件一次)。應抓到:新規則把帶理由跳過這個出口堵死。"""
    print("t_codeloop_check_high_skip_record_still_valid")
    with tempfile.TemporaryDirectory() as d, _tm_since(_TM_ON):
        _tm_high(d, status="skipped")
        rc, out, _o, _e = _tm_check(d)
        check("本機 skipped 紀錄(沒有編號、沒有定錨)→ 放行", rc == 0 and "有效留痕" in out, out[-600:])
    with tempfile.TemporaryDirectory() as d, _tm_since(_TM_ON):
        base, _p = _mp_feature(d, review=False)
        _tm_event(d, _mp_git(d, "rev-parse", "HEAD"), kind="skipped")
        _mp_commit_all(d, "chore(lumos): 記錄代碼審跳過")
        m = _mp_merge(d)
        rc, v, out = _mp_check(d, base, m)
        check("合併那一側的 skipped 事件 → 放行", rc == 0 and "合進來那一側" in (v.get("reason") or ""), out[-800:])
    print("  ✓ t_codeloop_check_high_skip_record_still_valid")


def t_codeloop_check_high_blocks_pass_without_loop():
    """[S5] 分級 high、通過紀錄沒帶迴圈編號 → 擋下,審查帳在不在都一樣。
    應抓到:無編號紀錄照舊算數(消費專案的審查帳不進版控,新工作目錄不帶編號就能記通過)。"""
    print("t_codeloop_check_high_blocks_pass_without_loop")
    for with_ledger in (False, True):
        with tempfile.TemporaryDirectory() as d, _tm_since(_TM_ON):
            _tm_high(d, note="沒帶編號")
            if with_ledger:
                _clp_ledger(d, _clp_lines([_clp_row("code-x")]))
            rc, out, _o, _e = _tm_check(d)
            tag = "有審查帳" if with_ledger else "沒有審查帳"
            check(f"{tag}:無編號的通過紀錄 → 擋下", rc == 1 and "沒帶審查迴圈" in out, out[-600:])
            check(f"{tag}:訊息含更新工具後重跑的指令、不宣稱專案有沒有審查帳", "lumos code-loop pass --loop" in out
                  and "專案沒有審查帳" not in out, out[-600:])
    print("  ✓ t_codeloop_check_high_blocks_pass_without_loop")


def t_codeloop_check_tier_match_not_retroactive():
    """[S6] 紀錄時間早於生效日照舊規則;剛好等於生效日照新規則。應抓到:新規則追溯既有紀錄,或邊界比成大於。"""
    print("t_codeloop_check_tier_match_not_retroactive")
    with tempfile.TemporaryDirectory() as d, _tm_since("2050-06-01"):
        _tm_high(d, loop="code-x", anchor_tier="light", ts="2050-05-31T23:59:59+08:00")
        rc, out, _o, _e = _tm_check(d)
        check("早於生效日一秒 → 照舊規則放行", rc == 0 and "有效留痕" in out, out[-600:])
        check("早於生效日的不印推遲提醒(時間也早於常數的才不算推遲;這筆晚於常數,所以要印)", "提醒:環境變數 LUMOS_CODELOOP_TIER_MATCH_SINCE" in _e, _e[-300:])
        _tm_marker(d, loop="code-x", anchor_tier="light", ts="2050-06-01T00:00:00+08:00")
        rc, out, _o, _e = _tm_check(d)
        check("剛好等於生效日 → 照新規則擋下", rc == 1 and "不是 high" in out, out[-600:])
        _tm_marker(d, loop="code-x", anchor_tier="light", ts="2000-01-01T00:00:00+08:00")
        rc, out, _o, _e = _tm_check(d)
        check("早於常數的舊紀錄 → 放行而且不印推遲提醒", rc == 0 and "LUMOS_CODELOOP_TIER_MATCH_SINCE" not in _e, _e[-300:])
    print("  ✓ t_codeloop_check_tier_match_not_retroactive")


def _tm_hook_forward_re():
    """推送前掛鉤放行時轉印哪些行的那串字(從掛鉤檔讀,不抄一份)。"""
    import re as _re
    text = (Path(GRAPHCTL).parent / "hooks" / "pre-push").read_text(encoding="utf-8")
    m = _re.search(r"^_cl_ok_forward_re='([^']+)'", text, _re.M)
    return _re.compile(m.group(1)) if m else None


def t_codeloop_tier_match_env_disables_all():
    """[S7] 環境變數設成遠期:推送閘比對與記通過的兩種拒絕都不生效(時間讀不動的紀錄也一樣),被認的紀錄照常數本來不算數時
    印一行掛鉤會轉印的提醒並記事件;壞值退回常數。應抓到:開關只關一半、壞時間的紀錄關不掉、推遲靜默、提醒行被掛鉤濾掉。"""
    print("t_codeloop_tier_match_env_disables_all")
    import json as _j
    fwd = _tm_hook_forward_re()
    check("★前置★ 讀得到掛鉤放行時轉印的那串字", fwd is not None, "")
    with tempfile.TemporaryDirectory() as d:
        _tm_high(d, loop="code-x", anchor_tier="light")
        for val in ("2099-01-01", "2099-01-01T00:00:00+08:00"):
            with _tm_since(val):
                n0 = len([e for e in _clp_events(d) if e.get("kind") == "warned"])
                rc, out, _o, err = _tm_check(d)
                ev = [e for e in _clp_events(d) if e.get("kind") == "warned"][n0:]
                say = [ln for ln in err.splitlines() if "LUMOS_CODELOOP_TIER_MATCH_SINCE" in ln]
                check(f"{val}:定錨 light 的紀錄(時間 2090)→ 放行", rc == 0 and "有效留痕" in out, out[-600:])
                check(f"{val}:stderr 一行提醒、以「提醒:」開頭、掛鉤會轉印、不含掛鉤記逃逸帳的字", len(say) == 1 and say[0].startswith("提醒:")
                      and fwd is not None and fwd.search(say[0]) and "tier=high 且" not in say[0], err[-400:])
                check(f"{val}:治理帳多一筆代碼審、種類 warned、內文以 tier-match-since-overridden 開頭",
                      len(ev) == 1 and str(ev[0].get("note") or ev[0].get("detail") or "").startswith("tier-match-since-overridden") and ev[0].get("undecided") == 0, str(ev)[:300])
        with _tm_since("2099-01-01"):
            r = subprocess.run([sys.executable, GRAPHCTL, "code-loop", "check", "--json", "--repo", d], capture_output=True, text=True)
            try:
                ok_json = _j.loads(r.stdout).get("blocked") is False
            except Exception:
                ok_json = False
            check("遠期:帶 --json 時標準輸出仍可整份解析", ok_json, r.stdout[-300:])
            _tm_marker(d, note="沒編號沒時間", drop=("ts",))
            rc, out, _o, _e = _tm_check(d)
            check("遠期:沒帶編號、沒有時間欄位的紀錄也放行(壞時間拿當下比,開關對它有效)", rc == 0 and "有效留痕" in out, out[-600:])
        _tm_marker(d, loop="code-x", anchor_tier="light")
        for val in ("", "2099-01-01T00:00:00", "2099-02-30"):
            with _tm_since(val):
                rc, out, _o, _e = _tm_check(d)
                check(f"壞值 {val!r} → 退回常數,2090 年的紀錄照新規則擋下", rc == 1 and "不是 high" in out, out[-600:])
                bad = [ln for ln in _e.splitlines() if "LUMOS_CODELOOP_TIER_MATCH_SINCE 的值讀不動" in ln]
                check(f"壞值 {val!r} → {'沒設不提醒' if not val else 'stderr 一行提醒值讀不動、掛鉤會轉印、不含掛鉤記逃逸帳的字'}",
                      (bad == []) if not val else (len(bad) == 1 and bad[0].startswith("提醒:") and fwd is not None
                                                   and fwd.search(bad[0]) and "tier=high 且" not in bad[0]), _e[-300:])
        with _tm_since("2099-01-01"):
            rc, out, _o, _e = _tm_check(d)
            check("讀得動的值 → 不印值讀不動那一行", "值讀不動" not in _e, _e[-300:])
    print("  ✓ t_codeloop_tier_match_env_disables_all")


def t_codeloop_tier_env_key_values():
    """[S7] 環境變數的值:取值與「值讀不動」提醒對同一個值判得一樣(逐值直接問函式,不開子程序)。
    應抓到:長得像日期但日曆上沒有的值(2099-02-30)取值退回常數、提醒卻不響;讀得動的值被誤報;沒設也提醒。"""
    print("t_codeloop_tier_env_key_values")
    m = _load_lumos_inproc()
    # 取值與提醒要對同一個值判得一樣(逐值直接問函式;長得像日期但日曆上沒有的,取值退回常數、提醒也要響)
    import contextlib as _cl
    import io as _io
    const = m._loop_ts_key(m._CODELOOP_TIER_MATCH_SINCE)
    far = m._loop_ts_key("2099-01-01T00:00:00+08:00")
    for val, want in (("亂字", "bad"), ("2099-02-30", "bad"), ("2099-13-45", "bad"), ("0000-01-01", "bad"), ("２０９９-01-01", "bad"),
                      ("2099-1-1", "bad"), ("2099-01-01T00:00:00", "bad"), ("2099-01-01", "ok"), (" 2099-01-01 ", "ok"),
                      ("2099-01-01T00:00:00+08:00", "ok"), ("", "unset"), ("   ", "unset")):
        with _tm_since(val):
            buf = _io.StringIO()
            with _cl.redirect_stderr(buf):
                m._codeloop_tier_env_warn()
            said = buf.getvalue().count("LUMOS_CODELOOP_TIER_MATCH_SINCE 的值讀不動")
            since = m._codeloop_tier_match_since_key()
        check(f"逐值 {val!r}:{ {'bad': '取值退回常數、提醒一行', 'ok': '取值用它、不提醒', 'unset': '取值用常數、不提醒'}[want] }",
              (since, said) == {"bad": (const, 1), "ok": (far, 0), "unset": (const, 0)}[want], f"since={since} said={said}")
    print("  ✓ t_codeloop_tier_env_key_values")


def t_codeloop_tier_match_env_disables_pass():
    """[S7 記通過那一半] 環境變數設成遠期:記通過的兩種拒絕(沒有審查帳、迴圈定錨不是 high)都不生效,照常數本來會拒絕的那次
    印提醒並記一筆事件;值讀不動時照常數判並提醒。應抓到:開關關不到記通過、推遲放行不留帳、壞值靜默。
    (從 t_codeloop_tier_match_env_disables_all 拆出來:合在一支,機器忙時會超過單支逾時。)"""
    print("t_codeloop_tier_match_env_disables_pass")
    with tempfile.TemporaryDirectory() as d, _tm_since("2099-01-01"):
        _make_high_tier_repo(d)
        # 記通過拿提交時間當紀錄時間;把提交時間設到 2090 年,照常數才會是「本來要拒絕、靠推遲才放行」,哪一天跑都一樣
        subprocess.run(["git", "commit", "-q", "--amend", "--no-edit"], cwd=d, capture_output=True, text=True,
                       env=dict(_os_mod.environ, GIT_COMMITTER_DATE=_TM_TS))
        _answer_stack_questions(d)
        with _tm_since("亂字"):
            r = _clp_pass(d)
            check("壞值:記通過照常數判(提交時間 2090 年、沒有審查帳 → 拒絕),stderr 提醒值讀不動", r.returncode == 2
                  and "LUMOS_CODELOOP_TIER_MATCH_SINCE 的值讀不動" in r.stderr, f"rc={r.returncode} {r.stderr[-400:]}")
        r = _clp_pass(d)
        check("遠期:沒有審查帳的 high 改動記通過不拒絕、印提醒", r.returncode == 0 and "提醒:環境變數 LUMOS_CODELOOP_TIER_MATCH_SINCE" in r.stderr,
              f"rc={r.returncode} {r.stderr[-400:]}")
        w1 = [e for e in _clp_events(d) if e.get("kind") == "warned"]
        check("遠期:沒有審查帳那次記通過,治理帳多一筆 tier-match-since-overridden", len(w1) == 1
              and str(w1[0].get("note") or w1[0].get("detail") or "").startswith("tier-match-since-overridden"), str(w1)[:300])
        _clp_ledger(d, _clp_lines([_clp_row("code-x", rnd=None, tier="light")]))
        r = _clp_pass(d, "--loop", "code-x")
        check("遠期:用定錨 light 的迴圈對 high 改動記通過不拒絕、印提醒", r.returncode == 0 and "提醒:環境變數 LUMOS_CODELOOP_TIER_MATCH_SINCE" in r.stderr,
              f"rc={r.returncode} {r.stderr[-400:]}")
        w2 = [e for e in _clp_events(d) if e.get("kind") == "warned"]
        check("遠期:定錨 light 那次記通過,治理帳再多一筆 tier-match-since-overridden", len(w2) == 2
              and str(w2[-1].get("note") or w2[-1].get("detail") or "").startswith("tier-match-since-overridden"), str(w2)[:300])
    print("  ✓ t_codeloop_tier_match_env_disables_pass")


def t_codeloop_check_high_blocks_pass_without_anchor_tier():
    """[S8] 通過紀錄帶迴圈編號、沒有定錨分級(舊版工具寫的)→ 擋下,叫人更新工具後重新記通過。
    應抓到:沒記等級的紀錄被當成 high 放行。"""
    print("t_codeloop_check_high_blocks_pass_without_anchor_tier")
    with tempfile.TemporaryDirectory() as d, _tm_since(_TM_ON):
        _tm_high(d, loop="code-x")
        rc, out, _o, _e = _tm_check(d)
        check("有編號沒定錨 → 擋下,講沒記審查等級與重記的指令", rc == 1 and "沒記審查等級" in out
              and "lumos code-loop pass --loop code-x" in out, out[-600:])
    print("  ✓ t_codeloop_check_high_blocks_pass_without_anchor_tier")


def _tm_bookkeeping_commit(d):
    """紀錄之後多一個只動簿記檔(治理帳)的提交 → 走追尾豁免那條路。"""
    p = Path(d) / "docs" / ".governance-log.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        f.write('{"ts": "2090-01-01T00:00:00+08:00", "gate": "other", "kind": "note"}\n')
    _mp_git(d, "add", "-f", "docs/.governance-log.jsonl")
    _mp_git(d, "commit", "-qm", "chore(lumos): 記錄代碼審通過")


def t_codeloop_check_bookkeeping_tail_uses_tier_match():
    """[S9] 紀錄之後只多簿記提交(追尾豁免)、紀錄的迴圈定錨 light → 擋下,原因是分級那一句不是留痕過時;定錨 high 照舊放行。
    應抓到:追尾豁免那條路漏套新判定(三個認紀錄的地方漏一個)。"""
    print("t_codeloop_check_bookkeeping_tail_uses_tier_match")
    for anchor, want in (("light", 1), ("high", 0)):
        with tempfile.TemporaryDirectory() as d, _tm_since(_TM_ON):
            _tm_high(d, loop="code-x", anchor_tier=anchor)
            _tm_bookkeeping_commit(d)
            rc, out, _o, _e = _tm_check(d)
            check(f"追尾豁免、定錨 {anchor} → rc{want}", rc == want, out[-800:])
            if want:
                check("原因句是分級那一句,不講留痕過時", "定錨分級是 light" in out and "留痕過時" not in out and "過時" not in out, out[-800:])
            else:
                check("定錨 high 走追尾豁免照舊放行", "有效留痕" in out, out[-600:])
    with tempfile.TemporaryDirectory() as d, _tm_since("2099-01-01"):
        _tm_high(d, loop="code-x", anchor_tier="light")
        _tm_bookkeeping_commit(d)
        rc, out, _o, err = _tm_check(d)
        ev = [e for e in _clp_events(d) if e.get("kind") == "warned"]
        check("生效日被推遲、追尾豁免、定錨 light → 放行", rc == 0 and "有效留痕" in out, out[-600:])
        check("生效日被推遲、追尾豁免 → stderr 印提醒、治理帳一筆 tier-match-since-overridden",
              "提醒:環境變數 LUMOS_CODELOOP_TIER_MATCH_SINCE 把" in err and len(ev) == 1
              and str(ev[0].get("note") or ev[0].get("detail") or "").startswith("tier-match-since-overridden"), f"{err[-300:]} {str(ev)[:200]}")
    print("  ✓ t_codeloop_check_bookkeeping_tail_uses_tier_match")


def t_codeloop_check_tier_match_from_ledger_event():
    """[S10] 本機紀錄檔不在、只有治理帳事件(CI 的情況)→ 判定與本機一致。應抓到:從治理帳還原紀錄時沒把編號與定錨分級帶出來。"""
    print("t_codeloop_check_tier_match_from_ledger_event")
    for anchor, want in (("light", 1), ("high", 0)):
        with tempfile.TemporaryDirectory() as d, _tm_since(_TM_ON):
            _make_high_tier_repo(d)
            _tm_event(d, _mp_git(d, "rev-parse", "HEAD"), loop="code-x", anchor=anchor)
            check("★前置★ 沒有本機紀錄檔", _codeloop_read(d, _TM_BRANCH) is None, "")
            rc, out, _o, _e = _tm_check(d)
            check(f"只有治理帳事件、定錨 {anchor} → rc{want}", rc == want and ("不是 high" in out if want else "來源 治理帳" in out), out[-800:])
    print("  ✓ t_codeloop_check_tier_match_from_ledger_event")


def _tm_merge_setup(d, events):
    """主線 → 分支(高風險、沒記通過)→ 手寫治理帳事件(events:[(哪個提交, 參數)],提交寫 'C' 代表分支上那個程式提交)→ 帳本提交 → 合併。
    回 (主線頂端, 合併提交)。"""
    base, _p = _mp_feature(d, review=False)
    code = _mp_git(d, "rev-parse", "HEAD")
    for sha, kw in events:
        _tm_event(d, code if sha == "C" else sha, **kw)
    _mp_commit_all(d, "chore(lumos): 記錄代碼審通過")
    return base, _mp_merge(d)


def t_codeloop_merge_side_uses_tier_match():
    """[S11] 合併提交認合進來那一側的紀錄也套同一條比對;較新 light、較舊 high 都有效時認較舊那筆。
    應抓到:合併那一側漏套新判定;或較新一筆不算數就整側放棄、不試較舊的。"""
    print("t_codeloop_merge_side_uses_tier_match")
    with tempfile.TemporaryDirectory() as d, _tm_since(_TM_ON):
        base, m = _tm_merge_setup(d, [("C", {"loop": "code-l", "anchor": "light"})])
        rc, v, out = _mp_check(d, base, m)
        why = v.get("reason") or ""
        check("那一側只有定錨 light 的紀錄 → 擋下,原因含定錨分級", rc == 1 and "code-l" in why and "不是 high" in why, out[-900:])
    with tempfile.TemporaryDirectory() as d, _tm_since(_TM_ON):
        base, m = _tm_merge_setup(d, [("C", {"loop": "code-h", "anchor": "high"}), ("C", {"loop": "code-l", "anchor": "light"})])
        rc, v, out = _mp_check(d, base, m)
        why = v.get("reason") or ""
        check("較新 light、較舊 high 都有效 → 認較舊那筆放行(不是靠補足)", rc == 0 and "合進來那一側" in why and "補足" not in why, out[-900:])
    with tempfile.TemporaryDirectory() as d, _tm_since("2099-01-01"):
        base, m = _tm_merge_setup(d, [("C", {"loop": "code-l", "anchor": "light"})])
        n0 = len([e for e in _clp_events(d) if e.get("kind") == "warned"])
        rc, v, out = _mp_check(d, base, m)
        ev = [e for e in _clp_events(d) if e.get("kind") == "warned"][n0:]
        check("生效日被推遲、合進來那一側只有定錨 light 的紀錄 → 放行", rc == 0 and "合進來那一側" in (v.get("reason") or ""), out[-900:])
        check("生效日被推遲、合併那一側 → 輸出印提醒、治理帳多一筆 tier-match-since-overridden",
              "提醒:環境變數 LUMOS_CODELOOP_TIER_MATCH_SINCE 把" in out and len(ev) == 1
              and str(ev[0].get("note") or ev[0].get("detail") or "").startswith("tier-match-since-overridden"), f"{out[-300:]} {str(ev)[:200]}")
    print("  ✓ t_codeloop_merge_side_uses_tier_match")


def t_codeloop_pass_refuses_low_anchor_for_high_diff():
    """[S12] 這段改動判 high、--loop 指的迴圈定錨不是 high → 拒絕記通過(pass-refused:tier-mismatch),印新編號 high 迴圈的指令,
    而且排在輕量規則失效那條之前;分級不是 high 時不在這一步擋。應抓到:記通過不看當下改動的分級。"""
    print("t_codeloop_pass_refuses_low_anchor_for_high_diff")
    cases = (("曾抓到 major 的輕量迴圈", [_clp_row("code-x", rnd=None, tier="light", sev="major")], False),
             ("定錨 standard、已凍結", [_clp_row("code-x", tier="standard")], True))
    for name, rows, frozen in cases:
        with tempfile.TemporaryDirectory() as d, _tm_since(_TM_ON):
            _make_high_tier_repo(d)
            lines = _clp_lines(rows)
            _clp_ledger(d, lines)
            if frozen:
                _clp_verdict(d, "code-x", lines)
            r = _clp_pass(d, "--loop", "code-x")
            _clp_blocked(name, d, r, "lumos loop next code-x-high --tier high", "skip")
            check(f"{name}:不印開 standard 迴圈的指令", "code-x-std" not in r.stderr, r.stderr[-400:])
            check(f"{name}:落帳代碼是 tier-mismatch", any(str(e.get("note", "")).startswith("pass-refused:tier-mismatch")
                                                         for e in _clp_events(d)), str(_clp_events(d))[:300])
    with tempfile.TemporaryDirectory() as d, _tm_since(_TM_ON):
        _clp_repo(d, rows=[_clp_row("code-x", rnd=None, tier="light")], frozen=False)
        r = _clp_pass(d, "--loop", "code-x")
        check("起點等於 HEAD(分級不是算出來的 high)→ 不在這一步擋,輕量迴圈照舊記得了", r.returncode == 0, r.stderr[-400:])
    print("  ✓ t_codeloop_pass_refuses_low_anchor_for_high_diff")


def t_codeloop_tier_match_non_high_unchanged():
    """[S13] 改動不是 high:推送閘與記通過印的字、結束碼跟原本一樣(規則生效中)。應抓到:新規則波及不是 high 的改動。"""
    print("t_codeloop_tier_match_non_high_unchanged")
    with tempfile.TemporaryDirectory() as d, _tm_since(_TM_ON):
        _git_init_commit(d)
        (Path(d) / "docs").mkdir()
        rc, out, _o, _e = _tm_check(d)
        check("不是 high、沒有任何紀錄 → 放行", rc == 0 and "BLOCKED" not in out, out[-400:])
        r = _clp_pass(d)
        check("沒有審查帳、不是 high → 記通過照舊成功並印沒有驗", r.returncode == 0 and "沒有驗" in r.stdout
              and "LUMOS_CODELOOP_TIER_MATCH_SINCE" not in r.stderr, (r.stdout + r.stderr)[-400:])
    with tempfile.TemporaryDirectory() as d, _tm_since(_TM_ON):
        _clp_repo(d, rows=[_clp_row("code-x", rnd=None, tier="light")], frozen=False)
        r = _clp_pass(d, "--loop", "code-x")
        check("輕量迴圈、不是 high → 記通過照舊成功", r.returncode == 0 and "已留痕" in r.stdout, (r.stdout + r.stderr)[-400:])
    print("  ✓ t_codeloop_tier_match_non_high_unchanged")


def _tm_last_pass_event(d):
    ev = [e for e in _clp_events(d) if e.get("kind") == "passed"]
    return ev[-1] if ev else {}


def t_codeloop_pass_writes_loop_and_anchor_tier():
    """[S15] 記通過把迴圈編號與定錨分級寫進本機紀錄檔與治理帳事件(輕量放行那條路也要),接著推送閘放行;帳上沒記分級時只寫編號;
    沒有審查帳、不是 high 時兩個欄位都不寫。應抓到:寫入端沒寫(那推送閘就永遠拿不到證據),或沒值時寫了空欄位。"""
    print("t_codeloop_pass_writes_loop_and_anchor_tier")
    with tempfile.TemporaryDirectory() as d, _tm_since(_TM_ON):
        _make_high_tier_repo(d)
        lines = _clp_lines([_clp_row("code-x")])
        _clp_ledger(d, lines)
        _clp_verdict(d, "code-x", lines)
        r = _clp_pass(d, "--loop", "code-x")
        rec, ev = _codeloop_read(d, _TM_BRANCH) or {}, _tm_last_pass_event(d)
        check("定錨 high 的迴圈對 high 改動記通過 → 成功", r.returncode == 0, r.stderr[-500:])
        check("本機紀錄檔有 loop 與 anchor_tier", rec.get("loop") == "code-x" and rec.get("anchor_tier") == "high", str(rec))
        check("治理帳事件有 nodes 與 anchor_tier", ev.get("nodes") == ["code-x"] and ev.get("anchor_tier") == "high", str(ev)[:300])
        rc, out, _o, _e = _tm_check(d)
        check("接著推送閘放行", rc == 0 and "有效留痕" in out, out[-600:])
    with tempfile.TemporaryDirectory() as d, _tm_since(_TM_ON):
        _clp_repo(d, rows=[_clp_row("code-x", rnd=None, tier="light")], frozen=False)
        r = _clp_pass(d, "--loop", "code-x")
        rec, ev = _codeloop_read(d, _git_branch(d)) or {}, _tm_last_pass_event(d)
        check("輕量放行那條路也寫 loop 與 anchor_tier(light)", r.returncode == 0 and rec.get("loop") == "code-x"
              and rec.get("anchor_tier") == "light" and ev.get("anchor_tier") == "light", f"{r.stderr[-200:]} {rec} {str(ev)[:200]}")
    with tempfile.TemporaryDirectory() as d, _tm_since(_TM_ON):
        row = _clp_row("code-x")
        row.pop("tier")
        lines = _clp_repo(d, rows=[row])
        r = _clp_pass(d, "--loop", "code-x")
        rec, ev = _codeloop_read(d, _git_branch(d)) or {}, _tm_last_pass_event(d)
        check("帳上每一列都沒記分級 → 只寫 loop、不寫 anchor_tier", r.returncode == 0 and rec.get("loop") == "code-x"
              and "anchor_tier" not in rec and "anchor_tier" not in ev, f"{r.stderr[-200:]} {rec} {str(ev)[:200]}")
    with tempfile.TemporaryDirectory() as d, _tm_since(_TM_ON):
        _git_init_commit(d)
        (Path(d) / "docs").mkdir()
        r = _clp_pass(d)
        rec, ev = _codeloop_read(d, _git_branch(d)) or {}, _tm_last_pass_event(d)
        check("沒有審查帳、不是 high → 成功,兩個欄位都沒有", r.returncode == 0 and "loop" not in rec and "anchor_tier" not in rec
              and "anchor_tier" not in ev and ev.get("nodes") == [], f"{r.stderr[-200:]} {rec} {str(ev)[:200]}")
        check("事件只比原本多「審過的內容」那一格,沒有多出別的欄位", list(ev) == ["ts", "commit", "gate", "kind", "hard", "nodes", "detail", "branch", "head_sha", "reviewed"], str(list(ev)))
    print("  ✓ t_codeloop_pass_writes_loop_and_anchor_tier")


def t_codeloop_check_tier_match_malformed_fields():
    """[S16] 紀錄欄位長得不對 → 一律擋下、不丟例外,各自落到對的原因句;時間長得不對拿當下比(定錨 light 的照樣擋)。
    應抓到:畸形值讓比對丟例外,或被當成 high 放行。"""
    print("t_codeloop_check_tier_match_malformed_fields")
    good = {"loop": "code-x", "anchor_tier": "high"}
    cases = (("定錨 High(大小寫不同)", dict(good, anchor_tier="High"), (), "不是 high"),
             ("定錨前後帶空白", dict(good, anchor_tier=" high "), (), "不是 high"),
             ("定錨是清單", dict(good, anchor_tier=["high"]), (), "沒記審查等級"),
             ("定錨是空字串", dict(good, anchor_tier=""), (), "沒記審查等級"),
             ("編號是空字串", dict(good, loop=""), (), "沒帶審查迴圈"),
             ("編號只有空白", dict(good, loop="   "), (), "沒帶審查迴圈"),
             ("編號是數字", dict(good, loop=7), (), "沒帶審查迴圈"),
             ("編號是清單", dict(good, loop=["code-x"]), (), "沒帶審查迴圈"),
             ("有定錨、沒有編號", dict(good), ("loop",), "沒帶審查迴圈"),
             ("時間是空字串(定錨 light)", dict(good, anchor_tier="light", ts=""), (), "不是 high"),
             ("沒有時間欄位(定錨 light)", dict(good, anchor_tier="light"), ("ts",), "不是 high"),
             ("時間不帶時區(定錨 light)", dict(good, anchor_tier="light", ts="2090-01-01T00:00:00"), (), "不是 high"),
             ("時間是數字(定錨 light)", dict(good, anchor_tier="light", ts=20900101), (), "不是 high"))
    m = _load_lumos_inproc()
    live = ("定錨是清單", "編號是數字", "沒有時間欄位(定錨 light)", "時間是數字(定錨 light)")
    with _tm_since(_TM_ON):
        base = {"status": "passed", "ts": _TM_TS}
        check("★前置★ 判定函式:基底紀錄(帶編號、定錨 high)算數", m._codeloop_record_tier_ok(dict(base, **good), "high")[0] is True, "")
        for name, fields, drop, want in cases:
            rec = dict(base, **fields)
            for k in drop:
                rec.pop(k, None)
            try:
                got = m._codeloop_record_tier_ok(rec, "high")
            except Exception as ex:
                got = (None, repr(ex), None)
            check(f"判定函式:{name} → 不算數、不丟例外、原因句含「{want}」", got[0] is False and want in str(got[1]), str(got)[:300])
    with tempfile.TemporaryDirectory() as d, _tm_since(_TM_ON):
        _make_high_tier_repo(d)
        _tm_marker(d, **good)
        rc, out, _o, _e = _tm_check(d)
        check("★前置★ 實跑:基底紀錄(帶編號、定錨 high)放行,下面每一種只弄壞一個欄位", rc == 0, out[-400:])
        for name, fields, drop, want in cases:
            if name not in live:
                continue
            _tm_marker(d, drop=drop, **fields)
            rc, out, _o, err = _tm_check(d)
            check(f"實跑:{name} → 擋下(rc1)、沒有 Traceback、原因句含「{want}」", rc == 1 and "Traceback" not in err and want in out, out[-500:])
        import shutil as _sh
        _sh.rmtree(Path(d) / "governance" / "code-loop")
        import json as _j
        sha = _mp_git(d, "rev-parse", "HEAD")
        with open(Path(d) / "docs" / ".governance-log.jsonl", "a", encoding="utf-8") as f:
            f.write(_j.dumps({"ts": _TM_TS, "commit": sha[:7], "gate": "code-loop", "kind": "passed", "hard": False, "nodes": "code-x",
                              "anchor_tier": "high", "detail": "n", "branch": _TM_BRANCH, "head_sha": sha}, ensure_ascii=False) + "\n")
        rc, out, _o, err = _tm_check(d)
        check("治理帳事件的 nodes 是字串 → 當沒有編號,擋下不當掉", rc == 1 and "Traceback" not in err and "沒帶審查迴圈" in out, out[-500:])
    print("  ✓ t_codeloop_check_tier_match_malformed_fields")


def t_codeloop_check_tier_block_env_skip_unchanged():
    """[S17] 因分級不算數而要擋、既有的環境變數跳過開著 → 照舊放行並照舊記跳過事件(閘與種類相同、內文開頭相同,後面接新的原因句)。
    應抓到:新的擋下繞過既有的環境變數跳過,或跳過時不留帳。"""
    print("t_codeloop_check_tier_block_env_skip_unchanged")
    with tempfile.TemporaryDirectory() as d, _tm_since(_TM_ON):
        _tm_high(d, loop="code-x", anchor_tier="light")
        rc, out, _o, _e = _tm_check(d, env={"LUMOS_SKIP_CODE_LOOP": "1"})
        check("環境變數跳過開著 → 放行、原因是被環境變數跳過", rc == 0 and "被 env 跳過" in out, out[-600:])
        ev = [e for e in _clp_events(d) if e.get("kind") == "skipped-env"]
        body = str(ev[0].get("note") or ev[0].get("detail") or "") if ev else ""
        check("記一筆 skipped-env,內文開頭照舊、後面接分級原因句", len(ev) == 1 and body.startswith("env LUMOS_SKIP_CODE_LOOP=1;原本會擋的理由:")
              and "定錨分級是 light" in body, str(ev)[:400])
    print("  ✓ t_codeloop_check_tier_block_env_skip_unchanged")


def t_codeloop_pass_refuses_high_without_ledger():
    """[S18] 改動判 high、這個工作目錄沒有審查帳 → 帶不帶 --loop 都拒絕記通過(pass-refused:high-needs-loop),訊息給三條出口;
    專案沒有知識庫時明講開不了迴圈、只給 skip。應抓到:沒有審查帳就直接放行(新工作目錄不用審就記得了通過)。"""
    print("t_codeloop_pass_refuses_high_without_ledger")
    for args, extra in (((), ()), (("--loop", "code-zz"), ("code-zz",))):
        with tempfile.TemporaryDirectory() as d, _tm_since(_TM_ON):
            _make_high_tier_repo(d)
            r = _clp_pass(d, *args)
            name = "帶 --loop" if args else "不帶 --loop"
            _clp_blocked(name, d, r, "回那個目錄", "從那個目錄推送", "lumos loop next <編號> --tier high", "skip", *extra)
            check(f"{name}:落帳代碼是 high-needs-loop", any(str(e.get("note", "")).startswith("pass-refused:high-needs-loop")
                                                          for e in _clp_events(d)), str(_clp_events(d))[:300])
    with tempfile.TemporaryDirectory() as d, _tm_since(_TM_ON):
        _make_high_tier_repo(d)
        import shutil as _sh
        _sh.rmtree(Path(d) / "docs" / "demo-knowledge")
        r = _clp_pass(d)
        check("沒有知識庫:拒絕(rc2)、沒有 Traceback", r.returncode == 2 and "Traceback" not in r.stderr, r.stderr[-500:])
        check("沒有知識庫:訊息明講沒有知識庫、給 skip、不叫人開迴圈", "沒有知識庫" in r.stderr and "skip" in r.stderr
              and "loop next" not in r.stderr, r.stderr[-500:])
    print("  ✓ t_codeloop_pass_refuses_high_without_ledger")


def _tm_two_step(d, first, second):
    """分兩步的分支:甲(高風險程式提交)記 first;乙(之後動一支不是簿記的檔)記 second;帳本提交後合併。
    first、second 是 _tm_event 的參數或 None(不記)。回 (主線頂端, 合併提交)。"""
    base, _p = _mp_feature(d, review=False)
    a = _mp_git(d, "rev-parse", "HEAD")
    if first is not None:
        _tm_event(d, a, **first)
    (Path(d) / "notes.txt").write_text("之後的小改動\n", encoding="utf-8")
    _mp_git(d, "add", "notes.txt")
    _mp_git(d, "commit", "-qm", "小改動")
    b = _mp_git(d, "rev-parse", "HEAD")
    _answer_stack_questions(d)
    if second is not None:
        _tm_event(d, b, **second)
    _mp_commit_all(d, "chore(lumos): 記錄代碼審通過")
    return base, _mp_merge(d)


def t_codeloop_merge_side_earlier_high_review_counts():
    """[S19] 合併那一側最新一筆有效的通過紀錄分級不算數,而那一側自己的提交上有一筆較早的 high 審查(之後動過程式也算)→ 放行並講補足;
    較早那筆落在主線上、或那一側沒有任何有效紀錄 → 擋下。應抓到:照規矩分兩次推的分支合併後被擋;或主線上的舊 high 紀錄被拿來補。"""
    print("t_codeloop_merge_side_earlier_high_review_counts")
    hi = {"loop": "code-h", "anchor": "high"}
    with tempfile.TemporaryDirectory() as d, _tm_since(_TM_ON):
        base, m = _tm_two_step(d, hi, {"loop": "code-l", "anchor": "light"})
        rc, v, out = _mp_check(d, base, m)
        why = v.get("reason") or ""
        check("第一組:較早 high、最新 light 有效 → 放行,講補足與較早那筆的編號", rc == 0 and "補足" in why and "code-h" in why, out[-900:])
    with tempfile.TemporaryDirectory() as d, _tm_since(_TM_ON):
        base, _p = _mp_feature(d, review=False)
        _tm_event(d, base, loop="code-h", anchor="high", branch="main")
        (Path(d) / "notes.txt").write_text("之後的小改動\n", encoding="utf-8")
        _mp_git(d, "add", "notes.txt")
        _mp_git(d, "commit", "-qm", "小改動")
        _answer_stack_questions(d)
        _tm_event(d, _mp_git(d, "rev-parse", "HEAD"), loop="code-l", anchor="light")
        _mp_commit_all(d, "chore(lumos): 記錄代碼審通過")
        m = _mp_merge(d)
        rc, v, out = _mp_check(d, base, m)
        why = v.get("reason") or ""
        check("第二組:high 紀錄在主線上 → 擋下,只講最新那筆的分級、不講無留痕", rc == 1 and "code-l" in why and "不是 high" in why
              and "無留痕" not in why, out[-900:])
    with tempfile.TemporaryDirectory() as d, _tm_since(_TM_ON):
        base, m = _tm_two_step(d, hi, None)
        rc, v, out = _mp_check(d, base, m)
        check("第三組:較早 high、之後動了程式但沒有紀錄 → 擋下,原因是那一側沒有有效的紀錄", rc == 1
              and "之後只動簿記檔的紀錄" in (v.get("reason") or ""), out[-900:])
    for name, second in (("沒帶編號", {}), ("有編號沒定錨", {"loop": "code-old"})):
        with tempfile.TemporaryDirectory() as d, _tm_since(_TM_ON):
            base, m = _tm_two_step(d, hi, second)
            rc, v, out = _mp_check(d, base, m)
            check(f"第四組:最新那筆{name} → 一樣由較早的 high 補足放行", rc == 0 and "補足" in (v.get("reason") or ""), out[-900:])
    print("  ✓ t_codeloop_merge_side_earlier_high_review_counts")


def t_codeloop_tier_reasons_keep_escape_prefix():
    """[S20] 三種分級原因句都以推送前掛鉤記逃逸帳認的那串字開頭,擋下的輸出含那串字;生效日被推遲的提醒行不含。
    應抓到:新原因句換了開頭,掛鉤自動記的「高風險缺審查留痕」逃逸帳靜默失效。"""
    print("t_codeloop_tier_reasons_keep_escape_prefix")
    m = _load_lumos_inproc()
    mark = m._PREPUSH_ESCAPE_MARKERS[1]
    hook = (Path(GRAPHCTL).parent / "hooks" / "pre-push").read_text(encoding="utf-8")
    check("★前置★ 掛鉤真的用這串字比對輸出", f'grep -q "{mark}"' in hook, mark)
    recs = (("定錨不是 high", {"status": "passed", "loop": "code-x", "anchor_tier": "light"}),
            ("沒記審查等級", {"status": "passed", "loop": "code-x"}),
            ("沒帶審查迴圈", {"status": "passed"}))
    for name, rec in recs:
        why = m._codeloop_tier_reason(rec) or ""
        check(f"{name}:原因句以掛鉤認的那串字開頭", why.startswith(mark), why[:80])
    check("提醒行不含掛鉤認的那串字", mark not in m._CODELOOP_TIER_DEFER_SAY, m._CODELOOP_TIER_DEFER_SAY)
    why = m._codeloop_tier_reason({"status": "passed", "loop": "x" + mark + "y", "anchor_tier": "light"}) or ""
    check("迴圈編號裡剛好含那串字 → 嵌進去的值被拆開,整句只有開頭那一次", why.count(mark) == 1, why[:160])
    with tempfile.TemporaryDirectory() as d, _tm_since(_TM_ON):
        _make_high_tier_repo(d)
        for name, rec in recs:
            _tm_marker(d, **{k: v for k, v in rec.items() if k != "status"})
            rc, out, _o, _e = _tm_check(d)
            check(f"{name}:擋下的輸出含那串字(掛鉤會記逃逸帳)", rc == 1 and mark in out, out[-400:])
    print("  ✓ t_codeloop_tier_reasons_keep_escape_prefix")


def t_codeloop_pass_requires_clean_mechanical():
    """[S2] code-loop pass 從主線分岔點到 HEAD 有未放行的新增告警或表態不完整 → 不寫留痕、rc2、印擋下原因與修法、
    治理帳留一筆 code-loop-pass 擋下;pitfalls 出錯時新增告警照跑;沒有審查帳或走 light 時照樣先跑;工具沒裝照推送前閘
    自動放行並記帳;分岔點等於 HEAD 直接放行不記帳;兩道都乾淨照舊寫留痕;skip 不受影響;pass 與推送檢查走同一個收集模式,
    pass 只跑兩道(安全證據、端到端驗收、合約測試不跑)。
    翻紅釘:pass 不呼叫機械檢查 → ①②③⑤紅;擋下不記帳或記錯閘名 → ①⑤紅;放在留痕驗證之後 → ②③紅(light/沒帶編號先走掉);
    只跑兩道的選項沒生效 → ⑨紅;不帶收集模式 → ⑧⑨紅(pitfalls 失敗時新增告警不跑)。"""
    print("t_codeloop_pass_requires_clean_mechanical")
    import shutil as _sh
    import subprocess as _sp
    helper = Path(tempfile.mkdtemp(prefix="gctl-lcph-"))
    roots = []
    bad_cmd = _lng_fake_linter(helper, "fake.py", [["BAD", "R1", "不准用 BAD"]])
    missing_cmd = "lumos-no-such-tool-xyz {LINT_SARIF_OUT} {LINT_FILES}"
    try:
        def mk(cmds, head):
            root, _sha, git = _lnc_repo(helper, cmds, head, branch="feat")
            roots.append(root)
            return root, git

        def passed_events(root):
            return [e for e in _lnc_gov(root, "code-loop") if e.get("kind") == "passed"]

        # ① 沒有審查帳 + 分支帶進新增告警 → rc2、不寫留痕、印原因與修法、記 code-loop-pass 擋下
        root, _g = mk([bad_cmd], {"app.py": "a = 1\nBAD = 2\n"})
        r = _lcp_pass(root)
        e = r.stdout + r.stderr
        check("①新增告警 → rc2", r.returncode == 2, f"rc={r.returncode} {e[-600:]}")
        check("①不寫留痕(marker 與 passed 帳都沒有)", _codeloop_read(root, "feat") is None and passed_events(root) == [],
              str(_lnc_gov(root))[:400])
        check("①印擋下原因(檔:行、規則)與修法(放行指令、修好重跑 pass)",
              "app.py:2" in r.stderr and "R1" in r.stderr and "lumos lint-waive" in r.stderr and "code-loop pass" in r.stderr,
              r.stderr[-800:])
        blk = [x for x in _lnc_gov(root, "code-loop-pass") if x.get("kind") == "blocked"]
        check("①治理帳留一筆 code-loop-pass 擋下(hard、綁 HEAD、帶種類)", len(blk) == 1 and blk[0].get("hard") is True
              and blk[0].get("head_sha") == _na_head(root) and blk[0].get("blocks") == ["lint_new"], str(_lnc_gov(root))[:600])
        # 修好(放行)之後同一個現場照舊寫留痕:擋下的是那條告警,不是 pass 本身壞了
        import re as _re
        keys = _re.findall(r"lumos lint-waive (\S+)", r.stderr)
        if keys:
            _sp.run([sys.executable, GRAPHCTL, "lint-waive", keys[0].strip("'"), "--note", "測試:放行後再記通過",
                     "--repo", str(root)], capture_output=True, text=True, timeout=60, stdin=_sp.DEVNULL)
        r = _lcp_pass(root)
        check("①放行後重跑 pass → rc0、寫留痕", r.returncode == 0 and (_codeloop_read(root, "feat") or {}).get("status") == "passed",
              f"keys={keys} rc={r.returncode} {r.stderr[-400:]}")

        # ② 有審查帳但沒帶編號:機械檢查排在留痕驗證之前 → 擋的是新增告警,不是「要帶編號」
        root, _g = mk([bad_cmd], {"app.py": "a = 1\nBAD = 2\n"})
        _clp_ledger(root, _clp_lines([_clp_row("code-x")]))
        r = _lcp_pass(root)
        check("②有審查帳沒帶編號 → 先被新增告警擋(rc2、記 code-loop-pass、沒有 pass-refused)",
              r.returncode == 2 and [x.get("kind") for x in _lnc_gov(root, "code-loop-pass")] == ["blocked"]
              and not [x for x in _lnc_gov(root, "code-loop") if str(x.get("note", "")).startswith("pass-refused")],
              f"rc={r.returncode} {str(_lnc_gov(root))[:500]}")

        # ③ 走 light 的迴圈:light 那條提早返回之前就先跑兩道
        lines = _clp_lines([_clp_row("code-x", rnd=None, tier="light")])
        root, _g = mk([bad_cmd], {"app.py": "a = 2\n"})
        _clp_ledger(root, lines)
        r = _lcp_pass(root, "--loop", "code-x")
        check("③前置:light 迴圈、改動乾淨 → rc0(真的走到 light 放行)", r.returncode == 0
              and (passed_events(root) or [{}])[-1].get("nodes") == ["code-x"], f"rc={r.returncode} {r.stderr[-300:]}")
        root, _g = mk([bad_cmd], {"app.py": "a = 1\nBAD = 2\n"})
        _clp_ledger(root, lines)
        r = _lcp_pass(root, "--loop", "code-x")
        check("③light 迴圈、有新增告警 → 照樣先擋(rc2、不寫留痕、記 code-loop-pass)",
              r.returncode == 2 and _codeloop_read(root, "feat") is None and len(_lnc_gov(root, "code-loop-pass")) == 1,
              f"rc={r.returncode} {r.stderr[-300:]}")

        # ④ 工具沒裝 → 照推送前閘自動放行並記帳;兩道都乾淨 → 照舊寫留痕
        root, _g = mk([missing_cmd], {"app.py": "a = 1\nBAD = 2\n"})
        r = _lcp_pass(root)
        fo = [x for x in _lnc_gov(root, "lint-new") if x.get("kind") == "fail-open"]
        check("④工具沒裝 → rc0、寫留痕、記一筆新增告警閘的自動放行帳", r.returncode == 0
              and (_codeloop_read(root, "feat") or {}).get("status") == "passed" and len(fo) == 1
              and _lnc_gov(root, "code-loop-pass") == [], f"rc={r.returncode} {str(_lnc_gov(root))[:500]}")
        root, git = mk([bad_cmd], {"app.py": "a = 2\n"})
        r = _lcp_pass(root)
        check("④兩道都乾淨 → rc0、照舊寫留痕、不記擋下", r.returncode == 0 and (_codeloop_read(root, "feat") or {}).get("status") == "passed"
              and _lnc_gov(root, "code-loop-pass") == [], f"rc={r.returncode} {r.stderr[-300:]}")

        # ⑤ 分岔點等於 HEAD(沒有改動)→ 直接放行不記帳:用沒裝的工具當探針,只要跑了就會記一筆自動放行
        root, git = mk([missing_cmd], {"app.py": "a = 2\n"})
        # 簽出一支頂端就在本機 main 上的分支(2026-12-04 改:原本簽出 main 本身;本機預設範圍拿掉目前分支自己當主線候選後,
        # 沒有遠端的 main 不再是「分岔點等於 HEAD」——2026-12-06 起改走沒有遠端的放行出口、記一筆 fail-open,
        # 這裡要驗的是「沒有任何帳」,所以照舊簽出分支——Projects/代碼審收尾順序_計劃 範圍 1)
        git("checkout", "-q", "-b", "same-as-main", "main")
        r = _lcp_pass(root)
        others = [x for x in _lnc_gov(root) if not (x.get("gate") == "code-loop" and x.get("kind") == "passed")]
        check("⑤分岔點等於 HEAD → rc0、寫留痕、除了 passed 那筆沒有任何帳", r.returncode == 0
              and (_codeloop_read(root, "same-as-main") or {}).get("status") == "passed" and others == [], f"rc={r.returncode} {others}")

        # ⑥ code-loop skip 不受影響:有新增告警照樣寫 skipped
        root, _g = mk([bad_cmd], {"app.py": "a = 1\nBAD = 2\n"})
        r = _lcp_pass(root, sub="skip")
        check("⑥skip 有新增告警照樣 rc0、寫 skipped、不記擋下", r.returncode == 0
              and (_codeloop_read(root, "feat") or {}).get("status") == "skipped" and _lnc_gov(root, "code-loop-pass") == [],
              f"rc={r.returncode} {r.stderr[-300:]}")

        # ⑦ 表態不完整(行程內,表態判定換成假的)→ rc2、印表態擋下、記帳帶 dispositions
        root, _g = mk(None, {"app.py": "a = 2\n"})
        rc, _o, e, calls, seen = _lcp_inproc(root, "pass", disp=True)
        blk = [x for x in _lnc_gov(root, "code-loop-pass") if x.get("kind") == "blocked"]
        check("⑦表態不完整 → rc2、印表態擋下、不寫留痕", rc == 2 and "表態不完整" in e and _codeloop_read(root, "feat") is None,
              f"rc={rc} {e[-500:]}")
        check("⑦治理帳記 code-loop-pass 擋下、種類 dispositions", len(blk) == 1 and blk[0].get("blocks") == ["dispositions"], str(blk))

        # ⑧ pitfalls 出錯時新增告警那道照跑
        root, _g = mk(None, {"app.py": "a = 2\n"})
        rc, _o, e, calls, seen = _lcp_inproc(root, "pass", pf="fail", lint=True)
        check("⑧pitfalls 出錯、有新增告警 → 新增告警照跑並擋下(rc2)", rc == 2 and ("lint",) in calls
              and [x.get("blocks") for x in _lnc_gov(root, "code-loop-pass")] == [["lint_new"]], f"rc={rc} {calls} {e[-400:]}")
        rc, _o, e, calls, seen = _lcp_inproc(root, "pass", pf="fail")
        check("⑧pitfalls 出錯、新增告警乾淨 → 放行寫留痕", rc == 0 and ("lint",) in calls
              and (_codeloop_read(root, "feat") or {}).get("status") == "passed", f"rc={rc} {calls} {e[-300:]}")

        # ⑨b 分級是 high、沒有留痕:兩道不含代碼審留痕那道(帶進來會讓 pass 自己擋自己)。審查等級比對還沒生效時照樣記通過;
        # 生效後沒有審查帳的 high 改動拒絕記通過(Projects/高風險改動要高風險審查留痕_計劃),但原因是沒開審查、不是那兩道擋下
        root, _g = mk(None, {"app.py": "a = 2\n"})
        rc, _o, e, calls, seen = _lcp_inproc(root, "pass", tier="high")
        check("⑨b tier=high 沒留痕、等級比對沒生效 → pass 照樣 rc0、寫留痕、不記擋下", rc == 0
              and (_codeloop_read(root, "feat") or {}).get("status") == "passed" and _lnc_gov(root, "code-loop-pass") == [], f"rc={rc} {e[-400:]}")
        root, _g = mk(None, {"app.py": "a = 2\n"})
        with _tm_since(_TM_ON):
            rc, _o, e, calls, seen = _lcp_inproc(root, "pass", tier="high")
        check("⑨b tier=high 沒留痕、等級比對生效 → 拒絕(rc2)、不寫留痕、那兩道沒記擋下", rc == 2 and _codeloop_read(root, "feat") is None
              and _lnc_gov(root, "code-loop-pass") == [] and "沒有審查帳" in e, f"rc={rc} {e[-400:]}")

        # ⑨ pass 與推送檢查走同一個收集模式;pass 只跑兩道,推送檢查照舊全跑
        root, _g = mk(None, {"app.py": "a = 2\n"})
        rc, _o, e, calls, seen = _lcp_inproc(root, "pass", disp=True, lint=True)
        check("⑨pass 走收集模式:兩道都擋時兩道都記", rc == 2 and seen and seen[0].get("keep_going") is True
              and [x.get("blocks") for x in _lnc_gov(root, "code-loop-pass")] == [["dispositions", "lint_new"]],
              f"rc={rc} {seen} {str(_lnc_gov(root, 'code-loop-pass'))[:300]}")
        check("⑨pass 只跑兩道:安全證據、端到端驗收、合約測試都沒叫", ("disp", "standard") in calls and ("lint",) in calls
              and not [c for c in calls if c[0] in ("security", "e2e", "bound")], str(calls))
        rc, _o, e, calls, seen = _lcp_inproc(root, "check", disp=True, lint=True)
        check("⑨推送檢查(check --keep-going)照舊六道都叫、同一個收集模式", rc == 1 and seen and seen[0].get("keep_going") is True
              and {"security", "e2e", "bound", "disp", "lint"} <= {c[0] for c in calls}, f"rc={rc} {calls}")
    finally:
        _sh.rmtree(helper, ignore_errors=True)
        for x in roots:
            _sh.rmtree(x, ignore_errors=True)
# ── Android 寫法情境題(Projects/Android寫法語意情境表態與盲判_計劃 範圍 1 到 3)──────────────
# 測試用的小型決策表:列的內容是手寫的,預期的段與證據判定都由下面每支測試按條款字面手算,不呼叫被測函式產生。
_SIT_CATALOG = r"""# 測試型錄

## 情境決策表

| 列編號 | 情境 | 標準寫法 | 不適用時 | 觸發字 | 證據樣式 | 對應檢查 | 來源 |
|---|---|---|---|---|---|---|---|
| D-1 | 互不依賴的呼叫 | `coroutineScope { val a = async { api.a() }; Ui(a.await()) }` | (換列)第二支要用第一支的結果 → 見下一列 | coroutineScope | 主:`\basync\s*\{` `\bcoroutineScope\b` `\.await\(\)`;例外:(無) | API-1 | 測 |
| D-2 | 有依賴的串接 | 直接循序呼叫 | 串接裡有一段互不依賴 → 那一段改用上一列 | (無) | 主:(無);例外:(無) | API-1 | 測 |
| D-3 | 失敗各自承擔 | `supervisorScope { launch { } }` | 每個子協程要自己接 → `runCatching { }` 包起來 | supervisorScope | 主:(無);例外:`runCatching\|catch\s*\(` | API-1 | 測 |
| D-4 | (停用)舊列 | (停用) | (停用) | (無) | 主:(無);例外:(無) | API-1 | 測 |

## 待查證

"""


# 測試執行器預設用的型錄(_isolate_environment 設給整輪):觸發字是一個程式裡不會出現的字,情境題永遠不亮
_SIT_FROZEN_CATALOG = r"""# 測試型錄(既有測試用)

## 情境決策表

| 列編號 | 情境 | 標準寫法 | 不適用時 | 觸發字 | 證據樣式 | 對應檢查 | 來源 |
|---|---|---|---|---|---|---|---|
| D-1 | 不會出現的情境 | 無 | 無 | lumosFrozenNeverTriggers | 主:(無);例外:(無) | API-1 | 測 |

## 待查證

"""


def _sit_catalog(text=_SIT_CATALOG):
    p = Path(tempfile.mkdtemp(prefix="gctl-sitcat-")) / "checks-catalog.md"
    p.write_text(text, encoding="utf-8")
    return p


def _sit_run(args, cat, cwd=None):
    """跑 lumos,型錄指到 cat(LUMOS_KT_CATALOG)。"""
    env = dict(_os_mod.environ)
    env["LUMOS_KT_CATALOG"] = str(cat)
    return subprocess.run([sys.executable, GRAPHCTL, *args], capture_output=True, text=True, cwd=cwd, env=env)


def _sit_repo(base, change, extra=None, config=None):
    """臨時 repo:main 上提交 base({路徑: 內容}),feat/sit 分支寫 change 提交成 HEAD。內容是 bytes 就照位元組寫。"""
    import json as _j
    root = Path(tempfile.mkdtemp(prefix="gctl-sit-"))
    def g(*a):
        return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True)
    for args in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t.t"), ("config", "user.name", "t")):
        g(*args)
    (root / ".lumos").mkdir()
    (root / ".lumos" / "config.json").write_text(_j.dumps(config or {"test_profile": "python", "test": {"method_regex": "(?m)^def (test_[A-Za-z0-9_]+)\\s*\\(", "run_cmd": "true"}}), encoding="utf-8")
    (root / "docs").mkdir()
    (root / "README.md").write_text("x\n", encoding="utf-8")
    def put(files):
        for rel, txt in files.items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(txt if isinstance(txt, bytes) else txt.encode("utf-8"))
    put({**(extra or {}), **base})
    g("add", "-A")
    g("commit", "-qm", "init")
    g("checkout", "-q", "-b", "feat/sit")
    put(change)
    g("add", "-A")
    g("commit", "-qm", "change")
    return root


def _sit_pf(root, cat):
    import json as _j
    r = _sit_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--json", "--repo", str(root)], cat)
    lines = [ln for ln in r.stdout.splitlines() if ln.startswith("{")]
    return (_j.loads(lines[0]) if lines else {}), r


def _sit_app(data):
    """kt-situation 在不在適用題裡(meta 那一列 applicable)。"""
    return any(r["id"] == "kt-situation" and r["applicable"] for r in (data.get("stack_questions_meta") or {}).get("kt", []))


def _sit_segs(root, cat, base, change, **kw):
    data, r = _sit_pf(_sit_repo(base, change, **kw), cat)
    return data.get("situation_segments") or [], data, r


def _sit_segs_ip(cat, base, change):
    """同 _sit_segs,但在行程內直接叫切段函式(表從 cat 讀):切法的細項用這個,省掉每案一支子行程。"""
    m = _load_lumos_inproc()
    rows, err = m._kt_decision_table(cat)
    root = _sit_repo(base, change)
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
    return m._kt_sit_public(m._kt_situation_segments(root, "HEAD~1..HEAD", sha, table=rows)) if not err else None


_SIT_HEAD = "package app\n\nclass A {\n    suspend fun f() {\n"
_SIT_TAIL = "    }\n}\n"


def _sit_file(*body):
    """一支檔:第 1 到 4 行是檔頭與 fun f() {,body 從第 5 行起,後面接收尾兩行。"""
    return _SIT_HEAD + "".join(b + "\n" for b in body) + _SIT_TAIL


def _sit_s1_basic(cat):
    base = {"app/A.kt": _sit_file("        val x = 1")}
    segs, data, _r = _sit_segs(None, cat, base, {"app/A.kt": _sit_file("        val x = 1", "        coroutineScope { val a = async { api.a() } }")})
    check("S1 增行有 coroutineScope → 適用題含 kt-situation", _sit_app(data), str((data.get("stack_questions_meta") or {}).get("kt")))
    check("S1 印一個情境段(第 6 行,候選列 D-1,檔 app/A.kt)",
          len(segs) == 1 and segs[0]["file"] == "app/A.kt" and segs[0]["lines"] == [6] and segs[0]["rows"] == ["D-1"], str(segs))
    check("S1 段範圍=增行前後各 3 行(第 3 到 9 行,截在檔尾第 8 行)", segs and (segs[0]["start"], segs[0]["end"]) == (3, 8), str(segs))
    import re as _re
    check("S1 段身分是 16 碼十六進位", segs and _re.fullmatch(r"[0-9a-f]{16}", segs[0]["seg"]) is not None, str(segs))
    root = _sit_repo(base, {"app/A.kt": _sit_file("        val x = 1", "        coroutineScope { val a = async { api.a() } }")})
    h = _sit_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--repo", str(root)], cat)
    check("S1 人讀輸出印情境段(身分、檔:行範圍、候選列)", segs and segs[0]["seg"] in h.stdout and "app/A.kt:3-8" in h.stdout and "D-1" in h.stdout, h.stdout[-600:])


def _sit_s1_not_segments(cat):
    base = {"app/A.kt": _sit_file("        val x = 1")}
    cases = [
        ("只有註解裡出現", ["        // coroutineScope 之後再改", "        val y = 2 /* coroutineScope */"]),
        ("只有字串裡出現", ['        val s = "coroutineScope"', '        val t = """coroutineScope"""']),
        ("大小寫不同(CoroutineScope)", ["        val s = CoroutineScope(Dispatchers.Main)"]),
        ("import 行", ["        val y = 2"]),
        ("巢狀註解 /* /* x */ */ 裡", ["        val y = 1 /* /* coroutineScope */ coroutineScope */"]),
        ("字串樣板的字串部分裡", ['        val s = "${"coroutineScope"}"', '        val t = """${"coroutineScope"}"""']),
    ]
    for k, (label, body) in enumerate(cases):
        change = _sit_file("        val x = 1", *body)
        if label == "import 行":
            change = "package app\n\nimport kotlinx.coroutines.coroutineScope\n" + _sit_file("        val x = 1", *body)[len("package app\n\n"):]
        if k == 0:   # 第一案走完整的 pitfalls(觸發字中了但切不出段 → 這題不適用);其餘直接看切段結果
            segs, data, _r = _sit_segs(None, cat, base, {"app/A.kt": change})
            check(f"S1 {label} → 不出段、這題不適用", not segs and not _sit_app(data), str(segs))
        else:
            segs = _sit_segs_ip(cat, base, {"app/A.kt": change})
            check(f"S1 {label} → 不出段", segs == [], str(segs))
    # 對照:字串樣板的大括號裡是程式碼,觸發字在那裡要算(全部剝掉的實作會漏)
    segs, _d, _r = _sit_segs(None, cat, base, {"app/A.kt": _sit_file("        val x = 1", '        val s = "${coroutineScope { 1 }}"')})
    check("S1 ★對照★ 字串樣板 ${…} 裡的程式碼照算(pitfalls 也出這題)", len(segs) == 1 and segs[0]["lines"] == [6] and _sit_app(_d), str(segs))
    segs = _sit_segs_ip(cat, base, {"app/A.kt": _sit_file("        val x = 1", "        val y = 1 /* /* a */ */ ; coroutineScope { }")})
    check("S1 ★對照★ 巢狀註解收完之後的觸發字照算", segs is not None and len(segs) == 1, str(segs))


def _sit_s1_deleted_and_whitespace(cat):
    base = {"app/A.kt": _sit_file("        val x = 1", "        coroutineScope { val a = async { api.a() } }")}
    segs, data, _r = _sit_segs(None, cat, base, {"app/A.kt": _sit_file("        val x = 1")})
    check("S1 只有刪行命中 → 不出段", not segs and not _sit_app(data), str(segs))
    segs = _sit_segs_ip(cat, base, {"app/A.kt": _sit_file("        val x = 1", "            coroutineScope { val a = async { api.a() } }")})
    check("S1 只改縮排 → 不出段", segs == [], str(segs))
    segs = _sit_segs_ip(cat, base, {"app/A.kt": _sit_file("        val x = 1", "        coroutineScope { val a = async { api.b() } }")})
    check("S1 ★對照★ 同一行改了內容 → 出段", segs is not None and len(segs) == 1, str(segs))


def _sit_s1_split_rules(cat):
    filler = ["        val k%d = %d" % (i, i) for i in range(6)]
    hit = "        coroutineScope { }"
    # 跨 hunk:第 5 行與第 9 行命中(差 4),中間三行沒改 → 兩個 hunk → 兩段
    base = {"app/A.kt": _sit_file(*filler)}
    segs = _sit_segs_ip(cat, base, {"app/A.kt": _sit_file(hit, *filler[:3], hit, *filler[3:])})
    check("S1 跨 hunk 的兩處命中不併段", segs is not None and len(segs) == 2 and [s["lines"] for s in segs or []] == [[5], [9]], str([s.get("lines") for s in segs or []]))
    # 同一 hunk、行號差 4 → 一段;差 5 → 兩段
    base0 = {"app/A.kt": _sit_file()}
    segs = _sit_segs_ip(cat, base0, {"app/A.kt": _sit_file(hit, *filler[:3], hit)})
    check("S1 行號差 4 的兩處命中併成一段", segs is not None and len(segs) == 1 and segs[0]["lines"] == [5, 9], str([s.get("lines") for s in segs or []]))
    segs = _sit_segs_ip(cat, base0, {"app/A.kt": _sit_file(hit, *filler[:4], hit)})
    check("S1 行號差 5 分成兩段", segs is not None and len(segs) == 2 and [s["lines"] for s in segs or []] == [[5], [10]], str([s.get("lines") for s in segs or []]))
    # 跨函式:相鄰兩行分屬兩個函式 → 兩段
    two = "package app\n\nfun a() { coroutineScope { } }\nfun b() { coroutineScope { } }\n"
    segs = _sit_segs_ip(cat, {"app/A.kt": "package app\n"}, {"app/A.kt": two})
    check("S1 跨函式的兩處命中不併段", segs is not None and len(segs) == 2 and [s["lines"] for s in segs or []] == [[3], [4]], str([s.get("lines") for s in segs or []]))
    # 45 行連續命中 → 40 + 5
    segs = _sit_segs_ip(cat, base0, {"app/A.kt": _sit_file(*[hit] * 45)})
    check("S1 45 行連續命中切成兩段(40 行+5 行)", [len(s["lines"]) for s in segs or []] == [40, 5] and segs[1]["lines"][0] == 45, str([len(s.get("lines", [])) for s in segs or []]))


def _sit_s1_crlf(cat):
    body = _sit_file("        val x = 1", "        coroutineScope { val a = async { api.a() } }")
    lf = _sit_segs_ip(cat, {"app/A.kt": _sit_file("        val x = 1")}, {"app/A.kt": body})
    crlf = _sit_segs_ip(cat, {"app/A.kt": _sit_file("        val x = 1").replace("\n", "\r\n").encode()},
                         {"app/A.kt": body.replace("\n", "\r\n").encode()})
    check("S1 CRLF 與 LF 的同一份檔切出同樣身分的段", lf and [s["seg"] for s in lf] == [s["seg"] for s in crlf], f"{lf} / {crlf}")


def _sit_s1_scope_limits(cat):
    # 改動超過整組門檻但沒有觸發字:別題整組適用,這題不出
    many = ["        val y%d = %d" % (i, i) for i in range(6)]
    _s, data, _r = _sit_segs(None, cat, {"app/A.kt": _sit_file()}, {"app/A.kt": _sit_file(*many)},
                             config={"stack_questions": {"ask_all_over_lines": 3}})
    kt = {r["id"]: r["applicable"] for r in (data.get("stack_questions_meta") or {}).get("kt", [])}
    check("S1 超過行數門檻、沒有觸發字 → 不出這題(別題整組適用)", kt.get("kt-coroutines") is True and kt.get("kt-situation") is False, str(kt))
    # Spring 專案的 kt 檔:這題整列不出
    gradle = 'plugins {\n    id("org.springframework.boot") version "3.3.0"\n    kotlin("jvm")\n}\n'
    segs, data, _r = _sit_segs(None, cat, {"src/S.kt": _sit_file()}, {"src/S.kt": _sit_file("        coroutineScope { }")},
                               extra={"build.gradle.kts": gradle})
    ids = {r["id"] for r in (data.get("stack_questions_meta") or {}).get("kt", [])}
    check("S1 Spring 專案的 kt 檔不出這題", "kt-situation" not in ids and not segs and "kt-coroutines" in ids, str(ids))


def _sit_fill_others(tpl):
    """樣板裡 kt-situation 以外、要人答的題一律填 na(理由過門檻),讓核對只剩情境題。"""
    for qid, ent in tpl.items():
        if qid != "kt-situation" and not ent.get("auto"):
            tpl[qid] = {"status": "na", "question": ent["question"], "reason": "這次只是測試情境題的核對,這一題跟本案無關"}
    return tpl


def _sit_s1_catalog_missing(cat_unused):
    """型錄找不到(檔不在)= 環境不可用:照新增告警閘「工具沒裝」的先例,印提醒、記一筆 fail-open 帳、不擋;
    型錄找得到但讀表失敗(證據樣式編譯不過)= 無法驗證、擋下(代碼審 r1 D3,2026-11-06 編排者裁定)。"""
    import json as _j
    nowhere = Path(tempfile.mkdtemp(prefix="gctl-sitcat-")) / "missing.md"
    for label, cat in (("型錄找不到", nowhere), ("型錄格式壞(證據樣式編譯不過)", _sit_catalog(_SIT_CATALOG.replace(r"`\.await\(\)`", r"`\.await((`")))):
        root = _sit_repo({"app/A.kt": _sit_file()}, {"app/A.kt": _sit_file("        coroutineScope { val a = async { api.a() } }")})
        data, r = _sit_pf(root, cat)
        ids = {x["id"] for x in (data.get("stack_questions_meta") or {}).get("kt", [])}
        check(f"S1 {label} → 不出這題、rc 0", r.returncode == 0 and "kt-situation" not in ids and "kt-coroutines" in ids, str(ids) + r.stderr[-300:])
        check(f"S1 {label} → 印一行提醒", r.stderr.count("情境決策表") == 1, r.stderr[-400:])
        if cat is not nowhere:
            # 格式壞那案:推送前的判定在行程內直接核(省掉樣板、寫入、check 三支子行程,代碼審 r2 正確性 F3)
            m = _load_lumos_inproc()
            rows_, err_ = m._kt_decision_table(cat)
            orig = (m._KT_DT_ERR, m._KT_DT_MISSING, m._kt_catalog_path)
            m._KT_DT_ERR, m._KT_DT_MISSING = err_, m._kt_catalog_missing(cat)
            m._kt_catalog_path = lambda: (cat, None)
            try:
                kind, msg = m._kt_sit_catalog_problem({"kt": [{"id": "kt-compose"}]}) or (None, "")
            finally:
                m._KT_DT_ERR, m._KT_DT_MISSING, m._kt_catalog_path = orig
            check(f"S1 {label} → 型錄在但讀表失敗:推送前擋下(無法驗證),訊息印型錄路徑(r2 接手 F4)",
                  rows_ == [] and kind == "block" and "無法驗證" in msg and str(cat) in msg, f"{kind} {msg}")
            continue
        t = _sit_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--dispositions-template", "--repo", str(root)], cat)
        tpl = _sit_fill_others(_j.loads(t.stdout))
        check(f"S1 {label} → 樣板沒有這題、印提醒", "kt-situation" not in tpl and "情境決策表" in t.stderr, t.stderr[-300:])
        f = root / "disp.json"
        f.write_text(_j.dumps(tpl, ensure_ascii=False), encoding="utf-8")
        w = _sit_run(["code-loop", "dispositions", str(f), "--repo", str(root)], cat)
        sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
        c = _sit_run(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "feat/sit", "--repo", str(root)], cat)
        out = c.stdout + c.stderr
        check(f"S1 {label} → 環境不可用:不擋(其他題答完就放行)", w.returncode == 0 and c.returncode == 0 and "kt-situation 無法驗證" not in out,
              w.stderr[-300:] + out[-500:])
        check(f"S1 {label} → code-loop check 印一行環境不可用的提醒", "環境不可用" in out and "情境決策表" in out, out[-500:])
        evs = []
        for name in (".governance-log.jsonl", ".governance-local.jsonl"):
            lp = root / "docs" / name
            if lp.is_file():
                evs += [_j.loads(ln) for ln in lp.read_text(encoding="utf-8").splitlines() if ln.strip().startswith("{")]
        check(f"S1 {label} → 記一筆 fail-open 帳(閘 code-loop,原因講情境題型錄)",
              any(e.get("gate") == "code-loop" and e.get("kind") == "fail-open" and "情境" in _j.dumps(e, ensure_ascii=False) for e in evs), str(evs[-3:])[:500])


def t_kt_situation_segments():
    """[Android寫法語意情境表態與盲判 S1] 情境段怎麼切:型錄觸發字 coroutineScope(分大小寫、整字),只看增行、剝掉整支檔的註解與字串
    (巢狀註解、字串樣板的字串部分);刪行、只改縮排、import 不出段;同一 hunk 且同一函式、行號差 ≤4 才併;一段最多 40 行;
    CRLF 與 LF 同身分;行數門檻不讓這題整組亮;Spring 專案不出;型錄讀不到或格式壞不出題、印一行提醒;找不到型錄判環境不可用、記帳不擋,
    型錄在但讀表失敗判無法驗證擋下(代碼審 r1 D3)。
    判準來源:計劃〈用詞〉情境段/段材料/段身分/候選列與 S1 條款字面;預期的行號與段數都按條款手算。"""
    cat = _sit_catalog()
    _sit_s1_basic(cat)
    _sit_s1_not_segments(cat)
    _sit_s1_deleted_and_whitespace(cat)
    _sit_s1_split_rules(cat)
    _sit_s1_crlf(cat)
    _sit_s1_scope_limits(cat)
    _sit_s1_catalog_missing(cat)
    _sit_path_ok_shared()


def _sit_path_ok_shared():
    """[情境決策點窮舉與壞寫法要叫得出 S6] 推送端判「這支檔能不能出情境段」的路徑條件抽成 _kt_sit_path_ok(rel, skip),
    行為跟抽出前一樣:測試檔不過、正式碼過、skip 命中的不過;推送端兩處與型錄反查都呼叫同一支(不另組條件)。
    判準來源:計劃預期值表 S6 列(三個輸入對三個預期)。"""
    m = _load_lumos_inproc()
    f = getattr(m, "_kt_sit_path_ok", None)
    check("S6 有共用的 _kt_sit_path_ok", callable(f))
    if not callable(f):
        return
    main = "app/src/main/java/x/X.kt"
    check("S6 測試檔(app/src/test)不出情境段", f("app/src/test/java/x/XTest.kt") is False)
    check("S6 正式碼(app/src/main)可出情境段", f(main) is True)
    check("S6 skip 命中的檔不出情境段", f(main, skip=frozenset({main})) is False)
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    check("S6 「測試檔樣式 + _stack_changed_ok」那串條件只在 _kt_sit_path_ok 本體出現一次,推送端不再內聯",
          src.count("not _scan_test_path(rel, srcset_decl) and _stack_changed_ok(rel, skip)") == 1
          and "_PITFALL_DIFF_TEST_PAT.search(cur) or not _stack_changed_ok(cur, vend)" not in src
          and src.count("_kt_sit_path_ok(") >= 3)
    ck = (Path(GRAPHCTL).resolve().parents[1] / "configs/ast-grep/kotlin-android/check.py").read_text(encoding="utf-8")
    check("S6 型錄反查呼叫同一支 _kt_sit_path_ok", "_kt_sit_path_ok(" in ck)


# S2 用的檔:第 11 行 coroutineScope(D-1)、第 18 行 supervisorScope(D-3);段一的範圍 8 到 14、段材料 fun load 第 4 到 16 行。
_SIT_S2_KT = ("package app\n"                                   # 1
              "\n"                                              # 2
              "class Repo(private val api: Api) {\n"            # 3
              "    suspend fun load(): Ui {\n"                  # 4
              "        val first = 1\n"                         # 5
              "        val second = 2\n"                        # 6
              "        val third = 3\n"                         # 7
              "        val fourth = 4\n"                        # 8
              "        val fifth = 5\n"                         # 9
              "        val sixth = 6\n"                         # 10
              "        return coroutineScope {\n"               # 11
              "            val a = async { api.a() }\n"         # 12
              "            val b = async { api.b() }\n"         # 13
              "            Ui(a.await(), b.await())\n"          # 14
              "        }\n"                                     # 15
              "    }\n"                                         # 16
              "\n"                                              # 17
              "    suspend fun both() = supervisorScope {\n"    # 18
              "        launch { api.c() }\n"                    # 19
              "    }\n"                                         # 20
              "}\n")                                            # 21


def _sit_s2_setup(cat, kt=_SIT_S2_KT):
    import json as _j
    root = _sit_repo({"README2.md": "x\n"}, {"app/Screen.kt": kt})
    t = _sit_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--dispositions-template", "--repo", str(root)], cat)
    tpl = _j.loads(t.stdout) if t.stdout.strip().startswith("{") else {}
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
    return root, _sit_fill_others(tpl), sha


def _sit_s2_put(root, cat, tpl, sit, bj=True):
    """只寫表態(kt-situation 換成 sit)與跟作者同票的第一盲判,不跑 check;回寫表態那次的結果。"""
    import json as _j
    doc = dict(tpl)
    doc["kt-situation"] = sit
    f = root / "disp.json"
    f.write_text(_j.dumps(doc, ensure_ascii=False), encoding="utf-8")
    w = _sit_run(["code-loop", "dispositions", str(f), "--repo", str(root)], cat)
    if bj and w.returncode == 0:
        _sit_bj_agree(root, cat, sit)
    return w


def _sit_s2_try(root, cat, sha, tpl, sit, bj=True):
    """寫一份表態(kt-situation 換成 sit)再跑 code-loop check;回 (寫入結果, check rc, check 輸出)。
    bj=True 時順手寫一份跟作者同票的第一盲判(盲判上線後缺盲判會擋;這幾支測的是表態對程式,不是盲判)。"""
    w = _sit_s2_put(root, cat, tpl, sit, bj)
    c = _sit_run(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "feat/sit", "--json", "--repo", str(root)], cat)
    return w, c.returncode, c.stdout + c.stderr


def _sit_bj_agree(root, cat, sit):
    """照作者表態寫一份同票的第一盲判(適用就判照做);已有的格工具不覆蓋。"""
    import json as _j
    segs = [{"seg": a["seg"], "rows": {rid: ({"applies": True, "followed": True, "reason": "同作者"} if isinstance(v, dict) and v.get("applies")
                                              else {"applies": False, "reason": "同作者"}) for rid, v in a["rows"].items()}}
            for a in (sit.get("segments") or []) if isinstance(a, dict) and isinstance(a.get("rows"), dict) and a["rows"]]
    if not segs:
        return None
    f = root / "bj-agree.json"
    f.write_text(_j.dumps({"segments": segs}, ensure_ascii=False), encoding="utf-8")
    return _sit_run(["code-loop", "blind-judge", str(f), "--diff", "HEAD~1..HEAD", "--branch", "feat/sit", "--repo", str(root)], cat)


def _sit_ans(segs, d1=None, d3=None):
    """依樣板的段清單填答案:第一段答 D-1、第二段答 D-3。"""
    out = []
    for s in segs:
        rows = {}
        for rid in s["rows"]:
            rows[rid] = (d1 if rid == "D-1" else d3) or {"applies": False}
        out.append({"seg": s["seg"], "rows": rows})
    return {"status": "satisfied", "question": "x", "segments": out}


def _sit_s2_ip(cat, kt, sit, rem=None):
    """行程內直接核對(表態對程式那一步):在 kt 這份檔的提交上重算段,拿 sit 的 segments 去比 → 問題句清單。
    段身分從切段結果拿(同樣板),答案照 sit 的「第一段 / 第二段」順序對上。"""
    m = _load_lumos_inproc()
    rows, _e = m._kt_decision_table(cat)
    root = _sit_repo({"README2.md": "x\n"}, {"app/Screen.kt": kt})
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
    segs = m._kt_situation_segments(root, "HEAD~1..HEAD", sha, table=rows)
    ent = sit(segs) if callable(sit) else sit
    return m._kt_sit_check(ent, segs, table=rows, reminders=rem), segs


def t_dispositions_situation_evidence_pattern():
    """[Android寫法語意情境表態與盲判 S2] 表態對程式:D-1 主證據樣式第一條要在 evidence 那一行、其餘在段材料;
    evidence 要在段範圍內;缺段缺列擋;(無) 不比樣式;kt-situation 填 na 擋;只填 segments 沒有頂層 evidence 照樣過表態驗證。
    判準來源:計劃 S2 與〈用詞〉證據樣式、情境表態;第 12 行有 async {、段材料有 coroutineScope 與 .await() 是照上面檔案手數的。
    整條路(樣板 → 寫入 → code-loop check)跑放行、擋下、na 三案;其餘擋下的細項在行程內直接核對同一支函式。"""
    cat = _sit_catalog()
    root, tpl, sha = _sit_s2_setup(cat)
    sit = tpl.get("kt-situation") or {}
    segs = sit.get("segments") or []
    check("S2 樣板對 kt-situation 印每段的身分、檔:行範圍與候選列",
          [(s.get("where"), sorted(s.get("rows", {}))) for s in segs] == [("app/Screen.kt:8-14", ["D-1"]), ("app/Screen.kt:15-21", ["D-3"])]
          and all(len(s.get("seg", "")) == 16 for s in segs), str(segs))
    segs = [{"seg": s["seg"], "rows": list(s["rows"])} for s in segs]
    main12 = {"applies": True, "variant": "main", "evidence": "app/Screen.kt:12"}
    main19 = {"applies": True, "variant": "main", "evidence": "app/Screen.kt:19"}
    w, rc, out = _sit_s2_try(root, cat, sha, tpl, _sit_ans(segs, main12, main19))
    check("S2 只填 segments、沒有頂層 evidence → 通過表態驗證(寫入 rc0)", w.returncode == 0, w.stderr[-400:])
    check("S2 第 12 行有第一條、段材料有其餘每一條 → 放行;(無) 的列不比樣式", rc == 0, out[-800:])
    _w, rc, out = _sit_s2_try(root, cat, sha, tpl, _sit_ans(segs, {**main12, "evidence": "app/Screen.kt:11"}, main19))
    # 代碼審 r2 換形狀:證據樣式對不上不擋,印提醒(哪一段、哪一列、哪條樣式)並記帳
    check("S2 第一條不在 evidence 那一行 → 不擋、印證據樣式提醒(code-loop check)",
          rc == 0 and "證據樣式提醒" in out and "D-1" in out and "不在 evidence 那一行" in out, out[-600:])
    na = {**_sit_ans(segs, main12, main19), "status": "na", "reason": "這一題我覺得不適用所以先不答好了喔"}   # segments 形狀是對的,只有 status 錯
    w, _rc, _out = _sit_s2_try(root, cat, sha, tpl, na)
    check("S2 kt-situation 填 na → 擋(寫入 rc2 並講只收 satisfied)", w.returncode == 2 and "kt-situation:這一題只收 satisfied" in w.stderr, w.stderr[-400:])
    _sit_s2_inproc(cat, main12, main19)


def _sit_s2_inproc(cat, main12, main19):
    ok, _s = _sit_s2_ip(cat, _SIT_S2_KT, lambda sg: _sit_ans(sg, main12, main19))
    check("S2 ★對照★ 行程內同一份答案 → 沒有問題", ok == [], str(ok))
    for ev, label in (("app/Screen.kt:2", "落在段材料外"), ("app/Screen.kt:16", "在段材料裡但不在段範圍內"), ("app/Other.kt:12", "別的檔")):
        pr, _s = _sit_s2_ip(cat, _SIT_S2_KT, lambda sg, ev=ev: _sit_ans(sg, {**main12, "evidence": ev}, main19))
        check(f"S2 evidence {label} → 擋", len(pr) == 1 and "D-1" in pr[0] and "段範圍" in pr[0], str(pr))
    pr, sg = _sit_s2_ip(cat, _SIT_S2_KT, lambda sg: {"status": "satisfied", "question": "x", "segments": [_sit_ans(sg, main12, main19)["segments"][1]]})
    check("S2 缺段 → 擋", len(pr) == 1 and "缺段" in pr[0] and sg[0]["seg"] in pr[0], str(pr))
    def _drop_row(sg):
        a = _sit_ans(sg, main12, main19)
        a["segments"][0]["rows"] = {}
        return a
    pr, _s = _sit_s2_ip(cat, _SIT_S2_KT, _drop_row)
    check("S2 缺一個候選列 → 擋", len(pr) == 1 and "缺列 D-1" in pr[0], str(pr))
    rem = []
    pr, _s = _sit_s2_ip(cat, _SIT_S2_KT, lambda sg: _sit_ans(sg, main12, {**main19, "variant": "alt"}), rem)
    check("S2 ★對照★ 有樣式的那個 variant(D-3 例外)照比 → 第 19 行沒有 runCatching 就提醒(不擋)",
          pr == [] and len(rem) == 1 and rem[0]["row"] == "D-3" and "runCatching" in rem[0]["text"], str(pr) + str(rem))
    pr, _s = _sit_s2_ip(cat, _SIT_S2_KT, lambda sg: _sit_ans(sg, {**main12, "variant": "alt"}, main19))
    check("S2 換列的列(D-1 不適用時標了(換列))不准選 alt → 擋", len(pr) == 1 and "D-1" in pr[0] and "alt" in pr[0], str(pr))
    kt2 = _SIT_S2_KT.replace("Ui(a.await(), b.await())", "Ui(a.getCompleted(), b.getCompleted())")
    rem = []
    pr, _s = _sit_s2_ip(cat, kt2, lambda sg: _sit_ans(sg, main12, main19), rem)
    check("S2 段材料少一條 → 不擋、提醒裡印 D-1 的標準寫法與證據樣式",
          pr == [] and len(rem) == 1 and "coroutineScope { val a = async { api.a() }; Ui(a.await()) }" in rem[0]["text"]
          and "`\\.await\\(\\)` 不在段材料" in rem[0]["text"], str(pr) + str(rem))
    pr, _s = _sit_s2_ip(cat, _SIT_S2_KT, lambda sg: _sit_ans(sg, {"applies": False}, {"applies": False}))
    check("S2 兩列都答不適用 → 不比證據(這一步只核表態形狀與段範圍)", pr == [], str(pr))


def t_kt_catalog_evidence_patterns():
    """[Android寫法語意情境表態與盲判 範圍 1] 型錄〈情境決策表〉有「證據樣式」欄,每列都填;lumos 依表頭名稱讀得出每一列(列數照型錄實數,不寫死);
    格式檢查抓得到:正規式編譯不過、段數或條數不對、停用列還有觸發字、表頭少了證據樣式欄。改壞的是複本,不碰真檔。"""
    m = _load_lumos_inproc()
    _real = Path(GRAPHCTL).resolve().parents[1] / _KTCAT_REL
    rows, err = m._kt_decision_table(_real)
    import re as _re
    kp = _ktpack()
    # 型錄裡決策表列的實數(代碼審 r1 正確性 F5:不寫死);只數〈情境決策表〉那一節——別節的表也有 | D-n | 開頭的列,
    # 切節用 check.py 的 _section(代碼審 code-情境決策點窮舉 r2、r3)
    _n = len(_re.findall(r"(?m)^\|\s*D-\d+\s*\|", kp._section(_real.read_text(encoding="utf-8"), "情境決策表") or ""))
    check("真型錄讀得出每一列、從 D-1 連號、沒有問題", err is None and _n > 0 and [r["id"] for r in rows] == [f"D-{k}" for k in range(1, _n + 1)], str(err))
    d1 = rows[0] if rows else {}
    check("D-1 依表頭取欄:觸發字 coroutineScope、主證據樣式三條、例外(無)、是換列的列",
          d1.get("triggers") == ["coroutineScope"] and len((d1.get("evidence") or {}).get("main") or []) == 3
          and (d1.get("evidence") or {}).get("alt") is None and d1.get("switch") is True, str(d1)[:300])
    _d4 = (rows[3]["evidence"]["main"] if rows else None) or []
    check("表格裡跳脫過的直線還原成 | 再編(D-4 主證據樣式是幾種寫法的或,flatMapLatest 與 ?.cancel() 都比得到)",
          len(_d4) == 1 and "\\|" not in _d4[0] and _re.search(_d4[0], "q.flatMapLatest { s(it) }") is not None
          and _re.search(_d4[0], "job?.cancel()") is not None, str(rows[3]["evidence"] if rows else None))
    check("型錄格式檢查全過", not kp.catalog_problems(), str(kp.catalog_problems()[:3]))
    mc = _ktpack(copy=True)
    _full = mc.CATALOG.read_text(encoding="utf-8")
    lines = _full.split("\n")
    hdr_i = next(i for i, ln in enumerate(lines) if ln.startswith("| 列編號 |"))
    hdr = {n: k for k, n in enumerate(mc._cells(lines[hdr_i]))}
    _sec = mc._section(_full, "情境決策表")      # 從 "\n## 情境決策表" 起;第一個換行之後就是標題那一行
    _i_dt = _full[:_full.find(_sec)].count("\n") + 1
    dts = [_i_dt + k for k, ln in enumerate(_sec.split("\n")[1:]) if ln.startswith("| D-")]
    def setcell(i, name, val):
        c = mc._cells(lines[i])
        c[hdr[name]] = val
        lines[i] = "| " + " | ".join(c) + " |"
        return c[0]
    bad_re = setcell(dts[0], "證據樣式", "主:`async(`;例外:(無)")
    no_alt = setcell(dts[2], "證據樣式", "主:`awaitAll`")
    four = setcell(dts[3], "證據樣式", "主:`a` `b` `c` `d`;例外:(無)")
    retired = setcell(dts[4], "情境", "(停用)舊列")
    mc.CATALOG.write_text("\n".join(lines), encoding="utf-8")
    got = mc.catalog_problems()
    txt = "\n".join(f"{a}: {b}" for a, b in got)
    check("★改壞★ 證據樣式編譯不過要抓到", f"{bad_re}: 證據樣式的主 `async(` 編譯不過" in txt, txt[:500])
    check("★改壞★ 證據樣式少了例外段要抓到", f"{no_alt}: 證據樣式要寫成" in txt, txt[:500])
    check("★改壞★ 證據樣式超過三條要抓到", f"{four}: 證據樣式的主:要寫" in txt, txt[:500])
    check("★改壞★ 停用列還有觸發字要抓到", f"{retired}: 停用列的觸發字要寫(無)" in txt, txt[:500])
    rows2, err2 = m._kt_decision_table(mc.CATALOG)
    check("★改壞★ lumos 讀到編譯不過的證據樣式 → 整張表不用(不出情境題)", rows2 == [] and err2 and "編譯不過" in err2, str(err2))
    lines[hdr_i] = lines[hdr_i].replace("| 證據樣式 |", "| 證據 |")
    mc.CATALOG.write_text("\n".join(lines), encoding="utf-8")
    check("★改壞★ 表頭少了證據樣式欄要抓到", any("決策表表頭缺欄:證據樣式" in b for _a, b in mc.catalog_problems()), str(mc.catalog_problems()[:3]))
    _r3, err3 = m._kt_decision_table(mc.CATALOG)
    check("★改壞★ lumos 讀到少欄的表頭 → 不出情境題並講缺哪欄", err3 and "證據樣式" in err3, str(err3))


def t_strip_c_comments_kotlin():
    """[Android寫法語意情境表態與盲判〈用詞〉_kotlin_strip] _strip_c_comments(kotlin=True):區塊註解可巢狀、字串樣板 ${…} 裡是程式碼
    (裡面的字串照剝)、三引號字串沒有跳脫且尾端多的引號算內容、字元常值、不認三個單引號與 @ 開頭字串;keep_length 長度與換行不變;
    巢狀很深或很長的輸入不爆、線性。預期輸出是照 Kotlin 語法手寫的;kotlin=False 的舊行為不變。"""
    m = _load_lumos_inproc()
    def f(t):
        return m._strip_c_comments(t, blank_strings=True, keep_length=True, kotlin=True)
    q3 = "'" * 3
    cases = [
        ("巢狀區塊註解整段剝掉", "a /* x /* y */ z */ b", "a " + " " * 17 + " b"),
        ("字串樣板裡的字串剝掉、樣板的大括號留著", 'v = "${"k"}" + 1', 'v = "${" "}" + 1'),
        ("字串樣板裡的程式碼留著(含它自己的大括號)", 'v = "${f { 1 }}x"', 'v = "${f { 1 }} "'),
        ("三引號字串沒有跳脫、尾端多的引號算內容", 'r = """a\\"""" ; q', 'r = """   """ ; q'),
        ("三引號字串跨行,換行照留", 'r = """a\nb""" + c', 'r = """ \n """ + c'),
        ("字元常值裡的雙引號不開字串", "c = '\"' + k // n", "c = ' ' + k     "),
        ("一般字串的跳脫引號", 'v = "a\\"b" + k', 'v = "    " + k'),
        ("沒收尾的字串收在行尾,下一行照算", 'v = "abc\nk', 'v = "   \nk'),
        ("不認三個單引號(Kotlin 沒有):當成字元常值", "a " + q3 + "x" + q3 + " b", "a " + q3 + " " + q3 + " b"),
        ("不認 @ 開頭字串(Kotlin 沒有):照一般字串", 'a @"x\\"y" b', 'a @"    " b'),
        ("反引號識別字照留", "fun `a // b`() = 1", "fun `a // b`() = 1"),
    ]
    for label, src, want in cases:
        got = f(src)
        check(f"Kotlin 剝法:{label}", got == want and len(got) == len(src), f"{got!r} 應為 {want!r}")
    keep = m._strip_c_comments('v = "${"k"}" /* c */', kotlin=True)
    check("blank_strings=False 只剝註解、字串照留", keep == 'v = "${"k"}" ', repr(keep))
    old = m._strip_c_comments("a /* x /* y */ z */ b")
    check("★對照★ kotlin=False 的舊行為不變(巢狀註解收在第一個 */)", old == "a  z */ b", repr(old))
    for name, txt in (("字串樣板巢狀 10 萬層", '"${' * 100000), ("區塊註解巢狀 10 萬層", "/*" * 100000),
                      ("跳脫引號重複", '"\\' * 262144), ("未閉合三引號長行", '"""' + "x" * 524288)):
        t0 = _cpu_now()
        out = f(txt)
        dt = _cpu_now() - t0
        check(f"Kotlin 剝法:{name} 不爆、3 秒內、長度不變", dt < 3.0 and len(out) == len(txt), f"{dt:.2f}s")
