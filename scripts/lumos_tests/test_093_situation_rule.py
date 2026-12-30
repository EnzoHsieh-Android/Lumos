# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_093_situation_rule:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 代碼審 r2 修補(governance/review-reports/code-情境題引規格出處/r2-intake.md 分組 1 到 7)──────────────
def _srl_inproc(m, root, cat, seg, patches=None, **kw):
    """行程內跑 cmd_situation_rule(LUMOS_TTY 指到不存在的終端、帶 --consent),patches={名字: 物件} 只在這次呼叫期間換掉 m 上的同名物件
    → (rc, stdout, stderr)。kw 可改 clause、test、consent。"""
    import os, contextlib, io
    rows, _e = m._kt_decision_table(cat)
    patches = dict(patches or {}, _KT_DT_ROWS=rows)
    saved = {k: getattr(m, k) for k in patches}
    a = {"clause": _SRL_CLAUSE, "test": "test_latest", "consent": "好,照這條寫回計劃"}
    a.update(kw)
    o_env, o_cwd = dict(os.environ), os.getcwd()
    out, err = io.StringIO(), io.StringIO()
    for k, v in patches.items():
        setattr(m, k, v)
    os.environ.update({"LUMOS_TTY": "/nonexistent-tty", "LUMOS_KILL_TIMEOUT_FLOOR": "5"})
    os.chdir(root)
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = m.cmd_situation_rule(m.Env(Path(root) / _KSP_V), seg, "D-5", "Projects/搜尋_計劃", a["clause"], a["test"],
                                      "app/Screen.kt", _SRL_OLD, _SRL_NEW, consent=a["consent"])
    finally:
        os.chdir(o_cwd)
        for k, v in saved.items():
            setattr(m, k, v)
        os.environ.clear()
        os.environ.update(o_env)
    return rc, out.getvalue(), err.getvalue()


def t_situation_rule_signal_during_write():
    """[代碼審 r2 z1] 寫計劃到記治理帳那段收到終止訊號(SIGTERM)也走得到收尾,不被預設處理直接結束:
    ①鎖內重讀計劃時收到(還沒寫)→ rc2、計劃與治理帳都沒寫;②計劃剛寫完、還沒記帳時收到 → rc1、講計劃已寫入 S8 與治理帳沒記到、
    印補記用的那一行事件(條款 S8、殺傷力判定 killed);③記帳當中收到 → 帳照記完、rc0。三種離開後 SIGTERM 處理器都還原成進來前的。
    訊號用「呼叫當下裝著的處理器」模擬(不真的對測試程序送 SIGTERM:沒裝處理器的舊版會被預設處理直接殺掉整支測試);
    當下裝的還是進來前那支(沒保護)就記成沒裝、案例紅。判準來源:r2-intake 分組 1 z1;應抓到的錯:保護只包殺傷力那段。"""
    import signal as _sig
    m = _load_lumos_inproc()
    cat = _srl_cat()
    base = _sig.getsignal(_sig.SIGTERM)
    roots = []

    def fire(fired):
        h = _sig.getsignal(_sig.SIGTERM)
        if callable(h) and h is not base:
            h(_sig.SIGTERM, None)
            fired.append(True)
        else:
            fired.append(False)
    try:
        root, plan, sha = _srl_repo()
        roots.append(root)
        segs = _srl_segs(root, cat, sha)
        before = plan.read_bytes()
        o_read, n, fired = m._situation_rule_read, [], []

        def read2(p):
            n.append(1)
            if len(n) == 2:   # 第二次讀 = 寫入鎖內重讀
                fire(fired)
            return o_read(p)
        rc, _out, err = _srl_inproc(m, root, cat, segs[0]["seg"], {"_situation_rule_read": read2})
        check("z1 ①鎖內重讀時收到 SIGTERM → 有處理器接住、rc2、計劃與治理帳都沒寫", fired == [True] and rc == 2 and plan.read_bytes() == before
              and not _srl_gov(root) and "終止訊號" in err, f"fired={fired} rc={rc} {err[-400:]}")
        check("z1 ①離開後 SIGTERM 處理器還原", _sig.getsignal(_sig.SIGTERM) is base, str(_sig.getsignal(_sig.SIGTERM)))
        root, plan, sha = _srl_repo()
        roots.append(root)
        segs = _srl_segs(root, cat, sha)
        o_write, fired = m._situation_rule_write, []

        def write_then_sig(p, t):
            r = o_write(p, t)
            fire(fired)
            return r
        rc, _out, err = _srl_inproc(m, root, cat, segs[0]["seg"], {"_situation_rule_write": write_then_sig})
        import json as _j
        line = next((ln for ln in err.splitlines() if ln.startswith("{")), "")
        ev = _j.loads(line) if line else {}
        check("z1 ②寫完計劃、記帳前收到 SIGTERM → rc1、講計劃已寫入 S8 與治理帳沒記到、計劃留著新條款、帳沒有",
              fired == [True] and rc == 1 and "計劃已寫入 S8" in err and "治理帳沒記到" in err
              and "- [S8] " + _SRL_CLAUSE in plan.read_text(encoding="utf-8") and not _srl_gov(root), f"fired={fired} rc={rc} {err[-500:]}")
        check("z1 ②印出補記用的那一行事件(條款 S8、殺傷力判定 killed)", ev.get("gate") == "situation-rule" and ev.get("clause_id") == "S8"
              and ev.get("kill_verdict") == "killed", line[:300])
        check("z1 ②離開後 SIGTERM 處理器還原", _sig.getsignal(_sig.SIGTERM) is base, "")
        root, plan, sha = _srl_repo()
        roots.append(root)
        segs = _srl_segs(root, cat, sha)
        o_ev, fired = m._gate_event, []

        def ev_with_sig(*a, **kw):
            fire(fired)
            return o_ev(*a, **kw)
        rc, _out, err = _srl_inproc(m, root, cat, segs[0]["seg"], {"_gate_event": ev_with_sig})
        check("z1 ③記帳當中收到 SIGTERM → 帳照記完、rc0", fired == [True] and rc == 0 and len(_srl_gov(root)) == 1
              and "- [S8] " + _SRL_CLAUSE in plan.read_text(encoding="utf-8"), f"fired={fired} rc={rc} {err[-400:]}")
        check("z1 ③離開後 SIGTERM 處理器還原", _sig.getsignal(_sig.SIGTERM) is base, "")
    finally:
        for x in roots:
            _ksp_sh.rmtree(x, ignore_errors=True)
        _ksp_sh.rmtree(cat.parent, ignore_errors=True)


_SRL_SIG2_CHILD = r'''
import os, sys, signal, time, subprocess
import importlib.machinery, importlib.util
signal.signal(signal.SIGHUP, signal.SIG_DFL)              # 模擬一般終端(上一層用 nohup 開時子程序會繼承「忽略」)
signal.signal(signal.SIGINT, signal.default_int_handler)  # 同上:背景程序的 SIGINT 可能是忽略
p, d, repo, prefix, mode = sys.argv[1:6]
loader = importlib.machinery.SourceFileLoader("_lumos_srl_sig2", p)
spec = importlib.util.spec_from_loader("_lumos_srl_sig2", loader)
m = importlib.util.module_from_spec(spec)
loader.exec_module(m)
_run = subprocess.run
def slow_run(args, *a, **kw):   # 收工作樹那一步卡住(git 掛住、大 build 目錄),第二個訊號落在收尾當中
    if isinstance(args, list) and "remove" in args:
        open(os.path.join(d, "cleanup"), "w").close()
        time.sleep(90)
    return _run(args, *a, **kw)
subprocess.run = slow_run
def fake(env, node, recipes_override=None, result_out=None, **kw):
    with m._isolated_worktree(repo, prefix=prefix) as wt:
        print("WT", wt.path, wt.ok, flush=True)
        if mode == "live":   # 第一個訊號先被別處接走(模擬落在測試開跑之前),第二個訊號落在測試還活著時
            try:
                os.kill(os.getpid(), signal.SIGTERM)
                time.sleep(5)
            except KeyboardInterrupt:
                open(os.path.join(d, "first"), "w").close()
        m._kill_run("echo $$ > pgid.tmp && mv pgid.tmp pgid && exec sleep 600", d, 600)
m.cmd_guard_kill = fake
r0, rc = m._situation_rule_kill(None, "Projects/x.md", "S1", "t", "a.kt", "o", "n", 5.0)
print("RC", rc, flush=True)
sys.exit(rc if isinstance(rc, int) else 0)
'''


def _srl_first_then_cleanup(p, first, d):
    """送第一個訊號,等子程序進到收工作樹那一步(cleanup 標記出現,最多 10 秒)再多等 0.05 秒。"""
    import time as _t
    p.send_signal(first)
    t0 = _t.time()
    while not (d / "cleanup").exists() and _t.time() - t0 < 10 and p.poll() is None:
        _t.sleep(0.01)
    _t.sleep(0.05)


def _srl_send_and_wait(p, sig, limit):
    """子程序還活著就送 sig,最多等 limit 秒 → (stdout, stderr, 送出到結束的秒數;超過就收掉子程序、記 None)。"""
    import time as _t
    t1 = _t.time()
    if p.poll() is None:
        p.send_signal(sig)
    try:
        out, err = p.communicate(timeout=limit)
        return out, err, _t.time() - t1
    except subprocess.TimeoutExpired:
        p.kill()
        out, err = p.communicate()
        return out, err, None


def _srl_sig_twice(first, second, mode="stuck"):
    """t_situation_rule_double_signal 與 t_situation_rule_force_kills_live_group 的一次。
    mode="stuck":子程序在隔離工作樹裡跑一支一直睡的測試;等測試把群組編號寫進檔送 first,等收尾開始(收工作樹那一步卡 90 秒)再隔 0.05 秒送 second。
    mode="live":子程序自己先吃掉第一個訊號(模擬落在測試開跑前),測試開跑後(群組編號寫進檔)才送 second——第二個訊號落在測試還活著時。
    → (rc, stdout, stderr, 工作樹的暫存資料夾名單, git 還登記著幾棵工作樹, 群組收掉了沒, 送出 second 到子程序結束的秒數)。
    子程序最多等 8 秒(舊版第二個訊號只記下、會卡滿收尾或一直睡):超過就收掉子程序、秒數記成 None。
    收尾一律:收掉自己開的測試群組與子程序、移除自己這支前綴的工作樹與暫存資料夾、刪自己的 repo。"""
    import os, signal as _sig, time as _t, uuid
    d = Path(tempfile.mkdtemp(prefix="gctl-srl-sig2-"))
    repo = Path(tempfile.mkdtemp(prefix="gctl-srl-sig2-repo-"))
    prefix = f"gctl-srl-sig2-wt-{uuid.uuid4().hex[:8]}-"
    base = Path(os.path.realpath(tempfile.gettempdir()))
    for a in (("init", "-q"), ("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "x")):
        subprocess.run(["git", *a], cwd=repo, capture_output=True)
    env = dict(os.environ, LUMOS_SRL_SIG_CHILD="1")
    p = subprocess.Popen([sys.executable, "-c", _SRL_SIG2_CHILD, GRAPHCTL, str(d), str(repo), prefix, mode],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
    pgid, gone, out, err, left, nwt, took = None, False, "", "", None, None, None
    try:
        t0 = _t.time()
        while not (d / "pgid").exists() and _t.time() - t0 < 30 and p.poll() is None:
            _t.sleep(0.02)
        if (d / "pgid").exists():
            pgid = int((d / "pgid").read_text().strip())
        if mode == "stuck":
            _srl_first_then_cleanup(p, first, d)
        out, err, took = _srl_send_and_wait(p, second, 45)
        gone = _srl_group_gone(pgid)
        left = [x.name for x in base.glob(prefix + "*")]
        wl = subprocess.run(["git", "-C", str(repo), "worktree", "list", "--porcelain"], capture_output=True, text=True).stdout
        nwt = wl.count("worktree ")
    finally:
        if pgid and not gone:
            try:
                os.killpg(pgid, _sig.SIGKILL)   # 收自己開的測試群組
            except OSError:
                pass
        if p.poll() is None:
            p.kill()
            p.wait()
        for x in base.glob(prefix + "*"):   # 只有這次的亂數前綴
            subprocess.run(["git", "-C", str(repo), "worktree", "remove", "--force", str(x / "wt")], capture_output=True)
            _ksp_sh.rmtree(x, ignore_errors=True)
        _ksp_sh.rmtree(repo, ignore_errors=True)
        _ksp_sh.rmtree(d, ignore_errors=True)
    return p.returncode, out, err, left, nwt, (pgid is not None and gone), took


def t_situation_rule_double_signal():
    """[代碼審 r3 z1、z2、b1、t3:業界兩段式] 殺傷力期間連收兩個終止訊號(關終端時核心與 shell 各送一次 SIGHUP、對話工具逾時補送 SIGTERM、
    連按兩次 Ctrl-C):第一個轉成中斷、走收尾,同時在標準錯誤印「再按一次…強制結束」;收尾卡住時(工作樹移除那一步卡 90 秒)第二個訊號
    → 程序 20 秒內結束、rc2、講強制結束與殘骸留給清殘骸、工作樹的暫存資料夾留著(殘骸)、測試的程序群組收掉。
    組合:SIGTERM×2、SIGTERM→SIGHUP、SIGINT×2。
    ★防遞迴★:子程序只跑上面那段固定程式(不載測試檔);子程序環境帶 LUMOS_SRL_SIG_CHILD=1,在那種環境裡這支測試不再開子程序。
    判準來源:r3-intake 分組 1(撤回 r2 的「第二個以後只記下」);應抓到的錯:收尾期間第二個訊號只記下(收尾卡住時停不下來)。"""
    import os, signal as _sig
    if os.environ.get("LUMOS_SRL_SIG_CHILD"):
        raise _SrcOnly("已經在子程序裡(防遞迴),不再開子程序")
    if not hasattr(os, "killpg") or not hasattr(_sig, "SIGHUP"):
        raise _SrcOnly("非 POSIX(沒有 killpg 或 SIGHUP),這段沒驗到")
    for a, b in ((_sig.SIGTERM, _sig.SIGTERM), (_sig.SIGTERM, _sig.SIGHUP), (_sig.SIGINT, _sig.SIGINT)):
        rc, out, err, left, nwt, gone, took = _srl_sig_twice(a, b)
        name = f"{_sig.Signals(a).name}→{_sig.Signals(b).name}"
        check(f"z1 {name} → 第一個訊號印「再按一次…強制結束」", "再按一次" in err and "強制結束" in err, err[-400:])
        # wall-ok 逾時 正常1 壞了45:收尾那一步卡 90 秒,等 45 秒沒結束就記成沒結束
        check(f"z1 {name} → 收尾卡住時第二個訊號讓程序 20 秒內結束、rc2、講強制結束", took is not None and took < 20 and rc == 2
              and "強制結束(第二個終止訊號)" in err, f"took={took} rc={rc} {err[-400:]}")
        check(f"z1 {name} → 強制結束不等收尾:工作樹的暫存資料夾留著(殘骸交給清殘骸)", bool(left), f"left={left} nwt={nwt}")
        check(f"z1 {name} → 測試的程序群組收掉", gone, out[-200:])


_SRL_SIG3_CHILD = r'''
import os, sys, signal, time, json
import importlib.machinery, importlib.util
from pathlib import Path
signal.signal(signal.SIGHUP, signal.SIG_DFL)
signal.signal(signal.SIGINT, signal.default_int_handler)
p, cfg = sys.argv[1], json.loads(sys.argv[2])
d, mode = cfg["d"], cfg["mode"]
loader = importlib.machinery.SourceFileLoader("_lumos_srl_sig3", p)
spec = importlib.util.spec_from_loader("_lumos_srl_sig3", loader)
m = importlib.util.module_from_spec(spec)
loader.exec_module(m)
m._situation_rule_kill = lambda *a, **kw: ({"verdict": "killed", "log_recipe_id": "r"}, None)   # 殺傷力不是這支要驗的
def twice():   # 寫回段連收兩個終止訊號;強制結束的話後面那個標記不會出現
    os.kill(os.getpid(), signal.SIGTERM)
    os.kill(os.getpid(), signal.SIGTERM)
    time.sleep(1)
    open(os.path.join(d, "after"), "w").close()
if mode == "wait":
    _o = m._excl_lock_try
    def _t(*a, **kw):
        open(os.path.join(d, "waiting"), "w").close()
        return _o(*a, **kw)
    m._excl_lock_try = _t
elif mode == "reread":
    _o, _n = m._situation_rule_read, []
    def _r(pp):
        _n.append(1)
        if len(_n) == 2:   # 第二次讀 = 拿到寫入鎖之後的重讀
            twice()
        return _o(pp)
    m._situation_rule_read = _r
elif mode == "written":
    _o = m._situation_rule_write
    def _w(pp, t):
        res = _o(pp, t)
        twice()
        return res
    m._situation_rule_write = _w
elif mode == "ledger":
    _o = m._gate_event
    def _g(*a, **kw):
        twice()
        return _o(*a, **kw)
    m._gate_event = _g
os.chdir(cfg["root"])
rc = m.cmd_situation_rule(m.Env(Path(cfg["vault"])), cfg["seg"], "D-5", "Projects/搜尋_計劃", cfg["clause"], "test_latest",
                          "app/Screen.kt", cfg["old"], cfg["new"], consent="好")
print("RC", rc, flush=True)
sys.exit(rc)
'''


def _srl_sig_write_phase(mode):
    """t_situation_rule_write_phase_signals 的一次:開子程序跑 _SRL_SIG3_CHILD(殺傷力換成直接 killed)。
    mode="wait":父程序先拿著這個筆記庫的寫入鎖,子程序開始等鎖(寫出 waiting 標記)後送一個 SIGTERM;
    其他 mode 由子程序在寫回段的那個時點自己連送兩個 SIGTERM。
    → (rc, stdout, stderr, 送訊號到結束的秒數或 None, 計劃前後內容, 治理帳的 situation-rule 筆數, after 標記在不在, 鎖檔狀態)。
    鎖檔狀態:"parent"=還是父程序的、"gone"=沒有、其他=別的內容。子程序最多等 8 秒,超過收掉、秒數記 None。
    收尾:收子程序、放開父程序的鎖、刪自己的 repo、型錄與標記資料夾。"""
    import os, json as _j, signal as _sig, time as _t, contextlib
    m = _load_lumos_inproc()
    cat = _srl_cat()
    root, plan, sha = _srl_repo()
    d = Path(tempfile.mkdtemp(prefix="gctl-srl-sig3-"))
    v = root / _KSP_V
    lock = m._vault_lock_where(v)[0]
    p = None
    res = None
    try:
        segs = _srl_segs(root, cat, sha)
        before = plan.read_bytes()
        cfg = {"d": str(d), "mode": mode, "root": str(root), "vault": str(v), "seg": segs[0]["seg"], "clause": _SRL_CLAUSE,
               "old": _SRL_OLD, "new": _SRL_NEW}
        env = dict(os.environ, LUMOS_SRL_SIG_CHILD="1", LUMOS_KT_CATALOG=str(cat), LUMOS_KILL_TIMEOUT_FLOOR="5", LUMOS_TTY="/nonexistent-tty")
        with (m._vault_write_lock(v) if mode == "wait" else contextlib.nullcontext()):
            p = subprocess.Popen([sys.executable, "-c", _SRL_SIG3_CHILD, GRAPHCTL, _j.dumps(cfg, ensure_ascii=False)], cwd=str(root),
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env, stdin=subprocess.DEVNULL)
            t1 = _t.time()
            if mode == "wait":
                while not (d / "waiting").exists() and _t.time() - t1 < 30 and p.poll() is None:
                    _t.sleep(0.02)
                _t.sleep(0.2)
                t1 = _t.time()
                if p.poll() is None:
                    p.send_signal(_sig.SIGTERM)
            took = None
            try:
                out, err = p.communicate(timeout=45 if mode == "wait" else 60)
                took = _t.time() - t1
            except subprocess.TimeoutExpired:
                p.kill()
                out, err = p.communicate()
            try:
                st = lock.read_text(encoding="utf-8").split("\n", 1)[0]
                st = "parent" if st == str(os.getpid()) else st
            except FileNotFoundError:
                st = "gone"
        res = (p.returncode, out, err, took, (before, plan.read_bytes()), len(_srl_gov(root)), (d / "after").exists(), st)
    finally:
        if p is not None and p.poll() is None:
            p.kill()
            p.wait()
        _ksp_sh.rmtree(root, ignore_errors=True)
        _ksp_sh.rmtree(cat.parent, ignore_errors=True)
        _ksp_sh.rmtree(d, ignore_errors=True)
    return res


def t_situation_rule_write_phase_signals():
    """[代碼審 r3 z2、b1、t3、z1:寫回段兩段式] 延後只從拿到寫入鎖之後開始:
    ①等寫入鎖時(父程序拿著鎖)收到 SIGTERM → 20 秒內結束、rc2、講等寫入鎖時被中斷、計劃與帳都沒寫、別人的鎖檔不動;
    ②拿到鎖、重讀計劃時連收兩個 → 強制結束:rc2、講強制結束、後面不再執行、計劃與帳都沒寫、自己的鎖檔刪掉(不留殘鎖卡下一次 60 秒);
    ③計劃寫完、記帳前連收兩個 → 強制結束前印補記事件(條款 S8):rc1、計劃有 S8、帳沒有、鎖檔刪掉;
    ④記帳當中連收兩個 → 強制結束:rc1、講不確定帳記進去沒有、印補記事件。
    ★防遞迴★:子程序只跑固定程式(不載測試檔),環境帶 LUMOS_SRL_SIG_CHILD=1,在那種環境裡這支測試不再開子程序。
    判準來源:r3-intake 分組 1;應抓到的錯:等鎖期間訊號被延後(最長 60 秒停不下來)、延後段第二個訊號只記下、強制結束不印補記事件、強制結束留殘鎖。"""
    import os, json as _j
    if os.environ.get("LUMOS_SRL_SIG_CHILD"):
        raise _SrcOnly("已經在子程序裡(防遞迴),不再開子程序")
    if not hasattr(os, "killpg"):
        raise _SrcOnly("非 POSIX,這段沒驗到")

    def evline(err):
        line = next((ln for ln in err.splitlines() if ln.startswith("{")), "")
        try:
            return _j.loads(line) if line else {}
        except ValueError:
            return {}
    rc, _out, err, took, (b0, b1), ngov, after, lk = _srl_sig_write_phase("wait")
    check("b1 ①等寫入鎖時 SIGTERM → 20 秒內結束、rc2、講等寫入鎖時被中斷、計劃與帳都沒寫、別人的鎖檔不動",
          # wall-ok 逾時 正常1 壞了45:訊號被延後的話要等鎖 60 秒,等 45 秒沒結束就記成沒結束
          took is not None and took < 20 and rc == 2 and "寫入鎖" in err and "中斷" in err and b0 == b1 and ngov == 0 and lk == "parent",
          f"took={took} rc={rc} lock={lk} {err[-400:]}")
    rc, _out, err, took, (b0, b1), ngov, after, lk = _srl_sig_write_phase("reread")
    check("z1 ②拿到鎖後重讀時連收兩個 → 強制結束 rc2、後面不再執行、計劃與帳都沒寫、自己的鎖檔刪掉",
          rc == 2 and "強制結束" in err and not after and b0 == b1 and ngov == 0 and lk == "gone", f"rc={rc} after={after} lock={lk} {err[-400:]}")
    rc, _out, err, took, (b0, b1), ngov, after, lk = _srl_sig_write_phase("written")
    ev = evline(err)
    check("z1 ③計劃寫完、記帳前連收兩個 → 強制結束 rc1、印補記事件(S8、killed)、計劃有 S8、帳沒有、鎖檔刪掉",
          rc == 1 and "強制結束" in err and not after and ev.get("clause_id") == "S8" and ev.get("kill_verdict") == "killed"
          and ("- [S8] " + _SRL_CLAUSE).encode("utf-8") in b1 and ngov == 0 and lk == "gone", f"rc={rc} after={after} lock={lk} {err[-500:]}")
    rc, _out, err, took, (b0, b1), ngov, after, lk = _srl_sig_write_phase("ledger")
    ev = evline(err)
    check("z1 ④記帳當中連收兩個 → 強制結束 rc1、講不確定帳記進去沒有、印補記事件",
          rc == 1 and "強制結束" in err and "不確定" in err and not after and ev.get("clause_id") == "S8", f"rc={rc} after={after} {err[-500:]}")


def t_situation_rule_force_helpers():
    """[代碼審 r3 分組 1 的兩個小分支] ①等寫入鎖時的中斷落在「鎖檔建好、鎖還沒交出去」那幾行之間(鎖自己的收尾接不到):
    _situation_rule_commit 收到 KeyboardInterrupt → rc2、講等寫入鎖時被中斷、自己建的鎖檔刪掉;★對照★ 鎖檔是別的程序的(第一行不是自己的
    程序編號)→ 不刪。②補記事件組不出來(_gate_event_build 丟例外)→ 文字照實講組不出來與原因,不丟例外(強制結束時要印得出來)。
    鎖用換掉的 _vault_write_lock 造(建好真的鎖檔就丟 KeyboardInterrupt)。判準來源:r3-intake 分組 1;
    應抓到的錯:等鎖時被中斷留下殘鎖(下一次卡滿 60 秒)、刪到別人的鎖、組事件失敗讓強制結束什麼都印不出來。"""
    import os, contextlib, io
    m = _load_lumos_inproc()
    v = Path(tempfile.mkdtemp(prefix="gctl-srl-fh-"))
    lock = m._vault_lock_where(v)[0]
    o_lock = m._vault_write_lock
    try:
        for owner, label in ((str(os.getpid()), "自己的"), ("999999999", "別人的")):
            def half(_vault, _owner=owner):
                @contextlib.contextmanager
                def _cm():
                    lock.parent.mkdir(parents=True, exist_ok=True)
                    lock.write_text(_owner + "\n", encoding="utf-8")
                    raise KeyboardInterrupt
                    yield  # pragma: no cover
                return _cm()
            m._vault_write_lock = half
            with contextlib.redirect_stderr(io.StringIO()) as err:
                rc, cid = m._situation_rule_commit(m.Env(v), v, v / "Projects" / "x.md", "Projects/x.md", "當甲,系統 應 乙", "t_a", "0" * 40,
                                                   {"seg": "a", "row": "D-5", "origin": "human", "consent": "", "kill_verdict": "killed", "recipe_id": "r"})
            gone = not lock.exists()
            want = gone if label == "自己的" else not gone
            check(f"①等鎖時中斷、鎖檔是{label} → rc2、講等寫入鎖時被中斷、" + ("鎖檔刪掉" if label == "自己的" else "鎖檔不動"),
                  rc == 2 and cid is None and "等筆記庫寫入鎖時被中斷" in err.getvalue() and want, f"rc={rc} gone={gone} {err.getvalue()[-300:]}")
            if lock.exists():
                lock.unlink()
    finally:
        m._vault_write_lock = o_lock
        if lock.exists() and lock.read_text(encoding="utf-8").split("\n", 1)[0] in (str(os.getpid()), "999999999"):
            lock.unlink()
        _ksp_sh.rmtree(v, ignore_errors=True)
    o_b = m._gate_event_build

    def boom(*a, **kw):
        raise OSError("git 不在")
    m._gate_event_build = boom
    try:
        txt = m._situation_rule_miss_text(Path("."), "0" * 40, "Projects/x.md", "S8", "人裁寫回", {}, "強制結束(第二個終止訊號)")
    finally:
        m._gate_event_build = o_b
    check("②補記事件組不出來 → 照實講組不出來與原因、仍講計劃已寫入 S8", "組不出來" in txt and "git 不在" in txt and "計劃已寫入 S8" in txt, txt[-300:])


def t_situation_rule_force_kills_live_group():
    """[代碼審 r3 z1:兩段式] 第二個訊號落在測試還在跑的時候(第一個訊號在測試開跑前就被接走)→ 強制結束前收掉測試的整個程序群組、
    程序 20 秒內結束、rc2;不留孤兒在背景跑。★防遞迴★ 同 t_situation_rule_double_signal。
    判準來源:r3 派工「第二個訊號強制結束:收掉測試程序群組(若還在)後立刻 os._exit」;應抓到的錯:強制結束直接 os._exit、不收測試群組。"""
    import os, signal as _sig
    if os.environ.get("LUMOS_SRL_SIG_CHILD"):
        raise _SrcOnly("已經在子程序裡(防遞迴),不再開子程序")
    if not hasattr(os, "killpg"):
        raise _SrcOnly("非 POSIX(沒有 killpg),這段沒驗到")
    rc, out, err, _left, _nwt, gone, took = _srl_sig_twice(_sig.SIGTERM, _sig.SIGTERM, mode="live")
    # wall-ok 逾時 正常1 壞了45:測試睡 600 秒,等 45 秒沒結束就記成沒結束
    check("z1 測試還活著時第二個訊號 → 20 秒內結束、rc2、講強制結束", took is not None and took < 20 and rc == 2 and "強制結束(第二個終止訊號)" in err,
          f"took={took} rc={rc} {err[-400:]}")
    check("z1 測試還活著時第二個訊號 → 測試的整個程序群組收掉", gone, f"{out[-200:]} {err[-300:]}")


def t_situation_rule_already_written():
    """[代碼審 r2 c3] 計劃已有同文、只綁同一支測試的條款(寫了計劃、帳沒記到或被中斷)時,「已寫過」訊息分兩種:
    ①治理帳已有對得上(計劃、條款編號、條款文字雜湊、測試名)的 situation-rule → 講已經完成、什麼都不用做,rc0(docstring:0 = 寫回且記帳),不跑殺傷力;
    ②沒有 → rc2、講先把計劃裡那一條刪掉再重跑(補記要的殺傷力判定與配方身分拿不到),不跑殺傷力。
    兩種先在 _situation_rule_insert 單元驗(ruled 給帳上認得的條款集合),再走一次指令。判準來源:r2-intake 分組 1 c3;
    應抓到的錯:一律叫人照補記方法補(被強殺時根本沒印出補記事件)。"""
    import hashlib, json as _j
    m = _load_lumos_inproc()
    t3 = "# 甲\n\n## 驗收條款\n\n- [S1] 當甲,系統 應 乙 [test:t_a]\n- [S2] 當丙,系統 應 丁 [test:t_y]\n"
    hit = {"S2": [{"seg": "a" * 16, "row": "D-5"}]}
    new, cid, why = m._situation_rule_insert(t3, "當丙,系統 應 丁", "t_y", ruled=lambda: (hit, None), seg="a" * 16, row="D-5")
    check("c3 ①單元:帳上認得 S2 → 不插、回 S2、講已經完成什麼都不用做", new is None and cid == "S2" and why and "不用做" in why, repr(why))
    new, cid, why = m._situation_rule_insert(t3, "當丙,系統 應 丁", "t_y", ruled=lambda: ({}, None), seg="a" * 16, row="D-5")
    check("c3 ②單元:帳上沒有 → 不插、講先把 S2 那一條刪掉再重跑", new is None and cid is None and why and "S2" in why and "刪掉" in why
          and "不用做" not in why, repr(why))
    cat = _srl_cat()
    root, plan, sha = _srl_repo()
    try:
        segs = _srl_segs(root, cat, sha)
        line = f"- [S8] {_SRL_CLAUSE} [test:test_latest]"
        plan.write_text(plan.read_text(encoding="utf-8").replace("[test:test_f]\n", "[test:test_f]\n" + line + "\n", 1), encoding="utf-8")
        gl = root / "docs" / ".governance-log.jsonl"
        ev = {"ts": "2026-11-13T10:00:00+08:00", "commit": sha[:7], "gate": "situation-rule", "kind": "situation-rule", "hard": False,
              "nodes": ["Projects/搜尋_計劃.md"], "note": "人裁", "plan": "Projects/搜尋_計劃.md", "clause_id": "S8", "clause_text": _SRL_CLAUSE,
              "clause_sha": hashlib.sha256(_SRL_CLAUSE.encode("utf-8")).hexdigest(), "test_name": "test_latest", "origin": "ai", "consent": "好",
              "kill_verdict": "killed", "recipe_id": "r", "seg": segs[0]["seg"], "row": "D-5"}
        gl.write_text(_j.dumps(ev, ensure_ascii=False) + "\n", encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=root, capture_output=True)
        subprocess.run(["git", "commit", "-qm", "寫回 S8 與帳"], cwd=root, capture_output=True)
        before = plan.read_bytes()
        r = _srl_run(root, cat, *_srl_args(segs[0]["seg"]))
        check("c3 ①指令:計劃已寫過 S8、帳也記了 → rc0、講什麼都不用做、計劃不動、沒跑殺傷力、帳沒多一筆",
              r.returncode == 0 and "不用做" in (r.stdout + r.stderr) and plan.read_bytes() == before and not _srl_kill(root)
              and len(_srl_gov(root)) == 1, f"rc={r.returncode} {r.stdout[-300:]} {r.stderr[-300:]}")
        gl.write_text("", encoding="utf-8")
        r = _srl_run(root, cat, *_srl_args(segs[0]["seg"]))
        check("c3 ②指令:計劃已寫過 S8、帳沒有 → rc2、講先刪掉 S8 再重跑、計劃不動、沒跑殺傷力",
              r.returncode == 2 and "刪掉" in r.stderr and "S8" in r.stderr and plan.read_bytes() == before and not _srl_kill(root),
              f"rc={r.returncode} {r.stderr[-300:]}")
    finally:
        _ksp_sh.rmtree(root, ignore_errors=True)
        _ksp_sh.rmtree(cat.parent, ignore_errors=True)


def t_situation_rule_already_seg_row():
    """[代碼審 r3 t1、c1] 「已寫過」三種出口:①帳上那筆的段與列跟這次一樣 → 已完成、rc0;②同文同測試的條款帳上有、但是別段別列的人裁
    → 不說已完成、rc2、講「已由段 <x> 列 <y> 的人裁寫回 S<n>;要替這一段另證,換一段條款文字」、不叫人刪條款;
    ③讀帳失敗(_gov_vc_gate_events 回錯誤)→ rc2、講「治理帳讀不出來(原因),先修帳再重跑」、不叫人刪條款。
    先在 _situation_rule_insert 單元驗,再各走一次指令(②帳上那筆換段身分;③治理帳換成符號連結,讀帳守衛回錯誤)。
    判準來源:r3-intake 分組 3;應抓到的錯:帳比對不看段與列(別段的人裁被當已完成回 0)、讀帳失敗被當帳沒記(叫人刪條款)。"""
    import hashlib, json as _j, os
    m = _load_lumos_inproc()
    t3 = "# 甲\n\n## 驗收條款\n\n- [S1] 當甲,系統 應 乙 [test:t_a]\n- [S2] 當丙,系統 應 丁 [test:t_y]\n"
    other = {"S2": [{"seg": "b" * 16, "row": "D-7"}]}
    new, cid, why = m._situation_rule_insert(t3, "當丙,系統 應 丁", "t_y", ruled=lambda: (other, None), seg="a" * 16, row="D-5")
    check("t1 ②單元:帳上 S2 是別段別列 → 不插、不說已完成、講段 b… 列 D-7 寫回 S2、換一段條款文字", new is None and cid is None and why
          and "不用做" not in why and "b" * 16 in why and "D-7" in why and "S2" in why and "換一段條款文字" in why and "刪掉" not in why, repr(why))
    same_seg_other_row = {"S2": [{"seg": "a" * 16, "row": "D-7"}]}
    new, cid, why = m._situation_rule_insert(t3, "當丙,系統 應 丁", "t_y", ruled=lambda: (same_seg_other_row, None), seg="a" * 16, row="D-5")
    check("t1 ②單元:同段別列也不算已完成", new is None and cid is None and why and "不用做" not in why and "換一段條款文字" in why, repr(why))
    new, cid, why = m._situation_rule_insert(t3, "當丙,系統 應 丁", "t_y", ruled=lambda: ({}, "治理帳 docs/.governance-log.jsonl 是符號連結"),
                                             seg="a" * 16, row="D-5")
    check("c1 ③單元:讀帳失敗 → 不插、講治理帳讀不出來(帶原因)、先修帳再重跑、不叫人刪條款", new is None and cid is None and why
          and "治理帳讀不出來" in why and "符號連結" in why and "先修帳" in why and "刪掉" not in why, repr(why))
    cat = _srl_cat()
    roots = []
    try:
        root, plan, sha = _srl_repo()
        roots.append(root)
        segs = _srl_segs(root, cat, sha)
        line = f"- [S8] {_SRL_CLAUSE} [test:test_latest]"
        plan.write_text(plan.read_text(encoding="utf-8").replace("[test:test_f]\n", "[test:test_f]\n" + line + "\n", 1), encoding="utf-8")
        gl = root / "docs" / ".governance-log.jsonl"
        ev = {"ts": "2026-11-13T10:00:00+08:00", "commit": sha[:7], "gate": "situation-rule", "kind": "situation-rule", "hard": False,
              "nodes": ["Projects/搜尋_計劃.md"], "note": "人裁", "plan": "Projects/搜尋_計劃.md", "clause_id": "S8", "clause_text": _SRL_CLAUSE,
              "clause_sha": hashlib.sha256(_SRL_CLAUSE.encode("utf-8")).hexdigest(), "test_name": "test_latest", "origin": "ai", "consent": "好",
              "kill_verdict": "killed", "recipe_id": "r", "seg": "f" * 16, "row": "D-5"}
        gl.write_text(_j.dumps(ev, ensure_ascii=False) + "\n", encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=root, capture_output=True)
        subprocess.run(["git", "commit", "-qm", "別段寫回 S8 與帳"], cwd=root, capture_output=True)
        before = plan.read_bytes()
        r = _srl_run(root, cat, *_srl_args(segs[0]["seg"]))
        check("t1 ②指令:帳上 S8 是別段的人裁 → rc2、講段 fff… 寫回 S8、換一段條款文字、計劃不動、沒跑殺傷力、帳沒多一筆",
              r.returncode == 2 and "f" * 16 in r.stderr and "換一段條款文字" in r.stderr and "不用做" not in (r.stdout + r.stderr)
              and plan.read_bytes() == before and not _srl_kill(root) and len(_srl_gov(root)) == 1, f"rc={r.returncode} {r.stdout[-200:]} {r.stderr[-300:]}")
        if hasattr(os, "symlink"):
            real = root / "gov-real.jsonl"
            os.rename(str(gl), str(real))
            os.symlink(str(real), str(gl))
            subprocess.run(["git", "add", "-A"], cwd=root, capture_output=True)
            subprocess.run(["git", "commit", "-qm", "治理帳換成連結"], cwd=root, capture_output=True)
            r = _srl_run(root, cat, *_srl_args(segs[0]["seg"]))
            check("c1 ③指令:治理帳讀不出來(符號連結)→ rc2、講治理帳讀不出來、先修帳再重跑、不叫人刪條款、計劃不動、沒跑殺傷力",
                  r.returncode == 2 and "治理帳讀不出來" in r.stderr and "先修帳" in r.stderr and "刪掉" not in r.stderr
                  and plan.read_bytes() == before and not _srl_kill(root), f"rc={r.returncode} {r.stderr[-400:]}")
    finally:
        for x in roots:
            _ksp_sh.rmtree(x, ignore_errors=True)
        _ksp_sh.rmtree(cat.parent, ignore_errors=True)


def t_situation_rule_same_exact_refs():
    """[代碼審 r2 b1] 「已寫過」跟規格閘(_spec_gate_ruled_ids)同一套口徑:那一行綁的測試恰好是 {--test} 才算。
    ①舊條款同文、綁兩支(t_a,t_b)、--test t_a → 照插 S2(補記的帳規格閘也不會認那一行,不能叫人補記);
    ②兩支寫成兩個 [test:] → 同樣照插;★對照★ 只綁 t_a → 不插、講已寫過 S1。判準來源:r2-intake 分組 2;應抓到的錯:只看 refs 含不含 --test。"""
    m = _load_lumos_inproc()
    for label, tail in (("①[test:t_a,t_b]", "[test:t_a,t_b]"), ("②[test:t_a] [test:t_b]", "[test:t_a] [test:t_b]")):
        t = f"# 甲\n\n## 驗收條款\n\n- [S1] 當甲,系統 應 乙 {tail}\n"
        new, cid, why = m._situation_rule_insert(t, "當甲,系統 應 乙", "t_a")
        check(f"b1 {label}、--test t_a → 照插 S2", cid == "S2" and new is not None and "- [S2] 當甲,系統 應 乙 [test:t_a]" in new, repr(why))
    t = "# 甲\n\n## 驗收條款\n\n- [S1] 當甲,系統 應 乙 [test:t_a]\n"
    new, cid, why = m._situation_rule_insert(t, "當甲,系統 應 乙", "t_a")
    check("b1 ★對照★ 只綁 t_a → 不插、講已寫過 S1", new is None and why and "已寫過 S1" in why, repr(why))


def t_situation_rule_read_line_endings():
    """[代碼審 r2 t1、c2、b2、a2] 讀計劃照 load_raw_for_edit(拒 BOM 與 CRLF,訊息用它的、不另抄),另擋單獨的 CR(\\r 不接 \\n:
    切行會把它當換行、插條款整份接回時改成 LF):①計劃〈其他〉節有一個單獨的 \\r → rc2、講 CR、計劃位元組不變、沒跑殺傷力;
    ②計劃開頭帶 BOM → rc2、講 BOM(load_raw_for_edit 的訊息)、位元組不變、沒跑殺傷力;③讀計劃的那支叫 load_raw_for_edit、不自己判 \\r\\n(語法樹)。
    CRLF 那案在 t_situation_rule_crlf_and_encoding。判準來源:r2-intake 分組 3;應抓到的錯:只拒 CRLF、BOM 照收。"""
    import ast, inspect, textwrap
    m = _load_lumos_inproc()
    cat = _srl_cat()
    root, plan, sha = _srl_repo()
    try:
        segs = _srl_segs(root, cat, sha)
        orig = plan.read_bytes()
        for label, data, word in (("①單獨的 CR", orig.replace("## 其他\n\n".encode("utf-8"), "## 其他\n\n備註\r殘留\n\n".encode("utf-8"), 1), "CR"),
                                  ("②開頭帶 BOM", b"\xef\xbb\xbf" + orig, "BOM")):
            plan.write_bytes(data)
            subprocess.run(["git", "-c", "core.autocrlf=false", "commit", "-qam", label], cwd=root, capture_output=True)
            r = _srl_run(root, cat, *_srl_args(segs[0]["seg"]))
            check(f"{label} → rc2、講 {word}、計劃位元組不變、沒跑殺傷力", r.returncode == 2 and word in r.stderr and plan.read_bytes() == data
                  and not _srl_kill(root) and not _srl_gov(root), f"rc={r.returncode} {r.stderr[-300:]}")
        tree = ast.parse(textwrap.dedent(inspect.getsource(m._situation_rule_read)))
        calls = {(n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, "id", "")) for n in ast.walk(tree) if isinstance(n, ast.Call)}
        consts = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)][1:]   # 第一個是 docstring
        check("③讀計劃叫 load_raw_for_edit、不自己判 \\r\\n、不另抄它的 CRLF/BOM 訊息", "load_raw_for_edit" in calls and b"\r\n" not in consts
              and not any(isinstance(c, str) and ("Windows" in c or "BOM" in c) for c in consts), f"{calls} {consts}")
    finally:
        _ksp_sh.rmtree(root, ignore_errors=True)
        _ksp_sh.rmtree(cat.parent, ignore_errors=True)


def t_situation_rule_readback_mismatch():
    """[代碼審 r2 t2] 寫完讀回跟要寫的不一樣時計劃其實已被取代:①_situation_rule_write 回 (原因, True)(計劃動了);
    ★對照★ 拒絕符號連結時回 (原因, False);②整支指令 → rc1(不是 rc2:docstring 的 2 是「計劃與治理帳都不動」)、講計劃已動、治理帳沒記、
    照「已寫過」那條處理;帳沒有 situation-rule。讀回不一致用換掉 _write_bytes_atomic(多寫一個位元組)造。判準來源:r2-intake 分組 4。"""
    import os
    m = _load_lumos_inproc()
    d = Path(tempfile.mkdtemp(prefix="gctl-srl-rb-"))
    cat = _srl_cat()
    root = None
    try:
        p = d / "plan.md"
        p.write_text("舊\n", encoding="utf-8")
        o_wb = m._write_bytes_atomic
        m._write_bytes_atomic = lambda path, data: o_wb(path, data + b"x")
        try:
            got = m._situation_rule_write(p, "新\n")
        finally:
            m._write_bytes_atomic = o_wb
        check("t2 ①讀回不一致 → (原因, True):計劃已動", isinstance(got, tuple) and got[1] is True and "讀回" in got[0], repr(got))
        if hasattr(os, "symlink"):
            ln = d / "ln.md"
            os.symlink(str(p), str(ln))
            got = m._situation_rule_write(ln, "壞\n")
            check("t2 ★對照★ 符號連結 → (原因, False):計劃沒動", isinstance(got, tuple) and got[1] is False and "符號連結" in got[0], repr(got))
        root, _plan, sha = _srl_repo()
        segs = _srl_segs(root, cat, sha)
        rc, _out, err = _srl_inproc(m, root, cat, segs[0]["seg"], {"_write_bytes_atomic": lambda path, data: o_wb(path, data + b"x")})
        check("t2 ②指令:讀回不一致 → rc1、講計劃已動與治理帳沒記、照已寫過處理;帳沒有 situation-rule",
              rc == 1 and "計劃已動" in err and "治理帳沒記" in err and "已寫過" in err and not _srl_gov(root), f"rc={rc} {err[-400:]}")
    finally:
        _ksp_sh.rmtree(d, ignore_errors=True)
        if root is not None:
            _ksp_sh.rmtree(root, ignore_errors=True)
        _ksp_sh.rmtree(cat.parent, ignore_errors=True)


def t_isolated_worktree_keep_failed_build():
    """[代碼審 r2 z2] keep=True 但工作樹沒建起來(where 不是 git repo,ok 為假)→ 不寫保留標記、暫存資料夾照收掉(on_keep 照舊叫:guard kill 每個平台一行)
    (留著的話只有一個標記檔,清殘骸永遠跳過它)。★對照★ keep=True 建得起來 → 留現場、有標記(t_isolated_worktree_keep_marker)。
    資料夾前綴用這支測試自己的亂數前綴,只碰自己建的。判準來源:r2-intake 分組 5。"""
    import os, uuid
    m = _load_lumos_inproc()
    pre = f"gctl-iwkf-{uuid.uuid4().hex[:8]}-"
    base = Path(os.path.realpath(tempfile.gettempdir()))
    notrepo = Path(tempfile.mkdtemp(prefix="gctl-iwkf-notrepo-"))
    kept = []
    parent = None
    try:
        with m._isolated_worktree(notrepo, prefix=pre, keep=True, on_keep=kept.append) as wt:
            ok, parent = wt.ok, Path(wt.path).parent
        check("z2 建樹失敗 + keep → ok 為假、暫存資料夾收掉(連同標記)、on_keep 照舊叫一次、給的是 None(沒有現場可留,r3 b2 t2)",
              not ok and not parent.exists() and kept == [None],
              f"ok={ok} exists={parent.exists()} kept={kept} {list(parent.iterdir()) if parent.exists() else ''}")
    finally:
        for x in base.glob(pre + "*"):   # 只有這支測試的亂數前綴
            _ksp_sh.rmtree(x, ignore_errors=True)
        _ksp_sh.rmtree(notrepo, ignore_errors=True)


def t_situation_rule_plan_symlink_and_case():
    """[代碼審 r2 x1、b3] --plan 的包含檢查:①圖譜的 Projects/ 本身是符號連結(指到圖譜外)→ rc2、講符號連結、連結指到的那份計劃不變、沒跑殺傷力
    (原本拿解開後的 Projects 當基準,檢查照過);②--plan 的大小寫跟實際檔名不同 → 拒絕並印實際檔名:
    單元用換掉的 os.listdir 驗(任何檔系統都跑得到);指令層在大小寫不敏感的檔系統上斷言印出實際檔名,大小寫敏感的檔系統上只斷言拒絕(那裡檔本來就找不到)。
    判準來源:r2-intake 分組 6;應抓到的錯:包含檢查以 Projects 解開後的位置為準、大小寫照放(帳上路徑規格閘對不上)。"""
    import os
    m = _load_lumos_inproc()
    cat = _srl_cat()
    roots = []
    try:
        if hasattr(os, "symlink"):
            root, plan, sha = _srl_repo()
            roots.append(root)
            segs = _srl_segs(root, cat, sha)
            v = root / _KSP_V
            outside = root / "外面的Projects"
            os.rename(str(v / "Projects"), str(outside))
            os.symlink(str(outside), str(v / "Projects"))
            subprocess.run(["git", "add", "-A"], cwd=root, capture_output=True)
            subprocess.run(["git", "commit", "-qm", "Projects 換成連結"], cwd=root, capture_output=True)
            tgt = outside / "搜尋_計劃.md"
            before = tgt.read_bytes()
            r = _srl_run(root, cat, *_srl_args(segs[0]["seg"]))
            check("x1 ①Projects/ 本身是符號連結 → rc2、講 Projects/ 本身是連結(那一道的訊息)、那份計劃不變、沒跑殺傷力",
                  r.returncode == 2 and "Projects/ 本身是符號連結" in r.stderr
                  and tgt.read_bytes() == before and not _srl_kill(root), f"rc={r.returncode} {r.stderr[-300:]}")
        root, plan, sha = _srl_repo()
        roots.append(root)
        segs = _srl_segs(root, cat, sha)
        v = root / _KSP_V
        real = v / "Projects" / "Abc_計劃.md"
        real.write_bytes(plan.read_bytes())
        subprocess.run(["git", "add", "-A"], cwd=root, capture_output=True)
        subprocess.run(["git", "commit", "-qm", "大小寫計劃"], cwd=root, capture_output=True)
        before = real.read_bytes()
        insensitive = (v / "projects").exists()
        r = _srl_run(root, cat, *_srl_args(segs[0]["seg"], **{"--plan": "Projects/abc_計劃"}))
        check("b3 ②指令:--plan 大小寫跟實際檔名不同 → rc2、計劃不變、沒跑殺傷力" + ("(大小寫不敏感:印實際檔名)" if insensitive else "(大小寫敏感:找不到)"),
              r.returncode == 2 and real.read_bytes() == before and not _srl_kill(root) and (not insensitive or "Abc_計劃" in r.stderr),
              f"rc={r.returncode} {r.stderr[-300:]}")
        o_ld = m.os.listdir
        vreal = os.path.realpath(str(v))

        def fake_ld(path):
            pr = os.path.realpath(str(path))
            if pr == vreal:
                return ["Projects", "Systems"]
            if pr == os.path.join(vreal, "Projects"):
                return ["Abc_計劃.md", "搜尋_計劃.md"]
            return o_ld(path)
        m.os.listdir = fake_ld
        try:
            got = m._situation_rule_plan_path_problem(v, "Projects/abc_計劃", "Projects/abc_計劃.md", v / "Projects" / "abc_計劃.md")
            same = m._situation_rule_plan_path_problem(v, "Projects/Abc_計劃", "Projects/Abc_計劃.md", v / "Projects" / "Abc_計劃.md")
        finally:
            m.os.listdir = o_ld
        check("b3 ②單元:大小寫不同 → 拒絕並印實際檔名 Projects/Abc_計劃;★對照★ 一字不差 → None",
              got and "實際是 Projects/Abc_計劃" in got and same is None, f"{got!r} {same!r}")
    finally:
        for x in roots:
            _ksp_sh.rmtree(x, ignore_errors=True)
        _ksp_sh.rmtree(cat.parent, ignore_errors=True)


def t_situation_rule_plan_disk_spelling():
    """[代碼審 r3 a1] --plan 的大小寫核對改叫既有的 _disk_spelling(不另寫一套逐層比對):
    ①讀不到某一層目錄的檔名清單 → 拒絕、講讀不到(不當成對得上);②磁碟上的檔名是 NFD、--plan 打 NFC → 照收(只差 Unicode 寫法算同一個,
    跟 _disk_spelling 的口徑一樣);③_situation_rule_plan_path_problem 叫 _disk_spelling、模組裡不再有 _situation_rule_plan_case(語法樹)。
    檔名清單用換掉的 os.listdir 造(任何檔系統都跑得到)。判準來源:r3-intake 分組 2;應抓到的錯:另寫一套比對、讀不到目錄時照放。"""
    import ast, inspect, os, textwrap, unicodedata
    m = _load_lumos_inproc()
    v = Path(tempfile.mkdtemp(prefix="gctl-srl-ds-"))
    try:
        (v / "Projects").mkdir()
        vreal = os.path.realpath(str(v))
        o_ld = m.os.listdir
        nfd = unicodedata.normalize("NFD", "が_計劃.md")

        def ld_fail(path):
            if os.path.realpath(str(path)) == os.path.join(vreal, "Projects"):
                raise PermissionError(13, "Permission denied")
            return o_ld(path)

        def ld_nfd(path):
            if os.path.realpath(str(path)) == os.path.join(vreal, "Projects"):
                return [nfd]
            return o_ld(path)
        m.os.listdir = ld_fail
        try:
            got = m._situation_rule_plan_path_problem(v, "Projects/が_計劃", "Projects/が_計劃.md", v / "Projects" / "が_計劃.md")
        finally:
            m.os.listdir = o_ld
        check("a1 ①讀不到 Projects/ 的檔名清單 → 拒絕、講讀不到", bool(got) and "讀不到" in got, repr(got))
        m.os.listdir = ld_nfd
        try:
            got = m._situation_rule_plan_path_problem(v, "Projects/が_計劃", "Projects/が_計劃.md", v / "Projects" / "が_計劃.md")
        finally:
            m.os.listdir = o_ld
        check("a1 ②磁碟上 NFD、--plan 打 NFC → 照收", got is None, repr(got))
        tree = ast.parse(textwrap.dedent(inspect.getsource(m._situation_rule_plan_path_problem)))
        calls = {getattr(n.func, "id", "") for n in ast.walk(tree) if isinstance(n, ast.Call)}
        check("a1 ③叫 _disk_spelling、不再有 _situation_rule_plan_case", "_disk_spelling" in calls and not hasattr(m, "_situation_rule_plan_case"),
              str(calls))
    finally:
        _ksp_sh.rmtree(v, ignore_errors=True)


# ── 人裁殺傷力在真實 Android 專案跑得起來(Projects/人裁殺傷力在真實Android專案跑得起來_計劃 範圍 1 到 6;S1 到 S9)──
# 預期值都照計劃〈預期值表〉逐列手算(also 的 old/new、插入點、任務清單、摘錄),不呼叫被測函式產生。
# 測試型錄在 D-5(flatMapLatest、flatMapConcat)之外多一列 D-6(WhileSubscribed、SharingStarted.Lazily),給 S1「名稱不必是觸發字」那列用。
_SRA_D5_LINE = ("| D-5 | 只要最新一次查詢的結果 | `flatMapLatest { }` | 每一次都要做完 → `flatMapConcat { }` | flatMapLatest、flatMapConcat"
                " | 主:(無);例外:(無) | API-1 | 測 |\n")
_SRA_CATALOG = _SRL_CATALOG.replace(
    _SRA_D5_LINE,
    _SRA_D5_LINE + "| D-6 | 畫面狀態什麼時候開始收 | `stateIn(scope, WhileSubscribed(5000), x)` | 第一次訂閱後一直收 → `SharingStarted.Lazily`"
                   " | WhileSubscribed、SharingStarted.Lazily | 主:(無);例外:(無) | API-1 | 測 |\n")
_SRA_IMP = "import kotlinx.coroutines.flow.flatMapConcat"
_SRA_IMPORTS3 = ("import kotlinx.coroutines.flow.Flow\n"
                 "import kotlinx.coroutines.flow.flatMapLatest\n"
                 "import kotlinx.coroutines.flow.map\n")


def _sra_kt(header, tail=""):
    """header 之後空一行接 class;第一段在 class 的下一行(flatMapLatest { search(it) })。"""
    return header + "\n" + "class Vm(private val q: Flow<String>) {\n" + "    val a = q.flatMapLatest { search(it) }\n" + tail + "}\n"


_SRA_KT_IMP = _sra_kt("package app\n\n" + _SRA_IMPORTS3)                       # 第 8 行是 val a
_SRA_KT_PKG = _sra_kt("package app\n")                                          # 第 4 行是 val a
_SRA_KT_STR = _sra_kt("/*\n * 授權\n */\n@file:Suppress(\"X\")\npackage app\n\n" + _SRA_IMPORTS3,
                      tail='    fun t() = """\nimport foo.Bar\n"""\n')              # 第 12 行是 val a;第 14 行是字串裡的 import
_SRA_KT_D6 = ("package app\n\n"
              "import kotlinx.coroutines.flow.SharingStarted.Companion.WhileSubscribed\n"
              "import kotlinx.coroutines.flow.stateIn\n\n"
              "class Vm(private val q: Flow<String>, scope: CoroutineScope) {\n"
              "    val s = q.stateIn(scope, WhileSubscribed(5000), \"\")\n"         # 第 7 行
              "}\n")
# 假平台:被改檔用到 flatMapConcat 卻沒有它的 import 就印 Kotlin 編譯錯誤、回 1(像真的 Gradle 編譯失敗);否則照 _SRL_RUNNER 跑測試
_SRA_RUNNER = ("import os, sys\n"
               "m = sys.argv[1] if len(sys.argv) > 1 else 'test_latest'\n"
               "src = open('app/Screen.kt', encoding='utf-8').read()\n"
               "if 'flatMapConcat' in src and 'import kotlinx.coroutines.flow.flatMapConcat' not in src.split('\\n'):\n"
               "    print('e: file://' + os.getcwd() + '/app/Screen.kt:8:15 Unresolved reference: flatMapConcat')\n"
               "    sys.exit(1)\n"
               "if m == 'test_latest' and 'flatMapConcat { search' in src:\n"
               "    print(m + ' FAILED: 連續輸入收到兩次結果')\n"
               "    sys.exit(1)\n"
               "print(m + ' ok')\n")


def _sra_repo(kt, path="app/Screen.kt", runner=_SRA_RUNNER, config=None, extra=None, exe=()):
    """_srl_repo 的變形:被改檔的路徑與內容、假平台、設定、額外的 base 檔都可換;exe 裡的檔在 HEAD 提交帶執行權限
    (修改 HEAD 那個提交,改動範圍照舊是 HEAD~1..HEAD)。回 (root, 計劃檔, HEAD sha)。"""
    v = _KSP_V
    base = {f"{v}/Projects/搜尋_計劃.md": _SRL_PLAN.format(accept=_SRL_ACCEPT), f"{v}/Systems/搜尋.md": _KSP_HOME.format(code=path),
            "tests/run.py": runner, "tests/test_search.py": "def test_latest():\n    pass\n\ndef test_once():\n    pass\n", **(extra or {})}
    root = _sit_repo(base, {path: kt}, config=config or _SRL_CFG)
    for x in exe:
        (root / x).chmod(0o755)
        subprocess.run(["git", "update-index", "--chmod=+x", x], cwd=root, capture_output=True)
    if exe:
        subprocess.run(["git", "commit", "-q", "--amend", "--no-edit"], cwd=root, capture_output=True)
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
    return root, root / v / "Projects" / "搜尋_計劃.md", sha


def _sra_seg(root, cat, sha, line, path="app/Screen.kt", rng="HEAD~1..HEAD"):
    """包住第 line 行的那一段的段身分(沒有就 None)。"""
    m = _load_lumos_inproc()
    rows, _e = m._kt_decision_table(cat)
    segs = m._kt_situation_segments(root, rng, sha, table=rows)
    return next((s["seg"] for s in segs if s["file"] == path and s["start"] <= line <= s["end"]), None)


def _sra_inproc(m, root, cat, seg, row="D-5", file="app/Screen.kt", old=_SRL_OLD, new=_SRL_NEW, imports=None, diff=None, run_kill=False):
    """行程內跑 cmd_situation_rule,把交給 cmd_guard_kill 的臨時配方抓下來 → (rc, stdout, stderr, [每次呼叫的配方清單])。
    run_kill 為假時不真跑殺傷力:替身回 2、不給結果,人裁照「沒有結果」拒絕(只看配方長什麼樣)。"""
    import os, contextlib, io
    rows, _e = m._kt_decision_table(cat)
    got = []
    o_kill = m.cmd_guard_kill

    def spy(*a, **kw):
        got.append([dict(r) for r in (kw.get("recipes_override") or [])])
        return o_kill(*a, **kw) if run_kill else 2
    saved = (m._KT_DT_ROWS, m.cmd_guard_kill)
    o_env, o_cwd = dict(os.environ), os.getcwd()
    out, err = io.StringIO(), io.StringIO()
    m._KT_DT_ROWS, m.cmd_guard_kill = rows, spy
    os.environ.update({"LUMOS_TTY": "/nonexistent-tty", "LUMOS_KILL_TIMEOUT_FLOOR": "5"})
    os.chdir(root)
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = m.cmd_situation_rule(m.Env(Path(root) / _KSP_V), seg, row, "Projects/搜尋_計劃", _SRL_CLAUSE, "test_latest",
                                      file, old, new, consent="好,照這條寫回計劃", imports=imports, diff=diff)
    finally:
        os.chdir(o_cwd)
        m._KT_DT_ROWS, m.cmd_guard_kill = saved
        os.environ.clear()
        os.environ.update(o_env)
    return rc, out.getvalue(), err.getvalue(), got


def _sra_also(got):
    """抓到的唯一一條配方的 also 欄(沒有這個鍵回字串 "<沒有>")。"""
    rec = got[0][0] if len(got) == 1 and len(got[0]) == 1 else {}
    return rec.get("also", "<沒有>")


def t_situation_rule_import_flag_inserts():
    """[人裁殺傷力在真實Android專案 S1] 人裁帶 --import:臨時配方多一筆 also,old 是檔頭區最後一行 import 那一整行加換行、
    new 是那一行加換行再加補的 import 行。逐列對預期值表 S1 四列:①檔頭三行 import → 插在第三行(map)之後,端到端真跑(假平台缺 import 會
    編譯失敗):確認畫面印「補 import」那一行、治理帳 imports 欄、殺傷力帳本 note 帶補的 import;②沒有 import 只有 package → 插在 package 行之後;
    ③檔頭前有授權註解與 @file: 註記、函式裡多行字串有一行 `import foo.Bar` → 插在檔頭第三行 import 之後、不插進字串;
    ④D-6 名稱不是觸發字(SharingStarted)、檔頭只 import 了 SharingStarted.Companion.WhileSubscribed → 收下;★對照★沒給 --import → 配方沒有 also 鍵;
    ⑤檔頭區照 Kotlin 文法(多行 @file:、方括號、BOM、Tab、shebang、區塊與巢狀註解裡的 import 不當插入點也不算已有;代碼審 code-人裁殺傷力android r1 G3)。
    判準來源:計劃〈範圍〉1、〈用詞〉檔頭區與預期值表 S1 四列;應抓到的錯:取整支檔最後一行 import(會插進字串)、碰到註解就當檔頭結束、
    名稱限觸發字、沒給也帶空 also、確認畫面或帳本沒帶補的 import。"""
    m = _load_lumos_inproc()
    cat = _sit_catalog(_SRA_CATALOG)
    roots = []
    try:
        root, _plan, sha = _sra_repo(_SRA_KT_IMP)
        roots.append(root)
        seg = _sra_seg(root, cat, sha, 8)
        rc, out, err, got = _sra_inproc(m, root, cat, seg, imports=[_SRA_IMP], run_kill=True)
        check("S1 ①also 是 [map 那一行 → map 那一行加 flatMapConcat 的 import]",
              _sra_also(got) == [{"old": "import kotlinx.coroutines.flow.map\n",
                                  "new": "import kotlinx.coroutines.flow.map\nimport kotlinx.coroutines.flow.flatMapConcat\n"}], str(got))
        check("S1 ①帶對的 import 端到端 → rc0、確認畫面印「補 import」與那一行", rc == 0 and "補 import" in out and _SRA_IMP in out,
              f"rc={rc} {out[-500:]} {err[-500:]}")
        evs, kl = _srl_gov(root), _srl_kill(root)
        check("S1 ①治理帳 situation-rule 那筆 imports 欄是 [那一行]", len(evs) == 1 and evs[0].get("imports") == [_SRA_IMP], str(evs)[:500])
        check("S1 ①殺傷力帳本那筆 killed、note 帶補的 import", len(kl) == 1 and kl[0].get("verdict") == "killed"
              and _SRA_IMP in str(kl[0].get("note")), str(kl)[:500])
        rc, out, err, got = _sra_inproc(m, root, cat, seg)
        check("S1 ★對照★沒給 --import → 配方沒有 also 鍵", _sra_also(got) == "<沒有>", str(got))
        for label, kt, line, want_old in (("②只有 package 行 → 插在 package 行之後", _SRA_KT_PKG, 4, "package app\n"),
                                          ("③檔頭前有註解與 @file:、字串裡有 import foo.Bar → 插在檔頭第三行 import 之後",
                                           _SRA_KT_STR, 12, "import kotlinx.coroutines.flow.map\n")):
            root, _plan, sha = _sra_repo(kt)
            roots.append(root)
            rc, out, err, got = _sra_inproc(m, root, cat, _sra_seg(root, cat, sha, line), imports=[_SRA_IMP])
            check(f"S1 {label}", _sra_also(got) == [{"old": want_old, "new": want_old + _SRA_IMP + "\n"}], f"{got} {err[-300:]}")
        root, _plan, sha = _sra_repo(_SRA_KT_D6)
        roots.append(root)
        rc, out, err, got = _sra_inproc(m, root, cat, _sra_seg(root, cat, sha, 7), row="D-6", old="WhileSubscribed(5000)",
                                        new="SharingStarted.Lazily", imports=["import kotlinx.coroutines.flow.SharingStarted"])
        check("S1 ④名稱 SharingStarted 不是觸發字、檔頭只有 SharingStarted.Companion.WhileSubscribed → 收下、also 插在 stateIn 那行之後",
              _sra_also(got) == [{"old": "import kotlinx.coroutines.flow.stateIn\n",
                                  "new": "import kotlinx.coroutines.flow.stateIn\nimport kotlinx.coroutines.flow.SharingStarted\n"}], f"{got} {err[-300:]}")
        # ⑤檔頭區照 Kotlin 文法(代碼審 code-人裁殺傷力android r1 c2、b1、b2、t3;kotlinFile = [shebang] {fileAnnotation} packageHeader importList,
        # 註解是隱藏記號):預期的 also 照文法手算——插入點是檔頭區最後一個不在註解裡的 import 行
        imp = "import q.Q"
        for label, src, want_old in (
                ("多行 @file:OptIn(ktlint 折行)", "@file:OptIn(\n    ExperimentalCoroutinesApi::class,\n    FlowPreview::class,\n)\npackage a\nimport b.C\nclass X\n",
                 "import b.C\n"),
                ("@file:[A B] 方括號跨行", "@file:[\n    JvmName(\"K\")\n    Suppress(\"x\")\n]\npackage a\nimport b.C\nclass X\n", "import b.C\n"),
                ("@file: 字串裡有括號", "@file:Suppress(\"a(\")\npackage a\nimport b.C\nclass X\n", "import b.C\n"),
                ("檔首 BOM、有 import", "﻿package a.b\n\nimport x.Y\n\nfun f() {}\n", "import x.Y\n"),
                ("檔首 BOM、只有 package(old 帶 BOM,跟檔裡那一行一字不差)", "﻿package a.b\nfun f() {}\n", "﻿package a.b\n"),
                ("package 後接 Tab", "package\ta.b\n\nimport x.Y\n\nfun f() {}\n", "import x.Y\n"),
                ("import 後接 Tab", "package a\nimport\tx.Y\nfun f() {}\n", "import\tx.Y\n"),
                ("shebang 行", "#!/usr/bin/env kotlin\npackage a\nimport x.Y\nfun f() {}\n", "import x.Y\n"),
                ("區塊註解裡的 import 不當插入點", "package a\nimport x.Y\n/*\nimport old.Z\n*/\nclass C {}\n", "import x.Y\n"),
                ("巢狀區塊註解裡的 import 不當插入點", "package a\nimport x.Y\n/* a /* b */\nimport old.Z\n*/\nclass C {}\n", "import x.Y\n"),
                ("區塊註解裡的同名 import 不算已有", "package a\nimport x.Y\n/*\nimport old.Q\n*/\nclass C {}\n", "import x.Y\n"),
                ("行註解裡的同名 import 不算已有", "package a\nimport x.Y\n// import old.Q\nclass C {}\n", "import x.Y\n"),
                ("行尾開了區塊註解的 import 不當插入點", "package a\nimport w.V\nimport x.Y /* 開\n 收 */\nclass C {}\n", "import w.V\n"),
                ("一行一個區塊註解、後面接 import", "package a\n/* c */ import x.Y\nclass C {}\n", "/* c */ import x.Y\n")):
            got, why = m._situation_rule_imports_problem(src, "Q.foo", [imp])
            check(f"S1 ⑤檔頭區:{label} → also 插在 {want_old!r} 之後", why is None and got == [{"old": want_old, "new": want_old + imp + "\n"}],
                  f"{got} {why}")
    finally:
        for x in roots:
            _ksp_sh.rmtree(x, ignore_errors=True)
        _ksp_sh.rmtree(cat.parent, ignore_errors=True)


def t_situation_rule_import_flag_rejects():
    """[人裁殺傷力在真實Android專案 S2] --import 不合一律 rc2、殺傷力不跑、計劃與兩本帳不動。逐列對預期值表 S2:
    ①名稱 flatMapLatest 在 --new 出現、但檔頭已 import 它 → 拒絕(講已經 import);②debounce 不在 --new → 拒絕(講 --new);
    ③形狀不合:`.*`、帶 as、尾隨空白、反引號、只有一段、非 ASCII → 拒絕;④檔頭已有同一行 flatMapConcat → 拒絕;
    另依〈範圍〉1「同名不同套件、或 <套件>.* 都算已有」:⑤檔頭有 `import other.pkg.flatMapConcat` 或 `import kotlinx.coroutines.flow.*` → 拒絕;
    ⑥檔頭區既沒有 import 也沒有 package → 拒絕(沒有插入點);⑦同一行給兩次 → 拒絕;⑧同一批名稱相同套件不同 → 拒絕(r1 b3);
    ⑨名稱只是 --new 某識別字的一部分 → 拒絕(r1 c4);⑩檔頭區照 Kotlin 文法算已有(多行 @file:、BOM、多空白、; 多句、Tab as、註解後的 import;r1 G3)。
    判準來源:計劃〈範圍〉1、〈用詞〉補 import 與預期值表 S2 四列;應抓到的錯:只比同一行、不比同名或萬用字元;形狀用 search 不用 fullmatch;
    先跑殺傷力才判 --import。"""
    m = _load_lumos_inproc()
    cat = _sit_catalog(_SRA_CATALOG)
    roots = []

    def no_run(label, root, plan, before, rc, err, got, word):
        check(f"S2 {label} → rc2、講原因、殺傷力沒跑、計劃與兩本帳不動", rc == 2 and word in err and got == [] and plan.read_bytes() == before
              and not _srl_kill(root) and not _srl_gov(root), f"rc={rc} got={got} {err[-400:]}")
    try:
        root, plan, sha = _sra_repo(_SRA_KT_IMP)
        roots.append(root)
        seg = _sra_seg(root, cat, sha, 8)
        before = plan.read_bytes()
        rc, _out, err, got = _sra_inproc(m, root, cat, seg, new="flatMapConcat { search(it) }.flatMapLatest { it }",
                                        imports=["import kotlinx.coroutines.flow.flatMapLatest"])
        no_run("①檔頭已 import flatMapLatest", root, plan, before, rc, err, got, "已經 import")
        rc, _out, err, got = _sra_inproc(m, root, cat, seg, imports=["import kotlinx.coroutines.flow.debounce"])
        no_run("②debounce 不在 --new", root, plan, before, rc, err, got, "--new")
        for bad in ("import kotlinx.coroutines.flow.*", "import kotlinx.coroutines.flow.flatMapConcat as fc",
                    "import kotlinx.coroutines.flow.flatMapConcat ", "import kotlinx.coroutines.flow.`flatMapConcat`",
                    "import flatMapConcat", "import kotlinx.coroutines.flow.flatMapConcaт", " import kotlinx.coroutines.flow.flatMapConcat"):
            rc, _out, err, got = _sra_inproc(m, root, cat, seg, imports=[bad])
            no_run(f"③形狀不合 {bad!r}", root, plan, before, rc, err, got, "形狀")
        rc, _out, err, got = _sra_inproc(m, root, cat, seg, imports=[_SRA_IMP, _SRA_IMP])
        no_run("⑦同一行給兩次", root, plan, before, rc, err, got, "重複")
        for label, extra_imp, word in (("④檔頭已有同一行 flatMapConcat(多餘)", _SRA_IMP, "已經 import"),
                                       ("⑤同名不同套件 other.pkg.flatMapConcat", "import other.pkg.flatMapConcat", "已經 import"),
                                       ("⑤套件萬用字元 kotlinx.coroutines.flow.*", "import kotlinx.coroutines.flow.*", "已經 import")):
            root, plan, sha = _sra_repo(_sra_kt("package app\n\n" + _SRA_IMPORTS3 + extra_imp + "\n"))
            roots.append(root)
            before = plan.read_bytes()
            rc, _out, err, got = _sra_inproc(m, root, cat, _sra_seg(root, cat, sha, 9), imports=[_SRA_IMP])
            no_run(label, root, plan, before, rc, err, got, word)
        root, plan, sha = _sra_repo(_sra_kt("// 沒有 package 也沒有 import\n"))
        roots.append(root)
        before = plan.read_bytes()
        rc, _out, err, got = _sra_inproc(m, root, cat, _sra_seg(root, cat, sha, 4), imports=[_SRA_IMP])
        no_run("⑥檔頭區沒有 import 也沒有 package", root, plan, before, rc, err, got, "插入點")
        # ⑧同一批 --import 名稱相同、套件不同(代碼審 code-人裁殺傷力android r1 b3):Kotlin 編譯時名稱衝突,入口就擋
        root, plan, sha = _sra_repo(_SRA_KT_IMP)
        roots.append(root)
        seg = _sra_seg(root, cat, sha, 8)
        before = plan.read_bytes()
        rc, _out, err, got = _sra_inproc(m, root, cat, seg, imports=[_SRA_IMP, "import other.pkg.flatMapConcat"])
        no_run("⑧兩個 --import 名稱都是 flatMapConcat、套件不同", root, plan, before, rc, err, got, "名稱都是")
        # ⑨名稱只是 --new 某個識別字的一部分(代碼審 r1 c4):整字比對 \b名稱\b,子字串不算
        rc, _out, err, got = _sra_inproc(m, root, cat, seg, new="myflatMapConcatX { search(it) }", imports=[_SRA_IMP])
        no_run("⑨名稱只出現在 --new 的 myflatMapConcatX 裡", root, plan, before, rc, err, got, "--new")
        # 端到端那格配方檢查也可能先擋;直接問 --import 那一關,釘住整字比對本身(改成子字串會收下)
        for new_txt in ("myflatMapConcatX { search(it) }", "flatMapConcatX { it }", "x.myflatMapConcat"):
            got2, why = m._situation_rule_imports_problem(_SRA_KT_IMP, new_txt, [_SRA_IMP])
            check(f"S2 ⑨單元:--new {new_txt!r} 只含名稱的一部分 → 拒絕、講不在 --new", got2 is None and "不在 --new" in (why or ""), f"{got2} {why}")
        got2, why = m._situation_rule_imports_problem(_SRA_KT_IMP, "x.flatMapConcat { it }", [_SRA_IMP])
        check("S2 ⑨單元★對照★--new 以識別字整字出現 → 收下", why is None and bool(got2), f"{got2} {why}")
        # ⑩檔頭區照 Kotlin 文法算「已有」(r1 c2、b1、t3):多行 @file: 之後的 import、BOM 檔的 import、兩個空白、; 一行多句、as 別名都算已有
        for label, src in (("多行 @file: 之後的 import q.Q", "@file:OptIn(\n    A::class,\n)\npackage a\nimport q.Q\nclass X\n"),
                           ("檔首 BOM、import q.Q", "﻿package a\nimport q.Q\nclass X\n"),
                           ("import 後兩個空白", "package a\nimport  q.Q\nclass X\n"),
                           ("一行用 ; 寫兩句", "package a\nimport x.Y; import q.Q\nclass X\n"),
                           ("一行用 ; 寫兩句、q.Q 在前", "package a\nimport q.Q; import x.Y\nclass X\n"),
                           ("Tab 隔開的 as 別名", "package a\nimport z.W\tas\tQ\nclass X\n"),
                           ("註解之後的 import", "package a\n/* 舊的 */ import r.Q\nclass X\n")):
            got2, why = m._situation_rule_imports_problem(src, "Q.foo", ["import q.Q"])
            check(f"S2 ⑩檔頭已有 Q({label})→ 拒絕、講已經 import", got2 is None and "已經 import" in (why or ""), f"{got2} {why}")
    finally:
        for x in roots:
            _ksp_sh.rmtree(x, ignore_errors=True)
        _ksp_sh.rmtree(cat.parent, ignore_errors=True)


def _sra_kill_env(run_tpl):
    """_mk_kill_env 加一支假平台:run_cmd 由 run_tpl 給({log} 換成工作樹外的紀錄檔;每跑一次把當時的 prod.py 與分隔線附加進去),
    runner 檔另外提交。回 (root, vault, 紀錄檔)。"""
    root, v = _mk_kill_env()
    log = Path(tempfile.mkdtemp(prefix="gctl-sra-log-")) / "runs.txt"
    (root / ".lumos" / "config.json").write_text(_json_mod_dumps({"test": {"run_cmd": run_tpl.format(log=log)}}), encoding="utf-8")
    _kr_commit(root, "cfg")
    return root, v, log


def _json_mod_dumps(obj):
    import json as _j
    return _j.dumps(obj, ensure_ascii=False)


def _sra_guard(m, v, recipes, keep=False, floor="5", note_run=False):
    """行程內跑 cmd_guard_kill(臨時配方;note_run 為真時改照筆記跑)→ (rc, result_out, stdout, stderr)。"""
    import os, contextlib, io
    out = {}
    o_env = dict(os.environ)
    os.environ["LUMOS_KILL_TIMEOUT_FLOOR"] = floor
    so, se = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(so), contextlib.redirect_stderr(se):
            if note_run:
                rc = m.cmd_guard_kill(m.Env(v), "Systems/Limit", result_out=out)
            else:
                rc = m.cmd_guard_kill(m.Env(v), "Systems/Limit", recipes_override=recipes, result_out=out, keep_worktree=keep)
    finally:
        os.environ.clear()
        os.environ.update(o_env)
    return rc, out, so.getvalue(), se.getvalue()


_SRA_PROD = "LIMIT = 5\n\ndef check(n):\n    return n <= LIMIT\n"
_SRA_RUN_TPL = "python3 test_guard.py; rc=$?; cat prod.py >> {log}; echo '----' >> {log}; exit $rc"


def _sra_recipe(also=None, **kw):
    r = {"invariant": "臨時", "test": "TestLimitFive", "file": "prod.py", "old": "return n <= LIMIT", "new": "return n < LIMIT", "note": ""}
    if also is not None:
        r["also"] = also
    r.update(kw)
    return r


def t_guard_kill_also_rejects_non_import():
    """[人裁殺傷力在真實Android專案 S3] 殺傷力驗證認臨時配方的 also(連帶替換):
    ①共用小檢查 _kill_also_issue 的判法逐種:合格的(一整行 old、new 以 old 開頭、多出來的是 import 行)回空字串;
    沒有 also 回空字串;多出來是 `val x = 1`、old 不以換行結尾、old 是兩行、new 不以 old 開頭、多出來是 `import a.*`、
    多出來沒以換行結尾、兩筆、不是清單、元素不是物件都回原因;
    ②真跑 guard kill:also 多出來是 `val x = 1` → 判 error、壞法那一次沒跑(紀錄檔只有基準那一次)、保留的工作樹裡 prod.py 跟原本一樣;
    ③also 的 old 那一行在檔裡 0 次或 2 次 → error、壞法沒跑;④★對照★合格的 also(`import os.path`)→ 壞法那一次的 prod.py 是主替換加那一行 import、判 killed。
    判準來源:計劃〈範圍〉2、〈實務隱患〉只准多加 import 與預期值表 S3 列;應抓到的錯:多出來的不驗形狀、套不上時當 drifted 或照寫、套不上照跑壞法。"""
    m = _load_lumos_inproc()
    ok_also = [{"old": "LIMIT = 5\n", "new": "LIMIT = 5\nimport os.path\n"}]
    check("S3 ①合格的 also → 空字串", m._kill_also_issue({"also": ok_also}) == "", repr(m._kill_also_issue({"also": ok_also})))
    check("S3 ①沒有 also → 空字串", m._kill_also_issue({"old": "x"}) == "", "")
    bads = [("多出來是 val x = 1", [{"old": "LIMIT = 5\n", "new": "LIMIT = 5\nval x = 1\n"}]),
            ("old 不以換行結尾", [{"old": "LIMIT = 5", "new": "LIMIT = 5\nimport os.path\n"}]),
            ("old 是兩行", [{"old": "LIMIT = 5\n\n", "new": "LIMIT = 5\n\nimport os.path\n"}]),
            ("new 不以 old 開頭", [{"old": "LIMIT = 5\n", "new": "LIMIT = 6\nimport os.path\n"}]),
            ("多出來是 import a.*", [{"old": "LIMIT = 5\n", "new": "LIMIT = 5\nimport a.*\n"}]),
            ("多出來沒以換行結尾", [{"old": "LIMIT = 5\n", "new": "LIMIT = 5\nimport os.path"}]),
            ("多出來兩行、第二行不是 import", [{"old": "LIMIT = 5\n", "new": "LIMIT = 5\nimport os.path\nprint(1)\n"}]),
            ("兩筆", ok_also + ok_also), ("不是清單", ok_also[0]), ("元素不是物件", ["LIMIT = 5\n"]),
            ("old 不是字串", [{"old": 5, "new": "5\nimport os.path\n"}])]
    for label, also in bads:
        why = m._kill_also_issue({"also": also})
        check(f"S3 ①{label} → 回原因", isinstance(why, str) and bool(why), repr(why))
    root, v, log = _sra_kill_env(_SRA_RUN_TPL)
    kept = []
    try:
        rc, out, so, se = _sra_guard(m, v, [_sra_recipe(also=bads[0][1])], keep=True)
        runs = log.read_text(encoding="utf-8").split("----\n") if log.exists() else []
        kept = [ln.split("現場保留: ", 1)[1].strip() for ln in so.splitlines() if "現場保留: " in ln]
        check("S3 ②also 多 val x = 1 → 判 error、rc2", rc == 2 and [r["verdict"] for r in out.get("rows") or []] == ["error"], f"rc={rc} {out} {se[-300:]}")
        check("S3 ②壞法那一次沒跑:紀錄檔只有基準那一次(原本的 prod.py)", runs == [_SRA_PROD, ""], repr(runs))
        check("S3 ②保留的工作樹裡 prod.py 跟原本一樣(沒寫檔)", len(kept) == 1 and Path(kept[0], "prod.py").read_text(encoding="utf-8") == _SRA_PROD,
              f"{kept} {so[-300:]}")
        # 2 次那條:主替換把 return 那行換成第二行 LIMIT = 5(also 在主替換之後才套,所以對到兩行)
        for label, also, kw in (("③old 那一行在檔裡 0 次", [{"old": "NOPE = 1\n", "new": "NOPE = 1\nimport os.path\n"}], {}),
                                ("③主替換之後 old 那一行出現 2 次", ok_also, {"old": "    return n <= LIMIT", "new": "LIMIT = 5"})):
            log.unlink()
            rc, out, so, se = _sra_guard(m, v, [_sra_recipe(also=also, **kw)])
            runs = log.read_text(encoding="utf-8").split("----\n") if log.exists() else []
            check(f"S3 {label} → error、壞法沒跑", rc == 2 and [r["verdict"] for r in out.get("rows") or []] == ["error"]
                  and runs == [_SRA_PROD, ""], f"rc={rc} {out} {runs}")
        log.unlink()
        rc, out, so, se = _sra_guard(m, v, [_sra_recipe(also=ok_also)])
        runs = log.read_text(encoding="utf-8").split("----\n") if log.exists() else []
        want_mut = "LIMIT = 5\nimport os.path\n\ndef check(n):\n    return n < LIMIT\n"
        check("S3 ④★對照★合格的 also → 壞法那一次是主替換加 import 行、判 killed", [r["verdict"] for r in out.get("rows") or []] == ["killed"]
              and runs == [_SRA_PROD, want_mut, ""], f"rc={rc} {out} {runs}")
    finally:
        for k in kept:
            _ksp_sh.rmtree(Path(k).parent, ignore_errors=True)
        _ksp_sh.rmtree(root, ignore_errors=True)
        _ksp_sh.rmtree(log.parent, ignore_errors=True)


def t_guard_kill_also_only_override():
    """[人裁殺傷力在真實Android專案 S4] 筆記宣告的配方帶了 also 欄位(而且是會被判 error 的 `val x = 1`),guard kill 正常呼叫照舊跑:
    判定跟同一條不帶 also 的配方一樣是 killed,壞法那一次的 prod.py 只有主替換、沒有 also 的那一行。
    判準來源:計劃〈範圍〉2 只有臨時配方認 also 與預期值表 S4 列;應抓到的錯:筆記配方也套 also(會判 error 或多寫一行)。"""
    m = _load_lumos_inproc()
    root, v, log = _sra_kill_env(_SRA_RUN_TPL)
    try:
        verdicts = []
        for also in ([{"old": "LIMIT = 5\n", "new": "LIMIT = 5\nval x = 1\n"}], None):
            rec = _kr_recipe("prod.py", old="return n <= LIMIT", new="return n < LIMIT")
            if also is not None:
                rec["also"] = also
            (v / "Systems" / "Limit.md").write_text(_kr_note([rec]), encoding="utf-8")
            _kr_commit(root, "recipe")
            if log.exists():
                log.unlink()
            _rc, out, _so, _se = _sra_guard(m, v, None, note_run=True)
            runs = log.read_text(encoding="utf-8").split("----\n") if log.exists() else []
            verdicts.append(([r["verdict"] for r in out.get("rows") or []], runs))
        want_mut = "LIMIT = 5\n\ndef check(n):\n    return n < LIMIT\n"
        check("S4 筆記配方帶 also → 照舊 killed、壞法那一次沒有 also 的那一行", verdicts[0] == (["killed"], [_SRA_PROD, want_mut, ""]), str(verdicts[0]))
        check("S4 跟不帶 also 的同一條配方結果一樣", verdicts[0] == verdicts[1], str(verdicts))
    finally:
        _ksp_sh.rmtree(root, ignore_errors=True)
        _ksp_sh.rmtree(log.parent, ignore_errors=True)


def _sra_init(files):
    """_init_skel 的同一套做法(暫存資料夾寫檔 → _init_config_skeleton → 讀回設定),讀完刪掉暫存資料夾。"""
    import json as _j
    d = Path(tempfile.mkdtemp(prefix="gctl-sra-init-"))
    try:
        for rel, txt in files.items():
            p = d / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(txt, encoding="utf-8")
        m = _load_lumos_inproc()
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()):
            m._init_config_skeleton(d)
        return _j.loads((d / ".lumos" / "config.json").read_text(encoding="utf-8"))
    finally:
        _ksp_sh.rmtree(d, ignore_errors=True)


_SRA_AND_CMD = "./gradlew :YOUR_MODULE:testDebugUnitTest --tests '*{method}'"
_SRA_JVM_CMD = "./gradlew test --tests '*{method}'"


def t_init_android_run_cmd():
    """[人裁殺傷力在真實Android專案 S5] lumos init 的設定骨架:判斷是 Android 專案(建置檔剝完註解後有 Android 外掛宣告)時,
    kotlin-junit 與 java-junit 的 run_cmd 給 `./gradlew :YOUR_MODULE:testDebugUnitTest --tests '*{method}'`,
    _請先確認 多一句(換成測試所在模組、flavor 時任務名是 test<Flavor>DebugUnitTest、./gradlew tasks --all 看實際名稱)。逐列對預期值表 S5:
    ①app/build.gradle.kts 宣告 com.android.application;②alias(libs.plugins.android.application);③不是 Android 的 Kotlin 專案 → 照舊;
    另:④多平台骨架的 kotlin 平台一樣換;⑤Java 的 Android 專案(java-junit)一樣換;⑥Android 外掛只寫在註解裡 → 不算 Android、照舊。
    判準來源:計劃〈範圍〉3、〈用詞〉Android 專案與預期值表 S5 三列;應抓到的錯:只改單平台那條路、註解也算宣告、不是 Android 也換、說明沒提 flavor。"""
    kts_app = 'plugins {\n    id("com.android.application")\n}\n'
    kts_alias = "plugins {\n    alias(libs.plugins.android.application)\n}\n"
    kts_jvm = 'plugins {\n    kotlin("jvm")\n}\n'

    def kt_files(ext=".kt"):
        return {f"app/src/main/java/a/C{n}{ext}": "x\n" for n in range(4)}

    m_skel = _load_lumos_inproc()._SKELETON_RUN_CMD

    def note_ok(d):
        n = d.get("_請先確認", "")
        return "YOUR_MODULE" in n and "flavor" in n and "test<Flavor>DebugUnitTest" in n and "./gradlew tasks --all" in n

    for label, build in (("①com.android.application", kts_app), ("②alias(libs.plugins.android.application)", kts_alias)):
        d = _sra_init({**kt_files(), "app/build.gradle.kts": build})
        check(f"S5 {label} → run_cmd 是 YOUR_MODULE 的 testDebugUnitTest 格式、_請先確認 提到模組、flavor 與 tasks --all",
              (d.get("test") or {}).get("run_cmd") == _SRA_AND_CMD and note_ok(d), str(d)[:600])
    d = _sra_init({**kt_files(), "build.gradle.kts": kts_jvm})
    check("S5 ③不是 Android 的 Kotlin 專案 → run_cmd 照舊、_請先確認 不提 flavor",
          (d.get("test") or {}).get("run_cmd") == _SRA_JVM_CMD and "flavor" not in d.get("_請先確認", ""), str(d)[:600])
    d = _sra_init({**kt_files(), **{f"ios/V{n}.swift": "x\n" for n in range(4)}, "app/build.gradle.kts": kts_app})
    kp = (d.get("platforms") or {}).get("kotlin") or {}
    check("S5 ④多平台骨架的 kotlin 平台 → Android 格式、_請先確認 多那一句;swift 平台照舊", kp.get("run_cmd") == _SRA_AND_CMD and note_ok(d)
          and ((d.get("platforms") or {}).get("swift") or {}).get("run_cmd") == m_skel.get("swift-xctest"), str(d)[:600])
    d = _sra_init({**kt_files(".java"), "app/build.gradle": "apply plugin: 'com.android.application'\n"})
    check("S5 ⑤Java 的 Android 專案(java-junit)→ Android 格式", d.get("test_profile") == "java-junit"
          and (d.get("test") or {}).get("run_cmd") == _SRA_AND_CMD and note_ok(d), str(d)[:600])
    d = _sra_init({**kt_files(), "app/build.gradle.kts": 'plugins {\n    // id("com.android.application")\n    kotlin("jvm")\n}\n'})
    check("S5 ⑥Android 外掛只在註解裡 → 不算 Android、照舊", (d.get("test") or {}).get("run_cmd") == _SRA_JVM_CMD, str(d)[:600])


_MS_AND = 'plugins {\n    id("com.android.application")\n}\n'
_MS_JVM = 'plugins {\n    kotlin("jvm")\n}\n'


def _ms_tree(files):
    """暫存資料夾照 files 建樹 → 根(Path)。值是字串=檔案內容;None=建資料夾;("link", 目標)=符號連結。呼叫端用完自己刪(_ms_rm)。"""
    d = Path(tempfile.mkdtemp(prefix="gctl-ms-"))
    for rel, v in files.items():
        p = d / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if v is None:
            p.mkdir(exist_ok=True)
        elif isinstance(v, tuple):
            _os_mod.symlink(v[1], p)
        else:
            p.write_text(v, encoding="utf-8")
    return d


def _ms_rm(d):
    import shutil
    shutil.rmtree(d, ignore_errors=True)


def _ms_layout(files, sub=None, **kw):
    d = _ms_tree(files)
    try:
        return _load_lumos_inproc()._gradle_layout_fs(d if sub is None else d / sub, **kw)
    finally:
        _ms_rm(d)


def t_gradle_layout_fs():
    """[初始化列出模組 S1] _gradle_layout_fs:在工作目錄往下列建置根(有設定檔)、頂層建置根、各建置根的模組資料夾(有建置檔)與被截的建置根。
    逐列對預期值表 S1。應抓到的錯:巢狀的獨立建置被算成頂層或它的模組混進外層;buildSrc 被當模組;根自己被列成模組;走進略過名單、
    點開頭資料夾或符號連結;層數差一;個數上限差一、截斷沒記;設定檔是符號連結也算建置根;root 不存在時丟例外。"""
    print("t_gradle_layout_fs")
    base = {"settings.gradle.kts": "", "build.gradle.kts": "", "app/build.gradle.kts": "", "core/money/build.gradle.kts": "",
            "feature/checkout/impl/build.gradle.kts": ""}
    three = ["app", "core/money", "feature/checkout/impl"]
    r = _ms_layout(base)
    check("S1 根是建置根、三個模組(中間層沒有建置檔的不列)",
          r == {"roots": [""], "tops": [""], "modules": {"": three}, "truncated": []}, r)
    r = _ms_layout({**base, "build-logic/settings.gradle.kts": "", "build-logic/convention/build.gradle.kts": ""})
    check("S1 巢狀的獨立建置:是建置根、不是頂層,它的模組記在它自己底下",
          r["roots"] == ["", "build-logic"] and r["tops"] == [""] and r["modules"] == {"": three, "build-logic": ["convention"]}, r)
    r = _ms_layout({**base, "buildSrc/build.gradle.kts": "", "buildSrc/sub/build.gradle.kts": ""})
    check("S1 buildSrc 與它底下都不出現", r == {"roots": [""], "tops": [""], "modules": {"": three}, "truncated": []}, r)
    r = _ms_layout({"android/settings.gradle": "", "android/app/build.gradle": "", "android/lib/build.gradle": "",
                    "android/build-logic/settings.gradle": "", "android/build-logic/convention/build.gradle": "", "web/package.json": "{}"})
    check("S1 Gradle 專案在子資料夾:roots 兩個、tops 只有外層、模組各歸各的",
          r == {"roots": ["android", "android/build-logic"], "tops": ["android"],
                "modules": {"android": ["app", "lib"], "android/build-logic": ["convention"]}, "truncated": []}, r)
    r = _ms_layout({"a/build.gradle": "", "b/build.gradle": ""})
    check("S1 整棵樹沒有設定檔:模組記在空字串鍵", r == {"roots": [], "tops": [], "modules": {"": ["a", "b"]}, "truncated": []}, r)
    r = _ms_layout({"build.gradle": "", "sub/settings.gradle": "", "sub/m/build.gradle": "", "x/build.gradle": ""})
    check("S1 根只有建置檔:根自己不列成模組", r["roots"] == ["sub"] and r["tops"] == ["sub"] and r["modules"] == {"": ["x"], "sub": ["m"]}, r)
    r = _ms_layout({"settings.gradle": "", "app/build.gradle": "", "app/build/x/build.gradle": "", "node_modules/m/build.gradle": "",
                    ".hidden/build.gradle": ""})
    check("S1 不進略過名單與點開頭的資料夾", r["modules"] == {"": ["app"]}, r)
    r = _ms_layout({"settings.gradle": "", "real/build.gradle": "", "link": ("link", "real")})
    check("S1 不跟符號連結進資料夾", r["modules"] == {"": ["real"]}, r)
    r = _ms_layout({"settings.gradle": "", "other.txt": "", "sub/settings.gradle": ("link", "../other.txt"), "sub/build.gradle": ""})
    check("S1 設定檔是符號連結:不算建置根,有建置檔照樣是模組", r["roots"] == [""] and r["modules"] == {"": ["sub"]}, r)
    deep = "d1/d2/d3/d4/d5/d6"
    r = _ms_layout({"settings.gradle": "", deep + "/build.gradle": "", deep + "/d7/build.gradle": ""})
    check("S1 第 6 層看、第 7 層不走", r["modules"] == {"": [deep]}, r)
    many = {"settings.gradle": "", **{f"m{i:03d}/build.gradle": "" for i in range(200)}}
    r = _ms_layout(many)
    check("S12 正好 200 個:全列、沒有截斷", len(r["modules"][""]) == 200 and r["truncated"] == [], (len(r["modules"][""]), r["truncated"]))
    r = _ms_layout({**many, "m200/build.gradle": ""})
    check("S12 201 個:列前 200 個、記截斷", r["modules"][""] == [f"m{i:03d}" for i in range(200)] and r["truncated"] == [""],
          (len(r["modules"][""]), r["truncated"]))
    r = _ms_layout({"settings.gradle": "", **{f"r{i}/build.gradle": "" for i in range(3)}, "inc/settings.gradle": "",
                    **{f"inc/s{i}/build.gradle": "" for i in range(5)}}, max_modules=4)
    check("S1 上限各建置根各自算", len(r["modules"][""]) == 3 and r["modules"]["inc"] == ["s0", "s1", "s2", "s3"] and r["truncated"] == ["inc"], r)
    empty = {"roots": [], "tops": [], "modules": {}, "truncated": []}
    check("S1 root 不存在 → 空結果", _ms_layout({}, sub="nope") == empty)
    check("S1 root 是一般檔 → 空結果", _ms_layout({"f.txt": "x"}, sub="f.txt") == empty)
    r = _ms_layout({"settings.gradle": "", "m/build.gradle": None})
    check("S1 建置檔的名字是資料夾 → 不算模組", r["modules"] == {}, r)


def _ms_init(files, count_layout=False):
    """暫存樹跑 _init_config_skeleton → (讀回的設定或 None, 終端輸出, 設定檔原文, _gradle_layout_fs 被叫幾次)。"""
    import json as _j, contextlib, io
    d = _ms_tree(files)
    m = _load_lumos_inproc()
    calls, orig = [0], m._gradle_layout_fs

    def counting(*a, **k):
        calls[0] += 1
        return orig(*a, **k)
    try:
        if count_layout:
            m._gradle_layout_fs = counting
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            m._init_config_skeleton(d)
        p = d / ".lumos" / "config.json"
        raw = p.read_text(encoding="utf-8") if p.exists() else None
        return (_j.loads(raw) if raw is not None else None), buf.getvalue(), raw, calls[0]
    finally:
        m._gradle_layout_fs = orig
        _ms_rm(d)


def _ms_kt(pre="app/src/main/java/a/", n=4, ext=".kt"):
    return {f"{pre}C{i}{ext}": "x\n" for i in range(n)}


def t_init_android_module_skeleton():
    """[初始化列出模組 S2 S3 S4] lumos init 的設定骨架:Android 多模組列出模組資料夾(不生效的 _module_cmds_骨架 鍵、說明一句、終端一行);
    Gradle 專案在子資料夾時平台根指過去(單平台改用多平台寫法);找到不只一個時不挑、講出來;骨架載入不受新鍵影響。逐列對預期值表。
    應抓到的錯:單模組或純 JVM 的骨架變了;巢狀獨立建置的模組混進來;壞名字讓寫檔失敗或被列進去;兩個平台時說明重複;
    平台根沒傳到 Android 判斷與模組清單;候選過濾前後的個數用反;骨架鍵被載入當成真的表。"""
    print("t_init_android_module_skeleton")
    m = _load_lumos_inproc()
    CMD = m._ANDROID_SKELETON_RUN_CMD
    mods = {"settings.gradle.kts": "", "build.gradle.kts": _MS_AND, "app/build.gradle.kts": _MS_AND, "core/money/build.gradle.kts": _MS_JVM,
            "feature/checkout/impl/build.gradle.kts": _MS_JVM}
    three = ["app", "core/money", "feature/checkout/impl"]
    d, out, _, _ = _ms_init({**_ms_kt(), **mods})
    note = d.get("_請先確認", "")
    check("S2 Android 三模組:單平台、run_cmd 帶佔位字、最上層多骨架鍵(照名字排序、值都是帶佔位字那一條)",
          d.get("test_profile") == "kotlin-junit" and "platforms" not in d and d["test"]["run_cmd"] == CMD
          and list(d.get("_module_cmds_骨架", {}).items()) == [(k, CMD) for k in three], str(d)[:700])
    check("S2 說明含個數、run_cmd 的用途與表的位置", "這個專案有 3 個模組資料夾" in note and "run_cmd 是沒列進表的模組用的指令" in note
          and "test.module_cmds" in note and m._ANDROID_SKELETON_NOTE in note, note)
    check("S2 終端多一行", out.count("多模組:找到 3 個模組資料夾") == 1, out)
    one = {"settings.gradle.kts": "", "build.gradle.kts": _MS_AND, "app/build.gradle.kts": _MS_AND}
    d1, out1, _, _ = _ms_init({**_ms_kt(), **one})
    check("S2 只有一個模組:沒有骨架鍵、沒有那一行、鍵與說明結尾跟原本相同",
          list(d1) == ["_請先確認", "_推測", "test_profile", "symbol_profile", "test"] and d1["test"] == {"run_cmd": CMD}
          and d1["_請先確認"].endswith(m._ANDROID_SKELETON_NOTE) and "多模組" not in out1, (str(d1)[:500], out1))
    dj, outj, _, _ = _ms_init({**_ms_kt("a/src/main/kotlin/"), "settings.gradle.kts": "", "a/build.gradle.kts": _MS_JVM, "b/build.gradle.kts": _MS_JVM})
    check("S2 純 JVM 多模組:不列", dj["test"]["run_cmd"] == "./gradlew test --tests '*{method}'" and "_module_cmds_骨架" not in dj
          and "模組資料夾" not in dj["_請先確認"] and "多模組" not in outj, str(dj)[:500])
    d, _, _, _ = _ms_init({**_ms_kt(), **mods, "build-logic/settings.gradle.kts": "", "build-logic/convention/build.gradle.kts": _MS_JVM})
    check("S2 巢狀獨立建置的模組不進骨架", list(d.get("_module_cmds_骨架", {})) == three, str(d.get("_module_cmds_骨架")))
    and2 = {"settings.gradle.kts": "", "build.gradle.kts": _MS_AND, "app/build.gradle.kts": _MS_AND, "lib/build.gradle.kts": _MS_AND}
    d, out, _, _ = _ms_init({**_ms_kt(), **{f"web/src/V{i}.ts": "x\n" for i in range(4)}, **and2})
    kp = (d.get("platforms") or {}).get("kotlin") or {}
    check("S2 多平台寫法:骨架鍵放平台段裡、最上層沒有、說明寫平台段的位置",
          list(kp.get("_module_cmds_骨架", {})) == ["app", "lib"] and "_module_cmds_骨架" not in d
          and "platforms.kotlin.module_cmds" in d["_請先確認"], str(d)[:800])
    d, out, _, _ = _ms_init({**_ms_kt(n=6), **_ms_kt("app/src/main/java/b/", n=4, ext=".java"), **and2})
    ps = d.get("platforms") or {}
    check("S2 Kotlin 加 Java:兩個平台段各一份相同的骨架、說明與終端各只一次",
          set(ps) == {"kotlin", "java"} and ps["kotlin"].get("_module_cmds_骨架") == ps["java"].get("_module_cmds_骨架") == {"app": CMD, "lib": CMD}
          and d["_請先確認"].count("這個專案有 2 個模組資料夾") == 1 and "platforms.kotlin.module_cmds" in d["_請先確認"]
          and "platforms.java.module_cmds" in d["_請先確認"] and out.count("多模組:") == 1, (str(d)[:900], out))
    big = {"settings.gradle.kts": "", "build.gradle.kts": _MS_AND, **{f"m{i:03d}/build.gradle.kts": _MS_JVM for i in range(201)}}
    d, _, _, _ = _ms_init({**_ms_kt("m000/src/main/java/a/"), **big})
    check("S2 201 個模組:列 200 個、說明改講只看了前 200 個", len(d.get("_module_cmds_骨架", {})) == 200
          and "超過 200 個,只看了照名字排序的前 200 個" in d["_請先確認"] and "這個專案有" not in d["_請先確認"], d["_請先確認"])
    d, out, _, _ = _ms_init({**_ms_kt(), **mods, "we*ird/build.gradle.kts": _MS_JVM, "a:b/build.gradle.kts": _MS_JVM})
    check("S2 壞名字的資料夾不列、說明講另有幾個、寫檔不失敗", list(d.get("_module_cmds_骨架", {})) == three
          and "這個專案有 3 個模組資料夾" in d["_請先確認"] and "另有 2 個資料夾的名字含模組指令表不收的字元,沒列" in d["_請先確認"], d["_請先確認"])
    keep = '{"test_profile": "kotlin-junit"}\n'
    d, out, raw, _ = _ms_init({**_ms_kt(), **mods, ".lumos/config.json": keep})
    check("S2 已有設定檔:內容不變、不印多模組那一行", raw == keep and "多模組" not in out, (raw, out))
    d, out, _, n = _ms_init({**{f"src/m{i}.py": "x\n" for i in range(4)}, "a/build.gradle": "", "b/build.gradle": "", "settings.gradle": ""},
                            count_layout=True)
    check("S2 Python 專案:不走訪 Gradle 樹、骨架沒有新東西", n == 0 and d.get("test_profile") == "python"
          and "_module_cmds_骨架" not in d and "Gradle" not in d["_請先確認"], (n, str(d)[:400]))

    # S3 平台根
    sub = {"android/settings.gradle.kts": "", "android/app/build.gradle.kts": _MS_AND, "android/lib/build.gradle.kts": _MS_JVM}
    d, out, _, _ = _ms_init({**_ms_kt("android/app/src/main/java/a/"), **sub})
    kp = (d.get("platforms") or {}).get("kotlin") or {}
    check("S3 Gradle 專案在 android/:改用多平台寫法、root 指過去、Android 判斷與模組清單都看平台根",
          d.get("default_platform") == "kotlin" and list(d["platforms"]) == ["kotlin"] and kp.get("profile") == "kotlin-junit"
          and kp.get("root") == "android" and kp.get("run_cmd") == CMD and "Gradle 專案在 android" in kp.get("_推測", "")
          and list(kp.get("_module_cmds_骨架", {})) == ["app", "lib"] and d.get("symbol_profile") and "test" not in d, str(d)[:900])
    d2, _, _, _ = _ms_init({**_ms_kt("android/app/src/main/java/a/"), **sub, "android/build-logic/settings.gradle.kts": "",
                            "android/build-logic/convention/build.gradle.kts": _MS_JVM})
    check("S3 平台根底下還有巢狀獨立建置:結果相同、不說找到兩個", d2["platforms"] == d["platforms"] and "往下找到" not in d2["_請先確認"], str(d2)[:900])
    deep = {"apps/mobile/android/settings.gradle": "", "apps/mobile/android/app/build.gradle": "apply plugin: 'com.android.application'\n"}
    kt_ts = {**_ms_kt("apps/mobile/android/app/src/main/java/a/"), **{f"web/src/V{i}.ts": "x\n" for i in range(4)}}
    d, _, _, _ = _ms_init({**kt_ts, **deep})
    ps = d.get("platforms") or {}
    check("S3 多平台、Gradle 專案在第三層:kotlin 的 root 指過去、指令帶佔位字;別的平台 root 照舊",
          ps.get("kotlin", {}).get("root") == "apps/mobile/android" and ps["kotlin"].get("run_cmd") == CMD
          and "_module_cmds_骨架" not in ps["kotlin"] and all(v.get("root") == "." for k, v in ps.items() if k != "kotlin") and len(ps) == 2, str(d)[:900])
    d, _, _, _ = _ms_init({**kt_ts, **deep, "apps/mobile/android/f/g/h/i/x/build.gradle": "", "apps/mobile/android/lib/build.gradle": ""})
    check("S3 層數從平台根起算", list(d["platforms"]["kotlin"].get("_module_cmds_骨架", {})) == ["app", "f/g/h/i/x", "lib"],
          str(d["platforms"]["kotlin"])[:500])
    d, _, _, _ = _ms_init({**_ms_kt("android/app/src/main/java/a/", n=6), **_ms_kt("android/app/src/main/java/b/", n=4, ext=".java"), **sub})
    ps = d.get("platforms") or {}
    check("S3 Kotlin 加 Java:兩個平台用同一個平台根", ps.get("kotlin", {}).get("root") == "android" and ps.get("java", {}).get("root") == "android", str(d)[:700])
    two = {"a/settings.gradle": "", "a/app/build.gradle": _MS_AND, "b/settings.gradle": "", "b/app/build.gradle": _MS_AND}
    d, out, _, _ = _ms_init({**_ms_kt("a/app/src/main/java/a/"), **two})
    check("S3 兩個 Gradle 專案:不挑(單平台、平台根是專案根)、說明列候選、終端多一行",
          "platforms" not in d and "往下找到 2 個 Gradle 專案(a、b)" in d["_請先確認"]
          and out.count("找到 2 個 Gradle 專案,沒有替你挑平台根") == 1, (str(d)[:600], out))
    nine = {f"r{i}/settings.gradle": "" for i in range(1, 10)}
    d, _, _, _ = _ms_init({**_ms_kt("r1/src/main/java/a/"), **nine})
    n9 = d["_請先確認"]
    check("S3 九個:列前八個加總數", all(f"r{i}" in n9 for i in range(1, 9)) and " 等 9 個" in n9 and "r9" not in n9, n9)
    d, out, _, _ = _ms_init({**_ms_kt("android/src/main/java/a/"), "android/settings.gradle": "", "we*ird/settings.gradle": ""})
    check("S3 一個好名字加一個壞名字:用好的那個、不說找到兩個",
          (d.get("platforms") or {}).get("kotlin", {}).get("root") == "android" and "往下找到" not in d["_請先確認"], str(d)[:600])
    d, out, _, _ = _ms_init({**_ms_kt("src/main/java/a/"), "we*ird/settings.gradle": ""})
    check("S3 唯一的候選名字不能用:不挑、照樣講找到一個", "platforms" not in d and "往下找到 1 個 Gradle 專案" in d["_請先確認"], str(d)[:600])
    d, out, _, _ = _ms_init(_ms_kt("src/main/java/a/"))
    check("S3 整個專案沒有 Gradle 檔:跟原本相同", list(d) == ["_請先確認", "_推測", "test_profile", "symbol_profile", "test"]
          and d["test"] == {"run_cmd": "./gradlew test --tests '*{method}'"} and "Gradle 專案" not in d["_請先確認"] and "⚠ 找到" not in out, str(d)[:500])
    d, _, _, _ = _ms_init({**_ms_kt("src/main/java/a/"), "build.gradle": _MS_JVM, "sub/settings.gradle": ""})
    check("S3 根自己有建置檔:不看底下", "platforms" not in d and "往下找到" not in d["_請先確認"], str(d)[:500])
    d, _, _, _ = _ms_init({**_ms_kt(), "settings.gradle.kts": "", "app/build.gradle.kts": _MS_AND})
    check("S3 根有設定檔、一個模組:單平台", "platforms" not in d and d["test"] == {"run_cmd": CMD}, str(d)[:500])

    # S4 載入
    import json as _j, contextlib, io
    for label, files, key in (("單平台", {**_ms_kt(), **mods}, None), ("多平台 root 在 android", {**_ms_kt("android/app/src/main/java/a/"), **sub}, "kotlin")):
        root = _ms_tree(files)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                m._init_config_skeleton(root)
            p = root / ".lumos" / "config.json"
            cfg = _j.loads(p.read_text(encoding="utf-8"))
            with contextlib.redirect_stderr(io.StringIO()):
                a = m.load_platforms(root)
            holder = cfg if key is None else cfg["platforms"][key]
            had = holder.pop("_module_cmds_骨架", None)
            p.write_text(_j.dumps(cfg, ensure_ascii=False), encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()):
                b = m.load_platforms(root)
            plat = a["default_platform"]
            check(f"S4 {label}:骨架鍵在不在,載入結果相同、沒有表也沒有表錯", had is not None and a == b and "derived" not in a
                  and "module_cmds" not in a["platforms"][plat] and "module_cmds_error" not in a["platforms"][plat], str(a)[:500])
            if key:
                check("S4 多平台:平台根是專案根接上 android", a["multiplatform"] is True
                      and Path(a["platforms"][plat]["root"]) == (root / "android").resolve(), str(a["platforms"][plat]["root"]))
        finally:
            _ms_rm(root)


def _as_lines(cfg, files, raw_cfg=None, links=()):
    """暫存樹加設定檔 → _doctor_android_setup_lines 的回傳。cfg 是物件(寫成 JSON)或 None(不寫);raw_cfg 給了就原樣寫。"""
    import json as _j, contextlib, io
    d = _ms_tree(files)
    try:
        if raw_cfg is not None or cfg is not None:
            (d / ".lumos").mkdir(exist_ok=True)
            (d / ".lumos" / "config.json").write_text(raw_cfg if raw_cfg is not None else _j.dumps(cfg, ensure_ascii=False), encoding="utf-8")
        with contextlib.redirect_stderr(io.StringIO()):
            return _load_lumos_inproc()._doctor_android_setup_lines(d)
    finally:
        _ms_rm(d)


def t_doctor_android_setup():
    """[初始化列出模組 S5 S6] 健檢「Android 測試設定」段:表有錯、佔位字沒換、平台根沒有 gradlew、多個有單元測試的模組沒列進表;
    不適用與設定讀不了分開講;只提醒、不算進問題數;段裡出例外看得到。逐列對預期值表。
    應抓到的錯:壞設定被講成不適用;沒宣告測試平台的設定被講成寫錯;會換位置的指令被誤報;候選路徑少了平台根;只搬一列表就報平安;
    沒有 run_cmd 還叫人列表;testFixtures 被當成測試;行的順序、截長、清控制字元。"""
    print("t_doctor_android_setup")
    m = _load_lumos_inproc()
    FULL = "./gradlew :app:testDebugUnitTest --tests '*{method}'"
    PH = m._ANDROID_SKELETON_RUN_CMD
    single = lambda cmd, **t: {"test_profile": "kotlin-junit", "test": {"run_cmd": cmd, **t}}
    multi = lambda **spec: {"default_platform": "kotlin", "platforms": {"kotlin": {"profile": "kotlin-junit", **spec}}}
    root1 = {"settings.gradle": "", "build.gradle": _MS_AND, "gradlew": "", "app/build.gradle": _MS_AND}

    d = _ms_tree({})
    check("S5 repo_root 是 None → 不適用", m._doctor_android_setup_lines(None) is None)
    _ms_rm(d)
    check("S5 沒有設定檔 → 不適用", _as_lines(None, root1) is None)
    check("S5 C# 單平台 → 不適用", _as_lines({"test_profile": "csharp-xunit", "test": {"run_cmd": "dotnet test"}}, {}) is None)
    check("S5 設定檔是 {} → 不適用", _as_lines({}, root1) is None)
    check("S5 只放別的設定 → 不適用", _as_lines({"symbol_profile": "x"}, root1) is None)
    blank = {"_說明": "x", "test_profile": "", "symbol_profile": "", "test": {"run_cmd": ""}}   # init 偵測不到技術棧時產的空白骨架
    check("S5 init 的空白骨架(test_profile 是空字串) → 不適用、不叫寫錯", _as_lines(blank, root1) is None, _as_lines(blank, root1))
    r = _as_lines({"test_profile": "  "}, root1)
    check("S5 test_profile 只有空白 → 宣告不成立(跟載入一致:載入把空白當不認得的名字警告)", r is not None and len(r) == 1 and "宣告不成立" in r[0], r)
    check("S5 platforms 是空物件 → 不適用", _as_lines({"platforms": {}}, root1) is None, _as_lines({"platforms": {}}, root1))
    check("S5 test_profile 是 null → 不適用", _as_lines({"test_profile": None}, root1) is None, _as_lines({"test_profile": None}, root1))
    r = _as_lines({"test_profile": "kotln-junit"}, root1)
    check("S5 test_profile 打錯字 → 還是宣告不成立那一行(空字串放寬不波及)", r is not None and len(r) == 1 and "宣告不成立" in r[0], r)
    check("S5 兩個 C# 平台缺預設平台 → 不適用(不去載入)",
          _as_lines({"platforms": {"a": {"profile": "csharp-xunit"}, "b": {"profile": "csharp-xunit"}}}, {}) is None)
    check("S5 壞 JSON → 設定讀不了", _as_lines(None, root1, raw_cfg="{bad") == ["設定讀不了(JSONDecodeError),這段沒查"], _as_lines(None, root1, raw_cfg="{bad"))
    r = _as_lines({"test_profile": ["kotlin-junit"]}, root1)
    check("S5 test_profile 寫成清單 → 設定讀不了(TypeError)", r == ["設定讀不了(TypeError),這段沒查"], r)
    for label, raw in (("profile 名字不認得", '{"test_profile": "kotlin"}'), ("最外層是清單", "[]"), ("platforms 寫成清單", '{"platforms": ["x"]}'),
                       ("test_profile 寫成數字", '{"test_profile": 123}')):
        r = _as_lines(None, root1, raw_cfg=raw)
        check(f"S5 {label} → 宣告不成立", isinstance(r, list) and len(r) == 1 and "測試平台宣告不成立" in r[0], r)
    r = _as_lines(multi(root=5, run_cmd=FULL), root1)
    check("S5 root 寫成數字 → 設定讀不了(TypeError)", r == ["設定讀不了(TypeError),這段沒查"], r)
    r = _as_lines({"platforms": {"kotlin": {"profile": "kotlin-junit", "run_cmd": FULL}, "web": {"profile": "playwright", "run_cmd": "x"}}}, root1)
    check("S5 Kotlin 加另一個平台缺預設平台 → 設定讀不了(ValueError)", r == ["設定讀不了(ValueError),這段沒查"], r)

    r = _as_lines(single(PH), root1)
    check("S5 a:run_cmd 還留著佔位字", len(r) == 1 and "run_cmd 還留著 YOUR_MODULE 佔位" in r[0] and "通常是 app 那個模組的" in r[0]
          and "test.run_cmd" in r[0], r)
    four = {"settings.gradle": "", "build.gradle": _MS_AND, "gradlew": "", **{f"{k}/build.gradle": _MS_JVM for k in ("app", "core/money", "feature/checkout/impl", "lib")}}
    table = {"app": FULL, "core/money": PH, "feature/checkout/impl": PH, "lib": PH}
    r = _as_lines(single(FULL, module_cmds=table), four)
    check("S5 a:表有三列還留著佔位字", len(r) == 1 and "module_cmds 有 3 列還留著 YOUR_MODULE 佔位" in r[0]
          and all(k in r[0] for k in ("core/money", "feature/checkout/impl", "lib")), r)
    r = _as_lines(single(PH, module_cmds=table), four)
    check("S5 a:兩種各一行、run_cmd 那一行在前", len(r) == 2 and "run_cmd 還留著" in r[0] and "module_cmds 有 3 列" in r[1], r)
    three_t = {"settings.gradle": "", "build.gradle": _MS_AND, **{f"{k}/build.gradle": _MS_AND for k in ("app", "core/money", "feature/checkout/impl")},
               "app/src/test": None, "core/money/src/test": None, "feature/checkout/impl/src/testDebug": None}
    for label, spec in (("沒寫", {}), ("寫成 123", {"run_cmd": 123}), ("寫成清單", {"run_cmd": ["YOUR_MODULE"]})):
        r = _as_lines(multi(**spec), three_t)
        check(f"S5 run_cmd {label} → 空清單(a 前半、b、c 都不判)", r == [], r)
    c_proj = {**three_t, "gradlew": ""}
    r = _as_lines(single(FULL, module_cmds={":core:money": FULL}), c_proj)
    why = m._module_cmds_error_why
    check("S5 表有錯:用共用的那一句、含載入時的錯、不判 c", len(r) == 1 and "module_cmds 有錯" in r[0] and "含冒號" in r[0]
          and r[0].startswith("模組指令表:") and "沒列進 module_cmds" not in r[0], r)

    nog = {"android/settings.gradle": "", "app/build.gradle": _MS_AND}
    r = _as_lines(single(FULL), nog)
    check("S5 b 單平台:根沒有 gradlew、底下有 Gradle 專案", len(r) == 1 and "以 ./gradlew 開頭" in r[0] and "沒有 gradlew" in r[0]
          and "往下找到的 Gradle 專案:android" in r[0] and "改用多平台寫法" in r[0], r)
    import json as _jj, contextlib as _cl, io as _io
    d = _ms_tree({**nog, ".lumos/config.json": _jj.dumps(single(FULL))})
    ln = d.parent / (d.name + "-ln")
    try:
        _os_mod.symlink(d, ln)
        with _cl.redirect_stderr(_io.StringIO()):
            r = m._doctor_android_setup_lines(ln)
    finally:
        if ln.is_symlink():
            ln.unlink()
        _ms_rm(d)
    check("S5 b 單平台、從符號連結路徑進 repo:平台根照樣印成相對的 .、不印成絕對路徑",
          r is not None and len(r) == 1 and "平台根 . 底下沒有 gradlew" in r[0] and str(ln) not in r[0], r)
    r = _as_lines(multi(root=".", run_cmd=FULL), nog)
    check("S5 b 多平台:點名 root 的設定鍵", len(r) == 1 and "把 platforms.kotlin.root 指過去" in r[0], r)
    r = _as_lines(multi(root="android", run_cmd=FULL), {**nog, "android/gradlew": ""})
    check("S5 b 不成立:平台根有 gradlew", r == [], r)
    r = _as_lines(single(FULL), {"settings.gradle": "", "real": "", "gradlew": ("link", "real")})
    r2 = _as_lines(single(FULL), {"settings.gradle": "", "gradlew": ("link", "gone")})
    check("S5 b:gradlew 是符號連結(指到存在或不存在的檔)都算有", r == [] and r2 == [], (r, r2))
    for cmd in ("cd android && ./gradlew :app:testDebugUnitTest --tests '*{method}'", "./android/gradlew -p android :app:testDebugUnitTest --tests '*{method}'",
                "gradlew -p android test --tests '*{method}'", "mvn -q test -Dtest={method}"):
        r = _as_lines(single(cmd), nog)
        check(f"S5 b:會換位置或不是 ./gradlew 的指令不判({cmd[:24]})", r == [], r)
    r = _as_lines(multi(root="nowhere", run_cmd=FULL), nog)
    check("S5 b:平台根資料夾不存在不判", r == [], r)
    for root_s in ("apps", "./apps/"):
        r = _as_lines(multi(root=root_s, run_cmd=FULL), {"apps/android/settings.gradle": "", "apps/x.txt": ""})
        check(f"S5 b:候選寫成從 repo 根算起的路徑(root 寫 {root_s})", len(r) == 1 and "往下找到的 Gradle 專案:apps/android" in r[0], r)
    for cmd in ("./gradlew", "./gradlew\t:app:testDebugUnitTest"):
        r = _as_lines(single(cmd), nog)
        check(f"S5 b:正好是 ./gradlew 或接 tab 也判({cmd!r})", len(r) == 1 and "沒有 gradlew" in r[0], r)
    r = _as_lines(multi(root=".", run_cmd=FULL), {"settings.gradle": "", "app/build.gradle": _MS_JVM})
    check("S5 b:平台根自己是 Gradle 專案只少 gradlew → 不說往下找到", len(r) == 1 and "沒有 gradlew" in r[0]
          and "platforms.kotlin.root 要指到有 gradlew 的資料夾" in r[0] and "往下找到的 Gradle 專案" not in r[0], r)

    r = _as_lines(single(FULL), c_proj)
    check("S5 c:三個有單元測試資料夾的模組都沒列", len(r) == 1 and "有 3 個有單元測試資料夾的模組沒列進 module_cmds" in r[0]
          and all(k in r[0] for k in ("app", "core/money", "feature/checkout/impl")), r)
    only_app = {"settings.gradle": "", "build.gradle": _MS_AND, "gradlew": "",
                **{f"{k}/build.gradle": _MS_AND for k in ("app", "core/money", "feature/checkout/impl")}, "app/src/test": None,
                **{f"core/money/src/{n}": None for n in ("main", "androidTest", "testFixtures", "testFixturesDebug", "integrationTest")},
                "feature/checkout/impl/src/main": None}
    r = _as_lines(single(FULL), only_app)
    check("S5 c:只有一個模組有單元測試資料夾(testFixtures、integrationTest、androidTest 不算)→ 不印", r == [], r)
    r = _as_lines(single(FULL, module_cmds={"core/money": FULL}), c_proj)
    check("S5 c:只搬一列時其餘兩個照樣點名", len(r) == 1 and "有 2 個有單元測試資料夾的模組沒列進 module_cmds" in r[0]
          and "app" in r[0] and "feature/checkout/impl" in r[0], r)
    r = _as_lines(single(FULL, module_cmds={"core/money": FULL, "feature/checkout/impl": FULL}), c_proj)
    check("S5 c:只剩一個沒列 → 不印", r == [], r)
    jvm3 = {k: (_MS_JVM if isinstance(v, str) and v == _MS_AND else v) for k, v in c_proj.items()}
    r = _as_lines(single("./gradlew test --tests '*{method}'"), jvm3)
    check("S5 c:純 JVM → 不印", r == [], r)
    both = {"default_platform": "kotlin", "platforms": {"kotlin": {"profile": "kotlin-junit", "run_cmd": PH}, "java": {"profile": "java-junit", "run_cmd": PH}}}
    r = _as_lines(both, c_proj)
    check("S5 行的順序:先種類再平台名", len(r) == 4 and "平台 java 的 run_cmd" in r[0] and "平台 kotlin 的 run_cmd" in r[1]
          and "平台 java 有 3 個" in r[2] and "平台 kotlin 有 3 個" in r[3], r)
    r = _as_lines(single(FULL), three_t)
    check("S5 b 成立時同一個平台不再判 c", len(r) == 1 and "沒有 gradlew" in r[0] and "沒列進 module_cmds" not in r[0], r)
    r = _as_lines({"default_platform": "kotlin", "platforms": {"kotlin": {"profile": "kotlin-junit", "run_cmd": PH},
                                                               "java": {"profile": "java-junit", "run_cmd": FULL, "module_cmds": {":x": FULL}}}}, c_proj)
    check("S5 行的順序:表有錯排在佔位字前面", len(r) == 3 and r[0].startswith("模組指令表:") and "平台 java" in r[0]
          and "平台 kotlin 的 run_cmd 還留著" in r[1] and "平台 kotlin 有 3 個" in r[2], r)
    two_roots = {"x/settings.gradle": "", "x/build.gradle": _MS_AND, "x/gradlew": "", "x/app/build.gradle": _MS_AND, "x/app/src/test": None,
                 "x/lib/build.gradle": _MS_AND, "x/lib/src/test": None, "y/settings.gradle": "", "y/app/build.gradle": _MS_AND}
    r = _as_lines({"default_platform": "a1", "platforms": {"a1": {"profile": "kotlin-junit", "root": "x", "run_cmd": FULL},
                                                           "b1": {"profile": "java-junit", "root": "y", "run_cmd": FULL}}}, two_roots)
    check("S5 行的順序:沒有 gradlew 排在沒列進表前面(平台名的順序相反)", len(r) == 2 and "平台 b1 的 run_cmd 以 ./gradlew 開頭" in r[0]
          and "平台 a1 有 2 個" in r[1], r)
    r = _as_lines({"default_platform": "k\x1b[31m", "platforms": {"k\x1b[31m": {"profile": "kotlin-junit", "run_cmd": PH}}}, root1)
    check("S5 平台名的控制字元不會印出來", len(r) == 1 and "\x1b" not in r[0], r)
    longk = "/".join(c * 100 for c in "mnop")   # 單一資料夾名有長度上限,用四層湊出 400 多字的鍵
    r = _as_lines(single(FULL, module_cmds={longk: PH}), {"settings.gradle": "", "build.gradle": _MS_AND, "gradlew": "", longk + "/build.gradle": _MS_JVM})
    check("S5 每一行截長(結尾是省略號、長度是上限加一)", len(r) == 1 and "module_cmds 有 1 列" in r[0] and r[0].endswith("…")
          and len(r[0]) == m._DOCTOR_LINE_MAX + 1, (len(r), [len(x) for x in r], str(r)[:300]))

    # S6 整支健檢
    import io, contextlib, json as _j

    def doctor(kg):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            rc = m.run_doctor(m.Env(kg), False, False)
        out = buf.getvalue()
        sec = out[out.find("[S23]"):] if "[S23]" in out else ""
        return rc, out, (sec[:sec.find("\n[", 1)] if "\n[" in sec[1:] else sec)

    repo, kg = _mk_spec_gate_repo(mkvault().parent.parent / "as23")
    for rel, v in c_proj.items():
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if v is None:
            p.mkdir(exist_ok=True)
        else:
            p.write_text(v, encoding="utf-8")
    cfgp = repo / ".lumos" / "config.json"
    cfgp.write_text(_j.dumps(single(FULL)), encoding="utf-8")
    rc1, out1, sec1 = doctor(kg)
    check("S6 健檢有 S23 段與 c 那一行", "Android 測試設定" in sec1 and "有 3 個有單元測試資料夾的模組沒列進 module_cmds" in sec1, out1[-1500:])
    cfgp.write_text(_j.dumps(single(FULL, module_cmds={"core/money": FULL, "feature/checkout/impl": FULL})), encoding="utf-8")
    rc2, out2, sec2 = doctor(kg)
    check("S6 設定寫好之後這一段印綠勾、判定與離開碼跟有提醒時相同", "沒有看到常見的漏寫" in sec2 and rc1 == rc2, (rc1, rc2, sec2))
    check("S6 S23 排在 S22 之後、S8 之前", 0 <= out1.find("[S22]") < out1.find("[S23]") < out1.find("[S8]"), out1[-600:])
    orig = m._doctor_android_setup_lines

    def boom(_root):
        raise RuntimeError("boom")
    try:
        m._doctor_android_setup_lines = boom
        rc3, out3, sec3 = doctor(kg)
    finally:
        m._doctor_android_setup_lines = orig
    check("S6 段裡出例外:印例外類別與沒查完、不印綠勾、健檢照常跑完", "RuntimeError" in sec3 and "這段跑到一半出錯" in sec3
          and "沒有看到常見的漏寫" not in sec3 and rc3 == rc1 and "[S8]" in out3, (rc3, sec3))
    cfgp.write_text(_j.dumps({"test_profile": "csharp-xunit"}), encoding="utf-8")
    _, _, sec4 = doctor(kg)
    check("S6 沒有 Kotlin、Java 平台:印不適用", "不適用(沒有宣告 Kotlin、Java 的測試平台)" in sec4, sec4)


_SRA_GRADLEW = "#!/bin/sh\necho 'BUILD SUCCESSFUL in 1s'\nexit 0\n"
_SRA_BUILD_ANDLIB = 'plugins {\n    id("com.android.library")\n}\n'
_SRA_BUILD_ANDAPP = 'plugins {\n    id("com.android.application")\n}\n'
_SRA_BUILD_JVM = 'plugins {\n    kotlin("jvm")\n}\n'
_SRA_FEAT = "feature/search/src/main/kotlin/app/Screen.kt"


def _sra_android_repo(run_cmd, multi=True, plat_root=".", android=True, profile="kotlin-junit"):
    """Android 版面的人裁 repo:平台根(plat_root)底下 settings、app(Android 應用)、feature/search(Android 函式庫,被改檔在這裡)、
    core/domain(純 JVM)各一支建置檔;android=False 時三支都是純 JVM。假 gradlew 一律回成功。回 (root, 計劃檔, sha, 被改檔路徑)。"""
    pre = "" if plat_root == "." else plat_root + "/"
    builds = {f"{pre}settings.gradle.kts": 'include(":app", ":feature:search", ":core:domain")\n',
              f"{pre}app/build.gradle.kts": _SRA_BUILD_ANDAPP if android else _SRA_BUILD_JVM,
              f"{pre}feature/search/build.gradle.kts": _SRA_BUILD_ANDLIB if android else _SRA_BUILD_JVM,
              f"{pre}core/domain/build.gradle.kts": _SRA_BUILD_JVM, "gradlew": _SRA_GRADLEW}
    cfg = ({"default_platform": "kotlin", "platforms": {"kotlin": {"profile": profile, "root": plat_root, "run_cmd": run_cmd}}} if multi
           else {"test_profile": profile, "test": {"run_cmd": run_cmd}})
    path = pre + _SRA_FEAT
    root, plan, sha = _sra_repo(_SRL_KT, path=path, config=cfg, extra=builds, exe=("gradlew",))
    return root, plan, sha, path


def t_situation_rule_android_run_cmd_check():
    """[人裁殺傷力在真實Android專案 S6] 預設平台 profile 是 kotlin-junit 或 java-junit、run_cmd 的任務清單有擋下的 test 任務或含 YOUR_MODULE 時,
    人裁在跑殺傷力之前拒絕(rc2、殺傷力帳本沒寫),印要改的設定鍵、正確格式、模組候選、flavor 與 tasks --all 提示。逐列對預期值表 S6:
    ①多平台鍵 kotlin(看 profile 名)、`./gradlew test`、--file 在 feature/search → 拒絕、印 platforms.kotlin.run_cmd 與候選 :feature:search;
    ②單平台 `./gradlew clean test` → 拒絕、印 test.run_cmd;③沒改的 YOUR_MODULE → 拒絕;④`:app:testDevDebugUnitTest` → 不擋、照跑殺傷力;
    ⑤`:core:domain:test`(純 JVM 模組)→ 不擋;⑥平台根是 android → 拒絕、格式不加 cd、講在平台根執行(代碼審 code-人裁殺傷力android r1 g1:
    殺傷力與合約測試閘都在平台根跑,同一條 run_cmd 加 cd 會讓合約測試閘紅)。
    另:⑦`:feature:search:test`(Android 模組)→ 拒絕;⑧不是 Android 專案的 `./gradlew test` → 不擋;⑨profile 是 python(平台鍵照叫 kotlin)→ 不查;
    ⑩`-x test`(選項的值)與⑪`&& echo test`(&& 之後)都不算任務 → 不擋;⑫`app:test`(沒有開頭冒號、相對根專案的模組路徑,Android 模組)→ 拒絕。
    ⑬任務清單單元(代碼審 r1 a1、t2、c3、b4、t1:改用 detekt 那組拆段與帶值選項表):`sh -c "./gradlew test …"` 展開、`env X=1`/`FOO=1` 前綴剝掉、
    `-P test`/`-D test`/`--console plain` 的值不算任務、`--tests=x` 帶等號只跳自己;`feature:search:test` 擋、`core:domain:test`(純 JVM)不擋;
    ⑭結構:自寫切詞與選項表(_SR_GRADLE_VALUE_OPTS)拿掉、_gradle_task_list 叫 _detekt_walk_segments、選項表是 _GRADLE_VALUE_OPTS 加 --tests。
    判準來源:計劃〈範圍〉4、〈用詞〉任務清單與擋下的 test 任務、預期值表 S6 六列、r1-intake G1 G2;應抓到的錯:看平台鍵名不看 profile、
    擋了變體任務或純 JVM 模組、模組候選從 repo 根算、只認 : 開頭的模組路徑、選項表殘缺、不展開 sh -c。"""
    cat = _srl_cat()
    roots = []

    def go(run_cmd, **kw):
        root, plan, sha, path = _sra_android_repo(run_cmd, **kw)
        roots.append(root)
        seg = _sra_seg(root, cat, sha, 4, path=path)
        r = _srl_run(root, cat, *_srl_args(seg or "x", **{"--file": path}))
        return r, root, plan

    try:
        fmt = "./gradlew :<模組>:test<Variant>UnitTest --tests '*{method}'"
        cand = "模組候選::feature:search("
        blocked = [("①多平台鍵 kotlin、頂層 test", "./gradlew test --tests '*{method}'", {}, ["platforms.kotlin.run_cmd", cand]),
                   ("②單平台 clean test", "./gradlew clean test --tests '*{method}'", {"multi": False}, ["test.run_cmd", cand]),
                   ("③YOUR_MODULE 沒改", _SRA_AND_CMD, {}, ["YOUR_MODULE", cand]),
                   ("⑦:feature:search:test 是 Android 模組", "./gradlew :feature:search:test --tests '*{method}'", {}, [cand]),
                   ("⑫app:test 沒有開頭冒號(相對根專案)、Android 模組", "./gradlew app:test --tests '*{method}'", {}, [cand])]
        for label, cmd, kw, words in blocked:
            r, root, _plan = go(cmd, **kw)
            msg = r.stderr
            fmt_lines = [ln.strip() for ln in msg.splitlines() if fmt in ln]
            check(f"S6 {label} → rc2、殺傷力沒跑", r.returncode == 2 and not _srl_kill(root), f"rc={r.returncode} {msg[-600:]}")
            check(f"S6 {label} → 印正確格式(不以 cd 開頭)、要改的鍵、模組候選、flavor 與 tasks --all",
                  bool(fmt_lines) and not any("cd " in ln.split("./gradlew")[0] for ln in fmt_lines)
                  and all(w in msg for w in words) and "flavor" in msg and "./gradlew tasks --all" in msg, msg[-800:])
        r, root, _plan = go("./gradlew test --tests '*{method}'", plat_root="android")
        fmt_lines = [ln for ln in r.stderr.splitlines() if fmt in ln]
        check("S6 ⑥平台根是 android → rc2、格式不加 cd、講在平台根執行、候選 :feature:search", r.returncode == 2 and not _srl_kill(root)
              and bool(fmt_lines) and all(("正確格式:" + fmt) in ln and "在平台根執行" in ln for ln in fmt_lines)
              and "cd android" not in r.stderr and "模組候選::feature:search(" in r.stderr, r.stderr[-800:])
        # ⑬任務清單與擋下的 test 任務(單元;Android 模組 feature/search、app,純 JVM core/domain 用最後一個 repo 的平台根)
        m = _load_lumos_inproc()
        proot = root / "android"
        for label, cmd, want in (("sh -c 展開", "sh -c \"./gradlew test --tests '*{method}'\"", ["test"]),
                                 ("env 前綴剝掉", "env JAVA_HOME=/x ./gradlew test --tests x", ["test"]),
                                 ("FOO=1 前綴剝掉", "FOO=1 ./gradlew test --tests x", ["test"]),
                                 ("-P 的值不算任務", "./gradlew -P test :app:testDevDebugUnitTest", [":app:testDevDebugUnitTest"]),
                                 ("-D 的值不算任務", "./gradlew -D test app:testDebugUnitTest", ["app:testDebugUnitTest"]),
                                 ("--console 的值不算任務", "./gradlew --console plain test", ["test"]),
                                 ("--tests=帶等號只跳自己", "./gradlew --tests=x test", ["test"]),
                                 ("--tests 的值不算任務", "./gradlew :app:testDebugUnitTest --tests test", [":app:testDebugUnitTest"]),
                                 ("cd 之後那段的 gradle", "cd sub && ./gradlew app:test --tests x", ["app:test"])):
            got = [t for _pdir, ts in m._gradle_task_list(cmd) for t in ts]   # r2 起每個 gradle 段一組 (專案目錄, 任務)
            check(f"S6 ⑬任務清單 {label}", got == want, f"{cmd!r} → {got}")
        for label, tasks, want in (("feature:search:test(Android、無開頭冒號)→ 擋", ["feature:search:test"], ["feature:search:test"]),
                                   ("core:domain:test(純 JVM、無開頭冒號)→ 不擋", ["core:domain:test"], []),
                                   (":core:domain:test(純 JVM)→ 不擋", [":core:domain:test"], []),
                                   ("..:test 不認", ["..:test"], []),
                                   ("頂層 test(Android 專案)→ 擋", ["test"], ["test"])):
            got = m._gradle_blocked_tasks(tasks, proot)
            check(f"S6 ⑬擋下的 test 任務 {label}", got == want, f"{tasks} → {got}")
        # 模組只看自己那一層的建置檔(r1 a2、t4 改用 _android_build_texts 時 max_depth=0):純 JVM 的 core 底下有 Android 子模組 legacy → :core:test 不擋
        nest = Path(tempfile.mkdtemp(prefix="gctl-sra-nest-"))
        try:
            (nest / "core" / "legacy").mkdir(parents=True)
            (nest / "core" / "build.gradle.kts").write_text(_SRA_BUILD_JVM, encoding="utf-8")
            (nest / "core" / "legacy" / "build.gradle.kts").write_text(_SRA_BUILD_ANDLIB, encoding="utf-8")
            got = m._gradle_blocked_tasks([":core:test", "core:legacy:test"], nest)
            check("S6 ⑬模組只看自己那一層:純 JVM 的 core(底下有 Android 子模組)不擋、core:legacy:test 擋", got == ["core:legacy:test"], str(got))
        finally:
            _ksp_sh.rmtree(nest, ignore_errors=True)
        import ast as _ast, inspect as _inspect, textwrap as _tw
        tree = _ast.parse(_tw.dedent(_inspect.getsource(m._gradle_task_list)))
        calls = {getattr(n.func, "id", "") for n in _ast.walk(tree) if isinstance(n, _ast.Call)}
        names = {n.id for n in _ast.walk(tree) if isinstance(n, _ast.Name)}
        check("S6 ⑭結構:_gradle_task_list 叫 _detekt_walk_segments、選項表用 _GRADLE_VALUE_OPTS、自寫的表與讀檔拿掉",
              "_detekt_walk_segments" in calls and "_GRADLE_VALUE_OPTS" in names and "shlex" not in _inspect.getsource(m._gradle_task_list)
              and not hasattr(m, "_SR_GRADLE_VALUE_OPTS") and not hasattr(m, "_SR_BUILD_NAMES") and not hasattr(m, "_gradle_build_android"),
              f"{calls} {names}")
        for label, cmd, kw in (("④變體任務 :app:testDevDebugUnitTest", "./gradlew :app:testDevDebugUnitTest --tests '*{method}'", {}),
                               ("⑤純 JVM 模組 :core:domain:test", "./gradlew :core:domain:test --tests '*{method}'", {}),
                               ("⑧不是 Android 專案的頂層 test", "./gradlew test --tests '*{method}'", {"android": False}),
                               ("⑨profile 是 python", "./gradlew test --tests '*{method}'", {"profile": "python"}),
                               ("⑩-x 後面的 test 是選項的值", "./gradlew :app:testDevDebugUnitTest -x test --tests '*{method}'", {}),
                               ("⑪&& 之後的詞不算任務", "./gradlew :app:testDevDebugUnitTest --tests '*{method}' && echo test", {})):
            r, root, _plan = go(cmd, **kw)
            check(f"S6 {label} → 不擋、照舊跑殺傷力(殺傷力帳本有一筆)", len(_srl_kill(root)) == 1 and fmt not in r.stderr,
                  f"rc={r.returncode} {r.stderr[-600:]}")
    finally:
        for x in roots:
            _ksp_sh.rmtree(x, ignore_errors=True)
        _ksp_sh.rmtree(cat.parent, ignore_errors=True)


def t_situation_rule_android_run_cmd_segments():
    """[代碼審 code-人裁殺傷力android r2 c1、b1、t1、g1、b2、b3] 任務清單看 run_cmd 的每一個 gradle 段、shell 註解不算、`-p` 換專案目錄、
    `:test` 是根專案的 test、run_cmd 不是字串照設定錯拒絕。平台根是 Android 版面(app、lib 是 Android 模組,core 純 JVM;android/ 底下另一個
    Gradle 專案:android/mobile 是 Android、android/core 純 JVM;平台根的 core 是 Android),直接問人裁的 run_cmd 檢查(_situation_rule_android_cmd_problem):
    ①擋:`clean && test`、`--stop; test`、`:app:test || :lib:test`(兩個都要點名)、註解後換行的下一行 `test`、`:test`、`-p android :mobile:test`、
    `--project-dir=android mobile:test`;②不擋(★對照★):`# test only` 行尾註解、註解裡的 `&& ./gradlew test`、`clean && :app:testDebugUnitTest`、
    `-p android :core:test`(android/core 純 JVM);③端到端:兩個 gradle 段的 run_cmd → rc2、殺傷力沒跑;run_cmd 是清單、數字(Android 版面)或清單
    (profile 是 python)→ rc2、講 run_cmd 不是字串、沒有 traceback、殺傷力沒跑。
    判準來源:計劃〈用詞〉任務清單與擋下的 test 任務、r2-intake R1(POSIX 註解、Gradle -p 與 :test 的說明);應抓到的錯:只看第一個 gradle 段、
    把 # 之後的詞當任務、-p 的值被跳過而照平台根找模組、:test 不擋、run_cmd 不是字串時丟例外。"""
    m = _load_lumos_inproc()
    proot = Path(tempfile.mkdtemp(prefix="gctl-sra-seg-"))
    roots = []
    cat = _srl_cat()
    try:
        # -p 那幾格要分得出「照 android/ 找模組」與「照平台根找模組」:mobile 只在 android/ 底下(Android);core 在平台根是 Android、
        # 在 android/ 底下是純 JVM
        for rel, txt in (("settings.gradle.kts", 'include(":app", ":lib", ":core")\n'), ("app/build.gradle.kts", _SRA_BUILD_ANDAPP),
                         ("lib/build.gradle.kts", _SRA_BUILD_ANDLIB), ("core/build.gradle.kts", _SRA_BUILD_ANDLIB),
                         ("android/settings.gradle.kts", 'include(":mobile", ":core")\n'), ("android/mobile/build.gradle.kts", _SRA_BUILD_ANDAPP),
                         ("android/core/build.gradle.kts", _SRA_BUILD_JVM)):
            (proot / rel).parent.mkdir(parents=True, exist_ok=True)
            (proot / rel).write_text(txt, encoding="utf-8")

        def why(cmd):
            pdata = {"default_platform": "kotlin", "multiplatform": True,
                     "platforms": {"kotlin": {"profile_name": "kotlin-junit", "root": str(proot), "run_cmd": cmd}}}
            return m._situation_rule_android_cmd_problem(pdata, str(proot / "app" / "src" / "main" / "A.kt")) or ""
        for label, cmd, words in (("兩段 clean && test", "./gradlew clean && ./gradlew test --tests '*{method}'", ["任務 test "]),
                                  ("兩段 --stop; test", "./gradlew --stop; ./gradlew test", ["任務 test "]),
                                  ("兩段 :app:test || :lib:test(兩個都點名)", "./gradlew :app:test || ./gradlew :lib:test", ["任務 :app:test ", "任務 :lib:test "]),
                                  ("註解只到行尾:下一行的 test", "./gradlew :app:testDebugUnitTest # 註解\n./gradlew test", ["任務 test "]),
                                  (":test 根專案的 test", "./gradlew :test --tests '*{method}'", ["任務 :test "]),
                                  ("-p android :mobile:test(android/mobile 是 Android)", "./gradlew -p android :mobile:test --tests '*{method}'",
                                   ["任務 :mobile:test "]),
                                  ("--project-dir=android mobile:test", "./gradlew --project-dir=android mobile:test", ["任務 mobile:test "])):
            got = why(cmd)
            check(f"r2 R1 擋 {label}", bool(got) and all(w in got for w in words), f"{cmd!r} → {got!r}")
        for label, cmd in (("# test only 行尾註解", "./gradlew :app:testDebugUnitTest --tests '*{method}' # test only"),
                           ("註解裡的 && ./gradlew test", "./gradlew :app:testDebugUnitTest # 不要 && ./gradlew test"),
                           ("兩段都沒有擋下的任務", "./gradlew clean && ./gradlew :app:testDebugUnitTest --tests '*{method}'"),
                           ("-p android :core:test(android/core 純 JVM;平台根的 core 是 Android)", "./gradlew -p android :core:test --tests '*{method}'")):
            got = why(cmd)
            check(f"r2 R1 ★對照★不擋 {label}", got == "", f"{cmd!r} → {got!r}")

        def go(run_cmd, **kw):
            root, _plan, sha, path = _sra_android_repo(run_cmd, **kw)
            roots.append(root)
            seg = _sra_seg(root, cat, sha, 4, path=path)
            return _srl_run(root, cat, *_srl_args(seg or "x", **{"--file": path})), root
        r, root = go("./gradlew clean && ./gradlew test --tests '*{method}'")
        check("r2 R1 端到端:兩個 gradle 段、第二段是頂層 test → rc2、殺傷力沒跑", r.returncode == 2 and not _srl_kill(root)
              and "任務 test " in r.stderr, f"rc={r.returncode} {r.stderr[-600:]}")
        for label, cmd, kw in (("清單", ["./gradlew", "test"], {}), ("數字", 123, {}), ("清單、profile 是 python", ["python3", "-m", "pytest"],
                                                                                   {"profile": "python"})):
            r, root = go(cmd, **kw)
            check(f"r2 R1 run_cmd 是{label} → rc2、講 run_cmd 不是字串、沒有 traceback、殺傷力沒跑",
                  r.returncode == 2 and "run_cmd" in r.stderr and "不是字串" in r.stderr and "Traceback" not in r.stderr
                  and not _srl_kill(root), f"rc={r.returncode} {r.stderr[-600:]}")
    finally:
        _ksp_sh.rmtree(proot, ignore_errors=True)
        for x in roots:
            _ksp_sh.rmtree(x, ignore_errors=True)
        _ksp_sh.rmtree(cat.parent, ignore_errors=True)


def t_situation_rule_header_scan_strip():
    """[代碼審 code-人裁殺傷力android r2 a1、z1] 檔頭區照既有 Kotlin 剝註解與字串(_strip_c_comments kotlin=True)判,不另寫一套:
    ①多行 @file: 裡的三引號字串有一行 `import x.Y` → 不算已有、插在檔頭的 import q.Q 之後;同一支檔 --import q.Q → 講已經 import;
    ②多行 @file: 的三引號字串第二行有 `(` → 括號照收、插在 import b.C 之後;③import 行同一行開了三引號字串(行尾在字串裡)→ 不當插入點、
    字串裡的 `import q.Q` 不算已有;④巢狀區塊註解、⑤檔首 BOM 加 shebang 照舊;⑥檔頭只有 package 加 20 萬行空行 → 記憶體峰值
    (tracemalloc)不超過原文的 40 倍(每行建一筆會到上百倍)、結果照舊插在 package 之後;⑦結構:檔頭掃描呼叫 _strip_c_comments、
    自寫的逐行剝註解(_situation_rule_code_of_line)拿掉。
    判準來源:r2-intake R2(單一剝註解入口、只留 import 與 package 行);應抓到的錯:自寫逐行掃描不認三引號字串(括號數錯、字串裡的 import 當真)、
    行尾在字串裡的行當插入點、每行建一筆。"""
    import tracemalloc
    m = _load_lumos_inproc()
    imp = "import q.Q"
    for label, src, new, imps, want_old in (
            ("①@file: 三引號字串裡的 import x.Y 不算已有", '@file:Suppress("""\nimport x.Y\n""")\npackage a\nimport q.Q\nclass X\n', "Y.f",
             ["import x.Y"], "import q.Q\n"),
            ("②@file: 三引號字串第二行有 (", '@file:Suppress(\n    """x\n(y"""\n)\npackage a\nimport b.C\nclass X\n', "Q.f", [imp], "import b.C\n"),
            ("③import 行開了三引號字串、字串裡的 import q.Q 不算", 'package a\nimport x.Y\nimport z.W; val s = """\nimport q.Q\n"""\n', "Q.f", [imp],
             "import x.Y\n"),
            ("④巢狀區塊註解", "package a\nimport x.Y\n/* a /* b */ import old.Q\n*/\nimport z.W\nclass C\n", "Q.f", [imp], "import z.W\n"),
            ("⑤BOM 加 shebang", "﻿#!/usr/bin/env kotlin\npackage a\nimport x.Y\nfun f() {}\n", "Q.f", [imp], "import x.Y\n")):
        got, why = m._situation_rule_imports_problem(src, new, imps)
        check(f"r2 R2 {label} → also 插在 {want_old!r} 之後", why is None and got == [{"old": want_old, "new": want_old + imps[0] + "\n"}],
              f"{got} {why}")
    got, why = m._situation_rule_imports_problem('@file:Suppress("""\nimport x.Y\n""")\npackage a\nimport q.Q\nclass X\n', "Q.f", [imp])
    check("r2 R2 ①同一支檔 --import q.Q → 講已經 import", got is None and "已經 import" in (why or ""), f"{got} {why}")
    src = "package a\n" + "\n" * 200_000
    tracemalloc.start()
    try:
        got, why = m._situation_rule_imports_problem(src, "Q.f", [imp])
        _cur, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    check("r2 R2 ⑥20 萬行空行 → 結果照舊插在 package 之後", why is None and got == [{"old": "package a\n", "new": "package a\n" + imp + "\n"}],
          f"{got} {why}")
    check("r2 R2 ⑥20 萬行空行 → 峰值不超過原文 40 倍(不每行建一筆)", peak <= 40 * len(src), f"peak={peak} src={len(src)}")
    import inspect as _inspect
    body = _inspect.getsource(m._situation_rule_header_scan)
    check("r2 R2 ⑦結構:檔頭掃描呼叫 _strip_c_comments(kotlin=True)、自寫的逐行剝註解拿掉",
          "_strip_c_comments(" in body and "kotlin=True" in body and not hasattr(m, "_situation_rule_code_of_line"), body[:300])


def t_situation_rule_diff_no_git():
    """[代碼審 code-人裁殺傷力android r2 a2] --diff 兩端照既有的 _lens_full_sha 解析(有逾時、git 跑不起來回 None):
    ①git 在 PATH 上:`main..HEAD` → 收(None);左端解析不到 → 講解析不到;②PATH 換成空資料夾(git 不在)→ 回原因字串、不丟例外;
    ③端到端:PATH 換成空資料夾跑人裁 → rc2、沒有 traceback;④結構:_situation_rule_diff_problem 呼叫 _lens_full_sha、不自己叫 subprocess。
    判準來源:r2-intake R3;應抓到的錯:自叫 git 沒接 OSError(git 不在時 traceback)、沒逾時。"""
    import os, inspect as _inspect
    m = _load_lumos_inproc()
    cat = _srl_cat()
    root, _plan, sha = _sra_repo(_SRL_KT)
    empty = Path(tempfile.mkdtemp(prefix="gctl-sra-nogit-"))
    try:
        check("r2 R3 ①main..HEAD → 收", m._situation_rule_diff_problem(root, "main..HEAD", sha) is None, "")
        got = m._situation_rule_diff_problem(root, "nope-zzz..HEAD", sha)
        check("r2 R3 ①左端解析不到 → 講解析不到", "解析不到" in (got or ""), repr(got))
        o_path = os.environ.get("PATH", "")
        os.environ["PATH"] = str(empty)
        try:
            try:
                got = m._situation_rule_diff_problem(root, "main..HEAD", sha)
            except Exception as e:   # 要的就是「不丟例外」:丟了就把例外當結果,下面的斷言紅
                got = e
        finally:
            os.environ["PATH"] = o_path
        check("r2 R3 ②git 不在 PATH → 回原因字串、不丟例外", isinstance(got, str) and "--diff" in got, repr(got))
        seg = _sra_seg(root, cat, sha, 4)
        r = _srl_run(root, cat, *_srl_args(seg or "x"), "--diff", "main..HEAD", env={"PATH": str(empty)})
        check("r2 R3 ③端到端:git 不在 PATH → rc2、沒有 traceback", r.returncode == 2 and "Traceback" not in r.stderr, f"rc={r.returncode} {r.stderr[-600:]}")
        body = _inspect.getsource(m._situation_rule_diff_problem)
        check("r2 R3 ④結構:呼叫 _lens_full_sha、不自己叫 subprocess", "_lens_full_sha(" in body and "subprocess" not in body, body[:300])
    finally:
        _ksp_sh.rmtree(root, ignore_errors=True)
        _ksp_sh.rmtree(empty, ignore_errors=True)
        _ksp_sh.rmtree(cat.parent, ignore_errors=True)


def t_guard_kill_runs_at_platform_root():
    """[代碼審 code-人裁殺傷力android r1 g1] 平台根是 repo 的子資料夾(sub/)時,guard kill 在隔離工作樹裡的平台根跑 run_cmd,跟推送前的合約測試閘
    (_run_bound_tests 在平台根跑)同一處:①run_cmd 不帶 cd(`python3 test_guard.py`,測試檔只在 sub/ 底下)→ 基準在平台根跑得綠、壞法紅、判 killed,
    跑的資料夾是工作樹裡的 sub;②同一條 run_cmd 合約測試閘也綠;③★對照★平台根就是 repo 最上層 → 照舊在工作樹本身跑;
    ④平台根在 HEAD 那一版不存在(沒提交)→ 判 error、講平台根、基準沒跑。
    判準來源:r1-intake G2(同一條設定兩種執行目錄,照合約測試閘的語意統一);應抓到的錯:殺傷力在工作樹最上層跑(基準找不到測試檔 abort)、
    平台根沒提交時丟例外。"""
    import json as _j
    m = _load_lumos_inproc()
    root = Path(tempfile.mkdtemp(prefix="gctl-gkroot-"))
    log = Path(tempfile.mkdtemp(prefix="gctl-gkroot-log-")) / "cwd.txt"
    try:
        _kr_init_repo(root)
        sub = root / "sub"
        sub.mkdir()
        (sub / "prod.py").write_text(_SRA_PROD, encoding="utf-8")
        (sub / "test_guard.py").write_text("import prod\ndef TestLimitFive():\n    assert prod.check(5) and not prod.check(6)\n"
                                           "TestLimitFive()\nprint('1 passed')\n", encoding="utf-8")
        v = root / "docs" / "kg-knowledge"
        (v / "Systems").mkdir(parents=True)
        (v / "MOC").mkdir()
        (v / "MOC" / "i.md").write_text("---\ntype: moc\n---\n", encoding="utf-8")
        (v / "Systems" / "Limit.md").write_text("---\ntype: system\nstatus: done\nsummary: |-\n"
                                                "  KEY:★INVARIANT★ 上限恆為5,超過必拒 [test:TestLimitFive]\n---\n# Limit\n", encoding="utf-8")
        cmd = f"pwd >> {log}; python3 test_guard.py"
        (root / ".lumos").mkdir()
        (root / ".lumos" / "config.json").write_text(_j.dumps({"default_platform": "py", "platforms": {
            "py": {"profile": "python", "root": "sub", "run_cmd": cmd}}}), encoding="utf-8")
        _kr_commit(root, "init")
        rec = _sra_recipe(file="sub/prod.py")
        rc, out, _so, se = _sra_guard(m, v, [rec])
        cwds = [ln.strip() for ln in log.read_text(encoding="utf-8").splitlines() if ln.strip()] if log.exists() else []
        check("g1 ①run_cmd 不帶 cd、平台根 sub → 基準綠、壞法紅、判 killed", rc == 0 and [r["verdict"] for r in out.get("rows") or []] == ["killed"],
              f"rc={rc} {out} {se[-300:]}")
        check("g1 ①基準與壞法都在工作樹裡的平台根 sub 跑", len(cwds) == 2 and all(Path(c).name == "sub" and Path(c).parent.name == "wt" for c in cwds), str(cwds))
        res, err = m._run_bound_tests(root, [("Systems/Limit", "py", "TestLimitFive", "real")])
        check("g1 ②同一條 run_cmd 合約測試閘也綠", err is None and [x[3] for x in res or []] == ["green"], f"{err} {res}")
        # ③對照:平台根就是 repo 最上層 → 在工作樹本身跑
        log.unlink()
        (root / "prod.py").write_text(_SRA_PROD, encoding="utf-8")
        (root / "test_guard.py").write_text((sub / "test_guard.py").read_text(encoding="utf-8"), encoding="utf-8")
        (root / ".lumos" / "config.json").write_text(_j.dumps({"default_platform": "py", "platforms": {
            "py": {"profile": "python", "root": ".", "run_cmd": cmd}}}), encoding="utf-8")
        _kr_commit(root, "top")
        rc, out, _so, se = _sra_guard(m, v, [_sra_recipe()])
        cwds = [ln.strip() for ln in log.read_text(encoding="utf-8").splitlines() if ln.strip()] if log.exists() else []
        check("g1 ③★對照★平台根是 repo 最上層 → 在工作樹本身跑、killed", [r["verdict"] for r in out.get("rows") or []] == ["killed"]
              and len(cwds) == 2 and all(Path(c).name == "wt" for c in cwds), f"{out} {cwds}")
        # ④平台根沒提交(HEAD 的工作樹裡沒有這個資料夾)
        log.unlink()
        (root / "later").mkdir()
        (root / "later" / "x.txt").write_text("x\n", encoding="utf-8")
        (root / ".lumos" / "config.json").write_text(_j.dumps({"default_platform": "py", "platforms": {
            "py": {"profile": "python", "root": "later", "run_cmd": cmd}}}), encoding="utf-8")
        rc, out, _so, se = _sra_guard(m, v, [_sra_recipe()])
        rows = out.get("rows") or []
        check("g1 ④平台根在 HEAD 不存在 → error、講平台根、基準沒跑", rc == 2 and [r["verdict"] for r in rows] == ["error"]
              and "平台根" in rows[0].get("detail", "") and not log.exists(), f"rc={rc} {rows} {se[-300:]}")
    finally:
        _ksp_sh.rmtree(root, ignore_errors=True)
        _ksp_sh.rmtree(log.parent, ignore_errors=True)


def t_situation_rule_diff_flag():
    """[人裁殺傷力在真實Android專案 S7] 人裁的 --diff:①repo 只有 develop(沒有 main、master)、帶 --diff develop~2..HEAD → 用那個範圍算出情境段、
    寫回(rc0)、不印算不出範圍、不印沒採用;★對照★同一個 repo 不帶 --diff → 算不出範圍、rc2;
    ②分支找得到主線分岔點、帶 --diff HEAD..HEAD(照它算會一段都沒有)→ 照分岔點算(寫回 rc0)、印「--diff 沒採用,改用 <分岔點>..<HEAD>」;
    ③入口驗:`--diff=--output=x`、三點寫法、右端不是 HEAD(main..main)、左端解析不到、右端空 → rc2、殺傷力沒跑、沒寫出 x。
    判準來源:計劃〈範圍〉5 與預期值表 S7 三列;應抓到的錯:給了 --diff 就蓋過分岔點、沒採用時不講、值原樣進 git。"""
    cat = _srl_cat()
    roots = []
    try:
        root, plan, sha = _sra_repo(_SRL_KT, runner=_SRL_RUNNER)
        roots.append(root)
        g = lambda *a: subprocess.run(["git", *a], cwd=root, capture_output=True, text=True)   # noqa: E731
        for a in (("checkout", "-q", "main"), ("merge", "-q", "--ff-only", "feat/sit"), ("branch", "-m", "main", "develop"),
                  ("branch", "-D", "feat/sit")):
            g(*a)
        (root / "README.md").write_text("y\n", encoding="utf-8")
        g("commit", "-qam", "readme")
        sha = g("rev-parse", "HEAD").stdout.strip()
        seg = _sra_seg(root, cat, sha, 4, rng="develop~2..HEAD")
        # 對照改在分離 HEAD 上做(2026-12-04,Projects/代碼審收尾順序_計劃 範圍 1):簽出分支時本機預設範圍跟推送同一套,沒有主線就從空樹算、
        # 算得出來;分離 HEAD 照舊用主線分岔點,沒有主線才是「算不出」
        g("checkout", "-q", "--detach")
        r0 = _srl_run(root, cat, *_srl_args(seg or "x"))
        g("checkout", "-q", "develop")
        check("S7 ★對照★develop 的版本、分離 HEAD、不帶 --diff → rc2、講算不出改動範圍", r0.returncode == 2 and "算不出改動範圍" in r0.stderr, r0.stderr[-400:])
        r = _srl_run(root, cat, *_srl_args(seg or "x"), "--diff", "develop~2..HEAD")
        check("S7 ①develop、--diff develop~2..HEAD → 用那個範圍算出段、寫回 rc0、不印算不出範圍與沒採用",
              seg is not None and r.returncode == 0 and "算不出" not in r.stderr and "沒採用" not in (r.stdout + r.stderr)
              and "[S8]" in plan.read_text(encoding="utf-8"), f"seg={seg} rc={r.returncode} {r.stderr[-500:]}")
        root, plan, sha = _sra_repo(_SRL_KT, runner=_SRL_RUNNER)
        roots.append(root)
        mb = subprocess.run(["git", "merge-base", "main", sha], cwd=root, capture_output=True, text=True).stdout.strip()
        seg = _sra_seg(root, cat, sha, 4)
        r = _srl_run(root, cat, *_srl_args(seg), "--diff", "HEAD..HEAD")
        both = r.stdout + r.stderr
        check("S7 ②找得到分岔點、--diff HEAD..HEAD → 照分岔點算、寫回 rc0、印沒採用與實際範圍",
              r.returncode == 0 and "--diff 沒採用" in both and f"{mb}..{sha}" in both and "[S8]" in plan.read_text(encoding="utf-8"),
              f"rc={r.returncode} {both[-600:]}")
        root, plan, sha = _sra_repo(_SRL_KT, runner=_SRL_RUNNER)
        roots.append(root)
        seg = _sra_seg(root, cat, sha, 4)
        before = plan.read_bytes()
        for label, arg in (("--diff=--output=x", "--diff=--output=x"), ("三點寫法", "--diff=main...HEAD"), ("右端不是 HEAD", "--diff=main..main"),
                           ("左端解析不到", "--diff=nope-zzz..HEAD"), ("右端空", "--diff=main.."), ("單一版本", "--diff=main")):
            r = _srl_run(root, cat, *_srl_args(seg), arg)
            check(f"S7 ③{label} → rc2、殺傷力沒跑、計劃不動", r.returncode == 2 and "--diff" in r.stderr and not _srl_kill(root)
                  and plan.read_bytes() == before and not (root / "x").exists(), f"rc={r.returncode} {r.stderr[-400:]}")
    finally:
        for x in roots:
            _ksp_sh.rmtree(x, ignore_errors=True)
        _ksp_sh.rmtree(cat.parent, ignore_errors=True)


_SRA_GRADLE_TAIL = ("\nFAILURE: Build failed with an exception.\n\n* What went wrong:\nExecution failed for task ':app:compileDebugKotlin'.\n"
                    "> A failure occurred while executing org.jetbrains.kotlin.compilerRunner.GradleCompilerRunnerWithWorkers$GradleKotlinCompilerWorkAction\n"
                    "   > Compilation error. See log for more details\n\n* Try:\n> Run with --stacktrace option to get the stack trace.\n"
                    "> Run with --info or --debug option to get more log output.\n> Run with --scan to get full insights.\n"
                    "> Get more help at https://help.gradle.org.\n\nBUILD FAILED in 12s\n")
_SRA_WWW = ("* What went wrong:\nExecution failed for task ':app:compileDebugKotlin'.\n"
            "> A failure occurred while executing org.jetbrains.kotlin.compilerRunner.GradleCompilerRunnerWithWorkers$GradleKotlinCompilerWorkAction\n"
            "   > Compilation error. See log for more details")
# S8 端到端的假平台:被改檔用到 flatMapConcat 就照真 Gradle 編譯失敗的樣子印(e: 行在 FAILURE 與 Try 區塊之前;路徑一行用 realpath、一行用字面)。
# 字面=暫存資料夾的字面寫法(tempfile.gettempdir,不解連結)接上相對它的路徑:工具給 Gradle 的工作目錄就是這種寫法;
# 不能用「去掉 /private 前綴」推,暫存放 /private/tmp 底下時會推出工具從沒拿到過的 /tmp/… 寫法([[Projects/多平台寫法讀設定與站錯資料夾小修_計劃]])
_SRA_GRADLE_RUNNER = ("import os, sys\n"
                      "src = open('app/Screen.kt', encoding='utf-8').read()\n"
                      "if 'flatMapConcat' in src:\n"
                      "    cwd = os.getcwd()\n"
                      "    import tempfile\n"
                      "    lit_root = tempfile.gettempdir()\n"
                      "    real_root = os.path.realpath(lit_root)\n"
                      "    lit = lit_root + cwd[len(real_root):] if cwd.startswith(real_root + os.sep) else cwd\n"
                      "    print('> Task :app:kspDebugKotlin')\n"
                      "    for p, n in ((cwd, 12), (lit, 20), (cwd, 31)):\n"
                      "        print('e: file://' + p + '/app/src/main/java/com/ex/SearchViewModel.kt:' + str(n) + ':5 Unresolved reference: flatMapConcat')\n"
                      f"    sys.stdout.write({_SRA_GRADLE_TAIL!r})\n"
                      "    sys.exit(1)\n"
                      "print('ok')\n")


def t_kill_log_fail_excerpt():
    """[人裁殺傷力在真實Android專案 S8] 殺傷力判定是 killed_unattributed、timed_out_weak、abort 時,殺傷力帳本那筆多 fail_excerpt:
    先遮路徑(工作樹的字面與 realpath → <worktree>、家目錄 → ~)再挑錯誤行(e: 、error:、E  、FAILED 開頭,FAILED 結尾,
    * What went wrong: 到下一個空行),每行 200 字、總共 800 字,挑不到才退回結尾 800 字。逐列對預期值表 S8:
    ①真 Gradle 樣式(三行 e:、一行是字面 /var 一行是 /private/var、後面 FAILURE、What went wrong、Try 四行、BUILD FAILED):
    單元與人裁端到端都得三行 e:(<worktree>)加 What went wrong 區塊,tail 欄照舊是空的,人裁拒絕訊息印出摘錄;
    ②`OtherTest > foo() FAILED` 那一行要挑到。另:③每行截 200、總共 800;④挑不到退回結尾 800 字;⑤家目錄遮成 ~;
    ⑥guard kill 基準非綠(abort)→ 帳本有摘錄(含 What went wrong 與 ~)、tail 照舊是原文最後 200 字;⑦壞法逾時(timed_out_weak)→ 有摘錄;
    ⑧killed 那筆帳本沒有 fail_excerpt、result_out 每列都有 fail_excerpt(killed 是空字串);⑨拒絕訊息最多印 12 行、控制字元跳脫;
    ⑩遮路徑只在路徑邊界換(/Users/someone2 不動);⑪工作樹在家目錄底下時先遮工作樹(代碼審 code-人裁殺傷力android r1 b6、c5)。
    判準來源:計劃〈範圍〉6 與預期值表 S8 兩列;應抓到的錯:只取結尾(會只剩 Try 區塊)、先挑行再遮路徑、短路徑先遮(/private 前綴殘留)、
    改到既有 tail 欄。"""
    import os
    m = _load_lumos_inproc()
    wt = tempfile.mkdtemp(prefix="gctl-sra-wt-")
    real = os.path.realpath(wt)
    home = "/Users/someone"
    try:
        e_lines = [f"e: file://{p}/app/src/main/java/com/ex/SearchViewModel.kt:{n}:5 Unresolved reference: flatMapConcat"
                   for p, n in ((real, 12), (wt, 20), (real, 31))]
        out = "> Task :app:kspDebugKotlin\n" + "\n".join(e_lines) + "\n" + _SRA_GRADLE_TAIL
        want = "\n".join(f"e: file://<worktree>/app/src/main/java/com/ex/SearchViewModel.kt:{n}:5 Unresolved reference: flatMapConcat"
                         for n in (12, 20, 31)) + "\n" + _SRA_WWW
        got = m._kill_fail_excerpt(out, wt, home=home)
        check("S8 ①單元:三行 e:(兩種路徑都遮成 <worktree>)加 What went wrong 區塊", got == want, f"\n{got}\n---\n{want}")
        got = m._kill_fail_excerpt("> Task :app:testDebugUnitTest\n\nOtherTest > foo() FAILED\n    java.lang.AssertionError at OtherTest.kt:9\n\n"
                                   "2 tests completed, 1 failed\n", wt, home=home)
        check("S8 ②紅燈來自別支測試 → 挑到 OtherTest > foo() FAILED 那一行", got == "OtherTest > foo() FAILED", repr(got))
        got = m._kill_fail_excerpt("error: " + "x" * 300 + "\n" + "".join(f"E  line{i} " + "y" * 150 + "\n" for i in range(8)), wt, home=home)
        want3 = ("error: " + "x" * 300)[:200] + "\n" + "\n".join(f"E  line{i} " + "y" * 150 for i in range(8))
        check("S8 ③每行截 200 字、依原順序取到 800 字", got == want3[:800], f"{len(got)} {got[:120]!r}")
        tail_src = "".join(f"step {i} ok\n" for i in range(200))
        got = m._kill_fail_excerpt(tail_src, wt, home=home)
        check("S8 ④一行都挑不到 → 退回結尾 800 字", got == tail_src[-800:], repr(got[:80]))
        got = m._kill_fail_excerpt(f"error: SDK location not found at {home}/Library/Android/sdk\n", wt, home=home)
        check("S8 ⑤家目錄遮成 ~", got == "error: SDK location not found at ~/Library/Android/sdk", repr(got))
        # ⑩路徑邊界(代碼審 code-人裁殺傷力android r1 b6):後面接 / 或不是檔名字元才換,名稱相近的別條路徑不動
        got = m._kill_mask_paths(f"{home}2/x {home}/y {home}.bak/z {home}ABC/w {home}: {home}", wt, home)
        check("S8 ⑩家目錄只在路徑邊界換:/Users/someone2、.bak、ABC 不動", got == f"{home}2/x ~/y {home}.bak/z {home}ABC/w ~: ~", repr(got))
        # ⑪工作樹在家目錄底下(TMPDIR 設在家目錄):要先遮工作樹,順序換了會變成 ~/tmp/…(代碼審 r1 c5)
        wt_home = home + "/tmp/lumos-kill-1/wt"
        got = m._kill_mask_paths(f"e: file://{wt_home}/app/A.kt:3 x\nsdk at {home}/sdk\n", wt_home, home)
        check("S8 ⑪工作樹在家目錄底下 → <worktree>/…,家目錄另遮成 ~", got == "e: file://<worktree>/app/A.kt:3 x\nsdk at ~/sdk\n", repr(got))
        # ⑫隔離工作樹給的是解開後的路徑,工具印的是沒解開的那種(macOS 的 /var 與 /private/var):也要遮,不然暫存路徑會寫進帳本
        for top in ("/var/folders/ab", "/tmp/k"):
            got = m._kill_mask_paths(f"e: file://{top}/wt/A.kt:3 /private{top}/wt/B.kt:4 {top}/wt2/C.kt", f"/private{top}/wt", home)
            check(f"S8 ⑫工作樹在 /private{top} → 沒解開的那種寫法也換成 <worktree>,名稱相近的不動",
                  got == f"e: file://<worktree>/A.kt:3 <worktree>/B.kt:4 {top}/wt2/C.kt", repr(got))
        lines = m._kill_excerpt_show("\n".join(f"e: x{i}" for i in range(20)) + "\n\x1b[31me: red")
        check("S8 ⑨拒絕訊息最多 12 行、控制字元跳脫", len(lines) == 12 and lines[0] == "e: x0" and lines[-1] == "e: x11"
              and all("\x1b" not in ln for ln in m._kill_excerpt_show("\x1b[31me: red")), str(lines))
    finally:
        _ksp_sh.rmtree(wt, ignore_errors=True)
    # ①端到端:人裁、假平台照真 Gradle 樣式編譯失敗 → killed_unattributed、帳本存摘錄、tail 照舊、拒絕訊息印摘錄
    cat = _srl_cat()
    root, _plan, sha = _sra_repo(_SRL_KT, runner=_SRA_GRADLE_RUNNER)
    try:
        seg = _sra_seg(root, cat, sha, 4)
        r = _srl_run(root, cat, *_srl_args(seg))
        kl = _srl_kill(root)
        k0 = kl[0] if len(kl) == 1 else {}
        want_e2e = "\n".join(f"e: file://<worktree>/app/src/main/java/com/ex/SearchViewModel.kt:{n}:5 Unresolved reference: flatMapConcat"
                             for n in (12, 20, 31)) + "\n" + _SRA_WWW
        check("S8 ①端到端:killed_unattributed、帳本 fail_excerpt 是三行 e:(<worktree>)加 What went wrong 區塊", k0.get("verdict") == "killed_unattributed"
              and k0.get("fail_excerpt") == want_e2e, f"{k0}")
        check("S8 ①端到端:tail 欄照舊(killed_unattributed 是空字串)", k0.get("tail") == "", repr(k0.get("tail")))
        check("S8 ①端到端:人裁 rc2、拒絕訊息印出摘錄的 e: 行與 What went wrong", r.returncode == 2
              and "e: file://<worktree>/app/src/main/java/com/ex/SearchViewModel.kt:20:5 Unresolved reference: flatMapConcat" in r.stderr
              and "* What went wrong:" in r.stderr, r.stderr[-1200:])
        elines = [ln.strip() for ln in r.stderr.splitlines() if ln.strip().startswith("e: ")]
        check("S8 ①端到端:拒絕訊息裡的摘錄行全遮成 <worktree>、沒有 /private/(只看摘錄行:標準錯誤另印測試自造的型錄路徑)",
              len(elines) >= 3 and all("file://<worktree>/" in ln and "/private/" not in ln for ln in elines), "\n".join(elines)[-1200:])
    finally:
        _ksp_sh.rmtree(root, ignore_errors=True)
        _ksp_sh.rmtree(cat.parent, ignore_errors=True)
    # ⑥⑦⑧ guard kill:基準非綠、壞法逾時、killed
    abort_runner = ("import os\n"
                    "print('FAILURE: Build failed with an exception.')\nprint('')\nprint('* What went wrong:')\n"
                    "print(\"Could not determine the dependencies of task ':app:testDebugUnitTest'.\")\n"
                    "print('> SDK location not found at ' + os.path.expanduser('~') + '/Library/Android/sdk, see ' + os.getcwd() + '/local.properties')\n"
                    "print('')\nprint('* Try:')\nprint('> Run with --stacktrace option to get the stack trace.')\nprint('')\nprint('BUILD FAILED in 1s')\n"
                    "raise SystemExit(1)\n")
    slow_runner = ("import sys, time\nsrc = open('prod.py', encoding='utf-8').read()\n"
                   "if 'LIMIT = 99' in src:\n    print('e: boom', flush=True)\n    time.sleep(30)\nprint('ok')\n")
    root, v = _mk_kill_env()
    try:
        (root / "abort_run.py").write_text(abort_runner, encoding="utf-8")
        (root / "slow_run.py").write_text(slow_runner, encoding="utf-8")
        _kr_commit(root, "runners")
        cfgp = root / ".lumos" / "config.json"
        ov = [{"invariant": "臨時", "test": "TestLimitFive", "file": "prod.py", "old": "LIMIT = 5", "new": "LIMIT = 99", "note": ""}]
        cfgp.write_text('{"test": {"run_cmd": "python3 abort_run.py"}}', encoding="utf-8")
        _rc, out, _so, _se = _sra_guard(m, v, ov)
        k = _kill_log_rows_of(v)[-1]
        hm = os.path.expanduser("~")
        check("S8 ⑥基準非綠 → abort、帳本 fail_excerpt 含 What went wrong 區塊、家目錄遮成 ~、工作樹遮成 <worktree>",
              k.get("verdict") == "abort" and "* What went wrong:" in k.get("fail_excerpt", "")
              and "~/Library/Android/sdk" in k.get("fail_excerpt", "") and "<worktree>/local.properties" in k.get("fail_excerpt", "")
              and hm not in k.get("fail_excerpt", ""), str(k)[:800])
        check("S8 ⑥tail 照舊是原文最後 200 字(不遮路徑、不挑行)", k.get("tail", "").endswith("BUILD FAILED in 1s\n") and len(k.get("tail", "")) == 200
              and "<worktree>" not in k.get("tail", ""), repr(k.get("tail")))
        check("S8 ⑧result_out 那列帶 fail_excerpt(abort 時是摘錄)", (out.get("rows") or [{}])[0].get("fail_excerpt") == k.get("fail_excerpt"), str(out)[:400])
        cfgp.write_text('{"test": {"run_cmd": "python3 slow_run.py"}}', encoding="utf-8")
        _rc, out, _so, _se = _sra_guard(m, v, ov, floor="1")
        k = _kill_log_rows_of(v)[-1]
        check("S8 ⑦壞法逾時 → timed_out_weak、帳本 fail_excerpt 是 e: boom", k.get("verdict") == "timed_out_weak" and k.get("fail_excerpt") == "e: boom", str(k)[:600])
        cfgp.write_text('{"test": {"run_cmd": "python3 test_guard.py"}}', encoding="utf-8")
        _rc, out, _so, _se = _sra_guard(m, v, ov)
        k = _kill_log_rows_of(v)[-1]
        check("S8 ⑧killed → 帳本沒有 fail_excerpt、result_out 那列 fail_excerpt 是空字串", k.get("verdict") == "killed" and "fail_excerpt" not in k
              and (out.get("rows") or [{}])[0].get("fail_excerpt") == "", f"{k} {out}")
    finally:
        _ksp_sh.rmtree(root, ignore_errors=True)


def t_situation_rule_import_e2e():
    """[人裁殺傷力在真實Android專案 S9] 假平台:被改檔用到 flatMapConcat 卻沒有它的 import 就印 `e: … Unresolved reference` 回 1(像 Gradle 編譯失敗),
    否則跑測試;基準用 flatMapLatest 照常綠。檔頭三行逐一 import:①不帶 --import 跑人裁 → 殺傷力 killed_unattributed、rc2、計劃不動、
    治理帳沒有 situation-rule、拒絕訊息印出 Unresolved reference 摘錄;②帶對的 --import → killed、寫回 S8、治理帳 imports 欄有那一行。
    判準來源:計劃〈範圍〉1 端到端與預期值表 S9 列(設計審 r1 整合席);應抓到的錯:補了 import 卻沒進殺傷力的工作樹、人裁不認 killed 以外的判定。"""
    cat = _sit_catalog(_SRA_CATALOG)
    root, plan, sha = _sra_repo(_SRA_KT_IMP)
    try:
        seg = _sra_seg(root, cat, sha, 8)
        before = plan.read_bytes()
        r = _srl_run(root, cat, *_srl_args(seg or "x"))
        kl = _srl_kill(root)
        check("S9 ①不帶 --import → killed_unattributed、rc2、計劃不動、治理帳沒寫", r.returncode == 2 and [k.get("verdict") for k in kl] == ["killed_unattributed"]
              and plan.read_bytes() == before and not _srl_gov(root), f"rc={r.returncode} {kl} {r.stderr[-500:]}")
        check("S9 ①拒絕訊息印出 Unresolved reference 摘錄", "Unresolved reference: flatMapConcat" in r.stderr, r.stderr[-600:])
        r = _srl_run(root, cat, *_srl_args(seg or "x"), "--import", _SRA_IMP)
        kl, evs = _srl_kill(root), _srl_gov(root)
        check("S9 ②帶對的 --import → killed、rc0、寫回 S8", r.returncode == 0 and [k.get("verdict") for k in kl] == ["killed_unattributed", "killed"]
              and f"- [S8] {_SRL_CLAUSE} [test:test_latest]" in plan.read_text(encoding="utf-8"), f"rc={r.returncode} {kl} {r.stderr[-500:]}")
        check("S9 ②治理帳那筆 imports 是 [那一行]", len(evs) == 1 and evs[0].get("imports") == [_SRA_IMP], str(evs)[:400])
    finally:
        _ksp_sh.rmtree(root, ignore_errors=True)
        _ksp_sh.rmtree(cat.parent, ignore_errors=True)


def t_spec_gate_ruled_ai_reminder():
    """[代碼審 r2 x2] 規格閘認到 origin 為 ai 的人裁條款時多印一行提醒(帶 consent 原話),不擋:
    ①風險低(兩向閘那條路):帳上 S2 那筆 origin ai → 印「AI 依對話核可代跑」與原話,rc 跟 human 那次一樣;★對照★ origin human → 不印;
    ②風險高(預期值表那條路,_spec_gate_expected_part):只剩人裁條款、origin ai → 印提醒、不擋(回 None);
    ③原話裡的控制字元經 _kill_esc,不原樣進終端。判準來源:r2-intake 分組 7;應抓到的錯:只有一條路印、原話不清洗。"""
    import hashlib, json as _j, contextlib, io
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "srlai")
    body2 = "當按下儲存,系統應存檔"
    _sg_plan2(kg, "甲", ["- [S1] 系統應回 200 [test:t_red]", f"- [S2] {body2} [test:t_green]"])
    _sg_commit(d, "plan")

    def ev(origin, consent, plan="Projects/甲_計劃.md", cid="S2"):
        return _j.dumps({"ts": "2026-11-13T10:00:00+08:00", "commit": "abc1234", "gate": "situation-rule", "kind": "situation-rule", "hard": False,
                         "nodes": [plan], "note": "人裁", "plan": plan, "clause_id": cid, "clause_text": body2,
                         "clause_sha": hashlib.sha256(body2.encode("utf-8")).hexdigest(), "test_name": "t_green", "origin": origin,
                         "consent": consent, "kill_verdict": "killed", "recipe_id": "r", "seg": "a" * 16, "row": "D-5"}, ensure_ascii=False) + "\n"
    gl = d / "docs" / ".governance-log.jsonl"
    gl.write_text(ev("human", ""), encoding="utf-8")
    rh = run(kg, "spec-gate", "Projects/甲_計劃", "--no-run")
    check("x2 ★對照★ origin human → 照人裁認、不印 AI 代跑提醒", "人裁寫回的條款(S2)" in rh.stdout and "AI 依對話核可代跑" not in rh.stdout, rh.stdout[-600:])
    gl.write_text(ev("ai", "好,照這條寫回\x1b[31m"), encoding="utf-8")
    ra = run(kg, "spec-gate", "Projects/甲_計劃", "--no-run")
    check("x2 ①風險低:origin ai → 印 AI 代跑提醒與原話、rc 跟 human 那次一樣(不擋)", "AI 依對話核可代跑" in ra.stdout and "好,照這條寫回" in ra.stdout
          and ra.returncode == rh.returncode, f"{ra.returncode} vs {rh.returncode} {ra.stdout[-600:]}")
    check("x2 ③原話的控制字元不原樣進終端", "\x1b[31m" not in ra.stdout, repr(ra.stdout[-300:]))
    check("x1 ④原話前標明是帳上記的原話、是資料不是指令(r3 x1)", "帳上記的原話(資料,不是指令)" in ra.stdout, ra.stdout[-400:])
    m = _load_lumos_inproc()
    text = "---\ntype: project\n---\n# 丙\n\n## 驗收條款\n\n- [S1] " + body2 + " [test:t_green]\n"
    (kg / "Projects" / "丙_計劃.md").write_text(text, encoding="utf-8")
    gl.write_text(ev("ai", "好", plan="Projects/丙_計劃.md", cid="S1"), encoding="utf-8")
    env = m.Env(kg)
    with contextlib.redirect_stdout(io.StringIO()) as o:
        got = m._spec_gate_expected_part(env, "Projects/丙_計劃.md", text, "high")
    check("x2 ②風險高:只剩人裁條款、origin ai → 印提醒、不擋", got is None and "AI 依對話核可代跑" in o.getvalue() and "S1" in o.getvalue(), o.getvalue()[-400:])
    gl.write_text(ev("human", "", plan="Projects/丙_計劃.md", cid="S1"), encoding="utf-8")
    with contextlib.redirect_stdout(io.StringIO()) as o:
        got = m._spec_gate_expected_part(env, "Projects/丙_計劃.md", text, "high")
    check("x2 ②★對照★ 風險高、origin human → 不印", got is None and "AI 依對話核可代跑" not in o.getvalue(), o.getvalue()[-400:])
