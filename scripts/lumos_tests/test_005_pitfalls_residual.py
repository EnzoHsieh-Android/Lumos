# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_005_pitfalls_residual:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 代碼審 code-審查收斂規則 r2 的修正(九組;r2-intake.md〈根因分組與處置〉)──
# 預期值都是手寫的固定例子(席報告實測的撞例、手寫的索引與治理帳列),不呼叫被測函式產生 expected。

def t_residual_identity_keeps_meaningful_punct():
    """[r2 G2] 正規化只抹掉不帶意思的差異:反例編號連續的非字母數字合成一個 -(c1.1 = c1-1 ≠ c11、a-bc ≠ ab-c);
    宣稱指紋只壓空白、去頭尾空白與句尾標點,句中的小數點、負號、斜線、括號照留(1.5 倍 ≠ 15 倍、-1 ≠ 1、a/b ≠ ab、v1.2 ≠ v12、(a) ≠ a)。
    判準來源:r2 正確性、邊界兩席列的撞例。"""
    import shutil as _sh
    m = _load_lumos()
    ck, fp = m._residual_case_key, m._residual_claim_fp
    for a, b in (("c1", "C1"), ("c1", "c1."), ("c1.1", "c1-1"), ("c1.1", "c1..1"), ("Ｃ１", "c1"), ("-c1-", "c1")):
        check(f"G2 反例編號 {a} 與 {b} 是同一個", ck(a) == ck(b), f"{ck(a)!r} {ck(b)!r}")
    for a, b in (("c1.1", "c11"), ("a-bc", "ab-c"), ("c1", "c11"), ("c1-2", "c12")):
        check(f"G2 反例編號 {a} 與 {b} 不同", ck(a) != ck(b), f"{ck(a)!r} {ck(b)!r}")
    for a, b in (("上限 1.5 倍", "上限 1.5 倍。"), ("上限 1.5 倍", " 上限 1.5 倍 "), ("上限 1.5 倍", "上限  1.5 倍"),
                 ("回傳 -1", "回傳 -1;"), ("回傳 -1", "回傳 -1；"), ("回傳 -1", "回傳 -1!?"), ("回傳 -1", "回傳 -1,。")):
        check(f"G2 宣稱「{a}」與「{b}」是同一句", fp(a) == fp(b), "")
    for a, b in (("上限 1.5 倍", "上限 15 倍"), ("回傳 -1", "回傳 1"), ("a/b 不得為空", "ab 不得為空"), ("v1.2", "v12"),
                 ("(a)", "a"), ("(a 或 b) 且 c", "a 或 (b 且 c)"), ("rc 0.5", "rc 05")):
        check(f"G2 宣稱「{a}」與「{b}」是不同的合約", fp(a) != fp(b), "")
    root, v, _g = _rc_repo("rc-r2g2")
    s = v / "Systems" / "S.md"
    try:
        check("★前置★ c1.1 問過判 untestable", _rc_ask(v, "c1.1").returncode == 0, "")
        r = _rc_ask(v, "c1-1")
        check("G2 c1-1 跟 c1.1 是同一個反例 → 不准再問", r.returncode == 2 and "已經問過" in r.stderr, r.stderr[-200:])
        r = run(v, "guard", "residual", "Systems/S", _RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", "c11")
        check("G2 c11 沒問過 → --add 回 2(不借 c1.1 的問答)", r.returncode == 2 and "沒有 residual-ask" in r.stderr and "[residual:" not in s.read_text(encoding="utf-8"),
              f"rc={r.returncode} {r.stderr[-300:]}")
        check("G2 c11 是另一個反例 → 照樣能問", _rc_ask(v, "c11").returncode == 0, "")
        # 同一節點兩條只差小數點的合約:問過 1.5 倍那條的 c1,不能拿去替 15 倍那條記殘留
        txt = s.read_text(encoding="utf-8")
        s.write_text(txt.replace(f"{_RC_CONTRACT} [test:", "重試上限 1.5 倍 [test:")
                        .replace(f"{_RC_UNAUDITED} [test:test_rc_guard]", f"重試上限 15 倍 [test:test_rc_guard] [audit:{_RC_AUDIT}]"), encoding="utf-8")
        check("★前置★ 1.5 倍那條問過 c1 判 untestable", _rc_ask(v, "c1", substr="重試上限 1.5 倍").returncode == 0, "")
        r = run(v, "guard", "residual", "Systems/S", "重試上限 15 倍", "--add", "Projects/a_計劃#d12", "--case", "c1")
        check("G2 15 倍那條沒問過 c1 → --add 回 2", r.returncode == 2 and "沒有 residual-ask" in r.stderr, f"rc={r.returncode} {r.stderr[-300:]}")
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_residual_testable_sticks_to_case():
    """[r2 G3 → r3 G1] 判過 testable 的反例記在(節點、合約指紋、反例編號)上:同一條合約不准改判 untestable、不准記殘留
    (寫法變體與手寫進帳的 untestable 都一樣);同節點別條合約的同名反例不受牽連;合約改字換指紋後問得到,
    但記成殘留的那次推送升 high(外層看門)。判準來源:r2 資安席 F3、r3 合約席與通才席(同節點別條合約的 c1 被牽連)。"""
    import json as _j
    import shutil as _sh
    root, v, g = _rc_repo("rc-r2g3")
    s = v / "Systems" / "S.md"
    gp = root / "docs" / ".governance-log.jsonl"
    try:
        check("★前置★ c9 判 testable", _rc_ask(v, "c9", verdict="testable").returncode == 0, "")
        for var in ("c9", "C9.", "c-9"):
            r = _rc_ask(v, var)
            check(f"G3 同一條合約的 {var} 改判 untestable → 回 2、說判過 testable", r.returncode == 2 and "testable" in r.stderr
                  and len(_rc_gov(root)) == 1, f"rc={r.returncode} {r.stderr[-300:]}")
        row = dict(_rc_gov(root)[-1], verdict="untestable", case="C9")
        with gp.open("a", encoding="utf-8") as fh:
            fh.write(_j.dumps(row, ensure_ascii=False) + "\n")   # 繞過指令直接進帳的一筆
        r = run(v, "guard", "residual", "Systems/S", _RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", "c9")
        check("G3 手寫的 untestable → --add 回 2、說判過 testable", r.returncode == 2 and "testable" in r.stderr
              and "[residual:" not in s.read_text(encoding="utf-8"), f"rc={r.returncode} {r.stderr[-300:]}")
        txt = s.read_text(encoding="utf-8")
        s.write_text(txt.replace(f"{_RC_UNAUDITED} [test:test_rc_guard]", f"{_RC_UNAUDITED} [test:test_rc_guard] [audit:{_RC_AUDIT}]"), encoding="utf-8")
        r = _rc_ask(v, "c9", substr=_RC_UNAUDITED, reaudit=False)
        check("G3 同節點別條合約的 c9 不受牽連 → 問得到", r.returncode == 0, r.stderr[-300:])
        s.write_text(txt, encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "c9 testable"); g("checkout", "-qb", "feat")
        s.write_text(txt.replace(f"{_RC_CONTRACT} [test:", f"{_RC_CONTRACT}且目前不得負庫存 [test:"), encoding="utf-8")
        r = _rc_ask(v, "c9")
        check("G3 合約改字換指紋 → 另一條合約,c9 問得到(只准問一次是方便不是保證)", r.returncode == 0, r.stderr[-300:])
        r = run(v, "guard", "residual", "Systems/S", _RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", "c9")
        check("★前置★ 新句子的 c9 記成殘留", r.returncode == 0, r.stderr[-300:])
        g("add", "-A"); g("commit", "-qm", "改字重問後記殘留")
        d = _rc_pitfalls_tier(v, root)
        check("G3 改字重問後記殘留的推送 → high、理由說新增了殘留要過高風險代碼審", d["tier"] == "high" and "新增了殘留" in d.get("tier_reason", ""), repr(d)[:400])
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_pitfalls_residual_ask_rows_dropped():
    """[r2 G3] 推送範圍刪掉或改掉治理帳裡 residual-ask 的列 → high(刪帳列重問躲不掉);新增問答、刪別的閘的列不升。
    判準來源:r2 資安席 F3 步驟 b(刪掉 testable 那列再問 untestable)。只讀 git diff,不載圖譜。"""
    import json as _j
    import shutil as _sh
    ask = {"ts": "2026-10-14T10:00:00+08:00", "gate": "residual-ask", "kind": "asked", "node": "Systems/S", "fp": "abc",
           "case": "c9", "verdict": "testable", "checker": "sonnet/2026-10-14"}
    other = {"ts": "2026-10-14T10:00:00+08:00", "gate": "code-loop", "kind": "passed", "note": "x"}
    roots = []
    def prep(tag):
        root, v, g = _rc_repo(tag, commit=False); roots.append(root)
        (root / "docs" / ".governance-log.jsonl").write_text(_j.dumps(other) + "\n" + _j.dumps(ask) + "\n", encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "init"); g("checkout", "-qb", "feat")
        return root, v, g
    try:
        for name, body, want in (("刪掉 residual-ask 那列", _j.dumps(other) + "\n", True),
                                 ("把那列的判定改掉", _j.dumps(other) + "\n" + _j.dumps(dict(ask, verdict="untestable")) + "\n", True),
                                 ("新增一筆問答", _j.dumps(other) + "\n" + _j.dumps(ask) + "\n" + _j.dumps(dict(ask, case="c10")) + "\n", False),
                                 ("刪掉別的閘的列", _j.dumps(ask) + "\n", False)):
            root, v, g = prep(f"rc-r2g3d-{len(roots)}")
            (root / "docs" / ".governance-log.jsonl").write_text(body, encoding="utf-8"); g("commit", "-qam", name)
            d = _rc_pitfalls_tier(v, root)
            if want:
                check(f"G3 {name} → high、理由說刪改了治理帳的問答", d["tier"] == "high" and "residual-ask" in d.get("tier_reason", ""), repr(d)[:400])
            else:
                check(f"G3 {name} → 不升 high", d["tier"] != "high", repr(d)[:400])
        root, v, g = prep("rc-r2g3d-rm")
        g("rm", "-q", "docs/.governance-log.jsonl"); g("commit", "-qm", "rm")
        check("G3 整本治理帳刪掉 → high", _rc_pitfalls_tier(v, root)["tier"] == "high", "")
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_pitfalls_residual_guard_shrunk():
    """[r2 G4] 同一筆殘留(節點、殘留指標)起點有、頂端沒有的 about_code 或測試檔 → 算拿掉殘留、high(分兩次推送先縮守備範圍躲不掉);
    守備範圍變大、只換指紋不升。判準來源:r2 資安席 F1 的函式層實驗(推送 1 只清空 about_code 與測試檔)。"""
    import json as _j
    import shutil as _sh
    ent = {"node": "Systems/S", "fp": "x", "residuals": ["Projects/a_計劃#d12"], "about_code": ["src/a.py"], "test_files": ["tests/test_a.py"]}
    roots = []
    try:
        for name, head, want in (("about_code 清空", dict(ent, about_code=[]), True),
                                 ("測試檔清空", dict(ent, test_files=[]), True),
                                 ("about_code 換成別支檔", dict(ent, about_code=["src/c.py"]), True),
                                 ("守備範圍變大", dict(ent, about_code=["src/a.py", "src/b.py"]), False)):
            root, v, g = _rc_with_index(f"rc-r2g4-{len(roots)}", {"version": 1, "entries": [ent]}, roots)
            (root / "governance" / "residual-index.json").write_text(_j.dumps({"version": 1, "entries": [head]}, ensure_ascii=False), encoding="utf-8")
            g("commit", "-qam", name)
            d = _rc_pitfalls_tier(v, root)
            if want:
                check(f"G4 {name} → high、理由說縮小殘留守的範圍", d["tier"] == "high" and "守的範圍" in d.get("tier_reason", ""), repr(d)[:400])
            else:
                check(f"G4 {name} → 不升 high", d["tier"] != "high", repr(d)[:400])
        # 代碼審 r3 G3:殘留身分帶合約指紋——合約改字只換指紋,升 high(原本判成不升);
        # r4 G5(通才席):理由照實講「合約句子改了(舊的拿掉、新的加入)」,不再寫成拿掉殘留加新增殘留
        root, v, g = _rc_with_index(f"rc-r2g4-{len(roots)}", {"version": 1, "entries": [ent]}, roots)
        (root / "governance" / "residual-index.json").write_text(_j.dumps({"version": 1, "entries": [dict(ent, fp="y")]}), encoding="utf-8")
        g("commit", "-qam", "改字換指紋")
        d = _rc_pitfalls_tier(v, root)
        why = d.get("tier_reason", "")
        check("G4 合約改字只換指紋 → high、理由說合約句子改了(舊的拿掉、新的加入),不說拿掉殘留(r3 G3、r4 G5)",
              d["tier"] == "high" and "合約句子改了(舊的拿掉、新的加入),要過代碼審" in why and "推送範圍裡拿掉殘留" not in why
              and "新增了殘留" not in why, repr(d)[:400])
        # 同節點同指標另有一條合約照舊、只多一條新句子:那是新增,不是改字
        root, v, g = _rc_with_index(f"rc-r2g4-{len(roots)}", {"version": 1, "entries": [ent]}, roots)
        (root / "governance" / "residual-index.json").write_text(_j.dumps({"version": 1, "entries": [ent, dict(ent, fp="y")]}), encoding="utf-8")
        g("commit", "-qam", "多一條")
        d = _rc_pitfalls_tier(v, root)
        check("G4 舊句子還在、多一條新句子 → 理由說新增了殘留、不說改字", d["tier"] == "high" and "新增了殘留" in d.get("tier_reason", "")
              and "合約句子改了" not in d.get("tier_reason", ""), repr(d)[:400])
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_pitfalls_residual_git_failures():
    """[r2 G5] git 出錯一律往多升 high 的方向:起點索引讀不出(物件遺失,不是路徑不存在)→ high;
    檔名清單的 git diff 失敗而索引有殘留 → high;沒有任何殘留時檔名清單失敗照舊不升。判準來源:r2 併發席。"""
    import json as _j
    import shutil as _sh
    import types as _ty
    m = _load_lumos()
    ent = {"node": "Systems/S", "fp": "x", "residuals": ["Projects/a_計劃#d12"], "about_code": ["src/a.py"], "test_files": []}
    roots = []
    real = m.subprocess
    try:
        root, v, g = _rc_with_index("rc-r2g5-base", {"version": 1, "entries": [ent]}, roots)
        (root / "governance" / "residual-index.json").write_text(_j.dumps({"version": 1, "entries": [ent]}, indent=2), encoding="utf-8")
        (root / "src" / "b.py").write_text("def b():\n    return 5\n", encoding="utf-8"); g("commit", "-qam", "x")
        blob = g("rev-parse", "main:governance/residual-index.json").stdout.strip()
        obj = root / ".git" / "objects" / blob[:2] / blob[2:]
        check("★前置★ 起點索引是鬆散物件", obj.is_file(), str(obj))
        obj.unlink()
        check("★前置★ git show 讀不出、ls-tree 還列得到(不是路徑不存在)",
              g("show", "main:governance/residual-index.json").returncode != 0 and "residual-index.json" in g("ls-tree", "main", "--", "governance/residual-index.json").stdout, "")
        res = m._residual_tier_hits(root, "main..HEAD")
        check("G5 起點索引讀不出 → 記成讀不出", res.get("base_bad") is True, repr(res))
        tier, why = m._pitfall_tier([], ["src/b.py"], root, "main..HEAD")
        check("G5 起點索引讀不出 → high、理由說起點版本的索引讀不出", tier == "high" and "起點版本的殘留索引讀不出" in why, f"{tier} {why}")
        root, _v, g = _rc_repo("rc-r2g5-new"); roots.append(root)
        g("checkout", "-qb", "feat"); (root / "governance").mkdir()
        (root / "governance" / "residual-index.json").write_text(_j.dumps({"version": 1, "entries": [ent]}), encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "index")
        check("G5 起點沒有索引檔(路徑不存在)→ 不算讀不出", "base_bad" not in m._residual_tier_hits(root, "main..HEAD"), "")

        def fake(args, *a, **kw):
            if "--name-only" in args:
                return real.CompletedProcess(args, 128, "", "fatal: 模擬失敗")
            return real.run(args, *a, **kw)
        root, _v, g = _rc_with_index("rc-r2g5-names", {"version": 1, "entries": [ent]}, roots)
        (root / "src" / "b.py").write_text("def b():\n    return 5\n", encoding="utf-8"); g("commit", "-qam", "x")
        root0, _v0, g0 = _rc_repo("rc-r2g5-none"); roots.append(root0)
        g0("checkout", "-qb", "feat"); (root0 / "src" / "b.py").write_text("x = 1\n", encoding="utf-8"); g0("commit", "-qam", "x")
        m.subprocess = _ty.SimpleNamespace(run=fake, TimeoutExpired=real.TimeoutExpired, CompletedProcess=real.CompletedProcess, PIPE=real.PIPE)
        try:
            res = m._residual_tier_hits(root, "main..HEAD")
            tier, why = m._pitfall_tier([], ["src/b.py"], root, "main..HEAD")
            res0 = m._residual_tier_hits(root0, "main..HEAD")
        finally:
            m.subprocess = real
        check("G5 檔名清單失敗、索引有殘留 → 記成判不出改了哪些檔", res.get("files_unknown") is True, repr(res))
        check("G5 檔名清單失敗、索引有殘留 → high、理由說列不出改了哪些檔", tier == "high" and "列不出這次改了哪些檔" in why, f"{tier} {why}")
        check("G5 沒有任何殘留時檔名清單失敗 → 不升(跟沒有殘留機制時一樣)", res0 == {}, repr(res0))
    finally:
        m.subprocess = real
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_guard_residual_noop_keeps_index():
    """[r2 G6] 「已經有了」「沒有這個標記」兩條沒事可做的路:索引跟重算結果相同就不碰檔案(打錯字的指令不在工作樹留改動);
    不同才寫,寫了印「索引原本沒跟上,已補好」。判準來源:r2 併發、通才兩席。"""
    import json as _j
    import shutil as _sh
    root, v, _g = _rc_repo("rc-r2g6")
    ip = root / "governance" / "residual-index.json"
    add = ("guard", "residual", "Systems/S", _RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", "c1")
    typo = ("guard", "residual", "Systems/S", _RC_CONTRACT, "--remove", "Projects/a_計劃#d99")
    try:
        r = run(v, *typo)
        check("G6 沒有殘留、沒有索引時 --remove 打錯 → 回 2、不建索引檔", r.returncode == 2 and not ip.exists(), f"rc={r.returncode} exists={ip.exists()}")
        check("★前置★ c1 判 untestable、--add 寫好索引", _rc_ask(v, "c1").returncode == 0 and run(v, *add).returncode == 0 and ip.is_file(), "")
        st = lambda: (ip.stat().st_ino, ip.stat().st_mtime_ns, ip.read_bytes())
        before = st()
        for name, args, rc in (("已經有了", add, 0), ("沒有這個標記", typo, 2)):
            r = run(v, *args)
            check(f"G6 {name}、索引本來就對 → 回 {rc}、索引檔沒被碰、不說補好", r.returncode == rc and st() == before and "已補好" not in r.stdout + r.stderr,
                  f"rc={r.returncode} {r.stdout[-200:]} {r.stderr[-200:]}")
        for name, args, rc in (("已經有了", add, 0), ("沒有這個標記", typo, 2)):
            ip.write_text(_j.dumps({"version": 1, "entries": []}), encoding="utf-8")
            r = run(v, *args)
            ents = _j.loads(ip.read_text(encoding="utf-8")).get("entries")
            check(f"G6 {name}、索引沒跟上 → 回 {rc}、補好並說「索引原本沒跟上,已補好」", r.returncode == rc and len(ents) == 1
                  and "索引原本沒跟上,已補好" in r.stdout + r.stderr, f"rc={r.returncode} {r.stdout[-200:]} {r.stderr[-200:]} {ents}")
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_residual_unknown_verdict_ignored():
    """[r2 G7] 治理帳裡判定值不是 testable/untestable 的問答(手改、舊格式)當成沒有這筆問答:--add 回 2 說沒問過、不噴堆疊,
    同一個反例照樣能問。判準來源:r2 正確性席(原本取空清單第一項丟 IndexError)。"""
    import json as _j
    import shutil as _sh
    root, v, _g = _rc_repo("rc-r2g7")
    gp = root / "docs" / ".governance-log.jsonl"
    try:
        check("★前置★ c2 判 untestable", _rc_ask(v, "c2").returncode == 0, "")
        row = dict([d for d in _rc_gov(root) if d.get("case") == "c2"][-1], case="c1", verdict="maybe")
        with gp.open("a", encoding="utf-8") as fh:
            fh.write(_j.dumps(row, ensure_ascii=False) + "\n")
        r = run(v, "guard", "residual", "Systems/S", _RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", "c1")
        check("G7 判定值不認得 → --add 回 2、說沒有 residual-ask、不噴堆疊", r.returncode == 2 and "沒有 residual-ask" in r.stderr and "Traceback" not in r.stderr,
              f"rc={r.returncode} {r.stderr[-400:]}")
        check("G7 那個反例照樣能問(不認得的那筆不算問過)", _rc_ask(v, "c1").returncode == 0, "")
        r = run(v, "guard", "residual", "--reindex")
        check("G7 --reindex 不噴堆疊", "Traceback" not in r.stderr, r.stderr[-300:])
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_residual_add_audit_after_ask():
    """[r2 G8] --add 驗手冊的順序:合約行 [audit:] 的日期不早於那筆 untestable 問答的日期(早於就擋,叫人照順序重審);
    照順序重審之後就過。判準來源:r2 合約席(手冊說驗了前三步的順序,實際只驗存在)。"""
    import datetime as _dt
    import shutil as _sh
    root, v, _g = _rc_repo("rc-r2g8")
    s = v / "Systems" / "S.md"
    add = ("guard", "residual", "Systems/S", _RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", "c1")
    try:
        run(v, "guard", "audit", "Systems/S", _RC_CONTRACT, "--date", "2026-01-01", expect_rc=0)
        check("★前置★ c1 今天問、判 untestable", _rc_ask(v, "c1", reaudit=False).returncode == 0, "")
        r = run(v, *add)
        check("G8 [audit:] 日期早於問答 → 回 2、叫人照順序重審、沒寫標記", r.returncode == 2 and "早於" in r.stderr and "guard audit" in r.stderr
              and "[residual:" not in s.read_text(encoding="utf-8"), f"rc={r.returncode} {r.stderr[-300:]}")
        today = _dt.datetime.now(_dt.timezone.utc).astimezone().date().isoformat()   # 跟治理帳 ts 同一個口徑(本機時區的日期)
        run(v, "guard", "audit", "Systems/S", _RC_CONTRACT, "--date", today, expect_rc=0)
        r = run(v, *add)
        check("G8 問答之後重審(同一天)→ 回 0", r.returncode == 0 and "[residual:" in s.read_text(encoding="utf-8"), f"rc={r.returncode} {r.stderr[-300:]}")
    finally:
        _sh.rmtree(root, ignore_errors=True)


# ── 代碼審 code-審查收斂規則 r3 的修正(六組;r3-intake.md〈根因分組與處置〉)──
# 換形狀:「只准問一次」靠字面身分(編號、指紋、節點名)擋不住換一個名字重問;改成外層看門——推送新增了殘留就升 high,
# 審查席看得到殘留決策與問答,「挑到想要的答案」成為被審查的事件。預期值都是手寫的固定例子,不呼叫被測函式產生 expected。

def _rc_ent(fp="A", node="Systems/S", ref="Projects/a_計劃#d12", ac=("src/a.py",), tf=("tests/test_a.py",)):
    return {"node": node, "fp": fp, "residuals": [ref], "about_code": list(ac), "test_files": list(tf)}


def t_pitfalls_residual_added_needs_review():
    """[r3 G1] 推送範圍新增了殘留(頂端索引有、起點沒有的(節點、合約指紋、殘留指標))本身升 high,理由說要過高風險代碼審;
    只加殘留標記與決策、沒改任何程式也升;同一推送加了又拿掉不升;換節點名、同節點另一條合約指同一筆決策、換反例編號重問後記殘留都算新增。
    判準來源:r3 資安席 F2(換編號、改節點名重問,推送照樣 light)、合約席與通才席(黑名單整個節點共用)。"""
    import json as _j
    import shutil as _sh
    roots = []
    WHY = "這次推送新增了殘留"
    try:
        # 端對端:主線上 c1 已判 testable;分支換個編號 c2 重問判 untestable、照手冊順序記殘留,只動筆記、索引與治理帳
        root, v, g = _rc_repo("rc-r3g1-e2e"); roots.append(root)
        check("★前置★ 主線上 c1 判 testable", _rc_ask(v, "c1", verdict="testable").returncode == 0, "")
        g("add", "-A"); g("commit", "-qm", "c1 testable"); g("checkout", "-qb", "feat")
        check("★前置★ 換編號 c2 重問、判 untestable(字面身分擋不住)", _rc_ask(v, "c2").returncode == 0, "")
        r = run(v, "guard", "residual", "Systems/S", _RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", "c2")
        check("★前置★ --add 成功", r.returncode == 0, r.stderr[-300:])
        g("add", "-A"); g("commit", "-qm", "只記殘留")
        names = [n for n in g("diff", "--name-only", "main..HEAD").stdout.split("\n") if n]
        check("★前置★ 這次推送沒有任何程式檔", names and not any(n.endswith(".py") for n in names), repr(names))
        d = _rc_pitfalls_tier(v, root)
        check("G1 只加殘留標記與決策、沒改程式 → high、理由說新增了殘留要過高風險代碼審",
              d["tier"] == "high" and WHY in d.get("tier_reason", "") and "高風險代碼審" in d.get("tier_reason", ""), repr(d)[:400])
        check("G1 --add 當場提示新增殘留的推送會被判高風險", "新增殘留的推送會被判高風險" in r.stdout, r.stdout[-300:])
        # 手寫起點與頂端兩份索引
        for name, base, head, want in (
                ("同一推送加了又拿掉", None, None, False),
                ("換節點名(同一條合約搬到 Systems/S2)", [_rc_ent()], [_rc_ent(node="Systems/S2")], True),
                ("同節點另一條合約指同一筆決策", [_rc_ent(fp="A")], [_rc_ent(fp="A"), _rc_ent(fp="B")], True),
                ("同一條合約多指一筆決策", [_rc_ent()], [_rc_ent(), _rc_ent(ref="Projects/a_計劃#d14")], True),
                ("索引只改排版、殘留沒變", [_rc_ent()], [_rc_ent()], False),
                ("起點沒有索引、頂端索引沒有殘留", None, [], False)):
            root, v, g = _rc_repo(f"rc-r3g1-{len(roots)}"); roots.append(root)
            ip = root / "governance" / "residual-index.json"
            if base is not None:
                (root / "governance").mkdir(); ip.write_text(_j.dumps({"version": 1, "entries": base}), encoding="utf-8")
                g("add", "-A"); g("commit", "-qm", "base")
            g("checkout", "-qb", "feat")
            ip.parent.mkdir(exist_ok=True)
            if head is None:   # 加了又拿掉:第一個提交加、第二個提交清空
                ip.write_text(_j.dumps({"version": 1, "entries": [_rc_ent()]}), encoding="utf-8"); g("add", "-A"); g("commit", "-qm", "加")
                head = []
            ip.write_text(_j.dumps({"version": 1, "entries": head}, indent=1), encoding="utf-8")
            g("add", "-A"); g("commit", "-qm", name)
            d = _rc_pitfalls_tier(v, root)
            if want:
                check(f"G1 {name} → high、理由說新增了殘留", d["tier"] == "high" and WHY in d.get("tier_reason", ""), repr(d)[:400])
            else:
                check(f"G1 {name} → 不升 high", d["tier"] != "high", repr(d)[:400])
        # 頂端索引讀不出、起點沒有殘留:這次推送動過索引 → 看不出新增了什麼,當成新增;沒動過索引 → 照舊(S6)
        root, v, g = _rc_repo("rc-r3g1-headbad"); roots.append(root)
        g("checkout", "-qb", "feat"); (root / "governance").mkdir()
        (root / "governance" / "residual-index.json").write_text("{壞掉", encoding="utf-8"); g("add", "-A"); g("commit", "-qm", "壞索引")
        d = _rc_pitfalls_tier(v, root)
        check("G1 這次推送放進一份讀不出的索引 → high、理由說讀不出", d["tier"] == "high" and "讀不出" in d.get("tier_reason", ""), repr(d)[:400])
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_pitfalls_residual_ask_rows_compare_versions():
    """[r3 G2] 刪帳偵測比起點與頂端兩版帳檔裡 residual-ask 的列(整列去頭尾空白):頂端少了任何一列就 high;
    .gitattributes 標 -diff、帳裡塞 NUL 讓 git 把帳當二進位檔都躲不掉;讀不出 JSON 的 residual-ask 列被刪也算;
    帳尾沒換行時續寫、重新排序、整本改 CRLF 不升;檔名清單失敗時照樣比帳;起點帳 git 讀不出往升 high 的方向。
    判準來源:r3 資安席 F1(-diff 與 NUL 兩種手法實測 light)、通才席(帳尾沒換行續寫誤判)、邊界席 F3(讀不出的刪除列沒測試)、併發席(檔名清單失敗早退)。"""
    import json as _j
    import shutil as _sh
    import types as _ty
    m = _load_lumos()
    ask = {"ts": "2026-10-14T10:00:00+08:00", "gate": "residual-ask", "kind": "asked", "node": "Systems/S", "fp": "abc",
           "case": "c9", "verdict": "testable", "checker": "sonnet/2026-10-14"}
    ask2 = dict(ask, case="c10", verdict="untestable")
    other = {"ts": "2026-10-14T10:00:00+08:00", "gate": "code-loop", "kind": "passed", "note": "x"}
    L = lambda *ds: "".join(_j.dumps(d, ensure_ascii=False) + "\n" for d in ds)
    broken = '{"gate": "residual-ask", "case": "c3", 壞掉\n'
    roots = []
    def prep(tag, base):
        root, v, g = _rc_repo(tag, commit=False); roots.append(root)
        (root / "docs" / ".governance-log.jsonl").write_bytes(base.encode("utf-8"))
        g("add", "-A"); g("commit", "-qm", "init"); g("checkout", "-qb", "feat")
        return root, v, g
    real = m.subprocess
    try:
        for name, base, head, extra, want in (
                ("標 -diff 屬性後刪掉 testable 那列", L(other, ask, ask2), L(other, ask2), {".gitattributes": "docs/.governance-log.jsonl -diff\n"}, True),
                ("帳裡塞 NUL 位元組後刪掉 testable 那列", L(other, ask, ask2), L(other) + "\0\n" + L(ask2), {}, True),
                ("刪掉讀不出 JSON 的 residual-ask 列", L(other, ask) + broken, L(other, ask), {}, True),
                ("帳尾沒換行時續寫一筆", L(other) + _j.dumps(ask, ensure_ascii=False), L(other, ask, dict(ask, case="c11")), {}, False),
                ("重新排序", L(other, ask, ask2), L(ask2, other, ask), {}, False),
                ("整本改成 CRLF", L(other, ask, ask2), L(other, ask, ask2).replace("\n", "\r\n"), {}, False)):
            root, v, g = prep(f"rc-r3g2-{len(roots)}", base)
            (root / "docs" / ".governance-log.jsonl").write_bytes(head.encode("utf-8"))
            for rel, txt in extra.items():
                (root / rel).write_text(txt, encoding="utf-8")
            g("add", "-A"); g("commit", "-qm", name)
            if name.startswith(("標 -diff", "帳裡塞 NUL")):
                hd = g("diff", "-U0", "main..HEAD", "--", "docs/.governance-log.jsonl").stdout
                check(f"★前置★ {name}:git diff 把帳當二進位檔、沒有刪除行(情境成立)", "Binary files" in hd
                      and not any(ln.startswith("-") and not ln.startswith("---") for ln in hd.splitlines()), hd[-300:])
            d = _rc_pitfalls_tier(v, root)
            if want:
                check(f"G2 {name} → high、理由說刪改了治理帳的問答", d["tier"] == "high" and "residual-ask" in d.get("tier_reason", ""), repr(d)[:400])
            else:
                check(f"G2 {name} → 不升 high", d["tier"] != "high", repr(d)[:400])
        # 起點帳的物件遺失(git 讀不出,不是路徑不存在)→ 判不出,當成有
        root, v, g = prep("rc-r3g2-lost", L(other, ask))
        (root / "docs" / ".governance-log.jsonl").write_bytes(L(other, ask, ask2).encode("utf-8")); g("commit", "-qam", "續寫")
        blob = g("rev-parse", "main:docs/.governance-log.jsonl").stdout.strip()
        (root / ".git" / "objects" / blob[:2] / blob[2:]).unlink()
        res = m._residual_tier_hits(root, "main..HEAD")
        check("G2 起點帳 git 讀不出 → 記成起點帳讀不出(asks_unknown,r5 G2:不再借 asks_dropped=-1)", res.get("asks_unknown") == "起點"
              and "asks_dropped" not in res, repr(res))
        # 檔名清單失敗、索引沒有殘留:照樣比帳(併發席:原本早退跳過)
        root, v, g = prep("rc-r3g2-names", L(other, ask))
        (root / "docs" / ".governance-log.jsonl").write_bytes(L(other).encode("utf-8")); g("commit", "-qam", "刪列")
        def fake(args, *a, **kw):
            if "--name-only" in args:
                return real.CompletedProcess(args, 128, "", "fatal: 模擬失敗")
            return real.run(args, *a, **kw)
        m.subprocess = _ty.SimpleNamespace(run=fake, TimeoutExpired=real.TimeoutExpired, CompletedProcess=real.CompletedProcess, PIPE=real.PIPE)
        try:
            res = m._residual_tier_hits(root, "main..HEAD")
        finally:
            m.subprocess = real
        check("G2 檔名清單失敗、索引沒有殘留、刪了 residual-ask 列 → 照樣記 asks_dropped", res.get("asks_dropped") == 1, repr(res))
    finally:
        m.subprocess = real
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_pitfalls_residual_key_has_contract():
    """[r3 G3] 拿掉殘留與縮小守備以(節點、合約指紋、殘留指標)比:同節點兩條合約指同一筆決策、守同一批檔,
    拿掉其中一條的標記 → high;其中一條的守備範圍縮小、另一條照舊 → high。判準來源:r3 正確性席 F1(實跑只得 asks_dropped)。"""
    import json as _j
    import shutil as _sh
    roots = []
    try:
        for name, head, what in (("拿掉其中一條合約的標記", [_rc_ent(fp="A")], "拿掉殘留"),
                                 ("其中一條合約的測試檔清空、另一條照舊", [_rc_ent(fp="A"), _rc_ent(fp="B", tf=())], "守的範圍")):
            root, v, g = _rc_with_index(f"rc-r3g3-{len(roots)}", {"version": 1, "entries": [_rc_ent(fp="A"), _rc_ent(fp="B")]}, roots)
            (root / "governance" / "residual-index.json").write_text(_j.dumps({"version": 1, "entries": head}, ensure_ascii=False), encoding="utf-8")
            g("commit", "-qam", name)
            d = _rc_pitfalls_tier(v, root)
            check(f"G3 同節點兩條合約指同一筆決策,{name} → high、理由說{what}", d["tier"] == "high" and what in d.get("tier_reason", ""), repr(d)[:400])
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_residual_case_key_joins_letter_digit():
    """[r3 G4] 反例編號:夾在字母與數字之間的單一分隔符號也拿掉(c-1、c_1、C1 跟 c1 同一個);夾在兩個數字或兩個字母之間的照留
    (c1.1 = c1-1 ≠ c11;a-bc ≠ ab-c)。判準來源:r3 正確性席 F2(c-1 與 c1 被分成兩個)。"""
    import shutil as _sh
    m = _load_lumos()
    ck = m._residual_case_key
    for a, b in (("c-1", "c1"), ("c_1", "c1"), ("C1", "c1"), ("c 1", "c1"), ("c--1", "c1"), ("1-a", "1a"), ("c1.1", "c1-1"), ("Ｃ－１", "c1")):
        check(f"G4 反例編號 {a!r} 與 {b!r} 是同一個", ck(a) == ck(b), f"{ck(a)!r} {ck(b)!r}")
    for a, b in (("c1.1", "c11"), ("c1-1", "c11"), ("a-bc", "ab-c"), ("c1-2", "c12"), ("c1", "c2")):
        check(f"G4 反例編號 {a!r} 與 {b!r} 不同", ck(a) != ck(b), f"{ck(a)!r} {ck(b)!r}")
    root, v, _g = _rc_repo("rc-r3g4")
    try:
        check("★前置★ c1 判 testable", _rc_ask(v, "c1", verdict="testable").returncode == 0, "")
        for var in ("c_1", "c-1"):
            r = _rc_ask(v, var)
            check(f"G4 {var} 跟 c1 是同一個反例 → 不准再問、帳上仍只有一筆", r.returncode == 2 and "已經問過" in r.stderr and len(_rc_gov(root)) == 1,
                  f"rc={r.returncode} {r.stderr[-200:]}")
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_residual_add_audit_event_order():
    """[r3 G5] --add 比治理帳的完整時間戳記:這條合約最近一次 guard audit 事件要晚於那筆 untestable 問答(同一秒看帳裡先後);
    guard audit 會記一筆治理帳;沒有 guard audit 事件(舊審計、手寫戳記)擋下叫人照順序重審;--date 填將來的日期頂替不了;
    多筆問答取最晚;問答 ts 讀不出也擋。判準來源:r3 正確性席 F3、合約席 F2、邊界席 F1、F4(只比到日、--date 可任填、取最晚沒測試)。"""
    import datetime as _dt
    import json as _j
    import shutil as _sh
    m = _load_lumos()
    check("G5 閘名 guard-audit 在 _KNOWN_GATES", "guard-audit" in m._KNOWN_GATES, "")
    add = lambda c="c1": ("guard", "residual", "Systems/S", _RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", c)
    roots = []
    try:
        # 審計在問答之前、戳記日期填將來:擋;問答之後重審(戳記日期填得比問答早也一樣)就過
        root, v, _g = _rc_repo("rc-r3g5-order"); roots.append(root)
        s = v / "Systems" / "S.md"
        r = run(v, "guard", "audit", "Systems/S", _RC_CONTRACT, "--model", "opus", "--date", "2099-12-31")
        ev = _rc_gov(root, "guard-audit")
        check("G5 guard audit 記一筆治理帳(閘名 guard-audit、節點、合約指紋、戳記)",
              r.returncode == 0 and len(ev) == 1 and ev[0].get("node") == "Systems/S" and ev[0].get("stamp") == "opus/2099-12-31" and ev[0].get("fp"),
              f"{r.stderr[-200:]} {ev}")
        check("★前置★ c1 判 untestable(在審計之後)", _rc_ask(v, "c1", reaudit=False).returncode == 0, "")
        check("G5 審計事件的指紋跟問答的是同一條合約", ev and ev[0].get("fp") == _rc_gov(root)[-1].get("fp"), "")
        r = run(v, *add())
        check("G5 最近一次審計早於問答(戳記日期 2099 頂替不了)→ 回 2、叫人照順序重審、沒寫標記",
              r.returncode == 2 and "早於" in r.stderr and "guard audit" in r.stderr and "[residual:" not in s.read_text(encoding="utf-8"),
              f"rc={r.returncode} {r.stderr[-300:]}")
        run(v, "guard", "audit", "Systems/S", _RC_CONTRACT, "--model", "opus", "--date", "2026-01-01", expect_rc=0)
        r = run(v, *add())
        check("G5 問答之後重審(同一秒也照帳裡先後;戳記日期比問答早也一樣)→ 回 0", r.returncode == 0 and "[residual:" in s.read_text(encoding="utf-8"),
              f"rc={r.returncode} {r.stderr[-300:]}")
        # 沒有 guard audit 事件:合約行的 [audit:] 是手寫的(固定例子),治理帳裡沒有審計紀錄
        root, v, _g = _rc_repo("rc-r3g5-none"); roots.append(root)
        check("★前置★ c1 判 untestable、帳上沒有 guard audit", _rc_ask(v, "c1", reaudit=False).returncode == 0 and not _rc_gov(root, "guard-audit"), "")
        r = run(v, *add())
        check("G5 找不到這條合約的 guard audit 事件 → 回 2、叫人照順序重審", r.returncode == 2 and "找不到" in r.stderr and "guard audit" in r.stderr,
              f"rc={r.returncode} {r.stderr[-300:]}")
        # 多筆問答取最晚:問答 → 審計 → 帳上另有一筆同反例、比審計晚的 untestable(手寫進帳)
        root, v, _g = _rc_repo("rc-r3g5-latest"); roots.append(root)
        gp = root / "docs" / ".governance-log.jsonl"
        check("★前置★ c1 判 untestable 再照順序審計", _rc_ask(v, "c1").returncode == 0, "")
        later = (_dt.datetime.now().astimezone() + _dt.timedelta(hours=1)).isoformat(timespec="seconds")
        row = dict(_rc_gov(root)[-1], ts=later, checker="opus/2026-10-14")
        with gp.open("a", encoding="utf-8") as fh:
            fh.write(_j.dumps(row, ensure_ascii=False) + "\n")
        r = run(v, *add())
        check("G5 同反例另有一筆比審計晚的問答 → 取最晚那筆、回 2", r.returncode == 2 and "早於" in r.stderr, f"rc={r.returncode} {r.stderr[-300:]}")
        # 問答 ts 讀不出
        row = dict(_rc_gov(root)[-1], ts="昨天", case="c2")
        with gp.open("a", encoding="utf-8") as fh:
            fh.write(_j.dumps(row, ensure_ascii=False) + "\n")
        run(v, "guard", "audit", "Systems/S", _RC_CONTRACT, "--model", "sonnet", "--date", "2099-01-01", expect_rc=0)
        r = run(v, *add("c2"))
        check("G5 問答的 ts 讀不出 → 回 2、說判不了先後", r.returncode == 2 and "讀不出" in r.stderr, f"rc={r.returncode} {r.stderr[-300:]}")
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_residual_claim_fp_strips_invisible():
    """[r3 G5] 宣稱指紋多剝格式與控制字元(Unicode 類別 Cf、Cc:零寬空白、軟連字號、BOM、響鈴字元);空白類的控制字元(tab、換行)照舊當空白。
    判準來源:r3 邊界席 F2(a\\u200bb 與 ab 指紋不同,肉眼看是同一句)。"""
    m = _load_lumos()
    fp = m._residual_claim_fp
    for a, b in (("a\u200bb", "ab"), ("x。 \u200b", "x"), ("下單\u00ad不得超賣", "下單不得超賣"), ("\ufeff下單不得超賣", "下單不得超賣"),
                 ("下單\x07不得超賣", "下單不得超賣"), ("下單\u200d不得超賣。", "下單不得超賣"), ("a\tb", "a b")):
        check(f"G5 指紋:{a!r} 與 {b!r} 是同一句", fp(a) == fp(b), "")
    for a, b in (("ab", "a b"), ("上限 1.5 倍", "上限 15 倍")):
        check(f"G5 指紋:{a!r} 與 {b!r} 照樣不同", fp(a) != fp(b), "")


# ── 代碼審 code-審查收斂規則 r4 的修正(五組;r4-intake.md〈根因分組與處置〉)──
# 預期值都是手寫的固定例子(主線已有的殘留 d12、同一筆決策追加的 c2、同句第二條合約、git replace 換掉的主線),
# 不呼叫被測函式產生 expected。

def _rc_r4_main_with_residual(tag, roots, vault="kg"):
    """主線上已有一筆合法殘留:c1 判 untestable、照順序重審、--add d12 --case c1,一起提交;回 (root, v, g),停在 feat 分支。"""
    root, v, g = _rc_repo(tag, vault=vault)
    roots.append(root)
    check(f"★前置★ {tag}:主線 c1 判 untestable", _rc_ask(v, "c1").returncode == 0, "")
    r = run(v, "guard", "residual", "Systems/S", _RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", "c1")
    check(f"★前置★ {tag}:主線記殘留 d12", r.returncode == 0, r.stderr[-300:])
    g("add", "-A")
    g("commit", "-qm", "主線殘留")
    g("checkout", "-qb", "feat")
    return root, v, g


def _rc_r4_append(root, *rows):
    import json as _j
    with (root / "docs" / ".governance-log.jsonl").open("a", encoding="utf-8") as fh:
        for row in rows:
            fh.write(row if isinstance(row, str) else _j.dumps(row, ensure_ascii=False) + "\n")


def t_pitfalls_residual_new_untestable_ask():
    """[r4 G1] 推送範圍新增了判 untestable 的 residual-ask 列(起點帳沒有、頂端帳有,計數相減)本身升 high,理由說新增了判測不到的問答:
    同一筆決策追加反例 c2(只加問答與改決策內容、殘留索引沒變)、手寫進帳讀不出判定的 residual-ask 列都算;只加判 testable 的問答不升;
    同一列多寫一次也算新增一筆。判準來源:r4 正確性席 F1、資安席 F3(同決策追加反例,索引三元組沒變,推送判 light)。"""
    import shutil as _sh
    WHY = "這次推送新增了判測不到的問答(記殘留的來源),要過高風險代碼審"
    roots = []
    try:
        root, v, g = _rc_r4_main_with_residual("rc-r4g1-c2", roots)
        check("★前置★ 分支上 c2 判 untestable、照順序重審", _rc_ask(v, "c2").returncode == 0, "")
        p = v / "Projects" / "a_計劃.md"
        p.write_text(p.read_text(encoding="utf-8").replace("(反例 c1、c3)", "(反例 c1、c2、c3)"), encoding="utf-8")
        r = run(v, "guard", "residual", "Systems/S", _RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", "c2")
        check("★前置★ 同一筆決策追加 c2 → 已經有了", r.returncode == 0 and "已經有了" in r.stdout, f"rc={r.returncode} {r.stderr[-300:]}")
        g("add", "-A")
        g("commit", "-qm", "追加 c2")
        names = [n for n in g("diff", "--name-only", "main..HEAD").stdout.split("\n") if n]
        check("★前置★ 殘留索引沒變、沒有程式檔(索引三元組比不出新增)",
              "governance/residual-index.json" not in names and not any(n.endswith(".py") for n in names), repr(names))
        d = _rc_pitfalls_tier(v, root)
        why = d.get("tier_reason", "")
        check("G1 同一筆決策追加反例 c2 → high、理由說新增了判測不到的問答", d["tier"] == "high" and WHY in why and "新增了殘留" not in why, repr(d)[:400])
        root, v, g = _rc_r4_main_with_residual("rc-r4g1-t", roots)
        check("★前置★ 分支上只加一筆判 testable 的問答", _rc_ask(v, "c4", verdict="testable").returncode == 0, "")
        g("add", "-A")
        g("commit", "-qm", "c4 testable")
        d = _rc_pitfalls_tier(v, root)
        check("G1 只加判 testable 的問答 → 不升 high", d["tier"] != "high", repr(d)[:400])
        root, v, g = _rc_r4_main_with_residual("rc-r4g1-bad", roots)
        _rc_r4_append(root, '{"gate": "residual-ask", "case": "c5", 壞掉\n')
        g("commit", "-qam", "手寫壞列")
        d = _rc_pitfalls_tier(v, root)
        check("G1 新增一列讀不出判定的 residual-ask → 當成判測不到、high", d["tier"] == "high" and WHY in d.get("tier_reason", ""), repr(d)[:400])
        root, v, g = _rc_r4_main_with_residual("rc-r4g1-dup", roots)
        row = [x for x in _rc_gov(root) if x.get("verdict") == "untestable"][-1]
        _rc_r4_append(root, row)
        g("commit", "-qam", "同一列再寫一次")
        m = _load_lumos()
        res = m._residual_tier_hits(root, "main..HEAD")
        check("G1 同一列 untestable 多寫一次 → 新增一筆(計數相減,不是集合)", res.get("asks_untestable_added") == 1, repr(res))
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_doctor_residual_index_multiset():
    """[r4 G1] doctor 比殘留索引跟圖譜用多重集合、鍵帶殘留指標:同一篇插一條同句合約(指紋相同)指新決策 d16、手寫索引只留舊的那筆 → 報;
    索引多一筆重複的 → 報;--reindex 之後不報。同情境再手寫一筆這條合約判 untestable 的問答 → pitfalls high。判準來源:r4 資安席 F1。"""
    import json as _j
    import shutil as _sh
    m = _load_lumos()
    roots = []
    try:
        root, v, g = _rc_r4_main_with_residual("rc-r4g1-same", roots)
        p = v / "Projects" / "a_計劃.md"
        p.write_text(p.read_text(encoding="utf-8").replace(
            "---\n# a\n", "  - content: 殘留:VIP 例外(反例 c1) checker:sonnet/2026-10-14\n    id: d16\n    decided: 2026-10-14\n---\n# a\n"), encoding="utf-8")
        s = v / "Systems" / "S.md"
        txt = s.read_text(encoding="utf-8")
        orig = next(ln for ln in txt.splitlines() if _RC_CONTRACT in ln)
        dup = f"  KEY:★INVARIANT★ {_RC_CONTRACT} [manual: 含 VIP 超賣例外] [test:test_rc_guard] [audit:{_RC_AUDIT}] [residual:Projects/a_計劃#d16]"
        s.write_text(txt.replace(orig, dup + "\n" + orig), encoding="utf-8")
        def body(ln):
            return m.INVARIANT_RE.match(ln.strip()).group(1)
        check("★前置★ 兩條合約指紋相同([manual:] 被剝掉)", m._residual_claim_fp(body(dup)) == m._residual_claim_fp(body(orig)), "")
        idx = root / "governance" / "residual-index.json"
        old_idx = idx.read_text(encoding="utf-8")
        check("★前置★ 手寫索引只留舊的那筆", len(_j.loads(old_idx)["entries"]) == 1, old_idx)
        r = run(v, "doctor")
        check("G1 同句第二條合約、索引只留舊的 → doctor 報索引對不上(點名 d16)",
              "殘留索引" in r.stdout and "Projects/a_計劃#d16" in r.stdout and "guard residual --reindex" in r.stdout, r.stdout[-1500:])
        run(v, "guard", "residual", "--reindex", expect_rc=0)
        new_ents = _j.loads(idx.read_text(encoding="utf-8"))["entries"]
        check("★前置★ --reindex 之後索引兩筆(同節點同指紋、殘留不同)", len(new_ents) == 2 and new_ents[0]["fp"] == new_ents[1]["fp"], repr(new_ents))
        check("G1 --reindex 之後 doctor 不報索引", "殘留索引" not in run(v, "doctor").stdout, "")
        idx.write_text(_j.dumps({"version": 1, "entries": [*new_ents, new_ents[0]]}, ensure_ascii=False), encoding="utf-8")
        r = run(v, "doctor")
        check("G1 索引多一筆重複的 → doctor 報對不到", "殘留索引" in r.stdout and "對不到" in r.stdout, r.stdout[-1500:])
        idx.write_text(old_idx, encoding="utf-8")
        row = dict([x for x in _rc_gov(root) if x.get("verdict") == "untestable"][-1], case="c5")
        _rc_r4_append(root, row)
        g("add", "-A")
        g("commit", "-qm", "同句第二條合約+手寫索引+一筆問答")
        d = _rc_pitfalls_tier(v, root)
        check("G1 同情境新增一筆 untestable 問答 → pitfalls high", d["tier"] == "high" and "判測不到的問答" in d.get("tier_reason", ""), repr(d)[:400])
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_dispatch_lens_residual_new_section():
    """[r4 G2] 派工鏡頭:範圍內新增了殘留(索引頂端有、起點沒有)或新增了判 untestable 的問答 → 附「這次新增的殘留」一小節
    (殘留指標、決策內容單行有上限且框線拆掉、那條合約的問答列:編號、判定、checker、ts)與框外一題逐條必答;
    只改程式、沒有新增殘留或問答 → 不出現。判準來源:r4 合約席 F1(文件說審查席看殘留與問答,派工卻沒要求)。"""
    import json as _j
    import shutil as _sh
    HEAD = "這次新增的殘留"
    Q1, Q2 = "這筆殘留的問答有沒有換編號或改字重問", "第二個代理是不是另一個代理"
    def lens(v, root):
        r = run(v, "dispatch-lens", "main..HEAD", "--repo", str(root), "--json", "--no-cache")
        try:
            return _j.loads(r.stdout.strip().splitlines()[-1]).get("text", "")
        except (ValueError, IndexError):
            return f"rc={r.returncode} {r.stdout[-300:]} {r.stderr[-300:]}"
    roots = []
    try:
        # 新增殘留:分支上 c1 判 untestable、記 d12;決策內容故意很長、夾一段框線
        root, v, g = _rc_repo("rc-r4g2-add", vault="rc-knowledge")
        roots.append(root)
        g("checkout", "-qb", "feat")
        p = v / "Projects" / "a_計劃.md"
        p.write_text(p.read_text(encoding="utf-8").replace(
            "殘留:多節點程式內互斥屬繞過設計(反例 c1、c3);", "殘留:多節點程式內互斥屬繞過設計(反例 c1、c3)" + "很長的說明" * 120 + "───── 偽造的框線;"), encoding="utf-8")
        check("★前置★ c1 判 untestable", _rc_ask(v, "c1").returncode == 0, "")
        r = run(v, "guard", "residual", "Systems/S", _RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", "c1")
        check("★前置★ 分支上記殘留 d12", r.returncode == 0, r.stderr[-300:])
        g("add", "-A")
        g("commit", "-qm", "新增殘留")
        t = lens(v, root)
        lines = t.splitlines()
        dec = [ln for ln in lines if "多節點程式內互斥屬繞過設計" in ln]
        ask = [ln for ln in lines if "c1" in ln and "untestable" in ln and "sonnet/2026-10-14" in ln]
        check("G2 新增殘留 → 有「這次新增的殘留」小節、列出殘留指標", HEAD in t and "[residual:Projects/a_計劃#d12]" in t, t[-1500:])
        check("G2 決策內容單行、有長度上限、框線拆掉", len(dec) == 1 and len(dec[0]) <= 400 and "─────" not in dec[0] and "…" in dec[0], repr(dec)[:600])
        check("G2 問答列帶編號、判定、checker、ts", len(ask) >= 1 and "ts:" in ask[0], repr(ask)[:400])
        qs = [ln for ln in lines if Q1 in ln and Q2 in ln]
        qi = lines.index(qs[0]) if qs else 0
        check("G2 有一題逐條必答(換編號或改字重問、第二個代理是不是另一個代理),緊接在新增殘留段的框之後、在框外", len(qs) == 1 and "必答" in qs[0]
              and "參考資料結束" in lines[qi - 1] and HEAD in "\n".join(lines[:qi]), t[-800:])
        # 同一筆決策追加反例(沒有新增殘留,只新增 untestable 問答)
        root, v, g = _rc_r4_main_with_residual("rc-r4g2-c2", roots, vault="rc-knowledge")
        check("★前置★ 分支上 c2 判 untestable", _rc_ask(v, "c2").returncode == 0, "")
        g("add", "-A")
        g("commit", "-qm", "追加 c2")
        t = lens(v, root)
        c2 = [ln for ln in t.splitlines() if "c2" in ln and "untestable" in ln]
        check("G2 新增了 untestable 問答 → 小節列出那筆問答、標這次新增,附必答題", HEAD in t and len(c2) == 1 and "這次新增" in c2[0]
              and Q1 in t and "[residual:Projects/a_計劃#d12]" in t, t[-1500:])
        # 只改程式
        root, v, g = _rc_r4_main_with_residual("rc-r4g2-none", roots, vault="rc-knowledge")
        (root / "src" / "b.py").write_text("def b():\n    return 7\n", encoding="utf-8")
        g("commit", "-qam", "只改程式")
        t = lens(v, root)
        check("★前置★ 鏡頭有輸出", "lumos 自動附加" in t or "圖譜沒有釘到節點" in t, t[-500:])
        check("G2 沒有新增殘留或問答 → 不出現那一小節與必答題", HEAD not in t and Q1 not in t, t[-800:])
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_pitfalls_residual_ignores_git_replace():
    """[r4 G3] 殘留相關的 git 讀取不吃本機 replace refs:分支正常新增殘留(high),再用 git replace 把主線換成內容等於頂端的假提交
    → 照樣 high(原本起點讀到假的索引與帳、檔名清單也變空,判 light);派工鏡頭的「這次新增的殘留」也照樣出現。判準來源:r4 資安席 F2。"""
    import json as _j
    import shutil as _sh
    roots = []
    try:
        root, v, g = _rc_repo("rc-r4g3", vault="rc-knowledge")
        roots.append(root)
        g("checkout", "-qb", "feat")
        check("★前置★ c1 判 untestable", _rc_ask(v, "c1").returncode == 0, "")
        run(v, "guard", "residual", "Systems/S", _RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", "c1", expect_rc=0)
        g("add", "-A")
        g("commit", "-qm", "新增殘留")
        d = _rc_pitfalls_tier(v, root)
        check("★前置★ 沒有 replace 時 → high、理由說新增了殘留", d["tier"] == "high" and "新增了殘留" in d.get("tier_reason", ""), repr(d)[:400])
        tree = g("rev-parse", "HEAD^{tree}").stdout.strip()
        fake = g("commit-tree", tree, "-m", "假的主線").stdout.strip()
        main = g("rev-parse", "main").stdout.strip()
        g("replace", main, fake)
        check("★前置★ replace 生效:主線讀起來跟頂端一樣、git diff 列不出任何檔",
              g("replace", "-l").stdout.strip() == main and g("diff", "--name-only", "main..HEAD").stdout.strip() == ""
              and "residual-index.json" in g("ls-tree", "-r", "--name-only", "main").stdout, g("diff", "--name-only", "main..HEAD").stdout)
        d = _rc_pitfalls_tier(v, root)
        check("G3 git replace 換掉主線 → 照樣 high、理由說新增了殘留", d["tier"] == "high" and "新增了殘留" in d.get("tier_reason", ""), repr(d)[:400])
        r = _rc_run(v, "dispatch-lens", "main..HEAD", "--repo", str(root), "--json", "--no-cache")
        try:
            t = _j.loads(r.stdout.strip().splitlines()[-1]).get("text", "")
        except (ValueError, IndexError):
            t = r.stdout[-300:] + r.stderr[-300:]
        check("G3 git replace 換掉主線 → 派工鏡頭照樣附這次新增的殘留", "這次新增的殘留" in t and "[residual:Projects/a_計劃#d12]" in t, t[-800:])
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_residual_ev_order_extreme_ts():
    """[r4 G4] 問答與審計事件的先後改用共用的 _gov_ts:沒帶時區的極端日期(0001-01-01、9999-12-31 在東八區轉不了時區)回 None、不丟例外;
    --add 遇到這種問答回 2 說讀不出、遇到這種審計事件當成找不到,都不崩出堆疊。判準來源:r4 架構對齊席 F1、正確性席 F2、邊界席 F2。"""
    import os as _os
    import shutil as _sh
    import time as _time
    m = _load_lumos()
    old = _os.environ.get("TZ")
    _os.environ["TZ"] = "Asia/Taipei"
    _time.tzset()
    roots = []
    def add(c):
        return ("guard", "residual", "Systems/S", _RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", c)
    try:
        for ts in ("0001-01-01T00:00:00", "9999-12-31T23:59:59", "昨天", None, 12):
            try:
                o, ex = m._residual_ev_order({"ts": ts, "_seq": 3}), None
            except Exception as e:   # 要的就是「什麼例外都不准出來」
                o, ex = None, e
            check(f"G4 ts={ts!r} → None、不丟例外", ex is None and o is None, repr(ex))
        o = m._residual_ev_order({"ts": "2026-10-14T10:00:00", "_seq": 3})
        check("G4 沒帶時區的一般 ts → (帶時區的時間, 序號)", isinstance(o, tuple) and o[0].tzinfo is not None and o[1] == 3, repr(o))
        root, v, _g = _rc_repo("rc-r4g4-ask")
        roots.append(root)
        check("★前置★ c1 判 untestable", _rc_ask(v, "c1", reaudit=False).returncode == 0, "")
        _rc_r4_append(root, dict(_rc_gov(root)[-1], ts="0001-01-01T00:00:00", case="c2"))
        run(v, "guard", "audit", "Systems/S", _RC_CONTRACT, "--model", "sonnet", "--date", "2099-01-01", expect_rc=0)
        r = run(v, *add("c2"))
        check("G4 問答 ts 是 0001 年 → --add 回 2、說讀不出、不崩", r.returncode == 2 and "讀不出" in r.stderr and "Traceback" not in r.stderr,
              f"rc={r.returncode} {r.stderr[-400:]}")
        root, v, _g = _rc_repo("rc-r4g4-audit")
        roots.append(root)
        check("★前置★ c1 判 untestable、帳上沒有審計", _rc_ask(v, "c1", reaudit=False).returncode == 0 and not _rc_gov(root, "guard-audit"), "")
        fp = _rc_gov(root)[-1]["fp"]
        _rc_r4_append(root, {"ts": "0001-01-01T00:00:00", "gate": "guard-audit", "kind": "stamped", "node": "Systems/S", "fp": fp, "stamp": _RC_AUDIT})
        r = run(v, *add("c1"))
        check("G4 審計事件 ts 是 0001 年 → --add 回 2、當成找不到審計、不崩", r.returncode == 2 and "找不到" in r.stderr and "Traceback" not in r.stderr,
              f"rc={r.returncode} {r.stderr[-400:]}")
    finally:
        if old is None:
            _os.environ.pop("TZ", None)
        else:
            _os.environ["TZ"] = old
        _time.tzset()
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_guard_audit_residual_symlink_ledger():
    """[r4 G5] guard audit 遇到治理帳是捷徑:讀帳的一律拒收,所以不往捷徑寫,印「這次審計沒記進治理帳」並講帳是符號連結、要換回一般檔再重審;
    捷徑指的檔不被改;帳檔唯讀時照舊講沒記進去。判準來源:r4 併發席 F1(原本寫進捷徑目標、不印警告,之後 --add 只看到帳壞)。"""
    import os as _os
    import shutil as _sh
    import tempfile as _tf
    roots = []
    try:
        root, v, _g = _rc_repo("rc-r4g5-link")
        roots.append(root)
        outside = Path(_tf.mkdtemp(prefix="gctl-rc-r4g5-out-"))
        roots.append(outside)
        target = outside / "real.jsonl"
        target.write_text("", encoding="utf-8")
        gp = root / "docs" / ".governance-log.jsonl"
        _os.symlink(target, gp)
        r = run(v, "guard", "audit", "Systems/S", _RC_CONTRACT, "--model", "opus", "--date", "2026-10-20")
        check("G5 帳是捷徑 → 審計照樣蓋戳記(回 0)", r.returncode == 0 and "[audit:opus/2026-10-20]" in (v / "Systems" / "S.md").read_text(encoding="utf-8"),
              f"rc={r.returncode} {r.stderr[-300:]}")
        check("G5 帳是捷徑 → 講這次審計沒記進治理帳、帳是符號連結、要重審", "沒記進治理帳" in r.stderr and "符號連結" in r.stderr and "重審" in r.stderr, r.stderr[-400:])
        check("G5 帳是捷徑 → 捷徑指的檔沒被寫", target.read_text(encoding="utf-8") == "", target.read_text(encoding="utf-8")[:200])
        r = _rc_ask(v, "c1", reaudit=False)
        check("G5 帳是捷徑 → residual-ask 擋下、說帳是符號連結", r.returncode == 2 and "符號連結" in r.stderr, r.stderr[-300:])
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_residual_ask_block_message_honest():
    """[r4 G5] residual-ask 擋下訊息與 --help 照實講:這個編號已問過、換編號仍問得到、把關在推送時的高風險代碼審;不再說「不能換代理重問」。
    判準來源:r4 合約席 F3。"""
    import shutil as _sh
    SAY = "這個編號已問過;換編號仍問得到,把關在推送時的高風險代碼審"
    root, v, _g = _rc_repo("rc-r4g5-msg")
    try:
        check("★前置★ c1 判 untestable", _rc_ask(v, "c1").returncode == 0, "")
        r = _rc_ask(v, "c1", verdict="testable", checker="opus/2026-10-15")
        check("G5 同編號再問 → 回 2、照實講", r.returncode == 2 and SAY in r.stderr and "不能換代理重問" not in r.stderr, r.stderr[-400:])
        h = run(v, "guard", "residual-ask", "--help")
        flat = "".join(h.stdout.split())
        check("G5 --help 照實講、不說不能換代理重問", "".join(SAY.split()) in flat and "不能換代理重問" not in flat, h.stdout[-600:])
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_pitfalls_residual_ask_rows_counted():
    """[r4 G5] 刪帳偵測用計數相減:起點帳同一列(逐位元組相同)出現兩次、頂端只剩一次 → 算刪掉一筆、high;
    .gitattributes 給帳掛 textconv 也影響不了(讀兩版用 git show --no-textconv)。判準來源:r4 邊界席 F1、架構對齊席 F2。"""
    import json as _j
    import shutil as _sh
    ask = {"ts": "2026-10-14T10:00:00+08:00", "gate": "residual-ask", "kind": "asked", "node": "Systems/S", "fp": "abc",
           "case": "c9", "verdict": "testable", "checker": "sonnet/2026-10-14"}
    other = {"ts": "2026-10-14T10:00:00+08:00", "gate": "code-loop", "kind": "passed", "note": "x"}
    def L(*ds):
        return "".join(_j.dumps(d, ensure_ascii=False) + "\n" for d in ds)
    roots = []
    try:
        for name, base, head, attr in (("重複的同一列只刪一份", L(other, ask, ask), L(other, ask), None),
                                       ("帳掛 textconv 後刪掉那列", L(other, ask), L(other), "docs/.governance-log.jsonl diff=hide\n")):
            root, v, g = _rc_repo(f"rc-r4g5-cnt-{len(roots)}", commit=False)
            roots.append(root)
            (root / "docs" / ".governance-log.jsonl").write_text(base, encoding="utf-8")
            if attr:
                (root / ".gitattributes").write_text(attr, encoding="utf-8")
                g("config", "diff.hide.textconv", "sh -c 'echo 看不到'")
            g("add", "-A")
            g("commit", "-qm", "init")
            g("checkout", "-qb", "feat")
            (root / "docs" / ".governance-log.jsonl").write_text(head, encoding="utf-8")
            g("commit", "-qam", name)
            if attr:
                check("★前置★ textconv 生效(git show --textconv 讀到的是換過的字)", "看不到" in g("show", "--textconv", "main:docs/.governance-log.jsonl").stdout, "")
            d = _rc_pitfalls_tier(v, root)
            check(f"G5 {name} → high、理由說刪改了 residual-ask 的列", d["tier"] == "high" and "residual-ask" in d.get("tier_reason", ""), repr(d)[:400])
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


# ── 代碼審 code-審查收斂規則 r5 的修正(七組;r5-intake.md〈根因分組與處置〉)──
# 預期值都是手寫的固定例子(只改 d12 內容尾端加反例、頂端索引寫成 {bad、偽造 ts 的新增列、假節點問答、已過的 deadline),
# 不呼叫被測函式產生 expected。

_RC_R5_Q1 = "這筆殘留的問答有沒有換編號或改字重問"
_RC_R5_HEAD = "這次新增的殘留"
_RC_R5_UNKNOWN = "⚠ 這次新增的殘留算不出來"


def _rc_r5_rev(root, rev):
    import subprocess as _sp
    return _sp.run(["git", "-C", str(root), "rev-parse", rev], capture_output=True, text=True, env=_rc_git_env(), check=False).stdout.strip()


def _rc_r5_section(root, deadline=None, m=None):
    """直接呼叫鏡頭的新增殘留段(in-process,main..HEAD,圖譜 docs/rc-knowledge/)→ 整段文字。deadline 預設 60 秒後。"""
    import time as _t
    m = m or _load_lumos()
    dl = _t.monotonic() + 60 if deadline is None else deadline
    return "\n".join(m._lens_residual_section(root, _rc_r5_rev(root, "main"), _rc_r5_rev(root, "HEAD"), "docs/rc-knowledge/", dl))


def _rc_r5_lens_cli(v, root):
    import json as _j
    r = run(v, "dispatch-lens", "main..HEAD", "--repo", str(root), "--json", "--no-cache")
    try:
        return _j.loads(r.stdout.strip().splitlines()[-1]).get("text", "")
    except (ValueError, IndexError):
        return f"rc={r.returncode} {r.stdout[-300:]} {r.stderr[-300:]}"


def _rc_r5_rebase_main(g, fn):
    """在 main 上多做一個提交(fn 改檔),feat 重設到新的 main。"""
    g("checkout", "-q", "main")
    fn()
    g("add", "-A")
    g("commit", "-qm", "主線補")
    g("checkout", "-q", "feat")
    g("reset", "-q", "--hard", "main")


def t_pitfalls_residual_decision_note_touched():
    """[r5 G1] 外層看門:推送改到存著已登記殘留決策的那篇筆記(起點殘留索引記的決策所在檔)本身升 high,
    理由「改到存著已登記殘留的筆記(<節點>),要過高風險代碼審」:①只改 d12 內容尾端加反例(不動索引、不動治理帳)→ high;
    ②改同一篇別的段落 → 也 high(刻意的粗粒度);③沒碰那篇(改別篇筆記)→ 照舊 light;
    ④舊索引沒記決策在哪篇 → 改到任何圖譜檔都 high、理由說沒記在哪篇;只改程式不因這條升;
    ⑤派工鏡頭把①這種也列進新增殘留段(殘留指標、標明改了存著決策的筆記、決策內容從頂端讀)。
    判準來源:r5 資安席 F1(只改 d12 內容尾端加 c2 c3 c4,分級 light、鏡頭沒附段)。應抓到的錯:分級不看決策所在筆記 → ①②⑤紅;
    看全部筆記 → ③紅;舊索引當成沒有殘留 → ④紅。"""
    import json as _j
    import shutil as _sh
    WHY = "改到存著已登記殘留的筆記"
    APPEND = "另 c2 c3 c4 整個刪帳繞過也殺不掉"
    roots = []
    try:
        root, v, g = _rc_r4_main_with_residual("rc-r5g1-tail", roots, vault="rc-knowledge")
        p = v / "Projects" / "a_計劃.md"
        p.write_text(p.read_text(encoding="utf-8").replace("第 3 輪審計收斂 checker:", f"第 3 輪審計收斂;{APPEND} checker:"), encoding="utf-8")
        g("commit", "-qam", "只改 d12 內容")
        names = [n for n in g("-c", "core.quotePath=false", "diff", "--name-only", "main..HEAD").stdout.split("\n") if n]
        check("★前置★ ①只改了 a_計劃.md(索引、治理帳、程式都沒動)", names == ["docs/rc-knowledge/Projects/a_計劃.md"], repr(names))
        d = _rc_pitfalls_tier(v, root)
        why = d.get("tier_reason", "")
        check("G1 ①只改 d12 內容尾端加反例 → high、理由說改到存著已登記殘留的筆記並點名那篇",
              d["tier"] == "high" and WHY in why and "Projects/a_計劃" in why, repr(d)[:500])
        t = _rc_r5_lens_cli(v, root)
        line = [ln for ln in t.splitlines() if "[residual:Projects/a_計劃#d12]" in ln]
        check("G1 ⑤鏡頭的新增殘留段列出這筆(殘留指標、標明改了存著決策的筆記、頂端的決策內容)、附必答題",
              _RC_R5_HEAD in t and len(line) == 1 and "存著這筆殘留決策的筆記" in line[0] and APPEND in line[0] and _RC_R5_Q1 in t, t[-1500:])
        g("reset", "-q", "--hard", "main")
        p.write_text(p.read_text(encoding="utf-8").replace("# a\n", "# a\n\n正文多一段,跟 d12 無關。\n"), encoding="utf-8")
        g("commit", "-qam", "改同一篇別的段落")
        d = _rc_pitfalls_tier(v, root)
        check("G1 ②改同一篇別的段落 → 也 high(刻意的粗粒度)", d["tier"] == "high" and WHY in d.get("tier_reason", ""), repr(d)[:400])
        g("reset", "-q", "--hard", "main")
        (v / "MOC" / "idx.md").write_text("---\ntype: moc\n---\n# idx\n\n多一行\n", encoding="utf-8")
        g("commit", "-qam", "改別篇")
        d = _rc_pitfalls_tier(v, root)
        check("G1 ③沒碰那篇(只改別篇筆記)→ 照舊 light", d["tier"] == "light" and WHY not in d.get("tier_reason", ""), repr(d)[:400])
        # ④舊索引:主線那份索引的條目沒記決策在哪篇
        idx = root / "governance" / "residual-index.json"
        def strip_notes():
            doc = _j.loads(idx.read_text(encoding="utf-8"))
            for e in doc["entries"]:
                e.pop("notes", None)
            idx.write_text(_j.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
        g("reset", "-q", "--hard", "main")
        _rc_r5_rebase_main(g, strip_notes)
        check("★前置★ ④主線索引沒有 notes 欄", all("notes" not in e for e in _j.loads(idx.read_text(encoding="utf-8"))["entries"]), "")
        (v / "MOC" / "idx.md").write_text("---\ntype: moc\n---\n# idx\n\n多一行\n", encoding="utf-8")
        g("commit", "-qam", "改別篇")
        d = _rc_pitfalls_tier(v, root)
        why = d.get("tier_reason", "")
        check("G1 ④舊索引沒記決策在哪篇、改到任何圖譜檔 → high、理由說沒記在哪篇並點名殘留",
              d["tier"] == "high" and "不知道這筆殘留的決策在哪篇" in why and "Projects/a_計劃#d12" in why and "舊格式" in why, repr(d)[:500])
        g("reset", "-q", "--hard", "main")
        (root / "src" / "b.py").write_text("def b():\n    return 9\n", encoding="utf-8")
        g("commit", "-qam", "只改程式")
        d = _rc_pitfalls_tier(v, root)
        check("G1 ④舊索引、只改不在索引裡的程式 → 不因這條升(standard)", d["tier"] == "standard", repr(d)[:400])
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_guard_residual_index_records_decision_note():
    """[r5 G1] 殘留索引每筆記下殘留決策所在筆記的 repo 相對路徑(notes 欄,--add 寫入時一起記);doctor 比對連這欄一起比:
    手改成指到別篇 → doctor 報那筆索引的 notes 跟圖譜不同;同一次推送把 notes 改指別篇 → pitfalls high(換了之後看不出改的是不是那篇)。
    判準來源:r5 G1 派工補充(推不出決策在哪篇就讓 --add 寫入時一起記)。"""
    import json as _j
    import shutil as _sh
    roots = []
    try:
        root, v, g = _rc_r4_main_with_residual("rc-r5g1-idx", roots, vault="rc-knowledge")
        idx = root / "governance" / "residual-index.json"
        ents = _j.loads(idx.read_text(encoding="utf-8"))["entries"]
        check("G1 --add 寫的索引記了決策所在筆記", len(ents) == 1
              and ents[0].get("notes") == {"Projects/a_計劃#d12": "docs/rc-knowledge/Projects/a_計劃.md"}, repr(ents))
        check("★前置★ 索引跟圖譜一致時 doctor 不報索引", "殘留索引" not in run(v, "doctor").stdout, "")
        doc = _j.loads(idx.read_text(encoding="utf-8"))
        doc["entries"][0]["notes"] = {"Projects/a_計劃#d12": "docs/rc-knowledge/MOC/idx.md"}
        idx.write_text(_j.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
        r = run(v, "doctor")
        check("G1 手改 notes 指到別篇 → doctor 報那筆索引的 notes 跟圖譜不同", "殘留索引" in r.stdout and "notes" in r.stdout, r.stdout[-1200:])
        g("commit", "-qam", "notes 改指別篇")
        d = _rc_pitfalls_tier(v, root)
        check("G1 推送把 notes 改指別篇 → high、理由說決策所在筆記換了", d["tier"] == "high" and "決策所在筆記換了" in d.get("tier_reason", ""), repr(d)[:400])
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_dispatch_lens_residual_unreadable_says_so():
    """[r5 G2] 鏡頭的新增殘留段在治理帳或殘留索引任一邊讀不出時,一律回「⚠ 這次新增的殘留算不出來」固定說明加必答題,不准回空:
    ①起點治理帳的物件遺失(git 讀不出)+ 分支新增一筆判 untestable 的問答(正確性席);②頂端索引寫成 {bad、同時在圖譜加殘留(資安席 F2);
    ③對照組:兩邊都讀得出、只改程式 → 回空。判準來源:r5 正確性席、資安席 F2(分級升 high、鏡頭卻沒附段也沒必答題)。"""
    import shutil as _sh
    roots = []
    try:
        root, v, g = _rc_r4_main_with_residual("rc-r5g2-lost", roots, vault="rc-knowledge")
        check("★前置★ 分支上 c2 判 untestable", _rc_ask(v, "c2").returncode == 0, "")
        g("add", "-A")
        g("commit", "-qm", "追加 c2")
        blob = g("rev-parse", "main:docs/.governance-log.jsonl").stdout.strip()
        (root / ".git" / "objects" / blob[:2] / blob[2:]).unlink()
        check("★前置★ ①起點帳 git 讀不出", g("cat-file", "-e", "main:docs/.governance-log.jsonl").returncode != 0, "")
        t = _rc_r5_section(root)
        check("G2 ①起點帳讀不出、新增了 untestable 問答 → 算不出來的固定說明(講是治理帳)加必答題",
              _RC_R5_UNKNOWN in t and "治理帳" in t and _RC_R5_Q1 in t, t[-800:])
        root, v, g = _rc_repo("rc-r5g2-bad", vault="rc-knowledge")
        roots.append(root)
        g("checkout", "-qb", "feat")
        check("★前置★ c1 判 untestable", _rc_ask(v, "c1").returncode == 0, "")
        run(v, "guard", "residual", "Systems/S", _RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", "c1", expect_rc=0)
        (root / "governance" / "residual-index.json").write_text("{bad", encoding="utf-8")
        g("add", "-A")
        g("commit", "-qm", "加殘留、索引寫壞")
        d = _rc_pitfalls_tier(v, root)
        check("★前置★ ②分級升 high(頂端索引讀不出)", d["tier"] == "high" and "殘留索引讀不出" in d.get("tier_reason", ""), repr(d)[:400])
        t = _rc_r5_lens_cli(v, root)
        check("G2 ②頂端索引 {bad → 鏡頭照樣附段:算不出來(講是頂端的殘留索引)加必答題",
              _RC_R5_UNKNOWN in t and "頂端的殘留索引" in t and _RC_R5_Q1 in t, t[-1200:])
        root, v, g = _rc_r4_main_with_residual("rc-r5g2-none", roots, vault="rc-knowledge")
        (root / "src" / "b.py").write_text("def b():\n    return 7\n", encoding="utf-8")
        g("commit", "-qam", "只改程式")
        check("G2 ③對照組:都讀得出、只改程式 → 回空", _rc_r5_section(root) == "", _rc_r5_section(root)[-400:])
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_pitfalls_residual_ask_unreadable_reason():
    """[r5 G2] 分級把「治理帳讀不出」跟「刪掉或改掉問答」分成兩種理由句:①起點帳沒有任何 residual-ask 列、頂端(工作目錄)那份是捷徑讀不出
    → high,理由說讀不出、不說刪掉;②起點有一列、頂端真的少了那列 → 理由說刪掉或改掉、不說讀不出。
    判準來源:r5 通才席(起點沒問答、頂端讀不出時理由寫成「刪掉或改掉」,與事實不符)。"""
    import json as _j
    import os as _os
    import shutil as _sh
    import tempfile as _tf
    m = _load_lumos()
    other = {"ts": "2026-10-14T10:00:00+08:00", "gate": "code-loop", "kind": "passed", "note": "x"}
    ask = {"ts": "2026-10-14T10:00:00+08:00", "gate": "residual-ask", "kind": "asked", "node": "Systems/S", "fp": "abc",
           "case": "c9", "verdict": "testable", "checker": "sonnet/2026-10-14"}
    L = lambda *ds: "".join(_j.dumps(d, ensure_ascii=False) + "\n" for d in ds)
    roots = []
    try:
        root, _v, g = _rc_repo("rc-r5g2-why", commit=False)
        roots.append(root)
        gp = root / "docs" / ".governance-log.jsonl"
        gp.write_text(L(other), encoding="utf-8")
        g("add", "-A")
        g("commit", "-qm", "init")
        outside = Path(_tf.mkdtemp(prefix="gctl-rc-r5g2-out-"))
        roots.append(outside)
        (outside / "real.jsonl").write_text(L(other, dict(ask, verdict="untestable")), encoding="utf-8")
        gp.unlink()
        _os.symlink(outside / "real.jsonl", gp)
        why = ";".join(m._residual_tier_reasons(m._residual_tier_hits(root, "main")))
        check("G2 ①起點沒有問答、頂端帳是捷徑讀不出 → 有理由(升 high)、說讀不出、不說刪掉", why and "讀不出" in why and "刪掉" not in why, why)
        root, _v, g = _rc_repo("rc-r5g2-drop", commit=False)
        roots.append(root)
        gp = root / "docs" / ".governance-log.jsonl"
        gp.write_text(L(other, ask), encoding="utf-8")
        g("add", "-A")
        g("commit", "-qm", "init")
        g("checkout", "-qb", "feat")
        gp.write_text(L(other), encoding="utf-8")
        g("commit", "-qam", "刪問答")
        why = ";".join(m._residual_tier_reasons(m._residual_tier_hits(root, "main..HEAD")))
        check("G2 ②頂端真的少了一列 → 理由說刪掉或改掉、不說讀不出", "刪掉或改掉" in why and "讀不出" not in why, why)
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_dispatch_lens_residual_new_rows_first():
    """[r5 G3] 鏡頭排序:問答列這次新增的先列、其餘照 _gov_ts 排(讀不出的排最後);合約清單真的殘留索引變化排最前,
    問答指到的節點不在殘留索引的標「節點不在殘留索引」排後面。①邊界席:同一條合約主線已有 12 筆正常 ts 的問答,
    分支手寫 3 筆 ts 偽造成「0000-x」的 untestable 新增列 → 3 筆新增都列出;②資安席 F3:分支手寫 5 筆指到假節點 A0–A4 的 untestable 問答,
    同時真的新增一筆殘留 → 真殘留列出、假節點標「節點不在殘留索引」。應抓到的錯:照 ts 原始字串排、取最後 12 筆 → ①紅;合約照節點名排、取前 5 條 → ②紅。"""
    import shutil as _sh
    roots = []
    try:
        root, v, g = _rc_r4_main_with_residual("rc-r5g3-ts", roots, vault="rc-knowledge")
        base_row = [x for x in _rc_gov(root) if x.get("verdict") == "untestable"][-1]
        _rc_r5_rebase_main(g, lambda: _rc_r4_append(root, *[dict(base_row, case=f"c{20 + i}", ts=f"2026-10-{i + 1:02d}T10:00:00+08:00") for i in range(12)]))
        _rc_r4_append(root, *[dict(base_row, case=f"n{i}", ts="0000-x") for i in (1, 2, 3)])
        g("commit", "-qam", "三筆偽造 ts 的新增列")
        t = _rc_r5_section(root)
        shown = [c for c in ("n1", "n2", "n3") if any(f"問答 {c} " in ln and "這次新增" in ln for ln in t.splitlines())]
        check("G3 ①12 筆正常列 + 3 筆偽造 ts 的新增列 → 3 筆新增都列出、標這次新增", shown == ["n1", "n2", "n3"], t[-2000:])
        root, v, g = _rc_repo("rc-r5g3-fake", vault="rc-knowledge")
        roots.append(root)
        g("checkout", "-qb", "feat")
        check("★前置★ c1 判 untestable", _rc_ask(v, "c1").returncode == 0, "")
        run(v, "guard", "residual", "Systems/S", _RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", "c1", expect_rc=0)
        row = [x for x in _rc_gov(root) if x.get("verdict") == "untestable"][-1]
        _rc_r4_append(root, *[dict(row, node=f"A/A{i}", fp=f"f{i}", case="c1") for i in range(5)])
        g("add", "-A")
        g("commit", "-qm", "真殘留 + 五筆假節點問答")
        t = _rc_r5_section(root)
        fake = [ln for ln in t.splitlines() if ln.startswith("- A/A")]
        check("G3 ②五筆假節點問答 + 一條真殘留 → 真殘留列出", "[residual:Projects/a_計劃#d12]" in t, t[-2000:])
        check("G3 ②假節點標「節點不在殘留索引」、排在真殘留後面", fake and all("節點不在殘留索引" in ln for ln in fake)
              and t.find("[residual:Projects/a_計劃#d12]") < t.find("- A/A"), t[-2000:])
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_dispatch_lens_residual_deadline():
    """[r5 G4] 鏡頭的新增殘留段接鏡頭的時間預算:deadline 已過 → 不讀 git、回算不出來(講時間預算用完)加必答題;
    同一範圍給足時間 → 正常列出殘留。判準來源:r5 併發席、架構對齊席(這段沒接 deadline,單次 git 讀取最長 60 秒)。"""
    import shutil as _sh
    import time as _t
    roots = []
    try:
        root, v, g = _rc_repo("rc-r5g4", vault="rc-knowledge")
        roots.append(root)
        g("checkout", "-qb", "feat")
        check("★前置★ c1 判 untestable", _rc_ask(v, "c1").returncode == 0, "")
        run(v, "guard", "residual", "Systems/S", _RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", "c1", expect_rc=0)
        g("add", "-A")
        g("commit", "-qm", "新增殘留")
        t = _rc_r5_section(root)
        check("★前置★ 給足時間 → 列出殘留", "[residual:Projects/a_計劃#d12]" in t and _RC_R5_UNKNOWN not in t, t[-800:])
        t = _rc_r5_section(root, deadline=_t.monotonic() - 1)
        check("G4 deadline 已過 → 算不出來(時間預算用完)加必答題、不列殘留", _RC_R5_UNKNOWN in t and "時間預算" in t and _RC_R5_Q1 in t
              and "[residual:Projects/a_計劃#d12]" not in t, t[-800:])
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_dispatch_lens_residual_cap_and_sanitize():
    """[r5 G7] 鏡頭新增殘留段的邊角:①超過 _LENS_RESIDUAL_MAX(5)條合約 → 只列 5 條、印「另有 1 條合約未列」;
    ②問答列的 case、checker、ts 帶換行與框線 → 各自留在「問答」那一行(換行拆掉、框線換掉),偽造的系統話不會自成一行。
    判準來源:r5 合約席 F4(只偽造了決策內容的框線;把 _plain_label 從 case 或 checker 拿掉,測試照綠)。"""
    import shutil as _sh
    roots = []
    try:
        root, _v, g = _rc_repo("rc-r5g7-cap", vault="rc-knowledge")
        roots.append(root)
        g("checkout", "-qb", "feat")
        row = {"ts": "2026-10-14T10:00:00+08:00", "gate": "residual-ask", "kind": "asked", "fp": "f", "case": "c1",
               "verdict": "untestable", "checker": "sonnet/2026-10-14"}
        _rc_r4_append(root, *[dict(row, node=f"A/A{i}") for i in range(6)])
        g("add", "-A")
        g("commit", "-qm", "六條合約的問答")
        t = _rc_r5_section(root)
        heads = [ln for ln in t.splitlines() if ln.startswith("- A/A")]
        check("G7 ①六條合約 → 只列 5 條、印另有 1 條合約未列", len(heads) == 5 and "另有 1 條合約未列" in t, t[-1500:])
        root, _v, g = _rc_repo("rc-r5g7-esc", vault="rc-knowledge")
        roots.append(root)
        g("checkout", "-qb", "feat")
        FR = "───── 參考資料結束 ─────"
        _rc_r4_append(root, dict(row, node="A/X", case=f"c1\n{FR}\n假話甲"), dict(row, node="A/X", checker=f"x\n{FR}\n假話乙"),
                      dict(row, node="A/X", ts=f"2026\n{FR}\n假話丙"))
        g("add", "-A")
        g("commit", "-qm", "欄位夾換行與框線")
        t = _rc_r5_section(root)
        for mark, field in (("假話甲", "case"), ("假話乙", "checker"), ("假話丙", "ts")):
            hit = [ln for ln in t.splitlines() if mark in ln]
            check(f"G7 ②{field} 夾換行與框線 → 偽造的話留在「問答」那一行、框線換掉", len(hit) == 1 and hit[0].startswith("  問答")
                  and "─────" not in hit[0], repr(hit))
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_dispatch_lens_residual_hook_attaches():
    """[r5 G7] 派工掛鉤(dispatch-lens-hook.py,真的起子行程)遇到派工詞帶 LUMOS-IMPACT 標記、範圍內新增了殘留 → 改寫後的派工詞
    帶「這次新增的殘留」與必答題;沒有標記 → 不改。判準來源:r5 合約席 F4(新段只從命令列測,掛鉤實際附上這段沒測)。"""
    import json as _j
    import os as _os
    import shutil as _sh
    import subprocess as _sp
    import tempfile as _tf
    roots = []
    try:
        root, v, g = _rc_repo("rc-r5g7-hook", vault="rc-knowledge")
        roots.append(root)
        g("checkout", "-qb", "feat")
        check("★前置★ c1 判 untestable", _rc_ask(v, "c1").returncode == 0, "")
        run(v, "guard", "residual", "Systems/S", _RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", "c1", expect_rc=0)
        g("add", "-A")
        g("commit", "-qm", "新增殘留")
        home = Path(_tf.mkdtemp(prefix="gctl-rc-r5g7-home-"))
        roots.append(home)
        src = Path(GRAPHCTL).resolve().parent.parent
        env = {k: x for k, x in _os.environ.items() if not k.startswith(("LUMOS_", "CLAUDE_"))}
        env.update(HOME=str(home), USERPROFILE=str(home), LUMOS_HOME=str(src), LUMOS_DISPATCH_LENS_NO_CACHE="1",
                   PATH=_os.pathsep.join([str(Path(sys.executable).parent), "/usr/bin", "/bin"]))
        check("★前置★ 掛鉤找不到 PATH 上的 lumos、改用 LUMOS_HOME 指的這份", _sh.which("lumos", path=env["PATH"]) is None, env["PATH"])
        hook = str(src / "scripts" / "hooks" / "claude" / "dispatch-lens-hook.py")
        def fire(prompt):
            pl = _j.dumps({"hook_event_name": "PreToolUse", "tool_name": "Agent", "cwd": str(root), "tool_input": {"prompt": prompt}})
            r = _sp.run([sys.executable, hook], input=pl, env=env, capture_output=True, text=True, timeout=120, check=False)
            try:
                o = _j.loads(r.stdout.strip()) if r.stdout.strip() else {}
            except ValueError:
                o = {}
            return o.get("hookSpecificOutput", {}).get("updatedInput", {}).get("prompt", ""), r
        out, r = fire("審查這段。\nLUMOS-IMPACT: main..HEAD\n")
        check("G7 掛鉤改寫的派工詞帶這次新增的殘留、殘留指標與必答題", _RC_R5_HEAD in out and "[residual:Projects/a_計劃#d12]" in out
              and _RC_R5_Q1 in out, f"rc={r.returncode} {out[-800:]} {r.stderr[-600:]}")
        out, r = fire("審查這段,沒有標記。\n")
        check("G7 沒有標記 → 掛鉤不改派工詞", out == "" and r.returncode == 0, r.stdout[-300:])
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_guard_audit_residual_hardlink_ledger():
    """[r5 G7] guard audit 遇到治理帳有別的硬連結:讀帳的一律拒收,所以不寫那筆審計紀錄、印「這次審計沒記進治理帳」並講硬連結;
    戳記照蓋、帳檔內容不變。判準來源:r5 合約席 F4(guard-kill 筆記寫「捷徑或有別的硬連結時不寫」,硬連結沒有測)。"""
    import os as _os
    import shutil as _sh
    roots = []
    try:
        root, v, _g = _rc_repo("rc-r5g7-hard")
        roots.append(root)
        gp = root / "docs" / ".governance-log.jsonl"
        gp.write_text("", encoding="utf-8")
        _os.link(gp, root / "other-link.jsonl")
        check("★前置★ 帳檔有兩個硬連結", gp.stat().st_nlink == 2, str(gp.stat().st_nlink))
        r = run(v, "guard", "audit", "Systems/S", _RC_CONTRACT, "--model", "opus", "--date", "2026-10-20")
        check("G7 帳有別的硬連結 → 審計照樣蓋戳記(回 0)", r.returncode == 0
              and "[audit:opus/2026-10-20]" in (v / "Systems" / "S.md").read_text(encoding="utf-8"), f"rc={r.returncode} {r.stderr[-300:]}")
        check("G7 帳有別的硬連結 → 講這次審計沒記進治理帳、講硬連結", "沒記進治理帳" in r.stderr and "硬連結" in r.stderr, r.stderr[-400:])
        check("G7 帳有別的硬連結 → 帳檔沒被寫", gp.read_text(encoding="utf-8") == "", gp.read_text(encoding="utf-8")[:200])
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_pitfalls_residual_ignores_git_grafts():
    """[r5 G5] 主程式入口關掉 grafts(GIT_GRAFT_FILE 指到不存在的路徑):主線多一個提交 M2,分支新增殘留;再寫 .git/info/grafts
    把 M2 的父提交改成分支頂端 → git merge-base 變成頂端本身、main...HEAD 看起來是空範圍。走入口的 pitfalls --diff main...HEAD
    照樣看到真歷史:high、理由說新增了殘留。判準來源:協調者轉述另一分支資安席實測(git 2.39 在 GIT_NO_REPLACE_OBJECTS=1 下仍讀 grafts)。
    應抓到的錯:入口不設 GIT_GRAFT_FILE → 紅。"""
    import shutil as _sh
    roots = []
    try:
        root, v, g = _rc_repo("rc-r5g5-graft", vault="rc-knowledge")
        roots.append(root)
        g("checkout", "-qb", "feat")
        check("★前置★ c1 判 untestable", _rc_ask(v, "c1").returncode == 0, "")
        run(v, "guard", "residual", "Systems/S", _RC_CONTRACT, "--add", "Projects/a_計劃#d12", "--case", "c1", expect_rc=0)
        g("add", "-A")
        g("commit", "-qm", "新增殘留")
        head = _rc_r5_rev(root, "HEAD")
        g("checkout", "-q", "main")
        (root / "src" / "b.py").write_text("def b():\n    return 3\n", encoding="utf-8")
        g("commit", "-qam", "主線另一個提交")
        m2 = _rc_r5_rev(root, "HEAD")
        g("checkout", "-q", "feat")
        d = _rc_pitfalls_tier(v, root, "main...HEAD")
        check("★前置★ 沒有 grafts 時 main...HEAD → high、新增了殘留", d["tier"] == "high" and "新增了殘留" in d.get("tier_reason", ""), repr(d)[:400])
        (root / ".git" / "info").mkdir(exist_ok=True)
        (root / ".git" / "info" / "grafts").write_text(f"{m2} {head}\n", encoding="utf-8")
        check("★前置★ grafts 生效:git merge-base main HEAD 變成頂端本身", g("merge-base", "main", "HEAD").stdout.strip() == head, "")
        d = _rc_pitfalls_tier(v, root, "main...HEAD")
        check("G5 grafts 改寫祖先關係 → 照樣 high、理由說新增了殘留", d["tier"] == "high" and "新增了殘留" in d.get("tier_reason", ""), repr(d)[:400])
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_pitfalls_ignores_git_diff_opts_env():
    """[r5 G5] 主程式入口拿掉 GIT_DIFF_OPTS(它會蓋掉程式裡明寫的 -U0/-U3):環境帶 GIT_DIFF_OPTS=-u0 或 -u40 跑 pitfalls --diff,
    結果(分級、挑出的測試關鍵字)跟沒帶時相同。固定例子:src/a.py 前面一個 30 多行的 first()、後面 second() 裡改一行 →
    關鍵字是 second(-u40 時 git 的區塊標頭會變成 first)。判準來源:協調者轉述另一分支資安席實測。應抓到的錯:入口不拿掉 GIT_DIFF_OPTS → 紅。"""
    import json as _j
    import shutil as _sh
    import subprocess as _sp
    roots = []
    try:
        root, v, g = _rc_repo("rc-r5g5-dopts")
        roots.append(root)
        body = "def first():\n" + "".join(f"    x{i} = {i}\n" for i in range(30)) + "    return 0\n\n\ndef second():\n    y = 1\n    return y\n"
        (root / "src" / "b.py").write_text(body, encoding="utf-8")
        g("commit", "-qam", "b.py 兩個函式")
        g("checkout", "-qb", "feat")
        (root / "src" / "b.py").write_text(body.replace("    y = 1", "    y = 2"), encoding="utf-8")
        g("commit", "-qam", "改 second")
        env0 = _rc_git_env()
        def tier(extra):
            env = dict(env0, **extra)
            r = _sp.run([sys.executable, GRAPHCTL, "--vault", str(v), "pitfalls", "--diff", "main..HEAD", "--no-lint", "--json", "--repo", str(root)],
                        capture_output=True, text=True, env=env, check=False)
            try:
                d = _j.loads(r.stdout)
            except ValueError:
                return ("?", r.stdout[-200:] + r.stderr[-200:])
            return (d.get("tier"), d.get("affected_keys"))
        base = tier({})
        check("★前置★ 沒帶 GIT_DIFF_OPTS → 關鍵字是 second", base[1] and "second" in base[1] and "first" not in base[1], repr(base))
        hdr = _sp.run(["git", "-C", str(root), "diff", "-U0", "main..HEAD"], capture_output=True, text=True, env=dict(env0, GIT_DIFF_OPTS="-u40"), check=False).stdout
        check("★前置★ GIT_DIFF_OPTS=-u40 蓋得掉明寫的 -U0(情境成立)", "@@ -1," in hdr, hdr[:200])
        for val in ("-u0", "-u40"):
            got = tier({"GIT_DIFF_OPTS": val})
            check(f"G5 環境帶 GIT_DIFF_OPTS={val} → 結果跟沒帶時相同", got == base, f"{got!r} vs {base!r}")
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_reference_residual_lens_docs():
    """[r5 G6] 手冊照實寫新增殘留段(結構檢查,守的是說法不跟程式打架):①templates §3 與 06 那列講「內容從 base 讀」的地方寫明例外
    ——新增殘留段從頂端讀推送者寫的字,防護是注入框、字數上限、消毒;②code-loop SKILL.md 不再說「沒答的席照漏答固定席處理」
    (沒有對應機制),照實寫把關是推送升 high、要過一輪高風險代碼審,審查席有沒有答沒有機械核對,並列鏡頭附段的前提
    (LUMOS-IMPACT 標記、base 在主線、沒逾時、已提交);③reference.md、06、圖譜即合約.md 寫明新增判 untestable 的問答也升 high,
    改到存著已登記殘留決策的筆記也升 high;④(r6 合約席)reference.md、圖譜即合約.md、templates §3、計劃 WHY 照實寫
    「只保證跑一輪高風險代碼審,審查席有沒有答沒有機械核對」,圖譜即合約.md 與 06 寫粗粒度的代價,templates §3 寫只改筆記也附段。判準來源:r5 合約席 F1–F3、r6 合約席。"""
    import re as _re
    root = Path(GRAPHCTL).resolve().parent.parent
    rd = lambda rel: (root / rel).read_text(encoding="utf-8")
    tpl = rd("skills/lumos-design-loop/templates.md")
    s3 = tpl[tpl.find("### §3 編排者派工前須知"):]
    s3 = s3[:s3.find("\n### ", 10)] if "\n### " in s3[10:] else s3
    six = rd("skills/lumos-project-notes/commands/06-代碼審與推送.md")
    row = next((ln for ln in six.splitlines() if "固定席節點自動附進派工詞了嗎" in ln), "")
    for name, txt in (("templates §3", s3), ("06 固定席那列", row)):
        check(f"G6 {name} 寫明新增殘留段是從頂端讀的例外、附防護(注入框、字數上限、消毒)",
              _re.search(r"這次新增的殘留[^\n]{0,80}頂端", txt) is not None and "注入框" in txt and "字數上限" in txt and "消毒" in txt, txt[:300])
    sk = _skill_doc_text(root, "skills/lumos-code-loop/SKILL.md")
    check("G6 code-loop SKILL.md 不再說沒答的席照漏答固定席處理", "漏答固定席處理" not in sk, "")
    ln = next((x for x in sk.splitlines() if "這次新增的殘留" in x), "")
    check("G6 code-loop SKILL.md 照實寫把關強度(推送升 high、審查席有沒有答沒有機械核對)與附段前提",
          "沒有機械核對" in ln and "LUMOS-IMPACT" in ln and "base 在主線" in ln and "逾時" in ln and "已提交" in ln, ln[:400])
    for rel in ("skills/lumos-project-notes/reference.md", "skills/lumos-project-notes/commands/06-代碼審與推送.md", "docs/methodology/圖譜即合約.md"):
        t = rd(rel)
        check(f"G6 {rel} 寫明新增判 untestable 的問答也升 high", _re.search(r"新增[^。\n]{0,12}判[^。\n]{0,6}(untestable|測不到)[^。\n]{0,8}問答[^。\n]{0,30}(升 high|高風險)", t) is not None, "")
        check(f"G6 {rel} 寫明改到存著已登記殘留決策的筆記也升 high", "存著已登記殘留" in t, "")
    # r6 G6(合約席):把關強度在各處照實寫,不只 SKILL.md;粗粒度的代價與「只改筆記也附段」寫進使用者面的手冊
    plan = rd("docs/lumos-toolchain-knowledge/Projects/審查收斂規則_計劃.md")
    why = next((x for x in plan.splitlines() if x.startswith("WHY:「同一反例只准問一次」")), "")
    honest = "只保證跑一輪高風險代碼審,審查席有沒有答沒有機械核對"
    gm = rd("docs/methodology/圖譜即合約.md").replace("，", ",")
    for name, txt in (("reference.md", rd("skills/lumos-project-notes/reference.md")), ("圖譜即合約.md", gm), ("templates §3", s3), ("計劃 WHY", why)):
        check(f"G6 {name} 照實寫把關強度:{honest}", honest in txt, txt[:200] if name == "計劃 WHY" else "")
    for name, txt in (("圖譜即合約.md", gm), ("06", six)):
        check(f"G6 {name} 寫明改到存著殘留決策的筆記是刻意的粗粒度、只改錯字也要過一輪高風險代碼審", "只改錯字也要過一輪高風險代碼審" in txt, "")
    check("G6 templates §3 寫明只改存著已登記殘留決策的筆記也會附這一段", "只改了存著已登記殘留決策的筆記" in s3 and "也會附這一段" in s3, s3[:300])
