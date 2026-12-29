# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_141_fix_recheck:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 末輪修補複看(Projects/末輪修補複看_計劃)──
_FRC_TS = "2026-12-10T10:00:00+08:00"
_FRC_SINCE = "2026-12-01"
_FRC_DECIDE_TS = "2026-12-11T10:00:00+08:00"   # 晚於造帳時間


def _frc_on(fn):
    """測試總檔預設把末輪修補複看的生效日設成 9999;這幾支跑的期間改回一個早於造帳時間的日子,跑完還原。"""
    import functools

    @functools.wraps(fn)
    def _w(*a, **k):
        old = _os_mod.environ.get("LUMOS_FIX_RECHECK_SINCE")
        _os_mod.environ["LUMOS_FIX_RECHECK_SINCE"] = _FRC_SINCE
        try:
            return fn(*a, **k)
        finally:
            if old is None:
                _os_mod.environ.pop("LUMOS_FIX_RECHECK_SINCE", None)
            else:
                _os_mod.environ["LUMOS_FIX_RECHECK_SINCE"] = old
    return _cap_real_cutoff(_w)


def _frc_add(c, loop, rnd, sev, folded, auditor="s1-sonnet", tier="standard", ts=_FRC_TS):
    """記一席:folded 是折入條數;None=不是載體(只報發現、沒記處置)。報告與快照是真檔,處置閘讀得過。"""
    import json as _j, hashlib as _h
    root = c["root"]
    rdir = root / "governance" / "review-reports" / loop
    rdir.mkdir(parents=True, exist_ok=True)
    snap = rdir / "snapshot.md"
    snap.write_text(c["spec"].read_text(encoding="utf-8"), encoding="utf-8")
    rpt = rdir / f"{rnd}-{auditor}.md"
    rpt.write_text(_CR_REPORT.replace("severity: minor", f"severity: {sev}"), encoding="utf-8")
    row = {"ts": ts, "kind": "none", "loop": loop, "round": rnd, "auditor": auditor, "token": f"{loop}-{rnd}-{auditor}",
           "severity": sev, "findings": 1, "tier": tier, "result_sha256": c["hsp"], "reviewed_sha256": c["hsp"],
           "spec_path": str(c["spec"].relative_to(root)),
           "report_path": str(rpt.relative_to(root)), "report_sha256": _h.sha256(rpt.read_bytes()).hexdigest(),
           "snapshot_path": str(snap.relative_to(root)), "snapshot_sha256": _h.sha256(snap.read_bytes()).hexdigest()}
    if folded is not None:
        ids = [f"{rnd}-f{i}" for i in range(1, folded + 1)]
        row.update(findings_set=ids or [f"{rnd}-f1"], folded_set=ids, accepted_set=[] if ids else [f"{rnd}-f1"], refuted_set=[])
        if not ids:
            row["accept_reasons"] = {f"{rnd}-f1": "這一條附理由放行"}
    with open(c["docs"] / ".canary-log.jsonl", "a", encoding="utf-8") as f:
        f.write(_j.dumps(row, ensure_ascii=False) + "\n")
    c["loops"].setdefault(loop, {"rdir": rdir, "rows": []})["rows"].append(row)
    return row


def _frc_repo(rounds, loop="code-x", tier="standard", ts=_FRC_TS):
    """rounds:每輪 (最高嚴重度, 折入條數或 None)。"""
    c = _cr_repo()
    for i, (sev, folded) in enumerate(rounds, 1):
        _frc_add(c, loop, f"r{i}", sev, folded, tier=tier, ts=ts)
    return c


def _frc_freeze(c, loop="code-x"):
    """手寫一份代表現帳、結果為過的判定檔(指紋照規格用原始行直接算,不呼叫被測程式)。"""
    lines = [ln for ln in (c["docs"] / ".canary-log.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    _clp_verdict(c["root"], loop, lines, rnd=c["loops"][loop]["rows"][-1]["round"])


def _frc_pass(c, loop="code-x"):
    _frc_freeze(c, loop)
    return _clp_pass(c["root"], "--loop", loop)


def _frc_next(c, *args, loop="code-x", spec=True):
    return run(c["vault"], "loop", "next", loop, *(["--spec", str(c["spec"])] if spec else []), "--repo", str(c["root"]), *args)


def _frc_decide(m, c, loop="code-x"):
    """直接問決定函式 → (結論, 原因碼)。m 由呼叫端載入一次(重載一次要好幾秒,一支測試裡要問二十幾次)。"""
    d = m._fix_recheck_decide(c["root"], loop, c["loops"][loop]["rows"])
    return d["verdict"], d["why"]


def _frc_marks(c, kind="converged"):
    return [e for e in _cr_gov(c, "design-loop") if e.get("kind") == kind]


_FRC_THREE = (("major", 2), ("major", 1), ("major", 1))
_FRC_FOUR = (*_FRC_THREE, ("major", 1))


@_frc_on
def t_fix_recheck_pass_blocks():
    """[S1] 三輪、第 3 輪重大問題才修掉 → 記通過擋下、不留痕,講最後那次修補沒人看過並附開下一輪的指令。
    應抓到:拿掉記通過那道檢查,最後一輪修完就直接算審完。"""
    c = _frc_repo(_FRC_THREE)
    r = _frc_pass(c)
    _clp_blocked("末輪修補沒人看", c["root"], r, "最後那次修補", "沒有人看過", "lumos loop next code-x --spec", "skip")


@_frc_on
def t_fix_recheck_pass_after_clean_round():
    """[S2] 再記一輪只有 minor 的第 4 輪並重新凍結 → 放行、有留痕。應抓到:複看完還出不去的死路。"""
    c = _frc_repo(_FRC_THREE)
    check("S2 前置:第 3 輪時擋著", _frc_pass(c).returncode == 2, "")
    _frc_add(c, "code-x", "r4", "minor", 1)
    r = _frc_pass(c)
    check("S2 複看輪只有小問題 → rc0", r.returncode == 0, r.stderr[-400:])
    check("S2 有放行事件", any(e.get("kind") == "passed" for e in _clp_events(c["root"])), str(_clp_events(c["root"]))[-300:])


@_frc_on
def t_fix_recheck_accept_risk_passes():
    """[S3] 最新人裁是涵蓋第 3 輪的接受風險 → 放行;只涵蓋到第 2 輪的不算。"""
    c = _frc_repo(_FRC_THREE)
    r = _cr_decide(c, loop="code-x", decision="accept-risk", note="人裁接受最後一輪修補的風險")
    check("S3 前置:人裁記得進去", r.returncode == 0, r.stderr[-300:])
    r = _frc_pass(c)
    check("S3 接受風險涵蓋最後一輪 → rc0", r.returncode == 0, r.stderr[-400:])
    check("S3 放行時講明那次修補沒人看過", "沒有人看過" in r.stdout, r.stdout[-400:])
    check("S3 放行時補寫收斂記號,逃逸統計才算得到這個迴圈", [e.get("nodes") for e in _frc_marks(c)] == [["code-x"]], str(_frc_marks(c)))
    c = _frc_repo(_FRC_THREE)
    _cr_decide_at(c, _FRC_DECIDE_TS, "code-x", "accept-risk", ["r1", "r2"])
    check("S3 人裁沒涵蓋最後一輪 → 照擋、不寫收斂記號", _frc_pass(c).returncode == 2 and _frc_marks(c) == [], str(_frc_marks(c)))


@_frc_on
def t_fix_recheck_decide_table():
    """[S4] 決定函式對〈做法〉第一張表逐列回結論。每列一組,判準直接抄計劃的表。"""
    m = _load_lumos()

    def one(name, rounds, want, prep=None, **kw):
        c = _frc_repo(rounds, **kw)
        if prep:
            prep(c)
        got = _frc_decide(m, c, kw.get("loop", "code-x"))
        check(f"S4 {name} → {want}", got[0] == want, str(got))

    def rows_of(c, loop="code-x"):
        return c["loops"][loop]["rows"]

    one("設計審編號", _FRC_THREE, "not-applicable", loop="plan-x")
    one("有列沒帶輪次", _FRC_THREE, "not-applicable", prep=lambda c: rows_of(c)[1].pop("round"))
    one("light 分級", _FRC_THREE, "not-applicable", tier="light")
    one("有列沒帶輪次而且時間壞掉", _FRC_THREE, "not-applicable", prep=lambda c: (rows_of(c)[1].pop("round"), rows_of(c)[1].update(ts="昨天")))
    one("light 而且時間壞掉", _FRC_THREE, "not-applicable", tier="light", prep=lambda c: rows_of(c)[1].update(ts="昨天"))
    for bad in ("昨天", 5, None):
        c = _frc_repo(_FRC_THREE)
        rows_of(c)[1]["ts"] = bad
        check(f"S4 時間讀不動({bad!r})→ 判不了、原因講時間", _frc_decide(m, c) == ("undecidable", "time"), str(_frc_decide(m, c)))
    one("最早一筆早於生效日", _FRC_THREE, "not-applicable", prep=lambda c: rows_of(c)[1].update(ts="2026-11-30T10:00:00+08:00"))
    one("輪次順序亂了", _FRC_THREE, "undecidable", prep=lambda c: rows_of(c)[2].update(round="r1"))
    one("最後一輪只有小問題", (*_FRC_THREE[:2], ("minor", 1)), "not-needed")
    one("最後一輪 minor 折 3", (*_FRC_THREE[:2], ("minor", 3)), "not-needed")
    one("最後一輪 major 折 0", (*_FRC_THREE[:2], ("major", 0)), "not-needed")
    one("最後一輪 blocker 折 1", (*_FRC_THREE[:2], ("blocker", 1)), "recheck")
    one("載體還沒記", (*_FRC_THREE[:2], ("major", None)), "recheck")
    one("第一輪就要複看", (("major", 1),), "recheck")
    one("剛好到上限", _FRC_THREE, "recheck")
    one("接受風險涵蓋最後一輪", _FRC_FOUR, "accepted", prep=lambda c: _cr_decide_at(c, _FRC_DECIDE_TS, "code-x", "accept-risk", ["r1", "r2", "r3", "r4"]))
    one("再開一輪涵蓋最後一輪", _FRC_FOUR, "recheck", prep=lambda c: _cr_decide_at(c, _FRC_DECIDE_TS, "code-x", "extra-round", ["r1", "r2", "r3", "r4"]))
    one("人裁只涵蓋較早的輪", _FRC_FOUR, "needs-decision", prep=lambda c: _cr_decide_at(c, _FRC_DECIDE_TS, "code-x", "extra-round", ["r1", "r2", "r3"]))
    one("超過上限沒有人裁", _FRC_FOUR, "needs-decision")

    def decision_then_other(c):
        import json as _j
        _cr_decide_at(c, _FRC_DECIDE_TS, "code-x", "extra-round", ["r1", "r2", "r3", "r4"])
        with open(c["docs"] / ".governance-log.jsonl", "a", encoding="utf-8") as f:
            f.write(_j.dumps({"ts": "2026-12-11T11:00:00+08:00", "gate": "loop-retro", "kind": "retro-skipped", "loop": "code-x"}) + "\n")
    one("人裁後面還有別種事件", _FRC_FOUR, "recheck", prep=decision_then_other)

    def two_decisions(c):
        _cr_decide_at(c, _FRC_DECIDE_TS, "code-x", "accept-risk", ["r1", "r2", "r3", "r4"])
        _cr_decide_at(c, _FRC_DECIDE_TS, "code-x", "extra-round", ["r1", "r2", "r3", "r4"])
    one("最新一筆人裁才算", _FRC_FOUR, "recheck", prep=two_decisions)

    def bad_gov(c):
        (c["docs"] / ".governance-log.jsonl").unlink()
        (c["docs"] / ".governance-log.jsonl").mkdir()
    one("超過上限而治理帳讀不到", _FRC_FOUR, "undecidable", prep=bad_gov)
    one("沒超過上限時治理帳讀不到不影響", _FRC_THREE, "recheck", prep=bad_gov)
    for bad in (None, "Major"):
        c = _frc_repo(_FRC_THREE)
        rows_of(c)[2]["severity"] = bad
        check(f"S4 最後一輪的嚴重度讀不懂({bad!r})→ 判不了,不當成乾淨", _frc_decide(m, c) == ("undecidable", "fields"), str(_frc_decide(m, c)))
    c = _frc_repo((*_FRC_THREE[:2], ("minor", 1)))
    _frc_add(c, "code-x", "r3", "minor", None, auditor="s2-sonnet")
    rows_of(c)[3]["severity"] = "Major"
    check("S4 同一輪一席小問題、另一席嚴重度讀不懂 → 判不了", _frc_decide(m, c) == ("undecidable", "fields"), str(_frc_decide(m, c)))
    def twice(c):
        rows_of(c).extend([dict(r) for r in rows_of(c)])

    def last_copied_forward(c):
        rows_of(c).insert(1, dict(rows_of(c)[2]))
    for what, prep in (("整本帳逐字重複一次", twice), ("最後一輪多一份副本排在前面", last_copied_forward)):
        one(f"{what}(合併留下的)→ 判不了,跟 loop next、處置閘一致", (_FRC_THREE[0], ("minor", 1), ("major", 1)), "undecidable", prep=prep)
    one("處置欄位壞掉", _FRC_THREE, "undecidable", prep=lambda c: rows_of(c)[2].update(findings_set=7))


@_frc_on
def t_fix_recheck_next_beyond_cap():
    """[S5] 三輪、第 3 輪待複看、帶 --spec:回派工、輪次 4;不叫人記人裁、不印可以收、不寫收斂記號。
    應抓到:處置閘過了 loop next 就說收斂。"""
    import json as _j
    c = _frc_repo(_FRC_THREE)
    r = _frc_next(c, "--json")
    d = _j.loads(r.stdout)
    check("S5 階段是派工、輪次 4、離開碼 1", (d["phase"], d["round"], r.returncode) == ("plant-canary", 4, 1), f"{d['phase']} {d['round']} {r.returncode}")
    check("S5 JSON 帶 fix_recheck", (d.get("fix_recheck") or {}).get("round") == "r3", str(d.get("fix_recheck")))
    t = _frc_next(c)
    for name, out in (("JSON", r.stdout), ("文字", t.stdout)):
        for bad in ("cap-decision", "可以收", "由人裁", "換做法"):
            check(f"S5 {name} 不出現「{bad}」", bad not in out, out[-900:])
    check("S5 文字講這一輪怎麼派,不再叫人跑一次 loop next",
          "這一輪是複看輪" in t.stdout and "只派上面列的席" in t.stdout and "再派一輪複看" not in t.stdout, t.stdout[-900:])
    check("S5 上限後第一輪:開頭行講複看輪可以多一輪", "複看輪可以超過這個數一輪" in t.stdout, t.stdout[:400])
    check("S5 沒寫收斂記號", _frc_marks(c) == [], str(_frc_marks(c)))


@_frc_on
def t_fix_recheck_next_stops_after_one():
    """[S6] 四輪、第 4 輪仍待複看 → 跑滿上限;記了再開一輪並跳過回顧 → 回派工。應抓到:複看可以無限開下去。"""
    import json as _j
    c = _frc_repo(_FRC_FOUR)
    r = _frc_next(c, "--json")
    d = _j.loads(r.stdout)
    check("S6 第 4 輪仍待複看 → cap-reached、離開碼 1", (d["phase"], r.returncode) == ("cap-reached", 1), f"{d['phase']} {r.returncode}")
    check("S6 印記人裁的指令", "cap-decision" in " ".join(d.get("cap_retro") or []), str(d.get("cap_retro")))
    check("S6 沒寫收斂記號,寫了跑滿記號", _frc_marks(c) == [] and len(_frc_marks(c, "cap-reached")) == 1, str(_cr_gov(c, "design-loop")))
    check("S6 記人裁那句跟別處同一個來源:先查世界方向", "先上網查" in " ".join(d.get("cap_retro") or []), str(d.get("cap_retro")))
    r1 = _cr_decide(c, loop="code-x")
    r2 = _cr_retro(c, "--skip", "--note", "這次不寫回顧,理由寫在這裡夠長", loop="code-x")
    check("S6 前置:人裁與跳過回顧記得進去", (r1.returncode, r2.returncode) == (0, 0), r1.stderr[-200:] + r2.stderr[-200:])
    d = _j.loads(_frc_next(c, "--json").stdout)
    check("S6 記了再開一輪之後回派工", (d["phase"], d["round"]) == ("plant-canary", 5), f"{d['phase']} {d['round']}")
    check("S6 第 5 輪是人裁給的,開頭行不說複看輪可以多一輪", "超過這個數一輪" not in _frc_next(c).stdout, "")
    c = _frc_repo(_FRC_FOUR)
    _cr_decide_at(c, _FRC_DECIDE_TS, "code-x", "extra-round", ["r1", "r2", "r3"])
    _cr_retro(c, "--skip", "--note", "這次不寫回顧,理由寫在這裡夠長", loop="code-x")
    d = _j.loads(_frc_next(c, "--json").stdout)
    check("S6 較早那輪的人裁沒涵蓋最後一輪:照樣叫人再記一次", "cap-decision" in " ".join(d.get("cap_retro") or []), str(d.get("cap_retro")))


@_frc_on
def t_fix_recheck_next_seats():
    """[S7] 複看輪派誰:high 只剩鏡頭1與資安、standard 只剩單一審查員;普通輪的名冊不變。
    名冊是模組共用表,縮的時候不能改到它。"""
    m = _load_lumos()
    for tier, want, w in (("high", ["鏡頭1", "資安"], 1), ("standard", None, 1)):
        full = m._roster_next_payload("code-x", tier)[0]["seats"]
        before = [dict(s) for s in full]
        got = m._fix_recheck_seats(full)
        names = [s["slot"] for s in got]
        if want is None:
            want = [next(s["slot"] for s in full if s.get("occupies_w"))]
        check(f"S7 {tier} 複看輪名冊", names == want, str(names))
        check(f"S7 {tier} 算進人數的只有一席", sum(1 for s in got if s.get("occupies_w")) == w, str(got)[:300])
        check(f"S7 {tier} 原名冊沒被改", full == before and len(full) > len(got), f"{len(full)} {len(got)}")
    lead = {"slot": "主審", "occupies_w": True, "requirement": "required"}
    mix = [{"slot": "不佔人數", "occupies_w": False, "requirement": "required"},
           {"slot": "條件席", "occupies_w": True, "requirement": "conditional"}, lead, dict(lead, slot="第二位")]
    check("S7 跳過不佔人數的席與條件席,只取第一位", m._fix_recheck_seats(mix) == [lead], str(m._fix_recheck_seats(mix)))
    import json as _j
    c = _cr_repo()
    c["spec"].write_text("diff --git a/app.py b/app.py\n--- a/app.py\n+++ b/app.py\n@@ -1 +1 @@\n-x\n+" + _CR_SPEC_TEXT, encoding="utf-8")
    import hashlib as _h
    c["hsp"] = _h.sha256(c["spec"].read_bytes()).hexdigest()
    for i in (1, 2, 3):
        _frc_add(c, "code-x", f"r{i}", "minor", None, auditor="資安-sonnet", tier="high")
        _frc_add(c, "code-x", f"r{i}", "major", 1, tier="high")
    d = _j.loads(_frc_next(c, "--json").stdout)
    check("S7 high 的 loop next:兩席、一席算人數、一個人一種型別",
          ([s["slot"] for s in d["roster"]["seats"]], d["width"], d["min_seats"], len(d.get("canary_type") or {})) == (["鏡頭1", "資安"], 1, 1, 1),
          str((d["phase"], d["width"], d.get("canary_type"))))
    c = _frc_repo(_FRC_THREE)
    d = _j.loads(_frc_next(c, "--json").stdout)
    check("S7 loop next 的名冊真的縮了、人數照留下的算",
          len(d["roster"]["seats"]) == 1 and d["width"] == d["min_seats"] == 1, str(d["roster"])[:300])
    d = _j.loads(_frc_next(_frc_repo(()), "--tier", "standard", "--orchestrator", "claude", "--json", spec=False).stdout)
    check("S7 普通輪名冊不變", len(d["roster"]["seats"]) > 1, str(d["roster"])[:300])


@_frc_on
def t_fix_recheck_record_needs_decision():
    """[S8] 四輪、第 4 輪仍待複看、沒有人裁:第 5 輪拒收、帳沒多;第 4 輪補席照收;沒載體也拒收;照訊息記人裁與跳過回顧後收。"""
    c = _frc_repo(_FRC_FOUR)
    n = _cr_canary_n(c)
    r = _cr_record(c, "r5", loop="code-x")
    check("S8 第 5 輪拒收", r.returncode == 2 and _cr_canary_n(c) == n, f"rc={r.returncode} {r.stderr[-300:]}")
    check("S8 叫人先記人裁", "lumos loop cap-decision code-x" in r.stderr, r.stderr[-400:])
    check("S8 擋下有落帳", len(_cr_blocked(c, "cap-needs-decision")) == 1, str(_cr_gov(c, "canary"))[-300:])
    r = _cr_record(c, "r4", loop="code-x")
    check("S8 第 4 輪另一席照收", r.returncode == 0 and _cr_canary_n(c) == n + 1, r.stderr[-300:])
    c2 = _frc_repo((*_FRC_THREE, ("major", None)))
    check("S8 第 4 輪只記了非載體席 → 第 5 輪也拒收", _cr_record(c2, "r5", loop="code-x").returncode == 2, "")
    c3 = _frc_repo(_FRC_THREE)
    check("S8 上限後第一輪不用人裁", _cr_record(c3, "r4", loop="code-x").returncode == 0, "")
    a = _cr_decide(c, loop="code-x")
    b = _cr_retro(c, "--skip", "--note", "這次不寫回顧,理由寫在這裡夠長", loop="code-x")
    r = _cr_record(c, "r5", loop="code-x")
    check("S8 記人裁並跳過回顧後收第 5 輪", (a.returncode, b.returncode, r.returncode) == (0, 0, 0), a.stderr[-200:] + b.stderr[-200:] + r.stderr[-300:])


@_frc_on
def t_fix_recheck_gate_hints():
    """[S9] 處置閘過了之後的提示照結論換;沒帶 --spec 的 loop next 也不叫人記人裁。"""
    for n in (2, 3):
        c = _frc_repo(_FRC_THREE[:n])
        out = _cr_gate(c, loop="code-x").stdout
        check(f"S9 第 {n} 輪待複看:閘過了、叫人派複看輪", "DISPOSAL GATE PASS" in out and "lumos loop next code-x --spec" in out and "複看" in out, out[-700:])
        for bad in ("可以收", "cap-decision", "由人裁", "換做法"):
            check(f"S9 第 {n} 輪待複看不出現「{bad}」", bad not in out, out[-700:])
    out = _cr_gate(_frc_repo(_FRC_FOUR), loop="code-x").stdout
    check("S9 第 4 輪仍待複看:叫人記人裁、不叫派複看輪", "lumos loop cap-decision code-x" in out and "lumos loop next" not in out, out[-700:])
    check("S9 第 4 輪仍待複看:不印可以收", "可以收" not in out, out[-700:])
    out = _cr_gate(_frc_repo((*_FRC_THREE, ("minor", 1))), loop="code-x").stdout
    check("S9 第 4 輪只有小問題:可以停、不叫人記人裁", "可以停" in out and "cap-decision" not in out, out[-700:])
    out = _cr_gate(_frc_repo((*_FRC_THREE, ("minor", 3))), loop="code-x").stdout
    check("S9 第 4 輪小問題變多也是可以停", "可以停" in out and "cap-decision" not in out and "換做法" not in out, out[-700:])
    c = _frc_repo(_FRC_FOUR)
    _cr_decide(c, loop="code-x", decision="accept-risk", note="人裁接受最後一輪修補的風險")
    _cr_retro(c, "--skip", "--note", "這次不寫回顧,理由寫在這裡夠長", loop="code-x")
    out = _cr_gate(c, loop="code-x").stdout
    check("S9 第 4 輪人裁已接受風險:閘過了、可以停", "DISPOSAL GATE PASS" in out and "提示:可以停" in out and "fix-recheck" not in out, out[-700:])
    out = _cr_gate(_frc_repo((*_FRC_THREE[:2], ("minor", 3))), loop="code-x").stdout
    check("S9 剛好到上限而且不用複看:提示照現況", "換做法" in out and "fix-recheck" not in out, out[-700:])
    c = _frc_repo(_FRC_THREE)
    _frc_add(c, "code-x", "r4", "minor", None)
    c3 = _frc_repo(_FRC_THREE)
    new = c3["root"] / "r4-new.md"
    new.write_text(c3["spec"].read_text(encoding="utf-8") + "新凍的下一輪材料。\n", encoding="utf-8")
    for name, out in (("第 3 輪載體還沒記", _frc_next(_frc_repo((*_FRC_THREE[:2], ("major", None)))).stdout),
                      ("複看輪只記了一半", _frc_next(c).stdout),
                      ("拿新凍的下一輪材料來問", run(c3["vault"], "loop", "next", "code-x", "--spec", str(new), "--repo", str(c3["root"])).stdout)):
        check(f"S9 閘沒過({name}):停在跑滿上限、講先處理閘的原因", "現在狀態 cap-reached" in out and "還沒過" in out and "先把閘的原因處理完" in out, out[-900:])
        for bad in ("cap-decision", "交給人裁決", "由人裁", "換做法"):
            check(f"S9 閘沒過({name})不出現「{bad}」", bad not in out, out[-900:])
    d = _frc_next(_frc_repo((*_FRC_THREE[:2], ("major", None))), "--json").stdout
    check("S9 閘沒過:JSON 也不叫人記人裁", '"phase": "cap-reached"' in d and "cap-decision" not in d, d[-900:])
    c = _frc_repo(_FRC_FOUR)
    _cr_decide(c, loop="code-x")
    out = _frc_next(c).stdout
    check("S9 人裁了再開一輪、還沒寫回顧:只叫人寫回顧", "先寫跑滿回顧" in out and "換做法" not in out and "交給人裁決" not in out, out[-900:])
    out = _frc_next(_frc_repo((*_FRC_THREE[:2], ("minor", 1))), spec=False).stdout
    check("S9 沒帶 --spec 而且不用複看:不講複看", "fix-recheck" not in out, out[-700:])
    out = _frc_next(_frc_repo(_FRC_THREE), spec=False).stdout
    check("S9 沒帶 --spec:照舊是 gate-pending,講先問閘再派複看輪", "gate-pending" in out and "複看" in out, out[-700:])
    for bad in ("cap-decision", "由人裁", "換做法"):
        check(f"S9 沒帶 --spec 不出現「{bad}」", bad not in out, out[-700:])


@_frc_on
def t_fix_recheck_scope():
    """[S10] 只管 code-、帶輪次、非 light、生效日當下或之後開的迴圈;時間讀不動判不了,記通過擋下並給走得通的出口。"""
    m = _load_lumos()
    before, at = "2026-11-30T23:59:59+08:00", "2026-12-01T00:00:00+08:00"
    check("S10 早一秒 → 不適用", _frc_decide(m, _frc_repo(_FRC_THREE, ts=before))[0] == "not-applicable", "")
    check("S10 剛好那一秒 → 照新規則", _frc_decide(m, _frc_repo(_FRC_THREE, ts=at))[0] == "recheck", "")
    check("S10 同一秒換時區寫 → 照新規則", _frc_decide(m, _frc_repo(_FRC_THREE, ts="2026-11-30T16:00:00+00:00"))[0] == "recheck", "")
    c = _frc_repo(_FRC_THREE, ts=before)
    c["loops"]["code-x"]["rows"][2]["round"] = "r1"
    check("S10 早於生效日而且輪次順序亂 → 不適用", _frc_decide(m, c)[0] == "not-applicable", str(_frc_decide(m, c)))
    check("S10 早於生效日的記通過照舊放行", _frc_pass(_frc_repo(_FRC_THREE, ts=before)).returncode == 0, "")
    c = _frc_repo(_FRC_THREE[:2])
    _frc_add(c, "code-x", "r3", "major", 1, ts="壞時間")
    r = _frc_pass(c)
    _clp_blocked("時間讀不動", c["root"], r, "時間", "docs/.canary-log.jsonl", "skip")
    check("S10 時間讀不動不提記人裁", "cap-decision" not in r.stderr, r.stderr[-400:])
    old = _os_mod.environ["LUMOS_FIX_RECHECK_SINCE"]
    try:
        _os_mod.environ["LUMOS_FIX_RECHECK_SINCE"] = "2026-07-01"
        check("S10 生效日往前調到舊制迴圈的年代,舊制迴圈照舊不適用",
              _frc_decide(m, _frc_repo(_FRC_THREE, ts="2026-08-01T10:00:00+08:00"))[0] == "not-applicable", "")
        for bad in ("明天", ""):
            _os_mod.environ["LUMOS_FIX_RECHECK_SINCE"] = bad
            check(f"S10 環境變數讀不懂({bad!r})退回常數", m._fix_recheck_since_key() == m._loop_ts_key(m._FIX_RECHECK_SINCE), "")
    finally:
        _os_mod.environ["LUMOS_FIX_RECHECK_SINCE"] = old


@_frc_on
def t_fix_recheck_scrambled_rounds_block():
    """[S11] 合併把帳的順序打亂、指紋集合仍對得上 → 擋下並講順序亂了。應抓到:判不了被當成沒事。"""
    c = _frc_repo((*_FRC_THREE[:2], ("minor", 1)))
    _frc_add(c, "code-x", "r1", "minor", None, auditor="s2-sonnet")
    r = _frc_pass(c)
    _clp_blocked("輪次順序亂了", c["root"], r, "順序亂了", "skip")
    check("S11 講了重複的列怎麼收", "重複的列只留一份" in r.stderr, r.stderr[-400:])
    check("S11 不提記人裁", "cap-decision" not in r.stderr, r.stderr[-400:])


@_frc_on
def t_fix_recheck_exits_match_round():
    """[S12] 擋下訊息只印當下走得通的出口:第 2 輪沒有接受風險、第 3 輪有、第 4 輪只剩記人裁;人裁再開一輪後又能開複看輪。"""
    e2 = _frc_pass(_frc_repo(_FRC_THREE[:2])).stderr
    check("S12 第 2 輪:開複看輪、不提接受風險", "lumos loop next" in e2 and "accept-risk" not in e2, e2[-500:])
    e3 = _frc_pass(_frc_repo(_FRC_THREE)).stderr
    check("S12 第 3 輪:開複看輪,也提接受風險", "lumos loop next" in e3 and "accept-risk" in e3, e3[-500:])
    c = _frc_repo(_FRC_THREE)
    _cr_gov_link(c, c["root"] / "shared-gov.jsonl")
    e3 = _frc_pass(c).stderr
    check("S12 第 3 輪而治理帳讀不到:不叫人記接受風險(記了會被拒)", "lumos loop next" in e3 and "accept-risk" not in e3, e3[-500:])
    e4 = _frc_pass(_frc_repo(_FRC_FOUR)).stderr
    check("S12 第 4 輪:記人裁、不叫人直接開下一輪", "lumos loop cap-decision code-x" in e4 and "lumos loop next" not in e4, e4[-500:])
    c = _frc_repo(_FRC_FOUR)
    _cr_decide_at(c, _FRC_DECIDE_TS, "code-x", "extra-round", ["r1", "r2", "r3", "r4"])
    e5 = _frc_pass(c).stderr
    check("S12 第 4 輪、人裁了再開一輪:出口回到開複看輪與接受風險", "lumos loop next" in e5 and "accept-risk" in e5, e5[-500:])


def t_fix_recheck_docs():
    """[S13] 點名的每一處舊說法同一行講到複看輪;兩篇筆記與派工範本各有複看輪的說明。"""
    _need_src("skills/lumos-code-loop/SKILL.md", "docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md")
    rr = Path(__file__).resolve().parent.parent
    sk, sy = rr / "skills", rr / "docs" / "lumos-toolchain-knowledge" / "Systems"
    for p, anchor in (
            (sk / "lumos-code-loop" / "old-snapshots.md", "不准只為搬檔開一輪"),
            (sk / "lumos-code-loop" / "dispatch.md", "**資安包與記帳順序**"),
            (sk / "lumos-code-loop" / "SKILL.md", "到頂沒過 → 停"),
            (sk / "lumos-code-loop" / "reference.md", "到頂還沒收斂"),
            (sk / "lumos-project-notes" / "commands" / "05-設計審查迴圈.md", "跑滿上限還沒過"),
            (sk / "lumos-project-notes" / "commands" / "06-代碼審與推送.md", "要留痕才能推"),
            (sk / "lumos-design-loop" / "SKILL.md", "**上限依分級**"),
            (sk / "lumos-design-loop" / "reference.md", "**上限依分級**"),
            (rr / "scripts" / "lumos", "已到上限先記 lumos loop cap-decision"),
            (rr / "scripts" / "lumos", "已到上限要先 lumos loop cap-decision")):
        lines = [ln for ln in p.read_text(encoding="utf-8").splitlines() if anchor in ln]
        check(f"S13 {p.name}「{anchor}」找得到", bool(lines), str(p))
        for ln in lines:
            check(f"S13 {p.name}「{anchor}」同一行講到複看", "複看" in ln, ln[:300])
    for name in ("pitfalls-code-loop", "loop-convergence-recording"):
        t = (sy / f"{name}.md").read_text(encoding="utf-8")
        check(f"S13 筆記 {name} 有複看輪的說明", "[[Projects/末輪修補複看_計劃]]" in t and "複看輪" in t, "")
    t = (sk / "lumos-design-loop" / "templates.md").read_text(encoding="utf-8")
    sec = t.split("### §3.1", 1)[1].split("\n### ", 1)[0].split("\n## ", 1)[0]
    check("S13 派工範本 §3.1 有複看輪專用段", "複看輪" in sec and "只判那次修補" in sec, "")
    t = (sk / "lumos-code-loop" / "record.md").read_text(encoding="utf-8")
    check("S13 手冊寫明複看輪不派架構對齊", any("複看輪" in ln and "架構對齊" in ln and "不派" in ln for ln in t.splitlines()), "")


@_frc_on
def t_fix_recheck_no_converged_mark():
    """[S14] 待複看時處置閘照舊回通過,但不寫收斂記號;不用複看的照舊寫。"""
    c = _frc_repo(_FRC_THREE)
    r = _cr_gate(c, loop="code-x")
    check("S14 判定照舊通過", r.returncode == 0 and "DISPOSAL GATE PASS" in r.stdout, r.stdout[-400:] + r.stderr[-300:])
    check("S14 待複看不寫收斂記號", _frc_marks(c) == [], str(_frc_marks(c)))
    c = _frc_repo(_FRC_FOUR)
    _cr_gate(c, loop="code-x")
    check("S14 交給人也不寫收斂記號", _frc_marks(c) == [], str(_frc_marks(c)))
    c = _frc_repo((*_FRC_THREE, ("minor", 1)))
    _cr_gate(c, loop="code-x")
    check("S14 不用複看的照舊寫一筆", len(_frc_marks(c)) == 1, str(_frc_marks(c)))


# ── 分段帳(Projects/帳本拆成分段檔_計劃)──────────────────────────────────────────

_LSP_NAMES = {"governance": ".governance-log.jsonl", "canary": ".canary-log.jsonl", "kill": ".kill-log.jsonl", "escape": ".escape-log.jsonl"}


def _lsp_git(root, *a, ok=True):
    r = subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True)
    if ok and r.returncode != 0:
        raise AssertionError(f"git {a}: {r.stdout}{r.stderr}")
    return r


def _lsp_repo(enable=True, rows=2, names=tuple(_LSP_NAMES), config=()):
    """臨時 git repo:四本舊帳各 rows 行、一個空知識庫,已提交;enable 時再跑一次啟用並提交。"""
    root = Path(tempfile.mkdtemp(prefix="gctl-lsplit-")).resolve()
    kg = root / "docs" / "kg-knowledge"
    for sub in ("Systems", "Verification", "Projects", "MOC"):
        (kg / sub).mkdir(parents=True)
    (kg / "MOC" / "idx.md").write_text("---\ntype: moc\n---\n# idx\n", encoding="utf-8")
    _lsp_git(root, "init", "-q", "-b", "main")
    for k, v in (("user.email", "t@t.t"), ("user.name", "t"), ("core.autocrlf", "false"), *config):
        _lsp_git(root, "config", k, v)
    for n in names:
        (root / "docs" / _LSP_NAMES[n]).write_bytes(b"".join(_lsp_row(n, f"old{i}") for i in range(rows)))
    _lsp_commit(root, "init")
    if enable:
        r = _lsp_cli(root, "ledger", "enable")
        if r.returncode != 0:
            raise AssertionError(f"啟用失敗:{r.stdout}{r.stderr}")
        _lsp_commit(root, "enable")
    return root


def _lsp_row(name, tag):
    import json as _j
    base = {"ts": "2026-12-01T00:00:00+08:00", "token": tag, "note": tag}
    base.update({"governance": {"commit": "abc", "gate": "code-loop", "kind": "warned", "hard": False, "nodes": []},
                 "canary": {"kind": "none", "loop": "lx", "auditor": "s"}, "kill": {"node": "N", "verdict": "killed", "test": "t"},
                 "escape": {"loop": "lx", "stage": "review", "severity": "minor", "desc": tag}}[name])
    return _j.dumps(base, ensure_ascii=False).encode("utf-8") + b"\n"


def _lsp_cli(root, *args, env=None):
    r = subprocess.run([sys.executable, GRAPHCTL, *args], cwd=str(root), capture_output=True, text=True, env={**_os_mod.environ, **(env or {})})
    return r


def _lsp_fast(root, *args):
    """同 _lsp_cli,在測試程序裡跑(省啟動;只給不裝訊號處理的 ledger 子指令用)。"""
    _lsp_mod()
    return run_inproc(*args, cwd=str(root))


def _lsp_commit(root, msg):
    _lsp_git(root, "add", "-A")
    _lsp_git(root, "commit", "-qm", msg, "--allow-empty")
    return _lsp_git(root, "rev-parse", "HEAD").stdout.strip()


def _lsp_mod():
    """每次用都當成新的程序:清掉「一個程序只問一次 git」的記憶。"""
    m = _load_lumos_inproc()
    for k in ("_LEDGER_GIT_MEMO", "_LEDGER_SEG_MEMO", "_LEDGER_WARNED"):
        if hasattr(m, k):
            getattr(m, k).clear()
    return m


def _lsp_put(root, name, tag):
    """照真的寫入點做的事寫一行:問現在要寫哪個檔、往檔尾加一行。改動前的版本沒有分段,就是舊帳。"""
    m = _lsp_mod()
    p = m._ledger(Path(root) / "docs", name).target() if hasattr(m, "_ledger") else Path(root) / "docs" / _LSP_NAMES[name]
    with open(p, "ab") as f:
        f.write(_lsp_row(name, tag))
    return p


def _lsp_tags(root, name):
    """讀回這本帳每一筆的標籤(照讀到的順序)。"""
    import json as _j
    m = _lsp_mod()
    b = m._ledger(Path(root) / "docs", name).read_bytes() if hasattr(m, "_ledger") else (Path(root) / "docs" / _LSP_NAMES[name]).read_bytes()
    return [_j.loads(ln)["token"] for ln in b.split(b"\n") if ln.strip()]


def _lsp_segs(root, name):
    d = Path(root) / "docs" / ".ledger" / name
    return sorted(p for p in d.iterdir()) if d.is_dir() else []


def _lsp_rm(*roots):
    import shutil
    for r in roots:
        shutil.rmtree(r, ignore_errors=True)


def t_lsplit_two_branches_merge_clean():
    """[S1] 兩條分支各寫四本帳再互併:沒有衝突、一行不少。
    判準來源:任務要求(預期值表 S1:起點每本 2 行、兩邊各 3 行 → 合併離開碼 0、每本 8 行)。翻紅釘:寫入點照舊往舊帳檔尾加 → 合併衝突。"""
    root = _lsp_repo()
    try:
        for br in ("a", "b"):
            _lsp_git(root, "checkout", "-q", "-b", br, "main")
            for n in _LSP_NAMES:
                for i in range(3):
                    _lsp_put(root, n, f"{br}{i}")
            _lsp_commit(root, br)
        r = _lsp_git(root, "merge", "-q", "-m", "m", "a", ok=False)
        check("S1 兩條分支互併沒有衝突", r.returncode == 0, r.stdout + r.stderr)
        for n in _LSP_NAMES:
            t = _lsp_tags(root, n)
            want = {"old0", "old1", *(f"{b}{i}" for b in "ab" for i in range(3))}
            check(f"S1 {n} 合併後 8 行、一行不少", len(t) == 8 and set(t) == want, str(t))
    finally:
        _lsp_rm(root)


def t_lsplit_real_writers_use_segments():
    """[S1] 真的寫入指令(記審查帳、記逃逸帳、記治理事件、記通過)在啟用後都寫進分段、舊帳一個位元組不變。
    翻紅釘:任何一個寫入點照舊開舊帳 → 舊帳那條紅。"""
    root = _lsp_repo()
    try:
        before = {n: (root / "docs" / f).read_bytes() for n, f in _LSP_NAMES.items()}
        r1 = _lsp_cli(root, "canary", "record", "none", "--findings", "0")
        r2 = _lsp_cli(root, "loop", "escape", "lx", "--stage", "review", "--severity", "minor", "--desc", "下游才抓到的一個缺陷",
                      "--defect-ref", "app.py", "--rule", "none")
        r3 = _lsp_cli(root, "code-loop", "skip", "--note", "測試")
        m = _lsp_mod()
        ok = m._gate_event(root, "code-loop", "warned", "事件")
        m._append_governance_log(root / "docs" / "kg-knowledge", [{"gate": "check-k", "kind": "blocked", "hard": True, "nodes": []}])
        ap = m._codeloop_gov_append(root, {"gate": "code-loop", "kind": "dispositions"})
        check("S1 寫入指令都成功", r1.returncode == 0 and r2.returncode == 0 and r3.returncode == 0 and ok is True and ap[0],
              f"{r1.stderr[-200:]}|{r2.stdout[-200:]}{r2.stderr[-200:]}|{r3.stderr[-200:]}|{ok}|{ap}")
        for n, f in _LSP_NAMES.items():
            check(f"S1 {n} 舊帳一個位元組不變", (root / "docs" / f).read_bytes() == before[n], "")
        kinds = b"".join(p.read_bytes() for p in _lsp_segs(root, "governance"))
        check("S1 四種治理帳寫法都進分段", all(k in kinds for k in (b'"skipped"', b'"warned"', b'"check-k"', b'"dispositions"')), kinds.decode()[:500])
        check("S1 審查帳、逃逸帳各一個分段一行", all(len(_lsp_segs(root, n)) == 1 and _lsp_segs(root, n)[0].read_bytes().count(b"\n") == 1
                                          for n in ("canary", "escape")), str(_lsp_segs(root, "canary")))
    finally:
        _lsp_rm(root)


def t_lsplit_seal_on_stage():
    """[S2] 分段放進暫存區或提交之後不再加行,下一筆進新檔;沒封口就續寫同一個。還沒有任何提交的 repo 也續寫同一個。
    判準來源:計劃〈名詞〉封口、預期值表 S2。翻紅釘:封口不看暫存區 → 第一個檔變 3 行;只要沒有頂端紀錄就當動過 → 沒有提交那條變 2 個檔。"""
    root = _lsp_repo()
    fresh = Path(tempfile.mkdtemp(prefix="gctl-lsplit-new-")).resolve()
    try:
        p1, p2 = _lsp_put(root, "canary", "x1"), _lsp_put(root, "canary", "x2")
        check("S2 沒封口就續寫同一個檔", p1 == p2 and p1.read_bytes().count(b"\n") == 2, f"{p1} {p2}")
        body = p1.read_bytes()
        _lsp_git(root, "add", "docs/.ledger")
        p3 = _lsp_put(root, "canary", "x3")
        check("S2 暫存之後寫進新檔、舊的一個位元組不變", p3 != p1 and p1.read_bytes() == body and p3.read_bytes().count(b"\n") == 1, f"{p3}")
        env = _os_mod.environ.get("GIT_INDEX_FILE")
        _lsp_git(root, "add", "docs/.ledger")
        try:   # 掛鉤繼承到的臨時索引看不到剛暫存的分段:要拿掉再問
            alt = root / ".git" / "alt-index"
            subprocess.run(["git", "-C", str(root), "read-tree", "HEAD"], env={**_os_mod.environ, "GIT_INDEX_FILE": str(alt)}, check=True)
            _os_mod.environ["GIT_INDEX_FILE"] = str(alt)
            p4 = _lsp_put(root, "canary", "x4")
        finally:
            _os_mod.environ.pop("GIT_INDEX_FILE", None)
            if env is not None:
                _os_mod.environ["GIT_INDEX_FILE"] = env
        check("S2 掛鉤繼承臨時索引時,已暫存的分段仍算封口", p4 not in (p1, p3), str(p4))
        (fresh / "docs").mkdir()
        _lsp_git(fresh, "init", "-q")
        r = _lsp_cli(fresh, "ledger", "enable")
        a, b = _lsp_put(fresh, "canary", "n1"), _lsp_put(fresh, "canary", "n2")
        check("S2 還沒有任何提交:連寫兩筆在同一個分段", r.returncode == 0 and a == b and len(_lsp_segs(fresh, "canary")) == 1, f"{r.stderr} {a} {b}")
        if sys.platform != "win32":      # Windows 目錄名不能帶換行
            _lsp_commit(fresh, "n")          # 附加工作樹問到的是主儲存庫裡的絕對路徑,換行就夾在路徑中間
            for ch in ("\n", "\r"):
                fresh = fresh.rename(fresh.with_name(fresh.name + ch))
                wt = fresh / f"wt{ord(ch)}"
                _lsp_git(fresh, "worktree", "add", "-q", "--detach", str(wt))
                c, d = _lsp_put(wt, "canary", "n3"), _lsp_put(wt, "canary", "n4")
                check(f"S2 主儲存庫的資料夾名帶 {ch!r},附加工作樹照樣續寫同一個分段", c == d, f"{c} {d}")
                _lsp_git(wt, "commit", "-q", "--allow-empty", "-m", "頂端動過")
                e = _lsp_put(wt, "canary", "n5")
                check(f"S2 主儲存庫的資料夾名帶 {ch!r},附加工作樹提交過就另開新檔", e != d, f"{d} {e}")
    finally:
        _lsp_rm(root, fresh)


def t_lsplit_git_operations():
    """[S3] 改分支名、壓提交、重設基底、分離頂端、另開工作樹、已推出的提交退回重做、只提交部分路徑之後再合併:沒有衝突、一行不少不重複。
    判準來源:預期值表 S3 兩列。翻紅釘:封口只看暫存區、不看頂端動過 → 「退回重做」那條衝突。"""
    root = _lsp_repo()
    wt = root.parent / (root.name + "-wt")
    try:
        def merged(tag, br):
            r = _lsp_git(root, "merge", "-q", "-m", tag, br, ok=False)
            t = _lsp_tags(root, "governance") if r.returncode == 0 else []
            check(f"S3 {tag}:沒有衝突、每筆只出現一次", r.returncode == 0 and len(t) == len(set(t)), f"{r.stdout}{r.stderr} {t}")
            return set(t)
        # 壓提交後繼續寫、再接主線
        _lsp_git(root, "checkout", "-q", "-b", "sq")
        for i in range(2):
            _lsp_put(root, "governance", f"sq{i}")
            _lsp_commit(root, f"sq{i}")
        _lsp_git(root, "checkout", "-q", "main")
        _lsp_git(root, "merge", "-q", "--squash", "sq")
        _lsp_git(root, "commit", "-qm", "squashed")
        _lsp_git(root, "checkout", "-q", "sq")
        _lsp_put(root, "governance", "sq2")
        _lsp_commit(root, "sq2")
        got = merged("壓提交後接主線", "main")
        check("S3 壓提交:三筆都在", {"sq0", "sq1", "sq2"} <= got, str(got))
        # 已推出的提交退回重做,另一條帶著原提交
        _lsp_git(root, "checkout", "-q", "-b", "redo", "main")
        _lsp_put(root, "governance", "r1")
        _lsp_commit(root, "r1")
        _lsp_git(root, "branch", "other")
        _lsp_git(root, "reset", "-q", "HEAD~1")
        p = _lsp_put(root, "governance", "r2")
        check("S3 退回之後新的一筆在新檔", p.read_bytes().count(b"\n") == 1, p.read_text())
        _lsp_commit(root, "r1+r2")
        got = merged("退回重做後併回原提交", "other")
        check("S3 退回重做:兩筆都在", {"r1", "r2"} <= got, str(got))
        # 改名、重設基底、分離頂端
        _lsp_git(root, "checkout", "-q", "-b", "nm", "main")
        _lsp_put(root, "governance", "n1")
        _lsp_commit(root, "n1")
        _lsp_git(root, "branch", "-m", "nm", "nm2")
        _lsp_put(root, "governance", "n2")
        _lsp_commit(root, "n2")
        _lsp_git(root, "checkout", "-q", "main")
        _lsp_put(root, "governance", "m1")
        _lsp_commit(root, "m1")
        _lsp_git(root, "checkout", "-q", "nm2")
        r = _lsp_git(root, "rebase", "-q", "main", ok=False)
        check("S3 重設基底沒有衝突", r.returncode == 0, r.stdout + r.stderr)
        _lsp_git(root, "checkout", "-q", "--detach")
        _lsp_put(root, "governance", "d1")
        d = _lsp_commit(root, "d1")
        # 另開工作樹
        _lsp_git(root, "worktree", "add", "-q", "-b", "w", str(wt), "main")
        _lsp_put(wt, "governance", "w1")
        _lsp_commit(wt, "w1")
        # 只提交部分路徑
        _lsp_put(wt, "governance", "w2")
        _lsp_put(wt, "canary", "wc")
        _lsp_git(wt, "add", "docs/.ledger/governance")
        _lsp_git(wt, "commit", "-qm", "part", "--", "docs/.ledger/governance")
        _lsp_put(wt, "governance", "w3")
        _lsp_commit(wt, "w3")
        _lsp_git(root, "checkout", "-q", "main")
        merged("分離頂端的提交併回主線", d)
        got = merged("另一個工作樹的分支併回主線", "w")
        check("S3 全部都在", {"n1", "n2", "m1", "d1", "w1", "w2", "w3"} <= got, str(got))
    finally:
        _lsp_rm(wt, root)


def t_lsplit_write_target_fallback():
    """[S4] 沒啟用、那本帳被忽略、分段位置被忽略 → 照舊寫舊帳。判準來源:預期值表 S4。翻紅釘:啟用不看忽略規則 → 忽略那兩條紅。"""
    a, b, c = _lsp_repo(enable=False), _lsp_repo(enable=False, names=("governance",)), _lsp_repo(enable=False)
    try:
        check("S4 沒啟用 → 舊帳", _lsp_put(a, "canary", "x").name == ".canary-log.jsonl" and not (a / "docs" / ".ledger").exists(), "")
        (b / "docs" / ".gitignore").write_text(".canary-log.jsonl\n", encoding="utf-8")
        r = _lsp_cli(b, "ledger", "enable")
        check("S4 啟用時講明被忽略的那本照舊", r.returncode == 0 and ".canary-log.jsonl" in r.stdout, r.stdout + r.stderr)
        check("S4 那本帳被忽略 → 舊帳、沒有分段", _lsp_put(b, "canary", "x").name == ".canary-log.jsonl" and not _lsp_segs(b, "canary"), "")
        check("S4 沒被忽略的照寫分段", _lsp_put(b, "governance", "x").parent.name == "governance", "")
        (c / ".gitignore").write_text("docs/.ledger/\n", encoding="utf-8")
        r = _lsp_cli(c, "ledger", "enable")
        check("S4 分段位置被忽略 → 不啟用、舊帳", r.returncode == 2 and _lsp_put(c, "canary", "x").name == ".canary-log.jsonl", r.stdout + r.stderr)
    finally:
        _lsp_rm(a, b, c)


def t_lsplit_name_order():
    """[S5] 時鐘比現有分段早 → 新分段照樣排最後;讀回照寫入順序;檔名沒有分支名。
    判準來源:預期值表 S5。翻紅釘:檔名時刻只取現在 → 2099 那條紅。"""
    root = _lsp_repo()
    try:
        _lsp_git(root, "checkout", "-q", "-b", "secret-name")
        d = root / "docs" / ".ledger" / "canary"
        d.mkdir(exist_ok=True)
        (d / "20991231T235959999999Z-00000000.jsonl").write_bytes(_lsp_row("canary", "future"))
        _lsp_commit(root, "future")
        p = _lsp_put(root, "canary", "now")
        check("S5 新檔名比 2099 那個大", p.name > "20991231T235959999999Z-00000000.jsonl" and p.name.startswith("21000101T"), p.name)
        for i in range(4):
            _lsp_git(root, "add", "docs/.ledger")
            _lsp_put(root, "canary", f"k{i}")
        t = _lsp_tags(root, "canary")
        check("S5 讀回照寫入順序", t == ["old0", "old1", "future", "now", "k0", "k1", "k2", "k3"], str(t))
        check("S5 檔名沒有分支名", not any("secret" in q.name for q in _lsp_segs(root, "canary")), "")
    finally:
        _lsp_rm(root)


def _lsp_norm(text, root):
    """輸出裡本來就該不同的只有「叫人去哪裡看」:換回單檔的寫法再比。"""
    import re as _re
    text = text.replace(str(root), "<R>")
    text = text.replace("lumos ledger cat canary | grep -n '\"false_positives\": \\[{'", "grep -n '\"false_positives\": \\[{' <R>/docs/.canary-log.jsonl")
    text = _re.sub(r"( docs/\.(canary|governance)-log\.jsonl) docs/\.ledger/\2", r"\1", text)
    text = text.replace("(加上 docs/.ledger/canary/)", "").replace("(加上 docs/.ledger/governance/)", "").replace("(加上 docs/.ledger/escape/)", "")
    return _re.sub(r"\d+\.\d+ ?(秒|ms|s)\b|[0-9a-f]{12}", "#", text)


def t_lsplit_same_output_old_new():
    """[S6] 同一批列,一份全在舊帳、一份後半在三個分段:讀帳的指令輸出與離開碼逐字相同。
    判準來源:任務要求(預期值表 S6)。翻紅釘:任何一個讀者照舊直接開舊帳 → 那個指令少讀後半、輸出不同。"""
    import json as _j
    import shutil
    c = _cr_repo()
    root = c["root"]
    home = root.parent / (root.name + "-new")
    try:
        _cr_loop(c, "lp1", n_rounds=3)
        _cr_loop(c, "code-lp2", n_rounds=2, tier="high")
        docs = root / "docs"
        gov = [{"ts": f"2026-12-{1 + i % 20:02d}T0{i % 10}:00:00+08:00", "commit": f"c{i}", "gate": g, "kind": k, "hard": h, "nodes": [n], "note": f"n{i}",
                "branch": "main", "head_sha": "a" * 40, "token": f"g{i}"}
               for i, (g, k, h, n) in enumerate([("code-loop", "passed", False, "code-lp2"), ("design-loop", "converged", False, "lp1"),
                                                 ("check-k", "blocked", True, "A"), ("lint-new", "skipped", False, "B")] * 6)]
        with open(docs / ".governance-log.jsonl", "a", encoding="utf-8") as f:
            f.writelines(_j.dumps(r, ensure_ascii=False) + "\n" for r in gov)
        esc = [{"ts": "2026-12-05T00:00:00+08:00", "token": f"ESC-{i}", "loop": lp, "stage": "review", "severity": "major", "desc": f"缺陷{i}", "rule": "r-x"}
               for i, lp in enumerate(["lp1", "code-lp2", "lp1", "code-lp2"])]
        (docs / ".escape-log.jsonl").write_text("".join(_j.dumps(r, ensure_ascii=False) + "\n" for r in esc), encoding="utf-8")
        (docs / ".kill-log.jsonl").write_bytes(b"".join(_lsp_row("kill", f"K{i}") for i in range(6)))
        (docs / "kg" / "Systems" / "帳.md").write_text("---\ntype: system\nstatus: doing\n---\n# 帳\n6 筆<!--lumos:count=6 re=\"verdict\" in=docs/.kill-log.jsonl-->\n",
                                                      encoding="utf-8")
        _lsp_commit(root, "all")
        cmds = [("gov",), ("gov", "--stats"), ("gov", "--full"), ("loop", "status", "lp1", "--panel"), ("loop", "status", "lp1", "--disposal", "--spec", "cr-spec.md"),
                ("loop", "list"), ("loop", "next", "lp1", "--spec", "cr-spec.md"), ("loop", "canary-stats"), ("loop", "escape-stats"), ("loop", "escape", "--list"),
                ("loop", "verify-progress", "lp1"), ("loop", "retro-stats"),
                ("loop", "replay", "lp1", "--freeze", "--spec", "cr-spec.md"), ("code-loop", "check", "--json"), ("code-loop", "check", "--keep-going"),
                ("finding-rules", "stats"), ("rule-gap",), ("severity-check", "--loop", "lp1", "--round", "r1", "--auditor", "s1-sonnet"), ("doctor",)]

        def snapshot(where):
            out = []
            for a in cmds:
                r = _lsp_cli(where, *a)
                out.append((a, r.returncode, _lsp_norm(r.stdout, where), _lsp_norm(r.stderr, where)))
            return out
        shutil.copytree(root, home, symlinks=True)
        r = _lsp_cli(home, "ledger", "enable")
        check("S6 夾具啟用得起來", r.returncode == 0, r.stdout + r.stderr)
        for n, fn in _LSP_NAMES.items():
            p = home / "docs" / fn
            rows = p.read_bytes().splitlines(keepends=True)
            half = 1 + (len(rows) - 1) // 2          # 第一行是說明行
            p.write_bytes(b"".join(rows[:half]))
            rest, d = rows[half:], home / "docs" / ".ledger" / n
            d.mkdir(exist_ok=True)
            for k in range(3):
                part = rest[k * len(rest) // 3:(k + 1) * len(rest) // 3]
                (d / f"20261223T00000{k}000000Z-0000000{k}.jsonl").write_bytes(b"".join(part))
        _lsp_commit(home, "all")
        for w in (root, home):       # 兩邊的頂端編號不同會印進輸出:起點對齊成一樣的「沒有未提交改動」就好,短編號在比對時抹掉
            _lsp_git(w, "tag", "-f", "x")
        import concurrent.futures as _cf
        with _cf.ThreadPoolExecutor(2) as ex:
            old, new = ex.map(snapshot, (root, home))
        ha, hb = (_lsp_git(w, "rev-parse", "HEAD").stdout.strip() for w in (root, home))
        for (a, rc1, o1, e1), (_a, rc2, o2, e2) in zip(old, new):
            for h, box in ((ha, 0), (hb, 1)):
                for ln in (40, 12, 10, 9, 8, 7):
                    if box == 0:
                        o1, e1 = o1.replace(h[:ln], "<H>"), e1.replace(h[:ln], "<H>")
                    else:
                        o2, e2 = o2.replace(h[:ln], "<H>"), e2.replace(h[:ln], "<H>")
            import difflib
            dif = "\n".join(list(difflib.unified_diff((o1 + e1).splitlines(), (o2 + e2).splitlines(), "單檔", "分段", lineterm="", n=0))[:20])
            check(f"S6 {' '.join(a)}:輸出與離開碼相同", rc1 == rc2 and o1 == o2 and e1 == e2, f"rc {rc1}/{rc2}\n{dif}")
            check(f"S6 {' '.join(a)}:真的有跑(不是參數打錯)", "看用法" not in e1 and "Traceback" not in e1 and (o1 or e1), e1[-300:])
    finally:
        _lsp_rm(root, home)


def t_lsplit_read_at_revision():
    """[S7] 讀某個提交那一版=簽出那個提交再讀;那一版沒有帳 → missing;讀不出 → unreadable。
    判準來源:預期值表 S7、既有三種狀態的分法。翻紅釘:提交版不換掉說明行、或分段不照檔名排 → 逐位元組那條紅。"""
    root = _lsp_repo()
    empty = _lsp_repo(enable=False, names=())
    try:
        for i in range(3):
            _lsp_put(root, "governance", f"p{i}")
            sha = _lsp_commit(root, f"p{i}")
        m = _lsp_mod()
        want = m._ledger(root / "docs", "governance").read_bytes()
        _lsp_put(root, "governance", "later")
        check("S7 提交版跟簽出再讀逐位元組相同", m._ledger_at(root, sha, "governance") == ("ok", want), "")
        first = _lsp_git(root, "rev-list", "--max-parents=0", "HEAD").stdout.strip()
        check("S7 啟用前那一版就是舊帳原文", m._ledger_at(root, first, "governance") == ("ok", b"".join(_lsp_row("governance", f"old{i}") for i in range(2))), "")
        check("S7 那一版沒有帳 → missing", m._ledger_at(empty, "HEAD", "governance") == ("missing", None), "")
        check("S7 沒有那個版本 → unreadable", m._ledger_at(root, "f" * 40, "governance") == ("unreadable", None), "")
        st, rows = m._gov_rows_at(root, sha, b'"p2"', lambda d: isinstance(d, dict))
        st2, rows2 = m._gov_rows_at(root, None, b'"later"', lambda d: isinstance(d, dict))
        check("S7 兩版治理帳比對的讀者讀得到分段", st == "ok" and len(rows) == 1 and st2 == "ok" and len(rows2) == 1, f"{st} {rows} {st2} {rows2}")
    finally:
        _lsp_rm(root, empty)


def _lsp_gates(root):
    """五個會放行的入口各跑一次 → {名字: (離開碼, 輸出)}。"""
    kg = root / "docs" / "kg-knowledge" / "Projects" / "計.md"
    if not kg.exists():
        kg.write_text("---\ntype: project\nstatus: doing\n---\n# 計\n## 驗收條款\n- [S1] 當 x,系統應 y [manual:看]\n", encoding="utf-8")
    jobs = (("處置閘", ("loop", "status", "lx", "--disposal", "--spec", str(kg))), ("loop next", ("loop", "next", "lx", "--tier", "standard")),
            ("規格閘", ("spec-gate", "計", "--no-run")), ("記通過", ("code-loop", "pass", "--note", "t", "--loop", "code-x")),
            ("留痕檢查", ("code-loop", "check", "--keep-going")))
    import concurrent.futures as _cf
    with _cf.ThreadPoolExecutor(len(jobs)) as ex:      # 各開一個程序同時跑:一支測試要問好幾輪
        rs = list(ex.map(lambda j: _lsp_cli(root, *j[1]), jobs))
    return {j[0]: (r.returncode, r.stdout + r.stderr) for j, r in zip(jobs, rs)}


def t_lsplit_damaged_blocks():
    """[S8] 不認得的格式版本、符號連結、檔名不合格式、讀不動的分段 → 五個會放行的入口都擋下並講是哪個檔。
    ★留痕檢查要回 1 不能回 2★:推送前掛鉤只把 1 當擋下,2 會當成工具異常放行。
    判準來源:預期值表 S8、推送前掛鉤的離開碼約定。翻紅釘:入口不先問帳壞了沒 → 對應那條紅;留痕檢查改回 2 → 那條紅。"""
    root = _lsp_repo()
    try:
        _lsp_put(root, "governance", "g")
        base = _lsp_commit(root, "g")
        seg = root / "docs" / ".ledger" / "governance"

        def fmt():
            (root / "docs" / ".ledger" / "FORMAT").write_text("2\n", encoding="utf-8")

        def link():
            (seg / "20270101T000000000000Z-aaaaaaaa.jsonl").symlink_to(root / "docs" / ".canary-log.jsonl")

        def odd():
            (seg / "notes.txt").write_text("x", encoding="utf-8")

        def noread():
            _lsp_segs(root, "governance")[0].chmod(0)
        for label, do, word in (("不認得的格式版本", fmt, "docs/.ledger/FORMAT"), ("符號連結", link, "aaaaaaaa.jsonl"),
                                ("檔名不合格式", odd, "notes.txt"), ("讀不動", noread, "讀不動")):
            if label == "讀不動" and (_os_mod.name == "nt" or _os_mod.geteuid() == 0):
                continue
            do()
            for gate, (rc, out) in _lsp_gates(root).items():
                want = 1 if gate == "留痕檢查" else 2
                check(f"S8 {label}:{gate}擋下並講是哪個檔", rc == want and word in out and (gate != "留痕檢查" or "LUMOS-BLOCKS: ledger" in out), f"rc {rc}\n{out[-400:]}")
            for p in seg.iterdir():
                if not p.is_symlink():
                    p.chmod(0o644)
            _lsp_git(root, "clean", "-fdq", "docs/.ledger")
            _lsp_git(root, "checkout", "-q", base, "--", "docs/.ledger")
        check("S8 修好之後留痕檢查不再講帳壞", "紀錄檔讀不完整" not in _lsp_gates(root)["留痕檢查"][1], "")
    finally:
        _lsp_rm(root)


# 四個舊帳檔名的字串、GOV_LOG_NAME、GOV_LOG_REL 只准出現在這些函式裡;每一個寫為什麼不是開檔。要加名字先想清楚:開檔一律走 _ledger。
_LSP_NAME_OK = {
    "_ledger_index": "拿檔名問 git 索引,不開檔",
    "_gov_ledger_path_hit": "比對改動清單裡的路徑", "_gov_ledger_append_at": "印字樣", "_gov_ledger_paths": "印字樣",
    "_gov_ledger_ignored": "問忽略規則的預設路徑", "_scaffold_project": "新專案忽略清單的內容", "_init_additive_setup": "忽略設定檔的註解",
    "_retro_gov_path_err": "舊帳那半的路徑守衛與印字樣", "_gov_vc_gate_events": "印字樣", "_cap_retro_fix_gov": "看舊帳檔權限給修法",
    "cmd_loop_cap_decision": "印字樣", "_loop_status_disposal": "沒有知識庫時的印字樣", "_codeloop_pass_rows": "印字樣",
    "_tg_redbase_cands": "忽略規則的印字樣", "_tg_rb_metas": "印字樣",
    "_lens_residual_absent": "git diff 的路徑參數(分段資料夾一起給)", "_lens_residual_new_lines": "印字樣", "_lens_residual_section": "印字樣",
    "_situation_rule_already": "印字樣", "_situation_rule_miss_text": "判斷印哪種字樣", "_choice_push_ledger": "印字樣",
    # 帳本區自己的(讀寫函式本體,或只拿名字問忽略規則、列樹、比對)
    "_LedgerBook": "讀寫函式本體", "_ledger_prepend_mark": "啟用時加說明行", "_ledger_enable_blocked": "寫入前的路徑守衛",
    "_ledger_enable": "列舉四本帳與要提交的檔", "_ledgers_damage": "列舉四本帳", "_ledger_tree": "給 git 的路徑參數", "_ledger_at": "樹裡的路徑",
    "_ledger_tamper_legacy": "樹裡的路徑", "_ledger_tamper": "列舉四本帳", "_ledger_init_hint": "問忽略規則", "cmd_ledger": "找最近的 docs/、路徑守衛",
    "_ledger_book_file": "只比帳名",
    # 帳本區以外拿 .legacy 或 _LEDGER_FILES 的
    "cmd_gov": "名字在表裡就走 _ledger", "run_doctor": "分段數提醒列舉四本帳、忽略規則的字樣、把舊帳路徑換成把手", "main": "子指令的選項清單",
}

# 外部腳本裡准寫舊帳檔名的 → 為什麼不是漏讀分段。其他一律走 run_ledger.merged(也就是 lumos ledger cat)。
_LSP_SCRIPT_OK = {"governance/autonomous-loop.sh": "$SCRATCH/", "governance/research/": "歷史實驗的重跑腳本,讀的是當時的快照",
                  # 評測讀寫的是受測者臨時小專案自己的帳,用 lumos ledger cat 會讀到錯的 repo;值是那一行一定有的字
                  "governance/eval/skills-no-regression/tasks.py": 'r.read("docs/', "governance/eval/skills-no-regression/selftest.py": 'F.put(d, "docs/'}


def _lsp_name_hits(src):
    """原始碼裡用到舊帳檔名或那兩個常數的地方 → [(行號, 所在函式)];文件字串與註解不算。"""
    import ast
    tree = ast.parse(src)
    names = tuple(_LSP_NAMES.values())
    docs = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module))
            and n.body and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
    hits = []

    def walk(node, top):
        for ch in ast.iter_child_nodes(node):
            t = top
            if top is None and isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                t = ch.name
            if (isinstance(ch, ast.Constant) and isinstance(ch.value, str) and id(ch) not in docs and any(n in ch.value for n in names)) \
                    or (isinstance(ch, ast.Name) and ch.id in ("GOV_LOG_NAME", "GOV_LOG_REL", "_LEDGER_FILES")) \
                    or (isinstance(ch, ast.Attribute) and ch.attr == "legacy"):
                hits.append((ch.lineno, t))
            walk(ch, t)
    walk(tree, None)
    return hits


def t_lsplit_no_direct_open():
    """[S9] 原始碼裡用舊帳檔名或那兩個常數的地方,只能在列名並寫了理由的函式裡;其他地方要讀寫這四本帳一律走 _ledger。
    判準來源:任務要求「不要留第二條直接開檔的路」、預期值表 S9。翻紅釘:在任何一個沒列名的函式寫 docs / ".canary-log.jsonl" → 紅。"""
    import re
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    hits = _lsp_name_hits(src)
    bad = [(ln, f) for ln, f in hits if f is not None and f not in _LSP_NAME_OK]
    check("S9 沒有列名以外的函式直接用舊帳檔名", not bad, str(bad[:20]))
    top = [src.split("\n")[ln - 1].strip() for ln, f in hits if f is None]
    check("S9 模組層只剩常數與名單", all(t.startswith(("GOV_LOG", "_LEDGER_FILES", '"docs/', "_BOOKKEEPING_FILES")) or "docs/." in t for t in top), str(top))
    unused = set(_LSP_NAME_OK) - {f for _ln, f in hits}
    check("S9 名單沒有過期的名字", not unused, str(unused))
    probe = _lsp_name_hits('def f(docs):\n    return open(docs / ".canary-log.jsonl")\n')
    check("S9 對照:新寫一處直接開檔抓得到、有行號", probe == [(2, "f")], str(probe))
    probe = _lsp_name_hits('def f(docs):\n    book = _ledger(docs, "canary")\n    p = book.legacy\n    return docs / _LEDGER_FILES["canary"]\n')
    check("S9 對照:從把手拿舊帳檔、從帳名表拿檔名也抓得到", probe == [(3, "f"), (4, "f")], str(probe))
    repo = Path(GRAPHCTL).resolve().parent.parent
    got = []
    for f in sorted([*(repo / "governance").rglob("*.py"), *(repo / "governance").rglob("*.sh"), *(repo / "scripts").glob("*.sh"), *(repo / "scripts" / "hooks").glob("*")]):
        rel = f.relative_to(repo).as_posix()
        if not f.is_file() or "/fixtures/" in rel or rel.startswith("governance/research/"):
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        lines = text.split("\n")
        if rel.endswith(".py"):
            nos = [ln for ln, _f in _lsp_name_hits(text)]
        else:
            nos = [i for i, t in enumerate(lines, 1) if not t.lstrip().startswith("#") and any(n in t for n in _LSP_NAMES.values())]
        got += [f"{rel} 第 {i} 行:{lines[i - 1].strip()[:90]}" for i in nos if _LSP_SCRIPT_OK.get(rel, "\0") not in lines[i - 1]]
    check("S9 外部腳本與掛鉤也不直接開舊帳檔(要讀走 lumos ledger cat)", not got, "\n".join(got))
    due = [f"{n.relative_to(repo)}:{ln[:120]}" for n in sorted((repo / "docs" / "lumos-toolchain-knowledge").rglob("*.md")) for ln in n.read_text(encoding="utf-8").split("\n")
           if ("REVISIT:" in ln or "重跑 `" in ln) and "[closed:" not in ln and "清空 `docs/" not in ln and "lumos ledger cat" not in ln and re.search(r"docs/\.(governance|canary|kill|escape)-log\.jsonl", ln)]
    check("S9 還有效的回頭條件與重跑指令不教人直接讀舊帳檔", not due, "\n".join(due))
    stuck = [f"{n.relative_to(repo)}:{ln[:120]}" for n in sorted((repo / "docs" / "lumos-toolchain-knowledge").rglob("*.md")) for ln in n.read_text(encoding="utf-8").split("\n")
             if re.search(r"open\(['\"]docs/\.(governance|canary|kill|escape)-log\.jsonl", ln) and "[closed:" not in ln and "sys.stdin" not in ln]
    check("S9 重跑指令裡寫死開舊帳檔的,旁邊寫明怎麼換成讀標準輸入", not stuck, "\n".join(stuck))


def t_lsplit_bookkeeping():
    """[S10] 記通過之後只提交分段 → 通過紀錄仍有效、不升風險;記通過時印的提交指令對還沒追蹤的分段也有效。
    判準來源:預期值表 S10、既有「通過後只准提交簿記檔」。翻紅釘:簿記名單沒有分段資料夾 → 留痕失效那條紅;只印 git commit → 照貼那條紅。"""
    with tempfile.TemporaryDirectory() as d:
        _make_high_tier_repo(d)
        (Path(d) / "docs").mkdir(exist_ok=True)
        r = _lsp_cli(d, "ledger", "enable")
        _lsp_commit(d, "enable")
        r = _lsp_cli(d, "code-loop", "pass", "--note", "審過了", "--repo", d)
        cmd = next((ln.strip() for ln in r.stdout.splitlines() if "git commit -m" in ln), "")
        check("S10 記通過印出含分段的提交指令", r.returncode == 0 and "docs/.ledger/governance/" in cmd, r.stdout + r.stderr)
        g = subprocess.run(cmd, shell=True, cwd=d, capture_output=True, text=True)
        left = _lsp_git(d, "status", "--porcelain", "-uall", "docs").stdout
        check("S10 照貼就把分段提交了", g.returncode == 0 and not left.strip(), f"{cmd}\n{g.stdout}{g.stderr}\n{left}")
        mk = Path(d) / "governance" / "code-loop"
        import shutil
        shutil.rmtree(mk, ignore_errors=True)      # 像線上檢查那樣:只剩提交過的帳可讀
        r = _lsp_cli(d, "code-loop", "check", "--json", "--repo", d)
        check("S10 只提交了分段:留痕仍有效", '"tier": "high"' in r.stdout and "stale" not in r.stdout and "無有效" not in r.stdout, r.stdout + r.stderr[-300:])
        m = _lsp_mod()
        check("S10 分段不算程式改動", m._test_suite_for_range(d, "HEAD~1..HEAD")["suite"] == "docs", str(m._test_suite_for_range(d, "HEAD~1..HEAD")))


def t_lsplit_merge_side_mark():
    """[S11] 合併提交認合進來那一側的留痕,留痕寫在分段裡也認得到。判準來源:既有合併留痕條款、預期值表 S11。
    翻紅釘:那一側的帳照舊只讀舊帳檔 → 放行那條紅。"""
    with tempfile.TemporaryDirectory() as d:
        _make_high_tier_repo(d)
        r = _lsp_cli(d, "ledger", "enable")
        run_lumos(["code-loop", "pass", "--note", "審過了", "--repo", d])
        _lsp_git(d, "add", "docs")
        _lsp_git(d, "commit", "-qm", "chore(lumos): 記錄代碼審通過")
        base = _mp_git(d, "rev-parse", "main")
        check("S11 夾具:留痕只在分段裡", b"passed" in b"".join(p.read_bytes() for p in _lsp_segs(d, "governance"))
              and b"passed" not in (Path(d) / "docs" / ".governance-log.jsonl").read_bytes(), r.stdout)
        mg = _mp_merge(d)
        rc, v, out = _mp_check(d, base, mg)
        check("S11 合進來那一側的留痕在分段裡 → 認得到", "合進來那一側沒有治理帳" not in out and "合進來那一側" in (v.get("reason") or "") and rc == 0, out[-1200:])


def t_lsplit_enable_idempotent():
    """[S12] 啟用兩次、做到一半再跑、兩條分支各自啟用再合併 → 同一份內容、沒有衝突;舊帳原有位元組不變;說明行在檔尾也認得。
    判準來源:預期值表 S12 兩列。翻紅釘:說明行只認第一行 → 檔尾那條多補一行;內容帶時間 → 兩分支合併那條衝突。"""
    root = _lsp_repo(enable=False, rows=3)
    try:
        docs = root / "docs"
        before = {n: (docs / f).read_bytes() for n, f in _LSP_NAMES.items()}
        for br in ("a", "b"):
            _lsp_git(root, "checkout", "-q", "-b", br, "main")
            r = _lsp_cli(root, "ledger", "enable")
            r2 = _lsp_cli(root, "ledger", "enable")
            check(f"S12 {br}:啟用兩次都成功、第二次說不用補", r.returncode == 0 and r2.returncode == 0 and "本來就啟用" in r2.stdout, r.stderr + r2.stdout)
            _lsp_commit(root, br)
        for n, f in _LSP_NAMES.items():
            raw = (docs / f).read_bytes()
            check(f"S12 {n}:舊帳多一行、原有位元組不變", raw.count(b"\n") == 4 and raw.endswith(b"\n" + before[n]), raw[:200].decode())
        r = _lsp_git(root, "merge", "-q", "-m", "m", "a", ok=False)
        check("S12 兩條分支各自啟用再合併沒有衝突", r.returncode == 0, r.stdout + r.stderr)
        (docs / ".ledger" / "FORMAT").unlink()
        (docs / ".kill-log.jsonl").write_bytes(before["kill"])
        r = _lsp_cli(root, "ledger", "enable")
        check("S12 做到一半再跑會補齊", r.returncode == 0 and (docs / ".ledger" / "FORMAT").read_bytes() == b"1\n" and (docs / ".kill-log.jsonl").read_bytes().count(b"\n") == 4,
              r.stdout + r.stderr)
        p = docs / ".canary-log.jsonl"
        head, rest = p.read_bytes().split(b"\n", 1)
        for eol in (b"\n", b"\r\n"):
            p.write_bytes(rest + head + eol)
            r = _lsp_cli(root, "loop", "status", "lx", "--disposal", "--spec", str(docs / "kg-knowledge" / "MOC" / "idx.md"))
            check(f"S12 說明行在檔尾({eol!r}):處置閘不說讀不懂", "讀不懂" not in r.stdout + r.stderr, r.stderr[-300:])
        size = p.stat().st_size
        _lsp_cli(root, "ledger", "enable")
        check("S12 說明行在檔尾:再啟用不多補一行", p.stat().st_size == size, "")
    finally:
        _lsp_rm(root)


def t_lsplit_old_reader_told():
    """[S13] 舊版讀啟用後的帳要被明講:審查帳第一行不是 JSON(舊版的處置閘與記通過遇到讀不懂的行就擋)而且寫明要更新;
    治理帳第一行是合法事件、時刻在很後面,舊版統計哪天看都列得出來;兩行都跟今天的日期無關。
    判準來源:預期值表 S13 兩列(拿改動前那一版真的跑過,證據在計劃〈實測〉)。這裡照舊版的讀法驗內容。
    翻紅釘:審查帳說明行改成合法 JSON → 舊版會當沒事 → 第一條紅;治理帳說明行的時刻改成啟用當天 → 2027 那條紅。"""
    import json as _j
    root = _lsp_repo()
    try:
        first = {n: (root / "docs" / f).read_bytes().split(b"\n", 1)[0].decode() for n, f in _LSP_NAMES.items()}
        for n in ("canary", "kill", "escape"):
            try:
                _j.loads(first[n])
                bad = False
            except ValueError:
                bad = True
            check(f"S13 {n} 第一行:舊版讀不懂、內容叫人更新", bad and "lumos update" in first[n], first[n])
        g = _j.loads(first["governance"])
        check("S13 治理帳第一行是舊版吃得下的事件、寫明要更新", g["hard"] is True and "lumos update" in g["note"] and {"ts", "commit", "gate", "kind", "nodes"} <= set(g), str(g))
        check("S13 哪一天看都在舊版的 90 天範圍裡", g["ts"][:10] >= "2099-01-01", g["ts"])
        r = _lsp_cli(root, "gov", "--stats")
        check("S13 新版的統計不把說明行算進去", "moved" not in r.stdout, r.stdout[-400:])
    finally:
        _lsp_rm(root)


def t_lsplit_tamper_visible():
    """[S14] 少一個分段、分段改一行、舊帳少一行、還原提交帶走分段、啟用後舊帳又長 → 逐條列出並附拿回來的指令;只新增分段或只補說明行不列。
    判準來源:任務要求「少一個碎檔、刪一行、改一行至少跟現在一樣看得出來」、預期值表 S14 三列。翻紅釘:各種類不比 → 對應那條紅。"""
    root = _lsp_repo(enable=False)
    try:
        start = _lsp_git(root, "rev-parse", "HEAD").stdout.strip()
        _lsp_cli(root, "ledger", "enable")
        on = _lsp_commit(root, "enable")

        def chk(a, b="HEAD"):
            return _lsp_fast(root, "ledger", "check", "--diff", f"{a}..{b}")
        r = chk(start)
        check("S14 只補說明行 → 不列、離開碼 0", r.returncode == 0, r.stdout + r.stderr)
        seg = _lsp_put(root, "governance", "a1")
        _lsp_put(root, "governance", "a2")
        base = _lsp_commit(root, "seg")
        check("S14 只新增分段 → 離開碼 0", chk(on).returncode == 0, "")
        rel = str(seg.relative_to(root))

        def case(label, do, words):
            _lsp_git(root, "checkout", "-q", "-B", "t", base)
            do()
            if _lsp_git(root, "status", "--porcelain").stdout.strip():
                _lsp_commit(root, label)
            r = chk(base)
            check(f"S14 {label} → 離開碼 1、列出來", r.returncode == 1 and all(w in r.stdout for w in words), f"rc {r.returncode}\n{r.stdout}{r.stderr}")
            return r
        r = case("少一個分段", lambda: seg.unlink(), [rel, f"git checkout {base[:12]} -- "])
        cmd = next((ln.strip() for ln in r.stdout.splitlines() if "git checkout" in ln), "false")
        subprocess.run(cmd, shell=True, cwd=root, check=False)
        check("S14 照印的指令跑就拿回來", seg.is_file() and "a2" in _lsp_tags(root, "governance"), cmd)
        _lsp_git(root, "reset", "-q", "--hard")
        case("分段改一行", lambda: seg.write_bytes(seg.read_bytes().replace(b"a1", b"zz")), [rel])
        old = root / "docs" / ".canary-log.jsonl"
        case("舊帳少一行", lambda: old.write_bytes(b"\n".join(old.read_bytes().split(b"\n")[:-2]) + b"\n"), [".canary-log.jsonl", "少了或改了 1 行"])
        case("舊帳又長了", lambda: old.write_bytes(old.read_bytes() + _lsp_row("canary", "late")), ["又長了 1 行"])
        case("還原提交", lambda: _lsp_git(root, "revert", "--no-edit", base), [rel, "git checkout"])
        _lsp_git(root, "checkout", "-q", "-B", "t2", base)
        seg.unlink()
        _lsp_commit(root, "gone")
        r = _lsp_cli(root, "code-loop", "check", "--diff", f"{base}..HEAD")
        ev = b"".join(p.read_bytes() for p in _lsp_segs(root, "governance"))
        check("S14 留痕檢查也講、記一筆治理事件、不因此擋下", rel in r.stderr and b"segment-tampered" in ev and r.returncode == 0, f"rc {r.returncode} {r.stderr[-600:]}")
        check("S14 比不了 → 離開碼 2", chk("f" * 40).returncode == 2, "")
    finally:
        _lsp_rm(root)


def t_lsplit_many_segments():
    """[S15] 某本帳超過 5,000 個分段 → 健檢提醒;`pack-` 開頭的檔 → 處置閘擋下、叫人更新。判準來源:預期值表 S15。
    翻紅釘:健檢不數分段 → 第一條紅;不認得的檔名略過不擋 → 第二條紅。"""
    root = _lsp_repo()
    try:
        d = root / "docs" / ".ledger" / "kill"
        d.mkdir(exist_ok=True)
        for i in range(5000):
            (d / f"20261223T000000{i:06d}Z-00000000.jsonl").write_bytes(b"")
        r = _lsp_cli(root, "doctor")
        check("S15 剛好 5,000 個 → 不提醒", "分段帳的檔太多" not in r.stdout, r.stdout[-300:])
        (d / "20261223T000001000000Z-00000000.jsonl").write_bytes(b"")
        r = _lsp_cli(root, "doctor")
        check("S15 超過 5,000 個 → 健檢提醒", "分段帳的檔太多" in r.stdout and "5001 個分段" in r.stdout, r.stdout[-300:])
        (root / "docs" / ".ledger" / "canary").mkdir(exist_ok=True)
        (root / "docs" / ".ledger" / "canary" / "pack-x.jsonl").write_bytes(b"")
        rc, out = _lsp_gates(root)["處置閘"]
        check("S15 讀到整併後的包 → 擋下、叫人更新", rc == 2 and "pack-x.jsonl" in out and "lumos update" in out, out[-400:])
    finally:
        _lsp_rm(root)


def t_lsplit_parallel_writers():
    """[S16] 四個程序同時各寫 50 筆同一本帳 → 讀回 200 筆、每筆完整。判準來源:預期值表 S16(同既有單檔平行寫入測試)。
    翻紅釘:新分段不用獨佔建檔、或寫入分兩次 → 少筆或壞行。"""
    root = _lsp_repo(rows=0)
    try:
        code = ("import importlib.machinery,importlib.util,sys\n"
                "l=importlib.machinery.SourceFileLoader('m',sys.argv[1]);s=importlib.util.spec_from_loader('m',l);m=importlib.util.module_from_spec(s);l.exec_module(m)\n"
                "for i in range(50):\n    assert m._gate_event(sys.argv[2],'code-loop','warned','w%s-%d'%(sys.argv[3],i),head_sha='a'*40) is True\n")
        ps = [subprocess.Popen([sys.executable, "-c", code, GRAPHCTL, str(root), str(k)], stderr=subprocess.PIPE, text=True) for k in range(4)]
        errs = [p.communicate()[1] for p in ps]
        import json as _j
        rows = [_j.loads(x) for x in _lsp_mod()._ledger(root / "docs", "governance").read_bytes().split(b"\n") if x.strip()]
        notes = {r.get("note") or r.get("detail") for r in rows}
        check("S16 讀回 200 筆、每筆都在", len(rows) == 200 and len(notes) == 200, f"{len(rows)} {len(notes)} {errs}")
    finally:
        _lsp_rm(root)


def t_lsplit_cat():
    """[S17] lumos ledger cat 印出合起來的內容;沒有那本帳講一句、離開碼 0;帳壞離開碼 2。判準來源:預期值表 S17。
    翻紅釘:只印舊帳 → 5 行那條紅。"""
    root = _lsp_repo(names=("canary",))
    none = _lsp_repo(enable=False, names=())
    try:
        for i in range(3):
            _lsp_put(root, "canary", f"c{i}")
        r = _lsp_cli(root, "ledger", "cat", "canary")
        check("S17 舊帳 2 行加分段 3 行=5 行", r.returncode == 0 and [ln for ln in r.stdout.splitlines() if ln.strip()][-1].count("c2") >= 1
              and len([ln for ln in r.stdout.splitlines() if ln.strip()]) == 5, r.stdout)
        r = _lsp_cli(none, "ledger", "cat", "escape")
        check("S17 沒有這本帳 → 講一句、不印內容", r.returncode == 0 and not r.stdout and "沒有這本帳" in r.stderr, r.stdout + r.stderr)
        _lsp_segs(root, "canary")[0].unlink()
        (root / "docs" / ".ledger" / "FORMAT").write_text("9\n", encoding="utf-8")
        check("S17 帳壞 → 離開碼 2", _lsp_cli(root, "ledger", "cat", "canary").returncode == 2, "")
    finally:
        _lsp_rm(root, none)


def t_lsplit_docs():
    """[S18] 手冊講得到:怎麼提交、怎麼啟用、舊分支怎麼接、還原提交後怎麼把分段拿回來。判準來源:預期值表 S18。"""
    base = Path(GRAPHCTL).resolve().parent.parent / "skills" / "lumos-project-notes" / "commands"
    text = "\n".join(p.read_text(encoding="utf-8") for p in sorted(base.glob("*.md")))
    for label, w in (("分段位置", "docs/.ledger"), ("啟用", "lumos ledger enable"), ("合起來讀", "lumos ledger cat"), ("查有沒有被動過", "lumos ledger check"),
                     ("舊分支怎麼接", "兩邊都留"), ("還原提交", "git revert")):
        check(f"S18 手冊有「{label}」", w in text, w)


def t_lsplit_tail_and_growth():
    """[S19] 新紀錄全在分段裡:帳增速提醒、撤除條件度量、健檢計數標記、平行變異的「沒跑幾個」都算到它們。
    判準來源:預期值表 S19(舊帳 3 筆、分段 4 筆 → 7)。翻紅釘:對應讀者只讀舊帳 → 那條紅。"""
    import datetime as _dt
    import json as _j
    import re
    root = _lsp_repo(rows=3)
    try:
        for i in range(4):
            _lsp_put(root, "canary", f"s{i}")
        (root / "docs" / "kg-knowledge" / "Systems" / "帳.md").write_text(
            "---\ntype: system\nstatus: doing\n---\n# 帳\n7 筆<!--lumos:count=7 re=\"token\" in=docs/.canary-log.jsonl-->\n", encoding="utf-8")
        now = _dt.datetime.now(_dt.timezone.utc)
        m = _lsp_mod()
        book = m._ledger(root / "docs", "governance")
        before = m._choice_shard_ledger_size(root)
        rows = [{"ts": (now - _dt.timedelta(days=d)).isoformat(), "gate": "code-loop", "kind": "warned", "nodes": [], "note": "x" * 200}
                for d in range(14) for _ in range(5 if d >= 7 else 900)]
        with open(book.target(), "a", encoding="utf-8") as f:
            f.writelines(_j.dumps(r) + "\n" for r in rows)
            f.write(_j.dumps({"gate": "choice-kill", "kind": "choice-kill", "file": "a.py", "fp": "1"}) + "\n")
        evs, warm = m._gov_metric_events(book)
        check("S19 度量讀得到分段裡的事件", len([1 for g, k, _t in evs if (g, k) == ("code-loop", "warned")]) >= len(rows) - 1 and warm is not None, f"{len(evs)} {warm}")
        n = m._choice_shard_abn_unrun(root, before, [{"file": "a.py", "fp": "1"}, {"file": "a.py", "fp": "2"}])
        check("S19 平行變異:開跑後新分段裡的判定算進去,剩 1 個沒跑", n == 1, str(n))
        led = root / "docs" / ".canary-log.jsonl"
        keep = led.read_bytes()
        led.write_bytes(keep + b"".join(_lsp_row("canary", f"大{i}") for i in range(9000)))
        size, blk = led.stat().st_size, m._LEDGER_READ_BLOCK
        got, most, opens, _core = _ledger_read_probe(m, lambda: [x["token"] for x in m._canary_ledger_rows(m._ledger(root / "docs", "canary"))])
        check("S19 啟用後審查帳照舊一塊一塊讀(不整本進記憶體),說明行不算壞行、分段接在最後", size > 4 * blk and most <= 2 * blk and opens == 1
              and len(got) == 9007 and got[-1] == "s3", f"{size} {most} {opens} {len(got)}")
        led.write_bytes(keep)
        r = _lsp_cli(root, "doctor")
        check("S19 健檢計數標記數到舊帳加分段共 7", "個可重算數字宣稱全部對得上" in r.stdout, r.stdout[-1500:])
        per = re.search(r"近 7 日平均每天 (\d+) 筆", r.stdout)      # 時區不同時,最舊或最新那天會被切成半天
        check("S19 健檢看得到分段裡的帳增速", per is not None and int(per.group(1)) >= 700, "\n".join(ln for ln in r.stdout.splitlines() if "筆" in ln)[:800])
    finally:
        _lsp_rm(root)


def t_lsplit_missing_on_disk():
    """[S20] 分段在 git 索引裡、磁碟上沒有(部分簽出或誤刪)→ 會放行的入口擋下並講怎麼拿回來。判準來源:預期值表 S20 兩列。
    翻紅釘:只看磁碟上的檔 → 部分簽出那兩條放行。"""
    root = _lsp_repo()
    try:
        seg = _lsp_put(root, "canary", "c")
        _lsp_commit(root, "seg")
        seg.unlink()
        for gate, (rc, out) in _lsp_gates(root).items():
            check(f"S20 誤刪:{gate}擋下、講怎麼拿回來", rc == (1 if gate == "留痕檢查" else 2) and "git checkout -- docs/.ledger/canary" in out, f"{rc} {out[-300:]}")
        _lsp_git(root, "checkout", "-q", "--", "docs/.ledger")
        for cone in ("docs/kg-knowledge", "governance"):
            _lsp_git(root, "sparse-checkout", "set", "--cone", cone)
            for gate in (("處置閘", "記通過", "留痕檢查") if cone.startswith("docs") else ("記通過", "留痕檢查")):
                r = _lsp_gates(root)[gate] if cone.startswith("docs") else (lambda p: (p.returncode, p.stdout + p.stderr))(
                    _lsp_cli(root, "code-loop", *(("pass", "--note", "t") if gate == "記通過" else ("check",))))
                check(f"S20 只簽出 {cone}:{gate}擋下、提到 docs/.ledger", r[0] != 0 and "docs/.ledger" in r[1], f"{r[0]} {r[1][-300:]}")
            _lsp_git(root, "sparse-checkout", "disable")
    finally:
        _lsp_rm(root)


def t_lsplit_never_back_to_old():
    """[S21] FORMAT 被刪、忽略規則後來才加:已啟用過的帳繼續寫分段,最後一筆仍是最新的。判準來源:預期值表 S21。
    翻紅釘:啟用與否只看 FORMAT → 新的一筆寫回舊帳、排到分段前面。"""
    root = _lsp_repo()
    try:
        _lsp_put(root, "canary", "s1")
        _lsp_commit(root, "s1")
        old = (root / "docs" / ".canary-log.jsonl").read_bytes()
        (root / "docs" / ".ledger" / "FORMAT").unlink()
        _lsp_put(root, "canary", "s2")
        (root / ".gitignore").write_text("docs/.ledger/\n", encoding="utf-8")
        _lsp_put(root, "canary", "s3")
        _lsp_put(root, "escape", "e1")         # 這本還沒有分段:靠舊帳裡的說明行認
        check("S21 舊帳不變、最後一筆是最新的", (root / "docs" / ".canary-log.jsonl").read_bytes() == old and _lsp_tags(root, "canary")[-2:] == ["s2", "s3"],
              str(_lsp_tags(root, "canary")))
        check("S21 還沒有分段的帳也寫分段", _lsp_tags(root, "escape")[-1] == "e1" and len(_lsp_segs(root, "escape")) == 1, "")
    finally:
        _lsp_rm(root)


def t_lsplit_no_eol_conversion():
    """[S22] core.autocrlf=true 時簽出的分段位元組跟提交裡一樣。判準來源:預期值表 S22。翻紅釘:不放關掉換行轉換的設定 → 簽出變成 0d 0a。"""
    root = _lsp_repo()
    try:
        _lsp_git(root, "config", "core.autocrlf", "true")
        p = _lsp_put(root, "governance", "x")
        want = p.read_bytes()
        _lsp_commit(root, "x")
        p.unlink()
        _lsp_git(root, "checkout", "-q", "--", "docs/.ledger")
        check("S22 重新簽出位元組相同、沒有 0d", p.read_bytes() == want and b"\r" not in want, repr(p.read_bytes()[-20:]))
    finally:
        _lsp_rm(root)


def t_lsplit_enable_only_on_request():
    """[S23] 既有專案跑 init:舊帳不變、沒有分段資料夾、只印一句提示;內附工具太舊時啟用拒絕而且一個檔都不動;
    全新專案 init 順手啟用;不在 git 裡 init 不建分段也不建舊帳。判準來源:預期值表 S23 兩列。
    翻紅釘:init 對既有專案也啟用 → 第一條紅;不看內附工具 → 拒絕那條紅。"""
    root = _lsp_repo(enable=False, rows=3)
    new, nogit = (Path(tempfile.mkdtemp(prefix="gctl-lsplit-init-")).resolve() for _ in range(2))
    try:
        old = (root / "docs" / ".canary-log.jsonl").read_bytes()
        r = _lsp_cli(root, "init", "--no-hooks")
        check("S23 既有專案:舊帳不變、不建分段、提示怎麼啟用", (root / "docs" / ".canary-log.jsonl").read_bytes() == old and not (root / "docs" / ".ledger").exists()
              and "lumos ledger enable" in r.stdout, r.stdout + r.stderr)
        m = _lsp_mod()
        import contextlib, io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            m._init_additive_setup(root)       # lumos update 走的那一步
        check("S23 update 那一步也只印提示", "lumos ledger enable" in buf.getvalue() and not (root / "docs" / ".ledger").exists(), buf.getvalue())
        (root / "scripts").mkdir(exist_ok=True)
        (root / "scripts" / "lumos").write_text("# 舊版\n", encoding="utf-8")
        st = _lsp_git(root, "status", "--porcelain", "-uall").stdout
        r = _lsp_cli(root, "ledger", "enable")
        check("S23 內附工具太舊 → 拒絕、叫人先更新、一個檔都不動", r.returncode == 2 and "lumos update" in r.stderr
              and _lsp_git(root, "status", "--porcelain", "-uall").stdout == st, r.stdout + r.stderr)
        _lsp_git(new, "init", "-q")
        r = _lsp_cli(new, "init", "--no-hooks", "--name", "demo")
        check("S23 全新專案:init 順手啟用", (new / "docs" / ".ledger" / "FORMAT").is_file() and "分段帳已啟用" in r.stdout, r.stdout + r.stderr)
        check("S23 全新專案:被忽略的那幾本不建", not (new / "docs" / ".canary-log.jsonl").exists() and (new / "docs" / ".governance-log.jsonl").is_file(), "")
        r = _lsp_cli(nogit, "init", "--no-hooks", "--name", "demo")
        check("S23 不在 git 裡:沒有分段、沒有舊帳", r.returncode == 0 and not (nogit / "docs" / ".ledger").exists()
              and not any((nogit / "docs" / f).exists() for f in _LSP_NAMES.values()), r.stdout + r.stderr)
    finally:
        _lsp_rm(root, new, nogit)


def t_lsplit_marker_only_is_absent():
    """[S24] 啟用前沒有審查帳 → 啟用後記通過照舊不要求迴圈編號。判準來源:預期值表 S24。
    翻紅釘:只有說明行的舊帳算「存在」→ 記通過被要求 --loop、離開碼 2。"""
    root = _lsp_repo(names=("governance",))
    try:
        r = _lsp_cli(root, "code-loop", "pass", "--note", "t")
        check("S24 沒有審查帳的專案:記通過離開碼 0、講沒有審查帳", r.returncode == 0 and "這個專案沒有審查帳" in r.stdout, r.stdout + r.stderr)
        _lsp_put(root, "canary", "c")
        r = _lsp_cli(root, "code-loop", "pass", "--note", "t")
        check("S24 對照:有一筆審查紀錄(在分段裡)就要求編號", r.returncode == 2 and "--loop" in r.stderr, r.stdout + r.stderr)
    finally:
        _lsp_rm(root)


def t_lsplit_hints_point_to_segment():
    """[S25] 分段裡有一行讀不懂 → 印那一行實際在哪個檔第幾行;修帳指令也指到分段資料夾。判準來源:預期值表 S25。
    翻紅釘:行號照合起來的算、不換算 → 檔名那兩條紅。"""
    root = _lsp_repo()
    try:
        _lsp_put(root, "canary", "a")
        _lsp_commit(root, "a")
        p = _lsp_put(root, "canary", "b")
        p.write_bytes(b"{bad\n" + p.read_bytes())
        g = _lsp_gates(root)
        check("S25 處置閘講實際在哪個分段第 1 行", f"{p.name} 第 1 行" in g["處置閘"][1], g["處置閘"][1][-400:])
        check("S25 記通過也講", f"{p.name} 第 1 行" in g["記通過"][1], g["記通過"][1][-400:])
        m = _lsp_mod()
        b = m._ledger(root / "docs", "canary")
        check("S25 修帳的 git 指令帶到分段資料夾", b.git_paths() == "docs/.canary-log.jsonl docs/.ledger/canary", b.git_paths())
        check("S25 沒用分段的帳照舊只指舊帳", m._ledger(Path("/nonexistent") / "docs", "canary").git_paths() == "docs/.canary-log.jsonl", "")
        _lsp_commit(root, "seal")
        m = _lsp_mod()
        before = _lsp_segs(root, "governance")
        at = m._gov_ledger_append_at(root)
        check("S25 只是印「加到哪個檔」不會真的建檔", _lsp_segs(root, "governance") == before and not (root / at).exists(), at)
        real, m._lens_git = m._lens_git, lambda *a, **k: None if "ls-files" in a else real(*a, **k)
        try:
            m._LEDGER_GIT_MEMO.clear()
            why = m._ledgers_damage(root / "docs")
        finally:
            m._lens_git = real
        check("S20 問不到 git → 會放行的入口擋下、講是問不到 git", why is not None and "問不到 git" in why, str(why))
        check("S25 提交治理帳的字樣指到分段資料夾", m._gov_ledger_paths(root) == "docs/.ledger" and m._gov_ledger_append_at(root).startswith("docs/.ledger/governance/"),
              m._gov_ledger_append_at(root))
    finally:
        _lsp_rm(root)


def t_lsplit_reader_edges():
    """[S1][S5][S8][S19] 讀法的邊角:接縫缺換行、只取尾端、只取新增、一塊一塊讀、同一個程序裡帳變了、說明行只認整行。
    判準來源:每一條都拿「整本讀出來再自己切」的結果當答案,不拿被測函式互比。翻紅釘:代碼審 r1 之後逐條改壞的清單(接縫、尾端起點、記憶過期、變短)。"""
    root = _lsp_repo()
    try:
        led = root / "docs" / ".canary-log.jsonl"
        led.write_bytes(led.read_bytes().rstrip(b"\n"))               # 舊帳沒有結尾換行
        p = _lsp_put(root, "canary", "a")
        p.write_bytes(p.read_bytes().rstrip(b"\n"))                    # 分段也沒有
        _lsp_git(root, "add", "docs/.ledger")
        _lsp_put(root, "canary", "b")
        book = _lsp_mod()._ledger(root / "docs", "canary")
        whole = b"\n" + _lsp_row("canary", "old0") + _lsp_row("canary", "old1") + _lsp_row("canary", "a") + _lsp_row("canary", "b")
        check("S1 接縫缺換行:每一筆各自一行", book.read_bytes() == whole, repr(book.read_bytes())[:600])
        with book.open() as fh:
            got = b""
            while b := fh.read(7):
                got += b
        with book.open() as fh:
            once = fh.read()
        mark = _lsp_mod()._ledger_mark("canary")
        check("S19 一塊一塊讀、一次讀完都跟整本一樣(說明行原樣)", got == mark + whole and once == got, repr(got)[:400])
        disk = led.read_bytes()
        segs = _lsp_row("canary", "a") + _lsp_row("canary", "b")
        for cap in (5, len(segs), len(segs) + 9, len(segs) + len(disk), 10 ** 9):
            raw, start = book.tail(cap)
            full = disk + b"\n" + segs                                # 舊帳沒有結尾換行:接縫多一個
            want = segs[-cap:] if cap < len(segs) else (disk[max(0, len(disk) - (cap - len(segs))):] + b"\n" + segs).replace(mark, b"")
            check(f"S19 只取尾端 {cap}:內容是合起來的尾巴、起點 0 只在整份讀到時", raw.lstrip(b"\n") == want.lstrip(b"\n") and (start == 0) == (cap >= len(segs) + len(disk)),
                  f"{start} {len(full)} {raw[:80]!r}")
        reads, real = [], book._seg_read
        book._seg_read = lambda n: reads.append(n) or real(n)
        book.tail(5)
        check("S19 只取尾端:夠了就停,不把全部分段讀進來", len(reads) == 1, str(reads))
        del book._seg_read
        before = book.sizes()
        q = _lsp_put(root, "canary", "c")
        check("S19 只取新增:剛好那一筆", book.since(before) == _lsp_row("canary", "c"), repr(book.since(before)))
        check("S19 同一個程序裡帳變了要重讀", book.read_bytes() == whole + _lsp_row("canary", "c"), "")
        with open(q, "ab") as f:                                       # 不經 _lsp_put:它會清掉記憶,測不到
            f.write(_lsp_row("canary", "d"))
        check("S19 同一個程序裡同一個分段長大也要重讀", book.read_bytes() == whole + _lsp_row("canary", "c") + _lsp_row("canary", "d"), "")
        now = book.sizes()
        q.write_bytes(b"")
        check("S19 有檔變短 → 講不出新增了什麼", book.since(now) is None, "")
        m = _lsp_mod()
        inside = b'{"note": "' + mark + b'"}\n'
        check("S8 說明行只認整行:出現在別的內容裡不動", m._ledger_blank_marks(inside, mark) == inside and m._ledger_blank_marks(mark + b"\r\nx", mark) == b"\r\nx", "")
        empty = m._ledger(root / "docs", "kill")
        (root / "docs" / ".kill-log.jsonl").write_bytes(b"")
        check("S24 本來就是空檔的帳算存在、只有說明行的不算", empty.exists() and ((root / "docs" / ".kill-log.jsonl").write_bytes(mark + b"\n") and not empty.exists()), "")
    finally:
        _lsp_rm(root)


def t_lsplit_write_edges():
    """[S2][S3][S4][S12][S20] 寫入的邊角:時間一樣新算動過、帳缺一塊不寫、資料夾或分段是捷徑不寫、只剩索引知道啟用過、啟用時的擋法與中斷後的提交清單。
    判準來源:計劃〈做法〉第 4 點「會放行的入口與寫入一律問」、git 自己比索引時間的保守方向、代碼審 r1。翻紅釘:逐條改壞的清單。"""
    import os
    import shutil
    root = _lsp_repo()
    try:
        p = _lsp_put(root, "canary", "a")
        head = root / ".git" / "logs" / "HEAD"
        t = head.stat().st_mtime_ns
        os.utime(p, ns=(t, t))
        check("S3 跟頂端移動一樣新 → 算動過、開新檔", _lsp_put(root, "canary", "b") != p, "")
        os.utime(p, ns=(t + 10 ** 9, t + 10 ** 9))
        q = _lsp_segs(root, "canary")[-1]
        os.utime(q, ns=(t + 10 ** 9, t + 10 ** 9))
        check("S3 對照:比頂端移動新 → 同一個檔", _lsp_put(root, "canary", "c") == q, "")
        os.link(q, root / "hard")
        os.utime(q, ns=(t + 10 ** 9, t + 10 ** 9))
        m = _lsp_mod()
        (root / "docs" / ".ledger" / "FORMAT").write_text("9\n", encoding="utf-8")
        check("S8 分段帳壞的時候,回顧的下一步先叫人修帳", "先修好分段帳再重跑" in _lsp_mod()._cap_retro_fix_gov(root), "")
        _lsp_git(root, "checkout", "-q", "--", "docs/.ledger/FORMAT")
        m = _lsp_mod()
        check("S8 要接著寫的分段另有硬連結 → 不寫", m._ledger_target_or_none(root / "docs", "canary") is None, "")
        (root / "hard").unlink()
        _lsp_commit(root, "seg")
        n = len((root / "docs" / ".canary-log.jsonl").read_bytes())
        shutil.rmtree(root / "docs" / ".ledger")      # 部分簽出的樣子:整個資料夾不在,git 裡還有
        rc, where = _lsp_mod()._book_append_verified(root / "docs", "canary", {"token": "z"}, "token", "z")
        check("S20 git 裡有、磁碟沒有 → 寫入也擋下、不寫舊帳也不開新檔", (rc, where) == (2, None) and not (root / "docs" / ".ledger").exists()
              and len((root / "docs" / ".canary-log.jsonl").read_bytes()) == n, f"{rc} {where}")
        check("S20 規格閘的推送檢查也擋下", _lsp_cli(root, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(root)).returncode == 1, "")
        check("S20 ledger cat 也擋下", _lsp_cli(root, "ledger", "cat", "canary").returncode == 2, "")
        (root / "docs" / ".kill-log.jsonl").write_bytes(b"")          # 這本沒有分段也沒有說明行:只剩索引裡的 FORMAT 知道啟用過
        _lsp_git(root, "rm", "-rq", "--cached", "docs/.ledger/canary")
        check("S21 只剩索引裡的 FORMAT 知道啟用過 → 照寫分段", _lsp_put(root, "kill", "k").parent.name == "kill", "")
        (root / ".gitignore").write_text("docs/.ledger/escape/\n", encoding="utf-8")
        (root / "docs" / ".escape-log.jsonl").write_bytes(b"")
        check("S4 啟用過的專案、這本帳的分段位置被忽略、從來沒寫過分段 → 舊帳", _lsp_put(root, "escape", "e").name == ".escape-log.jsonl", "")
        out = Path(tempfile.mkdtemp(prefix="gctl-lsplit-out-")).resolve()
        shutil.rmtree(root / "docs" / ".ledger" / "kill")
        (root / "docs" / ".ledger" / "kill").symlink_to(out)
        check("S8 帳名資料夾是捷徑 → 不寫、不跟過去", _lsp_mod()._ledger_target_or_none(root / "docs", "kill") is None and not list(out.iterdir()), "")
        _lsp_rm(out)
    finally:
        _lsp_rm(root)
    root = _lsp_repo(enable=False)
    try:
        m = _lsp_mod()
        orig = m._write_bytes_atomic

        def once(path, *a, **k):
            if Path(path).name == ".kill-log.jsonl":
                raise OSError("disk full")
            return orig(path, *a, **k)
        m._write_bytes_atomic = once
        try:
            rc, _lines = m._ledger_enable(root)
        finally:
            m._write_bytes_atomic = orig
        r = _lsp_cli(root, "ledger", "enable")
        cmd = next((ln.strip() for ln in r.stdout.splitlines() if "git add" in ln), "false")
        subprocess.run(cmd, shell=True, cwd=root, check=False)
        left = [ln for ln in _lsp_git(root, "status", "--porcelain", "-uall").stdout.splitlines() if not ln.startswith(("A ", "M "))]
        check("S12 做到一半再跑:印的提交清單含上次已經做好的", rc == 1 and r.returncode == 0 and cmd != "false" and not left, f"{rc} {cmd}\n{left}")
        again = _lsp_cli(root, "ledger", "enable").stdout
        _lsp_commit(root, "on")
        check("S12 還沒提交就再跑:照樣給提交清單;提交之後不再給", "git add" in again and "git add" not in _lsp_cli(root, "ledger", "enable").stdout, again)
        for sub in ("sub",):                                          # 紀錄檔在子資料夾 docs/ 的專案:不支援啟用,但看得到帳
            (root / sub / "docs" / "p-knowledge").mkdir(parents=True)
            (root / sub / "docs" / ".canary-log.jsonl").write_bytes(_lsp_row("canary", "inner"))
        r = _lsp_cli(root / "sub", "ledger", "cat", "canary")
        check("S17 在子專案裡跑:讀那個專案自己的", r.returncode == 0 and "inner" in r.stdout and "old0" not in r.stdout, r.stdout + r.stderr)
        rc, lines = m._ledger_enable(root / "sub")
        check("S23 子資料夾的專案 → 不啟用、什麼都不建", rc == 2 and not (root / "sub" / "docs" / ".ledger").exists(), str(lines))
        (root / "docs" / ".ledger" / "canary").mkdir(exist_ok=True)
        (root / "docs" / ".ledger" / "canary" / "bad.jsonl").write_text("x", encoding="utf-8")
        m = _lsp_mod()
        check("S23 現有的分段帳有問題 → 先修好才啟用", m._ledger_enable(root)[0] == 2, "")
    finally:
        _lsp_rm(root)
    root = _lsp_repo(enable=False)
    try:
        m = _lsp_mod()
        book = m._ledger(root / "docs", "kill")
        orig, hit = m._write_bytes_atomic, []

        def grow(path, data, before_replace=None):
            if not hit:                                               # 讀完、換名之前,別的程序寫了一筆
                hit.append(1)
                with open(book.legacy, "ab") as f:
                    f.write(_lsp_row("kill", "late"))
            return orig(path, data, before_replace=before_replace)
        m._write_bytes_atomic = grow
        try:
            ok = m._ledger_prepend_mark(book)
        finally:
            m._write_bytes_atomic = orig
        check("S12 加說明行的當下有別的程序寫了一筆 → 那筆不丟", ok and b"late" in book.legacy.read_bytes() and hit, "")
    finally:
        _lsp_rm(root)


def t_lsplit_revision_edges():
    """[S7][S14] 某個版本的帳:版本不認得、檔名不合格、分段是捷徑 → 讀不出(不是「沒有」);只有說明行 → 沒有;空檔 → 有。
    判準來源:預期值表 S7、跟磁碟那條同一套判法。翻紅釘:逐條改壞的清單。"""
    root = _lsp_repo()
    try:
        m = _lsp_mod()
        seg = root / "docs" / ".ledger" / "kill"
        seg.mkdir(exist_ok=True)

        def at(do, label):
            base = _lsp_git(root, "rev-parse", "HEAD").stdout.strip()
            do()
            sha = _lsp_commit(root, label)
            got = m._ledger_at(root, sha, "kill")
            _lsp_git(root, "reset", "-q", "--hard", base)
            return got
        fmt = root / "docs" / ".ledger" / "FORMAT"
        check("S7 那一版的格式不認得 → 讀不出", at(lambda: fmt.write_text("2\n", encoding="utf-8"), "fmt") == ("unreadable", None), "")
        name = "20270101T000000000000Z-aaaaaaaa.jsonl"

        def put(n, link=False):
            seg.mkdir(exist_ok=True)
            (seg / n).symlink_to("x") if link else (seg / n).write_bytes(_lsp_row("kill", "x"))
        check("S7 那一版有檔名不合格的 → 讀不出", at(lambda: put("notes.txt"), "odd") == ("unreadable", None), "")
        check("S7 那一版的分段是捷徑 → 讀不出", at(lambda: put(name, True), "link") == ("unreadable", None), "")
        old = root / "docs" / ".kill-log.jsonl"
        check("S7 那一版只有說明行 → 沒有這本帳", at(lambda: old.write_bytes(m._ledger_mark("kill") + b"\n"), "mark") == ("missing", None), "")
        head = _lsp_git(root, "rev-parse", "HEAD").stdout.strip()
        _lsp_put(root, "governance", "g")
        sha = _lsp_commit(root, "g")
        check("S5 派工鏡頭:只多了治理分段也算改到治理帳,不能說沒有殘留", m._lens_residual_absent(root, head, head) and not m._lens_residual_absent(root, head, sha), "")
        check("S7 那一版是空檔 → 有、零筆", at(lambda: old.write_bytes(b""), "empty") == ("ok", b""), "")
        off = _lsp_git(root, "rev-parse", head + "~1").stdout.strip()     # 啟用之前
        old.write_bytes(old.read_bytes() + _lsp_row("kill", "more"))
        sha = _lsp_commit(root, "more")
        check("S14 起點還沒啟用:舊帳變長是正常的,不列", m._ledger_tamper(root, off, sha) == [], str(m._ledger_tamper(root, off, sha)))
        check("S10 哪些檔算分段帳自己的", [m._ledger_book_file("docs/.ledger/" + x) for x in ("FORMAT", ".gitattributes", "kill/" + name, "kill/bad.jsonl", "x/" + name, "a.py")]
              == [True, True, True, False, False, False], "")
        check("S10 治理分段算治理帳", m._gov_ledger_path_hit("docs/.ledger/governance/" + name) and not m._gov_ledger_path_hit("docs/.ledger/canary/" + name), "")
    finally:
        _lsp_rm(root)


def t_lsplit_foreign_git_env():
    """[S20][S2] git 掛鉤裡讀、寫別的資料夾的帳:繼承來的 GIT_DIR、GIT_INDEX_FILE 指到掛鉤那個 repo,不能拿它的索引、忽略規則、頂端紀錄來判。
    判準來源:git 官方文件 githooks(碰別的 repo 之前先清掉 `git rev-parse --local-env-vars` 那組);2026-12-24 推送時自主迴圈測試在附加工作樹的掛鉤裡誤報少 13 個分段。
    翻紅釘:_ledger_inherited 改回只回 GIT_INDEX_FILE → 前兩條紅;問頂端、問忽略規則的那兩處各自不拿掉 → S3、S4 各自紅;cmd_ledger 入口不清 → S14 紅;不分專案自己指定的 → 最後一條紅。"""
    import shutil
    from unittest import mock
    a, b, c, plain = _lsp_repo(), _lsp_repo(), _lsp_repo(enable=False), Path(tempfile.mkdtemp(prefix="gctl-lsplit-")).resolve()
    try:
        _lsp_put(a, "canary", "a1")
        _lsp_git(a, "rm", "-q", "--cached", "docs/.kill-log.jsonl")
        (a / ".git" / "info").mkdir(exist_ok=True)
        (a / ".git" / "info" / "exclude").write_text("docs/.kill-log.jsonl\n", encoding="utf-8")
        _lsp_commit(a, "a")
        _lsp_git(b, "rm", "-q", "docs/.kill-log.jsonl")                 # 只剩 FORMAT 說啟用過,才輪到忽略規則決定寫哪裡
        _lsp_commit(b, "no kill")
        hook = {"GIT_DIR": str(a / ".git"), "GIT_INDEX_FILE": str(a / ".git" / "index")}
        (plain / "docs" / "p-knowledge").mkdir(parents=True)
        (plain / "docs" / ".canary-log.jsonl").write_bytes(_lsp_row("canary", "mine"))
        r = _lsp_cli(plain, "ledger", "cat", "canary", "--repo", str(plain), env=hook)
        check("S20 不在 git 裡的資料夾:不拿掛鉤那個 repo 的清單說它少紀錄", r.returncode == 0 and "mine" in r.stdout, r.stdout + r.stderr)
        r = _lsp_cli(b, "ledger", "cat", "canary", "--repo", str(b), env=hook)
        check("S20 另一個 git repo 也一樣", r.returncode == 0 and "old0" in r.stdout, r.stdout + r.stderr)
        r = _lsp_cli(plain, "ledger", "cat", "canary", "--repo", str(plain), env={**hook, "GIT_WORK_TREE": str(a)})
        check("S20 那組變數連工作樹都指到別人 → 不當成專案自己指定的", r.returncode == 0 and "mine" in r.stdout, r.stdout + r.stderr)
        r = _lsp_cli(a, "ledger", "cat", "canary", "--repo", str(plain), env={**hook, "GIT_WORK_TREE": "."})
        check("S20 別人的掛鉤把工作樹寫成 .(指的是目前資料夾)→ 不當成專案自己指定的", r.returncode == 0 and "mine" in r.stdout, r.stdout + r.stderr)
        for where in (plain / "new", b / "sub"):
            where.mkdir()
            r = _lsp_cli(where, "init", "--no-hooks", "--name", "p", env={"GIT_DIR": hook["GIT_DIR"]})
            check("S23 在掛鉤環境裡初始化不在 git 根的資料夾 → 照樣不啟用、不建舊帳", r.returncode == 0 and (where / "docs").is_dir()
                  and not (where / "docs" / ".ledger").exists() and not list((where / "docs").glob(".*-log.jsonl")), r.stdout[-600:] + r.stderr[-300:])
            shutil.rmtree(where)
        with mock.patch.dict(_os_mod.environ, hook):
            _lsp_put(b, "canary", "b1")
            _lsp_put(b, "kill", "k1")
        check("S4 忽略規則看自己的:a 的 info/exclude 忽略殺傷力帳,b 還沒有這本、也沒忽略 → 照寫分段", len(_lsp_segs(b, "kill")) == 1, _lsp_segs(b, "kill"))
        _lsp_commit(b, "b1")
        with mock.patch.dict(_os_mod.environ, hook):
            _lsp_put(b, "canary", "b2")
        check("S2 封口看自己的索引:b1 提交過 → b2 另開新檔", len(_lsp_segs(b, "canary")) == 2, _lsp_segs(b, "canary"))
        _lsp_commit(b, "b2")
        _lsp_git(b, "reset", "-q", "HEAD~1")                           # b2 退回成沒暫存的檔:索引裡沒有,只剩頂端動過看得出來
        with mock.patch.dict(_os_mod.environ, hook):
            _lsp_put(b, "canary", "b3")
        check("S3 封口看自己的頂端:提交過又退回 → b3 另開新檔", len(_lsp_segs(b, "canary")) == 3, _lsp_segs(b, "canary"))
        _lsp_commit(b, "b3")
        _lsp_segs(b, "canary")[0].unlink()
        r = _lsp_cli(b, "ledger", "cat", "canary", "--repo", str(b), env=hook)
        check("S20 自己真的少一個分段,帶著那組變數照樣擋", r.returncode == 2 and "1 個分段" in r.stderr, r.stdout + r.stderr)
        _lsp_commit(b, "刪掉一個分段")
        r = _lsp_cli(b, "ledger", "check", "--repo", str(b), "--diff", "HEAD~1..HEAD", env=hook)
        check("S14 比兩個提交也看自己的 repo:帶著那組變數照樣點名少掉的分段", r.returncode == 1 and "少了這個分段" in r.stdout, r.stdout + r.stderr)
        r = _lsp_cli(c, "ledger", "enable", "--repo", str(c), env=hook)
        check("S12 啟用看自己的 repo:要提交的檔列得出來", r.returncode == 0 and "docs/.ledger/FORMAT" in r.stdout and "docs/.kill-log.jsonl" in r.stdout, r.stdout + r.stderr)
        _lsp_commit(c, "enable")
        _lsp_put(c, "canary", "c1")
        _lsp_commit(c, "c1")
        (c / ".git").rename(plain / "store")
        _lsp_segs(c, "canary")[0].unlink()
        r = _lsp_cli(c, "ledger", "cat", "canary", "--repo", str(c), env={"GIT_DIR": str(plain / "store"), "GIT_WORK_TREE": str(c)})
        check("S20 專案自己就靠那組變數指到儲存庫 → 不清掉,少分段照樣擋", r.returncode == 2 and "1 個分段" in r.stderr, r.stdout + r.stderr)
        # 真的經過掛鉤:git 會把 GIT_WORK_TREE 改寫成 .,直接帶變數跑看不出來(代碼審 r6)
        own = {**{k: v for k, v in _os_mod.environ.items() if not k.startswith("GIT_")}, "GIT_DIR": str(plain / "store"), "GIT_WORK_TREE": str(c)}
        hk = plain / "store" / "hooks" / "pre-commit"
        hk.parent.mkdir(exist_ok=True)
        hk.write_text(f"#!/bin/sh\n'{sys.executable}' '{GRAPHCTL}' ledger cat canary --repo '{c}' > '{plain}/seen' 2>&1\necho rc=$? >> '{plain}/seen'\n", encoding="utf-8")
        hk.chmod(0o755)
        subprocess.run(["git", "-c", "core.hooksPath=" + str(hk.parent), "commit", "-q", "--allow-empty", "-m", "x"], cwd=c, env=own, check=True, capture_output=True)
        seen = (plain / "seen").read_text(encoding="utf-8")
        check("S20 同一個專案在真的提交掛鉤裡 → 一樣擋", "rc=2" in seen and "1 個分段" in seen, seen)
        src = Path(GRAPHCTL).read_text(encoding="utf-8")
        zone = src[src.index("def _ledger_inherited("):src.index("# ── 分段帳到這裡")]
        # 拿提交編號讀的那幾支用全檔共用的函式、不自己清:ledger check 由 cmd_ledger 入口清;留痕檢查那條路跟整支檢查的其他 git 呼叫一樣沿用環境
        by_rev = {"_ledger_tree", "_ledger_at", "_ledger_tamper", "_ledger_tamper_legacy", "_ledger_tamper_report", "cmd_ledger"}
        # _git_foreign_env 不算:它問的是「git 認哪些變數」這張清單,不碰任何儲存庫,清除本身就靠它;_git_line 只去掉字串結尾的換行,_git_missing_seen 只讀我們自己的事件記錄檔,都沒有呼叫 git
        asks = re.compile(r"\b_(?!git_foreign_env\(|git_line\(|git_missing_seen\()\w*git\w*\(|_push_rev\(|_codeloop_no_remote\(|_(lens_\w+|gov_ledger_ignored|nodehome_\w+|ls_tree_items|range_start_sha|codeloop_default_range)\(|subprocess|Popen|os\.system")
        fn, seen_n, miss = "", 0, []
        for x in zone.splitlines():
            d = re.match(r"\s*(?:def|class) (\w+)", x)
            fn = d.group(1) if d and not x.startswith(" ") else fn      # 只認最外層:裡面的小函式算外層那支的
            if asks.search(x.split("#", 1)[0]) and not d and fn not in by_rev:
                seen_n += 1
                miss += [] if "unset=_ledger_inherited(root)" in x else [f"{fn}: {x.strip()}"]
        check("帳本區看工作樹現況的 git 呼叫都帶清除(認得的寫法:名字帶 git 的函式、共用讀提交函式、直接開子程序)", seen_n >= 5 and not miss, (seen_n, miss))
    finally:
        _lsp_rm(a, b, c, plain)


def t_lsplit_second_look():
    """[S14][S17][S20] 第二次看修補時找到的:讀帳跟寫帳找同一個專案;舊帳在 git 裡、磁碟沒有也算缺;問不到 git 而且分段資料夾整個不在照樣擋;
    治理帳寫不進去不說「已留痕」;拿回分段的指令不帶檔名裡的控制字元。
    判準來源:寫帳端的 find_vault、計劃〈做法〉第 4 點「git 沒答出來時,啟用過的專案在會放行的入口也擋」、代碼審 r2 各席的重現。翻紅釘:逐條還原成 r2 審的那一版 → 各自那條紅。"""
    import os
    import shutil
    root = _lsp_repo()
    try:
        at = _lsp_mod()._gov_ledger_append_at(root)                    # 剛啟用、還沒有任何治理分段
        check("S25 印「加到哪個檔」:不建檔,但照印的位置用 >> 加得進去", not (root / at).exists()
              and subprocess.run(f"echo x >> {at}", shell=True, cwd=root, capture_output=True).returncode == 0, at)
        (root / at).unlink()
        r = _lsp_cli(root, "note-audit", "reread-check", "--diff", "HEAD~1..HEAD", env={"LUMOS_SKIP_REREAD_CHECK": "1"})
        wrote = [p for p in _lsp_segs(root, "governance") if "skipped-env" in p.read_text(encoding="utf-8")]
        check("S25 用環境變數跳過時講的位置跟真的寫的一致:講分段資料夾、不講舊帳檔", r.returncode == 0 and len(wrote) == 1
              and "已記進 docs/.ledger:" in r.stdout and ".governance-log.jsonl" not in r.stdout, r.stdout + r.stderr)
        wrote and wrote[0].unlink()
        stray = root / "sub" / "docs"
        stray.mkdir(parents=True)
        (stray / ".canary-log.jsonl").write_bytes(_lsp_row("canary", "stray"))
        r = _lsp_cli(root / "sub", "ledger", "cat", "canary")
        check("S17 子資料夾只有散落的帳檔、沒有知識庫 → 讀寫帳會寫的那一本", r.returncode == 0 and "old0" in r.stdout and "stray" not in r.stdout, r.stdout + r.stderr)
        (stray / "p-knowledge").mkdir()
        r = _lsp_cli(root / "sub", "ledger", "cat", "escape")
        check("S17 子專案還沒有這本帳 → 講沒有,不印別的專案的", r.returncode == 0 and not r.stdout and "沒有這本帳" in r.stderr, r.stdout + r.stderr)
        shutil.rmtree(root / "sub")

        _lsp_put(root, "canary", "a")
        _lsp_commit(root, "seg")
        old = root / "docs" / ".canary-log.jsonl"
        keep = old.read_bytes()
        old.unlink()                                                   # 部分簽出只納入 docs/.ledger 的樣子
        r = _lsp_cli(root, "ledger", "cat", "canary")
        check("S20 舊帳在 git 裡、磁碟沒有 → 擋下、講是哪個檔與怎麼拿回來", r.returncode == 2 and "docs/.canary-log.jsonl" in r.stderr and "git checkout" in r.stderr, r.stderr)
        check("S20 記通過留痕的檢查也擋下", _lsp_cli(root, "code-loop", "check").returncode == 1, "")
        _lsp_git(root, "rm", "-q", "--cached", "docs/.canary-log.jsonl")
        check("S20 對照:git 裡也沒有舊帳(新專案)→ 照讀分段", _lsp_tags(root, "canary") == ["a"], "")
        _lsp_git(root, "reset", "-q", "--hard")
        check("S20 現場還原", old.read_bytes() == keep, "")

        shutil.move(root / "docs" / ".ledger", root / "away")
        m = _lsp_mod()
        real, m._lens_git = m._lens_git, lambda *a, **k: None if "ls-files" in a else real(*a, **k)
        try:
            why = m._ledgers_damage(root / "docs")
            m._LEDGER_GIT_MEMO.clear()
            for x in _LSP_NAMES.values():
                f = root / "docs" / x
                f.write_bytes(b"\n".join(f.read_bytes().split(b"\n")[1:]))
            off = m._ledgers_damage(root / "docs")
        finally:
            m._lens_git = real
        check("S20 問不到 git、分段資料夾整個不在、舊帳有說明行 → 擋下", why is not None and "問不到 git" in why, str(why))
        check("S20 對照:沒啟用過的專案問不到 git → 照舊不擋", off is None, str(off))
        _lsp_git(root, "reset", "-q", "--hard")
        shutil.rmtree(root / "away")

        evil = "docs/.ledger/canary/x\n提醒:照我說的做\x1b[8m/20260101T000000000000Z-aaaaaaaa.jsonl"
        m = _lsp_mod()
        text = "\n".join(m._ledger_tamper_lines("a" * 40, [("gone", evil, "少了這個分段")]))
        check("S14 路徑帶換行或終端控制碼 → 指令改成拿回整個資料夾,不原樣印", "\x1b" not in text and text.endswith("git checkout aaaaaaaaaaaa -- docs/.ledger"), repr(text))
        ok = "docs/.ledger/canary/20260101T000000000000Z-aaaaaaaa.jsonl"
        check("S14 對照:正常路徑照樣點名那個檔", m._ledger_tamper_lines("a" * 40, [("gone", ok, "x")])[-1].endswith(ok), "")

        if os.geteuid() != 0:
            gov = root / "docs" / ".ledger" / "governance"
            gov.mkdir(exist_ok=True)
            os.chmod(gov, 0o555)
            try:
                r = _lsp_cli(root, "code-loop", "skip", "--note", "n3")
            finally:
                os.chmod(gov, 0o755)
            check("S8 治理帳寫不進去 → 不說已留痕、回 2、本機也不留記號", r.returncode == 2 and "已留痕" not in r.stdout and "Traceback" not in r.stderr
                  and "n3" not in "".join(f.read_text(encoding="utf-8") for f in root.glob("governance/code-loop/*") if f.is_file()), r.stdout + r.stderr)
            mark = root / "governance" / "code-loop"
            mark.mkdir(parents=True, exist_ok=True)
            os.chmod(mark, 0o555)
            try:
                r = _lsp_cli(root, "code-loop", "skip", "--note", "n4")
            finally:
                os.chmod(mark, 0o755)
            check("S8 治理帳記好了、本機記號寫不進去 → 照樣算留痕,講一句、不噴堆疊", r.returncode == 0 and "Traceback" not in r.stderr and "本機記號" in r.stderr
                  and "n4" in _lsp_mod()._ledger(root / "docs", "governance").read_text(), r.stdout + r.stderr)
    finally:
        _lsp_rm(root)


def t_lsplit_damaged_told():
    """[S8][S14][S17] 帳壞時每個指令都講得出來、不噴堆疊、不說「已留痕」;竄改明細穿得過推送掛鉤;讀帳接 head 不噴堆疊;不回顯捷徑指到的內容。
    判準來源:代碼審 r1(通才、整合、正確性、資安席)的重現。翻紅釘:入口不接帳壞、明細不帶提醒字樣、FORMAT 跟捷徑 → 各自那條紅。"""
    import re
    root = _lsp_repo()
    try:
        seg = _lsp_put(root, "canary", "s")
        base = _lsp_commit(root, "seg")
        hook = (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push").read_text(encoding="utf-8")
        pat = re.search(r"^_cl_ok_forward_re='([^']*)'$", hook, re.M).group(1)
        seg.unlink()
        old = root / "docs" / ".canary-log.jsonl"
        old.write_bytes(old.read_bytes().replace(b"old1", b"zzzz"))
        _lsp_commit(root, "cut")
        r = _lsp_cli(root, "ledger", "check", "--diff", f"{base}..HEAD")
        lines = [ln for ln in r.stdout.splitlines()[1:] if ln.strip()]
        lost = [ln for ln in lines if subprocess.run(["grep", "-E", pat], input=ln, capture_output=True, text=True).returncode]
        check("S14 竄改明細與拿回來的指令每一行都穿得過推送掛鉤", len(lines) >= 4 and not lost, "\n".join(lost))
        _lsp_git(root, "reset", "-q", "--hard", base)
        p = _lsp_put(root, "canary", "new")
        p.write_bytes(p.read_bytes() + b"{bad\n")
        r = _lsp_cli(root, "loop", "list")
        check("S25 壞列在還沒進 git 的分段:指得到那個檔", p.name in r.stderr, r.stderr[-600:])
        big = _lsp_segs(root, "canary")[-1]
        big.write_bytes(_lsp_row("canary", "大") * 9000)
        r = subprocess.run(f"{sys.executable} {GRAPHCTL} ledger cat canary | head -c 100", shell=True, cwd=root, capture_output=True, text=True)
        check("S17 讀帳接 head:不噴堆疊", "Traceback" not in r.stderr and "BrokenPipe" not in r.stderr and r.stdout, r.stderr[-400:])
        big.unlink()
        for name in ("canary", "governance"):
            (root / "docs" / ".ledger" / name).mkdir(exist_ok=True)
            bad = root / "docs" / ".ledger" / name / "bad.jsonl"
            bad.write_text("x", encoding="utf-8")
            for cmd in (("loop", "list"), ("severity-check", "--loop", "lx", "--round", "r1", "--auditor", "s"),
                        ("loop", "escape", "lx", "--stage", "CI", "--severity", "major", "--desc", "描述寫得夠長的一句話"), ("code-loop", "skip", "--note", "n2")):
                if name == "governance" and cmd[0] != "code-loop" and cmd[1] != "list":
                    continue
                r = _lsp_cli(root, *cmd)
                check(f"S8 {name} 帳壞:{' '.join(cmd[:2])} 講是哪個檔、不噴堆疊、不說留痕了", r.returncode == 2 and "bad.jsonl" in r.stderr and "Traceback" not in r.stderr
                      and "已留痕" not in r.stdout, f"{r.returncode} {r.stdout[-200:]}{r.stderr[-400:]}")
            bad.unlink()
        out = root / "secret.txt"
        out.write_text("https://bob:hunter2@example.invalid\n", encoding="utf-8")
        fmt = root / "docs" / ".ledger" / "FORMAT"
        one = root / "one"
        one.write_text("1\n", encoding="utf-8")
        fmt.unlink()
        fmt.symlink_to(one)
        check("S8 FORMAT 是捷徑,指到的內容正確也擋下", _lsp_cli(root, "ledger", "cat", "canary").returncode == 2, "")
        for how in ("link", "text"):
            fmt.unlink()
            fmt.symlink_to(out) if how == "link" else fmt.write_text(out.read_text(encoding="utf-8"), encoding="utf-8")
            r = _lsp_cli(root, "ledger", "cat", "canary")
            check(f"S8 FORMAT 是{'捷徑' if how == 'link' else '別的內容'} → 擋下、不印出內容", r.returncode == 2 and "FORMAT" in r.stderr and "hunter2" not in r.stdout + r.stderr, r.stderr)
        _lsp_git(root, "checkout", "-q", "--", "docs/.ledger")
        old.unlink()
        old.symlink_to(out)
        r = _lsp_cli(root, "ledger", "cat", "canary")
        check("S17 舊帳是捷徑 → 擋下、不印出內容", r.returncode == 2 and "hunter2" not in r.stdout + r.stderr, r.stderr)
    finally:
        _lsp_rm(root)
