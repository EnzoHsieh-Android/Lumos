# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_104_spec_gate:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 改動選擇點第三段:推送前那一道、gov --stats(Projects/改動選擇點都要有需求守住_計劃 範圍 4、5;論文 https://arxiv.org/pdf/2102.11378 2.3)──
# 判準來源:計劃〈預期值表〉S15 到 S22、S24 各列(輸入照抄、預期照抄;假 ast-grep 吐固定命中,真殺傷力不跑——推送前只讀帳)。
_CKP_KT = "kotlin-junit"


def _ckp_ev(fp, verdict, kt="", rel=_CHOICE_MAIN, via="run", tests_sha="t" * 16, attempt=1, reason="", new_sha="a" * 16):
    """一筆 choice-kill 事件(形狀同 _choice_event_extra 寫的那筆)。存活要沿用時 new_sha 要給那一行真的挑到的壞法
    (Projects/選擇點挑法易混淆寫法優先_計劃:帳上壞法跟這次挑到的不同就當沒紀錄)。"""
    return {"ts": "2026-11-14T10:00:00+08:00", "commit": "", "gate": "choice-kill", "kind": "choice-kill", "hard": False, "nodes": [],
            "note": f"選擇點 {rel} C-7 {verdict}", "file": rel, "fp": fp, "row": "C-7", "new_sha": new_sha, "verdict": verdict,
            "killing_test": kt, "clauses": ["Projects/選擇_計劃#S1"] if kt else [], "plans": ["Projects/選擇_計劃"], "tests_sha": tests_sha,
            "reason": reason, "via": via, "attempt": attempt, "run_id": "r1", "catalog": "", "token": _os_mod.urandom(8).hex()}


def _ckp_commit(root, evs=None, waivers=None, msg="帳"):
    """把事件追加進版控治理帳、放行寫進放行檔(都給了才寫),提交成新的 HEAD。"""
    import json as _j
    if evs is not None:
        p = Path(root) / "docs" / ".governance-log.jsonl"
        with open(p, "a", encoding="utf-8") as fh:
            for e in evs:
                fh.write(_j.dumps(e, ensure_ascii=False) + "\n")
    if waivers is not None:
        p = Path(root) / ".lumos" / "lint-waivers.json"
        p.write_text(_j.dumps({"waivers": [{"key": k, "rule": "choice-kill", "file": "", "reason": "不適用:型別不合換了編不過不是需求",
                                            "by": "t", "ts": "", "origin": "human", "acked": True} for k in waivers]}), encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=root, capture_output=True)
    subprocess.run(["git", "commit", "-qm", msg, "--allow-empty"], cwd=root, capture_output=True)


def _ckp_push(root, fake, rng="main..HEAD", push=None, since="2000-01-01", path=None, **kw):
    """lumos spec-gate --push-check(子行程);生效日預設 2000-01-01(打開這一道),PATH 前面接假 ast-grep。"""
    a = ["--push-remote", push[0], "--pushed-ref", push[1]] if push else []
    e = _ck_env(fake, LUMOS_CHOICE_SINCE=since, **kw)
    if path is not None:
        e["PATH"] = str(path)
    return subprocess.run([sys.executable, GRAPHCTL, "--vault", str(Path(root) / _KSP_V), "spec-gate", "--push-check", rng, "--repo", str(root), *a],
                          cwd=root, capture_output=True, text=True, env=e, stdin=subprocess.DEVNULL, timeout=300)


def _ckp_inproc(root, fake, fn, since="2000-01-01", **patch):
    """行程內跑 fn(m)(推送前那一道的單元情境:換掉某一支函式或常數);環境與 cwd 收尾還原。→ (fn 的回傳, stdout)。"""
    import contextlib
    import io
    m = _load_lumos_inproc()
    saved = {k: getattr(m, k) for k in patch}
    o_env, o_cwd = dict(_os_mod.environ), _os_mod.getcwd()
    _os_mod.environ.update(_ck_env(fake, LUMOS_CHOICE_SINCE=since))
    _os_mod.chdir(root)
    out = io.StringIO()
    try:
        for k, v in patch.items():
            setattr(m, k, v)
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            got = fn(m)
    finally:
        for k, v in saved.items():
            setattr(m, k, v)
        _os_mod.chdir(o_cwd)
        _os_mod.environ.clear()
        _os_mod.environ.update(o_env)
    return got, out.getvalue()


def _ckp_judge(m, rr, rng):
    """推送前那一道跑到判完為止(不收尾、不記帳)→ 那次判定的物件:box["lines"] 是掃到的行、file_bad 是查不了的檔、probs 是沒查成的事。"""
    run = m._ChoicePushRun(rr, rng)
    run.judge()
    return run


def _ckp_repo_src(src, hits, n_extra_files=None, **kw):
    """同 _ck_repo,但 Vm.kt 的改動內容與假命中自己給(另可多帶別支改動檔 {路徑: (內容, 命中)})。→ (root, 假 ast-grep 目錄)。"""
    import json as _j
    v = _KSP_V
    base = {f"{v}/Projects/選擇_計劃.md": _CK_PLAN.format(status=kw.get("status", "doing"), clauses=kw.get("clauses", _CK_CLAUSES)),
            f"{v}/Systems/選擇.md": _KSP_HOME.format(code=_CHOICE_MAIN), "tests/run.py": _CK_RUNNER, "tests/beh.json": _j.dumps({}),
            "app/src/test/java/x/VmTest.kt": _CK_KT_TEST.replace("@@EXTRA@@", ""), _CHOICE_MAIN: _choice_wrap("        go()\n"),
            "docs/.governance-log.jsonl": ""}
    change = {_CHOICE_MAIN: src, **{p: c for p, (c, _h) in (n_extra_files or {}).items()}}
    root = _sit_repo(base, change, config=kw.get("config") or _CK_CFG)
    return root, _choice_fake_sg({src: hits, **{c: h for _p, (c, h) in (n_extra_files or {}).items()}})


def _ckp_block_lines(out, reason):
    """推送輸出裡某種原因那一條的「N 行」數(沒有那條回 0)。"""
    import re as _re
    if reason == "存活":   # 第三段起「存活」拆成子原因(存活·第N層、存活·未判讀),行數加總等於原本的存活行數
        return sum(int(x) for x in _re.findall(r"\[選擇點\] 存活·\S+ (\d+) 行", out))
    m = _re.search(r"\[選擇點\] " + reason + r" (\d+) 行", out)
    return int(m.group(1)) if m else 0


def t_spec_gate_push_choice():
    """[改動選擇點 S15] 推送範圍有行沒有有效處置(缺紀錄、過期、不唯一、跑不出結果、抽中的存活)→ 推送前那一道擋下、列出那一行與 lumos choice-kill、
    記 blocked(同一個 B 同一組原因不重記);同一檔內容相同但上下文不同的兩行各自要處置;300 行缺紀錄只列 20 行示例與總數;同時有別的原因時兩個
    標題分開、不印 light 分級、只因選擇點被擋時不印「規格閘要紅」那段。判準來源:計劃預期值表 S15 五列。
    翻紅釘:有效處置不看 killing_test 綁定 → 過期那條紅;鍵不含上下文 → 第二行那條紅;不列示例上限 → 300 行那條紅。"""
    roots = []
    try:
        root, fake = _ck_repo(3, {})
        roots += [root, fake]
        _ckp_commit(root, [_ckp_ev(_ck_fp(1, 3), "killed", f"{_CKP_KT}:alphaCase"), _ckp_ev(_ck_fp(3, 3), "killed", f"{_CKP_KT}:t_strong")])
        r = _ckp_push(root, fake)
        out = r.stdout
        check("S15 一行沒紀錄 → 擋、列出那一行與 lumos choice-kill", r.returncode == 1 and _ckp_block_lines(out, "缺紀錄") == 1
              and f"{_ck_loc(2)}" in out and "lumos choice-kill" in out, f"rc={r.returncode}\n{out[-1500:]}\n{r.stderr[-500:]}")
        check("S15 一行 killed by t_strong、t_strong 已沒有條款綁 → 擋、reason 過期", _ckp_block_lines(out, "過期") == 1 and _ck_loc(3) in out, out[-1200:])
        check("S15 killed by 仍被條款綁的 alphaCase 那一行不擋(有效處置)", f"{_ck_loc(1)} " not in out, out[-1200:])
        check("S15 只因選擇點被擋:標題講選擇點行數、不印「規格閘要紅、推送閘要綠」", "選擇點 2 行沒有有效處置" in out and "規格閘要紅" not in out, out[-1500:])
        bl = _ck_gov(root, kind="blocked")
        check("S15 記一筆 blocked(reasons 帶行數、hard、token)", len(bl) == 1 and bl[0].get("hard") is True
              and sorted((x["reason"], x["lines"]) for x in bl[0]["reasons"]) == [("缺紀錄", 1), ("過期", 1)] and bl[0].get("token"), str(bl)[:500])
        cp = subprocess.run([sys.executable, GRAPHCTL, "choice-points", "--diff", "main..HEAD", "--repo", str(root)], cwd=root, capture_output=True,
                            text=True, env=_ck_env(fake), stdin=subprocess.DEVNULL)
        st = {ln.split()[0]: ln for ln in cp.stdout.splitlines() if ln.startswith("  " + _CHOICE_MAIN)}
        check("S15 choice-points 印帳上狀態:殺掉 by 平台:測試(條款)、沒跑、過期", "殺掉 by kotlin-junit:alphaCase(Projects/選擇_計劃#S1)" in st.get(_ck_loc(1), "")
              and st.get(_ck_loc(2), "").endswith("沒跑") and "過期" in st.get(_ck_loc(3), ""), cp.stdout[-800:] + cp.stderr[-300:])
        _ckp_push(root, fake)
        check("S15 同一個 B 同一組原因再推一次 → 不重記 blocked", len(_ck_gov(root, kind="blocked")) == 1, str(_ck_gov(root, kind="blocked"))[:300])
        # 同檔兩行都是 `if (state.isLoading) return`、上下文不同,第一行 killed → 第二行仍要處置(行指紋含上下文)
        body = ("        val a = 1\n        if (state.isLoading) return\n        go(a)\n        val b = 2\n        val c = 3\n"
                "        if (state.isLoading) return\n        stop(c)\n")
        src = _choice_wrap(body)
        hits = [_choice_hit(src, "C-17", "state.isLoading", occ=k, mv={"X": "state.isLoading"}) for k in (0, 1)]
        r2, f2 = _ckp_repo_src(src, hits)
        roots += [r2, f2]
        m = _load_lumos_inproc()
        lines = src.split("\n")
        fp6, fp10 = m._choice_fp(_CHOICE_MAIN, lines, 6), m._choice_fp(_CHOICE_MAIN, lines, 10)
        _ckp_commit(r2, [_ckp_ev(fp6, "killed", f"{_CKP_KT}:alphaCase")])
        r = _ckp_push(r2, f2)
        check("S15 同檔兩行內容相同、上下文不同:第一行 killed、第二行仍要處置", fp6 != fp10 and r.returncode == 1
              and _ckp_block_lines(r.stdout, "缺紀錄") == 1 and f"{_CHOICE_MAIN}:10" in r.stdout and f"{_CHOICE_MAIN}:6 " not in r.stdout,
              f"rc={r.returncode}\n{r.stdout[-1200:]}")
        # 300 行缺紀錄 → 列 20 行示例與總數
        src, hits = _ck_hits(300)
        r3, f3 = _ckp_repo_src(src, hits)
        roots += [r3, f3]
        r = _ckp_push(r3, f3)
        shown = [ln for ln in r.stdout.splitlines() if ln.startswith("        " + _CHOICE_MAIN + ":")]
        check("S15 300 行缺紀錄 → 列 20 行示例與總數、指 lumos choice-points", r.returncode == 1 and _ckp_block_lines(r.stdout, "缺紀錄") == 300
              and len(shown) == 20 and "另有 280 行" in r.stdout and "lumos choice-points" in r.stdout, f"{len(shown)}\n{r.stdout[-800:]}")
        # 同時有別的原因(預期值表那種)→ 同一次輸出、兩個標題分開;bad 在 light 之前併入
        m = _load_lumos_inproc()
        other = m._EXPECTED_PUSH_TAG + "Projects/X_計劃.md:預期值表還沒簽"
        ch = m._choice_bad("缺紀錄 3 行:", 3)
        head = m._spec_gate_push_bad_head([other, ch])
        check("S15 同時預期值表缺簽:標題兩段分開(計劃那段在前、另有選擇點 3 行)", head.startswith("1 份計劃沒過") and "另有選擇點 3 行" in head, head)
        check("S15 ★對照★ 只有預期值表時標題照舊", m._spec_gate_push_bad_head([other]) == "1 份計劃沒過(風險低計劃的留痕與測試、風險高計劃的預期值表簽核):",
              m._spec_gate_push_bad_head([other]))
        import inspect
        src_fn = inspect.getsource(m._spec_gate_push_check)
        check("S15 選擇點的原因在印 light 分級之前併入 bad(不然掛鉤會誤降測試範圍)",
              src_fn.index("_choice_push_round(") < src_fn.index("改動風險分級:light"), "")
    finally:
        _ck_cleanup(*roots)


def _cpc_pass(root, fake, since="2000-01-01", path=None, runlog=None):
    """code-loop pass(子行程);生效日預設 2000-01-01(打開選擇點),PATH 前面接假 ast-grep;runlog 記假 runner 有沒有被叫到。"""
    e = _ck_env(fake, runlog, LUMOS_CHOICE_SINCE=since)
    if path is not None:
        e["PATH"] = str(path)
    return subprocess.run([sys.executable, GRAPHCTL, "code-loop", "pass", "--note", "預判測試", "--repo", str(root)], cwd=root,
                          capture_output=True, text=True, env=e, stdin=subprocess.DEVNULL, timeout=300)


def _cpc_git(root, *a):
    return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True).stdout.strip()


def _cpc_repo(n, beh, tmp, **kw):
    """_ck_repo 加一個遠端名(不用真的連)、本機追蹤的遠端主線指到 main、先提交一份空治理帳(第一次預判判到缺紀錄,不是帳不在)。"""
    root, fake = _ck_repo(n, beh, **kw)
    _cpc_git(root, "remote", "add", "origin", str(Path(tmp) / "no-remote"))
    _cpc_git(root, "update-ref", "refs/remotes/origin/main", _cpc_git(root, "rev-parse", "main"))
    _ckp_commit(root, evs=[], msg="空帳")
    return root, fake


def t_codeloop_pass_choice_blocks():
    """[代碼審通過前自動跑選擇點 S1、S2、S9] code-loop pass 記通過前的選擇點預判:不跑測試,只用推送前那一圈判一次(帳讀工作目錄);
    缺紀錄 → rc 2、印推送前同一段訊息再補 pass 的出口、記 code-loop-pass 擋下與帶 site 的 choice-kill blocked;照指示跑 choice-kill(不提交)後 pass 判過,
    推送前那道照舊只讀已提交的帳;同一頂端 pass 與推送各記一筆、同場合不重記;gov --stats 分出 pass 預判筆數。判準來源:計劃〈預期值表〉S1、S2、S9。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-cpc-"))
    root = fake = None
    try:
        root, fake = _cpc_repo(1, {"alphaCase": {"kill": [1]}}, tmp)
        main_sha = _cpc_git(root, "rev-parse", "main")
        runlog = tmp / "run.log"
        r = _cpc_pass(root, fake, runlog=runlog)
        out = r.stdout + r.stderr
        check("S1 缺紀錄 → rc 2 不記通過、印推送前那段(缺紀錄 1 行)與 pass 的出口(先跑 choice-kill、紀錄不用先提交、要先提交才算)",
              r.returncode == 2 and _ckp_block_lines(out, "缺紀錄") == 1 and "[code-loop pass 選擇點]" in out and "先跑 lumos choice-kill" in out
              and "不用先提交" in out and "要先提交才算" in out, f"rc={r.returncode}\n{out[-1500:]}")
        check("S1 pass 預判不跑任何測試(假 runner 沒被叫到)", not runlog.exists() or not runlog.read_text(encoding="utf-8").strip(),
              runlog.read_text(encoding="utf-8")[-300:] if runlog.exists() else "")
        clp = [x for x in _ck_gov(root, gate="code-loop-pass") if x.get("kind") == "blocked"]
        check("S1 記一筆 code-loop-pass 擋下、blocks 含 choice", len(clp) == 1 and "choice" in (clp[0].get("blocks") or []), str(clp)[:300])
        cb = _ck_gov(root, kind="blocked")
        check("S1 記一筆 choice-kill blocked、site 是 pass", len(cb) == 1 and cb[0].get("site") == "pass", str(cb)[:300])
        _cpc_pass(root, fake)
        check("S9 同一頂端、同一場合再擋一次 → choice-kill blocked 不重記", len(_ck_gov(root, kind="blocked")) == 1, str(_ck_gov(root, kind="blocked"))[:300])
        k = _ck_run(root, fake)
        check("前置:choice-kill 判 killed", k.returncode == 0, k.stdout[-400:] + k.stderr[-300:])
        r = _cpc_pass(root, fake)
        check("S2 紀錄沒提交、pass 讀工作目錄帳 → rc 0 記通過", r.returncode == 0, (r.stdout + r.stderr)[-1200:])
        tip = _cpc_git(root, "rev-parse", "HEAD")
        pr = _ckp_push(root, fake, rng=f"{main_sha}..{tip}", push=("origin", "refs/heads/feat/sit"))
        check("S2 同一頂端推送前那道(紀錄沒提交)→ 照舊擋缺紀錄", pr.returncode == 1 and _ckp_block_lines(pr.stdout, "缺紀錄") == 1, pr.stdout[-800:])
        cb = _ck_gov(root, kind="blocked")
        check("S9 同一頂端 pass 與推送各擋一次 → 各一筆(一筆 site pass、一筆沒有)",
              sorted(str(x.get("site")) for x in cb) == ["None", "pass"], str(cb)[:400])
        st = subprocess.run([sys.executable, GRAPHCTL, "--vault", str(Path(root) / _KSP_V), "gov", "--stats", "--since", "9999"], cwd=root,
                            capture_output=True, text=True, env=_ck_env(fake))
        check("S9 gov --stats 印「被擋 2 筆(推送 1、pass 預判 1」", "被擋 2 筆(推送 1、pass 預判 1" in st.stdout,
              " | ".join(ln.strip() for ln in st.stdout.splitlines() if "被擋" in ln)[:400] + st.stderr[-300:])
    finally:
        _ck_cleanup(tmp, root, fake)


def t_codeloop_pass_choice_survived():
    """[代碼審通過前自動跑選擇點 S3、S7] 存活沒處置 → rc 2、印三種處置;放行寫了沒提交 → 照擋、提醒要先提交;帳不在 → 指路先跑 choice-kill。"""
    import json as _j
    tmp = Path(tempfile.mkdtemp(prefix="gctl-cpc-"))
    r2 = f2 = None
    try:
        r2, f2 = _ck_repo(1, {})
        _cpc_git(r2, "remote", "add", "origin", str(tmp / "no-remote"))
        _cpc_git(r2, "update-ref", "refs/remotes/origin/main", _cpc_git(r2, "rev-parse", "main"))
        r = _cpc_pass(r2, f2)
        out = r.stdout + r.stderr
        check("帳不在 → rc 2、pass 的出口指路先跑 choice-kill", r.returncode == 2 and "帳不在" in out and "先跑 lumos choice-kill" in out, out[-600:])
        _ck_run(r2, f2)
        _ckp_commit(r2)
        r = _cpc_pass(r2, f2)
        out = r.stdout + r.stderr
        check("S3 存活沒處置 → rc 2、印處置(第三段起存活拆子原因:沒判讀的歸存活·未判讀,處置句指路 choice-layer --template)", r.returncode == 2
              and "存活·未判讀" in out and "choice-layer --template" in out, f"rc={r.returncode}\n{out[-1200:]}")
        ev = [x for x in _ck_gov(r2, kind="choice-kill") if x.get("verdict") == "survived"]
        wp = Path(r2) / ".lumos" / "lint-waivers.json"
        wp.parent.mkdir(parents=True, exist_ok=True)
        wp.write_text(_j.dumps({"waivers": [{"key": f"choice:{ev[0]['file']}:{ev[0]['fp']}", "rule": "choice-kill", "file": "", "reason": "不適用:型別不合換了編不過不是需求",
                                             "by": "t", "ts": "", "origin": "human", "acked": True}]}) if ev else "{}", encoding="utf-8")
        r = _cpc_pass(r2, f2)
        out = r.stdout + r.stderr
        check("S7 放行寫了沒提交 → 照擋存活、訊息含「要先提交才算」", bool(ev) and r.returncode == 2 and "要先提交才算" in out, f"rc={r.returncode}\n{out[-800:]}")
    finally:
        _ck_cleanup(tmp, r2, f2)


def t_codeloop_pass_choice_skips():
    """[代碼審通過前自動跑選擇點 S4、S5、S6、S8、S12] 生效日前、detached、不是 Kotlin 專案 → 照常記通過;ast-grep 不在、沒有圖譜資料夾 → 不記通過(跟推送前同一份判定,沒查成就擋);
    新增告警或表態那道擋下時不跑預判。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-cpc-"))
    roots = []
    try:
        r3, f3 = _cpc_repo(1, {}, tmp)
        roots += [r3, f3]
        n0 = len(_ck_gov(r3))
        r = _cpc_pass(r3, f3, since="9999-12-31")
        check("S4 生效日還沒到 → rc 0、沒有新的 choice-kill 事件", r.returncode == 0 and len(_ck_gov(r3)) == n0, (r.stdout + r.stderr)[-600:])
        r = _cpc_pass(r3, f3, path="/usr/bin:/bin")
        check("S5 ast-grep 不在 → 不記通過、講安裝指令", r.returncode == 2 and "brew install ast-grep" in (r.stdout + r.stderr), (r.stdout + r.stderr)[-600:])
        uv = _ck_gov(r3, kind="blocked")
        check("S5 記一筆 choice-kill blocked、原因是沒查成·工具、site 是 pass", bool(uv) and uv[-1].get("site") == "pass"
              and [x["reason"] for x in uv[-1]["reasons"]] == ["沒查成·工具"], str(uv)[:300])
        _cpc_git(r3, "checkout", "-q", "--detach")
        r = _cpc_pass(r3, f3)
        check("S12 detached HEAD → rc 0、印「沒有分支」", r.returncode == 0 and "沒有分支" in (r.stdout + r.stderr), (r.stdout + r.stderr)[-600:])
        _cpc_git(r3, "checkout", "-q", "-")
        _cpc_git(r3, "remote", "remove", "origin")
        r = _cpc_pass(r3, f3)
        out = r.stdout + r.stderr
        check("S12 沒有遠端 → rc 0、印「沒有遠端」、不寫擋下", r.returncode == 0 and "沒有遠端,選擇點留給推送前判" in out, out[-600:])
        _cpc_git(r3, "remote", "add", "fork", str(f3))
        _cpc_git(r3, "remote", "add", "upstream", str(f3))
        r = _cpc_pass(r3, f3)
        out = r.stdout + r.stderr
        check("S12 兩個遠端、沒有 origin、沒設上游 → rc 0、講判不出哪個遠端並教設上游,不說沒有遠端",
              r.returncode == 0 and "判不出要比對哪個遠端" in out and "branch." in out and "沒有遠端" not in out, out[-600:])
        r4, f4 = _cpc_repo(1, {}, tmp, config={"test_profile": "dart", "test": {"run_cmd": "{python} tests/run.py {method}"}})
        roots += [r4, f4]
        r = _cpc_pass(r4, f4)
        check("S12 沒有 kotlin-junit 平台 → rc 0、不印選擇點字樣", r.returncode == 0 and "選擇點" not in (r.stdout + r.stderr), (r.stdout + r.stderr)[-600:])
        r5, f5 = _cpc_repo(1, {}, tmp)
        roots += [r5, f5]
        _cpc_git(r5, "rm", "-rq", _KSP_V)
        _cpc_git(r5, "commit", "-qm", "拿掉圖譜")
        r = _cpc_pass(r5, f5)
        check("S6 沒有圖譜資料夾 → 不記通過、講沒查成、沒有 Traceback", r.returncode == 2 and "沒查成" in (r.stdout + r.stderr) and "Traceback" not in r.stderr, (r.stdout + r.stderr)[-800:])
        m = _load_lumos_inproc()
        calls = []
        saved = (m._codeloop_pass_mech, m._codeloop_pass_choice)
        try:
            m._codeloop_pass_mech = lambda *a, **k: calls.append("mech") or (False, None)
            m._codeloop_pass_choice = lambda *a, **k: calls.append("choice") or True
            ok, _node, _anchor = m._codeloop_pass_gate(Path(r3), None, "a" * 40, "feat/sit")
            check("S8 新增告警或表態那道擋下 → 不跑選擇點預判", ok is False and calls == ["mech"], str(calls))
            calls.clear()
            m._codeloop_pass_mech = lambda *a, **k: calls.append("mech") or (True, None)
            m._codeloop_pass_choice = lambda *a, **k: calls.append("choice") or False
            ok, _node, _anchor = m._codeloop_pass_gate(Path(r3), None, "a" * 40, "feat/sit")
            check("S8 那兩道過了 → 跑選擇點預判,擋下就不放行", ok is False and calls == ["mech", "choice"], str(calls))
        finally:
            m._codeloop_pass_mech, m._codeloop_pass_choice = saved
    finally:
        _ck_cleanup(tmp, *roots)


def t_codeloop_pass_choice_range():
    """[代碼審通過前自動跑選擇點 S10] 範圍照推送前掛鉤的輸入模擬:主線上提交沒推 → 擋;本機追蹤的遠端主線已等於頂端 → 範圍空、通過;
    分支(名稱帶斜線)已推過、再加一個提交 → 只看新提交改到的那一行(增量,跟推送前同一段)。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-cpc-"))
    roots = []
    try:
        r6, f6 = _cpc_repo(1, {}, tmp)
        roots += [r6, f6]
        _cpc_git(r6, "checkout", "-q", "main")
        _cpc_git(r6, "merge", "-q", "--ff-only", "feat/sit")
        r = _cpc_pass(r6, f6)
        check("S10 主線上提交沒推 → rc 2 擋缺紀錄", r.returncode == 2 and _ckp_block_lines(r.stdout + r.stderr, "缺紀錄") == 1, (r.stdout + r.stderr)[-800:])
        _cpc_git(r6, "update-ref", "refs/remotes/origin/main", _cpc_git(r6, "rev-parse", "HEAD"))
        r = _cpc_pass(r6, f6)
        check("S10 本機追蹤的遠端主線已等於頂端 → rc 0(範圍是空的)", r.returncode == 0, (r.stdout + r.stderr)[-800:])
        r7, f7 = _cpc_repo(1, {}, tmp)
        roots += [r7, f7]
        _cpc_git(r7, "update-ref", "refs/remotes/origin/feat/sit", _cpc_git(r7, "rev-parse", "HEAD"))
        src1, hits1 = _ck_hits(1)
        src2, hits2 = _ck_hits(2)
        (Path(r7) / _CHOICE_MAIN).write_text(src2, encoding="utf-8")
        _cpc_git(r7, "commit", "-qam", "加一行")
        f7b = _choice_fake_sg({src1: hits1, src2: hits2})
        roots.append(f7b)
        r = _cpc_pass(r7, f7b)
        out = r.stdout + r.stderr
        check("S10 分支已推過、再加一個提交 → 只看新提交那一行(缺紀錄 1 行是第 2 行)", r.returncode == 2 and _ckp_block_lines(out, "缺紀錄") == 1
              and _ck_loc(2) in out and f"{_ck_loc(1)} " not in out, out[-1000:])
    finally:
        _ck_cleanup(tmp, *roots)


def t_spec_gate_push_choice_cap():
    """[改動選擇點 S16] 存活行超過「有增行的檔數 × 7」:只擋用「曾經存活的行」指紋集合當種子抽中的那些;提交帳本或 rebase 改行號不改變抽中的那批。
    判準來源:計劃預期值表 S16 兩列(論文 2.3)。翻紅釘:種子帶行號 → rebase 那條紅;不設上限 → 抽 14 那條紅;帳本算進檔數 → 提交帳本那條紅。"""
    roots = []
    try:
        m = _load_lumos_inproc()
        rel2 = "app/src/main/java/x/Other.kt"
        src1, hits1 = _ck_hits(10)
        body2 = "".join(f"        val k{i} = a{i} === b{i}\n" for i in range(11, 21))
        src2 = _choice_wrap(body2)
        hits2 = [_choice_hit(src2, "C-7", f"a{i} === b{i}", mv={"A": f"a{i}", "B": f"b{i}"}) for i in range(11, 21)]
        root, fake = _ckp_repo_src(src1, hits1, n_extra_files={rel2: (src2, hits2)})
        roots += [root, fake]
        keys = [(_CHOICE_MAIN, m._choice_fp(_CHOICE_MAIN, src1.split("\n"), 4 + i)) for i in range(1, 11)] \
            + [(rel2, m._choice_fp(rel2, src2.split("\n"), 4 + i - 10)) for i in range(11, 21)]
        # 帳上的存活記那一行真的挑到的壞法(new_sha;帳上壞法跟這次挑到的不同會當沒紀錄,Projects/選擇點挑法易混淆寫法優先_計劃 S9)
        _m0, tables = _choice_tables_ip()
        nsha = {}
        for f, src, hs in ((_CHOICE_MAIN, src1, hits1), (rel2, src2, hits2)):
            for ent in m._choice_file_points(f, src, sorted({h["line"] for h in hs}), {"choice": hs, "arid": [], "error": []}, tables):
                nsha[(f, ent["fp"])] = ent["mutant"]["identity"]["new_sha"]
        _ckp_commit(root, [_ckp_ev(fp, "survived", rel=f, new_sha=nsha[(f, fp)]) for f, fp in keys])
        r = _ckp_push(root, fake)
        want = m._choice_cap_pick(set(keys), 14)
        check("S16 改 2 支檔、曾經存活 20 行 → 抽 14 行擋、6 行列在沒抽到", r.returncode == 1 and _ckp_block_lines(r.stdout, "存活") == 14
              and "另有 6 行存活沒抽中" in r.stdout and len(want) == 14, f"rc={r.returncode}\n{r.stdout[-1500:]}")
        # 處置抽中的 14 行、提交帳本、rebase(上方多插 5 行改行號)再推 → 沒抽到的 6 行仍不要求
        _ckp_commit(root, [_ckp_ev(fp, "killed", f"{_CKP_KT}:alphaCase", rel=f, attempt=2) for f, fp in sorted(want)])
        r = _ckp_push(root, fake)
        check("S16 處置抽中的 14 行、提交帳本 → 不擋、沒抽到的 6 行列在最後一段", r.returncode == 0 and "另有 6 行存活沒抽中" in r.stdout,
              f"rc={r.returncode}\n{r.stdout[-1200:]}")
        pad = "// a\n// b\n// c\n// d\n// e\n"
        n1, n2 = src1.replace("package x\n", "package x\n" + pad, 1), src2.replace("package x\n", "package x\n" + pad, 1)
        def sh(hs):
            return [dict(h, line=h["line"] + 5, end_line=h["end_line"] + 5, s=h["s"] + len(pad), e=h["e"] + len(pad),
                         mv={k: (v[0] + len(pad), v[1] + len(pad), v[2]) for k, v in h["mv"].items()}) for h in hs]
        (Path(root) / _CHOICE_MAIN).write_text(n1, encoding="utf-8")
        (Path(root) / rel2).write_text(n2, encoding="utf-8")
        _ckp_commit(root, msg="rebase 上方多 5 行")
        fake2 = _choice_fake_sg({n1: sh(hits1), n2: sh(hits2)})
        roots.append(fake2)
        r = _ckp_push(root, fake2)
        check("S16 rebase 改了行號(內容與上下文不變)→ 抽中的那批不變、沒抽到的 6 行仍不要求", r.returncode == 0 and "另有 6 行存活沒抽中" in r.stdout,
              f"rc={r.returncode}\n{r.stdout[-1200:]}")
        nested = all(m._choice_cap_pick(set(keys), c) <= m._choice_cap_pick(set(keys), c + 1) for c in range(1, 20))
        check("S16 抽法:上限變大時抽中的是原本那批的超集(洗牌取前段;上限 1 到 20 逐一比)", nested and m._choice_cap_pick(set(keys), 14) == want, "")
    finally:
        _ck_cleanup(*roots)


def t_spec_gate_push_choice_no_plan():
    """[改動選擇點 S17] 推送範圍有選擇點但沒碰到任何進行中計劃 → 擋 reason 無規格(提醒補 lands_in 或連結);碰到的計劃條款全是 [manual:] → 只提醒不擋。
    判準來源:計劃預期值表 S17 兩列(使用者 2026-11-13 裁:沒規格就照擋;規格閘 manual 小改動裁定)。翻紅釘:無規格不擋 → 第一條紅;沒有可守的測試照擋 → 第二條紅。"""
    roots = []
    try:
        root, fake = _ck_repo(1, {}, status="done")
        roots += [root, fake]
        _ckp_commit(root, [])
        r = _ckp_push(root, fake)
        check("S17 改了 Kotlin 選擇點、範圍沒碰任何進行中計劃 → 擋、reason 無規格、提醒補 lands_in", r.returncode == 1
              and _ckp_block_lines(r.stdout, "無規格") == 1 and "lands_in" in r.stdout, f"rc={r.returncode}\n{r.stdout[-800:]}\n{r.stderr[-300:]}")
        check("S17 無規格記 blocked", [x.get("reason") for e in _ck_gov(root, kind="blocked") for x in e.get("reasons", [])] == ["無規格"],
              str(_ck_gov(root, kind="blocked"))[:300])
        r2, f2 = _ck_repo(1, {}, clauses="- [S1] 當使用者開啟頁面,系統 應 顯示輸入框 [manual:打開頁面看有沒有輸入框]\n")
        roots += [r2, f2]
        _ckp_commit(r2, [])
        r = _ckp_push(r2, f2)
        check("S17 碰到的計劃條款全是 [manual:] → 不擋、印只能人驗", r.returncode == 0 and "只能人驗" in r.stdout and not _ck_gov(r2, kind="blocked"),
              f"rc={r.returncode}\n{r.stdout[-800:]}")
    finally:
        _ck_cleanup(*roots)


def t_spec_gate_push_choice_range():
    """[改動選擇點 S18] 推功能分支:改到的行用 _push_range_start 的起點(分岔點 F)..B;推 main 本身用推送範圍 A..B;掛鉤一律帶
    兩個參數(舊 lumos 的探針已拆,Projects/拆掉推送掛鉤配舊版lumos的相容_計劃);--push-remote 與 --pushed-ref 要一起給。判準來源:計劃預期值表 S18 三列。
    翻紅釘:不走 _push_range_start → F..B 那條紅;掛鉤那行漏帶參數 → 掛鉤那條紅。"""
    import re as _re
    m = _load_lumos_inproc()
    root, fake = _ck_repo(1, {})
    try:
        def g(*a):
            return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True).stdout.strip()
        main_sha, b = g("rev-parse", "main"), g("rev-parse", "HEAD")
        g("update-ref", "refs/remotes/origin/main", main_sha)
        zero = "0" * 40   # 遠端舊值全零(新分支首推);_push_range_start 照主線分岔點給起點 F
        rng, at, _how = m._choice_push_range(Path(root), f"{zero}..{b}", ("origin", "refs/heads/feat/sit"))
        check("S18 推功能分支,_push_range_start 給起點 F(跟 origin/main 的分岔點)→ 改到的行用 F..B", rng == f"{main_sha}..{b}" and at == b, f"{rng}")
        rng0, _a, _h = m._choice_push_range(Path(root), f"{zero}..{b}", None)
        check("S18 ★對照★ 沒帶 --push-remote/--pushed-ref → 推送範圍本身(不問 _push_range_start)", rng0 == f"{zero}..{b}", rng0)
        g("checkout", "-q", "main")
        g("merge", "-q", "--ff-only", "feat/sit")
        rng2, _a, _h = m._choice_push_range(Path(root), f"{main_sha}..{b}", ("origin", "refs/heads/main"))
        check("S18 推 main 本身 → 改到的行用推送範圍 A..B", rng2 == f"{main_sha}..{b}", rng2)
        g("checkout", "-q", "feat/sit")
        r = _ckp_push(root, fake, rng=f"{main_sha}..{b}", push=("origin", "refs/heads/feat/sit"), since="9999-12-31")
        r1 = subprocess.run([sys.executable, GRAPHCTL, "--vault", str(Path(root) / _KSP_V), "spec-gate", "--push-check", f"{main_sha}..{b}",
                             "--repo", str(root), "--push-remote", "origin"], cwd=root, capture_output=True, text=True, env=_ck_env(fake))
        check("S18 lumos 認得 --push-remote/--pushed-ref(rc 0);只給一個 → rc 2", r.returncode == 0 and r1.returncode == 2 and "一起給" in r1.stderr,
              f"{r.returncode} {r.stderr[-300:]} / {r1.returncode} {r1.stderr[-300:]}")
    finally:
        _ck_cleanup(root, fake)
    # 掛鉤一律帶兩個參數(不再讀 lumos 原文探新參數,Projects/拆掉推送掛鉤配舊版lumos的相容_計劃〈範圍〉4)
    hook = (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push").read_text(encoding="utf-8")
    check("S18 掛鉤的 spec-gate 那行一律帶 --push-remote 與 --pushed-ref、沒有探針",
          _re.search(r'spec-gate --push-check "\$_brange" --repo "\$REPO_ROOT" --push-remote "\$_PP_REMOTE" --pushed-ref "\$_rref"', hook)
          is not None and "_SG_PR" not in hook, "")


def t_spec_gate_push_choice_pushed_version():
    """[改動選擇點 S19] 推送範圍是 A..B 而工作目錄的檔、計劃狀態、條款或放行檔跟 B 不同 → 只看 B:工作目錄多一個沒紀錄的選擇點不擋;
    工作目錄的計劃改成 done、B 是 doing → 照 B 當進行中;工作目錄放行檔多一筆、B 沒有 → 那一行仍要處置。判準來源:計劃預期值表 S19 三列。
    翻紅釘:讀工作目錄的放行檔 → 放行那條紅;計劃狀態讀工作目錄 → reason 變成無規格那條紅。"""
    root, fake = _ck_repo(2, {})
    try:
        _ckp_commit(root, [_ckp_ev(_ck_fp(1, 2), "killed", f"{_CKP_KT}:alphaCase")])
        vm = Path(root) / _CHOICE_MAIN
        vm.write_text(_choice_wrap(_ck_body(2) + "        val k9 = a9 === b9\n"), encoding="utf-8")
        plan = Path(root) / _KSP_V / "Projects" / "選擇_計劃.md"
        plan.write_text(plan.read_text(encoding="utf-8").replace("status: doing", "status: done"), encoding="utf-8")
        import json as _j
        (Path(root) / ".lumos" / "lint-waivers.json").write_text(_j.dumps({"waivers": [{"key": f"choice:{_CHOICE_MAIN}:{_ck_fp(2, 2)}",
                                                                                         "rule": "choice-kill", "reason": "不適用:x"}]}), encoding="utf-8")
        r = _ckp_push(root, fake)
        check("S19 只看 B:工作目錄多的選擇點不算、工作目錄的放行不算(那一行仍要處置)、計劃照 B 當進行中(不是無規格)",
              r.returncode == 1 and _ckp_block_lines(r.stdout, "缺紀錄") == 1 and _ck_loc(2) in r.stdout and "無規格" not in r.stdout
              and f"{_CHOICE_MAIN}:7" not in r.stdout, f"rc={r.returncode}\n{r.stdout[-1200:]}\n{r.stderr[-300:]}")
        subprocess.run(["git", "checkout", "--", _CHOICE_MAIN], cwd=root, capture_output=True)
        _ckp_commit(root, msg="放行與狀態一起提交")
        r = _ckp_push(root, fake)
        check("S19 ★對照★ 放行提交進 B → 那一行不擋", "缺紀錄" not in r.stdout, r.stdout[-800:])
        got, _o = _ckp_inproc(root, fake, lambda mm: mm._choice_waivers_at(Path(root), _lens_sha(root, "HEAD~1")))
        check("S19 放行檔讀被推版本:B 之前的版本沒有放行檔 → 沒放行", got == ({}, None), str(got))
    finally:
        _ck_cleanup(root, fake)


def t_spec_gate_push_choice_unverifiable():
    """[改動選擇點 S20] 掃描失敗、檔讀不了、讀帳時限用完 → 擋、講沒查成(原本只提醒,Projects/選擇點沒查成就不放行_計劃 推翻);B 版治理帳不在或 git 讀帳回錯 → 擋;守的測試 30 支與 100 支時
    choice-kill 與 run 事件不超過 4096 位元組。判準來源:計劃預期值表 S20 四列。翻紅釘:算不出來只提醒 → 前三條紅;帳不在放行 → 帳不在那條紅。"""
    import json as _j
    from collections import Counter
    root, fake = _ck_repo(1, {})
    try:
        m = _load_lumos_inproc()
        rng = "main..HEAD"

        def push(mm):
            return mm._spec_gate_push_check(mm.Env(Path(root) / _KSP_V), rng, repo=str(root))
        rc, out = _ckp_inproc(root, fake, push)
        check("S20 B 版沒有治理帳檔 → 擋、reason 帳不在", rc == 1 and "帳不在" in out, out[-600:])

        def boom(*_a, **_k):
            raise m._ChoiceUnverifiable("ast-grep 掃描超過 30 秒")
        _ckp_commit(root, [])

        def last_reasons():
            evs = _ck_gov(root, kind="blocked")
            return [x["reason"] for x in evs[-1]["reasons"]] if evs else []
        real_scan = m._choice_scan

        def boom_real(rr, texts, *a, **k):
            if any(str(x).startswith("lumos-sample") for x in texts):
                return real_scan(rr, texts, *a, **k)
            raise m._ChoiceUnverifiable("ast-grep 掃描超過 30 秒")
        rc, out = _ckp_inproc(root, fake, push, _choice_scan=boom_real)
        check("S20 樣本掃得過、掃使用者的檔失敗 → 擋、帳上原因是環境", rc == 1 and "ast-grep 掃描超過 30 秒" in out and last_reasons() == ["沒查成·環境"],
              f"{last_reasons()} {out[-600:]}")
        rc, out = _ckp_inproc(root, fake, push, _choice_scan=boom)
        check("S20 連對照樣本都掃不了 → 擋、講沒查成、帳上原因是工具", rc == 1 and "ast-grep 掃描超過 30 秒" in out and "沒查成" in out and last_reasons() == ["沒查成·工具"],
              f"{last_reasons()} {out[-600:]}")

        def unread(*_a, **_k):
            raise m._KtSitUnverifiable("git 讀不到被推版本的檔")
        rc, out = _ckp_inproc(root, fake, push, _kt_sit_read_many=unread)
        check("S20 檔讀不了 → 擋、講沒查成·環境", rc == 1 and "沒查成·環境" in out and "git 讀不到被推版本的檔" in out, out[-600:])
        rc, out = _ckp_inproc(root, fake, push, _CHOICE_GOV_BUDGET=0.0)
        check("S20 讀帳時限用完 → 擋、講沒查成·環境、超過時限", rc == 1 and "沒查成·環境" in out and "超過" in out, out[-600:])
        rc, out = _ckp_inproc(root, fake, push, _gov_rows_at=lambda *_a, **_k: ("unreadable", Counter()))
        check("S20 git 讀帳回錯(時限內)→ 擋、reason 帳讀不了", rc == 1 and "帳讀不了" in out, out[-600:])
        rc, out = _ckp_inproc(root, fake, push)
        check("S20 ★對照★ 帳在、沒紀錄 → 照常判(缺紀錄)", rc == 1 and _ckp_block_lines(out, "缺紀錄") == 1, out[-600:])
        ident = {"file": _CHOICE_MAIN, "fp": "0" * 16, "row": "C-28", "new_sha": "b" * 16}
        for n in (30, 100):
            ex = m._choice_event_extra(ident, "no_result", "", [f"Projects/選擇_計劃#S{i}" for i in range(1, 4)],
                                       [f"Projects/很長的計劃名稱第{i}份_計劃" for i in range(5)], "c" * 16, "測試掛住:" + "摘" * 300, "run", 1, "r" * 12)
            ev = m._gate_event_build(root, "choice-kill", "choice-kill", f"選擇點 {_CHOICE_MAIN} C-28 no_result", head_sha="d" * 40, nodes=[], extra=ex)
            size1 = len((_j.dumps(ev, ensure_ascii=False) + "\n").encode("utf-8"))
            rx = {"run_id": "r" * 12, "changed": 20, "points": 5, "mutant_lines": 5, "ran": 5, "counts": {"killed": 1, "survived": 2, "no_result": 2},
                  "secs": 60, "ast_grep": "0.51.2", "tests": [[f"someFairlyLongTestMethodName{i}", "e" * 40] for i in range(n)],
                  "interrupted": False, "tests_sha": "c" * 16, "token": "f" * 16}
            note = "choice-kill 跑了 5 個壞法(殺掉 1、存活 2、跑不出結果 2)"
            nodes = m._gate_event_fit(root, "choice-kill", "run", note, rx, "tests", head_sha="d" * 40)
            ev2 = m._gate_event_build(root, "choice-kill", "run", note, head_sha="d" * 40, nodes=nodes, extra=rx)
            size2 = len((_j.dumps(ev2, ensure_ascii=False) + "\n").encode("utf-8"))
            check(f"S20 守的測試 {n} 支、5 份計劃名、reason 300 字摘錄:choice-kill 事件 ≤ 4096({size1})、run 經 _gate_event_fit 後 ≤ 4096({size2})",
                  size1 <= 4096 and size2 <= 4096, f"{size1} {size2}")
    finally:
        _ck_cleanup(root, fake)


def t_spec_gate_push_choice_guard_cache():
    """[代碼審 code-改動選擇點 r4 b1 g1] 推送前那一圈的碰到的計劃只算一次:判要不要求時算過,後面 _choice_guard 拿同一份快取
    命中、不再重算(拿掉時限底線後就靠這個不吃第二份時限)。輸入:一行缺紀錄的選擇點、帳在 → 走到 _choice_guard 才判「缺紀錄」。
    預期:整圈 _kt_sit_spec_names_calc 只被呼叫 1 次、照常擋下缺紀錄。翻紅釘:_choice_push_round 傳給 _choice_guard 的 cache=cache 拿掉 → 2 次,紅。"""
    root, fake = _ck_repo(1, {})
    try:
        _ckp_commit(root, [])
        m = _load_lumos_inproc()
        orig, calls = m._kt_sit_spec_names_calc, []

        def spy(*a, **k):
            calls.append(a[1:3])
            return orig(*a, **k)

        def push(mm):
            return mm._choice_push_round(Path(root).resolve(), "main..HEAD")
        bad, out = _ckp_inproc(root, fake, push, _kt_sit_spec_names_calc=spy)
        check("r4 g1 ★前置★ 走到守的測試那一步:擋下缺紀錄 1 行", len(bad) == 1 and "缺紀錄 1 行" in str(bad[0]), f"{bad!r}\n{out[-600:]}")
        check("r4 g1 推送前那一圈碰到的計劃只算 1 次(_choice_guard 命中判要不要求時的快取)", len(calls) == 1, f"calls={calls}")
    finally:
        _ck_cleanup(root, fake)


def t_gov_stats_choice_kill():
    """[改動選擇點 S22] 治理帳有 choice-kill 事件 → gov --stats 印被回報的存活總數、每次呼叫的改動行數、有壞法行數與耗時中位數、第一次跑殺掉率、
    存活處置分布、no_result 原因前 5、乾節點候選前 5、被擋筆數與過期占比。判準來源:計劃預期值表 S22 列(數字照抄)。
    翻紅釘:殺掉率不限 attempt 1 → 3/5 那條紅;中位數改平均 → 120 秒仍對(兩筆)所以另驗三筆時的中位數。"""
    import json as _j
    import shutil
    def ev(kind, **kw):
        return _j.dumps({"ts": "2026-11-14T10:00:00", "commit": "c", "gate": "choice-kill", "kind": kind, "hard": kind == "blocked", "nodes": [],
                         "note": "x", "token": _os_mod.urandom(8).hex(), **kw}, ensure_ascii=False) + "\n"
    def ck(fp, verdict, attempt=1, via="run", kt="", reason="", f=_CHOICE_MAIN):
        return ev("choice-kill", file=f, fp=fp, row="C-7", verdict=verdict, attempt=attempt, via=via, killing_test=kt, reason=reason, tests_sha="t")
    rows = [ev("run", changed=10, mutant_lines=4, secs=60), ev("run", changed=30, mutant_lines=8, secs=180)]
    rows += [ck(f"k{i}", "killed", kt="kotlin-junit:alphaCase") for i in range(3)]
    rows += [ck("s1", "survived"), ck("n1", "no_result", reason="測試掛住:逾時 30 秒"), ck("s1", "killed", attempt=2, via="situation-rule", kt="kotlin-junit:alphaCase")]
    rows.append(_j.dumps({"ts": "2026-11-14T10:00:00", "commit": "c", "gate": "lint-new", "kind": "waived", "hard": False, "nodes": [], "note": "放行",
                          "origin": "human", "scope": "choice-kill", "label": "不適用", "file": _CHOICE_MAIN, "fp": "n1", "row": "C-7", "decl": "fun load() {"},
                         ensure_ascii=False) + "\n")
    rows += [ev("blocked", reasons=[{"reason": "過期", "lines": 1}])] + [ev("blocked", reasons=[{"reason": "缺紀錄", "lines": 2}]) for _ in range(3)]
    root, vault = _stats_fixture("gctl-ckst-", rows)
    try:
        out = run(vault, "gov", "--since", "9999", "--stats", expect_rc=0).stdout
        seg = out[out.find("改動選擇點"):]
        check("S22 被回報的存活 1", "被回報的存活 1 行" in seg, seg[:900])
        check("S22 改動行中位數 20、耗時中位數 120 秒", "改動行中位數 20" in seg and "耗時中位數 120 秒" in seg and "有壞法的行中位數 6" in seg, seg[:900])
        check("S22 第一次跑殺掉率 3/5", "第一次跑殺掉率 3/5" in seg, seg[:900])
        check("S22 存活處置寫回規格 1、放行 1(不適用)", "寫回規格 1" in seg and "放行 1(不適用 1)" in seg, seg[:900])
        check("S22 no_result 原因前 5 列出測試掛住", "跑不出結果原因前 5:測試掛住 1" in seg, seg[:900])
        check("S22 被擋 4(過期 1/4;舊帳沒有 site 都算推送)", "被擋 4 筆(推送 4、pass 預判 0;過期 1/4)" in seg, seg[:900])
    finally:
        shutil.rmtree(root, ignore_errors=True)
    rows2 = [_j.dumps({"ts": "2026-11-14T10:00:00", "commit": "c", "gate": "lint-new", "kind": "waived", "hard": False, "nodes": [], "note": f"放行{i}",
                       "origin": "human", "scope": "choice-kill", "label": "不是需求", "file": _CHOICE_MAIN, "fp": f"w{i}", "row": "C-18",
                       "decl": "fun load() {", "token": str(i)}, ensure_ascii=False) + "\n" for i in range(3)]
    rows2 += [ev("run", changed=c, mutant_lines=1, secs=s) for c, s in ((5, 10), (7, 20), (100, 900))]
    rows2 += [ck(f"m{i}", "killed", kt="kotlin-junit:wide", f=f"app/src/main/java/x/F{i}.kt") for i in range(3)]
    root, vault = _stats_fixture("gctl-ckst2-", rows2)
    try:
        seg = run(vault, "gov", "--since", "9999", "--stats", expect_rc=0).stdout
        seg = seg[seg.find("改動選擇點"):]
        check("S22 乾節點候選:同形狀(C-18、fun load)放行 3 次 → 列出", "乾節點候選前 5" in seg and "C-18 fun load() { ×3" in seg, seg[:900])
        check("S22 三筆 run 取中位數(不是平均)", "改動行中位數 7" in seg and "耗時中位數 20 秒" in seg, seg[:900])
        check("S22 單一測試殺掉 3 支以上不同檔的壞法 → 列出那支測試", "kotlin-junit:wide 3 檔" in seg, seg[:900])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_choice_kill_platform_key():
    """[改動選擇點 第二段 concerns 4 裁決] killing_test 存「平台:測試名」(單平台也帶);過期判定比對帶平台的名字:兩個平台各有一支同名測試、
    只有 app 那支被條款綁著時,lib 那支殺掉的紀錄算過期;舊紀錄沒有前綴時當成預設平台。翻紅釘:綁定集合只收名字 → 同名那條紅。"""
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckpk-"))
    try:
        v = tmp / "v"
        (v / "Projects").mkdir(parents=True)
        (v / "Projects" / "選擇_計劃.md").write_text(_CK_PLAN.format(status="done", clauses="- [S1] 當開頁,系統 應 顯示 [test:app:sameName]\n"), encoding="utf-8")
        split = {"app": {}, "lib": {}}
        bound = m._choice_bound_names(m._choice_plan_refs(m.Env(v), split, "app"), "app", lambda p, n: True)
        def disp(kt):
            return m._choice_disposition([{"verdict": "killed", "killing_test": kt}], False, bound)
        check("平台:兩平台同名、只有 app 那支被綁 → app:sameName 有效、lib:sameName 過期", disp("app:sameName") == "killed" and disp("lib:sameName") == "stale",
              str(bound))
        check("平台:舊紀錄沒有前綴 → 當成預設平台(app)", disp("sameName") == "killed", str(bound))
        bound2 = m._choice_bound_names(m._choice_plan_refs(m.Env(v), split, "lib"), "lib", lambda p, n: True)
        check("平台:★對照★ 預設平台換成 lib → 沒前綴的舊紀錄算 lib、過期", m._choice_disposition([{"verdict": "killed", "killing_test": "sameName"}], False, bound2)
              == "stale", str(bound2))
    finally:
        _ck_cleanup(tmp)


def t_choice_push_tests_sha_remind():
    """[改動選擇點 第二段 concerns 5 裁決] 推送前「紀錄的 tests_sha 跟 B 不同只提醒」:via situation-rule 的紀錄、tests_sha 是空字串的紀錄跳過不提醒。
    翻紅釘:不看 via → situation-rule 那條紅;不看空字串 → 空字串那條紅。"""
    m = _load_lumos_inproc()
    x = {"file": _CHOICE_MAIN, "fp": "f" * 16, "line": 5}
    def n(**kw):
        e = dict({"verdict": "killed", "tests_sha": "old", "via": "run"}, **kw)
        return m._choice_push_stale_tests([x], {(x["file"], x["fp"]): [e]}, set(), "new")
    check("tests_sha 不同(via run)→ 提醒 1 行", n() == 1)
    check("via situation-rule 的紀錄 → 不提醒", n(via="situation-rule") == 0)
    check("tests_sha 是空字串 → 不提醒", n(tests_sha="") == 0)
    check("★對照★ tests_sha 相同 → 不提醒", n(tests_sha="new") == 0)


# ── 改動選擇點代碼審第一輪修補(governance/review-reports/code-改動選擇點/r1-intake.md 的 G1 到 G12)──
# 判準來源:各席報告的輸入與預期(邊界、正確性、通才、合約、資源、架構對齊席)與計劃〈用詞〉〈範圍〉;預期值是報告裡人算好的例子或計劃字面,
# 不呼叫被測函式產生。每支的翻紅釘寫在說明裡,修補前的版本跑這幾支都紅(收貨報告記先紅輸出)。

def t_choice_push_cap_waive_stable():
    """[代碼審 code-改動選擇點 r1 G1 k1 b31 g2 c32 b32] 回報上限:放行抽中的行不讓抽中的那批重洗——放行過的行仍算「曾經存活過的行」(〈用詞〉回報上限
    「帳上同鍵有任一筆 survived」「已處置的仍算處置」),只在要不要擋時排除;第三個回傳值是真的曾經存活數。輸入:20 行全 survived、上限 14(席位重現)。
    預期:放行 1 行 → 其餘 13 行照擋、沒抽中的 6 行不變;放行抽中的 14 行 → 不擋、沒抽中的 6 行仍不要求(跟殺掉同結果);曾經存活數 20。
    翻紅釘:放行先 continue 再收種子 → 「其餘 13 行」與「14 行全放行」兩條紅;回傳抽中數 → 「曾經存活 20」紅。"""
    m = _load_lumos_inproc()
    other = "app/src/main/java/x/Other.kt"
    lines = [{"file": _CHOICE_MAIN if i < 10 else other, "fp": f"{i:016x}", "line": 5 + i, "status": "mutant", "decl": "",
              "mutant": {"row": "C-7", "identity": {"new_sha": "n" * 16}}} for i in range(20)]
    idx = {(x["file"], x["fp"]): [{"verdict": "survived", "new_sha": "n" * 16}] for x in lines}   # 帳上壞法跟這次挑到的相同(沒換挑法)

    def judge(waived, killed=()):
        ix = dict(idx)
        for k in killed:
            ix[k] = [{"verdict": "survived"}, {"verdict": "killed", "killing_test": "kotlin-junit:alphaCase"}]
        by, unpicked, n_ever = m._choice_push_judge(lines, ix, set(waived), {"kotlin-junit:alphaCase"}, 14)
        return {(x["file"], x["fp"]) for r in m._CHOICE_PUSH_SURV for x in by[r]}, {(x["file"], x["fp"]) for x in unpicked}, n_ever
    b0, u0, n0 = judge(())
    check("G1 前置:20 行存活、上限 14 → 抽 14 擋、6 行沒抽中", len(b0) == 14 and len(u0) == 6, f"{len(b0)} {len(u0)}")
    check("G1 b32 第三個值是真的曾經存活數 20(不是抽中數 14)", n0 == 20, str(n0))
    one = sorted(b0)[0]
    b1, u1, n1 = judge({one})
    check("G1 放行抽中的 1 行 → 其餘 13 行照擋、沒抽中的 6 行不變(不重洗)", b1 == b0 - {one} and u1 == u0 and n1 == 20, f"{len(b1)} {len(u1 - u0)}")
    b2, u2, _n2 = judge(b0)
    check("G1 放行抽中的 14 行 → 不擋、沒抽中的 6 行仍不要求", not b2 and u2 == u0, f"{len(b2)} {len(u2)}")
    b3, u3, _n3 = judge((), killed=b0)
    check("G1 ★對照★ 殺掉抽中的 14 行 → 同樣不擋、6 行不要求(放行與殺掉兩條處置路徑結果一致)", not b3 and u3 == u0 and u2 == u3, "")


def t_choice_kill_weak_evidence():
    """[代碼審 code-改動選擇點 r1 G2 b21 c21] 弱證據:帶弱證據的 killed 不停組(_KillHooks.flush;同組下一支測試照跑,才拿得到強 killed);
    帶弱證據的 survived 判 no_result(計劃 S9「沒有強 killed 而有弱證據記 no_result」)。輸入照席位:修改時間沒錯開、平台標 flaky。
    翻紅釘:弱 killed 的鍵記成 killed → 兩條「不停組」紅;survived 不看 weak → 「弱證據的 survived」紅。"""
    m = _load_lumos_inproc()

    def flush(verdict, flaky=False, mtime=False, comp=False):
        rows = []
        res = {"verdict": verdict, "group": "A.kt:3", "_rid": "r", "invariant": "A.kt:3|t", "test": "t", "platform": "app"}
        if mtime:
            res["_mtime_unsure"] = True
        if comp:
            res["_compile_err"] = True
        hk = m._KillHooks(m._CHOICE_STOP_ON, rows.append, None, [res], [{"ws": False, "flaky": flaky, "module": None}], False)
        hk.flush()
        return hk.stopped, rows
    st, rows = flush("killed", mtime=True)
    check("G2 killed 但修改時間沒錯開(弱證據)→ 不停組、列上 weak", st == set() and rows and rows[0]["weak"] is True, f"{st} {rows}")
    st, rows = flush("killed", flaky=True)
    check("G2 killed 但平台標 flaky(弱證據)→ 不停組", st == set() and rows[0]["weak"] is True, f"{st} {rows}")
    check("G2 ★對照★ 沒有弱證據的 killed → 停組", flush("killed")[0] == {"A.kt:3"}, "")
    check("G2 ★對照★ 編不過、逾時 → 停組;survived → 不停組",
          flush("killed", comp=True)[0] == {"A.kt:3"} and flush("timed_out_weak")[0] == {"A.kt:3"} and flush("survived")[0] == set(), "")
    rows0 = []
    hk0 = m._KillHooks(m._CHOICE_STOP_ON, rows0.append, None, [{"verdict": "killed", "group": "A.kt:3", "_rid": "r", "invariant": "A.kt:3|t", "test": "t",
                                                                 "platform": "app"}], [], False)
    try:
        hk0.flush()
        err0 = ""
    except Exception as e:
        err0 = f"{type(e).__name__}: {e}"
    check("G2 標記清單是空的(還沒進任何一組就交列)→ 走程式自己的預設標記:照交一列、沒有 module 鍵、不丟例外",
          err0 == "" and len(rows0) == 1 and "module" not in rows0[0] and rows0[0]["weak"] is False, f"{err0} {rows0}")
    # 代碼審 選擇點與人裁依模組換指令 r1(測試甲席 cj1):上面每個案例的標記 module 都是 None,「交列時蓋上當前那一組的 module」沒有正向案例
    # (flush 永遠不帶 module 也全綠)。當前那一組 = 標記清單的最後一項
    res1 = {"verdict": "killed", "group": "A.kt:3", "_rid": "r", "invariant": "A.kt:3|t", "test": "t", "platform": "app"}

    def flush_marks(*mods):
        rows = []
        m._KillHooks(m._CHOICE_STOP_ON, rows.append, None, [dict(res1)], [{"ws": False, "flaky": False, "module": x} for x in mods], False).flush()
        return rows
    rows1 = flush_marks(None, "core/money")
    check("G2 當前那一組的標記 module 是 core/money(前一組是 None)→ 交出的那一列帶 module core/money", len(rows1) == 1 and rows1[0].get("module") == "core/money",
          str(rows1))
    rows2 = flush_marks("core/money", None)
    check("G2 ★對照★ 前一組的標記帶 module、當前那一組是 None → 交出的那一列沒有 module 鍵(取當前那一組,不是任何一組有就帶)",
          len(rows2) == 1 and "module" not in rows2[0], str(rows2))

    def row(v, **k):
        return dict({"verdict": v, "weak": False, "compile_error": False, "weak_why": [], "detail": "", "fail_excerpt": ""}, **k)
    a, b = ("app", "alphaCase"), ("app", "bravoCase")
    got = m._choice_kill_judge([a, b], {a: row("survived", weak=True, weak_why=["修改時間沒錯開(可能吃到舊的編譯快取)"]), b: row("survived")})
    check("G2 帶弱證據的 survived → no_result、原因寫 survived 與弱證據理由", got[0] == "no_result" and got[2].startswith("survived(修改時間沒錯開"), str(got))
    got = m._choice_kill_judge([a, b], {a: row("survived"), b: row("survived")})
    check("G2 ★對照★ 兩支都是沒有弱證據的 survived → survived", got[0] == "survived", str(got))
    got = m._choice_kill_judge([a, b], {a: row("killed", weak=True, weak_why=["平台標了 flaky"]), b: row("killed")})
    check("G2 弱 killed 在前、下一支強 killed → killed by 第二支(停組修好後拿得到這個結果)", got[0] == "killed" and got[1] == b, str(got))


def t_choice_kill_rerun_rules():
    """[代碼審 code-改動選擇點 r1 G3 g1 c22 r4] 重跑:守的測試雜湊含測試檔內容(原地補強測試、名字不變也會重跑);no_result 一律重跑;
    查物件編號共用 choice-kill 的總時限(時限用完的那幾支只算名字、回報沒查完)。判準來源:席位輸入(補強既有測試、修好環境後重跑)與
    推送閘處置提示「補測試後重跑」「修好後重跑」。翻紅釘:雜湊只看名字 → 「補強內容後重跑」紅;no_result 也帶過去 → 「no_result 重跑」紅;
    不吃時限 → 「時限用完」紅。"""
    m = _load_lumos_inproc()
    # 合成行與事件帶同一個 new_sha(代表沒換挑法;Projects/選擇點挑法易混淆寫法優先_計劃:存活要帳上壞法跟這次挑到的相同才沿用)
    x = {"file": _CHOICE_MAIN, "fp": "f" * 16, "line": 5, "status": "mutant", "mutant": {"identity": {"new_sha": "n" * 16}}}
    key = (x["file"], x["fp"])

    def pick(verdict, sha):
        todo, carried, _done, _nu = m._choice_kill_pick({"lines": [x]}, {key: [{"verdict": verdict, "tests_sha": "S1", "new_sha": "n" * 16}]},
                                                        set(), set(), sha, None)
        return [y["line"] for y in todo], carried
    check("G3 no_result、守的測試沒變 → 照樣重跑(不帶過去)", pick("no_result", "S1") == ([5], {}), str(pick("no_result", "S1")))
    check("G3 ★對照★ survived、守的測試沒變 → 帶過去不重跑", pick("survived", "S1") == ([], {key: "survived"}), str(pick("survived", "S1")))
    check("G3 ★對照★ survived、守的測試變了 → 重跑", pick("survived", "S2") == ([5], {}), "")
    t = [{"plat": "kotlin-junit", "name": "alphaCase"}]
    check("G3 守的測試雜湊:同名測試、所在檔物件編號不同 → 雜湊不同",
          m._choice_tests_sha(t, [["kotlin-junit", "alphaCase", "b1"]]) != m._choice_tests_sha(t, [["kotlin-junit", "alphaCase", "b2"]]))
    # r2 H1 改:查不到不再只算名字,記「?」、雜湊尾端帶標記(_choice_kill_pick 一律重跑;t_choice_kill_test_files_in_test_paths 守)
    check("G3 r2 查不到物件編號(?)→ 雜湊帶不明標記", m._choice_tests_sha(t, [["kotlin-junit", "alphaCase", "?"]]).endswith("?"))
    root, fake = _ck_repo(1, {"alphaCase": {}, "bravoCase": {}})
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckrr-"))
    tt2 = [{"plat": "kotlin-junit", "name": "alphaCase"}, {"plat": "kotlin-junit", "name": "bravoCase"}]
    plats = {"kotlin-junit": {"root": Path(root), "profile": {"exts": {".kt"}}}}
    try:
        import time as _t
        calls, real_git = [], m._lens_git
        m._lens_git = lambda *a, **k: calls.append(a) or real_git(*a, **k)
        try:
            got, complete = m._choice_test_blobs(root, "HEAD", tt2, plats, deadline=_t.monotonic() - 1)
        finally:
            m._lens_git = real_git
        check("G3 r4 時限已用完 → 一次 git 都不跑、記不明標記、回報沒查完", complete is False and all(b == "?" for _p, _n, b in got) and not calls,
              f"{got} {calls}")
        got, complete = m._choice_test_blobs(root, "HEAD", tt2[:1], plats, deadline=_t.monotonic() + 30)
        check("G3 ★對照★ 時限內 → 查到測試檔的物件編號", complete is True and len(got[0][2]) == 40, str(got))
        log = tmp / "run.log"
        r = _ck_run(root, fake)
        check("G3 前置:兩支都綠 → survived、rc 1", r.returncode == 1, f"rc={r.returncode} {r.stderr[-300:]}")
        vt = Path(root) / "app/src/test/java/x/VmTest.kt"
        vt.write_text(_CK_KT_TEST.replace("@@EXTRA@@", "    // 補強:多驗一個邊界(測試名不變)\n"), encoding="utf-8")
        subprocess.run(["git", "add", str(vt)], cwd=root, capture_output=True)
        subprocess.run(["git", "commit", "-qm", "補強既有測試"], cwd=root, capture_output=True)
        r = _ck_run(root, fake, runlog=log)
        ran = sorted({x2[1] for x2 in _ck_log(log) if x2[1] != "base"})
        check("G3 原地補強既有測試(名字不變、內容變了)再跑 → 存活那行重跑", ran == ["1"], f"{ran} {r.stdout[-400:]}")
        log.unlink(missing_ok=True)
        r = _ck_run(root, fake, runlog=log)
        ran = sorted({x2[1] for x2 in _ck_log(log) if x2[1] != "base"})
        check("G3 ★對照★ 測試沒再變 → 不重跑", ran == [], f"{ran}")
        _ck_cleanup(root, fake)
        root, fake = _ck_repo(1, {"alphaCase": {"compile": [1]}, "bravoCase": {}})
        _ck_run(root, fake)
        log.unlink(missing_ok=True)
        r = _ck_run(root, fake, runlog=log)
        ran = sorted({x2[1] for x2 in _ck_log(log) if x2[1] != "base"})
        check("G3 上次 no_result(壞法編不過)、守的測試沒變再跑 → 照樣重跑", ran == ["1"], f"{ran} {r.stdout[-300:]}")
    finally:
        _ck_cleanup(root, fake, tmp)


def t_choice_points_str_concat_chain():
    """[代碼審 code-改動選擇點 r1 G4 g3 c13 b13] 字串串接:整條 + 鏈任一頂層運算元是字串字面值或字串樣板,鏈上每個 + 都排除(論文 3.2.1 事前擋
    編不過的壞法)。輸入照席位:`name + ": " + id`、`f1 + id + "/"`、`prefix + ": " + name`(另加字串樣板)→ 那一行沒有壞法;
    `a + b + c` 照常可挑;括號隔開的 `(a + b)` 不算同一條鏈。翻紅釘:只看直接運算元 → 前三條紅;括號也連成鏈 → `(a + b)` 那條紅。"""
    m, tables = _choice_tables_ip()
    aor = _choice_only(tables, cats=("AOR",))

    def chain(expr, parts):
        """左結合的 + 鏈:parts 是頂層運算元;回假命中(每個 + 節點的 A 是左邊整段、B 是右邊那個運算元)。"""
        src = _choice_wrap(f"        val s = {expr}\n")
        hits, left = [], parts[0]
        for p in parts[1:]:
            node = f"{left} + {p}"
            hits.append(_choice_hit(src, "C-11", node, mv={"A": left, "B": p}))
            left = node
        return src, hits
    for label, expr, parts in (("name + \": \" + id", 'name + ": " + id', ["name", '": "', "id"]),
                               ("f1 + id + \"/\"", 'f1 + id + "/"', ["f1", "id", '"/"']),
                               ("prefix + \": \" + name", 'prefix + ": " + name', ["prefix", '": "', "name"]),
                               ("a + \"${b}\" + c(樣板)", 'a + "${b}" + c', ["a", '"${b}"', "c"])):
        src, hits = chain(expr, parts)
        got = m._choice_file_points(_CHOICE_MAIN, src, [5], {"choice": hits, "arid": [], "error": []}, aor)
        check(f"G4 `{label}` → 鏈上每個 + 都排除、那一行沒有壞法", len(got) == 1 and got[0]["mutant"] is None and got[0]["status"] == "none", str(got)[:300])
    src, hits = chain("a + b + c", ["a", "b", "c"])
    got = m._choice_file_points(_CHOICE_MAIN, src, [5], {"choice": hits, "arid": [], "error": []}, aor)
    check("G4 ★對照★ `a + b + c`(沒有字串)→ 照常可挑", got and got[0]["mutant"] is not None, str(got)[:300])
    src = _choice_wrap('        val s = "id=" + id + ", total=" + (a + b)\n')
    n1, n2 = '"id=" + id', '"id=" + id + ", total="'
    n3 = n2 + " + (a + b)"
    hits = [_choice_hit(src, "C-11", n1, mv={"A": '"id="', "B": "id"}), _choice_hit(src, "C-11", n2, mv={"A": n1, "B": '", total="'}),
            _choice_hit(src, "C-11", n3, mv={"A": n2, "B": "(a + b)"}), _choice_hit(src, "C-11", "a + b", mv={"A": "a", "B": "b"})]
    real_at = src.encode("utf-8").index(b"+ id +") + 2
    check("★前置★ 假命中照真實位置:`\"id=\" + id` 的 B 是加號右邊的 id,不是字串裡的 id", hits[0]["mv"]["B"][:2] == (real_at, real_at + 2), (hits[0]["mv"], real_at))
    got = m._choice_file_points(_CHOICE_MAIN, src, [5], {"choice": hits, "arid": [], "error": []}, aor)
    inner = src.encode("utf-8").index(b"a + b")
    mut = (got or [{}])[0].get("mutant") or {}
    check("G4 括號隔開的 `(a + b)` 不算同一條鏈 → 挑到它", mut and all(inner <= s0 <= inner + 5 for s0, _e, _r in mut["edits"]), str(mut)[:300])
    sg = _ktpack_sg()
    if not sg:
        print("  (本機沒有 ast-grep,只跑了假命中那半)")
        return
    for expr in ('name + ": " + id', 'f1 + id + "/"', 'prefix + ": " + name'):
        res, _r = _choice_real({_CHOICE_MAIN: _choice_wrap("        go()\n")}, {_CHOICE_MAIN: _choice_wrap(f"        val s = {expr}\n")}, tables=aor)
        check(f"G4 真 ast-grep `{expr}` → 沒有壞法", all(y["mutant"] is None for y in res["lines"]), str(res["lines"])[:300])


def t_choice_scan_per_file():
    """[代碼審 code-改動選擇點 r1 G5 r1 b12 c14 r2] 按檔分開掃:一支檔算不出來只標那支,其他檔照判(choice-points 照列、rc 3;推送前其他檔照擋、
    那支擋「沒查成·單一檔」);C-18 規則不把外層陳述清單塞進每個命中(1500 條呼叫的函式不再讓輸出超過上限);乾節點與 ERROR 比對只對改到行的命中做、
    用排序區間判(大檔不是平方時間)。判準來源:資源席與邊界席的輸入(1500 條呼叫、4000 行 ERROR)與席位寫的預期(只有那一支檔略過)。
    翻紅釘:整批一次掃 → 「好的那支照列」與推送「照擋」紅;C-18 改回 inside statements → 真 ast-grep 1500 條那條紅;區間判法寫錯 → 對照暴力法那條紅。"""
    import random as _rnd
    m, tables = _choice_tables_ip()
    good_src = _choice_wrap("        if (count > limit) save(count)\n")
    good_hits = [_choice_hit(good_src, "C-1", "count > limit", mv={"A": "count", "B": "limit"})]
    other = "app/src/main/java/x/Bad.kt"
    bad_src = _choice_wrap("        if (x > 1) go()\n")
    fake = _choice_fake_sg({good_src: good_hits}, bad=[bad_src])
    root = _sit_repo({_CHOICE_MAIN: _choice_wrap("        go()\n"), other: _choice_wrap("        go()\n")}, {_CHOICE_MAIN: good_src, other: bad_src})
    try:
        r = _choice_cli(root, path=fake)
        check("G5 一支檔算不出來 → choice-points rc 3、說哪支沒檢查到", r.returncode == 3 and other in r.stdout and "沒檢查到" in r.stderr,
              f"rc={r.returncode}\n{r.stdout[-500:]}\n{r.stderr[-300:]}")
        check("G5 其他檔照列(好的那支那一行有壞法)", f"{_CHOICE_MAIN}:5" in r.stdout and "有壞法的行 1" in r.stdout, r.stdout[-500:])
    finally:
        _ck_cleanup(root, fake)
    # 推送前那一道:算不出來的那支點名、擋;其他檔照常判
    root, fake = _ckp_repo_src(good_src, good_hits, n_extra_files={other: (bad_src, [])})
    _ck_cleanup(fake)
    fake = _choice_fake_sg({good_src: good_hits}, bad=[bad_src])
    try:
        _ckp_commit(root, [])
        r = _ckp_push(root, fake)
        check("G5 推送:好的那支沒紀錄 → 照擋缺紀錄", r.returncode == 1 and _ckp_block_lines(r.stdout, "缺紀錄") == 1, f"rc={r.returncode}\n{r.stdout[-800:]}")
        why = [x["reason"] for x in _ck_gov(root, kind="blocked")[-1]["reasons"]]
        check("G5 推送:算不出來的那支 → 點名、擋沒查成·單一檔", "沒查成·單一檔" in r.stdout and other in r.stdout and why == ["缺紀錄", "沒查成·單一檔"], f"{why} {r.stdout[-800:]}")
    finally:
        _ck_cleanup(root, fake)
    # 排序區間判法 vs 暴力法(隨機區間)
    rnd = _rnd.Random(7)
    ok = True
    for _ in range(300):
        ivs = [(a, a + rnd.randint(0, 30)) for a in (rnd.randint(0, 200) for _i in range(rnd.randint(0, 8)))]
        cover = m._choice_iv_cover(ivs)
        s0 = rnd.randint(0, 220)
        e0 = s0 + rnd.randint(0, 20)
        ok = ok and cover(s0, e0) == any(a <= s0 and e0 <= z for a, z in ivs)
        lines = [(a, a + rnd.randint(0, 3)) for a in (rnd.randint(1, 60) for _i in range(rnd.randint(0, 6)))]
        hit = m._choice_err_cover([(a * 10, z * 10 + 1) for a, z in lines], lambda off: off // 10)
        l1 = rnd.randint(1, 60)
        l2 = l1 + rnd.randint(0, 3)
        ok = ok and hit(l1, l2) == any(a <= l2 and z >= l1 for a, z in lines)
    check("G5 乾節點(包含)與 ERROR(行範圍交集)的區間判法 = 暴力法(300 組隨機)", ok, "")
    body = "".join(f"        val y{i} = é{i} > 上限\n" for i in range(4000))
    src = _choice_wrap(body)
    b = src.encode("utf-8")
    hits, err, pos = [], [], 0
    for i in range(4000):
        node = f"é{i} > 上限".encode("utf-8")
        pos = b.index(node, pos)
        ln = b.count(b"\n", 0, pos) + 1
        hits.append({"rule": "C-1", "s": pos, "e": pos + len(node), "line": ln, "end_line": ln,
                     "mv": {"A": (pos, pos + len(f"é{i}".encode()), f"é{i}"), "B": (pos + len(node) - len("上限".encode()), pos + len(node), "上限")}})
        err.append((pos + len(f"é{i} ".encode()), pos + len(node)))
        pos += len(node)
    t0 = _cpu_now()
    got = m._choice_file_points(_CHOICE_MAIN, src, [5, 6], {"choice": hits, "arid": [(0, 1)] * 2000, "error": err}, tables)
    secs = _cpu_now() - t0
    check(f"G5 4000 行每行一個 ERROR、改 2 行 → 只看改到的兩行、5 秒內({secs:.2f} 秒;席位量到修補前 21 秒)", secs < 5 and got == [], f"{secs:.2f} {got}"[:200])
    sg = _ktpack_sg()
    if not sg:
        print("  (本機沒有 ast-grep,只跑了假 ast-grep 那半)")
        return
    big = _choice_wrap("".join(f"        reg.add(Item({i}, \"name_{i}\"))\n" for i in range(1500)))
    small = _choice_wrap("        if (a > b) go()\n")
    rr = Path(tempfile.mkdtemp(prefix="gctl-ckbig-"))
    try:
        scan, _v, bad = m._choice_scan(rr, {"Big.kt": big, "Real.kt": small}, 120)
        n18 = sum(1 for h in scan.get("Big.kt", {}).get("choice", []) if h["rule"] == "C-18")
        check("G5 真 ast-grep:1500 條呼叫的函式加一支小檔 → 兩支都算得出來、C-18 命中 1500(輸出不再是命中數乘函式大小)",
              not bad and n18 == 1500 and scan.get("Real.kt", {}).get("choice"), f"bad={bad} n18={n18}")
    finally:
        _ck_cleanup(rr)


def t_choice_points_pick_order():
    """[代碼審 code-改動選擇點 r1 G6 c11 c12] 論文 4.1 的挑法(〈用詞〉一行一個壞法 ①到⑤):不同行指紋挑到不同類別(類別用行指紋當種子洗牌);
    同類別的節點由左到右、同欄外層優先;節點被型別前提排除就換下一個節點(不是換類別)。輸入照正確性席:40 行 `if (a<i> > b && c || d + 1 > e)`、
    `if (a > b && c < d)` 只留 ROR、`"id=" + id + ", total=" + (a + b)` 只留 AOR。翻紅釘:種子改常數或拿掉洗牌 → 「至少 3 類」紅;
    排序改右到左 → 「挑左邊」紅;外層優先改內層優先 → 「外層」紅;排除後 continue 改 break → 「換下一個節點」紅。"""
    m, tables = _choice_tables_ip()
    body = "".join(f"        if (a{i} > b && c || d + 1 > e) go()\n" for i in range(40))
    src = _choice_wrap(body)
    hits = []
    for i in range(40):
        hits += [_choice_hit(src, "C-1", f"a{i} > b", mv={"A": f"a{i}", "B": "b"}),
                 _choice_hit(src, "C-9", f"a{i} > b && c", mv={"A": f"a{i} > b", "B": "c"}),
                 _choice_hit(src, "C-11", "d + 1", occ=i, mv={"A": "d", "B": "1"})]
    got = m._choice_file_points(_CHOICE_MAIN, src, list(range(5, 45)), {"choice": hits, "arid": [], "error": []}, tables)
    cats = {x["mutant"]["category"] for x in got if x["mutant"]}
    check("G6 40 行只差變數名(指紋不同)→ 挑到的類別至少 3 種(ROR、LCR、AOR 都出現)", cats == {"ROR", "LCR", "AOR"}, str(sorted(cats)))
    src = _choice_wrap("        if (a > b && c < d) go()\n")
    hits = [_choice_hit(src, "C-1", "a > b", mv={"A": "a", "B": "b"}), _choice_hit(src, "C-2", "c < d", mv={"A": "c", "B": "d"})]
    got = m._choice_file_points(_CHOICE_MAIN, src, [5], {"choice": hits, "arid": [], "error": []}, _choice_only(tables, cats=("ROR",)))
    left = src.encode("utf-8").index(b"a > b")
    mut = (got or [{}])[0].get("mutant") or {}
    check("G6 同類別兩個節點 → 由左到右挑 `a > b`", mut and min(s0 for s0, _e, _r in mut["edits"]) < left + 5, str(mut)[:300])
    src = _choice_wrap("        foo().bar()\n        go()\n")
    hits = [_choice_hit(src, "C-18", "foo().bar()"), _choice_hit(src, "C-18", "foo()")]
    got = m._choice_file_points(_CHOICE_MAIN, src, [5], {"choice": hits, "arid": [], "error": []}, _choice_only(tables, ids=("C-18",)))
    mut = (got or [{}])[0].get("mutant") or {}
    s_out = src.encode("utf-8").index(b"foo().bar()")
    check("G6 同欄兩個節點(同一個開頭)→ 外層優先(刪掉整個 foo().bar())", mut and mut["edits"] == [(s_out, s_out + len("foo().bar()"), b"")], str(mut)[:300])
    src = _choice_wrap('        val s = "id=" + id + ", total=" + (a + b)\n')
    n1, n2 = '"id=" + id', '"id=" + id + ", total="'
    hits = [_choice_hit(src, "C-11", n1, mv={"A": '"id="', "B": "id"}), _choice_hit(src, "C-11", n2, mv={"A": n1, "B": '", total="'}),
            _choice_hit(src, "C-11", n2 + " + (a + b)", mv={"A": n2, "B": "(a + b)"}), _choice_hit(src, "C-11", "a + b", mv={"A": "a", "B": "b"})]
    got = m._choice_file_points(_CHOICE_MAIN, src, [5], {"choice": hits, "arid": [], "error": []}, _choice_only(tables, cats=("AOR",)))
    check("G6 前面的節點被型別前提排除 → 換下一個節點(挑到 (a + b)),不是整行沒有壞法", got and got[0]["mutant"] is not None, str(got)[:300])


def t_choice_guard_kill_new_params():
    """[代碼審 code-改動選擇點 r1 G6 k4] cmd_guard_kill 新的選用參數:不傳時同一組兩條配方都照跑(沒有略過列、輸出不多「略過」),
    傳 stop_group_on 時第二條記略過、略過列不算進 rc 與「全部 killed」的配方數。判準來源:計劃〈範圍〉2「都不傳時行為不變」「略過列不算進 rc」。
    翻紅釘:預設就停組 → 「不傳時兩條都跑」紅;略過算進 verdicts → 「1 配方」紅。"""
    import contextlib
    import io
    root, fake = _ck_repo(1, {"alphaCase": {"kill": [1]}, "bravoCase": {"kill": [1]}})
    m = _load_lumos_inproc()
    o_env, o_cwd = dict(_os_mod.environ), _os_mod.getcwd()
    _os_mod.environ.update(_ck_env(fake))
    _os_mod.chdir(root)
    old = "        val k1 = a1 === b1"
    rec = [{"invariant": f"g|{t}", "test": t, "file": _CHOICE_MAIN, "old": old, "new": old.replace("===", "!=="), "group": "g"} for t in ("alphaCase", "bravoCase")]
    try:
        res = {}
        seen = []
        for label, kw in (("default", {}), ("stop", {"stop_group_on": frozenset({"killed"}), "on_row": lambda _r: None}),
                          ("merge_none", {"merge": None}), ("merge_none_row", {"merge": None, "stop_group_on": frozenset({"killed"}), "on_row": seen.append}),
                          ("json", {"merge": None, "as_json": True})):
            out, buf = {}, io.StringIO()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
                rc = m.cmd_guard_kill(m.Env(Path(root) / _KSP_V), "Projects/選擇_計劃", recipes_override=[dict(r) for r in rec], result_out=out, **kw)
            res[label] = (rc, [r["verdict"] for r in out.get("rows", [])], buf.getvalue())
    finally:
        _os_mod.chdir(o_cwd)
        _os_mod.environ.clear()
        _os_mod.environ.update(o_env)
        _ck_cleanup(root, fake)
    rc, vs, txt = res["default"]
    check("G6 不傳新參數 → 同一組兩條都跑(killed、killed)、沒有略過列、rc 0", rc == 0 and vs == ["killed", "killed"] and "skipped" not in txt
          and "全部 killed(2 配方)" in txt, f"rc={rc} {vs}\n{txt[-300:]}")
    rc, vs, txt = res["stop"]
    check("G6 傳 stop_group_on → 第二條略過;略過列不算進 rc 與配方數(全部 killed(1 配方)、rc 0)", rc == 0 and vs == ["killed", "skipped"]
          and "全部 killed(1 配方)" in txt, f"rc={rc} {vs}\n{txt[-300:]}")
    # [選擇點變異加速 S12] merge 不傳(None)時行為與輸出跟現在相同;結果列、--json、on_row 交出的列都沒有 judged
    def body(t):   # 第一次跑寫了殺傷力帳本,之後幾次多一行「repo 有未提交變更」提醒;比對時去掉那一行
        return [ln for ln in t.splitlines() if not ln.startswith("⚠")]
    check("S12 merge=None → rc、判定、輸出跟不傳逐字相同", res["merge_none"][:2] == res["default"][:2]
          and body(res["merge_none"][2]) == body(res["default"][2]), f"{res['merge_none']}\n{res['default']}")
    check("S12 merge=None 傳 on_row → 列裡沒有 judged", seen and all("judged" not in r for r in seen), str(seen)[:300])
    import json as _j
    js = [ln for ln in res["json"][2].splitlines() if ln.startswith("{")]
    rows = _j.loads(js[0])["results"] if js else []
    check("S12 --json 純度照舊、結果列沒有 judged", len(js) == 1 and rows and all("judged" not in r for r in rows), res["json"][2][-300:])


def t_choice_unique_overlapping():
    """[代碼審 code-改動選擇點 r1 G7 b11] 唯一判定算重疊的出現:5 行完全相同時,選擇點每一行的 old 在檔裡恰好一次、套上去改到的是宣稱那一行;
    同族 guard kill 原地數(old 命中 2 次 → drifted)、配方判讀(_kill_judge_file 原文出現 2 次)、人裁 --old(現在 2 次)都照重疊算。
    判準來源:邊界席重現(第 8、9 行宣稱的壞法實際改第 7 行)與 Python 文件 str.count 只算不重疊。翻紅釘:任一處改回 str.count → 那一條紅。"""
    import contextlib
    import io
    m, tables = _choice_tables_ip()
    check("G7 _count_overlapping:'x\\nx\\nx' 裡 'x\\nx' 出現 2 次(str.count 是 1)", m._count_overlapping("x\nx\nx", "x\nx") == 2 and "x\nx\nx".count("x\nx") == 1)
    check("G7 _count_overlapping:stop=2 數到 2 就停;空字串照 str.count", m._count_overlapping("aaaa", "a", stop=2) == 2 and m._count_overlapping("ab", "") == 3)
    src = _choice_wrap("".join("        save(count)\n" for _i in range(5)))
    hits = [_choice_hit(src, "C-18", "save(count)", occ=i) for i in range(5)]
    got = m._choice_file_points(_CHOICE_MAIN, src, [5, 6, 7, 8, 9], {"choice": hits, "arid": [], "error": []}, _choice_only(tables, ids=("C-18",)))
    bad = []
    for x in got:
        ident = (x["mutant"] or {}).get("identity")
        if ident is None:
            continue
        occ = [i for i in range(len(src)) if src.startswith(ident["old"], i)]
        after = src.replace(ident["old"], ident["new"], 1).split("\n")
        changed = [i + 1 for i, (a, b) in enumerate(zip(src.split("\n"), after + [""] * 9)) if a != b]
        if len(occ) != 1 or (changed and changed[0] > x["line"]) or (len(after) == len(src.split("\n")) and x["line"] not in changed):
            bad.append((x["line"], len(occ), changed[:3]))
    check("G7 5 行相同:每一行的 old 在檔裡恰好一次(含重疊)", got and not bad, str(bad))
    check("G7 5 行相同:中間第 7 行帶到 5 行才唯一(3 行一組重疊出現 3 次)", any(x["line"] == 7 and (x["mutant"]["identity"] or {}).get("old", "").count("\n") == 4
                                                                    for x in got if x["mutant"]), str([(x["line"], x["status"]) for x in got]))
    root, fake = _ck_repo(1, {"alphaCase": {"kill": [1]}}, extra={"app/src/main/java/x/Dup.kt": "a\na\na\n"})
    o_env, o_cwd = dict(_os_mod.environ), _os_mod.getcwd()
    _os_mod.environ.update(_ck_env(fake))
    _os_mod.chdir(root)
    out = {}
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            m.cmd_guard_kill(m.Env(Path(root) / _KSP_V), "Projects/選擇_計劃", result_out=out,
                             recipes_override=[{"invariant": "g|alphaCase", "test": "alphaCase", "file": "app/src/main/java/x/Dup.kt", "old": "a\na", "new": "b\na"}])
    finally:
        _os_mod.chdir(o_cwd)
        _os_mod.environ.clear()
        _os_mod.environ.update(o_env)
    rows = out.get("rows") or [{}]
    check("G7 guard kill 原地數:old 重疊出現 2 次 → drifted「命中 2 次」", rows[0].get("verdict") == "drifted" and "命中 2 次" in rows[0].get("detail", ""), str(rows)[:300])
    jr = m._kill_recipe_judge(m._kill_check_ctx(root), {"invariant": "g|alphaCase", "test": "alphaCase", "file": "app/src/main/java/x/Dup.kt",
                                                       "old": "a\na", "new": "b\na"})
    check("G7 配方判讀 _kill_judge_file:原文重疊出現 2 次 → hits、count 2", jr.get("status") == "hits" and jr.get("count") == 2, str(jr))
    _ck_cleanup(root, fake)
    saved = m._kt_sit_read_many
    m._kt_sit_read_many = lambda *_a, **_k: {"app/A.kt": "a\na\na\n"}
    try:
        why = m._situation_rule_recipe_problem("/nonexistent", {"file": "app/A.kt", "start": 1, "end": 3}, "D-5", "app/A.kt", "a\na", "b\na", "d" * 40)
    finally:
        m._kt_sit_read_many = saved
    check("G7 人裁 --old:重疊出現 2 次 → 要恰好一次(現在 2 次)", why is not None and "現在 2 次" in why, str(why))


def t_choice_kill_same_name_two_platforms():
    """[代碼審 code-改動選擇點 r1 G8 b22] 兩個平台各有一支同名測試時,配方結果對回要帶平台(配方身分不含平台會撞號)。輸入照邊界席:
    app:sameName 與 lib:sameName 守同一個壞法。預期:app 殺掉 → killed by app:sameName;兩支都綠 → survived(不是缺結果)。
    翻紅釘:對回只用配方身分 → 兩條都紅(殺掉記到 lib、存活變缺結果)。"""
    import contextlib
    import io
    import types
    m = _load_lumos_inproc()
    loc = f"{_CHOICE_MAIN}:5"
    ident = {"file": _CHOICE_MAIN, "fp": "f" * 16, "row": "C-7", "old": "o", "new": "n", "new_sha": "a" * 16}
    tests = [{"plat": p, "name": "sameName", "ref": f"{p}:sameName", "clauses": [f"Projects/選擇_計劃#S{i}"], "plans": ["Projects/選擇_計劃.md"],
              "keys": [("Projects/選擇_計劃.md", i)]} for i, p in ((1, "app"), (2, "lib"))]
    guard = {"tests": tests, "live": ["Projects/選擇_計劃.md"]}

    def go(verdicts):
        kr = m._ChoiceKillRun(types.SimpleNamespace(find=lambda _n: "Projects/選擇_計劃.md"), Path("/nonexistent"), "d" * 40, guard, {}, "s" * 16, 60)
        kr.out = io.StringIO()
        x = {"file": _CHOICE_MAIN, "line": 5, "fp": "f" * 16, "mutant": {"row": "C-7", "identity": ident}}
        kr.plan_of[loc] = {"x": x, "order": [("app", "sameName"), ("lib", "sameName")], "tests": {(t["plat"], t["name"]): t for t in tests},
                           "rows": {}, "done": False}
        kr.recipes = [{"invariant": f"{loc}|sameName", "test": "sameName", "platform": p, "file": _CHOICE_MAIN, "old": "o", "new": "n", "group": loc}
                      for p in ("app", "lib")]
        got = []

        def fake_gk(env, node, recipes_override=None, on_row=None, **_kw):
            for r in recipes_override:
                on_row({"recipe_id": m._kill_recipe_id("Projects/選擇_計劃.md", r), "platform": r["platform"], "group": r["group"],
                        "verdict": verdicts[r["platform"]], "weak": False, "weak_why": [], "detail": "", "compile_error": False, "fail_excerpt": ""})
            return 0
        saved = (m.cmd_guard_kill, m._choice_record)
        m.cmd_guard_kill, m._choice_record = fake_gk, (lambda _rr, _h, extra: got.append(extra) or True)
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                kr.run()
        finally:
            m.cmd_guard_kill, m._choice_record = saved
        return got
    got = go({"app": "killed", "lib": "survived"})
    check("G8 app:sameName 殺掉、lib 那支綠 → killed by app:sameName", got and got[0]["verdict"] == "killed" and got[0]["killing_test"] == "app:sameName", str(got)[:300])
    got = go({"app": "survived", "lib": "survived"})
    check("G8 兩個平台的同名測試都綠 → survived(不是缺結果)", got and got[0]["verdict"] == "survived", str(got)[:300])


def t_choice_range_mainline_slash_remote():
    """[代碼審 code-改動選擇點 r1 G9 a1] choice-points 沒給 --diff 時的「目前分支就是主線」走共用的 _note_reread_mainline_names:遠端名帶斜線
    (my/fork)、遠端 HEAD 指到 trunk、目前在 trunk → 認得是主線、rc 2 原因。判準來源:架構對齊席重現。翻紅釘:自己切 symbolic-ref → 認不出 trunk 那條紅。"""
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckml-"))
    try:
        bare, work = tmp / "remote.git", tmp / "w"
        work.mkdir()

        def g(cwd, *a):
            return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True)
        g(tmp, "init", "-q", "--bare", "-b", "trunk", str(bare))
        for a in (("init", "-q", "-b", "trunk"), ("config", "user.email", "t@t.t"), ("config", "user.name", "t")):
            g(work, *a)
        (work / "a.txt").write_text("x\n", encoding="utf-8")
        g(work, "add", "-A")
        g(work, "commit", "-qm", "init")
        g(work, "remote", "add", "my/fork", str(bare))
        g(work, "push", "-q", "my/fork", "trunk")
        g(work, "remote", "set-head", "my/fork", "trunk")
        (work / "a.txt").write_text("y\n", encoding="utf-8")
        g(work, "commit", "-qam", "trunk 上多一個提交")
        check("G9 前置:遠端 my/fork 的 HEAD 指到 trunk", g(work, "symbolic-ref", "refs/remotes/my/fork/HEAD").stdout.strip() == "refs/remotes/my/fork/trunk")
        rng, _sha, why = m._choice_range(work, None, None)
        check("G9 遠端名帶斜線、目前在遠端 HEAD 指的 trunk → 認得是主線(rc 2 原因)", rng is None and why and "就是主線" in why, f"{rng} {why}")
        g(work, "checkout", "-q", "-b", "feat")
        (work / "b.txt").write_text("z\n", encoding="utf-8")
        g(work, "add", "-A")
        g(work, "commit", "-qm", "feat")
        rng, _sha, why = m._choice_range(work, None, None)
        check("G9 ★對照★ 功能分支 → 照算範圍", rng is not None and why is None, f"{rng} {why}")
    finally:
        _ck_cleanup(tmp)


def t_choice_docs_ledger_order():
    """[代碼審 code-改動選擇點 r1 G10 k2、G12 k3] 文件與程式對得上:放行檔不在帳本檔清單(通過後提交它會讓代碼審留痕失效),所以計劃與
    lumos-code-loop 手冊都要寫「lint-waive 與 choice-kill 都在 code-loop pass 之前做、通過後只提交治理帳」;計劃不用不存在的名字 stop_group_on_kill。
    判準來源:合約席在暫存 repo 驗到只提交放行檔會讓 _codeloop_record_valid 回假。翻紅釘:文件改回「之後只有帳本提交(…lint-waive 只寫放行檔)」→ 紅;
    放行檔被加進帳本檔清單 → 前置那條紅(那時文件要跟著改)。"""
    m = _load_lumos_inproc()
    rt = Path(GRAPHCTL).resolve().parents[1]
    plan = (rt / "docs" / "lumos-toolchain-knowledge" / "Projects" / "改動選擇點都要有需求守住_計劃.md").read_text(encoding="utf-8")
    skill = _skill_doc_text(rt, "skills/lumos-code-loop/SKILL.md")
    check("G10 前置:放行檔不在帳本檔清單", m._LINT_NEW_WAIVERS_REL not in m._BOOKKEEPING_FILES, str(m._BOOKKEEPING_FILES)[:200])
    for label, text in (("計劃", plan), ("lumos-code-loop 手冊", skill)):
        check(f"G10 {label}:lint-waive 與 choice-kill 在 code-loop pass 之前、通過後只提交治理帳",
              "lint-waive 與 choice-kill 都在 `code-loop pass` 之前做" in text and "通過後只提交治理帳" in text, "")
        check(f"G10 {label}:沒有「之後只剩/只有帳本提交」的舊說法", "之後只剩帳本提交" not in text and "之後只有帳本提交" not in text, "")
    check("G12 計劃不用不存在的名字 stop_group_on_kill", "stop_group_on_kill" not in plan, "")


def t_gov_stats_choice_dedup():
    """[代碼審 code-改動選擇點 r1 G11 c31 g4 g6] gov --stats 選擇點段吃去重列(同一筆寫兩次只算一次);第一次跑殺掉率只算 via run(人裁寫回那筆
    attempt 也是 1);doctor 與 AI 未看過數把選擇點放行分開數。輸入照正確性席([survived, survived, waived, waived] 同 token)與通才席。
    預期:第一次跑殺掉率 0/1、放行 1;放行檔三分。翻紅釘:吃原始列 → 0/2、放行 2;不看 via → 1/2;選擇點混進新增告警 → (2, 1) 那條紅。"""
    import json as _j
    import shutil
    base = {"ts": "2026-11-14T10:00:00", "commit": "c", "gate": "choice-kill", "kind": "choice-kill", "hard": False, "nodes": [], "note": "x"}
    surv = _j.dumps(dict(base, file=_CHOICE_MAIN, fp="s1", row="C-7", verdict="survived", attempt=1, via="run", token="T1"), ensure_ascii=False) + "\n"
    rule = _j.dumps(dict(base, file=_CHOICE_MAIN, fp="p1", row="C-7", verdict="killed", attempt=1, via="situation-rule", killing_test="kotlin-junit:a",
                         token="T2"), ensure_ascii=False) + "\n"
    waive = _j.dumps({"ts": "2026-11-14T10:00:00", "commit": "c", "gate": "lint-new", "kind": "waived", "hard": False, "nodes": [], "note": "放行",
                      "origin": "human", "scope": "choice-kill", "label": "不適用", "file": _CHOICE_MAIN, "fp": "s1", "row": "C-7", "decl": "fun load() {"},
                     ensure_ascii=False) + "\n"
    root, vault = _stats_fixture("gctl-ckdd-", [surv, surv, waive, waive, rule])
    try:
        seg = run(vault, "gov", "--since", "9999", "--stats", expect_rc=0).stdout
        seg = seg[seg.find("改動選擇點"):]
        check("G11 同一筆 survived 寫兩次、加一筆人裁寫回(attempt 1、via situation-rule)→ 第一次跑殺掉率 0/1", "第一次跑殺掉率 0/1" in seg, seg[:600])
        check("G11 同一筆放行寫兩次 → 放行 1", "放行 1(不適用 1)" in seg, seg[:600])
    finally:
        shutil.rmtree(root, ignore_errors=True)
    m = _load_lumos_inproc()
    wv = {"abc": {"origin": "ai"}, "kt-situation:0123456789abcdef": {"origin": "ai"}, "choice:app/A.kt:0123456789abcdef": {"origin": "ai"}}
    lint, sit, choice, *rest = m._lint_waivers_split(wv)      # 後六份是秘密掃描(secret:)、介面契約(contract:)、查不了的檔(choice-file:)、資料庫升級(efmig:)、套件漏洞(vuln:)、C# 起點檢查(api:、probe:),這裡都沒有
    check("G11 放行檔三分:新增告警、情境段、選擇點各一", (list(lint), list(sit), list(choice)) == (["abc"], ["kt-situation:0123456789abcdef"],
                                                                                            ["choice:app/A.kt:0123456789abcdef"]) and rest == [{}, {}, {}, {}, {}, {}], str((lint, sit, choice, rest)))
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckwv-"))
    try:
        (tmp / ".lumos").mkdir()
        (tmp / ".lumos" / "lint-waivers.json").write_text(_j.dumps({"waivers": [dict(it, key=k, acked=False) for k, it in wv.items()]}), encoding="utf-8")
        got = (m._lint_waivers_ai_pending(str(tmp)), m._lint_waivers_ai_pending(str(tmp), situation=True))
        check("G11 AI 未看過數:選擇點放行不算進新增告警(1)也不算進情境段(1)", got == (1, 1), str(got))
    finally:
        _ck_cleanup(tmp)


def t_choice_ledger_write_semantics():
    """[代碼審 code-改動選擇點 r1 G12 a2 g5 r4 a3] 零星:①選擇點這幾處寫帳照 _gate_event_or_warn 的語意(None 是沒有治理帳、不是故障;False 才印
    telemetry-write-failed 與沒記到什麼);②每個壞法那筆的 aborted 清單過 _gate_event_fit(100 支基準不綠時整行 ≤ 4096、記 aborted_truncated);
    ③check.py --catalog-only 認 --sg。判準來源:架構對齊席、通才席(100 支 → 8073 位元組)、計劃 S20 4096。
    翻紅釘:None 當失敗 → ①紅;aborted 不縮 → ②紅;--catalog-only 只看 PATH → ③紅。"""
    import contextlib
    import io
    import json as _j
    m = _load_lumos_inproc()
    root = _sit_repo({"README2.md": "x\n"}, {"README2.md": "y\n"})
    ident = {"file": _CHOICE_MAIN, "fp": "0" * 16, "row": "C-7", "new_sha": "b" * 16}
    saved = m._gate_event
    try:
        for ret, want_ok, want_warn in ((None, True, False), (False, False, True), (True, True, False)):
            m._gate_event = lambda *_a, _r=ret, **_k: _r
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                ok = m._choice_record(root, "d" * 40, m._choice_event_extra(ident, "survived", "", [], [], "t", "", "run", 1, "r"))
            check(f"G12 ①_gate_event 回 {ret} → _choice_record 回 {want_ok}、{'印' if want_warn else '不印'}寫不進去",
                  ok is want_ok and (("telemetry-write-failed" in err.getvalue()) is want_warn) and (("沒記到" in err.getvalue()) is want_warn), err.getvalue())
        got = []
        m._gate_event = lambda *_a, **k: got.append(k) or True
        ex = m._choice_event_extra(ident, "no_result", "", [], ["Projects/選擇_計劃"], "t" * 16, "基準不綠沒跑", "run", 1, "r" * 12,
                                   aborted=[f"someFairlyLongTestMethodNameForTheChoiceKillBaseline{i}" for i in range(100)])
        with contextlib.redirect_stderr(io.StringIO()):
            m._choice_record(root, "d" * 40, ex)
        kw = got[-1]
        ev = m._gate_event_build(root, "choice-kill", "choice-kill", f"選擇點 {_CHOICE_MAIN} C-7 no_result", head_sha="d" * 40, nodes=kw.get("nodes"), extra=kw["extra"])
        size = len((_j.dumps(ev, ensure_ascii=False) + "\n").encode("utf-8"))
        check(f"G12 ②100 支基準不綠:aborted 經 _gate_event_fit 縮到整行 ≤ 4096({size})、記 aborted_truncated",
              size <= 4096 and kw["extra"].get("aborted_truncated") is True and 0 < len(kw["extra"]["aborted"]) < 100, f"{size}")
    finally:
        m._gate_event = saved
        _ck_cleanup(root)
    sg = _ktpack_sg()
    if not sg:
        print("  (本機沒有 ast-grep,③沒驗到)")
        return
    chk = Path(GRAPHCTL).resolve().parents[1] / "configs" / "ast-grep" / "kotlin-android" / "check.py"
    nob = _lwt_nogit_path(tempfile.mkdtemp(prefix="gctl-nosg-"))
    env = dict(_os_mod.environ, PATH=str(nob))
    r = subprocess.run([sys.executable, str(chk), "--catalog-only", "--sg", str(sg)], capture_output=True, text=True, env=env, timeout=300)
    check("G12 ③PATH 沒有 ast-grep、帶 --sg → --catalog-only 照跑選擇點樣本(不印沒檢查到)", "沒檢查到" not in r.stdout and "型錄問題" in r.stdout,
          r.stdout[-400:] + r.stderr[-200:])
    r = subprocess.run([sys.executable, str(chk), "--catalog-only", "--sg"], capture_output=True, text=True, env=env, timeout=120)
    check("G12 ③--sg 後面沒給路徑 → rc 2", r.returncode == 2 and "--sg" in r.stderr, r.stderr[-200:])
