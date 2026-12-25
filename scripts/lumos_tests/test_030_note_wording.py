# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_030_note_wording:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 教訓適用範圍提醒(Projects/教訓適用範圍與符號改動回頭_計劃)──────────────────────────
_LS_HEAD = "提醒:這次提交新寫的教訓有"
_LS_BARE = "PITFALL:推送前漏跑 [出處:2026-12-21 事故] [根因:掛鉤沒裝] [test:t_x]"


def _ls_run(summary="KEY:x", body="", cfg=None):
    root = _ns_repo(cfg=cfg)
    _ns_note(root, summary=summary, body=body)
    _ns_stage(root)
    rc, out = _ns(root)
    return root, rc, out


def t_lesson_scope_hint_pitfall():
    """[S1] 新寫的摘要 PITFALL 沒寫適用(觸發/applies)也沒寫不適用 → 提交前提醒兩樣都補,提交照樣成功;都寫了就不提醒。
    翻紅釘:collect 沒接進 _note_shape_eval → ①紅;不認 [不適用:] 這個鍵(不在 _SLOT_KEYS)→ ②紅。"""
    _root, rc, out = _ls_run(summary="KEY:x\n" + _LS_BARE)
    check("①缺兩樣:提醒含「什麼情況適用」與「什麼情況不適用」", _LS_HEAD in out and "什麼情況適用" in out
          and "什麼情況不適用" in out, out[-800:])
    check("①只提醒:rc0", rc == 0, out[-400:])
    _root, rc, out = _ls_run(summary="KEY:x\n" + _LS_BARE + " [觸發:改名時] [不適用:只改文件]")
    check("②都寫了:沒有教訓提醒", _LS_HEAD not in out and rc == 0, out[-600:])
    _root, rc, out = _ls_run(summary="KEY:x\nPITFALL:")
    check("③冒號後空的骨架行不唸", _LS_HEAD not in out, out[-600:])
    _root, rc, out = _ls_run(summary="KEY:x\nPITFALL:舊寫法沒有新文法鍵")
    check("④舊寫法 PITFALL 也照判", _LS_HEAD in out and "什麼情況不適用" in out, out[-600:])
    print("  ✓ t_lesson_scope_hint_pitfall")


def t_lesson_scope_hint_isolated():
    """[S2] 寫了 [applies:] 只缺不適用;正文、舊行不看;lesson_hints=off 不出、前綴提醒照出、doctor 講一句;
    這組丟例外只印一句、前綴提醒照常;有提醒時記一筆 hinted(check=lesson-hints、帶路徑:行號)。
    翻紅釘:applies 不算適用 → ①紅;正文也看 → ②紅;prepare 不看 off → ④紅;拿掉例外防護 → 替身直接炸出測試。"""
    m = _load_lumos_inproc()
    _root, rc, out = _ls_run(summary="KEY:x\n" + _LS_BARE + " [applies:scripts/lumos]")
    hint = [x for x in out.split("\n") if x.startswith("      → ")]
    check("①有 applies:只缺不適用", _LS_HEAD in out and any("什麼情況不適用" in x for x in hint)
          and not any("什麼情況適用" in x for x in hint), out[-800:])
    _root, rc, out = _ls_run(body=_LS_BARE)
    check("②寫在正文不看", _LS_HEAD not in out, out[-600:])
    root = _ns_repo()
    _ns_note(root, summary="KEY:x\n" + _LS_BARE)
    _nh_commit(root, "old")
    _ns_note(root, summary="KEY:x\n" + _LS_BARE, body="多一行正文")
    _ns_stage(root)
    rc, out = _ns(root)
    check("③這次沒改的舊行不看", _LS_HEAD not in out, out[-600:])
    root, rc, out = _ls_run(summary="KEY:x\n" + _LS_BARE + "\nRULE:大額退費要人工核可",
                            cfg={"note_shape": {"lesson_hints": "off"}})
    check("④off:不出教訓提醒、前綴提醒照出", _LS_HEAD not in out and _TAG_HEAD in out and rc == 0, out[-800:])
    lines = m._note_shape_doctor_lines(root, root / "docs" / "kg-knowledge", ci=True)
    check("④off 時 doctor 講一句", any("lesson_hints=off" in x for x in lines), str(lines))
    root, rc, out = _ls_run(summary="KEY:x\n" + _LS_BARE, cfg={"note_shape": {"lesson_hints": "block"}})
    check("⑤看不懂的值照 warn 並講一句", _LS_HEAD in out and "note_shape.lesson_hints" in out and "看不懂" in out, out[-800:])
    root, rc, out = _ls_run(summary="KEY:x\n" + _LS_BARE + "\n" + _LS_BARE.replace("漏跑", "漏裝"))
    ev = [e for e in _neg_events(root, "hinted") if e.get("check") == "lesson-hints"]
    check("⑥記一筆 hinted(兩行、一篇、帶路徑:行號)", len(ev) == 1 and ev[0].get("lines") == 2 and ev[0].get("notes") == 1
          and len(ev[0].get("at") or []) == 2 and all(":" in a for a in ev[0]["at"]), str(ev))

    def _boom(*a, **k):
        raise RuntimeError("boom")
    for label, name in (("判定", "_ns_lesson_line_hint"), ("讀設定", "_note_shape_lesson_hints_parse")):
        root = _ns_repo()
        _ns_note(root, summary="KEY:x\n" + _LS_BARE + "\nRULE:大額退費要人工核可")
        _ns_stage(root)
        rc, out = _neg_inproc(root, **{name: _boom})
        check(f"⑦{label}丟例外:只印沒跑完、rc0、前綴提醒照常", rc == 0 and "教訓適用範圍提醒這次沒跑完(RuntimeError)" in out
              and _LS_HEAD not in out and _TAG_HEAD in out, out[-800:])
    print("  ✓ t_lesson_scope_hint_isolated")


def t_lesson_scope_action_needs_real_bug():
    """[S3] 教的是改測試、改預期值、略過的摘要 PITFALL/RULE,[不適用:] 沒寫真 bug → 提醒要點名「測試抓到真 bug」;
    WHY 不看;同一小句前面有禁止詞的不算(單字「別」不算禁止詞)。
    翻紅釘:不看 [修法:] → ①紅;不看 [不適用:] 的真 bug 字樣 → ②紅;禁止詞不看 → ④紅;收單字「別」→ ③紅。"""
    tail = " [觸發:規格改了] [不適用:只改文件] [test:t_x]"
    _r, rc, out = _ls_run(summary="KEY:x\nPITFALL:預期值過時 [出處:a] [根因:b] [修法:改預期值]" + tail)
    check("①修法改預期值:要點名真 bug", "測試抓到真 bug" in out and rc == 0, out[-800:])
    _r, rc, out = _ls_run(summary="KEY:x\nPITFALL:預期值過時 [出處:a] [根因:b] [修法:改預期值] [觸發:規格改了]"
                          " [不適用:測試抓到真 bug] [test:t_x]")
    check("②不適用寫了真 bug:不點名", "測試抓到真 bug" not in out and _LS_HEAD not in out, out[-800:])
    _r, rc, out = _ls_run(summary="KEY:x\nPITFALL:特別是改預期值之前要先確認 [出處:a] [根因:b]" + tail)
    check("③「特別」的別不算禁止詞", "測試抓到真 bug" in out, out[-800:])
    _r, rc, out = _ls_run(summary="KEY:x\nPITFALL:禁止在這種情況下改測試 [出處:a] [根因:b]" + tail)
    check("④同一小句前面有禁止詞:不點名", "測試抓到真 bug" not in out, out[-800:])
    _r, rc, out = _ls_run(summary="KEY:x\nWHY:決定改預期值 [出處:a] [因:b]\n"
                          "RULE:不准改預期值 [依據:人] [since:2026-12-21] [retire:人裁] [until:2027-01-01]")
    check("⑤WHY 不看、RULE 寫成不准不點名", "測試抓到真 bug" not in out, out[-800:])
    _r, rc, out = _ls_run(summary="KEY:x\nRULE:規格改了就更新快照 [依據:人] [since:2026-12-21] [retire:人裁] [until:2027-01-01]")
    check("⑥RULE 教更新快照:點名", "測試抓到真 bug" in out, out[-800:])
    m = _load_lumos_inproc()
    for text, want in (("改這支斷言", True), ("加 xfail 先過", True), ("先 skip 掉", True), ("skipping 不算", False),
                       ("@Ignore 那支", True), ("測試改名", True), ("不要刪掉失敗的測試", False),
                       ("改名後,不要改測試", False), ("不要碰,改測試就好", True), ("類別改名", False)):
        check(f"⑦字表:{text}→{want}", bool(m._lesson_action_hit(text)) is want, text)
    for text, want in (("測試抓到真 bug", True), ("真的BUG", True), ("真錯", True), ("真的錯", True), ("真缺陷", True),
                       ("真 的 bug", True), ("bug", False), ("真的很錯亂", False)):
        check(f"⑧真 bug 字樣:{text}→{want}", bool(m._lesson_has_real_bug(text)) is want, text)
    print("  ✓ t_lesson_scope_action_needs_real_bug")


def _lesson_copy_segments(src):
    """一支檔的原始碼 → {名稱: 原始碼段};取模組最上層的 _LESSON_LEXICON 指派與兩支比對函式(t_lesson_lexicon_copies_agree 用)。"""
    import ast as _ast
    want = ("_LESSON_LEXICON", "_lesson_action_hit", "_lesson_has_real_bug")
    out = {}
    for n in _ast.parse(src).body:
        nm = (n.name if isinstance(n, _ast.FunctionDef) else
              n.targets[0].id if isinstance(n, _ast.Assign) and len(n.targets) == 1
              and isinstance(n.targets[0], _ast.Name) else None)
        if nm in want:
            out.setdefault(nm, []).append(_ast.get_source_segment(src, n))
    return out


def t_lesson_lexicon_copies_agree():
    """[S5] 主程式與記憶清掃那支掛鉤各有一份動作字表與兩支比對函式,用語法樹取原始碼逐字比對;任何一個字不同就紅。
    翻紅釘:清掃那份「放寬」改成「放松」→ ②紅(測試裡直接對改過的原始碼再比一次)。"""
    base = Path(GRAPHCTL).resolve().parent
    hook = base / "hooks" / "claude" / "memory-sweep.py"
    if not hook.is_file():
        raise _SrcOnly("不在來源 repo(沒有 hook 檔),這段沒驗到")
    main_seg = _lesson_copy_segments((base / "lumos").read_text(encoding="utf-8"))
    hook_src = hook.read_text(encoding="utf-8")
    hook_seg = _lesson_copy_segments(hook_src)
    for nm in ("_LESSON_LEXICON", "_lesson_action_hit", "_lesson_has_real_bug"):
        check(f"①{nm}:兩邊各恰好一份、逐字相同", len(main_seg.get(nm, [])) == 1 and main_seg.get(nm) == hook_seg.get(nm),
              f"{len(main_seg.get(nm, []))}/{len(hook_seg.get(nm, []))}")
    check("②改一個字就對不上", _lesson_copy_segments(hook_src.replace('"放寬"', '"放松"', 1))["_LESSON_LEXICON"]
          != main_seg.get("_LESSON_LEXICON"), "")
    print("  ✓ t_lesson_lexicon_copies_agree")


def t_memory_sweep_lesson_scope():
    """[S4] 開場清掃點名「type 是 feedback、正文教改測試或略過、沒寫真 bug」的記憶,框外附補不適用的下一步;
    project、寫了真 bug、沒開頭欄位、文字區塊裡的假 type、node_type 不點名;metadata 底下的 type 與帶引號註解的 type 照認;
    沒有圖譜照跑;最多點名 10 篇;出錯記 broken、時間到喊不完整。
    翻紅釘:type 改成整段搜字 → ⑤⑥紅;沒接進 main → ①紅;Tally.changed 不看 lesson → ①(安靜模式不出聲)紅。"""
    import json as _j, subprocess as _sp, tempfile as _tf, time as _t, importlib.util as _iu
    hook = Path(GRAPHCTL).resolve().parent / "hooks" / "claude" / "memory-sweep.py"
    if not hook.is_file():
        raise _SrcOnly("不在來源 repo(沒有 hook 檔),這段沒驗到")
    body = "\n改字要同步改斷言。\n"
    fm = lambda head: "---\nname: x\ndescription: y\n" + head + "---\n"
    d = Path(_tf.mkdtemp(prefix="gctl-ms-lesson-"))
    files = {
        "ls-fb.md": fm("type: feedback\n") + body,
        "ls-proj.md": fm("type: project\n") + body,
        "ls-fb-ok.md": fm("type: feedback\n") + body + "不適用:測試抓到真 bug\n",
        "ls-nofm.md": "type: feedback\n" + body,
        "ls-pipe.md": "---\nname: x\ndescription: |-\n  type: feedback\ntype: project\n---\n" + body,
        "ls-fold.md": "---\nname: x\ndescription: >\n  type: feedback\ntype: project\n---\n" + body,
        "ls-meta.md": "---\nname: x\nmetadata:\n  type: feedback\n---\n" + body,
        "ls-quote.md": fm('type: "feedback"  # 回饋\n') + body,
        "ls-node.md": fm("node_type: feedback\n") + body,
    }
    for n, t in files.items():
        (d / n).write_text(t, encoding="utf-8")
    cwd = Path(_tf.mkdtemp(prefix="gctl-ms-nograph-"))
    r = _sp.run([sys.executable, str(hook), "--dir", str(d), "--quiet"], capture_output=True, text=True, timeout=60, cwd=str(cwd))
    out = r.stdout
    ctx = _j.loads(out)["hookSpecificOutput"]["additionalContext"] if out.strip() else ""
    check("①安靜模式出聲、點名 feedback 那篇(沒有圖譜照跑)", "ls-fb.md" in ctx, out[-600:])
    after = ctx.split("參考資料結束", 1)[-1] if "參考資料結束" in ctx else ""
    check("②框外有補不適用的下一步", "不適用:測試抓到真 bug" in after, ctx[-600:])
    for n, why in (("ls-proj.md", "type 是 project"), ("ls-fb-ok.md", "寫了真 bug"), ("ls-nofm.md", "沒有開頭欄位"),
                   ("ls-pipe.md", "|- 區塊裡的假 type"), ("ls-fold.md", "> 區塊裡的假 type"), ("ls-node.md", "node_type")):
        check(f"③不點名:{why}", n not in ctx, ctx[-600:])
    check("④metadata 底下的 type 照認", "ls-meta.md" in ctx, ctx[-600:])
    check("④帶引號與註解的 type 照認", "ls-quote.md" in ctx, ctx[-600:])
    d2 = Path(_tf.mkdtemp(prefix="gctl-ms-lesson-"))
    for i in range(12):
        (d2 / f"many-{i:02d}.md").write_text(fm("type: feedback\n") + body, encoding="utf-8")
    r2 = _sp.run([sys.executable, str(hook), "--dir", str(d2)], capture_output=True, text=True, timeout=60, cwd=str(cwd))
    check("⑤最多點名 10 篇、講還有 2 篇", sum(f"many-{i:02d}.md" in r2.stdout for i in range(12)) == 10
          and "還有 2 篇" in r2.stdout, r2.stdout[-600:])
    spec = _iu.spec_from_file_location("ms_lesson", hook)
    ms = _iu.module_from_spec(spec); spec.loader.exec_module(ms)
    tl = ms.Tally()
    rows = [(d / "ls-fb.md", files["ls-fb.md"])]
    ms.lesson_scope(rows, tl, _t.monotonic() - 1)
    check("⑥時間到:喊不完整", any("教訓適用範圍" in x for x in tl.flood), str(tl.flood))
    orig = ms._lesson_action_hit
    ms._lesson_action_hit = lambda *_a: (_ for _ in ()).throw(RuntimeError("boom"))
    try:
        tl = ms.Tally()
        ms.lesson_scope(rows, tl, None)
    finally:
        ms._lesson_action_hit = orig
    check("⑦出錯:記 broken、印一句、不拋出", tl.broken == 1 and any("教訓適用範圍這段出錯(RuntimeError)" in x for x in tl.lines),
          str(tl.lines))
    tl = ms.Tally()
    ms.lesson_scope(rows, tl, None)
    check("⑧Tally.changed 看得到", tl.lesson == 1 and tl.changed, str(tl.lines))
    print("  ✓ t_memory_sweep_lesson_scope")


# ── 新寫句子的數量與位置提醒(Projects/新寫句子的數量與位置提醒_計劃)──────────────────────────
_WD_HEAD = "提醒:這次提交新寫的句子有"


def _wd_repo(cfg=None):
    """數量提醒的測試專案:_ns_repo 加兩支 Python 檔(KINDS 三個成員、ONE 一個、DUP 兩支檔都有)。"""
    root = _ns_repo(cfg=cfg)
    _nh_file(root, "src/kinds.py", 'KINDS = ("a", "b", "c")\nONE = ("a",)\nDUP = ("x", "y")\n')
    _nh_file(root, "src/other.py", 'DUP = ["p", "q"]\n')
    _nh_commit(root, "kinds")
    return root


def _wd_hint_lines(out, tag):
    return [x for x in out.split("\n") if x.startswith("  ") and f"[{tag}]" in x]


def t_note_wording_count_hint():
    """[S1] 新寫的句子點名 `名稱`、寫了等於成員數的數量、沒掛標記 → 提交時提醒並印好要貼的標記,回傳碼不變。
    翻紅釘:數量規則不接進 _note_shape_eval → ①紅;中文數字不認 → ①紅;摘要行不看 → ③紅。"""
    root = _wd_repo()
    _ns_note(root, body="外掛清單 `KINDS` 有三種,各自獨立")
    _ns_stage(root)
    rc, out = _ns(root)
    check("①中文數字:提醒並印出要貼的標記", _WD_HEAD in out and "[count:src/kinds.py::KINDS=3]" in out
          and len(_wd_hint_lines(out, "數量")) == 1, out[-800:])
    check("①只提醒:rc0", rc == 0, out[-300:])
    root = _wd_repo()
    _ns_note(root, body="`src/kinds.py::KINDS` 共 3 個")
    _ns_stage(root)
    rc, out = _ns(root)
    check("②帶路徑、阿拉伯數字", "[count:src/kinds.py::KINDS=3]" in out and rc == 0, out[-800:])
    root = _wd_repo()
    _ns_note(root, body="`KINDS` 有3種")
    _ns_stage(root)
    rc, out = _ns(root)
    check("②數字緊貼中文字照算", "[count:src/kinds.py::KINDS=3]" in out, out[-800:])
    root = _wd_repo()
    _ns_note(root, summary="KEY:x\nWHY:`KINDS` 有 3 種 [出處:a] [因:b]")
    _ns_stage(root)
    rc, out = _ns(root)
    check("③摘要行也看", "[count:src/kinds.py::KINDS=3]" in out, out[-800:])
    print("  ✓ t_note_wording_count_hint")


def t_note_wording_count_quiet():
    """[S2] 數字不等於成員數、成員數小於 2、已有標記、名稱零支或兩支檔數得出、數字在行內程式碼或方括號欄位裡、
    前面是「第」、阿拉伯數字緊貼英數字或 _ . / : -(v3、r1-3,同 drift fix 認的邊界)、不同段、圍欄、REVISIT 行、在引號裡 → 數量提醒都不出。翻紅釘:拿掉任一道排除 → 對應那行冒出來。"""
    root = _wd_repo()
    cases = {
        "B": "`KINDS` 有兩種",
        "C": "`ONE` 有一種",
        "D": "`KINDS` 有三種 [count:src/kinds.py::KINDS=3]",
        "E": "`DUP` 有兩種",
        "F": "`NOPE` 有三種",
        "G": "看 `KINDS` 的 `3 種`",
        "H": "`KINDS` 見 [出處:三種]",
        "I": "`KINDS` 的第 3 種",
        "J": "`KINDS` 是清單,裡面有三種",
        "K": "```\n`KINDS` 有三種\n```",
        "L": "REVISIT:2026-12-01 `KINDS` 有三種時再看",
        "M": "例如寫「`KINDS` 有三種」這種句子",
        "N": "`KINDS` 見 v3 種寫法",
        "O": "`KINDS` 見 r1-3 種",
        "P": "`KINDS` 見 a/3 種",
        "Q": "`KINDS` 見 x:3 種",
    }
    for name, body in cases.items():
        _nh_node(root, name, body=body)
    _nh_node(root, "Z", body="對照組:`KINDS` 有三種")      # 同一次提交放一句該提醒的,功能整個沒跑時這支測試也會紅
    _ns_stage(root)
    _rc, out = _ns(root)
    hits = _wd_hint_lines(out, "數量")
    check("只有對照組那一句提醒,其餘全部不提醒", len(hits) == 1 and "Systems/Z.md" in hits[0], "\n".join(hits) or out[-600:])
    print("  ✓ t_note_wording_count_quiet")


def t_note_wording_position_hint():
    """[S3] 新寫的更正括號(左括號後緊接更正類字眼加冒號,可隔一個短前綴)裡用「第 N 項/最後一個/倒數第 N」指位置 → 提醒;
    括號沒有更正標記、只是提到「修正」、位置在括號外、「第 2 輪」這類時間序、整個括號在引號裡 → 不出。
    翻紅釘:不限更正括號或只看含字眼 → ②紅;漏「最後一」或「倒數第」或短前綴 → ①紅。"""
    root = _wd_repo()
    _ns_note(root, body="\n".join([
        "說明甲(更正:原稿第 3 項其實是取消通知)",
        "說明乙（訂正：最後一個是 b）",
        "說明丙(更正:倒數第二 是 x)",
        "說明丁(補充:第 3 項)",
        "說明戊第 3 項(更正:見別篇)",
        "說明己(更正:第 2 輪代碼審抓到)",
        "說明庚(修正關卡第 3 項也用)",
        "說明辛(r1 更正：原稿第 4 項其實是 y)",
        "說明壬寫「(更正:第 3 項其實是…)」這種括號",
    ]))
    _ns_stage(root)
    rc, out = _ns(root)
    hits = _wd_hint_lines(out, "位置")
    check("①三種寫法、帶短前綴的更正各提醒一次", len(hits) == 4
          and all(any(k in h for h in hits) for k in ("說明甲", "說明乙", "說明丙", "說明辛")),
          "\n".join(hits) or out[-800:])
    check("②沒有更正標記、位置在括號外、時間序、括號裡只是提到「修正」都不出",
          not any(k in h for h in hits for k in ("說明丁", "說明戊", "說明己", "說明庚", "說明壬")),
          "\n".join(hits))
    check("③只提醒:rc0", rc == 0, out[-300:])
    print("  ✓ t_note_wording_position_hint")


def t_note_wording_paren_any_depth():
    """[S3] 更正括號在任何一層都認:包在別的括號裡、前面有沒收尾的左括號、全形巢狀,都照樣提醒;
    非更正括號裡的位置寫法照舊不出。翻紅釘:只看最外層 → ①②紅。"""
    root = _wd_repo()
    _ns_note(root, body="\n".join([
        "說明甲(見別篇(更正:第 3 項其實是 c))",
        "說明乙 :-( 然後 (更正:第 3 項是 c)",
        "說明丙（見（訂正：最後一個是 b））",
        "說明丁(見別篇(補充:第 3 項))",
    ]))
    _ns_stage(root)
    _rc, out = _ns(root)
    hits = _wd_hint_lines(out, "位置")
    check("①包在別的括號裡、全形巢狀:照樣提醒", any("說明甲" in h for h in hits) and any("說明丙" in h for h in hits),
          "\n".join(hits) or out[-800:])
    check("②前面有沒收尾的左括號:照樣提醒", any("說明乙" in h for h in hits), "\n".join(hits) or out[-800:])
    check("③內層不是更正括號:不出", not any("說明丁" in h for h in hits), "\n".join(hits))
    print("  ✓ t_note_wording_paren_any_depth")


def t_note_wording_def_shapes():
    """[S1][S2] 定義那一段的判定跟數量標記一致:連鎖指派照數;字串裡(三引號、t-string)頂格的假定義不算、另一支檔的真定義照認;
    定義含無效跳脫時不漏出 Python 警告。翻紅釘:另寫一份只認單一目標的判定 → ①紅;不排除字串裡的行 → ②⑤⑥紅;不關警告 → ③紅。"""
    root = _ns_repo()
    _nh_file(root, "src/shapes.py", 'CHAIN = ALIAS = ("a", "b", "c")\n'
             'FAKE_SRC = """\nFAKE = ["p", "q", "r"]\n"""\n'
             'ESC = ("\\d+", "\\w+", "\\s+")\n')
    _nh_commit(root, "shapes")
    _ns_note(root, body="`CHAIN` 有三種\n`FAKE` 有三種\n`ESC` 有三種")
    _ns_stage(root)
    _rc, out = _ns(root)
    check("①連鎖指派照數(drift scan 也數得到)", "[count:src/shapes.py::CHAIN=3]" in out, out[-800:])
    check("②字串裡頂格的假定義不算", "::FAKE=" not in out, out[-800:])
    check("③無效跳脫:照樣提醒、不漏出 SyntaxWarning", "[count:src/shapes.py::ESC=3]" in out and "SyntaxWarning" not in out,
          out[-800:])
    m = _load_lumos_inproc()
    src = (root / "src" / "shapes.py").read_text(encoding="utf-8")
    check("④跟數量標記的數法一致", m._count_eval(src, "CHAIN")[0] == 3 and m._count_eval(src, "FAKE")[0] is None, "")
    # ⑤⑥ 字串裡的假定義跟真定義分在兩支檔:只認真的那支;t-string(3.14)裡的也是字串(代碼審 r2 正確性席)
    root = _ns_repo()
    _nh_file(root, "src/tfake.py", 'S = t"""\nTSTR = ("p", "q", "r") {x}\n"""\nX = 1\n')
    _nh_file(root, "src/treal.py", 'TSTR = ("a", "b", "c")\n')
    _nh_file(root, "src/sfake.py", 'S = """\nPLAIN = ["p", "q", "r"]\n"""\n')
    _nh_file(root, "src/sreal.py", 'PLAIN = ["a", "b", "c"]\n')
    _nh_commit(root, "split")
    _ns_note(root, body="`TSTR` 有三種\n`PLAIN` 有三種")
    _ns_stage(root)
    _rc, out = _ns(root)
    check("⑤t-string 裡的假定義不算,指到真的那支", "[count:src/treal.py::TSTR=3]" in out and "tfake.py::" not in out,
          out[-800:])
    check("⑥一般三引號字串裡的假定義不算,指到真的那支", "[count:src/sreal.py::PLAIN=3]" in out and "sfake.py::" not in out,
          out[-800:])
    print("  ✓ t_note_wording_def_shapes")


def t_note_wording_tail_append():
    """[S4] 舊行原封不動、只在句尾補括號:兩種提醒都只看補上的那段。
    翻紅釘:不傳 pairs(整行看)→ ①紅。"""
    root = _wd_repo()
    _ns_note(root, body="\n".join([
        "`KINDS` 有三種,這是寫好很久的舊句",
        "原稿說明寫在這裡(更正:第 3 項是 c)",
        "清單說明寫在這裡很久了",
        "`KINDS` 舊句說明寫在這裡",
    ]))
    _nh_commit(root, "old")
    _ns_note(root, body="\n".join([
        "`KINDS` 有三種,這是寫好很久的舊句(更正:見新說明)",
        "原稿說明寫在這裡(更正:第 3 項是 c)(補記)",
        "清單說明寫在這裡很久了(更正:第 3 項是 c)",
        "`KINDS` 舊句說明寫在這裡(更正:`KINDS` 現在有三種)",
    ]))
    _ns_stage(root)
    _rc, out = _ns(root)
    cnt, pos = _wd_hint_lines(out, "數量"), _wd_hint_lines(out, "位置")
    check("①舊行原有的數量句、位置括號不算", not any("寫好很久" in h for h in cnt)
          and not any("原稿說明" in h for h in pos), "\n".join(cnt + pos))
    check("②補上的括號裡有位置寫法就提醒", any("清單說明" in h for h in pos), "\n".join(pos) or out[-800:])
    check("③補上的括號裡有數量句就提醒", any("舊句說明" in h for h in cnt), "\n".join(cnt) or out[-800:])
    print("  ✓ t_note_wording_tail_append")


def t_note_wording_switch():
    """[S5] note_shape.wording=off 不出、doctor 講一句;看不懂的值照 warn 並講一句;推送時(--diff)不出。
    翻紅釘:prepare 不看 off → ①紅;doctor 沒接 → ②紅;--diff 也給容器 → ④紅。"""
    m = _load_lumos_inproc()
    root = _wd_repo(cfg={"note_shape": {"wording": "off"}})
    _ns_note(root, body="`KINDS` 有三種")
    _ns_stage(root)
    rc, out = _ns(root)
    check("①off:不出提醒", _WD_HEAD not in out and rc == 0, out[-400:])
    lines = m._note_shape_doctor_lines(root, root / "docs" / "kg-knowledge", ci=True)
    check("②off 時 doctor 講一句", any("wording=off" in x for x in lines), str(lines))
    root = _wd_repo(cfg={"note_shape": {"wording": "block"}})
    _ns_note(root, body="`KINDS` 有三種")
    _ns_stage(root)
    rc, out = _ns(root)
    check("③看不懂的值照 warn 並講一句", _WD_HEAD in out and "note_shape.wording" in out and "看不懂" in out and rc == 0,
          out[-600:])
    lines = m._note_shape_doctor_lines(root, root / "docs" / "kg-knowledge", ci=True)
    check("③看不懂的值 doctor 也講一句", any("note_shape.wording" in x for x in lines), str(lines))
    root = _wd_repo()
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _ns_note(root, body="`KINDS` 有三種")
    _nh_commit(root, "count")
    tip = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    rc, out = _neg_inproc(root, staged=False, diff_range=f"{base}..{tip}")
    check("④--diff:不出、不記", _WD_HEAD not in out and not [e for e in _neg_events(root, "hinted")
                                                             if e.get("check") == "wording"], out[-400:])
    print("  ✓ t_note_wording_switch")


def t_note_wording_isolated():
    """[S6] 這組提醒任一步丟例外只印一句沒跑完,回傳碼、否定現況句提醒、筆記前綴提醒照常;有提醒時記一筆 hinted 帳。
    翻紅釘:拿掉 _ns_wording_collect 的例外防護 → 替身直接炸出測試;不記帳 → ①紅。"""
    root = _wd_repo()
    _ns_note(root, body="`KINDS` 有三種\n說明(更正:第 3 項是 c)")
    _ns_stage(root)
    rc, out = _ns(root)
    ev = [e for e in _neg_events(root, "hinted") if e.get("check") == "wording"]
    check("①記一筆 hinted(check=wording、兩種規則、兩行、一篇)", len(ev) == 1 and ev[0].get("rules") == ["count", "position"]
          and ev[0].get("lines") == 2 and ev[0].get("notes") == 1, str(ev))

    def _boom(*a, **k):
        raise RuntimeError("boom")
    for label, name in (("判定", "_ns_wording_hints"), ("讀設定", "_note_shape_wording_parse")):
        for with_viol, want_rc in ((False, 0), (True, 1)):
            root = _wd_repo()
            _ns_note(root, summary="KEY:x\nRULE:大額退費要人工核可",
                     body=("新寫 `src/a.py:5`\n" if with_viol else "") + "前端頁面還沒做\n`KINDS` 有三種")
            _ns_stage(root)
            rc, out = _neg_inproc(root, **{name: _boom})
            check(f"{label}丟例外({'有' if with_viol else '沒有'}違規):只印沒跑完、rc{want_rc}、另兩組提醒照常",
                  rc == want_rc and "新寫句子寫法提醒這次沒跑完(RuntimeError)" in out and _WD_HEAD not in out
                  and _NEG_HEAD in out and _TAG_HEAD in out, out[-800:])
    print("  ✓ t_note_wording_isolated")


def t_note_wording_binding_hint():
    """[S1] 新寫的一行綁兩支以上不同的測試(一個 [test:] 寫多支,或多個 [test:] 各一支)→ 提交時提醒拆成一支一行,
    印出名稱;正文、摘要、計劃條款都看;回傳碼不變。翻紅釘:綁定規則不接 → ①紅;只看第一個 [test:] → ②紅。"""
    root = _wd_repo()
    _ns_note(root, body="甲句守好幾件事 [test:t_alpha,t_beta,t_gamma]\n乙句 [test:t_one] 另一半 [test:t_two]")
    _ns_stage(root)
    rc, out = _ns(root)
    hits = _wd_hint_lines(out, "綁定")
    check("①一個 [test:] 寫三支:提醒並列出名稱", any("甲句" in h for h in hits) and "t_alpha、t_beta、t_gamma" in out,
          "\n".join(hits) or out[-800:])
    check("②兩個 [test:] 各一支也算", any("乙句" in h for h in hits), "\n".join(hits) or out[-800:])
    check("③只提醒:rc0", rc == 0, out[-300:])
    root = _wd_repo()
    _ns_note(root, summary="KEY:x\nWHY:摘要句 [出處:a] [因:b] [test:t_a,t_b]")
    _nh_node(root, "P", typ="project", folder="Projects", body="## 驗收條款\n\n- [S1] 當甲 應 乙 [test:t_c,t_d]")
    _ns_stage(root)
    _rc, out = _ns(root)
    hits = _wd_hint_lines(out, "綁定")
    check("④摘要行與計劃條款也看", any("摘要句" in h for h in hits) and any("Projects/P.md" in h for h in hits),
          "\n".join(hits) or out[-800:])
    # ⑤–⑨ 代碼審 r1:名稱照 note-shape 與 S20 的切法從原文取(大小寫、全形冒號、反引號名稱);名稱多時只列前幾支;
    # 同一行數量先命中時綁定照樣提醒
    root = _wd_repo()
    _ns_note(root, body="\n".join([
        "丙句 [Test:t_c1,t_c2]",
        "丁句 [test：t_d1,t_d2]",
        "戊句 [test:`k a`,`k b`]",
        "己句 [test:" + ",".join(f"t_m{i}" for i in range(12)) + "]",
        "庚句 `KINDS` 有三種 [test:t_g1,t_g2]",
        "辛句 [test:t_h1,「x」,t_h2]",
    ]))
    _ns_stage(root)
    _rc, out = _ns(root)
    hits = _wd_hint_lines(out, "綁定")
    check("⑤大小寫與全形冒號的寫法也認", any("丙句" in h for h in hits) and any("丁句" in h for h in hits),
          "\n".join(hits) or out[-800:])
    check("⑥反引號包住的名稱照原樣印出", "k a、k b" in out and "\x00" not in out, out[-800:])
    check("⑦名稱多時只列前幾支並講總數(照檔內既有的「等 N 支」)", "等 12 支" in out and "t_m11" not in out, out[-800:])
    check("⑨綁定裡夾著引號:引號那段不算一支、不印出看不見的字", "這行綁了 2 支(t_h1、t_h2)" in out and "\x00" not in out,
          out[-800:])
    check("⑧同一行數量先命中,綁定照樣提醒", any("庚句" in h for h in hits) and any("庚句" in h for h in _wd_hint_lines(out, "數量")),
          out[-1200:])
    print("  ✓ t_note_wording_binding_hint")


def t_note_wording_binding_quiet():
    """[S2] 一行一支、同一支寫兩次、只有 [test-gone:]、寫在行內程式碼或引號裡、圍欄、REVISIT 行、舊行尾補不含綁定的括號
    → 不出綁定提醒;同一次提交放一句該提醒的當對照。翻紅釘:不去重 → B 紅;不遮引號 → E 紅;不看句尾補括號 → G 紅。"""
    root = _wd_repo()
    _nh_node(root, "G", body="舊句綁了兩支,寫好很久了 [test:t_g1,t_g2]")
    _nh_commit(root, "old")
    cases = {
        "A": "只綁一支 [test:t_one]",
        "B": "同一支寫兩次 [test:t_one] 又 [test:t_one]",
        "C": "只有消失的 [test-gone:t_x,t_y]",
        "D": "範例寫在程式碼裡 `[test:t_x,t_y]`",
        "E": "範例寫在引號裡「[test:t_x,t_y]」",
        "F": "```\n圍欄裡 [test:t_x,t_y]\n```",
        "H": "REVISIT:2026-12-01 到期再看 [test:t_x,t_y]",
        "I": "反引號包一支、另一支沒包,其實是同一支 [test:`t_one`,t_one]",
        "J": "綁定裡夾著引號只算一支 [test:t_one,「x」]",
    }
    for name, body in cases.items():
        _nh_node(root, name, body=body)
    _nh_node(root, "G", body="舊句綁了兩支,寫好很久了 [test:t_g1,t_g2](更正:見新說明)")
    _nh_node(root, "Z", body="對照組 [test:t_z1,t_z2]")
    _ns_stage(root)
    _rc, out = _ns(root)
    hits = _wd_hint_lines(out, "綁定")
    check("只有對照組那一句提醒,其餘全部不提醒", len(hits) == 1 and "Systems/Z.md" in hits[0], "\n".join(hits) or out[-800:])
    print("  ✓ t_note_wording_binding_quiet")


def t_note_wording_binding_isolated():
    """綁定規則丟例外:只印一句沒跑完、回傳碼與否定現況句、前綴提醒照常(代碼審 r1 正確性席)。
    翻紅釘:綁定規則移到 _ns_wording_collect 的 try 外面 → 替身直接炸出測試。"""
    def _boom(*a, **k):
        raise RuntimeError("boom")
    for with_viol, want_rc in ((False, 0), (True, 1)):
        root = _wd_repo()
        _ns_note(root, summary="KEY:x\nRULE:大額退費要人工核可",
                 body=("新寫 `src/a.py:5`\n" if with_viol else "") + "前端頁面還沒做\n甲句 [test:t_a,t_b]")
        _ns_stage(root)
        rc, out = _neg_inproc(root, _ns_wd_binding_hit=_boom)
        check(f"綁定規則丟例外({'有' if with_viol else '沒有'}違規):只印沒跑完、rc{want_rc}、另兩組提醒照常",
              rc == want_rc and "新寫句子寫法提醒這次沒跑完(RuntimeError)" in out and _WD_HEAD not in out
              and _NEG_HEAD in out and _TAG_HEAD in out, out[-800:])
    print("  ✓ t_note_wording_binding_isolated")


def t_note_wording_binding_ledger():
    """[S3] 有綁定提醒時 hinted 帳的 rules 含 binding;note_shape.wording=off 時不出。翻紅釘:rules 漏 binding → ①紅。"""
    root = _wd_repo()
    _ns_note(root, body="甲句 [test:t_a,t_b]")
    _ns_stage(root)
    _ns(root)
    ev = [e for e in _neg_events(root, "hinted") if e.get("check") == "wording"]
    check("①hinted 帳 rules 含 binding", len(ev) == 1 and ev[0].get("rules") == ["binding"], str(ev))
    root = _wd_repo(cfg={"note_shape": {"wording": "off"}})
    _ns_note(root, body="甲句 [test:t_a,t_b]")
    _ns_stage(root)
    _rc, out = _ns(root)
    check("②off:不出", "[綁定]" not in out, out[-400:])
    print("  ✓ t_note_wording_binding_ledger")


def t_doctor_lists_stale_rules():
    """[S6] doctor 列出有效 RULE 的 [until:] 過期、超過半年沒確認、沒寫 [confirmed:](舊行也列),不計入問題數;
    superseded 的不列。翻紅釘:拿掉 superseded 那道跳過 → ③紅;warn_soft 改成算問題 → ④紅。"""
    rules = ("  RULE:[since:2020-01-01][until:2020-06-30][retire:改用新閘之後撤][confirmed:2026-09-30]甲過期\n"
             "  RULE:[since:2020-01-01][retire:改用新閘之後撤][confirmed:2020-02-01]乙太久沒確認\n"
             "  RULE:[since:2020-01-01][retire:改用新閘之後撤]丙沒寫確認\n"
             "  RULE:[since:2020-01-01][retire:改用新閘之後撤][status:superseded]丁已作廢\n")
    v = mkvault()
    write(v, "Systems/R.md", "type: system\nstatus: doing\nsummary: |-\n" + rules, body="# R\n")
    r = run(v, "doctor")
    seg = r.stdout.split("[S16]")[1].split("\n[")[0] if "[S16]" in r.stdout else ""
    check("①列出過期、太久沒確認、沒寫確認", "甲過期" in seg or "已過期" in seg, seg)
    r_all = run(v, "doctor", "--verbose")
    seg = r_all.stdout.split("[S16]")[1].split("\n[")[0] if "[S16]" in r_all.stdout else ""
    check("②三條都在(verbose 全列)", all(x in seg for x in ("已過期", "天沒確認", "沒寫 [confirmed:]")), seg)
    check("③superseded 的不列", "丁已作廢" not in seg, seg)
    v2 = mkvault()
    write(v2, "Systems/R.md", "type: system\nstatus: doing\nsummary: |-\n  WHY:x [出處:a] [因:b]\n", body="# R\n")
    r2 = run(v2, "doctor")
    check("④不計入問題數(rc 跟沒有這些 RULE 時一樣)", r.returncode == r2.returncode, f"{r.returncode} vs {r2.returncode}")
    # ⑤落治理帳、閘名登記(代碼審 code-筆記格子第0步 r2 正確性席:原本沒有測試釘住)
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    _i = src.index("_KNOWN_GATES = (")
    check("⑤check-s16 有落治理帳、在已知閘名單裡", '"gate": "check-s16"' in src
          and '"check-s16"' in src[_i:src.index(")", _i) + 1], "")
    m = _load_lumos_inproc()
    import datetime as _dt
    f = m.parse_rule_fields("[since:2020-01-01][until:2020-06-30][retire:x][confirmed:2020-02-01]甲")
    check("⑥_rule_stale_keys 判得出到期與太久沒確認", m._rule_stale_keys(f, _dt.date(2026, 10, 1)) == ["until", "confirmed"]
          and m._rule_stale_keys(m.parse_rule_fields("[confirmed:2026-09-30]乙"), _dt.date(2026, 10, 1)) == [], "")
    # ⑦一篇一筆事件:同一篇三條過期 RULE 只記一個節點(代碼審 code-筆記格子第0步 r3 正確性席)
    notes = {"Systems/R.md": m._note_from_text("Systems/R.md", "---\ntype: system\nstatus: doing\nsummary: |-\n" + rules
                                                + "---\n# R\n", 0),
             "Systems/Q.md": m._note_from_text("Systems/Q.md", "---\ntype: system\nstatus: doing\nsummary: |-\n"
                                                "  RULE:[since:2020-01-01][retire:x]戊沒寫確認\n---\n# Q\n", 0)}
    lines, stems = m._doctor_stale_rules(notes, _dt.date(2026, 10, 1))
    check("⑦列出四條(三條在 R、一條在 Q),作廢的不列", len(lines) == 4 and not any("丁" in x for x in lines), str(lines))
    check("⑦記帳的節點一篇一個", stems == ["Q", "R"], str(stems))
    print("  ✓ t_doctor_lists_stale_rules")


_SLOT_HEAD = "筆記格子缺漏"


def _slot_try(summary, root=None, args=("--staged", "--slots"), cfg=None):
    """暫存一篇摘要是 summary 的筆記,跑 note-shape → (rc, 輸出, root)。"""
    root = root or _ns_repo(cfg=cfg)
    _ns_note(root, summary="KEY:x\n" + summary)
    _ns_stage(root)
    rc, out = _ns(root, *args)
    return rc, out, root


def t_slots_why_required():
    """[S1] 新寫的 WHY 缺 [出處:] 或 [因:]、或只有欄位沒有核心一句,提交時擋並印範本;欄位寫在句子前面照樣認得;
    骨架空行不擋。翻紅釘:cmd_note_shape 不把格子違規交給 _note_shape_report → ①紅。"""
    rc, out, _r = _slot_try("WHY:改用逐行判定 [出處:2026-09-01 審查]")
    check("①缺 [因:] 擋下並印範本", rc == 1 and _SLOT_HEAD in out and "[因:]" in out and "範本:WHY:改用逐行判定" in out, out[-700:])
    rc, out, _r = _slot_try("WHY:[出處:a] [因:b]")
    check("②只有欄位沒有核心一句擋下", rc == 1 and "核心一句" in out, out[-500:])
    rc, out, _r = _slot_try("WHY:[出處:2026-09-01 審查][因:整篇判太粗]改用逐行判定")
    check("③欄位寫在句子前面照樣過", rc == 0 and _SLOT_HEAD not in out, out[-500:])
    rc, out, _r = _slot_try("WHY:\nRULE:\nFLOW:\nDEP:")
    check("④骨架空行不擋", rc == 0 and _SLOT_HEAD not in out, out[-500:])
    print("  ✓ t_slots_why_required")


def t_slots_rule_required():
    """[S2] 新寫的 RULE 缺依據/since、retire 不是機器式、人裁沒 until、when-* 值文法錯(含沒帶路徑)、度量越界,提交時擋。
    翻紅釘:_ns_slot_line_problems 改成不呼叫 slot_check → 全紅。"""
    ok = "RULE:要人簽 [依據:人] [since:2026-09-01] [retire:when-file:src/a.py]"
    rc, out, _r = _slot_try(ok)
    check("①寫齊照過", rc == 0 and _SLOT_HEAD not in out, out[-500:])
    for label, line, want in (
            ("缺依據", "RULE:要人簽 [since:2026-09-01] [retire:人裁] [until:2027-01-01]", "[依據:]"),
            ("散文撤除條件", "RULE:要人簽 [依據:人] [since:2026-09-01] [retire:改用新閘之後撤]", "不是機器式"),
            ("人裁沒 until", "RULE:要人簽 [依據:人] [since:2026-09-01] [retire:人裁]", "[until:]"),
            ("符號沒帶路徑", "RULE:要人簽 [依據:人] [since:2026-09-01] [retire:when-symbol:foo]", "帶路徑"),
            ("度量越界", "RULE:要人簽 [依據:人] [since:2026-09-01] [retire:度量 note-shape.blocked < 3 近26週]", "1 到 8")):
        rc, out, _r = _slot_try(line)
        check(f"②{label}:擋下", rc == 1 and want in out, out[-500:])
    print("  ✓ t_slots_rule_required")


def t_slots_pitfall_required():
    """[S3] 新寫的 PITFALL 缺出處、根因或防回歸(三選一),提交時擋。"""
    rc, out, _r = _slot_try("PITFALL:空清單靜默成功 [出處:2026-09-30 事故] [根因:沒判空]")
    check("①三選一都沒有擋下", rc == 1 and "三選一" in out, out[-500:])
    rc, out, _r = _slot_try("PITFALL:空清單靜默成功 [出處:2026-09-30 事故] [根因:沒判空] [防回歸:無 純設定錯]")
    check("②[防回歸:無 理由] 照過", rc == 0 and _SLOT_HEAD not in out, out[-500:])
    print("  ✓ t_slots_pitfall_required")


def t_slots_fact_required():
    """[S4] FACT/FLOW/DEP 缺來源或 confirmed 擋;只放連結的新寫 DEP/FLOW 擋並提示改 SEE;SEE 夾字擋、只有連結與分隔字過。"""
    rc, out, _r = _slot_try("FACT:上限 200 [來源:部署] [recheck:30天]")
    check("①缺 [confirmed:] 擋下", rc == 1 and "[confirmed:]" in out, out[-500:])
    rc, out, _r = _slot_try("DEP:[[Systems/甲]]")
    check("②只放連結的新寫 DEP 擋下並提示 SEE", rc == 1 and "改寫成 SEE" in out, out[-500:])
    rc, out, _r = _slot_try("SEE:[[Systems/甲]]、[[Systems/乙]]")
    check("③SEE 只有連結與分隔字照過", rc == 0, out[-500:])
    rc, out, _r = _slot_try("SEE:Redis 上限 200")
    check("④SEE 夾字擋下", rc == 1, out[-500:])
    print("  ✓ t_slots_fact_required")


def t_slots_superseded_needs_replacement():
    """[S5] 新寫或這次才加上 [status:superseded] 卻沒 [被取代:] 擋;[被取代:d3] 算寫錯;[被取代:無 理由] 過。
    翻紅釘:_ns_slot_line_problems 拿掉「這次才加上作廢」那段 → ②紅(舊行豁免吃掉作廢)。"""
    base = "WHY:改用逐行判定 [出處:2026-09-01 審查] [因:整篇判太粗]"
    root = _ns_repo()
    _ns_note(root, summary="KEY:x\n" + base)
    _nh_commit(root, "old why")
    rc, out, _r = _slot_try(base + " [status:superseded]", root=root)
    check("①舊行這次才加作廢、沒寫 [被取代:]:擋下", rc == 1 and "[被取代:" in out, out[-500:])
    _ns_reset(root)
    rc, out, _r = _slot_try(base + " [status:superseded] [被取代:d3]", root=root)
    check("②[被取代:d3] 算寫錯", rc == 1 and "單寫 d3" in out, out[-500:])
    _ns_reset(root)
    rc, out, _r = _slot_try(base + " [status:superseded] [被取代:無 限制已消失]", root=root)
    check("③[被取代:無 理由] 照過", rc == 0 and _SLOT_HEAD not in out, out[-500:])
    print("  ✓ t_slots_superseded_needs_replacement")


def t_slots_edited_old_line():
    """[S6] 只改欄位的舊行不套必有鍵(提交對 HEAD、推送對起點;同次刪掉的別篇行也算);補連結算舊行;核心一句改了算新寫。
    翻紅釘:_ns_slot_line_problems 拿掉 old_keys 判斷 → ①③④紅。"""
    root = _ns_repo()
    _ns_note(root, summary="KEY:x\nWHY:[2026-09-21 Enzo 裁]改成程式碼為主\nDEP:[[Systems/甲]]")
    _nh_commit(root, "old lines")
    rc, out, _r = _slot_try("WHY:[2026-09-21 Enzo 裁]改成程式碼為主 [applies:scripts/lumos]\nDEP:[[Systems/甲]]", root=root)
    check("①舊 WHY 只補欄位不擋", rc == 0 and _SLOT_HEAD not in out, out[-500:])
    _ns_reset(root)
    rc, out, _r = _slot_try("WHY:[2026-09-21 Enzo 裁]改成程式碼為主,而且只寫脈絡\nDEP:[[Systems/甲]]", root=root)
    check("②核心一句改了算新寫:擋下", rc == 1 and _SLOT_HEAD in out, out[-500:])
    _ns_reset(root)
    rc, out, _r = _slot_try("WHY:[2026-09-21 Enzo 裁]改成程式碼為主\nDEP:[[Systems/甲]]、[[Systems/乙]]", root=root)
    check("③只放連結的舊 DEP 補一個連結算舊行", rc == 0 and _SLOT_HEAD not in out, out[-500:])
    _ns_reset(root)
    # ④跨篇搬移:A 刪掉、B 新寫同一句
    _ns_note(root, summary="KEY:x\nDEP:[[Systems/甲]]")
    _nh_node(root, "B", summary="KEY:y\nWHY:[2026-09-21 Enzo 裁]改成程式碼為主")
    _ns_stage(root)
    rc, out = _ns(root, "--staged", "--slots")
    check("④同次提交從別篇搬來的舊行不擋", rc == 0 and _SLOT_HEAD not in out, out[-500:])
    print("  ✓ t_slots_edited_old_line")


def t_slots_own_golive():
    """[S7] 掛鉤沒帶 --slots 提交時不跑;歷史裡找不到格子記號推送不跑;記號出現之前的提交不查、之後的查;
    原本的筆記形狀規則照舊;掛鉤範本裡格子記號最多一次而且在呼叫行。
    翻紅釘:推送時「上線前的提交不查」有兩道:violations 裡的上線後過濾、舊行收進「格子還沒上線的提交寫的行」;
    兩道一起拿掉 → ③紅(只拿一道不會紅,另一道還擋著)。"""
    rc, out, _r = _slot_try("WHY:缺格子的一句", args=("--staged",))
    check("①沒帶 --slots:不跑格子", rc == 0 and _SLOT_HEAD not in out, out[-400:])
    root = _ns_repo()
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _ns_note(root, summary="KEY:x\nWHY:上線前寫的缺格子句")
    _nh_commit(root, "before slots golive")
    tip = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    rc, out = _ns(root, "--diff", f"{base}..{tip}")
    check("②歷史裡沒有格子記號:推送不跑格子", rc == 0 and _SLOT_HEAD not in out, out[-400:])
    _nh_file(root, "scripts/hooks/pre-commit", "#!/bin/bash\n\"$PY\" \"$REPO_ROOT/scripts/lumos\" note-shape --staged --slots --repo x\n")
    _nh_commit(root, "slots golive")
    _ns_note(root, summary="KEY:x\nWHY:上線前寫的缺格子句\nWHY:上線後新寫的缺格子句")
    _nh_commit(root, "after slots golive")
    tip2 = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    rc, out = _ns(root, "--diff", f"{base}..{tip2}")
    check("③記號之後新寫的查、之前寫的不查", rc == 1 and "上線後新寫" in out and "上線前寫的" not in out, out[-600:])
    rc, out, _r = _slot_try("WHY:乾淨 [出處:a] [因:b]", args=("--staged", "--slots"))
    _ns_note(_r, body="新寫 `src/a.py:5`", summary="KEY:x")
    _ns_stage(_r)
    rc, out = _ns(_r, "--staged", "--slots")
    check("④原本的規則照舊(行號引用照擋)", rc == 1 and "程式行號引用" in out, out[-400:])
    hook = (Path(GRAPHCTL).parent / "hooks" / "pre-commit").read_text(encoding="utf-8")
    m = _load_lumos_inproc()
    hits = [ln for ln in hook.splitlines() if m._SLOTS_GOLIVE_MARK in ln]
    check("⑤掛鉤範本裡格子記號最多一次,而且不在註解", len(hits) <= 1 and all(not h.lstrip().startswith("#") for h in hits), str(hits))
    print("  ✓ t_slots_own_golive")


def t_slots_switch():
    """[S9] 總開關 off 不查;總開關 warn 格子只提醒;總開關 block 照 slots;壞值照 block 並講一句;slots 不是 block 時 doctor 講一句。"""
    m = _load_lumos_inproc()
    bad = "WHY:缺格子的一句"
    rc, out, _r = _slot_try(bad, cfg={"note_shape": {"gate": "off"}})
    check("①gate=off:不查", rc == 0 and _SLOT_HEAD not in out, out[-400:])
    rc, out, _r = _slot_try(bad, cfg={"note_shape": {"gate": "warn"}})
    check("②gate=warn:只提醒", rc == 0 and _SLOT_HEAD in out and "不擋" in out, out[-400:])
    rc, out, _r = _slot_try(bad, cfg={"note_shape": {"slots": "warn"}})
    check("③slots=warn:只提醒", rc == 0 and _SLOT_HEAD in out, out[-400:])
    rc, out, root = _slot_try(bad, cfg={"note_shape": {"slots": "off"}})
    check("④slots=off:不查", rc == 0 and _SLOT_HEAD not in out, out[-400:])
    lines = m._note_shape_doctor_lines(root, root / "docs" / "kg-knowledge", ci=True)
    check("④slots 不是 block:doctor 講一句", any("note_shape.slots" in x for x in lines), str(lines))
    rc, out, root = _slot_try(bad, cfg={"note_shape": {"slots": "BLOCK"}})
    check("⑤壞值照 block 並講一句", rc == 1 and "看不懂" in out, out[-400:])
    lines = m._note_shape_doctor_lines(root, root / "docs" / "kg-knowledge", ci=False)
    check("⑥掛鉤沒帶 --slots:完整 doctor 講格子規則沒在跑", any("沒帶 --slots" in x for x in lines), str(lines))
    lines = m._note_shape_doctor_lines(root, root / "docs" / "kg-knowledge", ci=True)
    check("⑥--ci(推送前每次)不唸這句", not any("沒帶 --slots" in x for x in lines), str(lines))
    _nh_file(root, "scripts/hooks/pre-commit", "#!/bin/bash\n\"$PY\" lumos note-shape --staged --repo x --slots\n")
    lines = m._note_shape_doctor_lines(root, root / "docs" / "kg-knowledge", ci=True)
    check("⑦--slots 沒緊接 --staged:doctor 講推送認不出上線點", any("沒緊接在 --staged 後面" in x for x in lines), str(lines))
    print("  ✓ t_slots_switch")


def _slot_golive_repo():
    """格子已上線的測試專案:掛鉤帶 note-shape --staged --slots(推送路徑認得上線點)。→ (root, 上線提交)"""
    root = _ns_repo()
    _nh_file(root, "scripts/hooks/pre-commit", "#!/bin/bash\n\"$PY\" \"$REPO_ROOT/scripts/lumos\" note-shape --staged --slots --repo x\n")
    _nh_commit(root, "slots golive")
    return root, _nh_git(root, "rev-parse", "HEAD").stdout.strip()


def t_slots_push_old_lines():
    """[S6] 推送路徑的舊行:上線前寫、上線後才補欄位的行不擋;有續行的舊條目搬家不擋;斷行重排不擋;
    只放連結的舊 DEP 不讓全新的只放連結行跟著過;上線後新寫的缺格行改名照擋;超過 20 條印總數。
    翻紅釘:_notelines_range_added 不收 pre2 → ①紅;_ns_deleted_summary_lines 不接續行、而且拿掉「第一個實體行對上也算」那道 → ②紅(兩道擋同一件事,只拿一道不紅);
    _ns_text_key 把空白換成空格 → ③紅;_ns_is_old 不比連結集合 → ④⑪紅;_carry 不帶 by_path2 → ⑤紅;_ns_slots_violations 不回頭查續行所屬那條 → ⑦紅;_ns_text_key 把「和與及見」也去掉 → ⑩紅;範本不給 SEE → ⑪紅。"""
    # ①上線前寫的舊行,上線後只補欄位,推送不擋(代碼審 code-筆記格子第1步 r1 正確性席、合約席)
    root = _ns_repo()
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _ns_note(root, summary="KEY:x\nWHY:舊的一句話")
    _nh_commit(root, "before golive")
    _nh_file(root, "scripts/hooks/pre-commit", "#!/bin/bash\n\"$PY\" lumos note-shape --staged --slots --repo x\n")
    _nh_commit(root, "slots golive")
    _ns_note(root, summary="KEY:x\nWHY:舊的一句話 [出處:2026-09-01 審查]")
    _nh_commit(root, "add field")
    tip = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    rc, out = _ns(root, "--diff", f"{base}..{tip}")
    check("①上線前寫、上線後只補欄位:推送不擋", rc == 0 and _SLOT_HEAD not in out, out[-600:])
    # ②有續行的舊條目搬到別篇(提交時)
    root, _g = _slot_golive_repo()
    _ns_note(root, summary="KEY:x\nWHY:舊的一句話很長\n  接續的第二行說明")
    _nh_commit(root, "old multi-line")
    _ns_note(root, summary="KEY:x")
    _nh_node(root, "B", summary="KEY:y\nWHY:舊的一句話很長\n  接續的第二行說明")
    _ns_stage(root)
    rc, out = _ns(root, "--staged", "--slots")
    check("②有續行的舊條目搬家不擋", rc == 0 and _SLOT_HEAD not in out, out[-600:])
    # ③一行舊句斷成兩行
    root, _g = _slot_golive_repo()
    _ns_note(root, summary="KEY:x\nWHY:這是一個很長的舊句子還沒有格子")
    _nh_commit(root, "old one line")
    rc, out, _r = _slot_try("WHY:這是一個很長的\n  舊句子還沒有格子", root=root)
    check("③斷行重排不算新寫", rc == 0 and _SLOT_HEAD not in out, out[-600:])
    # ④舊版有只放連結的 DEP,全新連結的只放連結行照擋
    root, _g = _slot_golive_repo()
    _ns_note(root, summary="KEY:x\nDEP:[[Systems/甲]]")
    _nh_commit(root, "old dep")
    rc, out, _r = _slot_try("DEP:[[Systems/甲]]\nDEP:[[Systems/全新乙]]", root=root)
    check("④全新的只放連結行不跟著舊行過", rc == 1 and "改寫成 SEE" in out, out[-600:])
    # ⑤上線後新寫的缺格行,再改名,推送照擋
    root, g = _slot_golive_repo()
    _ns_note(root, summary="KEY:x\nWHY:上線後新寫的缺格子句")
    _nh_commit(root, "bad line")
    old = root / "docs" / "kg-knowledge" / "Systems" / "A.md"
    _nh_git(root, "mv", str(old), str(old.with_name("A2.md")))
    _nh_commit(root, "rename")
    tip = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    rc, out = _ns(root, "--diff", f"{g}..{tip}")
    check("⑤上線後新寫的缺格行改名後推送照擋", rc == 1 and "上線後新寫" in out, out[-600:])
    check("⑤推送被擋時講明是跟整段範圍的起點比(r2 通才席)", "推送時是跟整段範圍的起點比" in out, out[-600:])
    # ⑦在舊的單行句後面接一段續行:新內容照查(r2 通才席:第一行對上就算舊行的放寬只給實體行來源)
    root, _g = _slot_golive_repo()
    _ns_note(root, summary="KEY:x\nWHY:舊的一句話")
    _nh_commit(root, "old")
    rc, out, _r = _slot_try("WHY:舊的一句話\n  後面新接的一大段沒有出處也沒有因", root=root)
    check("⑦舊句後面接續行:擋", rc == 1 and _SLOT_HEAD in out, out[-500:])
    # ⑧推送:上線前寫的多行條目,上線後在第一行補欄位,不擋(實體行來源比第一行)
    root = _ns_repo()
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _ns_note(root, summary="KEY:x\nWHY:長句的前半\n  長句的後半")
    _nh_commit(root, "pre golive multi-line")
    _nh_file(root, "scripts/hooks/pre-commit", "#!/bin/bash\n\"$PY\" lumos note-shape --staged --slots --repo x\n")
    _nh_commit(root, "slots golive")
    _ns_note(root, summary="KEY:x\nWHY:長句的前半 [出處:2026-09-01 審查]\n  長句的後半")
    _nh_commit(root, "add field")
    tip = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    rc, out = _ns(root, "--diff", f"{base}..{tip}")
    check("⑧推送:上線前的多行條目只補欄位不擋", rc == 0 and _SLOT_HEAD not in out, out[-500:])
    # ⑨帶別名的只放連結舊 DEP 只補欄位不擋(r2 邊界席)
    root, _g = _slot_golive_repo()
    _ns_note(root, summary="KEY:x\nDEP:[[Systems/甲|說明]]")
    _nh_commit(root, "alias dep")
    rc, out, _r = _slot_try("DEP:[[Systems/甲|說明]] [confirmed:2026-10-01]", root=root)
    check("⑨帶別名的舊連結行只補欄位:格子不擋(帶別名的 DEP 要寫來源是既有的形狀規則,不在這裡驗)", _SLOT_HEAD not in out, out[-500:])
    # ⑩比對鍵不讓不同的兩句撞在一起;⑪換連結算新寫、範本給 SEE
    for label, old_line, new_line in (("⑩英文空白位置不同", "WHY:a bc", "WHY:ab c"),
                                      ("⑩「和」是字不是分隔", "WHY:不能和平共處", "WHY:不能平共處")):
        root, _g = _slot_golive_repo()
        _ns_note(root, summary="KEY:x\n" + old_line)
        _nh_commit(root, "old")
        rc, out, _r = _slot_try(new_line, root=root)
        check(f"{label}:算新寫", rc == 1 and _SLOT_HEAD in out, out[-400:])
    root, _g = _slot_golive_repo()
    _ns_note(root, summary="KEY:x\nDEP:[[Systems/甲]]")
    _nh_commit(root, "old dep")
    rc, out, _r = _slot_try("DEP:[[Systems/甲改名]]", root=root)
    check("⑪只放連結的行換了連結算新寫,範本給 SEE", rc == 1 and "範本:SEE:[[Systems/甲改名]]" in out, out[-500:])
    # ⑥超過 20 條只印 20 條加總數
    rc, out, _r = _slot_try("\n".join(f"WHY:缺格子的第{i}句" for i in range(25)))
    check("⑥超過 20 條印總數", rc == 1 and "另 5 行(共 25 行)" in out, out[-400:])
    print("  ✓ t_slots_push_old_lines")


def t_slots_fail_open_and_output_hygiene():
    """起點版本批次讀失敗走 fail-open(不當成沒有舊版而誤擋);單次跳過與主流程用同一支選圖譜;合併中跳過不算格子;
    擋下訊息裡的路徑清控制字元。(代碼審 code-筆記格子第1步 r2 合約席:這幾條修法原本沒有測試咬住)"""
    import io, contextlib
    m = _load_lumos_inproc()
    # ①批次讀失敗:印跳過、不擋
    root, _g = _slot_golive_repo()
    _ns_note(root, summary="KEY:x\nWHY:舊的一句話")
    _nh_commit(root, "old")
    _ns_note(root, summary="KEY:x\nWHY:舊的一句話 [applies:x]")
    _ns_stage(root)
    orig = m._nodehome_cat_blobs
    m._nodehome_cat_blobs = lambda *a, **k: None
    buf = io.StringIO()
    try:
        with contextlib.redirect_stderr(buf), contextlib.redirect_stdout(buf):
            rc = m.cmd_note_shape(repo=str(root), staged=True, slots_flag=True)
    finally:
        m._nodehome_cat_blobs = orig
    check("①起點版本讀不出:fail-open 不擋", rc == 0 and _SLOT_HEAD not in buf.getvalue() and "跳過" in buf.getvalue(), buf.getvalue()[-400:])
    # ②單次跳過選圖譜走 _ns_vault_rel:它回 None 就不算格子
    orig = m._ns_vault_rel
    m._ns_vault_rel = lambda *a, **k: None
    try:
        check("②單次跳過選圖譜跟主流程同一支", m._ns_skip_slot_extra(root) is None, "")
    finally:
        m._ns_vault_rel = orig
    check("②對照:正常時算得出", (m._ns_skip_slot_extra(root) or {}).get("check") == "slots", str(m._ns_skip_slot_extra(root)))
    # ③合併中跳過不算格子
    root, _g = _slot_golive_repo()
    br = _nh_git(root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    _nh_git(root, "checkout", "-q", "-b", "side")
    _ns_note(root, summary="KEY:x\nWHY:側枝的缺格子句")
    _nh_commit(root, "side")
    _nh_git(root, "checkout", "-q", br)
    _nh_file(root, "README.md", "# r2\n")
    _nh_commit(root, "main moves")
    _nh_git(root, "merge", "--no-commit", "--no-ff", "side")
    check("③合併中:單次跳過不算格子", m._ns_skip_slot_extra(root) is None, "")
    # ④路徑清控制字元
    out = m._ns_slots_format([("docs/x\x1b[31m.md", 3, "WHY", "x", [(("出處",), "缺 [出處:]")])], "block", "這次提交")
    check("④擋下訊息的路徑清掉控制字元", "\x1b" not in out, repr(out[:200]))
    print("  ✓ t_slots_fail_open_and_output_hygiene")


def t_slots_old_line_edges():
    """舊行比對的邊界(代碼審 code-筆記格子第1步 r3):文字相同、而且舊行的連結全在新行裡才算舊行——
    只放連結的舊行後面接續行、別名裡多塞字、連結之間夾 and、文字行換連結目標、帶重音的英文空白,都算新寫;
    tab 縮排的續行接得回去;推送時上線前的單行舊句後面接續行照查;SEE 範本不切斷連結;擋下訊息講明什麼算新寫。
    翻紅釘:_ns_is_old 不比連結集合 → ①②③④紅;_NS_CJK 換回「任何非 ASCII」→ ⑤紅;_ns_indent 不展開 tab → ⑥紅;
    _ns_entry_head 不看續行有沒有新寫 → ⑦紅;_ns_tpl_core 不看連結邊界 → ⑧紅。"""
    m = _load_lumos_inproc()
    for label, old_line, new_line in (
            ("①只放連結的舊 DEP 後面接續行", "DEP:[[Systems/甲]]", "DEP:[[Systems/甲]]\n  後面新接的一大段沒有來源的敘述"),
            ("②別名裡多塞一段字", "DEP:[[Systems/甲]]", "DEP:[[Systems/甲|門檻是 180 秒]]"),
            ("③連結之間夾 and、連到別的節點", "DEP:[[Systems/x]] and [[Systems/y]]", "DEP:[[Systems/c]] and [[Systems/d]]"),
            ("④文字行換連結目標", "WHY:依賴 [[Systems/a]] 的行為", "WHY:依賴 [[Systems/b]] 的行為"),
            ("⑤帶重音的英文空白位置不同", "WHY:café au", "WHY:caféau")):
        root, _g = _slot_golive_repo()
        _ns_note(root, summary="KEY:x\n" + old_line)
        _nh_commit(root, "old")
        rc, out, _r = _slot_try(new_line, root=root)
        check(f"{label}:算新寫(格子擋)", _SLOT_HEAD in out, out[-500:])
    check("擋下訊息講明換或刪連結、改續行都算新寫", "換了或刪了連結" in out and "含續行" in out, out[-400:])
    # ⑥tab 縮排的續行接得回去:欄位寫在續行不誤擋
    root, _g = _slot_golive_repo()
    rc, out, _r = _slot_try("WHY:新句\n\t[出處:2026-10-01 對話] [因:原因]", root=root)
    check("⑥tab 縮排的續行接回去,欄位寫在續行照認", _SLOT_HEAD not in out, out[-400:])
    logical = m._ns_summary_logical("---\ntype: system\nsummary: |-\n  WHY:新句\n\t[出處:a] [因:b]\n---\n# x\n")
    check("⑥只用 tab 縮排(比前綴行的兩格空白窄)的續行也接得回去", m._ns_indent("\tx") == 4
          and any("[出處:a]" in v for v in logical.values()), str(logical))
    # ⑦推送:上線前寫的單行舊句,上線後在後面接續行,新內容照查
    root = _ns_repo()
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _ns_note(root, summary="KEY:x\nWHY:舊的一句話")
    _nh_commit(root, "pre golive")
    _nh_file(root, "scripts/hooks/pre-commit", "#!/bin/bash\n\"$PY\" lumos note-shape --staged --slots --repo x\n")
    _nh_commit(root, "slots golive")
    _ns_note(root, summary="KEY:x\nWHY:舊的一句話\n  後面新接的一大段沒有出處也沒有因")
    _nh_commit(root, "append continuation")
    tip = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    rc, out = _ns(root, "--diff", f"{base}..{tip}")
    check("⑦推送:上線前的單行舊句後面接續行,照擋", rc == 1 and _SLOT_HEAD in out, out[-500:])
    # ⑧SEE 範本截在連結邊界
    core = "、".join(f"[[Systems/很長很長的節點名稱第{i}號]]" for i in range(8))
    t = m._ns_tpl_core(core, True)
    check("⑧SEE 範本截斷不切斷連結", t.endswith("]]…") and t.count("[[") == t.count("]]"), t)
    print("  ✓ t_slots_old_line_edges")


def t_slots_report_ledger_and_hygiene():
    """擋下事件同時有形狀違規與格子缺漏時 check 記 shape+slots;擋下訊息裡舊違規的路徑、片段與錯誤都清控制字元。
    翻紅釘:_ns_slot_extra 不看 mixed → ①紅;_note_shape_report 印 frag 或 errs 不過 _esc_clean → ②紅。"""
    import io, contextlib
    rc, out, root = _slot_try("WHY:缺格子的一句")
    _ns_note(root, summary="KEY:x\nWHY:缺格子的一句", body="新寫 `src/a.py:5`")
    _ns_stage(root)
    rc, _out = _ns(root, "--staged", "--slots")
    ev = _neg_events(root, "blocked")
    check("①形狀違規加格子缺漏:check 記 shape+slots", rc == 1 and ev and ev[-1].get("check") == "shape+slots", str(ev[-1:]))
    m = _load_lumos_inproc()
    buf = io.StringIO()
    root2 = _ns_repo()
    with contextlib.redirect_stderr(buf), contextlib.redirect_stdout(buf):
        m._note_shape_report(root2, "block", "這次提交", [("d/a\x1b[2J.md", 3, "現況描述沒寫來源", "FACT:\x1b]0;x\x07上限", "改")],
                             ["d/b\x1b[31m.md:這篇筆記不是 UTF-8 文字"])
    check("②路徑、片段、錯誤訊息都清掉控制字元", "\x1b" not in buf.getvalue() and "\x07" not in buf.getvalue(), repr(buf.getvalue()[:300]))
    print("  ✓ t_slots_report_ledger_and_hygiene")


def _rt_push(root, summary_lines, files=(), msg="c"):
    """在 Pay 的摘要寫這些行、加這些程式檔,提交 → 新的頂端。"""
    _nh_node(root, "Pay", summary="\n".join(["FLOW:a", *summary_lines]))
    for f in files:
        _nh_file(root, f, "x = 1\n")
    _nh_commit(root, msg)
    return _nh_git(root, "rev-parse", "HEAD").stdout.strip()


def t_slots_retire_when_push():
    """[S12] 推送讓 RULE 的 [retire:when-*] 從不成立變成立要擋;起點早已成立的不擋;新寫時已成立擋;已作廢的行不抽;
    判不了只列出不擋、最多 20 條;drift_check.retire 只關這一段;撤除條件的時間不吃回頭條件的。
    翻紅釘:cmd_drift_check 不呼叫 _drift_retire_guarded → ①③紅;_retire_lines 不跳過作廢 → ④紅;
    _drift_retire_report 把判不了也算擋 → ⑥紅;起點不用 _retire_lines 抽(_drift_probe_old 沒傳 extract)→ ②紅。"""
    import io, contextlib
    rule = "RULE:要人簽 [依據:人] [since:2026-09-01] [retire:when-file:src/new.py]"
    # ①從不成立變成立:擋
    root = _dr_repo()
    base = _rt_push(root, [rule], msg="rule")
    tip = _rt_push(root, [rule], files=("src/new.py",), msg="add file")
    rc, out = _dr(root, "check", "--diff", f"{base}..{tip}")
    check("①推送讓撤除條件成立:擋", rc == 1 and "撤除條件成立" in out and "[status:superseded]" in out, out[-700:])
    # ②起點早就成立的舊 RULE:不擋
    root = _dr_repo()
    _rt_push(root, [], files=("src/new.py",), msg="file first")
    base = _rt_push(root, [rule], msg="rule after")
    tip = _rt_push(root, [rule, "WHY:無關的一句 [出處:a] [因:b]"], msg="unrelated")
    rc, out = _dr(root, "check", "--diff", f"{base}..{tip}")
    check("②起點早已成立的舊 RULE:不擋", rc == 0 and "撤除條件成立" not in out, out[-500:])
    # ③新寫時條件已經成立:擋
    root = _dr_repo()
    base = _rt_push(root, [], files=("src/new.py",), msg="file")
    tip = _rt_push(root, [rule], msg="new rule already true")
    rc, out = _dr(root, "check", "--diff", f"{base}..{tip}")
    check("③新寫時條件已成立:擋", rc == 1 and "撤除條件成立" in out, out[-500:])
    # ④已標作廢的行不抽
    root = _dr_repo()
    base = _rt_push(root, [rule], msg="rule")
    tip = _rt_push(root, [rule + " [status:superseded] [被取代:無 不再需要]"], files=("src/new.py",), msg="supersede")
    rc, out = _dr(root, "check", "--diff", f"{base}..{tip}")
    check("④已標作廢的行不抽", rc == 0 and "撤除條件成立" not in out, out[-500:])
    # ⑤drift_check.retire 只關這一段;warn 只提醒
    for val, want_rc, want in (("off", 0, False), ("warn", 0, True)):
        root = _dr_repo(cfg={"drift_check": {"retire": val}})
        base = _rt_push(root, [rule], msg="rule")
        tip = _rt_push(root, [rule], files=("src/new.py",), msg="add file")
        rc, out = _dr(root, "check", "--diff", f"{base}..{tip}")
        check(f"⑤retire={val}:rc{want_rc}" + ("、照樣提醒" if want else "、不跑"),
              rc == want_rc and (("撤除條件成立" in out) == want), out[-500:])
    # ⑥判不了只列出不擋、最多 20 條
    m = _load_lumos_inproc()
    root = _dr_repo()
    base = _rt_push(root, [rule], msg="rule")
    tip = _rt_push(root, [rule], msg="same")
    orig = m._drift_probe_check
    calls = []

    def _fake(*a, **k):
        calls.append(k.get("kind", "probe"))
        if k.get("kind") == "retire":
            return [], [], [f"Systems/Pay.md:{i} 的條件判不了(超過預算)" for i in range(25)]
        return orig(*a, **k)
    m._drift_probe_check = _fake
    buf = io.StringIO()
    try:
        with contextlib.redirect_stderr(buf), contextlib.redirect_stdout(buf):
            rc = m.cmd_drift_check(repo=str(root), diff_range=f"{base}..{tip}")
    finally:
        m._drift_probe_check = orig
    out = buf.getvalue()
    check("⑥判不了只列出不擋、最多 20 條加總數", rc == 0 and "判不了(只列出,不擋)" in out and "還有 5 項" in out, out[-600:])
    check("⑦撤除條件在回頭條件之後另跑一次(不吃它的時間)", calls == ["probe", "retire"], str(calls))
    print("  ✓ t_slots_retire_when_push")


def _rt_ack(root, line, reason="這條還在用照留"):
    """對 Pay 第 line 行記一筆 retire 表態並提交 → 新的頂端。"""
    import subprocess as sp
    r = sp.run([sys.executable, GRAPHCTL, "drift", "ack", "Systems/Pay", str(line), "--kind", "retire", "--reason", reason],
               capture_output=True, text=True, cwd=str(root))
    _nh_git(root, "add", "-A")
    _nh_git(root, "commit", "-q", "-m", "ack")
    return r.returncode, _nh_git(root, "rev-parse", "HEAD").stdout.strip()


def _rt_line(root, text, nth=1):
    """Pay 裡第 nth 個整行等於 text 的行號。"""
    pay = root / "docs" / "kg-knowledge" / "Systems" / "Pay.md"
    return [i for i, l in enumerate(pay.read_text().split("\n"), 1) if l.strip() == text][nth - 1]


# ── 照留表態要有期限或去處(Projects/照留表態要有期限或去處_計劃)──────────────────────────────────────────
_RA_PROBE = "REVISIT:[when-file:src/new.py][by:2099-01-01] 補跨行程搶同鍵的測試"


def _ra_today():
    """跟工具同一個算法的本機日期(lumos 各處寫 datetime.now(timezone.utc).astimezone().date())。"""
    import datetime as _dt
    return _dt.datetime.now(_dt.timezone.utc).astimezone().date()


def _ra_repo(issue_status="open"):
    """漂移測試專案 + 一篇 Issue(預設開著);src/new.py 先在 → Pay 寫 _RA_PROBE 時條件就成立。回 (root, 起點)。"""
    root = _dr_repo()
    _nh_node(root, "排程", typ="issue", folder="Issues", status=issue_status, resp=None, summary="KEY:i")
    base = _rt_push(root, [], files=("src/new.py",), msg="file first")
    return root, base


def _ra_ack(root, line, kind="probe", tracked=None, reason="還沒補,先照留", commit=True, node="Systems/Pay"):
    """對 node(預設 Pay)第 line 行照留(可帶 --tracked-in)→ (rc, 輸出, 頂端)。"""
    import subprocess as sp
    args = [sys.executable, GRAPHCTL, "drift", "ack", node, str(line), "--kind", kind, "--reason", reason]
    if tracked is not None:
        args += ["--tracked-in", tracked]
    r = sp.run(args, capture_output=True, text=True, cwd=str(root))
    if commit:
        _nh_git(root, "add", "-A")
        _nh_git(root, "commit", "-q", "-m", "ack", "--allow-empty")
    return r.returncode, r.stdout + r.stderr, _nh_git(root, "rev-parse", "HEAD").stdout.strip()


def _ra_rows(root):
    import json as _j
    fp = root / "governance" / "drift-acks.jsonl"
    return [_j.loads(ln) for ln in fp.read_text(encoding="utf-8").splitlines() if ln.strip()] if fp.is_file() else []


def _ra_write_rows(root, rows, extra_lines=()):
    import json as _j
    fp = root / "governance" / "drift-acks.jsonl"
    fp.parent.mkdir(parents=True, exist_ok=True)
    fp.write_text("".join(_j.dumps(r, ensure_ascii=False) + "\n" for r in rows) + "".join(x + "\n" for x in extra_lines),
                  encoding="utf-8")


def t_drift_ack_routed_fields():
    """[照留表態 S1] probe 照留沒帶 --tracked-in 記 until=表態日+30、不記 tracked_in;帶了指到開著的 Issue 記 tracked_in、不記 until。
    翻紅釘:cmd_drift_ack 不寫 until → ①紅;不收 --tracked-in → ②紅。"""
    print("t_drift_ack_routed_fields")
    import datetime as _dt
    root, _b = _ra_repo()
    _rt_push(root, [_RA_PROBE], msg="probe")
    line = _rt_line(root, _RA_PROBE)
    rc, out, _t = _ra_ack(root, line)
    row = (_ra_rows(root) or [{}])[-1]
    want = (_ra_today() + _dt.timedelta(days=30)).isoformat()
    check("①沒帶 --tracked-in:記 until=今天+30、不記 tracked_in", rc == 0 and row.get("until") == want
          and "tracked_in" not in row, (rc, out[-300:], row))
    check("①成功訊息講到哪天", want in out, out[-300:])
    rc, out, _t = _ra_ack(root, line, tracked="Issues/排程")
    row = (_ra_rows(root) or [{}])[-1]
    check("②帶 --tracked-in 開著的 Issue:記 tracked_in(repo 相對路徑)、不記 until",
          rc == 0 and row.get("tracked_in") == "docs/kg-knowledge/Issues/排程.md" and "until" not in row, (rc, out[-300:], row))
    check("②成功訊息講綁哪篇", "Issues/排程" in out, out[-300:])
    print("  ✓ t_drift_ack_routed_fields")


def t_drift_ack_routed_rejects():
    """[照留表態 S2] --tracked-in 指到不存在、已收尾的 Issue、驗證紀錄、Systems 節點、沒有狀態欄的筆記、那一行所在的同一篇 → rc2 不寫;
    --kind c2 帶 --tracked-in → rc2。翻紅釘:拿掉 _drift_route_open 的判斷 → ②③④紅;拿掉同一篇檢查 → ⑦紅;拿掉計劃收尾判斷 → ⑥紅。"""
    print("t_drift_ack_routed_rejects")
    root, _b = _ra_repo()
    _nh_node(root, "結了", typ="issue", folder="Issues", status="resolved", resp=None, summary="KEY:i")
    _nh_node(root, "做完_計劃", typ="project", folder="Projects", status="done", resp=None, summary="KEY:p")
    _nh_node(root, "驗過", typ="verification", folder="Verification", status="pass", resp=None, summary="KEY:v")
    _nh_node(root, "別的系統", summary="FLOW:b")
    nost = root / "docs" / "kg-knowledge" / "Projects" / "沒狀態.md"
    nost.write_text("---\ntype: project\nsummary: |-\n  KEY:x\n---\n# 沒狀態\n", encoding="utf-8")
    _rt_push(root, [_RA_PROBE], msg="probe")
    line = _rt_line(root, _RA_PROBE)
    n0 = len(_ra_rows(root))
    for i, (tr, why) in enumerate((("Issues/不存在", "不存在"), ("Issues/結了", "已收尾的 Issue"), ("Verification/驗過", "驗證紀錄"),
                                    ("Systems/別的系統", "Systems 節點"), ("Projects/沒狀態", "沒有狀態欄"),
                                    ("Projects/做完_計劃", "已收尾的計劃")), 1):
        rc, out, _t = _ra_ack(root, line, tracked=tr, commit=False)
        check(f"{'①②③④⑤⑥'[i - 1]}--tracked-in 指到{why}:rc2 不寫", rc == 2 and len(_ra_rows(root)) == n0, (rc, out[-300:]))
    # ⑦同一篇:回頭條件寫在一篇開著的計劃裡、又綁那篇自己(開著,只有「同一篇」這條會擋)
    _nh_node(root, "退款_計劃", typ="project", folder="Projects", resp=None, summary="KEY:p\n" + _RA_PROBE)
    _nh_commit(root, "probe in plan")
    pl = root / "docs" / "kg-knowledge" / "Projects" / "退款_計劃.md"
    pline = next(i for i, ln in enumerate(pl.read_text(encoding="utf-8").split("\n"), 1) if ln.strip() == _RA_PROBE)
    rc, out, _t = _ra_ack(root, pline, tracked="Projects/退款_計劃", commit=False, node="Projects/退款_計劃")
    check("⑦--tracked-in 指到那一行所在的同一篇(開著的計劃):rc2 不寫", rc == 2 and len(_ra_rows(root)) == n0
          and "同一篇" in out, (rc, out[-300:]))
    rc, out, _t = _ra_ack(root, line, kind="c2", tracked="Issues/排程", commit=False)
    check("⑧--kind c2 帶 --tracked-in:rc2", rc == 2 and len(_ra_rows(root)) == n0, (rc, out[-300:]))
    print("  ✓ t_drift_ack_routed_rejects")


def t_drift_ack_live_rules():
    """[照留表態 S3] _drift_ack_live:過期、綁的收尾或不在、tracked_in 不是非空字串、until 不是 YYYY-MM-DD → 失效原因;
    期限當天、綁的開著 → 空字串;型別錯誤不丟例外。翻紅釘:期限比較改成 >= → ②紅;拿掉 until 形狀檢查 → ④紅。"""
    print("t_drift_ack_live_rules")
    import datetime as _dt
    m = _load_lumos_inproc()
    d = _dt.date(2026, 10, 10)
    states = {"docs/kg-knowledge/Issues/開.md": ("issue", "open"), "docs/kg-knowledge/Issues/結.md": ("issue", "resolved"),
              "docs/kg-knowledge/Projects/計.md": ("project", "todo"), "docs/kg-knowledge/Verification/驗.md": ("verification", "pass")}
    ns = states.get

    def live(**a):
        return m._drift_ack_live(dict({"kind": "probe", "path": "p", "text": "t"}, **a), d, ns)
    check("①期限還沒到:活著", live(until="2026-10-11") == "", live(until="2026-10-11"))
    check("②期限當天:活著;隔天:失效且講期限", live(until="2026-10-10") == "" and "2026-10-09" in live(until="2026-10-09"),
          (live(until="2026-10-10"), live(until="2026-10-09")))
    check("③綁開著的 Issue 或 todo 計劃:活著", live(tracked_in="docs/kg-knowledge/Issues/開.md") == ""
          and live(tracked_in="docs/kg-knowledge/Projects/計.md") == "", "")
    for v, why in (("docs/kg-knowledge/Issues/結.md", "收尾"), ("docs/kg-knowledge/Issues/沒有.md", "不在"),
                   ("docs/kg-knowledge/Verification/驗.md", "驗證紀錄")):
        check(f"③綁{why}:失效", live(tracked_in=v) != "", live(tracked_in=v))
    for bad in (None, 20261105, "20261105", "2026-1-5", "2026-10-10T00:00", ["2026-10-11"], ""):
        try:
            got = live(until=bad)
        except Exception as ex:      # 這條就是在驗不丟例外
            got = ex
        check(f"④until={bad!r}:回失效原因、不丟例外", isinstance(got, str) and got != "", repr(got))
    for bad in ("", 3, ["x"], None):
        try:
            got = live(tracked_in=bad)
        except Exception as ex:      # 同上
            got = ex
        check(f"⑤tracked_in={bad!r}:回失效原因、不丟例外", isinstance(got, str) and got != "", repr(got))
    print("  ✓ t_drift_ack_live_rules")


def t_drift_ack_routed_expiry():
    """[照留表態 S4] drift scan:失效的 probe 照留那一行列回要處理並印舊理由與失效原因;同一行三種照留混雜、任一筆活著就算已表態;
    表態檔有一行壞 JSON 照常判其他筆。翻紅釘:cmd_drift_scan 不傳 as_of → ①紅;多筆取最後一筆判 → ②紅。"""
    print("t_drift_ack_routed_expiry")
    import datetime as _dt
    root, _b = _ra_repo()
    _rt_push(root, [_RA_PROBE], msg="probe")
    line = _rt_line(root, _RA_PROBE)
    _ra_ack(root, line, reason="跨行程測試還沒補")
    rows = _ra_rows(root)
    past = (_ra_today() - _dt.timedelta(days=1)).isoformat()
    rows[-1]["until"] = past
    _ra_write_rows(root, rows)
    _nh_commit(root, "expire")
    vault = root / "docs" / "kg-knowledge"
    fs = _dr_scan(vault)
    mine = [f for f in fs if isinstance(f, dict) and f.get("kind") == "probe"] if isinstance(fs, list) else fs
    check("①過期的照留:那一行回到要處理", isinstance(mine, list) and any(not f["acked"] for f in mine), str(mine)[-400:])
    txt = run(vault, "drift", "scan")
    out = txt.stdout + txt.stderr
    check("①印舊理由與失效原因、教 --tracked-in", "跨行程測試還沒補" in out and past in out and "--tracked-in" in out, out[-900:])
    future = (_ra_today() + _dt.timedelta(days=5)).isoformat()
    legacy = {k: v for k, v in rows[-1].items() if k not in ("until", "tracked_in")}
    tracked_dead = dict(rows[-1], until=None, tracked_in="docs/kg-knowledge/Issues/不存在.md")
    tracked_dead.pop("until")
    for combo, want, why in (([rows[-1], dict(rows[-1], until=future)], True, "一筆過期一筆有效"),
                             ([tracked_dead, dict(rows[-1], until=future), legacy], True, "綁不在、有期限、舊表態三種混雜"),
                             ([rows[-1], tracked_dead], False, "全部失效")):
        _ra_write_rows(root, combo, extra_lines=("{壞掉的一行",))
        _nh_commit(root, "mix")
        fs = _dr_scan(vault)
        mine = [f for f in fs if isinstance(f, dict) and f.get("kind") == "probe"] if isinstance(fs, list) else []
        check(f"②{why}:{'已表態' if want else '要處理'}(壞 JSON 那行略過)", mine and all(f["acked"] == want for f in mine),
              str(fs)[-400:])
    print("  ✓ t_drift_ack_routed_expiry")


def t_drift_ack_no_fields_dead():
    """[小缺口第二批 S5;原照留表態 S5 的寬限 2026-11-05 到期後拿掉] 要看期限的三種照留沒寫期限也沒綁去處 → 不論哪一天都失效並講原因。
    翻紅釘:沒欄位當永久有效或補回寬限日期 → ①紅。"""
    print("t_drift_ack_no_fields_dead")
    import datetime as _dt
    m = _load_lumos_inproc()
    check("前置:看期限的就是這三種", set(m._DRIFT_EXPIRING_KINDS) == {"probe", "retire", "changed"}, str(m._DRIFT_EXPIRING_KINDS))
    days = [_dt.date(2026, 11, 5), _dt.date(2026, 11, 6), _dt.date(2020, 1, 1)]
    got = {m._drift_ack_live({"kind": k, "path": "p", "text": "t", "reason": "舊的", "date": "2026-09-30"}, d, lambda p: None)
           for k in m._DRIFT_EXPIRING_KINDS for d in days}
    check("① 三種、三個日子都回同一句原因", got == {"沒寫期限也沒綁去處"}, str(got))
    check("② 寬限常數拿掉了", not hasattr(m, "_DRIFT_ACK_LEGACY_UNTIL"), "")
    print("  ✓ t_drift_ack_no_fields_dead")


def t_drift_check_born_needs_routed_ack():
    """[照留表態 S6] 有起點的推送新寫一條寫下時就已成立的回頭條件,同一次補了沒綁去處的照留 → 照擋並教 --tracked-in;
    照留帶 tracked_in → 放行,那篇在被推送版本裡已收尾也放行(推送不看開不開)。RULE 撤除條件同一套。
    翻紅釘:born_now 不標 → ①紅;推送路徑判開不開 → ③紅。"""
    print("t_drift_check_born_needs_routed_ack")
    root, base = _ra_repo()
    _rt_push(root, [_RA_PROBE], msg="probe already true")
    rc0, _o, tip = _ra_ack(root, _rt_line(root, _RA_PROBE))
    rc, out = _dr(root, "check", "--diff", f"{base}..{tip}")
    check("①新寫就成立 + 裸照留:照擋並教 --tracked-in", rc0 == 0 and rc == 1 and "--tracked-in" in out, out[-900:])
    root, base = _ra_repo()
    _rt_push(root, [_RA_PROBE], msg="probe already true")
    rc0, _o, tip = _ra_ack(root, _rt_line(root, _RA_PROBE), tracked="Issues/排程")
    rc, out = _dr(root, "check", "--diff", f"{base}..{tip}")
    check("②新寫就成立 + 綁去處的照留:放行", rc0 == 0 and rc == 0, out[-700:])
    _nh_node(root, "排程", typ="issue", folder="Issues", status="resolved", resp=None, summary="KEY:i")
    tip2 = _rt_push(root, [_RA_PROBE], msg="close issue")
    rc, out = _dr(root, "check", "--diff", f"{base}..{tip2}")
    check("③綁的那篇在被推送版本裡已收尾:推送照放行(開不開交給 scan)", rc == 0, out[-700:])
    rule = "RULE:要人簽 [依據:人] [since:2026-09-01] [retire:when-file:src/new.py]"
    root, base = _ra_repo()
    _rt_push(root, [rule], msg="rule already true")
    rc0, _o, tip = _ra_ack(root, _rt_line(root, rule), kind="retire")
    rc, out = _dr(root, "check", "--diff", f"{base}..{tip}")
    check("④RULE 撤除條件新寫就成立 + 裸照留:照擋", rc0 == 0 and rc == 1 and "--tracked-in" in out, out[-900:])
    print("  ✓ t_drift_check_born_needs_routed_ack")


def t_drift_check_routed_no_date():
    """[照留表態 S7] 推送讓既有回頭條件成立、照留沒綁去處 → 照舊放行,連期限已過也放行(推送不看日期);
    找不到主線的新分支首推截到上線點算起點,上線點之後新寫就已成立的行配裸照留 → 照擋(同有起點);
    單元層 born_now 為假的發現配裸照留 → 已表態。翻紅釘:推送路徑套用期限 → ①紅;old is None 也標 born_now → ③紅。"""
    print("t_drift_check_routed_no_date")
    import datetime as _dt
    root = _dr_repo()
    _nh_node(root, "排程", typ="issue", folder="Issues", status="open", resp=None, summary="KEY:i")
    base = _rt_push(root, [_RA_PROBE], msg="probe not yet true")
    _rt_push(root, [_RA_PROBE], files=("src/new.py",), msg="file makes it true")
    _ra_ack(root, _rt_line(root, _RA_PROBE))
    rows = _ra_rows(root)
    rows[-1]["until"] = (_ra_today() - _dt.timedelta(days=60)).isoformat()
    _ra_write_rows(root, rows)
    _nh_commit(root, "expired 60 days ago")
    tip = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    rc, out = _dr(root, "check", "--diff", f"{base}..{tip}")
    check("①這次推送讓既有條件成立 + 裸照留(期限已過 60 天):放行", rc == 0, out[-700:])
    root, _b = _ra_repo()
    _rt_push(root, [_RA_PROBE], msg="probe")
    _rc, _o, tip = _ra_ack(root, _rt_line(root, _RA_PROBE))
    rc, out = _dr(root, "check", "--diff", f"{'0' * 40}..{tip}", "--push-remote", "origin", "--pushed-ref", "refs/heads/feat")
    check("②找不到主線的首推(截到上線點):上線點之後新寫就成立 + 裸照留照擋", rc == 1 and "--tracked-in" in out, out[-700:])
    m = _load_lumos_inproc()
    f = {"kind": "probe", "path": "Systems/Pay.md", "line": 3, "text": "t", "born_now": False}
    a = {"kind": "probe", "path": "docs/kg-knowledge/Systems/Pay.md", "text": "t", "reason": "照留中", "until": "2000-01-01"}
    left, done = m._drift_split_acked([f], [a], "docs/kg-knowledge")
    check("③不是新寫就成立(含沒有起點)的發現:推送時裸照留照算(期限已過也算)", done == [f] and not left, (left, done))
    # ④沒有起點(base=None)時 _drift_probe_check 不標 born_now;有起點的同一行標(代碼審 r1 正確性席 F3:原本只驗分堆)
    tenv = m._drift_tree_env(str(root), tip, "docs/kg-knowledge")
    nob = m._drift_probe_check(str(root), None, tip, "docs/kg-knowledge", tenv)[0]
    hasb = m._drift_probe_check(str(root), _b, tip, "docs/kg-knowledge", tenv)[0]
    check("④沒有起點:不標 born_now;有起點的新寫:標", nob and not any(x.get("born_now") for x in nob)
          and hasb and all(x.get("born_now") for x in hasb), (nob, hasb))
    print("  ✓ t_drift_check_routed_no_date")


def t_drift_doctor_dead_acks():
    """[照留表態 S8] probe/retire 照留已失效而那一行還在 → doctor 印一行筆數與前幾筆、提示 drift scan;沒有就不印。
    翻紅釘:_drift_doctor_lines 不呼叫 _drift_ack_live → ①紅。"""
    print("t_drift_doctor_dead_acks")
    import datetime as _dt
    root, _b = _ra_repo()
    _rt_push(root, [_RA_PROBE], msg="probe")
    _ra_ack(root, _rt_line(root, _RA_PROBE))
    vault = root / "docs" / "kg-knowledge"
    r = run(vault, "doctor")
    check("②都還有效:不印", "照留已失效" not in (r.stdout + r.stderr), (r.stdout + r.stderr)[-500:])
    rows = _ra_rows(root)
    rows[-1]["until"] = (_ra_today() - _dt.timedelta(days=1)).isoformat()
    _ra_write_rows(root, rows)
    r = run(vault, "doctor")
    out = r.stdout + r.stderr
    check("①有一筆失效、那一行還在:印筆數、那一篇、提示 drift scan", "照留已失效 1 筆" in out and "Systems/Pay" in out
          and "drift scan" in out, out[-800:])
    # ③欄位寫在續行的 RULE:retire 照留記接回續行的整條,doctor 也要認得(代碼審 r1 正確性席 F2、架構對齊席 F1)
    head = "RULE:要人簽 [依據:人] [since:2026-09-01]"
    root, _b = _ra_repo()
    _rt_push(root, [head, "  [retire:when-file:src/new.py]"], msg="rule")
    _ra_ack(root, _rt_line(root, head), kind="retire")
    rows = _ra_rows(root)
    rows[-1]["until"] = (_ra_today() - _dt.timedelta(days=1)).isoformat()
    _ra_write_rows(root, rows)
    out = (lambda r: r.stdout + r.stderr)(run(root / "docs" / "kg-knowledge", "doctor"))
    check("③續行 RULE 的 retire 照留過期:doctor 照列", "照留已失效 1 筆" in out, out[-800:])
    print("  ✓ t_drift_doctor_dead_acks")


def t_drift_ack_routed_tracked_state():
    """[照留表態 S4 補] 綁去處的照留:那篇開著 → drift scan 算已表態、doctor 不列;那篇收尾 → scan 列回要處理並講已收尾、
    doctor 列;那篇刪掉 → 講不在了(代碼審 r1 正確性席 F1:_drift_note_state 改成永遠回 None 原本測試照綠)。
    翻紅釘:_drift_note_state 永遠回 None → ①紅;_drift_route_open 一律 True → ②紅。"""
    print("t_drift_ack_routed_tracked_state")
    root, _b = _ra_repo()
    _rt_push(root, [_RA_PROBE], msg="probe")
    _ra_ack(root, _rt_line(root, _RA_PROBE), tracked="Issues/排程", reason="排進排程那篇")
    vault = root / "docs" / "kg-knowledge"

    def probe_acked():
        fs = _dr_scan(vault)
        mine = [f for f in fs if isinstance(f, dict) and f.get("kind") == "probe"] if isinstance(fs, list) else []
        return [f["acked"] for f in mine], fs

    got, fs = probe_acked()
    doc = (lambda r: r.stdout + r.stderr)(run(vault, "doctor"))
    check("①綁的 Issue 開著:scan 算已表態、doctor 不列", got == [True] and "照留已失效" not in doc, (str(fs)[-300:], doc[-300:]))
    _nh_node(root, "排程", typ="issue", folder="Issues", status="resolved", resp=None, summary="KEY:i")
    _nh_commit(root, "close")
    got, fs = probe_acked()
    txt = (lambda r: r.stdout + r.stderr)(run(vault, "drift", "scan"))
    doc = (lambda r: r.stdout + r.stderr)(run(vault, "doctor"))
    check("②綁的 Issue 收尾:scan 列回要處理、講已收尾與舊理由;doctor 列", got == [False] and "已收尾" in txt
          and "排進排程那篇" in txt and "照留已失效 1 筆" in doc, (txt[-600:], doc[-400:]))
    (vault / "Issues" / "排程.md").unlink()
    _nh_commit(root, "delete")
    txt = (lambda r: r.stdout + r.stderr)(run(vault, "drift", "scan"))
    check("③綁的 Issue 刪掉:講不在了", "不在了" in txt, txt[-600:])
    print("  ✓ t_drift_ack_routed_tracked_state")
