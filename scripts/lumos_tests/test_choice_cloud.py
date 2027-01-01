# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_choice_cloud:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821


# ═══ 雲端再查一次改到的判斷有沒有測試守(Projects/選擇點雲端補查_計劃)═══
_CKC_ZERO = "0" * 40


def _ckc_remote(root, branch="main"):
    """替小專案接一個遠端:推上主線、記下預設分支 → 遠端的資料夾。"""
    bare = Path(tempfile.mkdtemp(prefix="gctl-bare-"))
    _ckd_git(bare, "init", "-q", "--bare", "-b", branch)
    _ckd_git(root, "remote", "add", "origin", str(bare))
    _ckd_git(root, "push", "-q", "--no-verify", "origin", f"main:{branch}")
    _ckd_git(root, "fetch", "-q", "origin")
    _ckd_git(root, "symbolic-ref", "refs/remotes/origin/HEAD", f"refs/remotes/origin/{branch}")
    return bare


def _ckc_ci(root, fake, old=_CKC_ZERO, tip="HEAD", ref="refs/heads/feat/sit", **kw):
    """行程內跑 lumos choice-ci → (離開碼, 印出來的字)。"""
    import types
    args = types.SimpleNamespace(cci_repo=str(root), cci_diff=f"{old}..{tip}", cci_push_remote="origin", cci_pushed_ref=ref)
    got, out, err, _f = _cs_run(root, fake, lambda m: m.cmd_choice_ci(args), **kw)
    return got, out + err


def _ckc_killed(root, fake, ref="alphaCase"):
    """替範圍裡第一個要處置的行造一筆「測試殺掉它」的紀錄。"""
    x = _cs_run(root, fake, lambda m: m._choice_compute(Path(root), *_cs_rng(root), None, langs=("csharp",))["lines"][0])[0]
    idn = x["mutant"]["identity"]
    return {"ts": "2026-12-28T00:00:00+08:00", "commit": "", "gate": "choice-kill", "kind": "choice-kill", "hard": False, "nodes": [], "note": "", "file": x["file"], "fp": x["fp"],
            "row": x["mutant"]["row"], "verdict": "killed", "killing_test": ref, "attempt": 1, "clauses": ["Projects/選擇_計劃#S1"], "plans": ["Projects/選擇_計劃"], "reason": "",
            "new_sha": idn["new_sha"], "old_sha": idn.get("old_sha", ""), "tests": [ref], "tests_sha": "", "line": x["line"]}


def _ckc_count(txt):
    """訊息裡「缺紀錄 N 行」的 N → 清單。"""
    return re.findall(r"缺紀錄 (\d+) 行", txt)


def _ckc_prep(c, branch="main"):
    """在複本 c 跑流程那一步開頭的準備(補遠端預設分支是哪一條)。"""
    run = _ckc_step()["run"]
    env = {**{k: v for k, v in _os_mod.environ.items() if not k.startswith("GIT_")}, "DEFAULT_BRANCH": branch, "BEFORE": ""}
    subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", run[:run.index('if [ "$BEFORE" != ')]], cwd=c, env=env, check=True, capture_output=True, timeout=60)


def t_choice_ci_same_verdict():
    """[雲端補查 S1] 同一個提交,推送前與補查判得一樣:有殺掉紀錄都過、拿掉都擋而且行數相同;主線設定排除的資料夾兩邊都不查。判準來源:協調者條件 6。
    翻紅釘:補查不讀帳 → 第一條紅;流程那一步不補預設分支 → 排除那條紅。"""
    s1, h1 = _ckd_src(1, "k")
    fake = _cs_fake_sg({s1: h1})
    root = _ckd_repo({"src/App/A.cs": s1})
    skip = _ckd_repo({"app/src/dbg/A.cs": s1}, config={**_CS_CFG, "choice": {"skip_dirs": [{"dir": "app/src/dbg", "why": "只有除錯版會編進去,正式版沒有這個資料夾"}]}})
    bares, clone = [_ckc_remote(root), _ckc_remote(skip)], Path(tempfile.mkdtemp(prefix="gctl-ckc-"))

    def both(rr, tip="HEAD"):
        got, out = _ckd_push(rr, fake, rng=f"origin/main..{tip}", push=("origin", "refs/heads/feat/sit"), old=_CKC_ZERO)
        rc, cout = _ckc_ci(rr, fake, tip=tip)
        return (1 if got else 0, _ckc_count("\n".join(got))), (rc, _ckc_count(cout)), out + cout
    try:
        _ckp_commit(root, [_ckc_killed(root, fake)])
        a, b, out = both(root)
        check("S1 有殺掉紀錄 → 兩邊都過", a == b == (0, []), f"{a} {b}\n{out}")
        _ckd_put(root, {"docs/.governance-log.jsonl": ""})
        a, b, out = both(root)
        check("S1 拿掉那筆 → 兩邊都擋,都說缺紀錄 1 行", a == b == (1, ["1"]), f"{a} {b}\n{out}")
        _ckd_git(skip, "push", "-q", "--no-verify", "origin", "HEAD:feat/sit")
        subprocess.run(["git", "clone", "-q", "-b", "feat/sit", str(bares[1]), str(clone / "c")], check=True, capture_output=True)
        a = 1 if _ckd_push(skip, fake, rng="origin/main..HEAD", push=("origin", "refs/heads/feat/sit"), old=_CKC_ZERO)[0] else 0
        _ckc_prep(clone / "c")
        rc, out = _ckc_ci(clone / "c", fake)
        check("S1 主線設定排除的資料夾:本機與跑過那一步準備的雲端複本都不查", (a, rc) == (0, 0), f"{a} {rc}\n{out}")
        _ckd_git(bares[1], "branch", "-m", "main", "develop")
        subprocess.run(["git", "clone", "-q", "-b", "feat/sit", str(bares[1]), str(clone / "d")], check=True, capture_output=True)
        _ckd_git(clone / "d", "symbolic-ref", "-d", "refs/remotes/origin/HEAD", ok=False)      # 取出程式的動作不建它
        rc, out = _ckc_ci(clone / "d", fake)
        check("S1 ★對照★ 主線只叫 develop、沒補預設分支是哪一條 → 讀不到主線的排除設定", rc == 1, out)
        _ckc_prep(clone / "d", "develop")
        rc, out = _ckc_ci(clone / "d", fake)
        check("S1 主線只叫 develop、跑過那一步準備 → 讀得到", rc == 0, out)
    finally:
        _ck_cleanup(root, skip, fake, clone, *bares)


def _ckc_trunks():
    """一段歷史:主線先沒有宣告平台(old)、後來有宣告與排除資料夾(new);功能分支 tip 合過 new,gone 再把設定拿掉 → (專案, 暫存根, {名: 提交})。"""
    import json as _j
    s1, _h1 = _ckd_src(1, "k")
    skip = _j.dumps({**_CS_CFG, "choice": {"skip_dirs": [{"dir": "app/src/dbg", "why": "只有除錯版會編進去,正式版沒有這個資料夾"}]}})
    root, v = _ckd_repo({"app/src/dbg/A.cs": s1}), {}
    feat = _ckd_git(root, "rev-parse", "--abbrev-ref", "HEAD")
    _ckd_git(root, "checkout", "-q", "main")
    v["old"] = _ckd_put(root, {".lumos/config.json": "{}"})
    v["new"] = _ckd_put(root, {".lumos/config.json": skip})
    _ckd_git(root, "checkout", "-q", feat)
    _ckd_git(root, "merge", "-q", "--no-verify", "-X", "theirs", "-m", "合主線", "main")
    v["tip"] = _ckd_git(root, "rev-parse", "HEAD")
    v["gone"] = _ckd_put(root, {".lumos/config.json": "{}"})
    return root, Path(tempfile.mkdtemp(prefix="gctl-ckc-")), v


def _ckc_origin(root, top, v, name, default, **refs):
    """在 top 下開一個遠端(預設分支 default),把 refs(分支 = 哪個提交)推上去 → 遠端的資料夾。"""
    bare = top / name
    _ckd_git(top, "init", "-q", "--bare", "-b", default, str(bare))
    _ckd_git(root, "push", "-q", "--no-verify", str(bare), *(f"{v[at]}:refs/heads/{br}" for br, at in refs.items()))
    return bare


def t_choice_ci_default_branch():
    """[雲端補查 S1] 遠端的預設分支之外另有一條落後的 main 或 master 時,本機(有沒有那條本機分支都算)與雲端都讀離這次改動最近的主線那一版。
    判準來源:代碼審第二輪(設定讀到落後的那一條,本機過、雲端紅;平台宣告被拿掉沒擋)。翻紅釘:只看第一個找得到的主線 → 有落後分支那幾條紅。"""
    s1, h1 = _ckd_src(1, "k")
    fake = _cs_fake_sg({s1: h1})
    root, top, v = _ckc_trunks()

    def clone(name, bare, default, cloud, br="sit"):
        c = top / name
        subprocess.run(["git", "clone", "-q", "-b", br if cloud else default, bare.as_uri(), str(c)], check=True, capture_output=True)
        if cloud:
            _ckd_git(c, "symbolic-ref", "-d", "refs/remotes/origin/HEAD", ok=False)      # 取出程式的動作不建它
            _ckc_prep(c, default)
        else:
            _ckd_git(c, "checkout", "-q", br)
        return c
    try:
        for default, stale in (("master", "main"), ("develop", "master"), ("develop", "main"), ("main", "master")):
            tag = f"{default}-{stale}"
            bare = _ckc_origin(root, top, v, f"{tag}.git", default, **{default: "new", stale: "old", "sit": "tip", "gone": "gone"})
            local, cloud = clone(tag + "-l", bare, default, False), clone(tag + "-c", bare, default, True)
            got = [_ckc_ci(local, fake, ref="refs/heads/sit")[0]]
            _ckd_git(local, "branch", "-q", "--track", stale, f"origin/{stale}")
            got += [_ckc_ci(c, fake, ref="refs/heads/sit")[0] for c in (local, cloud)]
            check(f"S1 預設分支 {default}、另有落後的 {stale} → 本機(沒有/有那條分支)與雲端都讀到新的排除設定", got == [0, 0, 0], str(got))
            rc, out = _ckc_ci(clone(tag + "-g", bare, default, True, "gone"), fake, ref="refs/heads/gone")
            check(f"S1 預設分支 {default}、另有落後的 {stale} → 拿掉平台宣告照樣擋", rc == 1 and "主線上還有" in out, out)
    finally:
        _ck_cleanup(root, fake, top)


def t_choice_ci_trunk_layouts():
    """[雲端補查 S1] 補查讀設定的那一版就是這次看的範圍起點,不從這份複本有哪幾條分支、哪幾個遠端猜。判準來源:代碼審第三、四輪兩席的重現。
    翻紅釘:照共用的主線挑法(本機 main、master)讀 → 「本機 main」兩條紅;把每個遠端的主線都算進來 → 「部署遠端」那條紅;流程那一步沒記才補 → 「舊的」那條紅。"""
    s1, h1 = _ckd_src(1, "k")
    fake = _cs_fake_sg({s1: h1})
    root, top, v = _ckc_trunks()

    def ci(c, br):
        return _ckc_ci(c, fake, ref=f"refs/heads/{br}")

    def work(name, br, bare):
        c = top / name
        subprocess.run(["git", "clone", "-q", "-b", br, str(bare), str(c)], check=True, capture_output=True)
        return c
    try:
        bare = _ckc_origin(root, top, v, "good.git", "main", main="new", develop="old", sit="tip", gone="gone")
        c, g = work("sit", "sit", bare), work("gone", "gone", bare)
        rcs = [ci(c, "sit")[0], ci(g, "gone")[0]]
        check("S1 ★對照★ 平常的複本:排除設定讀得到,拿掉平台宣告會擋", rcs == [0, 1], str(rcs))
        _ckd_git(c, "branch", "-q", "-f", "--no-track", "main", v["old"])
        rc, out = ci(c, "sit")
        check("S1 本機 main 落後 → 照樣讀到新的排除設定", rc == 0, out)
        _ckd_git(g, "branch", "-q", "-f", "--no-track", "main", v["gone"])
        rc, out = ci(g, "gone")
        check("S1 本機 main 停在這條分支自己的提交 → 拿掉平台宣告照樣擋", rc == 1 and "主線上還有" in out, out)
        _ckd_git(g, "branch", "-q", "-D", "main")
        deploy = _ckc_origin(root, top, v, "deploy.git", "main", main="gone")
        _ckd_git(g, "remote", "add", "staging", str(deploy))
        _ckd_git(g, "fetch", "-q", "staging")
        rc, out = ci(g, "gone")
        check("S1 分支已經推上部署遠端的 main → 拿掉平台宣告照樣擋", rc == 1 and "主線上還有" in out, out)
        _ckd_git(g, "remote", "set-head", "origin", "develop")
        _ckc_prep(g, "main")
        rc, out = ci(g, "gone")
        check("S1 記著的預設分支是舊的 → 流程那一步照平台給的重設,拿掉平台宣告照樣擋", rc == 1 and "主線上還有" in out, out)
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--no-single-branch", "-b", "gone", bare.as_uri(), str(top / "thin")], check=True, capture_output=True)
        rc, out = ci(top / "thin", "gone")
        check("S1 淺複製、分支又拿掉平台宣告 → 看遠端主線的宣告,照樣擋", rc == 1 and "fetch-depth: 0" in out, out)
    finally:
        _ck_cleanup(root, fake, top)


def t_choice_push_extra_remotes():
    """[雲端補查 S1] 上一次推送只拿掉平台宣告、這一次才改程式:本機讀主線那一版所以擋。別的遠端不影響:分支進了部署遠端的 main、遠端名帶斜線都照樣擋。
    判準來源:代碼審第四輪兩席的重現。翻紅釘:把每個遠端的主線都當主線 → 第二條紅。"""
    s1, h1 = _ckd_src(1, "k")
    fake = _cs_fake_sg({s1: h1})
    root, top, v = _ckc_trunks()

    def push(c, remote):
        got, out = _ckd_push(c, fake, rng=f"{v['gone']}..{v['src']}", push=(remote, "refs/heads/gone"), old=v["gone"])
        return "主線上還有" in "\n".join(got), f"{got}\n{out}"
    try:
        v["src"] = _ckd_put(root, {"src/App/B.cs": s1})
        bare = _ckc_origin(root, top, v, "good.git", "main", main="new", gone="gone", src="src")
        deploy = _ckc_origin(root, top, v, "deploy.git", "main", main="gone")
        for name, remote in (("a", "origin"), ("b", "team/origin")):
            subprocess.run(["git", "clone", "-q", "-o", remote, str(bare), str(top / name)], check=True, capture_output=True)
            _ckd_git(top / name, "checkout", "-q", "-b", "gone", "--track", f"{remote}/gone")
        blocked, out = push(top / "a", "origin")
        check("S1 ★對照★ 只有一個遠端 → 擋", blocked, out)
        _ckd_git(top / "a", "remote", "add", "staging", str(deploy))
        _ckd_git(top / "a", "fetch", "-q", "staging")
        blocked, out = push(top / "a", "origin")
        check("S1 分支已經推上部署遠端的 main → 照樣擋", blocked, out)
        blocked, out = push(top / "b", "team/origin")
        check("S1 遠端名帶斜線 → 照樣擋", blocked, out)
    finally:
        _ck_cleanup(root, fake, top)


# 本機推送前「設定讀哪一版」照 main、master 的名字挑(_mainline_ref),下面標「少擋」的分支布局會讀到較舊的或分支自己的設定。
# 這是已知缺口,沒修:Issues/本機推送前可能讀到較舊的專案設定。那篇修好時把「少擋」改成「擋」。
# 名稱: (正本的預設分支, 正本的分支 {名: 哪一版}, 分叉複本的分支或 None, 本機複本怎麼擺(git 指令), 本機推送前的結果)
_CKC_LAYOUTS = {
    "只有一條 main": ("main", {"main": "new"}, None, [], "擋"),
    "記著的預設分支是舊的": ("main", {"main": "new", "develop": "old"}, None, ["remote set-head origin develop"], "擋"),
    "預設 master、另有落後的 main,本機兩條都有": ("master", {"master": "new", "main": "old"}, None, ["branch main --track origin/main"], "少擋"),
    "預設 develop、另有落後的 main,本機兩條都有": ("develop", {"develop": "new", "main": "old"}, None, ["branch main --track origin/main"], "少擋"),
    "預設 develop、另有落後的 master,本機兩條都有": ("develop", {"develop": "new", "master": "old"}, None, ["branch master --track origin/master"], "少擋"),
    "預設 trunk,本機沒有 main、master": ("trunk", {"trunk": "new"}, None, [], "少擋"),
    "預設 trunk,功能分支叫 master/wip": ("trunk", {"trunk": "new"}, None, ["checkout -q -b master/wip"], "少擋"),
    "本機 main 跟著 trunk、上面有沒推的提交": ("trunk", {"trunk": "new"}, None, ["branch main {gone}", "branch -u origin/trunk main"], "擋"),
    "本機 main 被設成跟著功能分支": ("main", {"main": "new"}, None, ["branch -u origin/gone main"], "少擋"),
    "分支已經進了部署遠端的 main": ("main", {"main": "new"}, {"main": "gone"}, ["remote add staging {other}", "fetch -q staging"], "擋"),
    "本機 main 跟著落後的分叉複本": ("main", {"main": "new"}, {"main": "old"}, ["remote add fork {other}", "fetch -q fork", "branch -u fork/main main"], "少擋"),
    "分叉複本沒有主線、正本另有落後的 main": ("master", {"master": "new", "main": "old"}, {"gone": "gone"},
                                  ["remote add fork {other}", "fetch -q fork", "branch main --track origin/main", "branch -u fork/gone work"], "少擋"),
    "遠端名帶斜線、本機 main 落後又沒跟著誰": ("main", {"main": "new"}, None, ["remote rename origin team/origin", "branch --unset-upstream main", "branch -f main {old}"], "少擋"),
}


def t_choice_ci_covers_local_gap():
    """[雲端補查 S1] 代碼審各輪寫到的每種分支布局:上一次推送拿掉平台宣告、這一次改程式。雲端補查一律擋;本機推送前擋不擋照表。
    判準來源:協調者 2026-12-29 裁定(每一種都要實跑,雲端有一種沒擋就不能公開)。翻紅釘:分支也從給的舊值算起(設定跟著讀到分支自己的)→ 雲端那幾條紅。"""
    s1, h1 = _ckd_src(1, "k")
    fake = _cs_fake_sg({s1: h1})
    root, top, v = _ckc_trunks()
    v["src"] = _ckd_put(root, {"src/App/B.cs": s1})
    try:
        for n, (name, (default, main, other, setup, want)) in enumerate(_CKC_LAYOUTS.items()):
            bare = _ckc_origin(root, top, v, f"{n}.git", default, **main, gone="gone", src="src")
            side = _ckc_origin(root, top, v, f"{n}-side.git", "main", **other) if other else ""
            c, cloud = top / f"{n}-local", top / f"{n}-cloud"
            subprocess.run(["git", "clone", "-q", str(bare), str(c)], check=True, capture_output=True)
            _ckd_git(c, "checkout", "-q", "-b", "work", v["src"])
            for cmd in setup:
                _ckd_git(c, *(x.format(other=side, **v) for x in cmd.split()))
            remote = "team/origin" if "斜線" in name else "origin"
            got, out = _ckd_push(c, fake, rng=f"{v['gone']}..{v['src']}", push=(remote, "refs/heads/gone"), old=v["gone"])
            said = "擋" if "主線上還有" in "\n".join(got) else "少擋" if not got else "別的原因擋"
            check(f"S1 {name}:本機推送前 → {want}", said == want, f"{said} {got}\n{out}")
            subprocess.run(["git", "clone", "-q", "-b", "src", bare.as_uri(), str(cloud)], check=True, capture_output=True)
            _ckd_git(cloud, "symbolic-ref", "-d", "refs/remotes/origin/HEAD", ok=False)      # 取出程式的動作不建它
            _ckc_prep(cloud, default)
            rc, out = _ckc_ci(cloud, fake, old=v["gone"], ref="refs/heads/src")
            check(f"S1 {name}:雲端 → 擋", rc == 1 and "主線上還有" in out, out)
    finally:
        _ck_cleanup(root, fake, top)


def t_choice_ci_covers_local_skip_gap():
    """[雲端補查 S1] 落後的 main 還留著排除資料夾、預設分支 develop 已經拿掉:本機照舊的略過(同一個已知缺口),雲端照新的擋。判準來源同上一支。
    翻紅釘:補查照本機的挑法讀設定 → 「同一份複本裡跑補查」那條紅。"""
    import json as _j
    s1, h1 = _ckd_src(1, "k")
    fake = _cs_fake_sg({s1: h1})
    root, top, v = _ckd_repo({"README.md": "x\n"}), Path(tempfile.mkdtemp(prefix="gctl-ckc-")), {}
    skip = {**_CS_CFG, "choice": {"skip_dirs": [{"dir": "app/src/dbg", "why": "只有除錯版會編進去,正式版沒有這個資料夾"}]}}
    try:
        _ckd_git(root, "checkout", "-q", "main")
        v["old"] = _ckd_put(root, {".lumos/config.json": _j.dumps(skip)})
        v["new"] = _ckd_put(root, {".lumos/config.json": _j.dumps(_CS_CFG)})
        v["src"] = _ckd_put(root, {"app/src/dbg/A.cs": s1})
        bare = _ckc_origin(root, top, v, "skip.git", "develop", develop="new", main="old", src="src")
        c, cloud = top / "local", top / "cloud"
        subprocess.run(["git", "clone", "-q", str(bare), str(c)], check=True, capture_output=True)
        _ckd_git(c, "checkout", "-q", "-b", "work", v["src"])
        _ckd_git(c, "branch", "-q", "main", "--track", "origin/main")
        got, out = _ckd_push(c, fake, rng=f"{v['new']}..{v['src']}", push=("origin", "refs/heads/src"), old=_CKC_ZERO)
        check("S1 舊 main 還排除那個資料夾:本機推送前 → 少擋", got == [] and "略過" in out, f"{got}\n{out}")
        rc, out = _ckc_ci(c, fake, ref="refs/heads/src")
        check("S1 舊 main 還排除那個資料夾:同一份複本裡跑補查 → 擋", rc == 1 and "1 行沒有有效處置" in out, out)
        subprocess.run(["git", "clone", "-q", "-b", "src", bare.as_uri(), str(cloud)], check=True, capture_output=True)
        _ckd_git(cloud, "symbolic-ref", "-d", "refs/remotes/origin/HEAD", ok=False)
        _ckc_prep(cloud, "develop")
        rc, out = _ckc_ci(cloud, fake, ref="refs/heads/src")
        check("S1 舊 main 還排除那個資料夾:雲端 → 擋", rc == 1 and "1 行沒有有效處置" in out, out)
    finally:
        _ck_cleanup(root, fake, top)


def t_choice_ci_covers_behind_branch():
    """[雲端補查 S1] 分支分出去之後,預設分支才改的設定:本機推送前照分岔當時那一版(同一個已知缺口),雲端照預設分支現在那一版擋。
    判準來源:協調者 2026-12-29(報告寫到的每一種布局,本機與雲端各實跑一次);布局出自代碼審第九輪。翻紅釘:雲端只讀分岔點那一版 → 四種的雲端那條都紅。"""
    import json as _j
    s1, h1 = _ckd_src(1, "k")
    head = "// <auto-generated>\n// 這支檔由工具產生,不要手改\n// </auto-generated>\n"
    fake = _cs_fake_sg({s1: h1, head + s1: [_choice_hit(head + s1, "CS-1", "a1 > b1", mv={"A": "a1", "B": "b1"})]})
    why = "只有除錯版會編進去,正式版沒有這個資料夾"
    old = "namespace App;\n\npublic class G\n{\n}\n"

    def sets(*rows):
        return {**_CS_CFG, "source_sets": [{"dir": d, "kind": k, "why": why} for d, k in rows]}
    cases = (("才加上平台宣告", {}, _CS_CFG, "src/App/B.cs", s1, {}, {}),
             ("才收回排除的資料夾", {**_CS_CFG, "choice": {"skip_dirs": [{"dir": "app/src/dbg", "why": why}]}}, _CS_CFG, "app/src/dbg/A.cs", s1, {}, {}),
             ("才把測試資料夾裡的一塊改回正式碼", sets(("app/src/tk", "test")), sets(("app/src/tk", "test"), ("app/src/tk/ship", "main")), "app/src/tk/ship/A.cs", s1, {}, {}),
             ("才拿掉自動產生的檔頭", _CS_CFG, _CS_CFG, "src/App/G.cs", head + s1, {"src/App/G.cs": head + old}, {"src/App/G.cs": old}))
    root, top = _ckd_repo({"README.md": "x\n"}), Path(tempfile.mkdtemp(prefix="gctl-ckc-"))
    try:
        _ckd_git(root, "checkout", "-q", "main")
        base = _ckd_git(root, "rev-parse", "HEAD")
        for i, (what, before, after, path, body, f0, f1) in enumerate(cases):
            v = {}
            _ckd_git(root, "checkout", "-q", "--detach", base)
            v["fork"] = _ckd_put(root, {".lumos/config.json": _j.dumps(before), **f0})
            v["src"] = _ckd_put(root, {path: body})
            _ckd_git(root, "checkout", "-q", "--detach", v["fork"])
            v["now"] = _ckd_put(root, {".lumos/config.json": _j.dumps(after), "n.txt": "x\n", **f1})
            bare = _ckc_origin(root, top, v, f"b{i}.git", "main", main="now", src="src")
            c, cloud = top / f"local{i}", top / f"cloud{i}"
            subprocess.run(["git", "clone", "-q", str(bare), str(c)], check=True, capture_output=True)
            _ckd_git(c, "checkout", "-q", "-b", "work", v["src"])
            got, out = _ckd_push(c, fake, rng=f"{v['fork']}..{v['src']}", push=("origin", "refs/heads/src"), old=_CKC_ZERO)
            check(f"S1 預設分支後來{what}:本機推送前 → 少擋(已知缺口,修好了就改說明)", got == [], f"{got}\n{out}")
            subprocess.run(["git", "clone", "-q", "-b", "src", bare.as_uri(), str(cloud)], check=True, capture_output=True)
            _ckc_prep(cloud, "main")
            rc, out = _ckc_ci(cloud, fake, ref="refs/heads/src")
            check(f"S1 預設分支後來{what}:雲端 → 擋", rc == 1 and ("沒有有效處置" in out or "先把預設分支合進來再推" in out), out)
    finally:
        _ck_cleanup(root, fake, top)


def t_choice_ci_start_is_protected():
    """[雲端補查 S3] 起點與設定只認預設分支那條歷史:主線被強制推送、沒人保護的 master 收過這條分支、標籤,都不會拿還沒進主線的提交當起點。
    判準來源:代碼審第五輪兩席的重現。翻紅釘:推主線直接用舊值 → 強制推送那條紅;預設分支記著時還看 main、master → 「已經進了」那條紅;
    標籤照推送前的算法 → 標籤那條紅;不翻設定檔的舊版本 → 「舊值取不回」那條紅;沒有共同歷史時退回起點自己那一版 → 推 master 那條紅;從空樹算時不讀預設分支的設定 → 分支那條紅。"""
    s1, h1 = _ckd_src(1, "k")
    s2, h2 = _ckd_src(1, "z")
    fake = _cs_fake_sg({s1: h1, s2: h2})
    root, top, v = _ckc_trunks()
    try:
        _ckd_git(root, "checkout", "-q", "--detach", v["new"])
        v["b1"] = _ckd_put(root, {".lumos/config.json": "{}", "src/App/B.cs": s1})
        _ckd_git(root, "checkout", "-q", "--detach", v["new"])
        v["b2"] = _ckd_put(root, {".lumos/config.json": "{}", "src/App/C.cs": s2})
        _ckd_git(root, "checkout", "-q", "--detach", v["gone"])
        v["src"] = _ckd_put(root, {"src/App/B.cs": s1})
        _ckd_git(root, "checkout", "-q", "--detach", v["new"])
        v["dbg"] = _ckd_put(root, {"app/src/dbg/C.cs": s2})
        v["lone"] = _ckd_git(root, "commit-tree", v["gone"] + "^{tree}", "-m", "另起一段歷史")
        _ckd_git(root, "checkout", "-q", "--detach", v["lone"])
        v["lone2"] = _ckd_put(root, {"src/App/B.cs": s1})
        v["page"] = _ckd_git(root, "commit-tree", _ckd_git(root, "hash-object", "-w", "-t", "tree", "/dev/null"), "-m", "網頁分支")
        _ckd_git(root, "checkout", "-q", "--detach", v["page"])
        v["page"] = _ckd_put(root, {"index.html": "<p>說明</p>\n"})

        def cloud(name, default, at, old=_CKC_ZERO, ref="refs/pull/1/merge", keep=(), **refs):
            bare = _ckc_origin(root, top, v, name + ".git", default, **refs)
            c = top / name
            subprocess.run(["git", "clone", "-q", bare.as_uri(), str(c)], check=True, capture_output=True)
            for x in (v[at], *keep):
                _ckd_git(c, "fetch", "-q", str(root), x)
            _ckd_git(c, "checkout", "-q", "--detach", v[at])
            _ckd_git(c, "branch", "-q", "-D", default)
            return _ckc_ci(c, fake, old=old, tip=v[at], ref=ref)
        _ckd_git(root, "config", "uploadpack.allowAnySHA1InWant", "true")
        rc, out = cloud("force", "main", "b2", v["b1"], "refs/heads/main", (v["b1"],), main="b2")
        check("S3 主線被強制推送、舊值取得回 → 從共同祖先看,拿掉平台宣告照樣擋", rc == 1 and "主線上還有" in out and f"--diff {v['new']}..{v['b2']}" in out, out)
        rc, out = cloud("force-gone", "main", "b2", "1" * 40, "refs/heads/main", main="b2")
        check("S3 主線被強制推送、舊值取不回、新的又沒有平台宣告 → 看設定檔的舊版本宣告過,照樣擋", rc == 1 and "不在" in out, out)
        rc, out = cloud("plain", "main", "b2", v["new"], "refs/heads/main", main="b2")
        check("S3 ★對照★ 主線平常往前推 → 從舊值看", rc == 1 and "主線上還有" in out, out)
        rc, out = cloud("master-pr", "develop", "src", develop="new", master="src")
        check("S3 分支已經進了沒人保護的 master → 合併請求照樣查", rc == 1 and "主線上還有" in out, out)
        rc, out = cloud("master-part", "develop", "src", develop="new", master="gone")
        check("S3 分支前半段進了沒人保護的 master → 設定還是讀預設分支的", rc == 1 and "主線上還有" in out, out)
        rc, out = cloud("master-push", "develop", "src", v["gone"], "refs/heads/master", develop="new", master="src")
        check("S3 推的是沒人保護的 master、上一次只拿掉宣告 → 照樣擋", rc == 1 and "主線上還有" in out, out)
        rc, out = cloud("master-lone", "develop", "lone2", v["lone"], "refs/heads/master", develop="new", master="lone2")
        check("S3 推的 master 跟預設分支沒有共同歷史 → 算不出設定讀哪一版,擋", rc == 1 and "沒有共同祖先" in out, out)
        rc, out = cloud("branch-lone", "develop", "lone2", ref="refs/heads/feat/x", develop="new")
        check("S3 分支跟預設分支沒有共同歷史、又沒有宣告 → 照樣擋", rc == 1 and "主線上還有" in out, out)
        rc, out = cloud("branch-page", "develop", "page", ref="refs/heads/gh-pages", develop="new")
        check("S3 ★對照★ 另起歷史、只放網頁的分支 → 不擋", rc == 0, out)
        rc, out = cloud("tag", "main", "dbg", ref="refs/tags/v1", main="new")
        check("S3 標籤指到新提交 → 讀得到主線的排除設定", rc == 0 and "略過" in out, out)
        rc, out = cloud("tag-gone", "main", "src", ref="refs/tags/v1", main="new")
        check("S3 標籤指到拿掉宣告的分支 → 擋", rc == 1 and "主線上還有" in out, out)
    finally:
        _ck_cleanup(root, fake, top)


def t_choice_ci_removed_anywhere():
    """[雲端補查 S3] 幾條主線的設定說法不同時:兩句規則:主線還要求的,分支不准自己拿掉;主線已經正式拿掉的,不該再擋;說不清的擋
    (計劃〈布局窮舉〉)。判準來源:代碼審第六到第八輪兩席的重現(每種都有該擋與不該擋一對);說不清的那幾種照協調者 2026-12-30 的裁定改成擋。
    翻紅釘:只看預設分支那一版 → 該擋的幾條紅;別條主線宣告過就算、不管是不是沿用 → 「不擋」那幾條紅;別條主線沒有就不用 → 「照用」那條紅。"""
    s1, h1 = _ckd_src(1, "k")
    s2, h2 = _ckd_src(1, "z")
    fake = _cs_fake_sg({s1: h1, s2: h2})
    root, top, v = _ckc_trunks()
    _ckd_git(root, "config", "uploadpack.allowAnySHA1InWant", "true")

    def put(name, at, files):
        _ckd_git(root, "checkout", "-q", "--detach", v[at])
        v[name] = _ckd_put(root, files)
    try:
        v["squash"] = _ckd_git(root, "commit-tree", v["new"] + "^{tree}", "-p", v["old"], "-m", "發版:整批併進來")
        put("hot", "squash", {".lumos/config.json": "{}", "src/App/B.cs": s1})
        put("over", "old", {"src/App/B.cs": s1})
        put("quit", "new", {".lumos/config.json": "{}"})
        put("after", "quit", {"src/App/B.cs": s1})

        def join(name, at, other, files):      # at 併回 other(設定照 at),再改檔
            _ckd_git(root, "checkout", "-q", "--detach", v[at])
            _ckd_git(root, "merge", "-q", "--no-verify", "-s", "ours", "-m", "併回", v[other])
            v[name] = _ckd_put(root, files)
        put("fix", "new", {"src/App/Fix.cs": s2})
        join("back", "quit", "fix", {"src/App/B.cs": s1})
        join("back2", "quit", "squash", {"src/App/B.cs": s1})
        _ckd_git(root, "checkout", "-q", "--detach", v["quit"])
        _ckd_git(root, "merge", "-q", "--no-verify", "-s", "ours", "-m", "把 master 合回預設分支", v["squash"])
        _ckd_put(root, {".lumos/config.json": json.dumps(_CS_CFG)})
        v["quitsq"] = _ckd_put(root, {".lumos/config.json": "{}"})
        _ckd_git(root, "checkout", "-q", "--detach", v["back2"])
        _ckd_git(root, "merge", "-q", "--no-verify", "-m", "把預設分支合進來", v["quitsq"])
        v["back2out"] = _ckd_git(root, "rev-parse", "HEAD")
        put("again", "quit", {".lumos/config.json": json.dumps(_CS_CFG)})
        put("again2", "again", {".lumos/config.json": "{}", "src/App/B.cs": s1})
        put("plain", "old", {".lumos/config.json": json.dumps(_CS_CFG)})
        put("plain2", "plain", {"src/App/Fix.cs": s2})
        put("newskip", "plain", {".lumos/config.json": _ckd_git(root, "show", v["new"] + ":.lumos/config.json")})
        join("skipback", "newskip", "plain2", {"app/src/dbg/C.cs": s1})
        wide = json.loads(_ckd_git(root, "show", v["new"] + ":.lumos/config.json"))
        srcset = {**{k: x for k, x in wide.items() if k != "choice"}, "source_sets": [{"dir": "src/App", "kind": "test", "why": "以前這裡放的是測試用的假資料與輔助程式"}]}
        put("typo", "plain", {".lumos/config.json": json.dumps({**wide, "choice": {"skip_dirs": [{"dir": "app/src/dbg", "why": "x"}]}})})
        put("typo2", "typo", {".lumos/config.json": json.dumps(wide)})
        join("typoback", "newskip", "typo2", {"app/src/dbg/C.cs": s1})
        for tag, early in (("x1", "quit"), ("x2", "fix")):      # develop 與 master 互相併過對方的舊頂端 → 共同祖先有兩個
            for name, day in (("quit", 1 if early == "quit" else 2), ("fix", 1 if early == "fix" else 2)):
                v[tag + name] = subprocess.run(["git", "-C", str(root), "commit-tree", v[name] + "^{tree}", "-p", v["new"], "-m", name], check=True, capture_output=True, text=True,
                                               env={**os.environ, "GIT_COMMITTER_DATE": f"2026-01-0{day}T00:00:00Z", "GIT_AUTHOR_DATE": f"2026-01-0{day}T00:00:00Z"}).stdout.strip()
            join(tag + "dev", tag + "quit", tag + "fix", {"readme.txt": "d"})
            join(tag + "mas", tag + "fix", tag + "quit", {"readme.txt": "m"})
            join(tag + "tip", tag + "dev", tag + "mas", {"src/App/B.cs": s1})
        v["sq"] = _ckd_git(root, "commit-tree", v["quit"] + "^{tree}", "-p", v["new"], "-m", "發版:整批併進來")
        put("sq2", "sq", {"src/App/B.cs": s1})
        put("late", "squash", {".lumos/config.json": "{}", "src/App/B.cs": s1})
        put("newset", "plain", {".lumos/config.json": json.dumps(srcset)})
        join("setback", "newset", "plain2", {"src/App/C.cs": s1})
        for tag, was in (("skip", wide), ("set", srcset)):      # 以前放寬、後來兩條主線都收回;發版是整批併進來,master 跟 develop 的共同祖先還是放寬的那一版
            _ckd_git(root, "checkout", "-q", "--detach", v["old"])
            v[tag + "0"] = _ckd_put(root, {".lumos/config.json": json.dumps(was)})
            v[tag + "1"] = _ckd_put(root, {".lumos/config.json": json.dumps(_CS_CFG)})
            v[tag + "2"] = _ckd_git(root, "commit-tree", v[tag + "1"] + "^{tree}", "-p", v[tag + "0"], "-m", "發版:整批併進來")
            put(tag + "3", tag + "2", {"app/src/dbg/C.cs" if tag == "skip" else "src/App/C.cs": s2})

        def cloud(name, default, at, old=_CKC_ZERO, ref="refs/pull/1/merge", **refs):
            bare = _ckc_origin(root, top, v, name + ".git", default, **refs)
            c = top / name
            subprocess.run(["git", "clone", "-q", bare.as_uri(), str(c)], check=True, capture_output=True)
            for x in (v[at], *([old] if old != _CKC_ZERO else [])):
                _ckd_git(c, "fetch", "-q", str(root), x)
            _ckd_git(c, "checkout", "-q", "--detach", v[at])
            _ckd_git(c, "branch", "-q", "-D", default)
            _ckc_prep(c, default)
            return _ckc_ci(c, fake, old=old, tip=v[at], ref=ref)
        rc, out = cloud("hot-pr", "develop", "hot", develop="new", master="squash")
        check("S3 發版分支上的修補拿掉宣告、開合併請求 → 擋", rc == 1 and "主線上還有" in out, out)
        rc, out = cloud("hot-push", "develop", "hot", v["squash"], "refs/heads/master", develop="new", master="hot")
        check("S3 同一個修補直接推 master → 擋", rc == 1 and "主線上還有" in out, out)
        rc, out = cloud("only-master", "develop", "hot", v["squash"], "refs/heads/master", develop="old", master="hot")
        check("S3 宣告只在 master、推 master 時拿掉 → 擋", rc == 1 and "主線上還有" in out, out)
        rc, out = cloud("over", "main", "over", v["new"], "refs/heads/main", main="over")
        check("S3 主線被強制推送、蓋掉加宣告的那個提交 → 擋", rc == 1 and "主線上還有" in out, out)
        rc, out = cloud("after", "develop", "after", develop="quit", master="new")
        check("S3 ★對照★ 預設分支已經收下「拿掉宣告」、發版分支還沒跟上 → 不擋", rc == 0 and "沒有宣告" in out, out)
        rc, out = cloud("back", "develop", "back", develop="quit", master="fix")
        check("S3 ★對照★ 同上,分支又併回沿用舊設定的發版分支 → 不擋", rc == 0 and "沒有宣告" in out, out)
        rc, out = cloud("back-push", "develop", "back", v["quit"], "refs/heads/develop", develop="back", master="fix")
        check("S3 ★對照★ 併回之後直接推預設分支 → 不擋", rc == 0 and "沒有宣告" in out, out)
        rc, out = cloud("back2", "develop", "back2", develop="quit", master="squash")
        check("S3 發版整批併成一個提交的專案,併回之後 → 分不出是不是 master 自己加的,擋,並講合回預設分支這條路", rc == 1 and "把那條主線合回預設分支,那一次宣告要留著" in out, out)
        rc, out = cloud("back2-out", "develop", "back2out", develop="quitsq", master="squash")
        check("S3 ★對照★ 照那條路走完 → 不擋", rc == 0 and "沒有宣告" in out, out)
        rc, out = cloud("again", "develop", "again2", v["again"], "refs/heads/master", develop="quit", master="again2")
        check("S3 預設分支拿掉之後 master 又自己加回來,推 master 時拿掉 → 擋", rc == 1 and "主線上還有" in out, out)
        rc, out = cloud("skipback", "develop", "skipback", develop="newskip", master="plain2")
        check("S3 ★對照★ 預設分支後來加的排除資料夾、發版分支只是沒跟上 → 併回之後照用", rc == 0 and "沒有 C# 正式碼" in out, out)
        rc, out = cloud("typoback", "develop", "typoback", develop="newskip", master="typo2")
        check("S3 ★對照★ 發版分支以前有一版排除設定寫壞、早就修好了 → 照用", rc == 0 and "沒有 C# 正式碼" in out, out)
        for tag in ("x1", "x2"):
            rc, out = cloud(tag, "develop", tag + "tip", develop=tag + "dev", master=tag + "mas")
            check(f"S3 兩條主線互相併過對方、共同祖先有兩個({tag}) → master 特意留著,說不清,擋;跟提交日期無關", rc == 1 and "主線上還有" in out, out)
        rc, out = cloud("sq", "develop", "sq2", v["sq"], "refs/heads/master", develop="quit", master="sq2")
        check("S3 ★對照★ 拿掉宣告已經整批發版到 master,之後直接推 master → 不擋", rc == 0 and "沒有宣告" in out, out)
        rc, out = cloud("sq-pr", "develop", "sq2", develop="quit", master="sq")
        check("S3 ★對照★ 同上,從 master 分出的修補開合併請求 → 不擋", rc == 0 and "沒有宣告" in out, out)
        rc, out = cloud("late", "develop", "late", develop="quit", master="squash")
        check("S3 預設分支已經拿掉、整批發版的 master 還留著,從 master 分出的修補拿掉 → 分不出來,擋", rc == 1 and "把那條主線合回預設分支" in out, out)
        rc, out = cloud("setback", "develop", "setback", develop="newset", master="plain2")
        check("S3 ★對照★ 預設分支後來宣告成測試的資料夾、發版分支只是沒跟上 → 併回之後照用", rc == 0 and "沒有 C# 正式碼" in out, out)
        for tag, what in (("skip", "排除的資料夾"), ("set", "宣告成測試的資料夾")):
            rc, out = cloud(tag, "develop", tag + "3", v[tag + "2"], "refs/heads/master", develop=tag + "1", master=tag + "3")
            check(f"S3 主線都已經收回{what}、推 master → 不照舊的放寬,照查", rc == 1 and "1 行沒有有效處置" in out, out)
    finally:
        _ck_cleanup(root, fake, top)


def t_choice_ci_mains_unreadable():
    """[雲端補查 S3] 對照別條主線時 git 讀不到(失敗、逾時)一律當成沒查成,不當成「沒宣告過」或「大家都同意」。判準來源:代碼審第七輪正確性席。
    翻紅釘:任一處讀不到改成照空的算 → 對應那條紅。"""
    s1, h1 = _ckd_src(1, "k")
    fake = _cs_fake_sg({s1: h1})
    root, top, v = _ckc_trunks()
    import types

    def ci(c, patch):
        def go(m):
            old = {k: getattr(m, k) for k in patch}
            for k, f in patch.items():
                setattr(m, k, f(old[k]))
            try:
                return m.cmd_choice_ci(types.SimpleNamespace(cci_repo=str(c), cci_diff=f"{_CKC_ZERO}..{v['hot']}", cci_push_remote="origin", cci_pushed_ref="refs/pull/1/merge"))
            finally:
                for k, f in old.items():
                    setattr(m, k, f)
        got, out, err, _f = _cs_run(c, fake, go)
        return got, out + err
    try:
        v["m0"] = _ckd_git(root, "commit-tree", v["old"] + "^{tree}", "-p", v["old"], "-m", "發版分支自己的提交")
        _ckd_git(root, "checkout", "-q", "--detach", v["m0"])
        v["hot"] = _ckd_put(root, {"src/App/B.cs": s1})
        bare = _ckc_origin(root, top, v, "o.git", "develop", develop="new", master="m0")
        c = top / "c"
        subprocess.run(["git", "clone", "-q", bare.as_uri(), str(c)], check=True, capture_output=True)
        _ckd_git(c, "fetch", "-q", str(root), v["hot"])
        _ckd_git(c, "checkout", "-q", "--detach", v["hot"])
        rc, out = ci(c, {})
        check("S3 ★對照★ 都讀得到、預設分支後來才加宣告 → 擋的是還沒跟上,直接給合併的指令", rc == 1 and "才加的" in out and "git fetch origin && git merge origin/develop" in out, out)
        broken = (("頂端跟主線的分岔點", lambda a: a[:2] == ("merge-base", v["hot"])), ("主線之間的共同祖先", lambda a: a[:2] == ("merge-base", "--all")),
                  ("誰是誰的祖先", lambda a: a[0] == "rev-list"), ("設定檔的歷史", lambda a: a[0] == "log"))      # 這幾支都走 _choice_ci_git
        for what, hit in broken:  # 一次只讓一處讀不到:兩處都用 merge-base,一起壞的話後面那道會替前面那道擋
            rc, out = ci(c, {"_choice_ci_git": lambda f, hit=hit: lambda rr, *a: None if hit(a) else f(rr, *a)})
            check(f"S3 git 查不到{what} → 擋", rc == 1 and "git 查不到主線之前的版本" in out, out)
        rc, out = ci(c, {"_choice_changed_cached": lambda _f: lambda *_a, **_k: (_ for _ in ()).throw(OSError("讀不到"))})
        check("S3 分不出改到的是不是正式程式 → 擋,不當成沒改到", rc == 1 and "分不出改到的是不是正式程式" in out, out)
        rc, out = ci(c, {"_choice_declared_at": lambda f: lambda rr, ref, deadline=None: (set(), "git-failed", "") if ref == v["m0"] else f(rr, ref, deadline=deadline)})
        check("S3 別條主線那一版的宣告讀不到 → 擋", rc == 1 and "git 讀不到主線那一版的平台設定" in out, out)

        said = {v["m0"]: ({"csharp"}, "ok", ""), v["old"]: ({"csharp"}, "ok", ""), v["new"]: (set(), "bad", "壞掉")}
        rc, out = ci(c, {"_choice_declared_at": lambda f: lambda rr, ref, deadline=None: said.get(ref) or f(rr, ref, deadline=deadline)})
        check("S3 預設分支現在那一版讀不懂 → 擋,講是設定寫壞與怎麼修", rc == 1 and "origin/develop 的設定寫壞了,先修好" in out and "git show origin/develop:.lumos/config.json" in out, out)

        def keep(m):
            m._MAIN_NOW[:] = ["now", "origin/develop"]
            m._ALSO_MAINS[:] = [("origin/master", ["b"], ["mid", "x"])]
            old, m._choice_cfg_state = m._choice_cfg_state, lambda *_a, **_k: "ok"
            try:
                seen = {"now": ["d", "e"], "x": [], "b": [], "mid": ["d"]}
                return [m._also_mains_keep(c, ["d", "e"], lambda at, bad=bad: (seen[at], [bad[1]] if at == bad[0] else []), "某欄")
                        for bad in (("", ""), ("mid", m._CHOICE_SKIP_GIT_FAIL), ("mid", m._SRCSET_DECL_GIT_FAIL), ("mid", "寫壞"), ("now", "寫壞"), ("b", "寫壞"))]
            finally:
                m._choice_cfg_state = old
                m._ALSO_MAINS.clear()
                m._MAIN_NOW.clear()
        got = _cs_run(c, fake, keep)[0]
        check("S3 放寬的設定:別條主線收回過的不用、沒有過的照用;舊版 git 讀不到、或預設分支現在那一版讀不懂就整批不用;舊版只是寫壞的跳過;共同祖先讀不懂當作收回過",
              [x[0] for x in got] == [["e"], [], [], ["d", "e"], [], []], str(got))
        check("S3 整批不用時講原因", ["讀不到內容" in "".join(x[1]) for x in got] == [False, True, True, False, False, False] and "origin/develop 現在的" in "".join(got[4][1]), str(got))
    finally:
        _ck_cleanup(root, fake, top)


def t_choice_ci_whole_branch():
    """[雲端補查 S2] 前一次推送靠單次略過、這次只改文件:推送前放行,補查擋下並列出前一次那行。判準來源:協調者對單次略過的裁定。
    翻紅釘:分支也從給的舊值算 → 補查那條紅。"""
    s1, h1 = _ckd_src(1, "k")
    fake = _cs_fake_sg({s1: h1})
    root = _ckd_repo({"src/App/A.cs": s1})
    bare = _ckc_remote(root)
    try:
        first = _ckd_git(root, "rev-parse", "HEAD")
        _ckd_git(root, "push", "-q", "--no-verify", "origin", "HEAD:feat/sit")
        _ckd_git(root, "fetch", "-q", "origin")
        _ckd_put(root, {"README.md": "改\n"})
        got, out = _ckd_push(root, fake, rng=f"{first}..HEAD", push=("origin", "refs/heads/feat/sit"), old=first)
        check("S2 推送前只看新推的 → 過", got == [], f"{got}\n{out}")
        rc, out = _ckc_ci(root, fake, old=first)
        check("S2 補查看整條分支 → 擋,列出前一次那行", rc == 1 and "src/App/A.cs" in out and _ckc_count(out) == ["1"], out)
        check("S2 訊息用自己的名字、印得出在本機看同一段的指令", "[choice-ci]" in out and "推送前]" not in out
              and f"lumos choice-points --diff {_ckd_git(root, 'rev-parse', 'origin/main')}..{_ckd_git(root, 'rev-parse', 'HEAD')}" in out, out)
    finally:
        _ck_cleanup(root, fake, bare)


def t_choice_ci_range_rules():
    """[雲端補查 S3] 看哪一段:主線看舊值之後;分支與合併請求看整條;認不出主線、舊值不在、淺複製各自擋。判準來源:計劃〈看哪一段〉。
    翻紅釘:合併請求的 ref 當成標籤 → 第三條紅;認不出主線時從空樹算 → 對應那條紅。"""
    s1, h1 = _ckd_src(1, "k")
    s0, h0 = _ckd_src(1, "old")
    fake = _cs_fake_sg({s1: h1, s0: h0})
    root = _ckd_repo({"src/App/A.cs": s1}, base={"src/App/Old.cs": s0})
    bare, tmp = _ckc_remote(root, "trunk"), Path(tempfile.mkdtemp(prefix="gctl-ckc-"))
    _ckd_git(root, "branch", "-m", "main", "trunk")
    try:
        head = _ckd_git(root, "rev-parse", "HEAD")
        rc, out = _ckc_ci(root, fake)
        check("S3 預設分支叫 trunk、分支上 → 擋,只列自己的行", rc == 1 and "A.cs" in out and "Old.cs" not in out, out)
        rc, out = _ckc_ci(root, fake, ref="refs/pull/1/merge")
        check("S3 合併請求的 ref → 看整條分支,不當成標籤", rc == 1 and "A.cs" in out and "Old.cs" not in out, out)
        _ckd_put(root, {"README.md": "改\n"})
        rc, out = _ckc_ci(root, fake, old=head, ref="refs/heads/trunk")
        check("S3 主線上舊的一行沒處置、新推的只改文件 → 過", rc == 0, out)
        rc, out = _ckc_ci(root, fake, old=head)
        check("S3 同樣內容放在分支上 → 擋", rc == 1, out)
        rc, out = _ckc_ci(root, fake, old="1" * 40, ref="refs/heads/trunk")
        check("S3 主線的舊值不在 → 擋,講這一次不會變綠", rc == 1 and "不在" in out and "不會變綠" in out, out)
        check("S3 舊值不在時不印跑不動的指令、也不叫人設完整歷史", "1" * 40 not in out and "fetch-depth" not in out and "提交再推" not in out, out)
        _ckd_git(root, "push", "-q", "--no-verify", "origin", "HEAD:feat/sit")
        _ckd_git(root, "fetch", "-q", "origin")
        rc, out = _ckc_ci(root, fake, ref="refs/tags/v1")
        check("S3 標籤指的提交遠端已經有 → 照推送前的規則,不適用", rc == 0 and "遠端已經有" in out, out)
        _ckd_git(root, "symbolic-ref", "-d", "refs/remotes/origin/HEAD")
        rc, out = _ckc_ci(root, fake)
        check("S3 遠端預設分支沒人補、又沒有 main → 擋,講認不出主線;不列舊檔", rc == 1 and "認不出主線" in out and "Old.cs" not in out, out)
        subprocess.run(["git", "clone", "-q", "--depth", "1", f"file://{root}", str(tmp / "c")], check=True, capture_output=True)
        rc, out = _ckc_ci(tmp / "c", fake)
        check("S3 淺複製 → 擋,講 fetch-depth: 0", rc == 1 and "fetch-depth: 0" in out, out)
    finally:
        _ck_cleanup(root, fake, bare, tmp)


def t_choice_ci_no_skip_no_write():
    """[雲端補查 S4] 流程裡設了單次略過 → 擋;不論結果都不留下任何改動。判準來源:計劃〈指令〉照秘密掃描雲端那道。
    翻紅釘:補查照推送前寫擋下帳 → 第二條紅。"""
    s1, h1 = _ckd_src(1, "k")
    fake = _cs_fake_sg({s1: h1})
    root = _ckd_repo({"src/App/A.cs": s1})
    bare = _ckc_remote(root)
    try:
        def state():
            return sorted((str(p.relative_to(root)), p.stat().st_size) for p in Path(root).rglob("*") if p.is_file() and ".git" not in p.relative_to(root).parts)
        was = state()
        rc, out = _ckc_ci(root, fake)
        check("S4 擋下之後沒有新檔或改動", rc == 1 and state() == was, out)
        _ckd_put(root, {"src/App/A.cs": None})
        was = state()
        rc, out = _ckc_ci(root, fake)
        check("S4 ★對照★ 沒有問題的提交 → 過,也沒有新檔", rc == 0 and state() == was, out)
        rc, out = _ckc_ci(root, fake, env={"LUMOS_SKIP_CHOICE": "1"})
        check("S4 同一個提交加上略過 → 擋,叫人拿掉", rc == 1 and "拿掉" in out and state() == was, out)
    finally:
        _ck_cleanup(root, fake, bare)


def t_choice_ci_needs_tools_only_when_declared():
    """[雲端補查 S5] 沒宣告平台 → 沒有語法樹工具也過;宣告了而工具或規則檔不在 → 擋。判準來源:Q2 的完成條件。
    翻紅釘:工具不在改成只提醒 → 第二條紅。"""
    s1, _h = _ckd_src(1, "k")
    none = Path(tempfile.mkdtemp(prefix="gctl-nosg-"))
    _os_mod.symlink(_ksp_sh.which("git"), none / "git")
    fake = _cs_fake_sg({s1: _h})
    py, cs = _ckd_repo({"src/App/A.cs": s1}, config={"test_profile": "python"}), _ckd_repo({"src/App/A.cs": s1})
    bares = [_ckc_remote(py), _ckc_remote(cs)]
    try:
        rc, out = _ckc_ci(py, none, env={"PATH": str(none)})
        check("S5 只宣告 Python、找不到語法樹工具 → 過", rc == 0, out)
        rc, out = _ckc_ci(cs, none, env={"PATH": str(none)})
        check("S5 宣告 C#、找不到語法樹工具 → 擋,叫人看同一步前面的輸出", rc == 1 and "沒查成·工具" in out and "同一步前面" in out, out)
        rc, out = _ckc_ci(cs, fake, cat=None)
        check("S5 宣告 C#、型錄不在 → 擋", rc == 1 and "沒查成·環境" in out and "同一步前面" in out, out)
    finally:
        _ck_cleanup(py, cs, none, fake, *bares)


def _ckc_kit():
    """假的工具庫:遠端主線兩個版本(規則檔各不同)與一份複本 → (暫存根, 遠端, 複本, [兩個版本的提交])。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-kit-"))
    bare, kit = tmp / "remote.git", tmp / "kit"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(bare)], check=True)
    subprocess.run(["git", "clone", "-q", str(bare), str(kit)], check=True, capture_output=True)
    for k, v in (("user.email", "t@t"), ("user.name", "t"), ("core.hooksPath", "/dev/null")):
        _ckd_git(kit, "config", k, v)
    _ckd_git(kit, "checkout", "-q", "-B", "main")
    one = _ckd_put(kit, {"configs/ast-grep/VERSION": "1.2.3\n", "configs/mark": "v1\n", "skills/x.md": "x\n", "governance/g": "g\n"})
    two = _ckd_put(kit, {"configs/ast-grep/VERSION": "4.5.6\n", "configs/mark": "v2\n"})
    _ckd_git(kit, "push", "-q", "-u", "origin", "main")
    _ckd_git(bare, "config", "uploadpack.allowFilter", "true")
    return tmp, bare, kit, [one, two]


def t_vendored_manifest_records_source():
    """[雲端補查 S6] 安裝紀錄記下遠端主線上找得到、規則檔跟這台相同的提交;記不了記空字串並講原因。判準來源:計劃〈規則檔與工具〉;2026-12-29 審查席實測沒推的提交。
    翻紅釘:直接記目前的提交 → 「只改別的資料夾」那條紅。"""
    import contextlib
    import io
    import json as _j
    m = _load_lumos_inproc()
    tmp, _bare, kit, (_one, two) = _ckc_kit()
    proj = tmp / "p"
    (proj / ".lumos").mkdir(parents=True)
    (proj / ".lumos/config.json").write_text(_j.dumps(_CS_CFG), encoding="utf-8")

    def ask(src):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            m._vendored_manifest_write(proj, src)
        return _j.loads((proj / ".lumos/vendored.json").read_text(encoding="utf-8")), buf.getvalue()
    try:
        d, out = ask(kit)
        check("S6 乾淨的工具庫 → 記目前的提交、不出聲", d["source"] == two and out == "" and "files" in d, f"{d} {out}")
        _ckd_put(kit, {"governance/g": "改\n"})
        d, out = ask(kit)
        check("S6 有沒推的提交、只改別的資料夾 → 記遠端主線上的那個", d["source"] == two and out == "", f"{d} {out}")
        (kit / "configs/mark").write_text("髒\n", encoding="utf-8")
        d, out = ask(kit)
        check("S6 規則檔有沒提交的改動 → 空字串、講雲端會紅", d["source"] == "" and "沒提交" in out and "雲端" in out, f"{d} {out}")
        _ckd_put(kit, {"configs/mark": "v3\n"})
        d, out = ask(kit)
        check("S6 規則檔的改動沒推 → 空字串、講要推上去", d["source"] == "" and "推上" in out, f"{d} {out}")
        (proj / ".lumos/config.json").write_text("{}", encoding="utf-8")
        d, out = ask(kit)
        check("S6 沒宣告平台的專案 → 照記、不唸", d["source"] == "" and out == "", f"{d} {out}")
        (proj / ".lumos/config.json").write_text(_j.dumps(_CS_CFG), encoding="utf-8")
        for rel in ("skills/x.md", "configs/mark"):
            _ckd_git(kit, "reset", "-q", "--hard", "origin/main")
            (kit / rel).write_text("髒\n", encoding="utf-8")
            check(f"S6 {rel} 有沒提交的改動 → 空字串", ask(kit)[0]["source"] == "")
            _ckd_put(kit, {rel: "沒推\n"})
            check(f"S6 {rel} 的改動沒推 → 空字串", ask(kit)[0]["source"] == "")
        plain = tmp / "plain"
        _ksp_sh.copytree(kit, plain, ignore=_ksp_sh.ignore_patterns(".git"))
        d, out = ask(plain)
        check("S6 不是 git 複本 → 空字串、叫人用 git clone", d["source"] == "" and "git clone" in out, f"{d} {out}")
        m._vendored_manifest_write(proj)
        check("S6 沒給工具庫的呼叫 → 不寫這一格", "source" not in _j.loads((proj / ".lumos/vendored.json").read_text(encoding="utf-8")))
    finally:
        _ck_cleanup(tmp)


def _ckc_step():
    """主程式裡健檢要印的那一步 → 拆好的各欄。"""
    return _prg_step_parts(_load_lumos_inproc()._CHOICE_CI_STEP.strip("\n"))


def t_choice_ci_step_runs():
    """[雲端補查 S7] 流程那一步真的跑:只有取出程式與這一步,就取得到記下那一版的規則檔與工具版本;紀錄缺、空、找不到各停在那裡講先做什麼。判準來源:計劃〈規則檔與工具〉〈接線〉。
    翻紅釘:取最新版而不是記的那版 → 第一條紅;拿掉補預設分支那行 → 「自己補」那條紅。"""
    import json as _j
    p = _ckc_step()
    tmp, bare, kit, (one, _two) = _ckc_kit()
    shim, proj_bare = tmp / "bin", tmp / "proj.git"
    shim.mkdir()
    log = tmp / "log"
    for py in ("python", "python3"):      # 沒帶規則檔的那一次(先問這次用不用得到)照 FIRST 回;帶了的印讀到的規則檔與型錄
        (shim / py).write_text(f'#!/bin/sh\ncase "$1" in\n-c) exec "{sys.executable}" "$@";;\n-m) echo "$*" >> "{log}"; exit 0;;\n'
                               '*) if [ -d "$LUMOS_HOME/configs" ]; then echo "判定 規則=$(cat "$LUMOS_HOME/configs/mark") 型錄=$(cat "$LUMOS_HOME/skills/x.md") 參數=$*"; exit 0; fi\n'
                               '   echo "先問 參數=$*"; exit "${FIRST:-1}";;\nesac\n', encoding="utf-8")
        (shim / py).chmod(0o755)
    src = tmp / "src"
    subprocess.run(["git", "init", "-q", "-b", "main", str(src)], check=True)
    for k, v in (("user.email", "t@t"), ("user.name", "t"), ("core.hooksPath", "/dev/null")):
        _ckd_git(src, "config", k, v)
    _ckd_put(src, {"a": "1\n"})
    _ckd_git(src, "checkout", "-q", "-b", "feat/x")
    subprocess.run(["git", "clone", "-q", "--bare", str(src), str(proj_bare)], check=True, capture_output=True)
    url = _load_lumos_inproc()._CHOICE_CI_STEP.split("--no-checkout ")[1].split(" ")[0]
    env = {k: v for k, v in _os_mod.environ.items() if not k.startswith("GIT_")}
    env.update(PATH=f"{shim}:{env['PATH']}", GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0=f"url.{bare.as_uri()}.insteadOf", GIT_CONFIG_VALUE_0=url,
               DEFAULT_BRANCH="main", GITHUB_REF="refs/heads/feat/x")
    n = [0]

    def run(vendored, before="", first="1"):
        n[0] += 1
        tip = _ckd_put(src, {".lumos/vendored.json": vendored})
        _ckd_git(src, "push", "-q", str(proj_bare), "feat/x")
        c = tmp / f"c{n[0]}"
        subprocess.run(["git", "clone", "-q", "-b", "feat/x", proj_bare.as_uri(), str(c)], check=True, capture_output=True)
        _ckd_git(c, "symbolic-ref", "-d", "refs/remotes/origin/HEAD", ok=False)      # 取出程式的動作不建它
        rt = tmp / f"rt{n[0]}"
        rt.mkdir()
        r = subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", p["run"]], cwd=c, capture_output=True, text=True, timeout=120,
                           env={**env, "BEFORE": before, "SHA": tip, "RUNNER_TEMP": str(rt), "FIRST": first}, check=False)
        return r.returncode, r.stdout + r.stderr, c, tip
    try:
        rc, out, c, tip = run(_j.dumps({"files": {}, "source": one}))
        check("S7 記的是舊版 → 取那一版規則檔、裝那一版工具、交出整段參數", rc == 0 and "規則=v1" in out and "型錄=x" in out and "ast-grep-cli==1.2.3" in log.read_text(encoding="utf-8")
              and f"scripts/lumos choice-ci --diff {_CKC_ZERO}..{tip} --push-remote origin --pushed-ref refs/heads/feat/x --repo ." in out, f"{rc}\n{out}")
        check("S7 自己補遠端預設分支是哪一條", _ckd_git(c, "symbolic-ref", "refs/remotes/origin/HEAD", ok=False) == "refs/remotes/origin/main")
        for label, body, word in (("沒有 source", _j.dumps({"files": {}}), "兩次"), ("source 是空的", _j.dumps({"source": ""}), "git clone"),
                                  ("紀錄檔壞掉", "{", "兩次"), ("記的提交不在公開主線", _j.dumps({"source": "1" * 40}), "主線")):
            rc, out, _c, _t = run(body)
            check(f"S7 {label} → 停,訊息含「{word}」,不往下跑判定", rc == 1 and word in out and "判定" not in out, f"{rc}\n{out}")
        _ckd_put(kit, {"configs/mark": "偷渡\n"})
        _ckd_git(kit, "push", "-q", "origin", "HEAD:refs/heads/side")
        rc, out, _c, _t = run(_j.dumps({"source": _ckd_git(kit, "rev-parse", "HEAD")}))
        check("S7 記的提交只在別的分支、不在主線 → 停", rc == 1 and "主線" in out and "判定" not in out, f"{rc}\n{out}")
        was = log.read_text(encoding="utf-8")
        rc, out, _c, _t = run(_j.dumps({"files": {}}), first="0")
        check("S7 先問一次就知道這次用不到規則檔 → 過,不下載、不要求 source", rc == 0 and "先問" in out and "判定" not in out and log.read_text(encoding="utf-8") == was, f"{rc}\n{out}")
        gone = _ckd_put(src, {"b": "2\n"})
        _ckd_git(src, "push", "-q", str(proj_bare), "HEAD:refs/heads/tmp")
        _ckd_git(src, "reset", "-q", "--hard", "HEAD~1")
        _ckd_git(proj_bare, "update-ref", "-d", "refs/heads/tmp")
        _ckd_git(proj_bare, "config", "uploadpack.allowAnySHA1InWant", "true")
        rc, out, c, _t = run(_j.dumps({"source": one}), before=gone)
        check("S7 給的舊值複本裡沒有 → 向遠端取回來", rc == 0 and _ckd_git(c, "cat-file", "-t", gone, ok=False) == "commit", f"{rc}\n{out}")
        check("S7 用 bash;合併請求交的是分支頂端", p.get("shell") == "bash" and p["env"]["SHA"] == "${{ github.event.pull_request.head.sha || github.sha }}", str(p.get("env")))
        cond = re.sub(r"^always\(\) && ", "", p["if"])
        for ev, want in (("push", True), ("pull_request", True), ("schedule", False), ("workflow_dispatch", False)):
            check(f"S7 {ev} 事件 → {'跑' if want else '不跑'}", bool(_prg_expr(cond, {"github.event_name": ev})) is want, cond)
    finally:
        _ck_cleanup(tmp)


def t_choice_ci_slower_machine():
    """[雲端補查 S8] 一支檔超過推送前的單檔時限、沒超過 4 倍 → 推送前說查不了、補查照判;有逐檔放行的照原本的時限重驗、查不了就認。判準來源:計劃〈時限〉。
    翻紅釘:補查用推送前的單檔時限 → 第二條紅;重驗也放大 → 最後一條紅。"""
    import json as _j
    s1, h1 = _ckd_src(1, "k")
    fake = _cs_fake_sg({s1: h1}, slow={s1: 5.0})
    root = _ckd_repo({"src/App/A.cs": s1})
    bare = _ckc_remote(root)
    tight = {"_CHOICE_FILE_SECS": 2.5}
    try:
        got, out = _ckd_push(root, fake, patch=tight)
        check("S8 ★對照★ 推送前 → 單一檔查不了", len(got) == 1 and "沒查成·單一檔" in got[0], f"{got}\n{out}")
        rc, out = _ckc_ci(root, fake, patch={**tight, "_CHOICE_CI_FACTOR": 12})
        check("S8 補查給得比較久 → 照判那支檔", rc == 1 and _ckc_count(out) == ["1"] and "沒查成" not in out, out)
        _ckd_put(root, {".lumos/lint-waivers.json": _j.dumps({"waivers": [_ckd_file_row(root, "src/App/A.cs")]}, ensure_ascii=False)})
        rc, out = _ckc_ci(root, fake, patch={**tight, "_CHOICE_CI_FACTOR": 12})
        check("S8 有逐檔放行、原本的時限內查不了 → 認放行", rc == 0 and "靠逐檔放行過的" in out, out)
        m = _load_lumos_inproc()
        check("S8 倍數就是計劃寫的 4", m._CHOICE_CI_FACTOR == 4 and m._CHOICE_CI_TOTAL == 600.0, f"{m._CHOICE_CI_FACTOR} {m._CHOICE_CI_TOTAL}")
    finally:
        _ck_cleanup(root, fake, bare)


def t_choice_ci_total_budget():
    """[雲端補查 S9] 推送前的合計時限用完的改動,補查在總時限內照樣判完;總時限也用完 → 擋,分支叫人拆合併請求、主線不這樣說。判準來源:計劃〈時限〉。
    翻紅釘:逐檔合計照推送前 → 第二條紅;逐檔那一段不看總截止時間 → 「已過」那條紅。"""
    import time
    srcs = {f"src/App/W{i}.cs": _ckd_src(1, f"w{i}x") for i in range(3)}
    fake = _cs_fake_sg({s: h for s, h in srcs.values()}, slow={s: 2.0 for s, _h in srcs.values()})
    root = _ckd_repo({r: s for r, (s, _h) in srcs.items()})
    bare = _ckc_remote(root)
    # 整批那次給得極短(一定退回逐檔);逐檔合計只夠一支
    tight = {"_CHOICE_BATCH_SHARE": 0.001, "_CHOICE_CI_BATCH": 0.05, "_CHOICE_FILE_SECS": 15.0, "_CHOICE_EACH_TOTAL": 3.0}
    try:
        got, out = _ckd_push(root, fake, patch=tight)
        check("S9 ★對照★ 推送前 → 有檔沒輪到", any("沒輪到" in x for x in got), f"{got}\n{out}")
        rc, out = _ckc_ci(root, fake, patch=tight)
        check("S9 補查 → 三支都判", rc == 1 and _ckc_count(out) == ["3"] and "沒查成" not in out, out)
        real = _load_lumos_inproc()._choice_compute

        def no_pick(*a, **k):      # 挑壞法的合計一開始就用完
            return real(*a, **{**k, "pick_timeout": 0.0})
        got, _o = _ckd_push(root, fake, patch={"_choice_compute": no_pick})
        check("S9 ★對照★ 推送前挑壞法的合計用完 → 有檔沒輪到", any("沒輪到" in x for x in got), str(got))
        rc, out = _ckc_ci(root, fake, patch={"_choice_compute": no_pick})
        check("S9 補查挑壞法只看整次的總時限 → 三支都判", rc == 1 and _ckc_count(out) == ["3"], out)
        got, _o = _ckd_push(root, fake, patch={"_KT_SIT_BUDGET": 0.0})
        check("S9 ★對照★ 推送前列檔與判要不要求的時限用完 → 沒查成", any("沒查成" in x for x in got), str(got))
        rc, out = _ckc_ci(root, fake, patch={"_KT_SIT_BUDGET": 0.0})
        check("S9 補查那一段也算在總時限裡 → 照判", rc == 1 and _ckc_count(out) == ["3"], out)
        rc, out = _ckc_ci(root, fake, patch={**tight, "_CHOICE_CI_TOTAL": 0.0})
        check("S9 總時限用完 → 擋,叫人拆成幾個合併請求", rc == 1 and "拆成幾個合併請求" in out, out)
        one = dict([next(iter((r, s) for r, (s, _h) in srcs.items()))])
        for gap, want in ((-1.0, True), (60.0, False)):
            pool = {"left": float("inf"), "end": time.monotonic() + gap}
            bad = _cs_run(root, fake, lambda m, pool=pool: m._choice_scan(Path(root), one, 30, lang="csharp", each=15.0, pool=pool))[0][2]
            check(f"S9 總截止時間{'已過 → 逐檔那一段不再開始' if want else '還沒到 → 照掃'}", [w.kind == "budget" for w in bad.values()] == ([True] if want else []), str(bad))
        base = _ckd_git(root, "rev-parse", "origin/main")
        rc, out = _ckc_ci(root, fake, old=base, ref="refs/heads/main", patch={**tight, "_CHOICE_CI_TOTAL": 0.0})
        check("S9 總時限用完、推的是主線 → 不說合併請求,叫人在本機查那一段", rc == 1 and "合併請求" not in out and f"lumos choice-points --diff {base}.." in out, out)
    finally:
        _ck_cleanup(root, fake, bare)


def t_choice_ci_wired():
    """[雲端補查 S10] 新專案的流程檔有這一步;Lumos 自己的後盾工作也有;檢查總表在宣告了平台而缺這一步時列出來、沒宣告的不列。判準來源:協調者的裁定(放進新專案範本)。
    翻紅釘:總表不分專案都要求 → 最後一條紅。"""
    import json as _j
    import types
    m = _load_lumos_inproc()
    np = m._new_project_module()
    np = np[0] if isinstance(np, tuple) else np
    for st in ("csharp", "kotlin"):
        t = np.ci_text((st,))
        check(f"S10 {st} 的流程檔有 1 次補查", t.count("scripts/lumos choice-ci ") == 1, t[-800:])
    gates = _ci_job_steps(_prg_ci_text())["gates"]
    check("S10 本專案的後盾工作叫了補查", sum("scripts/lumos choice-ci --diff" in b for b in gates.values()) == 1)

    def miss(declared, wired=True):
        with tempfile.TemporaryDirectory() as d:
            body = "\n".join(np._CI_STEPS.values())
            core = types.SimpleNamespace(ci_texts=lambda r: [(".github/workflows/ci.yml", "ci", body)] if wired else [], choice_declared=lambda r: declared, ci_runs=lambda r: [])
            return np._ci_state(types.SimpleNamespace(core=core, root=Path(d), stacks=(), gate_mode=lambda key: "off"))
    check("S10 宣告了平台、流程檔缺補查 → 總表列出來", miss(True)[0] == "inactive" and "裡面沒有:選擇點補查;" in miss(True)[1], str(miss(True)))
    check("S10 宣告了平台而沒接雲端(缺那一步、整份流程檔都沒有)→ 都講本機可能讀到較舊的設定",
          all("較舊的專案設定" in x and "接雲端" in x for x in (miss(True)[1], miss(True, False)[1])), f"{miss(True)} {miss(True, False)}")
    check("S10 沒宣告平台、也沒有流程檔 → 不多講", miss(False, False) == ("inactive", ""), str(miss(False, False)))
    check("S10 沒宣告平台 → 不提它", "選擇點補查" not in miss(False)[1], str(miss(False)))
    with tempfile.TemporaryDirectory() as d:
        for cfg, want in ((_CS_CFG, True), ({"test_profile": "python"}, False)):
            _prg_write(d, {".lumos/config.json": _j.dumps(cfg)})
            check(f"S10 總表真的去讀專案有沒有宣告平台({cfg['test_profile']})", m._new_project_core().choice_declared(Path(d)) is want)
    t = np.ci_text(("csharp",))
    job, step = int(re.search(r"(?m)^    timeout-minutes: (\d+)", t).group(1)), int(re.search(r"(?m)^        timeout-minutes: (\d+)", t[t.index("選擇點補查"):]).group(1))
    check("S10 整個工作的上限留得下這一步的上限加原本的 30 分鐘", job >= step + 30 and step * 60 > m._CHOICE_CI_TOTAL, f"{job} {step}")
    ver = (Path(GRAPHCTL).resolve().parent.parent / "configs/ast-grep/VERSION").read_text(encoding="utf-8").strip()
    act = (Path(GRAPHCTL).resolve().parent.parent / ".github/actions/test-tools/action.yml").read_text(encoding="utf-8")
    check("S10 語法樹工具的版本只寫在一支檔,線上裝工具讀它", re.fullmatch(r"\d+\.\d+\.\d+", ver) and "configs/ast-grep/VERSION" in act and not re.search(r"ast-grep-cli==\d", act), ver)
    home, step = Path(GRAPHCTL).resolve().parent.parent / ".github/actions/test-tools", _ci_test_tools_steps()[1]["裝釘版本的 ast-grep"]
    pin = r'''"ast-grep-cli==$(tr -d ' \r\n' < "$GITHUB_ACTION_PATH/../../../configs/ast-grep/VERSION")"'''      # 執行的是這裡寫死的,不執行從流程檔抽出來的字
    check("S10 裝工具那一行跟這裡寫的一字不差", step.splitlines()[-1].strip() == f"run: python -m pip install --quiet {pin}", step)
    with tempfile.TemporaryDirectory() as d:      # 雲端試跑把專案放在子資料夾,這一步不是從專案根跑的(2027-01-01 合併後試跑整個裝不起來)
        r = subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", "echo " + pin], cwd=d, env={**os.environ, "GITHUB_ACTION_PATH": str(home)}, capture_output=True, text=True, timeout=60, check=False)
    check("S10 裝工具那一行從別的資料夾跑也讀得到版本", (r.returncode, r.stdout, r.stderr) == (0, f"ast-grep-cli=={ver}\n", ""), f"{r.returncode} {r.stdout} {r.stderr}")


def t_choice_ci_doctor_hint():
    """[雲端補查 S11] 健檢:宣告了平台、有流程檔、沒接 → 印跟範本相同的一步;接了而安裝紀錄沒記版本 → 先講;沒宣告的不印;代碼審沒接的提醒不受影響。判準來源:計劃〈接線〉。
    翻紅釘:改了範本沒改主程式 → 「相同」那條紅。"""
    import json as _j
    import textwrap as _tw
    m = _load_lumos_inproc()
    tail = (Path(GRAPHCTL).resolve().parent.parent / "configs/new-project/ci/tail.yml").read_text(encoding="utf-8")
    step = _tw.dedent(m._CHOICE_CI_STEP.strip("\n")).strip()
    check("S11 新專案範本有補查那一步", "      - name: 選擇點補查" in tail, "configs/new-project/ci/tail.yml 裡沒有「選擇點補查」這一步")
    check("S11 主程式與新專案範本的那一步只差直譯器名(跟另外兩份貼用步驟同一個慣例)", _tw.dedent("".join(tail.partition("      - name: 選擇點補查")[1:])).strip().replace("python ", "python3 ") == step, tail[-900:])
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)

        def ask(cfg, wf, vend=None):
            _prg_write(d, {".lumos/config.json": _j.dumps(cfg), ".github/workflows/ci.yml": wf, ".lumos/vendored.json": _j.dumps(vend or {})})
            return m._choice_ci_doctor_lines(root)
        old, new = "jobs:\n  t:\n    steps:\n      - run: echo\n", "jobs:\n  t:\n    steps:\n" + _tw.indent(step, "      ") + "\n"
        got = ask(_CS_CFG, old)
        check("S11 宣告 C#、沒接 → 印那一步", len(got) == 1 and _tw.dedent("\n".join(got[0].split("\n")[1:])).strip() == step, str(got)[:400])
        got = ask(_CS_CFG, new, {"source": "a" * 40})
        check("S11 接了、記了版本 → 不印", got == [], str(got)[:400])
        check("S11 接了補查、代碼審沒接 → 代碼審那條照印", len(m._codeloop_ci_doctor_lines(root)) == 1)
        for vend, word in (({}, "兩次"), ({"source": ""}, "git 複本")):
            got = ask(_CS_CFG, new, vend)
            check(f"S11 接了、紀錄是 {vend} → 先講", len(got) == 1 and word in got[0] and "- name" not in got[0], str(got)[:400])
        check("S11 沒接的提醒講本機可能讀到較舊的設定", "較舊的專案設定" in "".join(ask(_CS_CFG, old)), str(ask(_CS_CFG, old))[:300])
        check("S11 只宣告 Python → 不印", ask({"test_profile": "python"}, old) == [])
        got = ask(_CS_CFG, "on:\n  workflow_dispatch:\n" + new, {"source": "a" * 40})
        check("S11 接了但只有手動觸發 → 講那一步不會跑", len(got) == 1 and "不會跑" in got[0] and "- name" not in got[0], str(got)[:400])
        check("S11 只在合併請求觸發 → 不唸", ask(_CS_CFG, "on: [pull_request]\n" + new, {"source": "a" * 40}) == [])


def t_choice_skip_says_cloud_truth():
    """[雲端補查 S12] 單次略過的訊息照實講雲端會不會再查:分支有接、主線有接、沒接、沒有流程檔。判準來源:協調者條件 7。
    翻紅釘:不分主線與分支 → 第二條紅。"""
    s1, h1 = _ckd_src(1, "k")
    fake = _cs_fake_sg({s1: h1})
    root = _ckd_repo({"src/App/A.cs": s1})
    bare = _ckc_remote(root)
    try:
        def ask(wf, ref):
            wfp = Path(root) / ".github/workflows/ci.yml"
            wfp.unlink(missing_ok=True)
            if wf is not None:
                wfp.parent.mkdir(parents=True, exist_ok=True)
                wfp.write_text(wf, encoding="utf-8")
            old = _ckd_git(root, "rev-parse", "origin/main")
            got, out = _ckd_push(root, fake, rng=f"{old}..HEAD", push=("origin", ref), old=old if ref.endswith("main") else _CKC_ZERO, env={"LUMOS_SKIP_CHOICE": "1"})
            return out if got == [] else f"沒有略過:{got}"
        on, off = "      - run: python scripts/lumos choice-ci --diff a..b\n", "      - run: echo\n      # python scripts/lumos choice-ci --diff a..b\n"
        out = ask(on, "refs/heads/feat/sit")
        check("S12 推分支、有接 → 雲端看整條分支、沒補會紅、補好就綠", "看整條分支" in out and "沒補會紅" in out and "就會綠" in out, out)
        out = ask(on, "refs/heads/main")
        check("S12 推主線、有接 → 這次紅、下次不再看", "不會再看這幾行" in out and "看整條分支" not in out, out)
        for trig, ref, want in (("on: pull_request\n", "main", False), ("on:\n  workflow_dispatch:\n", "main", False), ("on:\n  workflow_dispatch:\n", "feat/sit", False),
                                ("on: [\n  pull_request\n]\n", "main", False), ("on: [pull_request]\nenv:\n  WHEN: push\n", "main", False), ("on: [  # 兩種\n  push,\n  pull_request ]\n", "main", True),
                                ("on:\n  pull_request:\n    branches: [main]\n", "feat/sit", True), ("on:\n  push:\n", "main", True), ("on: [push, pull_request]\n", "main", True),
                                ("on:\n  - push\n", "main", True), ('"on": push\n', "main", True)):
            out = ask(trig + on, f"refs/heads/{ref}")
            check(f"S12 觸發是 {trig.strip()!r}、推 {ref} → {'雲端會紅' if want else '不說雲端會紅'}", ("會紅" in out) is want and ("不會再查" in out) is (not want), out)
        out = ask(off, "refs/heads/feat/sit")
        check("S12 流程檔沒接(註解掉的不算)→ 不會替你擋、講去哪裡拿那一步", "不會替你擋" in out and "lumos doctor" in out, out)
        out = ask(None, "refs/heads/feat/sit")
        check("S12 沒有流程檔 → 不會替你擋、不叫人看健檢(它不會印)", "不會替你擋" in out and "lumos doctor" not in out, out)
    finally:
        _ck_cleanup(root, fake, bare)


def t_choice_ci_exits_make_sense():
    """[雲端補查 S13] 補查擋下的每一種原因,只給雲端做得到的下一步。判準來源:計劃〈下一步的說法〉。
    翻紅釘:任何一處照抄推送前那句 → 對應那條紅。"""
    import types
    m = _load_lumos_inproc()
    s1, h1 = _ckd_src(1, "k")
    fake, slow = _cs_fake_sg({s1: h1}), _cs_fake_sg({s1: h1}, slow={s1: 3.0})
    none = Path(tempfile.mkdtemp(prefix="gctl-nosg-"))
    _os_mod.symlink(_ksp_sh.which("git"), none / "git")
    root, bare_plan = _ckd_repo({"src/App/A.cs": s1}), _ckd_repo({"src/App/A.cs": s1}, homes=("src/App/Other.cs",))
    no_vault = _ckd_repo({"src/App/A.cs": s1}, plan=False)
    bares = [_ckc_remote(root), _ckc_remote(bare_plan), _ckc_remote(no_vault)]
    banned = ("LUMOS_SKIP_CHOICE=1", "單次略過", "分幾次推", "終端機推", "install.sh", "brew install", "機器閒")

    def boom(*a, **k):
        raise RuntimeError("壞了(測試)")
    cases = {
        "缺紀錄": (root, fake, {}, "缺紀錄 1 行"),
        "無規格": (bare_plan, fake, {}, "無規格 1 行"), "無規格也能逐行放行": (bare_plan, fake, {}, "lumos lint-waive choice:<檔>:<行>"),
        "沒有圖譜目錄": (no_vault, fake, {}, "lumos init"),
        "檔查不了": (root, slow, {"patch": {"_CHOICE_FILE_SECS": 0.2, "_CHOICE_CI_FACTOR": 1}}, "還是這樣就把檔拆小"),
        "兩邊結果不同": (root, fake, {}, "可能是別的版本"),
        "總時限用完": (root, fake, {"patch": {"_CHOICE_CI_TOTAL": 0.0}}, "拆成幾個合併請求"),
        "讀帳逾時": (root, fake, {"patch": {"_choice_push_ledger": lambda *a, **k: (None, ("unverified", "讀帳超過 30 秒"))}}, "重跑這個工作"),
        "工具不在": (root, none, {"env": {"PATH": str(none)}}, "沒查成·工具"),
        "自己出錯": (root, fake, {"patch": {"_choice_push_entries": boom}}, "回報給 Lumos"),
        "型錄表壞": (root, fake, {"cat": "BAD\n"}, "回報給 Lumos"),
        "git 逾時": (root, fake, {"patch": {"_choice_requirement_langs": lambda *a, **k: (_ for _ in ()).throw(m._KtSitUnverifiable("git 逾時(測試)"))}}, "重跑這個工作"),
    }
    try:
        for label, (rr, sg, kw, want) in cases.items():
            rc, out = _ckc_ci(rr, sg, **kw)
            bad = [w for w in banned if w in out]
            check(f"S13 {label} → 擋、講得出原因、沒有只對本機有用的說法", rc == 1 and want in out and not bad, f"rc={rc} {bad}\n{out}")
        r = m._ChoicePushRun(root, "a..b", ("origin", "refs/heads/x"), "ci")
        r.lost_guard("C#", "x", types.SimpleNamespace(subs=["shared"], big=(), unread=()), [])
        check("S13 守的測試在子模組 → 叫人改流程取出程式那一步", "submodules: recursive" in r.probs[0][2] and "git submodule update" not in r.probs[0][2], str(r.probs))
        got, _o = _ckd_push(root, fake)
        check("S13 ★對照★ 推送前那句照舊有單次略過", len(got) == 1 and "LUMOS_SKIP_CHOICE=1" in got[0], str(got))
    finally:
        _ck_cleanup(root, bare_plan, no_vault, fake, slow, none, *bares)


def t_choice_need_per_file():
    """[雲端補查 S14] 同一段範圍裡,一支檔的計劃早於生效日、另一支沒有計劃 → 要求處置;都由舊計劃涵蓋 → 照舊不要求。判準來源:計劃〈要不要求處置,改成看每一支檔〉;2026-12-29 審查席重現。
    翻紅釘:整段一起判 → 第一條紅。"""
    s1, h1 = _ckd_src(1, "k")
    s2, h2 = _ckd_src(1, "z")
    fake = _cs_fake_sg({s1: h1, s2: h2})
    env, day = {"LUMOS_CHOICE_SINCE_CSHARP": "2026-06-01"}, {"created": "2026-01-10", "commit_day": "2026-01-10"}
    roots = {"另一支沒有計劃": (_ckd_repo({"src/App/A.cs": s1, "src/App/B.cs": s2}, homes=("src/App/A.cs",), **day), True),
             "兩支都由舊計劃涵蓋": (_ckd_repo({"src/App/A.cs": s1, "src/App/B.cs": s2}, **day), False),
             "沒有計劃的那支讀不了": (_ckd_repo({"src/App/A.cs": s1, "src/App/B.cs": b"\xff\xfe\x00a"}, homes=("src/App/A.cs",), **day), True)}
    try:
        for label, (root, want) in roots.items():
            (req, whys, _n), out, err, _f = _cs_run(root, fake, lambda m, rr=root: m._choice_requirement_langs(Path(rr), *_cs_rng(rr)), env=env, today="2026-12-29")
            check(f"S14 {label} → {'要求' if want else '不要求'}", ("csharp" in req) is want, f"{req} {whys}\n{out}{err}")
        for label, homes, want in (("由舊計劃涵蓋", ("src/App/A.CS",), 0), ("沒有計劃", ("src/App/B.cs",), 1)):
            root = _ckd_repo({"src/App/A.CS": s1, "src/App/B.cs": s2} if want else {"src/App/A.CS": s1}, homes=homes, **day)
            roots[f"怪檔名{label}"] = (root, want)
            got, out = _ckd_push(root, fake, env=env, today="2026-12-29")
            check(f"S14 副檔名大小寫不慣用的檔{label} → {'擋' if want else '不要求'}", bool(got) == bool(want), f"{got}\n{out}")
    finally:
        _ck_cleanup(fake, *(r for r, _w in roots.values()))


def t_choice_ci_command_line():
    """[雲端補查 S5] 從命令列真的跑一次:沒宣告平台 → 0;宣告了而規則檔不在 → 1;參數不對 → 2;沒給必填參數 → 2。判準來源:計劃〈指令〉的離開碼。
    翻紅釘:分派那行改成直接回 0 → 後三條紅。"""
    s1, _h = _ckd_src(1, "k")
    py, cs = _ckd_repo({"src/App/A.cs": s1}, config={"test_profile": "python"}), _ckd_repo({"src/App/A.cs": s1})
    bares, empty = [_ckc_remote(py), _ckc_remote(cs)], Path(tempfile.mkdtemp(prefix="gctl-nokit-"))
    env = {**{k: v for k, v in _os_mod.environ.items() if not k.startswith(("LUMOS_", "GIT_"))}, "LUMOS_HOME": str(empty)}
    prog = empty / "scripts" / "lumos"      # 照專案裡的樣子放一份:旁邊沒有規則檔,不會用到工具庫自己那份
    prog.parent.mkdir()
    _ksp_sh.copy2(GRAPHCTL, prog)

    def cli(root, *args):
        r = subprocess.run([sys.executable, str(prog), "choice-ci", *args, "--repo", str(root)], capture_output=True, text=True, cwd=root, env=env, check=False, timeout=120)
        return r.returncode, r.stdout + r.stderr
    rest = ("--push-remote", "origin", "--pushed-ref", "refs/heads/feat/sit")
    try:
        rc, out = cli(py, "--diff", f"{_CKC_ZERO}..HEAD", *rest)
        check("S5 命令列:沒宣告平台、沒有規則檔 → 0", rc == 0 and "✓" in out, f"{rc}\n{out}")
        rc, out = cli(cs, "--diff", f"{_CKC_ZERO}..HEAD", *rest)
        check("S5 命令列:宣告 C#、改到 C#、沒有規則檔 → 1", rc == 1 and "沒查成" in out, f"{rc}\n{out}")
        rc, out = cli(cs, "--diff", "HEAD", *rest)
        check("S5 命令列:範圍寫錯 → 2", rc == 2 and "A..B" in out, f"{rc}\n{out}")
        rc, out = cli(cs, "--diff", f"{_CKC_ZERO}..HEAD")
        check("S5 命令列:少給遠端與被推的 ref → 2", rc == 2 and "--pushed-ref" in out, f"{rc}\n{out}")
    finally:
        _ck_cleanup(py, cs, empty, *bares)


def t_choice_ci_install_and_doctor_wired():
    """[雲端補查 S6、S11] 安裝流程真的把工具庫的版本寫進紀錄;健檢真的印出要接的那一步。判準來源:計劃〈規則檔與工具〉〈接線〉。
    翻紅釘:安裝沒把工具庫傳進去、或健檢沒叫那支 → 各自那條紅。"""
    import json as _j
    m = _load_lumos_inproc()
    tmp, _bare, kit, _vs = _ckc_kit()
    head = _ckd_put(kit, {"scripts/install-graph-toolchain.sh": "#!/bin/sh\n", "scripts/templates/graph-discipline.md": "紀律:{{KG}}\n", "scripts/hooks/README": "x\n"})
    _ckd_git(kit, "push", "-q", "origin", "main")
    root = tmp / "consumer"
    _prg_write(root, {".lumos/config.json": _j.dumps(_CS_CFG), ".github/workflows/ci.yml": "on: push\njobs:\n  t:\n    steps:\n      - run: echo\n",
                      "docs/consumer-knowledge/Home.md": "---\ntype: moc\n---\n# 首頁\n"})
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
    saved = {k: _os_mod.environ.get(k) for k in ("LUMOS_HOME", "HOME")}
    try:
        (tmp / "home").mkdir()
        _os_mod.environ.update(LUMOS_HOME=str(kit), HOME=str(tmp / "home"))
        m._vendor_toolchain(kit, root, "consumer", no_pull=True)
        got = _j.loads((root / ".lumos/vendored.json").read_text(encoding="utf-8")).get("source")
        check("S6 安裝流程寫進工具庫目前的版本", got == head, f"{got} {head}")
        r = run(root / "docs/consumer-knowledge", "doctor")
        check("S11 健檢印出要接的那一步", "scripts/lumos choice-ci --diff" in r.stdout, r.stdout[-1500:])
    finally:
        for k, v in saved.items():
            if v is None:
                _os_mod.environ.pop(k, None)
            else:
                _os_mod.environ[k] = v
        _ck_cleanup(tmp)


def t_choice_ci_time_shares():
    """[雲端補查 S8、S9] 時限怎麼分:整批封頂 60 秒、每個語言各拿滿一份、對照樣本 4 倍、放行過的檔重驗也看總時限。判準來源:計劃〈時限〉。
    翻紅釘:拿掉封頂、第二個語言只拿剩的、樣本不放大、重驗另起合計 → 各自那條紅。"""
    import time
    s1, h1 = _ckd_src(1, "k")
    fake = _cs_fake_sg({s1: h1})
    root = _ckd_repo({"src/App/A.cs": s1})
    bare = _ckc_remote(root)
    roots = []
    m = _load_lumos_inproc()
    seen, real_compute, real_sample = {}, m._choice_compute, m._choice_sample_check

    def compute(*a, **k):
        seen["batch"] = k["scan_timeout"] * m._CHOICE_BATCH_SHARE
        return real_compute(*a, **k)

    def sample(rr, lang, secs=None):
        seen["sample"] = secs
        return real_sample(rr, lang, secs)
    try:
        rc, out = _ckc_ci(root, fake, patch={"_choice_compute": compute, "_choice_sample_check": sample})
        check("S8 對照樣本給 4 倍", rc == 1 and seen["sample"] == 40.0, f"{seen}\n{out}")
        check("S9 整批掃描封頂 60 秒", seen["batch"] == 60.0, str(seen))
        share = m._choice_scan_share
        now = 1000.0      # 寫死整數:拿真的開機秒數加減會有小數誤差(503.472… 加 30 再減回來不是剛好 30),時紅時綠
        check("S9 補查:第二個語言也拿滿自己的上限", share(1, 120.0, now - 80.0, now + 400.0, now) == 120.0)
        check("S9 補查:不超過整次剩下的", share(1, 120.0, now - 80.0, now + 30.0, now) == 30.0)
        check("S9 推送前:後掃的語言照舊拿剩下的", (share(0, 30.0, now + 30.0, None, now), share(1, 30.0, now + 12.0, None, now), share(1, 30.0, now - 5.0, None, now)) == (30.0, 12.0, 1.0))
        ks = _choice_wrap("        val k1 = a1 > b1\n")
        two = _cs_repo({_CHOICE_MAIN: ks, _CS_MAIN: s1}, config=_CS_BOTH, homes=(_CHOICE_MAIN, _CS_MAIN))
        roots += [two, _ckc_remote(two)]
        lefts, real_scan = [], m._choice_scan

        def scan(rr, texts, left, **k):
            lefts.append((k["lang"], left))
            time.sleep(0.3)      # 前一個語言用掉一點時間
            return real_scan(rr, texts, left, **k)
        _ckc_ci(two, fake, patch={"_choice_scan": scan})
        check("S9 補查真的掃兩個語言時,第二個拿到的跟第一個一樣多", [x for x, _s in lefts[-2:]] == ["kotlin", "csharp"] and lefts[-2][1] == lefts[-1][1], str(lefts))
        r = m._ChoicePushRun(root, "a..b", ("origin", "refs/heads/x"), "ci")
        r.end, r.waived_file = time.monotonic() - 1, lambda _r: {"origin": "human"}
        r.compute = lambda *a, **k: None      # 還去算就是沒看總時限
        r.recheck(["src/App/A.cs"])
        check("S9 總時限用完 → 放行過的檔不再重驗", [w[3] for w in r.waive_rows] == [False], str(r.waive_rows))
    finally:
        _ck_cleanup(root, fake, bare, *roots)
