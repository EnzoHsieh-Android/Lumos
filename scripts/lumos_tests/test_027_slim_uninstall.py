# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_027_slim_uninstall:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


def t_canary_scope_lines_records_review_size():
    """★把缺的變數記下來★(2026-08-02):canary 抓到只證審查員醒著,但外部實測指出
    ★東西越多越抓不到★是最主導的因素(arXiv 2606.15689:抓得到合成缺陷不可靠地
    預測抓得到真實缺陷,且 diff 大小是主導混淆變數)。本專案十輪 code-loop 的 diff
    從 332 到 2770 行——★在帳上長得一模一樣★,等於無法回答「小 diff 上的 caught
    是不是灌水」。

    這一欄★不進任何 gate、不改任何判定★,純 telemetry;目的只有一個:讓
    「caught 率 vs 被審規模」這個問題日後答得出來。

    ★驗行為★:①給了就要真的寫進帳本(不是只收下不存)②不給時★整個鍵不存在★
    (同 --findings 慣例,不寫 null 汙染舊帳)③負數擋下 rc2 ④★不影響 gate★——
    帶不帶這欄,loop status 的判定必須完全一樣。"""
    import json as _j
    v = mkvault()
    spec = v / "Projects" / "scopespec.md"
    spec.write_text("scope spec\n", encoding="utf-8")
    h = _sha256_of(spec)
    log = v.parent / ".canary-log.jsonl"
    lid = f"sc-{_M1U}"

    run(v, "canary", "record", "caught", "--report", _sevrep(v.parent), "--loop", lid, "--severity", "clean", "--findings", "0",
        "--auditor", "s1", "--reviewed", h, "--spec", str(spec), "--scope-lines", "2770", expect_rc=0)
    rows = [_j.loads(l) for l in log.read_text(encoding="utf-8").splitlines() if l.strip()]
    mine = [r for r in rows if r.get("loop") == lid]
    check("★給了就要真的寫進帳本★", mine and mine[-1].get("scope_lines") == 2770,
          str(mine[-1] if mine else None)[:200])

    run(v, "canary", "record", "caught", "--report", _sevrep(v.parent), "--loop", lid, "--severity", "clean", "--findings", "0",
        "--auditor", "s2", "--reviewed", h, "--spec", str(spec), expect_rc=0)
    rows = [_j.loads(l) for l in log.read_text(encoding="utf-8").splitlines() if l.strip()]
    mine = [r for r in rows if r.get("loop") == lid]
    check("★不給時整個鍵不存在(不寫 null 汙染舊帳)★", "scope_lines" not in mine[-1],
          str(mine[-1])[:200])

    r = run(v, "canary", "record", "caught", "--report", _sevrep(v.parent), "--loop", lid, "--severity", "clean", "--findings", "0",
            "--auditor", "s3", "--reviewed", h, "--spec", str(spec), "--scope-lines", "-1")
    check("★負數擋下 rc2★", r.returncode == 2, r.stderr[-150:])

    # ★不影響 gate★:帶與不帶這欄,收斂判定必須一樣
    g = run(v, "loop", "status", lid, "--need", "2", "--gate", "--spec", str(spec),
            "--repo", str(v.parent))
    lid2 = f"sc2-{_M1U}"
    for a in ("t1", "t2"):
        run(v, "canary", "record", "caught", "--report", _sevrep(v.parent), "--loop", lid2, "--severity", "clean", "--findings", "0",
            "--auditor", a, "--reviewed", h, "--spec", str(spec), expect_rc=0)
    g2 = run(v, "loop", "status", lid2, "--need", "2", "--gate", "--spec", str(spec),
             "--repo", str(v.parent))
    check("★純 telemetry:帶了 scope-lines 的 loop 與沒帶的,gate 判定一致★",
          g.returncode == g2.returncode, f"帶={g.returncode} 沒帶={g2.returncode}")

    # ── 軟上限:超標要在帳上留記號並喊出來 ──
    lid3 = f"sc4-{_M1U}"
    ro = run(v, "canary", "record", "caught", "--report", _sevrep(v.parent), "--loop", lid3, "--severity", "clean", "--findings", "0",
             "--auditor", "big", "--reviewed", h, "--spec", str(spec), "--scope-lines", "2778", expect_rc=0)
    rows = [_j.loads(l) for l in log.read_text(encoding="utf-8").splitlines() if l.strip()]
    big = [r for r in rows if r.get("loop") == lid3][-1]
    check("★超過軟上限要在帳上標 scope_oversize★(caught 是弱證據,事後查得到)",
          big.get("scope_oversize") is True, str(big)[:200])
    check("★而且要當場喊出來★(只記不喊等於沒人知道)",
          "scope_oversize" in ro.stderr or "軟上限" in ro.stderr, ro.stderr[-200:])
    check("★仍然照常留痕 rc0★(軟上限不擋——輪已經跑完,擋也來不及)",
          ro.returncode == 0, ro.stderr[-150:])

    # ★反誤傷★:沒超標不得標記、不得喊
    lid4 = f"sc5-{_M1U}"
    rs = run(v, "canary", "record", "caught", "--report", _sevrep(v.parent), "--loop", lid4, "--severity", "clean", "--findings", "0",
             "--auditor", "small", "--reviewed", h, "--spec", str(spec), "--scope-lines", "415", expect_rc=0)
    rows = [_j.loads(l) for l in log.read_text(encoding="utf-8").splitlines() if l.strip()]
    small = [r for r in rows if r.get("loop") == lid4][-1]
    check("★沒超標不得標記(反誤傷)★", "scope_oversize" not in small, str(small)[:200])
    check("★沒超標不得喊(反噪音)★", "軟上限" not in rs.stderr, rs.stderr[-150:])

    # ★預防端★:警告要在派工之前出現,不是記帳之後才喊
    nx0 = run(v, "loop", "next", f"sc6-{_M1U}", "--tier", "standard", "--orchestrator", "claude")
    check("★loop next 必須在派工前就給量尺★(記帳時才喊已經來不及,輪跑完了)",
          "scope_cap" in nx0.stdout and "wc -l" in nx0.stdout, nx0.stdout[-300:])

    # loop next 的模板要提到它(否則沒人知道有這欄——cluster 帳 316:1 的教訓)
    nx = run(v, "loop", "next", f"sc3-{_M1U}", "--tier", "standard", "--orchestrator", "claude")
    check("★loop next 的記帳模板必須帶上它(不然沒人會用)★",
          "--scope-lines" in nx.stdout, nx.stdout[-300:])


def _scope_disp_repo():
    """行數核對的場景:git 倉庫、整份快照 2000 行、程式包 300 行、派工單只給這一席程式包。回 (圖譜, 倉庫根, 卷證資料夾, 記帳函式, 寫派工單函式)。"""
    import json as _j, subprocess as _sp
    root, v = _stats_fixture("gctl-scopedisp-", [])   # 自己一個倉庫根:mkvault 的上層是整次測試共用的
    _sp.run(["git", "-C", str(root), "init", "-q"], capture_output=True)
    ev = root / "governance" / "review-reports" / "code-scopedisp"
    ev.mkdir(parents=True)
    (ev / "r1-snapshot.patch").write_bytes(b"+x\n" * 2000)
    (ev / "r1-pkg-code.patch").write_bytes(b"+x\n" * 300)
    (v.parent / ".governance-log.jsonl").write_text("", encoding="utf-8")

    def disp(seats, name="r1-dispatch.json", **top):
        (ev / name).write_text(_j.dumps(dict({"round": "r1", "seats": seats}, **top), ensure_ascii=False), encoding="utf-8")

    def rec(lines="2000", seat="正確性-sonnet"):
        return run(v, "canary", "record", "none", "--loop", "code-scopedisp", "--round", "r1", "--auditor", seat, "--severity", "clean",
                   "--findings", "0", "--report", _sevrep(v.parent), "--tier", "standard", "--orchestrator", "claude", "--scope-lines", lines,
                   "--snapshot", str(ev / "r1-pkg-code.patch"))
    return v, root, ev, rec, disp


def _scope_disp_rows(v):
    import json as _j
    p = v.parent / ".canary-log.jsonl"
    return [_j.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.is_file() else []


def t_canary_scope_lines_vs_dispatch():
    """[小缺口第二批 S1] 派工單上那一席(併上最外層)沒列整份快照,行數卻填整份 → rc2、審查帳不動、治理帳多一筆、訊息有各份行數與兩條改法。
    判準來源:Issues/拆包審的席把行數填成整份〈什麼條件算修好〉。翻紅釘:不核對 → ①紅;用 splitlines 數 → ③紅;多份不加總 → ④紅。"""
    print("t_canary_scope_lines_vs_dispatch")
    v, _root, ev, rec, disp = _scope_disp_repo()
    disp([{"seat": "正確性", "auditor": "正確性-sonnet", "materials": ["r1-pkg-code.patch"]}])
    r = rec()
    check("① 行數填整份 → rc2、審查帳一筆都沒寫", r.returncode == 2 and _scope_disp_rows(v) == [], f"rc={r.returncode} {r.stderr[-400:]}")
    check("① 訊息有那一包的檔名與行數、快照也改那一份、講補派工單那條路", "r1-pkg-code.patch" in r.stderr and "300" in r.stderr
          and "--snapshot 也改成那一份" in r.stderr and "派工單" in r.stderr, r.stderr[-600:])
    gov = (v.parent / ".governance-log.jsonl").read_text(encoding="utf-8")
    hit = [ln for ln in gov.splitlines() if "scope-lines-over-dispatch" in ln]
    check("② 治理帳記一筆 blocked,帶迴圈、輪次、席名", len(hit) == 1 and '"blocked"' in hit[0] and "code-scopedisp" in hit[0] and "r1" in hit[0]
          and "正確性-sonnet" in hit[0], gov[-400:])
    st = run(v, "gov", "--stats", "--since", "9999").stdout
    check("② 治理統計算進自己那一格,不混進缺 refuted-set", "記帳被寫側擋下 1 次(報告沒正規化 0 / 缺 refuted-set 0 / findings 多於 reported 0 / 引句判準 0 / 行數跟派工單對不上 1)" in st, st[-700:])
    raw = b"+x\n" * 1000 + b"+a\x0cb\n" * 1000 + b"tail"
    (ev / "r1-snapshot.patch").write_bytes(raw)
    r = rec("2000")
    check("③ 整份含換頁字元、結尾沒換行,照 wc -l 的數字填 → 一樣擋", r.returncode == 2, f"rc={r.returncode} {r.stderr[-300:]}")
    (ev / "r1-pkg-docs.patch").write_bytes(b"+y\n" * 41)
    disp([{"seat": "正確性", "auditor": "正確性-sonnet", "materials": ["r1-pkg-code.patch", "r1-pkg-docs.patch"]}])
    r = rec("2000")
    check("④ 好幾份材料 → 只列各份行數、叫人自己加,不給猜的數字,也不叫人改快照", r.returncode == 2 and "300 行" in r.stderr and "41 行" in r.stderr
          and "341" not in r.stderr and "加起來" in r.stderr and "--snapshot 照舊" in r.stderr, r.stderr[-600:])
    disp([{"seat": "別席", "auditor": "sonnet", "materials": ["r1-pkg-docs.patch"]}], name="r1-dispatch-b.json")
    check("⑤ 一輪有兩份派工單,另一份沒有這一席 → 照擋", rec("2000").returncode == 2, "")
    mine = [{"seat": "正確性", "auditor": "正確性-sonnet", "materials": ["r1-pkg-code.patch", "r1-pkg-docs.patch"]}]
    disp([{"seat": "別席", "auditor": "sonnet", "materials": ["r1-pkg-docs.patch"]}])
    disp(mine, name="r1-dispatch-b.json")
    check("⑤ 這一席只寫在第二份派工單 → 照擋", rec("2000").returncode == 2, "")
    (ev / "r1-snapshot.patch").rename(ev / "r1-snapshot.md")
    check("⑤ 整份快照是 .md(設計審) → 照擋", rec("2000").returncode == 2, "")
    me = {"seat": "正確性", "auditor": "正確性-sonnet"}
    rel = "governance/review-reports/code-scopedisp/"
    (ev / "r1-pkg-rest.patch").write_bytes(b"+z\n" * 1700)
    (ev / "r1-half.patch").write_bytes(b"+h\n" * 1000)
    (ev / "r1-pkg-code.diff").write_bytes(b"+d\n" * 200)
    (ev / "r1-dispatch-b.json").unlink()
    for what, seats, top, want in (
            ("最外層是各包總表,這一席只拿其中一包", [dict(me, materials=["r1-pkg-code.patch"])], ["r1-pkg-code.patch", "r1-pkg-rest.patch"], "300"),
            ("總表與這一席用不同寫法指同一包", [dict(me, materials=[rel + "r1-pkg-code.patch"])], ["r1-pkg-code.patch", "r1-pkg-rest.patch"], "300"),
            ("這一席沒列材料 → 看最外層", [me], ["r1-pkg-code.patch"], "300"),
            ("同一包寫了兩種路徑,不能算兩次", [dict(me, materials=["r1-half.patch", rel + "r1-half.patch"])], None, "1000"),
            ("副檔名是 .diff 的包", [dict(me, materials=["r1-pkg-code.diff"])], None, "200")):
        disp(seats, **({"materials": top} if top else {}))
        r = rec("2000")
        check(f"⑦ {what} → 擋、叫人改填 {want}、沒列別席的包", r.returncode == 2 and f"改填 {want};" in r.stderr and "pkg-rest" not in r.stderr, f"rc={r.returncode} {r.stderr[-600:]}")
    check("⑥ 擋過之後改填那一包就記得進去", rec("341").returncode == 0 and _scope_disp_rows(v)[-1].get("scope_lines") == 341, str(_scope_disp_rows(v))[-300:])
    print("  ✓ t_canary_scope_lines_vs_dispatch")


def t_canary_scope_lines_dispatch_pass():
    """[小缺口第二批 S2] 分不出來或沒填錯的都照舊寫帳。判準來源:同 S1 那篇 Issue「派工單讀不到就照舊放行」與設計審 r1。
    翻紅釘:比完整路徑 → 「別的目錄」紅;不併最外層 → 「只有最外層」紅;形狀不對丟例外 → 「物件」紅;不管上限 → 「1700 行」紅。"""
    print("t_canary_scope_lines_dispatch_pass")
    code = ["r1-pkg-code.patch"]
    me = {"seat": "正確性", "auditor": "正確性-sonnet"}

    def case(name, setup, lines="2000"):
        v, _root, ev, rec, disp = _scope_disp_repo()
        disp([dict(me, materials=code)])
        setup(ev, disp)
        r = rec(lines)
        rows = _scope_disp_rows(v)
        check(f"{name} → rc0、帳多一筆", r.returncode == 0 and len(rows) == 1 and rows[0].get("scope_lines") == int(lines)
              and "Traceback" not in r.stderr, f"rc={r.returncode} {r.stderr[:900]}")
    case("那一席列了整份", lambda ev, d: d([dict(me, materials=[*code, "governance/review-reports/code-scopedisp/r1-snapshot.patch"])]))
    case("派工單壞掉", lambda ev, d: (ev / "r1-dispatch.json").write_text("{壞", encoding="utf-8"))
    case("沒有派工單", lambda ev, d: (ev / "r1-dispatch.json").unlink())
    case("材料是空清單", lambda ev, d: d([dict(me, materials=[])]))
    case("材料欄是物件", lambda ev, d: d([dict(me, materials={"正確性": code})]))
    case("席名不同", lambda ev, d: d([{"seat": "邊界", "auditor": "邊界-sonnet", "materials": code}]))
    case("沒有整份快照", lambda ev, d: (ev / "r1-snapshot.patch").unlink())
    case("材料是別的目錄的同名快照", lambda ev, d: d([dict(me, materials=["governance/review-reports/code-other/r1-snapshot.patch"])]))
    case("只有最外層列整份", lambda ev, d: d([dict(me, materials=code)], materials=["r1-snapshot.patch"]))
    case("兩席同名、其中一席拿整份", lambda ev, d: d([dict(me, materials=code), dict(me, materials=["r1-snapshot.patch"])]))
    case("那一包剛好也是 2000 行", lambda ev, d: (ev / "r1-pkg-code.patch").write_bytes(b"+z\n" * 2000))
    case("有一份材料是沒有人寫的管線(讀它會卡住)、另一份剛好 2000 行", lambda ev, d: (
        os.mkfifo(ev / "r1-pipe.patch"), (ev / "r1-real.md").write_bytes(b"+z\n" * 2000), d([dict(me, materials=["r1-pipe.patch", "r1-real.md"])])))
    case("整份拆成兩包、兩包都給這一席", lambda ev, d: ((ev / "r1-pkg-rest.patch").write_bytes(b"+z\n" * 1700),
                                          d([dict(me, materials=[*code, "r1-pkg-rest.patch"])])))
    rel = "governance/review-reports/code-scopedisp/"

    def rest(ev, d, mats, **top):
        (ev / "r1-pkg-rest.patch").write_bytes(b"+z\n" * 1700)
        (ev / "ref.md").write_bytes(b"n\n" * 40)
        d([dict(me, materials=mats)], **top)
    case("兩包都給、寫 repo 相對路徑、從別的目錄記帳", lambda ev, d: rest(ev, d, [rel + "r1-pkg-code.patch", rel + "r1-pkg-rest.patch"]))
    case("兩包都給、另附參考筆記", lambda ev, d: rest(ev, d, [*code, "r1-pkg-rest.patch", "ref.md"]))
    case("另一包列在最外層當共用材料", lambda ev, d: rest(ev, d, code, materials=["r1-pkg-rest.patch"]))
    case("另一包列在最外層當共用材料、兩邊又都列了參考筆記", lambda ev, d: rest(ev, d, [*code, "ref.md"], materials=["r1-pkg-rest.patch", "ref.md"]))
    case("兩包裡有一包已經讀不到", lambda ev, d: d([dict(me, materials=[*code, "gone/r1-pkg-rest.patch"])]))
    case("唯一一包讀不到", lambda ev, d: d([dict(me, materials=["gone/r1-pkg-code.patch"])]))
    case("整份快照後面寫了說明文字", lambda ev, d: d([dict(me, materials=[*code, "r1-snapshot.patch(完整改動,2000 行)"])]))
    case("最外層列了這一包與整份(後面有說明文字)", lambda ev, d: d([dict(me, materials=code)], materials=[*code, "r1-snapshot.patch(完整改動,2000 行)"]))
    case("行數填那一包", lambda ev, d: None, lines="300")
    case("整份只有 1700 行(沒超過上限)", lambda ev, d: (ev / "r1-snapshot.patch").write_bytes(b"+x\n" * 1700), lines="1700")
    print("  ✓ t_canary_scope_lines_dispatch_pass")



def t_m1_loop_next():
    """M1包 #1 loop next:零記錄 rc2/plant-canary/tier 定錨+衝突 rc2/escalate/gate-pending/converged/cap/min-seats/json。"""
    print("t_m1_loop_next")
    import json as _j, subprocess as _sp
    v = mkvault()
    # 治理帳要 git HEAD 才寫(#6 的結案帳用):給 vault 上層一個 commit
    _sp.run(["git", "init", "-q", str(v.parent)]); _sp.run(["git", "-C", str(v.parent), "add", "-A"])
    _sp.run(["git", "-C", str(v.parent), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "init"])
    spec = v / "Projects" / "nspec.md"
    spec.write_text("next spec\n", encoding="utf-8")
    h = _sha256_of(spec)
    # 零記錄無 --tier rc2
    r = run(v, "loop", "next", f"nx-{_M1U}", "--orchestrator", "claude")   # S2:orchestrator 守衛先擋,補旗標才測得到 tier 守衛(code-codex-s2 r1 外家 #5)
    check("零記錄無 tier rc2", r.returncode == 2)
    # 零記錄+tier light → plant-canary N=1
    r = run(v, "loop", "next", f"nx-{_M1U}", "--tier", "light", "--orchestrator", "claude", "--json")
    d = _j.loads(r.stdout)
    check("零記錄 plant-canary N=1", d["phase"] == "plant-canary" and d["round"] == 1 and r.returncode == 1)
    check("light width/cap 映射", d["width"] == 1 and d["cap"] == 2)
    # tier 定錨:record 帶 --tier light → next 無 --tier 讀定錨(帶 auditor:空席不計已生效)
    run(v, "canary", "record", "caught", "--report", _sevrep(v.parent), "--loop", f"nx-{_M1U}", "--severity", "clean", "--findings", "0",
        "--auditor", "solo", "--reviewed", h, "--spec", str(spec), "--tier", "light", expect_rc=0)
    r = run(v, "loop", "next", f"nx-{_M1U}", "--json", "--spec", str(spec), "--repo", str(v.parent))
    d = _j.loads(r.stdout)
    check("tier 定錨讀取", d["tier"] == "light")
    check("light 收斂 → converged rc0", d["phase"] == "converged" and r.returncode == 0)
    # 定錨衝突 rc2
    r = run(v, "loop", "next", f"nx-{_M1U}", "--tier", "standard", "--orchestrator", "claude")
    check("tier 衝突 rc2", r.returncode == 2)
    # 資訊不足 → gate-pending(先於 cap)
    r = run(v, "loop", "next", f"nx-{_M1U}", "--json")
    d = _j.loads(r.stdout)
    check("缺 --spec → gate-pending rc1", d["phase"] == "gate-pending" and r.returncode == 1)
    # escalate:light ratchet 最先短路
    run(v, "canary", "record", "caught", "--loop", f"nx2-{_M1U}", "--severity", "major", "--findings", "2",
        "--reviewed", h, "--spec", str(spec), "--tier", "light", expect_rc=0)
    r = run(v, "loop", "next", f"nx2-{_M1U}", "--json", "--spec", str(spec), "--repo", str(v.parent))
    d = _j.loads(r.stdout)
    check("light ratchet → escalate", d["phase"] == "escalate" and r.returncode == 1)
    # cap-reached:light cap=2 兩輪未收斂(資訊充分)
    run(v, "canary", "record", "missed", "--loop", f"nx3-{_M1U}", "--tier", "light", expect_rc=0)
    run(v, "canary", "record", "missed", "--loop", f"nx3-{_M1U}", expect_rc=0)
    r = run(v, "loop", "next", f"nx3-{_M1U}", "--json", "--spec", str(spec), "--repo", str(v.parent))
    d = _j.loads(r.stdout)
    check("cap-reached", d["phase"] == "cap-reached" and r.returncode == 1)
    # ── 工具鏈補強十件 #6:結案方式進治理帳,gov --stats 算人裁放行率 ──
    glog = v.parent / ".governance-log.jsonl"
    gtxt = glog.read_text(encoding="utf-8") if glog.exists() else ""
    check("★converged 進治理帳(gate=design-loop)★", '"gate": "design-loop"' in gtxt and '"converged"' in gtxt and f"nx-{_M1U}" in gtxt, gtxt[-400:])
    check("★cap-reached 進治理帳★", '"cap-reached"' in gtxt and f"nx3-{_M1U}" in gtxt, gtxt[-400:])
    rg = run(v, "gov", "--stats", "--since", "9999")
    check("★gov --stats 印人裁放行:1 個過關、1 個達上限★", "閘過了 1 個" in rg.stdout and "人裁放行) 1 個" in rg.stdout, rg.stdout)
    # min-seats:panel 同席灌筆不計——high 定錨,同一 auditor 5 筆
    for i in range(5):
        run(v, "canary", "record", "caught", "--loop", f"nx4-{_M1U}", "--round", "r1", "--auditor", "same",
            "--severity", "clean", "--findings", "0", "--capture-counts", "1",
            "--reviewed", h, "--spec", str(spec), "--tier", "high",
            "--report", _sevrep(v.parent), expect_rc=0)
    r = run(v, "loop", "status", f"nx4-{_M1U}", "--panel", "--min-seats", "5", "--spec", str(spec), "--repo", str(v.parent))
    check("同席灌筆 min-seats FAIL", r.returncode == 1 and "席" in r.stdout)


def t_m1_codeloop_r1_fixes():
    """code-loop 補審 r1 折入(loop機械脊椎M1包):cluster 路徑轉發/tier-格式衝突 rc2/
    light 空 auditor 不計席/light 席數委派/panel+light 成本區。"""
    print("t_m1_codeloop_r1_fixes")
    v = mkvault()
    spec = v / "Projects" / "cspec.md"
    spec.write_text("c spec\n", encoding="utf-8")
    h = _sha256_of(spec)
    # 1. cluster 模式不得繞過 min-seats/G3:同席 2 筆 caught+clusters 無 disputed,無 hash
    for i in range(2):
        run(v, "canary", "record", "caught", "--loop", f"cl-{_M1U}", "--round", "r1", "--auditor", "same",
            "--severity", "clean", "--findings", "0", "--report", _sevrep(v.parent),
            *(["--clusters", "x=resolved"] if i == 0 else []), expect_rc=0)
    r = run(v, "loop", "status", f"cl-{_M1U}", "--panel", "--min-seats", "5", "--spec", str(spec), "--repo", str(v.parent))
    check("cluster 模式 min-seats/G3 不被繞過", r.returncode == 1 and ("席" in r.stdout or "hash" in r.stdout or "綁" in r.stdout), r.stdout[-200:])
    # 2. tier=high 定錨但記錄為 legacy 格式(漏 --round) → next rc2 格式衝突,不得走鬆閘。
    #    寫側現在就擋這種記法(記帳與迴圈工具小修_計劃 輪次一條規則),所以舊帳列直接寫進帳檔,只測讀側對舊帳的守衛
    r = run(v, "canary", "record", "caught", "--report", _sevrep(v.parent), "--loop", f"tf-{_M1U}", "--severity", "clean", "--findings", "0",
            "--reviewed", h, "--spec", str(spec), "--tier", "high")
    check("寫側:high 漏 --round 記不進", r.returncode == 2 and "--round" in r.stderr, f"rc={r.returncode} {r.stderr[-200:]}")
    import json as _j
    with open(v.parent / ".canary-log.jsonl", "a", encoding="utf-8") as f:
        f.write(_j.dumps({"ts": "2026-10-01T10:00:00+08:00", "kind": "caught", "auditor": "", "token": f"CANARY-tf{_M1U}", "note": "",
                          "loop": f"tf-{_M1U}", "severity": "clean", "findings": 0, "reviewed_sha256": h,
                          "spec_path": "Projects/cspec.md", "tier": "high"}, ensure_ascii=False) + "\n")
    r = run(v, "loop", "next", f"tf-{_M1U}", "--spec", str(spec), "--repo", str(v.parent))
    check("high 定錨+legacy 格式 → rc2(講輪次對不上)", r.returncode == 2 and "--round" in (r.stdout + r.stderr), f"rc={r.returncode} {(r.stdout + r.stderr)[-200:]}")
    # 3. light 空 auditor 不計席:無 --auditor 的 caught 乾淨輪,min-seats=1 應 FAIL
    run(v, "canary", "record", "caught", "--loop", f"la-{_M1U}", "--severity", "clean", "--findings", "0",
        "--reviewed", h, "--spec", str(spec), expect_rc=0)
    r = run(v, "loop", "status", f"la-{_M1U}", "--light", "--gate", "--min-seats", "1", "--spec", str(spec), "--repo", str(v.parent))
    check("light 空 auditor 不計席 FAIL", r.returncode == 1 and "席" in r.stdout, r.stdout[-150:])
    # 4. next 對 light 委派 min_seats=1:同上帳但經 next(缺 auditor 不得 converged)
    run(v, "canary", "record", "caught", "--loop", f"ln-{_M1U}", "--severity", "clean", "--findings", "0",
        "--reviewed", h, "--spec", str(spec), "--tier", "light", expect_rc=0)
    r = run(v, "loop", "next", f"ln-{_M1U}", "--json", "--spec", str(spec), "--repo", str(v.parent))
    d = _j.loads(r.stdout)
    check("next light 委派席數(缺 auditor 不 converged)", d["phase"] != "converged", r.stdout[:150])
    # 5. panel 與 light 路徑也印成本區
    for a in ("p1", "p2"):
        run(v, "canary", "record", "caught", "--loop", f"cp-{_M1U}", "--round", "r1", "--auditor", a,
            "--severity", "clean", "--findings", "0", "--tokens", "100", "--report", _sevrep(v.parent),
            *(["--capture-counts", "1"] if a == "p1" else []), expect_rc=0)
    r = run(v, "loop", "status", f"cp-{_M1U}", "--panel")
    check("panel 路徑印成本區", "成本" in r.stdout, r.stdout[-150:])
    run(v, "canary", "record", "caught", "--report", _sevrep(v.parent), "--loop", f"cli-{_M1U}", "--severity", "clean", "--findings", "0",
        "--reviewed", h, "--spec", str(spec), "--auditor", "solo", "--tokens", "50", expect_rc=0)
    r = run(v, "loop", "status", f"cli-{_M1U}", "--light", "--gate", "--spec", str(spec), "--repo", str(v.parent))
    check("light 路徑印成本區", "成本" in r.stdout, r.stdout[-150:])


def t_m1_codeloop_r2_fixes():
    """code-loop 補審 r2 折入:G3 OSError rc2 對稱/next 損壞守衛/legacy gate min-seats。"""
    print("t_m1_codeloop_r2_fixes")
    v = mkvault()
    spec = v / "Projects" / "r2spec.md"
    spec.write_text("r2\n", encoding="utf-8")
    h = _sha256_of(spec)
    # 1. panel/light 對 --spec 不可讀 → rc2(非 rc1;與 legacy G1 對稱)
    run(v, "canary", "record", "caught", "--loop", f"os-{_M1U}", "--severity", "clean", "--findings", "0",
        "--auditor", "a1", "--report", _sevrep(v.parent), "--reviewed", h, "--spec", str(spec), expect_rc=0)
    r = run(v, "loop", "status", f"os-{_M1U}", "--light", "--gate", "--spec", str(v / "Projects"), "--repo", str(v.parent))
    check("light --spec 目錄 rc2", r.returncode == 2, f"rc={r.returncode}")
    for a in ("a1", "a2"):
        run(v, "canary", "record", "caught", "--loop", f"osp-{_M1U}", "--round", "r1", "--auditor", a,
            "--severity", "clean", "--findings", "0", "--capture-counts", "1",
            "--reviewed", h, "--spec", str(spec), "--report", _sevrep(v.parent), expect_rc=0)
    r = run(v, "loop", "status", f"osp-{_M1U}", "--panel", "--spec", str(v / "Projects"), "--repo", str(v.parent))
    check("panel --spec 目錄 rc2", r.returncode == 2, f"rc={r.returncode}")
    # 2. next 缺 --spec 也要跑帳本損壞守衛:round r1→r2→r1 非連續
    for rid in ("r1", "r2", "r1"):
        run(v, "canary", "record", "caught", "--loop", f"cor-{_M1U}", "--round", rid, "--auditor", "x",
            "--severity", "clean", "--findings", "0", "--tier", "standard",
            "--report", _sevrep(v.parent), expect_rc=0)
    r = run(v, "loop", "next", f"cor-{_M1U}")
    check("next 損壞帳 rc2(缺 --spec 也擋)", r.returncode == 2, f"rc={r.returncode}")
    # 3. legacy gate 消費 --min-seats(無 auditor → 席數不足 FAIL)
    for i in range(2):
        run(v, "canary", "record", "caught", "--loop", f"lm-{_M1U}", "--severity", "clean", "--findings", "0",
            "--reviewed", h, "--spec", str(spec), expect_rc=0)
    r = run(v, "loop", "status", f"lm-{_M1U}", "--need", "2", "--gate", "--min-seats", "1",
            "--spec", str(spec), "--repo", str(v.parent))
    check("legacy gate min-seats 生效", r.returncode == 1 and "席" in r.stdout, r.stdout[-150:])
    # r3 折入:逐輪驗非空(一有一空不得以聯集過)
    run(v, "canary", "record", "caught", "--report", _sevrep(v.parent, "minor", 1), "--loop", f"lw-{_M1U}", "--severity", "minor", "--findings", "1",
        "--auditor", "solo", "--reviewed", h, "--spec", str(spec), expect_rc=0)
    run(v, "canary", "record", "caught", "--loop", f"lw-{_M1U}", "--severity", "clean", "--findings", "0",
        "--reviewed", h, "--spec", str(spec), expect_rc=0)   # 第二輪空席
    r = run(v, "loop", "status", f"lw-{_M1U}", "--need", "2", "--gate", "--min-seats", "1",
            "--spec", str(spec), "--repo", str(v.parent))
    check("legacy 一有一空逐輪驗 FAIL", r.returncode == 1 and "席" in r.stdout, r.stdout[-150:])
    # r3 折入:--min-seats 非正整數 rc2
    r = run(v, "loop", "status", f"lw-{_M1U}", "--need", "2", "--gate", "--min-seats", "-1",
            "--spec", str(spec), "--repo", str(v.parent))
    check("min-seats 負值 rc2", r.returncode == 2, f"rc={r.returncode}")


def t_show():
    """show 讀取入口(Projects/lumos-show讀取入口_計劃 八項):找到全文/找不到 rc2/--body-only/
    模糊名沿 env.find/唯讀(節點檔不變,usage-log 為預期副作用)/派發組迴歸/重開檔失敗 rc2 無
    traceback/無 frontmatter 檔 --body-only 印整檔。"""
    print("t_show")
    v = mkvault()
    write(v, "Systems/秀測試.md", "type: system\nstatus: done", "# 秀測試\nbody-內文-唯一標記\n")
    # 1. 找到 → rc0、含 frontmatter --- 與 body 標題行
    r = run(v, "show", "秀測試", expect_rc=0)
    check("show 找到 rc0 含 frontmatter", r.stdout.startswith("---") and "type: system" in r.stdout)
    check("show 含 body 標題行", "# 秀測試" in r.stdout and "body-內文-唯一標記" in r.stdout)
    # 2. 找不到 → stderr 訊息 + rc2
    r = run(v, "show", "不存在的節點名", expect_rc=2)
    check("show 找不到 rc2+stderr", "找不到叫" in r.stderr)
    # 3. --body-only → 無 frontmatter 鍵行、有 body
    r = run(v, "show", "秀測試", "--body-only", expect_rc=0)
    check("body-only 無 frontmatter 鍵行", "type: system" not in r.stdout and not r.stdout.startswith("---"))
    check("body-only 含 body", "body-內文-唯一標記" in r.stdout)
    # 4. 模糊名(同名多篇)沿 env.find:stderr 警告、取第一篇、rc0
    write(v, "Projects/秀測試.md", "type: project\nstatus: doing", "# 秀測試P\n")
    r = run(v, "show", "秀測試", expect_rc=0)
    check("模糊名沿 env.find(警告+取第一)", "同名筆記" in r.stderr and r.returncode == 0)
    # 5. 唯讀:節點檔內容不變(usage-log append 為預期副作用,不斷言其無)
    p = v / "Systems" / "秀測試.md"
    before = p.read_bytes()
    run(v, "show", "Systems/秀測試", expect_rc=0)
    check("唯讀:節點檔不變", p.read_bytes() == before)
    # 6. 派發組迴歸:context 照常
    r = run(v, "context", "Systems/秀測試", expect_rc=0)
    check("派發組迴歸 context 不受影響", "Systems/秀測試" in r.stdout)
    # 7. 重開檔失敗:vault 載入後檔案消失 → rc2 無 traceback
    #    (load_vault 在 CLI 進程內先掃;要模擬「解析成功但重開失敗」,用 symlink 指向不存在目標——
    #     rglob 掃得到、read_text 會炸;load_vault 容忍(lint 記讀檔失敗)但 rel 仍可解析)
    broken = v / "Systems" / "斷鏈.md"
    broken.symlink_to(v / "Systems" / "不存在的目標檔.md")
    r = run(v, "show", "斷鏈")
    check("重開檔失敗 rc2", r.returncode == 2, f"rc={r.returncode}")
    check("重開檔失敗 stderr 無 traceback", "讀不到" in r.stderr and "Traceback" not in r.stderr, r.stderr[:120])
    # 8. 無 frontmatter 檔 --body-only → 印整檔
    (v / "Systems" / "裸檔.md").write_bytes("# 裸檔標題\n純內文無fm\n".encode("utf-8"))
    r = run(v, "show", "裸檔", "--body-only", expect_rc=0)
    check("無 frontmatter --body-only 印整檔", "# 裸檔標題" in r.stdout and "純內文無fm" in r.stdout)


def t_docs_enumeration_drift():
    """文件裡的「手寫列舉/數字」對機械事實的漂移守衛(2026-07-29 使用者指出:
    有守衛的當場被咬住、沒守衛的全漏 → 把守衛面從命令數推廣到三類散落事實)。
    通則:凡文件宣稱一個可從碼機械推導的清單/數字,就該有一條這樣的測試。"""
    _need_src("skills/lumos-project-notes")
    import re as _re
    from pathlib import Path as _P
    root = _P(__file__).resolve().parent.parent
    src = (root / "scripts" / "lumos").read_text(encoding="utf-8")

    # ① 治理帳數:cmd_gov 實際 load() 幾支 vs 文件/docstring 宣稱
    _g0 = src.index("def cmd_gov(")
    gov_body = src[_g0:src.index("\ndef ", _g0 + 1)]   # 整個函式(原本寫死 6000 字,讀端轉換多幾行就把第 6 個 load 擠出去;修正關卡第0步推送前全套抓到)
    n_sources = len(_re.findall(r"^\s*load\(", gov_body, _re.M))
    zh = "零一二三四五六七八九十"
    claimed = set(_re.findall(r"彙整([一二三四五六七八九十])帳", src))
    claimed |= set(_re.findall(r"讀([一二三四五六七八九十])個本機 JSONL",
                               (root / "README.md").read_text(encoding="utf-8")))
    check("治理帳數:文件宣稱 vs cmd_gov 實際 load 數",
          claimed == {zh[n_sources]}, f"claim={claimed} actual={n_sources}({zh[n_sources]})")

    # ② guard kill verdict 值域:碼裡實際會寫出的 verdict vs reference.md 列舉
    kill_body = src[src.index("def cmd_guard_kill("):src.index("def cmd_guard_audit(")]
    # 抽取要涵蓋三元式:`verdict = "a" if c else "b"` 用舊 regex 只會抓到 "a",
    # 於是 killed_unattributed 整個從值域裡蒸發(2026-07-29:守衛的尺第二次被抓到在漂)。
    # 作法:先取所有 `verdict = <右式>` 整行,再把該行**全部**字串字面量收進來。
    verdicts = set()
    for rhs in _re.findall(r"^\s*verdict\s*=\s*(.+)$", kill_body, _re.M):
        verdicts |= set(_re.findall(r'"([a-z_]+)"', rhs))
    verdicts |= set(_re.findall(r'"verdict": "([a-z_]+)"', kill_body))
    ref = (root / "skills" / "lumos-project-notes" / "reference.md").read_text(encoding="utf-8")
    kill_sec = ref[ref.index("lumos guard kill-add"):ref.index("lumos guard kill-add") + 2000]
    missing = sorted(v for v in verdicts if v not in kill_sec)
    check("kill verdict 值域:碼有的 reference.md 都列了", not missing, f"未列: {missing}")
    # ②b **圖譜節點同受守衛**——只守 skill reference 的舊寫法,讓 Systems/guard-kill.md 一路留著
    # 舊六態與「timed_out 歸 killed」,造出「圖譜錯、code 對」的活例(2026-07-29 外審實錘)。
    gk = root / "docs" / "lumos-toolchain-knowledge" / "Systems" / "guard-kill.md"
    if gk.exists():
        gk_text = gk.read_text(encoding="utf-8")
        gk_missing = sorted(v for v in verdicts if v not in gk_text)
        check("kill verdict 值域:碼有的 Systems/guard-kill.md 都列了",
              not gk_missing, f"未列: {gk_missing}")
        # 態數宣稱也從碼推導(非硬編「七」):文件若寫「N態」而 N≠碼裡的 verdict 數即漂移。
        # 「舊六態」這種標明已作廢的歷史註記合法 → 負向預查排除「舊」。
        want = "零一二三四五六七八九十"[len(verdicts)]
        bad = sorted(set(_re.findall(r"(?<!舊)([一二三四五六七八九十])態", gk_text)) - {want})
        check(f"Systems/guard-kill.md 態數宣稱=碼實際({want}態)",
              not bad, f"文件另寫: {bad}態")

    # ③ Claude hook 生命週期對稱:註冊(HOOK_ENTRIES) ⟺ 複製白名單(_GLOBAL_CLAUDE_HOOKS)
    merge = (root / "scripts" / "merge-claude-settings.py").read_text(encoding="utf-8")
    registered = set(_re.findall(r'_hook_cmd\("([\w.-]+)"\)', merge))
    wl = _re.search(r"_GLOBAL_CLAUDE_HOOKS = \(([^)]*)\)", src)
    copied = set(_re.findall(r'"([\w.-]+)"', wl.group(1) if wl else ""))
    # **雙向**等價,不是單向包含:舊寫法只驗 registered ⊆ copied,「複製了卻沒註冊」的幽靈 hook
    # 照樣過(裝進機器、永不觸發、無人知道它死著)——2026-07-29 外審實錘。
    check("hook 生命週期對稱:註冊的都在複製白名單裡",
          registered <= copied, f"註冊未複製(會被 _prune_dangling 剪掉): {sorted(registered - copied)}")
    # 底線開頭的是被鉤子匯入的共用模組(_hookevent、_hookshared),要複製但本身不是鉤子、不註冊;
    # 以前 _hookevent 能過是因為它排在白名單裡第一個半形右括號之後、正規式讀不到,不是這裡認得共用模組(2026-11-07 推送閘)
    copied_hooks = {c for c in copied if not c.startswith("_")}
    check("hook 生命週期對稱:前置 排除共用模組後仍有鉤子可比(不是整份被濾空)",
          len(copied_hooks) >= 5 and "check-graph-sync.py" in copied_hooks, sorted(copied_hooks))
    check("hook 生命週期對稱:複製白名單裡的鉤子都有註冊",
          copied_hooks <= registered, f"複製未註冊(幽靈 hook,永不觸發): {sorted(copied_hooks - registered)}")
    for name in sorted(registered | copied):
        check(f"hook 檔存在: {name}", (root / "scripts" / "hooks" / "claude" / name).exists(), "")


def _docs_command_count_claims(text):
    """文件裡宣稱頂層命令數的寫法 → 數字集合。2026-10-15 補「N 個指令的總目錄」(reference.md 介紹 commands/INDEX.md 那句,
    原本守衛認不到;Projects/筆記指令健檢與規格閘小修_計劃 S34)。"""
    import re as _re
    return set(_re.findall(r"(\d+) 個頂層命令", text)) | set(
        _re.findall(r"(\d+) top-level (?:commands|subcommands)", text)) | set(
        _re.findall(r"(\d+) 是頂層命令數", text)) | set(_re.findall(r"(\d+) 個指令的總目錄", text))


def t_docs_command_count():
    """文件宣稱的頂層命令數 vs argparse 實數(2026-07-29 外審實錘:ARCHITECTURE 曾停在 44)。"""
    _need_src("skills/lumos-project-notes")
    import re as _re
    from pathlib import Path as _P
    import subprocess as _sp
    root = _P(__file__).resolve().parent.parent
    # 真值取自 **argparse 自己**(`--help` 的 choices),不是對原始碼做 regex 近似:
    # 舊 regex 漏掉迴圈註冊的 links/backlinks,把真數 53 算成 51——**守衛的尺自己在漂**,
    # 於是三份文件寫 51 反而「全綠」(2026-07-29)。reference.md 早寫明「--help 為現行權威」。
    _h = _sp.run([sys.executable, str(root / "scripts" / "lumos"), "--help"],
                 capture_output=True, text=True, timeout=60).stdout
    _m = _re.search(r"\{([a-z0-9,\-]+)\}", _h)
    actual = len(set(_m.group(1).split(","))) if _m else 0
    check("命令數真值取自 --help choices(非原始碼 regex)", actual > 40, f"actual={actual}")
    # 掃**全部活文件**而非手維護清單——固定三檔的舊寫法正是 AGENTS.md(44)與
    # skills/…/reference.md(49)同時漂移卻全綠的原因(2026-07-29 外審實錘)。
    # 排除:外審歸檔(逐字歷史紀錄,不得回改)、圖譜(決策條目會引述當時數字)、.git。
    # golden/ 是凍結語料(過去 loop 的 spec 快照,replay 校準用),與外審歸檔同性質:歷史不得回改。
    # l4-audit/ 是自足性審計的逐節點證據(claims/verify 檔,2026-08-21 起),引用的數字是
    # 「審計當下或歷史快照」的值——同樣不得為了過守衛回改證據。
    # review-reports/ 是 loop 留痕(席報告/快照的 sha256 記在 canary 帳,disposal/panel 閘會重驗——
    # 回改=打斷留痕驗證,實錘:2026-08-25 62→63 時兩份舊席報告已被帳綁死);audits/ 是審計當下的證據快照。
    # 兩者與外審歸檔同性質:歷史不得回改,命令數過期屬正常。
    # ★.claude/worktrees/ 要排掉★(2026-09-08):同工作區裡開的 git worktree 會在 repo 目錄底下
    # 放一整份副本,rglob 掃到它就把「另一條分支的舊文件」當成本 repo 的文件來對帳,
    # 合併當下這支必紅——而那不是漂移,是掃錯地方。
    skip = ("governance/external-reviews/", "governance/golden/", "governance/l4-audit/",
            "governance/review-reports/", "governance/audits/",
            "-knowledge/", "/.git/", "node_modules/", ".claude/worktrees/")
    scanned = 0
    for p in sorted(root.rglob("*.md")):
        rel = p.relative_to(root).as_posix()
        if any(s.strip("/") in rel for s in skip):
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        nums = _docs_command_count_claims(text)  # 換措辭逃法實例:ARCHITECTURE 曾寫「53 是頂層命令數」躲過本守衛(2026-08-24);
        # ★第四次換措辭逃掉★(2026-09-12):英文版指令參考寫的是 `top-level subcommands`,
        # 少了 sub 就對不上,於是它停在 67、中文版寫 70、真值 70,三個數字並存沒人紅。
        # 這裡把 subcommands 也收進來;同時新增 t_docs_dont_hardcode_command_count,
        # 讓對外文件乾脆不准寫死這個數字——第四次靠補措辭續命,說明白名單這條路本身在漏。
        if not nums:
            continue
        scanned += 1
        check(f"{rel} 命令數與 argparse 同步",
              nums == {str(actual)}, f"claim={nums} actual={actual}")
    # 門檻從 4 降到 3(2026-09-12):兩份對外指令參考刻意不再寫死這個數字(改成「七十來個」),
    # 由 t_docs_dont_hardcode_command_count 反向擋住它們再寫回來。剩下三份是給開發者看的
    # 架構與參考文件,那裡講清楚規模有用,而且有本守衛盯著,所以保留數字。
    # 門檻從 3 降到 2(2026-09-25 prompt 稽核):AGENTS.md 是每個 Codex 會談都讀的指示檔,
    # 寫死的數字會過期(`lumos --help` 自己也這樣說),拿掉了;由 t_docs_dont_hardcode_command_count
    # 把 AGENTS.md 收進反向守衛,擋它再寫回來。剩兩份是給開發者看的架構與參考文件。
    check("命令數守衛真的掃到活文件(>=2 份)", scanned >= 2, f"scanned={scanned}")


def t_lint_decisions_structure():
    """lint 抓 decisions 結構壞損:id 被吞進 content block(外審實錘型)/entry 非 dict。"""
    v = mkvault()
    # 壞型一:id 縮排進 content 首行(sibling 被吞)
    write(v, "Systems/BadDec.md", """type: system
summary: |-
  KEY:x
decisions:
  - content: |-
    id: d1
      吞掉的內容""", "# b\n")
    r = run(v, "lint", "BadDec")
    check("lint 抓 id-吞進-content", r.returncode != 0 and "decisions" in r.stdout + r.stderr,
          f"{r.returncode} {r.stdout[:150]}")
    # 壞型二:entry 是純字串
    write(v, "Systems/BadDec2.md", """type: system
summary: |-
  KEY:x
decisions:
  - 只是一句話""", "# b\n")
    r = run(v, "lint", "BadDec2")
    check("lint 抓 decisions entry 非 dict", r.returncode != 0
          and "decisions" in r.stdout + r.stderr, f"{r.returncode} {r.stdout[:150]}")
    # 好型:正常結構不誤報
    write(v, "Systems/GoodDec.md", """type: system
summary: |-
  KEY:x
decisions:
  - id: d1
    content: |-
      正常內容
    decided: 2026-07-29""", "# g\n")
    r = run(v, "lint", "GoodDec")
    check("lint 正常 decisions 不誤報", r.returncode == 0, f"{r.returncode} {r.stdout[:150]}")


def _mk_ci_env(gh_body, declare_ci=True, workflow=None):
    """合成 git repo + vault + 假 gh(PATH 攔截) + .lumos/config.json 的 ci 宣告。"""
    import json as _json
    import os as _os
    import subprocess as _sp
    root = Path(tempfile.mkdtemp(prefix="gctl-ci-"))
    def g(*a):
        _sp.run(["git", "-C", str(root), *a], capture_output=True, text=True)
    g("init", "-q"); g("config", "user.email", "t@t"); g("config", "user.name", "t")
    (root / "a.txt").write_text("x", encoding="utf-8")
    g("add", "-A"); g("commit", "-qm", "init")
    g("remote", "add", "origin", "https://github.com/acme/demo.git")
    v = root / "docs" / "kg-knowledge"
    (v / "Systems").mkdir(parents=True); (v / "MOC").mkdir()
    (v / "MOC" / "i.md").write_text("---\ntype: moc\n---\n", encoding="utf-8")
    (root / ".lumos").mkdir(exist_ok=True)
    cfg = {}
    if declare_ci:
        cfg["ci"] = {} if workflow is None else {"workflow": workflow}
    (root / ".lumos" / "config.json").write_text(_json.dumps(cfg), encoding="utf-8")
    binp = root / "fakebin"; binp.mkdir()
    gh = binp / "gh"
    gh.write_text(gh_body, encoding="utf-8")
    gh.chmod(0o755)
    env = dict(_os.environ)
    env["PATH"] = f"{binp}:{env['PATH']}"
    return root, v, env


def _ci_run(root, v, env, *args):
    import subprocess as _sp
    return _sp.run([sys.executable, GRAPHCTL, "--vault", str(v), *args],
                   cwd=str(root), capture_output=True, text=True, env=env, timeout=120)


_GH_STUB_HEAD = """#!/usr/bin/env python3
import json, sys, os, pathlib
state = pathlib.Path(os.environ.get("GH_STATE", "/tmp/gh-state"))
n = int(state.read_text()) if state.exists() else 0
state.write_text(str(n + 1))
args = sys.argv[1:]
"""


def t_ci_wait():
    """[S1] ci-wait:綠/紅/no-run/逾時/聚合早退/多run輸出/總開關/fail-open。"""
    import json as _json
    import os as _os
    sha_stub = (
        "\nif args[:2] == [\"run\", \"list\"]:\n"
        "    runs = RUNS_FIRST if n == 0 else RUNS_LATER\n"
        "    print(json.dumps(runs))\n"
        "    sys.exit(0)\n"
        "if args[:2] == [\"run\", \"view\"]:\n"
        "    if \"--log-failed\" in args:\n"
        "        print(chr(10).join(['build' + chr(9) + 'test'] * 60)); sys.exit(0)\n"
        "    print(json.dumps({\"jobs\": [{\"name\": \"build\", \"steps\": ["
        "{\"name\": \"Full test suite\", \"conclusion\": \"failure\"}]}]})); sys.exit(0)\n"
        "sys.exit(0)\n"
    )
    def stub(first, later=None):
        return (_GH_STUB_HEAD + f"RUNS_FIRST = {first!r}\nRUNS_LATER = {(later if later is not None else first)!r}\n"
                .replace("'", '"') + sha_stub)

    green = [{"databaseId": 1, "attempt": 1, "status": "completed", "conclusion": "success",
              "displayTitle": "ok", "url": "u1", "workflowName": "CI"}]
    red = [{"databaseId": 2, "attempt": 1, "status": "completed", "conclusion": "failure",
            "displayTitle": "bad", "url": "u2", "workflowName": "CI"}]

    # 綠
    root, v, env = _mk_ci_env(stub(green))
    _os.environ["GH_STATE"] = str(root / "st1"); env["GH_STATE"] = str(root / "st1")
    r = _ci_run(root, v, env, "ci-wait", "--json")
    check("ci-wait 綠 rc0", r.returncode == 0, f"{r.returncode} {r.stdout[:200]} {r.stderr[:200]}")
    d = _json.loads(r.stdout.strip().splitlines()[-1])
    check("綠 verdict/runs 陣列", d["verdict"] == "green" and isinstance(d["runs"], list)
          and len(d["runs"]) == 1, d)
    log = v.parent / ".ci-log.jsonl"
    check("寫帳", log.exists() and "success" in log.read_text(encoding="utf-8"), "")

    # 紅 → rc1 + 失敗步驟(取自 jobs JSON) + log 尾段
    root, v, env = _mk_ci_env(stub(red))
    env["GH_STATE"] = str(root / "st2")
    r = _ci_run(root, v, env, "ci-wait", "--json")
    check("ci-wait 紅 rc1", r.returncode == 1, f"{r.returncode} {r.stdout[:200]}")
    d = _json.loads(r.stdout.strip().splitlines()[-1])
    check("紅 verdict + failed_step 取自 jobs", d["verdict"] == "red"
          and "Full test suite" in (d["runs"][0].get("failed_step") or ""), d)

    # 聚合:一綠一紅 → 任一紅即紅、早退
    both = green + red
    root, v, env = _mk_ci_env(stub(both))
    env["GH_STATE"] = str(root / "st3")
    r = _ci_run(root, v, env, "ci-wait", "--json")
    d = _json.loads(r.stdout.strip().splitlines()[-1])
    check("聚合 任一紅即紅", r.returncode == 1 and d["verdict"] == "red", f"{r.returncode} {d}")

    # no-run 快速路徑(不等滿 timeout)
    root, v, env = _mk_ci_env(stub([]))
    env["GH_STATE"] = str(root / "st4")
    import time as _t
    t0 = _t.time()
    r = _ci_run(root, v, env, "ci-wait", "--json", "--timeout", "60", "--grace", "1")
    d = _json.loads(r.stdout.strip().splitlines()[-1])
    check("no-run rc0 + verdict", r.returncode == 0 and d["verdict"] == "no-run", f"{r.returncode} {d}")
    # wall-ok 逾時 正常5 壞了60:沒走快速路徑會等滿 --timeout 60
    check("no-run 不白等(<30s)", _t.time() - t0 < 30, f"{_t.time()-t0:.0f}s")

    # 逾時:恆 in_progress
    inprog = [{"databaseId": 3, "attempt": 1, "status": "in_progress", "conclusion": None,
               "displayTitle": "run", "url": "u3", "workflowName": "CI"}]
    root, v, env = _mk_ci_env(stub(inprog))
    env["GH_STATE"] = str(root / "st5")
    r = _ci_run(root, v, env, "ci-wait", "--json", "--timeout", "1")
    d = _json.loads(r.stdout.strip().splitlines()[-1])
    check("逾時 rc0 + verdict=timeout", r.returncode == 0 and d["verdict"] == "timeout", f"{r.returncode} {d}")

    # 總開關:未宣告 ci 區塊 → 完全不跑
    root, v, env = _mk_ci_env(stub(red), declare_ci=False)
    env["GH_STATE"] = str(root / "st6")
    r = _ci_run(root, v, env, "ci-wait", "--json")
    check("總開關 未宣告 rc0 不跑", r.returncode == 0, f"{r.returncode} {r.stdout[:150]}")
    check("總開關 未宣告 不寫帳", not (v.parent / ".ci-log.jsonl").exists(), "")
    d = _json.loads(r.stdout.strip().splitlines()[-1])
    check("總開關 verdict=disabled", d["verdict"] == "disabled", d)

    # fail-open:gh 缺席(PATH 只放 git,確保 gh 找不到而 git 還在)
    root, v, env = _mk_ci_env(stub(green))
    _onlygit = root / "onlygit"; _onlygit.mkdir()
    import shutil as _sh
    _gitbin = _sh.which("git")
    if _gitbin:
        (_onlygit / "git").symlink_to(_gitbin)
    env["PATH"] = str(_onlygit)
    r = _ci_run(root, v, env, "ci-wait", "--json")
    d = _json.loads(r.stdout.strip().splitlines()[-1])
    check("gh 缺席 fail-open rc0+JSON", r.returncode == 0 and d["verdict"] == "unavailable", f"{r.returncode} {d}")

    # 去重:同 run 同 attempt 同 conclusion 連跑兩次 → 帳一筆
    root, v, env = _mk_ci_env(stub(green))
    env["GH_STATE"] = str(root / "st7")
    _ci_run(root, v, env, "ci-wait")
    _ci_run(root, v, env, "ci-wait")
    lines = [l for l in (v.parent / ".ci-log.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    check("去重 同 run/attempt/conclusion 只一筆", len(lines) == 1, lines)

    # --repo-dir 非目錄 rc2
    r = _ci_run(root, v, env, "ci-wait", "--repo-dir", str(root / "nope"))
    check("--repo-dir 非目錄 rc2", r.returncode == 2, str(r.returncode))

    # ── 假綠:completed 但非成功的 conclusion 不得判綠(2026-07-29 外審實錘) ──
    # 舊碼是「全 completed 且無紅 → green」的二分,cancelled/action_required/stale
    # 與任何未知未來值都會被靜默判綠。計劃 [S1] 矩陣本來就寫了三分類,實作漏跟。
    for concl in ("cancelled", "action_required", "stale", "some_future_value"):
        rows = [{"databaseId": 9, "attempt": 1, "status": "completed", "conclusion": concl,
                 "displayTitle": "x", "url": "u9", "workflowName": "CI"}]
        root, v, env = _mk_ci_env(stub(rows))
        env["GH_STATE"] = str(root / f"stu-{concl}")
        r = _ci_run(root, v, env, "ci-wait", "--json", "--grace", "0")
        d = _json.loads(r.stdout.strip().splitlines()[-1])
        check(f"conclusion={concl} 不得判綠", d["verdict"] == "undetermined", d)
        check(f"conclusion={concl} rc0(不進修復路徑)", r.returncode == 0, str(r.returncode))

    # 混合:一支 success 一支 cancelled → 整體未定(不能被那支綠的蓋過去)
    mixed = green + [{"databaseId": 10, "attempt": 1, "status": "completed",
                      "conclusion": "cancelled", "displayTitle": "x", "url": "u10",
                      "workflowName": "Lint"}]
    root, v, env = _mk_ci_env(stub(mixed))
    env["GH_STATE"] = str(root / "stmix")
    r = _ci_run(root, v, env, "ci-wait", "--json", "--grace", "0")
    d = _json.loads(r.stdout.strip().splitlines()[-1])
    check("一綠一 cancelled → 未定不判綠", d["verdict"] == "undetermined", d)

    # ── 紅燈證據必須進**文字**輸出(不是只塞 --json) ──
    # 外審實錘:README/skill/計劃都承諾會印失敗步驟+log,實作只進 json,
    # 人跑 `lumos ci-wait` 只看得到「紅」跟一個網址,拿不到任何可修的線索。
    root, v, env = _mk_ci_env(stub(red))
    env["GH_STATE"] = str(root / "sttext")
    r = _ci_run(root, v, env, "ci-wait")          # 注意:不帶 --json
    check("紅燈文字輸出含失敗步驟", "Full test suite" in r.stdout, r.stdout[:300])
    check("紅燈文字輸出含 log 尾段", "log 尾段" in r.stdout and "build" in r.stdout,
          r.stdout[:300])
    check("紅燈文字輸出 rc1", r.returncode == 1, str(r.returncode))
    # 綠燈不該噴這些噪音
    root, v, env = _mk_ci_env(stub(green))
    env["GH_STATE"] = str(root / "sttext2")
    r = _ci_run(root, v, env, "ci-wait")
    check("綠燈文字輸出無失敗步驟噪音", "失敗步驟" not in r.stdout, r.stdout[:200])


def t_ci_status_and_gov():
    """[S3] ci-status 唯讀不打網路 + gov 第 7 源(含總開關)。"""
    import json as _json
    stub = _GH_STUB_HEAD + "sys.exit(9)\n"   # 一旦被呼叫就失敗
    root, v, env = _mk_ci_env(stub)
    log = v.parent / ".ci-log.jsonl"
    log.write_text(_json.dumps({
        "ts": "2026-07-29T10:00:00+08:00", "run_id": 7, "attempt": 1, "sha": "abc1234",
        "branch": "main", "workflow": "CI", "conclusion": "failure", "title": "bad",
        "url": "u", "failed_step": "build/test", "dedup_key": "7:1:failure"},
        ensure_ascii=False) + "\n", encoding="utf-8")
    r = _ci_run(root, v, env, "ci-status", "--json")
    check("ci-status 不呼叫 gh(rc0)", r.returncode == 0, f"{r.returncode} {r.stderr[:150]}")
    d = _json.loads(r.stdout.strip().splitlines()[-1])
    check("ci-status 讀帳", d.get("conclusion") == "failure" and d.get("sha") == "abc1234", d)
    r = _ci_run(root, v, env, "ci-status")
    check("ci-status 文字含檢查時刻", "2026-07-29" in r.stdout, r.stdout[:150])
    # 「檔尾最後一筆」≠「最新結論」:同 sha 多支 workflow 各一筆,綠的排在紅的後面時
    # 舊碼只讀最後一筆 → 報綠(與 SessionStart hook 早先修過的同型假綠,2026-07-29 補齊)。
    rows = [
        {"ts": "2026-07-29T11:00:00+08:00", "run_id": 8, "attempt": 1, "sha": "def5678",
         "branch": "main", "workflow": "CI", "conclusion": "failure", "title": "bad",
         "url": "u8", "failed_step": "build/test", "dedup_key": "8:1:failure"},
        {"ts": "2026-07-29T11:01:00+08:00", "run_id": 9, "attempt": 1, "sha": "def5678",
         "branch": "main", "workflow": "Lint", "conclusion": "success", "title": "ok",
         "url": "u9", "failed_step": "", "dedup_key": "9:1:success"},
    ]
    log.write_text("".join(_json.dumps(x, ensure_ascii=False) + "\n" for x in rows),
                   encoding="utf-8")
    r = _ci_run(root, v, env, "ci-status", "--json")
    d = _json.loads(r.stdout.strip().splitlines()[-1])
    check("ci-status 同 sha 多筆:報最壞的(紅)非檔尾那筆(綠)",
          d.get("conclusion") == "failure" and d.get("workflow") == "CI", d)
    # **反序也要成立**——只測「壞的在前」分不出「報最壞」與「報第一筆」;
    # 把紅的放檔尾再測一次,兩個方向都對才是真的取最壞(終審 reviewer 指出的空洞風險)。
    log.write_text("".join(_json.dumps(x, ensure_ascii=False) + "\n"
                           for x in [rows[1], rows[0]]), encoding="utf-8")
    r = _ci_run(root, v, env, "ci-status", "--json")
    d = _json.loads(r.stdout.strip().splitlines()[-1])
    check("ci-status 同 sha 多筆:紅的排檔尾也照報紅(非只取第一筆)",
          d.get("conclusion") == "failure" and d.get("workflow") == "CI", d)
    # 同 sha 全綠時照報綠
    log.write_text(_json.dumps(rows[1], ensure_ascii=False) + "\n", encoding="utf-8")
    r = _ci_run(root, v, env, "ci-status", "--json")
    d = _json.loads(r.stdout.strip().splitlines()[-1])
    check("ci-status 同 sha 全綠仍報綠", d.get("conclusion") == "success", d)
    # 非成功非紅(cancelled)優先於綠被報出來
    log.write_text("".join(_json.dumps(x, ensure_ascii=False) + "\n" for x in [
        {**rows[1], "run_id": 11, "conclusion": "cancelled", "workflow": "Deploy",
         "dedup_key": "11:1:cancelled"}, rows[1]]), encoding="utf-8")
    r = _ci_run(root, v, env, "ci-status", "--json")
    d = _json.loads(r.stdout.strip().splitlines()[-1])
    check("ci-status 同 sha 有 cancelled:不報綠", d.get("conclusion") == "cancelled", d)
    # 還原成單筆 failure 供後續 gov 斷言
    log.write_text(_json.dumps({
        "ts": "2026-07-29T10:00:00+08:00", "run_id": 7, "attempt": 1, "sha": "abc1234",
        "branch": "main", "workflow": "CI", "conclusion": "failure", "title": "bad",
        "url": "u", "failed_step": "build/test", "dedup_key": "7:1:failure"},
        ensure_ascii=False) + "\n", encoding="utf-8")
    # gov 第 7 源(帶 --since 9999:紀錄時間寫死,預設只看近 90 天,2026-10-28 起寫死的那筆掉出範圍而翻紅)
    r = _ci_run(root, v, env, "gov", "--since", "9999")
    check("gov 見得到 CI 事件", "ci" in r.stdout and "failure" in r.stdout, r.stdout[-400:])
    # ci-wait 等不到 run 時寫 no-run / timeout-waiting,run_id 是 null(_ci_record 呼叫端);讀帳型別表要收,否則整行被跳過
    # (代碼審 code-選擇點CI紅燈 r1 c1:改動選擇點把 run_id 登記成字串、修補只補了整數)
    with log.open("a", encoding="utf-8") as fh:
        fh.write(_json.dumps({"ts": "2026-07-30T10:00:00+08:00", "run_id": None, "attempt": 0, "sha": "def5678",
                              "branch": "main", "workflow": "", "conclusion": "no-run", "title": "", "url": "",
                              "failed_step": "", "dedup_key": "None:0:no-run"}, ensure_ascii=False) + "\n")
    r = _ci_run(root, v, env, "gov", "--since", "9999")
    check("gov 見得到 run_id 為 null 的 no-run 事件", "no-run" in r.stdout, r.stdout[-400:])
    # 總開關:移除 ci 區塊 → gov 不 load
    (root / ".lumos" / "config.json").write_text("{}", encoding="utf-8")
    r = _ci_run(root, v, env, "gov", "--since", "9999")
    check("gov 總開關:移除宣告後不顯示", "failure" not in r.stdout, r.stdout[-300:])


def t_ci_rerun_latest_attempt_wins():
    """同一個 CI 執行重跑過(第 1 次紅、第 2 次綠),只算最後那次——兩個讀帳的地方都一樣。

    出身:2026-09-23 實踩。推上去 CI 紅了一次(測試時序競態),重跑變綠,但 ci-status 仍回報 failure。
    原因之一是當時直接用 gh 重跑、沒再跑 ci-wait,成功那次根本沒進帳;但就算進了帳也一樣錯:
    讀帳的地方對「同一個提交的全部筆」取最壞,而同一個執行的兩次嘗試是兩筆,舊的那次紅永遠蓋掉新的綠。
    「取最壞」只該跨不同執行(不同 workflow),同一個執行要先只留最後一次嘗試。
    開場提醒那支 hook 是同一個錯(任何一筆紅就喊紅),一起修。
    翻紅釘:ci-status 拿掉「同一個執行只留最後一次」→ ①紅;hook 拿掉 → ③紅。
    """
    import json as _json, subprocess as _sp
    from pathlib import Path as _P
    stub = _GH_STUB_HEAD + "sys.exit(9)\n"
    root, v, env = _mk_ci_env(stub)
    sha = _sp.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    log = v.parent / ".ci-log.jsonl"
    def row(run_id, att, concl, wf="CI", ts="2026-09-23T10:00:00+08:00"):
        return {"ts": ts, "run_id": run_id, "attempt": att, "sha": sha, "branch": "main", "workflow": wf,
                "conclusion": concl, "title": "t", "url": f"u{run_id}", "failed_step": "test" if concl != "success" else "",
                "dedup_key": f"{run_id}:{att}:{concl}"}
    def put(rows):
        log.write_text("".join(_json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
    def status():
        r = _ci_run(root, v, env, "ci-status", "--json")
        return _json.loads(r.stdout.strip().splitlines()[-1])
    put([row(5, 1, "failure"), row(5, 2, "success", ts="2026-09-23T10:30:00+08:00")])
    check("① 同一個執行第 1 次紅、第 2 次綠 → 報綠", status().get("conclusion") == "success", str(status()))
    put([row(5, 2, "success", ts="2026-09-23T10:30:00+08:00"), row(5, 1, "failure")])
    check("① 反序寫進帳也一樣報綠(看的是嘗試次數,不是在檔裡的位置)", status().get("conclusion") == "success", str(status()))
    put([row(5, 1, "failure"), row(5, 2, "success"), row(6, 1, "failure", wf="Lint")])
    check("② 不同執行(另一支 workflow)紅了,照舊報紅(取最壞只跨執行)",
          status().get("conclusion") == "failure" and status().get("workflow") == "Lint", str(status()))
    # 代碼審 r1 通才席:同一個執行一筆存整數、一筆存字串,也要算同一個
    r_str = row(5, 2, "success"); r_str["run_id"] = "5"
    put([row(5, 1, "failure"), r_str])
    check("⑤ run_id 一筆整數一筆字串,照樣只算最後一次", status().get("conclusion") == "success", str(status()))
    # 同一次嘗試有兩筆結論不同(不該發生,但發生了):留紅的,而且不看在檔裡的先後
    put([row(5, 1, "success"), row(5, 1, "failure")])
    a = status().get("conclusion")
    put([row(5, 1, "failure"), row(5, 1, "success")])
    b = status().get("conclusion")
    check("⑥ 同一次嘗試兩筆結論不同 → 兩種順序都留紅的", a == "failure" and b == "failure", f"{a} {b}")
    # 代碼審 r2 通才席:兩筆都不是紅(取消對成功)時,也不准看先後——留比較糟的那筆
    put([row(5, 1, "cancelled"), row(5, 1, "success")]); a2 = status().get("conclusion")
    put([row(5, 1, "success"), row(5, 1, "cancelled")]); b2 = status().get("conclusion")
    check("⑦ 取消對成功 → 兩種順序都留取消", a2 == "cancelled" and b2 == "cancelled", f"{a2} {b2}")
    hook = _P(__file__).resolve().parent / "hooks" / "claude" / "ci-status-hook.py"
    def run_hook():
        return _sp.run([sys.executable, str(hook)], input=_json.dumps({"cwd": str(root)}), capture_output=True,
                       text=True, cwd=str(root), env=env, timeout=60)
    put([row(5, 1, "failure"), row(5, 2, "success")])
    h = run_hook()
    check("③ 開場提醒:重跑變綠的不再喊紅", "CI 是紅的" not in h.stdout, h.stdout[:300])
    put([row(5, 1, "failure"), row(5, 2, "success"), row(6, 1, "failure", wf="Lint")])
    h = run_hook()
    check("④ 開場提醒:別的執行真的紅,照舊喊", "CI 是紅的" in h.stdout and "Lint" in h.stdout, h.stdout[:300])


def t_ci_wait_short_sha_resolved():
    """ci-wait --sha 給短版:先在本機換成完整提交編號再去查 CI(GitHub 用完整 sha 篩,短的永遠查不到、等到逾時判 no-run;
    rtb 2026-10-07 回報);本機找不到的 sha → rc2 講清楚。翻紅釘:不換完整 sha → ①紅;找不到照查 → ②紅。"""
    print("t_ci_wait_short_sha_resolved")
    import json as _json, subprocess as _sp
    green = [{"databaseId": 1, "attempt": 1, "status": "completed", "conclusion": "success",
              "displayTitle": "ok", "url": "u1", "workflowName": "CI"}]
    stub = (_GH_STUB_HEAD + f"RUNS_FIRST = {green!r}\nRUNS_LATER = {green!r}\n".replace("'", '"')
            + "\nif args[:2] == [\"run\", \"list\"]:\n    print(json.dumps(RUNS_FIRST))\n    sys.exit(0)\nsys.exit(0)\n")
    root, v, env = _mk_ci_env(stub)
    env["GH_STATE"] = str(root / "st")
    full = _sp.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    r = _ci_run(root, v, env, "ci-wait", "--json", "--grace", "0", "--sha", full[:8])
    d = _json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {}
    check("①短 sha → 換成完整 sha 再查", r.returncode == 0 and d.get("sha") == full, f"{r.returncode} {r.stdout[-300:]} {r.stderr[-300:]}")
    r = _ci_run(root, v, env, "ci-wait", "--json", "--sha", "deadbeef")
    check("②本機找不到的 sha → rc2、講清楚(列出幾種可能)", r.returncode == 2 and "完整" in r.stderr and "git fetch" in r.stderr
          and "不只一個" in r.stderr, f"{r.returncode} {r.stderr[-300:]}")
    print("  ✓ t_ci_wait_short_sha_resolved")


def t_ci_wait_rerun_records_latest_attempt():
    """真的走一次:第一次 ci-wait 記下紅,重跑後再 ci-wait 記下第 2 次嘗試的綠,ci-status 就該報綠。

    出身:代碼審 r1 通才席——另一支測試是直接手寫帳,沒證明寫帳那一側在重跑後真的會記下遞增的嘗試次數。
    這支用假的 gh:第一次回「第 7 號執行第 1 次嘗試失敗」,之後回「第 7 號執行第 2 次嘗試成功」。
    翻紅釘:ci-status 拿掉「同一個執行只留最後一次」→ ②紅。
    """
    import json as _json
    sha_stub = (
        "\nif args[:2] == [\"run\", \"list\"]:\n"
        "    print(json.dumps(RUNS_FIRST if n == 0 else RUNS_LATER)); sys.exit(0)\n"
        "if args[:2] == [\"run\", \"view\"]:\n"
        "    if \"--log-failed\" in args:\n"
        "        print('build' + chr(9) + 'x'); sys.exit(0)\n"
        "    print(json.dumps({\"jobs\": [{\"name\": \"build\", \"steps\": [{\"name\": \"Full test suite\", \"conclusion\": \"failure\"}]}]})); sys.exit(0)\n"
        "sys.exit(0)\n")
    first = [{"databaseId": 7, "attempt": 1, "status": "completed", "conclusion": "failure",
              "displayTitle": "t", "url": "u7", "workflowName": "CI"}]
    later = [{"databaseId": 7, "attempt": 2, "status": "completed", "conclusion": "success",
              "displayTitle": "t", "url": "u7", "workflowName": "CI"}]
    stub = (_GH_STUB_HEAD + f"RUNS_FIRST = {first!r}\nRUNS_LATER = {later!r}\n".replace("'", '"') + sha_stub)
    root, v, env = _mk_ci_env(stub)
    env["GH_STATE"] = str(root / "st-rerun")
    r1 = _ci_run(root, v, env, "ci-wait", "--json")
    r2 = _ci_run(root, v, env, "ci-wait", "--json")
    rows = [_json.loads(l) for l in (v.parent / ".ci-log.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    atts = sorted((r.get("attempt"), r.get("conclusion")) for r in rows)
    check("① 現場成立:兩次 ci-wait 各記一筆,嘗試次數遞增", atts == [(1, "failure"), (2, "success")],
          f"{atts} rc={r1.returncode},{r2.returncode}")
    d = _json.loads(_ci_run(root, v, env, "ci-status", "--json").stdout.strip().splitlines()[-1])
    check("② 重跑變綠之後 ci-status 報綠", d.get("conclusion") == "success", str(d))


def t_ci_latest_attempts_copies_identical():
    """「同一個執行只留最後一次嘗試」在主程式與 hook 各有複本,所有複本的程式必須一模一樣。

    hook 是獨立檔、複製到全域後 import 不到主程式,只能各放一份;沒有這支守衛,
    改了一邊忘了另一邊,兩個地方對同一次 CI 就會給出相反的結論。比的是語法樹(說明文字可以不同)。
    ★掃全部、不寫死清單★(代碼審 r1 架構席):本 repo 的 hook 間複本守衛(信任邊界、逾時預算)
    都踩過「寫死三支、漏了第四支」才改成掃全部——第一版這支又寫死了兩個路徑。
    ★函式裡那組「算紅」的結論也要跟各檔自己的常數一致★:為了讓複本逐字相同,那組寫在函式裡,
    等於多了一份清單,不盯的話會跟 _CI_RED / RED 悄悄分岔。
    翻紅釘:改 hook 那份的任一行邏輯 → ③紅;把函式裡的紅燈集合少一個 → ④紅。
    """
    import ast as _ast
    from pathlib import Path as _P
    base = _P(__file__).resolve().parent
    files = [base / "lumos"] + sorted((base / "hooks").rglob("*.py"))
    bodies, reds_inline, reds_const, dup = {}, {}, {}, []
    for f in files:
        try:
            tree = _ast.parse(f.read_text(encoding="utf-8"))
        except (SyntaxError, OSError):
            continue
        # ★函式要從整棵樹找,不能只看最外層★(代碼審 r2 兩席):包在 if/class/另一個函式裡的複本,
        # 只看最外層會整份從比對名單裡消失,守衛照樣全綠——通才席實際塞了一份包在 if True: 裡、
        # 邏輯寫錯的複本,四條全過。常數那邊仍只看最外層(那是各檔自己的模組常數)。
        defs = [n for n in _ast.walk(tree) if isinstance(n, (_ast.FunctionDef, _ast.AsyncFunctionDef))
                and n.name == "_ci_latest_attempts"]
        if len(defs) > 1:
            dup.append(f.name)
        for n in defs[:1]:
                stmts = list(n.body)
                if stmts and isinstance(stmts[0], _ast.Expr) and isinstance(getattr(stmts[0], "value", None), _ast.Constant):
                    stmts = stmts[1:]
                bodies[f.name] = _ast.dump(_ast.Module(body=stmts, type_ignores=[]))
                for sub in _ast.walk(n):
                    if isinstance(sub, _ast.Tuple) and all(isinstance(e, _ast.Constant) and isinstance(e.value, str) for e in sub.elts) \
                            and "failure" in [e.value for e in sub.elts]:
                        reds_inline[f.name] = tuple(e.value for e in sub.elts)
        for n in tree.body:
            if isinstance(n, _ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], _ast.Name) \
                    and n.targets[0].id in ("_CI_RED", "RED") and isinstance(n.value, _ast.Tuple):
                reds_const[f.name] = tuple(e.value for e in n.value.elts)
    check("① 現場成立:至少找到主程式與開場提醒 hook 兩份", {"lumos", "ci-status-hook.py"} <= set(bodies), str(sorted(bodies)))
    ref = bodies.get("lumos")
    diff = [k for k, b in bodies.items() if b != ref]
    check("② 找到的複本都比對了", len(bodies) >= 2, str(sorted(bodies)))
    check("③ 所有複本的程式一模一樣", diff == [], f"跟主程式不一致的:{diff}")
    check("③ 沒有哪個檔裡同時藏了兩份", dup == [], f"同一檔多份:{dup}")
    bad = [k for k in bodies if k in reds_const and set(reds_inline.get(k, ())) != set(reds_const[k])]
    check("④ 函式裡的紅燈集合跟各檔自己的常數一致", bad == [] and all(k in reds_inline for k in bodies),
          f"不一致:{bad} 函式內:{reds_inline} 常數:{reds_const}")


def t_ci_hooks():
    """[S2b] SessionStart hook 註冊對稱 + 提醒判法(該 sha 全部筆/總開關)。"""
    import json as _json
    import subprocess as _sp
    from pathlib import Path as _P
    root_repo = _P(__file__).resolve().parent.parent
    hook = root_repo / "scripts" / "hooks" / "claude" / "ci-status-hook.py"
    check("hook 檔存在", hook.exists(), str(hook))
    src = (root_repo / "scripts" / "lumos").read_text(encoding="utf-8")
    check("hook 進 _GLOBAL_CLAUDE_HOOKS 白名單(生命週期對稱)",
          "ci-status-hook.py" in src, "")
    merge = (root_repo / "scripts" / "merge-claude-settings.py").read_text(encoding="utf-8")
    check("hook 進 HOOK_ENTRIES(SessionStart)",
          "ci-status-hook.py" in merge and "SessionStart" in merge, "")
    check("hook 輸出契約宣告 SessionStart(非抄 PreToolUse)",
          hook.exists() and '"SessionStart"' in hook.read_text(encoding="utf-8"), "")
    # 行為:紅 → 有注入;綠 → 靜默;未宣告 → 靜默
    stub = _GH_STUB_HEAD + "sys.exit(0)\n"
    root, v, env = _mk_ci_env(stub)
    sha = _sp.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                  capture_output=True, text=True).stdout.strip()
    log = v.parent / ".ci-log.jsonl"
    def wr(concl):
        log.write_text(_json.dumps({"ts": "2026-07-29T10:00:00+08:00", "run_id": 1, "attempt": 1,
                                    "sha": sha, "branch": "main", "workflow": "CI",
                                    "conclusion": concl, "title": "t", "url": "u",
                                    "failed_step": "", "dedup_key": f"1:1:{concl}"},
                                   ensure_ascii=False) + "\n", encoding="utf-8")
    def run_hook():
        payload = _json.dumps({"cwd": str(root)})
        return _sp.run([sys.executable, str(hook)], input=payload, capture_output=True,
                       text=True, cwd=str(root), env=env, timeout=60)
    wr("failure")
    r = run_hook()
    check("hook 紅 → 注入提醒", r.returncode == 0 and "CI" in r.stdout and "紅" in r.stdout,
          f"{r.returncode} {r.stdout[:200]} {r.stderr[:200]}")
    wr("success")
    r = run_hook()
    check("hook 綠 → 靜默", r.stdout.strip() == "", r.stdout[:150])
    # 多 run 分筆:紅在前綠在後,不可被「最後一筆」蓋掉
    log.write_text("\n".join([
        _json.dumps({"ts": "2026-07-29T10:00:00+08:00", "run_id": 1, "attempt": 1, "sha": sha,
                     "branch": "main", "workflow": "A", "conclusion": "failure", "title": "t",
                     "url": "u", "failed_step": "", "dedup_key": "1:1:failure"}, ensure_ascii=False),
        _json.dumps({"ts": "2026-07-29T10:01:00+08:00", "run_id": 2, "attempt": 1, "sha": sha,
                     "branch": "main", "workflow": "B", "conclusion": "success", "title": "t",
                     "url": "u", "failed_step": "", "dedup_key": "2:1:success"}, ensure_ascii=False),
    ]) + "\n", encoding="utf-8")
    r = run_hook()
    check("hook 多run:紅不被最後一筆綠蓋掉", "紅" in r.stdout, r.stdout[:200])
    # 總開關
    (root / ".lumos" / "config.json").write_text("{}", encoding="utf-8")
    r = run_hook()
    check("hook 總開關:未宣告 → 靜默", r.stdout.strip() == "", r.stdout[:150])


def _testmap_mk(td):
    """testmap 沙盒 fixture:bulk commit(>20 檔,cochange 挖掘層天然丟棄)+cochange 專用小 commit。"""
    import subprocess as _sp
    from pathlib import Path as _P
    g = lambda *a: _sp.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", *a],
                           cwd=td, check=True, capture_output=True)
    g("init", "-q")
    root = _P(td)
    files = {
        "src/Foo.cs": "class Foo {}", "Foo.ts": "export const x=1",
        "Foo.spec.ts": "it('x',()=>{})",
        "src/Foo.generated.cs": "class G {}", "src/Foo.generated.Tests.cs": "class GT {}",
        "foo.py": "x=1", "foo_spec.py": "y=2", "test_foo.py": "z=3", "Foo_TESTS.py": "w=4",
        "tests/FooTests.cs": "class FT {}",
        "IMember.cs": "interface IMember {}", "Member.cs": "class Member {}",
        "Db.cs": "class Db {}",
        "tests/ScenarioTests.cs": "var m = new Mock<IMember>(); // Db",
        "Card.cs": "class Card {}", "tests/CardTests.cs": "// Card here",
        "a/helpers.py": "h=1", "b/helpers.py": "h=2", "tests/helpers.py": "h=3",
        "helper.py": "h=4", "tests/helper_.py": "h=5",   # rstrip 回歸釘:未剝離 stem 不去尾底線
        "Button.tsx": "export default 1", "__tests__/Button.tsx": "render()",
        "pkg/__init__.py": "", "tests/__init__.py": "",
        "LoadTest.cs": "class LoadTest {}", "FooTest.java": "class FooTest {}",
        "Tests.cs": "class T {}", "Latest.ts": "1", "Contest.cs": "2",
        "bar.py": "b=1", "Test_bar.py": "q=9",   # 大寫T前綴負例(獨立stem,防 APFS 大小寫不敏感撞 test_foo.py)
        "ABTest.cs": "3", "PodSpec.ts": "4", "docs/foo_test.md": "# doc",
        "會員系統.cs": "class W {}", "tests/會員系統Tests.cs": "// w",
        "HugeThing.cs": "class H {}",
    }
    for rel, body in files.items():
        fp = root / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(body, encoding="utf-8")
    (root / "tests/HugeThingTests.cs").write_text("// pad\n" + "0" * 250 * 1024, encoding="utf-8")
    g("add", "-A")
    g("commit", "-q", "-m", "bulk")          # 36 檔 > max_changeset 20 → cochange 丟棄
    for i in range(3):                        # support=3 → cochange 邊
        (root / "coch.cs").write_text(f"c={i}", encoding="utf-8")
        (root / "tests/CochScenTests.cs").write_text(f"t={i}", encoding="utf-8")
        g("add", "coch.cs", "tests/CochScenTests.cs")
        g("commit", "-q", "-m", f"co{i}")
    for i in range(2):                        # support=2 → 被 testmap 門檻擋
        (root / "two.cs").write_text(f"c={i}", encoding="utf-8")
        (root / "tests/TwoScenTests.cs").write_text(f"t={i}", encoding="utf-8")
        g("add", "two.cs", "tests/TwoScenTests.cs")
        g("commit", "-q", "-m", f"two{i}")
    return g


def _testmap_run(args, cwd):
    import subprocess as _sp
    from pathlib import Path as _P
    lumos_bin = str(_P(__file__).parent / "lumos")
    return _sp.run([sys.executable, lumos_bin] + args, cwd=cwd,
                   capture_output=True, text=True, timeout=120)


def _testmap_edges(td):
    import json as _json
    from pathlib import Path as _P
    m = _json.loads((_P(td) / ".lumos" / "testmap.json").read_text(encoding="utf-8"))
    return {(e["src"], e["test"]): e for e in m["edges"]}, m


def t_testmap_build():
    """[S1] 三路訊號挖掘:naming 各型/content/cochange 門檻/合併/確定性/守衛。"""
    import json as _json
    import tempfile
    from pathlib import Path as _P
    with tempfile.TemporaryDirectory() as td:
        _testmap_mk(td)
        r = _testmap_run(["testmap", "build", "--repo", td], td)
        check("build rc0", r.returncode == 0, f"{r.returncode} {r.stderr}")
        ed, m = _testmap_edges(td)
        # 1 naming 各型
        check("naming FooTests↔src/Foo.cs", ("src/Foo.cs", "tests/FooTests.cs") in ed, list(ed)[:8])
        check("naming FooTests↔Foo.ts(同stem多src各建)", ("Foo.ts", "tests/FooTests.cs") in ed)
        check("naming Foo.spec.ts↔Foo.ts(標記段)", ("Foo.ts", "Foo.spec.ts") in ed)
        check("naming 點分basename(去尾點)", ("src/Foo.generated.cs", "src/Foo.generated.Tests.cs") in ed)
        check("naming foo_spec(_spec直剝)", ("foo.py", "foo_spec.py") in ed)
        check("naming test_前綴", ("foo.py", "test_foo.py") in ed)
        check("naming Foo_TESTS(底線不敏感可剝)", ("foo.py", "Foo_TESTS.py") in ed)
        e = ed[("src/Foo.cs", "tests/FooTests.cs")]
        check("naming conf 0.9", e["conf"] == 0.9, e)
        # 2 content
        check("content I+stem 兩邊各建", ("Member.cs", "tests/ScenarioTests.cs") in ed
              and ("IMember.cs", "tests/ScenarioTests.cs") in ed)
        check("content 短stem<4不建(Db)", ("Db.cs", "tests/ScenarioTests.cs") not in ed)
        check("content conf 0.5", ed[("Member.cs", "tests/ScenarioTests.cs")]["conf"] == 0.5)
        # 3 cochange
        check("cochange support3 建邊(封頂0.8)", ("coch.cs", "tests/CochScenTests.cs") in ed
              and ed[("coch.cs", "tests/CochScenTests.cs")]["conf"] == 0.8,
              ed.get(("coch.cs", "tests/CochScenTests.cs")))
        check("cochange support2 不建", ("two.cs", "tests/TwoScenTests.cs") not in ed)
        check("cochange 擋邊 stderr 統計", "support<3" in r.stderr, r.stderr[:200])
        # 4 合併+確定性
        e = ed[("Card.cs", "tests/CardTests.cs")]
        check("多源合併 sources 字典序", e["sources"] == ["content", "naming"] and e["conf"] == 0.9, e)
        edges1 = m["edges"]
        _testmap_run(["testmap", "build", "--repo", td], td)
        _, m2 = _testmap_edges(td)
        check("edges 兩次 build 逐字相等", edges1 == m2["edges"])
        # 8 200KB 跳 content、naming 不受影響
        check("200KB 超限跳 content(stderr記)", "HugeThingTests" in r.stderr, r.stderr[:300])
        check("200KB naming 不受影響", ("HugeThing.cs", "tests/HugeThingTests.cs") in ed)
        # 9+20+21+22 判定/建邊邊界
        check("helpers 同stem>1 不建邊", not any(k[1] == "tests/helpers.py" for k in ed))
        check("rstrip 回歸釘:helper_ 未剝離不去尾(無邊)",
              not any(k[1] == "tests/helper_.py" for k in ed),
              list(k for k in ed if "helper" in k[0]))
        check("同名唯一 __tests__/Button.tsx 建邊", ("Button.tsx", "__tests__/Button.tsx") in ed)
        check("dunder 不建邊", not any(k[1] == "tests/__init__.py" for k in ed))
        check("駝峰單數限java:FooTest.java 是測試", not any(k[0] == "FooTest.java" for k in ed))
        check("LoadTest.cs 非測試(是src)", not any(k[1] == "LoadTest.cs" for k in ed))
        check("Tests.cs stem=綴詞 不建邊", not any("Tests.cs" == k[1] and k[0] for k in ed
              if k[1] == "Tests.cs"))
        for bad in ("Latest.ts", "Contest.cs", "ABTest.cs", "PodSpec.ts"):
            check(f"{bad} 不判為測試檔", not any(k[1] == bad for k in ed))
        check("md 不入場", not any("foo_test.md" in k[0] + k[1] for k in ed))
        from importlib.machinery import SourceFileLoader as _SFL
        _lm = _SFL("lumos_tm_mod", str(_P(__file__).parent / "lumos")).load_module()
        check("Test_bar.py 大寫T前綴不判測試檔(分類直驗+無邊)",
              not _lm._testmap_is_test("Test_bar.py")
              and not any(k[1] == "Test_bar.py" for k in ed),
              list(k for k in ed if "bar" in k[0] + k[1]))
        check("CJK naming 邊", ("會員系統.cs", "tests/會員系統Tests.cs") in ed)
        # 13 mkdir 自建(.lumos 由本次 build 建立)
        check("mkdir 自建 .lumos", (_P(td) / ".lumos" / "testmap.json").is_file())
        # header
        check("map header 齊", m["version"] == 1 and len(m["built_at_commit"]) == 40
              and "T" in m["built_at"], {k: m[k] for k in ("version", "built_at")})
        # 10 json 純度
        r = _testmap_run(["testmap", "build", "--repo", td, "--json"], td)
        check("build --json 單行", r.returncode == 0 and len(r.stdout.strip().splitlines()) == 1)
        j = _json.loads(r.stdout)
        check("build --json 欄位", j["edge_count"] == len(edges1) and j["path"] == ".lumos/testmap.json"
              and len(j["built_at_commit"]) == 40, j)


def t_testmap_affected():
    """[S2] advisory 查詢:推薦/自證/去重/uncovered/刪檔語意/陳舊三訊號/json。"""
    import json as _json
    import shutil
    import subprocess as _sp
    import tempfile
    from pathlib import Path as _P
    with tempfile.TemporaryDirectory() as td:
        g = _testmap_mk(td)
        root = _P(td)
        _testmap_run(["testmap", "build", "--repo", td], td)
        # ② 陳舊:build 後 commit 候選檔
        (root / "Card.cs").write_text("class Card { int x; }", encoding="utf-8")
        (root / "coch.cs").write_text("c=9", encoding="utf-8")
        g("add", "Card.cs", "coch.cs"); g("commit", "-q", "-m", "card+coch change")
        r = _testmap_run(["testmap", "affected", "--diff", "HEAD~1..HEAD", "--repo", td, "--json"], td)
        check("affected rc0", r.returncode == 0, f"{r.returncode} {r.stderr}")
        j = _json.loads(r.stdout)
        sug = {s["test"]: s for s in j["suggests"]}
        check("推薦 CardTests(naming)", "tests/CardTests.cs" in sug
              and sug["tests/CardTests.cs"]["conf"] == 0.9, j["suggests"])
        confs = [s["conf"] for s in j["suggests"]]
        check("推薦降序(多筆異conf真序)", len(confs) >= 2 and confs[0] == 0.9
              and confs == sorted(confs, reverse=True), confs)
        check("suggests 帶 sources/srcs", sug["tests/CardTests.cs"]["sources"] == ["content", "naming"]
              and sug["tests/CardTests.cs"]["srcs"] == ["Card.cs"], sug.get("tests/CardTests.cs"))
        check("② build後commit → stale", j["stale"] is True, j["stale"])
        check("json map 欄照實", j["map_built_at"] and j["built_at_commit"], j)
        # 重建後乾淨 → stale false;自證+去重
        _testmap_run(["testmap", "build", "--repo", td], td)
        (root / "Card.cs").write_text("class Card { int y; }", encoding="utf-8")
        (root / "tests/CardTests.cs").write_text("// Card v2", encoding="utf-8")
        g("add", "-A"); g("commit", "-q", "-m", "both")
        _testmap_run(["testmap", "build", "--repo", td], td)   # 乾淨基準
        r = _testmap_run(["testmap", "affected", "--diff", "HEAD~1..HEAD", "--repo", td, "--json"], td)
        j = _json.loads(r.stdout)
        sug = {s["test"]: s for s in j["suggests"]}
        e = sug.get("tests/CardTests.cs")
        check("自證+邊 去重一筆 conf1.0 sources聯集", e and e["conf"] == 1.0
              and "self" in e["sources"] and "naming" in e["sources"]
              and len([s for s in j["suggests"] if s["test"] == "tests/CardTests.cs"]) == 1, e)
        check("乾淨基準 stale false", j["stale"] is False, j["stale"])
        # 文字模式
        r = _testmap_run(["testmap", "affected", "--diff", "HEAD~1..HEAD", "--repo", td], td)
        check("文字 banner+建議行", r.stdout.startswith("map built at ")
              and "tests/CardTests.cs" in r.stdout and "[" in r.stdout, r.stdout[:200])
        # 刪除測試檔:map 邊與自證兩路皆不推薦;src 全邊已刪 → uncovered(孤立對 Foo.generated)
        g("rm", "-q", "tests/FooTests.cs", "src/Foo.generated.Tests.cs")
        (root / "src/Foo.cs").write_text("class Foo { int z; }", encoding="utf-8")
        (root / "src/Foo.generated.cs").write_text("class G { int z; }", encoding="utf-8")
        g("add", "src"); g("commit", "-q", "-m", "del tests + change srcs")
        r = _testmap_run(["testmap", "affected", "--diff", "HEAD~1..HEAD", "--repo", td, "--json"], td)
        j = _json.loads(r.stdout)
        check("已刪測試檔不推薦", not any(s["test"] in ("tests/FooTests.cs", "src/Foo.generated.Tests.cs")
              for s in j["suggests"]), j["suggests"])
        check("src邊全指已刪測試 → uncovered", "src/Foo.generated.cs" in j["uncovered"], j["uncovered"])
        # 刪除 src 仍查邊
        _testmap_run(["testmap", "build", "--repo", td], td)
        g("rm", "-q", "Card.cs"); g("commit", "-q", "-m", "del card")
        r = _testmap_run(["testmap", "affected", "--diff", "HEAD~1..HEAD", "--repo", td, "--json"], td)
        j = _json.loads(r.stdout)
        check("刪除的 src 仍查邊", any(s["test"] == "tests/CardTests.cs" for s in j["suggests"]),
              j["suggests"])
        check("②′ build後刪檔 → stale", j["stale"] is True, j["stale"])
        # 25 rm 後 mkdir 同名目錄 → 不推薦(is_file 擋)
        (root / "tests/CardTests.cs").unlink()
        (root / "tests/CardTests.cs").mkdir()
        r = _testmap_run(["testmap", "affected", "--diff", "HEAD~1..HEAD", "--repo", td, "--json"], td)
        j = _json.loads(r.stdout)
        check("同名目錄不推薦", not any(s["test"] == "tests/CardTests.cs" for s in j["suggests"]),
              j["suggests"])
        shutil.rmtree(root / "tests/CardTests.cs")
        _sp.run(["git", "checkout", "-q", "--", "."], cwd=td, check=True)
        # ①非祖先 sha
        _testmap_run(["testmap", "build", "--repo", td], td)
        cur = _sp.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=td,
                      capture_output=True, text=True).stdout.strip()
        g("checkout", "-q", "-b", "side")
        g("commit", "-q", "--allow-empty", "-m", "side")
        side_sha = _sp.run(["git", "rev-parse", "HEAD"], cwd=td,
                           capture_output=True, text=True).stdout.strip()
        g("checkout", "-q", cur)
        g("commit", "-q", "--allow-empty", "-m", "after")
        mp = root / ".lumos" / "testmap.json"
        mm = _json.loads(mp.read_text(encoding="utf-8"))
        mm["built_at_commit"] = side_sha
        mp.write_text(_json.dumps(mm, ensure_ascii=False), encoding="utf-8")
        r = _testmap_run(["testmap", "affected", "--diff", "HEAD~1..HEAD", "--repo", td, "--json"], td)
        j = _json.loads(r.stdout)
        check("①非祖先 sha → stale", j["stale"] is True, j["stale"])
        # ③ 未提交改動/未追蹤新測試檔
        _testmap_run(["testmap", "build", "--repo", td], td)
        (root / "HugeThing.cs").write_text("class H { int q; }", encoding="utf-8")
        r = _testmap_run(["testmap", "affected", "--diff", "HEAD~1..HEAD", "--repo", td, "--json"], td)
        j = _json.loads(r.stdout)
        check("③ 未提交改動 → stale", j["stale"] is True, j["stale"])
        _sp.run(["git", "checkout", "-q", "--", "."], cwd=td, check=True)
        (root / "tests/NewTests.cs").write_text("// new", encoding="utf-8")
        r = _testmap_run(["testmap", "affected", "--diff", "HEAD~1..HEAD", "--repo", td, "--json"], td)
        j = _json.loads(r.stdout)
        check("③ 未追蹤新測試檔 → stale", j["stale"] is True, j["stale"])
        (root / "tests/NewTests.cs").unlink()
        # 24 CJK 存在性過濾不消失
        (root / "會員系統.cs").write_text("class W { int a; }", encoding="utf-8")
        g("add", "-A"); g("commit", "-q", "-m", "cjk change")
        _testmap_run(["testmap", "build", "--repo", td], td)
        r = _testmap_run(["testmap", "affected", "--diff", "HEAD~1..HEAD", "--repo", td, "--json"], td)
        j = _json.loads(r.stdout)
        check("CJK 建議不消失", any(s["test"] == "tests/會員系統Tests.cs" for s in j["suggests"]),
              j["suggests"])
        # md 靜默
        (root / "docs/foo_test.md").write_text("# doc2", encoding="utf-8")
        g("add", "-A"); g("commit", "-q", "-m", "md only")
        _testmap_run(["testmap", "build", "--repo", td], td)
        r = _testmap_run(["testmap", "affected", "--diff", "HEAD~1..HEAD", "--repo", td, "--json"], td)
        j = _json.loads(r.stdout)
        check("md 靜默(不進建議/uncovered)", j["suggests"] == [] and j["uncovered"] == [], j)
        # ⑤ map 有效僅 diff 失敗:map 欄照實
        r = _testmap_run(["testmap", "affected", "--diff", "nosuch..HEAD", "--repo", td, "--json"], td)
        j = _json.loads(r.stdout)
        check("⑤ diff失敗 rc0+map欄照實", r.returncode == 0 and j["map_built_at"] is not None
              and j["suggests"] == [], j)
        # affected --repo 子目錄 → fail-open rc0
        r = _testmap_run(["testmap", "affected", "--diff", "HEAD~1..HEAD",
                          "--repo", str(root / "src"), "--json"], td)
        j = _json.loads(r.stdout)
        check("23 affected 子目錄 fail-open rc0", r.returncode == 0 and j["map_built_at"] is None,
              f"{r.returncode} {j}")


def t_testmap_rc():
    """[S1][S2] rc 矩陣+map 守衛(獨立函式防 expect_rc 首敗吞斷言)。"""
    import json as _json
    import subprocess as _sp
    import tempfile
    from pathlib import Path as _P
    EMPTY = {"map_built_at": None, "built_at_commit": None, "stale": False,
             "suggests": [], "uncovered": []}
    with tempfile.TemporaryDirectory() as td:
        r = _testmap_run(["testmap", "build", "--repo", td], td)
        check("build 非git rc2", r.returncode == 2, r.returncode)
        _sp.run(["git", "init", "-q"], cwd=td, check=True)
        r = _testmap_run(["testmap", "build", "--repo", td], td)
        check("build unborn rc2", r.returncode == 2, r.returncode)
    with tempfile.TemporaryDirectory() as td:
        g = _testmap_mk(td)
        root = _P(td)
        sub = root / "src"
        r = _testmap_run(["testmap", "build", "--repo", str(sub)], td)
        check("build 子目錄 rc2", r.returncode == 2, r.returncode)
        r = _testmap_run(["testmap", "build", "--repo", td], td)
        check("build 合法根(symlink /var 路徑)不誤擋 rc0", r.returncode == 0,
              f"{r.returncode} {r.stderr}")
        # 缺 --diff rc2;等號式 - 開頭 rc0+單行 json
        r = _testmap_run(["testmap", "affected", "--repo", td], td)
        check("affected 缺 --diff rc2", r.returncode == 2, r.returncode)
        r = _testmap_run(["testmap", "affected", "--diff=-abc", "--repo", td, "--json"], td)
        check("- 開頭 rc0 單行json", r.returncode == 0
              and _json.loads(r.stdout) == EMPTY, f"{r.returncode} {r.stdout!r}")
        mp = root / ".lumos" / "testmap.json"
        good = mp.read_text(encoding="utf-8")
        # 無 map
        mp.unlink()
        r = _testmap_run(["testmap", "affected", "--diff", "HEAD~1..HEAD", "--repo", td, "--json"], td)
        check("無 map rc0+提示+null json", r.returncode == 0 and "build" in r.stderr
              and _json.loads(r.stdout) == EMPTY, f"{r.returncode} {r.stderr[:120]}")
        # 爛 JSON / edges 非 list / header 缺 / version≠1
        for bad, label in (("{oops", "爛JSON"),
                           ('{"version":1,"built_at_commit":"' + "a" * 40 + '","built_at":"x","edges":{}}', "edges非list"),
                           ('{"version":1,"edges":[]}', "header缺"),
                           ('{"version":2,"built_at_commit":"' + "a" * 40 + '","built_at":"x","edges":[]}', "version≠1"),
                           ('{"version":1,"built_at_commit":"XYZ!","built_at":"x","edges":[]}', "sha格式不符")):
            mp.write_text(bad, encoding="utf-8")
            r = _testmap_run(["testmap", "affected", "--diff", "HEAD~1..HEAD", "--repo", td, "--json"], td)
            check(f"壞map({label}) rc0+null", r.returncode == 0
                  and _json.loads(r.stdout)["map_built_at"] is None, f"{r.returncode} {r.stdout!r}")
        # 逐邊守衛:非dict/缺欄/conf越界/sources缺→[]
        m = _json.loads(good)
        m["edges"] = [17, {"src": "Card.cs"}, {"src": "Card.cs", "test": "tests/CardTests.cs", "conf": 999,
                                               "sources": ["naming"]},
                      {"src": "Card.cs", "test": "tests/CardTests.cs", "conf": True,
                       "sources": ["naming"]},
                      {"src": "Card.cs", "test": "tests/CardTests.cs", "conf": 0.9}]
        mp.write_text(_json.dumps(m, ensure_ascii=False), encoding="utf-8")
        (root / "Card.cs").write_text("class Card { int r; }", encoding="utf-8")
        _sp.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-am", "c"],
                cwd=td, check=True)
        r = _testmap_run(["testmap", "affected", "--diff", "HEAD~1..HEAD", "--repo", td, "--json"], td)
        j = _json.loads(r.stdout)
        sug = [s for s in j["suggests"] if s["test"] == "tests/CardTests.cs"]
        check("逐邊守衛:壞邊跳/好邊留 sources=[]", r.returncode == 0 and len(sug) == 1
              and sug[0]["conf"] == 0.9 and sug[0]["sources"] == [], f"{r.returncode} {j}")
        # map 為目錄 → 總兜底 rc0
        mp.unlink(); mp.mkdir()
        r = _testmap_run(["testmap", "affected", "--diff", "HEAD~1..HEAD", "--repo", td, "--json"], td)
        check("map為目錄 rc0+null", r.returncode == 0
              and _json.loads(r.stdout)["map_built_at"] is None, f"{r.returncode} {r.stdout!r}")
        mp.rmdir()
        # 寫檔失敗:.lumos 換成檔案 → build rc2+json error
        import shutil
        shutil.rmtree(root / ".lumos")
        (root / ".lumos").write_text("x", encoding="utf-8")
        r = _testmap_run(["testmap", "build", "--repo", td, "--json"], td)
        check("寫檔失敗 rc2+json error", r.returncode == 2 and "error" in _json.loads(r.stdout),
              f"{r.returncode} {r.stdout!r}")


def t_slim_scan():
    """交付文字掃描器:五種懸空引用形態都要命中,保留指令不得誤報為移除指令。"""
    import tempfile as _tf
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-slimscan-"))
    scanner = str(_P(GRAPHCTL).parent / "slim-scan.py")

    f = root / "sample.md"
    f.write_text(
        "1 前綴型: 跑 `lumos pitfalls <md>` 掃隱患\n"
        "2 裸token型: 對抗審計 loop(`canary`/`refcheck`)\n"
        "3 skill型: 走 design-loop skill 打磨\n"
        "4 span帶參型: `loop status --gate` 問收斂\n"
        "5 裸散文型: canary 驗審計員醒著\n"
        "6 乾淨行: 用 `lumos search` 找節點\n",
        encoding="utf-8")

    r = subprocess.run([sys.executable, scanner, str(f), "--json"],
                       capture_output=True, text=True)
    check("slim-scan 有命中回 rc1", r.returncode == 1, r.stderr)
    import json as _j
    d = _j.loads(r.stdout)
    forms = {c["form"] for c in d["candidates"]}
    for want in ("prefixed", "bare-token", "skill-name", "span-with-args", "prose"):
        check(f"slim-scan 命中形態 {want}", want in forms, str(sorted(forms)))
    lines = {c["line"] for c in d["candidates"]}
    check("slim-scan 不誤報保留指令 search(第6行)", 6 not in lines, str(sorted(lines)))

    # 反事實:乾淨檔必須 rc0
    g = root / "clean.md"
    g.write_text("只提保留指令: `lumos search`、`lumos doctor`、`lumos guard list`\n",
                 encoding="utf-8")
    r2 = subprocess.run([sys.executable, scanner, str(g)], capture_output=True, text=True)
    check("slim-scan 乾淨檔 rc0", r2.returncode == 0, r2.stdout + r2.stderr)


def t_slim_scan_python():
    """★C1★ 交付的 CLI 產物自己的字串常數(印給使用者看的 warn/print 訊息)從未被
    掃描過——slim-scan.py 原本只拿來掃 markdown。用 `--python` 明確旗標(產物檔名
    `dist/scripts/lumos` 沒有 .py 副檔名,無法單靠副檔名自動判斷),ast 掃
    `ast.Constant` 的 str,套用既有的形態比對。真世界審計實測產物字串常數共 11 處
    指向已移除指令(init/update/self-audit/gov/anchor/canary/...);此處斷言至少
    命中三類:init/update/self-audit(spec 明列的最小驗收)。"""
    import tempfile as _tf
    from pathlib import Path as _P
    repo = _P(GRAPHCTL).parent.parent
    root = _P(_tf.mkdtemp(prefix="gctl-slimscanpy-"))
    dist_cli = root / "lumos"
    r = subprocess.run([sys.executable, str(repo / "scripts" / "slim-gen.py"),
                        "--outfile", str(dist_cli)],
                       capture_output=True, text=True)
    check("slim-scan --python fixture: 生成產物 rc0", r.returncode == 0, r.stdout + r.stderr)

    scanner = str(repo / "scripts" / "slim-scan.py")
    rs = subprocess.run([sys.executable, scanner, "--python", str(dist_cli), "--json"],
                        capture_output=True, text=True)
    check("★C1★ slim-scan --python 對產物有命中回 rc1", rs.returncode == 1,
          rs.stdout + rs.stderr)
    import json as _j
    d = _j.loads(rs.stdout)
    tokens = {c["token"] for c in d["candidates"]}
    for want in ("init", "self-audit"):   # update 2026-08-19 自期望移除:已入 slim-scan KEEP(精簡版有 update 了)
        check(f"★C1★ slim-scan --python 掃到產物字串常數指向已移除指令 {want}",
              want in tokens, str(sorted(tokens)))


def t_slim_scan_filename_fp():
    """★守衛真缺陷★:prose 形態假陽性——檔名(`./install.sh`/`scripts/install-hooks.sh`)
    被誤判成對已移除指令 `install` 的裸散文引用。原負向前瞻/後顧只排除反引號/字母/
    連字號,沒排除路徑分隔 `/`(前接)與副檔名 `.<ext>`(後接),導致「檔名」被當「指令引用」。
    ★別為了消假陽性連真陽性也殺掉★:真的裸散文引用(canary)仍要命中。"""
    import tempfile as _tf
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-slimscanfp-"))
    scanner = str(_P(GRAPHCTL).parent / "slim-scan.py")

    f = root / "sample.md"
    f.write_text(
        "1 檔名(相對路徑開頭,不得命中): 跑 `./install.sh` 安裝\n"
        "2 檔名(子路徑+副檔名,不得命中): 見 scripts/install-hooks.sh\n"
        "3 真裸散文(仍要命中): canary 驗審計員醒著\n",
        encoding="utf-8")
    r = subprocess.run([sys.executable, scanner, str(f), "--json"],
                       capture_output=True, text=True)
    import json as _j
    d = _j.loads(r.stdout)
    lines = {c["line"] for c in d["candidates"]}
    check("★假陽性修正★ `./install.sh` 不命中(第1行)", 1 not in lines, str(d["candidates"]))
    check("★假陽性修正★ scripts/install-hooks.sh 不命中(第2行)", 2 not in lines, str(d["candidates"]))
    check("★真陽性不受影響★ 真裸散文引用仍命中(第3行)", 3 in lines, str(d["candidates"]))


def t_slim_scan_window_centered():
    """★minor-1 回歸(2026-07-31 代碼審)★:`scan_python_file()` 的候選 `text` 欄位
    原本是「從常數字串**開頭**截前 120 字」,不是「以命中位置為中心」——真實案例
    `scripts/lumos:416-417` 的 docstring 壓平後 134 字,`lumos gov` 出現在第 123
    字,截斷後候選清單完全看不到命中的詞,人工逐條裁時無從判斷為什麼被標記。
    造一段填充文字 > 120 字、命中詞排在填充文字之後的 docstring,斷言 text 欄位
    包含該命中詞(修正前必失敗——開頭 120 字全是填充文字)。"""
    import tempfile as _tf
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-slimscanwin-"))
    scanner = str(_P(GRAPHCTL).parent / "slim-scan.py")

    pad = "filler " * 30    # 210 字元,遠超過 120,把命中詞推到第 120 字之後
    src = root / "sample.py"
    src.write_text(
        'def f():\n'
        '    """' + pad + '跑 `lumos gov` 才對"""\n'
        '    pass\n',
        encoding="utf-8")
    r = subprocess.run([sys.executable, scanner, "--python", str(src), "--json"],
                       capture_output=True, text=True)
    check("minor-1 回歸 fixture 有命中(rc1)", r.returncode == 1, r.stdout + r.stderr)
    import json as _j
    d = _j.loads(r.stdout)
    cands = [c for c in d["candidates"] if c["token"] == "gov"]
    check("命中已移除指令 gov", len(cands) >= 1, str(d["candidates"]))
    check("★視窗置中★ text 欄位包含命中詞 gov(不是被開頭 120 字填充文字截斷)",
          cands and all("gov" in c["text"] for c in cands), str(cands))


def t_slim_scan_window_uses_real_hit_position():
    """★minor-1 二輪回歸(2026-07-31 代碼審第二輪)★:`_windowed_text()` 原本用
    `.find(token)` 在整段正規化文字裡找 token「第一次出現的子字串」,不是
    `scan_line()` 實際判定命中的那個位置——兩者語意不同。token 常是別的詞的
    字首/字尾(如 `gov` 是 `governance` 的字首),那個「別的詞」若排在真命中詞
    前面、且間距超過視窗半徑(width=120 時半徑 58),視窗會開錯地方,`text`
    欄位完全看不到真正觸發規則的那段——`scripts/lumos:415-417` 那個實際案例
    只是「間距(~59字)恰好小於半徑」才勉強罩到,不是保證,重現後果需要間距
    拉大。

    造一段文字:先放 `governance`(含 `gov` 子字串,但不觸發任何比對形態——
    `gov` 只有 3 字,短於 prose 形態的最短門檻 4,且 `governance` 不含反引號
    /`lumos ` 前綴/skill 名),隔一段 > 58 字的填充文字,再放真正觸發
    prefixed 形態的 `lumos gov`。斷言 text 欄位包含 `lumos gov`(修正前必
    失敗——視窗會開在 `governance` 那個假命中點附近,離真命中 89 字遠,完全
    罩不到)。"""
    import tempfile as _tf
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-slimscanwin2-"))
    scanner = str(_P(GRAPHCTL).parent / "slim-scan.py")

    decoy = "governance "          # 含 gov 子字串,但不觸發任何比對規則
    pad = "filler " * 10           # 70 字 > 58(gov 視窗半徑),確保間距夠大
    src = root / "sample.py"
    src.write_text(
        'def f():\n'
        '    """' + decoy + pad + '跑 lumos gov 才對"""\n'
        '    pass\n',
        encoding="utf-8")
    r = subprocess.run([sys.executable, scanner, "--python", str(src), "--json"],
                       capture_output=True, text=True)
    check("minor-1 二輪回歸 fixture 有命中(rc1)", r.returncode == 1, r.stdout + r.stderr)
    import json as _j
    d = _j.loads(r.stdout)
    cands = [c for c in d["candidates"] if c["token"] == "gov"]
    check("命中已移除指令 gov(prefixed 形態)", len(cands) >= 1, str(d["candidates"]))
    check("★視窗中心=真命中位置★ text 欄位包含 `lumos gov`"
          "(不是被 governance 裡的 gov 誤導開窗)",
          cands and all("lumos gov" in c["text"] for c in cands), str(cands))


def t_slim_gen_loop_registration():
    """合成 fixture:迴圈註冊的指令在該砍時真的被砍掉。
    ★現行白名單下無真實對象(links/backlinks 都保留),故必須合成★(spec T-5)。"""
    import tempfile as _tf
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-slimgen-loop-"))
    src = root / "toy.py"
    src.write_text(
        "import argparse, sys\n"
        "def cmd_keepme():\n    print('keep'); return 0\n"
        "def cmd_dropme():\n    print('drop'); return 0\n"
        "def main():\n"
        "    ap = argparse.ArgumentParser()\n"
        "    sub = ap.add_subparsers(dest='cmd')\n"
        "    for name, hlp in (('keepme','k'), ('dropme','d')):\n"
        "        sub.add_parser(name, help=hlp)\n"
        "    args = ap.parse_args()\n"
        "    if args.cmd == 'keepme':\n        return cmd_keepme()\n"
        "    if args.cmd == 'dropme':\n        return cmd_dropme()\n"
        "    return 2\n"
        "if __name__ == '__main__':\n    sys.exit(main())\n",
        encoding="utf-8")

    gen = str(_P(GRAPHCTL).parent / "slim-gen.py")
    out = root / "out.py"
    r = subprocess.run([sys.executable, gen, "--src", str(src), "--outfile", str(out),
                        "--keep", "keepme", "--no-update-inject"], capture_output=True, text=True)
    check("slim-gen 合成 fixture rc0", r.returncode == 0, r.stdout + r.stderr)
    txt = out.read_text(encoding="utf-8")
    check("迴圈註冊的 dropme 被砍出註冊清單", "'dropme'" not in txt and '"dropme"' not in txt, txt[:400])
    check("迴圈註冊的 keepme 仍在", "keepme" in txt, txt[:400])
    check("cmd_dropme 函式被移除", "def cmd_dropme" not in txt, txt[:400])
    h = subprocess.run([sys.executable, str(out), "--help"], capture_output=True, text=True)
    check("產物 --help 不含 dropme", "dropme" not in h.stdout, h.stdout)


def t_slim_gen_nested_loop_registration():
    """★缺陷重現★(審查以合成 fixture 實地示範):保留指令用迴圈註冊「自己的」
    巢狀子指令時,那段迴圈不得被當成頂層指令迴圈整段砍空。

    `_is_registration_loop` 只看 body 有沒有 `X.add_parser(迴圈變數, ...)`,
    完全沒查 receiver `X` 是不是頂層 subparsers 變數(top_var)。otherkeep 底下
    的 `osub`(它自己的 add_subparsers 產物)長得跟頂層 `sub` 一樣的呼叫形狀,
    若不限 receiver,`collect_edits()`(以及 `main()` 印診斷用的 allc 掃描——
    兩邊是同一段未防護邏輯,不是各自獨立的問題)會把 osub 迴圈的元素("removeme"/
    "x2")拿去跟『頂層』keep 名單比對——這兩個名字當然不在裡面,於是判定
    kept=[]、整段迴圈砍空,即使 otherkeep 本身在保留清單裡。"""
    import tempfile as _tf
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-slimgen-nestedloop-"))
    src = root / "toy.py"
    src.write_text(
        "import argparse, sys\n"
        "def cmd_keepme():\n    print('keep'); return 0\n"
        "def cmd_dropme():\n    print('drop'); return 0\n"
        "def cmd_ocmd_removeme():\n    print('removeme'); return 0\n"
        "def cmd_ocmd_x2():\n    print('x2'); return 0\n"
        "def main():\n"
        "    ap = argparse.ArgumentParser()\n"
        "    sub = ap.add_subparsers(dest='cmd')\n"
        "    for name, hlp in (('keepme','k'), ('dropme','d')):\n"
        "        sub.add_parser(name, help=hlp)\n"
        "    p2 = sub.add_parser('otherkeep')\n"
        "    osub = p2.add_subparsers(dest='ocmd', required=True)\n"
        "    for _n, _h in (('removeme','h1'), ('x2','h2')):\n"
        "        osub.add_parser(_n, help=_h)\n"
        "    args = ap.parse_args()\n"
        "    if args.cmd == 'keepme':\n        return cmd_keepme()\n"
        "    if args.cmd == 'dropme':\n        return cmd_dropme()\n"
        "    if args.cmd == 'otherkeep':\n"
        "        if args.ocmd == 'removeme':\n            return cmd_ocmd_removeme()\n"
        "        if args.ocmd == 'x2':\n            return cmd_ocmd_x2()\n"
        "    return 2\n"
        "if __name__ == '__main__':\n    sys.exit(main())\n",
        encoding="utf-8")

    gen = str(_P(GRAPHCTL).parent / "slim-gen.py")
    out = root / "out.py"
    r = subprocess.run([sys.executable, gen, "--src", str(src), "--outfile", str(out),
                        "--keep", "keepme", "otherkeep", "--no-update-inject"], capture_output=True, text=True)
    check("slim-gen 巢狀迴圈 fixture rc0", r.returncode == 0, r.stdout + r.stderr)
    txt = out.read_text(encoding="utf-8")
    # ★缺陷重現★:直接查『迴圈本體』(osub.add_parser 呼叫)還在不在——不能只
    # 查 'removeme'/'x2' 字面值,那兩個字串在保留的 dispatch if 條件
    # (`args.ocmd == 'removeme'`)裡也會出現,不是可靠的氧化指標。
    check("★缺陷重現★ otherkeep 的巢狀註冊迴圈本體仍在",
          "osub.add_parser(_n" in txt, txt)
    check("cmd_ocmd_removeme 函式未被誤刪", "def cmd_ocmd_removeme" in txt, txt[:800])
    check("cmd_ocmd_x2 函式未被誤刪", "def cmd_ocmd_x2" in txt, txt[:800])
    check("otherkeep 本身仍在", "'otherkeep'" in txt, txt[:800])
    # ★頂層行為不得退化★:與 t_slim_gen_loop_registration 同款頂層迴圈砍法
    check("頂層迴圈 dropme 仍正確被砍", "'dropme'" not in txt and '"dropme"' not in txt, txt)
    check("頂層迴圈 keepme 仍在", "'keepme'" in txt, txt[:400])
    check("cmd_dropme 函式被移除", "def cmd_dropme" not in txt, txt[:400])

    h = subprocess.run([sys.executable, str(out), "--help"], capture_output=True, text=True)
    check("產物 --help 頂層不含 dropme", "dropme" not in h.stdout, h.stdout)
    check("產物 --help 頂層含 otherkeep", "otherkeep" in h.stdout, h.stdout)

    h2 = subprocess.run([sys.executable, str(out), "otherkeep", "--help"],
                        capture_output=True, text=True)
    check("otherkeep --help 列得出巢狀子指令 removeme",
          "removeme" in h2.stdout, h2.stdout + h2.stderr)
    check("otherkeep --help 列得出巢狀子指令 x2",
          "x2" in h2.stdout, h2.stdout + h2.stderr)


def t_slim_gen():
    """對真實 scripts/lumos 生成:產物 --help 只剩保留指令、compileall 過、無 dangling handler。"""
    import tempfile as _tf
    import re as _re
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-slimgen-"))
    gen = str(_P(GRAPHCTL).parent / "slim-gen.py")
    out = root / "lumos"

    r = subprocess.run([sys.executable, gen, "--outfile", str(out)],
                       capture_output=True, text=True)
    check("slim-gen 真檔 rc0", r.returncode == 0, r.stdout + r.stderr)
    check("產物沒有提交前併跑檢查的入口與函式(原檔有)", all(w in _P(GRAPHCTL).read_text(encoding="utf-8") and w not in out.read_text(encoding="utf-8")
                                                               for w in ('== ["commit-checks"]', "def _commit_checks_fork")))

    h = subprocess.run([sys.executable, str(out), "--help"], capture_output=True, text=True)
    m = _re.search(r"\{([a-z0-9,\-]+)\}", h.stdout)
    got = set(m.group(1).split(",")) if m else set()
    keep = set("""append archive backlinks context contracts decision-add decision-reindex
decision-supersede decisions delguard doctor export guard links lint map new query recent
rel-cascade search set show stale stats sync-verified-by""".split())
    check("產物 --help == 保留 26 支", got == keep, f"多={sorted(got-keep)} 少={sorted(keep-got)}")

    c = subprocess.run([sys.executable, "-W", "error::SyntaxWarning",
                        "-m", "py_compile", str(out)], capture_output=True, text=True)
    check("產物 py_compile 0 SyntaxWarning", c.returncode == 0, c.stderr)

    # dangling handler = 0:產物內被呼叫但未定義的 cmd_*/run_* 名稱
    import ast as _ast
    tree = _ast.parse(out.read_text(encoding="utf-8"))
    # ★類別也算「定義過」★(2026-09-07 全 repo 審視 #9):這條原本只認 FunctionDef,
    # 於是新加的 _LumosParser(自訂錯誤訊息用的 ArgumentParser 子類)被誤判成懸空——
    # 它其實好好地在產物裡。判準漏了一種定義形式,不是產物有問題。
    defined = {n.name for n in _ast.walk(tree)
               if isinstance(n, (_ast.FunctionDef, _ast.AsyncFunctionDef, _ast.ClassDef))}
    called = {c.func.id for c in _ast.walk(tree)
              if isinstance(c, _ast.Call) and isinstance(c.func, _ast.Name)}
    dangling = {n for n in (called - defined) if n.startswith(("cmd_", "run_", "_"))}
    check("產物 dangling handler = 0", not dangling, str(sorted(dangling)))

    # slim 產物 delguard 功能煙霧(AST 閉包完整性:helper/常數都要被帶進產物)
    droot, dgr = _mk_delguard_repo()
    ds = subprocess.run([sys.executable, str(out), "delguard", "--staged"],
                        capture_output=True, text=True, cwd=str(droot))
    check("slim delguard rc0", ds.returncode == 0, ds.stderr[:300])
    check("slim delguard 命中警告", "refreshPaywayCredentials" in ds.stdout and "退場前自問" in ds.stdout, ds.stdout[:300])

    # slim 交付範本的「N 支」宣稱與 keep 清單同步(2026-08-11 code review 抓到三處 24 支殘留)
    tpl_root = _P(GRAPHCTL).parent.parent / "slim"
    for tpl in ("README.md", "claude-block.md", "skills/lumos-project-notes/reference.md"):
        txt = (tpl_root / tpl).read_text(encoding="utf-8")
        claims = _re.findall(r"(\d+) 支(?:指令|頂層命令|子集)", txt)
        check(f"slim 範本 {tpl} 支數宣稱與 keep 同步", claims and all(int(c) == len(keep) for c in claims),
              f"{tpl}: claims={claims} keep={len(keep)}")
    import shutil as _sh
    _sh.rmtree(droot, ignore_errors=True)


def t_slim_gen_keeps_comments():
    """★行級手術的存在理由★:產物必須保住註解密度。
    若有人把生成器改回 ast.unparse(語法樹無註解),密度會掉到 0,這條翻紅。

    2026-07-31 二次校正(接手收尾,對抗實測後再改一次):任意百分比門檻(≥50%/
    ≥60%)沒有意義——砍多砍少都會動它,不是行級手術這個設計本身的性質。真正
    該鎖的是「註解密度沒有下降」,那才是行級手術(相對 ast.unparse)的實質保證,
    照樣抓得住 ast.unparse(密度歸零)。哨兵改成 test_lumos.py 260→94 那條事故
    脈絡註解——它出現兩處:一處在模組層 TEST_PROFILES dict 字面值裡(module-level
    語句,不受函式級刪除影響)、一處在保留指令可達閉包內的 discover_test_methods()
    裡,兩種情況都保證留在產物中,比綁在某支可能被砍的函式內更穩。原哨兵 W4
    位於 _link_or_copy(只被 _install_skills → cmd_install/cmd_uninstall 呼叫,
    兩支都在移除清單),被正當砍掉不是生成器的錯,是 brief 挑錯哨兵。"""
    import tempfile as _tf
    from pathlib import Path as _P
    repo = _P(GRAPHCTL).parent.parent
    out = _P(_tf.mkdtemp(prefix="gctl-slimcmt-")) / "lumos"
    r = subprocess.run([sys.executable, str(repo / "scripts" / "slim-gen.py"),
                        "--outfile", str(out)], capture_output=True, text=True)
    check("slim-gen rc0", r.returncode == 0, r.stdout + r.stderr)

    def _density(p):
        lines = _P(p).read_text(encoding="utf-8").splitlines()
        c = sum(1 for ln in lines if ln.lstrip().startswith("#"))
        return c, len(lines), (c / len(lines) if lines else 0)

    sc, sl, sd = _density(repo / "scripts" / "lumos")
    oc, ol, od = _density(out)
    # ★密度不得低於原檔的 90%★:抓得住 unparse(密度歸零),又不因砍多砍少假紅
    check(f"★產物註解密度未下降★(原 {sc}/{sl}={sd:.1%} → 產物 {oc}/{ol}={od:.1%})",
          od >= sd * 0.9, f"密度掉到 {od:.1%}")
    # 哨兵:一條確實留在產物裡的事故脈絡註解(選在保留側函式內)
    txt = _P(out).read_text(encoding="utf-8")
    check("事故脈絡註解仍在(實測 test_lumos.py 260→94 那條)",
          "260→94" in txt, "哨兵註解不見了")


def t_slim_install_no_project_touch():
    """★反事實(2026-07-31 [S3] 第三次裁定,換形狀非放鬆)★:安裝器**會**動專案層
    的 CLAUDE.md——當專案沒有完整版 `LUMOS:GRAPH-DISCIPLINE` 區塊時,精簡版區塊
    插在檔首「# 標題」之後(不是檔尾),既有內容原封不動地被保留、只是位置往後
    挪。斷言:①既有內容仍完整存在(順序不變,只是被插入點隔開)②`.git/config`
    前後相同(裁定沒開放碰 git 設定)③除 CLAUDE.md 外,worktree 內不新增/修改
    任何檔案。且不得無備份覆寫既有機器層資產。"""
    import tempfile as _tf, os as _os, shutil as _sh
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-sliminst-"))

    # 造一個假交付包
    pkg = root / "pkg"
    (pkg / "scripts").mkdir(parents=True)
    (pkg / "skills" / "lumos-project-notes").mkdir(parents=True)
    (pkg / "scripts" / "lumos").write_text("#!/usr/bin/env python3\nprint('slim')\n",
                                           encoding="utf-8")
    (pkg / "scripts" / "lumos").chmod(0o755)
    (pkg / "skills" / "lumos-project-notes" / "SKILL.md").write_text("# skill\n",
                                                                     encoding="utf-8")
    repo = _P(GRAPHCTL).parent.parent
    _slim_copy_install_files(pkg)

    # 造一個假專案 repo —— CLAUDE.md 帶既有內容、無完整版紀律區塊(模擬一般專案)
    proj = root / "proj"
    proj.mkdir()
    subprocess.run(["git", "init", "-q", str(proj)], check=True)
    heading = "# 專案紀律\n"
    rest = "\n這是既有內容,一個位元組都不該被動。\n引用 lumos-project-notes 9 次(模擬 Landmark)。\n"
    claude_md_original = heading + rest
    (proj / "CLAUDE.md").write_text(claude_md_original, encoding="utf-8")
    (proj / "scripts").mkdir()
    (proj / "scripts" / "own.py").write_text("print(1)\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(proj), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(proj), "-c", "user.email=t@t", "-c", "user.name=t",
                    "commit", "-qm", "init"], check=True)
    cfg_before = (proj / ".git" / "config").read_text(encoding="utf-8")

    fake_home = root / "home"
    (fake_home / ".local" / "bin").mkdir(parents=True)
    env = dict(_os.environ, HOME=str(fake_home))
    r = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj),
                       capture_output=True, text=True, env=env)
    check("安裝器 rc0", r.returncode == 0, r.stdout + r.stderr)

    st = subprocess.run(["git", "-C", str(proj), "status", "--porcelain"],
                        capture_output=True, text=True)
    porcelain_lines = [ln for ln in st.stdout.splitlines() if ln.strip()]
    check("★除 CLAUDE.md 外不新增/修改任何檔案★ porcelain 只有一條且是 CLAUDE.md",
          porcelain_lines == [" M CLAUDE.md"], st.stdout)
    check("★專案 .git/config 前後相同★",
          (proj / ".git" / "config").read_text(encoding="utf-8") == cfg_before, "")

    claude_md_after = (proj / "CLAUDE.md").read_text(encoding="utf-8")
    check("★插入點=檔首標題之後★ 精簡版區塊緊接在第一行標題後",
          claude_md_after.startswith(heading + "<!-- LUMOS-SLIM:START -->"),
          claude_md_after[:200])
    check("★sentinel 外內容 byte-equal★ 標題之後的原內容原封不動接在區塊之後",
          claude_md_after.endswith(rest), claude_md_after[-200:])
    check("★純插入,不動既有 byte★ 挖掉中間插入的區塊後可還原成原檔",
          claude_md_after[:len(heading)] + claude_md_after[-len(rest):] == claude_md_original,
          "")
    check("★附加而非覆蓋★ sentinel 區塊確實被加上",
          "<!-- LUMOS-SLIM:START -->" in claude_md_after
          and "<!-- LUMOS-SLIM:END -->" in claude_md_after, "")
    check("沒有完整版區塊時不產生 FULL-BACKUP",
          "<!-- LUMOS-SLIM:FULL-BACKUP:NONE -->" in claude_md_after, claude_md_after)

    check("全域指令已裝", (fake_home / ".local" / "bin" / "lumos").exists(), "")
    check("skill 已實體複製(非 symlink)",
          (fake_home / ".claude" / "skills" / "lumos-project-notes" / "SKILL.md").is_file()
          and not (fake_home / ".claude" / "skills" / "lumos-project-notes").is_symlink(), "")
    check("不裝任何 Claude hook",
          not (fake_home / ".claude" / "hooks").exists(), "")

    # ★反誤傷★:既有一般檔不得被刪
    (fake_home / ".local" / "bin" / "lumos").unlink()
    (fake_home / ".local" / "bin" / "lumos").write_text("USER OWN\n", encoding="utf-8")
    r2 = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    check("既有一般檔 → 拒絕 rc2", r2.returncode == 2, r2.stdout + r2.stderr)
    check("既有一般檔內容未被動",
          (fake_home / ".local" / "bin" / "lumos").read_text(encoding="utf-8") == "USER OWN\n", "")


def t_slim_install_claude_md_idempotent():
    """★冪等★:install.sh 對 CLAUDE.md 的附加重跑兩次,只應出現一塊 sentinel
    區塊,且第二次跑完的檔案內容與第一次完全 byte-equal(不疊出第二塊、不因
    重跑而漂移)。用 --force 讓第二次的 bin/skill 碰撞放行,聚焦驗證 CLAUDE.md
    這一段的冪等性。"""
    import tempfile as _tf, os as _os, shutil as _sh
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-sliminst-idem-"))

    pkg = root / "pkg"
    (pkg / "scripts").mkdir(parents=True)
    (pkg / "skills" / "lumos-project-notes").mkdir(parents=True)
    (pkg / "scripts" / "lumos").write_text("#!/usr/bin/env python3\nprint('slim')\n",
                                           encoding="utf-8")
    (pkg / "scripts" / "lumos").chmod(0o755)
    (pkg / "skills" / "lumos-project-notes" / "SKILL.md").write_text("# skill\n",
                                                                     encoding="utf-8")
    _slim_copy_install_files(pkg)

    proj = root / "proj"
    proj.mkdir()
    (proj / "CLAUDE.md").write_text("# 既有專案紀律\n\n不該被動的一段文字。\n",
                                    encoding="utf-8")

    fake_home = root / "home"
    (fake_home / ".local" / "bin").mkdir(parents=True)
    env = dict(_os.environ, HOME=str(fake_home))

    r1 = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    check("第一次安裝 rc0", r1.returncode == 0, r1.stdout + r1.stderr)
    after_1 = (proj / "CLAUDE.md").read_text(encoding="utf-8")
    check("第一次跑完只有一塊 sentinel",
          after_1.count("<!-- LUMOS-SLIM:START -->") == 1, after_1)

    r2 = subprocess.run(["bash", str(pkg / "install.sh"), "--force"], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    check("第二次安裝(--force)rc0", r2.returncode == 0, r2.stdout + r2.stderr)
    after_2 = (proj / "CLAUDE.md").read_text(encoding="utf-8")

    check("★冪等★ 重跑後仍只有一塊 sentinel(沒疊出第二塊)",
          after_2.count("<!-- LUMOS-SLIM:START -->") == 1, after_2)
    check("★冪等★ 重跑後 CLAUDE.md 內容與第一次 byte-equal",
          after_2 == after_1, "第一次:\n" + after_1 + "\n第二次:\n" + after_2)


def t_slim_uninstall_removes_claude_md_block():
    """★可移除★:uninstall.sh 要能乾淨拿掉 install.sh 附加的 CLAUDE.md 區塊,
    卸載後 CLAUDE.md 回到原樣 byte-equal(既有內容原封不動,sentinel 區塊消失)。
    另驗「CLAUDE.md 原本不存在」這個邊界:安裝時新建的檔案,卸載後應連檔案本身
    一起消失(回到「原本沒有這個檔案」的狀態),不是留一個空檔。"""
    import tempfile as _tf, os as _os, shutil as _sh
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-sliminst-rm-"))
    repo = _P(GRAPHCTL).parent.parent

    pkg = root / "pkg"
    (pkg / "scripts").mkdir(parents=True)
    (pkg / "skills" / "lumos-project-notes").mkdir(parents=True)
    (pkg / "scripts" / "lumos").write_text("#!/usr/bin/env python3\nprint('slim')\n",
                                           encoding="utf-8")
    (pkg / "scripts" / "lumos").chmod(0o755)
    (pkg / "skills" / "lumos-project-notes" / "SKILL.md").write_text("# skill\n",
                                                                     encoding="utf-8")
    _slim_copy_install_files(pkg)
    _slim_copy_uninstall_files(pkg)

    # 情境一:CLAUDE.md 已有既有內容
    proj_a = root / "proj_a"
    proj_a.mkdir()
    original_a = "# 既有專案紀律\n\n不該被動的一段文字,卸載後要原封不動。\n"
    (proj_a / "CLAUDE.md").write_text(original_a, encoding="utf-8")

    fake_home = root / "home"
    (fake_home / ".local" / "bin").mkdir(parents=True)
    env = dict(_os.environ, HOME=str(fake_home))

    ri = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj_a),
                        capture_output=True, text=True, env=env)
    check("移除測試前置:install.sh rc0", ri.returncode == 0, ri.stdout + ri.stderr)
    check("移除測試前置:sentinel 確實已附加",
          "<!-- LUMOS-SLIM:START -->" in (proj_a / "CLAUDE.md").read_text(encoding="utf-8"), "")

    ru = subprocess.run(["bash", str(pkg / "uninstall.sh"), "--force"], cwd=str(proj_a),
                        capture_output=True, text=True, env=env)
    check("uninstall.sh rc0", ru.returncode == 0, ru.stdout + ru.stderr)
    check("★可移除★ 卸載後 CLAUDE.md 回到原樣 byte-equal",
          (proj_a / "CLAUDE.md").read_text(encoding="utf-8") == original_a,
          (proj_a / "CLAUDE.md").read_text(encoding="utf-8"))

    # 情境二:CLAUDE.md 原本不存在 → 安裝時新建 → 卸載後應連檔案一起消失
    proj_b = root / "proj_b"
    proj_b.mkdir()
    (proj_b / ".git").mkdir()   # ★install.sh 注入目標守衛第一層要求★:CLAUDE.md
                                 # 情境本身就是「原本不存在」,守衛改靠 .git 判定專案根
    fake_home_b = root / "home_b"
    (fake_home_b / ".local" / "bin").mkdir(parents=True)
    env_b = dict(_os.environ, HOME=str(fake_home_b))

    rib = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj_b),
                         capture_output=True, text=True, env=env_b)
    check("情境二前置:install.sh rc0", rib.returncode == 0, rib.stdout + rib.stderr)
    check("情境二前置:CLAUDE.md 因安裝而新建",
          (proj_b / "CLAUDE.md").exists(), "")

    rub = subprocess.run(["bash", str(pkg / "uninstall.sh"), "--force"], cwd=str(proj_b),
                         capture_output=True, text=True, env=env_b)
    check("情境二:uninstall.sh rc0", rub.returncode == 0, rub.stdout + rub.stderr)
    check("★可移除(邊界)★ 原本不存在的 CLAUDE.md,卸載後連檔案本身一併消失",
          not (proj_b / "CLAUDE.md").exists(), "")

    # 情境三([S3] 第三次裁定核心):CLAUDE.md 已有完整版 LUMOS:GRAPH-DISCIPLINE
    # 區塊 —— install 應把它整段換成精簡版區塊(原位置),uninstall 應能位元組
    # 級把完整版區塊原文還原回去,最終與安裝前完全 byte-equal(含完整版內容
    # 一字不差)。
    proj_c = root / "proj_c"
    proj_c.mkdir()
    original_c = (
        "# 專案標題\n\n"
        "<!-- LUMOS:GRAPH-DISCIPLINE:START v1.0 — 自動注入/更新,勿手改本區塊 -->\n"
        "## 完整版紀律\n\n這裡引用 design-loop/code-loop 一堆本包沒交付的指令。\n"
        "<!-- LUMOS:GRAPH-DISCIPLINE:END -->\n\n"
        "## 專案自訂章節\n\n這段在完整版區塊之後,卸載後要一字不差還原。\n"
    )
    (proj_c / "CLAUDE.md").write_text(original_c, encoding="utf-8")
    fake_home_c = root / "home_c"
    (fake_home_c / ".local" / "bin").mkdir(parents=True)
    env_c = dict(_os.environ, HOME=str(fake_home_c))

    ric = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj_c),
                         capture_output=True, text=True, env=env_c)
    check("情境三前置:install.sh rc0", ric.returncode == 0, ric.stdout + ric.stderr)
    after_install_c = (proj_c / "CLAUDE.md").read_text(encoding="utf-8")
    check("情境三:完整版區塊已消失", "LUMOS:GRAPH-DISCIPLINE" not in after_install_c,
          after_install_c)

    ruc = subprocess.run(["bash", str(pkg / "uninstall.sh"), "--force"], cwd=str(proj_c),
                         capture_output=True, text=True, env=env_c)
    check("情境三:uninstall.sh rc0", ruc.returncode == 0, ruc.stdout + ruc.stderr)
    check("★位元組級還原★ 卸載後 CLAUDE.md 與安裝前完全 byte-equal(含完整版原文)",
          (proj_c / "CLAUDE.md").read_text(encoding="utf-8") == original_c,
          (proj_c / "CLAUDE.md").read_text(encoding="utf-8"))


def t_slim_install_replaces_full_discipline_block_in_place():
    """★[S3] 第三次裁定核心,正向細節★:完整版 `LUMOS:GRAPH-DISCIPLINE` 區塊被
    整段換成精簡版區塊時,①換的位置是原地(不是搬到檔尾)②區塊前後的既有內容
    byte-equal 保留③備份標記(FULL-BACKUP:BASE64)base64 解碼後與完整版原文
    (含 START/END sentinel 本身)逐位元組相同——這是 uninstall 能位元組級還原
    的前提,若編碼時漏字/多字,還原一定跟著錯,故單獨對備份內容本身斷言,不能
    只靠「跑完 uninstall 剛好對上」這種間接驗法。"""
    import base64 as _b64, tempfile as _tf, os as _os, shutil as _sh
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-sliminst-full-"))
    repo = _P(GRAPHCTL).parent.parent

    pkg = root / "pkg"
    (pkg / "scripts").mkdir(parents=True)
    (pkg / "skills" / "lumos-project-notes").mkdir(parents=True)
    (pkg / "scripts" / "lumos").write_text("#!/usr/bin/env python3\nprint('slim')\n",
                                           encoding="utf-8")
    (pkg / "scripts" / "lumos").chmod(0o755)
    (pkg / "skills" / "lumos-project-notes" / "SKILL.md").write_text("# skill\n",
                                                                     encoding="utf-8")
    _slim_copy_install_files(pkg)

    proj = root / "proj"
    proj.mkdir()
    prefix = "# 專案標題\n\n這段在完整版區塊之前,不該被動。\n\n"
    full_block = (
        "<!-- LUMOS:GRAPH-DISCIPLINE:START v1.0 — 自動注入/更新,勿手改本區塊 -->\n"
        "## 完整版紀律\n\n這裡引用 design-loop/code-loop 一堆本包沒交付的指令。\n"
        "<!-- LUMOS:GRAPH-DISCIPLINE:END -->\n"
    )
    suffix = "\n## 專案自訂章節\n\n這段在完整版區塊之後,不該被動。\n"
    original = prefix + full_block + suffix
    (proj / "CLAUDE.md").write_text(original, encoding="utf-8")

    fake_home = root / "home"
    (fake_home / ".local" / "bin").mkdir(parents=True)
    env = dict(_os.environ, HOME=str(fake_home))

    r = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj),
                       capture_output=True, text=True, env=env)
    check("install.sh rc0", r.returncode == 0, r.stdout + r.stderr)

    after = (proj / "CLAUDE.md").read_text(encoding="utf-8")
    check("★完整版區塊整段消失★", "LUMOS:GRAPH-DISCIPLINE" not in after, after)
    check("★原地取代,非搬到檔尾★ 區塊前的內容緊接精簡版區塊開頭",
          after.startswith(prefix + "<!-- LUMOS-SLIM:START -->"), after[:len(prefix) + 60])
    check("★區塊後的既有內容 byte-equal★", after.endswith(suffix), after[-100:])
    check("只有一塊精簡版 sentinel", after.count("<!-- LUMOS-SLIM:START -->") == 1, after)

    import re as _re
    m = _re.search(r"<!-- LUMOS-SLIM:FULL-BACKUP:BASE64:([A-Za-z0-9+/=]*) -->", after)
    check("★備份標記存在且是 BASE64(非 NONE)★", m is not None, after)
    if m:
        decoded = _b64.b64decode(m.group(1)).decode("utf-8")
        check("★備份逐位元組等於完整版原文(含 sentinel 本身)★", decoded == full_block,
              f"decoded={decoded!r}\nexpected={full_block!r}")


def t_slim_install_backup_survives_idempotent_reinstall():
    """★冪等 × 備份不可漂移★:已用完整版區塊裝過一次(備份已編碼進精簡版區塊)
    後,重跑安裝器(--force,繞過 bin/skill 已存在的碰撞檢查)不應該:①因為這次
    掃描不到「活著的」完整版區塊(它已被第一次跑掉換走了)就誤判成「原本沒有」
    把備份洗成 NONE ②把備份重新 base64 一次疊出雙層編碼。斷言重跑後 CLAUDE.md
    內容與第一次跑完 byte-equal。"""
    import tempfile as _tf, os as _os, shutil as _sh
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-sliminst-full-idem-"))
    repo = _P(GRAPHCTL).parent.parent

    pkg = root / "pkg"
    (pkg / "scripts").mkdir(parents=True)
    (pkg / "skills" / "lumos-project-notes").mkdir(parents=True)
    (pkg / "scripts" / "lumos").write_text("#!/usr/bin/env python3\nprint('slim')\n",
                                           encoding="utf-8")
    (pkg / "scripts" / "lumos").chmod(0o755)
    (pkg / "skills" / "lumos-project-notes" / "SKILL.md").write_text("# skill\n",
                                                                     encoding="utf-8")
    _slim_copy_install_files(pkg)

    proj = root / "proj"
    proj.mkdir()
    original = (
        "<!-- LUMOS:GRAPH-DISCIPLINE:START v1.0 -->\n完整版內容\n"
        "<!-- LUMOS:GRAPH-DISCIPLINE:END -->\n"
    )
    (proj / "CLAUDE.md").write_text(original, encoding="utf-8")

    fake_home = root / "home"
    (fake_home / ".local" / "bin").mkdir(parents=True)
    env = dict(_os.environ, HOME=str(fake_home))

    r1 = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    check("第一次安裝(有完整版區塊)rc0", r1.returncode == 0, r1.stdout + r1.stderr)
    after_1 = (proj / "CLAUDE.md").read_text(encoding="utf-8")
    check("第一次跑完備份是 BASE64(前置條件)",
          "FULL-BACKUP:BASE64:" in after_1, after_1)

    r2 = subprocess.run(["bash", str(pkg / "install.sh"), "--force"], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    check("第二次安裝(--force)rc0", r2.returncode == 0, r2.stdout + r2.stderr)
    after_2 = (proj / "CLAUDE.md").read_text(encoding="utf-8")

    check("★冪等★ 重跑後仍只有一塊 sentinel", after_2.count("<!-- LUMOS-SLIM:START -->") == 1,
          after_2)
    check("★備份沒被洗掉/沒被二次包裹★ 重跑後內容與第一次 byte-equal",
          after_2 == after_1, "第一次:\n" + after_1 + "\n第二次:\n" + after_2)

    # 收尾:確認這份備份仍然能被 uninstall 正確用來還原
    _slim_copy_uninstall_files(pkg)
    ru = subprocess.run(["bash", str(pkg / "uninstall.sh"), "--force"], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    check("重跑兩次後仍可正確卸載還原 rc0", ru.returncode == 0, ru.stdout + ru.stderr)
    check("★重跑後的備份依然位元組級可還原★",
          (proj / "CLAUDE.md").read_text(encoding="utf-8") == original,
          (proj / "CLAUDE.md").read_text(encoding="utf-8"))


def t_slim_claude_block_curation():
    """★策展正確性(spec [S3] 第三次裁定)★:`slim/claude-block.md` 是策展後的
    「取代完整版紀律區塊」範本——斷言①不含依賴已移除指令才有意義的字串(這些
    技能/指令本包沒交付,留著會讓接手者的 Claude 去撲空)②含仍然有效、已從
    完整版策展吸收進來的內容(合約鏈/summary 符號/regen 重生標記/frontmatter
    欄位)。"""
    from pathlib import Path as _P
    p = _P(GRAPHCTL).parent.parent / "slim" / "claude-block.md"
    txt = p.read_text(encoding="utf-8")

    for bad in ("design-loop", "code-loop", "core-knowledge", "pitfalls",
                "spec-trace", "signoff", "lumos init", "lumos update"):
        check(f"★策展:不含已移除指令/skill 字串★ 「{bad}」", bad not in txt, "")

    for good in ("★INVARIANT★", "★DEBT★", "[test:", "FLOW:", "KEY:", "valid_under",
                 "佚失:"):
        check(f"★策展:含仍有效的內容★ 「{good}」", good in txt, "")

    # ★交付文字掃描器也要掃這份範本★(它會被原封不動裝進使用者的 CLAUDE.md)
    scanner = str(_P(GRAPHCTL).parent / "slim-scan.py")
    r = subprocess.run([sys.executable, scanner, str(p), "--json"],
                       capture_output=True, text=True)
    import json as _j5
    cands = _j5.loads(r.stdout)["candidates"] if r.stdout.strip() else []
    check("claude-block.md 無懸空引用(移除指令/skill 名)", not cands, str(cands))

    # sentinel 完整性 + FULL-BACKUP 佔位符存在(install.sh 靠字面替換這個佔位符)
    check("含開始 sentinel", "<!-- LUMOS-SLIM:START -->" in txt, "")
    check("含結束 sentinel", txt.rstrip().endswith("<!-- LUMOS-SLIM:END -->"), txt[-80:])
    check("含 FULL-BACKUP:NONE 佔位符(install.sh 靠字面替換)",
          "<!-- LUMOS-SLIM:FULL-BACKUP:NONE -->" in txt, "")


def _slim_copy_install_files(pkg_dir):
    """複製 `install.sh`(薄殼)+ `install.py`(★真正邏輯所在★,取代舊版把全部
    行為寫在 install.sh 裡的做法)+ `claude-block.md`(安裝器讀的外部範本)到
    `pkg_dir`——★三者缺一不可★:`install.sh` 現在只做兩件事(定位套件目錄、
    挑一支可用的 python 直譯器),真正動作全轉發給同目錄下的 `install.py`,
    少了它 `install.sh` 會 rc2(找不到 install.py)或直接失敗。"""
    from pathlib import Path as _P
    import shutil as _sh
    pkg_dir = _P(pkg_dir)
    repo = _P(GRAPHCTL).parent.parent
    pkg_dir.mkdir(parents=True, exist_ok=True)
    for name in ("install.sh", "install.py"):
        _sh.copy2(repo / "slim" / name, pkg_dir / name)
    (pkg_dir / "install.sh").chmod(0o755)
    _sh.copy2(repo / "slim" / "claude-block.md", pkg_dir / "claude-block.md")


def _slim_copy_uninstall_files(pkg_dir):
    """複製 `uninstall.sh`(薄殼)+ `uninstall.py`(真正邏輯)到 `pkg_dir`——
    與 `_slim_copy_install_files` 對稱,同款理由。"""
    _need_src("slim")
    from pathlib import Path as _P
    import shutil as _sh
    pkg_dir = _P(pkg_dir)
    repo = _P(GRAPHCTL).parent.parent
    pkg_dir.mkdir(parents=True, exist_ok=True)
    for name in ("uninstall.sh", "uninstall.py"):
        _sh.copy2(repo / "slim" / name, pkg_dir / name)
    (pkg_dir / "uninstall.sh").chmod(0o755)


def _slim_make_pkg_at(pkg_dir):
    """建一個「長得像本包」的假交付包(scripts/lumos + install.sh/.py + skill)
    在指定路徑——供 get.sh/uninstall.py 測試共用。★不寫死內容★:lumos 腳本
    內容隨呼叫端傳入,好讓 uninstall 的 sha256 比對測試能控制「符合」與
    「不符合」兩種情境。"""
    _need_src("slim")
    from pathlib import Path as _P
    pkg_dir = _P(pkg_dir)
    (pkg_dir / "scripts").mkdir(parents=True, exist_ok=True)
    (pkg_dir / "skills" / "lumos-project-notes").mkdir(parents=True, exist_ok=True)
    (pkg_dir / "scripts" / "lumos").write_text(
        "#!/usr/bin/env python3\nprint('slim')\n", encoding="utf-8")
    (pkg_dir / "scripts" / "lumos").chmod(0o755)
    (pkg_dir / "skills" / "lumos-project-notes" / "SKILL.md").write_text(
        "# skill\n", encoding="utf-8")
    _slim_copy_install_files(pkg_dir)
    return pkg_dir


def t_slim_uninstall_backs_up_and_preserves_custom_files():
    """★反誤傷①(卸載)★:先裝、再往 skill 目錄塞使用者自訂檔 → 跑 uninstall →
    斷言備份存在且自訂檔在備份裡、~/.claude/settings.json 與 hooks/ 未被建立
    或刪除(卸載腳本壓根不該碰這兩個路徑)。"""
    import tempfile as _tf, os as _os
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-slimuninst-"))
    (root / ".git").mkdir()   # ★install.sh 注入目標守衛第一層要求★:root 本身就是
                               # install.sh 的目標 cwd,標記一下讓它看起來像專案根
    repo = _P(GRAPHCTL).parent.parent

    fake_home = root / "home"
    pkg = _slim_make_pkg_at(fake_home / ".lumos-slim")   # ★固定落點★,uninstall.sh 硬編此路徑
    (fake_home / ".local" / "bin").mkdir(parents=True)
    env = dict(_os.environ, HOME=str(fake_home))

    r = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(root),
                       capture_output=True, text=True, env=env)
    check("uninstall 測試前置:install.sh rc0", r.returncode == 0, r.stdout + r.stderr)

    # 使用者在 skill 目錄裡塞了自己的檔
    custom = fake_home / ".claude" / "skills" / "lumos-project-notes" / "my-own-notes.txt"
    custom.write_text("使用者自訂內容,不該被吃掉\n", encoding="utf-8")

    check("卸載前 settings.json 不存在(前置條件)",
          not (fake_home / ".claude" / "settings.json").exists(), "")
    check("卸載前 hooks/ 不存在(前置條件)",
          not (fake_home / ".claude" / "hooks").exists(), "")

    uninstall_sh = str(repo / "slim" / "uninstall.sh")
    r2 = subprocess.run(["bash", uninstall_sh], cwd=str(root),
                        capture_output=True, text=True, env=env)
    check("uninstall.sh rc0", r2.returncode == 0, r2.stdout + r2.stderr)

    skills_dir = fake_home / ".claude" / "skills"
    # ★2026-08-03 行為變更(真機驗證 MINOR⑤)★:備份不再留在 ~/.claude/skills/
    # ——那是 Claude Code 掃描 skill 的目錄,留在那裡會被當成一個新 skill 載入。
    _bak_root = fake_home / ".local" / "share" / "lumos-slim" / "backups"
    baks = sorted(_bak_root.glob("lumos-project-notes.bak.*")) if _bak_root.is_dir() else []
    check("★備份★不得★留在 ~/.claude/skills/(會被當成新 skill 載入)★",
          not list(skills_dir.glob("lumos-project-notes.bak.*")),
          str(sorted(x.name for x in skills_dir.iterdir())) if skills_dir.is_dir() else "(無)")
    check("★備份存在★ skill 目錄被備份成 .bak.<timestamp>而非直接刪除",
          len(baks) == 1, str(list(skills_dir.iterdir())))
    check("原 skill 路徑已不存在(被 mv 走,不是複製殘留)",
          not (skills_dir / "lumos-project-notes").exists(), "")
    if baks:
        check("★自訂檔在備份裡★", (baks[0] / "my-own-notes.txt").is_file(), str(list(baks[0].iterdir())))
        check("★自訂檔內容未被動★",
              (baks[0] / "my-own-notes.txt").read_text(encoding="utf-8") == "使用者自訂內容,不該被吃掉\n", "")

    check("★絕不碰★ settings.json 卸載後仍不存在(未被建立)",
          not (fake_home / ".claude" / "settings.json").exists(), "")
    check("★絕不碰★ hooks/ 卸載後仍不存在(未被建立或刪除)",
          not (fake_home / ".claude" / "hooks").exists(), "")
    check("全域指令已移除", not (fake_home / ".local" / "bin" / "lumos").exists(), "")


def t_slim_uninstall_refuses_foreign_bin():
    """★反誤傷②(卸載)★:把 ~/.local/bin/lumos 換成使用者自己的一般檔 → 跑
    uninstall → 斷言 rc=1(★2026-07-31 改版:安全性跳過,不是硬錯誤,見 rc
    語意三段式★)且該檔內容未被動。★2026-07-31 步驟獨立化改版★:bin 判定不符
    不再用 `exit` 中止整支腳本——skill 目錄這一步與 bin 的比對結果無關,應該
    照常執行(備份/移除)。獨立性的正面回歸測試見
    `t_slim_uninstall_bin_refusal_does_not_block_claude_md_restore`(驗
    CLAUDE.md 那一步)。"""
    import tempfile as _tf, os as _os
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-slimuninstfp-"))
    (root / ".git").mkdir()   # ★install.sh 注入目標守衛第一層要求★(見上一測試同款註解)
    repo = _P(GRAPHCTL).parent.parent

    fake_home = root / "home"
    pkg = _slim_make_pkg_at(fake_home / ".lumos-slim")
    (fake_home / ".local" / "bin").mkdir(parents=True)
    env = dict(_os.environ, HOME=str(fake_home))

    r = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(root),
                       capture_output=True, text=True, env=env)
    check("uninstall 拒絕測試前置:install.sh rc0", r.returncode == 0, r.stdout + r.stderr)

    bin_path = fake_home / ".local" / "bin" / "lumos"
    bin_path.unlink()
    bin_path.write_text("#!/bin/sh\necho USER OWN BINARY\n", encoding="utf-8")

    uninstall_sh = str(repo / "slim" / "uninstall.sh")
    r2 = subprocess.run(["bash", uninstall_sh], cwd=str(root),
                        capture_output=True, text=True, env=env)
    check("★內容不符 → rc1(安全性跳過,非硬錯誤)★", r2.returncode == 1, r2.stdout + r2.stderr)
    check("★該檔內容未被動★",
          bin_path.read_text(encoding="utf-8") == "#!/bin/sh\necho USER OWN BINARY\n", "")
    check("★步驟互不阻擋★ bin 判定不符後,skill 目錄仍照常被備份(不再『判定失敗即中止』)",
          not (fake_home / ".claude" / "skills" / "lumos-project-notes").exists()
          and any((fake_home / ".local" / "share" / "lumos-slim" / "backups").glob("lumos-project-notes.bak.*")),
          str(list((fake_home / ".claude" / "skills").iterdir())))

    # --force 是唯一合法的繞過方式,且要明確帶
    r3 = subprocess.run(["bash", uninstall_sh, "--force"], cwd=str(root),
                        capture_output=True, text=True, env=env)
    check("★帶 --force 才允許移除★", r3.returncode == 0, r3.stdout + r3.stderr)
    check("--force 後檔案確實被移除", not bin_path.exists(), "")


def t_slim_uninstall_idempotent_second_run():
    """★minor-2(2026-07-31 代碼審第二輪)★:接手者「保險起見再跑一次確認乾淨」是
    很自然的行為,但原本只測過跑一次。裝好 → 塞使用者自訂檔 → 跑 uninstall → 再
    跑一次 uninstall → 斷言:
    ①第二次不炸(rc=0)——讀腳本後判定:三步(BIN/SKILL/PKG)第二次跑時全部落入
      「東西已經不在」的分支(`else` 印 `(未安裝: ...)`,純 echo,不觸發任何
      exit),語意上與「這台機器本來就沒裝過」完全等價,而那個情境本就是 rc0;
      idempotent 工具(`rm -f`/`apt remove` 之類)的慣例是「不需要做事=成功」,
      不是「報錯」,故第二次也判定 rc0 才合理,非 0 反而是腳本壞了。
    ②第二次不產生多餘的空備份目錄——SKILL 路徑在第一次跑完後已被 mv 走,第二次
      `[ -d "$SKILL" ]` 為假,進不了備份分支,不會多出一個 `.bak.*`。
    ③第一次備份出來的使用者自訂檔,第二次跑完後仍完好未被動。"""
    import tempfile as _tf, os as _os
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-slimuninst2x-"))
    (root / ".git").mkdir()   # ★install.sh 注入目標守衛第一層要求★(見前述同款註解)
    repo = _P(GRAPHCTL).parent.parent

    fake_home = root / "home"
    pkg = _slim_make_pkg_at(fake_home / ".lumos-slim")
    (fake_home / ".local" / "bin").mkdir(parents=True)
    env = dict(_os.environ, HOME=str(fake_home))

    r = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(root),
                       capture_output=True, text=True, env=env)
    check("冪等回歸測試前置:install.sh rc0", r.returncode == 0, r.stdout + r.stderr)

    custom = fake_home / ".claude" / "skills" / "lumos-project-notes" / "my-own-notes.txt"
    custom.write_text("使用者自訂內容,不該被吃掉\n", encoding="utf-8")

    uninstall_sh = str(repo / "slim" / "uninstall.sh")
    r1 = subprocess.run(["bash", uninstall_sh], cwd=str(root),
                        capture_output=True, text=True, env=env)
    check("第一次 uninstall rc0", r1.returncode == 0, r1.stdout + r1.stderr)

    skills_dir = fake_home / ".claude" / "skills"
    baks_after_1 = sorted((fake_home / ".local" / "share" / "lumos-slim" / "backups").glob("lumos-project-notes.bak.*"))
    check("第一次跑完備份存在(前置條件)", len(baks_after_1) == 1, str(list(skills_dir.iterdir())))
    content_after_1 = ((baks_after_1[0] / "my-own-notes.txt").read_text(encoding="utf-8")
                        if baks_after_1 else None)

    # ★保險起見再跑一次★
    r2 = subprocess.run(["bash", uninstall_sh], cwd=str(root),
                        capture_output=True, text=True, env=env)
    check("★minor-2★ 第二次 uninstall 不炸,rc=0(冪等——語意等同「本來就沒裝」)",
          r2.returncode == 0, r2.stdout + r2.stderr)

    baks_after_2 = sorted((fake_home / ".local" / "share" / "lumos-slim" / "backups").glob("lumos-project-notes.bak.*"))
    check("★minor-2★ 第二次不產生多餘的空備份目錄(數量不變,仍是 1)",
          len(baks_after_2) == len(baks_after_1) == 1, str(list(skills_dir.iterdir())))
    check("★minor-2★ 第一次備份出來的自訂檔,第二次跑完後仍完好",
          bool(baks_after_2)
          and (baks_after_2[0] / "my-own-notes.txt").read_text(encoding="utf-8") == content_after_1,
          str(list(baks_after_2[0].iterdir())) if baks_after_2 else "無備份目錄")
    check("PKG 目錄第二次跑完後仍不存在(沒有詭異重建)",
          not (fake_home / ".lumos-slim").exists(), "")
    check("BIN 第二次跑完後仍不存在",
          not (fake_home / ".local" / "bin" / "lumos").exists(), "")


def t_slim_uninstall_direct_install_restores_claude_md():
    """★端到端實測抓到的真 bug,回歸測試(2026-07-31)★:接手者若不走 get.sh
    (一行安裝,固定落點 `~/.lumos-slim`),而是照 README 也在教的另一條路——
    直接把交付包 clone 到任意路徑、跑包內 `install.sh`——`~/.lumos-slim` 從
    頭到尾不會存在。舊版 uninstall.sh 拿 `~/.lumos-slim/scripts/lumos` 當 bin
    比對的**唯一**基準,基準缺失就直接 `exit 2` 中止整支腳本,CLAUDE.md 的完整
    版還原(步驟④)完全沒機會執行——接手者從此卸載不掉,且舊訊息說「這可能是
    你自己的東西」在這個情境下是**誤導**(其實就是本包裝的,只是找不到比對
    基準)。這個測試★不經過 get.sh、確保 ~/.lumos-slim 不存在★:交付包 clone
    到一個跟 `~/.lumos-slim` 無關的任意路徑,直接跑該路徑下的 install.sh,再
    跑 uninstall.sh,斷言卸載後 CLAUDE.md 與安裝前完全 byte-equal(完整版區塊
    原文一字不差還原、精簡版區塊清掉)。"""
    import tempfile as _tf, os as _os, shutil as _sh
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-sliminst-directbug-"))
    repo = _P(GRAPHCTL).parent.parent

    # ★交付包 clone 到任意路徑(不是 ~/.lumos-slim)★——模擬「兩行版」使用者
    # 自己選的落點,例如 `git clone ... ~/dev/Citrus_Lumos`。
    pkg = _slim_make_pkg_at(root / "wherever-i-cloned-it")
    _slim_copy_uninstall_files(pkg)

    # 假專案:CLAUDE.md 帶完整版 LUMOS:GRAPH-DISCIPLINE 區塊(模擬 Landmark)。
    proj = root / "proj"
    proj.mkdir()
    original = (
        "# Landmark\n\n"
        "<!-- LUMOS:GRAPH-DISCIPLINE:START v1.0 — 自動注入/更新,勿手改本區塊 -->\n"
        "## 完整版紀律\n\n離職交接用的完整版內容,卸載後要一字不差還原。\n"
        "<!-- LUMOS:GRAPH-DISCIPLINE:END -->\n\n"
        "## 專案自訂章節\n\n這段在完整版區塊之後,卸載後要一字不差還原。\n"
    )
    (proj / "CLAUDE.md").write_text(original, encoding="utf-8")

    fake_home = root / "home"
    (fake_home / ".local" / "bin").mkdir(parents=True)
    env = dict(_os.environ, HOME=str(fake_home))

    ri = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    check("★前置★ 直接跑包內 install.sh(不經 get.sh)rc0", ri.returncode == 0,
          ri.stdout + ri.stderr)
    check("★前置★ ~/.lumos-slim 確實不存在(模擬 README 兩行版的另一條安裝路徑)",
          not (fake_home / ".lumos-slim").exists(), "")
    after_install = (proj / "CLAUDE.md").read_text(encoding="utf-8")
    check("★前置★ 完整版區塊已被換成精簡版",
          "LUMOS:GRAPH-DISCIPLINE" not in after_install
          and "<!-- LUMOS-SLIM:START -->" in after_install, after_install)

    ru = subprocess.run(["bash", str(pkg / "uninstall.sh")], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    check("★核心回歸★ uninstall.sh 不因 bin 比對基準缺失而整支中止(rc0,乾淨卸載)",
          ru.returncode == 0, ru.stdout + ru.stderr)
    check("★核心回歸★ CLAUDE.md 與安裝前完全 byte-equal(完整版區塊已還原)",
          (proj / "CLAUDE.md").read_text(encoding="utf-8") == original,
          (proj / "CLAUDE.md").read_text(encoding="utf-8"))
    check("★連帶★ bin 也確實被移除(manifest 基準比對成功,不是靠 --force)",
          not (fake_home / ".local" / "bin" / "lumos").exists(), "")
    check("★連帶★ skill 目錄也確實被備份移除",
          not (fake_home / ".claude" / "skills" / "lumos-project-notes").exists(), "")


def t_slim_uninstall_bin_refusal_does_not_block_claude_md_restore():
    """★設計缺陷回歸測試(②各步獨立,不是一票否決)★:bin 的安全檢查失敗
    (內容跟比對基準不符,可能是使用者自己的東西)不該擋住 CLAUDE.md 的完整版
    還原——這是兩件獨立的事。裝好之後把 `~/.local/bin/lumos` 換成使用者自己的
    檔(manifest 比對一定不符),不帶 `--force` 跑 uninstall.sh:斷言①bin 因為
    安全考量拒絕移除、內容未被動②即便①拒絕,CLAUDE.md 依然完整版位元組級還原
    (步驟互不阻擋)③rc 反映的是「安全性跳過」而非硬錯誤(rc 語意三段式)。"""
    import tempfile as _tf, os as _os, shutil as _sh
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-sliminst-indep-"))
    repo = _P(GRAPHCTL).parent.parent

    fake_home = root / "home"
    pkg = _slim_make_pkg_at(fake_home / ".lumos-slim")   # 固定落點,manifest+PKG 備援都拿得到基準
    _slim_copy_uninstall_files(pkg)
    (fake_home / ".local" / "bin").mkdir(parents=True)
    env = dict(_os.environ, HOME=str(fake_home))

    proj = root / "proj"
    proj.mkdir()
    original = (
        "# 專案標題\n\n"
        "<!-- LUMOS:GRAPH-DISCIPLINE:START v1.0 -->\n完整版內容,獨立性測試。\n"
        "<!-- LUMOS:GRAPH-DISCIPLINE:END -->\n"
    )
    (proj / "CLAUDE.md").write_text(original, encoding="utf-8")

    ri = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    check("★前置★ install.sh rc0", ri.returncode == 0, ri.stdout + ri.stderr)

    bin_path = fake_home / ".local" / "bin" / "lumos"
    bin_path.unlink()
    bin_path.write_text("#!/bin/sh\necho USER OWN BINARY\n", encoding="utf-8")

    ru = subprocess.run(["bash", str(pkg / "uninstall.sh")], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    check("★①bin 因安全考量拒絕移除,內容未被動★",
          bin_path.read_text(encoding="utf-8") == "#!/bin/sh\necho USER OWN BINARY\n", "")
    check("★②即便①拒絕,CLAUDE.md 仍完整還原(步驟互不阻擋,本次修的核心)★",
          (proj / "CLAUDE.md").read_text(encoding="utf-8") == original,
          (proj / "CLAUDE.md").read_text(encoding="utf-8"))
    check("★③rc 反映安全性跳過,非硬錯誤★ rc==1", ru.returncode == 1,
          ru.stdout + ru.stderr)
