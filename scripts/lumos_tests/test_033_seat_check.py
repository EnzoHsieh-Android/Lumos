# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_033_seat_check:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ═══ 驗證層自證三件 S1/S2 落地(2026-08-06,plan:Projects/驗證層自證三件_計劃)═══

def t_s2_loop_next_random_type_draw():
    """[S2 同場補]canary 型別派工當下隨機抽(日報 gap③:固定輪替=可猜=答案印在考卷背面)。
    ①slot 值域仍限 a-d ②同輪 slot 間不重複(width≤4;冗餘灌水 caught-rate 紀律的機械半)
    ③跨多次呼叫 slot1 至少出現 2 種值(12 抽全同的機率 (1/4)^11≈0,非 flaky)
    翻紅釘:改回 (i+n-1)%4 固定輪替 → ③翻紅(恆同值)。"""
    print("t_s2_loop_next_random_type_draw")
    import ast
    v = mkvault()
    lid = f"rndtype-{_M1U}"
    seen_slot1 = set()
    for _ in range(12):
        r = run(v, "loop", "next", lid, "--tier", "standard", "--orchestrator", "claude")
        line = next((l for l in r.stdout.splitlines() if "canary_type:" in l), "")
        d = ast.literal_eval(line.split("canary_type:", 1)[1].strip())
        vals = list(d.values())
        check("slot 值域限 a-d", all(x in ("a", "b", "c", "d") for x in vals), line) if _ == 0 else None
        if len(vals) <= 4 and len(set(vals)) != len(vals):
            check("★同輪 slot 間不重複(width≤4)★", False, line)
            return
        seen_slot1.add(d.get("slot1"))
    check("★同輪 slot 間不重複(width≤4)★", True, "")
    check("★隨機抽:12 次呼叫 slot1 非恆同值★", len(seen_slot1) >= 2, str(seen_slot1))
    # light 單席路徑:單值且在值域
    r = run(v, "loop", "next", f"rndlight-{_M1U}", "--tier", "light", "--orchestrator", "claude")
    line = next((l for l in r.stdout.splitlines() if "canary_type:" in l), "")
    val = line.split("canary_type:", 1)[1].strip()
    check("light 單席隨機抽仍在值域", val in ("a", "b", "c", "d"), line)


def t_s2_canary_stats_type_coverage():
    """[S2 回溯層]canary-stats 型別覆蓋率如實分層(plan r2 折入:數字要即時計算):
    attr(結構化 canary_type)/note(散文 type=X regex fallback)/unknown 三層分開數,
    印覆蓋率行——不硬猜、unknown 不併入任何型別。
    翻紅釘:拔 note fallback 或 unknown 計數 → 斷言翻紅。"""
    print("t_s2_canary_stats_type_coverage")
    v = mkvault()
    lid = f"cov-{_M1U}"
    run(v, "canary", "record", "caught", "--report", _sevrep(v.parent), "--loop", lid, "--auditor", "s1", "--severity", "minor",
        "--canary-type", "b", expect_rc=0)
    run(v, "canary", "record", "caught", "--report", _sevrep(v.parent), "--loop", lid, "--auditor", "s2", "--severity", "minor",
        "--note", "r1 type=c caught 舊慣例散文", expect_rc=0)
    run(v, "canary", "record", "missed", "--report", _sevrep(v.parent), "--loop", lid, "--auditor", "s3", "--severity", "minor",
        "--note", "無型別線索的舊筆", expect_rc=0)
    r = run(v, "loop", "canary-stats", lid)
    check("★覆蓋率行:attr/note/unknown 三層分開數★", r.returncode == 0
          and "attr 1" in r.stdout and "note 1" in r.stdout and "unknown 1" in r.stdout, r.stdout[:600])
    check("note-derived 型別列出且標示來源", "c" in r.stdout and "note" in r.stdout, r.stdout[:600])


def t_s1_seat_check():
    """[S1 唯一新碼]seat-check 有講沒做對帳(evidra protocol_violation 語彙):
    ①unreported=dispatch materials 在報告零觸及(路徑機械比對;lens 觀測不判定)
    ②out_of_scope=finding 引句錨不進任何 material(證據 file:line 恆合法——只驗引句錨定)
    ③空 materials=vacuous 豁免 ④恆 rc0(觀測);--ledger 時越界寫 out-of-scope.jsonl
    翻紅釘:拔空 materials 豁免 → ③翻紅;拔 ledger append → ④斷言翻紅。"""
    print("t_s1_seat_check")
    import json as _j
    v = mkvault()
    d = v.parent / "seatcheck"
    d.mkdir(exist_ok=True)
    (d / "matA.md").write_text("# 材料A\n這段是被審材料的甲宣稱長這樣。\n", encoding="utf-8")
    (d / "matB.md").write_text("# 材料B\n乙檔案的內容完全不同。\n", encoding="utf-8")
    disp = d / "r1-dispatch.json"
    disp.write_text(_j.dumps({"round": "r1", "seat": "s1", "lens": "正確性",
                              "materials": [str(d / "matA.md"), str(d / "matB.md")],
                              "auditor": "sonnet"}, ensure_ascii=False), encoding="utf-8")
    # a) 觸及兩材料+引句錨定 matA → 無 unreported/out_of_scope
    rep_ok = d / "rep-ok.md"
    rep_ok.write_text("審了 matA.md 與 matB.md。\n引句:「這段是被審材料的甲宣稱長這樣」有問題。\n", encoding="utf-8")
    r = run(v, "seat-check", str(rep_ok), "--dispatch", str(disp))
    check("★乾淨報告:rc0 且無 unreported/out_of_scope★", r.returncode == 0
          and "unreported 0" in r.stdout and "out_of_scope 0" in r.stdout, r.stdout[:400])
    # b) 漏 matB → unreported 1
    rep_miss = d / "rep-miss.md"
    rep_miss.write_text("只審了 matA.md。\n引句:「這段是被審材料的甲宣稱長這樣」。\n", encoding="utf-8")
    r = run(v, "seat-check", str(rep_miss), "--dispatch", str(disp))
    check("★漏材料=unreported(仍 rc0 觀測)★", r.returncode == 0 and "unreported 1" in r.stdout,
          r.stdout[:400])
    # c) 引句錨不進任何材料 → out_of_scope + ledger append
    led = d / "out-of-scope.jsonl"
    rep_oos = d / "rep-oos.md"
    rep_oos.write_text("審了 matA.md 與 matB.md。\n引句:「這句話在兩份材料都找不到來源喔」錨定外部。\n", encoding="utf-8")
    r = run(v, "seat-check", str(rep_oos), "--dispatch", str(disp), "--ledger", str(led))
    check("★引句出界=out_of_scope(仍 rc0)★", r.returncode == 0 and "out_of_scope 1" in r.stdout,
          r.stdout[:400])
    rows = [_j.loads(l) for l in led.read_text(encoding="utf-8").splitlines() if l.strip()]
    check("★越界帳 append:{round,seat,quote,reason}★", len(rows) == 1
          and rows[0]["round"] == "r1" and rows[0]["seat"] == "s1" and rows[0]["quote"], str(rows)[:300])
    # d) 空 materials → vacuous 豁免
    disp_empty = d / "r1-dispatch-empty.json"
    disp_empty.write_text(_j.dumps({"round": "r1", "seat": "s2", "lens": "-", "materials": [],
                                    "auditor": "sonnet"}), encoding="utf-8")
    r = run(v, "seat-check", str(rep_oos), "--dispatch", str(disp_empty))
    check("★空 materials=vacuous 豁免(不判 unreported/out_of_scope)★", r.returncode == 0
          and "vacuous" in r.stdout, r.stdout[:400])
    # e) dispatch 讀不到=rc2(壞輸入 fail loud,非觀測靜默)
    r = run(v, "seat-check", str(rep_ok), "--dispatch", str(d / "不存在.json"))
    check("dispatch 缺檔=rc2", r.returncode == 2, str(r.returncode))


def t_s1_seat_check_bad_dispatch():
    """合法 JSON 不等於可用派工單；普通／最佳化 CLI 都在讀材料前回 rc2。"""
    print("t_s1_seat_check_bad_dispatch")
    import json as _j
    v = mkvault()
    d = v.parent / "seat-shape"
    d.mkdir()
    report = d / "report.md"
    report.write_text("引句:「這句有足夠中文字但是不在材料範圍」。\n", encoding="utf-8")
    material = d / "材料 有空白.md"
    material.write_text("有效材料內容。\n", encoding="utf-8")
    ledger = d / "ledger.jsonl"
    before = b'{"previous":true}\n'
    # 頂層空陣列 [] 現在認得(頂層陣列每個元素一席),改成 vacuous rc0(實驗回饋小修第二批 範圍 2),見下面另驗
    cases = [(x, "dispatch") for x in [None, True, 1, "dispatch"]]
    cases += [({"materials": x}, "materials") for x in [False, 0, "", {}, {"bad": "shape"}]]
    cases += [({"materials": [x]}, "materials[0]")
              for x in [None, False, 1, [], {}, "", "nul\x00path"]]
    cases += [({"materials": [str(material), {}]}, "materials[1]")]
    cases += [({"materials": ["\ud800"]}, "materials[0]"),
              ({"materials": [str(material), "\udc00"]}, "materials[1]")]
    for i, (value, field) in enumerate(cases):
        dispatch = d / "dispatch.json"
        dispatch.write_text(_j.dumps(value, ensure_ascii=True), encoding="utf-8")
        check(f"JSON 已成功解析且保留現場形態 {i}", _j.loads(dispatch.read_text()) == value
              and report.is_file() and material.is_file())
        for optimized in (False, True):
            ledger.write_bytes(before)
            args = [sys.executable, *(["-O"] if optimized else []), GRAPHCTL,
                    "--vault", str(v), "seat-check", str(report), "--dispatch", str(dispatch),
                    "--ledger", str(ledger), "--json"]
            r = subprocess.run(args, capture_output=True, text=True, timeout=15)
            check(f"壞派工形態 {i} optimized={optimized} 是輸入錯誤 rc2", r.returncode == 2,
                  str(r.returncode) + r.stderr[-180:])
            check(f"壞派工形態 {i} optimized={optimized} 無 traceback 或假觀測 JSON",
                  "Traceback" not in r.stderr and not r.stdout.strip()
                  and "擋下:" in r.stderr and field in r.stderr,
                  r.stdout[:100] + r.stderr[-180:])
            check(f"壞派工形態 {i} optimized={optimized} 不寫越界帳", ledger.read_bytes() == before)
    dispatch = d / "dispatch.json"
    dispatch.write_text("[]", encoding="utf-8")
    r = subprocess.run([sys.executable, GRAPHCTL, "--vault", str(v), "seat-check", str(report), "--dispatch", str(dispatch), "--json"],
                       capture_output=True, text=True, timeout=15)
    check("頂層空陣列 [] → vacuous rc0(小修第二批:頂層陣列認得)", r.returncode == 0 and _j.loads(r.stdout or "{}").get("vacuous") is True,
          r.stdout[-200:] + r.stderr[-200:])


def t_s1_seat_check_valid_dispatch():
    """空材料豁免與實際觀測不變，不把漏材料／引句越界升成阻擋。"""
    print("t_s1_seat_check_valid_dispatch")
    import json as _j
    v = mkvault()
    d = v.parent / "seat-valid"
    d.mkdir()
    material = d / "材料 有空白.md"
    material.write_text("這句有效的引用來自實際被審材料。\n", encoding="utf-8")
    report = d / "report.md"
    report.write_text("材料 有空白.md\n引句:「這句有效的引用來自實際被審材料」。\n", encoding="utf-8")
    dispatch = d / "dispatch.json"
    for value in ({}, {"materials": None}, {"materials": []}):
        dispatch.write_text(_j.dumps(value), encoding="utf-8")
        r = run(v, "seat-check", str(report), "--dispatch", str(dispatch), "--json")
        check("合法空材料保留 rc0 豁免", r.returncode == 0 and _j.loads(r.stdout)["vacuous"], r.stderr)
    dispatch.write_text(_j.dumps({"round": "r1", "seat": "s1", "materials": [str(material)]},
                                ensure_ascii=False), encoding="utf-8")
    r = run(v, "seat-check", str(report), "--dispatch", str(dispatch), "--json")
    out = _j.loads(r.stdout)
    check("含空白中文路徑的實際材料正常對帳", r.returncode == 0 and not out["vacuous"]
          and not out["unreported"] and not out["out_of_scope"], r.stdout)
    report.write_text("引句:「這句是越界引言因為不在被審材料裡」。\n", encoding="utf-8")
    ledger = d / "ledger.jsonl"
    r = run(v, "seat-check", str(report), "--dispatch", str(dispatch), "--ledger", str(ledger), "--json")
    out = _j.loads(r.stdout)
    check("有效派工的漏報及越界仍 rc0 觀測", r.returncode == 0
          and out["unreported"] == [str(material)] and len(out["out_of_scope"]) == 1, r.stdout)
    row = _j.loads(ledger.read_text())
    check("有效越界仍寫既有帳本欄位", row["round"] == "r1" and row["seat"] == "s1"
          and row["quote"] == out["out_of_scope"][0])


def t_s1_seat_check_surrogateescape_dispatch():
    """可編碼 surrogateescape 路徑依舊只觀測；材料缺失不升成輸入錯誤。"""
    print("t_s1_seat_check_surrogateescape_dispatch")
    import json as _j
    v = mkvault()
    d = v.parent / "seat-surrogateescape"
    d.mkdir()
    name = _os_mod.fsdecode(b"material-\x80.md")
    material = d / name
    present = d / "present.md"
    present.write_text("這句合法引用確實來自實際存在的材料。\n", encoding="utf-8")
    # macOS APFS 不一定准許非 UTF-8 檔名字節；材料缺失本來就只觀測。
    check("現場路徑可編碼、另一份材料存在且測試路徑缺失",
          "\udc80" in name and _os_mod.fsencode(name) == b"material-\x80.md"
          and present.is_file() and not material.exists())
    report, dispatch = d / "report.md", d / "dispatch.json"
    report.write_text("present.md\n引句:「這句合法引用確實來自實際存在的材料」。\n", encoding="utf-8")
    dispatch.write_text(_j.dumps({"materials": [str(present), str(material)]}, ensure_ascii=True), encoding="utf-8")
    child_env = dict(_os_mod.environ, PYTHONIOENCODING="utf-8:surrogateescape")
    for optimized in (False, True):
        args = [sys.executable, *(["-O"] if optimized else []), GRAPHCTL,
                "--vault", str(v), "seat-check", str(report), "--dispatch", str(dispatch), "--json"]
        # JSON 輸出的路徑可能帶原始檔名字節；二進位收貨再採同樣的 surrogateescape 還原。
        result = subprocess.run(args, capture_output=True, env=child_env, timeout=15)
        stdout = result.stdout.decode("utf-8", errors="surrogateescape")
        out = _j.loads(stdout) if result.returncode == 0 else {}
        check(f"可編碼 surrogateescape optimized={optimized} 保持合法觀測",
              result.returncode == 0 and out.get("vacuous") is False, repr(result.stderr[-180:]))
        check(f"可編碼 surrogateescape optimized={optimized} 真實材料錨定",
              out.get("unreported") == [str(material)] and out.get("out_of_scope") == [], repr(stdout[-180:]))


def _fx2_seat(cwd, report, dispatch, *args, as_json=True):
    """跑 seat-check(cwd 決定相對材料路徑先從哪解)→ (rc, JSON 或 None, stdout, stderr)。"""
    import json as _j
    cmd = [sys.executable, GRAPHCTL, "seat-check", str(report), "--dispatch", str(dispatch), *args] + (["--json"] if as_json else [])
    r = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, timeout=60)
    out = None
    if as_json and r.returncode == 0:
        try:
            out = _j.loads(r.stdout)
        except ValueError:
            out = None
    return r.returncode, out, r.stdout, r.stderr


def _fx2_seat_dir(dispatch, files=None, sub="d"):
    """臨時目錄 T:T/<sub>/r2-dispatch.json 寫 dispatch,files={相對 T 的路徑: 內容}→ (T, 派工單路徑)。"""
    import json as _j
    t = Path(tempfile.mkdtemp(prefix="gctl-fx2seat-"))
    (t / sub).mkdir(parents=True, exist_ok=True)
    for rel, body in (files or {}).items():
        (t / rel).parent.mkdir(parents=True, exist_ok=True)
        (t / rel).write_text(body, encoding="utf-8")
    dp = t / sub / "r2-dispatch.json"
    dp.write_text(dispatch if isinstance(dispatch, str) else _j.dumps(dispatch, ensure_ascii=False), encoding="utf-8")
    return t, dp


def _fx2_report(t, name, text="審了。\n"):
    p = t / "d" / name
    p.write_text(text, encoding="utf-8")
    return p


_FX2_PATCHES = {"d/a.patch": "甲材料:這段話只在甲材料裡出現。\n", "d/b.patch": "乙材料:這段話只在乙材料裡出現。\n"}


def t_seat_check_reads_seats_array():
    """[實驗回饋小修第二批 S4] 派工單有 seats 陣列(不論頂層有沒有 auditor)、報告檔名完全等於 <round>-<名> 或帶了對得上的 --seat →
    seat-check 用那一席的材料判、不回 vacuous;seats 優先於頂層 auditor;席名 seat/auditor/id 三欄各算一次;頂層陣列與扁平派工單共用形狀;
    那席沒材料退回最外層;材料相對路徑先目前目錄、再派工單目錄;越界帳與 lens 填挑到的席;loop status --roster 數 seats 裡的席。
    預期值照計劃〈預期值表〉S4 各列;守的錯:實際派工單幾乎都是 seats 陣列,原本每次回 vacuous 看起來像通過(實驗 T13/T50)。"""
    import json as _j
    D1 = {"round": "r2", "seats": [{"seat": "sonnet", "materials": ["d/b.patch"]},
                                   {"seat": "正確性-sonnet", "lens": "正確性", "materials": ["d/a.patch"]}]}
    t, dp = _fx2_seat_dir(D1, _FX2_PATCHES)
    rep = _fx2_report(t, "r2-正確性-sonnet.md")
    rc, out, so, se = _fx2_seat(t, rep, dp)
    check("S4 報告 r2-正確性-sonnet.md → 用 d/a.patch 判、vacuous false、seat_used 正確性-sonnet",
          rc == 0 and out and out["resolved"] == ["d/a.patch"] and out["vacuous"] is False and out["seat_used"] == "正確性-sonnet", f"{rc} {so} {se}")
    check("S4 輸出的 seat 與 lens 填挑到那一席", out and out["seat"] == "正確性-sonnet" and out["lens"] == "正確性", str(out))
    rep_x = _fx2_report(t, "r2-x.md")
    rc, out, so, se = _fx2_seat(t, rep_x, dp, "--seat", "sonnet")
    check("S4 報告 r2-x.md、帶 --seat sonnet → 用 d/b.patch 判", rc == 0 and out and out["resolved"] == ["d/b.patch"] and out["seat_used"] == "sonnet",
          f"{rc} {so} {se}")
    led = t / "oos.jsonl"
    rep_q = _fx2_report(t, "r2-正確性-sonnet.md", "審了 a.patch。\n引句:「這句話在任何材料裡都找不到來源」。\n")
    rc, out, so, se = _fx2_seat(t, rep_q, dp, "--ledger", str(led))
    rows = [_j.loads(x) for x in led.read_text(encoding="utf-8").splitlines() if x.strip()] if led.exists() else []
    check("S4 帶 --ledger、引句錨不進材料 → 越界紀錄的 seat 是 正確性-sonnet", rc == 0 and len(rows) == 1 and rows[0]["seat"] == "正確性-sonnet",
          f"{rc} {rows} {se}")
    # 頂層 auditor 加 seats:seats 優先
    D3 = {"round": "r2", "auditor": "claude", "materials": ["c.patch"], "seats": [{"seat": "正確性-sonnet", "materials": ["a.patch"]}]}
    t3, dp3 = _fx2_seat_dir(D3, {"c.patch": "丙\n", "a.patch": "甲\n"})
    rc, out, so, se = _fx2_seat(t3, _fx2_report(t3, "r2-x.md"), dp3, "--seat", "正確性-sonnet")
    check("S4 頂層 auditor 加 seats、帶 --seat 正確性-sonnet → 用 a.patch、seat_used 正確性-sonnet",
          rc == 0 and out and out["resolved"] == ["a.patch"] and out["seat_used"] == "正確性-sonnet", f"{rc} {so} {se}")
    rc, out, so, se = _fx2_seat(t3, _fx2_report(t3, "r2-正確性-sonnet.md"), dp3)
    check("S4 同上不帶 --seat、報告 r2-正確性-sonnet.md → 用 c.patch 與 a.patch 的聯集、seat_used 正確性-sonnet",
          rc == 0 and out and sorted(out["resolved"]) == ["a.patch", "c.patch"] and out["seat_used"] == "正確性-sonnet", f"{rc} {so} {se}")
    rc, out, so, se = _fx2_seat(t3, _fx2_report(t3, "r2-x.md"), dp3)
    check("S4 同上不帶 --seat、報告 r2-x.md → 用 c.patch、seat_used null", rc == 0 and out and out["resolved"] == ["c.patch"] and out["seat_used"] is None,
          f"{rc} {so} {se}")
    # 三欄各算一次
    D6 = {"round": "r2", "seats": [{"seat": "正確性", "auditor": "正確性r2-sonnet", "materials": ["a.patch"]}, {"seat": "資安", "materials": ["c.patch"]}]}
    t6, dp6 = _fx2_seat_dir(D6, {"c.patch": "丙\n", "a.patch": "甲\n"})
    rc, out, so, se = _fx2_seat(t6, _fx2_report(t6, "r2-正確性r2-sonnet.md"), dp6)
    check("S4 auditor 欄對上報告檔名 → 挑到這席、輸出的 seat 是 正確性r2-sonnet", rc == 0 and out and out["seat"] == "正確性r2-sonnet"
          and out["resolved"] == ["a.patch"], f"{rc} {so} {se}")
    D6b = {"round": "r2", "seats": [{"id": "x9", "materials": ["a.patch"]}, {"seat": "資安", "materials": ["c.patch"]}]}
    t6b, dp6b = _fx2_seat_dir(D6b, {"c.patch": "丙\n", "a.patch": "甲\n"})
    rc, out, so, se = _fx2_seat(t6b, _fx2_report(t6b, "r2-x9.md"), dp6b)
    check("S4 id 欄對上報告檔名 → 挑到這席", rc == 0 and out and out["seat_used"] == "x9" and out["resolved"] == ["a.patch"], f"{rc} {so} {se}")
    # 頂層陣列、扁平派工單、那席沒材料退回最外層
    for label, disp, want, used in (("頂層陣列", [{"seat": "x", "materials": ["a.patch"]}], ["a.patch"], "x"),
                                    ("扁平派工單", {"seat": "x", "materials": ["a.patch"]}, ["a.patch"], "x"),
                                    ("那席沒列材料", {"materials": ["c.patch"], "seats": [{"seat": "x"}, {"seat": "y", "materials": ["a.patch"]}]},
                                     ["c.patch"], "x")):
        tt, dd = _fx2_seat_dir(disp, {"c.patch": "丙\n", "a.patch": "甲\n"})
        rc, out, so, se = _fx2_seat(tt, _fx2_report(tt, "r2-zz.md"), dd, "--seat", "x")
        check(f"S4 {label}、帶 --seat x → 用 {want[0]}、seat_used x", rc == 0 and out and out["resolved"] == want and out["seat_used"] == used,
              f"{rc} {so} {se}")
    # 材料路徑:先目前目錄,再派工單目錄
    repo = Path(GRAPHCTL).resolve().parents[1]
    tr, dr = _fx2_seat_dir({"seat": "x", "materials": ["scripts/lumos"]})
    rc, out, so, se = _fx2_seat(repo, _fx2_report(tr, "r2-zz.md", "看了 scripts/lumos\n"), dr)
    check("S4 材料寫 scripts/lumos、從 repo 根跑 → 照目前目錄讀到、resolved 列 scripts/lumos", rc == 0 and out and out["resolved"] == ["scripts/lumos"]
          and out["unreadable"] == [], f"{rc} {so[:300]} {se}")
    ta, da = _fx2_seat_dir({"seat": "x", "materials": ["a.patch"]}, {"d/a.patch": "甲\n"})
    elsewhere = Path(tempfile.mkdtemp(prefix="gctl-fx2else-"))
    rc, out, so, se = _fx2_seat(elsewhere, _fx2_report(ta, "r2-zz.md"), da)
    check("S4 材料 a.patch 只在派工單目錄、從別的目錄跑 → 照派工單目錄讀到", rc == 0 and out and out["resolved"] == [str(da.parent / "a.patch")]
          and out["unreadable"] == [], f"{rc} {so} {se}")
    # roster 共用形狀:頂層 auditor 加 seats → 數 seats 裡的席
    vault, rrepo, spec, rec, disp = _mk_roster_fixture()
    L = "rl-fx2"
    rec(L, "r1", "sonnet"); rec(L, "r1", "opus")
    disp(L, "r1-dispatch.json", {"round": "r1", "auditor": "claude", "seats": [{"auditor": "sonnet"}, {"auditor": "opus"}]})
    r = run(vault, "loop", "status", L, "--disposal", "--spec", str(spec), "--repo", str(rrepo), "--roster")
    check("S4 loop status --roster 讀頂層 auditor 加 seats → 實派 2 席", "實派 2 席" in r.stdout, r.stdout[:600])


def t_seat_check_seats_unmatched_rc2():
    """[實驗回饋小修第二批 S5] 有席列了材料、報告檔名對不上任何一席(含只是某席名的後綴)也沒給 --seat,或 --seat/報告檔名對上零席或不只一席,
    或 seats 不是陣列、最外層或挑到那席的材料格式不對 → rc2 並列出消毒過的席名;沒有任何一席列材料 → 照舊 vacuous rc0。
    預期值照計劃〈預期值表〉S5 各列;守的錯:後綴比對挑錯席、重複席名挑第一個、挑不到時默默 vacuous 看起來像通過。"""
    mats = {"a.patch": "甲\n", "c.patch": "丙\n"}
    for label, disp, rep, args, want_in in (
            ("報告只是某席名的後綴", {"round": "r2", "seats": [{"seat": "sonnet", "materials": ["a.patch"]}]}, "r2-正確性-sonnet.md", (), "sonnet"),
            ("兩席都叫 資安-sonnet", {"round": "r2", "seats": [{"seat": "資安-sonnet", "materials": ["a.patch"]},
                                                          {"seat": "資安-sonnet", "materials": ["c.patch"]}]}, "r2-資安-sonnet.md", (), "資安-sonnet"),
            ("--seat y 對上零席", {"round": "r2", "seats": [{"seat": "x", "materials": ["a.patch"]}]}, "r2-x.md", ("--seat", "y"), "y"),
            ("--seat x 對上兩席", {"round": "r2", "seats": [{"seat": "x", "materials": ["a.patch"]}, {"seat": "x", "materials": ["c.patch"]}]},
             "r2-zz.md", ("--seat", "x"), "x"),
            ("頂層陣列沒帶 --seat", [{"seat": "x", "materials": ["a.patch"]}], "r2-x.md", (), "--seat"),
            ("seats 是物件", {"round": "r2", "seats": {"x": 1}}, "r2-x.md", (), "seats"),
            ("挑到的席 materials: [3]", {"round": "r2", "seats": [{"seat": "x", "materials": [3]}]}, "r2-zz.md", ("--seat", "x"), "materials[0]"),
            ("最外層 materials: false", {"round": "r2", "materials": False}, "r2-zz.md", (), "materials")):
        t, dp = _fx2_seat_dir(disp, mats)
        rc, _out, so, se = _fx2_seat(t, _fx2_report(t, rep), dp, *args)
        check(f"S5 {label} → rc2(訊息含 {want_in})", rc == 2 and want_in in se and not so.strip(), f"{rc} {so[:200]} {se[-300:]}")
    t, dp = _fx2_seat_dir({"round": "r2", "seats": [{"seat": "a\n\x1b[31m", "materials": ["a.patch"]}]}, mats)
    rc, _out, so, se = _fx2_seat(t, _fx2_report(t, "r2-zz.md"), dp)
    check("S5 席名含換行與跳脫碼、報告對不上 → rc2,訊息裡的席名已消毒(不含原始控制字元)",
          rc == 2 and "\x1b" not in se and "a\n" not in se and "--seat" in se and "\\u001b" in se, repr(se[-300:]))
    for label, disp in (("最外層 materials: null、沒有 seats", {"materials": None}),
                        ("seats 元素是字串、最外層沒材料", {"round": "r2", "seats": ["單reviewer-sonnet"]}),
                        ("頂層是空陣列", [])):
        t, dp = _fx2_seat_dir(disp, mats)
        rc, out, so, se = _fx2_seat(t, _fx2_report(t, "r2-zz.md"), dp)
        check(f"S5 {label} → vacuous、rc0", rc == 0 and out and out["vacuous"] is True, f"{rc} {so} {se}")


_FX2_SIV_MATS = ['scripts/lumos', 'scripts/test_lumos.py', 'governance/review-reports/code-seat-input-validation/r1-source.patch', 'governance/review-reports/code-seat-input-validation/r1-graph.patch', 'governance/review-reports/code-seat-input-validation/r1-snapshot.patch', 'governance/review-reports/code-seat-input-validation/r1-graph-lens.txt', 'governance/review-reports/code-seat-input-validation/r1-test-layers.txt', 'governance/review-reports/code-seat-input-validation/r1-pitfalls.json']
# 卷證 governance/review-reports/code-seat-input-validation/ 第一輪的三份派工單(內容照抄,只把 seats 裡每席的欄位縮成用得到的幾個)
_FX2_SIV_FLAT = [{"base_commit": "fd255ce01f23460a622b17312dbdf5448d9cbf67", "materials": _FX2_SIV_MATS, "seat": "architecture"},
                 {"base_commit": "fd255ce01f23460a622b17312dbdf5448d9cbf67", "materials": _FX2_SIV_MATS, "seat": "correctness"}]
_FX2_SIV_MAIN = {"round": "r1", "tier": "standard", "base_commit": "fd255ce01f23460a622b17312dbdf5448d9cbf67", "materials": _FX2_SIV_MATS,
                 "seats": [{"key": "correctness", "auditor": "通才-codex", "report": "r1-correctness.md", "materials": _FX2_SIV_MATS},
                           {"key": "architecture", "auditor": "架構對齊-codex", "report": "r1-architecture.md", "materials": _FX2_SIV_MATS}]}


def t_roster_flat_without_auditor_skipped():
    """[實驗回饋小修第二批 代碼審 r1 C1/E1/G1] loop status --roster 對沒有 auditor、也沒有 seats 陣列的扁平派工單照舊印「格式不對,跳過不算」,
    不算成無名席(主線 a6074273 的行為);頂層有 auditor 而 seats 是空陣列算 0 席。預期值:卷證 code-seat-input-validation 第一輪在主線上
    印「實派 2 席(同門[codex] 2/外家 0/unknown 0)」與兩行跳過(代碼審邊界席實測)。守的錯:扁平派工單變成幽靈席灌高實派數、蓋掉應派不足。"""
    import json as _j
    m = _load_lumos_inproc()
    vault, repo, spec, rec, disp = _mk_roster_fixture()
    L = "code-fx2-siv"
    with open(vault.parent / ".canary-log.jsonl", "a", encoding="utf-8") as f:   # 那個迴圈的編排者是 codex(帳上記 orchestrator)
        for a in ("通才-codex", "架構對齊-codex"):
            f.write(_j.dumps({"ts": "2026-08-18T10:00:00+08:00", "kind": "none", "loop": L, "round": "r1", "severity": "minor", "auditor": a,
                              "tier": "standard", "note": "r1", "orchestrator": "codex"}, ensure_ascii=False) + "\n")
    disp(L, "r1-dispatch.json", _FX2_SIV_MAIN)
    disp(L, "r1-dispatch-architecture.json", _FX2_SIV_FLAT[0])
    disp(L, "r1-dispatch-correctness.json", _FX2_SIV_FLAT[1])
    r = run(vault, "loop", "status", L, "--disposal", "--spec", str(spec), "--repo", str(repo), "--roster")
    check("G1 真實派工單內容:實派 2 席、unknown 0(跟主線一樣)", "r1: 實派 2 席(同門[codex] 2/外家 0/unknown 0)" in r.stdout, r.stdout[:900])
    check("G1 兩份扁平無 auditor 的派工單印跳過", r.stdout.count("跳過不算") == 2 and "r1-dispatch-architecture.json" in r.stdout, r.stdout[:900])
    check("G1 不印看不出 None 是哪一家", "None" not in r.stdout, r.stdout[:900])
    d = Path(tempfile.mkdtemp(prefix="gctl-fx2roster-"))
    (d / "r1-dispatch-note.json").write_text(_j.dumps({"round": "r1", "note": "x"}), encoding="utf-8")
    (d / "r1-dispatch-s1.json").write_text(_j.dumps({"auditor": "a-sonnet"}), encoding="utf-8")
    got = m._roster_dispatch_entries(d, "r1")
    check("G1 {round, note} 附註檔跳過、扁平帶 auditor 照算一席", got == (["a-sonnet"], 1), got)
    d2 = Path(tempfile.mkdtemp(prefix="gctl-fx2roster-"))
    (d2 / "r1-dispatch.json").write_text(_j.dumps({"round": "r1", "auditor": "claude", "seats": []}), encoding="utf-8")
    got = m._roster_dispatch_entries(d2, "r1")
    check("G2 頂層有 auditor、seats 是空陣列 → 照主線整份算一席", got == (["claude"], 0), got)
    # 代碼審 r3 E4:roster 印席名的幾行(看不出哪一家、沒帶模型尾碼、命名歧義、兼任)先 _kill_esc
    L2 = "code-fx2-esc"
    rec(L2, "r1", "lens1-sonnet")
    disp(L2, "r1-dispatch.json", {"round": "r1", "seats": [{"auditor": "mystery\x1b[31m"}, {"auditor": "veto\x1b[2Jgemini"}, {"auditor": "veto\x1b[2Jgemini"},
                                                           {"auditor": "codex-claude\x1b[1m"}]})
    r2 = run(vault, "loop", "status", L2, "--disposal", "--spec", str(spec), "--repo", str(repo), "--roster")
    rl = r2.stdout.splitlines()
    for key in ("看不出", "沒帶模型尾碼", "真兼任", "命名歧義"):
        ln = next((x for x in rl if "[roster]" in x and key in x), None)
        check(f"E4 roster「{key}」那行:有印、沒有原始 ESC、席名印成 \\u001b", ln is not None and "\x1b" not in ln and "\\u001b" in ln, repr(r2.stdout[:900]))
    # 代碼審 r4 S1:派工快照檔名、編排者欄位帶 ESC → 印前 _kill_esc
    L3 = "code-fx2-esc2"
    with open(vault.parent / ".canary-log.jsonl", "a", encoding="utf-8") as f:
        f.write(_j.dumps({"ts": "2026-08-18T10:00:00+08:00", "kind": "none", "loop": L3, "round": "r1", "severity": "minor", "auditor": "lens1-sonnet",
                          "tier": "standard", "note": "r1", "orchestrator": "co\x1b[31mdex"}, ensure_ascii=False) + "\n")
    disp(L3, "r1-dispatch.json", {"round": "r1", "seats": [{"auditor": "lens1-sonnet"}]})
    disp(L3, "r1-dispatch-\x1b[2J.json", {"round": "r1", "note": "x"})
    (repo / "governance" / "review-reports" / L3 / "r1-dispatch-\x1b[3J.json").write_text("{壞掉", encoding="utf-8")   # 壞 JSON 那條提醒路
    r3 = run(vault, "loop", "status", L3, "--disposal", "--spec", str(spec), "--repo", str(repo), "--roster")
    rl3 = r3.stdout.splitlines()
    for tag in ("[2J", "[3J"):
        ln = next((x for x in rl3 if "[roster]" in x and "跳過不算" in x and tag in x), None)
        check(f"S1 roster「跳過不算」那行(派工快照檔名帶 ESC{tag}):有印、沒有原始 ESC、印成 \\u001b", ln is not None and "\x1b" not in ln and "\\u001b" in ln,
              repr(r3.stdout[:700]))
    # 編排者欄位只認白名單(LOOP_ORCHESTRATORS),帶 ESC 的值根本不會被讀成編排者:那一行的 _kill_esc 是多一層保險,這裡釘住前提
    ln = next((x for x in rl3 if "[roster]" in x and "編排者" in x), None)
    check("S1 編排者欄位帶 ESC → 不被認成編排者(白名單)、那行沒有原始 ESC", ln is not None and "帳面沒記" in ln and "\x1b" not in ln, repr(r3.stdout[:700]))
    t9, dp9 = _fx2_seat_dir({"round": "r2", "auditor": "orch", "seats": {"x": 1}}, {})
    rc9, _o9, so9, se9 = _fx2_seat(t9, _fx2_report(t9, "r2-orch.md"), dp9)
    check("C1 同一份 {auditor, seats: 物件} 給 seat-check → rc2(seats 不是陣列,不論頂層有沒有 auditor)", rc9 == 2 and "seats" in se9, f"{rc9} {se9[-200:]}")
    for seats in (None, {"x": 1}, "s"):
        d3 = Path(tempfile.mkdtemp(prefix="gctl-fx2roster-"))
        (d3 / "r1-dispatch.json").write_text(_j.dumps({"round": "r1", "auditor": "claude", "seats": seats}), encoding="utf-8")
        got = m._roster_dispatch_entries(d3, "r1")
        check(f"G2 頂層有 auditor、seats 是 {seats!r} → 照主線整份算一席", got == (["claude"], 0), got)
    d4 = Path(tempfile.mkdtemp(prefix="gctl-fx2roster-"))
    (d4 / "r1-dispatch.json").write_text("[" * 200000 + "]" * 200000, encoding="utf-8")
    import io as _io
    from contextlib import redirect_stdout
    buf = _io.StringIO()
    with redirect_stdout(buf):
        try:
            got = m._roster_dispatch_entries(d4, "r1")
        except RecursionError as e:
            got = e
    check("E2 20 萬層巢狀的派工快照 → 印提醒、跳過不算(不崩)", got == ([], 1) and "跳過不算" in buf.getvalue(), (got, buf.getvalue()[-200:]))


def t_seat_check_pick_error_only():
    """[實驗回饋小修第二批 代碼審 r1 G4/A1] 挑不到席用專屬例外,別處冒出的 LookupError(KeyError 等)不會被當成「挑不到席」吞掉。
    守的錯:接內建 LookupError 會把程式錯誤包裝成使用者輸入錯誤。"""
    import io as _io
    from contextlib import redirect_stderr, redirect_stdout
    m = _load_lumos_inproc()
    t, dp = _fx2_seat_dir({"round": "r2", "seats": [{"seat": "x", "materials": ["a.patch"]}]}, {"a.patch": "甲\n"})
    rep = _fx2_report(t, "r2-x.md")
    orig = m._seat_check_materials

    def boom(*_a, **_k):
        raise KeyError("程式錯誤")
    m._seat_check_materials = boom
    raised = None
    try:
        with redirect_stderr(_io.StringIO()) as err, redirect_stdout(_io.StringIO()):
            try:
                m.cmd_seat_check(str(rep), str(dp), as_json=True)
            except KeyError as e:
                raised = e
    finally:
        m._seat_check_materials = orig
    check("G4 輔助函式丟 KeyError → 往外冒,不印成「挑不到要對的那一席」", raised is not None and "挑不到" not in err.getvalue(), err.getvalue())
    rc, _o, so, se = _fx2_seat(t, rep, dp, "--seat", "zz")
    check("★對照★ 真的挑不到照舊 rc2、說挑不到", rc == 2 and "挑不到" in se, se[-200:])


def t_seat_check_lone_surrogate():
    """[實驗回饋小修第二批 代碼審 r1 E2、r2、r3 I1/G1/E1/S1/G2/C2/C3] seat-check 的外來字串(席名、lens、round、材料路徑、引句、例外訊息)不論是字串、
    陣列或物件,都在三個寫出點統一編碼:--json 與 --ledger 用既有的 _json_text_escaped(中文照原樣;孤立代理字元、U+2028、控制字元都成 \\uXXXX,讀回來不失真),
    文字輸出(含 stderr 擋下訊息)在 print 那一刻整行 _kill_esc。材料路徑照收(維持 Projects/異常派工單回報輸入錯誤_計劃)。
    守的錯:逐欄位跳脫每輪被新欄位或新型別打穿(陣列裡的孤立代理字元照崩、U+2028 讓帳檔一筆拆成兩行、原始 ESC 進終端)。"""
    import json as _j

    def sc(cwd, rep, dp, *args, as_json=False):
        r = subprocess.run([sys.executable, GRAPHCTL, "seat-check", str(rep), "--dispatch", str(dp), *args] + (["--json"] if as_json else []),
                           cwd=str(cwd), capture_output=True, timeout=60)
        return r.returncode, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")

    def ledger_rows(led):
        text = led.read_bytes().decode("utf-8") if led.exists() else ""
        rows = []
        for ln in text.splitlines():
            try:
                rows.append(_j.loads(ln))
            except ValueError:
                rows.append(None)
        return text, rows
    oos = "看了 a.patch。\n引句:「這句話在任何材料裡都找不到來源」。\n"
    # ① 字串欄位含孤立代理字元、帶 --seat、真的寫越界帳
    D = {"round": "\udc80r", "seats": [{"seat": "\udc80s", "lens": "\udc80L", "materials": ["a.patch"]}]}
    t, dp = _fx2_seat_dir(_j.dumps(D), {"a.patch": "甲材料的內容。\n"})
    led = t / "oos1.jsonl"
    rep = _fx2_report(t, "r2-zz.md", oos)
    rc, so, se = sc(t, rep, dp, "--seat", "\udc80s", "--ledger", str(led), as_json=True)
    out = _j.loads(so) if rc == 0 else {}
    check("G1 字串欄位含孤立代理字元(--json、--ledger)→ rc0、沒有 traceback、JSON 讀回來是原字串", rc == 0 and "Traceback" not in se
          and out.get("seat") == "\udc80s" and out.get("lens") == "\udc80L" and out.get("round") == "\udc80r", f"{rc} {se[-200:]} {so[-200:]}")
    check("A1 --json 中文照原樣(不用 ensure_ascii)、孤立代理字元跳脫成 \\udc80、單行", "這句話在任何材料裡都找不到來源" in so and "\\udc80s" in so
          and so.strip().count("\n") == 0, so[-300:])
    rc, so, se = sc(t, rep, dp, "--seat", "\udc80s", "--ledger", str(led))
    check("G1 同上文字輸出 → rc0、席名印跳脫後的 \\udc80s", rc == 0 and "Traceback" not in se and "\\udc80s" in so, f"{rc} {se[-200:]}")
    text, rows = ledger_rows(led)
    check("G1 帳檔兩筆、每行合法 JSON、讀回來 seat 與 round 是原字串", len(rows) == 2 and all(r and r["seat"] == "\udc80s" and r["round"] == "\udc80r"
          for r in rows) and "這句話在任何材料裡都找不到來源" in text and "\\udc80s" in text, text[:300])
    # ② round、seat 是陣列、lens 是物件,值裡有孤立代理字元與 U+2028(扁平派工單、最外層材料)
    D2 = {"round": ["\udc80r", "a\u2028b"], "seat": ["\udc80s"], "lens": {"k": "\udc80L\u2028\x1b\x85"}, "materials": ["a.patch"]}
    t2, dp2 = _fx2_seat_dir(_j.dumps(D2), {"a.patch": "甲材料的內容。\n"})
    led2 = t2 / "oos2.jsonl"
    rep2 = _fx2_report(t2, "r2-zz.md", oos)
    rc, so, se = sc(t2, rep2, dp2, "--ledger", str(led2), as_json=True)
    out = _j.loads(so) if rc == 0 else {}
    check("G1 陣列與物件裡的孤立代理字元、U+2028(--json)→ rc0、讀回來不失真", rc == 0 and "Traceback" not in se and out.get("round") == ["\udc80r", "a\u2028b"]
          and out.get("lens") == {"k": "\udc80L\u2028\x1b\x85"} and out.get("seat") == ["\udc80s"], f"{rc} {se[-200:]} {so[-200:]}")
    check("A1 巢狀值裡的 U+2028、ESC、U+0085 在 --json 原文裡都是跳脫後的樣子、中文照原樣", "\u2028" not in so and "\x1b" not in so and "\x85" not in so
          and "\\u2028" in so and "這句話在任何材料裡都找不到來源" in so, repr(so[-300:]))
    text, rows = ledger_rows(led2)
    check("G1 同上帳檔:splitlines 讀也是一行一筆(U+2028 不拆行)、每行合法 JSON、讀回來不失真、中文照原樣", len(rows) == 1 and rows[0]
          and rows[0]["round"] == ["\udc80r", "a\u2028b"] and rows[0]["seat"] == ["\udc80s"] and "這句話在任何材料裡都找不到來源" in text, text[:300])
    rc, so, se = sc(t2, rep2, dp2)
    check("G1 同上文字輸出 → rc0、沒有 traceback", rc == 0 and "Traceback" not in se, f"{rc} {se[-200:]}")
    # ③ vacuous:沒列材料、seat 是含孤立代理字元的陣列
    t3, dp3 = _fx2_seat_dir(_j.dumps({"seat": ["\udc80s"], "round": "r2\u2028中"}), {})
    rc, so, se = sc(t3, _fx2_report(t3, "r2-zz.md"), dp3, as_json=True)
    check("G1 vacuous 的 --json(seat 陣列含孤立代理字元)→ rc0、單行、讀回來不失真、中文照原樣", rc == 0 and "Traceback" not in se
          and _j.loads(so).get("seat") == ["\udc80s"] and so.strip().count("\n") == 0 and "中" in so, f"{rc} {se[-200:]} {so[-200:]}")
    # ④ 文字輸出每一行各自有外來字串:原始 ESC 都不能出現
    E = "\x1b[31m"
    t4, dp4 = _fx2_seat_dir(_j.dumps({"round": "r2", "seats": [{"seat": "s" + E, "materials": ["m" + E + ".patch", "gone" + E + ".patch"]}]}),
                            {"m" + E + ".patch": "甲材料的內容。\n"})
    rep4 = _fx2_report(t4, "r2-" + E + ".md", "看了 gone" + E + ".patch。\n引句:「這句" + E + "話在任何材料裡都找不到」。\n")
    led4 = t4 / "oos4.jsonl"
    rc, so, se = sc(t4, rep4, dp4, "--seat", "s" + E, "--ledger", str(led4))
    lines = so.splitlines()
    for key, label in (("seat-check ", "摘要行(報告檔名、席名)"), ("unreported:", "unreported 行(材料路徑)"), ("讀不到的材料", "讀不到的材料那行")):
        ln = next((x for x in lines if key in x), None)
        check(f"G1 文字輸出的{label}:沒有原始 ESC、印成 \\u001b", ln is not None and "\x1b" not in ln and "\\u001b" in ln, repr(so[-500:]))
    # 引句那行:材料都讀得到時才判出界
    t5, dp5 = _fx2_seat_dir(_j.dumps({"round": "r2", "seats": [{"seat": "x", "materials": ["a.patch"]}]}), {"a.patch": "甲材料的內容。\n"})
    led5 = t5 / "oos5.jsonl"
    rep5 = _fx2_report(t5, "r2-x.md", "看了 a.patch。\n引句:「這句" + E + "話在任何材料裡都找不到」。\n")
    rc, so, se = sc(t5, rep5, dp5, "--ledger", str(led5))
    ln = next((x for x in so.splitlines() if "out_of_scope:" in x), None)
    check("G1 文字輸出的 out_of_scope 行(引句):沒有原始 ESC", ln is not None and "\x1b" not in ln and "\\u001b" in ln, repr(so[-400:]))
    rc, so, se = sc(t5, rep5, dp5, "--ledger", str(led5), as_json=True)
    text, rows = ledger_rows(led5)
    check("G1 引句帶 ESC:--json 與帳檔都沒有原始 ESC、讀回來不失真", "\x1b" not in so and "\x1b" not in text and rows and all(r and E in r["quote"] for r in rows),
          repr(text[:300]))
    rc, so, se = sc(t4, rep4, dp4, "--seat", "s" + E, as_json=True)
    out = _j.loads(so) if rc == 0 else {}
    check("G1 resolved 路徑帶 ESC(--json)→ 沒有原始 ESC、讀回來是原路徑", rc == 0 and "\x1b" not in so and out.get("resolved") == ["m" + E + ".patch"], repr(so[-300:]))
    # ⑤ stderr 擋下訊息:挑不到席、讀不到(例外字串)、寫帳失敗
    t6, dp6 = _fx2_seat_dir(_j.dumps({"round": "r2", "seats": [{"seat": "s" + E, "materials": ["a.patch"]}]}), {"a.patch": "甲\n"})
    rc, so, se = sc(t6, _fx2_report(t6, "r2-zz.md"), dp6)
    check("G1 挑不到席的擋下訊息(席名含 ESC)→ rc2、沒有原始 ESC", rc == 2 and "\x1b" not in se and "\\u001b" in se, repr(se[-300:]))
    t7, dp7 = _fx2_seat_dir(_j.dumps({"round": "r2", "seats": [{"seat": "s" + E, "materials": [3]}]}), {})
    rc, so, se = sc(t7, _fx2_report(t7, "r2-a.md"), dp7, "--seat", "s" + E)
    check("G1 讀不到的擋下訊息(例外字串帶席名含 ESC)→ rc2、沒有原始 ESC", rc == 2 and "\x1b" not in se and "\\u001b" in se, repr(se[-300:]))
    rc, so, se = sc(t5, rep5, dp5, "--ledger", str(t5 / ("no" + E + "dir") / "x.jsonl"))
    check("G1 寫帳失敗的擋下訊息(帳檔路徑含 ESC)→ rc2、沒有原始 ESC", rc == 2 and "\x1b" not in se, repr(se[-300:]))
    # OSError 的字串自己會用 repr 印路徑(ESC 已成 \x1b),分不出寫出點有沒有編碼;換一個訊息本身帶 ESC 的寫入錯誤(替身 open,只換寫帳那一次)
    import io as _io
    from contextlib import redirect_stderr, redirect_stdout
    m = _load_lumos_inproc()

    def bad_open(*_a, **_k):
        raise OSError("磁碟" + E + "滿了")
    m.open = bad_open
    here = _os_mod.getcwd()
    _os_mod.chdir(str(t5))      # 材料 a.patch 照目前目錄解(跟上面的 CLI 一樣在 t5 跑),才會判出界、走到寫帳
    try:
        with redirect_stderr(_io.StringIO()) as err, redirect_stdout(_io.StringIO()):
            rc = m.cmd_seat_check(str(rep5), str(dp5), ledger=str(t5 / "x.jsonl"))
    finally:
        _os_mod.chdir(here)
        del m.open
    check("G1 寫帳失敗的擋下訊息(例外訊息本身帶 ESC)→ rc2、沒有原始 ESC、印成 \\u001b", rc == 2 and "\x1b" not in err.getvalue()
          and "\\u001b" in err.getvalue(), repr(err.getvalue()[-300:]))
    # A2:文字出口帶 hidden、wide(同 _secinv_show、_lens_visible):零寬、看不見的填充字、超出 BMP 的格式字元都印成看得見的跳脫
    for ch, want in (("\u200b", "\\u200b"), ("\u3164", "\\u3164"), ("\U000e0041", "\\U000e0041")):
        th, dh = _fx2_seat_dir(_j.dumps({"round": "r2", "seats": [{"seat": "s" + ch, "materials": ["a.patch"]}]}), {"a.patch": "甲\n"})
        rc, so, se = sc(th, _fx2_report(th, "r2-zz.md"), dh, "--seat", "s" + ch)
        check(f"A2 席名含 {want}(文字輸出)→ 看得到 {want}、沒有原字元", rc == 0 and want in so and ch not in so, repr(so[-200:]))
    # E1:材料是 FIFO(或裝置檔)→ 當成讀不到、不卡住
    tf, df = _fx2_seat_dir(_j.dumps({"round": "r2", "seats": [{"seat": "x", "materials": ["pipe.patch"]}]}), {})
    _os_mod.mkfifo(str(tf / "pipe.patch"))
    try:
        rc, so, se = sc(tf, _fx2_report(tf, "r2-x.md"), df, as_json=True)
        out = _j.loads(so) if rc == 0 else {}
        ok = rc == 0 and out.get("unreadable") == ["pipe.patch"]
    except subprocess.TimeoutExpired:
        ok, so = False, "卡住逾時"
    check("E1 材料是 FIFO → 當成讀不到(unreadable)、不卡住", ok, so[-300:])
    # ⑥ 材料路徑含孤立代理字元照收
    for disp in ({"round": "r2", "seats": [{"seat": "a", "materials": ["\udc80x"]}]}, {"materials": ["\udc80x"]}):
        tt, dd = _fx2_seat_dir(_j.dumps(disp), {})
        rc, so, se = sc(tt, _fx2_report(tt, "r2-a.md"), dd, as_json=True)
        out = _j.loads(so) if rc == 0 else {}
        check(f"G1 材料 \\udc80x 照收({'每席' if 'seats' in disp else '最外層'},--json)→ rc0、讀回來是原路徑", rc == 0 and "Traceback" not in se
              and out.get("unreported") == ["\udc80x"] and out.get("unreadable") == ["\udc80x"], f"{rc} {so[-200:]} {se[-200:]}")
        rc, so, se = sc(tt, _fx2_report(tt, "r2-a.md"), dd)
        check(f"G1 同上文字輸出 → rc0、印跳脫後的 \\udc80x", rc == 0 and "Traceback" not in se and "\\udc80x" in so, f"{rc} {se[-200:]}")
    for as_json in (True, False):
        rc, so, se = sc(t, t / "d" / "r2-\udc80.md", dp, as_json=as_json)
        check(f"G1 報告檔名含孤立代理字元(json={as_json})→ 讀不到 rc2、沒有 traceback", rc == 2 and "Traceback" not in se, f"{rc} {se[-300:]}")


def t_seat_check_deep_json():
    """[實驗回饋小修第二批 代碼審 r2 E2] 派工單是 20 萬層巢狀的 JSON → rc2「擋下:…讀不到」、沒有 traceback(RecursionError 併進壞損 JSON 的處置)。"""
    t, dp = _fx2_seat_dir("[" * 200000 + "]" * 200000, {})
    rc, _o, so, se = _fx2_seat(t, _fx2_report(t, "r2-a.md"), dp)
    check("E2 20 萬層巢狀派工單 → rc2、擋下、沒有 traceback", rc == 2 and "擋下" in se and "Traceback" not in se and not so.strip(), f"{rc} {se[-200:]}")


def t_seat_check_unreadable_materials_no_oos():
    """[實驗回饋小修第二批 S9] 有任何一份材料讀不到 → 不判出界(引句可能出自讀不到的那份)、JSON 輸出 out_of_scope_skipped 與 unreadable、
    文字輸出說明哪幾份讀不到,帶 --ledger 也不寫越界紀錄。預期值照計劃〈預期值表〉S9 兩列;守的錯:讀不到的材料被算成出界寫進越界帳。"""
    rep_text = "審了 a.patch 與 zz.patch。\n引句:「這句話只出現在讀不到的那份材料裡」。\n"
    t, dp = _fx2_seat_dir({"round": "r2", "seats": [{"seat": "x", "materials": ["zz.patch"]}]})
    led = t / "oos.jsonl"
    rep = _fx2_report(t, "r2-x.md", rep_text)
    rc, out, so, se = _fx2_seat(t, rep, dp, "--ledger", str(led))
    check("S9 選到的席材料 zz.patch 兩個目錄都不存在 → out_of_scope 空、out_of_scope_skipped true、unreadable 含 zz.patch",
          rc == 0 and out and out["out_of_scope"] == [] and out["out_of_scope_skipped"] is True and out["unreadable"] == ["zz.patch"], f"{rc} {so} {se}")
    check("S9 帶 --ledger 也沒寫越界帳", not led.exists(), led.read_text(encoding="utf-8") if led.exists() else "")
    rc, _o, so, se = _fx2_seat(t, rep, dp, "--ledger", str(led), as_json=False)
    check("S9 文字輸出說明 zz.patch 讀不到、不判出界", rc == 0 and "zz.patch" in so and "讀不到" in so and not led.exists(), so[-400:])
    t, dp = _fx2_seat_dir({"round": "r2", "seats": [{"seat": "x", "materials": ["a.patch", "zz.patch"]}]}, {"a.patch": "甲材料的內容。\n"})
    rc, out, so, se = _fx2_seat(t, _fx2_report(t, "r2-x.md", rep_text), dp)
    check("S9 a.patch 讀得到、zz.patch 讀不到、引句錨不進 a.patch → 不判出界、out_of_scope_skipped true",
          rc == 0 and out and out["out_of_scope"] == [] and out["out_of_scope_skipped"] is True and out["resolved"] == ["a.patch"], f"{rc} {so} {se}")
    t, dp = _fx2_seat_dir({"round": "r2", "seats": [{"seat": "x", "materials": ["a.patch"]}]}, {"a.patch": "甲材料的內容。\n"})
    rc, out, so, se = _fx2_seat(t, _fx2_report(t, "r2-x.md", rep_text), dp)
    check("對照:材料都讀得到時引句錨不進 → 照判出界、out_of_scope_skipped false",
          rc == 0 and out and len(out["out_of_scope"]) == 1 and out["out_of_scope_skipped"] is False, f"{rc} {so} {se}")


def t_s1_seat_check_preflight_order():
    """真 cmd_seat_check 在尾端壞項前不可讀第一份材料；用可觀測讀取取代 FIFO。"""
    print("t_s1_seat_check_preflight_order")
    import ast as _ast, json as _j, io as _io
    from contextlib import redirect_stderr, redirect_stdout
    from unittest.mock import patch
    v = mkvault()
    report, dispatch, material = (v.parent / n for n in ("report.md", "dispatch.json", "material.md"))
    report.write_text("引句:「這句是合法格式卻沒有對應材料的引文」。\n", encoding="utf-8")
    material.write_text("先讀材料會被現場觀測到。\n", encoding="utf-8")
    dispatch.write_text(_j.dumps({"materials": [str(material), {}]}), encoding="utf-8")
    tree = _ast.parse(Path(GRAPHCTL).read_text(encoding="utf-8"))
    fn = next(n for n in tree.body if isinstance(n, _ast.FunctionDef) and n.name == "cmd_seat_check")
    # 小修第二批抽出的派工單形狀、材料驗證、挑席輔助函式一起放進受限環境(壞項在它們裡面判)
    helpers = [n for n in tree.body if isinstance(n, (_ast.FunctionDef, _ast.ClassDef))
               and n.name in ("_dispatch_seat_elems", "_seat_check_materials", "_seat_check_names", "_seat_check_pick", "_SeatPickError",
                              "_seat_check_line")]
    original_read = Path.read_text
    for tail in ({}, "\ud800"):
        dispatch.write_text(_j.dumps({"materials": [str(material), tail]}), encoding="utf-8")
        check("現場直接取真入口且首項有效、尾項是錯形態或不可編碼字串",
              isinstance(fn, _ast.FunctionDef) and material.is_file()
              and _j.loads(dispatch.read_text())["materials"][1] == tail)
        for optimized in (0, 1):
            reads = []
            def observed_read(path, *args, observed_reads=reads, **kwargs):
                observed_reads.append(path)
                return original_read(path, *args, **kwargs)
            env = {"Path": Path, "sys": sys, "os": _os_mod, "_quote_norm": lambda text: text,
                   "_kill_esc": lambda text, *_a, **_k: str(text),   # 輸出跳脫用的消毒函式(這支只驗讀材料前就擋,不驗跳脫)
                   "_quote_rows": lambda *_, **__: [], "_QUOTE_WRITE_RULE": "legacy"}
            exec(compile(_ast.Module(body=[*helpers, fn], type_ignores=[]), GRAPHCTL, "exec", optimize=optimized), env)
            stderr, stdout = _io.StringIO(), _io.StringIO()
            with patch.object(Path, "read_text", observed_read), redirect_stderr(stderr), redirect_stdout(stdout):
                try:
                    rc = env["cmd_seat_check"](str(report), str(dispatch), as_json=True)
                except (TypeError, AttributeError, UnicodeEncodeError) as error:
                    rc = "uncaught " + type(error).__name__
            check(f"optimized={optimized} 確實讀到派工單後回 rc2", dispatch in reads and rc == 2, str(rc))
            check(f"optimized={optimized} 尾端壞項前未讀首項材料", material not in reads, str(reads))
            check(f"optimized={optimized} 索引診斷且無觀測輸出",
                  "materials[1]" in stderr.getvalue() and not stdout.getvalue(), stderr.getvalue()[-200:])


# ⛔ t_s2_snr_synthetic 已隨機制退場(2026-08-26 詳 Projects/建了沒人跑批次裁定_計劃;共用 fixture 保留)

def _hk_impact(repo, file, query, extra_env=None, top="8"):
    import subprocess, json as _j, os
    env = dict(os.environ)
    if extra_env:
        env.update(extra_env)
    r = subprocess.run([sys.executable, GRAPHCTL, "impact", "--file", file,
                        "--repo", str(repo), "--ranked", "--top", top,
                        "--stdin-payload", "--json"],
                       capture_output=True, text=True, env=env,
                       input=_j.dumps({"query": query, "prospective": {}}))
    return _j.loads(r.stdout.strip().splitlines()[-1])


def _hk_fixture(tmp_prefix="gctl-hk-"):
    """fixture repo:vault+code 檔;A 節點引 scripts/tool_x.sh(direct),B 節點 wikilink A(hop1)
    且 body 詞彙可被 query 命中(把 max_free 撐高→閾殺 direct)。回傳 (repo, vault)。"""
    import shutil
    repo = Path(tempfile.mkdtemp(prefix=tmp_prefix))
    (repo / "scripts").mkdir()
    (repo / "scripts" / "tool_x.sh").write_text("#!/bin/sh\n", encoding="utf-8")
    (repo / "scripts" / "tool_y.sh").write_text("#!/bin/sh\n", encoding="utf-8")
    vault = repo / "docs" / "hk-knowledge"
    for sub in ("Systems", "Verification", "Projects", "MOC", "Issues"):
        (vault / sub).mkdir(parents=True, exist_ok=True)
    (vault / "Systems" / "A直連.md").write_text(
        "---\ntype: system\nstatus: doing\ncreated: 2026-08-07\nupdated: 2026-08-07\n"
        "tags:\n  - type/system\nrelated:\n  - \"[[Systems/B鄰居]]\"\n"
        "summary: |-\n  KEY:x\n---\n# A直連\n管 `scripts/tool_x.sh` 的節點,詞彙刻意不含查詢字。\n",
        encoding="utf-8")
    (vault / "Systems" / "B鄰居.md").write_text(
        "---\ntype: system\nstatus: doing\ncreated: 2026-08-07\nupdated: 2026-08-07\n"
        "tags:\n  - type/system\nrelated:\n  - \"[[Systems/A直連]]\"\n"
        "summary: |-\n  KEY:x\n---\n# B鄰居\n"
        "zebra quartz 檢索 zebra quartz 詞彙 zebra quartz 高分 zebra quartz。\n"
        "quokka wombat quokka wombat quokka wombat(第二組特徵詞,供水位測試撐閾)。\n",
        encoding="utf-8")
    return repo, vault


def t_impact_direct_rescue():
    """[R1 直連保底席]①零 direct 觸發(rescued:true/pinned:false/meta.rescued)②knob=0 不觸發
    ③direct 存活不觸發 ④多 direct 全滅→觸發(r2 折入案例)+缺口/N 上限+tie-break。
    ★QGATE_MINLEN=0 為前瞻防護:現行預設 1(僅 shebang)下本測 query 不會被閘,旋鈕確保未來網格調高 MINLEN 時救援語意測試仍與閘正交(code-標註刷新後單審 minor 修正敘述)★。翻紅釘:拔 rescue 邏輯 → ①④翻紅;rescued 誤標 pinned → ①翻紅。"""
    print("t_impact_direct_rescue")
    repo, vault = _hk_fixture()
    q = "zebra quartz 檢索"
    # ① N=1:direct 被閾殺(L=0),B 鄰居 L 高撐閾 → rescue
    d = _hk_impact(repo, "scripts/tool_x.sh", q, {"LUMOS_IMPACT_QGATE_MINLEN": "0", "LUMOS_IMPACT_RESCUE_N": "1"})
    res = d["results"]
    resc = [x for x in res if x.get("rescued")]
    check("★零 direct 場景觸發保底:恰 1 筆 rescued★", len(resc) == 1, str(res)[:300])
    check("★rescued 為 direct 且 pinned:false(第三桶不污染固定席)★",
          resc and resc[0]["kind"] == "direct" and resc[0]["pinned"] is False, str(resc)[:200])
    check("★meta.rescued 計數鍵★", d["meta"].get("rescued") == 1, str(d["meta"]))
    # ② knob=0(A 臂)不觸發
    d0 = _hk_impact(repo, "scripts/tool_x.sh", q, {"LUMOS_IMPACT_QGATE_MINLEN": "0", "LUMOS_IMPACT_RESCUE_N": "0"})
    check("★knob=0 不觸發(A 臂=現行行為)★",
          not any(x.get("rescued") for x in d0["results"]), str(d0["results"])[:200])
    # ③ query 命中 direct 本身 → direct 存活 → 不觸發
    d3 = _hk_impact(repo, "scripts/tool_x.sh", "管 節點 詞彙", {"LUMOS_IMPACT_QGATE_MINLEN": "0", "LUMOS_IMPACT_RESCUE_N": "1"})
    free_direct = [x for x in d3["results"] if x["kind"] == "direct" and not x.get("rescued")]
    if free_direct:
        check("direct 存活時不觸發", not any(x.get("rescued") for x in d3["results"]),
              str(d3["results"])[:200])
    # ④ 多 direct 全滅:再加一個引同檔的節點,兩 direct 皆 L=0 → 觸發且 N=1 只救 1(tie-break 字典序)
    (vault / "Systems" / "C直連.md").write_text(
        "---\ntype: system\nstatus: doing\ncreated: 2026-08-07\nupdated: 2026-08-07\n"
        "tags:\n  - type/system\nsummary: |-\n  KEY:x\n---\n# C直連\n也管 `scripts/tool_x.sh`,同樣不含查詢字。\n",
        encoding="utf-8")
    d4 = _hk_impact(repo, "scripts/tool_x.sh", q, {"LUMOS_IMPACT_QGATE_MINLEN": "0", "LUMOS_IMPACT_RESCUE_N": "1"})
    resc4 = [x for x in d4["results"] if x.get("rescued")]
    check("★多 direct 全滅→照樣觸發(r2 折入:非「多 direct 必不觸發」)★",
          len(resc4) == 1, str(resc4)[:200])
    check("tie-break 同分取字典序(A直連 先於 C直連)",
          resc4 and "A直連" in resc4[0]["node"], str(resc4)[:200])
    d5 = _hk_impact(repo, "scripts/tool_x.sh", q, {"LUMOS_IMPACT_QGATE_MINLEN": "0", "LUMOS_IMPACT_RESCUE_N": "2"})
    check("N=2 且缺口 2 → 救 2", sum(1 for x in d5["results"] if x.get("rescued")) == 2,
          str(d5["results"])[:250])


def t_impact_basename_match():
    """[R2 裸檔名容錯]git fixture:①唯一裸檔名+knob on → direct 命中 hit=basename-match
    ②knob off → 不命中 ③重名 basename → 跳過 ④完整路徑優先於裸檔名 ⑤非 git repo → degrade。
    翻紅釘:拔 basename 抽取 → ①翻紅;拔唯一性檢查 → ③翻紅。"""
    print("t_impact_basename_match")
    import subprocess, os
    repo, vault = _hk_fixture(tmp_prefix="gctl-hkbn-")
    # 節點 D:裸檔名引用 tool_x.sh(無 /)
    (vault / "Systems" / "D裸名.md").write_text(
        "---\ntype: system\nstatus: doing\ncreated: 2026-08-07\nupdated: 2026-08-07\n"
        "tags:\n  - type/system\nsummary: |-\n  KEY:x\n---\n# D裸名\n入口在 `tool_x.sh`(裸檔名慣例)。\n",
        encoding="utf-8")
    for cmd in (["git", "init", "-q"], ["git", "add", "-A"],
                ["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "x"]):
        subprocess.run(cmd, cwd=str(repo), capture_output=True)
    on = {"LUMOS_IMPACT_BASENAME_MATCH": "1", "LUMOS_IMPACT_RESCUE_N": "0"}
    d = _hk_impact(repo, "scripts/tool_x.sh", "", on)
    dnodes = {x["node"]: x for x in d["results"] if x["kind"] == "direct"}
    check("★唯一裸檔名命中:D裸名 進 direct★", any("D裸名" in n for n in dnodes), str(dnodes)[:300])
    dd = next((x for n, x in dnodes.items() if "D裸名" in n), None)
    check("★hit=basename-match(provenance 穿透 ranked)★",
          dd is not None and dd.get("hit") == "basename-match", str(dd))
    da = next((x for n, x in dnodes.items() if "A直連" in n), None)
    check("★完整路徑優先:A直連 hit=body-inline-code★",
          da is not None and da.get("hit") == "body-inline-code", str(da))
    # ② knob off
    doff = _hk_impact(repo, "scripts/tool_x.sh", "", {"LUMOS_IMPACT_BASENAME_MATCH": "0"})
    check("★knob off 裸檔名不命中★",
          not any("D裸名" in x["node"] for x in doff["results"]), str(doff["results"])[:200])
    # ③ 重名:加同名檔 → 歧義跳過
    (repo / "tool_x.sh").write_text("dup", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=str(repo), capture_output=True)
    subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "dup"],
                   cwd=str(repo), capture_output=True)
    ddup = _hk_impact(repo, "scripts/tool_x.sh", "", on)
    check("★重名 basename=歧義跳過不猜★",
          not any("D裸名" in x["node"] for x in ddup["results"]), str(ddup["results"])[:200])
    # ⑤ 非 git repo → degrade 不炸、無 basename 命中
    repo2, vault2 = _hk_fixture(tmp_prefix="gctl-hknogit-")
    (vault2 / "Systems" / "D裸名.md").write_text(
        "---\ntype: system\nstatus: doing\ncreated: 2026-08-07\nupdated: 2026-08-07\n"
        "tags:\n  - type/system\nsummary: |-\n  KEY:x\n---\n# D裸名\n入口在 `tool_x.sh`。\n",
        encoding="utf-8")
    dng = _hk_impact(repo2, "scripts/tool_x.sh", "", on)
    check("★git 缺席 degrade:不炸且裸檔名不命中★",
          not any("D裸名" in x["node"] for x in dng["results"]), str(dng["results"])[:200])


def t_s2_waterline_rescue():
    """[連結缺失補全 S2]水位謂詞:free direct<N 補至水位(need=N-count),非零 direct 特例。
    ①1 direct 存活+N=2 → 補恰 1 席 ②1 direct 存活+N=1 → 不觸發(向下相容=舊零 direct 語意)
    ③pinned direct 不計入 free 計數(合約 direct 固定席時仍可觸發)④dropped<need 補盡即止。
    ★QGATE_MINLEN=0 為前瞻防護:現行預設 1(僅 shebang)下本測 query 不會被閘,旋鈕確保未來網格調高 MINLEN 時救援語意測試仍與閘正交(code-標註刷新後單審 minor 修正敘述)★。翻紅釘:補入數退回 dropped[:N] → ①翻紅(會補 2)。"""
    print("t_s2_waterline_rescue")
    repo, vault = _hk_fixture(tmp_prefix="gctl-wl-")
    # D直連2:詞彙可被特定 query 命中(存活),A/C 直連死
    (vault / "Systems" / "D直連2.md").write_text(
        "---\ntype: system\nstatus: doing\ncreated: 2026-08-07\nupdated: 2026-08-07\n"
        "tags:\n  - type/system\nsummary: |-\n  KEY:x\n---\n# D直連2\n"
        "也引 `scripts/tool_x.sh`;特徵詞 quokka wombat quokka wombat quokka。\n", encoding="utf-8")
    (vault / "Systems" / "C直連.md").write_text(
        "---\ntype: system\nstatus: doing\ncreated: 2026-08-07\nupdated: 2026-08-07\n"
        "tags:\n  - type/system\nsummary: |-\n  KEY:x\n---\n# C直連\n也管 `scripts/tool_x.sh`,無特徵詞。\n",
        encoding="utf-8")
    q = "quokka wombat"   # 勿含「特徵」——C 節點寫「無特徵詞」會被誤命中(首版夾具瑕疵)
    # ① N=2:D 存活(free_direct=1)→ need=1,救 1(A/C 分數同 → 字典序 A)
    d = _hk_impact(repo, "scripts/tool_x.sh", q, {"LUMOS_IMPACT_QGATE_MINLEN": "0", "LUMOS_IMPACT_RESCUE_N": "2"})
    resc = [x for x in d["results"] if x.get("rescued")]
    check("★1 direct 存活+N=2 → 補恰 1 席(need=N-count)★", len(resc) == 1, str(d["results"])[:300])
    # ② N=1:1≥1 不觸發
    d1 = _hk_impact(repo, "scripts/tool_x.sh", q, {"LUMOS_IMPACT_QGATE_MINLEN": "0", "LUMOS_IMPACT_RESCUE_N": "1"})
    check("★1 direct 存活+N=1 → 不觸發(向下相容)★",
          not any(x.get("rescued") for x in d1["results"]), str(d1["results"])[:200])
    # ③ pinned direct 不計入:給 D直連2 掛合約 → 變 pinned;free_direct=0 → N=1 觸發
    p3 = vault / "Systems" / "D直連2.md"
    p3.write_text(p3.read_text(encoding="utf-8").replace(
        "KEY:x", "KEY:★INVARIANT★ 假合約 [test:t_x]"), encoding="utf-8")
    d3 = _hk_impact(repo, "scripts/tool_x.sh", q, {"LUMOS_IMPACT_QGATE_MINLEN": "0", "LUMOS_IMPACT_RESCUE_N": "1"})
    check("★pinned direct 不計入 free 計數 → N=1 仍觸發★",
          sum(1 for x in d3["results"] if x.get("rescued")) == 1, str(d3["results"])[:300])
    # ④ dropped<need:N=9 → 只補得出 dropped 數
    d4 = _hk_impact(repo, "scripts/tool_x.sh", q, {"LUMOS_IMPACT_QGATE_MINLEN": "0", "LUMOS_IMPACT_RESCUE_N": "9"})
    n_dropped = sum(1 for x in d4["results"] if x.get("rescued"))
    check("dropped<need 補盡即止(不虛報)", 1 <= n_dropped <= 3, str(n_dropped))


def t_link_candidates():
    """[連結缺失補全 S1]候選生成:D1 純文字(完整路徑/檔名/複合詞 stem)、D2 鄰居家族
    (四邊型單跳+剝後綴 LCS≥4 CJK / plan_refs 單跳)、已 direct 去重、CLI 互斥、schema 封閉。
    翻紅釘:拔剝後綴 → 泛用尾綴誤報斷言翻紅;拔去重 → 已 direct 斷言翻紅。"""
    print("t_link_candidates")
    import subprocess, json as _j, os
    repo, vault = _hk_fixture(tmp_prefix="gctl-lc-")
    # E:純文字完整路徑(無反引號)→ D1
    (vault / "Systems" / "E純文字.md").write_text(
        "---\ntype: system\nstatus: doing\ncreated: 2026-08-07\nupdated: 2026-08-07\n"
        "tags:\n  - type/system\nsummary: |-\n  KEY:x\n---\n# E純文字\n"
        "本節掌管 scripts/tool_x.sh 的流程(刻意無反引號)。\n", encoding="utf-8")
    # d 家族:工具X掃描_實作計畫(direct)+ 工具X掃描_計劃(related 鄰居,剝後綴 LCS=工具X掃描)
    (vault / "Projects" / "工具X掃描_實作計畫.md").write_text(
        "---\ntype: project\nstatus: done\ncreated: 2026-08-07\nupdated: 2026-08-07\n"
        "tags:\n  - type/project\nrelated:\n  - \"[[Projects/工具X掃描_計劃]]\"\n"
        "  - \"[[Projects/無關主題_計劃]]\"\n---\n# 工具X掃描_實作計畫\n落點 `scripts/tool_x.sh`。\n",
        encoding="utf-8")
    (vault / "Projects" / "工具X掃描_計劃.md").write_text(
        "---\ntype: project\nstatus: done\ncreated: 2026-08-07\nupdated: 2026-08-07\n"
        "tags:\n  - type/project\n---\n# 工具X掃描_計劃\n設計文,零 code 引用。\n", encoding="utf-8")
    (vault / "Projects" / "無關主題_計劃.md").write_text(
        "---\ntype: project\nstatus: done\ncreated: 2026-08-07\nupdated: 2026-08-07\n"
        "tags:\n  - type/project\n---\n# 無關主題_計劃\n只共享 _計劃 泛用尾綴。\n", encoding="utf-8")
    # V:僅 plan_refs 單跳連 d → D2(b)
    (vault / "Verification" / "V驗證.md").write_text(
        "---\ntype: verification\nstatus: pass\ndate: 2026-08-07\n"
        "plan_refs:\n  - \"[[Projects/工具X掃描_實作計畫]]\"\n"
        "tags:\n  - type/verification\n---\n# V驗證\n零 code 引用。\n", encoding="utf-8")
    def run_lc(*args):
        env = dict(os.environ)
        return subprocess.run([sys.executable, GRAPHCTL, "link-candidates", *args,
                               "--repo", str(repo), "--json"],
                              capture_output=True, text=True, env=env)
    r = run_lc("scripts/tool_x.sh")
    check("rc0", r.returncode == 0, r.stderr[:200])
    d = _j.loads(r.stdout.strip().splitlines()[-1])
    cand = {c["node"]: c for c in d["candidates"]}
    check("★D1 純文字完整路徑命中★", any("E純文字" in n for n in cand), str(cand)[:300])
    e = next((c for n, c in cand.items() if "E純文字" in n), None)
    check("D1 signal+evidence 欄位", e and e["signal"] in ("plain-text", "both") and e["evidence"], str(e))
    check("★D2 剝後綴 LCS 家族命中(工具X掃描_計劃)★", any("工具X掃描_計劃" in n for n in cand), str(cand)[:300])
    check("★泛用尾綴不誤報(無關主題_計劃 不在)★", not any("無關主題" in n for n in cand), str(cand)[:300])
    check("★D2(b) plan_refs 單跳命中(V驗證)★", any("V驗證" in n for n in cand), str(cand)[:300])
    check("★已 direct 去重(A直連/工具X掃描_實作計畫 不在)★",
          not any("A直連" in n or "實作計畫" in n for n in cand), str(cand)[:300])
    # CLI 互斥
    r2 = run_lc()
    check("無參數=rc2", r2.returncode == 2, str(r2.returncode))


# ⛔ t_mutate_diff 已隨機制退場(2026-08-26 詳 Projects/建了沒人跑批次裁定_計劃;共用 fixture 保留)

def _mk_roster_fixture():
    """vault+repo+design standard panel 帳(r1 兩席)+dispatch 目錄。"""
    import json as _j
    vault = mkvault()
    repo = Path(tempfile.mkdtemp(prefix="gctl-roster-repo-"))
    spec = repo / "spec.md"
    spec.write_text("# s\n", encoding="utf-8")
    def rec(loop, rid, auditor, tier="standard", sev="minor"):
        row = {"ts": "2026-08-18T10:00:00+08:00", "kind": "none", "loop": loop,
               "round": rid, "severity": sev, "auditor": auditor, "tier": tier, "note": rid}
        with open(vault.parent / ".canary-log.jsonl", "a", encoding="utf-8") as f:
            f.write(_j.dumps(row, ensure_ascii=False) + "\n")
    def disp(loop, name, obj):
        d = repo / "governance" / "review-reports" / loop
        d.mkdir(parents=True, exist_ok=True)
        (d / name).write_text(_j.dumps(obj, ensure_ascii=False), encoding="utf-8")
    return vault, repo, spec, rec, disp


def t_tier_roster_table():
    """S1 防雙真相釘:panel 條目佔 W 席數==width、single=1;requirement 恆裸枚舉;無 code/standard。"""
    m = _load_lumos_module()
    tbl = m._TIER_ROSTER
    check("roster: 表存在且含六組合(2026-09-17 加 code/light)", set(tbl.keys()) ==
          {("design", "light"), ("design", "standard"), ("design", "high"), ("code", "high"), ("code", "light"),
           ("code", "standard")},
          str(sorted(tbl.keys())))
    check("roster: code/standard 補列,mode=single(一位審查員、每筆帶輪次;2026-10-15 記帳與迴圈工具小修_計劃 d1 取代循序)",
          tbl.get(("code", "standard"), {}).get("mode") == "single", str(tbl.get(("code", "standard"))))
    # required-gated=必派而且處置閘會擋(2026-09-11 代碼審資安席 d6,只有人裁能用);值域刻意加一個,不讓 required 有兩種意思
    allowed_req = {"required", "required-fail-closed", "note-if-absent", "conditional", "required-gated"}
    for (kind, tier), entry in tbl.items():
        seats = entry["seats"]
        w = sum(1 for s in seats if s["occupies_w"])
        if entry["mode"] == "panel":
            check(f"roster: {kind}/{tier} 佔W=={m._TIER_PARAMS[tier][0]}",
                  w == m._TIER_PARAMS[tier][0], f"got {w}")
        else:
            check(f"roster: {kind}/{tier} single 佔W=1", w == 1, f"got {w}")
        check(f"roster: {kind}/{tier} requirement 全裸枚舉",
              all(s["requirement"] in allowed_req for s in seats),
              str([s["requirement"] for s in seats]))
    ch = tbl[("code", "high")]["seats"]
    check("roster: code/high 外家席都是條件席、不佔W(2026-09-30 預設不派)",
          [s for s in ch if s["family"] == "external"] and all(s["requirement"] == "conditional" and not s["occupies_w"] for s in ch if s["family"] == "external"), str(ch))
    check("roster: 六種編制都沒有必派外家",
          not any(s["family"] == "external" and s["requirement"] != "conditional" for k in tbl for s in tbl[k]["seats"]), "")
    check("roster: code/high spec-conformance conditional 不佔W",
          any(s["requirement"] == "conditional" and not s["occupies_w"] for s in ch), str(ch))


def t_roster_family_classify():
    """auditor 字串→家族:大小寫不敏感、雙命中 external 先贏、未知=unknown。"""
    m = _load_lumos_module()
    fam = m._roster_family
    check("family: gemini→external", fam("veto-gemini")[0] == "external", str(fam("veto-gemini")))
    check("family: bug-sonnet→claude", fam("bug-sonnet")[0] == "claude", str(fam("bug-sonnet")))
    check("family: 大寫 Codex→external(真帳樣本)", fam("slot5-Codex跨家族")[0] == "external", str(fam("slot5-Codex跨家族")))
    check("family: 未知→unknown", fam("mystery-model")[0] == "unknown", str(fam("mystery-model")))
    d = fam("sonnet-vs-gemini-arbiter")
    check("family: 雙家族命中→external+dual 標", d[0] == "external" and d[1] is True, str(d))
    check("family: 單命中 dual=False", fam("veto-gemini")[1] is False, str(fam("veto-gemini")))


def t_loop_next_roster():
    """S2:loop next 吐應派 roster;查表 miss/indeterminate/legacy 各走明訂路徑。"""
    import json as _j
    vault, repo, spec, rec, disp = _mk_roster_fixture()
    # design/standard 零記錄
    r = run(vault, "loop", "next", "dz-roster", "--tier", "standard", "--orchestrator", "claude", "--json")
    d = _j.loads(r.stdout.strip())
    check("next-roster: design/standard roster 欄存在", isinstance(d.get("roster"), dict), r.stdout[:300])
    seats = d["roster"]["seats"]
    check("next-roster: design/standard 3佔W+1否決", sum(1 for s in seats if s["occupies_w"]) == 3
          and any(s["family"] == "external" and not s["occupies_w"] for s in seats), str(seats)[:300])
    rh = run(vault, "loop", "next", "dz-roster", "--tier", "standard", "--orchestrator", "claude")
    check("next-roster: 人讀輸出含「應派」行", "應派" in rh.stdout, rh.stdout[:400])
    # code/high
    r2 = run(vault, "loop", "next", "code-rz", "--tier", "high", "--orchestrator", "claude", "--json")
    d2 = _j.loads(r2.stdout.strip())
    s2 = d2["roster"]["seats"]
    # 2026-09-11 代碼審資安席 d6:code/high 多一席不佔人數的「資安」(required-gated),不佔 W 由 3 變 4
    check("next-roster: code/high 席組成(5 席同門佔W+5 不佔W:兩席外家條件席、規格、架構對齊、資安)",
          sum(1 for s in s2 if s["occupies_w"]) == 5 and all(s["family"] == "claude" for s in s2 if s["occupies_w"])
          and sum(1 for s in s2 if not s["occupies_w"]) == 5,
          str(s2)[:300])
    # 查表 miss:code+light
    r3 = run(vault, "loop", "next", "code-rz2", "--tier", "light", "--orchestrator", "claude", "--json")
    d3 = _j.loads(r3.stdout.strip())
    check("next-roster: code/light 有編制(2026-09-17 Enzo 裁架構對齊每級都派)→ 只派架構對齊一席",
          d3.get("roster") is not None and "架構對齊" in r3.stdout and "無編制宣告" not in r3.stdout, r3.stdout[:300])
    # indeterminate id(codestage 型)
    r4 = run(vault, "loop", "next", "codestage9", "--tier", "standard", "--orchestrator", "claude", "--json")
    d4 = _j.loads(r4.stdout.strip())
    check("next-roster: indeterminate→roster null+kind 無法判定",
          d4.get("roster") is None and "kind 無法判定" in r4.stdout, r4.stdout[:300])
    # legacy 推導:無 tier 無 round 舊帳→單席通才,不炸
    import json as _jj
    with open(vault.parent / ".canary-log.jsonl", "a", encoding="utf-8") as f:
        f.write(_jj.dumps({"ts": "2026-08-18T09:00:00+08:00", "kind": "caught", "loop": "oldloop",
                           "severity": "minor", "auditor": "sonnet"}) + "\n")
    r5 = run(vault, "loop", "next", "oldloop", "--json")
    check("next-roster: legacy 推導不炸", r5.returncode != 2, r5.stderr[:200])
    d5 = _j.loads(r5.stdout.strip())
    check("next-roster: legacy 給單席通才", isinstance(d5.get("roster"), dict)
          and len(d5["roster"]["seats"]) == 1, r5.stdout[:300])


def t_loop_next_width_matches_roster():
    """loop next 印的「這輪要 N 人審」要等於應派名冊裡佔人數的必派席數——名冊是編制數字的單一來源;
    但已退役 panel 閘的舊迴圈除外——它代問 panel 閘、拿這個數字當每輪最少人數,印的跟閘要的都維持分級原值(改收斂判準要走設計審)。
    2026-10-13 實際踩到:一般分級代碼審記帳帶了 --round(帳變成多人審格式),人數印 3,名冊卻只列一位審查員;
    第一版修法連閘的最少人數一起改成 1(r1 單審席:放寬舊迴圈的閘),第二版只改印的數字(r2 單審席:印 1 人、閘要 3 人)。
    新迴圈代問處置閘、不收最少人數,所以照名冊;預期值寫死,不從名冊重算。"""
    import json as _j
    vault, repo, spec, rec, disp = _mk_roster_fixture()

    def check_one(loop, width, min_seats, *extra):
        r = run(vault, "loop", "next", loop, "--orchestrator", "claude", "--json", *extra)
        d = _j.loads(r.stdout.strip())
        check("next 人數(%s %s):印 %s 人、閘最少 %s 人" % (loop, " ".join(extra), width, min_seats),
              d.get("width") == width and d.get("min_seats") == min_seats, (d.get("width"), d.get("min_seats")))
    for loop, tier, width, ms in (("dz-w1", "standard", 3, 3), ("dz-w2", "high", 5, 5), ("dz-w3", "light", 1, 1),
                                  ("code-w1", "standard", 1, 1), ("code-w2", "high", 5, 5), ("code-w3", "light", 1, 1)):
        check_one(loop, width, ms, "--tier", tier)
    rec("code-w4", "r1", "正確性-sonnet")     # 一般分級代碼審、帳帶輪次(多人審格式);夾具帳日期 2026-08-18 在 panel 閘退役日前
    check_one("code-w4", 3, 3)                 # 舊 panel 迴圈:代問 panel 閘,印的跟閘要的都是 3
    import os as _os
    _old = _os.environ.get("LUMOS_PANEL_RETIRE_CUTOFF")
    _os.environ["LUMOS_PANEL_RETIRE_CUTOFF"] = "2026-01-01"   # 把同一份帳當成退役日後的新迴圈 → 代問處置閘
    try:
        check_one("code-w4", 1, 1)
        rh = run(vault, "loop", "next", "code-w4", "--orchestrator", "claude")
        check("next 人數:新迴圈的一般分級代碼審帶輪次,人讀輸出寫 1 人審(跟名冊的單一審查員一致)", "這輪要 1 人審" in rh.stdout, rh.stdout[:200])
    finally:
        if _old is None:
            _os.environ.pop("LUMOS_PANEL_RETIRE_CUTOFF", None)
        else:
            _os.environ["LUMOS_PANEL_RETIRE_CUTOFF"] = _old

def t_codeloop_default_base_prefers_newest_mainline():
    """手動跑 code-loop check(不帶範圍)時,起點要取離 HEAD 最近的主線共同祖先:本機 main 落後、遠端追蹤的
    main 已往前時,不能拿落後的本機 main 算範圍(2026-10-13 踩到:本機 main 落後 52 個提交,把別人已合併的
    高風險改動算進這次範圍,印出錯的 tier=high)。另釘:不掃上游以外的遠端(過期 fork 含 HEAD 會少擋)、
    HEAD 就在主線上時呼叫端照舊早退、沒有共同祖先回 None。"""
    import subprocess as _sp, tempfile as _tf, shutil as _sh
    m = _load_lumos_inproc()
    root = Path(_tf.mkdtemp(prefix="gctl-cldb-"))
    try:
        def g(*a):
            return _sp.run(["git", "-C", str(root), *a], capture_output=True, text=True, check=True).stdout.strip()
        g("init", "-q", "-b", "main")
        g("config", "user.email", "t@t"); g("config", "user.name", "t")
        g("remote", "add", "origin", str(root / "nowhere"))
        (root / "a.txt").write_text("1\n", encoding="utf-8"); g("add", "."); g("commit", "-qm", "c1")
        old = g("rev-parse", "HEAD")
        (root / "a.txt").write_text("2\n", encoding="utf-8"); g("commit", "-qam", "c2 主線往前")
        new = g("rev-parse", "HEAD")
        g("update-ref", "refs/remotes/origin/main", new)
        g("update-ref", "refs/heads/main", old)            # 本機 main 落後
        g("checkout", "-q", "-b", "feat", new)
        (root / "b.txt").write_text("x\n", encoding="utf-8"); g("add", "."); g("commit", "-qm", "feat")
        feat = g("rev-parse", "HEAD")
        check("code-loop 預設起點:取遠端追蹤 main(最近的共同祖先),不取落後的本機 main", m._codeloop_default_base(root) == new, "")
        g("remote", "add", "fork", str(root / "nowhere2"))
        g("update-ref", "refs/remotes/fork/main", feat)    # 過期 fork 的 main 剛好含 HEAD
        check("code-loop 預設起點:上游以外的遠端不算候選(fork 含 HEAD 不會讓整條分支變成沒有改動)",
              m._codeloop_default_base(root) == new, "")
        v = m._codeloop_guard_verdict(root)
        check("code-loop check 呼叫端:有改動時不走「merge-base == HEAD」早退", "merge-base == HEAD" not in str(v.get("reason")), v)
        g("checkout", "-q", "--detach", new)
        v2 = m._codeloop_guard_verdict(root)
        check("code-loop check 呼叫端:HEAD 就在主線上 → 照舊早退(無 branch diff)", "merge-base == HEAD" in str(v2.get("reason")), v2)
        g("checkout", "-q", "feat")
        g("config", "branch.feat.remote", "fork"); g("update-ref", "-d", "refs/remotes/origin/main")
        g("update-ref", "refs/remotes/fork/main", new)
        check("code-loop 預設起點:分支上游登記在 fork → 用 fork 的 main", m._codeloop_default_base(root) == new, "")
        g("config", "branch.feat.remote", "."); g("config", "branch.feat.merge", "refs/heads/main")
        g("update-ref", "refs/remotes/origin/main", new); g("update-ref", "-d", "refs/remotes/fork/main")
        check("code-loop 預設起點:上游是本機分支(remote=.)→ 不把分支名當遠端,退到 origin", m._codeloop_default_base(root) == new, "")
        g("config", "--unset", "branch.feat.remote"); g("config", "--unset", "branch.feat.merge")
        g("remote", "rename", "origin", "github"); g("remote", "remove", "fork")
        check("code-loop 預設起點:只有一個遠端而且不叫 origin → 用它", m._codeloop_default_base(root) == new, "")
        g("update-ref", "-d", "refs/remotes/github/main")
        check("code-loop 預設起點:沒有遠端追蹤時照舊用本機 main", m._codeloop_default_base(root) == old, "")
        g("checkout", "-q", "--orphan", "lone"); g("commit", "-qm", "孤兒")
        check("code-loop 預設起點:跟主線沒有共同祖先 → None", m._codeloop_default_base(root) is None, "")
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_codeloop_default_base_prefers_newest_mainline")

def t_loop_status_roster_check():
    """S3:--roster 觀測對帳(分桶/兼任/unknown 降級/conditional/三形狀/rc 不變/四模式落點)。"""
    import json as _j
    vault, repo, spec, rec, disp = _mk_roster_fixture()
    L = "rl-obs"
    rec(L, "r1", "lens1-sonnet"); rec(L, "r1", "lens2-sonnet")
    # r1 dispatch:三形狀並用——dict 頂層/seats 陣列/頂層 list;claude 3 席、外家缺
    disp(L, "r1-dispatch-s1.json", {"round": "r1", "seat": "s1", "auditor": "lens1-sonnet"})
    disp(L, "r1-dispatch-s2.json", {"seats": [{"auditor": "lens2-sonnet"}]})
    disp(L, "r1-dispatch-s3.json", [{"auditor": "lens3-opus"}])
    disp(L, "r1-dispatch-s4.json", [{"auditor": "arch-sonnet"}])   # 2026-08-22 架構對齊席(required,不佔 W)
    base = ["loop", "status", L, "--disposal", "--spec", str(spec), "--repo", str(repo)]
    r0 = run(vault, *base)
    r1 = run(vault, *base, "--roster")
    check("status-roster: rc 與不帶 --roster 完全一致(advisory 釘)", r0.returncode == r1.returncode,
          f"{r0.returncode} vs {r1.returncode}")
    # v4.1 同帶跳過語意(roster對帳併入問閘 [S2]):不帶旗標時 disposal 尾端「異常才發聲」——
    # 本 fixture 異常(外家缺),尾端可出現 [roster] 行;同帶時全史照印、尾端不重複
    check("status-roster: 同帶時尾端不重複(單家族/外缺行不因同帶翻倍)",
          r1.stdout.count("external_missing") <= max(1, r0.stdout.count("external_missing")), r1.stdout[:300])
    check("status-roster: 三形狀共解析 4 席(同門桶足,含架構對齊;d4 起印「同門[編排者]」)", "實派 4 席" in r1.stdout and "同門[claude] 4" in r1.stdout, r1.stdout[:600])
    # 2026-09-30 外家改條件席(預設不派):缺外家不再印「單家族」,也不算 shortfall
    check("status-roster: 外家是條件席,缺席不印單家族、不算 shortfall",
          "單家族" not in r1.stdout and "seat_shortfall" not in r1.stdout, r1.stdout[:800])
    # code/high:外家 required-fail-closed 缺(溢編頂替:總數 6 席但外家 0)+unknown+壞損+不符形狀
    C = "code-obs"
    rec(C, "r1", "lens1-sonnet", tier="high")
    rec(C, "r1", "lens2-sonnet", tier="high")
    for i in range(1, 6):
        disp(C, f"r1-dispatch-s{i}.json", {"auditor": f"lens{i}-sonnet"})
    disp(C, "r1-dispatch-spec.json", {"auditor": "spec-sonnet"})
    disp(C, "r1-dispatch-junk.json", {"whatever": 1})            # 合法 JSON 不符形狀→跳過
    (repo / "governance" / "review-reports" / C / "r1-dispatch-bad.json").write_text("{broken", encoding="utf-8")
    rc1 = run(vault, "loop", "status", C, "--disposal", "--spec", str(spec), "--repo", str(repo), "--roster")
    check("status-roster: 外家是條件席,外家桶空不喊 external_missing", "external_missing" not in rc1.stdout, rc1.stdout[:800])
    check("status-roster: 沒有必派外家就不印 fail-closed 轉述", "此席編制為 fail-closed" not in rc1.stdout, rc1.stdout[:800])
    check("status-roster: conditional 席印條件行", "條件" in rc1.stdout, rc1.stdout[:800])
    # 兼任:同名外家佔 2 席
    C2 = "code-dual"
    rec(C2, "r1", "veto-gemini", tier="high")
    rec(C2, "r1", "lens1-sonnet", tier="high")
    for i in range(1, 5):
        disp(C2, f"r1-dispatch-s{i}.json", {"auditor": f"lens{i}-sonnet"})
    disp(C2, "r1-dispatch-s5.json", {"auditor": "veto-gemini"})
    disp(C2, "r1-dispatch-s6.json", {"auditor": "veto-gemini"})
    rd = run(vault, "loop", "status", C2, "--disposal", "--spec", str(spec), "--repo", str(repo), "--roster")
    check("status-roster: 同名外家佔兩席→兼任警示", "兼任" in rd.stdout, rd.stdout[:800])
    # unknown 降級:外家席由野名字頂→措辭「可能缺」不下定論
    C3 = "code-unk"
    rec(C3, "r1", "lens1-sonnet", tier="high")
    rec(C3, "r1", "lens2-sonnet", tier="high")
    for i in range(1, 5):
        disp(C3, f"r1-dispatch-s{i}.json", {"auditor": f"lens{i}-sonnet"})
    disp(C3, "r1-dispatch-s5.json", {"auditor": "mystery-model-x"})
    disp(C3, "r1-dispatch-s6.json", {"auditor": "mystery-model-y"})
    ru = run(vault, "loop", "status", C3, "--disposal", "--spec", str(spec), "--repo", str(repo), "--roster")
    check("status-roster: unknown 桶非空→降級措辭「可能缺」", "可能缺" in ru.stdout, ru.stdout[:800])
    # 無 dispatch 輪→vacuous 措辭
    V = "rl-vac"
    rec(V, "r1", "lens1-sonnet"); rec(V, "r1", "lens2-sonnet")
    rv = run(vault, "loop", "status", V, "--disposal", "--spec", str(spec), "--repo", str(repo), "--roster")
    check("status-roster: 無派工快照→vacuous 措辭", "沒有派工快照" in rv.stdout, rv.stdout[:600])
    # 非字串 auditor(數字/巢狀物)不炸:計 unknown、其餘輪照常對帳(major 修的翻紅釘)
    C4 = "code-badtype"
    rec(C4, "r1", "lens1-sonnet", tier="high")
    rec(C4, "r1", "lens2-sonnet", tier="high")
    for i in range(1, 5):
        disp(C4, f"r1-dispatch-s{i}.json", {"auditor": f"lens{i}-sonnet"})
    disp(C4, "r1-dispatch-s5.json", {"auditor": 12345})
    disp(C4, "r1-dispatch-s6.json", {"auditor": {"nested": "obj"}})
    rb = run(vault, "loop", "status", C4, "--disposal", "--spec", str(spec), "--repo", str(repo), "--roster")
    check("status-roster: ★前置★ 非字串 auditor 該輪真的走到逐輪對帳(無整段觀測失敗)",
          "觀測失敗" not in rb.stdout and "實派 6 席" in rb.stdout, rb.stdout[:800])
    check("status-roster: 非字串 auditor 計 unknown 不炸", "unknown 2" in rb.stdout, rb.stdout[:800])
    # kind indeterminate→跳過對帳
    K = "codestage7"
    rec(K, "r1", "lens1-sonnet"); rec(K, "r1", "lens2-sonnet")
    rk = run(vault, "loop", "status", K, "--disposal", "--spec", str(spec), "--repo", str(repo), "--roster")
    check("status-roster: indeterminate id→kind 無法判定跳過", "看不出是設計審還是代碼審" in rk.stdout, rk.stdout[:600])
    # 四模式落點:--panel/--light/--settle 也吃得到觀測(前置斷言:各模式呼叫本身有輸出)
    rp = run(vault, "loop", "status", L, "--panel", "--spec", str(spec), "--repo", str(repo), "--roster")
    check("status-roster: --panel 模式觀測有印", "[roster]" in rp.stdout, rp.stdout[:400] + rp.stderr[:200])
    rl = run(vault, "loop", "status", "rl-nolog", "--light", "--spec", str(spec), "--repo", str(repo), "--roster")
    check("status-roster: --light 模式觀測有印", "[roster]" in rl.stdout, rl.stdout[:400] + rl.stderr[:200])
    sf = repo / "settle.json"
    sf.write_text("[]", encoding="utf-8")
    rs = run(vault, "loop", "status", "rl-nolog", "--settle", str(sf), "--gate", "--spec", str(spec), "--repo", str(repo), "--roster")
    check("status-roster: --settle 模式觀測有印", "[roster]" in rs.stdout, rs.stdout[:400] + rs.stderr[:200])
