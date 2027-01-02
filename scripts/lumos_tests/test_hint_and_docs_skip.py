# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_hint_and_docs_skip:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821


# ── 九條假告警多的 Kotlin 規則只提示、純文件推送少跑起點檢查(Projects/假告警多的規則改提示與純文件少跑_計劃)──
# 借 test_048_lint_new.py 的 _lng_*、test_094_blind_judge.py 的 _slh_*、test_csharp_starter.py 的 _css_* 造現場。
_HDS_NINE = ("kt-lazy-items-no-key-ext", "kt-lifecycle-collect-without-repeat", "kt-register-without-unregister", "kt-suspend-catch-swallows-cancellation",
             "kt-test-real-time-wait", "kt-test-multiple-schedulers", "kt-viewmodel-test-no-main-rule", "kt-testscope-unused-runtest",
             "kt-lazy-items-no-key")
_HDS_KT = "app/src/main/kotlin/A.kt"


def _hds_linter(helper, rules, driver="ast-grep"):
    """假檢查工具:看到 hit_<編號底線>( 就報那條;driver 是報告裡的工具名。"""
    cmd = _lng_fake_linter(helper, "k.py", [["hit_" + r.replace("-", "_") + "(", r, f"[X-1]{r} 壞在這;改用別的"] for r in rules])
    f = helper / "k.py"
    f.write_text(f.read_text(encoding="utf-8").replace("'Fake'", repr(driver)), encoding="utf-8")
    return cmd


def _hds_repo(rules, driver="ast-grep", vault=False):
    root, git = _lng_repo("gctl-hds-")
    if vault:
        (root / "docs" / "p-knowledge" / "Systems").mkdir(parents=True)
    helper = Path(tempfile.mkdtemp(prefix="gctl-hds-h-"))
    _lng_declare(root, [_hds_linter(helper, rules, driver)], ext="kt")
    (root / _HDS_KT).parent.mkdir(parents=True)
    (root / _HDS_KT).write_text("fun a() {}\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-m", "base")
    return root, git, git("rev-parse", "HEAD").stdout.strip()


def _hds_put(root, git, rules, n=1, commit=True):
    """在那支檔放每條規則 n 處命中;每一處寫法不同,指紋才不同。"""
    (root / _HDS_KT).write_text("fun a() {\n" + "".join(f"    hit_{r.replace('-', '_')}({i})\n" for r in rules for i in range(n)) + "}\n", encoding="utf-8")
    if commit:
        git("add", "-A")
        git("commit", "-m", "改")


def _hds_worktree(m, root):
    """回合結束那條路:它只跑白名單裡的工具、不開 shell,這兩支換掉假工具才跑得起來,其餘走真的。"""
    real = m._lint_wt_allow, m._lint_wt_argv
    try:
        m._lint_wt_allow, m._lint_wt_argv = (lambda cmd: (cmd, None)), (lambda *a: None)
        return m._lint_new_verdict(root, None, worktree=True)
    finally:
        m._lint_wt_allow, m._lint_wt_argv = real


def _hds_cli(root, *args):
    e = {k: v for k, v in os.environ.items() if not k.startswith(("LUMOS_SKIP_", "GIT_"))}
    return _cli_inproc([*args, *(["--repo", str(root)] if args[0] != "gov" else [])], e, root)


def _hds_check(m, root, base):
    """推送前判定那一步 → (擋下的 dict 或 None, 印出來的字)。"""
    import contextlib
    import io
    buf = io.StringIO()
    with contextlib.redirect_stderr(buf), contextlib.redirect_stdout(buf):
        got = m._codeloop_lint_new_step(root, f"{base}..HEAD", "standard")
        m._cl_say_lint_rule_hints(m._codeloop_guard_verdict.last_lint_new, sys.stderr)
    return got, buf.getvalue()


def t_lint_new_hint_rules_not_blocking():
    """[S1] 九條的新命中:推送前與回合結束都不擋、不用放行,印檔、行、規則與判真假的指令;結尾不說沒有新增的告警。
    回合結束那支掛鉤用只給人看的欄位印,同一批只印一次。應抓到的錯:移走之後整個看不到。"""
    m = _lng_module()
    said = m._lint_hint_lines({"rule_hints": [{"file": "app/x\n假的一行.kt", "line": 9, "rule": _HDS_NINE[0], "message": "m\n假的一行", "key": "0" * 16}]})
    check("檔名與訊息裡的換行不能自成一行(整專案命令與推送前)", ":9 [" in "".join(said) and not any("\n" in ln for ln in said), str(said))
    for rid in _HDS_NINE:
        root, git, base = _hds_repo([rid])
        _hds_put(root, git, [rid])
        rc, out = _hds_cli(root, "lint-new", "--diff", f"{base}..HEAD")
        check(f"{rid}:推送前不擋、印檔與行與規則", rc == 0 and f"{_HDS_KT}:2 [{rid}]" in out and "改用別的" in out, f"rc={rc}\n{out}")
        fp = m._lint_new_verdict(root, f"{base}..HEAD")["rule_hints"][0]["key"]
        check(f"{rid}:印判真假的指令,指紋與編號都填好", f"lumos lint-waive {fp} --rule {rid}" in out and "真的:" in out and "假的:" in out, out)
        check(f"{rid}:不說「沒有新增的告警」", "沒有新增的告警" not in out and "沒有會擋的新增告警" in out, out)
        _hds_put(root, git, [rid], n=2, commit=False)
        v = _hds_worktree(m, root)
        check(f"{rid}:回合結束也不擋、有提示", v["blocked"] is False and v["status"] == "clean" and [c["rule"] for c in v["rule_hints"]] == [rid], str((v["status"], v["reason"], v["new"])))
    root, git, base = _hds_repo([_HDS_NINE[0]])
    _hds_put(root, git, [_HDS_NINE[0]], n=25)
    rc, out = _hds_cli(root, "lint-new", "--diff", f"{base}..HEAD")
    check("超過 20 筆:列 20 筆,講另外幾筆與怎麼看全部", out.count(f"[{_HDS_NINE[0]}]") == 20 and "另 5 筆" in out and "--all" in out, out[-600:])
    rc, out = _hds_cli(root, "lint-new", "--diff", f"{base}..HEAD", "--all")
    check("--all 全部列", out.count(f"[{_HDS_NINE[0]}]") == 25, out[-300:])
    rc, out = _hds_cli(root, "lint-new", "--diff", f"{base}..HEAD", "--json")
    j = json.loads(out.strip().splitlines()[-1])
    check("--json 有 rule_hints,每筆帶檔、行、規則、指紋", len(j["rule_hints"]) == 25 and set(j["rule_hints"][0]) >= {"file", "line", "rule", "fp", "message", "waive_cmd"} and j["total"] == 0, str(j)[:400])
    _hds_stop_hook()


def _hds_stop_hook():
    base = Path(tempfile.mkdtemp(prefix="gctl-hdss-"))
    env, _home, repo, _lb = _slh_env(base)
    item = _slh_item(file="app/x\n假的一行.kt", line=9)

    def lint(hints, new=(), status="clean"):
        d = json.loads(_slh_lint_json("b1" if new else "", list(new), status=status))
        return {"rc": 1 if new else 0, "stdout": json.dumps({**d, "rule_hints": hints, "hint_batch": "h" + str(len(hints)) if hints else ""}, ensure_ascii=False) + "\n"}

    def stop(pid):
        r = _slh_run({"hook_event_name": "Stop", "session_id": "s1", "prompt_id": pid, "cwd": str(repo), "stop_hook_active": False}, env)
        return r, json.loads(r.stdout) if r.stdout.strip() else {}
    _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": "s1", "prompt_id": "p1", "cwd": str(repo)}, env)
    _slh_plan(base, {"lint": lint([item])})
    r, d = stop("p1")
    said = d.get("systemMessage", "")
    check("回合結束掛鉤:不擋,用只給人看的欄位印檔、行、規則", "decision" not in d and ":9 [" + _LWT_RULE + "]" in said and "hookSpecificOutput" not in d, r.stdout + r.stderr)
    check("檔名裡的換行不能自成一行", "\n假的一行" not in said, said)
    check("同一批第二次停下不再印", stop("p1")[0].stdout.strip() == "")
    _slh_plan(base, {"lint": lint([item, _slh_item(line=11)])})
    check("多了一筆就再印", ":11 [" in stop("p1")[1].get("systemMessage", ""))
    _slh_plan(base, {"lint": lint([item], new=[_slh_item(line=3)], status="blocked")})
    _r, d = stop("p1")
    check("同時有會擋的:照擋,提示另外印", d.get("decision") == "block" and ":3 [" in d["reason"] and ":9 [" not in d["reason"], str(d))
    _slh_plan(base, {"lint": {"rc": 0, "stdout": _slh_lint_json("", [], status="clean")}})
    check("★對照★ 沒有提示:什麼都不印", stop("p1")[0].stdout.strip() == "")


def t_lint_new_only_nine_hint():
    """[S2] 只有那九條變提示;規則包其他會擋的規則逐條照擋;別的工具報同名編號照擋;混在一起時擋下的筆數不含提示。"""
    m = _lng_module()
    check("清單恰好是那九個", set(m._LINT_HINT_RULES) == set(_HDS_NINE) and len(m._LINT_HINT_RULES) == 9, str(m._LINT_HINT_RULES))
    ids = [r["id"] for r in _ktpack().load_rules() if r["dir"] == "rules"]
    rest = [x for x in ids if x not in _HDS_NINE]
    check("★前置★ 九條都還在會擋的那個資料夾,其他也讀得到", set(_HDS_NINE) <= set(ids) and len(rest) > 100 and {"kt-compose-items-filter-inline", "kt-compose-lazy-in-same-direction-scroll"} <= set(rest), f"{len(ids)}")
    root, git, base = _hds_repo(ids)
    _hds_put(root, git, ids)
    for name, v in (("推送前", m._lint_new_verdict(root, f"{base}..HEAD")), ("回合結束", None)):
        if v is None:
            git("reset", "-q", "--soft", base)
            v = _hds_worktree(m, root)
        got = {c["rule"] for c in v["new"]}
        check(f"{name}:其他規則一條不少都擋", v["blocked"] and got == set(rest), f"少 {set(rest) - got} 多 {got - set(rest)}")
        check(f"{name}:擋下的筆數不含提示", v["reason"].startswith(f"{len(rest)} 條新增告警") and len(v["rule_hints"]) == 9, v["reason"])
    root, git, base = _hds_repo(_HDS_NINE, driver="detekt")
    _hds_put(root, git, _HDS_NINE)
    v = m._lint_new_verdict(root, f"{base}..HEAD")
    check("別的工具報出同名編號:照擋", v["blocked"] and len(v["new"]) == 9 and not v["rule_hints"], str(v["reason"]))


def t_lint_new_hint_counts():
    """[S3] 提示記帳、判真假、統計三個數字。應抓到的錯:不帶編號就繞過、舊放行算成判過、判過大於提示、帳一行塞不下就丟。"""
    m = _lng_module()
    a, b = _HDS_NINE[:2]
    root, git, base = _hds_repo([a, b, "kt-other"], vault=True)
    _hds_put(root, git, [a], n=3)
    rng = f"{base}..HEAD"
    for _ in range(2):
        got, out = _hds_check(m, root, base)
        check("推送前判定:不擋,印成「提醒:」開頭(掛鉤只轉印這種)", got is None and all(ln.strip().startswith("提醒:") for ln in out.splitlines() if ln.strip()) and out.count(f"[{a}]") == 3, out)
    fps = [c["key"] for c in m._lint_new_verdict(root, rng)["rule_hints"]]
    ev = [e for e in _css_events(root, "lint-new") if e["kind"] == "rule-hint"]
    check("每次推送記一筆,帶檔、行、規則、指紋,進不提交的本機帳", len(ev) == 2 and ev[0]["hints"][0] == {"file": _HDS_KT, "line": 2, "rule": a, "fp": fps[0]}
          and "rule-hint" in (root / "docs/.governance-local.jsonl").read_text(encoding="utf-8"), str(ev)[:500])

    def stats():
        out = _hds_cli(root, "gov", "--stats")[1]
        got = re.search(re.escape(a) + r":提示 (\d+)、判過 (\d+)、真的 (\d+)", out)
        return tuple(map(int, got.groups())) if got else out

    def waive(fp, note, *more):
        return _hds_cli(root, "lint-waive", fp, "--note", note, *more)
    check("推兩次都沒改:只算 3 筆", stats() == (3, 0, 0), str(stats()))
    for note in ("先放著之後再看這一筆", "這是真的:之後再修這個", "真的 之後再修這個地方好了"):
        rc, out = waive(fps[0], note, "--rule", a)
        check(f"理由沒用那兩個詞開頭就不收({note})", rc == 2 and "真的:" in out and "假的:" in out, f"{rc} {out}")
    check("印出來的指令原封不動貼上會被擋:不能沒判就算成真的", waive(fps[0], m._LINT_HINT_ASK, "--rule", a)[0] == 2)
    rc, out = waive(fps[0], "真的:忘", "--rule", a)
    check("字數規定照舊", rc == 2 and "10" in out, out)
    rc, out = waive(fps[0], "先放著之後再看這一筆")
    check("沒帶編號認不出是哪條:收,但照樣提示、不算判過", rc == 0 and fps[0] in {c["key"] for c in m._lint_new_verdict(root, rng)["rule_hints"]} and stats() == (3, 0, 0), f"{rc} {out} {stats()}")
    rc, out = waive(fps[1], "真的:沒給識別值,之後補上", "--rule", "kt-other")
    check("帶錯編號:照樣提示、不算判過", rc == 0 and fps[1] in {c["key"] for c in m._lint_new_verdict(root, rng)["rule_hints"]} and stats() == (3, 0, 0), f"{rc} {stats()}")
    rc, out = waive(fps[1], "真的:沒給識別值,之後補上", "--rule", b)
    check("帶成九條裡的另一條:照樣提示", rc == 0 and fps[1] in {c["key"] for c in m._lint_new_verdict(root, rng)["rule_hints"]}, f"{rc} {out}")
    for fp, note in ((fps[1], " 真的：沒給識別值,之後會補上"), (fps[0], "假的:清單固定三筆,不會重排")):
        rc, out = waive(fp, note, "--rule", a)
        check(f"補判得進去(全形冒號、前面有空白也收):{note}", rc == 0, f"{rc} {out}")
    left = [c["key"] for c in m._lint_new_verdict(root, rng)["rule_hints"]]
    check("判過的不再提示,統計:提示 3、判過 2、真的 1", left == [fps[2]] and stats() == (3, 2, 1), f"{left} {stats()}")
    out = _hds_cli(root, "gov", "--stats")[1]
    check("講三個限制", all(w in out for w in ("沒判就改掉", "一模一樣", "這台機器")), out[-900:])
    (root / "docs/.governance-local.jsonl").write_text("", encoding="utf-8")
    check("換一台沒有帳的機器:提示不會小於判過", stats() == (2, 2, 1), str(stats()))
    old = {"waivers": [{"key": "0" * 16, "rule": b, "file": "x.kt", "reason": "以前擋人的時候放行的", "by": "x", "ts": "2026-11-20T00:00:00Z"}]}
    (root / ".lumos/lint-waivers.json").write_text(json.dumps(old, ensure_ascii=False), encoding="utf-8")
    check("改成提示之前的舊放行:不算提示也不算判過", b not in _hds_cli(root, "gov", "--stats")[1])
    _hds_put(root, git, [a], n=60)
    _hds_check(m, root, base)
    rows = [e for e in _css_events(root, "lint-new") if e["kind"] == "rule-hint"]
    check("一次 60 筆:分成幾筆帳,60 個指紋都在,每行不超過 4096", len(rows) > 1 and len({h["fp"] for e in rows for h in e["hints"]}) == 60
          and max(len(ln.encode()) for ln in (root / "docs/.governance-local.jsonl").read_text(encoding="utf-8").splitlines()) < 4096, f"{len(rows)}")
    check("專案總表不把提示當成沒查成", {"rule-hint", "not-run"} <= _npj_mod()._HARMLESS)
    check("別條規則的放行照舊,不用那兩個詞開頭", waive("f" * 16, "這條確定是誤報,沒有影響", "--rule", "kt-other")[0] == 0)


def t_lint_new_hint_in_evidence():
    """[S4] 給審查席的證據照樣有那九條的命中。應抓到的錯:只收會擋的那一格,席位不知道這裡有可疑寫法。"""
    m = _lng_module()
    root, git, base = _hds_repo([_HDS_NINE[0], "kt-other"])
    _hds_put(root, git, [_HDS_NINE[0], "kt-other"])
    _row, items = m._evidence_lint_source(root, f"{base}..HEAD")
    check("兩筆都在,帶來源、規則、檔、行", {(x["source"], x["rule"], x["file"], x["line"]) for x in items}
          == {("lint:ast-grep", _HDS_NINE[0], _HDS_KT, 2), ("lint:ast-grep", "kt-other", _HDS_KT, 3)}, str(items))


# ── 純文件推送少跑 ──
_HDS_CI = """name: ci
on:
  push:
permissions:
  contents: read
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: 守門測試與必中的壞程式
        if: always()
        run: python scripts/lumos dotnet-checks --diff "$FROM..$GITHUB_SHA" --ci
"""
_HDS_GH = r'''#!__PY__
import json, os, sys, time
base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
plan = json.load(open(os.path.join(base, "gh.json"), encoding="utf-8"))
with open(os.path.join(base, "gh-calls.jsonl"), "a", encoding="utf-8") as f:
    f.write(json.dumps(sys.argv[1:]) + "\n")
time.sleep(plan.get("sleep", 0))
path = next(x for x in sys.argv[1:] if x.startswith("repos/"))
kind = "rules" if "/rules/" in path else "branch" if "/branches/" in path else "repo"
got = plan.get(kind)
if got is None:
    print("HTTP 404", file=sys.stderr); sys.exit(1)
print(json.dumps(got))
'''


def _hds_gh(tool, **plan):
    exe = tool / "bin" / "gh"
    exe.write_text(_HDS_GH.replace("__PY__", sys.executable), encoding="utf-8")
    exe.chmod(0o755)
    (tool / "gh.json").write_text(json.dumps({"repo": {"default_branch": "trunk"}, **plan}), encoding="utf-8")
    (tool / "gh-calls.jsonl").write_text("", encoding="utf-8")


def _hds_app(ci=_HDS_CI, remote="https://github.com/o/r.git", checks="block", **fake):
    """一個 C# 專案:feat 分支已經推過、最後一版完整通過過。→ (工具, 專案)。"""
    tool = _css_tool()
    _hds_gh(tool)
    root = _css_repo(_css_app(extra={"README.md": "x\n", **({".github/workflows/ci.yml": ci} if ci else {})}, **fake), checks=checks)
    if remote:
        _nh_git(root, "remote", "set-url", "origin", remote)
    return tool, root


def _hds_push(root, tool, *args, old=None, push=True, env=None):
    (tool / "calls.jsonl").write_text("", encoding="utf-8")
    return _css_run("dotnet-checks", root, tool, *args, push=push, old=old, env=env)


def _hds_ran(tool):
    return bool(_css_calls(tool, "test") or _css_calls(tool, "build") or _css_calls(tool, "restore"))


def _hds_doc(root, files=None, msg="docs: 改說明"):
    """多一筆只改文件的提交 → 上一版。"""
    old = _ss_sha(root)
    _ss_commit(root, files or {"README.md": f"{old}\n"}, msg)
    return old


def t_dc_docs_only_skips():
    """[S5] 上次完整通過之後只改文件:不還原、不測、不建置,離開碼 4,講沒跑哪兩樣、上次通過是哪一版、雲端會跑、想在本機跑要敲什麼。"""
    tool, root = _hds_app()
    rc, out = _hds_push(root, tool)
    good = _ss_sha(root)
    check("★前置★ 第一次照跑而且過", rc == 0 and _hds_ran(tool), f"{rc} {out}")
    for files in ({"README.md": "改一行\n"}, {"docs/a.md": "x\n", "docs/圖.png": "x"}, {"docs/p-knowledge/Systems/x.md": "x\n", "docs/.ledger/governance/20261231T000000000000Z-00000000.jsonl": "{}\n"},
                  {"governance/review-reports/x/r1.json": "{}\n"}):
        old = _hds_doc(root, files)
        rc, out = _hds_push(root, tool, old=old)
        check(f"只改 {sorted(files)}:離開碼 4、沒叫還原測試建置", rc == 4 and not _hds_ran(tool), f"{rc} {out}")
    check("講沒跑哪兩樣、上次完整通過是哪一版、雲端會跑", "守門測試" in out and "必中的壞程式" in out and good[:9] in out and "雲端會跑" in out, out)
    check("講想在本機跑要敲什麼", f"lumos dotnet-checks --diff {good}..{_ss_sha(root)}" in out, out)
    warn_tool, warn = _hds_app(checks="warn")      # 一開始就是只提醒。推送時才從擋改成只提醒會多記一筆「放寬還沒生效」,跟通過落在同一秒就照跑,這一格會時紅時綠
    rc, out = _hds_push(warn, warn_tool)
    check("★前置★ 只提醒模式第一次照跑而且過,帳上只有通過那一筆", rc == 0 and _hds_ran(warn_tool) and [e["kind"] for e in _css_events(warn, "dotnet-checks")] == ["passed"], f"{rc} {out}")
    rc, out = _hds_push(warn, warn_tool, old=_hds_doc(warn))
    check("只提醒模式也一樣跳", rc == 4 and not _hds_ran(warn_tool), f"{rc} {out}")


def _hds_runs(name, change=None, before=None, **kw):
    """一格「只破一件」:造現場、推一次通過、破一件、再推,應照跑。"""
    app = {k: kw.pop(k) for k in ("ci", "remote") if k in kw}
    tool, root = _hds_app(**app)
    _hds_push(root, tool)
    old = _ss_sha(root)
    if before:
        before(tool, root)
    old = _hds_doc(root, change, kw.pop("msg", "docs: 改說明")) if not before or change is not False else _ss_sha(root)
    rc, out = _hds_push(root, tool, *kw.pop("args", ()), old=kw.pop("old", old), **kw)
    check(f"{name}:照跑", rc != 4 and _hds_ran(tool), f"{rc} {out}")


def t_dc_docs_only_still_runs():
    """[S6] 少一個條件就照跑。每一格只破一件,其餘都成立;應抓到的錯:判不出或兩邊都不會跑時還跳過。雲端那一邊的條件在下一支。"""
    case = _hds_runs
    tool, root = _hds_app()
    _hds_push(root, tool)
    check("★對照★ 這個現場不破任何一件就會跳", _hds_push(root, tool, old=_hds_doc(root))[0] == 4)
    case("改文件又改一支 .cs", {"README.md": "y\n", "src/App/B.cs": "// y\n"})
    for f in ("docs/openapi.json", "docs/BannedSymbols.txt", "assets/a.csv", ".lumos/lint-waivers.json", "Directory.Build.props"):
        case(f"只改 {f}(可能是建置的輸入)", {f: "{}\n"})
    case("新分支第一次推(範圍算不出來)", old="0" * 40)
    case("帶 --ci", args=("--ci",), push=False)
    case("手動跑", push=False)
    led = ("docs/.governance-local.jsonl",)

    def edit(fn):
        def go(tool, root):
            for f in [root / x for x in led]:
                rows = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()]
                f.write_text("".join(json.dumps(x) + "\n" for x in fn(rows)), encoding="utf-8")
        return go
    case("帳上沒有通過過", before=edit(lambda rows: []))
    case("舊紀錄沒記工具版本", before=edit(lambda rows: [{k: v for k, v in r.items() if k not in ("sdk", "tool")} for r in rows]))
    case("上次的 lumos 主程式不同", before=edit(lambda rows: [{**r, "tool": "0" * 16} for r in rows]))
    case("上次通過但有沒查到的", before=edit(lambda rows: [{**r, "undecided": 1} for r in rows]))
    case("上次通過但沒看過東西", before=edit(lambda rows: [{**r, "checked": 0} for r in rows]))
    case("帳上那一版本機已經沒有了", before=edit(lambda rows: [{**r, "head_sha": "a" * 40} for r in rows]))
    case("升了 SDK", before=lambda tool, root: (tool / "plan.json").write_text('{"version": "10.0.500"}', encoding="utf-8"))

    def blocked(tool, root):
        m = _load_lumos()
        assert m._gate_event(root, "dotnet-checks", "blocked", "紅", hard=True, head_sha=_ss_sha(root), extra={"red": 1, "undecided": 0, "checked": 3})
        assert '"blocked"' not in (root / led[0]).read_text(encoding="utf-8"), "★前置★ 擋下記在另一本帳"
    case("最近一次是擋下(記在另一本帳)", before=blocked)
    case("上次通過之後程式變過,這次推送只看得到文件", before=lambda tool, root: _ss_commit(root, {"src/App/C.cs": "// c\n"}, "c"))
    tool, root = _hds_app()
    first = _ss_sha(root)
    _ss_commit(root, {"src/App/D.cs": "// d\n"}, "d")
    _hds_push(root, tool, old=first)      # 本機檢查過了,但那次沒推成功(遠端還停在 first)
    _hds_doc(root)
    rc, out = _hds_push(root, tool, old=first)
    check("上次驗過的程式那次沒推成功,這次跟文件一起推:照跑", rc != 4 and _hds_ran(tool), f"{rc} {out}")


def t_dc_docs_only_needs_cloud():
    """[S6] 雲端不會跑那一步、或判不出會不會跑時,本機照跑。跟上一支分開:合在一起的話,忙的機器上會超過單支測試的時間上限。"""
    case = _hds_runs
    for name, ci in (("雲端檔沒有那一步", None), ("那一步被註解掉", _HDS_CI.replace("        run: python", "        # run: python")), ("那一步沒帶 --ci", _HDS_CI.replace(" --ci", "")),
                     ("那一步只在某些情況跑", _HDS_CI.replace("if: always()", "if: github.ref == 'refs/heads/main'")), ("那個工作只在某些情況跑", _HDS_CI.replace("    runs-on", "    if: false\n    runs-on")),
                     ("那一步紅了也算過", _HDS_CI.replace("        if: always()", "        continue-on-error: true")), ("那個工作紅了也算過", _HDS_CI.replace("    runs-on", "    continue-on-error: true\n    runs-on")),
                     ("推送有路徑過濾", _HDS_CI.replace("  push:", "  push:\n    paths-ignore: ['**.md']")), ("推送只看主線", _HDS_CI.replace("  push:", "  push:\n    branches: [main]")),
                     ("只有拉取請求才跑", _HDS_CI.replace("  push:", "  pull_request:")), ("觸發寫成一行的過濾", _HDS_CI.replace("  push:", "  push: {branches: [main]}")),
                     ("工作要等別的工作", _HDS_CI.replace("    runs-on", "    needs: other\n    runs-on"))):
        case(name, ci=ci)
    for msg in ("docs: x [skip ci]", "docs: x\n\n[ci skip]", "docs: [no ci]", "docs [skip actions]", "docs [actions skip]", "docs\n\n\nskip-checks: true"):
        case(f"提交訊息有略過字樣 {msg!r}", msg=msg)
    case("推的不是 GitHub", remote="https://gitlab.com/o/r.git")
    case("推的是本機路徑", remote=None)
    for ci in (_HDS_CI.replace("on:\n  push:\n", "on: push\n"), _HDS_CI.replace("on:\n  push:\n", "on: [push, pull_request]\n"), _HDS_CI.replace("  push:\n", "  push:\n  pull_request:\n")):
        tool, root = _hds_app(ci=ci)
        _hds_push(root, tool)
        check(f"★對照★ 沒有過濾的寫法照跳:{ci.splitlines()[1:4]}", _hds_push(root, tool, old=_hds_doc(root))[0] == 4)


def t_dc_not_run_is_not_pass():
    """[S7] 沒跑不是通過:治理帳、推送彙總、專案總表、下一次的判斷。新舊兩種掛鉤的結果一樣。"""
    tool, root = _hds_app()
    _hds_push(root, tool)
    good = _ss_sha(root)
    for i in (1, 2):
        rc, out = _hds_push(root, tool, old=_hds_doc(root))
        check(f"第 {i} 次純文件推送:跳過,都指向同一個更早的通過", rc == 4 and good[:9] in out, f"{rc} {out}")
    kinds = [e["kind"] for e in _css_events(root, "dotnet-checks")]
    local = (root / "docs/.governance-local.jsonl").read_text(encoding="utf-8")
    check("帳的種類是 not-run,進本機帳", kinds == ["passed", "not-run", "not-run"] and local.count('"not-run"') == 2, str(kinds))
    m = _load_lumos()
    hook = (Path(GRAPHCTL).parent / "hooks/pre-push").read_text(encoding="utf-8")
    why = re.search(r'pp_record_gate dotnet-checks "\$_rref" skipped "([^$"]+)"', hook)
    check("掛鉤認得 4、寫一句理由", why is not None and '"$dc_rc" -eq 4' in hook, str(why))
    hroot, hbase, hhead = _ppc_repo()
    try:
        _rc, _lines, hout = _ppc_run(hroot, f"refs/heads/main {hhead} refs/heads/main {hbase}\n", FAKE_RCS="dotnet-checks:4")
        line = [x for x in hout.splitlines() if x.startswith("全套測試之前")]
        check("真的跑掛鉤:離開碼 4 列在這次沒檢查,不多講一句「離開碼 4,放行」", len(line) == 1 and "這次沒檢查 1:C# 起點檢查" in line[0] and "離開碼 4" not in hout, hout[-600:])
    finally:
        _ppc_cleanup(hroot)
    for name, said in (("新掛鉤", why[1] if why else ""), ("舊掛鉤", "離開碼 4")):
        rows = m._push_summary_rows(f"skipped\tdotnet-checks\tr\t{said}\npassed\tvuln-scan\tr\t離開碼 0\n")
        st = m._push_summary_gate_status(rows)
        states = m._push_summary_states(rows, st)
        check(f"{name}:彙總列在「這次沒檢查」、不列在沒擋", "這次沒檢查 1:C# 起點檢查" in m._push_summary_quiet_line(st), m._push_summary_quiet_line(st))
        check(f"{name}:給總表的結果是沒東西可查,不是沒查成", states["dotnet-checks"] == "skipped", str(states["dotnet-checks"]))
    rows = m._push_summary_rows("skipped\tvuln-scan\tr\t離開碼 4\n")
    check("★對照★ 別道閘的離開碼 4 照舊算沒查成", m._push_summary_states(rows, m._push_summary_gate_status(rows))["vuln-scan"] == "failed")
    rows = m._push_summary_rows("passed\tdotnet-checks\tr1\t離開碼 0\nskipped\tdotnet-checks\tr2\t" + (why[1] if why else "") + "\n")
    check("兩個分支一個有跑、一個沒跑:講沒檢查", "這次沒檢查 1" in m._push_summary_quiet_line(m._push_summary_gate_status(rows)))
    judge = _npj_mod()._saw("dotnet-checks", "dotnet-checks", ("checked",))
    check("專案總表:沒跑那筆不算有跑、也不算失敗", judge({"gate": "dotnet-checks", "kind": "not-run", "red": 0, "undecided": 0, "checked": 0}) is None
          and judge({"gate": "prepush-summary", "kind": "passed", "states": {"dotnet-checks": "skipped"}}) is None)


def t_dc_skip_says_merge_protection():
    """[S8] 跳過時講合併保護:沒有必過的檢查、有但名單裡沒有它、名單裡有它、問不到,四種講法。只在跳過時才問,問的是那個 repo 的預設主線。"""
    m_no, m_other, m_unknown = "雲端紅了也擋不住合併", "名單裡沒有", "查不到有沒有開合併保護"
    none, ours, other = ({"protection": {"required_status_checks": {"contexts": c}}} for c in ([], ["check"], ["build"]))
    ruled = [{"type": "required_status_checks", "parameters": {"required_status_checks": [{"context": "check"}]}}]
    for name, plan, want in (("都問到、都沒有", {"branch": none, "rules": []}, m_no), ("分支保護有它", {"branch": ours, "rules": []}, None), ("規則集有它", {"branch": none, "rules": ruled}, None),
                             ("有必過的、沒有它", {"branch": other, "rules": []}, m_other), ("分支問不到、規則集是空的", {"rules": []}, m_unknown), ("分支問不到、規則集有它", {"rules": ruled}, None),
                             ("主線名字問不到", {"repo": None}, m_unknown), ("太慢", {"sleep": 20}, m_unknown)):
        tool, root = _hds_app()
        _hds_gh(tool, **plan)
        _hds_push(root, tool)
        check(f"{name}:照跑的那次不問", (tool / "gh-calls.jsonl").read_text(encoding="utf-8") == "")
        t0 = time.monotonic()
        rc, out = _hds_push(root, tool, old=_hds_doc(root))
        took = time.monotonic() - t0
        check(f"{name}:{want or '都不講'}", rc == 4 and [w for w in (m_no, m_other, m_unknown) if w in out] == ([want] if want else []), f"{rc} {out}")
        if name == "太慢":
            # wall-ok 逾時 正常4 壞了20:假的查詢工具睡 20 秒,沒有合計上限就會等滿
            check("合計等不超過 3 秒左右", took < 8, f"{took:.1f}")
    calls = (tool / "gh-calls.jsonl").read_text(encoding="utf-8")
    tool, root = _hds_app()
    _hds_gh(tool, branch=none, rules=[])
    _hds_push(root, tool)
    _hds_push(root, tool, old=_hds_doc(root))
    calls = (tool / "gh-calls.jsonl").read_text(encoding="utf-8")
    check("問的是推送的那個 repo 的預設主線,不猜 main", "repos/o/r/branches/trunk" in calls and "repos/o/r/rules/branches/trunk" in calls and "main" not in calls, calls)
    tool, root = _hds_app()
    (tool / "bin/gh").unlink()
    _hds_push(root, tool)
    rc, out = _hds_push(root, tool, old=_hds_doc(root))
    check("沒裝 GitHub 指令:講查不到", rc == 4 and m_unknown in out, f"{rc} {out}")


def t_dc_github_repo_from_url():
    """推送的對象是不是 GitHub、是哪個專案:各種網址寫法都認,別的主機、本機路徑、多一層的都不認。"""
    m = _load_lumos()
    root = _nh_repo()
    for url, want in (("https://github.com/o/r.git", "o/r"), ("git@github.com:o/r", "o/r"), ("ssh://git@github.com/o/r/", "o/r"), ("https://x:tok@GitHub.com/O/r.git", "O/r"),
                      ("https://gitlab.com/o/r.git", None), ("https://github.com.evil.example/o/r", None), ("https://github.com/o/r/x", None), ("github.com/o/r", None)):
        check(f"{url} → {want}", m._dc_github_repo(root, url) == want, str(m._dc_github_repo(root, url)))


def t_push_says_hints_not_none():
    """推送小結:有只提示的命中時不能說「沒有新增的告警」;沒有時照舊。"""
    m = _load_lumos_inproc()
    hit = {"file": "src/test/kotlin/A.kt", "line": 1, "rule": min(m._LINT_HINT_RULES), "key": "k", "source": m._LINT_HINT_SOURCE}
    for hints, yes, no in (([hit], "另有 1 筆提示", "沒有新增的告警"), ([], "沒有新增的告警", "提示")):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            m._cl_say_lint_ok({"status": "clean", "ran": ["x"], "tools_ran": True, "rule_hints": hints, "new": []})
        tail = [ln for ln in buf.getvalue().splitlines() if "新增告警閘:" in ln][-1:]
        check(f"{len(hints)} 筆提示", tail and yes in tail[0] and no not in tail[0], buf.getvalue())
