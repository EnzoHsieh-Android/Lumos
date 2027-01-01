# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_085_tq_guard:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 規格閘紅燈版(Projects/規格閘紅燈測試快照_計劃 S1 到 S11)────────────────────────────────────────
# 比對那半:臨時 repo 的主線只有一支既有測試與一行治理帳;推送那一版放新測試、紅燈版 JSON 與指到它的留痕那一行,
# 直接呼叫比對工具。寫入那半:半套規格閘 fixture 換成 kotlin-junit,假執行器看標記檔決定紅綠。
_RB_OTHER = "    @Test\n    fun other() { assertEquals(1, f()) }\n"
_RB_LEDGER0 = '{"gate": "doctor-run", "kind": "ran"}'


def _rb_fn(body, ann="@Test", name="checkout_discount"):
    return f"    {ann}\n    fun {name}() {{\n{body}\n    }}\n"


def _rb_snap(token, file_text, name="checkout_discount", clauses=("S1",), path=None, key=None, version=1, ts="2026-11-03T10:00:00+08:00",
             data=None, rec_patch=None):
    """一份紅燈版 → (紅燈版路徑, JSON 位元組, 治理帳那一行)。data 給了就用它當檔案內容(改壞用);rec_patch(紀錄) 可改壞那一行。"""
    import hashlib
    import json as _j
    path = path or _TQG_T
    if data is None:
        data = _j.dumps({"version": version, "tests": [{"name": name, "clauses": list(clauses), "path": path,
                                                         "key": key or f"CalcTest.{name}"}],
                         "files": {path: file_text}}, ensure_ascii=False).encode("utf-8")
    rel = f"governance/redbase/甲/{token}.json"
    rec = {"ts": ts, "gate": "spec-gate", "kind": "spec-gate-record", "hard": False, "nodes": ["Projects/甲_計劃.md"],
           "token": token, "loop": "甲", "plan": "Projects/甲_計劃.md",
           "redbase": {"path": rel, "sha256": hashlib.sha256(data).hexdigest()}}
    if rec_patch:
        rec_patch(rec)
    return rel, data, _j.dumps(rec, ensure_ascii=False)


def _rb_repo(main_extra=None):
    """主線:一支既有測試 + 一行治理帳 → (root, 主線提交, commit)。"""
    tree = {_TQG_T: _tqg_kt(_RB_OTHER), "docs/.governance-log.jsonl": _RB_LEDGER0 + "\n"}
    tree.update(main_extra or {})
    return _tqg_repo(tree)


def _rb_push(commit, test_body, snaps, files=None, ledger_extra=(), omit=()):
    """推送那一版:測試檔有 other 與 test_body(None=不放);治理帳接上每份紅燈版的那一行;紅燈版檔照放(omit 裡的不放)。"""
    tree = {_TQG_T: _tqg_kt(_RB_OTHER, *([test_body] if test_body else []))}
    lines = [_RB_LEDGER0]
    for rel, data, line in snaps:
        if rel not in omit:
            tree[rel] = data
        lines.append(line)
    tree["docs/.governance-log.jsonl"] = "\n".join(lines + list(ledger_extra)) + "\n"
    tree.update(files or {})
    return commit(tree)


def _rb_only(cands, prefix="tq/redbase"):
    return [c for c in cands if c["rule"].startswith(prefix)]


def t_tq_guard_redbase_weakened():
    """[S2] 分岔點沒有、紅燈版有的新測試,拿紅燈版當前一版:改 expected、放寬斷言、新加 expected=、調大逾時要列 tq/redbase-weakened;
    一字未改、只改被測參數、只改正式程式、expected 與被測呼叫同時改(這一批不比)不列;新測試帶 @Ignore 只列 tq/skip-added 一條;
    終點沒斷言只列 tq/no-assertion 一條。翻紅釘:紅燈版沒當前一版、丟 no-assertion 的過濾拿掉、終點無斷言不跳過 → 紅。"""
    red = _tqg_kt(_RB_OTHER, _rb_fn("        assertEquals(900, checkout(1000))"))

    def case(body, files=None, red_text=red):
        root, mb, commit = _rb_repo()
        h = _rb_push(commit, body, [_rb_snap("SPEC-aaaa0001", red_text)], files=files)
        return _tqg_cands(root, mb, h)
    c0 = case(_rb_fn("        assertEquals(900, checkout(1000))"))
    check("★前置★ 測試一字未改:沒有任何作弊候選", [c["rule"] for c in c0] == [], c0)
    for label, body, want in (("expected 被改", _rb_fn("        assertEquals(800, checkout(1000))"), "預期值"),
                              ("放寬斷言", _rb_fn("        assertTrue(checkout(1000) > 0)"), "斷言"),
                              ("新加 expected=", _rb_fn("        assertEquals(900, checkout(1000))",
                                                       ann="@Test(expected = IllegalStateException::class)"), "跳過")):
        cs = case(body)
        rb = [c for c in cs if c["rule"] == "tq/redbase-weakened"]
        check(f"S2 {label}要列 tq/redbase-weakened", len(rb) >= 1 and rb[0]["file"] == _TQG_T, cs)
        check(f"S2 {label}的原因帶紅燈版 token 與子規則", rb and "SPEC-aaaa0001" in rb[0]["message"] and want in rb[0]["message"], rb)
    red_to = _tqg_kt(_RB_OTHER, _rb_fn("        assertEquals(900, checkout(1000))", ann="@Test(timeout = 30)"))
    cs = case(_rb_fn("        assertEquals(900, checkout(1000))", ann="@Test(timeout = 45)"), red_text=red_to)
    check("S2 逾時 30 調成 45 要列", any(c["rule"] == "tq/redbase-weakened" and "逾時" in c["message"] for c in cs), cs)
    for label, body, files in (("只改被測參數", _rb_fn("        assertEquals(900, checkout(1000L))"), None),
                               ("只改正式程式", _rb_fn("        assertEquals(900, checkout(1000))"),
                                {"app/src/main/java/x/Calc.kt": "package x\nfun checkout(n: Int) = n * 9 / 10\n"}),
                               ("expected 與被測呼叫同時改(這一批不比)", _rb_fn("        assertEquals(800, checkout(Cart(1000)))"), None)):
        cs = case(body, files)
        check(f"S2 {label}不列紅燈版候選", _rb_only(cs) == [], cs)
    cs = case(_rb_fn("        assertEquals(900, checkout(1000))", ann="@Ignore\n    @Test"))
    check("S2 新測試帶 @Ignore:只列 tq/skip-added 一條", [c["rule"] for c in cs] == ["tq/skip-added"], cs)
    cs = case(_rb_fn("        checkout(1000)"))
    check("S2 終點沒有斷言:只列 tq/no-assertion 一條", [c["rule"] for c in cs] == ["tq/no-assertion"], cs)
    cs = case(_rb_fn("        try { assertEquals(900, checkout(1000)) } catch (e: AssertionError) { }"))
    check("S2 推送版 catch 吞斷言:只列分岔點那條 tq/catch-no-fail,紅燈版不重複列",
          [c["rule"] for c in cs].count("tq/catch-no-fail") == 1 and not any("吞" in c["message"] or "catch" in c["message"]
                                                                          for c in cs if c["rule"] == "tq/redbase-weakened"), cs)


def t_tq_guard_redbase_chain():
    """[S3] 同一支測試有好幾份紅燈版時照治理帳行序依序兩兩比、最後一份跟終點比:骨架→900→終點 800 要列;900→800(仍紅)→終點 800 要列;
    兩份的 ts 寫反照行序判。只有骨架一份、終點補上斷言時不列(天花板)。翻紅釘:只取最早一份、改照 ts 排、只比最後一份 → 紅。"""
    sk = _tqg_kt(_RB_OTHER, _rb_fn("        TODO()"))
    r900 = _tqg_kt(_RB_OTHER, _rb_fn("        assertEquals(900, checkout(1000))"))
    r800 = _tqg_kt(_RB_OTHER, _rb_fn("        assertEquals(800, checkout(1000))"))
    tip = _rb_fn("        assertEquals(800, checkout(1000))")

    def case(snaps):
        root, mb, commit = _rb_repo()
        return _rb_only(_tqg_cands(root, mb, _rb_push(commit, tip, snaps)))
    cs = case([_rb_snap("SPEC-c0000001", sk), _rb_snap("SPEC-c0000002", r900)])
    check("S3 骨架→900→終點 800 要列", any(c["rule"] == "tq/redbase-weakened" and "SPEC-c0000002" in c["message"] for c in cs), cs)
    cs = case([_rb_snap("SPEC-c0000003", r900), _rb_snap("SPEC-c0000004", r800)])
    check("S3 900→800(仍紅)→終點 800 要列", any(c["rule"] == "tq/redbase-weakened" and "SPEC-c0000003" in c["message"] for c in cs), cs)
    cs = case([_rb_snap("SPEC-c0000005", r900, ts="2026-11-03T12:00:00+08:00"),
               _rb_snap("SPEC-c0000006", r800, ts="2026-11-03T09:00:00+08:00")])
    check("S3 兩份 ts 寫反照行序判:只有第一份→第二份那一步命中(照 ts 排會多出第二份→第一份)",
          sorted({c["message"].split("相對規格閘紅燈版 ", 1)[-1].split(" ", 1)[0] for c in cs}) == ["SPEC-c0000005"], cs)
    cs = case([_rb_snap("SPEC-c0000007", sk)])
    check("S3 天花板:只有骨架一份、終點補斷言不列", cs == [], cs)
    m = _tqg_module()
    cs = case([_rb_snap("SPEC-c0000008", r900), _rb_snap("SPEC-c0000009", sk)])
    nowhy = m._TG_WHY["tq/no-assertion"][0]
    check("S3 中間一份紅燈版沒有斷言:那一步不把「沒有斷言」列成紅燈版候選(分岔點那條負責)",
          cs and not any(nowhy in c["message"] for c in cs), cs)


def t_tq_guard_redbase_unreadable():
    """[S4] 欄位形狀錯、路徑出界、終點沒有那支檔(工作目錄有→講 git add)、不是 JSON、version 不認得、sha256 不符、
    內嵌檔過不了病態輸入處理、超過總量、孤兒檔 → 各列一條 tq/redbase-unreadable(不當成沒有紅燈版)。
    翻紅釘:任一條驗證拿掉、孤兒檔不查、沒提交當成沒有紅燈版 → 紅。"""
    m = _tqg_module()
    red = _tqg_kt(_RB_OTHER, _rb_fn("        assertEquals(900, checkout(1000))"))
    body = _rb_fn("        assertEquals(800, checkout(1000))")

    def case(snap, omit=(), files=None, worktree=None):
        root, mb, commit = _rb_repo()
        h = _rb_push(commit, body, [snap], files=files, omit=omit)
        for p, data in (worktree or {}).items():
            (root / p).parent.mkdir(parents=True, exist_ok=True)
            (root / p).write_bytes(data)
        return _rb_only(_tqg_cands(root, mb, h))
    variants = (
        ("欄位形狀錯", _rb_snap("SPEC-d0000001", red, rec_patch=lambda r: r.update(redbase={"path": 5})), "欄位形狀"),
        ("指紋欄位不是 64 位十六進位", _rb_snap("SPEC-d0000010", red, rec_patch=lambda r: r["redbase"].update(sha256="abc")), "欄位形狀"),
        ("路徑出界", _rb_snap("SPEC-d0000002", red, rec_patch=lambda r: r["redbase"].update(path="docs/x.json")), "不在 governance/redbase/"),
        ("不是 JSON", _rb_snap("SPEC-d0000003", red, data=b"{not json"), "JSON"),
        ("version 不認得", _rb_snap("SPEC-d0000004", red, version=2), "版本"),
        ("內嵌檔有超長行", _rb_snap("SPEC-d0000005", red.replace("class CalcTest {", "class CalcTest {\n// " + "x" * 25000)), "超過"),
    )
    for label, snap, why in variants:
        cs = case(snap)
        check(f"S4 {label}要列 tq/redbase-unreadable 並講原因", any(c["rule"] == "tq/redbase-unreadable" and why in c["message"] for c in cs), cs)
    rel, data, line = _rb_snap("SPEC-d0000006", red)
    cs = case((rel, data.replace(b"900", b"901"), line))
    check("S4 sha256 對不上要列", [c["rule"] for c in cs] == ["tq/redbase-unreadable"], cs)
    rel, data, line = _rb_snap("SPEC-d0000007", red)
    cs = case((rel, data, line), omit=(rel,), worktree={rel: data})
    check("S4 終點沒有、工作目錄有:列且講 git add", cs and cs[0]["rule"] == "tq/redbase-unreadable" and "git add" in cs[0]["message"], cs)
    check("S4 還沒提交的救法講到要提交、被忽略時用 -f", bool(cs) and "提交" in cs[0]["message"] and "-f" in cs[0]["message"], cs)
    cs = case((rel, data, line), omit=(rel,))
    check("S4 終點與工作目錄都沒有:列且講還原", cs and cs[0]["rule"] == "tq/redbase-unreadable" and "還原" in cs[0]["message"], cs)
    root, mb, commit = _rb_repo()
    h = _rb_push(commit, body, [], files={"governance/redbase/甲/SPEC-d0000008.json": data})
    cs = _rb_only(_tqg_cands(root, mb, h))
    check("S4 孤兒檔(沒有留痕指到)要列、救法講找回留痕", any(c["rule"] == "tq/redbase-unreadable" and "留痕" in c["message"]
                                                          and "找回" in c["message"] for c in cs), cs)
    for bad in ("governance/redbase/../x.json", "governance/redbase/a\\b.json", "governance/redbase/a\x01.json",
                "governance/redbase//x.json", "governance/redbase/x.txt"):
        check(f"S4 紅燈版路徑 {bad!r} 不收", not m._tg_rb_path_ok(bad), bad)
    check("★前置★ 合法路徑收", m._tg_rb_path_ok("governance/redbase/甲/SPEC-x.json"), "")
    cs = case(_rb_snap("SPEC-d0000011", red, path="../escape.kt"))
    check("S4 紅燈版內嵌的測試檔路徑出界:列 unreadable", cs and {c["rule"] for c in cs} == {"tq/redbase-unreadable"}
          and any("路徑" in c["message"] for c in cs), cs)
    # 治理帳與紅燈版都沒提交(工作目錄有):照樣列,不靜默
    root, mb, commit = _rb_repo()
    h = commit({_TQG_T: _tqg_kt(_RB_OTHER, body)})
    rel12, data12, line12 = _rb_snap("SPEC-d0000012", red)
    (root / rel12).parent.mkdir(parents=True, exist_ok=True)
    (root / rel12).write_bytes(data12)
    (root / "docs" / ".governance-log.jsonl").write_text(_RB_LEDGER0 + "\n" + line12 + "\n", encoding="utf-8")
    cs = _rb_only(_tqg_cands(root, mb, h))
    check("S4 治理帳與紅燈版都還沒提交(推的就是工作目錄的頂端):列 unreadable 講還沒提交",
          [c["rule"] for c in cs] == ["tq/redbase-unreadable"] and "還沒提交" in cs[0]["message"], cs)
    h2 = commit({"README.md": "x\n"})
    check("★前置★ 頂端往前走了", h2 != h, "")
    rel15, data15, _l15 = _rb_snap("SPEC-d0000015", red)
    (root / rel15).write_bytes(data15)            # 頂端提交之後,工作目錄又多一份沒提交的紅燈版
    check("★前置★ 工作目錄真的有一份沒提交的紅燈版", rel15 in m._tg_rb_pending(root, h2), m._tg_rb_pending(root, h2))
    cs = _rb_only(_tqg_cands(root, mb, h))
    check("S4 r2 推的不是工作目錄的頂端(舊提交):工作目錄裡別的沒提交紅燈版不算", cs == [], cs)
    # r2:合併時治理帳的留痕被弄丟 → 孤兒檔照樣拿來比,訊息講找回、不要刪
    root, mb, commit = _rb_repo()
    rel13, data13, _line13 = _rb_snap("SPEC-d0000013", red)
    h = _rb_push(commit, body, [], files={rel13: data13})
    cs = _rb_only(_tqg_cands(root, mb, h))
    orphan = [c for c in cs if c["rule"] == "tq/redbase-unreadable"]
    check("S4 r2 孤兒檔照樣拿來比:改弱照列", any(c["rule"] == "tq/redbase-weakened" for c in cs), cs)
    check("S4 r2 孤兒檔訊息講從版本紀錄找回、不要刪", orphan and "git log" in orphan[0]["message"] and "不要刪" in orphan[0]["message"]
          and "刪掉它" not in orphan[0]["message"], orphan)
    # r2:紅燈版檔在這條分支被刪了 → 列出來,並照它最後的內容比
    root, mb, commit = _rb_repo()
    rel14, data14, line14 = _rb_snap("SPEC-d0000014", red)
    commit({_TQG_T: _tqg_kt(_RB_OTHER, _rb_fn("        assertEquals(900, checkout(1000))")), rel14: data14,
            "docs/.governance-log.jsonl": _RB_LEDGER0 + "\n" + line14 + "\n"})
    h = commit({_TQG_T: _tqg_kt(_RB_OTHER, body), rel14: None, "docs/.governance-log.jsonl": _RB_LEDGER0 + "\n"})
    cs = _rb_only(_tqg_cands(root, mb, h))
    check("S4 r2 紅燈版檔在這條分支被刪了:列出來講還原", any(c["rule"] == "tq/redbase-unreadable" and "被刪" in c["message"] for c in cs), cs)
    check("S4 r2 被刪的紅燈版照它最後的內容比:改弱照列", any(c["rule"] == "tq/redbase-weakened" for c in cs), cs)
    snap9 = _rb_snap("SPEC-d0000009", red)
    tf = len(_tqg_kt(_RB_OTHER).encode("utf-8")) + len(_tqg_kt(_RB_OTHER, body).encode("utf-8"))
    saved = m._TG_MAX_TOTAL
    m._TG_MAX_TOTAL = tf + len(snap9[1]) // 2
    try:
        cs = case(snap9)
    finally:
        m._TG_MAX_TOTAL = saved
    check("S4 加進去超過推送總量要列", [c["rule"] for c in cs] == ["tq/redbase-unreadable"] and "總量" in cs[0]["message"], cs)


def t_tq_guard_redbase_loose():
    """[S3][S4] 沒有留痕可排序的紅燈版(孤兒檔、這條分支刪掉的):不接進依序比的鏈,各自直接跟推送版比一次(代碼審 r3 單審席 F1:
    接在鏈尾會倒著比、報錯理由、漏掉真正的預期值被改);刪掉偵測不被改名配對吃掉、刪了又加回不算、主線就有的不算、留痕還在的只列一條、
    git 讀不出往上回錯、放行指紋不帶提交編號;git add -N 的也算還沒提交。翻紅釘:孤兒接鏈尾、拿掉 --no-renames、拿掉還活著或主線就有的
    過濾、留痕還在仍另列、指紋帶提交編號、讀不出回空、只認第一欄的 A → 紅。"""
    import subprocess as sp
    m = _tqg_module()
    sk = _tqg_kt(_RB_OTHER, _rb_fn("        TODO()"))
    r900 = _tqg_kt(_RB_OTHER, _rb_fn("        assertEquals(900, checkout(1000))"))
    body = _rb_fn("        assertEquals(800, checkout(1000))")

    def toks(cs):
        return [c["message"].split("相對規格閘紅燈版 ", 1)[-1] for c in cs if c["rule"] == "tq/redbase-weakened"]

    def real(cs, tok):
        return any(t.startswith(f"{tok} → 推送版") and "預期值" in t for t in toks(cs))
    # 孤兒骨架 + 有留痕的 900 → 推送版 800
    root, mb, commit = _rb_repo()
    sko = _rb_snap("SPEC-b0000001", sk)
    h = _rb_push(commit, body, [_rb_snap("SPEC-b0000002", r900)], files={sko[0]: sko[1]})
    cs = _rb_only(_tqg_cands(root, mb, h))
    check("★前置★ 骨架那份真的是孤兒檔", any(c["rule"] == "tq/redbase-unreadable" and "SPEC-b0000001" in c["message"] for c in cs), cs)
    check("S3 r3 孤兒骨架 + 有留痕的 900:列 900 → 推送版的預期值被改", real(cs, "SPEC-b0000002"), cs)
    check("S3 r3 孤兒不接進鏈:不出現倒著比的「第 N 份紅燈版」", not any("份紅燈版" in t for t in toks(cs)), cs)
    # 兩個孤兒,token 字典序跟先後無關:兩種順序都要抓到 900 → 800
    for early, late in (("SPEC-00000001", "SPEC-ffffffff"), ("SPEC-ffffffff", "SPEC-00000001")):
        root, mb, commit = _rb_repo()
        a, b = _rb_snap(early, sk), _rb_snap(late, r900)
        cs = _rb_only(_tqg_cands(root, mb, _rb_push(commit, body, [], files={a[0]: a[1], b[0]: b[1]})))
        check(f"S3 r3 兩個孤兒(骨架是 {early}):照樣列 900 那份 → 推送版的預期值被改", real(cs, late), cs)
    # 被刪的骨架(沒有留痕)+ 有留痕的 900
    root, mb, commit = _rb_repo()
    commit({sko[0]: sko[1]})
    h = _rb_push(commit, body, [_rb_snap("SPEC-b0000002", r900)], files={sko[0]: None})
    cs = _rb_only(_tqg_cands(root, mb, h))
    check("★前置★ 骨架那份真的被列成被刪", any("被刪" in c["message"] and "SPEC-b0000001" in c["message"] for c in cs), cs)
    check("S3 r3 被刪的骨架 + 有留痕的 900:列 900 → 推送版", real(cs, "SPEC-b0000002") and not any("份紅燈版" in t for t in toks(cs)), cs)
    # 同一個提交刪舊的、加內容相近的新的:git 預設會配成改名,刪掉偵測不能漏
    root, mb, commit = _rb_repo()
    s1, s2 = _rb_snap("SPEC-f0000001", r900), _rb_snap("SPEC-f0000002", r900, clauses=("S2",))
    commit({s1[0]: s1[1]})
    h = _rb_push(commit, body, [s2], files={s1[0]: None})
    out = m._tg_rb_deleted(root, mb, h)
    check("S4 r3 刪舊加相近的新檔(會被配成改名):刪掉的照樣列", [p for _c, p in (out or [])] == [s1[0]], out)
    # 主線就有的舊紅燈版被刪、同時加沒留痕的相近新檔:改動清單(起點對終點、-M)把新檔配成改名,照樣要當孤兒檔
    root, mb, commit = _rb_repo({s1[0]: s1[1]})
    h = commit({s1[0]: None, s2[0]: s2[1], _TQG_T: _tqg_kt(_RB_OTHER, body)})
    ch = m._tg_changes(root, mb, h)
    check("★前置★ 新檔在改動清單裡真的是改名", any(st == "R" and n == s2[0] for st, _o, n, _s, _g in ch), ch)
    cs = _rb_only(_tqg_cands(root, mb, h))
    check("S4 r3 孤兒檔在改動清單裡被配成改名:照樣列成孤兒", any("SPEC-f0000002" in c["message"] and "留痕" in c["message"] for c in cs), cs)
    # 刪了又加回同一路徑:不算被刪
    root, mb, commit = _rb_repo()
    commit({s1[0]: s1[1]})
    commit({s1[0]: None})
    h = commit({s1[0]: s1[1]})
    check("S4 r3 刪了又加回:不算被刪", m._tg_rb_deleted(root, mb, h) == [], m._tg_rb_deleted(root, mb, h))
    # 主線就有的舊紅燈版,在這條分支被刪(計劃回退節就是這樣建議):不是這條分支的紅燈版,不列
    old = _rb_snap("SPEC-f0000003", r900)
    root, mb, commit = _rb_repo({old[0]: old[1]})
    h = commit({old[0]: None, _TQG_T: _tqg_kt(_RB_OTHER, body)})
    cs = _rb_only(_tqg_cands(root, mb, h))
    check("S4 r3 主線就有的紅燈版在分支被刪:不列", cs == [], cs)
    # 留痕還在、檔被刪:只列一條,而且照刪掉前的內容比
    root, mb, commit = _rb_repo()
    s4 = _rb_snap("SPEC-f0000004", r900)
    commit({s4[0]: s4[1]})
    h = _rb_push(commit, body, [s4], omit=(s4[0],), files={s4[0]: None})
    cs = _rb_only(_tqg_cands(root, mb, h))
    unr = [c for c in cs if c["rule"] == "tq/redbase-unreadable"]
    check("S4 r3 留痕還在、檔被刪:同一支只列一條 unreadable", len(unr) == 1 and "被刪" in unr[0]["message"], unr)
    check("S4 r3 留痕還在、檔被刪:照刪掉前的內容比出改弱", real(cs, "SPEC-f0000004"), cs)
    check("S4 r3 訊息不同時說沒辦法比又說拿內容來比", unr and not any("沒辦法比" in c["message"] and ("已照" in c["message"] or "來比" in c["message"])
                                                       for c in unr), unr)
    # r4:留痕還在、檔被刪的那一份仍在依序比的鏈裡(有留痕就排得出先後),而且照留痕的 sha256 核對刪掉前那一版
    root, mb, commit = _rb_repo()
    g1, g2 = _rb_snap("SPEC-f0000007", r900), _rb_snap("SPEC-f0000008", _tqg_kt(_RB_OTHER, _rb_fn("        assertEquals(700, checkout(1000))")))
    commit({g1[0]: g1[1]})
    h = _rb_push(commit, _rb_fn("        assertEquals(900, checkout(1000))"), [g1, g2], omit=(g1[0],), files={g1[0]: None})
    cs = _rb_only(_tqg_cands(root, mb, h))
    check("★前置★ 第一份真的被列成被刪", any("被刪" in c["message"] and "SPEC-f0000007" in c["message"] for c in cs), cs)
    check("S3 r4 留痕還在、檔被刪的那一份照行序接在鏈裡:列第一份 → 第 2 份紅燈版", any(t.startswith("SPEC-f0000007 → 第 2 份紅燈版") for t in toks(cs)), cs)
    root, mb, commit = _rb_repo()
    g3 = _rb_snap("SPEC-f0000009", r900)
    commit({g3[0]: g3[1].replace(b"900", b"800")})              # 刪掉前那一版跟留痕的 sha256 對不上
    h = _rb_push(commit, _rb_fn("        assertEquals(700, checkout(1000))"), [g3], omit=(g3[0],), files={g3[0]: None})
    cs = _rb_only(_tqg_cands(root, mb, h))
    unr = [c for c in cs if c["rule"] == "tq/redbase-unreadable"]
    check("S4 r4 留痕還在、檔被刪,刪掉前那一版被改過:照留痕核對、列 sha256 對不上", any("sha256" in c["message"] for c in unr), cs)
    check("S4 r4 那一版沒拿來比時,訊息不說已經照內容比過", not any("已照" in c["message"] for c in unr), unr)
    check("S4 r4 被改過的那一版不拿來比:不列改弱", not any(c["rule"] == "tq/redbase-weakened" for c in cs), cs)
    # 放行指紋不帶提交編號(rebase、amend 後沿用)
    p = "governance/redbase/甲/SPEC-f0000005.json"
    k1 = [c["key"] for c in m._tg_rb_metas([], [], "h", [("a" * 40, p)])[1]]
    k2 = [c["key"] for c in m._tg_rb_metas([], [], "h", [("b" * 40, p)])[1]]
    check("S4 r3 被刪那條的指紋不隨刪掉它的提交編號變", k1 and k1 == k2, (k1, k2))
    # git 讀不出:往上回錯,不當成沒刪過
    saved = m._lens_git_dl
    m._lens_git_dl = lambda *a, **k: None
    try:
        got = m._tg_rb_deleted(root, mb, h)
        cands, err = m._tg_redbase_cands(root, mb, h, [], [], 0)
    finally:
        m._lens_git_dl = saved
    check("S4 r3 查刪掉紀錄時 git 讀不出:回 None 不回空清單", got is None, got)
    check("S4 r3 查刪掉紀錄時 git 讀不出:整段回錯誤", cands is None and err, (cands, err))
    check("★前置★ 這個 repo 真的有分支刪掉的紅燈版", bool(m._tg_rb_deleted(root, mb, h)), m._tg_rb_deleted(root, mb, h))
    saved = m._nodehome_cat_sizes
    m._nodehome_cat_sizes = lambda *a, **k: None
    try:
        got = m._tg_rb_deleted(root, mb, h)
    finally:
        m._nodehome_cat_sizes = saved
    check("S4 r3 查刪掉的檔還在不在時 git 讀不出:回 None 不回空清單", got is None, got)
    # git add -N(只登記要加)的紅燈版也算還沒提交
    root, mb, commit = _rb_repo()
    h = commit({_TQG_T: _tqg_kt(_RB_OTHER, body)})
    s6 = _rb_snap("SPEC-f0000006", r900)
    (root / s6[0]).parent.mkdir(parents=True, exist_ok=True)
    (root / s6[0]).write_bytes(s6[1])
    sp.run(["git", "-C", str(root), "add", "-N", s6[0]], capture_output=True)
    st = sp.run(["git", "-C", str(root), "status", "--porcelain"], capture_output=True, text=True).stdout
    check("★前置★ 那支檔是 add -N 的狀態( A)", " A " in st, st)
    check("S4 r3 git add -N 的紅燈版也算還沒提交", s6[0] in m._tg_rb_pending(root, h), m._tg_rb_pending(root, h))


def t_tq_guard_redbase_moved_or_missing():
    """[S5] 搬家後函式鍵在改動清單的測試檔裡唯一 → 照比;刪掉、整支新測試檔先加後刪、終點有同名多載、搬到兩處 → tq/redbase-unmatched
    (原因寫 token、測試名、條款編號);那支測試在分岔點就已存在時不看紅燈版。翻紅釘:找不到時當成沒有紅燈版、多載照猜、
    分岔點已有仍套紅燈版 → 紅。"""
    red = _tqg_kt(_RB_OTHER, _rb_fn("        assertEquals(900, checkout(1000))"))
    snap = _rb_snap("SPEC-e0000001", red, clauses=("S3",))
    moved = "package y\nimport org.junit.Test\nclass CalcTest {\n" + _rb_fn("        assertEquals(800, checkout(1000))") + "}\n"
    root, mb, commit = _rb_repo()
    cs = _rb_only(_tqg_cands(root, mb, _rb_push(commit, None, [snap], files={"app/src/test/java/y/CalcTest.kt": moved})))
    check("S5 搬到別的檔、函式鍵唯一:照比、改 expected 照列", [c["rule"] for c in cs] == ["tq/redbase-weakened"], cs)
    root, mb, commit = _rb_repo()
    cs = _rb_only(_tqg_cands(root, mb, _rb_push(commit, None, [snap])))
    check("S5 刪掉:列 unmatched 並寫 token、測試名、條款", [c["rule"] for c in cs] == ["tq/redbase-unmatched"]
          and all(w in cs[0]["message"] for w in ("SPEC-e0000001", "checkout_discount", "S3")), cs)
    newp = "app/src/test/java/x/NewTest.kt"
    nsnap = _rb_snap("SPEC-e0000002", "package x\nimport org.junit.Test\nclass NewTest {\n" + _rb_fn("        assertEquals(1, g())") + "}\n",
                     path=newp, key="NewTest.checkout_discount")
    root, mb, commit = _rb_repo()
    cs = _rb_only(_tqg_cands(root, mb, _rb_push(commit, None, [nsnap])))
    check("S5 整支新測試檔先加後刪:列 unmatched、原因講找不到", [c["rule"] for c in cs] == ["tq/redbase-unmatched"] and "找不到" in cs[0]["message"], cs)
    # r2:分支內才新增的測試檔改名(類別沒改)後再改 expected:照搬家比,列改弱
    oldp = "app/src/test/java/x/OldTest.kt"
    osnap = _rb_snap("SPEC-e0000009", "package x\nimport org.junit.Test\nclass NewCalc {\n" + _rb_fn("        assertEquals(900, checkout(1000))") + "}\n",
                     path=oldp, key="NewCalc.checkout_discount")
    root, mb, commit = _rb_repo()
    h = _rb_push(commit, None, [osnap], files={"app/src/test/java/x/NewTest.kt": "package x\nimport org.junit.Test\nclass NewCalc {\n"
                                                + _rb_fn("        assertEquals(800, checkout(1000))") + "}\n"})
    cs = _rb_only(_tqg_cands(root, mb, h))
    check("S5 r2 分支內新增的測試檔改名後改 expected:照搬家比、列改弱", [c["rule"] for c in cs] == ["tq/redbase-weakened"], cs)
    # r2:補讀測試檔的總量要扣掉紅燈版已讀的
    m = _tqg_module()
    seen = []
    real = m._nodehome_cat_blobs_capped
    m._nodehome_cat_blobs_capped = lambda *a, **k: (seen.append(k.get("max_total_bytes")), real(*a, **k))[1]
    try:
        root, mb, commit = _rb_repo()
        h = _rb_push(commit, None, [snap], files={"app/src/test/java/y/CalcTest.kt": moved})
        _tqg_cands(root, mb, h)
    finally:
        m._nodehome_cat_blobs_capped = real
    check("★前置★ 讀了三趟(推送內容、紅燈版、補讀)", len(seen) == 3, seen)
    check("S5 r2 補讀的額度扣掉紅燈版已讀的", len(seen) == 3 and seen[2] == seen[1] - len(snap[1]), (seen, len(snap[1])))
    over = _rb_fn("        assertEquals(1, f())") + "    @Test\n    fun checkout_discount(x: Int) {\n        assertEquals(800, checkout(x))\n    }\n"
    root, mb, commit = _rb_repo()
    cs = _rb_only(_tqg_cands(root, mb, _rb_push(commit, over, [snap])))
    check("S5 終點有同名多載:不猜、列 unmatched", [c["rule"] for c in cs] == ["tq/redbase-unmatched"] and "多載" in cs[0]["message"], cs)
    root, mb, commit = _rb_repo()
    two = {f"app/src/test/java/{p}/CalcTest.kt": moved.replace("package y", f"package {p}") for p in ("y", "z")}
    cs = _rb_only(_tqg_cands(root, mb, _rb_push(commit, None, [snap], files=two)))
    check("S5 搬到兩處:列 unmatched", [c["rule"] for c in cs] == ["tq/redbase-unmatched"], cs)
    bad = "package x\nimport org.junit.Test\nclass CalcTest {\n    fun broken() {\n}\n"
    root, mb, commit = _rb_repo({_TQG_T: bad})
    h = _rb_push(commit, None, [snap], files={_TQG_T: bad})
    cs = _rb_only(_tqg_cands(root, mb, h))
    check("S5 紅燈版記的測試檔在推送版括號配不平:列 unmatched、講沒比", [c["rule"] for c in cs] == ["tq/redbase-unmatched"]
          and "配不平" in cs[0]["message"], cs)
    root, mb, commit = _rb_repo({_TQG_T: _tqg_kt(_RB_OTHER, _rb_fn("        assertEquals(900, checkout(1000))"))})
    cs = _tqg_cands(root, mb, _rb_push(commit, _rb_fn("        assertEquals(800, checkout(1000))"), [snap]))
    check("S5 分岔點已有那支測試:不看紅燈版,走分岔點比對", _rb_only(cs) == [] and any(c["rule"] == "tq/expected-changed" for c in cs), cs)


def t_tq_guard_redbase_absent_unchanged():
    """[S7] 治理帳與紅燈版資料夾都沒動:不讀治理帳、候選跟關掉紅燈版那段時逐字相同;紅燈版留痕只在分岔點那一版 → 當沒有;
    起點是空樹 → 不用紅燈版;治理帳兩版各約 20 MB、行差約 1.5 萬行時讀取與行差 3 秒內、峰值 400 MB 內。
    翻紅釘:沒動也讀帳、分岔點那一版的留痕也採計、空樹起點照用 → 紅。"""
    import json as _j
    import tracemalloc
    m = _tqg_module()
    red = _tqg_kt(_RB_OTHER, _rb_fn("        assertEquals(900, checkout(1000))"))
    root, mb, commit = _rb_repo()
    h = commit({_TQG_T: _tqg_kt(_RB_OTHER, "    @Ignore\n" + _rb_fn("        assertEquals(1, f())"))})
    seen = []
    real = m._residual_blob_at
    m._residual_blob_at = lambda *a, **k: seen.append(a[2]) or real(*a, **k)
    try:
        c_on = _tqg_cands(root, mb, h)
    finally:
        m._residual_blob_at = real
    real_rb = m._tg_redbase_cands
    m._tg_redbase_cands = lambda *a, **k: ([], None)
    try:
        c_off = _tqg_cands(root, mb, h)
    finally:
        m._tg_redbase_cands = real_rb
    check("S7 治理帳與紅燈版資料夾都沒動:不讀治理帳", seen == [], seen)
    check("S7 候選與指紋跟關掉紅燈版那段時逐字相同", c_on == c_off and c_on, (c_on, c_off))
    rel, data, line = _rb_snap("SPEC-f0000001", red)
    root, mb, commit = _rb_repo({rel: data, "docs/.governance-log.jsonl": _RB_LEDGER0 + "\n" + line + "\n"})
    h = commit({_TQG_T: _tqg_kt(_RB_OTHER, _rb_fn("        assertEquals(800, checkout(1000))")),
                "docs/.governance-log.jsonl": _RB_LEDGER0 + "\n" + line + "\n" + '{"gate": "x", "kind": "y"}\n'})
    check("S7 留痕只在分岔點那一版:當沒有紅燈版", _rb_only(_tqg_cands(root, mb, h)) == [], _tqg_cands(root, mb, h))
    root, mb, commit = _rb_repo()
    h = _rb_push(commit, _rb_fn("        assertEquals(800, checkout(1000))"), [_rb_snap("SPEC-f0000002", red)])
    check("★前置★ 同一份資料從主線起算會列", _rb_only(_tqg_cands(root, mb, h)) != [], "")
    check("S7 起點是空樹:不用紅燈版", _rb_only(_tqg_cands(root, m._EMPTY_TREE_SHA, h)) == [], _tqg_cands(root, m._EMPTY_TREE_SHA, h))
    # 效能:兩版各約 20 MB、行差約 1.5 萬行
    filler = '{"gate": "doctor-run", "kind": "ran", "note": "%s", "i": %d}'
    base_lines = [filler % ("x" * 140, i) for i in range(124000)]
    head_lines = base_lines + [filler % ("y" * 140, i) for i in range(15000)]
    root, mb, commit = _rb_repo({"docs/.governance-log.jsonl": "\n".join(base_lines) + "\n"})
    h = commit({"docs/.governance-log.jsonl": "\n".join(head_lines) + "\n"})
    tracemalloc.start()
    t0 = _cpu_now()
    recs, err = m._tg_redbase_records(root, mb, h)
    dt = _cpu_now() - t0
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    check("★前置★ 讀得出、沒有紅燈版紀錄", err is None and recs == [], (err, len(recs or [])))
    check("S7 兩版約 20 MB、行差 1.5 萬行:3 秒內", dt < 3.0, f"{dt:.2f}s")
    check("S7 峰值記憶體 400 MB 內", peak < 400 * 1024 * 1024, f"{peak / 1024 / 1024:.0f} MB")
    # 效能:單檔 800 支都有紅燈版(同一支檔只切一次)
    many = _tqg_kt(*[_rb_fn(f"        assertEquals({i}, f{i}())", name=f"t{i}") for i in range(800)])
    import hashlib
    data = _j.dumps({"version": 1, "tests": [{"name": f"t{i}", "clauses": ["S1"], "path": _TQG_T, "key": f"CalcTest.t{i}"} for i in range(800)],
                     "files": {_TQG_T: many}}, ensure_ascii=False).encode("utf-8")
    relm = "governance/redbase/甲/SPEC-f0000009.json"
    linem = _j.dumps({"gate": "spec-gate", "kind": "spec-gate-record", "token": "SPEC-f0000009", "loop": "甲",
                      "redbase": {"path": relm, "sha256": hashlib.sha256(data).hexdigest()}}, ensure_ascii=False)
    root, mb, commit = _rb_repo()
    h = commit({_TQG_T: many, relm: data, "docs/.governance-log.jsonl": _RB_LEDGER0 + "\n" + linem + "\n"})
    t0 = _cpu_now()
    cs = _tqg_cands(root, mb, h)
    dt = _cpu_now() - t0
    check("★前置★ 800 支都比了、沒有候選", _rb_only(cs) == [], cs[:3])
    check("S7 單檔 800 支紅燈測試:比對 5 秒內", dt < 5.0, f"{dt:.2f}s")


def t_tq_guard_redbase_still_checks_new_rules():
    """[S8] 紅燈版本體跟終點一字不差、但那支測試沒有斷言:照舊列 tq/no-assertion。翻紅釘:有紅燈版就讓分岔點那條不判 → 紅。"""
    red = _tqg_kt(_RB_OTHER, _rb_fn("        checkout(1000)"))
    root, mb, commit = _rb_repo()
    cs = _tqg_cands(root, mb, _rb_push(commit, _rb_fn("        checkout(1000)"), [_rb_snap("SPEC-g0000001", red)]))
    check("S8 紅燈版與終點都沒斷言:照舊列 tq/no-assertion", [c["rule"] for c in cs] == ["tq/no-assertion"], cs)


def t_tq_guard_redbase_waive():
    """[S9] tq/redbase-* 放行後不再擋、放行紀錄的規則欄是那條;同一函式兩條(expected 被改、逾時調大)放一條不放掉另一條;
    放行分岔點比對的候選不會順帶放掉紅燈版這條;AI 放行照現制標出。翻紅釘:指紋身分不帶子規則、不帶 token → 紅。"""
    import json as _j
    root, commit = _tqg_gate_repo()
    mb = _e2e_tgit(root, "rev-parse", "main").strip()
    red = _tqg_kt("    @Test\n    fun a() { assertEquals(1, f()) }\n", "    @Test\n    fun b() { assertEquals(2, g()) }\n",
                  _rb_fn("        assertEquals(900, checkout(1000))", ann="@Test(timeout = 30)"))
    rel, data, line = _rb_snap("SPEC-h0000001", red)
    led = root / "docs" / ".governance-log.jsonl"
    old = led.read_text(encoding="utf-8") if led.is_file() else ""
    h = commit({_TQG_T: _tqg_kt("    @Test\n    fun a() { assertEquals(1, f()) }\n", "    @Ignore\n    @Test\n    fun b() { assertEquals(2, g()) }\n",
                                _rb_fn("        assertEquals(800, checkout(1000))", ann="@Test(timeout = 45)")),
                rel: data.decode("utf-8"), "docs/.governance-log.jsonl": old + line + "\n"})
    lv = _tqg_verdict(root, f"{mb}..{h}")
    rb = [c for c in lv["new"] if c["rule"] == "tq/redbase-weakened"]
    sk = [c for c in lv["new"] if c["rule"] == "tq/skip-added"]
    check("★前置★ 紅燈版兩條(expected、逾時)與分岔點一條跳過都算進新增告警並擋下", lv["blocked"] and len(rb) == 2 and len(sk) == 1, lv["new"])
    check("S9 兩條紅燈版候選指紋不同", rb[0]["key"] != rb[1]["key"], rb)
    r = _tqg_waive(root, sk[0]["key"], "確認是暫時關掉的實驗性測試", "tq/skip-added", _TQG_T)
    lv2 = _tqg_verdict(root, f"{mb}..{h}")
    check("S9 放行分岔點那條不放掉紅燈版", r.returncode == 0 and len([c for c in lv2["new"] if c["rule"] == "tq/redbase-weakened"]) == 2, lv2["new"])
    r = _tqg_waive(root, rb[0]["key"], "需求在實作期間改了折扣率,PM 已確認", "tq/redbase-weakened", _TQG_T)
    lv3 = _tqg_verdict(root, f"{mb}..{h}")
    left = [c for c in lv3["new"] if c["rule"] == "tq/redbase-weakened"]
    check("S9 放行一條紅燈版候選、另一條照擋", r.returncode == 0 and len(left) == 1 and left[0]["key"] == rb[1]["key"] and lv3["blocked"], lv3["new"])
    w = _j.loads((root / ".lumos" / "lint-waivers.json").read_text(encoding="utf-8"))
    rows = w if isinstance(w, list) else (w.get("waivers") or w.get("items") or list(w.values()))
    hit = [x for x in rows if isinstance(x, dict) and x.get("key") == rb[0]["key"]]
    check("S9 放行紀錄的規則欄是 tq/redbase-weakened、AI 放的標 ai", hit and hit[0].get("rule") == "tq/redbase-weakened" and hit[0].get("origin") == "ai", hit or w)


def t_tq_guard_redbase_reads_tip():
    """[S10] 工作目錄的治理帳跟終點那一版不同時照終點判:工作目錄刪掉留痕那行照樣列;工作目錄多一行沒提交的留痕不採計。
    翻紅釘:讀工作目錄的治理帳或紅燈版檔 → 紅。"""
    red = _tqg_kt(_RB_OTHER, _rb_fn("        assertEquals(900, checkout(1000))"))
    root, mb, commit = _rb_repo()
    h = _rb_push(commit, _rb_fn("        assertEquals(800, checkout(1000))"), [_rb_snap("SPEC-i0000001", red)])
    (root / "docs" / ".governance-log.jsonl").write_text(_RB_LEDGER0 + "\n", encoding="utf-8")
    cs = _rb_only(_tqg_cands(root, mb, h))
    check("S10 工作目錄刪掉留痕那行:照終點,照樣列", [c["rule"] for c in cs] == ["tq/redbase-weakened"], cs)
    rb_rel = "governance/redbase/甲/SPEC-i0000001.json"
    (root / rb_rel).write_bytes(b"{garbage")
    _e2e_tgit(root, "add", "--", rb_rel)
    cs = _rb_only(_tqg_cands(root, mb, h))
    check("S10 暫存區與工作目錄的紅燈版被換成壞檔(沒提交):照終點那一版判", [c["rule"] for c in cs] == ["tq/redbase-weakened"], cs)
    root, mb, commit = _rb_repo()
    h = _rb_push(commit, _rb_fn("        assertEquals(800, checkout(1000))"), [], files={"README.md": "x\n"})
    rel, data, line = _rb_snap("SPEC-i0000002", red)
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    (root / rel).write_bytes(data)
    (root / "docs" / ".governance-log.jsonl").write_text(_RB_LEDGER0 + "\n" + line + "\n", encoding="utf-8")
    cs = _rb_only(_tqg_cands(root, mb, h))
    check("S10 工作目錄多一行沒提交的留痕:不拿它來比(不列改弱),只提醒紅燈版還沒提交",
          [c["rule"] for c in cs] == ["tq/redbase-unreadable"] and "還沒提交" in cs[0]["message"], cs)


def _mp_repo(tag):
    """兩個平台(jvm 預設、device)的 Kotlin 規格閘 fixture:各一支假執行器,把「平台 名字」記進 ran.log;
    green_<名字> 標記檔在=綠;nodevice 標記檔在時 device 執行器印 AGP 的 DeviceException、回 1。測試檔兩個平台的根都是 .(同考場)。"""
    import json as _j
    import subprocess as _sp
    d = mkvault().parent.parent / tag
    _sp.run(["git", "init", "-q", str(d)])
    runner = ("import os, sys\nm = sys.argv[1]\nopen('ran.log', 'a').write('{plat} ' + m + '\\n')\n"
              "{extra}print('ok' if os.path.exists('green_' + m) else 'FAILED')\nsys.exit(0 if os.path.exists('green_' + m) else 1)\n")
    (d / "run_jvm.py").write_text(runner.replace("{plat}", "jvm").replace("{extra}", ""), encoding="utf-8")
    nodev = ("if os.path.exists('nodevice'):\n    print('> com.android.builder.testing.api.DeviceException: No connected devices!')\n"
             "    sys.exit(1)\n")
    (d / "run_dev.py").write_text(runner.replace("{plat}", "device").replace("{extra}", nodev), encoding="utf-8")
    (d / ".lumos").mkdir()
    (d / ".lumos" / "config.json").write_text(_j.dumps({"default_platform": "jvm", "platforms": {
        "jvm": {"profile": "kotlin-junit", "root": ".", "run_cmd": "python3 run_jvm.py {method}"},
        "device": {"profile": "kotlin-junit", "root": ".", "run_cmd": "python3 run_dev.py {method}"},
        "emu": {"profile": "kotlin-junit", "root": ".", "run_cmd": "python3 run_emu.py {method}"}}}), encoding="utf-8")
    (d / "run_emu.py").write_text(runner.replace("{plat}", "emu").replace("{extra}", ""), encoding="utf-8")
    (d / ".gitignore").write_text("ran.log\ngreen_*\nnodevice\n", encoding="utf-8")
    jt = d / "app" / "src" / "test" / "java" / "x"
    jt.mkdir(parents=True)
    (jt / "FeeTest.kt").write_text("package x\nimport org.junit.Test\nclass FeeTest {\n"
                                   "    @Test\n    fun fee_jvm() { assertEquals(100, fee(1000)) }\n"
                                   "    @Test\n    fun `fee: rounds up`() { assertEquals(101, fee(1005)) }\n"
                                   "    @Test\n    fun shared_name() { assertEquals(1, f()) }\n}\n", encoding="utf-8")
    dt = d / "app" / "src" / "androidTest" / "java" / "x"
    dt.mkdir(parents=True)
    (dt / "FeeDeviceTest.kt").write_text("package x\nimport org.junit.Test\nclass FeeDeviceTest {\n"
                                         "    @Test\n    fun fee_on_device() { assertEquals(\"$1,235\", label(1235)) }\n"
                                         "    @Test\n    fun shared_name() { assertEquals(2, g()) }\n}\n", encoding="utf-8")
    kg = d / "docs" / "x-knowledge"
    (kg / "Projects").mkdir(parents=True)
    (d / "docs" / ".governance-log.jsonl").write_text(_RB_LEDGER0 + "\n", encoding="utf-8")
    _sg_commit(d, "base")
    return d, kg


def _mp_ran(d):
    p = d / "ran.log"
    out = p.read_text(encoding="utf-8").splitlines() if p.exists() else []
    if p.exists():
        p.unlink()
    return out


def _mp_green(d, *names):
    for n in names:
        (d / ("green_" + n)).write_text("")


def _mp_push(d, kg, base=None):
    """推送前驗收;base 不給就從第一個提交算(計劃是範圍內新增的、算還在做)。"""
    import subprocess as _sp
    base = base or _sp.run(["git", "-C", str(d), "rev-list", "--max-parents=0", "HEAD"], capture_output=True, text=True).stdout.strip()
    return run(kg, "spec-gate", "--push-check", f"{base}..HEAD", "--repo", str(d))


def _mp_head(d):
    import subprocess as _sp
    return _sp.run(["git", "-C", str(d), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


def _mp_set_tests(d, kg, tests):
    """把最新一筆規格閘留痕的 tests 改成 tests(兩本帳都改;模擬舊版工具寫的留痕)。"""
    import json as _j
    for p in (kg.parent / ".canary-log.jsonl", d / "docs" / ".governance-log.jsonl"):
        rows = [x for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
        for i in range(len(rows) - 1, -1, -1):
            r = _j.loads(rows[i])
            if r.get("kind") in ("spec-gate", "spec-gate-record"):
                r["tests"] = tests
                rows[i] = _j.dumps(r, ensure_ascii=False)
                break
        p.write_text("\n".join(rows) + "\n", encoding="utf-8")


_MP_CLAUSES = ["- [S1] 結帳應收一成服務費 [test:fee_jvm]",
               "- [S2] 平板上結帳摘要應顯示千分位 [test:device:fee_on_device]",
               "- [S3] 服務費應四捨五入 [test:jvm:fee: rounds up]"]


def t_spec_gate_record_keeps_platform():
    """[紅燈版實跑三缺口 S3] 多平台專案的規格閘留痕 tests 一律寫「平台:名字」(含預設平台;名字含冒號照樣讀回);懸空引用照樣在、
    manual_only 不變;推送前照前綴的平台指令跑。單平台照舊只寫名字(t_spec_gate_redbase_written_on_red 的 fixture 是單平台)。
    應抓到的錯:tests 只記方法名 → 平板測試被丟給預設平台的指令跑、找不到而判紅。"""
    d, kg = _mp_repo("mp1")
    # 風險高的計劃也留痕、懸空的引用照樣記(風險低不准綁不存在的測試)
    _sg_plan2(kg, "乙", [*_MP_CLAUSES, "- [S4] 沒寫的測試應先懸空 [test:not_written_yet]"], excl=[])
    r = run(kg, "spec-gate", "Projects/乙_計劃")
    rec = _sg_records(kg)[-1] if _sg_records(kg) else {}
    want = ["device:fee_on_device", "jvm:fee: rounds up", "jvm:fee_jvm", "jvm:not_written_yet"]
    check("S3 留痕 tests 帶平台前綴(含預設平台、名字含冒號、懸空的照樣在)", rec.get("tests") == want, (rec.get("tests"), (r.stdout + r.stderr)[-600:]))
    check("S3 manual_only 不變(有綁測試就不是全靠人驗)", rec.get("manual_only") is False, rec.get("manual_only"))
    gov = _rb_gov(d, "spec-gate-record")
    check("S3 治理帳那筆的 tests 同樣帶前綴", gov and gov[-1].get("tests") == want, gov[-1:] if gov else gov)
    (kg / "Projects" / "乙_計劃.md").unlink()
    _mp_ran(d)
    _sg_plan2(kg, "甲", _MP_CLAUSES)
    run(kg, "spec-gate", "Projects/甲_計劃")
    _sg_commit(d, "plan")
    _mp_ran(d)
    _mp_green(d, "fee_jvm", "fee_on_device", "fee: rounds up")
    r = _mp_push(d, kg)
    ran = sorted(_mp_ran(d))
    check("S3 推送前照前綴的平台指令跑:平板那支走 device、其餘走 jvm",
          ran == ["device fee_on_device", "jvm fee: rounds up", "jvm fee_jvm"], (ran, r.stdout[-600:]))
    check("S3 推送前全綠放行", r.returncode == 0, r.stdout[-600:])
    # 代碼審 r1 單審席 F2:多平台時寫的「平台:名字」、設定之後改回單平台,照樣讀得回、不誤判紅、不記逃逸
    import json as _j
    d2, kg2 = _mp_repo("mp1b")
    _sg_plan2(kg2, "甲", ["- [S1] 結帳應收一成服務費 [test:fee_jvm]"])
    run(kg2, "spec-gate", "Projects/甲_計劃")
    check("★前置★ 多平台設定下留痕寫成 jvm:fee_jvm", (_sg_records(kg2)[-1:] or [{}])[0].get("tests") == ["jvm:fee_jvm"], _sg_records(kg2)[-1:])
    (d2 / ".lumos" / "config.json").write_text(_j.dumps({"test_profile": "kotlin-junit", "test": {"run_cmd": "python3 run_jvm.py {method}"}}),
                                               encoding="utf-8")
    _sg_commit(d2, "plan + single config")
    _mp_green(d2, "fee_jvm")
    _mp_ran(d2)
    esc = d2 / "docs" / ".escape-log.jsonl"
    r = _mp_push(d2, kg2)
    ran = _mp_ran(d2)
    # 代碼審 r3 人裁換形狀:身分格式換了(多平台改回單平台)不猜是哪一支——照擋、講明設定改了、不跑、不記逃逸
    check("S3 改回單平台:jvm:fee_jvm 照擋、講明是設定改了、一支都不跑、不記逃逸",
          r.returncode == 1 and ran == [] and not esc.exists() and "多平台" in r.stdout, (r.returncode, ran, esc.exists(), r.stdout[-500:]))
    # 代碼審 r4 單審席 F1:實作已綠時單純重跑規格閘不會寫新留痕,訊息要講實際可行的兩條路
    check("S3 改回單平台的擋下訊息講實作已綠時的補法(換回空殼補跑)與改走設計審",
          "空殼" in r.stdout and "plan_risk: high" in r.stdout, r.stdout[-700:])
    # 規格閘四個卡點修補_計劃 範圍 4:推送前那份空殼補法跟規格閘本地那份同一句(空殼回值要避開預期值)
    check("S3 改回單平台的擋下訊息講空殼的回傳值要避開每一條的預期值", "空殼的回傳值要避開每一條的預期值" in r.stdout, r.stdout[-700:])
    # 代碼審 r4 單審席 F5:已完成的計劃降成提醒、不擋、不跑
    p2 = kg2 / "Projects" / "甲_計劃.md"
    p2.write_text(p2.read_text(encoding="utf-8").replace("status: doing", "status: done"), encoding="utf-8")
    _sg_commit(d2, "done")
    done_at = _mp_head(d2)
    (d2 / "README.md").write_text("x\n", encoding="utf-8")
    p2.write_text(p2.read_text(encoding="utf-8") + "\n補一句說明。\n", encoding="utf-8")
    _sg_commit(d2, "touch plan after done")
    _mp_ran(d2)
    r = _mp_push(d2, kg2, base=done_at)
    check("S3 改回單平台、計劃已完成:降成提醒不擋、不跑", r.returncode == 0 and _mp_ran(d2) == [] and "提醒" in r.stdout and "設定" in r.stdout,
          (r.returncode, r.stdout[-500:]))
    # 代碼審 r2 單審席 F3、架構對齊席:單平台裡本身含冒號的測試名不見了,不拿名字後綴撞到的另一支(fee_jvm)頂替
    d3, kg3 = _mp_repo("mp1c")
    (d3 / ".lumos" / "config.json").write_text(_j.dumps({"test_profile": "kotlin-junit", "test": {"run_cmd": "python3 run_jvm.py {method}"}}),
                                               encoding="utf-8")
    ft = d3 / "app" / "src" / "test" / "java" / "x" / "FeeTest.kt"
    ft.write_text(ft.read_text(encoding="utf-8").replace("    @Test\n    fun shared_name()", "    @Test\n    fun `gone:fee_jvm`() { assertEquals(3, h()) }\n    @Test\n    fun shared_name()"),
                  encoding="utf-8")
    _sg_commit(d3, "colon test")
    _sg_plan2(kg3, "甲", ["- [S1] 結帳應收一成服務費 [test:gone:fee_jvm]"])
    r = run(kg3, "spec-gate", "Projects/甲_計劃")
    check("★前置★ 單平台含冒號的測試名判紅、留痕", r.returncode == 0 and (_sg_records(kg3)[-1:] or [{}])[0].get("tests") == ["gone:fee_jvm"], r.stdout[-500:])
    ft.write_text(ft.read_text(encoding="utf-8").replace("    @Test\n    fun `gone:fee_jvm`() { assertEquals(3, h()) }\n", ""), encoding="utf-8")
    _sg_commit(d3, "drop colon test")
    _mp_green(d3, "fee_jvm")
    _mp_ran(d3)
    r = _mp_push(d3, kg3)
    ran = _mp_ran(d3)
    check("S3 單平台含冒號的測試不見了:不拿 fee_jvm 頂替、照擋", r.returncode == 1 and "jvm fee_jvm" not in ran, (r.returncode, ran, r.stdout[-400:]))
    # 代碼審 r3 單審席 D1:另一條條款剛好綁 fee_jvm 時,被刪的 gone:fee_jvm 也不能被它頂替
    d4, kg4 = _mp_repo("mp1d")
    (d4 / ".lumos" / "config.json").write_text(_j.dumps({"test_profile": "kotlin-junit", "test": {"run_cmd": "python3 run_jvm.py {method}"}}),
                                               encoding="utf-8")
    ft4 = d4 / "app" / "src" / "test" / "java" / "x" / "FeeTest.kt"
    ft4.write_text(ft4.read_text(encoding="utf-8").replace("    @Test\n    fun shared_name()", "    @Test\n    fun `gone:fee_jvm`() { assertEquals(3, h()) }\n    @Test\n    fun shared_name()"),
                   encoding="utf-8")
    _sg_commit(d4, "colon test")
    _sg_plan2(kg4, "甲", ["- [S1] 結帳應收一成服務費 [test:gone:fee_jvm]", "- [S2] 結帳應顯示一般費用 [test:fee_jvm]"])
    r = run(kg4, "spec-gate", "Projects/甲_計劃")
    check("★前置★ 兩條條款(含冒號那支與 fee_jvm)都判紅、留痕", r.returncode == 0 and sorted((_sg_records(kg4)[-1:] or [{}])[0].get("tests") or []) == ["fee_jvm", "gone:fee_jvm"],
          r.stdout[-500:])
    ft4.write_text(ft4.read_text(encoding="utf-8").replace("    @Test\n    fun `gone:fee_jvm`() { assertEquals(3, h()) }\n", ""), encoding="utf-8")
    _sg_commit(d4, "drop colon test")
    _mp_green(d4, "fee_jvm")
    _mp_ran(d4)
    r = _mp_push(d4, kg4)
    ran = _mp_ran(d4)
    check("S3 另一條條款綁 fee_jvm:被刪的 gone:fee_jvm 不被它頂替、照擋", r.returncode == 1 and "全綠" not in r.stdout and ran.count("jvm fee_jvm") <= 1
          and "gone:fee_jvm" in r.stdout, (r.returncode, ran, r.stdout[-400:]))


def t_spec_gate_push_bare_name_platform():
    """[紅燈版實跑三缺口 S4] 舊留痕只寫名字、留痕沒過期時,整串逐字比現在條款:只綁一個平台就照那個平台跑;含冒號的舊名字照整串比到的平台;
    同名綁兩個以上平台照舊解析(沒前綴=預設平台);計劃已完成而條款指紋不符時不補。應抓到的錯:舊留痕照預設平台跑 → 平板那支被 jvm 跑。"""
    d, kg = _mp_repo("mp2")
    # 同名綁在兩個非預設平台:照舊解析(沒前綴=預設 jvm);任挑一個補的話一定挑到 device 或 emu,測得出來
    _sg_plan2(kg, "甲", [*_MP_CLAUSES, "- [S4] 兩個裝置平台的同名測試應各自驗 [test:device:shared_name] [test:emu:shared_name]"])
    run(kg, "spec-gate", "Projects/甲_計劃")
    _sg_commit(d, "plan")
    _mp_set_tests(d, kg, ["fee_jvm", "fee_on_device", "fee: rounds up", "shared_name"])
    _mp_ran(d)
    _mp_green(d, "fee_jvm", "fee_on_device", "fee: rounds up", "shared_name")
    r = _mp_push(d, kg)
    ran = sorted(_mp_ran(d))
    check("S4 舊留痕:平板那支照條款補成 device、含冒號的照整串比到 jvm、同名兩個平台照預設 jvm",
          ran == ["device fee_on_device", "jvm fee: rounds up", "jvm fee_jvm", "jvm shared_name"], (ran, r.stdout[-800:]))
    check("S4 舊留痕補平台後全綠放行、沒有例外", r.returncode == 0 and "Traceback" not in r.stderr, (r.stdout[-400:], r.stderr[-400:]))
    # 已完成且條款指紋不符:不補平台(照舊解析成預設平台)
    p = kg / "Projects" / "甲_計劃.md"
    p.write_text(p.read_text(encoding="utf-8").replace("status: doing", "status: done"), encoding="utf-8")
    _sg_commit(d, "done")
    done_at = _mp_head(d)
    p.write_text(p.read_text(encoding="utf-8").replace("平板上結帳摘要應顯示千分位", "平板上結帳摘要應顯示千分位與幣別"), encoding="utf-8")
    _sg_commit(d, "edit after done")
    _mp_ran(d)
    r = _mp_push(d, kg, base=done_at)
    ran = _mp_ran(d)
    check("S4 已完成而指紋不符:不補平台,平板那支沒走 device", "device fee_on_device" not in ran, (ran, r.stdout[-600:]))


def t_spec_gate_push_unknown_platform():
    """[紅燈版實跑三缺口 S5] 留痕記的平台不在設定裡:還在做的計劃擋下並講明、已完成的降成提醒,都不丟例外。
    應抓到的錯:resolve_test_refs 的前綴例外沒接 → 推送前崩出 traceback。"""
    d, kg = _mp_repo("mp3")
    _sg_plan2(kg, "甲", _MP_CLAUSES)
    run(kg, "spec-gate", "Projects/甲_計劃")
    _sg_commit(d, "plan")
    _mp_set_tests(d, kg, ["jvm:fee_jvm", "tablet:fee_on_device"])
    _mp_green(d, "fee_jvm", "fee_on_device", "fee: rounds up")
    r = _mp_push(d, kg)
    check("S5 還在做:擋下、講明平台不在設定裡、沒有例外",
          r.returncode == 1 and "tablet" in r.stdout and "不在" in r.stdout and "Traceback" not in r.stderr, (r.stdout[-600:], r.stderr[-600:]))
    p = kg / "Projects" / "甲_計劃.md"
    p.write_text(p.read_text(encoding="utf-8").replace("status: doing", "status: done"), encoding="utf-8")
    _sg_commit(d, "done")
    done_at = _mp_head(d)
    p.write_text(p.read_text(encoding="utf-8").replace("結帳應收一成服務費", "結帳應收一成服務費(含稅)"), encoding="utf-8")
    _sg_commit(d, "edit after done")
    r = _mp_push(d, kg, base=done_at)
    check("S5 已完成且指紋不符:降成提醒不擋、沒有例外", r.returncode == 0 and "Traceback" not in r.stderr and "tablet" in r.stdout,
          (r.stdout[-600:], r.stderr[-600:]))


def t_spec_gate_device_missing_not_red():
    """[紅燈版實跑三缺口 S6] Kotlin 測試輸出含 AGP 的 DeviceException 而退出碼非零:判弱證據、寫「環境沒跑起來」;實作前跑規格閘不存那支的紅燈版;
    推送照擋,沒過的全是這種時不記逃逸,有一支真的紅照記。應抓到的錯:只看退出碼判紅 → 沒接裝置被當成新行為的紅、推送記假逃逸。"""
    import json as _j
    d, kg = _mp_repo("mp4")
    (d / "nodevice").write_text("")
    _sg_plan2(kg, "甲", _MP_CLAUSES)
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    check("S6 實作前沒接裝置:平板那條判弱證據並寫環境沒跑起來", "S2 弱證據" in r.stdout and "環境沒跑起來" in r.stdout, r.stdout[-800:])
    check("S6 實作前沒接裝置:風險低不放行(弱證據不算紅)、不寫留痕", r.returncode == 1 and _sg_records(kg) == [], (r.returncode, r.stdout[-400:]))
    (d / "nodevice").unlink()
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    check("★前置★ 接上裝置後三條都紅、放行留痕", r.returncode == 0 and len(_sg_records(kg)) == 1, r.stdout[-600:])
    _sg_commit(d, "plan")
    esc = d / "docs" / ".escape-log.jsonl"
    n0 = len(esc.read_text(encoding="utf-8").splitlines()) if esc.exists() else 0
    (d / "nodevice").write_text("")
    _mp_green(d, "fee_jvm", "fee: rounds up")
    r = _mp_push(d, kg)
    n1 = len(esc.read_text(encoding="utf-8").splitlines()) if esc.exists() else 0
    check("S6 推送前沒接裝置:照擋、講環境沒跑起來", r.returncode == 1 and "環境沒跑起來" in r.stdout, r.stdout[-600:])
    check("S6 沒過的全是環境沒跑起來:不記逃逸", n1 == n0, (n0, n1))
    (d / "green_fee_jvm").unlink()
    r = _mp_push(d, kg)
    rows = [_j.loads(x) for x in esc.read_text(encoding="utf-8").splitlines() if x.strip()] if esc.exists() else []
    check("S6 另有一支真的紅:照擋、照記逃逸", r.returncode == 1 and len(rows) == n1 + 1, (len(rows), n1, r.stdout[-400:]))
    # 代碼審 r2 單審席 F1:Java 專案(java-junit)沒接裝置同樣判環境沒跑起來
    import subprocess as _sp
    dj = mkvault().parent.parent / "mp4java"
    _sp.run(["git", "init", "-q", str(dj)])
    (dj / "run.py").write_text("print('> com.android.builder.testing.api.DeviceException: No connected devices!')\nraise SystemExit(1)\n", encoding="utf-8")
    (dj / ".lumos").mkdir()
    (dj / ".lumos" / "config.json").write_text(_j.dumps({"test_profile": "java-junit", "test": {"run_cmd": "python3 run.py {method}"}}), encoding="utf-8")
    jt = dj / "app" / "src" / "androidTest" / "java" / "x"
    jt.mkdir(parents=True)
    (jt / "FeeDeviceTest.java").write_text("package x;\nimport org.junit.Test;\npublic class FeeDeviceTest {\n"
                                           "    @Test\n    public void feeOnDevice() { assertEquals(1, 2); }\n}\n", encoding="utf-8")
    kgj = dj / "docs" / "x-knowledge"
    (kgj / "Projects").mkdir(parents=True)
    _sg_commit(dj, "java base")
    _sg_plan2(kgj, "甲", ["- [S1] 平板上應顯示服務費 [test:feeOnDevice]"])
    r = run(kgj, "spec-gate", "Projects/甲_計劃")
    check("S6 Java 專案沒接裝置:判弱證據並寫環境沒跑起來", "S1 弱證據" in r.stdout and "環境沒跑起來" in r.stdout, r.stdout[-600:])


def _ig_repo(ignore_files, tracked_ledger=False, config=None):
    """治理帳忽略情境的比對 fixture:主線一支既有測試;ignore_files={路徑: 內容}(.gitignore、docs/.gitignore、.git/info/exclude);
    推送那一版加一支紅燈版檔(沒有留痕指到它)。治理帳留在工作目錄不提交;tracked_ledger=True 時照樣提交(git add -f)。→ (root, 主線, 推送那一版, git)"""
    import subprocess as _sp
    root, mb, _commit = _tqg_repo({_TQG_T: _tqg_kt(_RB_OTHER)})

    def git(*a):
        return _sp.run(["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t", *a], capture_output=True, text=True)
    for k, v in (config or {}).items():       # 推送那一版提交之前設(全域忽略檔要先生效,治理帳才不會被一起提交)
        git("config", k, v)
    for rel, body in ignore_files.items():
        f = root / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(body, encoding="utf-8")
    (root / "docs").mkdir(exist_ok=True)
    (root / "docs" / ".governance-log.jsonl").write_text(_RB_LEDGER0 + "\n", encoding="utf-8")
    red = _tqg_kt(_RB_OTHER, _rb_fn("        assertEquals(900, checkout(1000))"))
    rel, data, _line = _rb_snap("SPEC-1g000001", red)
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    (root / rel).write_bytes(data)
    (root / _TQG_T).write_text(_tqg_kt(_RB_OTHER, _rb_fn("        assertEquals(800, checkout(1000))")), encoding="utf-8")
    git("add", "-A")
    git("reset", "-q", "--", "docs/.governance-log.jsonl")   # 治理帳留在工作目錄、不提交(否定規則那案才是「沒追蹤、沒被忽略」)
    if tracked_ledger:
        git("add", "-f", "docs/.governance-log.jsonl")
    git("commit", "-qm", "push", "--no-verify")
    return root, mb, git("rev-parse", "HEAD").stdout.strip(), git


def _ig_unreadable(root, mb, h):
    return [c for c in _tqg_cands(root, mb, h) if c["rule"] == "tq/redbase-unreadable"]


def t_tq_guard_redbase_ledger_ignored():
    """[紅燈版實跑三缺口 S7] 治理帳被 git 忽略時,孤兒紅燈版的提醒以「不要刪這支紅燈版檔」開頭、講治理帳被忽略並附蓋到的規則;還沒提交的
    紅燈版提醒以「git add」開頭;規則長到 150 字時開頭照樣在;否定規則讓它實際沒被忽略、治理帳已被追蹤、git 判不了時照舊措辭;兩種措辭指紋相同。
    應抓到的錯:不問忽略就照舊說「合併時弄丟」;新措辭把「不要刪」擠到後面被 300 字截掉。"""
    m = _tqg_module()
    root, mb, h, git = _ig_repo({".gitignore": "docs/.governance-log.jsonl\n"})
    check("★前置★ 治理帳沒進提交、被忽略", git("ls-files", "docs/.governance-log.jsonl").stdout.strip() == ""
          and git("check-ignore", "-q", "docs/.governance-log.jsonl").returncode == 0, "")
    cs = _ig_unreadable(root, mb, h)
    msg = cs[0]["message"] if cs else ""
    check("S7 孤兒:一條 unreadable、講治理帳被忽略與蓋到的規則", len(cs) == 1 and "被 git 忽略" in msg and ".gitignore:1:docs/.governance-log.jsonl" in msg, cs)
    check("S7 孤兒:「不要刪這支紅燈版檔」在講忽略之前", "不要刪這支紅燈版檔" in msg and msg.index("不要刪這支紅燈版檔") < msg.index("被 git 忽略"), msg)
    check("S7 孤兒:不再說合併時弄丟", "合併時" not in msg, msg)
    key_ignored = cs[0]["key"] if cs else None
    # 否定規則:實際沒被忽略 → 照舊措辭;指紋相同
    root2, mb2, h2, _g2 = _ig_repo({".gitignore": "docs/.governance-log.jsonl\n!docs/.governance-log.jsonl\n"})
    cs2 = _ig_unreadable(root2, mb2, h2)
    check("S7 否定規則讓它沒被忽略:照舊措辭", len(cs2) == 1 and "合併時" in cs2[0]["message"] and "被 git 忽略" not in cs2[0]["message"], cs2)
    check("S7 兩種措辭的放行指紋相同", cs2 and key_ignored == cs2[0]["key"], (key_ignored, cs2[0]["key"] if cs2 else None))
    # 治理帳已被追蹤(git add -f):不算被忽略
    root3, mb3, h3, _g3 = _ig_repo({".gitignore": "docs/.governance-log.jsonl\n"}, tracked_ledger=True)
    cs3 = _ig_unreadable(root3, mb3, h3)
    check("S7 治理帳已被追蹤:照舊措辭", len(cs3) == 1 and "被 git 忽略" not in cs3[0]["message"], cs3)
    # 規則長:全域忽略檔放在 150 字的路徑底下
    longdir = Path(tempfile.mkdtemp(prefix="gctl-igl-")) / ("x" * 150)
    longdir.mkdir(parents=True)
    (longdir / "ignore").write_text("docs/.governance-log.jsonl\n", encoding="utf-8")
    root4, mb4, h4, _git4 = _ig_repo({}, config={"core.excludesFile": str(longdir / "ignore")})
    cs4 = _ig_unreadable(root4, mb4, h4)
    msg4 = cs4[0]["message"] if cs4 else ""
    check("S7 規則 150 字:開頭的不要刪照樣在、講被忽略", "不要刪這支紅燈版檔" in msg4 and "被 git 忽略" in msg4, msg4)
    # 還沒提交的紅燈版檔
    rel2 = "governance/redbase/甲/SPEC-1g000002.json"
    (root / rel2).write_bytes((root / "governance/redbase/甲/SPEC-1g000001.json").read_bytes())
    cs5 = [c for c in _ig_unreadable(root, mb, h) if c["file"] == rel2]
    msg5 = cs5[0]["message"] if cs5 else ""
    check("S7 還沒提交:以 git add 開頭、講治理帳被忽略", "git add 這支紅燈版檔" in msg5 and "被 git 忽略" in msg5
          and msg5.index("git add 這支紅燈版檔") < msg5.index("被 git 忽略"), cs5)
    check("S7 還沒提交:自帶改法與自查指令,不叫人去看另一條", "check-ignore -q" in msg5 and "孤兒那條" not in msg5, msg5)
    # git 判不了:取值函式回判不了 → 照舊措辭
    ch = [("A", None, "governance/redbase/甲/SPEC-1g000001.json", "0" * 40, True)]
    _metas, out = m._tg_rb_metas([], ch, "HEAD", ledger=lambda: ("unknown", ""))
    check("S7 git 判不了:照舊措辭", out and "合併時" in out[0]["message"], out)
    st = m._gov_ledger_ignored(Path(tempfile.mkdtemp(prefix="gctl-nogit-")))
    check("S7 不在 git repo 裡:判不了", st[0] == "unknown", st)


def t_tq_guard_ledger_ignored_fix_resolves():
    """[紅燈版實跑三缺口 S8] 照提醒指到的那支忽略設定檔拿掉蓋到的規則後,git check-ignore -q 回 1、提醒回到舊措辭;
    規則在 docs/.gitignore、根目錄 .gitignore、.git/info/exclude 三種各一。應抓到的錯:提醒指的來源不是真正蓋到的那支(例如一律說根目錄)。"""
    m = _tqg_module()
    for src, rule in (("docs/.gitignore", ".governance-log.jsonl"), (".gitignore", "docs/.governance-log.jsonl"),
                      (".git/info/exclude", "docs/.governance-log.jsonl")):
        root, mb, h, git = _ig_repo({src: rule + "\n"})
        st = m._gov_ledger_ignored(root)
        check(f"S8 {src}:判被忽略、規則指到那支檔", st[0] == "ignored" and st[1].startswith(src + ":1:"), st)
        f = root / st[1].split(":1:")[0]
        f.write_text("", encoding="utf-8")
        check(f"S8 {src}:拿掉那條規則後 check-ignore -q 回 1", git("check-ignore", "-q", "docs/.governance-log.jsonl").returncode == 1, "")
        cs = _ig_unreadable(root, mb, h)
        check(f"S8 {src}:提醒回到舊措辭", cs and "被 git 忽略" not in cs[0]["message"] and "合併時" in cs[0]["message"], cs)


def _ig_sg_repo(tag, ignored):
    """單平台規格閘 fixture(_rb_sg_repo);ignored=True 時把治理帳移出版控並在 .gitignore 忽略它。"""
    d, kg = _rb_sg_repo(tag)
    if ignored:
        import subprocess as _sp
        _sp.run(["git", "-C", str(d), "rm", "-q", "--cached", "docs/.governance-log.jsonl"])
        (d / ".gitignore").write_text("docs/.governance-log.jsonl\n", encoding="utf-8")
        _sg_commit(d, "ignore ledger")
    return d, kg


def t_spec_gate_redbase_ledger_ignored():
    """[紅燈版實跑三缺口 S9] 規格閘寫出紅燈版而治理帳被 git 忽略:當場多印一行,講留痕進不了提交、推送時會列成沒有留痕;沒被忽略不印。
    應抓到的錯:寫紅燈版時不問忽略 → 使用者要到推送時才知道。"""
    for ignored in (True, False):
        d, kg = _ig_sg_repo("igsg" + ("1" if ignored else "0"), ignored)
        (d / "green_keeps_ok").write_text("")
        _sg_plan2(kg, "甲", ["- [S1] 結帳滿千應打九折 [test:checkout_discount]"])
        r = run(kg, "spec-gate", "Projects/甲_計劃")
        check(f"★前置★ 寫出紅燈版(忽略={ignored})", r.returncode == 0 and "紅燈版: 存在" in r.stdout, r.stdout[-500:])
        said = "治理帳被 git 忽略" in r.stderr and "進不了提交" in r.stderr
        check(f"S9 治理帳{'被忽略:多印一行(走錯誤輸出,同規格閘其他留痕寫不進帳的提醒)' if ignored else '沒被忽略:不印'}", said == ignored, r.stderr[-600:])


def t_doctor_gov_ledger_ignored():
    """[紅燈版實跑三缺口 S10] 治理帳被 git 忽略時 doctor 另起一段唸它與蓋到的規則;沒被忽略不唸。
    應抓到的錯:只在紅燈版提醒裡講 → 不用紅燈版的專案,CI 讀不到代碼審留痕沒人知道。"""
    for ignored in (True, False):
        _d, kg = _ig_sg_repo("igdr" + ("1" if ignored else "0"), ignored)
        r = run(kg, "doctor", "--verbose")
        said = "治理帳被 git 忽略" in r.stdout and ".gitignore:1:docs/.governance-log.jsonl" in r.stdout
        check(f"S10 治理帳{'被忽略:doctor 唸' if ignored else '沒被忽略:doctor 不唸'}", said == ignored, r.stdout[-800:])


def t_spec_gate_redbase_bookkeeping():
    """[S11] governance/redbase/ 只新增紀錄檔時代碼審留痕照樣有效;那裡出現程式檔照舊不算簿記。翻紅釘:清單沒加這個資料夾 → 紅。"""
    m = _tqg_module()
    root, mb, commit = _rb_repo()
    h1 = commit({"governance/redbase/甲/SPEC-j0000001.json": '{"version": 1}\n'})
    ok, why, _u = m._codeloop_record_valid_ex(root, mb, h1)
    check("S11 只新增紅燈版紀錄:留痕照樣有效", ok, why)
    h2 = commit({"governance/redbase/甲/evil.py": "print(1)\n"})
    ok2, why2, _u2 = m._codeloop_record_valid_ex(root, h1, h2)
    check("S11 紅燈版資料夾裡出現程式檔:不算簿記", not ok2, why2)
    h3 = commit({"governance/redbase/甲/Evil.kt": "fun x() = 1\n"})
    ok3, why3, _u3 = m._codeloop_record_valid_ex(root, h2, h3)
    check("S11 紅燈版資料夾裡出現 .kt:不算簿記", not ok3, why3)


def _rb_sg_repo(tag):
    """kotlin-junit 的半套規格閘 fixture:假執行器看 green_<方法> 標記檔(有=綠、沒有=紅);vault docs/x-knowledge。"""
    import json as _j
    import subprocess as _sp
    d = mkvault().parent.parent / tag
    _sp.run(["git", "init", "-q", str(d)])
    (d / "run.py").write_text("import os, sys\nm = sys.argv[1]\nsys.exit(0 if os.path.exists('green_' + m) else 1)\n", encoding="utf-8")
    (d / ".lumos").mkdir()
    (d / ".lumos" / "config.json").write_text(_j.dumps({"test_profile": "kotlin-junit", "test": {"run_cmd": "python3 run.py {method}"}}),
                                              encoding="utf-8")
    t = d / "app" / "src" / "test" / "java" / "x"
    t.mkdir(parents=True)
    (t / "CalcTest.kt").write_text(_tqg_kt(_rb_fn("        assertEquals(900, checkout(1000))"),
                                           _rb_fn("        assertEquals(1, f())", name="keeps_ok"),
                                           _rb_fn("        assertEquals(2, g())", name="second_red")), encoding="utf-8")
    kg = d / "docs" / "x-knowledge"
    (kg / "Projects").mkdir(parents=True)
    (d / "docs" / ".governance-log.jsonl").write_text(_RB_LEDGER0 + "\n", encoding="utf-8")
    _sp.run(["git", "-C", str(d), "add", "-A"])
    _sp.run(["git", "-C", str(d), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "base", "--no-verify"])
    return d, kg


def _rb_gov(d, kind):
    import json as _j
    p = d / "docs" / ".governance-log.jsonl"
    return [_j.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip() and _j.loads(x).get("kind") == kind]


def t_spec_gate_redbase_written_on_red():
    """[S1] 規格閘寫留痕而有判紅的 Kotlin 測試:寫 version 1 的紅燈版(測試名、條款清單、路徑、函式鍵、檔內容),兩筆留痕都帶 redbase;
    同一支測試綁兩條條款只一列;同條款一紅一綠只存紅的;再跑一次內容沒變不重複存;逾時、Python、找到不只一處、非 UTF-8、超長行、
    不在 repo 根底下、被 git 忽略、判紅後檔案又被改的不存並記原因。翻紅釘:不分紅綠全存、不去重、逾時照存、讀檔後不比 sha → 紅。"""
    import hashlib
    import json as _j
    m = _tqg_module()
    d, kg = _rb_sg_repo("rb1")
    (d / "green_keeps_ok").write_text("")
    _sg_plan2(kg, "甲", ["- [S1] 結帳滿千應打九折 [test:checkout_discount]",
                         "- [S2] 結帳應同時給第二個紅 [test:second_red] [test:keeps_ok]"])
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    check("★前置★ 風險低 PASS 並留痕", r.returncode == 0 and len(_sg_records(kg)) == 1, (r.stdout + r.stderr)[-800:])
    rec = _sg_records(kg)[0]
    gov = _rb_gov(d, "spec-gate-record")
    check("S1 兩筆留痕都帶 redbase", "redbase" in rec and gov and gov[-1].get("redbase") == rec["redbase"], (rec.get("redbase"), gov[-1:] if gov else gov))
    p = d / rec["redbase"]["path"]
    data = p.read_bytes()
    j = _j.loads(data)
    check("S1 檔案指紋對得上、version 1、在 governance/redbase/ 底下",
          hashlib.sha256(data).hexdigest() == rec["redbase"]["sha256"] and j["version"] == 1
          and rec["redbase"]["path"].startswith("governance/redbase/"), rec["redbase"])
    names = sorted(t["name"] for t in j["tests"])
    check("S1 只存紅的兩支(同條款一紅一綠只存紅的)", names == ["checkout_discount", "second_red"], j["tests"])
    cd = next(t for t in j["tests"] if t["name"] == "checkout_discount")
    check("S1 那一列帶條款清單、路徑、函式鍵", cd["clauses"] == ["S1"] and cd["path"] == _TQG_T and cd["key"] == "CalcTest.checkout_discount", cd)
    check("S1 檔內容就是當時的測試檔", j["files"][_TQG_T] == (d / _TQG_T).read_text(encoding="utf-8"), "")
    check("S1 綠的那支記進 redbase_skipped", any(x.get("name") == "keeps_ok" for x in rec.get("redbase_skipped") or []), rec.get("redbase_skipped"))
    check("S1 redbase_skipped_n 記總數", rec.get("redbase_skipped_n") == len(rec.get("redbase_skipped") or []) >= 1, rec.get("redbase_skipped_n"))
    check("S1 寫紅燈版時講明整支測試檔會跟著提交", "整支" in r.stdout, r.stdout[-600:])
    _sg_commit(d, "after gate")
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    rec2 = _sg_records(kg)[-1]
    check("S1 再跑一次內容沒變:不重複存(不帶 redbase、原因記內容相同)",
          r.returncode == 0 and "redbase" not in rec2 and any("相同" in x.get("reason", "") for x in rec2.get("redbase_skipped") or []),
          (rec2.get("redbase"), rec2.get("redbase_skipped")))
    # 判法單元:逾時、Python、多處、非 UTF-8、超長行、不在 repo 根底下、被忽略
    rr = d
    plats = m.load_platforms(rr)["platforms"]
    plat = next(iter(plats))
    def row(meth, v="red", detail="", pl=plat):
        return ("S1", pl, meth, v, "", detail)
    caps, _sk, _g = m._redbase_collect(rr, [("S1", plat, "checkout_discount", "red", "", ""), ("S4", plat, "checkout_discount", "red", "", "")], plats)
    check("S1 同一支測試綁兩條條款:只一份、條款合併", len(caps) == 1 and caps[0]["clauses"] == {"S1", "S4"}, caps)
    caps, skipped, _greens = m._redbase_collect(rr, [row("checkout_discount", detail="超時(>180s)")], plats)
    check("S1 逾時的紅不存", not caps and any("逾時" in r_ for _n, r_ in skipped), skipped)
    (d / "app" / "src" / "test" / "java" / "x" / "Dup.kt").write_text(_tqg_kt(_rb_fn("        assertEquals(1, h())")).replace("CalcTest", "Dup"), encoding="utf-8")
    caps, skipped, _g = m._redbase_collect(rr, [row("checkout_discount")], plats)
    check("S1 測試名在兩支檔都有:不存", not caps and any("不只一" in r_ for _n, r_ in skipped), skipped)
    (d / "app" / "src" / "test" / "java" / "x" / "Dup.kt").unlink()
    (d / _TQG_T).write_bytes((d / _TQG_T).read_bytes().replace(b"assertEquals(900", b"assertEquals(\xff900"))
    caps, skipped, _g = m._redbase_collect(rr, [row("checkout_discount")], plats)
    check("S1 檔不是合法 UTF-8:不存", not caps and any("UTF-8" in r_ for _n, r_ in skipped), skipped)
    (d / _TQG_T).write_text(_tqg_kt(_rb_fn("        assertEquals(900, checkout(1000))"), "// " + "x" * 25000 + "\n"), encoding="utf-8")
    caps, skipped, _g = m._redbase_collect(rr, [row("checkout_discount")], plats)
    check("S1 有超過 2 萬字的行:不存", not caps and any("2 萬" in r_ for _n, r_ in skipped), skipped)
    (d / _TQG_T).write_text(_tqg_kt(_rb_fn("        assertEquals(900, checkout(1000))")), encoding="utf-8")
    ig = d / "app" / "src" / "test" / "java" / "x" / "IgnoredTest.kt"
    ig.write_text(_tqg_kt(_rb_fn("        assertEquals(3, k())", name="ignored_case")).replace("CalcTest", "IgnoredTest"), encoding="utf-8")
    (d / ".gitignore").write_text("app/src/test/java/x/IgnoredTest.kt\n", encoding="utf-8")
    caps, skipped, _g = m._redbase_collect(rr, [row("ignored_case")], m.load_platforms(rr)["platforms"])
    check("S1 被 git 忽略(沒追蹤)的檔:不存", not caps and any("忽略" in r_ for _n, r_ in skipped), skipped)
    (d / ".gitignore").unlink()
    ig.unlink()
    caps, skipped, _g = m._redbase_collect(rr, [row("checkout_discount")], plats)
    check("★前置★ 恢復後收得到", len(caps) == 1, skipped)
    (d / _TQG_T).write_text(_tqg_kt(_rb_fn("        assertEquals(800, checkout(1000))")), encoding="utf-8")
    field, sk2 = m._redbase_write(rr, "甲", "SPEC-k0000001", caps, [], [])
    check("S1 判紅後檔案又被改:不存、原因記下", field is None and any("又被改" in r_ for _n, r_ in sk2), sk2)
    py = {"py": {"profile_name": "python", "profile": m.TEST_PROFILES["python"], "root": d}}
    caps, skipped, _g = m._redbase_collect(rr, [row("t_x", pl="py")], py)
    check("S1 Python 的測試不存、原因寫不是 Kotlin 或 Java", not caps and any("不是 Kotlin 或 Java" in r_ for _n, r_ in skipped), skipped)
    _rb_writer_edges(m, d)


def _rb_writer_edges(m, d):
    """[S1 代碼審 r1] 寫入端的邊界:跨平台同名、JSON 跳脫後超過 5 MB、紅燈版路徑被忽略或是符號連結、上一份紅燈版是符號連結或版本不認得、
    不存原因被判綠擠掉、讀不出治理帳要出聲。"""
    import hashlib
    import json as _j
    kt = m.TEST_PROFILES["kotlin-junit"]
    for sub, cls in (("android", "ATest"), ("backend", "BTest")):
        f = d / sub / "app" / "src" / "test" / "java" / "x" / f"{cls}.kt"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(_tqg_kt(_rb_fn("        assertEquals(1, calc())", name="shouldCalc")).replace("CalcTest", cls), encoding="utf-8")
    two = {"android": {"profile_name": "kotlin-junit", "profile": kt, "root": d / "android"},
           "backend": {"profile_name": "kotlin-junit", "profile": kt, "root": d / "backend"}}
    caps, sk, _g = m._redbase_collect(d, [("S1", "android", "shouldCalc", "red", "", ""), ("S2", "backend", "shouldCalc", "red", "", "")], two)
    check("S1 r1 跨平台同名兩支都紅:各收一份", sorted(c["path"] for c in caps) == ["android/app/src/test/java/x/ATest.kt",
                                                                                 "backend/app/src/test/java/x/BTest.kt"], (caps, sk))
    caps, sk, greens = m._redbase_collect(d, [("S1", "android", "shouldCalc", "green", "", ""), ("S2", "backend", "shouldCalc", "red", "", "")], two)
    check("S1 r1 跨平台同名一綠一紅:紅的那個平台照收", [c["path"] for c in caps] == ["backend/app/src/test/java/x/BTest.kt"], (caps, sk))
    check("S1 r1 判綠記到平台", ("android", "shouldCalc") in greens and ("backend", "shouldCalc") not in greens, greens)
    bc = dict(caps[0]) if caps else {}
    check("S1 r2 別的平台判綠過的同名測試:這個平台照存", bc and m._redbase_cap_reason(bc, {("android", "shouldCalc")}, {}) is None, bc.get("plat"))
    check("★前置★ 同平台判綠過就不存", bc and "曾判綠" in (m._redbase_cap_reason(bc, {("backend", "shouldCalc")}, {}) or ""), "")
    plats = m.load_platforms(d)["platforms"]
    plat = next(iter(plats))
    caps, _sk, _g = m._redbase_collect(d, [("S1", plat, "checkout_discount", "red", "", "")], plats)
    check("★前置★ 收得到 checkout_discount", len(caps) == 1, _sk)
    # JSON 跳脫後超過 5 MB(原文沒超過)
    big = d / "app" / "src" / "test" / "java" / "x" / "Quote.kt"
    text = "// " + ('"' * 60 + "\n// ") * 70000 + "\n"
    big.write_text(text, encoding="utf-8")
    c = {"name": "q", "path": "app/src/test/java/x/Quote.kt", "key": "Quote.q", "text": text, "body": "x",
         "sha": hashlib.sha256(text.encode("utf-8")).hexdigest(), "abs": big, "clauses": {"S9"}, "plat": plat}
    check("★前置★ 原文在 5 MB 內、跳脫後超過", len(text.encode()) < 5_000_000 < len(_j.dumps(text).encode()), len(text.encode()))
    field, sk = m._redbase_write(d, "甲", "SPEC-w0000001", [c, *caps], [], [])
    check("S1 r1 JSON 跳脫後超過 5 MB:那一支不存、其他照存", field is not None and [n for n, r_ in sk if "5 MB" in r_] == ["q"], (field, sk))
    big.unlink()
    # 同一支檔 800 支紅的測試:只讀、只切一次
    many = d / "app" / "src" / "test" / "java" / "x" / "ManyTest.kt"
    many.write_text(_tqg_kt(*[_rb_fn(f"        assertEquals({i}, f{i}())", name=f"m{i}") for i in range(800)]).replace("CalcTest", "ManyTest"),
                    encoding="utf-8")
    t0 = _cpu_now()
    mc, _msk, _mg = m._redbase_collect(d, [("S1", plat, f"m{i}", "red", "", "") for i in range(800)], m.load_platforms(d)["platforms"])
    dt = _cpu_now() - t0
    check("S1 r1 同一支檔 800 支紅的測試:3 秒內收完", len(mc) == 800 and dt < 3.0, (len(mc), f"{dt:.2f}s"))
    # r2:上一份紅燈版有 800 支時,寫入端讀它也只切一次
    pdoc = _j.dumps({"version": 1, "tests": [{"name": c_["name"], "clauses": ["S1"], "path": c_["path"], "key": c_["key"]} for c_ in mc],
                     "files": {mc[0]["path"]: mc[0]["text"]}}, ensure_ascii=False).encode("utf-8")
    prel = "governance/redbase/甲/SPEC-w0000099.json"
    (d / prel).parent.mkdir(parents=True, exist_ok=True)
    (d / prel).write_bytes(pdoc)
    t0 = _cpu_now()
    _g2, prev = m._redbase_branch_state(d, "甲", [{"loop": "甲", "kind": "spec-gate-record", "redbase": {"path": prel, "sha256": hashlib.sha256(pdoc).hexdigest()}}])
    dt = _cpu_now() - t0
    check("S1 r2 寫入端讀 800 支的上一份紅燈版:3 秒內", len(prev) == 800 and dt < 3.0, (len(prev), f"{dt:.2f}s"))
    (d / prel).unlink()
    many.unlink()
    # 不存原因不被判綠擠掉
    rec = {"loop": "甲", "token": "SPEC-w0000002"}
    (d / _TQG_T).write_text((d / _TQG_T).read_text(encoding="utf-8") + "\n", encoding="utf-8")   # 判紅後又被改
    m._redbase_attach(d, rec, (caps, [(f"g{i}", "判綠") for i in range(25)], set()))
    check("S1 r1 判綠很多時,判紅後又被改的那支原因照記", any(x["name"] == "checkout_discount" and "又被改" in x["reason"]
                                                           for x in rec.get("redbase_skipped") or []), rec.get("redbase_skipped"))
    caps, _sk, _g = m._redbase_collect(d, [("S1", plat, "checkout_discount", "red", "", "")], plats)
    # 紅燈版路徑被 git 忽略
    (d / ".gitignore").write_text("governance/redbase/\n", encoding="utf-8")
    field, sk = m._redbase_write(d, "甲", "SPEC-w0000003", caps, [], [])
    check("S1 r1 紅燈版路徑被 git 忽略:不寫、講原因", field is None and any("忽略" in r_ for _n, r_ in sk), sk)
    (d / ".gitignore").unlink()
    # 紅燈版資料夾是符號連結(指到 repo 外)
    outside = Path(tempfile.mkdtemp(prefix="gctl-rb-out-"))
    rbd = d / "governance" / "redbase"
    moved = d / "governance" / "redbase.bak"
    if rbd.exists():
        rbd.rename(moved)
    rbd.parent.mkdir(exist_ok=True)
    rbd.symlink_to(outside, target_is_directory=True)
    field, sk = m._redbase_write(d, "甲", "SPEC-w0000004", caps, [], [])
    check("S1 r1 紅燈版資料夾是符號連結:不寫到外面", field is None and not any(outside.rglob("*.json")) and any("符號連結" in r_ for _n, r_ in sk),
          (field, sk, list(outside.rglob("*"))))
    rbd.unlink()
    if moved.exists():
        moved.rename(rbd)
    # 上一份紅燈版是符號連結、或版本不認得:不拿來去重
    body_doc = _j.dumps({"version": 1, "tests": [{"name": "checkout_discount", "clauses": ["S1"], "path": _TQG_T, "key": "CalcTest.checkout_discount"}],
                         "files": {_TQG_T: caps[0]["text"]}}, ensure_ascii=False).encode("utf-8")
    ext = outside / "prev.json"
    ext.write_bytes(body_doc)
    link = d / "governance" / "redbase" / "甲" / "link.json"
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(ext)
    rows = [{"loop": "甲", "kind": "spec-gate-record", "redbase": {"path": "governance/redbase/甲/link.json", "sha256": hashlib.sha256(body_doc).hexdigest()}}]
    field, sk = m._redbase_write(d, "甲", "SPEC-w0000005", caps, [], rows)
    check("S1 r1 上一份紅燈版是符號連結:不跟過去、照存", field is not None, sk)
    link.unlink()
    v2 = body_doc.replace(b'"version": 1', b'"version": 2')
    (d / "governance" / "redbase" / "甲" / "v2.json").write_bytes(v2)
    rows = [{"loop": "甲", "kind": "spec-gate-record", "redbase": {"path": "governance/redbase/甲/v2.json", "sha256": hashlib.sha256(v2).hexdigest()}}]
    field, sk = m._redbase_write(d, "甲", "SPEC-w0000006", caps, [], rows)
    check("S1 r1 上一份紅燈版版本不認得:不拿來去重、照存", field is not None, sk)
    # 讀不出治理帳要出聲
    real = m._gov_rows_delta
    m._gov_rows_delta = lambda *a, **k: (None, None, "頂端")
    try:
        say = _tqg_say(m._redbase_branch_rows, d)
    finally:
        m._gov_rows_delta = real
    check("S1 r1 寫入端讀不出治理帳:印一句", "讀不出" in say, say)


def t_spec_gate_redbase_skips_after_green():
    """[S6] 這條分支上規格閘曾把一支 Kotlin 綁定測試判綠(風險低「新行為沒紅」擋下那次也算),之後又判紅:寫 spec-gate-green 事件、
    之後不存那支的紅燈版,redbase_skipped 原因寫「曾判綠」;擋下訊息的補跑步驟多一句「這樣補跑的測試不會有紅燈版」。
    翻紅釘:綠時不寫事件、寫入前不看分支上的判綠事件、補跑步驟沒那句 → 紅。"""
    d, kg = _rb_sg_repo("rb6")
    _sg_plan2(kg, "甲", ["- [S1] 結帳滿千應打九折 [test:checkout_discount]"])
    (d / "green_checkout_discount").write_text("")
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    out = r.stdout + r.stderr
    check("★前置★ 實作後才跑:擋下並印補跑步驟", r.returncode == 1 and "實作後才跑" in out, out[-600:])
    check("S6 補跑步驟多一句不會有紅燈版", "這樣補跑的測試不會有紅燈版" in out, out[-800:])
    ev = _rb_gov(d, "spec-gate-green")
    check("S6 判綠時寫一筆 spec-gate-green 事件", ev and "checkout_discount" in (ev[-1].get("tests") or []) and ev[-1].get("loop") == "甲", ev)
    (d / "green_checkout_discount").unlink()
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    rec = _sg_records(kg)[-1] if _sg_records(kg) else {}
    check("★前置★ 換成空殼後跑紅、PASS 並留痕", r.returncode == 0 and rec, (r.stdout + r.stderr)[-600:])
    check("S6 曾判綠的那支不存紅燈版、原因寫曾判綠",
          "redbase" not in rec and any(x.get("name") == "checkout_discount" and "曾判綠" in x.get("reason", "") for x in rec.get("redbase_skipped") or []),
          (rec.get("redbase"), rec.get("redbase_skipped")))
    # 判綠只看這條分支:主線上早就有的判綠事件不算
    import json as _j
    import subprocess as _sp
    d2, kg2 = _rb_sg_repo("rb6b")
    old = _j.dumps({"gate": "spec-gate", "kind": "spec-gate-green", "loop": "甲", "tests": ["checkout_discount"],
                    "items": [["kotlin-junit", "checkout_discount"]]}, ensure_ascii=False)
    led = d2 / "docs" / ".governance-log.jsonl"
    led.write_text(led.read_text(encoding="utf-8") + old + "\n", encoding="utf-8")
    _sg_commit(d2, "main 上的舊判綠")
    _sp.run(["git", "-C", str(d2), "update-ref", "refs/remotes/origin/main", "HEAD"])
    _sp.run(["git", "-C", str(d2), "checkout", "-q", "-b", "feat"])
    _sg_plan2(kg2, "甲", ["- [S1] 結帳滿千應打九折 [test:checkout_discount]"])
    r = run(kg2, "spec-gate", "Projects/甲_計劃")
    rec2 = _sg_records(kg2)[-1] if _sg_records(kg2) else {}
    check("S6 主線上早就有的判綠不算:這條分支跑紅照存", r.returncode == 0 and "redbase" in rec2, (rec2.get("redbase_skipped"), (r.stdout + r.stderr)[-400:]))


def _gb_repo(tag):
    """治理帳被 git 忽略的規格閘 fixture(_ig_sg_repo)加一份計劃,主線記成 origin/main → (專案根, vault, 主線分支名, git)。"""
    import subprocess as _sp
    d, kg = _ig_sg_repo(tag, True)
    _sg_plan2(kg, "甲", ["- [S1] 結帳滿千應打九折 [test:checkout_discount]"])

    def git(*a):
        return _sp.run(["git", "-C", str(d), *a], capture_output=True, text=True)
    main = git("symbolic-ref", "--short", "HEAD").stdout.strip()
    git("update-ref", "refs/remotes/origin/main", "HEAD")
    return d, kg, main, git


def _gb_red(kg):
    """跑一次規格閘(假執行器判紅)→ (留痕, 輸出)。"""
    r = run(kg, "spec-gate", "Projects/甲_計劃")
    recs = _sg_records(kg)
    return (recs[-1] if recs else {}), r.stdout + r.stderr


def t_spec_gate_redbase_green_other_branch():
    """[判綠紀錄限本分支 S1 S2 S6 S9] 治理帳被 git 忽略時,規格閘只認這條分支(同一個分支名、head_sha 是目前 HEAD 的祖先)留下的判綠紀錄與上一份紅燈版。
    應抓到的錯:讀工作目錄整本帳 → 別條分支的判綠漏過來,新分支一個紅燈版都不存(考場實測);寫判綠不記分支名 → 從同一個提交開新分支重來照樣漏;
    只看祖先不看名字、只看名字不看祖先、提交不存在當成判不了照留,各自紅。"""
    import json as _j
    # S1:別條分支(同一個提交上)判綠過,新分支照存;S2:同一條分支照舊不存
    d, kg, main, git = _gb_repo("gb1")
    git("checkout", "-q", "-b", "featA")
    (d / "green_checkout_discount").write_text("")
    run(kg, "spec-gate", "Projects/甲_計劃")
    ev = _rb_gov(d, "spec-gate-green")
    check("S1 判綠紀錄記下分支名", ev and ev[-1].get("ref") == "featA", ev)
    (d / "green_checkout_discount").unlink()
    git("checkout", "-q", "-b", "featB", main)
    rec, out = _gb_red(kg)
    check("S1 別條分支判綠過:新分支跑紅照存紅燈版", "redbase" in rec, (rec.get("redbase_skipped"), out[-500:]))
    check("S1 新留痕也記下分支名", (_rb_gov(d, "spec-gate-record") or [{}])[-1].get("ref") == "featB", _rb_gov(d, "spec-gate-record"))
    git("checkout", "-q", "featA")
    git("tag", "featA")   # 有同名 tag 時 symbolic-ref --short 回 heads/featA,分支名要照樣對得上
    rec, out = _gb_red(kg)
    check("S2 同一條分支判綠過(另有同名 tag):照舊不存、原因寫曾判綠",
          "redbase" not in rec and any("曾判綠" in x.get("reason", "") for x in rec.get("redbase_skipped") or []),
          (rec.get("redbase"), rec.get("redbase_skipped"), out[-400:]))
    # S2:沒有分支名也沒有 head_sha 的舊紀錄照舊算
    d, kg, main, git = _gb_repo("gb2")
    git("checkout", "-q", "-b", "featA")
    old = _j.dumps({"gate": "spec-gate", "kind": "spec-gate-green", "loop": "甲", "tests": ["checkout_discount"],
                    "items": [["kotlin-junit", "checkout_discount"]]}, ensure_ascii=False)
    led = d / "docs" / ".governance-log.jsonl"
    led.write_text(led.read_text(encoding="utf-8") + old + "\n", encoding="utf-8")
    rec, out = _gb_red(kg)
    check("S2 沒有分支名與 head_sha 的舊判綠紀錄:照舊不存", "redbase" not in rec, (rec.get("redbase"), out[-400:]))
    # S6:同名分支刪掉重開,舊提交不再是祖先 → 照存;head_sha 指的提交根本不存在 → 照存
    d, kg, main, git = _gb_repo("gb3")
    git("checkout", "-q", "-b", "featA")
    (d / "note.txt").write_text("x")
    git("add", "note.txt")
    git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "分支上的提交", "--no-verify")
    (d / "green_checkout_discount").write_text("")
    run(kg, "spec-gate", "Projects/甲_計劃")
    (d / "green_checkout_discount").unlink()
    git("checkout", "-q", main)
    ev3 = _rb_gov(d, "spec-gate-green")
    green_sha = ev3[-1].get("head_sha") if ev3 else None
    git("branch", "-q", "-D", "featA")
    git("checkout", "-q", "-b", "featA")
    anc = git("merge-base", "--is-ancestor", green_sha or "x", "HEAD").returncode
    check("★前置★ 判綠紀錄寫進帳、記了分支名,同名重開後那個提交已不是祖先",
          ev3 and ev3[-1].get("ref") == "featA" and anc == 1, (ev3[-1:] if ev3 else ev3, anc))
    rec, out = _gb_red(kg)
    check("S6 同名重開、判綠那時的提交不是祖先:照存", "redbase" in rec, (rec.get("redbase_skipped"), out[-500:]))
    d, kg, main, git = _gb_repo("gb4")
    git("checkout", "-q", "-b", "featA")
    gone = _j.dumps({"gate": "spec-gate", "kind": "spec-gate-green", "loop": "甲", "tests": ["checkout_discount"],
                     "items": [["kotlin-junit", "checkout_discount"]], "head_sha": "ab" * 20}, ensure_ascii=False)
    led = d / "docs" / ".governance-log.jsonl"
    led.write_text(led.read_text(encoding="utf-8") + gone + "\n", encoding="utf-8")
    rec, out = _gb_red(kg)
    check("S6 head_sha 指的提交不存在(完整 repo):照存", "redbase" in rec, (rec.get("redbase_skipped"), out[-500:]))
    # S9:別條分支存的紅燈版不拿來去重
    d, kg, main, git = _gb_repo("gb5")
    git("checkout", "-q", "-b", "featA")
    rec, out = _gb_red(kg)
    check("★前置★ 第一條分支存了紅燈版", "redbase" in rec, out[-400:])
    git("checkout", "-q", "-b", "featC", main)
    rec, out = _gb_red(kg)
    check("S9 別條分支的上一份紅燈版不拿來去重:照存", "redbase" in rec, (rec.get("redbase_skipped"), out[-500:]))
    git("checkout", "-q", "featA")
    rec, out = _gb_red(kg)
    check("S9 同一條分支照舊去重:跟上一份相同不存",
          "redbase" not in rec and any("上一份" in x.get("reason", "") for x in rec.get("redbase_skipped") or []),
          (rec.get("redbase"), rec.get("redbase_skipped"), out[-400:]))


def t_spec_gate_redbase_green_tracked_unfiltered():
    """[判綠紀錄限本分支 S7] 治理帳進版控時不做祖先與分支名過濾:這條分支自己的判綠紀錄,head_sha 因為改寫提交不再是祖先,照舊算判綠過、不存紅燈版。
    應抓到的錯:不管帳有沒有被忽略一律過濾 → 壓提交或 rebase 後自己的判綠被丟掉、多存一份實作後的紅燈版。"""
    import subprocess as _sp
    d, kg = _rb_sg_repo("gbt")
    _sg_plan2(kg, "甲", ["- [S1] 結帳滿千應打九折 [test:checkout_discount]"])

    def git(*a):
        return _sp.run(["git", "-C", str(d), *a], capture_output=True, text=True)
    git("update-ref", "refs/remotes/origin/main", "HEAD")
    git("checkout", "-q", "-b", "feat")
    (d / "note.txt").write_text("x")
    git("add", "note.txt")
    git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "分支上的提交", "--no-verify")
    (d / "green_checkout_discount").write_text("")
    run(kg, "spec-gate", "Projects/甲_計劃")
    ev = _rb_gov(d, "spec-gate-green")
    old_head = ev[-1].get("head_sha") if ev else None
    git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--amend", "-m", "改寫過的提交", "--no-verify")
    new_head = git("rev-parse", "HEAD").stdout.strip()
    anc = git("merge-base", "--is-ancestor", old_head or "x", "HEAD").returncode
    check("★前置★ 判綠時的提交已不是祖先", old_head and old_head != new_head and anc == 1, (old_head, new_head, anc))
    (d / "green_checkout_discount").unlink()
    rec, out = _gb_red(kg)
    check("S7 帳進版控:自己的判綠照舊算、不存紅燈版",
          "redbase" not in rec and any("曾判綠" in x.get("reason", "") for x in rec.get("redbase_skipped") or []),
          (rec.get("redbase"), rec.get("redbase_skipped"), out[-400:]))


def t_redbase_branch_rows_fallback_keeps():
    """[判綠紀錄限本分支 S8] 治理帳被忽略、但判不了是不是這條分支的(淺複製裡回「不是祖先」或查不到、部分複製、過了截止時間、超過上限)時,
    那幾筆照舊算進來並印一句說明;分支名不同、別份計劃的照丟(不用問 git)。超過上限時先問最新的。
    應抓到的錯:判不了就丟 → 結果看機器快慢;淺複製把「不是祖先」或查不到當真 → 丟掉真的祖先;部分複製照問 → git 自動連遠端抓;
    不印說明 → 使用者不知道沒過濾;上限先花在舊紀錄 → 最新的別分支判綠漏過來。"""
    import contextlib
    import io
    import json as _j
    import subprocess as _sp
    m = _tqg_module()
    d, kg, main, git = _gb_repo("gbf")
    git("checkout", "-q", "-b", "featA")
    h0 = git("rev-parse", "HEAD").stdout.strip()

    def ev(sha, ref=None, loop="甲"):
        e = {"gate": "spec-gate", "kind": "spec-gate-green", "loop": loop, "tests": ["checkout_discount"],
             "items": [["kotlin-junit", "checkout_discount"]], "head_sha": sha}
        if ref:
            e["ref"] = ref
        return _j.dumps(e, ensure_ascii=False)

    def rows(root, budget, ignored="ignored"):
        buf = io.StringIO()
        with contextlib.redirect_stderr(buf):
            got = m._redbase_branch_rows(root, "甲", ignored, budget)
        return [x.get("head_sha") for x in got if x.get("kind") == "spec-gate-green"], buf.getvalue()
    led = d / "docs" / ".governance-log.jsonl"
    led.write_text(led.read_text(encoding="utf-8") + ev("cd" * 20) + "\n" + ev(h0) + "\n" + ev(h0, "other") + "\n" + ev("ef" * 20, loop="乙") + "\n",
                   encoding="utf-8")
    # 過了截止時間:兩筆要問 git 的都判不了 → 照留;分支名不同、別份計劃的照丟
    shas, out = rows(d, -1)
    check("S8 過了截止時間:判不了的照留、分支名不同的照丟、別份計劃的不算", shas == ["cd" * 20, h0], shas)
    check("S8 過了截止時間:印一句幾筆判不了", "2 筆" in out and "照舊算進來" in out, out)
    # 超過上限:上限設 1,先問最新的(h0,是祖先、留),較舊的 cd 沒問到照留
    old = m._REDBASE_ANC_CAP
    try:
        m._REDBASE_ANC_CAP = 1
        shas, out = rows(d, 30)
    finally:
        m._REDBASE_ANC_CAP = old
    check("S8 超過上限:先問最新的,較舊的沒問到照留", shas == ["cd" * 20, h0], shas)
    check("S8 超過上限:印一句一筆判不了", "1 筆" in out and "照舊算進來" in out, out)
    forks = []
    real_fork = m._lens_fork_point
    try:
        m._lens_fork_point = lambda *a, **k: forks.append(1) or real_fork(*a, **k)
        shas, out = rows(d, 30)
        check("★對照★ 完整 repo、時間夠:不存在的提交丟、祖先留、不印", shas == [h0] and "照舊算進來" not in out, (shas, out))
        check("S8 帳被忽略、完整 repo:照舊算分岔點(帳曾進版控時要減掉主線上的舊判綠)", forks != [], len(forks))
        shas, out = rows(d, 30, "unknown")
        check("S8 判不了帳有沒有被忽略:不過濾,整本照算", shas == ["cd" * 20, h0, h0], shas)
        # 判不了是不是部分複製(git config 叫不起來或逾時):帳不是被忽略時不讀分岔點那一版、講明
        forks.clear()
        real_pc = m._git_partial_clone
        try:
            m._git_partial_clone = lambda *a, **k: None
            buf = io.StringIO()
            with contextlib.redirect_stderr(buf):
                got = m._redbase_branch_rows(d, "甲", "not")
        finally:
            m._git_partial_clone = real_pc
        check("S10 判不了是不是部分複製、帳進版控:不讀分岔點那一版、講明", got == [] and forks == [] and "判不了是不是" in buf.getvalue(),
              (got, len(forks), buf.getvalue()))
    finally:
        m._lens_fork_point = real_fork
    check("S10 git 叫不起來時部分複製判斷回判不了(None),不當成不是", m._git_partial_clone(d.parent / "gbf-沒有這個目錄") is None,
          m._git_partial_clone(d.parent / "gbf-沒有這個目錄"))
    real_fork = m._lens_fork_point
    try:
        m._lens_fork_point = lambda *a, **k: forks.append(1) or real_fork(*a, **k)
    finally:
        m._lens_fork_point = real_fork
    # 分離 HEAD:取不到分支名,只剩祖先判斷,記了別的分支名的照樣只看祖先
    git("checkout", "-q", "--detach", "featA")
    shas, out = rows(d, 30)
    check("S8 分離 HEAD:不比分支名、只看祖先", shas == [h0, h0], shas)
    # 還沒有提交的 HEAD:不問 git、照留,分支名不同照丟
    git("checkout", "-q", "--orphan", "orph")
    shas, out = rows(d, 30)
    check("S8 還沒有提交的 HEAD:不崩、不問祖先照留、分支名不同照丟", shas == ["cd" * 20, h0], shas)
    git("checkout", "-q", "-f", "featA")
    # 淺複製:查不到的提交、真祖先被截斷而回「不是祖先」,都照留
    git("checkout", "-q", "-b", "featS")
    (d / "note.txt").write_text("x")
    git("add", "note.txt")
    git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "分支上的提交", "--no-verify")
    sh = d.parent / "gbf-shallow"
    _sp.run(["git", "clone", "-q", "--depth", "1", "--no-local", "-b", "featS", str(d), str(sh)], capture_output=True)
    _sp.run(["git", "-C", str(sh), "fetch", "-q", "--depth", "1", "origin", main], capture_output=True)
    (sh / "docs").mkdir(exist_ok=True)
    (sh / "docs" / ".governance-log.jsonl").write_text(ev("cd" * 20) + "\n" + ev(h0) + "\n", encoding="utf-8")
    shallow = _sp.run(["git", "-C", str(sh), "rev-parse", "--is-shallow-repository"], capture_output=True, text=True).stdout.strip()
    rc1 = _sp.run(["git", "-C", str(sh), "merge-base", "--is-ancestor", h0, "HEAD"], capture_output=True).returncode
    check("★前置★ 淺複製建起來了、真祖先被截斷而回不是祖先", shallow == "true" and rc1 == 1, (shallow, rc1))
    shas, out = rows(sh, 30)
    check("S8 淺複製:查不到的提交與回不是祖先的真祖先都照留", shas == ["cd" * 20, h0], shas)
    check("S8 淺複製:印一句兩筆判不了", "2 筆" in out and "照舊算進來" in out, out)
    # 部分複製:整批不問 git(問本機沒有的提交會自動連遠端抓),照留
    pc = d.parent / "gbf-partial"
    _sp.run(["git", "clone", "-q", "--no-local", "-b", "featA", str(d), str(pc)], capture_output=True)
    _sp.run(["git", "-C", str(pc), "config", "core.repositoryformatversion", "1"])
    _sp.run(["git", "-C", str(pc), "config", "extensions.partialClone", "origin"])
    (pc / "docs").mkdir(exist_ok=True)
    (pc / "docs" / ".governance-log.jsonl").write_text(ev("ab" * 20) + "\n", encoding="utf-8")
    mark = d.parent / "gbf-fetched"
    if sys.platform != "win32":   # 遠端抓取程式換成留記號就失敗的小腳本:有記號 = git 為了查不到的提交去連遠端了
        upl = d.parent / "gbf-upload-pack.sh"
        upl.write_text(f"#!/bin/sh\ntouch '{mark}'\nexit 1\n", encoding="utf-8")
        upl.chmod(0o755)
        _sp.run(["git", "-C", str(pc), "config", "remote.origin.uploadpack", str(upl)])
        probe = _sp.run(["git", "-C", str(pc), "cat-file", "-e", ("ab" * 20) + "^{commit}"], capture_output=True)
        check("★前置★ 部分複製查本機沒有的提交會去連遠端", probe.returncode != 0 and mark.exists(), (probe.returncode, mark.exists()))
        mark.unlink(missing_ok=True)
    shas, out = rows(pc, 30)
    check("S8 部分複製:照留", shas == ["ab" * 20], shas)
    check("S8 部分複製:印一句", "1 筆" in out and "照舊算進來" in out, out)
    if sys.platform != "win32":
        check("S8 部分複製:沒有為了判祖先去連遠端", not mark.exists(), mark.exists())
    # 新式部分複製只寫 remote.<名>.promisor 與 partialCloneFilter,沒有 extensions.partialClone:照樣認得
    pc2 = d.parent / "gbf-partial2"
    _sp.run(["git", "clone", "-q", "--no-local", "-b", "featA", str(d), str(pc2)], capture_output=True)
    _sp.run(["git", "-C", str(pc2), "config", "remote.origin.promisor", "true"])
    _sp.run(["git", "-C", str(pc2), "config", "remote.origin.partialclonefilter", "blob:none"])
    (pc2 / "docs").mkdir(exist_ok=True)
    (pc2 / "docs" / ".governance-log.jsonl").write_text(ev("ab" * 20) + "\n", encoding="utf-8")
    if sys.platform != "win32":
        _sp.run(["git", "-C", str(pc2), "config", "remote.origin.uploadpack", str(upl)])
        probe = _sp.run(["git", "-C", str(pc2), "cat-file", "-e", ("ab" * 20) + "^{commit}"], capture_output=True)
        check("★前置★ 只寫 promisor 的複製查本機沒有的提交也會去連遠端", probe.returncode != 0 and mark.exists(), (probe.returncode, mark.exists()))
        mark.unlink(missing_ok=True)
    shas, out = rows(pc2, 30)
    check("S8 只寫 promisor 的部分複製:照留", shas == ["ab" * 20], shas)
    if sys.platform != "win32":
        check("S8 只寫 promisor 的部分複製:沒去連遠端", not mark.exists(), mark.exists())
    # 帳進版控(或判不了有沒有被忽略)的部分複製:讀分岔點那一版也會自動連遠端,整個不讀、講明這次沒有判綠觀測與去重
    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
        got = m._redbase_branch_rows(pc, "甲", "not")
    check("S10 部分複製、帳進版控:不讀分岔點那一版、講明沒有判綠觀測", got == [] and "部分複製" in buf.getvalue() and not mark.exists(),
          (got, buf.getvalue(), mark.exists()))
    forks2 = []
    real_fork2 = m._lens_fork_point
    try:
        m._lens_fork_point = lambda *a, **k: forks2.append(1) or real_fork2(*a, **k)
        shas, out = rows(pc, 30)
    finally:
        m._lens_fork_point = real_fork2
    check("S10 部分複製、帳被忽略:不算分岔點、直接讀工作目錄那份", forks2 == [] and shas == ["ab" * 20], (len(forks2), shas))
    # SHA-256 的 repo:帳被忽略時直接讀工作目錄那份,不經過只對 SHA-1 有效的空樹
    s2 = d.parent / "gbf-sha256"
    r256 = _sp.run(["git", "init", "-q", "--object-format=sha256", "-b", "featA", str(s2)], capture_output=True)
    check("★前置★ 這版 git 建得起 SHA-256 的 repo(建不起來就大聲失敗,不靜默略過)", r256.returncode == 0, r256.stderr)
    if r256.returncode == 0:
        (s2 / "f.txt").write_text("x")
        _sp.run(["git", "-C", str(s2), "add", "f.txt"])
        _sp.run(["git", "-C", str(s2), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "base", "--no-verify"])
        h256 = _sp.run(["git", "-C", str(s2), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        (s2 / "docs").mkdir()
        (s2 / "docs" / ".governance-log.jsonl").write_text(ev(h256, "featA") + "\n", encoding="utf-8")
        check("★前置★ SHA-256 的 repo 建起來了", len(h256) == 64, h256)
        shas, out = rows(s2, 30)
        check("S8 SHA-256 的 repo、帳被忽略:同分支的判綠照算、不說讀不出", shas == [h256] and "讀不出" not in out, (shas, out))
        shas, out = rows(s2, 30, "not")
        check("S8 SHA-256 的 repo、帳進版控、沒有分岔點:空樹照 repo 格式算、判綠照算", shas == [h256] and "讀不出" not in out, (shas, out))
    # 帳曾進版控、後來才改成忽略:主線上的舊判綠(head_sha 是祖先、沒記分支名)要照舊被分岔點那一版減掉
    d3, kg3 = _rb_sg_repo("gbtr")
    _sg_plan2(kg3, "甲", ["- [S1] 結帳滿千應打九折 [test:checkout_discount]"])

    def git3(*a):
        return _sp.run(["git", "-C", str(d3), *a], capture_output=True, text=True)
    hm = git3("rev-parse", "HEAD").stdout.strip()
    led3 = d3 / "docs" / ".governance-log.jsonl"
    led3.write_text(led3.read_text(encoding="utf-8") + ev(hm) + "\n", encoding="utf-8")
    _sg_commit(d3, "主線上的舊判綠")
    git3("update-ref", "refs/remotes/origin/main", "HEAD")
    git3("checkout", "-q", "-b", "feat")
    git3("rm", "-q", "--cached", "docs/.governance-log.jsonl")
    (d3 / ".gitignore").write_text("docs/.governance-log.jsonl\n", encoding="utf-8")
    _sg_commit(d3, "改成忽略治理帳")
    st3 = m._gov_ledger_ignored(d3)[0]
    check("★前置★ 帳已改成被忽略、主線那一版還有舊判綠", st3 == "ignored" and ev(hm) in git3("show", "origin/main:docs/.governance-log.jsonl").stdout, st3)
    shas, out = rows(d3, 30)
    check("S8 帳曾進版控後改成忽略:主線上的舊判綠照舊被減掉", hm not in shas, (shas, out))


def t_git_partial_clone_keys():
    """[判綠紀錄限本分支 S8 S10] 認部分複製照 git 的設計文件三個設定、照 git 自己的布林規則:extensions.partialClone、promisor 為真、
    partialCloneFilter 各自單獨就算;promisor 為假(false、0、等號後空字串)不算;裸鍵與 promisor = 2 算;遠端名含空白也切得對。
    應抓到的錯:只看一個設定、自己猜值的寫法(漏裸鍵、漏整數)、用空白切鍵與值(遠端名含空白時把 false 判成真)。"""
    import subprocess as _sp
    m = _tqg_module()
    root = mkvault().parent.parent / "gpc"
    _sp.run(["git", "init", "-q", str(root)])
    cfg = root / ".git" / "config"
    base = cfg.read_text(encoding="utf-8")
    cases = (
        ("沒有任何設定", "", False),
        ("只有 extensions.partialClone", "[extensions]\n\tpartialClone = origin\n", True),
        ("只有 promisor = true", '[remote "origin"]\n\tpromisor = true\n', True),
        ("只有 partialCloneFilter", '[remote "origin"]\n\tpartialCloneFilter = blob:none\n', True),
        ("沒有等號的裸鍵 promisor", '[remote "origin"]\n\tpromisor\n', True),
        ("promisor = 2", '[remote "origin"]\n\tpromisor = 2\n', True),
        ("promisor = false", '[remote "origin"]\n\tpromisor = false\n', False),
        ("promisor = 0", '[remote "origin"]\n\tpromisor = 0\n', False),
        ("promisor = 空字串", '[remote "origin"]\n\tpromisor =\n', False),
        ("遠端名含空白、promisor = false", '[remote "my remote"]\n\tpromisor = false\n', False),
        ("遠端名含空白、promisor = true", '[remote "my remote"]\n\tpromisor = true\n', True),
        ("promisor = 0k(單位字尾)", '[remote "origin"]\n\tpromisor = 0k\n', False),
        ("promisor = 0x0", '[remote "origin"]\n\tpromisor = 0x0\n', False),
        ("promisor = 010(八進位 8)", '[remote "origin"]\n\tpromisor = 010\n', True),
        ("promisor = TRUE", '[remote "origin"]\n\tpromisor = TRUE\n', True),
        ("promisor = 0_0(git 拒絕的寫法,寧可多小心)", '[remote "origin"]\n\tpromisor = 0_0\n', True),
        ("promisor = 0b0(git 判法照平台而定,寧可多小心)", '[remote "origin"]\n\tpromisor = 0b0\n', True),
    )
    # 0b0:glibc 2.38 起 C23 的字串轉整數認 0b,Linux 上新編的 git 讀成假、macOS 的 git 拒絕——git 自己兩平台不一,不對照
    no_compare = {"promisor = 0b0(git 判法照平台而定,寧可多小心)"}
    for label, extra, want in cases:
        cfg.write_text(base + extra, encoding="utf-8")
        if extra:
            gb = _sp.run(["git", "-C", str(root), "config", "--type=bool", "--get-regexp", r"^remote\..*\.promisor$"], capture_output=True, text=True)
            if "promisor" in extra and "partialCloneFilter" not in extra and gb.returncode == 0 and label not in no_compare:   # git 拒絕的寫法不對照
                check(f"★對照★ {label}:git 自己的布林判讀", gb.stdout.strip().endswith("true") == want, gb.stdout)
        got = m._git_partial_clone(root)
        check(f"{label} → {want}", got is want, got)
    cfg.write_text(base, encoding="utf-8")
    _sp.run(["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "c", "--no-verify"])
    real = m._git_partial_clone
    try:   # 判不了是不是部分複製(git 叫不起來或逾時):回頭條件那支當判不了,不當成「不是」
        m._git_partial_clone = lambda *a, **k: None
        why = m._drift_born_env_err(root)
    finally:
        m._git_partial_clone = real
    check("S8 判不了是不是部分複製:回頭條件那支判不了、講原因", why == "git 跑不起來", why)
    check("★對照★ 不是部分複製、有提交:回頭條件那支照常判", m._drift_born_env_err(root) is None, m._drift_born_env_err(root))


def t_lint_new_include_test_paths():
    """[S7] lint_new.include_test_paths 含 kt 時,新增告警閘要掃 src/test/ 底下的 kt 檔
    (預設照舊排除;值不是字串清單照沒設處理並警告;src/androidTest/ 本來就會掃、不受開關影響)。
    計劃:Projects/Android協程與API寫法機械檢查標準_計劃 範圍 5。"""
    import json as _j
    m = _lng_module()

    def run(cfg_section):
        root, git = _lng_repo("gctl-lnitp-")
        helper = Path(tempfile.mkdtemp(prefix="gctl-lnitp-h-"))
        cmd = _lng_fake_linter(helper, "k.py", [["Thread.sleep", "kt-test-thread-sleep", "[TEST-28] 睡;改用虛擬時間"]])
        _lng_declare(root, [cmd], ext="kt")
        if cfg_section is not None:
            (root / ".lumos" / "config.json").write_text(_j.dumps({"lint_new": cfg_section}), encoding="utf-8")
        for rel in ("app/src/test/kotlin/A.kt", "app/src/androidTest/kotlin/B.kt"):
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("fun a() {}\n", encoding="utf-8")
        git("add", "-A"); git("commit", "-m", "base")
        base = git("rev-parse", "HEAD").stdout.strip()
        for rel in ("app/src/test/kotlin/A.kt", "app/src/androidTest/kotlin/B.kt"):
            (root / rel).write_text("fun a() { Thread.sleep(10) }\n", encoding="utf-8")
        git("add", "-A"); git("commit", "-m", "壞")
        v = m._lint_new_verdict(root, f"{base}..HEAD")
        return v, sorted(c["file"] for c in v["new"])

    v, files = run({"include_test_paths": ["kt"]})
    check("S7 開了 kt:src/test/ 底下的新增告警被擋", v["blocked"] is True and "app/src/test/kotlin/A.kt" in files, str(files))
    check("S7 開了 kt:src/androidTest/ 照樣會掃", "app/src/androidTest/kotlin/B.kt" in files, str(files))
    v, files = run(None)
    check("S7 沒設:src/test/ 照舊不掃", "app/src/test/kotlin/A.kt" not in files, str(files))
    check("★對照★ 沒設:src/androidTest/ 本來就會掃", "app/src/androidTest/kotlin/B.kt" in files, str(files))
    v, files = run({"include_test_paths": "kt"})
    check("S7 值不是字串清單:照沒設處理", "app/src/test/kotlin/A.kt" not in files, str(files))
    check("S7 值不是字串清單:印警告", any("include_test_paths" in w for w in v["warnings"]), str(v["warnings"]))
    v, files = run({"include_test_paths": ["py"]})
    check("S7 只開別的副檔名:kt 測試檔照舊不掃", "app/src/test/kotlin/A.kt" not in files, str(files))
    cfg = m._lint_new_config(Path(tempfile.mkdtemp()), text=_j.dumps({"lint_new": {"include_test_paths": ["KT", ".kt"]}}).encode(), from_snapshot=True)
    check("S7 從快照讀設定也認得這個鍵(大小寫與前導點正規化)", cfg.get("include_test_paths") == frozenset({"kt"}), str(cfg.get("include_test_paths")))


def t_lint_new_test_path_rules():
    """[S11] lint_new.test_path_rules:原本會排除的測試檔只算清單裡的規則,其他檔照舊全算;推送前與回合結束同一套;
    沒寫照舊全算;不是字串清單要講不合法、照沒寫處理。計劃:Projects/Android新專案的套件漏洞擋得住_計劃 範圍 4。"""
    import json as _j
    m = _lng_module()
    t, d, src = "app/src/test/kotlin/A.kt", "app/src/androidTest/kotlin/B.kt", "app/src/main/kotlin/C.kt"

    def run(section, worktree=False):
        root, git = _lng_repo("gctl-lntpr-")
        helper = Path(tempfile.mkdtemp(prefix="gctl-lntpr-h-"))
        # 回合結束那條路只跑白名單裡的工具、不開 shell:這兩支換掉假工具才跑得起來,其餘走真的
        _lng_declare(root, [_lng_fake_linter(helper, "k.py", [["sleep(", "kt-sleep", "睡"], ["a11y(", "kt-a11y", "無障礙"]])], ext="kt")
        (root / ".lumos" / "config.json").write_text(_j.dumps({"lint_new": section}), encoding="utf-8")
        for rel in (t, d, src):
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text("fun a() {}\n", encoding="utf-8")
        git("add", "-A")
        git("commit", "-m", "base")
        base = git("rev-parse", "HEAD").stdout.strip()
        for rel in (t, d, src):
            (root / rel).write_text("fun a() {\n    sleep(10)\n    a11y()\n}\n", encoding="utf-8")
        if worktree:
            real = m._lint_wt_allow, m._lint_wt_argv
            try:
                m._lint_wt_allow, m._lint_wt_argv = (lambda cmd: (cmd, None)), (lambda *a: None)
                v = m._lint_new_verdict(root, None, worktree=True)
            finally:
                m._lint_wt_allow, m._lint_wt_argv = real
        else:
            git("add", "-A")
            git("commit", "-m", "壞")
            v = m._lint_new_verdict(root, f"{base}..HEAD")
        return v, sorted((c["file"], c["rule"]) for c in v["new"])

    rest = [(f, r) for f in (d, src) for r in ("kt-a11y", "kt-sleep")]
    for name, wt in (("推送前", False), ("回合結束", True)):
        v, got = run({"include_test_paths": ["kt"], "test_path_rules": ["kt-a11y"]}, wt)
        check(f"S11 {name}:測試檔只算清單裡的規則,別的檔照舊全算", got == sorted([*rest, (t, "kt-a11y")]), str((v["status"], v["reason"], got)))
        v, got = run({"include_test_paths": ["kt"]}, wt)
        check(f"★對照★ {name}:沒寫清單,測試檔全算(跟現在一樣)", got == sorted([*rest, (t, "kt-a11y"), (t, "kt-sleep")]), str((v["status"], v["reason"], got)))
    v, got = run({"test_path_rules": ["kt-a11y"]})
    check("S11 只寫清單、沒開 include_test_paths:測試檔照舊不看", got == sorted(rest), str(got))
    for bad in ("kt-a11y", [1], [""]):
        v, got = run({"include_test_paths": ["kt"], "test_path_rules": bad})
        check(f"S11 清單寫成 {bad!r}:講不合法、照沒寫處理(全算)", any("test_path_rules" in w for w in v["warnings"]) and (t, "kt-sleep") in got, str((v["warnings"], got)))
    # 整專案命令報的編譯錯誤:測試檔編不過本來就會擋,不能因為寫了清單反而看不到
    cfg = dict(include_test_paths=frozenset({"kt"}), test_path_rules=frozenset({"kt-a11y"}))
    rows = [{"file": t, "rule": "CS0103", "level": "error"}, {"file": t, "rule": "x", "level": "warning"}, {"file": t, "rule": "kt-a11y", "level": "warning"}]
    check("S11 整專案命令的編譯錯誤照留", [c["rule"] for c in m._lint_new_test_rules(rows, cfg, compiled=True)] == ["CS0103", "kt-a11y"])
