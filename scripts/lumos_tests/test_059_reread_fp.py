# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_059_reread_fp:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 回頭重讀在本機推送前擋(Projects/舊句兩道轉擋_計劃,2026-10-09)──────────────────────────────────────
_RRB_RULE = "RULE:推送前一定要先跑全套測試 [依據:人] [since:2026-10-01] [retire:人裁] [until:2026-12-01] [confirmed:2026-10-01]"


def _rrb_repo(summary, body="A 的第一行", cfg=None):
    """回頭重讀擋下的測試專案:_rr_repo 起家,再改 src/a.py、把 A 的摘要與正文換成給的內容,提交。回 (根, 起點提交)。"""
    root, base = _rr_repo(cfg)
    _rr_touch(root, "src/a.py")
    _nh_node(root, "A", about=["src/a.py"], summary=summary, body=body)
    _nh_commit(root, "code and note")
    return root, base


def _rrb_line(root, needle, rev="HEAD"):
    """A 在 rev 那一版裡第一個含 needle 的行號(從 1 起)。"""
    body = _nh_git(root, "show", f"{rev}:{_rr_note('A')}").stdout
    return next(i for i, ln in enumerate(body.split("\n"), 1) if needle in ln)


def _rrb_judge(root, rng, rows, tmp, tag="r", **rep):
    """prepare(--all)→ 對 A 那份項目檔交一份報告(列 rows)→ record。回 (新紀錄檔名, 對照指紋);不提交。"""
    rc, out, files = _rr_prepare(root, rng, "--all")
    item = next(f for f in files if _rr_meta(f)["筆記路徑"] == _rr_note("A"))
    before = {p.name for p in _rr_records(root)}
    _rr(root, "reread-record", "--prepared", str(item), "--report", str(_rr_report(tmp / f"{tag}.md", item, rows, **rep)))
    new = [p.name for p in _rr_records(root) if p.name not in before]
    return (new[0] if new else None), _rr_meta(item)["對照指紋"]


def _rrb_check(root, *extra, rng=None, env=None):
    """帶 --gate 跑 reread-check(範圍預設 起點..HEAD 由呼叫端給)→ (rc, 標準輸出, 標準錯誤, 這次新增的 note-reread 事件種類)。"""
    n0 = _ns_gov(root)
    rc, o, e = _rr(root, "reread-check", *extra, "--diff", rng, env=env, timeout=150)
    return rc, o, e, _rr_kinds(_gov_since(_ns_gov(root), n0))


def t_reread_block_layer1():
    """[S5][S6][S7][S8] 第一層(沒跑判定):帶 --gate、note_reread.gate 沒寫或寫 block、候選沒對照 → rc1、標準錯誤「擋下:」與 prepare 指令、
    一筆 blocked、不印「這只是提醒」;不帶 --gate → rc0、reminded;只有已提交、provenance_ok 為假的紀錄 → 當沒對照、講來源核對沒過,
    prepare 不帶 --all 也為它產項目檔、不印還沒提交;warn 加 --gate → rc0、reminded。

    工作目錄裡來源核對沒過、還沒提交的紀錄不算「只差提交」:prepare 照產項目檔、check 不叫人提交它(⑦)。

    翻紅釘:_note_reread_covered 不看 provenance_ok(照舊只比檔名)→ ③紅;回傳碼不看 --gate → ②紅;
    _note_reread_uncommitted 只比檔名 → ⑦紅;擋下訊息只留「改筆記不用重判」→ ①紅;
    擋下訊息改回「合併主線帶進別人的改動也算」的舊說法(2026-10-14 前的 v1 口徑)→ ①紅。"""
    print("t_reread_block_layer1")
    import json as _j
    root, base = _rr_repo()
    _rr_touch(root, "src/a.py")
    _rr_touch(root, _rr_note("A"), "A 追加的一行")
    _nh_commit(root, "r")
    rng = f"{base}..HEAD"
    rc, o, e, ev = _rrb_check(root, "--gate", rng=rng)
    check("①[S5]沒寫設定、帶 --gate、候選沒對照 → rc1、標準錯誤「擋下:」與 prepare 指令、恰好一筆 blocked、不印「這只是提醒」",
          rc == 1 and "擋下:" in e and "Systems/A.md" in e and f"reread-prepare --diff {rng}" in e and ev == ["blocked"]
          and "這只是提醒" not in o + e, f"rc={rc}\n{o}\n{e}\n{ev}")
    # 只斷言「重判」會被同一行後半的「改筆記不用重判」滿足(代碼審發現),要斷言前半那一句
    check("①擋下訊息講程式改了就要重判、主線帶進別人的改動不再算、自己的改動照算",
          "程式改了就要重判" in e and "主線帶進別人對同一支程式的改動不再算" in e and "你自己的改動" in e
          and "合併主線帶進別人對同一支程式的改動、筆記改名、about_code 增減都算" not in e, e)
    blk = [x for x in _ns_gov(root) if x.get("gate") == "note-reread" and x.get("kind") == "blocked"]
    check("①blocked 帶 hard、detail 記第一層篇數與要重判篇數",
          blk and blk[-1].get("hard") is True and blk[-1].get("layer1") == 1 and blk[-1].get("rejudge") == 1, str(blk[-1:])[:600])
    rc, o, e, ev = _rrb_check(root, rng=rng)
    check("②[S6]不帶 --gate → rc0、記 reminded、照舊只走標準輸出", rc == 0 and ev == ["reminded"] and e == "" and "Systems/A.md" in o,
          f"rc={rc}\n{o}\n{e}\n{ev}")
    (root / ".lumos").mkdir(exist_ok=True)
    (root / ".lumos" / "config.json").write_text(_j.dumps({"note_reread": {"gate": "block"}}), encoding="utf-8")
    _nh_commit(root, "block")
    rc, o, e, ev = _rrb_check(root, "--gate", rng=rng)
    check("③[S5]明寫 block 加 --gate → rc1、blocked,不再印「轉擋還沒做」", rc == 1 and ev == ["blocked"] and "轉擋還沒做" not in o + e,
          f"rc={rc}\n{o}\n{e}\n{ev}")
    (root / ".lumos" / "config.json").write_text(_j.dumps({"note_reread": {"gate": "warn"}}), encoding="utf-8")
    _nh_commit(root, "warn")
    rc, o, e, ev = _rrb_check(root, "--gate", rng=rng)
    check("④[S8]寫 warn 加 --gate → rc0、記 reminded", rc == 0 and ev == ["reminded"] and "Systems/A.md" in o, f"rc={rc}\n{o}\n{e}\n{ev}")
    # [S7] 只有來源核對沒過的已提交紀錄
    r2, b2 = _rr_repo()
    _rr_touch(r2, "src/a.py")
    _rr_touch(r2, _rr_note("A"), "A 追加的一行")
    _nh_commit(r2, "r")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rrb-"))
    name, fp = _rrb_judge(r2, f"{b2}..HEAD", [], tmp, provider="codex")
    _nh_commit(r2, "bad provenance record")
    doc = _j.loads((r2 / "governance" / "reread-verdicts" / name).read_text(encoding="utf-8")) if name else {}
    st = _nh_git(r2, "status", "--porcelain").stdout
    check("⑤前置:紀錄已提交、provenance_ok 為假、工作目錄乾淨", doc.get("provenance_ok") is False and st.strip() == "", f"{doc}\n{st}")
    rc, o, e, ev = _rrb_check(r2, "--gate", rng=f"{b2}..HEAD")
    check("⑤[S7]帶 --gate:只有來源核對沒過的紀錄 → 當沒對照、rc1、講來源核對沒過",
          rc == 1 and "來源核對沒過" in e and "Systems/A.md" in e and ev == ["blocked"], f"rc={rc}\n{o}\n{e}")
    rc, out, files = _rr_prepare(r2, f"{b2}..HEAD")
    check("⑥[S7]prepare 不帶 --all 也為它產項目檔、不印還沒提交",
          rc == 0 and [_rr_meta(f)["筆記路徑"] for f in files] == [_rr_note("A")] and "還沒提交" not in out, out[-600:])
    # 工作目錄裡來源核對沒過、還沒提交的紀錄:「只差提交」跟「已對照」同一口徑(只算 provenance_ok 為真的)——
    # 原本只比檔名,record 剛說「這份不算對照,請重派」,prepare 卻說都對照過、不產項目檔,check 也叫人提交它
    r3, b3 = _rr_repo()
    _rr_touch(r3, "src/a.py")
    _rr_touch(r3, _rr_note("A"), "A 追加的一行")
    _nh_commit(r3, "r")
    name3, _fp3 = _rrb_judge(r3, f"{b3}..HEAD", [], tmp, tag="bad-wip", provider="codex")
    doc3 = _j.loads((r3 / "governance" / "reread-verdicts" / name3).read_text(encoding="utf-8")) if name3 else {}
    rc, out, files = _rr_prepare(r3, f"{b3}..HEAD")
    check("⑦前置:紀錄在工作目錄、還沒提交、provenance_ok 為假",
          doc3.get("provenance_ok") is False and f"governance/reread-verdicts/{name3}" in _nh_git(r3, "status", "--porcelain", "-uall").stdout,
          f"{doc3}")
    check("⑦prepare 不帶 --all:來源核對沒過、還沒提交的紀錄不算只差提交 → 照產項目檔、不叫人提交",
          rc == 0 and [_rr_meta(f)["筆記路徑"] for f in files] == [_rr_note("A")] and "還沒提交" not in out, out[-600:])
    rc, o, e, ev = _rrb_check(r3, "--gate", rng=f"{b3}..HEAD")
    check("⑦check 帶 --gate:照擋第一層、不叫人提交那份", rc == 1 and "Systems/A.md" in e and "還沒提交" not in o + e,
          f"rc={rc}\n{o}\n{e}")


def t_reread_block_layer2():
    """[S9]–[S15] 第二層(判定點出的規則類條目沒處理):依筆記路徑讀頂端所有判定紀錄、取比對字串、對到摘要條目;
    規則類條目沒有涵蓋那份紀錄指紋的 kind=reread 表態 → 帶 --gate 擋,印那一條與照留指令。

    翻紅釘:比對字串不設 6 字下限 → ⑨紅(空白行比中整篇);下限改成 5 以下 → ⑨b 紅、7 以上 → ⑨c 紅;表態改讀工作目錄 → ④b 紅;
    superseded 不排除或不認 ★INVARIANT★ → ⑨d 紅;第二層只收來源核對過的紀錄 → ⑨e 紅;表態改取最新一筆不取聯集 → ⑪紅;
    單行 summary 不補 → ⑫紅。"""
    print("t_reread_block_layer2")
    import json as _j
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rrb2-"))
    summ = "\n".join([_RRB_RULE, "WHY:之所以這樣選是因為比較快 [出處:討論] [因:速度]",
                      "FACT:這一條帶了測試綁定的現況描述 [test:t_some_case] [來源:人工] [confirmed:2026-10-01]"])
    body = "說明:摘要裡的 RULE: 行和 ★INVARIANT★ 行寫法如下\n\n第二段"
    root, base = _rrb_repo(summ, body)
    rng = f"{base}..HEAD"
    l_rule = _rrb_line(root, "推送前一定要先跑全套測試")
    name1, fp1 = _rrb_judge(root, rng, [{"line": l_rule, "quote": "推送前一定要先跑全套測試", "why": "w"}], tmp)
    _nh_commit(root, "verdict 1")
    rc0, o0, e0, ev0 = _rrb_check(root, rng=rng)
    check("前置:不帶 --gate 時照舊回 0(第二層只提醒)", rc0 == 0 and ev0 == ["reminded"] and "推送前一定要先跑全套測試" in o0,
          f"rc={rc0}\n{o0}\n{e0}\n{ev0}")
    rc, o, e, ev = _rrb_check(root, "--gate", rng=rng)
    check("①[S9]判定點出摘要 RULE: 條目、還在、沒表態 → rc1、印那一條與照留指令",
          rc == 1 and "擋下:" in e and "推送前一定要先跑全套測試" in e
          and f"lumos drift ack Systems/A {l_rule} --kind reread" in e and ev == ["blocked"], f"rc={rc}\n{o}\n{e}\n{ev}")
    check("①第一層已對照(紀錄提交了),沒有第一層的擋下段", "還沒對照過這一版程式" not in e, e)
    # [S10] 只改同一條目比對字串以外的字照擋;比對字串不在了算處理過
    p = root / _rr_note("A")
    p.write_text(p.read_text(encoding="utf-8").replace("[confirmed:2026-10-01]", "[confirmed:2026-10-09]", 1), encoding="utf-8")
    _nh_commit(root, "bump confirmed")
    rc, o, e, ev = _rrb_check(root, "--gate", rng=rng)
    check("②[S10]只改 [confirmed:] 日期(引句還在)→ 照擋", rc == 1 and "推送前一定要先跑全套測試" in e, f"rc={rc}\n{o}\n{e}")
    # [S15] 兩層同時成立:程式又改了(第一層要重判)、規則行還在
    _rr_touch(root, "src/a.py", "程式又改了")
    _nh_commit(root, "code again")
    rc, o, e, ev = _rrb_check(root, "--gate", rng=rng)
    check("③[S15]兩層同時成立 → 兩邊都印、只記一筆 blocked",
          rc == 1 and "還沒對照過這一版程式" in e and "規則類條目" in e and ev == ["blocked"], f"rc={rc}\n{o}\n{e}\n{ev}")
    # [S13] 兩份紀錄都點出同一條;兩筆表態各綁一份
    name2, fp2 = _rrb_judge(root, rng, [{"line": _rrb_line(root, "推送前一定要先跑全套測試"), "quote": "推送前一定要先跑全套測試"}],
                            tmp, tag="r2")
    _nh_commit(root, "verdict 2")
    whole = _RRB_RULE.replace("[confirmed:2026-10-01]", "[confirmed:2026-10-09]")
    acks = root / "governance" / "drift-acks.jsonl"
    acks.parent.mkdir(parents=True, exist_ok=True)

    def ack_row(fps, i):
        return _j.dumps({"id": f"DACK-t{i}", "path": _rr_note("A"), "text": whole, "kind": "reread", "reason": "照留理由寫在這",
                         "date": "2026-10-09", "line": l_rule, "seq": i, "verdicts": fps}, ensure_ascii=False) + "\n"
    acks.write_text(ack_row([fp1], 1), encoding="utf-8")
    _nh_commit(root, "ack fp1 only")
    rc, o, e, ev = _rrb_check(root, "--gate", rng=rng)
    check("④[S13]兩份紀錄都點出、表態只涵蓋一份 → 擋", fp1 != fp2 and rc == 1 and "規則類條目" in e, f"{fp1} {fp2} rc={rc}\n{o}\n{e}")
    acks.write_text(ack_row([fp1], 1) + ack_row([fp2], 2), encoding="utf-8")
    rc, o, e, ev = _rrb_check(root, "--gate", rng=rng)
    check("④b 補上的表態寫了、還沒提交 → 照擋(表態只認被推頂端提交的樹)", rc == 1 and "規則類條目" in e, f"rc={rc}\n{o}\n{e}")
    _nh_commit(root, "ack fp2 too")
    rc, o, e, ev = _rrb_check(root, "--gate", rng=rng)
    check("⑤[S13]兩筆表態各綁一份、聯集涵蓋兩份 → 放行", rc == 0 and "規則類條目" not in e, f"rc={rc}\n{o}\n{e}")
    p.write_text(p.read_text(encoding="utf-8").replace("推送前一定要先跑全套測試", "推送前先跑跟改動相關的子集"), encoding="utf-8")
    _nh_commit(root, "rewrite rule")
    acks.write_text("", encoding="utf-8")
    _nh_commit(root, "drop acks")
    rc, o, e, ev = _rrb_check(root, "--gate", rng=rng)
    check("⑥[S10]比對字串在頂端版筆記找不到 → 那一列算處理過、放行", rc == 0 and "規則類條目" not in e, f"rc={rc}\n{o}\n{e}")
    # [S11] 正文提到 RULE:/★INVARIANT★ 字樣的說明句、沒帶測試綁定的 WHY: → 不擋
    r2, b2 = _rrb_repo(summ, body)
    _rrb_judge(r2, f"{b2}..HEAD", [{"line": _rrb_line(r2, "摘要裡的 RULE: 行"), "quote": "摘要裡的 RULE: 行和 ★INVARIANT★ 行"},
                                   {"line": _rrb_line(r2, "之所以這樣選"), "quote": "之所以這樣選是因為比較快"}], tmp, tag="s11")
    _nh_commit(r2, "verdict")
    rc, o, e, ev = _rrb_check(r2, "--gate", rng=f"{b2}..HEAD")
    check("⑦[S11]點出正文說明句與沒帶測試綁定的 WHY: → 不擋,只印一般行", rc == 0 and "一般行" in o and "規則類條目" not in e,
          f"rc={rc}\n{o}\n{e}")
    r2b, b2b = _rrb_repo(summ, body)
    _rrb_judge(r2b, f"{b2b}..HEAD", [{"line": _rrb_line(r2b, "這一條帶了測試綁定"), "quote": "這一條帶了測試綁定的現況描述"}],
               tmp, tag="s11b")
    _nh_commit(r2b, "verdict")
    rc, o, e, ev = _rrb_check(r2b, "--gate", rng=f"{b2b}..HEAD")
    check("⑦對照組:帶測試綁定的摘要條目(FACT: … [test:])算規則類 → 擋", rc == 1 and "這一條帶了測試綁定" in e, f"rc={rc}\n{o}\n{e}")
    # [S12] 比對字串的取法
    for label, quote, want in (("quote 少於 6 字 → 改用 text(那一行是 RULE)→ 擋", "推送", 1),
                               ("quote 不是 text 的子字串 → 改用 text → 擋", "…節錄過的引句…", 1)):
        r3, b3 = _rrb_repo(summ, body)
        _rrb_judge(r3, f"{b3}..HEAD", [{"line": _rrb_line(r3, "推送前一定要先跑全套測試"), "quote": quote}], tmp, tag="s12")
        _nh_commit(r3, "verdict")
        rc, o, e, ev = _rrb_check(r3, "--gate", rng=f"{b3}..HEAD")
        check(f"⑧[S12]{label}", rc == want and "推送前一定要先跑全套測試" in e, f"rc={rc}\n{o}\n{e}")
    r4, b4 = _rrb_repo(summ, body)
    blank = _rrb_line(r4, "摘要裡的 RULE: 行") + 1
    _rrb_judge(r4, f"{b4}..HEAD", [{"line": blank, "quote": "推送前一定要先跑全套測試"}], tmp, tag="s12c")
    _nh_commit(r4, "verdict")
    got = _j.loads(next(iter(_rr_records(r4))).read_text(encoding="utf-8"))["rows"]
    rc, o, e, ev = _rrb_check(r4, "--gate", rng=f"{b4}..HEAD")
    check("⑨前置:那一列的 text 是空白行、quote 是規則行的字", got and got[0].get("text", "x").strip() == "", str(got))
    check("⑨[S12]最後選定的比對字串少於 6 字(quote 非空、text 是空白行)→ 略過那一列、不擋、印一句沒有可比對的原文",
          rc == 0 and "沒有可比對的原文" in o and "規則類條目" not in e, f"rc={rc}\n{o}\n{e}")
    # [S12] 下限釘在 6 字:判定列指 WHY 行、quote 是 RULE 行與 WHY 行共有的開頭。5 字 → 不夠下限改用 text(WHY 整行)→ 只點出
    # 一般行、不擋;6 字 → 用 quote,兩行都比中 → 擋 RULE 行。下限改成 5 以下 ⑨b 紅、改成 7 以上 ⑨c 紅
    why_line = "WHY:推送前一定要看 git status [出處:討論] [因:速度]"
    for tag, quote, want in (("⑨b", "推送前一定", 0), ("⑨c", "推送前一定要", 1)):
        r7, b7 = _rrb_repo("\n".join([_RRB_RULE, why_line]))
        _rrb_judge(r7, f"{b7}..HEAD", [{"line": _rrb_line(r7, "推送前一定要看"), "quote": quote}], tmp, tag=f"min{len(quote)}")
        _nh_commit(r7, "verdict")
        rc, o, e, ev = _rrb_check(r7, "--gate", rng=f"{b7}..HEAD")
        check(f"{tag}[S12]quote {len(quote)} 字、兩行共有、判定列指 WHY 行 → rc{want}",
              rc == want and (("推送前一定要先跑全套測試" in e) == bool(want)) and (want or "一般行" in o), f"rc={rc}\n{o}\n{e}")
    # 規則類判斷的兩個分支:標了 [status:superseded] 的 RULE 不擋;KEY:★INVARIANT★ 摘要條目(不帶測試綁定)要擋
    old_rule = ("RULE:這條舊規則已經作廢了 [依據:人] [since:2026-09-01] [retire:人裁] [until:2026-12-01] [confirmed:2026-09-01]"
                " [status:superseded] [被取代:[[Systems/A]]]")
    inv = "KEY:★INVARIANT★ 這條合約句子不准破壞"
    r8, b8 = _rrb_repo("\n".join([old_rule, inv]))
    _rrb_judge(r8, f"{b8}..HEAD", [{"line": _rrb_line(r8, "這條舊規則已經作廢了"), "quote": "這條舊規則已經作廢了"},
                                   {"line": _rrb_line(r8, "這條合約句子不准破壞"), "quote": "這條合約句子不准破壞"}], tmp, tag="kinds")
    _nh_commit(r8, "verdict")
    rc, o, e, ev = _rrb_check(r8, "--gate", rng=f"{b8}..HEAD")
    check("⑨d 判定點出標了 [status:superseded] 的 RULE 與 KEY:★INVARIANT★ 條目 → 只擋 ★INVARIANT★ 那條",
          rc == 1 and "這條合約句子不准破壞" in e and "這條舊規則已經作廢了" not in e and "1 條" in e, f"rc={rc}\n{o}\n{e}")
    # 第二層不論 provenance_ok:來源核對過的紀錄讓第一層已對照,另一份來源核對沒過的紀錄點出規則行 → 照擋
    r9, b9 = _rrb_repo(summ, body)
    _rrb_judge(r9, f"{b9}..HEAD", [], tmp, tag="prov-ok")
    _rrb_judge(r9, f"{b9}..HEAD", [{"line": _rrb_line(r9, "推送前一定要先跑全套測試"), "quote": "推送前一定要先跑全套測試"}],
               tmp, tag="prov-bad", provider="codex")
    _nh_commit(r9, "verdicts")
    provs = sorted(str(_j.loads(p.read_text(encoding="utf-8")).get("provenance_ok")) for p in _rr_records(r9))
    rc, o, e, ev = _rrb_check(r9, "--gate", rng=f"{b9}..HEAD")
    check("⑨e 前置:兩份紀錄,一份來源核對過、一份沒過", provs == ["False", "True"], str(provs))
    check("⑨e 來源核對沒過的紀錄點出的規則行 → 第一層已對照、第二層照擋",
          rc == 1 and "還沒對照過這一版程式" not in e and "推送前一定要先跑全套測試" in e and ev == ["blocked"], f"rc={rc}\n{o}\n{e}\n{ev}")
    # [S14] 引句在接續行 → 以整條判、照留指令的行號是條目開頭;單行 summary
    cont = "RULE:規則第一段寫在這裡 [依據:人] [since:2026-10-01]\n  接續行裡被判定點出的這一句 [retire:人裁] [until:2026-12-01] [confirmed:2026-10-01]"
    r5, b5 = _rrb_repo(cont)
    l_start, l_cont = _rrb_line(r5, "規則第一段寫在這裡"), _rrb_line(r5, "接續行裡被判定點出")
    _rrb_judge(r5, f"{b5}..HEAD", [{"line": l_cont, "quote": "接續行裡被判定點出的這一句"}], tmp, tag="s14")
    _nh_commit(r5, "verdict")
    rc, o, e, ev = _rrb_check(r5, "--gate", rng=f"{b5}..HEAD")
    check("⑩[S14]引句落在接續行 → 以整條判規則類、照留指令的行號是條目開頭",
          l_cont == l_start + 1 and rc == 1 and f"lumos drift ack Systems/A {l_start} --kind reread" in e
          and f"lumos drift ack Systems/A {l_cont} --kind reread" not in e, f"{l_start} {l_cont} rc={rc}\n{o}\n{e}")
    r6, b6 = _rr_repo()
    _rr_touch(r6, "src/a.py")
    pa = _nh_node(r6, "A", about=["src/a.py"], summary="KEY:x", body="A 的第一行")
    one = "RULE:單行寫法的規則句子要擋 [依據:人] [since:2026-10-01] [retire:人裁] [until:2026-12-01] [confirmed:2026-10-01]"
    pa.write_text(pa.read_text(encoding="utf-8").replace("summary: |-\n  KEY:x", f'summary: "{one}"'), encoding="utf-8")
    _nh_commit(r6, "single-line summary")
    l_sum = _rrb_line(r6, "summary:")
    _rrb_judge(r6, f"{b6}..HEAD", [{"line": l_sum, "quote": "單行寫法的規則句子要擋"}], tmp, tag="s14b")
    _nh_commit(r6, "verdict")
    rc, o, e, ev = _rrb_check(r6, "--gate", rng=f"{b6}..HEAD")
    check("⑪[S14]規則類條目寫成單行 summary → 第二層擋,照留指令的行號是 summary 那一行",
          rc == 1 and f"lumos drift ack Systems/A {l_sum} --kind reread" in e, f"rc={rc}\n{o}\n{e}")
    import subprocess as sp
    r = sp.run([sys.executable, GRAPHCTL, "drift", "ack", "Systems/A", str(l_sum), "--kind", "reread", "--reason", "單行寫法照留,下一版改"],
               capture_output=True, text=True, cwd=str(r6))
    _nh_commit(r6, "ack")
    rc, o, e, ev = _rrb_check(r6, "--gate", rng=f"{b6}..HEAD")
    check("⑫[S14]drift ack --kind reread 以 summary 那一行為行號能表態,提交後第二層放行",
          r.returncode == 0 and rc == 0 and "規則類條目" not in e, f"ack rc={r.returncode} {r.stdout}{r.stderr}\nrc={rc}\n{o}\n{e}")


def t_reread_block_undecidable():
    """[S16]–[S19] 判不了與環境:殘檔不算判不了;帶 --gate、block 時判不了 → rc1、印原因與 LUMOS_SKIP_REREAD_CHECK、記 blocked,
    warn → rc0、skipped;淺層 clone、不是 git 專案、範圍沒新東西 → rc0;參數錯 → rc2;不帶 --gate 全部 rc0;單次略過 → skipped-env。

    翻紅釘:判不了照舊回 0 → ③紅;參數錯不分出來 → ⑧紅;淺層偵測拿掉 → ⑥淺層那條紅(clone 不在主線的分支、範圍起點不在淺層歷史裡);
    帶 --gate 的參數錯不印「擋下:」→ ⑥紅;判不了的帳不記 state=undecidable → ③紅。"""
    print("t_reread_block_undecidable")
    import contextlib, io, json as _j, subprocess as sp
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rrb3-"))
    root, base = _rrb_repo("KEY:x", body="A 改過的正文")
    rng = f"{base}..HEAD"
    name, fp = _rrb_judge(root, rng, [], tmp)
    _nh_commit(root, "verdict")
    _nh_file(root, "governance/reread-verdicts/README.txt", "不是紀錄\n")
    _nh_file(root, f"governance/reread-verdicts/{fp}-20260930T000000Z-{'1' * 32}.json.123-abcd1234.tmp-wlf", "{壞")
    _nh_commit(root, "junk")
    rc, o, e, ev = _rrb_check(root, "--gate", rng=rng)
    check("①[S16]紀錄資料夾裡有檔名不符的殘檔 → 忽略、不判成判不了(全對照過)", rc == 0 and ev == ["covered"], f"rc={rc}\n{o}\n{e}\n{ev}")

    def inproc(patch, gate=True, r=root, diff=None):
        g = m.cmd_note_audit_reread_check.__globals__
        saved = {k: g[k] for k in patch}
        n0 = _ns_gov(r)
        so, se = io.StringIO(), io.StringIO()
        try:
            g.update(patch)
            with contextlib.redirect_stdout(so), contextlib.redirect_stderr(se):
                rc = m.cmd_note_audit_reread_check(repo=str(r), diff_range=diff or f"{base}..{_na_head(r)}", gate=gate)
        finally:
            g.update(saved)
        return rc, so.getvalue(), se.getvalue(), _rr_kinds(_gov_since(_ns_gov(r), n0))

    def boom(*a, **k):
        raise RuntimeError("測試造的例外")
    for label, patch, word in (("讀不到頂端檔案清單", {"_nodehome_list": lambda *a, **k: None}, "檔案清單"),
                               ("逾時", {"_NOTE_REREAD_BUDGET_SEC": -1}, "逾時"),
                               ("沒預料的例外", {"_nodehome_side": boom}, "RuntimeError")):
        rc, o, e, ev = inproc(patch)
        check(f"②[S17]block 加 --gate、{label} → rc1、印原因與 LUMOS_SKIP_REREAD_CHECK、記 blocked",
              rc == 1 and word in e and "LUMOS_SKIP_REREAD_CHECK=1 git push" in e and ev == ["blocked"], f"rc={rc}\n{o}\n{e}\n{ev}")
        rc, o, e, ev = inproc(patch, gate=False)
        check(f"②對照組:不帶 --gate、{label} → rc0、skipped", rc == 0 and ev == ["skipped"], f"rc={rc}\n{o}\n{e}\n{ev}")
    bad = f"{'f' * 16}-20261001T000000Z-{'2' * 32}.json"
    _nh_file(root, f"governance/reread-verdicts/{bad}", "{壞掉的 JSON\n")
    _nh_commit(root, "broken record")
    rc, o, e, ev = _rrb_check(root, "--gate", rng=rng)
    check("③[S17]判定紀錄讀不成 JSON → rc1、印是哪個檔、怎麼修(git rm)、記 blocked",
          rc == 1 and bad in e and "git rm" in e and "LUMOS_SKIP_REREAD_CHECK" in e and ev == ["blocked"], f"rc={rc}\n{o}\n{e}\n{ev}")
    blk = [x for x in _ns_gov(root) if x.get("gate") == "note-reread" and x.get("kind") == "blocked"]
    check("③判不了的 blocked 帳跟舊句檢查一樣用 state 字串記(state=undecidable)",
          blk and blk[-1].get("state") == "undecidable" and "undecidable" not in {k for k, v in blk[-1].items() if v is True},
          str(blk[-1:])[:400])
    for label, txt in (("rows 不是清單", '{"note": "x", "rows": {}}'), ("某列不是物件", '{"note": "x", "rows": [1]}'),
                       ("某列 quote 與 text 都不是字串", '{"note": "x", "rows": [{"quote": 1, "text": null}]}')):
        _nh_file(root, f"governance/reread-verdicts/{bad}", txt + "\n")
        _nh_commit(root, label)
        rc, o, e, ev = _rrb_check(root, "--gate", rng=rng)
        check(f"③[S17]{label} → 判不了、rc1、點名那個檔", rc == 1 and bad in e, f"rc={rc}\n{o}\n{e}")
    _nh_file(root, f"governance/reread-verdicts/{bad}", "[" * 130000 + "]" * 130000)
    _nh_commit(root, "deep record")
    rc, o, e, ev = _rrb_check(root, "--gate", rng=rng)
    check("③[S17]已提交的紀錄巢狀太深(13 萬層陣列,不到 256 KB)→ 判不了、rc1、點名那個檔講讀不成 JSON(不是「沒預料到的錯誤」)",
          rc == 1 and bad in e and "讀不成 JSON" in e and "沒預料" not in e, f"rc={rc}\n{o}\n{e[-600:]}")
    _nh_file(root, f"governance/reread-verdicts/{bad}", '{"note": "x", "rows": [], "pad": "' + "a" * 300000 + '"}\n')
    _nh_commit(root, "huge record")
    rc, o, e, ev = _rrb_check(root, "--gate", rng=rng)
    check("④[S17]單份紀錄超過 256 KB → 判不了、rc1、點名那個檔", rc == 1 and bad in e and "256" in e, f"rc={rc}\n{o}\n{e}")
    _nh_file(root, f"governance/reread-verdicts/{bad}", '{"note": "x", "rows": []}\n')
    _nh_commit(root, "small again")
    rc, o, e, ev = inproc({"_NOTE_REREAD_VERDICTS_TOTAL": 10})
    check("④[S17]紀錄總量超過上限 → 判不了、rc1、印最大的幾份檔名", rc == 1 and "最大" in e and bad in e, f"rc={rc}\n{o}\n{e}")
    _nh_file(root, f"governance/reread-verdicts/{bad}", "{壞掉的 JSON\n")
    (root / ".lumos").mkdir(exist_ok=True)
    (root / ".lumos" / "config.json").write_text(_j.dumps({"note_reread": {"gate": "warn"}}), encoding="utf-8")
    _nh_commit(root, "warn and broken")
    rc, o, e, ev = _rrb_check(root, "--gate", rng=rng)
    check("⑤[S17]warn 加 --gate、判定紀錄讀不懂 → rc0、記 skipped", rc == 0 and ev == ["skipped"], f"rc={rc}\n{o}\n{e}\n{ev}")
    skp = [x for x in _ns_gov(root) if x.get("gate") == "note-reread" and x.get("kind") == "skipped"]
    check("⑤warn 下判不了的 skipped 帳也帶 state=undecidable(跟 block 下那筆一致)", skp and skp[-1].get("state") == "undecidable",
          str(skp[-1:])[:400])
    # [S18] 環境與參數
    r2, b2 = _rr_repo()
    _rr_touch(r2, "src/a.py")
    _rr_touch(r2, _rr_note("A"), "A 追加")
    _nh_commit(r2, "r")
    tip2 = _na_head(r2)
    shallow = Path(tempfile.mkdtemp(prefix="gctl-rrb-shallow-")) / "s"
    # 淺層 clone 一條不在主線上的分支(只抓那一條):拿掉淺層偵測時起點找不到、也找不到主線,從空樹算 → 有候選、沒對照 → rc1;
    # clone 預設分支的話頂端已在 origin/main 上,拿掉偵測照樣「沒有新東西」回 0,測不到偵測
    _nh_git(r2, "branch", "feature")
    sp.run(["git", "clone", "-q", "--depth", "1", "--branch", "feature", f"file://{r2}", str(shallow)], capture_output=True)
    check("⑥前置:淺層 clone 裡沒有起點提交", sp.run(["git", "-C", str(shallow), "cat-file", "-e", f"{b2}^{{commit}}"],
                                                    capture_output=True).returncode != 0, str(shallow))
    plain = Path(tempfile.mkdtemp(prefix="gctl-rrb-plain-"))
    # 淺層 clone 的範圍要是真範圍(起點不在淺層歷史裡):原本給 tip2..tip2 空範圍,拿掉淺層偵測也走到「沒有候選」回 0,測不到偵測
    cases = (("淺層 clone(起點不在淺層歷史裡)", shallow, ("--diff", f"{b2}..{tip2}"), 0),
             ("範圍沒有新東西(刪除分支)", r2, ("--diff", f"{b2}..{'0' * 40}"), 0),
             ("推送參數只給一個", r2, ("--diff", f"{b2}..{tip2}", "--push-remote", "origin"), 2),
             ("終點找不到", r2, ("--diff", f"{b2}..{'1' * 40}"), 2),
             ("範圍格式錯", r2, ("--diff", "abc"), 2))
    for label, r, args, want in cases:
        rc, o, e = _rr(r, "reread-check", "--gate", *args)
        # 參數錯(rc2)帶 --gate 時跟鄰居(drift check、reread-prepare)一樣印「擋下:…」到標準錯誤
        check(f"⑥[S18]帶 --gate、{label} → rc{want}", rc == want and (r is not shallow or "淺層" in o + e)
              and (want != 2 or ("擋下:" in e and "這次沒提醒" not in o + e)), f"rc={rc}\n{o}\n{e}")
        rc, o, e = _rr(r, "reread-check", *args)
        check(f"⑥[S18]不帶 --gate、{label} → rc0", rc == 0, f"rc={rc}\n{o}\n{e}")
    import os as _os
    env = {k: v for k, v in _os.environ.items() if k not in ("LUMOS_SKIP_REREAD_CHECK", "CI", "GITHUB_ACTIONS")}
    for gate in ((), ("--gate",)):
        r = sp.run([sys.executable, GRAPHCTL, "note-audit", "reread-check", *gate, "--diff", f"{b2}..{tip2}"],
                   capture_output=True, text=True, cwd=str(plain), env=env)
        check(f"⑥[S18]不是 git 專案({'帶' if gate else '不帶'} --gate)→ rc0", r.returncode == 0 and "不是 git 專案" in r.stdout,
              f"rc={r.returncode}\n{r.stdout}\n{r.stderr}")
        r = sp.run([sys.executable, GRAPHCTL, "note-audit", "reread-check", *gate, "--diff", f"{b2}..{tip2}", "--repo", str(plain)],
                   capture_output=True, text=True, env=env)
        check(f"⑥[S18]--repo 指到不是 git 專案的資料夾({'帶' if gate else '不帶'} --gate)→ rc0",
              r.returncode == 0 and "不是 git 專案" in r.stdout, f"rc={r.returncode}\n{r.stdout}\n{r.stderr}")
    rc, o, e, ev = _rrb_check(r2, "--gate", rng=f"{b2}..{tip2}", env={"LUMOS_SKIP_REREAD_CHECK": "1"})
    check("⑦[S19]LUMOS_SKIP_REREAD_CHECK=1 → rc0、記 skipped-env", rc == 0 and ev == ["skipped-env"], f"rc={rc}\n{o}\n{e}\n{ev}")


def _rrwt_reset(root, tmp, name, good, deep, kind):
    """t_reread_wt_records_guarded 每一組的現場:紀錄資料夾只放一份叫 name 的檔,照 kind 造成符號連結、FIFO、太大、形狀壞、
    巢狀太深、正常一般檔,或整個資料夾是符號連結,或上層的 governance 是指到 repo 外的符號連結(底下照樣有那份紀錄);
    順手清掉前一組留下的表態檔,上一組把 governance 換成連結的換回原本的資料夾。"""
    import json as _j, os as _os, shutil
    g = root / "governance"
    if g.is_symlink():
        g.unlink()
        (tmp / "gov-real").rename(g)
    d = g / "reread-verdicts"
    (g / "drift-acks.jsonl").unlink(missing_ok=True)     # 前一組改壞讓 ack 寫了表態,不連累下一組
    if d.is_symlink() or d.is_file():
        d.unlink()
    elif d.is_dir():
        shutil.rmtree(d)
    if kind == "dir-link":
        d.symlink_to(tmp / "gooddir", target_is_directory=True)
        return
    if kind == "parent-link":       # repo 外放一份 governance/reread-verdicts/<name>(一般檔、來源核對過),repo 裡的 governance 指過去
        out = tmp / "govout"
        shutil.rmtree(out, ignore_errors=True)
        (out / "reread-verdicts").mkdir(parents=True)
        shutil.copy(tmp / "good.json", out / "reread-verdicts" / name)
        g.mkdir(exist_ok=True)
        g.rename(tmp / "gov-real")
        g.symlink_to(out, target_is_directory=True)
        return
    d.mkdir(parents=True)
    f = d / name
    if kind == "link":
        f.symlink_to(tmp / "good.json")
    elif kind == "fifo":
        _os.mkfifo(f)
    else:
        body = {"good": _j.dumps(good, ensure_ascii=False), "big": _j.dumps(dict(good, pad="a" * 300000)),
                "not-object": "[1]", "rows-not-list": _j.dumps(dict(good, rows="x")), "deep": deep}[kind]
        f.write_text(body, encoding="utf-8")


def _rrwt_ack(root, line):
    """在 root 跑 drift ack Systems/A <line> --kind reread(卡住 60 秒算逾時)→ (rc, 輸出)。"""
    import subprocess as sp
    try:
        r = sp.run([sys.executable, GRAPHCTL, "drift", "ack", "Systems/A", str(line), "--kind", "reread", "--reason", "照留理由"],
                   capture_output=True, text=True, cwd=str(root), timeout=60)
    except sp.TimeoutExpired:
        return -9, "逾時"
    return r.returncode, r.stdout + r.stderr


def t_reread_wt_records_guarded():
    """工作目錄紀錄的讀取守門(_note_reread_wt_verdicts,_note_reread_uncommitted 與 drift ack --kind reread 共用):檔名合規、
    但檔是符號連結、FIFO、超過 256 KB、形狀壞(不是物件、rows 不是清單)、巢狀太深(json 遞迴爆掉),或整個資料夾是符號連結 →
    prepare 不崩、不算「只差提交」(照產項目檔、不叫人提交);drift ack 照原本的規則略過那份(講沒有判定點出、rc2)。
    對照組:同一份內容放成一般檔 → prepare 算只差提交、列那份的檔名;ack 照收。代碼審發現:這幾道守門原本沒有測試守,
    巢狀太深還讓 prepare 崩出堆疊。

    上層的 governance 是指到 repo 外的符號連結(底下照樣有 reread-verdicts/ 與那份紀錄)也一樣略過:資料夾判斷走共用的
    _repo_path_unsafe(逐層擋符號連結、解析後要在 repo 內),跟寫端 _note_audit_safe_dir 同一份(代碼審發現:原本只看最後一層)。

    翻紅釘:拿掉符號連結判斷 → 符號連結那組紅;拿掉一般檔判斷 → FIFO 那組卡住逾時、紅;拿掉大小上限 → 太大那組紅;
    拿掉資料夾符號連結判斷 → 資料夾那組紅;資料夾判斷改回只看最後一層 → 上層是連結那組紅;uncommitted 不驗形狀 → 形狀壞那兩組紅;
    解析不接 RecursionError → 巢狀太深那組紅(這台 13 萬層真的會爆;③另把 json 模組的 loads 換成一律丟 RecursionError 的替身、
    finally 換回,不看機器的遞迴上限;前置斷言先證明不換替身時兩個讀法都算得到那份——原本 drift ack 那半給空字串當筆記內容,
    不換替身也回空,只驗到一半)。"""
    print("t_reread_wt_records_guarded")
    import json as _j, os as _os, shutil
    if not hasattr(_os, "mkfifo"):
        raise _SrcOnly("這個平台沒有 FIFO(非失敗)")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rrwt-"))
    root, base = _rrb_repo(_RRB_RULE)
    rng = f"{base}..HEAD"
    l_rule = _rrb_line(root, "推送前一定要先跑全套測試")
    name, _fp = _rrb_judge(root, rng, [{"line": l_rule, "quote": "推送前一定要先跑全套測試", "why": "w"}], tmp)
    d = root / "governance" / "reread-verdicts"
    good = _j.loads((d / name).read_text(encoding="utf-8")) if name else {}
    if not (name and good.get("provenance_ok") is True and good.get("note") == _rr_note("A")):
        check("前置:記下一份來源核對過、點出那條規則的紀錄", False, str(good)[:300])
        return
    (tmp / "good.json").write_text(_j.dumps(good, ensure_ascii=False), encoding="utf-8")
    (tmp / "gooddir").mkdir()
    shutil.copy(tmp / "good.json", tmp / "gooddir" / name)
    deep = "[" * 130000 + "]" * 130000

    def reset(kind):
        _rrwt_reset(root, tmp, name, good, deep, kind)
    m = _load_lumos_inproc()
    note_text = (root / _rr_note("A")).read_text(encoding="utf-8")
    for kind, label in (("link", "檔是符號連結(指到一份來源核對過的紀錄)"), ("fifo", "檔是 FIFO"),
                        ("big", "超過 256 KB(內容是來源核對過的紀錄)"), ("not-object", "形狀壞:不是物件"),
                        ("rows-not-list", "形狀壞:rows 不是清單"), ("deep", "巢狀太深(13 萬層陣列,不到 256 KB)"),
                        ("dir-link", "整個紀錄資料夾是符號連結(指到放著那份紀錄的資料夾)"),
                        ("parent-link", "上層的 governance 是指到 repo 外的符號連結(底下照樣有 reread-verdicts/ 與那份紀錄)")):
        reset(kind)
        rc, out, files = _rr_prepare(root, rng, timeout=60)
        check(f"①{label}:prepare 不崩、不算只差提交 → 照產 A 的項目檔、不叫人提交",
              rc == 0 and "Traceback" not in out and [_rr_meta(f)["筆記路徑"] for f in files] == [_rr_note("A")]
              and "還沒提交" not in out, f"rc={rc}\n{out[-600:]}")
        rc, out = _rrwt_ack(root, l_rule)
        # 上層是連結時表態帳的寫端守衛(_drift_ledger_path_err)先擋、讀端走不到,另用行程內直接問讀端
        said = ("沒有判定" in out or "governance 是符號連結" in out) if kind == "parent-link" else "沒有判定" in out
        check(f"②{label}:drift ack --kind reread 照原本規則略過那份 → rc2、講沒有判定點出、不寫表態",
              rc == 2 and said and "Traceback" not in out and not (root / "governance" / "drift-acks.jsonl").is_file(),
              f"rc={rc}\n{out[-600:]}")
        try:            # 讀端不接例外時記成紅、照跑下一組(不讓整支中斷而跑不到後面的斷言)
            got = m._drift_ack_reread_verdicts(root, _rr_note("A"), note_text, l_rule)
        except RecursionError as ex:
            got = ex
        check(f"②b{label}:drift ack 的讀端(_drift_ack_reread_verdicts)不算那份", got == [], repr(got)[:300])
    reset("good")

    check("③前置:一般檔的那份 uncommitted 與 drift ack 的讀法都算得到(下面換掉解析才看得出是被接住而不算)",
          m._note_reread_uncommitted(root, _na_head(root)) != {} and m._drift_ack_reread_verdicts(root, _rr_note("A"), note_text, l_rule) != [],
          "")

    def deep_loads(*a, **k):
        raise RecursionError("測試造的遞迴爆掉")
    orig = _j.loads          # 專案慣例:換掉模組屬性、finally 換回(json 模組全行程同一份,被測函式怎麼 import 都拿得到)
    _j.loads = deep_loads
    try:
        try:
            got = (m._note_reread_uncommitted(root, _na_head(root)), m._drift_ack_reread_verdicts(root, _rr_note("A"), note_text, l_rule))
        except RecursionError as ex:
            got = ex
    finally:
        _j.loads = orig
    check("③json 的 loads 換成一律丟 RecursionError:uncommitted 與 drift ack 的讀法都不穿出例外、那份不算", got == ({}, []), repr(got))
    reset("good")
    rc, out, files = _rr_prepare(root, rng)
    check("④對照組:同一份內容放成一般檔 → prepare 算只差提交、不產 A 的項目檔、提交指令列那份的檔名(不是整個資料夾)",
          rc == 0 and files == [] and "其中 1 篇紀錄還沒提交" in out and f"git add governance/reread-verdicts/{name} && git commit" in out
          and "git add governance/reread-verdicts &&" not in out, out[-600:])
    rc, out = _rrwt_ack(root, l_rule)
    check("④對照組:drift ack 照收", rc == 0 and "表態記下了" in out, out[-400:])


def _deep_json_text(depth=130000):
    """合法但巢狀極深的 JSON(陣列套陣列):Python 的 json 解析器遞迴爆掉丟 RecursionError,不是 ValueError;13 萬層不到 256 KB。"""
    return "[" * depth + "]" * depth


def t_reread_deep_json_config_and_report():
    """回頭重讀讀 JSON 的四個呼叫端都經 _note_reread_json(巢狀太深一律當讀不成 JSON):已提交紀錄與工作目錄紀錄另有測試
    (t_reread_block_undecidable ③、t_reread_wt_records_guarded),這裡補另外兩個——
    ①被推頂端的 .lumos/config.json 是 13 萬層陣列:reread-check --gate 印「讀不成 JSON」、照預設,不是「沒預料到的錯誤(RecursionError)」;
    ②判定者報告的 json 區塊是 13 萬層陣列:reread-record rc2、講找不到解析得了的 json 區塊,沒有堆疊、不寫紀錄。

    翻紅釘:_note_reread_config 改回直接 json.loads → ①紅;reread-record 解析報告改回直接 json.loads → ②紅。"""
    print("t_reread_deep_json_config_and_report")
    root, base = _rrb_repo(_RRB_RULE)
    (root / ".lumos").mkdir(exist_ok=True)
    (root / ".lumos" / "config.json").write_text(_deep_json_text(), encoding="utf-8")
    _nh_commit(root, "deep config")
    rc, o, e, ev = _rrb_check(root, "--gate", rng=f"{base}..HEAD")
    check("①設定檔 13 萬層:reread-check --gate 印讀不成 JSON、照預設,不是沒預料到的錯誤、沒有堆疊",
          ".lumos/config.json 讀不成 JSON,回頭重讀照預設" in o and "沒預料" not in o + e and "RecursionError" not in o + e
          and "Traceback" not in o + e and ev and "skipped" not in ev, f"rc={rc}\n{o[-600:]}\n{e[-600:]}\n{ev}")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rrdeep-"))
    _rc, _out, files = _rr_prepare(root, f"{base}..HEAD", "--all")
    item = next(f for f in files if _rr_meta(f)["筆記路徑"] == _rr_note("A"))
    rep = _rr_report(tmp / "deep.md", item, [])
    rep.write_text(rep.read_text(encoding="utf-8").replace("```json\n[]\n```", "```json\n" + _deep_json_text() + "\n```"),
                   encoding="utf-8")
    rc, o, e = _rr(root, "reread-record", "--prepared", str(item), "--report", str(rep))
    check("②報告的 json 區塊 13 萬層:reread-record rc2、講找不到解析得了的 json 區塊、沒有堆疊、不寫紀錄",
          rc == 2 and "解析得了的 ```json 區塊" in e and "Traceback" not in o + e and _rr_records(root) == [],
          f"rc={rc}\n{o[-400:]}\n{e[-600:]}")


def t_note_audit_and_drift_config_deep_nesting():
    """同一份 .lumos/config.json 的兄弟閘讀設定也接 RecursionError(代碼審發現:筆記內容審 _note_audit_config 與存量漂移
    _drift_config_text_parts 只接 ValueError、UnicodeDecodeError,13 萬層的設定檔讓它們丟 RecursionError 穿出去):
    巢狀太深跟「讀不成 JSON」走同一條既有退路——筆記內容審照預設 block 並講一句;存量漂移記成設定壞掉(bad),各開關照預設並各講一句。
    對照組:正常設定照讀、一般壞 JSON 的訊息不變。

    翻紅釘:任一支拿掉 RecursionError → 那支丟例外、紅。"""
    print("t_note_audit_and_drift_config_deep_nesting")
    m = _load_lumos_inproc()
    deep = _deep_json_text()
    for label, txt in (("str", deep), ("bytes", deep.encode("utf-8"))):
        try:
            got = m._note_audit_config(txt)
        except RecursionError as ex:
            got = ex
        check(f"①筆記內容審設定 13 萬層({label})→ 照預設 block、講讀不成 JSON(跟壞 JSON 同一句)",
              got == m._note_audit_config(b"{bad"), repr(got)[:300])
        try:
            got = m._drift_config_text_parts(txt)
        except RecursionError as ex:
            got = ex
        check(f"②存量漂移設定 13 萬層({label})→ 跟壞 JSON 同一份結果(照預設、各講一句讀不成 JSON)",
              got == m._drift_config_text_parts(b"{bad") and isinstance(got, dict)
              and any("讀不成 JSON" in w for w in got["gate_warns"] + got["os_warns"]), repr(got)[:300])
    check("對照組:正常設定照讀", m._note_audit_config(b'{"note_audit": {"gate": "warn"}}') == ("warn", [])
          and m._drift_config_text_parts(b'{"drift_check": {"gate": "warn"}}')["gate_mode"] == "warn", "")


def t_reread_cmd_quote_shared():
    """回頭重讀印給人照貼的兩種指令(提交紀錄的 git add、reread-prepare 指令列)每個參數都走既有的 _sh_quote,不各自 import shlex
    (代碼審發現:_note_reread_add_cmd 與 _note_reread_cmdline 直接 shlex.quote,_sh_quote 一改兩邊就分岔)。
    ①把 _sh_quote 換成會留記號的替身 → 兩支印出的每個參數都帶記號;②一般檔名、一般範圍印出來跟原本一字不差;
    含空白的範圍照樣加引號。

    翻紅釘:任一支改回直接 shlex.quote → ①紅。"""
    print("t_reread_cmd_quote_shared")
    m = _load_lumos_inproc()
    name = f"{'a' * 16}-20261009T000000Z-{'b' * 32}.json"
    g = m._note_reread_add_cmd.__globals__
    orig = g["_sh_quote"]
    g["_sh_quote"] = lambda s: f"<{s}>"
    try:
        add = m._note_reread_add_cmd([name, "x.json"])
        line = m._note_reread_cmdline("a..b", ("origin", "refs/heads/f"))
    finally:
        g["_sh_quote"] = orig
    check("①提交指令的每個檔名都走 _sh_quote", add == f"git add <governance/reread-verdicts/{name}> <governance/reread-verdicts/x.json> && git commit",
          add)
    check("①prepare 指令列的範圍、遠端、ref 都走 _sh_quote",
          line == "lumos note-audit reread-prepare --diff <a..b> --push-remote <origin> --pushed-ref <refs/heads/f> --orchestrator <claude 或 codex>",
          line)
    check("②一般檔名印出來不變", m._note_reread_add_cmd([name]) == f"git add governance/reread-verdicts/{name} && git commit",
          m._note_reread_add_cmd([name]))
    check("②一般範圍印出來不變;含空白的照樣加引號",
          m._note_reread_cmdline("abc..def", None) == "lumos note-audit reread-prepare --diff abc..def --orchestrator <claude 或 codex>"
          and m._note_reread_cmdline("a b..c", None) == "lumos note-audit reread-prepare --diff 'a b..c' --orchestrator <claude 或 codex>",
          m._note_reread_cmdline("a b..c", None))


def t_reread_ledger_head_sha_all_kinds():
    """回頭重讀每一種帳的 head_sha 都記被推頂端(範圍終點),不是工作目錄的 HEAD(代碼審發現:只有「有東西」那筆有測,
    其他種類拿掉 head_sha 照綠)。造法:範圍終點 c1、HEAD 在更後面的 c2,直接給 _note_reread_ledger 各種 state 的 res:
    參數錯與環境略過(param、skipped)、判不了(block 下 blocked、warn 下 skipped,兩筆都帶 state=undecidable)、沒有候選(none)、
    都對照過(covered)→ 每筆 head_sha 都是 c1、commit 是它的前 7 碼。
    ★param 與環境略過的 skipped 在真實流程造不出範圍終點★:參數錯在算終點之前、環境略過在範圍解析就結束,res 裡沒有 tip,
    這兩種寫帳時 _gate_event 補 HEAD——這裡直接給 tip 只為釘住「有 tip 就記 tip」那一行;判不了(範圍解析之後才出事的)、none、covered
    在真實流程都有 tip,另跑一次真的 reread-check(範圍 c1..c1、HEAD 在 c2)看 none 那筆。

    翻紅釘:任一種帳不傳 head_sha → 那一種紅。"""
    print("t_reread_ledger_head_sha_all_kinds")
    m = _load_lumos_inproc()
    root, _base = _rrb_repo("KEY:x")
    c1 = _na_head(root)
    _nh_file(root, "README.md", "後來的提交\n")
    _nh_commit(root, "after")
    c2 = _na_head(root)
    cases = (("param", {"state": "param", "why": "參數錯"}, False, "skipped"),
             ("skipped", {"state": "skipped", "why": "淺層 clone"}, False, "skipped"),
             ("undecidable(block)", {"state": "undecidable", "why": "讀不了"}, True, "blocked"),
             ("undecidable(warn)", {"state": "undecidable", "why": "讀不了"}, False, "skipped"),
             ("none", {"state": "none", "why": "沒有候選"}, False, "none"),
             ("covered", {"state": "judged", "left": [], "layer2": {"must": []}, "fps": {"a": "b"}}, False, "covered"))
    for label, res, hard, kind in cases:
        n0 = _ns_gov(root)
        m._note_reread_ledger(root, dict(res, tip=c1), hard)
        ev = [x for x in _gov_since(_ns_gov(root), n0) if x.get("gate") == "note-reread"]
        check(f"①{label} → 一筆 {kind}、head_sha 是範圍終點 c1(不是 HEAD c2)、commit 是它的前 7 碼",
              c1 != c2 and len(ev) == 1 and ev[0].get("kind") == kind and ev[0].get("head_sha") == c1 and ev[0].get("commit") == c1[:7],
              str(ev)[:400])
    _rc, o, e, kinds = _rrb_check(root, rng=f"{c1}..{c1}")
    ev = [x for x in _ns_gov(root) if x.get("gate") == "note-reread"][-1:]
    check("②真的跑 reread-check(範圍 c1..c1 沒有候選、HEAD 在 c2)→ 記 none、head_sha 是 c1",
          kinds == ["none"] and ev and ev[0].get("head_sha") == c1,
          f"{kinds} {str(ev)[:300]}\n{o[-300:]}\n{e[-300:]}")


def t_reread_record_refuses_unreadable_size():
    """寫端保證讀端讀得了(代碼審發現):判定點出一條 30 萬字的長行,紀錄的 text 記整行、序列化後超過讀端單份上限 256 KB——
    原本照寫,提交後推送前的檢查讀不了、block 下每次推送都擋,出口只有 git rm 加重判。現在 record 量過大小、超過就不寫、回 2、講哪一行太長。
    訊息印位元組(原本兩個數字都取整成 KB,上限加 1 到 1023 位元組時印「256 KB,超過上限 256 KB」);處置提示講點出幾行、原文合計
    與最長那行(總量是行數乘行長,原本只怪最長那行),給的處置是把長行寫短或把筆記拆成幾篇。

    翻紅釘:拿掉 record 傳給落盤函式的大小上限 → 紀錄照寫、rc0 → ①紅;大小訊息改回取整的 KB → ③紅;提示只講最長那行 → ②④紅。"""
    print("t_reread_record_refuses_unreadable_size")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rrb6-"))
    long_line = "很長的一行貼上資料:" + "x" * 300000
    root, base = _rrb_repo("KEY:x", body=f"A 的第一行\n{long_line}\n最後一行")
    l_long = _rrb_line(root, "很長的一行貼上資料")
    _rc, _out, files = _rr_prepare(root, f"{base}..HEAD", "--all")
    item = next(f for f in files if _rr_meta(f)["筆記路徑"] == _rr_note("A"))
    rc, o, e = _rr(root, "reread-record", "--prepared", str(item),
                   "--report", str(_rr_report(tmp / "long.md", item, [{"line": l_long, "quote": "很長的一行貼上資料", "why": "w"}])))
    check("①點出超長行、紀錄會超過讀端單份上限 → rc2、擋下講上限與是哪一行、不寫紀錄",
          rc == 2 and "擋下:" in e and "上限 262144 位元組(256 KB)" in e and f"第 {l_long} 行" in e and _rr_records(root) == [],
          f"rc={rc}\n{o[-400:]}\n{e[-600:]}\n{[p.name for p in _rr_records(root)]}")
    check("②提示講點出幾行、原文合計、最長那行,處置是寫短或拆篇", "點出 1 行" in e and "最長的是第" in e and "拆成幾篇" in e, e[-600:])
    rc, o, e = _rr(root, "reread-record", "--prepared", str(item),
                   "--report", str(_rr_report(tmp / "short.md", item, [{"line": 1, "quote": "x", "why": "w"}])))
    check("對照組:點出一般長度的行 → 照寫(上限只擋讀不了的)", rc == 0 and len(_rr_records(root)) == 1, f"rc={rc}\n{o}\n{e}")
    # 上限加 1 位元組:印的兩個數字不能一樣(原本都取整成 256 KB);剛好等於上限照寫
    m = _load_lumos_inproc()
    doc = {"rows": [], "pad": ""}
    base_len = len((__import__("json").dumps(doc, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    for extra, want in ((1, None), (0, "寫")):
        doc["pad"] = "a" * (262144 - base_len + extra)
        name, why = m._note_audit_write_verdict(root, doc, dirname="governance/size-probe", max_bytes=262144)
        if want is None:
            check("③上限加 1 位元組 → 不寫,訊息印實際位元組與上限位元組,兩個數字不一樣",
                  name is None and "這份紀錄有 262145 位元組" in why and "上限 262144 位元組" in why, str(why))
        else:
            check("③對照組:剛好等於上限 → 照寫", name is not None and why is None, str(why))
    # 多列超限:100 列 × 3300 字,提示講點出 100 行(總量由列數乘行長決定)
    lines = [f"第{i:03d}列" + "y" * 3300 for i in range(100)]
    r2, b2 = _rrb_repo("KEY:x", body="\n".join(lines))
    _rc, _out, files = _rr_prepare(r2, f"{b2}..HEAD", "--all")
    item2 = next(f for f in files if _rr_meta(f)["筆記路徑"] == _rr_note("A"))
    rows = [{"line": _rrb_line(r2, f"第{i:03d}列"), "quote": f"第{i:03d}列", "why": "w"} for i in range(100)]
    rc, o, e = _rr(r2, "reread-record", "--prepared", str(item2), "--report", str(_rr_report(tmp / "many.md", item2, rows)))
    check("④點出 100 列、每列 3300 字 → rc2、不寫,提示講點出 100 行與原文合計,不只怪最長那行",
          rc == 2 and "點出 100 行" in e and "原文合計" in e and "拆成幾篇" in e and _rr_records(r2) == [], f"rc={rc}\n{e[-600:]}")


def t_reread_block_ledger_fits_4k():
    """回頭重讀「有東西」那一筆帳跟鄰居(舊句檢查、筆記形狀擋的放寬帳)一樣走 _gate_event_fit:整行超過 4096 位元組時先從尾端丟 rows、
    再丟 layer1_fps,各記自己的 _truncated,nodes 多時截到 20;筆數欄照記全數。原本直接寫、不量不截(代碼審發現)。
    ★量的跟寫的是同一行★:量與寫都帶被推頂端當 head_sha(代碼審發現:量時沒帶,寫時才補 commit 與 head_sha 兩欄,條目長度 ×1 時
    寫出 4120 位元組;席位掃 123 組有 20 組超過);「路徑=指紋」清單不放 note(note 會再寫一份到 detail、截不到,
    30 篇沒對照時 rows 丟光仍 5886 位元組)。掃條目數 × 條目長度 × 沒對照篇數,每一組整行都要 ≤ 4096;
    路徑長到 nodes 截到 20 還超過的那組照 _gate_event_fit 的約定照寫(清單丟光、nodes 恰好 20、記旗標)。

    翻紅釘:_note_reread_ledger_found 不走 _gate_event_fit → ①紅;量時不帶 head_sha → ②紅(掃描裡有落在縫裡的組);
    清單放回 note → ③紅;帳的 head_sha 改回 HEAD → ④紅。"""
    print("t_reread_block_ledger_fits_4k")
    import json as _j
    m = _load_lumos_inproc()
    root, _b = _rr_repo()
    led = root / "docs" / ".governance-log.jsonl"
    tip = "c" * 40

    def write(n_rows, mult, n_left, vault=_NA_VAULT, left_name="Systems/L{:02d}.md"):
        must = [{"kind": "reread", "path": f"Systems/R{i:02d}.md", "line": 3,
                 "text": "RULE:" + "很長的規則句子" * mult, "verdicts": {"a" * 16}} for i in range(n_rows)]
        left = [left_name.format(i) for i in range(n_left)]
        fps = dict({r: f"{i:016x}" for i, r in enumerate(left)}, **{"Systems/A.md": "b" * 16})
        res = {"fps": fps, "left": left, "layer2": {"must": must}, "scan": {"vault_rel": vault}, "tip": tip}
        m._note_reread_ledger_found(root, res, True)
        last = [ln for ln in led.read_text(encoding="utf-8").splitlines() if '"note-reread"' in ln][-1]
        return len((last + "\n").encode("utf-8")), _j.loads(last)
    size, e = write(30, 20, 0)
    check("①三十條長規則類條目:整行不超過 4096 位元組、從尾端丟 rows、記 rows_truncated、要處理條數照記 30",
          size <= 4096 and e.get("rows_truncated") is True
          and e.get("layer2_rows") == 30 and 0 < len(e.get("rows", [])) < 30
          and [r["line"] for r in e.get("rows", [])] == [3] * len(e.get("rows", []))
          and e["rows"][0]["path"].endswith("Systems/R00.md"),
          (size, {k: v for k, v in e.items() if k not in ("rows", "nodes")}))
    over = []
    for n_rows in (1, 5, 20, 30, 45, 60):
        for mult in (1, 3, 8, 20):
            for n_left in (0, 1, 15, 30, 50):
                size, e = write(n_rows, mult, n_left)
                if size > 4096 or e.get("head_sha") != tip:
                    over.append((n_rows, mult, n_left, size))
    check("②掃條目數 1 到 60 × 條目長度 ×1 到 ×20 × 沒對照 0 到 50 篇:每一組整行(含 commit 與 head_sha)都不超過 4096", over == [], str(over[:10]))
    size, e = write(0, 1, 30, vault="docs/lumos-toolchain-knowledge")
    check("③三十篇沒對照(真實長度的圖譜路徑)、沒有規則類條目:整行不超過 4096、note 不帶「路徑=指紋」清單、篇數照記 30",
          size <= 4096 and "=" not in e.get("note", "") and e.get("layer1") == 30
          and e["layer1_fps"][0] == {"path": "docs/lumos-toolchain-knowledge/Systems/L00.md", "fp": "0" * 16, "ver": "v1"},
          (size, e.get("note"), len(e.get("layer1_fps", []))))
    size, e = write(0, 1, 50, vault="docs/lumos-toolchain-knowledge")
    check("③五十篇沒對照:從尾端丟 layer1_fps、記 layer1_fps_truncated、整行不超過 4096",
          size <= 4096 and e.get("layer1_fps_truncated") is True and 0 < len(e.get("layer1_fps", [])) < 50 and e.get("layer1") == 50,
          (size, len(e.get("layer1_fps", []))))
    check("④帳的 head_sha 記被推頂端(不是工作目錄的 HEAD)、commit 是它的前 7 碼", e.get("head_sha") == tip and e.get("commit") == tip[:7],
          str({k: e.get(k) for k in ("head_sha", "commit")}))
    size, e = write(5, 3, 50, left_name="Systems/" + "很長的筆記名" * 20 + "{:02d}.md")
    check("⑤路徑長到 nodes 截到 20 還超過 4096:照 _gate_event_fit 的約定照寫——兩個清單丟光、nodes 恰好 20、記 rows_truncated",
          size > 4096 and e.get("rows") == [] and e.get("layer1_fps") == [] and len(e.get("nodes", [])) == 20
          and e.get("rows_truncated") is True and e.get("layer1_fps_truncated") is True and e.get("layer1") == 50,
          (size, len(e.get("nodes", [])), len(e.get("rows", [])), len(e.get("layer1_fps", []))))


def t_hooks_path_dir_shared():
    """core.hooksPath 的值怎麼解成資料夾只有一份(_hooks_path_dir):~ 展開、絕對路徑照用、相對路徑接在 repo 根底下、沒給回 None;
    _hooks_path_is_ours 與 enforcement 讀生效 pre-push 的 _enforcement_prepush_ungated 都用它,不各寫一份(代碼審發現:
    _hooks_path_is_ours 的說明寫「別留第二份實作」,enforcement 那支又寫了一份)。
    _enforcement_prepush_ungated 另有行為斷言:沒設 core.hooksPath 時讀 <根>/.git/hooks/pre-push(代碼審發現:預設路徑改錯字,
    原本只有讀原始碼字串的那條守,照綠);設了相對路徑時讀根底下那份。

    翻紅釘:兩支呼叫端任一支改回自己解析 → 紅;預設 .git/hooks 改錯字 → ⑤紅;相對路徑不接根 → ⑥紅。"""
    print("t_hooks_path_dir_shared")
    import inspect, os as _os
    m = _load_lumos_inproc()
    root = Path(tempfile.mkdtemp(prefix="gctl-hpd-"))
    check("相對路徑接在根底下", m._hooks_path_dir(root, "scripts/hooks") == root / "scripts" / "hooks", "")
    check("絕對路徑照用", m._hooks_path_dir(root, "/x/y") == Path("/x/y"), "")
    check("~ 展開", m._hooks_path_dir(root, "~/h") == Path(_os.path.expanduser("~/h")), "")
    check("沒給 → None", m._hooks_path_dir(root, "") is None and m._hooks_path_dir(root, None) is None, "")
    for fn in (m._hooks_path_is_ours, m._enforcement_prepush_ungated):
        src = inspect.getsource(fn)
        check(f"{fn.__name__} 用 _hooks_path_dir、自己不展開 ~", "_hooks_path_dir(" in src and "expanduser" not in src, src[:300])
    ungated = "#!/bin/sh\npython3 scripts/lumos note-audit reread-check --diff \"$r\"\n"
    gated = "#!/bin/sh\npython3 scripts/lumos note-audit reread-check --gate --diff \"$r\"\n"
    for rel, hp, label in ((".git/hooks", "", "⑤沒設 core.hooksPath → 讀 .git/hooks/pre-push"),
                           ("myhooks", "myhooks", "⑥設了相對路徑 → 讀根底下那份")):
        hd = root / rel
        hd.mkdir(parents=True, exist_ok=True)
        (hd / "pre-push").write_text(ungated, encoding="utf-8")
        got = m._enforcement_prepush_ungated(root, hp)
        (hd / "pre-push").write_text(gated, encoding="utf-8")
        got2 = m._enforcement_prepush_ungated(root, hp)
        check(f"{label}:那份沒帶 --gate 回它的路徑、帶了回 None", got == str(hd / "pre-push") and got2 is None, f"{got!r} {got2!r}")


def t_runner_drops_inherited_skip_env():
    """測試總檔開跑時清掉外面繼承來的整族 LUMOS_SKIP_* 單次略過變數(_isolate_environment 裡,代碼審發現:掛鉤逃生段教人
    `LUMOS_SKIP_REREAD_CHECK=1 git push`,掛鉤跑全套測試會原樣繼承,行程內直接呼叫工具函式的測試就被它改了行為而紅,
    逃生寫法反而讓推送被「測試有紅」擋下)。子行程帶三個同族變數、外加 CI 與 GITHUB_ACTIONS,各跑一支會被其中一個改掉行為的測試
    (回頭重讀判不了、筆記形狀擋的回頭條件、舊句檢查的入口)→ 全綠。三支各看得到一個變數:清除範圍縮成只清其中一個(或寫死名單漏掉)
    就有一支紅(代碼審發現:原本只跑回頭重讀那支,只清 LUMOS_SKIP_REREAD_CHECK 也照綠)。

    另有一條直接看「整族」:子行程載入測試總檔、跑 _isolate_environment,外面另設一個不在任何名單裡的 LUMOS_SKIP_ 開頭變數
    → 跑完環境裡除了它自己設回的 LUMOS_SKIP_CLAUDE_PLUGIN 沒有任何 LUMOS_SKIP_*(代碼審發現:三支各看一個變數,清除改成
    寫死那三個名字照綠)。

    翻紅釘:拿掉清 LUMOS_SKIP_* 那段 → 三支都紅;只清 LUMOS_SKIP_REREAD_CHECK → 筆記形狀擋與舊句檢查那兩支紅;
    清除改成寫死名單 → 整族那條紅。"""
    print("t_runner_drops_inherited_skip_env")
    import os as _os, subprocess as sp
    probe = ("import importlib.machinery as M, importlib.util as U, os, sys\n"
             "ld = M.SourceFileLoader('_tl_probe', sys.argv[1]); mod = U.module_from_spec(U.spec_from_loader('_tl_probe', ld))\n"
             "ld.exec_module(mod); mod._isolate_environment()\n"
             "print('SKIPS=' + ','.join(sorted(k for k in os.environ if k.startswith('LUMOS_SKIP_'))))\n")
    r = sp.run([sys.executable, "-c", probe, str(Path(__file__).resolve())], capture_output=True, text=True, timeout=300,
               check=False, env=dict(_os.environ, LUMOS_SKIP_ZZ_NOT_IN_ANY_LIST="1", LUMOS_SKIP_REREAD_CHECK="1"))
    got = next((ln[6:] for ln in r.stdout.splitlines() if ln.startswith("SKIPS=")), None)
    check("整族:外面設一個不在任何名單裡的 LUMOS_SKIP_ 變數,隔離後只剩 LUMOS_SKIP_CLAUDE_PLUGIN",
          r.returncode == 0 and got == "LUMOS_SKIP_CLAUDE_PLUGIN", f"rc={r.returncode} {got!r}\n{(r.stdout + r.stderr)[-800:]}")
    env = dict(_os.environ, LUMOS_SKIP_REREAD_CHECK="1", LUMOS_SKIP_NOTE_SHAPE="1", LUMOS_SKIP_DRIFT_CHECK="1",
               CI="true", GITHUB_ACTIONS="true")
    for t, var in (("t_reread_block_undecidable", "LUMOS_SKIP_REREAD_CHECK"),
                   ("t_note_shape_revisit_needs_date_or_probe", "LUMOS_SKIP_NOTE_SHAPE"),
                   ("t_drift_m1_review_r2_entry_guard", "LUMOS_SKIP_DRIFT_CHECK")):
        r = sp.run([sys.executable, str(Path(__file__).resolve()), "-k", t], capture_output=True, text=True, env=env, timeout=600)
        tail = (r.stdout + r.stderr)[-1500:]
        check(f"子行程帶三個 LUMOS_SKIP_*、CI、GITHUB_ACTIONS 跑 {t}(看得到 {var})→ 全綠",
              r.returncode == 0 and " 0 failed" in r.stdout and t in r.stdout, tail)


# ── 回頭重讀指紋不因主線前進失效(Projects/回頭重讀指紋不因主線前進失效_計劃,2026-10-14)──────────────────────────
# 夾具:有遠端(refs/remotes/origin/main 指在分支的起點)、分支開在上面;現有回頭重讀夾具沒有遠端、分岔點等於頂端,一律走 v1。
_RFP_ZERO = "0" * 40


def _rfp_repo(setup=None):
    """_rr_repo 起家、主線叫 main;setup(root) 給了就先在主線上改、提交;origin/main 指到這時的頂端,開 feat 分支。回 (根, 起點)。"""
    root, base = _rr_repo()
    _nh_git(root, "branch", "-M", "main")
    if setup is not None:
        setup(root)
        _nh_commit(root, "setup")
        base = _na_head(root)
    _nh_git(root, "remote", "add", "origin", str(root / "nowhere"))
    _nh_git(root, "update-ref", "refs/remotes/origin/main", base)
    _nh_git(root, "checkout", "-qb", "feat")
    return root, base


def _rfp_line(root, rel, n, text):
    """rel 的第 n 行(從 1 起)換成 text。"""
    p = root / rel
    ls = p.read_text(encoding="utf-8").split("\n")
    ls[n - 1] = text
    p.write_text("\n".join(ls), encoding="utf-8")


def _rfp_main_advance(root, edit, branch="feat"):
    """主線往前一個提交(edit(root) 改檔)、origin/main 跟上,再把 branch rebase 上去(不衝突的情形)。回 rebase 的結果。"""
    _nh_git(root, "checkout", "-q", "main")
    edit(root)
    _nh_commit(root, "main advance")
    _nh_git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
    _nh_git(root, "checkout", "-q", branch)
    return _nh_git(root, "rebase", "-q", "main")


def _rfp_items(root, rng, *extra):
    """prepare --all → {筆記路徑: 對照指紋}、項目檔清單、輸出。"""
    rc, out, files = _rr_prepare(root, rng, "--all", *extra)
    return {_rr_meta(f)["筆記路徑"]: _rr_meta(f)["對照指紋"] for f in files}, files, out


def _rfp_record(root, rng, tmp, *extra):
    """prepare --all → 每份交一份空報告 → record → 提交紀錄。回 {筆記路徑: 對照指紋}。"""
    fps, files, _out = _rfp_items(root, rng, *extra)
    for f in files:
        _rr(root, "reread-record", "--prepared", str(f), "--report", str(_rr_report(tmp / f"{f.stem}.md", f, [])))
    _nh_commit(root, "records")
    return fps


def _rfp_check(root, rng, *extra):
    """不帶 --gate 跑 reread-check → (rc, 輸出, 這次新增的 note-reread 事件)。"""
    n0 = _ns_gov(root)
    rc, o, e = _rr(root, "reread-check", "--diff", rng, *extra)
    return rc, o + e, [x for x in _gov_since(_ns_gov(root), n0) if x.get("gate") == "note-reread"]


def _rfp_push(branch="feat"):
    return ("--push-remote", "origin", "--pushed-ref", f"refs/heads/{branch}")


def _rfp_v1(m, root, note, about, rev="HEAD"):
    """那篇在 rev 的舊指紋(v1:頂端 blob 指紋)。只拿來判「這次用的不是 v1」,不當期望值的算法。"""
    oids = {}
    m._nodehome_list(root, _nh_git(root, "rev-parse", rev).stdout.strip(), oids=oids)
    return m._note_reread_contrast_fp(note, about, oids)


def _rfp_ev(ev):
    return ev[-1] if ev else {}


def t_reread_fp_survives_mainline_advance():
    """[S1] 分支改了 a.py、對照紀錄已記,主線改了 a.py 別處(不在作者改動前後三行內)、作者 rebase 上去:reread-check 靠 v2 認得
    已對照、不再列出。斷言命中的是 v2(事件 covered_by),不是碰巧 v1 也相同——前置先確認 v1 已經變了。
    判準來源:計劃〈做法〉1(v2 只認分岔點..頂端的改動)。翻紅釘:v2 改回認頂端 blob、或分岔點改用範圍起點 → ③紅。"""
    print("t_reread_fp_survives_mainline_advance")
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rfp-"))
    root, base = _rfp_repo()
    _rfp_line(root, "src/a.py", 15, "a15 = 150")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "feat")
    _rfp_record(root, f"{base}..HEAD", tmp)
    rc, o, ev = _rfp_check(root, f"{base}..HEAD")
    check("①前置:記完紀錄、同一頂端 → 已對照", rc == 0 and "都對照過" in o, o[-600:])
    v1_old = _rfp_v1(m, root, _rr_note("A"), ["src/a.py"])
    rb = _rfp_main_advance(root, lambda r: _rfp_line(r, "src/a.py", 2, "a2 = 20"))
    a = (root / "src" / "a.py").read_text(encoding="utf-8")
    check("②前置:rebase 成功、頂端的 a.py 同時有主線與作者的改動、v1 指紋已經變了",
          rb.returncode == 0 and "a2 = 20" in a and "a15 = 150" in a
          and _rfp_v1(m, root, _rr_note("A"), ["src/a.py"]) != v1_old, rb.stderr + a)
    rc, o, ev = _rfp_check(root, f"{_RFP_ZERO}..HEAD", *_rfp_push())
    check("③主線改了 a.py 別處、rebase 之後:推送前 check 靠 v2 認得已對照、不再列出",
          rc == 0 and "都對照過" in o and "Systems/A.md" not in o
          and _rfp_ev(ev).get("covered_by") == {"v1": 0, "v2": 1}, f"{o[-800:]}\n{_rfp_ev(ev)}")


def t_reread_fp_changes_with_own_patch():
    """[S2] rebase 時解衝突改到了作者對 a.py 的那一段 → reread-check 重新列出那篇(而且那篇用的是 v2,不是因為退回 v1 才列)。
    衝突用一般提交手造(主線改同一行、作者的提交在新主線上照解衝突的結果重做),不跑真的 rebase 衝突。
    翻紅釘:v2 不含改動本文(例如只記「改了」)→ ②紅。"""
    print("t_reread_fp_changes_with_own_patch")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rfp-"))
    root, base = _rfp_repo()
    _rfp_line(root, "src/a.py", 15, "a15 = 150")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "feat")
    _rfp_record(root, f"{base}..HEAD", tmp)
    rec = _nh_git(root, "ls-tree", "-r", "--name-only", "HEAD", "--", "governance/reread-verdicts/").stdout.split()
    note_text = (root / _rr_note("A")).read_text(encoding="utf-8")
    rec_files = {p: (root / p).read_bytes() for p in rec}
    _nh_git(root, "checkout", "-q", "main")
    _rfp_line(root, "src/a.py", 15, "a15 = 999")
    _nh_commit(root, "main 改同一行")
    _nh_git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
    _nh_git(root, "checkout", "-q", "-B", "feat", "main")
    _rfp_line(root, "src/a.py", 15, "a15 = 151")            # 解衝突:作者那一段變了
    (root / _rr_note("A")).write_text(note_text, encoding="utf-8")
    for p, b in rec_files.items():
        (root / p).parent.mkdir(parents=True, exist_ok=True)
        (root / p).write_bytes(b)
    _nh_commit(root, "feat(解完衝突重做)")
    check("①前置:新頂端帶著原本那幾份紀錄、作者那一段改成解衝突後的樣子",
          rec and all(_nh_git(root, "cat-file", "-e", f"HEAD:{p}").returncode == 0 for p in rec)
          and "a15 = 151" in (root / "src" / "a.py").read_text(encoding="utf-8"), str(rec))
    rc, o, ev = _rfp_check(root, f"{_RFP_ZERO}..HEAD", *_rfp_push())
    e = _rfp_ev(ev)
    check("②作者自己的改動變了 → 重新列出那篇,而且那篇是用 v2 判的",
          rc == 0 and "Systems/A.md" in o and "還沒對照" in o and (e.get("fp_counts") or {}).get("v2") == 1, f"{o[-800:]}\n{e}")


def t_reread_fp_same_for_prepare_and_check():
    """[S3] 同一份 refs、同一個頂端:手動 prepare 給不同起點、有兩條本機分支指向同一頂端、從另一個工作樹跑、目前簽出的不是頂端,
    算出的對照指紋都相同;記下之後推送前 check(帶推送參數)靠 v2 認得。
    翻紅釘:分岔點看目前簽出的分支(而不是頂端)→ ④紅;v2 用範圍起點 → ②紅。"""
    print("t_reread_fp_same_for_prepare_and_check")
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rfp-"))
    root, base = _rfp_repo()
    _rfp_line(root, "src/a.py", 5, "a5 = 50")
    _nh_commit(root, "feat 1")
    _rfp_line(root, "src/a.py", 15, "a15 = 150")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "feat 2")
    tip = _na_head(root)
    full, _f, out = _rfp_items(root, f"{base}..{tip}")
    fp = full.get(_rr_note("A"))
    check("①前置:對照指紋不是 v1(用的是 v2)", fp and fp != _rfp_v1(m, root, _rr_note("A"), ["src/a.py"]), out[-600:])
    last, _f, out = _rfp_items(root, f"{tip}~1..{tip}")
    check("②手動 prepare 只給最後一個提交當起點 → 對照指紋相同", last.get(_rr_note("A")) == fp, f"{last} {fp}")
    _nh_git(root, "branch", "feat-copy", tip)
    two, _f, out = _rfp_items(root, f"{base}..{tip}")
    check("③兩條本機分支指向同一頂端 → 對照指紋相同", two.get(_rr_note("A")) == fp, f"{two} {fp}")
    _nh_git(root, "checkout", "-q", "main")
    other, _f, out = _rfp_items(root, f"{base}..{tip}")
    check("④目前簽出的是 main(不是頂端)→ 對照指紋相同", other.get(_rr_note("A")) == fp, f"{other} {fp}")
    wt = Path(tempfile.mkdtemp(prefix="gctl-rfp-wt-")) / "wt"
    _nh_git(root, "worktree", "add", "-q", "--detach", str(wt), tip)
    wfp, _f, out = _rfp_items(wt, f"{base}..{tip}")
    check("⑤從另一個工作樹(detached 在頂端)跑 → 對照指紋相同", wfp.get(_rr_note("A")) == fp, f"{wfp} {fp}\n{out[-400:]}")
    _nh_git(root, "worktree", "remove", "--force", str(wt))
    _nh_git(root, "checkout", "-q", "feat")
    _nh_git(root, "branch", "-D", "feat-copy")
    _rfp_record(root, f"{tip}~1..{tip}", tmp)
    rc, o, ev = _rfp_check(root, f"{_RFP_ZERO}..HEAD", *_rfp_push())
    check("⑥手動 prepare(只給最後一個提交)記下的紀錄,推送前 check 帶推送參數也認得(靠 v2)",
          rc == 0 and "都對照過" in o and _rfp_ev(ev).get("covered_by") == {"v1": 0, "v2": 1}, f"{o[-600:]}\n{_rfp_ev(ev)}")


def t_reread_fp_falls_back_to_blob():
    """[S4] 推主線(頂端在主線上)或算不出分岔點時,對照指紋等於現行頂端 blob 指紋算法算出的值。期望值是寫死的十六進位字面值
    (2026-10-14 在改動前的程式上對這個固定夾具量到:筆記路徑、a.py 內容、範本版本 1 全固定),不在測試裡重算。
    守衛:對現行程式本來就綠;變異驗證見計劃實作紀錄(把 v1 的輸入多加一行版本字樣 → 三項都紅)。"""
    print("t_reread_fp_falls_back_to_blob")
    want = "d3b8da5c06eaea46"
    root, base = _rr_repo()
    _rr_touch(root, "src/a.py")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "r")
    fps, _f, out = _rfp_items(root, f"{base}..HEAD")
    check("①沒有遠端(算不出分岔點)→ 等於頂端 blob 指紋的字面值", fps.get(_rr_note("A")) == want, f"{fps}\n{out[-400:]}")
    _nh_git(root, "branch", "-M", "main")
    _nh_git(root, "remote", "add", "origin", str(root / "nowhere"))
    _nh_git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
    fps, _f, out = _rfp_items(root, f"{base}..HEAD")
    check("②頂端就在遠端主線上(推主線)→ 等於同一個字面值", fps.get(_rr_note("A")) == want, f"{fps}\n{out[-400:]}")
    _nh_git(root, "update-ref", "refs/remotes/origin/main", base)
    _nh_git(root, "checkout", "-q", "--orphan", "lone")
    _nh_commit(root, "孤兒")
    _nh_git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
    _nh_git(root, "checkout", "-q", "main")
    fps, _f, out = _rfp_items(root, f"{base}..HEAD")
    check("③跟遠端主線沒有共同祖先 → 等於同一個字面值", fps.get(_rr_note("A")) == want, f"{fps}\n{out[-400:]}")


def t_reread_fp_ignores_local_diff_config():
    """[S5] 作者本機設了 diff.algorithm=patience、noprefix、interHunkContext=10、mnemonicPrefix、suppressBlankEmpty、
    indentHeuristic=false、外部 diff 工具、diff.renames=copies、color.ui=always 時,v2 指紋跟沒設時相同。
    夾具讓這些設定真的會改變 diff:作者改兩處相隔七行(interHunkContext=10 會併成一段)、上下文有空白行(suppressBlankEmpty)。
    翻紅釘:指紋那次 diff 拿掉 --inter-hunk-context=0 → ②紅。"""
    print("t_reread_fp_ignores_local_diff_config")
    m = _load_lumos_inproc()
    root, base = _rfp_repo(lambda r: _rfp_line(r, "src/a.py", 9, ""))
    _rfp_line(root, "src/a.py", 5, "a5 = 50")
    _rfp_line(root, "src/a.py", 13, "a13 = 130")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "feat")
    clean, _f, out = _rfp_items(root, f"{base}..HEAD")
    fp = clean.get(_rr_note("A"))
    check("①前置:用的是 v2", fp and fp != _rfp_v1(m, root, _rr_note("A"), ["src/a.py"]), out[-400:])
    ext = root.parent / f"{root.name}-ext.sh"
    ext.write_text("#!/bin/sh\necho garbage\n", encoding="utf-8")
    ext.chmod(0o755)
    for k, v in (("diff.algorithm", "patience"), ("diff.noprefix", "true"), ("diff.interHunkContext", "10"),
                 ("diff.mnemonicPrefix", "true"), ("diff.suppressBlankEmpty", "true"), ("diff.indentHeuristic", "false"),
                 ("diff.external", str(ext)), ("diff.renames", "copies"), ("color.ui", "always"), ("diff.context", "8")):
        _nh_git(root, "config", k, v)
    probe = _nh_git(root, "diff", f"{base}..HEAD", "--", "src/a.py").stdout
    check("②前置:這些設定真的讓一般的 git diff 輸出變了", "garbage" in probe, probe[:200])
    cfg, _f, out = _rfp_items(root, f"{base}..HEAD")
    check("②本機 diff 設定不影響 v2 指紋", cfg.get(_rr_note("A")) == fp, f"{cfg} {fp}\n{out[-400:]}")


def t_reread_fp_untouched_file_ignored():
    """[S6] 那篇 about_code 有兩支檔,分支只改了第一支;主線改了第二支、作者 rebase 上去 → 那篇的指紋不變,check 照樣靠 v2 認得。
    翻紅釘:「未改」那一項改記頂端 blob → ②紅。"""
    print("t_reread_fp_untouched_file_ignored")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rfp-"))
    root, base = _rfp_repo(lambda r: _nh_node(r, "A", about=["src/a.py", "src/b.py"], body="A 的第一行"))
    _rfp_line(root, "src/a.py", 15, "a15 = 150")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "feat")
    before = _rfp_record(root, f"{base}..HEAD", tmp)
    rb = _rfp_main_advance(root, lambda r: _rfp_line(r, "src/b.py", 3, "b3 = 30"))
    check("①前置:rebase 成功、頂端的 b.py 有主線的改動", rb.returncode == 0
          and "b3 = 30" in (root / "src" / "b.py").read_text(encoding="utf-8"), rb.stderr)
    after, _f, _o = _rfp_items(root, f"{_RFP_ZERO}..HEAD", *_rfp_push())
    rc, o, ev = _rfp_check(root, f"{_RFP_ZERO}..HEAD", *_rfp_push())
    check("②主線只改了分支沒碰的第二支檔 → 指紋不變、check 靠 v2 認得",
          before.get(_rr_note("A")) and after.get(_rr_note("A")) == before.get(_rr_note("A"))
          and "都對照過" in o and _rfp_ev(ev).get("covered_by") == {"v1": 0, "v2": 1}, f"{before} {after}\n{o[-600:]}")


def t_reread_fp_keeps_whitespace():
    """[S7] 兩條分支對同一支 Python 檔的改動只差縮排(一條把 return y 搬進迴圈、一條只把它縮成兩格)→ 兩者的 v2 指紋不同。
    兩邊都先確認用的是 v2(不然 v1 本來就不同,這條守不到 v2)。守衛:變異驗證見計劃實作紀錄(指紋前把空白正規化掉 → ②紅)。"""
    print("t_reread_fp_keeps_whitespace")
    m = _load_lumos_inproc()
    src = "def f(xs):\n    for x in xs:\n        y = x\n    return y\n" + "".join(f"z{i} = {i}\n" for i in range(10))
    root, base = _rfp_repo(lambda r: _nh_file(r, "src/a.py", src))
    _rfp_line(root, "src/a.py", 4, "        return y")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "搬進迴圈")
    one, _f, _o = _rfp_items(root, f"{base}..HEAD")
    v1_one = _rfp_v1(m, root, _rr_note("A"), ["src/a.py"])
    _nh_git(root, "checkout", "-q", "-b", "feat2", base)
    _rfp_line(root, "src/a.py", 4, "  return y")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "縮成兩格")
    two, _f, _o = _rfp_items(root, f"{base}..HEAD")
    v1_two = _rfp_v1(m, root, _rr_note("A"), ["src/a.py"])
    a, b = one.get(_rr_note("A")), two.get(_rr_note("A"))
    check("①前置:兩條都用 v2", a and b and a != v1_one and b != v1_two, f"{a} {v1_one} {b} {v1_two}")
    check("②只差縮排的兩種改動 → v2 指紋不同", a != b, f"{a} {b}")


def t_reread_fp_binary_by_object():
    """[S9] 分支先後把同一支二進位檔(內容有 NUL,git 只印「Binary files … differ」)改成兩種不同內容 → 兩次的 v2 指紋不同;
    本機設了 core.abbrev(物件編號縮寫長度,各機器、各 repo 大小不同時 git 自動挑的長度也不同)指紋不變——記的是完整編號。
    (2026-10-14 前用 .gitattributes 的 -diff 造;指紋改成不讀屬性檔之後那樣造的檔照文字比,改用真的二進位內容。)
    翻紅釘:二進位改動不記物件編號(_patch_file_changes 拿掉 post-blob)→ ②紅;指紋那次 diff 拿掉 --full-index → ③紅。"""
    print("t_reread_fp_binary_by_object")
    m = _load_lumos_inproc()

    def setup(r):
        _nh_file(r, "data/x.dat", "base\x00\n")
        _nh_node(r, "A", about=["src/a.py", "data/x.dat"], body="A 的第一行")
    root, base = _rfp_repo(setup)
    _nh_file(root, "data/x.dat", "AAAA\x00\n")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "x AAAA")
    one, files, _o = _rfp_items(root, f"{base}..HEAD")
    body = _rr_body(files[0]) if files else ""
    v1_one = _rfp_v1(m, root, _rr_note("A"), ["src/a.py", "data/x.dat"])
    _nh_git(root, "checkout", "-q", "-b", "feat2", base)
    _nh_file(root, "data/x.dat", "BBBB\x00\n")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "x BBBB")
    two, _f, _o = _rfp_items(root, f"{base}..HEAD")
    a, b = one.get(_rr_note("A")), two.get(_rr_note("A"))
    check("①前置:git 把它當二進位(只印 Binary files … differ)、用的是 v2", "Binary files" in body and a and a != v1_one,
          f"{a} {v1_one}\n{body[-600:]}")
    check("②同一支二進位檔改成兩種內容 → v2 指紋不同", a != b, f"{a} {b}")
    _nh_git(root, "config", "core.abbrev", "12")
    two2, _f, _o = _rfp_items(root, f"{base}..HEAD")
    check("③本機設 core.abbrev=12 → 指紋不變(記完整物件編號)", two2.get(_rr_note("A")) == b, f"{two2} {b}")


def _rfp_index_nfd(root, path, data):
    """用 git 原樣位元組把 path(NFD)放進索引:-c core.precomposeunicode=false,macOS 預設會把參數轉成 NFC。"""
    import subprocess as sp
    sha = sp.run(["git", "-C", str(root), "hash-object", "-w", "--stdin"], input=data, capture_output=True).stdout.decode().strip()
    sp.run(["git", "-C", str(root), "-c", "core.precomposeunicode=false", "update-index", "--add", "--cacheinfo",
            f"100644,{sha},{path}"], capture_output=True)


def t_reread_fp_nfd_path_not_unchanged():
    """[S10] about_code 用 NFC 寫、樹裡存的是 NFD 檔名、分支改了那支檔 → 那一項不被記成未改:指紋用 v2(只有它改了,誤記成未改
    就會「全部未改」退回 v1),判定者的 diff 也帶到那支檔的改動。翻紅釘:per-file diff 不釘 core.precomposeunicode=false → ②紅(macOS)。"""
    print("t_reread_fp_nfd_path_not_unchanged")
    import unicodedata as _ud
    m = _load_lumos_inproc()
    nfc_p, nfd_p = _ud.normalize("NFC", "src/é.py"), _ud.normalize("NFD", "src/é.py")
    root, base0 = _rr_repo()
    _nh_git(root, "branch", "-M", "main")
    _rfp_index_nfd(root, nfd_p, b"e1 = 1\ne2 = 2\n")
    _nh_node(root, "A", about=["src/a.py", nfc_p], body="A 的第一行")
    _rr_commit_index(root, "nfd file", _rr_note("A"))
    base = _na_head(root)
    tree = _nh_git(root, "-c", "core.precomposeunicode=false", "ls-tree", "-r", "-z", "--name-only", "HEAD").stdout.split("\0")
    check("①前置:樹裡存的是 NFD 檔名", nfd_p in tree and nfc_p not in tree, str(tree))
    _nh_git(root, "remote", "add", "origin", str(root / "nowhere"))
    _nh_git(root, "update-ref", "refs/remotes/origin/main", base)
    _nh_git(root, "checkout", "-qb", "feat")
    _rfp_index_nfd(root, nfd_p, b"e1 = 1\ne2 = 20\n")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _rr_commit_index(root, "change nfd", _rr_note("A"))
    fps, files, out = _rfp_items(root, f"{base}..HEAD")
    body = _rr_body(files[0]) if files else ""
    fp = fps.get(_rr_note("A"))
    check("②分支改了 NFD 檔名的那支 → 不記成未改:用 v2、diff 帶到它的改動",
          fp and fp != _rfp_v1(m, root, _rr_note("A"), ["src/a.py", nfc_p]) and "+e2 = 20" in body, f"{fp}\n{out[-400:]}\n{body[-800:]}")


def t_reread_fp_all_unchanged_uses_v1():
    """[S11] 候選是範圍起點算的、指紋是分岔點算的:手動給比分岔點更早的起點,範圍裡只有主線改了 a.py、分支只改了筆記 →
    about_code 每一項在分岔點..頂端都未改,那篇用 v1(事件記退回原因「全部未改」)。翻紅釘:拿掉「全部未改退回 v1」→ ①②紅。"""
    print("t_reread_fp_all_unchanged_uses_v1")
    m = _load_lumos_inproc()
    root, old = _rr_repo()
    _nh_git(root, "branch", "-M", "main")
    _rfp_line(root, "src/a.py", 2, "a2 = 20")
    _nh_commit(root, "main 改 a.py")
    _nh_git(root, "remote", "add", "origin", str(root / "nowhere"))
    _nh_git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
    _nh_git(root, "checkout", "-qb", "feat")
    _rr_touch(root, _rr_note("A"), "分支只改筆記")
    _nh_commit(root, "note only")
    fps, _f, out = _rfp_items(root, f"{old}..HEAD")
    check("①about_code 在分岔點..頂端全部未改 → 用 v1(等於頂端 blob 指紋)",
          fps.get(_rr_note("A")) == _rfp_v1(m, root, _rr_note("A"), ["src/a.py"]), f"{fps}\n{out[-400:]}")
    rc, o, ev = _rfp_check(root, f"{old}..HEAD")
    fc = _rfp_ev(ev).get("fp_counts") or {}
    check("②check 的事件記下退回原因「全部未改」", fc.get("v1") == 1 and (fc.get("v1_why") or {}).get("全部未改") == 1, str(_rfp_ev(ev)))


def t_reread_fp_accepts_v1_records():
    """[S12] 升級前用 v1 記的紀錄,升級後同一頂端的 check 照舊認得已對照(先判 v1);只有 v2 紀錄、改用 v1 判的情形
    (頂端已在遠端主線上、沒有遠端主線)不當成已對照。守衛:變異驗證見計劃實作紀錄(拿掉 v1 那一關 → ①紅)。"""
    print("t_reread_fp_accepts_v1_records")
    import json as _j
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rfp-"))
    root, base = _rfp_repo()
    _rfp_line(root, "src/a.py", 15, "a15 = 150")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "feat")
    _rfp_record(root, f"{base}..HEAD", tmp)
    d = root / "governance" / "reread-verdicts"
    v1 = _rfp_v1(m, root, _rr_note("A"), ["src/a.py"])
    for p in list(d.glob("*.json")):              # 改造成「升級前用 v1 記的」那一份:檔名與內容的對照指紋都換成 v1
        doc = _j.loads(p.read_text(encoding="utf-8"))
        doc["contrast_fp"] = v1
        _nh_git(root, "rm", "-q", "--", str(p.relative_to(root)))
        d.mkdir(parents=True, exist_ok=True)       # git rm 刪掉最後一份時會連資料夾一起刪
        (d / (v1 + p.name[16:])).write_text(_j.dumps(doc, ensure_ascii=False), encoding="utf-8")
    _nh_commit(root, "v1 record")
    rc, o, ev = _rfp_check(root, f"{_RFP_ZERO}..HEAD", *_rfp_push())
    check("①升級前用 v1 記的紀錄:同一頂端照舊認得已對照(靠 v1)",
          rc == 0 and "都對照過" in o and _rfp_ev(ev).get("covered_by") == {"v1": 1, "v2": 0}, f"{o[-600:]}\n{_rfp_ev(ev)}")
    r2, b2 = _rfp_repo()
    _rfp_line(r2, "src/a.py", 15, "a15 = 150")
    _rr_touch(r2, _rr_note("A"), "A 追加")
    _nh_commit(r2, "feat")
    fps = _rfp_record(r2, f"{b2}..HEAD", tmp)
    check("②前置:這份紀錄是 v2 記的", fps.get(_rr_note("A")) and fps[_rr_note("A")] != _rfp_v1(m, r2, _rr_note("A"), ["src/a.py"]),
          str(fps))
    _nh_git(r2, "update-ref", "refs/remotes/origin/main", "HEAD")
    rc, o, ev = _rfp_check(r2, f"{b2}..HEAD")
    check("②只有 v2 紀錄、頂端已在遠端主線上(改用 v1 判)→ 不當成已對照", "Systems/A.md" in o and "還沒對照" in o, o[-600:])
    _nh_git(r2, "update-ref", "-d", "refs/remotes/origin/main")
    rc, o, ev = _rfp_check(r2, f"{b2}..HEAD")
    check("③只有 v2 紀錄、沒有遠端主線(回退的情形)→ 不當成已對照", "Systems/A.md" in o and "還沒對照" in o, o[-600:])


def t_reread_fp_event_fields():
    """[S13] reread-check 的 note-reread 事件(reminded、covered、none)帶 branch、fp_counts、covered_by、v2_only,
    layer1_fps 每筆帶 ver;covered 那筆的 v2_only 列出靠 v2 命中那篇的路徑與兩種指紋。"""
    print("t_reread_fp_event_fields")
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rfp-"))
    root, base = _rfp_repo()
    _rfp_line(root, "src/a.py", 15, "a15 = 150")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "feat")
    rc, o, ev = _rfp_check(root, f"{base}..HEAD", *_rfp_push())
    e = _rfp_ev(ev)
    keys = ("branch", "fp_counts", "covered_by", "v2_only")
    check("①reminded:帶四個欄位,branch 是被推的 ref、fp_counts 記 v2 一篇、layer1_fps 每筆帶 ver",
          e.get("kind") == "reminded" and all(k in e for k in keys) and e.get("branch") == "refs/heads/feat"
          and (e.get("fp_counts") or {}).get("v2") == 1 and e.get("layer1_fps")
          and all(x.get("ver") == "v2" for x in e["layer1_fps"]), str(e))
    fps = _rfp_record(root, f"{base}..HEAD", tmp)
    _rfp_main_advance(root, lambda r: _rfp_line(r, "src/a.py", 2, "a2 = 20"))
    rc, o, ev = _rfp_check(root, f"{_nh_git(root, 'rev-parse', 'origin/main').stdout.strip()}..HEAD")
    e = _rfp_ev(ev)
    v1 = _rfp_v1(m, root, _rr_note("A"), ["src/a.py"])
    check("②covered(手動、目前簽出 feat):帶四個欄位、branch 是目前的分支、v2_only 列那篇的路徑與兩種指紋",
          e.get("kind") == "covered" and all(k in e for k in keys) and e.get("branch") == "refs/heads/feat"
          and e.get("covered_by") == {"v1": 0, "v2": 1}
          and e.get("v2_only") == [{"path": _rr_note("A"), "v1": v1, "v2": fps.get(_rr_note("A"))}], str(e))
    b2 = _na_head(root)
    _rr_touch(root, "src/c.py")
    _nh_commit(root, "c only")
    _nh_git(root, "checkout", "-q", "--detach", "HEAD")
    rc, o, ev = _rfp_check(root, f"{b2}..HEAD")
    e = _rfp_ev(ev)
    check("③none(沒候選、detached):帶四個欄位、branch 寫空", e.get("kind") == "none" and all(k in e for k in keys)
          and e.get("branch") == "" and e.get("covered_by") == {"v1": 0, "v2": 0}, str(e))


def t_reread_fp_respects_budget():
    """[S14] 整體預算剩不到 3 秒時(把 _NOTE_REREAD_BUDGET_SEC 設成 2.5,掃描跑完一定剩不到 3 秒),指紋這一步不再跑 git
    (沒有 --raw、--full-index、--points-at 這幾種呼叫),候選用 v1、事件記退回原因「逾時」,check 照樣判完(reminded,不是判不了)。
    翻紅釘:指紋這一步不看剩餘預算 → ①紅。"""
    print("t_reread_fp_respects_budget")
    import contextlib, io
    m = _load_lumos_inproc()
    root, base = _rfp_repo()
    _rfp_line(root, "src/a.py", 15, "a15 = 150")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "feat")
    g = m.cmd_note_audit_reread_check.__globals__
    real, calls = g["_lens_git"], []

    def spy(repo_root, *args, **kw):
        calls.append(args)
        return real(repo_root, *args, **kw)
    saved = {k: g[k] for k in ("_lens_git", "_NOTE_REREAD_BUDGET_SEC")}
    n0 = _ns_gov(root)
    so = io.StringIO()
    try:
        g.update({"_lens_git": spy, "_NOTE_REREAD_BUDGET_SEC": 2.5})
        with contextlib.redirect_stdout(so), contextlib.redirect_stderr(io.StringIO()):
            rc = m.cmd_note_audit_reread_check(repo=str(root), diff_range=f"{base}..HEAD")
    finally:
        g.update(saved)
    ev = [x for x in _gov_since(_ns_gov(root), n0) if x.get("gate") == "note-reread"]
    e = _rfp_ev(ev)
    fpcalls = [a for a in calls if any(x in a for x in ("--raw", "--full-index", "--points-at"))]
    check("①剩不到 3 秒:指紋這一步不跑 git", calls and not fpcalls, str(fpcalls[:3]))
    check("②候選用 v1、事件記「逾時」、照樣判完(reminded)",
          rc == 0 and e.get("kind") == "reminded" and (e.get("fp_counts") or {}).get("v1_why", {}).get("逾時") == 1 and e.get("undecided") == e.get("late"),
          f"{so.getvalue()[-400:]}\n{e}")


def t_reread_prepare_material_matches_fp():
    """[S15] 用 v2 時,prepare 給判定者的 diff 是分岔點..頂端、只含那篇 about_code 裡分支改過的檔——即使手動 --diff 只給最後一個提交
    (分支前一個提交的改動也在裡面,分支改了但不歸這篇的 b.py 不在 diff 裡);給判定者的 diff 有內容被截掉時那篇用 v1;
    只把上下文縮成 1 行、改動行都還在時不算截掉、照用 v2。翻紅釘:v2 照舊用範圍 diff → ①紅;截掉不退回 → ③紅。"""
    print("t_reread_prepare_material_matches_fp")
    import contextlib, io, re as _re
    m = _load_lumos_inproc()
    root, base = _rfp_repo()
    _rfp_line(root, "src/a.py", 5, "a5 = 50")
    _rfp_line(root, "src/b.py", 5, "b5 = 50")
    _nh_commit(root, "feat 1")
    _rfp_line(root, "src/a.py", 15, "a15 = 150")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "feat 2")
    fps, files, out = _rfp_items(root, "HEAD~1..HEAD")
    body = _rr_body(files[0]) if files else ""
    v1 = _rfp_v1(m, root, _rr_note("A"), ["src/a.py"])
    check("①v2:手動只給最後一個提交,diff 仍是分岔點..頂端(含前一個提交的 a5)、不含不歸這篇的 b.py",
          fps.get(_rr_note("A")) not in (None, v1) and "+a5 = 50" in body and "+a15 = 150" in body
          and "diff --git a/src/b.py" not in body, f"{fps}\n{body[-1200:]}")

    def prep(cap):
        g = m.cmd_note_audit_reread_prepare.__globals__
        saved = g["_NOTE_REREAD_DIFF_CAP"]
        so = io.StringIO()
        try:
            g["_NOTE_REREAD_DIFF_CAP"] = cap
            with contextlib.redirect_stdout(so), contextlib.redirect_stderr(io.StringIO()):
                m.cmd_note_audit_reread_prepare(repo=str(root), diff_range="HEAD~1..HEAD", orchestrator="claude", all_=True)
        finally:
            g["_NOTE_REREAD_DIFF_CAP"] = saved
        fs = [Path(f) for f in _re.findall(r"項目檔:(\S+\.md)$", so.getvalue(), _re.M)]
        return (_rr_meta(fs[0])["對照指紋"], _rr_body(fs[0])) if fs else (None, so.getvalue())
    full = _nh_git(root, "diff", "--no-ext-diff", "-U1", "--src-prefix=a/", "--dst-prefix=b/", "origin/main..HEAD", "--",
                   "src/a.py").stdout
    fp1, b1 = prep(len(full) + 10)
    check("②只縮了上下文、改動行都還在 → 不算截掉,照用 v2", fp1 == fps.get(_rr_note("A")) and "[截斷:" not in b1
          and "+a5 = 50" in b1 and "+a15 = 150" in b1, f"{fp1}\n{b1[-800:]}")
    fp2, b2 = prep(60)
    check("③判定者的 diff 有內容被截掉 → 那篇用 v1", fp2 == v1 and "[截斷:" in b2, f"{fp2} {v1}\n{b2[-800:]}")


def t_reread_fp_split_and_empty_diff():
    """[S16] 同一行在換頁符號(\\x0c)之後的內容不同的兩種改動 → v2 指紋不同(只用 \\n 切行;splitlines 會在換頁符號處多切一刀、
    後半段被丟掉);清單裡有某支檔、它的 diff 卻是空的 → 那篇用 v1(事件記「diff 空」)。空 diff 用替身攔下指紋那次 git diff 造
    (照實際踩過的兩種成因——:(literal) 前綴與 NFD 路徑——在本機重現要靠刻意寫錯的旗標,不另造)。
    翻紅釘:_patch_file_changes 回頭重讀那邊改回 splitlines → ②紅;拿掉「diff 空退回」→ ③紅。"""
    print("t_reread_fp_split_and_empty_diff")
    import contextlib, io, subprocess as _sp
    m = _load_lumos_inproc()
    root, base = _rfp_repo()
    _rfp_line(root, "src/a.py", 15, "a15 = 1\x0cfoo")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "ff foo")
    one, _f, _o = _rfp_items(root, f"{base}..HEAD")
    v1_one = _rfp_v1(m, root, _rr_note("A"), ["src/a.py"])
    _nh_git(root, "checkout", "-q", "-b", "feat2", base)
    _rfp_line(root, "src/a.py", 15, "a15 = 1\x0cbar")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "ff bar")
    two, _f, _o = _rfp_items(root, f"{base}..HEAD")
    a, b = one.get(_rr_note("A")), two.get(_rr_note("A"))
    check("①前置:兩條都用 v2", a and b and a != v1_one, f"{a} {b} {v1_one}")
    check("②同一行換頁符號之後的內容不同 → v2 指紋不同", a != b, f"{a} {b}")
    g = m.cmd_note_audit_reread_check.__globals__
    real = g["_lens_git"]

    def empty(repo_root, *args, **kw):
        if "--full-index" in args:
            return _sp.CompletedProcess(args, 0, b"", b"")
        return real(repo_root, *args, **kw)
    n0 = _ns_gov(root)
    try:
        g["_lens_git"] = empty
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            m.cmd_note_audit_reread_check(repo=str(root), diff_range=f"{base}..HEAD")
    finally:
        g["_lens_git"] = real
    e = _rfp_ev([x for x in _gov_since(_ns_gov(root), n0) if x.get("gate") == "note-reread"])
    fc = e.get("fp_counts") or {}
    check("③清單裡有 a.py、它的 diff 卻是空的 → 那篇用 v1(記「diff 空」)", fc.get("v1") == 1 and fc.get("v2") == 0
          and (fc.get("v1_why") or {}).get("diff 空") == 1, str(e))


def t_reread_fp_v2_only_own_records():
    """[S17] 主線上已有一筆 v2 紀錄(別的分支記的、已合進主線),另一條分支做出逐字相同的改動 → 不被那筆紀錄判成已對照;
    這條分支自己記了之後、主線又往前、rebase 上去,自己的 v2 紀錄照樣命中。
    翻紅釘:v2 不看「分岔點的樹裡沒有這支紀錄檔」→ ②紅。"""
    print("t_reread_fp_v2_only_own_records")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rfp-"))
    root, base = _rfp_repo()
    _rfp_line(root, "src/a.py", 15, "a15 = 150")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "feat1")
    first = _rfp_record(root, f"{base}..HEAD", tmp)
    _nh_git(root, "checkout", "-q", "main")
    _nh_git(root, "merge", "-q", "--ff-only", "feat")
    _rfp_line(root, "src/a.py", 15, "a15 = 15")
    _nh_commit(root, "main 把 a15 改回去")
    _nh_git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
    _nh_git(root, "checkout", "-q", "-b", "feat2")
    _rfp_line(root, "src/a.py", 15, "a15 = 150")
    _rr_touch(root, _rr_note("A"), "feat2 追加")
    _nh_commit(root, "feat2 同樣的改動")
    again, _f, _o = _rfp_items(root, f"{_RFP_ZERO}..HEAD", *_rfp_push("feat2"))
    check("①前置:feat2 的 v2 指紋跟主線上那筆紀錄相同(逐字相同的改動)",
          first.get(_rr_note("A")) and again.get(_rr_note("A")) == first.get(_rr_note("A")), f"{first} {again}")
    rc, o, ev = _rfp_check(root, f"{_RFP_ZERO}..HEAD", *_rfp_push("feat2"))
    check("②主線上別人的 v2 紀錄不替這條分支背書 → 照列", "Systems/A.md" in o and "還沒對照" in o, o[-600:])
    _rfp_record(root, f"{_RFP_ZERO}..HEAD", tmp, *_rfp_push("feat2"))
    rb = _rfp_main_advance(root, lambda r: _rfp_line(r, "src/a.py", 2, "a2 = 20"), branch="feat2")
    rc, o, ev = _rfp_check(root, f"{_RFP_ZERO}..HEAD", *_rfp_push("feat2"))
    check("③這條分支自己記的 v2 紀錄,rebase 之後照樣命中", rb.returncode == 0 and "都對照過" in o
          and _rfp_ev(ev).get("covered_by") == {"v1": 0, "v2": 1}, f"{rb.stderr}\n{o[-600:]}\n{_rfp_ev(ev)}")


def t_reread_fp_ignores_local_mainline():
    """[S18] 本機 main 有還沒推出去、改到 about_code 檔的提交,分支從它開出時,分岔點只看遠端主線:那支檔不被記成未改(用 v2,
    diff 帶到本機 main 那個提交的改動)。翻紅釘:回頭重讀的分岔點把本機 main 算進主線候選 → ①紅(全部未改、退回 v1)。"""
    print("t_reread_fp_ignores_local_mainline")
    m = _load_lumos_inproc()
    root, base = _rfp_repo()
    _nh_git(root, "checkout", "-q", "main")
    _rfp_line(root, "src/a.py", 2, "a2 = 20")
    _nh_commit(root, "本機 main 還沒推")
    _nh_git(root, "checkout", "-q", "-B", "feat", "main")
    _rr_touch(root, _rr_note("A"), "分支只改筆記")
    _nh_commit(root, "note")
    fps, files, out = _rfp_items(root, f"{base}..HEAD")
    body = _rr_body(files[0]) if files else ""
    check("①本機 main 沒推出去的改動算進要對照的改動:用 v2、diff 帶到 a2",
          fps.get(_rr_note("A")) not in (None, _rfp_v1(m, root, _rr_note("A"), ["src/a.py"])) and "+a2 = 20" in body,
          f"{fps}\n{out[-400:]}\n{body[-600:]}")


def t_reread_fp_ff_main_uses_branch_record():
    """[S19] 分支記了 v2 紀錄、本機快轉進 main 後推 main:分岔點仍是遠端主線,照樣靠那筆 v2 紀錄判已對照;
    把主線上的舊紀錄複製改名成新檔名(檔名不在分岔點的樹裡)時,不算分支自己的紀錄(紀錄內容的範圍終點是分岔點的祖先)。
    翻紅釘:分岔點把被推的本機 main 當主線 → ①紅;拿掉「範圍終點不是分岔點的祖先」→ ③紅。"""
    print("t_reread_fp_ff_main_uses_branch_record")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rfp-"))
    root, base = _rfp_repo()
    _rfp_line(root, "src/a.py", 15, "a15 = 150")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "feat")
    _rfp_record(root, f"{base}..HEAD", tmp)
    _nh_git(root, "checkout", "-q", "main")
    _nh_git(root, "merge", "-q", "--ff-only", "feat")
    rc, o, ev = _rfp_check(root, f"{base}..HEAD", *_rfp_push("main"))
    check("①本機快轉進 main 後推 main → 分岔點是遠端主線,靠分支記的 v2 紀錄判已對照",
          "都對照過" in o and _rfp_ev(ev).get("covered_by") == {"v1": 0, "v2": 1}, f"{o[-600:]}\n{_rfp_ev(ev)}")
    _nh_git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
    _rfp_line(root, "src/a.py", 15, "a15 = 15")
    _nh_commit(root, "main 把 a15 改回去")
    _nh_git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
    _nh_git(root, "checkout", "-q", "-b", "feat2")
    _rfp_line(root, "src/a.py", 15, "a15 = 150")
    _rr_touch(root, _rr_note("A"), "feat2 追加")
    d = root / "governance" / "reread-verdicts"
    olds = sorted(d.glob("*.json"))
    for p in olds:
        (d / (p.name[:17] + "20991231T000000Z-" + "f" * 32 + ".json")).write_bytes(p.read_bytes())
    _nh_commit(root, "feat2 同樣的改動、複製主線上的舊紀錄改名")
    names = _nh_git(root, "ls-tree", "--name-only", "HEAD", "--", "governance/reread-verdicts/").stdout.split()
    check("②前置:複製改名的紀錄已提交、檔名不在主線的樹裡", olds and len(names) == 2 * len(olds), str(names))
    rc, o, ev = _rfp_check(root, f"{_RFP_ZERO}..HEAD", *_rfp_push("feat2"))
    check("③把主線上的舊紀錄複製改名 → 不算分支自己的紀錄、照列", "Systems/A.md" in o and "還沒對照" in o, o[-600:])
