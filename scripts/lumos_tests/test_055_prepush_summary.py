# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_055_prepush_summary:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


def _ppc_others(out):
    """彙總「其他閘:」那一段 → {中文名或短名: 那一行冒號後的字};沒有那一段回 None。"""
    i = out.rfind("其他閘:")
    if i < 0:
        return None
    got = {}
    for ln in out[i:].splitlines()[1:]:
        s = ln.strip()
        if not s or s[0] not in "✓–?":
            break
        name, _, rest = s[2:].partition(":")
        got[name] = rest
    return got


def _ps_direct(d, content, count, refs=1):
    """直接跑真的 lumos push-summary(擋下檔內容由測試寫死)→ (rc, 標準錯誤)。d 是一個 git 專案(帳寫得進去)。"""
    import subprocess as sp
    bf = d / "blocks-in"
    bf.write_text(content, encoding="utf-8")
    r = sp.run([sys.executable, GRAPHCTL, "push-summary", "--blocks-file", str(bf), "--count", str(count), "--refs", str(refs),
                "--repo", str(d)], capture_output=True, text=True)
    return r.returncode, r.stderr


# 推送前全套測試之前的 16 道閘:短名 → 中文名。照計劃 Projects/拆掉推送掛鉤配舊版lumos的相容_計劃〈用詞〉寫死(不讀 lumos 的 _PUSH_GATES)
_PPC_GATE_NAMES = {"anchor": "裁判簽名", "anchor-baseline": "簽名檔沒提交", "doctor": "圖譜健檢", "home": "每支檔有家",
                   "note-shape": "筆記形狀", "spec-gate": "規格閘", "code-loop": "代碼審判定", "drift": "存量漂移",
                   "room-guard": "Room 守衛", "secret-scan": "秘密掃描", "contract-diff": "介面契約差異", "ef-guard": "資料庫升級", "vuln-scan": "套件漏洞", "dotnet-checks": "C# 起點檢查",
                   "evidence-size": "證據大小", "reread": "回頭重讀"}
_PPC_REF_GATES = ("home", "note-shape", "spec-gate", "code-loop", "drift", "room-guard", "secret-scan", "contract-diff", "ef-guard", "vuln-scan", "dotnet-checks", "evidence-size", "reread")


def t_prepush_summary_lists_every_gate():
    """[S1] 全套測試之前的閘有擋下時,彙總在逐筆擋下之後接「其他閘」一段,表上每一道沒擋下的閘一行:沒擋、這次沒檢查(帶原因)、沒留下結果。
    預期值表 S1 各列(真跑掛鉤的用假 lumos;擋下檔形狀的直接餵真的 lumos push-summary)。
    翻紅釘:其他閘那段拿掉 → ①紅;沒擋的閘不記 passed → ①每支檔有家那行紅;取最重改成取第一筆 → ③紅;表上沒有的閘名丟掉 → ④紅;
    裁判簽名提示改看任何狀態的 anchor → ⑤紅;靜默放行的四道不補印 → ⑥紅;只推刪除時十三道不記 → ⑦紅;三欄行不收或照查種類表 → ⑧⑨紅;
    N 用檔案總行數算 → ⑩紅;空樹算不出時不記 → ⑪紅;沒有知識庫照叫規格閘 → ⑫紅;沒有簽名檔不記 → ⑬紅。"""
    print("t_prepush_summary_lists_every_gate")
    import shutil
    _need_src("scripts/hooks/pre-push")
    N = _PPC_GATE_NAMES
    root, base, head = _ppc_repo()
    try:
        stdin = f"refs/heads/main {head} refs/heads/main {base}\n"
        rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="code-loop:1,secret-scan:3")
        rows, oth = _ppc_rows_full(out), _ppc_others(out) or {}
        check("①代碼審擋、秘密掃描回 3 → 1 筆擋下,逐筆那行是「高風險改動沒有有效的代碼審留痕」",
              rc == 1 and _ppc_header(out) == (1, 1) and rows == [("code-loop", "", "高風險改動沒有有效的代碼審留痕")], f"rc={rc} {rows} {out[-600:]}")
        check("①其他閘:秘密掃描那行含「這次沒檢查」與「離開碼 3」、每支檔有家那行是沒擋",
              "這次沒檢查" in oth.get(N["secret-scan"], "") and "離開碼 3" in oth.get(N["secret-scan"], "")
              and oth.get(N["home"]) == "沒擋", str(oth))
        check("①其他閘列了表上另外 13 道(擋下那道不重列)、沒有「沒留下結果」",
              set(oth) == {v for k, v in N.items() if k != "code-loop"} and "沒留下結果" not in out, str(oth))
        rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="home:1")
        check("⑤裁判簽名那道沒擋(擋下檔有 passed anchor)、另一道擋 → 沒有「裁判檔沒簽名」提示、閘數 1",
              rc == 1 and "裁判檔沒簽名" not in out and _ppc_header(out) == (1, 1) and (_ppc_others(out) or {}).get(N["anchor"]) == "沒擋",
              out[-600:])
        rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="home:2,drift:1")
        check("⑥每支檔有家回 2(握手已過)→ 標準錯誤有「每支檔有家這次沒檢查(離開碼 2),放行。」、彙總標這次沒檢查",
              rc == 1 and "每支檔有家這次沒檢查(離開碼 2),放行。" in out and "這次沒檢查" in (_ppc_others(out) or {}).get(N["home"], ""),
              out[-600:])
        z = "0" * 40
        rc, lines, out = _ppc_run(root, f"(delete) {z} refs/heads/old {base}\n", FAKE_RCS="anchor:1")
        oth = _ppc_others(out) or {}
        check("⑦只推刪除、裁判簽名擋 → 照樣印彙總、有「裁判檔沒簽名」提示",
              rc == 1 and _ppc_header(out) == (1, 1) and "裁判檔沒簽名" in out, f"rc={rc} {out[-600:]}")
        check("⑦逐 ref 的十三道各標「這次沒檢查(沒有要檢查的推送行)」、沒有「沒留下結果」",
              all(oth.get(N[g]) == "這次沒檢查(沒有要檢查的推送行)" for g in _PPC_REF_GATES) and "沒留下結果" not in out, str(oth))
        # 空樹編號算不出來:掛鉤複本把那一行換成空字串
        hook_txt = (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push").read_text(encoding="utf-8")
        et = root.with_name(root.name + "-tmp") / "pre-push-noempty"
        et.write_text(hook_txt.replace('_EMPTY_TREE="$(git hash-object -t tree /dev/null 2>/dev/null || true)"', '_EMPTY_TREE=""'),
                      encoding="utf-8")
        check("★前置★ ⑪掛鉤複本真的拿掉了空樹編號", et.read_text(encoding="utf-8") != hook_txt, "")
        rc, lines, out = _ppc_run(root, stdin, hook=et, FAKE_RCS="anchor:1")
        oth = _ppc_others(out) or {}
        check("⑪空樹編號算不出來、另一道擋 → 逐 ref 的十三道各標這次沒檢查(算不出空樹)",
              rc == 1 and all(oth.get(N[g]) == "這次沒檢查(算不出空樹)" for g in _PPC_REF_GATES), f"{oth} {out[-400:]}")
        # 沒有知識庫的專案(工作目錄裡的知識庫資料夾改名):規格閘不叫、記這次沒檢查
        vault = root / _DR_VAULT
        moved = root / "docs" / "kg-moved"
        vault.rename(moved)
        try:
            rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="home:1")
            oth = _ppc_others(out) or {}
            check("⑫沒有知識庫、另一道擋 → 規格閘標這次沒檢查(沒有知識庫)、沒叫 spec-gate、沒印「規格閘這次沒檢查(離開碼 2)」",
                  rc == 1 and oth.get(N["spec-gate"]) == "這次沒檢查(沒有知識庫)" and "規格閘這次沒檢查(離開碼 2)" not in out
                  and not any(ln.startswith("spec-gate") for ln in lines), f"{oth} {lines}")
        finally:
            moved.rename(vault)
        bl = root / "governance" / "anchor-baseline.json"
        keep = bl.read_bytes()
        bl.unlink()
        try:
            rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="home:1")
            check("⑬沒有簽名檔、另一道擋 → 簽名檔沒提交那行標這次沒檢查(沒有簽名檔),不是沒留下結果",
                  rc == 1 and (_ppc_others(out) or {}).get(N["anchor-baseline"]) == "這次沒檢查(沒有簽名檔)", out[-600:])
        finally:
            bl.write_bytes(keep)
    finally:
        _ppc_cleanup(root)
    # 擋下檔形狀:直接餵真的 lumos push-summary
    d = _clkg_repo()
    try:
        four = "".join(f"passed\t{g}\trefs/heads/x\t離開碼 0\n" for g in N if g not in ("drift", "code-loop"))
        rc, err = _ps_direct(d, "blocked\tcode-loop\trefs/heads/x\treview\n" + four, 1)
        check("②擋下檔沒有存量漂移的任何一筆 → 存量漂移那行標「沒留下結果」",
              rc == 0 and (_ppc_others(err) or {}).get(N["drift"]) == "沒留下結果", err[-600:])
        two = ("passed\thome\trefs/heads/a\t離開碼 0\nskipped\thome\trefs/heads/b\t離開碼 2\n"
               "blocked\tdrift\trefs/heads/a\t有漂移\n")
        rc, err = _ps_direct(d, two, 1, refs=2)
        check("③兩個 ref:每支檔有家一個沒擋、一個這次沒檢查 → 取最重,標這次沒檢查",
              rc == 0 and (_ppc_others(err) or {}).get(N["home"]) == "這次沒檢查(離開碼 2)", err[-600:])
        rc, err = _ps_direct(d, "blocked\tbrand-new-gate\t-\t新的一道\nblocked\thome\t-\t沒家\n" + four, 2)
        rows = _ppc_rows_full(err)
        check("④表上沒有的閘名 brand-new-gate 照列、排在表上的閘之後、顯示短名",
              rc == 0 and rows == [("home", "", "沒家"), ("brand-new-gate", "", "新的一道")], f"{rows} {err[-500:]}")
        rc, err = _ps_direct(d, "secret-scan\trefs/heads/x\t有秘密\n", 1)
        rows = _ppc_rows_full(err)
        check("⑧三欄舊檔(沒有任何四欄行)→ 照列成擋下、句子原樣;沒有「其他閘」、沒有「沒留下結果」",
              rc == 0 and rows == [("secret-scan", "", "有秘密")] and "其他閘" not in err and "沒留下結果" not in err, err[-500:])
        rc, err = _ps_direct(d, "code-loop\trefs/heads/x\t受波及合約的測試沒過(或證不出跑過)\n", 1)
        rows = _ppc_rows_full(err)
        check("⑨三欄的代碼審那一筆句子原樣印,不換成通用句",
              rc == 0 and rows == [("code-loop", "", "受波及合約的測試沒過(或證不出跑過)")] and "代碼審判定擋下(細節在上面)" not in err, err[-500:])
        twelve = "".join(f"passed\t{g}\t-\t離開碼 0\n" for g in N if g != "home")
        rc, err = _ps_direct(d, "blocked\thome\t-\t沒家\n" + twelve, 1)
        check("⑩1 行 blocked、12 行 passed → 共有 1 筆擋下(1 道閘)、沒有「沒寫進暫存檔」",
              rc == 0 and _ppc_header(err) == (1, 1) and "沒寫進暫存檔" not in err, err[-500:])
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_prepush_standalone_vault_runs_gates():
    """[S1] 根目錄就是知識庫(有 MOC/ 加 Systems/、沒有 docs/*-knowledge)的專案推一個分支:圖譜健檢與規格閘都有叫、彙總標沒擋,
    其他閘那段沒有「沒有知識庫」。判法跟 lumos 的 _vault_in 同一套(根目錄 MOC/ 加 Verification/ 或 Systems/);完全沒有知識庫、或根目錄只有
    MOC/ 的專案照舊兩道都記這次沒檢查(沒有知識庫)。預期值照計劃〈預期值表〉S1。
    翻紅釘:掛鉤的 have_vault 只認 docs/*-knowledge 與 docs/knowledge → ①紅(兩道整個被跳過);判法放寬成只要有 MOC/ 就算 → ③紅;
    判法不認 Verification/ → ②紅;完全沒有知識庫也叫兩道 → ④紅;判法不要求 MOC/ → ⑤⑥紅;不認 docs/knowledge → ⑦紅。"""
    print("t_prepush_standalone_vault_runs_gates")
    _need_src("scripts/hooks/pre-push")
    N = _PPC_GATE_NAMES
    root, base, head = _ppc_repo()
    try:
        stdin = f"refs/heads/main {head} refs/heads/main {base}\n"
        vault = root / _DR_VAULT
        vault.rename(root / "docs" / "kg-moved")        # docs 底下不再有 *-knowledge
        (root / "MOC").mkdir()
        (root / "Systems").mkdir()
        rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="home:1")
        oth = _ppc_others(out) or {}
        check("①根目錄 MOC/ 加 Systems/ → 圖譜健檢與規格閘都有叫",
              any(ln.startswith("doctor --ci") for ln in lines) and any(ln.startswith("spec-gate --push-check") for ln in lines), str(lines))
        check("①兩道在其他閘那段標沒擋、整份輸出沒有「沒有知識庫」",
              oth.get(N["doctor"]) == "沒擋" and oth.get(N["spec-gate"]) == "沒擋" and "沒有知識庫" not in out, f"{oth} {out[-500:]}")
        (root / "Systems").rmdir()
        (root / "Verification").mkdir()
        rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="home:1")
        check("②根目錄 MOC/ 加 Verification/ 也算知識庫 → 兩道都有叫、沒有「沒有知識庫」",
              any(ln.startswith("doctor --ci") for ln in lines) and any(ln.startswith("spec-gate --push-check") for ln in lines)
              and "沒有知識庫" not in out, f"{lines} {out[-400:]}")
        (root / "Verification").rmdir()
        rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="home:1")
        oth = _ppc_others(out) or {}
        check("③根目錄只有 MOC/(沒有 Systems/ 也沒有 Verification/)不算知識庫 → 兩道都沒叫、都標這次沒檢查(沒有知識庫)",
              not any(ln.startswith("doctor --ci") or ln.startswith("spec-gate --push-check") for ln in lines)
              and oth.get(N["doctor"]) == "這次沒檢查(沒有知識庫)" and oth.get(N["spec-gate"]) == "這次沒檢查(沒有知識庫)", f"{oth} {lines}")
        (root / "MOC").rmdir()
        rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="home:1")
        oth = _ppc_others(out) or {}
        check("④完全沒有知識庫 → 兩道都沒叫、都標這次沒檢查(沒有知識庫)",
              not any(ln.startswith("doctor --ci") or ln.startswith("spec-gate --push-check") for ln in lines)
              and oth.get(N["doctor"]) == "這次沒檢查(沒有知識庫)" and oth.get(N["spec-gate"]) == "這次沒檢查(沒有知識庫)", f"{oth} {lines}")
        # ⑤⑥ 反方向:根目錄有 Systems/ 或 Verification/、沒有 MOC/ 不算知識庫(一般專案常有叫 Systems 的資料夾;算進去的話
        # 真 lumos 找不到圖譜回 2,圖譜健檢那道會把每次推送都擋下)
        for i, d in (("⑤", "Systems"), ("⑥", "Verification")):
            (root / d).mkdir()
            rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="home:1")
            oth = _ppc_others(out) or {}
            check(f"{i}根目錄只有 {d}/、沒有 MOC/ 不算知識庫 → 兩道都沒叫、都標這次沒檢查(沒有知識庫)",
                  not any(ln.startswith("doctor --ci") or ln.startswith("spec-gate --push-check") for ln in lines)
                  and oth.get(N["doctor"]) == "這次沒檢查(沒有知識庫)" and oth.get(N["spec-gate"]) == "這次沒檢查(沒有知識庫)", f"{oth} {lines}")
            (root / d).rmdir()
        # ⑦ 舊命名 docs/knowledge 也是知識庫(_vault_in 的第二個候選)
        (root / "docs" / "kg-moved").rename(root / "docs" / "knowledge")
        rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="home:1")
        check("⑦docs/knowledge(舊命名)→ 兩道都有叫、沒有「沒有知識庫」",
              any(ln.startswith("doctor --ci") for ln in lines) and any(ln.startswith("spec-gate --push-check") for ln in lines)
              and "沒有知識庫" not in out, f"{lines} {out[-400:]}")
    finally:
        _ppc_cleanup(root)


def t_prepush_each_gate_skipped_line():
    """[S1] 逐 ref 的十三道閘(每支檔有家、筆記形狀、規格閘、代碼審判定、存量漂移、Room 守衛、秘密掃描、介面契約差異、資料庫升級、套件漏洞、C# 起點檢查、證據大小、回頭重讀)逐道各讓假 lumos
    回 2(工具錯誤):標準錯誤有那一道「<中文名>這次沒檢查(離開碼 2」的提示句,彙總的其他閘把那一道標成這次沒檢查(離開碼 2…)、沒標成沒擋;
    資料庫升級只有 3 是沒檢查(2 是判不出、要擋,t_efg_gate_wired 驗)。其餘照常標沒擋。中文名從 lumos 的 _PUSH_GATES 取。
    翻紅釘(每道各一):刪掉那一道的 echo → 該列提示句紅;那一道的 pp_record_gate skipped 改成 passed → 該列彙總紅。"""
    print("t_prepush_each_gate_skipped_line")
    _need_src("scripts/hooks/pre-push")
    names = dict(_load_lumos_module()._PUSH_GATES)
    cmd_of = {"reread": "note-audit", "evidence-size": "evidence"}
    root, base, head = _ppc_repo()
    try:
        stdin = f"refs/heads/main {head} refs/heads/main {base}\n"
        for gate in _PPC_REF_GATES:
            code = 3 if gate == "ef-guard" else 2
            name = names[gate]
            rc, lines, out = _ppc_run(root, stdin, FAKE_RCS=f"anchor:1,{cmd_of.get(gate, gate)}:{code}")
            oth = _ppc_others(out) or {}
            check(f"①{gate}:標準錯誤有「{name}這次沒檢查(離開碼 {code}」", f"{name}這次沒檢查(離開碼 {code}" in out, out[-600:])
            check(f"①{gate}:彙總把它標成這次沒檢查(離開碼 {code})、不是沒擋", oth.get(name, "").startswith(f"這次沒檢查(離開碼 {code}"), str(oth))
            others = [v for k, v in oth.items() if k != name and k != names["anchor"]]
            check(f"①{gate}:其他閘那段只有它一道標這次沒檢查", all(v == "沒擋" for v in others) and len(others) == 14, str(oth))
    finally:
        _ppc_cleanup(root)


def t_push_summary_no_rows_says_no_result():
    """[S2] 擋下檔讀不到、是空的、或裡面一行四欄都沒有,而且 --count 是 0 → 不准印「16 道閘沒有擋下」那種把沒結果講成沒擋的話;
    改印一句講清楚沒有閘留下結果。回 0、不寫版控帳(只在本機帳留一筆)。四欄行都在(沒擋下)時照舊印那一行。
    只有部分閘留下結果時,沒留下結果的另外數並列名;四欄行寫到一半只剩三欄時不當成擋下。
    翻紅釘:沒結果的算進沒擋、或不印沒留下結果那段 → ④紅;三欄行不看第一欄是不是狀態詞 → ⑤紅;status 空時照印 quiet 那一行 → ①②③紅;新那一句改成還印「沒有擋下」→ 不准印那句的斷言紅;沒擋下時寫進版控帳 → 記帳那條紅。"""
    print("t_push_summary_no_rows_says_no_result")
    import shutil
    import subprocess as sp
    d = _clkg_repo()
    try:
        led = d / "docs" / ".governance-log.jsonl"

        def ledger():
            return led.read_text(encoding="utf-8") if led.exists() else ""
        for label, content in (("空檔", ""), ("只有雜訊行", "garbage without tabs\n"), ("只有空行", "\n\n")):
            before = ledger()
            rc, err = _ps_direct(d, content, 0)
            check(f"①{label}、--count 0 → 回 0、講沒有閘留下結果、不印「道閘沒有擋下」、不記帳",
                  rc == 0 and "沒有閘留下結果" in err and "道閘沒有擋下" not in err and ledger() == before, f"rc={rc} {err[-300:]}")
        before = ledger()
        r = sp.run([sys.executable, GRAPHCTL, "push-summary", "--blocks-file", str(d / "nonexistent-blocks"), "--count", "0", "--refs", "1",
                    "--repo", str(d)], capture_output=True, text=True)
        check("②擋下檔不存在、--count 0 → 回 0、講沒有閘留下結果、不印「道閘沒有擋下」、不記帳",
              r.returncode == 0 and "沒有閘留下結果" in r.stderr and "道閘沒有擋下" not in r.stderr and ledger() == before, f"{r.returncode} {r.stderr[-300:]}")
        full = "".join(f"passed\t{g}\t-\t離開碼 0\n" for g in _PPC_GATE_NAMES)
        rc, err = _ps_direct(d, full, 0)
        check("③四欄行都在、都沒擋 → 照舊印「全套測試之前 16 道閘沒有擋下(沒擋 16)」、沒有「沒有閘留下結果」",
              rc == 0 and "全套測試之前 16 道閘沒有擋下(沒擋 16)" in err and "沒有閘留下結果" not in err, err[-300:])
        # ④只有部分閘留下結果:沒留下結果的要另外數、逐道列名,不准算進沒擋(代碼審 r4 通才席:原本改壞成算進沒擋、或整段不印,測試照綠)
        gone = "、".join(v for g, v in _PPC_GATE_NAMES.items() if g not in ("home", "secret-scan"))
        want = f"全套測試之前 16 道閘沒有擋下(沒擋 1、這次沒檢查 1:秘密掃描、沒留下結果 14:{gone})"
        rc, err = _ps_direct(d, "passed\thome\t-\t離開碼 0\nskipped\tsecret-scan\t-\t離開碼 3\n", 0)
        check("④只有每支檔有家沒擋、秘密掃描沒檢查,其他十四道沒有任何一行 → 整行照字面:沒擋 1、這次沒檢查 1、沒留下結果 14 並逐道列名",
              rc == 0 and want in err.splitlines(), err[-400:])
        # ⑤四欄行寫到一半只剩三欄(第一欄是狀態詞):不是舊掛鉤的三欄行,不准當成擋下(代碼審 r4 正確性席、世界鏡頭席)
        for st in ("passed", "skipped", "blocked"):
            before = ledger()
            rc, err = _ps_direct(d, f"passed\thome\t-\t離開碼 0\n{st}\tdoctor\t-", 0)
            check(f"⑤最後一行是截斷的「{st} doctor -」、--count 0 → 不印「筆擋下」、圖譜健檢算沒留下結果、不記帳",
                  rc == 0 and "筆擋下" not in err and "沒擋 1、沒留下結果 15:" in err and "圖譜健檢" in err and ledger() == before, f"rc={rc} {err[-400:]}")
        rc, err = _ps_direct(d, "blocked\tdoctor\t-", 1)
        check("⑤截斷的擋下行、--count 1 → 照樣說共有 1 筆擋下、講有 1 筆原因沒寫進暫存檔,不把狀態詞當閘名",
              rc == 0 and "共有 1 筆擋下" in err and "沒寫進暫存檔" in err and "blocked" not in err, f"rc={rc} {err[-400:]}")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_push_summary_mixed_rows_literal():
    """[S1] 一份混了四欄、三欄、壞行、表上沒有的閘的擋下檔 → 整段彙總照字面比、治理帳逐欄比(代碼審 r4:逐處改壞時多處照綠)。
    翻紅釘:ref 的「-」照印、認不得的狀態詞照收、三欄空閘名照收、同一句原因不去重、空原因照接、三欄代碼審查種類表、
    表外的閘不排後或丟掉、筆數只看 --count 或只看檔、遺失筆數不講或不記帳、沒有裁判簽名也印提示 → ①紅;只推一個 ref 也標 ref、筆數只看 --count → ②紅。"""
    print("t_push_summary_mixed_rows_literal")
    import shutil
    d = _clkg_repo()
    tail = "每一道怎麼處理看上面那一段;全套測試這次沒跑(便宜的閘先擋下了),修好之後重推會再從頭跑一次。"
    try:
        led = d / "docs" / ".governance-log.jsonl"
        rows = ("blocked\tmystery\t-\t離開碼 7\n"             # 表上沒有的閘:收,排在表上的之後
                "blocked\tdoctor\t-\t離開碼 1\n"
                "home\t-\t舊掛鉤的句子\n"                      # 三欄
                "code-loop\trefs/heads/a\tbound_tests\n"       # 三欄:一句原樣印,不查種類表
                "\trefs/heads/x\t閘名是空的\n"                 # 丟掉
                "maybe\tdrift\trefs/heads/a\t離開碼 9\n"      # 認不得的狀態詞:丟掉
                "blocked\tspec-gate\trefs/heads/a\t離開碼 1\n"
                "skipped\tsecret-scan\trefs/heads/a\t離開碼 3\n"
                "skipped\tsecret-scan\trefs/heads/b\t離開碼 3\n"
                "skipped\tsecret-scan\trefs/heads/c\t\n"
                "skipped\treread\trefs/heads/a\t\n"
                "skipped\tnew-gate\t-\t離開碼 3\n"              # 表上沒有、這次沒檢查:也要列出來
                "passed\tnote-shape\trefs/heads/a\t離開碼 0\n")
        others = ["其他閘:", "  ? 裁判簽名:沒留下結果", "  ? 簽名檔沒提交:沒留下結果", "  ✓ 筆記形狀:沒擋", "  ? 存量漂移:沒留下結果",
                  "  ? Room 守衛:沒留下結果", "  \u2013 秘密掃描:這次沒檢查(離開碼 3)", "  ? 介面契約差異:沒留下結果", "  ? 資料庫升級:沒留下結果",
                  "  ? 套件漏洞:沒留下結果", "  ? C# 起點檢查:沒留下結果",
                  "  ? 證據大小:沒留下結果", "  \u2013 回頭重讀:這次沒檢查", "  \u2013 new-gate:這次沒檢查(離開碼 3)",
                  "⚠ 有 9 道檢查這次沒跑:裁判簽名、簽名檔沒提交、存量漂移、Room 守衛、介面契約差異、資料庫升級、套件漏洞、C# 起點檢查、證據大小。"
                  "多半是推送掛鉤比主程式舊,跑一次 lumos update 就會接上", tail]
        rc, err = _ps_direct(d, rows, 6, refs=2)
        want = ["", "══ 這次推送共有 6 筆擋下(5 道閘)══", "  1. doctor:離開碼 1", "  2. home:舊掛鉤的句子",
                "  3. code-loop [refs/heads/a]:bound_tests", "  4. spec-gate [refs/heads/a]:離開碼 1", "  5. mystery:離開碼 7",
                "  共 6 筆擋下,其中有 1 筆的原因沒寫進暫存檔,細節看上面各段。"] + others
        check("①混合內容、--count 6、推兩個 ref → 整段照字面", rc == 0 and err.splitlines() == want, f"rc={rc} {err}")
        ev = json.loads(led.read_text(encoding="utf-8").splitlines()[-1])
        got = {k: ev.get(k) for k in ("blocks", "gates_n", "gates", "refs", "skipped", "lost")}
        check("①治理帳:6 筆、5 道、閘名照印出來的順序、這次沒檢查三道、遺失 1",
              got == {"blocks": 6, "gates_n": 5, "gates": ["doctor", "home", "code-loop", "spec-gate", "mystery"], "refs": 2,
                      "skipped": ["secret-scan", "reread", "new-gate"], "lost": 1}, str(got))
        rc, err = _ps_direct(d, rows, 1, refs=1)
        want = ["", "══ 這次推送共有 5 筆擋下(5 道閘)══", "  1. doctor:離開碼 1", "  2. home:舊掛鉤的句子",
                "  3. code-loop:bound_tests", "  4. spec-gate:離開碼 1", "  5. mystery:離開碼 7"] + others
        check("②同一份、--count 1、只推一個 ref → 以檔裡 5 筆為準、不標 ref、不講遺失", rc == 0 and err.splitlines() == want, f"rc={rc} {err}")
        ev = json.loads(led.read_text(encoding="utf-8").splitlines()[-1])
        check("②治理帳沒有 lost 欄", ev.get("blocks") == 5 and "lost" not in ev, str(ev))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_prepush_summary_no_block_one_line():
    """[S2] 全套測試之前的閘都沒擋下時,印一行講幾道沒擋、哪幾道這次沒檢查,不寫版控帳(只在本機帳留一筆),照常往下跑;只推刪除時不叫彙總。預期值表 S2 三列。
    翻紅釘:沒擋時不叫 push-summary → ①紅;沒擋時寫進版控帳 → ①紅;沒擋時 exit 1 → ①紅;這次沒檢查的名字不列 → ②紅;只推刪除也叫 → ③紅。"""
    print("t_prepush_summary_no_block_one_line")
    _need_src("scripts/hooks/pre-push")
    root, base, head = _ppc_repo()
    try:
        stdin = f"refs/heads/main {head} refs/heads/main {base}\n"
        led = root / "docs" / ".governance-log.jsonl"
        before = led.read_text(encoding="utf-8") if led.exists() else ""
        rc, lines, out = _ppc_run(root, stdin)
        after = led.read_text(encoding="utf-8") if led.exists() else ""
        check("①全部回 0 → 一行「全套測試之前 16 道閘沒有擋下(沒擋 16)」、照常跑全套、rc0",
              rc == 0 and "全套測試之前 16 道閘沒有擋下(沒擋 16)" in out and "SUITE" in lines, f"rc={rc} {out[-500:]}")
        check("①沒有新的 prepush-summary 帳", "prepush-summary" not in after[len(before):], after[len(before):][-400:])
        rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="secret-scan:3,contract-diff:3")
        ln = [x for x in out.splitlines() if x.startswith("全套測試之前")]
        check("②秘密掃描與介面契約差異回 3 → 那一行含「這次沒檢查 2」與兩道的中文名、照常跑全套",
              rc == 0 and len(ln) == 1 and "這次沒檢查 2" in ln[0] and "秘密掃描" in ln[0] and "介面契約差異" in ln[0] and "SUITE" in lines,
              f"rc={rc} {ln} {out[-400:]}")
        z = "0" * 40
        rc, lines, out = _ppc_run(root, f"(delete) {z} refs/heads/old {base}\n")
        check("③只推刪除、沒有閘擋 → 不叫 push-summary、沒有「全套測試之前」那一行",
              rc == 0 and not any(x.startswith("push-summary") for x in lines) and "全套測試之前" not in out, f"rc={rc} {lines} {out[-300:]}")
    finally:
        _ppc_cleanup(root)


def t_prepush_summary_failure_one_line():
    """[S6] push-summary 回非零時,掛鉤只印一行講彙總沒印出來:有擋下照舊擋、沒擋下照舊往下跑;被訊號殺掉照中斷停下。預期值表 S6 三列。
    翻紅釘:push-summary 失敗時又印簡版 → ①紅;用 push-summary 的回傳碼決定擋不擋 → ①②紅;沒擋時失敗也 exit 1 → ②紅;
    彙總那支不接 pp_stop_if_signaled → ③紅(會往下跑全套)。"""
    print("t_prepush_summary_failure_one_line")
    _need_src("scripts/hooks/pre-push")
    root, base, head = _ppc_repo()
    try:
        stdin = f"refs/heads/main {head} refs/heads/main {base}\n"
        rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="home:1,push-summary:2")
        ln = [x for x in out.splitlines() if "推送彙總沒印出來" in x]
        check("①有擋下、push-summary 回 2 → 一行「推送彙總沒印出來」含 2、掛鉤回 1、沒有「簡版彙總」、全套沒跑",
              rc == 1 and len(ln) == 1 and "2" in ln[0] and "簡版彙總" not in out and "SUITE" not in lines, f"rc={rc} {ln} {out[-400:]}")
        rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="push-summary:2")
        ln = [x for x in out.splitlines() if "推送彙總沒印出來" in x]
        check("②沒擋下、push-summary 回 2 → 一行含「沒有閘擋下」、不含「擋下原因看上面」、繼續跑全套",
              rc == 0 and len(ln) == 1 and "沒有閘擋下" in ln[0] and "擋下原因看上面" not in ln[0] and "SUITE" in lines, f"rc={rc} {ln} {out[-400:]}")
        rc, lines, out = _ppc_run(root, stdin, FAKE_INT_CMD="push-summary")
        check("③沒擋下、push-summary 被訊號殺掉(130)→ 掛鉤以 130 停下、不跑全套",
              rc == 130 and "SUITE" not in lines and "被中斷" in out, f"rc={rc} {lines[-3:]} {out[-300:]}")
    finally:
        _ppc_cleanup(root)


def t_push_summary_cl_kind_sentence():
    """[S3] 代碼審那一道的四欄擋下行,彙總的句子取自 lumos 的種類句子表;種類空白、? 或不在表上印通用句;掛鉤裡不再有句子表。
    預期句子照計劃預期值表 S3 與原掛鉤六句逐字寫死(_PPC_KIND_SENTENCES),不讀 _CL_KIND_SAY 當預期值。
    翻紅釘:push-summary 不翻種類 → ①紅;表裡一句改字 → ①紅;查不到時印種類名 → ②紅;掛鉤留著 pp_cl_reason → ③紅。"""
    print("t_push_summary_cl_kind_sentence")
    import shutil
    _need_src("scripts/hooks/pre-push")
    d = _clkg_repo()
    try:
        for kind, want in _PPC_KIND_SENTENCES.items():
            rc, err = _ps_direct(d, f"blocked\tcode-loop\trefs/heads/x\t{kind}\n", 1)
            check(f"①{kind} → 「{want}」", rc == 0 and _ppc_rows_full(err) == [("code-loop", "", want)], err[-400:])
        for label, kind in (("一句是空的", ""), ("weird_kind", "weird_kind"), ("?", "?")):
            rc, err = _ps_direct(d, f"blocked\tcode-loop\trefs/heads/x\t{kind}\n", 1)
            check(f"②{label} → 通用句「{_PPC_KIND_FALLBACK}」", rc == 0 and _ppc_rows_full(err) == [("code-loop", "", _PPC_KIND_FALLBACK)],
                  err[-400:])
        rc, err = _ps_direct(d, "blocked\thome\trefs/heads/x\tbound_tests\n", 1)
        check("②b別的閘的一句不查種類表(原樣印)", rc == 0 and _ppc_rows_full(err) == [("home", "", "bound_tests")], err[-400:])
    finally:
        shutil.rmtree(d, ignore_errors=True)
    hook = (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push").read_text(encoding="utf-8")
    check("③掛鉤原始碼裡沒有 pp_cl_reason", "pp_cl_reason" not in hook, "")


def t_prepush_interrupt_stops_every_gate():
    """[S10] 掛鉤註解區塊「中斷就停」列舉的每一支 lumos 呼叫被訊號殺掉(回傳碼 128 以上)→ 掛鉤以該回傳碼結束、印「<閘名>被中斷」、
    不再開始後面的閘(被殺掉的那支就是最後一次呼叫)、不跑全套;掛鉤自己收到 INT/TERM → 手上那支結束後就結束(130/143)、
    不再開始下一道;等全套測試時被砍(只對掛鉤送 TERM)、按 Ctrl-C(對整個行程群組送 SIGINT)或掛斷(只對掛鉤送 HUP)→ 立刻結束,
    ★全套測試的各片(掛鉤的孫行程)也要收掉★,不留下繼續跑的孤兒、TMPDIR 底下不留東西;裁判簽名與圖譜健檢回 2 照舊記成擋下。
    清單與程式要對得上:非註解的 pp_stop_if_signaled 呼叫行數 = 清單筆數。(併入原 t_prepush_gates_stop_on_signal。)
    對照組:把掛鉤裡的停下全拿掉,同一支被殺掉的呼叫就不會以那個回傳碼結束。
    翻紅釘(2026-10-14 逐條變異實測):拿掉任一支後面的 pp_stop_if_signaled → 那一支紅;門檻改成只認 130 → 全紅;
    陷阱裡不 exit(舊寫法)→ ④⑤⑥⑦紅;跑測試的子殼不收它起的各片(代碼審 r1 併發席 1)→ ⑥⑦⑨紅;裁判簽名改成只有 rc1 才擋 → ⑧紅;
    主殼或子殼不接 HUP(代碼審 r2 併發席 2)→ ⑨紅。⑥⑦⑨看那一片的 pid 有沒有消失,不靠計時窗口(代碼審 r2 邊界席:負載下會假綠)。
    ★片自己起的孫行程也要收★(代碼審 r3 併發席 2):各片各自一個行程群組、收的時候整組收;⑩看假全套起的那個 sleep 有沒有消失。
    ⑪只對跑測試的子殼送 HUP(代碼審 r3 邊界席 2、合約席 3:原本只有主殼收到訊號的情境,子殼的 HUP 陷阱拿掉照綠)。
    翻紅釘(2026-10-14 變異實測):拿掉子殼的 HUP 陷阱 → ⑪紅;_pp_kill_jobs 改回只送給本人 → ⑩⑪紅;起片時不換群組 → ⑩⑪紅。
    ⑪驗 rc == 1(代碼審 r4 合約席 2):子殼 exit 129、主殼把非零的子殼結束碼當成測試沒過,印「有紅」、回 1;這時「紅的是這幾支」是空的
    (沒有任何一支測試真的紅,是跑測試的子殼被掛斷)。翻紅釘:子殼結束碼 128 以上時掛鉤直接以那個碼結束 → ⑪紅(原本只驗非零,照綠)。
    ⑫整組送 TERM 時片正在 fork(代碼審 r4 併發席 1):假片收到 TERM 才生一個孫行程,只送一發時它一定變孤兒;
    翻紅釘:拿掉 _pp_kill_jobs 的第二發 → ⑫紅;第二發不短等直接送 → ⑫紅。
    啟動後毫秒級隨機送訊號的壓力實測跑一輪要幾分鐘,不放進這支,數字記在代碼審 r3-fix.json、r4-fix.json。"""
    print("t_prepush_interrupt_stops_every_gate")
    import re, subprocess as sp, time as _time
    _need_src("scripts/hooks/pre-push")
    hook = Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push"
    txt = hook.read_text(encoding="utf-8")
    entries = re.findall(r"^# 中斷就停:([a-z-]+)\|([^|\n]+)\|(.+)$", txt, flags=re.M)
    calls = [ln for ln in txt.splitlines() if re.match(r"^\s*pp_stop_if_signaled \"", ln)]
    check("①清單在、而且跟程式裡的 pp_stop_if_signaled 呼叫行數一樣多", len(entries) >= 9 and len(entries) == len(calls),
          f"清單 {len(entries)} 筆、呼叫 {len(calls)} 行")
    check("①刻意不接的也列在同一個區塊、各附理由", len(re.findall(r"^# 中斷不停:[^|\n]+\|.{4,}$", txt, flags=re.M)) >= 4, "")
    root, base, head = _ppc_repo()
    old_hook = root.with_name(root.name + "-oldhook")
    try:
        z = "0" * 40
        normal = f"refs/heads/main {head} refs/heads/main {base}\n"
        newbr = f"refs/heads/main {head} refs/heads/feat {z}\n"
        old_hook.write_text(re.sub(r"^[ \t]*pp_stop_if_signaled \".*\n", "", txt, flags=re.M), encoding="utf-8")
        # 推 tag 才會叫安全證據那一支(掛鉤一律叫,不再讀 lumos 原文找旗標),那一筆改推 tag;清單的中文名跟一般代碼審判定一樣,用說明欄分
        tag = f"refs/tags/v1 {head} refs/tags/v1 {z}\n"
        for cmd, name, _what in entries:
            stdin = newbr if cmd == "push-range" else (tag if "security-only" in _what else normal)
            # 改問選擇點那一支只在規格閘沒跑完時才叫:讓假規格閘回 3
            more = {"FAKE_RCS": "spec-gate:3"} if "choice-only" in _what else {}
            rc, lines, out = _ppc_run(root, stdin, FAKE_SIG_CMD=cmd, **more)
            last = lines[-1] if lines else ""
            # 握手 hook-api 不帶參數,記下來的那一行就是 "hook-api" 本身
            hit = last == cmd or last.startswith(cmd + " ")
            check(f"②{_what}被殺掉 → 以那個回傳碼結束、講明、被殺掉的是最後一次呼叫、全套沒跑",
                  rc >= 128 and f"{name}被中斷(rc={rc})" in out and hit and "SUITE" not in lines,
                  f"rc={rc} last={last!r} {out[-300:]}")
            rc, lines, out = _ppc_run(root, stdin, hook=old_hook, FAKE_SIG_CMD=cmd, **more)
            check(f"③對照:拿掉停下的掛鉤,{_what}被殺掉時不會以 128 以上結束", rc < 128, f"rc={rc}")
        for sig, want in (("SIGTERM", 143), ("SIGINT", 130)):
            rc, lines, out = _ppc_run(root, normal, FAKE_HOOK_SIG_CMD="home", FAKE_HOOK_SIG=sig)
            check(f"④掛鉤自己收到 {sig}(每支檔有家跑到一半)→ 那支結束後掛鉤以 {want} 結束、不再開始筆記形狀擋、全套沒跑",
                  rc == want and lines and lines[-1].startswith("home check") and "SUITE" not in lines,
                  f"rc={rc} {lines[-3:]} {out[-300:]}")
        tmp = root.with_name(root.name + "-tmp")
        outf = tmp / "bg.out"
        linger = 60.0   # 假全套送出訊號後睡這麼久:沒被收掉就是孤兒,遠長於下面等它消失的時限
        _pids_seen = []

        def _alive(pid):
            import os as _os
            try:
                _os.kill(pid, 0)
            except ProcessLookupError:
                return False
            except PermissionError:
                return True
            return True

        def _suite_run(sig, new_session, late=False):
            """起掛鉤、讓假全套在跑的時候送訊號 → (rc, 起掛鉤到掛鉤結束的秒數, 輸出, 假全套那片的 pid 或 None, 那片在時限內消失沒,
            那片自己起的孫行程在時限內消失沒)。
            ★孤兒判準不靠計時窗口★(代碼審 r2 邊界席):直接看那一片的 pid——掛鉤結束後 10 秒內還在就是孤兒。
            原本靠「假全套睡 4 秒後記 SUITE-END、測試在起掛鉤後第 5 秒讀」,負載下餘裕只剩約 0.3 秒,拿掉收片陷阱也照綠。"""
            (root / "argv.log").unlink(missing_ok=True)
            kw = dict(start_new_session=True, preexec_fn=_ppc_sigint_default) if new_session else {}
            with open(outf, "w") as fh:
                t0 = _time.monotonic()
                p = sp.Popen(["/bin/bash", str(hook)], cwd=str(root), stdin=sp.PIPE, stdout=fh, stderr=fh, text=True,
                             env=_ppc_env(root, {"FAKE_SUITE_SIG": sig, "FAKE_SUITE_LINGER": str(linger),
                                                 **({"FAKE_SUITE_LATE_KID": "1"} if late else {})}), **kw)
                p.communicate(normal, timeout=120)
                took = _time.monotonic() - t0
            log_txt = (root / "argv.log").read_text(encoding="utf-8") if (root / "argv.log").exists() else ""
            mm = re.search(r"^SUITE-PID (\d+)$", log_txt, flags=re.M)
            pid = int(mm.group(1)) if mm else None
            mk = re.search(r"^SUITE-KID (\d+)$", log_txt, flags=re.M)
            kid = int(mk.group(1)) if mk else None
            ml = re.search(r"^SUITE-LATE (\d+)$", log_txt, flags=re.M)
            if late:   # 收到 TERM 才生的那個孫行程:要它也消失(沒生出來就當成沒消失,不讓情境不成立時照綠)
                kid = int(ml.group(1)) if ml else None
            gone = kid_gone = False
            if pid is not None and kid is not None:
                _pids_seen.extend((pid, kid))
                dl = _time.monotonic() + 10.0
                while (_alive(pid) or _alive(kid)) and _time.monotonic() < dl:
                    _time.sleep(0.05)
                gone, kid_gone = not _alive(pid), not _alive(kid)
            return p.returncode, took, outf.read_text(encoding="utf-8", errors="replace"), pid, gone, kid_gone

        def _tmp_left():
            return sorted(x.name for x in tmp.glob("lumos-prepush*"))
        try:
            # took 的上限是相對量:掛鉤要是等那一片跑完才結束,至少要 linger 秒;取 1/3 當界線,負載下前面幾道閘慢幾秒也不會假紅
            rc, took, bg, pid, gone, kid_gone = _suite_run("1", False)
            check("⑤等全套測試時收到 TERM → 掛鉤立刻以 143 結束(不等背景那支跑完、不印測試結果)",
                  # wall-ok 逾時 正常3 壞了60:掛鉤等背景那片跑完的話至少 linger 秒
                  rc == 143 and pid is not None and took < linger / 3 and "條斷言過" not in bg and "測試有紅" not in bg,
                  f"rc={rc} took={took:.1f}s pid={pid} {bg[-300:]}")
            check("⑥被砍(TERM)之後,全套測試那一片也被收掉(掛鉤結束後 10 秒內那個 pid 就不在了)、TMPDIR 底下沒留 lumos-prepush 開頭的東西",
                  pid is not None and gone and not _tmp_left(), f"pid={pid} gone={gone} {_tmp_left()}")
            check("⑩被砍(TERM)之後,那一片自己起的孫行程也跟著收掉(各片自成一個行程群組、整組收)", kid_gone, f"pid={pid} kid_gone={kid_gone}")
            # 整組送 TERM 的那一刻片正好在 fork:剛生出來的孫行程沒收到那一發(代碼審 r4 併發席 1)。假片在收到 TERM 時才生一個孫行程,
            # 只送一發的話它一定變孤兒;短等後再送第二發才收得到。
            rc, took, bg, pid, gone, kid_gone = _suite_run("1", False, late=True)
            check("⑫整組送 TERM 時片正在生孫行程(收到 TERM 才生)→ 短等後的第二發把那個孫行程也收掉、掛鉤以 143 結束",
                  rc == 143 and pid is not None and kid_gone, f"rc={rc} pid={pid} kid_gone={kid_gone} {bg[-300:]}")
            rc, took, bg, pid, gone, kid_gone = _suite_run("INT", True)
            check("⑦等全套測試時按 Ctrl-C(整個行程群組收到 SIGINT)→ 掛鉤以 130 結束,全套那一片也被收掉、TMPDIR 底下沒留東西",
                  # wall-ok 逾時 正常3 壞了60:掛鉤等背景那片跑完的話至少 linger 秒
                  rc == 130 and pid is not None and took < linger / 3 and gone and not _tmp_left(),
                  f"rc={rc} took={took:.1f}s pid={pid} gone={gone} {_tmp_left()} {bg[-300:]}")
            check("⑩按 Ctrl-C 之後,那一片自己起的孫行程也跟著收掉", kid_gone, f"pid={pid} kid_gone={kid_gone}")
            rc, took, bg, pid, gone, kid_gone = _suite_run("HUP", False)
            check("⑨等全套測試時只對掛鉤送 SIGHUP(ssh、編輯器掛斷)→ 掛鉤以 129 結束,全套那一片也被收掉、TMPDIR 底下沒留東西",
                  # wall-ok 逾時 正常3 壞了60:掛鉤等背景那片跑完的話至少 linger 秒
                  rc == 129 and pid is not None and took < linger / 3 and gone and not _tmp_left(),
                  f"rc={rc} took={took:.1f}s pid={pid} gone={gone} {_tmp_left()} {bg[-300:]}")
            check("⑩掛斷之後,那一片自己起的孫行程也跟著收掉", kid_gone, f"pid={pid} kid_gone={kid_gone}")
            # 只對跑測試的子殼送 HUP(代碼審 r3 邊界席 2、合約席 3):主殼沒收到訊號,只能靠子殼自己的 HUP 陷阱收片;
            # 子殼結束碼非零,掛鉤當成測試沒過擋下(不能放行;擋下時照設計把測試 log 複製一份到 TMPDIR 給人看,所以不驗 TMPDIR 乾淨)
            rc, took, bg, pid, gone, kid_gone = _suite_run("SUBHUP", False)
            check("⑪跑測試的子殼自己收到 SIGHUP → 那一片與它的孫行程都收掉、掛鉤回 1 擋下(子殼 exit 129 → 當成測試沒過)",
                  # wall-ok 逾時 正常3 壞了60:掛鉤等背景那片跑完的話至少 linger 秒
                  rc == 1 and pid is not None and took < linger / 3 and gone and kid_gone,
                  f"rc={rc} took={took:.1f}s pid={pid} gone={gone} kid_gone={kid_gone} {bg[-300:]}")
        finally:
            import os as _os, signal as _signal
            for _pid in _pids_seen:   # 沒被收掉的孤兒(紅的時候)由這裡砍掉,不留給機器
                if _alive(_pid):
                    try:
                        _os.kill(_pid, _signal.SIGKILL)
                    except OSError:
                        pass
        for gate, cmd in (("anchor", "anchor"), ("doctor", "doctor")):
            rc, lines, out = _ppc_run(root, normal, FAKE_RCS=f"{cmd}:2")
            check(f"⑧{gate} 回 2 → 照舊記成擋下(非零就擋)", rc == 1 and _ppc_rows(out) == [(gate, "")], f"rc={rc} {out[-300:]}")
    finally:
        _ppc_cleanup(root)
        old_hook.unlink(missing_ok=True)


_PPL_FAKE = r'''import os, sys, pathlib
out = pathlib.Path(os.environ["PPL_OUT"])
out.write_text("START %s %d %d\n" % (__name__, os.getpid(), os.getpgid(0) if hasattr(os, "getpgid") else -1), encoding="utf-8")
with out.open("a", encoding="utf-8") as fh:
    fh.write("ARGV %r\n" % (sys.argv,))
    fh.write("END\n")
sys.exit(int(sys.argv[1]))
'''


def t_prepush_interrupt_launcher_without_setpgid():
    """全套測試每片的啟動器(掛鉤的 _PP_OWN_PGRP)在沒有 os.setpgid 的 Python(原生 Windows)上也要照常把測試檔跑完、
    離開碼照實傳出(代碼審 r4 正確性席 1、併發席 2、通才席 1):原本無條件 setpgid → AttributeError、每片 rc1,推送永遠被擋,
    「紅的是這幾支」又是空的;就算繞過 setpgid,Windows 的 os.execv 是起新行程後讓舊的立刻結束(外層回 0),測試還沒跑完就判綠。
    判準(人判,不是照啟動器算):假測試檔的離開碼 0/3/1 原樣傳出(3 = 每片都選中 0 支,掛鉤靠它判「沒選中」);
    假測試檔真的跑到最後(寫下 END)、以 __main__ 身分跑、參數原樣收到。
    模擬 Windows:包一層先 del os.setpgid,並把 os.execv 換成「立刻以 0 結束」(Windows 上 execv 的外層語意)。
    setpgid 丟 OSError(不准換群組的環境)也要照跑。POSIX 對照:有 setpgid 時片自成一個群組(組號 = 自己的 pid)。
    翻紅釘:拿掉 hasattr 判斷 → ②紅(AttributeError rc1);沒 setpgid 時改走 execv → ②紅(rc0、沒寫 END)。"""
    print("t_prepush_interrupt_launcher_without_setpgid")
    import os, re, subprocess as sp
    _need_src("scripts/hooks/pre-push")
    txt = (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push").read_text(encoding="utf-8")
    mm = re.search(r"^[ \t]*_PP_OWN_PGRP='([^']*)'", txt, flags=re.M)
    launcher = mm.group(1) if mm else ""
    calls = [ln for ln in txt.splitlines() if not ln.lstrip().startswith("#")
             and ln.rstrip().endswith(" &") and '"$REPO_ROOT/scripts/test_lumos.py"' in ln]
    check("①前置:啟動器抽得到,而且全套測試的每個起片處都經過它", bool(launcher) and len(calls) >= 2
          and all('"$PY" -c "$_PP_OWN_PGRP" "$PY" ' in ln for ln in calls), f"{launcher!r} {calls}")
    d = Path(tempfile.mkdtemp(prefix="gctl-pplaunch-"))
    try:
        fake = d / "fake suite.py"
        fake.write_text(_PPL_FAKE, encoding="utf-8")
        out = d / "out.txt"
        win = ("import os\nif hasattr(os, 'setpgid'):\n    del os.setpgid\nos.execv = lambda *a: os._exit(0)\n"
               "exec(compile(%r, '<launcher>', 'exec'))\n" % launcher)
        eperm = ("import os, errno\ndef _no(*a):\n    raise PermissionError(errno.EPERM, 'no')\nos.setpgid = _no\n"
                 "exec(compile(%r, '<launcher>', 'exec'))\n" % launcher)
        for label, prog in (("沒有 os.setpgid(模擬 Windows)", win), ("setpgid 丟 OSError", eperm), ("POSIX 照常", launcher)):
            for want in (0, 3, 1):
                out.unlink(missing_ok=True)
                r = sp.run([sys.executable, "-c", prog, sys.executable, str(fake), str(want), "--suite", "a b"],
                           capture_output=True, text=True, timeout=60, env={**os.environ, "PPL_OUT": str(out)})
                got = out.read_text(encoding="utf-8") if out.exists() else ""
                check(f"②{label}:假測試檔離開碼 {want} 原樣傳出、跑到最後、以 __main__ 身分跑、參數原樣",
                      r.returncode == want and got.startswith("START __main__ ") and got.rstrip().endswith("END")
                      and f"ARGV {[str(fake), str(want), '--suite', 'a b']!r}" in got,
                      f"rc={r.returncode} out={got!r} err={r.stderr[-300:]!r}")
                if label == "POSIX 照常" and want == 3 and hasattr(os, "setpgid"):
                    st = got.split()
                    check("③POSIX 對照:有 setpgid 時那一片自成一個行程群組(組號 = 自己的 pid)",
                          len(st) >= 4 and st[2] == st[3], got)
    finally:
        import shutil
        shutil.rmtree(d, ignore_errors=True)


def t_prepush_collects_all_blocks():
    """[S1][S2] 用真的 lumos 跑推送前掛鉤(搭法沿用 t_prepush_cheap_gates_run_before_expensive_suite)。
    S1:圖譜健檢有壞連結、而且簽名檔改過沒提交 → 回 1,兩道的完整說明都印、彙總裡兩道都列出,全套沒被跑到。
    S2:只有圖譜健檢擋 → 回 1,印它原本的完整說明加彙總(1 筆 1 道閘),全套沒跑;都沒擋 → 照舊跑到全套、不印彙總。
    翻紅釘:圖譜健檢擋下改回 exit 1 → ①只剩一道而紅;判斷點拿掉 → ①③全套跑了而紅;彙總不印 → ①③紅。"""
    print("t_prepush_collects_all_blocks")
    import subprocess as _sp, os as _os, shutil as _sh
    hook = Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push"
    if not hook.is_file():
        raise _SrcOnly("消費端沒有 pre-push(非來源 repo),這段沒驗到")
    lumos_real = Path(GRAPHCTL).resolve()

    def mk(break_graph):
        d = Path(tempfile.mkdtemp(prefix="gctl-ppcollect-"))
        _sp.run(["git", "init", "-b", "main", str(d)], capture_output=True)
        _sp.run(["git", "-C", str(d), "config", "user.email", "t@t"], capture_output=True)
        _sp.run(["git", "-C", str(d), "config", "user.name", "t"], capture_output=True)
        (d / "scripts").mkdir()
        (d / "scripts" / "lumos").symlink_to(lumos_real)
        (d / "skills" / "lumos-project-notes").mkdir(parents=True)
        marker = d / "EXPENSIVE-SUITE-RAN"
        for name in ("test_lumos.py", "test_autonomous_loop.py"):
            (d / "scripts" / name).write_text(
                f"from pathlib import Path\nPath({str(marker)!r}).write_text('ran')\nprint('FAKE ok')\n", encoding="utf-8")
        kg = d / "docs" / "t-knowledge" / "Systems"
        kg.mkdir(parents=True)
        bad = '\n  - "[[Systems/根本不存在的節點]]"' if break_graph else ""
        (kg / "a.md").write_text(f"---\ntype: system\nstatus: done\nrelated:{bad or ' []'}\nsummary: |-\n  KEY:測試用\n---\n# a\n",
                                 encoding="utf-8")
        (d / "governance").mkdir()
        _sp.run([sys.executable, str(lumos_real), "anchor", "approve", "--note", "fixture"], cwd=str(d), capture_output=True)
        _sp.run(["git", "-C", str(d), "add", "-A"], capture_output=True)
        _sp.run(["git", "-C", str(d), "commit", "-qm", "init"], capture_output=True)
        return d, marker

    def run(d):
        env = {k: v for k, v in _os.environ.items() if k != "LUMOS_PUSH_ATTEMPT"}
        env["GIT_DIR"] = str(d / ".git")
        return _sp.run(["/bin/bash", str(hook)], cwd=str(d), input="refs/heads/main dummy refs/heads/main dummy\n",
                       capture_output=True, text=True, env=env, timeout=300)
    d1, m1 = mk(break_graph=True)
    d2, m2 = mk(break_graph=False)
    try:
        bl = d1 / "governance" / "anchor-baseline.json"
        check("前置:現場真的產出簽名檔了", bl.is_file(), str(bl))
        bl.write_text(bl.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        r = run(d1)
        rows = _ppc_rows(r.stderr) or []
        gates = [g for g, _ in rows]
        check("①S1 兩道同時擋:回 1、兩道的說明都印、全套沒跑", r.returncode == 1 and not m1.exists()
              and "知識庫健康檢查發現問題" in r.stderr and "簽名檔改過了但沒提交" in r.stderr,
              f"rc={r.returncode} {r.stderr[-600:]}")
        check("②S1 彙總裡兩道都列出(筆數、閘數照實算)", "doctor" in gates and "anchor-baseline" in gates
              and _ppc_header(r.stderr) == (len(rows), len(set(gates))) and len(rows) >= 2, f"{rows} {r.stderr[-600:]}")
        _sp.run(["git", "-C", str(d1), "checkout", "--", "governance/anchor-baseline.json"], capture_output=True)
        r = run(d1)
        check("③S2 只有圖譜健檢擋:回 1、印它原本的完整說明加彙總(1 筆 1 道閘)、全套沒跑",
              r.returncode == 1 and not m1.exists() and "知識庫健康檢查發現問題" in r.stderr and "三條路選一條" in r.stderr
              and _ppc_header(r.stderr) == (1, 1) and _ppc_rows(r.stderr) == [("doctor", "")], f"rc={r.returncode} {r.stderr[-600:]}")
        r = run(d2)
        check("④S2 都沒擋:照舊跑到全套、不印彙總", m2.exists() and _ppc_header(r.stderr) is None, f"rc={r.returncode} {r.stderr[-400:]}")
    finally:
        _sh.rmtree(d1, ignore_errors=True)
        _sh.rmtree(d2, ignore_errors=True)


def t_prepush_stops_without_python():
    """[S3] 找不到 Python 3.14 時,推送前掛鉤立刻結束:回 1、只印找不到 3.14 的說明,不收集、不往下跑
    (後面的閘一道都沒印、沒有彙總)。守的是既有行為不被改壞,改動前就是綠的。
    現場刻意讓簽名檔改過沒提交:掛鉤要是沒停、往下收集,那一道一定會印「簽名檔改過了但沒提交」。
    翻紅釘:找不到 3.14 那裡的 exit 1 改成 pp_record_block → 後面的閘照跑、印出別道的擋下句與彙總而紅。"""
    print("t_prepush_stops_without_python")
    import os as _os, tempfile as _tf, subprocess as _sp, shutil as _sh
    if not hasattr(_os, "setsid"):
        raise _SrcOnly("非 POSIX,這段沒驗到")
    _need_src("scripts/hooks/pre-push")
    hook = Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push"
    tmp = Path(_tf.mkdtemp(prefix="gctl-ppnopy-"))
    try:
        nopy = _py314_sysbin(tmp)
        root = _py314_hook_repo(tmp / "a")
        (root / "governance").mkdir()
        (root / "governance" / "anchor-baseline.json").write_text("{}\n", encoding="utf-8")
        _sp.run(["git", "-C", str(root), "add", "-A"], capture_output=True)
        _sp.run(["git", "-C", str(root), "commit", "-qm", "b", "--no-verify"], capture_output=True)
        (root / "governance" / "anchor-baseline.json").write_text("{}\n\n", encoding="utf-8")
        base = {k: v for k, v in _os.environ.items() if k not in ("LUMOS_PYTHON", "LUMOS_REEXEC_PYTHON", "GIT_DIR")}
        base.update(HOME=str(tmp), LUMOS_PYTHON_SEARCH_DIRS=str(tmp / "nowhere"), PATH=str(nopy))
        r = _sp.run(["/bin/bash", str(hook)], cwd=str(root), capture_output=True, text=True, input="", env=base, timeout=120)
        check("①找不到 3.14 → 回 1、印說明", r.returncode == 1 and "要用 Python 3.14" in r.stderr, r.stderr[-400:])
        check("②立刻結束:後面的閘一道都沒跑(沒有簽名檔那道的擋下句)、沒有彙總",
              "簽名檔改過了但沒提交" not in r.stderr and "這次推送共有" not in r.stderr and "簡版彙總" not in r.stderr
              and "負責把關的檔案" not in r.stderr, r.stderr[-600:])
    finally:
        _sh.rmtree(tmp, ignore_errors=True)


_CLKG_GOLD_A = ("  受波及合約測試:受波及合約的測試全綠(1 支)\n",
                "擋下:這次改動有 2 題效能檢核適用,但表態不完整(2 處)——分支 feat,版本 <SHA8>。\n  - kt-fake-a:沒有表態\n  - kt-fake-b:沒有表態\n"
                "在意的原因:題目推到眼前不等於有人回答;推送前每一題要有機器讀得懂的交代(做到了附證據/不適用附理由/待辦連 Issue),這不是審查,跟 tier 無關。\n"
                "接下來(適用題算在 <SHA>..<SHA>,樣板用同一個範圍):\n"
                "    lumos pitfalls --diff <SHA>..<SHA> --dispositions-template --carry > /tmp/disp.json   # 填完:\n"
                "    lumos code-loop dispositions /tmp/disp.json\n")
_CLKG_GOLD_B = ("",
                "⚠ code-loop check: BLOCKED——這次高風險改動還不能推(分支 feat,版本 <SHA8>):受波及合約的測試沒過:t_fake_contract(1 支紅)\n"
                "  受波及合約測試:受波及合約的測試沒過:t_fake_contract(1 支紅)\n"
                "  真的跑不了(外部 DB 不在、環境缺)→ 留痕跳過:\n"
                "    lumos code-loop check --diff <範圍> --skip-bound-tests --note \"<為什麼>\"\n")


def _clkg_last_blocks(out):
    ln = [ln for ln in out.splitlines() if ln.startswith("LUMOS-BLOCKS:")]
    return ln[-1] if ln else None


def t_code_loop_check_keep_going():
    """[S4] code-loop check --keep-going:表態不完整且有新增告警 → 兩個原因都印、回 1;合約測試紅且 tier=high 又沒留痕 → 兩個原因都印;
    不帶 --keep-going → 只印第一個,stdout 與 stderr 跟改動前一字不差(_CLKG_GOLD_A/B 是改動前用同一個現場錄下來的輸出)。
    帶旗標時多印一行 LUMOS-BLOCKS:(給掛鉤讀);--json 多一個 blocks 清單、reason 放第一筆、tier 是算出來的分級;
    治理帳照舊一次判定一筆 code-loop blocked,extra 帶 blocks 的種類清單;合約測試只是低風險提醒時不記成擋下、照印「只提醒不擋」。
    現場在行程內跑:判定函式「問別人」的那幾支換成假的(合約測試、表態、新增告警、pitfalls、留痕),判定函式與印訊息那段照真的跑。
    翻紅釘:keep-going 模式第一個擋下就回傳 → ③④紅;不帶旗標時也跑完四道 → ①紅(lint 被叫)、②紅;合約測試狀態句照第一個原因或整體 blocked 選 → ⑤b紅。"""
    print("t_code_loop_check_keep_going")
    import json as _j, subprocess as _sp
    root = _clkg_repo()
    try:
        rc, o, e, c = _clkg_run(root, keep_going=False, disp=True, lint=True)
        check("①不帶:表態+新增告警都會擋 → 只印表態那一個,新增告警閘沒跑,輸出跟改動前一字不差",
              rc == 1 and (o, e) == _CLKG_GOLD_A and ("lint",) not in c, f"rc={rc}\n{o!r}\n{e!r}")
        rc, o, e, c = _clkg_run(root, keep_going=False, bt="red", tier="high")
        check("②不帶:合約測試紅+tier=high 沒留痕 → 只印合約測試那一個,一字不差", rc == 1 and (o, e) == _CLKG_GOLD_B,
              f"rc={rc}\n{o!r}\n{e!r}")
        led = root / "docs" / ".governance-log.jsonl"
        n0 = len(led.read_text(encoding="utf-8").splitlines()) if led.exists() else 0
        rc, o, e, c = _clkg_run(root, keep_going=True, disp=True, lint=True)
        check("③帶:表態與新增告警兩個原因都印(原本的擋下句)、回 1",
              rc == 1 and "表態不完整(2 處)——分支 feat" in e and "這次改動帶進了新的問題(1 條新增的告警)" in e
              and "lumos lint-waive fp1" in e, e[-800:])
        check("③機讀行列出兩種", _clkg_last_blocks(o) == "LUMOS-BLOCKS: dispositions,lint_new", o[-300:])
        evs = [_j.loads(x) for x in led.read_text(encoding="utf-8").splitlines()[n0:] if x.strip()]
        cl = [x for x in evs if x.get("gate") == "code-loop" and x.get("kind") == "blocked"]
        check("③治理帳照舊一筆 code-loop blocked,extra 帶種類清單", len(cl) == 1 and cl[0].get("blocks") == ["dispositions", "lint_new"],
              str(evs)[:600])
        rc, o, e, c = _clkg_run(root, keep_going=True, bt="red", tier="high")
        check("④帶:合約測試紅且 tier=high 沒留痕 → 兩個原因都印、回 1", rc == 1 and "受波及合約的測試沒過" in e
              and "tier=high 且無留痕" in e, e[-800:])
        check("④機讀行", _clkg_last_blocks(o) == "LUMOS-BLOCKS: bound_tests,review", o[-300:])
        check("④合約測試記成擋下 → 印跳過指令,不印「只提醒不擋」", "--skip-bound-tests" in e and "只提醒不擋" not in e, e[-800:])
        rc, o, e, c = _clkg_run(root, keep_going=True, bt="red", advisory=True, disp=True)
        check("⑤低風險合約紅只是提醒+表態擋 → 只記表態、照印「只提醒不擋」",
              rc == 1 and _clkg_last_blocks(o) == "LUMOS-BLOCKS: dispositions" and "只提醒不擋" in e, o[-200:] + e[-600:])
        rc, o, e, c = _clkg_run(root, keep_going=True, bt="red", advisory=True, lint=True)
        check("⑤b低風險合約紅只是提醒+新增告警擋(第一個原因不是表態)→ 照印「只提醒不擋」,不印合約測試的跳過指令",
              rc == 1 and _clkg_last_blocks(o) == "LUMOS-BLOCKS: lint_new" and "只提醒不擋" in e and "--skip-bound-tests" not in e,
              o[-200:] + e[-600:])
        rc, o, e, c = _clkg_run(root, keep_going=True, bt="red", tier="high", as_json=True)
        v = _j.loads(o.strip().splitlines()[-1]) if o.strip() else {}
        check("⑥--json:blocks 兩筆、reason 是第一筆、tier 是算出來的 high", v.get("blocked") is True
              and [b.get("reason_kind") for b in v.get("blocks") or []] == ["bound_tests", "review"]
              and v.get("reason") == (v.get("blocks") or [{}])[0].get("reason") and v.get("tier") == "high", str(v)[:500])
        check("⑥--json:blocks 每筆只有 reason_kind、reason 兩個鍵(輸出契約;沒人讀的欄位不放,代碼審 r2 通才席)",
              bool(v.get("blocks")) and all(sorted(b) == ["reason", "reason_kind"] for b in v.get("blocks") or []), str(v.get("blocks"))[:400])
        rc, o, e, c = _clkg_run(root, keep_going=True)
        check("⑦帶旗標、沒有一道擋 → 回 0、機讀行是空的", rc == 0 and _clkg_last_blocks(o) == "LUMOS-BLOCKS: ", o[-300:])
        r = _sp.run([sys.executable, GRAPHCTL, "code-loop", "check", "--help"], capture_output=True, text=True)
        check("⑧code-loop check --help 有 --keep-going", "--keep-going" in r.stdout, r.stdout[-300:])
        check("⑧scripts/lumos 原始碼裡有 \"--keep-going\" 字樣(掛鉤讀檔找它判版本,不執行 --help)",
              '"--keep-going"' in Path(GRAPHCTL).read_text(encoding="utf-8"), "")
    finally:
        import shutil as _sh
        _sh.rmtree(root, ignore_errors=True)


def t_code_loop_keep_going_pass_sites_keep_blocks():
    """[S13] code-loop check --keep-going 已記下一筆擋下之後,走到 8 個放行站點的每一個都仍回 1:pitfalls 失敗、pitfalls 沒有 JSON、
    pitfalls 例外、tier 不是 high、留痕有效、留痕過時但屬簿記豁免、留痕要求被環境變數跳過、合併側放行;pitfalls 失敗(三種)時新增告警閘照跑。
    每個站點先跑一次「沒有先前的擋下」當前置:同一個現場回 0,證明真的走到那個放行站點。
    另掃判定函式原始碼:每個 return 要嘛是 _fin(...),要嘛是「緊接在 `if <變數>:` 底下、回傳由 kg.hit(...) 指派的那個變數」
    (不帶旗標時 hit 回的就是 fin(v);帶旗標時回 None,所以回傳前一定要判非空)。
    翻紅釘:任一站點直接 return 放行(不經 _fin)→ 那一站紅、原始碼守衛也紅;pitfalls 失敗時不跑新增告警閘 → ③紅;
    把 `if _stop: return _stop` 改成無條件 return _stop → ⑤紅(代碼審 r2 合約席 2)。"""
    print("t_code_loop_keep_going_pass_sites_keep_blocks")
    import ast
    # 原始碼守衛先跑:行為那段若因判定函式回 None 而例外,這一段照樣給得出結論
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    tree = ast.parse(src)
    fn = next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_codeloop_guard_verdict"), None)
    bad = []
    # 「這一道擋下」的結果(收集分流 kg.hit(...) 指派的變數)也算經過收尾:hit 不帶旗標時回的就是 fin(v),帶旗標時回 None 不回傳
    via_hit = set()
    if fn is not None:
        for x in ast.walk(fn):
            if isinstance(x, ast.Assign) and isinstance(x.value, ast.Call) and isinstance(x.value.func, ast.Attribute) \
                    and x.value.func.attr == "hit":
                via_hit.update(tg.id for tg in x.targets if isinstance(tg, ast.Name))
    kg_src = ast.get_source_segment(src, next((n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "_CodeloopKg"),
                                              ast.Pass())) or ""
    check("⑤前置:收集分流 hit 不帶旗標時回的是 self.fin(v)", "return self.fin(v)" in kg_src, kg_src[:300])

    # 回傳 hit 指派的變數時,緊鄰的外層要是 `if <那個變數>:`、而且 return 是那個 if 本體的第一句(帶旗標時 hit 回 None,
    # 無條件 return 會讓整個判定函式回 None、下游 .get 崩;代碼審 r2 合約席 2)。guarded 記下這種 return 的行號。
    guarded = set()

    def walk(node):
        for ch in ast.iter_child_nodes(node):
            if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                continue
            if isinstance(ch, ast.If) and isinstance(ch.test, ast.Name) and ch.body and isinstance(ch.body[0], ast.Return) \
                    and isinstance(ch.body[0].value, ast.Name) and ch.body[0].value.id == ch.test.id:
                guarded.add(ch.body[0].lineno)
            if isinstance(ch, ast.Return):
                v = ch.value
                if not ((isinstance(v, ast.Call) and isinstance(v.func, ast.Name) and v.func.id == "_fin")
                        or (isinstance(v, ast.Name) and v.id in via_hit and ch.lineno in guarded)):
                    bad.append(ch.lineno)
            walk(ch)
    if fn is not None:
        walk(fn)
    n_ret = len([1 for x in ast.walk(fn) if isinstance(x, ast.Return)]) if fn is not None else 0
    check("⑤判定函式的每個 return 要嘛是 _fin(...),要嘛是緊接在 `if <變數>:` 底下回傳 hit 指派的那個變數",
          fn is not None and not bad and n_ret >= 8 and guarded, f"不合的行:{bad} 總數 {n_ret} 有判非空的 {sorted(guarded)}")
    root = _clkg_repo()
    try:
        sites = (("pitfalls 失敗", dict(pf="fail"), dict(bt="red")),
                 ("pitfalls 沒有 JSON", dict(pf="nojson"), dict(bt="red")),
                 ("pitfalls 例外", dict(pf="exc"), dict(bt="red")),
                 ("tier 不是 high", dict(tier="standard"), dict(disp=True)),
                 ("留痕有效", dict(tier="high", marker="same"), dict(disp=True)),
                 ("留痕過時但屬簿記豁免", dict(tier="high", marker="stale", exempt=True), dict(disp=True)),
                 ("留痕要求被環境變數跳過", dict(tier="high", env_skip=True), dict(disp=True)),
                 ("合併側放行", dict(tier="high", merge_pass=True), dict(disp=True)))
        for name, site, prior in sites:
            rc0, _o0, e0, _c0 = _clkg_run(root, keep_going=True, **site)
            check(f"①前置({name}):沒有先前的擋下 → 回 0(真的走到這個放行站點)", rc0 == 0, f"rc={rc0} {e0[-300:]}")
            rc, o, e, c = _clkg_run(root, keep_going=True, **site, **prior)
            want = "bound_tests" if "bt" in prior else "dispositions"
            check(f"②{name}:先記下一筆擋下 → 仍回 1、機讀行留著那一筆", rc == 1 and _clkg_last_blocks(o) == f"LUMOS-BLOCKS: {want}",
                  f"rc={rc} {o[-200:]} {e[-300:]}")
            if site.get("pf"):
                check(f"③{name}:新增告警閘照跑", ("lint",) in c, str(c))
        rc, o, e, c = _clkg_run(root, keep_going=True, pf="fail", bt="red", lint=True)
        check("④pitfalls 失敗時新增告警閘照判:合約紅+新增告警 → 兩筆都記", rc == 1
              and _clkg_last_blocks(o) == "LUMOS-BLOCKS: bound_tests,lint_new", o[-200:])
    finally:
        import shutil as _sh
        _sh.rmtree(root, ignore_errors=True)


def t_code_loop_keep_going_pf_fail_stricter():
    """pitfalls 失敗(回非零、沒有 JSON、例外)而這次改動帶進新告警:不帶 --keep-going 照舊整個 fail-open 放行、新增告警閘不跑;
    帶 --keep-going(推送前掛鉤認得就一律帶)時新增告警閘照跑、擋下 → 掛鉤實際走的路比直接跑 CLI 嚴。計劃〈做法〉5 寫明這個差異,
    這支把兩邊釘住。(代碼審 r1 正確性席 1)
    翻紅釘:keep-going 下 pitfalls 失敗時不跑新增告警閘 → ②紅;不帶旗標時也跑 → ①紅。"""
    print("t_code_loop_keep_going_pf_fail_stricter")
    root = _clkg_repo()
    try:
        for pf in ("fail", "nojson", "exc"):
            rc, o, e, c = _clkg_run(root, keep_going=False, pf=pf, lint=True)
            check(f"①pitfalls {pf}、不帶旗標 → 回 0 放行、新增告警閘沒跑", rc == 0 and ("lint",) not in c, f"rc={rc} {c} {e[-300:]}")
            rc, o, e, c = _clkg_run(root, keep_going=True, pf=pf, lint=True)
            check(f"②pitfalls {pf}、帶 --keep-going → 新增告警閘照跑並擋下、回 1、機讀行只有 lint_new",
                  rc == 1 and ("lint",) in c and _clkg_last_blocks(o) == "LUMOS-BLOCKS: lint_new"
                  and "這次改動帶進了新的問題(1 條新增的告警)" in e, f"rc={rc} {o[-200:]} {e[-400:]}")
    finally:
        import shutil as _sh
        _sh.rmtree(root, ignore_errors=True)


# 種類由別的支(收集分流、收尾)轉手而不是自己產生的地方:值可以不是字面字串,但每支只准有這麼多處(多一處就是有人新開了轉手路)
_CL_REASON_KIND_CARRIERS = {"_CodeloopKg.hit": 1, "_codeloop_kg_finish": 1}


def _cl_reason_kind_sites(src):
    """掃 scripts/lumos 原始碼裡所有「設定 reason_kind」的地方(dict 字面的鍵、reason_kind= 關鍵字參數、x["reason_kind"] = 指派)
    → (字面種類的集合, 值不是字面字串的站點 [(所在函式, 行號)])。所在函式用「類別.方法」或函式名。"""
    import ast
    tree = ast.parse(src)
    kinds, nonlit = set(), []

    def val(owner, v):
        if isinstance(v, ast.Constant) and isinstance(v.value, str):
            kinds.add(v.value)
        else:
            nonlit.append((owner, v.lineno))

    def visit(node, owner):
        for ch in ast.iter_child_nodes(node):
            if isinstance(ch, ast.ClassDef):
                visit(ch, ch.name)
                continue
            if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)):
                visit(ch, f"{owner}.{ch.name}" if owner and not owner.startswith("_fn:") else ch.name)
                continue
            if isinstance(ch, ast.Dict):
                for k, v in zip(ch.keys, ch.values):
                    if isinstance(k, ast.Constant) and k.value == "reason_kind":
                        val(owner, v)
            elif isinstance(ch, ast.keyword) and ch.arg == "reason_kind":
                val(owner, ch.value)
            elif isinstance(ch, ast.Assign):
                for tg in ch.targets:
                    if isinstance(tg, ast.Subscript) and isinstance(tg.slice, ast.Constant) and tg.slice.value == "reason_kind":
                        val(owner, ch.value)
            visit(ch, owner)
    visit(tree, "")
    return kinds, nonlit


# 查不到種類時的通用句:照計劃預期值表 S3 逐字寫在這裡(不從 scripts/lumos 讀)
_PPC_KIND_FALLBACK = "代碼審判定擋下(細節在上面)"


def t_cl_kind_say_covers_reason_kinds():
    """[S9] 漂移守衛(同一支檔內):scripts/lumos 會產生的每個 reason_kind 字面值都在 _CL_KIND_SAY 裡、表上每個種類都有程式會產生
    (補位用的 ? 不算種類,它是轉手處的 or "?",不是字面產生)。設定 reason_kind 的值一律要是字面字串:種類若經變數或組字串產生,
    抽集合那步抽不到、守衛會照綠;只有收集分流與收尾兩處轉手(_CL_REASON_KIND_CARRIERS)可以不是字面,而且各只准一處。
    預期值表 S9:lumos 多產生一個種類 new_kind 而表上沒有 → 紅(②前置)。
    翻紅釘:表上刪一種或多一種 → ①紅;新增一種 reason_kind 沒補表 → ①紅;產生種類改成變數傳入 → ③紅。"""
    print("t_cl_kind_say_covers_reason_kinds")
    import ast
    src = Path(GRAPHCTL).read_text(encoding="utf-8")

    def table(text):
        tree = ast.parse(text)
        for n in tree.body:
            if isinstance(n, ast.Assign) and any(isinstance(tg, ast.Name) and tg.id == "_CL_KIND_SAY" for tg in n.targets):
                return ast.literal_eval(n.value)
        return {}
    say = table(src)
    emitted, nonlit = _cl_reason_kind_sites(src)
    check("①會產生的 reason_kind 跟 _CL_KIND_SAY 的種類一樣(雙向)", bool(say) and bool(emitted) and set(say) == emitted,
          f"產生 {sorted(emitted)} 表 {sorted(say)}")
    mut = src + '\n_x_new = {"blocked": True, "reason_kind": "new_kind"}\n'
    em2, _nl2 = _cl_reason_kind_sites(mut)
    check("②前置:多產生一個種類 new_kind 而表上沒有 → 抓得到", "new_kind" in em2 and set(table(mut)) != em2, "")
    from collections import Counter
    per = Counter(owner for owner, _ln in nonlit)
    stray = [(o, ln) for o, ln in nonlit if o not in _CL_REASON_KIND_CARRIERS]
    over = {o: k for o, k in per.items() if o in _CL_REASON_KIND_CARRIERS and k > _CL_REASON_KIND_CARRIERS[o]}
    check("③設定 reason_kind 的值都是字面字串(只有收集分流與收尾各一處轉手例外)", not stray and not over,
          f"不是字面的:{stray} 轉手處超量:{over}")


def _push_gates_mismatch(hook_txt, gates):
    """掛鉤原文跟閘名表(短名 → 中文名)對不上的地方 → 清單(空的就是對得上)。比三處:
    ①掛鉤 pp_record_block / pp_record_gate 用到的閘名(字面的,加上 _PP_REF_GATES 列的)集合跟表的鍵一樣;
    ②「中斷就停」清單裡子命令是表上短名(note-audit 對 reread)的那幾筆,中文名跟表一樣;
    ③每句「<中文名>這次沒檢查」開頭的中文名在表上。"""
    import re
    code = [ln for ln in hook_txt.splitlines() if not ln.lstrip().startswith("#")]
    used = set()
    for ln in code:
        used.update(re.findall(r"\bpp_record_(?:block|gate) ([a-z][a-z0-9-]*)\b", ln))
        mm = re.match(r'^_PP_REF_GATES="([^"]*)"', ln)
        if mm:
            used.update(mm.group(1).split())
    out = []
    if used != set(gates):
        out.append(f"①閘名:掛鉤多 {sorted(used - set(gates))}、少 {sorted(set(gates) - used)}")
    alias = {"note-audit": "reread", "evidence": "evidence-size"}
    for cmd, name in re.findall(r"^# 中斷就停:([a-z-]+)\|([^|\n]+)\|", hook_txt, flags=re.M):
        g = cmd if cmd in gates else alias.get(cmd)
        if g in gates and name != gates[g]:
            out.append(f"②中斷清單 {cmd}:{name} ≠ {gates[g]}")
    nn = re.findall(r'echo "([^"$]*?)這次沒檢查', "\n".join(code))
    for name in nn:
        if name not in gates.values():
            out.append(f"③「{name}這次沒檢查」的中文名不在表上")
    if len(nn) < 13:
        out.append(f"③「這次沒檢查」那句只找到 {len(nn)} 句(十三道逐 ref 的閘各一句)")
    return out


def t_push_gates_table_matches_hook():
    """[S8] 掛鉤記擋下與記結果用到的閘名集合、「中斷就停」清單與「<中文名>這次沒檢查」那句的中文名,跟 lumos 的 _PUSH_GATES 一致;
    任一邊多一個、少一個或中文名不同都紅。表的鍵與中文名另對計劃〈用詞〉寫死的 _PPC_GATE_NAMES(不拿被測的表當預期值)。
    預期值表 S8 三列:掛鉤多記一道表上沒有的 brand-new-gate → 紅;中斷清單把每支檔有家改成「每支檔有家檢查」→ 紅;表拿掉 reread → 紅(②前置)。"""
    print("t_push_gates_table_matches_hook")
    _need_src("scripts/hooks/pre-push")
    hook = (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push").read_text(encoding="utf-8")
    gates = dict(_load_lumos_module()._PUSH_GATES)
    check("①lumos 的 _PUSH_GATES 照計劃〈用詞〉的 16 道、順序與中文名一字不差", list(gates.items()) == list(_PPC_GATE_NAMES.items()), str(gates))
    probs = _push_gates_mismatch(hook, gates)
    check("①掛鉤跟 _PUSH_GATES 對得上(閘名、中斷清單、這次沒檢查那句)", not probs, "\n".join(probs))
    bad1 = hook + '\n  pp_record_gate brand-new-gate "$ref" passed ok\n'
    bad2 = hook.replace("# 中斷就停:home|每支檔有家|", "# 中斷就停:home|每支檔有家檢查|", 1)
    bad3 = {k: v for k, v in gates.items() if k != "reread"}
    check("②前置:掛鉤多記一道 brand-new-gate → 抓得到", bool(_push_gates_mismatch(bad1, gates)), "")
    check("②前置:中斷清單把每支檔有家改成「每支檔有家檢查」→ 抓得到", bad2 != hook and bool(_push_gates_mismatch(bad2, gates)), "")
    check("②前置:表拿掉 reread → 抓得到", bool(_push_gates_mismatch(hook, bad3)), "")


def _dr_settle(root, name="G"):
    """守衛紀錄 pending → pass,預告句留著(舊版 settle 的樣子)。"""
    g = root / _DR_VAULT / "Verification" / f"{name}.md"
    g.write_text(g.read_text(encoding="utf-8").replace("status: pending", "status: pass").replace("status/pending", "status/pass"),
                 encoding="utf-8")


def t_prepush_and_ci_wire_drift_check():
    """[S18] 推送前掛鉤每個 ref 在 code-loop check 之後、全套測試之前跑 drift check;block 有要處理 → 擋、不跑全套;
    warn 只印、照推;沒寫設定是預設 block、擋;off 放行;LUMOS_SKIP_DRIFT_CHECK=1 放行。印出的每筆都帶 lumos drift fix 修法。
    drift check 回其他非零(工具錯誤、git 太慢、舊版工具沒有 drift)→ 講一句「這次沒檢查」再放行;被訊號殺掉 → 掛鉤停下、不跑全套。
    工具鏈 CI 在 code-loop gate 之後有一步 drift check:回 0 不紅、回 1 印擋下原因並紅、其他非零照原碼紅(工具出錯時寧可紅,
    跟同檔 code-loop gate、note-shape 兩步同一個慣例);before 原樣交(空的換成 40 個 0),帶 --push-remote origin
    --pushed-ref "$GITHUB_REF",起點由 lumos 算(各種形狀在 t_ci_drift_start_shapes)。

    真的跑那支掛鉤:假 lumos 記下每次被叫的參數,drift 子命令轉給真的 lumos,在一個「守衛紀錄這次轉正、預告句還留著」
    的專案上判(c1 要處理)。假全套測試跑起來記一筆 SUITE,拿三者在記錄裡的先後判順序。各種 ref 形狀的起點在
    t_prepush_drift_range_ref_shapes。

    翻紅釘:掛鉤裡 drift check 那段搬到全套測試後面 → ①⑤紅;rc1 不擋 → ①紅;128 以上不停 → ⑨紅;CI 那步拿掉 → ⑦紅;
    CI 那步把 rc 吞掉 → ⑧紅;CI 不帶推送參數 → ⑧起點紅。
    """
    print("t_prepush_and_ci_wire_drift_check")
    import subprocess as sp, os as _os, json as _j, textwrap as _tw, re
    hook = Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push"
    _need_src("scripts/hooks/pre-push", ".github/workflows/ci.yml")
    root = _dr_repo(cfg={"drift_check": {"gate": "block"}})
    vault = root / _DR_VAULT
    (vault / "Verification" / "G.md").write_text(_dr_guard_text("pending"), encoding="utf-8")
    _nh_commit(root, "base")
    base = _na_head(root)
    _dr_settle(root)
    _nh_commit(root, "舊版 settle 的轉正,預告句還留著")
    _dr_hook_fakes(root)

    def pp(**env):
        return _dr_hook_run(root, f"refs/heads/main {_na_head(root)} refs/heads/main {base}\n", **env)

    def at(lines, head):
        return next((i for i, l in enumerate(lines) if l.startswith(head)), -1)

    def order_ok(lines):
        cl, dr, su = at(lines, "code-loop check"), at(lines, "drift check"), at(lines, "SUITE")
        return 0 <= cl < dr < su, f"code-loop={cl} drift={dr} suite={su}"

    rc, lines, out = pp()
    dr_line = lines[at(lines, "drift check")] if at(lines, "drift check") >= 0 else ""
    check("①block:轉正了還留著預告句 → 推送擋下、全套測試沒跑", rc == 1 and at(lines, "SUITE") < 0
          and 0 <= at(lines, "code-loop check") < at(lines, "drift check"), f"rc={rc} {lines} {out[-600:]}")
    check("②擋下時印出每筆的 lumos drift fix 修法與逃生路", "lumos drift fix" in out and "drift_check.gate" in out
          and "LUMOS_SKIP_DRIFT_CHECK=1" in out, out[-800:])
    check("③沒有遠端、找不到主線:範圍原樣交 remote_sha..local_sha(帶遠端 ref 名),lumos 講一聲、用遠端舊值",
          f"--diff {base}..{_na_head(root)}" in dr_line and "--pushed-ref refs/heads/main" in dr_line
          and "找不到主線" in out and "用遠端舊值" in out, dr_line + out[-400:])
    rc, lines, out = pp(LUMOS_SKIP_DRIFT_CHECK="1")
    ok, why = order_ok(lines)
    check("④LUMOS_SKIP_DRIFT_CHECK=1:放行,照跑全套", rc == 0 and ok, f"rc={rc} {why} {out[-400:]}")
    rc, lines, out = pp(FAKE_DRIFT_RC="2")
    ok, why = order_ok(lines)
    check("⑨drift check 回 2(工具錯誤、git 太慢、舊版工具沒有 drift)→ 講明這次沒檢查、放行、照跑全套",
          rc == 0 and ok and "存量漂移這次沒檢查" in out and "推送沒有被擋" in out, f"rc={rc} {why} {out[-400:]}")
    rc, lines, out = pp(FAKE_DRIFT_SIG="1")
    check("⑨drift check 被訊號殺掉(rc≥128)→ 掛鉤停下、不放行、不跑全套",
          rc != 0 and at(lines, "SUITE") < 0 and "被中斷" in out, f"rc={rc} {lines[-3:]} {out[-400:]}")
    (root / ".lumos" / "config.json").write_text(_j.dumps({"drift_check": {"gate": "warn"}}), encoding="utf-8")
    _nh_commit(root, "warn")
    rc, lines, out = pp()
    ok, why = order_ok(lines)
    check("⑤warn:只印不擋,順序是 code-loop check → drift check → 全套測試", rc == 0 and ok
          and "提醒(drift_check.gate=warn" in out, f"rc={rc} {why} {out[-600:]}")
    check("⑤warn 也印 lumos drift fix 修法", "lumos drift fix" in out, out[-600:])
    (root / ".lumos" / "config.json").write_text("{}", encoding="utf-8")
    _nh_commit(root, "沒寫 drift_check")
    rc, lines, out = pp()
    check("⑥沒寫設定 = 預設 block(2026-09-30 起):擋下、全套測試沒跑", rc == 1 and "提醒(drift_check.gate=warn" not in out
          and at(lines, "SUITE") < 0, f"rc={rc} {out[-400:]}")
    (root / ".lumos" / "config.json").write_text(_j.dumps({"drift_check": {"gate": "off"}}), encoding="utf-8")
    _nh_commit(root, "off")
    rc, lines, out = pp()
    check("⑥off:放行、不判(lumos 讀到 off 就跳過)", rc == 0 and "關掉" in out and "lumos drift fix" not in out
          and at(lines, "SUITE") >= 0, f"rc={rc} {out[-400:]}")
    hook_txt = hook.read_text(encoding="utf-8")
    check("⑥掛鉤裡有上線標記那一行(lumos 從它第一次出現的提交截範圍起點)", "\n# lumos drift check\n" in hook_txt, "")

    # CI:合併請求與推主線都跑、範圍從算範圍那步拿(Projects/合併前查審查留痕_計劃);回 1 印擋下原因並紅,其他非零照原碼紅
    ci = (Path(GRAPHCTL).resolve().parent.parent / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    cl_at, dr_at = ci.find("code-loop check --strict --diff"), ci.find("drift check --diff")
    steps = re.split(r"\n(?=      - )", ci)
    step = next((s for s in steps if "drift check --diff" in s), "")
    check("⑦CI 有 drift check 那一步,排在 code-loop gate 之後,不看事件都跑、範圍從算範圍那步拿",
          0 <= cl_at < dr_at and "\n        if: " not in step and 'drift check --diff "$BEFORE..$SHA"' in step
          and "BEFORE: ${{ steps.range.outputs.before }}" in step and "SHA: ${{ steps.range.outputs.sha }}" in step, step[:600])
    m = re.search(r"\n        run: \|\n((?:          .*\n?|\s*\n)+)", step)
    body = _tw.dedent(m.group(1)) if m else ""
    # 在一個真的 git 專案裡跑那一步(起點補法要問 git),python 換成假的:記下參數、回指定的碼
    cr = Path(tempfile.mkdtemp(prefix="gctl-ci-drift-repo-"))
    sp.run(["git", "init", "-q", str(cr)], capture_output=True)
    shas = []
    for i in range(3):
        (cr / f"f{i}.txt").write_text(str(i), encoding="utf-8")
        sp.run(["git", "-C", str(cr), "add", "-A"], capture_output=True)
        sp.run(["git", "-C", str(cr), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", f"c{i}", "--no-verify"],
               capture_output=True)
        shas.append(sp.run(["git", "-C", str(cr), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip())
    fb = Path(tempfile.mkdtemp(prefix="gctl-ci-drift-"))
    (fb / "python").write_text("#!/bin/bash\necho \"python $*\" > \"$FAKE_LOG\"\nexit \"$FAKE_RC\"\n", encoding="utf-8")
    _os.chmod(fb / "python", 0o755)

    def ci_run(before, sha, frc="0"):
        (fb / "log").unlink(missing_ok=True)
        e = dict(_os.environ, PATH=f"{fb}:{_os.environ.get('PATH', '')}", FAKE_RC=frc, FAKE_LOG=str(fb / "log"),
                 BEFORE=before, SHA=sha, GITHUB_REF="refs/heads/main")
        e.pop("GIT_DIR", None)
        r = sp.run(["bash", "-e", "-c", body], cwd=str(cr), capture_output=True, text=True, env=e, timeout=30)
        called = (fb / "log").read_text(encoding="utf-8") if (fb / "log").exists() else ""
        return r.returncode, called, r.stdout + r.stderr

    got = {frc: ci_run(shas[0], shas[2], frc)[0] for frc in ("0", "1", "2", "7")}
    check("⑧CI 那步:warn(回 0)不讓 CI 紅、block 擋下(回 1)讓 CI 紅、其他非零照原碼紅",
          bool(body) and got == {"0": 0, "1": 1, "2": 2, "7": 7}, f"{got} {body[:300]}")
    push = "--push-remote origin --pushed-ref refs/heads/main --repo ."
    for label, before, want in (("找得到", shas[0], shas[0]), ("空的", "", "0" * 40), ("40 個 0", "0" * 40, "0" * 40),
                                ("本機找不到", "de" * 20, "de" * 20)):
        _rc, called, out = ci_run(before, shas[2])
        check(f"⑧CI 起點:before {label} → 原樣交(空的換成 40 個 0),帶遠端名與這次推的 ref,起點交給 lumos 算",
              f"drift check --diff {want}..{shas[2]} {push}" in called, called + out[-300:])


def _dr_yaml_tail_ok(text):
    """健檢範本貼進 workflow 能不能被解析的替代斷言(標準庫沒有 YAML 解析器):`run: |` 那段 shell 之後的每一行
    都是空行或縮排後以 # 開頭(YAML 註解)。→ (是否合格, 第一個不合格的行)。"""
    ls = text.split("\n")
    i = next((k for k, x in enumerate(ls) if x.strip() == "run: |"), None)
    if i is None:
        return False, "(找不到 run: |)"
    k = i + 1
    while k < len(ls) and ls[k].startswith("        "):
        k += 1
    for x in ls[k:]:
        if x.strip() and not (x[:1] == " " and x.lstrip().startswith("#")):
            return False, x
    return True, ""


def _dr_ci_call_lines(text):
    """CI 那段 shell 從補 before 那一行到 drift check 那一行(含中間補 origin/HEAD 那段),去掉 python 直譯器名與
    CI 那邊接的 `|| {`——ci.yml 與健檢範本比對逐字相同用。"""
    ls = [x.strip() for x in text.split("\n")]
    i = next((k for k, x in enumerate(ls) if x.startswith('[ -n "$BEFORE" ]')), None)
    j = next((k for k, x in enumerate(ls) if "scripts/lumos drift check" in x), None)
    if i is None or j is None or j < i:
        return ""
    dr = ls[j][ls[j].find("scripts/lumos"):].split(" || {")[0]
    return "\n".join([*ls[i:j], dr])


def t_doctor_drift_ci_template_start_fallback():
    """doctor 給消費專案貼的 CI 步驟(已接線、CI 沒呼叫 drift check 時唸):before 原樣交(空的換成 40 個 0),
    帶 --push-remote origin --pushed-ref "$GITHUB_REF",起點由 lumos 算;回傳碼照原樣(0 綠、1 紅、其他非零也紅)。
    呼叫那兩行跟工具鏈自己的 ci.yml 逐字相同(python 與 python3 之別除外),並在一個真的 git 專案裡跑一次。
    說明(含 Python 3.14 那句)寫成縮排對齊步驟的 YAML 註解,整段貼進 workflow 的 steps 底下能被解析(代碼審 r2 外家否決席 F1)。
    各種推送形狀的起點對不對在 t_ci_drift_start_shapes(真的 lumos)。

    翻紅釘:範本改回 shell 補起點、或不帶推送參數 → ②③紅;說明改回不帶 # 的文字 → ⑤紅。
    """
    print("t_doctor_drift_ci_template_start_fallback")
    import subprocess as sp, os as _os, textwrap as _tw
    m = _load_lumos_inproc()
    root = _dr_repo()
    _nh_file(root, ".github/workflows/ci.yml", "name: CI\non: push\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps:\n"
             "      - run: echo hi\n")
    lines = m._drift_gate_doctor_lines(root)
    hint = next((l for l in lines if "沒呼叫 `lumos drift check`" in l), "")
    check("①前置:已接線、CI 沒呼叫 drift check → doctor 唸並給要貼的步驟", bool(hint), str(lines))
    body_lines, grab = [], False
    for ln in hint.split("\n"):
        if ln.strip() == "run: |":
            grab = True
            continue
        if grab:
            if not ln.startswith("        "):
                break
            body_lines.append(ln)
    body = _tw.dedent("\n".join(body_lines)) + "\n"

    call = _dr_ci_call_lines
    ci = (Path(GRAPHCTL).resolve().parent.parent / ".github" / "workflows" / "ci.yml")
    if ci.is_file():
        import re as _re
        step = next((x for x in _re.split(r"\n(?=      - )", ci.read_text(encoding="utf-8")) if "drift check --diff" in x), "")
        mm = _re.search(r"\n        run: \|\n((?:          .*\n?|\s*\n)+)", step)
        ci_body = _tw.dedent(mm.group(1)) if mm else ""
        check("②範本的呼叫跟工具鏈 ci.yml 那步逐字相同(直譯器名除外),都帶推送參數、補 origin/HEAD、沒有 shell 補起點",
              bool(call(body)) and call(body) == call(ci_body) and '--push-remote origin --pushed-ref "$GITHUB_REF"' in call(body)
              and 'git symbolic-ref refs/remotes/origin/HEAD "refs/remotes/origin/$DEFAULT_BRANCH"' in call(body)
              and "SHA^1" not in body and "SHA^1" not in ci_body, call(body) + "\n----\n" + call(ci_body))
        check("②兩邊都從 Actions 帶預設分支進來", "DEFAULT_BRANCH: ${{ github.event.repository.default_branch }}" in step
              and "DEFAULT_BRANCH: ${{ github.event.repository.default_branch }}" in hint, step[:400])
    cr = Path(tempfile.mkdtemp(prefix="gctl-drift-tpl-repo-"))
    sp.run(["git", "init", "-q", str(cr)], capture_output=True)
    shas = []
    for i in range(2):
        (cr / f"f{i}.txt").write_text(str(i), encoding="utf-8")
        sp.run(["git", "-C", str(cr), "add", "-A"], capture_output=True)
        sp.run(["git", "-C", str(cr), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", f"c{i}", "--no-verify"],
               capture_output=True)
        shas.append(sp.run(["git", "-C", str(cr), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip())
    fb = Path(tempfile.mkdtemp(prefix="gctl-drift-tpl-"))
    (fb / "python3").write_text("#!/bin/bash\necho \"python3 $*\" > \"$FAKE_LOG\"\nexit \"$FAKE_RC\"\n", encoding="utf-8")
    _os.chmod(fb / "python3", 0o755)

    def run_step(before, sha, frc="0"):
        (fb / "log").unlink(missing_ok=True)
        e = dict(_os.environ, PATH=f"{fb}:{_os.environ.get('PATH', '')}", FAKE_RC=frc, FAKE_LOG=str(fb / "log"),
                 BEFORE=before, SHA=sha, GITHUB_REF="refs/heads/feat")
        e.pop("GIT_DIR", None)
        r = sp.run(["bash", "-e", "-c", body], cwd=str(cr), capture_output=True, text=True, env=e, timeout=30)
        called = (fb / "log").read_text(encoding="utf-8") if (fb / "log").exists() else ""
        return r.returncode, called, r.stdout + r.stderr

    ok = True
    detail = []
    for before, want in (("", "0" * 40), ("0" * 40, "0" * 40), ("de" * 20, "de" * 20), (shas[0], shas[0])):
        _rc, called, _out = run_step(before, shas[1])
        good = f"drift check --diff {want}..{shas[1]} --push-remote origin --pushed-ref refs/heads/feat --repo ." in called
        ok = ok and good
        detail.append(f"{before[:6] or '空'}→{called.strip()[:120]} {good}")
    check("③範本真的跑:before 原樣交(空的換成 40 個 0),帶遠端名 origin 與這次推的 ref", ok, "\n".join(detail))
    got = {frc: run_step(shas[0], shas[1], frc)[0] for frc in ("0", "1", "2")}
    check("④回傳碼照原樣:0 綠、1 紅、其他非零也紅,說明裡照實寫", got == {"0": 0, "1": 1, "2": 2}
          and "1 是 block 模式擋下" in hint and "其他非零" in hint, str(got))
    old_tail = ("\n    - name: x\n      run: |\n        echo x\n"
                "  (checkout 要設 fetch-depth: 0。回傳碼照原樣讓這步紅綠:0 是沒有要處理或 warn 模式只印;1 是 block 模式擋下;"
                + m._CI_PY314_NOTE)
    check("⑤前置:舊範本那種不帶 # 的說明文字,這條斷言會判不合格", not _dr_yaml_tail_ok(old_tail)[0], old_tail)
    good, bad = _dr_yaml_tail_ok(hint)
    check("⑤範本步驟之後每一行都是空行或縮排後的 # 註解(貼進 workflow 是合法 YAML),含 Python 3.14 那句",
          good and "3.14" in hint[hint.find("run: |"):], bad)


def _dr_push_repo(branch="main", remote="origin", guards=("G",)):
    """推送起點測試的現場:block 模式的漂移專案 + 一個裸遠端;每篇守衛紀錄 pending,M0 推上去並設 upstream。
    回 (root, bare, g)。遠端的 HEAD 不設(actions/checkout 也不設),要的測試自己設。"""
    import subprocess as sp
    root = _dr_repo(cfg={"drift_check": {"gate": "block"}})
    g = lambda *a: _nh_git(root, *a)
    g("branch", "-M", branch)
    bare = Path(tempfile.mkdtemp(prefix="gctl-dr-remote-")) / "r.git"
    sp.run(["git", "init", "-q", "--bare", str(bare)], capture_output=True)
    g("remote", "add", remote, str(bare))
    for n in guards:
        (root / _DR_VAULT / "Verification" / f"{n}.md").write_text(_dr_guard_text("pending", claim=f"{n} 這條合約"),
                                                                   encoding="utf-8")
    _nh_commit(root, "M0")
    g("push", "-q", "--no-verify", "-u", remote, branch)
    return root, bare, g


def _dr_hook_start(root, stdin, args):
    """跑推送前掛鉤(drift 轉給真的 lumos)→ (rc, drift check 那次呼叫的參數, lumos 印的起點說明, 輸出)。"""
    rc, lines, out = _dr_hook_run(root, stdin, args)
    dl = next((ln for ln in lines if ln.startswith("drift check")), "")
    ex = next((ln for ln in out.splitlines() if ln.startswith("存量漂移檢查:起點——")), "")
    return rc, dl, ex, out


def t_prepush_drift_range_ref_shapes():
    """[S18] 推送前掛鉤把 遠端舊值..本地頂端 原樣交給 drift check,連同遠端名與遠端 ref 名;起點由 lumos 的 _push_range_start 算
    (推送閘接漂移檢查代碼審 r2:原本掛鉤自己用 bash 算一份,跟 CI、工具端成三份)。功能分支合過主線、重定基底後 force push、
    新分支首推、主分支沒設 upstream,都不把主線上別人的轉正算成這次的;自己分支(或 tag)裡的轉正照擋;一般增量推送用遠端舊值;
    推主線本身時主線候選都是被推的那條、跳過,用遠端舊值,舊值..頂端裡的轉正照擋;主線找不到講一聲、從空樹算。

    每一種先證明現場成立:同一段原樣範圍直接交給 lumos(不帶推送參數)會擋(rc1),才看掛鉤放行。

    翻紅釘:分岔那種情況改用遠端舊值 → ②③紅;增量推送也改用分岔點 → ④紅;
    掛鉤不帶 --push-remote/--pushed-ref → ②③⑤⑥紅(退回共用起點判法)。
    """
    print("t_prepush_drift_range_ref_shapes")
    _need_src("scripts/hooks/pre-push")
    z = "0" * 40
    root, bare, g = _dr_push_repo(guards=("G", "G2", "G3", "G4"))
    m0 = _na_head(root)
    g("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
    g("checkout", "-q", "-b", "inc")
    _dr_settle(root, "G4")
    _nh_commit(root, "inc: 上次已經推過的轉正(當時 warn 或單次略過)")
    i1 = _na_head(root)
    _nh_file(root, "notes/i.txt", "i\n")
    _nh_commit(root, "inc: 這次新加的無關改動")
    i2 = _na_head(root)
    g("checkout", "-q", "main")
    g("checkout", "-q", "-b", "feat")
    _nh_file(root, "notes/a.txt", "a\n")
    _nh_commit(root, "feat: 無關的改動")
    f1 = _na_head(root)
    g("push", "-q", "--no-verify", "origin", "feat")
    g("checkout", "-q", "main")
    _dr_settle(root, "G")
    _nh_commit(root, "M1:別人在主線上舊版 settle,預告句留著")
    m1 = _na_head(root)
    g("push", "-q", "--no-verify", "origin", "main")
    g("checkout", "-q", "feat")
    g("merge", "-q", "--no-edit", "--no-verify", "main")
    f2 = _na_head(root)
    g("checkout", "-q", "-b", "feat_rb", f1)
    g("rebase", "-q", "main")
    f1r = _na_head(root)
    g("checkout", "-q", "-b", "newb", "main")
    _nh_file(root, "notes/b.txt", "b\n")
    _nh_commit(root, "newb: 無關的改動")
    nb = _na_head(root)
    g("checkout", "-q", "-b", "own", "main")
    _dr_settle(root, "G2")
    _nh_commit(root, "own: 自己轉正,預告句留著")
    own = _na_head(root)
    g("tag", "v-own", own)
    g("checkout", "-q", "main")
    _dr_settle(root, "G3")
    _nh_commit(root, "M2:主線本身要推的轉正,預告句留著(還沒推)")
    m2 = _na_head(root)
    _dr_hook_fakes(root)

    def direct(rng):
        return _dr(root, "check", "--diff", rng)[0]

    def hook(stdin, args=("origin", str(bare))):
        return _dr_hook_start(root, stdin, args)

    check("①前置:主線上別人那次轉正是真的發現(M0..M1 直接交給 lumos 會擋)", direct(f"{m0}..{m1}") == 1, "")
    check("②前置:合過主線,原樣的 遠端舊值..本地新值 直接交給 lumos 會擋", direct(f"{f1}..{f2}") == 1, "")
    rc, dl, ex, out = hook(f"refs/heads/feat {f2} refs/heads/feat {f1}\n")
    check("②掛鉤原樣交 遠端舊值..本地頂端,帶遠端名與遠端 ref 名",
          f"--diff {f1}..{f2} --push-remote origin --pushed-ref refs/heads/feat" in dl, dl)
    check("②合過主線再推:lumos 從分岔點(主線頂端)算,不擋", rc == 0 and m1[:12] in ex and "分岔" in ex,
          f"rc={rc} {ex} {out[-500:]}")
    check("③前置:重定基底,原樣範圍直接交給 lumos 會擋", direct(f"{f1}..{f1r}") == 1, "")
    rc, dl, ex, out = hook(f"refs/heads/feat {f1r} refs/heads/feat {f1}\n")
    check("③重定基底後 force push:從分岔點算,不擋", rc == 0 and m1[:12] in ex, f"rc={rc} {ex} {out[-500:]}")
    rc, dl, ex, out = hook(f"refs/heads/feat {f1} refs/heads/feat {m0}\n")
    check("④一般增量推送(每個合併基底都是遠端舊值的祖先):照用遠端舊值", rc == 0 and "一般增量" in ex and m0[:12] in ex,
          f"rc={rc} {ex}")
    check("④前置:增量推送的分岔點(M0)到頂端之間有上次已推的轉正(直接交給 lumos 會擋)", direct(f"{m0}..{i2}") == 1, "")
    rc, dl, ex, out = hook(f"refs/heads/inc {i2} refs/heads/inc {i1}\n")
    check("④一般增量推送只看這次新加的:從遠端舊值算,不把上次已推的再算一次", rc == 0 and "一般增量" in ex and i1[:12] in ex,
          f"rc={rc} {ex} {out[-400:]}")
    rc, dl, ex, out = hook(f"refs/heads/own {own} refs/heads/own {m1}\n")
    check("④一般增量推送裡自己的轉正照擋", rc == 1 and "一般增量" in ex and m1[:12] in ex, f"rc={rc} {ex} {out[-400:]}")
    rc, dl, ex, out = hook(f"refs/heads/newb {nb} refs/heads/newb {z}\n")
    check("⑤新分支首推(全 0):從分岔點算,不擋", rc == 0 and "新分支首推" in ex and m1[:12] in ex, f"rc={rc} {ex} {out[-500:]}")
    rc, dl, ex, out = hook(f"refs/heads/own {own} refs/heads/own {z}\n")
    check("⑤反面:新分支自己帶進來的轉正照擋(不是一律放行)", rc == 1 and m1[:12] in ex, f"rc={rc} {ex} {out[-500:]}")
    rc, dl, ex, out = hook(f"refs/tags/v-own {own} refs/tags/v-own {z}\n")
    check("⑤tag 也查:tag 指到的提交帶進來的轉正照擋(tag 不跳過任何主線候選)",
          rc == 1 and "--pushed-ref refs/tags/v-own" in dl and m1[:12] in ex, f"rc={rc} {ex} {out[-500:]}")
    check("⑤b前置:主線本身這次要推的範圍有轉正(M1..M2 直接交給 lumos 會擋)", direct(f"{m1}..{m2}") == 1, "")
    rc, dl, ex, out = hook(f"refs/heads/main {m2} refs/heads/main {m1}\n")
    check("⑤b推主線本身(main@{upstream} 還是舊值):主線候選都是被推的那條、跳過,用遠端舊值,轉正照擋",
          rc == 1 and "找不到主線" in ex and m1[:12] in ex, f"rc={rc} {ex} {out[-500:]}")
    g("branch", "--unset-upstream", "main")
    check("⑥前置:沒設 upstream 時,新分支的原樣範圍直接交給 lumos 會擋(它退回從空樹算)", direct(f"{z}..{nb}") == 1, "")
    g("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
    rc, dl, ex, out = hook(f"refs/heads/newb {nb} refs/heads/newb {z}\n")
    check("⑥沒設 upstream:用這次推送的遠端的預設分支(origin/HEAD),不擋", rc == 0 and "origin/HEAD" in ex and m1[:12] in ex,
          f"rc={rc} {ex} {out[-500:]}")
    g("symbolic-ref", "-d", "refs/remotes/origin/HEAD")
    rc, dl, ex, out = hook(f"refs/heads/newb {nb} refs/heads/newb {z}\n")
    check("⑥遠端也沒有 HEAD:改用 origin/main,不擋", rc == 0 and "origin/main" in ex and m1[:12] in ex,
          f"rc={rc} {ex} {out[-500:]}")
    rc, dl, ex, out = hook(f"refs/heads/newb {nb} refs/heads/newb {z}\n", args=())
    check("⑦主線都找不到(沒給遠端名、main 沒 upstream):印一行說明,從空樹算", "找不到主線" in ex and "空樹" in ex
          and f"--diff {z}..{nb}" in dl, f"rc={rc} {dl} {ex} {out[-500:]}")


def t_prepush_drift_start_mainline_shapes():
    """推送起點找主線的形狀(推送閘接漂移檢查代碼審 r2 正確性席 F2、F3,邊界席 F1;r3 正確性席 F1、F2):
    ①git-flow:遠端 HEAD 指 develop、本地 main 的 upstream 過期,功能分支合過 develop 再推 → 從 develop 算,不擋;
    ②主線叫 trunk、本地留著過期的 master upstream → 從 trunk 算,不擋;
    ③交叉合併(兩個合併基底)兩種提交先後都不擋——要每一個基底都是遠端舊值的祖先才用舊值;
    ④fork:本地 main 追正本(upstream/main)、推到自己的 fork(origin),同步 fork 的 main → 正本的 main 不是「被推的那條」,
      頂端已在它上面、沒有新東西;
    ⑤fork:fork 的遠端 HEAD 指到沒同步的 main,新功能分支從正本最新開、首推到 fork → 取最近的分岔點(正本的 main),不擋。
    主線不再照順序取第一個找得到的候選,所有候選一起算分岔點、取離頂端最近的。
    每一種先證明原樣範圍(或過期主線算出的範圍)直接交給 lumos 會擋。

    翻紅釘:改回照順序取第一個候選 → ⑤紅;跳過只比分支短名(不比遠端)→ ④紅;合併基底只看 git 挑的第一個 → ③紅。
    """
    print("t_prepush_drift_start_mainline_shapes")
    _need_src("scripts/hooks/pre-push")
    z = "0" * 40
    # ① git-flow
    root, bare, g = _dr_push_repo()
    m0 = _na_head(root)
    g("checkout", "-q", "-b", "develop")
    g("push", "-q", "--no-verify", "-u", "origin", "develop")
    g("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/develop")
    g("checkout", "-q", "-b", "feat")
    _nh_file(root, "notes/a.txt", "a\n")
    _nh_commit(root, "feat 無關")
    f1 = _na_head(root)
    g("push", "-q", "--no-verify", "origin", "feat")
    g("checkout", "-q", "develop")
    _dr_settle(root, "G")
    _nh_commit(root, "D1 別人在 develop 轉正")
    d1 = _na_head(root)
    g("push", "-q", "--no-verify", "origin", "develop")
    g("checkout", "-q", "feat")
    g("merge", "-q", "--no-edit", "--no-verify", "develop")
    f2 = _na_head(root)
    _dr_hook_fakes(root)
    stale = _nh_git(root, "rev-parse", "main@{upstream}").stdout.strip()
    check("①前置:本地 main 的 upstream 過期(停在 M0),原樣範圍 F1..F2 直接交給 lumos 會擋",
          stale == m0 and _dr(root, "check", "--diff", f"{f1}..{f2}")[0] == 1, stale)
    rc, _dl, ex, out = _dr_hook_start(root, f"refs/heads/feat {f2} refs/heads/feat {f1}\n", ("origin", str(bare)))
    check("①git-flow:用遠端宣告的預設分支(develop),從 D1 算,不擋", rc == 0 and "origin/HEAD" in ex and d1[:12] in ex,
          f"rc={rc} {ex} {out[-500:]}")
    # ② trunk + 過期的 master upstream(遠端叫 fork)
    root, bare, g = _dr_push_repo(branch="master", remote="fork")
    m0 = _na_head(root)
    g("checkout", "-q", "-b", "trunk")
    _dr_settle(root, "G")
    _nh_commit(root, "T1 別人在 trunk 轉正")
    t1 = _na_head(root)
    g("push", "-q", "--no-verify", "fork", "trunk")
    g("symbolic-ref", "refs/remotes/fork/HEAD", "refs/remotes/fork/trunk")
    g("checkout", "-q", "-b", "feat2")
    _nh_file(root, "notes/b.txt", "b\n")
    _nh_commit(root, "feat2 無關")
    n = _na_head(root)
    g("checkout", "-q", "master")
    _dr_hook_fakes(root)
    stale = _nh_git(root, "rev-parse", "master@{upstream}").stdout.strip()
    check("②前置:master 的 upstream 過期(停在 M0),從它算的範圍直接交給 lumos 會擋",
          stale == m0 and _dr(root, "check", "--diff", f"{m0}..{n}")[0] == 1, stale)
    rc, _dl, ex, out = _dr_hook_start(root, f"refs/heads/feat2 {n} refs/heads/feat2 {z}\n", ("fork", str(bare)))
    check("②主線叫 trunk:用遠端 HEAD(fork/trunk),從 T1 算,不擋", rc == 0 and "fork/HEAD" in ex and t1[:12] in ex,
          f"rc={rc} {ex} {out[-500:]}")
    # ③ 交叉合併
    for order in ("主線先合", "分支先合"):
        root, bare, g = _dr_push_repo()
        g("checkout", "-q", "-b", "feat")
        _nh_file(root, "notes/a.txt", "a\n")
        _nh_commit(root, "feat 無關")
        f1 = _na_head(root)
        g("push", "-q", "--no-verify", "origin", "feat")
        g("checkout", "-q", "main")
        _dr_settle(root, "G")
        _nh_commit(root, "M1 別人轉正")
        m1 = _na_head(root)
        # 主線把 feat(F1)合進去、feat 把 M1 合進來——兩邊互合,F1 與 M1 都是合併基底;先後兩種都跑
        merges = [("main", f1), ("feat", m1)] if order == "主線先合" else [("feat", m1), ("main", f1)]
        for br, other in merges:
            g("checkout", "-q", br)
            g("merge", "-q", "--no-ff", "--no-edit", "--no-verify", other)
        g("checkout", "-q", "main")
        g("push", "-q", "--no-verify", "origin", "main")
        g("checkout", "-q", "feat")
        f2 = _na_head(root)
        bases = _nh_git(root, "merge-base", "--all", f2, "origin/main").stdout.split()
        _dr_hook_fakes(root)
        check(f"③前置({order}):兩個合併基底(F1 與 M1),原樣範圍直接交給 lumos 會擋",
              sorted(bases) == sorted([f1, m1]) and _dr(root, "check", "--diff", f"{f1}..{f2}")[0] == 1, str(bases))
        rc, _dl, ex, out = _dr_hook_start(root, f"refs/heads/feat {f2} refs/heads/feat {f1}\n", ("origin", str(bare)))
        check(f"③交叉合併({order}):從不是遠端舊值祖先的那個基底(M1)算,不擋", rc == 0 and m1[:12] in ex,
              f"rc={rc} {ex} {out[-500:]}")
    # ④⑤ fork:origin 是自己的 fork(main 停在 M0),upstream 是正本;本地 main 追正本
    import subprocess as sp
    root, bare, g = _dr_push_repo()
    m0 = _na_head(root)
    canon = Path(tempfile.mkdtemp(prefix="gctl-dr-canon-")) / "c.git"
    sp.run(["git", "init", "-q", "--bare", str(canon)], capture_output=True)
    g("remote", "add", "upstream", str(canon))
    g("push", "-q", "--no-verify", "-u", "upstream", "main")
    g("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
    _dr_settle(root, "G")
    _nh_commit(root, "U1 別人在正本上轉正")
    u1 = _na_head(root)
    g("push", "-q", "--no-verify", "upstream", "main")
    g("checkout", "-q", "-b", "feat")
    _nh_file(root, "notes/f.txt", "f\n")
    _nh_commit(root, "feat 無關")
    fe = _na_head(root)
    g("checkout", "-q", "main")
    _dr_hook_fakes(root)
    check("④前置:fork 的 main 停在 M0、本地 main 追正本(U1),原樣範圍 M0..U1 直接交給 lumos 會擋",
          _nh_git(root, "rev-parse", "main@{upstream}").stdout.strip() == u1 and _dr(root, "check", "--diff", f"{m0}..{u1}")[0] == 1, "")
    rc, _dl, ex, out = _dr_hook_start(root, f"refs/heads/main {u1} refs/heads/main {m0}\n", ("origin", str(bare)))
    check("④同步 fork 的 main(git push origin main):正本的 main 不是被推的那條,頂端已在它上面——沒有新東西,不擋",
          rc == 0 and "沒有新東西" in ex, f"rc={rc} {ex} {out[-500:]}")
    check("⑤前置:從 fork 的遠端 HEAD(M0)算的範圍 M0..F 直接交給 lumos 會擋", _dr(root, "check", "--diff", f"{m0}..{fe}")[0] == 1, "")
    rc, _dl, ex, out = _dr_hook_start(root, f"refs/heads/feat {fe} refs/heads/feat {'0' * 40}\n", ("origin", str(bare)))
    check("⑤新功能分支首推到 fork:取最近的分岔點(正本的 U1),不擋", rc == 0 and u1[:12] in ex, f"rc={rc} {ex} {out[-500:]}")


# 推送閘接漂移檢查代碼審 r2 以前,CI 與健檢範本在 shell 裡補起點的寫法(只留著給測試證明現場:同一個輸入舊寫法會算錯)
_DR_OLD_CI_FALLBACK = (
    'if [ -z "$BEFORE" ] || [ "$BEFORE" = 0000000000000000000000000000000000000000 ] || ! git cat-file -e "$BEFORE^{commit}" 2>/dev/null; then\n'
    '  BEFORE="$(git rev-parse -q --verify "$SHA^1^{commit}" 2>/dev/null || git hash-object -t tree /dev/null)"\n'
    'fi\n'
    'python3 scripts/lumos drift check --diff "$BEFORE..$SHA" --repo .\n')


def _dr_ci_bodies():
    """工具鏈 ci.yml 的 drift check 那步、健檢給消費專案的範本,兩段 run 的內容 → [(名稱, shell)]。"""
    import re, textwrap as _tw
    out = []
    ci = Path(GRAPHCTL).resolve().parent.parent / ".github" / "workflows" / "ci.yml"
    if ci.is_file():
        step = next((x for x in re.split(r"\n(?=      - )", ci.read_text(encoding="utf-8")) if "drift check --diff" in x), "")
        mm = re.search(r"\n        run: \|\n((?:          .*\n?|\s*\n)+)", step)
        out.append(("ci.yml", _tw.dedent(mm.group(1)) if mm else ""))
    tpl, grab = [], False
    for ln in _load_lumos_inproc()._DRIFT_CI_STEP.split("\n"):
        if ln.strip() == "run: |":
            grab = True
            continue
        if grab:
            if not ln.startswith("        "):
                break
            tpl.append(ln)
    out.append(("範本", _tw.dedent("\n".join(tpl)) + "\n"))
    return out


def _dr_ci_run(root, body, before, sha, ref, default_branch="main"):
    """在 root 裡真的跑一段 CI shell:python/python3 換成轉給真 lumos 的殼 → (rc, 輸出)。
    default_branch 是 Actions 給的 github.event.repository.default_branch(DEFAULT_BRANCH)。"""
    import subprocess as sp, os as _os
    fb = Path(tempfile.mkdtemp(prefix="gctl-dr-ci-py-"))
    for nm in ("python", "python3"):
        (fb / nm).write_text(f"#!/bin/bash\nshift\nexec {sys.executable} {Path(GRAPHCTL).resolve()} \"$@\"\n", encoding="utf-8")
        _os.chmod(fb / nm, 0o755)
    e = dict(_os.environ, PATH=f"{fb}:{_os.environ.get('PATH', '')}", BEFORE=before, SHA=sha, GITHUB_REF=ref,
             DEFAULT_BRANCH=default_branch)
    for k in ("GIT_DIR", "LUMOS_SKIP_DRIFT_CHECK"):
        e.pop(k, None)
    r = sp.run(["bash", "-e", "-c", body], cwd=str(root), capture_output=True, text=True, env=e, timeout=180)
    return r.returncode, r.stdout + r.stderr


def _dr_actions_checkout(bare, branch):
    """照 actions/checkout(fetch-depth: 0)的指令序列造 CI 工作目錄:git init、remote add、帶明確 refspec 的 fetch、
    checkout -B。★不建 refs/remotes/origin/HEAD★(actions/checkout #2219);較新的 git 若自己補了就刪掉,還原 Actions 的樣子。"""
    import subprocess as sp
    wd = Path(tempfile.mkdtemp(prefix="gctl-dr-actions-"))

    def g(*a):
        return sp.run(["git", "-C", str(wd), *a], capture_output=True, text=True)
    g("init", "-q")
    for k, v in (("user.email", "t@t.t"), ("user.name", "t"), ("commit.gpgsign", "false")):
        g("config", k, v)
    g("remote", "add", "origin", str(bare))
    g("fetch", "-q", "origin", "+refs/heads/*:refs/remotes/origin/*", "+refs/tags/*:refs/tags/*")
    g("checkout", "-q", "--force", "-B", branch, f"refs/remotes/origin/{branch}")
    g("symbolic-ref", "-d", "refs/remotes/origin/HEAD")
    return wd, g


def t_ci_drift_default_branch_shapes():
    """CI 裡沒有 origin/HEAD(actions/checkout 不建)、預設分支不叫 main/master 時(推送閘接漂移檢查代碼審 r3 外家否決席 F1、
    正確性席 F3):ci.yml 那步與健檢範本照 Actions 給的預設分支(DEFAULT_BRANCH)補上 origin/HEAD 再交給 lumos——
    ①git-flow(預設分支 develop):功能分支合過 develop 再推、新分支首推,都不把 develop 上別人的轉正算進來;
    ②預設分支叫 trunk、沒有 main/master:新分支首推不從空樹算。
    工作目錄照 actions/checkout 的指令序列造,測試不自己補 origin/HEAD;每一種先證明不補(DEFAULT_BRANCH 空的)會擋。

    翻紅釘:拿掉 ci.yml/範本裡補 origin/HEAD 那段 → ①②紅。
    """
    print("t_ci_drift_default_branch_shapes")
    import subprocess as sp
    _need_src(".github/workflows/ci.yml")
    z = "0" * 40
    bodies = _dr_ci_bodies()
    # ① git-flow
    root, bare, g = _dr_push_repo()
    sp.run(["git", "--git-dir", str(bare), "symbolic-ref", "HEAD", "refs/heads/develop"], capture_output=True)
    g("checkout", "-q", "-b", "develop")
    g("push", "-q", "--no-verify", "-u", "origin", "develop")
    g("checkout", "-q", "-b", "feat")
    _nh_file(root, "notes/a.txt", "a\n")
    _nh_commit(root, "feat 無關")
    f1 = _na_head(root)
    g("push", "-q", "--no-verify", "origin", "feat")
    g("checkout", "-q", "develop")
    _dr_settle(root, "G")
    _nh_commit(root, "D1 別人在 develop 轉正")
    d1 = _na_head(root)
    g("push", "-q", "--no-verify", "origin", "develop")
    g("checkout", "-q", "feat")
    g("merge", "-q", "--no-edit", "--no-verify", "develop")
    f2 = _na_head(root)
    g("push", "-q", "--no-verify", "origin", "feat")
    g("checkout", "-q", "-b", "nb", "develop")
    _nh_file(root, "notes/n.txt", "n\n")
    _nh_commit(root, "nb 無關")
    nb = _na_head(root)
    g("push", "-q", "--no-verify", "origin", "nb")
    for name, body in bodies:
        for label, br, before, sha in (("合過 develop 再推", "feat", f1, f2), ("新分支首推", "nb", z, nb)):
            wd, wg = _dr_actions_checkout(bare, br)
            has_head = wg("rev-parse", "-q", "--verify", "refs/remotes/origin/HEAD").returncode == 0
            rc0, out0 = _dr_ci_run(wd, body, before, sha, f"refs/heads/{br}", default_branch="")
            check(f"①前置({name},{label}):Actions 樣子的工作目錄沒有 origin/HEAD,不補就把 develop 上別人的轉正算進來(擋)",
                  not has_head and rc0 == 1, f"head={has_head} rc={rc0} {out0[-300:]}")
            wd, wg = _dr_actions_checkout(bare, br)
            rc, out = _dr_ci_run(wd, body, before, sha, f"refs/heads/{br}", default_branch="develop")
            check(f"①{name}:git-flow {label},照預設分支補上 origin/HEAD,從 D1 算,不擋",
                  rc == 0 and d1[:12] in out, f"rc={rc} {out[-400:]}")
    # ② trunk
    root, bare, g = _dr_push_repo(branch="trunk")
    sp.run(["git", "--git-dir", str(bare), "symbolic-ref", "HEAD", "refs/heads/trunk"], capture_output=True)
    _dr_settle(root, "G")
    _nh_commit(root, "T1 別人在 trunk 轉正")
    t1 = _na_head(root)
    g("push", "-q", "--no-verify", "origin", "trunk")
    g("checkout", "-q", "-b", "nb")
    _nh_file(root, "notes/n.txt", "n\n")
    _nh_commit(root, "nb 無關")
    nb = _na_head(root)
    g("push", "-q", "--no-verify", "origin", "nb")
    for name, body in bodies:
        wd, wg = _dr_actions_checkout(bare, "nb")
        rc0, out0 = _dr_ci_run(wd, body, z, nb, "refs/heads/nb", default_branch="")
        check(f"②前置({name}):沒有 origin/HEAD、沒有 main/master,不補就從空樹算、把 trunk 上別人的轉正算進來(擋)",
              rc0 == 1 and "空樹" in out0, f"rc={rc0} {out0[-300:]}")
        wd, wg = _dr_actions_checkout(bare, "nb")
        rc, out = _dr_ci_run(wd, body, z, nb, "refs/heads/nb", default_branch="trunk")
        check(f"②{name}:預設分支叫 trunk,補上 origin/HEAD 後從 T1 算,不擋", rc == 0 and t1[:12] in out, f"rc={rc} {out[-400:]}")


def t_drift_check_push_start_edges():
    """推送起點的兩個邊(推送閘接漂移檢查代碼審 r3):
    ①--push-remote 與 --pushed-ref 只給一個 → 回 2 並說明(外家 finder F1:只給遠端名時不知道推的是哪條,
      推主線本身會被判成「頂端已在主線」整步跳過);
    ②舊值或主線候選的 git 查詢本身失敗(逾時、跑不起來)→ 照「判不了」處理:block 擋、warn 印,不退成「只查最後一個提交」
      (併發回滾席 F1)。先證明注入的失敗真的打到那一次查詢,而且範圍裡較早的提交有要處理的轉正。

    翻紅釘:只給一個也放行 → ①紅;查詢失敗當成找不到(退回父提交)→ ②紅。
    """
    print("t_drift_check_push_start_edges")
    import contextlib, io, json as _j
    m = _load_lumos_inproc()
    root, _bare, g = _dr_push_repo(guards=("G",))
    head = _na_head(root)
    for extra in (("--push-remote", "origin"), ("--pushed-ref", "refs/heads/main")):
        rc, out = _dr(root, "check", "--diff", f"{head}..{head}", *extra)
        check(f"①只給 {extra[0]} → 回 2,說明兩個要一起給", rc == 2 and "要一起給" in out, f"rc={rc} {out[-300:]}")
    # ② 沒有可用主線(推主線本身,候選都是被推的那條),舊值在本機;轉正在舊值之後的第一個提交、頂端無關
    g("checkout", "-q", "main")
    c2 = _na_head(root)
    _dr_settle(root, "G")
    _nh_commit(root, "c3 轉正,預告句留著")
    c3 = _na_head(root)
    _nh_file(root, "notes/c4.txt", "c4\n")
    _nh_commit(root, "c4 無關")
    c4 = _na_head(root)
    orig = m._lens_git
    fail_on = {"rev": ""}

    def fake(repo_root, *args, **kw):
        if fail_on["rev"] and args[:1] == ("rev-parse",) and any(a == fail_on["rev"] for a in args):
            return None
        return orig(repo_root, *args, **kw)

    def run_check(rev):
        fail_on["rev"] = rev
        err = io.StringIO()
        m._lens_git = fake
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                rc = m.cmd_drift_check(repo=str(root), diff_range=f"{c2}..{c4}", push_remote="origin", pushed_ref="refs/heads/main")
        finally:
            m._lens_git = orig
            fail_on["rev"] = ""
        return rc, err.getvalue()

    check("②前置:c3 的轉正在範圍裡(c2..c4 會擋),只看最後一個提交(c3..c4)就漏掉",
          _dr(root, "check", "--diff", f"{c2}..{c4}")[0] == 1 and _dr(root, "check", "--diff", f"{c3}..{c4}")[0] == 0, "")
    fail_on["rev"] = f"{c2}^{{commit}}"
    hit = fake(root, "rev-parse", "--verify", "-q", f"{c2}^{{commit}}")
    fail_on["rev"] = ""
    real = fake(root, "rev-parse", "--verify", "-q", f"{c2}^{{commit}}")
    check("②前置:注入的失敗打到查舊值那一次(回 None=逾時或跑不起來),不注入時查得到",
          hit is None and real is not None and real.stdout.strip() == c2, str(hit))
    rc, err = run_check(f"{c2}^{{commit}}")
    check("②查舊值時 git 逾時 → 判不了、block 擋(不退成只查最後一個提交)", rc == 1 and "判不了" in err and "起點算不出來" in err,
          f"rc={rc} {err[-400:]}")
    rc, err = run_check("refs/remotes/origin/HEAD^{commit}")
    check("②查主線候選時 git 逾時 → 判不了、block 擋", rc == 1 and "判不了" in err and "主線候選" in err, f"rc={rc} {err[-400:]}")
    (root / ".lumos" / "config.json").write_text(_j.dumps({"drift_check": {"gate": "warn"}}), encoding="utf-8")
    _nh_commit(root, "warn")
    c5 = _na_head(root)
    fail_on["rev"] = f"{c2}^{{commit}}"
    err = io.StringIO()
    m._lens_git = fake
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            rc = m.cmd_drift_check(repo=str(root), diff_range=f"{c2}..{c5}", push_remote="origin", pushed_ref="refs/heads/main")
    finally:
        m._lens_git = orig
        fail_on["rev"] = ""
    check("②warn 模式:判不了照印、不擋", rc == 0 and "判不了" in err.getvalue(), f"rc={rc} {err.getvalue()[-300:]}")
