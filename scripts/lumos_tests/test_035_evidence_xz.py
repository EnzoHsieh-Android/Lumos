# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_035_evidence_xz:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 審查跑滿上限提示(Projects/審查跑滿上限提示_計劃)──
def _cap_real_cutoff(fn):
    """測試總開關把舊閘退役日設成 9999(舊測試凍結在退役前語意);跑滿上限提示只給退役後的迴圈,
    這幾支在跑的期間改回真實退役日,跑完還原。"""
    import functools
    @functools.wraps(fn)
    def _w(*a, **k):
        old = _os_mod.environ.get("LUMOS_PANEL_RETIRE_CUTOFF")
        _os_mod.environ["LUMOS_PANEL_RETIRE_CUTOFF"] = "2026-08-26"
        try:
            return fn(*a, **k)
        finally:
            if old is None:
                _os_mod.environ.pop("LUMOS_PANEL_RETIRE_CUTOFF", None)
            else:
                _os_mod.environ["LUMOS_PANEL_RETIRE_CUTOFF"] = old
    return _w


def _cap_rows(spec_rounds, loop="caphint", tier="standard", ts="2026-09-20T10:00:00+08:00", with_round=True):
    """spec_rounds:每輪 (折入條數 或 None=沒記處置, 最高嚴重度, 各席 findings 值清單)。回帳列清單。"""
    rows = []
    for i, (folded, sev, seat_findings) in enumerate(spec_rounds, 1):
        rid = f"r{i}"
        for j, f in enumerate(seat_findings):
            r = {"ts": ts, "kind": "none", "loop": loop, "auditor": f"s{j}-sonnet", "severity": sev,
                 "token": f"T{i}{j}", "tier": tier, "reviewed_sha256": "x" * 64}
            if f is not ...:
                r["findings"] = f
            if with_round:
                r["round"] = rid
            rows.append(r)
        if folded is not None:
            ids = [f"{rid}-F{k}" for k in range(folded)]
            rows.append({"ts": ts, "kind": "none", "loop": loop, "round": rid, "auditor": "s0-sonnet", "severity": sev,
                         "token": f"C{i}", "tier": tier, "findings": folded, "reviewed_sha256": "x" * 64,
                         "findings_set": ids, "folded_set": ids, "accepted_set": [], "refuted_set": []})
    return rows


def _cap_hint_of(rows, gate=None):
    return _load_lumos()._cap_hint(rows, gate=gate)


@_cap_real_cutoff
def t_cap_hint_not_declining_reshape():
    """[S4] 最後一輪折入數 ≥ 前一輪 → 提示是換做法。"""
    h = _cap_hint_of(_cap_rows([(5, "major", [3]), (2, "major", [2]), (3, "major", [3])]))
    check("S4 持平或上升 → 換做法", h is not None and h["hint"] == "reshape", repr(h))
    h2 = _cap_hint_of(_cap_rows([(5, "major", [5]), (2, "major", [2]), (2, "major", [2])]))
    check("S4 持平(2→2)也是換做法", h2 is not None and h2["hint"] == "reshape", repr(h2))


@_cap_real_cutoff
def t_cap_hint_declining_minor_can_stop():
    """[S5] 在降且最後一輪最高 ≤ minor → 可以停。"""
    h = _cap_hint_of(_cap_rows([(5, "major", [5]), (3, "major", [3]), (1, "minor", [1])]))
    check("S5 在降且只剩 minor → 可以停", h is not None and h["hint"] == "can-stop", repr(h))


@_cap_real_cutoff
def t_cap_hint_declining_major_human_decides():
    """[S6] 在降但仍有 major → 由人裁,不得寫成建議再一輪。"""
    m = _load_lumos()
    rows = _cap_rows([(5, "major", [5]), (3, "major", [3]), (1, "major", [1])])
    h = m._cap_hint(rows)
    check("S6 在降仍有 major → 由人裁", h is not None and h["hint"] == "human-decides", repr(h))
    txt = "\n".join(m._cap_hint_lines(h))
    check("S6 文字不得寫「建議再一輪」", "建議再一輪" not in txt and "由人裁" in txt, txt)


@_cap_real_cutoff
def t_cap_hint_at_cap_shows_cap_decision():
    """審查跑滿回顧〈三〉3、S19:代碼審 major 全折後處置閘就過、loop next 不走 cap-reached,所以 [cap-hint] 到上限時要帶「人裁:」那行。
    那行的內容只由 _cap_retro_next_lines 決定(治理帳壞、已有人裁、回顧狀態都在那裡判);_cap_hint_lines 只決定要不要叫人記
    (ask):到上限而提示不是「可以停」,或 loop next 判到 cap-reached;沒給 env 判不了就不印。"""
    m = _load_lumos()
    calls = []

    def fake(env, loop_id, repo=None, ask=True):
        calls.append(ask)
        return ["ASK " + loop_id] if ask else []
    saved = m._cap_retro_next_lines
    m._cap_retro_next_lines = fake
    try:
        for hint_rows, phase, want in [([(5, "major", [5]), (3, "major", [3]), (1, "major", [1])], None, True),     # 由人裁
                                       ([(3, "major", [3]), (2, "major", [2]), (3, "major", [3])], None, True),     # 換做法
                                       ([(5, "major", [5]), (3, "major", [3]), (1, "minor", [1])], None, False),    # 可以停
                                       ([(5, "major", [5]), (3, "major", [3]), (1, "minor", [1])], "cap-reached", True)]:
            h = m._cap_hint(_cap_rows(hint_rows))
            txt = "\n".join(m._cap_hint_lines(h, loop_id="code-x y", env=object(), phase=phase))
            check(f"到上限提示 {h and h['hint']}/{phase} 叫人記人裁={want}", ("人裁:ASK code-x y" in txt) == want, txt)
        h = m._cap_hint(_cap_rows([(5, "major", [5]), (3, "major", [3]), (1, "major", [1])]))
        calls.clear()
        txt = "\n".join(m._cap_hint_lines(h, loop_id="code-x y"))
        check("沒給 env:判不了,不印人裁那行也不呼叫", "人裁:" not in txt and not calls, txt)
        h = m._cap_hint(_cap_rows([(21, "major", [21])]))
        calls.clear()
        m._cap_hint_lines(h, loop_id="code-x y", env=object())
        check("沒到上限(只有熔斷):不呼叫", not calls, repr(calls))
    finally:
        m._cap_retro_next_lines = saved


@_cap_real_cutoff
def t_cap_hint_vacuous_round_counts_zero():
    """[S7] 沒彙總帳而各席 findings 全 0 → 折 0;有人報了條數卻沒彙總帳 → 沒記處置、判不了。"""
    h = _cap_hint_of(_cap_rows([(4, "major", [4]), (2, "major", [2]), (None, "clean", [0, 0])]))
    check("S7 空輪算折 0", h is not None and [r["folded"] for r in h["rounds"]] == [4, 2, 0], repr(h))
    check("S7 空輪算有記處置", h is not None and h["rounds"][-1]["recorded"] is True, repr(h))
    h2 = _cap_hint_of(_cap_rows([(4, "major", [4]), (2, "major", [2]), (None, "major", [3, 0])]))
    check("S7 有報沒處置 → 判不了", h2 is not None and h2["hint"] == "unknown" and h2["rounds"][-1]["recorded"] is False, repr(h2))


@_cap_real_cutoff
def t_cap_hint_breaker_total_folded():
    """[S8] 累計折入 > 20 → 印拆小;不論輪數;沒記處置的輪不加進累計並註明。"""
    m = _load_lumos()
    h = m._cap_hint(_cap_rows([(21, "major", [21])]))
    check("S8 只有一輪但累計 21 → 熔斷", h is not None and h["breaker"] and h["breaker"]["total"] == 21, repr(h))
    check("S8 只有一輪 → 提示判不了、熔斷並列", h is not None and h["hint"] == "unknown", repr(h))
    _t = "\n".join(m._cap_hint_lines(h))
    check("S8 只有一輪的熔斷:文字同時有「判不了」與「拆小」", "判不了" in _t and "拆小" in _t, _t)
    h2 = m._cap_hint(_cap_rows([(12, "major", [12]), (None, "major", [4]), (10, "major", [10])]))
    check("S8 沒記處置的輪不加進累計並註明", h2 is not None and h2["breaker"] and h2["breaker"]["total"] == 22
          and h2["breaker"]["unrecorded_rounds"] == 1, repr(h2))
    check("S8 文字有拆小", h2 is not None and "拆小" in "\n".join(m._cap_hint_lines(h2)), "")


@_cap_real_cutoff
def t_cap_hint_out_of_scope_silent():
    """[S9] light、循序單審(不帶輪次)、2026-08-26 以前的舊迴圈 → 不印。"""
    m = _load_lumos()
    check("S9 不帶輪次(循序單審) → 不印",
          m._cap_hint(_cap_rows([(5, "major", [5])] * 4, with_round=False)) is None, "")
    check("S9 light → 不印", m._cap_hint(_cap_rows([(5, "major", [5])] * 3, tier="light")) is None, "")
    check("S9 舊迴圈 → 不印", m._cap_hint(_cap_rows([(5, "major", [5])] * 3, ts="2026-08-20T10:00:00+08:00")) is None, "")


@_cap_real_cutoff
def t_cap_hint_can_stop_carries_gate_status():
    """[S12] 可以停時同一行帶閘狀態。"""
    m = _load_lumos()
    rows = _cap_rows([(5, "major", [5]), (3, "major", [3]), (1, "minor", [1])])
    for gate, want in ((None, "--spec"), ({"passed": True, "fails": []}, "已過閘"),
                       ({"passed": False, "fails": ["G3"]}, "G3")):
        lines = m._cap_hint_lines(m._cap_hint(rows, gate=gate))
        hint_line = next((l for l in lines if "可以停" in l), "")
        check(f"S12 可以停帶閘狀態({want})", want in hint_line, "\n".join(lines))


@_cap_real_cutoff
def t_cap_hint_untiered_falls_back():
    """[S13] 帳上沒分級 → 照 standard(上限 3);不出錯。"""
    rows = _cap_rows([(5, "major", [5]), (3, "major", [3]), (1, "major", [1])])
    for r in rows:
        r.pop("tier", None)
    h = _cap_hint_of(rows)
    check("S13 沒分級照 standard 上限 3 → 到上限會印", h is not None and h["cap"] == 3, repr(h))


@_cap_real_cutoff
def t_cap_hint_round_order_by_appearance():
    """[S14] 輪次跳號 → 前一輪是出現順序的上一輪。"""
    rows = _cap_rows([(5, "major", [5]), (3, "major", [3]), (4, "major", [4])])
    for r in rows:
        r["round"] = {"r1": "r1", "r2": "r3", "r3": "r7"}[r["round"]]
    h = _cap_hint_of(rows)
    check("S14 跳號仍照出現順序比(3→4 不降 → 換做法)", h is not None and [x["round"] for x in h["rounds"]] == ["r1", "r3", "r7"]
          and h["hint"] == "reshape", repr(h))


@_cap_real_cutoff
def t_cap_hint_missing_findings_not_vacuous():
    """[S15] 某輪有一席缺 findings 欄 → 沒記處置,不是折 0。"""
    h = _cap_hint_of(_cap_rows([(4, "major", [4]), (2, "major", [2]), (None, "clean", [0, ...])]))
    check("S15 缺 findings 欄 → 沒記處置", h is not None and h["rounds"][-1]["recorded"] is False, repr(h))


def _cap_vault(rows):
    import json as _j
    v = mkvault()
    (v.parent / ".canary-log.jsonl").write_text("".join(_j.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    spec = v.parent / "cap-spec.md"
    spec.write_text("規則甲:照字面實作要對,十個字以上。\n", encoding="utf-8")
    return v, spec


@_cap_real_cutoff
def t_loop_next_cap_hint_appended_without_changing_phase():
    """[S1] 到上限時 loop next 末尾加一段,階段與退出碼照舊(今天 gate-pending、rc1)。"""
    rows = _cap_rows([(5, "major", [5]), (3, "major", [3]), (1, "major", [1])])
    v, _spec = _cap_vault(rows)
    r = run(v, "loop", "next", "caphint")
    check("S1 階段照舊 gate-pending", "現在狀態 gate-pending" in r.stdout, r.stdout[:300])
    check("S1 退出碼照舊 1", r.returncode == 1, str(r.returncode))
    _ls = r.stdout.rstrip().splitlines()
    _hi = next((i for i, l in enumerate(_ls) if l.startswith("[cap-hint]")), None)
    check("S1 末尾加上 [cap-hint] 段(段首一行帶標籤、之後都是縮排的段內行)",
          _hi is not None and all(l.startswith("  ") for l in _ls[_hi + 1:]) and len(_ls) > _hi + 1, r.stdout[-400:])
    v2, _ = _cap_vault(rows[: len(rows) * 2 // 3])
    r2 = run(v2, "loop", "next", "caphint")
    check("S1 沒到上限不印", "[cap-hint]" not in r2.stdout, r2.stdout[-300:])


@_cap_real_cutoff
def t_loop_next_cap_hint_json_fields():
    """[S10] --json 帶 cap_hint 物件,欄位 rounds/hint/breaker。"""
    import json as _j
    v, _ = _cap_vault(_cap_rows([(5, "major", [5]), (3, "major", [3]), (1, "major", [1])]))
    r = run(v, "loop", "next", "caphint", "--json")
    d = _j.loads(r.stdout)
    ch = d.get("cap_hint") or {}
    check("S10 cap_hint 有 rounds/hint/breaker", set(("rounds", "hint", "breaker")) <= set(ch), repr(ch))
    check("S10 rounds 每筆有 round/folded/max_severity/recorded",
          all(set(("round", "folded", "max_severity", "recorded")) <= set(x) for x in ch.get("rounds", [])) and ch.get("rounds"), repr(ch))


@_cap_real_cutoff
def t_disposal_cap_hint_without_changing_verdict():
    """[S2] 到上限時處置閘判定之後印同一段,不論過關與否;判定與退出碼不變。"""
    rows = _cap_rows([(5, "major", [5]), (3, "major", [3]), (1, "major", [1])])
    v, spec = _cap_vault(rows)
    r = run(v, "loop", "status", "caphint", "--disposal", "--spec", str(spec), "--repo", str(v.parent))
    check("S2 處置閘印 [cap-hint]", "[cap-hint]" in r.stdout, r.stdout[-500:])
    check("S2 判定行在前、提示段在後", "DISPOSAL GATE" in r.stdout and r.stdout.index("DISPOSAL GATE") < r.stdout.index("[cap-hint]"), r.stdout[-500:])
    v2, spec2 = _cap_vault(rows[:-2])   # 少一輪:沒到上限
    r2 = run(v2, "loop", "status", "caphint", "--disposal", "--spec", str(spec2), "--repo", str(v2.parent))
    check("S2 退出碼跟沒印時同一個判法(兩邊都沒過 → 1)", r.returncode == r2.returncode == 1, f"{r.returncode} {r2.returncode}")


@_cap_real_cutoff
def t_disposal_cap_hint_silent_when_readonly():
    """[S3] 唯讀呼叫(回放、凍結)不印。"""
    import io, contextlib
    m = _load_lumos()
    rows = _cap_rows([(5, "major", [5]), (3, "major", [3]), (1, "major", [1])])
    v, spec = _cap_vault(rows)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
        m._loop_status_disposal(rows, "caphint", str(spec), 0, v.parent, readonly=True)
    check("S3 唯讀不印 [cap-hint]", "[cap-hint]" not in buf.getvalue(), buf.getvalue()[-300:])


@_cap_real_cutoff
def t_disposal_cap_hint_fail_open():
    """[S2] 帳上某輪欄位壞掉(refuted_set 不是清單)時,處置閘照常結束,不因提示段噴例外、退出碼不變(代碼審 r1 blocker)。"""
    rows = _cap_rows([(5, "major", [5]), (3, "major", [3]), (1, "major", [1])])
    for r in rows:
        if r.get("round") == "r1" and "findings_set" in r:
            r["refuted_set"] = 5
    v, spec = _cap_vault(rows)
    r = run(v, "loop", "status", "caphint", "--disposal", "--spec", str(spec), "--repo", str(v.parent))
    check("S2 欄位壞掉時處置閘不噴例外", "Traceback" not in r.stderr and r.returncode in (0, 1), r.stderr[-400:])


@_cap_real_cutoff
def t_cap_hint_writes_no_extra_ledger():
    """[S11] 印這段不多寫帳:loop next 與沒過關的處置閘前後,審查帳與治理帳行數不變。"""
    rows = _cap_rows([(5, "major", [5]), (3, "major", [3]), (1, "major", [1])])
    v, spec = _cap_vault(rows)
    logs = [v.parent / ".canary-log.jsonl", v.parent / ".governance-log.jsonl"]
    before = [p.read_text(encoding="utf-8").count("\n") if p.exists() else 0 for p in logs]
    run(v, "loop", "next", "caphint")
    run(v, "loop", "status", "caphint", "--disposal", "--spec", str(spec), "--repo", str(v.parent))
    after = [p.read_text(encoding="utf-8").count("\n") if p.exists() else 0 for p in logs]
    check("S11 帳本行數不變", before == after, f"{before} → {after}")


def t_loop_replay_ignores_spec_gate_rows():
    """[凍結判定] 規格閘自己的留痕(kind=spec-gate、不帶輪次)跟審查帳記在同一個編號下;處置閘本來就略過它,
    凍結與回放讀帳卻沒略過,整個迴圈被判成「有的帶輪次有的不帶」而拒凍。出身:2026-09-26 兩份設計審過閘後凍結被擋。
    翻紅釘:拿掉讀帳時略過 spec-gate 那個條件 → 凍結 rc2。"""
    import json as _j, hashlib as _h, subprocess as _sp, tempfile as _tf
    v = mkvault()
    for _c in (["init", "-q"], ["config", "user.email", "t@t"], ["config", "user.name", "t"],
               ["commit", "-qm", "init", "--allow-empty"]):
        _sp.run(["git", "-C", str(v.parent)] + _c, capture_output=True)
    repo = Path(_tf.mkdtemp(prefix="gctl-replay-sg-"))
    for _c in (["init", "-q"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]):
        _sp.run(["git", "-C", str(repo)] + _c, capture_output=True)
    d = repo / "governance" / "review-reports" / "sg"
    d.mkdir(parents=True)
    spec = repo / "sg-spec.md"
    spec.write_text("規則甲:回放要決定論,十個字以上。\n", encoding="utf-8")
    hsp = _h.sha256(spec.read_bytes()).hexdigest()
    rpt = d / "r1-s1.md"
    rpt.write_text("severity: minor\n引句:「回放要決定論,十個字以上」\n", encoding="utf-8")
    snap = d / "r1-snapshot.md"
    snap.write_text(spec.read_text(encoding="utf-8"), encoding="utf-8")
    row = {"ts": "2026-09-20T10:00:00+08:00", "kind": "none", "loop": "sg", "round": "r1",
           "auditor": "s1", "token": "SG1", "severity": "minor", "findings": 1,
           "findings_set": ["f1"], "folded_set": ["f1"], "accepted_set": [],
           "result_sha256": hsp, "reviewed_sha256": hsp,
           "report_path": "governance/review-reports/sg/r1-s1.md", "report_sha256": _h.sha256(rpt.read_bytes()).hexdigest(),
           "snapshot_path": "governance/review-reports/sg/r1-snapshot.md", "snapshot_sha256": _h.sha256(snap.read_bytes()).hexdigest()}
    sg = {"ts": "2026-09-20T09:00:00+08:00", "kind": "spec-gate", "token": "SPEC-1", "loop": "sg", "door": "high"}
    (v.parent / ".canary-log.jsonl").write_text(_j.dumps(sg) + "\n" + _j.dumps(row) + "\n", encoding="utf-8")
    _sp.run(["git", "-C", str(repo), "add", "-A"], capture_output=True)
    _sp.run(["git", "-C", str(repo), "commit", "-qm", "evidence"], capture_output=True)
    r = run(v, "loop", "replay", "sg", "--freeze", "--spec", str(spec), "--repo", str(repo))
    check("凍結:帳上有規格閘留痕照樣凍得起來", r.returncode == 0, r.stdout[-200:] + r.stderr[-300:])
    r = run(v, "loop", "replay", "sg", "--golden", str(repo / "governance" / "replay" / "sg" / "verdict.json"), "--repo", str(repo))
    check("回放:帳上有規格閘留痕照樣對得上凍結判定", r.returncode == 0, r.stdout[-200:] + r.stderr[-300:])


def _replay_fx(loop="rp"):
    """loop replay 測試的共用準備:一個 vault(在 git 裡)、一個卷證 repo(一個迴圈一輪、報告與快照還沒提交)、帳本一列。
    → (v, repo, spec, ledger, d, rpt, row, hsp)。"""
    import json as _j
    import hashlib as _h
    import subprocess as _sp
    import tempfile as _tf
    v = mkvault()
    # 治理帳寫入端要 vault 在 git 裡(rev-parse HEAD 取不到就靜默跳過)——fixture 補上
    _sp0 = __import__("subprocess")
    for _c in (["git", "init", "-q"], ["git", "config", "user.email", "t@t"],
               ["git", "config", "user.name", "t"], ["git", "add", "-A"],
               ["git", "commit", "-qm", "init", "--allow-empty"]):
        _sp0.run(["git", "-C", str(v.parent)] + _c[1:] if _c[0] == "git" else _c, capture_output=True)
    repo = Path(_tf.mkdtemp(prefix="gctl-replay-"))
    _sp.run(["git", "-C", str(repo), "init", "-q"], capture_output=True)
    _sp.run(["git", "-C", str(repo), "config", "user.email", "t@t"], capture_output=True)
    _sp.run(["git", "-C", str(repo), "config", "user.name", "t"], capture_output=True)
    d = repo / "governance" / "review-reports" / "rp"
    d.mkdir(parents=True)
    spec = repo / "rp-spec.md"
    spec.write_text("規則甲:回放要決定論,十個字以上。\n", encoding="utf-8")
    hsp = _h.sha256(spec.read_bytes()).hexdigest()
    rpt = d / "r1-s1.md"
    # cb3 s3-f4:刻意低報形(報告 blocker/帳 minor)——readonly 守衛若被拔,severity 尾巴會寫
    # roster-alerts.log,「不產檔」斷言才分得出「守衛擋住」與「本來就沒事」
    rpt.write_text("severity: blocker\n引句:「回放要決定論,十個字以上」\n", encoding="utf-8")
    snap = d / "r1-snapshot.md"
    snap.write_text(spec.read_text(encoding="utf-8"), encoding="utf-8")
    hr = _h.sha256(rpt.read_bytes()).hexdigest()
    hs = _h.sha256(snap.read_bytes()).hexdigest()
    row = {"ts": "2026-08-20T10:00:00+08:00", "kind": "none", "loop": loop, "round": "r1",
           "auditor": "s1", "token": "RP1", "severity": "minor", "findings": 1,
           "findings_set": ["f1"], "folded_set": ["f1"], "accepted_set": [],
           "result_sha256": hsp, "reviewed_sha256": hsp,
           "report_path": "governance/review-reports/rp/r1-s1.md", "report_sha256": hr,
           "snapshot_path": "governance/review-reports/rp/r1-snapshot.md", "snapshot_sha256": hs}
    ledger = v.parent / ".canary-log.jsonl"
    ledger.write_text(_j.dumps(row) + "\n", encoding="utf-8")
    return v, repo, spec, ledger, d, rpt, row, hsp


def t_loop_replay_freeze_and_golden():
    """[改制回測 S1/S2] 凍結+回放全鏈:閉包完整/spec 活檔免疫/帳本長大不紅/帳被動紅/
    凍結檔被動紅(不誤報邏輯漂移)/golden 過期不紅指路重凍/邏輯漂移紅/唯讀(治理帳零寫入+
    無 roster-alerts)/重凍留痕+歸檔不覆寫/未 commit 卷證拒凍/panel 形狀 rc2 指路。"""
    import json as _j
    import subprocess as _sp
    v, repo, spec, ledger, d, rpt, row, hsp = _replay_fx()

    # ① 凍結模式缺 --spec → rc2
    r = run(v, "loop", "replay", "rp", "--freeze", "--repo", str(repo))
    check("replay:凍結缺 --spec rc2", r.returncode == 2 and "--spec" in r.stderr, r.stderr[:150])
    # ② 卷證未 commit → 拒凍指路
    r = run(v, "loop", "replay", "rp", "--freeze", "--spec", str(spec), "--repo", str(repo))
    check("replay:卷證未 commit 拒凍", r.returncode == 2 and "commit" in r.stderr, r.stderr[:200])
    _sp.run(["git", "-C", str(repo), "add", "-A"], capture_output=True)
    _sp.run(["git", "-C", str(repo), "commit", "-qm", "evidence"], capture_output=True)
    # ②b cb3 s3-f5:commit 過之後又被改(工作樹≠HEAD)→ 同樣拒凍(blob 錨定第二層)
    _orig_rpt = rpt.read_text(encoding="utf-8")
    rpt.write_text(_orig_rpt + "審後又改\n", encoding="utf-8")
    r = run(v, "loop", "replay", "rp", "--freeze", "--spec", str(spec), "--repo", str(repo))
    check("replay:卷證 commit 後被改(≠HEAD)拒凍", r.returncode == 2 and "不一致" in r.stderr, r.stderr[:200])
    rpt.write_text(_orig_rpt, encoding="utf-8")
    # ③ 凍結成功:閉包齊
    gov = v.parent / ".governance-log.jsonl"
    gov_before = gov.read_text(encoding="utf-8").count("\n") if gov.exists() else 0
    r = run(v, "loop", "replay", "rp", "--freeze", "--spec", str(spec), "--repo", str(repo), expect_rc=0)
    vd = _j.loads((repo / "governance" / "replay" / "rp" / "verdict.json").read_text(encoding="utf-8"))
    check("replay:閉包含 engine_rev/spec_sha/全列 sha 集/卷證 blob",
          vd["engine_rev"] and vd["spec_sha"] == hsp and len(vd["all_row_shas"]) == 1
          and all(m.get("git_blob") for m in vd["files"].values()), str(vd)[:200])
    # ④ 回放一致 rc0;spec 活檔後編不影響(G3 用凍結 sha)
    spec.write_text(spec.read_text(encoding="utf-8") + "收斂後合法追記一段。\n", encoding="utf-8")
    gpath = str(repo / "governance" / "replay" / "rp" / "verdict.json")
    r = run(v, "loop", "replay", "rp", "--golden", gpath, "--repo", str(repo))
    check("replay:spec 活檔後編→回放仍一致 rc0(s1-f1 免疫釘)", r.returncode == 0 and "回放一致" in r.stdout,
          f"rc={r.returncode}\n{r.stdout[-200:]}")
    # ⑤ 唯讀:治理帳零寫入+無 roster-alerts.log
    gov_after = gov.read_text(encoding="utf-8").count("\n") if gov.exists() else 0
    check("replay:唯讀——治理帳行數不變", gov_before == gov_after, f"{gov_before}→{gov_after}")
    check("replay:唯讀——不產 roster-alerts.log", not (d / "roster-alerts.log").exists(), "")
    # ⑥ 帳本長大:同 loop 追加新輪 → 列出不紅
    row2 = dict(row); row2["round"] = "r2"; row2["token"] = "RP2"
    for k in ("findings_set", "folded_set", "accepted_set"):
        row2.pop(k)
    with open(ledger, "a", encoding="utf-8") as f:
        f.write(_j.dumps(row2) + "\n")
    r = run(v, "loop", "replay", "rp", "--golden", gpath, "--repo", str(repo))
    check("replay:帳本長大列出且不紅(r2 delta d-f2 釘)", r.returncode == 0 and "帳本長大" in r.stdout,
          f"rc={r.returncode}\n{r.stdout[-200:]}")
    # ⑦ 帳被動:凍結列被改 → 紅
    lines = ledger.read_text(encoding="utf-8").splitlines()
    tampered = [l.replace('"severity": "minor"', '"severity": "clean"') if '"RP1"' in l else l for l in lines]
    ledger.write_text("\n".join(tampered) + "\n", encoding="utf-8")
    r = run(v, "loop", "replay", "rp", "--golden", gpath, "--repo", str(repo))
    check("replay:凍結列被改=帳被動紅 rc1", r.returncode == 1 and "帳被動" in r.stdout, f"rc={r.returncode}\n{r.stdout[-200:]}")
    ledger.write_text("\n".join(lines) + "\n", encoding="utf-8")
    # ⑧ 凍結檔被動:報告被改 → 紅且不稱邏輯漂移
    orig = rpt.read_text(encoding="utf-8")
    rpt.write_text(orig + "事後竄改\n", encoding="utf-8")
    r = run(v, "loop", "replay", "rp", "--golden", gpath, "--repo", str(repo))
    check("replay:卷證被改=凍結檔被動紅、不誤報邏輯漂移(r2 ext-f4 釘)",
          r.returncode == 1 and "凍結檔被動" in r.stdout and "邏輯漂移" not in r.stdout,
          f"rc={r.returncode}\n{r.stdout[-250:]}")
    rpt.write_text(orig, encoding="utf-8")
    # ⑧b cb3 finder-f3/ext-f2:golden 本體被動(已 commit 後被改)→ 紅
    _sp.run(["git", "-C", str(repo), "add", "-A"], capture_output=True)
    _sp.run(["git", "-C", str(repo), "commit", "-qm", "golden-in"], capture_output=True)
    gp = repo / "governance" / "replay" / "rp" / "verdict.json"
    _gorig = gp.read_text(encoding="utf-8")
    gp.write_text(_gorig.replace('"engine_rev"', '"engine_rev_x"', 1) if '"engine_rev"' in _gorig else _gorig + " ", encoding="utf-8")
    r = run(v, "loop", "replay", "rp", "--golden", gpath, "--repo", str(repo))
    check("replay:golden 本體與版控不符=紅(拿 golden 驗 golden 的洞已關)",
          r.returncode == 1 and "golden 本體與版控不符" in r.stdout, f"rc={r.returncode}\n{r.stdout[-250:]}")
    gp.write_text(_gorig, encoding="utf-8")
    # ⑨ golden 過期:engine_rev 不同 → 不紅指路重凍
    vd_old = dict(vd); vd_old["engine_rev"] = "d4-舊制"
    stale = repo / "stale-verdict.json"
    stale.write_text(_j.dumps(vd_old, ensure_ascii=False), encoding="utf-8")
    r = run(v, "loop", "replay", "rp", "--golden", str(stale), "--repo", str(repo))
    check("replay:制度演進=golden 過期不紅、指路重凍(r1 s3-f3 釘)",
          r.returncode == 0 and "golden 過期" in r.stdout and "--freeze" in r.stdout, r.stdout[-250:])
    # ⑨b cb3 s2-f2:制度過期+帳被竄改 → 照樣紅(過期不再提早 return 繞過竄改偵測)
    vd_both = dict(vd_old); vd_both["all_row_shas"] = ["0" * 64]
    both = repo / "stale-tampered.json"
    both.write_text(_j.dumps(vd_both, ensure_ascii=False), encoding="utf-8")
    r = run(v, "loop", "replay", "rp", "--golden", str(both), "--repo", str(repo))
    check("replay:過期+帳被動=紅(過期不得繞過完整性檢查)",
          r.returncode == 1 and "帳被動" in r.stdout and "golden 過期" in r.stdout, f"rc={r.returncode}\n{r.stdout[-300:]}")
    # ⑩ 邏輯漂移:golden 記的判定被改 → 紅列差異
    vd_drift = _j.loads((repo / "governance" / "replay" / "rp" / "verdict.json").read_text(encoding="utf-8"))
    vd_drift["verdict"] = {"rc": 1, "fails": ["G3"]}
    drift = repo / "drift-verdict.json"
    drift.write_text(_j.dumps(vd_drift, ensure_ascii=False), encoding="utf-8")
    r = run(v, "loop", "replay", "rp", "--golden", str(drift), "--repo", str(repo))
    check("replay:同輸入判定不同=邏輯漂移紅並列新舊", r.returncode == 1 and "邏輯漂移" in r.stdout
          and "rc=" in r.stdout.replace("rc=1", "rc="), f"rc={r.returncode}\n{r.stdout[-250:]}")
    # ⑪ 重凍:無 --note rc2;帶 note 歸檔存在且治理帳留痕
    r = run(v, "loop", "replay", "rp", "--freeze", "--spec", str(spec), "--repo", str(repo))
    check("replay:重凍缺 --note rc2", r.returncode == 2 and "--note" in r.stderr, r.stderr[:150])
    _sp.run(["git", "-C", str(repo), "add", "-A"], capture_output=True)
    _sp.run(["git", "-C", str(repo), "commit", "-qm", "spec-evolved"], capture_output=True)
    r = run(v, "loop", "replay", "rp", "--freeze", "--spec", str(spec), "--repo", str(repo),
            "--note", "制度演進重凍測試", expect_rc=0)
    arch_files = list((repo / "governance" / "replay" / "rp").glob("verdict-*.json"))
    check("replay:重凍歸檔存在(不覆寫歷史)", len(arch_files) == 1, str(arch_files))
    gtxt = gov.read_text(encoding="utf-8") if gov.exists() else ""
    check("replay:重凍留痕進治理帳", '"replay-refreeze"' in gtxt and "制度演進重凍測試" in gtxt, gtxt[-200:])
    # ⑪b cb3 r2 d-f19:loop id 含路徑字元 → 拒凍(守衛此前無釘)
    r = run(v, "loop", "replay", "a/b", "--freeze", "--spec", str(spec), "--repo", str(repo))
    check("replay:loop id 含斜線拒凍 rc2", r.returncode == 2 and "路徑字元" in r.stderr, r.stderr[:150])
    # ⑫ panel 形狀(同輪多席各自處置帳)→ rc2 指路
    row_p1 = dict(row); row_p1["loop"] = "rp-panel"; row_p1["token"] = "RPP1"
    row_p2 = dict(row); row_p2["loop"] = "rp-panel"; row_p2["auditor"] = "s2"; row_p2["token"] = "RPP2"
    with open(ledger, "a", encoding="utf-8") as f:
        f.write(_j.dumps(row_p1) + "\n" + _j.dumps(row_p2) + "\n")
    r = run(v, "loop", "replay", "rp-panel", "--freeze", "--spec", str(spec), "--repo", str(repo))
    check("replay:panel 舊制形狀 rc2 指路 --gate --panel", r.returncode == 2 and "--panel" in r.stderr,
          f"rc={r.returncode} {r.stderr[:200]}")


def t_loop_replay_freeze_leaves_no_tmp():
    """凍結成功、重凍缺 --note 被擋、帶 --note 重凍、寫完暫存檔後換上位失敗,跑完 governance/replay/<編號>/ 都不留
    自己的暫存檔;別的行程正在用的暫存檔不動;被擋那次現行 verdict.json 一個字都不動,訊息講明判定檔沒有更新、現行是第幾輪。
    翻紅釘:先寫暫存檔再檢查 --note → ②紅;拿掉呼叫端 finally 的清理 → ④紅;暫存檔用固定名 → ⑤紅。"""
    import subprocess as _sp
    import io, contextlib
    v, repo, spec, _ledger, _d, _rpt, _row, _hsp = _replay_fx()
    _sp.run(["git", "-C", str(repo), "add", "-A"], capture_output=True)
    _sp.run(["git", "-C", str(repo), "commit", "-qm", "evidence"], capture_output=True)
    vdir = repo / "governance" / "replay" / "rp"
    other = vdir / ".verdict.tmp"         # 別的行程(或舊版)正在用的暫存檔:固定名的寫法會把它蓋掉再刪掉

    def _mine():
        return sorted(p.name for p in vdir.glob(".verdict*.tmp") if p != other)
    run(v, "loop", "replay", "rp", "--freeze", "--spec", str(spec), "--repo", str(repo), expect_rc=0)
    check("①凍結成功:不留暫存檔", not _mine(), str(list(vdir.iterdir())))
    other.write_text("別人的", encoding="utf-8")
    before = (vdir / "verdict.json").read_bytes()
    r = run(v, "loop", "replay", "rp", "--freeze", "--spec", str(spec), "--repo", str(repo))
    check("②重凍缺 --note 被擋:不留暫存檔、現行判定不動", r.returncode == 2 and not _mine()
          and (vdir / "verdict.json").read_bytes() == before, str(list(vdir.iterdir())))
    check("②擋下訊息講明判定檔沒有更新、現行是第幾輪", "判定檔沒有更新" in r.stderr and "r1" in r.stderr, r.stderr[-300:])
    check("②擋下時不印處置閘的 PASS(只看尾端或接管線時才不會被誤讀成凍好了;代碼審 r2 正確性席)",
          "GATE PASS" not in r.stdout and "[disposal]" not in r.stdout, r.stdout[-300:])
    _sp.run(["git", "-C", str(repo), "add", "-A"], capture_output=True)
    _sp.run(["git", "-C", str(repo), "commit", "-qm", "golden"], capture_output=True)
    run(v, "loop", "replay", "rp", "--freeze", "--spec", str(spec), "--repo", str(repo), "--note", "重凍測試", expect_rc=0)
    check("③帶 --note 重凍:不留暫存檔", not _mine(), str(list(vdir.iterdir())))
    m = _load_lumos_inproc()

    def _inproc(**patch):
        saved = {k: getattr(m, k) for k in patch if hasattr(m, k)}
        buf = io.StringIO()
        try:
            for k, val in patch.items():
                setattr(m, k, val)
            with contextlib.redirect_stderr(buf), contextlib.redirect_stdout(buf):
                rc = m.cmd_loop_replay(m.Env(v), "rp", freeze=True, spec=str(spec), note="再凍一次", repo=str(repo))
        finally:
            for k, val in saved.items():
                setattr(m, k, val)
        return rc, buf.getvalue()
    # ④ 寫完暫存檔之後才失敗:替身寫完暫存檔就回 rc2,呼叫端要清掉暫存檔、現行判定不動
    def _fail_after_tmp(tmp, target, vdir_, verdict, note=None):
        tmp.write_text("{}", encoding="utf-8")
        return 2, None
    before = (vdir / "verdict.json").read_bytes()
    rc, out = _inproc(_replay_write_verdict=_fail_after_tmp)
    check("④寫完暫存檔才失敗:rc2、不留暫存檔、現行判定不動", rc == 2 and not _mine()
          and (vdir / "verdict.json").read_bytes() == before, f"rc={rc} {list(vdir.iterdir())} {out[-300:]}")
    # ⑤ 真的讓換上位失敗(代碼審 r1 正確性席:④用替身沒走到真的那段):舊判定已歸檔、暫存檔清掉、別人的暫存檔不動
    real_replace = m.os.replace

    def _boom_replace(a, b):
        if str(a).endswith(".tmp"):
            raise OSError("模擬磁碟滿")
        return real_replace(a, b)
    arch_before = set(vdir.glob("verdict-*.json"))
    import time as _t
    _t.sleep(1.1)                                         # 歸檔檔名到秒,跟上一次重凍錯開
    m.os.replace = _boom_replace
    try:
        rc, out = _inproc()
    finally:
        m.os.replace = real_replace
    check("⑤換上位失敗:rc2、印出救法、舊判定已歸檔、不留自己的暫存檔、別人的暫存檔不動",
          rc == 2 and "換上位失敗" in out and len(set(vdir.glob("verdict-*.json")) - arch_before) == 1
          and not _mine() and other.exists(), f"rc={rc} {list(vdir.iterdir())} {out[-300:]}")
    print("  ✓ t_loop_replay_freeze_leaves_no_tmp")


def t_loop_replay_freeze_race_needs_note():
    """開頭檢查時還沒有判定檔、寫入前另一個凍結先寫好了(兩個第一次凍結同時跑),沒帶 --note 的這邊在寫入端也要擋:
    rc2、不丟例外、對方的 verdict.json 一個字不動、不歸檔、不留暫存檔、訊息講判定檔沒有更新(代碼審 code-凍結暫存檔清理 r3)。
    翻紅釘:寫入端不再判 note → 歸檔對方的檔後在 note.strip() 丟 AttributeError。"""
    import subprocess as _sp
    import io, contextlib
    v, repo, spec, _ledger, _d, _rpt, _row, _hsp = _replay_fx()
    _sp.run(["git", "-C", str(repo), "add", "-A"], capture_output=True)
    _sp.run(["git", "-C", str(repo), "commit", "-qm", "evidence"], capture_output=True)
    vdir = repo / "governance" / "replay" / "rp"
    m = _load_lumos_inproc()
    orig = m._replay_git_blob
    other = '{"loop": "rp", "round": "r1", "by": "另一個凍結"}'

    def _race(root, rel, *a, **kw):       # 開頭檢查之後、寫入之前:另一個凍結先把判定檔寫好(多的參數照轉:是不是帳上快照)
        if not (vdir / "verdict.json").exists():
            vdir.mkdir(parents=True, exist_ok=True)
            (vdir / "verdict.json").write_text(other, encoding="utf-8")
        return orig(root, rel, *a, **kw)
    buf = io.StringIO()
    err = None
    try:
        m._replay_git_blob = _race
        with contextlib.redirect_stderr(buf), contextlib.redirect_stdout(buf):
            rc = m.cmd_loop_replay(m.Env(v), "rp", freeze=True, spec=str(spec), note=None, repo=str(repo))
    except Exception as e:                # 就是要看有沒有丟出來
        rc, err = None, e
    finally:
        m._replay_git_blob = orig
    check("寫入端也擋:rc2、不丟例外", err is None and rc == 2, f"rc={rc} err={err!r} {buf.getvalue()[-300:]}")
    check("對方的判定檔不動、不歸檔、不留暫存檔",
          (vdir / "verdict.json").read_text(encoding="utf-8") == other and not list(vdir.glob("verdict-*.json"))
          and not list(vdir.glob(".verdict*.tmp")), str(list(vdir.iterdir())))
    check("訊息講判定檔沒有更新", "判定檔沒有更新" in buf.getvalue(), buf.getvalue()[-300:])
    print("  ✓ t_loop_replay_freeze_race_needs_note")


# ══ 卷證壓縮存放與凍結排除卷證(Projects/卷證壓縮存放與凍結排除卷證_計劃)══
# 舊輪快照可以壓成 <p>.xz 存放:讀側只在「帳上快照、原檔不在」時解壓,解完照帳上指紋驗;壓縮指令只收舊輪快照。


def _evx_xz(data, **kw):
    """用標準庫 lzma 壓成 xz 容器(preset 6,跟壓縮指令同一組)。"""
    import lzma
    kw.setdefault("preset", 6)
    return lzma.compress(bytes(data), format=lzma.FORMAT_XZ, **kw)


def _evx_sha(b):
    import hashlib
    return hashlib.sha256(bytes(b)).hexdigest()


def _evx_git(root, *a):
    return subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True)


def _evx_repo():
    """vault 放在 repo 裡:帳檔與治理帳都在 repo 根;先建一個空提交(治理帳寫入要取得到 HEAD)。→ (v, root)"""
    v = mkvault()
    root = v.parent
    _evx_git(root, "init", "-q")
    _evx_git(root, "config", "user.email", "t@t")
    _evx_git(root, "config", "user.name", "t")
    _evx_git(root, "commit", "-qm", "init", "--allow-empty")
    return v, root


def _evx_commit(root, msg="卷證"):
    _evx_git(root, "add", "-A")
    return _evx_git(root, "commit", "-qm", msg)


def _evx_append(v, row):
    """帳尾直接加一列(測試造帳用;回寫進去的那一行原文)。"""
    import json as _j
    line = _j.dumps(row, ensure_ascii=False)
    with open(v.parent / ".canary-log.jsonl", "a", encoding="utf-8") as f:
        f.write(line + "\n")
    return line


def _evx_loop(v, lid, rounds, content=None, evdir=None):
    """直接寫帳(不走 canary record,快):每輪一份快照 governance/review-reports/<lid>/<rid>-snapshot.patch 與一份報告,
    帳列帶 report/snapshot/spec 三個路徑(spec 就是那一輪的快照,代碼審常見的形狀)。content={rid: 位元組} 指定快照內容。
    → ({rid: 快照 Path}, [寫進帳的原文行])"""
    root = v.parent
    d = Path(evdir) if evdir else root / "governance" / "review-reports" / lid
    d.mkdir(parents=True, exist_ok=True)
    snaps, lines = {}, []
    for rid in rounds:
        snap = d / f"{rid}-snapshot.patch"
        data = (content or {}).get(rid) or f"diff --git a/app.py b/app.py\n+{lid} {rid}\n".encode("utf-8")
        snap.write_bytes(data)
        rpt = d / f"{rid}-s1.md"
        rpt.write_text(f"severity: clean\n{lid} {rid}\n", encoding="utf-8")
        srel, rrel = str(snap.relative_to(root)), str(rpt.relative_to(root))
        lines.append(_evx_append(v, {
            "ts": "2026-12-11T10:00:00+08:00", "kind": "none", "loop": lid, "round": rid, "auditor": "s1",
            "token": f"EVX-{lid}-{rid}", "severity": "clean", "findings": 0,
            "report_path": rrel, "report_sha256": _evx_sha(rpt.read_bytes()),
            "snapshot_path": srel, "snapshot_sha256": _evx_sha(data),
            "spec_path": srel, "result_sha256": _evx_sha(data)}))
        snaps[rid] = snap
    return snaps, lines


def _evx_verdict(root, lid, judge, lines, **over):
    """寫一份現行判定檔 governance/replay/<lid>/verdict.json(形狀照凍結端);over 覆寫頂層鍵(給 None 就拿掉那個鍵)。"""
    import json as _j
    vd = Path(root) / "governance" / "replay" / lid
    vd.mkdir(parents=True, exist_ok=True)
    g = {"loop": lid, "round": judge, "engine_rev": "t", "rows": list(lines),
         "all_row_shas": sorted(_evx_sha(l.encode("utf-8")) for l in lines),
         "files": {}, "verdict": {"rc": 0, "fails": []}}
    for k, val in over.items():
        if val is None:
            g.pop(k, None)
        else:
            g[k] = val
    p = vd / "verdict.json"
    p.write_text(_j.dumps(g, ensure_ascii=False), encoding="utf-8")
    return p


def _evx_tree(d):
    """資料夾底下每支檔的樣子({相對路徑: 位元組或連結目標}),比對「不新增、不刪、不改任何檔」。"""
    import os
    out = {}
    d = Path(d)
    if not d.exists():
        return out
    for p in sorted(d.rglob("*")):
        k = str(p.relative_to(d))
        if p.is_symlink():
            out[k] = ("link", os.readlink(p))
        elif p.is_file():
            out[k] = p.read_bytes()
        else:
            out[k] = "dir"
    return out


def _evx_cmd(v, root, *paths, m=None):
    """同一個行程裡跑壓縮指令,收標準輸出與錯誤 → (rc, 輸出, 例外或 None)。函式還沒做時 rc 是 None(先紅)。"""
    import io, contextlib
    m = m or _load_lumos_inproc()
    buf = io.StringIO()
    exc = None
    rc = None
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        try:
            rc = m.cmd_loop_evidence_xz(m.Env(v), [str(p) for p in paths], repo=str(root))
        except Exception as e:      # 就是要看有沒有丟出來
            exc = e
    return rc, buf.getvalue(), exc


def _evx_gov_count(root, lid):
    """治理帳裡 kind=evidence-xz、nodes 是這個編號的事件數(版控帳與本機帳都看)。"""
    import json as _j
    n = 0
    for name in (".governance-log.jsonl", ".governance-local.jsonl"):
        p = Path(root) / name
        if not p.exists():
            continue
        for ln in p.read_text(encoding="utf-8").splitlines():
            try:
                e = _j.loads(ln)
            except ValueError:
                continue
            if e.get("gate") == "design-loop" and e.get("kind") == "evidence-xz" and e.get("nodes") == [lid]:
                n += 1
    return n


def _evx_unxz(p):
    import lzma
    return lzma.decompress(Path(p).read_bytes(), format=lzma.FORMAT_XZ)


def t_evidence_xz_fallback_verifies_decompressed_sha():
    """[卷證壓縮 S1] 帳上快照原檔不在、旁邊 <p>.xz 內容正確 → _prov_read 判 ok;解壓後內容改一個位元組再壓 → mismatch;
    原檔與 .xz 都不在 → unreadable、第二欄照舊是帳上路徑(不帶 .xz)。
    翻紅釘:_prov_read 的快照鍵不叫快照純讀 → ①判 unreadable;快照純讀不比指紋 → ②判 ok。"""
    m = _load_lumos_inproc()
    d = Path(tempfile.mkdtemp(prefix="gctl-evx-s1-"))
    data = b"diff --git a/x.py b/x.py\n+hello\n" * 200
    want = _evx_sha(data)
    (d / "a.patch.xz").write_bytes(_evx_xz(data))
    pp = lambda s: d / s
    st = m._prov_read({"snapshot_path": "a.patch", "snapshot_sha256": want}, "snapshot_path", pp)
    check("S1①原檔不在、.xz 內容正確 → ok、第二欄是帳上路徑、位元組是原內容",
          st[0] == "ok" and st[1] == "a.patch" and st[2] is not None and bytes(st[2]) == data, str(st[:2]))
    bad = bytearray(data)
    bad[5] ^= 1
    (d / "b.patch.xz").write_bytes(_evx_xz(bad))
    st = m._prov_read({"snapshot_path": "b.patch", "snapshot_sha256": want}, "snapshot_path", pp)
    check("S1②解壓後內容差一個位元組 → mismatch、第二欄是帳上路徑", st[0] == "mismatch" and st[1] == "b.patch", str(st[:2]))
    st = m._prov_read({"snapshot_path": "c.patch", "snapshot_sha256": want}, "snapshot_path", pp)
    check("S1③原檔與 .xz 都不在 → unreadable、第二欄照舊是帳上路徑(不帶 .xz)", st[0] == "unreadable" and st[1] == "c.patch",
          str(st[:2]))
    sr = getattr(m, "_snapshot_read", None)
    got = sr(d / "a.patch", want) if sr else None
    check("S1④快照純讀:(ok, 讀了壓縮檔, 原內容)", got is not None and got[0] == "ok" and got[1] is True and bytes(got[2]) == data,
          str(got[:2] if got else got))


def t_evidence_xz_raw_wins_when_both_exist():
    """[卷證壓縮 S2] 原檔與 .xz 同時在:只讀原檔,.xz 是亂碼也判 ok,而且壓縮檔沒被開(解壓函式沒被叫)。"""
    m = _load_lumos_inproc()
    d = Path(tempfile.mkdtemp(prefix="gctl-evx-s2-"))
    data = b"diff --git a/y.py b/y.py\n+raw\n"
    (d / "a.patch").write_bytes(data)
    (d / "a.patch.xz").write_bytes(b"\x00not-xz-at-all\xff" * 10)
    calls = []
    orig = getattr(m, "_evidence_xz_decompress", None)

    def spy(*a, **k):
        calls.append(a)
        raise AssertionError("原檔在時不該解壓縮檔")
    m._evidence_xz_decompress = spy
    try:
        st = m._prov_read({"snapshot_path": "a.patch", "snapshot_sha256": _evx_sha(data)}, "snapshot_path", lambda s: d / s)
    finally:
        if orig is None:
            del m._evidence_xz_decompress
        else:
            m._evidence_xz_decompress = orig
    check("S2 原檔在、.xz 是亂碼 → ok、讀到原檔內容", st[0] == "ok" and bytes(st[2]) == data, str(st[:2]))
    check("S2 壓縮檔沒被開(解壓函式一次都沒叫)", calls == [], str(calls))
    # 兩份內容不同(.xz 是另一份合法內容)也不影響
    (d / "b.patch").write_bytes(data)
    (d / "b.patch.xz").write_bytes(_evx_xz(b"other content\n"))
    st = m._prov_read({"snapshot_path": "b.patch", "snapshot_sha256": _evx_sha(data)}, "snapshot_path", lambda s: d / s)
    check("S2 .xz 是另一份合法內容 → 照原檔判 ok", st[0] == "ok", str(st[:2]))


def _evx_bombs(d):
    """S3 的七份壞壓縮檔 → [(名字, 位元組)]。1 GiB 全零用 LZMACompressor 分塊餵(不一次配置 1 GiB)。"""
    import lzma, struct, zlib
    c = lzma.LZMACompressor(format=lzma.FORMAT_XZ, preset=6)
    big = bytearray()
    blk = bytes(16 << 20)
    for _ in range(64):
        big += c.compress(blk)
    big += c.flush()
    # 檔頭宣告 256 MiB 字典:先用 4 KiB 字典壓,再把區塊標頭的字典大小那個位元組改成 2^28 的編碼(32)、重算標頭 CRC32
    small = lzma.compress(b"hello", format=lzma.FORMAT_XZ, filters=[{"id": lzma.FILTER_LZMA2, "dict_size": 4096}])
    bh_size = (small[12] + 1) * 4
    bh = bytearray(small[12:12 + bh_size])
    i = 2
    for flag in (0x40, 0x80):
        if bh[1] & flag:
            while bh[i] & 0x80:
                i += 1
            i += 1
    i += 2      # 濾鏡編號 0x21 與屬性長度 1
    bh[i] = 32
    bh[-4:] = struct.pack("<I", zlib.crc32(bytes(bh[:-4])))
    dict_bomb = small[:12] + bytes(bh) + small[12 + bh_size:]
    good = _evx_xz(b"".join(_evx_sha(str(k).encode()).encode() for k in range(4000)))
    return [("output-bomb", bytes(big)), ("dict-bomb", dict_bomb), ("truncated", good[:-100]),
            ("trailing-junk", good + b"junk"), ("padding-4-zero", good + b"\x00" * 4), ("two-streams", good + good),
            ("lzma-alone", lzma.compress(b"legacy lzma alone\n" * 50, format=lzma.FORMAT_ALONE))]


def t_evidence_xz_rejects_bomb_truncated_trailing():
    """[卷證壓縮 S3] 輸出上限調成 4 MiB:輸出炸彈(1 GiB 全零)、檔頭宣告 256 MiB 字典、檔尾截斷、後接垃圾、後接四個零、兩個串流、
    舊式 .lzma 改名,七份都判 unreadable、不丟例外、第二欄是 .xz;前兩份 tracemalloc 尖峰低於 記憶體上限 + 輸出上限 + 兩塊 + 1 MiB。
    翻紅釘:拿掉 memlimit → 字典炸彈尖峰約 256 MiB;拿掉輸出上限 → 輸出炸彈尖峰超過 1 GiB;拿掉結尾檢查 → 補零與雙串流判 ok。"""
    import tracemalloc
    m = _load_lumos_inproc()
    MiB = 1 << 20
    check("S3 前置:輸出上限 512 MiB、解碼記憶體上限 64 MiB",
          getattr(m, "_EVIDENCE_XZ_OUT_MAX", None) == 512 * MiB and getattr(m, "_EVIDENCE_XZ_MEMLIMIT", None) == 64 * MiB,
          f"{getattr(m, '_EVIDENCE_XZ_OUT_MAX', None)} {getattr(m, '_EVIDENCE_XZ_MEMLIMIT', None)}")
    d = Path(tempfile.mkdtemp(prefix="gctl-evx-s3-"))
    bombs = _evx_bombs(d)
    orig = getattr(m, "_EVIDENCE_XZ_OUT_MAX", None)
    m._EVIDENCE_XZ_OUT_MAX = 4 * MiB
    limit = 64 * MiB + 4 * MiB + 2 * MiB + 1 * MiB
    try:
        for name, blob in bombs:
            (d / f"{name}.patch.xz").write_bytes(blob)
            measure = name in ("output-bomb", "dict-bomb")
            if measure:
                tracemalloc.start()
            err = None
            try:
                st = m._prov_read({"snapshot_path": f"{name}.patch", "snapshot_sha256": "0" * 64}, "snapshot_path", lambda s: d / s)
            except Exception as e:
                st, err = (None, None, None), e
            finally:
                peak = tracemalloc.get_traced_memory()[1] if measure else 0
                if measure:
                    tracemalloc.stop()
            check(f"S3 {name}:unreadable、不丟例外、第二欄是 .xz",
                  err is None and st[0] == "unreadable" and st[1] == f"{name}.patch.xz", f"{st[:2]} err={err!r}")
            if measure:
                check(f"S3 {name}:配置尖峰 {peak / MiB:.2f} MiB 低於 {limit // MiB} MiB", peak < limit, f"{peak / MiB:.2f} MiB")
    finally:
        if orig is None:
            del m._EVIDENCE_XZ_OUT_MAX
        else:
            m._EVIDENCE_XZ_OUT_MAX = orig
    # 串流剛好在一次讀取(64 KiB)的邊界結束:解壓器的 unused_data 是空的,後接的資料只看得到「再讀一個位元組」
    import random
    edge = None
    for n in range(65536 - 200, 65536):
        body = random.Random(7).randbytes(n)
        blob = _evx_xz(body)
        if len(blob) == 65536:
            edge = (body, blob)
            break
    check("S3 前置:造得出壓縮後剛好 64 KiB 的串流", edge is not None, "")
    if edge:
        body, blob = edge
        (d / "edge-ok.patch.xz").write_bytes(blob)
        (d / "edge-trail.patch.xz").write_bytes(blob + b"junk")
        ok = m._prov_read({"snapshot_path": "edge-ok.patch", "snapshot_sha256": _evx_sha(body)}, "snapshot_path", lambda s: d / s)
        bad = m._prov_read({"snapshot_path": "edge-trail.patch", "snapshot_sha256": _evx_sha(body)}, "snapshot_path", lambda s: d / s)
        check("S3 串流剛好在讀取邊界結束:乾淨的判 ok、後接垃圾的判 unreadable",
              ok[0] == "ok" and bad[0] == "unreadable" and bad[1] == "edge-trail.patch.xz", f"{ok[:2]} {bad[:2]}")


def t_evidence_xz_no_fallback_when_raw_unreadable():
    """[卷證壓縮 S4] 原檔在但讀不了(資料夾/沒有讀權限/斷掉的符號連結),旁邊各放正確 .xz → unreadable,不改讀壓縮檔;
    原檔不在而 .xz 是資料夾 → unreadable 不丟例外;帳上路徑含 NUL、prov_path 帶 .resolve()→ unreadable 不丟例外。
    翻紅釘:快照純讀改成「讀不到就退到 .xz」→ 前三種判 ok。"""
    import os
    m = _load_lumos_inproc()
    d = Path(tempfile.mkdtemp(prefix="gctl-evx-s4-"))
    data = b"diff --git a/z.py b/z.py\n+z\n"
    want = _evx_sha(data)
    cases = []
    (d / "dir.patch").mkdir()
    cases.append("dir.patch")
    nop = d / "noperm.patch"
    nop.write_bytes(data)
    os.chmod(nop, 0)
    try:
        open(nop, "rb").close()
        can_read = True
    except PermissionError:
        can_read = False
    if can_read:
        print("  (S4 以 root 執行,無讀權限那種讀得到,跳過這一種)")
    else:
        cases.append("noperm.patch")
    os.symlink(str(d / "nowhere"), d / "broken.patch")
    cases.append("broken.patch")
    for c in cases:
        (d / f"{c}.xz").write_bytes(_evx_xz(data))
    try:
        for c in cases:
            err = None
            try:
                st = m._prov_read({"snapshot_path": c, "snapshot_sha256": want}, "snapshot_path", lambda s: d / s)
            except Exception as e:
                st, err = (None,), e
            check(f"S4 原檔 {c} 在但讀不了 → unreadable、不改讀 .xz", err is None and st[0] == "unreadable" and st[1] == c,
                  f"{st[:2]} err={err!r}")
        (d / "xzdir.patch.xz").mkdir()
        err = None
        try:
            st = m._prov_read({"snapshot_path": "xzdir.patch", "snapshot_sha256": want}, "snapshot_path", lambda s: d / s)
        except Exception as e:
            st, err = (None,), e
        check("S4 原檔不在、.xz 是資料夾 → unreadable 不丟例外", err is None and st[0] == "unreadable", f"{st[:2]} err={err!r}")
        err = None
        try:
            st = m._prov_read({"snapshot_path": "a\0b.patch", "snapshot_sha256": want}, "snapshot_path",
                              lambda s: (d / s).resolve())
        except Exception as e:
            st, err = (None,), e
        check("S4 帳上路徑含 NUL、prov_path 帶 .resolve() → unreadable 不丟例外", err is None and st[0] == "unreadable",
              f"{st[:2]} err={err!r}")
    finally:
        os.chmod(nop, 0o644)


def t_evidence_xz_disposal_same_verdict_as_raw():
    """[卷證壓縮 S5] 兩輪、定錨 high、第一輪有資安席的代碼審迴圈:第一輪快照(含 \\xff 與 CRLF)壓成只剩 .xz 前後,
    處置閘每一行 [disposal] 與離開碼逐字相同,兩次都走到資安席「✓」;另一份迴圈資安席 A(快照涵蓋全部檔、報告被改)、
    B(只涵蓋一半)→ 判沒看過、擋下、列出 B 沒看過的檔。
    翻紅釘:資安席一步改回直接讀原檔 → 壓縮後判讀不到。CRLF 那份釘的是「壓縮前後一樣」:解析本來就用 splitlines 切行,
    換行轉換只是讓解出來的文字跟舊的 read_text 逐字相同,拿掉它這支測不出差別(等價變異,記在改壞統計)。"""
    v, root = _evx_repo()
    ledger = v.parent / ".canary-log.jsonl"
    lid = f"code-evx-ds-{_M1U}"
    evd = root / "governance" / "review-reports" / lid
    sp = _sec_loop(v, lid, [("r1", ["app/login.py", "app/extra.py"], ["資安-sonnet", "正確性-sonnet"], "正確性-sonnet"),
                            ("r2", ["app/login.py"], ["邊界-sonnet"], "邊界-sonnet")], evdir=evd)
    snap1 = evd / f"{lid}-r1-snap.patch"
    rel1 = str(snap1.relative_to(root))
    raw = snap1.read_bytes().replace(b"\n", b"\r\n").replace(b"# app/extra.py", b"# app/extra.py \xff", 1)
    snap1.write_bytes(raw)
    nsha = _evx_sha(raw)
    _ledger_rows_edit(ledger, lid, lambda r: r.update(snapshot_sha256=nsha) if r.get("snapshot_path") == rel1 else None)
    a = _sec_gate(v, lid, sp)
    snap1.with_name(snap1.name + ".xz").write_bytes(_evx_xz(raw))
    snap1.unlink()
    import json as _j
    sec_rows = [_j.loads(l) for l in ledger.read_text(encoding="utf-8").splitlines()
                if l.strip() and _j.loads(l).get("loop") == lid and "資安" in str(_j.loads(l).get("auditor"))]
    check("S5 前置:壓縮前跑到資安席 ✓", "[disposal] 資安席: ✓" in a.stdout, a.stdout[-800:])
    check("S5 前置:原檔不在、.xz 在、資安席帳列的 snapshot_path 就是被壓的那份",
          not snap1.exists() and Path(str(snap1) + ".xz").exists() and [r.get("snapshot_path") for r in sec_rows] == [rel1],
          str([r.get("snapshot_path") for r in sec_rows]))
    b = _sec_gate(v, lid, sp)
    check("S5 壓縮後也跑到資安席 ✓", "[disposal] 資安席: ✓" in b.stdout, b.stdout[-800:])
    la = [ln for ln in a.stdout.splitlines() if ln.startswith("[disposal]")]
    lb = [ln for ln in b.stdout.splitlines() if ln.startswith("[disposal]")]
    check("S5 壓縮前後 [disposal] 各行與離開碼逐字相同", la == lb and a.returncode == b.returncode and la,
          f"rc {a.returncode}/{b.returncode}\n" + "\n".join(x for x in la if x not in lb) + "\n--\n" + "\n".join(x for x in lb if x not in la))
    # 資安席 A 報告被改、B 只看過一半:A 的快照不算看過
    lid2 = f"code-evx-ab-{_M1U}"
    evd2 = root / "governance" / "review-reports" / lid2
    sp2 = _sec_loop(v, lid2, [("r1", ["app/a.py", "app/b.py"], ["資安-sonnet", "正確性-sonnet"], "正確性-sonnet"),
                              ("r2", ["app/a.py"], ["資安-opus"], "資安-opus"),
                              ("r3", ["app/a.py", "app/b.py"], ["邊界-sonnet"], "邊界-sonnet")], evdir=evd2)
    rp = evd2 / f"{lid2}-r1-資安-sonnet.md"
    rp.write_text(rp.read_text(encoding="utf-8") + "事後改\n", encoding="utf-8")
    c = _sec_gate(v, lid2, sp2)
    tail = _sec_after(c.stdout)
    check("S5 A 報告指紋不符、B 只涵蓋一半 → 資安席 ✗、列出 B 沒看過的 app/b.py",
          c.returncode == 1 and tail.startswith(": ✗") and "app/b.py" in tail.split("\n")[0] and "沒看過" in tail.split("\n")[0],
          tail[:600])


def t_evidence_xz_report_intake_no_fallback():
    """[卷證壓縮 S6] 報告、收貨紀錄的原檔不在、只剩正確的 .xz → 照舊 unreadable(後援只認快照鍵)。
    翻紅釘:_prov_read 對每個鍵都叫快照純讀 → 兩者判 ok。"""
    m = _load_lumos_inproc()
    d = Path(tempfile.mkdtemp(prefix="gctl-evx-s6-"))
    data = b"severity: clean\nreport body\n"
    for name in ("r1-s1.md", "r1-intake.md"):
        (d / f"{name}.xz").write_bytes(_evx_xz(data))
    for key, name in (("report_path", "r1-s1.md"), ("intake_path", "r1-intake.md")):
        st = m._prov_read({key: name, key.replace("_path", "_sha256"): _evx_sha(data)}, key, lambda s: d / s)
        check(f"S6 {key} 原檔不在、只剩 .xz → unreadable、第二欄是帳上路徑", st[0] == "unreadable" and st[1] == name, str(st[:2]))


def _evx_sec_two_rounds(v, root, tag):
    lid = f"code-evx-{tag}-{_M1U}"
    evd = root / "governance" / "review-reports" / lid
    sp = _sec_loop(v, lid, [("r1", ["app/login.py"], ["資安-sonnet", "正確性-sonnet"], "正確性-sonnet"),
                            ("r2", ["app/login.py"], ["邊界-sonnet"], "邊界-sonnet")], evdir=evd)
    snap1 = evd / f"{lid}-r1-snap.patch"
    return lid, evd, sp, snap1, str(snap1.relative_to(root))


def t_evidence_xz_replay_freeze_records_xz_blob():
    """[卷證壓縮 S7] 閉包裡的舊輪快照只剩已提交的 .xz:凍結成功、files 鍵是帳上路徑、sha256 是帳上快照指紋(=原內容)、
    git_blob 是 .xz 在 HEAD 的編號;.xz 改了沒提交 → 擋;原檔是斷掉的符號連結、旁邊 .xz 已提交 → 擋,訊息講原檔不講 .xz。
    翻紅釘:_replay_git_blob 不認壓縮檔 → ①擋下「還沒 commit」;判「不存在」改用 exists → ③改問 .xz、凍結成功。"""
    import json as _j
    import os
    v, root = _evx_repo()
    lid, evd, sp, snap1, rel1 = _evx_sec_two_rounds(v, root, "fz")
    data = snap1.read_bytes()
    xz = Path(str(snap1) + ".xz")
    xz.write_bytes(_evx_xz(data))
    snap1.unlink()
    _evx_commit(root)
    check("S7 前置:原檔不在、.xz 在", not snap1.exists() and xz.exists(), "")
    r = run(v, "loop", "replay", lid, "--freeze", "--spec", str(sp), "--repo", str(root))
    vj = root / "governance" / "replay" / lid / "verdict.json"
    g = _j.loads(vj.read_text(encoding="utf-8")) if vj.exists() else {}
    meta = (g.get("files") or {}).get(rel1) or {}
    blob = _evx_git(root, "rev-parse", f"HEAD:{rel1}.xz").stdout.strip()
    check("S7①凍結成功(rc0)、閉包含第一輪快照的帳上路徑", r.returncode == 0 and rel1 in (g.get("files") or {}),
          (r.stdout + r.stderr)[-600:])
    check("S7①sha256 是帳上快照指紋(=原內容)、git_blob 是 .xz 在 HEAD 的編號",
          meta.get("sha256") == _evx_sha(data) and meta.get("git_blob") == blob and blob, f"{meta} blob={blob}")
    _evx_commit(root, "判定")
    import lzma
    xz.write_bytes(_evx_xz(data, check=lzma.CHECK_SHA256))
    r = run(v, "loop", "replay", lid, "--freeze", "--spec", str(sp), "--repo", str(root), "--note", "測壓縮檔沒提交")
    check("S7②.xz 改了沒提交 → 擋(rc2)", r.returncode == 2 and "擋下" in r.stderr, (r.stdout + r.stderr)[-400:])
    _evx_git(root, "checkout", "--", f"{rel1}.xz")
    os.symlink(str(evd / "nowhere"), snap1)
    r = run(v, "loop", "replay", lid, "--freeze", "--spec", str(sp), "--repo", str(root), "--note", "測斷鏈")
    blk = [ln for ln in r.stderr.splitlines() if "凍結前置檢查" in ln]
    check("S7③原檔是斷掉的符號連結 → 擋,訊息講原檔、不改問 .xz",
          r.returncode == 2 and blk and rel1 in blk[0] and f"{rel1}.xz" not in blk[0], (r.stdout + r.stderr)[-500:])


def t_evidence_xz_replay_golden_after_compress():
    """[卷證壓縮 S8] 凍結之後才壓第一輪快照:回放不報卷證被動;解壓內容被改 → 報被動;golden rows 一列解不出 → 回放 rc1;
    rows 有一個元素不是字串 → 完整性檢查略過它、不丟例外;files 裡不在任何列 snapshot_path 的路徑照舊直接算指紋(不去找 .xz)。
    翻紅釘:回放完整性檢查不叫快照純讀 → ①報佚失;非快照路徑也走快照純讀 → ⑤判完好。"""
    import json as _j
    v, root = _evx_repo()
    lid, evd, sp, snap1, rel1 = _evx_sec_two_rounds(v, root, "gd")
    _evx_commit(root)
    r = run(v, "loop", "replay", lid, "--freeze", "--spec", str(sp), "--repo", str(root))
    golden = root / "governance" / "replay" / lid / "verdict.json"
    _evx_commit(root, "判定")
    g = _j.loads(golden.read_text(encoding="utf-8")) if golden.exists() else {}
    check("S8 前置:凍結成功、golden 的 files 含第一輪快照", r.returncode == 0 and rel1 in (g.get("files") or {}),
          (r.stdout + r.stderr)[-500:])
    data = snap1.read_bytes()
    xz = Path(str(snap1) + ".xz")
    xz.write_bytes(_evx_xz(data))
    snap1.unlink()
    check("S8 前置:回放時原檔不在、.xz 在", not snap1.exists() and xz.exists(), "")
    r = run(v, "loop", "replay", lid, "--golden", str(golden), "--repo", str(root))
    check("S8①壓縮後回放不報凍結檔被動(rc0)", r.returncode == 0 and "凍結檔被動" not in r.stdout, r.stdout[-600:])
    xz.write_bytes(_evx_xz(data.replace(b"+", b"-", 1)))
    r = run(v, "loop", "replay", lid, "--golden", str(golden), "--repo", str(root))
    check("S8②解壓內容被改 → 報內容被動(rc1)", r.returncode == 1 and "凍結檔被動" in r.stdout and "內容被動" in r.stdout,
          r.stdout[-600:])
    xz.write_bytes(_evx_xz(data))
    out = Path(tempfile.mkdtemp(prefix="gctl-evx-s8-"))
    g3 = dict(g)
    g3["rows"] = ["{壞掉的一列"] + list(g["rows"][1:])
    p3 = out / "g3.json"
    p3.write_text(_j.dumps(g3, ensure_ascii=False), encoding="utf-8")
    r = run(v, "loop", "replay", lid, "--golden", str(p3), "--repo", str(root))
    check("S8③golden rows 一列解不出 → 回放 rc1", r.returncode == 1 and "解析失敗" in r.stdout, r.stdout[-500:])
    m = _load_lumos_inproc()
    chk = getattr(m, "_replay_file_integrity", None)
    g4 = dict(g)
    g4["rows"] = [None] + list(g["rows"])
    err, bad4 = None, None
    try:
        bad4 = chk(Path(root).resolve(), g4) if chk else None
    except Exception as e:
        err = e
    check("S8④rows 有一個元素不是字串 → 完整性檢查略過它、不丟例外、判完好", chk is not None and err is None and bad4 == [],
          f"err={err!r} bad={bad4}")
    extra = evd / "extra-report.md"
    body = b"severity: clean\nextra\n"
    Path(str(extra) + ".xz").write_bytes(_evx_xz(body))
    g5 = dict(g)
    g5["files"] = dict(g["files"])
    erel = str(extra.relative_to(root))
    g5["files"][erel] = {"sha256": _evx_sha(body), "git_blob": None}
    bad5 = chk(Path(root).resolve(), g5) if chk else None
    check("S8⑤files 裡不在任何列 snapshot_path 的路徑照舊直接算指紋(原檔不在就佚失,不找 .xz)",
          bad5 is not None and any(erel in x and "佚失" in x for x in bad5) and not any(rel1 in x for x in bad5), str(bad5))
    xz.unlink()
    bad6 = chk(Path(root).resolve(), g) if chk else None
    check("S8⑥快照的原檔與 .xz 都不在 → 報佚失", bad6 is not None and any(rel1 in x and "佚失" in x for x in bad6), str(bad6))


def t_evidence_xz_cmd_roundtrip_and_idempotent():
    """[卷證壓縮 S9] 壓縮一份 3 MB 的舊輪快照:產生 .xz、解回指紋等於帳上、原檔被刪;再跑 rc0、印已壓過、.xz 不變;
    原檔還在而 .xz 已正確 → 只刪原檔;刪了原檔的兩次各記一筆 evidence-xz 治理事件,已壓過那次不記。
    翻紅釘:指令沒登記 → ①rc2(argparse);已壓過也記治理事件 → ②多一筆。"""
    v, root = _evx_repo()
    lid = f"code-evx-rt-{_M1U}"
    big = b"".join(f"+line {k:07d} {_evx_sha(str(k).encode())[:40]}\n".encode() for k in range(60000))
    snaps, _l = _evx_loop(v, lid, ["r1", "r2"], content={"r1": big})
    p = snaps["r1"]
    want = _evx_sha(big)
    xz = Path(str(p) + ".xz")
    r = run(v, "loop", "evidence-xz", str(p), "--repo", str(root))
    ok1 = r.returncode == 0 and xz.exists() and not p.exists()
    check("S9①壓縮成功:rc0、.xz 在、原檔被刪", ok1, (r.stdout + r.stderr)[-500:])
    check("S9①.xz 解回指紋等於帳上(3 MB 快照)", ok1 and len(big) > 3_000_000 and _evx_sha(_evx_unxz(xz)) == want, "")
    check("S9①記一筆 evidence-xz 治理事件", _evx_gov_count(root, lid) == 1, str(_evx_gov_count(root, lid)))
    before = xz.read_bytes() if xz.exists() else None
    r = run(v, "loop", "evidence-xz", str(p), "--repo", str(root))
    check("S9②重跑:rc0、印已壓過、.xz 位元組不變、原檔仍不在",
          r.returncode == 0 and "已壓過" in (r.stdout + r.stderr) and xz.exists() and xz.read_bytes() == before and not p.exists(),
          (r.stdout + r.stderr)[-400:])
    check("S9②已壓過那次不記治理事件", _evx_gov_count(root, lid) == 1, str(_evx_gov_count(root, lid)))
    lid3 = f"code-evx-rt3-{_M1U}"
    s3, _l3 = _evx_loop(v, lid3, ["r1", "r2"])
    p3 = s3["r1"]
    x3 = Path(str(p3) + ".xz")
    x3.write_bytes(_evx_xz(p3.read_bytes()))
    xb = x3.read_bytes()
    r = run(v, "loop", "evidence-xz", str(p3), "--repo", str(root))
    check("S9③原檔還在、.xz 已正確 → 只刪原檔(rc0、.xz 不變)",
          r.returncode == 0 and not p3.exists() and x3.exists() and x3.read_bytes() == xb, (r.stdout + r.stderr)[-400:])
    check("S9③只刪原檔那次也記一筆 evidence-xz 治理事件", _evx_gov_count(root, lid3) == 1, str(_evx_gov_count(root, lid3)))


def t_evidence_xz_cmd_rejects_out_of_scope():
    """[卷證壓縮 S10] 壓縮指令不收的二十六種情形一律 rc2、卷證資料夾不新增不刪不改任何檔;每種講出自己的原因。
    翻紅釘:逐條拿掉拒絕條件 → 那一種變 rc0 或原因字樣對不上。"""
    import os
    m = _load_lumos_inproc()
    v, root = _evx_repo()
    ev = root / "governance" / "review-reports"
    u = _M1U
    cases = []        # (名稱, 路徑, 原因字樣)

    def add(name, path, why):
        cases.append((name, path, why))
    # 1 卷證資料夾外
    sa, la = _evx_loop(v, f"code-evx-out-{u}", ["r1", "r2"], evdir=root / "elsewhere" / "x")
    add("卷證資料夾外", sa["r1"], "governance/review-reports/")
    # 2 經符號連結的資料夾
    sb, _ = _evx_loop(v, f"code-evx-lnk-{u}", ["r1", "r2"])
    os.symlink(str(sb["r1"].parent), ev / f"link-{u}")
    add("repo 根以下有符號連結", ev / f"link-{u}" / "r1-snapshot.patch", "governance/review-reports/")
    # 3 以 .xz 結尾
    sc, _ = _evx_loop(v, f"code-evx-xzend-{u}", ["r1", "r2"])
    add("以 .xz 結尾", Path(str(sc["r1"]) + ".xz"), ".xz 結尾")
    # 4 沒被帳記過
    stray = ev / f"code-evx-stray-{u}" / "r1-snapshot.patch"
    stray.parent.mkdir(parents=True)
    stray.write_bytes(b"diff --git a/q b/q\n+q\n")
    add("沒被帳記成快照", stray, "沒被帳記成快照")
    # 5、6 被記成報告/收貨紀錄(同時也是別的迴圈的舊輪快照)
    for tag, key in (("rpt", "report_path"), ("itk", "intake_path")):
        s, _ = _evx_loop(v, f"code-evx-{tag}-{u}", ["r1", "r2"])
        rel = str(s["r1"].relative_to(root))
        _evx_append(v, {"kind": "none", "loop": f"code-evx-{tag}x-{u}", "round": "r1", "auditor": "s9",
                        key: rel, key.replace("_path", "_sha256"): _evx_sha(s["r1"].read_bytes())})
        add(f"被記成{'報告' if tag == 'rpt' else '收貨紀錄'}", s["r1"], "報告或收貨紀錄")
    # 7 最新一輪引用
    sl, _ = _evx_loop(v, f"code-evx-latest-{u}", ["r1", "r2"])
    add("最新一輪引用", sl["r2"], "最新一輪")
    # 8 引用它的迴圈有一列缺 round 鍵
    lid8 = f"code-evx-noround-{u}"
    s8, _ = _evx_loop(v, lid8, ["r1", "r2"])
    _evx_append(v, {"kind": "none", "loop": lid8, "auditor": "s2", "severity": "clean", "findings": 0})
    add("迴圈有一列缺 round 鍵", s8["r1"], "輪次有問題")
    # 9 現行判定檔判定輪的快照
    lid9 = f"code-evx-judge-{u}"
    s9, l9 = _evx_loop(v, lid9, ["r1", "r2", "r3"])
    _evx_verdict(root, lid9, "r2", l9)
    add("現行判定檔判定輪的快照", s9["r2"], "判定輪")
    # 10–13 判定檔判不出判定輪
    lid10 = f"code-evx-vlink-{u}"
    s10, l10 = _evx_loop(v, lid10, ["r1", "r2", "r3"])
    real = _evx_verdict(root, f"code-evx-vreal-{u}", "r3", l10)
    vd10 = root / "governance" / "replay" / lid10
    vd10.mkdir(parents=True)
    os.symlink(str(real), vd10 / "verdict.json")
    add("判定檔是符號連結", s10["r1"], "判不出判定輪")
    lid11 = f"code-evx-vjson-{u}"
    s11, l11 = _evx_loop(v, lid11, ["r1", "r2", "r3"])
    vp = _evx_verdict(root, lid11, "r3", l11)
    vp.write_text("{不是 JSON", encoding="utf-8")
    add("判定檔不是合法 JSON", s11["r1"], "判不出判定輪")
    lid12 = f"code-evx-vshas-{u}"
    s12, l12 = _evx_loop(v, lid12, ["r1", "r2", "r3"])
    _evx_verdict(root, lid12, "r3", l12, all_row_shas=None)
    add("判定檔缺 all_row_shas", s12["r1"], "判不出判定輪")
    lid13 = f"code-evx-vrows-{u}"
    s13, l13 = _evx_loop(v, lid13, ["r1", "r2", "r3"])
    _evx_verdict(root, lid13, "r3", l13, rows=list(l13) + [7])
    add("判定檔 rows 有一個元素不是字串", s13["r1"], "判不出判定輪")
    # 14 迴圈編號含 /
    s14, _ = _evx_loop(v, f"code-evx/slash-{u}", ["r1", "r2"], evdir=ev / f"slash-{u}")
    add("迴圈編號含路徑字元", s14["r1"], "路徑字元")
    # 15 超過解壓上限(上限調小)
    s15, _ = _evx_loop(v, f"code-evx-cap-{u}", ["r1", "r2"], content={"r1": b"+" * 5000 + b"\n"})
    add("超過解壓上限", s15["r1"], "超過解壓上限")
    # 16 帳上記過但內容已改
    s16, _ = _evx_loop(v, f"code-evx-chg-{u}", ["r1", "r2"])
    s16["r1"].write_bytes(s16["r1"].read_bytes() + b"+changed\n")
    add("內容已改", s16["r1"], "指紋不符")
    # 17 另有一筆帳列只用 spec_path 引用它
    s17, _ = _evx_loop(v, f"code-evx-spec-{u}", ["r1", "r2"])
    _evx_append(v, {"kind": "none", "loop": f"code-evx-specx-{u}", "round": "r1", "auditor": "s9",
                    "spec_path": str(s17["r1"].relative_to(root)), "result_sha256": "0" * 64})
    add("另有帳列只用 spec_path 引用、材料指紋跟快照不同", s17["r1"], "材料指紋跟快照指紋不同")
    # 17b 只用 spec_path 引用、那列沒記材料指紋
    s17b, _ = _evx_loop(v, f"code-evx-specn-{u}", ["r1", "r2"])
    _evx_append(v, {"kind": "none", "loop": f"code-evx-specnx-{u}", "round": "r1", "auditor": "s9",
                    "spec_path": str(s17b["r1"].relative_to(root))})
    add("另有帳列只用 spec_path 引用、沒記材料指紋", s17b["r1"], "這列沒記快照指紋")
    # 17c 只用 spec_path 引用、材料指紋欄不是字串
    s17c, _ = _evx_loop(v, f"code-evx-specl-{u}", ["r1", "r2"])
    _evx_append(v, {"kind": "none", "loop": f"code-evx-speclx-{u}", "round": "r1", "auditor": "s9",
                    "spec_path": str(s17c["r1"].relative_to(root)),
                    "result_sha256": [_evx_sha(s17c["r1"].read_bytes())]})
    add("另有帳列只用 spec_path 引用、材料指紋不是字串", s17c["r1"], "這列沒記快照指紋")
    # 17d 兩筆只用 spec_path 引用:第一筆材料指紋對、第二筆(另一個迴圈)不對——每一筆都要比,不能只比第一筆
    s17d, _ = _evx_loop(v, f"code-evx-spec2-{u}", ["r1", "r2"])
    _evx_append(v, {"kind": "none", "loop": f"code-evx-spec2xa-{u}", "round": "r1", "auditor": "s8",
                    "spec_path": str(s17d["r1"].relative_to(root)), "result_sha256": _evx_sha(s17d["r1"].read_bytes())})
    _evx_append(v, {"kind": "none", "loop": f"code-evx-spec2xb-{u}", "round": "r1", "auditor": "s9",
                    "spec_path": str(s17d["r1"].relative_to(root)), "result_sha256": "0" * 64})
    add("兩筆只用 spec_path 引用、後一筆材料指紋不同", s17d["r1"], "材料指紋跟快照指紋不同")
    # 17e 同一個迴圈同一輪:快照列之後兩筆拆包列,前一筆對、後一筆不對
    lid17e = f"code-evx-spec3-{u}"
    s17e, _ = _evx_loop(v, lid17e, ["r1"])
    for _i, _sha in ((2, _evx_sha(s17e["r1"].read_bytes())), (3, "f" * 64)):
        _evx_append(v, {"kind": "none", "loop": lid17e, "round": "r1", "auditor": f"s{_i}",
                        "spec_path": str(s17e["r1"].relative_to(root)), "result_sha256": _sha})
    _evx_loop(v, lid17e, ["r2"])
    add("同輪兩筆拆包列、後一筆材料指紋不同", s17e["r1"], "材料指紋跟快照指紋不同")
    # 17f 同上但順序反過來:前一筆不對、後一筆對(只比最後一筆也要抓到)
    lid17f = f"code-evx-spec4-{u}"
    s17f, _ = _evx_loop(v, lid17f, ["r1"])
    for _i, _sha in ((2, "f" * 64), (3, _evx_sha(s17f["r1"].read_bytes()))):
        _evx_append(v, {"kind": "none", "loop": lid17f, "round": "r1", "auditor": f"s{_i}",
                        "spec_path": str(s17f["r1"].relative_to(root)), "result_sha256": _sha})
    _evx_loop(v, lid17f, ["r2"])
    add("同輪兩筆拆包列、前一筆材料指紋不同", s17f["r1"], "材料指紋跟快照指紋不同")
    # 18 第二個硬連結
    s18, _ = _evx_loop(v, f"code-evx-hard-{u}", ["r1", "r2"])
    os.link(s18["r1"], s18["r1"].parent / "hardlink-copy")
    add("有第二個硬連結", s18["r1"], "硬連結")
    # 19 原檔在、旁邊已有解回指紋不等的 .xz
    s19, _ = _evx_loop(v, f"code-evx-xzbad-{u}", ["r1", "r2"])
    Path(str(s19["r1"]) + ".xz").write_bytes(_evx_xz(b"something else\n"))
    add("原檔在、已有的 .xz 指紋不等", s19["r1"], "指紋跟帳上不同")
    # 20 原檔不在、.xz 解回指紋不等
    s20, _ = _evx_loop(v, f"code-evx-xzonly-{u}", ["r1", "r2"])
    Path(str(s20["r1"]) + ".xz").write_bytes(_evx_xz(b"something else\n"))
    s20["r1"].unlink()
    add("原檔不在、.xz 指紋不等", s20["r1"], "指紋跟帳上不同")
    # 21 兩個都不在
    s21, _ = _evx_loop(v, f"code-evx-gone-{u}", ["r1", "r2"])
    s21["r1"].unlink()
    add("原檔與 .xz 都不在", s21["r1"], "都不在")
    check("S10 前置:二十六種情形都造好", len(cases) == 26, str(len(cases)))
    orig_cap = getattr(m, "_EVIDENCE_XZ_OUT_MAX", None)
    for name, path, why in cases:
        trees = (_evx_tree(ev), _evx_tree(root / "elsewhere"))
        if name == "超過解壓上限":
            m._EVIDENCE_XZ_OUT_MAX = 1000
        try:
            rc, out, exc = _evx_cmd(v, root, path, m=m)
        finally:
            if orig_cap is not None:
                m._EVIDENCE_XZ_OUT_MAX = orig_cap
        check(f"S10 {name}:rc2、不動任何檔、原因講「{why}」",
              exc is None and rc == 2 and (_evx_tree(ev), _evx_tree(root / "elsewhere")) == trees and why in out,
              f"rc={rc} exc={exc!r} {out[-300:]}")
    # 規格二十六種之外的保守拒絕:另一個迴圈的帳把同一份快照記成別的指紋 → 不知道該信哪一個,不壓
    s22, _ = _evx_loop(v, f"code-evx-twosha-{u}", ["r1", "r2"])
    _evx_loop(v, f"code-evx-twoshax-{u}", ["r1", "r2"])
    _evx_append(v, {"kind": "none", "loop": f"code-evx-twoshax-{u}", "round": "r1", "auditor": "s9",
                    "snapshot_path": str(s22["r1"].relative_to(root)), "snapshot_sha256": "0" * 64})
    trees = _evx_tree(ev)
    rc, out, exc = _evx_cmd(v, root, s22["r1"], m=m)
    check("S10 帳上同一份快照記了兩種指紋 → rc2、不動任何檔、講「不只一種」",
          exc is None and rc == 2 and _evx_tree(ev) == trees and "不只一種" in out, f"rc={rc} exc={exc!r} {out[-300:]}")


def t_evidence_xz_cmd_split_pack_spec_rows_accepted():
    """[卷證壓縮 S20] 拆包審的帳:同一輪只有一席把整份快照記成 snapshot_path,其餘各席 snapshot_path 記自己那一包、
    spec_path 記整份快照、result_sha256 是整份快照的指紋(工具記帳時自己算的)。這些只用 spec_path 引用的列有指紋可驗、
    而且等於快照指紋 → 照收:rc0、原檔換成 .xz、解回等於原內容;各席自己那一包不動。
    翻紅釘:照舊一律拒絕只用 spec_path 的列 → rc2;不比指紋就收 → 被拒絕案例(rejects_out_of_scope 17)抓到。"""
    m = _load_lumos_inproc()
    v, root = _evx_repo()
    u = _M1U
    lid = f"code-evx-split-{u}"
    snaps, _ = _evx_loop(v, lid, ["r1"])
    whole = snaps["r1"]
    data = whole.read_bytes()
    wrel = str(whole.relative_to(root))
    parts = []
    for i in (2, 3):
        part = whole.parent / f"r1-part{i}.patch"
        pdata = f"diff --git a/p{i}.py b/p{i}.py\n+part {i}\n".encode("utf-8")
        part.write_bytes(pdata)
        rpt = whole.parent / f"r1-s{i}.md"
        rpt.write_text("severity: clean\n", encoding="utf-8")
        _evx_append(v, {"ts": "2026-12-11T10:00:00+08:00", "kind": "none", "loop": lid, "round": "r1", "auditor": f"s{i}",
                        "token": f"EVX-{lid}-r1-s{i}", "severity": "clean", "findings": 0,
                        "report_path": str(rpt.relative_to(root)), "report_sha256": _evx_sha(rpt.read_bytes()),
                        "snapshot_path": str(part.relative_to(root)), "snapshot_sha256": _evx_sha(pdata),
                        "spec_path": wrel, "result_sha256": _evx_sha(data), "reviewed_sha256": _evx_sha(data)})
        parts.append((part, pdata))
    _evx_loop(v, lid, ["r2"])       # 第二輪排在第一輪各席之後(同一輪的列要連續),第一輪才是舊輪
    _evx_commit(root)
    rc, out, exc = _evx_cmd(v, root, whole, m=m)
    xz = Path(str(whole) + ".xz")
    check("S20 拆包審:只用 spec_path 引用的列材料指紋等於快照指紋 → rc0、原檔換成 .xz、解回等於原內容",
          exc is None and rc == 0 and not whole.exists() and xz.is_file() and _evx_unxz(xz) == data,
          f"rc={rc} exc={exc!r} {out[-300:]}")
    check("S20 各席自己那一包不動、沒有多出 .xz",
          all(p.read_bytes() == d and not Path(str(p) + ".xz").exists() for p, d in parts), out[-200:])
    got = m._snapshot_read(whole, _evx_sha(data))
    check("S20 壓完之後讀側用那幾列記的材料指紋讀得回原內容", got[0] == "ok" and got[2] == data, f"{got[0]!r}")


def t_evidence_xz_cmd_keeps_raw_on_failure():
    """[卷證壓縮 S11] 處理時出錯(讀原檔、壓縮 MemoryError、記憶體驗證、寫入、落盤、寫完讀回)→ 原檔在、沒有 .xz、沒有暫存檔、rc1;
    刪原檔丟 OSError → rc1、兩份都在、.xz 正確;兩個檔一個 rc1 一個 rc2 → 總離開碼 1;_IS_WIN 時不開資料夾落盤、照常成功。
    翻紅釘:任一步失敗後不刪剛寫的 .xz → 那一種留下 .xz;總離開碼取最大以外的算法 → 兩檔那次回 2。"""
    import lzma, fcntl, os
    m = _load_lumos_inproc()
    v, root = _evx_repo()
    u = _M1U
    k = [0]

    def fresh():
        k[0] += 1
        s, _ = _evx_loop(v, f"code-evx-fail{k[0]}-{u}", ["r1", "r2"])
        return s["r1"]

    def state(p):
        return (p.exists(), Path(str(p) + ".xz").exists(), sorted(x.name for x in p.parent.glob("*.tmp-wlf")))

    real_sha = getattr(m, "_evidence_xz_sha256", None)

    def run_with(p, patches):
        saved = []
        for obj, attr, val in patches:
            saved.append((obj, attr, getattr(obj, attr)))
            setattr(obj, attr, val)
        try:
            return _evx_cmd(v, root, p, m=m)
        finally:
            for obj, attr, val in reversed(saved):
                setattr(obj, attr, val)

    def oserr(*a, **kw):
        raise OSError(5, "注入的 I/O 錯誤")

    def memerr(*a, **kw):
        raise MemoryError("注入")
    # a 讀原檔丟 OSError(拿掉讀權限)
    p = fresh()
    os.chmod(p, 0)
    try:
        try:
            open(p, "rb").close()
            rootish = True
        except PermissionError:
            rootish = False
        if rootish:
            print("  (S11 以 root 執行,讀原檔失敗那種造不出來,跳過)")
        else:
            rc, out, exc = _evx_cmd(v, root, p, m=m)
            check("S11 讀原檔丟 OSError → rc1、原檔在、沒有 .xz、沒有暫存檔", exc is None and rc == 1 and state(p) == (True, False, []),
                  f"rc={rc} exc={exc!r} {state(p)} {out[-300:]}")
    finally:
        os.chmod(p, 0o644)
    # b 壓縮丟 MemoryError
    p = fresh()
    rc, out, exc = run_with(p, [(lzma, "compress", memerr), (lzma, "LZMACompressor", memerr)])
    check("S11 壓縮丟 MemoryError → rc1、原檔在、沒有 .xz", exc is None and rc == 1 and state(p) == (True, False, []),
          f"rc={rc} exc={exc!r} {state(p)} {out[-300:]}")
    # c 記憶體裡的驗證不過
    p = fresh()
    writes = []
    real_write = m._write_bytes_atomic
    rc, out, exc = run_with(p, [(m, "_evidence_xz_sha256", lambda *a, **kw: "0" * 64),
                                (m, "_write_bytes_atomic", lambda *a, **kw: (writes.append(a[0]), real_write(*a, **kw))[1])])
    check("S11 記憶體驗證不過 → rc1、原檔在、沒有 .xz、一次都沒寫檔、講「記憶體」",
          exc is None and rc == 1 and state(p) == (True, False, []) and writes == [] and "記憶體" in out,
          f"rc={rc} exc={exc!r} {state(p)} writes={writes} {out[-300:]}")
    # d 寫入丟 OSError(真的原子寫入裡 replace 失敗,暫存檔要被它自己刪掉)
    p = fresh()
    rc, out, exc = run_with(p, [(os, "replace", oserr)])
    check("S11 寫入丟 OSError → rc1、原檔在、沒有 .xz、沒有暫存檔", exc is None and rc == 1 and state(p) == (True, False, []),
          f"rc={rc} exc={exc!r} {state(p)} {out[-300:]}")
    # e 落盤失敗
    p = fresh()
    rc, out, exc = run_with(p, [(os, "fsync", oserr), (fcntl, "fcntl", oserr)])
    check("S11 落盤失敗 → rc1、原檔在、剛寫的 .xz 被刪", exc is None and rc == 1 and state(p) == (True, False, []),
          f"rc={rc} exc={exc!r} {state(p)} {out[-300:]}")
    # f 寫完從磁碟讀回指紋對不上(兩次驗證都邊解邊算指紋:第一次是記憶體驗證、照真的;第二次是讀回、給錯的)
    p = fresh()
    n = [0]

    def second_wrong(*a, **kw):
        n[0] += 1
        return real_sha(*a, **kw) if n[0] == 1 else "0" * 64
    rc, out, exc = run_with(p, [(m, "_evidence_xz_sha256", second_wrong)])
    check("S11 寫完讀回指紋不符 → rc1、原檔在、剛寫的 .xz 被刪", exc is None and rc == 1 and state(p) == (True, False, []) and n[0] == 2,
          f"rc={rc} exc={exc!r} {state(p)} calls={n[0]} {out[-300:]}")
    # g 刪原檔丟 OSError
    p = fresh()
    want = _evx_sha(p.read_bytes())
    real_unlink = os.unlink

    def unlink_raw_fails(path, *a, **kw):
        if os.path.abspath(os.fspath(path)) == os.path.abspath(str(p)):
            raise OSError(13, "注入:刪不掉")
        return real_unlink(path, *a, **kw)
    rc, out, exc = run_with(p, [(os, "unlink", unlink_raw_fails)])
    xz = Path(str(p) + ".xz")
    check("S11 刪原檔丟 OSError → rc1、原檔與 .xz 都在、.xz 解回指紋等於帳上",
          exc is None and rc == 1 and p.exists() and xz.exists() and _evx_sha(_evx_unxz(xz)) == want,
          f"rc={rc} exc={exc!r} {state(p)} {out[-300:]}")
    # h 兩個檔:一個寫入失敗(rc1)、一個沒被帳記過(rc2)→ 總離開碼 1
    p = fresh()
    stray = p.parent / "not-in-ledger.patch"
    stray.write_bytes(b"diff --git a/s b/s\n+s\n")
    saved = os.replace
    os.replace = oserr
    try:
        rc, out, exc = _evx_cmd(v, root, p, stray, m=m)
        rc2, out2, exc2 = _evx_cmd(v, root, stray, p, m=m)
    finally:
        os.replace = saved
    check("S11 兩個檔一個 rc1 一個 rc2 → 總離開碼 1(兩種順序都是)", exc is None and exc2 is None and rc == 1 and rc2 == 1,
          f"rc={rc}/{rc2} {out[-200:]} {out2[-200:]}")
    # i _IS_WIN:不開資料夾落盤、照常成功
    p = fresh()
    opened_dirs = []
    real_open = os.open

    def no_dir_open(path, flags, *a, **kw):
        if os.path.isdir(path):
            opened_dirs.append(str(path))
            raise PermissionError(13, "注入:Windows 開不了資料夾")
        return real_open(path, flags, *a, **kw)
    rc, out, exc = run_with(p, [(m, "_IS_WIN", True), (os, "open", no_dir_open)])
    check("S11 _IS_WIN 時略過資料夾落盤:rc0、沒開資料夾、.xz 在、原檔被刪",
          exc is None and rc == 0 and opened_dirs == [] and Path(str(p) + ".xz").exists() and not p.exists(),
          f"rc={rc} exc={exc!r} dirs={opened_dirs} {out[-300:]}")
    # j 刪原檔之前,.xz 本身與所在資料夾都真的落盤過(F_FULLFSYNC 或 fsync,看平台有哪個)
    p = fresh()
    xzp = Path(str(p) + ".xz")
    flushed = []
    real_fsync, real_fcntl = os.fsync, fcntl.fcntl

    def spy_fsync(fd):
        flushed.append((os.fstat(fd).st_ino, p.exists()))
        return real_fsync(fd)

    def spy_fcntl(fd, op, *a):
        if op == getattr(fcntl, "F_FULLFSYNC", object()):
            flushed.append((os.fstat(fd).st_ino, p.exists()))
        return real_fcntl(fd, op, *a)
    rc, out, exc = run_with(p, [(os, "fsync", spy_fsync), (fcntl, "fcntl", spy_fcntl)])
    want_inos = {xzp.stat().st_ino if xzp.exists() else -1, p.parent.stat().st_ino}
    check("S11 刪原檔之前 .xz 與所在資料夾各落盤過",
          exc is None and rc == 0 and want_inos <= {i for i, raw_there in flushed if raw_there},
          f"rc={rc} exc={exc!r} flushed={flushed} want={want_inos} {out[-300:]}")


def t_canary_record_warns_large_evidence():
    """[卷證壓縮 S12] 記帳的報告大於 50 MiB → 照常寫入、離開碼不變,標準錯誤印提醒;剛好 50 MiB 不印。
    翻紅釘:門檻比較改成 >= → 剛好 50 MiB 也印;提醒放到寫帳之前 → (寫帳失敗時也印,另由 S12 的寫入斷言守)。"""
    v = mkvault()
    d = Path(tempfile.mkdtemp(prefix="gctl-evx-s12-"))
    snap = d / "snap.patch"
    snap.write_text("diff --git a/x b/x\n+1\n", encoding="utf-8")
    h = _evx_sha(snap.read_bytes())
    ledger = v.parent / ".canary-log.jsonl"
    rcs = []
    for i, extra in enumerate((0, 1)):
        rpt = d / f"rpt{i}.md"
        n = 50 * 1024 * 1024 + extra
        head = b"severity: clean\n"
        with open(rpt, "wb") as f:
            f.write(head)
            line = b"x" * 1023 + b"\n"
            left = n - len(head)
            while left >= len(line):
                f.write(line)
                left -= len(line)
            f.write(b"y" * left)
        check(f"S12 前置:報告大小 {n}", rpt.stat().st_size == n, str(rpt.stat().st_size))
        before = ledger.read_text(encoding="utf-8").count("\n") if ledger.exists() else 0
        r = run(v, "canary", "record", "none", "--loop", f"evx-s12-{_M1U}", "--round", f"r{i + 1}", "--auditor", "s1",
                "--severity", "clean", "--findings", "0", "--report", str(rpt), "--snapshot", str(snap), "--spec", str(snap),
                "--reviewed", h, "--tier", "standard", "--orchestrator", "claude")
        after = ledger.read_text(encoding="utf-8").count("\n") if ledger.exists() else 0
        rcs.append(r.returncode)
        warned = "50 MiB" in r.stderr and "100 MiB" in r.stderr
        if extra:
            check("S12 50 MiB 加 1 位元組:寫進帳、標準錯誤印提醒(講檔多大、100 MiB 擋推送、多半貼錯檔)",
                  r.returncode == 0 and after == before + 1 and warned and "貼錯檔" in r.stderr and str(n) in r.stderr,
                  r.stderr[-600:])
        else:
            check("S12 剛好 50 MiB:寫進帳、不印提醒", r.returncode == 0 and after == before + 1 and not warned, r.stderr[-600:])
    check("S12 兩次離開碼相同", len(set(rcs)) == 1, str(rcs))
    for i in (0, 1):
        try:
            (d / f"rpt{i}.md").unlink()
        except OSError:
            pass


def t_code_loop_freeze_cmd_excludes_evidence_dir():
    """[卷證壓縮 S13] 技能文件的代碼審凍結指令(只在代碼審的 freeze.md 寫一處)與修補差異指令都帶排除 governance/review-reports/ 的路徑規格;
    凍結前檢查那條帶 --raw、<merge-base>..HEAD 與 -- ':(top)governance/review-reports/'、技能文件不用 --summary;資安席一步抓不到檔名的擋下訊息帶同一組排除;
    照凍結指令在含卷證提交的測試 repo(從子資料夾執行)產出的快照不含卷證資料夾的檔。
    翻紅釘:freeze.md 凍結指令拿掉排除 → ①與⑥翻紅。"""
    import re as _re
    import inspect
    _need_src("skills/lumos-code-loop/SKILL.md", "skills/lumos-code-loop/reference.md", "skills/lumos-design-loop/templates.md")
    src = Path(GRAPHCTL).resolve().parent.parent
    sk = _skill_doc_text(src, "skills/lumos-code-loop/SKILL.md")
    ref = (src / "skills" / "lumos-code-loop" / "reference.md").read_text(encoding="utf-8")
    tpl = (src / "skills" / "lumos-design-loop" / "templates.md").read_text(encoding="utf-8")
    EXC = "-- ':/' ':(top,exclude)governance/review-reports/'"

    def cmd_lines(text, needle):
        return [ln for ln in text.splitlines() if needle in ln and "git" in ln and "diff" in ln]
    sk_freeze = [ln for ln in cmd_lines(sk, "rN-snapshot.patch") if "凍結材料" in ln]
    tpl_rep = [ln for ln in tpl.splitlines() if "rN-repair.patch" in ln and "產生兩版差異" in ln]
    check("S13 reference.md 不另寫一份凍結指令、不叫人產 /tmp 工作副本(單一寫法在入口頁)",
          not cmd_lines(ref, "rN-snapshot.patch") and "/tmp/code-<topic>-diff.patch" not in ref, "")
    for label, lines in (("SKILL.md 凍結材料", sk_freeze), ("templates.md 修補差異", tpl_rep)):
        check(f"S13 {label}:找得到恰一行、帶排除卷證資料夾的路徑規格", len(lines) == 1 and EXC in lines[0], str(lines)[:400])
    pre = [ln for ln in sk.splitlines() if "--raw" in ln and "governance/review-reports/" in ln]
    check("S13 SKILL.md 凍結前檢查:帶 --raw、<merge-base>..HEAD 與 -- ':(top)governance/review-reports/'",
          len(pre) >= 1 and all(x in pre[0] for x in ("--raw", "<merge-base>..HEAD", "-- ':(top)governance/review-reports/'")),
          str(pre)[:400])
    check("S13 技能文件不用 --summary", "--summary" not in sk and "--summary" not in ref, "")
    # 代碼審 r1 合約 C2:review-package 不排除卷證資料夾,不能再寫成跟排除卷證的指令「等價」
    rp_eq = [ln for ln in ref.splitlines() if "review-package" in ln and "等價" in ln]
    check("S13 reference.md 不再把 review-package 寫成跟排除卷證的指令等價", not rp_eq, str(rp_eq)[:400])
    m = _load_lumos_inproc()
    body = inspect.getsource(m._disposal_security_step)
    # 代碼審 r1 架構對齊 C5:印給人看的凍結指令只有一個來源(常數),兩支訊息都用它;技能文件引用不了常數,改斷言文件裡的字串等於常數
    fz = getattr(m, "_EVIDENCE_FREEZE_DIFF_CMD", "")
    check("S13 凍結指令常數帶同一組排除", fz.endswith(EXC) and fz.startswith("git ") and getattr(m, "_EVIDENCE_EXCLUDE_PATHSPEC", None) == EXC, fz)
    check("S13 技能文件凍結材料那行含常數組出來的那條指令", fz and fz in (sk_freeze[0] if sk_freeze else ""),
          str(sk_freeze)[:200])
    # 代碼審 r2 合約 C3:計劃與 Systems/pitfalls-code-loop 裡寫出來的凍結指令(反引號裡、帶 <merge-base>..HEAD 與排除卷證的路徑規格)要跟常數逐字相同,
    # 不准寫成少了 -c core.quotePath=false 或 -U10 的簡化形
    kn = src / "docs" / "lumos-toolchain-knowledge"
    for label, rel in (("計劃", "Projects/卷證壓縮存放與凍結排除卷證_計劃.md"), ("Systems/pitfalls-code-loop", "Systems/pitfalls-code-loop.md")):
        fp = kn / rel
        txt = fp.read_text(encoding="utf-8") if fp.is_file() else ""
        cmds = [c for c in _re.findall(r"`([^`\n]*)`", txt)
                if "diff" in c and "<merge-base>..HEAD" in c and ":(top,exclude)governance/review-reports/" in c]
        check(f"S13 {label} 寫出來的凍結指令跟常數逐字相同(至少一處、沒有簡化形)", bool(fz) and bool(cmds) and all(c == fz for c in cmds),
              str(cmds)[:400])
    rec = inspect.getsource(m.cmd_canary)
    check("S13 資安席一步抓不到檔名的擋下訊息、記帳大檔提醒都用常數,不各寫死一份",
          "_EVIDENCE_FREEZE_DIFF_CMD" in body and "_EVIDENCE_FREEZE_DIFF_CMD" in rec
          and "':(top,exclude)governance/review-reports/'" not in body + rec and "整條分支的 diff(git diff" not in body, "")
    # 照凍結指令在測試 repo 產快照
    cmd = sk_freeze[0] if sk_freeze else ""
    specs = _re.findall(r"'(:[^']*)'", cmd)
    repo = Path(tempfile.mkdtemp(prefix="gctl-evx-s13-"))
    g = lambda *a, cwd=repo: subprocess.run(["git", *a], cwd=str(cwd), capture_output=True, text=True)
    g("init", "-q")
    g("config", "user.email", "t@t")
    g("config", "user.name", "t")
    (repo / "README.md").write_text("hi\n", encoding="utf-8")
    g("add", "-A")
    g("commit", "-qm", "main")
    base = g("rev-parse", "HEAD").stdout.strip()
    (repo / "src").mkdir()
    (repo / "src" / "app.py").write_text("print('x')\n", encoding="utf-8")
    evd = repo / "governance" / "review-reports" / "code-x"
    evd.mkdir(parents=True)
    (evd / "r1-snapshot.patch").write_text("diff --git a/old b/old\n+巢狀\n", encoding="utf-8")
    g("add", "-A")
    g("commit", "-qm", "branch")
    out = g("-c", "core.quotePath=false", "diff", f"{base}..HEAD", "-U10", "--", *specs, cwd=repo / "src")
    files = _re.findall(r"^diff --git a/(\S+)", out.stdout, _re.M)
    check("S13 照技能文件凍結指令(從子資料夾執行)產的快照只有程式檔、不含卷證資料夾",
          specs and out.returncode == 0 and files == ["src/app.py"], f"specs={specs} files={files} {out.stderr[-200:]}")


def t_evidence_xz_limit_boundary():
    """[卷證壓縮 S14] 輸出上限調成 1 MiB:解壓後剛好 1 MiB → ok;1 MiB 加 1 位元組 → unreadable。
    翻紅釘:上限比較改成 >= → 剛好等於那份判讀不到;改成 > 上限+1 → 多一位元組那份判 ok。"""
    m = _load_lumos_inproc()
    d = Path(tempfile.mkdtemp(prefix="gctl-evx-s14-"))
    MiB = 1 << 20
    orig = getattr(m, "_EVIDENCE_XZ_OUT_MAX", None)
    exact = b"".join(b"%07d\n" % k for k in range(MiB // 8))[:MiB]
    exact = exact + b"z" * (MiB - len(exact))
    plus = exact + b"!"
    (d / "exact.patch.xz").write_bytes(_evx_xz(exact))
    (d / "plus.patch.xz").write_bytes(_evx_xz(plus))
    m._EVIDENCE_XZ_OUT_MAX = MiB
    try:
        a = m._prov_read({"snapshot_path": "exact.patch", "snapshot_sha256": _evx_sha(exact)}, "snapshot_path", lambda s: d / s)
        b = m._prov_read({"snapshot_path": "plus.patch", "snapshot_sha256": _evx_sha(plus)}, "snapshot_path", lambda s: d / s)
    finally:
        if orig is None:
            del m._EVIDENCE_XZ_OUT_MAX
        else:
            m._EVIDENCE_XZ_OUT_MAX = orig
    check("S14 前置:兩份大小是 1 MiB 與 1 MiB+1", len(exact) == MiB and len(plus) == MiB + 1, f"{len(exact)} {len(plus)}")
    check("S14 解壓後剛好等於上限 → ok", a[0] == "ok", str(a[:2]))
    check("S14 比上限多一個位元組 → unreadable", b[0] == "unreadable" and b[1] == "plus.patch.xz", str(b[:2]))


def t_evidence_xz_lzma_missing_unreadable():
    """[卷證壓縮 S15] 匯入不了 lzma(sys.modules['lzma'] = None):讀側遇到只剩 .xz 的快照 → unreadable、第二欄是 .xz、讀取函式不印字;
    壓縮指令 rc2 並講明缺 lzma;`lumos --help` 照常 rc0(檔頭不匯入 lzma)。
    翻紅釘:檔頭匯入 lzma → --help 起不來。"""
    import io, contextlib
    m = _load_lumos_inproc()
    d = Path(tempfile.mkdtemp(prefix="gctl-evx-s15-"))
    data = b"diff --git a/l b/l\n+l\n"
    (d / "a.patch.xz").write_bytes(_evx_xz(data))
    v, root = _evx_repo()
    s, _ = _evx_loop(v, f"code-evx-nolz-{_M1U}", ["r1", "r2"])
    saved = sys.modules.get("lzma", "absent")
    sys.modules["lzma"] = None
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(err):
            st = m._prov_read({"snapshot_path": "a.patch", "snapshot_sha256": _evx_sha(data)}, "snapshot_path", lambda p: d / p)
        rc, out, exc = _evx_cmd(v, root, s["r1"], m=m)
    finally:
        if saved == "absent":
            sys.modules.pop("lzma", None)
        else:
            sys.modules["lzma"] = saved
    check("S15 讀側:unreadable、第二欄是 .xz、讀取函式不印字", st[0] == "unreadable" and st[1] == "a.patch.xz" and err.getvalue() == "",
          f"{st[:2]} printed={err.getvalue()[:200]!r}")
    check("S15 壓縮指令:rc2、講明缺 lzma、原檔不動", exc is None and rc == 2 and "lzma" in out and s["r1"].exists(),
          f"rc={rc} exc={exc!r} {out[-300:]}")
    drv = ("import sys, runpy; sys.modules['lzma'] = None; sys.argv = [sys.argv[1], '--help']; "
           "runpy.run_path(sys.argv[0], run_name='__main__')")
    r = subprocess.run([sys.executable, "-c", drv, GRAPHCTL], capture_output=True, text=True)
    check("S15 沒有 lzma 時 lumos --help 照常 rc0", r.returncode == 0 and "loop" in r.stdout, f"rc={r.returncode} {r.stderr[-300:]}")


def t_evidence_xz_tmp_ignored_by_git():
    """[卷證壓縮 S16] .gitignore:卷證資料夾裡原子寫入的暫存檔與回退腳本的暫存檔被忽略;卷證資料夾以外同樣檔名不被忽略。
    翻紅釘:忽略行寫成不限資料夾的 *.tmp-wlf → 圖譜那支也被忽略。"""
    _need_src("skills/lumos-code-loop/SKILL.md")
    src = Path(GRAPHCTL).resolve().parent.parent
    repo = Path(tempfile.mkdtemp(prefix="gctl-evx-s16-"))
    _evx_git(repo, "init", "-q")
    (repo / ".gitignore").write_bytes((src / ".gitignore").read_bytes())
    ins = ["governance/review-reports/code-x/r1-snapshot.patch.xz.123-abcd1234.tmp-wlf",
           "governance/review-reports/code-x/r1-snapshot.patch.restore-tmp"]
    outs = ["docs/lumos-toolchain-knowledge/Systems/x.md.123-abcd1234.tmp-wlf"]
    for rel in ins + outs:
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("x", encoding="utf-8")
    for rel in ins:
        r = _evx_git(repo, "check-ignore", "-q", "--", rel)
        check(f"S16 卷證資料夾裡的 {rel.rsplit('/', 1)[1]} 被忽略", r.returncode == 0, f"rc={r.returncode}")
    for rel in outs:
        r = _evx_git(repo, "check-ignore", "-q", "--", rel)
        check(f"S16 卷證資料夾以外的 {rel.rsplit('/', 1)[1]} 不被忽略", r.returncode == 1, f"rc={r.returncode}")


def t_evidence_xz_cmd_latest_round_ignores_spec_gate_rows():
    """[卷證壓縮 S17] 帳尾補一筆同編號、不帶輪次的規格閘留痕與一筆結局帳列:算最新一輪先篩掉它們,第二輪快照照樣拒絕(講最新一輪引用);
    輪次用了 __ 字首、同一輪被隔開、輪次是 null → 講帳的輪次有問題;帳中間插一行壞 JSON → rc2、講出壞行行號。全部不動任何檔。
    翻紅釘:讀帳不篩規格閘留痕 → 第一份被當成舊輪壓掉;壞行不查 → 壞行那份 rc0。"""
    m = _load_lumos_inproc()
    u = _M1U
    # 1 規格閘留痕與結局帳在帳尾
    v, root = _evx_repo()
    ev = root / "governance" / "review-reports"
    lid = f"code-evx-sg-{u}"
    s, _ = _evx_loop(v, lid, ["r1", "r2"])
    _evx_append(v, {"kind": "spec-gate", "loop": lid, "plan": "x", "door": "y"})
    _evx_append(v, {"kind": "none", "loop": lid, "outcome": "converged"})
    tr = _evx_tree(ev)
    rc, out, exc = _evx_cmd(v, root, s["r2"], m=m)
    check("S17 帳尾有規格閘留痕與結局帳 → 第二輪仍是最新一輪、rc2、講最新一輪引用、不動任何檔",
          exc is None and rc == 2 and "最新一輪" in out and _evx_tree(ev) == tr, f"rc={rc} exc={exc!r} {out[-300:]}")
    # 2–4 帳的輪次有問題
    for name, fn in (("輪次用了 __ 字首", lambda lid_, rows: rows.__setitem__(1, dict(rows[1], round="__x"))),
                     ("同一輪被隔開又出現", lambda lid_, rows: rows.append(dict(rows[0], token="again"))),
                     ("輪次是 null", lambda lid_, rows: rows.__setitem__(1, dict(rows[1], round=None)))):
        v, root = _evx_repo()
        ev = root / "governance" / "review-reports"
        lid = f"code-evx-bad-{u}"
        s, lines = _evx_loop(v, lid, ["r1", "r2", "r3"])
        import json as _j
        rows = [_j.loads(l) for l in lines]
        fn(lid, rows)
        (v.parent / ".canary-log.jsonl").write_text("".join(_j.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        tr = _evx_tree(ev)
        rc, out, exc = _evx_cmd(v, root, s["r1"], m=m)
        check(f"S17 {name} → rc2、講帳的輪次有問題、不動任何檔",
              exc is None and rc == 2 and "輪次有問題" in out and _evx_tree(ev) == tr, f"rc={rc} exc={exc!r} {out[-300:]}")
    # 5 帳中間一行壞 JSON
    v, root = _evx_repo()
    ev = root / "governance" / "review-reports"
    lid = f"code-evx-badline-{u}"
    s, _ = _evx_loop(v, lid, ["r1"])
    with open(v.parent / ".canary-log.jsonl", "a", encoding="utf-8") as f:
        f.write("{壞掉的一行\n")
    _evx_loop(v, lid, ["r2"])
    tr = _evx_tree(ev)
    rc, out, exc = _evx_cmd(v, root, s["r1"], m=m)
    check("S17 帳中間一行壞 JSON → rc2、講出壞行行號(第 2 行)、不動任何檔",
          exc is None and rc == 2 and "第 2 行" in out and _evx_tree(ev) == tr, f"rc={rc} exc={exc!r} {out[-300:]}")


def t_evidence_xz_cmd_big_verdict_file_ok():
    """[卷證壓縮 S18] 三輪迴圈、現行判定檔判定輪是第三輪、rows 塞到整份大於 256 KB:照常判出判定輪,第一輪快照壓縮成功。
    翻紅釘:讀判定檔改用預設 256 KB 上限 → 判不出判定輪、rc2。"""
    m = _load_lumos_inproc()
    v, root = _evx_repo()
    lid = f"code-evx-bigv-{_M1U}"
    s, lines = _evx_loop(v, lid, ["r1", "r2", "r3"])
    import json as _j
    pad = [_j.dumps({"loop": lid, "round": "r2", "auditor": f"pad{k}", "note": "x" * 1000}) for k in range(300)]
    vp = _evx_verdict(root, lid, "r3", list(lines) + pad)
    check("S18 前置:判定檔大於 256 KB", vp.stat().st_size > 256 * 1024, str(vp.stat().st_size))
    rc, out, exc = _evx_cmd(v, root, s["r1"], m=m)
    check("S18 判定檔大於 256 KB → 照常判出判定輪、第一輪快照壓縮成功(rc0、.xz 在、原檔被刪)",
          exc is None and rc == 0 and Path(str(s["r1"]) + ".xz").exists() and not s["r1"].exists(), f"rc={rc} exc={exc!r} {out[-300:]}")


def t_evidence_xz_refreeze_then_compress_judge_round():
    """[卷證壓縮 S19] 判定檔的判定輪就是要壓的那一輪:壓縮先 rc2(講要先重凍);照技能文件把新一輪卷證暫時提交、帶 --note 重凍到新一輪後,
    壓縮成功;對新判定檔回放不報紅、回放讀到的第一輪快照是 .xz 那條。
    翻紅釘:壓縮指令不看判定檔 → 第一次就壓成功。"""
    import json as _j
    m = _load_lumos_inproc()
    v, root = _evx_repo()
    lid = f"code-evx-rf-{_M1U}"
    evd = root / "governance" / "review-reports" / lid
    sp1 = _sec_loop(v, lid, [("r1", ["app/login.py"], ["資安-sonnet", "正確性-sonnet"], "正確性-sonnet")], evdir=evd)
    snap1 = evd / f"{lid}-r1-snap.patch"
    rel1 = str(snap1.relative_to(root))
    _evx_commit(root)
    r = run(v, "loop", "replay", lid, "--freeze", "--spec", str(sp1), "--repo", str(root))
    _evx_commit(root, "判定 r1")
    check("S19 前置:只有第一輪時凍結成功", r.returncode == 0, (r.stdout + r.stderr)[-400:])
    sp2 = _sec_loop(v, lid, [("r2", ["app/login.py"], ["邊界-sonnet"], "邊界-sonnet")], evdir=evd)
    rc, out, exc = _evx_cmd(v, root, snap1, m=m)
    check("S19①判定輪就是第一輪 → 壓縮 rc2、講判定輪要先重凍、原檔在",
          exc is None and rc == 2 and "判定輪" in out and "重凍" in out and snap1.exists(), f"rc={rc} exc={exc!r} {out[-300:]}")
    _evx_commit(root, "第二輪卷證(暫時提交)")
    r = run(v, "loop", "replay", lid, "--freeze", "--spec", str(sp2), "--repo", str(root), "--note", "開了第二輪,要壓第一輪快照")
    vj = root / "governance" / "replay" / lid / "verdict.json"
    g = _j.loads(vj.read_text(encoding="utf-8")) if vj.exists() else {}
    check("S19②帶 --note 重凍 → rc0、判定輪是第二輪", r.returncode == 0 and g.get("round") == "r2", (r.stdout + r.stderr)[-400:])
    _evx_commit(root, "重凍")
    rc, out, exc = _evx_cmd(v, root, snap1, m=m)
    xz = Path(str(snap1) + ".xz")
    check("S19③重凍後壓縮第一輪快照成功", exc is None and rc == 0 and xz.exists() and not snap1.exists(), f"rc={rc} exc={exc!r} {out[-300:]}")
    check("S19④回放前:第一輪原檔不在、.xz 在、新判定檔的 files 含第一輪快照",
          not snap1.exists() and xz.exists() and rel1 in (g.get("files") or {}), str(list((g.get("files") or {}).keys()))[:300])
    r = run(v, "loop", "replay", lid, "--golden", str(vj), "--repo", str(root))
    check("S19⑤對新判定檔回放不報紅(rc0)", r.returncode == 0 and "⛔" not in r.stdout, r.stdout[-600:])


def t_evidence_xz_loop_next_reviewed_spec_exists():
    """[卷證壓縮 代碼審 r1 通才 C1、邊界 C2] 最新一輪的列沒帶 spec_path、更早一輪帶的那份(就是它的快照)已壓成只剩 .xz:
    `loop next` 判「上次審的材料現在在不在」要算在(跟讀側同一個判法),文字模式不印「這個檔案現在不在了」、講已壓縮存放;
    原檔與 .xz 都不在時照舊判不在。
    翻紅釘:exists 只看原檔 → ①判不在。"""
    import json as _j
    v, root = _evx_repo()
    lid = f"code-evx-nx-{_M1U}"
    snaps, _l = _evx_loop(v, lid, ["r1"])
    p = snaps["r1"]
    rpt = p.parent / "r2-s1.md"
    rpt.write_text("severity: clean\nr2\n", encoding="utf-8")
    _evx_append(v, {"ts": "2026-12-11T11:00:00+08:00", "kind": "none", "loop": lid, "round": "r2", "auditor": "s1",
                    "token": f"EVX-{lid}-r2", "severity": "clean", "findings": 0,
                    "report_path": str(rpt.relative_to(root)), "report_sha256": _evx_sha(rpt.read_bytes())})
    r0 = run(v, "loop", "next", lid, "--json", "--repo", str(root))
    t0 = run(v, "loop", "next", lid, "--repo", str(root))
    try:
        rs0 = _j.loads(r0.stdout).get("reviewed_spec") or {}
    except ValueError:
        rs0 = {}
    line0 = next((ln for ln in t0.stdout.splitlines() if "帳上最後記到的審查材料" in ln), "")
    check("⓪原檔在(沒壓):exists 真、不標壓縮、文字不講壓縮", rs0.get("exists") is True and "compressed" not in rs0 and line0 and "壓縮" not in line0,
          f"{rs0} {line0}")
    Path(str(p) + ".xz").write_bytes(_evx_xz(p.read_bytes()))
    p.unlink()
    r = run(v, "loop", "next", lid, "--json", "--repo", str(root))
    try:
        rs = _j.loads(r.stdout).get("reviewed_spec") or {}
    except ValueError:
        rs = {}
    check("前置:帳上最後記到的材料是第一輪那份、不是最後一輪", rs.get("path") == str(p.relative_to(root)) and rs.get("is_latest_round") is False,
          (r.stdout + r.stderr)[-400:])
    check("①原檔不在、旁邊 .xz 在 → reviewed_spec.exists 是真", rs.get("exists") is True, str(rs))
    t = run(v, "loop", "next", lid, "--repo", str(root))
    line = next((ln for ln in t.stdout.splitlines() if "帳上最後記到的審查材料" in ln), "")
    check("①文字模式不講「現在不在了」、講已壓縮存放", line and "現在不在了" not in line and "壓縮" in line, t.stdout[-600:])
    Path(str(p) + ".xz").unlink()
    r = run(v, "loop", "next", lid, "--json", "--repo", str(root))
    try:
        rs = _j.loads(r.stdout).get("reviewed_spec") or {}
    except ValueError:
        rs = {}
    check("②原檔與 .xz 都不在 → 照舊判不在", rs.get("exists") is False, str(rs))


def t_evidence_xz_loop_next_broken_xz_not_compressed():
    """[卷證壓縮 代碼審 r2 邊界 C1] `loop next` 只在旁邊的 .xz 用讀側同一支解壓讀得出來、內容指紋等於帳上記的快照指紋時才講「已壓縮存放」;
    ①旁邊 .xz 正確 → 講已壓縮存放;②旁邊是 0 位元組的 .xz、③旁邊同名的是資料夾、④.xz 解得開但內容跟帳上指紋不符
    → 文字與 --json 都不講「讀側會自己解壓」、照舊判不在;⑤兩個都不在 → 照舊判不在;
    ⑥帳上沒記這份的快照指紋、.xz 解得開 → 講旁邊有同名 .xz 但沒驗內容,不講「讀側會自己解壓」。
    翻紅釘:判法只看 .xz 在不在 → ②③④紅;不比帳上指紋 → ④紅;沒指紋也講已壓縮存放 → ⑥紅;帳上指紋不限同一路徑(混進第二輪自己的快照指紋)→ ①紅;
    ⑦同一份快照帳上記了兩種指紋 → 只講沒驗;改成隨便挑一個比 → ⑦紅。"""
    import json as _j
    v, root = _evx_repo()
    lid = f"code-evx-nb-{_M1U}"
    snaps, _l = _evx_loop(v, lid, ["r1"])
    p = snaps["r1"]
    data = p.read_bytes()
    rpt = p.parent / "r2-s1.md"
    rpt.write_text("severity: clean\nr2\n", encoding="utf-8")
    snap2 = p.parent / "r2-snapshot.patch"
    snap2.write_bytes(b"diff --git a/b.py b/b.py\n+r2 other\n")
    # 第二輪記了自己的快照(指紋不同、沒帶 spec_path):帳上指紋只能取跟在審材料同一路徑的那份
    _evx_append(v, {"ts": "2026-12-11T11:00:00+08:00", "kind": "none", "loop": lid, "round": "r2", "auditor": "s1",
                    "token": f"EVX-{lid}-r2", "severity": "clean", "findings": 0,
                    "report_path": str(rpt.relative_to(root)), "report_sha256": _evx_sha(rpt.read_bytes()),
                    "snapshot_path": str(snap2.relative_to(root)), "snapshot_sha256": _evx_sha(snap2.read_bytes())})
    xz = Path(str(p) + ".xz")
    p.unlink()

    def _both(lp=lid):
        r = run(v, "loop", "next", lp, "--json", "--repo", str(root))
        try:
            rs = _j.loads(r.stdout).get("reviewed_spec") or {}
        except ValueError:
            rs = {"_raw": (r.stdout + r.stderr)[-300:]}
        t = run(v, "loop", "next", lp, "--repo", str(root))
        line = next((ln for ln in t.stdout.splitlines() if "帳上最後記到的審查材料" in ln), "")
        return rs, line

    xz.write_bytes(_evx_xz(data))
    rs, line = _both()
    check("①旁邊 .xz 正確:exists 真、標壓縮(xz=ok)、文字講已壓縮存放", rs.get("exists") is True and rs.get("compressed") is True
          and rs.get("xz") == "ok"
          and "已壓縮存放" in line and "現在不在了" not in line, f"{rs} {line}")
    xz.write_bytes(b"")
    rs, line = _both()
    check("②旁邊是 0 位元組的 .xz:exists 假、不標壓縮、文字不講讀側會自己解壓、講不在與 .xz 讀不出來",
          rs.get("exists") is False and "compressed" not in rs and "自己解壓" not in line and "現在不在了" in line and ".xz" in line,
          f"{rs} {line}")
    xz.unlink()
    xz.mkdir()
    rs, line = _both()
    check("③旁邊同名的是資料夾:exists 假、不標壓縮、文字不講讀側會自己解壓",
          rs.get("exists") is False and "compressed" not in rs and "自己解壓" not in line and "現在不在了" in line, f"{rs} {line}")
    xz.rmdir()
    xz.write_bytes(_evx_xz(data + b"+tampered\n"))
    rs, line = _both()
    check("④.xz 解得開但內容跟帳上指紋不符:exists 假、不標壓縮、文字講指紋不符",
          rs.get("exists") is False and "compressed" not in rs and "自己解壓" not in line and "不符" in line, f"{rs} {line}")
    xz.unlink()
    rs, line = _both()
    check("⑤原檔與 .xz 都不在:照舊判不在、不標壓縮", rs.get("exists") is False and "compressed" not in rs
          and "現在不在了" in line and ".xz" not in line, f"{rs} {line}")
    lid6 = f"code-evx-nb6-{_M1U}"
    d6 = root / "governance" / "review-reports" / lid6
    d6.mkdir(parents=True, exist_ok=True)
    s6 = d6 / "r1-spec.md"
    s6.write_bytes(b"spec body\n")
    rel6 = str(s6.relative_to(root))
    for rid in ("r1", "r2"):
        rp6 = d6 / f"{rid}-s1.md"
        rp6.write_text(f"severity: clean\n{rid}\n", encoding="utf-8")
        row = {"ts": "2026-12-11T10:00:00+08:00", "kind": "none", "loop": lid6, "round": rid, "auditor": "s1",
               "token": f"EVX-{lid6}-{rid}", "severity": "clean", "findings": 0,
               "report_path": str(rp6.relative_to(root)), "report_sha256": _evx_sha(rp6.read_bytes())}
        if rid == "r1":
            row.update(spec_path=rel6, result_sha256=_evx_sha(s6.read_bytes()))
        _evx_append(v, row)
    Path(str(s6) + ".xz").write_bytes(_evx_xz(s6.read_bytes()))
    s6.unlink()
    rs, line = _both(lid6)
    check("⑥帳上沒記快照指紋、.xz 解得開:講旁邊有同名 .xz 但沒驗內容,不講讀側會自己解壓、不標已驗",
          rs.get("compressed") is True and rs.get("xz") == "unverified" and "自己解壓" not in line and "沒驗" in line,
          f"{rs} {line}")
    lid7 = f"code-evx-nb7-{_M1U}"
    s7, _l7 = _evx_loop(v, lid7, ["r1"])
    p7 = s7["r1"]
    d7 = p7.read_bytes()
    rp7 = p7.parent / "r1-s9.md"
    rp7.write_text("severity: clean\nr1 s9\n", encoding="utf-8")
    _evx_append(v, {"ts": "2026-12-11T10:30:00+08:00", "kind": "none", "loop": lid7, "round": "r1", "auditor": "s9",
                    "token": f"EVX-{lid7}-r1-s9", "severity": "clean", "findings": 0,
                    "report_path": str(rp7.relative_to(root)), "report_sha256": _evx_sha(rp7.read_bytes()),
                    "snapshot_path": str(p7.relative_to(root)), "snapshot_sha256": _evx_sha(b"another content\n")})
    rr7 = p7.parent / "r2-s1.md"
    rr7.write_text("severity: clean\nr2\n", encoding="utf-8")
    _evx_append(v, {"ts": "2026-12-11T11:00:00+08:00", "kind": "none", "loop": lid7, "round": "r2", "auditor": "s1",
                    "token": f"EVX-{lid7}-r2", "severity": "clean", "findings": 0,
                    "report_path": str(rr7.relative_to(root)), "report_sha256": _evx_sha(rr7.read_bytes())})
    Path(str(p7) + ".xz").write_bytes(_evx_xz(d7))
    p7.unlink()
    rs, line = _both(lid7)
    check("⑦前置:帳讀得動、取到的是第一輪那份", rs.get("path") == str(p7.relative_to(root)), str(rs))
    check("⑦同一份快照帳上記了兩種指紋:判不出該比哪個,只講旁邊有 .xz、沒驗內容(不挑一個比)",
          rs.get("xz") == "unverified" and "自己解壓" not in line and "沒驗" in line, f"{rs} {line}")


def _evx_next_timed(v, root, lid, *extra, limit=20):
    """跑 loop next(帶期限;卡住不拖垮測試總檔)→ (reviewed_spec 字典或 None, 文字那一行, 是否逾時, 秒數)。
    --json 與文字各跑一次,任一次逾時就回逾時。"""
    import json as _j
    import time
    t0 = time.monotonic()
    try:
        rj = subprocess.run([sys.executable, GRAPHCTL, "--vault", str(v), "loop", "next", lid, "--json", "--repo", str(root), *extra],
                            capture_output=True, text=True, timeout=limit)
        rt = subprocess.run([sys.executable, GRAPHCTL, "--vault", str(v), "loop", "next", lid, "--repo", str(root), *extra],
                            capture_output=True, text=True, timeout=limit)
    except subprocess.TimeoutExpired:
        return None, "", True, time.monotonic() - t0
    try:
        rs = _j.loads(rj.stdout).get("reviewed_spec") or {}
    except ValueError:
        rs = {"_raw": (rj.stdout + rj.stderr)[-300:]}
    line = next((ln for ln in rt.stdout.splitlines() if "帳上最後記到的審查材料" in ln), "")
    return rs, line, False, time.monotonic() - t0


def _evx_child(code, limit=15):
    """另開一個 Python 子程序載入 scripts/lumos 當模組(名字 m)跑一段程式、帶期限;卡住就砍掉、回逾時,不讓測試總檔自己卡住。
    → (stdout 最後一行, 是否逾時, stderr 尾巴)"""
    pre = ("import importlib.machinery, importlib.util, sys\n"
           f"_l = importlib.machinery.SourceFileLoader('_lumos_child', {GRAPHCTL!r})\n"
           "_s = importlib.util.spec_from_loader('_lumos_child', _l)\n"
           "m = importlib.util.module_from_spec(_s)\n_l.exec_module(m)\n")
    try:
        r = subprocess.run([sys.executable, "-c", pre + code], capture_output=True, text=True, timeout=limit)
    except subprocess.TimeoutExpired:
        return "", True, ""
    lines = r.stdout.strip().splitlines()
    return (lines[-1] if lines else ""), False, r.stderr[-400:]


def t_evidence_xz_fifo_not_hang():
    """[卷證壓縮 代碼審 r3 邊界 C1] 原檔不在、旁邊的同名 .xz 是具名管道(沒有寫入端,一般開檔會一直等):這個功能每個「開 .xz 來讀」的入口
    都當讀不出來、幾秒內回來——①loop next(--json 與文字)講讀不出來、exists 假;②快照純讀(處置閘與回放都走它)回 unreadable、
    第二欄是真(讀的是壓縮檔);③壓縮指令驗既有 .xz 那一處——寫入前檢查本來就拒絕不是一般檔案的 .xz(對照),模擬「檢查完才被換成管道」
    (把寫入前檢查換成放行)也不卡、rc2;④指到一般 .xz 的符號連結照舊讀得到(ok)。
    每個入口都在子程序裡跑、帶期限,逾時就判紅,測試總檔不會卡住。
    ⑤管道裡已經有合法的 xz 內容、寫入端已關:不問型別就會讀成 ok,只靠不等待開擋不住。
    翻紅釘:開 .xz 前不先用不等待的方式開 → ①②③逾時紅;不問開到的是不是一般檔案 → ⑤紅;不是一般檔案時沒關掉 → ⑤描述元數紅;一律拒絕符號連結 → ④紅。"""
    import os
    v, root = _evx_repo()
    lid = f"code-evx-ff-{_M1U}"
    snaps, _l = _evx_loop(v, lid, ["r1"])
    p = snaps["r1"]
    rp2 = p.parent / "r2-s1.md"
    rp2.write_text("severity: clean\nr2\n", encoding="utf-8")
    _evx_append(v, {"ts": "2026-12-11T11:00:00+08:00", "kind": "none", "loop": lid, "round": "r2", "auditor": "s1",
                    "token": f"EVX-{lid}-r2", "severity": "clean", "findings": 0,
                    "report_path": str(rp2.relative_to(root)), "report_sha256": _evx_sha(rp2.read_bytes())})
    data = p.read_bytes()
    want = _evx_sha(data)
    xz = Path(str(p) + ".xz")
    p.unlink()
    os.mkfifo(xz)
    rs, line, to, dt = _evx_next_timed(v, root, lid)
    check("①loop next:旁邊 .xz 是具名管道 → 幾秒內回來、xz=unreadable、exists 假、文字講讀不出來",
          not to and rs.get("xz") == "unreadable" and rs.get("exists") is False and "讀不出來" in line,
          f"逾時={to} {dt:.1f}s {rs} {line}")
    out, to2, err = _evx_child(f"print(m._snapshot_read({str(p)!r}, {want!r})[:2])")
    check("②快照純讀:旁邊 .xz 是具名管道 → 幾秒內回 (unreadable, True)", not to2 and out == "('unreadable', True)",
          f"逾時={to2} {out!r} {err}")
    out, to2, err = _evx_child(f"print(m._prov_read({{'snapshot_path': 'a', 'snapshot_sha256': {want!r}}}, 'snapshot_path', "
                               f"lambda s: m.Path({str(p)!r}))[:2])")
    check("②處置閘與回放共用的快照鍵讀法:具名管道 → 幾秒內回讀不到、第二欄帶 .xz", not to2 and out == "('unreadable', 'a.xz')",
          f"逾時={to2} {out!r} {err}")
    code3 = ("import io, contextlib\nbuf = io.StringIO()\n"
             "{inj}"
             "with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):\n"
             f"    rc = m.cmd_loop_evidence_xz(m.Env(m.Path({str(v)!r})), [{str(p)!r}], repo={str(root)!r})\n"
             "print(repr((rc, buf.getvalue()[-200:])))\n")
    out, to3, err = _evx_child(code3.format(inj=""))
    check("③對照:壓縮指令的寫入前檢查本來就拒絕不是一般檔案的 .xz → rc2、幾秒內回來", not to3 and out.startswith("(2,"),
          f"逾時={to3} {out!r} {err}")
    out, to3, err = _evx_child(code3.format(inj="m._write_refusal_reason = lambda p: None\n"))
    check("③壓縮指令驗既有 .xz:檢查放行後才是管道(模擬檢查與開檔之間被換掉)→ 幾秒內回來、rc2、什麼都不動",
          not to3 and out.startswith("(2,") and xz.exists() and not p.exists(), f"逾時={to3} {out!r} {err}")
    xz.unlink()
    real = xz.parent / "real-r1.xz"
    real.write_bytes(_evx_xz(data))
    xz.symlink_to(real.name)
    out, to4, err = _evx_child(f"print(m._snapshot_read({str(p)!r}, {want!r})[:2])")
    check("④旁邊 .xz 是指到一般 .xz 的符號連結 → 照舊讀得到 (ok, True)", not to4 and out == "('ok', True)", f"逾時={to4} {out!r} {err}")
    rs, line, to, dt = _evx_next_timed(v, root, lid)
    check("④loop next:符號連結指到一般 .xz → xz=ok、exists 真", not to and rs.get("xz") == "ok" and rs.get("exists") is True,
          f"逾時={to} {rs}")
    xz.unlink()
    os.mkfifo(xz)
    code5 = ("import os\n"
             f"x = {str(xz)!r}\n"
             "r0 = os.open(x, os.O_RDONLY | os.O_NONBLOCK)\n"          # 先有一個讀取端,寫入端才開得起來、內容留在管道裡
             "w = os.open(x, os.O_WRONLY | os.O_NONBLOCK)\n"
             f"os.write(w, {_evx_xz(data)!r})\n"
             "os.close(w)\n"
             "n0 = len(os.listdir('/dev/fd'))\n"
             f"st = m._snapshot_read({str(p)!r}, {want!r})[:2]\n"
             f"for _ in range(30): m._snapshot_read({str(p)!r}, {want!r})\n"
             "print(repr((st, len(os.listdir('/dev/fd')) - n0)))\n")
    out, to5, err = _evx_child(code5)
    check("⑤具名管道裡已經有合法的 xz 內容(寫入端寫完就關)→ 仍當讀不出來,開過的檔都關掉(重複 30 次不多佔檔案描述元)",
          not to5 and out == "(('unreadable', True), 0)", f"逾時={to5} {out!r} {err}")
