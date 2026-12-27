# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_run_lock:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
"""三支排程腳本的整跑鎖(Projects/排程鎖換核心檔案鎖_計劃)。

跑的都是真腳本,一個字不改;只在它叫的外部指令(mkdir、mv、python3 …)前後插等待或換回報值。
判的是「持鎖的時間有沒有重疊」,不是「幾份印了開始」:前一份放鎖後別人才拿到是正常換人
([[Issues/每日治理接管測試把先後接手算成雙開]])。"""

_RL_SCRIPTS = {"daily": "daily-governance.sh", "auto": "autonomous-loop.sh", "watchdog": "wrapper-watchdog.sh"}
_RL_NAMES = {k: v[:-3] for k, v in _RL_SCRIPTS.items()}
_RL_LEGACY = {"daily": ".daily-governance.lock", "auto": ".autonomous-loop.lock", "watchdog": ".wrapper-watchdog.lock"}
_RL_FLOCK = "fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)"
_RL_TAKE = "python3 *run-lock-take*"          # 上鎖那一次 python 呼叫(舊腳本沒有,樣式對不到就不停)

# 外部指令的替身:先看要不要停,再照轉真的指令。RL_PAUSES 每行一個「before|樣式」或「after|樣式」,每個樣式只停一次。
_RL_STUB = r'''#!/bin/sh
S='@SYNC@'; R='@REAL@'; r="${RL_ROLE:-x}"
park() { : > "$S/${r}_at_$1"; k=0; while [ ! -e "$S/${r}_go_$1" ] && [ $k -lt 3000 ]; do sleep 0.02; k=$((k+1)); done; }
i=0; hit=''; when=''
if [ -n "${RL_PAUSES:-}" ]; then
  while IFS= read -r l; do
    i=$((i+1)); p="${l#*|}"
    [ -e "$S/${r}_at_$i" ] && continue
    case "@NAME@ $*" in $p) hit=$i; when="${l%%|*}"; break ;; esac
  done <<PAUSES
$RL_PAUSES
PAUSES
fi
[ "$when" = before ] && park "$hit"
@BODY@
if [ "$when" = after ]; then "$R" "$@"; rc=$?; park "$hit"; exit $rc; fi
exec "$R" "$@"
'''
_RL_BODY = {
    # 上鎖那次 python 前面可以接一段程式(延遲寫名字、讓寫檔失敗),上鎖程式本身照跑
    "python3": 'case "$*" in *run-lock-take*) if [ -n "${RL_PY_PRE:-}" ]; then a="$3"; shift 3; exec "$R" -I -c "$RL_PY_PRE\n$a" "$@"; fi ;; esac',
    # 「程序編號=已執行時間」:只換這個程序的已執行時間,別的照問系統;值是 none 就當問不到
    "ps": 'case "$*" in *etime=*) case " $* " in *" ${RL_ETIME%%=*} "*) v="${RL_ETIME#*=}"; [ "$v" = none ] && exit 1; echo "  $v"; exit 0 ;; esac ;; esac',
    "mktemp": 'case "$*" in *auto-loop-*) "$S/hold"; exec "$R" -d "$S/scratch.XXXXXX" ;; esac',
}
# 持鎖期間待的那一步:記進場、等放行(或等固定秒數)、記離場
_RL_HOLD = r'''#!@PY@
import os, time
S, r, h = '@SYNC@', os.environ.get('RL_ROLE', 'x'), os.environ.get('RL_HOLD', '0')
def log(k):
    with open(S + '/events', 'a') as f:
        f.write('%s %r %s\n' % (k, time.time(), r))
log('enter')
open(S + '/%s_in' % r, 'w').close()
end = time.time() + (60 if h == 'go' else float(h))
while time.time() < end and not (h == 'go' and os.path.exists(S + '/%s_out' % r)):
    time.sleep(0.02)
log('leave')
'''


class _RunLockScene:
    """一份假的工作目錄加假的家目錄。kind=要測哪一支;unlocked=把上鎖那一行拿掉(對照組);real_auto=每日治理叫真的自主迴圈。"""

    def __init__(self, kind, unlocked=False, real_auto=False, dirname="repo"):
        import shutil as _sh
        _need_src("governance/daily-governance.sh", "governance/autonomous-loop.sh", "governance/wrapper-watchdog.sh")
        self.kind, self.procs = kind, []
        self.umask = os.umask(0o022)      # 現場裡建的資料夾固定權限:預設權限放寬的機器(002)上,鎖不收別人也寫得進的資料夾
        self.src = Path(GRAPHCTL).resolve().parent.parent / "governance"
        self.top = Path(tempfile.mkdtemp(prefix="gctl-runlock-"))
        self.repo, self.home, self.sync = self.top / dirname, self.top / "home", self.top / "sync"
        self.g, self.bin = self.repo / "governance", self.home / ".local" / "bin"
        for d in (self.g, self.repo / "scripts", self.bin, self.sync):
            d.mkdir(parents=True)
        real = {n: _sh.which(n) for n in ("mkdir", "mv", "ps", "mktemp")}
        real["python3"] = sys.executable
        for n, r in real.items():
            self.put(self.bin / n, _RL_STUB.replace("@BODY@", _RL_BODY.get(n, ":")).replace("@SYNC@", str(self.sync))
                     .replace("@REAL@", r).replace("@NAME@", n))
        self.put(self.sync / "hold", _RL_HOLD.replace("@PY@", sys.executable).replace("@SYNC@", str(self.sync)))
        # 桌面通知的替身:記下訊息;看門狗拿到鎖之後第一件看得到的事就是發通知,所以持鎖那一步也放這裡
        self.put(self.bin / "osascript", '#!/bin/sh\nfor m; do :; done\nprintf "%%s\\n" "$m" >> "%s/notes"\n'
                 '[ -n "${RL_HOLD:-}" ] && "%s/hold"\nexit 0\n' % (self.sync, self.sync))
        self.put(self.bin / "open", "#!/bin/sh\nexit 1\n")
        self.put(self.repo / "scripts" / "lumos", "import sys\nsys.exit(0)\n")
        for n in ("ai-governance-research.sh", "autonomous-loop.sh", "lint-watch-check.sh"):
            self.put(self.g / n, "#!/bin/sh\nexit 0\n")
        self.put(self.g / "ai-governance-research.sh", '#!/bin/sh\n[ -z "${RL_HOLD:-}" ] || "%s/hold"\nexit 0\n' % self.sync)
        for n in {_RL_SCRIPTS[kind]} | ({"autonomous-loop.sh"} if real_auto else set()):
            self.put(self.g / n, (self.src / n).read_text(encoding="utf-8"))
        self.lib = self.g / "run-lock.sh"
        if (self.src / "run-lock.sh").is_file():
            t = (self.src / "run-lock.sh").read_text(encoding="utf-8")
            check("★前置★ 上鎖那一行在共用程式裡剛好一處(對照組才拿得掉)", t.count(_RL_FLOCK) == 1, t.count(_RL_FLOCK))
            self.put(self.lib, t.replace(_RL_FLOCK, "pass") if unlocked else t)
        self.legacy = self.g / _RL_LEGACY[kind]

    @staticmethod
    def put(p, text):
        p.write_text(text, encoding="utf-8")
        p.chmod(0o755)

    def lock(self, kind=None):
        """照計劃的檔名規則自己算一次,不叫被測程式算。"""
        st = os.stat(self.g)
        return self.home / _RL_STATE / ("%s-%d-%d.lock" % (_RL_NAMES[kind or self.kind], st.st_dev, st.st_ino))

    def old_lock(self, kind=None):
        """2026-12-28 以前的版本放鎖檔的位置。"""
        return self.home / _RL_OLD_STATE / self.lock(kind).name

    def health(self):
        import json as _j
        p = self.g / ".daily-governance-health.json"
        return _j.loads(p.read_text(encoding="utf-8")) if p.is_file() else None

    def name_lock(self, text, kind=None, at=None):
        p = at or self.lock(kind)
        for d in reversed(p.relative_to(self.home).parents[:-1]):
            (self.home / d).mkdir(mode=0o700, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        p.chmod(0o600)
        return p

    def env(self, role, hold=None, pauses=(), **extra):
        e = _watchdog_quiet_env(self.top)            # 不彈真的桌面通知
        for k in [k for k in e if k.startswith("RL_") or k == "CLAUDE_CODE_OAUTH_TOKEN"]:
            e.pop(k)
        e.update(HOME=str(self.home), PATH="%s:%s" % (self.bin, e["PATH"]), RL_ROLE=role, RL_PAUSES="\n".join(pauses))
        if hold is not None:
            e["RL_HOLD"] = str(hold)
        e.update({k: v for k, v in extra.items() if v is not None})
        for k in [k for k, v in extra.items() if v is None]:
            e.pop(k, None)
        return e

    def start(self, role, path=None, shell=None, args=None, cwd=None, **kw):
        """照腳本第一行指定的 bash 跑(macOS 是內建的 3.2,跟排程一樣);shell 有給就換那個 bash。自成一組程序,才殺得乾淨。"""
        import subprocess as _sp
        p = Path(path) if path else self.g / _RL_SCRIPTS[self.kind]
        if args is None:
            args = ["--dry-run", "1"] if p.name == "autonomous-loop.sh" else []
        out = open(self.sync / ("%s.out" % role), "w+", encoding="utf-8")
        proc = _sp.Popen(([shell] if shell else []) + [str(p)] + args, stdout=out, stderr=_sp.STDOUT, cwd=cwd,
                         env=self.env(role, **kw), start_new_session=True)
        proc.role = role
        self.procs.append(proc)
        return proc

    def out(self, proc, timeout=90):
        proc.wait(timeout=timeout)
        return (self.sync / ("%s.out" % proc.role)).read_text(encoding="utf-8", errors="replace")

    def run(self, role, **kw):
        p = self.start(role, **kw)
        return self.out(p), p.returncode

    def wait(self, proc, timeout=60):
        """等到它停在某一站、進場或結束 → ('at', 第幾站) / ('in', 0) / ('exit', 離開碼)。"""
        end = time.time() + timeout
        while time.time() < end:
            for f in sorted(self.sync.glob("%s_at_*" % proc.role)):
                n = f.name.rsplit("_", 1)[1]
                if not (self.sync / ("%s_go_%s" % (proc.role, n))).exists():
                    return "at", n
            if (self.sync / ("%s_in" % proc.role)).exists():
                return "in", 0
            if proc.poll() is not None:
                return "exit", proc.returncode
            time.sleep(0.01)
        raise AssertionError("%s 等了 %d 秒沒動靜:%s" % (proc.role, timeout, (self.sync / ("%s.out" % proc.role)).read_text(encoding="utf-8")[-400:]))

    def go(self, proc, n):
        (self.sync / ("%s_go_%s" % (proc.role, n))).touch()

    def leave(self, *procs):
        for p in procs:
            (self.sync / ("%s_out" % p.role)).touch()

    def kill(self, proc, group=True):
        import signal as _sg
        (os.killpg if group else os.kill)(proc.pid, _sg.SIGKILL)
        proc.wait(timeout=20)

    def age(self, secs=7200):
        """把鎖留在地上的所有東西改舊(舊版的鎖目錄、新版的鎖檔都改)。"""
        t = time.time() - secs
        for p in [*self.g.glob(".*lock*"), self.lock()]:
            if p.exists():
                os.utime(p, (t, t))

    def events(self):
        f = self.sync / "events"
        return [(float(t), k, r) for k, t, r in (ln.split() for ln in (f.read_text().splitlines() if f.exists() else []))]

    def got(self):
        return sum(1 for _t, k, _r in self.events() if k == "enter")

    def notes(self):
        f = self.sync / "notes"
        return f.read_text(encoding="utf-8").splitlines() if f.exists() else []

    def close(self):
        import shutil as _sh, signal as _sg
        for p in self.procs:
            try:
                os.killpg(p.pid, _sg.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
            try:
                p.wait(timeout=20)
            except Exception:
                pass
        _sh.rmtree(self.top, ignore_errors=True)
        os.umask(self.umask)

    def __enter__(self):
        return self

    def __exit__(self, *_a):
        self.close()


def _rl_overlaps(events):
    """持鎖時間線 → 同時持鎖幾次:前一份還沒 leave 就又有一份 enter 算一次;同一時刻先算 leave。"""
    held = bad = 0
    for _t, k, *_r in sorted(events, key=lambda e: (e[0], e[1] == "enter")):
        if k == "enter":
            bad += 1 if held else 0
            held += 1
        else:
            held = max(0, held - 1)
    return bad


def _rl_hogs():
    """把 CPU 佔住,讓同時起跑的幾份步調錯開:機器閒的時候太整齊,壞掉的鎖也很少撞上。最多 20 支。"""
    import subprocess as _sp
    return [_sp.Popen([sys.executable, "-c", "while True: pass"], stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)
            for _ in range(min(20, 2 * (os.cpu_count() or 2)))]


def _rl_hogs_stop(hogs):
    for h in hogs:
        h.kill()
        h.wait(timeout=20)


def _rl_shells():
    """路徑上的 bash,加上系統內建的 /bin/bash(macOS 是 3.2,排程用的就是它)。"""
    import shutil as _sh
    seen = {}
    for b in (_sh.which("bash"), "/bin/bash"):
        if b and Path(b).exists():
            seen.setdefault(os.path.realpath(b), b)
    return list(seen.values())


def _rl_lib(sc, body, role="lib", **kw):
    """載入共用上鎖程式後跑一小段 → (輸出, 離開碼)。"""
    p = sc.top / ("lib-%s.sh" % role)
    sc.put(p, '#!/bin/bash\nset -uo pipefail\n. "%s"\n%s\n' % (sc.lib, body))
    return sc.run(role, path=p, args=[], **kw)


def _rl_broken_takeover(sc):
    """[S1]甲路:一份死在持鎖中、另一份死在取鎖途中,留下的東西過期,再起兩份,乙停在動手之前、甲先走。回 (拿到幾份, 重疊幾次)。"""
    dead = sc.start("dead", hold="go")
    check("★前置★ 先有一份真的拿到鎖(%s)" % sc.kind, sc.wait(dead)[0] == "in", "")
    sc.kill(dead)
    sc.age()
    half = sc.start("half", hold="go", pauses=["after|mkdir *.lock.steal", "before|mv *.lock *.lock.dead.*", "before|" + _RL_TAKE])
    check("★前置★ 第二份停在取鎖途中(%s)" % sc.kind, sc.wait(half)[0] == "at", "")
    sc.kill(half)
    sc.age()
    (sc.sync / "events").unlink()
    grab = "before|mv *.lock *.lock.dead.*"
    b = sc.start("b", hold="go", pauses=["before|mv *.lock.steal *", grab, "before|" + _RL_TAKE])
    st, n = sc.wait(b)
    check("★前置★ 乙停在動手之前(%s)" % sc.kind, st == "at", st)
    a = sc.start("a", hold="go", pauses=[grab])
    sa, na = sc.wait(a)
    sc.go(b, n)
    st, n = sc.wait(b)
    if sa == "at":
        sc.go(a, na)
        sc.wait(a)
    if st == "at":
        sc.go(b, n)
        sc.wait(b)
    sc.leave(a, b)
    outs = sc.out(a) + sc.out(b)
    return sc.got(), _rl_overlaps(sc.events()), outs


def t_run_lock_no_overlap_after_broken_takeover():
    """[S1] 上一份死在取鎖途中、留下的東西已過期,兩份同時起跑:三支腳本都不准同時持鎖,而且至少一份拿到。
    拿掉上鎖那一行,同一套步驟要量到重疊(證明量得到)。"""
    for kind in _RL_SCRIPTS:
        with _RunLockScene(kind) as sc:
            got, over, outs = _rl_broken_takeover(sc)
            check("★%s:兩份不准同時持鎖★" % kind, over == 0, "拿到 %d 份、重疊 %d 次\n%s" % (got, over, outs[-600:]))
            check("%s:至少一份拿到鎖(不是大家都不跑)" % kind, got >= 1, outs[-600:])
        with _RunLockScene(kind, unlocked=True) as sc:
            got, over, outs = _rl_broken_takeover(sc)
            check("★%s:拿掉上鎖那一行,要量到重疊★" % kind, sc.lib.exists() and over >= 1, "拿到 %d 份、重疊 %d 次\n%s" % (got, over, outs[-600:]))


_RL_MIDNAME = """
import os, time
_t = os.ftruncate
def _f(*a):
    s, r = '@SYNC@', os.environ['RL_ROLE']
    open(s + '/%s_at_9' % r, 'w').close()
    end = time.time() + 60
    while not os.path.exists(s + '/%s_go_9' % r) and time.time() < end:
        time.sleep(0.02)
    return _t(*a)
os.ftruncate = _f
"""


def _rl_blank_holder(sc):
    """[S2]乙路:殘鎖沒有名字;乙停在動手之前,甲跑完,丙剛起步還沒寫名字,乙再繼續。回 (拿到幾份, 重疊幾次, 輸出)。"""
    dead = sc.start("dead", hold="go", pauses=["after|mkdir *.lock", "before|" + _RL_TAKE])
    check("★前置★ 先有一份停在寫名字之前(%s)" % sc.kind, sc.wait(dead)[0] == "at", "")
    sc.kill(dead)
    sc.age()
    b = sc.start("b", hold="go", pauses=["before|mkdir *.lock.steal", "before|" + _RL_TAKE])
    st, n = sc.wait(b)
    check("★前置★ 乙停在動手之前(%s)" % sc.kind, st == "at", st)
    a = sc.start("a", hold="0")
    oa = sc.out(a)
    c = sc.start("c", hold="go", pauses=["after|mkdir *.lock"], RL_PY_PRE=_RL_MIDNAME.replace("@SYNC@", str(sc.sync)))
    sc_st, cn = sc.wait(c)
    check("★前置★ 丙停在寫名字之前(%s)" % sc.kind, sc_st == "at", sc_st)
    sc.go(b, n)
    sc.wait(b)
    sc.go(c, cn)
    sc.wait(c)
    sc.leave(b, c)
    return sc.got(), _rl_overlaps(sc.events()), oa + sc.out(b) + sc.out(c)


def t_run_lock_no_overlap_after_blank_holder():
    """[S2] 上一份還沒寫下名字就死了:第一份跑完、第三份剛起步時第二份才繼續,不准同時持鎖。拿掉上鎖那一行要紅。"""
    for kind in ("daily", "auto"):
        with _RunLockScene(kind) as sc:
            got, over, outs = _rl_blank_holder(sc)
            check("★%s:兩份不准同時持鎖★" % kind, over == 0, "拿到 %d 份、重疊 %d 次\n%s" % (got, over, outs[-600:]))
            check("%s:第一份與第三份都拿到過鎖" % kind, got >= 2, "%d\n%s" % (got, outs[-600:]))
        with _RunLockScene(kind, unlocked=True) as sc:
            got, over, outs = _rl_blank_holder(sc)
            check("★%s:拿掉上鎖那一行,要量到重疊★" % kind, sc.lib.exists() and over >= 1, "拿到 %d 份、重疊 %d 次\n%s" % (got, over, outs[-600:]))


def t_run_lock_stress_and_unlocked_control():
    """[S3] 八份同時起跑、機器忙碌,20 輪:每輪都有人拿到、持鎖時間不重疊。拿掉上鎖那一行,3 輪裡要量到重疊。"""
    check("量法:區間重疊算一次", _rl_overlaps([(1.0, "enter"), (1.1, "enter"), (1.3, "leave"), (1.4, "leave")]) == 1, "")
    check("量法:前一份離場的同一刻下一份才進場,不算", _rl_overlaps([(1.0, "enter"), (1.3, "enter"), (1.3, "leave"), (1.6, "leave")]) == 0, "")
    check("量法:三份同時在裡面算兩次", _rl_overlaps([(1.0, "enter"), (1.1, "enter"), (1.2, "enter"), (1.5, "leave")]) == 2, "")
    hogs = _rl_hogs()
    try:
        for unlocked, rounds in ((False, 20), (True, 3)):
            doubled = empty = 0
            first = ""
            with _RunLockScene("daily", unlocked=unlocked) as sc:
                for n in range(rounds):
                    (sc.sync / "events").unlink(missing_ok=True)
                    procs = [sc.start("r%d_%d" % (n, i), hold="0.4") for i in range(8)]
                    outs = [sc.out(p) for p in procs]
                    empty += 0 if sc.got() else 1
                    if _rl_overlaps(sc.events()):
                        doubled += 1
                        first = first or str(sorted(sc.events()))
                has_lib = sc.lib.exists()
            if unlocked:
                check("★拿掉上鎖那一行,同一個量法要量到重疊★", has_lib and doubled >= 1, "%d/%d 輪;%s" % (doubled, rounds, outs[0][-300:]))
            else:
                check("★八份搶同一把鎖,任何一輪都不准同時持鎖★", doubled == 0, "%d/%d 輪;%s" % (doubled, rounds, first))
                check("每一輪都有人拿到鎖", empty == 0, "%d/%d 輪沒人拿到" % (empty, rounds))
                check("用的是共用上鎖程式", has_lib, "")
    finally:
        _rl_hogs_stop(hogs)


def t_run_lock_released_on_kill():
    """[S4] 持有者整組被強制結束:下一份 5 秒內就拿得到,不用等、不用人清。"""
    for kind in ("daily", "auto"):
        with _RunLockScene(kind) as sc:
            a = sc.start("a", hold="go")
            sc.wait(a)
            sc.kill(a)
            t = time.time()
            b = sc.start("b", hold="go")
            st = sc.wait(b)
            # wall-ok 逾時 正常1 壞了60:鎖沒跟著程序放掉的話,要等持鎖那一步自己滿 60 秒才結束
            check("★%s:死掉的那份不擋路,5 秒內下一份就進場★" % kind, st[0] == "in" and time.time() - t < 5, (st, time.time() - t))
            sc.leave(b)
            out = sc.out(b)
            check("%s:下一份正常跑完,而且沒有走接管那套" % kind, b.returncode == 0 and "接管" not in out, "rc=%s\n%s" % (b.returncode, out[-400:]))


def t_run_lock_yields_to_live_holder():
    """[S5] 持有者活著:後到的講出程序編號與開始時間、離開碼 0、什麼都不做;換名字啟動、鎖檔留著舊名字、
    開始時間差 30 秒都一樣;讓行的那份收尾不動別人的鎖。"""
    for kind in ("daily", "auto"):
        with _RunLockScene(kind) as sc:
            # 鎖檔先留一份比較長的舊名字:開檔要是附加或沒清乾淨,後到的會讀到上一任
            lk = sc.name_lock("99999999\n1000000000\n很長的舊內容很長的舊內容\n")
            other = sc.g / "renamed.sh"
            other.symlink_to(sc.g / _RL_SCRIPTS[kind])
            a = sc.start("a", hold="go", path=other, args=["--dry-run", "1"])
            sc.wait(a)
            rows = lk.read_text(encoding="utf-8").split("\n")
            check("%s:鎖檔只剩現任的兩行" % kind, len(rows) == 3 and rows[0] == str(a.pid) and rows[1].isdigit() and rows[2] == "", rows)
            out, rc = sc.run("b", hold="0")
            check("★%s:有人在跑就讓行,離開碼 0,什麼都沒做★" % kind, rc == 0 and sc.got() == 1, "rc=%s\n%s" % (rc, out[-400:]))
            when = time.strftime("%H:%M", time.localtime(int(rows[1]) if rows[1].isdigit() else 0))
            check("%s:講出是誰、幾點開始" % kind, "正在跑" in out and str(a.pid) in out and when in out, out[-400:])
            check("%s:讓行的那份收尾後,鎖檔還是持有者的名字" % kind, lk.read_text(encoding="utf-8").split("\n") == rows, "")
            lk.write_text("%d\n%d\n" % (a.pid, int(time.time()) - 30), encoding="utf-8")
            out, rc = sc.run("c", hold="0")
            check("%s:開始時間比啟動時間早 30 秒(校時、取整)仍算正常在跑,第三份照樣讓行" % kind,
                  rc == 0 and "正在跑" in out and sc.got() == 1, "rc=%s\n%s" % (rc, out[-400:]))
            sc.leave(a)
            sc.out(a)
    with _RunLockScene("daily") as sc:
        out, _rc = _rl_lib(sc, "for t in 00:08 01:09 1-02:03:04 09:08:09 abc '' 5; do _run_lock_etime \"$t\" || echo bad; done")
        check("已執行時間照十進位算(08、09 不會被當成八進位),看不懂的回失敗", out.split() == ["8", "69", "93784", "32889", "bad", "bad", "bad"], out)


def _rl_reuse(sc, a, text):
    sc.lock().write_text(text, encoding="utf-8")
    out, rc = sc.run("r%d" % len(sc.procs), hold="0")
    return out, rc


def t_run_lock_orphan_is_failure():
    """[S6] 持有者死了、它的子程序還握著鎖:離開碼 3、講清楚,不准安靜讓行;編號被別人用走也一樣。"""
    import subprocess as _sp
    for kind in ("daily", "auto"):
        with _RunLockScene(kind) as sc:
            a = sc.start("a", hold="go")
            sc.wait(a)
            sc.kill(a, group=False)
            out, rc = sc.run("b", hold="0")
            check("★%s:留下的程序還握著鎖 → 離開碼 3 而且不進場★" % kind, rc == 3 and sc.got() == 1, "rc=%s\n%s" % (rc, out[-600:]))
            check("%s:講出原本那份的編號、是留下的程序握著、怎麼查" % kind,
                  "留下的程序" in out and str(a.pid) in out and "lsof" in out and "★" in out, out[-600:])
            stranger = _sp.Popen([sys.executable, "-c", "import time;time.sleep(60)"])
            try:
                out, rc = _rl_reuse(sc, a, "%d\n%d\n" % (stranger.pid, int(time.time()) - 5000))
                check("★%s:編號被無關的程序用走了,不准當成正常在跑★" % kind, rc == 3 and "留下的程序" in out, "rc=%s\n%s" % (rc, out[-400:]))
            finally:
                stranger.kill()
                stranger.wait(timeout=20)
            sc.leave(a)
            end = time.time() + 10
            while time.time() < end and sum(1 for e in sc.events() if e[1] == "leave") < 1:
                time.sleep(0.05)
            out, rc = sc.run("z", hold="0")
            check("%s:留下的程序結束後,下一份自己就恢復,不用人清" % kind, rc == 0 and sc.got() == 2, "rc=%s\n%s" % (rc, out[-400:]))


def t_run_lock_unsure_is_failure():
    """[S6] 鎖被握著、但鎖檔寫的名字讀不懂或時間在未來:離開碼 3、說判不出,不准講成別的;列名單的指令卡住也不拖住整支。"""
    for kind in ("daily", "auto"):
        with _RunLockScene(kind) as sc:
            a = sc.start("a", hold="go")
            sc.wait(a)
            sc.kill(a, group=False)
            for bad in ("壞掉的內容", "", "12\n", "0\n0\n"):
                out, rc = _rl_reuse(sc, a, bad)
                check("%s:名字讀不懂(%r)也不當成正常" % (kind, bad), rc == 3 and sc.got() == 1, "rc=%s\n%s" % (rc, out[-400:]))
                check("★%s:判不出(%r)就說判不出,不准講成是留下的程序★" % (kind, bad), "判不出" in out and "留下的程序" not in out, out[-400:])
            me = "%d\n%d\n" % (os.getpid(), int(time.time()) + 3600)
            out, rc = _rl_reuse(sc, a, me)
            check("★%s:開始時間在一小時後 → 判不出,不准當成正常在跑★" % kind, rc == 3 and "判不出" in out and "留下的程序" not in out,
                  "rc=%s\n%s" % (rc, out[-400:]))
            if kind == "auto":       # 列名單在共用程式裡,跑一支就夠
                continue
            sc.put(sc.bin / "lsof", "#!/bin/sh\nexec sleep 300\n")
            t0 = time.time()
            out, rc = _rl_reuse(sc, a, "12\n")
            # wall-ok 逾時 正常13 壞了300:時限設 10 秒;沒停手就要等卡住的假指令睡滿 300 秒
            check("★%s:列名單的指令卡住時,原因照講、有時間上限★" % kind, rc == 3 and "判不出" in out and "列不出" in out and time.time() - t0 < 40,
                  "%.0f 秒 rc=%s\n%s" % (time.time() - t0, rc, out[-400:]))
            (sc.bin / "lsof").unlink()


def t_run_lock_ignores_modules_in_cwd():
    """[S3] 上鎖那段 python 不從目前目錄找模組:那裡剛好有同名檔時,鎖不准變成空操作。"""
    for kind in _RL_SCRIPTS:
        with _RunLockScene(kind) as sc:
            if kind == "watchdog":
                _rl_health(sc, 37)
            for d in {sc.g, sc.repo, sc.top}:
                (d / "fcntl.py").write_text("LOCK_EX = LOCK_NB = 0\ndef flock(*a):\n    pass\n", encoding="utf-8")
            a = sc.start("a", hold="go", cwd=sc.g)
            check("★前置★ 第一份拿到鎖(%s)" % kind, sc.wait(a)[0] == "in", "")
            out, rc = sc.run("b", hold="0", cwd=sc.g)
            check("★%s:目前目錄有同名模組,第二份照樣讓行★" % kind, rc == 0 and sc.got() == 1,
                  "rc=%s 拿到 %d 份\n%s" % (rc, sc.got(), out[-400:]))
            sc.leave(a)
            sc.out(a)


_RL_STATE = Path(".lumos-run-locks")
_RL_OLD_STATE = Path(".local/state/lumos/run-locks")


def _rl_as_dir(sc):
    sc.lock().mkdir(parents=True)


def _rl_dangling(sc):
    sc.name_lock("")
    sc.lock().unlink()
    sc.lock().symlink_to(sc.top / "elsewhere")


def _rl_link_dir(sc):
    (sc.top / "other").mkdir()
    (sc.home / _RL_STATE).symlink_to(sc.top / "other")


def _rl_linked_local(sc):
    """設定檔工具的常見擺法:整個 .local 是一條捷徑。"""
    (sc.home / ".local").rename(sc.home / "dotfiles")
    (sc.home / ".local").symlink_to(sc.home / "dotfiles")


def _rl_shared_local(sc):
    """預設權限 002 的機器:.local 同組可寫。"""
    (sc.home / ".local").chmod(0o775)


def _rl_writable(sc):
    (sc.home / _RL_STATE).mkdir(parents=True)
    (sc.home / _RL_STATE).chmod(0o775)


def _rl_is_file(sc):
    (sc.home / _RL_STATE).write_text("", encoding="utf-8")


def _rl_open_file(sc):
    sc.name_lock("").chmod(0o666)

_RL_BAD_PLACES = (("鎖檔位置是資料夾", _rl_as_dir), ("鎖檔位置是懸空捷徑", _rl_dangling), ("資料夾是捷徑", _rl_link_dir),
                  ("別人也寫得進資料夾", _rl_writable), ("資料夾的位置是檔案", _rl_is_file),
                  ("別人也寫得進鎖檔", _rl_open_file))


def t_run_lock_unusable_is_failure():
    """[S7] 鎖檔開不了、上不了、名字寫不進去:離開碼 3、講原因、不進場;捷徑指的地方不准被建出東西。"""
    for kind in ("daily", "auto"):
        for name, prep in _RL_BAD_PLACES:
            with _RunLockScene(kind) as sc:
                prep(sc)
                out, rc = sc.run("a", hold="0")
                check("★%s,%s → 離開碼 3、不進場、講原因★" % (kind, name), rc == 3 and sc.got() == 0 and "★" in out and str(_RL_STATE) in out,
                      "rc=%s\n%s" % (rc, out[-400:]))
                check("%s,%s:捷徑指的地方沒有被建出東西" % (kind, name),
                      not (sc.top / "elsewhere").exists() and not ((sc.top / "other").exists() and any((sc.top / "other").iterdir())), "")
        for home in (None, "", "relative/home"):
            with _RunLockScene(kind) as sc:
                out, rc = sc.run("a", hold="0", HOME=home)
                check("%s:家目錄變數是 %r → 離開碼 3 並說明" % (kind, home), rc == 3 and "HOME" in out and "★" in out, "rc=%s\n%s" % (rc, out[-400:]))
        with _RunLockScene(kind) as sc:
            broken = "import os\ndef _w(*a):\n    raise OSError(28, 'No space left')\nos.write = _w\n"
            out, rc = sc.run("a", hold="0", RL_PY_PRE=broken)
            check("★%s:鎖上了但名字寫不進去,不准報拿到★" % kind, rc == 3 and sc.got() == 0 and "★" in out, "rc=%s\n%s" % (rc, out[-400:]))
            old = os.umask(0)            # 使用者的預設權限很寬時,自己建的鎖檔不准寬到連自己都不認
            try:
                out, rc = sc.run("b", hold="0")
            finally:
                os.umask(old)
            check("%s:寫不進名字的那份有放掉鎖,下一份拿得到" % kind, rc == 0 and sc.got() == 1, "rc=%s\n%s" % (rc, out[-400:]))


def _rl_fix_line(out):
    """訊息裡縮排兩格、單獨一行的修法指令。"""
    import re as _re
    m = _re.search(r"^  ((?:mv|chmod|rm) .+)$", out, _re.M)
    return m[1] if m else ""


def t_run_lock_unusable_says_how_to_fix():
    """[S2] 照貼訊息裡那一行就修好,下一次照常跑;捷徑原本指到的東西還在。"""
    import subprocess as _sp
    for name, prep in (("資料夾是捷徑", _rl_link_dir), ("別人也寫得進資料夾", _rl_writable), ("資料夾的位置是檔案", _rl_is_file)):
        with _RunLockScene("auto") as sc:
            prep(sc)
            out, rc = sc.run("a", hold="0")
            fix = _rl_fix_line(out)
            check("★%s:有一行照貼的修法★" % name, rc == 3 and str(sc.home / _RL_STATE) in fix, out[-500:])
            r = _sp.run(["/bin/bash", "-c", fix or "false"], capture_output=True, text=True)
            out, rc = sc.run("b", hold="0")
            check("★%s:照貼之後就跑得起來★" % name, r.returncode == 0 and rc == 0 and sc.got() == 1, "%s\n%s" % (r.stderr, out[-400:]))
            check("%s:捷徑原本指到的資料夾沒被動" % name, name != "資料夾是捷徑" or (sc.top / "other").is_dir(), "")
    for name, prep in (("資料夾是捷徑", _rl_link_dir), ("資料夾的位置是檔案", _rl_is_file)):
        with _RunLockScene("auto") as sc:
            prep(sc)
            olds = [sc.home / (str(_RL_STATE) + ".old"), sc.home / (str(_RL_STATE) + ".old2")]
            olds[0].write_text("上次移開的", encoding="utf-8")
            olds[1].symlink_to(sc.top / "nowhere")
            out, _rc = sc.run("a", hold="0")
            r = _sp.run(["/bin/bash", "-c", _rl_fix_line(out) or "false"], capture_output=True, text=True)
            out, rc = sc.run("b", hold="0")
            check("★%s:以前移開過的東西還在,照貼不會蓋掉★" % name, r.returncode == 0 and rc == 0 and olds[0].read_text(encoding="utf-8") == "上次移開的"
                  and olds[1].is_symlink(), "rc=%s %s\n%s" % (rc, r.stderr, out[-400:]))
    for mode in (0, 0o200, 0o300, 0o500, 0o600, 0o077) if os.getuid() else ():      # root 不受權限限制,造不出這個現場
        with _RunLockScene("auto") as sc:
            (sc.home / _RL_STATE).mkdir()
            (sc.home / _RL_STATE).chmod(mode)
            out, rc = sc.run("a", hold="0")
            check("★資料夾權限 %03o:說自己讀寫不了,不賴給別人★" % mode, rc == 3 and "你自己" in out, out[-500:])
            r = _sp.run(["/bin/bash", "-c", _rl_fix_line(out) or "false"], capture_output=True, text=True)
            out, rc = sc.run("b", hold="0")
            check("★資料夾權限 %03o:照貼一次就跑得起來★" % mode, r.returncode == 0 and rc == 0 and sc.got() == 1, "%s\n%s" % (r.stderr, out[-400:]))


def t_run_lock_ignores_python_noise():
    """python 自己往錯誤輸出印字(包裝、站台套件):不准當成「判不出上一版」,真的有問題時也不混進原因裡。"""
    noise = "import sys\nsys.stderr.write('noisy shim\\n')\nsys.stderr.flush()\n"
    with _RunLockScene("daily") as sc:
        out, rc = sc.run("a", hold="0", RL_PY_PRE=noise)
        check("★沒有舊鎖檔,python 多印一行 → 照常跑、不多講★", rc == 0 and sc.got() == 1 and "判不出" not in out, "rc=%s\n%s" % (rc, out[-400:]))
    with _RunLockScene("auto") as sc:
        sc.name_lock("").chmod(0o666)
        out, rc = sc.run("a", hold="0", RL_PY_PRE=noise)
        check("★鎖檔有問題:原因還在、不夾雜那一行★", rc == 3 and "別人也寫得進去" in out and "noisy" not in out, "rc=%s\n%s" % (rc, out[-400:]))


def t_run_lock_survives_odd_local():
    """[S1] .local 是捷徑或同組可寫:三支照常跑,鎖照樣擋得住第二份;途中照指示修好權限也不會兩份同時跑。"""
    for kind in _RL_SCRIPTS:
        for name, prep in (("捷徑", _rl_linked_local), ("同組可寫", _rl_shared_local)):
            with _RunLockScene(kind) as sc:
                prep(sc)
                if kind == "watchdog":
                    _rl_health(sc, 37)
                a = sc.start("a", hold="go")
                check("★%s:.local 是%s,照常進場★" % (kind, name), sc.wait(a)[0] == "in", "")
                check("%s:.local 是%s,鎖檔在專用資料夾" % (kind, name), sc.lock().is_file() and not (sc.home / ".local/state").exists(), "")
                if name == "同組可寫":
                    (sc.home / ".local").chmod(0o755)
                out, rc = sc.run("b", hold="0")
                check("★%s:.local 是%s,第二份正常讓行★" % (kind, name), rc == 0 and "正在跑" in out and sc.got() == 1, "rc=%s\n%s" % (rc, out[-400:]))
                sc.leave(a)
                out = sc.out(a)
                check("%s:.local 是%s,第一份收尾正常" % (kind, name), a.returncode == 0 and "★" not in out, "rc=%s\n%s" % (a.returncode, out[-400:]))


def t_run_lock_handover_from_old_place():
    """[S3] 上一版的鎖在舊位置:還被握著(含 .local 是捷徑、同組可寫)就不進場、講是誰;放掉之後照常;
    讀不到或判不出就講出來並照常進場,照貼那一行之後就不再講;沒有舊檔、或舊檔沒人握著,一句都不多講。"""
    import fcntl as _f
    import subprocess as _sp

    def pasted(sc, out, name):
        r = _sp.run(["/bin/bash", "-c", _rl_fix_line(out) or "false"], capture_output=True, text=True)
        out, rc = sc.run("z", hold="0")
        check("★%s:照貼之後就不再講★" % name, r.returncode == 0 and rc == 0 and "判不出" not in out, "%s\n%s" % (r.stderr, out[-400:]))
    for kind in _RL_SCRIPTS:
        for name, prep in (("正常", None), ("捷徑", _rl_linked_local), ("同組可寫", _rl_shared_local)):
            with _RunLockScene(kind) as sc:
                p = sc.name_lock("%d\n%d\n" % (os.getpid(), time.time()), at=sc.old_lock())
                if prep:
                    prep(sc)
                with open(p, "r+") as f:
                    _f.flock(f, _f.LOCK_EX)
                    out, rc = sc.run("a", hold="0")
                    check("★%s:舊位置(%s)的鎖被握著 → 離開碼 3、不進場、講是誰★" % (kind, name),
                          rc == 3 and "舊位置" in out and str(os.getpid()) in out and (kind == "watchdog" or sc.got() == 0), "rc=%s\n%s" % (rc, out[-500:]))
                    check("%s:沒動舊鎖檔的內容(%s)" % (kind, name), p.read_text().startswith(str(os.getpid())), "")
                out, rc = sc.run("b", hold="0")
                check("★%s:舊鎖放掉後照常進場(%s)★" % (kind, name), rc == 0, "rc=%s\n%s" % (rc, out[-500:]))
                check("%s:別人寫得進的舊位置才多講一句判不出(%s)" % (kind, name), ("判不出" in out) == (name == "同組可寫"), out[-500:])
                if name == "同組可寫":
                    pasted(sc, out, "%s:舊位置別人寫得進" % kind)

    def unreadable(p):
        p.chmod(0)

    def pipe(p):
        p.unlink()
        os.mkfifo(p)

    def link(p):
        p.unlink()
        p.symlink_to(p.parent / "elsewhere")

    def folder(p):
        p.unlink()
        p.mkdir()
    for name, hurt in (("沒有讀的權限", unreadable), ("是管線", pipe), ("是捷徑", link), ("是資料夾", folder)):
        if name == "沒有讀的權限" and os.getuid() == 0:
            continue                       # root 讀得到任何檔,造不出這個現場
        with _RunLockScene("daily") as sc:
            p = sc.name_lock("1\n1\n", at=sc.old_lock())
            hurt(p)
            out, rc = sc.run("a", hold="0")
            check("★舊鎖檔%s → 講判不出並附路徑,照常進場★" % name, rc == 0 and sc.got() == 1 and "判不出" in out and str(p) in out, "rc=%s\n%s" % (rc, out[-500:]))
            check("舊鎖檔%s:沒有順著捷徑建出東西" % name, not (p.parent / "elsewhere").exists(), "")
            pasted(sc, out, "舊鎖檔" + name)
    with _RunLockScene("daily") as sc:
        out, rc = sc.run("a", hold="0")
        check("沒有舊鎖檔:不多講", rc == 0 and "判不出" not in out and "舊位置" not in out, out[-400:])


def t_daily_partial_run_is_not_a_full_run():
    """[S4][S5] 放鎖的資料夾用不了或上鎖程式載不進來:只跑健檢、離開碼 3、健康紀錄寫明只跑一部分;
    看門狗與健檢都不准把它算成當天跑完;原因可能還有別份在跑時不寫紀錄。"""
    import json as _j
    full = "2026-01-02T03:04:05Z"
    for name, prep in (("資料夾是捷徑", _rl_link_dir), ("別人也寫得進資料夾", _rl_writable), ("上鎖程式不見了", lambda sc: sc.lib.unlink())):
        with _RunLockScene("daily") as sc:
            sc.put(sc.repo / "scripts/lumos", "import sys\nopen(%r, 'a').write(' '.join(sys.argv[1:]) + '\\n')\n" % str(sc.sync / "lumos-calls"))
            for n in ("ai-governance-research.sh", "autonomous-loop.sh", "lint-watch-check.sh"):
                sc.put(sc.g / n, '#!/bin/sh\necho %s >> "%s/steps"\n' % (n, sc.sync))
            (sc.g / ".daily-governance-health.json").write_text(_j.dumps({"finished_at": full, "steps": {"governance": 0}, "total": 0}))
            prep(sc)
            for i in range(2):
                out, rc = sc.run("a%d" % i)
                h = sc.health()
                check("★%s(第 %d 次)→ 離開碼 3、不印完成★" % (name, i + 1), rc == 3 and "wrapper 完成" not in out, "rc=%s\n%s" % (rc, out[-500:]))
                check("★%s:健康紀錄寫明只跑一部分、原因、沒跑的步驟★" % name, h.get("mode") == "partial" and h["total"] == 1 and h["steps"] == {"doctor": 0, "lock": 3}
                      and h["skipped"] == ["governance", "autonomous", "lint_watch", "testmap"] and h["why"] and h["fix"], h)
                check("★%s:上次完整跑完的時間留著,連續兩次也不蓋掉★" % name, h["last_full"] == full and h["finished_at"] > full, h)
            calls = (sc.sync / "lumos-calls").read_text().splitlines()
            check("★%s:只叫健檢,其他步驟一個都沒跑★" % name, calls == ["doctor --ci"] * 2 and not (sc.sync / "steps").exists(), calls)
    with _RunLockScene("daily") as sc:
        sc.put(sc.repo / "scripts/lumos", "import sys\nsys.exit(5)\n")
        _rl_writable(sc)
        out, rc = sc.run("a")
        check("只跑健檢時健檢自己失敗也記得住", rc == 3 and sc.health()["steps"] == {"doctor": 5, "lock": 3} and sc.health()["last_full"] == "", sc.health())
        (sc.g / ".daily-governance-health.json").unlink()
        (sc.g / ".daily-governance-health.json").mkdir()
        out, rc = sc.run("b")
        check("健康紀錄寫不進去要講出來", rc == 3 and "寫不進去" in out, out[-500:])
    with _RunLockScene("daily") as sc:
        sc.legacy.mkdir()
        out, rc = sc.run("a")
        check("★可能還有別份在跑(舊鎖目錄)→ 不寫健康紀錄★", rc == 3 and sc.health() is None, sc.health())
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    partial = {"mode": "partial", "finished_at": now, "why": "放鎖檔的資料夾用不了(/x 是捷徑)", "fix": "mv '/x' '/x.old'", "last_full": full,
               "skipped": ["governance"], "steps": {"doctor": 0, "lock": 3}, "total": 1}
    with _RunLockScene("watchdog") as sc:
        _rl_health(sc, 1)
        hp = sc.g / ".daily-governance-health.json"
        hp.write_text(_j.dumps({"finished_at": now, "steps": {"governance": 1}, "total": 1}))
        _rl_watch(sc, "failed")
        hp.write_text(_j.dumps(partial))
        out, rc, st = _rl_watch(sc, "p")
        said = sc.notes()[-1]
        check("★看門狗:同一天已喊過步驟失敗,變成只跑一部分要再喊★", st.startswith("partial|") and len(sc.notes()) == 2, "%s %s" % (st, sc.notes()))
        check("★看門狗:講原因、修法、上次完整跑完★", all(w in said for w in ("只跑了健檢", "是捷徑", "mv '/x'", full)), said)
        _rl_watch(sc, "p2")
        check("看門狗:同一天同一件事不重複", len(sc.notes()) == 2, sc.notes())
        partial["why"] = "換了原因"
        hp.write_text(_j.dumps(partial))
        _rl_watch(sc, "p3")
        check("★看門狗:換了原因要再喊★", len(sc.notes()) == 3 and "換了原因" in sc.notes()[-1], sc.notes())
        hp.write_text(_j.dumps(dict(partial, why='有 "引號" 與 \\ 和\n換行')))
        _rl_watch(sc, "p4")
        rows = (sc.g / "logs/wrapper-watchdog.log").read_text(encoding="utf-8").splitlines()
        check("看門狗:原因帶引號、反斜線、換行,自己的紀錄仍是一行一筆讀得懂", all(_j.loads(x) for x in rows) and "引號" in rows[-1], rows[-1:])
        cmd = "mv '/tmp/a  b/o'\\''neil/x' '/tmp/a  b/o'\\''neil/x.old'"
        hp.write_text(_j.dumps(dict(partial, fix="把它移開:\n  " + cmd)))
        _rl_watch(sc, "path")
        row = (sc.g / "logs/wrapper-watchdog.log").read_text(encoding="utf-8").splitlines()[-1]
        check("★看門狗:修法指令一字不改(單引號、反斜線、連續空白),通知與紀錄都是★", cmd in sc.notes()[-1] and cmd in _j.loads(row)["note"], (sc.notes()[-1], row))
        hp.write_text(_j.dumps(dict(partial, steps={"doctor": 5, "lock": 3})))
        _rl_watch(sc, "doc")
        check("★看門狗:唯一跑了的健檢自己也失敗,要講★", "健檢自己也失敗" in sc.notes()[-1] and "健檢自己也失敗" not in said, sc.notes()[-1])
        old = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 40 * 3600))
        hp.write_text(_j.dumps(dict(partial, finished_at=old)))
        _o, _rc, st = _rl_watch(sc, "late")
        check("★看門狗:那次只跑健檢、之後又停了 → 講逾期,也講那次沒跑完、原因與真正的上次完整跑完★",
              st.startswith("stale|") and all(w in sc.notes()[-1] for w in ("36 小時", "只跑了健檢", "換了原因", full)), (st, sc.notes()[-1]))
        hp.write_text(_j.dumps(dict(partial, last_full="", total=0)))
        _o, _rc, st = _rl_watch(sc, "p5")
        check("★看門狗:只跑一部分但加總寫 0,不准當成沒事★", not st.startswith("ok|"), st)
        hp.write_text(_j.dumps({"finished_at": now, "steps": {"governance": 0}, "total": 0}))
        _o, _rc, st = _rl_watch(sc, "ok")
        check("完整跑完之後講一次恢復", st.startswith("ok|") and "恢復" in sc.notes()[-1], sc.notes()[-1])


def t_doctor_ledger_concurrent_writers():
    """[S6] 幾個程序同時走健檢的寫帳,另一個同時寫擋人事件:一筆不少、沒有壞行、沒有空行;帳尾本來缺換行也不黏行。
    對照組:把寫入換成分兩段寫,同一個量法要量得到壞行。另外驗它真的會等鎖:光靠同時寫,macOS 上不等鎖也量不出差別。"""
    import fcntl as _f
    import json as _j
    import subprocess as _sp
    code = (
        "import importlib.machinery as m, importlib.util as u, os, sys, time\n"
        "l = m.SourceFileLoader('lx', sys.argv[1]); s = u.spec_from_loader('lx', l); x = u.module_from_spec(s); l.exec_module(x)\n"
        "root, who, torn, sync = sys.argv[2], sys.argv[3], sys.argv[4] == '1', sys.argv[5]\n"
        "if torn:\n"
        "    def split(path, data, flags, mode=0o666, opener=None, heal=False):\n"
        "        for part in (data[:len(data) // 2], data[len(data) // 2:]):\n"
        "            with open(path, 'ab', 0) as f: f.write(part)\n"
        "            time.sleep(0.02)\n"
        "        return True, ''\n"
        "    x._ledger_write_once = split\n"
        "open(sync + '/ready' + who, 'w').close()\n"
        "end = time.time() + 150\n"
        "while not os.path.exists(sync + '/go'):\n"
        "    if time.time() > end: sys.exit(9)\n"
        "    time.sleep(0.005)\n"
        "for r in range(8):\n"
        "    if who == '3': assert x._gate_event(root, 'canary', 'blocked', '%s-%d-0' % (who, r), hard=True) is True\n"
        "    else: x._append_governance_log(__import__('pathlib').Path(root) / 'docs/k', [{'gate': 'check-3', 'kind': 'blocked', 'hard': True, 'nodes': ['筆記' * 20],"
        " 'note': '%s-%d-%d' % (who, r, i)} for i in range(300)])\n")
    for torn in (0, 1):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "r"
            (root / "docs/k").mkdir(parents=True)
            (root / "docs/k/a.md").write_text("x")
            for a in (["init", "-q", "-b", "t"], ["add", "."], ["-c", "user.name=x", "-c", "user.email=x@x", "commit", "-qm", "x"]):
                _sp.run(["git", "-C", str(root), *a], check=True, capture_output=True)
            led = root / "docs/.governance-log.jsonl"
            led.write_text('{"note": "前一筆沒寫換行"}')
            ps = [_sp.Popen([sys.executable, "-B", "-c", code, GRAPHCTL, str(root), str(w), str(torn), d], stderr=_sp.PIPE) for w in range(4)]
            try:
                end = time.time() + 120
                while sum((Path(d) / ("ready%d" % w)).exists() for w in range(4)) < 4 and time.time() < end:
                    time.sleep(0.02)
                if torn:
                    (Path(d) / "go").touch()
                else:
                    with open(led, "rb") as held:
                        _f.flock(held, _f.LOCK_EX)
                        size = led.stat().st_size
                        (Path(d) / "go").touch()
                        time.sleep(2)
                        check("★帳檔被別人鎖著時,四份都在等、一個字都沒寫★", led.stat().st_size == size and all(p.poll() is None for p in ps),
                              (size, led.stat().st_size, [p.poll() for p in ps]))
                errs = [p.communicate(timeout=120)[1][-300:] for p in ps]
            finally:
                for p in ps:
                    p.kill()
                    p.wait(timeout=20)
            lines = led.read_bytes().split(b"\n")
            seen, bad = set(), 0
            for ln in lines[:-1]:
                try:
                    seen.add(_j.loads(ln)["note"])
                except (ValueError, KeyError, TypeError):
                    bad += 1
            if torn:
                check("★對照組:分兩段寫時量得到壞行★", bad > 0, bad)
            else:
                check("★同時寫:一筆不少、沒有壞行也沒有空行★", all(p.returncode == 0 for p in ps) and bad == 0 and lines[-1] == b"" and len(seen) == 3 * 8 * 300 + 8 + 1,
                      (bad, len(seen), errs))


def t_run_lock_replaced_midrun_is_failure():
    """[S8] 執行中鎖檔被刪或被換:持有者收尾時講出可能有另一份同時跑、離開碼是失敗;每日治理記進健康檔、同一句只講一次。"""
    import json as _j
    for kind, want in (("daily", 1), ("auto", 3)):
        for how in ("刪掉", "換掉"):
            with _RunLockScene(kind) as sc:
                a = sc.start("a", hold="go")
                sc.wait(a)
                if sc.lock().exists():
                    sc.lock().unlink()
                if how == "換掉":
                    sc.name_lock("1\n1\n")
                sc.leave(a)
                out = sc.out(a)
                check("★%s:鎖檔被%s → 離開碼 %d,只講一次可能有另一份同時跑★" % (kind, how, want),
                      a.returncode == want and out.count("可能有另一份同時跑") == 1, "rc=%s\n%s" % (a.returncode, out[-600:]))
                if kind == "daily":
                    h = _j.loads((sc.g / ".daily-governance-health.json").read_text(encoding="utf-8"))
                    check("★健康檔記得住是鎖出事★", h["steps"].get("lock") == 1 and h["total"] == 1, h)
    with _RunLockScene("watchdog") as sc:
        _rl_health(sc, 37)
        a = sc.start("a", hold="go")
        sc.wait(a)
        if sc.lock().exists():
            sc.lock().unlink()
        sc.leave(a)
        out = sc.out(a)
        check("★看門狗:執行中鎖檔被刪 → 離開碼 3,而且發通知★", a.returncode == 3 and any("可能有另一份同時跑" in n for n in sc.notes()),
              "rc=%s %s\n%s" % (a.returncode, sc.notes(), out[-400:]))
    with _RunLockScene("auto") as sc:       # 治理資料夾整個被換掉(鎖檔還在原地):別人算到的已經是另一把
        a = sc.start("a", hold="go")
        sc.wait(a)
        sc.g.rename(sc.repo / "governance-old")
        sc.g.mkdir()
        sc.leave(a)
        out = sc.out(a)
        check("★治理資料夾被換掉 → 離開碼 3,講出可能有另一份同時跑★", a.returncode == 3 and out.count("可能有另一份同時跑") == 1,
              "rc=%s\n%s" % (a.returncode, out[-600:]))
    with _RunLockScene("daily") as sc:      # 開檔之後、上鎖之前檔被換掉:要改鎖現在路徑上那一個,不准抱著沒人看得到的舊檔
        a = sc.start("a", hold="go", pauses=["before|" + _RL_TAKE])
        st, n = sc.wait(a)
        if sc.lock().exists():
            sc.lock().unlink()
        sc.name_lock("")
        sc.go(a, n)
        check("★前置★ 換檔之後它還是拿到鎖", st == "at" and sc.wait(a)[0] == "in", st)
        out, rc = sc.run("b", hold="0")
        check("★開檔到上鎖之間檔被換掉:鎖到的是路徑上的新檔,後到的看得到★", rc == 0 and "正在跑" in out and sc.got() == 1, "rc=%s\n%s" % (rc, out[-400:]))
        sc.leave(a)
        sc.out(a)
        check("那一份收尾也對得上", a.returncode == 0, a.returncode)
    with _RunLockScene("daily") as sc:
        sc.run("a", hold="0")
        h = _j.loads((sc.g / ".daily-governance-health.json").read_text(encoding="utf-8"))
        check("對照:鎖沒出事時記 0、整支算成功", h["steps"].get("lock") == 0 and h["total"] == 0, h)


def t_run_lock_refused_keeps_caller_files():
    """自主迴圈的收尾器只刪自己開的暫存:不碰環境變數 SCRATCH、PROMPT_FILE 剛好指到的目錄與檔,自己那個暫存目錄要收掉。"""
    with _RunLockScene("auto") as sc:
        keep = Path(sc.legacy).parent / "使用者自己的目錄"
        keep.mkdir()
        (keep / "a.txt").write_text("x", encoding="utf-8")
        note = keep.parent / "使用者自己的檔.txt"
        note.write_text("x", encoding="utf-8")
        sc.legacy.mkdir()
        out, rc = sc.run("a", hold="0", SCRATCH=str(keep), PROMPT_FILE=str(note))
        check("前提:舊鎖目錄還在,自主迴圈拒跑(離開碼 3)", rc == 3 and sc.got() == 0, "rc=%s\n%s" % (rc, out[-500:]))
        check("★拒跑時沒刪 SCRATCH 指的目錄★", (keep / "a.txt").is_file(), out[-500:])
        check("★拒跑時沒刪 PROMPT_FILE 指的檔★", note.is_file(), out[-500:])
        sc.legacy.rmdir()
        out, rc = sc.run("b", hold="0", SCRATCH=str(keep), PROMPT_FILE=str(note))
        left = [p.name for p in sc.sync.glob("scratch.*")]
        check("★照常跑完時,自己開的暫存目錄有收掉★", rc == 0 and sc.got() == 1 and not left, "rc=%s 剩下 %s\n%s" % (rc, left, out[-500:]))
        check("照常跑完也沒動到使用者的目錄與檔", (keep / "a.txt").is_file() and note.is_file(), out[-500:])


def t_run_lock_legacy_dir_refuses():
    """[S9] 舊版留下的鎖目錄還在:不論裡面的程序死活都拒跑、離開碼 3、不動那個目錄;印的刪除指令貼回去指到同一個目錄。"""
    import re as _re, subprocess as _sp
    for kind in _RL_SCRIPTS:
        for who, word in (("99999999", "不在"), (str(os.getpid()), "還在"), (None, "讀不到")):
            with _RunLockScene(kind, dirname="有 空白'的 repo") as sc:
                sc.legacy.mkdir()
                if who:
                    (sc.legacy / "pid").write_text(who, encoding="utf-8")
                before = sorted(p.name for p in sc.legacy.iterdir())
                out, rc = sc.run("a", hold="0")
                check("★%s:舊鎖目錄(程序%s)還在 → 離開碼 3★" % (kind, word), rc == 3 and (kind == "watchdog" or sc.got() == 0), "rc=%s\n%s" % (rc, out[-500:]))
                check("%s:沒動那個目錄,也講了程序%s" % (kind, word), sc.legacy.is_dir() and sorted(p.name for p in sc.legacy.iterdir()) == before and word in out, out[-500:])
                m = _re.search(r"^\s*rm -rf (.+)$", out, _re.M)
                got = _sp.run(["/bin/bash", "-c", "printf %s " + m[1]], capture_output=True, text=True).stdout if m else ""
                check("★%s:刪除指令貼回去指到同一個目錄(路徑有空白、單引號、中文)★" % kind,
                      bool(got) and os.path.realpath(got) == os.path.realpath(sc.legacy), (m and m[1], got))


    with _RunLockScene("daily") as sc:      # 第一次看時不在、上鎖那一瞬間舊版剛好建出來
        a = sc.start("a", hold="0", pauses=["before|" + _RL_TAKE])
        st, n = sc.wait(a)
        sc.legacy.mkdir()
        sc.go(a, n)
        out = sc.out(a)
        check("★取鎖途中舊鎖目錄才冒出來,也要拒跑★", st == "at" and a.returncode == 3 and sc.got() == 0 and "舊版" in out, "rc=%s\n%s" % (a.returncode, out[-400:]))


# 舊版的取鎖與放鎖(2026-12-25 以前的 daily-governance.sh:建目錄、先寫啟動時刻再寫編號、收尾先搬走再刪)
_RL_OLD_VERSION = '''#!/bin/bash
L="@LEGACY@"
fin() { mv "$L" "$L.rel.$$" && rm -rf "$L.rel.$$"; }
trap fin EXIT
mkdir "$L" || exit 1
echo x > "$L/start.tmp" && mv -f "$L/start.tmp" "$L/start"
echo $$ > "$L/pid.tmp" && mv -f "$L/pid.tmp" "$L/pid"
"@HOLD@"
'''


def t_run_lock_handover_from_old_version():
    """[S10] 更新主目錄時舊版正在跑:新版不進場;舊版跑完自己清掉鎖目錄後,新版就拿得到。"""
    for kind in _RL_SCRIPTS:
        with _RunLockScene(kind) as sc:
            old = sc.g / "old-version.sh"
            sc.put(old, _RL_OLD_VERSION.replace("@LEGACY@", str(sc.legacy)).replace("@HOLD@", str(sc.sync / "hold")))
            o = sc.start("old", path=old, args=[], hold="go")
            sc.wait(o)
            out, rc = sc.run("new", hold="0")
            if kind != "watchdog":       # 看門狗自己的鎖出事也照樣判完,不算進場(S15)
                check("★%s:舊版在跑,新版不進場★" % kind, sc.got() == 1 and _rl_overlaps(sc.events()) == 0, out[-400:])
            check("%s:新版離開碼 3" % kind, rc == 3, "rc=%s\n%s" % (rc, out[-400:]))
            sc.leave(o)
            sc.out(o)
            check("★前置★ 舊版收尾清掉了鎖目錄(%s)" % kind, not sc.legacy.exists(), "")
            out, rc = sc.run("next", hold="0")
            check("★%s:舊版跑完後新版拿得到鎖★" % kind, rc == 0, "rc=%s\n%s" % (rc, out[-400:]))


def t_run_lock_nested_keeps_outer():
    """[S11] 每日治理叫了自主迴圈之後被強制結束、自主迴圈還在跑:另一份每日治理不准進場(內層的鎖不准把外層的關掉)。"""
    with _RunLockScene("daily", real_auto=True) as sc:
        # 第一步不停、第二步(真的自主迴圈)才停
        sc.put(sc.g / "ai-governance-research.sh", "#!/bin/sh\nexit 0\n")
        a = sc.start("a", hold="go")
        check("★前置★ 停在自主迴圈裡", sc.wait(a)[0] == "in", "")
        sc.kill(a, group=False)
        out, rc = sc.run("b", hold="0")
        check("★外層死了、內層還在跑 → 後到的每日治理離開碼 3、不進場★", rc == 3 and "留下的程序" in out and "開始(run" not in out, "rc=%s\n%s" % (rc, out[-500:]))
        sc.leave(a)


def t_run_lock_released_on_term():
    """[S12] 持鎖中收到結束訊號:沒有子程序留下時 5 秒內放鎖;子程序還在時鎖留到它結束。"""
    import signal as _sg
    for kind in ("daily", "auto"):
        for group in (True, False):
            with _RunLockScene(kind) as sc:
                a = sc.start("a", hold="go")
                sc.wait(a)
                (os.killpg if group else os.kill)(a.pid, _sg.SIGTERM)
                if group:
                    t = time.time()
                    a.wait(timeout=20)
                    b = sc.start("b", hold="0")
                    out = sc.out(b)
                    # wall-ok 逾時 正常1 壞了60:訊號沒讓它放鎖的話,要等持鎖那一步自己滿 60 秒才結束
                    check("★%s:收到結束訊號就放鎖,5 秒內下一份跑得起來★" % kind, b.returncode == 0 and sc.got() == 2 and time.time() - t < 5,
                          "rc=%s %.1fs\n%s" % (b.returncode, time.time() - t, out[-400:]))
                else:
                    end = time.time() + 5
                    while a.poll() is None and time.time() < end:     # 要收屍:死了沒人收的程序,系統還是回報它在
                        time.sleep(0.05)
                    out, rc = sc.run("b", hold="0")
                    check("★%s:主程序收到訊號、子程序還在做事 → 後到的不進場★" % kind, sc.got() == 1, "rc=%s\n%s" % (rc, out[-400:]))
                    if a.poll() is not None:     # 主程序已經走了,就要講成是留下的程序握著
                        check("%s:而且離開碼 3" % kind, rc == 3 and "留下的程序" in out, "rc=%s\n%s" % (rc, out[-400:]))
                    sc.leave(a)
                    a.wait(timeout=20)
                    time.sleep(0.5)
                    out, rc = sc.run("c", hold="0")
                    check("%s:子程序結束後,下一份拿得到" % kind, sc.got() == 2, "rc=%s\n%s" % (rc, out[-400:]))


def t_run_lock_waits_for_holder_name():
    """[S13] 剛拿到鎖、還沒寫下名字的那一瞬間,後到的要等它寫完再正常讓行,不准報成孤兒。"""
    for kind in ("daily", "auto"):
        with _RunLockScene(kind) as sc:
            slow = _RL_MIDNAME.replace("@SYNC@", str(sc.sync))
            a = sc.start("a", hold="go", RL_PY_PRE=slow)
            check("★前置★ 停在寫名字之前(%s)" % kind, sc.wait(a) == ("at", "9"), "")
            b = sc.start("b", hold="0")
            time.sleep(1)
            check("%s:名字還沒寫,後到的在等,沒有先下結論" % kind, b.poll() is None, "rc=%s" % b.poll())
            sc.go(a, "9")
            out = sc.out(b)
            check("★%s:等到名字後正常讓行,離開碼 0★" % kind, b.returncode == 0 and "正在跑" in out and "留下的程序" not in out, "rc=%s\n%s" % (b.returncode, out[-400:]))
            sc.leave(a)
            sc.out(a)


def _rl_health(sc, hours):
    t = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - hours * 3600))
    (sc.g / ".daily-governance-health.json").write_text('{"finished_at":"%s","steps":{"governance":0},"total":0}' % t, encoding="utf-8")
    sc.put(sc.bin / "sysctl", "#!/bin/sh\nexit 1\n")       # 「剛從睡眠醒來就不喊」要看真的機器狀態,關掉


def _rl_watch(sc, role, **kw):
    out, rc = sc.run(role, **kw)
    st = sc.g / ".wrapper-watchdog-state"
    return out, rc, st.read_text(encoding="utf-8") if st.is_file() else ""


def t_run_lock_watchdog_reads_holder():
    """[S14] 看門狗照新鎖檔判每日治理是不是正在跑:在跑不誤報、超過 36 小時講卡住、量不出來講判不出;
    鎖檔平常就留著上一次的名字,不准把它認成正在跑。"""
    import subprocess as _sp
    now = int(time.time())
    with _RunLockScene("watchdog") as sc:
        _rl_health(sc, 37)
        holder = sc.g / "daily-governance.sh"
        sc.put(holder, "#!/bin/bash\nsleep 120\n:\n")
        other = sc.top / "x-daily-governance-note"
        sc.put(other, "#!/bin/bash\nsleep 120\n:\n")
        live = _sp.Popen(["/bin/bash", str(holder)], start_new_session=True)
        live.role = "live"
        same = _sp.Popen(["/bin/bash", str(other)], start_new_session=True)
        same.role = "same"
        sc.procs += [live, same]
        cases = [
            ("開始於 1 小時前", live.pid, now - 3600, "60:00", "running|", None, "36 小時"),
            ("開始於 37 小時前", live.pid, now - 37 * 3600, "1-13:00:00", "hung|", "卡住", None),
            ("開始秒數看不懂", live.pid, "abc", "60:00", "lockage-unknown|", "判不出來", "沒跑完"),
            ("開始秒數是 0", live.pid, 0, "60:00", "lockage-unknown|", "判不出來", "沒跑完"),
            ("開始秒數在一小時後", live.pid, now + 3600, "60:00", "lockage-unknown|", "判不出來", "沒跑完"),
            ("問不到已執行時間", live.pid, now - 3600, "none", "lockage-unknown|", "判不出來", "沒跑完"),
            ("持有者已經不在", 99999999, now - 3600, "60:00", "stale|", "36 小時", None),
            ("編號被另一個指令裡也有每日治理字樣的程序用走", same.pid, now - 37 * 3600, None, "stale|", "36 小時", "卡住"),
        ]
        for i, (name, pid, start, etime, state, say, never) in enumerate(cases):
            (sc.g / ".wrapper-watchdog-state").unlink(missing_ok=True)
            sc.name_lock("%s\n%s\n" % (pid, start), "daily")
            out, rc, st = _rl_watch(sc, "w%d" % i, RL_ETIME="%s=%s" % (pid, etime) if etime else None)
            check("★%s → %s★" % (name, state), st.startswith(state) and rc == 0, "rc=%s 狀態=%s\n%s" % (rc, st, out[-400:]))
            check("%s:話講對了" % name, (say is None or say in out) and (never is None or never not in out), out[-400:])
        sc.lock("daily").unlink()
        for name, start, state in (("1 小時前", now - 3600, "running|"), ("37 小時前", now - 37 * 3600, "hung|")):
            (sc.g / ".wrapper-watchdog-state").unlink()
            sc.name_lock("%s\n%s\n" % (live.pid, start), at=sc.old_lock("daily"))
            out, rc, st = _rl_watch(sc, "old" + state[:-1], RL_ETIME="%s=%s" % (live.pid, "60:00" if state == "running|" else "1-13:00:00"))
            check("★更新前起跑的那份還握著舊位置的鎖(%s開始)→ %s★" % (name, state), st.startswith(state) and rc == 0, "rc=%s 狀態=%s\n%s" % (rc, st, out[-400:]))
        sc.old_lock("daily").unlink()
        (sc.g / ".wrapper-watchdog-state").unlink()
        (sc.g / _RL_LEGACY["daily"]).mkdir()
        out, _rc, st = _rl_watch(sc, "legacy")
        check("★逾期而且舊版每日治理的鎖目錄還在 → 補一句可能是舊版還在跑★", st.startswith("stale|") and "舊版" in out, out[-400:])


def t_run_lock_watchdog_own_lock():
    """[S15] 看門狗自己的鎖出事:發通知、照樣把每日治理判完、離開碼 3;同一天同原因只講一次、修好講一次恢復;
    正常被擋不出聲;被卡住超過 10 分鐘算出事;叫通知程式時不把鎖傳下去。"""
    with _RunLockScene("watchdog") as sc:
        _rl_health(sc, 1)
        sc.lock().mkdir(parents=True)
        for i in range(3):
            out, rc, st = _rl_watch(sc, "bad%d" % i)
            check("★鎖壞了(第 %d 次)→ 照樣判完每日治理、離開碼 3★" % (i + 1), rc == 3 and st.startswith("ok|"), "rc=%s 狀態=%s\n%s" % (rc, st, out[-400:]))
        lock_notes = [n for n in sc.notes() if "看門狗自己的鎖" in n]
        check("★同一天同一個原因只通知一次★", len(lock_notes) == 1 and len(sc.notes()) == 1, sc.notes())
        sc.lock().rmdir()
        for i in range(2):
            _o, rc, _st = _rl_watch(sc, "ok%d" % i)
            check("修好之後離開碼 0", rc == 0, rc)
        check("★修好後只講一次恢復★", len(sc.notes()) == 2 and "恢復" in sc.notes()[1], sc.notes())
    with _RunLockScene("watchdog") as sc:
        _rl_health(sc, 1)
        said = []
        for i, prep in enumerate((lambda: sc.lock().mkdir(parents=True),
                                  lambda: (sc.lock().rmdir(), sc.lock().parent.chmod(0o777)),
                                  lambda: (sc.lock().parent.chmod(0o700), sc.legacy.mkdir()))):
            prep()
            for j in range(2):
                _o, rc, _st = _rl_watch(sc, "why%d%d" % (i, j))
                check("鎖壞的第 %d 種原因、第 %d 次 → 離開碼 3" % (i + 1, j + 1), rc == 3, rc)
            said.append(len(sc.notes()))
        check("★同一天換了原因(含同一種類裡換原因)就再通知一次,同原因不重複★", said == [1, 2, 3], "%s %s" % (said, sc.notes()))
    with _RunLockScene("watchdog") as sc:
        _rl_health(sc, 37)
        for i, home in enumerate((None, "", "relative/home")):
            (sc.g / ".wrapper-watchdog-state").unlink(missing_ok=True)
            out, rc, st = _rl_watch(sc, "home%d" % i, HOME=home)
            check("★家目錄變數是 %r → 照樣寫下每日治理的判定、離開碼 3★" % (home,), rc == 3 and st.startswith("stale|") and "HOME" in out,
                  "rc=%s 狀態=%s\n%s" % (rc, st, out[-400:]))
    with _RunLockScene("watchdog") as sc:
        _rl_health(sc, 1)
        mark = sc.g / ".wrapper-watchdog-lock-state"
        mark.mkdir()
        out, rc, _st = _rl_watch(sc, "clean")
        check("★記鎖狀態的位置壞了、鎖沒壞:不准喊恢復★", rc == 0 and "恢復" not in out, "rc=%s\n%s" % (rc, out[-400:]))
        sc.lock().unlink()
        sc.lock().mkdir()
        out, rc, _st = _rl_watch(sc, "nowrite")
        check("★記不住「講過了」時要講出來,不准默默每小時重複★", rc == 3 and "寫不進去" in out and mark.name in out and not any(mark.iterdir()),
              "rc=%s\n%s" % (rc, out[-500:]))
    with _RunLockScene("watchdog") as sc:
        _rl_health(sc, 37)
        a = sc.start("a", hold="go")
        check("★前置★ 第一份看門狗停在發通知", sc.wait(a)[0] == "in", "")
        rows = sc.lock().read_text(encoding="utf-8").split("\n") if sc.lock().exists() else ["0"]
        check("★前置★ 鎖檔寫的是第一份", rows[0] == str(a.pid), rows)
        n = len(sc.notes())
        for mins, want_rc in ((9, 0), (11, 3)):
            sc.name_lock("%d\n%d\n" % (a.pid, int(time.time()) - mins * 60))
            (sc.g / ".wrapper-watchdog-state").unlink(missing_ok=True)
            out, rc, st = _rl_watch(sc, "m%d" % mins, RL_ETIME="%d=%02d:00" % (a.pid, mins))
            check("★另一份已跑 %d 分鐘 → 離開碼 %d★" % (mins, want_rc), rc == want_rc, "rc=%s\n%s" % (rc, out[-500:]))
            new = sc.notes()[n:]
            if mins == 9:
                check("★正常被擋:不發通知★", not new, new)
                check("正常被擋:每日治理留給正在跑的那份判", st == "", st)
            else:
                check("★被卡住超過 10 分鐘:通知講的是這件事,不是留下的程序★", any("10 分鐘" in x for x in new) and not any("留下的程序" in x for x in new), new)
                check("★被卡住超過 10 分鐘:照樣判完每日治理並喊逾期★", st.startswith("stale|") and any("36 小時" in x for x in new), "狀態=%s %s" % (st, new))
        # 通知程式會常駐,不能讓它握著鎖:第一份死掉、通知程式還在跑時,下一份要拿得到
        sc.kill(a, group=False)
        out, rc, _st = _rl_watch(sc, "after")
        check("★通知程式沒有握著看門狗的鎖★", rc == 0, "rc=%s\n%s" % (rc, out[-400:]))
        sc.leave(a)


def t_run_lock_same_dir_other_spelling():
    """[S17] 同一份工作目錄換個寫法啟動(上層捷徑、治理資料夾自己是捷徑、大小寫不同):算到同一把鎖,正常讓行。"""
    for kind in ("daily", "auto"):
        with _RunLockScene(kind) as sc:
            a = sc.start("a", hold="go")
            sc.wait(a)
            check("★前置★ %s:鎖檔名照治理資料夾的裝置編號與檔案編號算" % kind, sc.lock().is_file(), str(sc.lock()))
            (sc.top / "up").symlink_to(sc.repo)
            (sc.top / "gov").symlink_to(sc.g)
            ways = [("指到工作目錄的捷徑", sc.top / "up" / "governance"), ("直接指到治理資料夾的捷徑", sc.top / "gov")]
            shout = sc.top / "REPO" / "Governance"
            if shout.exists():          # 這顆磁碟不分大小寫(macOS 預設);分大小寫的磁碟上這是另一個資料夾,沒有這個情況
                ways.append(("大小寫不同", shout))
            for i, (name, d) in enumerate(ways):
                out, rc = sc.run("w%d" % i, path=d / _RL_SCRIPTS[kind], hold="0")
                check("★%s:%s → 正常讓行、什麼都不做★" % (kind, name), rc == 0 and "正在跑" in out and sc.got() == 1, "rc=%s\n%s" % (rc, out[-400:]))
            sc.leave(a)
            sc.out(a)


def t_run_lock_library_missing():
    """[S18] 共用上鎖程式不見、語法錯、少了函式:兩支治理腳本離開碼 3;看門狗照健康檔判完、講判不出是不是在跑、離開碼 3。
    macOS 內建的 bash 3.2 也要跑:它在「出錯就停」模式下載入失敗會直接以 0 結束。"""
    def gone(p, t):
        p.unlink(missing_ok=True)

    def syntax(p, t):
        p.write_text(t + "\nif then (\n", encoding="utf-8")

    def cut(p, t):
        p.write_text(t[:t.rindex("\nrun_lock_finish()")] if "\nrun_lock_finish()" in t else "", encoding="utf-8")

    for sh in _rl_shells():
        for name, hurt in (("不見了", gone), ("語法錯誤", syntax), ("少了函式", cut)):
            for kind in _RL_SCRIPTS:
                with _RunLockScene(kind) as sc:
                    hurt(sc.lib, sc.lib.read_text(encoding="utf-8") if sc.lib.exists() else "")
                    if kind == "watchdog":
                        _rl_health(sc, 37)
                    out, rc = sc.run("a", shell=sh, hold="0")
                    check("★%s(%s):共用程式%s → 離開碼 3、講出是哪支檔★" % (kind, sh, name), rc == 3 and "run-lock.sh" in out, "rc=%s\n%s" % (rc, out[-400:]))
                    if kind == "watchdog":
                        notes = " ".join(sc.notes())
                        check("★看門狗(%s,%s):照樣喊逾期,補一句判不出它是不是還在跑★" % (sh, name),
                              "36 小時" in notes and "也判不出它是不是還在跑" in notes, notes)
                    else:
                        check("%s(%s,%s):沒有進場" % (kind, sh, name), sc.got() == 0, "")
        with _RunLockScene("daily") as sc:
            sc.put(sc.g / "autonomous-loop.sh", "#!/bin/sh\nexit 7\n")
            out, rc = sc.run("a", shell=sh, hold="0")
            h = sc.g / ".daily-governance-health.json"
            check("★載入共用程式後,某一步失敗不擋後面的步驟(%s)★" % sh,
                  rc == 1 and sc.lib.exists() and h.exists() and '"autonomous":7' in h.read_text(encoding="utf-8") and "testmap 重建 rc=0" in out, "rc=%s\n%s" % (rc, out[-400:]))


def t_run_lock_trust_matches_lumos():
    """[S19] 同一批資料夾現場,上鎖程式跟主程式的信任檢查要判得一樣(兩份寫法,避免漂移)。"""
    import subprocess as _sp
    seg = list(_RL_STATE.parts)
    code = ("import importlib.machinery as m, importlib.util as u, os, sys\n"
            "l = m.SourceFileLoader('lumos_rl', sys.argv[1]); s = u.spec_from_loader('lumos_rl', l); x = u.module_from_spec(s); l.exec_module(x)\n"
            "for h in sys.argv[2:]:\n    os.environ['HOME'] = h\n    print(int(x._mkdir_trusted_under_home(*%r)))\n" % seg)
    with _RunLockScene("daily") as sc:
        homes = []
        for name, want in (("全新", 1), ("已經在", 1), ("放鎖的資料夾是捷徑", 0), ("別人寫得進", 0), ("同組寫得進", 0), ("不是資料夾", 0), ("家目錄自己是捷徑", 1)):
            pair = []
            for who in "ab":
                h = sc.top / ("h%d%s" % (len(homes), who))
                h.mkdir()
                d = h.joinpath(*seg)
                if name in ("已經在", "別人寫得進", "同組寫得進"):
                    d.mkdir(parents=True)
                    d.chmod({"別人寫得進": 0o707, "同組寫得進": 0o770}.get(name, 0o755))
                elif name == "放鎖的資料夾是捷徑":
                    (h / "real").mkdir()
                    d.symlink_to(h / "real")
                elif name == "不是資料夾":
                    d.write_text("", encoding="utf-8")
                elif name == "家目錄自己是捷徑":
                    (sc.top / ("lnk" + who)).symlink_to(h)
                    h = sc.top / ("lnk" + who)
                pair.append(h)
            homes.append((name, want, pair))
        r = _sp.run([sys.executable, "-c", code, GRAPHCTL] + [str(p[0]) for _n, _w, p in homes], capture_output=True, text=True, timeout=120)
        theirs = [int(x) for x in r.stdout.split()]
        check("★前置★ 主程式那支跑得起來", len(theirs) == len(homes), r.stderr[-300:])
        for i, (name, want, p) in enumerate(homes):
            out, rc = _rl_lib(sc, 'run_lock_take 9 probe "%s" "%s"; exit $?' % (sc.g, sc.top / "none"), role="t%d" % i, HOME=str(p[1]))
            check("★%s:兩邊判得一樣,而且是對的★" % name, (rc == 0) == bool(theirs[i]) == bool(want), "上鎖程式=%s 主程式=%s 應該=%s\n%s" % (rc, theirs[i], want, out[-300:]))


def t_run_lock_single_source():
    """[S16] 三支腳本都載入同一份上鎖程式、描述子編號互不相同、沒有自製鎖的殘留;收尾器只有一個、裝在取鎖之前。"""
    import re as _re
    _need_src("governance/daily-governance.sh", "governance/autonomous-loop.sh", "governance/wrapper-watchdog.sh")
    gov = Path(GRAPHCTL).resolve().parent.parent / "governance"
    loaders = set()
    for kind, fd in (("daily", 9), ("auto", 8), ("watchdog", 7)):
        t = (gov / _RL_SCRIPTS[kind]).read_text(encoding="utf-8")
        code = "\n".join(ln for ln in t.splitlines() if not ln.lstrip().startswith("#"))
        takes = _re.findall(r"^.*\brun_lock_take\b(?! run_lock).*$", code, _re.M)
        takes = [x for x in takes if _re.search(r"run_lock_take \d", x)]
        check("★%s:取鎖只叫一次,用描述子 %d★" % (kind, fd), len(takes) == 1 and "run_lock_take %d %s " % (fd, _RL_NAMES[kind]) in takes[0], takes)
        left = [w for w in (".steal", "lstart", ".dead.", ".rel.", 'mkdir "$LOCKDIR"', 'mkdir "$WLOCK"', "boot_id") if w in t]
        check("%s:沒有自製鎖的殘留" % kind, not left, left)
        traps = [ln.strip() for ln in code.splitlines() if ln.strip().startswith("trap ")]
        check("★%s:收尾器只有一個,裝在取鎖之前★" % kind, traps == ["trap finalize EXIT"] and takes and code.index("trap finalize EXIT") < code.index(takes[0]), traps)
        m = _re.search(r"^( *)load_run_lock\(\) \{.*?^\1\}$", t, _re.S | _re.M)
        loaders.add(_re.sub(r"^ +", "", m[0], flags=_re.M) if m else kind)
    check("★三支的載入寫法一字不差★", len(loaders) == 1, len(loaders))
    lib = "\n".join(ln for ln in (gov / "run-lock.sh").read_text(encoding="utf-8").splitlines() if not ln.lstrip().startswith("#"))
    runs = _re.findall(r"\bpython[\d.]* +[!-~].{0,12}", lib)      # 後面接的是參數才算呼叫;訊息裡接中文的不算
    check("★上鎖程式每一處 python 都帶隔離模式,不從目前目錄找模組★", len(runs) == 3 and all(x.startswith("python3 -I -c") for x in runs), runs)
    ig = (gov / ".gitignore").read_text(encoding="utf-8").splitlines()
    check("看門狗記鎖狀態的檔不進版控", ".wrapper-watchdog-lock-state" in ig, "")
