# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_choice_ci_git:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821


# ═══ 雲端補查:git 讀取失敗、照訊息上的指令逐字走出路(Projects/選擇點雲端補查_計劃〈改成全部維度相乘〉)═══

# 這些布局裡從來沒有的檔(工具庫裝進來的):讀它本來就失敗。程式另外列過那一版有哪些檔、確認真的沒有,所以結果不變才對;列檔那一支失敗另有一格,要擋
_CKG_ABSENT = (":scripts/", ":.lumos/vendored.json", ":.lumos/lint-waivers.json")
_CKG_SCENES = (     # 沒有失敗時會放行的布局,每一種設定各一個(失敗了還放行就是漏擋)
    {"mode": "gen", "base": 1, "flips": 2, "main": ("merge", 2, 0), "from": "develop", "join": "master", "tip": 1},
    {"mode": "skip", "base": 1, "flips": 2, "main": ("merge", 2, 0), "from": "develop", "join": "master", "tip": 1},
    {"mode": "carve", "base": 1, "flips": 2, "main": ("merge", 2, 0), "from": "develop", "join": "master", "tip": 1},
    {"mode": "decl", "base": 1, "flips": 1, "main": ("merge", 1, 0), "from": "develop", "join": "master"},
    {"mode": "decl-tests", "base": 1, "flips": 2, "main": ("own", 1), "from": "develop", "tip": 1, "bad": ("dev", 2)},       # 正在修預設分支寫壞的設定
    {"mode": "decl-tests", "base": 0, "flips": 1, "main": None, "from": "base"},                                             # 還沒跟上,但只改測試檔
)
_CKG_JUDGED = (     # 沒有失敗時要逐行查、或會擋的布局:查計劃日期、列改動、找守的測試這些 git 只有走到這裡才會用到
    {"mode": "decl", "base": 1, "from": "develop", "tip": 1},
    {"mode": "decl", "base": 1, "flips": 1, "main": ("merge", 1, 0), "from": "base", "join": "master", "tip": 1},
    {"mode": "decl", "base": 1, "from": "develop"},             # 分支拿掉宣告
)


def _ckg_each(scenes, ends=("放", "用")):
    """每個布局裡用到的每一支 git,逐支讓它一直失敗、只失敗一次 → 一直失敗要擋而且講讀取失敗,只失敗一次結果不變。"""
    for scene in scenes:
        x, used, raw = {**_CKX_PLAIN, **scene}, [], []

        def note(_x, cmd, used=used):
            used.append(cmd)
            return False
        (_x, want, real), = _ckx_run(x["mode"], [x], broke=note, raw=raw)
        check(f"S3 前提:{scene} 沒有失敗時是{'或'.join(ends)}", want == real and real in ends, f"{want} {real}\n{raw}")
        cmds = {}
        for c in used:      # 查「工具庫裝進來的檔」那四十幾支同一種寫法的只留一支
            cmds.setdefault(("show scripts/",) if c[0] == "show" and ":scripts/" in c[1] else c, c)
        rows = [{**x, "cmd": c, "times": t} for c in cmds.values() for t in ("always", "once")]
        # 安靜查詢回 1 通常是「沒有」;東西明明在(分支在、它指的內容壞了)也回 1 時,不准當成沒有
        rows += [{**x, "cmd": c, "times": "回 1"} for c in cmds.values() if c[0] == "rev-parse" and ("refs/remotes/origin/HEAD^{commit}" in c or c[-1].endswith(":.lumos/config.json"))]
        left = {}

        def fail(y, cmd, left=left):
            if "cmd" not in y or cmd != y["cmd"]:
                return False
            left[id(y)] = left.get(id(y), 0) + 1
            return "回 1" if y["times"] == "回 1" else y["times"] == "always" or left[id(y)] == 1
        raw = []
        got = _ckx_run(x["mode"], rows, broke=fail, raw=raw)
        base = real
        for (y, _w, ans), out in zip(got, raw, strict=True):
            cmd, ans = " ".join(y["cmd"]), ans.split("·")[0]
            if y["times"] == "once":
                check(f"S3 {x['mode']} 只失敗一次 → 重試後結果不變:{cmd[:90]}", ans == base and "讀取失敗" not in out, out)
            elif y["cmd"][0] == "show" and any(a in cmd for a in _CKG_ABSENT):
                check(f"S3 {x['mode']} 本來就沒有的檔,確認過真的沒有 → 結果不變:{cmd[:90]}", ans == base, out)
            else:
                check(f"S3 {x['mode']} 一直失敗{'(離開碼 1)' if y['times'] == '回 1' else ''} → 擋,講讀取失敗:{cmd[:90]}", ans == "擋" and "讀取失敗" in out, out)


def t_choice_ci_each_git_fails_loose():
    """[雲端補查 S3] 判定裡的每一支 git 逐支失敗:重試一次還不行就擋、講讀取失敗;只失敗一次結果不變。看會放寬檢查的設定那三種。
    判準來源:協調者 2026-12-30 第十輪裁定(git 失敗一律不准當成沒有紀錄,一次收完)。翻紅釘:拿掉重試 → 「只失敗一次」紅;讀不到檔頭歷史當成沒有 → 紅。"""
    _ckg_each(_CKG_SCENES[:3])


def t_choice_ci_each_git_fails_decl():
    """[雲端補查 S3] 同上,看平台宣告那三種。翻紅釘:查不到主線時當成專案沒有宣告 → 紅。"""
    _ckg_each(_CKG_SCENES[3:])


def t_choice_ci_each_git_fails_judged():
    """[雲端補查 S3] 同上,看沒有失敗時要逐行查、或會擋的布局。判準來源:第十一輪代碼審(只挑會放行的布局,查計劃日期那幾支從來沒被弄壞過)。
    翻紅釘:查計劃日期的 git 失敗時只看計劃自己寫的日期 → 紅。"""
    _ckg_each(_CKG_JUDGED, ("查", "擋"))


def _ckg_time_up(scenes):
    """時限停在每一支有時限的 git 各試一次 → 每次都擋,講時限用完。"""
    for scene in scenes:
        x, now = {**_CKX_PLAIN, **scene}, {"n": 0, "stop": None}

        def go_with(m, go, now=now):
            real = m._git_timeout

            def left(deadline, *a, **k):
                if deadline is None:
                    return real(deadline, *a, **k)
                now["n"] += 1
                return -1 if now["stop"] is not None and now["n"] > now["stop"] else real(deadline, *a, **k)
            m._git_timeout = left
            try:
                return go(m)
            finally:
                m._git_timeout = real

        def run(stop, x=x, now=now, go_with=go_with):
            now.update(n=0, stop=stop)
            raw, real = [], globals()["_cs_run"]
            globals()["_cs_run"] = lambda root, fake, go: real(root, fake, lambda m: go_with(m, go))
            try:
                return _ckx_run(x["mode"], [x], raw=raw)[0][2].split("·")[0], raw[0]
            finally:
                globals()["_cs_run"] = real
        base, _out = run(None)
        n = now["n"]
        check(f"S3 前提:{x['mode']} 有帶時限的 git", n > 5 and base in ("放", "用", "查"), f"{n} {base}")
        wrong = [(i, ans, out[:300]) for i in range(n) for ans, out in [run(i)] if ans != "擋"]
        check(f"S3 {x['mode']} 時限在 {n} 個位置各用完一次 → 每次都擋", not wrong, f"{len(wrong)} {wrong[:2]}")
        out = run(3)[1]
        check(f"S3 {x['mode']} 時限用完 → 講時限用完與怎麼變小", "時限用完" in out and "拆成幾個合併請求" in out, out)


def t_choice_ci_time_up_loose():
    """[雲端補查 S3] 時限用完、還有要問 git 的沒問到 → 擋,講時限用完與怎麼變小;不准把沒跑的那支當成「沒有」。看沒有失敗時會放行的布局。
    判準來源:協調者 2026-12-30(git 沒問到不准當成沒有紀錄)。翻紅釘:時限用完照舊回「沒結果」→ 紅。"""
    _ckg_time_up((_CKG_SCENES[4], _CKG_SCENES[1]))


def t_choice_ci_time_up_judged():
    """[雲端補查 S3] 同上,看要逐行查的布局。翻紅釘:找守的測試時自己先看時限就離開 → 紅。"""
    _ckg_time_up((_CKG_JUDGED[0],))


def _ckg_repo(main_cfg, *, first="{}"):
    """遠端(裸的)加一個複本:main 一開始的設定是 first,功能分支 work 從那裡分出去改了 C# 正式碼,之後 main 才改成 main_cfg、又多一個下一版的檔。
    → (假的語法樹工具, 暫存根, 複本, 遠端)。"""
    src, hit = _ckd_src(1, "k")
    fake, seed, top = _cs_fake_sg({src: hit}), _ckd_repo({"src/App/C.cs": src}), Path(tempfile.mkdtemp(prefix="gctl-ckg-"))
    feat = _ckd_git(seed, "rev-parse", "HEAD")
    remote, c = top / "remote.git", top / "c"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True, capture_output=True)
    _ckd_git(seed, "checkout", "-q", "main")
    _ckd_git(seed, "checkout", "-q", "--orphan", "fresh")       # 骨架的第一個提交就宣告過 C#,要從 first 起一段新歷史
    _ckd_put(seed, {".lumos/config.json": first})
    _ckd_git(seed, "branch", "-M", "main")
    _ckd_git(seed, "checkout", "-q", "-b", "work")
    _ckd_git(seed, "checkout", feat, "--", "docs", "tests", "src/App.Tests", "src/App/C.cs")
    _ckd_put(seed, {"n/work.txt": "x"})
    _ckd_git(seed, "checkout", "-q", "main")
    _ckd_put(seed, {".lumos/config.json": main_cfg, "n/next.txt": "還沒發版的下一版"})
    _ckd_git(seed, "remote", "add", "origin", str(remote))
    _ckd_git(seed, "push", "-q", "--no-verify", "origin", "main", "work")
    subprocess.run(["git", "clone", "-q", "-b", "work", str(remote), str(c)], check=True, capture_output=True)
    for k, v in (("user.email", "t@example.com"), ("user.name", "t"), ("commit.gpgsign", "false")):
        _ckd_git(c, "config", k, v)
    _ck_cleanup(seed)
    return fake, top, c, remote


def _ckg_sh(c, cmd):
    """照訊息上的指令逐字跑(不補、不改)。"""
    r = subprocess.run(["bash", "--noprofile", "--norc", "-c", cmd], cwd=c, capture_output=True, text=True, check=False)
    return r.returncode, r.stdout + r.stderr


def t_choice_ci_exit_commands():
    """[雲端補查 S8] 分支分出去之後預設分支才加宣告:訊息給的兩條路,指令從訊息裡抄出來逐字跑,都走得通。補宣告那條不會把還沒發版的內容帶進來,而且只要做一次。
    判準來源:協調者 2026-12-30 第十輪裁定。翻紅釘:訊息只給合併預設分支那一條 → 第二段紅。"""
    fake, top, c, _remote = _ckg_repo(json.dumps(_CS_CFG))
    try:
        start = _ckd_git(c, "rev-parse", "HEAD")
        rc, out = _ckc_ci(c, fake, ref="refs/pull/1/merge")
        check("S8 還沒跟上 → 擋,兩條路都講", rc == 1 and "沒查成" in out and "①會" in out and "②不會" in out and "補一次宣告就好" in out, out)
        merge, declare = re.search(r"再推:(git fetch .+?) ②", out), re.search(r'都有了:(git fetch .+?")\(', out)
        check("S8 兩條指令都抄得出來", merge and declare, out)
        got = _ckg_sh(c, merge.group(1))
        rc, out = _ckc_ci(c, fake, ref="refs/pull/1/merge")
        check("S8 照①逐字跑 → 照常逐行檢查", got[0] == 0 and rc == 1 and "沒有有效處置" in out and "沒查成" not in out, f"{got}\n{out}")
        _ckd_git(c, "checkout", "-q", "-B", "release/1.x", start)
        got = _ckg_sh(c, declare.group(1))
        rc, out = _ckc_ci(c, fake, ref="refs/heads/release/1.x")
        check("S8 照②逐字跑 → 照常逐行檢查", got[0] == 0 and rc == 1 and "沒有有效處置" in out and "沒查成" not in out, f"{got}\n{out}")
        check("S8 照②跑不會把還沒發版的內容帶進維護線", not (c / "n/next.txt").exists(), str(got))
        _ckd_git(c, "push", "-q", "--no-verify", "origin", "release/1.x")
        _ckd_git(c, "checkout", "-q", "-b", "fix/next")
        _ckd_put(c, {"n/fix.txt": "x"})
        rc, out = _ckc_ci(c, fake, ref="refs/pull/2/merge")
        check("S8 只要補一次:之後從維護線分出去的分支不會再被說沒有宣告", "沒有有效處置" in out and "沒查成" not in out, out)
    finally:
        _ck_cleanup(fake, top)


def t_choice_ci_main_broken():
    """[雲端補查 S3] 預設分支現在的設定寫壞,而且宣告過平台 → 不管改了哪種檔都擋;專門修好它的合併請求過得去,順便拿掉宣告的照擋;修好進去之後照訊息的指令合併就通。
    從來沒有宣告過的專案不受影響。判準來源:協調者 2026-12-30 第十輪裁定。
    翻紅釘:只看有沒有改到正式程式 → 「只改說明文件」紅;修好的也擋 → 出路那條紅;不比少了什麼 → 「順便拿掉」紅。"""
    fake, top, c, _remote = _ckg_repo("{寫壞了", first=json.dumps(_CS_CFG))
    try:
        work = _ckd_git(c, "rev-parse", "HEAD")
        _ckd_git(c, "checkout", "-q", "--detach", _ckd_git(c, "merge-base", "HEAD", "origin/main"))
        docs = _ckd_put(c, {"README.md": "只改說明文件"})
        for what, tip in (("改了正式程式、宣告還在", work), ("只改說明文件", docs)):
            rc, out = _ckc_ci(c, fake, tip=tip, ref="refs/pull/1/merge")
            check(f"S3 預設分支設定寫壞,{what} → 擋,講先修好它", rc == 1 and "沒查成" in out and "origin/main 的設定寫壞了,先修好" in out and "git show origin/main:.lumos/config.json" in out, out)
        _ckd_git(c, "checkout", "-q", "--orphan", "other")
        other = _ckd_put(c, {".lumos/config.json": "{}", "src/App/D.cs": _ckd_src(1, "k")[0]})
        _t, o2 = _ckc_ci(c, fake, tip=other, ref="refs/pull/3/merge")
        check("S3 跟預設分支沒有共同歷史的分支 → 一樣先擋", _t == 1 and "設定寫壞了,先修好" in o2, o2)
        merge = re.search(r"再把預設分支合進這條分支:(git fetch \S+ && git merge \S+)", out)
        check("S3 指令抄得出來", merge, out)

        def pr(cfg, **more):
            _ckd_git(c, "checkout", "-q", "--detach", "origin/main")
            tip = _ckd_put(c, {".lumos/config.json": cfg if isinstance(cfg, str) else json.dumps(cfg), **more})
            return tip, *_ckc_ci(c, fake, tip=tip, ref="refs/pull/2/merge")
        _t, rc, out = pr({})
        check("S3 修好了但順便拿掉宣告 → 擋,講少了什麼", rc == 1 and "沒查成" in out and "宣告補回來" in out and "C#" in out, out)
        _t, rc, out = pr("{還是壞的")
        check("S3 改了但還是讀不懂 → 擋", rc == 1 and "先修好" in out, out)
        src, _hit = _ckd_src(1, "k")
        _t, rc, out = pr(_CS_CFG, **{"src/App/C.cs": src})
        check("S3 修好它又夾帶程式改動 → 程式照常查", rc == 1 and "設定寫壞" not in out and "沒查成" not in out, out)
        good, rc, out = pr(_CS_CFG)
        check("S3 專門修好它的合併請求 → 過", rc == 0, out)
        _ckd_git(c, "push", "-q", "--no-verify", "origin", f"{good}:refs/heads/main")
        _ckd_git(c, "checkout", "-q", "--detach", docs)
        got = _ckg_sh(c, merge.group(1))
        rc, out = _ckc_ci(c, fake, ref="refs/pull/1/merge")
        check("S3 修好進去之後,照訊息的指令合併 → 過", got[0] == 0 and rc == 0, f"{got}\n{out}")
    finally:
        _ck_cleanup(fake, top)
    fake, top, c, _remote = _ckg_repo("{寫壞了", first="{}")
    try:
        rc, out = _ckc_ci(c, fake, ref="refs/pull/1/merge")
        check("S3 從來沒有宣告過的專案 → 不受影響", rc == 0 and "沒有宣告" in out, out)
    finally:
        _ck_cleanup(fake, top)


_CKG_OLD, _CKG_NEW = "2026-11-02", "2026-12-20"       # C# 這一道的生效日(2026-12-08)之前、之後


def _ckg_dated(day, created="2026-11-01"):
    """計劃在 day 那天才第一次提交、自己寫的日期是 created;分支改了一行要處置的 C# → (假的語法樹工具, 專案)。"""
    src, hit = _ckd_src(1, "k")
    fake, root = _cs_fake_sg({src: hit}), _ckd_repo({"src/App/C.cs": src}, created=created, commit_day=day)
    _ckd_git(root, "remote", "add", "origin", "https://example.invalid/x.git")
    _ckd_git(root, "update-ref", "refs/remotes/origin/main", "main")
    _ckd_git(root, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
    return fake, root


def _ckg_git_lost(part, times):
    """讓帶某個字的那支 git 失敗(times 次;None=一直)→ (換掉 subprocess.run 用的函式, 失敗了幾次的清單)。"""
    real, hits = subprocess.run, []

    def run(cmd, *a, **k):
        if isinstance(cmd, (list, tuple)) and cmd[:1] == ["git"] and part in [str(x) for x in cmd] and (times is None or len(hits) < times):
            hits.append(cmd)
            none = "" if k.get("text") else b""
            return subprocess.CompletedProcess(cmd, 128, none, none)
        return real(cmd, *a, **k)
    return run, hits


def t_choice_ci_plan_date():
    """[雲端補查 S3] 碰到的計劃算不算「生效日之前的舊計劃」,看它哪天第一次提交,不能只信它自己寫的日期:日期故意寫早、git 失敗、歷史不完整、改名、搬資料夾、
    只在合併提交裡才加進來,都不准因此放過。判準來源:協調者 2026-12-31 第十一輪裁定。
    翻紅釘:git 失敗時退回計劃自己寫的日期 → 「一直失敗」紅;查不到第一次提交時退回它自己寫的日期 → 「只在合併提交裡」紅。"""
    from unittest import mock
    fake, root = _ckg_dated(_CKG_NEW)
    top = Path(tempfile.mkdtemp(prefix="gctl-ckg-"))
    todo = [fake, root, top]
    plan, notes = f"{_KSP_V}/Projects/選擇_計劃.md", f"{_KSP_V}/Projects"

    def ci(where=root, f=fake, **kw):
        _load_lumos_inproc()._PLAN_FIRST_DAYS_CACHE.clear()      # 同一個程序跑好幾次,前一次查到的日期不能頂替這一次的失敗
        return _ckc_ci(where, f, ref="refs/pull/1/merge", env={"LUMOS_CHOICE_SINCE_CSHARP": "2026-12-08"}, today="2026-12-31", **kw)

    def asked(rc, out):
        return rc == 1 and "沒有有效處置" in out and "沒查成" not in out
    try:
        rc, out = ci()
        check("S3 計劃自己寫的日期比生效日早、實際之後才提交 → 照查", asked(rc, out), out)
        for part in ("--is-shallow-repository", "--diff-filter=AR"):
            for times in (None, 1):
                run, hits = _ckg_git_lost(part, times)
                with mock.patch.object(subprocess, "run", run):
                    rc, out = ci()
                if times is None:
                    check(f"S3 {part} 一直失敗 → 擋,講讀取失敗", hits and rc == 1 and "讀取失敗" in out, f"{len(hits)}\n{out}")
                else:
                    check(f"S3 {part} 只失敗一次 → 結果不變", hits and asked(rc, out), f"{len(hits)}\n{out}")
        # 歷史不完整:只取最近幾筆、取全部歷史但不帶內容而且之後連不到遠端
        _ckd_git(root, "config", "uploadpack.allowFilter", "true")
        for what, args, words in (("只取最近一筆", ("--depth", "1", "--no-single-branch"), "fetch-depth: 0"), ("不帶檔案內容、又連不到遠端", ("--filter=blob:none", "--no-checkout"), "讀取失敗")):
            c = top / f"c{len(list(top.iterdir()))}"
            subprocess.run(["git", "clone", "-q", *args, "-b", _ckd_git(root, "rev-parse", "--abbrev-ref", "HEAD"), root.as_uri(), str(c)], check=True, capture_output=True)
            _ckd_git(c, "update-ref", "refs/remotes/origin/main", _ckd_git(root, "rev-parse", "main"))
            _ckd_git(c, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
            _ckd_git(c, "remote", "set-url", "origin", str(top / "沒有這個遠端"))
            rc, out = ci(c, tip=_ckd_git(root, "rev-parse", "HEAD"))
            check(f"S3 歷史{what} → 擋,講怎麼處理", rc == 1 and "沒查成" in out and words in out, out)
            if words != "讀取失敗":
                continue
            said = re.search(r"git (fetch [a-z -]+?) 補齊", out)      # 遠端接回來,照訊息上那句逐字執行
            _ckd_git(c, "remote", "set-url", "origin", root.as_uri())
            _ckd_git(c, *(said.group(1).split() if said else ["version"]))
            _ckd_git(c, "remote", "set-url", "origin", str(top / "沒有這個遠端"))      # 再斷開:不然 git 會自己連過去補抓,那句寫錯也會綠
            rc, out = ci(c, tip=_ckd_git(root, "rev-parse", "HEAD"))
            check(f"S3 歷史{what} → 照訊息上那句補齊之後查得成", said and asked(rc, out), f"{said and said.group(1)}\n{out}")
        # 改名、搬資料夾:日期跟著原來那一份走
        for day, want in ((_CKG_NEW, "照查"), (_CKG_OLD, "舊計劃,不查")):
            f2, r2 = _ckg_dated(day)
            todo += [f2, r2]
            for to in (f"{notes}/換個名字_計劃.md", f"{notes}/搬進來/選擇_計劃.md"):
                src = _ckd_git(r2, "-c", "core.quotePath=false", "ls-files", "--", notes).splitlines()[0]
                (r2 / to).parent.mkdir(parents=True, exist_ok=True)
                _ckd_git(r2, "mv", src, to)
                _ckd_git(r2, "commit", "-q", "--no-verify", "-m", "搬")
                rc, out = ci(r2, f2)
                check(f"S3 {day} 第一次提交的計劃搬到 {to.rsplit('/Projects/')[1]} → {want}", asked(rc, out) if want == "照查" else rc == 0 and "早於生效日" in out, out)
        # 計劃在合併提交裡才出現:git 的歷史清單查不到它哪天加進來的
        f3, r3 = _ckg_dated(_CKG_OLD)
        todo += [f3, r3]
        text, br = (r3 / plan).read_text(encoding="utf-8"), _ckd_git(r3, "rev-parse", "--abbrev-ref", "HEAD")
        tree = _ckd_git(r3, "rev-parse", "HEAD^{tree}")
        _ckd_git(r3, "rm", "-q", "--", plan)
        _ckd_git(r3, "commit", "-q", "--no-verify", "-m", "先沒有")
        bare = _ckd_git(r3, "rev-parse", "HEAD^{tree}")
        first = _ckd_git(r3, "commit-tree", bare, "-m", "另起一段")
        cs = _ckd_git(r3, "commit-tree", bare, "-p", first, "-m", "另一邊")
        merged = _ckd_git(r3, "commit-tree", tree, "-p", first, "-p", cs, "-m", "合併時才加進計劃")
        _ckd_git(r3, "checkout", "-q", "-B", br, merged)
        _ckd_git(r3, "update-ref", "refs/remotes/origin/main", _ckd_git(r3, "commit-tree", _ckd_git(r3, "rev-parse", "main^{tree}"), "-m", "主線"))
        check("S3 前提:計劃在、歷史清單查不到它", (r3 / plan).read_text(encoding="utf-8") == text and "計劃.md" not in _ckd_git(r3, "-c", "core.quotePath=false", "log", "--diff-filter=AR", "--name-status", "--format="), "")
        rc, out = ci(r3, f3)
        check("S3 查不到計劃哪天第一次提交 → 不信它自己寫的日期,照查並講原因", rc == 1 and "查不到第一次提交的日期" in out, out)
    finally:
        _ck_cleanup(*todo)


def t_choice_ci_near_names():
    """[雲端補查 S3] 遠端有名字以主線名開頭的分支(master/1.x、main/1.x),而沒有同名的主線 → 那只是沒有那條主線,不是 git 讀取失敗。
    判準來源:第十一輪代碼審(修前每次都擋,重跑沒有用)。翻紅釘:用樣式比對分支名 → 紅。"""
    fake, top, c, _remote = _ckg_repo("{}")
    try:
        before = _ckc_ci(c, fake, ref="refs/pull/1/merge")
        for name in ("master/1.x", "master/a/b"):
            _ckd_git(c, "push", "-q", "--no-verify", "origin", f"HEAD:refs/heads/{name}")
        _ckd_git(c, "fetch", "-q", "origin")
        after = _ckc_ci(c, fake, ref="refs/pull/1/merge")
        check("S3 前提:遠端真的有那條分支、沒有 master", "refs/remotes/origin/master/1.x" in _ckd_git(c, "for-each-ref", "--format=%(refname)") and before[0] == 0, before[1])
        check("S3 多了 master/1.x → 結果不變", before == after, f"{before}\n{after}")
    finally:
        _ck_cleanup(fake, top)


def t_choice_ci_git_unwired_blocks():
    """[雲端補查 S3] 判定途中有一支 git 沒接上讀取失敗的保護 → 當場擋,講是工具沒接好、不是專案的問題、下一步怎麼做;不會因為那支剛好成功就放過。
    推送前那一道與判定結束之後不受影響。判準來源:協調者 2026-12-31 第十一輪裁定。翻紅釘:拿掉攔截 → 第一條紅;一直攔著 → 最後一條紅。"""
    fake, top, c, _remote = _ckg_repo("{}")
    after = []

    def raw(rr):
        return subprocess.run(["git", "-C", str(rr), "rev-parse", "--is-shallow-repository"], capture_output=True, text=True, check=False).stdout.strip() == "true"

    def go(m):
        import types
        tip = _ckd_git(c, "rev-parse", "HEAD")
        rc = m.cmd_choice_ci(types.SimpleNamespace(cci_repo=str(c), cci_diff=f"{_CKC_ZERO}..{tip}", cci_push_remote="origin", cci_pushed_ref="refs/pull/1/merge"))
        after.append(raw(c))
        return rc
    try:
        rc, out, err, _f = _cs_run(c, fake, go, patch={"_choice_is_shallow": raw})      # 跑完會換回來:留著的話,同一份裡後面的考題全都變成「工具沒接好」
        out += err
        check("S3 沒接上保護的 git → 擋", rc == 1 and "沒查成" in out, out)
        check("S3 講清楚是工具的問題,給得出下一步", "工具沒接好,不是你的專案有問題" in out and "回報給 Lumos" in out and "--is-shallow-repository" in out and "讀取失敗(重試過" not in out, out)
        check("S3 判定結束之後不再攔", after == [False], str(after))
    finally:
        _ck_cleanup(fake, top)


_CKG_DIRECT = {     # 從 choice-ci 走得到、自己開子程序的函式 → 為什麼不必接保護(git 一律要接;不是 git 的寫它跑什麼)
    "_lens_git": "接保護的那一層本身", "_run_fed": "餵輸入的共用入口本身:保護由叫它的那一處接,每一處都另外算",
    "_nodehome_cat_sizes": "自己呼叫 _git_reread", "_nodehome_cat_blobs": "自己呼叫 _git_reread",
    "_choice_sg_rss": "不是 git:問語法樹工具用了多少記憶體", "_kill_freeze_tree": "不是 git:停掉逾時的語法樹工具",
    "_lint_spawn": "語法樹工具;還有推標籤時問遠端主線在哪(ls-remote),問不到只會多查,執行時由 _GIT_LOOSE 放行",
    "_sp_run_text": "記帳用;雲端補查不寫帳", "_git_foreign_env": "記帳用,只問 git 的環境變數名稱;雲端補查不寫帳",
}


def _ckg_reach(tree, start):
    """從一支函式走得到的模組層級函式與類別(看用到的名字,函式裡自己取的同名變數不算)→ 名字集合。"""
    import ast
    top = {n.name: n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    top.update({x.id: n.value for n in tree.body if isinstance(n, ast.Assign) for x in n.targets if isinstance(x, ast.Name)})
    inner = (ast.FunctionDef, ast.Lambda, ast.ClassDef)

    def own(f):         # 這支函式自己綁的名字(不進裡面那層函式)
        a = f.args
        names, free = {x.arg for x in [*a.args, *a.kwonlyargs, *a.posonlyargs, *filter(None, (a.vararg, a.kwarg))]}, set()
        todo = list(f.body) if isinstance(f.body, list) else [f.body]
        while todo:
            c = todo.pop()
            if isinstance(c, ast.Global):
                free |= set(c.names)
            elif isinstance(c, ast.Name) and isinstance(c.ctx, ast.Store):
                names.add(c.id)
            elif isinstance(c, (ast.FunctionDef, ast.ClassDef)):
                names.add(c.name)
            if not isinstance(c, inner):
                todo += ast.iter_child_nodes(c)
        return names - free

    def used(n):
        out, todo = set(), [(n, frozenset())]
        while todo:
            f, bound = todo.pop()
            if isinstance(f, (ast.FunctionDef, ast.Lambda)):
                bound |= own(f)
            for c in ast.iter_child_nodes(f):
                if isinstance(c, ast.Name) and isinstance(c.ctx, ast.Load) and c.id not in bound:
                    out.add(c.id)
                todo.append((c, bound))
        return out
    seen, todo = set(), [start]
    while todo:
        f = todo.pop()
        if f in top and f not in seen:
            seen.add(f)
            todo += used(top[f])
    return {f: top[f] for f in seen if isinstance(top[f], (ast.FunctionDef, ast.ClassDef))}


def _ckg_spawns(node, alias):
    """一支函式裡自己開子程序的呼叫 → 行號清單。alias:整支主程式裡 subprocess 取過的名字。"""
    import ast
    return [c.lineno for c in ast.walk(node) if isinstance(c, ast.Call) and (
        (isinstance(c.func, ast.Attribute) and isinstance(c.func.value, ast.Name) and c.func.value.id in alias and c.func.attr in ("run", "Popen", "call", "check_call", "check_output", "getoutput"))
        or (isinstance(c.func, ast.Attribute) and c.func.attr in ("system", "popen", "posix_spawn", "posix_spawnp", "execv", "execvp"))
        or (isinstance(c.func, ast.Name) and c.func.id == "_run_fed"))]      # 餵輸入的共用入口:叫它的每一處都算自己開子程序


def t_choice_ci_git_all_wired():
    """[雲端補查 S3] 靜態掃:從 choice-ci 走得到的函式裡,自己開子程序的只有清單上那幾支;多一支直接叫 git 的就紅,少見的路徑不必等使用者撞上。
    走得到的範圍看函式之間用到的名字;用字串組出來的函式名看不到,那種由執行時的攔截擋。判準來源:協調者 2026-12-31 第十一輪裁定。
    翻紅釘:任何一支改回直接叫 git → 紅。"""
    import ast
    tree = ast.parse(Path(GRAPHCTL).read_text(encoding="utf-8"))
    alias = {a.asname or a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names if a.name == "subprocess"}
    check("S3 沒有用 from subprocess import 的寫法(掃描看不到)", not [n.lineno for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module == "subprocess"], "")
    reach = _ckg_reach(tree, "cmd_choice_ci")
    check("S3 前提:走得到判定的本體與最底層", {"_choice_push_round", "_ChoicePushRun", "_choice_requirement_langs", "_plan_first_days", "_lens_git"} <= set(reach), str(len(reach)))
    direct = {f: got for f, n in reach.items() if (got := _ckg_spawns(n, alias))}
    check("S3 走得到、自己開子程序的都在清單上", set(direct) <= set(_CKG_DIRECT), str({f: v for f, v in direct.items() if f not in _CKG_DIRECT}))
    check("S3 清單沒有過期的", set(_CKG_DIRECT) <= set(direct), str(set(_CKG_DIRECT) - set(direct)))
