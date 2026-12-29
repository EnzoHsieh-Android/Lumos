# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_commit_batch:提交前的檢查併成一次啟動(scripts/hooks/pre-commit 的檢查表與主程式的 commit-checks)。由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 條款與預期值在圖譜 Projects/提交檢查併成一次啟動_計劃。多數測試用假的主程式:把真的那幾個函式原文搬進去、檢查換成會照指示做事的假檢查;
# 名字帶 real 的輔助函式才開真的主程式。「逐次」=設 LUMOS_COMMIT_SEQUENTIAL,「併跑」=不設。
# ruff: noqa: F821
import json as _cb_json
import os as _cb_os
import re as _cb_re
import signal as _cb_signal
import subprocess as _cb_sp
import time as _cb_time

_CB_SEQ = "照 LUMOS_COMMIT_SEQUENTIAL 的設定,這次一道一道跑,檢查一道都不少\n"
_CB_FELL = _cb_re.compile(r"^併跑沒有啟動\(離開碼 \d+\),這次改成一道一道跑,檢查一道都不少\n", _cb_re.M)
_CB_OWN = "擋下:提交前的檢查程式自己沒跑完"
_CB_FIVE = ("cochange", "delguard", "lint", "home", "note-shape")
_CB_KIND = dict(zip(_CB_FIVE, ("remind", "remind", "lint", "gate", "gate")))

_CB_HEAD = '''import json, os, signal, subprocess, sys, time
class WriteBlocked(Exception): pass
class _LedgerDamaged(Exception): pass
class _EvidenceBlocked(Exception): pass
_EVIDENCE_BLOCK, _EVIDENCE_RC = "", 2
STATE = "clean"
def _evidence_release(): pass
def _git_missing_seen(): return {}
def _git_missing_judge(rc): return rc
def _boom(*a): raise OSError("故意的")
def log(**kw):
    fd = os.open(os.environ["CB_LOG"], os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    os.write(fd, (json.dumps(kw) + "\\n").encode())
    os.close(fd)
log(load=sys.argv[1:2])
def main():
    global STATE
    a = sys.argv[1:]
    if a == ["python-path"]:
        print(sys.executable)
        return 0
    if a[0] not in ("cochange", "delguard", "lint", "home", "note-shape"):
        print("不認得", a[0], file=sys.stderr)
        return 2
    log(args=a)
    print("第一行", a[0])
    print("講一句", a[0], file=sys.stderr)
    print("第二行", a[0])
    what, _, n = json.loads(os.environ.get("CB_ACT", "{}")).get(a[0], "rc:0").partition(":")
    if what == "rc": return int(n)
    if what == "raise": raise {"RuntimeError": RuntimeError, "WriteBlocked": WriteBlocked}[n]("故意的")
    if what == "exit": os._exit(int(n))
    if what == "kill":
        if n != "9": signal.signal(int(n), signal.SIG_DFL)
        os.kill(os.getpid(), int(n)); time.sleep(5)
    if what == "big": print("字" * int(n)); return 1
    if what == "blank": print("\\n\\n  中間\\0有空位元組\\n\\n"); return 1
    if what == "sleep": time.sleep(float(n))
    if what == "call": log(call=subprocess.run(["sh", "-c", "exit " + n]).returncode)
    if what == "background" and not os.fork():
        null = os.open(os.devnull, os.O_RDWR)
        for fd in (0, 1, 2): os.dup2(null, fd)
        log(pid=os.getpid())
        time.sleep(float(n))
        os._exit(0)
    if what == "dirty":
        os.environ["CB_DIRTY"] = os.environ["TMPDIR"] = "/"
        os.umask(0)
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        STATE = "dirty"
        os.chdir("/")
    if what == "look":
        mask = os.umask(0)
        log(look=[os.environ.get("CB_DIRTY"), os.environ.get("TMPDIR"), os.getcwd(), mask, str(signal.getsignal(signal.SIGTERM)), str(signal.getsignal(signal.SIGINT)), STATE])
    return 0
''' + _HOOK_API_FAKE


def _cb_hook_text():
    return (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-commit").read_text(encoding="utf-8")


def _cb_swap(text, old, new):
    """換掉剛好出現一次的那段;沒換到就當場紅,不然「改壞了也沒事」會是假的。"""
    if text.count(old) != 1:
        raise AssertionError(f"要換的那段出現 {text.count(old)} 次:{old}")
    return text.replace(old, new)


def _cb_prog():
    """假的主程式:真的 _cli 與併跑那幾個函式的原文,加上照 CB_ACT 做事的假檢查。"""
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    parts = [_CB_HEAD]
    for name in (*_cb_re.findall(r"^def (_commit_checks_\w+)", src, _cb_re.M), "_cli"):
        at = src.index(f"\ndef {name}(") + 1
        parts.append(src[at:_cb_re.compile(r"\n(?=[^\s#)])").search(src, at).start()] + "\n")
    return "\n\n".join(parts) + '\n\nif __name__ == "__main__":\n    sys.exit(_cli())\n'


def _cb_guard():
    if sys.platform == "win32":
        raise _SrcOnly("Windows 沒有 fork,不併跑,這段沒驗到")


class _CbBox:
    """一個測試專案:有一篇筆記、一支程式檔等著提交,scripts/lumos 是假的主程式。hook 給字串就用那份掛鉤。"""

    def __init__(self, notes=("Systems/甲",), prog=None, hook=None, root=None):
        self.root = root or Path(tempfile.mkdtemp(prefix="gctl-commitbatch-"))
        self.box = Path(tempfile.mkdtemp(prefix="gctl-commitbatch-"))
        self.hook, self.log, self.root_env = self.box / "hook", self.box / "log", {}
        self.hook.write_text(hook or _cb_hook_text(), encoding="utf-8")
        _nh_git(self.root, "init", "-q")
        if prog != "real":
            _nh_file(self.root, "scripts/lumos", prog or _cb_prog())
            (self.root / "docs" / "kg-knowledge").mkdir(parents=True)
            for n in notes:
                _nh_file(self.root, f"docs/kg-knowledge/{n}.md", "x\n")
            _nh_file(self.root, "src/a.py")
            _nh_git(self.root, "add", "-A")

    def env(self, seq=False, act=None, **more):
        e = {k: v for k, v in _cb_os.environ.items() if not k.startswith(("LUMOS_", "CB_"))}
        e.update(LUMOS_PYTHON=sys.executable, CB_LOG=str(self.log), CB_ACT=_cb_json.dumps(act or {}))
        e.update({"LUMOS_COMMIT_SEQUENTIAL": "1"} if seq else {})
        e.update(more)
        return {k: v for k, v in e.items() if v is not None}

    def start(self, seq=False, act=None, merged=False, ignore=None, **more):
        self.log.unlink(missing_ok=True)

        def signals():      # 測試自己可能是在背景跑的,那時 SIGINT 一開始就被忽略
            for s in (_cb_signal.SIGINT, _cb_signal.SIGHUP, _cb_signal.SIGTERM):
                _cb_signal.signal(s, _cb_signal.SIG_IGN if s == ignore else _cb_signal.SIG_DFL)
        return _cb_sp.Popen(["bash", str(self.hook)], cwd=self.root, env=self.env(seq, act, **more), stdin=_cb_sp.DEVNULL, stdout=_cb_sp.PIPE,
                            stderr=_cb_sp.STDOUT if merged else _cb_sp.PIPE, start_new_session=True, preexec_fn=signals)

    def run(self, seq=False, act=None, merged=False, timeout=170, **more):
        """→ (離開碼, 標準輸出, 標準錯誤);merged 時兩種輸出都在第二格。"""
        p = self.start(seq, act, merged, **more)
        try:
            out, err = p.communicate(timeout=timeout)
        except _cb_sp.TimeoutExpired:
            _cb_os.killpg(p.pid, _cb_signal.SIGKILL)
            raise
        return p.returncode, out.decode("utf-8", "surrogateescape"), (err or b"").decode("utf-8", "surrogateescape")

    def logged(self, key):
        lines = self.log.read_text(encoding="utf-8").splitlines() if self.log.exists() else []
        return [d[key] for d in map(_cb_json.loads, lines) if key in d]

    def ran(self):
        """依序跑了哪幾道(參數整份)。"""
        return self.logged("args")

    def both(self, label, act=None, tidy=lambda text: text, mix=True, **more):
        """逐次與併跑各跑一次分開收、一次併成一條收,離開碼、輸出、跑到哪幾道都要相同 → 併跑分開收那次的結果。"""
        got = {}
        for seq in (True, False):
            rc, out, err = self.run(seq, act, **more)
            ran = self.ran()
            rc2, mixed, _ = self.run(seq, act, merged=True, **more) if mix else (rc, _CB_SEQ * seq, "")
            if seq:
                check(f"{label}:用了開關剛好講一句", err.count(_CB_SEQ) == 1 and mixed.count(_CB_SEQ) == 1, err[-600:])
                err, mixed = err.replace(_CB_SEQ, ""), mixed.replace(_CB_SEQ, "")
            else:
                check(f"{label}:真的是併跑", self.logged("load") in ([], [["commit-checks"]]) and not _CB_FELL.search(err), f"{self.logged('load')} {err[-600:]}")
            got[seq] = (rc, out, tidy(err), rc2, tidy(mixed), ran)
        check(f"{label}:離開碼、兩種輸出、先後、跑到哪幾道都跟逐次相同", got[True] == got[False], f"逐次 {got[True]}\n併跑 {got[False]}"[-3000:])
        return got[False]


def _cb_real():
    """真的主程式、一支有家的檔,已提交過一次。"""
    root = _nh_hook_repo()
    _nh_base(root)
    return _CbBox(prog="real", root=root)


def t_commit_batch_same_when_pass():
    """[S1] 全部通過(含刪除傳播有話要說)時,併跑跟逐次的離開碼、標準輸出、標準錯誤、合併後的先後逐字相同;終端機與不緩衝時也是。"""
    print("t_commit_batch_same_when_pass")
    _cb_guard()
    real = _cb_real()
    _nh_file(real.root, "src/a.py", "def refreshPaywayCredentials():\n    return 1\n")
    _nh_node(real.root, "A", about=["src/a.py"], body="實作在 `src/a.py`,refreshPaywayCredentials 撈一次憑證。")
    _nh_commit(real.root, "有函式")
    _nh_file(real.root, "src/a.py", "x = 2\n")
    _nh_node(real.root, "A", about=["src/a.py"], body="實作在 `src/a.py`,refreshPaywayCredentials 撈一次憑證。改一句。")
    _nh_git(real.root, "add", "-A")
    rc, out, err_, *_ = real.both("①真的主程式")
    check("①提交成立,而且刪除傳播真的有話說", rc == 0 and "refreshPaywayCredentials" in out, f"{rc} {out[-600:]} {err_[-900:]}")
    box = _CbBox()
    box.both("②假的主程式,走管道")
    box.both("③不緩衝", PYTHONUNBUFFERED="1")
    import pty
    seen = []
    for seq in (True, False):
        top, end = pty.openpty()
        p = _cb_sp.Popen(["bash", str(box.hook)], cwd=box.root, env=box.env(seq, {"lint": "rc:1"}), stdin=_cb_sp.DEVNULL, stdout=end, stderr=end, start_new_session=True)
        _cb_os.close(end)
        got = b""
        while True:
            try:
                piece = _cb_os.read(top, 65536)
            except OSError:     # Linux 上另一頭全關了是用錯誤講的
                break
            if not piece:
                break
            got += piece
        _cb_os.close(top)
        seen.append((p.wait(), got.decode("utf-8").replace("\r\n", "\n").replace(_CB_SEQ, "")))
    check("④假終端機裡也逐字相同", seen[0] == seen[1] and seen[0][0] == 1 and "第二行 lint" in seen[0][1], str(seen)[-2000:])


def t_commit_batch_launches_once():
    """[S2] 一次提交 0、1、3 篇筆記,主程式都只啟動一次;逐次是 5、6、8 次。"""
    print("t_commit_batch_launches_once")
    _cb_guard()
    for notes, want in (((), 5), (("Systems/甲",), 6), (("Systems/甲", "Systems/乙", "Issues/甲"), 8)):
        box = _CbBox(notes)
        # 沒有筆記的提交會被最後那道純 shell 的檢查擋下(改程式沒動筆記),兩條路一樣
        rcs = box.run()[0], len(box.logged("load")), box.run(seq=True)[0], len(box.logged("load"))
        check(f"{len(notes)} 篇筆記:併跑 1 次、逐次 {want} 次", rcs == (int(not notes), 1, int(not notes), want), str(rcs))


def t_commit_batch_same_when_blocked():
    """[S3] 日期加引號、格式、每支檔有家、筆記形狀各擋一次:離開碼與輸出跟逐次相同,後面的檢查一道都沒跑。"""
    print("t_commit_batch_same_when_blocked")
    _cb_guard()
    a = ("docs/kg-knowledge/Systems/A.md", "實作在")
    for label, edit, want in (
            ("日期加引號", lambda r: _nh_file(r, a[0], (r / a[0]).read_text(encoding="utf-8").replace("created: 2026-09-11", 'created: "2026-09-11"')), "日期欄位被加上了引號"),
            ("格式", lambda r: _nh_file(r, a[0], (r / a[0]).read_text(encoding="utf-8").replace("type: system", "type: 沒這種")), "擋下:這篇筆記的格式檢查沒過——" + a[0]),
            ("每支檔有家", lambda r: _nh_file(r, "src/c.py"), "c.py"),
            ("筆記形狀", lambda r: _nh_file(r, a[0], (r / a[0]).read_text(encoding="utf-8") + "\n新寫 `src/a.py:1`\n"), "程式行號引用")):
        real = _cb_real()
        edit(real.root)
        _nh_git(real.root, "add", "-A")
        rc, out, err, *_ = real.both(label, mix=False)
        check(f"{label}:真的擋了", rc == 1 and want in out + err, f"{rc} {(out + err)[-800:]}")
    box = _CbBox()
    _nh_file(box.root, "docs/kg-knowledge/Systems/甲.md", 'created: "2026-09-11"\n')
    _nh_git(box.root, "add", "-A")
    for name, act, last in (("日期加引號", {}, 2), ("格式", {"lint": "rc:1"}, 3), ("每支檔有家", {"home": "rc:1"}, 4), ("筆記形狀", {"note-shape": "rc:1"}, 5)):
        if last == 3:
            _nh_file(box.root, "docs/kg-knowledge/Systems/甲.md", "x\n")
            _nh_git(box.root, "add", "-A")
        rc, *_, ran = box.both(name + "(假的主程式)", act)
        check(f"{name}:擋下之後的檢查一道都沒跑", rc == 1 and [x[0] for x in ran] == list(_CB_FIVE[:last]), str(ran))


def t_commit_batch_same_when_many_block():
    """[S4] 好幾道同時要擋:只印逐次會印的那一道;兩篇格式都錯時兩篇都印。"""
    print("t_commit_batch_same_when_many_block")
    _cb_guard()
    real = _cb_real()
    for n in "AB":
        p = f"docs/kg-knowledge/Systems/{n}.md"
        _nh_file(real.root, p, (real.root / p).read_text(encoding="utf-8").replace("type: system", "type: 沒這種") + "\n新寫 `src/a.py:1`\n")
    _nh_file(real.root, "src/c.py")
    _nh_git(real.root, "add", "-A")
    rc, out, err, *_ = real.both("兩篇格式錯、有沒家的檔、有行號引用", mix=False)
    check("兩篇都印,後兩道沒開口", rc == 1 and err.count("格式檢查沒過——") == 2 and "c.py" not in out + err and "程式行號引用" not in out + err, (out + err)[-1500:])


def t_commit_batch_same_when_check_crashes():
    """[S5] 某一道丟例外、用別的離開碼結束、被訊號結束:離開碼與後續跟逐次相同;被訊號結束時講是哪一道(SIGINT 不多印,跟 bash 一樣)。"""
    print("t_commit_batch_same_when_check_crashes")
    _cb_guard()
    box = _CbBox()
    ours, bashs = _cb_re.compile(r"^這一道檢查沒跑完:「(.+)」被訊號 (\d+) 結束\n", _cb_re.M), _cb_re.compile(r"^.*line \d+: +\d+ Killed.*\n", _cb_re.M)
    for name in _CB_FIVE:
        for how in ("raise:RuntimeError", "raise:WriteBlocked", "exit:7", "kill:9", "kill:2"):
            stops = _CB_KIND[name] == "lint" or (_CB_KIND[name] == "gate" and how == "raise:RuntimeError")
            rc, out, err, *_, ran = box.both(f"{name} {how}", {name: how}, tidy=lambda s: bashs.sub("", ours.sub("", s)))
            check(f"{name} {how}:{'擋' if stops else '往下走'}", rc == int(stops) and ran[-1][0] == (name if stops else "note-shape"), f"{rc} {ran}")
        _, _, err = box.run(act={name: "kill:9"})
        check(f"{name} 被強制結束:{'照舊不講' if name == 'lint' else '講是哪一道'}", [m[1] for m in ours.findall(err)] == ([] if name == "lint" else ["9"]), err[-600:])
        _, _, err = box.run(act={name: "kill:2"})
        check(f"{name} 被 SIGINT 結束:不多印", not ours.search(err), err[-600:])
    rc, _, err, *_ = box.both("home kill:13", {"home": "kill:13"})
    check("被 SIGPIPE 結束:也不多印", rc == 0 and not ours.search(err), err[-600:])


def t_commit_batch_same_when_deadline():
    """[S6] 刪除傳播提醒超過自己的期限:跟逐次一樣印降級的提醒、後面照跑。那一句有兩種寫法(看 git 來不來得及回),收任一種。"""
    print("t_commit_batch_same_when_deadline")
    _cb_guard()
    real = _cb_real()
    _nh_file(real.root, "src/a.py", "y = 2\n")
    _nh_git(real.root, "add", "-A")
    got = [real.run(seq, LUMOS_DELGUARD_DEADLINE="0") for seq in (True, False)]
    # 這次沒動筆記,最後由純 shell 那道擋下,證明前面都放行了
    check("兩條路都印降級的提醒、走到最後一道", all(rc == 1 and "降級" in out and "知識筆記一個字都沒動" in err for rc, out, err in got), str(got)[-2500:])
    check("併跑沒有退回逐次", not _CB_FELL.search(got[1][2]), got[1][2][-600:])


def t_commit_batch_interrupt_stops():
    """[S7] 檢查跑到一半或還在讀清單時收到中斷:掛鉤以同一個訊號結束、後面不跑、不留程序;訊號原本被忽略時照樣跑完。"""
    print("t_commit_batch_interrupt_stops")
    _cb_guard()
    slow = _cb_swap(_cb_prog(), 'with open(5, "rb") as f:', 'time.sleep(30)\n    with open(5, "rb") as f:')
    INT, TERM, HUP = _cb_signal.SIGINT, _cb_signal.SIGTERM, _cb_signal.SIGHUP
    for label, sig, ignore, prog, naps in (("Ctrl-C", INT, None, None, 30), ("SIGTERM", TERM, None, None, 30), ("讀清單時 Ctrl-C", INT, None, slow, 30),
                                           ("SIGHUP 被忽略", HUP, HUP, None, 3), ("SIGINT 被忽略", INT, INT, None, 3)):
        box = _CbBox(prog=prog)
        p = box.start(act={"home": f"sleep:{naps}"}, merged=True, ignore=ignore)
        until = _cb_time.monotonic() + 60
        while _cb_time.monotonic() < until and not (box.logged("load") if prog else "home" in [x[0] for x in box.ran()]):
            _cb_time.sleep(0.05)
        _cb_time.sleep(0.5)
        _cb_os.killpg(p.pid, sig)
        t0 = _cb_time.monotonic()
        out = p.communicate(timeout=60)[0].decode()
        took, ran = _cb_time.monotonic() - t0, [x[0] for x in box.ran()]
        if ignore:
            check(f"{label}:全部跑完、放行", p.returncode == 0 and ran == list(_CB_FIVE), f"{p.returncode} {ran} {out[-600:]}")
            continue
        check(f"{label}:掛鉤被同一個訊號結束", p.returncode == -sig, f"{p.returncode} {out[-600:]}")
        # wall-ok 逾時 正常1 壞了30:假檢查睡 30 秒,沒被訊號停住就會等到它睡醒
        check(f"{label}:後面的檢查沒跑、沒改走逐次", ran == ([] if prog else list(_CB_FIVE[:4])) and not _CB_FELL.search(out) and took < 20, f"{ran} {took} {out[-600:]}")
        check(f"{label}:不多印併跑自己的錯誤堆疊", "_commit_checks_fork" not in out, out[-900:])
        left = "?"
        for _ in range(40):
            left = _cb_sp.run(["pgrep", "-g", str(p.pid)], capture_output=True, text=True).stdout.split()
            if not left:
                break
            _cb_time.sleep(0.1)
        check(f"{label}:沒有留下程序", not left, str(left))


def t_commit_batch_no_carry_over():
    """[S8] 前一道改了環境變數、目前目錄、暫存位置、檔案權限遮罩、訊號處理方式、模組裡的變數,下一道看不到;看到的跟逐次相同。"""
    print("t_commit_batch_no_carry_over")
    _cb_guard()
    box, seen = _CbBox(), []
    for seq in (True, False):
        check("提交成立", box.run(seq, {"cochange": "dirty", "note-shape": "look"})[0] == 0)
        seen += box.logged("look")
    check("最後一道看到的跟逐次相同,而且是乾淨的", len(seen) == 2 and seen[0] == seen[1] and seen[1][0] is None and seen[1][-1] == "clean", str(seen))
    # 「子程序結束」的訊號被忽略時,系統會自己收走子程序:母程序等不到;檢查再叫別的程式,失敗也會讀成成功
    head = "def main():\n    global STATE"
    box = _CbBox(prog=_cb_swap(_cb_prog(), head, "signal.signal(signal.SIGCHLD, signal.SIG_IGN)\n" + head))
    rc, *_ = box.both("子程序結束的訊號原本被忽略", {"note-shape": "call:7"}, mix=False, timeout=60)
    check("子程序結束的訊號原本被忽略:照樣放行,檢查叫別的程式失敗時讀得到失敗", rc == 0 and box.logged("call") == [7], str(box.logged("call")))


def t_commit_batch_own_failure_blocks():
    """[S9] 寫了「開始」之後併跑自己出錯(開不了子程序、子程序準備失敗、母程序被強制結束、離開碼跟回條對不上):一律擋下、講是檢查程式自己沒跑完,
    並印出一道不少的跑法;照著跑就能提交。"""
    print("t_commit_batch_own_failure_blocks")
    _cb_guard()
    prog = _cb_prog()
    start, end, ready = 'os.write(3, b"start\\n")', 'os.write(3, b"block\\n" if blocked else b"pass\\n")', "signal.signal(signal.SIGINT, was)"
    bad = [("開不了子程序", _cb_swap(prog, "pid = os.fork()", "pid = _boom()"), {}, "漏改夥伴檔"),
           ("母程序被強制結束", _cb_swap(prog, start, start + "; os.kill(os.getpid(), 9)"), {}, None),
           ("離開碼 0 但沒寫結論", _cb_swap(prog, end, "pass"), {}, None),
           ("離開碼 0 但結論是擋下", _cb_swap(prog, end, 'os.write(3, b"block\\n")'), {}, None)]
    setup = _cb_swap(prog, ready, f'_boom() if args[0] == os.environ.get("CB_BAD") else {ready}')
    bad += [(f"{n} 的子程序準備失敗", setup, {"CB_BAD": n}, w) for n, w in zip(_CB_FIVE, ("漏改夥伴檔", "刪除傳播", "docs/kg-knowledge/Systems/甲.md", "每支檔有家", "筆記形狀"))]
    for label, text, env, named in bad:
        box = _CbBox(prog=text)
        rc, out, err = box.run(**env)
        check(f"{label}:擋下、講是自己沒跑完、印跑法", rc == 1 and err.count(_CB_OWN) == 1 and "LUMOS_COMMIT_SEQUENTIAL=1 git commit" in err and not _CB_FELL.search(err), f"{rc} {err[-900:]}")
        if named:
            check(f"{label}:講是哪一道與原因", f"「{named}」" in err and "故意的" in err, err[-900:])
        rc, _, err = box.run(seq=True, **env)
        check(f"{label}:照印的跑法再跑一次就過", rc == 0 and [x[0] for x in box.ran()] == list(_CB_FIVE), f"{rc} {err[-600:]}")


def t_commit_batch_background_child_no_hang():
    """[S10] 檢查留下一個還在跑、沒握著掛鉤輸出的背景程序:掛鉤照常結束,用管道收輸出的程式也讀得到結尾。"""
    print("t_commit_batch_background_child_no_hang")
    _cb_guard()
    box = _CbBox()
    t0 = _cb_time.monotonic()
    rc, _, err = box.run(act={"cochange": "background:50"}, timeout=60)
    took = _cb_time.monotonic() - t0
    for pid in box.logged("pid"):
        _cb_os.kill(pid, _cb_signal.SIGKILL)
    # wall-ok 逾時 正常3 壞了50:背景程序睡 50 秒,描述子被它握住的話會一直等到它結束
    check("沒等背景程序", rc == 0 and took < 25 and len(box.logged("pid")) == 1 and not _CB_FELL.search(err), f"{rc} {took} {err[-600:]}")


def t_commit_batch_fallback_sequential():
    """[S11] 不能併跑時走逐次、離開碼相同:Windows、LUMOS_PYTHON 不能用時一字不差;試過沒啟動的只多一句;清單不完整不會被當成沒有那道檢查。"""
    print("t_commit_batch_fallback_sequential")
    _cb_guard()
    prog, hook, act = _cb_prog(), _cb_hook_text(), {"note-shape": "rc:1"}

    def once(label, box, said, want_rc, **env):
        rc, out, err = box.run(act=act, **env)
        ran = box.ran()
        if not said:
            check(f"{label}:沒有試併跑", box.logged("load")[:1] == [["python-path"]], str(box.logged("load")))
        rc2, out2, err2 = box.run(seq=True, act=act, **env)
        check(f"{label}:{'多一句' if said else '不多話'}", len(_CB_FELL.findall(err)) == said, err[-600:])
        check(f"{label}:其餘跟逐次相同、離開碼 {want_rc}", (rc, out, _CB_FELL.sub("", err), ran) == (rc2, out2, err2.replace(_CB_SEQ, ""), box.ran()) and rc == want_rc,
              f"{rc} {err[-800:]}\n逐次 {rc2} {err2[-800:]}")
        return ran

    once("Windows", _CbBox(), 0, 1, OSTYPE="msys")
    once("LUMOS_PYTHON 不存在", _CbBox(), 0, 1, LUMOS_PYTHON="/nonexistent/python3.14")
    once("主程式沒有這個指令", _CbBox(prog=_cb_swap(prog, '["commit-checks"]', '["別的"]')), 1, 1)
    check("主程式有語法錯:沒跑任何一道", once("主程式有語法錯", _CbBox(prog=prog + "def (\n"), 1, 1) == [])
    box = _CbBox()
    old = box.box / "python3"
    old.write_text(f'#!/bin/sh\n[ "$1" = -c ] && exec "{sys.executable}" "$@"\necho "版本太舊" >&2\nexit 2\n', encoding="utf-8")
    old.chmod(0o755)
    check("只有舊版 Python:沒跑任何一道", once("只有舊版 Python", box, 1, 1, LUMOS_PYTHON=str(old)) == [])
    cut = _cb_swap(hook, "printf 'end\\0'", ":")
    check("清單少了結尾:最後一道有跑到", once("清單少了結尾", _CbBox(hook=cut), 1, 1)[-1][0] == "note-shape")
    check("清單是空的:最後一道有跑到", once("清單是空的", _CbBox(hook=_cb_swap(hook, "5< <(_lumos_checks_list)", "5</dev/null")), 1, 1)[-1][0] == "note-shape")
    head = "def main():\n    global STATE"
    once("已經有別的執行緒", _CbBox(prog=_cb_swap(prog, head, "import threading\nif sys.argv[1:2] == ['commit-checks']: threading.Thread(target=time.sleep, args=(3,), daemon=True).start()\n" + head)), 1, 1)
    once("這個系統不能開子程序", _CbBox(prog=_cb_swap(prog, head, "del os.fork\n" + head)), 1, 1)
    rc, _, err = box.run(act=act)
    check("對照:條件都好時併跑", rc == 1 and box.logged("load") == [["commit-checks"]], err[-600:])
    # 主程式開頭發現版本太舊時會換 3.14 把自己重跑一次(execv);清單與回條要接得過去
    again = _cb_swap(prog, "log(load=sys.argv[1:2])\n", "if os.environ.get('CB_AGAIN') != '1':\n    os.environ['CB_AGAIN'] = '1'\n    os.execv(sys.executable, [sys.executable, *sys.argv])\nlog(load=sys.argv[1:2])\n")
    check("換 Python 重跑自己之後照樣併跑", _CbBox(prog=again).both("換 Python 重跑自己", act, mix=False)[0] == 1)


def t_commit_batch_note_list():
    """[S12] 幾千篇筆記,檔名、專案路徑有特別的字,同名筆記、兩個圖譜資料夾:併跑查到的篇目與印出的路徑跟逐次相同。"""
    print("t_commit_batch_note_list")
    _cb_guard()
    odd = ["Systems/有 空白", "Systems/甲", "Issues/甲", "Systems/a\u2028b", "Systems/back\\slash", 'Systems/quo"te', "Systems/-n", "Systems/$(x) `y` *"]
    box = _CbBox(odd, root=Path(tempfile.mkdtemp(prefix="gctl-commit batch 有空白-")))
    _nh_file(box.root, "docs/zz-knowledge/Systems/別的圖譜.md", "x\n")
    try:
        with open(_cb_os.fsencode(str(box.root / "docs" / "kg-knowledge" / "Systems")) + b"/\xff.md", "wb") as f:
            f.write(b"x\n")
    except OSError:
        pass        # macOS 不收不是 UTF-8 的檔名
    _nh_git(box.root, "add", "-A")
    rc, _, err, *_, ran = box.both("特別的檔名", {"lint": "rc:1"})
    names = [x[1] for x in ran if x[0] == "lint"]
    check("特別的檔名都查到,帶雙引號與反斜線的照舊不查", rc == 1 and {"Systems/有 空白", "Systems/甲", "Issues/甲", "Systems/a\u2028b", "Systems/-n"} <= set(names)
          and not any('"' in n or "\\" in n or "別的圖譜" in n for n in names), str(names))
    check("同名的兩篇印得出是哪一篇", all(f"格式檢查沒過——docs/kg-knowledge/{n}/甲.md\n" in err for n in ("Systems", "Issues")), err[-1500:])
    want = [f"Systems/筆記{i:04d}" for i in range(3000)]
    many = _CbBox(want)
    rc, _, err = many.run()
    check("3000 篇一篇不差", rc == 0 and [x[1] for x in many.ran() if x[0] == "lint"] == want and many.logged("load") == [["commit-checks"]], f"{rc} {len(many.ran())} {err[-600:]}")


def _cb_table_problems(hook):
    """掛鉤的檢查表有沒有走樣:每道檢查只能寫在表裡,上線點字樣要連著出現在不是註解的行。回問題清單。"""
    m = _load_lumos_inproc()
    code = [ln for ln in hook.splitlines() if not ln.lstrip().startswith("#")]
    bad = [f"表外直接叫主程式:{ln.strip()}" for ln in code if (hit := _cb_re.search(r'scripts/lumos"\s+(\S+)', ln)) and hit[1] not in ("python-path", "commit-checks", '"$@"', "&&", "]", "]];")]
    bad += [f"{mark} 出現 {n} 次" for mark in (m._NODEHOME_GOLIVE_MARK, m._NOTE_SHAPE_GOLIVE_MARK) if (n := sum(mark in ln for ln in code)) != 1]
    return bad + [f"--slots 沒緊接著:{ln.strip()}" for ln in code if "--slots" in ln and m._SLOTS_GOLIVE_MARK not in ln]


def t_commit_batch_single_check_list():
    """[S14] 檢查表只有一份:加一道、改參數、改種類,兩條路一起變;在表外直接呼叫、上線點字樣斷開、格子旗標沒緊接,守衛要抓到。"""
    print("t_commit_batch_single_check_list")
    _cb_guard()
    hook = _cb_hook_text()
    home, shape = '"$1" gate "每支檔有家" home check --staged --repo "$REPO_ROOT"', '"$1" gate "筆記形狀" note-shape --staged --repo "$REPO_ROOT"'
    check("現在的表沒走樣", _cb_table_problems(hook) == [], str(_cb_table_problems(hook)))
    n = len(_CbBox().both("沒改")[-1])
    check("加一道:兩條路都多一道", len(_CbBox(hook=_cb_swap(hook, home, home + '\n  "$1" gate "多一道" home 多的')).both("加一道")[-1]) == n + 1)
    check("加旗標:兩條路都帶到", _CbBox(hook=_cb_swap(hook, home, home + " --多的")).both("加旗標")[-1][-2][-1] == "--多的")
    act = {"home": "rc:1"}
    check("改種類之前會擋", _CbBox().both("改種類之前", act)[0] == 1)
    rc, *_, ran = _CbBox(hook=_cb_swap(hook, home, home.replace("gate", "remind"))).both("改成只提醒", act)
    check("改成只提醒:都不擋、跑到最後一道", rc == 0 and ran[-1][0] == "note-shape", f"{rc} {ran}")
    only = _CbBox(hook=_cb_swap(_cb_swap(hook, home, ":"), shape, ":"))
    check("格式檢查排在表的最後面:照擋、總說明照印", only.both("只剩格式檢查", {"lint": "rc:1"})[0] == 1)
    typo = _CbBox(hook=_cb_swap(hook, home, home.replace("gate", "gat")))
    rc, _, err = typo.run()
    check("種類打錯字:擋下,不會安靜略過那道檢查", rc == 1 and "不認得的種類「gat」" in err and "每支檔有家" in err, f"{rc} {err[-600:]}")
    for label, broken in (("表外直接呼叫一道", hook + '\n"$CC_PY" "$REPO_ROOT/scripts/lumos" home check\n'),
                          ("字樣逐個加引號", _cb_swap(hook, shape, shape.replace("note-shape --staged", '"note-shape" "--staged"'))),
                          ("格子旗標加在行尾", _cb_swap(hook, shape, shape + " --slots"))):
        check(f"守衛抓得到:{label}", len(_cb_table_problems(broken)) == 1, str(_cb_table_problems(broken)))


def t_commit_batch_without_lumos_calls_nothing():
    """沒有 scripts/lumos 的 repo(還沒裝主程式):一道都不叫,而且講檢查沒跑。只提醒的檢查標準錯誤會丟掉,看輸出看不出有沒有叫,所以用會記參數的 python 看。"""
    print("t_commit_batch_without_lumos_calls_nothing")
    _cb_guard()
    box = _CbBox()
    spy, calls = box.box / "python3", box.box / "calls"
    spy.write_text(f'#!/bin/sh\necho "$@" >> "{calls}"\nexec "{sys.executable}" "$@"\n', encoding="utf-8")
    spy.chmod(0o755)
    box.run(LUMOS_PYTHON=str(spy))
    check("前置:有主程式時,記參數的 python 看得到它被叫", "scripts/lumos" in calls.read_text(encoding="utf-8"), calls.read_text(encoding="utf-8"))
    calls.unlink()
    (box.root / "scripts" / "lumos").unlink()
    _, out, err = box.run(LUMOS_PYTHON=str(spy))
    called = calls.read_text(encoding="utf-8") if calls.exists() else ""
    check("沒有主程式:不去叫它,而且講檢查沒跑", "scripts/lumos" not in called and "漏改夥伴檔" in err, called + out + err)


def t_commit_batch_large_lint_output():
    """[S15] 格式檢查印超過 3 MB:內容跟逐次相同,不會卡住;夾空位元組、前後空行的也一樣。"""
    print("t_commit_batch_large_lint_output")
    _cb_guard()
    box = _CbBox()
    rc, _, err, *_ = box.both("3 MB", {"lint": "big:1048576"}, timeout=60)
    check("真的印了 3 MB", rc == 1 and len(err.encode()) > 3 * 1024 * 1024, f"{rc} {len(err)}")
    box.both("空位元組與空行", {"lint": "blank"}, tidy=lambda s: _cb_re.sub(r"^.*ignored null byte.*\n", "", s, flags=_cb_re.M))


def t_commit_batch_kinds_same():
    """[S16] 五道檢查各以 0、1、2、3 結束:併跑與逐次做出一樣的擋或不擋。只提醒的不擋;格式檢查非 0 都擋;另外兩道只有 1 擋。"""
    print("t_commit_batch_kinds_same")
    _cb_guard()
    box = _CbBox()
    for name in _CB_FIVE:
        for n in range(4):
            stops = {"remind": False, "lint": n != 0, "gate": n == 1}[_CB_KIND[name]]
            rc, *_, ran = box.both(f"{name} 回 {n}", {name: f"rc:{n}"})
            check(f"{name} 回 {n}:{'擋' if stops else '不擋'}", rc == int(stops) and ran[-1][0] == (name if stops else "note-shape"), f"{rc} {ran}")


def t_commit_batch_sequential_exit():
    """[S17] 設了 LUMOS_COMMIT_SEQUENTIAL:每一道都跑、參數跟併跑相同、只多一句;併跑壞掉時靠它,沒問題的過、有問題的照擋。"""
    print("t_commit_batch_sequential_exit")
    _cb_guard()
    prog = _cb_prog()
    broken = _cb_swap(prog, "pid = os.fork()", "pid = _boom()")
    for label, text in (("好的", prog), ("併跑壞掉的", broken)):
        box = _CbBox(prog=text)
        _nh_file(box.root, "scripts/lumos", prog)
        box.run()
        want = box.ran()
        _nh_file(box.root, "scripts/lumos", text)
        rc, _, err = box.run(seq=True)
        check(f"{label}:沒問題的提交成立、五道都跑、剛好講一句", rc == 0 and box.ran() == want and [x[0] for x in want] == list(_CB_FIVE) and err.count(_CB_SEQ) == 1, f"{rc} {box.ran()} {err[-600:]}")
        rc, _, err = box.run(seq=True, act={"lint": "rc:1"})
        check(f"{label}:格式錯照擋", rc == 1 and "格式檢查沒過——" in err, f"{rc} {err[-600:]}")
    # 開關要是少跑一道,上面那條比參數的要抓得到
    box.hook.write_text(_cb_swap(_cb_hook_text(), "_lumos_checks_remind _lumos_check_run", ":"), encoding="utf-8")
    box.run(seq=True)
    check("對照:開關少跑時看得出來", box.ran() and box.ran() != want, str(box.ran()))
