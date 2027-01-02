# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_009_deinit_remove:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


def t_intake_guard_t1_t3():
    """intake守衛(2026-08-30 d1)T1 宣告行判定 + T3 選配欄:
    宣告行=剝圍欄後行首 fullmatch `preflight-4: ran`,多行/箭頭/圍欄內=無;
    --intake 選配(不給不擋、給壞檔 rc2、給好檔落 path+sha)、結局帳互斥。"""
    import json as _j, hashlib as _h, tempfile as _tf
    v = mkvault(); spec = v / "Projects" / "ig.md"; spec.write_text("s\n", encoding="utf-8")
    sha = _h.sha256(spec.read_bytes()).hexdigest()
    rep = v.parent / "r1-s1.md"; rep.write_text("severity: clean\n引句：「這是一段足夠長的快照內容」\n", encoding="utf-8")
    snap = v.parent / "r1-snap.md"; snap.write_text("這是一段足夠長的快照內容用來讓引句錨定過\n", encoding="utf-8")
    ik = v.parent / "r1-intake.md"; ik.write_text("# intake\n\npreflight-4: ran\n內文\n", encoding="utf-8")
    base = ["canary", "record", "none", "--loop", "ig-loop", "--round", "r1", "--auditor", "a",
            "--severity", "clean", "--findings", "0", "--report", str(rep), "--snapshot", str(snap),
            "--spec", str(spec), "--reviewed", sha, "--tier", "standard"]
    r = run(v, *base)
    check("不給 --intake → 照常 rc0(選配不擋)", r.returncode == 0, r.stderr[-200:])
    r = run(v, *base, "--intake", str(v.parent / "nonexist.md"))
    check("--intake 指不存在檔 → rc2", r.returncode == 2 and "讀不到" in r.stderr, r.stderr[-200:])
    emp = v.parent / "empty.md"; emp.write_text("", encoding="utf-8")
    r = run(v, *base, "--intake", str(emp))
    check("--intake 空檔 → rc2", r.returncode == 2 and "空檔" in r.stderr, r.stderr[-200:])
    r = run(v, *base, "--intake", str(ik))
    check("--intake 好檔 → rc0", r.returncode == 0, r.stderr[-200:])
    last = _j.loads((v.parent / ".canary-log.jsonl").read_text(encoding="utf-8").strip().splitlines()[-1])
    check("帳面落 intake_path+intake_sha256", bool(last.get("intake_path")) and bool(last.get("intake_sha256")), str(last)[:250])
    r = run(v, "canary", "record", "none", "--loop", "ig-loop", "--auditor", "a",
            "--outcome", "unconverged:cap", "--intake", str(ik))
    check("結局帳混 --intake → rc2(互斥)", r.returncode == 2 and "--intake" in r.stderr, r.stderr[-250:])
    print("  ✓ t_intake_guard_t1_t3")


def t_intake_guard_gate_and_reverify():
    """intake守衛 T2(處置閘 advisory 不進合取)+T3 讀側(★全輪掃★——intake_path 掛 r1
    而判定輪多為 r2+,只掃判定輪=常態空轉 r3-F3;竄改 intake=sha 不符=FAIL,與 report 同罪)。"""
    import hashlib as _h
    v = mkvault(); repo = v.parent
    spec = v / "Projects" / "ig2.md"; spec.write_text("s\n", encoding="utf-8")
    sha = _h.sha256(spec.read_bytes()).hexdigest()
    rep = repo / "r-s1.md"; rep.write_text("severity: clean\n引句：「這是一段足夠長的快照內容」\n", encoding="utf-8")
    snap = repo / "r-snap.md"; snap.write_text("這是一段足夠長的快照內容用來讓引句錨定過\n", encoding="utf-8")
    lp = repo / "governance" / "review-reports" / "gate-loop"; lp.mkdir(parents=True)
    ik = lp / "r1-intake.md"; ik.write_text("# intake\n\npreflight-4: ran\n", encoding="utf-8")
    def _rec(rnd, intake=None):
        a = ["canary", "record", "none", "--loop", "gate-loop", "--round", rnd, "--auditor", "a",
             "--severity", "clean", "--findings", "0", "--report", str(rep), "--snapshot", str(snap),
             "--spec", str(spec), "--reviewed", sha, "--tier", "standard"]
        if intake: a += ["--intake", str(intake)]
        return run(v, *a)
    check("r1 記帳(帶 intake)rc0", _rec("r1", ik).returncode == 0, "")
    check("r2 記帳(不帶)rc0", _rec("r2").returncode == 0, "")
    g = run(v, "loop", "status", "gate-loop", "--disposal", "--spec", str(spec), "--repo", str(repo))
    check("★判定輪=r2 但 intake 掛 r1:全輪掃到、閘 PASS★", g.returncode == 0 and "PASS" in g.stdout,
          g.stdout[-300:])
    check("T2 advisory:✓ 行有印且標明不進合取", "intake(觀測,不進合取): ✓" in g.stdout, g.stdout[-400:])
    # 翻紅釘①:竄改 r1 的 intake → 全輪掃必抓(只掃判定輪就抓不到——這正是 r3-F3 的洞)
    ik.write_text("# intake\n\npreflight-4: ran\n被改了\n", encoding="utf-8")
    g2 = run(v, "loop", "status", "gate-loop", "--disposal", "--spec", str(spec), "--repo", str(repo))
    check("★竄改 r1 intake → 閘 FAIL(sha 不符;證全輪掃真的在掃)★",
          g2.returncode != 0 and "intake sha256 與帳面不符" in g2.stdout, g2.stdout[-300:])
    ik.write_text("# intake\n\npreflight-4: ran\n", encoding="utf-8")   # 還原
    # 翻紅釘②:宣告行拿掉 → advisory 轉 ⚠(rc 不變)
    ik2 = lp / "r9-intake.md"   # 不入帳的檔,只影響 T2 目錄掃
    g3 = run(v, "loop", "status", "gate-loop", "--disposal", "--spec", str(spec), "--repo", str(repo))
    check("還原後回 PASS", g3.returncode == 0, g3.stdout[-200:])
    ik.write_text("# intake 無宣告行\n", encoding="utf-8")
    # 帳上 sha 對不上了→會 FAIL;此處只驗 advisory 分支,故用沒入帳的新 loop
    lp2 = repo / "governance" / "review-reports" / "gate-loop2"; lp2.mkdir(parents=True)
    (lp2 / "r1-intake.md").write_text("# 沒有宣告行\n", encoding="utf-8")
    rep2 = repo / "r2-s1.md"; rep2.write_text("severity: clean\n引句：「這是一段足夠長的快照內容」\n", encoding="utf-8")
    a2 = ["canary", "record", "none", "--loop", "gate-loop2", "--round", "r1", "--auditor", "a",
          "--severity", "clean", "--findings", "0", "--report", str(rep2), "--snapshot", str(snap),
          "--spec", str(spec), "--reviewed", sha, "--tier", "standard"]
    check("loop2 記帳 rc0", run(v, *a2).returncode == 0, "")
    g4 = run(v, "loop", "status", "gate-loop2", "--disposal", "--spec", str(spec), "--repo", str(repo))
    check("★有檔無宣告行 → advisory ⚠ 且 rc 不受影響(PASS 照舊)★",
          g4.returncode == 0 and "⚠ 迴圈目錄無帶 preflight-4 宣告行" in g4.stdout, g4.stdout[-400:])
    # code 迴圈豁免(r3-F2)
    lp3 = repo / "governance" / "review-reports" / "code-x"; lp3.mkdir(parents=True)
    a3 = ["canary", "record", "none", "--loop", "code-x", "--round", "r1", "--auditor", "a",
          "--severity", "clean", "--findings", "0", "--report", str(rep2), "--snapshot", str(snap),
          "--spec", str(spec), "--reviewed", sha, "--tier", "standard"]
    check("code 迴圈記帳 rc0", run(v, *a3).returncode == 0, "")
    g5 = run(v, "loop", "status", "code-x", "--disposal", "--spec", str(spec), "--repo", str(repo))
    check("★code 迴圈不印 intake 觀測行(豁免)★", "intake(觀測" not in g5.stdout, g5.stdout[-300:])
    print("  ✓ t_intake_guard_gate_and_reverify")


def t_refute_verdict_ledger_and_stats():
    """辯方明確表態(Systems/finding-refute,2026-08-27):record 可為辯方判過的發現標
    agree/evidence/concern,鍵是子集(⊆全集,辯方只開庭審低共識≥major);★純記帳不改判閘★
    ——folded/accepted 去向不受表態欄影響;gov --stats 出三態分布。補 2026-08-22
    「辯方三分類先不做」裁定自己點名的缺口(帳無逐席對錯 → 永遠偵測不到重啟條件)。"""
    import json as _j
    v = mkvault(); spec = v / "Projects" / "rv.md"; spec.write_text("s\n", encoding="utf-8"); h = _sha256_of(spec)
    rep = v.parent / "r1-s1.md"; rep.write_text("severity: major\n## f1\nseverity: major\n## f2\nseverity: major\n## f3\nseverity: minor\n引句：「這是一段足夠長的快照內容」\n", encoding="utf-8")
    snap = v.parent / "r1-snapshot.md"; snap.write_text("這是一段足夠長的快照內容 後面還有\n", encoding="utf-8")
    base = ["canary", "record", "none", "--loop", "rv-loop", "--round", "r1", "--auditor", "a", "--severity", "major",
            "--findings", "2", "--findings-set", "f1,f2,f3", "--refuted-set", "none", "--folded-set", "f1,f3", "--accepted-set", "f2",
            "--accept-reason", "f2=辯方反證:a.py:10", "--report", str(rep), "--snapshot", str(snap),
            "--spec", str(spec), "--reviewed", h, "--tier", "standard"]
    r = run(v, *base, "--refute-verdict", "f1=maybe")
    check("值域外 → rc2", r.returncode == 2 and "agree / evidence / concern" in r.stderr, r.stderr)
    r = run(v, *base, "--refute-verdict", "f9=agree")
    check("id 不在全集 → rc2", r.returncode == 2 and "不存在" in r.stderr, r.stderr)
    r = run(v, "canary", "record", "none", "--loop", "rv-x", "--round", "r1", "--auditor", "a",
            "--severity", "major", "--findings", "1", "--report", str(rep), "--snapshot", str(snap),
            "--spec", str(spec), "--reviewed", h, "--tier", "standard", "--refute-verdict", "f1=agree")
    check("沒 findings-set 卻給 verdict → rc2(防靜默丟失)", r.returncode == 2 and "findings-set" in r.stderr, r.stderr)
    r = run(v, *base, "--refute-verdict", "f2=evidence")
    check("子集(只判 f2)→ 記錄成功", r.returncode == 0, r.stderr)
    last = _j.loads((v.parent / ".canary-log.jsonl").read_text(encoding="utf-8").strip().splitlines()[-1])
    check("帳上 refute_verdicts 是子集", last.get("refute_verdicts") == {"f2": "evidence"}, str(last)[:300])
    # 三態齊 + 統計用全新 vault,計數才乾淨(不被上面子集那筆疊加)
    v2 = mkvault(); spec2 = v2 / "Projects" / "rv2.md"; spec2.write_text("s\n", encoding="utf-8"); h2 = _sha256_of(spec2)
    # 快照放一段 ≥10 字的內容、報告引它,才過得了 disposal 的 quote-check(否則兩邊都因錨不到 FAIL,F3 會空過)
    rep2 = v2.parent / "r1-s1.md"; rep2.write_text("severity: major\n## f1\nseverity: major\n## f2\nseverity: major\n## f3\nseverity: minor\n引句：「這是一段足夠長的快照內容」\n", encoding="utf-8")
    snap2 = v2.parent / "r1-snapshot.md"; snap2.write_text("這是一段足夠長的快照內容用來讓引句錨定過\n", encoding="utf-8")
    base2 = ["canary", "record", "none", "--loop", "rv2-loop", "--round", "r1", "--auditor", "a", "--severity", "major",
             "--findings", "2", "--findings-set", "f1,f2,f3", "--refuted-set", "none", "--folded-set", "f1,f3", "--accepted-set", "f2",
             "--accept-reason", "f2=辯方反證:a.py:10", "--report", str(rep2), "--snapshot", str(snap2),
             "--spec", str(spec2), "--reviewed", h2, "--tier", "standard"]
    r = run(v2, *base2, "--refute-verdict", "f1=agree", "--refute-verdict", "f2=evidence", "--refute-verdict", "f3=concern")
    check("三態齊 → 記錄成功", r.returncode == 0, r.stderr)
    last = _j.loads((v2.parent / ".canary-log.jsonl").read_text(encoding="utf-8").strip().splitlines()[-1])
    check("帳上三態", last.get("refute_verdicts") == {"f1": "agree", "f2": "evidence", "f3": "concern"}, str(last)[:300])
    check("★表態欄不覆寫去向:agree/concern 仍 folded、evidence 仍 accepted(存回欄位不變)★",
          last.get("folded_set") == ["f1", "f3"] and last.get("accepted_set") == ["f2"], str(last)[:300])
    # F2(code-refute-verdict r1 correctness 折入):表態與去向的記帳一致性——base 的 f1,f3 folded、f2 accepted
    r = run(v, *base, "--refute-verdict", "f1=evidence")   # f1 在折入卻標降級
    check("evidence 但該 id 沒放行 → rc2(帳對不上)", r.returncode == 2 and "放行清單" in r.stderr, r.stderr)
    r = run(v, *base, "--refute-verdict", "f2=agree")       # f2 在放行卻標維持
    check("agree 但該 id 沒折入 → rc2(帳對不上)", r.returncode == 2 and "折入清單" in r.stderr, r.stderr)
    # blocker 輪讓步(2026-08-29 修回歸):blocker 輪舊規則強制放行清單為空,而反證發現照規矩不折入
    # → 兩條一夾使記帳整筆被擋(自主迴圈當日四次撞上)。本欄讓步:blocker 輪允許 evidence 落折入。
    repb = v.parent / "r1-blocker.md"; repb.write_text("severity: blocker\n## b1\nseverity: blocker\n## b2\nseverity: major\n引句：「這是一段足夠長的快照內容」\n", encoding="utf-8")
    baseb = ["canary", "record", "none", "--loop", "rv-blk", "--round", "r1", "--auditor", "a",
             "--severity", "blocker", "--findings", "2", "--findings-set", "b1,b2", "--refuted-set", "none",
             "--folded-set", "b1,b2", "--report", str(repb), "--snapshot", str(snap),
             "--spec", str(spec), "--reviewed", h, "--tier", "standard"]
    r = run(v, *baseb, "--refute-verdict", "b2=evidence")
    check("★blocker 輪:evidence 落折入 → 放行並提醒(不再死結)★",
          r.returncode == 0 and "這輪是 blocker 輪" in r.stderr, f"rc={r.returncode} {r.stderr[-200:]}")
    lastb = _j.loads((v.parent / ".canary-log.jsonl").read_text(encoding="utf-8").strip().splitlines()[-1])
    check("blocker 輪的辯方表態有進帳(不再被迫留空)", lastb.get("refute_verdicts") == {"b2": "evidence"}, str(lastb)[:200])
    r = run(v, *baseb, "--refute-verdict", "b2=agree", "--refute-verdict", "b1=evidence")
    check("非 blocker 情境的原檢查仍在(b1 標 evidence 但不在放行 → 提醒非擋,因仍是 blocker 輪)",
          r.returncode == 0, r.stderr[-200:])
    r = run(v2, "gov", "--stats", "--since", "9999")
    check("★gov --stats 出辯方三態分布★", "同意是真的 1、拿反證降級 1、只存疑無反證 1" in r.stdout, r.stdout)
    # F3(code-refute-verdict r1 correctness 折入):真跑 disposal 判閘,證明「帶不帶 --refute-verdict 判閘結果一致」
    # ——不是只比對存回欄位(舊斷言名實不符)。同料記到無表態欄的 loop,兩邊真跑處置閘 rc/PASS 必一致。
    g_with = run(v2, "loop", "status", "rv2-loop", "--disposal", "--spec", str(spec2), "--repo", str(v2.parent))
    base3 = [("rv3-loop" if x == "rv2-loop" else x) for x in base2]  # 同料、同去向、無 --refute-verdict
    r = run(v2, *base3)
    check("同料無表態欄記錄成功", r.returncode == 0, r.stderr)
    g_without = run(v2, "loop", "status", "rv3-loop", "--disposal", "--spec", str(spec2), "--repo", str(v2.parent))
    check("★帶 --refute-verdict 真跑處置閘 PASS(非空過),且帶不帶結果一致——坐實判閘不讀表態欄★",
          "PASS" in g_with.stdout and g_with.returncode == 0
          and g_with.returncode == g_without.returncode and ("PASS" in g_with.stdout) == ("PASS" in g_without.stdout),
          f"with rc={g_with.returncode} PASS={'PASS' in g_with.stdout} / without rc={g_without.returncode} PASS={'PASS' in g_without.stdout}\n{g_with.stdout[-260:]}")
    print("  ✓ t_refute_verdict_ledger_and_stats")


def t_search_cjk_nospace_hint():
    """中文黏成一串 0 筆 → 提示加空白(Landmark CLAUDE.md 2026-08-11 的手寫規則,2026-08-22 收進工具與注入範本)。"""
    v = mkvault()
    write(v, "Systems/Pay.md", "---\ntype: system\nstatus: doing\nsummary: |-\n  KEY:作廢訂單時收回點數\n---\n# Pay\n作廢 訂單 要 收回 點數。\n")
    r = run(v, "search", "作廢訂單點數怎麼收回")
    check("★黏成一串 0 筆 → 提示加空白★", "加空白" in r.stderr and "作廢 收回 點數" in r.stderr, r.stderr)
    r2 = run(v, "search", "作廢 收回 點數")
    check("加空白後命中,不提示", "Pay" in r2.stdout and "加空白" not in r2.stderr, r2.stdout + r2.stderr)
    r3 = run(v, "search", "nothinghere")
    check("英文 0 筆不提示(不是斷詞問題)", "加空白" not in r3.stderr, r3.stderr)
    r4 = run(v, "search", "作廢訂單點數怎麼收回", "--files-only")
    check("--files-only(機器消費)不提示", "加空白" not in r4.stderr, r4.stderr)
    print("  ✓ t_search_cjk_nospace_hint")


def t_context_big_output_hints_brief():
    """大節點 context 提示 --brief(Landmark 2026-08-11 實測 43KB→19KB;2026-08-22 收進工具):>20KB 才提示,--brief 不提示。"""
    v = mkvault()
    # write() 自己包 --- ,fm 只給內容(第一版把 --- 也塞進去 → 雙 frontmatter 全壞、輸出 760B、測試假綠)
    write(v, "Systems/Big.md", "type: system\nstatus: doing\nsummary: |-\n  KEY:big", "# Big\n" + ("很長的內容行。" * 40 + "\n") * 120)
    for i in range(100):
        write(v, f"Systems/N{i}.md", f"type: system\nstatus: doing\nsummary: |-\n  KEY:鄰居 {i} " + "說明文字" * 60 + "\nrelated:\n  - \"[[Systems/Big]]\"", f"# N{i}\n")
    r = run(v, "context", "Systems/Big")
    big_out = len(r.stdout.encode("utf-8")) > 20_000
    check("★前置★ fixture 的 context 輸出真的 >20KB(否則下一條是假綠)", big_out, f"{len(r.stdout.encode())}B")
    check("★輸出 >20KB 時提示 --brief★", "--brief" in r.stderr and "提醒" in r.stderr, f"{len(r.stdout.encode())}B {r.stderr[-200:]}")
    r2 = run(v, "context", "Systems/Big", "--brief")
    check("--brief 不提示", "這篇的脈絡輸出" not in r2.stderr, r2.stderr)
    r3 = run(v, "context", "Systems/N1")
    check("小節點不提示", "這篇的脈絡輸出" not in r3.stderr, r3.stderr)
    print("  ✓ t_context_big_output_hints_brief")


def _mk_bound_tests_repo(d, run_cmd='python3 tests/run.py {method}', contract_test="t_pay_ok"):
    """受波及合約測試真跑閘 fixture:Systems/Pay 綁 [test:<contract_test>] 指向 app/pay.py;
    tests/run.py 是假的測試執行器:方法名存在且 tests/RED 不存在 → rc0,否則 rc1。"""
    import subprocess as _sp, json as _j
    d = Path(d)
    _sp.run(["git", "init", "-q", str(d)])
    (d / "app").mkdir(); (d / "app" / "pay.py").write_text("def charge(x):\n    return x\n", encoding="utf-8")
    (d / "tests").mkdir()
    (d / "tests" / "test_pay.py").write_text("def t_pay_ok():\n    assert True\n", encoding="utf-8")
    (d / "tests" / "run.py").write_text(
        "import sys, os\n"
        "m = sys.argv[1] if len(sys.argv) > 1 else ''\n"
        "here = os.path.dirname(__file__)\n"
        "red = os.path.exists(os.path.join(here, 'RED'))\n"
        "# ★找不到指定的測試要回非零★(消費專案接入靜默失效 [F]):真的測試執行器都這樣,\n"
        "# 假執行器原本不管傳什麼都回 0,那等於「沒有過濾能力」——閘的冒煙測試會判它不可信。\n"
        "known = ('t_pay_ok',)   # 這個假 repo 裡真的存在的測試名\n"
        "if m and m not in known:\n"
        "    print('no such test', m); sys.exit(2)\n"
        "# ★輸出要說出「跑了幾支」★(消費專案接入靜默失效 [F],2026-09-09 r1 折入):\n"
        "# 閘現在的主力證據是從測試工具自己的輸出裡看「執行了 N 支」——真的 pytest 印\n"
        "# 「1 passed in 0.01s」,xcodebuild 印「Executed 1 test」。假執行器不印的話,\n"
        "# 對閘來說跟「回成功但一支都沒跑」長得一模一樣,而那正是這道閘要抓的假綠。\n"
        "print('ran', m)\n"
        "if not red:\n"
        "    print('1 passed in 0.01s')\n"
        "sys.exit(1 if red else 0)\n", encoding="utf-8")
    (d / ".lumos").mkdir()
    cfg = {"test_profile": "python", "test": {"method_regex": "(?m)^def (t_[A-Za-z0-9_]+)\\s*\\("}}
    if run_cmd:
        cfg["test"]["run_cmd"] = run_cmd
    (d / ".lumos" / "config.json").write_text(_j.dumps(cfg), encoding="utf-8")
    kg = d / "docs" / "x-knowledge"; (kg / "Systems").mkdir(parents=True)
    (kg / "Systems" / "Pay.md").write_text(
        "---\ntype: system\nstatus: doing\nsummary: |-\n  FLOW:charge\n"
        f"  KEY:★INVARIANT★ 金額不得為負 [test:{contract_test}] [audit:x/2026-08-22]\n  DEP:`app/pay.py`\n---\n# Pay\n主邏輯在 `app/pay.py`。\n", encoding="utf-8")
    def commit(m):
        _sp.run(["git", "-C", str(d), "add", "-A"])
        _sp.run(["git", "-C", str(d), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", m, "--no-verify"])
    commit("base")
    (d / "app" / "pay.py").write_text("def charge(x):\n    return abs(x)\n", encoding="utf-8")
    commit("change pay")
    return d


def t_bound_tests_shared_impact_payload():
    """★兩個消費者吃的必須是同一份波及結果★(2026-09-07 全 repo 審視 #17,設計 [S1] 第 3 步)。

    推送關卡對每個 ref 算一次波及,同步點名與合約測試閘各讀一次。以前兩邊各自呼叫,
    等於一次推送算兩次——而「不要算兩次」正是這一案 r1 拿來否決原設計的那個成本。

    ★為什麼是機械守衛不是回頭條件★(r3 兩席都判 blocking):
    同步點名★從不寫治理帳★,所以「它印了東西但那道閘說沒有」這件事,帳上根本查不到
    ——原本寫的那條回頭條件看起來能查、其實不能。改成每次推送前就驗。

    做法:餵一份**合成的**結果檔進去,兩邊算出來的節點集合必須一樣。
    把其中一邊改成自己重算(不吃那份檔)就會翻紅。
    """
    import json as _j
    import subprocess as _sp
    import shutil as _sh
    d = _mk_bound_tests_repo(tempfile.mkdtemp(prefix="gctl-btshare-"))
    lumos_real = str(Path(GRAPHCTL).resolve())
    try:
        # 合成一份「只點名 Systems/Pay」的波及結果——這是現場的重點:
        # 如果哪一邊偷偷自己重算,它算出來的東西不會剛好只有這一篇。
        payload = {"range": "SYNTHETIC..RANGE",
                   "files": ["app/pay.py"],
                   "results": [{"node": "Systems/Pay.md", "pinned": True, "contract": "INVARIANT",
                                "score": 9.99, "kind": "direct", "files": ["app/pay.py"]}],
                   "sync": {"touched_nodes": [],
                            "missing": [{"node": "Systems/Pay.md", "pinned": True,
                                         "score": 9.99, "files": ["app/pay.py"]}]},
                   "meta": {"files": 1, "pinned": 1, "free_kept": 0, "free_total": 0, "per_file": []}}
        pj = Path(d) / "impact.json"
        pj.write_text(_j.dumps(payload, ensure_ascii=False), encoding="utf-8")

        # 消費者①:同步點名
        r1 = _sp.run([sys.executable, lumos_real, "impact", "--sync-only",
                      "--from-json", str(pj), "--repo", str(d)],
                     capture_output=True, text=True)
        check("★消費者①(同步點名)要吃那份檔,而且點名的就是檔裡那一篇★",
              "Systems/Pay" in r1.stdout, r1.stdout + r1.stderr[-200:])
        check("★而且不准去碰那個假造的範圍★(碰了代表它自己又算了一次)",
              "SYNTHETIC..RANGE" not in r1.stderr, r1.stderr[-300:])

        # 消費者②:合約測試閘
        r2 = _sp.run([sys.executable, lumos_real, "bound-tests", "--from-json", str(pj),
                      "--repo", str(d), "--advisory", "--json"],
                     capture_output=True, text=True)
        v = _j.loads(r2.stdout)
        check("★消費者②(合約測試閘)吃同一份,而且真的跑到那篇綁的測試★",
              v["status"] == "green" and v["ran"] == 1, r2.stdout + r2.stderr[-300:])

        # ★現場成立★:那個假造的範圍本身是算不出東西的——所以上面兩條只可能來自那份檔
        r3 = _sp.run([sys.executable, lumos_real, "bound-tests", "--diff", "SYNTHETIC..RANGE",
                      "--repo", str(d), "--advisory", "--json"],
                     capture_output=True, text=True)
        v3 = _j.loads(r3.stdout)
        check("★前置★ 現場成立:同一個範圍自己重算是算不出東西的",
              v3["status"] != "green", r3.stdout)

        # 讀不到那份檔:兩邊各自降級,一個失敗不准拖垮另一個
        r4 = _sp.run([sys.executable, lumos_real, "impact", "--sync-only",
                      "--from-json", str(Path(d) / "nope.json"), "--repo", str(d)],
                     capture_output=True, text=True)
        check("★讀不到 → 同步點名維持靜默、rc 不變★",
              r4.returncode == 0 and "Systems/Pay" not in r4.stdout, r4.stdout + r4.stderr[-200:])
        r5 = _sp.run([sys.executable, lumos_real, "bound-tests",
                      "--from-json", str(Path(d) / "nope.json"), "--repo", str(d), "--advisory"],
                     capture_output=True, text=True)
        check("★讀不到 → 合約測試閘記帳放行,而且講得出是這一步壞了★",
              r5.returncode == 0 and "讀不到" in r5.stderr, r5.stderr[-300:])
        check("而且帳上要記成 range-unavailable,不要混進「真的沒東西可跑」",
              "range-unavailable" in _bound_gov_kinds(d), str(_bound_gov_kinds(d)))

        # ★人裁的核心:低風險不擋,高風險擋★(2026-09-07 Enzo)
        # 不選「低風險也擋」的理由:擋下去最可能的結果不是人去修測試,是人改走 --no-verify
        # ——而推送關卡自己在別的地方就把那條當第三選項在教,那條零留痕。
        (Path(d) / "tests" / "RED").write_text("", encoding="utf-8")
        ra = _sp.run([sys.executable, lumos_real, "bound-tests", "--from-json", str(pj),
                      "--repo", str(d), "--advisory"], capture_output=True, text=True)
        check("★前置★ 現場成立:那支測試真的紅了", "沒過" in ra.stderr, ra.stderr[-300:])
        check("★低風險(--advisory):紅了照樣印,但★不擋★(rc=0)",
              ra.returncode == 0, f"rc={ra.returncode}\n{ra.stderr[-300:]}")
        check("★而且要講「這是測試紅了,不是還沒審查」★"
              "(補一筆代碼審留痕修不好一支紅掉的測試,而舊路徑的訊息正是叫人去補留痕)",
              "不是「還沒審查」" in ra.stderr, ra.stderr[-400:])
        check("低風險的紅要記成 red-advisory", "red-advisory" in _bound_gov_kinds(d),
              str(_bound_gov_kinds(d)))
        rb = _sp.run([sys.executable, lumos_real, "bound-tests", "--from-json", str(pj),
                      "--repo", str(d)], capture_output=True, text=True)
        check("★不帶 --advisory(高風險那條路):紅了要擋(rc=1)★",
              rb.returncode == 1, f"rc={rb.returncode}\n{rb.stderr[-300:]}")
        check("高風險的紅要記成 red-blocked(兩者後果不同,不能混帳)",
              "red-blocked" in _bound_gov_kinds(d), str(_bound_gov_kinds(d)))
        # ★hard 欄位要跟著 kind 改名一起改★(代碼審 r1 外家否決席判 major):
        # 舊碼比對的是舊的 "red",改名後高風險真的擋下去的那筆會被記成 hard:false,
        # 而舊的呈現端依 hard 分「硬擋/軟」,會把真硬擋報成軟事件。
        _hard = _bound_gov_hard(d)
        check("★真的擋下去的那筆,hard 要是 true★", _hard.get("red-blocked") is True, str(_hard))
        check("★只提醒的那筆,hard 要是 false★", _hard.get("red-advisory") is False, str(_hard))
    finally:
        _sh.rmtree(d, ignore_errors=True)
    # ★不可過濾的測試指令 + 低風險 → 不跑,誠實記★(設計 [S4])
    # 沒有 {method} 佔位符就只能整套跑,逾時上限 600 秒。低風險推送不值得付這個。
    # ★不要假裝這種情況也守住了★——所以記一個自己的類別,不混進 green。
    d2 = _mk_bound_tests_repo(tempfile.mkdtemp(prefix="gctl-btwhole-"),
                              run_cmd="python3 tests/run.py")   # 沒有 {method}
    try:
        pj2 = Path(d2) / "impact.json"
        pj2.write_text(_j.dumps({"range": "SYNTHETIC..RANGE", "files": ["app/pay.py"],
                                 "results": [{"node": "Systems/Pay.md", "pinned": True,
                                              "contract": "INVARIANT", "score": 9.99,
                                              "kind": "direct", "files": ["app/pay.py"]}],
                                 "sync": {"touched_nodes": [], "missing": []},
                                 "meta": {}}, ensure_ascii=False), encoding="utf-8")
        rw = _sp.run([sys.executable, lumos_real, "bound-tests", "--from-json", str(pj2),
                      "--repo", str(d2), "--advisory", "--json"], capture_output=True, text=True)
        vw = _j.loads(rw.stdout)
        check("★測試指令不可過濾 + 低風險 → 不跑,記 whole-suite-deferred★",
              vw["status"] == "whole-suite-deferred", rw.stdout + rw.stderr[-200:])
        check("★而且不准混進 green★(混了就是假裝這種情況也守住了)",
              vw["status"] != "green", rw.stdout)
        check("訊息要講怎麼修好它(把指令改成可過濾的)",
              "{method}" in vw["reason"], vw["reason"])
        check("帳上要記得到那個類別", "whole-suite-deferred" in _bound_gov_kinds(d2),
              str(_bound_gov_kinds(d2)))
        # 高風險照舊跑整套
        rwh = _sp.run([sys.executable, lumos_real, "bound-tests", "--from-json", str(pj2),
                       "--repo", str(d2), "--json"], capture_output=True, text=True)
        vwh = _j.loads(rwh.stdout)
        check("★高風險照舊跑整套★(不可過濾不是不跑的理由,只是低風險不值得付)",
              vwh["status"] == "green" and vwh["ran"] >= 1, rwh.stdout + rwh.stderr[-200:])
    finally:
        _sh.rmtree(d2, ignore_errors=True)
    # ★首推的起點要用 merge-base,不是主線 tip 本身★(代碼審 r1 外家否決席判 blocker)
    # `主線..HEAD` 是端點比對——主線獨有的改動會被★反向★算進這次推送。
    # 誤點到的合約如果有紅測試,高風險那條路會擋掉一次本來該過的推送。
    d3 = _mk_bound_tests_repo(tempfile.mkdtemp(prefix="gctl-btmb-"))
    try:
        def g(*a):
            return _sp.run(["git", "-C", str(d3), *a], capture_output=True, text=True)
        base = g("rev-parse", "HEAD").stdout.strip()
        g("checkout", "-q", "-b", "feature")
        (Path(d3) / "app" / "onlyfeature.py").write_text("x = 1\n", encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "feature only")
        feat = g("rev-parse", "HEAD").stdout.strip()
        main_branch = "main" if g("rev-parse", "--verify", "-q", "main").returncode == 0 else "master"
        g("checkout", "-q", main_branch)
        # ★主線獨有的改動要碰到「綁了合約的那個檔」★,否則兩種算法都不會紅、這條測不到東西
        # (第一版就是這樣:主線只改一個沒綁合約的檔,翻紅釘照樣全綠——今天第七次同型)。
        (Path(d3) / "app" / "pay.py").write_text("def charge(x):\n    return x + 0\n", encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "main touches contract file")
        g("checkout", "-q", "feature")
        # ★RED 標記要在切回 feature 之後才建,而且不 commit★:
        # 第一版在主線那個 commit 裡建,切回 feature 就不在工作目錄了,測試根本不會紅
        # ——對照組因此是綠的,整條測不到東西(今天第八次「現場沒搭起來」)。
        (Path(d3) / "tests" / "RED").write_text("", encoding="utf-8")
        check("★前置★ 現場成立:主線比 feature 多一個 commit,而且那個 commit 碰到綁合約的檔",
              g("rev-parse", main_branch).stdout.strip() != base, "現場沒搭起來,下面測不到")
        rmb = _sp.run([sys.executable, lumos_real, "bound-tests", "--diff",
                       f"4b825dc642cb6eb9a060e54bf8d69288fbee4904..{feat}",
                       "--repo", str(d3), "--advisory", "--json"], capture_output=True, text=True)
        vmb = _j.loads(rmb.stdout)
        # 主線獨有的檔不該出現在這次推送的範圍裡。用 impact 直接看範圍算出哪些檔最直接。
        rng_probe = _sp.run([sys.executable, lumos_real, "impact", "--diff",
                             f"{g('rev-parse', main_branch).stdout.strip()}..{feat}",
                             "--json", "--repo", str(d3)], capture_output=True, text=True)
        endpoint_files = _j.loads(rng_probe.stdout).get("files", []) if rng_probe.stdout.strip() else []
        check("★前置★ 現場成立:端點比對真的會把主線獨有的改動算進來(這就是那個 bug)",
              any("pay.py" in f for f in endpoint_files), str(endpoint_files))
        # 對照組:端點比對真的會紅(把主線獨有的改動算進來,誤點到那條合約)
        rend = _sp.run([sys.executable, lumos_real, "bound-tests", "--diff",
                        f"{g('rev-parse', main_branch).stdout.strip()}..{feat}",
                        "--repo", str(d3), "--advisory", "--json"], capture_output=True, text=True)
        check("★前置★ 現場成立:端點比對真的會誤判成紅(這就是那個 bug 的後果)",
              _j.loads(rend.stdout)["status"] == "red", rend.stdout)
        check("★首推的範圍不准把主線獨有的改動算進來★(要用 merge-base,不是主線 tip;"
              "誤點到的合約若有紅測試,高風險那條路會擋掉一次本來該過的推送)",
              vmb["status"] != "red", rmb.stdout + rmb.stderr[-300:])
    finally:
        _sh.rmtree(d3, ignore_errors=True)

    # ★範圍換過了就不能再吃那份算好的結果★(同席 major)
    # pre-push 給的 payload 是拿「空樹..HEAD」算的(整個 repo 都是 diff),
    # 而範圍已經換成「跟主線的共同祖先..HEAD」。照樣吃那份 = 首推跑滿全部,
    # 正是設計明令要避免的那條稅。
    d4 = _mk_bound_tests_repo(tempfile.mkdtemp(prefix="gctl-btstale-"))
    try:
        headx = _sp.run(["git", "-C", str(d4), "rev-parse", "HEAD"],
                        capture_output=True, text=True).stdout.strip()
        (Path(d4) / "tests" / "RED").write_text("", encoding="utf-8")   # 真跑一定紅
        pj4 = Path(d4) / "impact.json"
        pj4.write_text(_j.dumps({"range": "WHOLE..REPO", "files": ["app/pay.py"],
                                 "results": [{"node": "Systems/Pay.md", "pinned": True,
                                              "contract": "INVARIANT", "score": 9.9,
                                              "kind": "direct", "files": ["app/pay.py"]}],
                                 "sync": {"touched_nodes": [], "missing": []},
                                 "meta": {}}, ensure_ascii=False), encoding="utf-8")
        rs = _sp.run([sys.executable, lumos_real, "bound-tests", "--from-json", str(pj4),
                      "--diff", f"4b825dc642cb6eb9a060e54bf8d69288fbee4904..{headx}",
                      "--repo", str(d4), "--advisory", "--json"], capture_output=True, text=True)
        vs = _j.loads(rs.stdout)
        check("★範圍被換過時,不准再吃那份用舊範圍算出來的結果★"
              "(吃了就是首推跑滿全部——設計明令要避免的那條稅)",
              vs["status"] != "red", rs.stdout + rs.stderr[-300:])
    finally:
        _sh.rmtree(d4, ignore_errors=True)

    # ★多平台混合:可過濾的照跑,不可過濾的個別 deferred★(同席 major)
    # 舊寫法是整批判——只要有一個平台可過濾就整批照跑,於是不可過濾的那幾個平台
    # 照樣被跑整套(單套逾時 600 秒),低風險推送當場卡住。
    # ★壞掉的 payload 也要擋在門口★(同席 major):合法 JSON 但形狀不對,
    # 以前會通過驗證然後在下游拋例外、被 || true 吞掉,不是按設計記 range-unavailable。
    d5 = _mk_bound_tests_repo(tempfile.mkdtemp(prefix="gctl-btbad-"))
    try:
        for bad in ('{"results":[1],"sync":[]}', '{"results":"x"}', '{"sync":{}}', 'not json'):
            bj = Path(d5) / "bad.json"
            bj.write_text(bad, encoding="utf-8")
            rb2 = _sp.run([sys.executable, lumos_real, "bound-tests", "--from-json", str(bj),
                           "--repo", str(d5), "--advisory", "--json"], capture_output=True, text=True)
            check(f"★形狀不對的結果檔要擋在門口,記 range-unavailable★({bad[:22]})",
                  rb2.returncode == 0 and '"range-unavailable"' in rb2.stdout,
                  rb2.stdout[:200] + rb2.stderr[-200:])
    finally:
        _sh.rmtree(d5, ignore_errors=True)

    # ★別人可寫的結果檔不准信★(代碼審 r1 架構對齊席:這個 repo 已經有一套硬化過的
    # 「算一次、之後讀」——dispatch-lens 的快取會先驗 st_uid 與 group/other 可不可寫,
    # 註解明寫「$TMPDIR 路徑可預測可偽造」。而這裡收的正是命令列傳進來的 $TMPDIR 路徑。)
    d6 = _mk_bound_tests_repo(tempfile.mkdtemp(prefix="gctl-btperm-"))
    try:
        pj6 = Path(d6) / "impact.json"
        pj6.write_text(_j.dumps({"range": "X..Y", "files": ["app/pay.py"],
                                 "results": [{"node": "Systems/Pay.md", "pinned": True,
                                              "contract": "INVARIANT", "score": 9.9,
                                              "kind": "direct", "files": ["app/pay.py"]}],
                                 "sync": {"touched_nodes": [], "missing": []},
                                 "meta": {}}, ensure_ascii=False), encoding="utf-8")
        rok = _sp.run([sys.executable, lumos_real, "bound-tests", "--from-json", str(pj6),
                       "--repo", str(d6), "--advisory", "--json"], capture_output=True, text=True)
        check("★前置★ 現場成立:權限正常時這份檔是信得過的",
              _j.loads(rok.stdout)["status"] == "green", rok.stdout)
        import os as _os6
        _os6.chmod(pj6, 0o666)   # group/other 可寫
        rbad = _sp.run([sys.executable, lumos_real, "bound-tests", "--from-json", str(pj6),
                        "--repo", str(d6), "--advisory", "--json"], capture_output=True, text=True)
        check("★別人也能寫的結果檔要當成讀不到,記 range-unavailable★",
              '"range-unavailable"' in rbad.stdout, rbad.stdout[:250])
    finally:
        _sh.rmtree(d6, ignore_errors=True)

    # ★耗時要真的落在帳上的獨立欄位★(設計 [S6];放進回傳的 dict 不算,
    # 因為回傳值不落盤,而回頭條件看的是帳)
    d7 = _mk_bound_tests_repo(tempfile.mkdtemp(prefix="gctl-btsecs-"))
    try:
        pj7 = Path(d7) / "impact.json"
        pj7.write_text(_j.dumps({"range": "X..Y", "files": ["app/pay.py"],
                                 "results": [{"node": "Systems/Pay.md", "pinned": True,
                                              "contract": "INVARIANT", "score": 9.9,
                                              "kind": "direct", "files": ["app/pay.py"]}],
                                 "sync": {"touched_nodes": [], "missing": []},
                                 "meta": {}}, ensure_ascii=False), encoding="utf-8")
        _sp.run([sys.executable, lumos_real, "bound-tests", "--from-json", str(pj7),
                 "--repo", str(d7), "--advisory"], capture_output=True, text=True)
        rows = []
        gp = Path(d7) / "docs" / ".governance-log.jsonl"
        for line in (gp.read_text(encoding="utf-8").splitlines() if gp.exists() else []):
            try:
                rr = _j.loads(line)
            except Exception:
                continue
            if rr.get("gate") == "bound-tests" and rr.get("kind") == "green":
                rows.append(rr)
        check("★前置★ 現場成立:帳上真的有一筆 green", bool(rows), "沒有 green 那筆,下面測不到")
        if rows:
            check("★跑測試的耗時要是帳上的獨立欄位★(塞在自由文字裡回頭條件量不到)",
                  "secs" in rows[-1], str(rows[-1]))
            check("★算波及的耗時要另外一個欄位★(兩段成本成因不同,不能加在一起)",
                  "calc_secs" in rows[-1], str(rows[-1]))
    finally:
        _sh.rmtree(d7, ignore_errors=True)

    print("  ✓ t_bound_tests_shared_impact_payload")


def _bound_gov_hard(d):
    """治理帳裡 gate=bound-tests 每個 kind 對應的 hard 值(最後一筆為準)。"""
    import json as _j
    p = Path(d) / "docs" / ".governance-log.jsonl"
    out = {}
    if not p.exists():
        return out
    for line in p.read_text(encoding="utf-8").splitlines():
        try:
            r = _j.loads(line)
        except Exception:
            continue
        if r.get("gate") == "bound-tests":
            out[r.get("kind")] = r.get("hard")
    return out


def _bound_gov_kinds(d):
    """治理帳裡 gate=bound-tests 的 kind 清單(給合約測試閘那幾支測試共用)。"""
    import json as _j
    p = Path(d) / "docs" / ".governance-log.jsonl"
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        try:
            r = _j.loads(line)
        except Exception:
            continue
        if r.get("gate") == "bound-tests":
            out.append(r.get("kind"))
    return out


def t_bound_tests_gate():
    """受波及合約測試真跑閘(Projects/受波及合約測試真跑閘_計劃,design-loop bound-tests-gate-c r1 PASS):
    code-loop check 在判 tier 前,把 impact 固定席上合約綁的 [test:] 真跑;紅/懸空/方法名不合法 → BLOCKED;
    沒 run_cmd 等四情境 fail-open 但寫帳;--skip-bound-tests 留痕。"""
    import subprocess as _sp, json as _j, os as _os, shutil as _sh
    lumos_real = str(Path(__file__).resolve().parent / "lumos")
    def check_cmd(d, *extra, env=None):
        e = dict(_os.environ); e.pop("LUMOS_SKIP_BOUND_TESTS", None); e.update(env or {})
        return _sp.run([sys.executable, lumos_real, "code-loop", "check", "--diff", "HEAD~1..HEAD", "--json", "--repo", str(d), *extra],
                       capture_output=True, text=True, env=e)
    def gov_kinds(d):
        p = Path(d) / "docs" / ".governance-log.jsonl"
        return [_j.loads(l)["kind"] for l in p.read_text(encoding="utf-8").splitlines() if '"bound-tests"' in l] if p.exists() else []
    # ① 綠:合約測試真跑綠 → 不擋,verdict 帶 bound_tests.ran=1
    d = _mk_bound_tests_repo(tempfile.mkdtemp(prefix="gctl-bt-"))
    r = check_cmd(d); v = _j.loads(r.stdout)
    check("★綠:真跑 1 支、不擋★", r.returncode == 0 and not v["blocked"] and v.get("bound_tests", {}).get("ran") == 1, r.stdout + r.stderr[-300:])
    check("綠寫治理帳 gate=bound-tests kind=green", "green" in gov_kinds(d), str(gov_kinds(d)))
    # ② 紅:同一支測試翻紅 → BLOCKED,訊息點名合約與測試
    (Path(d) / "tests" / "RED").write_text("", encoding="utf-8")
    r = check_cmd(d); v = _j.loads(r.stdout)
    check("★紅:BLOCKED rc1,點名 Pay 與 t_pay_ok★", r.returncode == 1 and v["blocked"] and "Pay" in v["reason"] and "t_pay_ok" in v["reason"], r.stdout)
    # ★2026-09-07 起 red 拆成 red-advisory / red-blocked★(全 repo 審視 #17 設計 [S6]):
    # 低風險推送從此也跑這些測試,但只提醒不擋。兩者後果完全不同,混成同一個 kind
    # 就回答不了人裁時掛的那條回頭條件(「只提醒到底夠不夠」)。
    check("紅寫治理帳 kind=red-blocked(擋的那條路)", "red-blocked" in gov_kinds(d), str(gov_kinds(d)))
    # ③ 逃生門:--skip-bound-tests --note → 不擋,kind=skipped
    r = check_cmd(d, "--skip-bound-tests", "--note", "外部 DB 不在"); v = _j.loads(r.stdout)
    # ★skipped 也拆成 flag / env★(同上):旗標是人當下決定並留了理由,
    # 環境變數多半是 CI 常態設定,混在一起分不出哪一種在發生。
    check("逃生門:不擋且留痕 skipped-flag", r.returncode == 0 and "skipped-flag" in gov_kinds(d),
          r.stdout + r.stderr[-200:] + str(gov_kinds(d)))
    r = check_cmd(d, "--skip-bound-tests")
    check("逃生門沒 --note → 拒絕(rc2)", r.returncode == 2, r.stderr[-200:])
    # ④ CI 環境變數跳過
    r = check_cmd(d, env={"LUMOS_SKIP_BOUND_TESTS": "1"}); v = _j.loads(r.stdout)
    check("LUMOS_SKIP_BOUND_TESTS=1 → 不擋", r.returncode == 0 and not v["blocked"], r.stdout)
    _sh.rmtree(d, ignore_errors=True)
    # ⑤ 懸空:合約綁不存在的測試名,即使 run_cmd 會回 0 也要紅(假綠第一防)
    d = _mk_bound_tests_repo(tempfile.mkdtemp(prefix="gctl-bt2-"), contract_test="t_ghost")
    r = check_cmd(d); v = _j.loads(r.stdout)
    check("★懸空測試名 → 紅(不靠 rc)★", r.returncode == 1 and "t_ghost" in v["reason"], r.stdout)
    _sh.rmtree(d, ignore_errors=True)
    # ⑥ 沒 run_cmd → 不擋,但寫帳 no-config(零觸發要看得見)
    d = _mk_bound_tests_repo(tempfile.mkdtemp(prefix="gctl-bt3-"), run_cmd=None)
    r = check_cmd(d); v = _j.loads(r.stdout)
    check("沒 run_cmd → 不擋、帳記 no-config", r.returncode == 0 and "no-config" in gov_kinds(d), r.stdout + str(gov_kinds(d)))
    r = _sp.run([sys.executable, lumos_real, "gov", "--stats", "--since", "9999", "--repo", str(d)] if False else [sys.executable, lumos_real, "--vault", str(Path(d) / "docs" / "x-knowledge"), "gov", "--stats", "--since", "9999"], capture_output=True, text=True)
    check("gov --stats 列 bound-tests 閘", "bound-tests" in r.stdout, r.stdout[-600:])
    _sh.rmtree(d, ignore_errors=True)
    # ⑦ 外審 blocker:設定檔壞(多平台沒填 default_platform)→ 不能炸成假 rc1,要 fail-open 記 no-config
    d = _mk_bound_tests_repo(tempfile.mkdtemp(prefix="gctl-bt4-"))
    (Path(d) / ".lumos" / "config.json").write_text(_j.dumps({"platforms": {"a": {"profile": "python", "root": "."}, "b": {"profile": "python", "root": "."}}}), encoding="utf-8")
    r = check_cmd(d)
    ok_json = r.stdout.strip().startswith("{")
    check("★設定檔壞 → 不炸、fail-open、帳記 no-config★", r.returncode == 0 and ok_json and "no-config" in gov_kinds(d), r.stdout[:200] + r.stderr[-300:])
    _sh.rmtree(d, ignore_errors=True)
    # ⑧ 外審 major:新分支首推 EMPTY_TREE..sha → 整 repo 當 diff 沒意義 → fail-open
    d = _mk_bound_tests_repo(tempfile.mkdtemp(prefix="gctl-bt5-"))
    (Path(d) / "tests" / "RED").write_text("", encoding="utf-8")   # 若真跑會紅
    head = _sp.run(["git", "-C", str(d), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    r = _sp.run([sys.executable, lumos_real, "code-loop", "check", "--diff", f"4b825dc642cb6eb9a060e54bf8d69288fbee4904..{head}", "--json", "--repo", str(d)], capture_output=True, text=True)
    v = _j.loads(r.stdout)
    # ★2026-09-07 起首推改用主線 tip 當起點★(設計 [S3]):
    # 舊行為是直接記 diff-unavailable 放行,所以「每次推送都跑」在首推時是假的;
    # 但也不能拿掉特例讓它跑滿全部——那等於每個新分支的第一次推送都要跑滿全部合約測試。
    # 新行為:起點換成主線 tip。這個 fixture 的主線就是 HEAD,所以算出來是空 diff、
    # 不會跑到那支會紅的測試(tests/RED 在,真跑一定紅)。
    check("★新分支首推:不跑滿全部、不擋★",
          not v["blocked"] and v.get("bound_tests", {}).get("status") != "red", r.stdout)
    check("★而且不再是舊的 diff-unavailable★(那條代表「放棄計算」,現在是真的換了起點)",
          v.get("bound_tests", {}).get("status") != "diff-unavailable", r.stdout)
    _sh.rmtree(d, ignore_errors=True)

    # ⑨ 首推 + 連主線都問不到(全新的 repo,沒有 main/master)→ range-unavailable
    d = _mk_bound_tests_repo(tempfile.mkdtemp(prefix="gctl-bt6-"))
    _sp.run(["git", "-C", str(d), "checkout", "-q", "-b", "feature-only"], capture_output=True)
    _sp.run(["git", "-C", str(d), "branch", "-q", "-D", "main"], capture_output=True)
    _sp.run(["git", "-C", str(d), "branch", "-q", "-D", "master"], capture_output=True)
    head = _sp.run(["git", "-C", str(d), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    r = _sp.run([sys.executable, lumos_real, "code-loop", "check", "--diff",
                 f"4b825dc642cb6eb9a060e54bf8d69288fbee4904..{head}", "--json", "--repo", str(d)],
                capture_output=True, text=True)
    v = _j.loads(r.stdout)
    check("★前置★ 現場成立:真的沒有 main/master 了",
          _sp.run(["git", "-C", str(d), "rev-parse", "--verify", "-q", "main"],
                  capture_output=True).returncode != 0, "main 還在,這條測不到目標")
    check("★連主線都問不到 → range-unavailable、不擋★(誠實記,不假裝守住了)",
          not v["blocked"] and v.get("bound_tests", {}).get("status") == "range-unavailable", r.stdout)
    check("而且帳上要記得到那個類別", "range-unavailable" in gov_kinds(d), str(gov_kinds(d)))
    _sh.rmtree(d, ignore_errors=True)
    print("  ✓ t_bound_tests_gate")


def t_code_exts_lists_agree():
    """(2026-09-11 起五份:加上 lumos 主程式每支檔有家用的那份;名稱不帶份數——份數會變,原名 four_lists 在第五份加進來時就跟內容對不上了。)
    體檢 #7(2026-08-21):「什麼算 code 檔」有四份獨立清單(pre-commit/post-commit 的 bash regex、
    check-graph-sync.py/_hookshared.py 的 CODE_EXTS),零漂移守衛,且全部漏 .sh——當天
    scripts/external-seat.sh 溜過同步閘。本測試釘各份一致,並要求含 shell 腳本副檔名。"""
    import re as _re
    root = Path(GRAPHCTL).resolve().parent
    def bash_set(path):
        m = _re.search(r"CODE_EXTS_RE='\\\.\(([^)]*)\)\$'", path.read_text(encoding="utf-8"))
        return set("." + x for x in m.group(1).split("|")) if m else set()
    def py_set(path):
        src = path.read_text(encoding="utf-8")
        m = _re.search(r"^CODE_EXTS\s*=\s*\{(.*?)^\}", src, _re.S | _re.M)
        return set(_re.findall(r'"(\.[a-z0-9]+)"', m.group(1))) if m else set()
    lists = {
        "pre-commit": bash_set(root / "hooks" / "pre-commit"),
        "post-commit": bash_set(root / "hooks" / "post-commit"),
        "check-graph-sync.py": py_set(root / "hooks" / "claude" / "check-graph-sync.py"),
        "_hookshared.py": py_set(root / "hooks" / "claude" / "_hookshared.py"),      # 改檔前與指令改檔後兩支推筆記的鉤子共用這一份
    }
    # 2026-09-11 第五份:lumos 主程式裡每支檔有家用的(Projects/每支檔有家_計劃 [S1])——「需要家的檔」跟
    # 「改程式要動圖譜」必須是同一份清單,不借用主程式裡另一份內容不同的符號查核表
    _m5 = _re.search(r"^_NODEHOME_CODE_EXTS\s*=\s*\{(.*?)\}", Path(GRAPHCTL).read_text(encoding="utf-8"), _re.S | _re.M)
    lists["lumos(_NODEHOME_CODE_EXTS)"] = set(_re.findall(r'"(\.[a-z0-9]+)"', _m5.group(1))) if _m5 else set()
    ref = lists["pre-commit"]
    check("code-exts: 各份清單都抓得到", all(lists.values()), str({k: len(v) for k, v in lists.items()}))
    for k, v in lists.items():
        check(f"code-exts: {k} 與 pre-commit 一致", v == ref, f"{k}: +{sorted(v - ref)} -{sorted(ref - v)}")
    for ext in (".sh", ".ps1"):
        check(f"code-exts: 含 {ext}(外家席腳本溜過同步閘的教訓)", ext in ref, str(sorted(ref)))
    # 2026-09-05 README 審視 d1 + code-readme-five r1:沒副檔名的檔「首行 #! 即算程式碼」,四處同一條語意——
    # 不列直譯器清單(外家 #!/bin/dash 漏判;架構席:三份清單彼此不同)。這裡真的餵檔案驗語意,不只查函式名。
    import tempfile as _tf2
    d = Path(_tf2.mkdtemp(prefix="gctl-sheb-"))
    cases = {"dash": ("#!/bin/dash\necho\n", True), "envS": ("#!/usr/bin/env -S python3 -u\n", True), "fish": ("#!/usr/bin/fish\n", True),
             "prose": ("just prose\n", False), "make": ("all:\n\ttrue\n", False), "bin": (b"\x00\x01binary", False), "empty": ("", False)}
    for name, (content, _) in cases.items():
        (d / name).write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
    cgs = _load_hook_mod("cgs_sheb", "check-graph-sync.py"); imp = _load_hook_mod("imp_sheb", "impact-hook.py")
    for name, (_, want) in cases.items():
        check(f"code-exts: check-graph-sync 對 {name} 判 {want}", cgs._shebang_script(d / name) is want, "")
        check(f"code-exts: impact-hook 對 {name} 判 {want}", imp._shebang_is_code(d / name) is want, "")
    for k in ("pre-commit", "post-commit"):
        src = (root / "hooks" / k).read_text(encoding="utf-8")
        check(f"code-exts: {k} 的 shebang 規則是「任何 #!」而不是直譯器清單", 'is_shebang_code()' in src and '"$first" == "#!"*' in src and "python|bash" not in src, "")
    for k in ("claude/check-graph-sync.py", "claude/impact-hook.py"):
        src = (root / "hooks" / k).read_text(encoding="utf-8")
        check(f"code-exts: {k} 沒有殘留直譜器清單常數", "_SHEBANG_INTERPS" not in src and "_SHEBANG_HINTS" not in src, "")


def t_precommit_shebang_script_counts_as_code():
    """README 審視 d1(2026-09-05):只改沒副檔名的主程式(如 scripts/lumos,首行 #!/usr/bin/env python3)、不帶節點 → 源 repo 內 pre-commit 要擋;
    沒副檔名的純文字檔(NOTES)不算程式碼 → 放行。實證前:五月起 26 個只改 scripts/lumos 的 commit 全部放行。"""
    import subprocess, os, tempfile as _tf
    if not hasattr(os, "setsid"):
        raise _SrcOnly("非 POSIX(要 os.setsid 起 pre-commit),這段沒驗到")
    hook = Path(GRAPHCTL).resolve().parent / "hooks" / "pre-commit"
    def run(files):
        root = Path(_tf.mkdtemp(prefix="gctl-pcsb-"))
        subprocess.run(["git", "-C", str(root), "init", "-q"], capture_output=True)
        (root / "docs" / "x-knowledge").mkdir(parents=True); (root / "docs" / "x-knowledge" / ".keep").write_text("", encoding="utf-8")
        (root / "skills" / "lumos-project-notes").mkdir(parents=True)   # 源 repo 模式:vendored 白名單不豁免
        for rel, content in files.items():
            p = root / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(content, encoding="utf-8")
        subprocess.run(["git", "-C", str(root), "add", "-A"], capture_output=True)
        return subprocess.run(["bash", str(hook)], cwd=str(root), capture_output=True, text=True, env=dict(os.environ, GIT_DIR=str(root / ".git")))
    r1 = run({"scripts/lumos": "#!/usr/bin/env python3\nprint(1)\n"})
    check("precommit shebang: 只改無副檔名的 python 主程式、不帶節點 → 擋", r1.returncode != 0 and "擋下" in r1.stderr + r1.stdout, f"rc={r1.returncode} {(r1.stderr+r1.stdout)[-160:]}")
    r2 = run({"NOTES": "just prose\n", "bin/tool": "#!/bin/dash\necho hi\n"})
    check("precommit shebang: #!/bin/dash 也算程式碼 → 擋(r1 外家:直譯器清單漏 dash)", r2.returncode != 0, f"rc={r2.returncode}")
    r2b = run({"bin/tool2": "#!/usr/bin/env -S python3 -u\nprint(1)\n"})
    check("precommit shebang: env -S 形式也算 → 擋", r2b.returncode != 0, f"rc={r2b.returncode}")
    r2c = run({".pythonrc": "#!/usr/bin/env python3\nx=1\n"})
    check("precommit shebang: 只有開頭一個點的 dotfile 也看 shebang → 擋(通才 minor)", r2c.returncode != 0, f"rc={r2c.returncode}")
    r2d = run({'bin/weird"tool': "#!/bin/dash\necho\n"})
    check("precommit shebang: 檔名含雙引號(git 印成 C 式引號)也讀得到 → 擋(r2 delta major)", r2d.returncode != 0, f"rc={r2d.returncode} {(r2d.stderr+r2d.stdout)[-120:]}")
    r2f = run({"bin/weird\x01tool": "#!/bin/sh\necho\n", "bin/back\\slash": "#!/bin/sh\necho\n", "bin/tab\ttool": "#!/bin/sh\necho\n"})
    check("precommit shebang: 檔名含控制字元/反斜線/tab(git 印八進位或跳脫)也讀得到 → 擋(r3 外家)", r2f.returncode != 0, f"rc={r2f.returncode} {(r2f.stderr+r2f.stdout)[-160:]}")
    r2e = run({"..foo": "#!/bin/sh\necho\n"})
    check("precommit shebang: 開頭兩個點的檔名也看 shebang → 擋", r2e.returncode != 0, f"rc={r2e.returncode}")
    r3 = run({"NOTES": "just prose\n", "Makefile": "all:\n\ttrue\n"})
    check("precommit shebang: 無副檔名純文字/Makefile 不算程式碼 → 放行", r3.returncode == 0, f"rc={r3.returncode} {(r3.stderr+r3.stdout)[-160:]}")


def t_merge_dedupes_preexisting_duplicates():
    """體檢 #1(2026-08-21):舊版安裝器留下同一 hook 兩份註冊(真機 settings.json 實證:
    verification-rot-check/check-graph-sync 各兩份,每次事件跑兩遍)。merger 每次執行都要自癒去重。"""
    import json, os, subprocess, sys
    fake_home = Path(tempfile.mkdtemp(prefix="gctl-dedupe-"))
    (fake_home / ".claude" / "hooks").mkdir(parents=True)
    (fake_home / ".claude" / "hooks" / "check-graph-sync.py").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    (fake_home / ".claude" / "hooks" / "retired-example-hook.py").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    settings = fake_home / ".claude" / "settings.json"
    dup = lambda name, matcher=None: dict(({"matcher": matcher} if matcher else {}),
                                          hooks=[{"type": "command", "command": f"python3 \"{fake_home}/.claude/hooks/{name}\"", "timeout": 10}])
    settings.write_text(json.dumps({"hooks": {
        "Stop": [dup("check-graph-sync.py"), dup("check-graph-sync.py")],
        "PostToolUse": [dup("retired-example-hook.py", "Bash"), dup("retired-example-hook.py", "Bash")],
    }}), encoding="utf-8")
    env = dict(os.environ, HOME=str(fake_home), USERPROFILE=str(fake_home))
    merge = str(Path(GRAPHCTL).resolve().parent / "merge-claude-settings.py")
    r = subprocess.run([sys.executable, merge, "--prune-only"], env=env, capture_output=True, text=True)
    data = json.loads(settings.read_text(encoding="utf-8"))
    check("merge dedupe: Stop 兩份→一份", len(data["hooks"]["Stop"]) == 1, str(data["hooks"]["Stop"]))
    check("merge dedupe: PostToolUse 兩份→一份", len(data["hooks"]["PostToolUse"]) == 1, str(data["hooks"]["PostToolUse"]))
    check("merge dedupe: 輸出有 [dedupe] 留痕", "[dedupe]" in r.stdout, r.stdout)


def t_hook_cmd_home_resolved():
    # W3:hook command 路徑前綴。${HOME} 只有 POSIX shell 展開;native Windows(Claude Code
    # 經 cmd/PowerShell 跑 hook)不展開 → L1/L3 靜默不觸發。Windows 須用解析後的絕對 home。
    import importlib.util
    merge = str(Path(GRAPHCTL).resolve().parent / "merge-claude-settings.py")
    spec = importlib.util.spec_from_file_location("merge_mod_t", merge)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)  # 有 __main__ guard,import 不跑 main
    if sys.platform == "win32":
        # Claude Code 在 Windows 用 Git Bash 跑 hook → 反斜線會被吃掉。python 路徑(shutil.which
        # 在真機回 C:\...\python.EXE)必須正斜線化。monkeypatch _PY 模擬真機(測試 env stale PATH
        # 下 _PY 會退化成 "python3" 無反斜線、測不到轉換)。
        m._PY = "C:\\fake\\dir\\python.EXE"
        cmd = m._hook_cmd("check-graph-sync.py")
        check("hook cmd: Windows 無 ${HOME}、無反斜線(Git Bash 跑才不吃)、絕對路徑",
              "${HOME}" not in cmd and "\\" not in cmd
              and "/.claude/hooks/check-graph-sync.py" in cmd, cmd)
    else:
        cmd = m._hook_cmd("check-graph-sync.py")
        check("hook cmd: Unix 保留 ${HOME}(可攜)", "${HOME}" in cmd, cmd)


def t_link_or_copy_idempotent():
    # W4:_link_or_copy 重跑須冪等(get.ps1/install 重跑),且絕不刪來源。
    # Windows junction 不被 is_symlink() 認出 → 舊碼 rmtree 會跟進刪 target;且第二次 mklink
    # 報「已存在」→ fallback copytree 炸。修後第二次須乾淨重連、來源完好。
    from importlib.machinery import SourceFileLoader
    import importlib.util
    loader = SourceFileLoader("lumos_mod_lc", GRAPHCTL)
    spec = importlib.util.spec_from_loader("lumos_mod_lc", loader)
    m = importlib.util.module_from_spec(spec)
    loader.exec_module(m)  # 有 __main__ guard,import 不跑 main
    base = Path(tempfile.mkdtemp(prefix="gctl-lc-"))
    src = base / "src"; src.mkdir()
    (src / "f.txt").write_bytes(b"keep-me\n")
    dst = base / "dst"
    m._link_or_copy(src, dst)            # 第一次:建連結/junction
    m._link_or_copy(src, dst)            # 第二次:不可炸(冪等)
    check("link_or_copy 冪等(第二次重跑不炸)", True, "")
    check("來源未被刪(f.txt 還在)", (src / "f.txt").exists(), "rmtree 跟進 junction 刪了來源!")
    check("dst 連到 src 內容(f.txt 可達)", (dst / "f.txt").exists(), "")


def t_deinit_vendored_toolkit_constant():
    import importlib.util
    from importlib.machinery import SourceFileLoader
    spec = importlib.util.spec_from_file_location(
        "m", GRAPHCTL, loader=SourceFileLoader("m", GRAPHCTL))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)  # __main__ guard → import 不跑 main
    expected = ("scripts/lumos", "scripts/test_lumos.py",
                "scripts/test_quality.py", "scripts/test_quality_scan.py", "scripts/test_quality_semgrep.py",
                "scripts/evidence_sparse.py", "scripts/leak_scan_guard.py", "scripts/review_cover.py", "scripts/ef_guard.py", "scripts/undecided.py", "scripts/choice_ai.py",
                "scripts/merge-claude-settings.py", "scripts/graph-rename.sh",
                "scripts/fetch-notesmd.sh")
    check("deinit: 品質工具在精確部署與移除清單內且帶 scripts/ 前綴",
          tuple(m._VENDORED_TOOLKIT) == expected, f"got {getattr(m,'_VENDORED_TOOLKIT',None)!r}")


def _load_lumos():
    import importlib.util
    from importlib.machinery import SourceFileLoader
    spec = importlib.util.spec_from_file_location(
        "m", GRAPHCTL, loader=SourceFileLoader("m", GRAPHCTL))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def t_deinit_unbar_gate():
    import subprocess
    from pathlib import Path
    m = _load_lumos()
    root = Path(tempfile.mkdtemp(prefix="gctl-deinit-unbar-"))
    subprocess.run(["git", "-C", str(root), "init"], capture_output=True, text=True)
    subprocess.run(["git", "-C", str(root), "config", "core.hooksPath", "scripts/hooks"],
                   capture_output=True, text=True)
    rc1 = m._deinit_unbar_gate(root)
    hp = subprocess.run(["git", "-C", str(root), "config", "core.hooksPath"],
                        capture_output=True, text=True)
    check("deinit unbar: core.hooksPath 已 unset", hp.stdout.strip() == "", f"got {hp.stdout!r}")
    check("deinit unbar: rc 0 視為成功", rc1 == 0, f"rc={rc1}")
    rc2 = m._deinit_unbar_gate(root)   # 再 unset 一次 → key 已不存在
    check("deinit unbar: 重複 unset rc5 不崩潰", rc2 in (0, 5), f"rc={rc2}")


def t_deinit_unbar_gate_user_value():
    """teardown std F8 守衛:core.hooksPath 指使用者值(非本 repo scripts/hooks)→ 保留不 unset。"""
    import subprocess
    from pathlib import Path
    m = _load_lumos()
    root = Path(tempfile.mkdtemp(prefix="gctl-unbar-user-"))
    subprocess.run(["git", "-C", str(root), "init"], capture_output=True, text=True)
    subprocess.run(["git", "-C", str(root), "config", "core.hooksPath", ".githooks"],
                   capture_output=True, text=True)
    m._deinit_unbar_gate(root)
    hp = subprocess.run(["git", "-C", str(root), "config", "core.hooksPath"],
                        capture_output=True, text=True)
    check("unbar 守衛: 使用者 core.hooksPath(.githooks)保留、不 unset",
          hp.stdout.strip() == ".githooks", f"got {hp.stdout!r}")


def _teardown_run(home, fn):
    """假 HOME 隔離載入 lumos 模組直呼函式(fn 取 repo Path 參數)。"""
    import os, subprocess as _sp
    repo = Path(GRAPHCTL).resolve().parent.parent
    code = ("import sys;from pathlib import Path;"
            "import importlib.util;from importlib.machinery import SourceFileLoader;"
            "spec=importlib.util.spec_from_file_location('m',sys.argv[1],loader=SourceFileLoader('m',sys.argv[1]));"
            "m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);"
            f"m.{fn}(Path(sys.argv[2]))")
    return _sp.run([sys.executable, "-c", code, GRAPHCTL, str(repo)],
                   env=dict(os.environ, HOME=str(home), USERPROFILE=str(home)),
                   capture_output=True, text=True)


def t_teardown_global_claude():
    """teardown一鍵拆機:_teardown_global_claude 清全域我方 hook+剪懸空註冊、保留使用者 hook、
    壞 JSON 跳過不半做。假 HOME 隔離(嚴禁碰真 ~/.claude)。"""
    import json as _j
    # 1. 先 sync 裝好我方 hook → 植使用者 hook → teardown
    home = Path(tempfile.mkdtemp(prefix="gctl-td-"))
    _teardown_run(home, "_sync_global_claude")
    st = home / ".claude" / "settings.json"
    hooks = home / ".claude" / "hooks"
    data = _j.loads(st.read_text(encoding="utf-8"))
    data.setdefault("hooks", {}).setdefault("Stop", []).append(
        {"hooks": [{"type": "command", "command": "python3 /home/me/mine.py"}]})
    st.write_text(_j.dumps(data, ensure_ascii=False), encoding="utf-8")
    r = _teardown_run(home, "_teardown_global_claude")
    check("teardown-global: 我方 hook .py 移除",
          not (hooks / "check-graph-sync.py").exists(), r.stderr[-200:])
    dump = _j.dumps(_j.loads(st.read_text(encoding="utf-8")), ensure_ascii=False)
    check("teardown-global: 我方註冊被剪", "check-graph-sync.py" not in dump, dump[:300])
    check("teardown-global: 使用者 hook 保留(不誤剪)", "mine.py" in dump, dump[:300])
    # 2. 壞 JSON → 跳過、★不刪 .py★(不半做)
    home2 = Path(tempfile.mkdtemp(prefix="gctl-td2-"))
    _teardown_run(home2, "_sync_global_claude")
    (home2 / ".claude" / "settings.json").write_text("{ broken ", encoding="utf-8")
    _teardown_run(home2, "_teardown_global_claude")
    check("teardown-global: 壞 JSON 跳過→我方 hook .py 不被刪(不製造懸空)",
          (home2 / ".claude" / "hooks" / "check-graph-sync.py").exists())


def t_merge_prune_only():
    """merge --prune-only:只剪懸空、★不 re-add★(teardown 用;預設模式會 re-add 抵銷 teardown)。"""
    import os, json as _j, subprocess as _sp
    repo = Path(GRAPHCTL).resolve().parent.parent
    merge = repo / "scripts" / "merge-claude-settings.py"
    home = Path(tempfile.mkdtemp(prefix="gctl-po-"))
    (home / ".claude").mkdir(parents=True)
    st = home / ".claude" / "settings.json"
    st.write_text("{}", encoding="utf-8")
    shutil.copytree(repo / "scripts" / "hooks" / "claude", home / ".claude" / "hooks", ignore=shutil.ignore_patterns("__pycache__"))      # 檔在才會註冊:不放的話,兩種模式都不會加、分不出差別
    env = dict(os.environ, HOME=str(home), USERPROFILE=str(home))
    _sp.run([sys.executable, str(merge), "--prune-only"], env=env, capture_output=True, text=True)
    d = _j.loads(st.read_text(encoding="utf-8"))
    check("merge --prune-only: 不 re-add 我方 hook",
          "check-graph-sync" not in _j.dumps(d, ensure_ascii=False), str(d)[:200])
    _sp.run([sys.executable, str(merge)], env=env, capture_output=True, text=True)  # 對照:預設會 add
    d2 = _j.loads(st.read_text(encoding="utf-8"))
    check("merge 預設模式: re-add 我方 hook(對照組)",
          "check-graph-sync" in _j.dumps(d2, ensure_ascii=False), str(d2)[:200])


def t_uninstall_preserves_regular_bin():
    """teardown std F10 守衛:~/.local/bin/lumos 為一般檔(非 symlink)→ cmd_uninstall 保留不刪。假 HOME。"""
    import os, subprocess as _sp
    home = Path(tempfile.mkdtemp(prefix="gctl-unin-reg-"))
    bindir = home / ".local" / "bin"
    bindir.mkdir(parents=True)
    (bindir / "lumos").write_text("#!/bin/sh\necho other\n", encoding="utf-8")   # 一般檔非 symlink
    code = ("import sys;from pathlib import Path;"
            "import importlib.util;from importlib.machinery import SourceFileLoader;"
            "spec=importlib.util.spec_from_file_location('m',sys.argv[1],loader=SourceFileLoader('m',sys.argv[1]));"
            "m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.cmd_uninstall()")
    _sp.run([sys.executable, "-c", code, GRAPHCTL],
            env=dict(os.environ, HOME=str(home), USERPROFILE=str(home)),
            capture_output=True, text=True)
    check("uninstall 守衛: 同名一般檔(非 symlink)保留、不刪", (bindir / "lumos").exists())


def t_teardown_refuse_zero_mutation():
    """teardown std F13:非互動環境無 --yes → rc2 拒絕,且拒絕前零 mutation。"""
    import subprocess
    root = Path(tempfile.mkdtemp(prefix="gctl-td-refuse-"))
    subprocess.run(["git", "-C", str(root), "init"], capture_output=True, text=True)
    subprocess.run(["git", "-C", str(root), "config", "core.hooksPath", "scripts/hooks"],
                   capture_output=True, text=True)
    r = subprocess.run([sys.executable, GRAPHCTL, "teardown"], cwd=str(root),
                       stdin=subprocess.DEVNULL, capture_output=True, text=True)
    check("teardown refuse: 非互動無 --yes → rc2", r.returncode == 2, f"rc={r.returncode} {r.stderr[-150:]}")
    hp = subprocess.run(["git", "-C", str(root), "config", "core.hooksPath"],
                        capture_output=True, text=True)
    check("teardown refuse: 拒絕前零 mutation(core.hooksPath 未動)",
          hp.stdout.strip() == "scripts/hooks", f"got {hp.stdout!r}")


def t_deinit_vendored_unlink_failure_does_not_abort():
    """★刪不掉一個檔不該炸穿整個流程★:`_deinit_remove_vendored` 的頂層白名單迴圈
    以前是裸 `p.unlink()`。走 teardown 時①全域 hook 已清、②CLAUDE.md 已剝、閘已拆,
    若在這裡拋 `OSError`(Windows 刪執行中的檔、防毒鎖檔),③uninstall 根本沒機會跑
    ——使用者拿到拆一半又只看到 traceback 的狀態。

    ★這條測試的第一版是壞的,記在這裡當教訓★(2026-08-01 代碼審 r1 抓到):第一版把
    兩支 vendored 檔都放在同一個被 chmod 成唯讀的 `scripts/` 底下,於是★兩支都刪不掉★,
    而 docstring 宣稱要驗的第②點「其餘 vendored 檔仍被移除(流程有走完)」★根本沒有
    任何斷言★、照當時的佈置也不成立。另有一個 `locked_dir` 建了卻從沒用過的死程式碼。
    → 那正是 [[Systems/測試假綠形態]] 的第④型(現場走不到被測分支)與第⑥型(根本沒去驗)
    疊在一起:把修法還原成裸 unlink,舊版測試仍抓得到「炸例外」,但抓不到「迴圈中斷、
    後面的檔沒被刪」這個真正該擋的回歸。

    ★現在的現場★:兩支檔分屬不同目錄,只鎖其中一個——
      scripts/locked/graph-rename.sh  ← 父目錄 0o500,unlink 必失敗(★排在迴圈第一個★)
      scripts/lumos                   ← 父目錄可寫,unlink 必成功
    白名單順序刻意讓「會失敗的」排前面,才驗得到「失敗之後迴圈還會往下走」。"""
    import os as _os8, shutil as _sh8
    if hasattr(_os8, "geteuid") and _os8.geteuid() == 0:
        check("★skip★ root 身分下權限不生效", True, "running as root")
        return
    m = _load_lumos()
    root = Path(tempfile.mkdtemp(prefix="gctl-vendunlink-"))
    src = Path(GRAPHCTL).resolve().parent.parent
    (root / "scripts").mkdir()
    locked_dir = root / "scripts" / "locked"
    locked_dir.mkdir()
    locked_file = locked_dir / "graph-rename.sh"          # 會刪失敗的那支
    free_file = root / "scripts" / "lumos"                 # 該被刪掉的那支
    _sh8.copy2(src / "scripts" / "graph-rename.sh", locked_file)
    _sh8.copy2(GRAPHCTL, free_file)
    orig_mode = locked_dir.stat().st_mode

    real_toolkit = m._VENDORED_TOOLKIT
    try:
        m._VENDORED_TOOLKIT = ("scripts/locked/graph-rename.sh", "scripts/lumos")
        _os8.chmod(locked_dir, 0o500)     # r-x:底下的檔刪不掉,但 scripts/ 本身仍可寫
        crashed, removed = None, None
        try:
            removed = m._deinit_remove_vendored(root, src)
        except Exception as e:
            crashed = e
    finally:
        _os8.chmod(locked_dir, orig_mode)
        m._VENDORED_TOOLKIT = real_toolkit

    check("★unlink 失敗不得炸出未接的例外★", crashed is None, f"crashed={crashed!r}")
    check("★前置★ 現場成立:那支檔確實刪不掉(還在磁碟上)", locked_file.is_file(), "")
    check("★沒刪掉的檔不得混進『已移除』清單(清單要誠實)★",
          removed is not None and "scripts/locked/graph-rename.sh" not in removed,
          f"removed={removed!r}")
    # ★這兩條是第一版漏掉的:失敗之後迴圈要繼續走完★
    check("★★失敗之後迴圈仍往下走:後面那支檔真的被刪掉了★★",
          not free_file.exists(), f"還在:{free_file}")
    check("★被刪掉的那支要出現在『已移除』清單裡★",
          removed is not None and "scripts/lumos" in removed, f"removed={removed!r}")


def t_selfdelete_risk_python_floor_compatible_and_dryrun_exempt():
    """★代碼審 r2 抓到的兩條(都在 _selfdelete_risk 這道守衛上)★

    ①**版本下限相容**:第一版用 `Path.is_relative_to()`——那是 Python 3.9+,而寫這條時本專案
    白紙黑字宣告 ≥3.8(2026-09-06 訂正為 ≥3.9,因為主程式自己就用了 removeprefix/removesuffix;這條測試守的是「不要無意識踩過下限」這件事本身,不是 3.8 這個數字)(`scripts/lumos` 的 `_write_lf` docstring 就為了同一個理由
    避開 3.10 才有的 `write_text(newline=)`)。更毒的是第一版把 except 寫成
    `except Exception: return False`,於是 3.8 上的 `AttributeError` ★被自己的
    守衛悄悄吞掉★——守衛靜默地等於不存在,不報錯、不留痕。
    ★通則★:守衛的失敗模式若是「回 False／放行」,就★絕不能用寬 except★,
    否則守衛裡的任何程式錯誤都會退化成「守衛不存在」。

    ②**dry-run 不該被擋**:`deinit --dry-run` 是純預覽、零 mutation,根本走不到
    刪自己那一步;擋它只是誤傷合法的唯讀操作,而且使用者正想用它看看會動到什麼。

    ★驗行為不是驗寫法★:①不掃原始碼有沒有出現 `is_relative_to` 這個字串
    (那是第③型「驗寫法不驗行為」),而是★把 `Path` 上的 3.9+ API 真的拿掉★、
    再呼叫這道守衛,斷言它仍然算得出正確答案;②真的跑一次 `--dry-run` 子進程,
    斷言不被擋、且什麼都沒動。"""
    import os as _os9, shutil as _sh9, subprocess as _sp9
    from pathlib import PurePath as _PurePath      # is_relative_to 定義在 PurePath 上,
    m = _load_lumos()                              # Path 只是繼承來的,要拔就得拔這裡

    # ── ① 模擬 Python 3.8:把 3.9+ 才有的 is_relative_to 從類別上拿掉 ──
    had = "is_relative_to" in _PurePath.__dict__
    saved = _PurePath.__dict__.get("is_relative_to")
    root = Path(tempfile.mkdtemp(prefix="gctl-sdr38-"))
    (root / "scripts").mkdir()
    env_key = "LUMOS_SIMULATE_WINDOWS"
    old_env = _os9.environ.get(env_key)
    try:
        if had:
            delattr(_PurePath, "is_relative_to")
        check("★前置★ 現場成立:Path.is_relative_to 已不存在(模擬 3.8)",
              not hasattr(Path, "is_relative_to"), "")
        _os9.environ[env_key] = "1"
        # m 的 __file__ 是本 repo 的 scripts/lumos → 不在 root 底下 → 應為 False
        outside = m._selfdelete_risk(root)
        # 把 root 設成本 repo(m.__file__ 確實在它底下)→ 應為 True
        repo = Path(GRAPHCTL).resolve().parent.parent
        inside = m._selfdelete_risk(repo)
    finally:
        if had and saved is not None:
            setattr(_PurePath, "is_relative_to", saved)
        if old_env is None:
            _os9.environ.pop(env_key, None)
        else:
            _os9.environ[env_key] = old_env

    check("★3.8 上守衛仍算得出「不在裡面」★(不得靠 3.9+ API)", outside is False, f"got {outside!r}")
    check("★3.8 上守衛仍算得出「在裡面」★——★這條才擋得住『寬 except 把錯誤吞成永遠放行』★",
          inside is True, f"got {inside!r}")

    # ── ② --dry-run 不得被擋 ──
    root2 = Path(tempfile.mkdtemp(prefix="gctl-sdrdry-"))
    _sp9.run(["git", "-C", str(root2), "init"], capture_output=True, text=True)
    _sp9.run(["git", "-C", str(root2), "config", "core.hooksPath", "scripts/hooks"],
             capture_output=True, text=True)
    (root2 / "scripts").mkdir()
    vendored = root2 / "scripts" / "lumos"
    _sh9.copy2(GRAPHCTL, vendored)
    home = Path(tempfile.mkdtemp(prefix="gctl-sdrdry-home-"))
    env = dict(_os9.environ, HOME=str(home), USERPROFILE=str(home),
               LUMOS_SIMULATE_WINDOWS="1")
    r = _sp9.run([sys.executable, str(vendored), "deinit", "--dry-run"], cwd=str(root2),
                 capture_output=True, text=True, env=env)
    out = r.stdout + r.stderr
    check("★--dry-run 純預覽不得被自刪守衛擋下★(rc≠2 且訊息不含那句拒絕)",
          r.returncode != 2 and "不能用專案自帶的那份" not in out,
          f"rc={r.returncode} {out[-300:]}")
    check("★前置★ dry-run 真的什麼都沒動(vendored 還在、hooksPath 未變)",
          vendored.is_file() and _sp9.run(["git", "-C", str(root2), "config", "core.hooksPath"],
                                          capture_output=True, text=True).stdout.strip() == "scripts/hooks", out[-200:])


def t_deinit_teardown_refuse_self_delete_on_windows():
    """★Windows 專屬:不准用「專案自帶的那一份」拆自己★

    `_deinit_remove_vendored` 最後會刪 `scripts/lumos`。POSIX 上刪掉執行中的檔案
    無妨(所以刻意排最後),★但 Windows 不准刪執行中的檔案★,會拋 PermissionError,
    而那句 `p.unlink()` 沒有 try/except。後果不是「少刪一個檔」而是★半做★:走
    teardown 的話①全域 hook 已清、②CLAUDE.md 已剝、閘已拆,才在這裡炸 traceback,
    ③uninstall 根本沒機會跑。這條路很容易走到——Windows 裝完要重開 session 才吃得
    到 PATH,拿不到 `lumos` 指令的人自然會打 `python scripts\\lumos teardown`。

    ★HOME 一定要隔離★:這條測試第一版沒隔離,`teardown -y` 就真的把我這台機器的
    `~/.claude/hooks` 四支全刪了、全域 lumos 也被移除(見 Issues 節點)。破壞性
    指令的測試,假 HOME 是最低門檻,不是可選項。
    """
    import subprocess, os as _os7, shutil as _sh7
    root = Path(tempfile.mkdtemp(prefix="gctl-selfdel-"))
    home = Path(tempfile.mkdtemp(prefix="gctl-selfdel-home-"))       # ★隔離★
    subprocess.run(["git", "-C", str(root), "init"], capture_output=True, text=True)
    (root / "scripts").mkdir()
    vendored = root / "scripts" / "lumos"

    def _fresh():
        """每個子案例都重新布置(前一案若真的跑了會把現場拆掉)。"""
        _sh7.copy2(GRAPHCTL, vendored)
        subprocess.run(["git", "-C", str(root), "config", "core.hooksPath", "scripts/hooks"],
                       capture_output=True, text=True)

    base_env = dict(_os7.environ, HOME=str(home), USERPROFILE=str(home))
    win_env = dict(base_env, LUMOS_SIMULATE_WINDOWS="1")

    for cmd in ("teardown", "deinit"):
        _fresh()
        r = subprocess.run([sys.executable, str(vendored), cmd, "-y"], cwd=str(root),
                           capture_output=True, text=True, env=win_env)
        out = r.stdout + r.stderr
        check(f"★{cmd}:Windows 上用專案自帶那份拆自己 → rc2 拒絕★",
              r.returncode == 2, f"rc={r.returncode} {out[-300:]}")
        check(f"★{cmd}:訊息要指出改用全域 lumos(接手者看得懂怎麼辦)★",
              "全域" in out, out[-300:])
        hp = subprocess.run(["git", "-C", str(root), "config", "core.hooksPath"],
                            capture_output=True, text=True)
        check(f"★{cmd}:拒絕前零 mutation(core.hooksPath 原封不動)★",
              hp.stdout.strip() == "scripts/hooks", f"got {hp.stdout!r}")
        check(f"★{cmd}:vendored lumos 未被刪(確實什麼都沒做)★", vendored.is_file(), "")

    # ★反誤傷★:非 Windows 走同一條路必須照跑(POSIX 自刪是刻意支援的行為)
    _fresh()
    r2 = subprocess.run([sys.executable, str(vendored), "deinit", "-y"], cwd=str(root),
                        capture_output=True, text=True, env=base_env)
    out2 = r2.stdout + r2.stderr
    check("★非 Windows 不得被這道守衛誤擋(POSIX 自刪合法)★",
          "不能用專案自帶的那份" not in out2, out2[-300:])
    check("★反誤傷佐證:POSIX 上 deinit 真的做了事(vendored 已被刪)★",
          not vendored.exists(), f"rc={r2.returncode} {out2[-200:]}")


def t_teardown_isatty_lies_eof_refuses():
    """★Windows 真機現場(deinit 踩過、teardown 沒補)★:某些終端 `isatty()` 回 True
    但 stdin 其實是 EOF,`input()` 會丟 `EOFError`。`cmd_deinit`(scripts/lumos:6766)
    與 `_confirm_tty`(:7373)都包了 `try/except EOFError`、安全預設拒絕,唯獨
    `cmd_teardown` 自己那句 `input("確定? [y/N] ")` 是裸的——在那種終端下會吃到
    一個沒人接的 traceback。

    ★驗行為不是驗寫法★:真的把 `sys.stdin` 換成 isatty 說謊的假物件、`input`
    換成會丟 EOFError 的版本,呼叫 `cmd_teardown(yes=False)`,斷言①不炸出
    EOFError ②回非 0(破壞性操作讀不到確認 → 安全預設拒絕)③★零 mutation★
    (確認在三步之前,core.hooksPath 必須原封不動)。

    ★不能用 --yes 當解法★:那等於跳過確認直接執行破壞性操作,正是這種時候
    最不該做的事。"""
    import subprocess, builtins, contextlib, io, os as _os6
    m = _load_lumos()
    said = io.StringIO()
    root = Path(tempfile.mkdtemp(prefix="gctl-td-eof-"))
    subprocess.run(["git", "-C", str(root), "init"], capture_output=True, text=True)
    subprocess.run(["git", "-C", str(root), "config", "core.hooksPath", "scripts/hooks"],
                   capture_output=True, text=True)

    class _LyingStdin:
        def isatty(self): return True          # 撒謊:說自己是終端
    real_stdin, real_input, cwd = m.sys.stdin, builtins.input, _os6.getcwd()
    def _eof(prompt=""): raise EOFError        # 但實際讀不到東西
    try:
        _os6.chdir(root)
        m.sys.stdin, builtins.input = _LyingStdin(), _eof
        crashed = None
        try:
            with contextlib.redirect_stdout(said):
                rc = m.cmd_teardown(yes=False)
        except EOFError as e:
            crashed, rc = e, None
    finally:
        m.sys.stdin, builtins.input = real_stdin, real_input
        _os6.chdir(cwd)

    check("★isatty 說謊 + stdin EOF → 不得炸出未接的 EOFError★",
          crashed is None, f"crashed={crashed!r}")
    check("★讀不到確認 → 安全預設拒絕(非 0)★", rc not in (None, 0), f"rc={rc!r}")
    check("問確認之前,清單列得出入口檔與編好的主程式", "入口檔" in said.getvalue() and ".cache/lumos/build" in said.getvalue(), said.getvalue())
    hp = subprocess.run(["git", "-C", str(root), "config", "core.hooksPath"],
                        capture_output=True, text=True)
    check("★拒絕前零 mutation(core.hooksPath 原封不動)★",
          hp.stdout.strip() == "scripts/hooks", f"got {hp.stdout!r}")


def t_confirm_tty_unit():
    """bootstrap一鍵對稱:_confirm_tty 三階單元測(全程不真開終端機;POSIX pty)。"""
    import os, builtins
    if not hasattr(os, "openpty"):
        raise _SrcOnly("非 POSIX(要 os.openpty 模擬終端機),這段沒驗到")
    m = _load_lumos()

    class _FakeTTYStdin:
        def isatty(self): return True
        def read(self, *a): raise AssertionError("stage2 不得讀 sys.stdin")
        def readline(self, *a): raise AssertionError("stage2 不得讀 sys.stdin")
    class _FakePipeStdin(_FakeTTYStdin):
        def isatty(self): return False

    real_stdin, real_input = m.sys.stdin, builtins.input
    try:
        # ① isatty=True → input() 餵 y/n
        m.sys.stdin = _FakeTTYStdin()
        builtins.input = lambda p="": "y"
        check("confirm ①: tty 答 y → True", m._confirm_tty("q? ") is True)
        builtins.input = lambda p="": "no"
        check("confirm ①: tty 答 no → False(嚴格 y/yes)", m._confirm_tty("q? ") is False)
        # ② isatty=True 但 input EOFError → 落入第 2 階(非 False);LUMOS_TTY 開不了 → None
        def _eof(p=""): raise EOFError
        builtins.input = _eof
        os.environ["LUMOS_TTY"] = "/nonexistent-tty"
        check("confirm ②: EOFError 落第2階,tty 開不了 → None(非 False)",
              m._confirm_tty("q? ") is None)
        # ③ 第 2 階成功路徑:stdin 非 tty、LUMOS_TTY=pty slave、master 預餵 y
        m.sys.stdin = _FakePipeStdin()   # read 即 raise → 斷言 stdin 全程未被讀
        master, slave = os.openpty()
        os.environ["LUMOS_TTY"] = os.ttyname(slave)
        os.write(master, b"y\n")
        r = m._confirm_tty("build? ")
        check("confirm ③: 第2階 pty 答 y → True(且 stdin 未被讀)", r is True, f"got {r}")
        # prompt 有寫到 tty。★要讀到看見為止,不能只讀一次★(2026-09-23 CI 實踩假紅):
        # 上面先往 master 寫了 "y\n",pty 會立刻把它回顯成 b"y\r\n";只讀一次的話,
        # 在快的機器上只會拿到那段回顯、prompt 還沒到——跟被測的程式對不對無關,是測試自己的競態。
        import select as _sel, time as _tm
        prompt_echo, _dl = b"", _tm.monotonic() + 2.0
        while b"build?" not in prompt_echo and _tm.monotonic() < _dl:
            if _sel.select([master], [], [], 0.05)[0]:
                prompt_echo += os.read(master, 256)
        check("confirm ③: prompt 有寫進 tty", b"build?" in prompt_echo, prompt_echo[:60])
        os.close(master); os.close(slave)
        # ④ timeout → None(pty 無人回答,timeout 縮短)
        master2, slave2 = os.openpty()
        os.environ["LUMOS_TTY"] = os.ttyname(slave2)
        os.environ["LUMOS_TTY_TIMEOUT"] = "0.2"
        check("confirm ④: 有 tty 無人答 → timeout None", m._confirm_tty("q? ") is None)
        os.close(master2); os.close(slave2)
    finally:
        m.sys.stdin = real_stdin
        builtins.input = real_input
        os.environ.pop("LUMOS_TTY", None)
        os.environ.pop("LUMOS_TTY_TIMEOUT", None)


def t_confirm_tty_no_ctty_session_survives():
    """TTY 確認在「新 session、沒有控制終端」的程序裡開 pty 再關掉,程序不能收到掛斷(全套第 3 片 rc129)。
    上面那支在開發者終端機裡跑時,拿掉 O_NOCTTY 也照綠——那個環境根本走不到「開 tty 就變成控制終端」這條路;
    所以另開子程序並先斷言現場成立:它是 session leader,而且開不了 /dev/tty。"""
    import os, subprocess, sys, textwrap
    if not hasattr(os, "openpty") or not hasattr(os, "setsid"):
        raise _SrcOnly("非 POSIX(沒有 pty 與 session),這段沒驗到")
    code = textwrap.dedent('''
        import os, sys, time, importlib.util
        from importlib.machinery import SourceFileLoader
        loader = SourceFileLoader("lumos_ctty", sys.argv[1])
        spec = importlib.util.spec_from_loader("lumos_ctty", loader)
        m = importlib.util.module_from_spec(spec); loader.exec_module(m)
        leader = os.getsid(0) == os.getpid()
        try:
            os.close(os.open("/dev/tty", os.O_RDWR)); has_ctty = True
        except OSError:
            has_ctty = False
        print(f"SCENE leader={leader} ctty={has_ctty}", flush=True)
        class _Pipe:
            def isatty(self): return False
        m.sys.stdin = _Pipe()
        master, slave = os.openpty()
        os.environ["LUMOS_TTY"] = os.ttyname(slave)
        os.write(master, b"y\\n")
        r = m._confirm_tty("q? ")
        os.close(master); os.close(slave)
        time.sleep(0.3)
        print(f"ALIVE result={r}", flush=True)
    ''')
    p = subprocess.run([sys.executable, "-c", code, GRAPHCTL], capture_output=True, text=True,
                       stdin=subprocess.DEVNULL, start_new_session=True, timeout=60)
    detail = (p.returncode, p.stdout, p.stderr[-300:])
    check("現場成立:子程序是 session leader 且沒有控制終端", "SCENE leader=True ctty=False" in p.stdout, detail)
    check("開 pty 確認後關掉,程序沒收到掛斷", p.returncode == 0 and "ALIVE result=True" in p.stdout, detail)


def _bootstrap_run(cwd, *args, interactive_off=True):
    """subprocess 跑 bootstrap:假 HOME 隔離+LUMOS_HOME 指真來源(跳過 clone)。
    interactive_off:stdin=DEVNULL+setsid 真正脫離控制終端機(否則開發機 /dev/tty 開得起來會掛死)。"""
    import os, subprocess
    repo = Path(GRAPHCTL).resolve().parent.parent
    fake = tempfile.mkdtemp(prefix="gctl-bs-home-")
    kw = dict(cwd=str(cwd), capture_output=True, text=True, timeout=120,
              env=dict(os.environ, HOME=fake, USERPROFILE=fake, LUMOS_HOME=str(repo)))
    if interactive_off:
        kw["stdin"] = subprocess.DEVNULL
        if hasattr(os, "setsid"):
            kw["start_new_session"] = True
    return subprocess.run([sys.executable, GRAPHCTL, "bootstrap", *args], **kw)


def t_bootstrap_autoinit():
    """bootstrap一鍵對稱:四分流整合測(--init 建/非互動跳過/既有專案接hooks/中間態提示/冪等)。"""
    import subprocess, os
    if not hasattr(os, "setsid"):
        raise _SrcOnly("非 POSIX(要 os.setsid 跑 bootstrap),這段沒驗到")
    # ① 無 vault + --init → 建 vault + hooks + CLAUDE 注入
    r1root = Path(tempfile.mkdtemp(prefix="gctl-bs1-"))
    subprocess.run(["git", "-C", str(r1root), "init"], capture_output=True)
    r = _bootstrap_run(r1root, "--init")
    kgs = list(r1root.glob("docs/*-knowledge"))
    check("bootstrap --init: vault 建成", len(kgs) == 1 and kgs[0].is_dir(),
          f"rc={r.returncode} kgs={kgs} {r.stderr[-200:]}")
    check("bootstrap --init: CLAUDE.md 注入", (r1root / "CLAUDE.md").exists()
          and "LUMOS:GRAPH-DISCIPLINE" in (r1root / "CLAUDE.md").read_text(encoding="utf-8"), "")
    hp = subprocess.run(["git", "-C", str(r1root), "config", "core.hooksPath"],
                        capture_output=True, text=True)
    check("bootstrap --init: hooks 接上", hp.stdout.strip() == "scripts/hooks", hp.stdout)
    check("bootstrap --init: 第 2 步的 install 不再對同一個專案另印「還沒接上」(第 3 步自己會接)",
          "還沒接上" not in (r.stdout + r.stderr), (r.stdout + r.stderr)[-600:])
    # 冪等:再跑一次 --init → 同結果、不重跑 vendor(既有 vault 走接 hooks 分支)
    r2 = _bootstrap_run(r1root, "--init")
    check("bootstrap 冪等: 二跑 rc0", r2.returncode == 0, r2.stderr[-200:])
    check("bootstrap 冪等: 二跑走接 hooks 分支(非 init)", "初始化 lumos 專案" not in r2.stdout, r2.stdout[-300:])
    # ② 無 vault、非互動、無 --init → 不建 vault + 提示(誤建守衛)
    r3root = Path(tempfile.mkdtemp(prefix="gctl-bs2-"))
    subprocess.run(["git", "-C", str(r3root), "init"], capture_output=True)
    r3 = _bootstrap_run(r3root)
    check("bootstrap 誤建守衛: 非互動不建 vault",
          not any(r3root.glob("docs/*-knowledge")), r3.stdout[-200:])
    check("bootstrap 誤建守衛: 印跳過提示", "跳過建專案" in r3.stdout, r3.stdout[-300:])
    # ③ 中間態:有 vault 無 vendored → 不動 + 提示
    r4root = Path(tempfile.mkdtemp(prefix="gctl-bs3-"))
    subprocess.run(["git", "-C", str(r4root), "init"], capture_output=True)
    (r4root / "docs" / "x-knowledge" / "MOC").mkdir(parents=True)
    r4 = _bootstrap_run(r4root)
    check("bootstrap 中間態: 提示補齊不自動動", "補齊" in (r4.stdout + r4.stderr), r4.stderr[-200:])
    check("bootstrap 中間態: 教的是 lumos init --force(不帶 --force 的 init 在既有圖譜上只刷紀律區塊,照做原地打轉)",
          "`lumos init --force`" in r4.stderr, r4.stderr[-300:])
    # ④ 根目錄本身就是圖譜(獨立圖譜 repo):不提示補齊、不教 init --force(照做會在裡面再長一個圖譜)
    r5root = Path(tempfile.mkdtemp(prefix="gctl-bs4-"))
    subprocess.run(["git", "-C", str(r5root), "init"], capture_output=True)
    (r5root / "MOC").mkdir()
    (r5root / "Systems").mkdir()
    r5 = _bootstrap_run(r5root)
    check("bootstrap 獨立圖譜 repo: 說本身就是圖譜、不教 init --force",
          "本身就是圖譜" in r5.stdout and "init --force" not in (r5.stdout + r5.stderr), (r5.stdout + r5.stderr)[-400:])
    check("bootstrap 獨立圖譜 repo: 不建第二個圖譜", not any(r5root.glob("docs/*-knowledge")), str(list(r5root.iterdir())))
    check("bootstrap 中間態: 不裝 hooks", subprocess.run(
        ["git", "-C", str(r4root), "config", "core.hooksPath"],
        capture_output=True, text=True).stdout.strip() == "", "")


def t_bootstrap_relative_home_wired_judgment_and_odd_names():
    """bootstrap 的三個邊界(代碼審 r3)。
    輸入:①來源位置用相對路徑(--lumos-home 相對於目前目錄)②有圖譜、scripts/lumos、CLAUDE.md,但沒有 merge-claude-settings.py
    ③中間態專案的圖譜目錄名帶 ESC 與 CR。
    預期:①第 2 步 install 照樣成功、bootstrap rc0(install 子行程改在來源目錄跑,相對路徑要先轉絕對)
    ②照 install、enforcement 同一判準算已接上 → 接 hooks,不說沒接上(不再另用 merge-claude-settings.py 判)
    ③印出的圖譜目錄名跳脫成看得見的字,stderr 沒有原樣的 ESC 與 CR。判準來源:Issue〈修法〉與 _kill_esc 的出口消毒慣例。"""
    import subprocess, os
    if not hasattr(os, "setsid"):
        raise _SrcOnly("非 POSIX(要 os.setsid 跑 bootstrap),這段沒驗到")
    repo = Path(GRAPHCTL).resolve().parent.parent
    b1 = Path(tempfile.mkdtemp(prefix="gctl-bsr1-")).resolve()
    (b1 / "src").symlink_to(repo)                  # 來源放在專案旁邊:../../src 這種短相對路徑(不爬到根目錄)
    p1 = b1 / "a" / "b"
    p1.mkdir(parents=True)
    subprocess.run(["git", "-C", str(p1), "init"], capture_output=True)
    rel = "../../src"
    check("★前置★ 相對路徑從專案解得到來源", (p1 / rel / "scripts" / "lumos").is_file(), str(p1 / rel))
    r1 = _bootstrap_run(p1, "--lumos-home", rel)
    check("相對的 --lumos-home:install 沒失敗、bootstrap rc0",
          r1.returncode == 0 and "install --force)失敗" not in r1.stderr, f"rc={r1.returncode} {r1.stderr[-500:]}")
    p2 = Path(tempfile.mkdtemp(prefix="gctl-bsr2-"))
    subprocess.run(["git", "-C", str(p2), "init"], capture_output=True)
    (p2 / "docs" / "w-knowledge" / "Systems").mkdir(parents=True)
    (p2 / "scripts" / "hooks").mkdir(parents=True)
    (p2 / "scripts" / "lumos").write_text("# vendored\n", encoding="utf-8")
    (p2 / "CLAUDE.md").write_text("# x\n", encoding="utf-8")
    r2 = _bootstrap_run(p2)
    hp = subprocess.run(["git", "-C", str(p2), "config", "core.hooksPath"], capture_output=True, text=True).stdout.strip()
    check("已接上(沒有 merge-claude-settings.py):走接 hooks、不說沒接上",
          "裝 repo hooks" in r2.stdout and "還沒接上" not in (r2.stdout + r2.stderr) and hp == "scripts/hooks",
          f"hooksPath={hp!r} {(r2.stdout + r2.stderr)[-500:]}")
    p3 = Path(tempfile.mkdtemp(prefix="gctl-bsr3-"))
    subprocess.run(["git", "-C", str(p3), "init"], capture_output=True)
    (p3 / "docs" / "x\x1b[2K\r    fake-knowledge" / "MOC").mkdir(parents=True)
    r3 = _bootstrap_run(p3)
    check("★前置★ 怪名圖譜走中間態", "補齊" in r3.stderr, r3.stderr[-400:])
    check("中間態印出的圖譜目錄名沒有原樣的 ESC 與 CR", "\x1b" not in r3.stderr and "\r" not in r3.stderr, repr(r3.stderr[-400:]))


def t_bootstrap_pull_failure_aborts():
    """bootstrap --pull 拉不到最新 → rc2 中止,不往下走(與 _vendor_toolchain 同政策,不漂移)。

    step1 pull 失敗若只警告,step3 的 auto-init 照樣把過期來源 vendor 進專案——同一個
    降版坑,兩層都要堵。斷言中止且★沒走到 step2★(機器層安裝一步都不能做)。
    """
    import os, subprocess
    if not hasattr(os, "setsid"):
        raise _SrcOnly("非 POSIX(要 os.setsid 跑 bootstrap),這段沒驗到")
    fake_home = Path(tempfile.mkdtemp(prefix="gctl-bsfail-home-"))
    src = Path(tempfile.mkdtemp(prefix="gctl-bsfail-src-"))
    (src / "scripts").mkdir(parents=True)
    (src / "scripts" / "lumos").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(src), "init"], capture_output=True)
    subprocess.run(["git", "-C", str(src), "remote", "add", "origin",
                    str(src / "no-such-remote.git")], capture_output=True)
    proj = Path(tempfile.mkdtemp(prefix="gctl-bsfail-proj-"))
    subprocess.run(["git", "-C", str(proj), "init"], capture_output=True)
    r = subprocess.run(
        [sys.executable, GRAPHCTL, "bootstrap", "--pull"],
        cwd=str(proj), capture_output=True, text=True, timeout=120,
        stdin=subprocess.DEVNULL, start_new_session=True,
        env=dict(os.environ, HOME=str(fake_home), USERPROFILE=str(fake_home),
                 LUMOS_HOME=str(src)))
    check("bootstrap pull 失敗: rc2 中止", r.returncode == 2,
          f"rc={r.returncode} out={r.stdout[-300:]} err={r.stderr[-300:]}")
    check("bootstrap pull 失敗: 未進到 step2(機器層一步都沒做)",
          "[2/3]" not in r.stdout, r.stdout[-300:])
    check("bootstrap pull 失敗: 訊息指路 --allow-stale",
          "--allow-stale" in r.stderr, r.stderr[-300:])


def t_getsh_forwards_args():
    """bootstrap一鍵對稱 std F12:get.sh 真跑 bash——argv 轉發/未知旗標 warn/失敗傳播。"""
    _need_src("get.sh")
    import os, subprocess, json as _j
    repo = Path(GRAPHCTL).resolve().parent.parent
    fake_home_dir = Path(tempfile.mkdtemp(prefix="gctl-getsh-"))
    lh = fake_home_dir / "lumos-src"
    (lh / "scripts").mkdir(parents=True)
    argv_file = fake_home_dir / "argv.json"
    shim = lh / "scripts" / "lumos"
    shim.write_text("#!/usr/bin/env python3\nimport sys, json\n"
                    f"json.dump(sys.argv[1:], open({str(argv_file)!r}, 'w'))\n",
                    encoding="utf-8")
    env = dict(os.environ, LUMOS_HOME=str(lh))
    r = subprocess.run(["bash", str(repo / "get.sh"), "--pull", "--init", "--wat"],
                       env=env, capture_output=True, text=True)
    check("get.sh: rc0", r.returncode == 0, r.stderr[-200:])
    got = _j.loads(argv_file.read_text(encoding="utf-8"))
    check("get.sh: 兩旗標都轉發(非只 $1)", got == ["bootstrap", "--pull", "--init"], f"{got}")
    check("get.sh: 未知旗標 warn 忽略", "不認得 --wat" in r.stderr, r.stderr[-200:])
    check("get.sh: 不再自跑 install --force(委派)", "install" not in " ".join(got), f"{got}")
    # 失敗傳播:shim 回非零 → get.sh exit 非零(set -e)
    shim.write_text("#!/usr/bin/env python3\nimport sys; sys.exit(3)\n", encoding="utf-8")
    r2 = subprocess.run(["bash", str(repo / "get.sh")], env=env, capture_output=True, text=True)
    check("get.sh: bootstrap 失敗 → exit 非零", r2.returncode != 0, f"rc={r2.returncode}")


def t_deinit_strip_claude():
    from pathlib import Path
    m = _load_lumos()
    START = ("<!-- LUMOS:GRAPH-DISCIPLINE:START — 自動注入/更新,勿手改本區塊;"
             "改範本 scripts/templates/graph-discipline.md -->")
    END = "<!-- LUMOS:GRAPH-DISCIPLINE:END -->"

    # case A: 有自有段落 + 注入區塊 → 剝區塊、留自有段落、留檔
    root = Path(tempfile.mkdtemp(prefix="gctl-deinit-cm-a-"))
    (root / "CLAUDE.md").write_bytes(
        ("# CLAUDE.md\n\n我的專案規則。\n\n" + START + "\n圖譜紀律內文\n" + END + "\n").encode("utf-8"))
    stripped = m._deinit_strip_claude(root)
    txt = (root / "CLAUDE.md").read_text(encoding="utf-8")
    check("deinit claude A: 回 True", stripped is True, f"got {stripped}")
    check("deinit claude A: 自有段落保留", "我的專案規則。" in txt, txt)
    check("deinit claude A: 區塊已消失", "GRAPH-DISCIPLINE" not in txt, txt)
    check("deinit claude A: 檔仍在", (root / "CLAUDE.md").exists(), "")

    # case B: 無 START 標記 → no-op、回 False、內容不變
    root = Path(tempfile.mkdtemp(prefix="gctl-deinit-cm-b-"))
    (root / "CLAUDE.md").write_bytes("# CLAUDE.md\n\n只有我的內容\n".encode("utf-8"))
    before = (root / "CLAUDE.md").read_text(encoding="utf-8")
    res = m._deinit_strip_claude(root)
    check("deinit claude B: no-op 回 False", res is False, f"got {res}")
    check("deinit claude B: 內容不變", (root / "CLAUDE.md").read_text(encoding="utf-8") == before, "")

    # case C: CLAUDE.md 不存在 → no-op、回 False、不報錯
    root = Path(tempfile.mkdtemp(prefix="gctl-deinit-cm-c-"))
    res = m._deinit_strip_claude(root)
    check("deinit claude C: 無檔 no-op 回 False", res is False, f"got {res}")
    check("deinit claude C: 仍無 CLAUDE.md", not (root / "CLAUDE.md").exists(), "")

    # case D: END 在 START 之前(corrupt)→ no-op、回 False、內容不變
    root = Path(tempfile.mkdtemp(prefix="gctl-deinit-cm-d-"))
    (root / "CLAUDE.md").write_bytes(("# CLAUDE.md\n" + END + "\n中間\n" + START + "\n").encode("utf-8"))
    before = (root / "CLAUDE.md").read_text(encoding="utf-8")
    res = m._deinit_strip_claude(root)
    check("deinit claude D: END 在 START 前 no-op 回 False", res is False, f"got {res}")
    check("deinit claude D: 內容不變", (root / "CLAUDE.md").read_text(encoding="utf-8") == before, "")


def _mk_f9_src(prefix):
    """造一個假 Lumos 來源:scripts/hooks(claude/impact-hook.py+pre-commit)+scripts/templates/graph-discipline.md。"""
    from pathlib import Path
    src = Path(tempfile.mkdtemp(prefix=prefix))
    (src / "scripts" / "hooks" / "claude").mkdir(parents=True)
    (src / "scripts" / "hooks" / "pre-commit").write_text("#lumos\n")
    (src / "scripts" / "hooks" / "claude" / "impact-hook.py").write_text("#lumos\n")
    (src / "scripts" / "templates").mkdir(parents=True)
    (src / "scripts" / "templates" / "graph-discipline.md").write_text("#lumos\n")
    return src


def t_deinit_remove_vendored():
    from pathlib import Path
    m = _load_lumos()
    src = _mk_f9_src("gctl-deinit-rm-src-")
    root = Path(tempfile.mkdtemp(prefix="gctl-deinit-rm-"))
    sc = root / "scripts"
    (sc / "hooks").mkdir(parents=True)
    (sc / "templates").mkdir(parents=True)
    (sc / "hooks" / "pre-commit").write_text("#!/bin/sh\n")
    (sc / "templates" / "graph-discipline.md").write_text("tpl\n")
    for rel in ("scripts/lumos", "scripts/test_lumos.py", "scripts/merge-claude-settings.py",
                "scripts/graph-rename.sh", "scripts/fetch-notesmd.sh"):
        (root / rel).write_text("x\n")
    (sc / "my_own_helper.py").write_text("mine\n")   # 使用者自有檔

    removed = m._deinit_remove_vendored(root, src)

    check("deinit rm: scripts/lumos 已移", not (sc / "lumos").exists(), "")
    check("deinit rm: scripts/hooks/ 清光 lumos 檔後移除", not (sc / "hooks").exists(), "")
    check("deinit rm: scripts/templates/ 清光 lumos 檔後移除", not (sc / "templates").exists(), "")
    check("deinit rm: 使用者自有檔保留", (sc / "my_own_helper.py").exists(), "")
    check("deinit rm: scripts/ 非空故保留", sc.is_dir(), "")
    check("deinit rm: 回傳列表含 scripts/lumos", "scripts/lumos" in removed, f"{removed}")

    # 第二個 repo:scripts/ 只剩 Lumos-owned → 清空後應 rmdir
    root2 = Path(tempfile.mkdtemp(prefix="gctl-deinit-rm2-"))
    (root2 / "scripts").mkdir()
    (root2 / "scripts" / "lumos").write_text("x\n")
    m._deinit_remove_vendored(root2, src)
    check("deinit rm: scripts/ 清空後 rmdir", not (root2 / "scripts").exists(), "")


def t_deinit_remove_vendored_preserves_user_files():
    """F9 修:兩夾只刪 lumos 檔(對稱安裝端 src 列舉),★保留使用者放這兩夾的自有檔★,有留檔則不移夾。"""
    from pathlib import Path
    m = _load_lumos()
    src = _mk_f9_src("gctl-f9-src-")
    tgt = Path(tempfile.mkdtemp(prefix="gctl-f9-tgt-"))
    (tgt / "scripts" / "hooks" / "claude").mkdir(parents=True)
    (tgt / "scripts" / "hooks" / "pre-commit").write_text("#lumos\n")
    (tgt / "scripts" / "hooks" / "claude" / "impact-hook.py").write_text("#lumos\n")
    (tgt / "scripts" / "hooks" / "my-own-hook").write_text("#mine\n")          # 使用者檔
    (tgt / "scripts" / "templates").mkdir(parents=True)
    (tgt / "scripts" / "templates" / "graph-discipline.md").write_text("#lumos\n")
    (tgt / "scripts" / "templates" / "my-template.md").write_text("#mine\n")   # 使用者檔
    m._deinit_remove_vendored(tgt, src)
    check("F9: lumos hook 檔被刪", not (tgt / "scripts" / "hooks" / "pre-commit").exists())
    check("F9: lumos claude hook 被刪",
          not (tgt / "scripts" / "hooks" / "claude" / "impact-hook.py").exists())
    check("F9: ★使用者 hook 保留★", (tgt / "scripts" / "hooks" / "my-own-hook").exists())
    check("F9: lumos 範本被刪", not (tgt / "scripts" / "templates" / "graph-discipline.md").exists())
    check("F9: ★使用者範本保留★", (tgt / "scripts" / "templates" / "my-template.md").exists())
    check("F9: 有使用者檔的夾保留(不整夾刪)",
          (tgt / "scripts" / "hooks").is_dir() and (tgt / "scripts" / "templates").is_dir())


def t_deinit_remove_vendored_no_src_conservative():
    """F9 fallback(a):src 缺(None)→ 保守留夾、不刪、warn(never delete unknown)。"""
    from pathlib import Path
    m = _load_lumos()
    tgt = Path(tempfile.mkdtemp(prefix="gctl-f9n-tgt-"))
    (tgt / "scripts" / "hooks").mkdir(parents=True)
    (tgt / "scripts" / "hooks" / "pre-commit").write_text("x")
    m._deinit_remove_vendored(tgt, None)
    check("F9 fallback: src=None → 保守留夾、lumos 檔也不刪(never delete unknown)",
          (tgt / "scripts" / "hooks" / "pre-commit").exists())


def t_deinit_detect_installed():
    import subprocess
    from pathlib import Path
    m = _load_lumos()

    # 無安裝痕跡 → False
    bare = Path(tempfile.mkdtemp(prefix="gctl-deinit-det0-"))
    subprocess.run(["git", "-C", str(bare), "init"], capture_output=True, text=True)
    check("deinit detect: 空 repo False", m._deinit_detect_installed(bare) is False, "")

    # core.hooksPath 有值 → True
    h = Path(tempfile.mkdtemp(prefix="gctl-deinit-det1-"))
    subprocess.run(["git", "-C", str(h), "init"], capture_output=True, text=True)
    subprocess.run(["git", "-C", str(h), "config", "core.hooksPath", "scripts/hooks"],
                   capture_output=True, text=True)
    check("deinit detect: hooksPath 有值 True", m._deinit_detect_installed(h) is True, "")

    # scripts/hooks/ 存在 → True
    s = Path(tempfile.mkdtemp(prefix="gctl-deinit-det2-"))
    subprocess.run(["git", "-C", str(s), "init"], capture_output=True, text=True)
    (s / "scripts" / "hooks").mkdir(parents=True)
    check("deinit detect: scripts/hooks 存在 True", m._deinit_detect_installed(s) is True, "")

    # _claude_block_present
    c = Path(tempfile.mkdtemp(prefix="gctl-deinit-det3-"))
    (c / "CLAUDE.md").write_text("# CLAUDE.md\n<!-- LUMOS:GRAPH-DISCIPLINE:START x -->\n", encoding="utf-8")
    check("deinit detect: claude 區塊在 True", m._claude_block_present(c) is True, "")
    check("deinit detect: 無 claude False",
          m._claude_block_present(Path(tempfile.mkdtemp(prefix="gctl-deinit-det4-"))) is False, "")


def _mk_installed_project(prefix="gctl-deinit-proj-", with_vault=True, slug="demo"):
    """造一個已裝 Lumos 專案層的 hermetic repo(不跑 init/update,純手工)。回傳 root。"""
    import subprocess
    from pathlib import Path
    root = Path(tempfile.mkdtemp(prefix=prefix))
    subprocess.run(["git", "-C", str(root), "init"], capture_output=True, text=True)
    subprocess.run(["git", "-C", str(root), "config", "core.hooksPath", "scripts/hooks"],
                   capture_output=True, text=True)
    sc = root / "scripts"
    (sc / "hooks").mkdir(parents=True)
    (sc / "templates").mkdir(parents=True)
    (sc / "hooks" / "pre-commit").write_text("#!/bin/sh\nexit 0\n")
    (sc / "templates" / "graph-discipline.md").write_text("tpl\n")
    for rel in ("scripts/lumos", "scripts/test_lumos.py", "scripts/merge-claude-settings.py",
                "scripts/graph-rename.sh", "scripts/fetch-notesmd.sh"):
        (root / rel).write_text("x\n")
    START = ("<!-- LUMOS:GRAPH-DISCIPLINE:START — 自動注入/更新,勿手改本區塊;"
             "改範本 scripts/templates/graph-discipline.md -->")
    END = "<!-- LUMOS:GRAPH-DISCIPLINE:END -->"
    (root / "CLAUDE.md").write_bytes(
        ("# CLAUDE.md\n\n我的規則\n\n" + START + "\n紀律\n" + END + "\n").encode("utf-8"))
    if with_vault:
        kg = root / "docs" / f"{slug}-knowledge"
        (kg / "MOC").mkdir(parents=True)
        (kg / "Systems").mkdir(parents=True)
        (kg / "MOC" / "index.md").write_text("# idx\n")
        (kg / "Systems" / "S.md").write_text("# S\n")
    return root

def _deinit_run(root, *args, stdin_data=None):
    """從 root 跑 lumos deinit(cwd=root,git toplevel 即 root)。"""
    import subprocess, os
    fake = tempfile.mkdtemp(prefix="gctl-deinit-home-")
    # F9 後:兩夾逐檔刪需 src 列舉 lumos 檔;假 HOME 下 _lumos_src 解析不到(→保守留夾)。
    # 未顯式帶 --source 者,注入真 repo 當來源(反映真實情境:Lumos 來源恆在),使 hooks 如常移除。
    if "--source" not in args:
        args = (*args, "--source", str(Path(GRAPHCTL).resolve().parent.parent))
    # stdin_data=None → 顯式 DEVNULL,確保非 tty(否則繼承環境 stdin;Windows/某些終端
    # isatty() 不可靠,會誤判互動 → 走 input() 撞 EOF)。有資料才用 input= 餵。
    kw = {"input": stdin_data} if stdin_data is not None else {"stdin": subprocess.DEVNULL}
    return subprocess.run([sys.executable, GRAPHCTL, "deinit", *args],
                          cwd=str(root), **kw,
                          env=dict(os.environ, HOME=fake, USERPROFILE=fake),
                          capture_output=True, text=True)

def t_deinit_cmd_basic():
    from pathlib import Path
    # 整體(graph 在 Task 7 才刪;此處 --keep-graph 行為驗非破壞動作)
    root = _mk_installed_project()
    r = _deinit_run(root, "--keep-graph", "--yes")
    check("deinit cmd: rc 0", r.returncode == 0, f"{r.returncode} {r.stderr}")
    import subprocess
    hp = subprocess.run(["git", "-C", str(root), "config", "core.hooksPath"],
                        capture_output=True, text=True)
    check("deinit cmd: core.hooksPath 已 unset", hp.stdout.strip() == "", f"{hp.stdout!r}")
    check("deinit cmd: scripts/hooks/ 已移", not (root / "scripts" / "hooks").exists(), "")
    check("deinit cmd: scripts/lumos 已移", not (root / "scripts" / "lumos").exists(), "")
    cm = (root / "CLAUDE.md").read_text(encoding="utf-8")
    check("deinit cmd: claude 自有段落留", "我的規則" in cm, cm)
    check("deinit cmd: claude 區塊剝", "GRAPH-DISCIPLINE" not in cm, cm)

    # case 5 白名單:使用者自有檔保留
    root = _mk_installed_project(prefix="gctl-deinit-white-")
    (root / "scripts" / "mine.py").write_text("mine\n")
    _deinit_run(root, "--keep-graph", "--yes")
    check("deinit cmd: 使用者自有 scripts/mine.py 保留", (root / "scripts" / "mine.py").exists(), "")

    # case 7 來源自我保護:--source 指到 root 本身 → 拒絕 + rc2 + 無副作用
    root = _mk_installed_project(prefix="gctl-deinit-src-")
    r = _deinit_run(root, "--keep-graph", "--yes", "--source", str(root))
    check("deinit cmd: 來源自我保護 rc2", r.returncode == 2, f"{r.returncode} {r.stdout} {r.stderr}")
    check("deinit cmd: 自我保護下 scripts/lumos 未動", (root / "scripts" / "lumos").exists(), "")

    # case 4 冪等:乾淨 repo → rc0 + 印未安裝
    bare = Path(tempfile.mkdtemp(prefix="gctl-deinit-bare-"))
    subprocess.run(["git", "-C", str(bare), "init"], capture_output=True, text=True)
    r = _deinit_run(bare, "--yes")
    check("deinit cmd: 冪等 rc0", r.returncode == 0, f"{r.returncode} {r.stderr}")
    check("deinit cmd: 冪等印未安裝", "未安裝" in r.stdout, r.stdout)


def t_deinit_graph():
    import subprocess, os
    from pathlib import Path

    # case 1 完整 deinit:default(--yes)→ vault 不存在 + 其餘皆拆
    root = _mk_installed_project(prefix="gctl-deinit-g1-")
    r = _deinit_run(root, "--yes")
    check("deinit graph1: rc0", r.returncode == 0, f"{r.returncode} {r.stderr}")
    check("deinit graph1: vault 已刪", not (root / "docs" / "demo-knowledge").exists(), "")
    check("deinit graph1: scripts/lumos 已移", not (root / "scripts" / "lumos").exists(), "")

    # case 2 --keep-graph:vault 仍在
    root = _mk_installed_project(prefix="gctl-deinit-g2-")
    _deinit_run(root, "--keep-graph", "--yes")
    check("deinit graph2: --keep-graph 保留 vault", (root / "docs" / "demo-knowledge").is_dir(), "")

    # case 8 --dry-run:vault + config + 檔案全不動
    root = _mk_installed_project(prefix="gctl-deinit-g8-")
    r = _deinit_run(root, "--dry-run")
    check("deinit graph8: dry-run rc0", r.returncode == 0, f"{r.returncode}")
    check("deinit graph8: dry-run vault 仍在", (root / "docs" / "demo-knowledge").is_dir(), "")
    check("deinit graph8: dry-run scripts/lumos 仍在", (root / "scripts" / "lumos").exists(), "")
    hp = subprocess.run(["git", "-C", str(root), "config", "core.hooksPath"],
                        capture_output=True, text=True)
    check("deinit graph8: dry-run hooksPath 未動", hp.stdout.strip() == "scripts/hooks", f"{hp.stdout!r}")

    # case 9 非互動防呆:預設(無 --yes)+ 非 tty → 拒絕刪 + rc2 + vault 仍在
    root = _mk_installed_project(prefix="gctl-deinit-g9-")
    r = _deinit_run(root)   # subprocess capture → stdin 非 tty
    check("deinit graph9: 非互動無 --yes rc2", r.returncode == 2, f"{r.returncode} {r.stdout} {r.stderr}")
    check("deinit graph9: vault 未刪", (root / "docs" / "demo-knowledge").is_dir(), "")

    # case 10 vault==root 鐵閘:standalone vault repo(非 _lumos_src)→ 絕不 rmtree
    root = Path(tempfile.mkdtemp(prefix="gctl-deinit-g10-"))
    subprocess.run(["git", "-C", str(root), "init"], capture_output=True, text=True)
    subprocess.run(["git", "-C", str(root), "config", "core.hooksPath", "scripts/hooks"],
                   capture_output=True, text=True)
    (root / "MOC").mkdir(); (root / "Systems").mkdir()
    (root / "MOC" / "index.md").write_text("# idx\n")
    (root / "important_note.md").write_text("不可刪\n")
    START = ("<!-- LUMOS:GRAPH-DISCIPLINE:START — 自動注入/更新,勿手改本區塊;"
             "改範本 scripts/templates/graph-discipline.md -->")
    END = "<!-- LUMOS:GRAPH-DISCIPLINE:END -->"
    (root / "CLAUDE.md").write_bytes(("# CLAUDE.md\n\n" + START + "\nx\n" + END + "\n").encode("utf-8"))
    r = _deinit_run(root, "--yes")
    check("deinit graph10: 鐵閘 rc0", r.returncode == 0, f"{r.returncode} {r.stderr}")
    check("deinit graph10: 印 standalone vault 警示", "standalone vault" in r.stderr, r.stderr)
    check("deinit graph10: repo 根仍在(絕無 rmtree)", (root / "important_note.md").exists(), "")
    check("deinit graph10: MOC/ 圖譜仍在", (root / "MOC" / "index.md").exists(), "")
    hp = subprocess.run(["git", "-C", str(root), "config", "core.hooksPath"],
                        capture_output=True, text=True)
    check("deinit graph10: 其餘動作仍執行(hooksPath unset)", hp.stdout.strip() == "", f"{hp.stdout!r}")
    cm = (root / "CLAUDE.md").read_text(encoding="utf-8")
    check("deinit graph10: 其餘動作仍執行(claude 區塊剝)", "GRAPH-DISCIPLINE" not in cm, cm)

    # case 3 拆閘有效:deinit 後 commit「改 code 不動圖譜」不被擋
    root = _mk_installed_project(prefix="gctl-deinit-g3-")
    _deinit_run(root, "--keep-graph", "--yes")
    hp = subprocess.run(["git", "-C", str(root), "config", "core.hooksPath"],
                        capture_output=True, text=True)
    check("deinit graph3: core.hooksPath 空", hp.stdout.strip() == "", f"{hp.stdout!r}")
    check("deinit graph3: scripts/hooks/ 不存在", not (root / "scripts" / "hooks").exists(), "")
    (root / "code.py").write_text("print(1)\n")
    subprocess.run(["git", "-C", str(root), "add", "-A"], capture_output=True, text=True)
    cr = subprocess.run(["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t",
                         "commit", "-m", "change code only"], capture_output=True, text=True)
    check("deinit graph3: commit 不被擋(rc0)", cr.returncode == 0, f"{cr.returncode} {cr.stdout} {cr.stderr}")


def t_fold_mirror_sections():
    m = _import_lumos()
    text = "---\nsummary: |-\n  KEY:x\n---\n## §2 A\n```json\n{}\n```\n## §4 誠實天花板\nc\n## §5 審計修正紀錄\nd"
    secs = m._fold_mirror_sections(text)
    assert "summary" in secs
    assert any("誠實天花板" in s for s in secs)   # 容 §4 前綴(r1-F5)
    assert any("審計修正紀錄" in s for s in secs)
    assert any("json" in s.lower() for s in secs)  # json fence 算鏡像段
    check("fold_mirror_sections: summary 在列表", "summary" in secs, str(secs))
    check("fold_mirror_sections: 誠實天花板(含節號)", any("誠實天花板" in s for s in secs), str(secs))
    check("fold_mirror_sections: 審計修正紀錄(含節號)", any("審計修正紀錄" in s for s in secs), str(secs))
    check("fold_mirror_sections: json fence 算鏡像段", any("json" in s.lower() for s in secs), str(secs))


def t_fold_value_drift():
    m = _import_lumos()
    text = "§1 用 `fold-check <node>`\n§2 用 `fold-check <path>`\n## §9 審計修正紀錄\nfold-check <node> 舊史"
    d = m._fold_value_drift(text)
    keys = [x["key"] for x in d]
    check("fold_value_drift: fold-check 全文域 body↔body 命中", "fold-check" in keys, str(keys))
    # 審計紀錄段的 <node> 不算(r2:排除掃描)——不應因它多一筆
    check("fold_value_drift: fold-check 只有一筆(審計段不計)", len([x for x in d if x["key"]=="fold-check"]) == 1, str(d))
    check("fold_value_drift: 一致→無 flag", m._fold_value_drift("只有 `fold-check <path>` 一種") == [], "")

    # C1 regression: 多節文件中 §1/§2/§3 不應觸發假陽(_sec pattern 已移除)
    multi_sec = "## §1 a\n## §2 b\n## §3 c"
    keys_c1 = [x["key"] for x in m._fold_value_drift(multi_sec)]
    check("fold_value_drift C1: §號無假陽(_sec 不在 keys)", "_sec" not in keys_c1, f"keys={keys_c1}")
    check("fold_value_drift C1: 多節文件無 drift", keys_c1 == [], f"keys={keys_c1}")

    # C2 regression: 審計段在中間時,後段 token 不被誤排除
    mid_audit = (
        "fold-check alpha\n"
        "## 審計修正紀錄\n"
        "fold-check OLD\n"
        "## 後段\n"
        "fold-check beta\n"
    )
    d_c2 = m._fold_value_drift(mid_audit)
    keys_c2 = [x["key"] for x in d_c2]
    # alpha vs beta → drift should be detected (後段未被誤刪)
    check("fold_value_drift C2: 後段 token 未被誤排除", "fold-check" in keys_c2, f"drifts={d_c2}")
    # OLD from audit section should NOT be in the values
    fc_entry = next((x for x in d_c2 if x["key"] == "fold-check"), None)
    check("fold_value_drift C2: fc_entry 存在", fc_entry is not None, str(d_c2))
    if fc_entry is not None:
        vals_c2 = {fc_entry["a"], fc_entry["b"]}
        check("fold_value_drift C2: 審計段 OLD 不納入掃描", "OLD" not in vals_c2, f"vals={vals_c2}")


def t_fold_reverse_omission():
    m = _import_lumos()
    text = "---\nsummary: |-\n  KEY:用 --foo\n---\n## §2 body\n用 --foo 和 --bar 和 `<path>`"
    r = m._fold_reverse_omission(text)
    toks = [x["token"] for x in r]
    check("fold_reverse_omission: --bar body 有 summary 無→命中", "--bar" in toks, str(toks))
    check("fold_reverse_omission: --foo 兩邊都有→不 flag", "--foo" not in toks, str(toks))
    check("fold_reverse_omission: placeholder <path> 排除(r2-F5)", "<path>" not in toks and "path" not in toks, str(toks))


def t_fold_reverse_omission_no_frontmatter():
    """空檔與無 frontmatter 的 .md 傳入 _fold_reverse_omission 不應拋例外。
    修前:fm_lines=None 時 `for line in fm_lines:` 拋 TypeError。
    修後:guard `(fm_lines or [])` → 回空 list / 合理 rc。
    """
    m = _import_lumos()

    # 空字串(空檔)
    result_empty = m._fold_reverse_omission("")
    check("fold_reverse_omission 空檔: 回 list 不拋例外", isinstance(result_empty, list), repr(result_empty))

    # 純 markdown 無 --- frontmatter
    plain_md = "# 標題\n\n這是一段純 markdown，沒有 frontmatter。\n\n用到 --some-flag 指令。\n"
    result_plain = m._fold_reverse_omission(plain_md)
    check("fold_reverse_omission 無 frontmatter: 回 list 不拋例外", isinstance(result_plain, list), repr(result_plain))
