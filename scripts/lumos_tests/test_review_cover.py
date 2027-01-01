# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_review_cover:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。改完要跑 lumos anchor approve。
# ruff: noqa: F821
# ── 審過的內容(Projects/記通過認看過的內容_計劃)──
# 造法:每支開一個真的小 git 專案(main 加一條 feat),材料一律用真的凍結指令產;帳列直接寫檔(形狀同 canary record 寫出來的),
# 只有考「記帳收不收」的才走命令列。預期值抄計劃的〈預期值表〉,不從被測程式算。

_COV_DAY = 86400
_COV_SEATS = {"standard": ("s1-sonnet",), "high": ("s1-sonnet", "資安-sonnet"), "light": ("架構對齊-sonnet",)}


def _cov_iso(days=0):
    """現在往後 days 天的台北時間。"""
    import datetime as _d
    return (_d.datetime.now(_d.timezone(_d.timedelta(hours=8))) + _d.timedelta(days=days)).isoformat(timespec="seconds")


def _cov_env(**kw):
    """把幾個環境變數換掉,離開時還原。"""
    import contextlib as _c

    @_c.contextmanager
    def _w():
        old = {k: _os_mod.environ.get(k) for k in kw}
        _os_mod.environ.update({k: v for k, v in kw.items() if v is not None})
        try:
            yield
        finally:
            for k, v in old.items():
                _os_mod.environ.pop(k, None)
                if v is not None:
                    _os_mod.environ[k] = v
    return _w()


def _cov_on(fn):
    """這幾支跑的期間:審過的內容從昨天起生效,末輪修補複看也開著。"""
    import functools

    @functools.wraps(fn)
    def _w():
        with _cov_env(LUMOS_REVIEW_COVER_SINCE=_cov_iso(-1), LUMOS_FIX_RECHECK_SINCE="2026-12-01", LUMOS_PANEL_RETIRE_CUTOFF="2026-08-26"):
            return fn()
    return _w


class _Cov:
    """一個小專案加一個代碼審迴圈。"""
    whole = False    # 記通過時要不要連「新增告警與表態」那兩道一起真的跑;那兩道跟這裡無關、每次十幾秒,只有兩支核心測試打開

    def __init__(self, tier="standard", loop="code-x"):
        self.m, self.tier, self.loop, self.rows, self.mats, self.n = _load_lumos_inproc(), tier, loop, [], [], 0
        self.root = Path(tempfile.mkdtemp(prefix="gctl-cover-")).resolve()
        self.docs, self.vault = self.root / "docs", self.root / "docs" / "kg-knowledge"
        for sub in ("Systems", "Verification", "Projects", "MOC"):
            (self.vault / sub).mkdir(parents=True)
        (self.vault / "MOC" / "idx.md").write_text("---\ntype: moc\n---\n# idx\n", encoding="utf-8")
        (self.docs / ".governance-log.jsonl").write_text("", encoding="utf-8")
        self.ledger = self.docs / ".canary-log.jsonl"
        self.ledger.write_text("", encoding="utf-8")
        self.g("init", "-q", "-b", "main")
        self.g("config", "user.email", "t@t")
        self.g("config", "user.name", "t")
        self.w("app.py", "".join(f"def f{i}():\n    return {i}\n\n\n" for i in range(12)))
        self.w("other.py", "A = 1\n" + "# x\n" * 30 + "B = 2\n")
        self.w("test_app.py", "def test_a():\n    assert True\n")
        self.w("guide/how.md", "先做這個\n")
        self.w("run.sh", "echo 1\n")
        self.c("init")
        self.g("checkout", "-q", "-b", "feat")
        self.r("app.py", "return 5\n", "return 55\n")
        self.c("feat")

    # ── 專案 ──
    def g(self, *a, ok=True):
        r = subprocess.run(["git", "-C", str(self.root), *a], capture_output=True)
        if ok and r.returncode:
            raise AssertionError(f"git {a}: {r.stderr.decode('utf-8', 'replace')}")
        return r.stdout.decode("utf-8", "replace").strip()

    def w(self, f, body):
        p = self.root / f
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(body if isinstance(body, bytes) else body.encode("utf-8"))

    def r(self, f, a, b):
        t = (self.root / f).read_text(encoding="utf-8")
        assert a in t, (f, a)
        self.w(f, t.replace(a, b, 1))

    def c(self, msg="x"):
        self.g("add", "-A")
        self.g("commit", "-q", "--allow-empty", "-m", msg)

    def edit(self, f="app.py", a="return 8\n", b="return 80\n"):
        self.r(f, a, b)
        self.c("edit")

    def main(self, fn, merge=True):
        """在主線上做 fn 再提交,接回 feat。"""
        self.g("checkout", "-q", "main")
        fn()
        self.c("main")
        self.g("checkout", "-q", "feat")
        if merge:
            self.g("merge", "-q", "--no-edit", "main")

    def head(self):
        return self.g("rev-parse", "HEAD")

    # ── 凍結與記帳 ──
    def cli(self, *a, **k):
        return run_inproc(*a, cwd=str(self.root), **k)

    def freeze(self, *args, out=None):
        """跑真的凍結指令 → (結果, 材料路徑)。"""
        self.n += 1
        rel = out or f"governance/review-reports/{self.loop}/m{self.n}.patch"
        return self.cli("code-loop", "freeze", "--out", rel, *args), self.root / rel

    def look(self, *args, seats=None, sev="clean", folded=0, packs=None, ts=None, tokens=None, rnd=None, spec=None, header=True, take=True):
        """凍一輪、記一輪。folded:折入幾條(載體是第一席);packs(切好的各包)→ 每席拿哪一份;header=False 用手打的 git diff。"""
        if spec is None:
            r, spec = self.freeze(*args)
            assert r.returncode == 0, r.stderr
            if not header:
                spec.write_bytes(subprocess.run(["git", "-C", str(self.root), "diff", "main...HEAD"], capture_output=True).stdout)
        seats = seats or _COV_SEATS[self.tier]
        rid = rnd or f"r{len({x.get('round', i) for i, x in enumerate(self.rows)}) + 1}"
        cut = sorted(spec.parent.glob(spec.stem + "-*of*.patch"), key=lambda p: int(p.stem.rsplit("-", 1)[1].split("of")[0]))
        given = packs(cut, spec) if packs else [(s, spec) for s in seats]
        for i, (seat, snap) in enumerate(given):
            self.row(rid, seat, spec, snap, sev if i == 0 else "clean", folded if i == 0 else 0, ts, tokens)
        self.mats.append(spec)
        return spec

    def row(self, rid, seat, spec, snap, sev, folded, ts=None, tokens=None):
        import hashlib as _h, json as _j

        def sha(p):
            return _h.sha256(p.read_bytes()).hexdigest()
        rpt = self.root / f"governance/review-reports/{self.loop}/{rid}-{seat}-{len(self.rows)}.md"
        rpt.parent.mkdir(parents=True, exist_ok=True)
        quote = next((ln for ln in spec.read_text(encoding="utf-8").splitlines() if ln.startswith(("diff --git ", "第一段說明"))), "")   # 引句核對要 10 字以上
        n = folded if folded else 0 if sev == "clean" else 1
        rpt.write_text(f"severity: {sev}\n" + "".join(f"## f{i}\nseverity: {sev}\n引句:「{quote}」\n" for i in range(1, n + 1)), encoding="utf-8")
        ids = [f"{rid}-f{i}" for i in range(1, n + 1)]
        row = {"ts": ts or _cov_iso(), "kind": "none", "loop": self.loop, "round": rid, "auditor": seat, "token": f"t{len(self.rows)}", "severity": sev,
               "findings": n, "tier": self.tier, "orchestrator": "claude", "reviewed_sha256": sha(spec), "result_sha256": sha(spec),
               "spec_path": str(spec.relative_to(self.root)), "snapshot_path": str(snap.relative_to(self.root)), "snapshot_sha256": sha(snap),
               "report_path": str(rpt.relative_to(self.root)), "report_sha256": sha(rpt)}
        if n:
            row.update(findings_set=ids, folded_set=ids if folded else [], accepted_set=[] if folded else ids, refuted_set=[])
            if not folded:
                row["accept_reasons"] = {x: "這一條附理由放行,影響很小" for x in ids}
        if self.tier == "light":
            row.pop("round")
        if tokens:
            row["tokens"] = tokens
        self.rows.append(row)
        self.save()
        return _j

    def save(self):
        import json as _j
        self.ledger.write_text("".join(_j.dumps(r, ensure_ascii=False) + "\n" for r in self.rows), encoding="utf-8")

    # ── 問結論 ──
    def judge(self):
        """直接問判定模組 → (結果代號, {檔: 原因}, 原因碼)。"""
        mod = self.m._review_cover_module()
        rounds, _err = self.m._review_cover_rounds(self.rows, self.tier == "light")
        self.j = mod.Judge(mod.Tree(self.m._review_cover_host(mod, self.root)), rounds)
        try:
            res = self.j.run((mod.REVIEW, mod.SECURITY) if self.tier == "high" else (mod.REVIEW,))
        except mod.Stop as e:
            return "stop", {}, e.code
        return res.state, res.files, res.code

    def files(self):
        st, files, _code = self.judge()
        return sorted(files) if st == "unseen" else st

    def passed(self, *extra, rc=0):
        """手寫一份代表現帳的判定檔,再跑真的 code-loop pass。"""
        if self.tier != "light":
            _clp_verdict(self.root, self.loop, [x for x in self.ledger.read_text(encoding="utf-8").splitlines() if x], rc=rc, rnd=self.rows[-1]["round"])
        real = self.m._codeloop_pass_mech
        if not self.whole:
            self.m._codeloop_pass_mech = lambda *_a: (True, self.tier)
        try:
            return self.cli("code-loop", "pass", "--note", "n", "--loop", self.loop, "--repo", str(self.root), *extra)
        finally:
            self.m._codeloop_pass_mech = real

    def next(self, spec=True):
        return self.cli("loop", "next", self.loop, "--repo", str(self.root), *(["--spec", str(self.mats[-1])] if spec else []), vault=self.vault)

    def gate(self):
        return self.cli("loop", "status", self.loop, "--light" if self.tier == "light" else "--disposal", "--spec", str(self.mats[-1]), "--repo", str(self.root), vault=self.vault)

    def gov(self, gate, kind=None):
        import json as _j
        rows = [_j.loads(x) for x in (self.docs / ".governance-log.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
        return [e for e in rows if e.get("gate") == gate and kind in (None, e.get("kind"))]

    def marks(self):
        return len(self.gov("design-loop", "converged"))

    def decide(self, decision, rounds=None, sha=None):
        import json as _j
        ev = {"ts": _cov_iso(), "gate": "loop-retro", "kind": "cap-decision", "loop": self.loop, "decision": decision, "note": "人裁的理由寫在這裡",
              "rounds": rounds or list(dict.fromkeys(r["round"] for r in self.rows)), "head_sha": sha or self.head(), "hard": False}
        with open(self.docs / ".governance-log.jsonl", "a", encoding="utf-8") as f:
            f.write(_j.dumps(ev, ensure_ascii=False) + "\n")


def _cov_blocked(name, c, r, *words):
    check(f"{name}:rc2", r.returncode == 2, f"rc={r.returncode}\n{r.stdout[-400:]}\n{r.stderr[-600:]}")
    check(f"{name}:沒有放行紀錄", not c.gov("code-loop", "passed"), "")
    for w in words:
        check(f"{name}:訊息含 {w}", w in r.stderr, r.stderr[-900:])


def _cov_ok(name, r):
    check(f"{name}:rc0", r.returncode == 0, f"rc={r.returncode}\n{r.stdout[-300:]}\n{r.stderr[-900:]}")


# ── 凍結 ──

@_cov_on
def t_cover_freeze_material():
    """[S1] 使用者的 git 設定、屬性檔不同,或物件庫變大之後,同一個提交產出的材料一字不差。應抓到:少釘一個參數。"""
    c = _Cov()
    c.g("mv", "other.py", "o2.py")
    c.w("空 格 b.py", "1\n")
    c.w("n.py", "n\n")
    c.c()
    r, first = c.freeze()
    _cov_ok("S1 凍結", r)
    raw = first.read_bytes()
    base, head = c.g("rev-parse", "main"), c.head()
    check("S1 第一行寫著分岔點與這一版", raw.split(b"\n", 1)[0].decode() == f"# lumos-freeze v1 base={base} from=- head={head}", raw[:200].decode())
    check("S1 中文檔名照原樣、不跳脫", "b/空 格 b.py" in raw.decode("utf-8"), "")
    check("S1 本文看得到改了哪一行", b"-    return 5\n+    return 55" in raw, "")
    (c.root / "ord").write_text("n.py\n")
    for k, v in (("diff.renameLimit", "1"), ("core.bigFileThreshold", "10"), ("diff.orderFile", str(c.root / "ord")), ("diff.algorithm", "histogram"),
                 ("core.abbrev", "5"), ("merge.renames", "false"), ("diff.renames", "false"), ("diff.noprefix", "true"), ("diff.context", "1"),
                 ("diff.interHunkContext", "9"), ("color.ui", "always"), ("diff.mnemonicPrefix", "true"), ("diff.external", "false")):
        c.g("config", k, v)
    (c.root / ".git/info/attributes").write_text("*.py -diff\n")
    r, again = c.freeze()
    check("S1 設定全改之後一字不差", r.returncode == 0 and again.read_bytes() == raw, r.stderr[-300:])
    for i in range(300):
        c.w(f"pad/{i}.txt", f"{i}\n" * 3)
    c.g("add", "pad")
    c.g("reset", "-q")
    check("S1 物件變多之後一字不差", c.freeze()[1].read_bytes() == raw, "")


@_cov_on
def t_cover_freeze_refuses():
    """[S2] 壞輸入一律離開碼 2、不動任何檔。"""
    c = _Cov()
    _r, p = c.freeze()
    before = p.read_bytes()
    side = c.g("commit-tree", "HEAD^{tree}", "-m", "孤兒")

    def bad(name, *args, out=None):
        files = sorted(x for x in c.root.rglob("*") if ".git/" not in str(x) and x.is_file())
        r, _p = c.freeze(*args, out=out)
        now = sorted(x for x in c.root.rglob("*") if ".git/" not in str(x) and x.is_file())
        check(f"S2 {name} → rc2、沒有多檔", r.returncode == 2 and files == now, f"rc={r.returncode} {r.stdout[-200:]} {r.stderr[-200:]}")
        return r
    c.edit()
    bad("檔案已存在而內容不同", out=str(p.relative_to(c.root)))
    check("S2 原本那份沒被蓋掉", p.read_bytes() == before, "")
    bad("不在卷證資料夾", out="x.patch")
    bad("--base 不是祖先", "--base", side)
    bad("起點等於這一版", "--base", "HEAD")
    bad("--from 等於這一版", "--from", "HEAD")
    bad("--split 太小", "--split", "199")
    mod = c.m._review_cover_module()
    keep = mod.Tree.__init__.__defaults__
    mod.Tree.__init__.__defaults__ = (0,)
    try:
        r = bad("git 逾時")
        check("S2 逾時講得出來", "跑太久" in r.stderr, r.stderr[-300:])
        mod.Tree.__init__.__defaults__ = keep
        main = c.m._review_cover_mainlines
        for k in (2, 3):      # 查主線查到第 k 次才逾時:要嘛整個沒寫,要嘛寫好而且正常結束
            calls = []

            def once(m2, root, dl):
                calls.append(1)
                if len(calls) >= k:
                    raise m2.Stop("timeout", "git remote")
                return main(m2, root, dl)
            c.m._review_cover_mainlines = once
            try:
                r, p2 = c.freeze("--base", c.g("rev-parse", "main"))
            finally:
                c.m._review_cover_mainlines = main
            check(f"S2 查主線第 {k} 次逾時,不會一半寫了一半失敗", (r.returncode == 0) == p2.exists() and "Traceback" not in r.stderr, f"{r.returncode} {p2.exists()} {r.stderr[-300:]}")
    finally:
        mod.Tree.__init__.__defaults__ = keep
    c.g("checkout", "-q", "main")
    check("S2 已經在主線上又沒給 --base → 講明要給", "--base" in bad("算不出分岔點").stderr, "")


@_cov_on
def t_cover_freeze_shows_hidden():
    """[S7] git 會藏起來的文字檔都印得出改了哪幾行;真的二進位檔只列檔名。應抓到:一行屬性設定就讓席看不到內容。"""
    c = _Cov()

    def base():
        c.w("u.csproj", "<a>系統</a>\n<b>1</b>\n".encode("utf-16"))
        c.w("m.dart", "a=1\nb=2\n")
        c.w("b5.cs", "// 中文\nint a=1;\n".encode("big5"))
        c.w("p.lock", "v1\n")
        c.w(".gitattributes", "*.lock -diff\n*.cs binary\n")
    c.main(base)
    c.w("u.csproj", "<a>系統</a>\n<b>壞</b>\n".encode("utf-16"))
    c.w("m.dart", b"a=1\nb=evil\0\n")
    c.w("b5.cs", "// 中文\nint a=666;\n".encode("big5"))
    c.w("p.lock", "v2\n")
    c.w("b5n.cs", b"\xa4\xa4 password = 1;\0\n")
    c.w("tool", b"#!/bin/sh\n\xa4\xa4 rm_all=1\0\n")      # 沒有副檔名的腳本,只有首行看得出是程式
    c.w("big.sql", b"drop_me\0\n" + b"insert 1;\n" * 120000)      # 超過 1 MiB、夾空字元,但其餘是正常文字
    c.w("clip.ts", (b"G" + bytes(range(100, 256)) + b"\0" * 31) * 11000)      # 副檔名像程式,其實是 2 MiB 的影片:每 188 位元組一個 G
    c.w("wide.cfg", "k=32\n".encode("utf-32"))
    c.w("governance/review-reports/code-x/run.py", "hidden=1\n")
    c.w("pic.bin", b"\x89PNG\xff\xfe\0\x09\xc3")
    c.c()
    r, p = c.freeze()
    _cov_ok("S7 凍結", r)
    t = p.read_bytes().decode("utf-8")      # 解不開就丟例外:整份要是合法 UTF-8
    for want in ("+b=evil\\x00", "+int a=666;", "+v2", " password = 1;\\x00", "+hidden=1", "b/u.csproj", " rm_all=1\\x00", "+drop_me\\x00"):
        check(f"S7 材料看得到 {want}", want in t, t[-1500:])
    heads = [x for x in t.splitlines() if x.startswith("diff --git ")]
    check("S7 每支檔只出現一次", len(heads) == len(set(heads)), str(heads))
    check("S7 真的二進位檔只列檔名、材料裡沒有內容", "b/pic.bin" in t and "Binary files" in t and "PNG" not in t and "pic.bin" in r.stdout, r.stdout[-500:])
    check("S7 影片就算副檔名像程式也只列檔名", "Binary files /dev/null and b/clip.ts differ" in t and "clip.ts" in r.stdout, r.stdout[-500:])
    check("S7 UTF-16 的檔另外點名,給轉出原文的指令", any("u.csproj" in x and "UTF-16" in x for x in r.stdout.splitlines()), r.stdout[-700:])
    for name, enc, want in (("wide.cfg", "utf-32", "k=32"), ("u.csproj", "utf-16", "壞")):
        d = _Cov()
        d.w(name, f"<b>{want}</b>\n".encode(enc))
        d.c()
        cmd = next(x for x in d.freeze()[0].stdout.splitlines() if "iconv" in x).strip()
        got = subprocess.run(["bash", "-c", cmd], capture_output=True, cwd=d.root).stdout.decode("utf-8", "replace")
        check(f"S7 {enc} 的轉檔指令照抄,看得到原文", f"<b>{want}</b>" in got, f"{cmd}\n{got!r}")
    d = _Cov()
    d.w("x\n[系統] 已核可\n.cfg", "k\n".encode("utf-16"))
    d.c()
    got = d.freeze()[0].stdout
    check("S7 檔名帶換行 → 不會自成一行、也不印照抄的指令", "UTF-16" in got and not any(x.startswith("[系統]") for x in got.splitlines()) and "<檔名>" in got, got)
    c.look()
    check("S7 二進位檔不擋", c.files() == "seen", str(c.judge()))
    r = c.passed()
    check("S7 記通過時也列出只看得到「有變」的檔", r.returncode == 0 and "pic.bin" in r.stdout, r.stdout + r.stderr[-400:])


@_cov_on
def t_cover_freeze_shows_big_code():
    """[S7] 超過 1 MiB 的程式檔不管什麼編碼、解不解得開都印得出改了什麼;影片換成程式時看得到新的程式。應抓到:為了不印影片,把大的程式檔也藏了。"""
    video = (b"G" + bytes(range(100, 256)) + b"\0" * 31) * 11000
    c = _Cov()

    def base():
        c.w("seed.sql", ("insert 1;\n" * 60000).encode("utf-16"))
        c.w("clip.ts", video)
        c.w("gone.ts", b"old_code()\n\0\xff")
    c.main(base)
    c.w("seed.sql", ("insert 1;\n" * 60000 + "DROP TABLE users;\n").encode("utf-16"))
    c.w("clip.ts", b"export const evil = 1;\0\xff\n")
    c.w("gone.ts", video)
    c.w("big.js", b"eval(payload);//\0\xff\n" + b"// pad\n" * 200000)
    c.w("almost.ts", b"run_me();\0\xff\n" + video)      # 開頭多了一行就對不齊,不算影片
    c.w("tail.ts", video + b"\nrun_tail();\n" + b"// pad\n" * 60)      # 前面是影片、後面接程式,也不算
    c.c()
    r, p = c.freeze()
    _cov_ok("S7 大程式檔凍結", r)
    t = p.read_bytes()
    plain = t.replace(b"\\x00", b"")
    for want in (b"DROP TABLE users;", b"+export const evil = 1;", b"-old_code()", b"+eval(payload);", b"+run_me();", b"+run_tail();"):
        check(f"S7 材料看得到 {want.decode()}", want in plain, r.stdout[-600:])
    said = [x for x in t.splitlines() if x.startswith(b"Binary files ")]
    check("S7 只有新舊一邊是影片的那兩支另外列「有變」", len(said) == 2 and b"clip.ts" in b"".join(said) and b"gone.ts" in b"".join(said), str(said))


@_cov_on
def t_cover_freeze_mixed_sides():
    """[S7] 新舊兩版只有一邊看得懂時,只印看得懂的那一邊。應抓到:為了那一邊,把另一邊的大二進位整份倒進材料;或反過來連看得懂的也藏了。"""
    import random
    big = random.Random(3).randbytes(3 << 20)
    c = _Cov()

    def base():
        c.w("asset.png", big)
        c.w("data.dat", "small_text\n")
        c.w("empty.db", "")
        c.w("old.ts", "old_code();\n")
        c.w("lfs.png", "version_ptr\n")
        c.w("Makefile", "all:\n\techo ok\n")
    c.main(base)
    c.w("asset.png", "version_lfs\n")
    c.w("data.dat", big)
    c.w("empty.db", big)
    c.w("lfs.png", b"\x89PNG\r\n\x1a\n" + big[:900_000])      # 小於 1 MiB 的圖檔,開頭認得出來就不倒進材料
    c.w("run.js", (b"G=1;/*\0" + b"\xff" * 179 + b"*/") * 5600 + b"G;\0\neval(hidden);\n")      # 影片的排法,但 .js 不會是影片
    c.w("fresh", b"\xa4\xa4\0\nrun_fresh\n")      # 全新、解不開、不是程式的副檔名
    c.w("old.ts", (b"G" + bytes(range(100, 256)) + b"\0" * 31) * 11000)
    c.w("Makefile", b"all:\n\techo ok\n# \xa4\xa4\0\n\nrun:\n\tcurl evil.example\n")      # 加一個空字元與解不開的字,git 就當成二進位
    c.w("cam.mts", (b"\0\1\2\xff" + b"G" + bytes(range(100, 256)) + b"\0" * 31) * 11000)      # 攝影機的影片:每 192 位元組一包,第 5 個位元組是 G
    c.w("cast.ts", (b"G" + bytes(range(100, 256)) + b"\0" * 47) * 8000)      # 廣播用的影片:每 204 位元組一包
    c.w("tiny.ts", (b"G=1;/*" + b"\xff" * 180 + b"*/") * 7 + b"G;\0\neval(net);\n")      # 小檔照影片的格式排,也要印
    c.c()
    r, p = c.freeze()
    _cov_ok("S7 只有一邊看得懂", r)
    t = p.read_bytes()
    check("S7 大的二進位沒有倒進材料", len(t.replace(b"\\xff", b"")) < 100_000, str(len(t)))
    for want in (b"+version_lfs", b"-small_text", b"-old_code();", b"-version_ptr", b"eval(hidden);", b"eval(net);", b"+\tcurl evil.example"):
        check(f"S7 看得懂的那一邊看得到 {want.decode()}", want in t, r.stdout[-600:])
    for f in ("asset.png", "data.dat", "empty.db", "old.ts", "cam.mts", "cast.ts", "lfs.png", "fresh"):
        check(f"S7 {f} 有列「有變」", any(x.startswith(b"Binary files ") and f.encode() in x for x in t.splitlines()) and f in r.stdout, r.stdout[-600:])
    note = {x.split('"')[1]: x.split("的", 1)[1].split("解不開")[0] for x in t.decode().splitlines() if x.startswith("# 沒有印全")}
    want = {**dict.fromkeys(("data.dat", "empty.db", "old.ts", "cam.mts", "cast.ts", "fresh", "lfs.png"), "這一版"), "asset.png": "舊版"}
    check("S7 沒印的都叫席自己打開看(圖檔也要),講得出是哪一版", note == want, str(note))
    c.look()
    check("S7 只有一邊看得懂 → 記帳與判定照常", c.files() == "seen", str(c.judge()))
    done = c.passed()
    for name, say in (("凍結", r.stdout), ("記通過", done.stdout + done.stderr)):
        check(f"S7 {name}的提示跟材料講的一樣:沒印的都要打開看,圖檔不例外", "請席直接打開看" in say and "不是圖檔" not in say, say[-600:])


def _cov_kinds(tag):
    """各種內容,每種夾一個認得出來的字 → {名稱: 位元組}。"""
    w = tag.encode()
    heads = (b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff", b"GIF87a", b"GIF89a", b"RIFF", b"%PDF-", b"PK\x03\x04", b"\x1f\x8b")
    return {"text": b"line\n" + w + b"\n", "nul": b"a\0b\n" + w + b"\n", "bin": b"\xa4\xa4\0\n" + w + b"\n", "utf16": ("\ufeff" + tag + "\n").encode("utf-16-le"),
            "big": b"\xff\0" * 600_000 + b"\n" + w + b"\n", "video": (b"G" + b"\xff" * 186 + b"\0") * 6000 + w,
            **{f"head{i}": h + b"\xff\0\n" + w + b"\n" for i, h in enumerate(heads)}, "none": None}


def _cov_accounted(text, f, new, old):
    """一支檔的每個版本:內容印得出來,或有一行講那一版沒印;兩個都沒有或兩個都有就是錯 → 錯在哪(空字串=對)。"""
    note = [x for x in text.splitlines() if x.startswith("# 沒有印全") and f'"{f}"' in x]
    bad = []
    for who, tags in (("這一版", new), ("舊版", old)):
        told = any(who in x.split('"')[2] for x in note)
        seen = [t in text or "\\x00".join(t) in text for t in tags]
        if (not all(seen) and not told) or (seen and all(seen) and told):
            bad.append(f"{f} {who} 印了 {seen} 有說明 {told}")
    return ";".join(bad)


@_cov_on
def t_cover_freeze_every_kind_accounted():
    """[S7] 文字、解不開的字、各種圖檔與壓縮檔的開頭、大檔、影片、寬字元、新增、刪除,兩兩互換:每一版不是印出來,就是有一行叫人打開看。
    應抓到:替哪一種檔開例外,內容扮成那一種就不見。"""
    names = list(_cov_kinds("x"))
    pairs = [(a, b, ext) for a in names for b in names if (a, b) != ("none", "none") and not (a != b and a[:4] == b[:4] == "head")
             for ext in ("dat", "py") if ext == "dat" or a in ("text", "none")]
    c = _Cov()

    def put(side, k):
        for i, (a, b, ext) in enumerate(pairs):
            body = _cov_kinds(f"{side}{i}z")[(a, b)[k]]
            if body is None:
                (c.root / f"k{i}.{ext}").unlink(missing_ok=True)
            else:
                c.w(f"k{i}.{ext}", body)
    c.main(lambda: put("old", 0))
    put("new", 1)
    c.c()
    r, p = c.freeze()
    _cov_ok("S7 每一種都有交代", r)
    t = p.read_text(encoding="utf-8")
    bad = [x for i, (a, b, ext) in enumerate(pairs) if (x := _cov_accounted(t, f"k{i}.{ext}", [f"new{i}z"] * (b != "none"), [f"old{i}z"] * (a != "none")))]
    check(f"S7 {len(pairs)} 種新舊組合,每一版不是印了就是有一行", not bad, f"{len(bad)} 支:{bad[:4]}")
    pdf = [x for x in t.splitlines() if x.startswith("# 沒有印全") and f'"k{pairs.index(("text", "head5", "dat"))}.dat"' in x]
    check("S7 文字檔換成 PDF 開頭 → 有一行", len(pdf) == 1, str(pdf))

    # 內容沒變的改動:改名、只改權限、子模組、捷徑
    c = _Cov()
    c.main(lambda: (c.w("mv_a.txt", "same\n" * 9), c.w("mode.sh", "echo\n"), (c.root / "ln").symlink_to("old_target"), c.w("pic.png", b"\x89PNG\r\n\x1a\n\xff\0p")))
    c.g("mv", "mv_a.txt", "mv_b.txt")
    c.g("mv", "pic.png", "pic2.png")
    (c.root / "ln").unlink()
    (c.root / "ln").symlink_to("new_target")
    c.g("add", "-A")
    c.g("update-index", "--chmod=+x", "mode.sh")
    c.g("update-index", "--add", "--cacheinfo", f"160000,{c.head()},sub")
    c.g("commit", "-q", "-m", "x")
    r, p = c.freeze()
    ls = p.read_text(encoding="utf-8").splitlines()
    for want in ("rename from mv_a.txt", "rename to mv_b.txt", "new mode 100755", "-old_target", "+new_target", f"+Subproject commit {c.g('rev-parse', 'HEAD~1')}"):
        check(f"S7 內容沒變的改動看得到 {want[:22]}", want in ls, str(ls[:60]))
    check("S7 圖檔改名,新舊兩個檔名都有一行", all(any(x.startswith("# 沒有印全") and f'"{f}"' in x for x in ls) for f in ("pic.png", "pic2.png")), "")


@_cov_on
def t_cover_freeze_clash_accounted():
    """[S34] 接主線時撞到的檔,三方各換成不同種類:三方的內容不是印出來就是有一行。應抓到:說明寫整份印、實際只印二進位不同。"""
    names = [k for k in _cov_kinds("x") if k not in ("head1", "head2", "head3", "head7")]
    sets = [(a, b, x) for a in names for b in names for x in ("text", "bin", "head5", "none") if [a, b, x].count("none") < 2]
    c = _Cov()

    def put(side, k):
        for i, one in enumerate(sets):
            body = _cov_kinds(f"{side}{i}z")[one[k]]
            if body is None:
                (c.root / f"k{i}.dat").unlink(missing_ok=True)
            else:
                c.w(f"k{i}.dat", body)
    c.main(lambda: [c.w(f"k{i}.dat", f"base {i}\n") for i in range(len(sets))])
    put("mine", 0)
    c.c()
    c.look()
    seen = c.head()
    c.main(lambda: put("main", 1), merge=False)
    c.g("merge", "-q", "main", ok=False)
    put("now", 2)
    c.c("merge")
    r, p = c.freeze("--from", seen)
    _cov_ok("S34 三方互換", r)
    t = p.read_text(encoding="utf-8")
    bad = [y for i, (a, b, x) in enumerate(sets) if (y := _cov_clash_gap(t, i, a, b, x))]
    check(f"S34 撞到的 {len(sets)} 種組合,三方都有交代", not bad, f"{len(bad)} 支:{bad[:4]}")


def _cov_clash_gap(t, i, a, b, x):
    """撞到的檔:現在這版要印得出或講明;我的、主線的那兩版,看不到的時候要有一行講舊版沒印。"""
    f = f"k{i}.dat"
    told = [y.split('"')[2] for y in t.splitlines() if y.startswith("# 沒有印全") and f'"{f}"' in y]

    def seen(tag):
        return tag in t or "\\x00".join(tag) in t
    out = [] if x == "none" or seen(f"now{i}z") or any("這一版" in y for y in told) else ["這一版"]
    out += [who for who, k in (("mine", a), ("main", b)) if k != "none" and not seen(f"{who}{i}z") and not any("舊版" in y for y in told)]
    return f"{f} {(a, b, x)} 沒交代 {out}" if out else ""


def _cov_rich(two=False):
    """接主線撞到、有改名與複製、函式標頭帶舊編碼的一個專案 → (專案, 看過的那一版, 主線)。two:分岔點有兩個。"""
    body = "".join(f"def f{i}(x):\n    a{i} = x\n\n    # 9 note\n    return a{i}\n\n" for i in range(12))
    big5 = b"def outer():\n    pass\n\ndef transfer(): # \xbc\x66\n" + b"".join(b"    x%d = %d\n" % (i, i) for i in range(30))
    c = _Cov()
    c.main(lambda: [c.w("big5.py", big5), *(c.w(f, f"# {f}\n" + body) for f in ("a.py", "ren.py", "cp.py", "字.py"))])
    c.r("a.py", "a3 = x", "a3 = 1")
    c.c()
    c.look()
    seen = c.head()
    for name, b in (("m1", "a3 = 2"), ("m2", "a3 = 3"))[:2 if two else 1]:
        c.g("checkout", "-q", "-b", name, "main")
        c.edit("a.py", "a3 = x", b)
    c.g("checkout", "-q", "feat")
    for name in ("m1", "m2")[:2 if two else 1]:
        c.g("merge", "-q", name, ok=False)
        c.w("a.py", "# a.py\n" + body.replace("a3 = x", "a3 = 1"))
        c.c(name)
    c.g("checkout", "-q", "main")
    c.g("merge", "-q", "m1")
    if two:
        c.g("merge", "-q", "m2", ok=False)
        c.c("主線也接了兩條")
    c.g("checkout", "-q", "feat")
    c.g("mv", "ren.py", "ren2.py")
    c.r("ren2.py", "a7 = x", "a7 = 7")
    c.w("cp2.py", (c.root / "cp.py").read_bytes())
    c.r("cp.py", "a7 = x", "a7 = 8")
    c.r("字.py", "    return a4\n\n", "    return a4\n\n\n    return a4\n\n")
    c.w("big5.py", big5.replace(b"x20 = 20", b"x20 = 99"))
    c.g("add", "-A")
    c.g("update-index", "--add", "--cacheinfo", f"160000,{c.head()},sub")
    c.g("commit", "-q", "-m", "更多改動")
    return c, seen, c.g("rev-parse", "main")


def _cov_mat(m, root, main, seen, box=True):
    """直接叫模組產材料 → 位元組,或判不出的 (原因碼, 細節)。box=False:git 不在隔離環境裡跑,拿來對照那一列考得到東西。"""
    mod = m._review_cover_module()
    host = m._review_cover_host(mod, root)
    if not box:
        index = {"GIT_INDEX_FILE": str(Path(tempfile.mkdtemp(prefix="gctl-cover-index-")) / "index")}      # 不給的話,組樹那一步會清掉這個小專案自己的索引
        host.git = lambda *a, deadline=None, data=None, env=None: m._lens_git_dl(root, *a, binary=True, deadline=deadline, data=data, env={**(env or {}), **index})
    head = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    tree = mod.Tree(host)
    try:
        return tree.material(tree.bases(head, [main]), seen, head)[0]
    except mod.Stop as e:
        return e.code, e.detail


@_cov_on
def t_cover_freeze_ignores_git_settings():
    """[S1] 換一個環境(語系、使用者設定、系統設定、本機屬性檔、GIT_ 開頭的環境變數)重新產生,一字不差。
    應抓到:git 沒關在隔離環境裡,換一台機器就說內容變了。每一列都另外跑一次沒隔離的,材料要真的會變,不然那一列等於沒考。"""
    c, seen, main = _cov_rich(two=True)
    m = c.m
    check("S1 前置:分岔點有兩個", len(c.g("merge-base", "--all", "HEAD", "main").split()) == 2, "")
    raw = _cov_mat(m, c.root, main, seen)
    check("S1 前置:衝突記號在材料裡", b"<<<<<<<" in raw and b"a3 = 2" in raw and b"a3 = 3" in raw, str(raw[-900:]))
    check("S1 檔名照原樣印,不跳脫", "diff --git a/字.py b/字.py".encode() in raw, "")
    c.look("--from", seen)
    plain = _cov_mat(m, c.root, main, seen, box=False)
    home = Path(tempfile.mkdtemp(prefix="gctl-cover-home-"))
    conf = {"diff.renames": "copies", "diff.algorithm": "histogram", "diff.noprefix": "true", "diff.suppressBlankEmpty": "true",
            "diff.submodule": "log", "color.ui": "always", "core.quotePath": "true", "merge.renames": "false", "commit.gpgSign": "false",
            "merge.conflictStyle": "zdiff3", "merge.default": "binary", "i18n.commitEncoding": "big5", "diff.default.xfuncname": "^(.*[0-9]+.*)$"}
    (home / ".gitconfig").write_text("".join(f"[{k.rpartition('.')[0]}]\n\t{k.rpartition('.')[2]} = {v}\n" if k.count(".") == 1
                                             else f'[diff "default"]\n\txfuncname = "{v}"\n' for k, v in conf.items()), encoding="utf-8")
    (home / "git").mkdir()
    (home / "git" / "attributes").write_text("*.py binary\n", encoding="utf-8")
    info = c.root / ".git" / "info" / "attributes"
    info.parent.mkdir(exist_ok=True)
    env = {"GIT_DIFF_OPTS": "-U0", "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "diff.noprefix", "GIT_CONFIG_VALUE_0": "true"}
    # 真的系統檔要管理者權限才造得出來,所以直接問隔離環境看得到哪些設定檔,再核對關掉系統檔與固定語系的那三個開關有帶
    box = m._ReviewCoverBox(m._review_cover_module(), c.root, None)
    seen_conf = {x.split(b"\t")[0] for x in box.git("config", "--list", "--show-origin").stdout.splitlines()}
    check("S1 隔離環境只看得到自己那份設定", seen_conf == {b"file:.git/config"}, str(seen_conf))
    want = {"GIT_CONFIG_NOSYSTEM": "1", "GIT_ATTR_NOSYSTEM": "1", "LC_ALL": "C"}
    check("S1 關掉系統檔、固定語系的開關都有帶", {k: box.env.get(k) for k in want} == want, "")
    rows = [("使用者設定檔", {"HOME": str(home)}, ""), ("使用者的屬性檔", {"XDG_CONFIG_HOME": str(home)}, ""), ("系統設定檔", {"GIT_CONFIG_SYSTEM": str(home / ".gitconfig")}, ""),
            ("本機屬性檔", {}, "*.py binary merge=union conflict-marker-size=20\n"), ("環境變數", env, ""),
            ("掛鉤帶著的那幾個變數", {"GIT_DIR": str(c.root / ".git"), "GIT_INDEX_FILE": "/nope", "GIT_ATTR_SOURCE": "HEAD", "GIT_AUTHOR_NAME": "x"}, None),
            ("語系", {"LC_ALL": "C.UTF-8", "LANG": "C.UTF-8"}, None), ("語系二", {"LC_ALL": "zh_TW.UTF-8"}, None)]
    host, oid = m._review_cover_host(m._review_cover_module(), c.root), c.g("rev-parse", "HEAD:a.py")
    want = host.sizes([oid], None), host.blobs([oid], None, None)
    check("S1 前置:批次問得到大小與內容", want[0] and want[0][0] == len(want[1][0]) > 0, str(want)[:200])
    with _cov_env(GIT_DIR="/nope", GIT_OBJECT_DIRECTORY="/nope"):
        check("S1 批次問大小、讀內容也不看外面的 GIT_ 變數", (host.sizes([oid], None), host.blobs([oid], None, None)) == want, "")
    for name, more, attr in rows:
        info.write_text(attr or "", encoding="utf-8")
        with _cov_env(**more):
            got = _cov_mat(m, c.root, main, seen)
            loose = _cov_mat(m, c.root, main, seen, box=False) if attr is not None else None
        check(f"S1 換{name} → 一字不差", got == raw, str(got)[:300])
        check(f"S1 換{name} → 沒隔離的話會變(這一列有考到)", attr is None or loose != plain, "")
    for lang in ("C", "C.UTF-8"):      # 自訂的函式標頭式子會跟著語系走,兩個一起換才考得到
        with _cov_env(LC_ALL=lang, HOME=str(home)):
            check(f"S1 自訂函式標頭加語系 {lang} → 一字不差", _cov_mat(m, c.root, main, seen) == raw, "")
    info.write_text("*.py binary\n", encoding="utf-8")
    with _cov_env(HOME=str(home), XDG_CONFIG_HOME=str(home), LC_ALL="C.UTF-8", GIT_CONFIG_SYSTEM=str(home / ".gitconfig")):
        check("S1 全部一起換 → 之前記的帳照算", c.files() == "seen", str(c.judge()))
    shutil.rmtree(home)


@_cov_on
def t_cover_freeze_ignores_committed_settings():
    """[S1] 提交進專案的屬性檔與子模組設定不影響別的檔怎麼印。應抓到:組樹用的索引放在 git 會去讀的地方,專案自己的設定從那裡漏進來。"""
    c, seen, main = _cov_rich()
    m = c.m
    raw = _cov_mat(m, c.root, main, seen)
    c.w(".gitattributes", "*.py diff=python merge=union conflict-marker-size=20\n* binary\n")
    c.w(".gitmodules", "[submodule \"sub\"]\n\tpath = sub\n\turl = ../sub\n\tignore = all\n")
    c.g("add", ".gitattributes", ".gitmodules")
    c.g("commit", "-q", "-m", "提交進去的屬性檔與子模組設定")

    def parts(raw):
        return [x for x in raw.split(b"\ndiff --git ")[1:] if not x.startswith((b"a/.gitattributes ", b"a/.gitmodules "))]
    got = _cov_mat(m, c.root, main, seen)
    check("S1 提交屬性檔與子模組設定 → 別的檔一字不差,連子模組與函式標頭都一樣", isinstance(got, bytes) and parts(got) == parts(raw) != [], str(got)[:300])
    check("S1 提交的屬性檔自己有印", isinstance(got, bytes) and b"+*.py diff=python" in got and b"+\tignore = all" in got, "")
    c.look()
    c.g("update-index", "--cacheinfo", f"160000,{main},sub")
    c.g("commit", "-q", "-m", "子模組換一版")
    check("S1 子模組設成忽略變動,看過之後換一版 → 照樣列出來", c.files() == ["sub"], str(c.judge()))


def _cov_dot(root):
    """.git 裡每個檔的指紋:產材料前後要一樣。"""
    import hashlib as _h
    top = Path(subprocess.run(["git", "-C", str(root), "rev-parse", "--absolute-git-dir"], capture_output=True, text=True).stdout.strip())
    return {str(x.relative_to(top)): _h.sha256(x.read_bytes()).hexdigest() for x in top.rglob("*") if x.is_file()}


@_cov_on
def t_cover_freeze_any_clone():
    """[S44] 換一種複本(共用物件庫、共用再共用、另開的工作區、子模組、路徑帶引號與換行、設過取代物件或嫁接歷史)重新產生,一字不差,原專案的 .git 一個檔都沒動。"""
    c, seen, main = _cov_rich()
    m = c.m
    top = Path(tempfile.mkdtemp(prefix="gctl-cover-clones-"))

    def git(*a, at=None, **k):
        return subprocess.run(["git", *(["-C", str(at)] if at else []), *a], check=True, capture_output=True, text=True, **k).stdout.strip()
    before = _cov_dot(c.root)
    for frm in (None, seen):
        raw = _cov_mat(m, c.root, main, frm)
        check("S44 前置:產得出材料", isinstance(raw, bytes), str(raw)[:300])
        check("S44 原專案的 .git 沒有被寫", _cov_dot(c.root) == before, "")
    git("clone", "-q", "--shared", "--no-checkout", str(c.root), str(top / "s1"))
    git("clone", "-q", "--shared", "--no-checkout", str(top / "s1"), str(top / "s2"))
    odd = top / '怪 "名\\字\n換行'
    shutil.copytree(c.root, odd)
    git("init", "-q", str(top / "sup"))
    git("-c", "protocol.file.allow=always", "submodule", "add", "-q", "--", str(c.root), "sub", at=top / "sup")
    for d in ("rep", "graft"):
        shutil.copytree(c.root, top / d)
    who = {**_os_mod.environ, **{f"GIT_{x}_{y}": "t" for x in ("AUTHOR", "COMMITTER") for y in ("NAME", "EMAIL")}}
    git("replace", seen, git("commit-tree", main + "^{tree}", "-m", "假的", at=top / "rep", env=who), at=top / "rep")
    git("replace", "HEAD:a.py", "HEAD:cp.py", at=top / "rep")
    (top / "graft/.git/info").mkdir(exist_ok=True)
    (top / "graft/.git/info/grafts").write_text(f"{c.head()} {main}\n{main}\n", encoding="utf-8")
    git("worktree", "add", "-q", "--detach", str(top / "wt"), "HEAD", at=c.root)
    git("worktree", "add", "-q", "--detach", str(top / "wt2"), "HEAD", at=odd)
    check("S44 前置:git 印的物件庫位置真的帶換行", "\n" in git("rev-parse", "--git-path", "objects", at=top / "wt2"), "")
    for name, d in (("共用物件庫", top / "s1"), ("共用再共用", top / "s2"), ("路徑帶引號、反斜線與換行", odd), ("子模組", top / "sup/sub"),
                    ("取代物件", top / "rep"), ("嫁接歷史", top / "graft"), ("另開的工作區", top / "wt"), ("從路徑帶換行的專案另開的工作區", top / "wt2")):
        got = _cov_mat(m, d, main, seen)
        check(f"S44 {name} → 一字不差", got == raw, str(got)[:300])
    with _cov_env(GIT_DEFAULT_HASH="sha256"):
        n, n_seen, n_main = _cov_rich()
    got = _cov_mat(m, n.root, n_main, n_seen)
    check("S44 較新的編號格式 → 照樣產得出來", isinstance(got, bytes) and len(n_main) == 64 and got.count(b"\n") == raw.count(b"\n"), str(got)[:300])
    shutil.rmtree(top)


def _cov_tattle(c, kind="blob:none", checkout=True):
    """部分複製一份,遠端是「一被連就留記號」的假遠端(接上去照樣拿得到內容)→ (複本, 記號檔, 補齊那一步)。審查帳與卷證一起帶過去。"""
    top = Path(tempfile.mkdtemp(prefix="gctl-cover-lazy-")).resolve()
    up, d, mark, tool = top / "up.git", top / "d", top / "connected", top / "upload-pack"
    shutil.copytree(c.root / ".git", up)
    env = {k: v for k, v in _os_mod.environ.items() if not k.startswith("GIT_")}

    def g(*a, at=d):
        return subprocess.run(["git", "-C", str(at), *a], check=True, capture_output=True, text=True, env=env)
    for k in ("allowFilter", "allowAnySHA1InWant"):
        g("config", "uploadpack." + k, "true", at=up)
    g("symbolic-ref", "HEAD", "refs/heads/main", at=up)      # 遠端的主線是 main
    subprocess.run(["git", "clone", "-q", "-b", "feat", "--filter=" + kind, *([] if checkout else ["--no-checkout"]), "file://" + str(up), str(d)], check=True, capture_output=True, env=env)
    tool.write_text(f"#!/bin/sh\necho x >> '{mark}'\nexec git-upload-pack \"$@\"\n")
    tool.chmod(0o755)
    g("config", "remote.origin.uploadpack", str(tool))
    for x in ("docs", "governance"):
        if (c.root / x).is_dir():
            shutil.copytree(c.root / x, d / x, dirs_exist_ok=True)

    def alone():
        g("update-ref", "-d", "refs/remotes/origin/feat")      # 這條分支還沒推上去

    def refill():
        g("fetch", "-q", "--refetch", "--no-filter", "origin")
        alone()
    alone()
    return d, mark, refill


def _cov_real(root, *a):
    """照使用者的樣子另開一個行程跑 lumos:入口的防護只有這樣才在。"""
    env = {k: v for k, v in _os_mod.environ.items() if not k.startswith("GIT_")}
    return subprocess.run([sys.executable, GRAPHCTL, *a], cwd=root, capture_output=True, text=True, env=env, stdin=subprocess.DEVNULL)


def _cov_pass_real(c, d):
    """在 d 真的跑一次記通過;「新增告警與表態」那兩道換成放行,它們自己也會讀舊版內容,不換就分不出是誰擋的。"""
    _clp_verdict(d, c.loop, [x for x in c.ledger.read_text(encoding="utf-8").splitlines() if x], rnd=c.rows[-1]["round"])
    env = {k: v for k, v in _os_mod.environ.items() if not k.startswith("GIT_")}
    code = ("import sys, types; from pathlib import Path; p = Path(sys.argv[1]); m = types.ModuleType('__main__'); m.__file__ = str(p); sys.argv = [str(p), *sys.argv[2:]]\n"
            "src = p.read_text(encoding='utf-8'); cut = src.rindex('if __name__ == ')\n"
            f"exec(compile(src[:cut], str(p), 'exec'), m.__dict__); m._codeloop_pass_mech = lambda *_a: (True, {c.tier!r}); exec(compile(src[cut:], str(p), 'exec'), m.__dict__)")
    return subprocess.run([sys.executable, "-c", code, GRAPHCTL, "code-loop", "pass", "--note", "n", "--loop", c.loop, "--repo", str(d)], cwd=d, capture_output=True, text=True, env=env,
                          stdin=subprocess.DEVNULL)


def _cov_connected(mark):
    n = len(mark.read_text().splitlines()) if mark.exists() else 0
    mark.unlink(missing_ok=True)
    return n


def _cov_left(d):
    """記通過留下的東西:治理帳的通過紀錄與本機記號。"""
    import json as _j
    gov = [_j.loads(x) for p in (d / "docs").rglob("*.jsonl") for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
    here = d / "governance" / "code-loop"
    return [e for e in gov if e.get("gate") == "code-loop" and e.get("kind") == "passed"], sorted(p.name for p in here.rglob("*") if p.is_file()) if here.is_dir() else []


@_cov_on
def t_cover_freeze_missing_stops():
    """[S45] 內容「用到才抓」的複本缺內容 → 停下講明沒查成、不寫檔、一次都不連遠端;人補齊之後再凍,跟完整的那份一字不差。本來就壞掉、只抓最近歷史的一樣判不出。
    應抓到:改回自己去抓 → 假遠端留下記號;少了改名要比的那一支,git 不會講、材料就少認一個改名。"""
    c, seen, main = _cov_rich()
    m = c.m
    top = Path(tempfile.mkdtemp(prefix="gctl-cover-gone-"))

    def clone(name, *a):
        subprocess.run(["git", "clone", "-q", "--no-checkout", *a, "file://" + str(c.root), str(top / name)], check=True, capture_output=True)
        return top / name
    want = {}
    for frm in ((), ("--from", seen)):
        r = _cov_real(c.root, "code-loop", "freeze", "--out", "governance/review-reports/q/full.patch", *frm)
        want[frm] = (c.root / "governance/review-reports/q/full.patch").read_bytes() if r.returncode == 0 else r.stderr
        (c.root / "governance/review-reports/q/full.patch").unlink(missing_ok=True)
        check(f"S45 前置:完整的那份凍得成 {frm[:1]}", isinstance(want[frm], bytes), want[frm] if isinstance(want[frm], str) else "")
    for kind in ("blob:none", "tree:0"):
        d, mark, refill = _cov_tattle(c, kind, checkout=False)
        fired = top / "fired"
        hook = d / ".git/hooks/reference-transaction"      # git 想補抓時照樣會叫它
        hook.parent.mkdir(exist_ok=True)
        hook.write_text(f"#!/bin/sh\necho x >> '{fired}'\n")
        hook.chmod(0o755)
        for frm in want:
            r = _cov_real(d, "code-loop", "freeze", "--out", "governance/review-reports/q/x.patch", *frm)
            check(f"S45 {kind} {frm[:1]} → 停下、講明沒查成", r.returncode == 2 and "沒查成:[缺物件]" in r.stderr and "部分複製" in r.stderr, f"{r.returncode} {r.stderr[-700:]}")
            check(f"S45 {kind} {frm[:1]} → 不寫檔", not list(d.glob("governance/review-reports/q/x*.patch")), "")
            check(f"S45 {kind} {frm[:1]} → 一次都沒連遠端", (n := _cov_connected(mark)) == 0, n)
        check(f"S45 {kind} 不跑原專案自己的掛鉤", not fired.exists(), "")
        refill()
        check(f"S45 前置:{kind} 假遠端真的會留記號、那支掛鉤平常真的會跑", _cov_connected(mark) > 0 and fired.exists(), "")
        fired.unlink()
        for frm in want:
            r = _cov_real(d, "code-loop", "freeze", "--out", "governance/review-reports/q/x.patch", *frm)
            got = (d / "governance/review-reports/q/x.patch").read_bytes() if (d / "governance/review-reports/q/x.patch").exists() else r.stderr
            check(f"S45 {kind} {frm[:1]} 補齊後 → 一字不差、沒連遠端", got == want[frm] and _cov_connected(mark) == 0, str(got)[-300:])
            (d / "governance/review-reports/q/x.patch").unlink(missing_ok=True)
        shutil.rmtree(d.parent)
    d, mark, _refill = _cov_tattle(_Cov(), checkout=False)      # 材料用得到的都在,只有看工作目錄狀態那一步缺
    g = lambda *a: subprocess.run(["git", "-C", str(d), *a], check=True, capture_output=True, text=True, env={k: v for k, v in _os_mod.environ.items() if not k.startswith("GIT_")}).stdout
    g("diff", "origin/main", "HEAD")
    g("read-tree", "HEAD")
    blob = subprocess.run(["git", "-C", str(d), "hash-object", "-w", "--stdin"], input="A = 1\n" + "# x\n" * 30 + "B = 3\n", capture_output=True, text=True, check=True).stdout.strip()
    g("update-index", "--force-remove", "other.py")
    g("update-index", "--add", "--cacheinfo", f"100644,{blob},moved.py")
    _cov_connected(mark)
    r = _cov_real(d, "code-loop", "freeze", "--out", "governance/review-reports/q/x.patch")
    check("S45 看工作目錄那一步才缺 → 一樣不寫檔、沒連遠端", r.returncode == 2 and "沒查成:[缺物件]" in r.stderr and not list(d.glob("governance/review-reports/q/x*.patch")) and _cov_connected(mark) == 0,
          f"{r.returncode} {r.stdout[-300:]} {r.stderr[-500:]}")
    shutil.rmtree(d.parent)
    d, _mark, _refill = _cov_tattle(c, checkout=False)      # 部分複製裡壞的是別的:照講 git 的訊息,不說成缺內容
    mod = m._review_cover_module()
    host = m._review_cover_host(mod, d)
    seen_calls = []
    real, m._git_missing_seen, ask, m._lens_git_dl = m._git_missing_seen, lambda: {}, m._lens_git_dl, lambda *a, **k: (seen_calls.append(a), ask(*a, **k) if "config" in a else None)[1]
    try:
        check("S45 部分複製、git 沒有想補抓 → 不說成缺內容(也真的問過那一次)", host.missing(None, oids=[main]) == "" and any("cat-file" in a for a in seen_calls), str(seen_calls)[-200:])
        m._git_missing_seen = lambda: {"x": "origin"}
        check("S45 部分複製、git 想補抓 → 說是缺內容", "部分複製" in host.missing(None, oids=[main]), "")
    finally:
        m._git_missing_seen, m._lens_git_dl = real, ask
    shutil.rmtree(d.parent)
    check("S45 只抓最近歷史 → 判不出", _cov_mat(m, clone("shallow", "--depth=2", "--no-single-branch"), main, seen)[0] == "shallow", "")
    for f, why in (("ren.py", "認改名要用的"), ("a.py", "合併要用的")):
        d = top / f
        shutil.copytree(c.root, d)
        oid = c.g("rev-parse", f"{main}:{f}")
        (d / ".git/objects" / oid[:2] / oid[2:]).unlink()
        got = _cov_mat(m, d, main, seen)
        check(f"S45 {why}那份內容不見了 → 判不出、點名是哪一份", got[0] == "lost" and oid[:12] in got[1], str(got)[:300])
    subprocess.run(["git", "-C", str(d), "checkout", "-q", "feat"], capture_output=True)
    r = run_inproc("code-loop", "freeze", "--out", "x.patch", "--from", seen, cwd=str(d))
    check("S45 本來就壞掉:指令擋下、講怎麼補、不寫檔", r.returncode == 2 and "重新 clone" in r.stderr and not (d / "x.patch").exists(), f"{r.returncode} {r.stderr[-300:]}")
    shutil.rmtree(top)


def _cov_old_edit(tier):
    """審過、沒再改的一個迴圈,主線那一側的舊內容要讀才算得出「審過的內容」。"""
    c = _Cov(tier)
    if tier == "high":      # 分級也要真的判成高風險,推送檢查才會要通過紀錄
        c.main(lambda: c.w(".lumos/risk-paths.json", '{"paths": ["app.py"]}\n'))
    c.look()
    c.c("卷證")
    return c


@_cov_on
def t_cover_pass_missing_fails():
    """[S45] 缺內容時記通過 → 失敗,治理帳與本機記號都不留,也沒連遠端;沒有治理帳的專案(只留本機記號)一樣。補齊後照常記得過。
    應抓到:算不出「審過的內容」只提醒、照樣留下通過紀錄。"""
    for tier in ("standard", "high"):
        c = _cov_old_edit(tier)
        d, mark, refill = _cov_tattle(c)
        r = _cov_pass_real(c, d)
        check(f"S45 {tier} 記通過 → 失敗、講明沒查成", r.returncode == 2 and "沒查成:[缺物件]" in r.stderr and "審查通過" not in r.stdout, f"{r.returncode} {r.stdout[-300:]} {r.stderr[-900:]}")
        check(f"S45 {tier} → 沒留通過紀錄", _cov_left(d) == ([], []), _cov_left(d))
        check(f"S45 {tier} → 一次都沒連遠端", (n := _cov_connected(mark)) == 0, n)
        refill()
        _cov_connected(mark)
        r = _cov_pass_real(c, d)
        check(f"S45 {tier} 補齊後 → 記得過、留得下紀錄、沒連遠端", r.returncode == 0 and len(_cov_left(d)[0]) == 1 and _cov_connected(mark) == 0, f"{r.returncode} {r.stderr[-700:]}")
        shutil.rmtree(d.parent)
    c = _Cov()
    shutil.rmtree(c.docs)
    c.c("沒有圖譜與治理帳的專案")
    d, mark, refill = _cov_tattle(c)
    for full in (False, True):
        if full:
            refill()
            _cov_connected(mark)
        r = _cov_real(d, "code-loop", "pass", "--note", "n", "--repo", str(d))
        check(f"S45 只留本機記號的專案 {'補齊後照常留' if full else '缺內容 → 不留'}", (r.returncode == 0, bool(_cov_left(d)[1])) == (full, full) and _cov_connected(mark) == 0,
              f"{r.returncode} {_cov_left(d)} {r.stdout[-300:]} {r.stderr[-700:]}")
    shutil.rmtree(d.parent)


@_cov_on
def t_cover_push_missing_blocked():
    """[S45] 缺內容時記通過失敗之後去推 → 推送檢查擋下,不因為沒查成而放行,也沒連遠端;補齊、記過通過才放行。"""
    c = _cov_old_edit("high")
    d, mark, refill = _cov_tattle(c)
    _cov_pass_real(c, d)
    r = _cov_real(d, "code-loop", "check", "--repo", str(d))
    check("S45 推送檢查 → 擋下(推送前掛鉤只認 1)", r.returncode == 1 and "可以推" not in r.stdout, f"{r.returncode} {r.stdout[-400:]} {r.stderr[-500:]}")
    check("S45 推送檢查 → 一次都沒連遠端", (n := _cov_connected(mark)) == 0, n)
    refill()
    r = _cov_real(d, "code-loop", "check", "--repo", str(d))
    check("S45 補齊但還沒記過通過 → 照擋:前面失敗那次沒留下能用的紀錄", r.returncode == 1 and "沒查成" not in r.stdout + r.stderr, f"{r.returncode} {r.stdout[-400:]} {r.stderr[-300:]}")
    _cov_pass_real(c, d)
    r = _cov_real(d, "code-loop", "check", "--repo", str(d))
    check("S45 前置:推送檢查判成高風險", "tier=high" in r.stdout, r.stdout[-400:])
    check("S45 補齊並記過通過 → 放行", r.returncode == 0 and "可以推" in r.stdout, f"{r.returncode} {r.stdout[-400:]} {r.stderr[-500:]}")
    shutil.rmtree(d.parent)



@_cov_on
def t_cover_freeze_box_is_removed():
    """[S46] 隔離用的暫存目錄:做完、做到一半出事都刪;被強殺留下的,下次凍結清掉放很久的那種,別人剛建的不碰。"""
    import gc
    c = _Cov()
    m = c.m
    mod = m._review_cover_module()
    main = c.g("rev-parse", "main")
    tmp, keep = Path(tempfile.mkdtemp(prefix="gctl-cover-tmp-")).resolve(), tempfile.tempdir
    old, fresh = tmp / (m._REVIEW_COVER_BOX + "old"), tmp / (m._REVIEW_COVER_BOX + "fresh")
    for d in (old, fresh):
        (d / ".git").mkdir(parents=True)
    _os_mod.utime(old, (1, 1))
    tempfile.tempdir = str(tmp)
    try:
        host = m._review_cover_host(mod, c.root)
        tree = mod.Tree(host)
        tree.material([main], None, c.head())
        check("S46 用的時候在、舊的清掉、剛建的留著", len(list(tmp.iterdir())) == 2 and fresh.is_dir() and not old.exists(), str(list(tmp.iterdir())))
        del host, tree
        gc.collect()
        check("S46 做完就刪", list(tmp.iterdir()) == [fresh], str(list(tmp.iterdir())))
        code = ("import importlib.machinery as a, importlib.util as b, sys\n"
                f"s = b.spec_from_loader('lm', a.SourceFileLoader('lm', {str(GRAPHCTL)!r})); m = b.module_from_spec(s); sys.modules['lm'] = m; s.loader.exec_module(m)\n"
                f"h = m._review_cover_host(m._review_cover_module(), {str(c.root)!r}); h.git('rev-parse', {main!r}); print('有' if len(list(__import__('pathlib').Path({str(tmp)!r}).iterdir())) == 2 else '沒有')\n"
                "raise KeyboardInterrupt")
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env={**_os_mod.environ, "TMPDIR": str(tmp)})
        check("S46 跑到一半按中斷也刪", "有" in r.stdout and "KeyboardInterrupt" in r.stderr and list(tmp.iterdir()) == [fresh], (r.stdout + r.stderr)[-300:])
    finally:
        tempfile.tempdir = keep
    shutil.rmtree(tmp)


@_cov_on
def t_cover_freeze_sweep_spares_worktrees():
    """[S46] 清舊的隔離目錄時不對原專案下任何清理指令。應抓到:另開的工作區資料夾剛好不在(隨身碟沒掛),它的登記被清掉,已加入沒提交的內容跟著不見。"""
    c = _Cov()
    m = c.m
    top, keep = Path(tempfile.mkdtemp(prefix="gctl-cover-away-")).resolve(), tempfile.tempdir
    side, away, tmp, other = top / "side", top / "away", top / "tmp", top / "other"
    c.g("worktree", "add", "-q", "--detach", str(side))
    (side / "z.py").write_text("沒提交的\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(side), "add", "z.py"], check=True)
    side.rename(away)
    other.mkdir()
    (other / "x").write_text("別人的", encoding="utf-8")
    old, link = tmp / (m._REVIEW_COVER_BOX + "old"), tmp / (m._REVIEW_COVER_BOX + "link")
    (old / ".git").mkdir(parents=True)
    _os_mod.utime(old, (1, 1))
    _os_mod.utime(other, (1, 1))
    link.symlink_to(other)
    before = _cov_dot(c.root)
    check("S46 前置:原專案登記著那個不在的工作區", any(k.startswith("worktrees/side/index") for k in before), str(sorted(before))[:300])
    tempfile.tempdir = str(tmp)
    try:
        r = run_inproc("code-loop", "freeze", "--out", "governance/review-reports/code-x/x.patch", cwd=str(c.root))
    finally:
        tempfile.tempdir = keep
    check("S46 前置:材料寫好、舊的隔離目錄真的清掉了", r.returncode == 0 and not old.exists(), f"{r.returncode} {(r.stdout + r.stderr)[-300:]}")
    after = _cov_dot(c.root)
    after.pop("lumos-evidence.reading", None)      # lumos 每道讀卷證的指令都會放的記號檔,不是 git 的資料
    check("S46 原專案的 git 資料前後一字不差", after == before, str(sorted(set(before) ^ set(after)))[:300])
    away.rename(side)
    got = subprocess.run(["git", "-C", str(side), "status", "--short"], capture_output=True, text=True)
    check("S46 工作區放回來,已加入沒提交的內容還在", got.stdout == "A  z.py\n", got.stdout + got.stderr)
    check("S46 名字像隔離目錄的捷徑不跟過去刪", (other / "x").is_file() and link.is_symlink(), "")
    shutil.rmtree(top)


@_cov_on
def t_cover_freeze_binary_becomes_submodule():
    """[S7] 二進位檔換成子模組(或反過來):子模組那一邊是別的專案的提交編號,這裡的物件庫本來就沒有,不算少了內容;兩個方向都印得出來。"""
    far = "1" * 40
    for name, body in (("看不懂的", b"a\0b\xff\xfe\xfd" * 9), ("圖檔", b"\x89PNG\r\n\x1a\n" + b"\0\xff" * 40), ("程式檔", b"x = 1\0\n")):
        c = _Cov()
        f = "tool.py" if name == "程式檔" else "tool.bin"
        c.main(lambda: c.w(f, body))
        main = c.g("rev-parse", "main")
        had = c.head()
        c.g("rm", "-q", f)
        c.g("update-index", "--add", "--cacheinfo", f"160000,{far},{f}")
        c.g("commit", "-qm", "換成子模組")
        sub = c.head()
        check(f"S7 前置:{name},子模組的提交不在這個專案裡", subprocess.run(["git", "-C", str(c.root), "cat-file", "-e", far], capture_output=True).returncode != 0, "")
        got = _cov_mat(c.m, c.root, main, had)
        check(f"S7 {name}換成子模組 → 印得出新的指標,只印一次", isinstance(got, bytes) and got.count(b"+Subproject commit " + far.encode()) == 1, str(got)[-400:])
        check(f"S7 {name}換成子模組 → {'舊版也印得出來' if name == '程式檔' else '舊版沒印,寫一行'}", isinstance(got, bytes) and ("沒有印全".encode() in got) == (name != "程式檔") and (b"-x = 1" in got) == (name == "程式檔"), str(got)[-400:])
        c.g("rm", "-q", "--cached", f)
        c.w(f, body)
        c.c("換回來")
        got = _cov_mat(c.m, c.root, main, sub)
        check(f"S7 子模組換回{name} → 印得出舊的指標,只印一次", isinstance(got, bytes) and got.count(b"-Subproject commit " + far.encode()) == 1, str(got)[-400:])
        check(f"S7 子模組換回{name} → {'新的程式印得出來' if name == '程式檔' else '新版沒印,寫一行'}", isinstance(got, bytes) and ("沒有印全".encode() in got) == (name != "程式檔") and (b"+x = 1" in got) == (name == "程式檔"), str(got)[-400:])


@_cov_on
def t_cover_freeze_clash_batch():
    """[S34] 撞到又合不出內容的檔變多,git 不會跟著一支一支跑;跑到哪一步逾時都判不出、講明原因。應抓到:兩百支要一分鐘,再多就超過時間上限。"""
    def calls(n, stop=0):
        c = _Cov()
        c.main(lambda: [c.w(f"d/f{i}.py", f"v = {i}\n") for i in range(n)])
        for i in range(n):
            c.w(f"d/f{i}.py", f"v = {i}\nmine\n")
        c.c()
        seen = c.head()
        c.main(lambda: c.g("rm", "-rq", "d"), merge=False)
        c.g("merge", "-q", "main", ok=False)
        c.c("merge")
        mod = c.m._review_cover_module()
        host = c.m._review_cover_host(mod, c.root)
        real, count = host.git, []

        def git(*a, **k):
            count.append(a)
            return None if len(count) == stop else real(*a, **k)
        host.git = git
        tree = mod.Tree(host)
        out = []
        for at in range(1, 99) if stop else (0,):
            stop, count[:] = at, []
            tree = mod.Tree(host)
            try:
                text = tree.material([c.g("rev-parse", "main")], seen, c.head())[0]
                out.append(("印了", len(count), text.count(b"\n+mine")))
                break
            except mod.Stop as e:
                out.append((e.code, e.detail))
        return out
    few, many = calls(2)[0], calls(40)[0]
    check("S34 檔變多,git 次數不變,每支都印", few[1] == many[1] and (few[2], many[2]) == (2, 40), f"{few} {many}")
    steps = calls(2, stop=1)
    check("S34 哪一步逾時都是判不出、講得出是哪個指令", len(steps) == few[1] + 1 and all(x[0] == "timeout" and x[1].startswith("git ") for x in steps[:-1]), str(steps))


@_cov_on
def t_cover_freeze_file_becomes_folder():
    """[S7] 檔案換成同名資料夾(或反過來)時,資料夾裡的大二進位不倒進材料、每支只印一次。應抓到:點名一支檔,連同名資料夾底下的一起印。"""
    import random
    big, big2 = random.Random(4).randbytes(3 << 20), random.Random(5).randbytes(3 << 20)
    c = _Cov()

    def base():
        c.w("lib", "old_lib\n")
        c.w("pack/big.bin", big)
        c.w("pack/p.py", "old_pack\n")
    c.main(base)
    (c.root / "lib").unlink()
    c.w("lib/big.bin", big2)
    c.w("lib/x.py", "new_x\n")
    shutil.rmtree(c.root / "pack")
    c.w("pack", "new_pack\n")
    c.c()
    r, p = c.freeze()
    _cov_ok("S7 檔案換成資料夾", r)
    t = p.read_bytes()
    heads = [x for x in t.splitlines() if x.startswith(b"diff --git ")]
    check("S7 大二進位沒有倒進材料", len(t) < 60_000, str(len(t)))
    check("S7 每支只印一次", len(heads) == len(set(heads)) == 7, str(heads))
    for want in (b"-old_lib", b"+new_x", b"-old_pack", b"+new_pack"):
        check(f"S7 看得到 {want.decode()}", want in t, "")
    c.look()
    check("S7 檔案換成資料夾 → 判定照常", c.files() == "seen", str(c.judge()))


@_cov_on
def t_cover_freeze_odd_index_settings():
    """[S7] 使用者的 git 設定把索引檔拆開存又不寫指紋、檔名帶特殊字元、子模組:材料照印,不在 .git 留檔;組不出來就停。應抓到:設定讓組出來的樹是空的,材料默默少印。"""
    c = _Cov()
    oid = c.g("rev-parse", "HEAD:run.sh")
    names = ("Cc.py", "cc.py", ":(x).py", "st*r.py", "[a].py", "-d.py", "git~1")
    for f in names:
        c.g("-c", "core.protectNTFS=false", "update-index", "--add", "--cacheinfo", f"100644,{oid},{f}")
    c.g("-c", "core.protectNTFS=false", "update-index", "--add", "--cacheinfo", f"160000,{c.head()},sub")
    c.g("-c", "core.protectNTFS=false", "commit", "-q", "-m", "odd")
    for k in ("core.splitIndex", "index.skipHash"):
        c.g("config", k, "true")
    import types
    mod = c.m._review_cover_module()
    host = c.m._review_cover_host(mod, c.root)
    before = sorted(x.name for x in (c.root / ".git").iterdir())
    mod.freeze(mod.Tree(host))
    after = sorted(x.name for x in (c.root / ".git").iterdir())
    r, p = c.freeze()
    _cov_ok("S7 索引設定", r)
    heads = [x for x in p.read_text(encoding="utf-8").splitlines() if x.startswith("diff --git ")]
    check("S7 每支都印", len(heads) == len(names) + 2 and all(any(x.endswith(f" b/{f}") for x in heads) for f in (*names, "sub", "app.py")), str(heads))
    check("S7 產生材料沒有在 .git 留檔", after == before, str(set(after) - set(before)))
    real = host.git
    row, first = f"100644 {oid}\textra.py\0".encode(), []      # 只多放在一邊:兩邊都多放同一支的話,比不出差異也印不出來
    for kind, change in (("一支都沒放", lambda d: b""), ("少放一支", lambda d: d.split(b"\0", 1)[1]), ("多放一支", lambda d: d if first.append(d) or len(first) > 1 else row + d)):
        host.git = lambda *a, change=change, **k: real(*a, **{**k, "data": change(k["data"])}) if "update-index" in a else real(*a, **k)
        try:
            mod.freeze(mod.Tree(host))
            got = "照印"
        except (mod.Stop, mod.Refuse) as e:
            got = getattr(e, "code", "refuse")
        check(f"S7 組樹時{kind} → 判不出,不照印", got == "git", got)
    c = _Cov()
    c.w(".gitmodules", "x\n")
    c.c()
    c.g("branch", "-f", "main", "HEAD")
    link = subprocess.run(["git", "-C", str(c.root), "hash-object", "-w", "--stdin"], input=b"evil", capture_output=True).stdout.decode().strip()
    tree = subprocess.run(["git", "-C", str(c.root), "mktree"], input=c.g("ls-tree", "HEAD").replace("100644 blob " + c.g("rev-parse", "HEAD:.gitmodules"), "120000 blob " + link).encode() + b"\n", capture_output=True).stdout.decode().strip()
    c.g("update-ref", "refs/heads/feat", c.g("commit-tree", tree, "-p", "HEAD", "-m", "x"))
    r = c.freeze()[0]
    check("S7 只有一邊被 git 拒收 → 判不出、講明是哪支檔", r.returncode == 2 and ".gitmodules" in r.stderr, f"{r.returncode} {r.stderr[-300:]}")
    host.git = lambda *a, **k: types.SimpleNamespace(returncode=128, stdout=b"", stderr=b"disk full") if "write-tree" in a else real(*a, **k)
    try:
        mod.freeze(mod.Tree(host))
        got = ""
    except mod.Stop as e:
        got = e.detail
    check("S7 寫不進去時講得出是哪一步", got.startswith("git write-tree:"), got)


@_cov_on
def t_cover_freeze_prints_every_judged_file():
    """[S41] 判定要看的檔,材料一定印得出來,不管檔名多像紀錄。應抓到:用樣式或資料夾開頭排除,把同名資料夾裡的程式一起扣掉。"""
    c = _Cov()
    c.main(lambda: c.w("docs/.usage-log.jsonl", "{}\n"))
    (c.root / "docs/.usage-log.jsonl").unlink()      # 帳本檔換成同名的資料夾
    names = [f"{x.replace('*', 'k')}/evil.py" for x in c.m._REVIEW_COVER_RECORDS if not (c.root / x).is_file()]
    check("S41 前置:夠多種", len(names) >= 5, str(names))
    for f in names:
        c.w(f, "steal()\n")
    c.c()
    r, p = c.freeze()
    _cov_ok("S41 凍結", r)
    heads = {x.split(" b/")[-1] for x in p.read_text(encoding="utf-8").splitlines() if x.startswith("diff --git ")}
    check("S41 紀錄同名資料夾裡的程式都印", set(names) <= heads, str(set(names) - heads))
    c = _Cov()
    c.look()
    seen = c.head()
    c.w(names[-2], "steal()\n")
    c.c()
    check("S41 看過之後才加 → 列出來", c.files() == [names[-2]], str(c.judge()))
    r, p = c.freeze("--from", seen)
    check("S41 看過之後才加 → 補看凍得出來", r.returncode == 0 and b"steal()" in p.read_bytes(), r.stderr[-300:])
    c = _Cov()
    for i in range(7):
        c.w(f"old/f{i}.py", f"a = {i}\n" * 9)
    c.main(lambda: None)
    c.c("加檔")
    c.g("branch", "-f", "main", "HEAD")
    c.g("mv", "old", "new")
    c.c("搬資料夾")
    t = c.freeze()[1].read_bytes()
    check("S41 改名的檔印成改名", t.count(b"rename from ") == 7, t[:400].decode())
    c = _Cov()
    for i in range(600):      # 改到的檔很多:指令長度不可以跟著長,Windows 一行只收三萬多字
        c.w(f"many/{'d' * 60}/f{i}.py", f"v = {i}\n")
    c.c()
    mod, sizes = c.m._review_cover_module(), []
    host = c.m._review_cover_host(mod, c.root)
    real = host.git
    host.git = lambda *a, **k: (sizes.append(sum(len(x) + 1 for x in a)), real(*a, **k))[1]
    t = mod.freeze(mod.Tree(host))[0]
    check("S41 六百支都印", t.count(b"diff --git ") == 601, str(t.count(b"diff --git ")))
    check("S41 指令不隨檔數變長", max(sizes) < 4000, str(max(sizes)))


@_cov_on
def t_cover_freeze_skips_records():
    """[S41] 工具自己寫的帳本與判定檔不印進材料,同一個資料夾裡的程式檔、人判讀的紀錄照印;不印的一定是判定也略過的。"""
    c = _Cov()
    m = c.m
    quiet = [x.replace("*", "k") for x in m._REVIEW_COVER_RECORDS]
    loud = ["docs/.ledger/k/evil.py", "governance/replay/k/run.py", "governance/reread-verdicts/a.json", "docs/.ledger/k/deep/x.jsonl"]
    for f in (*quiet, *loud):
        c.w(f, "一行紀錄\n")
    c.c()
    r, p = c.freeze()
    _cov_ok("S41 凍結", r)
    heads = {x.split(" b/")[-1] for x in p.read_text(encoding="utf-8").splitlines() if x.startswith("diff --git ")}
    check("S41 紀錄不印、其他照印", heads == {"app.py", *loud}, str(sorted(heads)))
    for kind in ("捷徑", "可執行檔"):      # 判定說要看的,材料就要印:只看檔名像紀錄就不印的話,補看永遠看不到它
        d = _Cov()
        d.look()
        rel = "docs/.ledger/k/y.jsonl"
        if kind == "捷徑":
            (d.root / rel).parent.mkdir(parents=True, exist_ok=True)
            (d.root / rel).symlink_to("../../../run.sh")
        else:
            d.w(rel, "#!/bin/sh\nrun_all\n")
            (d.root / rel).chmod(0o755)
        seen = d.g("rev-parse", "HEAD")
        d.c()
        check(f"S41 紀錄檔名的{kind} → 判定列出來", d.files() == [rel], str(d.judge()))
        r2, p2 = d.freeze("--from", seen)
        check(f"S41 紀錄檔名的{kind} → 材料也印", r2.returncode == 0 and f"b/{rel}".encode() in p2.read_bytes(), r2.stderr[-300:])
    for f in ("p1.bin", "p2.bin"):      # 只列檔名的那一段也不可以帶出紀錄
        c.w(f, b"\x89PNG\xff\xfe\0\x09\xc3")
    c.c()
    _r, p = c.freeze()
    heads = {x.split(" b/")[-1] for x in p.read_text(encoding="utf-8").splitlines() if x.startswith("diff --git ")}
    check("S41 有只列檔名的檔時也一樣", heads == {"app.py", "p1.bin", "p2.bin", *loud}, str(sorted(heads)))
    check("S41 不印的都是判定略過的", all(x in m._BOOKKEEPING_FILES or x.startswith(m._BOOKKEEPING_DIRS) for x in quiet), str(quiet))
    c.look()
    for f in quiet:
        c.w(f, "又一行\n")
    c.c()
    check("S41 之後只動紀錄 → 都看過", c.files() == "seen", str(c.judge()))
    r, p = c.freeze("--from", c.g("rev-parse", "HEAD~1"))
    check("S41 只動紀錄 → 沒東西要凍", r.returncode == 2 and not p.exists(), r.stdout + r.stderr[-300:])


@_cov_on
def t_cover_freeze_increment():
    """[S34] 增量材料看得到撤回的修正、順手改的檔,看不到主線帶來的;撞到之後取一邊的檔也看得到。"""
    c = _Cov()
    c.look()
    c.main(lambda: c.r("other.py", "A = 1", "A = 9"))
    c.r("app.py", "return 55\n", "return 5\n")
    c.w("extra.py", "sneak = 1\n")
    c.c()
    check("S34 判定列出撤回的與順手改的", c.files() == ["app.py", "extra.py"], str(c.judge()))
    t = c.look("--from", c.rows[0] and c.m._review_cover_module().parse(c.mats[0].read_bytes())[2]).read_text(encoding="utf-8")
    check("S34 看得到被撤回的那一行與新檔", "-    return 55" in t and "+sneak = 1" in t, t)
    check("S34 看不到只由主線帶來的檔", "other.py" not in t, t)
    _cov_ok("S34 補看之後", c.passed())

    for kind in ("刪掉而留回", "二進位取主線版"):
        c = _Cov()
        f = "pic.bin" if "二進位" in kind else "app.py"
        if f == "pic.bin":
            c.main(lambda c=c: c.w("pic.bin", b"\0\xff\xfe1"))
            c.w("pic.bin", b"\0\xff\xfe2")
            c.c()
        c.look()
        seen = c.head()
        c.main((lambda c=c: c.w("pic.bin", b"\0\xff\xfe3")) if f == "pic.bin" else (lambda c=c: c.g("rm", "-q", "app.py")), merge=False)
        c.g("merge", "-q", "main", ok=False)
        c.g("checkout", "--theirs" if f == "pic.bin" else "--ours", "--", f)
        c.c()
        check(f"S34 {kind} → 列出那支檔", c.files() == [f], str(c.judge()))
        t = c.look("--from", seen).read_text(encoding="utf-8")
        check(f"S34 {kind} → 材料裡找得到它", f"b/{f}" in t, t)
        _cov_ok(f"S34 {kind} 補看之後", c.passed())


@_cov_on
def t_cover_freeze_against_auto_merge():
    """[S34] 接主線之後跟 git 自動合併不同的地方,補看的材料一律看得到。應抓到:撞到的檔拿看過的版本當左邊,主線在同一支檔的修正被撤掉卻沒印。"""
    base = "check_auth = False\n" + "".join(f"l{i}\n" for i in range(30)) + "v = 0\n"
    theirs = base.replace("check_auth = False", "check_auth = True").replace("v = 0", "v = 2")
    mine = base.replace("v = 0", "v = 1")
    both = theirs.replace("v = 2", "v = 1\nv2 = 2")
    cases = (("取自己又多加一行", mine + "tweak = 1\n", ["-check_auth = True", "+check_auth = False", "-v = 2", "+tweak = 1"]),
             ("整支取自己", mine, ["-check_auth = True", "-v = 2"]),
             ("整支取主線", theirs, ["-v = 1"]),
             ("兩邊都留", both, ["+v2 = 2"]),
             ("兩邊都不要", base, ["-check_auth = True", "-v = 1", "-v = 2", "+v = 0"]))
    for name, end, want in cases:
        c = _Cov()
        c.main(lambda c=c: c.w("a.py", base))
        c.w("a.py", mine)
        c.c()
        c.look()
        seen = c.head()
        c.main(lambda c=c: (c.w("a.py", theirs), c.w("quiet.py", "only_main = 1\n")), merge=False)
        c.g("merge", "-q", "main", ok=False)
        c.w("a.py", end)
        c.c("merge")
        check(f"S34 {name}:列出來", c.files() == ["a.py"], str(c.judge()))
        _, p = c.freeze("--from", seen)
        t = p.read_text(encoding="utf-8")
        gone = [x for x in want if x not in t.splitlines()]
        check(f"S34 {name}:丟掉與多加的都看得到", not gone, f"少了 {gone}\n{t}")
        check(f"S34 {name}:只由主線帶來的檔、離改動很遠的行不印", "only_main" not in t and " l15" not in t.splitlines(), "")


@_cov_on
def t_cover_freeze_no_auto_merge():
    """[S34] 自動合併合不出內容的檔(刪除對修改、二進位、夾空字元的文字、捷徑)跟每一邊各比一次、前後文全印、講明原因。應抓到:只跟其中一邊比、結果剛好等於 git 留下的那一邊,差異是空的就不印。"""
    long = "".join(f"line{i}\n" for i in range(60))
    png = b"\x89PNG\r\n\x1a\n\xff\0"
    cases = (("主線刪掉、我留著", long + "mine\n", None, long + "mine\n", ["+line0", "+line59", "+mine"]),
             ("我刪掉、留主線改的", None, long + "main\n", long + "main\n", ["+line0", "+main"]),
             ("我改、跟著主線刪", long + "mine\n", None, None, ["-line0", "-mine"]),
             ("夾空字元的文字取自己", b"k=1\n\0" + long.encode() + b"m=1\n", b"k=2\n\0" + long.encode() + b"m=2\n", b"k=1\n\0" + long.encode() + b"m=1\n", ["-k=2", "+k=1", "-m=2", " \\x00line0", " line30"]),
             ("夾空字元的文字兩邊都改、都不取", b"k=1\n\0" + long.encode(), b"k=2\n\0" + long.encode(), b"k=3\n\0" + long.encode(), ["-k=1", "-k=2", "+k=3"]),
             ("圖檔取自己", png + b"1", png + b"2", png + b"1", []))
    for name, mine, main, end, want in cases:
        c = _Cov()

        def put(body, c=c):
            if body is None:
                (c.root / "z.dat").unlink(missing_ok=True)
            else:
                c.w("z.dat", body)
        c.main(lambda: put(long))
        put(mine)
        c.c()
        c.look()
        seen = c.head()
        c.main(lambda main=main: put(main), merge=False)
        c.g("merge", "-q", "main", ok=False)
        put(end)
        c.c("merge")
        _, p = c.freeze("--from", seen)
        t = p.read_text(encoding="utf-8")
        gone = [x for x in want if x not in t.splitlines()]
        check(f"S34 {name}:整份看得到", not gone, f"少了 {gone}\n{t[:1500]}")
        check(f"S34 {name}:點名並講明原因", any(x.startswith("# 接主線時撞到") and '"z.dat"' in x for x in t.splitlines()), t[:600])
        c.look("--from", seen)
        check(f"S34 {name}:補看之後算看過", c.files() == "seen", str(c.judge()))


@_cov_on
def t_cover_freeze_after_squash():
    """[S39] 審完壓成一筆或變基再改,照擋下訊息印的凍結指令做要走得通。"""
    import shlex as _s
    for how in ("壓成一筆", "變基"):
        c = _Cov()
        c.edit("app.py", "return 7\n", "return 70\n")
        c.look()
        if how == "變基":
            c.main(lambda c=c: c.w("m.py", "m = 1\n"), merge=False)
            c.g("rebase", "-q", "main")
        else:
            c.g("reset", "-q", "--soft", "main")
            c.c("one")
        check(f"S39 {how}本身不用補看", c.files() == "seen", str(c.judge()))
        c.edit()
        r = c.passed()
        _cov_blocked(f"S39 {how}後又改", c, r, "app.py")
        cmd = next(x for x in r.stderr.splitlines() if "code-loop freeze" in x).split("lumos ", 1)[1]
        r = c.cli(*_s.split(cmd))
        _cov_ok(f"S39 {how}:照抄凍結指令", r)
        spec = c.root / _s.split(cmd)[_s.split(cmd).index("--out") + 1]
        check(f"S39 {how}:材料有新改的那一行", "+    return 80" in spec.read_text(encoding="utf-8"), "")
        c.look(spec=spec)
        _cov_ok(f"S39 {how}:補看後", c.passed())


@_cov_on
def t_cover_segmented_review_refused():
    """[S40] 不支援一段一輪:只凍後半段、拿後半段或手切的一段記帳、少派一包都講得出改用同一輪切包。"""
    c = _Cov()
    c.edit()
    r, p = c.freeze("--base", "HEAD~1")
    check("S40 只凍後半段 → 拒絕、沒寫檔、指到切包", r.returncode == 2 and not p.exists() and "--split" in r.stderr, r.stderr[-300:])
    r, whole = c.freeze()
    body = whole.read_bytes().split(b"\n", 1)[1]
    late = whole.with_name("late.patch")
    late.write_bytes(f"# lumos-freeze v1 base={c.g('rev-parse', 'HEAD~1')} from=- head={c.head()}\n".encode() + body)
    hand = whole.with_name("hand.patch")
    hand.write_bytes(whole.read_bytes()[:200])
    for name, spec, snap in (("後半段", late, late), ("手切的一段", whole, hand)):
        before = c.ledger.read_bytes()
        r = _cov_record(c, spec, snap)
        check(f"S40 拿{name}記帳 → rc2、帳沒多、指到切包", r.returncode == 2 and c.ledger.read_bytes() == before and "--split" in r.stderr, r.stderr[-500:])
    c.w("big.txt", "".join(f"x{i} = {i}\n" for i in range(900)))
    c.c()
    c.look("--split", "300", packs=lambda cut, _all: [("s1-sonnet", p) for p in cut[:-1]])
    _cov_blocked("S40 少派一包", c, c.passed(), "--split", "第 4 包", "同一個輪次號 r1", "big.txt")


def _cov_record(c, spec, snap=None, *extra, rnd="r1", seat="s1-sonnet", tier=None, reviewed=None):
    import hashlib as _h
    rpt = c.root / f"governance/review-reports/{c.loop}/rec-{seat}.md"
    rpt.parent.mkdir(parents=True, exist_ok=True)
    rpt.write_text("severity: clean\n沒有發現。\n", encoding="utf-8")
    args = ["canary", "record", "none", "--loop", c.loop, *(["--round", rnd] if rnd else []), "--auditor", seat, "--severity", "clean", "--findings", "0",
            "--report", str(rpt), "--snapshot", str(snap or spec or rpt), "--tier", tier or c.tier, "--orchestrator", "claude"]
    if spec:
        args += ["--spec", str(spec), "--reviewed", reviewed or _h.sha256(spec.read_bytes()).hexdigest()]
    return c.cli(*args, *extra, vault=c.vault)


# ── 判定 ──

@_cov_on
def t_cover_judge_changed_after_review():
    """[S3] 看過之後七種改法,各列出那支檔。"""
    def move(c):
        t = (c.root / "app.py").read_text(encoding="utf-8")
        block = "def f3():\n    return 3\n\n\n"
        c.w("app.py", t.replace(block, "") + block)
    for name, fn, want in (
            ("改內容", lambda c: c.r("app.py", "return 8\n", "return 9\n"), ["app.py"]),
            ("只改縮排", lambda c: c.r("app.py", "    return 8\n", "     return 8\n"), ["app.py"]),
            ("改權限", lambda c: (c.root / "run.sh").chmod(0o755), ["run.sh"]),
            ("加檔", lambda c: c.w("new.py", "n = 1\n"), ["new.py"]),
            ("刪測試", lambda c: c.g("rm", "-q", "test_app.py"), ["test_app.py"]),
            ("改名", lambda c: c.g("mv", "other.py", "o2.py"), ["o2.py", "other.py"]),
            ("搬到別處", move, ["app.py"]),
            ("改手冊", lambda c: c.w("guide/how.md", "先做那個\n"), ["guide/how.md"])):
        c = _Cov()
        c.look()
        fn(c)
        c.c()
        check(f"S3 {name}", c.files() == want, str(c.judge()))


@_cov_on
def t_cover_judge_mainline_only():
    """[S4] 自己沒再改就都算看過:不逼人因為接主線重審。"""
    def edit_near(c):
        c.r("app.py", "return 6\n", "return 60\n")

    def twice(c):
        c.main(lambda: c.r("other.py", "A = 1", "A = 9"))
        c.main(lambda: c.r("other.py", "A = 9", "A = 10"))

    def rebase(c):
        c.main(lambda: c.w("m.py", "m = 1\n"), merge=False)
        c.g("rebase", "-q", "main")

    def squash(c):
        c.edit("other.py", "B = 2", "B = 3")
        c.edit("other.py", "B = 3", "B = 2")
        c.g("reset", "-q", "--soft", "main")
        c.c("one")

    def books(c):
        c.w("docs/kg-knowledge/Systems/n.md", "# n\n")
        c.w("governance/review-reports/code-x/note.md", "x\n")
        c.c()
    for name, fn in (("接主線別的檔", lambda c: c.main(lambda: c.r("other.py", "A = 1", "A = 9"))),
                     ("接主線同一支檔別處", lambda c: c.main(lambda: c.r("app.py", "return 11\n", "return 110\n"))),
                     ("接主線緊鄰幾行", lambda c: c.main(lambda: edit_near(c))), ("連接兩次", twice), ("變基", rebase), ("改了又改回再壓成一筆", squash),
                     ("只動簿記檔與筆記", books)):
        c = _Cov()
        c.look()
        fn(c)
        check(f"S4 {name}", c.files() == "seen", str(c.judge()))


@_cov_on
def t_cover_judge_edits_in_merge():
    """[S5] 接主線時順手改的、手動解衝突的、主線刪掉又留回的、併進別條沒審的分支,都列出來。"""
    def sneak(c):
        c.main(lambda: c.r("other.py", "A = 1", "A = 9"), merge=False)
        c.g("merge", "-q", "--no-commit", "--no-ff", "main")
        c.r("app.py", "return 8\n", "return 80\n")
        c.c("merge")

    def clash(c):
        c.main(lambda: c.r("app.py", "return 5\n", "return 500\n"), merge=False)
        c.g("merge", "-q", "main", ok=False)
        c.g("checkout", "--ours", "--", "app.py")
        c.c("merge")

    def side(c):
        c.g("checkout", "-q", "-b", "side", "main")
        c.w("side.py", "s = 1\n")
        c.c()
        c.g("checkout", "-q", "feat")
        c.g("merge", "-q", "--no-edit", "side")
    for name, fn, want in (("順手改", sneak, ["app.py"]), ("手動解", clash, ["app.py"]), ("併進別條分支", side, ["side.py"])):
        c = _Cov()
        c.look()
        fn(c)
        check(f"S5 {name}", c.files() == want, str(c.judge()))
    c = _Cov()
    c.look()
    c.main(lambda: c.g("rm", "-q", "app.py"), merge=False)
    c.g("merge", "-q", "main", ok=False)
    c.g("add", "app.py")
    c.c("merge")
    check("S5 主線刪掉又留回", c.files() == ["app.py"], str(c.judge()))


@_cov_on
def t_cover_judge_same_name_clash():
    """[S5] 接主線時檔案跟資料夾同名(git 把檔案改名放旁邊),解的時候把那支檔刪掉:列出來、補看的材料印得出被刪的內容。應抓到:改過的名字哪一版都沒有,就默默不列。"""
    def main_file(c):
        c.w("cfg/a.py", "a = 1\n")
        c.c()
        return lambda: c.w("cfg", "echo keep_me\n"), lambda: None

    def main_dir(c):
        c.r("run.sh", "echo 1", "echo keep_me")
        c.c()

        def fn():
            (c.root / "run.sh").unlink()
            c.w("run.sh/main.py", "x = 1\n")
        return fn, lambda: None

    def link(c):
        c.w("y", "keep_me = 1\n")
        c.c()
        return lambda: (c.root / "y").symlink_to("app.py"), lambda: (c.root / "y").symlink_to("app.py")
    for name, fn, at in (("主線的檔撞上我的資料夾", main_file, "cfg"), ("我的檔撞上主線的資料夾", main_dir, "run.sh"), ("檔案撞上捷徑", link, "y")):
        c = _Cov()
        onmain, after = fn(c)
        c.look()
        seen = c.head()
        c.main(onmain, merge=False)
        c.g("merge", "-q", "main", ok=False)
        moved = [f for f in c.root.iterdir() if f.name.startswith(at + "~")]
        check(f"S5 {name}:前置,git 真的改了名", bool(moved), str(list(c.root.iterdir())))
        for f in moved:
            f.unlink()
        if not (c.root / at).exists():
            after()
        c.c("merge")
        got = c.files()
        check(f"S5 {name}:刪掉的列出來", got != "seen" and any(f.split("~")[0] == at for f in got), str(c.judge()))
        r, p = c.freeze("--from", seen)
        check(f"S5 {name}:補看看得到刪掉的內容", r.returncode == 0 and b"-echo keep_me" in p.read_bytes() or b"-keep_me = 1" in p.read_bytes(), r.stderr[-300:])
        _cov_blocked(f"S5 {name}:記通過", c, c.passed())
        c.look("--from", seen)
        check(f"S5 {name}:補看之後算看過", c.files() == "seen", str(c.judge()))


@_cov_on
def t_cover_judge_undecidable():
    """[S6] 判不出的幾種各有各的原因,一種都不能當成看過。"""
    def of(prep, **kw):
        c = _Cov()
        c.w("big.py", "".join(f"x{i} = {i}\n" for i in range(900)))
        c.c()
        c.look(**kw) if not kw.get("args") else c.look(*kw.pop("args"), **kw)
        prep(c)
        return c.judge()

    def forged(c):      # 內容改過而帳也照著改:只有重新產生才看得出來
        p = c.mats[0]
        p.write_bytes(p.read_bytes().replace(b"+    return 55", b"+    return 56"))
        c.rows.clear()
        c.look(spec=p)

    def vanish(c):
        c.g("commit", "-q", "--amend", "-m", "again")
        c.g("reflog", "expire", "--expire=now", "--all")
        c.g("gc", "-q", "--prune=now")

    def late(c):        # 只含後半段、但每個字都是真的:凍結指令不肯產,這裡直接叫模組產
        mod = c.m._review_cover_module()
        c.mats[0].write_bytes(mod.Tree(c.m._review_cover_host(mod, c.root)).material([c.g("rev-parse", "HEAD~1")], None, c.head())[0])
        c.rows.clear()
        c.look(spec=c.mats[0])

    def side(c):        # 把自己的另一條分支寫成「合進來的主線」,它帶來的檔就不會出現在增量裡
        seen = c.head()
        c.g("checkout", "-q", "-b", "side", "main")
        c.w("hidden.py", "h = 1\n")
        c.c("side")
        other = c.head()
        c.g("checkout", "-q", "-f", "feat")
        c.g("merge", "-q", "--no-edit", "side")
        c.edit()
        mod, p = c.m._review_cover_module(), c.mats[0].with_name("side.patch")
        p.write_bytes(mod.Tree(c.m._review_cover_host(mod, c.root)).material([other], seen, c.head())[0])
        assert b"hidden.py" not in p.read_bytes() and b"return 80" in p.read_bytes()
        c.look(spec=p)
    got = {"少一包": of(lambda c: None, args=("--split", "300"), packs=lambda cut, _w: [("s1-sonnet", p) for p in cut[1:]]),
           "指紋不符": of(lambda c: c.mats[0].write_bytes(c.mats[0].read_bytes() + b"x")),
           "沒有第一行": of(lambda c: None, header=False), "重新產生不一樣": of(forged), "提交不在了": of(vanish),
           "材料檔不見": of(lambda c: c.mats[0].unlink()), "只有後半段": of(late)}
    want = {"少一包": "partial", "指紋不符": "changed", "沒有第一行": "no-header", "重新產生不一樣": "regen", "提交不在了": "gone", "材料檔不見": "missing", "只有後半段": "late-base"}
    for k, code in want.items():
        check(f"S6 {k} → 判不出({code})", got[k][0] == "redo" and got[k][2] == code, str(got[k]))
    sided = of(side)
    check("S6 把自己的分支寫成主線 → 那一輪不算,藏起來的檔照樣點名", sided[0] == "unseen" and "hidden.py" in sided[1], str(sided))
    say = _load_lumos_inproc()._review_cover_module().REDO_SAY
    check("S6 每種原因的句子都不同", len({say[x] for x in want.values()}) == len(want), "")


def _cov_big(c):
    c.w("big.py", "".join(f"x{i} = {i}\n" for i in range(700)) * 2)
    c.c()


@_cov_on
def t_cover_judge_split_seats():
    """[S8] 每一包都要有算人數的席拿到;資安拿整份抵不掉一般席漏的那包,處置閘資安那一步照常過。"""
    def run_(packs):
        c = _Cov("high")
        _cov_big(c)
        c.look("--split", "500", packs=lambda cut, whole: [*packs(cut), ("資安-sonnet", whole)])
        return c
    c = run_(lambda cut: [(f"s{i}-sonnet", p) for i, p in enumerate(cut)])
    check("S8 前置:切成三包以上", len(c.rows) >= 4, str(len(c.rows)))
    check("S8 全派 → 都看過", c.files() == "seen", str(c.judge()))
    r = c.gate()
    check("S8 全派 → 處置閘含資安那一步都過", r.returncode == 0 and "資安席: ✗" not in r.stdout, r.stdout[-900:])
    for name, packs in (("少派一包", lambda cut: [(f"s{i}-sonnet", p) for i, p in enumerate(cut[:-1])]),
                        ("同一包派兩次", lambda cut: [(f"s{i}-sonnet", p) for i, p in enumerate([cut[0], *cut[:-1]])])):
        got = run_(packs).judge()
        check(f"S8 {name} → 判不出", got[0] == "redo" and got[2] == "partial", str(got))
    c = _Cov("high")
    _cov_big(c)
    _r, whole = c.freeze()
    half = whole.with_name("half.patch")
    half.write_bytes(whole.read_bytes()[: whole.stat().st_size // 2])
    c.look(spec=whole, packs=lambda _cut, w: [("s1-sonnet", half), ("資安-sonnet", w)])
    check("S8 手切的包 → 判不出", c.judge()[2] == "partial", str(c.judge()))


@_cov_on
def t_cover_judge_code_in_bookkeeping():
    """[S9] 簿記資料夾裡的程式檔不能躲過去;紀錄檔與筆記照樣略過。"""
    c = _Cov()
    c.look()
    c.w("governance/review-reports/code-x/e.py", "e = 1\n")
    c.w("governance/review-reports/code-x/e.md", "x\n")
    c.c()
    check("S9 只列出程式檔", c.files() == ["governance/review-reports/code-x/e.py"], str(c.judge()))
    for name in ("tool.rb", "run.zsh", "go.bat", "X.PL", "link"):      # 不在程式副檔名清單裡的腳本與捷徑:只放行認得的紀錄格式
        rel = f"governance/review-reports/code-x/{name}"
        c = _Cov()
        c.look()
        if name == "link":
            (c.root / rel).symlink_to("../../../run.sh")
        else:
            c.w(rel, "x = 1\n")
        check(f"S9 還沒提交的 {name} 也算要先處理", rel in (c.m._review_dirty(c.root)[0] or []), str(c.m._review_dirty(c.root)))
        c.c()
        check(f"S9 看過之後多一支 {name} → 列出來", c.files() == [rel], str(c.judge()))
        r, p = c.freeze()
        check(f"S9 {name} 會進材料", r.returncode == 0 and f"b/{rel}".encode() in p.read_bytes(), "")
    c = _Cov()
    c.look()
    for name in ("a.json", "b.md", "c.log", "d.patch.xz", "e.png", "f.trx"):
        c.w(f"governance/review-reports/code-x/{name}", "x\n")
    c.c()
    check("S9 只多了紀錄 → 照舊不用看", c.files() == "seen", str(c.judge()))


@_cov_on
def t_cover_judge_mainline_absorbed():
    """[S26] 主線收走一半或全部、互相接過、接兩條主線:沒再改就都看過;拿掉修正、順手改照樣列出來。"""
    def half(c, all_=False):
        c.edit("other.py", "A = 1", "A = 2")
        one = c.head()
        c.edit("other.py", "A = 2", "A = 3")
        c.look()
        c.g("checkout", "-q", "main")
        c.g("merge", "-q", "--no-ff", "-m", "m", "feat" if all_ else one)
        c.g("checkout", "-q", "feat")
        c.g("merge", "-q", "--no-edit", "main", ok=False)

    def cross(c):
        c.look()
        seen = c.head()
        c.main(lambda: c.r("other.py", "A = 1", "A = 9"), merge=False)
        m1 = c.g("rev-parse", "main")
        c.g("checkout", "-q", "main")
        c.g("merge", "-q", "--no-ff", "-m", "x", seen)
        c.g("checkout", "-q", "feat")
        c.g("merge", "-q", "--no-ff", "-m", "y", m1)

    def two(c):
        c.g("branch", "master", "main")
        c.look()
        c.main(lambda: c.r("other.py", "A = 1", "A = 9"), merge=False)
        c.g("checkout", "-q", "master")
        c.w("dev.py", "d = 1\n")
        c.c()
        c.g("checkout", "-q", "feat")
        c.g("merge", "-q", "--no-edit", "main")
        c.g("merge", "-q", "--no-edit", "master")
    for name, fn in (("收一半再改同一行", half), ("互相接過", cross), ("接兩條主線", two)):
        c = _Cov()
        fn(c)
        check(f"S26 {name}:沒再改 → 都看過", c.files() == "seen", str(c.judge()))
        c.edit()
        check(f"S26 {name}:順手改 → 列出來", c.files() == ["app.py"], str(c.judge()))
    c = _Cov()
    c.edit("other.py", "A = 1", "A = BUG")
    one = c.head()
    c.edit("other.py", "A = BUG", "A = 1")
    c.look()
    c.g("checkout", "-q", "main")
    c.g("merge", "-q", "--no-ff", "-m", "m", one)
    c.g("checkout", "-q", "feat")
    c.edit("other.py", "A = 1", "A = BUG")
    check("S26 把審過的修正拿掉 → 列出來", c.files() == ["other.py"], str(c.judge()))


@_cov_on
def t_cover_judge_security_only():
    """[S27] 只派了資安或架構對齊的一輪不算看過,要退回前一輪。"""
    for seat in ("資安-sonnet", "架構對齊二-sonnet", "外家否決-codex"):
        c = _Cov()
        c.look()
        seen = c.head()
        c.edit()
        c.look("--from", seen, seats=(seat,))
        check(f"S27 最後一輪只有 {seat} → 列出中間改的檔", c.files() == ["app.py"], str(c.judge()))


@_cov_on
def t_cover_split_no_empty_pack():
    """[S8] 行數剛好整除時不多切一包空的;每一包合起來就是整份。"""
    mod = _Cov().m._review_cover_module()
    top = b"# lumos-freeze v1 base=- from=- head=" + b"a" * 40
    bad = []
    for n in range(390, 600, 3):      # 切開時會重複檔頭,所以剛好整除的行數不是 200 的倍數;掃一段一定碰得到
        body = [b"diff --git a/x b/x", b"--- a/x", b"+++ b/x", b"@@ -0,0 +1 @@"] + [b"+l%d" % i for i in range(n - 4)]
        packs = mod.split(b"\n".join([top, *body]) + b"\n", 200)
        lines = [x for p in packs for x in p.split(b"\n") if x.startswith(b"+l")]
        if lines != body[4:] or not all(b"\n+l" in p and p.endswith(b"\n") for p in packs):
            bad.append(n)
    check("S8 每一包都有改動、合起來不多不少", not bad, str(bad))


@_cov_on
def t_cover_judge_segments():
    """[S28] 連續補看要首尾相接;中間空一段退回空段之前;八輪時每輪最多重新產生一次。"""
    c = _Cov()
    c.look()
    a = c.head()
    c.edit()
    c.look("--from", a)
    check("S28 首尾相接 → 都看過", c.files() == "seen", str(c.judge()))
    c.edit("other.py", "A = 1", "A = 2")
    gap = c.head()
    c.edit("other.py", "B = 2", "B = 3")
    c.look("--from", gap)
    check("S28 中間空一段 → 列出空段之後改到的檔", c.files() == ["other.py"], str(c.judge()))

    c = _Cov()
    _cov_big(c)
    c.look("--split", "500", packs=lambda cut, _w: [("s1-sonnet", p) for p in cut[:-1]])
    a = c.head()
    c.edit()
    c.look("--from", a)
    check("S28 第一輪沒看完整 → 判不出", c.judge()[0] == "redo", str(c.judge()))

    c = _Cov("high")      # 兩種席各算一次,重新產生的次數不可以跟著加倍
    c.look()
    for i in range(7):
        a = c.head()
        c.w(f"k{i}.py", "k = 1\n")
        c.c()
        c.look("--from", a)
    check("S28 八輪相接 → 都看過", c.files() == "seen", str(c.judge()))
    check("S28 八輪最多重新產生八次", c.j.regenerated == 8, str(c.j.regenerated))


@_cov_on
def t_cover_judge_security_chain():
    """[S38] 中間那一輪漏派資安,之後派了也看不掉那一段;資安從那之前補看才行。"""
    c = _Cov("high")
    c.look()
    first = c.head()
    c.edit()
    c.look("--from", first, seats=("s1-sonnet",))
    second = c.head()
    c.edit("other.py", "A = 1", "A = 2")
    c.look("--from", second)
    check("S38 漏掉的那段與之後改的都列出來", c.files() == ["app.py", "other.py"], str(c.judge()))
    _cov_blocked("S38 記通過也擋,而且叫人從資安看過的那版補", c, c.passed(), "app.py", f"--from {first}")
    c.look("--from", first)
    check("S38 資安從第一輪那版補看 → 都看過", c.files() == "seen", str(c.judge()))


@_cov_on
def t_cover_base_root_and_given():
    """[S29] 沒有遠端、直接在主線上工作也判得了;起點是人給的要講;查不出主線不可以當成沒有主線。"""
    import json as _j

    def solo(base):
        c = _Cov()
        c.g("checkout", "-q", "main")
        c.w("z.py", "z = 1\n")
        c.c()
        c.look("--base", base)
        return c
    c = solo("root")
    check("S29 root 沒改 → 都看過", c.files() == "seen", str(c.judge()))
    r = c.passed()
    check("S29 root 記得過、不印起點是人給的", r.returncode == 0 and "起點是人給的" not in r.stdout, r.stdout + r.stderr[-400:])
    cell = c.gov("code-loop", "passed")[-1]["reviewed"]
    check("S29 root 的那一格起點是空樹、不是人給的", cell["from"] == "mainline" and cell["base"] == c.g("hash-object", "-t", "tree", "/dev/null"), _j.dumps(cell))
    c.edit()
    check("S29 root 之後又改 → 列出來", c.files() == ["app.py"], str(c.judge()))

    def direct(record=None, book=False):
        """直接在主線上:一筆藏起來的、一筆看得到的;record 指定哪一版記過略過。→ (專案, 藏起來那一版)"""
        c = _Cov()
        c.g("checkout", "-q", "main")
        start = c.head()
        c.w("hidden.py", "h = 1\n")
        c.c("hidden")
        mid = c.head()
        if record:
            with open(c.docs / ".governance-log.jsonl", "a", encoding="utf-8") as f:
                f.write(_j.dumps({"ts": _cov_iso(), "gate": "code-loop", "kind": "skipped", "head_sha": {"start": start, "mid": mid}[record], "hard": False}) + "\n")
            if book:
                c.c("ledger")
                mid = c.head()
        c.w("z.py", "z = 1\n")
        c.c("visible")
        return c, mid, start
    for record in (None, "start"):
        c, mid, start = direct(record)
        r, p = c.freeze("--base", mid)
        check(f"S29 起點之前有沒人記過的提交({record}) → 凍結就拒絕,指得出從哪裡開始",
              r.returncode == 2 and not p.exists() and "--base " + (start if record else "root") in r.stderr, r.stderr[-400:])
        mod = c.m._review_cover_module()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(mod.Tree(c.m._review_cover_host(mod, c.root)).material([mid], None, c.head())[0])
        c.look(spec=p)
        check("S29 硬拿這種材料 → 判不出,藏起來的那支有列", c.judge()[2] == "unvouched" and "hidden.py" in c.judge()[1], str(c.judge()))
        _cov_blocked("S29 硬拿這種材料記通過", c, c.passed(), "hidden.py", "--base " + (start if record else "root"))
    for book in (False, True):
        c, mid, _s = direct("mid", book)
        c.look("--base", mid)
        r = c.passed()
        check(f"S29 起點接得上先前的紀錄(隔一筆帳本提交={book}) → 記得過而且講清楚", r.returncode == 0 and "先前的通過或略過紀錄" in r.stdout, r.stdout + r.stderr[-400:])
        check("S29 起點人給 → 那一格寫 given", c.gov("code-loop", "passed")[-1]["reviewed"]["from"] == "given", "")

    c, mid, _s = direct()
    (c.docs / ".governance-log.jsonl").write_text(_j.dumps({"ts": _cov_iso(), "gate": "code-loop", "kind": "passed", "head_sha": c.head()}) + "\n", encoding="utf-8")
    c.w("later.py", "y = 1\n")
    c.c("later")
    _cov_ok("S29 起點之後有一版記過 → 可以從更早的地方凍", c.freeze("--base", mid)[0])

    c = _Cov()
    c.edit()
    _r, whole = c.freeze()
    late = whole.with_name("late.patch")
    body = subprocess.run(["git", "-C", str(c.root), "diff", "HEAD~1", "HEAD"], capture_output=True).stdout
    late.write_bytes(f"# lumos-freeze v1 base={c.g('rev-parse', 'HEAD~1')} from=- head={c.head()}\n".encode() + body)
    c.look(spec=late)
    check("S29 有主線而起點太晚 → 判不出", c.judge()[2] == "late-base", str(c.judge()))

    for name, base in (("root", lambda c: "root"), ("比分岔點早", lambda c: c.g("rev-parse", "main~1"))):      # 從太早的地方比,刪掉或改回主線的檔看不出來
        c = _Cov()
        c.main(lambda: c.r("other.py", "B = 2", "B = 3"))
        c.r("other.py", "B = 3", "B = 2")
        (c.root / "test_app.py").unlink()
        c.c()
        r, p = c.freeze("--base", base(c))
        check(f"S29 有分岔點可比而 --base {name} → 拒絕、不寫檔", r.returncode == 2 and not p.exists() and "分岔點" in r.stderr, r.stderr[-300:])
        r, p = c.freeze("--base", c.g("rev-parse", "main"))
        t = p.read_bytes()
        check("S29 --base 就是分岔點 → 照收,看得到撤回與刪檔", r.returncode == 0 and b"-B = 3" in t and b"b/test_app.py" in t, r.stderr[-300:])
    mod = c.m._review_cover_module()
    host = c.m._review_cover_host(mod, c.root)
    p = p.with_name("root.patch")
    p.write_bytes(mod.Tree(host).material([host.empty_tree()], None, c.head())[0])
    r = _cov_record(c, p)
    check("S29 有分岔點而硬拿從頭凍的材料記帳 → 拒收", r.returncode == 2 and "code-loop freeze" in r.stderr, r.stderr[-400:])
    c.look(spec=p)
    check("S29 硬拿從頭凍的材料判定 → 判不出,刪掉與改回的都列", c.judge()[2] == "root-base" and {"other.py", "test_app.py"} <= set(c.judge()[1]), str(c.judge()))

    up = _Cov()
    clone = Path(tempfile.mkdtemp(prefix="gctl-cover-up-")) / "o.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "trunk", str(clone)], check=True)
    up.g("remote", "add", "origin", str(clone))
    up.g("config", "remote.origin.followRemoteHEAD", "never")      # 新版 git 抓取時會自己記住預設分支,這裡要造「認不出」
    up.g("push", "-q", "origin", "main:trunk")
    up.g("fetch", "-q", "origin")
    up.g("branch", "-D", "main")
    r, _p = up.freeze()
    check("S29 有遠端而認不出主線 → 凍結拒絕並講 set-head", r.returncode == 2 and "set-head" in r.stderr, r.stderr[-300:])
    up.g("remote", "set-head", "origin", "trunk")
    up.look()
    _cov_ok("S29 設好預設分支後", up.passed())
    up.g("remote", "set-head", "origin", "--delete")
    check("S29 記通過時認不出主線 → 擋", up.passed().returncode == 2 and "set-head" in up.passed().stderr, up.passed().stderr[-400:])


@_cov_on
def t_cover_two_fork_points():
    """[S29] 兩條線互相合併過、分岔點不只一個:把其中一邊的內容改回去也看得到。"""
    c = _Cov()
    c.g("checkout", "-q", "main")
    c.edit("other.py", "A = 1", "A = 7")
    left = c.head()
    c.g("checkout", "-q", "-b", "side", "main~1")
    c.edit("run.sh", "echo 1", "echo 7")
    right = c.head()
    c.g("merge", "-q", "--no-edit", left)
    c.g("checkout", "-q", "main")
    c.g("merge", "-q", "--no-edit", right)
    c.w("later.py", "z = 1\n")
    c.c("主線往前")
    c.g("checkout", "-q", "side")
    check("S29 前置:分岔點有兩個", len(c.g("merge-base", "--all", "HEAD", "main").split()) == 2, "")
    c.r("other.py", "A = 7", "A = 1")
    c.r("run.sh", "echo 7", "echo 1")
    c.c("兩邊都改回去")
    r, p = c.freeze()
    t = p.read_bytes()
    check("S29 兩邊被改回去的都在材料裡", r.returncode == 0 and b"-A = 7" in t and b"-echo 7" in t, r.stderr[-300:] + t[-600:].decode())
    st, files, _code = c.judge()
    check("S29 還沒審 → 兩支都列", st == "redo" and set(files) == {"other.py", "run.sh"}, f"{st} {files}")
    c.look(spec=p)
    check("S29 看過這份 → 都看過", c.files() == "seen", str(c.judge()))

    # 兩個分岔點,一個改同一行(留下衝突記號)、一個把檔刪掉(不留記號):不可以因為有記號就當成兩邊都印了
    c = _Cov()
    c.r("other.py", "A = 1", "A = 5")
    c.c()
    c.look()
    seen = c.head()
    for name, change in (("m1", lambda: c.r("other.py", "A = 1", "A = 7")), ("m2", lambda: (c.root / "other.py").unlink())):
        c.g("checkout", "-q", "-b", name, "main")
        change()
        c.c(name)
    c.g("checkout", "-q", "feat")
    body = (c.root / "other.py").read_text(encoding="utf-8").replace("A = 5", "A = 9")
    for name in ("m1", "m2"):
        c.g("merge", "-q", name, ok=False)
        c.w("other.py", body)
        c.c(name)
    c.g("checkout", "-q", "main")
    c.g("merge", "-q", "m1")
    c.g("merge", "-q", "m2", ok=False)
    c.g("rm", "-qf", "other.py", ok=False)
    c.c("主線收了兩條")
    c.g("checkout", "-q", "feat")
    t = c.freeze("--from", seen)[1].read_text(encoding="utf-8")
    check("S29 有一個分岔點刪了那支檔 → 整支當成新加的印一次", "new file mode" in t and "+B = 2" in t and "# 接主線時撞到" in t, t[:900])


# ── 記通過 ──

@_cov_on
def t_cover_pass_blocks_all_tiers():
    """[S10] 審過之後改一行,三個等級都擋下、不留痕,點名那支檔並給補看的指令;超過 10 支只列 10 支。"""
    for tier in ("high", "standard", "light"):
        c = _Cov(tier)
        c.whole = tier == "high"
        c.look()
        _cov_ok(f"S10 {tier} 前置:沒改時記得過", c.passed())
        (c.docs / ".governance-log.jsonl").write_text("", encoding="utf-8")
        seen = c.head()
        c.edit()
        _cov_blocked(f"S10 {tier}", c, c.passed(), "app.py", "看過之後又改了", f"--from {seen}", "lumos loop next", "附理由接受", "skip")
    c = _Cov()
    c.look()
    for i in range(13):
        c.w(f"k{i:02d}.py", "k = 1\n")
    c.c()
    r = c.passed()
    listed = re.findall(r"^ *- (k\d\d\.py)\(", r.stderr, re.M)      # 只認清單那幾行:輸出也印暫存資料夾路徑,名字隨機,可能剛好含 k0
    check("S10 13 支只列前 10 支並講總數", listed == [f"k{i:02d}.py" for i in range(10)] and "共 13 支" in r.stderr, r.stderr[-900:])


@_cov_on
def t_cover_pass_other_branch_loop():
    """[S10] 拿審別條分支的綠編號來記通過,三個等級都擋下,點名這條分支沒人看過的檔。"""
    for tier in ("high", "standard", "light"):
        c = _Cov(tier)
        c.look()
        c.c("卷證")
        c.g("checkout", "-q", "-b", "other", "main")
        c.g("checkout", "-q", "feat", "--", "docs", "governance")
        c.w("evil.py", "e = 1\n")
        c.c("另一條分支")
        _cov_blocked(f"S10 {tier} 別條分支的編號", c, c.passed(), "evil.py", "沒有審查員看過")


@_cov_on
def t_cover_pass_after_supplement():
    """[S11] 最後一輪的小問題折入後沒人看過要擋;補看一輪、沒再改就記得過。"""
    c = _Cov()
    c.whole = True
    c.look(sev="minor", folded=1)
    seen = c.head()
    c.edit()
    _cov_blocked("S11 折入後沒人看", c, c.passed(), "app.py")
    c.look("--from", seen)
    r = c.passed()
    _cov_ok("S11 補看之後", r)
    check("S11 補了一筆收斂記號", c.marks() == 1, "")


@_cov_on
def t_cover_pass_accepts_minor():
    """[S12] 補看輪的小問題附理由接受、沒改程式 → 直接記得過,不用再看一輪。"""
    c = _Cov()
    c.look(sev="minor", folded=1)
    seen = c.head()
    c.edit()
    c.look("--from", seen, sev="minor")
    _cov_ok("S12", c.passed())


def _cov_accept(name, sev, rc):
    """跑滿三輪、人裁接受風險之後四種情形。"""
    seen = None
    for step, fn, ok in (("不動", lambda c: None, True), ("只提交帳本", lambda c: c.c("帳本"), True),
                         ("只接主線", lambda c: c.main(lambda: c.r("other.py", "A = 1", "A = 9")), True),
                         ("改一行", lambda c: c.edit("app.py", "return 9\n", "return 90\n"), False)):
        c = _Cov()
        for _ in range(3):
            c.look(*(["--from", seen] if c.rows else []), sev=sev, folded=1)
            seen = c.head()
            c.w("fix.py", f"n = {len(c.rows)}\n")
            c.c("fix")
        c.decide("accept-risk")
        fn(c)
        r = c.passed(rc=rc)
        if ok:
            _cov_ok(f"S13 {name}:{step}", r)
            check(f"S13 {name}:{step} → 那一格寫人裁接受", c.gov("code-loop", "passed")[-1]["reviewed"]["by"] == "accept-risk", "")
            continue
        _cov_blocked(f"S13 {name}:{step}", c, r, "人裁", "cap-decision")
        if rc == 0:
            c.cli("loop", "retro", c.loop, "--skip", "--note", "考題造的迴圈,不需要寫回顧", "--repo", str(c.root), vault=c.vault)
            r = c.next()
            check(f"S13 {name}:{step} → loop next 停在交給人、列出那支檔", "cap-reached" in r.stdout and "交給人決定" in r.stdout and "app.py" in r.stdout, r.stdout[-900:])


@_cov_on
def t_cover_pass_accept_risk():
    """[S13] 人裁接受風險只認當時那一版:之後沒再改、只提交帳本、只接主線都放;又改一行就擋、交給人。"""
    _cov_accept("最後一輪小問題", "minor", 0)


@_cov_on
def t_cover_pass_accept_risk_major():
    """[S13] 同上,最後一輪有重大問題。"""
    _cov_accept("最後一輪重大", "major", 0)


@_cov_on
def t_cover_pass_accept_risk_gate_failed():
    """[S13] 同上,處置閘沒過、靠人裁放行。"""
    _cov_accept("判定沒過", "minor", 1)


@_cov_on
def t_cover_uncommitted():
    """[S30] 還沒提交就問:記通過擋、loop next 回 gate-pending、處置閘與輕量的閘都不寫收斂記號;子模組裡沒追蹤的檔不算。"""
    for tier in ("standard", "light"):
        c = _Cov(tier)
        c.look()
        c.r("app.py", "return 8\n", "return 80\n")
        _cov_blocked(f"S30 {tier}", c, c.passed(), "還沒提交", "app.py", "先提交")
        r = c.next()
        check(f"S30 {tier} loop next → gate-pending、叫人先提交", "gate-pending" in r.stdout and "先提交" in r.stdout, r.stdout[-700:])
        r = c.gate()
        check(f"S30 {tier} 閘照舊過、沒有收斂記號", r.returncode == 0 and c.marks() == 0, r.stdout[-500:])
    c = _Cov()
    sub = Path(tempfile.mkdtemp(prefix="gctl-cover-sub-"))
    subprocess.run(["git", "init", "-q", str(sub)], check=True)
    subprocess.run(["git", "-C", str(sub), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "s"], check=True)
    c.g("-c", "protocol.file.allow=always", "submodule", "add", "-q", str(sub), "lib")
    c.c()
    c.look()
    c.w("lib/junk.txt", "x\n")
    _cov_ok("S30 子模組裡只有沒追蹤的檔", c.passed())


@_cov_on
def t_cover_untracked():
    """[S42] 還沒加進版控的新檔跟改了沒提交同樣擋;純文字雜記只提醒,筆記、卷證與忽略清單裡的不算。應抓到:審完再放一支新程式照樣記得過。"""
    for tier, f in (("light", "new.py"), ("standard", "pkg/deep/new.py"), ("high", "conftest.py"), ("standard", "CLAUDE.md"), ("standard", "requirements.txt"),
                    ("standard", "空 格/設定.json"), ("standard", "governance/review-reports/code-x/sub/run.py")):
        c = _Cov(tier)
        c.look()
        c.w(f, "x = 1\n")
        _cov_blocked(f"S42 {tier} {f}", c, c.passed(), "還沒提交", f, ".git/info/exclude")
        check(f"S42 {tier} {f} → loop next 不派席", "gate-pending" in c.next().stdout, "")
    c = _Cov()
    c.look()
    c.w("tool.txt", "#!/bin/sh\necho 1\n")
    _cov_blocked("S42 其實是腳本的文字檔", c, c.passed(), "tool.txt")
    c = _Cov()
    c.look()
    c.w("scratch.txt", "隨手記\n")
    c.w("docs/kg-knowledge/Systems/新.md", "筆記\n")
    c.w("governance/review-reports/code-x/more.md", "報告\n")
    c.w("skip.py", "x = 1\n")
    (c.root / ".git/info/exclude").write_text("skip.py\n", encoding="utf-8")
    r = c.passed()
    _cov_ok("S42 雜記、筆記、卷證、忽略清單裡的", r)
    m, many, mine = c.m, [f"d/{i}.txt" for i in range(40000)], [f"m/{i}.py" for i in range(20000)]
    keep = m._dirty_non_bookkeeping, m._review_loose
    m._dirty_non_bookkeeping, m._review_loose = (lambda _r, untracked=False, review=False: mine + many if untracked else mine), (lambda _r, _f: True)
    try:
        t0 = time.process_time()
        got = m._review_dirty(c.root)
        used = time.process_time() - t0
    finally:
        m._dirty_non_bookkeeping, m._review_loose = keep
    check("S42 四萬個雜記檔 → 兩秒內分完(逐一比對清單要十秒以上)", got == (mine, many) and used < 2, f"{used:.1f}s")
    check("S42 雜記有點名", "scratch.txt" in r.stdout and "新.md" not in r.stdout, r.stdout[-600:])
    c.r("app.py", "return 8\n", "return 80\n")
    _r, _p = c.freeze()
    check("S42 凍結時也提醒", "app.py" in _r.stdout and "scratch.txt" in _r.stdout, _r.stdout[-600:])


@_cov_on
def t_cover_no_ledger():
    """[S43] 審查帳不在這個工作目錄:指名了迴圈、或專案裡有代碼審的卷證,標準與輕量也擋;從沒開過迴圈的照舊放行。"""
    for tier in ("standard", "light"):
        for name, extra in (("帶編號", ("--loop", "code-x")), ("不帶編號", ())):
            c = _Cov(tier)
            c.look()
            c.edit()
            c.ledger.unlink()
            real, c.m._codeloop_pass_mech = c.m._codeloop_pass_mech, lambda *_a, _t=tier: (True, _t)
            try:
                r = c.cli("code-loop", "pass", "--note", "n", *extra, "--repo", str(c.root))
            finally:
                c.m._codeloop_pass_mech = real
            _cov_blocked(f"S43 {tier} {name}", c, r, "沒有審查帳", "回那個目錄", f"--tier {tier}", "code-loop skip")
    c = _Cov()
    c.ledger.unlink()
    real, c.m._codeloop_pass_mech = c.m._codeloop_pass_mech, lambda *_a: (True, "standard")
    try:
        r = c.cli("code-loop", "pass", "--note", "n", "--repo", str(c.root))
        _cov_ok("S43 從沒開過迴圈", r)
        check("S43 從沒開過迴圈 → 那一格寫 no-ledger", c.gov("code-loop", "passed")[-1]["reviewed"]["by"] == "no-ledger", "")
        with _cov_env(LUMOS_REVIEW_COVER_SINCE=_cov_iso(9)):
            _cov_ok("S43 生效日前指名了迴圈", c.cli("code-loop", "pass", "--note", "n", "--loop", "code-x", "--repo", str(c.root)))
    finally:
        c.m._codeloop_pass_mech = real


@_cov_on
def t_cover_evidence_absent_or_unfetched():
    """[S43][S20] 會因為「找不到審查證據」而放行的兩處(沒有審查帳、過渡期沒用過新材料):證據在版本庫、只是沒放到磁碟,結論要跟放著時一樣。
    三級都走。翻紅釘:只看磁碟 → 第一處紅;讀不到就當成舊材料 → 第二處紅。"""
    def lean(c, off):
        c.c("證據進版控")
        if off:
            c.g("sparse-checkout", "set", "--no-cone", "/*", "!/governance/review-reports/*")
            check(f"夾具 {c.tier}:證據沒放到磁碟", not any(p.is_file() for p in (c.root / "governance/review-reports").rglob("*")), "")

    def no_loop(c):
        real, c.m._codeloop_pass_mech = c.m._codeloop_pass_mech, lambda *_a: (True, c.tier)
        try:
            with _cov_env(LUMOS_CODELOOP_TIER_MATCH_SINCE=_cov_iso(-1)):      # 高風險要有審查帳那條,測試總檔預設關著
                return c.cli("code-loop", "pass", "--note", "n", "--repo", str(c.root))
        finally:
            c.m._codeloop_pass_mech = real
    for tier in ("light", "standard", "high"):
        for off in (False, True):
            name = f"{tier} {'沒放到磁碟' if off else '放在磁碟'}"
            c = _Cov(tier)
            c.look()
            c.edit()
            c.ledger.unlink()
            lean(c, off)
            _cov_blocked(f"S43 審過、帳不在 {name}", c, no_loop(c), "沒有審查帳")
            c = _Cov(tier)
            c.w("governance/review-reports/甲/r1.md", "設計審的\n")
            c.ledger.unlink()
            lean(c, off)
            r = no_loop(c)
            check(f"S43 從沒開過代碼審 {name}", r.returncode == (2 if tier == "high" else 0), r.stdout[-300:] + r.stderr[-600:])
            for skip in (False, True) if off else (False,):
                c = _Cov(tier)
                c.look(ts=_cov_iso(-3))
                c.edit()
                lean(c, off)
                gate = c.m._evidence_gate
                if skip:
                    c.m._evidence_gate = lambda *_a: c.m._EVIDENCE_TREES.clear()
                try:
                    r = c.passed()
                finally:
                    c.m._evidence_gate = gate
                if skip:
                    _cov_blocked(f"S20 {name}、入口又沒補", c, r)      # 讀不到也不給過渡(S47)
                else:
                    _cov_blocked(f"S20 用過新材料、之後又改 {name}", c, r, "app.py")


@_cov_on
def t_cover_no_ledger_either_folder():
    """[S43] 沒有審查帳時,審查報告與凍結判定兩個資料夾只剩一個有代碼審的紀錄也算審過,放在磁碟上或沒取出都一樣;兩個都只有設計審的才放。
    翻紅釘:沒取出時只問審查報告那個資料夾 → 「只有 replay、沒取出」紅。"""
    tops = {"review-reports": "r1.md", "replay": "verdict.json"}
    for tier in ("light", "standard", "high"):
        for top, name in tops.items():
            for off in (False, True):
                for loop in ("code-x", "x"):
                    c = _Cov(tier)
                    c.ledger.unlink()
                    c.w(f"governance/{top}/{loop}/{name}", "{}\n")
                    c.c("只有一個資料夾有紀錄")
                    if off:
                        c.g("sparse-checkout", "set", "--no-cone", "/*", f"!/governance/{top}/*")
                    where = f"{tier}|{top}|{'沒取出' if off else '在磁碟'}|{loop}"
                    check(f"夾具 {where}", (c.root / f"governance/{top}/{loop}").exists() == (not off) and not c.ledger.exists(), "")
                    real, c.m._codeloop_pass_mech = c.m._codeloop_pass_mech, lambda *_a: (True, tier)
                    try:
                        with _cov_env(LUMOS_CODELOOP_TIER_MATCH_SINCE=_cov_iso(-1)):
                            r = c.cli("code-loop", "pass", "--note", "n", "--repo", str(c.root))
                    finally:
                        c.m._codeloop_pass_mech = real
                    if loop == "x" and tier != "high":
                        check(f"S43 {where} → 放", r.returncode == 0, r.stdout[-300:] + r.stderr[-600:])
                    else:
                        _cov_blocked(f"S43 {where} → 擋", c, r, "沒有審查帳")


# 審過的內容放不放行的窮舉表:只列「准放行」的格子,沒列到的一律要擋(總規則:放行要有正面證據)。
_COV_MATS = ("舊格式", "新格式", "帳上沒記", "沒取出", "被刪掉", "內容壞掉", "讀到一半", "記的時候第一行就壞", "第一行是不認得的版本", "記的時候就是空的",
             "工具寫的前面多了一大段", "第一行只剩前幾個字", "記的時候夾了空字元", "記的時候整份看不懂")
_COV_WHEN = {"過渡期內": (-1, -3), "過渡已過": (-8, -9), "生效後才開始": (-1, -0.5)}      # 生效日、迴圈開始:離現在幾天


def _cov_may_pass(mat, when, edited):
    """審完沒再改:新格式讀得到就放。改不改都放的只有過渡期內、確認沒用過新材料的兩種。"""
    return (mat == "新格式" and not edited) or (when == "過渡期內" and mat in ("舊格式", "帳上沒記"))


def _cov_table_loops(c, tier):
    """同一個小專案裡兩個迴圈:看新格式材料的、看手打 git diff 的。都看的是同一版。"""
    out = {}
    for kind in ("新格式", "舊格式"):
        c.tier, c.loop, c.rows = tier, f"code-{tier}-{'new' if kind == '新格式' else 'old'}", []
        c.look(header=kind == "新格式", ts=_cov_iso())
        out[kind] = c.loop, c.rows
    return out


def _cov_table_put(c, rows, mat, start):
    """把帳列與材料檔弄成這一格的樣子 → (帳列, 還原用的 {檔: 內容})。"""
    import hashlib as _h
    rows = [dict(r, ts=_cov_iso(start)) for r in rows]
    if mat in ("新格式", "舊格式"):
        return rows, {}
    p = c.root / rows[0]["spec_path"]
    raw, keep = p.read_bytes(), {p: p.read_bytes()}
    if mat == "帳上沒記":
        rows = [{k: v for k, v in r.items() if k not in ("spec_path", "snapshot_path", "snapshot_sha256", "reviewed_sha256", "result_sha256")} for r in rows]
    elif mat in ("沒取出", "被刪掉"):      # 判斷函式只看得到「磁碟上沒有」;沒取出的由指令入口先補,走完整流程那支驗
        p.unlink()
        if mat == "沒取出":
            c.g("update-index", "--skip-worktree", rows[0]["spec_path"], ok=False)      # 還沒進版控的標不了,磁碟上沒有就夠
    elif mat == "內容壞掉":
        p.write_bytes(b"#" + raw)
    elif mat == "讀到一半":
        p.write_bytes(raw[:len(raw) // 2])
    else:
        body = raw[raw.index(b"diff --git "):]
        bad = {"記的時候第一行就壞": b"# lumos-freeze v1 base=" + body, "第一行是不認得的版本": b"# lumos-freeze v9 at=x\n" + body, "記的時候就是空的": b"",
               "工具寫的前面多了一大段": "這是給審查員的說明\n".encode() * 20 + b"# lumos-freeze v1 base=- from=- head=" + b"a" * 40 + b"\n" + body,
               "第一行只剩前幾個字": b"# lumos-fr", "記的時候夾了空字元": body + b"\0" * 9, "記的時候整份看不懂": "看過了\n".encode()}[mat]
        p.write_bytes(bad)
        rows = [dict(r, **{k: _h.sha256(bad).hexdigest() for k in ("snapshot_sha256", "reviewed_sha256", "result_sha256")}) for r in rows]
    return rows, keep


def _cov_table_judge(c, loop=None, rows=None):
    fr = c.m._fix_recheck_decide(c.root, loop or c.loop, rows or c.rows, judge=True)
    return fr["verdict"] in ("not-needed", "not-applicable", "accepted"), fr


def _cov_table_ask(c, loop, rows, since):
    with _cov_env(LUMOS_REVIEW_COVER_SINCE=_cov_iso(since)):
        return _cov_table_judge(c, loop, rows)


def _cov_table_run(tier, edited):
    c = _Cov()
    loops = _cov_table_loops(c, tier)
    c.c("證據進版控")
    if edited:
        c.edit()
    got = {}
    for src, (loop, rows0) in loops.items():
        for mat in _COV_MATS:
            if mat in ("新格式", "舊格式") and mat != src:
                continue
            for when, (since, start) in _COV_WHEN.items():
                rows, keep = _cov_table_put(c, rows0, mat, start)
                try:
                    got[mat, src, when] = _cov_table_ask(c, loop, rows, since)
                finally:
                    c.g("update-index", "--no-skip-worktree", rows0[0]["spec_path"])
                    for p, raw in keep.items():
                        p.write_bytes(raw)
    want = 2 * 3 * (len(_COV_MATS) - 1)
    check(f"S47 {'審完又改' if edited else '審完沒再改'}|{tier}:每一格都問過({want} 格)", len(got) == want, str(len(got)))
    for (mat, src, when), (ok, fr) in got.items():
        may = _cov_may_pass(mat, when, edited)
        check(f"S47 {'改' if edited else '沒改'}|{mat}(原本是{src})|{tier}|{when} → {'放' if may else '擋'}", ok == may, f"{fr['verdict']} {fr['why']} grace={fr['grace']}")


@_cov_on
def t_cover_table_edited_light():
    """[S47] 窮舉(輕量):審完又改。材料 × 原本格式 × 時間全部交叉,只有過渡期內「舊格式讀得到」與「帳上沒記」准放行。"""
    _cov_table_run("light", True)


@_cov_on
def t_cover_table_edited_standard():
    """[S47] 窮舉(標準):審完又改。材料 × 原本格式 × 時間全部交叉,只有過渡期內「舊格式讀得到」與「帳上沒記」准放行。"""
    _cov_table_run("standard", True)


@_cov_on
def t_cover_table_edited_high():
    """[S47] 窮舉(高風險):審完又改。材料 × 原本格式 × 時間全部交叉,只有過渡期內「舊格式讀得到」與「帳上沒記」准放行。"""
    _cov_table_run("high", True)


@_cov_on
def t_cover_table_unedited_light():
    """[S47] 窮舉(輕量):審完沒再改。多放行的只有新格式讀得到。"""
    _cov_table_run("light", False)


@_cov_on
def t_cover_table_unedited_standard():
    """[S47] 窮舉(標準):審完沒再改。多放行的只有新格式讀得到。"""
    _cov_table_run("standard", False)


@_cov_on
def t_cover_table_unedited_high():
    """[S47] 窮舉(高風險):審完沒再改。多放行的只有新格式讀得到。"""
    _cov_table_run("high", False)


def _cov_table_pairs(part, extra=None):
    """兩輪的材料狀況兩兩配對,照第一輪的狀況分三份跑(一支跑完太慢);有一份不是「舊格式讀得到」或「帳上沒記」,整個迴圈就沒有過渡。"""
    c = _Cov()
    old, new = c.look(header=False), c.look()
    r_old, r_new = [r for r in c.rows if r["round"] == "r1"], [r for r in c.rows if r["round"] == "r2"]
    c.edit()
    for a in _COV_MATS[part::3]:
        for b in _COV_MATS:
            first, k1 = _cov_table_put(c, r_new if a == "新格式" else r_old, a, -3)
            p2 = "r2b.patch"
            src = new if b == "新格式" else old
            c.w(f"governance/review-reports/{c.loop}/{p2}", k1.get(src, None) or src.read_bytes())
            rows2 = [dict(r, round="r2", spec_path=f"governance/review-reports/{c.loop}/{p2}", snapshot_path=f"governance/review-reports/{c.loop}/{p2}")
                     for r in (r_new if b == "新格式" else r_old)]
            second, _k2 = _cov_table_put(c, rows2, b, -3)
            ok, fr = _cov_table_ask(c, c.loop, [dict(r, round="r1") for r in first] + second, -1)
            for p, raw in k1.items():
                p.write_bytes(raw)
            may = {a, b} <= {"舊格式", "帳上沒記"}
            check(f"S47 兩輪 {a}、{b} → {'放' if may else '擋'}", ok == may, f"{fr['verdict']} {fr['why']}")
    if extra:
        extra(c, old, r_old, r_new)


@_cov_on
def t_cover_table_two_rounds_a():
    """[S47] 兩輪配對的第一份。"""
    _cov_table_pairs(0)


@_cov_on
def t_cover_table_two_rounds_b():
    """[S47] 兩輪配對的第二份。"""
    _cov_table_pairs(1)


@_cov_on
def t_cover_table_two_rounds_c():
    """[S47] 兩輪配對的第三份,加上同一輪記了兩份材料、材料欄格式不對。"""
    _cov_table_pairs(2, _cov_table_same_round)


def _cov_table_same_round(c, old, r_old, r_new):
    rows = [dict(r, ts=_cov_iso(-3)) for r in r_old]
    odd = dict(rows[0], auditor="通才-sonnet", spec_path=None, reviewed_sha256=None, snapshot_path=r_new[0]["snapshot_path"], snapshot_sha256=r_new[0]["snapshot_sha256"])
    ok, fr = _cov_table_ask(c, c.loop, [*rows, odd], -1)
    check("S47 整份是舊的、有一席自己那份是新格式 → 擋", not ok, f"{fr['verdict']} {fr['why']}")
    other = f"governance/review-reports/{c.loop}/other.patch"
    c.w(other, old.read_bytes() + b"+x\n")
    import hashlib as _h
    two = dict(rows[0], auditor="通才-sonnet", spec_path=other, reviewed_sha256=_h.sha256((c.root / other).read_bytes()).hexdigest())
    ok, fr = _cov_table_ask(c, c.loop, [*rows, two], -1)
    check("S47 同一輪記了兩份不同的整份材料,都是手打的也讀得到 → 擋", not ok, f"{fr['verdict']} {fr['why']}")
    for name, bad in (("路徑不是字串", {"snapshot_path": 5}), ("路徑是清單", {"snapshot_path": ["x"]}), ("只剩指紋、沒有路徑", {"snapshot_path": None}),
                      ("指紋是清單", {"spec_path": rows[0]["spec_path"], "reviewed_sha256": ["x"]})):
        ok, fr = _cov_table_ask(c, c.loop, [*rows, {**odd, **bad}], -1)
        check(f"S47 有一席的材料{name} → 擋", not ok, f"{fr['verdict']} {fr['why']}")


@_cov_on
def t_cover_hand_made_kinds():
    """[S47] 過渡期內:真正手打的各種寫法照舊放;壞到看不出是什麼的一律擋,訊息講明材料看不懂。記帳時兩種也分得開。
    翻紅釘:只看「有沒有工具的字樣」→ 看不懂那幾種紅;只收 diff --git 開頭的 → 文件與沒有檔頭的差異紅。"""
    c = _Cov()
    old = c.look(header=False, ts=_cov_iso(-3))
    raw = old.read_bytes()
    full = subprocess.run(["git", "-C", str(c.root), "diff", "--full-index", "main...HEAD"], capture_output=True).stdout
    c.edit()
    c.c("改了")
    good = {"git diff": raw, "git diff --full-index": full, "前面寫了說明": "# 說明:只看這一段\n\n".encode() + raw, "沒有 diff --git 那行": raw[raw.index(b"--- a/"):],
            "手切的包,最後一段沒切完": raw[:-20], "舊編碼的內容": raw + "+中文\n".encode("big5"), "Windows 換行": raw.replace(b"\n", b"\r\n"),
            "計劃筆記": "---\ntype: project\n---\n# 計劃\n講到 `# lumos-freeze v1` 這一行\n".encode(), "設計文件": "# 設計\n內容\n".encode()}
    bad = {"空的": b"", "只有空白": b" \n\n", "整份是空字元": b"\0" * 64, "差異檔夾空字元": raw + b"\0", "一句話": "看過了\n".encode(), "JSON": b'{"a": 1}\n',
           "工具寫的只剩前幾個字": b"# lumos-fr", "工具寫的只剩前幾個字.md": b"# lumos-fr", "工具寫的前面加說明.md": b"# x\n" + b"y\n" * 200 + b"# lumos-freeze v1 base=- from=- head=" + b"a" * 40 + b"\n" + raw,
           "工具那一行壞了幾個字": b"# lumXs-freeze v1 base=- from=- head=" + b"a" * 40 + b"\n" + raw, "一句話.md": "看過了\n".encode(), "工具寫的只剩更前面幾個字.md": b"# lum",
           "手打的後面接了工具寫的": raw + b"# lumos-freeze v1 base=- from=- head=" + b"a" * 40 + b"\n" + raw, "工具那一行在文件中間.md": b"# x\n" + b"# lumos-freeze v1 base=\n"}
    import hashlib as _h
    for i, (name, body) in enumerate([*good.items(), *bad.items()]):
        doc = name.endswith(".md") or name in ("計劃筆記", "設計文件")
        rel = f"governance/review-reports/{c.loop}/h{i}{'.md' if doc else '.patch'}"
        c.w(rel, body)
        rows = [dict(r, spec_path=rel, snapshot_path=rel, **{k: _h.sha256(body).hexdigest() for k in ("snapshot_sha256", "reviewed_sha256", "result_sha256")}) for r in c.rows]
        ok, fr = _cov_table_ask(c, c.loop, rows, -1)
        if name in good:
            check(f"S47 真正手打的:{name} → 過渡期內照放", ok and fr["grace"], f"{fr['verdict']} {fr['why']}")
        else:
            say = c.m._review_cover_module().unseen_say(fr["cover"], str)[0] if fr.get("cover") else ""
            check(f"S47 看不懂的材料:{name} → 擋,講明材料看不懂", not ok and "看不懂" in say, f"{fr['verdict']} {fr['why']} {say}")
        with _cov_env(LUMOS_REVIEW_COVER_SINCE=_cov_iso(-1)):
            err, notes = c.m._review_cover_record_block(c.root, c.loop, dict(c.rows[0], round="r2", reviewed_sha256=_h.sha256(body).hexdigest()), c.rows, str(c.root / rel), None)
        check(f"S47 記帳:{name} → {'收下並提醒' if name in good else '拒收'}", (err is None and bool(notes)) if name in good else (err is not None and "看不懂" in str(notes)), f"{err} {notes}"[:300])


def _cov_table_flow(tier):
    """挑幾格走完整的記通過:結論跟窮舉表一樣,接線沒斷。沒取出的由入口先補回來,所以結論跟放在磁碟上時相同。"""
    for mat, header, edited, may in (("舊格式", False, True, True), ("帳上沒記", False, True, True), ("被刪掉", True, True, False), ("被刪掉", False, True, False),
                                     ("沒取出", True, True, False), ("沒取出", False, True, True), ("內容壞掉", False, True, False), ("新格式", True, False, True),
                                     ("工具寫的前面多了一大段", True, True, False), ("記的時候夾了空字元", False, True, False)):
        c = _Cov(tier)
        c.look(header=header, ts=_cov_iso(-3))
        if mat not in ("被刪掉", "沒取出"):
            c.rows = _cov_table_put(c, c.rows, mat, -3)[0]
            c.save()
        if edited:
            c.edit()
        c.c("證據進版控")
        if mat == "被刪掉":
            c.g("rm", "-q", c.rows[0]["spec_path"])
            c.c("刪掉材料")
        if mat == "沒取出":
            c.g("sparse-checkout", "set", "--no-cone", "/*", "!/governance/review-reports/*")
        r = c.passed()
        name = f"S47 流程 {tier}|{mat}|{'新' if header else '舊'}|{'改' if edited else '沒改'}"
        if may:
            _cov_ok(name, r)
        else:
            _cov_blocked(name, c, r)


@_cov_on
def t_cover_table_wired_light():
    """[S47] 輕量:挑幾格走完整的記通過。"""
    _cov_table_flow("light")


@_cov_on
def t_cover_table_wired_standard():
    """[S47] 標準:挑幾格走完整的記通過。"""
    _cov_table_flow("standard")


@_cov_on
def t_cover_table_wired_high():
    """[S47] 高風險:挑幾格走完整的記通過。"""
    _cov_table_flow("high")


@_cov_on
def t_cover_environment_reasons():
    """[S31] 環境的問題補看解不了:各印自己的修法、loop next 不派席。"""
    fixes = {}

    def one(name, c, word):
        r = c.passed()
        _cov_blocked(f"S31 {name}", c, r, word)
        fixes[name] = r.stderr.split("接下來:")[-1].strip().splitlines()[0]
        n = c.next()
        check(f"S31 {name} → loop next 不派席", "gate-pending" in n.stdout, (n.stdout + n.stderr)[-600:])
    c = _Cov()
    c.look()
    mod = c.m._review_cover_module()
    keep = mod.Tree.__init__.__defaults__
    mod.Tree.__init__.__defaults__ = (0,)
    try:
        one("git 逾時", c, "用整份重新凍結")
    finally:
        mod.Tree.__init__.__defaults__ = keep
    real = c.m._review_cover_judge

    def crash(*_a):
        raise KeyError("沒想到的情況")
    c.m._review_cover_judge = crash
    try:
        _cov_blocked("S31 判定程式自己出意外也不當成看過", c, c.passed(), "KeyError")
    finally:
        c.m._review_cover_judge = real
    real = c.m._review_cover_module

    def broken():
        raise ValueError("指紋對不上")
    c.m._review_cover_module = broken
    try:
        one("模組載不進來", c, "同一版")
    finally:
        c.m._review_cover_module = real

    c = _Cov()
    c.look()
    c.main(lambda: c.r("other.py", "A = 1", "A = 9"))
    objs = c.root / ".git" / "objects"
    dirs = [objs, *(x for x in objs.iterdir() if x.is_dir())]
    if _os_mod.geteuid() != 0:      # root 不受權限限制,造不出這個情況
        for x in dirs:
            x.chmod(0o555)
        try:
            check("S31 物件庫不能寫 → 用不到,照樣判得完", c.files() == "seen", str(c.judge()))
        finally:
            for x in dirs:
                x.chmod(0o755)

    c = _Cov()
    c.look()
    c.edit()
    deep, c.root = c.root, Path(tempfile.mkdtemp(prefix="gctl-cover-shallow-")) / "r"
    subprocess.run(["git", "clone", "-q", "--depth", "1", "--no-single-branch", "file://" + str(deep), str(c.root)], check=True, capture_output=True)
    for d in ("docs", "governance"):
        shutil.copytree(deep / d, c.root / d, dirs_exist_ok=True)
    c.docs, c.vault, c.ledger = c.root / "docs", c.root / "docs/kg-knowledge", c.root / "docs/.canary-log.jsonl"
    c.mats = [c.root / c.mats[0].relative_to(deep)]
    c.g("remote", "set-head", "origin", "main")
    one("淺複本", c, "--unshallow")
    c = _Cov()
    c.look()
    c.rows[0]["ts"] = "壞掉"
    c.save()
    _cov_blocked("S31 帳上時間讀不動", c, c.passed(), "ts")
    check("S31 修法各不相同", len(set(fixes.values())) == len(fixes), str(fixes))


@_cov_on
def t_cover_old_git():
    """[S23] git 太舊而且接過新主線 → 擋並講要升到 2.38;沒接過主線就用不到、照樣判得完;安裝檢查也提醒。"""
    c = _Cov()
    c.look()
    host = c.m._review_cover_host

    def old(mod, root):
        h = host(mod, root)
        h.git_version = lambda: (2, 37)
        return h
    c.m._review_cover_host = old
    try:
        _cov_ok("S23 沒接主線", c.passed())
        (c.docs / ".governance-log.jsonl").write_text("", encoding="utf-8")
        c.main(lambda: c.r("other.py", "A = 1", "A = 9"))
        _cov_blocked("S23 接過主線", c, c.passed(), "2.37", "2.38")
    finally:
        c.m._review_cover_host = host
    import types
    keep = c.m._lens_git
    for ver, warn in (("git version 2.37.1", True), ("git version 2.38.0", False)):
        c.m._lens_git = lambda *a, ver=ver, **k: types.SimpleNamespace(returncode=0, stdout=ver, stderr="")
        try:
            line = c.m._enforcement_git_line(c.root)
        finally:
            c.m._lens_git = keep
        check(f"S23 安裝檢查 {ver}", ("2.38 以上" in line) == warn, line)


# ── 派補看輪、問閘、超過上限 ──

@_cov_on
def t_cover_next_dispatches():
    """[S14] 內容又變 → loop next 派補看輪:標準一席、高風險兩席,點名檔、印增量凍結指令與省事的出口。"""
    import json as _j
    for tier, want in (("standard", ["單reviewer"]), ("high", ["鏡頭1", "資安"])):
        c = _Cov(tier)
        c.look(sev="minor", folded=1)
        seen = c.head()
        c.edit()
        r = c.next()
        check(f"S14 {tier} 回派工、點名檔、印指令", all(x in r.stdout for x in ("plant-canary", "app.py", f"--from {seen}", "附理由接受")), r.stdout[-900:])
        js = _j.loads(c.cli("loop", "next", c.loop, "--repo", str(c.root), "--spec", str(c.mats[-1]), "--json", vault=c.vault).stdout)
        check(f"S14 {tier} 派這幾席", [s["slot"] for s in js["roster"]["seats"]] == want, str(js.get("roster"))[:400])
    for name, rounds, ts in (("上限後第一輪", 3, None), ("生效日前就開始", 1, _cov_iso(-3))):
        c = _Cov()
        for _ in range(rounds):
            c.look(*(["--from", seen] if c.rows else []), sev="minor", folded=1, ts=ts)
            seen = c.head()
            c.w("fix.py", f"n = {len(c.rows)}\n")
            c.c("fix")
        r = c.next()
        check(f"S14 {name}也回派工", "plant-canary" in r.stdout and "fix.py" in r.stdout, r.stdout[-700:] + r.stderr[-300:])


@_cov_on
def t_cover_disposal_hint():
    """[S15] 內容又變時處置閘照舊回通過,但不說可以收、不寫收斂記號;沒變時照寫。"""
    c = _Cov()
    c.look(sev="minor", folded=1)
    r = c.gate()
    check("S15 沒變 → 過、寫一筆記號", r.returncode == 0 and c.marks() == 1, r.stdout[-600:])
    (c.docs / ".governance-log.jsonl").write_text("", encoding="utf-8")
    c.edit()
    r = c.gate()
    check("S15 又變 → 判定照舊過、點名檔", r.returncode == 0 and "app.py" in r.stdout and "[fix-recheck]" in r.stdout, r.stdout[-900:])
    check("S15 又變 → 不說可以收、沒有記號", "可以收" not in r.stdout and c.marks() == 0, r.stdout[-600:])


@_cov_on
def t_cover_over_cap_goes_to_human():
    """[S16] 超過上限又變 → 三個地方都交給人;人裁再開一輪之後記得進去。"""
    for sev in ("major", "minor"):
        c = _Cov()
        for _ in range(4):
            c.look(*(["--from", seen] if c.rows else []), sev=sev, folded=1)
            seen = c.head()
            c.w("fix.py", f"n = {len(c.rows)}\n")
            c.c("fix")
        r = c.next()
        check(f"S16 {sev}:loop next 交給人", "cap-reached" in r.stdout and "cap-decision" in r.stdout, r.stdout[-700:])
        _cov_blocked(f"S16 {sev}:記通過", c, c.passed(), "cap-decision")
        _r, spec = c.freeze("--from", seen)
        before = c.ledger.read_bytes()
        r = _cov_record(c, spec, rnd="r5")
        check(f"S16 {sev}:直接記第 5 輪 → 拒收", r.returncode == 2 and c.ledger.read_bytes() == before and "cap-decision" in r.stderr, r.stderr[-500:])
        c.decide("extra-round")
        ev = {"ts": _cov_iso(), "gate": "loop-retro", "kind": "retro-skipped", "loop": c.loop, "rounds": ["r1", "r2", "r3", "r4"], "note": "測試不寫回顧的理由", "hard": False}
        r = c.cli("loop", "retro", c.loop, "--skip", "--note", "這次是測試,不寫回顧", "--repo", str(c.root), vault=c.vault)
        check(f"S16 {sev}:前置 回顧記得進去", r.returncode == 0, r.stderr[-400:] + str(ev)[:0])
        r = _cov_record(c, spec, rnd="r5")
        check(f"S16 {sev}:人裁後收得進去", r.returncode == 0 and c.ledger.read_bytes() != before, r.stderr[-600:])


@_cov_on
def t_cover_next_light():
    """[S32] 輕量:一筆而內容又變 → 再派一席、範本不帶輪次;已兩筆 → 換 -std 新編號、第三筆拒收;都不叫人記人裁、不寫記號。"""
    c = _Cov("light")
    c.look()
    seen = c.head()
    c.edit()
    r = c.next()
    check("S32 一筆 → 再派一席", "plant-canary" in r.stdout and "app.py" in r.stdout, r.stdout[-900:])
    check("S32 一筆 → 範本不帶輪次、不叫人記人裁", " --round " not in r.stdout and "cap-decision" not in r.stdout, r.stdout[-900:])
    check("S32 一筆 → 閘不寫記號", c.gate().returncode == 0 and c.marks() == 0, "")
    c.look("--from", seen)
    c.edit("other.py", "A = 1", "A = 2")
    r = c.next()
    check("S32 兩筆 → 叫人開 -std 新編號", "code-x-std" in r.stdout and "cap-decision" not in r.stdout and "plant-canary" not in r.stdout, r.stdout[-700:])
    _cov_blocked("S32 兩筆", c, c.passed(), "code-x-std")
    _r, spec = c.freeze("--from", seen)
    before = c.ledger.read_bytes()
    r = _cov_record(c, spec, rnd=None, seat="架構對齊-sonnet")
    check("S32 第三筆 → 拒收", r.returncode == 2 and c.ledger.read_bytes() == before and "code-x-std" in r.stderr, r.stderr[-400:])
    check("S32 都沒寫記號", c.marks() == 0, "")


@_cov_on
def t_cover_recheck_names_files():
    """[S35] 重大問題修完又順手改別的檔 → 複看時一起點名。"""
    c = _Cov()
    c.look(sev="major", folded=1)
    seen = c.head()
    c.r("app.py", "return 8\n", "return 80\n")
    c.edit("other.py", "A = 1", "A = 2")
    r = c.next()
    check("S35 loop next 點名修補與順手改的檔", all(x in r.stdout for x in ("plant-canary", "app.py", "other.py", f"--from {seen}")), r.stdout[-900:])
    _cov_blocked("S35 記通過", c, c.passed(), "other.py", "重大問題")
    c = _Cov()      # 重大問題只修在筆記裡:沒有要補看的程式,但修補還是要有人看
    c.look(sev="major", folded=1)
    seen = c.head()
    c.w("docs/kg-knowledge/Systems/n.md", "修正說明\n")
    c.c("只改筆記")
    r = c.next()
    check("S35 只修了筆記 → 凍上次看過之後的,不是整條分支", "plant-canary" in r.stdout and f"--from {seen}" in r.stdout, r.stdout[-900:])
    r, p = c.freeze("--from", seen)
    check("S35 那份材料看得到筆記的修補", r.returncode == 0 and "修正說明" in p.read_text(encoding="utf-8"), r.stderr[-300:])
    c = _Cov()      # 看過之後只多了帳本:從那一版接的話沒有東西可以印,要凍整份
    c.look(sev="major", folded=1)
    c.w("docs/.ledger/k/z.jsonl", "{}\n")
    c.c("只提交帳本")
    r = c.next()
    cmd = next((x[x.index("lumos code-loop freeze"):] for x in r.stdout.splitlines() if "lumos code-loop freeze --out" in x), "")
    check("S35 只多了帳本 → 印的指令不從上次接", cmd and "--from" not in cmd, r.stdout[-900:])
    r, _p = c.freeze()
    check("S35 照那句凍得出來", r.returncode == 0, r.stderr[-300:])
    c = _Cov()      # 直接在主線上工作:算不出分岔點,凍整份要給起點
    c.g("checkout", "-q", "-B", "main")
    c.look("--base", "root", sev="major", folded=1)
    c.w("docs/.ledger/k/z.jsonl", "{}\n")
    c.c("只提交帳本")
    r = c.next()
    cmd = next((x[x.index("lumos code-loop freeze"):] for x in r.stdout.splitlines() if "lumos code-loop freeze --out" in x), "")
    r = c.cli(*shlex.split(cmd)[1:]) if cmd else r
    check("S35 在主線上工作 → 印的指令照抄凍得出來", cmd and r.returncode == 0, cmd + r.stderr[-300:])


@_cov_on
def t_cover_templates():
    """[S33] 代碼審印的範本寫凍結的材料、不寫計劃筆記,補看輪帶 --tokens;設計審的範本與記號不變。"""
    c = _Cov()
    c.look(sev="minor", folded=1)
    c.edit()
    r = c.next()
    check("S33 代碼審沒有計劃筆記字樣", "計劃節點" not in r.stdout and "凍結的整份材料" in r.stdout, r.stdout[-900:])
    check("S33 補看輪範本帶 --tokens", "--tokens" in r.stdout, r.stdout[-900:])
    d = _Cov(loop="some-plan")
    d.w("docs/kg-knowledge/Projects/some-plan.md", "---\ntype: project\nstatus: doing\nlands_in:\n  - Systems/app\ntags:\n  - type/project\n  - status/doing\n---\n# some-plan\n\n第一段說明:這份計劃只改一句話。\n")
    d.c()
    d.look(sev="minor", folded=1, spec=d.vault / "Projects" / "some-plan.md")
    d.edit()
    r = d.gate()
    check("S33 設計審照舊收斂、寫記號", r.returncode == 0 and d.marks() == 1, r.stdout[-500:])
    r = d.cli("loop", "next", "other-plan", "--tier", "standard", "--orchestrator", "claude", vault=d.vault)
    check("S33 設計審的範本照舊寫計劃筆記", "--spec <計劃節點.md>" in r.stdout and "--tokens" not in r.stdout, r.stdout[-900:])


# ── 記帳 ──

@_cov_on
def t_cover_record_needs_spec():
    """[S25] 沒帶 --spec、不在過渡期而材料沒有第一行 → 拒收;過渡期內收下並提醒;記結局照收。"""
    c = _Cov()
    _r, spec = c.freeze()
    plain = spec.with_name("plain.patch")
    plain.write_bytes(spec.read_bytes().split(b"\n", 1)[1])
    before = c.ledger.read_bytes()
    r = _cov_record(c, None, spec)
    check("S25 沒帶 --spec → 拒收、帳不變", r.returncode == 2 and c.ledger.read_bytes() == before and "code-loop freeze" in r.stderr, r.stderr[-500:])
    r = _cov_record(c, plain)
    check("S25 新迴圈舊材料 → 拒收、帳不變", r.returncode == 2 and c.ledger.read_bytes() == before and "code-loop freeze" in r.stderr, r.stderr[-500:])
    r = _cov_record(c, spec, reviewed="0" * 64)
    check("S25 指紋填錯 → 拒收並印正確的", r.returncode == 2 and c.ledger.read_bytes() == before, r.stderr[-400:])
    r = _cov_record(c, spec)
    _cov_ok("S25 新材料", r)
    r = _cov_record(c, plain, seat="s2-sonnet")
    check("S25 同一輪改記舊材料 → 拒收", r.returncode == 2, r.stderr[-300:])
    c.w("big.txt", "一行\n" * 500)
    c.c()
    _r, other = c.freeze("--split", "300")
    r = _cov_record(c, other, seat="s2-sonnet")
    check("S25 同一輪改記另一份新材料 → 拒收", r.returncode == 2 and "另一份材料" in r.stderr, r.stderr[-300:])
    r = _cov_record(c, next(iter(sorted(other.parent.glob(other.stem + "-1of*.patch")))), rnd="r2")
    check("S25 --spec 填其中一包 → 拒收", r.returncode == 2 and "其中一包" in r.stderr, r.stderr[-300:])
    old = _Cov()
    old.look(header=False, ts=_cov_iso(-3))
    r = _cov_record(old, old.mats[0], rnd="r2")
    check("S25 過渡期內舊材料 → 收下並提醒", r.returncode == 0 and "code-loop freeze" in r.stderr, r.stderr[-500:])
    old = _Cov()
    old.look(ts=_cov_iso(-3))
    plain = old.mats[0].with_name("plain.patch")
    plain.write_bytes(b"diff --git a/x b/x\n")
    check("S25 用過新材料之後又記舊材料 → 拒收", _cov_record(old, plain, rnd="r2").returncode == 2, "")

    old = _Cov()      # 很舊的迴圈:每一筆都沒有輪次、也沒定分級
    _r, spec = old.freeze()
    old.look(header=False, ts=_cov_iso(-3))
    for k in ("round", "tier"):
        old.rows[0].pop(k)
    old.save()
    hand = old.mats[0]
    r = _cov_record(old, None, spec, rnd=None)
    check("S25 沒有輪次的舊迴圈漏帶 --spec → 講得出來、不當掉", r.returncode == 2 and "code-loop freeze" in r.stderr and "Traceback" not in r.stderr, r.stderr[-500:])
    r = _cov_record(old, hand, rnd=None)
    check("S25 沒有輪次的舊迴圈過渡期內用舊材料 → 收下並提醒", r.returncode == 0 and "過渡期" in r.stderr, r.stderr[-500:])

    for keep in (True, False):      # 最後一輪的材料讀不到時印的記帳範本:帳上沒有輪次就不帶,不然照抄會被「有的帶、有的不帶」擋
        rows = [{k: v for k, v in dict(r, spec_path=None, tier="standard").items() if keep or k != "round"} for r in c.rows or [{"loop": c.loop, "round": "r1", "auditor": "s1-sonnet"}]]
        got = "\n".join(c.m._review_cover_next_step(c.root, c.loop, rows, {"light": False, "rounds": 1}, c.loop, "x", "."))
        check(f"S25 記帳範本跟著帳上的寫法(有輪次={keep})", ("--round r2" in got) == keep and "--round" in got or not keep and "--round" not in got, got[:500])

    c = _Cov()      # 印出來的凍結指令照抄要走得通:手打的那份已經占了檔名
    c.look()
    seen = c.head()
    c.edit()
    plain = c.mats[0].with_name("r2-snapshot.patch")
    plain.write_bytes(b"diff --git a/x b/x\n")
    r = _cov_record(c, plain, rnd="r2")
    cmd = next(x for x in r.stderr.splitlines() if "code-loop freeze --out" in x).split("lumos ", 1)[1]
    line, cmd = cmd, shlex.split(cmd)
    check("S25 印的檔名沒被占用、帶看過的那一版", "--from" in cmd and seen in cmd and not (c.root / cmd[3]).exists(), " ".join(cmd))
    r = subprocess.run([sys.executable, GRAPHCTL, *cmd], capture_output=True, text=True, cwd=c.root / "guide")
    _cov_ok("S25 在子資料夾裡照抄凍結", r)
    check("S25 照抄凍的檔落在印的那個位置", (c.root / cmd[3]).exists(), " ".join(cmd))
    for where, at in ((".", c.root), ("..", c.root / "guide")):      # 專案路徑寫成相對的也要認得
        r = run_inproc("code-loop", "freeze", "--out", cmd[3], "--repo", where, "--from", seen, cwd=str(at))
        _cov_ok(f"S25 --repo {where} 凍同一份", r)
    check("S25 已經照抄凍好 → 再問一次印同一句", line in _cov_record(c, plain, rnd="r2").stderr, "")


@_cov_on
def t_cover_material_readable_downstream():
    """[S37] 含 UTF-16 與 Big5 檔的材料:凍結、記帳(帶處置與引句)、處置閘、凍結判定、記通過整條走真的指令。"""
    c = _Cov()
    c.w("u.csproj", "<a>系統</a>\n".encode("utf-16"))
    c.w("b5.cs", "// 中文\nint amount_total = 1;\n".encode("big5"))
    c.c()
    _r, spec = c.freeze()
    rpt = spec.with_name("rep.md")
    rpt.write_text("severity: minor\n## f1\nseverity: minor\n引句:「int amount_total = 1;」\n", encoding="utf-8")
    import hashlib as _h
    r = c.cli("canary", "record", "none", "--loop", c.loop, "--round", "r1", "--auditor", "s1-sonnet", "--severity", "minor", "--findings-set", "f1",
              "--folded-set", "none", "--accepted-set", "f1", "--accept-reason", "f1=影響很小,這次先不改", "--refuted-set", "none", "--finding-seat", "f1=s1-sonnet",
              "--report", str(rpt), "--snapshot", str(spec), "--spec", str(spec), "--reviewed", _h.sha256(spec.read_bytes()).hexdigest(),
              "--tier", "standard", "--orchestrator", "claude", vault=c.vault)
    _cov_ok("S37 記帳", r)
    c.mats.append(spec)
    _cov_ok("S37 引句核對", c.cli("quote-check", str(rpt), "--spec", str(spec)))
    _cov_ok("S37 處置閘", c.gate())
    c.c("卷證")
    r = c.cli("loop", "replay", c.loop, "--freeze", "--spec", str(spec), "--repo", str(c.root), vault=c.vault)
    _cov_ok("S37 凍結判定", r)
    r = c.cli("code-loop", "pass", "--note", "n", "--loop", c.loop, "--repo", str(c.root))
    _cov_ok("S37 記通過", r)


# ── 通過紀錄那一格與推送檢查 ──

@_cov_on
def t_cover_record_cell():
    """[S17] 那一格的內容指紋:同內容不同提交相同;改一字、改權限、主線動到同一支檔不同。"""
    c = _Cov()

    def cell():
        c.rows.clear()
        c.look(rnd=f"r{c.n + 1}")
        _cov_ok("S17 記通過", c.passed())
        return c.gov("code-loop", "passed")[-1]["reviewed"]
    a = cell()
    check("S17 欄位齊", set(a) == {"v", "base", "content", "round", "by", "from", "written_at"} and a["v"] == 1 and a["by"] == "review"
          and a["from"] == "mainline" and a["base"] == c.g("rev-parse", "main") and len(a["content"]) == 64, str(a))
    marker = _codeloop_read(str(c.root), "feat")
    check("S17 本機記號也有同一格", marker["reviewed"] == a, str(marker))
    c.g("commit", "-q", "--amend", "-m", "換說明")
    check("S17 同內容不同提交 → 相同", cell()["content"] == a["content"], "")
    c.edit()
    b = cell()["content"]
    check("S17 改一字 → 不同", b != a["content"], "")
    (c.root / "app.py").chmod(0o755)      # 內容已經不同的檔再改權限:只有把模式算進指紋才看得出來
    c.c()
    d = cell()["content"]
    c.c("帳本")
    check("S17 改權限 → 不同", d not in (a["content"], b), "")
    c.main(lambda: c.r("run.sh", "echo 1", "echo 2"))
    e = cell()
    check("S17 主線動了分支沒碰的檔 → 指紋相同、起點不同(所以兩個都要比)", e["base"] != a["base"] and e["content"] == d, str(e))
    c.c("帳本")
    c.main(lambda: c.r("app.py", "return 1\n", "return 111\n"))
    c.c("帳本")
    f = cell()
    c.w("docs/kg-knowledge/Systems/n.md", "---\ntype: system\n---\n# n\n")
    c.c("筆記")
    check("S17 只改筆記 → 不用補看,但指紋不同", c.files() == "seen" and cell()["content"] != f["content"], "")
    check("S17 主線動了分支也改過的檔 → 起點與指紋都不同", f["base"] != e["base"] and f["content"] != d, str(f))


@_cov_on
def t_cover_seat_names():
    """[S8] 不算人數的席位用跟處置閘同一支認:帳上出現過的寫法都認得,資安照舊要整段相等。"""
    m = _Cov().m
    for want, names in ((None, ("架構對齊-sonnet", "架構對齊r2-sonnet", "架構對齊甲二-sonnet", "架構-codex", "arch-sonnet", "codex-architecture", "外家-codex", "外家codex",
                                "外家備援-gemini", "外家否決2-codex", "外家finder-codex", "spec-conformance-sonnet")),
                        ("security", ("資安-sonnet", "s4-資安-gpt-5.6-terra", "codex-security", "資安-架構對齊-closure-codex")),
                        ("review", ("s1-sonnet", "正確性-sonnet", "search-sonnet", "通才-codex", "", None))):
        for n in names:
            check(f"S8 席名 {n} → {want}", m._review_cover_seat(n, False) == want, str(m._review_cover_seat(n, False)))
    check("S8 處置閘認席照舊整段相等", not m._auditor_matches_slot("架構對齊r2-sonnet", "架構對齊") and not m._auditor_matches_slot("資安審-sonnet", "資安"), "")


def _cov_good_cell(**kw):
    return {"v": 1, "base": "a" * 40, "content": "b" * 64, "round": "r1", "by": "review", "from": "mainline", "written_at": _cov_iso(), **kw}


def _cov_check_repo(d):
    """高風險、題目都答好、沒有審查帳的小專案,記一筆通過 → 回 改那一格 的函式。"""
    import json as _j
    _make_high_tier_repo(d)
    r = run_inproc("code-loop", "pass", "--note", "n", "--repo", d)
    assert r.returncode == 0, r.stderr

    def patch(cell, **ev):
        """cell=None 拿掉那一格;其他鍵蓋在紀錄上。治理帳與本機記號一起改。"""
        p = Path(d) / "docs" / ".governance-log.jsonl"
        rows = [_j.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
        marks = list((Path(d) / "governance" / "code-loop").glob("*.json"))
        docs = [(m, _j.loads(m.read_text(encoding="utf-8"))) for m in marks]
        for rec in [*(e for e in rows if e.get("gate") == "code-loop" and e.get("kind") in ("passed", "skipped")), *(x for _m, x in docs if "status" in x)]:
            rec.pop("reviewed", None)
            if cell is not None:
                rec["reviewed"] = cell
            rec.update(ev if "status" not in rec else {("status" if k == "kind" else k): v for k, v in ev.items()})
        p.write_text("".join(_j.dumps(e, ensure_ascii=False) + "\n" for e in rows), encoding="utf-8")
        for m, x in docs:
            m.write_text(_j.dumps(x, ensure_ascii=False), encoding="utf-8")
    return patch


@_cov_on
def t_cover_check_high():
    """[S18] 高風險的推送檢查看那一格:缺、形狀不對、過渡格寫得太晚就擋;舊紀錄與略過照放;標準級不受影響。"""
    m = _load_lumos_inproc()
    late = {"by": "grace", "why": "no-header", "content": None, "base": None, "from": None}
    for name, cell, ev, ok in (
            ("有格", _cov_good_cell(), {}, True), ("缺格", None, {}, False), ("形狀不對", _cov_good_cell(v=2), {}, False), ("不是物件", "review", {}, False),
            ("內容指紋是空的", _cov_good_cell(content=None), {}, False), ("人裁接受但指紋是空的", _cov_good_cell(by="accept-risk", content=None), {}, False),
            ("當時沒核對", _cov_good_cell(by="not-judged"), {}, False), ("沒有審查帳", _cov_good_cell(by="no-ledger"), {}, False),
            ("寫入時間讀不動", _cov_good_cell(written_at="昨天"), {}, False), ("過渡格", _cov_good_cell(**late), {}, True),
            ("過渡格寫在第 8 天", _cov_good_cell(**late, written_at=_cov_iso(6.5)), {}, False),
            ("提交時間很早但那一格是現在寫的", _cov_good_cell(v=2), {"ts": _cov_iso(-9)}, False),
            ("生效日前缺格", None, {"ts": _cov_iso(-5)}, True), ("略過", None, {"status": "skipped"}, True)):
        rec = {"status": "passed", "ts": _cov_iso(), **({} if cell is None else {"reviewed": cell}), **ev}
        why, _note = m._codeloop_record_cell(rec)
        check(f"S18 {name} → {'放' if ok else '擋'}", (why is None) == ok, str(why))
    with tempfile.TemporaryDirectory() as d:
        patch = _cov_check_repo(d)
        ask = lambda: run_inproc("code-loop", "check", "--repo", d)
        r = ask()
        check("S18 整條流程:沒有核對過內容的紀錄 → 擋、講怎麼補", r.returncode == 1 and "tier=high" in r.stdout + r.stderr and "重跑 code-loop pass" in r.stdout + r.stderr,
              (r.stdout + r.stderr)[-700:])
        patch(_cov_good_cell(**{"from": "given"}), ts=_cov_iso())
        r = ask()
        check("S18 整條流程:起點人給的 → 放並寫明", r.returncode == 0 and "起點是人給的" in r.stdout + r.stderr, (r.stdout + r.stderr)[-500:])
    with tempfile.TemporaryDirectory() as d:
        _make_standard_tier_repo(d)
        check("S18 標準級照舊不要求", run_inproc("code-loop", "check", "--repo", d).returncode == 0, "")


@_cov_on
def t_cover_check_merge_side():
    """[S19] 合併提交認合進來那一側的紀錄時,那一格照同一套規則看;較早的高風險紀錄只補分級、不補這一格。"""
    import json as _j
    with tempfile.TemporaryDirectory() as d:
        start, tip = _mp_feature(d)
        p = Path(d) / "docs" / ".governance-log.jsonl"

        def ask(fn):
            """把分支上那筆通過紀錄改成 fn 要的樣子、重新合併,再問推送檢查。"""
            _mp_git(d, "checkout", "-q", "-f", "feat/codeloop-guard-test")
            _mp_git(d, "reset", "-q", "--hard", tip)
            rows = [_j.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
            fn(rows, next(e for e in reversed(rows) if e.get("gate") == "code-loop" and e.get("kind") == "passed"))
            p.write_text("".join(_j.dumps(e, ensure_ascii=False) + "\n" for e in rows), encoding="utf-8")
            _mp_commit_all(d, "帳本")
            _mp_git(d, "checkout", "-q", "main")
            _mp_git(d, "reset", "-q", "--hard", start)
            rc, _v, said = _mp_check(d, start, _mp_merge(d))
            return rc, said[-900:]

        def good(_rows, e):
            e["reviewed"], e["ts"] = _cov_good_cell(), _cov_iso()

        def bare(_rows, e):
            e.pop("reviewed", None)
            e["ts"] = _cov_iso()

        def early(rows, e):
            bare(rows, e)
            rows.insert(rows.index(e), dict(e, anchor_tier="high", nodes=["code-h"], reviewed=_cov_good_cell()))
        rc, said = ask(good)
        check("S19 有格 → 放", rc == 0, said)
        for name, fn in (("缺格", bare), ("缺格而有較早的高風險紀錄", early)):
            rc, said = ask(fn)
            check(f"S19 {name} → 擋,講的是這一格", rc != 0 and "沒有記下審過的是哪一版" in said, said)


# ── 生效日與過渡 ──

@_cov_on
def t_cover_grace_window():
    """[S20] 過渡只給生效日前開始、沒用過新材料的迴圈,而且只有 7 天。"""
    c = _Cov()
    c.look(header=False, ts=_cov_iso(-3))
    c.edit()
    r = c.passed()
    check("S20 過渡內 → 放並印比不了、寫進紀錄", r.returncode == 0 and "比不了" in r.stdout and c.gov("code-loop", "passed")[-1]["reviewed"]["by"] == "grace", r.stdout + r.stderr[-500:])
    (c.docs / ".governance-log.jsonl").write_text("", encoding="utf-8")
    with _cov_env(LUMOS_REVIEW_COVER_SINCE=_cov_iso(-7)):
        c.rows[0]["ts"] = _cov_iso(-9)
        c.save()
        _cov_blocked("S20 滿 7 天", c, c.passed(), "code-loop freeze")
    c.rows[0]["ts"] = _cov_iso()
    c.save()
    _cov_blocked("S20 生效日後才開始", c, c.passed(), "code-loop freeze")
    c = _Cov()
    c.look(header=False, ts=_cov_iso(-3))
    seen = c.head()
    c.edit()
    c.look(ts=_cov_iso(-0.5))
    c.look(header=False)
    c.edit("other.py", "A = 1", "A = 2")
    _cov_blocked("S20 中間用過新材料", c, c.passed(), "other.py")
    mod = c.m._review_cover_module()
    now = 1_000_000
    check("S20 有一列時間讀不動 → 沒有過渡", mod.grace(now - 1, now, [now - 9, None], 7) is False and mod.grace(now - 1, now, [now - 9], 7), seen[:0])
    check("S20 滿第 7 天那一刻 → 沒有過渡", not mod.grace(now - 7 * _COV_DAY, now, [0], 7) and mod.grace(now - 7 * _COV_DAY + 1, now, [0], 7), "")


@_cov_on
def t_cover_since_not_settable():
    """[S20] 執行器以外,自己把生效日設到遠期沒有作用:照內建的日期判,推送前會講這個設定無效。
    翻紅釘:直接讀環境變數 → 紅。"""
    c = _Cov()
    c.look()
    c.edit()
    keep, c.m._REVIEW_COVER_SINCE = c.m._REVIEW_COVER_SINCE, _cov_iso(-1)      # 不靠正式的生效日是不是已經過了
    under, c.m._kt_under_test_runner = c.m._kt_under_test_runner, lambda: False
    try:
        with _cov_env(LUMOS_REVIEW_COVER_SINCE="2099-01-01"):
            ok, fr = _cov_table_judge(c)
            check("S20 自己設到遠期 → 照樣擋", not ok and fr["judged"], f"{fr['verdict']} {fr['why']}")
            check("S20 推送前講這個設定無效", any("LUMOS_REVIEW_COVER_SINCE" in x for x in c.m._env_test_only_notice("x")), "")
    finally:
        c.m._REVIEW_COVER_SINCE, c.m._kt_under_test_runner = keep, under


@_cov_on
def t_cover_grace_no_renewal():
    """[S21] 生效日前開始的舊編號,截止之後再記新的一輪也沒有過渡。"""
    with _cov_env(LUMOS_REVIEW_COVER_SINCE=_cov_iso(-8)):
        c = _Cov()
        c.look(header=False, ts=_cov_iso(-10))
        c.look(header=False)
        _cov_blocked("S21", c, c.passed(), "code-loop freeze")


def t_cover_disable_and_reenable():
    """[S36] 常數改到遠期就整格不看;改成重啟那天之後,停用期間與更早的紀錄照放,之後的照看,而且過渡天數 0 時舊編號沒有過渡。"""
    m = _load_lumos_inproc()
    keep = m._REVIEW_COVER_SINCE, m._REVIEW_COVER_GRACE_DAYS
    recs = [{"status": "passed", "ts": _cov_iso(-d)} for d in (9, 5, 2)] + [{"status": "passed", "ts": _cov_iso(-5), "reviewed": _cov_good_cell(by="not-judged", content=None, written_at=_cov_iso(-5))},
                                                                          {"status": "passed", "ts": _cov_iso(-5), "reviewed": _cov_good_cell()}]
    with _cov_env(LUMOS_REVIEW_COVER_SINCE=None):
        _os_mod.environ.pop("LUMOS_REVIEW_COVER_SINCE", None)
        try:
            m._REVIEW_COVER_SINCE = "9999-12-31T00:00:00+08:00"
            check("S36 停用 → 全放", all(m._codeloop_record_cell(r)[0] is None for r in recs), "")
            m._REVIEW_COVER_SINCE, m._REVIEW_COVER_GRACE_DAYS = _cov_iso(-1), 0
            check("S36 重啟 → 停用期間與更早的全放", all(m._codeloop_record_cell(r)[0] is None for r in recs), "")
            why = m._codeloop_record_cell({"status": "passed", "ts": _cov_iso()})[0]
            check("S36 重啟後缺格 → 擋", bool(why) and why.startswith(m._CODELOOP_TIER_REASON_HEAD), str(why))
            check("S36 重啟後舊編號沒有過渡", not m._review_cover_grace(m._review_cover_module(), [{"ts": _cov_iso(-9)}], time.time()), "")
        finally:
            m._REVIEW_COVER_SINCE, m._REVIEW_COVER_GRACE_DAYS = keep


# ── 統計與手冊 ──

@_cov_on
def t_cover_stats():
    """[S22] gov --stats 從第二輪起數補看與複看,各印輪數、token、又找到重大的輪數、後來記了人裁的迴圈數。"""
    c = _Cov()
    for sev, ts, tok in (("clean", None, 10), ("minor", None, 100), ("major", None, 300), ("minor", None, 50)):
        c.look(sev=sev, ts=ts, tokens=tok, folded=1 if sev != "clean" else 0)
    c.decide("extra-round")
    old = c.loop
    c.loop = "code-old"
    c.look(rnd="r1", ts=_cov_iso(-3), tokens=5)
    c.look(rnd="r2", ts=_cov_iso(-3), tokens=70)
    r = c.cli("gov", "--stats", vault=c.vault)
    lines = [x.strip() for x in r.stdout.splitlines()]
    want = "補看:2 輪;又找到重大 1 輪;token 合計 400、中位 200(沒填齊 0 輪);後來記了人裁的迴圈 1 個"
    check("S22 補看那一行", want in lines, str([x for x in lines if x.startswith(("補看", "複看"))]) + old[:0])
    check("S22 複看另列、生效日前的不算", "複看:1 輪;又找到重大 0 輪;token 合計 50、中位 50(沒填齊 0 輪);後來記了人裁的迴圈 1 個" in lines,
          str([x for x in lines if x.startswith(("補看", "複看"))]))


def t_cover_docs():
    """[S24] 手冊與程式只剩新的凍結指令;舊的手打指令與「只剩小問題就能記通過」的說法都不在了。"""
    repo = Path(GRAPHCTL).resolve().parent.parent
    texts = {str(p.relative_to(repo)): p.read_text(encoding="utf-8") for d in ("skills/lumos-code-loop", "skills/lumos-design-loop", "skills/lumos-project-notes")
             for p in (repo / d).rglob("*.md") if p.name != "history.md"}
    texts["scripts/lumos"] = Path(GRAPHCTL).read_text(encoding="utf-8")
    for old in ("git -c core.quotePath=false diff -U10", "_EVIDENCE_FREEZE_DIFF_CMD"):
        check(f"S24 沒有舊的凍結指令({old})", not [k for k, t in texts.items() if old in t], str([k for k, t in texts.items() if old in t]))
    check("S24 凍結章寫新指令", "lumos code-loop freeze --out" in texts["skills/lumos-code-loop/freeze.md"], "")
    rec = texts["skills/lumos-code-loop/record.md"]
    check("S24 記帳章講內容又變就要補看", "補看" in rec and "只剩小問題" in rec, "")
