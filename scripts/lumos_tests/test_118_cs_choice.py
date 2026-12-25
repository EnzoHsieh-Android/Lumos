# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_118_cs_choice:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── C# 改壞檢查同一壞法只建置一次(Projects/CSharp改壞檢查同一壞法只建置一次_計劃 範圍 1–5)──
# 判準來源:計劃〈預期值表〉S1–S6、S8–S11 各列(輸入照抄、預期照抄)。假 dotnet 是既有那一套(_CSR_DOTNET 加 _CSR_RUNNER):不帶 --no-build 時把當下的
# 原始檔存成「上一次建置的版本」,帶的時候只看存下來的那一份;每次呼叫的參數記在 CSR_DOTNET_LOG、看到的壞法編號記在 CK_RUNLOG。
_CSRB_A, _CSRB_B = "alphaCase", "bravoCase"
_CSRB_M2 = "a2 >= b2"   # 第二處壞法寫進檔裡的字樣(_csr_recipes 的 new)


def _csrb_repo(run_cmd=_CSR_DOTNET_CMD, base=None):
    """兩處壞法(M1、M2)的 C# 臨時 repo,run_cmd 預設是 dotnet test 形狀、PATH 前面有假 dotnet → (root, 假工具資料夾)。"""
    return _csr_repo(2, config=_csr_cfg(run_cmd), dotnet=True, base=base)


def _csrb_recipes(extra=()):
    """M1、M2 各綁 alphaCase、bravoCase(順序 M1/a、M1/b、M2/a、M2/b);extra 裡每個組名另加一條:複製 M2/a 那條配方、只改 group 與 invariant
    (同檔、同原文、同壞版,另一處的編號)。"""
    rs = _csr_recipes((1, 2), (_CSRB_A, _CSRB_B))
    return rs + [{**rs[2], "group": g, "invariant": f"{g}|{_CSRB_A}"} for g in extra]


def _csrb_gk(root, fake, box, recipes, env=None, **kw):
    """_csr_gk,環境先拿掉外面可能設的 LUMOS_SKIP_CHOICE_CS_REUSE、打開假 dotnet 的建置狀態(CSR_BUILD_STATE=1;env 可再蓋)。"""
    return _csr_gk(root, fake, box, recipes, env={"LUMOS_SKIP_CHOICE_CS_REUSE": None, "CSR_BUILD_STATE": "1", **(env or {})}, **kw)


def _csrb_seq(box):
    """每次 dotnet 呼叫一筆 → [(測試名, 假測試指令看到的壞法編號(原版是 0), 帶不帶 --no-build)…]。"""
    dn, log = box.dotnet(), box.log()
    if len(dn) != len(log):
        return [("紀錄筆數對不上", len(dn), len(log))]
    return [(e["m"], (e["mut"] or [0])[0], "--no-build" in a.split()) for a, e in zip(dn, log)]


def _csrb_mt_stub(m, nth):
    """修改時間檢查的替身:檔內容是 M2 壞版的第 nth 次(從 1 起)寫檔回報沒錯開,其餘照真的。"""
    real, seen = m._kill_after_write, [0]

    def f(path, state):
        try:
            txt = Path(path).read_text(encoding="utf-8")
        except OSError:
            txt = ""
        if _CSRB_M2 in txt:
            seen[0] += 1
            if seen[0] == nth:
                return False
        return real(path, state)
    return f


# 基準與第一處壞法那五次(暖身、a 的基準、M1/a、b 的基準、M1/b),每一組都一樣、都不帶 --no-build
_CSRB_HEAD = [(_CSRB_A, 0, False), (_CSRB_A, 0, False), (_CSRB_A, 1, False), (_CSRB_B, 0, False), (_CSRB_B, 1, False)]


def t_cs_choice_reuse_build():
    """[CSharp改壞檢查同一壞法只建置一次 S1、S2] 同一個平台組兩處壞法各配兩支測試:只有第二處壞法的第二支測試那一次 dotnet 呼叫帶 --no-build
    (第一處的兩次之前各有基準呼叫、把記號清掉;第二處的第一次是另一份壞版),總呼叫次數跟關掉沿用時相同;假 dotnet 帶 --no-build 時照上一次建置的那一份判:
    第二處壞法只有第二支抓得到時,第二支判殺掉。判準來源:計劃預期值表 S1、S2。翻紅釘:不插旗標 → 帶旗標那條紅;基準不清記號 → 第一處第二支那條紅。"""
    roots, boxes = [], []
    try:
        root, fake = _csrb_repo()
        roots += [root, fake]
        want = _CSRB_HEAD + [(_CSRB_A, 2, False), (_CSRB_B, 2, True)]
        boxes.append(_CsrBox())
        rc, rows, _o, err = _csrb_gk(root, fake, boxes[-1], _csrb_recipes())
        seq = _csrb_seq(boxes[-1])
        check("S1 兩處壞法各配兩支測試、四個組合都存活 → dotnet 呼叫依序是暖身、a 基準、M1/a、b 基準、M1/b、M2/a、M2/b,只有 M2/b 那一次帶 --no-build",
              seq == want, f"rc={rc} {seq}\n{err[-400:]}")
        check("S1 同上:四列都判存活", [(r["group"], r["test"], r["verdict"]) for r in rows]
              == [("g1", _CSRB_A, "survived"), ("g1", _CSRB_B, "survived"), ("g2", _CSRB_A, "survived"), ("g2", _CSRB_B, "survived")], str(rows)[:500])
        check("S1 帶旗標那一次的參數:--no-build 緊接在 test 後面、其餘照原指令", boxes[-1].dotnet()[-1:] == [f"test --no-build --filter FullyQualifiedName~{_CSRB_B}"],
              str(boxes[-1].dotnet()))
        boxes.append(_CsrBox())
        _csrb_gk(root, fake, boxes[-1], _csrb_recipes(), env={"LUMOS_SKIP_CHOICE_CS_REUSE": "1"})
        off = _csrb_seq(boxes[-1])
        check("S1 關掉沿用(LUMOS_SKIP_CHOICE_CS_REUSE=1)跑同一組:總呼叫次數相同(7 次)、沒有任何一次帶 --no-build",
              len(off) == len(seq) == 7 and off == [(t, k, False) for t, k, _nb in want], str(off))
        boxes.append(_CsrBox({_CSRB_B: {"mut": {"2": {"rc": 1, "trx": [[["Shop.T", _CSRB_B, "Failed"]]]}}}}))
        rc, rows, _o, err = _csrb_gk(root, fake, boxes[-1], _csrb_recipes())
        seq = _csrb_seq(boxes[-1])
        check("S2 第二處壞法只有第二支測試抓得到(假 dotnet 照上一次建置的那一份判)→ M2/a 存活、M2/b 殺掉(不是存活)",
              [(r["group"], r["test"], r["verdict"]) for r in rows][2:] == [("g2", _CSRB_A, "survived"), ("g2", _CSRB_B, "killed")], f"rc={rc} {str(rows)[:500]}\n{err[-300:]}")
        check("S2 同上:M2/b 那一次帶 --no-build(看到的是 M2/a 那次建置的壞版)", seq == want, str(seq))
    finally:
        for b in boxes:
            b.close()
        _ck_cleanup(*roots)


def t_cs_choice_reuse_build_not_after_bad_run():
    """[CSharp改壞檢查同一壞法只建置一次 S3] 上一次壞法那一次逾時、輸出有編譯錯誤行 → 下一次同一份壞版不帶 --no-build;之後記號重新成立時又帶。
    配方四處 M1、M2、M2b、M2c(M2b、M2c 是 M2 的同一份壞版、另一處的編號),M2/a 那一次分別設成這兩種;對照組(都不設)M2/b、M2b/a、M2c/a 都帶。
    另三種(沒有結果檔、結果裡一筆都沒執行、寫檔後修改時間沒錯開)與直接叫 run_mut 的幾條在 t_cs_choice_reuse_build_not_after_no_result
    (拆成兩支:實跑的組數多,合在一支離單支逾時上限太近)。判準來源:計劃預期值表 S3。翻紅釘:設記號的條件少看一件 → 對應那一組紅。"""
    roots, boxes = [], []
    rec = _csrb_recipes(("g2b", "g2c"))
    floor = {"LUMOS_KILL_TIMEOUT_FLOOR": "2"}
    a2, a2nb = (_CSRB_A, 2, False), (_CSRB_A, 2, True)
    try:
        root, fake = _csrb_repo()
        roots += [root, fake]
        boxes.append(_CsrBox())
        rc, rows, _o, err = _csrb_gk(root, fake, boxes[-1], rec, env=floor)
        seq = _csrb_seq(boxes[-1])
        check("S3 對照(都不設):M2/b、M2b/a、M2c/a 三次都帶 --no-build(這個造法本來會沿用)",
              seq == _CSRB_HEAD + [a2, (_CSRB_B, 2, True), a2nb, a2nb], f"rc={rc} {seq}\n{err[-400:]}")
        cs_err = "src/A.cs(3,5): error CS1002: ; expected"
        stops = (("逾時(M2/a 第一次睡 4 秒、逾時下限 2 秒)", {_CSRB_A: {"mut": {"2": [{"sleep": 4}, {}]}}}, "timed_out_weak"),
                 ("有結果檔、有一筆通過,但輸出多一行編譯錯誤行", {_CSRB_A: {"mut": {"2": [{"rc": 1, "out": cs_err}, {}]}}}, "killed_unattributed"))
        for label, beh, verdict in stops:
            boxes.append(_CsrBox(beh))
            rc, rows, _o, err = _csrb_gk(root, fake, boxes[-1], rec, env=floor)
            seq = _csrb_seq(boxes[-1])
            g2 = [(r["test"], r["verdict"]) for r in rows if r["group"] == "g2"]
            check(f"S3 M2/a 那一次{label} → M2/b 不跑(同一處壞法已停);M2b/a 不帶 --no-build;M2c/a 帶(記號由 M2b/a 重新設起來)",
                  seq == _CSRB_HEAD + [a2, a2, a2nb] and g2 == [(_CSRB_A, verdict), (_CSRB_B, "skipped")], f"rc={rc} {seq} {g2}\n{err[-400:]}")
            if "編譯" in label:
                check("S3 同上:M2/a 那一列判成壞法編不過", any(r.get("compile_error") or r.get("_compile_err") for r in rows if r["group"] == "g2"), str(rows)[:600])
    finally:
        for b in boxes:
            b.close()
        _ck_cleanup(*roots)


def t_cs_choice_reuse_build_not_after_no_result():
    """[CSharp改壞檢查同一壞法只建置一次 S3] 上一次壞法那一次沒有結果檔、結果裡一筆都沒執行、寫檔後修改時間沒錯開 → 下一次同一份壞版不帶 --no-build;
    之後記號重新成立時又帶(配方同 t_cs_choice_reuse_build_not_after_bad_run,對照組在那一支)。另直接叫 run_mut:逾時那一次不設記號;
    記號要連檔路徑一起比;建物件時明說不沿用就不帶。判準來源:計劃預期值表 S3。翻紅釘:設記號的條件少看一件 → 對應那一組紅。"""
    import types
    m = _load_lumos_inproc()
    roots, boxes = [], []
    rec = _csrb_recipes(("g2b", "g2c"))
    floor = {"LUMOS_KILL_TIMEOUT_FLOOR": "2"}
    a2, a2nb, b2 = (_CSRB_A, 2, False), (_CSRB_A, 2, True), (_CSRB_B, 2, False)
    try:
        root, fake = _csrb_repo()
        roots += [root, fake]
        goes = (("不寫結果檔", {_CSRB_A: {"mut": {"2": [{"notrx": True}, {}]}}}, None),
                ("結果檔裡零筆", {_CSRB_A: {"mut": {"2": [{"trx": [[]]}, {}]}}}, None),
                ("寫檔後修改時間沒錯開(替身只在第一次寫出 M2 壞版時回報沒錯開)", {}, 1))
        for label, beh, nth in goes:
            boxes.append(_CsrBox(beh))
            rc, rows, _o, err = _csrb_gk(root, fake, boxes[-1], rec, env=floor, patch={"_kill_after_write": _csrb_mt_stub(m, nth)} if nth else None)
            seq = _csrb_seq(boxes[-1])
            check(f"S3 M2/a 那一次{label} → M2/b 照跑、不帶 --no-build;M2b/a 帶", seq[:8] == _CSRB_HEAD + [a2, b2, a2nb] and len(seq) == 9, f"rc={rc} {seq}\n{err[-400:]}")
            if nth:
                check("S3 同上:M2/a 那一列帶弱證據(修改時間沒錯開)", [bool(r.get("weak")) for r in rows if r["group"] == "g2"] == [True, False], str(rows)[:600])
        # 直接叫 run_mut:逾時那一次就算回了有結果的東西也不設記號(經執行核心那一組逾時時本來就不讀結果,單看那一組分不出「沒逾時」這一件有沒有在看)
        good = {"files": 1, "rows": [("Shop.T", _CSRB_A, "Passed")], "ran": 1, "skipped": 0, "limits": {}}
        keep, calls = m._cs_trx_run, []
        try:
            outs = [(None, "", 2.0, True, good), (0, "ok", 0.1, False, good), (0, "ok", 0.1, False, good)]
            m._cs_trx_run = lambda c, cwd, timeout, *a, **kw: (calls.append(c), outs[len(calls) - 1])[1]
            cr = m._ChoiceCsRun(m._CHOICE_LANGS["csharp"], None, None, None)
            hk, mark = types.SimpleNamespace(should_stop=None), ("/w/src/App/Vm.cs", "壞版全文")
            for _i in range(3):
                cr.run_mut("dotnet test --filter X", ".", mark, True, True, 1.0, 2.0, hk)
        finally:
            m._cs_trx_run = keep
        check("S3 直接叫 run_mut 三次(同一份壞版):第一次逾時(就算帶著有結果的東西回來)→ 第二次不帶 --no-build;第二次正常 → 第三次帶",
              calls == ["dotnet test --filter X", "dotnet test --filter X", "dotnet test --no-build --filter X"], str(calls))
        # 記號的兩半都要比:壞版全文逐字相同、但改的是另一支檔 → 不沿用(上一次建置的是別支檔的壞版);回到同一支檔同一份壞版才沿用。
        # 另:建物件時明說不沿用(reuse=False)→ 同一份壞版連跑兩次都不帶 --no-build(開關由建物件的那一行讀環境變數後傳進來)
        keep, calls, offs = m._cs_trx_run, [], []
        try:
            m._cs_trx_run = lambda c, cwd, timeout, *a, **kw: (calls.append(c), (0, "ok", 0.1, False, good))[1]
            cr = m._ChoiceCsRun(m._CHOICE_LANGS["csharp"], None, None, None)
            for path in ("/w/src/App/Vm.cs", "/w/src/Other/Vm.cs", "/w/src/Other/Vm.cs"):
                cr.run_mut("dotnet test --filter X", ".", (path, "壞版全文"), True, True, 1.0, 2.0, hk)
            m._cs_trx_run = lambda c, cwd, timeout, *a, **kw: (offs.append(c), (0, "ok", 0.1, False, good))[1]
            cr = m._ChoiceCsRun(m._CHOICE_LANGS["csharp"], None, None, None, reuse=False)
            for _i in range(2):
                cr.run_mut("dotnet test --filter X", ".", mark, True, True, 1.0, 2.0, hk)
        finally:
            m._cs_trx_run = keep
        check("S3 直接叫 run_mut 三次(壞版全文相同、第二次換了另一支檔):第二次不帶 --no-build(路徑不同不算同一份);第三次(同一支檔)帶",
              calls == ["dotnet test --filter X", "dotnet test --filter X", "dotnet test --no-build --filter X"], str(calls))
        check("S3 建物件時 reuse=False、同一份壞版連跑兩次 → 兩次都不帶 --no-build", offs == ["dotnet test --filter X"] * 2, str(offs))
    finally:
        for b in boxes:
            b.close()
        _ck_cleanup(*roots)


def t_cs_choice_reuse_build_falls_back():
    """[CSharp改壞檢查同一壞法只建置一次 S4] 沿用的那一次沒有結果 → 用原指令再跑一次、判定照那一次,交給判定函式的指令不含 --no-build,重跑那一次重新設記號;
    沿用的那一次逾時 → 不重跑、記逾時的弱證據、記號清掉;沿用失敗而有人要求停下 → 不重跑、那一處壞法沒有判定列、檔已還原(還原在沿用那一次之後)。
    另直接叫 run_mut:沿用失敗時剩下的總時限已用完 → 不重跑、第七格是真;沒有期限、沒有停止條件 → 照原指令重跑。判準來源:計劃預期值表 S4、範圍 3。
    翻紅釘:沒結果不重跑 → 第一組紅;逾時後不清記號 → 第二組紅;重跑前不看停止條件 → 第三組紅;重跑前不看時限 → 直接叫的那條紅。"""
    import types
    m = _load_lumos_inproc()
    roots, boxes = [], []
    rec = _csrb_recipes(("g2b",))
    floor = {"LUMOS_KILL_TIMEOUT_FLOOR": "2"}
    a2, a2nb, b2, b2nb = (_CSRB_A, 2, False), (_CSRB_A, 2, True), (_CSRB_B, 2, False), (_CSRB_B, 2, True)
    try:
        root, fake = _csrb_repo()
        roots += [root, fake]
        # 第一組:帶 --no-build 的第一次不寫結果檔
        boxes.append(_CsrBox({_CSRB_B: {"nb": [{"notrx": True}, {}]}}))
        real_judge, judged = m._choice_cs_judge, []

        def judge(row, bound, rc, tail, res, seen, wt=None, cmd=None):
            judged.append((bound, cmd))
            return real_judge(row, bound, rc, tail, res, seen, wt, cmd)
        rc, rows, _o, err = _csrb_gk(root, fake, boxes[-1], rec, env=floor, patch={"_choice_cs_judge": judge})
        seq = _csrb_seq(boxes[-1])
        check("S4 第一組(沿用那一次不寫結果檔):M2/b 多一次不帶旗標的呼叫;M2b/a 帶 --no-build(重跑那一次重新設了記號)",
              seq == _CSRB_HEAD + [a2, b2nb, b2, a2nb], f"rc={rc} {seq}\n{err[-400:]}")
        check("S4 第一組:M2/b 的判定是原指令那一次的(存活),只有一列", [(r["group"], r["test"], r["verdict"]) for r in rows]
              == [("g1", _CSRB_A, "survived"), ("g1", _CSRB_B, "survived"), ("g2", _CSRB_A, "survived"), ("g2", _CSRB_B, "survived"), ("g2b", _CSRB_A, "survived")],
              str(rows)[:600])
        check("S4 第一組:判定函式共被叫 5 次(沿用失敗那一次不交給它),每次收到的指令都不含 --no-build、是那支測試的原指令",
              [b for b, _c in judged] == [_CSRB_A, _CSRB_B, _CSRB_A, _CSRB_B, _CSRB_A]
              and all(c == f"dotnet test --filter FullyQualifiedName~{b}" for b, c in judged), str(judged))
        # 第二組:帶 --no-build 的第一次睡 4 秒(逾時下限 2 秒)
        boxes.append(_CsrBox({_CSRB_B: {"nb": [{"sleep": 4}, {}]}}))
        rc, rows, _o, err = _csrb_gk(root, fake, boxes[-1], rec, env=floor)
        seq = _csrb_seq(boxes[-1])
        check("S4 第二組(沿用那一次逾時):沒有多的呼叫;同一份壞版的下一次(M2b/a)不帶 --no-build(記號清了)", seq == _CSRB_HEAD + [a2, b2nb, a2], f"rc={rc} {seq}\n{err[-400:]}")
        m2b = next((r for r in rows if r["group"] == "g2" and r["test"] == _CSRB_B), {})
        check("S4 第二組:M2/b 記逾時的弱證據(timed_out_weak、說明講逾時)", m2b.get("verdict") == "timed_out_weak" and "逾時" in (m2b.get("detail") or ""), str(m2b)[:400])
        # 第三組:第一組加上停止條件(沿用那一次之後回真);還原的替身記下每次被叫時 dotnet 呼叫紀錄的行數與還原之後的檔內容
        boxes.append(_CsrBox({_CSRB_B: {"nb": [{"notrx": True}, {}]}}))
        b3 = boxes[-1]
        real_rv, reverts = m._kill_revert, []

        def revert(wt, wt_real, target, mstate, *a, **kw):
            n = len(b3.dotnet())
            got = real_rv(wt, wt_real, target, mstate, *a, **kw)
            reverts.append((n, Path(target).read_text(encoding="utf-8")))
            return got
        rc, rows, _o, err = _csrb_gk(root, fake, b3, rec, env=floor, patch={"_kill_revert": revert},
                                     should_stop=lambda: any("--no-build" in ln.split() for ln in b3.dotnet()))
        seq = _csrb_seq(b3)
        check("S4 第三組(沿用失敗、有人要求停下):沒有多的呼叫(最後一次就是帶 --no-build 的那一次)", seq == _CSRB_HEAD + [a2, b2nb], f"rc={rc} {seq}\n{err[-400:]}")
        check("S4 第三組:結果裡沒有 M2/b 與之後的列", [(r["group"], r["test"]) for r in rows] == [("g1", _CSRB_A), ("g1", _CSRB_B), ("g2", _CSRB_A)], str(rows)[:500])
        check("S4 第三組:還原共 4 次,最後一次是在沿用那一次之後才被叫(當時 dotnet 紀錄已有 7 行),還原之後檔內容等於原版",
              [n for n, _t in reverts] == [3, 5, 6, 7] and reverts[-1][1] == _cs_cmp(2)[0], str([(n, _CSRB_M2 in t) for n, t in reverts]))
        # 直接叫 run_mut:期限與「沒有期限、沒有停止條件」
        good = {"files": 1, "rows": [("Shop.T", _CSRB_A, "Passed")], "ran": 1, "skipped": 0, "limits": {}}
        cmd, nbcmd = "dotnet test --filter X", "dotnet test --no-build --filter X"
        mark = ("/w/src/App/Vm.cs", "壞版全文")
        keep = m._cs_trx_run
        try:
            for label, deadline, late in (("沿用失敗時剩下的總時限已用完", 1000.0, True), ("沒有期限、沒有停止條件", None, False)):
                calls = []
                cr = m._ChoiceCsRun(m._CHOICE_LANGS["csharp"], None if deadline is None else _time_slow.monotonic() + deadline, None, None)

                def fake_run(c, cwd, timeout, *a, _cr=cr, _calls=calls, _late=late, **kw):
                    _calls.append(c)
                    if "--no-build" not in c:
                        return (0, "ok", 0.1, False, good)
                    if _late:
                        _cr.deadline = _time_slow.monotonic() - 1.0
                    return (0, "ok", 0.1, False, None)
                m._cs_trx_run = fake_run
                hk = types.SimpleNamespace(should_stop=None)
                r1 = cr.run_mut(cmd, ".", mark, True, True, 1.0, 2.0, hk)
                r2 = cr.run_mut(cmd, ".", mark, True, True, 1.0, 2.0, hk)
                if late:
                    check(f"S4 直接叫 run_mut、{label} → 不重跑(共 2 次:原指令、帶旗標)、第七格是真(第一次的第七格是假)",
                          calls == [cmd, nbcmd] and len(r2) == 7 and r2[6] is True and r1[6] is False, f"{calls} {r1[5:]} {r2[5:]}")
                else:
                    check(f"S4 直接叫 run_mut、{label} → 照原指令重跑(共 3 次:原指令、帶旗標、原指令)、第七格是假、回的結果是重跑那一次的",
                          calls == [cmd, nbcmd, cmd] and len(r2) == 7 and r2[6] is False and r2[4] == good, f"{calls} {r2[4:]}")
        finally:
            m._cs_trx_run = keep
    finally:
        for b in boxes:
            b.close()
        _ck_cleanup(*roots)


def t_cs_choice_reuse_build_off_cases():
    """[CSharp改壞檢查同一壞法只建置一次 S5] run_cmd 沒有 {method}(整套一起跑)、是包裝腳本(指令裡沒有 dotnet test)、有兩處 dotnet test
    → 任何一次呼叫都不帶 --no-build。環境變數那三組在 t_cs_choice_reuse_build_off_env(拆成兩支:實跑的組數多,合在一支離單支逾時上限太近)。
    判準來源:計劃預期值表 S5。翻紅釘:不看 {method} → 整套那組紅;兩處也插 → 兩處那組紅。"""
    roots, boxes = [], []
    rec = _csrb_recipes()
    all_rows = [["Shop.T", _CSRB_A, "Passed"], ["Shop.T", _CSRB_B, "Passed"]]
    whole = {"": {"base": {"trx": [all_rows]}, "mut": {"1": {"trx": [all_rows]}, "2": {"trx": [all_rows]}}}}
    try:
        cases = (("整套一起跑(沒有 {method})", "dotnet test", None, whole, 6),
                 ("包裝腳本 ./t.sh {method}", "./t.sh {method}", {"t.sh": "#!/bin/sh\nexec dotnet test --filter \"FullyQualifiedName~$1\"\n"}, None, 7),
                 ("兩處 dotnet test", "dotnet test A --filter {method} && dotnet test B --filter {method}", None, None, 14))
        for label, run_cmd, base, beh, n in cases:
            root, fake = _csrb_repo(run_cmd, base=base)
            roots += [root, fake]
            if base:   # 包裝腳本要能執行:把執行位元提交進去(隔離工作樹是從提交簽出的)
                for args in (["update-index", "--chmod=+x", "t.sh"], ["commit", "-qm", "包裝腳本可執行"]):
                    subprocess.run(["git", "-C", str(root), *args], capture_output=True, check=True)
            boxes.append(_CsrBox(beh))
            rc, rows, _o, err = _csrb_gk(root, fake, boxes[-1], rec)
            dn = boxes[-1].dotnet()
            check(f"S5 run_cmd 是{label}:四列都跑了壞法(存活)、dotnet 共被叫 {n} 次,沒有任何一次帶 --no-build",
                  [r["verdict"] for r in rows] == ["survived"] * 4 and len(dn) == n and not any("--no-build" in a for a in dn), f"rc={rc} {dn} {str(rows)[:300]}\n{err[-400:]}")
    finally:
        for b in boxes:
            b.close()
        _ck_cleanup(*roots)


def t_cs_choice_reuse_build_off_env():
    """[CSharp改壞檢查同一壞法只建置一次 S5] LUMOS_SKIP_CHOICE_CS_REUSE=1 → 任何一次呼叫都不帶 --no-build(走 choice-kill 整條指令);
    環境變數是 0 或 true 與沒設一樣照常沿用。run_cmd 形狀那三組在 t_cs_choice_reuse_build_off_cases。判準來源:計劃預期值表 S5。
    翻紅釘:環境變數有設就關 → 0 與 true 兩組紅;不讀環境變數 → =1 那組紅。"""
    roots, boxes = [], []
    rec = _csrb_recipes()
    try:
        root, fake = _csrb_repo()
        roots += [root, fake]
        for label, env, on in (("沒設(對照)", {}, True), ("LUMOS_SKIP_CHOICE_CS_REUSE=0", {"LUMOS_SKIP_CHOICE_CS_REUSE": "0"}, True),
                               ("LUMOS_SKIP_CHOICE_CS_REUSE=true", {"LUMOS_SKIP_CHOICE_CS_REUSE": "true"}, True)):
            boxes.append(_CsrBox())
            rc, rows, _o, err = _csrb_gk(root, fake, boxes[-1], rec, env=env)
            seq = _csrb_seq(boxes[-1])
            check(f"S5 正常指令、{label} → 照常沿用(M2/b 那一次帶 --no-build)", seq == _CSRB_HEAD + [(_CSRB_A, 2, False), (_CSRB_B, 2, True)] and on, f"rc={rc} {seq}\n{err[-300:]}")
        # =1 那一組走 choice-kill 整條指令;同一個造法不設時有帶(對照),證明這條路本來會沿用
        got = {}
        for label, env in (("對照", {"LUMOS_SKIP_CHOICE_CS_REUSE": None}), ("關掉", {"LUMOS_SKIP_CHOICE_CS_REUSE": "1"})):
            root, fake = _csrb_repo()
            roots += [root, fake]
            boxes.append(_CsrBox())
            rc, out, err = _csr_ck(root, fake, boxes[-1], env={"CSR_BUILD_STATE": "1", **env})
            got[label] = (boxes[-1].dotnet(), [e["verdict"] for e in _ck_gov(root, kind="choice-kill")], rc, out[-300:], err[-300:])
        check("S5 走 choice-kill 整條指令、LUMOS_SKIP_CHOICE_CS_REUSE=1 → 兩個壞法都判了(存活),dotnet 呼叫裡沒有任何一次帶 --no-build",
              got["關掉"][1] == ["survived", "survived"] and len(got["關掉"][0]) >= 6 and not any("--no-build" in a for a in got["關掉"][0]), str(got["關掉"]))
        check("S5 同一條路不設環境變數(對照)→ 有帶 --no-build 的呼叫,總呼叫次數跟關掉時相同",
              any("--no-build" in a.split() for a in got["對照"][0]) and len(got["對照"][0]) == len(got["關掉"][0]), str(got["對照"]))
    finally:
        for b in boxes:
            b.close()
        _ck_cleanup(*roots)


def t_cs_choice_reuse_build_same_verdicts():
    """[CSharp改壞檢查同一壞法只建置一次 S6] 同一組輸入(第二處壞法只有第二支測試抓得到)走 choice-kill 整條指令,開著沿用跑一次、關掉跑一次:
    每一列的(壞法、測試、判定)相同、帳上每個壞法的判定與殺掉它的測試相同;開著那次帶 --no-build 的呼叫至少 1 次、關掉那次 0 次。
    判準來源:計劃預期值表 S6。翻紅釘:不插旗標 → 開著那次至少一次那條紅;沿用時判定跟著變 → 每列相同那條紅。"""
    m = _load_lumos_inproc()
    roots, boxes = [], []
    beh = {_CSRB_B: {"mut": {"2": {"rc": 1, "trx": [[["Shop.T", _CSRB_B, "Failed"]]]}}}}
    got = {}
    try:
        for label, env in (("開著", {"LUMOS_SKIP_CHOICE_CS_REUSE": None}), ("關掉", {"LUMOS_SKIP_CHOICE_CS_REUSE": "1"})):
            root, fake = _csrb_repo()
            roots += [root, fake]
            boxes.append(_CsrBox(beh))
            rows, real = [], m.cmd_guard_kill

            def gk(env_, node, _rows=rows, _real=real, **kw):
                inner = kw.get("on_row")
                if inner is not None:
                    kw["on_row"] = lambda r: (_rows.append((r.get("group"), r.get("test"), r.get("verdict"), bool(r.get("weak")))), inner(r))[1]
                return _real(env_, node, **kw)
            rc, out, err = _csr_ck(root, fake, boxes[-1], env={"CSR_BUILD_STATE": "1", **env}, patch={"cmd_guard_kill": gk})
            evs = [(e.get("fp"), e.get("verdict"), e.get("killing_test") or "") for e in _ck_gov(root, kind="choice-kill")]
            got[label] = {"rows": rows, "evs": evs, "nb": sum(1 for a in boxes[-1].dotnet() if "--no-build" in a.split()), "n": len(boxes[-1].dotnet()),
                          "tail": f"rc={rc}\n{out[-300:]}\n{err[-300:]}"}
        on, off = got["開著"], got["關掉"]
        check("S6 前置:兩次都逐列交出了判定(四列:M1/a、M1/b 存活,M2/a 存活、M2/b 殺掉),帳上兩個壞法一個存活、一個被 bravoCase 殺掉",
              [(t, v) for _g, t, v, _w in off["rows"]] == [(_CSRB_A, "survived"), (_CSRB_B, "survived"), (_CSRB_A, "survived"), (_CSRB_B, "killed")]
              and len({g for g, _t, _v, _w in off["rows"]}) == 2
              and sorted((v, k) for _fp, v, k in off["evs"]) == [("killed", f"csharp-xunit:{_CSRB_B}"), ("survived", "")], f"{off['rows']} {off['evs']} {off['tail']}")
        check("S6 開著與關掉沿用:每一列的(壞法、測試、判定、弱證據)相同", on["rows"] == off["rows"] and len(on["rows"]) == 4, f"{on['rows']}\n{off['rows']}\n{on['tail']}")
        check("S6 開著與關掉沿用:帳上每個壞法的(指紋、判定、殺掉它的測試)相同", on["evs"] == off["evs"] and len(on["evs"]) == 2, f"{on['evs']}\n{off['evs']}")
        check("S6 開著那次帶 --no-build 的 dotnet 呼叫 1 次以上、關掉那次 0 次;兩次的總呼叫次數相同", on["nb"] >= 1 and off["nb"] == 0 and on["n"] == off["n"],
              f"開著 {on['nb']}/{on['n']} 關掉 {off['nb']}/{off['n']}")
    finally:
        m.cmd_guard_kill = _CSR_REAL.get("gk", m.cmd_guard_kill)
        for b in boxes:
            b.close()
        _ck_cleanup(*roots)


def t_cs_choice_reuse_build_only_choice_run():
    """[CSharp改壞檢查同一壞法只建置一次 S8] 沒開選擇點的 C# 跑法(一般的殺傷力驗證跑同一個 C# 假專案、同一組配方):每一次 dotnet 呼叫都不帶 --no-build,
    呼叫次數照舊(每支測試一次基準、每條配方一次壞法,共 6 次)。判準來源:計劃預期值表 S8。翻紅釘:沿用掛到一般的殺傷力驗證 → 這條紅。"""
    roots, boxes = [], []
    try:
        root, fake = _csrb_repo()
        roots += [root, fake]
        boxes.append(_CsrBox())
        rc, rows, _o, err = _csrb_gk(root, fake, boxes[-1], _csrb_recipes(), choice_run=False, hooks=False)
        seq = _csrb_seq(boxes[-1])
        check("S8 一般的殺傷力驗證跑兩處壞法各配兩支測試 → dotnet 依序是 a 基準、M1/a、b 基準、M1/b、M2/a、M2/b,沒有任何一次帶 --no-build",
              seq == [(_CSRB_A, 0, False), (_CSRB_A, 1, False), (_CSRB_B, 0, False), (_CSRB_B, 1, False), (_CSRB_A, 2, False), (_CSRB_B, 2, False)],
              f"rc={rc} {seq}\n{err[-400:]}")
        check("S8 同上:四列都判存活(照改動前)", [r["verdict"] for r in rows] == ["survived"] * 4, str(rows)[:400])
    finally:
        for b in boxes:
            b.close()
        _ck_cleanup(*roots)


def t_cs_choice_reuse_build_mtime():
    """[CSharp改壞檢查同一壞法只建置一次 S9] 只有 M2/b 那一次寫檔後的修改時間檢查回報沒錯開(M2/a 那一次有錯開)→ M2/b 不帶 --no-build,那一列帶弱證據。
    判準來源:計劃預期值表 S9。翻紅釘:沿用不看這一次的修改時間結果 → 不帶旗標那條紅。"""
    m = _load_lumos_inproc()
    roots, boxes = [], []
    try:
        root, fake = _csrb_repo()
        roots += [root, fake]
        boxes.append(_CsrBox())
        rc, rows, _o, err = _csrb_gk(root, fake, boxes[-1], _csrb_recipes(), patch={"_kill_after_write": _csrb_mt_stub(m, 2)})
        seq = _csrb_seq(boxes[-1])
        check("S9 M2/b 那一次寫檔後修改時間沒錯開 → 那一次不帶 --no-build(其餘呼叫照舊)", seq == _CSRB_HEAD + [(_CSRB_A, 2, False), (_CSRB_B, 2, False)], f"rc={rc} {seq}\n{err[-400:]}")
        g2 = [(r["test"], bool(r.get("weak")), list(r.get("weak_why") or [])) for r in rows if r["group"] == "g2"]
        check("S9 同上:M2/b 那一列帶弱證據(原因是修改時間沒錯開),M2/a 那一列不帶",
              len(g2) == 2 and g2[0][:2] == (_CSRB_A, False) and g2[1][:2] == (_CSRB_B, True) and any("修改時間沒錯開" in w for w in g2[1][2]), str(g2))
    finally:
        for b in boxes:
            b.close()
        _ck_cleanup(*roots)


def t_cs_choice_reuse_build_cmd_shapes():
    """[CSharp改壞檢查同一壞法只建置一次 S10] _choice_cs_no_build_cmd:`dotnet  test`(兩個空白)、`dotnet<tab>test`、帶路徑的、dotnet.exe、
    `-- 參數` 在後面的、結尾就是 `dotnet test` → 旗標緊接插在 test 後面;`mydotnet test`、`dotnet testx`、`dotnet test-foo`、`dotnet test.cs` → None;
    兩處 dotnet test → None;旗標字面跟開跑前檢查擋的是同一個常數。判準來源:計劃預期值表 S10(十條)、範圍 2 第四點。
    翻紅釘:後界放寬 → test.cs 那條紅;前面不用認 dotnet 的樣式 → mydotnet 那條紅;兩處也插 → 兩處那條紅。"""
    m = _load_lumos_inproc()
    f = m._choice_cs_no_build_cmd
    cases = (("dotnet  test --filter X", "dotnet  test --no-build --filter X"),
             ("dotnet\ttest --filter X", "dotnet\ttest --no-build --filter X"),
             ("/usr/bin/dotnet test --filter X", "/usr/bin/dotnet test --no-build --filter X"),
             ("dotnet.exe test --filter X", "dotnet.exe test --no-build --filter X"),
             ("dotnet test --filter X -- a b", "dotnet test --no-build --filter X -- a b"),
             ("dotnet test", "dotnet test --no-build"),
             ("mydotnet test --filter X", None),
             ("dotnet testx", None),
             ("dotnet test-foo", None),
             ("dotnet test.cs", None))
    for cmd, want in cases:
        got = f(cmd)
        check(f"S10 `{cmd.replace(chr(9), '<tab>')}` → {'`' + want.replace(chr(9), '<tab>') + '`' if want else '不插(None)'}", got == want, repr(got))
    two = "dotnet test A --filter X && dotnet test B --filter X"
    check("S5 兩處 dotnet test → 不插(None);`dotnet test;`(test 後面緊接分號)、沒有 dotnet 的包裝腳本也不插",
          f(two) is None and f("dotnet test; echo x") is None and f("./t.sh X") is None, f"{f(two)!r} {f('dotnet test; echo x')!r} {f('./t.sh X')!r}")
    got = f("dotnet test --filter X")
    check("S10 插進去的旗標就是開跑前檢查擋的那一個:插好的指令交給開跑前檢查會被擋、訊息講 `--no-build`;原指令不擋",
          got is not None and any("`--no-build`" in w for w in m._choice_cs_cmd_problem(got)) and m._choice_cs_cmd_problem("dotnet test --filter X") == [], repr(got))


def t_cs_choice_reuse_build_shard_env():
    """[CSharp改壞檢查同一壞法只建置一次 S11] 主程序設了 LUMOS_SKIP_CHOICE_CS_REUSE=1:分片子程序拿到的環境(_choice_shard_scrub_env)保留這個變數,
    LUMOS_CHOICE_SHARD 開頭的照舊去掉。判準來源:計劃預期值表 S11。翻紅釘:去掉的前綴放寬到 LUMOS_ 或 LUMOS_SKIP → 這條紅。"""
    m = _load_lumos_inproc()
    base = {"LUMOS_SKIP_CHOICE_CS_REUSE": "1", "LUMOS_CHOICE_SHARD_OUT": "/o", "PATH": "/bin"}
    got = m._choice_shard_scrub_env(base)
    check("S11 環境含 LUMOS_SKIP_CHOICE_CS_REUSE=1 與一個 LUMOS_CHOICE_SHARD 開頭的變數 → 回傳的有前者(值是 1)、沒有後者",
          got == {"LUMOS_SKIP_CHOICE_CS_REUSE": "1", "PATH": "/bin"} and len(base) == 3, repr(got))


def t_cs_choice_guard_same_lang_run():
    """[CSharp選擇點回指 S5](真的跑壞法那一層)兩平台、條款綁 android:alphaCase 與 api:bravoCase,改 .cs 一行 → 跑壞法的指令只跑 api:bravoCase:
    假的測試指令的紀錄裡只有 bravoCase(暖身、基準、壞法),alphaCase 一次都沒被叫;殺掉它的是 api:bravoCase。判準來源:計劃預期值表 S5 第一列。
    翻紅釘:跑壞法時不篩語言 → alphaCase 也被叫(它在行為檔裡會殺掉壞法),紀錄與殺掉者兩條都紅。"""
    roots, boxes = [], []
    try:
        root, fake = _csr_repo(1, config=_CS_BOTH, clauses=_CS_BOTH_CLAUSES)
        roots += [root, fake]
        boxes.append(_CsrBox({"alphaCase": {"mut": {"1": {"rc": 1, "out": "alphaCase FAILED"}}},
                              "bravoCase": {"mut": {"1": {"rc": 1, "trx": [[["Shop.VmTests", "bravoCase", "Failed"]]]}}}}))
        rc, out, err = _csr_ck(root, fake, boxes[-1], no_merge=True)
        log = boxes[-1].log()
        evs = _ck_gov(root, kind="choice-kill")
        check("S5 兩平台、條款綁 android:alphaCase 與 api:bravoCase,改 .cs 一行 → 只跑 api:bravoCase(測試指令的紀錄:暖身、基準、壞法都是 bravoCase,alphaCase 沒被叫)",
              [(e["m"], bool(e["mut"])) for e in log] == [("bravoCase", False), ("bravoCase", False), ("bravoCase", True)], f"rc={rc} {str(log)[:400]}\n{out[-300:]}\n{err[-300:]}")
        check("S5 同上:那一行被 api:bravoCase 殺掉(守的測試只算 C# 平台那一支)", len(evs) == 1 and evs[0]["verdict"] == "killed" and evs[0].get("killing_test") == "api:bravoCase",
              str(evs)[:400])
    finally:
        for b in boxes:
            b.close()
        _ck_cleanup(*roots)


_CS_TRX_REAL_Z = (
    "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"
    "/VmYuSwt5w72s/lHm2kOYG51uVEZz7ubv5lLuPo20lv34Lx0eFrYyN7DbeYjbXRWFw4KaQxsfPdgvVdcri7MpXla5xFXThb6ZzPZ3I6FNM9q86C0OPfj+M95pLt2Mo7nshbimaWw+HF1+d48mF+ecp"
    "fzubjP+fE8w0Y/winNbz24N1/r8qR5794W5y43uqM/4Zze3Y5wWi7nIp7m0pyujSzs5u/NeXnyPipro/sY9OMa5eNsDauF7Jz37uPXhdnbZ3E7DywX6eLtfH485/Hn9fxaXK962l6O9FPLpzWI/nWh"
    "O05jab5Od+Yf3/33f/9t6rvc9PfvDvtn+++/Pz7a//79fvu7v0/9r+/et+KvfPy6NUgffNc+PjvaP5s62z89m/p+/IWp5fN+/3rzfK9/+O5wv13eG+z/X5W9g39W3h8OTr9L3z0+Oj3u76fvT00t7s"
    "dXBodHh0cHUyfvj7v7rbPTqbPjqfdxyuP3+z/88MO/H01NbY1+ak+9OXl/eLF3tv/mbHDyptXfO2/vf1/M5d+cvvlxemb2p8JP+en8j4U3p633e2etzsle+81l/qc3766+z02/OX3ferPdOT7J/vND"
    "6zRdbuovh0dTMz9NDU7/+noXSsFxOrpK5cE/Jy+b/yn3Za9bmPz3x66cDpn6/n++Tsg2D4/eLO43zw/eRLSY/SE3ArT7/ZsrjTG/9YIf3unjVx7fegZI/556f3409e74/Ve++NRffigvVRbiAc+dnP"
    "ytuv/+9PD46B8XceRf7wfMa4fLU7IvHCqfuvSTYVLdzlwXo08jvv6QL/yQm/rL3vvBjzPx++ccsX229/4sZStZ7rR/td86P4tD/zZ10t/fO92futw7PMuyl7nIb872+lPH76byo4MjI9s/nRqkm4wk"
    "edbZnzo92W9l2dnUyd5Z5FhHP3yFC5SPR0ePjjvNjjs4vNg/yj5upWuMs9z/fCrP/c+pSPJfO7VFhnbejwi9HHf698+8ev+w+eaDcujN2furN//cPxoet/ebh93Dq3gC7cO9o6O9438WcoUfv88Xvs"
    "8V/1nI/3N6+p8zP/0Qh6fY8G9XO0fxOFJplcv9Pfv/D/ncf0yl/01EzPW95n7/dPTv2wCc+rfludX1/0hJdXkv7qf9jG/MRAabfWPp/ftIWaX909O9g/2/p0+m5k5P99+f/bD0X/G8/vLX7Jzn7yOU"
    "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"
    "Xpn55bacibjw68E//pFqZS+r3r1ubWwnXx9W09TpCLH6MG3ZVV5ZyqfldsrD+V6a5taoHFxv1KqHaQvxtJXvb6yNFb+h2lg89TRluFW4v3X0c2pjvfOsVB3WZ15eG+tF7Tdy6pfVxkbWbrZFym+qja"
    "Vpq1GrG9aHqfRfHqTaWKPSGkZt7Cpb8qC2lFJxWpqjUx4eDL9ebaynNvaqtbFx7UlNTE3s4zWxp6dl5p8xtfPy5KlprdO721mNKRfxM8ubNrKwm7+3TNhCP35fK7+P+Jucg+bK7PR6VuLOdyKMKvvZ"
    "cq6585tlU9dTS2NQjt91PvzdI8f/snl3ruy6vatOfVA9TcuR1Wut453pflrC+Gy9P14C87qXPfN6hOn4Xkv12lq/mW2hvHz0y3K5GO5+c7tYScs4RbieZHFiZTl3E76VSAeN2lXaxqvTuO4wMTExMT"
    "ExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEx"
    "MTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMT"
    "ExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEx"
    "MTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMT"
    "ExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEx"
    "MTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMT"
    "ExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEx"
    "MTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMT"
    "ExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEx"
    "MTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMT"
    "ExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEx"
    "MTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMT"
    "ExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEx"
    "MTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMT"
    "ExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEx"
    "MTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMT"
    "ExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEx"
    "MTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMT"
    "ExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEx"
    "MTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMT"
    "ExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEx"
    "MTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMT"
    "ExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEx"
    "MTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMT"
    "ExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEx"
    "MTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMT"
    "ExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEx"
    "MTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMT"
    "ExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEx"
    "MTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMT"
    "ExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEx"
    "MTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMT"
    "ExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEx"
    "MTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMT"
    "ExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEx"
    "MTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMT"
    "ExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEx"
    "MTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMT"
    "ExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEx"
    "MTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMT"
    "ExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEx"
    "MTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMT"
    "ExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEx"
    "MTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMT"
    "ExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEx"
    "MTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMT"
    "ExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEx"
    "MTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMT"
    "ExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEx"
    "MTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMT"
    "ExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEx"
    "MTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMT"
    "ExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTEx"
    "MTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMT"
    "ExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTExMTG9xNTf"
    "6sc5h7e2/Pjn9P387E64zlrXB5PXuTFst2vF3F4t36/Uqrk4V297Zfm8sXLVX+/1z9uD2feNnXy/vdK5aCzcOSqFtf9q1Mq59YX5WrPQ7/1yeHw6cc7KXq19Xt/dyrcGO6erS2sXzcJVv16befT6jV"
    "rjNJ1rrzZ7vt4bX2tprdMqVNeaR42LvUL1+tZSbZ/E7zeaueXrxnTpLux7s4d7g2q3vXB5cPc81vqNQVx3euukWZg530zPZiX+5Bqn9Vp7OBmGt+E7qA6aK3Gelf5F8/CRsKkVB83r4ti185uuv/7x"
    "6y7EM+41dlcnw/TX+uAknau5uz1xjV77tFlY6zRX+j9GeI+uM109bb+tXjd24lqDnyfCvJNvDvq5iKe9vYi7jbh23E+hWTjrtwZzV7X82a1nNz+7WK8VwzJ5P/PXe7uNTntl53yzMBvnvzqpx++rg+"
    "p1qxDubq643p07Ly3MXMa9LbZrV7n27lr/11qx397duq7XLuN+5vP1QXwvd9bfr26lZ3v+a6XdbdRKM+Xa5nTE3U552CpurFTbu9vFMFydVleqw/bSx+PgxHOsx/M6aS8UK42V0/PR98bxZnftoLR9"
    "Omi+3fxpbdDObRTK73ZzWyet6fnT+m5/sbmyPGwNN6d3h3Pv1wZXuY3rxml78ewm/mVhdRMHNnfLxeagNGhMb/5U78++K203juLY3jcYfuXmdKNfGVRn2gtPp/31XvmiuTt/EnHweifSW3vQ7zZ2S+"
    "ejey2XG7tbx83C1kK71j9txDGZP+VfK8vX7eWzZu1t9Xxvd/N8p7D1fpwX3abd+uLSTZimcOpG2Czt7ZYvI8yLm4WrTmu6lCvnf778JQvz0TO6iZf3nv3S8nC/VuyOnt/au93hUvYMGnH9uzCefbdZ"
    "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"
    "mIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmI"
    "RJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJ"
    "mIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmI"
    "RJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJ"
    "mIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmI"
    "RJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJ"
    "mIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmI"
    "RJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJ"
    "mIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmI"
    "RJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJ"
    "mIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmI"
    "RJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJ"
    "mIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmI"
    "RJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJ"
    "mIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmI"
    "RJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJ"
    "mIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmI"
    "RJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJ"
    "mIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmIRJmI"
    "RJmIRJmITp/7B3r82NZOmB378KPW80s93VhUwAVYV2jCNI4kKgkIkCmACYKSlauBWARCbIJgACSMc6RmvvrkYa22vLkq2Ld61Y7YZWq7ViHeHwrLVjfxdb3T3zyl/Bz8kEQIBksQBeqtg1f0ml6iKB"
    "zF+ePJfnXPIkJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMG"
    "HChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkT"
    "JkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMG"
    "HChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkT"
    "JkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMG"
    "HChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkT"
    "JkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMG"
    "HChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkT"
    "JkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMG"
    "HChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkT"
    "JkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMG"
    "HChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkT"
    "JkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMG"
    "HChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkT"
    "JkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMG"
    "HChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkT"
    "JkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMG"
    "HChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkT"
    "JkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMG"
    "HChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkT"
    "JkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMG"
    "HChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkT"
    "JkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMG"
    "HChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkT"
    "JkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMG"
    "HChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkT"
    "JkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMG"
    "HChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkT"
    "JkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMG"
    "HChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkT"
    "JkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMG"
    "HChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkT"
    "JkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMG"
    "HChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkT"
    "JkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMG"
    "HChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkT"
    "JkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMG"
    "HChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkT"
    "JkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMG"
    "HChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkT"
    "JkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMG"
    "HChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkT"
    "JkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMG"
    "HChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkTJkyYMGHChAkT"
    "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"
    "BOUg=="
)
# 真實結果檔語料的預期判定:情況 → (當基準那一次看綠不綠, 當壞法那一次的判定(綁定名), 說明)。壞法那一次的判定用 _choice_cs_judge
# (逾時由執行核心先判,不經這支;08 兩列另註)。語料出處:.NET SDK 9.0.117、VSTest 17.12.0、xunit 2.9.3 在兩個測試專案的小方案上實跑(2026-12-05)。
_CS_TRX_EXPECT = {
    "01-green-nofilter": (True, ("Tag_Trims", "survived")),
    "03-filter-one-red": (False, ("Tag_Trims", "killed")),
    "04-filter-nomatch": (False, ("Tag_Trims", "error")),
    "05-prod-compile-error": (False, ("Tag_Trims", "compile")),
    "06-test-compile-error": (False, ("Tag_Trims", "compile")),
    "07-stackoverflow-filter": (False, ("Tag_Trims", "error")),
    "07-stackoverflow-nofilter": (False, ("Tag_Trims", "error")),
    "08-hang-kill-term": (False, ("Tag_Trims", "error")),
    "08-hang-kill-single-csproj": (False, ("Tag_Trims", "error")),
    "09-hang-blame-timeout": (False, ("Tag_Trims", "error")),
    "10-samename-existing": (True, ("Handles_Empty_Input", "survived")),
    "11-chinese-method": (True, ("折扣門檻_剛好一百元_打九折", "survived")),
    "11-displayname-by-method": (True, ("Subtotal_Sums_Lines", "survived")),
    "11-nested-method": (True, ("Nested.Subtotal_Of_Single_Line", "survived")),
    "11-theory-one-row-red": (False, ("DiscountRate_Threshold", "killed")),
    "12-own-console-quiet": (False, ("Tag_Trims", "error")),
    "12-own-results-dir": (False, ("Tag_Trims", "error")),
    "13-zhTW-red": (False, ("Tag_Trims", "killed")),
    "14-skip-static-alone": (False, ("Static_Skipped", "error")),
    "14-skip-dynamic-with-green": (False, ("Dynamic_Skipped", "error")),
    "17-mtp-vstest-env-only": (False, ("Tag_Trims", "error")),
}


def _cs_trx_real():
    import base64 as _b
    import json as _j
    import zlib as _z
    return _j.loads(_z.decompress(_b.b64decode("".join(_CS_TRX_REAL_Z))).decode("utf-8"))


def t_cs_choice_trx_corpus():
    """[CSharp選擇點回指 S15、S12、編排者補充] 拿真實的結果檔(dotnet 9 + xunit 實跑留下的 trx、主控台輸出與離開碼,原樣內嵌)對一次讀檔與判定:
    全綠、對到且紅、篩選對不到(兩份零筆)、測試主機當掉(零筆;不篩時 45 筆全過但離開碼不是 0)、測試碼編不過(離開碼 1 但留一份別的專案全過的結果檔)、
    被外面殺掉、自訂顯示名稱、參數化一筆紅、巢狀類別、中文方法名、同名方法兩個類別、被跳過、兩專案同秒檔名 [1]、指令自帶 console 記錄器(零份)、
    自帶結果資料夾(零份)、新測試平台(零份)。翻紅釘:只看離開碼判綠 → 篩選對不到與全部被跳過那兩條紅;只看結果檔 → 測試碼編不過那條紅。"""
    import base64 as _b
    m = _load_lumos_inproc()
    real = _cs_trx_real()
    row = m._CHOICE_LANGS["csharp"]
    tmp = Path(tempfile.mkdtemp(prefix="gctl-trxreal-"))
    try:
        got = {}
        for name, ent in real.items():
            d = tmp / name
            d.mkdir()
            for fn, b64 in ent["trx"].items():
                (d / fn).write_bytes(_b.b64decode(b64))
            res = m._choice_trx_read(str(d))
            bound = _CS_TRX_EXPECT[name][1][0]
            base_green = ent["rc"] == 0 and m._choice_cs_no_result(res, bound, row["profile"]) == ""   # 基準也看綁定的那支有沒有被執行(第二次找錯 M1)
            v = m._choice_cs_judge(row, bound, ent["rc"], ent["console"], res, {})
            got[name] = (res, base_green, "compile" if v[2] else v[0], v)
        check("語料:21 種情況都在、每份真實結果檔都解析得出來(每個情況讀到的份數等於內嵌的份數)",
              len(real) == 21 and all(got[n][0]["files"] == len(real[n]["trx"]) for n in real), str({n: (got[n][0]["files"], len(real[n]["trx"])) for n in real}))
        for name, (want_green, (bound, want)) in _CS_TRX_EXPECT.items():
            res, base_green, verdict, v = got[name]
            check(f"語料 {name}(離開碼 {real[name]['rc']}、{res['files']} 份、執行 {res['ran']} 筆、跳過 {res['skipped']} 筆):當基準{'綠' if want_green else '不綠'};"
                  f"當壞法那一次、綁 {bound} → {want}", base_green == want_green and verdict == want, f"{base_green} {verdict} {str(v)[:300]}")
        g = got["01-green-nofilter"][0]
        check("語料 01 全綠:兩個測試專案同一秒寫出的兩份(第二份檔名帶 [1])都讀到,合計 13 + 54 = 67 筆", g["files"] == 2 and g["ran"] == 67 and g["skipped"] == 0,
              f"{g['files']} {g['ran']}")
        r3 = got["03-filter-one-red"]
        check("語料 03 對到且紅:失敗的那筆是(Shop.Tests.LabelsTests,Tag_Trims);綁 LabelsTests.Tag_Trims 殺掉、綁 PricingTests.Tag_Trims 是弱證據",
              [(c, n) for c, n, o in r3[0]["rows"] if o == "Failed"] == [("Shop.Tests.LabelsTests", "Tag_Trims")]
              and m._choice_cs_judge(row, "LabelsTests.Tag_Trims", 1, "", r3[0], {})[0] == "killed"
              and m._choice_cs_judge(row, "PricingTests.Tag_Trims", 1, "", r3[0], {})[0] == "killed_unattributed", str(r3[0]["rows"]))
        check("語料 06 測試碼編不過:結果檔是別的專案的 13 筆全過,判定仍是壞法編不過(主控台有 LabelsTests.cs(44,36): error CS0117)",
              got["06-test-compile-error"][0]["ran"] == 13 and got["06-test-compile-error"][3][2] is True and "error CS0117" in got["06-test-compile-error"][3][1], "")
        s7 = got["07-stackoverflow-nofilter"][0]
        check("語料 07 測試主機當掉(不篩):45 + 13 筆全 Passed、綁定的 Tag_Trims 不在結果裡、離開碼 1 → 跑不出結果(不是存活、不是殺掉;第二次找錯 M1 起,原本是弱證據)",
              s7["ran"] == 58 and got["07-stackoverflow-nofilter"][2] == "error", "")
        seen = m._choice_cs_seen(got["10-samename-existing"][0])
        check("語料 10 同名:基準那次 Handles_Empty_Input 跑到三個類別(分在兩份結果檔)→ 之後只綁方法名的紅一律弱證據、訊息含改綁 `類別.方法`;綁 InventoryTests.Handles_Empty_Input 照常",
              seen.get("Handles_Empty_Input") == {"Shop.Tests2.PricingTests", "Shop.Tests.InventoryTests", "Shop.Tests.PricingTests"}
              and m._choice_cs_judge(row, "Handles_Empty_Input", 1, "", {"rows": [("Shop.Tests.InventoryTests", "Handles_Empty_Input", "Failed")], "files": 1, "ran": 1, "skipped": 0},
                                     seen)[0] == "killed_unattributed"
              and m._choice_cs_judge(row, "InventoryTests.Handles_Empty_Input", 1, "", {"rows": [("Shop.Tests.InventoryTests", "Handles_Empty_Input", "Failed")], "files": 1,
                                                                                         "ran": 1, "skipped": 0}, seen)[0] == "killed", str(seen))
        check("語料 11 自訂顯示名稱:結果檔的方法名是 Subtotal_Sums_Lines(不是顯示名稱「自訂顯示名稱: 小計加總」)",
              ("Shop.Tests.PricingTests", "Subtotal_Sums_Lines", "Passed") in got["11-displayname-by-method"][0]["rows"]
              and not any("自訂" in n for _c, n, _o in got["11-displayname-by-method"][0]["rows"]), str(got["11-displayname-by-method"][0]["rows"]))
        check("語料 11 巢狀類別:類別全名用 + 接(Shop.Tests.PricingTests+Nested)", ("Shop.Tests.PricingTests+Nested", "Subtotal_Of_Single_Line", "Passed") in got["11-nested-method"][0]["rows"],
              str(got["11-nested-method"][0]["rows"]))
        check("語料 11 中文方法名:讀得到(Shop.Tests.PricingTests,折扣門檻_剛好一百元_打九折)(檔頭有 BOM)",
              ("Shop.Tests.PricingTests", "折扣門檻_剛好一百元_打九折", "Passed") in got["11-chinese-method"][0]["rows"], str(got["11-chinese-method"][0]["rows"]))
        th = got["11-theory-one-row-red"][0]["rows"]
        check("語料 11 參數化一筆紅:四筆同一個(類別全名,方法名)、一筆 Failed → 算那支失敗", [o for c, n, o in th if n == "DiscountRate_Threshold"].count("Failed") == 1
              and len([1 for c, n, o in th if (c, n) == ("Shop.Tests.PricingTests", "DiscountRate_Threshold")]) == 4, str(th))
        sk = got["14-skip-static-alone"]
        check("語料 14 被跳過單跑(離開碼 0、Counters 的 notExecuted 是 0):自己數到 1 筆 NotExecuted、0 筆執行 → 跑不出結果,原因含綁定的測試被跳過",
              sk[0]["skipped"] == 1 and sk[0]["ran"] == 0 and sk[2] == "error" and "綁定的測試被跳過" in sk[3][1], str(sk[3]))
        check("語料 13 中文語系紅:主控台是中文(失敗!…),判定跟英文相同(殺掉)", "失敗" in real["13-zhTW-red"]["console"] and got["13-zhTW-red"][2] == "killed", "")
    finally:
        _ksp_sh.rmtree(tmp, ignore_errors=True)
