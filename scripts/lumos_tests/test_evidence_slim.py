# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_evidence_slim:新工作區自動瘦身與證據大小上限(Projects/新工作區自動瘦身與證據上限_計劃)。
# 由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行;改完要跑 lumos anchor approve。
# 名詞:瘦=審查證據的迴圈資料夾沒放到磁碟;舊提交=裡面沒有補取模組的提交,它的 lumos 不會自己補。
# ruff: noqa: F821
import json
import re
import shlex
import shutil

_EVSL_SCRIPTS = Path(GRAPHCTL).resolve().parent
_EVSL_RR = "governance/review-reports"
_EVSL_BASE = ["/*", f"!/{_EVSL_RR}/*/"]
_EVSL_LOOPS = {"甲", "乙", "丙"}


class _Evsl:
    """主目錄(完整,main 分支有一個舊提交加一個有補取模組的提交)、它的遠端 up、掛鉤指到這份 lumos 旁邊那個資料夾。"""

    def __init__(self, names=("甲", "乙", "丙"), files=("r1-a.md", "r1-intake.md"), hooks=True):
        self.top = Path(tempfile.mkdtemp(prefix="gctl-evsl-")).resolve()
        self.main = self.top / "main"
        self.main.mkdir()
        self.git(self.main, "init", "-q", "-b", "main")
        for k, v in (("user.email", "t@t"), ("user.name", "t"), ("core.quotePath", "true")):
            self.git(self.main, "config", k, v)
        self.write(self.main, {"keep/k.txt": "k\n", f"{_EVSL_RR}/loose.md": "散檔\n", **{f"{_EVSL_RR}/{n}/{f}": f"{n}/{f}\n" for n in names for f in files}})
        self.old = self.commit(self.main, "old")
        self.write(self.main, {"scripts/evidence_sparse.py": "# 有這支檔=這個提交的 lumos 會自己補\n"})
        self.new = self.commit(self.main, "new")
        if hooks:
            self.git(self.main, "config", "core.hooksPath", str(_EVSL_SCRIPTS / "hooks"))

    def git(self, root, *a, ok=True, **kw):
        return _evsp_git(root, *a, ok=ok, **kw)

    def out(self, root, *a):
        return self.git(root, *a).stdout.decode("utf-8", "replace").strip()

    def write(self, root, files):
        for rel, body in files.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_bytes(body if isinstance(body, bytes) else body.encode())

    def commit(self, root, msg="x"):
        self.git(root, "add", "-A")
        self.git(root, "commit", "-qm", msg)
        return self.out(root, "rev-parse", "HEAD")

    def tree(self, name, frm=None, at="main", ok=True):
        """git worktree add,回 (資料夾, 執行結果)。"""
        w = self.top / name
        return w, self.git(frm or self.main, "worktree", "add", "-q", "-b", f"b-{name}", str(w), at, ok=ok)

    def rules(self, w):
        p = Path(self.out(w, "rev-parse", "--path-format=absolute", "--git-path", "info/sparse-checkout"))
        return p.read_text(encoding="utf-8").splitlines() if p.is_file() else None

    def dirty(self, w):
        return self.out(w, "status", "--porcelain")

    def close(self):
        shutil.rmtree(self.top, ignore_errors=True)


def _evsl_on(w):
    """磁碟上有檔的迴圈資料夾名(合成寫法)。"""
    return _evsp_on_disk(w)


def _evsl_slim(w, *a):
    return run_inproc("evidence", "slim", *a, cwd=w)


def _evsl_case(fn, **kw):
    e = _Evsl(**kw)
    try:
        fn(e)
    finally:
        e.close()


def _evsl_bad_git():
    """兩種叫不成 git:逾時(回 None)、離開碼不是 0。每種是「參數裡有這個字才壞」的包裝,給 _evsp_patched("_lens_git", …) 用。"""
    real = _load_lumos_inproc()._lens_git

    def make(got):
        return lambda word: lambda *a, **kw: got if word in a else real(*a, **kw)
    return [("逾時", make(None)), ("離開碼 9", make(subprocess.CompletedProcess([], 9, b"", b"boom")))]


def _evsl_fake_git(e, when, then="exit 9"):
    """PATH 前面放一支假 git(git 叫掛鉤時會把自己的路徑排更前面,所以掛鉤要直接跑):參數含 when(shell 樣式)時做 then,其他照跑真的。回要帶的環境。"""
    d = e.top / "fakebin"
    d.mkdir(exist_ok=True)
    (d / "git").write_text(f'#!/bin/bash\ncase " $* " in {when}) {then} ;; esac\nexec "{shutil.which("git")}" "$@"\n', encoding="utf-8")
    (d / "git").chmod(0o755)
    return {**os.environ, "PATH": f"{d}:{os.environ['PATH']}"}


def t_evslim_new_worktree():
    """[S1] 從完整的、瘦的、還原過的工作區各開一個新的,都是瘦的。翻紅釘:掛鉤不叫 auto → 全紅;從瘦的再開不重設 → 規則那條紅。"""
    def go(e):
        w, r = e.tree("w1")
        check("S1 從完整的主目錄開:迴圈都不在磁碟,散檔與程式在", _evsl_on(w) == set() and (w / _EVSL_RR / "loose.md").is_file() and (w / "keep/k.txt").is_file(), str(_evsl_on(w)) + str(r.stderr))
        check("S1 git status 乾淨、規則剛好兩行", e.dirty(w) == "" and e.rules(w) == _EVSL_BASE, f"{e.dirty(w)} {e.rules(w)}")
        check("S1 主目錄三個都在、沒有稀疏取出", _evsl_on(e.main) == _EVSL_LOOPS and e.rules(e.main) is None, str(_evsl_on(e.main)))
        r = run_inproc("evidence", "fetch", "甲", cwd=w)
        check("S1 前置:補取過一個", _evsl_on(w) == {"甲"}, r.stdout + r.stderr)
        w2, _ = e.tree("w2", frm=w)
        check("S1 從瘦的、補取過的再開:三個都不在、規則重設成兩行", _evsl_on(w2) == set() and e.rules(w2) == _EVSL_BASE and e.dirty(w2) == "", f"{_evsl_on(w2)} {e.rules(w2)}")
        check("S1 原來那個不變", _evsl_on(w) == {"甲"}, str(_evsl_on(w)))
        e.git(w, "sparse-checkout", "disable")
        w3, _ = e.tree("w3", frm=w)
        check("S1 從還原過的再開:一樣是瘦的", _evsl_on(w3) == set() and e.dirty(w3) == "", str(_evsl_on(w3)))
        w4 = e.top / "w4"                # Orca 的快速開法:先不取檔、自己把檔放好、最後補叫一次掛鉤
        e.git(e.main, "worktree", "add", "--no-track", "--no-checkout", "--lock", "--reason", "x", "-b", "w4", str(w4))
        e.git(w4, "reset", "-q", "--hard", "--no-recurse-submodules")
        e.git(e.main, "worktree", "unlock", str(w4))
        check("S1 前置:補叫掛鉤之前是完整的", _evsl_on(w4) == _EVSL_LOOPS, str(_evsl_on(w4)))
        e.git(w4, "hook", "run", "--ignore-missing", "post-checkout", "--", "0" * 40, e.out(w4, "rev-parse", "HEAD"), "1")
        check("S1 照 Orca 的快速開法:一樣是瘦的", _evsl_on(w4) == set() and e.dirty(w4) == "", str(_evsl_on(w4)))
    _evsl_case(go)


def t_evslim_refuses_dirty():
    """[S2] 證據有沒提交的改動或沒追蹤的檔就不收,一個檔都不動。翻紅釘:拿掉那道檢查 → 三種都紅。"""
    def go(e):
        for kind in ("沒暫存", "已暫存", "未追蹤"):
            w, _ = e.tree({"沒暫存": "a", "已暫存": "b", "未追蹤": "c"}[kind])
            e.git(w, "sparse-checkout", "disable")
            f = w / _EVSL_RR / "乙" / ("new.md" if kind == "未追蹤" else "r1-a.md")
            f.write_text("改過\n", encoding="utf-8")
            if kind == "已暫存":
                e.git(w, "add", "-A")
            rules = e.rules(w)
            r = _evsl_slim(w)
            check(f"S2 {kind}:擋下、改動還在、規則不變、三個都在", r.returncode == 2 and f.read_text(encoding="utf-8") == "改過\n" and e.rules(w) == rules and _evsl_on(w) == _EVSL_LOOPS, r.stdout + r.stderr)
        w, _ = e.tree("d")
        e.git(w, "sparse-checkout", "disable")
        ex = Path(e.out(w, "rev-parse", "--path-format=absolute", "--git-path", "info/exclude"))
        ex.parent.mkdir(exist_ok=True)
        ex.write_text("*.log\n", encoding="utf-8")
        (w / _EVSL_RR / "乙" / "x.log").write_text("log", encoding="utf-8")
        r = _evsl_slim(w)
        check("S2 只有被忽略的檔:照收,那個檔還在", r.returncode == 0 and (w / _EVSL_RR / "乙" / "x.log").is_file() and not (w / _EVSL_RR / "乙" / "r1-a.md").exists(), r.stdout + r.stderr)
    _evsl_case(go)


def t_evslim_stays_small():
    """[S3] 併主線、變基帶進的新迴圈不會寫到磁碟;健檢放進範圍的檔種例外。翻紅釘:規則改成逐一列名 → 前兩條紅。"""
    def go(e):
        w, _ = e.tree("w1")
        e.write(w, {"mine.txt": "m\n"})
        e.commit(w, "mine")
        e.write(e.main, {f"{_EVSL_RR}/新一/r1-a.md": "n\n"})
        e.commit(e.main, "new loop")
        e.git(w, "merge", "-q", "--no-edit", "main")
        check("S3 併主線:新迴圈在版本庫、不在磁碟、狀態乾淨", "新一" in e.git(w, "ls-files", "-z").stdout.decode() and _evsl_on(w) == set() and e.dirty(w) == "", str(_evsl_on(w)))
        w2, _ = e.tree("w2", at="main~1")
        e.write(w2, {"mine2.txt": "m\n"})
        e.commit(w2, "mine2")
        e.git(w2, "rebase", "-q", "main")
        steps, t = [], _evsp_tree(w)
        real = t._git
        t._git = lambda root, *a, **kw: (steps.append(a), real(root, *a, **kw))[1]
        t.slim()
        check("S3 已經瘦的再收:不會先把證據全部寫回磁碟", not any("sparse-checkout" in a and "set" in a for a in steps) and any("reapply" in a for a in steps), str(steps))
        check("S3 變基:一樣", "新一" in e.git(w2, "ls-files", "-z").stdout.decode() and _evsl_on(w2) == set() and e.dirty(w2) == "", str(_evsl_on(w2)))
        _evsp_tree(w).fetch(globs=("*intake*.md",))          # 健檢入口補取的寫法
        e.write(e.main, {f"{_EVSL_RR}/新二/r1-a.md": "n\n", f"{_EVSL_RR}/新二/r1-intake.md": "n\n"})
        e.commit(e.main, "new loop 2")
        e.git(w, "merge", "-q", "--no-edit", "main")
        d = w / _EVSL_RR / "新二"
        check("S3 健檢跑過之後併主線:收貨紀錄在、席報告不在", (d / "r1-intake.md").is_file() and not (d / "r1-a.md").exists() and e.dirty(w) == "", str(sorted(p.name for p in d.glob("*"))))
    _evsl_case(go)


class _EvslKilled(BaseException):
    pass


def _evsl_files(w):
    return sum(p.is_file() for p in (w / _EVSL_RR).rglob("*"))


def _evsl_cut(e, w, at, disturb=False, kill=None):
    """瘦身走到第 at 次會改東西的 git 之前就斷掉(行程被終止);kill 給了就在最後一步、磁碟上少了 kill 個檔時殺掉那支 git(不靠秒數:機器忙閒不同會斷不到途中)。
    disturb=最後一步之前有別的程式寫了索引。"""
    m = _load_lumos_inproc()
    m._EVIDENCE_TREES.clear()
    t = m._evidence_tree(w)
    real, n, full = t._git, [0], _evsl_files(w)

    def git(root, *a, **kw):
        i = next((k for k, x in enumerate(a) if x in ("sparse-checkout", "update-index")), None)
        if i is not None and "check-rules" not in a:
            last = "reapply" in a
            if last and disturb:
                os.utime(w / "keep/k.txt")
                e.git(w, "status")
            if n[0] == at or (last and kill is not None):
                if kill is not None:
                    p = subprocess.Popen(["git", "-C", str(w), *a], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    while p.poll() is None and full - _evsl_files(w) < kill:
                        pass
                    p.kill()
                    p.wait()
                raise _EvslKilled
            n[0] += 1
        return real(root, *a, **kw)
    t._git = git
    try:
        t.slim()
    except _EvslKilled:
        return True
    finally:
        m._EVIDENCE_TREES.clear()
    return False


def _evsl_unlock(e, w):
    p = Path(e.out(w, "rev-parse", "--path-format=absolute", "--git-path", "index.lock"))
    if p.exists():
        p.unlink()


def _evsl_note(e, w):
    return Path(e.out(w, "rev-parse", "--path-format=absolute", "--git-path", "lumos-evidence.slimming"))


def t_evslim_interrupted():
    """[S4] 瘦身在任何一步斷掉、途中有別的程式寫索引、索引鎖被占:沒有證據會被提交成刪除,下一支指令之後狀態乾淨,再跑 slim 收完。
    翻紅釘:不先標記就從磁碟拿掉 → 途中終止那條紅;入口不認「瘦身中」記錄 → 被別人寫過索引那條紅。"""
    def go(e):
        total = len(e.out(e.main, "ls-files").splitlines())
        w, _ = e.tree("w")
        steps = 0
        for at in range(8):
            e.git(w, "sparse-checkout", "disable")
            if not _evsl_cut(e, w, at):
                break
            steps += 1
            check(f"S4 第 {at} 個間隙斷掉:沒有檔像被刪除", " D" not in e.dirty(w), e.dirty(w)[:200])
            r = run_inproc("prose-lint", "keep/k.txt", cwd=w)
            check(f"S4 第 {at} 個間隙:下一支指令照常、狀態乾淨、記錄不在", r.returncode == 0 and e.dirty(w) == "" and not _evsl_note(e, w).exists(), r.stderr + e.dirty(w)[:200])
            r = _evsl_slim(w)
            check(f"S4 第 {at} 個間隙:再跑 slim 收完", r.returncode == 0 and _evsl_on(w) == set() and e.rules(w) == _EVSL_BASE, r.stderr)
        check("S4 前置:真的斷在三個以上不同的地方", steps >= 3, str(steps))
        half = 0
        for i in range(6):
            e.git(w, "sparse-checkout", "disable")
            _evsl_cut(e, w, 99, disturb=True, kill=1 + 350 * i)
            _evsl_unlock(e, w)
            left = _evsl_files(w)
            half += 1 < left < total - 2
            e.write(w, {"keep/k.txt": f"k{i}\n"})
            r = e.git(w, "commit", "-qam", f"c{i}", "--no-verify", ok=False)
            check(f"S4 途中終止 {i}(磁碟剩 {left}):全部提交之後版本庫一個檔都沒少", len(e.out(w, "ls-tree", "-r", "--name-only", "HEAD").splitlines()) == total, r.stderr.decode())
            r = run_inproc("prose-lint", "keep/k.txt", cwd=w)
            check(f"S4 途中終止 {i}:下一支指令之後狀態乾淨", r.returncode == 0 and e.dirty(w) == "", r.stderr + e.dirty(w)[:200])
        check("S4 前置:至少三次真的斷在途中", half >= 3, str(half))
        half = 0
        for i in range(5):
            e.git(w, "sparse-checkout", "disable")
            _evsl_cut(e, w, 99, kill=1 + 350 * i)
            _evsl_unlock(e, w)
            half += 1 < _evsl_files(w) < total - 2
            check(f"S4 沒有別的程式干擾、途中終止 {i}:還沒跑任何指令,狀態就是乾淨的", e.dirty(w) == "", e.dirty(w)[:200])
        check("S4 前置:這一組也至少三次真的斷在途中", half >= 3, str(half))
        r = _evsl_slim(w)
        check("S4 最後再跑 slim 收完", r.returncode == 0 and _evsl_on(w) == set() and e.dirty(w) == "", r.stderr)
        # 斷掉之後人自己還原:不會被收回去
        _evsl_cut(e, w, 99, kill=300) if e.git(w, "sparse-checkout", "disable") else None
        _evsl_unlock(e, w)
        e.git(w, "sparse-checkout", "disable")
        r = run_inproc("prose-lint", "keep/k.txt", cwd=w)
        n = _evsl_files(w)
        check("S4 記錄還在時人自己還原:證據都在、記錄不在、指令照常", r.returncode == 0 and n == total - 2 and not _evsl_note(e, w).exists(), f"{n} {r.stderr}")
        e.git(w, "sparse-checkout", "disable")
        _evsl_note(e, w).write_text("", encoding="utf-8")
        (w / _EVSL_RR / "l0/r0.md").unlink()
        run_inproc("prose-lint", "keep/k.txt", cwd=w)
        check("S4 記錄還在、人還原之後自己刪了一份:刪除照樣看得到,不會被標成沒取出", e.dirty(w).startswith("D ") and "l0/r0.md" in e.dirty(w) and not _evsl_note(e, w).exists(), e.dirty(w)[:200])
        # 索引鎖被占:開工作區照樣成功
        lock = e.top / "hold.sh"
        lock.write_text(f"#!/bin/sh\n# lumos-evidence-hook\n: > \"$(git rev-parse --git-path index.lock)\"\nexec '{_EVSL_SCRIPTS}/hooks/post-checkout' \"$@\"\n", encoding="utf-8")
        hd = e.top / "hk"
        hd.mkdir()
        shutil.copy(lock, hd / "post-checkout")
        (hd / "post-checkout").chmod(0o755)
        e.git(e.main, "config", "core.hooksPath", str(hd))
        w2, r = e.tree("w2", ok=False)
        _evsl_unlock(e, w2)
        check("S4 索引鎖被占:開工作區離開碼 0、有講原因、檔都在", r.returncode == 0 and "index.lock" in r.stderr.decode("utf-8", "replace") and e.dirty(w2) == ""
              and _evsl_files(w2) == total - 2, r.stderr.decode("utf-8", "replace"))
    _evsl_case(go, names=tuple(f"l{i}" for i in range(250)), files=tuple(f"r{j}.md" for j in range(8)))


def t_evslim_old_commit_full():
    """[S5] 切到舊提交、或從瘦的開舊提交的工作區:證據全放回來;切回來不自動收,跑 slim 才收。翻紅釘:掛鉤拿掉還原那段 → 前兩條紅。"""
    def go(e):
        w, _ = e.tree("w")
        r = e.git(w, "checkout", "-q", "--detach", e.old)
        said = r.stderr.decode("utf-8", "replace")
        check("S5 切到舊提交:三個都在、講了怎麼再變小", _evsl_on(w) == _EVSL_LOOPS and e.dirty(w) == "" and "evidence slim" in said, said)
        e.git(w, "checkout", "-q", "b-w")
        check("S5 切回來:還是都在", _evsl_on(w) == _EVSL_LOOPS, str(_evsl_on(w)))
        r = _evsl_slim(w)
        check("S5 自己跑 slim:收", r.returncode == 0 and _evsl_on(w) == set() and e.dirty(w) == "", r.stdout + r.stderr)
        e.git(w, "-c", "core.hooksPath=/dev/null", "checkout", "-q", "--detach", e.old)
        r = subprocess.run([str(_EVSL_SCRIPTS / "hooks/post-checkout"), e.new, e.old, "1"], cwd=w, env=_evsl_fake_git(e, '*" sparse-checkout disable "*'), capture_output=True, check=False)
        said = r.stderr.decode("utf-8", "replace")
        check("S5 切到舊提交、證據放不回來:講會安靜少算、印還原指令", _evsl_on(w) == set() and "安靜少算" in said and "    git sparse-checkout disable" in said and r.returncode == 0, said)
        e.git(w, "checkout", "-q", "b-w")
        w2, r = e.tree("w2", frm=w, at=e.old)
        check("S5 從瘦的開舊提交:三個都在", _evsl_on(w2) == _EVSL_LOOPS and e.dirty(w2) == "", r.stderr.decode("utf-8", "replace"))
        r = _evsl_slim(w2)
        check("S5 在舊提交上跑 slim:擋下、什麼都不動", r.returncode == 2 and _evsl_on(w2) == _EVSL_LOOPS and "evidence_sparse.py" in r.stderr, r.stderr)
    _evsl_case(go)


def t_evslim_respects_user():
    """[S6] 使用者自己的稀疏設定都不動;關掉的只有自己跑 slim 才再收。翻紅釘:不看規則檔有沒有別的行 → 前四條紅。"""
    def go(e):
        e.git(e.main, "sparse-checkout", "set", "--cone", "keep")
        before = e.rules(e.main)
        w, r = e.tree("w")
        check("S6 從使用者設過的主目錄再開:規則跟它一樣、什麼都不說", e.rules(w) == before and r.stderr == b"", str(e.rules(w)) + r.stderr.decode("utf-8", "replace"))
        e.git(w, "checkout", "-q", "-b", "other")
        check("S6 切分支:規則沒變", e.rules(w) == before, str(e.rules(w)))
        r = _evsl_slim(w)
        check("S6 slim:擋下、規則沒變", r.returncode == 2 and e.rules(w) == before, r.stderr)
        e.git(e.main, "sparse-checkout", "disable")
        w2, _ = e.tree("w2")
        e.git(w2, "sparse-checkout", "add", "/docs")
        r = _evsl_slim(w2)
        check("S6 瘦的工作區自己加了一行:slim 擋下、講是哪一行、那行還在", r.returncode == 2 and "/docs" in r.stderr and "/docs" in e.rules(w2), r.stderr)
        w3, _ = e.tree("w3")
        e.git(w3, "sparse-checkout", "disable")
        e.git(w3, "checkout", "-q", "-b", "o3")
        e.write(e.main, {"z.txt": "z\n"})
        e.commit(e.main, "z")
        e.git(w3, "merge", "-q", "main")
        check("S6 關掉之後切分支、併主線:三個都在", _evsl_on(w3) == _EVSL_LOOPS, str(_evsl_on(w3)))
        r = _evsl_slim(w3)
        check("S6 關掉之後自己跑 slim:收", r.returncode == 0 and _evsl_on(w3) == set(), r.stderr)
    _evsl_case(go)


def t_evslim_shared_config_guard():
    """[S7] 共用設定有 core.worktree 或 core.bare 是 true:什麼設定都不動。翻紅釘:拿掉那道檢查 → 紅。"""
    for key, val in (("core.bare", "true"), ("core.worktree", "MAIN")):
        def go(e, key=key, val=val):
            w, _ = e.tree("w", at=e.old)          # 舊提交:掛鉤不收,共用設定還沒被動過
            e.git(w, "checkout", "-q", e.new)
            e.git(e.main, "config", key, str(e.main) if val == "MAIN" else val)
            cfg = (e.main / ".git" / "config").read_bytes()
            r = _evsl_slim(w)
            check(f"S7 {key}:擋下、點名、共用設定逐位元組不變、證據都在", r.returncode == 2 and key in r.stderr and (e.main / ".git" / "config").read_bytes() == cfg and _evsl_on(w) == _EVSL_LOOPS, r.stderr)
            w2, r = e.tree("w2", frm=w)
            check(f"S7 {key}:開新工作區照樣成功、是完整的", r.returncode == 0 and _evsl_on(w2) == _EVSL_LOOPS, r.stderr.decode("utf-8", "replace"))
        _evsl_case(go)


def t_evslim_off_is_untouched():
    """[S8] 平常切分支、取單一檔、完整的工作區:掛鉤不啟動 Python、不動共用設定。翻紅釘:掛鉤先找 Python 再判斷 → 紅。"""
    def go(e):
        fake = e.top / "bin"
        fake.mkdir()
        for n in ("python3.14", "python3.15", "python3.16", "python3", "python", "py"):
            (fake / n).write_text(f"#!/bin/sh\necho ran >> '{e.top}/ran'\nexit 1\n", encoding="utf-8")
            (fake / n).chmod(0o755)
        env = {**os.environ, "PATH": f"{fake}:{os.environ['PATH']}"}
        env.pop("LUMOS_PYTHON", None)
        w, _ = e.tree("w", at=e.old)
        e.git(w, "checkout", "-q", e.new)
        cfg = (e.main / ".git" / "config").read_bytes()
        e.git(w, "checkout", "-q", "-b", "other", env=env)
        e.git(w, "checkout", "-q", "HEAD~1", "--", "keep/k.txt", env=env)
        e.git(w, "checkout", "-q", e.old, env=env)
        check("S8 完整的工作區切分支、取單一檔、切舊提交:沒啟動 Python、共用設定不變、三個都在",
              not (e.top / "ran").exists() and (e.main / ".git" / "config").read_bytes() == cfg and _evsl_on(w) == _EVSL_LOOPS)
        w2, _ = e.tree("w2")
        e.git(w2, "checkout", "-q", "-b", "o2", env=env)
        e.git(w2, "checkout", "-q", "HEAD", "--", "keep/k.txt", env=env)
        check("S8 瘦的工作區切分支、取單一檔:沒啟動 Python、還是瘦的", not (e.top / "ran").exists() and _evsl_on(w2) == set())
        (fake / "git").write_text(f"#!/bin/sh\necho git >> '{e.top}/asked'\nexit 1\n", encoding="utf-8")
        (fake / "git").chmod(0o755)
        hook = str(_EVSL_SCRIPTS / "hooks/post-checkout")
        r = subprocess.run([hook, e.new, e.new, "0"], cwd=w2, env=env, capture_output=True, check=False)
        check("S8 只取單一檔:連 git 都不問就結束", r.returncode == 0 and not (e.top / "asked").exists())
        subprocess.run([hook, e.new, e.new, "1"], cwd=w2, env=env, capture_output=True, check=False)
        check("S8 ★對照★ 切分支會問(證明上一條的記號抓得到)", (e.top / "asked").exists())
        (fake / "git").unlink()
        e.git(e.main, "worktree", "add", "-q", "--detach", str(e.top / "w3"), "main", env=env)
        check("S8 ★對照★ 開新工作區會啟動 Python(證明上面的記號抓得到)", (e.top / "ran").exists())
    _evsl_case(go)


def t_evslim_clone():
    """[S9] 審查複本:瘦的、停在指定提交;切到舊提交證據會回來;不合的都不留半套。翻紅釘:複本不放掛鉤 → 切舊提交那條紅。"""
    def go(e):
        up = e.top / "up.git"
        e.git(e.top, "init", "-q", "--bare", str(up))
        e.git(e.main, "remote", "add", "up", str(up))
        w, _ = e.tree("w")
        e.write(w, {"feat.txt": "f\n"})
        tip = e.commit(w, "feat")
        e.git(w, "push", "-q", "up", "HEAD:refs/heads/main")
        e.git(w, "fetch", "-q", "up")
        c = e.top / "c 本"
        r = run_inproc("evidence", "clone", str(c), "--at", "up/main", cwd=w)
        check("S9 停在來源的 up/main、迴圈不在磁碟、狀態乾淨", r.returncode == 0 and e.out(c, "rev-parse", "HEAD") == tip and _evsl_on(c) == set() and e.dirty(c) == "", r.stdout + r.stderr)
        check("S9 印出停在哪個提交(完整編號)", f"停在 {tip}," in r.stdout, r.stdout)
        r = run_inproc("evidence", "fetch", "甲", cwd=c)
        check("S9 複本裡補取得到", r.returncode == 0 and _evsl_on(c) == {"甲"}, r.stderr)
        r = e.git(c, "worktree", "add", "-q", "--detach", str(e.top / "cw"))
        said = r.stderr.decode("utf-8", "replace")
        check("S9 從複本再開工作區:跟複本一樣只有甲、狀態乾淨、不說證據都在", _evsl_on(e.top / "cw") == {"甲"} and e.dirty(e.top / "cw") == "" and "跟開它的那個工作區一樣" in said, said)
        gl = e.top / "gitconfig"
        gl.write_text(f"[core]\n\thooksPath = {e.top}/none\n", encoding="utf-8")
        e.git(c, "checkout", "-q", e.old, env={**os.environ, "GIT_CONFIG_GLOBAL": str(gl)})
        check("S9 切到舊提交(全域另設了掛鉤路徑):三個都在", _evsl_on(c) == _EVSL_LOOPS, str(_evsl_on(c)))
        plain = e.top / "plain"
        e.git(e.top, "-c", f"core.hooksPath={_EVSL_SCRIPTS}/hooks", "clone", "-q", str(e.main), str(plain))
        check("S9 一般的 git clone(不是新工作區):不收", _evsl_on(plain) == _EVSL_LOOPS, str(_evsl_on(plain)))
        mine, tpl = e.top / "mine.sh", e.top / "tpl" / "hooks"
        mine.write_text("自己的\n", encoding="utf-8")
        tpl.mkdir(parents=True)
        (tpl / "post-checkout").symlink_to(mine)
        gl.write_text(f"[init]\n\ttemplateDir = {tpl.parent}\n", encoding="utf-8")
        r = subprocess.run([sys.executable, GRAPHCTL, "evidence", "clone", str(e.top / "t")], cwd=w, env={**os.environ, "GIT_CONFIG_GLOBAL": str(gl)}, capture_output=True, text=True, check=False)
        hook = e.top / "t/.git/hooks/post-checkout"
        check("S9 使用者的 git 範本把同名掛鉤做成捷徑:捷徑指的檔不動,複本放我們的", r.returncode == 0 and mine.read_text(encoding="utf-8") == "自己的\n"
              and not hook.is_symlink() and hook.read_bytes() == (_EVSL_SCRIPTS / "hooks/post-checkout").read_bytes(), r.stderr)
        (tpl / "post-checkout").unlink()
        shared, info = e.top / "shared", e.top / "info"
        for d in (shared, info):
            d.mkdir()
        (shared / "post-checkout").write_text("自己的\n", encoding="utf-8")
        tpl.rmdir()
        tpl.symlink_to(shared)
        (tpl.parent / "info").symlink_to(info)
        r = subprocess.run([sys.executable, GRAPHCTL, "evidence", "clone", str(e.top / "t2")], cwd=w, env={**os.environ, "GIT_CONFIG_GLOBAL": str(gl)}, capture_output=True, text=True, check=False)
        check("S9 範本裡整個資料夾是捷徑:捷徑指的資料夾什麼都沒動,複本照樣是瘦的", r.returncode == 0 and (shared / "post-checkout").read_text(encoding="utf-8") == "自己的\n"
              and list(info.iterdir()) == [] and _evsl_on(e.top / "t2") == set() and (e.top / "t2/.git/hooks/post-checkout").is_file(), r.stderr + str(list(info.iterdir())))
        d = e.top / "d"
        r = run_inproc("evidence", "clone", str(d), "--at", e.old, cwd=w)
        check("S9 指定舊提交:給完整的並講明", r.returncode == 0 and _evsl_on(d) == _EVSL_LOOPS and "完整" in r.stdout + r.stderr, r.stdout + r.stderr)
        for label, dest, extra in (("提交不存在", e.top / "n1", ("--at", "nope")), ("目的地在工作區裡", w / "sub", ()), ("目的地在 .git 裡", e.main / ".git" / "x", ())):
            r = run_inproc("evidence", "clone", str(dest), *extra, cwd=w)
            check(f"S9 {label}:擋下、不建資料夾", r.returncode == 2 and not dest.exists(), r.stderr)
            check(f"S9 {label}:講得出原因", {"提交不存在": "找不到提交 nope", "目的地在工作區裡": f"({w.resolve()})裡面", "目的地在 .git 裡": f"({e.main.resolve()})裡面"}[label] in r.stderr, r.stderr)
        (e.top / "ln").symlink_to(w / "keep")      # 指到子資料夾:指到工作區根的話,不解開捷徑也看得到 .git,測不出來
        r = run_inproc("evidence", "clone", str(e.top / "ln/sub"), cwd=w)
        check("S9 目的地經過捷徑落在工作區裡:擋下", r.returncode == 2 and "裡面" in r.stderr and not (w / "keep/sub").exists(), r.stderr)
        r = run_inproc("evidence", "clone", "../../rel", cwd=w / "keep")
        check("S9 目的地是相對路徑:從人所在的資料夾算,不是從工作區根算", r.returncode == 0 and (e.top / "rel/.git").is_dir(), r.stdout + r.stderr)
        r = run_inproc("evidence", "clone", str(e.top / "n2"), "--at", "no\n擋下:假的", cwd=w)
        check("S9 提交名稱帶換行:不會自成一行", r.returncode == 2 and "no\\n擋下" in r.stderr and "\n擋下:假的" not in r.stderr, r.stderr)
        for label, bad in _evsl_bad_git():
            for word, dest, half in (("--verify", e.top / "b1", False), ("clone", e.top / "b2", False), ("core.hooksPath", e.top / f"b3{label}", True)):
                with _evsp_patched("_lens_git", bad(word)):
                    r = run_inproc("evidence", "clone", str(dest), cwd=w)
                check(f"S9 開到一半 git 失敗({word} {label}):擋下、有半套才講半套", r.returncode == 2 and dest.exists() == half and ("半套留在" in r.stderr) == half, r.stderr)
        real = _load_lumos_inproc()._lens_git
        with _evsp_patched("_lens_git", lambda *a, **kw: real(*[x if x != "--template=" else f"--template={tpl.parent}" for x in a], **kw)):
            r = run_inproc("evidence", "clone", str(e.top / "t3"), cwd=w)
        check("S9 範本還是套進來了:停下、講半套、不寫到外面", r.returncode == 2 and "半套留在" in r.stderr and (shared / "post-checkout").read_text(encoding="utf-8") == "自己的\n", r.stderr)
        (e.top / "empty").mkdir()
        for dest in (d, e.top / "empty"):
            r = run_inproc("evidence", "clone", str(dest), cwd=w)
            check(f"S9 目的地已存在({dest.name}):擋下、內容不動", r.returncode == 2 and "已經存在" in r.stderr and e.out(d, "rev-parse", "HEAD") == e.old and list((e.top / "empty").iterdir()) == [], r.stderr)
        r = run_inproc("evidence", "clone", "rel", cwd=e.top / "c 本")
        check("S9 相對路徑以目前目錄算(在複本裡面 → 擋)", r.returncode == 2 and not (c / "rel").exists() and not (e.main / "rel").exists(), r.stderr)
        alone = e.top / "alone"
        alone.mkdir()
        for n in ("lumos", "evidence_sparse.py"):
            shutil.copy(_EVSL_SCRIPTS / n, alone / n)
        r = subprocess.run([sys.executable, str(alone / "lumos"), "evidence", "clone", str(e.top / "n2")], cwd=w, capture_output=True, text=True, check=False)
        check("S9 旁邊沒有這支掛鉤的 lumos:擋下、不建資料夾", r.returncode == 2 and not (e.top / "n2").exists() and "post-checkout" in r.stderr, r.stderr)
    _evsl_case(go)


def t_evslim_fetch_cmd():
    """[S10] 指名取回;有一個找不到就一個都不取。翻紅釘:先取再報錯 → 紅。"""
    def go(e):
        w, _ = e.tree("w")
        for bad in ("沒有", "..", "*", "甲/r1-a.md"):
            r = run_inproc("evidence", "fetch", "甲", bad, cwd=w)
            check(f"S10 夾一個 {bad}:擋下、點名、一個都沒取", r.returncode == 2 and bad in r.stderr and _evsl_on(w) == set(), r.stderr)
        r = run_inproc("evidence", "fetch", cwd=w)
        check("S10 一個都沒給:用法錯", r.returncode == 2 and _evsl_on(w) == set(), r.stderr)
        r = run_inproc("evidence", "fetch", "甲", "乙", cwd=w)
        check("S10 取兩個:都在、狀態乾淨", r.returncode == 0 and _evsl_on(w) == {"甲", "乙"} and e.dirty(w) == "", r.stderr)
        r = run_inproc("evidence", "fetch", "甲", cwd=e.main)
        check("S10 完整的工作區:照常、什麼都不用做", r.returncode == 0 and e.rules(e.main) is None, r.stderr)
    _evsl_case(go)


def t_evslim_precommit_unaddable():
    """[S11] 證據資料夾有加不進 git 的檔就擋提交;照印的做就過;已放進範圍、只是不想提交的不擋。
    翻紅釘:整個資料夾一起試加 → 改既有那條紅;列檔不帶 -z → 中文對照那條紅。"""
    def go(e):
        w, _ = e.tree("w")
        rep = w / _EVSL_RR / "甲" / "r1-a.md"
        rep.parent.mkdir(parents=True)
        rep.write_text("改寫沒取出的\n", encoding="utf-8")
        e.write(w, {"keep/k.txt": "k2\n"})
        r = e.git(w, "commit", "-qam", "x", ok=False)
        said = r.stderr.decode("utf-8", "replace")
        check("S11 改寫沒取出的既有報告:擋下、點名", r.returncode == 1 and "甲/r1-a.md" in said and "evidence fetch" in said, said)
        r = run_inproc("evidence", "fetch", "甲", cwd=w)
        check("S11 放進範圍不會蓋掉改動", r.returncode == 0 and rep.read_text(encoding="utf-8") == "改寫沒取出的\n", r.stderr)
        r = e.git(w, "commit", "-qm", "只提交別的", "keep/k.txt", ok=False)
        check("S11 已放進範圍、中文名、只是不想提交:不擋", r.returncode == 0, r.stderr.decode("utf-8", "replace"))
        e.git(w, "checkout", "-q", "--", _EVSL_RR + "/甲")
        e.write(w, {f"{_EVSL_RR}/全新 一/r1.md": "手寫\n", "keep/k.txt": "k3\n"})
        r = e.git(w, "commit", "-qam", "y", ok=False)
        said = r.stderr.decode("utf-8", "replace")
        check("S11 手寫新迴圈:擋下", r.returncode == 1 and "全新 一" in said, said)
        cmds = re.findall(r"^ {4}(lumos evidence fetch .*|git add .*)$", said, re.MULTILINE)
        check("S11 印了兩行指令", len(cmds) == 2, said)
        for c in cmds:
            line = c.replace("lumos ", f"'{sys.executable}' '{GRAPHCTL}' ", 1) if c.startswith("lumos ") else c
            r = subprocess.run(["bash", "-c", line], cwd=w, capture_output=True, text=True, check=False)
            check(f"S11 照印的跑:{c[:20]}", r.returncode == 0, r.stderr)
        r = e.git(w, "commit", "-qam", "y", ok=False)
        check("S11 照做之後提交得過、報告在提交裡", r.returncode == 0 and "全新 一/r1.md" in e.git(w, "ls-tree", "-r", "-z", "--name-only", "HEAD").stdout.decode(), r.stderr.decode("utf-8", "replace"))
        e.write(w, {"keep/k.txt": "再改\n"})
        r = subprocess.run([str(_EVSL_SCRIPTS / "hooks/pre-commit")], cwd=w, env=_evsl_fake_git(e, '*" ls-files -z -m -o "*'), capture_output=True, check=False)
        check("S11 列不出有哪些改動:擋下,不當成沒有", r.returncode == 1 and "問不到" in r.stderr.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace"))
        e.write(e.main, {f"{_EVSL_RR}/甲/r9.md": "x\n", "keep/k.txt": "m\n"})
        r = e.git(e.main, "commit", "-qam", "m", ok=False)
        check("S11 ★對照★ 完整的工作區有沒追蹤的證據:不擋", r.returncode == 0, r.stderr.decode("utf-8", "replace"))
    _evsl_case(go)

    def star(e):
        w, _ = e.tree("w")
        run_inproc("evidence", "fetch", "中a文", cwd=w)
        e.write(w, {f"{_EVSL_RR}/中*文/r1-a.md": "改寫\n", "keep/k.txt": "k2\n"})
        r = e.git(w, "commit", "-qam", "x", ok=False)
        check("S11 名字帶 *、另一個已放進範圍的迴圈剛好符合那個樣式:照樣擋", r.returncode == 1 and "中*文" in r.stderr.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace"))
    _evsl_case(star, names=("中*文", "中a文"))


# ── 大小上限 ──

class _EvslPush(_Evsl):
    """加一個遠端 origin(main 已推)。設定檔開著;上限縮小成好測的數字(真的數字另外驗)。"""

    def __init__(self, gate='{"review_evidence": {"gate": "block"}}', remote_head=True, branch="main"):
        super().__init__(names=("甲",), hooks=False)
        self.write(self.main, {".lumos/config.json": gate, ".gitignore": "docs/\n", "docs/.governance-log.jsonl": ""})
        self.new = self.commit(self.main, "cfg")
        if branch != "main":
            self.git(self.main, "branch", "-m", branch)
        self.up = self.top / "o.git"
        self.git(self.top, "init", "-q", "--bare", "-b", branch, str(self.up))
        self.git(self.main, "remote", "add", "origin", str(self.up))
        self.git(self.main, "push", "-q", "-u", "origin", branch)
        if remote_head:
            self.git(self.main, "remote", "set-head", "origin", branch)

    def blob(self, n, seed=0):
        return (b"%d\n" % seed).ljust(n, b"x")

    def size(self, tip="HEAD", old="0" * 40, ref="refs/heads/f", limits=(1000, 4000, 50_000)):
        mod = _load_lumos_inproc()._evidence_module()
        keep = mod.FILE_MAX, mod.TOTAL_MAX, mod.TREE_MAX
        if limits:
            mod.FILE_MAX, mod.TOTAL_MAX, mod.TREE_MAX = limits
        try:
            return run_inproc("evidence", "check", "--diff", f"{old if len(old) == 40 else self.out(self.main, 'rev-parse', old)}..{self.out(self.main, 'rev-parse', tip)}",
                              "--push-remote", "origin", "--pushed-ref", ref, "--repo", str(self.main), cwd=self.main)
        finally:
            mod.FILE_MAX, mod.TOTAL_MAX, mod.TREE_MAX = keep


def _evsl_ledger(root):
    return [json.loads(ln) for f in sorted((root / "docs").rglob("*.jsonl")) for ln in f.read_text(encoding="utf-8").splitlines()]


def _evsl_push(fn, **kw):
    e = _EvslPush(**kw)
    try:
        fn(e)
    finally:
        e.close()


def t_evslim_size_file_and_total():
    """[S12] 單檔與整條分支合計的上限;先加再刪、旁支上加了又刪的照樣算。翻紅釘:只看頂端那一版 → 兩條「先加再刪」紅;拿掉完整歷史參數 → 旁支那條紅。"""
    mod = _load_lumos_inproc()._evidence_module()
    check("S12 上限的數字", (mod.FILE_MAX, mod.TOTAL_MAX, mod.TREE_MAX) == (5_000_000, 20_000_000, 250_000_000))

    def go(e):
        m, g = e.main, e.git
        g(m, "checkout", "-q", "-b", "f")
        e.write(m, {f"{_EVSL_RR}/n/a.md": e.blob(1000)})
        e.commit(m)
        r = e.size()
        check("S12 剛好等於單檔上限:放行", r.returncode == 0, r.stderr)
        check("S12 剛好等於合計上限:放行", e.size(limits=(1000, 1000, 50_000)).returncode == 0)
        check("S12 放行也記一筆", any(x.get("gate") == "evidence-size" and x.get("kind") == "passed" for x in _evsl_ledger(m)))
        e.write(m, {f"{_EVSL_RR}/n/中 b.md": e.blob(1001)})
        e.commit(m)
        r = e.size()
        check("S12 多一個位元組:擋、點名那個檔、講怎麼壓、講不要刪", r.returncode == 1 and "中 b.md" in r.stderr and "的證據有 1 份:" in r.stderr and "evidence-xz" in r.stderr and "不要用刪證據" in r.stderr, r.stderr)
        check("S12 上限與那個檔的大小都印得對、各自一行", {"  單檔超過 0.0 MB(1,000 位元組) 的證據有 1 份:", f"      0.0 MB(1,001 位元組)  {_EVSL_RR}/n/中 b.md"} <= set(r.stderr.splitlines()), r.stderr)
        led = _evsl_ledger(m)
        check("S12 擋下有記治理帳", any(x.get("gate") == "evidence-size" and x.get("kind") == "blocked" for x in led), str(led)[-400:])
        g(m, "rm", "-q", f"{_EVSL_RR}/n/中 b.md")
        e.commit(m)
        check("S12 先加再刪:照樣擋", e.size().returncode == 1)
        g(m, "checkout", "-q", "-B", "f", "main")
        e.write(m, {f"{_EVSL_RR}/n/{i}.md": e.blob(820, i) for i in range(5)})
        e.commit(m)
        r = e.size()
        check("S12 五份各 820、合計 4100:擋、印合計", r.returncode == 1 and "合計" in r.stderr and "/n/3.md" in r.stderr, r.stderr)
        check("S12 合計、份數、上限、每份多大都印得對", {"  還沒進主線的新證據合計 0.0 MB(4,100 位元組)、5 份,上限 0.0 MB(4,000 位元組)。最大的幾份:",
              f"      0.0 MB(820 位元組)  {_EVSL_RR}/n/3.md"} <= set(r.stderr.splitlines()), r.stderr)
        real = _load_lumos_inproc()._lens_git
        for label, mess in (("少一行", lambda b: b.split(b"\n", 1)[1]), ("有一份找不到", lambda b: b"0" * 40 + b" missing\n" + b.split(b"\n", 1)[1])):
            def short(*a, mess=mess, **kw):
                got = real(*a, **kw)
                return subprocess.CompletedProcess([], 0, mess(got.stdout), b"") if any("objectname" in str(x) for x in a) else got
            with _evsp_patched("_lens_git", short):
                r = e.size()
            check(f"S12 git 回報的大小{label}:擋、講判不出", r.returncode == 1 and "判不出" in r.stderr and "少回了幾份" in r.stderr, r.stderr)
        g(m, "checkout", "-q", "-B", "f", "main")
        e.write(m, {f"{_EVSL_RR}/n/{i}.md": b"%d\n" % i for i in range(60)})
        e.commit(m)
        r = e.size()
        check("S12 六十份很小的:只算檔、不算 git 的目錄物件,放行", r.returncode == 0, r.stderr)
        g(m, "checkout", "-q", "-B", "f", "main")
        e.write(m, {f"{_EVSL_RR}/n/{i}.md": e.blob(820) for i in range(5)})
        e.commit(m)
        check("S12 五份內容一樣:版本庫只多一份,放行", e.size().returncode == 0)
        g(m, "checkout", "-q", "-B", "side", "main")
        e.write(m, {f"{_EVSL_RR}/n/big.md": e.blob(1500)})
        e.commit(m)
        g(m, "rm", "-q", f"{_EVSL_RR}/n/big.md")
        e.commit(m)
        g(m, "checkout", "-q", "-B", "f", "main")
        e.write(m, {"q.txt": "q\n"})
        e.commit(m)
        g(m, "merge", "-q", "--no-ff", "--no-edit", "side")
        check("S12 旁支上加了又刪、再併回來:擋", e.size().returncode == 1)
        g(m, "checkout", "-q", "-B", "f", "main")
        e.write(m, {f"{_EVSL_RR}/n/real.bin": e.blob(5_000_000)})
        e.commit(m)
        check("S12 真的數字 5,000,000:放行", e.size(limits=None).returncode == 0)
        e.write(m, {f"{_EVSL_RR}/n/real.bin": e.blob(5_000_001)})
        e.commit(m)
        check("S12 真的數字 5,000,001:擋", e.size(limits=None).returncode == 1)
    _evsl_push(go)


def t_evslim_size_tree():
    """[S13] 證據以外的總量:變大而且超過才擋;起點是整條分支的分岔點;推主線用舊頂端。
    翻紅釘:起點改用遠端舊值 → 第二次推那條與 develop 那條紅;超過就擋不比起點 → 變小、不變兩條紅。"""
    def go(e):
        m, g = e.main, e.git
        r = e.size(ref="refs/heads/main")
        check("S13 第一次把主線推上遠端(沒有舊值)、沒超過:放行", r.returncode == 0, r.stderr)
        rest = sum(int(ln.split()[3]) for ln in e.out(m, "ls-tree", "-r", "-l", "HEAD").splitlines() if _EVSL_RR not in ln)
        check("S13 證據以外剛好等於上限:放行", e.size(ref="refs/heads/main", limits=(1000, 4000, rest)).returncode == 0)
        check("S13 多一個位元組:擋", e.size(ref="refs/heads/main", limits=(1000, 4000, rest - 1)).returncode == 1)
        g(m, "checkout", "-q", "-b", "sub")
        g(m, "update-index", "--add", "--cacheinfo", f"160000,{'1' * 40},mod")
        g(m, "commit", "-qm", "sub")
        r = e.size()
        check("S13 有子模組:照常算", r.returncode == 0, r.stderr)
        g(m, "checkout", "-q", "main")
        g(m, "checkout", "-q", "-b", "f")
        e.write(m, {"big.bin": e.blob(49_000)})
        first = e.commit(m)
        check("S13 沒超過:放行", e.size().returncode == 0)
        e.write(m, {"big.bin": e.blob(51_000)})
        e.commit(m)
        r = e.size(old=first)
        check("S13 第二次推超過:擋、講是證據以外", r.returncode == 1 and "證據以外" in r.stderr, r.stderr)
        check("S13 現在多大、上限、之前多大都印得對", f"  證據以外的檔合計 0.1 MB({rest + 51_000:,} 位元組),上限 0.1 MB(50,000 位元組),這次之前是 0.0 MB({rest:,} 位元組)。每個工作區都會帶著它。" in r.stderr.splitlines(), r.stderr)
        g(m, "checkout", "-q", "main")
        e.write(m, {"big.bin": e.blob(60_000)})
        e.commit(m)
        g(m, "push", "-q", "origin", "main")
        g(m, "checkout", "-q", "-B", "f")
        e.write(m, {"s.txt": ""})
        e.commit(m)
        check("S13 主線本來就超過、分支不變:放行", e.size().returncode == 0)
        e.write(m, {"big.bin": e.blob(55_000)})
        e.commit(m)
        check("S13 主線本來就超過、分支變小:放行", e.size().returncode == 0)
        g(m, "checkout", "-q", "main")
        prev = e.out(m, "rev-parse", "HEAD")
        g(m, "push", "-q", "origin", "HEAD~1:refs/heads/master")
        g(m, "fetch", "-q", "origin")
        e.write(m, {f"{_EVSL_RR}/n/a.md": e.blob(900), "t.txt": ""})
        e.commit(m)
        r = e.size(old=prev, ref="refs/heads/main")
        check("S13 直接推 main、另有過期的 master:用 main 的舊頂端當起點,放行", r.returncode == 0, r.stderr)
        g(m, "push", "-q", "origin", "--delete", "master")
        g(m, "fetch", "-q", "-p", "origin")
        e.write(m, {f"{_EVSL_RR}/n/big.md": e.blob(2000)})
        e.commit(m)
        e.write(m, {"t.txt": "再一個提交\n"})
        e.commit(m)
        r = e.size(old="1" * 40, ref="refs/heads/main")
        check("S13 推主線、遠端舊值本機沒有:擋、講判不出、叫人先抓", r.returncode == 1 and "判不出" in r.stderr and "git fetch" in r.stderr, r.stderr)
        for label, ref in (("一般分支", "refs/heads/f"), ("名字尾巴剛好是 main 的別種 ref", "refs/notes/main")):
            r = e.size(old="1" * 40, ref=ref)
            check(f"S13 {label}、遠端舊值本機沒有:照分岔點判,不叫人先抓", "git fetch" not in r.stderr and "超過" in r.stderr, r.stderr)
    _evsl_push(go)

    def dev(e):
        m, g = e.main, e.git
        g(m, "checkout", "-q", "-b", "f")
        e.write(m, {f"{_EVSL_RR}/n/{i}.md": e.blob(800, i) for i in range(3)})
        first = e.commit(m)
        e.write(m, {f"{_EVSL_RR}/n/{i}.md": e.blob(800, i) for i in range(3, 6)})
        e.commit(m)
        r = e.size(old=first)
        check("S13 主線叫 develop 又沒設遠端預設分支:拆兩批也擋得到、講明是找不到主線才從頭算", r.returncode == 1 and "合計" in r.stderr and "找不到主線" in r.stderr, r.stderr)
    _evsl_push(dev, remote_head=False, branch="develop")


def t_evslim_size_ignores_mainline():
    """[S14] 從主線併進來的、主線既有內容搬位置的不算。翻紅釘:排除清單只剩分岔點 → main 與 master 都併進來那條紅。"""
    def go(e):
        m, g = e.main, e.git
        g(m, "checkout", "-q", "-b", "f")
        e.write(m, {"q.txt": "q\n"})
        e.commit(m)
        g(m, "checkout", "-q", "main")
        e.write(m, {f"{_EVSL_RR}/n/big.md": e.blob(2000)})
        e.commit(m)
        g(m, "push", "-q", "origin", "main")
        g(m, "checkout", "-q", "f")
        g(m, "merge", "-q", "--no-edit", "main")
        check("S14 併主線帶進大檔:放行", e.size().returncode == 0)
        g(m, "mv", f"{_EVSL_RR}/n", f"{_EVSL_RR}/n2")
        e.commit(m)
        check("S14 只是搬位置:放行", e.size().returncode == 0)
        g(m, "push", "-q", "origin", "main~1:refs/heads/master")
        g(m, "fetch", "-q", "origin")
        g(m, "checkout", "-q", "-b", "mas", "origin/master")
        e.write(m, {f"{_EVSL_RR}/m/big.md": e.blob(2000, 7)})
        e.commit(m)
        g(m, "push", "-q", "origin", "HEAD:refs/heads/master")
        g(m, "fetch", "-q", "origin")
        g(m, "checkout", "-q", "f")
        g(m, "merge", "-q", "--no-edit", "origin/master")
        r = e.size()
        check("S14 main 與 master 各有大檔、兩邊都併進來:都不算", r.returncode == 0, r.stderr)
        check("S14 頂端已在主線上:放行", e.size(tip="main", ref="refs/tags/v1").returncode == 0)
    _evsl_push(go)


def t_evslim_size_no_escape():
    """[S15] 自己關開關、設定檔換編碼、git 查不到:照樣擋;修壞掉的設定檔推得過。翻紅釘:只讀被推的那一版 → 前三條紅。"""
    big = {f"{_EVSL_RR}/n/big.md": b"y" * 2000}

    def go(e):
        m, g = e.main, e.git
        g(m, "checkout", "-q", "-b", "f")
        e.write(m, {**big, ".lumos/config.json": '{"review_evidence": {"gate": "off"}}'})
        e.commit(m)
        r = e.size()
        check("S15 分支自己關掉:擋、講是照主線的設定", r.returncode == 1 and "照遠端主線的設定" in r.stderr, r.stderr)
        g(m, "checkout", "-q", "main")
        prev = e.out(m, "rev-parse", "HEAD")
        g(m, "merge", "-q", "f")
        r = e.size(old=prev, ref="refs/heads/main")
        led = _evsl_ledger(m)
        check("S15 直接推主線時順手關掉:擋、記一筆放寬延後", r.returncode == 1 and "block → off" in r.stderr
              and any(x.get("kind") == "relax-deferred" and x.get("gate") == "evidence-size" for x in led), r.stderr + str(led)[-300:])
        g(m, "reset", "-q", "--hard", prev)
        g(m, "checkout", "-q", "-B", "f")
        e.write(m, {**big, ".lumos/config.json": '{"review_evidence": {"gate": "block"}}'.encode("utf-16")})
        e.commit(m)
        check("S15 設定檔存成 UTF-16:擋", e.size().returncode == 1)
        g(m, "checkout", "-q", "-B", "f", "main")
        e.write(m, {"q.txt": "q\n", f"{_EVSL_RR}/n/s.md": "小\n"})
        e.commit(m)
        mod = _load_lumos_inproc()
        real = mod._lens_git
        for word in ("rev-list", "ls-tree", "merge-base", "cat-file"):
            with _evsp_patched("_lens_git", lambda *a, word=word, **kw: None if word in a and "--batch" not in a and "blob" not in a else real(*a, **kw)):
                r = e.size()
            check(f"S15 git {word} 逾時:擋、講判不出", r.returncode == 1 and "判不出" in r.stderr, r.stderr)
        check("S15 ★對照★ 同一個提交正常時放行", e.size().returncode == 0)
    _evsl_push(go)

    def first(e):
        e.git(e.main, "checkout", "-q", "-b", "f")
        e.write(e.main, {**big, ".lumos/config.json": '{"review_evidence": {"gate": "block"'})
        e.commit(e.main)
        r = e.size()
        check("S15 主線沒開、分支頭一次開就把設定檔寫壞:擋、講判不出", r.returncode == 1 and "判不出" in r.stderr, r.stderr)
    _evsl_push(first, gate="{}")

    def warn(e):
        e.git(e.main, "checkout", "-q", "-b", "f")
        e.write(e.main, {**big, ".lumos/config.json": "{"})
        e.commit(e.main)
        r = e.size()
        check("S15 主線只提醒、分支把設定檔寫壞:照主線的只提醒,不變成擋", r.returncode == 0 and "只提醒模式" in r.stderr, r.stderr)
        blob = e.git(e.main, "hash-object", "-w", "--stdin", input=b"x").stdout.decode().strip()
        r = run_inproc("evidence", "check", "--diff", f"{'0' * 40}..{blob}", "--push-remote", "origin", "--pushed-ref", "refs/tags/t", "--repo", str(e.main), cwd=e.main)
        check("S15 推的標籤指到的不是提交:講判不出、不是提交", "判不出" in r.stderr and "不是提交" in r.stderr, r.stderr)
        for args, where, want in ((("--diff", "abc"), e.main, "恰好兩個點"), (("--diff", "a..b"), e.top, "找不到 git repo")):
            r = run_inproc("evidence", "check", *args, "--push-remote", "origin", "--pushed-ref", "refs/heads/f", cwd=where)
            check(f"S15 用法錯({want}):回 2、講原因", r.returncode == 2 and want in r.stderr, r.stderr)
    _evsl_push(warn, gate='{"review_evidence": {"gate": "warn"}}')

    def two(e):
        m, g = e.main, e.git
        fork = e.top / "fork.git"
        g(e.top, "init", "-q", "--bare", "-b", "main", str(fork))
        g(m, "remote", "add", "fork", str(fork))
        g(m, "push", "-q", "fork", "main")
        g(m, "checkout", "-q", "-b", "big")
        e.write(m, big)
        e.commit(m)
        g(m, "push", "-q", "fork", "big:refs/heads/main")
        g(m, "fetch", "-q", "fork")
        r = run_inproc("evidence", "check", "--diff", f"{'0' * 40}..{e.out(m, 'rev-parse', 'HEAD')}", "--push-remote", "fork", "--pushed-ref", "refs/heads/big", "--repo", str(m), cwd=m)
        check("S15 推到另一個遠端:認得那個遠端的主線,它已經有的不算", r.returncode == 0, r.stderr)
    _evsl_push(two)

    def mismatch(e):
        for gate, want in (("block", 1), ("warn", 0)):
            e.git(e.main, "checkout", "-q", "-B", "f", "main")
            e.write(e.main, {**big, ".lumos/config.json": f'{{"review_evidence": {{"gate": "{gate}"}}}}'})
            tip = e.commit(e.main)
            tool = e.top / f"tool-{gate}"
            tool.mkdir()
            shutil.copy(_EVSL_SCRIPTS / "lumos", tool / "lumos")
            (tool / "evidence_sparse.py").write_bytes((_EVSL_SCRIPTS / "evidence_sparse.py").read_bytes() + b"# x\n")
            r = subprocess.run([sys.executable, str(tool / "lumos"), "evidence", "check", "--diff", f"{'0' * 40}..{tip}", "--push-remote", "origin", "--pushed-ref", "refs/heads/f"],
                               cwd=e.main, capture_output=True, text=True, check=False)
            check(f"S15 模組跟主程式版本對不上、{gate}:回 {want}、講判不出、不噴程式錯誤", r.returncode == want and "判不出" in r.stderr and "Traceback" not in r.stderr, r.stderr[-600:])
    _evsl_push(mismatch, gate="{}")

    def broken(e):
        m, g = e.main, e.git
        g(m, "checkout", "-q", "-b", "f")
        e.write(m, {".lumos/config.json": '{"review_evidence": {"gate": "block"}}'})
        e.commit(m)
        r = e.size()
        check("S15 主線的設定檔是壞的、分支修好:放行、提醒主線那版讀不懂", r.returncode == 0 and "讀不懂" in r.stderr, r.stderr)
    _evsl_push(broken, gate='{"review_evidence": {"gate": "block"')

    def off(e):
        m, g = e.main, e.git
        g(m, "checkout", "-q", "-b", "f")
        e.write(m, big)
        e.commit(m)
        r = e.size()
        check("S15 ★對照★ 專案沒開:不查、不出聲", r.returncode == 0 and r.stderr == "" and r.stdout == "", r.stderr + r.stdout)
        e.write(m, {".lumos/config.json": '{"review_evidence": {"gate": "warn"}}'})
        e.commit(m)
        r = e.size()
        check("S15 只提醒模式:印、離開碼 0", r.returncode == 0 and "big.md" in r.stderr, r.stderr)
    _evsl_push(off, gate="{}")


def t_evslim_gate_wired():
    """[S16] 推送前掛鉤(分支與標籤)與雲端都真的叫到、擋下時真的擋。掛鉤那半用假 lumos 實跑;雲端看流程檔。"""
    _need_src("skills/lumos-project-notes/SKILL.md")
    root, base, head = _ppc_repo()
    stdin = f"refs/heads/f {head} refs/heads/f {base}\n"
    try:
        rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="evidence:1")
        check("S16 推分支:證據大小回 1 → 擋下、彙總有它", rc == 1 and any(ln.startswith("evidence check") for ln in lines)
              and any(g == "evidence-size" for g, _r in (_ppc_rows(out) or [])), out[-600:])
        rc, lines, out = _ppc_run(root, stdin.replace("refs/heads/", "refs/tags/"), FAKE_RCS="evidence:1")
        check("S16 推標籤:一樣擋", rc == 1 and any(ln.startswith("evidence check") for ln in lines), out[-600:])
        rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="evidence:2")
        check("S16 工具出錯(2):講這次沒檢查、不擋", rc == 0 and "證據大小這次沒檢查" in out, out[-600:])
        rc, lines, out = _ppc_run(root, stdin, FAKE_RCS="evidence:130")
        check("S16 被中斷:整支停下", rc == 130, out[-300:])
    finally:
        _ppc_cleanup(root)
    text = (_EVSL_SCRIPTS.parent / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    gates = text[text.index("\n  gates:"):text.index("\n  all-green:") if "\n  all-green:" in text else len(text)]
    steps = [s for s in re.split(r"\n      - (?=name:|uses:)", gates) if "lumos evidence check" in s]
    check("S16 雲端那一步在、沒有只在某個事件才跑的條件、沒有設成失敗也算過", len(steps) == 1 and "\n        if:" not in steps[0] and "continue-on-error" not in steps[0], str(steps))
    body = steps[0].split("run: |")[1] if steps else ""
    check("S16 分支名從環境變數來,不直接拼進指令", "${{" not in body, body)
    def cloud(e):
        """把流程檔那一步的指令照雲端的跑法(bash -e)真的跑:起訖點寫錯、失敗被吞掉都會紅。"""
        m, up = e.main, e.out(e.main, "rev-parse", "HEAD")
        script = "\n".join(ln[10:] for ln in body.splitlines()).replace("python scripts/lumos", f"'{sys.executable}' '{GRAPHCTL}'")
        e.git(m, "checkout", "-q", "-b", "f")
        e.write(m, {"q.txt": "q\n"})
        good = e.commit(m)
        e.write(m, {f"{_EVSL_RR}/n/big.md": e.blob(5_000_001)})
        bad = e.commit(m)
        for what, ref, head, old in (("合併請求", "refs/pull/1/merge", "f", up), ("推主線", "refs/heads/main", "", up)):
            for tip, want in ((good, 0), (bad, 1)):
                e.git(m, "checkout", "-q", "--detach", tip)
                env = {**os.environ, "OLD": old, "TIP": tip, "HEAD_BRANCH": head, "DEFAULT_BRANCH": "main", "GITHUB_REF": ref}
                r = subprocess.run(["bash", "-e", "-c", script], cwd=m, env=env, capture_output=True, text=True, check=False)
                check(f"S16 雲端那一步實跑、{what}、{'超過' if want else '沒超過'}:離開碼 {want}", r.returncode == want and ("big.md" in r.stderr) == bool(want), r.stderr)
    _evsl_push(cloud)
    cfg = json.loads((_EVSL_SCRIPTS.parent / ".lumos/config.json").read_text(encoding="utf-8"))
    check("S16 這個 repo 開著", cfg.get("review_evidence") == {"gate": "block"}, str(cfg.get("review_evidence")))


def t_evslim_conflict_and_names():
    """[S17] 瘦的工作區解合併衝突;中文兩種寫法、樣式字元、只差大小寫的名字只取回指名的那一個。"""
    def go(e):
        w, _ = e.tree("w")
        run_inproc("evidence", "fetch", "甲", cwd=w)
        e.write(w, {f"{_EVSL_RR}/甲/r1-a.md": "分支\n"})
        e.commit(w, "w")
        check("S17 前置:收回去", _evsl_slim(w).returncode == 0 and _evsl_on(w) == set())
        e.write(e.main, {f"{_EVSL_RR}/甲/r1-a.md": "主線\n"})
        e.commit(e.main, "m")
        r = e.git(w, "merge", "--no-edit", "main", ok=False)
        f = w / _EVSL_RR / "甲" / "r1-a.md"
        check("S17 衝突檔在磁碟、有衝突記號", r.returncode == 1 and "<<<<<<<" in f.read_text(encoding="utf-8"), str(r.stdout))
        r = run_inproc("evidence", "fetch", "甲", cwd=w)
        f.write_text("解完\n", encoding="utf-8")
        e.git(w, "add", _EVSL_RR + "/甲")
        c = e.git(w, "commit", "-q", "--no-edit", ok=False)
        check("S17 放進範圍、解完、提交得過", r.returncode == 0 and c.returncode == 0 and e.dirty(w) == "", r.stderr + c.stderr.decode("utf-8", "replace"))
    _evsl_case(go)
    nfd = unicodedata.normalize("NFD", "é")

    def names(e):
        w, _ = e.tree("w")
        for n in (nfd, "中*文", "中a文"):
            r = run_inproc("evidence", "fetch", n, cwd=w)
            check(f"S17 取回 {n!a}:只有它回來", r.returncode == 0 and _evsl_on(w) == {unicodedata.normalize("NFC", n)} and e.dirty(w) == "", f"{_evsl_on(w)} {r.stderr}")
            _evsl_slim(w)
        r = run_inproc("evidence", "fetch", "loop", cwd=w)
        check("S17 只差大小寫的名字(版本庫是 Loop):擋下、不猜", r.returncode == 2 and _evsl_on(w) == set(), r.stderr)
    _evsl_case(names, names=(nfd, "中*文", "中a文", "Loop"))


def t_evslim_docs():
    """[S18] 手冊找得到瘦身、還原、退回;派工範本用固定指令開複本。"""
    _need_src("skills/lumos-project-notes/SKILL.md")
    root = _EVSL_SCRIPTS.parent / "skills"
    man = (root / "lumos-project-notes/commands/06-代碼審與推送.md").read_text(encoding="utf-8")
    for w in ("lumos evidence slim", "git sparse-checkout disable", "extensions.worktreeConfig", "lumos evidence fetch"):
        check(f"S18 推送手冊有 {w}", w in man)
    tpl = (root / "lumos-design-loop/templates.md").read_text(encoding="utf-8")
    check("S18 派工範本用固定指令開複本、換版本用 checkout", "lumos evidence clone" in tpl and "git checkout" in tpl)


def t_evslim_old_program_blocked():
    """[S19] reset 到舊提交(掛鉤不會被叫)而證據還沒取出:提交與推送都擋,照印的還原之後就過。翻紅釘:拿掉任一支掛鉤那段 → 對應那條紅。"""
    def go(e):
        w, _ = e.tree("w")
        up = e.top / "o.git"
        e.git(e.top, "init", "-q", "--bare", str(up))
        e.git(w, "remote", "add", "origin", str(up))
        e.git(w, "reset", "-q", "--hard", e.old)
        check("S19 前置:真的停在缺證據的舊提交", _evsl_on(w) == set())
        e.write(w, {"docs/only.md": "只改文件\n"})
        e.git(w, "add", "docs")
        r = e.git(w, "commit", "-qm", "x", ok=False)
        check("S19 提交:擋下、印還原指令", r.returncode == 1 and "git sparse-checkout disable" in r.stderr.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace"))
        r = e.git(w, "push", "-q", "origin", "HEAD:refs/heads/x", ok=False)
        said = r.stderr.decode("utf-8", "replace")
        check("S19 推送:擋下、印還原指令、不是先被版本握手擋", r.returncode != 0 and "git sparse-checkout disable" in said and "版本對不上" not in said, said)
        env = _evsl_fake_git(e, '*" ls-files -t "*')
        for what, a in (("提交", ["pre-commit"]), ("推送", ["pre-push", "origin", str(up)])):
            r = subprocess.run([str(_EVSL_SCRIPTS / "hooks" / a[0]), *a[1:]], cwd=w, env=env, input=b"", capture_output=True, check=False)
            said = r.stderr.decode("utf-8", "replace")
            check(f"S19 {what}、列不出缺哪些:照樣擋", r.returncode != 0 and "git sparse-checkout disable" in said, said)
        e.git(w, "sparse-checkout", "disable")
        check("S19 還原之後:提交與推送都過", e.git(w, "commit", "-qm", "x", ok=False).returncode == 0 and e.git(w, "push", "-q", "origin", "HEAD:refs/heads/x", ok=False).returncode == 0)
    _evsl_case(go)
    texts = [(_EVSL_SCRIPTS / "hooks" / h).read_text(encoding="utf-8") for h in ("pre-commit", "pre-push", "post-checkout")]
    blocks = {t[t.index("# ── evidence-old begin"):t.index("# ── evidence-old end")] for t in texts if "# ── evidence-old begin" in t}
    check("S19 三支掛鉤的判斷逐字相同", len(blocks) == 1 and all("# ── evidence-old begin" in t for t in texts), str(len(blocks)))


def t_evslim_worktree_config_removed():
    """[S20] 個別設定被拿掉、工作區還瘦著:要用證據的指令擋下。翻紅釘:只看稀疏設定開著沒 → 紅。"""
    def go(e):
        w, _ = e.tree("w")
        e.git(e.main, "config", "--unset", "extensions.worktreeConfig")
        r = run_inproc("quote-check", str(w / _EVSL_RR / "甲/r1-a.md"), "--spec", str(w / "keep/k.txt"), cwd=w)
        check("S20 擋下、標準輸出空、講是哪個設定", r.returncode == 2 and r.stdout == "" and "extensions.worktreeConfig" in r.stderr, r.stdout + r.stderr)
        w2, _ = e.tree("w2", at=e.old)
        r = run_inproc("prose-lint", "keep/k.txt", cwd=w2)
        check("S20 ★對照★ 完整的工作區照常", r.returncode == 0, r.stderr)
    _evsl_case(go)


def t_evslim_refuses_without_hook():
    """[S21] 掛鉤在受版控的樹裡、沒有、或同名的是別人的:不收。翻紅釘:只看檔在不在 → 別人的那條紅。"""
    def go(e):
        w, _ = e.tree("w", at=e.old)
        e.git(w, "checkout", "-q", e.new)
        hd = e.top / "hk"
        hd.mkdir()
        for label, val in (("相對路徑、指到樹裡", "scripts/hooks"), ("資料夾裡沒有", str(hd)), ("沒有執行權限", str(hd)), ("別人的同名掛鉤", str(hd)), ("別人的掛鉤只是提到我們的記號", str(hd))):
            if val == "scripts/hooks":
                (w / "scripts/hooks").mkdir()
                shutil.copy(_EVSL_SCRIPTS / "hooks/post-checkout", w / "scripts/hooks/post-checkout")
            if label.startswith("沒有執行"):
                shutil.copy(_EVSL_SCRIPTS / "hooks/post-checkout", hd / "post-checkout")
                (hd / "post-checkout").chmod(0o644)
            if label.startswith("別人"):
                told = "# 不是 # lumos-evidence-hook 那支\n" if "提到" in label else ""
                (hd / "post-checkout").write_text("#!/bin/sh\n" + told + "command -v git-lfs >/dev/null 2>&1\n", encoding="utf-8")
                (hd / "post-checkout").chmod(0o755)
            e.git(e.main, "config", "core.hooksPath", val)
            r = _evsl_slim(w)
            check(f"S21 {label}:擋下、講原因、證據都在", r.returncode == 2 and "post-checkout" in r.stderr and _evsl_on(w) == _EVSL_LOOPS, r.stderr)
            if val == "scripts/hooks":
                check("S21 指到樹裡:講要改成絕對路徑", "絕對路徑" in r.stderr and "git config core.hooksPath" in r.stderr, r.stderr)
                (e.top / "hl").symlink_to(w / "scripts/hooks")
                e.git(e.main, "config", "core.hooksPath", str(e.top / "hl"))
                r = _evsl_slim(w)
                check("S21 路徑在外面、其實是指進樹裡的捷徑:一樣擋下", r.returncode == 2 and "絕對路徑" in r.stderr and _evsl_on(w) == _EVSL_LOOPS, r.stderr)
            shutil.rmtree(w / "scripts/hooks", ignore_errors=True)
        r = run_inproc("evidence", "auto", cwd=w)
        check("S21 掛鉤叫的那支也一樣不收", r.returncode != 0 and _evsl_on(w) == _EVSL_LOOPS, r.stderr)
        for label, bad in _evsl_bad_git():
            with _evsp_patched("_lens_git", bad("--get-all")):
                r = _evsl_slim(w)
            check(f"S21 問不到掛鉤路徑({label}):擋下、講問不到、證據都在", r.returncode == 2 and "問不到 git 的掛鉤路徑" in r.stderr and _evsl_on(w) == _EVSL_LOOPS, r.stderr)
        inside = e.main / ".git/hooks"
        inside.mkdir(exist_ok=True)
        shutil.copy(_EVSL_SCRIPTS / "hooks/post-checkout", inside / "post-checkout")
        e.git(e.main, "config", "--unset", "core.hooksPath")
        r = _evsl_slim(e.main)
        check("S21 掛鉤在主目錄的 .git 裡(切提交不會不見):主目錄也收", r.returncode == 0 and _evsl_on(e.main) == set(), r.stderr)
        e.git(e.main, "sparse-checkout", "disable")
        gl = e.top / "gc"
        gl.write_text(f"[core]\n\thooksPath = {e.top}/none\n", encoding="utf-8")
        e.git(e.main, "config", "core.hooksPath", str(_EVSL_SCRIPTS / "hooks"))
        r = subprocess.run([sys.executable, GRAPHCTL, "evidence", "slim"], cwd=w, env={**os.environ, "GIT_CONFIG_GLOBAL": str(gl)}, capture_output=True, text=True, check=False)
        check("S21 全域與這個 repo 各設一個掛鉤路徑:照 repo 的", r.returncode == 0 and _evsl_on(w) == set(), r.stderr)
        e.git(w, "sparse-checkout", "disable")
        (e.main / "scripts/hooks").mkdir(parents=True)
        shutil.copy(_EVSL_SCRIPTS / "hooks/post-checkout", e.main / "scripts/hooks/post-checkout")
        for n in ("lumos", "evidence_sparse.py"):       # 掛鉤要旁邊有 lumos 才會收
            shutil.copy(_EVSL_SCRIPTS / n, e.main / "scripts" / n)
        e.git(e.main, "config", "core.hooksPath", str(e.main / "scripts/hooks"))
        r = _evsl_slim(e.main)
        told = 'git config core.hooksPath "<主目錄>/scripts/hooks"'
        spaced = e.top / "主 目錄"      # 路徑有空白、照字面代入:指令沒加引號的話 git 會另存一筆截斷的路徑,離開碼還是 0
        spaced.symlink_to(e.main)
        check("S21 掛鉤就在主目錄自己的樹裡、收主目錄:擋下,講主目錄自己收不了", r.returncode == 2 and "主目錄自己收不了" in r.stderr and _evsl_on(e.main) == _EVSL_LOOPS, r.stderr)
        e.git(e.main, "config", "core.hooksPath", "scripts/hooks")
        rel = _evsl_slim(e.main)
        check("S21 改成安裝腳本設的相對路徑、收主目錄:同一句話,指令也在", rel.stderr == r.stderr and told in rel.stderr, rel.stderr)
        e.git(e.main, *shlex.split(told.replace("<主目錄>", str(spaced)))[1:])
        w5, _ = e.tree("w5")
        check("S21 照那句指令做完(主目錄路徑有空白),另開的工作區就是瘦的", _evsl_on(w5) == set() and e.dirty(w5) == "", str(_evsl_on(w5)))
        w6, _ = e.tree("w6")
        e.git(w6, "sparse-checkout", "disable")
        e.git(e.main, "config", "extensions.worktreeConfig", "true")
        e.git(w6, "config", "--worktree", "core.hooksPath", "scripts/hooks")
        (w6 / "scripts/hooks").mkdir()
        r = _evsl_slim(w6)
        own = told.replace("config ", "config --worktree ")
        check("S21 相對路徑設在這個工作區的個別設定:指令改的是同一層", r.returncode == 2 and own in r.stderr, r.stderr)
        (w6 / "scripts/hooks").rmdir()
        e.git(w6, *shlex.split(own.replace("<主目錄>", str(spaced)))[1:])
        r = _evsl_slim(w6)
        check("S21 照那句做完,這個工作區就收得了", r.returncode == 0 and _evsl_on(w6) == set(), r.stderr)
        r = _evsl_slim(w)
        check("S21 同一份掛鉤、收另開的工作區:收", r.returncode == 0 and _evsl_on(w) == set(), r.stderr)
        e.git(w, "sparse-checkout", "disable")
        e.git(e.main, "config", "core.hooksPath", str(_EVSL_SCRIPTS / "hooks"))
        check("S21 ★對照★ 換回自己的掛鉤就收", _evsl_slim(w).returncode == 0 and _evsl_on(w) == set())
    _evsl_case(go)


def t_evslim_hook_not_vendored():
    """[S22] 裝到、更新、從別的專案卸載,都不帶這支掛鉤、不動專案自己的同名掛鉤。翻紅釘:卸載照來源資料夾逐檔刪 → 紅。"""
    m = _load_lumos_inproc()
    src = _EVSL_SCRIPTS.parent
    check("S22 只留在來源的名單有它、安裝清單沒有它", m._SOURCE_ONLY_HOOKS == ("scripts/hooks/post-checkout",) and "scripts/hooks/post-checkout" not in m._VENDORED_ALL)
    top = Path(tempfile.mkdtemp(prefix="gctl-evsl-"))
    try:
        for own in (True, False):
            p = top / f"p{own}"
            (p / "scripts/hooks").mkdir(parents=True)
            _evsp_git(p, "init", "-q")
            mine = p / "scripts/hooks/post-checkout"
            if own:
                mine.write_text("#!/bin/sh\n# 專案自己的\n", encoding="utf-8")
            for step in ("安裝", "更新"):
                m._vendor_toolchain(src, p, "p", no_pull=True, allow_stale=True)
                check(f"S22 {step}(專案{'有' if own else '沒有'}同名掛鉤)", (mine.read_text(encoding="utf-8") == "#!/bin/sh\n# 專案自己的\n") if own else not mine.exists())
            check("S22 前置:真的裝了", (p / "scripts/hooks/pre-push").is_file())
            m._deinit_remove_vendored(p, src)
            check(f"S22 卸載(專案{'有' if own else '沒有'}同名掛鉤)", not (p / "scripts/hooks/pre-push").exists() and ((mine.read_text(encoding="utf-8") == "#!/bin/sh\n# 專案自己的\n") if own else not mine.exists()))
    finally:
        shutil.rmtree(top, ignore_errors=True)


def t_evslim_reader_lock():
    """[S23] 別的指令正在讀證據時不收;讀完就收。翻紅釘:入口不持鎖 → 第一條紅。"""
    def go(e):
        w, _ = e.tree("w")
        got = {}

        def busy(*a, **kw):
            got["r"] = subprocess.run([sys.executable, GRAPHCTL, "evidence", "slim"], cwd=w, capture_output=True, text=True, check=False)
            got["on"] = _evsl_on(w)
            got["other"] = subprocess.run([sys.executable, GRAPHCTL, "evidence", "fetch", "乙"], cwd=w, capture_output=True, text=True, check=False)
            got["peer"] = subprocess.run([sys.executable, GRAPHCTL, "quote-check", str(w / _EVSL_RR / "乙/r1-a.md"), "--spec", str(w / "keep/k.txt")], cwd=w, capture_output=True, text=True, check=False)
            return 0
        with _evsp_patched("cmd_quote_check", busy):
            run_inproc("quote-check", str(w / _EVSL_RR / "甲/r1-a.md"), "--spec", str(w / "keep/k.txt"), cwd=w)
        check("S23 前置:讀的那支補取了甲", got.get("on") == {"甲"}, str(got.get("on")))
        check("S23 正在讀:擋下、講原因", got["r"].returncode == 2 and "正在讀" in got["r"].stderr, got["r"].stderr)
        check("S23 正在讀的時候別人照樣補取", got["other"].returncode == 0 and _evsl_on(w) == {"甲", "乙"}, got["other"].stderr)
        check("S23 兩支讀的指令同時跑:不互等、不擋", "擋下:[證據補取]" not in got["peer"].stderr and "這份審查報告裡" in got["peer"].stderr, got["peer"].stdout + got["peer"].stderr)
        r = _evsl_slim(w)
        check("S23 讀完再跑:收", r.returncode == 0 and _evsl_on(w) == set(), r.stderr)
        with _evsp_patched("cmd_prose_lint", busy):
            run_inproc("prose-lint", str(w / _EVSL_RR / "甲/r1-a.md"), cwd=w)
        check("S23 不必用證據的指令、但參數指到證據檔:一樣持著鎖", got["r"].returncode == 2 and "正在讀" in got["r"].stderr, got["r"].stderr)
    _evsl_case(go)


def _evsl_ci_fetch_problems(ci, rules):
    """流程檔裡跑全套的那些機器有沒有照瘦身規則取檔、其他工作有沒有維持完整取檔;回問題清單,空的=合格。"""
    parts = re.split(r"(?m)^  ([A-Za-z0-9_-]+):\s*$", ci[ci.index("\njobs:\n"):])
    out = []
    for name, body in zip(parts[1::2], parts[2::2], strict=True):
        steps = [s for s in re.split(r"\n(?=      - )", body) if "uses: actions/checkout@" in s]
        for s in steps:
            block = re.search(r"(?m)^          sparse-checkout: \|\n((?:(?:            .*| *)\n)+)", s + "\n")    # 空行之後的縮排行仍屬於這一段
            got = tuple(x.strip() for x in block.group(1).splitlines() if x.strip()) if block else ()
            if name != "shards":
                out += [f"{name} 不該少取"] if "sparse-checkout" in s or "filter:" in s else []
                continue
            out += [] if got == rules else [f"shards 的規則是 {got}"]
            out += [] if re.search(r"(?m)^          sparse-checkout-cone-mode: false\b", s) else ["shards 沒關掉只認資料夾的模式"]
            out += [] if re.search(r"(?m)^          fetch-depth: 0\b", s) else ["shards 沒抓全部提交"]
            out += ["shards 另設了 filter,會蓋掉「用到才抓」"] if re.search(r"(?m)^          filter:", s) else []
        out += [] if steps or name != "shards" else ["shards 沒有取檔步驟"]
        if name == "shards":      # 補舊版內容那一步:要有、要排在跑測試前面、真的照清單抓
            fill, run = body.find("- name: 補上全套測試會讀的舊版內容"), body.find("scripts/test_lumos.py --shard")
            step = body[fill:].split("\n      - ", 1)[0] if fill >= 0 else ""
            out += [] if 0 <= fill < run else ["shards 沒有在跑測試前補舊版內容"]
            out += [] if re.search(r"(?m)^          git .*\bfetch\b.* --filter=blob:none --stdin < /tmp/need-blobs\.txt$", step) and "set -eo pipefail" in step else ["shards 補舊版內容那一步沒有照清單抓、或失敗不會紅"]
    return out


def t_evslim_ci_shards_fetch():
    """跑全套的機器不下載審查證據:規則跟工具自己的瘦身規則同一份;後盾與其他工作照舊抓完整。
    翻紅釘:流程檔拿掉稀疏取檔、規則少一行、改成只認資料夾的模式、只抓最近提交、後盾也變瘦 → 紅。"""
    _need_src(".github/workflows/ci.yml")
    ci = (_EVSL_SCRIPTS.parent / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    rules = tuple(_load_lumos_inproc()._evidence_module().SLIM_RULES)
    check("雲端跑全套的機器照瘦身規則取檔,其他工作抓完整", _evsl_ci_fetch_problems(ci, rules) == [], str(_evsl_ci_fetch_problems(ci, rules)))
    at = ci.index("\n  shards:\n")
    end = ci.index("\n  gates:\n")
    for label, a, b in (("規則少一行", f"            {rules[1]}\n", ""), ("只認資料夾", "cone-mode: false", "cone-mode: true"),
                        ("空行後多排除一塊", f"            {rules[1]}\n", f"            {rules[1]}\n\n            !/docs/\n"),
                        ("只抓最近", "fetch-depth: 0", "fetch-depth: 1"), ("整段拿掉", "sparse-checkout: |", "x: |"),
                        ("補舊版內容那一步拿掉", "- name: 補上全套測試會讀的舊版內容", "- name: x"), ("補舊版內容失敗不紅", "set -eo pipefail\n          s=", "s="),
                        ("補舊版內容不抓", "--filter=blob:none --stdin <", "--filter=blob:none --stdin --dry-run <"),
                        ("另設過濾", "          fetch-depth: 0", "          filter: tree:0\n          fetch-depth: 0")):
        bad = ci[:at] + ci[at:end].replace(a, b, 1) + ci[end:]
        check(f"改壞「{label}」要抓到", bad != ci and _evsl_ci_fetch_problems(bad, rules) != [], label)
    bad = ci[:end] + ci[end:].replace("          fetch-depth: 0", "          sparse-checkout: |\n            /*\n          fetch-depth: 0", 1)
    check("改壞「後盾也變瘦」要抓到", bad != ci and _evsl_ci_fetch_problems(bad, rules) == ["gates 不該少取"], str(_evsl_ci_fetch_problems(bad, rules)))
