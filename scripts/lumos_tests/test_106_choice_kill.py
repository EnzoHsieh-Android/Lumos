# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_106_choice_kill:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


def t_kill_measure_singles_partial():
    """[選擇點寫回實跑問題修補 S7] 量基準「估出來量不完」時,給了 partial 就照量下一支,直到剩下的時限用掉一半才收手;不給 partial 行為不變。
    假現場:假的執行函式每量一支把假時鐘往前撥它的秒數並回綠,剩下時限 = 起始值減已撥的秒數;比例在測試裡固定成 0.5(常數日後調整不讓這支翻紅)。
    判準來源:計劃預期值表 S7 五案(手算:①量完兩支剩 3 秒、估要 6 秒,3 秒多於一半 2.5 秒照量第三支,第四支前剩 2 秒收手)。
    翻紅釘:兩道收手判斷不看 partial → ①③紅;partial 改成永遠回真 → ①量到 6 支而紅;不給 partial 也照量 → ②④紅。"""
    import types
    m = _load_lumos_inproc()
    orig, frac = m._kill_run, m._CHOICE_COV_PARTIAL_FRAC
    try:
        m._CHOICE_COV_PARTIAL_FRAC = 0.5
        for label, took, start, give, n, ret in (
                ("①六支各 1 秒、起始 5 秒、給 partial → 3 支、False", (1.0,) * 6, 5.0, True, 3, False),
                ("②同①不給 partial → 2 支、False", (1.0,) * 6, 5.0, False, 2, False),
                ("③三支 4、1、1 秒、起始 9 秒、給 partial → 3 支、True", (4.0, 1.0, 1.0), 9.0, True, 3, True),
                ("④同③不給 partial → 1 支、False", (4.0, 1.0, 1.0), 9.0, False, 1, False),
                ("⑤六支各 1 秒、起始 100 秒、給 partial → 6 支、True", (1.0,) * 6, 100.0, True, 6, True),
                # 代碼審 r1 測試席 t7:量完兩支剩 2 秒,剛好等於起始 4 秒的一半 → 不算「還多於一半」,收手(手算:估要 1×4×1.5=6 秒 > 2 秒)
                ("⑥六支各 1 秒、起始 4 秒、給 partial(剩下剛好一半)→ 2 支、False", (1.0,) * 6, 4.0, True, 2, False)):
            clock, it = [0.0], iter(took)

            def run(cmd, run_dir, cap, clock=clock, it=it, **_kw):
                t = next(it)
                clock[0] += t
                return (0, "", t, False)
            m._kill_run = run
            remaining = lambda clock=clock, start=start: start - clock[0]
            c = types.SimpleNamespace(baselines={}, floor=20.0, run_dir="/nonexistent", hk=types.SimpleNamespace(between=lambda: None),
                                      mstate={"unsure": False})
            uniq = [f"case{i}" for i in range(len(took))]
            cmd_of = {x: f"run {x}" for x in uniq}
            got = m._kill_measure_singles(c, uniq, cmd_of, remaining, partial=m._choice_cov_partial(remaining) if give else None)
            check(f"S7 {label}", len(c.baselines) == n and got is ret, f"{got} {sorted(c.baselines)}")
    finally:
        m._kill_run, m._CHOICE_COV_PARTIAL_FRAC = orig, frac


def t_choice_cov_partial_resume():
    """[選擇點寫回實跑問題修補 S8] 準備物件量覆蓋基準:多量的存得進續跑快取(資料夾拿得到、至少一支算得出快取路徑)才把「量不完也繼續量」交給量基準;
    量基準沒量完時印一行,只有多量的真的留下覆蓋資料那一種才說「再跑一次會接著量」;分析因為時間不夠不做時也印一行。
    不跑 Gradle:_KillCovBase.start 換成回假物件、_kill_measure_singles 換成記下收到的 partial 並回 False 的假函式,直接呼叫 _KillPrep._measure。
    判準來源:計劃預期值表 S8 六案。翻紅釘:不看快取資料夾就傳 partial → ③紅;不看快取路徑算不算得出 → ⑤紅;訊息不分有沒有留下覆蓋資料 → ②⑥紅;
    沒傳 partial 也說會接著量 → ③紅;分析那個出口不印 → ④紅。"""
    import contextlib
    import io
    import types
    m = _load_lumos_inproc()
    names = [f"n{i}" for i in range(5)]
    plat = "kotlin-junit"
    orig_start, orig_measure = m._KillCovBase.__dict__["start"], m._kill_measure_singles   # 從類別字典拿原本的 classmethod 物件,還原後跟原來一模一樣
    tmp = tempfile.mkdtemp(prefix="gctl-srf-cov-")

    def run(cache, nb, ng, settle=(), deadline=600.0, sig="abc123", sigs=None, tripped=False):
        seen = []
        cb = types.SimpleNamespace(got={}, kept=0, why={n: "" for n in names}, tripped=tripped, shape=None, variant="Debug", wrap=None, after=None)
        cb.cached = lambda: list(names)
        cb.cmd_of = lambda todo: {n: f"run {n}" for n in todo}
        cb.settle = lambda: list(settle)
        c = types.SimpleNamespace(plat=plat, gkey=(plat, None), module=None, pentry={"root": tmp}, baselines={}, floor=3.0, scratch=tmp)

        def fake(c_, todo, cmd_of, remaining, wrap=None, after=None, partial=None):
            seen.append(partial)
            for n in todo[:nb]:
                c_.baselines[cmd_of[n]] = (0, "", 1.0, False, False)
            for n in todo[:ng]:
                cb.got[n] = "x.exec"
                cb.kept += 1
            return False
        m._KillCovBase.start = classmethod(lambda cls, prep, c_, ns, pkgs: cb)
        m._kill_measure_singles = fake
        prep = m._KillPrep(m.time.monotonic() + deadline, {(plat, None)}, {}, None, cache=cache, blob_of={(plat, n): (sigs or {}).get(n, sig) for n in names})
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            prep._measure(c, names, [])
        return seen, err.getvalue()
    try:
        more = "再跑一次會接著量"
        seen, err = run(tmp, 3, 3)
        check("S8 ①快取資料夾有、基準與覆蓋資料各 3 支 → partial 可呼叫、講新量 3 支、還差 2 支、再跑一次會接著量",
              len(seen) == 1 and callable(seen[0]) and "這次新量 3 支" in err and "還差 2 支" in err and more in err, f"{seen} {err}")
        seen, err = run(tmp, 0, 0)
        check("S8 ②一支都沒新量成 → 講連一支都量不完、不說會接著量", "連一支都量不完" in err and more not in err, err)
        seen, err = run(None, 3, 3)
        check("S8 ③快取資料夾拿不到 → 不傳 partial、講新量 3 支、不說會接著量",
              seen == [None] and "這次新量 3 支" in err and more not in err, f"{seen} {err}")
        seen, err = run(tmp, 3, 3, settle=names[:3], deadline=1.0)
        check("S8 ④分析因為剩下時間不夠不做 → 講覆蓋分析這次沒做", "覆蓋分析這次沒做" in err, err)
        seen, err = run(tmp, 3, 3, sig=m._CHOICE_TESTS_UNKNOWN)
        check("S8 ⑤每一支都算不出快取路徑 → 不傳 partial、不說會接著量", seen == [None] and more not in err, f"{seen} {err}")
        seen, err = run(tmp, 3, 0)
        check("S8 ⑥基準記 3 支而覆蓋資料 0 支 → 講沒有留下可以沿用的覆蓋資料、不說會接著量",
              "沒有留下可以沿用的覆蓋資料" in err and more not in err, err)
        # 以下三案是代碼審 r1 測試席 t3、t6 補的
        seen, err = run(tmp, 3, 3, sigs={n: m._CHOICE_TESTS_UNKNOWN for n in names[1:]})
        check("S8 ⑦五支裡只有一支算得出快取路徑(至少一支就算)→ 照樣傳 partial、說會接著量",
              len(seen) == 1 and callable(seen[0]) and more in err, f"{seen} {err}")
        seen, err = run(tmp, 3, 3, tripped=True)
        check("S8 ⑧量了 3 支也有覆蓋資料、但覆蓋已經斷路 → 講沒有留下可以沿用的覆蓋資料、不說會接著量",
              "沒有留下可以沿用的覆蓋資料" in err and more not in err, err)
        seen, err = run(tmp, 5, 5)
        check("S8 ⑨量基準回沒量完、但清單裡五支其實都有基準了(還差 0 支)→ 不印沒量完那一行", "沒量完" not in err, err)
    finally:
        m._KillCovBase.start, m._kill_measure_singles = orig_start, orig_measure
        shutil.rmtree(tmp, ignore_errors=True)


def t_choice_points_other_rev_hint():
    """[選擇點寫回實跑問題修補 S11] choice-points 讀的版本不是目前簽出的提交時,標準錯誤多一行提醒(帳上狀態讀的是目前工作目錄的帳);
    讀的就是目前簽出的提交時不印;清單與離開碼不因為這一行改變。
    假 Kotlin 專案:主線一個提交、功能分支上 A(基底)→ B → C(HEAD),另一條分支 other 停在 B。
    判準來源:計劃預期值表 S11 四案;「跟沒有提示時相同」用同一個範圍在簽出 B 時再跑一次對照(那次不該有提示)。
    翻紅釘:拿掉提醒 → ①③紅;不比對就一律印 → ②④與對照那次紅;提醒印到標準輸出 → 「清單相同」紅。"""
    hint = "被讀版本不是目前簽出的提交"
    body = lambda n: _choice_wrap("".join(f"        step{i}(count)\n" for i in range(n)))
    root = _sit_repo({_CHOICE_MAIN: body(1)}, {_CHOICE_MAIN: body(2)})

    def g(*a):
        return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True)
    g("branch", "other")
    (root / _CHOICE_MAIN).write_text(body(3), encoding="utf-8")
    g("commit", "-qam", "c")
    fake = _choice_fake_sg({})
    env = dict(_os_mod.environ)
    env["PATH"] = str(fake)
    env["LUMOS_KT_CATALOG"] = str(_choice_real_cat())

    def cli(*args):
        return subprocess.run([sys.executable, GRAPHCTL, "choice-points", *args, "--repo", str(root)], capture_output=True, text=True, env=env, cwd=str(root))
    try:
        r1 = cli("--diff", "HEAD~2..HEAD~1")
        check("S11 ①--diff A..B(B 不是簽出的提交)→ 有提醒、rc 0", r1.returncode == 0 and hint in r1.stderr and hint not in r1.stdout,
              f"{r1.returncode} {r1.stderr[-300:]}")
        r2 = cli("--diff", "HEAD~2..HEAD")
        check("S11 ②--diff A..C(C 就是簽出的提交)→ 沒有提醒", r2.returncode == 0 and hint not in r2.stderr, f"{r2.returncode} {r2.stderr[-300:]}")
        r3 = cli("--branch", "other")
        check("S11 ③--branch other(停在 B)→ 有提醒", r3.returncode == 0 and hint in r3.stderr, f"{r3.returncode} {r3.stderr[-300:]}")
        r4 = cli()
        check("S11 ④站在功能分支不帶參數 → 沒有提醒", r4.returncode == 0 and hint not in r4.stderr, f"{r4.returncode} {r4.stderr[-300:]}")
        b = g("rev-parse", "HEAD~1").stdout.strip()
        a = g("rev-parse", "HEAD~2").stdout.strip()
        g("checkout", "-q", "--detach", b)
        r5 = cli("--diff", f"{a}..{b}")
        check("S11 對照:簽出 B 再跑同一個範圍 → 沒有提醒,標準輸出與離開碼跟①相同",
              hint not in r5.stderr and r5.returncode == r1.returncode and r5.stdout == r1.stdout and "改到的行 1" in r1.stdout,
              f"{r5.returncode} {r5.stdout[-300:]} | {r1.stdout[-300:]}")
    finally:
        shutil.rmtree(root, ignore_errors=True)
        shutil.rmtree(fake, ignore_errors=True)


def t_choice_kill_merge_signal_race():
    """[代碼審 code-選擇點變異加速 r1 正確性 #2、資源 #1、通才 #4] 第一個訊號落在「看停止旗標」之後、合併程序登記進 _KILL_RUN_LIVE 之前:回呼收不到它,
    合併呼叫會跑完整段。修法:登記之後再看一次 interrupted,是就當場收掉(用 pthread_sigmask 包 Popen 不可靠,Python 文件與 bpo-1975)。
    做法照正確性席 race.py:合併基準在 _choice_merge_clear 裡觸發 on_signal;合併快篩在算逾時上限(_choice_merge_screen_cap,看停止旗標之後、開跑之前的最後一步)裡觸發
    ——快篩的清理移到套壞法之前(看停止旗標之前)以後,在清理裡觸發會先被停止旗標攔下、測不到這段。判準:合併基準與快篩兩處都當場收掉(假 Gradle 睡 60 秒,這次呼叫很快結束、沒有 end)。
    翻紅釘:登記後不再看 → 等到 60 秒逾時而紅。"""
    m = _load_lumos_inproc()
    one = "alphaCase,bravoCase,charlieCase"
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    roots = []
    try:
        for label, beh, hook, state in (("合併基準", {"__merge__": {"base": "hang"}}, "_choice_merge_clear", "base"),
                                        ("合併快篩", {"__merge__": {"1": "hang"}}, "_choice_merge_screen_cap", "1")):
            root, fake = _ckm_repo(2, beh)
            roots += [root, fake]
            log = tmp / f"{state}.log"
            mg = m._KillMerge(_ckm_time.monotonic() + 600)
            orig, n = getattr(m, hook), [0]

            def fire(*a, n=n, mg=mg, orig=orig):
                n[0] += 1
                if n[0] == 1:
                    mg.on_signal()   # 真實處理器做的事;這時合併程序還沒登記
                return orig(*a)
            setattr(m, hook, fire)
            t0 = _ckm_time.time()
            try:
                _rc, _o, err = _ckm_inproc(root, fake, lambda mm, mg=mg, root=root: mm.cmd_guard_kill(
                    mm.Env(Path(root) / _KSP_V), "Projects/選擇_計劃", recipes_override=_ckm_recipes([1, 2]), source="choice-kill",
                    stop_group_on=mm._CHOICE_STOP_ON, on_row=lambda _r: None, should_stop=lambda: mg.interrupted, merge=mg), log=log, floor="60")
            finally:
                setattr(m, hook, orig)
            secs = _ckm_time.time() - t0
            rows = _ck_log(log)
            # 當場收掉時假 Gradle 常常連 start 都來不及寫;判準是這次呼叫沒等那 60 秒、合併那次沒有跑完(沒有 end)
            # wall-ok 逾時 正常3 壞了60:登記後不再看旗標會等合併程序掛滿 60 秒的逾時下限
            check(f"r1 正確性 #2 {label}:訊號在看旗標之後、登記之前 → 登記後當場收掉(不等 60 秒、沒有 end)", secs < 30
                  and [one, state, "end"] not in rows, f"{secs:.1f}s {rows}\n{err[-300:]}")
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_kill_merge_screen_cap():
    """[代碼審 code-選擇點變異加速 r1 資源 #2、邊界 #3] 快篩逾時上限 = min(max(合併基準耗時 × 5, 下限), max(剩下的總時限, 1))。判準:基準 10、下限 20、剩 1000 → 50;
    剩 30 → 30;剩負數 → 1;基準 2 → 20(下限)。端到端:合併基準耗時大於下限時,一個耗時介於下限與基準 × 5 之間的快篩要通過(judged merged)。
    翻紅釘:上限只用下限或乘數改 1 → 那次快篩逾時、交逐支(judged single)而紅;不取剩下時限 → 30 那案紅。"""
    m = _load_lumos_inproc()
    check("r1 資源 #2 基準 10、下限 20、剩 1000 → 50", m._choice_merge_screen_cap(10.0, 20.0, 1000.0) == 50.0)
    check("r1 資源 #2 剩 30 → 30(不超過剩下的總時限)", m._choice_merge_screen_cap(10.0, 20.0, 30.0) == 30.0)
    check("r1 資源 #2 剩負數 → 1", m._choice_merge_screen_cap(10.0, 20.0, -5.0) == 1.0)
    check("r1 資源 #2 基準 2、下限 20 → 20", m._choice_merge_screen_cap(2.0, 20.0, 1000.0) == 20.0)
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    root = fake = None
    try:
        log = tmp / "run.log"
        root, fake = _ckm_repo(2, {"__base_sleep__": 1, "__msleep__": {"base": 1.5, "1": 4}})
        r = _ck_run(root, fake, runlog=log, floor="1")
        ph = _ckm_phase(_ckm_calls(log))
        e1 = _ck_by_file(_ck_gov(root, kind="choice-kill")).get(_ck_fp(1, 2), {})
        check("r1 邊界 #3 合併基準約 1.5 秒(大於下限 1)、快篩 4 秒(介於下限與基準 × 5)→ 快篩通過、judged merged", ph.get("1") == ["alphaCase,bravoCase,charlieCase"]
              and e1.get("judged") == "merged", f"{ph} {e1}\n{r.stderr[-300:]}")
    finally:
        _ck_cleanup(root, fake, tmp)


def t_choice_kill_merge_cap_wiring():
    """[代碼審 code-選擇點變異加速 r2 通才 #1、r3 通才 #1、邊界 #1、r4 邊界 #2、整合 #1] 合併基準與合併快篩兩個呼叫端都要把剩下的總時限傳進逾時上限。
    只測上限的純函式時,呼叫端改回不帶剩下時限的寫法照綠;靠真實睡眠觀察程序被收掉的端到端案例在負載下隨機紅(r3 重現:並行四份三份紅)。
    做法(業界 spy 斷言傳入的逾時參數,不等真實時間):攔下 _kill_run、照樣呼叫真的,記下帶合併標記那幾次收到的逾時值。
    情境一:下限 300、總時限 60 秒、假 Gradle 不睡、三支都過 → 一次合併基準加兩個壞法的快篩,三次收到的逾時都 ≤ 60(下限 300 不得穿過剩下時限);
    `--json` 輸出的存活列不帶 judged(判法只在收尾算一份;on_row 與 result_out 照欄位白名單另組列,碰不到,只有 --json 會把結果列整列吐出)。
    情境二:量完三支單支基準後剩下時限變成 -5 秒 → 合併基準收到的上限是保底 1 秒,不是負數。
    翻紅釘:合併基準呼叫端改成不帶剩下時限(例 1e9)→ 情境一第一次超過 60 而紅;快篩呼叫端改回 max(基準 × 5, 下限) → 後兩次 300 而紅;
    合併基準拿掉 max(…, 1) → 情境二收到 -5 而紅;合併交出的結果列加帶 judged → 情境一 --json 那條紅。"""
    import json
    m = _load_lumos_inproc()
    orig = m._kill_run
    seen, singles = [], [0]

    def spy(cmd, cwd, timeout, *a, **kw):
        if kw.get("merge") is not None:
            seen.append(timeout)
        else:
            singles[0] += 1
        return orig(cmd, cwd, timeout, *a, **kw)

    def run(mg, as_json=False):
        tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
        root = fake = None
        try:
            root, fake = _ckm_repo(2, {})
            m._kill_run = spy
            return _ckm_inproc(root, fake, lambda mm: mm.cmd_guard_kill(
                mm.Env(Path(root) / _KSP_V), "Projects/選擇_計劃", as_json=as_json, recipes_override=_ckm_recipes([1, 2]), source="choice-kill",
                stop_group_on=mm._CHOICE_STOP_ON, on_row=lambda _r: None, should_stop=lambda: False, merge=mg), log=tmp / "run.log", floor="300")
        finally:
            m._kill_run = orig
            _ck_cleanup(root, fake, tmp)
    _rc, out, _err = run(m._KillMerge(_ckm_time.monotonic() + 60), as_json=True)
    try:
        rows = json.loads(out.strip().splitlines()[-1])["results"]
    except (ValueError, IndexError, KeyError):
        rows = []
    check("r3 合併基準與兩個快篩各呼叫一次(帶合併標記的呼叫有三次)", len(seen) == 3, str(seen))
    check("r3 邊界 #1 合併基準收到的逾時 ≤ 剩下總時限 60(下限 300 不得穿過)", bool(seen) and 1.0 <= seen[0] <= 60.0, str(seen))
    check("r2 通才 #1 兩個快篩收到的逾時都 ≤ 剩下總時限 60", len(seen) == 3 and all(1.0 <= t <= 60.0 for t in seen[1:]), str(seen))
    check("r4 整合 #1 合併開著時 --json 輸出的存活列不帶 judged(判法只在收尾算一份)",
          any(r.get("verdict") == "survived" for r in rows) and not any("judged" in r for r in rows), str(rows)[:400])
    seen.clear()
    singles[0] = 0
    mg = m._KillMerge(_ckm_time.monotonic() + 600)
    mg.remaining = lambda: 60.0 if singles[0] < 3 else -5.0
    run(mg)
    check("r4 邊界 #2 量完單支基準後剩下時限 -5 秒 → 合併基準收到的上限是保底 1 秒", bool(seen) and seen[0] == 1.0, str(seen))


def t_choice_kill_merge_edges():
    """[代碼審 code-選擇點變異加速 r1 邊界 #1 #4 #5] 卡線:每檔都不超過單檔上限、合計超過合計上限 → 沒跑乾淨;單檔剛好等於上限不算超過;rc 127 不算被系統收掉、
    rc 128 算;剩下時限剛好等於「支數 × 單價 × 1.5」照合併;量基準中途總時限到(不是訊號)→ 下一支基準不跑、不交列。上限常數縮小來測同一個比較式(省寫 64 MiB)。
    翻紅釘:拿掉合計條件 → 合計那案通過而紅;> 改 >= → 剛好等於那案紅;128 改 129 或 127 也算 → 那兩案紅;< 改 <= → 剛好等於門檻那案紅;基準之間不看停止旗標 → 第三支跑了而紅。"""
    import types
    m = _load_lumos_inproc()
    tq = m._secev_tq()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    saved = (m._CHOICE_MERGE_FILE_MAX, m._CHOICE_MERGE_TOTAL_MAX)
    names = ["aCase", "bCase", "cCase"]

    def put(size):
        for p in tmp.glob("*.xml"):
            p.unlink()
        for n in names:
            head = f'<testsuite name="x" tests="1"><testcase classname="x.T" name="{n}"/><system-out>'
            tail = "</system-out></testsuite>"
            (tmp / f"TEST-{n}.xml").write_text(head + "x" * (size - len(head) - len(tail)) + tail, encoding="utf-8")
    try:
        m._CHOICE_MERGE_FILE_MAX, m._CHOICE_MERGE_TOTAL_MAX = 1000, 2500
        put(900)
        got = m._choice_merge_classify(0, "", False, str(tmp), names, tq)
        check("r1 邊界 #1 三檔各 900(不超單檔 1000)、合計 2700(超過 2500)→ 沒跑乾淨、計斷路器", got[0] == "unclean" and got[2] is True, str(got))
        m._CHOICE_MERGE_TOTAL_MAX = 3000
        put(1000)
        got = m._choice_merge_classify(0, "", False, str(tmp), names, tq)
        check("r1 邊界 #4 單檔剛好等於上限、合計剛好等於上限 → 不算超過(通過)", got[0] == "pass", str(got))
        for rc, want in ((127, ("unclean", "rc 不是 0", False)), (128, ("unclean", "被系統收掉", True))):
            got = m._choice_merge_classify(rc, "", False, str(tmp), names, tq)
            check(f"r1 邊界 #4 rc {rc} → {want[1]}", got == want, str(got))
    finally:
        m._CHOICE_MERGE_FILE_MAX, m._CHOICE_MERGE_TOTAL_MAX = saved
        _ck_cleanup(tmp)
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    try:
        base = dict(plat="app", gkey=("app", None), module=None, run_cmd="./gradlew :app:testDebugUnitTest --tests '*{method}'", flaky=False, node_dirty=False, coll_cache={},
                    pentry={"root": str(tmp), "profile": {"name_filter": "ident"}, "profile_name": "kotlin-junit"}, run_dir=str(tmp), wt=str(tmp),
                    baselines={})
        for rem, ok in ((45.0, True), (44.99, False)):
            mg = m._KillMerge(0)
            mg.remaining = lambda rem=rem: rem
            got = m._kill_merge_ready(mg, types.SimpleNamespace(**base), names)
            check(f"r1 邊界 #4 三支、剩 {rem} 秒(門檻 45)→ {'合併' if ok else '不合併'}", (got is not None) == ok, str(got))
    finally:
        _ck_cleanup(tmp)
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    root, fake = _ckm_repo(2, {"__base_sleep__": 2}, tests=_CKM_TESTS + ("deltaCase",))
    try:
        log, rows = tmp / "run.log", []

        def fn(mm):
            stop_at = _ckm_time.monotonic() + 3
            return mm.cmd_guard_kill(mm.Env(Path(root) / _KSP_V), "Projects/選擇_計劃", recipes_override=_ckm_recipes([1, 2], tests=_CKM_TESTS + ("deltaCase",)),
                                     source="choice-kill", stop_group_on=mm._CHOICE_STOP_ON, on_row=rows.append,
                                     should_stop=lambda: _ckm_time.monotonic() >= stop_at, merge=mm._KillMerge(_ckm_time.monotonic() + 600))
        _ckm_inproc(root, fake, fn, log=log)
        calls = _ckm_calls(log)
        check("r1 邊界 #5 量基準中途總時限到 → 量完那支就停:第三支(charlieCase)基準沒跑、沒有壞法呼叫、不交列",
              ("bravoCase", "base") in calls and ("charlieCase", "base") not in calls and not _ckm_phase(calls) and rows == [], f"{calls} {rows}")
    finally:
        _ck_cleanup(root, fake, tmp)


def t_choice_kill_merge_no_lane_chunk():
    """[代碼審 code-選擇點變異加速 r1 通才 #2] 某個壞法的配方沒有任何一支在合併道裡(那幾支單支基準全紅)→ 不套壞法、不開快篩,直接交逐支流程;
    judged 不記 merged(這個壞法不進快篩判存活的集合)。判準來源:通才席重現(原本白跑一次快篩、還把它記成合併判)。
    翻紅釘:不先看合併道 → 壞法 2 多一次合併呼叫、進了存活集合而紅。"""
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    root, fake = _ckm_repo(2, {"charlieCase": {"base_red": True}})
    try:
        log, rows = tmp / "run.log", []
        mg = m._KillMerge(_ckm_time.monotonic() + 600)
        recs = _ckm_recipes([1]) + _ckm_recipes([2], tests=("charlieCase",))
        _ckm_inproc(root, fake, lambda mm: mm.cmd_guard_kill(
            mm.Env(Path(root) / _KSP_V), "Projects/選擇_計劃", recipes_override=recs, source="choice-kill", stop_group_on=mm._CHOICE_STOP_ON,
            on_row=rows.append, should_stop=lambda: False, merge=mg), log=log)
        calls = _ckm_calls(log)
        g2 = [r["verdict"] for r in rows if r.get("group") == "g2"]
        check("r1 通才 #2 壞法 2 只配 charlieCase(基準紅、不在合併道)→ 沒有合併呼叫、照逐支交 abort", ("alphaCase,bravoCase", "2") not in calls
              and g2 == ["abort"], f"{calls} {rows}")
        check("r1 通才 #2 壞法 2 不進快篩判存活的集合(judged 不會是 merged);壞法 1 照進", "g2" not in mg.survived.get(("kotlin-junit", None), set())
              and "g1" in mg.survived.get(("kotlin-junit", None), set()), str(mg.survived))
    finally:
        _ck_cleanup(root, fake, tmp)


# ── 選擇點變異加速第二段(Projects/選擇點變異加速第二段_計劃):先跑紅的、一個壞法也合併、不合併與沒跑乾淨的原因 ──
# 判準來源:計劃〈預期值表〉S1–S4、S7–S10 各列(輸入照抄、預期照抄;S6 是 manual)。假 Gradle 同上(_CKM_GRADLE),另加 __mfail__
# (合併呼叫裡哪幾支紅,跟單支不同的那幾案)與 __merge_by__(照這次帶的測試名指定合併呼叫的怪樣子)。
_CKM_T4 = ("alphaCase", "bravoCase", "charlieCase", "deltaCase")


def _ckm_pair(n, beh, tests=_CKM_TESTS, tmp=None, floor="3", args=(), tag="p"):
    """同一份 beh 各跑一次合併與 --no-merge(各自的臨時 repo,同時跑)→ ({"merge": (壞法階段, {fp: 事件}, run 事件, 結果), "single": …}, 要清的路徑)。"""
    roots, jobs, got = [], [], {}
    for label, extra in (("merge", ()), ("single", ("--no-merge",))):
        root, fake = _ckm_repo(n, beh, tests=tests)
        roots += [root, fake]
        jobs.append((label, root, fake, (*args, *extra), tmp / f"{tag}-{label}.log"))
    rs = _ckm_run_many([(rt, fk, a, lg, floor, {}) for _l, rt, fk, a, lg in jobs])
    for (label, rt, _fk, _a, lg), r in zip(jobs, rs):
        got[label] = (_ckm_phase(_ckm_calls(lg)), _ck_by_file(_ck_gov(rt, kind="choice-kill")), _ck_gov(rt, kind="run"), r)
    return got, roots


def t_choice_kill_merge_failed_first():
    """[選擇點變異加速第二段 S1、S2] 合併快篩有失敗 → 逐支先跑合併失敗名單裡的(彼此照原排序)、再照原排序跑其餘;誰殺掉照單支結果。
    S1 五案(守 a、b、c、d;名單 c、d,或第四、五案名單 c):一 c 紅 → 只跑 c、killed by c;二 c 不紅 d 紅 → c、d,killed by d;
    三 c、d 都不紅、b 紅 → c、d、a、b,killed by b(跟 --no-merge 同);四 a 單支逾時、c 紅 → killed by c(--no-merge 跑不出結果);
    五 c 單支逾時、a 紅 → 跑不出結果(--no-merge killed by a);五案都不是 survived。
    S2 三案(名單在前一個壞法已算過):合併編不過、合併逾時、有失敗但失敗的名字對不到合併道 → 照 a、b、c 原順序,跟 --no-merge 相同。
    判準來源:計劃預期值表 S1、S2。翻紅釘:不排序 → 一、二、四、五案的呼叫順序紅;名單不清 → S2 三案沿用上一個壞法的名單而紅;
    名單裡的先後不照原排序 → 二案先跑 d 而紅;排序後不接其餘 → 三案缺 a、b 而紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    roots = []
    a, b, c, d = _CKM_T4
    one4 = ",".join(_CKM_T4)
    try:
        beh = {a: {"kill": [5], "hang": [4]}, b: {"kill": [3]}, c: {"kill": [1, 4], "hang": [5]}, d: {"kill": [1, 2]},
               "__mfail__": {"2": [d, c], "3": [c, d], "5": [c]}}
        got, rts = _ckm_pair(5, beh, tests=_CKM_T4, tmp=tmp)
        roots += rts
        (ph, evs, _runs, r), (ph2, evs2, _runs2, _r2) = got["merge"], got["single"]
        want = {"1": [one4, c], "2": [one4, c, d], "3": [one4, c, d, a, b], "4": [one4, c], "5": [one4, c]}
        verdicts = {1: ("killed", f"kotlin-junit:{c}"), 2: ("killed", f"kotlin-junit:{d}"), 3: ("killed", f"kotlin-junit:{b}"),
                    4: ("killed", f"kotlin-junit:{c}"), 5: ("no_result", "")}
        single = {3: ("killed", f"kotlin-junit:{b}"), 4: ("no_result", ""), 5: ("killed", f"kotlin-junit:{a}")}   # --no-merge 照原順序的判定
        for i in range(1, 6):
            e, e2 = evs.get(_ck_fp(i, 5), {}), evs2.get(_ck_fp(i, 5), {})
            check(f"S1 案 {i}:合併後逐支依序 {want[str(i)][1:]}", ph.get(str(i)) == want[str(i)], f"{ph.get(str(i))}\n{r.stderr[-300:]}")
            check(f"S1 案 {i}:判定 {verdicts[i]}、不是 survived", (e.get("verdict"), e.get("killing_test")) == verdicts[i], str(e))
            if single.get(i):
                check(f"S1 案 {i}:--no-merge 判定 {single[i]}", (e2.get("verdict"), e2.get("killing_test")) == single[i], str(e2))
        check("S1 案 4:--no-merge 跑不出結果的原因是壞版測試跑超過時限、合併版不是", str(evs2.get(_ck_fp(4, 5), {}).get("reason", "")).startswith("壞版測試跑超過時限"))
        check("S1 案 5:合併版跑不出結果的原因是壞版測試跑超過時限", str(evs.get(_ck_fp(5, 5), {}).get("reason", "")).startswith("壞版測試跑超過時限"))
        # S2:壞法 1 的名單是 c(之後三個壞法都要照原順序;名單沒清就會沿用 c 先跑)
        beh = {c: {"kill": [1, 2, 3, 4]}, "__merge__": {"2": "compile", "3": "hang"}, "__mfail__": {"4": ["zuluCase"]}}
        got, rts = _ckm_pair(4, beh, tmp=tmp, tag="s2")
        roots += rts
        (ph, evs, _runs, r), (ph2, evs2, _runs2, _r2) = got["merge"], got["single"]
        one = ",".join(_CKM_TESTS)
        check("S2 對照:壞法 1 名單 c → 合併後只跑 c", ph.get("1") == [one, c], f"{ph}\n{r.stderr[-300:]}")
        for i, label in ((2, "合併編不過"), (3, "合併逾時"), (4, "有失敗但名字對不到合併道")):
            check(f"S2 {label}:合併後照 a、b、c 原順序、跟 --no-merge 相同", ph.get(str(i)) == [one, a, b, c] and ph.get(str(i))[1:] == ph2.get(str(i)),
                  f"{ph.get(str(i))} {ph2.get(str(i))}")
            e, e2 = evs.get(_ck_fp(i, 4), {}), evs2.get(_ck_fp(i, 4), {})
            check(f"S2 {label}:判定跟 --no-merge 相同", (e.get("verdict"), e.get("killing_test")) == (e2.get("verdict"), e2.get("killing_test"))
                  == ("killed", f"kotlin-junit:{c}"), f"{e}\n{e2}")
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_kill_merge_single_mutant():
    """[選擇點變異加速第二段 S3] 這次只跑一個壞法(--only)、時限夠量齊 → 量齊 3 支單支基準、1 次合併基準、1 次快篩;快篩通過 → survived、judged merged、
    壞法階段 Gradle 只 1 次。判準來源:計劃預期值表 S3(--only f.kt:12、守 3 支、時限 1800 秒、壞法讓 3 支都綠)。
    翻紅釘:留著「壞法少於 2 個不合併」→ 沒有合併基準、壞法階段 3 次而紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    root = fake = None
    one = ",".join(_CKM_TESTS)
    try:
        log = tmp / "run.log"
        root, fake = _ckm_repo(2, {})
        r = _ck_run(root, fake, "--only", _ck_loc(1), runlog=log)
        calls = _ckm_calls(log)
        check("S3 量 3 支單支基準、1 次合併基準、1 次快篩(依序)", calls == [(t, "base") for t in _CKM_TESTS] + [(one, "base"), (one, "1")], f"{calls}\n{r.stderr[-300:]}")
        evs = _ck_gov(root, kind="choice-kill")
        check("S3 survived、judged merged、只記這一個壞法", [(e.get("fp"), e.get("verdict"), e.get("judged")) for e in evs] == [(_ck_fp(1, 2), "survived", "merged")],
              str(evs)[:400])
    finally:
        _ck_cleanup(root, fake, tmp)


def t_choice_kill_merge_unclean_reasons():
    """[選擇點變異加速第二段 S4] 平台 kotlin 合併快篩連續 4 次逾時、第 5 次結果檔超過大小上限 → 跳開那行印「最後一次:結果檔超過大小上限」、
    run 的 merge_unclean 是 {kotlin: {逾時: 4, 結果檔超過大小上限: 1}};快篩某支對不到完整名(不計斷路器)→ merge_unclean {};都乾淨 → {}。
    判準來源:計劃預期值表 S4 三案。翻紅釘:不帶原因進斷路器 → 計數那條紅;對不到也計 → 第二案紅;沒有就不寫欄位 → 第三案紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    roots = []
    cfg = {"platforms": {"kotlin": {"profile": "kotlin-junit", "root": ".", "run_cmd": _CKM_CMD}}, "default_platform": "kotlin"}
    try:
        cases = (("4 次逾時加 1 次超過上限", 5, {"__merge__": {"1": "hang", "2": "hang", "3": "hang", "4": "hang", "5": "big"}, "alphaCase": {"kill": [1, 2, 3, 4, 5]}}),
                 ("某支對不到", 2, {"__merge__": {"1": "misname"}, "alphaCase": {"kill": [1]}}),
                 ("都乾淨", 2, {}))
        jobs = []
        for i, (_label, n, beh) in enumerate(cases):
            root, fake = _ckm_repo(n, beh, config=cfg)
            roots += [root, fake]
            jobs.append((root, fake, (), tmp / f"{i}.log", "2", {}))
        rs = _ckm_run_many(jobs)
        want = ({"kotlin": {"逾時": 4, "結果檔超過大小上限": 1}}, {}, {})
        for (label, _n, _beh), job, r, w in zip(cases, jobs, rs, want):
            runs = _ck_gov(job[0], kind="run")
            check(f"S4 {label}:run 的 merge_unclean 是 {w}", runs and runs[-1].get("merge_unclean") == w, f"{runs}\n{r.stderr[-400:]}")
        check("S4 跳開那行印出最後一次的原因", "合併連續 5 次沒跑乾淨(最後一次:結果檔超過大小上限)" in rs[0].stderr, rs[0].stderr[-400:])
        runs0 = _ck_gov(jobs[0][0], kind="run")
        check("代碼審 code-選擇點變異加速第二段 r1 a1 斷路器跳開不算進 run 的 merge_off(另有 merge_tripped)", runs0 and runs0[-1].get("merge_off") == {}
              and runs0[-1].get("merge_tripped") is True, str(runs0)[-300:])
    finally:
        _ck_cleanup(*roots, tmp)


def _ckm_gov_ck(m, root):
    """在 root 跑 gov --stats,攔下交給 _render_gov_choice 的列 → [列…](choice-kill 帳的 ck 投影在每列的 "ck")。"""
    import contextlib
    import io
    seen = []
    saved = m._render_gov_choice
    m._render_gov_choice = lambda rows: seen.extend(rows)
    o_cwd = _os_mod.getcwd()
    try:
        _os_mod.chdir(root)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            m.cmd_gov(m.Env(Path(root) / _KSP_V), stats=True)
    finally:
        _os_mod.chdir(o_cwd)
        m._render_gov_choice = saved
    return [rw for rw in seen if rw.get("gate") == "choice-kill"]


def t_choice_merge_stray_empty_suite():
    """[選擇點存活回指 第一段放行後實測 2026-11-26] Gradle 會把背景執行緒在測試類別跑完之後印的輸出(例:Robolectric 的 CloseGuard 警告)歸到一個
    沒有案例的空殼結果檔(tests="0"、時間戳 1970):合併呼叫裡同時有別的結果檔讀到案例時,這種空殼檔不算沒跑乾淨(每支目標測試照樣要在結果裡恰好對到一筆);
    只有空殼檔 → 照舊「結果檔讀不出來(zero_cases)」;空殼檔宣告 errors 或 failures 不是 0、或裡面有 error、failure 元素 → 照舊拒收。
    判準來源:實驗專案合併基準的現場(TEST-...SettlementRepositoryTest.xml 只有 system-err)。翻紅釘:空殼檔照舊拒收 → 第一案紅;
    只有空殼也放行 → 第二案紅;帶錯誤的空殼也略過 → 後兩案紅。"""
    m = _load_lumos_inproc()
    tq = m._secev_tq()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    ok = '<testsuite name="p.A" tests="1" failures="0" errors="0"><testcase classname="p.A" name="aCase"/></testsuite>'
    ghost = ('<?xml version="1.0" encoding="UTF-8"?><testsuite name="p.B" tests="0" skipped="0" failures="0" errors="0" timestamp="1970-01-01T00:00:00Z" time="0.0">'
             '<properties/><system-out><![CDATA[]]></system-out><system-err><![CDATA[System.logW: CloseGuard]]></system-err></testsuite>')

    def put(files):
        for x in tmp.glob("*.xml"):
            x.unlink()
        for name, body in files.items():
            (tmp / name).write_text(body, encoding="utf-8")
        return m._choice_merge_facts(str(tmp), tq)
    try:
        facts, why = put({"TEST-p.A.xml": ok, "TEST-p.B.xml": ghost})
        check("實測 正常結果檔 + 空殼檔 → 讀到 aCase、不算沒跑乾淨", why is None and [m._choice_merge_fullname(c) for c in facts] == ["p.A.aCase"], f"{facts} {why}")
        check("實測 正常 + 空殼 → 合併判讀照常 pass", m._choice_merge_classify(0, "", False, str(tmp), ["aCase"], tq)[0] == "pass")
        _f, why = put({"TEST-p.B.xml": ghost})
        check("實測 只有空殼檔 → 照舊 zero_cases", why == "結果檔讀不出來(zero_cases)", str(why))
        _f, why = put({"TEST-p.A.xml": ok, "TEST-p.B.xml": ghost.replace('errors="0"', 'errors="1"')})
        check("實測 空殼檔宣告 errors=1 → 照舊拒收", why == "結果檔讀不出來(zero_cases)", str(why))
        _f, why = put({"TEST-p.A.xml": ok, "TEST-p.B.xml": ghost.replace("<properties/>", '<properties/><error message="init" type="X"/>')})
        check("實測 空殼檔裡有 error 元素 → 照舊拒收", why == "結果檔讀不出來(zero_cases)", str(why))
    finally:
        _ck_cleanup(tmp)


def t_choice_kill_merge_unclean_code():
    """[選擇點變異加速第三段 S4] 快篩結果檔是零個案例的 JUnit 檔 → 沒跑乾淨的原因是「結果檔讀不出來(zero_cases)」,run 的 merge_unclean 用這個鍵,
    那個壞法那筆帳帶 merge_why {kotlin: 結果檔讀不出來(zero_cases)};快篩通過的壞法那筆不帶 merge_why;讀沒有 merge_why、merge_trips、merge_reopen
    的舊帳 → gov 的 ck 讀成空字典。判準來源:第三段計劃預期值表 S4。翻紅釘:原因不帶代碼 → 原因那兩條紅;沒記 merge_why → 帳那條紅;
    乾淨的也記 → 對照那條紅;gov 少欄 → 舊帳那條紅。"""
    import json as _j
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    roots = []
    cfg = {"platforms": {"kotlin": {"profile": "kotlin-junit", "root": ".", "run_cmd": _CKM_CMD}}, "default_platform": "kotlin"}
    why = "結果檔讀不出來(zero_cases)"
    try:
        root, fake = _ckm_repo(2, {"__merge__": {"1": "zero"}, "alphaCase": {"kill": [1]}}, config=cfg)
        roots += [root, fake]
        r = _ckm_run_many([(root, fake, (), tmp / "0.log", "2", {})])[0]
        runs = _ck_gov(root, kind="run")
        check("S4 run 的 merge_unclean 用帶代碼的鍵", runs and runs[-1].get("merge_unclean") == {"kotlin": {why: 1}}, f"{runs}\n{r.stderr[-400:]}")
        evs = _ck_by_file(_ck_gov(root, kind="choice-kill"))
        e1, e2 = evs.get(_ck_fp(1, 2), {}), evs.get(_ck_fp(2, 2), {})
        check("S4 壞法 1 那筆帶 merge_why {kotlin: 結果檔讀不出來(zero_cases)}", e1.get("merge_why") == {"kotlin": why}, str(e1)[:500])
        check("S4 ★對照★ 壞法 2 快篩通過 → 那筆不帶 merge_why", "merge_why" not in e2 and e2.get("merge_kind") == {"kotlin": "pass"}, str(e2)[:500])
        # 舊帳:拿掉新欄後 gov 讀成空字典
        p = Path(root) / "docs" / ".governance-log.jsonl"
        old = dict(e1, token="0" * 16, fp="9" * 16)
        old.pop("merge_why", None)
        old_run = dict(runs[-1], token="1" * 16, run_id="oldrun")
        for k in ("merge_trips", "merge_reopen"):
            old_run.pop(k, None)
        with open(p, "a", encoding="utf-8") as fh:
            fh.write(_j.dumps(old, ensure_ascii=False) + "\n" + _j.dumps(old_run, ensure_ascii=False) + "\n")
        m = _load_lumos_inproc()
        rows = _ckm_gov_ck(m, root)
        ck = {(rw.get("ck") or {}).get("fp"): rw.get("ck") or {} for rw in rows if rw.get("kind") == "choice-kill"}
        check("S4 gov 讀帳:新帳 ck 帶 merge_why", ck.get(_ck_fp(1, 2), {}).get("merge_why") == {"kotlin": why}, str(ck)[:400])
        check("S4 gov 讀帳:缺 merge_why 的舊帳讀成空字典", ck.get("9" * 16, {}).get("merge_why") == {}, str(ck.get("9" * 16)))
        rck = [rw.get("ck") or {} for rw in rows if rw.get("kind") == "run"]
        check("S4 gov 讀帳:缺 merge_trips、merge_reopen 的舊 run 帳讀成空字典", rck and rck[-1].get("merge_trips") == {} and rck[-1].get("merge_reopen") == {},
              str(rck[-1:]))
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_kill_merge_half_open():
    """[選擇點變異加速第三段 S2、S3] 斷路器半開:跳開後每 10 個能跑快篩的壞法改走逐支,第 11 個跑一次試探快篩;試探有失敗 → 恢復(標準錯誤印恢復那行)、
    之後照常快篩;試探逾時 → 不恢復、不再印跳開那行、merge_unclean 照加、再 10 個才試;試探編不過或 rc 不是 0 → 不恢復;恢復後又 5 次逾時 → 再跳開,
    merge_trips 2、merge_reopen 1;時限不夠而不合併 → 一次快篩都不跑。每個壞法都由 alphaCase 單支殺掉(逐支一次就停)。
    判準來源:第三段計劃預期值表 S2 四案、S3。翻紅釘:不試探 → 第一案 16 以後沒有合併而紅;間隔差一 → 跑合併的編號錯而紅;編不過也恢復 → 第三案紅;
    停用中照舊數 streak → 第二案再印跳開那行而紅;恢復不歸零 streak → 第五案第 17 個就跳開而紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    roots = []
    one = "alphaCase,bravoCase,charlieCase"
    cfg = {"platforms": {"kotlin": {"profile": "kotlin-junit", "root": ".", "run_cmd": _CKM_CMD}}, "default_platform": "kotlin"}
    hang = lambda *ks: {str(k): "hang" for k in ks}
    try:
        cases = (("試探有失敗 → 恢復", 18, hang(1, 2, 3, 4, 5), {}, (), [1, 2, 3, 4, 5, 16, 17, 18], 1, 1, {"逾時": 5}, {"kotlin": 1}, {"kotlin": 1}),
                 ("試探逾時 → 維持停用、再 10 個才試", 27, hang(1, 2, 3, 4, 5, 16), {}, (), [1, 2, 3, 4, 5, 16, 27], 1, 1, {"逾時": 6},
                  {"kotlin": 1}, {"kotlin": 1}),
                 ("試探編不過 → 不恢復", 16, dict(hang(1, 2, 3, 4, 5), **{"16": "compile"}), {}, (), [1, 2, 3, 4, 5, 16], 1, 0, {"逾時": 5},
                  {"kotlin": 1}, {}),
                 ("試探 rc 不是 0 → 不恢復", 16, dict(hang(1, 2, 3, 4, 5), **{"16": "rc1"}), {"__mfail__": {"16": []}}, (), [1, 2, 3, 4, 5, 16], 1, 0,
                  {"逾時": 5}, {"kotlin": 1}, {}),
                 ("恢復後又 5 次逾時 → 再跳開", 26, hang(1, 2, 3, 4, 5, 17, 18, 19, 20, 21), {}, (), [1, 2, 3, 4, 5, 16, 17, 18, 19, 20, 21], 2, 1,
                  {"逾時": 10}, {"kotlin": 2}, {"kotlin": 1}),
                 ("S3 時限不夠而不合併 → 一次快篩都不跑", 16, {}, {}, ("--max-seconds", "44"), [], 0, 0, None, {}, {}))
        jobs = []
        for i, (_l, n, mm, extra, args, *_rest) in enumerate(cases):
            root, fake = _ckm_repo(n, dict(extra, __merge__=mm, alphaCase={"kill": list(range(1, n + 1))}), config=cfg)
            roots += [root, fake]
            jobs.append((root, fake, ("--max-mutants", "40") + tuple(args), tmp / f"{i}.log", "2", {}))
        rs = _ckm_run_many(jobs)
        for (label, n, _mm, _x, _a, merged, n_trip, n_reopen, unclean, trips, reopen), job, r in zip(cases, jobs, rs):
            ph = _ckm_phase(_ckm_calls(job[3]))
            had = [i for i in range(1, n + 1) if (ph.get(str(i)) or [""])[0] == one]
            runs = _ck_gov(job[0], kind="run")
            last = runs[-1] if runs else {}
            check(f"{label}:跑合併的壞法是 {merged}", had == merged, f"{had}\n{r.stderr[-500:]}")
            check(f"{label}:跳開那行印 {n_trip} 次、恢復那行印 {n_reopen} 次(都在標準錯誤)",
                  r.stderr.count("合併連續 5 次沒跑乾淨") == n_trip and r.stderr.count("試探快篩跑乾淨了,恢復合併") == n_reopen
                  and "恢復合併" not in r.stdout, r.stderr[-500:])
            check(f"{label}:run 的 merge_trips {trips}、merge_reopen {reopen}、merge_tripped {bool(trips)}",
                  last.get("merge_trips", {}) == trips and last.get("merge_reopen", {}) == reopen and last.get("merge_tripped") is bool(trips), str(last)[-400:])
            if unclean is not None:
                check(f"{label}:merge_unclean {{kotlin: {unclean}}}", last.get("merge_unclean") == {"kotlin": unclean}, str(last.get("merge_unclean")))
            check(f"{label}:每個壞法都判殺掉", (last.get("counts") or {}).get("killed") == n, str(last.get("counts")))
    finally:
        _ck_cleanup(*roots, tmp)

def t_choice_kill_merge_events_cmd():
    """[選擇點變異加速第四段 S1、S6] 合併指令帶事件初始化腳本:現場有 scratch → `--tests` 段之後插 ` --init-script <scratch>/lumos-merge-events.init.gradle`
    (shlex.quote)、寫出的內容等於 _CHOICE_MERGE_INIT;沒有 scratch → 不帶;寫不進去 → 印「事件初始化腳本寫不進去」、不帶;`--tests` 段後還有參數 →
    插在那些參數之前;Windows 上路徑含 % → 不帶。真跑(假 Gradle):逐支呼叫都不帶、合併呼叫都帶;帶腳本的合併基準被拒收(rc 1、沒有結果檔)而不帶通過 →
    印「帶事件初始化腳本的合併基準不通過」、之後快篩不帶、照常合併、run 的 merge_init_off {kotlin: 找不到 JUnit 結果檔};兩次都不通過 → 不合併、
    merge_init_off 空;合併基準本身 rc 1(結果檔有寫)→ 不重試、只跑一次合併基準。判準來源:第四段計劃預期值表 S1、S6。翻紅釘:插錯位置 → 「其他參數之前」紅;不判 Windows 特殊字元 → % 那案紅;
    逐支也帶 → 真跑那條紅;不重試 → S6 第一案不合併而紅;重試後快篩仍帶 → 「之後快篩不帶」紅。"""
    import contextlib
    import io
    import shlex as _shlex_mod
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    roots = []
    try:
        sh = m._choice_merge_shape(_CKM_CMD)
        init = str(tmp / "sp ace" / m._CHOICE_MERGE_INIT_NAME)
        got = m._choice_merge_cmd(_CKM_CMD, sh, ["bCase", "aCase"], "ident", init=init)
        check("S1 --tests 段之後插 --init-script <路徑>(shlex.quote)",
              got == "gradlew :app:testDebugUnitTest --tests '*aCase' --tests '*bCase' --init-script " + _shlex_mod.quote(init), got)
        check("S1 ★對照★ 不給 init → 跟現在相同", m._choice_merge_cmd(_CKM_CMD, sh, ["bCase", "aCase"], "ident")
              == "gradlew :app:testDebugUnitTest --tests '*aCase' --tests '*bCase'")
        for meta in ("&& echo", "; echo", "| tee x"):
            bad = "./gradlew :app:testDebugUnitTest --tests {method}" + meta
            check(f"S1 `{{method}}` 後面直接接殼層元字元 {meta.split()[0]!r} → 形狀不支援、不合併", m._choice_merge_shape(bad) is None, str(m._choice_merge_shape(bad)))
        check("S1 ★對照★ `{method}` 後面空一格再接 && → 照樣合併", m._choice_merge_shape("./gradlew :app:testDebugUnitTest --tests '*{method}' && echo") is not None)
        check("合併基準逾時而且跑到測試時印的原因帶「合併基準」字樣",
              m._CHOICE_MERGE_BASE_WHY.get(m._CHOICE_MERGE_HANG_WHY, "").startswith("合併基準"), str(m._CHOICE_MERGE_BASE_WHY))
        tail_cmd = "./gradlew :app:testDebugUnitTest --tests '*{method}' --info"
        got = m._choice_merge_cmd(tail_cmd, m._choice_merge_shape(tail_cmd), ["aCase", "bCase"], "ident", init="/s/x.gradle")
        check("S1 --tests 段後還有參數 → --init-script 插在那些參數之前", got.endswith("--tests '*bCase' --init-script /s/x.gradle --info"), got)
        names = ["aCase", "bCase"]
        mg = m._KillMerge(_ckm_time.monotonic() + 1800)
        with contextlib.redirect_stderr(io.StringIO()):
            r1 = m._kill_merge_ready(mg, _ckm_ready_ctx(tmp, scratch=str(tmp)), names)
            r0 = m._kill_merge_ready(m._KillMerge(_ckm_time.monotonic() + 1800), _ckm_ready_ctx(tmp), names)
        check("S1 現場有 scratch → sh 的 init 是 <scratch>/lumos-merge-events.init.gradle、還沒寫檔",
              r1 is not None and r1.get("init") == str(tmp / m._CHOICE_MERGE_INIT_NAME) and not (tmp / m._CHOICE_MERGE_INIT_NAME).exists(), str(r1))
        check("S1 ★對照★ 現場沒有 scratch → init 是 None", r0 is not None and r0.get("init") is None, str(r0))
        saved = m._IS_WIN
        try:
            m._IS_WIN = True
            with contextlib.redirect_stderr(io.StringIO()):
                rw = m._kill_merge_ready(m._KillMerge(_ckm_time.monotonic() + 1800), _ckm_ready_ctx(tmp, scratch=str(tmp / "a%TEMP%b")), names)
        finally:
            m._IS_WIN = saved
        check("S1 Windows 上路徑含 % → 不帶", rw is not None and rw.get("init") is None, str(rw))
        import types
        c = types.SimpleNamespace(plat="kotlin", gkey=("kotlin", None), module=None)
        sh_ok = {"init": str(tmp / m._CHOICE_MERGE_INIT_NAME)}
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            m._choice_merge_init_write(mg, c, sh_ok)
        check("S1 寫出的內容等於 _CHOICE_MERGE_INIT、含四種事件", Path(sh_ok["init"]).read_text(encoding="utf-8") == m._CHOICE_MERGE_INIT
              and 'events "started", "passed", "failed", "skipped"' in m._CHOICE_MERGE_INIT and err.getvalue() == "", err.getvalue())
        sh_bad = {"init": str(tmp / "nope" / "deeper" / m._CHOICE_MERGE_INIT_NAME)}
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            m._choice_merge_init_write(mg, c, sh_bad)
        check("S1 寫不進去 → 印一行、init 改 None", sh_bad["init"] is None and "事件初始化腳本寫不進去" in err.getvalue(), err.getvalue())
        plain = m._choice_merge_cmd(_CKM_CMD, sh, names, "ident")
        check("S1 不帶腳本時(沒有 scratch、寫不進去)照常合併:組出的合併指令跟不帶 init 一樣",
              m._choice_merge_cmd(_CKM_CMD, sh, names, "ident", init=sh_bad["init"]) == plain
              and m._choice_merge_cmd(_CKM_CMD, sh, names, "ident", init=r0.get("init")) == plain and "--init-script" not in plain, plain)
        # S6 重試的上限照剩下的總時限重算:兩支各 40 秒 → 基準上限 min(160, 剩 100) = 100;第一次花掉 70 → 重試上限要 ≤ 30
        caps, state = [], {"rem": 100.0}
        saved_run = m._kill_run

        def fake_run(cmd, cwd, timeout, keep_re=None, started=None, merge=None):
            caps.append((timeout, "--init-script" in cmd))
            state["rem"] -= 70.0
            return 1, "BUILD FAILED", 70.0, False
        cmd_of = {n: m._run_cmd_expand(_CKM_CMD, n, name_filter="ident") for n in names}
        mg2 = m._KillMerge(_ckm_time.monotonic() + 600)
        mg2.remaining = lambda: state["rem"]
        cx = types.SimpleNamespace(plat="kotlin", gkey=("kotlin", None), module=None, run_cmd=_CKM_CMD, baselines={cmd_of[n]: (0, "", 40.0, False, False) for n in names},
                                   hk=types.SimpleNamespace(between=lambda: None, should_stop=None), floor=2.0, run_dir=str(tmp),
                                   mstate={"r": 0, "unsure": set()}, merge_need=None)
        rdir = tmp / "rd"
        shx = dict(sh, rdir=str(rdir), tq=m._secev_tq(), init=str(tmp / m._CHOICE_MERGE_INIT_NAME))
        try:
            m._kill_run = fake_run
            with contextlib.redirect_stderr(io.StringIO()):
                m._kill_merge_base(mg2, cx, names, "ident", shx)
        finally:
            m._kill_run = saved_run
        check("S6 重試的上限照剩下的總時限重算(第一次 100、重試 ≤ 30、重試不帶腳本)",
              len(caps) == 2 and caps[0] == (100.0, True) and caps[1][0] <= 30.0 and caps[1][1] is False, str(caps))
        # 真跑:逐支不帶、合併帶;S6 拒收重試
        cfg = {"platforms": {"kotlin": {"profile": "kotlin-junit", "root": ".", "run_cmd": _CKM_CMD}}, "default_platform": "kotlin"}
        cases = (("一般", {"alphaCase": {"kill": [1]}}), ("S6 拒收、不帶通過", {"__init_reject__": True, "alphaCase": {"kill": [1]}}),
                 ("S6 兩次都不通過", {"__init_reject__": True, "__merge__": {"base": "rc1"}, "alphaCase": {"kill": [1]}}),
                 ("S6 合併基準本身 rc 1 → 不重試", {"__merge__": {"base": "rc1"}, "alphaCase": {"kill": [1]}}))
        jobs = []
        for i, (_l, beh) in enumerate(cases):
            root, fake = _ckm_repo(2, beh, config=cfg)
            roots += [root, fake]
            jobs.append((root, fake, (), tmp / f"c{i}.log", "2", {}))
        rs = _ckm_run_many(jobs)
        for (label, _b), job, r in zip(cases, jobs, rs):
            rows = _ck_log(job[3])
            starts = [x for x in rows if len(x) > 2 and x[2] == "start"]
            inits = [x for x in rows if len(x) > 2 and x[2] == "init"]
            runs = _ck_gov(job[0], kind="run")
            last = runs[-1] if runs else {}
            if label == "一般":
                check("S1 真跑:逐支呼叫都不帶 --init-script、合併呼叫都帶", inits and all("," in x[0] for x in inits)
                      and len(inits) == sum(1 for x in starts if "," in x[0]), f"{rows}\n{r.stderr[-400:]}")
                check("S1 真跑:merge_init_off 空", last.get("merge_init_off") == {}, str(last)[-300:])
            elif label == "S6 拒收、不帶通過":
                merged_starts = [x for x in starts if "," in x[0]]
                check("S6 印「帶事件初始化腳本的合併基準不通過」", "帶事件初始化腳本的合併基準不通過" in r.stderr, r.stderr[-500:])
                check("S6 只有第一次合併基準帶腳本、之後的合併(基準重試與快篩)都不帶", len(inits) == 1 and len(merged_starts) >= 3, f"{rows}")
                check("S6 照常合併:merge_off 沒有 kotlin、merge_init_off {kotlin: 找不到 JUnit 結果檔}",
                      "kotlin" not in (last.get("merge_off") or {}) and last.get("merge_init_off") == {"kotlin": "找不到 JUnit 結果檔"}
                      and last.get("merged", 0) >= 1, str(last)[-500:])
                # gov 讀帳:新帳 run 那筆的 ck 帶 merge_init_off;拿掉這欄的舊帳讀成空字典
                import json as _j
                with open(Path(job[0]) / "docs" / ".governance-log.jsonl", "a", encoding="utf-8") as fh:
                    old = dict(last, token="2" * 16, run_id="oldrun4")
                    old.pop("merge_init_off", None)
                    fh.write(_j.dumps(old, ensure_ascii=False) + "\n")
                rck = {(rw.get("ck") or {}).get("run_id") or rw.get("run_id"): rw.get("ck") or {} for rw in _ckm_gov_ck(m, job[0]) if rw.get("kind") == "run"}
                check("S6 gov 讀帳:新帳 run 那筆 ck 帶 merge_init_off、缺欄的舊帳讀成空字典",
                      rck.get(last.get("run_id"), {}).get("merge_init_off") == {"kotlin": "找不到 JUnit 結果檔"} and rck.get("oldrun4", {}).get("merge_init_off") == {},
                      str({k: v.get("merge_init_off") for k, v in rck.items()}))
            elif label == "S6 合併基準本身 rc 1 → 不重試":
                check("S6 合併基準本身 rc 1(結果檔有寫)→ 只跑一次合併基準、不合併", sum(1 for x in starts if "," in x[0]) == 1
                      and "kotlin" in (last.get("merge_off") or {}) and "帶事件初始化腳本" not in r.stderr, f"{rows}\n{r.stderr[-300:]}")
            else:
                check("S6 兩次都不通過 → 不合併、merge_init_off 空", "kotlin" in (last.get("merge_off") or {}) and last.get("merge_init_off") == {},
                      f"{str(last)[-500:]}\n{r.stderr[-300:]}")
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_kill_merge_events_order():
    """[選擇點變異加速第四段 S2] 快篩沒跑乾淨時照事件行排逐支:紅層 → 未知層 → 掛住層 → 通過層(各層內照原排序)。解析(直接呼叫 _choice_merge_events):
    a PASSED、b FAILED、c STARTED 沒結束、d 沒出現 → failed [b]、hung [c]、passed [a];`b[1] FAILED` 對到 b;名字含 ` > ` 對到那支;行首空白不算;
    有截斷標記時 c 不進掛住層;沒有事件行 → 三層都空。真跑(假 Gradle,守 a、b、c、d):快篩逾時帶上面那組事件、單支都不殺 → 逐支 b、d、c、a;
    單支 b 殺 → 只跑 b、killed by b;快篩結果檔零案例帶 b FAILED → 先跑 b;快篩逾時沒有事件行 → 原順序;套不上壞法提早回 single → 兩份名單都清空;
    快篩有失敗(結果檔說 c 紅、事件行說 a 紅、d 開始沒結束)→ 只跑 c(照結果檔名單,事件行不用);STARTED 接 SKIPPED → 通過層;長行一秒內解完、行尾 \r 認得。
    判準來源:第四段計劃預期值表 S2。翻紅釘:掛住層排在通過層後 → 「b、d、c、a」紅;不判截斷 → 截斷那條紅;不清 merge_back → 清空那條紅;
    不頂格比對 → 行首空白那條紅。"""
    import types
    m = _load_lumos_inproc()
    ev = lambda *xs: "\n".join(f"x.VmTest > {n} {e}" for n, e in xs)
    a, b, c, d = _CKM_T4
    names = list(_CKM_T4)
    got = m._choice_merge_events(ev((a, "STARTED"), (a, "PASSED"), (b, "STARTED"), (b, "FAILED"), (c, "STARTED")), names)
    check("S2 解析:failed [b]、hung [c]、passed [a]、started 真", (got["failed"], got["hung"], got["passed"], got["started"]) == ([b], [c], [a], True), str(got))
    got = m._choice_merge_events(ev((b + "[1]", "FAILED")), names)
    check("S2 解析:`b[1] FAILED` 對到 b", got["failed"] == [b], str(got))
    got = m._choice_merge_events(ev((b + "[1]", "FAILED"), (b + "[2]", "STARTED"), (b + "[2]", "PASSED")), names)
    check("S2 解析:參數化 b[1] 紅、b[2] 之後通過 → b 照樣是紅層", got["failed"] == [b] and got["passed"] == [], str(got))
    got = m._choice_merge_events("x.VmTest > odd > name FAILED", ["odd > name"])
    check("S2 解析:測試名含 ` > ` 對到那支", got["failed"] == ["odd > name"], str(got))
    got = m._choice_merge_events("    x.VmTest > " + b + " FAILED\n  x.VmTest > " + c + " STARTED", names)
    check("S2 解析:行首有空白的不算事件行", got == {"failed": [], "hung": [], "passed": [], "started": False}, str(got))
    got = m._choice_merge_events(ev((c, "STARTED")) + "\n...[truncated 100 bytes]...\n" + ev((b, "FAILED")), names)
    check("S2 解析:有截斷標記 → 開始了沒看到結束的不進掛住層", got["hung"] == [] and got["failed"] == [b], str(got))
    t0 = _cpu_now()
    got = m._choice_merge_events("a > " * 60000 + "x\n" + "b > " * 60000 + "FAILED", names)
    check("S2 解析:含六萬個 ` > ` 的長行一秒內解完(不回溯)", (took := _cpu_now() - t0) < 1.0 and got["failed"] == [], f"{took:.2f}s {got}")
    got = m._choice_merge_events(ev((a, "STARTED"), (a, "SKIPPED")), names)
    check("S2 解析:STARTED 接 SKIPPED → 通過層、不是掛住層", got["passed"] == [a] and got["hung"] == [], str(got))
    got = m._choice_merge_events("x.VmTest > " + b + " FAILED\r", names)
    check("S2 解析:行尾 \\r 照樣認得", got["failed"] == [b], str(got))
    got = m._choice_merge_events("> Task :app:testDebugUnitTest\nBUILD FAILED", names)
    check("S2 解析:沒有事件行 → 三層都空", got == {"failed": [], "hung": [], "passed": [], "started": False}, str(got))
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    roots = []
    try:
        cx = types.SimpleNamespace(merge_failed=["x"], merge_back=["y"], wt=str(tmp), wt_real=_os_mod.path.realpath(str(tmp)), plat="kotlin", gkey=("kotlin", None), module=None,
                                   sh={"rdir": str(tmp / "results")})
        how = m._kill_merge_screen(m._KillMerge(_ckm_time.monotonic() + 60), cx, [{"file": "nope/Missing.kt", "old": "x", "new": "y"}], names, "", 1.0, "ident")
        check("S2 套不上壞法提早回 single → merge_failed、merge_back 都清空", how == "single" and cx.merge_failed == [] and cx.merge_back == [], str(vars(cx)))
        four = ",".join(_CKM_T4)
        evs1 = [[a, "STARTED"], [a, "PASSED"], [b, "STARTED"], [b, "FAILED"], [c, "STARTED"]]
        cases = (("單支都不殺 → b、d、c、a", {"__merge__": {"1": "hang"}, "__events__": {"1": evs1}}, [four, b, d, c, a]),
                 ("單支 b 殺 → 只跑 b", {"__merge__": {"1": "hang"}, "__events__": {"1": evs1}, b: {"kill": [1]}}, [four, b]),
                 ("零案例帶 b FAILED → 先跑 b", {"__merge__": {"1": "zero"}, "__events__": {"1": [[b, "FAILED"]]}, b: {"kill": [1]}}, [four, b]),
                 ("逾時沒有事件行 → 原順序", {"__merge__": {"1": "hang"}}, [four, a, b, c, d]),
                 ("快篩有失敗 → 照結果檔名單、不照事件行", {"__mfail__": {"1": [c]}, "__events__": {"1": [[a, "FAILED"], [d, "STARTED"]]}, c: {"kill": [1]}},
                  [four, c]))
        jobs = []
        for i, (_l, beh, _w) in enumerate(cases):
            root, fake = _ckm_repo(1, beh, tests=_CKM_T4)
            roots += [root, fake]
            jobs.append((root, fake, (), tmp / f"o{i}.log", "2", {}))
        rs = _ckm_run_many(jobs)
        for (label, _beh, want), job, r in zip(cases, jobs, rs):
            ph = _ckm_phase(_ckm_calls(job[3]))
            check(f"S2 真跑 {label}:呼叫依序 {want}", ph.get("1") == want, f"{ph}\n{r.stderr[-400:]}")
        e = _ck_by_file(_ck_gov(jobs[1][0], kind="choice-kill")).get(_ck_fp(1, 1), {})
        check("S2 真跑單支 b 殺:killed by b", (e.get("verdict"), e.get("killing_test")) == ("killed", f"kotlin-junit:{b}"), str(e)[:400])
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_kill_merge_hang_breaker():
    """[選擇點變異加速第四段 S3] 跑到測試後逾時另外數:連續 5 個快篩逾時、都有 STARTED 事件行 → 不跳開、merge_tripped 假、merge_unclean
    {kotlin: {逾時(跑到測試後掛住): 5}}、每個壞法 merge_why 是這個字樣;連續 15 個 → 跳開、印「合併連續 15 次沒跑乾淨(最後一次:逾時(跑到測試後掛住))」;
    4 個沒事件行的逾時、1 個有、1 個沒有 → 第 6 個跳開(中間那個不計也不歸零);斷路器停用中試探快篩逾時有事件行 → 不恢復;
    10 個跑到測試後逾時、1 個快篩有失敗、再 10 個 → 不跳開(有失敗歸零這個計數);15 次跳開、試探通過恢復、再 1 次 → 不跳開(恢復後從頭數);
    原本的計數跳開前先有 3 次跑到測試後逾時、恢復後 14 次 → 不跳開;門檻經 _KillMerge(hang_breaker=3) 帶入 → 第 3 次跳開。
    判準來源:第四段計劃預期值表 S3。翻紅釘:跑到測試的逾時照舊計數 → 第一案跳開而紅;完全不計 → 15 那案不跳開而紅;中間那個歸零 streak → 第三案不跳開而紅;
    當成恢復 → 第四案恢復而紅;有失敗不歸零 → 第五案(直接呼叫斷路器)跳開而紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    roots = []
    one = "alphaCase,bravoCase,charlieCase"
    hw = "逾時(跑到測試後掛住)"
    cfg = {"platforms": {"kotlin": {"profile": "kotlin-junit", "root": ".", "run_cmd": _CKM_CMD}}, "default_platform": "kotlin"}
    st = [["alphaCase", "STARTED"]]
    try:
        cases = (("5 個跑到測試後逾時 → 不跳開", 5, range(1, 6), range(1, 6), list(range(1, 6)), 0, 0, {hw: 5}),
                 ("4 無、1 有、1 無 → 第 6 個跳開", 7, range(1, 7), [5], list(range(1, 7)), 1, 0, {"逾時": 5, hw: 1}))
        jobs = []
        for i, (_l, n, hangs, with_ev, *_r) in enumerate(cases):
            beh = {"__merge__": {str(k): "hang" for k in hangs}, "__events__": {str(k): st for k in with_ev}, "alphaCase": {"kill": list(range(1, n + 1))}}
            root, fake = _ckm_repo(n, beh, config=cfg)
            roots += [root, fake]
            jobs.append((root, fake, ("--max-mutants", "40"), tmp / f"h{i}.log", "2", {}))
        rs = _ckm_run_many(jobs)
        for (label, n, _h, with_ev, merged, n_trip, n_reopen, unclean), job, r in zip(cases, jobs, rs):
            ph = _ckm_phase(_ckm_calls(job[3]))
            had = [i for i in range(1, n + 1) if (ph.get(str(i)) or [""])[0] == one]
            runs = _ck_gov(job[0], kind="run")
            last = runs[-1] if runs else {}
            check(f"{label}:跑合併的壞法是 {merged}", had == merged, f"{had}\n{r.stderr[-500:]}")
            check(f"{label}:跳開 {n_trip} 次、恢復 {n_reopen} 次", r.stderr.count("這次剩下的改逐支") == n_trip
                  and r.stderr.count("恢復合併") == n_reopen and last.get("merge_tripped") is bool(n_trip), r.stderr[-500:])
            check(f"{label}:merge_unclean {{kotlin: {unclean}}}", last.get("merge_unclean") == {"kotlin": unclean}, str(last.get("merge_unclean")))
            check(f"{label}:每個壞法都判殺掉", (last.get("counts") or {}).get("killed") == n, str(last.get("counts")))
            evs = _ck_by_file(_ck_gov(job[0], kind="choice-kill"))
            for k in with_ev:
                e = evs.get(_ck_fp(k, n), {})
                check(f"{label}:壞法 {k} 的 merge_why 是 {hw}", e.get("merge_why") == {"kotlin": hw}, str(e.get("merge_why")))
        # 其餘各案直接呼叫 _kill_merge_breaker(真跑要十幾個壞法,單支測試時限放不下):連續 15 次 → 跳開、印的原因是這個字樣;14 次 → 不跳開;
        # 10 次、1 次有失敗、再 10 次 → 不跳開;斷路器停用中試探逾時有事件行 → 不恢復;15 次跳開、恢復、再 1 次 → 不跳開;
        # 3 次後原本的計數跳開、恢復、14 次 → 不跳開;門檻帶 3 → 第 3 次跳開
        import contextlib
        import io
        m = _load_lumos_inproc()
        for label, seq, pre_trip, want_on, want_msg in (
                ("連續 15 次 → 跳開", [hw] * 15, False, False, f"合併連續 15 次沒跑乾淨(最後一次:{hw})"),
                ("★對照★ 連續 14 次 → 不跳開", [hw] * 14, False, True, ""),
                ("10、有失敗、10 → 有失敗歸零、不跳開", [hw] * 10 + ["有失敗"] + [hw] * 10, False, True, ""),
                ("停用中試探逾時有事件行 → 不恢復", [hw], True, False, ""),
                ("15 次跳開、試探通過恢復、再 1 次 → 不再跳開(恢復後從頭數)", [hw] * 15 + ["pass"] + [hw], False, True, ""),
                ("原本的計數跳開前先有 3 次掛住、恢復後 14 次 → 不跳開", [hw] * 3 + ["逾時"] * 5 + ["pass"] + [hw] * 14, False, True, "")):
            mg = m._KillMerge(_ckm_time.monotonic() + 600)
            mg.plats[("kotlin", None)] = (False, m._CHOICE_MERGE_TRIPPED) if pre_trip else (True, "")
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                for w in seq:
                    kind = {"有失敗": "fail", "pass": "pass"}.get(w, "unclean")
                    m._kill_merge_breaker(mg, ("kotlin", None), kind, w == "逾時", "" if kind == "pass" else w)
            recovered = "pass" in seq
            e = err.getvalue()
            check(f"S3 {label}", mg.plats[("kotlin", None)][0] is want_on and (want_msg in e)
                  and (want_msg or e.count("這次剩下的改逐支") == (1 if recovered else 0)) and e.count("恢復合併") == (1 if recovered else 0),
                  f"{mg.plats} {mg.hang_streak} {mg.streak} {e}")
        mg = m._KillMerge(_ckm_time.monotonic() + 600, hang_breaker=3)
        mg.plats[("kotlin", None)] = (True, "")
        with contextlib.redirect_stderr(io.StringIO()):
            for _ in range(3):
                m._kill_merge_breaker(mg, ("kotlin", None), "unclean", False, hw)
        check("S3 門檻經 _KillMerge(hang_breaker=…) 帶入:設 3 → 第 3 次跳開", mg.plats[("kotlin", None)][0] is False, str(mg.plats))
    finally:
        _ck_cleanup(*roots, tmp)


def _ckm_ready_ctx(tmp, **kw):
    import types
    d = dict(dict(plat="app", module=None, run_cmd=_CKM_CMD, flaky=False, node_dirty=False, coll_cache={},
              pentry={"root": str(tmp), "profile": {"name_filter": "ident"}, "profile_name": "kotlin-junit"},
              run_dir=str(tmp), wt=str(tmp), baselines={}), **kw)
    d.setdefault("gkey", (d["plat"], d["module"]))   # 組鍵跟著呼叫端換掉的 plat 走
    return types.SimpleNamespace(**d)


def t_choice_kill_merge_budget_hint():
    """[選擇點變異加速第二段 S7] 守 169 支、--max-seconds 1800、走到時限門前已花 40 秒 → 不合併、merge_off {平台: 時限不夠}、標準錯誤那行含
    「--max-seconds 2700」((40 + 2535 + 60) 進位到百);3000 → 合併、merge_off 沒有這個平台、不印;剩下 -5 秒 → 「剩 0 秒」。
    直接呼叫 _kill_merge_ready(剩下時限換成固定值、t0 設成 40 秒前)。不合併的原因只記在 mg.plats(代碼審 code-選擇點變異加速第二段 r1 a1)。
    另兩案(r1 c2、i5;第三段 S7 改口徑):基準量不齊(單支實測 2 秒、四支、剩 5.99 秒,第一支不拿來估、量完第二支收手)的提示照全部 4 支、第一支以外的平均估 → 約需 12 秒、
    已花 33 秒時 --max-seconds 200(照還沒量的 2 支估是 6 秒、100);_ChoiceKillRun 建 _KillMerge 時傳的是它自己的 t0。判準來源:計劃預期值表 S7。
    翻紅釘:不加已花的秒數 → X 變 2600 而紅;不進位 → 2635 而紅;剩下不取 max(…, 0) → 「剩 -5 秒」而紅;基準量不齊不帶提示或照還沒量的支數 → 那案紅;
    建 _KillMerge 不傳 t0 → t0 那案紅。"""
    import contextlib
    import io
    import types
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    names = [f"case{i:03d}" for i in range(169)]
    try:
        for label, rem, merged, frag in (("1800 秒、已花 40", 1760.0, False, "--max-seconds 2700"), ("3000 秒", 2960.0, True, None),
                                         ("剩下 -5 秒", -5.0, False, "剩 0 秒")):
            now = _ckm_time.monotonic()
            mg = m._KillMerge(now + rem, t0=now - 40)
            mg.remaining = lambda rem=rem: rem
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                got = m._kill_merge_ready(mg, _ckm_ready_ctx(tmp), names)
            e = err.getvalue()
            if merged:
                check(f"S7 {label} → 合併、沒有記不合併、不印", got is not None and mg.plats == {} and e == "", f"{got} {mg.plats} {e!r}")
            else:
                check(f"S7 {label} → 不合併、mg.plats {{app: (False, 時限不夠)}}", got is None and mg.plats == {("app", None): (False, "時限不夠")}, f"{got} {mg.plats}")
                check(f"S7 {label} → 標準錯誤一行「⚠ app:這次不合併(時限不夠),照逐支跑」接提示、含「{frag}」",
                      e.count("\n") == 1 and e.startswith("⚠ app:這次不合併(時限不夠),照逐支跑;合併要先量齊 169 支基準,連同合併基準約需 2535 秒,") and frag in e, e)
        # r1 c2、g3:基準量不齊的提示(直接呼叫 _kill_merge_base,換掉 _kill_run、單支固定 2 秒)
        orig = m._kill_run
        try:
            m._kill_run = lambda cmd, run_dir, cap, **_kw: (0, "", 2.0, False)
            now = _ckm_time.monotonic()
            mg = m._KillMerge(now + 5.99, t0=now - 33)
            mg.remaining = lambda: 5.99
            c = _ckm_ready_ctx(tmp, baselines={}, floor=20.0, hk=types.SimpleNamespace(between=lambda: None), mstate={"unsure": set(), "r": 0})
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                got = m._kill_merge_base(mg, c, ["aCase", "bCase", "cCase", "dCase"], "ident", {})
            e = err.getvalue()
        finally:
            m._kill_run = orig
        check("r1 c2 基準量不齊 → 不合併、mg.plats {app: (False, 基準量不齊)}", got is None and mg.plats == {("app", None): (False, "基準量不齊")}, f"{got} {mg.plats}")
        check("第三段 S7 基準量不齊的提示:守 4 支、量完第二支收手、全部 4 支約需 12 秒、剩 5 秒、--max-seconds 200", e.count("\n") == 1
              and "這次不合併(基準量不齊),照逐支跑;合併要先量齊 4 支基準,連同合併基準約需 12 秒,剩 5 秒;要合併請帶 --max-seconds 200" in e, e)
        # r1 i5:_ChoiceKillRun 建 _KillMerge 時傳自己的 t0(期限 = t0 + 總時限)
        seen = []
        loc = f"{_CHOICE_MAIN}:5"
        tests = [{"plat": "app", "name": "aCase", "ref": "app:aCase", "clauses": ["Projects/選擇_計劃#S1"], "plans": ["Projects/選擇_計劃.md"],
                  "keys": [("Projects/選擇_計劃.md", 1)]}]
        kr = m._ChoiceKillRun(types.SimpleNamespace(find=lambda _n: "Projects/選擇_計劃.md"), Path("/nonexistent"), "d" * 40,
                              {"tests": tests, "live": ["Projects/選擇_計劃.md"]}, {}, "s" * 16, 60, t0=12345.0)
        kr.out = io.StringIO()
        ident = {"file": _CHOICE_MAIN, "fp": "f" * 16, "row": "C-7", "old": "o", "new": "n", "new_sha": "a" * 16}
        kr.plan_of[loc] = {"x": {"file": _CHOICE_MAIN, "line": 5, "fp": "f" * 16, "mutant": {"row": "C-7", "identity": ident}}, "order": [("app", "aCase")],
                           "tests": {("app", "aCase"): tests[0]}, "rows": {}, "done": False, "plats": {("app", None)}}
        kr.recipes = [{"invariant": f"{loc}|aCase", "test": "aCase", "platform": "app", "file": _CHOICE_MAIN, "old": "o", "new": "n", "group": loc}]
        saved = (m.cmd_guard_kill, m._choice_record)
        m.cmd_guard_kill = lambda env, node, merge=None, **_kw: seen.append((merge.t0, merge.deadline)) or 0
        m._choice_record = lambda _rr, _h, extra: True
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                kr.run()
        finally:
            m.cmd_guard_kill, m._choice_record = saved
        check("r1 i5 _ChoiceKillRun 建 _KillMerge:t0 是它自己的 t0、期限是 t0 + 總時限", seen == [(12345.0, 12405.0)], str(seen))
    finally:
        _ck_cleanup(tmp)


def _ckm_need_ready(m, tmp, have, rem):
    """t_choice_kill_merge_need_*:守 aCase、bCase、cCase,have={名字: 實測秒數} 是已在 baselines 的那幾支;剩下時限固定 rem 秒 → (合併形狀或 None, 標準錯誤, mg)。"""
    import contextlib
    import io
    base = {m._run_cmd_expand(_CKM_CMD, n, name_filter="ident"): (0, "", el, False, False) for n, el in have.items()}
    now = _ckm_time.monotonic()
    mg = m._KillMerge(now + max(rem, 0.0), t0=now)
    mg.remaining = lambda: rem
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        got = m._kill_merge_ready(mg, _ckm_ready_ctx(tmp, baselines=base), ["aCase", "bCase", "cCase"])
    return got, err.getvalue(), mg


def t_choice_kill_merge_need_counts_uncached():
    """[實驗回饋小修第一批 S1] 合併時限門的需要秒數 =(缺基準的支數 × 單價 10 + 已有基準那幾支的實測耗時總和)× 1.5:
    3 支、2 支已有基準(各 5 秒)→ 30 秒(剩 29 擋、剩 31 過);3 支都有 → 22.5 秒(剩 30 過、剩 23 過、剩 22 擋、剩 10 擋);
    3 支都沒有 → 45 秒(剩 40 擋);已有基準那支的耗時欄不是數字 → 照單價算(1 支這樣、其餘 2 支沒有 → 45 秒)。
    判準來源:計劃預期值表 S1 四列(數字由計劃給的單價與倍數手算,不呼叫被測式)。應抓到的錯:照全部支數乘單價(全命中時仍要 45 秒、剩 30 被擋);
    不加已有基準的實測耗時(全命中時變 0、剩 10 也放行)。"""
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    try:
        check("S1 ★前置★ 單價 10 秒、倍數 1.5(預期值表照這兩個值手算)", m._CHOICE_MERGE_UNIT_SECS == 10.0 and m._CHOICE_MERGE_BUDGET_K == 1.5,
              f"{m._CHOICE_MERGE_UNIT_SECS} {m._CHOICE_MERGE_BUDGET_K}")
        two = {"aCase": 5.0, "bCase": 5.0}
        three = {"aCase": 5.0, "bCase": 5.0, "cCase": 5.0}
        for label, have, rem, merged, frag in (
                ("2 支已有基準、剩 29 秒(需要 30)", two, 29.0, False, "約需 30 秒"),
                ("2 支已有基準、剩 31 秒(需要 30)", two, 31.0, True, None),
                ("3 支都有、剩 30 秒(需要 22.5)", three, 30.0, True, None),
                ("3 支都有、剩 23 秒(需要 22.5)", three, 23.0, True, None),
                ("3 支都有、剩 22 秒(需要 22.5)", three, 22.0, False, "約需 23 秒"),
                ("3 支都有、剩 10 秒", three, 10.0, False, "約需 23 秒"),
                ("3 支都沒有、剩 40 秒(需要 45)", {}, 40.0, False, "約需 45 秒"),
                ("1 支耗時欄不是數字、2 支沒有、剩 44 秒(需要 45)", {"aCase": None}, 44.0, False, "約需 45 秒"),
                ("1 支耗時欄不是數字、2 支沒有、剩 46 秒(需要 45)", {"aCase": None}, 46.0, True, None)):
            got, e, mg = _ckm_need_ready(m, tmp, have, rem)
            if merged:
                check(f"S1 {label} → 合併、不印", got is not None and mg.plats == {} and e == "", f"{got} {mg.plats} {e!r}")
            else:
                check(f"S1 {label} → 因時限擋下、提示「{frag}」", got is None and mg.plats == {("app", None): (False, "時限不夠")} and frag in e, f"{got} {mg.plats} {e!r}")
    finally:
        _ck_cleanup(tmp)


def t_choice_kill_merge_need_message_missing():
    """[實驗回饋小修第一批 S2] 合併時限門擋下的提示:3 支裡 2 支已有基準 → 「要先量齊 1 支基準」;3 支都有 → 「合併基準約需 23 秒」、不提量基準;
    3 支都沒有 → 「要先量齊 3 支基準」。量基準途中收手(守 5 支、進入量基準前已有 1 支(實測 4 秒)、單支 2 秒、剩 5.99 秒,這次量了 2 支後收手)的提示用
    進入量基準前缺的 4 支、不是全部 5 支也不是剩下沒量的 2 支:約需 (2 × 4 + 4) × 1.5 = 18 秒。
    判準來源:計劃範圍 1 與預期值表 S2 兩列。應抓到的錯:提示照全部支數(「量齊 3 支」);全命中仍說要量基準;收手時照全部支數或照剩下沒量的支數。"""
    import contextlib
    import io
    import types
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    try:
        _got, e, _mg = _ckm_need_ready(m, tmp, {"aCase": 5.0, "bCase": 5.0}, 1.0)
        check("S2 3 支、2 支已有基準、時限不夠 → 提示「要先量齊 1 支基準」", "要先量齊 1 支基準" in e and "量齊 3 支" not in e, e)
        _got, e, _mg = _ckm_need_ready(m, tmp, {"aCase": 5.0, "bCase": 5.0, "cCase": 5.0}, 1.0)
        check("S2 3 支都已有基準、時限不夠 → 提示「合併基準約需 23 秒」、不提量基準", "合併基準約需 23 秒" in e and "量齊" not in e and "這次不合併(時限不夠)" in e, e)
        _got, e, _mg = _ckm_need_ready(m, tmp, {}, 1.0)
        check("S2 ★對照★ 3 支都沒有基準 → 「要先量齊 3 支基準」", "要先量齊 3 支基準" in e, e)
        names = ["aCase", "bCase", "cCase", "dCase", "eCase"]
        orig = m._kill_run
        try:
            m._kill_run = lambda cmd, run_dir, cap, **_kw: (0, "", 2.0, False)
            now = _ckm_time.monotonic()
            mg = m._KillMerge(now + 5.99, t0=now)
            mg.remaining = lambda: 5.99
            c = _ckm_ready_ctx(tmp, baselines={m._run_cmd_expand(_CKM_CMD, "aCase", name_filter="ident"): (0, "", 4.0, False, False)}, floor=20.0,
                               hk=types.SimpleNamespace(between=lambda: None), mstate={"unsure": set(), "r": 0})
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                got = m._kill_merge_base(mg, c, names, "ident", {})
            e = err.getvalue()
        finally:
            m._kill_run = orig
        check("S2 ★前置★ 量基準途中收手 → 不合併(基準量不齊)、這次量了 2 支(連原有共 3 支)", got is None and mg.plats == {("app", None): (False, "基準量不齊")}
              and len(c.baselines) == 3, f"{got} {mg.plats} {len(c.baselines)}")
        check("S2 收手的提示用進入量基準前缺的 4 支:「要先量齊 4 支基準」、約需 18 秒", "要先量齊 4 支基準" in e and "約需 18 秒" in e, e)
    finally:
        _ck_cleanup(tmp)


def t_choice_kill_merge_failed_names():
    """[選擇點變異加速第二段 S8] 合併失敗名單從寬:失敗案例 `p.K::aCase[1]`、`p.K::aCase[2]`、合併道 aCase → 名單 [aCase];合併道 foo 與 A.foo、
    失敗 `p.A::foo` → 兩支都列、照合併道原排序。回傳形狀照舊是 (類, 原因, 計不計斷路器)。判準來源:計劃預期值表 S8。
    翻紅釘:要求恰好一筆 → 第一案(兩筆對到 aCase)空而紅;只認等於 → 第二案缺 A.foo 或 foo 而紅;照字母排 → 第三案順序紅。"""
    m = _load_lumos_inproc()
    tq = m._secev_tq()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    fail = '<failure message="m">x</failure>'
    try:
        def go(cases, names):
            (tmp / "TEST-x.xml").write_text('<testsuite name="x" tests="%d">%s</testsuite>' % (len(cases), "".join(
                f'<testcase classname="{cl}" name="{nm}">{fail if bad else ""}</testcase>' for cl, nm, bad in cases)), encoding="utf-8")
            out = []
            return m._choice_merge_classify(1, "", False, str(tmp), names, tq, failed=out), out
        got, out = go([("p.K", "aCase[1]", True), ("p.K", "aCase[2]", True), ("p.K", "bCase", False)], ["aCase", "bCase"])
        check("S8 參數化兩筆失敗 → 名單 [aCase]、回傳照舊", got == ("fail", "有失敗", False) and out == ["aCase"], f"{got} {out}")
        got, out = go([("p.A", "foo", True), ("p.B", "bar", False)], ["A.foo", "foo", "bar"])
        check("S8 合併道 A.foo 與 foo、失敗 p.A::foo → 名單 [A.foo, foo]", out == ["A.foo", "foo"], str(out))
        got, out = go([("p.A", "foo", True), ("p.B", "bar", False)], ["foo", "bar", "A.foo"])
        check("S8 名單照合併道原排序(foo 在 A.foo 前)", out == ["foo", "A.foo"], str(out))
        got, out = go([("p.A", "xfoo", True), ("p.B", "bar", False)], ["foo", "bar"])
        check("S8 ★對照★ 只在名字中段吻合不算(xfoo 不對到 foo)→ 名單空", got[0] == "fail" and out == [], f"{got} {out}")
    finally:
        _ck_cleanup(tmp)


def t_choice_kill_merge_event_fields():
    """[選擇點變異加速第二段 S9] 一個壞法快篩有失敗、逐支 2 次 → choice-kill 事件 merge_kind {平台: fail}、single_runs 2;沒跑快篩的平台組記 none;
    讀沒有這兩欄的舊帳 → gov 的 ck 當空字典(每個平台都當 none)與 0。判準來源:計劃預期值表 S9(merge_kind {p1: fail, p2: none}、single_runs 2;舊帳 none 與 0)。
    翻紅釘:single_runs 算進基準或合併呼叫 → 不是 2 而紅;沒跑快篩的平台漏記 → p2 那條紅;ck 少欄 → 舊帳那條紅。"""
    import contextlib
    import io
    import json as _j
    import types
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    roots = []
    b, c = "bravoCase", "charlieCase"
    try:
        root, fake = _ckm_repo(2, {c: {"kill": [1]}, "__mfail__": {"1": [b, c]}})
        roots += [root, fake]
        log = tmp / "run.log"
        r = _ck_run(root, fake, runlog=log)
        ph = _ckm_phase(_ckm_calls(log))
        evs = _ck_by_file(_ck_gov(root, kind="choice-kill"))
        e1, e2 = evs.get(_ck_fp(1, 2), {}), evs.get(_ck_fp(2, 2), {})
        check("S9 壞法 1:合併後逐支 b、c(兩次)", ph.get("1") == [",".join(_CKM_TESTS), b, c], f"{ph}\n{r.stderr[-300:]}")
        check("S9 壞法 1 事件 merge_kind {kotlin-junit: fail}、single_runs 2", e1.get("merge_kind") == {"kotlin-junit": "fail"} and e1.get("single_runs") == 2, str(e1))
        check("S9 ★對照★ 壞法 2 快篩通過:merge_kind pass、single_runs 0", e2.get("merge_kind") == {"kotlin-junit": "pass"} and e2.get("single_runs") == 0, str(e2))
        # 兩個平台組:app 快篩有失敗、lib 沒跑快篩
        m = _load_lumos_inproc()
        loc = f"{_CHOICE_MAIN}:5"
        names = (("app", "aCase"), ("app", "bCase"), ("lib", "kCase"))
        tests = [{"plat": p, "name": n, "ref": f"{p}:{n}", "clauses": [f"Projects/選擇_計劃#S{i}"], "plans": ["Projects/選擇_計劃.md"],
                  "keys": [("Projects/選擇_計劃.md", i)]} for i, (p, n) in enumerate(names, 1)]
        kr = m._ChoiceKillRun(types.SimpleNamespace(find=lambda _n: "Projects/選擇_計劃.md"), Path("/nonexistent"), "d" * 40,
                              {"tests": tests, "live": ["Projects/選擇_計劃.md"]}, {}, "s" * 16, 60)
        kr.out = io.StringIO()
        ident = {"file": _CHOICE_MAIN, "fp": "f" * 16, "row": "C-7", "old": "o", "new": "n", "new_sha": "a" * 16}
        kr.plan_of[loc] = {"x": {"file": _CHOICE_MAIN, "line": 5, "fp": "f" * 16, "mutant": {"row": "C-7", "identity": ident}}, "order": list(names),
                           "tests": {(t["plat"], t["name"]): t for t in tests}, "rows": {}, "done": False, "plats": {("app", None), ("lib", None)}}
        kr.recipes = [{"invariant": f"{loc}|{n}", "test": n, "platform": p, "file": _CHOICE_MAIN, "old": "o", "new": "n", "group": loc} for p, n in names]
        got = []

        def fake_gk(env, node, recipes_override=None, on_row=None, merge=None, **_kw):
            merge.kinds[(("app", None), loc)] = "fail"
            for rr in recipes_override:
                on_row({"recipe_id": m._kill_recipe_id("Projects/選擇_計劃.md", rr), "platform": rr["platform"], "group": rr["group"], "verdict": "survived",
                        "weak": False, "weak_why": [], "detail": "", "compile_error": False, "fail_excerpt": "", "ran_solo": rr["platform"] == "app"})
            return 0
        saved = (m.cmd_guard_kill, m._choice_record)
        m.cmd_guard_kill, m._choice_record = fake_gk, (lambda _rr, _h, extra: got.append(extra) or True)
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                kr.run()
        finally:
            m.cmd_guard_kill, m._choice_record = saved
        check("S9 兩平台:merge_kind {app: fail, lib: none}、single_runs 2", got and got[0].get("merge_kind") == {"app": "fail", "lib": "none"}
              and got[0].get("single_runs") == 2, str(got)[:400])
        # 舊帳:拿掉兩欄後 gov 讀成空字典與 0
        p = Path(root) / "docs" / ".governance-log.jsonl"
        old = dict(e1, token="0" * 16, fp="9" * 16)
        old.pop("merge_kind", None)
        old.pop("single_runs", None)
        with open(p, "a", encoding="utf-8") as fh:
            fh.write(_j.dumps(old, ensure_ascii=False) + "\n")
        seen = []
        saved = m._render_gov_choice
        m._render_gov_choice = lambda rows: seen.extend(rows)
        o_cwd = _os_mod.getcwd()
        try:
            _os_mod.chdir(root)
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                m.cmd_gov(m.Env(Path(root) / _KSP_V), stats=True)
        finally:
            _os_mod.chdir(o_cwd)
            m._render_gov_choice = saved
        ck = {(rw.get("ck") or {}).get("fp"): rw.get("ck") or {} for rw in seen if rw.get("gate") == "choice-kill" and rw.get("kind") == "choice-kill"}
        check("S9 gov 讀帳:新帳 ck 帶 merge_kind、single_runs", ck.get(_ck_fp(1, 2), {}).get("merge_kind") == {"kotlin-junit": "fail"}
              and ck.get(_ck_fp(1, 2), {}).get("single_runs") == 2, str(ck)[:400])
        check("S9 gov 讀帳:缺兩欄的舊帳讀成空字典(都當 none)與 0", ck.get("9" * 16, {}).get("merge_kind") == {} and ck.get("9" * 16, {}).get("single_runs") == 0,
              str(ck.get("9" * 16)))
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_kill_merge_off_reasons():
    """[選擇點變異加速第二段 S10] 一個平台組因指令過長、名稱檢查沒過、合併道不足 2 支、合併基準有支對不到名字而不合併 → 各印一行、merge_off 分別記
    指令過長、名稱檢查沒過、合併道不足 2 支、合併基準:對不到名字;兩平台組一個合併、一個合併基準逾時 → merge_off 只有後者、值是「合併基準:逾時」。
    另:時限門排最後(時限不夠、名稱也沒過 → 記名稱檢查沒過)。判準來源:計劃預期值表 S10。
    原因只記在 mg.plats(啟用的是 (True, ""),不合併的是 (False, 原因));run 的 merge_off 由它算出(代碼審 code-選擇點變異加速第二段 r1 a1)。
    補案(r1 i5、b1):指令形狀不支援、平台不穩或筆記未提交、讀結果檔的模組不在、結果資料夾不在工作樹各一案;只守 1 支(去重後)而時限也不夠 → 記合併道不足 2 支、
    不印時限提示(照提示帶大時限也不會合併)。
    翻紅釘:合併基準的原因照 _CHOICE_MERGE_BASE_WHY 換字或帶數字 → 對不到名字那案紅;啟用的平台也算進 merge_off → 兩平台那案紅;時限門不在最後 → 對照那案記時限不夠而紅;
    不足 2 支的判斷在時限門之後 → 只守 1 支那案記時限不夠而紅。
    r2 e1:量基準途中總時限用完(沒收到訊號)→ 記「時限到」(不是「中斷」)、不印;翻紅釘:不看 mg.interrupted 一律記中斷 → 那案紅。
    r3 n1:run 事件的 interrupted 與 merge_off 從真的 cmd_choice_kill 讀(行程內跑、總時限 4 秒);翻紅釘:interrupted 改成總時限到也算 → 紅;一律記中斷 → 紅。
    r3 b1:量最後一支單支基準時停下(總時限到或收到訊號),合併道不足 2 支那個 return 前要先看停止旗標;翻紅釘:不看 → 記合併道不足 2 支、印「照逐支跑」而紅。"""
    import contextlib
    import io
    import types
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    roots = []
    long_names = [f"n{i:05d}" + "x" * 30 for i in range(1100)]
    try:
        two = ["aCase", "bCase"]
        saved_tq = m._secev_tq
        for label, methods, rem, why, kw, no_tq in (("指令過長", long_names, 10 ** 6, "指令過長", {}, False),
                                                    ("名稱檢查沒過", ["aCase", "b,Case"], 10 ** 6, "名稱檢查沒過", {}, False),
                                                    ("名稱沒過而且時限也不夠(時限門最後判)", ["aCase", "b,Case"], 1.0, "名稱檢查沒過", {}, False),
                                                    ("指令形狀不支援(非 Gradle)", two, 10 ** 6, "指令形狀不支援", {"run_cmd": "{python} tests/run.py {method}"}, False),
                                                    ("平台標 flaky", two, 10 ** 6, "平台不穩或筆記未提交", {"flaky": True}, False),
                                                    ("計劃筆記有未提交改動", two, 10 ** 6, "平台不穩或筆記未提交", {"node_dirty": True}, False),
                                                    ("讀結果檔的模組不在", two, 10 ** 6, "讀結果檔的模組不在", {}, True),
                                                    ("結果資料夾不在工作樹(-p 絕對路徑)", two, 10 ** 6, "結果資料夾不在工作樹",
                                                     {"run_cmd": f"gradlew -p {tmp.parent / 'elsewhere-ckm'} :app:testDebugUnitTest --tests '*{{method}}'"}, False),
                                                    ("只守 1 支(去重)而時限也不夠", ["aCase", "aCase"], 1.0, "合併道不足 2 支", {}, False)):
            mg = m._KillMerge(_ckm_time.monotonic() + 10 ** 6)
            mg.remaining = lambda rem=rem: rem
            err = io.StringIO()
            m._secev_tq = (lambda: None) if no_tq else saved_tq
            try:
                with contextlib.redirect_stderr(err):
                    got = m._kill_merge_ready(mg, _ckm_ready_ctx(tmp, **kw), methods)
            finally:
                m._secev_tq = saved_tq
            check(f"S10 {label} → 不合併、mg.plats {{app: (False, {why})}}、印一行", got is None and mg.plats == {("app", None): (False, why)}
                  and err.getvalue() == f"⚠ app:這次不合併({why}),照逐支跑\n", f"{got} {mg.plats} {err.getvalue()!r}")
        jobs = []
        for i, beh in enumerate(({"bravoCase": {"base_red": True}, "charlieCase": {"base_red": True}}, {"__merge__": {"base": "misname"}})):
            root, fake = _ckm_repo(2, beh)
            roots += [root, fake]
            jobs.append((root, fake, (), tmp / f"{i}.log", "3", {}))
        rs = _ckm_run_many(jobs)
        for (label, why, line), job, r in zip((("合併道不足 2 支", "合併道不足 2 支", "⚠ kotlin-junit:這次不合併(合併道不足 2 支),照逐支跑"),
                                               ("合併基準有支對不到名字", "合併基準:對不到名字", "⚠ kotlin-junit:1 支對不到結果檔裡的名字,這個平台組這次不合併")), jobs, rs):
            runs = _ck_gov(job[0], kind="run")
            check(f"S10 {label} → run 的 merge_off {{kotlin-junit: {why}}}", runs and runs[-1].get("merge_off") == {"kotlin-junit": why}, f"{runs}\n{r.stderr[-400:]}")
            check(f"S10 {label} → 標準錯誤一行「{line}」(只一行)", r.stderr.count(line) == 1 and r.stderr.count("這次不合併") == 1, r.stderr[-400:])
        cfg = {"platforms": {"app": {"profile": "kotlin-junit", "root": ".", "run_cmd": _CKM_CMD},
                             "lib": {"profile": "kotlin-junit", "root": ".", "run_cmd": _CKM_CMD}}, "default_platform": "app"}
        root, fake = _ckm_repo(2, {"__merge_by__": {"kiloCase,limaCase": {"base": "hang"}}}, tests=("alphaCase", "bravoCase", "kiloCase", "limaCase"), config=cfg)
        roots += [root, fake]
        mg = m._KillMerge(_ckm_time.monotonic() + 600)
        recs = _ckm_recipes([1], tests=("alphaCase", "bravoCase"), plat="app") + _ckm_recipes([1], tests=("kiloCase", "limaCase"), plat="lib")
        _rc, _o, err = _ckm_inproc(root, fake, lambda mm: mm.cmd_guard_kill(
            mm.Env(Path(root) / _KSP_V), "Projects/選擇_計劃", recipes_override=recs, source="choice-kill", stop_group_on=mm._CHOICE_STOP_ON,
            on_row=lambda _r: None, should_stop=lambda: False, merge=mg), log=tmp / "two.log")
        check("S10 兩平台:app 合併、lib 合併基準逾時 → mg.plats {app: 啟用, lib: (False, 合併基準:逾時)}",
              mg.plats == {("app", None): (True, ""), ("lib", None): (False, "合併基準:逾時")}, f"{mg.plats}\n{err[-300:]}")
        kr = types.SimpleNamespace(merge=mg, judged={}, plan_of={}, stats={"killed": 0, "survived": 0, "no_result": 0}, run_id="r", blobs=[],
                                   interrupted=False, tests_sha="s", t0=_ckm_time.monotonic(), head="d" * 40, wrote_fail=0)
        got = []
        saved = m._choice_gate_event
        m._choice_gate_event = lambda rr, kind, note, what, **kw: got.append(kw.get("extra")) or True
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                m._choice_kill_report(kr, {"changed": 0, "lines": [], "ast_grep": "", "unverified": []}, Path(root), "d" * 40, {}, [], 0, 0, 30, 60)
        finally:
            m._choice_gate_event = saved
        check("S10 兩平台:run 的 merge_off 只有 {lib: 合併基準:逾時}(啟用的不算)", got and got[0].get("merge_off") == {"lib": "合併基準:逾時"}, str(got)[:300])
        # 代碼審 r2 e1:量基準途中總時限用完(不是訊號)→ 記「時限到」、不印;run 的 interrupted 是假(照 t_choice_kill_merge_edges 的卡線:單支 2 秒、3 秒停)
        root, fake = _ckm_repo(2, {"__base_sleep__": 2}, tests=_CKM_TESTS + ("deltaCase",))
        roots += [root, fake]
        mg = m._KillMerge(_ckm_time.monotonic() + 600)

        def fn(mm, mg=mg, root=root):
            stop_at = _ckm_time.monotonic() + 3
            return mm.cmd_guard_kill(mm.Env(Path(root) / _KSP_V), "Projects/選擇_計劃", recipes_override=_ckm_recipes([1, 2], tests=_CKM_TESTS + ("deltaCase",)),
                                     source="choice-kill", stop_group_on=mm._CHOICE_STOP_ON, on_row=lambda _r: None,
                                     should_stop=lambda: _ckm_time.monotonic() >= stop_at, merge=mg)
        _rc, _o, err = _ckm_inproc(root, fake, fn, log=tmp / "deadline.log")
        check("r2 e1 量基準途中總時限到 → mg.plats {kotlin-junit: (False, 時限到)}、沒收到訊號、不印「這次不合併」",
              mg.plats == {("kotlin-junit", None): (False, "時限到")} and mg.interrupted is False and "這次不合併" not in err, f"{mg.plats} {mg.interrupted}\n{err[-300:]}")
        # 代碼審 r3 n1:run 事件要從真的 choice-kill 讀(原本手建 kr 餵 _choice_kill_report,interrupted 恆假)。行程內跑 cmd_choice_kill:
        # 單價縮成 0.1 秒讓時限門過、總時限 4 秒;守 alpha(快)與 bravo(單支基準睡 8 秒)→ bravo 被剩下時限截斷時總時限已用完 → 記時限到、整次停
        root, fake = _ckm_repo(1, {"__base_sleep_by__": {"bravoCase": 8}}, tests=("alphaCase", "bravoCase"))
        roots += [root, fake]
        saved_unit = m._CHOICE_MERGE_UNIT_SECS
        m._CHOICE_MERGE_UNIT_SECS = 0.1
        try:
            _rc, _o, err = _ckm_inproc(root, fake, lambda mm, root=root: mm.cmd_choice_kill(mm.Env(Path(root) / _KSP_V), diff="main..HEAD", max_seconds=4.0),
                                       log=tmp / "real-deadline.log")
        finally:
            m._CHOICE_MERGE_UNIT_SECS = saved_unit
        runs = _ck_gov(root, kind="run")
        check("r3 n1 真的 choice-kill 量基準途中總時限用完 → run 的 interrupted 假、merge_off {kotlin-junit: 時限到}、不印「這次不合併」",
              len(runs) == 1 and runs[0].get("interrupted") is False and runs[0].get("merge_off") == {"kotlin-junit": "時限到"} and "這次不合併" not in err,
              f"{runs}\n{err[-400:]}")
        # 代碼審 r3 b1:_kill_merge_base 的「合併道不足 2 支」「基準量不齊」兩個 return 前先看停止旗標。守 a、b、c,b、c 單支基準紅、c 睡 3 秒;
        # 停止旗標在量 c 的時候變真 → 不記合併道不足 2 支、不印「照逐支跑」,收到訊號記中斷、總時限到記時限到
        import threading
        for label, want in (("總時限到", "時限到"), ("收到訊號", "中斷")):
            root, fake = _ckm_repo(1, {"bravoCase": {"base_red": True}, "charlieCase": {"base_red": True}, "__base_sleep_by__": {"charlieCase": 3}})
            roots += [root, fake]
            mg = m._KillMerge(_ckm_time.monotonic() + 600)

            def fn(mm, mg=mg, root=root, want=want):
                stop_at = _ckm_time.monotonic() + 1.5
                if want == "中斷":   # should_stop 恆假:只靠 mg.interrupted 這一半判(總時限那案只靠 should_stop 那一半,兩半各有一案守)
                    threading.Timer(1.5, mg.on_signal).start()
                    stop = lambda: False   # noqa: E731
                else:
                    stop = lambda: _ckm_time.monotonic() >= stop_at   # noqa: E731
                return mm.cmd_guard_kill(mm.Env(Path(root) / _KSP_V), "Projects/選擇_計劃", recipes_override=_ckm_recipes([1]), source="choice-kill",
                                         stop_group_on=mm._CHOICE_STOP_ON, on_row=lambda _r: None, should_stop=stop, merge=mg)
            _rc, _o, err = _ckm_inproc(root, fake, fn, log=tmp / f"b1-{want}.log")
            check(f"r3 b1 量最後一支單支基準時{label} → mg.plats {{kotlin-junit: (False, {want})}}、不印「這次不合併」",
                  mg.plats == {("kotlin-junit", None): (False, want)} and "這次不合併" not in err, f"{mg.plats}\n{err[-300:]}")
    finally:
        _ck_cleanup(*roots, tmp)


# ── 選擇點變異加速第五段(Projects/選擇點變異加速第五段_計劃):合併基準有失敗時移出紅的測試、剩下的再跑合併基準 ──
# 判準來源:計劃〈預期值表〉S1–S5 各列(輸入照抄、預期照抄;S6 是 manual)。假 Gradle 同上(_CKM_GRADLE),新鍵 __mfail_by__
# ({這次帶的測試名用逗號接起來: {狀態: [紅的名字]}})造得出「移出後通過」。
_CKM_T4 = ("alphaCase", "bravoCase", "charlieCase", "deltaCase")
_CKM_ABCD, _CKM_ACD, _CKM_AD = "alphaCase,bravoCase,charlieCase,deltaCase", "alphaCase,charlieCase,deltaCase", "alphaCase,deltaCase"


def _ckm_iso_base(m, tmp, plan, spend, rem, between=None, names=("aCase", "bCase", "cCase", "dCase")):
    """行程內直接跑 _kill_merge_base(合併道 aCase、bCase、cCase、dCase,單支基準各 10 秒已量好):假 _kill_run 照 plan[第幾次] 寫結果檔
    (列在裡面的那幾支紅)、剩下的總時限每次扣 spend[第幾次] → (回傳值或例外, [(上限, 指令)…], mg, 標準錯誤)。"""
    import contextlib
    import io
    import types
    names = list(names)
    sh = m._choice_merge_shape(_CKM_CMD)
    cmd_of = {n: m._run_cmd_expand(_CKM_CMD, n, name_filter="ident") for n in names}
    rdir = tmp / "rd"
    calls, state = [], {"rem": float(rem)}

    def fake_run(cmd, cwd, timeout, keep_re=None, started=None, merge=None):
        k = len(calls)
        calls.append((timeout, cmd))
        got = _ckm_re.findall(r"--tests '\*(\w+)'", cmd)
        red = plan[k]
        rdir.mkdir(parents=True, exist_ok=True)
        (rdir / "TEST-x.VmTest.xml").write_text('<testsuite name="x.VmTest" tests="%d">%s</testsuite>' % (len(got), "".join(
            '<testcase name="%s" classname="x.VmTest">%s</testcase>' % (n, '<failure message="m">x</failure>' if n in red else "") for n in got)),
            encoding="utf-8")
        state["rem"] -= spend[k]
        return (1 if red else 0), "", float(spend[k]), False
    mg = m._KillMerge(_ckm_time.monotonic() + 600)
    mg.remaining = lambda: state["rem"]
    cx = types.SimpleNamespace(plat="kotlin", gkey=("kotlin", None), module=None, run_cmd=_CKM_CMD, baselines={cmd_of[n]: (0, "", 10.0, False, False) for n in names},
                               hk=types.SimpleNamespace(between=between or (lambda: None), should_stop=None), floor=2.0, run_dir=str(tmp),
                               mstate={"r": 0, "unsure": set()}, merge_need=None)
    shx = dict(sh, rdir=str(rdir), tq=m._secev_tq(), init=None)
    saved = m._kill_run
    err = io.StringIO()
    try:
        m._kill_run = fake_run
        with contextlib.redirect_stderr(err):
            try:
                got = m._kill_merge_base(mg, cx, names, "ident", shx)
            except m._KillHalt as e:
                got = e
    finally:
        m._kill_run = saved
    return got, calls, mg, err.getvalue()


def t_choice_kill_merge_isolate_failing():
    """[選擇點變異加速第五段 S1、S3、S4] 合併基準有失敗 → 結果檔紅的那幾支移出合併道、剩下的再跑合併基準,通過就照剩下的合併。判準來源:計劃預期值表 S1、S3、S4。
    S1:a、b、c、d 合併基準 b 紅、a、c、d 通過 → 照 a、c、d 合併、標準錯誤印「合併基準有 1 支只在一起跑時紅,移出合併道、逐支跑:bravoCase」、
    run 的 merge_isolated {kotlin: {lane 4, n 1, names [bravoCase]}}、merge_off 沒有 kotlin、--json 的 stdout 整份解析得了;第一次帶腳本沒結果檔、
    不帶後 b 紅、移出後通過 → merge_init_off 有 kotlin、之後快篩不帶腳本。
    S3:b 紅、再 c 紅、第二次移出重跑通過 → 照 a、d、names [b, c];第二次移出重跑仍紅 → 不合併、原因照舊、沒有 merge_isolated;剩不到 2 支、紅案例(全部或部分)
    對不到合併道 → 不重跑;移出重跑前收到停止訊號 → 不重跑。
    S4:逾時、rc 1、編不過 → 不移出(只一次合併基準);移出重跑上限照剩下的總時限重算(單支各 10 秒共 40、剩 50、第一次花 45 → 上限 ≤ 5)。
    翻紅釘:不移出 → S1、S3 合併那幾案不合併而紅;不看次數上限 → 第二次仍紅那案多跑而紅;回傳第一次的指令 → 「回傳通過那次」紅;
    不看對不到 → 部分對不到那案重跑而紅;不先看停止旗標 → 停止那案多一次呼叫而紅;不帶上限重算 → 上限那條紅;
    只在第一次那條路記不帶腳本 → 帶腳本那案 merge_init_off 空而紅。S4 前三案是對照(新程式只在「有失敗」才收得到名單),守的是不把其他類當成可移出。"""
    import json as _j
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    roots = []
    try:
        # S4 上限、S1 回傳通過那次:第一次 b 紅花 45 秒,剩 5 秒;重跑 a、c、d 通過花 3 秒
        got, calls, mg, err = _ckm_iso_base(m, tmp, [["bCase"], []], [45, 3], 50)
        check("S4 第一次合併基準上限 = min(max(40 × 2, 下限), 剩 50) = 50;移出重跑上限 ≤ 5",
              len(calls) == 2 and calls[0][0] == 50.0 and calls[1][0] <= 5.0, str([c[0] for c in calls]))
        check("S1 回傳的合併道是 a、c、d,合併指令與耗時是通過那一次的(不含 bCase、3 秒)",
              isinstance(got, tuple) and got[0] == ["aCase", "cCase", "dCase"] and got[1] == calls[1][1] and "bCase" not in got[1] and got[2] == 3.0, str(got))
        check("S1 mg.isolated {kotlin: {lane 4, n 1, names [bCase]}}", mg.isolated == {("kotlin", None): {"lane": 4, "n": 1, "names": ["bCase"]}}, str(mg.isolated))
        check("S1 標準錯誤印「⚠ kotlin:合併基準有 1 支只在一起跑時紅,移出合併道、逐支跑:bCase」",
              "⚠ kotlin:合併基準有 1 支只在一起跑時紅,移出合併道、逐支跑:bCase\n" in err and "不合併" not in err, err)
        # S3 次數上限(移出重跑最多 2 次):五支 a–e,b 紅、c 紅、d 紅、之後才會通過 → 第二次移出重跑仍紅就停、不合併(第三次不跑)
        got, calls, mg, err = _ckm_iso_base(m, tmp, [["bCase"], ["cCase"], ["dCase"], []], [1, 1, 1, 1], 500,
                                            names=("aCase", "bCase", "cCase", "dCase", "eCase"))
        check("S3 移出重跑最多 2 次:第二次仍紅 → 共 3 次合併基準、不合併、不記 isolated",
              got is None and len(calls) == 3 and mg.isolated == {} and mg.plats.get(("kotlin", None)) == (False, "合併基準:有失敗"), f"{got} {len(calls)} {mg.plats}")
        # S3 停止訊號:第二次 between(移出重跑之前)丟 _KillHalt
        n_between = [0]

        def between():
            n_between[0] += 1
            if n_between[0] >= 2:
                raise m._KillHalt()
        got, calls, mg, err = _ckm_iso_base(m, tmp, [["bCase"], []], [1, 1], 500, between=between)
        check("S3 移出重跑之前收到停止訊號 → 丟 _KillHalt、只跑了第一次合併基準、不記 isolated",
              isinstance(got, m._KillHalt) and len(calls) == 1 and mg.isolated == {}, f"{got} {calls} {mg.isolated}")
        # 真跑(假 Gradle):一個壞法、守 a、b、c、d
        cfg = {"platforms": {"kotlin": {"profile": "kotlin-junit", "root": ".", "run_cmd": _CKM_CMD}}, "default_platform": "kotlin"}
        cases = (("S1 移出 b 後通過", {"__mfail_by__": {_CKM_ABCD: {"base": ["bravoCase"]}}}),
                 ("S1 帶腳本沒結果檔、不帶後 b 紅、移出後通過", {"__init_reject__": True, "__mfail_by__": {_CKM_ABCD: {"base": ["bravoCase"]}}}),
                 ("S3 兩次移出後通過", {"__mfail_by__": {_CKM_ABCD: {"base": ["bravoCase"]}, _CKM_ACD: {"base": ["charlieCase"]}}}),
                 ("S3 第二次移出重跑仍紅", {"__mfail_by__": {_CKM_ABCD: {"base": ["bravoCase"]}, _CKM_ACD: {"base": ["charlieCase"]},
                                                         _CKM_AD: {"base": ["alphaCase"]}}}),
                 ("S3 剩不到 2 支", {"__mfail_by__": {_CKM_ABCD: {"base": ["alphaCase", "bravoCase", "charlieCase"]}}}),
                 ("S3 部分對不到", {"__mfail_by__": {_CKM_ABCD: {"base": ["bravoCase", "zuluCase"]}}}),
                 ("S3 全部對不到", {"__mfail_by__": {_CKM_ABCD: {"base": ["zuluCase"]}}}),
                 ("S4 逾時", {"__merge__": {"base": "hang"}}),
                 ("S4 rc 1", {"__merge__": {"base": "rc1"}}),
                 ("S4 編不過", {"__merge__": {"base": "compile"}}))
        jobs = []
        for i, (_l, beh) in enumerate(cases):
            root, fake = _ckm_repo(1, beh, tests=_CKM_T4, config=cfg)
            roots += [root, fake]
            jobs.append((root, fake, (), tmp / f"c{i}.log", "3", {}))
        rs = _ckm_run_many(jobs)
        res = {}
        for (label, _b), job, r in zip(cases, jobs, rs):
            rows = _ck_log(job[3])
            starts = [x for x in rows if len(x) > 2 and x[2] == "start"]
            runs = _ck_gov(job[0], kind="run")
            res[label] = (rows, [x[0] for x in starts if "," in x[0] and x[1] == "base"], _ckm_phase(_ckm_calls(job[3])), runs[-1] if runs else {}, r)
        nomerge = "⚠ kotlin:合併基準有失敗(只在一起跑時紅),這個平台組這次不合併、照逐支跑"
        for label, base_seq, first, iso in (("S1 移出 b 後通過", [_CKM_ABCD, _CKM_ACD], _CKM_ACD, {"lane": 4, "n": 1, "names": ["bravoCase"]}),
                                            ("S1 帶腳本沒結果檔、不帶後 b 紅、移出後通過", [_CKM_ABCD, _CKM_ABCD, _CKM_ACD], _CKM_ACD,
                                             {"lane": 4, "n": 1, "names": ["bravoCase"]}),
                                            ("S3 兩次移出後通過", [_CKM_ABCD, _CKM_ACD, _CKM_AD], _CKM_AD, {"lane": 4, "n": 2, "names": ["bravoCase", "charlieCase"]})):
            rows, bseq, ph, last, r = res[label]
            check(f"{label}:合併基準依序 {bseq}", bseq == base_seq, f"{bseq}\n{r.stderr[-400:]}")
            check(f"{label}:壞法的快篩照移出後的合併道({first})、被移出的逐支補跑",
                  (ph.get("1") or [""])[0] == first and ph.get("1")[1:] == list(iso["names"]), f"{ph}\n{r.stderr[-300:]}")
            check(f"{label}:run 的 merge_isolated {{kotlin: {iso}}}、merge_off 沒有 kotlin",
                  last.get("merge_isolated") == {"kotlin": iso} and "kotlin" not in (last.get("merge_off") or {}), str(last)[-500:])
            line = f"⚠ kotlin:合併基準有 {iso['n']} 支只在一起跑時紅,移出合併道、逐支跑:{'、'.join(iso['names'])}"
            check(f"{label}:那行警示只在標準錯誤", line in r.stderr and "只在一起跑時紅" not in r.stdout and nomerge not in r.stderr, r.stderr[-400:])
        rows, _bseq, ph, last, r = res["S1 帶腳本沒結果檔、不帶後 b 紅、移出後通過"]
        inits = [x for x in rows if len(x) > 2 and x[2] == "init"]
        check("S1 帶腳本那案:merge_init_off {kotlin: 找不到 JUnit 結果檔}、只有第一次合併基準帶腳本(快篩不帶)",
              last.get("merge_init_off") == {"kotlin": "找不到 JUnit 結果檔"} and len(inits) == 1 and inits[0][0] == _CKM_ABCD, f"{inits}\n{str(last)[-300:]}")
        check("S1 ★對照★ 不帶腳本那案 merge_init_off 空", res["S1 移出 b 後通過"][3].get("merge_init_off") == {}, str(res["S1 移出 b 後通過"][3])[-300:])
        # gov 讀帳:新帳 run 那筆的 ck 帶 merge_isolated;拿掉這欄的舊帳讀成空字典
        root0 = jobs[0][0]
        last0 = res["S1 移出 b 後通過"][3]
        with open(Path(root0) / "docs" / ".governance-log.jsonl", "a", encoding="utf-8") as fh:
            old = dict(last0, token="3" * 16, run_id="oldrun5")
            old.pop("merge_isolated", None)
            fh.write(_j.dumps(old, ensure_ascii=False) + "\n")
        rck = {(rw.get("ck") or {}).get("run_id") or rw.get("run_id"): rw.get("ck") or {} for rw in _ckm_gov_ck(m, root0) if rw.get("kind") == "run"}
        check("S1 gov 讀帳:新帳 run 那筆 ck 帶 merge_isolated、缺欄的舊帳讀成空字典",
              rck.get(last0.get("run_id"), {}).get("merge_isolated") == {"kotlin": {"lane": 4, "n": 1, "names": ["bravoCase"]}}
              and rck.get("oldrun5", {}).get("merge_isolated") == {}, str({k: v.get("merge_isolated") for k, v in rck.items()}))
        for label, base_seq, why in (("S3 第二次移出重跑仍紅", [_CKM_ABCD, _CKM_ACD, _CKM_AD], "合併基準:有失敗"),
                                     ("S3 剩不到 2 支", [_CKM_ABCD], "合併基準:有失敗"),
                                     ("S3 部分對不到", [_CKM_ABCD], "合併基準:有失敗"),
                                     ("S3 全部對不到", [_CKM_ABCD], "合併基準:有失敗"),
                                     ("S4 逾時", [_CKM_ABCD], "合併基準:逾時"),
                                     ("S4 rc 1", [_CKM_ABCD], "合併基準:rc 不是 0"),
                                     ("S4 編不過", [_CKM_ABCD], "合併基準:編不過")):
            rows, bseq, ph, last, r = res[label]
            check(f"{label}:合併基準依序 {base_seq}、不合併(壞法階段沒有合併呼叫)", bseq == base_seq and ph.get("1") == list(_CKM_T4),
                  f"{bseq} {ph}\n{r.stderr[-400:]}")
            check(f"{label}:merge_off {{kotlin: {why}}}、沒有 merge_isolated、不印移出那行",
                  (last.get("merge_off") or {}).get("kotlin") == why and last.get("merge_isolated") == {} and "移出合併道" not in r.stderr, f"{str(last)[-400:]}\n{r.stderr[-300:]}")
        check("S3 第二次移出重跑仍紅:原因照現在印「合併基準有失敗(只在一起跑時紅)」", nomerge in res["S3 第二次移出重跑仍紅"][4].stderr,
              res["S3 第二次移出重跑仍紅"][4].stderr[-300:])
        # S1 --json:guard-kill 帶 --json(行程內,merge 有給)→ stdout 整份解析得了,警示在標準錯誤
        root, fake = _ckm_repo(1, {"__mfail_by__": {_CKM_ABCD: {"base": ["bravoCase"]}}}, tests=_CKM_T4)
        roots += [root, fake]
        mgj = m._KillMerge(_ckm_time.monotonic() + 600)
        _rc, out, err = _ckm_inproc(root, fake, lambda mm: mm.cmd_guard_kill(
            mm.Env(Path(root) / _KSP_V), "Projects/選擇_計劃", recipes_override=_ckm_recipes([1], tests=_CKM_T4), source="choice-kill",
            stop_group_on=mm._CHOICE_STOP_ON, on_row=lambda _r: None, should_stop=lambda: False, merge=mgj, as_json=True), log=tmp / "json.log")
        try:
            parsed = _j.loads(out)
        except ValueError:
            parsed = None
        check("S1 --json 的 stdout 整份解析得了、警示只在標準錯誤", isinstance(parsed, dict) and "results" in parsed
              and "合併基準有 1 支只在一起跑時紅" in err and "只在一起跑時紅" not in out, f"{out[-300:]}\n{err[-300:]}")
    finally:
        _ck_cleanup(*roots, tmp)


def t_choice_kill_merge_isolate_solo():
    """[選擇點變異加速第五段 S2] 移出了 b、壞法守 a、b、c,快篩(a、c)通過 → 只逐支補跑 b(a、c 不逐支、single_runs 1);b 紅判 killed by b、
    b 綠判 survived;兩種 judged 都是 single;只守 b 的壞法不開快篩、直接逐支;配方蓋滿合併道的壞法快篩不含 b。判準來源:計劃預期值表 S2。
    翻紅釘:快篩通過照舊整批交 survived → b 不補跑、壞法 1 判成存活而紅;補跑的壞法也進 mg.survived → judged merged 而紅;
    只守 b 的照開快篩 → 那案多一次合併呼叫而紅。"""
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm-"))
    roots = []
    abc = "alphaCase,bravoCase,charlieCase"
    beh = {"__mfail_by__": {abc: {"base": ["bravoCase"]}}, "bravoCase": {"kill": [1]}}
    try:
        log = tmp / "e2e.log"
        root, fake = _ckm_repo(2, beh)
        roots += [root, fake]
        r = _ck_run(root, fake, runlog=log)
        ph = _ckm_phase(_ckm_calls(log))
        check("S2 兩個壞法都只快篩 a、c(不含 b)一次、再逐支補跑 b(a、c 不逐支)",
              ph == {"1": ["alphaCase,charlieCase", "bravoCase"], "2": ["alphaCase,charlieCase", "bravoCase"]}, f"{ph}\n{r.stderr[-400:]}")
        evs = _ck_by_file(_ck_gov(root, kind="choice-kill"))
        e1, e2 = evs.get(_ck_fp(1, 2), {}), evs.get(_ck_fp(2, 2), {})
        check("S2 b 紅 → 壞法 1 killed by bravoCase、judged single、single_runs 1",
              (e1.get("verdict"), e1.get("killing_test"), e1.get("judged"), e1.get("single_runs")) == ("killed", "kotlin-junit:bravoCase", "single", 1), str(e1))
        check("S2 b 綠 → 壞法 2 survived、judged single、single_runs 1",
              (e2.get("verdict"), e2.get("judged"), e2.get("single_runs")) == ("survived", "single", 1), str(e2))
        runs = _ck_gov(root, kind="run")
        check("S2 run 那筆 merged 0、single 2", runs and (runs[-1].get("merged"), runs[-1].get("single")) == (0, 2), str(runs[-1:])[-300:])
        # 只守 b 的壞法(行程內帶臨時配方):不開快篩、直接逐支;同一次另一個守 a、b、c 的壞法照快篩 a、c 再補跑 b
        # 第三個壞法只綁留在合併道裡的 a、c(快篩全綠 → 整批判存活、進 mg.survived):給「不進 mg.survived」那條當同鍵查得到的正向對照
        root, fake = _ckm_repo(3, beh)
        roots += [root, fake]
        rows = []
        mg = m._KillMerge(_ckm_time.monotonic() + 600)
        log2 = tmp / "onlyb.log"
        _rc, _o, err = _ckm_inproc(root, fake, lambda mm: mm.cmd_guard_kill(
            mm.Env(Path(root) / _KSP_V), "Projects/選擇_計劃", recipes_override=_ckm_recipes([1], tests=("bravoCase",)) + _ckm_recipes([2])
            + _ckm_recipes([3], tests=("alphaCase", "charlieCase")),
            source="choice-kill", stop_group_on=mm._CHOICE_STOP_ON, on_row=rows.append, should_stop=lambda: False, merge=mg), log=log2)
        ph = _ckm_phase(_ckm_calls(log2))
        check("S2 只守 b 的壞法 → 不開快篩、直接逐支 b;守 a、b、c 的照快篩 a、c 再補跑 b",
              ph == {"1": ["bravoCase"], "2": ["alphaCase,charlieCase", "bravoCase"], "3": ["alphaCase,charlieCase"]}, f"{ph}\n{err[-400:]}")
        g2 = {r_["test"]: (r_["verdict"], r_["ran_solo"]) for r_ in rows if r_.get("group") == "g2"}
        check("S2 守 a、b、c 那個:a、c 是快篩交的 survived(沒逐支)、b 逐支 survived;不進 mg.survived(只守 a、c 的第三個有進)",
              g2 == {"alphaCase": ("survived", False), "charlieCase": ("survived", False), "bravoCase": ("survived", True)}
              and mg.survived.get(("kotlin-junit", None)) == {"g3"}, f"{g2} {mg.survived}")
    finally:
        _ck_cleanup(*roots, tmp)
