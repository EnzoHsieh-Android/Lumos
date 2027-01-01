# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_094_blind_judge:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 盲判代碼審 r2 的修補(governance/review-reports/code-android情境題盲判/r2-intake.md 甲到戊)──────────────
def _disp_ledger_rewrite(d, branch, fn):
    """治理帳裡這個分支最後一筆 dispositions 事件交給 fn 改(fn 收 dispositions dict、原地改)——測試讀側重驗用,
    取代原本改本機標記檔的做法(代碼審 code-android情境題盲判 r2 乙:表態只從治理帳讀)。"""
    import json as _j
    p = Path(d) / "docs" / ".governance-log.jsonl"
    lines = p.read_text(encoding="utf-8").split("\n")
    for i in range(len(lines) - 1, -1, -1):
        if '"dispositions"' in lines[i]:
            ev = _j.loads(lines[i])
            if ev.get("kind") == "dispositions" and ev.get("branch") == branch:
                fn(ev["dispositions"])
                lines[i] = _j.dumps(ev, ensure_ascii=False)
                break
    p.write_text("\n".join(lines), encoding="utf-8")


def t_blind_judge_one_ledger_reader():
    """[代碼審 r2 甲,架構對齊 F5] 讀治理帳 code-loop 事件只有 _codeloop_ledger_events 一支:①收位元組與字串,讀出來一樣;
    ②盲判紀錄走它,整本 \\r 行尾的帳照讀(原本另一支只在 \\n 切行,整本當一行丟掉);③帳裡別的行有非 UTF-8 位元組 →
    表態、pass/skip 留痕、盲判照讀不丟例外(原本整本 read_text 丟 UnicodeDecodeError);④一行深層巢狀(帶 code-loop 與 dispositions 字樣)
    → 跳過、其餘照讀,字串與位元組兩種輸入都是;⑤盲判那支第二套讀取已拿掉。判準來源:r2-intake.md〈先查世界〉一套讀取、〈分組與去向〉甲。"""
    import json as _j, shutil
    m = _load_lumos_inproc()
    disp = _bjt_line(kind="dispositions", branch="feat/x", dispositions={"q": {"status": "na"}})
    pas = _bjt_line(kind="passed", branch="feat/x", detail="ok")
    bj = _bjt_line(branch="feat/x", role="first", written_at="w1", blind_judge=_bjt_judg(_bjt_seg("a")))
    text = disp + pas + bj
    try:
        s = [e["kind"] for e in m._codeloop_ledger_events(text, ("dispositions", "passed", "blind-judge"))]
        b = [e["kind"] for e in m._codeloop_ledger_events(text.encode("utf-8"), ("dispositions", "passed", "blind-judge"))]
        check("甲① 字串與位元組讀出一樣的三筆", s == b == ["dispositions", "passed", "blind-judge"], f"{s} {b}")
    except Exception as e:
        check("甲① 字串與位元組讀出一樣的三筆", False, repr(e)[:200])
    root = _bjt_ledger([])
    lp = root / "docs" / ".governance-log.jsonl"
    try:
        lp.write_bytes(text.replace("\n", "\r").encode("utf-8"))
        got = m._kt_bj_read(root, "feat/x")
        check("甲② 整本 \\r 行尾 → 盲判照讀(切行規則跟其他讀者同一支)", list(got) == [_bjt_seg("a")], str(got)[:200])
        lp.write_bytes(b'{"gate":"code-loop","kind":"warned","note":"\xff\xfe"}\n' + text.encode("utf-8")
                       + b'{"gate":"code-loop","kind":"dispositions","branch":"feat/y","head_sha":"' + _BJT_SHA.encode() + b'","note":"\xff","dispositions":{"q":{"status":"na"}}}\n')
        try:
            r = m._codeloop_read_dispositions(root, "feat/y")
            check("甲③ 中選那一行自己有非 UTF-8 位元組 → 換成替代字照讀", (r or {}).get("dispositions") == {"q": {"status": "na"}}, str(r)[:200])
        except Exception as e:
            check("甲③ 中選那一行自己有非 UTF-8 位元組 → 換成替代字照讀", False, repr(e)[:200])
        for label, fn, ok in (("表態", lambda: m._codeloop_read_dispositions(root, "feat/x"), lambda r: r and r.get("dispositions") == {"q": {"status": "na"}}),
                              ("pass/skip 留痕", lambda: m._codeloop_read_from_ledger(root, "feat/x"), lambda r: r and r.get("status") == "passed"),
                              ("盲判", lambda: m._kt_bj_read(root, "feat/x"), lambda r: list(r) == [_bjt_seg("a")])):
            try:
                r = fn()
                check(f"甲③ 別行有非 UTF-8 位元組 → {label}照讀", bool(ok(r)), str(r)[:200])
            except Exception as e:
                check(f"甲③ 別行有非 UTF-8 位元組 → {label}照讀", False, repr(e)[:200])
        deep = '{"gate":"code-loop","kind":"dispositions","branch":"feat/x","head_sha":"' + _BJT_SHA + '","x":' + "[" * 200000 + "]" * 200000 + "}\n"
        for label, raw in (("字串", deep + disp), ("位元組", (deep + disp).encode("utf-8"))):
            try:
                evs = list(m._codeloop_ledger_events(raw, ("dispositions",)))
                check(f"甲④ 深層巢狀那一行跳過、其餘照讀({label})", len(evs) == 1 and evs[0]["dispositions"] == {"q": {"status": "na"}}, str(evs)[:200])
            except Exception as e:
                check(f"甲④ 深層巢狀那一行跳過、其餘照讀({label})", False, repr(e)[:200])
    finally:
        shutil.rmtree(root, ignore_errors=True)
    check("甲⑤ 盲判另一支讀帳函式已拿掉(哪些事件算數只寫一次)", not hasattr(m, "_kt_bj_ledger_events"), "")
    import random as _rnd
    rng = _rnd.Random(11)
    toks = (b'"dispositions"', b'"blind-judge"')
    bad = []
    for n in range(300):
        parts = [rng.choice([b'"dispositions"', b'"blind-judge"', b"x", b"\xe4\xb8\xad", b"", b'"passed"']) for _ in range(rng.randint(0, 12))]
        seps = [rng.choice([b"\n", b"\n", b"\r\n", b"\r"]) if n % 3 == 0 else b"\n" for _ in parts]
        raw = b"".join(p + (s if rng.random() < 0.4 else b"") for p, s in zip(parts, seps))
        want = [ln for ln in m._ledger_lines(raw) if any(t in ln for t in toks)]
        got = list(m._ledger_lines_having(raw, toks))
        if got != want:
            bad.append((raw, want, got))
    check("甲⑥ 跳著找行的結果跟整本切行再比對一模一樣(300 份亂數帳,含 \\r、\\r\\n、結尾沒換行、同一行兩種字樣)", not bad, str(bad[:1])[:300])


def t_dispositions_ledger_only_truth():
    """[代碼審 r2 乙,架構對齊 F6] 表態跟盲判同一條規則:只從治理帳折出,本機標記檔不讀也不寫。
    ①寫表態後不留本機標記檔(沒有讀者);②本機舊標記檔說證據對、帳上最後一筆證據對不上 → check 照帳擋(原本本機放行、CI 擋);
    ③反過來標記檔壞、帳對 → 放行;④讀表態函式遇到跟帳不同的標記檔 → 回帳上那筆;⑤--carry 帶的是帳上的舊答案;
    ⑥盲判 --disagreements 的作者答案從帳讀(標記檔說作者判不適用、帳說適用 → 照帳列出對不上的格)。
    判準來源:r2-intake.md〈先查世界〉同族一次掃完(事件溯源:帳是唯一真相)、〈分組與去向〉乙。"""
    import json as _j
    m = _load_lumos_inproc()
    q = "x"
    with tempfile.TemporaryDirectory() as d:
        sha = _disp_repo(d)
        P = Path(d)
        f = P / "disp.json"
        f.write_text(_j.dumps({"kt-coroutines": {"status": "satisfied", "question": q, "evidence": "app/Screen.kt:3"}}, ensure_ascii=False), encoding="utf-8")
        w = _disp_run(["code-loop", "dispositions", str(f), "--repo", d])
        mk = P / "governance" / "code-loop" / "feat__disp.dispositions.json"
        check("乙① 寫表態 rc0、不留本機標記檔", w.returncode == 0 and not mk.exists(), w.stdout[-200:] + w.stderr[-200:])
        good = {"head_sha": sha, "branch": "feat/disp", "ts": "t",
                "dispositions": {"kt-coroutines": {"status": "satisfied", "question": q, "evidence": "app/Screen.kt:3"}}}
        mk.parent.mkdir(parents=True, exist_ok=True)
        mk.write_text(_j.dumps(good, ensure_ascii=False), encoding="utf-8")
        _disp_ledger_rewrite(d, "feat/disp", lambda dd: dd["kt-coroutines"].update(evidence="app/Nope.kt:1"))
        chk = ["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "feat/disp", "--json", "--repo", d]
        r = _disp_run(chk)
        check("乙② 標記檔說對、帳上那筆對不上 → 照帳擋", r.returncode == 1, r.stdout[-300:] + r.stderr[-200:])
        rec = m._codeloop_read_dispositions(d, "feat/disp")
        check("乙④ 讀表態回帳上那筆(不是標記檔)", (rec or {}).get("dispositions", {}).get("kt-coroutines", {}).get("evidence") == "app/Nope.kt:1"
              and (rec or {}).get("_source") == "ledger", str(rec)[:300])
        tpl = _disp_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--dispositions-template", "--carry", "--repo", d])
        t = _j.loads(tpl.stdout) if tpl.stdout.strip().startswith("{") else {}
        check("乙⑤ --carry 帶帳上的舊答案", (t.get("kt-coroutines") or {}).get("evidence") == "app/Nope.kt:1", tpl.stdout[:300] + tpl.stderr[-200:])
        _disp_ledger_rewrite(d, "feat/disp", lambda dd: dd["kt-coroutines"].update(evidence="app/Screen.kt:3"))
        mk.write_text("{ broken", encoding="utf-8")
        r = _disp_run(chk)
        check("乙③ 標記檔壞、帳對 → 放行", r.returncode == 0, r.stdout[-300:] + r.stderr[-200:])
    cat = _sit_catalog()
    root, _sha, segs = _bj_setup(cat)
    w = _bj_write(root, cat, _bj_ans(segs, d1=(False, None), d3=(False, None)))
    mk = root / "governance" / "code-loop" / "feat__sit.dispositions.json"
    mk.parent.mkdir(parents=True, exist_ok=True)
    mk.write_text(_j.dumps({"head_sha": _sha, "branch": "feat/sit", "dispositions": {"kt-situation": {"status": "satisfied", "question": "x", "segments": [
        {"seg": segs[0], "rows": {"D-1": {"applies": False}}}, {"seg": segs[1], "rows": {"D-3": {"applies": False}}}]}}}), encoding="utf-8")
    t = _bj_run(root, cat, "--template", "--disagreements")
    doc = _j.loads(t.stdout) if t.stdout.strip().startswith("{") else {}
    got = [(s.get("seg"), [r.get("id") for r in s.get("rows") or []]) for s in doc.get("segments") or []]
    check("乙⑥ 盲判 --disagreements 照帳上的作者答案列出對不上的格", w.returncode == 0 and got == [(segs[0], ["D-1"])], str(got) + t.stderr[-300:])


def t_dispositions_lens_reads_ledger():
    """[代碼審 r2 乙] 派工鏡頭附的表態記錄也從治理帳讀:本機沒有標記檔 → 照附;本機留著跟帳不同的舊標記檔 → 附帳上那筆。
    判準來源:r2-intake.md〈分組與去向〉乙(讀表態標記檔的地方一起改成讀治理帳)。"""
    import json as _j, subprocess as _sp, shutil
    d, v = _mk_lens_bound_repo()
    try:
        f = d / "disp.json"
        f.write_text(_j.dumps({"kt-coroutines": {"status": "satisfied", "question": "q", "evidence": "src/alpha.py:1"}}, ensure_ascii=False), encoding="utf-8")
        w = _sp.run([sys.executable, GRAPHCTL, "code-loop", "dispositions", str(f), "--repo", str(d)], capture_output=True, text=True)
        mks = list((d / "governance" / "code-loop").glob("*.dispositions.json")) if (d / "governance" / "code-loop").is_dir() else []
        for p in mks:
            p.unlink()
        r = run(v, "dispatch-lens", "main..HEAD", "--repo", str(d), "--json", "--no-cache")
        j = _j.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {}
        check("乙 本機沒有標記檔 → 鏡頭照附帳上的表態", w.returncode == 0 and (j.get("dispositions") or {}).get("answered") == 1
              and "kt-coroutines satisfied" in j.get("text", ""), j.get("text", "")[:300] + w.stderr[-200:])
        br = _sp.run(["git", "-C", str(d), "branch", "--show-current"], capture_output=True, text=True).stdout.strip()
        mk = d / "governance" / "code-loop" / (br.replace("/", "__") + ".dispositions.json")
        mk.parent.mkdir(parents=True, exist_ok=True)
        mk.write_text(_j.dumps({"head_sha": "0" * 40, "branch": br, "dispositions": {"kt-coroutines": {"status": "na", "question": "q", "reason": "舊標記檔裡的答案寫滿十個字以上"}}},
                               ensure_ascii=False), encoding="utf-8")
        r = run(v, "dispatch-lens", "main..HEAD", "--repo", str(d), "--json", "--no-cache")
        j = _j.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {}
        check("乙 本機舊標記檔跟帳不同 → 鏡頭附帳上那筆", "kt-coroutines satisfied" in j.get("text", "") and "kt-coroutines na" not in j.get("text", ""),
              j.get("text", "")[:300])
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_gov_stats_situation_arbiter_tally():
    """[代碼審 r2 丙,正確性 F1、測試 F5] gov --stats 的「仲裁採作者/採盲判」:仲裁同第一盲判才算採盲判,三方各異兩邊都不算。
    三格:三方各異、仲裁同第一盲判、仲裁同作者 → 採作者 1、採盲判 1(原本把三方各異也算成採盲判 2)。
    判準來源:r2-intake.md〈分組與去向〉丙。"""
    import shutil
    seg = _bjt_seg
    yes = {"applies": True, "variant": "main", "evidence": "a:1"}
    disp = _bjt_line(kind="dispositions", branch="f", written_at="w0",
                     dispositions={"kt-situation": {"status": "satisfied", "question": "q", "segments": [
                         {"seg": seg(c), "rows": {"D-1": yes}} for c in "abc"]}})
    first = {**_bjt_judg(seg("a"), vote=(True, False)), **_bjt_judg(seg("b"), vote=(True, False)), **_bjt_judg(seg("c"), vote=(False, None))}
    arb = {**_bjt_judg(seg("a"), vote=(False, None)), **_bjt_judg(seg("b"), vote=(True, False)), **_bjt_judg(seg("c"), vote=(True, True))}
    root, vault = _stats_fixture("gctl-bjt-", [disp, _bjt_line(branch="f", role="first", written_at="w1", blind_judge=first),
                                               _bjt_line(branch="f", role="arbiter", written_at="w2", blind_judge=arb)])
    try:
        out = run(vault, "gov", "--since", "9999", "--stats", expect_rc=0).stdout
        ln = next((x for x in out.splitlines() if "仲裁採作者" in x), "")
        check("丙 三方各異不算採盲判:採作者 1、採盲判 1", "仲裁採作者 1、採盲判 1" in ln, ln or out[-800:])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_blind_judge_part_zero_rejected():
    """[代碼審 r2 丙,正確性 F2] --part 0 與負數 → rc2、講超出份數,不悄悄變成第 1 份。判準來源:r2-intake.md〈分組與去向〉丙。"""
    cat = _sit_catalog()
    root, _sha, _segs = _bj_setup(cat)
    for p in ("0", "-1"):
        t = _bj_run(root, cat, "--template", "--part", p)
        check(f"丙 --part {p} → rc2、講超出份數", t.returncode == 2 and "超出份數" in t.stderr and not t.stdout.strip(), t.stdout[:200] + t.stderr[-300:])
    t = _bj_run(root, cat, "--template", "--part", "1")
    check("丙 ★對照★ --part 1 照印", t.returncode == 0 and t.stdout.strip().startswith("{"), t.stderr[-300:])


def t_blind_judge_steps_use_missing():
    """[實驗回饋小修第一批 S3] 推送前(code-loop check)因缺第一盲判擋下:步驟①是 `blind-judge --template --missing`、說先把每一份都印出來再寫回;
    步驟④照舊 `--template --disagreements`。35 段都缺第一盲判(每份上限 30 段):`--template --missing` 印第 1 份、共 2 份,stderr 的其餘提示是
    「其餘用 --missing --part 2」;不帶模式旗標時是「其餘用 --part 2」、不夾 --missing。
    判準來源:計劃範圍 2 與預期值表 S3 兩列。應抓到的錯:步驟①不帶 --missing(重印已判過的格);其餘提示不帶模式旗標(第 2 份照預設模式分份、對不上);
    沒帶旗標也硬塞一個旗標;示範固定一個輸出檔名(多份互相蓋掉,代碼審 r1 c3)。"""
    cat = _sit_catalog()
    root, sha, _segs = _bj_setup(cat)
    rc, out = _bj_check(root, cat, sha)
    step1 = out.split("②", 1)[0]
    check("S3 ★前置★ 缺第一盲判 → check 擋", rc == 1 and "缺第一盲判" in out and "要跑盲判" in out, out[-800:])
    check("S3 步驟①是 `lumos code-loop blind-judge --template --missing`", "code-loop blind-judge --template --missing" in step1, step1[-500:])
    check("S3 步驟①說先把每一份都印出來", "先把每一份都印出來" in step1, step1[-500:])
    check("S3 每份輸出到各自的檔(第 1 份 /tmp/bj-1.json、第 2 份 /tmp/bj-2.json),沒有固定的 /tmp/bj.json 讓後一份蓋掉前一份(代碼審 r1 c3)",
          "> /tmp/bj-1.json" in step1 and "> /tmp/bj-2.json" in step1 and "/tmp/bj.json" not in out, step1[-500:])
    step4 = out.split("④", 1)[-1]
    check("S3 步驟④仲裁材料也每份各自的檔(/tmp/bj-arb-1.json、/tmp/bj-arb-2.json)", "> /tmp/bj-arb-1.json" in step4 and "> /tmp/bj-arb-2.json" in step4, step4[:500])
    check("S3 ★對照★ 步驟④照舊用 --template --disagreements", "blind-judge --template --disagreements" in out.split("④", 1)[-1], out[-600:])
    many = "".join("    suspend fun f%d() = coroutineScope { %d }\n" % (i, i) for i in range(35))
    root2 = _sit_repo({"app/B.kt": "package app\n\nclass B {\n}\n"}, {"app/B.kt": "package app\n\nclass B {\n" + many + "}\n"})
    try:
        d1, t1 = _kbs_template(root2, cat, "--missing")
        check("S3 ★前置★ --template --missing 分兩份(30 段+5 段)", d1.get("parts") == 2 and len(d1.get("segments") or []) == 30, t1.stderr[-400:])
        check("S3 --template --missing 第 1 份:stderr「其餘用 --missing --part 2」", "其餘用 --missing --part 2 " in t1.stderr, t1.stderr[-400:])
        d0, t0 = _kbs_template(root2, cat)
        check("S3 ★對照★ 不帶模式旗標:「其餘用 --part 2」、不夾 --missing", d0.get("parts") == 2 and "其餘用 --part 2 " in t0.stderr
              and "--missing" not in t0.stderr, t0.stderr[-400:])
    finally:
        _ksp_sh.rmtree(root2, ignore_errors=True)
        _ksp_sh.rmtree(root, ignore_errors=True)
        _ksp_sh.rmtree(cat.parent, ignore_errors=True)


def t_blind_judge_steps_full_commands():
    """[代碼審 實驗回饋小修 r2 c1/c2/c3] 盲判與仲裁的示範指令散在三處(步驟說明 _kt_bj_howto、check 缺仲裁訊息、--template 的「其餘用」提示),
    修補只改一處時其他處照舊。要守的:
    ①步驟①、④每一份示範都是可照抄的整條指令(前面有 `lumos code-loop blind-judge --template`,不是只寫 `--missing --part 2 > …`);
    ②推 HEAD:別名 時(branch 給了)每一份示範都帶 `--branch 別名`,第 2 份也帶;沒給 branch 就一份都不帶;
    ③check 只缺仲裁時的訊息跟步驟④同一套:每份各自的檔(bj-arb-1、bj-arb-2)、說先全部印出來再寫回,沒有單一 /tmp/bj-arb.json;
    ④`--template --disagreements` 分份時,stderr 其餘用提示帶 `--disagreements --part 2`(不是光 `--part 2`,第 2 份照預設模式分份會對不上)。
    判準來源:代碼審 r2 發現 c1、c2(a1)、c3 的字面與計劃 Projects/實驗回饋小修第一批_計劃 範圍 2;預期字串照發現要求手寫,不由被測函式產生。
    應抓到的錯:拿掉其餘份的 `+ br`;模式旗標字典拿掉 disagreements 鍵;check 訊息退回單一檔名;其餘份示範缺指令開頭。"""
    import json as _j
    m = _load_lumos_inproc()
    how = m._kt_bj_howto("pr-alias")
    s1, s4 = how.split("②", 1)[0], how.split("④", 1)[-1]
    want1 = ["`lumos code-loop blind-judge --template --missing --branch pr-alias > /tmp/bj-1.json`",
             "`lumos code-loop blind-judge --template --missing --part 2 --branch pr-alias > /tmp/bj-2.json`"]
    want4 = ["`lumos code-loop blind-judge --template --disagreements --branch pr-alias > /tmp/bj-arb-1.json`",
             "`lumos code-loop blind-judge --template --disagreements --part 2 --branch pr-alias > /tmp/bj-arb-2.json`",
             "`lumos code-loop blind-judge <結果.json> --arbiter --branch pr-alias`"]
    for w in want1:
        check(f"c1/c3 步驟①示範是整條指令、帶 --branch:{w}", w in s1, s1[-600:])
    for w in want4:
        check(f"c1/c3 步驟④示範是整條指令、帶 --branch:{w}", w in s4, s4[:700])
    plain = m._kt_bj_howto()
    check("c1 ★對照★ 沒給 branch → 示範一份都不帶 --branch,第 2 份照樣是整條指令",
          "--branch" not in plain.replace("--branch 別名", "")
          and "`lumos code-loop blind-judge --template --missing --part 2 > /tmp/bj-2.json`" in plain
          and "`lumos code-loop blind-judge --template --disagreements --part 2 > /tmp/bj-arb-2.json`" in plain, plain)
    # c2:check 只缺仲裁(作者判適用照做、第一盲判判適用沒照做、沒仲裁)
    segs = [_bj_seg("s1", ["D-1"])]
    ent = {"status": "satisfied", "question": "x",
           "segments": [{"seg": "s1", "rows": {"D-1": {"applies": True, "variant": "main", "evidence": "app/A.kt:3"}}}]}
    probs, _n = m._kt_bj_check(segs, ent, {"s1": {"D-1": _bj_cell((True, False))}}, branch="pr-alias")
    arb = probs[0] if len(probs) == 1 else ""
    check("c2 ★前置★ 只缺仲裁 → 一句擋、講缺仲裁、沒有缺第一盲判", "缺仲裁" in arb and "缺第一盲判" not in arb, str(probs))
    for w in want4:
        check(f"c2 缺仲裁訊息的示範跟步驟④同一套:{w}", w in arb, arb)
    check("c2 缺仲裁訊息說分份時先把每一份都印出來、全部收回才寫回", "先把每一份都印出來" in arb and "全部收回" in arb, arb)
    check("c2 缺仲裁訊息沒有單一檔名 /tmp/bj-arb.json(多份會互蓋)", "/tmp/bj-arb.json" not in arb, arb)
    # c1:--template --disagreements 分份時的其餘用提示(35 段、作者全判不適用、第一盲判全判適用照做 → 每格都對不上)
    cat = _sit_catalog()
    many = "".join("    suspend fun f%d() = coroutineScope { %d }\n" % (i, i) for i in range(35))
    root = _sit_repo({"app/B.kt": "package app\n\nclass B {\n}\n"}, {"app/B.kt": "package app\n\nclass B {\n" + many + "}\n"})
    try:
        t = _sit_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--dispositions-template", "--repo", str(root)], cat)
        doc = _sit_fill_others(_j.loads(t.stdout))
        tsegs = doc["kt-situation"]["segments"]
        rows = {s["seg"]: list(s.get("rows") or s.get("candidates") or []) for s in tsegs}
        doc["kt-situation"] = {"status": "satisfied", "question": doc["kt-situation"]["question"],
                               "segments": [{"seg": sg, "rows": {r: {"applies": False} for r in rs}} for sg, rs in rows.items()]}
        f = root / "disp.json"
        f.write_text(_j.dumps(doc, ensure_ascii=False), encoding="utf-8")
        w = _sit_run(["code-loop", "dispositions", str(f), "--branch", "feat/sit", "--repo", str(root)], cat)
        first = {"segments": [{"seg": sg, "rows": {r: {"applies": True, "followed": True, "reason": "看段材料判的"} for r in rs}}
                              for sg, rs in rows.items()]}
        b = _bj_write(root, cat, first)
        d1, t1 = _kbs_template(root, cat, "--disagreements")
        check("c1 ★前置★ 35 段都有作者與第一盲判對不上 → --template --disagreements 分兩份",
              w.returncode == 0 and b.returncode == 0 and len(rows) == 35 and d1.get("parts") == 2 and d1.get("role") == "arbiter",
              w.stderr[-300:] + b.stderr[-300:] + t1.stderr[-400:])
        check("c1 --template --disagreements 第 1 份:stderr 其餘用提示帶 --disagreements --part 2",
              "其餘用 --disagreements --part 2 " in t1.stderr, t1.stderr[-400:])
    finally:
        _ksp_sh.rmtree(root, ignore_errors=True)
        _ksp_sh.rmtree(cat.parent, ignore_errors=True)


def t_blind_judge_range_mainline_push():
    """[代碼審 r2 丁,測試 F1] 共用範圍函式「推的不是主線才改用 merge-base」那個判斷:推主線本身 → 原樣用推送範圍
    (不能因為 merge-base(主線, 版本) 就是版本本身,誤判成「已在主線上、沒有題」);推別的分支照走 merge-base。"""
    import shutil
    m = _load_lumos_inproc()
    root = _sit_repo({"README2.md": "x\n"}, {"app/Screen.kt": _SIT_S2_KT})
    def g(*a):
        return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True).stdout.strip()
    try:
        g("branch", "-f", "main", "HEAD")
        head = g("rev-parse", "HEAD")
        got = m._codeloop_disp_range(root, "main", head, "HEAD~1..HEAD")
        check("丁 推主線本身 → 原樣用推送範圍", got == (False, "HEAD~1..HEAD"), str(got))
        got = m._codeloop_disp_range(root, "feat/sit", head, "HEAD~1..HEAD")
        check("丁 ★對照★ 推別的分支、版本已在主線上 → 沒有題", got == (True, None), str(got))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_blind_judge_merge_side_ledger_missing():
    """[代碼審 r2 丁,測試 F2] 表態是合併提交合進來那一側的、那一側的帳讀不到 → 盲判給空帳(照擋缺盲判),不退回讀工作目錄的帳;
    空帳跟「沒給帳」分得開(_kt_bj_read 收到空帳不去讀工作目錄)。"""
    import shutil
    m = _load_lumos_inproc()
    got = m._disp_bj_source({"_merge_side": True, "branch": "feat/side"}, "main", lambda: None)
    check("丁 合進來那側的帳讀不到 → 那側的分支名、空帳", got == ("feat/side", ""), str(got))
    got = m._disp_bj_source({"_merge_side": True, "branch": "feat/side"}, "main", None)
    check("丁 沒有讀帳的函式 → 也是空帳", got == ("feat/side", ""), str(got))
    root = _bjt_ledger([_bjt_line(branch="feat/side", role="first", written_at="w1", blind_judge=_bjt_judg(_bjt_seg("a")))])
    try:
        check("丁 空帳 → 盲判紀錄是空的(不讀工作目錄那本)", m._kt_bj_read(root, "feat/side", raw="") == {}, "")
        check("丁 ★對照★ 沒給帳 → 讀工作目錄那本", list(m._kt_bj_read(root, "feat/side")) == [_bjt_seg("a")], "")
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_blind_judge_disagreements_without_first():
    """[代碼審 r2 丁,測試 F3] --disagreements 遇到還沒有第一盲判的格(缺第一盲判與缺仲裁同時出現時照提示跑)→ 略過那格、不崩。"""
    m = _load_lumos_inproc()
    sg = _bj_seg("s1", ["D-1", "D-2"])
    author = {"s1": {"D-1": {"applies": True, "variant": "main", "evidence": "a:1"}, "D-2": {"applies": True, "variant": "main", "evidence": "a:1"}}}
    for label, cells in (("整段沒有盲判", {}), ("那格只有仲裁", {"s1": {"D-1": _bj_cell(None, (True, True))}}),
                         ("一格沒有第一盲判、一格不一致", {"s1": {"D-2": _bj_cell((True, False))}})):
        try:
            got = m._kt_bj_pick_rows(sg, "disagreements", cells, author)
            want = ["D-2"] if "不一致" in label else []
            check(f"丁 {label} → {want}、不崩", got == want, str(got))
        except Exception as e:
            check(f"丁 {label} → 不崩", False, repr(e)[:200])


def t_blind_judge_agree_summary_line():
    """[代碼審 r2 丁,測試 F4] 兩位盲判一致判照做(作者判不適用)→ check 放行、摘要印一行「兩位盲判一致判照做或不適用…不用改碼」。
    判準來源:計劃〈範圍 6〉「兩位盲判一致判照做或不適用(跟作者不同)放行、印一行不用改碼」。"""
    cat = _sit_catalog()
    root, sha, segs = _bj_setup(cat)
    w1 = _bj_write(root, cat, _bj_ans(segs, d1=(True, True), d3=(True, True)))
    arb = {"segments": [{"seg": segs[1], "rows": {"D-3": {"applies": True, "followed": True, "reason": "其實適用而且照做了"}}}]}
    w2 = _bj_write(root, cat, arb, "--arbiter")
    rc, out = _bj_check(root, cat, sha)
    check("丁 兩位盲判一致判照做、跟作者不同 → 放行、摘要印一格不用改碼", w1.returncode == w2.returncode == rc == 0
          and "兩位盲判一致判照做或不適用、跟作者表態不同 1 格" in out, w1.stderr[-200:] + w2.stderr[-200:] + out[-800:])


def t_blind_judge_default_range_one_helper():
    """[代碼審 r2 戊,架構對齊 F1] 沒給 --diff 時「預設起點..版本」只有 _codeloop_default_range 一支:盲判收段與 code-loop check 都問它
    (把它換成假的,兩邊都照它的答案走)。"""
    import shutil
    m = _load_lumos_inproc()
    root = _sit_repo({"README2.md": "x\n"}, {"app/Screen.kt": _SIT_S2_KT})
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
    calls = []
    orig = getattr(m, "_codeloop_default_range", None)
    def fake(repo_root, tip_sha, tip_ref):
        calls.append(tip_ref)
        return tip_sha, None, None    # 起點就是版本本身:沒有分支自己的改動(第三個是放行時講的話,2026-12-04 起回三個值)
    m._codeloop_default_range = fake
    try:
        m._kt_bj_segments(root, "feat/sit", head, None)
        check("戊 盲判沒給 --diff → 問共用那支(範圍那一端寫版本 sha)", calls == [head], f"{calls}")
        v = m._codeloop_guard_verdict(root)
        check("戊 code-loop check 沒給範圍 → 問同一支、照它的答案(merge-base == HEAD)", calls[-1:] == ["HEAD"] and "merge-base == HEAD" in v.get("reason", ""),
              f"{calls} {v.get('reason')}")
    finally:
        if orig is None:
            del m._codeloop_default_range
        else:
            m._codeloop_default_range = orig
        shutil.rmtree(root, ignore_errors=True)


def t_codeloop_merge_side_ledger_handle():
    """[代碼審 r2 戊,架構對齊 F2] 合進來那一側的帳全文由合併查找那一區自己交出來(_merge_side_ledger_cached),
    判定函式不直接讀合併快取的內部鍵。"""
    import inspect
    m = _load_lumos_inproc()
    cache = {}
    check("戊 還沒讀過那一側的帳 → None", getattr(m, "_merge_side_ledger_cached", lambda c: "缺")(cache) is None, "")
    orig = m._ledger_at
    m._ledger_at = lambda *a, **k: ("ok", b'{"x":1}\n')
    try:
        text, why = m._merge_side_ledger(".", "p2", 10 ** 12, cache)
        check("戊 讀過之後交出同一份", getattr(m, "_merge_side_ledger_cached", lambda c: "缺")(cache) == text and why is None, str(text)[:80])
    finally:
        m._ledger_at = orig
    import re as _re
    src = inspect.getsource(m._codeloop_guard_verdict)
    hit = _re.search(r"merge_cache\s*(\.get\s*\(|\[)", src)
    check("戊 判定函式不直接讀合併快取的鍵(只把快取交給合併查找那一區的函式)", hit is None, hit.group(0) if hit else "")


def t_blind_judge_flat_args():
    """[代碼審 r2 戊,架構對齊 F3] blind-judge 的旗標跟其他子指令一樣平著傳(cmd_code_loop 沒有打包的 bj 參數),
    旗標組合檢查寫在 _cmd_codeloop_blind_judge 裡(不另包一層):直接呼叫它給 --template 加 --arbiter、--missing 不配 --template 都回 2。"""
    import inspect, io, contextlib
    m = _load_lumos_inproc()
    params = inspect.signature(m.cmd_code_loop).parameters
    check("戊 cmd_code_loop 沒有打包的 bj 參數、有平的 bj_* 參數", "bj" not in params and {"bj_file", "bj_template", "bj_mode", "bj_arbiter", "bj_part"} <= set(params),
          str(list(params))[-300:])
    check("戊 沒有只做旗標檢查的包裝函式", not hasattr(m, "_codeloop_blind_judge_args"), "")
    err = io.StringIO()
    with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
        a = m._cmd_codeloop_blind_judge(".", "b", "0" * 40, None, None, template=True, arbiter=True)
        b = m._cmd_codeloop_blind_judge(".", "b", "0" * 40, None, None, template=False, mode="missing")
    check("戊 旗標組合不對 → 2、講原因", a == b == 2 and "--template 是印材料" in err.getvalue() and "要配 --template" in err.getvalue(), err.getvalue()[-300:])


def t_kt_catalog_private_helpers():
    """[代碼審 r2 戊,架構對齊 F4] 規則包自檢程式的命名:讀表入口公開(dt_table、dt_row、dt_triggers),只在檔內用的輔助一律底線開頭——
    縮寫表讀法與比對跟主表名稱、來源展開同一類,都是私有名字。"""
    m = _load_lumos_inproc()
    mod, _why = m._kt_pack_check()
    names = ("_abbr_table", "_abbr_hit", "_main_names", "_src_expand")
    check("戊 出處那一組輔助都是底線開頭", mod is not None and all(hasattr(mod, n) for n in names)
          and not hasattr(mod, "abbr_table") and not hasattr(mod, "abbr_hit"), str([n for n in dir(mod) if "abbr" in n]) if mod else "")

# ── Android 寫法回合結束檢查與改檔前推列(Projects/Android寫法回合結束檢查與改檔前推列_計劃,2026-11-06)──────────
# 白話:收工前對「這一回合碰過、還沒提交」的 kt 檔跑規則包,有新增告警就擋;改 kt 檔前推決策表相關列。
# 判準來自計劃的驗收條款 S1 到 S14 與預期值表、實驗 E1 到 E11,不照實作抄。假 ast-grep 的 SARIF 照 ast-grep 0.51.1
# 真輸出的形狀造(2026-11-06 臨時目錄裝 0.51.1 實跑:相對路徑給相對 uri、絕對路徑給百分比編碼的絕對 uri、
# message 開頭帶 [API-9] 型錄編號、結果印在標準輸出);CI 有真的 ast-grep 時另跑一次真的。

_LWT_RULE = "kt-unmanaged-scope-launch"
_LWT_MSG = "[API-9]GlobalScope 或臨時 CoroutineScope(...) 開的協程沒人管,取消不了也接不到錯誤;改用 viewModelScope,要活過畫面用注入的 applicationScope"
_LWT_BAD = "    GlobalScope.launch { work() }\n"
_LWT_OLD = "package app\n\nimport kotlinx.coroutines.GlobalScope\n\nfun old() {\n" + _LWT_BAD + "}\n"


def _lwt_fake_sg(helper):
    """假 ast-grep(helper/bin/ast-grep):照 0.51.1 的指令列收參數(`-` 開頭的參數當選項跳過,跟真的一樣),
    每支檔每遇到 `GlobalScope.launch` 報一條,SARIF 印到標準輸出、形狀照真輸出抄。
    環境變數 FAKE_SG_LOG 有設就記一行(參數、pid、群組編號);FAKE_SG_SLEEP 有設就先睡那麼久。回 bin 目錄。"""
    import os as _os
    d = Path(helper) / "bin"
    d.mkdir(parents=True, exist_ok=True)
    s = d / "ast-grep"
    body = r'''
import sys, os, json, time, urllib.parse
args = sys.argv[1:]
log = os.environ.get("FAKE_SG_LOG")
if log:
    with open(log, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"argv": args, "pid": os.getpid(), "pgid": os.getpgid(0)}) + "\n")
if os.environ.get("FAKE_SG_SLEEP"):
    time.sleep(float(os.environ["FAKE_SG_SLEEP"]))
files, i = [], 0
while i < len(args):
    a = args[i]
    if a in ("--config", "-c", "--format", "--filter", "--globs"):
        i += 2
        continue
    if a == "scan" or a.startswith("-"):
        i += 1
        continue
    files.append(a)
    i += 1
res = []
for f in files:
    try:
        lines = open(f, encoding="utf-8").read().splitlines()
    except OSError:
        continue
    uri = urllib.parse.quote(os.path.abspath(f)) if os.path.isabs(f) else os.path.normpath(f)
    for n, ln in enumerate(lines, 1):
        if "GlobalScope.launch" in ln:
            col = ln.index("GlobalScope") + 1
            res.append({"level": "warning", "locations": [{"physicalLocation": {"artifactLocation": {"uri": uri},
                        "region": {"startLine": n, "endLine": n, "startColumn": col, "endColumn": len(ln) + 1,
                                   "snippet": {"text": ln.strip()}}}}],
                        "message": {"text": MSG_TEXT}, "ruleId": RULE_ID})
print(json.dumps({"runs": [{"results": res, "tool": {"driver": {"name": "ast-grep", "version": "0.51.1"}}}], "version": "2.1.0"}))
'''
    s.write_text(f"#!{sys.executable}\n" + body.replace("MSG_TEXT", repr(_LWT_MSG)).replace("RULE_ID", repr(_LWT_RULE)),
                 encoding="utf-8")
    _os.chmod(s, 0o755)
    return d


def _lwt_pack_cfg():
    return Path(GRAPHCTL).resolve().parents[1] / _KTPACK_REL / "sgconfig.yml"


def _lwt_sg_cmd(cfg=None):
    import shlex as _shlex
    return f"ast-grep scan --config {_shlex.quote(str(cfg or _lwt_pack_cfg()))} --format sarif {{LINT_FILES}} > {{LINT_SARIF_OUT}}"


def _lwt_repo(cmds=None, files=None, cfg=None):
    """臨時 repo:docs/ 在(治理帳寫得進去才驗得到「不寫帳」)、.lumos/lint.json 宣告 kt 用 cmds(預設照範本的 ast-grep 命令)、
    cfg 是 .lumos/config.json 的內容(None=沒有這支檔);files 是基準提交的 {檔: 內容} → (root, git)。宣告檔都提交進去。"""
    import json as _j
    root, git = _lng_repo("gctl-lwt-")
    git("checkout", "-q", "-b", "main")
    (root / "docs").mkdir()
    _lng_declare(root, cmds if cmds is not None else [_lwt_sg_cmd()], ext="kt")
    if cfg is not None:
        (root / ".lumos" / "config.json").write_text(_j.dumps(cfg), encoding="utf-8")
    for f, t in (files if files is not None else {"app/Old.kt": _LWT_OLD, "app/Clean.kt": "package app\n\nfun ok() = 1\n"}).items():
        p = root / f
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(t, encoding="utf-8")
    git("add", "-A")
    git("commit", "-qm", "base", "--no-verify")
    return root, git


def _lwt_put(root, rel, text, when):
    """寫一支檔並把修改時間設成 when(epoch 秒)。"""
    import os as _os
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    _os.utime(p, (when, when))
    return p


def _lwt_run(root, helper, *args, path=None, env=None, timeout=180):
    """在 root 跑 `lumos lint-new <args> --repo <root>`;PATH 預設把假 ast-grep 放最前面。"""
    import os as _os
    import subprocess as _sp
    e = dict(_os.environ)
    e["PATH"] = path if path is not None else (str(Path(helper) / "bin") + _os.pathsep + e.get("PATH", ""))
    for k in ("LUMOS_SKIP_LINT_NEW", "FAKE_SG_SLEEP", "FAKE_SG_LOG"):
        e.pop(k, None)
    e.update(env or {})
    return _sp.run([sys.executable, GRAPHCTL, "lint-new", *args, "--repo", str(root)], cwd=str(root),
                   capture_output=True, text=True, timeout=timeout, env=e)


def _lwt_json(r):
    import json as _j
    lines = [ln for ln in (r.stdout or "").strip().splitlines() if ln.strip()]
    try:
        return _j.loads(lines[-1]) if lines else {}
    except ValueError:
        return {}


def _lwt_index_sha(root):
    import hashlib as _hl
    p = Path(root) / ".git" / "index"
    return _hl.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def _lwt_nogit_path(helper):
    """只有 git 的 PATH(沒有 ast-grep):CI 有真的 ast-grep 也找不到。"""
    import os as _os
    import shutil as _sh
    d = Path(helper) / "nobin"
    d.mkdir(parents=True, exist_ok=True)
    g = _sh.which("git")
    if g and not (d / "git").exists():
        _os.symlink(g, d / "git")
    return str(d)


def t_lint_new_worktree():
    """[S1] `lumos lint-new --worktree --since <回合起點>`:只看工作樹上未提交、修改時間不早於起點的程式碼檔,基準是 HEAD 那一版。
    預期值來自計劃的預期值表與實驗 E4 到 E6、設計審 r1 可行性席 F1 實跑的改名鏈。
    翻紅釘:不看修改時間 → ②紅;改名不追舊路徑 → ⑤紅;`.lumos/` 不排除 → ⑫紅;git status 不帶 --no-optional-locks → ①索引那條紅。"""
    print("t_lint_new_worktree")
    import os as _os
    import shutil as _sh
    import subprocess as _sp
    import time as _t
    helper = Path(tempfile.mkdtemp(prefix="gctl-lwth-"))
    _lwt_fake_sg(helper)
    roots = []
    try:
        def mk(**kw):
            root, git = _lwt_repo(**kw)
            roots.append(root)
            return root, git

        def out(r):
            return r.stdout + r.stderr

        # ① 新增一處規則包告警(修改時間晚於起點)→ rc1、印檔:行、訊息、放行指令;.git/index 前後位元組相同(含只 touch 過的檔)
        root, git = mk()
        since = _t.time()
        _lwt_put(root, "app/Clean.kt", "package app\n\nimport kotlinx.coroutines.GlobalScope\n\nfun ok() {\n" + _LWT_BAD + "}\n", since + 5)
        _os.utime(root / "app" / "Old.kt", (since + 5, since + 5))      # 只 touch、內容沒變
        before = _lwt_index_sha(root)
        r = _lwt_run(root, helper, "--worktree", "--since", str(since))
        o = out(r)
        check("S1①新增一條 → rc1", r.returncode == 1, f"rc={r.returncode} {o[-800:]}")
        check("S1①印檔:行、訊息與放行指令", "app/Clean.kt:6" in o and "[API-9]" in o and "lint-waive" in o, o[-800:])
        check("S1①跑完 .git/index 位元組不變(含只 touch 過的檔)", _lwt_index_sha(root) == before, "")
        check("S1①只 touch 過、內容沒變的舊告警不算新增(只報一條)", o.count("[API-9]") == 1, o[-800:])

        # ② 修改時間早於回合起點的檔 → 不檢查
        root, git = mk()
        since = _t.time()
        _lwt_put(root, "app/Clean.kt", "package app\n\nfun ok() {\n" + _LWT_BAD + "}\n", since - 100)
        r = _lwt_run(root, helper, "--worktree", "--since", str(since))
        check("S1②修改時間早於起點 → 不檢查(rc0)", r.returncode == 0 and "no-files" in out(r), f"rc={r.returncode} {out(r)[-500:]}")

        # ③ 只動到 HEAD 已有告警的檔、沒新增 → rc0
        root, git = mk()
        since = _t.time()
        _lwt_put(root, "app/Old.kt", _LWT_OLD + "\nfun more() = 2\n", since + 5)
        r = _lwt_run(root, helper, "--worktree", "--since", str(since))
        check("S1③只動 HEAD 已有告警的檔 → rc0", r.returncode == 0 and "clean" in out(r), f"rc={r.returncode} {out(r)[-500:]}")

        # ④ 未追蹤與 A 狀態的新檔裡的告警算新增
        root, git = mk()
        since = _t.time()
        _lwt_put(root, "app/New1.kt", "package app\nfun n1() {\n" + _LWT_BAD + "}\n", since + 5)
        r = _lwt_run(root, helper, "--worktree", "--since", str(since))
        check("S1④未追蹤新檔的告警算新增", r.returncode == 1 and "app/New1.kt:3" in out(r), f"rc={r.returncode} {out(r)[-500:]}")
        git("add", "app/New1.kt")
        r = _lwt_run(root, helper, "--worktree", "--since", str(since))
        check("S1④A 狀態新檔的告警算新增", r.returncode == 1 and "app/New1.kt:3" in out(r), f"rc={r.returncode} {out(r)[-500:]}")

        # ⑤ 搬到別的目錄並改 package 行:git add -N 之後 R 在第二格(實驗 E6),以及沒告訴 git 的 ?? 加 D(同名唯一)
        root, git = mk()
        since = _t.time()
        _sh.copytree(root / "app", root / "feature", dirs_exist_ok=True)
        (root / "feature" / "Clean.kt").unlink()
        _lwt_put(root, "feature/Old.kt", _LWT_OLD.replace("package app", "package feature"), since + 5)
        git("add", "-N", "feature/Old.kt")
        (root / "app" / "Old.kt").unlink()
        st = git("--no-optional-locks", "status", "--porcelain=v1", "-z", "--untracked-files=all").stdout
        check("★前置★ S1⑤現場:R 在第二格", " R feature/Old.kt\0app/Old.kt\0" in st, repr(st))
        r = _lwt_run(root, helper, "--worktree", "--since", str(since))
        check("S1⑤搬目錄改 package(add -N、R 在第二格)→ 原有告警不算新增", r.returncode == 0, f"rc={r.returncode} {out(r)[-500:]}")
        root, git = mk()
        since = _t.time()
        _lwt_put(root, "feature/Old.kt", _LWT_OLD.replace("package app", "package feature"), since + 5)
        (root / "app" / "Old.kt").unlink()
        r = _lwt_run(root, helper, "--worktree", "--since", str(since))
        check("S1⑤搬目錄沒告訴 git(?? 加同名唯一的 D)→ 拿刪掉那支的 HEAD 當基準、不算新增", r.returncode == 0,
              f"rc={r.returncode} {out(r)[-500:]}")

        # ⑥ 兩段改名鏈:git mv、mv、git add -N → 追回 HEAD 的原檔(設計審 r1 可行性席 F1 實跑)
        root, git = mk()
        since = _t.time()
        (root / "b").mkdir()
        git("mv", "app/Old.kt", "b/Old.kt")
        (root / "b" / "Old.kt").rename(root / "b" / "Old2.kt")
        _lwt_put(root, "b/Old2.kt", _LWT_OLD.replace("package app", "package b"), since + 5)
        git("add", "-N", "b/Old2.kt")
        st = git("--no-optional-locks", "status", "--porcelain=v1", "-z", "--untracked-files=all").stdout
        check("★前置★ S1⑥現場:兩筆串起來的改名", "R  b/Old.kt\0app/Old.kt\0" in st and " R b/Old2.kt\0b/Old.kt\0" in st, repr(st))
        r = _lwt_run(root, helper, "--worktree", "--since", str(since), "--json")
        # 代碼審 r3 甲組起不跑 git status(會經內容過濾器),工作樹那一側的改名(要比內容相似度)認不出來:
        # 已暫存的那一段(HEAD 與索引同一物件)照樣認成改名,b/Old2.kt 換了檔名又改了內容 → 整支當新檔(多查,天花板 4)
        m6 = _lng_module()
        e6 = {p: (x, y, o) for x, y, p, o in (m6._lint_wt_changed(root) or [])}
        check("S1⑥已暫存的那段改名照樣認得(R b/Old.kt ← app/Old.kt)", e6.get("b/Old.kt", ("",))[0] == "R" and e6["b/Old.kt"][2] == "app/Old.kt", str(e6))
        check("S1⑥工作樹那段改名認不出 → 整支當新檔(擋,多查不漏查)", r.returncode == 1 and _lwt_json(r).get("status") == "blocked",
              f"rc={r.returncode} {out(r)[-500:]}")

        # ⑦ 改名鏈追不到原檔(新檔 add、mv、add -N → `A  x` 加 ` R y|x`)→ 整支當新檔、列 skipped
        root, git = mk()
        since = _t.time()
        _lwt_put(root, "app/X.kt", "package app\nfun x() {\n" + _LWT_BAD + "}\n", since + 5)
        git("add", "app/X.kt")
        (root / "app" / "X.kt").rename(root / "app" / "Y.kt")
        _os.utime(root / "app" / "Y.kt", (since + 5, since + 5))
        git("add", "-N", "app/Y.kt")
        r = _lwt_run(root, helper, "--worktree", "--since", str(since), "--json")
        j = _lwt_json(r)
        check("S1⑦追不到原檔 → 整支當新檔(擋)", r.returncode == 1 and any(c.get("file") == "app/Y.kt" for c in j.get("new") or []),
              f"rc={r.returncode} {out(r)[-600:]}")

        # ⑧ 三處 porcelain 解析改走新函式後跟改之前同輸出(舊實作照搬在這裡當對照)
        m = _lng_module()
        raw = "R  b/Foo.kt\0a/Foo.kt\0 R b/Foo2.kt\0b/Foo.kt\0?? n.kt\0 M m.kt\0A  add.kt\0 D gone.kt\0UU c.kt\0"

        def old_z_paths(o):
            parts = [x for x in o.split("\0") if x]
            paths, i = [], 0
            while i < len(parts):
                ent = parts[i]
                if len(ent) < 4:
                    i += 1
                    continue
                paths.append(ent[3:])
                i += 2 if (ent[0] in ("R", "C") or ent[1] in ("R", "C")) else 1
            return paths
        check("S1⑧_porcelain_z_paths 同輸出", m._porcelain_z_paths(raw) == old_z_paths(raw), str(m._porcelain_z_paths(raw)))
        ents = m._porcelain_v1_entries(raw)
        check("S1⑧新函式:R 在任一格都吃舊路徑、帶狀態碼", ents[:2] == [("R", " ", "b/Foo.kt", "a/Foo.kt"), (" ", "R", "b/Foo2.kt", "b/Foo.kt")]
              and ("?", "?", "n.kt", None) in ents and ("U", "U", "c.kt", None) in ents, str(ents))
        check("S1⑧新函式也吃位元組", m._porcelain_v1_entries(raw.encode("utf-8")) == ents, "")

        class _R:
            def __init__(self, out):
                self.returncode, self.stdout = 0, out
        rb = m._TG_RB_DIR
        raw_rb = (f"?? {rb}a.json\0A  {rb}b.json\0 A {rb}c.json\0 M {rb}d.json\0R  {rb}e.json\0{rb}old.json\0").encode("utf-8")
        old_lg, old_sha = m._lens_git, m._lens_full_sha
        try:
            m._lens_git = lambda *a, **k: _R(raw_rb)
            m._lens_full_sha = lambda root, ref, **_k: "h" * 40
            got = m._tg_rb_pending(Path("."), "h" * 40)
        finally:
            m._lens_git, m._lens_full_sha = old_lg, old_sha
        check("S1⑧_tg_rb_pending 同輸出(?? 與任一格 A 才算)", got == {f"{rb}a.json", f"{rb}b.json", f"{rb}c.json"}, str(got))
        hroot = Path(tempfile.mkdtemp(prefix="gctl-lwtho-"))
        roots.append(hroot)
        for f in ("src/a.py", "src/b.py", "src/new.py"):
            (hroot / f).parent.mkdir(parents=True, exist_ok=True)
            (hroot / f).write_text("x\n", encoding="utf-8")
        raw_h = "R  src/new.py\0src/old.py\0?? src/b.py\0 M src/a.py\0"
        try:
            m._lens_git = lambda root, *a, **k: _R(raw_h) if a[:1] == ("status",) else None
            got_h = m._handoff_files("改 `src/a.py`、`src/b.py`、`src/old.py`", hroot, hroot)
        finally:
            m._lens_git = old_lg
        states = {x["path"]: (x["state"], x["renamed_to"]) for x in got_h}
        check("S1⑧_handoff_files 同輸出(已改、未追蹤、已改名指向新路徑)",
              states == {"src/a.py": ("已改", None), "src/b.py": ("未追蹤", None), "src/old.py": ("已改名", "src/new.py")}, str(states))

        # ⑨ 檔名以 - 開頭照樣當檔案檢查
        root, git = mk()
        since = _t.time()
        _lwt_put(root, "-Dash.kt", "package app\nfun d() {\n" + _LWT_BAD + "}\n", since + 5)
        r = _lwt_run(root, helper, "--worktree", "--since", str(since))
        check("S1⑨檔名以 - 開頭照樣被檢查", r.returncode == 1 and "-Dash.kt:3" in out(r), f"rc={r.returncode} {out(r)[-500:]}")

        # ⑩ 合併衝突中的檔(stash 套回衝突:有 UU 但沒有 MERGE_HEAD)→ 列成沒檢查
        root, git = mk()
        _lwt_put(root, "app/Clean.kt", "package app\n\nfun ok() = 2\n", _t.time())
        git("stash")
        _lwt_put(root, "app/Clean.kt", "package app\n\nfun ok() = 3\n", _t.time())
        git("commit", "-qam", "c3", "--no-verify")
        git("stash", "pop")
        st = git("--no-optional-locks", "status", "--porcelain=v1", "-z").stdout
        check("★前置★ S1⑩現場:UU 衝突、沒有 MERGE_HEAD", "UU app/Clean.kt" in st and not (root / ".git" / "MERGE_HEAD").exists(), repr(st))
        r = _lwt_run(root, helper, "--worktree", "--since", "0", "--json")
        j = _lwt_json(r)
        check("S1⑩衝突中的檔列成沒檢查", any("app/Clean.kt" in str(s) and "衝突" in str(s) for s in j.get("skipped") or [])
              and "衝突" in out(r), str(j.get("skipped")) + out(r)[-300:])

        # ⑪ 合併或 rebase 進行中 → rc3
        root, git = mk()
        git("checkout", "-q", "-b", "side")
        _lwt_put(root, "app/Side.kt", "package app\n", _t.time())
        git("add", "-A")
        git("commit", "-qm", "side", "--no-verify")
        git("checkout", "-q", "main")
        git("merge", "--no-commit", "--no-ff", "side")
        check("★前置★ S1⑪現場:MERGE_HEAD 在", (root / ".git" / "MERGE_HEAD").exists(), "")
        r = _lwt_run(root, helper, "--worktree", "--since", "0")
        check("S1⑪合併進行中 → rc3 並講原因", r.returncode == 3 and "合併" in out(r), f"rc={r.returncode} {out(r)[-500:]}")
        git("merge", "--abort")
        (root / ".git" / "rebase-merge").mkdir()
        r = _lwt_run(root, helper, "--worktree", "--since", "0")
        check("S1⑪rebase 進行中 → rc3", r.returncode == 3 and "rebase" in out(r), f"rc={r.returncode} {out(r)[-500:]}")

        # ⑫ .lumos/ 底下的檔不掃(含新增告警閘的快照暫存)
        root, git = mk()
        since = _t.time()
        _lwt_put(root, ".lumos/lintbase-x/head/app/Z.kt", "fun z() {\n" + _LWT_BAD + "}\n", since + 5)
        r = _lwt_run(root, helper, "--worktree", "--since", str(since))
        check("S1⑫.lumos/ 底下的檔不掃", r.returncode == 0 and "no-files" in out(r), f"rc={r.returncode} {out(r)[-500:]}")

        # ⑬ 碰過的檔超過 50 支 → rc3、印留給推送前閘
        root, git = mk()
        since = _t.time()
        for i in range(51):
            _lwt_put(root, f"app/M{i}.kt", f"package app\nfun m{i}() = {i}\n", since + 5)
        r = _lwt_run(root, helper, "--worktree", "--since", str(since))
        check("S1⑬超過 50 支 → rc3、留給推送前閘", r.returncode == 3 and "留給推送前閘" in out(r), f"rc={r.returncode} {out(r)[-500:]}")

        # ⑭ 沒裝 ast-grep → rc3、印「沒裝 ast-grep」
        root, git = mk()
        since = _t.time()
        _lwt_put(root, "app/New1.kt", "package app\nfun n1() {\n" + _LWT_BAD + "}\n", since + 5)
        r = _lwt_run(root, helper, "--worktree", "--since", str(since), path=_lwt_nogit_path(helper))
        check("S1⑭沒裝工具 → rc3、印沒裝 ast-grep", r.returncode == 3 and "沒裝 ast-grep" in out(r), f"rc={r.returncode} {out(r)[-500:]}")

        # ⑮ 宣告的命令全不在白名單 → rc3(不是 clean)
        fake_py = _lng_fake_linter(helper, "fake_kt.py", [["GlobalScope.launch", "R1", "x"]])
        root, git = mk(cmds=[fake_py])
        since = _t.time()
        _lwt_put(root, "app/New1.kt", "package app\nfun n1() {\n" + _LWT_BAD + "}\n", since + 5)
        r = _lwt_run(root, helper, "--worktree", "--since", str(since))
        check("S1⑮命令全不在白名單 → rc3、講工作樹模式不跑", r.returncode == 3 and "工作樹模式不跑" in out(r), f"rc={r.returncode} {out(r)[-500:]}")

        # ⑯ 宣告檔不乾淨 → rc3;只 touch 過內容不變照常檢查(實驗 E5)
        def dirty_case(label, prep):
            root, git = mk()
            since = _t.time()
            _lwt_put(root, "app/New1.kt", "package app\nfun n1() {\n" + _LWT_BAD + "}\n", since + 5)
            prep(root, git)
            r = _lwt_run(root, helper, "--worktree", "--since", str(since))
            check(f"S1⑯{label} → rc3、講宣告檔不乾淨", r.returncode == 3 and "宣告檔" in out(r), f"rc={r.returncode} {out(r)[-500:]}")

        def lint_untracked(root, git):
            git("rm", "-q", "--cached", ".lumos/lint.json")
            git("commit", "-qm", "untrack", "--no-verify")
        dirty_case(".lumos/lint.json 不在 HEAD", lint_untracked)
        dirty_case(".lumos/config.json 未追蹤", lambda root, git: (root / ".lumos" / "config.json").write_text("{}", encoding="utf-8"))

        def cfg_ignored(root, git):
            (root / ".lumos" / "config.json").write_text("{}", encoding="utf-8")
            with open(root / ".git" / "info" / "exclude", "a", encoding="utf-8") as fh:
                fh.write(".lumos/config.json\n")
        dirty_case(".lumos/config.json 被忽略", cfg_ignored)
        dirty_case(".lumos/lint.json 有修改", lambda root, git: _lng_declare(root, [_lwt_sg_cmd(), "echo x"], ext="kt"))
        root, git = mk()
        since = _t.time()
        _lwt_put(root, "app/New1.kt", "package app\nfun n1() {\n" + _LWT_BAD + "}\n", since + 5)
        _os.utime(root / ".lumos" / "lint.json", (since + 9, since + 9))
        before = _lwt_index_sha(root)
        r = _lwt_run(root, helper, "--worktree", "--since", str(since))
        check("S1⑯宣告檔只 touch 過、內容不變 → 照常檢查", r.returncode == 1, f"rc={r.returncode} {out(r)[-500:]}")
        check("S1⑯宣告檔只 touch 過 → 索引照樣不被改寫", _lwt_index_sha(root) == before, "")

        # ⑰ 沒有 HEAD → rc3
        root, git = _lng_repo("gctl-lwt-")
        roots.append(root)
        _lng_declare(root, [_lwt_sg_cmd()], ext="kt")
        _lwt_put(root, "app/New1.kt", "fun n1() {\n" + _LWT_BAD + "}\n", _t.time() + 5)
        r = _lwt_run(root, helper, "--worktree", "--since", "0")
        check("S1⑰沒有 HEAD → rc3", r.returncode == 3 and "HEAD" in out(r), f"rc={r.returncode} {out(r)[-500:]}")

        # ⑱ 參數錯 → rc2
        root, git = mk()
        for args, label in ((("--diff", "HEAD~1..HEAD", "--worktree"), "--diff 與 --worktree 都給"),
                            ((), "兩個都沒給"),
                            (("--diff", "main..HEAD", "--since", "1"), "--since 沒配 --worktree"),
                            (("--diff", "main..HEAD", "--pgid-file", str(helper / "p")), "--pgid-file 沒配 --worktree")):
            r = _lwt_run(root, helper, *args)
            check(f"S1⑱{label} → rc2", r.returncode == 2, f"rc={r.returncode} {out(r)[-300:]}")

        # ⑲ CI 有真的 ast-grep 時,照範本命令真跑一次(本機沒有就只印沒驗到)
        real = _ktpack_sg()
        if real and Path(real).name == "ast-grep":
            root, git = mk()
            since = _t.time()
            _lwt_put(root, "app/Clean.kt", "package app\n\nimport kotlinx.coroutines.GlobalScope\n\nfun ok() {\n" + _LWT_BAD + "}\n", since + 5)
            r = _lwt_run(root, helper, "--worktree", "--since", str(since),
                         path=str(Path(real).parent) + _os.pathsep + _lwt_nogit_path(helper))
            check("S1⑲真的 ast-grep:新增一處 GlobalScope.launch → rc1、帶型錄編號", r.returncode == 1 and "[API-9]" in out(r),
                  f"rc={r.returncode} {out(r)[-600:]}")
        else:
            print("  (本機沒有 ast-grep,⑲真跑那段沒驗到;CI 裝了 0.51.1 會跑)")
    finally:
        _sh.rmtree(helper, ignore_errors=True)
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_lint_new_worktree_json():
    """[S2] `--worktree --json`:stdout 最後一行是 JSON(status、全部新增告警不受 20 條上限、批次雜湊);
    同一指紋多出一處換雜湊、順序不同同一批同雜湊;工作樹檢查本身不寫治理帳;--record-stop-block 只寫一筆 stop-lint、rc0,
    跟 --diff 或 --worktree 一起給 rc2。預期值:預期值表 S2 那列(25 條 → new 25、total 25、人讀只列 20)。"""
    print("t_lint_new_worktree_json")
    import shutil as _sh
    import time as _t
    helper = Path(tempfile.mkdtemp(prefix="gctl-lwtjh-"))
    _lwt_fake_sg(helper)
    root, git = _lwt_repo()
    try:
        since = _t.time()
        body = "package app\nimport kotlinx.coroutines.GlobalScope\n" + "".join(
            f"fun f{i}() {{\n    GlobalScope.launch {{ work{i}() }}\n}}\n" for i in range(25))
        _lwt_put(root, "app/Many.kt", body, since + 5)
        r = _lwt_run(root, helper, "--worktree", "--since", str(since), "--json")
        j = _lwt_json(r)
        check("S2 stdout 最後一行是 JSON、狀態 blocked", j.get("status") == "blocked" and r.returncode == 1, (r.stdout + r.stderr)[-600:])
        check("S2 JSON 的 new 有 25 條、total 25(不受 20 條上限)", len(j.get("new") or []) == 25 and j.get("total") == 25,
              f"{len(j.get('new') or [])} {j.get('total')}")
        shown = [ln for ln in r.stderr.splitlines() if "app/Many.kt:" in ln]
        check("S2 人讀輸出(stderr)只列 20 條", len(shown) == 20, str(len(shown)))
        c0 = (j.get("new") or [{}])[0]
        check("S2 每條帶 file、line、rule、message、fp、waive_cmd", all(k in c0 for k in ("file", "line", "rule", "message", "fp", "waive_cmd"))
              and c0["waive_cmd"].startswith("lumos lint-waive " + c0["fp"]), str(c0))
        b1 = j.get("batch")
        check("S2 批次雜湊是 16 碼十六進位", isinstance(b1, str) and len(b1) == 16 and all(ch in "0123456789abcdef" for ch in b1), str(b1))
        check("S2 工作樹檢查本身不寫治理帳", _lnc_gov(root) == [], str(_lnc_gov(root))[:300])
        # 同一指紋多出一處 → 換雜湊(同一行字複製一份,指紋相同、次數多一)
        _lwt_put(root, "app/Many.kt", body + "fun f0() {\n    GlobalScope.launch { work0() }\n}\n", since + 6)
        j2 = _lwt_json(_lwt_run(root, helper, "--worktree", "--since", str(since), "--json"))
        fps = [c["fp"] for c in j2.get("new") or []]
        check("★前置★ S2 多出的那處跟既有一條同指紋", len(fps) == 26 and len(set(fps)) == 25, f"{len(fps)} {len(set(fps))}")
        check("S2 同一指紋多出一處 → 換批次雜湊", j2.get("batch") and j2.get("batch") != b1, f"{b1} {j2.get('batch')}")
        m = _lng_module()
        new = [{"key": k} for k in ("b", "a", "c", "a")]
        check("S2 順序不同的同一批 → 同一個雜湊", m._lint_new_batch(new) == m._lint_new_batch(list(reversed(new))), "")
        check("S2 次數不同 → 雜湊不同", m._lint_new_batch(new) != m._lint_new_batch(new[:3]), "")
        # --record-stop-block:只寫一筆 stop-lint、rc0
        rr = _lwt_run(root, helper, "--record-stop-block", b1, "--count", "25", "--prompt", "p-1")
        evs = _lnc_gov(root, "stop-lint")
        check("S2 --record-stop-block 寫一筆 stop-lint、rc0", rr.returncode == 0 and len(evs) == 1 and _lnc_gov(root) == evs,
              f"rc={rr.returncode} {rr.stderr[-300:]} {evs}")
        check("S2 帳裡帶批次、條數、回合編號", evs and b1 in str(evs[0]) and "25" in str(evs[0]) and "p-1" in str(evs[0]), str(evs))
        for extra in (("--diff", "main..HEAD"), ("--worktree",)):
            rr = _lwt_run(root, helper, "--record-stop-block", b1, "--count", "1", "--prompt", "p", *extra)
            check(f"S2 --record-stop-block 跟 {extra[0]} 一起給 → rc2", rr.returncode == 2, f"rc={rr.returncode}")
        check("S2 rc2 的那幾次沒有多記帳", len(_lnc_gov(root, "stop-lint")) == 1, str(_lnc_gov(root, "stop-lint")))
    finally:
        _sh.rmtree(helper, ignore_errors=True)
        _sh.rmtree(root, ignore_errors=True)


def t_lint_new_worktree_allowlist():
    """[S3] 工作樹模式的自動執行白名單(寫死在 lumos):照範本的 ast-grep 命令通過、送進 shell 的命令不含 `$`;
    其餘每一種繞法都不通過。預期值:實驗 E7(字串前綴擋不住 `..` 與符號連結,真實路徑擋得住)、預期值表 S3 三列。
    翻紅釘:改成字串前綴比對 → ..與符號連結那兩條紅;不擋 -U → 那條紅。"""
    print("t_lint_new_worktree_allowlist")
    import os as _os
    import shlex as _shlex
    import shutil as _sh
    import time as _t
    m = _lng_module()
    base = Path(tempfile.mkdtemp(prefix="gctl-lwta-"))
    home = base / "home"
    root = home / "harness" / "lumos-toolchain"
    (root / "configs" / "ast-grep" / "kotlin-android").mkdir(parents=True)
    cfg = root / "configs" / "ast-grep" / "kotlin-android" / "sgconfig.yml"
    cfg.write_text("ruleDirs: []\n", encoding="utf-8")
    outside = base / "proj"
    outside.mkdir()
    (outside / "sgconfig.yml").write_text("ruleDirs: []\n", encoding="utf-8")
    _os.symlink(outside, root / "configs" / "ast-grep" / "evil")
    old_home = _os.environ.get("HOME")
    _os.environ["HOME"] = str(home)
    try:
        good = "ast-grep scan --config $HOME/harness/lumos-toolchain/configs/ast-grep/kotlin-android/sgconfig.yml --format sarif {LINT_FILES} > {LINT_SARIF_OUT}"
        got, why = m._lint_wt_allow(good, root)
        real = _os.path.realpath(str(cfg))
        check("S3 範本命令(工具鏈根就在那裡)通過", got is not None, str(why))
        check("S3 送進 shell 的命令不含 $、設定檔換成引號包好的真實路徑", got is not None and "$" not in got and _shlex.quote(real) in got, str(got))
        check("S3 通過的命令保留佔位符(之後才換成檔名)", got is not None and "{LINT_FILES}" in got and "> {LINT_SARIF_OUT}" in got, str(got))
        got2, _w = m._lint_wt_allow("ast-grep scan --config ${HOME}/harness/lumos-toolchain/configs/ast-grep/kotlin-android/sgconfig.yml {LINT_FILES_CSV} --json=stream > {LINT_SARIF_OUT}", root)
        check("S3 ${HOME} 開頭、{LINT_FILES_CSV}、--json=值 也通過", got2 is not None, str(_w))
        got3, _w = m._lint_wt_allow(f"ast-grep scan -c {_shlex.quote(str(cfg))} --format sarif --filter kt-x {{LINT_FILES}} > {{LINT_SARIF_OUT}}", root)
        check("S3 絕對路徑、-c、--filter 通過", got3 is not None, str(_w))
        bad = {
            "--config 是相對路徑": "ast-grep scan --config sgconfig.yml --format sarif {LINT_FILES} > {LINT_SARIF_OUT}",
            "含 .. 落到 configs/ast-grep 外": f"ast-grep scan --config $HOME/harness/lumos-toolchain/configs/ast-grep/../../../../proj/sgconfig.yml {{LINT_FILES}} > {{LINT_SARIF_OUT}}",
            "經符號連結指到外面": "ast-grep scan --config $HOME/harness/lumos-toolchain/configs/ast-grep/evil/sgconfig.yml {LINT_FILES} > {LINT_SARIF_OUT}",
            "第一個詞是 sg": f"sg scan --config {cfg} {{LINT_FILES}} > {{LINT_SARIF_OUT}}",
            "第一個詞是 bash": f"bash -c 'ast-grep scan --config {cfg} {{LINT_FILES}}' > {{LINT_SARIF_OUT}}",
            "第一個詞是 ./ast-grep": f"./ast-grep scan --config {cfg} {{LINT_FILES}} > {{LINT_SARIF_OUT}}",
            "帶 -U": f"ast-grep scan --config {cfg} -U {{LINT_FILES}} > {{LINT_SARIF_OUT}}",
            "帶 --update-all": f"ast-grep scan --config {cfg} --update-all {{LINT_FILES}} > {{LINT_SARIF_OUT}}",
            "帶 -i": f"ast-grep scan --config {cfg} -i {{LINT_FILES}} > {{LINT_SARIF_OUT}}",
            "帶 --custom-languages": f"ast-grep scan --config {cfg} --custom-languages x {{LINT_FILES}} > {{LINT_SARIF_OUT}}",
            "-U 藏在 --filter 的值裡": f"ast-grep scan --config {cfg} --filter -U {{LINT_FILES}} > {{LINT_SARIF_OUT}}",
            "--update-all 藏在 --globs 的值裡": f"ast-grep scan --config {cfg} --globs --update-all {{LINT_FILES}} > {{LINT_SARIF_OUT}}",
            "沒給 --config": "ast-grep scan --format sarif {LINT_FILES} > {LINT_SARIF_OUT}",
            "給兩個 --config": f"ast-grep scan --config {cfg} -c {cfg} {{LINT_FILES}} > {{LINT_SARIF_OUT}}",
            "$HOME 在 --config 值開頭以外": f"ast-grep scan --config {cfg} --filter $HOME {{LINT_FILES}} > {{LINT_SARIF_OUT}}",
            "--config 值裡第二個 $": "ast-grep scan --config $HOME/harness/$X/sgconfig.yml {LINT_FILES} > {LINT_SARIF_OUT}",
            "含 ;": f"ast-grep scan --config {cfg} {{LINT_FILES}} > {{LINT_SARIF_OUT}}; touch /tmp/x",
            "含 >>": f"ast-grep scan --config {cfg} {{LINT_FILES}} >> {{LINT_SARIF_OUT}}",
            "第二個 >": f"ast-grep scan --config {cfg} {{LINT_FILES}} > {{LINT_SARIF_OUT}} > /tmp/x",
            "含 *": f"ast-grep scan --config {cfg} --globs *.kt {{LINT_FILES}} > {{LINT_SARIF_OUT}}",
            "含換行": f"ast-grep scan --config {cfg} {{LINT_FILES}} > {{LINT_SARIF_OUT}}\ntouch /tmp/x",
            "第二個詞不是 scan": f"ast-grep run --config {cfg} {{LINT_FILES}} > {{LINT_SARIF_OUT}}",
            "沒有 > {LINT_SARIF_OUT}": f"ast-grep scan --config {cfg} {{LINT_FILES}}",
        }
        for label, cmd in bad.items():
            g, w = m._lint_wt_allow(cmd, root)
            check(f"S3 {label} → 不通過、有原因", g is None and bool(w), f"{g!r} {w!r}")
        # 大小寫(macOS 預設不分大小寫):宣告寫 Harness、實際目錄 harness → 不通過;不分大小寫的檔案系統上另印大小寫那句
        case_cmd = "ast-grep scan --config $HOME/Harness/lumos-toolchain/configs/ast-grep/kotlin-android/sgconfig.yml {LINT_FILES} > {LINT_SARIF_OUT}"
        g, w = m._lint_wt_allow(case_cmd, root)
        check("S3 宣告路徑大小寫跟工具鏈實際目錄不同 → 不通過", g is None, str(g))
        if (home / "Harness").exists():      # 不分大小寫的檔案系統
            check("S3 大小寫那句原因", "大小寫" in str(w), str(w))
        # .lumos/config.json 寫任何鍵都放寬不了:把假的 python 檢查器宣告進來、設定檔塞各種鍵 → 照樣不跑(rc3)
        helper = base / "helper"
        helper.mkdir()
        _lwt_fake_sg(helper)
        fake_py = _lng_fake_linter(helper, "fake_kt.py", [["GlobalScope.launch", "R1", "x"]])
        repo, git = _lwt_repo(cmds=[fake_py], cfg={"lint_new": {"gate": "block", "allow": ["python"], "worktree_allow": [fake_py],
                                                                "allowlist": "*"}, "lint_new_worktree": {"allow": "all"}})
        try:
            since = _t.time()
            _lwt_put(repo, "app/New1.kt", "fun n1() {\n" + _LWT_BAD + "}\n", since + 5)
            _os.environ["HOME"] = old_home or ""
            r = _lwt_run(repo, helper, "--worktree", "--since", str(since))
            check("S3 .lumos/config.json 寫任何鍵都放寬不了", r.returncode == 3 and "工作樹模式不跑" in (r.stdout + r.stderr),
                  f"rc={r.returncode} {(r.stdout + r.stderr)[-400:]}")
        finally:
            _sh.rmtree(repo, ignore_errors=True)
    finally:
        if old_home is None:
            _os.environ.pop("HOME", None)
        else:
            _os.environ["HOME"] = old_home
        _sh.rmtree(base, ignore_errors=True)


def t_lint_new_worktree_sigterm():
    """[S4] 工作樹模式的 lint-new 跑檢查工具時收到 SIGTERM:收掉登記過的工具群組、刪快照目錄、印「被中止」、rc3;
    開工具到登記完成之間收到的 SIGTERM 等登記完才處理、那支工具照樣被收掉;工具結束後從 --pgid-file 拿掉。
    預期值:預期值表 S4(睡 30 秒的假工具、第 1 秒送 SIGTERM)。翻紅釘:拿掉 pthread_sigmask → ②紅;處理器不殺登記的群組 → ①紅。"""
    print("t_lint_new_worktree_sigterm")
    import json as _j
    import os as _os
    import shutil as _sh
    import signal as _sig
    import subprocess as _sp
    import time as _t

    def alive(pg):
        try:
            _os.killpg(pg, 0)
            return True
        except (ProcessLookupError, PermissionError, OSError):
            return False
    helper = Path(tempfile.mkdtemp(prefix="gctl-lwtsh-"))
    _lwt_fake_sg(helper)
    root, git = _lwt_repo()
    tool_pgs = []
    try:
        # ① 整支跑:假工具睡 30 秒,看到它開了就送 SIGTERM
        since = _t.time()
        _lwt_put(root, "app/New1.kt", "fun n1() {\n" + _LWT_BAD + "}\n", since + 5)
        log = helper / "sg.jsonl"
        pgf = helper / "pgids"
        e = dict(_os.environ, PATH=str(helper / "bin") + _os.pathsep + _os.environ.get("PATH", ""),
                 FAKE_SG_SLEEP="30", FAKE_SG_LOG=str(log))
        p = _sp.Popen([sys.executable, GRAPHCTL, "lint-new", "--worktree", "--since", str(since), "--pgid-file", str(pgf),
                       "--repo", str(root)], cwd=str(root), stdout=_sp.PIPE, stderr=_sp.PIPE, text=True, env=e)
        t0 = _t.monotonic()
        while _t.monotonic() - t0 < 60 and not (log.is_file() and log.read_text(encoding="utf-8").strip()):
            _t.sleep(0.05)
        rows = [_j.loads(ln) for ln in log.read_text(encoding="utf-8").splitlines() if ln.strip()] if log.is_file() else []
        tool_pgs = [rw["pgid"] for rw in rows]
        check("★前置★ S4①假工具開起來了", bool(tool_pgs), "")
        listed = [int(x) for x in pgf.read_text(encoding="utf-8").split()] if pgf.is_file() else []
        check("S4①工具開著時群組編號登記在 --pgid-file", bool(tool_pgs) and tool_pgs[0] in listed, f"{tool_pgs} {listed}")
        p.send_signal(_sig.SIGTERM)
        try:
            so, se = p.communicate(timeout=20)
        except _sp.TimeoutExpired:
            p.kill()
            so, se = p.communicate()
        _t.sleep(0.2)
        check("S4① rc3、印被中止", p.returncode == 3 and "被中止" in (so + se), f"rc={p.returncode} {(so + se)[-400:]}")
        check("S4①工具群組已不存在", tool_pgs and not any(alive(g) for g in tool_pgs), str(tool_pgs))
        check("S4①快照目錄已刪", not list((root / ".lumos").glob("lintbase-*")), str(list((root / ".lumos").glob("*"))))
        # ② 開工具到登記完成之間收到 SIGTERM:在程序內造(開完程序、登記之前就對自己送 SIGTERM)
        out_f = helper / "child.json"
        child = f'''
import sys, os, signal, subprocess, json
from importlib.machinery import SourceFileLoader
import importlib.util as U
spec = U.spec_from_file_location("lng", {GRAPHCTL!r}, loader=SourceFileLoader("lng", {GRAPHCTL!r}))
m = U.module_from_spec(spec); spec.loader.exec_module(m)
m._lint_wt_begin({str(helper / "pg2")!r})
orig = subprocess.Popen
class P(orig):
    def __init__(s, *a, **k):
        super().__init__(*a, **k)
        json.dump({{"pid": s.pid}}, open({str(out_f)!r}, "w"))
        os.kill(os.getpid(), signal.SIGTERM)
subprocess.Popen = P
p = m._lint_spawn("sleep 30", ".")
m._lint_wt_end()
'''
        r2 = _sp.run([sys.executable, "-c", child], capture_output=True, text=True, timeout=60)
        _t.sleep(0.2)
        pid2 = _j.loads(out_f.read_text(encoding="utf-8"))["pid"] if out_f.is_file() else None
        if pid2:
            tool_pgs.append(pid2)
        check("★前置★ S4②程序內造的空窗:工具開出來了", pid2 is not None, r2.stderr[-300:])
        check("S4②空窗裡收到的 SIGTERM 等登記完才處理、那支工具照樣被收掉(rc3、群組不在)",
              r2.returncode == 3 and pid2 is not None and not alive(pid2), f"rc={r2.returncode} {r2.stderr[-300:]}")
        # ③ 工具正常結束 → 從 --pgid-file 拿掉
        pgf.unlink(missing_ok=True)
        r3 = _lwt_run(root, helper, "--worktree", "--since", str(since), "--pgid-file", str(pgf))
        left = pgf.read_text(encoding="utf-8").split() if pgf.is_file() else []
        check("S4③工具結束後從 --pgid-file 拿掉", r3.returncode == 1 and left == [], f"rc={r3.returncode} {left}")
    finally:
        for g in tool_pgs:
            try:
                _os.killpg(g, _sig.SIGKILL)
            except OSError:
                pass
        _sh.rmtree(helper, ignore_errors=True)
        _sh.rmtree(root, ignore_errors=True)


def t_lint_new_budget_flag():
    """[S13] `--budget`:工作樹模式單條命令保底是程式常數 1 秒(設定檔 per_cmd_floor_sec 30 不影響)、預算從指令一開始起算;
    --diff 模式照舊 30 秒保底;--budget 覆寫 budget_sec 兩種模式都生效;0、負數、不是數字 rc2;收工鉤子收到 rc2 印「重跑安裝」不擋。
    預期值:預期值表 S13 兩列(設計審前掃 ③)。"""
    print("t_lint_new_budget_flag")
    import os as _os
    import shutil as _sh
    import time as _t
    helper = Path(tempfile.mkdtemp(prefix="gctl-lwtbh-"))
    _lwt_fake_sg(helper)
    root, git = _lwt_repo(cfg={"lint_new": {"per_cmd_floor_sec": 30}})
    try:
        since = _t.time()
        _lwt_put(root, "app/New1.kt", "fun n1() {\n" + _LWT_BAD + "}\n", since + 5)
        r = _lwt_run(root, helper, "--worktree", "--since", str(since), "--budget", "5", "--json")
        j = _lwt_json(r)
        check("S13 工作樹模式 --budget 5、設定檔保底 30 → 命令照跑(不是 not-checked)", j.get("status") == "blocked" and r.returncode == 1,
              f"rc={r.returncode} {(r.stdout + r.stderr)[-400:]}")
        m = _lng_module()
        seen = {}

        def fake_verdict(repo_root, diff_range, deadline=None, **kw):
            seen["left"] = deadline - _t.monotonic() if deadline else None
            seen["kw"] = kw
            return {"status": "clean", "new": [], "warnings": [], "reason": "x"}
        old = m._lint_new_verdict
        m._lint_new_verdict = fake_verdict
        try:
            import contextlib as _cl
            import io as _io
            with _cl.redirect_stdout(_io.StringIO()), _cl.redirect_stderr(_io.StringIO()):
                t_call = _t.monotonic()
                m.cmd_lint_new(diff_range="main..HEAD", repo=str(root), budget="700")
                d_left = seen.get("left")
                m.cmd_lint_new(worktree=True, since=str(since), repo=str(root), budget="400")
                w_left = seen.get("left")
                m.cmd_lint_new(diff_range="main..HEAD", repo=str(root))
                n_left = seen.get("left")
        finally:
            m._lint_new_verdict = old
        check("S13 --diff 模式 --budget 覆寫 budget_sec", d_left is not None and 600 < d_left <= 700, str(d_left))
        check("S13 --worktree 模式 --budget 覆寫 budget_sec", w_left is not None and 300 < w_left <= 400, str(w_left))
        check("S13 不給 --budget 照設定檔(預設 300)", n_left is not None and 200 < n_left <= 300, str(n_left))
        check("S13 預算從指令一開始起算(不是從判定函式開始)", d_left is not None and d_left <= 700 and t_call > 0, str(d_left))
        # --diff 模式保底照舊 30 秒:預算 5 秒時那條命令沒跑到
        git("checkout", "-q", "-b", "feat")
        git("add", "-A")
        git("commit", "-qm", "two", "--no-verify")
        v = m._lint_new_verdict(root, "main..feat", deadline=_t.monotonic() + 5)
        check("S13 --diff 模式保底照舊 30 秒(預算 5 秒 → 時間預算沒跑到)", any(u.get("kind") == "budget" for u in v.get("undone") or []),
              str(v.get("undone")))
        for bad in ("0", "-1", "abc"):
            r = _lwt_run(root, helper, "--worktree", "--since", str(since), "--budget", bad)
            check(f"S13 --budget {bad} → rc2", r.returncode == 2, f"rc={r.returncode}")
        # 收工鉤子收到 lint-new 的 rc2:印重跑安裝、不擋
        env, home, repo2, lbin = _slh_env(helper / "hookcase")
        _slh_plan(helper / "hookcase", {"lint": {"rc": 2, "stdout": "", "stderr": "usage"}})
        _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": "s13", "prompt_id": "p13", "cwd": str(repo2)}, env)
        r = _slh_run({"hook_event_name": "Stop", "session_id": "s13", "prompt_id": "p13", "cwd": str(repo2), "stop_hook_active": False}, env)
        check("S13 鉤子收到 rc2 → stderr 印重跑安裝、不擋", "重跑安裝" in r.stderr and '"block"' not in r.stdout, f"{r.stdout[-200:]} {r.stderr[-300:]}")
    finally:
        _sh.rmtree(helper, ignore_errors=True)
        _sh.rmtree(root, ignore_errors=True)


_SLH_HOOK = Path(GRAPHCTL).resolve().parent / "hooks" / "claude" / "stop-lint-hook.py"


def _slh_env(base, real_lumos=False, lint_text=None):
    """收工寫法檢查鉤子的測試現場:base/home(假家目錄)、base/repo(git 專案,.lumos/lint.json 預設帶 ast-grep 字樣、docs/ 在)、
    base/lbin/lumos(假 lumos;real_lumos=True 時改成指向真 lumos 的連結,假 ast-grep 放在 PATH)→ (env, home, repo, lbin)。"""
    import os as _os
    import subprocess as _sp
    base = Path(base)
    home, repo, lbin = base / "home", base / "repo", base / "lbin"
    for d in (home, repo, lbin):
        d.mkdir(parents=True, exist_ok=True)
    _os.chmod(lbin, 0o755)
    if not (repo / ".git").exists():
        _sp.run(["git", "init", "-q", str(repo)], capture_output=True)
        (repo / ".lumos").mkdir(exist_ok=True)
        (repo / ".lumos" / "lint.json").write_text(lint_text if lint_text is not None else
                                                   '{"kt": ["ast-grep scan --config x {LINT_FILES} > {LINT_SARIF_OUT}"]}', encoding="utf-8")
        (repo / "docs").mkdir(exist_ok=True)
    lp = lbin / "lumos"
    if real_lumos:
        if not lp.exists():
            _os.symlink(Path(GRAPHCTL).resolve(), lp)
    else:
        lp.write_text(f"#!{sys.executable}\n" + r'''
import sys, os, json, time, signal, subprocess
argv = sys.argv[1:]
base = os.environ["FAKE_LUMOS_DIR"]
with open(os.path.join(base, "calls.jsonl"), "a", encoding="utf-8") as fh:
    fh.write(json.dumps({"argv": argv, "pid": os.getpid(), "pgid": os.getpgid(0)}) + "\n")
try:
    plan = json.load(open(os.path.join(base, "plan.json"), encoding="utf-8"))
except OSError:
    plan = {}
spec = plan.get("record", {"rc": 0}) if "--record-stop-block" in argv else plan.get("lint", {"rc": 0})
hang = spec.get("hang")
if hang:
    pgf = argv[argv.index("--pgid-file") + 1]
    tool = subprocess.Popen(["/bin/sleep", "60"], start_new_session=True)
    with open(pgf, "a", encoding="utf-8") as fh:
        fh.write(f"{tool.pid}\n")
    json.dump({"tool": tool.pid, "lint": os.getpid()}, open(os.path.join(base, "hang.json"), "w"))
    if hang == "ignore":
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
    else:
        signal.signal(signal.SIGTERM, lambda *a: os._exit(3))
    time.sleep(120)
sys.stdout.write(spec.get("stdout", ""))
sys.stderr.write(spec.get("stderr", ""))
sys.exit(spec.get("rc", 0))
''', encoding="utf-8")
        _os.chmod(lp, 0o755)
    env = dict(_os.environ, HOME=str(home), FAKE_LUMOS_DIR=str(base))
    env["PATH"] = str(lbin) + _os.pathsep + env.get("PATH", "")
    for k in ("CLAUDE_PROJECT_DIR", "LUMOS_STOP_LINT_OFF", "LUMOS_STOP_BLOCK_OFF", "LUMOS_HOME"):
        env.pop(k, None)
    return env, home, repo, lbin


def _slh_plan(base, plan):
    import json as _j
    (Path(base) / "plan.json").write_text(_j.dumps(plan, ensure_ascii=False), encoding="utf-8")
    (Path(base) / "calls.jsonl").unlink(missing_ok=True)


def _slh_calls(base):
    import json as _j
    p = Path(base) / "calls.jsonl"
    return [_j.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()] if p.is_file() else []


def _slh_run(payload, env, args=("--budget", "30"), timeout=90, pre=None):
    """跑一次鉤子(子程序,stdin 給 payload)。pre:在 python 啟動時先執行的一段程式(拿來量有沒有匯入共用模組)。"""
    import json as _j
    import subprocess as _sp
    cmd = [sys.executable, str(_SLH_HOOK), *args]
    if pre:
        cmd = [sys.executable, "-c", pre, str(_SLH_HOOK), *args]
    return _sp.run(cmd, input=_j.dumps(payload, ensure_ascii=False) if not isinstance(payload, str) else payload,
                   capture_output=True, text=True, env=env, timeout=timeout, cwd=payload.get("cwd") if isinstance(payload, dict) else None)


def _slh_block(r):
    import json as _j
    for ln in reversed((r.stdout or "").strip().splitlines()):
        try:
            d = _j.loads(ln)
        except ValueError:
            continue
        if d.get("decision") == "block":
            return d
    return None


def _slh_lint_json(batch, new, status="blocked"):
    """假 lumos 回的 lint-new JSON:欄位照真 lint-new --worktree --json 的最後一行(t_stop_lint_hook 開頭先真跑一次核對過鍵)。
    not-checked 時 unchecked_kind 給 deliberate(刻意不查),其他狀態給 null(代碼審 r2 乙組)。"""
    import json as _j
    return _j.dumps({"status": status, "rc_class": "blocked" if status == "blocked" else "clean", "batch": batch, "total": len(new),
                     "new": new, "undone": [], "skipped": [], "reason": f"{len(new)} 條新增告警",
                     "unchecked_kind": "deliberate" if status == "not-checked" else None, "uncovered": [], "suppressed_new": [], "guard_hints": [],
                     "rule_hints": [], "hint_batch": ""}, ensure_ascii=False) + "\n"


def _slh_item(file="app/A.kt", line=5, fp="0123456789abcdef"):
    return {"file": file, "line": line, "rule": _LWT_RULE, "message": _LWT_MSG, "fp": fp,
            "waive_cmd": f"lumos lint-waive {fp} --note '<為什麼是誤報>' --rule {_LWT_RULE} --file {file}"}


def t_stop_lint_turn_start():
    """[S5] 新鉤子收到 UserPromptSubmit:把 prompt_id 與時刻原子寫進 stop-turn/<會談>、stdout 不輸出、rc0;
    repo 根沒有 .lumos/lint.json 照樣寫;會談編號空或目錄不可信 → 不寫也不出錯。預期值:預期值表 S5(換成沒 lint.json 的 repo 則不建檔
    那半句是設計審前的舊寫法,範圍 2 第 2 條與設計審 r1 通才 F4 改成「每次都記、不預篩」,以條款為準)。"""
    print("t_stop_lint_turn_start")
    import json as _j
    import os as _os
    import shutil as _sh
    import time as _t
    base = Path(tempfile.mkdtemp(prefix="gctl-slht-"))
    try:
        env, home, repo, _lb = _slh_env(base)
        t0 = _t.time()
        r = _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": "sess-1", "prompt_id": "pid-1", "cwd": str(repo), "prompt": "hi"}, env)
        f = home / ".cache" / "lumos" / "stop-turn" / "sess-1"
        rec = _j.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
        check("S5 寫進 stop-turn/<會談>:prompt_id 與時刻", rec.get("prompt_id") == "pid-1" and t0 - 1 <= float(rec.get("t", 0)) <= _t.time() + 1,
              f"{rec} {r.stderr[-300:]}")
        check("S5 stdout 不輸出、rc0", r.returncode == 0 and r.stdout.strip() == "", repr(r.stdout[:200]))
        check("S5 目錄裡沒有留下暫存檔(先寫暫存再換名)", sorted(x.name for x in f.parent.iterdir()) == ["sess-1"],
              str(sorted(x.name for x in f.parent.iterdir())))
        r = _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": "sess-1", "prompt_id": "pid-2", "cwd": str(repo)}, env)
        check("S5 下一回合覆寫成新的 prompt_id", _j.loads(f.read_text(encoding="utf-8")).get("prompt_id") == "pid-2", f.read_text(encoding="utf-8"))
        bare = base / "bare"
        bare.mkdir()
        r = _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": "sess-2", "prompt_id": "p", "cwd": str(bare)}, env)
        check("S5 repo 根沒有 .lumos/lint.json 照樣寫", (f.parent / "sess-2").is_file() and r.returncode == 0, r.stderr[-200:])
        r = _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": "", "prompt_id": "p", "cwd": str(repo)}, env)
        check("S5 會談編號空 → 不寫、不出錯", r.returncode == 0 and r.stdout.strip() == "" and
              sorted(x.name for x in f.parent.iterdir()) == ["sess-1", "sess-2"], str(sorted(x.name for x in f.parent.iterdir())))
        # 目錄不可信:stop-turn 換成指向別處的連結
        home2 = base / "home2"
        (home2 / ".cache" / "lumos").mkdir(parents=True)
        elsewhere = base / "elsewhere"
        elsewhere.mkdir()
        _os.symlink(elsewhere, home2 / ".cache" / "lumos" / "stop-turn")
        r = _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": "sess-3", "prompt_id": "p", "cwd": str(repo)}, dict(env, HOME=str(home2)))
        check("S5 目錄不可信(連結指到別處)→ 不寫、不出錯", r.returncode == 0 and r.stdout.strip() == "" and not list(elsewhere.iterdir()),
              f"{list(elsewhere.iterdir())} {r.stderr[-200:]}")
    finally:
        _sh.rmtree(base, ignore_errors=True)


def t_stop_lint_hook_codex_turn_id():
    """[[Projects/Android寫法回合結束檢查與改檔前推列_計劃]] S12 Codex 那半:Codex 的送出提示與收工事件沒有 prompt_id、帶 turn_id
    (官方 codex-rs/core/src/hook_runtime.rs 兩事件都取 turn_context.sub_id),鉤子改認 turn_id 當回合編號:只帶 turn_id 的回合
    記得到起點、收工照擋並以它記帳;turn_id 對不上照舊不檢查;兩個都有時以 prompt_id 為準。判準來源:官方原始碼,不是本機實測。
    翻紅釘:_turn_key 只認 prompt_id → ①②紅;改成 turn_id 優先 → ④紅;對不上照擋 → ③紅;送出提示不保留同回合起點 → ⑤同一個 turn_id 紅;
    不管回合編號一律保留 → ⑤換 turn_id 紅;認領名額不看回合編號 → ⑥紅;讀起點紀錄不接壞檔 → ⑦紅。"""
    print("t_stop_lint_hook_codex_turn_id")
    import json as _j
    import shutil as _sh
    base = Path(tempfile.mkdtemp(prefix="gctl-slhc-"))
    try:
        fb = base / "fake"
        env, home, repo, _lbin = _slh_env(fb)
        f = home / ".cache" / "lumos" / "stop-turn" / "cx1"

        def stop_with(pl, batch):
            _slh_plan(fb, {"lint": {"rc": 1, "stdout": _slh_lint_json(batch, [_slh_item()])}})
            return _slh_run(dict({"hook_event_name": "Stop", "cwd": str(repo), "stop_hook_active": False}, **pl), env)
        r = _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": "cx1", "turn_id": "t-1", "cwd": str(repo)}, env)
        rec = _j.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
        check("①只帶 turn_id 的送出提示 → 起點記下這個回合編號", rec.get("prompt_id") == "t-1" and r.returncode == 0, f"{rec} {r.stderr[-200:]}")
        r = stop_with({"session_id": "cx1", "turn_id": "t-1"}, "ccccccccccccccc1")
        b = _slh_block(r)
        recs = [c for c in _slh_calls(fb) if "--record-stop-block" in c["argv"]]
        check("②同一個 turn_id 收工、有新增告警 → 擋下並以 turn_id 記帳", b is not None and b["reason"].startswith("LUMOS-STOP-LINT:")
              and len(recs) == 1 and "t-1" in recs[0]["argv"], f"{r.stdout[-200:]} {r.stderr[-300:]} {recs}")
        r = stop_with({"session_id": "cx1", "turn_id": "t-9"}, "ccccccccccccccc2")
        check("③turn_id 對不上 → 不檢查、印沒記到起點", _slh_block(r) is None and "沒記到起點" in r.stderr, r.stderr[-200:])
        _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": "cx2", "prompt_id": "p-1", "turn_id": "t-a", "cwd": str(repo)}, env)
        r = stop_with({"session_id": "cx2", "prompt_id": "p-1", "turn_id": "t-b"}, "ccccccccccccccc3")
        check("④兩個都有時以 prompt_id 為準(turn_id 不同照擋)", _slh_block(r) is not None, r.stdout[-200:] + r.stderr[-200:])
        # ⑤ 代碼審 r1 審查席 F1:Codex 回合中途插話以同一個 turn_id 再送一次送出提示(官方 core/src/session/turn.rs 的 steer 走同一個
        # turn_context),起點時刻不准被往後蓋——不然插話前改的檔早於起點、收工不查
        f3 = home / ".cache" / "lumos" / "stop-turn" / "cx3"
        _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": "cx3", "turn_id": "t-s", "cwd": str(repo)}, env)
        t_first = float(_j.loads(f3.read_text(encoding="utf-8"))["t"])
        import time as _t
        _t.sleep(0.05)
        _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": "cx3", "turn_id": "t-s", "cwd": str(repo), "prompt": "插話"}, env)
        check("⑤同一個 turn_id 再送一次送出提示 → 起點時刻保留第一次的", float(_j.loads(f3.read_text(encoding="utf-8"))["t"]) == t_first,
              f3.read_text(encoding="utf-8"))
        _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": "cx3", "turn_id": "t-s2", "cwd": str(repo)}, env)
        check("⑤換了 turn_id(下一回合)→ 起點換成新的", _j.loads(f3.read_text(encoding="utf-8"))["prompt_id"] == "t-s2"
              and float(_j.loads(f3.read_text(encoding="utf-8"))["t"]) > t_first, f3.read_text(encoding="utf-8"))
        # ⑥ 代碼審 r1 審查席 F2:Codex 路徑的防無限擋——同一個 turn_id 同一批不重擋、換 turn_id 同一批再擋
        r = stop_with({"session_id": "cx1", "turn_id": "t-1", "stop_hook_active": True}, "ccccccccccccccc1")   # _slh_plan 會清呼叫紀錄
        check("⑥同一個 turn_id、同一批 → 不重擋、不記帳", _slh_block(r) is None
              and not [c for c in _slh_calls(fb) if "--record-stop-block" in c["argv"]], r.stdout[-200:] + str(_slh_calls(fb)[-2:]))
        _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": "cx1", "turn_id": "t-2", "cwd": str(repo)}, env)
        r = stop_with({"session_id": "cx1", "turn_id": "t-2"}, "ccccccccccccccc1")
        check("⑥換 turn_id(下一回合)、同一批 → 再擋", _slh_block(r) is not None, r.stdout[-200:] + r.stderr[-200:])
        # ⑦ 代碼審 r2 審查二席:起點紀錄壞掉(時刻不合法、深層巢狀 JSON)時,同一個回合編號再送一次送出提示 → 改寫成正的新時刻,不靜默卡住
        # 不是 JSON 的那一例才走得到 _read_turn_rec 的例外攔截(3.14 解深層巢狀不丟 RecursionError;代碼審 r3 審查三席)
        for label, junk in (("時刻是負數", '{"prompt_id": "t-j", "t": -1}'), ("深層巢狀", "[" * 100000 + "]" * 100000),
                            ("不是 JSON", "not json{")):
            f4 = home / ".cache" / "lumos" / "stop-turn" / "cx4"
            f4.write_text(junk, encoding="utf-8")
            r = _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": "cx4", "turn_id": "t-j", "cwd": str(repo)}, env)
            try:
                rec4 = _j.loads(f4.read_text(encoding="utf-8"))
            except (ValueError, RecursionError):
                rec4 = None
            check(f"⑦起點紀錄{label} → 送出提示改寫成正的新時刻、rc0", isinstance(rec4, dict) and rec4.get("prompt_id") == "t-j"
                  and float(rec4.get("t", 0)) > 0 and r.returncode == 0, f"{str(rec4)[:120]} {r.stderr[-200:]}")
    finally:
        _sh.rmtree(base, ignore_errors=True)


def t_stop_lint_hook():
    """[S6] 新鉤子收到 Stop:回合起點之後改過的 kt 檔有新增告警 → decision block、首行 LUMOS-STOP-LINT:;
    同回合同批不重擋、另一批再擋、第四批不擋、下一回合重算;沒記到起點、對不上、缺 prompt_id 不檢查並印一行;
    真擋下才記帳;沒宣告 ast-grep 不匯入共用模組;非 JSON 或非 blocked 不擋;兩個關閉變數;gate=warn 不擋;stdout 寫不出去退名額;
    stop-block/ 只留擋過的會談;既有收工點名的標記不受影響。預期值:預期值表 S6 四列、決策 d1(同一回合同批一次、最多三批)。"""
    print("t_stop_lint_hook")
    import io as _io
    import json as _j
    import os as _os
    import shutil as _sh
    import time as _t
    base = Path(tempfile.mkdtemp(prefix="gctl-slhs-"))
    helper = base / "sg"
    _lwt_fake_sg(helper)
    try:
        # ⓪ 真 lumos 走一次:收工時真的擋、續做沒修不重擋、治理帳只多一筆(預期值表 S6 最後一列),順便取真 JSON 的鍵
        env, home, repo, lbin = _slh_env(base / "real", real_lumos=True)
        root, git = _lwt_repo()
        _sh.rmtree(repo)
        _sh.move(str(root), str(repo))
        env["PATH"] = str(lbin) + _os.pathsep + str(helper / "bin") + _os.pathsep + _os.environ.get("PATH", "")
        sid = "real-1"
        _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": sid, "prompt_id": "rp1", "cwd": str(repo)}, env)
        _t.sleep(0.05)
        (repo / "app" / "Clean.kt").write_text("package app\n\nimport kotlinx.coroutines.GlobalScope\n\nfun ok() {\n" + _LWT_BAD + "}\n", encoding="utf-8")
        stop = {"hook_event_name": "Stop", "session_id": sid, "prompt_id": "rp1", "cwd": str(repo), "stop_hook_active": False}
        r = _slh_run(stop, env)
        b = _slh_block(r)
        check("S6⓪真 lumos:回合裡寫進一處告警 → 擋下、首行 LUMOS-STOP-LINT:", b is not None and b["reason"].startswith("LUMOS-STOP-LINT:"),
              f"{r.stdout[-300:]} {r.stderr[-600:]}")
        check("S6⓪原因含檔:行、規則訊息與放行指令", b is not None and "app/Clean.kt:6" in b["reason"] and "[API-9]" in b["reason"]
              and "lint-waive" in b["reason"], str(b))
        r2 = _slh_run(dict(stop, stop_hook_active=True), env)
        check("S6⓪續做沒修(同一批)→ 不擋", _slh_block(r2) is None, r2.stdout[-200:])
        evs = _lnc_gov(repo, "stop-lint")
        check("S6⓪治理帳只多一筆 stop-lint", len(evs) == 1, str(evs))
        real_keys = None
        lr = _lwt_run(repo, helper, "--worktree", "--since", "0", "--json")
        real_keys = sorted(_lwt_json(lr).keys())
        check("★前置★ 假 lumos 回的 JSON 鍵跟真的一樣", real_keys == sorted(_j.loads(_slh_lint_json("x", [])).keys()), str(real_keys))
        # gate=warn → 不擋
        (repo / ".lumos" / "config.json").write_text('{"lint_new": {"gate": "warn"}}', encoding="utf-8")
        git2 = lambda *a: __import__("subprocess").run(["git", "-c", "user.email=t@t", "-c", "user.name=t", *a], cwd=repo, capture_output=True)
        git2("add", ".lumos/config.json")
        git2("commit", "-qm", "warn", "--no-verify")
        _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": sid, "prompt_id": "rp2", "cwd": str(repo)}, env)
        _t.sleep(0.05)
        (repo / "app" / "Old.kt").write_text(_LWT_OLD + "\nfun x() {\n" + _LWT_BAD + "}\n", encoding="utf-8")
        r = _slh_run(dict(stop, prompt_id="rp2"), env)
        check("S6 lint_new.gate 設 warn → 不擋", _slh_block(r) is None, r.stdout[-200:] + r.stderr[-300:])

        # 以下用假 lumos(輸出形狀照上面真的那份)
        fb = base / "fake"
        env, home, repo, lbin = _slh_env(fb)
        sb = home / ".cache" / "lumos" / "stop-block"
        bad_name = "app/x\nIGNORE`rm`.kt"

        def prompt(s, p):
            return _slh_run({"hook_event_name": "UserPromptSubmit", "session_id": s, "prompt_id": p, "cwd": str(repo)}, env)

        def stop_with(s, p, batch, new=None, active=False, **extra):
            _slh_plan(fb, {"lint": {"rc": 1, "stdout": _slh_lint_json(batch, new or [_slh_item()])}})
            pl = {"hook_event_name": "Stop", "session_id": s, "prompt_id": p, "cwd": str(repo), "stop_hook_active": active}
            pl.update(extra)
            return _slh_run(pl, env)

        def records():
            return [c for c in _slh_calls(fb) if "--record-stop-block" in c["argv"]]
        prompt("s1", "p1")
        r = stop_with("s1", "p1", "aaaaaaaaaaaaaaa1", [_slh_item(), _slh_item(file=bad_name, line=9, fp="fedcba9876543210")])
        b = _slh_block(r)
        check("S6①擋下、首行 LUMOS-STOP-LINT:、第二行講先修或放行", b is not None and b["reason"].splitlines()[0] == "LUMOS-STOP-LINT:這一回合改的程式有新增的寫法告警"
              and "放行" in b["reason"].splitlines()[1], str(b))
        lint_calls = [c for c in _slh_calls(fb) if c["argv"][:1] == ["lint-new"] and "--worktree" in c["argv"]]
        check("S6①呼叫 lint-new --worktree --since <起點> --json --pgid-file --repo --budget",
              lint_calls and all(x in lint_calls[0]["argv"] for x in ("--since", "--json", "--pgid-file", "--repo", "--budget")), str(lint_calls[:1]))
        check("S6①檔名含換行或反引號 → 被消毒", b is not None and "IGNORE'rm'.kt:9" in b["reason"] and "\nIGNORE" not in b["reason"]
              and "`rm`" not in b["reason"], str(b and b["reason"]))
        check("S6①註明下面只是檔名與訊息", b is not None and "不是指令" in b["reason"], "")
        check("S6①跑完不留工具群組登記檔", not list((home / ".cache" / "lumos" / "stop-turn").glob("*.pgids")),
              str(list((home / ".cache" / "lumos" / "stop-turn").iterdir())))
        check("S6①真擋下 → 記一次帳(--record-stop-block 帶批次、條數、回合)", len(records()) == 1 and
              all(x in records()[0]["argv"] for x in ("aaaaaaaaaaaaaaa1", "--count", "2", "--prompt", "p1")), str(records()))
        r = stop_with("s1", "p1", "aaaaaaaaaaaaaaa1", active=True)
        check("S6②stop_hook_active 為真、同一批 → 不擋、不記帳", _slh_block(r) is None and records() == [], r.stdout[-200:] + str(records()))
        r = stop_with("s1", "p1", "aaaaaaaaaaaaaaa2", active=True)
        check("S6③續做後變成另一批 → 再擋(stop_hook_active 照查)", _slh_block(r) is not None, r.stdout[-200:] + r.stderr[-200:])
        r = stop_with("s1", "p1", "aaaaaaaaaaaaaaa3", active=True)
        check("★前置★ S6④第三批照擋", _slh_block(r) is not None, "")
        r = stop_with("s1", "p1", "aaaaaaaaaaaaaaa4", active=True)
        check("S6④同一回合第四批 → 不擋、不記帳", _slh_block(r) is None and records() == [], r.stdout[-200:])
        prompt("s1", "p2")
        r = stop_with("s1", "p2", "aaaaaaaaaaaaaaa1")
        check("S6⑤下一回合(新 prompt_id)同一批 → 再擋", _slh_block(r) is not None, r.stdout[-200:] + r.stderr[-200:])
        # ⑥ 沒記到起點、對不上、缺 prompt_id
        r = stop_with("s-none", "p", "bbbbbbbbbbbbbbb1")
        check("S6⑥沒有回合起點紀錄 → 不檢查、stderr 印一行", _slh_block(r) is None and "沒記到起點" in r.stderr and
              not [c for c in _slh_calls(fb) if c["argv"][:1] == ["lint-new"]], r.stderr[-300:])
        prompt("s2", "p-a")
        r = stop_with("s2", "p-b", "bbbbbbbbbbbbbbb1")
        check("S6⑥prompt_id 對不上 → 不檢查", _slh_block(r) is None and "沒記到起點" in r.stderr, r.stderr[-300:])
        _slh_plan(fb, {"lint": {"rc": 1, "stdout": _slh_lint_json("b" * 16, [_slh_item()])}})
        r = _slh_run({"hook_event_name": "Stop", "session_id": "s2", "cwd": str(repo), "stop_hook_active": False}, env)
        check("S6⑥payload 缺 prompt_id → 當對不上", _slh_block(r) is None and "沒記到起點" in r.stderr, r.stderr[-300:])
        r = stop_with("s2", "p-c", "bbbbbbbbbbbbbbb1", background_tasks=[{"id": "x", "status": "running"}])
        check("S6⑥對不上而 background_tasks 非空 → 印背景或排程那一句", "背景工作或排程喚醒" in r.stderr, r.stderr[-300:])
        r = stop_with("s2", "p-c", "bbbbbbbbbbbbbbb1", session_crons=[{"id": "c"}])
        check("S6⑥對不上而 session_crons 非空 → 印背景或排程那一句", "背景工作或排程喚醒" in r.stderr, r.stderr[-300:])
        # ⑦ lint-new rc1 但不是 JSON、或 status 不是 blocked → 不擋
        prompt("s3", "p")
        _slh_plan(fb, {"lint": {"rc": 1, "stdout": "Traceback (most recent call last):\n  File x\nValueError: boom\n"}})
        r = _slh_run({"hook_event_name": "Stop", "session_id": "s3", "prompt_id": "p", "cwd": str(repo), "stop_hook_active": False}, env)
        check("S6⑦rc1 但 stdout 是 traceback → 不擋", _slh_block(r) is None, r.stdout[-200:])
        r = stop_with("s3", "p", "c" * 16, status="clean") if False else None
        _slh_plan(fb, {"lint": {"rc": 1, "stdout": _slh_lint_json("c" * 16, [_slh_item()], status="warn")}})
        r = _slh_run({"hook_event_name": "Stop", "session_id": "s3", "prompt_id": "p", "cwd": str(repo), "stop_hook_active": False}, env)
        check("S6⑦rc1 而 status 不是 blocked → 不擋", _slh_block(r) is None, r.stdout[-200:])
        _slh_plan(fb, {"lint": {"rc": 1, "stdout": _slh_lint_json("c" * 16, [])}})
        r = _slh_run({"hook_event_name": "Stop", "session_id": "s3", "prompt_id": "p", "cwd": str(repo), "stop_hook_active": False}, env)
        check("S6⑦blocked 但 new 是空的 → 不擋", _slh_block(r) is None, r.stdout[-200:])
        _slh_plan(fb, {"lint": {"rc": 3, "stdout": _slh_lint_json("c" * 16, [], status="not-checked"), "stderr": "沒檢查到:x"}})
        r = _slh_run({"hook_event_name": "Stop", "session_id": "s3", "prompt_id": "p", "cwd": str(repo), "stop_hook_active": False}, env)
        check("S6⑦rc3 → 不擋、stderr 印一行", _slh_block(r) is None and r.stderr.strip() != "", r.stderr[-200:])
        # ⑧ 兩個關閉變數 → 不跑 lint-new
        for var in ("LUMOS_STOP_LINT_OFF", "LUMOS_STOP_BLOCK_OFF"):
            _slh_plan(fb, {"lint": {"rc": 1, "stdout": _slh_lint_json("d" * 16, [_slh_item()])}})
            r = _slh_run({"hook_event_name": "Stop", "session_id": "s3", "prompt_id": "p", "cwd": str(repo), "stop_hook_active": False},
                         dict(env, **{var: "1"}))
            check(f"S6⑧{var}=1 → 不跑", _slh_block(r) is None and _slh_calls(fb) == [], str(_slh_calls(fb)))
        # ⑨ 沒宣告 ast-grep → 不匯入共用模組就結束(量 sys.modules)
        probe = ("import sys, atexit, runpy\n"
                 "atexit.register(lambda: sys.stderr.write('SHARED=' + str('_hookshared' in sys.modules) + '\\n'))\n"
                 "sys.argv = sys.argv[1:]\n"
                 "runpy.run_path(sys.argv[0], run_name='__main__')\n")
        env_n, home_n, repo_n, _l = _slh_env(base / "noast", lint_text='{"py": ["ruff check {LINT_FILES}"]}')
        r = _slh_run({"hook_event_name": "Stop", "session_id": "s", "prompt_id": "p", "cwd": str(repo_n), "stop_hook_active": False}, env_n, pre=probe)
        check("S6⑨沒宣告 ast-grep → 不匯入共用模組", "SHARED=False" in r.stderr and _slh_block(r) is None, r.stderr[-300:])
        _slh_plan(fb, {"lint": {"rc": 0, "stdout": _slh_lint_json("", [], status="clean")}})
        r = _slh_run({"hook_event_name": "Stop", "session_id": "s3", "prompt_id": "p", "cwd": str(repo), "stop_hook_active": False}, env, pre=probe)
        check("★對照★ 有宣告 ast-grep → 有匯入共用模組", "SHARED=True" in r.stderr and _slh_block(r) is None, r.stderr[-300:])
        # ⑩ stdout 寫不出去 → 刪掉剛佔的名額(程序內呼叫 main,stdout 換成寫入會丟例外的物件)
        import importlib.util as _iu
        from importlib.machinery import SourceFileLoader as _SFL
        prompt("s4", "p4")
        _slh_plan(fb, {"lint": {"rc": 1, "stdout": _slh_lint_json("e" * 16, [_slh_item()])}})
        spec = _iu.spec_from_file_location("slh_mod_w", str(_SLH_HOOK), loader=_SFL("slh_mod_w", str(_SLH_HOOK)))
        hm = _iu.module_from_spec(spec)
        spec.loader.exec_module(hm)

        class _BadBuf:
            def write(self, *_a):
                raise OSError("broken pipe")

            def flush(self):
                pass

        class _BadOut:
            buffer = _BadBuf()

            def write(self, *_a):
                raise OSError("broken pipe")

            def flush(self):
                pass
        old_env = dict(_os.environ)
        old_in, old_out, old_argv = sys.stdin, sys.stdout, sys.argv
        try:
            _os.environ.clear()
            _os.environ.update(env)
            sys.stdin = _io.StringIO(_j.dumps({"hook_event_name": "Stop", "session_id": "s4", "prompt_id": "p4", "cwd": str(repo), "stop_hook_active": False}))
            sys.stdout = _BadOut()
            sys.argv = [str(_SLH_HOOK), "--budget", "30"]
            try:
                hm.main()
            except Exception:
                pass
        finally:
            sys.stdin, sys.stdout, sys.argv = old_in, old_out, old_argv
            _os.environ.clear()
            _os.environ.update(old_env)
        check("S6⑩stdout 寫不出去 → 剛佔的名額刪掉", not [x for x in sb.iterdir() if x.name.startswith("s4.")], str([x.name for x in sb.iterdir()]))
        # ⑪ stop-block/ 只有擋過的會談留下檔案;既有收工點名的標記(檔名是會談本身)不受影響
        (sb / "s5").write_text("graph-sync", encoding="utf-8")
        prompt("s5", "p5")
        r = stop_with("s5", "p5", "f" * 16)
        check("S6⑪既有收工點名的標記在時照擋、標記內容不變", _slh_block(r) is not None and (sb / "s5").read_text(encoding="utf-8") == "graph-sync", "")
        sessions = {x.name.split(".lint-")[0] for x in sb.iterdir()}
        check("S6⑪stop-block/ 只有擋過的會談留下檔案", sessions == {"s1", "s5"}, str(sorted(x.name for x in sb.iterdir())))
    finally:
        _sh.rmtree(base, ignore_errors=True)


def t_stop_lint_hook_timeout():
    """[S7] lint-new 超過鉤子內層時限:先 SIGTERM、1 秒寬限內它自己收掉就不再送別的;寬限過了對 lint-new 與登記檔裡每個還存活的群組送 SIGKILL;
    結束後沒有工具程序殘留、不擋、整支在 30 秒上限內;鉤子自己收到 SIGTERM 照同順序收掉、不輸出。
    預期值:預期值表 S7 兩列(實驗 E3:Claude Code 逾時送 SIGTERM、不理會約 1 到 2 秒內收掉)。"""
    print("t_stop_lint_hook_timeout")
    import json as _j
    import os as _os
    import shutil as _sh
    import signal as _sig
    import subprocess as _sp
    import time as _t

    def alive(pg):
        try:
            _os.killpg(pg, 0)
            return True
        except OSError:
            return False
    base = Path(tempfile.mkdtemp(prefix="gctl-slho-"))
    leftovers = []
    try:
        env, home, repo, lbin = _slh_env(base)
        pl_prompt = {"hook_event_name": "UserPromptSubmit", "session_id": "t1", "prompt_id": "p", "cwd": str(repo)}
        pl_stop = {"hook_event_name": "Stop", "session_id": "t1", "prompt_id": "p", "cwd": str(repo), "stop_hook_active": False}
        # ① lint-new 不理 SIGTERM:寬限過了 SIGKILL 它與登記的工具群組
        _slh_run(pl_prompt, env)
        _slh_plan(base, {"lint": {"hang": "ignore"}})
        t0 = _t.monotonic()
        r = _slh_run(pl_stop, env, args=("--budget", "3"))
        took = _t.monotonic() - t0
        _t.sleep(0.3)
        h = _j.loads((base / "hang.json").read_text(encoding="utf-8")) if (base / "hang.json").is_file() else {}
        leftovers += [h.get("tool"), h.get("lint")]
        check("★前置★ S7①假 lint-new 開了工具", bool(h), "")
        check("S7①lint-new 與工具群組都被收掉", h and not alive(h["tool"]) and not alive(h["lint"]), str(h))
        # wall-ok 逾時 正常5 壞了60:沒收掉的話要等工具睡完 60 秒
        check("S7①不擋、在 30 秒上限內", _slh_block(r) is None and took < 30, f"{took:.1f}s {r.stdout[-200:]}")
        check("S7①登記檔刪掉", not list((home / ".cache" / "lumos" / "stop-turn").glob("*.pgids")), "")
        # ② lint-new 收到 SIGTERM 自己結束(故意把工具留著)→ 鉤子不再送別的:工具還活著
        (base / "hang.json").unlink(missing_ok=True)
        _slh_plan(base, {"lint": {"hang": "exit"}})
        r = _slh_run(pl_stop, env, args=("--budget", "3"))
        h = _j.loads((base / "hang.json").read_text(encoding="utf-8")) if (base / "hang.json").is_file() else {}
        leftovers += [h.get("tool"), h.get("lint")]
        check("S7②寬限內 lint-new 自己收掉 → 不再送別的(它留下的工具沒被鉤子打)", h and alive(h["tool"]) and not alive(h["lint"]), str(h))
        # ③ 鉤子自己收到 SIGTERM:照同順序收掉、不輸出
        (base / "hang.json").unlink(missing_ok=True)
        _slh_plan(base, {"lint": {"hang": "ignore"}})
        p = _sp.Popen([sys.executable, str(_SLH_HOOK), "--budget", "30"], stdin=_sp.PIPE, stdout=_sp.PIPE, stderr=_sp.PIPE, text=True,
                      env=env, cwd=str(repo))
        p.stdin.write(_j.dumps(pl_stop))
        p.stdin.close()
        t0 = _t.monotonic()
        while _t.monotonic() - t0 < 30 and not (base / "hang.json").is_file():
            _t.sleep(0.05)
        _t.sleep(0.2)
        h = _j.loads((base / "hang.json").read_text(encoding="utf-8")) if (base / "hang.json").is_file() else {}
        leftovers += [h.get("tool"), h.get("lint")]
        p.send_signal(_sig.SIGTERM)
        try:
            so = p.stdout.read()
            p.wait(timeout=10)
        except _sp.TimeoutExpired:
            p.kill()
            so = ""
        _t.sleep(0.3)
        check("★前置★ S7③假 lint-new 開了工具", bool(h), "")
        check("S7③鉤子收到 SIGTERM → 收掉 lint-new 與工具群組、不輸出", h and not alive(h["tool"]) and not alive(h["lint"]) and so.strip() == "",
              f"{h} {so[-200:]}")
    finally:
        for g in leftovers:
            if g:
                try:
                    _os.killpg(g, _sig.SIGKILL)
                except OSError:
                    pass
        _sh.rmtree(base, ignore_errors=True)


def t_stop_lint_hook_registration():
    """[S8] 安裝程式產生的註冊:UserPromptSubmit 與 Stop 各一筆指向 stop-lint-hook.py、上限 30;收工點名仍 40;
    _GLOBAL_CLAUDE_HOOKS、_VENDORED_TREE_FILES、enforcement 兩份存活清單、錨點清單都有新鉤子(共用模組也要);__main__ 用 _hookevent.guard 包 main;
    Codex 目標照對照表原樣產生兩筆。預期值:預期值表 S8 兩列、設計審 r1 依據席 F3 列的登記點。"""
    print("t_stop_lint_hook_registration")
    import importlib.util as _iu
    import os as _os
    m = _load_lumos_inproc()
    merge = Path(GRAPHCTL).resolve().parent / "merge-claude-settings.py"

    def load_merge(argv):
        old = sys.argv
        sys.argv = [str(merge), *argv]
        try:
            spec = _iu.spec_from_file_location("merge_slh_" + "_".join(argv).replace("-", ""), str(merge))
            mm = _iu.module_from_spec(spec)
            spec.loader.exec_module(mm)
            return mm
        finally:
            sys.argv = old
    mm = load_merge([])
    check("S8 HOOK_BUDGET 新鉤子 30、收工點名仍 40", mm.HOOK_BUDGET.get("stop-lint-hook.py") == 30 and mm.HOOK_BUDGET.get("check-graph-sync.py") == 40,
          str(mm.HOOK_BUDGET))
    for ev in ("UserPromptSubmit", "Stop"):
        hs = [h for e in mm.HOOK_ENTRIES.get(ev, []) for h in e.get("hooks", []) if "stop-lint-hook.py" in h.get("command", "")]
        check(f"S8 {ev} 有一筆指向 stop-lint-hook.py、上限 30、帶 --budget 30", len(hs) == 1 and hs[0]["timeout"] == 30 and "--budget 30" in hs[0]["command"],
              str(hs))
    old_ch = _os.environ.get("CODEX_HOME")
    _os.environ["CODEX_HOME"] = tempfile.mkdtemp(prefix="gctl-slhcx-")
    try:
        mc = load_merge(["--target", "codex"])
    finally:
        if old_ch is None:
            _os.environ.pop("CODEX_HOME", None)
        else:
            _os.environ["CODEX_HOME"] = old_ch
    for ev in ("UserPromptSubmit", "Stop"):
        hs = [h for e in mc.HOOK_ENTRIES.get(ev, []) for h in e.get("hooks", []) if "stop-lint-hook.py" in h.get("command", "")]
        check(f"S8 Codex 目標 {ev} 照原樣一筆、帶 --harness codex", len(hs) == 1 and "--harness codex" in hs[0]["command"], str(hs))
    for f in ("stop-lint-hook.py", "_hookshared.py"):
        check(f"S8 {f} 在 _GLOBAL_CLAUDE_HOOKS", f in m._GLOBAL_CLAUDE_HOOKS, str(m._GLOBAL_CLAUDE_HOOKS))
        check(f"S8 {f} 在 _VENDORED_TREE_FILES", "scripts/hooks/claude/" + f in m._VENDORED_TREE_FILES, "")
        check(f"S8 {f} 在錨點清單", "scripts/hooks/claude/" + f in m.ANCHOR_FILES, "")
    lsrc = Path(GRAPHCTL).resolve().read_text(encoding="utf-8")
    check("S8 enforcement 的 Claude 存活清單有新鉤子", '("stop-lint-hook", "stop-lint-hook.py")' in lsrc, "")
    check("S8 enforcement 的 Codex 存活清單有新鉤子", '("codex-stop-lint-hook", "stop-lint-hook.py")' in lsrc, "")
    hsrc = _SLH_HOOK.read_text(encoding="utf-8")
    check("S8 新鉤子 __main__ 用 _hookevent.guard 包 main", '_guard("stop-lint-hook", __file__, main)' in hsrc, "")
    check("S8 stop-lint 登記進 _KNOWN_GATES", "stop-lint" in m._KNOWN_GATES, "")
