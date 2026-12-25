# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_069_cap_retro:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 審查跑滿回顧:代碼審第一輪修正(governance/review-reports/code-審查跑滿回顧/r1-*)──
_CR_MANUALS = ("skills/lumos-design-loop/SKILL.md", "skills/lumos-design-loop/reference.md", "skills/lumos-code-loop/SKILL.md",
               "skills/lumos-code-loop/reference.md", "skills/lumos-project-notes/commands/05-設計審查迴圈.md")


def _cr_run_to(c, *args, timeout=60):
    try:
        return subprocess.run([sys.executable, GRAPHCTL, "--vault", str(c["vault"]), *args], capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None


def _cr_next(c, *extra):
    return run(c["vault"], "loop", "next", "crx", "--spec", str(c["spec"]), "--repo", str(c["root"]), *extra)


@_cap_real_cutoff
def t_cap_retro_template_write_no_clobber():
    """[r1 第 1 組] 提示不再印 `--template > 檔` 的重導向(照貼會先清空已寫好的回顧);--template --write 只在檔不存在時建。"""
    import json as _j
    c = _cr_repo()
    _cr_loop(c)
    _cr_decide(c)
    p = c["loops"]["crx"]["rdir"] / "cap-retro.json"
    r = _cr_retro(c, "--template", "--write")
    d = _j.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    check("1 --template --write 檔不存在時建出骨架", r.returncode == 0 and d.get("rounds") == ["r1", "r2", "r3"], r.stdout[-300:] + r.stderr[-300:])
    _cr_write_retro(c)
    before = p.read_bytes()
    r = _cr_retro(c, "--template", "--write")
    check("1 回顧檔已存在 → 回 2、一個位元組都不動", r.returncode == 2 and p.read_bytes() == before, f"rc={r.returncode} {r.stderr[-300:]}")
    p.unlink()
    c["spec"].write_text(_CR_SPEC_TEXT + "審後又改了一行。\n", encoding="utf-8")
    outs = {"處置閘": _cr_gate(c).stdout, "canary 擋下": _cr_record(c, "r4").stderr, "loop next": _cr_next(c).stdout,
            "doctor": run(c["vault"], "doctor", "--verbose").stdout,
            "retro-stats": run(c["vault"], "loop", "retro-stats", "--repo", str(c["root"])).stdout}
    for k, o in outs.items():
        check(f"1 狀態沒有:{k} 印 --template --write、不印重導向", "--template --write" in o and "--template >" not in o, o[-500:])
    c["spec"].write_text(_CR_SPEC_TEXT, encoding="utf-8")
    p = _cr_write_retro(c)
    _cr_retro(c, "--record")
    p.write_text(p.read_text(encoding="utf-8").replace("同一族的出口", "同一族出口"), encoding="utf-8")
    outs = {"處置閘": _cr_gate(c).stdout, "canary 擋下": _cr_record(c, "r4").stderr,
            "doctor": run(c["vault"], "doctor", "--verbose").stdout,
            "retro-stats": run(c["vault"], "loop", "retro-stats", "--repo", str(c["root"])).stdout}
    for k, o in outs.items():
        check(f"1 狀態過期:{k} 叫人改好現有回顧檔、不印重導向", "改好現有回顧檔" in o and "--template >" not in o, o[-500:])
    repo = Path(GRAPHCTL).resolve().parent.parent
    # 只擋「跑滿回顧」那支(loop retro)教重導向:別的指令(例:code-loop blind-judge --template)每次重印、不蓋人寫的檔,
    # 重導向是它唯一用法(2026-11-07 推送閘:字面比對把盲判那行誤判成回顧)。
    import re as _re
    _retro_redirect = _re.compile(r"loop retro\b[^`\n]*--template\s*>")
    check("1 前置:判準抓得到回顧樣板的重導向寫法",
          bool(_retro_redirect.search("`lumos loop retro code-x --template > governance/x/cap-retro.json`")), "")
    check("1 前置:判準不把盲判樣板的重導向當成回顧",
          not _retro_redirect.search("`lumos code-loop blind-judge --template > /tmp/bj.json`"), "")
    for rel in _CR_MANUALS + ("skills/lumos-design-loop/templates.md",):
        f = repo / rel
        if f.exists():
            t = _skill_doc_text(repo, rel)
            check(f"1 手冊 {rel} 不教重導向、教 --template --write",
                  not _retro_redirect.search(t) and "--template --write" in t, rel)


@_cap_real_cutoff
def t_cap_retro_ledger_line_separators():
    """[r1 第 2 組/r2 第 7 組] 審查帳一列含 U+2028、U+2029、U+0085 不能被劈開丟掉(各一個案例,標籤跟內容一致);
    retro 一族用既有 _loop_records 那套讀法,不另寫一套。"""
    import json as _j
    for label, ch in (("U+2028", chr(0x2028)), ("U+2029", chr(0x2029)), ("U+0085", chr(0x85))):
        c = _cr_repo()
        _cr_loop(c)
        lg = c["docs"] / ".canary-log.jsonl"
        rows = [_j.loads(x) for x in lg.read_text(encoding="utf-8").split("\n") if x.strip()]
        rows[-1]["note"] = "貼來的" + ch + "文字"
        lg.write_text("".join(_j.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
        check(f"2 前置:{label} 原樣落帳(沒被跳脫)", ch.encode("utf-8") in lg.read_bytes(), "")
        r = _cr_decide(c)
        check(f"2 含 {label} 的那列照算,第三輪在帳上 → 人裁記得進去", r.returncode == 0, r.stderr[-300:])
        r = run(c["vault"], "loop", "next", "crx", "--json")
        d = _j.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
        check(f"2 含 {label}:loop next 也照算三輪(接下來第 4 輪)", d.get("round") == 4, r.stdout[-300:])
    m = _load_lumos()
    check("2 retro 一族沒有另寫的審查帳讀法(_retro_canary_load 拿掉)", not hasattr(m, "_retro_canary_load"), "")


@_cap_real_cutoff
def t_cap_retro_gov_tail_newline():
    """[r1 第 3 組] 治理帳檔尾缺換行(上次寫一半)時,新事件不能黏在半行後面被讀側丟掉。"""
    c = _cr_repo()
    _cr_loop(c)
    (c["docs"] / ".governance-log.jsonl").write_text('{"ts": "2026-10-01T00:00:00+08:00", "gate": "ci", "kind": "ha', encoding="utf-8")
    r = _cr_decide(c)
    check("3 人裁回成功", r.returncode == 0, r.stderr[-200:])
    r = _cr_retro(c, "--template")
    check("3 人裁讀得到(沒有黏在半行後面)", r.returncode == 0, r.stderr[-300:])
    r = _cr_record(c, "r4")
    check("3 擋點照常生效", r.returncode == 2, r.stderr[-300:])


@_cap_real_cutoff
def t_cap_retro_surrogate_no_crash():
    """[r1 第 4 組] 回顧含孤立代理字元:--check 判型別不合格;retro-stats(含 --json)與 doctor 只標那一個、不炸。"""
    import json as _j, hashlib as _h
    c = _cr_repo()
    _cr_loop(c)
    _cr_loop(c, loop="cry")
    _cr_decide(c)
    _cr_decide(c, loop="cry")
    doc = _cr_retro_doc(c)
    doc["changes"][0]["change"] = "派工詞要求列出同族所有出口\ud800"
    p = c["loops"]["crx"]["rdir"] / "cap-retro.json"
    p.write_text(_j.dumps(doc, ensure_ascii=True), encoding="utf-8")
    r = _cr_retro(c, "--check")
    check("4 --check 判孤立代理字元不合格", r.returncode == 1 and "代理" in r.stdout and "Traceback" not in r.stderr, r.stdout[-300:] + r.stderr[-300:])
    with open(c["docs"] / ".governance-log.jsonl", "a", encoding="utf-8") as f:
        f.write(_j.dumps({"ts": "2026-10-05T10:00:00+08:00", "commit": "x", "gate": "loop-retro", "kind": "recorded", "hard": False,
                          "nodes": [], "loop": "crx", "path": "governance/review-reports/crx/cap-retro.json",
                          "retro_sha256": _h.sha256(p.read_bytes()).hexdigest(), "rounds": ["r1", "r2", "r3"]}) + "\n")
    _cr_write_retro(c, loop="cry", doc=_cr_retro_doc(c, loop="cry"))
    _cr_retro(c, "--record", loop="cry")
    for extra in ((), ("--json",)):
        r = run(c["vault"], "loop", "retro-stats", "--repo", str(c["root"]), *extra)
        check(f"4 retro-stats {' '.join(extra)} 不炸、另一個迴圈照算", r.returncode == 0 and "Traceback" not in r.stderr and "cry" in r.stdout,
              r.stdout[-300:] + r.stderr[-300:])
    r = run(c["vault"], "doctor")
    check("4 doctor 不炸", "Traceback" not in r.stderr, r.stderr[-300:])


@_cap_real_cutoff
def t_cap_retro_nul_path_no_traceback():
    """[r1 第 5 組] 路徑含 NUL:沒有人裁紀錄的迴圈問處置閘不丟堆疊;--check 的 evidence 判不合格。"""
    import json as _j
    c = _cr_repo()
    _cr_loop(c)
    lg = c["docs"] / ".canary-log.jsonl"
    rows = [_j.loads(x) for x in lg.read_text(encoding="utf-8").split("\n") if x.strip()]
    rows[0]["report_path"] = "/abs\u0000x"
    lg.write_text("".join(_j.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
    r = _cr_gate(c)
    check("5 沒有人裁紀錄、帳上非判定輪有 NUL 路徑 → 處置閘照常判(不丟堆疊)", "Traceback" not in r.stderr and r.returncode == 0, r.stderr[-400:] + r.stdout[-300:])
    c2 = _cr_repo()
    _cr_loop(c2)
    _cr_decide(c2)
    _cr_write_retro(c2, _cr_retro_doc(c2) | {"families": [{"family": "fix-induced", "rounds": ["r2"], "evidence": ["/abs\u0000x"], "note": ""}]})
    r = _cr_retro(c2, "--check")
    check("5 evidence 含 NUL → --check 回 1 不丟堆疊", r.returncode == 1 and "evidence" in r.stdout and "Traceback" not in r.stderr, r.stdout[-300:] + r.stderr[-300:])


@_cap_real_cutoff
def t_cap_retro_printed_cmd_escaped():
    """[r1 第 6 組] retro-stats 與 doctor 印的指令含帳上編號,控制字元要清掉。"""
    import json as _j
    c = _cr_repo()
    lid = "lx\x1b[31m"
    _cr_loop(c, loop=lid)
    with open(c["docs"] / ".governance-log.jsonl", "a", encoding="utf-8") as f:
        f.write(_j.dumps({"ts": "2026-10-05T10:00:00+08:00", "commit": "x", "gate": "loop-retro", "kind": "cap-decision", "hard": False,
                          "nodes": [], "note": "人裁決定破例再開一輪看最後修正", "loop": lid, "decision": "extra-round",
                          "rounds": ["r1", "r2", "r3"], "tier": "standard", "cap": 3}) + "\n")
    r = run(c["vault"], "loop", "retro-stats", "--repo", str(c["root"]))
    check("6 retro-stats 前置:列出這個迴圈", "lx" in r.stdout, r.stdout[-300:])
    check("6 retro-stats 不印控制字元", "\x1b" not in r.stdout, repr(r.stdout[-300:]))
    r = run(c["vault"], "doctor", "--verbose")
    check("6 doctor 不印控制字元", "\x1b[31m" not in r.stdout and "lx" in r.stdout, repr(r.stdout[-300:]))


@_cap_real_cutoff
def t_cap_retro_fifo_symlink_not_read():
    """[r1 第 7 組] 回顧檔被換成 FIFO 或符號連結:不跟隨、不卡住,判讀不到(過期)。"""
    import os as _o
    c = _cr_repo()
    _cr_loop(c)
    _cr_decide(c)
    p = _cr_write_retro(c)
    _cr_retro(c, "--record")
    good = p.read_bytes()
    p.unlink()
    _o.mkfifo(p)
    for label, args in (("處置閘", ("loop", "status", "crx", "--disposal", "--spec", str(c["spec"]), "--repo", str(c["root"]))),
                        ("--check", ("loop", "retro", "crx", "--check", "--repo", str(c["root"]))),
                        ("retro-stats", ("loop", "retro-stats", "--repo", str(c["root"])))):
        r = _cr_run_to(c, *args, timeout=15)
        check(f"7 FIFO:{label} 不卡住", r is not None and "Traceback" not in r.stderr, "逾時" if r is None else r.stderr[-300:])
    r = _cr_run_to(c, "canary", "record", "none", "--loop", "crx", "--round", "r4", "--auditor", "s9-sonnet", "--severity", "clean",
                   "--findings", "0", "--report", _sevrep(c["loops"]["crx"]["rdir"]), "--snapshot", str(c["loops"]["crx"]["rdir"] / "snapshot.md"), timeout=15)
    check("7 FIFO:canary record 不卡住、照擋", r is not None and r.returncode == 2, "逾時" if r is None else r.stderr[-300:])
    p.unlink()
    real = c["root"] / "elsewhere.json"
    real.write_bytes(good)
    _o.symlink(real, p)
    r = _cr_gate(c)
    check("7 符號連結不跟隨 → 第八步 ✗", "✗" in _cr_step8(r.stdout), _cr_step8(r.stdout))


@_cap_real_cutoff
def t_cap_retro_record_reads_once():
    """[r1 第 8 組] --record 驗檔與算指紋用同一份位元組:驗完之後檔被改,記下的指紋仍是驗過的那份。"""
    import hashlib as _h, io, contextlib
    c = _cr_repo()
    _cr_loop(c)
    _cr_decide(c)
    p = _cr_write_retro(c)
    want = _h.sha256(p.read_bytes()).hexdigest()
    m = _load_lumos()
    orig = m._cap_retro_check

    def wrapped(*a, **k):
        res = orig(*a, **k)
        p.write_text(p.read_text(encoding="utf-8") + " ", encoding="utf-8")   # 驗完之後有人改了檔
        return res
    m._cap_retro_check = wrapped
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        rc = m.cmd_loop_retro(m.Env(c["vault"]), "crx", record=True, repo=str(c["root"]))
    ev = [e for e in _cr_gov(c, "loop-retro") if e.get("kind") == "recorded"]
    check("8 記下的指紋是驗過的那份位元組", rc == 0 and ev and ev[-1].get("retro_sha256") == want, f"rc={rc} {ev}")


@_cap_real_cutoff
def t_cap_retro_single_fail_banner():
    """[r1 第 10 組/r2 第 7 組] 處置閘的 FAIL 橫幅:正常判完與帳壞提前收尾兩條路輸出同一種格式(真的跑兩條路比輸出),
    而且組字只有一處。"""
    import json as _j, re as _re
    pat = _re.compile(r"^⛔ DISPOSAL GATE FAIL \((?P<loop>[^ :]+)(?: 輪 (?P<rid>[^:]+))?: (?P<fails>[^)]+)\)$")
    c = _cr_repo()
    _cr_loop(c)
    _cr_decide(c)
    normal = next((l for l in _cr_gate(c).stdout.splitlines() if l.startswith("⛔ DISPOSAL GATE FAIL")), "")
    with open(c["docs"] / ".canary-log.jsonl", "a", encoding="utf-8") as f:
        f.write(_j.dumps({"ts": "2026-09-20T11:00:00+08:00", "kind": "none", "loop": "crx", "round": 5, "auditor": "x", "token": "BAD"}) + "\n")
    bad = next((l for l in _cr_gate(c).stdout.splitlines() if l.startswith("⛔ DISPOSAL GATE FAIL")), "")
    mn, mb = pat.match(normal), pat.match(bad)
    check("10 正常路徑的橫幅格式", bool(mn) and mn.group("rid") == "r3" and "跑滿回顧" in mn.group("fails"), normal)
    check("10 帳壞路徑的橫幅同一種格式(只少輪次)", bool(mb) and mb.group("loop") == "crx" and mb.group("rid") is None and mb.group("fails") == "跑滿回顧", bad)
    src = "\n".join(l for l in Path(GRAPHCTL).read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("#"))
    n = src.count("⛔ DISPOSAL GATE FAIL")
    check("10 DISPOSAL GATE FAIL 橫幅只在一處組字", n == 1, f"實際 {n} 處")


@_cap_real_cutoff
def t_cap_retro_next_hint_scope_only():
    """[r1 第 12 組] loop next 只對 cap-decision 收的迴圈(多席帶輪次、新、非 light)印記人裁那行;手冊到頂句標明適用範圍。"""
    import io, contextlib
    c = _cr_repo()
    _cr_loop(c)
    _cr_loop(c, loop="old", ts="2026-08-20T10:00:00+08:00")
    _cr_loop(c, loop="seq", with_round=False)
    _cr_loop(c, loop="lite", tier="light")
    m = _load_lumos()
    env = m.Env(c["vault"])
    with contextlib.redirect_stdout(io.StringIO()):
        got = {lp: " ".join(m._cap_retro_next_lines(env, lp, str(c["root"]))) for lp in ("crx", "old", "seq", "lite")}
    check("12 範圍內的迴圈印記人裁指令", "cap-decision" in got["crx"], got["crx"])
    for lp in ("old", "seq", "lite"):
        check(f"12 {lp} 不在 cap-decision 範圍 → 不叫人記人裁", "cap-decision" not in got[lp], got[lp])
    repo = Path(GRAPHCTL).resolve().parent.parent
    for rel in _CR_MANUALS:
        f = repo / rel
        if f.exists():
            check(f"12 {rel} 到頂句標明多席帶輪次", "多席帶輪次" in _skill_doc_text(repo, rel), rel)


@_cap_real_cutoff
def t_cap_retro_accept_risk_ledger_bad_exit():
    """[r1 第 13 組] accept-risk 而審查帳壞:擋下訊息的出口是修帳或改記 extra-round,不是 --skip(--skip 解不了)。"""
    import json as _j
    c = _cr_repo()
    _cr_loop(c)
    _cr_decide(c, decision="accept-risk", note="人裁接受剩下的風險不再開一輪")
    with open(c["docs"] / ".canary-log.jsonl", "a", encoding="utf-8") as f:
        f.write(_j.dumps({"ts": "2026-09-20T11:00:00+08:00", "kind": "none", "loop": "crx", "round": 5, "auditor": "x", "token": "BAD"}) + "\n")
    r = _cr_record(c, "r4")
    check("13 照擋 cap-ledger-bad", r.returncode == 2 and len(_cr_blocked(c, "cap-ledger-bad")) == 1, r.stderr[-300:])
    check("13 出口講修帳或改記 extra-round,不講 --skip", "extra-round" in r.stderr and "--skip" not in r.stderr, r.stderr[-400:])
    _cr_retro(c, "--skip", "--note", "人裁說帳壞了先跳過回顧再開一輪")
    r = _cr_record(c, "r4")
    check("13 --skip 之後照樣擋(訊息沒說謊)", r.returncode == 2, r.stderr[-300:])


@_cap_real_cutoff
def t_cap_retro_gate_registered_and_close_unaffected():
    """[S14] loop-retro 登記在 _KNOWN_GATES、事件進版控帳(讀側只讀版控帳的理由);有 loop-retro 事件的迴圈 loop list 關門判定不變。"""
    import json as _j
    m = _load_lumos()
    check("S14 loop-retro 在 _KNOWN_GATES", "loop-retro" in m._KNOWN_GATES, "")
    for k in ("cap-decision", "recorded", "skipped"):
        ev = m._gate_event_build("/tmp", "loop-retro", k, "n")
        check(f"S14 loop-retro/{k} 不分流到本機帳(讀側只讀版控帳才對得上)", m._gov_routes_local(ev) is False, str(ev))
    c = _cr_repo()
    _cr_loop(c)

    def listing():
        r = run(c["vault"], "loop", "list", "--all", "--json", "--now", "2026-09-21")
        try:
            d = _j.loads(r.stdout)
        except ValueError:
            return None
        return [(bucket, x.get("open")) for bucket in ("open", "stale", "closed")
                for x in d.get(bucket) or [] if isinstance(x, dict) and x.get("loop") == "crx"]
    before = listing()
    _cr_decide(c)
    _cr_retro(c, "--skip", "--note", "人裁說這次不寫回顧直接再開一輪")
    after = listing()
    check("S14 loop list 前置:列得出這個迴圈", bool(before), str(before))
    check("S14 有 loop-retro 事件後 loop list 的關門判定不變", before == after, f"{before} → {after}")


@_cap_real_cutoff
def t_cap_retro_read_not_owner_ok():
    """[r1 規格問題 1] 讀回顧檔不要求「是自己的檔」:共用機器或 CI 用別的帳號 checkout 時,合格回顧不能被判成過期。
    只要求不跟隨捷徑、是一般檔、≤256KB(捷徑與管線由 t_cap_retro_fifo_symlink_not_read 守)。"""
    import os as _o, io, contextlib
    from unittest import mock as _mock
    c = _cr_repo()
    _cr_loop(c)
    _cr_decide(c)
    _cr_write_retro(c)
    _cr_retro(c, "--record")
    m = _load_lumos()
    env = m.Env(c["vault"])
    me = _o.getuid()
    with _mock.patch.object(_o, "getuid", return_value=me + 4242), contextlib.redirect_stdout(io.StringIO()):
        st = m._cap_retro_status(env, "crx", c["root"])
        raw, err = m._retro_read_bytes(c["loops"]["crx"]["rdir"] / "cap-retro.json")
    check("別人的檔:讀得到位元組", raw is not None and err is None, str(err))
    check("別人的檔:合格回顧判已記回顧(不是過期)", st.get("state") == "recorded", f"{st.get('state')} {st.get('problems')}")


# ── 審查跑滿回顧:代碼審第二輪修正(governance/review-reports/code-審查跑滿回顧/r2-*)──
def _cr_set_field(c, loop, pick, key, val):
    """把審查帳某些列的欄位改掉(json 預設 ensure_ascii,孤立代理字元落成 \\ud800 跳脫)。pick(row)→bool。"""
    import json as _j
    lg = c["docs"] / ".canary-log.jsonl"
    rows = [_j.loads(x) for x in lg.read_text(encoding="utf-8").split("\n") if x.strip()]
    for r in rows:
        if r.get("loop") == loop and pick(r):
            r[key] = val
    lg.write_text("".join(_j.dumps(x) + "\n" for x in rows), encoding="utf-8")


def _cr_run_bytes(c, *args):
    return subprocess.run([sys.executable.encode(), GRAPHCTL.encode(), b"--vault", str(c["vault"]).encode(), *args], capture_output=True)


@_cap_real_cutoff
def t_cap_retro_r2_one_way():
    """[r2 第 1 組] 第二種做法收回:檔尾補換行一支、開檔一支(擁有者檢查變參數)、終端跳脫一支;印給人照貼的指令編號都加引號、控制字元清掉。"""
    import inspect, io, contextlib, tempfile as _tf
    m = _load_lumos()
    src = "\n".join(l for l in Path(GRAPHCTL).read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("#"))
    check("1 讀檔尾最後一個位元組只有一處(既有 _drift_ledger_append 也共用)", src.count("seek(-1") == 0 and src.count("_ledger_tail_needs_newline(") >= 4,
          f"seek(-1 {src.count('seek(-1')} 處;呼叫 {src.count('_ledger_tail_needs_newline(')} 處")
    check("1 _regular_own_fd 有擁有者檢查參數(預設不變)",
          inspect.signature(m._regular_own_fd).parameters.get("require_owner") is not None
          and inspect.signature(m._regular_own_fd).parameters["require_owner"].default is True, "")
    check("1 讀回顧檔不再自己開檔(走 _regular_own_fd)",
          hasattr(m, "_retro_read_bytes") and "os.open(" not in inspect.getsource(m._retro_read_bytes), "")
    check("1 _retro_safe 拿掉,只用 _esc_clean", not hasattr(m, "_retro_safe"), "")
    cleaned = m._esc_clean("a‮b\ud800c\x1b]0;x\x07\x9bd")
    check("1 _esc_clean 清掉雙向覆寫、孤立代理字元、ESC/OSC/C1", all(ch not in cleaned for ch in ("‮", "\ud800", "\x1b", "\x07", "\x9b")), repr(cleaned))
    bidi = "".join(chr(c) for c in list(range(0x202A, 0x202F)) + list(range(0x2066, 0x206A)))
    check("1 _esc_clean 清掉全部雙向覆寫與隔離字元(U+202A–U+202E、U+2066–U+2069)", m._esc_clean("x" + bidi + "y").strip("xy").strip() == "",
          repr(m._esc_clean("x" + bidi + "y")))
    keep = "家庭" + "\U0001F468‍\U0001F469‍\U0001F467" + " a‌b 軟­連 ﻿BOM"
    check("1 _esc_clean 不動 ZWJ 組合表情、零寬非連字、軟連字號、BOM(逐字不變)", m._esc_clean(keep, 400) == keep, repr(m._esc_clean(keep, 400)))
    tmp = Path(_tf.mkdtemp(prefix="gctl-capretro-q-"))
    with contextlib.redirect_stdout(io.StringIO()):
        probs, _, _ = m._cap_retro_check(tmp, "x;touch PWNED", {"rounds": []}, [], None)
    check("1 讀檔失敗訊息裡的指令編號加了引號", any("'x;touch PWNED'" in x for x in probs) and not any("retro x;touch" in x for x in probs), str(probs))
    c = _cr_repo()
    _cr_loop(c)
    _cr_set_field(c, "crx", lambda r: r.get("round") == "r1", "round", "r1\x1b]0;PWNED\x07\x9b2J")
    r = _cr_decide(c)
    check("1 cap-decision 成功訊息不把帳上輪次的控制序列原樣印出", r.returncode == 0 and "\x1b" not in r.stdout and "\x9b" not in r.stdout, repr(r.stdout[-300:]))


@_cap_real_cutoff
def t_cap_retro_r2_unencodable():
    """[r2 第 2 組] 不能編碼成 UTF-8 的字串:--template 的 context 印 null;--write 先編碼成功才建檔(不留 0 位元組殘檔);
    cap-decision / --skip 的 --note 或帳上輪次不能編碼 → 回 2 說哪裡不合格、不寫帳、不丟堆疊。"""
    import json as _j
    c = _cr_repo()
    _cr_loop(c)
    _cr_set_field(c, "crx", lambda r: r.get("round") == "r3", "auditor", "s1\ud800x")
    r = _cr_decide(c)
    check("2 前置:人裁記得進去(輪次正常)", r.returncode == 0, r.stderr[-300:])
    r = _cr_retro(c, "--template")
    try:
        d = _j.loads(r.stdout)
    except ValueError:
        d = {}
    check("2 --template:帳上欄位不能編碼 → context 印 null、不丟堆疊", r.returncode == 0 and "context" in d and d["context"] is None
          and "Traceback" not in r.stderr, r.stdout[-300:] + r.stderr[-300:])
    p = c["loops"]["crx"]["rdir"] / "cap-retro.json"
    r = _cr_retro(c, "--template", "--write")
    ok = p.exists() and p.stat().st_size > 0
    d = _j.loads(p.read_text(encoding="utf-8")) if ok else {}
    check("2 --template --write:建出完整骨架(context null),不留 0 位元組殘檔", r.returncode == 0 and ok and d.get("context") is None
          and "Traceback" not in r.stderr, r.stderr[-300:])
    c2 = _cr_repo()
    _cr_loop(c2)
    _cr_set_field(c2, "crx", lambda r: r.get("round") == "r3", "round", "r3\ud800")
    r = _cr_decide(c2)
    check("2 帳上輪次不能編碼 → cap-decision 回 2、說 UTF-8、不寫帳、不丟堆疊",
          r.returncode == 2 and "UTF-8" in r.stderr and "Traceback" not in r.stderr and not _cr_gov(c2, "loop-retro"), r.stderr[-300:])
    c3 = _cr_repo()
    _cr_loop(c3)
    r = _cr_run_bytes(c3, b"loop", b"cap-decision", b"crx", b"--decision", b"extra-round", b"--note", b"\xff\xfe invalid bytes note here ok",
                      b"--repo", str(c3["root"]).encode())
    err = r.stderr.decode("utf-8", "replace")
    check("2 --note 不能編碼 → cap-decision 回 2、不寫帳、不丟堆疊", r.returncode == 2 and "Traceback" not in err and not _cr_gov(c3, "loop-retro"), err[-300:])
    _cr_decide(c3)
    r = _cr_run_bytes(c3, b"loop", b"retro", b"crx", b"--skip", b"--note", b"\xff\xfe skip note bytes invalid", b"--repo", str(c3["root"]).encode())
    err = r.stderr.decode("utf-8", "replace")
    check("2 --note 不能編碼 → --skip 回 2、不寫帳、不丟堆疊", r.returncode == 2 and "Traceback" not in err
          and not [e for e in _cr_gov(c3, "loop-retro") if e.get("kind") == "skipped"], err[-300:])


@_cap_real_cutoff
def t_cap_retro_r2_write_symlink_dossier():
    """[r2 第 3 組] 卷證資料夾本身是符號連結(或解析後跑出 repo 根)→ --template --write 拒寫、回 2,repo 外不出現檔。"""
    import os as _o, shutil as _sh, tempfile as _tf
    c = _cr_repo()
    _cr_loop(c)
    outside = Path(_tf.mkdtemp(prefix="gctl-capretro-out-")) / "crx"
    rdir = c["loops"]["crx"]["rdir"]
    _sh.move(str(rdir), str(outside))
    _o.symlink(outside, rdir)
    _cr_decide(c)
    r = _cr_retro(c, "--template", "--write")
    check("3 卷證資料夾是符號連結 → 回 2", r.returncode == 2 and "Traceback" not in r.stderr, f"rc={r.returncode} {r.stderr[-300:]}")
    check("3 repo 外沒有建出回顧檔", not (outside / "cap-retro.json").exists(), str(list(outside.iterdir())))


@_cap_real_cutoff
def t_cap_retro_r2_prompt_no_deadend():
    """[r2 第 4 組] 提示不繞圈:狀態「沒有」但回顧檔已在 → 叫人 --check 再 --record;回顧檔位置是資料夾或捷徑 → 叫人移除再 --template --write。
    處置閘、canary 擋下、loop next、doctor、retro-stats 同一支決定。"""
    import os as _o
    c = _cr_repo()
    _cr_loop(c)
    _cr_decide(c)
    p = _cr_write_retro(c)
    c["spec"].write_text(_CR_SPEC_TEXT + "審後又改了一行。\n", encoding="utf-8")

    def outs():
        return {"處置閘": _cr_gate(c).stdout, "canary 擋下": _cr_record(c, "r4").stderr, "loop next": _cr_next(c).stdout,
                "doctor": run(c["vault"], "doctor", "--verbose").stdout,
                "retro-stats": run(c["vault"], "loop", "retro-stats", "--repo", str(c["root"])).stdout}
    for k, o in outs().items():
        check(f"4 回顧檔已在、還沒記:{k} 叫人 --check 再 --record、不叫人 --template --write",
              "--check" in o and "--record" in o and "--template --write" not in o, o[-500:])
    p.unlink()
    p.mkdir()
    for k, o in outs().items():
        check(f"4 回顧檔位置是資料夾:{k} 叫人移除再 --template --write", "移除" in o and "--template --write" in o, o[-500:])
    r = _cr_retro(c, "--check")
    check("4 回顧檔位置是資料夾:--check 也叫人移除", r.returncode == 1 and "移除" in r.stdout, r.stdout[-300:])
    p.rmdir()
    _o.symlink(c["root"] / "nowhere.json", p)
    r = _cr_retro(c, "--check")
    check("4 回顧檔是懸空捷徑:--check 叫人移除", r.returncode == 1 and "移除" in r.stdout, r.stdout[-300:])
    r = _cr_retro(c, "--write")
    check("7 --write 沒帶 --template → 回 2", r.returncode == 2 and "--template" in r.stderr, r.stderr[-300:])


@_cap_real_cutoff
def t_cap_retro_r2_cr_line_endings():
    """[r2 第 5 組] 切行只認 \\r\\n、\\n、\\r:整本只有 \\r 行尾照樣切開;含 U+2028 的列處置閘也不再當壞行(跟 _loop_records 同一套)。"""
    import json as _j
    c = _cr_repo()
    _cr_loop(c)
    lg = c["docs"] / ".canary-log.jsonl"
    lg.write_bytes(lg.read_bytes().replace(b"\n", b"\r"))
    r = _cr_gate(c)
    check("5 只有 \\r 行尾:處置閘照常判(沒人裁 → 過)", r.returncode == 0 and "DISPOSAL GATE PASS" in r.stdout, r.stdout[-300:] + r.stderr[-300:])
    r = _cr_decide(c)
    check("5 只有 \\r 行尾:cap-decision 讀得到三輪", r.returncode == 0, r.stderr[-300:])
    c2 = _cr_repo()
    _cr_loop(c2)
    lg = c2["docs"] / ".canary-log.jsonl"
    rows = [_j.loads(x) for x in lg.read_text(encoding="utf-8").split("\n") if x.strip()]
    rows[0]["note"] = "貼來的" + chr(0x2028) + "文字"
    lg.write_text("".join(_j.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
    r = _cr_gate(c2)
    check("5 含 U+2028 的列:處置閘不當壞行(照常過)", r.returncode == 0 and "DISPOSAL GATE PASS" in r.stdout, r.stdout[-300:] + r.stderr[-300:])


@_cap_real_cutoff
def t_cap_retro_r2_gov_not_regular():
    """[r2 第 6 組] 讀治理帳只讀一般檔:治理帳被換成管線時不卡住。"""
    import os as _o
    c = _cr_repo()
    _cr_loop(c)
    gl = c["docs"] / ".governance-log.jsonl"
    gl.unlink()
    _o.mkfifo(gl)
    r = _cr_run_to(c, "loop", "retro", "crx", "--template", "--repo", str(c["root"]), timeout=15)
    check("6 治理帳是管線:retro 不卡住(當沒有人裁紀錄回 2)", r is not None and r.returncode == 2 and "Traceback" not in r.stderr,
          "逾時" if r is None else r.stderr[-300:])


# ── 審查跑滿回顧:代碼審第三輪修正(governance/review-reports/code-審查跑滿回顧/r3-*)──
def _cr_gov_link(c, target):
    """把治理帳換成指向 target 的符號連結(target 先放治理帳現在的內容)。"""
    import os as _o
    gl = c["docs"] / ".governance-log.jsonl"
    target.write_bytes(gl.read_bytes() if gl.exists() else b"")
    gl.unlink()
    _o.symlink(target, gl)
    return gl


@_cap_real_cutoff
def t_cap_retro_r3_gov_ledger_rule():
    """[r3 第 1 組] 治理帳讀寫同一條規則:路徑某一層是符號連結、解析後不在 repo 裡、不是一般檔(管線、資料夾)或有別的硬連結
    = 帳壞。讀端 fail-closed(帳上已到上限、有卷證的迴圈擋下,不當成沒有人裁);寫端(cap-decision、--record、--skip)回 2、
    一個位元組都不往連結目標寫;擋下事件也不往連結目標寫。帳尾檢查跟著寫入器一起跟隨捷徑(其他閘的寫入器跟隨捷徑寫)。"""
    import os as _o, tempfile as _tf
    m = _load_lumos()
    # A:一開始就是捷徑 → cap-decision 回 2、目標不動(repo 內、repo 外兩種)
    for where in ("inside", "outside"):
        c = _cr_repo()
        _cr_loop(c)
        tgt = (c["root"] / "shared-gov.jsonl") if where == "inside" else (Path(_tf.mkdtemp(prefix="gctl-capretro-gov-")) / "gov.jsonl")
        _cr_gov_link(c, tgt)
        before = tgt.read_bytes()
        r = _cr_decide(c)
        check(f"1 治理帳是捷徑({where}):cap-decision 回 2、說符號連結、目標一個位元組都沒寫",
              r.returncode == 2 and "符號連結" in r.stderr and tgt.read_bytes() == before and "Traceback" not in r.stderr,
              f"rc={r.returncode} {r.stderr[-300:]}")
    # B:記完人裁後才被換成捷徑 → 讀端不當成沒有人裁;三個寫端回 2 不寫;canary 擋下不往目標寫
    c = _cr_repo()
    _cr_loop(c)
    _cr_loop(c, loop="cry", n_rounds=2)
    _cr_decide(c)
    tgt = c["root"] / "shared-gov.jsonl"
    _cr_gov_link(c, tgt)
    before = tgt.read_bytes()
    r = _cr_retro(c, "--template")
    check("1 讀端:--template 回 2 說治理帳壞,不說沒有人裁紀錄", r.returncode == 2 and "治理帳" in r.stderr and "沒有人裁紀錄" not in r.stderr,
          r.stderr[-300:])
    _cr_write_retro(c)
    for args in (("--check",), ("--record",), ("--skip", "--note", "人裁決定這次不寫回顧了喔")):
        r = _cr_retro(c, *args)
        check(f"1 {args[0]}:治理帳是捷徑 → 回 2、目標不動", r.returncode == 2 and "治理帳" in r.stderr and tgt.read_bytes() == before,
              f"rc={r.returncode} {r.stderr[-300:]}")
    n0 = _cr_canary_n(c)
    r = _cr_record(c, "r4")
    check("1 canary record 新一輪:擋下(不當成沒有人裁而放行)、審查帳不多列、擋下事件不往目標寫",
          r.returncode == 2 and "治理帳" in r.stderr and _cr_canary_n(c) == n0 and tgt.read_bytes() == before, f"rc={r.returncode} {r.stderr[-300:]}")
    r = _cr_record(c, "r3", loop="cry")
    check("1 帳上還沒到上限的迴圈(不可能有人裁):照常記", r.returncode == 0, r.stderr[-300:])
    s8 = _cr_step8(_cr_gate(c).stdout)
    check("1 處置閘第八步 ✗(不印 — 沒有人裁紀錄)", "✗" in s8 and "治理帳" in s8, s8)
    o = run(c["vault"], "loop", "retro-stats", "--repo", str(c["root"])).stdout
    check("1 retro-stats 標出治理帳讀不了(r4 起另外報,不當成一個迴圈)", "治理帳讀不了" in o, o[-400:])
    o = run(c["vault"], "doctor", "--verbose").stdout
    check("1 doctor I2 標出治理帳判不了", "治理帳" in o and "判不了" in o, o[-600:])
    # C:管線 → 讀寫都不卡住、canary 擋下
    c = _cr_repo()
    _cr_loop(c)
    _cr_decide(c)
    gl = c["docs"] / ".governance-log.jsonl"
    gl.unlink()
    _o.mkfifo(gl)
    r = _cr_run_to(c, "canary", "record", "none", "--loop", "crx", "--round", "r4", "--auditor", "s9-sonnet", "--severity", "clean",
                   "--findings", "0", "--report", _sevrep(c["loops"]["crx"]["rdir"]), "--snapshot", str(c["loops"]["crx"]["rdir"] / "snapshot.md"),
                   timeout=20)
    check("1 治理帳是管線:canary record 新一輪不卡住、擋下", r is not None and r.returncode == 2 and "治理帳" in r.stderr,
          "逾時" if r is None else r.stderr[-300:])
    r = _cr_run_to(c, "loop", "cap-decision", "crx", "--decision", "extra-round", "--note", "人裁決定破例再開一輪看最後修正",
                   "--repo", str(c["root"]), timeout=20)
    check("1 治理帳是管線:cap-decision 不卡住、回 2", r is not None and r.returncode == 2, "逾時" if r is None else r.stderr[-300:])
    # D:docs 這一層是捷徑(上層)也算帳壞
    c = _cr_repo()
    _cr_loop(c)
    real_docs = c["root"] / "real-docs"
    _o.rename(c["docs"], real_docs)
    _o.symlink(real_docs, c["docs"])
    r = _cr_decide(c)
    check("1 docs 這一層是捷徑:cap-decision 回 2、不寫", r.returncode == 2 and b"loop-retro" not in (real_docs / ".governance-log.jsonl").read_bytes(),
          r.stderr[-300:])
    # E:帳尾檢查跟隨捷徑(其他閘照舊跟隨捷徑寫,目標檔尾缺換行要先補)
    c = _cr_repo()
    tgt = c["root"] / "shared-gov.jsonl"
    gl = _cr_gov_link(c, tgt)
    tgt.write_text('{"gate": "ci", "kind": "ha', encoding="utf-8")
    check("1 帳尾檢查跟隨捷徑:目標缺換行 → True", m._ledger_tail_needs_newline(gl) is True, "")
    ok = m._gate_event(c["root"], "canary", "blocked", "note-x", hard=True)
    lines = tgt.read_text(encoding="utf-8").split("\n")
    check("1 其他閘經捷徑寫入:新事件自成一行(沒黏在半行後面)", ok is True and len(lines) >= 2 and lines[1].startswith('{"ts"'), repr(lines[:3]))
    fifo = c["root"] / "fifo"
    _o.mkfifo(fifo)
    lk = c["root"] / "fifo-link"
    _o.symlink(fifo, lk)
    check("1 帳尾檢查:捷徑指到管線不卡住、回 False", m._ledger_tail_needs_newline(lk) is False, "")


@_cap_real_cutoff
def t_cap_retro_r3_write_path_shared_guard():
    """[r3 第 2 組] --template --write 的落點與讀回顧檔走同一支共用的 _repo_path_unsafe:上層(governance、review-reports)是
    符號連結也擋,不另寫 realpath/startswith 檢查;讀端對同一個落點給同樣的答案。"""
    import os as _o, inspect
    m = _load_lumos()
    src = inspect.getsource(m.cmd_loop_retro)
    check("2 cmd_loop_retro 不再自己算 realpath/startswith", "realpath" not in src and "startswith(os.path" not in src, "")
    for layer in ("governance", "governance/review-reports"):
        c = _cr_repo()
        _cr_loop(c)
        real = c["root"] / ("elsewhere-" + layer.replace("/", "-"))
        lp = c["root"] / layer
        _o.rename(lp, real)
        _o.symlink(real, lp)
        _cr_decide(c)
        r = _cr_retro(c, "--template", "--write")
        check(f"2 {layer} 是捷徑(指 repo 內):--template --write 回 2、不建檔",
              r.returncode == 2 and not list(real.rglob("cap-retro.json")) and "Traceback" not in r.stderr, f"rc={r.returncode} {r.stderr[-300:]}")
        tgt = next(real.rglob("crx"))
        (tgt / "cap-retro.json").write_text(__import__("json").dumps(_cr_retro_doc(c), ensure_ascii=False), encoding="utf-8")
        r = _cr_retro(c, "--check")
        check(f"2 {layer} 是捷徑:讀端同樣不認這個落點(--check 不判合格)", r.returncode != 0, r.stdout[-300:] + r.stderr[-300:])


@_cap_real_cutoff
def t_cap_retro_r3_ledger_lines_everywhere():
    """[r3 第 3 組] 審查帳與治理帳的讀者切行一律走 _ledger_lines(不用 splitlines):原始碼裡沒有對這兩本帳 .splitlines() 的讀法;
    含 U+2028 的列在各讀者眼中都是同一列。"""
    import ast, re as _re, types, json as _j
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    tree = ast.parse(src)
    lines = src.splitlines()
    # 2026-10-19 加嚴(記帳與迴圈工具小修 代碼審 r3 正確性 1、邊界 1、通才 1):原本只抓「帳檔路徑.read_text().splitlines()」這一種字面,
    # 抓不到讀回自驗的 tail = fb.read().decode(...) 再 tail.splitlines()。改成:函式裡提到 JSONL 帳(.jsonl、JSONL、治理帳名常數)的,
    # 對讀進來的內容(read_text(...)、.read()、.decode(...) 的結果,直接接或先存進變數)一律不准 .splitlines()。
    # 例外只收不是帳檔內容的兩處:cmd_canary 的 _itext(intake markdown)、_pull_source_or_abort(比對程式原始檔)。
    led = _re.compile(r"\.jsonl|JSONL|GOV_LOG_NAME|GOV_LOCAL_LOG_NAME")
    allow = {("cmd_canary", "_itext"), ("_pull_source_or_abort", "*")}
    hits = set()
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        body = "\n".join(lines[node.lineno - 1:node.end_lineno])
        if not led.search(body) or (node.name, "*") in allow:
            continue
        if _re.search(r"(\.read_text\([^)]*\)|\.read\(\)|\.decode\([^)]*\))\.splitlines\(", body):
            hits.add(node.name)
        for v in set(_re.findall(r"(\w+)\s*=\s*[^\n]*(?:\.read_text\(|\.read\(\)|\.decode\()", body)):
            if (node.name, v) not in allow and _re.search(r"\b" + _re.escape(v) + r"\.splitlines\(", body):
                hits.add(f"{node.name}:{v}")
    check("3 讀帳檔內容的函式都不用 splitlines 切行(含讀回自驗那種先 decode 再切的)", not hits, ", ".join(sorted(hits)))
    m = _load_lumos()
    c = _cr_repo()
    _cr_loop(c)
    lg = c["docs"] / ".canary-log.jsonl"
    rows = [_j.loads(x) for x in lg.read_text(encoding="utf-8").split("\n") if x.strip()]
    rows[0]["auditor"] = "a" + chr(0x2028) + "b"
    rows.append({"kind": "spec-gate", "loop": "crx", "ts": "2026-09-20T10:00:00+08:00", "note": "x" + chr(0x2029), "door": "light"})
    lg.write_text("".join(_j.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
    (c["docs"] / ".governance-log.jsonl").write_text(
        _j.dumps({"gate": "design-loop", "kind": "converged", "nodes": ["crx"], "note": "y" + chr(0x2028)}, ensure_ascii=False) + "\n",
        encoding="utf-8")
    env = types.SimpleNamespace(vault=c["vault"])
    check("3 _loop_first_ts_key:含 U+2028 的第一列照算", m._loop_first_ts_key(env, "crx") is not None, "")
    by = m._escape_review_rows_by_loop(env)
    check("3 _escape_review_rows_by_loop:三列都在", len(by.get("crx", [])) == 3, str(len(by.get("crx", []))))
    check("3 _spec_gate_latest_records:含 U+2029 的留痕照讀", "crx" in m._spec_gate_latest_records(env), "")
    check("3 _escape_released_loops:治理帳含 U+2028 的 converged 照讀", "crx" in m._escape_released_loops(env, {"crx"}), "")
    r = run(c["vault"], "loop", "verify-progress", "crx", "--json")
    check("3 verify-progress:含 U+2028 的列不當壞行(不回 2)", r.returncode != 2, r.stderr[-300:])


@_cap_real_cutoff
def t_cap_retro_r3_template_escapes():
    """[r3 第 4 組] --template 的標準輸出與 --write 建的檔:從帳上帶來的字串裡的 C1(\\x9b、\\x9c、\\x9d)、雙向覆寫與隔離字元、
    行段分隔字元都以 \\uXXXX 跳脫(JSON 讀回來值不變,rounds 照樣等於人裁紀錄)。"""
    import json as _j
    bad = "\x9d52;c;ZXZpbA==\x9c\x9b31m\u202e\u2066\u2028"
    c = _cr_repo()
    _cr_loop(c)
    _cr_set_field(c, "crx", lambda r: r.get("round") == "r2", "auditor", "s1" + bad)
    _cr_set_field(c, "crx", lambda r: r.get("round") == "r1", "round", "r1\x9b2J\u202e")
    r = _cr_decide(c)
    check("4 前置:人裁記得進去", r.returncode == 0, r.stderr[-300:])
    want = next(e for e in _cr_gov(c, "loop-retro") if e.get("kind") == "cap-decision")["rounds"]
    r = _cr_retro(c, "--template")
    danger = "\x9b\x9c\x9d\u202e\u2066\u2028"
    raw_hits = [repr(ch) for ch in danger if ch in r.stdout]
    check("4 --template 標準輸出不帶原樣的 C1/雙向/分隔字元", r.returncode == 0 and not raw_hits, str(raw_hits))
    try:
        d = _j.loads(r.stdout)
    except ValueError:
        d = {}
    auds = [x.get("auditor") for x in ((d.get("context") or {}).get("reports") or [])]
    check("4 讀回來值不變(context 的 auditor、rounds 等於人裁紀錄)", ("s1" + bad) in auds and d.get("rounds") == want, f"{auds} {d.get('rounds')} {want}")
    p = c["loops"]["crx"]["rdir"] / "cap-retro.json"
    r = _cr_retro(c, "--template", "--write")
    t = p.read_text(encoding="utf-8") if p.exists() else ""
    raw_hits = [repr(ch) for ch in danger if ch in t]
    check("4 --write 建的檔不帶原樣的 C1/雙向/分隔字元", r.returncode == 0 and t and not raw_hits, str(raw_hits))
    check("4 --write 的檔讀回來 rounds 等於人裁紀錄", t and _j.loads(t).get("rounds") == want, t[:200])


@_cap_real_cutoff
def t_cap_retro_r3_prompt_table():
    """[r3 第 5 組] 回顧檔狀態 → 下一步提示:每種狀態給的指令照做之後不會回到同一句提示。"""
    import os as _o, shutil as _sh

    def fresh():
        c = _cr_repo()
        _cr_loop(c)
        _cr_decide(c)
        return c, c["loops"]["crx"]["rdir"] / "cap-retro.json"

    def hints(c):
        return {"處置閘": _cr_gate(c).stdout, "canary 擋下": _cr_record(c, "r4").stderr, "--check": _cr_retro(c, "--check").stdout,
                "--template --write": _cr_retro(c, "--template", "--write").stderr}
    for label, make in (("超過 256KB", lambda p: p.write_bytes(b"x" * 300000)),
                        ("空檔", lambda p: p.write_bytes(b"")),
                        ("建一半", lambda p: p.write_bytes(b'{"version": 1, "lo')),
                        ("根不是物件", lambda p: p.write_bytes(b"[1, 2]"))):
        c, p = fresh()
        make(p)
        for k, o in hints(c).items():
            check(f"5 {label}:{k} 叫人刪除或改名再 --template --write,不叫人再跑 --check",
                  "刪除或改名" in o and "--template --write" in o and "--check 過了" not in o, o[-400:])
        p.unlink()
        r = _cr_retro(c, "--template", "--write")
        check(f"5 {label}:照提示刪掉後 --template --write 建得起來", r.returncode == 0, r.stderr[-300:])
    if hasattr(_o, "getuid") and _o.getuid() != 0:
        c, p = fresh()
        _cr_write_retro(c)
        _o.chmod(p, 0)
        o = _cr_retro(c, "--check").stdout
        check("5 讀不動(權限 000):--check 叫人刪除或改名再 --template --write", "刪除或改名" in o and "--check 過了" not in o, o[-300:])
        _o.chmod(p, 0o644)
    c, p = fresh()
    _cr_write_retro(c)
    _cr_retro(c, "--record")
    p.unlink()
    for k, o in {"處置閘": _cr_gate(c).stdout, "canary 擋下": _cr_record(c, "r4").stderr}.items():
        check(f"5 記過回顧後檔被刪:{k} 叫人 --template --write 重建、不叫人改好現有檔",
              "--template --write" in o and "改好現有" not in o, o[-400:])
    r = _cr_retro(c, "--template", "--write")
    check("5 記過回顧後檔被刪:照提示 --template --write 建得起來", r.returncode == 0, r.stderr[-300:])
    c, p = fresh()
    rdir = c["loops"]["crx"]["rdir"]
    alt = c["root"] / "altdir"
    _sh.move(str(rdir), str(alt))
    _o.symlink(alt, rdir)
    outs = {"處置閘": _cr_gate(c).stdout, "canary 擋下": _cr_record(c, "r4").stderr, "--check": _cr_retro(c, "--check").stdout,
            "loop next": _cr_next(c).stdout, "retro-stats": run(c["vault"], "loop", "retro-stats", "--repo", str(c["root"])).stdout}
    for k, o in outs.items():
        check(f"5 卷證資料夾是捷徑:{k} 不叫人跑會被拒的 --template --write、說資料夾", "--template --write" not in o and "卷證資料夾" in o, o[-400:])
    r = _cr_retro(c, "--skip", "--note", "人裁決定這次不寫回顧了喔")
    check("5 卷證資料夾是捷徑:提示裡的 --skip 走得通", r.returncode == 0, r.stderr[-300:])


@_cap_real_cutoff
def t_cap_retro_r3_writers_portable():
    """[r3 第 6 組] 治理帳三支寫入器遇到不能編碼的字串都回「寫不進去」不丟堆疊;帳尾檢查不用 os.pread(沒有它的平台照常)。"""
    import os as _o
    m = _load_lumos()
    c = _cr_repo()
    gl = c["docs"] / ".governance-log.jsonl"
    gll = c["docs"] / ".governance-local.jsonl"
    gl.write_text('{"gate": "ci"}\n', encoding="utf-8")
    before = gl.read_bytes()
    for label, evs in (("版控帳", [{"gate": "delguard", "kind": "x", "hard": True, "nodes": ["a\udcff"]}]),
                       ("本機帳", [{"gate": "doctor-run", "kind": "ran", "hard": False, "note": "b\ud800"}])):
        try:
            m._append_governance_log(c["vault"], evs)
            err = None
        except Exception as e:
            err = e
        check(f"6 _append_governance_log({label}):不能編碼 → 不丟堆疊、帳不動", err is None and gl.read_bytes() == before
              and not (gll.exists() and b"doctor-run" in gll.read_bytes()), repr(err))
    check("6 _gate_event(版控帳):不能編碼 → False", m._gate_event(c["root"], "canary", "blocked", "x\ud800", hard=True) is False, "")
    check("6 _gate_event(本機帳):不能編碼 → False", m._gate_event(c["root"], "doctor-run", "ran", "x\ud800") is False, "")
    check("6 _local_ledger_append:不能編碼 → False", m._local_ledger_append(gll, "x\ud800\n") is False, "")
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    check("6 原始碼不用 os.pread", "os.pread(" not in src, "")
    p = c["root"] / "half.jsonl"
    p.write_bytes(b'{"a": 1')
    saved = getattr(_o, "pread", None)
    try:
        if saved is not None:
            del _o.pread
        try:
            res = m._ledger_tail_needs_newline(p)
        except AttributeError as e:
            res = e
    finally:
        if saved is not None:
            _o.pread = saved
    check("6 沒有 os.pread 的平台:帳尾檢查照常(缺換行 → True)", res is True, repr(res))


def t_cap_retro_r3_one_way():
    """[r3 第 7 組] 不能編碼的判法只用既有 _fix_bad_strings(_retro_utf8_bad 拿掉;跑滿回顧不把空字元當編碼錯);
    _esc_clean 說明為什麼不用 _PATH_SPECIAL_CATS;骨架 JSON 的跳脫用共用的 _PATH_SPECIAL_CATS。"""
    import inspect
    m = _load_lumos()
    check("7 _retro_utf8_bad 拿掉", not hasattr(m, "_retro_utf8_bad"), "")
    check("7 _fix_bad_strings 能不查空字元(nul=False)", m._fix_bad_strings(["a\x00b"], nul=False) == ""
          and m._fix_bad_strings(["a\ud800"], nul=False) != "" and m._fix_bad_strings(["a\x00b"]) != "", "")
    check("7 _esc_clean 說明寫了為什麼不用 _PATH_SPECIAL_CATS", "_PATH_SPECIAL_CATS" in (m._esc_clean.__doc__ or ""), "")
    check("7 骨架 JSON 跳脫用 _PATH_SPECIAL_CATS", hasattr(m, "_json_text_escaped") and "_PATH_SPECIAL_CATS" in inspect.getsource(m._json_text_escaped), "")


def _cr_ask_count(out):
    """輸出裡叫人記人裁的指令出現幾次(只數指令本身,不數「已有人裁紀錄」這類狀態句)。"""
    return out.count("lumos loop cap-decision")


@_cap_real_cutoff
def t_cap_retro_r4_cap_decision_single_source():
    """[r4 第 1 組] 記人裁的提示只有一處決定(_cap_retro_next_lines),[cap-hint] 的「人裁:」那行就是它:
    loop next 到 cap-reached 只印一次;converged 到上限也印、處置閘也印;已有人裁不再叫人記;治理帳壞不叫人記。"""
    c = _cr_repo()
    _cr_loop(c)
    c["spec"].write_text(_CR_SPEC_TEXT + "審後又改了一行。\n", encoding="utf-8")   # G3 不過 → cap-reached
    r = _cr_next(c)
    check("1 前置:cap-reached", "現在狀態 cap-reached" in r.stdout, r.stdout[-400:])
    check("1 cap-reached:記人裁的指令只印一次", _cr_ask_count(r.stdout) == 1, r.stdout[-900:])
    c2 = _cr_repo()
    _cr_loop(c2)
    r = _cr_next(c2)
    check("1 前置:converged", "現在狀態 converged" in r.stdout, r.stdout[-400:])
    check("1 converged 到上限:記人裁的指令也印(一次)", _cr_ask_count(r.stdout) == 1, r.stdout[-900:])
    r = _cr_gate(c2)
    check("1 處置閘過閘到上限:記人裁的指令也印(一次)", _cr_ask_count(r.stdout) == 1, r.stdout[-900:])
    _cr_decide(c)
    r = _cr_next(c)
    check("1 已有人裁:不再叫人記人裁", _cr_ask_count(r.stdout) == 0 and "已有人裁紀錄" in r.stdout, r.stdout[-900:])
    r = _cr_gate(c)
    check("1 已有人裁(處置閘):不再叫人記人裁", _cr_ask_count(r.stdout) == 0, r.stdout[-900:])
    c3 = _cr_repo()
    _cr_loop(c3)
    _cr_gov_link(c3, c3["root"] / "shared-gov.jsonl")
    for label, out in (("loop next", _cr_next(c3).stdout), ("處置閘", _cr_gate(c3).stdout)):
        check(f"1 治理帳壞({label}):不叫人記人裁(記了也會回 2),改講治理帳",
              _cr_ask_count(out) == 0 and "治理帳" in out, out[-900:])
    import inspect
    m = _load_lumos()
    check("1 [cap-hint] 不自己組記人裁的指令(交給 _cap_retro_next_lines)", "cap-decision" not in inspect.getsource(m._cap_hint_lines)
          and "_cap_retro_next_lines" in inspect.getsource(m._cap_hint_lines), "")


@_cap_real_cutoff
def t_cap_retro_r4_gov_bad_not_a_loop():
    """[r4 第 2 組] 治理帳壞時 retro-stats 與 doctor I2 不把「治理帳」當成一個記了人裁的迴圈,另外報治理帳讀不了。"""
    import json as _j
    c = _cr_repo()
    _cr_loop(c)
    _cr_gov_link(c, c["root"] / "shared-gov.jsonl")
    r = run(c["vault"], "loop", "retro-stats", "--json", "--repo", str(c["root"]))
    d = _j.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
    check("2 retro-stats --json:totals.loops 不被灌 1", d.get("totals", {}).get("loops") == 0 and not d.get("loops"), r.stdout[-400:])
    check("2 retro-stats --json:另外報治理帳讀不了", bool(d.get("gov_error")) and "治理帳" in d.get("gov_error", ""), r.stdout[-400:])
    r = run(c["vault"], "loop", "retro-stats", "--repo", str(c["root"]))
    check("2 retro-stats 文字:講治理帳讀不了,不說有 1 個迴圈",
          "治理帳讀不了" in r.stdout and "迴圈 1 個" not in r.stdout and "(治理帳)" not in r.stdout, r.stdout[-400:])
    r = run(c["vault"], "doctor", "--verbose")
    i2 = r.stdout[r.stdout.find("I2"):][:800]
    check("2 doctor I2:講治理帳讀不了,不列假迴圈", "治理帳讀不了" in i2 and "(治理帳)" not in i2, i2)


@_cap_real_cutoff
def t_cap_retro_r4_round_id_escaped():
    """[r4 第 3 組] 帳上的輪次編號與迴圈編號印到終端前先過 _esc_clean:[cap-hint] 的每輪那行、處置閘 FAIL 橫幅。"""
    import io, contextlib
    m = _load_lumos()
    bad = ["r1\x1b]0;PWNED\x07", "r2\x9b31m", "r3\u202e"]
    rows = _cap_rows([(5, "major", [5]), (3, "major", [3]), (1, "major", [1])])
    for r in rows:
        r["round"] = {"r1": bad[0], "r2": bad[1], "r3": bad[2]}[r["round"]]
    txt = "\n".join(m._cap_hint_lines(m._cap_hint(rows)))
    check("3 [cap-hint] 每輪那行不帶 ESC、C1、雙向字元", not any(ch in txt for ch in ("\x1b", "\x07", "\x9b", "\u202e")), repr(txt))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        m._disposal_fail_banner("crx\x1b[2J", bad[0], ["G3"])
        m._disposal_fail_banner("cry\x9b1m", None, ["跑滿回顧"])
    out = buf.getvalue()
    check("3 處置閘 FAIL 橫幅:編號與輪次不帶 ESC、C1", not any(ch in out for ch in ("\x1b", "\x07", "\x9b")) and out.count("DISPOSAL GATE FAIL") == 2, repr(out))


@_cap_real_cutoff
def t_cap_retro_r4_gov_unreadable_hint():
    """[r4 第 4 組] 治理帳是一般檔但讀不動(權限)時,出口提示講權限,不只叫人換回一般檔;捷徑仍叫人換回一般檔。"""
    import os as _o
    if hasattr(_o, "geteuid") and _o.geteuid() == 0:
        check("4 root 讀得動任何檔,略過", True, "")
        return
    m = _load_lumos()
    c = _cr_repo()
    _cr_loop(c)
    _cr_decide(c)
    gl = c["docs"] / ".governance-log.jsonl"
    _o.chmod(gl, 0)
    try:
        hint = m._cap_retro_fix_cmd(c["root"], "crx", "gov-bad")
        g = _cr_gate(c).stdout
        rec = _cr_record(c, "r4").stderr
    finally:
        _o.chmod(gl, 0o644)
    check("4 讀不動:出口提示講權限", "權限" in hint, hint)
    check("4 讀不動:處置閘的出口講權限", "權限" in g, g[-600:])
    check("4 讀不動:canary 擋下的出口講權限", "權限" in rec, rec[-600:])
    c2 = _cr_repo()
    _cr_loop(c2)
    _cr_gov_link(c2, c2["root"] / "shared-gov.jsonl")
    hint = m._cap_retro_fix_cmd(c2["root"], "crx", "gov-bad")
    check("4 捷徑:仍叫人換回一般檔", "一般檔" in hint, hint)


def t_cap_retro_r4_gov_batch_skips_bad():
    """[r4 第 5 組] _append_governance_log 一筆不能編碼時只略過那一筆,同一批其他事件照寫,並在 stderr 講一句。"""
    import io, contextlib, json as _j
    m = _load_lumos()
    c = _cr_repo()
    gl = c["docs"] / ".governance-log.jsonl"
    evs = [{"gate": "check-s", "kind": "warned", "hard": True, "nodes": ["good-node"]},
           {"gate": "check-s", "kind": "warned", "hard": True, "nodes": ["bad\udcffnode"]}]
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        m._append_governance_log(c["vault"], evs)
    rows = [_j.loads(x) for x in gl.read_text(encoding="utf-8").split("\n") if x.strip()]
    check("5 好的那筆照寫", [r.get("nodes") for r in rows] == [["good-node"]], repr(rows))
    check("5 壞的那筆略過時講一句", "略過" in err.getvalue() and "1 筆" in err.getvalue(), err.getvalue())
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        m._append_governance_log(c["vault"], [{"gate": "doctor-run", "kind": "ran", "hard": False, "note": "x\ud800"},
                                              {"gate": "doctor-run", "kind": "ran", "hard": False, "note": "ok"}])
    gll = c["docs"] / ".governance-local.jsonl"
    check("5 本機帳也只略過壞的那筆", gll.exists() and gll.read_text(encoding="utf-8").count("doctor-run") == 1
          and "略過" in err.getvalue(), err.getvalue())


def _fc_preflight_probe(case):
    """真實 CLI、隔離工作樹與 runner 日誌；不從摘要文字猜是否執行。"""
    import json as _j
    extra = "\ndef t_inv_cap():\n    assert " + ("False" if case == "bound-red" else "prod.clamp(9) == 5") + "\n"
    extra += "\ndef t_expected_failure():\n    assert False\n"
    root, vault, base, _head = _fc_env(contract=True, tests_extra=extra,
        base_files={"run.py": _FC_RUNNER.replace("cwd={os.getcwd()} link=", "method={name} cwd={os.getcwd()} link=")})
    if case == "command":
        cp = root / ".lumos" / "config.json"
        cfg = _j.loads(cp.read_text())
        cfg["test"]["run_cmd"] = "python3 run.py -k t_clamp_cap"
        cp.write_text(_j.dumps(cfg))
        _fc_git(root, "add", ".lumos/config.json")
        _fc_git(root, "commit", "-qm", "fixture without method placeholder")
    _fc_ledger(root, vault)
    rnd = "r1"
    group = _fc_group()
    if case == "repeat":
        _fc_record(root, base, [group])
        _fc_ledger(root, vault, rnd="r2", findings="g1", folded="g1", sevs={"g1": "major"})
        rnd, group = "r2", _fc_group(findings=["g1"])
    elif case == "record":
        group = _fc_group(cat="invalid-category")
    elif case == "mixed":
        group = _fc_group(cat="invalid-category", tests=["t_clamp_cap", "t_missing_method"])
    elif case == "missing":
        group = _fc_group(tests=["t_missing_method"])
    elif case == "test-red":
        group = _fc_group(tests=["t_expected_failure"])
    _fc_record(root, base, [group], rnd=rnd)
    log = root / "runner-executions.txt"
    result = _fc_check(root, vault, "--json", rnd=rnd, env_extra={"FC_LOG": str(log)})
    data = _j.loads(result.stdout.strip().splitlines()[-1])
    executed = log.read_text().splitlines() if log.exists() else []
    launches = len(executed)
    methods = [line.split()[0].removeprefix("method=") for line in executed]
    events = _fc_events(root)
    check(f"前置 {case}:恰好一筆事件", len(events) == 1, str(events))
    check(f"前置 {case}:隔離工作樹已清理",
          _fc_git(root, "worktree", "list", "--porcelain").stdout.count("worktree ") == 1)
    return result, data, launches, events, methods, (root, vault)


def _fc_preflight_assert_stopped(case, expected):
    result, data, launches, events, _methods, _context = _fc_preflight_probe(case)
    check(f"前置 {case}:保持回 1 與失敗", result.returncode == 1 and data["passed"] is False, result.stdout)
    check(f"前置 {case}:收齊便宜錯誤", set(data["failed"]) == set(expected), str(data["failed"]))
    check(f"前置 {case}:零測試 runner 啟動", launches == 0, str(launches))
    check(f"前置 {case}:明示未執行而非通過",
          any("修正測試" in n and "合約測試" in n and "未執行" in n and "重跑" in n for n in data["notes"]), str(data["notes"]))
    check(f"前置 {case}:事件只記 warned", len(events) == 1 and events[0]["kind"] == "warned", str(events))


def t_fix_check_preflight_record_stops_runners():
    """[S1] 混合靜態錯誤收齊後失敗，不能先執行有效方法與合約。"""
    _fc_preflight_assert_stopped("record", ("record",))
    _fc_preflight_assert_stopped("mixed", ("record", "tests-exist"))


def t_fix_check_preflight_repeat_stops_runners():
    """[S2] 同類 major 缺原因說明時，先停而非跑完才回報。"""
    _fc_preflight_assert_stopped("repeat", ("repeat",))


def t_fix_check_preflight_missing_stops_runners():
    """[S3] 方法不存在不能繼續啟動合約 runner。"""
    _fc_preflight_assert_stopped("missing", ("tests-exist",))


def t_fix_check_preflight_command_stops_runners():
    """[S4] 命令無方法占位符是配置錯誤，零執行且仍失敗。"""
    _fc_preflight_assert_stopped("command", ("tests-green",))


def t_fix_check_preflight_valid_still_runs():
    """[S5] 前置全過仍跑兩段；真紅不能被順序優化隱藏。"""
    for case, expected in (("valid", ()), ("test-red", ("tests-green",)), ("bound-red", ("bound-tests",))):
        result, data, launches, events, methods, _context = _fc_preflight_probe(case)
        check(f"有效 {case}:兩段 runner 都啟動", launches == 2, str(launches))
        wanted = ["t_expected_failure" if case == "test-red" else "t_clamp_cap", "t_inv_cap"]
        check(f"有效 {case}:兩段各執行自己的方法", methods == wanted, str(methods))
        check(f"有效 {case}:保持綠紅判定", result.returncode == bool(expected)
              and data["passed"] is (not expected) and set(data["failed"]) == set(expected), str(data))
        check(f"有效 {case}:事件保持原判定", len(events) == 1
              and events[0]["kind"] == ("warned" if expected else "passed"), str(events))
        check(f"有效 {case}:沒有未執行提示", not any("前置檢查失敗" in n for n in data["notes"]), str(data["notes"]))


def t_fix_check_preflight_not_run_is_durable():
    """[S6] 同一失敗種類也能區分未執行；歷史列保持未知且壞型別不消費。"""
    import contextlib as _ctx
    import io as _io
    import json as _j
    from unittest import mock as _mock
    m = _load_lumos_module()
    for case, wanted in (("record", ["tests-green", "bound-tests"]), ("valid", [])):
        _result, data, _launches, events, _methods, (root, vault) = _fc_preflight_probe(case)
        check(f"留痕 {case}:JSON 明示兩段狀態", data.get("not_run_items") == wanted, str(data))
        check(f"留痕 {case}:治理事件同樣持久保存", len(events) == 1
              and events[0].get("not_run_items") == wanted, str(events))
        legacy = dict(events[0])
        legacy.pop("not_run_items", None)
        legacy["token"] += "-legacy"
        broken = dict(events[0], not_run_items="wrong-type", token=events[0]["token"] + "-bad")
        lp = root / "docs" / ".governance-log.jsonl"
        with lp.open("a") as fh:
            fh.write(_j.dumps(legacy) + "\n" + _j.dumps(broken) + "\n")
        with _mock.patch.object(m, "_render_gov_stats") as render, _ctx.redirect_stdout(_io.StringIO()):
            rc = m.cmd_gov(m.Env(vault), stats=True)
        rows = render.call_args.args[0] if render.called else []
        projected = [r for r in rows if r.get("gate") == "fix-check"]
        check(f"留痕 {case}:舊列可讀、壞型別列略過", rc == 0 and len(projected) == 2, str(projected))
        values = {r.get("token"): r.get("not_run_items") for r in projected}
        check(f"留痕 {case}:mapper 保留新欄位而舊欄未知",
              values.get(events[0]["token"]) == wanted and values.get(legacy["token"]) is None, str(values))


def _physical_ref_fixture(root, text):
    """真實 Git 來源；所有變動只在呼叫者的臨時目錄。"""
    (root / "src").mkdir(exist_ok=True)
    (root / "src" / "sample.py").write_bytes(text.encode("utf-8"))
    commands = (("init", "-q"), ("add", "src/sample.py"),
                ("-c", "user.name=Reference fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "-qm", "reference source"))
    import os
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0")
    hooks = root / ".fixture-hooks"
    hooks.mkdir()
    git = ["git", "-c", "core.hooksPath=" + str(hooks), "-c", "commit.gpgSign=false", "-C", str(root)]
    for args in commands:
        subprocess.run([*git, *args], check=True, capture_output=True, env=env, timeout=8)
    return subprocess.check_output([*git, "rev-parse", "HEAD"], text=True, env=env, timeout=8).strip()


def t_refcheck_physical_unicode():
    """[S1] 非來源換行的八種分隔符不得製造錯引文或不存在的第三行。"""
    m = _load_lumos_module()
    for sep in ("\v", "\f", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029"):
        with tempfile.TemporaryDirectory(prefix="gctl-ref-physical-") as d:
            root = Path(d)
            first, last = f"text = '{sep}'", "value = 1"
            text = first + "\n" + last + "\n"
            compile(text, "sample.py", "exec")
            head = _physical_ref_fixture(root, text)
            check(f"來源 {sep!r}:前置有效 Python 且僅兩個 LF", text.count("\n") == 2)
            for pin in (None, head):
                label = f"來源 {sep!r} {pin or 'worktree'}"
                check(label + ":第二行引文正確", m._validate_repo_ref(root, "src/sample.py", "2", at_sha=pin) == ("ok", last))
                check(label + ":第三行超界", m._validate_repo_ref(root, "src/sample.py", "3", at_sha=pin) == ("line_out_of_range", ""))
                check(label + ":合法範圍保留首尾", m._validate_repo_ref(root, "src/sample.py", "1-2", at_sha=pin) == ("ok", first + "\n…\n" + last))
                check(label + ":跨到第三行超界", m._validate_repo_ref(root, "src/sample.py", "1-3", at_sha=pin) == ("line_out_of_range", ""))


def t_refcheck_physical_cli():
    """[S2] 真實 CLI 的普通及釘版引用均拒絕 phantom 座標，合法引用保持綠。"""
    import json as _j
    with tempfile.TemporaryDirectory(prefix="gctl-ref-cli-") as d:
        root = Path(d)
        head = _physical_ref_fixture(root, "text = '\u2028'\nvalue = 1\n")
        spec = root / "report.md"
        for pin in ("", "@" + head):
            for line, expected_rc, expected_status in (("2", 0, "ok"), ("3", 1, "line_out_of_range")):
                spec.write_text(f"file: `src/sample.py{pin}:{line}`\n", encoding="utf-8")
                result = run(root, "refcheck", str(spec), "--repo", str(root), "--json")
                data = _j.loads(result.stdout)
                check(f"CLI {pin or 'worktree'}:{line}:返回碼", result.returncode == expected_rc, result.stdout + result.stderr)
                claims = data["claims"]
                check(f"CLI {pin or 'worktree'}:{line}:狀態與統計", len(claims) == 1 and claims[0]["status"] == expected_status
                      and data["out_of_range"] == expected_rc, str(data))
                if line == "2":
                    check(f"CLI {pin or 'worktree'}:合法引文", claims[0]["excerpt"] == "value = 1", str(claims))


def t_refcheck_physical_dispositions():
    """[S3] 真實表態路徑證據消費端跟共用引用入口一致。"""
    m = _load_lumos_module()
    with tempfile.TemporaryDirectory(prefix="gctl-ref-disp-") as d:
        root = Path(d)
        head = _physical_ref_fixture(root, "text = '\u2029'\nvalue = 1\n")
        check("表態前置:合法第二行通過", m._dispositions_check_path_line(root, head, "src/sample.py:2") == (True, ""))
        ok, reason = m._dispositions_check_path_line(root, head, "src/sample.py:3")
        check("表態第三行:拒絕並說明超界", ok is False and "行號超出" in reason, reason)


def t_refcheck_physical_legacy():
    """[S4] 保留文字讀取層、空行、末尾、BOM、無行號與目錄的原本邊界。"""
    m = _load_lumos_module()
    cases = (("空檔", "", []), ("空行", "\n", [""]),
             ("末尾空白行", "a = 1\n\n", ["a = 1", ""]),
             ("中間空白行", "a = 1\n\nb = 2\n", ["a = 1", "", "b = 2"]),
             ("沒有末尾換行", "a = 1", ["a = 1"]),
             ("常見雙字元換行", "a = 1\r\nb = 2\r\n", ["a = 1", "b = 2"]),
             ("原有單字元正規化", "a = 1\rb = 2\r", ["a = 1", "b = 2"]),
             ("BOM", "\ufeffa = 1\nb = 2\n", ["a = 1", "b = 2"]))
    for label, text, expected in cases:
        with tempfile.TemporaryDirectory(prefix="gctl-ref-legacy-") as d:
            root = Path(d)
            head = _physical_ref_fixture(root, text)
            for pin in (None, head):
                lines = expected[:]
                if label == "BOM" and pin:
                    lines[0] = "\ufeff" + lines[0]  # 釘版讀法既有行為；不額外改解碼政策。
                if label == "中間空白行":
                    check(f"邊界 {label} {pin}:第二行確為空白", m._validate_repo_ref(root, "src/sample.py", "2", at_sha=pin) == ("ok", ""))
                if lines:
                    check(f"邊界 {label} {pin}:最後一行", m._validate_repo_ref(root, "src/sample.py", str(len(lines)), at_sha=pin) == ("ok", lines[-1]))
                check(f"邊界 {label} {pin}:下一行超界", m._validate_repo_ref(root, "src/sample.py", str(len(lines) + 1), at_sha=pin) == ("line_out_of_range", ""))
                check(f"邊界 {label} {pin}:反向範圍", m._validate_repo_ref(root, "src/sample.py", "2-1", at_sha=pin) == ("line_out_of_range", ""))
                check(f"邊界 {label} {pin}:缺檔", m._validate_repo_ref(root, "src/missing.py", "1", at_sha=pin)[0] == "missing")
                check(f"邊界 {label} {pin}:目錄不改語義", m._validate_repo_ref(root, "src", "999", at_sha=pin)
                      == (("line_out_of_range", "") if pin else ("ok", "")))
                check(f"邊界 {label} {pin}:無行號不改語義", m._validate_repo_ref(root, "src/sample.py", "", at_sha=pin) == ("ok", ""))


def t_refcheck_physical_fixture_isolated():
    """[S5] 臨時來源提交不受使用者 hooks、簽章與 Git 環境注入影響。"""
    import os
    import shlex
    from unittest.mock import patch
    with tempfile.TemporaryDirectory(prefix="gctl-ref-fixture-control-") as d:
        parent = Path(d)
        hooks = parent / "user-hooks"
        hooks.mkdir()
        marker = parent / "user-setting-ran"
        hook = hooks / "pre-commit"
        hook.write_text("#!/bin/sh\nprintf hook > " + shlex.quote(str(marker)) + "\n")
        hook.chmod(0o755)
        signer = parent / "signer"
        signer.write_text("#!/bin/sh\nprintf signer > " + shlex.quote(str(marker)) + "\nexit 31\n")
        signer.chmod(0o755)
        config = parent / "user.gitconfig"
        config.write_text(f"[core]\n hooksPath = {hooks}\n[commit]\n gpgSign = true\n[gpg]\n program = {signer}\n")
        root = parent / "source"
        root.mkdir()
        poisoned = {"GIT_CONFIG_GLOBAL": str(config), "GIT_CONFIG_NOSYSTEM": "1"}
        with patch.dict(os.environ, poisoned):
            try:
                head = _physical_ref_fixture(root, "a = 1\nb = 2\n")
            except subprocess.CalledProcessError as e:
                check("來源 fixture:不應被使用者簽章或hook阻擋", False, str(e))
                return
            check("來源 fixture:確實完成來源提交", len(head) == 40 and (root / ".git").is_dir())
            check("來源 fixture:使用者hook與簽章均未執行", not marker.exists())
            check("來源 fixture:父程序的設定不改寫", os.environ["GIT_CONFIG_GLOBAL"] == str(config))
        check("來源 fixture:只提交指定來源", subprocess.check_output(["git", "-C", str(root), "ls-tree", "--name-only", "-r", head], text=True, timeout=8).strip() == "src/sample.py")
