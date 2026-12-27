# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_073_canary_record:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 代碼審 code-記帳與迴圈工具小修 r2 的修正:結局帳在讀帳入口一處濾掉、none 是保留字、每筆記帳只讀一次帳、
#    示意指令不截斷、帳壞的出口與帳尾換行 ──
_OUTCOME_ROW = '{"ts": "2026-10-01T12:00:00+08:00", "kind": "none", "auditor": "auto", "token": "OUT-1", "note": "", "loop": "%s", "outcome": "converged"}\n'


def _append_outcome(ledger, loop):
    with open(ledger, "a", encoding="utf-8") as f:
        f.write(_OUTCOME_ROW % loop)


def t_outcome_row_loop_next_counts_review_rounds():
    """[記帳與迴圈工具小修 S34] 帶輪次的迴圈有一輪審查、之後一筆結局帳:loop next --json 照常解析,下一輪是第 2 輪(結局帳不算一輪)。
    拿掉讀帳入口的結局帳過濾:混用 rc2 或 KeyError,這條會紅(代碼審 r2 正確性 1)。"""
    import json as _j, shutil as _sh
    root, v, snap, rpt = _rf_fix("gctl-rf34-")
    try:
        check("S34 前置:第一輪審查席", _rf_rec(v, "code-rf34", rpt, snap, "--tier", "standard", "--orchestrator", "claude", rnd="r1").returncode == 0)
        _append_outcome(root / "docs" / ".canary-log.jsonl", "code-rf34")
        r = run(v, "loop", "next", "code-rf34", "--json")
        d = _j.loads(r.stdout.strip()) if r.stdout.strip().startswith("{") else {}
        check("S34 loop next --json 照常吐、下一輪是第 2 輪", d.get("round") == 2 and "Traceback" not in r.stderr, r.stdout[-200:] + r.stderr[-300:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_outcome_row_loop_next_counts_review_rounds")


def t_outcome_row_panel_gate_same_verdict():
    """[記帳與迴圈工具小修 S35] 舊 panel 帳加一筆結局帳:loop status --gate --panel 的輸出與回傳碼跟沒有結局帳時一模一樣。"""
    import subprocess as _sp
    with tempfile.TemporaryDirectory() as d:
        v = Path(d) / "docs" / "y-knowledge"
        (v / "MOC").mkdir(parents=True)
        (v / "MOC" / "i.md").write_text("---\ntype: moc\n---\n", encoding="utf-8")

        def rec(*extra):
            return _sp.run([sys.executable, GRAPHCTL, "canary", "record", *extra], cwd=d, capture_output=True, text=True)

        def gate():
            return _sp.run([sys.executable, GRAPHCTL, "loop", "status", "PO", "--gate", "--panel"], cwd=d, capture_output=True, text=True)
        rec("caught", "--loop", "PO", "--round", "r1", "--token", "A", "--severity", "minor")
        rec("caught", "--loop", "PO", "--round", "r1", "--token", "B", "--severity", "minor")
        g0 = gate()
        _append_outcome(Path(d) / "docs" / ".canary-log.jsonl", "PO")
        g1 = gate()
        check("S35 前置:panel 閘判得出結果", "[panel]" in g0.stdout, g0.stdout[-300:] + g0.stderr[-300:])
        check("S35 加結局帳前後輸出與回傳碼一模一樣", (g0.returncode, g0.stdout) == (g1.returncode, g1.stdout), g1.stdout[-300:] + g1.stderr[-300:])
    print("  ✓ t_outcome_row_panel_gate_same_verdict")


def t_outcome_row_disposal_gate_passes():
    """[記帳與迴圈工具小修 S36] 處置閘判過的代碼審迴圈,記一筆結局帳之後照樣判過(PASS 橫幅、rc0)。"""
    import shutil as _sh
    root, v, rr, snap = _mr_project("gctl-rf36-")
    try:
        f = _mr_files(rr, "w", A=("minor",))
        check("S36 前置:審查席", _mr_seat(v, "code-rf36", "正確性-sonnet", "minor", f["A"], snap).returncode == 0)
        check("S36 前置:載體全折", _mr_carrier(v, "code-rf36", f["A"], snap, "minor", "a1", folded="a1").returncode == 0)
        g0 = _mr_gate(v, root, "code-rf36", snap)
        check("S36 前置:結局帳之前判過", g0.returncode == 0 and "DISPOSAL GATE PASS" in g0.stdout, g0.stdout[-400:])
        r = run(v, "canary", "record", "none", "--loop", "code-rf36", "--auditor", "auto", "--outcome", "converged")
        check("S36 前置:結局帳寫得進", r.returncode == 0, r.stderr[-300:])
        g1 = _mr_gate(v, root, "code-rf36", snap)
        check("S36 結局帳之後處置閘照樣判過", g1.returncode == 0 and "DISPOSAL GATE PASS" in g1.stdout, g1.stdout[-400:] + g1.stderr[-300:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_outcome_row_disposal_gate_passes")


@_cap_real_cutoff
def t_outcome_row_cap_hint_still_printed():
    """[記帳與迴圈工具小修 S37] 到上限的迴圈加一筆結局帳,loop next 末尾的 [cap-hint] 照印(跑滿提示的範圍不算結局帳)。"""
    rows = _cap_rows([(5, "major", [5]), (3, "major", [3]), (1, "major", [1])])
    v, _spec = _cap_vault(rows)
    r0 = run(v, "loop", "next", "caphint")
    check("S37 前置:沒有結局帳時印 [cap-hint]", "[cap-hint]" in r0.stdout, r0.stdout[-300:])
    _append_outcome(v.parent / ".canary-log.jsonl", "caphint")
    r1 = run(v, "loop", "next", "caphint")
    check("S37 結局帳之後 [cap-hint] 照印、階段照舊", "[cap-hint]" in r1.stdout and "現在狀態 gate-pending" in r1.stdout, r1.stdout[-400:] + r1.stderr[-300:])
    print("  ✓ t_outcome_row_cap_hint_still_printed")


def t_outcome_row_replay_freeze_and_golden():
    """[記帳與迴圈工具小修 S38] 帳上同一個編號有結局帳:凍結照樣凍得起來,回放照樣對得上(同規格閘留痕那支的寫法)。"""
    import json as _j, hashlib as _h, subprocess as _sp, tempfile as _tf
    v = mkvault()
    for _c in (["init", "-q"], ["config", "user.email", "t@t"], ["config", "user.name", "t"],
               ["commit", "-qm", "init", "--allow-empty"]):
        _sp.run(["git", "-C", str(v.parent), *_c], capture_output=True)
    repo = Path(_tf.mkdtemp(prefix="gctl-replay-oc-"))
    for _c in (["init", "-q"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]):
        _sp.run(["git", "-C", str(repo), *_c], capture_output=True)
    d = repo / "governance" / "review-reports" / "oc"
    d.mkdir(parents=True)
    spec = repo / "oc-spec.md"
    spec.write_text("規則甲:回放要決定論,十個字以上。\n", encoding="utf-8")
    hsp = _h.sha256(spec.read_bytes()).hexdigest()
    rpt = d / "r1-s1.md"
    rpt.write_text("severity: minor\n引句:「回放要決定論,十個字以上」\n", encoding="utf-8")
    snap = d / "r1-snapshot.md"
    snap.write_text(spec.read_text(encoding="utf-8"), encoding="utf-8")
    row = {"ts": "2026-09-20T10:00:00+08:00", "kind": "none", "loop": "oc", "round": "r1",
           "auditor": "s1", "token": "OC1", "severity": "minor", "findings": 1,
           "findings_set": ["f1"], "folded_set": ["f1"], "accepted_set": [],
           "result_sha256": hsp, "reviewed_sha256": hsp,
           "report_path": "governance/review-reports/oc/r1-s1.md", "report_sha256": _h.sha256(rpt.read_bytes()).hexdigest(),
           "snapshot_path": "governance/review-reports/oc/r1-snapshot.md", "snapshot_sha256": _h.sha256(snap.read_bytes()).hexdigest()}
    (v.parent / ".canary-log.jsonl").write_text(_j.dumps(row) + "\n" + (_OUTCOME_ROW % "oc"), encoding="utf-8")
    _sp.run(["git", "-C", str(repo), "add", "-A"], capture_output=True)
    _sp.run(["git", "-C", str(repo), "commit", "-qm", "evidence"], capture_output=True)
    r = run(v, "loop", "replay", "oc", "--freeze", "--spec", str(spec), "--repo", str(repo))
    check("S38 帳上有結局帳照樣凍得起來", r.returncode == 0, r.stdout[-200:] + r.stderr[-300:])
    r = run(v, "loop", "replay", "oc", "--golden", str(repo / "governance" / "replay" / "oc" / "verdict.json"), "--repo", str(repo))
    check("S38 回放照樣對得上凍結判定", r.returncode == 0, r.stdout[-200:] + r.stderr[-300:])
    print("  ✓ t_outcome_row_replay_freeze_and_golden")


def t_outcome_row_readers_skip_it():
    """[記帳與迴圈工具小修 S39] 讀帳入口一處濾結局帳:規格閘那一族的讀帳(_spec_gate_ledger_index)與修正關卡的分輪
    (_fix_round_rows)都看不到結局帳(代碼審 r2 正確性 4:原本分輪多出 __seq)。"""
    import json as _j, types as _ty
    m = _load_lumos_inproc()
    v = mkvault()
    led = v.parent / ".canary-log.jsonl"
    base = {"ts": "2026-10-01T10:00:00+08:00", "kind": "none", "auditor": "s1", "severity": "minor"}
    rows = [dict(base, loop="dz-std", round="r1", tier="standard", token="X1"),
            dict(base, loop="code-fx", round="r1", token="F1"), dict(base, loop="code-fx", round="r2", token="F2")]
    led.write_text("".join(_j.dumps(r) + "\n" for r in rows[:2]) + (_OUTCOME_ROW % "dz-std") + (_OUTCOME_ROW % "code-fx")
                   + _j.dumps(rows[2]) + "\n", encoding="utf-8")
    env = _ty.SimpleNamespace(vault=v)
    idx = m._spec_gate_ledger_index(env)
    check("S39 規格閘那一族讀帳看不到結局帳",
          len(idx.get("dz-std", [])) == 1, repr(idx.get("dz-std")))
    _rows, groups = m._fix_round_rows(env, "code-fx")
    check("S39 修正關卡的分輪是 r1、r2,沒有結局帳變出來的 __seq", groups is not None and list(groups) == ["r1", "r2"], repr(list(groups or {})))
    print("  ✓ t_outcome_row_readers_skip_it")


def t_canary_record_none_is_reserved_id():
    """[記帳與迴圈工具小修 S40] none 是保留字:--findings-set 裡出現 none、--refuted-set 的 id 叫 none → rc2、帳本不變、講原因
    (編排者裁定 G2;代碼審 r2 邊界 1、正確性 3:原本發現清單有 none 時 --regression-set none 第一輪死路、之後記錯)。"""
    import shutil as _sh
    root, v, snap, rpt = _rf_fix("gctl-rf40-")
    try:
        cases = (("findings 只有 none", ["--findings-set", "none", "--folded-set", "none", "--accepted-set", "", "--refuted-set", "none"]),
                 ("findings 有 none 也有別的", ["--findings-set", "none,a1", "--folded-set", "a1", "--accepted-set", "", "--refuted-set", "none"]),
                 ("findings 寫 NONE", ["--findings-set", "NONE", "--folded-set", "", "--accepted-set", "", "--refuted-set", "none"]),
                 ("refuted 的 id 叫 none", ["--findings-set", "a1", "--folded-set", "a1", "--accepted-set", "", "--refuted-set", "none=重現三次都對不上那一行"]))
        for label, extra in cases:
            n0 = _mr_ledger_n(root)
            r = _rf_rec(v, "code-rf40", rpt, snap, "--tier", "standard", "--round", "r1", *extra, auditor="載體-sonnet")
            check(f"S40 {label}:rc2、帳本不變、講 none 是保留字", r.returncode == 2 and _mr_ledger_n(root) == n0 and "保留字" in r.stderr, r.stderr[-300:])
        r = _rf_rec(v, "code-rf40", rpt, snap, "--tier", "standard", "--round", "r1", "--findings-set", "a1", "--folded-set", "a1",
                    "--accepted-set", "none", "--refuted-set", "none", "--regression-set", "none", auditor="載體-sonnet")
        car = [x for x in _mr_rows(root, "code-rf40") if "findings_set" in x]
        check("S40 對照:none 當「一條都沒有」照常收", r.returncode == 0 and car and car[-1].get("accepted_set") == [] and car[-1].get("regression_set") == [], r.stderr[-300:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_canary_record_none_is_reserved_id")


def _rf_count_ledger_reads(v, args):
    """在同一個程序裡跑 lumos,數整本審查帳被逐行讀了幾次(_canary_ledger_rows)與整檔讀(read_text)幾次。回 (rc, 逐行次數, 整檔次數)。"""
    import io, contextlib, os as _os
    m = _load_lumos_inproc()
    n = {"rows": 0, "text": 0}
    orig_rows, orig_text = m._canary_ledger_rows, m.Path.read_text

    def rows_wrap(*a, **k):
        n["rows"] += 1
        return orig_rows(*a, **k)

    def text_wrap(self, *a, **k):
        if self.name == ".canary-log.jsonl":
            n["text"] += 1
        return orig_text(self, *a, **k)
    old_argv, old_cwd = sys.argv, _os.getcwd()
    m._canary_ledger_rows, m.Path.read_text = rows_wrap, text_wrap
    sys.argv = [GRAPHCTL, "--vault", str(v), *args]
    rc = None
    try:
        _os.chdir(Path(v).parent)      # 不站在真專案裡:那裡沒取出證據時,補取會另外讀帳,數字就混進來
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            try:
                rc = m.main()
            except SystemExit as e:
                rc = e.code
    finally:
        m._canary_ledger_rows, m.Path.read_text = orig_rows, orig_text
        sys.argv = old_argv
        _os.chdir(old_cwd)
    return rc, n["rows"], n["text"]


def t_canary_record_reads_ledger_once():
    """[記帳與迴圈工具小修 S41] 每條記帳路徑整本帳只讀一次:預設路徑(帶 --round/--report/--snapshot)、帶 --orchestrator、帶 --regression-set、
    沒帶留痕的舊式記帳都是 1 次;參數一開始就錯(--capture-counts 不是整數)是 0 次(代碼審 r2 資源 1、3)。"""
    import shutil as _sh
    root, v, snap, rpt = _rf_fix("gctl-rf41-")
    try:
        _rf_row(root, loop="other-rf41", round="r1", severity="minor")   # 帳要先存在,不然「沒有帳」直接不讀,數不出差別
        base = ["canary", "record", "none", "--auditor", "正確性-sonnet", "--severity", "minor", "--report", str(rpt), "--snapshot", str(snap)]
        cases = (("預設路徑", [*base, "--loop", "code-rf41a", "--round", "r1", "--tier", "standard"], 0),
                 ("帶 --orchestrator", [*base, "--loop", "code-rf41b", "--round", "r1", "--tier", "standard", "--orchestrator", "claude"], 0),
                 ("帶 --regression-set", [*base, "--loop", "code-rf41c", "--round", "r1", "--tier", "standard", "--findings-set", "a1",
                                                 "--folded-set", "a1", "--refuted-set", "none", "--regression-set", "none"], 0),
                 ("沒帶留痕的設計審", ["canary", "record", "none", "--loop", "prose-rf41"], 0))
        for label, args, want_rc in cases:
            rc, nr, nt = _rf_count_ledger_reads(v, args)
            check(f"S41 {label}:整本帳只讀一次", nr + nt == 1 and (want_rc is None or rc == want_rc), f"rc={rc} 逐行={nr} 整檔={nt}")
        rc, nr, nt = _rf_count_ledger_reads(v, [*base, "--loop", "code-rf41d", "--round", "r1", "--capture-counts", "x"])
        check("S41 參數一開始就錯:rc2、一次都不讀帳", rc == 2 and nr + nt == 0, f"rc={rc} 逐行={nr} 整檔={nt}")
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_canary_record_reads_ledger_once")


def t_canary_record_hint_quotes_full_loop_id():
    """[記帳與迴圈工具小修 S42] 擋下訊息裡印給人照抄的指令:編號先 quote、不截斷(超過 80 字照樣完整),控制字元清掉;
    每個印指令的分支都驗(第一筆沒帶輪次、代碼審第一筆沒帶 --tier)(代碼審 r2 邊界 2、通才 3、架構 1)。"""
    import shutil as _sh
    root, v, snap, rpt = _rf_fix("gctl-rf42-")
    try:
        long_id = "code-" + "長" * 100
        r = _rf_rec(v, long_id, rpt, snap, "--tier", "standard")
        import shlex as _shq
        check("S42 長編號:指令裡是完整編號、沒有截斷符號", r.returncode == 2 and f"--loop {_shq.quote(long_id)} " in r.stderr and "長…" not in r.stderr, r.stderr[-400:])
        for label, extra in (("第一筆沒帶輪次", ["--tier", "standard"]), ("代碼審第一筆沒帶 --tier", [])):
            r = _rf_rec(v, "code-rf42\x1b[2J", rpt, snap, *extra)
            check(f"S42 {label}:編號帶 ESC → 訊息裡沒有 ESC、指令照樣印", r.returncode == 2 and "\x1b" not in r.stderr and "--loop " in r.stderr, repr(r.stderr[-300:]))
        r = _rf_rec(v, "code-x'; touch /tmp/p #", rpt, snap, "--tier", "standard")
        check("S42 編號帶引號與分號:指令照 shell 規則 quote", "--loop 'code-x'\"'\"'; touch /tmp/p #'" in r.stderr, r.stderr[-300:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_canary_record_hint_quotes_full_loop_id")


def t_canary_record_orchestrator_bad_ledger_message():
    """[記帳與迴圈工具小修 S43] 整本帳不是 UTF-8、記帳帶 --orchestrator:rc2、跟輪次規則同一句「審查帳讀不懂」,不丟堆疊(代碼審 r2 邊界 3)。"""
    import shutil as _sh
    root, v, snap, rpt = _rf_fix("gctl-rf43-")
    try:
        led = root / "docs" / ".canary-log.jsonl"
        with open(led, "ab") as f:
            f.write(b'{"loop": "x", "note": "\xff"}\n')
        b0 = led.read_bytes()
        r = _rf_rec(v, "code-rf43", rpt, snap, "--tier", "standard", "--orchestrator", "claude", rnd="r1")
        check("S43 rc2、帳本不變、訊息是審查帳讀不懂、沒有堆疊",
              r.returncode == 2 and led.read_bytes() == b0 and "審查帳讀不懂" in r.stderr and "Traceback" not in r.stderr, r.stderr[-300:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_canary_record_orchestrator_bad_ledger_message")


def t_canary_record_tail_without_newline():
    """[記帳與迴圈工具小修 S44] 帳最後一列是沒有換行的壞列:新記錄寫在新的一行(照治理帳 _ledger_tail_needs_newline 的做法先補換行),
    記帳成功、新列讀得回來(代碼審 r2 邊界 4:原本黏在壞列後面、報落盤自驗失敗)。"""
    import json as _j, shutil as _sh
    root, v, snap, rpt = _rf_fix("gctl-rf44-")
    try:
        led = root / "docs" / ".canary-log.jsonl"
        with open(led, "a", encoding="utf-8") as f:
            f.write('{"loop": "code-rf44", "rou')
        r = _rf_rec(v, "code-rf44", rpt, snap, "--tier", "standard", rnd="r1")
        last = led.read_text(encoding="utf-8").splitlines()[-1]
        ok = False
        try:
            ok = _j.loads(last).get("loop") == "code-rf44"
        except ValueError:
            pass
        check("S44 記帳成功、新列自成一行讀得回來", r.returncode == 0 and ok, r.stderr[-300:] + last[:120])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_canary_record_tail_without_newline")


# ── 代碼審 code-記帳與迴圈工具小修 r3 的修正:讀回自驗切行、帳壞分支、只讀回新寫那段、結局帳的其他讀帳入口、照抄指令編號、讀帳往下傳 ──
def t_canary_record_note_line_separators():
    """[記帳與迴圈工具小修 S45] --note 含 U+2028、U+2029、U+0085(json.dumps(ensure_ascii=False) 不跳脫):記帳 rc0、帳上恰好一列
    (代碼審 r3 正確性 1、邊界 1、通才 1:讀回自驗用 splitlines 會把剛寫的那一列劈開,已寫進帳卻報落盤自驗失敗)。"""
    import json as _j
    for cp in (0x2028, 0x2029, 0x0085):
        v = mkvault()
        r = run(v, "canary", "record", "none", "--note", "前" + chr(cp) + "後", "--token", f"T{cp}")
        led = v.parent / ".canary-log.jsonl"
        rows = [x for x in led.read_text(encoding="utf-8").split("\n") if x.strip()] if led.exists() else []
        ok = len(rows) == 1 and _j.loads(rows[0]).get("note") == "前" + chr(cp) + "後"
        check(f"S45 note 含 U+{cp:04X}:rc0、帳上恰好一列、內容原樣", r.returncode == 0 and ok, f"rc={r.returncode} rows={len(rows)} {r.stderr[-200:]}")
    print("  ✓ t_canary_record_note_line_separators")


def t_jsonl_append_readback_reads_only_new_bytes():
    """[記帳與迴圈工具小修 S46] 讀回自驗只讀這次新寫的那一段:帳上已有一大段,讀回讀到的位元組數等於新寫那列的長度
    (代碼審 r3 通才 4:起點改成 0 整本重讀,原本沒有測試會紅)。"""
    import json as _j
    m = _load_lumos_inproc()
    v = mkvault()
    led = v.parent / ".canary-log.jsonl"
    led.write_text("".join(_j.dumps({"loop": "big", "i": i, "pad": "x" * 200}) + "\n" for i in range(2000)), encoding="utf-8")
    rec = {"ts": "2026-10-19T10:00:00+08:00", "kind": "none", "token": "RB-1", "note": "a" + chr(0x2028) + "b"}
    want = len((_j.dumps(rec, ensure_ascii=False) + "\n").encode("utf-8"))
    got = {"n": 0}
    real_open = open

    class _F:
        def __init__(self, f):
            self._f = f

        def __enter__(self):
            return self

        def __exit__(self, *a):
            self._f.close()

        def seek(self, *a):
            return self._f.seek(*a)

        def read(self, *a):
            b = self._f.read(*a)
            got["n"] += len(b)
            return b

    def fake_open(path, mode="r", *a, **k):
        f = real_open(path, mode, *a, **k)
        return _F(f) if "b" in mode and "r" in mode and str(path).endswith(".canary-log.jsonl") else f
    m.open = fake_open
    try:
        rc = m._jsonl_append_verified(led, rec, "token", "RB-1")
    finally:
        del m.open
    check("S46 記帳成功(含 U+2028 也讀得回)", rc == 0, str(rc))
    check("S46 讀回只讀新寫的那一段(位元組數 = 新寫那列)", got["n"] == want, f"讀了 {got['n']},新寫 {want}")
    print("  ✓ t_jsonl_append_readback_reads_only_new_bytes")


def t_canary_record_regression_bad_ledger_message():
    """[記帳與迴圈工具小修 S47] 整本帳不是 UTF-8、處置帳帶 --regression-set:rc2、講審查帳讀不懂,不講「第一輪只能 none」(診斷錯會導向繞過帳壞;代碼審 r3 通才 2)。"""
    import shutil as _sh
    root, v, snap, rpt = _rf_fix("gctl-rf47-")
    try:
        led = root / "docs" / ".canary-log.jsonl"
        with open(led, "ab") as f:
            f.write(b'{"loop": "x", "note": "\xff"}\n')
        b0 = led.read_bytes()
        r = _rf_rec(v, "code-rf47", rpt, snap, "--tier", "standard", *_rf_carrier_args(), "--regression-set", "a1", auditor="載體-sonnet")
        check("S47 rc2、帳本不變、講審查帳讀不懂、不講第一輪",
              r.returncode == 2 and led.read_bytes() == b0 and "審查帳讀不懂" in r.stderr and "第一輪" not in r.stderr, r.stderr[-300:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_canary_record_regression_bad_ledger_message")


def t_canary_record_outcome_orchestrator_bad_ledger():
    """[記帳與迴圈工具小修 S48] 整本帳不是 UTF-8:結局帳帶 --orchestrator → rc2、講審查帳讀不懂(對不了既有編排者);
    結局帳不帶 --orchestrator → 照常寫得進(結局帳不受輪次規則,這是編排者對帳那道唯一要自己擋帳壞的情形;代碼審 r3 通才 3)。"""
    import shutil as _sh
    root, v, _snap, _rpt = _rf_fix("gctl-rf48-")
    try:
        led = root / "docs" / ".canary-log.jsonl"
        with open(led, "ab") as f:
            f.write(b'{"loop": "x", "note": "\xff"}\n')
        b0 = led.read_bytes()
        r = run(v, "canary", "record", "none", "--loop", "code-rf48", "--auditor", "auto", "--outcome", "converged", "--orchestrator", "claude")
        check("S48 結局帳帶 --orchestrator:rc2、帳本不變、講審查帳讀不懂",
              r.returncode == 2 and led.read_bytes() == b0 and "審查帳讀不懂" in r.stderr and "Traceback" not in r.stderr, r.stderr[-300:])
        r = run(v, "canary", "record", "none", "--loop", "code-rf48", "--auditor", "auto", "--outcome", "converged")
        check("S48 對照:結局帳不帶 --orchestrator 照常寫得進", r.returncode == 0 and len(led.read_bytes()) > len(b0), r.stderr[-300:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_canary_record_outcome_orchestrator_bad_ledger")


def t_outcome_row_other_readers_skip_it():
    """[記帳與迴圈工具小修 S49] 其他直接讀審查帳的指令也不算結局帳:loop verify-progress、loop list、loop canary-stats 在加一筆結局帳前後輸出一模一樣
    (代碼審 r3 邊界 2、架構 1:verify-progress 原本把結局帳算成一輪)。"""
    import json as _j
    v = mkvault()
    led = v.parent / ".canary-log.jsonl"
    base = {"ts": "2026-10-10T10:00:00+08:00", "kind": "none", "auditor": "s1", "severity": "minor", "loop": "ov", "token": "OV1", "findings": 1}
    led.write_text(_j.dumps(base) + "\n", encoding="utf-8")
    cmds = (("verify-progress", ["loop", "verify-progress", "ov", "--json"]),
            ("loop list", ["loop", "list", "--all", "--json", "--now", "2026-10-12"]),
            ("canary-stats", ["loop", "canary-stats", "ov"]))
    before = {k: run(v, *a) for k, a in cmds}
    with open(led, "a", encoding="utf-8") as f:
        f.write(_OUTCOME_ROW % "ov")
    for k, a in cmds:
        r0, r1 = before[k], run(v, *a)
        check(f"S49 {k}:加結局帳前後輸出與回傳碼一樣", (r0.returncode, r0.stdout) == (r1.returncode, r1.stdout), r1.stdout[-300:] + r1.stderr[-200:])
    import types as _ty
    m = _load_lumos_inproc()
    k0 = m._loop_ts_key("2026-10-10T10:00:00+08:00")
    check("S49 首筆時間(_loop_first_ts_key)不拿更早的結局帳那列", m._loop_first_ts_key(_ty.SimpleNamespace(vault=v), "ov") == k0, "")
    sroot = Path(tempfile.mkdtemp(prefix="gctl-rf49-"))
    (sroot / "docs").mkdir()
    (sroot / "docs" / ".canary-log.jsonl").write_text(_OUTCOME_ROW % "ov", encoding="utf-8")
    r = subprocess.run([sys.executable, GRAPHCTL, "severity-check", "--loop", "ov", "--auditor", "auto", "--repo", str(sroot)], capture_output=True, text=True)
    check("S49 severity-check 對不到結局帳那列(講找不到帳列)", r.returncode == 2 and "找不到" in r.stderr, r.stderr[-200:])
    import shutil as _sh
    _sh.rmtree(sroot, ignore_errors=True)
    print("  ✓ t_outcome_row_other_readers_skip_it")


def t_retro_hint_commands_quote_full_loop_id():
    """[記帳與迴圈工具小修 S50] 跑滿回顧的照抄指令(_retro_cmd、_cap_retro_record_block 的人裁指令)編號走 _rf_qloop:先 quote、不截斷、清控制字元
    (代碼審 r3 邊界 3、架構 2:原本一個截 200 字、一個整行清)。"""
    import shlex as _shq
    m = _load_lumos_inproc()
    long_id = "code-" + "長" * 300
    c = m._retro_cmd(long_id, '--skip --note "<理由>"')
    check("S50 _retro_cmd:完整編號、quote、沒有截斷符號", f"lumos loop retro {_shq.quote(long_id)} --skip" in c and "…" not in c, c[-120:])
    c2 = m._retro_cmd("code-x\x1b[2J", "--template --write")
    check("S50 _retro_cmd:控制字元清掉", "\x1b" not in c2 and "lumos loop retro " in c2, repr(c2))
    orig = m._cap_retro_status
    m._cap_retro_status = lambda *a, **k: {"applies": True, "state": "missing", "decision": {"decision": "accept-risk"}, "problems": []}
    try:
        import types as _ty
        out = m._cap_retro_record_block(_ty.SimpleNamespace(vault=mkvault()), long_id, "r4", rows=[], rows_err=None)
    finally:
        m._cap_retro_status = orig
    cmd_ln = next((x for x in (out[1] if out else []) if "lumos loop cap-decision" in x), "")
    check("S50 _cap_retro_record_block:人裁指令那一行是完整編號、沒有截斷", f"lumos loop cap-decision {_shq.quote(long_id)} --decision" in cmd_ln and "長…" not in cmd_ln, cmd_ln[-200:])
    print("  ✓ t_retro_hint_commands_quote_full_loop_id")


# ── 筆記指令健檢與規格閘小修_計劃 ①:summary-add 與 summary-line 寫前形狀檢查 ──

def _sa_staged_note_shape(root):
    import subprocess as sp
    r = sp.run([sys.executable, GRAPHCTL, "note-shape", "--staged", "--repo", str(root)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def t_summary_add_appends_at_end():
    """[筆記指令健檢 S1] 合格的一行接在摘要最後、updated 改今天、印出新增那一行;正文與其他行不動。
    判準:手寫的預期摘要清單。翻紅:插在第一行前面、不改 updated 都會紅。"""
    _root, v, p = _sl_vault("WHY:用 A 方案 [出處:x] [因:y]\nKEY:乙")
    body_old = p.read_text(encoding="utf-8").split("\n---\n", 1)[1]
    r = run(v, "summary-add", "Systems/Pay", "KEY:丙")
    check("①接在最後", r.returncode == 0 and _sl_summary(p) == ["WHY:用 A 方案 [出處:x] [因:y]", "KEY:乙", "KEY:丙"],
          (r.stdout + r.stderr, _sl_summary(p)))
    check("②updated 改成今天", f"updated: {_sl_today()}" in p.read_text(encoding="utf-8"), p.read_text(encoding="utf-8")[:300])
    check("③印出新增那一行", "KEY:丙" in r.stdout, r.stdout)
    check("④正文不動", p.read_text(encoding="utf-8").split("\n---\n", 1)[1] == body_old, "")


def t_summary_add_after_locates_entry():
    """[筆記指令健檢 S2] --after 對到一條:插在那一條(含續行)之後;對不到、對到多處:rc2 不寫、列候選;--nth 選第幾個。"""
    _root, v, p = _sl_vault("WHY:甲方案 [出處:x] [因:y]\n  續行的說明\nKEY:乙\nKEY:丁")
    r = run(v, "summary-add", "Systems/Pay", "KEY:丙", "--after", "甲方案")
    check("①插在整條(含續行)之後", r.returncode == 0 and _sl_summary(p) == [
        "WHY:甲方案 [出處:x] [因:y]", "  續行的說明", "KEY:丙", "KEY:乙", "KEY:丁"], (r.stdout + r.stderr, _sl_summary(p)))
    before = p.read_text(encoding="utf-8")
    r = run(v, "summary-add", "Systems/Pay", "KEY:戊", "--after", "沒有這段")
    check("②對不到:rc2、檔不動", r.returncode == 2 and p.read_text(encoding="utf-8") == before, r.stdout + r.stderr)
    r = run(v, "summary-add", "Systems/Pay", "KEY:戊", "--after", "KEY:")
    out = r.stdout + r.stderr
    check("③對到多處:rc2、檔不動、列候選與 --nth", r.returncode == 2 and p.read_text(encoding="utf-8") == before
          and "KEY:乙" in out and "--nth" in out, out)
    r = run(v, "summary-add", "Systems/Pay", "KEY:戊", "--after", "KEY:", "--nth", "2")
    check("④--nth 2:插在第二個出現處(KEY:乙)之後", r.returncode == 0 and _sl_summary(p) == [
        "WHY:甲方案 [出處:x] [因:y]", "  續行的說明", "KEY:丙", "KEY:乙", "KEY:戊", "KEY:丁"], (r.stdout + r.stderr, _sl_summary(p)))


def t_summary_add_rejects_bad_input():
    """[筆記指令健檢 S3] 空行、含換行類字元、沒前綴、前綴後沒內容、摘要寫成單行值 → rc2 不寫。"""
    root, v, p = _sl_vault("KEY:甲")
    before = p.read_text(encoding="utf-8")
    for bad, why in (("", "空的"), ("KEY:a\nKEY:b", "含換行"), ("KEY:a b", "含 U+2028"),
                     ("前端頁面還沒做,程式在 scripts/lumos", "沒前綴"), ("KEY:", "前綴後沒內容")):
        r = run(v, "summary-add", "Systems/Pay", bad)
        check(f"①{why}:rc2、檔不動", r.returncode == 2 and p.read_text(encoding="utf-8") == before, r.stdout + r.stderr)
    p.write_text(before.replace("summary: |-\n  KEY:甲", "summary: 一句話的摘要"), encoding="utf-8")
    one = p.read_text(encoding="utf-8")
    r = run(v, "summary-add", "Systems/Pay", "KEY:乙")
    check("②單行值摘要:rc2、檔不動、講區塊寫法", r.returncode == 2 and p.read_text(encoding="utf-8") == one
          and "區塊" in r.stderr, r.stdout + r.stderr)


def t_summary_add_skips_duplicate():
    """[筆記指令健檢 S4] 已有一模一樣的一行 → 印「已經有」、rc0、檔案一個位元組都不動。"""
    _root, v, p = _sl_vault("KEY:甲\nKEY:乙")
    before = p.read_bytes()
    r = run(v, "summary-add", "Systems/Pay", "  KEY:乙  ")
    check("①rc0、印已經有、檔不動", r.returncode == 0 and "已經有" in r.stdout and p.read_bytes() == before, r.stdout + r.stderr)


def t_summary_add_runs_note_shape_check():
    """[筆記指令健檢 S5] 提交時會被筆記形狀擋擋下的寫法,summary-add 當場擋(rc2、檔不動、印同一句改法)。
    獨立判準:同一行手寫進摘要、git add 後跑 note-shape --staged,確認提交時真的擋(rc1);合格的一行兩邊都放行。"""
    bad = "FACT:付款服務回 200 [confirmed:2026-10-15]"
    root, v, p = _sl_vault("KEY:甲")
    rc0, out0 = _sa_staged_note_shape(root)
    check("前置:乾淨的提交 note-shape 放行", rc0 == 0, out0)
    p.write_text(p.read_text(encoding="utf-8").replace("  KEY:甲", "  KEY:甲\n  " + bad), encoding="utf-8")
    _nh_git(root, "add", "-A")
    rc1, out1 = _sa_staged_note_shape(root)
    check("前置:同一行手寫進去、提交時被擋", rc1 == 1 and "來源" in out1, out1)
    _nh_git(root, "reset", "-q", "--hard")
    before = p.read_text(encoding="utf-8")
    r = run(v, "summary-add", "Systems/Pay", bad)
    check("①summary-add 當場擋:rc2、檔不動", r.returncode == 2 and p.read_text(encoding="utf-8") == before, r.stdout + r.stderr)
    check("②印跟提交時同一句改法", "[來源:部署|資料庫|生產|外部|人工]" in r.stderr, r.stderr)
    r = run(v, "summary-add", "Systems/Pay", "FACT:付款服務回 200 [來源:生產] [confirmed:2026-10-15]")
    check("③帶了來源就放行", r.returncode == 0, r.stdout + r.stderr)


def t_summary_add_follows_slot_mode():
    """[筆記指令健檢 S6] 缺必有格子:note_shape.slots=block(預設)→ rc2 不寫;warn → 寫入並印提醒。"""
    line = "RULE:不准直接改帳 [依據:人]"
    _root, v, p = _sl_vault("KEY:甲")
    before = p.read_text(encoding="utf-8")
    r = run(v, "summary-add", "Systems/Pay", line)
    check("①預設 block:rc2、檔不動、講格子缺漏", r.returncode == 2 and p.read_text(encoding="utf-8") == before
          and "格子" in r.stderr, r.stdout + r.stderr)
    root = _nh_repo(cfg={"note_shape": {"slots": "warn"}})
    p2 = _nh_node(root, "Pay", summary="KEY:甲")
    _nh_commit(root, "init")
    r = run(root / "docs" / "kg-knowledge", "summary-add", "Systems/Pay", line)
    check("②warn:寫入並印提醒", r.returncode == 0 and _sl_summary(p2) == ["KEY:甲", line] and "提醒" in r.stderr,
          (r.stdout + r.stderr, _sl_summary(p2)))


def t_summary_line_runs_shape_check():
    """[筆記指令健檢 S7] summary-line 換出來的新行會被提交擋 → rc2;只刪一段照寫;改舊行只補格子(提交時照舊行放行)照寫,
    改了核心句就算新寫、缺格子照擋(格子的舊行鍵照提交時的來源組,不傳 None)。"""
    _root, v, p = _sl_vault("KEY:付款")
    before = p.read_text(encoding="utf-8")
    r = run(v, "summary-line", "Systems/Pay", "KEY:付款", "FACT:付款服務回 200 [confirmed:2026-10-15]")
    check("①新行沒寫來源:rc2、檔不動", r.returncode == 2 and p.read_text(encoding="utf-8") == before, r.stdout + r.stderr)
    _root, v, p = _sl_vault("KEY:甲 乙")
    r = run(v, "summary-line", "Systems/Pay", " 乙", "")
    check("②只刪一段:照寫", r.returncode == 0 and _sl_summary(p) == ["KEY:甲"], (r.stdout + r.stderr, _sl_summary(p)))
    _root, v, p = _sl_vault("RULE:某限制 [依據:人]")
    r = run(v, "summary-line", "Systems/Pay", "[依據:人]", "[依據:人] [since:2026-10-15]")
    check("③舊行只補一格:照寫(提交時是舊行)", r.returncode == 0 and _sl_summary(p) == ["RULE:某限制 [依據:人] [since:2026-10-15]"],
          (r.stdout + r.stderr, _sl_summary(p)))
    before = p.read_text(encoding="utf-8")
    r = run(v, "summary-line", "Systems/Pay", "某限制", "另一個限制")
    check("④改了核心句=新寫、缺格子:rc2", r.returncode == 2 and p.read_text(encoding="utf-8") == before, r.stdout + r.stderr)


def t_discipline_lists_summary_commands():
    """[筆記指令健檢 S8] 紀律範本鐵則 2 與 commands/03 都列出 summary-add、summary-line;本 repo 注入的紀律區塊跟範本一樣。"""
    _need_src("skills/lumos-project-notes")
    root = Path(GRAPHCTL).resolve().parent.parent
    tpl = (root / "scripts" / "templates" / "graph-discipline.md").read_text(encoding="utf-8")
    rule2 = next((ln for ln in tpl.splitlines() if "開頭欄位用指令改" in ln), "")
    check("①範本鐵則 2 列出兩支", "summary-add" in rule2 and "summary-line" in rule2, rule2)
    c03 = (root / "skills" / "lumos-project-notes" / "commands" / "03-寫回圖譜.md").read_text(encoding="utf-8")
    check("②commands/03 列出 summary-add", "lumos summary-add" in c03, "")
    for name in ("CLAUDE.md", "AGENTS.md"):
        txt = (root / name).read_text(encoding="utf-8")
        check(f"③{name} 的鐵則 2 跟範本同一行", rule2 in txt, rule2)


def t_docs_catalog_count_wording():
    """[筆記指令健檢 S34] 命令數守衛也認「N 個指令的總目錄」;reference.md 真的用這種寫法(所以會被掃到)。"""
    _need_src("skills/lumos-project-notes")
    root = Path(GRAPHCTL).resolve().parent.parent
    check("①認得總目錄寫法", _docs_command_count_claims("是 7 個指令的總目錄") == {"7"}, "")
    check("②舊的三種寫法照認", _docs_command_count_claims("共 8 個頂層命令;9 top-level commands;10 是頂層命令數") == {"8", "9", "10"}, "")
    ref = (root / "skills" / "lumos-project-notes" / "reference.md").read_text(encoding="utf-8")
    mm = __import__("re").search(r"(\d+) 個指令的總目錄", ref)
    line = next((ln for ln in ref.splitlines() if mm and mm.group(0) in ln), "")
    # 只拿那一行給守衛掃:掃得到的數字就來自那句,不是 reference.md 別處的「N 個頂層命令」(代碼審 r3 G11)
    check("③reference.md 的總目錄那句本身被守衛掃到", mm is not None and _docs_command_count_claims(line) == {mm.group(1)}, (mm and mm.group(0), line[:80]))


# ── 筆記指令健檢與規格閘小修_計劃 ②:set 說明、append 的落點 ──

def t_set_help_lists_keys():
    """[筆記指令健檢 S9] set --help 列出 set 收的每個欄位(含 responsibility 與整欄換掉的條件欄),跟擋下訊息列的是同一份;
    append --help 同樣列清單欄位。判準:手寫的幾個一定要出現的欄位名,加上「擋下訊息裡列的每一個都在說明裡」。"""
    import subprocess as sp, re as _re
    h = sp.run([sys.executable, GRAPHCTL, "set", "--help"], capture_output=True, text=True).stdout
    flat = " ".join(h.split())
    for k in ("status", "responsibility", "about_code_stamp", "valid_under", "revalidate_when"):
        check(f"①set 說明列出 {k}", k in flat, h)
    v = mkvault()
    write(v, "Systems/A.md", "type: system\nstatus: doing\nsummary: |-\n  KEY:x", "# A\n")
    r = run(v, "set", "A", "沒有這欄", "x")
    m = _load_lumos_inproc()
    keys = sorted(set(m.SCALAR_KEYS) | set(m.COND_KEYS))       # 對照程式的欄位常數本身(代碼審 r1 通4)
    check("②常數裡每個欄位都同時出現在說明與擋下訊息", r.returncode == 2 and all(k in flat and k in r.stderr for k in keys),
          [k for k in keys if k not in flat or k not in r.stderr])
    want = " ".join(m._set_keys_text().split())
    check("③說明裡有整串欄位清單(不只是首句提到幾個欄位名)", want in flat and want in " ".join(r.stderr.split()), want)
    ha = " ".join(sp.run([sys.executable, GRAPHCTL, "append", "--help"], capture_output=True, text=True).stdout.split())
    check("③append 說明列出 lands_in 與 related", "lands_in" in ha and "related" in ha, ha)


def t_append_lands_in_normalizes():
    """[筆記指令健檢 S10] append lands_in 收到 [[Systems/x]]、Systems/x.md → 寫成純字串 Systems/x 並講改了什麼;
    正規化後仍不是 Systems/<名>(例:[[Projects/y]])→ rc2、檔不動。判準:處置閘的落點格式(純字串 Systems/<名>)。"""
    v = mkvault()
    write(v, "Projects/甲_計劃.md", "type: project\nstatus: doing\nsummary: |-\n  KEY:x", "# 甲\n")
    p = v / "Projects" / "甲_計劃.md"
    r = run(v, "append", "甲_計劃", "lands_in", "[[Systems/規格閘]]")
    txt = p.read_text(encoding="utf-8")
    check("①連結寫法改成純字串寫入", r.returncode == 0 and "  - Systems/規格閘\n" in txt and "[[Systems/規格閘]]" not in txt, (r.stdout + r.stderr, txt))
    check("②講了改成什麼", "Systems/規格閘" in r.stdout and "純字串" in r.stdout, r.stdout)
    r = run(v, "append", "甲_計劃", "lands_in", "Systems/每支檔有家.md")
    txt = p.read_text(encoding="utf-8")
    check("③去掉 .md", r.returncode == 0 and "  - Systems/每支檔有家\n" in txt, (r.stdout + r.stderr, txt))
    before = p.read_text(encoding="utf-8")
    r = run(v, "append", "甲_計劃", "lands_in", "[[Projects/別的_計劃]]")
    check("④不是 Systems/<名>:rc2、檔不動", r.returncode == 2 and p.read_text(encoding="utf-8") == before and "Systems/<名>" in r.stderr, r.stdout + r.stderr)
    r = run(v, "append", "甲_計劃", "related", "[[Projects/別的_計劃]]")
    check("⑤別的欄位照舊收連結", r.returncode == 0 and "[[Projects/別的_計劃]]" in p.read_text(encoding="utf-8"), r.stdout + r.stderr)



# ── 筆記指令健檢與規格閘小修_計劃 ③:否定現況句提醒不唸條件與時序子句 ──

_NEG_V4_QUIET = ("還沒回來時應顯示「載入中…」", "畫面還沒重繪前…", "若使用者還沒登入,導到登入頁", "- 若使用者還沒登入,導到登入頁",
                 "(第一次還沒回來)時,顯示骨架", "一旦連線還沒建好,先排隊", "如果檔案尚未存在就建一個")
_NEG_V4_LOUD = ("前端頁面還沒做", "匯出功能尚未實作", "若干頁面尚未實作", "這時間點還沒有資料", "當前還沒有測試",
                "重要是否還沒定", "時間軸還沒做", "前端還沒做",
                # 代碼審 r1 邊3、邊4、安2:條件詞當前綴的普通詞、斜線與連字號不是子句記號
                "只要求尚未上線", "等到期尚未付款", "尚未上線前/後都一樣", "尚未部署前-測", "FACT:目前還沒有提交前/推送前掛鉤 [來源:部署]")


def t_note_shape_negation_condition_clause():
    """[筆記指令健檢 S11] 否定字眼落在條件或時序子句(三個語法記號)就不提醒;現況句照提醒。
    判準:手寫的兩組例句(條件/時序子句 vs 現況句,含「若干」「這時間」「當前」「前端」「時間軸」這些會撞記號的字)。
    另跑一次提交前的真提醒:條件子句那幾句寫進筆記、提交前不印,現況句照印。"""
    m = _load_lumos_inproc()
    for s in _NEG_V4_QUIET:
        check(f"①條件或時序子句不唸:{s}", m._ns_negation_hits(s)[1] == [], str(m._ns_negation_hits(s)))
    for s in _NEG_V4_LOUD:
        check(f"②現況句照唸:{s}", m._ns_negation_hits(s)[1] != [], str(m._ns_negation_hits(s)))
    root = _ns_repo()
    _nh_node(root, "Q", body="\n".join(_NEG_V4_QUIET))
    _nh_git(root, "add", "-A")
    rc, out = _sa_staged_note_shape(root)
    check("③提交前:條件子句那幾句不印提醒", "還沒有/尚未" not in out, out[-800:])
    _nh_git(root, "commit", "-qm", "q", "--no-verify")
    _nh_node(root, "L", body="前端頁面還沒做")
    _nh_git(root, "add", "-A")
    rc, out = _sa_staged_note_shape(root)
    check("④提交前:現況句照印提醒", "還沒有/尚未" in out and "前端頁面還沒做" in out, out[-800:])


def t_note_shape_negation_v4_matches_measure():
    """[筆記指令健檢 S12] 量測程式第四版重跑 2026-09-30 的 150 行人工判定:第三版會提醒、判成真(T)的行,第四版一行都不少;
    正式工具對那 150 行與兩組例句的判定跟量測程式第四版逐行一樣。"""
    root = Path(GRAPHCTL).resolve().parent.parent
    mp = root / _NEG_MEASURE_REL
    if not mp.is_file():
        check("量測程式不在(消費端):跳過", True, "")
        return
    import importlib.machinery, importlib.util, json as _j
    loader = importlib.machinery.SourceFileLoader("_neg_measure_v4", str(mp))
    spec = importlib.util.spec_from_loader("_neg_measure_v4", loader)
    ref = importlib.util.module_from_spec(spec)
    loader.exec_module(ref)
    labels = mp.parent / "labels-2026-09-30.json"
    lost, rows = ref.labels_v4_vs_v3(labels)
    check("①第四版沒丟掉任何判真(T)的行", lost.get("T", 0) == 0, str(rows))
    m = _load_lumos_inproc()
    texts = [v["text"] for v in _j.loads(labels.read_text(encoding="utf-8")).values()] + list(_NEG_V4_QUIET) + list(_NEG_V4_LOUD)
    split = []
    for s in texts:
        probe = m._strip_inline_markup(s)[0]
        if not probe.strip() or m._revisit_split(probe)[0] is not None or ref.excluded_v3(probe, "body"):
            continue
        c = ref.classify_v4(probe)
        if sorted({tk for tk, _p in m._ns_negation_hits(s)[1]}) != (c["kept"] if c else []):
            split.append(s[:60])
    check("②正式工具跟量測程式第四版逐行一樣", not split, str(split[:5]))


# ── 筆記指令健檢與規格閘小修_計劃 ④:lint 唸寫下就成立的回頭條件、寫錯格式的已排除行 ──

def _lb_lint(root, node):
    import subprocess as sp
    r = sp.run([sys.executable, GRAPHCTL, "--vault", str(root / "docs" / "kg-knowledge"), "lint", node],
               capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def t_lint_born_true_warns():
    """[筆記指令健檢 S13] 新寫的回頭條件(含 RULE 撤除條件)整組都成立 → lint 提醒寫下就已成立、推送會擋,給日期式改法;
    同一行另有不成立的條件、或含 when-symbol/when-test 就不唸。判準:推送閘「全部成立才算成立」的規矩
    (_drift_probe_line),例子手寫:src/a.py 在、src/new.py 不在、Projects/P 是 done。"""
    root = _nh_repo()
    _nh_file(root, "src/a.py", "x = 1\n")
    _nh_node(root, "P", typ="project", folder="Projects", status="done", resp=None)
    _nh_node(root, "N", body="")
    _nh_commit(root, "init")
    p = root / "docs" / "kg-knowledge" / "Systems" / "N.md"
    body = ("\nREVISIT:[when-file:src/a.py][by:2026-12-31] 下次改到這支檔就回頭\n"
            "REVISIT:[when-gone:src/gone.py][by:2026-12-31] 那支檔拿掉就回頭\n"
            "REVISIT:[when-status:Projects/P=done][by:2026-12-31] 計劃做完就回頭\n"
            "REVISIT:[when-file:src/a.py][when-file:src/new.py][by:2026-12-31] 兩支都在才回頭\n"
            "REVISIT:[when-file:src/a.py][when-test:t_not_yet][by:2026-12-31] 測試寫了才回頭\n")
    p.write_text(p.read_text(encoding="utf-8") + body, encoding="utf-8")
    rc, out = _lb_lint(root, "N")
    no = {k: i for i, ln in enumerate(p.read_text(encoding="utf-8").split("\n"), 1)
          for k in ("下次改到", "拿掉就", "計劃做完", "兩支都在", "測試寫了") if k in ln}
    for k, what in (("下次改到", "when-file 檔已在"), ("拿掉就", "when-gone 路徑本來就不在"), ("計劃做完", "when-status 已是那個狀態")):
        check(f"①唸第 {no[k]} 行({what})", f"第 {no[k]} 行的回頭條件寫下就已成立" in out, out)
    check("②另有不成立的條件:不唸", f"第 {no['兩支都在']} 行" not in out, out)
    check("③含 when-test:不唸(判不了交給推送)", f"第 {no['測試寫了']} 行" not in out, out)
    check("④給日期式改法、不擋", "REVISIT:YYYY-MM-DD" in out and rc == 0, (rc, out))
    root2 = _nh_repo()
    _nh_file(root2, "src/a.py", "x = 1\n")
    _nh_node(root2, "R", summary="RULE:不准直接改帳 [依據:人] [since:2026-10-01] [retire:when-file:src/a.py] [confirmed:2026-10-01]")
    rc, out = _lb_lint(root2, "R")
    check("⑤RULE 撤除條件同一套", "撤除條件" in out and "寫下就已成立" in out, out)


def t_lint_born_old_line_quiet():
    """[筆記指令健檢 S14] 同一組條件在上游追蹤分支那一版就有 → 不唸;已提交、還沒推到上游的新條件照唸;沒有上游就比 HEAD。"""
    import subprocess as sp
    up = _nh_repo()
    _nh_file(up, "src/a.py", "x = 1\n")
    _nh_node(up, "N", body="\nREVISIT:[when-file:src/a.py][by:2026-12-31] 舊的那一條\n")
    _nh_commit(up, "init")
    work = Path(tempfile.mkdtemp(prefix="gctl-born-")) / "w"
    sp.run(["git", "clone", "-q", str(up), str(work)], capture_output=True)
    for k, v in (("user.email", "t@t.t"), ("user.name", "t"), ("commit.gpgsign", "false")):
        sp.run(["git", "-C", str(work), "config", k, v], capture_output=True)
    rc, out = _lb_lint(work, "N")
    check("①上游就有同一組:不唸", "寫下就已成立" not in out, out)
    p = work / "docs" / "kg-knowledge" / "Systems" / "N.md"
    p.write_text(p.read_text(encoding="utf-8") + "REVISIT:[when-file:README.md][by:2026-12-31] 新寫的\n", encoding="utf-8")
    (work / "README.md").write_text("r\n", encoding="utf-8")
    _nh_commit(work, "new")
    rc, out = _lb_lint(work, "N")
    check("②已提交、還沒推:照唸", "寫下就已成立" in out and "README.md" in out, out)
    solo = _nh_repo()
    _nh_file(solo, "src/a.py", "x = 1\n")
    _nh_node(solo, "N", body="\nREVISIT:[when-file:src/a.py][by:2026-12-31] 已提交的\n")
    _nh_commit(solo, "init")
    rc, out = _lb_lint(solo, "N")
    check("③沒有上游:跟 HEAD 一樣就不唸", "寫下就已成立" not in out, out)


def t_lint_born_no_git_when_empty():
    """[筆記指令健檢 S32] 沒有條件式回頭條件、也沒有 RULE 撤除條件的筆記,這道檢查一次 git 都不叫;
    兩篇都有條件時,工作目錄的檔案清單只列一次。用同一個程式內載入、包住 git 呼叫來數(只數這道檢查自己的呼叫)。"""
    m = _load_lumos_inproc()
    root = _nh_repo()
    _nh_file(root, "src/a.py", "x = 1\n")
    _nh_node(root, "Plain", body="\n一般的說明,沒有回頭條件。\n")
    _nh_node(root, "C1", body="\nREVISIT:[when-file:src/a.py][by:2026-12-31] 甲\n")
    _nh_node(root, "C2", body="\nREVISIT:[when-file:src/a.py][by:2026-12-31] 乙\n")
    _nh_commit(root, "init")
    env = m.Env(root / "docs" / "kg-knowledge")
    calls = []
    orig = m._lens_git
    def spy(*a, **k):
        calls.append(a[1:3])
        return orig(*a, **k)
    m._lens_git = spy
    try:
        m._LINT_BORN_TREES.clear()
        got = m._lint_born_true(env, "Systems/Plain.md")
        check("①沒有條件:不叫 git、不唸", calls == [] and got == [], str(calls))
        m._lint_born_true(env, "Systems/C1.md")
        m._lint_born_true(env, "Systems/C2.md")
        lists = [c for c in calls if c[:1] == ("ls-files",)]
        check("②兩篇有條件:檔案清單只列一次(index 與未追蹤各一)", len(lists) == 2, str(calls))
    finally:
        m._lens_git = orig


def t_lint_excluded_line_format():
    """[筆記指令健檢 S15] 計劃實務隱患節:以「已排除」緊接冒號開頭卻不合格式的行 lint 逐行提醒(括號寫法、類名不在四類、理由太短);
    合格的、引用塊行、「已排除 X 的可能性」這種散文不唸;節外的不管。判準:規格閘判定那支 _excluded_line 的格式。"""
    v = mkvault()
    body = ("# 甲\n\n## 實務隱患\n\n- 已排除:對外送出(只呼叫自家 API)\n- 已排除:效能:這段不在熱路徑上\n"
            "- 已排除:金流:沒\n- 已排除:不可逆:改的都是版控裡的檔\n> 已排除:金流(引來的話)\n"
            "- 已排除 X 的可能性,見下\n\n## 回退\n\n- 已排除:金流(節外的不管)\n")
    write(v, "Projects/甲_計劃.md", "type: project\nstatus: doing\ncreated: 2026-10-15\nlands_in:\n  - Systems/X\nsummary: |-\n  KEY:x", body)
    r = run(v, "lint", "甲_計劃")
    out = r.stdout + r.stderr
    check("①括號寫法唸", "對外送出(只呼叫自家 API)" in out and "已排除:<四類之一>:<理由≥4 字>" in out, out)
    check("②類名不在四類唸", "效能" in out, out)
    check("③理由太短唸", "已排除:金流:沒" in out, out)
    check("④合格的不唸", "改的都是版控裡的檔" not in out, out)
    check("⑤引用塊、散文、節外不唸", "引來的話" not in out and "可能性" not in out and "節外的不管" not in out, out)
    check("⑥只提醒、不影響回傳碼", r.returncode == 0, out)


# ── 筆記指令健檢與規格閘小修_計劃 ⑤:路徑檢查認得要新建的路徑、指令參數與被忽略的執行期檔 ──

def _rp_repo():
    root = _nh_repo()
    _nh_file(root, "src/a.py", "x = 1\n")
    _nh_file(root, "scripts/e2e.sh", "#!/bin/sh\n")
    _nh_file(root, "e2e/.gitignore", ".run-state\n")
    _nh_commit(root, "init")
    return root


def _rp_refcheck(root, md):
    import subprocess as sp, json as _j
    r = sp.run([sys.executable, GRAPHCTL, "refcheck", str(md), "--repo", str(root), "--json"], capture_output=True, text=True)
    try:
        d = _j.loads(r.stdout)
    except ValueError:
        d = {}
    return r.returncode, {c["token"]: c["status"] for c in d.get("claims", [])}, d


def _rp_doctor_p(root):
    import subprocess as sp
    r = sp.run([sys.executable, GRAPHCTL, "--vault", str(root / "docs" / "kg-knowledge"), "doctor"], capture_output=True, text=True)
    out = r.stdout
    i = out.find("[P]")
    j = out.find("[P2]", i)
    return out[i:j if j > 0 else None]


def t_refcheck_planned_path():
    """[筆記指令健檢 S16] 反引號路徑後面緊接(新增)或（新增）而路徑還不存在 → 列成 planned、不算 missing、rc 不變 1;
    沒標的不存在路徑照舊 missing;標了但已經在的照 ok。"""
    root = _rp_repo()
    md = root / "plan.md"
    md.write_text("要新建 `src/api/orders.ts`(新增)、`src/api/`（新增）、`src/a.py`(新增)。\n", encoding="utf-8")
    rc, st, d = _rp_refcheck(root, md)
    check("①標了新增:planned", st.get("src/api/orders.ts") == "planned" and st.get("src/api/") == "planned", str(d))
    check("②已經在的照 ok", st.get("src/a.py") == "ok", str(st))
    check("③只有 planned:rc0、計數", rc == 0 and d.get("planned") == 2 and d.get("missing") == 0, str((rc, d)))
    md.write_text("`src/api/orders.ts`(新增) 跟沒標的 `src/x.py`\n", encoding="utf-8")
    rc, st, d = _rp_refcheck(root, md)
    check("④沒標的照舊 missing、rc1", st.get("src/x.py") == "missing" and rc == 1, str((rc, st)))


def t_doctor_p_planned_path():
    """[筆記指令健檢 S17] 進行中的計劃把不存在的路徑標(新增)→ doctor P 段不列;計劃已 done、路徑仍不存在 → 照列並講計劃已完成;
    Systems 節點寫(新增)不算數,照列。"""
    root = _rp_repo()
    _nh_node(root, "甲_計劃", typ="project", folder="Projects", status="doing", resp=None, body="\n建 `src/api/orders.ts`(新增)。\n")
    _nh_node(root, "S", body="\n`src/api/s.ts`(新增)\n")
    _nh_commit(root, "plan")
    p = _rp_doctor_p(root)
    check("①進行中計劃標了新增:不列", "src/api/orders.ts" not in p, p)
    check("②Systems 節點的(新增)不算數:照列", "src/api/s.ts" in p, p)
    pp = root / "docs" / "kg-knowledge" / "Projects" / "甲_計劃.md"
    pp.write_text(pp.read_text(encoding="utf-8").replace("status: doing", "status: done").replace("status/doing", "status/done"), encoding="utf-8")
    p = _rp_doctor_p(root)
    check("③計劃已 done、還不存在:照列並講已完成", "src/api/orders.ts" in p and "計劃已完成" in p, p)


def t_ref_path_first_word_of_command():
    """[筆記指令健檢 S18] 反引號裡是「路徑加參數」的一行指令 → doctor P 段與 refcheck 只拿第一個詞核對;推筆記與每支檔有家
    用的抽取(不帶 cmdline)結果不變。"""
    root = _rp_repo()
    _nh_node(root, "S", body="\n收尾跑 `scripts/e2e.sh --cleanup`;壞的指令 `scripts/nope.sh --x`。\n")
    _nh_commit(root, "s")
    p = _rp_doctor_p(root)
    check("①存在的指令檔加參數:不列", "e2e.sh" not in p, p)
    check("②不存在的指令檔:列第一個詞", "scripts/nope.sh(已不存在)" in p, p)
    md = root / "plan.md"
    md.write_text("跑 `scripts/e2e.sh --cleanup`\n", encoding="utf-8")
    rc, st, _d = _rp_refcheck(root, md)
    check("③refcheck 只核對 scripts/e2e.sh", st == {"scripts/e2e.sh": "ok"} and rc == 0, str((rc, st)))
    m = _load_lumos_inproc()
    full, _b = m._node_code_ref_tokens("跑 `scripts/e2e.sh --cleanup`", {"scripts"})
    check("④預設抽取不變(整串)", [t for t, _l in full] == ["scripts/e2e.sh --cleanup"], str(full))


def t_ref_path_gitignored_runtime():
    """[筆記指令健檢 S19] 不存在、但被 gitignore 忽略的執行期檔 → doctor P 段不列;refcheck 列成 ignored、不算 missing。"""
    root = _rp_repo()
    _nh_node(root, "S", body="\n狀態檔 `e2e/.run-state`,沒忽略也不存在的 `e2e/state.json`。\n")
    _nh_commit(root, "s")
    p = _rp_doctor_p(root)
    check("①被忽略的執行期檔:不列", ".run-state" not in p, p)
    check("②沒被忽略的照列", "e2e/state.json" in p, p)
    md = root / "plan.md"
    md.write_text("`e2e/.run-state`\n", encoding="utf-8")
    rc, st, d = _rp_refcheck(root, md)
    check("③refcheck:ignored、rc0", st.get("e2e/.run-state") == "ignored" and rc == 0 and d.get("ignored") == 1, str((rc, d)))


def t_ref_path_ignore_check_skips_outside():
    """[筆記指令健檢 S35] 要問的路徑夾著越界(含 ..)或絕對路徑:先剔除再問,其他被忽略的照樣認得;git 回 0/1 以外就整步判不了(回空集合)。
    前置:直接把越界路徑一起丟給 git check-ignore 會 rc128。"""
    import subprocess as sp
    root = _rp_repo()
    r = sp.run(["git", "-C", str(root), "check-ignore", "--", "e2e/../../x", "e2e/.run-state"], capture_output=True, text=True)
    check("前置:越界路徑會讓 git 整批失敗", r.returncode == 128, (r.returncode, r.stderr))
    m = _load_lumos_inproc()
    got = m._git_ignored(root, ["e2e/../../x", "/etc/x", "e2e/.run-state", "e2e/state.json"])
    check("①剔除越界後照樣認得被忽略的", got == {"e2e/.run-state"}, str(got))
    plain = Path(tempfile.mkdtemp(prefix="gctl-noign-"))
    check("②不是 git:空集合", m._git_ignored(plain, ["a/b"]) == set(), "")


# ── 筆記指令健檢與規格閘小修_計劃 ⑥:每支檔有家的提醒與預設範圍 ──

def _nh_set_fm(p, old, new):
    p.write_text(p.read_text(encoding="utf-8").replace(old, new, 1), encoding="utf-8")


def t_nodehome_nudge_counts_bookkeeping_edit():
    """[筆記指令健檢 S20] 改了某支檔、它的家只改了 about_code 或負責範圍 → 不印「它的家這次沒動」;
    寫回落點的擋法不變(只改簿記欄位不算寫說明)。前置:什麼都沒動時照印那句。"""
    root = _nh_repo()
    _nh_file(root, "src/a.py")
    _nh_file(root, "src/b.py")
    h = _nh_node(root, "H", about=["src/a.py"])
    _nh_node(root, "HB", about=["src/b.py"])
    _nh_commit(root, "init")
    _nh_file(root, "src/a.py", "x = 2\n")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("前置:只改程式、家沒動 → 印提醒", "src/a.py 改了,它的家 Systems/H 這次沒動" in out, out[-500:])
    _nh_set_fm(h, "responsibility: 負責這一塊的程式規則,不管畫面長怎樣", "responsibility: 負責付款這一塊的程式規則,不管畫面長怎樣")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("①家只改負責範圍:不印", "這次沒動" not in out and rc == 0, out[-500:])
    _nh_git(root, "reset", "-q", "--hard")
    _nh_file(root, "src/a.py", "x = 3\n")
    _nh_set_fm(h, "about_code:\n  - src/a.py", "about_code:\n  - src/a.py\n  - src/c.py")
    _nh_file(root, "src/c.py")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("②家只改 about_code:不印", "src/a.py 改了,它的家" not in out, out[-500:])
    _nh_git(root, "reset", "-q", "--hard")
    _nh_file(root, "src/a.py", "x = 4\n")
    hb = root / "docs" / "kg-knowledge" / "Systems" / "HB.md"
    _nh_set_fm(hb, "responsibility: 負責這一塊的程式規則,不管畫面長怎樣", "responsibility: 負責別的那一塊的程式規則,不管畫面長怎樣")
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("③改的是別支檔的家:a.py 的提醒照印", "src/a.py 改了,它的家 Systems/H 這次沒動" in out, out[-500:])


def t_nodehome_two_homes_allowed():
    """[筆記指令健檢 S21] 一支檔同時列在兩篇 Systems 節點的 about_code → 兩篇都當它的家,新增這支檔不報沒家。"""
    root = _nh_repo()
    _nh_file(root, "src/repos.kt", "class A\n")
    _nh_node(root, "訂單", about=["src/repos.kt"])
    _nh_node(root, "商品", about=["src/repos.kt"])
    _nh_git(root, "add", "-A")
    rc, out = _nh_check(root)
    check("①兩個家:rc0、不報沒家", rc == 0 and "沒有家" not in out, out[-500:])
    m = _load_lumos_inproc()
    homes, _own = m._home_map_from_notes([("Systems/訂單.md", "system", "doing", ["src/repos.kt"]),
                                    ("Systems/商品.md", "system", "doing", ["src/repos.kt"])])
    check("②兩篇都算它的家", sorted(homes.get("src/repos.kt", [])) == ["Systems/商品.md", "Systems/訂單.md"], str(homes))


def t_home_and_note_shape_default_staged():
    """[筆記指令健檢 S22] home check 與 note-shape 都沒帶 --staged/--diff → 照 --staged 查(跟帶 --staged 同結果),先印一句講用了預設;
    兩個都帶照舊 rc2。"""
    import subprocess as sp
    root = _nh_repo()
    _nh_node(root, "H", about=["src/a.py"])
    _nh_file(root, "src/a.py")
    _nh_commit(root, "init")
    _nh_file(root, "src/new.py")
    _nh_git(root, "add", "-A")
    r0 = sp.run([sys.executable, GRAPHCTL, "home", "check", "--staged", "--repo", str(root)], capture_output=True, text=True)
    r = sp.run([sys.executable, GRAPHCTL, "home", "check", "--repo", str(root)], capture_output=True, text=True)
    check("前置:帶 --staged 擋新檔沒家", r0.returncode == 1 and "new.py" in r0.stdout + r0.stderr, r0.stdout[-300:])
    check("①home check 沒帶:跟 --staged 同結果、講用了預設", r.returncode == 1 and "new.py" in r.stdout + r.stderr
          and "照 --staged" in r.stderr, (r.stdout + r.stderr)[-400:])
    n = sp.run([sys.executable, GRAPHCTL, "note-shape", "--repo", str(root)], capture_output=True, text=True)
    check("②note-shape 沒帶:照 --staged、講用了預設", n.returncode in (0, 1) and "照 --staged" in n.stderr, n.stderr[-300:])
    b = sp.run([sys.executable, GRAPHCTL, "home", "check", "--staged", "--diff", "a..b", "--repo", str(root)], capture_output=True, text=True)
    check("③兩個都帶:rc2", b.returncode == 2, b.stderr)
    c = sp.run([sys.executable, GRAPHCTL, "cochange", "check", "--repo", str(root)], capture_output=True, text=True)
    check("④cochange check 沒帶:同一條規則照 --staged(代碼審 r1 架2)", c.returncode != 2 and "照 --staged" in c.stderr, c.stderr[-300:])


def t_doctor_s8_sees_worktree_home():
    """[筆記指令健檢 S23] 新開的節點只在工作目錄(未追蹤、中文檔名)、about_code 列了某支沒家的舊檔 → doctor 的 S8 段不再列它沒家,
    改印一行講家還沒提交;工作目錄刪掉、還沒 git rm 的節點略過,不讓這段中斷。前置:新節點建之前那支檔被列成沒家。"""
    import subprocess as sp
    root = _nh_repo()
    _nh_file(root, "src/app.py")
    _nh_file(root, "src/other.py")
    _nh_node(root, "舊節點", about=["src/other.py"])
    _nh_commit(root, "init")
    def s8():
        r = sp.run([sys.executable, GRAPHCTL, "--vault", str(root / "docs" / "kg-knowledge"), "doctor"], capture_output=True, text=True)
        out = r.stdout
        i = out.find("[S8]")
        return out[i:out.find("[S9]", i)]
    check("前置:src/app.py 沒家", "src/app.py" in s8(), s8())
    _nh_node(root, "畫面", about=["src/app.py"])
    (root / "docs" / "kg-knowledge" / "Systems" / "舊節點.md").unlink()
    out = s8()
    check("①工作目錄的新節點算家:不列成沒家、講家還沒提交", "還沒提交" in out and "畫面" in out, out)
    check("②工作目錄刪掉的節點略過:這段沒中斷、不出現在「家還沒提交」那行", "[S8]" in out and "src/other.py(家" not in out, out)
    check("③other.py 在索引裡還有家:S8 段完全不列它(不歸進沒家)", "src/other.py" not in out, out)
    check("④有「家還沒提交」時不同時印「都有家」的綠勾", "每支需要家的程式檔都有家" not in out, out)


# ── 筆記指令健檢與規格閘小修_計劃 ⑦:規格閘實作後重跑、乾淨 clone 推送、健檢欄位、重複警告 ──

def _sg_gov_records(kg):
    import json as _j
    p = kg.parent / ".governance-log.jsonl"
    if not p.exists():
        return []
    return [d for d in (_j.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()) if d.get("kind") == "spec-gate-record"]


def t_spec_gate_low_rerun_after_impl():
    """[筆記指令健檢 S24] 已有條款指紋相同的風險低放行留痕、條款測試現在綠(做完了)→ 印已有留痕不用重跑、rc0、不寫新留痕;
    前置:實作前跑一次是紅、放行並留痕。改了條款就不算相符(照擋)。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "sa24")
    p = _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_flip]"])
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    check("前置:實作前是紅、放行、留一筆", r.returncode == 0 and len(_sg_records(kg)) == 1, r.stdout[-400:])
    (d / "tests" / "flip.ok").write_text("")
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    check("①做完後重跑:rc0、講已有留痕", r.returncode == 0 and "已有" in r.stdout and "不用重跑" in r.stdout, r.stdout[-600:])
    check("②不寫新留痕", len(_sg_records(kg)) == 1, str(len(_sg_records(kg))))
    p.write_text(p.read_text(encoding="utf-8").replace("系統應回 200", "系統應回 201"), encoding="utf-8")
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    check("③條款改了:不算相符,照擋", r.returncode == 1, r.stdout[-600:])


def t_spec_gate_low_green_explains_manual_red():
    """[筆記指令健檢 S25] 沒有相符留痕、沒過的條款全是因為測試已綠 → 擋下、講實作後才跑拿不到紅的證據,
    印補跑步驟(先提交、既有檔 git restore 換回、新檔換空殼不要移走、做不到改走設計審)與沒過的條款名;有弱證據時不印這段。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "sa25")
    (d / "tests" / "flip.ok").write_text("")
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_flip]"])
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    out = r.stdout + r.stderr
    check("①擋下", r.returncode == 1, out[-600:])
    for w in ("實作後才跑", "git restore --source=", "空殼", "plan_risk: high", "S1"):
        check(f"②講到「{w}」", w in out, out[-800:])
    d2, kg2 = _mk_spec_gate_repo(mkvault().parent.parent / "sa25b")
    _sg_plan2(kg2, "乙", ["- [S1] 系統應回 200 [test:t_zero]"])
    r = run(kg2, "spec-gate", "Projects/乙_計劃")
    check("③弱證據:擋、不印實作後補跑那段", r.returncode == 1 and "實作後才跑" not in r.stdout, r.stdout[-400:])


def t_doctor_s14_labels_red_at_gate_time():
    """[筆記指令健檢 S26] doctor 的 S12 段與 S14 段印規格閘的紅綠數時標明是規格閘當時的數字,S14 段每列另標計劃現在的狀態;
    提醒句不再叫人把紅做綠。"""
    import subprocess as sp
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "sa26")
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_flip]"])
    run(kg, "spec-gate", "Projects/甲_計劃", expect_rc=0)
    r = sp.run([sys.executable, GRAPHCTL, "--vault", str(kg), "doctor"], capture_output=True, text=True)
    out = r.stdout
    s14 = out[out.find("[S14]"):out.find("[S15]")]
    s12 = out[out.find("[S12]"):out.find("[S13]")]
    check("①S14 每列標規格閘當時與計劃現在的狀態", "規格閘當時" in s14 and "計劃現在 doing" in s14, s14)
    check("②S14 不再叫人把紅做綠", "紅要在推送前做綠" not in s14, s14)
    check("③S12 標規格閘當時", "規格閘當時" in s12 and "紅=新行為還沒做" not in s12, s12)


def t_prepush_spec_gate_done_in_range():
    """[筆記指令健檢 S27] 這次推送改到一份已 done 的風險低計劃(同一次推送把狀態改成 done)→ 照跑留痕裡的測試,紅了擋、綠了過;
    留痕指紋對不上、或留痕裡的測試找不到 → 只印一行原因不擋;沒被改到的 done 計劃照舊不查。"""
    d, kg, p = _sg_push_setup("sa27")
    p.write_text(p.read_text(encoding="utf-8").replace("status: doing", "status: done"), encoding="utf-8")
    _sg_commit(d, "done")
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))
    check("①改成 done 那次推送、測試紅:擋", r.returncode == 1 and "t_flip" in r.stdout, r.stdout[-500:])
    (d / "tests" / "flip.ok").write_text("")
    _sg_commit(d, "impl")
    r = run(kg, "spec-gate", "--push-check", "HEAD~2..HEAD", "--repo", str(d))
    check("②測試綠了:過", r.returncode == 0 and "t_flip" in r.stdout, r.stdout[-500:])
    (d / "tests" / "flip.ok").unlink()
    (d / "README.md").write_text("r\n", encoding="utf-8")
    _sg_commit(d, "unrelated")
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))
    check("③沒被改到的 done 計劃:不查", r.returncode == 0 and "t_flip" not in r.stdout, r.stdout[-500:])
    (d / "tests" / "flip.ok").write_text("")      # 留痕的測試綠(代碼審 r1 起寬待時找得到的測試照跑)
    p.write_text(p.read_text(encoding="utf-8").replace("系統應回 200", "系統應回 201"), encoding="utf-8")
    _sg_commit(d, "edit clause after done")
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))
    check("④推送前就 done 的計劃條款改了(指紋對不上)、測試綠:只提醒不擋", r.returncode == 0 and "已完成" in r.stdout, r.stdout[-500:])
    d2, kg2, p2 = _sg_push_setup("sa27b")
    p2.write_text(p2.read_text(encoding="utf-8").replace("status: doing", "status: done"), encoding="utf-8")
    _sg_commit(d2, "done")
    tf = d2 / "tests" / "test_x.py"
    tf.write_text(tf.read_text(encoding="utf-8").replace("def t_flip():", "def t_flip_renamed():"), encoding="utf-8")
    p2.write_text(p2.read_text(encoding="utf-8").replace("# 甲\n", "# 甲\n\n補一句。\n"), encoding="utf-8")
    _sg_commit(d2, "rename test + prose")
    r = run(kg2, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d2))
    check("⑤推送前就 done 的計劃、留痕測試找不到(沒別的可跑):只提醒不擋", r.returncode == 0 and "找不到" in r.stdout, r.stdout[-500:])


def t_spec_gate_record_in_governance_log():
    """[筆記指令健檢 S28] 規格閘留痕同時寫一筆進版控治理帳(kind=spec-gate-record,欄位跟審查帳那筆同一份);
    推送閘兩本帳都讀:本機審查帳不見了照樣找得到;兩本各有一筆時取 ts 最晚的那筆。"""
    import json as _j
    d, kg, p = _sg_push_setup("sa28")
    can, gov = _sg_records(kg), _sg_gov_records(kg)
    check("①治理帳多一筆、跟審查帳同 token 與指紋", len(gov) == 1 and gov[0].get("token") == can[0]["token"]
          and gov[0].get("clause_sha") == can[0]["clause_sha"] and gov[0].get("gate") == "spec-gate", str(gov))
    (kg.parent / ".canary-log.jsonl").unlink()
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))
    check("②本機審查帳不見了:照樣讀到留痕、紅了擋", r.returncode == 1 and "t_flip" in r.stdout, r.stdout[-500:])
    d2, kg2, p2 = _sg_push_setup("sa28b")
    old = _sg_records(kg2)[0]
    p2.write_text(p2.read_text(encoding="utf-8").replace("系統應回 200", "系統應回 201"), encoding="utf-8")
    run(kg2, "spec-gate", "Projects/甲_計劃", expect_rc=0)
    _sg_commit(d2, "clause v2")
    cl = kg2.parent / ".canary-log.jsonl"
    old = dict(old, ts="2026-01-01T00:00:00+08:00")      # 舊的那筆確定比較早(秒級 ts 同秒時取本機那筆,代碼審 r2 G7)
    cl.write_text(_j.dumps(old, ensure_ascii=False) + "\n", encoding="utf-8")   # 模擬舊機器:本機帳只有舊的那筆
    (d2 / "tests" / "flip.ok").write_text("")
    r = run(kg2, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d2))
    check("③兩本各有一筆:取最晚那筆(新指紋)、不判過期", r.returncode == 0 and "過期" not in r.stdout, r.stdout[-500:])


def t_prepush_spec_gate_clean_clone_blocks():
    """[筆記指令健檢 S29] 審查帳照 init 的忽略規則不進版控;在乾淨 clone(沒有本機審查帳)推送一份風險低計劃、條款測試紅 → 擋下。
    前置:clone 裡真的沒有本機審查帳(修之前這個情境 rc0 一個字都不印)。"""
    import subprocess as sp
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "sa29")
    (d / "docs" / ".gitignore").write_text(".canary-log.jsonl\n", encoding="utf-8")
    _sg_commit(d, "ignore local ledger")
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_flip]"])
    run(kg, "spec-gate", "Projects/甲_計劃", expect_rc=0)
    _sg_commit(d, "plan")
    c = d.parent / "sa29-clone"
    sp.run(["git", "clone", "-q", str(d), str(c)], capture_output=True)
    check("前置:clone 裡沒有本機審查帳", not (c / "docs" / ".canary-log.jsonl").exists(), "")
    r = run(c / "docs" / "x-knowledge", "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(c))
    check("①乾淨 clone、測試紅:擋", r.returncode == 1 and "t_flip" in r.stdout, r.stdout[-500:])


def t_prepush_spec_gate_missing_record_speaks():
    """[筆記指令健檢 S30] 推送範圍改到一份門重判是風險低的 doing 計劃,兩本帳都沒有它的留痕 → 印一行講條款測試這次沒跑,rc 不變。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "sa30")
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_flip]"])
    _sg_commit(d, "plan without gate")
    r = run(kg, "spec-gate", "--push-check", "HEAD~1..HEAD", "--repo", str(d))
    check("①印一行、rc0", r.returncode == 0 and "找不到規格閘留痕" in r.stdout, r.stdout[-500:])


def t_platform_root_warning_once():
    """[筆記指令健檢 S31] 平台 root 不存在:規格閘一次跑下來,那句警告只印一次(load_platforms 被呼叫好幾次也一樣)。"""
    import json as _j
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "sa31")
    cfg = {"platforms": {"py": {"profile": "python", "root": "nope", "run_cmd": "python3 tests/run.py {method}"}}, "default_platform": "py"}
    (d / ".lumos" / "config.json").write_text(_j.dumps(cfg), encoding="utf-8")
    _sg_plan(kg, "甲", ["- [S1] 系統應回 200 [test:t_flip]"])   # 風險高:綁定懸空只提醒、整條跑完(會多次讀平台設定)
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    n = (r.stdout + r.stderr).count("root 不存在")
    check("①只印一次", n == 1, f"n={n}\n{r.stderr[-500:]}")


def t_gov_readers_ignore_spec_gate_record():
    """[筆記指令健檢 S33] 治理帳多一筆 spec-gate-record:doctor 的 S12 段輸出跟沒有這筆時一樣;lumos gov 照常跑完。"""
    import subprocess as sp
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "sa33")
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_flip]"])
    run(kg, "spec-gate", "Projects/甲_計劃", expect_rc=0)
    def s12():
        out = sp.run([sys.executable, GRAPHCTL, "--vault", str(kg), "doctor"], capture_output=True, text=True).stdout
        return out[out.find("[S12]"):out.find("[S13]")]
    with_rec = s12()
    gp = kg.parent / ".governance-log.jsonl"
    lines = [l for l in gp.read_text(encoding="utf-8").splitlines() if '"spec-gate-record"' not in l]
    check("前置:治理帳真的有那筆", len(lines) < len(gp.read_text(encoding="utf-8").splitlines()), "")
    gp.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    check("①S12 段輸出一樣", s12() == with_rec, with_rec)
    r = sp.run([sys.executable, GRAPHCTL, "--vault", str(kg), "gov"], capture_output=True, text=True)
    check("②lumos gov 照常跑完", r.returncode == 0, r.stderr[-300:])
