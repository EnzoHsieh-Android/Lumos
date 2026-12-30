# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_secret_scan_merge:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# 秘密掃描看合併時手寫的內容(Projects/Lumos自己打開秘密掃描_計劃 範圍 5;家 Systems/secret-scan)。假權杖一律執行當下才組。


def _ssm_repo(cfg="block"):
    """main 上有 conf.txt、gone.txt、a.bin、run.sh,已推上去;side 與 feat 各改一筆、都推上去 → 停在 feat 的專案。接下來的合併就是這次唯一要推的。"""
    root = _ss_repo(cfg, branch=None)
    _ss_commit(root, {"conf.txt": "a = 1\n", "gone.txt": "g\n" * 9, "a.bin": b"\0one", "run.sh": "echo\n"}, "start")
    _nh_git(root, "push", "-q", "origin", "main")
    for name, n in (("side", 2), ("feat", 3)):
        _nh_git(root, "checkout", "-q", "-b", name, "main")
        _ss_commit(root, {f"{name}.txt": f"{name}\n", "conf.txt": f"a = {n}\n", "a.bin": b"\0" + name.encode()}, name)
        _nh_git(root, "push", "-q", "origin", name)
    return root


def _ssm_merge(root, hand, others=("side",), act=None):
    """合併 others、解衝突時把 hand({路徑: 內容}) 寫進去、再做 act(root) → 合併提交的編號。"""
    _nh_git(root, "merge", "-q", "--no-commit", "--no-ff", "--allow-unrelated-histories", *others)
    for rel, body in {"conf.txt": "a = 4\n", "a.bin": b"\0side", **hand}.items():
        (Path(root) / rel).parent.mkdir(parents=True, exist_ok=True)
        (Path(root) / rel).write_bytes(body if isinstance(body, bytes) else body.encode())
    if act:
        act(Path(root))
    _nh_git(root, "add", "-A")
    _nh_git(root, "commit", "-qm", "merge", "--no-verify")
    return _ss_sha(root)


def _ssm_json(root, **kw):
    """--json 跑一次 → (離開碼, 整份結果, [(檔名, 起行, 規則, 提交前 8 碼)])。"""
    rc, out = _ss_run(root, "--diff", "origin/main..HEAD", "--json", **kw)
    d = _ss_json_obj(out)
    return rc, d, [(h["file"], h["line"], h["rule"], h["commit"]) for h in d.get("hits", [])]


def t_secret_scan_merge_content():
    """[S14][S37] 假金鑰只在合併時手寫的內容裡:解衝突、合併時新加的檔、跨行私鑰、壓縮檔裡、7 MiB 的檔、含 NUL 的檔、開頭像 PDF 的檔、符號連結、三個來源的合併
    → 每一種都擋,檔名、行號、合併提交都對。範圍裡只有那一筆合併。真工具。
    應抓到的錯:工具的提交模式不看合併提交,解衝突時貼進去的金鑰照樣上遠端;行號因為多包一層而偏掉。"""
    import gzip
    if not _ss_real():
        raise _SrcOnly(_SS_NO_REAL)
    root, tok = _ssm_repo(), [_ss_tok() for _ in range(7)]
    pem = _ss_pem(20)
    m = _ssm_merge(root, {"conf.txt": f"a = 4\nk = \"{tok[0]}\"\n", "new/file.txt": f"x\ny\nk = \"{tok[1]}\"\n", "key.pem": "# note\n" + pem,
                          "pack.dat": gzip.compress(f"one\nk = \"{tok[2]}\"\n".encode()), "big.log": "line\n" * 1_400_000 + f"k = \"{tok[3]}\"\n",
                          "nul.dat": b"\0\0\nk = \"" + tok[4].encode() + b"\"\n", "doc": "%PDF-1.7\na\n" + pem.replace("\n", "A\n", 2)},
                   act=lambda r: (r / "link").symlink_to(tok[5]))
    rc, d, hits = _ssm_json(root, real=True)
    got = {(f, n, r) for f, n, r, _c in hits}
    want = {("conf.txt", 2, "github-pat"), ("new/file.txt", 3, "github-pat"), ("key.pem", 2, "private-key"), ("pack.dat!pack.dat", 2, "github-pat"),
            ("big.log", 1_400_001, "github-pat"), ("nul.dat", 2, "github-pat"), ("doc", 3, "private-key"), ("link", 1, "github-pat")}
    check("S14 手寫的八種都報、檔名與行號都對、沒有多報", got == want, f"少 {want - got} 多 {got - want}")
    check("S14 都指到那筆合併提交", all(c == m[:8] for _f, _n, _r, c in hits), str(hits)[:400])
    rc, out = _ss_run(root, *_ss_push(root), real=True)
    check("S14 推送前擋下、不印本體、每一筆都有指紋", rc == 1 and not any(t in out for t in tok) and len(_ss_fps(out)) == 8, f"{rc} {out[-900:]}")
    root = _ssm_repo()
    _nh_git(root, "checkout", "-q", "-b", "third", "main")
    _ss_commit(root, {"third.txt": "3\n", "conf.txt": "a = 3\n", "a.bin": b"\0feat"}, "third")
    _nh_git(root, "push", "-q", "origin", "third")
    _nh_git(root, "checkout", "-q", "feat")
    tree = _nh_git(root, "rev-parse", "HEAD^{tree}").stdout.strip()
    parents = [x for b in ("feat", "side", "third") for x in ("-p", _nh_git(root, "rev-parse", b).stdout.strip())]
    _ss_commit(root, {"side.txt": "side\n", "third.txt": "3\n", "hand.txt": f'k = "{tok[6]}"\n'}, "tmp")
    tree2 = _nh_git(root, "rev-parse", "HEAD^{tree}").stdout.strip()
    octo = _nh_git(root, "commit-tree", tree2, *parents, "-m", "octopus").stdout.strip()
    _nh_git(root, "reset", "-q", "--hard", octo)
    rc, d, hits = _ssm_json(root, real=True)
    check("S14 三個來源的合併 → 報那一筆、指到那筆合併", tree != tree2 and [(f, n, r) for f, n, r, _c in hits] == [("hand.txt", 1, "github-pat")]
          and hits[0][3] == octo[:8], f"{rc} {hits} {str(d)[:300]}")
    helper = _ss_helper()
    _ss_plan(helper, scanned=0)
    _ss_run(root, *_ss_push(root), helper=helper)
    files = [c["replaced"] for c in _ss_calls(helper, "second")]
    check("S14 三個來源 → 只看手寫的與有衝突的,另外兩邊早就推過的檔不重看", files == [[["conf.txt", "hand.txt"]]], str(files))


def t_secret_scan_merge_twins():
    """[S14] 兩筆合併的來源與內容完全相同(只有提交說明不同)→ 各自有一筆替身,工具看的筆數不會少。應抓到的錯:替身撞成同一筆,筆數對不上,推送被當成沒掃完。"""
    root, helper = _ssm_repo(), _ss_helper()
    _ssm_merge(root, {"hand.txt": "h\n"})
    tree = _nh_git(root, "rev-parse", "HEAD^{tree}").stdout.strip()
    a, b = (_nh_git(root, "rev-parse", f"HEAD^{i}").stdout.strip() for i in (1, 2))
    two = [_nh_git(root, "commit-tree", tree, "-p", a, "-p", b, "-m", x).stdout.strip() for x in ("one", "two")]
    top = _nh_git(root, "commit-tree", tree, "-p", two[0], "-p", two[1], "-m", "top").stdout.strip()
    _nh_git(root, "reset", "-q", "--hard", top)
    _ss_plan(helper, scanned=0)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    calls = _ss_calls(helper, "second")
    check("S14 兩筆一樣的合併 → 兩筆替身、乾淨", rc == 0 and len(calls) == 1 and len(calls[0]["commits"]) == 3 and len(set(calls[0]["commits"])) == 3,
          f"{rc} {calls and calls[0]['commits']} {out[-300:]}")


def t_secret_scan_merge_shapes():
    """[S15] 合併沒有手寫內容(乾淨合併、二進位衝突取一邊、改名、改權限、刪除、沒有共同祖先)→ 不擋、說乾淨。真工具。
    git 太舊、缺物件 → 判沒掃、講怎麼處理,照做之後就過。應抓到的錯:把對方分支已經在遠端的內容當成手寫的;重做不了就當沒事。"""
    helper = _ss_helper()
    if _ss_real():
        for what, act in (("取一邊", None), ("改名", lambda r: (r / "gone.txt").rename(r / "moved.txt")), ("改權限", lambda r: (r / "run.sh").chmod(0o755)),
                          ("刪除", lambda r: (r / "gone.txt").unlink())):
            root = _ssm_repo()
            _ssm_merge(root, {"conf.txt": "a = 2\n"}, act=act)
            rc, out = _ss_run(root, *_ss_push(root), real=True)
            check(f"S15 合併時{what} → 0、乾淨", rc == 0 and "秘密掃描:乾淨" in out, f"{rc} {out[-400:]}")
        root = _ssm_repo()
        _nh_git(root, "checkout", "-q", "--orphan", "alone")
        _nh_git(root, "rm", "-rfq", ".")
        _ss_commit(root, {"alone.txt": "z\n"}, "alone")
        _nh_git(root, "checkout", "-q", "feat")
        done = _nh_git(root, "merge", "-q", "--allow-unrelated-histories", "-m", "m", "alone").returncode
        rc, out = _ss_run(root, *_ss_push(root), real=True)
        check("S15 沒有共同祖先的乾淨合併 → 0、乾淨", done == 0 and rc == 0 and "秘密掃描:乾淨" in out, f"{done} {rc} {out[-400:]}")
    root, m = _ssm_repo(), _load_lumos_module()
    _ssm_merge(root, {})
    real = m._SsBox.git
    m._SsBox.git = lambda self, args, data=b"": (129, b"") if args[0] == "merge-tree" else real(self, args, data)
    _ss_plan(helper, scanned=0)
    rc, out = _ss_inproc(m, root, helper=helper, diff_range=_ss_push(root)[1], push_remote="origin", pushed_ref="refs/heads/feat")
    check("S15 git 不認得重做合併的指令 → 1、講要 2.38 以上、是新增的檢查", rc == 1 and "2.38" in out and "新增的檢查" in out and "乾淨" not in out, f"{rc} {out[-400:]}")
    src = _ssm_repo()
    bare = _nh_git(src, "remote", "get-url", "origin").stdout.strip()
    _nh_git(bare, "config", "uploadpack.allowFilter", "true")
    part = Path(tempfile.mkdtemp(prefix="gctl-ssm-part-")) / "p"
    _nh_git(src, "clone", "-q", "--filter=blob:none", "--branch", "feat", f"file://{bare}", str(part))
    m2 = _nh_git(part, "commit-tree", "HEAD^{tree}", "-p", "origin/feat", "-p", "origin/side", "-m", "m").stdout.strip()      # 不經過 git merge:那會把缺的先抓下來
    _nh_git(part, "reset", "-q", "--soft", m2)
    for n in (1, 2):
        _ss_plan(helper, scanned=0)
        rc, out = _ss_run(part, *_ss_push(part), helper=helper)
        if n == 1:
            gone = _nh_git(part, "rev-list", "--objects", "--missing=print", "HEAD").stdout.count("\n?")
            check("S15 擋下之後缺的內容仍然缺:沒有偷偷補抓", gone > 0, gone)
            check("S15 只抓部分物件的倉庫 → 沒掃、講先把物件抓齊的指令", rc == 1 and len(m2) == 40 and "沒掃" in out and "沒查成:[缺物件]" in out
                  and out.count("fetch --refetch --no-filter") == out.count("fetch --refetch --no-filter origin\n") == 1 and "只有你信任這個專案才執行" in out, f"{rc} {out[-900:]}")
            got = _nh_git(part, "fetch", "-q", "--refetch", "--no-filter", "origin")
        else:
            check("S15 照那一句做完 → 掃得完、乾淨", got.returncode == 0 and rc == 0 and "秘密掃描:乾淨" in out, f"{got.stderr} {rc} {out[-500:]}")
    import types
    guard = types.SimpleNamespace(**{k: type(k, (Exception,), {}) for k in ("GitTooOld", "MissingObjects", "OutOfTime", "BoxWriteFailed")})

    def redo_gone(*_a):
        raise guard.MissingObjects("a" * 40)
    guard.redo_merges = redo_gone
    for partial, want in ((True, "只抓了部分物件"), (False, "可能損壞")):      # 時間已經用完也要去問那一次;完整複製缺物件不說成部分複製
        asked, was = [], m._lens_git
        m._lens_git = lambda *a, **k: asked.append(a[1:])
        try:
            m._ss_redo(guard, types.SimpleNamespace(partial=partial, git=None, tmp="x"), [1], {}, 0.0, src)
            why = "沒有丟例外"
        except m._SsNotScanned as e:
            why = e.why
        finally:
            m._lens_git = was
        check(f"S15 重做合併缺物件(部分複製={partial}) → 原因講對、去問了缺的那份", want in why and asked == [("cat-file", "-e", "a" * 40)], (why, asked))
    _nh_git(src, "merge", "-q", "--no-commit", "--no-ff", "-X", "ours", "side")
    (Path(src) / "a.bin").write_bytes(b"\0side")
    (Path(src) / "added.txt").write_text("only in the merge\n", encoding="utf-8")
    _nh_git(src, "add", "-A")
    _nh_git(src, "commit", "-qm", "m", "--no-verify")
    _nh_git(src, "push", "-q", "origin", "feat")
    got = Path(tempfile.mkdtemp(prefix="gctl-ssm-part-")) / "p"
    _nh_git(src, "clone", "-q", "--filter=blob:none", "--branch", "side", f"file://{bare}", str(got))      # 簽出別條分支:合併時才加的檔沒抓下來
    other = Path(tempfile.mkdtemp(prefix="gctl-ssm-other-")) / "o.git"
    _nh_git(src, "init", "-q", "--bare", str(other))
    _nh_git(got, "remote", "add", "other", str(other))
    n = _nh_git(got, "rev-list", "--count", "--no-merges", "origin/feat").stdout.strip()
    _ss_plan(helper, scanned=int(n))
    rc, out = _ss_run(got, *_ss_push(got, tip="origin/feat", remote="other", old="0" * 40), helper=helper)
    added = _nh_git(src, "rev-parse", "HEAD:added.txt").stdout.strip()
    still = f"?{added}" in _nh_git(got, "rev-list", "--objects", "--missing=print", "origin/feat").stdout.split("\n")
    check("S15 缺合併時才加的那支檔(還沒重做合併就先讀不到) → 沒掃、講怎麼補、沒有偷偷補抓", rc == 1 and still and "沒掃" in out and "沒查成:[缺物件]" in out and "秘密掃描:乾淨" not in out
          and "fetch --refetch --no-filter origin" in out and "只有你信任這個專案才執行" in out, f"{n} {rc} {still} {out[-900:]}")


def t_secret_scan_merge_odd_repos():
    """[S15] 用 SHA-256 編號的倉庫、淺複製的倉庫 → 合併照樣重做得出來:手寫的看得到,而且不是靠「重做失敗就換底」多看。
    應抓到的錯:一次性倉庫沒跟著用 SHA-256、或不知道歷史在哪裡斷掉,每一次有合併的推送都判沒掃。"""
    import os as _os
    helper, saved = _ss_helper(), _os.environ.get("GIT_DEFAULT_HASH")
    _os.environ["GIT_DEFAULT_HASH"] = "sha256"
    try:
        root = _ssm_repo()
    finally:
        _os.environ.pop("GIT_DEFAULT_HASH")
        if saved is not None:
            _os.environ["GIT_DEFAULT_HASH"] = saved
    src = _ssm_repo()
    shallow = Path(tempfile.mkdtemp(prefix="gctl-ssm-shallow-")) / "s"
    _nh_git(src, "clone", "-q", "--depth", "1", "--no-single-branch", "--branch", "feat", "file://" + _nh_git(src, "remote", "get-url", "origin").stdout.strip(), str(shallow))
    for what, repo, side, ok in (("SHA-256", root, "side", len(_ss_sha(root)) == 64), ("淺複製", shallow, "origin/side", (shallow / ".git" / "shallow").exists())):
        _ssm_merge(repo, {"hand.txt": "h\n"}, others=(side,))
        _ss_plan(helper, scanned=0)
        rc, out = _ss_run(repo, *_ss_push(repo), helper=helper)
        files = [c["replaced"] for c in _ss_calls(helper, "second")]
        check(f"S15 {what}的倉庫 → 掃得完、手寫的在、對方早就推過的不在", ok and rc == 0 and len(files) == 1 and "hand.txt" in files[0][0] and "side.txt" not in files[0][0],
              f"{ok} {rc} {files} {out[-400:]}")


def t_secret_scan_partial_clone_plain():
    """[S15] 只抓部分物件的倉庫、範圍裡沒有合併 → 缺舊內容時不連遠端補抓、算沒查成並擋下;照那一句補齊之後掃得完、說乾淨。
    應抓到的錯:git 自己連遠端補抓(遠端設定可以是別人寫的指令);缺內容當成乾淨;補齊了還是每次都擋。"""
    src, helper = _ssm_repo(), _ss_helper()
    _ss_commit(src, {"conf.txt": "a = 3\nb = 1\n"}, "more")
    _nh_git(src, "push", "-q", "origin", "feat")
    bare = _nh_git(src, "remote", "get-url", "origin").stdout.strip()
    _nh_git(bare, "config", "uploadpack.allowFilter", "true")
    part = Path(tempfile.mkdtemp(prefix="gctl-ssm-part-")) / "p"
    _nh_git(src, "clone", "-q", "--filter=blob:none", "--branch", "feat", f"file://{bare}", str(part))
    old = _nh_git(part, "rev-parse", "HEAD~1:conf.txt").stdout.strip()
    miss = f"?{old}" in _nh_git(part, "rev-list", "--objects", "--missing=print", "HEAD").stdout.split("\n")
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(part, "--diff", "HEAD~1..HEAD", helper=helper)
    check("★前置★ S15 舊內容真的沒抓下來", miss and len(old) == 40, old)
    still = f"?{old}" in _nh_git(part, "rev-list", "--objects", "--missing=print", "HEAD").stdout.split("\n")
    check("S15 部分物件的倉庫、沒有合併、缺舊內容 → 擋下、講沒查成、沒有偷偷補抓", rc == 1 and "沒掃" in out and "秘密掃描:乾淨" not in out and "沒查成:[缺物件]" in out and "只有你信任這個專案才執行" in out
          and "fetch --refetch --no-filter origin" in out and still, f"{rc} {still} {out[-900:]}")
    got = _nh_git(part, "fetch", "-q", "--refetch", "--no-filter", "origin")
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(part, "--diff", "HEAD~1..HEAD", helper=helper)
    check("S15 照那一句補齊之後 → 0、乾淨", got.returncode == 0 and rc == 0 and "秘密掃描:乾淨" in out and "沒查成" not in out, f"{got.stderr} {rc} {out[-400:]}")


def t_secret_scan_scratch_isolated():
    """[S16] 使用者用五種方式設定的合併程式,掃描時一次都不執行;掃完使用者的倉庫沒多任何物件、參照或檔案;第二次掃描少報一筆 → 沒掃。
    應抓到的錯:重做合併時照使用者的設定跑起別的程式;把重做出來的東西寫進使用者的倉庫。"""
    import os as _os
    helper = _ss_helper()
    for way in ("專案屬性檔", "倉庫的屬性檔", "全域屬性檔", "預設合併程式", "環境變數帶的設定"):
        root = _ssm_repo()
        home = Path(tempfile.mkdtemp(prefix="gctl-ssm-home-"))
        mark, git_dir = home / "ran", root / ".git"
        prog = f"touch {mark}; false"
        _nh_git(root, "config", "merge.evil.driver", prog)
        env = {"HOME": str(home), "XDG_CONFIG_HOME": str(home)}
        if way == "專案屬性檔":
            for b in ("side", "feat"):
                _nh_git(root, "checkout", "-q", b)
                _ss_commit(root, {".gitattributes": "* merge=evil\n"}, "attr")
                _nh_git(root, "push", "-q", "origin", b)
        elif way == "倉庫的屬性檔":
            (git_dir / "info").mkdir(exist_ok=True)
            (git_dir / "info" / "attributes").write_text("* merge=evil\n", encoding="utf-8")
        elif way == "全域屬性檔":
            (home / "attr").write_text("* merge=evil\n", encoding="utf-8")
            (home / ".gitconfig").write_text(f"[core]\n\tattributesFile = {home / 'attr'}\n", encoding="utf-8")
        elif way == "預設合併程式":
            _nh_git(root, "config", "merge.default", "evil")
        else:
            env.update(GIT_CONFIG_COUNT="2", GIT_CONFIG_KEY_0="merge.default", GIT_CONFIG_VALUE_0="evil", GIT_CONFIG_KEY_1="merge.evil.driver", GIT_CONFIG_VALUE_1=prog)
        import subprocess as sp
        sp.run(["git", "merge-tree", "--write-tree", "feat", "side"], cwd=str(root), capture_output=True, env={**_os.environ, **env})
        check(f"★前置★ S16 {way}:直接在使用者的倉庫重做真的會執行", mark.exists(), "")
        if mark.exists():
            mark.unlink()
        _ssm_merge(root, {"hand.txt": "h\n"})
        if mark.exists():
            mark.unlink()

        def look():
            return (_nh_git(root, "count-objects", "-v").stdout, _nh_git(root, "for-each-ref").stdout, sorted(str(p) for p in git_dir.rglob("*")))
        before = look()
        _ss_plan(helper, scanned=0)
        rc, out = _ss_run(root, *_ss_push(root), helper=helper, env=env)
        check(f"S16 {way} → 照掃、沒執行、倉庫沒變", rc == 0 and "1 筆合併手寫的內容也看了" in out and not mark.exists() and look() == before, f"{rc} {mark.exists()} {out[-300:]}")
    add, drop = _ssg_mod().box_env("/box", "/home", {"GIT_DIR": "/u", "GIT_EXTERNAL_DIFF": "x", "GIT_CONFIG_COUNT": "1", "GIT_EXEC_PATH": "/g", "PATH": "/bin"})
    # 2.32 以前的 git 不認得指定全域與系統設定檔的那兩個變數,要靠換家目錄與「不讀系統設定」這兩個;新版 git 上拿掉也看不出差別,所以直接看值
    check("S16 家目錄換掉、不讀系統設定;使用者的 GIT_ 變數拿掉,只留找得到 git 自己的那一個",
          (add["HOME"], add["XDG_CONFIG_HOME"], add["GIT_CONFIG_NOSYSTEM"], sorted(drop)) == ("/home", "/home", "1", ["GIT_CONFIG_COUNT", "GIT_EXTERNAL_DIFF"]), f"{add} {drop}")
    _ss_plan(helper, scanned=0, second={"off": -1})
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S16 第二次少報 1 筆 → 1、說沒掃", rc == 1 and "沒掃" in out and "乾淨" not in out, f"{rc} {out[-400:]}")


def t_secret_scan_second_tool_home():
    """[S16] 工具本身要靠家目錄找到本體(版本管理器放的轉接腳本)→ 兩次掃描都叫得起來;對一次性倉庫下的 git 照舊看不到使用者的家目錄。
    應抓到的錯:隔離 git 設定時連工具的家目錄一起換掉,這種裝法的人每次推送都被擋、訊息還叫他升級工具。"""
    import os as _os
    helper, root, home = _ss_helper(), _ss_repo("block"), Path(tempfile.mkdtemp(prefix="gctl-ssm-shim-"))
    (home / "tools").mkdir()
    real, shim = home / "tools" / "gitleaks", helper / "bin" / "gitleaks"
    real.write_text(shim.read_text(encoding="utf-8").replace("os.path.abspath(__file__)", repr(str(shim))), encoding="utf-8")
    shim.write_text('#!/bin/sh\nexec "$HOME/tools/gitleaks" "$@"\n', encoding="utf-8")
    _os.chmod(real, 0o755)
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    _ss_plan(helper, scanned=1)
    rc, out = _ss_run(root, *_ss_push(root), helper=helper, env={"HOME": str(home)})
    check("S16 靠家目錄找本體的裝法 → 0、乾淨、第二次也叫了", rc == 0 and "乾淨" in out and len(_ss_calls(helper, "second")) == 1, f"{rc} {out[-500:]}")
    m, box_home = _load_lumos_module(), []
    real_stream = m._ss_git_stream
    m._ss_git_stream = lambda *a, env=None, **k: box_home.append(env and env["HOME"]) or real_stream(*a, env=env, **k)
    rc, out = _ss_inproc(m, root, helper=helper, env={"HOME": str(home)}, diff_range=_ss_push(root)[1], push_remote="origin", pushed_ref="refs/heads/feat")
    used = [h for h in box_home if h]
    check("S16 ★對照★ 一次性倉庫的 git 用的是空的家目錄", rc == 0 and used and str(home) not in used, f"{rc} {used}")


def t_secret_scan_box_uses_shared_git_helpers():
    """[S15] 一次性倉庫問「是不是只抓了部分物件」走全工具共用的那一支:只寫了設定、還沒有任何只抓一部分的物件包 → 也算;名字帶換行的資料夾照樣開得起來。
    應抓到的錯:同一個問題兩套判法、答案不同;跟 git 問路徑時照行切,資料夾名帶換行就讀不到原倉庫的東西。"""
    m, root = _load_lumos_module(), Path(tempfile.mkdtemp(prefix="gctl-ssm-nl-")) / "a\nb"
    _nh_git(root.parent, "clone", "-q", _nh_git(_ssm_repo(), "remote", "get-url", "origin").stdout.strip(), str(root))
    tree = root.parent / "wt"
    _nh_git(root, "worktree", "add", "-q", str(tree), "origin/main")
    head = _nh_git(root, "rev-parse", "origin/main").stdout.strip()
    for what, at, cfg in (("一般倉庫", root, None), ("從另一個工作樹跑", tree, None), ("只寫了設定", root, "remote.origin.partialclonefilter")):
        if cfg:
            _nh_git(root, "config", cfg, "blob:none")
        got, tmp = [], tempfile.mkdtemp(prefix="gctl-ssm-box-")
        os.mkdir(os.path.join(tmp, "src"))
        kind, e = _ss_mut_raises(lambda: got.append(m._SsBox(at, _ssg_mod(), tmp, False, m.time.monotonic() + 60)))
        check(f"S15 {what} → 開得起來、跟共用那一支答案相同", [b.partial for b in got] == [bool(cfg)] and m._git_partial_clone(root) is bool(cfg), f"{kind} {e} {got}")
        check(f"S15 {what} → 讀得到原倉庫的提交", bool(got) and got[0].git(["cat-file", "-e", head])[0] == 0, head)


def t_secret_scan_merge_box_write_fails():
    """[S11][S15] 看合併內容時這台機器出事:寫不進一次性倉庫、重做完要列檔時磁碟滿、重做時記憶體不夠、收尾關檔又失敗一次
    → 1、說沒掃、講是寫不進去、去看磁碟與記憶體。應抓到的錯:只印「lumos 內部錯誤」,使用者不知道要清磁碟;後一次失敗蓋掉前一次的原因。"""
    import errno
    helper, root = _ss_helper(), _ssm_repo()
    _ssm_merge(root, {"hand.txt": "h\n"})
    _ss_plan(helper, scanned=0)
    full = OSError(errno.ENOSPC, "No space left on device")

    def boom(exc):
        raise exc
    for what, cmd, act in (("寫不進去", "fast-import", lambda: (1, b"")), ("列檔時磁碟滿", "diff-tree", lambda: boom(full)), ("記憶體不夠", "merge-tree", lambda: boom(MemoryError()))):
        m = _load_lumos_module()
        real = m._SsBox.git
        m._SsBox.git = lambda self, args, data=b"", real=real, cmd=cmd, act=act: act() if args[0] == cmd else real(self, args, data)
        rc, out = _ss_inproc(m, root, helper=helper, diff_range=_ss_push(root)[1], push_remote="origin", pushed_ref="refs/heads/feat")
        check(f"S15 {what} → 1、講得出是寫不進一次性倉庫", rc == 1 and "沒掃" in out and "寫不進一次性倉庫" in out and "磁碟" in out and "內部錯誤" not in out, f"{rc} {out[-500:]}")

    class Full:
        def close(self):
            raise full
    b = _ssg_mod().Batches(None, tempfile.mkdtemp(prefix="gctl-ssm-b-"), lambda: False, None, None)
    b.fh.close()
    b.fh = Full()
    kind, e = _ss_mut_raises(b.close)
    check("S11 收尾關檔時又寫不進去 → 不丟,留著原本的原因", e is None, f"{kind} {e}")


def t_secret_scan_merge_late_keeps_reason():
    """[S15][S42] 開一次性倉庫時問淺層資訊問到時間用完 → 說是逾時,不說 git 壞掉;補讀合併裡的連結時時間用完 → 那一批已經抓到的照列。
    應抓到的錯:逾時被當成 git 壞掉,狀態檔不記;先補讀才記下命中,補讀一失敗整批消失。"""
    m, root = _load_lumos_module(), _ssm_repo()
    tmp = tempfile.mkdtemp(prefix="gctl-ssm-late-")

    def stuck(*_a):
        raise m._SsNotScanned("git 問不出來")
    m._ss_shallow_file = stuck
    for want in (False, True):
        late, m._ss_late = m._ss_late, lambda _d, want=want: want
        _kind, e = _ss_mut_raises(lambda: m._SsBox(root, _ssg_mod(), tmp, False, m.time.monotonic() + 60))
        m._ss_late = late
        check(f"S15 {'時間用完' if want else '還有時間'} → 逾時記號是 {want}", isinstance(e, m._SsNotScanned) and e.timed_out is want and e.kind == ("timeout" if want else "error"), str(e))
    m, helper = _load_lumos_module(), _ss_helper()
    _ssm_merge(root, {}, act=lambda r: (r / "ln").symlink_to("no/such/key"))
    _ss_plan(helper, scanned=0, second={"merge_hits": [_ss_hit("", "ln", 1)]})

    def slow(self, hits):
        raise m._SsNotScanned("讀檔逾時", timed_out=True)
    m._SsSecond._read_links = slow
    rc, out = _ss_inproc(m, root, helper=helper, diff_range=_ss_push(root)[1], push_remote="origin", pushed_ref="refs/heads/feat")
    check("S42 補讀時時間用完 → 1、那一筆照列、講沒掃完", rc == 1 and "ln 第 1 行 [github-pat]" in out and "沒掃完" in out, f"{rc} {out}")


def t_secret_scan_merge_symlink_waivable():
    """[S14] 合併時手寫的符號連結被報出來 → 跟一般提交裡的一樣有指紋、放得掉。應抓到的錯:那支連結的內容沒讀進來,誤報時只能改寫歷史或整道略過。"""
    helper, root = _ss_helper(), _ssm_repo()
    _ssm_merge(root, {}, act=lambda r: (r / "ln").symlink_to("no/such/key"))
    _ss_plan(helper, scanned=0, second={"merge_hits": [_ss_hit("", "ln", 1)]})
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    fps = _ss_fps(out)
    check("S14 有指紋", rc == 1 and len(fps) == 1 and "算不出指紋" not in out, f"{rc} {out[-500:]}")
    wrc, wout = _ss_waive(root, fps[0] if fps else "secret:x", rule="github-pat", file_rel="ln", note="測試用的連結,指到不存在的檔")
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S14 放行後 → 0", wrc == 0 and rc == 0, f"{wrc} {rc} {wout[-200:]} {out[-300:]}")


def t_secret_scan_merge_redo_fallback():
    """[S47] 重做合併因為別的原因失敗 → 拿第一個來源當底照掃:手寫的看得到,對方帶進來的也一起看(只多不少),命中有指紋。
    應抓到的錯:重做失敗就跳過那筆合併;或每次都判沒掃、沒有出路。"""
    root, helper, m = _ssm_repo(), _ss_helper(), _load_lumos_module()
    merge = _ssm_merge(root, {"hand.txt": "h\n"})
    _ss_plan(helper, scanned=0)
    _ss_run(root, *_ss_push(root), helper=helper)
    files = [c["replaced"] for c in _ss_calls(helper, "second")]
    check("S47 ★對照★ 有衝突但重做得出來 → 只看手寫的,對方帶進來、早就推過的檔不重看", files == [[["a.bin", "conf.txt", "hand.txt"]]], str(files))
    real = m._SsBox.git
    m._SsBox.git = lambda self, args, data=b"": (128, b"") if args[0] == "merge-tree" else real(self, args, data)
    _ss_plan(helper, scanned=0, second={"merge_hits": [_ss_hit("", "hand.txt", 1)]})
    rc, out = _ss_inproc(m, root, helper=helper, diff_range=_ss_push(root)[1], push_remote="origin", pushed_ref="refs/heads/feat")
    files = [c["replaced"] for c in _ss_calls(helper, "second")]
    check("S47 對方的檔與手寫的都在", files == [[["a.bin", "conf.txt", "hand.txt", "side.txt"]]], str(files))
    hl = _ss_hit_lines(out)
    check("S47 命中有指紋、指到合併提交", rc == 1 and len(hl) == 1 and "hand.txt" in hl[0] and merge[:8] in hl[0] and len(_ss_fps(out)) == 1, f"{rc} {out[-500:]}")


def t_secret_scan_merge_timeout_says():
    """[S31] 有重做合併時逾時 → 訊息另外講重做了幾筆、用了幾秒;沒有合併時逾時 → 不提。
    應抓到的錯:時間花在重做合併上,訊息只講總秒數,看不出該調上限還是該少推幾筆合併。"""
    helper = _ss_helper()
    said = r"重做 (\d+) 筆合併用了 \d+(\.\d+)? 秒"
    cfg = {"secret_scan": {"gate": "block", "budget_sec": 10}}
    root = _ssm_repo(cfg)
    _ssm_merge(root, {"conf.txt": "a = 9\n"})
    _ss_plan(helper, scanned=0, second={"sleep": 60})
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    m = re.search(said, out)
    check("S31 有合併時逾時 → 沒掃、講重做 1 筆合併用了幾秒、怎麼調上限", rc == 1 and "逾時" in out and m is not None and m.group(1) == "1" and "budget_sec" in out, out[:600])
    root = _ss_repo(cfg)
    _ss_commit(root, {"a.txt": "a\n"}, "a")
    _ss_plan(helper, scanned=1, second={"sleep": 60})
    rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    check("S31 ★對照★ 沒有合併時逾時 → 不提合併", rc == 1 and "逾時" in out and "筆合併" not in out, out[:600])
