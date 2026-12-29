# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_119_blind_judge:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──
# ── C# 選擇點回指第二段:測試到這裡為止 ──


# ── 代碼審收尾順序(Projects/代碼審收尾順序_計劃)────────────────────────────────────────────
# 推送範圍起點單源、收尾順序單源、情境證據平移、盲判跟著表態來源分支、修正紀錄測試缺口、回頭重讀報告預設位置、
# 合併側首推講理由、簽出與被推版本不同要提醒、手冊派工第一條、合主線後回頭重讀的診斷。
# 包裝腳本把每次被叫的參數記到 .git/fo-argv.log(在 .git 裡:不讓工作目錄多一支沒追蹤的檔);註解那行是新版旗標字樣——
# 掛鉤讀檔找這些字樣決定帶不帶新旗標,包裝腳本沒有的話會被當成舊版 lumos。FO_PR_FAIL=1 時 push-range 失敗(回 1)。
_FO_WRAP = ("#!/usr/bin/env python3\nimport sys, subprocess, os\n"
            "# 新版字樣:\"--keep-going\" dest=\"pf_pushed_ref\" dest=\"sg_push_remote\" dest=\"sg_pushed_ref\" \"--security-only\" dest=\"cl_push_old\"\n"
            "_log = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.git', 'fo-argv.log')\n"
            "with open(_log, 'a', encoding='utf-8') as _fh:\n    _fh.write(' '.join(sys.argv[1:]) + '\\n')\n"
            "if len(sys.argv) > 1 and sys.argv[1] == 'push-range' and os.environ.get('FO_PR_FAIL'):\n"
            "    print('擋下:沒有「push-range」這個指令。', file=sys.stderr); sys.exit(1)\n"
            "sys.exit(subprocess.run([sys.executable, '@REAL@', *sys.argv[1:]]).returncode)\n")


def _fo_log(d):
    p = d / ".git" / "fo-argv.log"
    lines = p.read_text(encoding="utf-8").splitlines() if p.is_file() else []
    p.unlink(missing_ok=True)
    return lines


def _fo_cl_ranges(lines, choice=False):
    """記下的參數裡,code-loop check(不含 --security-only)收到的 --diff 值。choice=False 只看代碼審判定那次;
    True 只看專案沒有圖譜時補問「改到的判斷有沒有測試守」的那次(--choice-only)。"""
    out = []
    for ln in lines:
        parts = ln.split()
        if parts[:2] == ["code-loop", "check"] and "--diff" in parts and "--security-only" not in parts and ("--choice-only" in parts) == choice:
            out.append(parts[parts.index("--diff") + 1])
    return out


def _fo_hook(d, stdin, **env):
    import os as _os
    old = {k: _os.environ.get(k) for k in env}
    _os.environ.update(env)
    try:
        return _fp_hook(d, stdin)
    finally:
        for k, v in old.items():
            if v is None:
                _os.environ.pop(k, None)
            else:
                _os.environ[k] = v


def _fo_rev(g, rev="HEAD"):
    return g("rev-parse", rev).stdout.strip()


def t_prepush_merged_main_block_range():
    """[代碼審收尾順序 S1] 功能分支已推過、之後把主線(主線上有別人新增的高風險寫法)merge 進來再推:推送前掛鉤交給 code-loop check 的範圍
    從主線分岔點(合進來的主線頂端)起算,主線帶進來的高風險檔不算這次的 → 放行;分支自己也新增一支高風險檔 → 照擋。
    判準來源:計劃預期值表 S1 兩列(2026-12-04 合主線重推實測)。翻紅釘:掛鉤只在遠端舊值全零時問 push-range(改之前)→ ①②紅。"""
    print("t_prepush_merged_main_block_range")
    d, g = _fp_repo(lumos_wrapper=_FO_WRAP)
    g("checkout", "-qb", "feat")
    (d / "notes.md").write_text("docs only\n")
    g("add", "notes.md")
    g("commit", "-qm", "docs")
    g("push", "-q", "--no-verify", "origin", "feat")
    g("fetch", "-q", "origin")
    o1 = _fo_rev(g)
    g("checkout", "-q", "main")
    (d / "more.py").write_text(_FP_HIGH)
    g("add", "more.py")
    g("commit", "-qm", "more high on main")
    g("push", "-q", "--no-verify", "origin", "main")
    g("fetch", "-q", "origin")
    m1 = _fo_rev(g)
    g("checkout", "-q", "feat")
    g("merge", "-q", "--no-edit", "main")
    f2 = _fo_rev(g)
    _fo_log(d)
    rc, out = _fo_hook(d, f"refs/heads/feat {f2} refs/heads/feat {o1}\n")
    lines = _fo_log(d)
    rngs = _fo_cl_ranges(lines)
    check("①b 補問判斷有沒有測試守的那次,範圍跟代碼審判定同一個", _fo_cl_ranges(lines, choice=True) == [f"{m1}..{f2}"], str(lines)[:600])
    check("①合過主線再推:code-loop check 的範圍起點是合進來的主線頂端(不是遠端舊值)", rngs == [f"{m1}..{f2}"], f"{rngs} m1={m1[:8]} o1={o1[:8]}")
    check("②主線帶進來的高風險檔不算這次的 → 放行", rc == 0, out[-800:])
    (d / "svc.py").write_text(_FP_HIGH)
    g("add", "svc.py")
    g("commit", "-qm", "high on feat")
    f3 = _fo_rev(g)
    rc, out = _fo_hook(d, f"refs/heads/feat {f3} refs/heads/feat {o1}\n")
    rngs = _fo_cl_ranges(_fo_log(d))
    check("③分支自己也新增高風險檔:範圍同樣從主線頂端起算、照擋", rc == 1 and rngs == [f"{m1}..{f3}"], f"rc={rc} {rngs} {out[-500:]}")
    print("  ✓ t_prepush_merged_main_block_range")


def t_prepush_incremental_range_unchanged():
    """[代碼審收尾順序 S2] 一般增量推送(沒合主線)會擋的範圍照舊是 遠端舊值..頂端;push-range 失敗時退回同一個範圍並講一句(不印它的錯誤文字);
    推 main 與遠端舊值找不到兩種形狀在 t_prepush_incremental_main_merge_start。
    判準來源:計劃預期值表 S2 前兩列。翻紅釘:退回時不講 → ②紅;增量推送不問 push-range → ①紅。"""
    print("t_prepush_incremental_range_unchanged")
    d, g = _fp_repo(lumos_wrapper=_FO_WRAP)
    g("checkout", "-qb", "feat")
    (d / "notes.md").write_text("docs only\n")
    g("add", "notes.md")
    g("commit", "-qm", "docs")
    g("push", "-q", "--no-verify", "origin", "feat")
    g("fetch", "-q", "origin")
    o1 = _fo_rev(g)
    for i in (1, 2):
        (d / f"n{i}.md").write_text(f"more {i}\n")
        g("add", f"n{i}.md")
        g("commit", "-qm", f"more {i}")
    tip = _fo_rev(g)
    _fo_log(d)
    rc, out = _fo_hook(d, f"refs/heads/feat {tip} refs/heads/feat {o1}\n")
    lines = _fo_log(d)
    check("①一般增量:範圍是 遠端舊值..頂端、問過 push-range", _fo_cl_ranges(lines) == [f"{o1}..{tip}"] and any(x.startswith("push-range") for x in lines),
          f"{_fo_cl_ranges(lines)} {[x[:40] for x in lines]}")
    check("①b 補問判斷有沒有測試守的那次,範圍跟代碼審判定同一個", _fo_cl_ranges(lines, choice=True) == [f"{o1}..{tip}"], str(lines)[:600])
    rc, out = _fo_hook(d, f"refs/heads/feat {tip} refs/heads/feat {o1}\n", FO_PR_FAIL="1")
    lines = _fo_log(d)
    rngs = _fo_cl_ranges(lines)
    check("②b push-range 失敗時,補問的那次也退回同一個範圍", _fo_cl_ranges(lines, choice=True) == [f"{o1}..{tip}"], str(lines)[:600])
    check("②push-range 失敗:退回 遠端舊值..頂端、講一句、不印它的錯誤文字",
          rngs == [f"{o1}..{tip}"] and "推送範圍的起點沒算出來" in out and "沒有「push-range」這個指令" not in out, f"{rngs} {out[-600:]}")
    # ③遠端舊值本機找得到:code-loop check 另收 --push-old <遠端舊值>(合併提交認合進來那一側比第一個母用;代碼審 r2 正確性 F1)
    _fo_hook(d, f"refs/heads/feat {tip} refs/heads/feat {o1}\n")
    cl = [ln.split() for ln in _fo_log(d) if ln.startswith("code-loop check") and "--security-only" not in ln]
    check("③增量推送:code-loop check 帶 --push-old <遠端舊值>(代碼審判定與補問判斷各一次,都要帶)", sorted("--choice-only" in c for c in cl) == [False, True]
          and all("--push-old" in c and c[c.index("--push-old") + 1] == o1 for c in cl),
          str(cl)[:400])
    print("  ✓ t_prepush_incremental_range_unchanged")


def t_codeloop_check_push_old_merge_side():
    """[代碼審收尾順序 r2 正確性 F1] git-flow 形狀:feature 從 develop 分出、合過最新的 main,develop --no-ff 合進 feature 再推 develop。
    推送範圍起點改問 push-range 後是主線分岔點,不是推送前的 develop(第一個母);code-loop check 帶 --push-old <遠端舊值> 時,
    合併提交認合進來那一側改拿遠端舊值比第一個母,不再講「第一個母不是推送範圍起點」;不帶照舊(對照)。
    判準來源:Projects/代碼審收尾順序_計劃〈做法〉6「合併提交認合進來那一側的路照舊」。翻紅釘:不收 --push-old 或照舊拿範圍起點比 → ①紅。"""
    print("t_codeloop_check_push_old_merge_side")
    import json as _j
    d = Path(tempfile.mkdtemp(prefix="gctl-fo-gf-"))
    bare = Path(tempfile.mkdtemp(prefix="gctl-fo-gf-bare-"))
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(bare)], capture_output=True)
    def g(*a):
        return subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True)
    g("init", "-q", "-b", "main"); g("config", "user.email", "t@t.t"); g("config", "user.name", "t")
    (d / "README.md").write_text("init\n"); g("add", "-A"); g("commit", "-qm", "c0")
    g("remote", "add", "origin", str(bare)); g("push", "-q", "--no-verify", "origin", "main")
    g("checkout", "-qb", "develop"); (d / "d.md").write_text("d\n"); g("add", "-A"); g("commit", "-qm", "d1")
    g("push", "-q", "--no-verify", "origin", "develop")
    g("checkout", "-qb", "feature"); (d / "app.py").write_text(_FP_HIGH); g("add", "-A"); g("commit", "-qm", "f1 high")
    g("checkout", "-q", "main"); (d / "m.md").write_text("m\n"); g("add", "-A"); g("commit", "-qm", "m1")
    g("push", "-q", "--no-verify", "origin", "main")
    g("checkout", "-q", "feature"); g("merge", "-q", "--no-edit", "main")
    g("checkout", "-q", "develop"); g("merge", "-q", "--no-ff", "--no-edit", "feature")
    g("fetch", "-q", "origin"); g("remote", "set-head", "origin", "main")
    old, t = _fo_rev(g, "origin/develop"), _fo_rev(g)
    pr = subprocess.run([sys.executable, GRAPHCTL, "push-range", "--diff", f"{old}..{t}", "--push-remote", "origin",
                         "--pushed-ref", "refs/heads/develop", "--repo", str(d)], capture_output=True, text=True).stdout.strip()
    check("前置:push-range 起點是主線分岔點、不是遠端舊值", pr.endswith(f"..{t}") and not pr.startswith(old), pr)
    def run(*extra):
        r = subprocess.run([sys.executable, GRAPHCTL, "code-loop", "check", "--json", "--diff", pr, "--at-sha", t, "--branch", "develop",
                            *extra, "--repo", str(d)], capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr
    rc, out = run("--push-old", old)
    check("①帶 --push-old:合進來那一側拿遠端舊值比第一個母,不講第一個母不是推送範圍起點", rc in (0, 1) and "不是推送範圍起點" not in out
          and "unrecognized arguments" not in out, out[-900:])
    rc, out = run()
    check("②對照:不帶 --push-old 照舊拿範圍起點比(講第一個母不是推送範圍起點)", "不是推送範圍起點" in out, out[-900:])
    print("  ✓ t_codeloop_check_push_old_merge_side")


def t_prepush_incremental_main_merge_start():
    """[代碼審收尾順序 S2、S18] 從 t_prepush_incremental_range_unchanged 拆出(一支四次掛鉤在負載下超過 180 秒):遠端已有 main、
    本機 main 是一個 --no-ff 合併提交時推 main,起點仍是遠端舊值(被推的那條不算主線候選);遠端舊值本機找不到時不問 push-range、照舊空樹。
    判準來源:計劃預期值表 S2 第 3 列、S18。翻紅釘:遠端舊值找不到也問 push-range → ②紅。"""
    print("t_prepush_incremental_main_merge_start")
    d, g = _fp_repo(lumos_wrapper=_FO_WRAP)
    g("checkout", "-qb", "feat")
    (d / "notes.md").write_text("docs only\n")
    g("add", "notes.md")
    g("commit", "-qm", "docs")
    # 推 main:遠端已有 main(o_main),本機 main 是 feat 的 --no-ff 合併提交
    g("checkout", "-q", "main")
    o_main = _fo_rev(g)
    g("merge", "-q", "--no-ff", "--no-edit", "feat")
    mm = _fo_rev(g)
    _fo_log(d)
    rc, out = _fo_hook(d, f"refs/heads/main {mm} refs/heads/main {o_main}\n")
    lines = _fo_log(d)
    rngs = _fo_cl_ranges(lines)
    check("①b 補問判斷有沒有測試守的那次,範圍跟代碼審判定同一個", _fo_cl_ranges(lines, choice=True) == [f"{o_main}..{mm}"], str(lines)[:600])
    check("①推 main(--no-ff 合併提交):起點仍是遠端舊值(被推的那條不算主線候選)", rngs == [f"{o_main}..{mm}"], f"{rngs} {out[-400:]}")
    rc, out = _fo_hook(d, f"refs/heads/main {mm} refs/heads/main {'1' * 40}\n")
    lines = _fo_log(d)
    empty = g("hash-object", "-t", "tree", "/dev/null").stdout.strip()
    check("②遠端舊值本機找不到:不問 push-range、照舊從空樹算", not any(x.startswith("push-range") for x in lines)
          and _fo_cl_ranges(lines) == _fo_cl_ranges(lines, choice=True) == [f"{empty}..{mm}"], f"{[x[:60] for x in lines]}")
    print("  ✓ t_prepush_incremental_main_merge_start")


def _fo_push_range(d, old, tip, branch):
    r = subprocess.run([sys.executable, GRAPHCTL, "push-range", "--diff", f"{old}..{tip}", "--push-remote", "origin",
                        "--pushed-ref", f"refs/heads/{branch}", "--repo", str(d)], capture_output=True, text=True)
    return r.stdout.strip()


def _fo_local(m, d):
    """本機不帶範圍的 code-loop check 會用的範圍字串(第二個回傳值)。"""
    head = subprocess.run(["git", "-C", str(d), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    got = m._codeloop_default_range(d, head, "HEAD")
    return got[1]


def t_codeloop_check_local_range_matches_push():
    """[代碼審收尾順序 S3] 不帶 --diff 的本機 code-loop check 跟推送前掛鉤(push-range)對同一分支算出同一個起點:合過主線、一般增量、
    在主線上而遠端沒有主線、上游設成 origin/main 的功能分支、沒設上游但遠端有同名分支五種形狀;本機 main 領先遠端時照舊以本機 main 當候選。
    預期值是 git 直接查到的那個提交(主線頂端、遠端舊值、空樹),不經被測函式。
    判準來源:計劃預期值表 S3 六列。翻紅釘:本機照舊只用 _lens_default_base(不看遠端舊值)→ ②⑤紅;讀上游設定當舊值 → ④紅;
    本機 main 不當候選 → ⑥紅;目前分支自己沒從候選拿掉 → ③紅。"""
    print("t_codeloop_check_local_range_matches_push")
    m = _load_lumos_inproc()
    zero = "0" * 40
    # ①合過主線
    d, g = _fp_repo()
    g("checkout", "-qb", "f")
    (d / "notes.md").write_text("x\n"); g("add", "notes.md"); g("commit", "-qm", "f1")
    g("push", "-q", "--no-verify", "origin", "f"); g("fetch", "-q", "origin")
    o1 = _fo_rev(g)
    g("checkout", "-q", "main")
    (d / "more.md").write_text("m\n"); g("add", "more.md"); g("commit", "-qm", "m1")
    g("push", "-q", "--no-verify", "origin", "main"); g("fetch", "-q", "origin")
    m1 = _fo_rev(g)
    g("checkout", "-q", "f"); g("merge", "-q", "--no-edit", "main")
    f2 = _fo_rev(g)
    loc, push = _fo_local(m, d), _fo_push_range(d, o1, f2, "f")
    check("①合過主線:本機與推送起點都是合進來的主線頂端", loc == f"{m1}..HEAD" and push == f"{m1}..{f2}", f"local={loc} push={push} m1={m1[:8]}")
    # ②一般增量
    d, g = _fp_repo()
    m0 = _fo_rev(g)
    g("checkout", "-qb", "f")
    (d / "notes.md").write_text("x\n"); g("add", "notes.md"); g("commit", "-qm", "f1")
    g("push", "-q", "--no-verify", "-u", "origin", "f"); g("fetch", "-q", "origin")
    o1 = _fo_rev(g)
    (d / "n2.md").write_text("y\n"); g("add", "n2.md"); g("commit", "-qm", "f2")
    f2 = _fo_rev(g)
    loc, push = _fo_local(m, d), _fo_push_range(d, o1, f2, "f")
    check("②一般增量:本機與推送起點都是遠端舊值(不是主線分岔點)", loc == f"{o1}..HEAD" and push == f"{o1}..{f2}", f"local={loc} push={push} o1={o1[:8]} m0={m0[:8]}")
    # ③在主線上、遠端沒有主線
    d = Path(tempfile.mkdtemp(prefix="gctl-fo-"))
    bare = Path(tempfile.mkdtemp(prefix="gctl-fo-bare-"))
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(bare)], capture_output=True)
    def g(*a):
        return subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True)
    g("init", "-q", "-b", "main"); g("config", "user.email", "t@t.t"); g("config", "user.name", "t")
    (d / "a.md").write_text("a\n"); g("add", "a.md"); g("commit", "-qm", "c1")
    g("remote", "add", "origin", str(bare))
    tip = _fo_rev(g)
    empty = g("hash-object", "-t", "tree", "/dev/null").stdout.strip()
    loc, push = _fo_local(m, d), _fo_push_range(d, zero, tip, "main")
    check("③在主線上、遠端沒有主線:本機與推送都從空樹算", loc == f"{empty}..HEAD" and push == f"{empty}..{tip}", f"local={loc} push={push}")
    r = subprocess.run([sys.executable, GRAPHCTL, "code-loop", "check", "--repo", str(d)], capture_output=True, text=True)
    # ③b SHA-256 repo 同形狀:空樹起點要是這個 repo 的空樹(不是 SHA-1 那個;編排者首輪自我變異:不換成 repo 的空樹,上面照綠)
    # 2026-12-06 修訂:沒有遠端改走放行出口(S21 第 3 列驗),這裡加一個還沒有主線的遠端,照舊驗空樹起點
    d256 = Path(tempfile.mkdtemp(prefix="gctl-fo-256-"))
    bare256 = Path(tempfile.mkdtemp(prefix="gctl-fo-bare256-"))
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", "--object-format=sha256", str(bare256)], capture_output=True)
    def g256(*a):
        return subprocess.run(["git", "-C", str(d256), *a], capture_output=True, text=True)
    g256("init", "-q", "-b", "main", "--object-format=sha256"); g256("config", "user.email", "t@t.t"); g256("config", "user.name", "t")
    (d256 / "a.md").write_text("a\n"); g256("add", "a.md"); g256("commit", "-qm", "c1")
    g256("remote", "add", "origin", str(bare256))
    e256 = g256("hash-object", "-t", "tree", "/dev/null").stdout.strip()
    loc256 = _fo_local(m, d256)
    check("③b SHA-256 repo 在主線上、遠端沒有主線:從這個 repo 的空樹算", len(e256) == 64 and loc256 == f"{e256}..HEAD", f"local={loc256} e256={e256}")
    check("③本機 check 不再印「merge-base == HEAD」放行", "merge-base == HEAD" not in r.stdout + r.stderr, (r.stdout + r.stderr)[-400:])
    # ④上游設成 origin/main 的功能分支(沒推過),主線之後前進
    d, g = _fp_repo()
    m0 = _fo_rev(g)
    g("switch", "-q", "-c", "f", "--track", "origin/main")
    (d / "notes.md").write_text("x\n"); g("add", "notes.md"); g("commit", "-qm", "f1")
    f1 = _fo_rev(g)
    g("checkout", "-q", "main")
    (d / "more.md").write_text("m\n"); g("add", "more.md"); g("commit", "-qm", "m1")
    g("push", "-q", "--no-verify", "origin", "main"); g("fetch", "-q", "origin")
    m1 = _fo_rev(g)
    g("checkout", "-q", "f")
    up = g("rev-parse", "--symbolic-full-name", "f@{upstream}").stdout.strip()
    loc, push = _fo_local(m, d), _fo_push_range(d, zero, f1, "f")
    check("④前置:f 的上游真的是 origin/main", up == "refs/remotes/origin/main", up)
    check("④上游是 origin/main:本機與推送起點都是分岔點,不是主線頂端", loc == f"{m0}..HEAD" and push == f"{m0}..{f1}",
          f"local={loc} push={push} m0={m0[:8]} m1={m1[:8]}")
    # ④b 同一形狀再設 push.default=upstream:f@{push} 解成 refs/remotes/origin/main(不是同名分支)→ 不拿它當舊值,起點照舊是分岔點
    # (〈用詞〉本機的遠端舊值「解成同名遠端追蹤分支時才用」;編排者首輪自我變異:拿掉同名比對,上面照綠)
    g("config", "push.default", "upstream")
    pu = g("rev-parse", "--symbolic-full-name", "f@{push}").stdout.strip()
    loc = _fo_local(m, d)
    check("④b前置:push.default=upstream 時 f@{push} 是 origin/main", pu == "refs/remotes/origin/main", pu)
    check("④b @{push} 指到別的分支:不拿它當舊值,起點照舊是分岔點", loc == f"{m0}..HEAD", f"local={loc} m0={m0[:8]} m1={m1[:8]}")
    # ⑤沒設上游、遠端有同名分支
    d, g = _fp_repo()
    g("checkout", "-qb", "f")
    (d / "notes.md").write_text("x\n"); g("add", "notes.md"); g("commit", "-qm", "f1")
    g("push", "-q", "--no-verify", "origin", "f"); g("fetch", "-q", "origin")
    o1 = _fo_rev(g)
    (d / "n2.md").write_text("y\n"); g("add", "n2.md"); g("commit", "-qm", "f2")
    f2 = _fo_rev(g)
    up = g("rev-parse", "--symbolic-full-name", "f@{upstream}")
    loc, push = _fo_local(m, d), _fo_push_range(d, o1, f2, "f")
    check("⑤前置:沒設上游", up.returncode != 0, up.stdout)
    check("⑤沒設上游、遠端有 origin/f:本機與推送起點都是遠端舊值", loc == f"{o1}..HEAD" and push == f"{o1}..{f2}", f"local={loc} push={push} o1={o1[:8]}")
    # ⑤b 推送目標設成另一個遠端(branch.f.pushRemote=fork,fork 上有 f、origin 上沒有):舊值取 f@{push}(fork/f),不是預設遠端的同名分支
    # (〈用詞〉先看 @{push};編排者首輪自我變異:不讀 @{push},上面 ①–⑥ 照綠)
    d, g = _fp_repo()
    m0 = _fo_rev(g)
    fork = Path(tempfile.mkdtemp(prefix="gctl-fo-fork-"))
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(fork)], capture_output=True)
    g("remote", "add", "fork", str(fork))
    g("checkout", "-qb", "f")
    (d / "notes.md").write_text("x\n"); g("add", "notes.md"); g("commit", "-qm", "f1")
    g("push", "-q", "--no-verify", "fork", "f"); g("fetch", "-q", "fork")
    g("config", "branch.f.pushRemote", "fork"); g("config", "push.default", "current")
    o1 = _fo_rev(g)
    (d / "n2.md").write_text("y\n"); g("add", "n2.md"); g("commit", "-qm", "f2")
    pu = g("rev-parse", "--symbolic-full-name", "f@{push}").stdout.strip()
    loc = _fo_local(m, d)
    check("⑤b前置:f@{push} 是 fork/f", pu == "refs/remotes/fork/f", pu)
    check("⑤b pushRemote 指 fork:本機起點是 fork/f(推送目標的舊值),不是主線分岔點", loc == f"{o1}..HEAD", f"local={loc} o1={o1[:8]} m0={m0[:8]}")
    # ⑥本機 main 比遠端多一個已合進分支的提交(本機主線領先):本機照舊以本機 main 當候選
    d, g = _fp_repo()
    g("checkout", "-q", "main")
    (d / "local.md").write_text("l\n"); g("add", "local.md"); g("commit", "-qm", "local main")
    lm = _fo_rev(g)
    g("checkout", "-qb", "f", "origin/main")
    (d / "notes.md").write_text("x\n"); g("add", "notes.md"); g("commit", "-qm", "f1")
    g("merge", "-q", "--no-edit", "main")
    loc = _fo_local(m, d)
    check("⑥本機 main 領先遠端:本機起點是本機 main", loc == f"{lm}..HEAD", f"local={loc} lm={lm[:8]}")
    # ⑦功能分支頂端已在主線上(剛開、沒有自己的提交):照「頂端已在主線上」放行——起點當成頂端、附說明,不是 fail-open 的「起點 None」
    # (計劃〈做法〉2;編排者首輪自我變異:回 None 改走 fail-open,上面 ①–⑥ 照綠)
    d, g = _fp_repo()
    g("checkout", "-qb", "f")
    tip = _fo_rev(g)
    got = m._codeloop_default_range(d, tip, "HEAD")
    check("⑦頂端已在主線上:起點是頂端、範圍 None、說明講已在主線", got[0] == tip and got[1] is None and "已在主線" in (got[2] or ""), str(got))
    # ⑧起點判不了(git 查詢失敗或逾時):起點 None、範圍 None,走 fail-open,不把「判不了」的標記當成提交寫進範圍(代碼審 r2 邊界 F1)
    real = m._push_range_start
    m._push_range_start = lambda *a, **k: (m._PUSH_START_UNKNOWN, "測試:git 失敗")
    try:
        got = m._codeloop_default_range(d, tip, "HEAD")
    finally:
        m._push_range_start = real
    check("⑧起點判不了:回 (None, None, 原因),不寫進範圍", got[0] is None and got[1] is None and got[2] == "測試:git 失敗", str(got))
    print("  ✓ t_codeloop_check_local_range_matches_push")


def t_blind_judge_default_range_matches_check():
    """[代碼審收尾順序 S19] 在主線上(遠端有 main、本機多一個有情境段的提交)不帶 --diff 跑 code-loop blind-judge --template:
    不印算不出改動範圍,段跟 pitfalls --diff origin/main..HEAD 切出的段相同(code-loop check 不帶範圍時用同一個範圍)。
    判準來源:計劃預期值表 S19。翻紅釘:盲判樣板照舊用 _lens_default_base(本機 main 就是頂端 → 範圍 None)→ ①紅。"""
    print("t_blind_judge_default_range_matches_check")
    import json as _j
    cat = _sit_catalog()
    root = _sit_repo({"README2.md": "x\n"}, {"app/Screen.kt": _SIT_S2_KT})
    bare = Path(tempfile.mkdtemp(prefix="gctl-fo-bare-"))
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(bare)], capture_output=True)
    def g(*a):
        return subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True)
    g("remote", "add", "origin", str(bare))
    g("push", "-q", "--no-verify", "origin", "main")
    g("fetch", "-q", "origin")
    g("checkout", "-q", "main")
    g("merge", "-q", "--ff-only", "feat/sit")
    t = _sit_run(["code-loop", "blind-judge", "--template", "--repo", str(root)], cat)
    tpl = _j.loads(t.stdout) if t.stdout.strip().startswith("{") else {}
    got = sorted(s.get("seg") for s in tpl.get("segments") or [])
    pf = _sit_run(["pitfalls", "--diff", "origin/main..HEAD", "--json", "--repo", str(root)], cat)
    lines = [ln for ln in pf.stdout.splitlines() if ln.startswith("{")]
    want = sorted(s["seg"] for s in (_j.loads(lines[0]) if lines else {}).get("situation_segments") or [])
    check("①在主線上不帶 --diff:盲判樣板不印算不出改動範圍、有段", t.returncode == 0 and "算不出改動範圍" not in t.stderr and got,
          f"rc={t.returncode} {t.stderr[-400:]}")
    check("②段跟 origin/main..HEAD 切出的段相同(兩段)", got == want and len(want) == 2, f"{got} {want}")
    print("  ✓ t_blind_judge_default_range_matches_check")


def _fo_order_problems(text, label, steps):
    """手冊〈收尾順序〉節的編號清單跟程式的步驟比 → [問題句…]:少了哪一步、哪一步順序不對。節是標題含「收尾順序」的那一節。"""
    import re as _re
    lines = text.split("\n")
    start = next((i for i, ln in enumerate(lines) if _re.match(r"^#{2,4}\s.*收尾順序", ln)), None)
    if start is None:
        return [f"{label} 沒有〈收尾順序〉節"]
    lvl = len(lines[start]) - len(lines[start].lstrip("#"))
    body = []
    for ln in lines[start + 1:]:
        mm = _re.match(r"^(#+)\s", ln)
        if mm and len(mm.group(1)) <= lvl:
            break
        body.append(ln)
    items = [mm.group(1) for mm in (_re.match(r"^\s*\d+\.\s+(.+)$", ln) for ln in body) if mm]
    probs, last = [], -1
    for i, s in enumerate(steps, 1):
        pos = next((j for j, it in enumerate(items) if it.startswith(s)), None)
        if pos is None:
            probs.append(f"{label} 少了第 {i} 步「{s}」")
            continue
        if pos < last:
            probs.append(f"{label} 第 {i} 步「{s}」順序不對(排在前一步前面)")
        last = max(last, pos)
    return probs


def t_finish_order_docs_match():
    """[代碼審收尾順序 S4] 兩份手冊的〈收尾順序〉節跟程式常數 _FINISH_ORDER 的步驟與順序一致;改壞複本:06 少了第 2 步 → 點名 06 與第 2 步;
    SKILL 第 3、4 步對調 → 點名 SKILL 與順序。判準來源:計劃〈做法〉3 與預期值表 S4 兩列。"""
    print("t_finish_order_docs_match")
    _need_src("skills/lumos-code-loop/SKILL.md", "skills/lumos-project-notes/commands/06-代碼審與推送.md")
    m = _load_lumos_inproc()
    steps = list(getattr(m, "_FINISH_ORDER", ()))
    check("①程式有八步的 _FINISH_ORDER", len(steps) == 8, str(steps))
    if len(steps) != 8:
        return
    src = Path(GRAPHCTL).resolve().parent.parent
    sk = _skill_doc_text(src, "skills/lumos-code-loop/SKILL.md")
    c06 = (src / "skills" / "lumos-project-notes" / "commands" / "06-代碼審與推送.md").read_text(encoding="utf-8")
    probs = _fo_order_problems(sk, "SKILL", steps) + _fo_order_problems(c06, "06", steps)
    check("②兩份手冊的〈收尾順序〉節跟程式同步驟同順序", not probs, "\n".join(probs))
    bad06 = "\n".join(ln for ln in c06.split("\n") if not __import__("re").match(r"^\s*2\.\s+" + __import__("re").escape(steps[1]), ln))
    p = _fo_order_problems(bad06, "06", steps)
    check("③改壞:06 少了第 2 步 → 點名 06 與第 2 步", any(x.startswith("06") and "第 2 步" in x for x in p), str(p))
    badsk = sk.replace(steps[2], "\0").replace(steps[3], steps[2]).replace("\0", steps[3])
    p = _fo_order_problems(badsk, "SKILL", steps)
    check("④改壞:SKILL 第 3、4 步對調 → 點名 SKILL 與順序", any(x.startswith("SKILL") and "順序" in x for x in p), str(p))
    print("  ✓ t_finish_order_docs_match")


_FO_BACK_OLD = "折入改了非簿記檔、或要再壓提交,回第"


def _fo_circ_norm(s):
    """圈號 ① 到 ⑧ 換成阿拉伯數字 1 到 8(手冊一向寫阿拉伯數字)。"""
    return s.translate({ord(c): str(i) for i, c in enumerate("①②③④⑤⑥⑦⑧", 1)})


def _fo_back_problems(text, label, back):
    """一處(hint 或手冊)對常數 _FINISH_ORDER_BACK 的問題 → [問題句…]:正規化後缺全文、或還留舊句。"""
    probs = []
    if _fo_circ_norm(back) not in _fo_circ_norm(text):
        probs.append(f"{label} 缺 _FINISH_ORDER_BACK 全文")
    if _FO_BACK_OLD in text:
        probs.append(f"{label} 還留舊句「{_FO_BACK_OLD}…」")
    return probs


def t_finish_order_back_to_reread():
    """[代碼審收尾順序 S24] 「回哪一步」只剩一句:_finish_order_hint(5) 與兩份手冊〈收尾順序〉都含常數 _FINISH_ORDER_BACK 的全文
    (手冊把圈號換成阿拉伯數字,比對前兩邊都正規化),寫回第 ② 步往下走、只壓提交才回第 ③ 步;任一處缺全文或還留舊句
    「折入改了非簿記檔、或要再壓提交,回第」就點名那一處並紅。改壞複本的負向案例證明圈號正規化沒把錯的數字正規化成對的:
    SKILL 複本「回第 2 步」改成「回第 3 步」、06 複本刪掉那句、hint 換成舊句、SKILL 第 5 條改回舊句、06 節尾刪掉「回第 2 步往下走」各自點名。
    判準來源:計劃〈做法〉16 與預期值表 S24 兩列。翻紅釘:hint 照舊兩句(改之前)→ ①②紅;手冊沒同步 → ②紅;正規化把數字也換掉 → ③紅。"""
    print("t_finish_order_back_to_reread")
    _need_src("skills/lumos-code-loop/SKILL.md", "skills/lumos-project-notes/commands/06-代碼審與推送.md")
    m = _load_lumos_inproc()
    back = getattr(m, "_FINISH_ORDER_BACK", "")
    check("①程式有 _FINISH_ORDER_BACK:寫回第 ② 步往下走、只壓提交才回第 ③ 步",
          "回第 ② 步往下走" in back and back.endswith("回第 ③ 步") and "只要再壓提交" in back, back)
    if not back:
        return
    hint = m._finish_order_hint(5)
    src = Path(GRAPHCTL).resolve().parent.parent
    sk = _skill_doc_text(src, "skills/lumos-code-loop/SKILL.md")
    c06 = (src / "skills" / "lumos-project-notes" / "commands" / "06-代碼審與推送.md").read_text(encoding="utf-8")
    probs = _fo_back_problems(hint, "hint", back) + _fo_back_problems(sk, "SKILL", back) + _fo_back_problems(c06, "06", back)
    check("②hint 與兩份手冊都含常數全文、都不留舊句", not probs, "\n".join(probs))
    check("②b hint 不含舊句「…回第 ③ 步」", "折入改了非簿記檔、或要再壓提交,回第 ③ 步" not in hint, hint)
    nb = _fo_circ_norm(back)
    bad = sk.replace(nb, nb.replace("回第 2 步", "回第 3 步"))
    p = _fo_back_problems(bad, "SKILL", back)
    check("③改壞:SKILL 複本那句「回第 2 步」改成「回第 3 步」→ 點名 SKILL", bad != sk and any(x.startswith("SKILL") for x in p), str(p))
    bad = c06.replace(nb, "")
    p = _fo_back_problems(bad, "06", back)
    check("④改壞:06 複本刪掉那句 → 點名 06", bad != c06 and any(x.startswith("06") for x in p), str(p))
    bad = hint.replace(back, "第 ⑤ 步折入改了非簿記檔、或要再壓提交,回第 ③ 步")
    p = _fo_back_problems(bad, "hint", back)
    check("⑤改壞:hint 換成舊句 → 點名 hint", bad != hint and any(x.startswith("hint") for x in p), str(p))
    item5 = "5. 審查迴圈與折入——折入之後回哪一步見節尾"
    bad = sk.replace(item5, "5. 審查迴圈與折入——折入改了非簿記檔、或要再壓提交,回第 3 步")
    p = _fo_back_problems(bad, "SKILL", back)
    check("⑥改壞:SKILL 第 5 條改回舊句 → 點名 SKILL", bad != sk and any(x.startswith("SKILL") for x in p), str(p))
    bad = c06.replace("回第 2 步往下走", "")
    p = _fo_back_problems(bad, "06", back)
    check("⑦改壞:06 節尾那句刪掉「回第 2 步往下走」→ 點名 06", bad != c06 and any(x.startswith("06") for x in p), str(p))
    print("  ✓ t_finish_order_back_to_reread")


def _fo_high_repo():
    """有一支高風險 Python 檔的功能分支:main 一個提交、feat 多一個 app.py(requests.post)。→ (根, git 函式)。"""
    d = Path(tempfile.mkdtemp(prefix="gctl-fo-"))
    def g(*a):
        return subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True)
    g("init", "-q", "-b", "main"); g("config", "user.email", "t@t.t"); g("config", "user.name", "t")
    (d / "README.md").write_text("x\n"); g("add", "."); g("commit", "-qm", "init")
    g("checkout", "-qb", "feat")
    (d / "app.py").write_text(_FP_HIGH); g("add", "app.py"); g("commit", "-qm", "high")
    return d, g


def t_finish_order_hint_printers():
    """[代碼審收尾順序 S5] 六種情形的輸出各含收尾順序與「你在第幾步」:選擇點放行與情境段放行(第 1 步;情境段另講放行之後要重表態)、
    回頭重讀產項目檔與擋下(第 2 步)、表態過期(第 4 步)、code-loop pass 因表態過期擋下(第 6 步)。
    判準來源:計劃範圍 2 與預期值表 S5 五列。翻紅釘:任一處不印 → 那一條紅;放行改傳別的步驟號 → ①②紅。"""
    print("t_finish_order_hint_printers")
    # ①選擇點放行(同 t_choice_waive 的造法)
    root = fake = None
    try:
        src, hits = _ck_hits(2)
        hits.append({**_choice_hit(src, "A-1", "val k2 = a2 === b2"), "mv": {}})
        root, _f = _ck_repo(2, {"alphaCase": {}})
        _ck_cleanup(_f)
        fake = _choice_fake_sg({src: hits})
        r = subprocess.run([sys.executable, GRAPHCTL, "lint-waive", f"choice:{_ck_loc(1)}", "--note", "不適用:型別不合換了編不過不是需求",
                            "--repo", str(root)], cwd=root, capture_output=True, text=True, env=_ck_env(fake), stdin=subprocess.DEVNULL)
        check("①選擇點放行:輸出含收尾順序、你在第 1 步", r.returncode == 0 and "收尾順序" in r.stdout and "你在第 1 步" in r.stdout,
              f"rc={r.returncode} {r.stdout[-500:]} {r.stderr[-300:]}")
        r = subprocess.run([sys.executable, GRAPHCTL, "lint-waive", "kt-situation:0123456789abcdef", "--rule", "kt-situation",
                            "--note", "這段照型錄標準寫法寫對了不用再提醒", "--repo", str(root)], cwd=root, capture_output=True, text=True,
                           stdin=subprocess.DEVNULL)
        check("②情境段放行:輸出含收尾順序、你在第 1 步、放行之後要重表態",
              r.returncode == 0 and "收尾順序" in r.stdout and "你在第 1 步" in r.stdout and "重表態" in r.stdout,
              f"rc={r.returncode} {r.stdout[-500:]} {r.stderr[-300:]}")
    finally:
        _ck_cleanup(*(x for x in (root, fake) if x))
    # ③④回頭重讀產項目檔、擋下
    root, base = _rr_repo()
    _rr_touch(root, "src/a.py")
    _rr_touch(root, _rr_note("A"), "A 追加的一行")
    _nh_commit(root, "r")
    rc, out, files = _rr_prepare(root, f"{base}..HEAD")
    check("③回頭重讀產項目檔:輸出含收尾順序、你在第 2 步", files and "收尾順序" in out and "你在第 2 步" in out, out[-600:])
    rc, o, e, _ev = _rrb_check(root, "--gate", rng=f"{base}..HEAD")
    check("④回頭重讀擋下:擋下訊息含收尾順序、你在第 2 步", rc == 1 and "收尾順序" in e and "你在第 2 步" in e, f"rc={rc} {e[-600:]}")
    # ⑤⑥表態後改筆記:表態過期(check 第 4 步、pass 第 6 步)
    d, g = _fo_high_repo()
    _answer_stack_questions(str(d), diff="main..HEAD")
    nd = d / "docs" / "demo-knowledge" / "Systems"
    nd.mkdir(parents=True, exist_ok=True)
    (nd / "A.md").write_text("---\ntype: system\n---\n# A\n", encoding="utf-8")
    g("add", "docs/demo-knowledge/Systems/A.md"); g("commit", "-qm", "note after disp")
    r = subprocess.run([sys.executable, GRAPHCTL, "code-loop", "check", "--diff", "main..HEAD", "--repo", str(d)], capture_output=True, text=True)
    out = r.stdout + r.stderr
    check("⑤表態後改筆記再 check:過期訊息含收尾順序、你在第 4 步", r.returncode == 1 and "表態記錄過期" in out and "收尾順序" in out
          and "你在第 4 步" in out, out[-800:])
    r = subprocess.run([sys.executable, GRAPHCTL, "code-loop", "pass", "--note", "x", "--repo", str(d)], capture_output=True, text=True)
    out = r.stdout + r.stderr
    check("⑥code-loop pass 因表態過期擋下:含收尾順序、你在第 6 步", r.returncode == 2 and "表態記錄過期" in out and "收尾順序" in out
          and "你在第 6 步" in out and "範圍是跟主線的分岔點到 HEAD" not in out, out[-800:])
    # ⑥的最後一條:pass 擋下訊息不再說範圍一律是主線分岔點(推過的分支是遠端那一版起算;代碼審 r1 正確性 F1、通才 F3)
    # ⑦對照:從沒表態(缺表態、不是過期)擋下 → 不印收尾順序(計劃範圍 2 只在過期時印;編排者首輪自我變異:過期判定恆真,上面照綠)
    d, g = _fo_high_repo()
    r = subprocess.run([sys.executable, GRAPHCTL, "code-loop", "check", "--diff", "main..HEAD", "--repo", str(d)], capture_output=True, text=True)
    out = r.stdout + r.stderr
    check("⑦從沒表態擋下:不是過期、不印收尾順序", r.returncode == 1 and "表態" in out and "表態記錄過期" not in out and "收尾順序" not in out, out[-800:])
    print("  ✓ t_finish_order_hint_printers")


def t_record_expired_names_files():
    """[代碼審收尾順序 S6] 表態或留痕因之後動了非簿記檔而過期時,原因列那些檔名(最多 5 支,多的寫還有幾支),簿記檔不列;
    簿記資料夾裡的程式檔照列;記錄之後壓過提交或 rebase 時講第 ③ 步。判準來源:計劃預期值表 S6 四列。
    翻紅釘:原因句不帶檔名(改之前)→ ①②③紅;不過濾簿記檔 → ①紅;上限改成 6 → ②紅;不是祖先那句沒講第 3 步 → ④紅。"""
    print("t_record_expired_names_files")
    m = _load_lumos_inproc()
    d = Path(tempfile.mkdtemp(prefix="gctl-fo-"))
    def g(*a):
        return subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True)
    g("init", "-q", "-b", "main"); g("config", "user.email", "t@t.t"); g("config", "user.name", "t")
    (d / "docs" / "x-knowledge" / "Systems").mkdir(parents=True)
    (d / "docs" / "x-knowledge" / "Systems" / "A.md").write_text("a\n", encoding="utf-8")
    (d / "app.py").write_text("x = 1\n")
    g("add", "-A"); g("commit", "-qm", "base")
    rec = _fo_rev(g)
    (d / ".lumos").mkdir()
    (d / ".lumos" / "lint-waivers.json").write_text("{}\n")
    (d / "docs" / "x-knowledge" / "Systems" / "A.md").write_text("a\nb\n", encoding="utf-8")
    (d / "docs" / ".governance-log.jsonl").write_text("{}\n")
    g("add", "-A"); g("commit", "-qm", "waiver + note")
    ok, why, _u = m._codeloop_record_valid_ex(d, rec, _fo_rev(g))
    check("①放行檔與筆記:原因列這兩支、不列治理帳", not ok and ".lumos/lint-waivers.json" in why and "docs/x-knowledge/Systems/A.md" in why
          and ".governance-log" not in why, why)
    g("checkout", "-q", "-b", "many", rec)
    names = [f"m{i}.py" for i in range(1, 8)]
    for n in names:
        (d / n).write_text("y = 2\n")
    g("add", "-A"); g("commit", "-qm", "seven")
    ok, why, _u = m._codeloop_record_valid_ex(d, rec, _fo_rev(g))
    check("②七支非簿記檔:列 5 支、還有 2 支", not ok and sum(1 for n in names if n in why) == 5 and "還有 2 支" in why, why)
    g("checkout", "-q", "-b", "bk", rec)
    p = d / "governance" / "review-reports" / "x"
    p.mkdir(parents=True)
    (p / "run.py").write_text("print(1)\n")
    g("add", "-A"); g("commit", "-qm", "py in bookkeeping dir")
    ok, why, _u = m._codeloop_record_valid_ex(d, rec, _fo_rev(g))
    check("③簿記資料夾裡的程式檔照列", not ok and "governance/review-reports/x/run.py" in why, why)
    # ③b 檔名帶控制字元(ESC)→ 原因句跳脫成看得見的寫法、不把控制碼原樣印出(編排者首輪自我變異:拿掉 _kill_esc,上面照綠)
    g("checkout", "-q", "-b", "esc", rec)
    (d / "e\x1bx.py").write_text("z = 3\n")
    g("add", "-A"); g("commit", "-qm", "esc name")
    ok, why, _u = m._codeloop_record_valid_ex(d, rec, _fo_rev(g))
    check("③b 檔名帶 ESC:原因句不含原始控制碼、改印 \\u001b", not ok and "\x1b" not in why and "\\u001b" in why, repr(why))
    g("checkout", "-q", "-b", "sq", rec)
    (d / "s1.md").write_text("1\n"); g("add", "-A"); g("commit", "-qm", "s1")
    rec2 = _fo_rev(g)
    (d / "s2.md").write_text("2\n"); g("add", "-A"); g("commit", "-qm", "s2")
    g("reset", "-q", "--soft", rec)
    g("commit", "-qm", "squashed")
    ok, why, _u = m._codeloop_record_valid_ex(d, rec2, _fo_rev(g))
    check("④留痕後把兩個提交壓成一個:講壓提交或 rebase、第 ③ 步", not ok and "壓過提交或 rebase" in why and "第 ③ 步" in why, why)
    print("  ✓ t_record_expired_names_files")


_FO_HELPERS = ("    fun helperOne(): Int {\n"
               "        val x = 1\n"
               "        val y = 2\n"
               "        return x + y\n"
               "    }\n"
               "\n"
               "    fun helperTwo(): Int {\n"
               "        val p = 3\n"
               "        val q = 4\n"
               "        return p * q\n"
               "    }\n"
               "\n")


def _fo_sit_template(root, cat, rng, *extra):
    import json as _j
    t = _sit_run(["pitfalls", "--diff", rng, "--dispositions-template", *extra, "--repo", str(root)], cat)
    return _j.loads(t.stdout) if t.stdout.strip().startswith("{") else {}, t


def _fo_d1_evidence(tpl):
    for a in (tpl.get("kt-situation") or {}).get("segments") or []:
        r = (a.get("rows") or {}).get("D-1")
        if isinstance(r, dict) and r.get("applies"):
            return r.get("evidence"), r
    return None, None


def _fo_bj_setup(cat):
    """同 _bj_setup(段一 D-1 適用照做第 12 行、段二 D-3 不適用,寫在 feat/sit),但作者答案照樣板帶 material 欄——
    真的流程是從樣板填答,本案起樣板每段有 material;_bj_setup 手刻的答案沒有這欄,carry 時會被當成舊答案清空 evidence。"""
    import json as _j
    root, tpl, sha = _sit_s2_setup(cat)
    tsegs = (tpl.get("kt-situation") or {}).get("segments") or []
    segs = [s_["seg"] for s_ in tsegs]
    rows = [{"D-1": _BJ_MAIN12}, {"D-3": {"applies": False}}]
    sit = {"status": "satisfied", "question": "x",
           "segments": [{"seg": a["seg"], "material": a.get("material"), "rows": rows[i]} for i, a in enumerate(tsegs[:2])]}
    doc = dict(tpl)
    doc["kt-situation"] = sit
    f = root / "disp.json"
    f.write_text(_j.dumps(doc, ensure_ascii=False), encoding="utf-8")
    w = _sit_run(["code-loop", "dispositions", str(f), "--branch", "feat/sit", "--repo", str(root)], cat)
    assert w.returncode == 0, w.stderr[-400:]
    return root, sha, segs


def t_kt_sit_carry_shifts_evidence():
    """[代碼審收尾順序 S7] 情境段上方插入兩個函式(共 12 行)、段材料不變而材料起點下移時,--dispositions-template --carry 把舊 evidence
    照材料起點位移平移(第 12 行 → 第 24 行),接著 code-loop check 不擋 evidence 不在段範圍;材料起點不變而命中窗變了(範圍換成只含後一個提交)
    時不平移。判準來源:計劃預期值表 S7 兩列;12 + 12 是插入的行數,手算。翻紅釘:不平移(改之前)→ ①②紅;用 where 段首差平移 → ③紅。"""
    print("t_kt_sit_carry_shifts_evidence")
    import json as _j
    cat = _sit_catalog()
    root, sha, segs = _fo_bj_setup(cat)
    _bj_write(root, cat, _bj_ans(segs))
    def g(*a):
        return subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True)
    kt = root / "app" / "Screen.kt"
    lines = kt.read_text(encoding="utf-8").split("\n")
    kt.write_text("\n".join(lines[:3]) + "\n" + _FO_HELPERS + "\n".join(lines[3:]), encoding="utf-8")
    g("add", "-A"); g("commit", "-qm", "two helpers above")
    sha2 = _fo_rev(g)
    tpl, t = _fo_sit_template(root, cat, "main..HEAD", "--carry")
    ev, _r = _fo_d1_evidence(tpl)
    check("①插入 12 行後 carry:evidence 從第 12 行平移到第 24 行", ev == "app/Screen.kt:24", f"{ev} {t.stderr[-300:]}")
    tpl = _sit_fill_others(tpl)
    f = root / "disp2.json"
    f.write_text(_j.dumps(tpl, ensure_ascii=False), encoding="utf-8")
    w = _sit_run(["code-loop", "dispositions", str(f), "--repo", str(root)], cat)
    c = _sit_run(["code-loop", "check", "--diff", "main..HEAD", "--at-sha", sha2, "--branch", "feat/sit", "--repo", str(root)], cat)
    out = c.stdout + c.stderr
    check("②平移後寫表態、check 不擋 evidence 不在段範圍", w.returncode == 0 and "不在段範圍" not in out, f"{w.stderr[-300:]} {out[-600:]}")
    # ③材料起點不變、命中窗變了:C1 加整個函式(命中第 10、12 行),C2 把第 12 行改成也含觸發字;範圍換成 C1..C2 只命中第 12 行
    body1 = ("package app\n\nclass Repo(private val api: Api) {\n    suspend fun load(): Ui {\n"
             "        val first = 1\n        val second = 2\n        val third = 3\n        val fourth = 4\n        val fifth = 5\n"
             "        return coroutineScope {\n            val a = async { api.a() }\n            val keep = 0\n"
             "            Ui(a.await())\n        }\n    }\n}\n")
    body2 = body1.replace("            val keep = 0\n", "            val b = coroutineScope { async { api.b() } }\n")
    r2 = _sit_repo({"README2.md": "x\n"}, {"app/Screen.kt": body1})
    def g2(*a):
        return subprocess.run(["git", "-C", str(r2), *a], capture_output=True, text=True)
    c1 = _fo_rev(g2)
    (r2 / "app" / "Screen.kt").write_text(body2, encoding="utf-8")
    g2("add", "-A"); g2("commit", "-qm", "second trigger")
    tpl, t = _fo_sit_template(r2, cat, "main..HEAD")
    sit = tpl.get("kt-situation") or {}
    for a in sit.get("segments") or []:
        a["rows"] = {rid: ({"applies": True, "variant": "main", "evidence": "app/Screen.kt:11"} if rid == "D-1" else {"applies": False})
                     for rid in a["rows"]}
    wheres = [a.get("where") for a in sit.get("segments") or []]
    f = r2 / "disp.json"
    f.write_text(_j.dumps(_sit_fill_others(tpl), ensure_ascii=False), encoding="utf-8")
    w = _sit_run(["code-loop", "dispositions", str(f), "--repo", str(r2)], cat)
    tpl2, t2 = _fo_sit_template(r2, cat, f"{c1}..HEAD", "--carry")
    wheres2 = [a.get("where") for a in (tpl2.get("kt-situation") or {}).get("segments") or []]
    ev, _r = _fo_d1_evidence(tpl2)
    check("③前置:同一段、命中窗從 main..HEAD 到 C1..HEAD 變了", w.returncode == 0 and len(wheres) == len(wheres2) == 1 and wheres != wheres2,
          f"{wheres} {wheres2} {w.stderr[-300:]}")
    check("③材料起點不變、只有命中窗變:evidence 照舊第 11 行,不平移", ev == "app/Screen.kt:11", f"{ev} {t2.stderr[-300:]}")
    print("  ✓ t_kt_sit_carry_shifts_evidence")


def t_kt_sit_carry_clears_unknown_where():
    """[代碼審收尾順序 S8] carry 帶舊答案時:舊答案那段沒有 material、evidence 不在舊材料範圍內、或平移後不在新段範圍內 → 清空那列 evidence
    並加一句要重填的 note;材料起點差 12、evidence 在舊材料內而且平移後仍在新段範圍 → 平移、不加 note。
    判準來源:計劃預期值表 S8 三列、S7 第 1 列(行號照表手算)。翻紅釘:沒有 material 也照帶(改之前)→ ①紅;不判舊材料範圍 → ②b紅;不判新段範圍 → ③紅。"""
    print("t_kt_sit_carry_clears_unknown_where")
    m = _load_lumos_inproc()
    segs = [{"seg": "s1", "file": "a.kt", "start": 52, "end": 72, "rows": ["D-1"], "material": [42, 82]}]

    def carry(old_material, evidence):
        seg = {"seg": "s1", "where": "a.kt:40-60", "rows": {"D-1": {"applies": True, "variant": "main", "evidence": evidence}}}
        if old_material is not None:
            seg["material"] = old_material
        ent = m._kt_sit_template("q", segs, {"status": "satisfied", "segments": [seg]})
        return ent["segments"][0]["rows"]["D-1"]
    r = carry(None, "a.kt:55")
    check("①舊答案沒有 material:清空 evidence、note 要重填", r.get("evidence") == "" and "重填" in str(r.get("note") or ""), str(r))
    r = carry("a.kt:30-70", "a.kt:20")
    check("②evidence 不在舊材料 30-70:清空、note 要重填", r.get("evidence") == "" and "重填" in str(r.get("note") or ""), str(r))
    r = carry("a.kt:60-70", "a.kt:75")
    check("②b evidence 75 不在舊材料 60-70(平移 -18 後 57 雖在新段內):照樣清空、note 要重填", r.get("evidence") == "" and "重填" in str(r.get("note") or ""),
          str(r))
    r = carry("a.kt:30-70", "a.kt:65")
    check("③平移後 77 落在新段 52-72 之外:清空、note 要重填", r.get("evidence") == "" and "重填" in str(r.get("note") or ""), str(r))
    r = carry("a.kt:30-70", "a.kt:55")
    check("④對照:材料起點差 12、平移後 67 在新段內 → 平移、不加 note", r.get("evidence") == "a.kt:67" and "note" not in r, str(r))
    # ④c 邊界含端點(代碼審 r1 邊界 F1):平移後剛好落在新段第一行、最後一行照平移;evidence 剛好是舊材料第一行、最後一行也照平移
    for ev_old, ev_new in (("a.kt:40", "a.kt:52"), ("a.kt:60", "a.kt:72")):
        r = carry("a.kt:30-70", ev_old)
        check(f"④c {ev_old} 平移後落在新段 52-72 的端點 → {ev_new}、不加 note", r.get("evidence") == ev_new and "note" not in r, str(r))
    wide = [{"seg": "s1", "file": "a.kt", "start": 42, "end": 82, "rows": ["D-1"], "material": [42, 82]}]
    for ev_old, ev_new in (("a.kt:30", "a.kt:42"), ("a.kt:70", "a.kt:82")):
        seg = {"seg": "s1", "where": "a.kt:30-70", "material": "a.kt:30-70", "rows": {"D-1": {"applies": True, "variant": "main", "evidence": ev_old}}}
        r = m._kt_sit_template("q", wide, {"status": "satisfied", "segments": [seg]})["segments"][0]["rows"]["D-1"]
        check(f"④c {ev_old} 是舊材料 30-70 的端點、平移後 {ev_new} 是新段 42-82 的端點 → 照平移", r.get("evidence") == ev_new and "note" not in r, str(r))
    seg = {"seg": "s1", "where": "a.kt:40-60", "material": "a.kt:30-70",
           "rows": {"D-1": {"applies": True, "variant": "main", "evidence": "a.kt:55", "note": "上一輪要重填的註記"}}}
    r = m._kt_sit_template("q", segs, {"status": "satisfied", "segments": [seg]})["segments"][0]["rows"]["D-1"]
    check("④b 舊答案帶著上一輪的 note、這次平移成功 → 不留舊 note(編排者首輪自我變異:不清 note,上面照綠)",
          r.get("evidence") == "a.kt:67" and "note" not in r, str(r))
    ent = m._kt_sit_template("q", segs)
    check("⑤樣板每段多寫 material(檔:起-訖)", ent["segments"][0].get("material") == "a.kt:42-82", str(ent["segments"][0]))
    print("  ✓ t_kt_sit_carry_clears_unknown_where")


def t_fix_check_test_gap_category():
    """[代碼審收尾順序 S9] 修正紀錄某組 category 填 test-gap → fix-check 不報 category 問題;填 foo → 照舊報不在固定清單。
    判準來源:計劃預期值表 S9 兩列。翻紅釘:類別清單沒加 test-gap(改之前)→ ①紅。"""
    print("t_fix_check_test_gap_category")
    root, v, base, head = _fc_env()
    _fc_ledger(root, v)
    _fc_record(root, base, [_fc_group(cat="test-gap")])
    r = _fc_check(root, v)
    out = r.stdout
    check("①category test-gap:不報 category 問題", r.returncode == 0 and "不在固定清單" not in out, f"rc={r.returncode} {out[-800:]} {r.stderr[-300:]}")
    _fc_record(root, base, [_fc_group(cat="foo")])
    out = _fc_check(root, v).stdout
    check("②category foo:照舊報不在固定清單", "'foo' 不在固定清單" in out, out[-800:])
    print("  ✓ t_fix_check_test_gap_category")


def t_fix_check_test_only_hint():
    """[代碼審收尾順序 S10] 修補只改測試檔、修正紀錄 at 填產品碼函式 → 「標了已修但沒有改動」的原因後面接「只改測試時 at 寫測試檔:測試函式、
    category 填 test-gap」;照提示改成 at 指測試檔、category test-gap → 不再報這條。判準來源:計劃預期值表 S10。翻紅釘:不接提示(改之前)→ ①紅。"""
    print("t_fix_check_test_only_hint")
    root, v, base, head = _fc_env(prod_fix=False)
    _fc_ledger(root, v)
    _fc_record(root, base, [_fc_group(at="prod.py:clamp")])
    out = _fc_check(root, v).stdout
    check("①只改測試、at 填產品碼:原因接 test-gap 提示", "prod.py 在 base..修正後 沒有改動" in out
          and "只改測試時 at 寫測試檔:測試函式、category 填 test-gap" in out, out[-900:])
    _fc_record(root, base, [_fc_group(cat="test-gap", at="tests/test_x.py:t_clamp_cap")])
    out = _fc_check(root, v).stdout
    check("②照提示改 at 指測試檔:不再報沒有改動", "沒有改動" not in out, out[-900:])
    # ③對照:改到的檔裡沒有測試檔 → 不接提示(計劃範圍 5「改到的檔裡有測試檔才接」;編排者首輪自我變異:判法恆真,上面照綠)
    m = _load_lumos_inproc()
    check("③改到的檔沒有測試檔 → 不算;有 tests/test_x.py → 算", m._fix_changed_tests(str(root), ["prod.py", "README.md"], {}) is False
          and m._fix_changed_tests(str(root), ["tests/test_x.py"], {}) is True, "")
    print("  ✓ t_fix_check_test_only_hint")


def t_fix_changed_tests_multiplatform():
    """[[Projects/多平台寫法讀設定與站錯資料夾小修_計劃]] S1:修正關卡判「改到的檔裡有沒有測試檔」走平台資料——多平台寫法、最上層沒有
    test_profile 時每個平台用自己的根與設定;非預設平台的測試檔也算;平台根在樹外的那個平台略過、不清空其他平台;單平台寫法照舊。
    判準來源:計劃預期值表 S1。翻紅釘:照讀最上層 test_profile(改之前)→ 當成 C#,①②③紅;整段一個 try(樹外平台清空)→ ③紅。"""
    import json as _j
    import tempfile as _tf
    m = _load_lumos_inproc()
    kt = "android/app/src/test/kotlin/FooTest.kt"
    with _tf.TemporaryDirectory() as td:
        def mk(name, cfg):
            tree = Path(td) / name / "tree"
            (tree / ".lumos").mkdir(parents=True)
            (tree / ".lumos" / "config.json").write_text(_j.dumps(cfg), encoding="utf-8")
            (tree / kt).parent.mkdir(parents=True)
            (tree / kt).write_text("import org.junit.Test\nclass FooTest {\n    @Test fun clampCaps() {}\n}\n", encoding="utf-8")
            (tree / "android/app/src/main/kotlin").mkdir(parents=True)
            (tree / "android/app/src/main/kotlin/Caps.kt").write_text("fun caps() = 1\n", encoding="utf-8")
            (tree / "tools/tests").mkdir(parents=True)
            (tree / "tools/tests/test_y.py").write_text("def test_y():\n    assert True\n", encoding="utf-8")
            (tree / "tests").mkdir()
            (tree / "tests/test_x.py").write_text("def test_x():\n    assert True\n", encoding="utf-8")
            (tree / "prod.py").write_text("x = 1\n", encoding="utf-8")
            return str(tree)
        one = mk("one", {"platforms": {"kotlin": {"profile": "kotlin-junit", "root": "android"}}})
        check("①多平台只有 kotlin:改到 Kotlin 測試檔 → 算", m._fix_changed_tests(one, [kt], {}) is True, "")
        two = mk("two", {"default_platform": "kotlin", "platforms": {"kotlin": {"profile": "kotlin-junit", "root": "android"},
                                                                     "python": {"profile": "python", "root": "tools"}}})
        check("②兩個平台:只改到非預設平台的測試檔 → 算", m._fix_changed_tests(two, ["tools/tests/test_y.py"], {}) is True, "")
        out = mk("out", {"default_platform": "kotlin", "platforms": {"kotlin": {"profile": "kotlin-junit", "root": "android"},
                                                                     "out": {"profile": "python", "root": "../elsewhere"}}})
        (Path(out).parent / "elsewhere" / "tests").mkdir(parents=True)
        (Path(out).parent / "elsewhere" / "tests" / "test_z.py").write_text("def test_z():\n    pass\n", encoding="utf-8")
        check("③一個平台根在樹外:其他平台照算", m._fix_changed_tests(out, [kt], {}) is True, "")
        single = mk("single", {"test_profile": "python"})
        check("④單平台寫法照舊:tests/test_x.py 算、prod.py 不算", m._fix_changed_tests(single, ["tests/test_x.py"], {}) is True
              and m._fix_changed_tests(single, ["prod.py"], {}) is False, "")
    print("  ✓ t_fix_changed_tests_multiplatform")


def t_reread_record_default_report():
    """[代碼審收尾順序 S11] reread-prepare 對每份項目檔印預設報告路徑(項目檔同資料夾、.md 換成 -report.md);reread-record 不帶 --report、
    預設報告檔在 → 照常記錄;不在 → rc2 並印它找的路徑。判準來源:計劃預期值表 S11 兩列。翻紅釘:--report 仍必填(改之前)→ ②紅。"""
    print("t_reread_record_default_report")
    root, base = _rr_repo()
    _rr_touch(root, "src/a.py")
    _rr_touch(root, _rr_note("A"), "A 追加的一行")
    _nh_commit(root, "r")
    rc, out, files = _rr_prepare(root, f"{base}..HEAD")
    item = files[0] if files else None
    rep = item.with_name(item.name[:-3] + "-report.md") if item else None
    check("①prepare 印預設報告路徑", item is not None and str(rep) in out, out[-600:])
    if item is None:
        return
    _rr_report(rep, item, [])
    rc, o, e = _rr(root, "reread-record", "--prepared", str(item))
    check("②不帶 --report、預設報告檔在 → 照常記錄", rc == 0 and len(_rr_records(root)) == 1, f"rc={rc} {o[-300:]} {e[-300:]}")
    rep.unlink()
    rc, o, e = _rr(root, "reread-record", "--prepared", str(item))
    check("③預設報告檔不在 → rc2、印它找的路徑", rc == 2 and rep.name in e, f"rc={rc} {e[-300:]}")
    print("  ✓ t_reread_record_default_report")


def t_merge_side_first_push_says_why():
    """[代碼審收尾順序 S12] 推送目標是兩個母的合併提交、推送範圍從空樹算(遠端還沒有這個分支)→ code-loop check 擋下的原因說明為什麼不認
    合進來那一側,並給 --carry --branch 的做法;推一般提交(不是合併提交)→ 不多這句。判準來源:計劃預期值表 S12 兩列。翻紅釘:不講(改之前)→ ①紅。"""
    print("t_merge_side_first_push_says_why")
    d, g = _fo_high_repo()
    f = _fo_rev(g)
    g("checkout", "-q", "main")
    g("merge", "-q", "--no-ff", "--no-edit", "feat")
    mm = _fo_rev(g)
    empty = g("hash-object", "-t", "tree", "/dev/null").stdout.strip()
    r = subprocess.run([sys.executable, GRAPHCTL, "code-loop", "check", "--diff", f"{empty}..{mm}", "--at-sha", mm, "--branch", "main",
                        "--repo", str(d)], capture_output=True, text=True)
    out = r.stdout + r.stderr
    check("①合併提交、範圍從空樹算:擋下原因講遠端還沒有這個分支、給 --carry --branch", r.returncode == 1 and "遠端還沒有這個分支" in out
          and "--carry --branch" in out, out[-800:])
    r = subprocess.run([sys.executable, GRAPHCTL, "code-loop", "check", "--diff", f"{empty}..{f}", "--at-sha", f, "--branch", "feat",
                        "--repo", str(d)], capture_output=True, text=True)
    out = r.stdout + r.stderr
    check("②一般提交:照擋、不多那句", r.returncode == 1 and "遠端還沒有這個分支" not in out, out[-600:])
    print("  ✓ t_merge_side_first_push_says_why")


def t_disp_template_carry_empty_hint():
    """[代碼審收尾順序 S13] 在 main 上 --dispositions-template --carry、main 沒有表態 → stderr 印「這個分支沒有表態;要帶別的分支的答案加
    --branch <分支>」;分支有表態時不印。判準來源:計劃預期值表 S13。翻紅釘:不印(改之前)→ ①紅。"""
    print("t_disp_template_carry_empty_hint")
    d, g = _fo_high_repo()
    r = subprocess.run([sys.executable, GRAPHCTL, "pitfalls", "--diff", "main..feat", "--dispositions-template", "--carry", "--branch", "main",
                        "--repo", str(d)], capture_output=True, text=True)
    check("①讀不到那個分支的表態:stderr 提示加 --branch", r.returncode == 0 and "要帶別的分支的答案加 --branch" in r.stderr, r.stderr[-400:])
    _answer_stack_questions(str(d), diff="main..HEAD")
    r = subprocess.run([sys.executable, GRAPHCTL, "pitfalls", "--diff", "main..HEAD", "--dispositions-template", "--carry", "--repo", str(d)],
                       capture_output=True, text=True)
    check("②分支有表態:不印", r.returncode == 0 and "要帶別的分支的答案加 --branch" not in r.stderr, r.stderr[-400:])
    print("  ✓ t_disp_template_carry_empty_hint")


def _fo_bj_merged(cat, votes, vote0=None):
    """功能分支 feat/sit 寫好作者表態與 votes 那幾段的第一盲判,再 --no-ff 合進 main → (根, git 函式, 段身分, 合併提交, 樣板)。
    樣板是在 main 上 --carry --branch feat/sit 產的。盲判要在合併之前寫:合併之後 feat/sit 的頂端已在主線上、沒有段可判。
    vote0 給了就換掉段一 D-1 那一票(預設適用照做,跟作者同)。"""
    root, sha, segs = _fo_bj_setup(cat)
    rows = {0: ("D-1", vote0 or {"applies": True, "followed": True, "reason": "看段材料判的"}),
            1: ("D-3", {"applies": False, "reason": "看段材料判的"})}
    w = _bj_write(root, cat, {"segments": [{"seg": segs[i], "rows": {rows[i][0]: rows[i][1]}} for i in votes]})
    assert w.returncode == 0, w.stderr[-400:]
    def g(*a):
        return subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True)
    g("checkout", "-q", "main")
    g("merge", "-q", "--no-ff", "--no-edit", "feat/sit")
    tpl, t = _fo_sit_template(root, cat, "HEAD~1..HEAD", "--carry", "--branch", "feat/sit")
    return root, g, segs, _fo_rev(g), tpl, t


def _fo_bj_write_main(root, cat, tpl):
    import json as _j
    f = root / "disp-main.json"
    f.write_text(_j.dumps(_sit_fill_others(tpl), ensure_ascii=False), encoding="utf-8")
    return _sit_run(["code-loop", "dispositions", str(f), "--repo", str(root)], cat)


def t_blind_judge_follows_carried_branch():
    """[代碼審收尾順序 S14] 主線上的表態從功能分支 --carry --branch 帶來(樣板寫 carried_from、寫帳記下),主線那段整段沒有盲判票時,
    code-loop check 讀功能分支同段身分的票:功能分支只判了段一 → 段二照擋缺盲判、段一不擋;功能分支兩段都判了 → 不擋缺盲判;
    樣板 carried_from 指到治理帳沒有表態的分支 → code-loop dispositions rc2 講來源分支沒有表態紀錄。
    判準來源:計劃預期值表 S14 三列。翻紅釘:樣板不寫 carried_from(改之前)→ ①紅;check 不讀後備分支 → ④紅;不驗來源分支 → ⑤紅。"""
    print("t_blind_judge_follows_carried_branch")
    cat = _sit_catalog()
    root, g, segs, mm, tpl, t = _fo_bj_merged(cat, (0,))
    check("①樣板的情境題寫 carried_from: feat/sit", (tpl.get("kt-situation") or {}).get("carried_from") == "feat/sit",
          f"{(tpl.get('kt-situation') or {}).get('carried_from')} {t.stderr[-300:]}")
    wr = _fo_bj_write_main(root, cat, tpl)
    evs = [e for e in _sit_gov_events(root) if e.get("kind") == "dispositions" and e.get("branch") == "main"]
    rec = ((evs[-1].get("dispositions") or {}).get("kt-situation") or {}) if evs else {}
    check("②寫帳記下 carried_from", wr.returncode == 0 and rec.get("carried_from") == "feat/sit", f"{wr.stderr[-300:]} {rec.get('carried_from')}")
    # ②b 在 main 上再 --carry(來源就是寫入分支):舊紀錄的 carried_from 照帶進樣板,不因再 carry 一次而消失
    # (計劃〈做法〉6;編排者首輪自我變異:不沿用舊 carried_from,上面照綠)
    tpl2, t2 = _fo_sit_template(root, cat, "HEAD~1..HEAD", "--carry")
    check("②b 在 main 上再 carry:樣板照帶 carried_from: feat/sit", (tpl2.get("kt-situation") or {}).get("carried_from") == "feat/sit",
          f"{(tpl2.get('kt-situation') or {}).get('carried_from')} {t2.stderr[-300:]}")
    c = _sit_run(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", mm, "--branch", "main", "--repo", str(root)], cat)
    out = c.stdout + c.stderr
    miss = out.split("缺第一盲判", 1)[-1].split("——", 1)[0] if "缺第一盲判" in out else ""
    check("③功能分支只判了段一:段二照擋缺盲判、段一不擋", c.returncode == 1 and segs[1] in miss and segs[0] not in miss, out[-900:])
    # ③b 盲判樣板 --missing 跟 check 讀同一份票(含後備):只列段二,不叫人重判功能分支已判的段一(代碼審 r1 正確性 F2、通才 F4)
    import json as _j
    tb = _sit_run(["code-loop", "blind-judge", "--template", "--missing", "--diff", "HEAD~1..HEAD", "--at-sha", mm, "--branch", "main",
                   "--repo", str(root)], cat)
    tsegs = [s_.get("seg") for s_ in (_j.loads(tb.stdout).get("segments") or [])] if tb.stdout.strip().startswith("{") else []
    check("③b 盲判樣板 --missing 也讀後備票:只列段二、不列功能分支已判的段一", segs[1] in tsegs and segs[0] not in tsegs,
          f"{tsegs} {tb.stderr[-400:]}")
    bad = _sit_fill_others(dict(tpl))
    bad["kt-situation"] = dict(bad["kt-situation"], carried_from="ghost")
    wr = _fo_bj_write_main(root, cat, bad)
    check("⑤carried_from 指到沒有表態紀錄的分支:rc2、講來源分支沒有表態紀錄", wr.returncode == 2 and "ghost" in wr.stderr and "沒有表態紀錄" in wr.stderr,
          wr.stderr[-400:])
    root, g, segs, mm, tpl, t = _fo_bj_merged(cat, (0, 1))
    wr = _fo_bj_write_main(root, cat, tpl)
    c = _sit_run(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", mm, "--branch", "main", "--repo", str(root)], cat)
    out = c.stdout + c.stderr
    check("④功能分支兩段都判了:main 不擋缺盲判", wr.returncode == 0 and "缺第一盲判" not in out and c.returncode == 0, f"{wr.stderr[-300:]} {out[-900:]}")
    # ⑥後備只補「目標分支整段沒有票」的段(計劃範圍 4):目標分支自己有票的段不被後備分支的票蓋掉、也不混進後備的仲裁票
    # (編排者首輪自我變異:把「整段沒有票才補」改成一律補,上面 ①–⑤ 照綠)
    import shutil as _sh
    m = _load_lumos_inproc()
    sa, sb = _bjt_seg("a"), _bjt_seg("b")
    lroot = _bjt_ledger([_bjt_line(branch="main", role="first", written_at="w1", blind_judge=_bjt_judg(sa, reason="main-own")),
                         _bjt_line(branch="feat/sit", role="first", written_at="w2", blind_judge=_bjt_judg(sa, reason="feat-a")),
                         _bjt_line(branch="feat/sit", role="arbiter", written_at="w3", blind_judge=_bjt_judg(sa, reason="feat-arb")),
                         _bjt_line(branch="feat/sit", role="first", written_at="w4", blind_judge=_bjt_judg(sb, reason="feat-b"))])
    got = m._kt_bj_read(lroot, "main", fallback="feat/sit")
    cell_a = ((got.get(sa) or {}).get("D-1") or {})
    cell_b = ((got.get(sb) or {}).get("D-1") or {})
    check("⑥目標分支自己有票的段照用自己的票、不混後備的仲裁;整段沒票的段才用後備的票",
          (cell_a.get("first") or {}).get("reason") == "main-own" and "arbiter" not in cell_a
          and (cell_b.get("first") or {}).get("reason") == "feat-b", str(got)[:400])
    _sh.rmtree(lroot, ignore_errors=True)
    # ⑦carried_from 寫成寫入分支自己:照寫、紀錄裡不留這一欄(計劃範圍 4「跟寫入分支不同才記進紀錄」;編排者首輪自我變異:不拿掉,上面照綠)
    same = _sit_fill_others(dict(tpl))
    same["kt-situation"] = dict(same["kt-situation"], carried_from="main")
    wr = _fo_bj_write_main(root, cat, same)
    evs = [e for e in _sit_gov_events(root) if e.get("kind") == "dispositions" and e.get("branch") == "main"]
    rec = ((evs[-1].get("dispositions") or {}).get("kt-situation") or {}) if evs else {}
    check("⑦carried_from 等於寫入分支:rc0、紀錄不留 carried_from", wr.returncode == 0 and "carried_from" not in rec, f"{wr.stderr[-300:]} {rec.get('carried_from')}")
    print("  ✓ t_blind_judge_follows_carried_branch")


# ── 代碼審收尾順序 2026-12-06 修訂(範圍 1 沒有遠端放行、範圍 4 盲判逐格合併)──────────────
_FO_NR = "沒有任何遠端"


def _fo_nr_repo(branch="main", fmt=None, n=3):
    """沒有遠端的 repo:docs/ 在(治理帳寫得進去)、branch 上 n 個提交 → (根, git 函式)。fmt 給了就照它建(sha256)。"""
    d = Path(tempfile.mkdtemp(prefix="gctl-fo-nr-"))
    def g(*a):
        return subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True)
    g("init", "-q", "-b", branch, *(["--object-format=" + fmt] if fmt else []))
    g("config", "user.email", "t@t.t")
    g("config", "user.name", "t")
    (d / "docs").mkdir()
    for i in range(n):
        (d / f"n{i}.md").write_text(f"{i}\n")
        g("add", "-A")
        g("commit", "-qm", f"c{i}")
    return d, g


def _fo_gov(d):
    import json as _j
    p = Path(d) / "docs" / ".governance-log.jsonl"
    return [_j.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip().startswith("{")] if p.is_file() else []


def _fo_check(d, *extra):
    r = subprocess.run([sys.executable, GRAPHCTL, "code-loop", "check", *extra, "--repo", str(d)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def _fo_rm(*dirs):
    import shutil as _sh
    for x in dirs:
        _sh.rmtree(x, ignore_errors=True)


def t_codeloop_check_no_remote_releases():
    """[代碼審收尾順序 S21] 一個遠端都沒有、不帶 --diff 跑本機 code-loop check、預設起點會算成空樹時放行:rc 0、輸出含「沒有任何遠端」與
    --diff 帶法、治理帳多一筆 gate=code-loop kind=fail-open、不印 merge-base == HEAD。四種形狀各一次:只有 main、只有 develop、
    SHA-256 repo、孤兒分支(本機 main 在、跟它沒有共同祖先)。判準來源:計劃預期值表 S21 四列(使用者 2026-12-06 裁定原話「直接放行」)。
    翻紅釘:不走放行出口(改之前從空樹算)→ 四列都紅;放行不記 fail-open 帳 → 四列都紅;孤兒分支沒算成空樹 → ④紅。"""
    print("t_codeloop_check_no_remote_releases")
    made = []

    def one(label, d):
        made.append(d)
        rc, out = _fo_check(d)
        fo = [e for e in _fo_gov(d) if e.get("gate") == "code-loop" and e.get("kind") == "fail-open"]
        check(f"{label}:rc 0、含「沒有任何遠端」與 --diff 帶法、一筆 code-loop fail-open、不印 merge-base == HEAD",
              rc == 0 and _FO_NR in out and "--diff" in out and len(fo) == 1 and "merge-base == HEAD" not in out,
              f"rc={rc} fail-open={len(fo)} {out[-600:]}")
    one("①只有 main", _fo_nr_repo()[0])
    one("②只有 develop(沒有 main/master)", _fo_nr_repo(branch="develop")[0])
    one("③SHA-256 repo", _fo_nr_repo(fmt="sha256")[0])
    d, g = _fo_nr_repo()
    g("checkout", "-q", "--orphan", "o")
    for i in (1, 2):
        (d / f"o{i}.md").write_text(f"{i}\n")
        g("add", "-A")
        g("commit", "-qm", f"o{i}")
    mb = g("merge-base", "HEAD", "main")
    check("④前置:孤兒分支 o 跟本機 main 沒有共同祖先", mb.returncode != 0 and not mb.stdout.strip(), mb.stdout)
    one("④孤兒分支(本機 main 在、沒有共同祖先)", d)
    _fo_rm(*made)
    print("  ✓ t_codeloop_check_no_remote_releases")


def t_codeloop_check_no_remote_only_when_no_remote():
    """[代碼審收尾順序 S22] 只有「git remote 列不出任何遠端、起點會算成空樹」兩件都成立才走放行出口:①有遠端 origin、遠端還沒有任何分支、
    在 main 上 → 範圍 <空樹>..HEAD、check 照判、不印「沒有任何遠端」;②沒有遠端、本機 main 在 m0、功能分支 f 多兩個提交 → 範圍 m0..HEAD;
    ③沒有遠端、在 main 上、git remote 跑失敗(假 git 包裝讓 remote 子指令 rc 1)→ 當成有遠端、照舊從空樹算。
    預期值是 git 直接查到的提交與空樹,不經被測函式。判準來源:計劃預期值表 S22 三列。
    翻紅釘:只看起點是空樹、不問有沒有遠端 → ①紅;git remote 失敗當成沒有遠端 → ③紅;只看沒有遠端、不看起點 → ②紅。"""
    print("t_codeloop_check_no_remote_only_when_no_remote")
    import os as _os
    import shutil as _sh
    m = _load_lumos_inproc()
    d1, g = _fo_nr_repo()
    bare = Path(tempfile.mkdtemp(prefix="gctl-fo-bare-"))
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(bare)], capture_output=True)
    g("remote", "add", "origin", str(bare))
    empty = g("hash-object", "-t", "tree", "/dev/null").stdout.strip()
    loc = _fo_local(m, d1)
    rc, out = _fo_check(d1)
    check("①有遠端、遠端沒有分支:範圍從空樹算、check 照判、不印「沒有任何遠端」", loc == f"{empty}..HEAD" and _FO_NR not in out,
          f"local={loc} rc={rc} {out[-400:]}")
    d2, g = _fo_nr_repo()
    m0 = _fo_rev(g)
    g("checkout", "-qb", "f")
    for i in (1, 2):
        (d2 / f"f{i}.md").write_text(f"{i}\n")
        g("add", "-A")
        g("commit", "-qm", f"f{i}")
    loc = _fo_local(m, d2)
    rc, out = _fo_check(d2)
    check("②沒有遠端、在功能分支、本機有 main:範圍 m0..HEAD,不走放行出口", loc == f"{m0}..HEAD" and _FO_NR not in out,
          f"local={loc} m0={m0[:8]} rc={rc} {out[-400:]}")
    d3, g = _fo_nr_repo()
    empty = g("hash-object", "-t", "tree", "/dev/null").stdout.strip()
    fake = Path(tempfile.mkdtemp(prefix="gctl-fo-fakegit-"))
    real = _sh.which("git")
    (fake / "git").write_text(f'#!/bin/sh\nif [ "$1" = "-C" ] && [ "$3" = "remote" ]; then exit 1; fi\nexec "{real}" "$@"\n', encoding="utf-8")
    (fake / "git").chmod(0o755)
    old = _os.environ.get("PATH", "")
    _os.environ["PATH"] = f"{fake}{_os.pathsep}{old}"
    try:
        probe = subprocess.run(["git", "-C", str(d3), "remote"], capture_output=True, text=True)
        loc = _fo_local(m, d3)
    finally:
        _os.environ["PATH"] = old
    check("③前置:假 git 讓 git remote 回 1", probe.returncode == 1, f"rc={probe.returncode}")
    check("③git remote 失敗:當成有遠端,照舊從空樹算", loc == f"{empty}..HEAD", f"local={loc}")
    _fo_rm(d1, d2, d3, bare, fake)
    print("  ✓ t_codeloop_check_no_remote_only_when_no_remote")


def _fo_nr_sit_main():
    """沒有遠端、main 上有情境段的提交(_sit_repo 的 feat/sit 快轉進 main、簽出 main)→ (根, 型錄)。"""
    cat = _sit_catalog()
    root = _sit_repo({"README2.md": "x\n"}, {"app/Screen.kt": _SIT_S2_KT})
    for a in (("checkout", "-q", "main"), ("merge", "-q", "--ff-only", "feat/sit")):
        subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True)
    return root, cat


def t_blind_judge_no_remote_releases():
    """[代碼審收尾順序 S23] 一個遠端都沒有、在 main 上(有情境段的提交)不帶 --diff 跑 code-loop blind-judge --template:印同一句放行原因
    (含「沒有任何遠端」)、rc 0、沒有段,不印「算不出改動範圍」。判準來源:計劃預期值表 S23。
    翻紅釘:盲判樣板不走同一個出口(照舊從空樹算出段)→ ①紅。"""
    print("t_blind_judge_no_remote_releases")
    import json as _j
    root, cat = _fo_nr_sit_main()
    t = _sit_run(["code-loop", "blind-judge", "--template", "--repo", str(root)], cat)
    segs = (_j.loads(t.stdout).get("segments") or []) if t.stdout.strip().startswith("{") else []
    check("①沒有遠端、在 main 上:rc 0、stderr 含「沒有任何遠端」、沒有段、不印算不出改動範圍",
          t.returncode == 0 and _FO_NR in t.stderr and not segs and "算不出改動範圍" not in t.stderr,
          f"rc={t.returncode} segs={len(segs)} {t.stderr[-500:]}")
    _fo_rm(root, cat.parent)
    print("  ✓ t_blind_judge_no_remote_releases")


def t_no_remote_exit_write_and_situation_rule():
    """[代碼審收尾順序 S27] 一個遠端都沒有、在 main 上不帶 --diff:①給盲判結果檔寫入 → rc 2、stderr 含「沒有任何遠端」與「要帶 --diff」、
    不含「對不上被推版本的任何一段」、帳沒寫;②跑 lumos situation-rule → rc 2、同上兩句、計劃沒動、殺傷力沒跑;
    ③對照:有遠端、功能分支頂端已在遠端主線上、不帶 --diff 跑盲判 --template → 照舊印已在主線上、rc 0。
    判準來源:計劃預期值表 S27 三列。翻紅釘:寫入與人裁不認出口(照舊往下比段)→ ①印「對不上任何一段」紅、②紅;
    把「已在主線上」那條也改走出口 → ③紅。"""
    print("t_no_remote_exit_write_and_situation_rule")
    import json as _j
    root, cat = _fo_nr_sit_main()
    f = root / "bj-nr.json"
    f.write_text(_j.dumps({"segments": [{"seg": "0123456789abcdef", "rows": {"D-1": {"applies": False, "reason": "看段材料判的"}}}]},
                          ensure_ascii=False), encoding="utf-8")
    before = len(_bj_events(root))
    w = _sit_run(["code-loop", "blind-judge", str(f), "--repo", str(root)], cat)
    check("①盲判寫入:rc 2、含「沒有任何遠端」與「要帶 --diff」、不含「對不上被推版本的任何一段」、帳沒寫",
          w.returncode == 2 and _FO_NR in w.stderr and "要帶 --diff" in w.stderr and "對不上被推版本的任何一段" not in w.stderr
          and len(_bj_events(root)) == before, f"rc={w.returncode} {w.stderr[-500:]}")
    cat2 = _srl_cat()
    root2, plan, sha = _sra_repo(_SRL_KT, runner=_SRL_RUNNER)
    seg = _sra_seg(root2, cat2, sha, 4)
    for a in (("checkout", "-q", "main"), ("merge", "-q", "--ff-only", "feat/sit")):
        subprocess.run(["git", "-C", str(root2), *a], capture_output=True, text=True)
    pbefore = plan.read_bytes()
    r = _srl_run(root2, cat2, *_srl_args(seg or "0123456789abcdef"))
    check("②situation-rule:rc 2、含「沒有任何遠端」與「要帶 --diff」、不含「對不上被推版本的任何一段」、計劃沒動、殺傷力沒跑",
          r.returncode == 2 and _FO_NR in r.stderr and "要帶 --diff" in r.stderr and "對不上被推版本的任何一段" not in r.stderr
          and plan.read_bytes() == pbefore and not _srl_kill(root2), f"seg={seg} rc={r.returncode} {r.stderr[-500:]}")
    root3 = _sit_repo({"README2.md": "x\n"}, {"app/Screen.kt": _SIT_S2_KT})
    bare = Path(tempfile.mkdtemp(prefix="gctl-fo-bare-"))
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(bare)], capture_output=True)
    for a in (("remote", "add", "origin", str(bare)), ("checkout", "-q", "main"), ("merge", "-q", "--ff-only", "feat/sit"),
              ("push", "-q", "--no-verify", "origin", "main"), ("fetch", "-q", "origin"), ("checkout", "-q", "feat/sit")):
        subprocess.run(["git", "-C", str(root3), *a], capture_output=True, text=True)
    t = _sit_run(["code-loop", "blind-judge", "--template", "--repo", str(root3)], cat)
    check("③對照:有遠端、功能分支頂端已在遠端主線上 → 照舊印已在主線上、rc 0、不印沒有任何遠端",
          t.returncode == 0 and "已在主線上" in t.stderr and _FO_NR not in t.stderr, f"rc={t.returncode} {t.stderr[-500:]}")
    _fo_rm(root, root2, root3, bare, cat.parent, cat2.parent)
    print("  ✓ t_no_remote_exit_write_and_situation_rule")


def t_codeloop_pass_no_remote_exit():
    """[代碼審收尾順序 S28] 一個遠端都沒有、只有 main、docs/ 在,跑 code-loop pass --note x:rc 0、治理帳有 gate=code-loop kind=passed 與
    kind=fail-open 各一筆、stderr 含「沒有任何遠端」;新增告警與表態兩道不跑(治理帳沒有 code-loop 以外的閘)。
    判準來源:計劃預期值表 S28。翻紅釘:pass 照從空樹算兩道(改之前)→ ①②紅;pass 不印原因句 → ①紅。"""
    print("t_codeloop_pass_no_remote_exit")
    d, _g = _fo_nr_repo()
    r = subprocess.run([sys.executable, GRAPHCTL, "code-loop", "pass", "--note", "x", "--repo", str(d)], capture_output=True, text=True)
    evs = _fo_gov(d)
    kinds = [e.get("kind") for e in evs if e.get("gate") == "code-loop"]
    others = [e.get("gate") for e in evs if e.get("gate") != "code-loop"]
    check("①rc 0、帳有 passed 與 fail-open 各一筆、stderr 含「沒有任何遠端」",
          r.returncode == 0 and kinds.count("passed") == 1 and kinds.count("fail-open") == 1 and _FO_NR in r.stderr,
          f"rc={r.returncode} kinds={kinds} {r.stderr[-500:]}")
    check("②新增告警與表態兩道不跑:治理帳沒有 code-loop 以外的閘", not others, str(others))
    _fo_rm(d)
    print("  ✓ t_codeloop_pass_no_remote_exit")


_FO_DISAGREE = {"applies": True, "followed": False, "reason": "看段材料判的:沒照做"}


def _fo_bj_main_write(root, cat, doc, *flags):
    """在 main 寫一份盲判結果(範圍 HEAD~1..HEAD,同 S14 對 main 的 check)。"""
    import json as _j
    f = root / "bj-main.json"
    f.write_text(_j.dumps(doc, ensure_ascii=False), encoding="utf-8")
    return _sit_run(["code-loop", "blind-judge", str(f), *flags, "--diff", "HEAD~1..HEAD", "--branch", "main", "--repo", str(root)], cat)


def _fo_bj_row(ev, seg, rid="D-1"):
    return (((ev.get("blind_judge") or {}).get(seg) or {}).get("rows") or {}).get(rid) or {}


def t_blind_judge_write_reads_fallback():
    """[代碼審收尾順序 S25] main 的表態情境題帶 carried_from=feat/sit、feat/sit 對段一 D-1 有第一盲判(判適用沒照做,作者答照做)、
    main 沒有任何段一的票:①在 main 對那格寫第一盲判 → rc 2、講全都已有紀錄、帳沒寫;②在 main 寫那格的仲裁 → rc 0、帳多一筆
    role=arbiter branch=main、那列帶 first_branch=feat/sit;③接著 check 照仲裁判,不擋缺仲裁、不擋缺第一盲判。
    判準來源:計劃預期值表 S25 兩列。翻紅釘:寫入照舊只讀 main 自己的格 → ①寫進去紅、②講仲裁沒有對象紅;不記 first_branch → ②紅;
    check 整段替換(main 寫了仲裁就整段不取後備)→ ③紅。"""
    print("t_blind_judge_write_reads_fallback")
    cat = _sit_catalog()
    root, _g, segs, mm, tpl, _t = _fo_bj_merged(cat, (0, 1), vote0=_FO_DISAGREE)
    wr = _fo_bj_write_main(root, cat, tpl)
    check("前置:main 的表態帶 carried_from 寫進帳", wr.returncode == 0 and (tpl.get("kt-situation") or {}).get("carried_from") == "feat/sit",
          wr.stderr[-300:])
    n0 = len(_bj_events(root))
    w = _fo_bj_main_write(root, cat, {"segments": [{"seg": segs[0], "rows": {"D-1": {"applies": True, "followed": True, "reason": "main 自己判的"}}}]})
    check("①在 main 對後備已有第一盲判的格寫第一盲判:rc 2、講全都已有紀錄、帳沒寫",
          w.returncode == 2 and "全都已有紀錄" in w.stderr and len(_bj_events(root)) == n0, f"rc={w.returncode} {w.stderr[-400:]}")
    w = _fo_bj_main_write(root, cat, {"segments": [{"seg": segs[0], "rows": {"D-1": {"applies": True, "followed": True, "reason": "仲裁:照做了"}}}]},
                          "--arbiter")
    new = _bj_events(root)[n0:]
    row = _fo_bj_row(new[-1], segs[0]) if new else {}
    check("②在 main 寫那格的仲裁:rc 0、帳多一筆 role=arbiter branch=main、那列帶 first_branch=feat/sit",
          w.returncode == 0 and len(new) == 1 and new[-1].get("role") == "arbiter" and new[-1].get("branch") == "main"
          and row.get("first_branch") == "feat/sit", f"rc={w.returncode} {w.stderr[-400:]} {new[-1:] if new else ''}")
    c = _sit_run(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", mm, "--branch", "main", "--repo", str(root)], cat)
    out = c.stdout + c.stderr
    check("③接著 check 照仲裁判:不擋缺仲裁、不擋缺第一盲判", c.returncode == 0 and "缺仲裁" not in out and "缺第一盲判" not in out, out[-900:])
    _fo_rm(root, cat.parent)
    print("  ✓ t_blind_judge_write_reads_fallback")


def _fo_bjv(reason, applies=False, followed=None, first_branch=None):
    v = {"applies": applies, **({"followed": followed} if applies else {}), "reason": reason}
    if first_branch:
        v["first_branch"] = first_branch
    return v


def _fo_bjl(branch, role, w, seg, rows):
    """一筆盲判帳:rows={列: 票}(票可帶 first_branch,_fo_bjv 造)。"""
    return _bjt_line(branch=branch, role=role, written_at=w, blind_judge={seg: {"file": "app/A.kt", "rows": rows}})


def _fo_reason(cells, seg, rid, role):
    return (((cells.get(seg) or {}).get(rid) or {}).get(role) or {}).get("reason")


def t_blind_judge_fallback_merges_per_cell():
    """[代碼審收尾順序 S26] 逐格合併(_kt_bj_read 帶後備分支):①feat/sit 對段 sa 的 D-1、D-2 都有第一盲判,main 只寫了 sa D-2 的第一盲判 →
    合併後 D-1 是 feat/sit 的、D-2 是 main 的,check 不擋缺第一盲判 D-1、盲判樣板 --missing 不再列;②main 對 sa D-1 有自己的第一盲判、
    feat/sit 對 sa D-1 有第一盲判與仲裁 → 第一盲判是 main 的、沒有仲裁;③某格只寫了仲裁:main 對 feat/sit 的第一盲判寫的仲裁
    (帶 first_branch=feat/sit)優先於 feat/sit 那格自己的仲裁;main 沒寫時才取 feat/sit 那格的仲裁。
    預期值照計劃預期值表 S26 兩列與條款 S26 的仲裁順序逐格手寫。翻紅釘:整段替換(現況)→ ①紅;逐角色對稱(後備仲裁配到 main 的第一盲判)
    → ②紅;仲裁先取後備那格的 → ③紅。"""
    print("t_blind_judge_fallback_merges_per_cell")
    m = _load_lumos_inproc()
    sa, sb = _bjt_seg("a"), _bjt_seg("b")
    f, mn = "feat/sit", "main"
    lr1 = _bjt_ledger([_fo_bjl(f, "first", "w1", sa, {"D-1": _fo_bjv("f-d1"), "D-2": _fo_bjv("f-d2")}),
                       _fo_bjl(mn, "first", "w2", sa, {"D-2": _fo_bjv("main-d2")})])
    got = m._kt_bj_read(lr1, mn, fallback=f)
    check("①第一盲判 D-1 是 feat/sit 的、D-2 是 main 的", _fo_reason(got, sa, "D-1", "first") == "f-d1"
          and _fo_reason(got, sa, "D-2", "first") == "main-d2", str(got)[:400])
    segs = [{"seg": sa, "file": "app/A.kt", "start": 1, "end": 9, "rows": ["D-1", "D-2"]}]
    ent = {"segments": [{"seg": sa, "rows": {"D-1": {"applies": False}, "D-2": {"applies": False}}}]}
    probs, _n = m._kt_bj_check(segs, ent, got)
    check("①b check 不擋缺第一盲判", not any("缺第一盲判" in p for p in probs), str(probs)[:400])
    check("①c 盲判樣板 --missing 不列 D-1、D-2", m._kt_bj_pick_rows(segs[0], "missing", got, {}) == [], "")
    lr2 = _bjt_ledger([_fo_bjl(mn, "first", "w1", sa, {"D-1": _fo_bjv("main-own")}),
                       _fo_bjl(f, "first", "w2", sa, {"D-1": _fo_bjv("f-first")}),
                       _fo_bjl(f, "arbiter", "w3", sa, {"D-1": _fo_bjv("f-arb")})])
    got = m._kt_bj_read(lr2, mn, fallback=f)
    cell = (got.get(sa) or {}).get("D-1") or {}
    check("②main 有自己的第一盲判:整格照用 main 的、不配 feat/sit 的仲裁", _fo_reason(got, sa, "D-1", "first") == "main-own"
          and "arbiter" not in cell, str(got)[:400])
    lr3 = _bjt_ledger([_fo_bjl(f, "first", "w1", sa, {"D-1": _fo_bjv("f-first-a")}),
                       _fo_bjl(f, "arbiter", "w2", sa, {"D-1": _fo_bjv("f-arb-a")}),
                       _fo_bjl(mn, "arbiter", "w3", sa, {"D-1": _fo_bjv("main-arb-a", first_branch=f)}),
                       _fo_bjl(f, "first", "w4", sb, {"D-1": _fo_bjv("f-first-b")}),
                       _fo_bjl(f, "arbiter", "w5", sb, {"D-1": _fo_bjv("f-arb-b")})])
    got = m._kt_bj_read(lr3, mn, fallback=f)
    check("③main 只寫了仲裁(first_branch=feat/sit):第一盲判取 feat/sit 的、仲裁取 main 的",
          _fo_reason(got, sa, "D-1", "first") == "f-first-a" and _fo_reason(got, sa, "D-1", "arbiter") == "main-arb-a", str(got)[:400])
    check("③b main 沒寫仲裁的格:仲裁取 feat/sit 那格自己的", _fo_reason(got, sb, "D-1", "first") == "f-first-b"
          and _fo_reason(got, sb, "D-1", "arbiter") == "f-arb-b", str(got)[:400])
    cf = m._kt_bj_carried_from
    check("④來源分支只認非空字串(_kt_bj_carried_from)", cf({"carried_from": f}) == f and cf({"carried_from": ""}) is None
          and cf({"carried_from": 3}) is None and cf({}) is None and cf(None) is None, "")
    _fo_rm(lr1, lr2, lr3)
    print("  ✓ t_blind_judge_fallback_merges_per_cell")


def t_blind_judge_arbiter_bound_to_first_source():
    """[代碼審收尾順序 S29] 仲裁只配它判的那張第一盲判:①(端到端)main 表態 carried_from=feat/sit,feat/sit 對段一 D-1 有第一盲判(判沒照做),
    main 寫了那格的仲裁(帳帶 first_branch=feat/sit);之後 main 重寫表態拿掉 carried_from、main 再寫段一 D-1 自己的第一盲判且跟作者不同
    → check 擋缺仲裁(先前那張仲裁不配);②(帳)main 還帶 carried_from 但另有自己的第一盲判 → 那張帶 first_branch 的仲裁不配;
    ③沒有後備時帶 first_branch 的仲裁一律不用;④舊帳:main 自己的第一盲判與仲裁(沒有 first_branch)、沒有 carried_from → 照舊配在一起。
    判準來源:計劃預期值表 S29 兩列。翻紅釘:折帳只按角色併、不看 first_branch → ①②③紅;配自己的仲裁也被當成配後備 → ④紅。"""
    print("t_blind_judge_arbiter_bound_to_first_source")
    cat = _sit_catalog()
    root, _g, segs, mm, tpl, _t = _fo_bj_merged(cat, (0, 1), vote0=_FO_DISAGREE)
    wr = _fo_bj_write_main(root, cat, tpl)
    w = _fo_bj_main_write(root, cat, {"segments": [{"seg": segs[0], "rows": {"D-1": {"applies": True, "followed": True, "reason": "仲裁:照做了"}}}]},
                          "--arbiter")
    check("①前置:main 對 feat/sit 的第一盲判寫仲裁 rc 0", wr.returncode == 0 and w.returncode == 0, f"{wr.stderr[-300:]} {w.stderr[-300:]}")
    no_cf = _sit_fill_others(dict(tpl))
    no_cf["kt-situation"] = {k: v for k, v in no_cf["kt-situation"].items() if k != "carried_from"}
    wr = _fo_bj_write_main(root, cat, no_cf)
    w = _fo_bj_main_write(root, cat, {"segments": [{"seg": segs[0], "rows": {"D-1": dict(_FO_DISAGREE, reason="main 自己判的:沒照做")}},
                                                    {"seg": segs[1], "rows": {"D-3": {"applies": False, "reason": "main 自己判的"}}}]})
    check("①前置:main 重寫表態(沒有 carried_from)、寫自己的第一盲判 rc 0", wr.returncode == 0 and w.returncode == 0,
          f"{wr.stderr[-300:]} {w.stderr[-300:]}")
    c = _sit_run(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", mm, "--branch", "main", "--repo", str(root)], cat)
    out = c.stdout + c.stderr
    check("①check 擋缺仲裁段一 D-1(先前帶 first_branch 的仲裁不配到 main 自己的第一盲判)",
          c.returncode == 1 and "缺仲裁" in out and segs[0] in out.split("缺仲裁", 1)[-1], out[-900:])
    m = _load_lumos_inproc()
    sa = _bjt_seg("a")
    f, mn = "feat/sit", "main"
    lr = _bjt_ledger([_fo_bjl(f, "first", "w1", sa, {"D-1": _fo_bjv("f-first")}),
                      _fo_bjl(mn, "arbiter", "w2", sa, {"D-1": _fo_bjv("main-arb-for-f", first_branch=f)}),
                      _fo_bjl(mn, "first", "w3", sa, {"D-1": _fo_bjv("main-own")})])
    got = m._kt_bj_read(lr, mn, fallback=f)
    check("②main 帶 carried_from 但另有自己的第一盲判:配後備的仲裁不配上來", _fo_reason(got, sa, "D-1", "first") == "main-own"
          and _fo_reason(got, sa, "D-1", "arbiter") is None, str(got)[:400])
    got = m._kt_bj_read(lr, mn)
    check("③沒有後備:帶 first_branch 的仲裁一律不用", _fo_reason(got, sa, "D-1", "first") == "main-own"
          and _fo_reason(got, sa, "D-1", "arbiter") is None, str(got)[:400])
    lr_old = _bjt_ledger([_fo_bjl(mn, "first", "w1", sa, {"D-1": _fo_bjv("main-first")}),
                          _fo_bjl(mn, "arbiter", "w2", sa, {"D-1": _fo_bjv("main-arb")})])
    got = m._kt_bj_read(lr_old, mn)
    check("④舊帳(仲裁沒有 first_branch)、沒有 carried_from:第一盲判與仲裁照舊配在一起",
          _fo_reason(got, sa, "D-1", "first") == "main-first" and _fo_reason(got, sa, "D-1", "arbiter") == "main-arb", str(got)[:400])
    ok = m._kt_bj_event_ok
    judg = lambda fb: {sa: {"file": "app/A.kt", "rows": {"D-1": _fo_bjv("x", first_branch=fb)}}}   # noqa: E731
    check("⑤帳欄 first_branch 只收在仲裁列、值要是非空字串", ok({"role": "arbiter", "blind_judge": judg(f)})
          and not ok({"role": "first", "blind_judge": judg(f)})
          and not ok({"role": "arbiter", "blind_judge": {sa: {"file": "app/A.kt", "rows": {"D-1": dict(_fo_bjv("x"), first_branch="")}}}})
          and not ok({"role": "arbiter", "blind_judge": {sa: {"file": "app/A.kt", "rows": {"D-1": dict(_fo_bjv("x"), first_branch=3)}}}}), "")
    _fo_rm(root, cat.parent, lr, lr_old)
    print("  ✓ t_blind_judge_arbiter_bound_to_first_source")


def t_blind_judge_arbiter_split_write_all_or_nothing():
    """[代碼審 code-代碼審收尾順序-r2修訂 r1 正確性 F1] 一份仲裁結果檔同時有配 main 自己第一盲判的格(段二 D-3)與配 feat/sit 第一盲判的格
    (段一 D-1,帳要拆成兩筆事件),配後備那格的理由帶孤立代理字元(寫不進 UTF-8 帳):①rc 2、帳一筆都沒多(原本配自己的那筆先寫進去、
    撤不掉,訊息卻說盲判沒寫);②拿掉壞字元重跑同一份 → rc 0、多兩筆(配自己的沒 first_branch、配後備的每列帶 first_branch=feat/sit)。
    判準來源:事件儲存「一次追加多筆事件要嘛全寫、要嘛全不寫」(Kurrent appending events 文件、Commanded append_to_stream)與這支寫入
    「擋下:盲判沒寫」的訊息。翻紅釘:仲裁照兩筆各自追加 → ①帳多一筆紅。"""
    print("t_blind_judge_arbiter_split_write_all_or_nothing")
    import json as _j
    cat = _sit_catalog()
    root, _g, segs, _mm, tpl, _t = _fo_bj_merged(cat, (0,), vote0=_FO_DISAGREE)
    wr = _fo_bj_write_main(root, cat, tpl)
    w = _fo_bj_main_write(root, cat, {"segments": [{"seg": segs[1], "rows": {"D-3": {"applies": True, "followed": False,
                                                                                        "reason": "main 自己判的:沒照做"}}}]})
    check("前置:main 表態帶 carried_from、main 對段二寫自己的第一盲判 rc 0", wr.returncode == 0 and w.returncode == 0,
          f"{wr.stderr[-300:]} {w.stderr[-300:]}")
    def arb(bad):
        f = root / "bj-arb.json"
        doc = {"segments": [{"seg": segs[0], "rows": {"D-1": {"applies": True, "followed": True, "reason": "仲裁:照做了" + bad}}},
                            {"seg": segs[1], "rows": {"D-3": {"applies": True, "followed": True, "reason": "仲裁:照做了"}}}]}
        f.write_text(_j.dumps(doc, ensure_ascii=True), encoding="utf-8")   # \ud800 以跳脫寫進檔,讀回是孤立代理字元
        return _sit_run(["code-loop", "blind-judge", str(f), "--arbiter", "--diff", "HEAD~1..HEAD", "--branch", "main",
                         "--repo", str(root)], cat)
    n0 = len(_bj_events(root))
    r = arb("\ud800")
    check("①配後備那格寫不進帳:rc 2、帳一筆都沒多(不留配自己的那半筆)", r.returncode == 2 and len(_bj_events(root)) == n0,
          f"rc={r.returncode} 多了 {len(_bj_events(root)) - n0} 筆 {r.stderr[-400:]}")
    r = arb("")
    new = _bj_events(root)[n0:]
    fbs = sorted(str(_fo_bj_row(e, segs[0]).get("first_branch") or _fo_bj_row(e, segs[1], "D-3").get("first_branch")) for e in new)
    check("②修好重跑:rc 0、多兩筆仲裁(配自己的沒 first_branch、配後備的帶 first_branch=feat/sit)",
          r.returncode == 0 and len(new) == 2 and all(e.get("role") == "arbiter" for e in new) and fbs == ["None", "feat/sit"],
          f"rc={r.returncode} {fbs} {r.stderr[-400:]}")
    _fo_rm(root, cat.parent)
    print("  ✓ t_blind_judge_arbiter_split_write_all_or_nothing")


def t_gov_situation_counts_paired_arbiter():
    """[代碼審 code-代碼審收尾順序-r2修訂 r1 架構對齊 A1] gov --stats 的情境題統計跟推送前核對讀同一支折帳(_kt_bj_fold_paired):
    ①feat/sit 的第一盲判、main 對它寫的仲裁(帶 first_branch=feat/sit)→ 統計把那張仲裁算成那格的仲裁(跨分支統計不分配對來源);
    ②同一格另有 feat/sit 自己的仲裁 → 統計取 feat/sit 自己的(配自己分支的優先,同 _kt_bj_read 在 feat/sit 上讀到的);
    ③形狀不對的仲裁(first_branch 是空字串)整筆不算。判準來源:計劃〈做法〉17 的配對規則;統計是跨分支的,所以配後備的仲裁只補
    那格沒有自己仲裁的空位。翻紅釘:統計照舊用另一支只按角色、照行序折的函式 → ②取到 main 那張紅。"""
    print("t_gov_situation_counts_paired_arbiter")
    import json as _j
    m = _load_lumos_inproc()
    sa = _bjt_seg("a")
    f, mn = "feat/sit", "main"
    rows = lambda ls: [_j.loads(x) for x in ls]   # noqa: E731
    base = [_fo_bjl(f, "first", "w1", sa, {"D-1": _fo_bjv("f-first", applies=True, followed=False)}),
            _fo_bjl(mn, "arbiter", "w2", sa, {"D-1": _fo_bjv("main-arb", applies=True, followed=True, first_branch=f)})]
    _a, first, arb, _s, _w, _v = m._gov_situation_collect(rows(base))
    check("①配後備的仲裁在統計裡算那格的仲裁", first.get((sa, "D-1")) == ("applies", False) and arb.get((sa, "D-1")) == ("applies", True),
          f"{first} {arb}")
    own = _fo_bjl(f, "arbiter", "w3", sa, {"D-1": _fo_bjv("f-arb", applies=False)})
    _a, first, arb, _s, _w, _v = m._gov_situation_collect(rows(base + [own]))
    check("②同格另有 feat/sit 自己的仲裁:統計取自己的", arb.get((sa, "D-1")) == ("na",), str(arb))
    bad = _fo_bjl(mn, "arbiter", "w2", sa, {"D-1": dict(_fo_bjv("bad", applies=True, followed=True), first_branch="")})
    _a, first, arb, _s, _w, _v = m._gov_situation_collect(rows([base[0], bad]))
    check("③first_branch 空字串的仲裁整筆不算", (sa, "D-1") not in arb, str(arb))
    print("  ✓ t_gov_situation_counts_paired_arbiter")


def t_prepush_warns_checkout_mismatch():
    """[代碼審收尾順序 S15] 推 refs/heads 的 ref 本地頂端不等於目前簽出的 HEAD → 推送前掛鉤印簽出與被推版本不同的提醒;推的就是簽出的
    → 不印。判準來源:計劃預期值表 S15 兩列。翻紅釘:不比(改之前)→ ①紅。
    2026-12-27 原本一支真跑掛鉤四趟,在 CI 上超過 180 秒被砍,③④ 搬到 t_prepush_checkout_mismatch_not_branch(判準不變)。"""
    print("t_prepush_warns_checkout_mismatch")
    zero = "0" * 40
    d, g = _fp_repo()
    main_tip = _fo_rev(g)
    g("checkout", "-qb", "f")
    (d / "notes.md").write_text("docs\n"); g("add", "notes.md"); g("commit", "-qm", "docs")
    f = _fo_rev(g)
    rc, out = _fp_hook(d, f"refs/heads/main {main_tip} refs/heads/main {main_tip}\n")
    check("①簽出 f、推 main:印簽出與被推版本不同", "驗的不是被推的版本" in out and main_tip[:8] in out and f[:8] in out, out[-600:])
    rc, out = _fp_hook(d, f"refs/heads/f {f} refs/heads/f {zero}\n")
    check("②簽出 f、推 f:不印", "驗的不是被推的版本" not in out, out[-400:])
    print("  ✓ t_prepush_warns_checkout_mismatch")


def t_prepush_checkout_mismatch_not_branch():
    """[代碼審收尾順序 S15] 簽出的跟被推的不同,但推的是標籤、或在刪除遠端分支 → 不印那句提醒。
    判準來源:計劃預期值表 S15 兩列。翻紅釘:標籤也比 → ③紅;刪除也比 → ④紅;掛鉤沒走到那一段 → ③④的前置紅。
    前置看裁判簽名那句:它緊接在提醒那段後面印,沒有它就分不出「沒印」與「根本沒跑到」。"""
    print("t_prepush_checkout_mismatch_not_branch")
    zero = "0" * 40
    d, g = _fp_repo()
    main_tip = _fo_rev(g)
    g("checkout", "-qb", "f")
    (d / "notes.md").write_text("docs\n"); g("add", "notes.md"); g("commit", "-qm", "docs")
    rc, out = _fp_hook(d, f"refs/tags/v1 {main_tip} refs/tags/v1 {zero}\n")
    check("③前置:掛鉤走過提醒那段", rc == 0 and "驗證器防竄改檢查" in out, out[-400:])
    check("③推標籤:不印", "驗的不是被推的版本" not in out, out[-400:])
    rc, out = _fp_hook(d, f"(delete) {zero} refs/heads/old {main_tip}\n")
    check("④前置:掛鉤走過提醒那段", rc == 0 and "驗證器防竄改檢查" in out, out[-400:])
    check("④刪除遠端分支:不印", "驗的不是被推的版本" not in out, out[-400:])
    print("  ✓ t_prepush_checkout_mismatch_not_branch")


def _fo_rr_branch(near=False):
    """回頭重讀合主線的現場:feat 改了 a.py 第 15 行與 A 的筆記、記好對照紀錄、推過(origin/feat = o1);主線改 a.py
    (near=False 改第 2 行,離第 15 行十行以上;near=True 改第 13 行,在三行內)。→ (根, 起點 m0, o1, 主線改動函式)。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-fo-rr-"))
    root, base = _rfp_repo()
    _rfp_line(root, "src/a.py", 15, "a15 = 150")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "feat")
    _rfp_record(root, f"{base}..HEAD", tmp)
    o1 = _na_head(root)
    _nh_git(root, "update-ref", "refs/remotes/origin/feat", o1)

    def main_edit(r):
        _rfp_line(r, "src/a.py", 13 if near else 2, "a13 = 130" if near else "a2 = 20")
    return root, base, o1, main_edit


def _fo_rr_merge_main(root, edit, fetch=True):
    """主線往前一個提交(edit 改檔),fetch=True 時 origin/main 跟上;feat 把本機 main merge 進來。"""
    _nh_git(root, "checkout", "-q", "main")
    edit(root)
    _nh_commit(root, "main advance")
    if fetch:
        _nh_git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
    _nh_git(root, "checkout", "-q", "feat")
    return _nh_git(root, "merge", "-q", "--no-edit", "main")


def t_reread_merged_main_no_reask():
    """[代碼審收尾順序 S16] 功能分支合了已 fetch 的主線、主線只改了同一支程式裡離分支改動三行以外的地方(不在外層行)→ reread-check
    不要求重新對照分支已對照過的守檔筆記(既有行為守住)。範圍照推送前掛鉤:遠端舊值..頂端、帶推送參數。
    判準來源:計劃預期值表 S16。翻紅釘:v2 指紋改回認頂端 blob → ②紅。"""
    print("t_reread_merged_main_no_reask")
    root, base, o1, edit = _fo_rr_branch(near=False)
    mg = _fo_rr_merge_main(root, edit, fetch=True)
    a = (root / "src" / "a.py").read_text(encoding="utf-8")
    check("①前置:merge 成功、a.py 同時有主線與分支的改動", mg.returncode == 0 and "a2 = 20" in a and "a15 = 150" in a, mg.stderr + a)
    rc, o, ev = _rfp_check(root, f"{o1}..HEAD", *_rfp_push())
    check("②主線改在遠處、已 fetch:不列需要重新對照", rc == 0 and "Systems/A.md" not in o, o[-800:])
    print("  ✓ t_reread_merged_main_no_reask")


def _fo_rr_diag(rc, o):
    return "Systems/A.md" in o


def t_reread_diag_main_ahead_of_tracking():
    """[代碼審收尾順序 S20 診斷 (a)] 合進分支的主線比本機遠端追蹤 ref 新(本機 main 前進、沒 fetch)→ 記下會不會重問(重推與首推兩種範圍)。
    結果寫進卷證 scope10-diagnosis.md;這支是現況紀錄(characterization),不是規格。"""
    print("t_reread_diag_main_ahead_of_tracking")
    root, base, o1, edit = _fo_rr_branch(near=False)
    _fo_rr_merge_main(root, edit, fetch=False)
    rc, o, _ev = _rfp_check(root, f"{o1}..HEAD", *_rfp_push())
    repush = _fo_rr_diag(rc, o)
    rc, o2, _ev = _rfp_check(root, f"{_RFP_ZERO}..HEAD", *_rfp_push())
    first = _fo_rr_diag(rc, o2)
    print(f"    診斷(a):重推(遠端舊值..頂端)重問={repush};首推(全零..頂端)重問={first}")
    check("(a)現況:重推不重問(範圍從遠端舊值算、筆記不在範圍內)、首推重問(分岔點照舊在主線舊頂端)", repush is False and first is True,
          f"repush={repush} first={first}\n{o[-500:]}\n{o2[-500:]}")
    print("  ✓ t_reread_diag_main_ahead_of_tracking")


def t_reread_diag_main_near_change():
    """[代碼審收尾順序 S20 診斷 (b)] 主線改到分支改動前後三行內(已 fetch)→ 記下會不會重問。這支是現況紀錄,不是規格。"""
    print("t_reread_diag_main_near_change")
    root, base, o1, edit = _fo_rr_branch(near=True)
    mg = _fo_rr_merge_main(root, edit, fetch=True)
    rc, o, _ev = _rfp_check(root, f"{o1}..HEAD", *_rfp_push())
    repush = _fo_rr_diag(rc, o)
    print(f"    診斷(b):重推重問={repush}")
    check("(b)現況:主線改到三行內、合主線後重推會重問", mg.returncode == 0 and repush is True, f"{mg.stderr}\n{o[-500:]}")
    print("  ✓ t_reread_diag_main_near_change")


def t_reread_diag_no_merge_base():
    """[代碼審收尾順序 S20 診斷 (c)] 算不出分岔點(本機沒有遠端主線追蹤 ref)退回 v1 → 記下會不會重問。這支是現況紀錄,不是規格。"""
    print("t_reread_diag_no_merge_base")
    root, base, o1, edit = _fo_rr_branch(near=False)
    _fo_rr_merge_main(root, edit, fetch=True)
    _nh_git(root, "update-ref", "-d", "refs/remotes/origin/main")
    rc, o, _ev = _rfp_check(root, f"{o1}..HEAD", *_rfp_push())
    repush = _fo_rr_diag(rc, o)
    rc, o2, _ev = _rfp_check(root, f"{_RFP_ZERO}..HEAD", *_rfp_push())
    first = _fo_rr_diag(rc, o2)
    print(f"    診斷(c):重推重問={repush};首推重問={first}")
    check("(c)現況:算不出分岔點時重推與首推的重問結果", (repush, first) == (False, True), f"repush={repush} first={first}\n{o[-500:]}\n{o2[-500:]}")
    print("  ✓ t_reread_diag_no_merge_base")


def _fo_first_dispatch_item(text, label):
    """派工步驟的第一個子條目:SKILL 是「2. **派審查員**」那一步底下第一個「- 」;06 是〈派審查員〉節底下第一個清單項。"""
    import re as _re
    lines = text.split("\n")
    if label == "SKILL":
        i = next((k for k, ln in enumerate(lines) if _re.match(r"^2\.\s+\*\*派審查員\*\*", ln)), None)
        if i is None:
            return None
        return next((ln.strip() for ln in lines[i + 1:] if _re.match(r"^\s+-\s", ln)), None)
    i = next((k for k, ln in enumerate(lines) if _re.match(r"^##\s+派審查員", ln)), None)
    if i is None:
        return None
    for ln in lines[i + 1:]:
        if ln.startswith("## "):
            return None
        if _re.match(r"^\s*(?:-|\d+\.)\s", ln):
            return ln.strip()
    return None


def t_dispatch_cross_repo_doc_first():
    """[代碼審收尾順序 S17] 兩份手冊的派工步驟第一條是「會談開在別的 repo 時」那條(派工鏡頭算不出範圍時怎麼辦)。
    判準來源:計劃範圍 9 與預期值表 S17。"""
    print("t_dispatch_cross_repo_doc_first")
    _need_src("skills/lumos-code-loop/SKILL.md", "skills/lumos-project-notes/commands/06-代碼審與推送.md")
    src = Path(GRAPHCTL).resolve().parent.parent
    sk = _skill_doc_text(src, "skills/lumos-code-loop/SKILL.md")
    c06 = (src / "skills" / "lumos-project-notes" / "commands" / "06-代碼審與推送.md").read_text(encoding="utf-8")
    for label, txt in (("SKILL", sk), ("06", c06)):
        first = _fo_first_dispatch_item(txt, label)
        check(f"{label} 派工步驟第一條是「會談開在別的 repo 時」", bool(first) and "會談開在別的 repo" in first and "LUMOS-LENS" in first, str(first)[:200])
    print("  ✓ t_dispatch_cross_repo_doc_first")
