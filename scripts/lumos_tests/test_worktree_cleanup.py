# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_worktree_cleanup:Lumos 收自己的暫存工作樹時,不可以動到使用者另開的工作樹。由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 使用者的工作樹「資料夾暫時不在」(隨身碟沒掛、資料夾搬走、沙箱裡看不到)時,git 的整批清理會把它的登記整筆刪掉,
# 已加入沒提交的內容、操作紀錄、沒掛分支的提交跟著失去入口([[Issues/收暫存工作樹會清掉使用者的工作區登記]])。
# ruff: noqa: F821
import contextlib as _wtc_ctx
import os as _wtc_os
import re as _wtc_re
import time as _wtc_time


def _wtc_g(where, *a, **kw):
    return subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "-C", str(where), *a], capture_output=True, text=True, **kw)


def _wtc_repo():
    root = Path(tempfile.mkdtemp(prefix="gctl-wtc-repo-"))
    _wtc_g(root, "init", "-q")
    (root / "a.txt").write_text("a\n", encoding="utf-8")
    _wtc_g(root, "add", "-A")
    _wtc_g(root, "commit", "-qm", "x")
    return root


def _wtc_admin(tree):
    return Path(_wtc_g(tree, "rev-parse", "--absolute-git-dir").stdout.strip())


# 三個 with 用的輔助都拆成「步驟」加一層:裝飾器直接放在最外層,查沒定義名稱的測試(t_tsplit_no_undefined_names)會把標準庫自己的名字算成這裡的
def _wtc_user_steps(root):
    home = Path(tempfile.mkdtemp(prefix="gctl-wtc-user-"))
    tree, keep, legacy = home / "usb" / "w", home / "usb" / "keep", home / "lumos-kill-ab12cd34" / "wt"
    try:
        for t in (tree, keep, legacy):
            assert _wtc_g(root, "worktree", "add", "-q", "--detach", str(t)).returncode == 0
        (tree / "only-here.txt").write_text("沒掛分支的提交\n", encoding="utf-8")
        _wtc_g(tree, "add", "only-here.txt")
        _wtc_g(tree, "commit", "-qm", "沒掛分支", "--no-verify")
        (tree / "staged.txt").write_text("已加入沒提交\n", encoding="utf-8")
        _wtc_g(tree, "add", "staged.txt")
        _wtc_g(root, "worktree", "lock", "--reason", "放在隨身碟", str(keep))
        admins = [_wtc_admin(t) for t in (tree, keep, legacy)]
        assert _wtc_g(tree, "status", "--porcelain").stdout == "A  staged.txt\n" and all(a.parent.name == "worktrees" for a in admins), admins
        (home / "usb").rename(home / "usb-off")
        _ksp_sh.rmtree(legacy.parent)

        def snap():
            return {f"{n}/{p.relative_to(a)}": p.read_bytes() for n, a in zip(("w", "keep", "legacy"), admins)
                    for p in sorted(a.rglob("*")) if p.is_file()}

        def back():
            (home / "usb-off").rename(home / "usb")
            return _wtc_g(tree, "status", "--porcelain").stdout
        yield snap, back
    finally:
        _ksp_sh.rmtree(home, ignore_errors=True)


def _wtc_user(root):
    """替 root 準備三筆不准動到的登記,資料夾全都不在:
    w      使用者的工作樹(已加入沒提交的內容、沒掛分支的提交、操作紀錄),資料夾搬走,模擬隨身碟沒掛;
    keep   使用者自己上鎖的,資料夾也搬走;
    legacy 改版前的 lumos 留下的(沒上鎖、認不出來),暫存資料夾已被系統清掉。
    給出 (快照函式, 掛回來的函式):快照是三個登記資料夾裡每個檔的內容;掛回來之後回 w 的 git status(登記沒了就是空字串)。"""
    return _wtc_ctx.contextmanager(_wtc_user_steps)(root)


def _wtc_own(root):
    """root 登記著、不是 _wtc_user 那三筆的工作樹路徑。"""
    out = _wtc_g(root, "worktree", "list", "--porcelain").stdout
    paths = [ln[len("worktree "):] for ln in out.splitlines() if ln.startswith("worktree ")][1:]
    return [p for p in paths if "/gctl-wtc-user-" not in p]


def _wtc_same(name, root, run):
    """三筆登記的資料夾都不在時跑一次 run() → 登記前後一字不差、自己的收乾淨、資料夾回來後照常能用。run 回 (有沒有真的跑到, 說明)。"""
    with _wtc_user(root) as (snap, back):
        before = snap()
        ran, why = run()
        after = snap()
        check(f"★前置★ {name}:真的跑到", ran, why)
        check(f"{name}:使用者的、使用者上鎖的、改版前留下的,三筆登記前後一字不差", len(before) > 9 and after == before,
              f"少了 {sorted(set(before) - set(after))} 變了 {[k for k in after if after[k] != before.get(k)]}")
        check(f"{name}:自己的暫存工作樹收掉了", _wtc_own(root) == [], str(_wtc_own(root)))
        check(f"{name}:資料夾掛回來後照常能用、已加入的內容還在", back() == "A  staged.txt\n", "")


def _wtc_tmp_steps(*stale):
    d = Path(_wtc_os.path.realpath(tempfile.mkdtemp(prefix="gctl-wtc-tmp-")))
    for n in stale:
        (d / n).mkdir()
        _wtc_age(d / n)
    saved, env = tempfile.tempdir, _wtc_os.environ.get("TMPDIR")
    tempfile.tempdir, _wtc_os.environ["TMPDIR"] = str(d), str(d)
    try:
        yield d
    finally:
        tempfile.tempdir = saved
        if env is None:
            _wtc_os.environ.pop("TMPDIR", None)
        else:
            _wtc_os.environ["TMPDIR"] = env
        _ksp_sh.rmtree(d, ignore_errors=True)


def _wtc_tmp(*stale):
    """這段時間 lumos 的暫存區換成自己的資料夾(行程內與子程序都換),裡面先放幾個超過一天的殘骸資料夾 → 暫存區路徑。"""
    return _wtc_ctx.contextmanager(_wtc_tmp_steps)(*stale)


def _wtc_age(folder, admin=None):
    """把暫存資料夾(與它的登記裡寫的開樹時間)改成兩天前。"""
    old = _wtc_time.time() - 2 * 86400
    if folder is not None:
        _wtc_os.utime(folder, (old, old))
    if admin is not None:
        txt = (admin / "locked").read_text(encoding="utf-8")
        new = _wtc_re.sub(r"^lumos-temp [0-9]+ ", f"lumos-temp {int(old)} ", txt)
        assert new != txt, txt
        (admin / "locked").write_text(new, encoding="utf-8")


def t_wtclean_commands_keep_user_worktree():
    """會開暫存工作樹的三個真指令(guard kill、loop fix-check、lint-new 的整專案命令)各跑一次,暫存區另放超過一天的殘骸讓清殘骸那條路也跑到。
    應抓到的錯:收尾或清殘骸時對使用者的專案跑整批清理。"""
    import json as _j
    root, v = _mk_kill_env()
    (v / "Systems" / "Limit.md").write_text(_kr_note([_kr_recipe("prod.py", new="LIMIT = 99")]), encoding="utf-8")
    _kr_commit(root)

    def kill():
        r = _kgk_run(root, v, "Systems/Limit", "--json")
        return '"killed"' in r.stdout, r.stdout[-300:] + r.stderr[-300:]
    _wtc_same("guard kill", root, kill)

    froot, fv, fbase, _h = _fc_env()
    _fc_ledger(froot, fv)
    _fc_record(froot, fbase, [_fc_group()])

    def fix():
        with _wtc_tmp("lumos-fixcheck-old") as d:
            r = _fc_check(froot, fv)
            return r.returncode == 0 and not (d / "lumos-fixcheck-old").exists(), r.stdout[-300:] + r.stderr[-300:]
    _wtc_same("loop fix-check", froot, fix)

    lroot, commit, mb = _honest_gate()
    cmd, log = _csg_cmd(mb)
    h = commit({"A/Foo.cs": "class Foo {\n}\n", ".lumos/lint-project.json": _j.dumps({"cs": [cmd]})})

    def lint():
        with _wtc_tmp("lumos-lintproj-old") as d:
            r = subprocess.run([sys.executable, GRAPHCTL, "lint-new", "--diff", f"{mb}..{h}", "--repo", str(lroot)],
                               capture_output=True, text=True, cwd=str(lroot), stdin=subprocess.DEVNULL)
            return len(_csg_runs(log)) == 2 and not (d / "lumos-lintproj-old").exists(), r.stdout[-300:] + r.stderr[-300:]
    _wtc_same("lint-new 整專案命令", lroot, lint)
    for x in (root, froot, lroot):
        _ksp_sh.rmtree(x, ignore_errors=True)


def t_wtclean_sweep_only_callers_keep_user_worktree():
    """只清殘骸、不開樹的三個入口(xctest、有 C# 綁定的合約測試閘、平行 choice-kill)各用自己的前綴清一次。
    三個入口都只呼叫 _isolated_worktree_sweep(先核對原文裡真的是這樣),所以在行程內直接叫它。"""
    m = _load_lumos_inproc()
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    got = sorted(_wtc_re.findall(r"^ +_isolated_worktree_sweep\([^,]+, (.+?)\)", src, _wtc_re.MULTILINE))
    check("★前置★ 清殘骸的呼叫點就是這幾個前綴(多了一個就要補進這支)",
          got == sorted(["prefix", "_XCT_TMP_PREFIX", "_BOUND_CS_RESULT_PREFIX", '"lumos-ckshard-"']), str(got))
    root = _wtc_repo()
    for pre in (m._XCT_TMP_PREFIX, m._BOUND_CS_RESULT_PREFIX, "lumos-ckshard-"):
        def run(pre=pre):
            with _wtc_tmp(pre + "old") as d:
                m._isolated_worktree_sweep(root, pre)
                return not (d / (pre + "old")).exists(), "殘骸沒被清掉"
        _wtc_same(f"清殘骸 {pre}", root, run)
    _ksp_sh.rmtree(root, ignore_errors=True)


def t_wtclean_every_exit_leaves_nothing():
    """離開的每一條路都收乾淨自己的、不碰別人的:正常、樹裡的 .git 被弄掉、專案的 post-checkout 掛鉤讓 git 回報失敗(樹其實已登記)、
    裡面丟例外、根本不是 repo。應抓到的錯:只在 git 回報成功時才解除登記;解除失敗就不管。"""
    m = _load_lumos_inproc()
    root = _wtc_repo()

    def normal():
        with m._isolated_worktree(root) as wt:
            return wt.ok and (Path(wt.path) / "a.txt").is_file(), wt.err

    def no_dotgit():
        with m._isolated_worktree(root) as wt:
            (Path(wt.path) / ".git").unlink()
            return wt.ok, wt.err

    def hook_fails():
        hook = root / ".git" / "hooks" / "post-checkout"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        hook.chmod(0o755)
        try:
            with m._isolated_worktree(root) as wt:
                return not wt.ok and Path(wt.path).is_dir(), f"{wt.ok} {wt.err}"
        finally:
            hook.unlink()

    def raises():
        try:
            with m._isolated_worktree(root):
                raise KeyboardInterrupt
        except KeyboardInterrupt:
            return True, ""
    for name, fn in (("正常離開", normal), ("樹裡的 .git 被弄掉", no_dotgit), ("掛鉤讓開樹回報失敗", hook_fails), ("裡面被中斷", raises)):
        with _wtc_tmp() as d:
            _wtc_same(name, root, fn)
            check(f"{name}:暫存資料夾也刪了", list(d.iterdir()) == [], str(list(d.iterdir())))
    norepo = Path(tempfile.mkdtemp(prefix="gctl-wtc-norepo-"))
    with _wtc_tmp() as d:
        with m._isolated_worktree(norepo) as wt:
            check("不是 repo:照舊不丟例外、給得出原因", not wt.ok and wt.err, wt.err)
        check("不是 repo:暫存資料夾也刪了", list(d.iterdir()) == [], "")
    for x in (root, norepo):
        _ksp_sh.rmtree(x, ignore_errors=True)


_WTC_CHILD = r"""
import importlib.machinery, importlib.util, os, sys, time
ld = importlib.machinery.SourceFileLoader("lumos_wtc", sys.argv[1])
m = importlib.util.module_from_spec(importlib.util.spec_from_loader("lumos_wtc", ld)); ld.exec_module(m)
root, mode = sys.argv[2:4]
if mode == "hold":
    with m._isolated_worktree(root, prefix="lumos-kill-") as wt:
        print(wt.path, flush=True)
        time.sleep(600)
import subprocess
bad = done = race = 0
print("ready", flush=True)
sys.stdin.readline()
while done < 8 and not bad:
    with m._isolated_worktree(root, prefix="lumos-kill-", sweep_repo=root) as wt:
        if not wt.ok:
            # git 自己的搶跑:兩個 git 同時開收,一邊讀到另一邊剛建、還沒寫好的登記(純 git 不經過 lumos 也會,約兩千次一次)。重開,最多三次
            race += 1
            bad += race > 3 or not ("commondir" in wt.err or "could not create directory of" in wt.err)
            print("開不成", wt.err, flush=True)
            continue
        done += 1
        open(os.path.join(wt.path, "mine"), "w").close()
        r = subprocess.run(["git", "-C", wt.path, "status", "--porcelain"], capture_output=True, text=True)
        if r.stdout != "?? mine\n":
            bad += 1
            print("樹壞了", r.stdout, r.stderr, flush=True)
print("bad", bad, flush=True)
"""


def _wtc_killed(root, slow=False):
    """真的開一個 lumos 程序,開好樹(slow=True 時停在 git 取出檔案的半路)就強殺整組 → (暫存資料夾, 登記資料夾)。"""
    import signal as _sig
    tmp = Path(tempfile.gettempdir())
    seen = set(tmp.glob("lumos-kill-*"))
    regs = root / ".git" / "worktrees"
    known = set(regs.iterdir()) if regs.is_dir() else set()
    p = subprocess.Popen([sys.executable, "-c", _WTC_CHILD, GRAPHCTL, str(root), "hold"], stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, text=True, start_new_session=True)
    try:
        if slow:
            end = _wtc_time.monotonic() + 60
            while not (root / "smudging").exists() and _wtc_time.monotonic() < end:
                _wtc_time.sleep(0.05)
            assert (root / "smudging").exists()
        else:
            assert p.stdout.readline().strip()
    finally:
        _wtc_os.killpg(p.pid, _sig.SIGKILL)
        p.wait()
        p.stdout.close()
    (folder,) = set(tmp.glob("lumos-kill-*")) - seen
    (admin,) = set(regs.iterdir()) - known
    return folder, admin


def t_wtclean_killed_leftovers_collected():
    """被強殺留下的自家暫存照樣收得掉:資料夾還在的、資料夾已被系統清掉的、取出檔案到一半被殺的、別的 repo 留下的。
    不到一天的、使用者自己改鎖起來要留的不收。應抓到的錯:拿掉整批清理之後殘骸永遠留著;只看「不在」就收(容器裡活著的會中)。"""
    m = _load_lumos_inproc()
    root, other = _wtc_repo(), _wtc_repo()

    def case(name, make, gone):
        def run():
            with _wtc_tmp():
                folder, admin = make()
                locked = (admin / "locked").read_text(encoding="utf-8")
                if gone:
                    _ksp_sh.rmtree(folder)
                with m._isolated_worktree(root, prefix="lumos-kill-", sweep_repo=root) as wt:
                    ok = wt.ok
                check(f"{name}:不到一天時不收", admin.exists() and (gone or folder.exists()), "")
                _wtc_age(None if gone else folder, admin)
                with m._isolated_worktree(root, prefix="lumos-kill-", sweep_repo=root) as wt:
                    ok = ok and wt.ok
                check(f"{name}:過一天後,資料夾與登記都收掉", not folder.exists() and not admin.exists(), f"{folder.exists()} {admin.exists()}")
                return ok and locked.startswith("lumos-temp "), locked
        _wtc_same(name, root, run)
    case("強殺、資料夾還在", lambda: _wtc_killed(root), False)
    case("強殺、資料夾被系統清掉", lambda: _wtc_killed(root), True)
    case("別的 repo 留下的", lambda: _wtc_killed(other), False)

    (root / ".gitattributes").write_text("z.k filter=slow\n", encoding="utf-8")
    (root / "z.k").write_text("k\n", encoding="utf-8")
    _wtc_g(root, "add", "-A")
    _wtc_g(root, "commit", "-qm", "k")
    _wtc_g(root, "config", "filter.slow.smudge", f"touch '{root}/smudging'; sleep 30; cat")

    def half():
        got = _wtc_killed(root, slow=True)
        _wtc_g(root, "config", "--unset", "filter.slow.smudge")
        return got
    with _wtc_tmp():   # 使用者那三筆要在換上慢濾鏡之前開好,所以這一題自己收尾,不走 case
        folder, admin = half()
        check("★前置★ 取出到一半被殺:鎖的理由已經是自己的", (admin / "locked").read_text(encoding="utf-8").startswith("lumos-temp "), "")
        _ksp_sh.rmtree(folder)
        _wtc_age(None, admin)
        m._isolated_worktree_forget(root)
        check("取出到一半被殺、資料夾也沒了:照樣收掉", not admin.exists(), "")

        folder, admin = _wtc_killed(root)
        _wtc_age(None, admin)
        m._isolated_worktree_forget(root)
        check("開了超過一天、但資料夾還在用的:不收", (folder / "wt" / "a.txt").is_file() and admin.is_dir(), "")
        (admin / "locked").write_text("我要留著看\n", encoding="utf-8")
        _wtc_age(folder)
        m._isolated_worktree_sweep(root, "lumos-kill-")
        check("使用者自己改鎖起來的暫存樹:資料夾與登記都不動", (folder / "wt" / "a.txt").is_file() and admin.is_dir(), "")
    for x in (root, other):
        _ksp_sh.rmtree(x, ignore_errors=True)


def t_wtclean_kept_tree_becomes_users():
    """--keep-worktree 留下的現場解開鎖、交給使用者:之後資料夾被搬走也不會被當成自己的殘骸收掉;普通的移除指令就移得掉。"""
    m = _load_lumos_inproc()
    root, kept = _wtc_repo(), []
    with _wtc_tmp() as d:
        with m._isolated_worktree(root, keep=True, on_keep=kept.append) as wt:
            check("★前置★ 用的時候是鎖著的", (_wtc_admin(wt.path) / "locked").is_file(), wt.err)
        admin = _wtc_admin(kept[0])
        check("留下的現場沒有鎖", admin.is_dir() and not (admin / "locked").exists(), str(kept))
        Path(kept[0]).parent.rename(d / "moved")
        m._isolated_worktree_forget(root)
        check("搬走之後登記還在", admin.is_dir(), "")
        (d / "moved").rename(Path(kept[0]).parent)
        r = _wtc_g(root, "worktree", "remove", "--force", kept[0])
        check("使用者用普通的移除指令就移得掉", r.returncode == 0 and not admin.exists(), r.stderr)
    _ksp_sh.rmtree(root, ignore_errors=True)


def _wtc_old_git(dirname, remove):
    """包一層的假 git,放進 dirname → 記參數的檔。都不認得開樹時的 --reason(2.33 以前,照用法錯誤回 129);
    remove="locked":移除遇到上鎖的一律拒絕、強制幾次都一樣,也不認得縮寫 -f(2.17 到 2.19;照真的 2.17.1 實跑的反應寫);remove="none":沒有移除這個子指令(2.17 以前)。"""
    log, real = dirname / "log", _ksp_sh.which("git")
    no_remove = """echo "usage: git worktree add" >&2; exit 129"""
    if remove == "locked":
        no_remove = f"""for p in "$@"; do [ "$p" != -f ] || {{ echo "error: unknown switch \\`f'" >&2; exit 129; }}; done
  if '{real}' -C "$2" worktree list --porcelain | grep -A3 -F -x "worktree $p" | grep -q '^locked'; then echo "fatal: cannot remove a locked working tree" >&2; exit 128; fi"""
    (dirname / "git").write_text(f"""#!/bin/sh
echo "$*" >> '{log}'
case "$3 $4 $*" in
"worktree add "*--reason*) echo "error: unknown option \\`reason'" >&2; exit 129 ;;
"worktree remove "*) {no_remove} ;;
esac
exec '{real}' "$@"
""", encoding="utf-8")
    (dirname / "git").chmod(0o755)
    return log


def _wtc_path_first_steps(d):
    path = _wtc_os.environ["PATH"]
    _wtc_os.environ["PATH"] = f"{d}{_wtc_os.pathsep}{path}"
    try:
        yield
    finally:
        _wtc_os.environ["PATH"] = path


def _wtc_path_first(d):
    return _wtc_ctx.contextmanager(_wtc_path_first_steps)(d)


def t_wtclean_old_git_still_works():
    """git 舊到開樹時不認得 --reason(2.33 以前):照樣開得起來、事後補上同一個理由,也不退回整批清理。收尾分兩種年紀:
    2.17 到 2.19 不肯移除上鎖的樹:照樣收乾淨。更早沒有移除指令:登記解了鎖留著,使用者或 git 自己回收得掉。
    應抓到的錯:只會強制移除上鎖的樹,每跑一次就多一筆誰都清不掉的上鎖登記。"""
    m = _load_lumos_inproc()
    for age, remove in (("2.17 到 2.19", "locked"), ("2.17 以前", "none")):
        root = _wtc_repo()
        shim = Path(tempfile.mkdtemp(prefix="gctl-wtc-shim-"))
        log = _wtc_old_git(shim, remove)

        def run(root=root, shim=shim, log=log, age=age, last=remove == "none"):
            with _wtc_path_first(shim):
                with m._isolated_worktree(root) as wt:
                    lock = (_wtc_admin(wt.path) / "locked").read_text(encoding="utf-8") if wt.ok else ""
            calls = log.read_text(encoding="utf-8")
            check(f"舊 git {age}:兩次開樹(第一次被拒)、沒有整批清理", calls.count("worktree add") == 2 and "prune" not in calls, calls)
            left = [p for p in _wtc_own(root) if (root / ".git" / "worktrees").is_dir()]
            if last:
                locked = [a.name for a in (root / ".git" / "worktrees").iterdir() if (a / "locked").exists()]
                check(f"舊 git {age}:留下的那一筆沒有鎖(git 自己回收得掉),只有使用者那筆還鎖著", len(left) == 1 and locked == ["keep"], f"{left} {locked}")
                _wtc_g(root, "worktree", "remove", "--force", left[0])
            return wt.ok and lock.startswith("lumos-temp "), f"{wt.err} {lock}"
        _wtc_same(f"舊 git {age}", root, run)
        for x in (root, shim):
            _ksp_sh.rmtree(x, ignore_errors=True)


def t_wtclean_vanished_leftovers():
    """被強殺留下、暫存資料夾也被系統清掉的登記:只清殘骸的入口(不開樹)順手解除;git 是 2.17 到 2.19、移除要先解鎖時也收得掉。
    應抓到的錯:解了鎖卻沒接著移除,那一筆從此認不出是自己的;清殘骸只管還看得到的資料夾。"""
    m = _load_lumos_inproc()
    shim = Path(tempfile.mkdtemp(prefix="gctl-wtc-shim-"))
    _wtc_old_git(shim, "locked")
    for name, ctx in (("現在的 git", _wtc_ctx.nullcontext()), ("舊 git 2.17 到 2.19", _wtc_path_first(shim))):
        root = _wtc_repo()
        with _wtc_tmp("lumos-kill-old") as d, ctx:
            tree = d / "lumos-kill-gone" / "wt"
            tree.parent.mkdir()
            assert m._isolated_worktree_add(root, str(tree), "").returncode == 0
            admin = _wtc_admin(tree)
            _wtc_age(None, admin)
            _ksp_sh.rmtree(tree.parent)
            m._isolated_worktree_sweep(root, "lumos-kill-")
            check(f"{name}:資料夾早就不在的那一筆也解除了", not (d / "lumos-kill-old").exists() and not admin.exists(), str(admin.exists()))
        _ksp_sh.rmtree(root, ignore_errors=True)
    _ksp_sh.rmtree(shim, ignore_errors=True)


def t_wtclean_sweep_asks_the_right_repo():
    """清殘骸時,暫存區裡的樹可能是別的 repo 開的。一條規則:判不出是誰的、或讀不到它的鎖,就不動。
    掛鉤裡 git 會帶著指到目前 repo 的 GIT_DIR,問「這棵樹屬於誰」不能被它帶歪。
    應抓到的錯:問錯 repo、查不到鎖就當沒上鎖,把使用者鎖起來要留的整個刪掉;自家的登記沒解除、鎖著誰都清不掉。"""
    m = _load_lumos_inproc()
    root = _wtc_repo()
    shim = Path(tempfile.mkdtemp(prefix="gctl-wtc-shim-"))
    log = _wtc_old_git(shim, "locked")
    saved = _wtc_os.environ.get("GIT_DIR")
    ours = f"lumos-temp {int(_wtc_time.time()) - 2 * 86400} (temporary)\n"

    def case(name, lock, spoil=lambda other, admin: None, hook=False, gone=False, old=False):
        other = _wtc_repo()
        moved = other.with_name(other.name + "-moved")
        with _wtc_tmp() as d:
            tree, lost = d / "lumos-kill-x" / "wt", d / "lumos-kill-lost" / "wt"
            if hook:      # 同一個 repo 另有一筆自家的,資料夾早就不在:順著收的時候也不能問錯 repo
                _wtc_g(other, "worktree", "add", "-q", "--detach", str(lost))
                lost_admin = _wtc_admin(lost)
                (lost_admin / "locked").write_text(ours, encoding="utf-8")
                _ksp_sh.rmtree(lost.parent)
            _wtc_g(other, "worktree", "add", "-q", "--detach", str(tree))
            admin = _wtc_admin(tree)
            (admin / "locked").write_text(lock, encoding="utf-8")
            (tree / "mine.txt").write_text("沒提交的\n", encoding="utf-8")
            spoil(other, admin)
            _wtc_age(tree.parent)
            if hook:
                _wtc_os.environ["GIT_DIR"] = str(root / ".git")
            try:
                with _wtc_path_first(shim) if old else _wtc_ctx.nullcontext():
                    m._isolated_worktree_sweep(root, "lumos-kill-")
            finally:
                if saved is None:
                    _wtc_os.environ.pop("GIT_DIR", None)
                else:
                    _wtc_os.environ["GIT_DIR"] = saved
            if moved.exists():
                moved.rename(other)
            if (admin / "locked").exists():
                (admin / "locked").chmod(0o644)
            kept = (tree / "mine.txt").is_file() and admin.is_dir()
            check(name, (not tree.parent.exists() and not admin.exists()) if gone else kept, f"資料夾 {tree.exists()} 登記 {admin.exists()}")
            if hook and gone:
                check(f"{name}(同一個 repo 裡資料夾早就不在的那一筆也收)", not lost_admin.exists(), "")
        for x in (other, moved):
            _ksp_sh.rmtree(x, ignore_errors=True)
    case("掛鉤裡跑:別的 repo 裡使用者鎖起來的,不動", "我要留著看\n", hook=True)
    case("掛鉤裡跑:別的 repo 裡自家的殘骸,資料夾與登記都收掉", ours, hook=True, gone=True)
    case("掛鉤裡跑、git 又是 2.17 到 2.19(先解鎖再移除的那條路):自家的殘骸照樣收掉", ours, hook=True, gone=True, old=True)
    did = log.read_text(encoding="utf-8")
    check("★前置★ 上一題真的走了先解鎖再移除的那條路,兩筆都是", did.count("worktree unlock") == 2 and did.count("worktree remove") >= 4, did)
    case("那個 repo 這時不在原位(隨身碟沒掛):判不出,不動", "我要留著看\n", lambda o, a: o.rename(o.with_name(o.name + "-moved")))
    case("鎖讀不到:不動", "我要留著看\n", lambda o, a: (a / "locked").chmod(0))
    for word in ("initializing", "正在初始化", "初始化"):
        case(f"git 開樹開到一半的鎖({word}):照收", word + "\n", gone=True)
    for x in (root, shim):
        _ksp_sh.rmtree(x, ignore_errors=True)


def t_wtclean_two_lumos_do_not_collect_each_other():
    """兩個 lumos 程序在同一個 repo 同時開開收收各 8 次(git 自己搶跑開不成的重開,不算),旁邊另有一棵開著不動的:誰都不會少掉自己的樹,最後只剩開著的那一棵。"""
    m = _load_lumos_inproc()
    root = _wtc_repo()
    with _wtc_tmp() as d:
        def run():
            with m._isolated_worktree(root, prefix="lumos-kill-") as still:
                ps = [subprocess.Popen([sys.executable, "-c", _WTC_CHILD, GRAPHCTL, str(root), "loop"], stdin=subprocess.PIPE,
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for _ in range(2)]
                for p in ps:
                    p.stdout.readline()
                for p in ps:
                    p.stdin.write("go\n")
                    p.stdin.flush()
                outs = [p.communicate(timeout=120)[0] for p in ps]
                alive = _wtc_g(still.path, "status", "--porcelain")
                check("開著不動的那一棵還是好的", alive.returncode == 0 and alive.stdout == "", alive.stderr)
            return all(o.strip().endswith("bad 0") for o in outs), str(outs)
        _wtc_same("兩份同時收尾", root, run)
        check("兩份同時收尾:暫存資料夾都刪了", list(d.iterdir()) == [], str(list(d.iterdir())))
    _ksp_sh.rmtree(root, ignore_errors=True)
