# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_113_choice_kill:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──



# ── 選擇點變異平行(Projects/選擇點變異平行_計劃):旋鈕與份數、分疊、子程序、停止標記、合計、帳與統計、治理帳單次寫出 ──
# 判準來源:計劃〈驗收條款〉S1–S40(S14 是手動驗收)與〈預期值表〉各列;輸入照抄、預期照抄。

def _ckp_gate_repo():
    """治理帳單次寫出的臨時 repo:有 docs/(帳不存在)→ 根目錄。"""
    root = Path(tempfile.mkdtemp(prefix="gctl-ckp-"))
    (root / "docs").mkdir()
    return root


def t_choice_kill_parallel_ledger_short_write():
    """[選擇點變異平行 S28] _gate_event 那次 os.write 只寫出一部分 → 回 False、呼叫端照現行印寫不進去的提醒;_local_ledger_append 短寫照現行回 False;
    _ledger_write_once 開檔丟例外 → (False, 原因) 不往外丟;帳檔不存在時 _gate_event 新建的檔跟舊寫法 open(…, "a") 在同一個 umask 下權限相同。
    判準來源:計劃預期值表 S28 列(_local_ledger_append 核長度判法、_regular_own_fd 的 0o666)。翻紅釘:不核寫入長度 → 短寫那兩條紅;
    開檔例外往外丟 → 例外那條紅;新檔權限寫死 0o600 → 權限那條紅。"""
    import contextlib, io
    m = _load_lumos_inproc()
    real = _os_mod.write

    def short(fd, data):
        if isinstance(data, (bytes, bytearray)) and b"ckp-short" in data:
            return real(fd, bytes(data[:len(data) // 2]))
        return real(fd, data)
    root = _ckp_gate_repo()
    try:
        _os_mod.write = short
        err = io.StringIO()
        try:
            with contextlib.redirect_stderr(err):
                ok = m._gate_event(root, "choice-kill", "run", "ckp-short 一筆", head_sha="a" * 40)
                ok2 = m._gate_event_or_warn(root, "choice-kill", "run", "ckp-short 兩筆", head_sha="a" * 40)
            loc = root / "docs" / "local.jsonl"
            ok3 = m._local_ledger_append(loc, "ckp-short 本機帳\n")
        finally:
            _os_mod.write = real
        check("S28 _gate_event 短寫 → False", ok is False, repr(ok))
        check("S28 _gate_event_or_warn 短寫 → False 並印 telemetry-write-failed", ok2 is False and "telemetry-write-failed" in err.getvalue(), err.getvalue()[-300:])
        check("S28 _local_ledger_append 短寫 → False", ok3 is False, repr(ok3))
        try:
            got = m._ledger_write_once(root / "沒有這層" / "x.jsonl", b"{}\n", _os_mod.O_WRONLY | _os_mod.O_APPEND | _os_mod.O_CREAT)
            check("S28 _ledger_write_once 開檔丟例外 → (False, 原因) 不往外丟", got[0] is False and isinstance(got[1], str) and got[1], repr(got))
        except Exception as e:
            check("S28 _ledger_write_once 開檔丟例外 → (False, 原因) 不往外丟", False, repr(e))
        # 逐條件補(代碼審 r2 整族掃):opener 回 None(本機帳的 _regular_own_fd 擋到捷徑)→ (False, 原因)、不丟例外;路徑含 NUL(os.open 丟 ValueError)→ 同樣不往外丟
        try:
            got = m._ledger_write_once(root / "docs" / "none.jsonl", b"{}\n", _os_mod.O_WRONLY | _os_mod.O_APPEND | _os_mod.O_CREAT, opener=lambda *a: None)
        except Exception as e:   # noqa: BLE001 — 被改壞時丟什麼都要接住、變成紅斷言
            got = repr(e)
        check("S28 opener 回 None → (False, 原因)、不寫檔", isinstance(got, tuple) and got[0] is False and "開不了" in got[1]
              and not (root / "docs" / "none.jsonl").exists(), repr(got))
        try:
            got = m._ledger_write_once(str(root / "docs" / "a\0b.jsonl"), b"{}\n", _os_mod.O_WRONLY | _os_mod.O_APPEND | _os_mod.O_CREAT)
        except Exception as e:   # noqa: BLE001 — 被改壞時丟什麼都要接住、變成紅斷言
            got = repr(e)
        check("S28 路徑含 NUL(os.open 丟 ValueError)→ (False, 原因)、不往外丟", isinstance(got, tuple) and got[0] is False and got[1], repr(got))
        tgt = root / "docs" / "target.jsonl"
        tgt.write_text("", encoding="utf-8")
        lnk = root / "docs" / "link.jsonl"
        _os_mod.symlink(tgt, lnk)
        check("S28 本機帳是捷徑 → _local_ledger_append 回 False、捷徑指到的檔沒被寫", m._local_ledger_append(lnk, "x\n") is False and tgt.read_text(encoding="utf-8") == "")
        got = m._ledger_write_once(root / "docs" / "ok.jsonl", b"{\"a\": 1}\n", _os_mod.O_WRONLY | _os_mod.O_APPEND | _os_mod.O_CREAT)
        check("S28 _ledger_write_once 正常寫 → (True, '') 而且位元組原樣", got == (True, "") and (root / "docs" / "ok.jsonl").read_bytes() == b"{\"a\": 1}\n", repr(got))
        old = _os_mod.umask(0o027)
        try:
            gp = root / "docs" / ".governance-log.jsonl"
            gp.unlink(missing_ok=True)
            m._gate_event(root, "choice-kill", "run", "權限", head_sha="a" * 40)
            ref = root / "ref.jsonl"
            with open(ref, "a", encoding="utf-8") as fh:
                fh.write("x\n")
            check("S28 帳檔不存在時新建的檔權限跟 open(…, 'a') 相同(umask 027 → 0o640)",
                  (gp.stat().st_mode & 0o777) == (ref.stat().st_mode & 0o777) == 0o640, f"{oct(gp.stat().st_mode)} {oct(ref.stat().st_mode)}")
        finally:
            _os_mod.umask(old)
    finally:
        _ck_cleanup(root)


_CKP_APPEND = r'''import importlib.machinery, importlib.util, os, sys, time
loader = importlib.machinery.SourceFileLoader("_lumos_ckp", sys.argv[1])
spec = importlib.util.spec_from_loader("_lumos_ckp", loader)
m = importlib.util.module_from_spec(spec)
loader.exec_module(m)
root, who, go = sys.argv[2], int(sys.argv[3]), sys.argv[4]
open(f"{go}.ready{who}", "w").close()   # 載完模組才報到:父程序等三支都報到才放行(代碼審 r2 T2)
while not os.path.exists(go):
    time.sleep(0.005)
bad = 0
for i in range(300):
    pad = "x" * (4000 if i % 15 == 0 and i < 300 else 0)
    if i % 30 == 7:
        pad = "y" * 9000
    if m._gate_event(root, "choice-kill", "run", f"p{who} 第 {i} 筆", head_sha="a" * 40, extra={"who": who, "i": i, "pad": pad}) is not True:
        bad += 1
sys.exit(1 if bad else 0)
'''


_CKP_HEAL = r'''import importlib.machinery, importlib.util, sys
loader = importlib.machinery.SourceFileLoader("_lumos_ckh", sys.argv[1])
spec = importlib.util.spec_from_loader("_lumos_ckh", loader)
m = importlib.util.module_from_spec(spec)
loader.exec_module(m)
open(sys.argv[3], "w").close()
ok = m._gate_event(sys.argv[2], "choice-kill", "run", "子程序那筆", head_sha="a" * 40, extra={"who": "child"})
sys.exit(0 if ok is True else 1)
'''


def t_gate_event_heal_waits_for_writer():
    """[選擇點變異平行 S19 補] 帳尾補換行要跟寫入在同一把鎖裡判:另一個程序拿著帳檔的獨佔鎖、只寫了半行時,_gate_event 要等它寫完
    → 帳裡兩行都能解析、沒有空行。另案:帳尾真的是半行(沒人拿鎖、上一次寫一半)→ 照舊先補一個換行,新事件自成一行。
    判準來源:2026-12-04 PR CI 的 S19 紅(Linux 上一大行的檔長一頁頁長上去,鎖外看帳尾讀到寫到一半的行、多補換行,900 行多出 12 行空行)。
    翻紅釘:_gate_event 不帶 heal(改回鎖外先看帳尾)→ 第一條紅(子程序沒等、多補換行);_ledger_heal_locked 不拿鎖 → 第一條紅;
    鎖內不補換行 → 另案那條紅。Windows 沒有 fcntl,不跑。"""
    import json as _j
    try:
        import fcntl as _fc
    except ImportError:
        check("Windows 沒有 fcntl,這支不跑", True, "")
        return
    root = _ckp_gate_repo()
    proc = None
    try:
        led = root / "docs" / ".governance-log.jsonl"
        led.write_bytes(b'{"seed": 0}\n')
        fd = _os_mod.open(str(led), _os_mod.O_WRONLY | _os_mod.O_APPEND)
        try:
            _fc.flock(fd, _fc.LOCK_EX)
            _os_mod.write(fd, b'{"half": ')                      # 拿著鎖、只寫了半行
            ready = root / "ready"
            script = root / "app.py"
            script.write_text(_CKP_HEAL, encoding="utf-8")
            proc = subprocess.Popen([sys.executable, str(script), GRAPHCTL, str(root), str(ready)], stdin=subprocess.DEVNULL,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            _ckp_wait(lambda: ready.exists() or proc.poll() is not None, 120)
            _ckp_wait(lambda: proc.poll() is not None, 2)     # 沒拿鎖的寫法 2 秒內早寫完了;有鎖的會一直等
            _os_mod.write(fd, b'1}\n')
        finally:
            _os_mod.close(fd)                                      # 關檔放鎖
        rc = proc.wait(timeout=60)
        lines = led.read_bytes().split(b"\n")
        parsed = []
        for ln in lines[:-1]:
            try:
                parsed.append(_j.loads(ln.decode("utf-8")))
            except ValueError:
                parsed.append(None)
        check("★別的程序拿著鎖寫半行時,_gate_event 等它寫完:三行都能解析、沒有空行★",
              rc == 0 and len(parsed) == 3 and None not in parsed and parsed[1] == {"half": 1} and parsed[2].get("who") == "child",
              f"rc={rc} 行={lines!r}"[:400])
        led.write_bytes(b'{"seed": 0}\n{"torn": ')               # 另案:上一次真的寫一半、沒人拿鎖
        ok = _load_lumos_inproc()._gate_event(str(root), "choice-kill", "run", "另案那筆", head_sha="a" * 40, extra={"who": "solo"})
        tail = led.read_bytes().split(b"\n")
        check("另案:帳尾真的是半行 → 先補一個換行,新事件自成一行、能解析",
              ok is True and len(tail) == 4 and tail[3] == b"" and _j.loads(tail[2].decode("utf-8")).get("who") == "solo",
              repr(tail)[:300])
    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            proc.wait()
        _ck_cleanup(root)


def t_gate_event_concurrent_append():
    """[選擇點變異平行 S19] 3 個真程序同時經 _gate_event 對同一份 .governance-log.jsonl 各追加 300 行(各含 20 行約 4000 位元組、10 行約 9000 位元組)
    → 讀回恰好 900 行、每行都能解析、內容與寫入的逐行相同;另案其他四個寫入器(_append_governance_log、_codeloop_gov_log、_codeloop_gov_append、
    _drift_ledger_append)寫出的位元組與回傳值跟改動前相同。判準來源:計劃預期值表 S19 列(〈範圍〉9;nullprogram 附加寫入文)。
    誠實邊界:POSIX 不保證一般檔附加寫不交錯,這是本機實測(〈天花板〉);翻紅釘:改成逐段寫(每 1000 位元組一次 os.write)→ 交錯行解析失敗而紅。"""
    import json as _j
    root = _ckp_gate_repo()
    procs = []
    try:
        go = root / "go"
        script = root / "app.py"
        script.write_text(_CKP_APPEND, encoding="utf-8")
        for who in range(3):
            procs.append(subprocess.Popen([sys.executable, str(script), GRAPHCTL, str(root), str(who), str(go)], stdin=subprocess.DEVNULL,
                                          stdout=subprocess.PIPE, stderr=subprocess.PIPE))
        # 起跑柵欄:三支都寫了報到檔(模組已載完)才放行,不靠固定睡多久(機器忙時載得慢,固定睡會讓三支錯開、逐段寫的改壞抓不到;代碼審 r2 T2)
        ready = _ckp_wait(lambda: all(Path(f"{go}.ready{w}").exists() for w in range(3)) or any(p.poll() is not None for p in procs), 120)
        check("★前置★ 三支都載完模組、報到後才一起開跑", ready and all(Path(f"{go}.ready{w}").exists() for w in range(3)),
              [Path(f"{go}.ready{w}").exists() for w in range(3)])
        go.write_text("", encoding="utf-8")
        rcs = [p.wait(timeout=240) for p in procs]
        raw = (root / "docs" / ".governance-log.jsonl").read_bytes()
        lines = raw.split(b"\n")
        check("S19 結尾是換行、恰好 900 行", raw.endswith(b"\n") and len(lines) == 901 and rcs == [0, 0, 0], f"rc={rcs} 行數={len(lines) - 1}")
        got, bad = set(), 0
        for ln in lines[:-1]:
            try:
                d = _j.loads(ln.decode("utf-8"))
            except ValueError:
                bad += 1
                continue
            i, who = d.get("i"), d.get("who")
            want = 9000 if i % 30 == 7 else (4000 if i % 15 == 0 else 0)
            if len(d.get("pad", "")) != want or d.get("note") != f"p{who} 第 {i} 筆":
                bad += 1
            got.add((who, i))
        check("S19 每行都能解析、內容與寫入的逐行相同(3×300 組全在)", bad == 0 and got == {(w, i) for w in range(3) for i in range(300)},
              f"壞 {bad} 行、少 {len({(w, i) for w in range(3) for i in range(300)} - got)} 組")
        big = sum(1 for i in range(300) if i % 30 == 7), sum(1 for i in range(300) if i % 15 == 0 and i % 30 != 7)
        check("S19 每程序 10 行 9000 位元組、20 行 4000 位元組", big == (10, 20), repr(big))
    finally:
        for p in procs:
            if p.poll() is None:
                p.kill()
                p.wait()
        _ck_cleanup(root)
    # 另案:其他四個寫入器(這次不改)寫出的位元組與回傳值照舊
    m = _load_lumos_inproc()
    root = _ckp_gate_repo()
    try:
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "x"], check=True)
        vault = root / "docs" / "kn"
        vault.mkdir()
        gp = root / "docs" / ".governance-log.jsonl"
        m._append_governance_log(vault, [{"gate": "check-x", "kind": "blocked", "hard": True, "note": "甲"}])
        d1 = _j.loads(gp.read_bytes().decode("utf-8"))
        check("S19 另案 _append_governance_log 一筆一行、欄位照舊", gp.read_bytes().count(b"\n") == 1 and d1.get("gate") == "check-x" and d1.get("note") == "甲"
              and set(d1) == {"ts", "commit", "gate", "kind", "hard", "note"}, repr(d1))
        n0 = len(gp.read_bytes())
        r2 = m._codeloop_gov_log(root, "br", "pass", "乙", "b" * 40, "2026-12-03T00:00:00+08:00", loop="L")
        ev2 = {"ts": "2026-12-03T00:00:00+08:00", "commit": "b" * 7, "gate": "code-loop", "kind": "pass", "hard": False, "nodes": ["L"],
               "detail": "乙", "branch": "br", "head_sha": "b" * 40}
        check("S19 另案 _codeloop_gov_log 回 True(寫成了)、寫出的位元組 = json.dumps(事件)+換行", r2 is True
              and gp.read_bytes()[n0:] == (_j.dumps(ev2, ensure_ascii=False) + "\n").encode("utf-8"), repr(gp.read_bytes()[n0:][:200]))
        n0 = len(gp.read_bytes())
        ev3 = {"gate": "code-loop", "kind": "dispositions", "x": "丙"}
        r3 = m._codeloop_gov_append(root, ev3)
        check("S19 另案 _codeloop_gov_append 回 (True, '')、位元組 = json.dumps(事件)+換行", r3 == (True, "")
              and gp.read_bytes()[n0:] == (_j.dumps(ev3, ensure_ascii=False) + "\n").encode("utf-8"), repr(r3))
        rc4 = m._drift_ledger_append(root, "docs/drift.jsonl", {"id": "ckp1", "k": "丁"})
        b4 = (root / "docs" / "drift.jsonl").read_bytes()
        check("S19 另案 _drift_ledger_append 回 0、一行可解析的 JSON", rc4 == 0 and b4.endswith(b"\n") and _j.loads(b4.decode("utf-8")).get("k") == "丁",
              f"{rc4} {b4[:120]!r}")
    finally:
        _ck_cleanup(root)


def _ckp_cfg(par=None, block=True, share=None, extra=None):
    """平行測試的平台設定:_CK_CFG 加 choice_kill 區塊(block=False 不寫區塊;par/share 是 None 時不寫那個鍵)。"""
    cfg = dict(_CK_CFG, **(extra or {}))
    if block:
        ck = {}
        if par is not None:
            ck["parallel"] = par
        if share is not None:
            ck["share_cpus"] = share
        cfg["choice_kill"] = ck
    return cfg


def _ckp_cfg_root(cfg):
    """只有 .lumos/config.json 的臨時資料夾(解析旋鈕用)。"""
    import json as _j
    root = Path(tempfile.mkdtemp(prefix="gctl-ckp-"))
    (root / ".lumos").mkdir()
    (root / ".lumos" / "config.json").write_text(_j.dumps(cfg), encoding="utf-8")
    return root


def t_choice_kill_parallel_config_values():
    """[選擇點變異平行 S1] choice_kill.parallel 沒寫、1、0、-2、true、2.0、"2"、17 → 一份;不合法值各印一行提醒、同值同程序只一次;parallel 2 而 share_cpus 0 →
    照預設 5 並提醒;合約測試閘 bound_tests.parallel 同一組值的份數與提醒跟改動前逐字相同、_bound_tests_parallel(root) 單參數可呼叫;兩個區塊都寫 "4" → 各提醒一次、
    各自點名自己的區塊;另案設定 17 真跑 choice-kill → 走單份(run 那筆沒有 shard)。判準來源:計劃預期值表 S1 列([[Projects/合約測試閘並行執行_計劃]] S2 的同一組值)。
    翻紅釘:提醒去重鍵不帶區塊名 → 兩區塊那條紅;字面寫死 bound_tests → choice_kill 那句紅。"""
    import contextlib, io
    m = _load_lumos_inproc()
    roots = []
    try:
        vals = [(None, 1, False), (1, 1, False), (0, 1, True), (-2, 1, True), (True, 1, True), (2.0, 1, True), ("2", 1, True), (17, 1, True), (2, 2, False), (16, 16, False)]
        for v, want, warns in vals:
            for blk, fn in (("choice_kill", m._choice_kill_parallel), ("bound_tests", m._bound_tests_parallel)):
                m._BT_PARALLEL_WARNED.clear()
                root = _ckp_cfg_root({blk: ({} if v is None else {"parallel": v})})
                roots.append(root)
                err = io.StringIO()
                with contextlib.redirect_stderr(err):
                    got = fn(root)
                    fn(root)
                lines = [x for x in err.getvalue().splitlines() if x]
                ok = got == want and len(lines) == (1 if warns else 0) and all(f"{blk}.parallel" in x for x in lines)
                check(f"S1 {blk}.parallel = {v!r} → {want} 份、{'一行提醒(同值只一次)' if warns else '不出聲'}", ok, f"{got} {lines}")
        # 合約測試閘的提醒字面逐字不變(改動前的字面照抄)
        m._BT_PARALLEL_WARNED.clear()
        root = _ckp_cfg_root({"bound_tests": {"parallel": "4"}})
        roots.append(root)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            m._bound_tests_parallel(root)
        check("S1 bound_tests.parallel \"4\" 的提醒逐字跟改動前相同", err.getvalue() == "提醒:.lumos/config.json 的 bound_tests.parallel 是 '4',只認 2 到 16 的整數,這次一支一支跑(當成 1)\n",
              repr(err.getvalue()))
        m._BT_PARALLEL_WARNED.clear()
        root = _ckp_cfg_root({"bound_tests": [3]})
        roots.append(root)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            m._bound_tests_parallel(root)
        check("S1 bound_tests 不是物件的提醒逐字跟改動前相同", err.getvalue() == "提醒:.lumos/config.json 的 bound_tests 要是一個物件(例如 {\"parallel\": 4}),現在是 [3],這次一支一支跑\n",
              repr(err.getvalue()))
        # 兩個區塊同一個錯值:各提醒一次、各點名自己的區塊
        m._BT_PARALLEL_WARNED.clear()
        root = _ckp_cfg_root({"bound_tests": {"parallel": "4"}, "choice_kill": {"parallel": "4"}})
        roots.append(root)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            a, b = m._bound_tests_parallel(root), m._choice_kill_parallel(root)
            m._bound_tests_parallel(root), m._choice_kill_parallel(root)
        lines = [x for x in err.getvalue().splitlines() if x]
        check("S1 兩區塊都寫 \"4\" → 各提醒一次、各點名自己的區塊", (a, b) == (1, 1) and len(lines) == 2 and "bound_tests.parallel" in lines[0]
              and "choice_kill.parallel" in lines[1] and "bound_tests" not in lines[1], repr(lines))
        # share_cpus 不是正整數而 parallel ≥ 2 → 照預設算並提醒一行
        for sv in (0, -1, "5", 2.5, True):
            m._BT_PARALLEL_WARNED.clear()
            root = _ckp_cfg_root({"choice_kill": {"parallel": 2, "share_cpus": sv}})
            roots.append(root)
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                got = m._choice_kill_share_cpus(root)
                m._choice_kill_share_cpus(root)
            lines = [x for x in err.getvalue().splitlines() if x]
            check(f"S1 share_cpus = {sv!r} → 照預設 5、提醒一行", got == 5 and len(lines) == 1 and "choice_kill.share_cpus" in lines[0], f"{got} {lines}")
        root = _ckp_cfg_root({"choice_kill": {"parallel": 2, "share_cpus": 3}})
        roots.append(root)
        check("S1 share_cpus = 3 → 3", m._choice_kill_share_cpus(root) == 3)
        # 逐條件補(代碼審 r2 整族掃):設定檔最上層是清單、choice_kill 區塊不是物件 → 不當掉、照預設(parallel 1、share_cpus 5)
        for cfg in ([4], {"choice_kill": [4]}, {"choice_kill": "x"}):
            m._BT_PARALLEL_WARNED.clear()
            root = _ckp_cfg_root(cfg)
            roots.append(root)
            err = io.StringIO()
            try:
                with contextlib.redirect_stderr(err):
                    got = (m._choice_kill_parallel(root), m._choice_kill_share_cpus(root))
            except Exception as e:   # noqa: BLE001 — 被改壞時丟什麼都要接住、變成紅斷言
                got = repr(e)
            check(f"S1 設定 {cfg!r} → parallel 1、share_cpus 5、不當掉", got == (1, 5), f"{got} {err.getvalue()[-200:]}")
        # 設定 17 真跑:走單份
        root, fake = _ck_repo(2, {"alphaCase": {"kill": [1, 2]}}, config=_ckp_cfg(17))
        roots += [root, fake]
        r = _ck_run(root, fake, PYTHON_CPU_COUNT="64")
        runs = _ck_gov(root, kind="run")
        check("S1 設定 17 真跑 → 一份(一筆 run、沒有 shard)、提醒一行", len(runs) == 1 and "shard" not in runs[0]
              and r.stderr.count("choice_kill.parallel") == 1, f"rc={r.returncode} {runs}\n{r.stderr[-400:]}")
    finally:
        _ck_cleanup(*roots)


def _ckp_cg(tmp, own, layers, mount=None):
    """假 cgroup v2:/proc/self/cgroup 寫 0::/<own>;layers={相對路徑: cpu.max 內容或 None(目錄在、檔不在)};mount 是掛載點本身的 cpu.max(None 不寫)。
    → (proc 檔, 掛載點)。"""
    cg = tmp / "cg"
    cg.mkdir(parents=True, exist_ok=True)
    proc = tmp / "proc-cgroup"
    proc.write_text(f"0::/{own}\n", encoding="utf-8")
    for rel, txt in layers.items():
        d = cg / rel if rel else cg
        d.mkdir(parents=True, exist_ok=True)
        if txt is not None:
            (d / "cpu.max").write_text(txt + "\n", encoding="utf-8")
    if mount is not None:
        (cg / "cpu.max").write_text(mount + "\n", encoding="utf-8")
    return proc, cg


def t_choice_kill_shares_cap():
    """[選擇點變異平行 S2] 份數純函式 (3, 7, 10, 5) → 2 份並說 CPU 是瓶頸;16 核 → 3;壞法 1 → 1;核數讀不到 → 1 附原因。讀資源那支:process_cpu_count 10 加
    自己那層 cpu.max 400000 100000 → 4、max 100000 → 10;自己那層缺檔、父層 200000 100000 → 2;每層都缺 → 10;自己那層目錄不存在、掛載點 300000 100000 → 3;
    掛載點也讀不到 → 讀不到(份數 1)附原因;0 100000、abc、100000 0 → 讀不到附原因;Windows → 讀不到附原因;PYTHON_CPU_COUNT 有設 → 多一行「可用核數來自環境覆蓋」;
    記憶體提醒:2 份、實體記憶體 8GB → 「可能不夠」。判準來源:計劃預期值表 S2 列(量測峰值 458%、Linux cgroup v2 文件、OpenJDK 郵件串、Python 文件)。
    翻紅釘:只讀自己那層 → 父層那條紅;內容壞掉當不限 → abc 那條紅;不取 min → 400000 那條紅。"""
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckp-"))
    try:
        n, why = m._choice_shard_count(3, 7, 10, 5)
        check("S2 (3, 7, 10, 5) → 2 份、說明 CPU 是瓶頸", n == 2 and "CPU 只夠 2 份" in why and "要求 3 份" in why and "choice_kill.share_cpus" in why, f"{n} {why!r}")
        check("S2 16 核 → 3 份", m._choice_shard_count(3, 7, 16, 5)[0] == 3)
        check("S2 壞法 1 個 → 1 份", m._choice_shard_count(3, 1, 16, 5)[0] == 1)
        n, why = m._choice_shard_count(3, 7, None, 5)
        check("S2 核數讀不到 → 1 份附原因", n == 1 and why, f"{n} {why!r}")
        check("S2 CPU 只夠 0 份 → 至少 1", m._choice_shard_count(4, 7, 4, 5)[0] == 1)
        # 「CPU 只夠」只在 CPU 比設定值與壞法數都少時印(代碼審 r2 T1):瓶頸是壞法數、或 CPU 正好等於設定值時都不印
        n, why = m._choice_shard_count(3, 1, 10, 5)
        check("S2 (3, 1, 10, 5):CPU 夠 2 份、壞法只有 1 個 → 1 份、不印「CPU 只夠」(瓶頸是壞法數)", n == 1 and why == "", f"{n} {why!r}")
        n, why = m._choice_shard_count(2, 7, 10, 5)
        check("S2 (2, 7, 10, 5):CPU 夠 2 份、正好等於設定值 → 2 份、不印", n == 2 and why == "", f"{n} {why!r}")
        n, why = m._choice_shard_count(3, 2, 5, 5)
        check("S2 (3, 2, 5, 5):CPU 只夠 1 份、比設定值與壞法數都少 → 1 份、印「CPU 只夠 1 份」", n == 1 and "CPU 只夠 1 份" in why, f"{n} {why!r}")

        def cpus(own, layers, mount=None, count=10, osname="posix", environ=None):
            d = tmp / f"c{len(list(tmp.iterdir()))}"
            d.mkdir()
            proc, cg = _ckp_cg(d, own, layers, mount)
            return m._choice_shard_cpus(proc_cgroup=proc, cg_root=cg, count=lambda: count, osname=osname, plat="linux", environ=environ or {})
        got = cpus("a/b", {"a": None, "a/b": "400000 100000"})
        check("S2 自己那層 400000 100000 → 4", got[0] == 4, repr(got))
        got = cpus("a/b", {"a": None, "a/b": "max 100000"})
        check("S2 自己那層 max 100000 → 10(不限)", got[0] == 10, repr(got))
        got = cpus("a/b", {"a": "200000 100000", "a/b": None})
        check("S2 自己那層缺檔、父層 200000 100000 → 2", got[0] == 2, repr(got))
        got = cpus("a/b", {"a": None, "a/b": None})
        check("S2 每一層都缺檔 → 10", got[0] == 10, repr(got))
        got = cpus("x/y", {}, mount="300000 100000")
        check("S2 自己那層目錄不存在、掛載點 300000 100000 → 3", got[0] == 3, repr(got))
        got = cpus("x/y", {})
        check("S2 自己那層不存在、掛載點也讀不到 → 讀不到附原因", got[0] is None and got[1], repr(got))
        for bad in ("0 100000", "abc", "100000 0", "200000 100000 7"):   # 三欄也算壞(代碼審 r2 整族掃)
            got = cpus("a", {"a": bad})
            check(f"S2 cpu.max {bad!r} → 讀不到附原因", got[0] is None and any("cpu.max" in x for x in got[1]), repr(got))
        # 逐條件補(代碼審 r2 整族掃):自己那層比父層小 → 取小;自己那層不在、掛載點內容壞 → 讀不到附原因;非 Linux 有 cgroup 檔也不讀;PYTHON_CPU_COUNT=0 不印覆蓋
        got = cpus("a/b", {"a": "400000 100000", "a/b": "200000 100000"})
        check("S2 自己那層 2 核、父層 4 核 → 取小 2", got[0] == 2, repr(got))
        # 取小的另一側(代碼審 r3 T1):父層比自己那層小——沿路徑往上先讀到的是自己那層 4,「第一個讀到就算」會回 4
        got = cpus("a/b", {"a": "200000 100000", "a/b": "400000 100000"})
        check("S2 自己那層 4 核、父層 2 核 → 取小 2(不是第一個讀到的 4)", got[0] == 2, repr(got))
        got = cpus("a/b/c", {"a": "300000 100000", "a/b": None, "a/b/c": "500000 100000"})
        check("S2 三層:自己 5 核、中間缺檔、祖父 3 核 → 3(缺檔那層不中斷往上找)", got[0] == 3, repr(got))
        got = cpus("x/y", {}, mount="abc")
        check("S2 自己那層不在、掛載點 cpu.max 壞 → 讀不到附原因", got[0] is None and any("掛載點" in x for x in got[1]), repr(got))
        d = tmp / "mac"
        d.mkdir()
        proc, cg = _ckp_cg(d, "a", {"a": "100000 100000"})
        got = m._choice_shard_cpus(proc_cgroup=proc, cg_root=cg, count=lambda: 10, osname="posix", plat="darwin", environ={})
        check("S2 非 Linux 就算有 cgroup 檔(限 1 核)也不讀 → 10", got == (10, []), repr(got))
        got = cpus("a", {"a": None}, environ={"PYTHON_CPU_COUNT": "0"}, count=10)
        check("S2 PYTHON_CPU_COUNT=0 → 不是正整數、不印覆蓋", not any("環境覆蓋" in x for x in got[1]), repr(got))
        got = cpus("a", {"a": "150000 100000"})
        check("S2 150000 100000 → 無條件進位 2", got[0] == 2, repr(got))
        got = cpus("a", {"a": None}, osname="nt")
        check("S2 Windows → 讀不到附原因", got[0] is None and got[1], repr(got))
        got = cpus("a", {"a": None}, count=None)
        check("S2 process_cpu_count 回 None → 讀不到附原因", got[0] is None and got[1], repr(got))
        got = cpus("a", {"a": None}, environ={"PYTHON_CPU_COUNT": "6"}, count=6)
        check("S2 PYTHON_CPU_COUNT=6 → 多一行「可用核數來自環境覆蓋 PYTHON_CPU_COUNT=6」", got[0] == 6
              and "可用核數來自環境覆蓋 PYTHON_CPU_COUNT=6" in got[1], repr(got))
        # 只有正整數才是真的覆蓋;default 等於沒覆蓋,不印(代碼審 r2 E2)
        got = cpus("a", {"a": None}, environ={"PYTHON_CPU_COUNT": "default"}, count=10)
        check("S2 PYTHON_CPU_COUNT=default → 不印「來自環境覆蓋」", got[0] == 10 and not any("環境覆蓋" in x for x in got[1]), repr(got))
        got = cpus("a", {"a": None}, environ={"PYTHON_CPU_COUNT": " 4"}, count=4)
        check("S2 PYTHON_CPU_COUNT=' 4'(前後空白的正整數)→ 印「來自環境覆蓋」", got[0] == 4 and any("環境覆蓋" in x for x in got[1]), repr(got))
        # 照 Python 的認法(代碼審 r3 K1):去空白後 +?[0-9]+ 且 ≥ 1 才是覆蓋。+4 Python 認成 4 → 印;+0、0 不是正數 → 不印;1 是最小的正整數 → 印
        for v, want in (("+4", True), ("1", True), ("+0", False), ("0", False), ("default", False), ("+", False), ("4x", False)):
            got = cpus("a", {"a": None}, environ={"PYTHON_CPU_COUNT": v}, count=4)
            check(f"S2 PYTHON_CPU_COUNT={v!r} → {'印' if want else '不印'}「來自環境覆蓋」", any("環境覆蓋" in x for x in got[1]) is want, repr(got))
        got = m._choice_shard_cpus(proc_cgroup=tmp / "沒有", cg_root=tmp / "沒有", count=lambda: 10, osname="posix", plat="darwin", environ={})
        check("S2 非 Linux(macOS)→ 只看 process_cpu_count", got == (10, []), repr(got))
        ln = m._choice_shard_mem_line(2, phys=8 * 1024 ** 3)
        check("S2 2 份、實體記憶體 8GB → 記憶體提醒「可能不夠」", "可能不夠" in ln and "8" in ln, ln)
        ln = m._choice_shard_mem_line(2, phys=32 * 1024 ** 3)
        check("S2 2 份、32GB → 一行提醒、不說可能不夠", "可能不夠" not in ln and "5GB" in ln and "32" in ln, ln)
        check("S2 讀不到實體記憶體 → 寫讀不到", "讀不到" in m._choice_shard_mem_line(2, phys=-1))
        check("S2 記憶體提醒寫明容器內以 cgroup 記憶體限額為準、這裡沒讀(代碼審 r1 R1)", "cgroup 記憶體限額為準" in m._choice_shard_mem_line(2, phys=8 * 1024 ** 3))
    finally:
        _ck_cleanup(tmp)


def t_choice_kill_parallel_shares_inputs():
    """[選擇點變異平行 S25] 壞法 7、--max-mutants 2、設定 4、可用核數充足 → 開 2 份(run 兩筆 shard 1/2、2/2);設定 1 → _choice_shard_cpus 一次都沒被呼叫。
    判準來源:計劃預期值表 S25 列(〈範圍〉1 份數用截斷後的壞法數)。翻紅釘:份數用截斷前的壞法數 → 4 份那條紅;設定 1 也讀資源 → 呼叫次數那條紅。"""
    m = _load_lumos_inproc()
    roots = []
    try:
        root, fake = _ck_repo(7, {"alphaCase": {}}, config=_ckp_cfg(4))
        roots += [root, fake]
        r = _ck_run(root, fake, "--max-mutants", "2", PYTHON_CPU_COUNT="64")
        runs = _ck_gov(root, kind="run")
        check("S25 壞法 7、--max-mutants 2、設定 4 → 2 份", sorted(x.get("shard") for x in runs) == ["1/2", "2/2"], f"rc={r.returncode} {runs}\n{r.stdout[-600:]}{r.stderr[-400:]}")
        calls = []
        real = m._choice_shard_cpus
        m._choice_shard_cpus = lambda *a, **k: calls.append(1) or (64, [])
        try:
            root1 = _ckp_cfg_root({"choice_kill": {"parallel": 1}})
            roots.append(root1)
            got = m._choice_shard_plan(root1, 7, 600.0)
            n1 = len(calls)   # 設定 1 那次呼叫後當場記下次數(條款字面「一次都沒被呼叫」;代碼審 r2 T4)
            root4 = _ckp_cfg_root({"choice_kill": {"parallel": 4}})
            roots.append(root4)
            got4 = m._choice_shard_plan(root4, 2, 600.0)
        finally:
            m._choice_shard_cpus = real
        check("S25 設定 1 → 1 份、_choice_shard_cpus 呼叫 0 次", got[0] == 1 and n1 == 0, f"{got} 次數={n1}")
        check("★對照★ 設定 4 → 2 份、_choice_shard_cpus 呼叫 1 次(替身真的接上了)", got4[0] == 2 and len(calls) == 1, f"{got4} 次數={len(calls)}")
        # 讀資源那支已經說了為什麼讀不到(例:Windows)→ 只印那一句,不再多印「可用核數讀不到,這次只開一份」(代碼審 r2 整族掃)
        m._choice_shard_cpus = lambda *a, **k: (None, ["Windows 不平行(…),這次只開一份"])
        try:
            got5 = m._choice_shard_plan(root4, 7, 600.0)
        finally:
            m._choice_shard_cpus = real
        check("S25 讀資源那支回讀不到並附原因 → 1 份、只印那一句", got5[0] == 1 and got5[1]["lines"] == ["Windows 不平行(…),這次只開一份"], repr(got5))
    finally:
        _ck_cleanup(*roots)


def _ckp_gov_ev(kind="run", ts="2026-12-01T10:00:00", **kw):
    import json as _j
    return _j.dumps({"ts": ts, "commit": "c", "gate": "choice-kill", "kind": kind, "hard": False, "nodes": [], "note": "x",
                     "token": _os_mod.urandom(8).hex(), **kw}, ensure_ascii=False) + "\n"


def _ckp_stats(rows, prefix="gctl-ckpst-"):
    """治理帳只有這幾行 → gov --stats 的選擇點段文字。"""
    import shutil
    root, vault = _stats_fixture(prefix, rows)
    try:
        out = run(vault, "gov", "--since", "9999", "--stats", expect_rc=0).stdout
        return out[out.find("改動選擇點"):] if "改動選擇點" in out else ""
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_gov_choice_stats_batch():
    """[選擇點變異平行 S12] 同一個 batch 兩筆 run(secs 300、420,exhausted_n 1、2,changed 40、40,cov_skipped 5、7,ran 3、4,interrupted false、true)
    和一筆沒有 batch 的 run(secs 900、changed 20)→ _gov_choice_merge_batches 回兩筆:合成那筆 secs 420、exhausted_n 3、changed 40、cov_skipped 12、ran 7、
    interrupted true,另一筆原樣;gov --stats 印「choice-kill 呼叫 2 次」、耗時中位數 660、改動行中位數 30;直接給函式同批一筆 ran 是 "4"(另案 batch 是整數 7)
    → 那一筆照單筆算、不併進批次。判準來源:計劃預期值表 S12 列(〈範圍〉8 合成規則)。翻紅釘:secs 改加總 → 720 那條紅;changed 加總 → 80 那條紅;
    型別不擋 → ran "4" 那條紅(或丟例外)。"""
    m = _load_lumos_inproc()

    def row(**ck):
        return {"gate": "choice-kill", "kind": "run", "ts": "2026-12-01T10:00:00", "ck": dict(ck)}
    a = row(batch="b" * 12, shard="1/2", secs=300, exhausted_n=1, changed=40, cov_skipped=5, ran=3, interrupted=False)
    b = row(batch="b" * 12, shard="2/2", secs=420, exhausted_n=2, changed=40, cov_skipped=7, ran=4, interrupted=True)
    c = row(secs=900, changed=20)
    got = m._gov_choice_merge_batches([a, b, c])
    ck0 = got[0]["ck"] if len(got) == 2 else {}
    check("S12 合成兩筆:secs 420、exhausted_n 3、changed 40、cov_skipped 12、ran 7、interrupted true", len(got) == 2
          and (ck0.get("secs"), ck0.get("exhausted_n"), ck0.get("changed"), ck0.get("cov_skipped"), ck0.get("ran"), ck0.get("interrupted")) == (420, 3, 40, 12, 7, True),
          repr([g.get("ck") for g in got]))
    check("S12 沒有 batch 的那筆原樣", len(got) == 2 and got[1]["ck"].get("secs") == 900 and got[1]["ck"].get("changed") == 20, repr(got[-1:]))
    bad = row(batch="b" * 12, shard="2/2", secs=420, exhausted_n=2, changed=40, cov_skipped=7, ran="4", interrupted=True)
    got = m._gov_choice_merge_batches([a, bad])
    check("S12 同批一筆 ran 是字串 \"4\" → 照單筆算(兩筆都在、第一筆 ran 3 沒被加)", len(got) == 2 and got[0]["ck"].get("ran") == 3 and got[1]["ck"].get("ran") == "4",
          repr([g.get("ck") for g in got]))
    a7, b7 = row(batch=7, secs=300, changed=40, ran=3), row(batch=7, secs=420, changed=40, ran=4)
    got = m._gov_choice_merge_batches([a7, b7])
    check("S12 batch 是整數 7 → 不分組、照單筆算", len(got) == 2, repr(got))
    got = m._gov_choice_merge_batches([row(batch="", secs=1), row(batch="", secs=2)])
    check("S12 batch 是空字串 → 照單筆算", len(got) == 2, repr(got))
    # 逐條件補(代碼審 r2 整族掃):secs 是小數照樣併;別的閘或不是 run 的列帶同一個 batch 不併;不是 run 的單筆不算淨秒數;
    # 型別不對沒併進批次的 batch 列照樣算「帳上有 batch 列」;淨秒數的欄位是布林不算數字
    got = m._gov_choice_merge_batches([row(batch="d" * 12, shard="1/2", secs=300.5, ran=3), row(batch="d" * 12, shard="2/2", secs=420, ran=4)])
    check("S12 同批一份 secs 是小數 300.5 → 照樣併成一筆、secs 取 420", len(got) == 1 and got[0]["ck"].get("secs") == 420 and got[0]["ck"].get("ran") == 7, repr(got))
    other = dict(row(batch="b" * 12, shard="2/2", secs=999, ran=9), gate="guard-kill")
    verdict = dict(row(batch="b" * 12, shard="2/2", secs=999, ran=9), kind="choice-kill")
    for lab, x in (("別的閘(guard-kill)", other), ("不是 run(choice-kill 判定)", verdict)):
        got = m._gov_choice_merge_batches([a, x])
        check(f"S12 {lab}的列帶同一個 batch → 不併(兩筆、合成那筆 secs 照 300)", len(got) == 2 and got[0]["ck"].get("secs") == 300 and got[0]["ck"].get("ran") == 3, repr(got))
    got = m._gov_choice_merge_batches([dict(row(secs=507, base_secs=4, cov_secs=3, ran=10), kind="choice-kill")])
    check("S12 不是 run 的單筆不算淨秒數(沒有 _net)", len(got) == 1 and "_net" not in got[0], repr(got))
    got = m._gov_choice_merge_batches([row(secs=True, base_secs=0, cov_secs=0, ran=10)])
    check("S12 secs 是布林 → 不算數字、淨秒數不合格", len(got) == 1 and got[0].get("_net") is None, repr(got))
    # 併進批次的型別守門(ok())兩側(代碼審 r3 T2):同批兩份、一份的 secs 或加總欄位是布林 → 那一份不併(照單筆),另一份自成一批;
    # 加總欄位是小數(只有 secs 收小數)→ 同樣不併;對照:兩份都是 int → 併成一筆
    for lab, kw in (("secs 是布林 True", {"secs": True}), ("ran 是布林 True", {"ran": True}), ("base_secs 是小數 1.5", {"base_secs": 1.5})):
        x1 = row(batch="e" * 12, shard="1/2", secs=300, ran=3, base_secs=1)
        x2 = row(batch="e" * 12, shard="2/2", **dict({"secs": 420, "ran": 4, "base_secs": 1}, **kw))
        got = m._gov_choice_merge_batches([x1, x2])
        check(f"S12 同批兩份、一份 {lab} → 那份不併進批次(兩筆、批次那筆只有 1 份)", len(got) == 2 and got[0].get("_batch_n") == 1
              and got[0]["ck"].get("ran") == 3 and "_batch_n" not in got[1], repr(got))
    got = m._gov_choice_merge_batches([row(batch="e" * 12, shard="1/2", secs=300, ran=3, base_secs=1), row(batch="e" * 12, shard="2/2", secs=420, ran=4, base_secs=1)])
    check("S12 ★對照★ 同批兩份都是 int → 併成一筆(2 份、ran 7)", len(got) == 1 and got[0].get("_batch_n") == 2 and got[0]["ck"].get("ran") == 7, repr(got))
    cc = m._gov_choice_counts([dict(bad, ts="2026-12-01T10:00:00")])
    check("S12 型別不對而沒併進批次的 batch 列 → 照樣算帳上有 batch 列", cc.get("has_batch") is True, repr(cc.get("has_batch")))
    seg = _ckp_stats([_ckp_gov_ev(batch="b" * 12, shard="1/2", secs=300, exhausted_n=1, changed=40, mutant_lines=10, cov_skipped=5, ran=3, interrupted=False),
                      _ckp_gov_ev(batch="b" * 12, shard="2/2", secs=420, exhausted_n=2, changed=40, mutant_lines=10, cov_skipped=7, ran=4, interrupted=True),
                      _ckp_gov_ev(secs=900, changed=20, mutant_lines=2)])
    check("S12 gov --stats:choice-kill 呼叫 2 次、耗時中位數 660 秒、改動行中位數 30", "choice-kill 呼叫 2 次" in seg and "耗時中位數 660 秒" in seg
          and "改動行中位數 30" in seg, seg[:600])


def t_choice_kill_parallel_net_secs_line():
    """[選擇點變異平行 S33] 10 筆合格單份 run(淨秒數各 50)與 10 批合格平行(每批兩份,淨秒數取大後除以合計 ran 各 30)→ 印「平行批每壞法淨秒數中位數 30 秒(10 批)
    vs 單份最近 10 筆 50 秒(合格樣本 10 筆)」;合格單份只有 9 筆 → 「單份紀錄不足 10 筆,不判」;ran 0、ran 3、缺 base_secs 的列不算、不當掉;一筆真寫進帳的
    interrupted: true 平行 run 經讀入層與 _gov_row 讀回時被排除;帳上沒有 batch 列 → 整行不印、輸出跟改動前一致;有 batch 列但合格 0 批 → 中位數印 —。
    判準來源:計劃預期值表 S33 列(〈範圍〉8、RETIRE-IF)。翻紅釘:不排除 interrupted → 批數 11 那條紅;取和不取大 → 30 變 40 那條紅;不判 ran ≥ 5 → 樣本數那條紅。"""
    def single(i, net=50, ran=10, **kw):
        # secs − base_secs − cov_secs = net × ran
        return _ckp_gov_ev(ts=f"2026-12-01T10:{i:02d}:00", secs=net * ran + 7, base_secs=4, cov_secs=3, ran=ran, changed=5, mutant_lines=5, interrupted=False, **kw)

    def batch(i, **kw):
        b = f"{i:012x}"
        # 兩份:淨 300 與 600(ran 10 與 10)→ max 600 ÷ 20 = 30
        return [_ckp_gov_ev(ts=f"2026-12-02T10:{i:02d}:00", batch=b, shard="1/2", secs=307, base_secs=4, cov_secs=3, ran=10, changed=5, mutant_lines=5, interrupted=False),
                _ckp_gov_ev(ts=f"2026-12-02T10:{i:02d}:01", batch=b, shard="2/2", secs=607, base_secs=4, cov_secs=3, ran=10, changed=5, mutant_lines=5, **kw)]
    junk = [_ckp_gov_ev(ts="2026-12-01T09:00:00", secs=100, base_secs=1, cov_secs=1, ran=0, changed=1, mutant_lines=1),
            _ckp_gov_ev(ts="2026-12-01T09:01:00", secs=100, base_secs=1, cov_secs=1, ran=3, changed=1, mutant_lines=1),
            _ckp_gov_ev(ts="2026-12-01T09:02:00", secs=100, cov_secs=1, ran=9, changed=1, mutant_lines=1),
            _ckp_gov_ev(ts="2026-12-01T09:03:00", secs=100, base_secs=1, cov_secs=1, ran=4, changed=1, mutant_lines=1)]
    rows = [single(0, ran=5)] + [single(i) for i in range(1, 10)] + [x for i in range(10) for x in batch(i, interrupted=False)] + junk
    rows += batch(40, interrupted=True)   # 真寫進帳的 interrupted 那批:被排除
    seg = _ckp_stats(rows)
    check("S33 印「平行批每壞法淨秒數中位數 30 秒(10 批)vs 單份最近 10 筆 50 秒(合格樣本 10 筆)」",
          "平行批每壞法淨秒數中位數 30 秒(10 批)vs 單份最近 10 筆 50 秒(合格樣本 10 筆)" in seg, seg[:900])
    seg = _ckp_stats([single(i) for i in range(9)] + [x for i in range(10) for x in batch(i, interrupted=False)] + junk)
    check("S33 合格單份 9 筆 → 單份紀錄不足 10 筆,不判", "單份紀錄不足 10 筆,不判(合格樣本 9 筆)" in seg and "平行批每壞法淨秒數中位數 30 秒(10 批)" in seg, seg[:900])
    base = [single(i) for i in range(3)] + junk
    seg = _ckp_stats(base)
    check("S33 帳上沒有 batch 列 → 整行不印", seg and "平行批" not in seg and "單份紀錄" not in seg, seg[:600])
    seg = _ckp_stats(base + batch(50, interrupted=True))
    check("S33 有 batch 列但合格 0 批 → 中位數印 —", "平行批每壞法淨秒數中位數 —(0 批)" in seg, seg[:900])
    # 份數不齊的批不算合格(代碼審 r1 A1):一批 4 份各 secs 110、base_secs 10、cov_secs 0、ran 10 → 齊全 100 ÷ 40 = 2.5;只剩 2 份(另兩份被 SIGKILL 沒寫 run)→ None
    m = _load_lumos_inproc()

    def part(k, n=4, b="c" * 12, **kw):
        return {"gate": "choice-kill", "kind": "run", "ts": f"2026-12-03T10:00:0{k}", "ck": dict({"batch": b, "shard": f"{k}/{n}", "secs": 110, "base_secs": 10,
                                                                                               "cov_secs": 0, "ran": 10, "interrupted": False}, **kw)}
    got = m._gov_choice_merge_batches([part(k) for k in (1, 2, 3, 4)])
    check("S33 一批 4 份齊全 → 淨秒數 2.5", len(got) == 1 and got[0].get("_net") == 2.5, repr(got))
    got = m._gov_choice_merge_batches([part(1), part(3)])
    check("S33 一批 4 份只剩 2 份的 run → 淨秒數 None(份數不齊不算合格)", len(got) == 1 and got[0].get("_net") is None and got[0].get("_batch_n") == 2, repr(got))
    # 前綴缺份(代碼審 r2 U1):1/4、2/4 在、3/4、4/4 被 SIGKILL 沒寫 run——份號本身是 1..2 連號,只有「份數等於 N」那半擋得住
    got = m._gov_choice_merge_batches([part(1), part(2)])
    check("S33 一批 4 份只剩前兩份(1/4、2/4)→ 淨秒數 None", len(got) == 1 and got[0].get("_net") is None and got[0].get("_batch_n") == 2, repr(got))
    for lab, rows_ in (("同一份號出現兩次", [part(1), part(1), part(3), part(4)]), ("份號寫壞(x/4)", [part(1), part(2), part(3), part(4, shard="x/4")]),
                       ("各份的 N 不一致", [part(1), part(2), part(3), part(4, shard="4/5")]), ("缺 shard 欄", [part(1), part(2), part(3), part(4, shard=None)])):
        got = m._gov_choice_merge_batches(rows_)
        check(f"S33 份號{lab} → 淨秒數 None", got and got[0].get("_net") is None, repr(got))


# 平行測試共用的假 runner:在 _CK_RUNNER 的紀錄行後面多記開跑時間、測試程序看得到的 LUMOS_CHOICE_SHARD* 變數名(逗號串;子程序開測試程序時要去掉,
# 應該一律是空的——代碼審 r3 S1、K2)與 pid(查測試程序有沒有留下)
_CKP_LOG_OLD = r'''fh.write(f"{m}\t{'base' if not muts else ','.join(map(str, muts))}\t{os.getcwd()}\n")'''
_CKP_LOG_NEW = r'''fh.write(f"{m}\t{'base' if not muts else ','.join(map(str, muts))}\t{os.getcwd()}\t{time.time():.3f}\t{','.join(sorted(k for k in os.environ if k.startswith('LUMOS_CHOICE_SHARD')))}\t{os.getpid()}\n")'''
assert _CKP_LOG_OLD in _CK_RUNNER
_CKP_RUNNER = _CK_RUNNER.replace(_CKP_LOG_OLD, _CKP_LOG_NEW)


def _ckp_repo(n, beh, par=2, **kw):
    """平行用的臨時 repo:_ck_repo 加 choice_kill.parallel(par 是 None 時不寫區塊)、runner 換成 _CKP_RUNNER。"""
    cfg = kw.pop("config", None) or _ckp_cfg(par, block=par is not None)
    extra = dict(kw.pop("extra", None) or {}, **{"tests/run.py": _CKP_RUNNER})
    return _ck_repo(n, beh, config=cfg, extra=extra, **kw)


def _ckp_muts(log):
    """runner 紀錄 → [(壞法編號, 工作目錄, 開跑時間, 測試程序看得到的 LUMOS_CHOICE_SHARD* 變數名, pid)](只收跑壞法的那幾次)。"""
    out = []
    for x in _ck_log(log):
        if len(x) >= 6 and x[1] != "base":
            out.append((int(x[1].split(",")[0]), x[2], float(x[3]), x[4], int(x[5])))
    return out


def _ckp_pids(log):
    return {int(x[5]) for x in _ck_log(log) if len(x) >= 6}


def _ckp_alive(pids):
    alive = []
    for pid in pids:
        try:
            _os_mod.kill(pid, 0)
            alive.append(pid)
        except OSError:
            pass
    return alive


def _ckp_wts(root):
    """root 登記中的隔離工作樹(不含主工作目錄)。"""
    r = subprocess.run(["git", "-C", str(root), "worktree", "list", "--porcelain"], capture_output=True, text=True)
    paths = [ln[9:] for ln in r.stdout.splitlines() if ln.startswith("worktree ")]
    return [p for p in paths if _os_mod.path.realpath(p) != _os_mod.path.realpath(str(root))]


def _ckp_drop_wts(root):
    """測試收尾:強制結束或 SIGKILL 留下的隔離工作樹(lumos-kill-*/wt)連外層資料夾一起刪、登記 prune 掉。"""
    for p in _ckp_wts(root):
        parent = Path(p).parent
        if parent.name.startswith("lumos-kill-"):
            _ck_cleanup(str(parent))
    subprocess.run(["git", "-C", str(root), "worktree", "prune"], capture_output=True)


def _ckp_shard_dirs():
    return {p.name for p in Path(_os_mod.path.realpath(tempfile.gettempdir())).glob("lumos-ckshard-*")}


def _ckp_popen(root, fake, *args, log=None, floor="10", **kw):
    """主程序在自己的程序群組(新 session,群組編號 = 它的 pid)跑平行 choice-kill → Popen。"""
    a = ["--diff", "main..HEAD", *args]
    env = _ck_env(fake, log, floor, **dict({"PYTHON_CPU_COUNT": "10"}, **kw))
    return subprocess.Popen([sys.executable, GRAPHCTL, "--vault", str(Path(root) / _KSP_V), "choice-kill", *a], cwd=root,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env, stdin=subprocess.DEVNULL,
                            start_new_session=True, preexec_fn=_ppc_sigint_default)


def _ckp_wait(cond, secs=120):
    import time as _time
    t0 = _time.time()
    while _time.time() - t0 < secs:
        if cond():
            return True
        _time.sleep(0.05)
    return False


def _ckp_both_started(log):
    """兩份都至少開跑過一個壞法(兩棵不同的隔離工作樹)。"""
    return len({w for _i, w, *_r in _ckp_muts(log)}) >= 2


def _ckp_watch_sleeps(m):
    """監看執行緒實際每次睡幾秒(代碼審 r2 U3):用預設間隔建 _ChoiceShardWatch(主程序編號就是真的 getppid)、把 time.sleep 換成只記秒數的替身,
    第二次睡時刪 RUN → (各次要睡的秒數, 有沒有看過停止)。S39、S40 真跑的時間門檻放寬給機器忙(約 4 秒),監看間隔從 1 改成 3 秒抓不到;這裡不量牆上時間,
    直接看它要睡多久,機器再忙也不會偶發紅。"""
    import time as _time
    import types
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckp-"))
    run = tmp / "RUN"
    run.write_text("", encoding="utf-8")
    w = m._ChoiceShardWatch(types.SimpleNamespace(got=[]), str(run), _os_mod.getppid())
    slept, real = [], _time.sleep

    def fake(secs):
        slept.append(secs)
        if len(slept) >= 2:
            run.unlink(missing_ok=True)
        if len(slept) > 10:
            raise RuntimeError("監看看到 RUN 不見還不停")
    _time.sleep = fake
    try:
        w._loop()
    finally:
        _time.sleep = real
        _ck_cleanup(tmp)
    return slept, w.seen


def _ckp_child_env(out_dir, k=1, n=2, batch="a1b2c3d4e5f6", secs="600", run=True, parent=True):
    """直接開一個子程序模式的 choice-kill 用的環境變數(RUN 標記照 run 建不建)。parent:True → LUMOS_CHOICE_SHARD_PARENT 是測試程序自己的 pid
    (直接開出來的子程序的父程序就是它);整數 → 照給;None → 不帶(舊版或殘留的三個變數)。"""
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    if run:
        (Path(out_dir) / "RUN").write_text("", encoding="utf-8")
    e = {"LUMOS_CHOICE_SHARD": f"{k}/{n}:{batch}", "LUMOS_CHOICE_SHARD_OUT": str(Path(out_dir) / "out.json"), "LUMOS_CHOICE_SHARD_SECS": secs}
    if parent is not None:
        e["LUMOS_CHOICE_SHARD_PARENT"] = str(_os_mod.getpid() if parent is True else parent)
    return e


def _ckp_slow_sg(fake, mark, secs):
    """包一層假 ast-grep:掃描時寫標記檔、睡 secs 秒,再交給原本的假 ast-grep(給「前置檢查/掃描中收到訊號」那幾案)→ 新的 PATH 目錄。"""
    d = Path(tempfile.mkdtemp(prefix="gctl-ckpsg-"))
    (d / "ast-grep").write_text(f"#!{sys.executable}\nimport os, sys, time\n"
                                f"if sys.argv[1:2] != ['--version']:\n    open({str(mark)!r}, 'w').close()\n    time.sleep({secs})\n"
                                f"os.execv({str(Path(fake) / 'ast-grep')!r}, [{str(Path(fake) / 'ast-grep')!r}] + sys.argv[1:])\n", encoding="utf-8")
    (d / "ast-grep").chmod(0o755)
    return d


def _ckp_run_path(fake, extra_dir):
    """PATH 前面多一個目錄(包過的假 ast-grep)。"""
    return {"PATH": str(extra_dir) + _os_mod.pathsep + str(fake) + _os_mod.pathsep + _os_mod.environ.get("PATH", "")}


_CKP_FAKE_CHILD = r'''import json, os, signal, sys, time
k = int(os.environ["LUMOS_CHOICE_SHARD"].split("/")[0])
spec = json.loads(os.environ.get("CKP_FAKE", "{}")).get(str(k), {})
out = os.environ["LUMOS_CHOICE_SHARD_OUT"]
run = os.path.join(os.path.dirname(out), "RUN")
log = os.environ.get("CKP_FAKE_LOG")
def note(s):
    if log:
        with open(log, "a", encoding="utf-8") as fh:
            fh.write(f"{k}\t{s}\n")
for s_ in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
    signal.signal(s_, lambda n, f: note(f"sig {n}"))
note("start " + json.dumps(sys.argv[1:]) + " " + os.environ.get("LUMOS_CHOICE_SHARD_SECS", "") + " " + str(os.getpid()))
for ln in spec.get("print", []):
    print(ln, flush=True)
if spec.get("raw"):
    sys.stdout.buffer.write(bytes.fromhex(spec["raw"]))
    sys.stdout.flush()
for i in range(spec.get("bulk", 0)):
    sys.stdout.write("x" * 99 + "\n")
sys.stdout.flush()
for ev in spec.get("ledger", []):
    with open(spec["ledger_path"], "a", encoding="utf-8") as fh:
        fh.write(json.dumps(ev, ensure_ascii=False) + "\n")
if spec.get("truncate"):
    open(spec["ledger_path"], "w").close()
t0 = time.time()
if spec.get("wait_stop"):
    while os.path.exists(run) and time.time() - t0 < 30:
        time.sleep(0.05)
    note("stop seen" if not os.path.exists(run) else "stop timeout")
time.sleep(spec.get("sleep", 0))
if "result" in spec:
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(spec["result"]))
if spec.get("raise"):
    note("raise")
    raise RuntimeError("假子程序丟例外")
if spec.get("selfkill"):
    note("selfkill")
    os.kill(os.getpid(), signal.SIGKILL)
note("end")
sys.exit(spec.get("rc", 0))
'''


def _ckp_res(**kw):
    d = {"rc": 0, "killed": 0, "survived": 0, "no_result": 0, "unrun": 0, "wrote_fail": 0, "interrupted": False}
    d.update(kw)
    return d


def _ckp_parent(m, spec, nlines=4, n=2, patch=None, max_mutants=None, carried=None, nu=None, pre_ledger="", only=None, delay=None, pre=0.0):
    """行程內叫 _choice_shard_parent,子程序換成假子程序腳本(_CKP_FAKE_CHILD,照 spec 印字、寫帳、等停止、寫結果檔、結束);開程序、轉印、RUN、
    等待與合計全是真的。patch={函式名: 替身}。pre:主程序開跑到進 _choice_shard_parent 已花的秒數(entry 往前推這麼多;S30 用)。
    → (rc, 標準輸出, 標準錯誤, 假子程序紀錄 [(k, 事件)], rr)。在呼叫端的執行緒跑(主執行緒才裝得上訊號處理器)。"""
    import contextlib, io, json as _j, types
    import time as _time
    rr = Path(tempfile.mkdtemp(prefix="gctl-ckpp-"))
    (rr / "docs").mkdir()
    lp = rr / "docs" / ".governance-log.jsonl"
    if pre_ledger:
        lp.write_text(pre_ledger, encoding="utf-8")
    for v in spec.values():
        v.setdefault("ledger_path", str(lp))
    script = rr / "fake_child.py"
    script.write_text(_CKP_FAKE_CHILD, encoding="utf-8")
    flog = rr / "fake.log"
    todo = [{"file": _CHOICE_MAIN, "line": 4 + i, "fp": f"fp{i}", "status": "mutant", "mutant": {"row": "C-7", "identity": {"new_sha": f"n{i}"}}}
            for i in range(1, nlines + 1)]
    ck = {"n": n, "info": {"want": n, "cores": 10, "share": 5, "lines": []}, "todo": todo, "carried": carried or {}, "nu": nu or [], "done": 0,
          "res": {"lines": todo + list(nu or []), "unverified": [], "changed": nlines}, "guard": {"bound": set(), "tests": []}, "blobs": [], "at_sha": "a" * 40,
          "only": only,
          "max_mutants": max_mutants or nlines, "max_seconds": 600.0, "entry": _time.monotonic() - pre, "opts": {"cov_audit": 2}}
    saved = {k: getattr(m, k) for k in ["_choice_shard_cmd", *(patch or {})]}
    o_env = dict(_os_mod.environ)
    _os_mod.environ.update(CKP_FAKE=_j.dumps(spec), CKP_FAKE_LOG=str(flog))
    def fake_cmd(vault, opts, lines, secs):
        if delay and lines and lines[0]["line"] in delay:   # 讓某一份晚一點走到「開之前看停止」(delay={那份第一行的行號: 秒})
            _time.sleep(delay[lines[0]["line"]])
        return [sys.executable, str(script), *[f"--only={x['file']}:{x['line']}" for x in lines]]
    m._choice_shard_cmd = fake_cmd
    for k, v in (patch or {}).items():
        setattr(m, k, v)
    out, err = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = m._choice_shard_parent(types.SimpleNamespace(vault=rr), rr, ck)
    finally:
        for k, v in saved.items():
            setattr(m, k, v)
        _os_mod.environ.clear()
        _os_mod.environ.update(o_env)
    rows = [ln.split("\t", 1) for ln in flog.read_text(encoding="utf-8").splitlines()] if flog.is_file() else []
    return rc, out.getvalue(), err.getvalue(), [(int(a), b) for a, b in rows], rr


def t_choice_kill_shard_slices():
    """[選擇點變異平行 S3] 7 行分給 3 份 → 照挑出順序輪流([1,4,7]、[2,5]、[3,6]),每行恰好一次;三份子程序指令都帶 --cov-audit 2、每行一個 --only=<檔>:<行>、
    --max-mutants 是那份的行數、沿用 --diff 與 --no-merge;沿用旗標(--no-merge、--no-cov、--no-compile-check、--no-infect)與 --branch 給了就各出現一次、沒給就不出現
    (代碼審 r1 T1:轉傳只留 --no-merge 時要紅);使用者原給的 --only 不出現(真跑:使用者 --only 5 行、--max-mutants 3,
    只跑 3 個壞法);另案一行經 _choice_loc_parse 解析回來不等於原本的 (檔, 行) → 整次退回單份、印原因。判準來源:計劃預期值表 S3 列(〈範圍〉2;〈用詞〉子程序)。
    翻紅釘:切成連續段 → 分配那條紅;不驗解析回原樣 → 退回單份那條紅。"""
    import types
    m = _load_lumos_inproc()
    todo = [{"file": _CHOICE_MAIN, "line": 10 + i, "fp": f"f{i}"} for i in range(7)]
    sl, why = m._choice_shard_split(todo, 3)
    check("S3 7 行 3 份 → [1,4,7]、[2,5]、[3,6](挑出順序輪流)", [[x["line"] - 9 for x in s] for s in sl] == [[1, 4, 7], [2, 5], [3, 6]] and why == "", repr(sl))
    check("S3 每行恰好一次", sorted(x["line"] for s in sl for x in s) == [x["line"] for x in todo])
    ok = True
    for s in sl:
        a = m._choice_shard_cmd("/v", {"diff_range": "main..HEAD", "no_merge": True, "cov_audit": 2}, s, 100.0)
        only = [x for x in a if x.startswith("--only")]
        ok = ok and only == [f"--only={_CHOICE_MAIN}:{x['line']}" for x in s] and a[a.index("--cov-audit") + 1] == "2" \
            and a[a.index("--max-mutants") + 1] == str(len(s)) and "--diff=main..HEAD" in a and "--no-merge" in a and "--no-cov" not in a \
            and a[1].endswith("lumos") and a[a.index("--vault") + 1] == "/v" and "choice-kill" in a
    check("S3 三份指令都帶 --cov-audit 2、每行一個 --only=、--max-mutants 是那份行數、沿用 --diff 與 --no-merge", ok,
          repr(m._choice_shard_cmd("/v", {"diff_range": "main..HEAD", "no_merge": True, "cov_audit": 2}, sl[0], 100.0)))
    # --max-seconds 是剩下秒數、三位小數,不到 1 秒時給 1(代碼審 r2 T3)
    a = m._choice_shard_cmd("/v", {"diff_range": "main..HEAD", "cov_audit": 2}, sl[0], 123.4567)
    b = m._choice_shard_cmd("/v", {"diff_range": "main..HEAD", "cov_audit": 2}, sl[0], 0.25)
    check("S3 剩下 123.4567 秒 → --max-seconds 123.457;剩 0.25 秒 → 1.000", a[a.index("--max-seconds") + 1] == "123.457"
          and b[b.index("--max-seconds") + 1] == "1.000", f"{a} {b}")
    # 沿用的旗標逐個驗(〈用詞〉子程序的沿用清單加〈實作紀錄〉4 的 --no-infect;代碼審 r1 T1):給了就出現恰好一次,沒給就不出現
    flags = {"no_merge": "--no-merge", "no_cov": "--no-cov", "no_compile_check": "--no-compile-check", "no_infect": "--no-infect"}
    full = m._choice_shard_cmd("/v", {"branch": "main", **{k: True for k in flags}, "cov_audit": 3}, sl[0], 100.0)
    for k, f in flags.items():
        check(f"S3 給了 {k} → 子程序指令帶 {f} 恰好一次", full.count(f) == 1, repr(full))
        one = m._choice_shard_cmd("/v", {"diff_range": "main..HEAD", k: True, "cov_audit": 2}, sl[0], 100.0)
        check(f"S3 只給 {k} → 只多 {f}、其他沿用旗標都不出現", one.count(f) == 1 and not any(g in one for g in flags.values() if g != f), repr(one))
    check("S3 範圍參數 --branch 照轉(--branch=main)、沒給 --diff 時不出現 --diff", "--branch=main" in full and not any(x.startswith("--diff") for x in full)
          and full[full.index("--cov-audit") + 1] == "3", repr(full))
    none = m._choice_shard_cmd("/v", {"diff_range": "main..HEAD", "cov_audit": 2}, sl[0], 100.0)
    check("S3 沒給任何沿用旗標 → 四個都不出現、也不出現 --branch", not any(g in none for g in flags.values()) and not any(x.startswith("--branch") for x in none),
          repr(none))
    bad = todo[:3] + [{"file": " sp.kt", "line": 3, "fp": "z"}]
    sl, why = m._choice_shard_split(bad, 2)
    check("S3 一行解析回來不等於原本的 (檔, 行) → 原因非空", sl == [] and "照單份跑" in why, why)
    import contextlib, io
    o = io.StringIO()
    ck = {"n": 2, "todo": bad, "max_mutants": 4, "max_seconds": 600.0, "entry": 0.0}
    with contextlib.redirect_stdout(o):
        got = m._choice_shard_parent(types.SimpleNamespace(vault="/v"), Path("/nonexistent"), ck)
    check("S3 解析不回原樣 → _choice_shard_parent 回 None(呼叫端照單份跑)、印原因", got is None and "照單份跑" in o.getvalue(), o.getvalue())
    roots = []
    try:
        log = Path(tempfile.mkdtemp(prefix="gctl-ckp-")) / "run.log"
        roots.append(str(log.parent))
        root, fake = _ckp_repo(6, {"alphaCase": {}})
        roots += [root, fake]
        r = _ck_run(root, fake, *[a for i in range(1, 6) for a in ("--only", _ck_loc(i))], "--max-mutants", "3", runlog=log, PYTHON_CPU_COUNT="10")
        ran = sorted({i for i, *_r in _ckp_muts(log)})
        check("S3 真跑:使用者 --only 5 行、--max-mutants 3 → 平行兩份、只跑前 3 個壞法(原 --only 沒交給子程序)", ran == [1, 2, 3]
              and len(_ck_gov(root, kind="run")) == 2, f"{ran}\n{r.stdout[-500:]}{r.stderr[-300:]}")
        # 平行那支回 None(建不起 RUN、解析不回原樣)→ 呼叫端照單份跑完,不把 None 當 rc 回(代碼審 r2 整族掃):另開 Python 載入 lumos、把它換成回 None 的替身
        root, fake = _ckp_repo(2, {"alphaCase": {"kill": [1, 2]}})
        roots += [root, fake]
        rc_file = log.parent / "rc.txt"
        drv = ("import importlib.machinery, importlib.util, sys\nfrom pathlib import Path\n"
               "ld = importlib.machinery.SourceFileLoader('_lumos_s3', sys.argv[1])\nsp = importlib.util.spec_from_loader('_lumos_s3', ld)\n"
               "m = importlib.util.module_from_spec(sp)\nld.exec_module(m)\nm._choice_shard_parent = lambda *a, **k: None\n"
               "rc = m.cmd_choice_kill(m.Env(Path(sys.argv[2])), diff='main..HEAD')\nPath(sys.argv[3]).write_text(repr(rc), encoding='utf-8')\n")
        p = subprocess.run([sys.executable, "-c", drv, GRAPHCTL, str(Path(root) / _KSP_V), str(rc_file)], cwd=root, capture_output=True, text=True,
                           env=_ck_env(fake, log.parent / "none.log", "3", PYTHON_CPU_COUNT="10"), stdin=subprocess.DEVNULL, timeout=300)
        runs = _ck_gov(root, kind="run")
        got = rc_file.read_text(encoding="utf-8") if rc_file.is_file() else None
        check("S3 平行那支回 None → 照單份跑完(一筆沒有 shard 的 run、兩個壞法都判)、回 rc 0", got == "0" and len(runs) == 1 and "shard" not in runs[0]
              and len(_ck_gov(root, kind="choice-kill")) == 2, f"rc={got} {runs}\n{p.stderr[-400:]}")
    finally:
        _ck_cleanup(*roots)


def t_choice_kill_parallel_matches_single():
    """[選擇點變異平行 S4] 讀資源固定 10 核(PYTHON_CPU_COUNT=10)、同一組 6 個壞法分別以 parallel 1 與 2 跑 → 每個壞法的判定與殺掉它的測試相同、rc 相同;平行那次帳上
    恰好 6 筆判定(行指紋不重複)與 2 筆 run(shard 1/2、2/2,batch 相同、12 碼十六進位);兩棵不同的隔離工作樹、時間重疊;結束後沒有工作樹、測試程序與新的
    lumos-ckshard- 資料夾;另案帳上這個版本有一筆覆蓋抽查判錯 → 兩次都改跑全部守的測試(沒有 via cov)、判定相同。判準來源:計劃預期值表 S4 列(第一條 WHY)。
    翻紅釘:子程序不帶 shard/batch → run 那條紅;分疊重複 → 判定筆數那條紅;一份接一份跑 → 時間重疊那條紅。"""
    import re as _re
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckp-"))
    roots = [tmp]
    try:
        beh = {"alphaCase": {"kill": [1, 3, 5], "slow": 1}, "bravoCase": {"kill": [2], "slow": 1}}
        r1, f1 = _ckp_repo(6, beh, par=None)
        r2, f2 = _ckp_repo(6, beh, par=2)
        roots += [r1, f1, r2, f2]
        before = _ckp_shard_dirs()
        a = _ck_run(r1, f1, runlog=tmp / "a.log", floor="10")
        b = _ck_run(r2, f2, runlog=tmp / "b.log", floor="10", PYTHON_CPU_COUNT="10")
        v1 = {e["fp"]: (e.get("verdict"), e.get("killing_test")) for e in _ck_gov(r1, kind="choice-kill")}
        evs2 = _ck_gov(r2, kind="choice-kill")
        v2 = {e["fp"]: (e.get("verdict"), e.get("killing_test")) for e in evs2}
        check("S4 判定與殺掉它的測試逐筆相同、rc 相同", len(v1) == 6 and v1 == v2 and a.returncode == b.returncode, f"{v1}\n{v2}\nrc={a.returncode},{b.returncode}\n{b.stdout[-500:]}")
        check("S4 平行帳上恰好 6 筆判定、行指紋不重複", len(evs2) == 6 and len({e['fp'] for e in evs2}) == 6, str(len(evs2)))
        runs = _ck_gov(r2, kind="run")
        bs = {x.get("batch") for x in runs}
        check("S4 2 筆 run:shard 1/2、2/2、同一個 12 碼十六進位 batch", sorted(x.get("shard") for x in runs) == ["1/2", "2/2"] and len(bs) == 1
              and _re.fullmatch(r"[0-9a-f]{12}", str(next(iter(bs)))), repr([(x.get('shard'), x.get('batch')) for x in runs]))
        mut = _ckp_muts(tmp / "b.log")
        span = {}
        for _i, w, t, *_r in mut:
            lo, hi = span.get(w, (t, t))
            span[w] = (min(lo, t), max(hi, t))
        iv = list(span.values())
        check("S4 兩棵不同的隔離工作樹、時間重疊", len(span) == 2 and all("lumos-kill-" in w for w in span)
              and max(x[0] for x in iv) < min(x[1] for x in iv), repr(span))
        check("S4 結束後沒有工作樹、測試程序與新的 lumos-ckshard- 資料夾", not _ckp_wts(r2) and not _ckp_alive(_ckp_pids(tmp / "b.log"))
              and not (_ckp_shard_dirs() - before), f"{_ckp_wts(r2)} {_ckp_shard_dirs() - before}")
        # 另案:帳上這個版本有覆蓋抽查判錯 → 兩次都跑全部守的測試
        cov = {"__cov__": {"pass": {"alphaCase": [4]}}, "alphaCase": {"kill": [2]}}
        got = []
        for par in (None, 2):
            root, fake = _ckc_repo(4, cov)
            roots += [root, fake]
            if par:
                _ckp_set_cfg(root, parallel=par)
            head = _ckcc_git(root, "rev-parse", "HEAD")
            _ckc_append(root, {"ts": "2026-11-27T10:00:00", "commit": "c", "gate": "choice-kill", "kind": "cov-audit", "hard": False, "nodes": [], "note": "x",
                               "head_sha": head, "file": _CHOICE_MAIN, "fp": "0" * 16, "new_sha": "0" * 16, "killed": True, "killing_test": "t",
                               "reach": "none", "wrong": True, "run_id": "r", "token": "a" * 16})
            r = _ck_run(root, fake, PYTHON_CPU_COUNT="10")
            evs = _ck_gov(root, kind="choice-kill")
            got.append(({e["fp"]: (e.get("verdict"), e.get("killing_test"), e.get("via")) for e in evs}, len(_ck_gov(root, kind="run")), r))
        (s1, n1, ra), (s2, n2, rb) = got
        check("S4 抽查判錯過:單份與平行都沒有 via cov、判定相同(平行開了 2 份)", len(s1) == 4 and s1 == s2 and n1 == 1 and n2 == 2
              and all(v[2] == "run" for v in s1.values()), f"{s1}\n{s2}\n{rb.stdout[-400:]}{rb.stderr[-300:]}")
    finally:
        _ck_cleanup(*roots)


def _ckp_set_cfg(root, **ck):
    """把 choice_kill 區塊寫進臨時 repo 的設定並提交(工作目錄要乾淨才跑得了)。"""
    import json as _j
    p = Path(root) / ".lumos" / "config.json"
    cfg = _j.loads(p.read_text(encoding="utf-8"))
    cfg["choice_kill"] = dict(cfg.get("choice_kill") or {}, **ck)
    p.write_text(_j.dumps(cfg), encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "commit", "-qam", "平行設定"], capture_output=True, check=True)


def t_choice_kill_shard_no_recursion():
    """[選擇點變異平行 S5] 子程序環境已帶 LUMOS_CHOICE_SHARD(1/2:abc,三個都讀得懂)而設定 parallel 4 → 走單份路徑、不再開子程序(一筆 run、帶 shard 1/2、
    批次編號不是 12 碼十六進位所以不帶 batch、寫結果檔);只帶 LUMOS_CHOICE_SHARD 而缺 OUT(另案 SECS 是 abc)→ 印一行原因、走單份、run 不帶 shard、不寫結果檔、
    不開監看執行緒(沒有 RUN 也不會被當成喊停)、不開子程序;12 碼十六進位的批次編號 → 帶 batch(對照)。判準來源:計劃預期值表 S5 列(〈用詞〉子程序模式)。
    翻紅釘:防遞迴看三個變數都成立才擋 → 缺 OUT 那案開了子程序而紅;不驗批次編號 → abc 那案帶 batch 而紅。"""
    m = _load_lumos_inproc()
    may = m._choice_shard_may_spawn
    check("S5 防遞迴(單元,變異只在這層驗):環境帶 LUMOS_CHOICE_SHARD(不論讀不讀得懂)→ 不再往下開;沒帶 → 可以開",
          may({"LUMOS_CHOICE_SHARD": "1/2:abc"}) is False and may({"LUMOS_CHOICE_SHARD": ""}) is False and may({}) is True and may({"X": "1"}) is True)
    od = Path(tempfile.mkdtemp(prefix="gctl-ckp-"))
    try:
        def env(v="1/2:x", **kw):
            e = {"LUMOS_CHOICE_SHARD": v, "LUMOS_CHOICE_SHARD_OUT": str(od / "o.json"), "LUMOS_CHOICE_SHARD_SECS": "10",
                 "LUMOS_CHOICE_SHARD_PARENT": str(_os_mod.getppid())}
            e.update(kw)
            return {k: x for k, x in e.items() if x is not None}

        def ok(v):
            return (m._choice_shard_env(env(v)) or {}).get("ok")
        check("S5 子程序模式 k ≤ N:2/2、1/1 成立;3/2、0/2 不成立", ok("2/2:0123456789ab") and ok("1/1:x") and not ok("3/2:x") and not ok("0/2:x"))
        # 逐條件補(代碼審 r2 整族掃):OUT 所在資料夾不存在、SECS 是 0 或 inf → 不成立,原因各點名那個變數
        for lab, kw, var in (("OUT 所在資料夾不存在", {"LUMOS_CHOICE_SHARD_OUT": str(od / "沒有" / "o.json")}, "LUMOS_CHOICE_SHARD_OUT"),
                             ("SECS 是 0", {"LUMOS_CHOICE_SHARD_SECS": "0"}, "LUMOS_CHOICE_SHARD_SECS"),
                             ("SECS 是 inf", {"LUMOS_CHOICE_SHARD_SECS": "inf"}, "LUMOS_CHOICE_SHARD_SECS")):
            g = m._choice_shard_env(env(**kw))
            check(f"S5 {lab} → 不成立、原因點名 {var}", g and g.get("ok") is False and var in g.get("why", ""), repr(g))
        # 主程序編號與殘留(代碼審 r2 A1、R1、E1):主程序把自己的 pid 放進 LUMOS_CHOICE_SHARD_PARENT;沒帶(舊版或手設的三個變數)或不是正整數 → 不成立;
        # 一開始 RUN 就不在、而且帶的主程序編號不是這個程序的父程序 → 是殘留的環境變數,不成立、原因點名 LUMOS_CHOICE_SHARD_*;
        # RUN 不在但主程序就是父程序 → 主程序剛喊停、這份正好剛開出來(S32),照子程序模式(監看第一次看就停);RUN 在、主程序不是父程序 → 主程序已死(A1),照子程序模式
        g = m._choice_shard_env(env(LUMOS_CHOICE_SHARD_PARENT=None))
        check("S5 三個變數齊、沒帶 LUMOS_CHOICE_SHARD_PARENT → 不成立、原因點名它", g and g.get("ok") is False and "LUMOS_CHOICE_SHARD_PARENT" in g.get("why", ""), repr(g))
        for bad in ("0", "abc", "-5", " 12", "1" * 11):
            g = m._choice_shard_env(env(LUMOS_CHOICE_SHARD_PARENT=bad))
            check(f"S5 LUMOS_CHOICE_SHARD_PARENT={bad!r} → 不成立", g and g.get("ok") is False and "LUMOS_CHOICE_SHARD_PARENT" in g.get("why", ""), repr(g))
        g = m._choice_shard_env(env(LUMOS_CHOICE_SHARD_PARENT="999999999"))
        check("S5 RUN 不在、主程序編號不是父程序 → 不成立、原因說是 LUMOS_CHOICE_SHARD_* 殘留", g and g.get("ok") is False and "殘留" in g.get("why", "")
              and "LUMOS_CHOICE_SHARD_*" in g.get("why", ""), repr(g))
        g = m._choice_shard_env(env())
        check("S5 RUN 不在、主程序就是父程序 → 成立(主程序剛喊停,S32)、帶 parent", g and g.get("ok") is True and g.get("parent") == _os_mod.getppid(), repr(g))
        (od / "RUN").write_text("", encoding="utf-8")
        g = m._choice_shard_env(env(LUMOS_CHOICE_SHARD_PARENT="999999999"))
        check("S5 RUN 在、主程序編號不是父程序 → 成立(主程序已死,交給監看停)、parent 照環境", g and g.get("ok") is True and g.get("parent") == 999999999, repr(g))
        # 兩側補齊(代碼審 r3 整類規則):RUN 在、主程序就是父程序(正常情形)→ 成立;主程序編號的合法範圍兩端 1 與十位數 → 成立(0 與十一位數在上面不成立)
        g = m._choice_shard_env(env())
        check("S5 RUN 在、主程序就是父程序 → 成立", g and g.get("ok") is True and g.get("parent") == _os_mod.getppid(), repr(g))
        for good in ("1", "9" * 10):
            g = m._choice_shard_env(env(LUMOS_CHOICE_SHARD_PARENT=good))
            check(f"S5 LUMOS_CHOICE_SHARD_PARENT={good!r}(RUN 在)→ 成立", g and g.get("ok") is True and g.get("parent") == int(good), repr(g))
    finally:
        _ck_cleanup(od)
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckp-"))
    roots = [tmp]
    try:
        def go(name, env):
            root, fake = _ckp_repo(2, {"alphaCase": {"kill": [1, 2]}}, par=4)
            roots.extend([root, fake])
            r = _ck_run(root, fake, runlog=tmp / f"{name}.log", PYTHON_CPU_COUNT="64", **env)
            return r, _ck_gov(root, kind="run"), {w for _i, w, *_r in _ckp_muts(tmp / f"{name}.log")}
        r, runs, wts = go("a", _ckp_child_env(tmp / "a", batch="abc"))
        check("S5 已帶 LUMOS_CHOICE_SHARD=1/2:abc → 單份、不再開子程序(一棵工作樹、一筆 run、輸出沒有 [k/N])", len(runs) == 1 and len(wts) == 1
              and "[1/" not in r.stdout and "[2/" not in r.stdout, f"{runs}\n{r.stdout[-400:]}{r.stderr[-300:]}")
        check("S5 run 帶 shard 1/2、批次編號不是 12 碼十六進位 → 不帶 batch;結果檔寫了", runs and runs[0].get("shard") == "1/2" and "batch" not in runs[0]
              and (tmp / "a" / "out.json").is_file(), repr(runs))
        r, runs, wts = go("h", _ckp_child_env(tmp / "h", batch="0123456789ab"))
        check("S5 對照:12 碼十六進位的批次編號 → run 帶 batch", runs and runs[0].get("batch") == "0123456789ab", repr(runs))
        for name, env in (("b", {"LUMOS_CHOICE_SHARD": "1/2:0123456789ab"}),
                          ("c", dict(_ckp_child_env(tmp / "c"), LUMOS_CHOICE_SHARD_SECS="abc"))):
            (tmp / "c" / "RUN").unlink(missing_ok=True) if name == "c" else None
            r, runs, wts = go(name, env)
            check(f"S5 {'缺 OUT' if name == 'b' else 'SECS 是 abc'} → 印一行原因、單份、不開子程序、run 沒有 shard、沒有被當成喊停", "子程序模式不成立" in r.stderr
                  and len(runs) == 1 and "shard" not in runs[0] and runs[0].get("interrupted") is False and len(wts) == 1 and "[1/" not in r.stdout,
                  f"{runs}\n{r.stdout[-300:]}{r.stderr[-300:]}")
        check("S5 SECS 是 abc → 不寫結果檔", not (tmp / "c" / "out.json").exists())
        # 殘留(代碼審 r2 E1):殼裡留著舊的三個變數、資料夾還在但沒有 RUN、也沒有主程序編號 → 印原因、照單份跑完全部(不會無聲自停)
        r, runs, wts = go("r", _ckp_child_env(tmp / "r", run=False, parent=None))
        check("S5 殘留的三個變數(沒有 RUN、沒有主程序編號)→ 印原因、單份照跑完、run 沒有 shard、沒被當成喊停", "子程序模式不成立" in r.stderr
              and len(runs) == 1 and "shard" not in runs[0] and runs[0].get("interrupted") is False and "主程序要求停止" not in r.stdout + r.stderr
              and _ckp_muts(tmp / "r.log"), f"{runs}\n{r.stdout[-300:]}{r.stderr[-300:]}")
    finally:
        _ck_cleanup(*roots)


def t_choice_kill_parallel_output_relay():
    """[選擇點變異平行 S6] 平行跑完 → 每份的每一行帶「[k/N] 」前綴(含子程序結束前印的最後一行:它那段存活清單的觀測行);範圍裡每個帳上存活的行在整次「存活與分類」裡
    恰好出現一次(各份只列自己那疊、主程序列帶過去的);「有存活」提示、下一步、統計各一次無前綴;統計的殺掉、存活、跑不出結果 = 各份 run 相加、帶整批牆上秒數;
    範圍有一支算不出選擇點的檔 → 那句只一次、rc 2;一支守的測試查不到所在檔 → 那句只一次;子程序輸出 0xff → 替代字元(轉印執行緒真的讀管線)。
    被中斷時印「中斷:」那種在 t_choice_kill_parallel_interrupt 驗。判準來源:計劃預期值表 S6 列(〈範圍〉3、4、7)。
    翻紅釘:子程序不縮存活清單 → 恰好一次那條紅;子程序照印統計 → 各一次那條紅;不補換行 → 最後一行黏在下一行。"""
    import json as _j
    import re as _re
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckp-"))
    roots = [tmp]
    try:
        root, fake = _ckp_repo(6, {"alphaCase": {"kill": [1]}})
        roots += [root, fake]
        _ck_run(root, fake, "--only", _ck_loc(5), "--only", _ck_loc(6), PYTHON_CPU_COUNT="4")   # CPU 只夠 1 份:先單份記 5、6 存活
        r = _ck_run(root, fake, "--max-mutants", "3", PYTHON_CPU_COUNT="10")
        lines = r.stdout.splitlines()

        def rows(loc, pre=None):
            return [ln for ln in lines if _re.match(r"^(\[\d/2\] )?    " + _re.escape(loc) + "  C-7", ln) and (pre is None or ln.startswith(pre))]
        check("S6 子程序的開頭那行都帶前綴", sum(1 for ln in lines if "× 最多" in ln) == 2 and all(ln.startswith(("[1/2] ", "[2/2] ")) for ln in lines if "× 最多" in ln),
              r.stdout[:800])
        check("S6 存活與分類:第 2、3 行(在各份)、第 5、6 行(帶過去,主程序)各恰好一次;截掉的第 4 行沒有紀錄不列",
              len(rows(_ck_loc(2), "[2/2] ")) == 1 and len(rows(_ck_loc(3), "[1/2] ")) == 1 and len(rows(_ck_loc(5), "    ")) == 1 and len(rows(_ck_loc(6), "    ")) == 1
              and all(len(rows(_ck_loc(i))) == 1 for i in (2, 3, 5, 6)) and not rows(_ck_loc(4)), r.stdout[-2500:])
        check("S6 子程序結束前印的最後一行(存活清單的觀測行)有轉印到", any(ln.startswith("[2/2]       觀測:") for ln in lines)
              and any(ln.startswith("[1/2]       觀測:") for ln in lines), r.stdout[-1200:])
        for key in ("有存活:", "下一步:", "統計(2 份合計)"):
            hit = [ln for ln in lines if key in ln]
            check(f"S6 「{key}」恰好一次、不帶前綴", len(hit) == 1 and hit[0].startswith(key), repr(hit))
        runs = [x for x in _ck_gov(root, kind="run") if x.get("batch")]
        st = next((ln for ln in lines if ln.startswith("統計(2 份合計)")), "")
        want = "殺掉 {}、存活 {}、跑不出結果 {}".format(*(sum(x["counts"][k] for x in runs) for k in ("killed", "survived", "no_result")))
        check("S6 統計 = 各份相加(殺掉 1、存活 2)、帶整批牆上秒數", len(runs) == 2 and want in st and "殺掉 1、存活 2" in st and _re.search(r"整批牆上 \d+ 秒", st), st)
        check("S6 截掉 1 個 → rc 2、印還有 1 個沒跑", r.returncode == 2 and "還有 1 個沒跑" in r.stdout, f"rc={r.returncode}")
        # 曾存活、守的測試內容改了(雜湊變了,不再帶過去)、又被 --max-mutants 截掉的行(代碼審 r2 X2;〈範圍〉7「截掉的」):不在任何一份,由主程序那段列、恰好一次
        root, fake = _ckp_repo(6, {"alphaCase": {"kill": [1]}})
        roots += [root, fake]
        _ck_run(root, fake, "--only", _ck_loc(5), "--only", _ck_loc(6), PYTHON_CPU_COUNT="4")   # 單份先記 5、6 存活
        tf = Path(root) / "app" / "src" / "test" / "java" / "x" / "VmTest.kt"
        tf.write_text(tf.read_text(encoding="utf-8") + "\n// 改了測試內容\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam", "改測試"], check=True)
        r = _ck_run(root, fake, "--max-mutants", "3", PYTHON_CPU_COUNT="10")
        lines = r.stdout.splitlines()
        st = next((ln for ln in lines if ln.startswith("統計(2 份合計)")), "")
        check("S6 曾存活、雜湊變了、被截掉的第 5、6 行 → 主程序那段列(不帶前綴)、各恰好一次;前 3 行在各份、沒跑 3",
              all(len(rows(_ck_loc(i), "    ")) == 1 and len(rows(_ck_loc(i))) == 1 for i in (5, 6)) and "沒跑 3、" in st
              and not rows(_ck_loc(4)), r.stdout[-2500:])
        # 算不出選擇點的檔、查不到所在檔的守的測試:只主程序印一次
        v = _KSP_V
        src, hits = _ck_hits(4)
        other = _choice_wrap("        val z = 1\n").replace("fun load", "fun other")
        clauses = _CK_CLAUSES + "- [S3] 當清空,系統 應 清掉 [test:charlieCase]\n"
        base = {f"{v}/Projects/選擇_計劃.md": _CK_PLAN.format(status="doing", clauses=clauses),
                f"{v}/Systems/選擇.md": _KSP_HOME.format(code=_CHOICE_MAIN + "\n  - app/src/main/java/x/Other.kt"),
                "tests/run.py": _CKP_RUNNER, "tests/beh.json": _j.dumps({"alphaCase": {"kill": [1]}}),
                "app/src/test/java/x/VmTest.kt": _CK_KT_TEST.replace("@@EXTRA@@", ""),
                "app/src/main/java/x/Odd.kt": "package x\n\nimport org.junit.Test\n\nclass Odd {\n    @Test fun charlieCase() {}\n}\n",
                _CHOICE_MAIN: _choice_wrap("        go()\n"), "app/src/main/java/x/Other.kt": _choice_wrap("        go()\n")}
        root = _sit_repo(base, {_CHOICE_MAIN: src, "app/src/main/java/x/Other.kt": other}, config=_ckp_cfg(2))
        fake = _choice_fake_sg({src: hits}, bad=(other,))
        roots += [root, fake]
        r = _ck_run(root, fake, PYTHON_CPU_COUNT="10")
        allout = r.stdout + r.stderr
        check("S6 算不出選擇點那句只一次(主程序印)、整次 rc 2", allout.count("算不出選擇點") == 1 and r.returncode == 2
              and len(_ck_gov(root, kind="run")) == 2, f"rc={r.returncode}\n{r.stderr[-500:]}")
        check("S6 守的測試在測試路徑裡找不到所在檔那句只一次", allout.count("在測試路徑裡找不到所在檔") == 1, r.stderr[-500:])
    finally:
        _ck_cleanup(*roots)
    import contextlib, io, threading
    m = _load_lumos_inproc()
    o = io.StringIO()
    with contextlib.redirect_stdout(o):
        m._choice_shard_emit(threading.Lock(), 1, 2, b"abc\xff\n")
        m._choice_shard_emit(threading.Lock(), 2, 2, b"no newline")
    check("S6 轉印:0xff 換成替代字元、補結尾換行、帶 [k/N] 前綴", o.getvalue() == "[1/2] abc�\n[2/2] no newline\n", repr(o.getvalue()))
    rc, out, _err, frows, rr = _ckp_parent(m, {"1": {"print": ["甲"], "raw": "62616420ff0a", "result": _ckp_res()},
                                                "2": {"print": ["乙", "最後一行"], "result": _ckp_res()}})
    _ck_cleanup(rr)
    check("S6 真的轉印執行緒:0xff 那行以替代字元轉印、其餘照常、最後一行在", "[1/2] bad �\n" in out and "[1/2] 甲\n" in out and "[2/2] 最後一行\n" in out
          and rc == 0, f"rc={rc} {out!r}")


def _ckp_sig_case(beh, do, n=6, floor="10", wait=_ckp_both_started, **kw):
    """真跑平行(主程序在自己的程序群組):等 wait(log) 成立後呼叫 do(p, log, tmp) 送訊號 → (rc, 標準輸出, 標準錯誤, root, log, 送完到結束的秒數, 主程序 pid)。
    root 與 fake 交給呼叫端收(_ckp_cases 收集)。"""
    import time as _time
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckp-"))
    log = tmp / "run.log"
    root, fake = _ckp_repo(n, beh)
    _CKP_CLEAN.extend([tmp, root, fake])
    p = _ckp_popen(root, fake, log=log, floor=floor, **kw)
    ok = _ckp_wait(lambda: wait(log) or p.poll() is not None, 120)
    t1 = _time.time()
    do(p, log, tmp)
    try:
        out, err = p.communicate(timeout=150)
    except subprocess.TimeoutExpired:
        p.kill()
        out, err = p.communicate()
    return p.returncode if ok else -999, out, err, root, log, _time.time() - t1, p.pid


_CKP_CLEAN = []


def _ckp_flush_clean():
    """收這一支測試建的臨時 repo 與留下的工作樹。"""
    for x in list(_CKP_CLEAN):
        if x and (Path(x) / ".git").exists():
            _ckp_drop_wts(x)
    _ck_cleanup(*_CKP_CLEAN)
    _CKP_CLEAN.clear()


def _ckp_shard_out(out, k):
    """轉印輸出裡第 k 份那幾行(去掉前綴)。"""
    pre = f"[{k}/"
    return [ln.split("] ", 1)[1] for ln in out.splitlines() if ln.startswith(pre) and "] " in ln]


def _ckp_hint(lines):
    return sum(1 for ln in lines if ln.startswith("收到中斷:正在跑的那條配方跑完就停"))


def _ckp_watch_line(lines):
    return sum(1 for ln in lines if ln.startswith("主程序要求停止"))


def t_choice_kill_parallel_interrupt():
    """[選擇點變異平行 S7、S8] S7:兩份同在主程序的程序群組、跑到一半對整個群組送一個 SIGINT(另案 SIGHUP、SIGTERM)→ 每份恰好收到一個(各印一次中斷提示)、
    主程序不送任何訊號(子程序沒有被強制結束、沒看到第二個)、RUN 已被刪;每份不再開始新的壞法、判完的照記、各一筆 interrupted 的 run;主程序 rc 2、印「中斷:」
    不印「再跑一次」;沒有工作樹與測試程序留下。S8:群組兩個 SIGINT 間隔 3 秒 → 每份強制結束(沒有 run)、主程序 15 秒內離開並印 git worktree list 那句、不留測試程序;
    群組一個 SIGINT、3 秒後只對主程序一個 SIGTERM → 每份只收一個、不強制結束、記 interrupted 的 run,主程序強制離開並印那句;只對主程序一個 SIGTERM、幾毫秒內群組再一個
    SIGTERM(timeout 到期)→ 主程序只記一個(不強制離開)、每份收一個、停在配方之間。判準來源:計劃預期值表 S7、S8 列(〈範圍〉5 表格與去抖;Bash 手冊、GNU timeout.c)。
    翻紅釘:主程序轉送訊號 → 子程序收到兩個而強制結束、S7 紅;拿掉去抖 → timeout 那案主程序強制離開而紅;on_first 不刪 RUN → RUN 那條紅。"""
    import signal as _sig
    import time as _time
    if _os_mod.name == "nt":
        raise _SrcOnly("非 POSIX,這段沒驗到")
    slow = {"alphaCase": {"kill": [1, 2, 3, 4, 5, 6], "slow": 2}}
    try:
        for sig in (_sig.SIGINT, _sig.SIGHUP, _sig.SIGTERM):
            before = _ckp_shard_dirs()
            seen = {}

            def do(p, log, tmp, sig=sig):
                new = _ckp_shard_dirs() - before
                _os_mod.killpg(p.pid, sig)
                d = Path(_os_mod.path.realpath(tempfile.gettempdir())) / (sorted(new)[0] if new else "x")
                seen["run_gone"] = _ckp_wait(lambda: not (d / "RUN").exists(), 3) and bool(new)
            rc, out, err, root, log, secs, _pid = _ckp_sig_case(slow, do)
            name = _sig.Signals(sig).name
            o1, o2 = _ckp_shard_out(out, 1), _ckp_shard_out(out, 2)
            runs = _ck_gov(root, kind="run")
            evs = _ck_gov(root, kind="choice-kill")
            check(f"S7 群組一個 {name} → 每份恰好收到一個(各印一次中斷提示)、沒有強制結束", _ckp_hint(o1) == 1 and _ckp_hint(o2) == 1
                  and "強制結束(第二個終止訊號)" not in out + err, f"rc={rc}\n{out[-1500:]}\n{err[-500:]}")
            check(f"S7 {name}:RUN 已被刪(主程序 on_first)", seen.get("run_gone") is True, repr(seen))
            check(f"S7 {name}:各一筆 interrupted 的 run、判完的照記(都 killed)、沒判完的沒記", len(runs) == 2 and all(x.get("interrupted") is True for x in runs)
                  and 2 <= len(evs) < 6 and all(e.get("verdict") == "killed" for e in evs), f"{[(x.get('shard'), x.get('interrupted')) for x in runs]} {len(evs)}")
            muts = _ckp_muts(log)
            check(f"S7 {name}:每份不再開始新的壞法(帳上判定數 = 開跑過的壞法數)", len({i for i, *_r in muts}) == len(evs), f"{sorted(i for i, *_r in muts)} {len(evs)}")
            check(f"S7 {name}:主程序 rc 2、印「中斷:」不印「再跑一次」", rc == 2 and "中斷:判定完整的壞法已記帳" in err and "再跑一次" not in out, f"rc={rc}\n{err[-300:]}")
            check(f"S7 {name}:沒有工作樹與測試程序留下", not _ckp_wts(root) and not _ckp_alive(_ckp_pids(log)), repr(_ckp_wts(root)))
        # S8 一:群組兩個 SIGINT 間隔 3 秒 → 每份強制結束;主程序不等各份、直接離開
        hang = {"alphaCase": {"kill": [1, 2, 3, 4, 5, 6], "hang": [1, 2, 3, 4, 5, 6]}}

        def do2(p, log, tmp):
            _os_mod.killpg(p.pid, _sig.SIGINT)
            _time.sleep(3)
            _os_mod.killpg(p.pid, _sig.SIGINT)
        rc, out, err, root, log, secs, _pid = _ckp_sig_case(hang, do2, floor="60")
        _ckp_wait(lambda: not _ckp_alive(_ckp_pids(log)), 20)
        check("S8 群組兩個 SIGINT → 主程序強制離開(沒等各份結束:沒印合計那行)、印 git worktree list 那句", "份合計)" not in out and "git worktree list" in err and rc == 2, f"{secs:.1f}s rc={rc}\n{err[-400:]}")
        check("S8 群組兩個 SIGINT → 每份強制結束(沒有 run 那筆)、不留測試程序", not _ck_gov(root, kind="run") and not _ckp_alive(_ckp_pids(log)),
              f"{_ck_gov(root, kind='run')} {_ckp_alive(_ckp_pids(log))}")
        # S8 二:群組一個 SIGINT、3 秒後只對主程序一個 SIGTERM
        slow5 = {"alphaCase": {"kill": [1, 2, 3, 4, 5, 6], "slow": 5}}

        def do3(p, log, tmp):
            _os_mod.killpg(p.pid, _sig.SIGINT)
            _time.sleep(3)
            p.send_signal(_sig.SIGTERM)
        rc, out, err, root, log, secs, _pid = _ckp_sig_case(slow5, do3, floor="30")
        _ckp_wait(lambda: len(_ck_gov(root, kind="run")) >= 2, 60)
        runs = _ck_gov(root, kind="run")
        check("S8 SIGINT 後再只對主程序 SIGTERM → 主程序強制離開(沒等各份結束:沒印合計那行)、印那句", "git worktree list" in err and rc == 2 and "份合計)" not in out, f"{secs:.1f}s rc={rc}\n{err[-300:]}")
        check("S8 每份只收一個、不強制結束、記 interrupted 的 run", len(runs) == 2 and all(x.get("interrupted") is True for x in runs)
              and _ckp_hint(_ckp_shard_out(out, 1)) <= 1 and _ckp_hint(_ckp_shard_out(out, 2)) <= 1, repr(runs))
        _ckp_wait(lambda: not _ckp_alive(_ckp_pids(log)), 20)
        # S8 三:只對主程序 SIGTERM、幾毫秒內群組再一個 SIGTERM(timeout 到期)
        def do4(p, log, tmp):
            p.send_signal(_sig.SIGTERM)
            _time.sleep(0.01)
            _os_mod.killpg(p.pid, _sig.SIGTERM)
        rc, out, err, root, log, secs, _pid = _ckp_sig_case(slow, do4)
        runs = _ck_gov(root, kind="run")
        check("S8 timeout 到期(主程序一個、群組一個)→ 主程序只記一個、不強制離開、rc 2", "強制結束(第二個終止訊號)" not in err and "git worktree list" not in err
              and rc == 2,
              f"rc={rc}\n{err[-300:]}")
        check("S8 timeout 到期 → 每份收一個(各印一次中斷提示)、停在配方之間、interrupted 的 run", _ckp_hint(_ckp_shard_out(out, 1)) == 1
              and _ckp_hint(_ckp_shard_out(out, 2)) == 1 and len(runs) == 2 and all(x.get("interrupted") is True for x in runs), out[-800:])
    finally:
        _ckp_flush_clean()
    # 去抖只吞「同號、2 秒內」(代碼審 r2 整族掃):不真的裝處理器,把要裝的那支拿出來直接叫;強制結束換成只記錄的替身(不然真的會離開)
    m = _load_lumos_inproc()
    box, forced = [], []
    ri, rf = m._situation_rule_handlers_install, m._situation_rule_force_exit
    m._situation_rule_handlers_install = lambda h: (box.append(h), {})[1]
    m._situation_rule_force_exit = lambda st: forced.append(list(st.got))
    try:
        with m._situation_rule_signals(debounce=2.0) as st:
            st.defer = True
            for sg in (_sig.SIGINT, _sig.SIGINT, _sig.SIGTERM):
                box[0](sg, None)
            got = list(st.got)
    finally:
        m._situation_rule_handlers_install, m._situation_rule_force_exit = ri, rf
    check("S8 去抖只吞同號:SIGINT、SIGINT(2 秒內)、SIGTERM → 記 SIGINT、SIGTERM,不同號的第二個照算強制結束", got == [_sig.SIGINT, _sig.SIGTERM]
          and forced == [[_sig.SIGINT, _sig.SIGTERM]], f"{got} {forced}")


def t_choice_kill_parallel_shard_crash():
    """[選擇點變異平行 S9] 第 2 份跑到一半被 SIGKILL → 主程序印「第 2 份異常結束」、第 1 份沒收到任何訊號而照常跑完全部分到的壞法(有帳、它的工作樹與測試程序已收掉)、
    第 2 份已記的帳留著、沒判完的沒有任何紀錄、rc 2;另案第 2 份記完一個壞法後丟未處理的例外(假子程序:寫一筆判定後 raise)→ 一樣印異常、帳只有那一筆、rc 2。
    判準來源:計劃預期值表 S9 列(〈範圍〉6;協調者 r3 裁定其他份照常跑完)。翻紅釘:異常那份連帶停掉其他份 → 第 1 份跑完那條紅;只看 rc 不看結果檔 → 例外那案(rc 1)不印異常而紅。"""
    import signal as _sig
    if _os_mod.name == "nt":
        raise _SrcOnly("非 POSIX,這段沒驗到")
    try:
        beh = {"alphaCase": {"kill": [1, 2, 3, 4, 5, 6], "slow": 2}}
        fps = {i: _ck_fp(i, 6) for i in range(1, 7)}
        holder = {}

        def first2(log):   # 第 2 份(壞法 2、4、6)記完一筆判定
            return bool(holder.get("root")) and any(e.get("fp") == fps[2] for e in _ck_gov(holder["root"], kind="choice-kill"))

        def do(p, log, tmp):
            ps = subprocess.run(["ps", "-axwwo", "pid=,command="], capture_output=True, text=True).stdout
            # 只挑這支測試自己的 repo 開的那份(子程序指令的 --vault 在 root 底下):同機有別人同時跑同一支測試也不會殺到別人的(代碼審 r2 U4)
            pid = next(int(ln.split()[0]) for ln in ps.splitlines() if f"--only={_CHOICE_MAIN}:6" in ln and "choice-kill" in ln and str(holder["root"]) in ln)
            _os_mod.kill(pid, _sig.SIGKILL)
        tmp = Path(tempfile.mkdtemp(prefix="gctl-ckp-"))
        log = tmp / "run.log"
        root, fake = _ckp_repo(6, beh)
        _CKP_CLEAN.extend([tmp, root, fake])
        holder["root"] = root
        p = _ckp_popen(root, fake, log=log)
        _ckp_wait(lambda: first2(log) or p.poll() is not None, 120)
        do(p, log, tmp)
        out, err = p.communicate(timeout=150)
        evs = {e["fp"]: e for e in _ck_gov(root, kind="choice-kill")}
        runs = _ck_gov(root, kind="run")
        o1 = _ckp_shard_out(out, 1)
        check("S9 主程序印「第 2 份異常結束」、rc 2", "第 2 份異常結束" in out and p.returncode == 2, f"rc={p.returncode}\n{out[-800:]}")
        check("S9 第 1 份沒收到訊號、照常跑完 1、3、5(有帳、run 不是 interrupted)", all(fps[i] in evs for i in (1, 3, 5)) and _ckp_hint(o1) == 0
              and _ckp_watch_line(o1) == 0 and [x.get("interrupted") for x in runs if x.get("shard") == "1/2"] == [False], f"{list(evs)} {runs}")
        check("S9 第 2 份已記的帳留著(壞法 2)、沒判完的沒有任何紀錄(6 沒有)", fps[2] in evs and fps[6] not in evs and not [x for x in runs if x.get("shard") == "2/2"],
              f"{sorted(evs)}")
        wts = _ckp_wts(root)
        mine1 = {w for i, w, *_r in _ckp_muts(log) if i in (1, 3, 5)}
        check("S9 第 1 份的工作樹與測試程序已收掉", not (set(map(_os_mod.path.realpath, wts)) & set(map(_os_mod.path.realpath, mine1)))
              and not _ckp_alive({pid for i, _w, _t, _s, pid in _ckp_muts(log) if i in (1, 3, 5)}), f"{wts} {mine1}")
    finally:
        _ckp_flush_clean()
    m = _load_lumos_inproc()
    ev = {"ts": "2026-12-03T10:00:00", "commit": "c", "gate": "choice-kill", "kind": "choice-kill", "hard": False, "nodes": [], "note": "x",
          "file": _CHOICE_MAIN, "fp": "fp2", "verdict": "killed", "token": "t1"}
    rc, out, err, rows, rr = _ckp_parent(m, {"1": {"result": _ckp_res(killed=2)}, "2": {"ledger": [ev], "raise": True}})
    led = (rr / "docs" / ".governance-log.jsonl").read_text(encoding="utf-8").splitlines()
    _ck_cleanup(rr)
    check("S9 另案記完一個壞法後丟例外 → 印第 2 份異常結束、rc 2、帳只有那一筆(不補缺結果)", "第 2 份異常結束" in out and rc == 2 and len(led) == 1
          and (2, "raise") in rows, f"rc={rc}\n{out[-600:]}{err[-300:]}")
    # 結果檔寫好了才被 SIGKILL(回傳碼 -9;代碼審 r2 整族掃):照異常算(不只看結果檔),它分到的兩行都已記帳 → 沒跑 0,整次照樣算中斷、rc 2
    evs = [dict(ev, fp="fp2", token="t2"), dict(ev, fp="fp4", token="t4")]
    rc, out, err, rows, rr = _ckp_parent(m, {"1": {"result": _ckp_res(killed=2)}, "2": {"ledger": evs, "result": _ckp_res(killed=2), "selfkill": True}})
    _ck_cleanup(rr)
    check("S9 另案結果檔寫好才被 SIGKILL(rc -9)、分到的行都已記帳 → 印第 2 份異常結束(rc=-9)、沒跑 0、算中斷、rc 2",
          "第 2 份異常結束(rc=-9)" in out and "沒跑 0、" in out and "中斷:" in err and rc == 2 and (2, "selfkill") in rows, f"rc={rc}\n{out[-600:]}{err[-300:]}")


def t_choice_kill_parallel_launch_error():
    """[選擇點變異平行 S10] 開第 2 份子程序就丟例外 → RUN 已被刪、已開的第 1 份沒收到任何訊號而由監看執行緒停下(印監看那行、記 interrupted 的 run、正常結束)、
    主程序刪暫存資料夾、印「平行跑時主程序出錯」、rc 2;另案第 1 份的轉印執行緒寫輸出出錯 → 同樣刪 RUN、兩份都由監看停下、印主程序出錯、rc 2;另案兩條轉印都出錯
    (各印 300KB,超過管線容量)→ 兩條都改丟棄式讀到 EOF、子程序不卡在寫管線上、都跑完;另案第 2 份 worktree add 失敗 → 那份的壞法記跑不出結果(worktree add)、
    第 1 份照跑完、不算異常。判準來源:計劃預期值表 S10 列(〈範圍〉4、6)。翻紅釘:出錯收尾不刪 RUN → 第 1 份跑完全部而紅;轉印出錯直接停讀 → 子程序卡住、逾時而紅。"""
    import json as _j
    import threading as _th
    if _os_mod.name == "nt":
        raise _SrcOnly("非 POSIX,這段沒驗到")
    m = _load_lumos_inproc()
    try:
        beh = {"alphaCase": {"kill": [1, 2, 3, 4], "slow": 2}}
        for case in ("popen", "emit"):
            root, fake = _ckp_repo(4, beh)
            _CKP_CLEAN.extend([root, fake])
            real_popen, real_emit = m._choice_shard_popen, m._choice_shard_emit

            def popen(cmd, env):
                if env.get("LUMOS_CHOICE_SHARD", "").startswith("2/"):
                    raise OSError("開不了第 2 份(測試)")
                return real_popen(cmd, env)

            def emit(lock, k, n, raw):
                if k == 1:
                    raise OSError("寫不出去(測試)")
                return real_emit(lock, k, n, raw)
            before = _ckp_shard_dirs()
            # PYTHON_CPU_COUNT 只在直譯器啟動時讀,同程序中途設沒用:讀核數那支直接換成 10 核,CI 機器核數少也照樣切兩份
            real_cpus = m._choice_shard_cpus
            m._choice_shard_cpus = lambda *a, **k: (10, [])
            if case == "popen":
                m._choice_shard_popen = popen
            else:
                m._choice_shard_emit = emit
            try:
                rc, out, err = _ckm_inproc(root, fake, lambda mm: mm.cmd_choice_kill(mm.Env(Path(root) / _KSP_V), diff="main..HEAD"), floor="10",
                                           PYTHON_CPU_COUNT="10")
            finally:
                m._choice_shard_popen, m._choice_shard_emit, m._choice_shard_cpus = real_popen, real_emit, real_cpus
            runs = _ck_gov(root, kind="run")
            check(f"S10 {case}:印「平行跑時主程序出錯」、rc 2、暫存資料夾刪掉", "平行跑時主程序出錯" in err and rc == 2 and not (_ckp_shard_dirs() - before),
                  f"rc={rc}\n{err[-400:]}\n{out[-400:]}")
            want = 1 if case == "popen" else 2
            check(f"S10 {case}:已開的 {want} 份由監看執行緒停下(沒有收到訊號)、記 interrupted 的 run", len(runs) == want and all(x.get("interrupted") is True for x in runs)
                  and "收到中斷:正在跑" not in out and (case == "emit" or _ckp_watch_line(_ckp_shard_out(out, 1)) == 1), f"{runs}\n{out[-800:]}")
        # 兩條轉印都出錯:假子程序各印 300KB,轉印改丟棄式讀到 EOF(不卡)
        box = {}

        def go():
            box["r"] = _ckp_parent(m, {"1": {"bulk": 3000, "result": _ckp_res()}, "2": {"bulk": 3000, "result": _ckp_res()}},
                                   patch={"_choice_shard_emit": lambda *a: (_ for _ in ()).throw(OSError("寫不出去"))})
        t = _th.Thread(target=go, daemon=True)
        t.start()
        t.join(90)
        rc, out, err, rows, rr = box.get("r") or (None, "", "", [], None)
        check("S10 兩條轉印都出錯 → 都改丟棄式讀到 EOF、子程序不卡(兩份都 end)、主程序出錯 rc 2", not t.is_alive() and (1, "end") in rows and (2, "end") in rows
              and rc == 2 and "平行跑時主程序出錯" in err, f"alive={t.is_alive()} rc={rc} {rows}\n{err[-300:]}")
        if rr:
            _ck_cleanup(rr)
        # 第 2 份 worktree add 失敗:那份照現行記跑不出結果,第 1 份照跑完
        root, fake = _ckp_repo(4, {"alphaCase": {"kill": [1, 2, 3, 4]}})
        _CKP_CLEAN.extend([root, fake])
        real_git = _os_mod.path.realpath(str(Path(fake) / "git"))
        (Path(fake) / "git").unlink()
        (Path(fake) / "git").write_text(f"#!{sys.executable}\nimport os, sys\na = sys.argv[1:]\n"
                                        "if 'worktree' in a and 'add' in a and os.environ.get('LUMOS_CHOICE_SHARD', '').startswith('2/'):\n"
                                        "    sys.stderr.write('fatal: 假的 worktree add 失敗\\n')\n    sys.exit(128)\n"
                                        f"os.execv({real_git!r}, [{real_git!r}] + a)\n", encoding="utf-8")
        (Path(fake) / "git").chmod(0o755)
        r = _ck_run(root, fake, PYTHON_CPU_COUNT="10")
        evs = {e["fp"]: e for e in _ck_gov(root, kind="choice-kill")}
        fps = {i: _ck_fp(i, 4) for i in range(1, 5)}
        check("S10 第 2 份 worktree add 失敗 → 那份的壞法記跑不出結果(worktree add)、第 1 份照跑完(killed)、不算異常、rc 2",
              all(evs.get(fps[i], {}).get("verdict") == "no_result" and "worktree add" in str(evs[fps[i]].get("reason", "")) for i in (2, 4))
              and all(evs.get(fps[i], {}).get("verdict") == "killed" for i in (1, 3)) and "異常結束" not in r.stdout and r.returncode == 2,
              f"rc={r.returncode} {[(k[:6], v.get('verdict'), v.get('reason')) for k, v in evs.items()]}\n{r.stdout[-500:]}")
    finally:
        _ckp_flush_clean()
    # 主程序出錯(第 1 份轉印出錯)時,另一份沒有結果檔就結束 → 不印「第 2 份異常結束」(算進主程序出錯的中斷;代碼審 r2 整族掃)
    def bad_emit(lock, k, n, raw):
        if k == 1:
            raise OSError("假的轉印出錯")
    rc, out, err, rows, rr = _ckp_parent(m, {"1": {"print": ["甲"], "wait_stop": True, "result": _ckp_res(interrupted=True)}, "2": {"wait_stop": True, "rc": 1}},
                                         patch={"_choice_shard_emit": bad_emit})
    _ck_cleanup(rr)
    check("S10 主程序出錯、第 2 份沒有結果檔就結束 → 不印異常那句、印主程序出錯、rc 2", "異常結束" not in out and "平行跑時主程序出錯" in err and rc == 2
          and (2, "stop seen") in rows, f"rc={rc} {rows}\n{out[-400:]}{err[-300:]}")
    # 共用等待出錯後不再派新的(代碼審 r2 整族掃;〈範圍〉4):5 件工作 2 條工作者,第 1 件等第 2 件開跑後才丟例外 → 往外丟、settle 叫一次;
    # 第 2 件跑完的那條工作者看到出錯就不再取 3、4、5(主流程丟出來之後工作者是 daemon、還在背景,等 1.5 秒再看開過哪幾件)。
    # 第 2 件等到 settle 被叫才返回(代碼審 r3 U4):settle 只在主流程看到 errs 非空之後才叫,所以那時第 1 件的錯一定已寫進 errs——不靠固定睡 0.3 秒賭排程
    import time as _time
    started, two, settled, errs_in = [], _th.Event(), [], _th.Event()

    def one(k):
        started.append(k)
        if k == 1:
            two.wait(5)
            raise RuntimeError("第 1 件出錯")
        two.set()
        errs_in.wait(10)
        return k

    def settle():
        settled.append(1)
        errs_in.set()
    try:
        m._bt_run_workers([1, 2, 3, 4, 5], 2, one, settle)
        got = "沒丟"
    except RuntimeError as e:
        got = str(e)
    _time.sleep(1.5)
    check("S10 共用等待:一件出錯 → 往外丟、settle 一次、其他工作者不再取新的(只開過 1、2)", got == "第 1 件出錯" and settled == [1]
          and sorted(started) == [1, 2], f"{got} settle={settled} 開過={started}")


def t_choice_kill_parallel_rc_merge():
    """[選擇點變異平行 S15] 平行範圍有 1 行不唯一、1 行上次存活而守的測試沒變(帶過去)、--max-mutants 截掉 1 個,兩份都 rc 0 → 主程序照單份的字面各印一行、整次 rc 2(不唯一那一行 2026-12-15 起改由外層的〈待看〉印一次,這一支只把它算進離開碼;單份印一次由 t_choice_watch_items 守、平行印一次由 t_choice_watch_items_edges 守);
    只有帶過去的存活、其餘乾淨 → rc 1;兩份 rc 0、沒有這三種行 → rc 0;_choice_kill_rc 對這幾組輸入回的值等於手算的單份規則。判準來源:計劃預期值表 S15 列。
    翻紅釘:主程序不補不唯一 → rc 0 而紅;帶過去的存活不算 → rc 0 而紅。"""
    m = _load_lumos_inproc()
    nu = [{"file": _CHOICE_MAIN, "line": 30, "fp": "nu", "status": "not_unique", "mutant": {"row": "C-7", "identity": {"new_sha": "nu"}}}]
    carried = {("app/src/main/java/x/Old.kt", "cfp"): "survived"}
    ok = _ckp_res(killed=1)
    rc, out, _err, _rows, rr = _ckp_parent(m, {"1": {"result": ok}, "2": {"result": ok}}, nlines=5, max_mutants=4, nu=nu, carried=carried)
    _ck_cleanup(rr)
    check("S15 不唯一、帶過去、截掉各一 → 後兩種照單份字面各印一行、不唯一留給〈待看〉、rc 2", rc == 2 and "不唯一(前後各 2 行都相同" not in out
          and out.count("上次存活、守的測試") == 1 and out.count("還有 1 個沒跑(--max-mutants 4") == 1, f"rc={rc}\n{out[-800:]}")
    rc, out, _err, _rows, rr = _ckp_parent(m, {"1": {"result": ok}, "2": {"result": ok}}, nu=nu)
    _ck_cleanup(rr)
    check("S15 只有 1 行不唯一、兩份 rc 0、其餘乾淨 → rc 2(主程序把不唯一算進合成)", rc == 2 and "不唯一(前後各 2 行都相同" not in out, f"rc={rc}\n{out[-300:]}")
    rc, out, _err, _rows, rr = _ckp_parent(m, {"1": {"result": ok}, "2": {"result": ok}}, carried=carried)
    _ck_cleanup(rr)
    check("S15 只有帶過去的存活 → rc 1、印有存活提示", rc == 1 and "有存活:" in out, f"rc={rc}\n{out[-400:]}")
    rc, out, _err, _rows, rr = _ckp_parent(m, {"1": {"result": ok}, "2": {"result": ok}})
    _ck_cleanup(rr)
    rc2, _out2, err2, _rows, rr = _ckp_parent(m, {"1": {"result": ok}, "2": {"result": _ckp_res(killed=1, interrupted=True)}})
    _ck_cleanup(rr)
    check("S15 有一份結果檔 interrupted 真、沒跑 0、主程序沒收到訊號 → 算中斷、rc 2(代碼審 r2 整族掃)", rc2 == 2 and "中斷:" in err2, f"rc={rc2}\n{err2[-300:]}")
    check("S15 兩份 rc 0、沒有這三種行 → rc 0、不印「還有 N 個沒跑」(沒跑是 0;代碼審 r2 整族掃)", rc == 0 and "個沒跑" not in out, f"rc={rc}\n{out[-300:]}")
    f = m._choice_kill_rc
    check("S15 _choice_kill_rc 照單份規則:不唯一/沒跑/中斷/寫帳失敗/算不出 → 2、只有存活 → 1、都沒有 → 0",
          [f(0, [1], 0, False, 0, None, 0), f(0, [], 1, False, 0, None, 1), f(0, [], 0, True, 0, None, 0), f(0, [], 0, False, 1, None, 0),
           f(0, [], 0, False, 0, [("a", "b")], 0), f(1, [], 0, False, 0, None, 0), f(0, [], 0, False, 0, None, 3), f(0, [], 0, False, 0, [], 0)] == [2, 2, 2, 2, 2, 2, 1, 0])


def t_choice_kill_shard_env_not_inherited():
    """[選擇點變異平行 S5] 子程序開出的測試程序與檢查工具不繼承 LUMOS_CHOICE_SHARD* 變數(代碼審 r3 S1、K2、X1):_kill_run(跑測試)、_lint_spawn(檢查工具,
    shell 與參數清單兩種開法)開出的程序環境裡一個都沒有,其他變數照帶;在測試程序裡再叫一次 lumos(巢狀),_choice_shard_env 回 None、不被當成子程序
    (修前:RUN 還在、主程序編號不是它的父程序 → 被當成子程序、拿別份的結果檔)。_choice_shard_scrub_env 的兩側:LUMOS_CHOICE_SHARD 開頭的去掉、
    其餘(含 PYTHONUNBUFFERED、名字中間才出現的)留著。判準來源:計劃〈用詞〉子程序、〈範圍〉5 情況表。翻紅釘:_kill_run 或 _lint_spawn 不去掉 → 對應那條紅。"""
    import json as _j
    import shlex
    m = _load_lumos_inproc()
    # LUMOS_CHOICE_SINCE(測試覆寫生效日,_choice_since 與推送閘讀它)跟協調變數同樣以 LUMOS_CHOICE 開頭,要留著:前綴放寬到 LUMOS_CHOICE 時這條紅(代碼審 r4 T2)
    base = {"LUMOS_CHOICE_SHARD": "1/2:x", "LUMOS_CHOICE_SHARD_OUT": "/o", "LUMOS_CHOICE_SHARD_SECS": "9", "LUMOS_CHOICE_SHARD_PARENT": "1",
            "PYTHONUNBUFFERED": "1", "X_LUMOS_CHOICE_SHARD": "k", "LUMOS_KILL_TIMEOUT_FLOOR": "5", "LUMOS_CHOICE_SINCE": "2026-01-01"}
    got = m._choice_shard_scrub_env(base)
    check("S5 _choice_shard_scrub_env:LUMOS_CHOICE_SHARD 開頭的四個去掉、其餘四個(含 LUMOS_CHOICE_SINCE)照值留著、不動傳進來的",
          got == {"PYTHONUNBUFFERED": "1", "X_LUMOS_CHOICE_SHARD": "k", "LUMOS_KILL_TIMEOUT_FLOOR": "5", "LUMOS_CHOICE_SINCE": "2026-01-01"} and len(base) == 8,
          repr(got))
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckp-"))
    (tmp / "RUN").write_text("", encoding="utf-8")
    keep = dict(_os_mod.environ)
    probe = ("import os, sys, json; json.dump(sorted(k for k in os.environ if k.startswith(('LUMOS_CHOICE_SHARD', 'CKP_KEEP'))), open(sys.argv[1], 'w'))")
    nested = ("import importlib.machinery as M, importlib.util as U, sys; ld = M.SourceFileLoader('_ln', sys.argv[1]); sp = U.spec_from_loader('_ln', ld); "
              "m = U.module_from_spec(sp); ld.exec_module(m); open(sys.argv[2], 'w').write(repr(m._choice_shard_env()))")
    try:
        _os_mod.environ.update({"LUMOS_CHOICE_SHARD": "1/2:" + "a" * 12, "LUMOS_CHOICE_SHARD_OUT": str(tmp / "shard-1.json"), "LUMOS_CHOICE_SHARD_SECS": "60",
                                "LUMOS_CHOICE_SHARD_PARENT": "999999999", "CKP_KEEP": "1"})
        check("★前置★ 測試程序自己用這組變數時會被當成子程序(RUN 在,主程序編號對不上也成立)", (m._choice_shard_env() or {}).get("ok") is True)
        q = shlex.quote
        rc, *_r = m._kill_run(f"{q(sys.executable)} -c {q(probe)} {q(str(tmp / 'kr.json'))}", tmp, 60)
        seen = _j.loads((tmp / "kr.json").read_text(encoding="utf-8")) if (tmp / "kr.json").is_file() else None
        check("S5 _kill_run 開的測試程序:沒有 LUMOS_CHOICE_SHARD*、其他變數照帶", rc == 0 and seen == ["CKP_KEEP"], f"rc={rc} {seen}")
        rc, *_r = m._kill_run(f"{q(sys.executable)} -c {q(nested)} {q(GRAPHCTL)} {q(str(tmp / 'nest.txt'))}", tmp, 120)
        got = (tmp / "nest.txt").read_text(encoding="utf-8") if (tmp / "nest.txt").is_file() else None
        check("S5 測試程序裡巢狀再叫 lumos → _choice_shard_env 回 None(不被當成子程序)", rc == 0 and got == "None", f"rc={rc} {got!r}")
        pr = m._lint_spawn(f"{q(sys.executable)} -c {q(probe)} {q(str(tmp / 'ls.json'))}", str(tmp))
        pr.wait(60)
        seen = _j.loads((tmp / "ls.json").read_text(encoding="utf-8")) if (tmp / "ls.json").is_file() else None
        check("S5 _lint_spawn(shell 開法)開的檢查工具:沒有 LUMOS_CHOICE_SHARD*、其他變數照帶", seen == ["CKP_KEEP"], repr(seen))
        pr = m._lint_spawn("", str(tmp), argv=[sys.executable, "-c", probe, str(tmp / "la.json")], out_path=str(tmp / "la.out"))
        pr.wait(60)
        seen = _j.loads((tmp / "la.json").read_text(encoding="utf-8")) if (tmp / "la.json").is_file() else None
        check("S5 _lint_spawn(參數清單開法)開的檢查工具:沒有 LUMOS_CHOICE_SHARD*、其他變數照帶", seen == ["CKP_KEEP"], repr(seen))
    finally:
        _os_mod.environ.clear()
        _os_mod.environ.update(keep)
        _ck_cleanup(tmp)


def _ckp_reaped_rc(proc, wait=5):
    """等測試自己開的檢查工具結束(最多 wait 秒)→ 回傳碼(被 SIGKILL 是 -9);沒結束 → None。只等、不送訊號:收不收是受測的收尾的事,
    沒收的那支 sleep 30 會自己在 30 秒內結束(代碼審 r4 T1)。"""
    if proc is None:
        return None
    try:
        return proc.wait(wait)
    except subprocess.TimeoutExpired:
        return None


def t_choice_kill_shard_early_signal():
    """[選擇點變異平行 S16] 子程序在掃描中(還沒進 _ChoiceKillRun.run)收到 SIGTERM → 不跑任何配方、記一筆 interrupted 的 run、rc 2(處理器一進 cmd_choice_kill 就裝);
    在 _choice_kill_report 寫 run 那筆前收到 SIGTERM → run 那筆照記、正常結束、寫出結果檔。判準來源:計劃預期值表 S16 列(〈範圍〉3 ①)。
    翻紅釘:處理器照舊到 run 才裝 → 掃描中被預設動作直接結束(沒有 run)而紅;寫 run 那筆前沒裝 → 沒有結果檔而紅。"""
    import json as _j
    import signal as _sig
    import types
    if _os_mod.name == "nt":
        raise _SrcOnly("非 POSIX,這段沒驗到")
    # 沿用最外層狀態物件時(_choice_shard_reuse),設 on_first 的當下已收過訊號 → 立刻叫一次;沒收過 → 不叫(代碼審 r2 整族掃;〈範圍〉3 ①)
    m = _load_lumos_inproc()
    calls = []
    st = types.SimpleNamespace(got=[_sig.SIGTERM], hint=None, force_msg=None, force_rc=None, on_first=None)
    with m._choice_shard_reuse(st, None, "h", "f", lambda: calls.append(1)):
        pass
    st2 = types.SimpleNamespace(got=[], hint=None, force_msg=None, force_rc=None, on_first=None)
    with m._choice_shard_reuse(st2, None, "h", "f", lambda: calls.append(2)):
        pass
    check("S16 沿用狀態物件時已收過訊號 → on_first 立刻叫一次;沒收過 → 不叫;st 換成單份的 hint 與 force_rc 2", calls == [1] and st.on_first is not None
          and st.hint == "h" and st.force_rc == 2, f"{calls} {st}")
    # 外層已在工作樹模式(已有登記)→ 佔登記那段不動它:進出之後還是同一份登記、不收掉(代碼審 r2 整族掃)
    keep_reg, mine = m._LINT_WT_REG, {"外層": True}
    m._LINT_WT_REG = mine
    try:
        with m._choice_shard_hold_lint_reg():
            inner = m._LINT_WT_REG
        after = m._LINT_WT_REG
    finally:
        m._LINT_WT_REG = keep_reg
    check("S16 已有登記 → 佔登記那段不另建、不清掉", inner is mine and after is mine, f"{inner!r} {after!r}")
    # 沒有登記時:佔登記那段建一份、離開時經 _lint_wt_end(handler=False) 收掉,SIGTERM 處理器兩頭都不換(外層延後模式的處理器不能被蓋掉);
    # 對照:_lint_wt_end() 預設照舊把 SIGTERM 設回預設動作(代碼審 r3 B2:收尾跟 _lint_wt_begin(handler=False) 對稱、同一支)
    def sentinel(*_a):
        pass
    keep_term, keep_reg = _sig.getsignal(_sig.SIGTERM), m._LINT_WT_REG
    try:
        m._LINT_WT_REG = None
        _sig.signal(_sig.SIGTERM, sentinel)
        with m._choice_shard_hold_lint_reg():
            inner, h_in = m._LINT_WT_REG, _sig.getsignal(_sig.SIGTERM)
            tool = m._lint_spawn("exec sleep 30", str(Path.cwd()))   # 佔住期間開的檢查工具(代碼審 r4 T1)
            tool_reg, tool_live = tool is not None and tool.pid in (inner or {}).get("procs", {}), tool is not None and tool.poll() is None
        after, h_out = m._LINT_WT_REG, _sig.getsignal(_sig.SIGTERM)
        tool_rc = _ckp_reaped_rc(tool)
        # 對照:外層已在工作樹模式 → 佔住期間開的工具歸外層,離開佔住時不收(還活著),外層離開時才收
        m._lint_wt_begin(handler=False)
        outer = m._LINT_WT_REG
        with m._choice_shard_hold_lint_reg():
            tool2 = m._lint_spawn("exec sleep 30", str(Path.cwd()))
        tool2_live = tool2 is not None and tool2.poll() is None and tool2.pid in outer["procs"]
        m._lint_wt_end(handler=False)
        tool2_rc = _ckp_reaped_rc(tool2)
        m._lint_wt_begin(handler=False)
        m._lint_wt_end(handler=False)
        h_nf = _sig.getsignal(_sig.SIGTERM)
        m._lint_wt_begin(handler=False)
        m._lint_wt_end()
        h_def, reg_def = _sig.getsignal(_sig.SIGTERM), m._LINT_WT_REG
    finally:
        _sig.signal(_sig.SIGTERM, keep_term)
        m._LINT_WT_REG = keep_reg
    check("S16 沒有登記 → 佔登記那段建一份、離開後清掉,SIGTERM 處理器進出都沒被換", isinstance(inner, dict) and after is None and h_in is sentinel
          and h_out is sentinel, f"{inner!r} {after!r} {h_in} {h_out}")
    check("S16 _lint_wt_end(handler=False) 不換 SIGTERM;★對照★ _lint_wt_end() 設回預設動作、清登記", h_nf is sentinel and h_def == _sig.SIG_DFL and reg_def is None,
          f"{h_nf} {h_def} {reg_def!r}")
    # 收尾(_lint_wt_end 裡的 _lint_wt_reap)真的收掉佔住期間開的工具程序(代碼審 r4 T1):離開後那支 sleep 30 已被 SIGKILL、可被等到(不是 30 秒後自己結束)
    check("★前置★ S16 佔住期間開的檢查工具有登記、開出來時活著", tool_reg and tool_live, f"reg={tool_reg} live={tool_live}")
    check("S16 沒有登記 → 離開佔住時收掉佔住期間開的檢查工具(被 SIGKILL,不是留成孤兒)", tool_rc == -_sig.SIGKILL, f"rc={tool_rc}")
    check("S16 ★對照★ 外層已有登記 → 離開佔住時不收外層的工具(還活著),外層離開工作樹模式時才收", tool2_live and tool2_rc == -_sig.SIGKILL,
          f"live={tool2_live} rc={tool2_rc}")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckp-"))
    roots = [tmp]
    try:
        root, fake = _ckp_repo(2, {"alphaCase": {"kill": [1, 2]}}, par=None)
        mark = tmp / "mark"
        sg = _ckp_slow_sg(fake, mark, 3)
        roots += [root, fake, sg]
        env = _ck_env(fake, tmp / "run.log", **_ckp_child_env(tmp / "o"))
        env.update(_ckp_run_path(fake, sg))
        p = subprocess.Popen([sys.executable, GRAPHCTL, "--vault", str(Path(root) / _KSP_V), "choice-kill", "--diff", "main..HEAD"], cwd=root,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env, stdin=subprocess.DEVNULL, preexec_fn=_ppc_sigint_default)
        _ckp_wait(lambda: mark.exists() or p.poll() is not None, 60)
        p.send_signal(_sig.SIGTERM)
        _out, err = p.communicate(timeout=120)
        runs = _ck_gov(root, kind="run")
        res = _j.loads((tmp / "o" / "out.json").read_text(encoding="utf-8")) if (tmp / "o" / "out.json").is_file() else {}
        check("S16 掃描中收到 SIGTERM → 不跑任何配方、一筆 interrupted 的 run、rc 2、結果檔 interrupted 真", not _ckp_muts(tmp / "run.log") and len(runs) == 1
              and runs[0].get("interrupted") is True and p.returncode == 2 and res.get("interrupted") is True, f"rc={p.returncode} {runs} {res}\n{err[-400:]}")
        # 寫 run 那筆前收到:另開一個 Python 載入 lumos 跑子程序模式,寫 run 那筆的前一刻對自己送 SIGTERM。放在子程序裡跑(代碼審 r1 T5):
        # 護欄失效時死的是那個子程序(回傳碼 -15)、這裡變成一條紅斷言,不會連測試程序自己(與切片裡同一片的其他測試)一起被殺
        root2, fake2 = _ckp_repo(2, {"alphaCase": {"kill": [1, 2]}}, par=None)
        roots += [root2, fake2]
        rc_file = tmp / "rc.txt"
        drv = ("import importlib.machinery, importlib.util, os, signal, sys\nfrom pathlib import Path\n"
               "ld = importlib.machinery.SourceFileLoader('_lumos_s16', sys.argv[1])\nsp = importlib.util.spec_from_loader('_lumos_s16', ld)\n"
               "m = importlib.util.module_from_spec(sp)\nld.exec_module(m)\nreal = m._choice_gate_event\n"
               "def gate(rr, kind, *a, **kw):\n    if kind == 'run':\n        os.kill(os.getpid(), signal.SIGTERM)\n    return real(rr, kind, *a, **kw)\n"
               "m._choice_gate_event = gate\nrc = m.cmd_choice_kill(m.Env(Path(sys.argv[2])), diff='main..HEAD')\n"
               "Path(sys.argv[3]).write_text(str(rc), encoding='utf-8')\n")
        p2 = subprocess.run([sys.executable, "-c", drv, GRAPHCTL, str(Path(root2) / _KSP_V), str(rc_file)], cwd=root2, capture_output=True, text=True,
                            env=_ck_env(fake2, None, **_ckp_child_env(tmp / "p")), stdin=subprocess.DEVNULL, timeout=150, preexec_fn=_ppc_sigint_default)
        runs = _ck_gov(root2, kind="run")
        rc = rc_file.read_text(encoding="utf-8").strip() if rc_file.is_file() else None
        check("S16 寫 run 那筆前收到 SIGTERM → 程序沒被訊號殺掉、run 照記、正常結束(rc 0)、寫出結果檔", p2.returncode == 0 and rc == "0" and len(runs) == 1
              and (tmp / "p" / "out.json").is_file(), f"程序回傳碼={p2.returncode} rc={rc} {runs}\n{p2.stderr[-300:]}")
    finally:
        _ck_cleanup(*roots)


def t_choice_kill_parallel_no_time_left():
    """[選擇點變異平行 S17] 主程序做完前置檢查時剩下秒數(--max-seconds 31 扣 30 秒與已花的)不到 1 秒 → 不開任何子程序、印「還有 M 個沒跑」、rc 2;子程序拿到的
    LUMOS_CHOICE_SHARD_SECS 比它自己前置花掉的少 → 不跑任何配方(連基準都不跑)、run 那筆 ran 0、結果檔 unrun 是全部。判準來源:計劃預期值表 S17 列(〈範圍〉3 時限)。
    翻紅釘:不扣收尾的 30 秒 → 開了子程序而紅;子程序不換算時限 → 跑了配方而紅。"""
    import json as _j
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckp-"))
    roots = [tmp]
    try:
        root, fake = _ckp_repo(3, {"alphaCase": {"kill": [1, 2, 3]}})
        roots += [root, fake]
        r = _ck_run(root, fake, "--max-seconds", "31", runlog=tmp / "a.log", PYTHON_CPU_COUNT="10")
        check("S17 剩不到 1 秒 → 不開子程序(沒有 run、沒有壞法)、印還有 3 個沒跑、rc 2", not _ck_gov(root, kind="run") and not _ckp_muts(tmp / "a.log")
              and "還有 3 個沒跑" in r.stdout and r.returncode == 2, f"rc={r.returncode}\n{r.stdout[-400:]}{r.stderr[-300:]}")
        # 提示要講清楚是平行的 30 秒收尾預留吃掉時限、同一組旗標再跑也一樣;給兩條出路(代碼審 r1 A2/E1)
        check("S17 剩不到 1 秒的提示寫明 30 秒預留、--max-seconds 要大於 31、或把 choice_kill.parallel 設 1,不叫人照原樣再跑一次",
              "30 秒" in r.stdout and "大於 31" in r.stdout and "choice_kill.parallel 設 1" in r.stdout and "再跑一次" not in r.stdout
              and "--max-seconds 31" in r.stdout, r.stdout[-500:])
        # --max-seconds 是 inf、nan 時參數檢查就擋(單份與平行共用 _choice_kill_base;代碼審 r1 E2)
        import contextlib
        import io
        m = _load_lumos_inproc()
        for bad in ("inf", "nan", "-inf", "0", "-1"):   # 0 是邊界:「大於 0」才收(代碼審 r2 整族掃)
            e = io.StringIO()
            try:
                with contextlib.redirect_stderr(e):
                    got = m._choice_kill_base(None, "main..HEAD", None, None, 30, float(bad))
            except Exception as ex:   # noqa: BLE001 — 參數檢查沒擋住會往下走到讀 repo(env 是 None)而丟例外
                got = repr(ex)
            check(f"S17 --max-seconds {bad} → 參數檢查擋下(rc 2、說明要有限的正數)", got == 2 and "--max-seconds" in e.getvalue(), f"{got!r} {e.getvalue()}")
        r = _ck_run(root, fake, "--max-seconds", "inf", runlog=tmp / "c.log", PYTHON_CPU_COUNT="10")
        check("S17 真跑 --max-seconds inf → rc 2、擋下、沒有 Traceback、沒開任何子程序", r.returncode == 2 and "擋下" in r.stderr and "Traceback" not in r.stderr
              and not _ckp_muts(tmp / "c.log"), f"rc={r.returncode}\n{r.stderr[-400:]}")
        root, fake = _ckp_repo(3, {"alphaCase": {"kill": [1, 2, 3]}}, par=None)
        sg = _ckp_slow_sg(fake, tmp / "mk", 1.5)
        roots += [root, fake, sg]
        r = _ck_run(root, fake, runlog=tmp / "b.log", **_ckp_child_env(tmp / "o", secs="0.5"), **_ckp_run_path(fake, sg))
        runs = _ck_gov(root, kind="run")
        res = _j.loads((tmp / "o" / "out.json").read_text(encoding="utf-8")) if (tmp / "o" / "out.json").is_file() else {}
        check("S17 子程序拿到 0.5 秒、自己前置就花了 1.5 秒 → 不跑任何配方、ran 0、結果檔 unrun 3", not _ck_log(tmp / "b.log") and len(runs) == 1
              and runs[0].get("ran") == 0 and res.get("unrun") == 3 and r.returncode == 2, f"rc={r.returncode} {runs} {res}\n{r.stderr[-300:]}")
        # 每一份開之前各看一次剩下秒數(代碼審 r2 整族掃):整體那道剩 100 秒(過),兩份開之前各算一次,其中一份只剩 0.5 秒 → 那份不開、它的行算沒跑、rc 2
        # (兩份同時開,哪一份拿到 0.5 不固定,只斷言恰好一份開了)
        left = [100.0, 100.0, 0.5]
        rc, out, _err, rows, rr = _ckp_parent(m, {"1": {"result": _ckp_res(killed=2)}, "2": {"result": _ckp_res(killed=2)}},
                                              patch={"_choice_shard_remaining": lambda *a, **k: left.pop(0) if left else 100.0})
        _ck_cleanup(rr)
        st2 = {k for k, ev in rows if ev.startswith("start")}
        check("S17 其中一份開之前剩不到 1 秒 → 那份不開、它的行算沒跑、rc 2", len(st2) == 1 and out.count("=沒開") == 1 and "沒跑 2、" in out and rc == 2,
              f"rc={rc} {rows}\n{out[-400:]}")
    finally:
        _ck_cleanup(*roots)


def t_choice_kill_parallel_audit_per_shard():
    """[選擇點變異平行 S20] 兩份裡只有第 2 份的抽查判錯(第 2 份的沒有條款經過的行真的會被殺掉)→ 只有第 2 份在這個版本改跑全部守的測試(它那幾行沒有 via cov),
    第 1 份照依覆蓋選的子集跑(沒抽到的 none 行 via cov)。判準來源:計劃預期值表 S20 列(〈範圍〉2 每份各自抽;〈天花板〉判錯不互傳)。
    翻紅釘:主程序統一抽查、判錯傳給全部 → 第 1 份也沒有 via cov 而紅;子程序不帶 --cov-audit → 沒有抽查而紅。"""
    roots = []
    try:
        root, fake = _ckc_repo(6, {"__cov__": {"pass": {"alphaCase": [6]}}, "alphaCase": {"kill": [2, 4]}})
        roots += [root, fake]
        _ckp_set_cfg(root, parallel=2)
        r = _ck_run(root, fake, "--cov-audit", "1", PYTHON_CPU_COUNT="10")
        fps = {i: _ck_fp(i, 6) for i in range(1, 7)}
        evs = {e["fp"]: e for e in _ck_gov(root, kind="choice-kill")}
        aud = [e for e in _ck_gov(root, kind="cov-audit") if e.get("reach") == "none"]
        wrong = {e["fp"] for e in aud if e.get("wrong") is True}
        check("S20 兩份各抽 1 行 none:第 2 份那行判錯、第 1 份那行一致", len(_ck_gov(root, kind="run")) == 2 and len(aud) == 2 and len(wrong) == 1
              and wrong <= {fps[2], fps[4]} and {e["fp"] for e in aud} - wrong <= {fps[1], fps[3], fps[5]},
              f"{aud}\n{[ln for ln in r.stderr.splitlines() if '覆蓋' in ln]}\n{r.stdout[-600:]}{r.stderr[-300:]}")
        check("S20 只有第 2 份改跑全部(2、4 都 via run、殺掉)", all(evs.get(fps[i], {}).get("via") == "run" and evs[fps[i]].get("verdict") == "killed" for i in (2, 4)),
              repr({i: (evs.get(fps[i], {}).get("via"), evs.get(fps[i], {}).get("verdict")) for i in range(1, 7)}))
        check("S20 第 1 份照依覆蓋選:沒抽到的兩行 none 記 via cov", sum(1 for i in (1, 3, 5) if evs.get(fps[i], {}).get("via") == "cov") == 2,
              repr({i: evs.get(fps[i], {}).get("via") for i in (1, 3, 5)}))
    finally:
        _ck_cleanup(*roots)


def t_choice_kill_parallel_sweep_stale():
    """[選擇點變異平行 S22] 系統暫存資料夾裡一個修改時間 25 小時前的 lumos-ckshard- 資料夾、一個 1 小時前的 → 平行開跑後只剩 1 小時前那個(這次自己建的跑完刪掉);
    --max-seconds 大於 _ISOLATED_WT_STALE_SEC − 3600 → 照單份跑、印一行原因。判準來源:計劃預期值表 S22 列(_isolated_worktree_sweep、_ISOLATED_WT_STALE_SEC)。
    翻紅釘:不清 → 25 小時那個還在而紅;清的時限寫錯成一小時 → 1 小時那個也被清而紅;不擋長時限 → 開了兩份而紅。"""
    import time as _time
    base = Path(_os_mod.path.realpath(tempfile.gettempdir()))
    old, new = Path(tempfile.mkdtemp(prefix="lumos-ckshard-ckpold", dir=base)), Path(tempfile.mkdtemp(prefix="lumos-ckshard-ckpnew", dir=base))
    now = _time.time()
    _os_mod.utime(old, (now - 25 * 3600, now - 25 * 3600))
    _os_mod.utime(new, (now - 3600, now - 3600))
    roots = [old, new]
    try:
        root, fake = _ckp_repo(2, {"alphaCase": {"kill": [1, 2]}})
        roots += [root, fake]
        r = _ck_run(root, fake, PYTHON_CPU_COUNT="10")
        check("S22 平行開跑後 25 小時前那個被清、1 小時前那個還在", not old.exists() and new.exists() and len(_ck_gov(root, kind="run")) == 2,
              f"{old.exists()} {new.exists()}\n{r.stdout[-300:]}")
        m = _load_lumos_inproc()
        root, fake = _ckp_repo(2, {"alphaCase": {"kill": [1, 2]}})
        roots += [root, fake]
        r = _ck_run(root, fake, "--max-seconds", str(int(m._ISOLATED_WT_STALE_SEC - 3600 + 60)), PYTHON_CPU_COUNT="10")
        runs = _ck_gov(root, kind="run")
        check("S22 --max-seconds 超過清舊時限減一小時 → 單份、印原因", len(runs) == 1 and "shard" not in runs[0] and "這次照單份跑" in r.stdout,
              f"{runs}\n{r.stdout[-300:]}")
    finally:
        _ck_cleanup(*roots)


def t_choice_kill_parallel_result_file_validity():
    """[選擇點變異平行 S26] 某份的結果檔少了 unrun(另案 killed 是 -1、另案 interrupted 是 0)→ 主程序把那份當異常結束、印「第 2 份異常結束」、rc 2;
    讀檔函式對三案都回 None、對完整的回原樣。判準來源:計劃預期值表 S26 列(〈用詞〉結果檔讀得懂)。翻紅釘:只看鍵在不在 → killed -1 那案紅;用 isinstance → interrupted 0 那案紅。"""
    m = _load_lumos_inproc()
    good = _ckp_res(killed=1)
    for name, bad in (("缺 unrun", {k: v for k, v in good.items() if k != "unrun"}), ("killed -1", dict(good, killed=-1)), ("interrupted 0", dict(good, interrupted=0)),
                      ("killed True", dict(good, killed=True))):
        rc, out, _err, _rows, rr = _ckp_parent(m, {"1": {"result": good}, "2": {"result": bad}})
        _ck_cleanup(rr)
        check(f"S26 結果檔{name} → 第 2 份異常結束、rc 2", "第 2 份異常結束" in out and "第 1 份異常" not in out and rc == 2, f"rc={rc}\n{out[-400:]}")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckp-"))
    try:
        import json as _j
        (tmp / "g.json").write_text(_j.dumps(good), encoding="utf-8")
        (tmp / "e.json").write_text(_j.dumps(dict(good, extra=1)), encoding="utf-8")
        check("S26 讀檔:完整 → 原樣;多一個鍵 → None;不存在 → None", m._choice_shard_read_result(tmp / "g.json") == good
              and m._choice_shard_read_result(tmp / "e.json") is None and m._choice_shard_read_result(tmp / "nope.json") is None)
    finally:
        _ck_cleanup(tmp)


def t_choice_kill_parallel_truncation_warning():
    """[選擇點變異平行 S27] 使用者 --only 5 行、--max-mutants 3、平行 2 份 → 主程序照單份的字面在標準錯誤印「截掉 2 個」一次、不帶前綴,子程序不再各印一次。
    判準來源:計劃預期值表 S27 列(_choice_kill_add_todo 字面)。翻紅釘:子程序拿使用者的 --only → 各印一次而紅;主程序不印 → 0 次而紅。"""
    roots = []
    try:
        root, fake = _ckp_repo(6, {"alphaCase": {"kill": [1, 2, 3, 4, 5, 6]}})
        roots += [root, fake]
        r = _ck_run(root, fake, *[a for i in range(1, 6) for a in ("--only", _ck_loc(i))], "--max-mutants", "3", PYTHON_CPU_COUNT="10")
        allout = r.stdout + r.stderr
        hit = [ln for ln in r.stderr.splitlines() if "截掉 2 個" in ln]
        check("S27 「截掉 2 個」只印一次、在標準錯誤、不帶前綴", allout.count("截掉") == 1 and len(hit) == 1 and hit[0].startswith("⚠ --only 給的 5 行共 5 個壞法")
              and len(_ck_gov(root, kind="run")) == 2, f"{allout[-800:]}")
    finally:
        _ck_cleanup(*roots)
    # 沒給 --only 時壞法數超過 --max-mutants 是一般截斷,不印這句(只有 --only 指名的行被截掉才講;代碼審 r2 整族掃);給了而沒超過也不印
    import contextlib, io
    m = _load_lumos_inproc()
    todo = [{"file": _CHOICE_MAIN, "line": i} for i in range(5)]
    outs = []
    for only, mm in ((None, 3), ([_ck_loc(i) for i in range(1, 6)], 5), ([_ck_loc(i) for i in range(1, 6)], 3)):
        e = io.StringIO()
        with contextlib.redirect_stderr(e):
            m._choice_kill_trunc_warn(todo, only, mm)
        outs.append(e.getvalue())
    check("S27 沒給 --only → 不印;給了而沒超過(5 對 5)→ 不印;給了而超過 → 印截掉 2 個", outs[0] == "" and outs[1] == "" and "截掉 2 個" in outs[2], repr(outs))


def t_choice_kill_parallel_deadline_env():
    """[選擇點變異平行 S30] 主程序開跑後已花 5 秒、--max-seconds 600 → 傳給子程序的 LUMOS_CHOICE_SHARD_SECS 是 565(±1);子程序前置花 10 秒 → max_seconds 555(±1);
    呼叫端:主程序前置已花 40 秒、--max-seconds 600 → 兩份子程序各自收到的 LUMOS_CHOICE_SHARD_SECS 都在 (527, 530](600 − 30 − 40,減去開子程序前多花的零頭,留 3 秒給機器忙;
    假子程序在自己那端記下收到的值,代碼審 r4 F1);
    真跑:兩份子程序各自印的總時限落在 (500, 570](600 − 30 − 前置秒數),測試程序的環境沒有任何 LUMOS_CHOICE_SHARD* 變數(代碼審 r3 S1、K2)。
    判準來源:計劃預期值表 S30 列(〈範圍〉3 時限)。翻紅釘:不扣 30 秒 → 570 而紅;子程序不扣自己前置 → 555 那條紅;呼叫端不扣主程序前置秒數或傳固定值 → 呼叫端那條紅;
    開測試程序不去掉變數 → 環境那條紅。"""
    import re as _re
    m = _load_lumos_inproc()
    got = m._choice_shard_remaining(600.0, 100.0, now=105.0)
    check("S30 已花 5 秒、--max-seconds 600 → 565", abs(got - 565) <= 1, repr(got))
    got = m._choice_shard_child_max(565.0, 0.0, 10.0)
    check("S30 子程序前置 10 秒 → max_seconds 555", abs(got - 555) <= 1, repr(got))
    e = m._choice_shard_child_env({"A": "1"}, 2, 3, "0123456789ab", "/x/out.json", 565.0)
    check("S30 子程序環境:五個變數、SECS 565、主程序編號是自己的 pid", e.get("LUMOS_CHOICE_SHARD") == "2/3:0123456789ab" and e.get("LUMOS_CHOICE_SHARD_OUT") == "/x/out.json"
          and abs(float(e.get("LUMOS_CHOICE_SHARD_SECS", "0")) - 565) <= 1 and e.get("PYTHONUNBUFFERED") == "1" and e.get("A") == "1"
          and e.get("LUMOS_CHOICE_SHARD_PARENT") == str(_os_mod.getpid()), repr(e))
    # 呼叫端真的照「開子程序當下剩下的秒數」傳(代碼審 r4 F1):主程序前置已花 40 秒 → 600 − 30 − 40 = 530;假子程序記下自己環境裡收到的 SECS
    rc, out, err, rows, rr = _ckp_parent(m, {"1": {"result": _ckp_res()}, "2": {"result": _ckp_res()}}, pre=40.0)
    _ck_cleanup(rr)
    secs = {k: float(ev.rsplit(" ", 2)[1]) for k, ev in rows if ev.startswith("start ")}
    check("S30 呼叫端:前置已花 40 秒、--max-seconds 600 → 兩份子程序收到的 LUMOS_CHOICE_SHARD_SECS 都在 (527, 530]", sorted(secs) == [1, 2]
          and all(527 < v <= 530 for v in secs.values()) and rc == 0, f"rc={rc} {secs}\n{out[-300:]}{err[-200:]}")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckp-"))
    roots = [tmp]
    try:
        root, fake = _ckp_repo(2, {"alphaCase": {"kill": [1, 2]}})
        roots += [root, fake]
        r = _ck_run(root, fake, "--max-seconds", "600", runlog=tmp / "a.log", PYTHON_CPU_COUNT="10")
        # 測試程序看不到 LUMOS_CHOICE_SHARD*(子程序開測試程序時去掉,代碼審 r3 S1、K2),SECS 改看子程序自己印的總時限:600 − 30 − 前置秒數,落在 (500, 570]
        rows = [x for x in _ck_log(tmp / "a.log") if len(x) >= 6]
        wts = {x[2] for x in rows if x[1] != "base"}
        tl = [int(x) for x in _re.findall(r"總時限 (\d+) 秒", r.stdout)]
        check("S30 真跑:兩份(兩棵工作樹)、各份子程序印的總時限都在 (500, 570](扣了 30 秒收尾與主程序前置)", len(wts) == 2 and len(tl) == 2
              and all(500 < t <= 570 for t in tl), f"{wts} {tl}\n{r.stdout[-300:]}")
        check("S30 真跑:測試程序的環境沒有任何 LUMOS_CHOICE_SHARD* 變數(含基準那幾次)", rows and all(x[4] == "" for x in rows), repr([x[4] for x in rows]))
        # 子程序的時限照 LUMOS_CHOICE_SHARD_SECS 換算,不照指令上的 --max-seconds(那只是備援;代碼審 r2 整族掃):SECS 100、--max-seconds 600 → 總時限 ≤ 100
        root, fake = _ckp_repo(2, {"alphaCase": {"kill": [1, 2]}}, par=None)
        roots += [root, fake]
        r = _ck_run(root, fake, "--max-seconds", "600", runlog=tmp / "c.log", **_ckp_child_env(tmp / "c", secs="100"))
        tl = [int(x) for x in _re.findall(r"總時限 (\d+) 秒", r.stdout + r.stderr)]
        check("S30 子程序 SECS 100、指令帶 --max-seconds 600 → 總時限照 SECS(≤ 100)", tl and all(t <= 100 for t in tl), f"{tl}\n{r.stdout[-300:]}")
    finally:
        _ck_cleanup(*roots)


def t_choice_kill_parallel_no_spawn_after_signal():
    """[選擇點變異平行 S32] 本體 _choice_kill_parallel_no_spawn_after_signal_body 會對自己送 SIGTERM,放進另開的 Python 跑(_run_body_in_child;代碼審 r2 U2):
    護欄失效時死的是那個子程序、這裡變成一條紅斷言。條款與判準見本體說明。"""
    _run_body_in_child("_choice_kill_parallel_no_spawn_after_signal_body")


def _choice_kill_parallel_no_spawn_after_signal_body():
    """[選擇點變異平行 S32] 主程序開第 2 份之前已收到一個只送給它的 SIGTERM → 不開第 2 份、它的行算進「沒跑」、rc 2;另案 RUN 刪掉時第 2 份正好剛開出來(真的子程序、
    結果檔旁沒有 RUN)→ 一條配方都不跑、記一筆 interrupted 的 run、結果檔 interrupted 真。判準來源:計劃預期值表 S32 列(〈範圍〉3、5)。
    翻紅釘:開每份前不看停止 → 第 2 份開了而紅;run 進來不看旗標 → 跑了配方而紅。"""
    import json as _j
    import signal as _sig
    if _os_mod.name == "nt":
        raise _SrcOnly("非 POSIX,這段沒驗到")
    m = _load_lumos_inproc()
    real_popen = m._choice_shard_popen

    def popen(cmd, env):
        p = real_popen(cmd, env)
        if env.get("LUMOS_CHOICE_SHARD", "").startswith("1/"):
            _os_mod.kill(_os_mod.getpid(), _sig.SIGTERM)
        return p

    rc, out, err, rows, rr = _ckp_parent(m, {"1": {"wait_stop": True, "result": _ckp_res(unrun=1, interrupted=True)}, "2": {"result": _ckp_res()}},
                                         patch={"_choice_shard_popen": popen}, delay={6: 1.0})   # 第 2 份(第一行是第 2 個壞法、第 6 行)晚 1 秒
    _ck_cleanup(rr)
    started = {k for k, ev in rows if ev.startswith("start")}
    # 逐條件補(代碼審 r2 整族掃):收到訊號時 RUN 刪不掉(on_first 的刪檔失敗)→ 開第 2 份前照樣看「收過訊號」不開;
    # 沒收到訊號、RUN 被別人刪了(第 1 份開出來之後)→ 開第 2 份前看到 RUN 不在、不開
    def popen_rm(cmd, env):
        p = real_popen(cmd, env)
        if env.get("LUMOS_CHOICE_SHARD", "").startswith("1/"):
            Path(env["LUMOS_CHOICE_SHARD_OUT"]).with_name("RUN").unlink()
        return p
    real_drop = m._choice_shard_drop_run
    for lab, pt, sp in (("收到 SIGTERM 而 RUN 刪不掉", {"_choice_shard_popen": popen, "_choice_shard_drop_run": lambda _p: False}, {"result": _ckp_res(interrupted=True)}),
                        ("沒收到訊號、RUN 被別人刪了", {"_choice_shard_popen": popen_rm}, {"wait_stop": True, "result": _ckp_res(unrun=1, interrupted=True)})):
        rc2, out2, err2, rows2, rr2 = _ckp_parent(m, {"1": sp, "2": {"result": _ckp_res()}}, patch=pt, delay={6: 1.0})
        m._choice_shard_drop_run = real_drop
        _ck_cleanup(rr2)
        st2 = {k for k, ev in rows2 if ev.startswith("start")}
        check(f"S32 {lab} → 第 2 份沒開、rc 2", st2 == {1} and "2/2=沒開" in out2 and rc2 == 2, f"rc={rc2} {rows2}\n{out2[-400:]}{err2[-200:]}")
    # 兩份都開了之後主程序才收到 SIGTERM、兩份結果檔都乾淨(沒中斷、沒跑 0)→ 整次照樣算中斷、rc 2(代碼審 r2 整族掃)
    def popen2(cmd, env):
        p = real_popen(cmd, env)
        if env.get("LUMOS_CHOICE_SHARD", "").startswith("2/"):
            _os_mod.kill(_os_mod.getpid(), _sig.SIGTERM)
        return p
    rc3, out3, err3, rows3, rr3 = _ckp_parent(m, {"1": {"wait_stop": True, "result": _ckp_res(killed=2)}, "2": {"wait_stop": True, "result": _ckp_res(killed=2)}},
                                              patch={"_choice_shard_popen": popen2})
    _ck_cleanup(rr3)
    check("S32 兩份都開了才收到 SIGTERM、兩份結果都乾淨 → 算中斷、rc 2", rc3 == 2 and "中斷:" in err3 and "沒跑 0、" in out3, f"rc={rc3} {rows3}\n{out3[-300:]}{err3[-300:]}")
    check("S32 開第 2 份之前已收到 SIGTERM → 第 2 份沒開、它的 2 行算沒跑、rc 2", started == {1} and "2/2=沒開" in out and "沒跑 3" in out and rc == 2
          and (1, "stop seen") in rows, f"rc={rc} {rows}\n{out[-500:]}{err[-300:]}")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckp-"))
    roots = [tmp]
    try:
        root, fake = _ckp_repo(2, {"alphaCase": {"kill": [1, 2]}}, par=None)
        roots += [root, fake]
        r = _ck_run(root, fake, runlog=tmp / "a.log", **_ckp_child_env(tmp / "o", run=False))
        runs = _ck_gov(root, kind="run")
        res = _j.loads((tmp / "o" / "out.json").read_text(encoding="utf-8")) if (tmp / "o" / "out.json").is_file() else {}
        # 判「runner 一次都沒被叫」(含基準),不只看配方:進 cmd_guard_kill 之後第一條配方前也會看停止,只看配方抓不到「進來時不看該不該停」(代碼審 r2 整族掃)
        check("S32 RUN 已刪時才開出來的那份 → 一條配方都不跑(連基準都不量)、interrupted 的 run、結果檔 interrupted 真", not _ck_log(tmp / "a.log") and len(runs) == 1
              and runs[0].get("interrupted") is True and res.get("interrupted") is True and r.returncode == 2, f"rc={r.returncode} {runs} {res}\n{r.stderr[-300:]}")
    finally:
        _ck_cleanup(*roots)


def t_choice_kill_parallel_abnormal_after_interrupt():
    """[選擇點變異平行 S34] 本體 _choice_kill_parallel_abnormal_after_interrupt_body 會對測試程序自己送 SIGINT,放進另開的 Python 跑(_run_body_in_child;代碼審 r3 U1):
    凡是對自己送訊號的測試一律隔離,不分訊號種類——SIGINT 沒被接住時丟的 KeyboardInterrupt 一樣打斷整支測試程序(實測 EXIT 130)。條款與判準見本體說明。"""
    _run_body_in_child("_choice_kill_parallel_abnormal_after_interrupt_body")


def _choice_kill_parallel_abnormal_after_interrupt_body():
    """[選擇點變異平行 S34] 主程序已收到一個 SIGINT 之後,第 2 份才沒有結果檔就結束 → 算中斷、不印「第 2 份異常結束」、印「中斷:」、rc 2。
    判準來源:計劃預期值表 S34 列(〈範圍〉6)。翻紅釘:異常那句不看收過中斷訊號 → 印了而紅。"""
    import signal as _sig
    if _os_mod.name == "nt":
        raise _SrcOnly("非 POSIX,這段沒驗到")
    m = _load_lumos_inproc()
    real_popen = m._choice_shard_popen

    def popen(cmd, env):
        p = real_popen(cmd, env)
        if env.get("LUMOS_CHOICE_SHARD", "").startswith("2/"):
            _os_mod.kill(_os_mod.getpid(), _sig.SIGINT)
        return p
    old = _sig.signal(_sig.SIGINT, _sig.default_int_handler)   # 背景分片可能繼承「忽略 SIGINT」;lumos 只在預設處理器時接手
    try:
        rc, out, err, rows, rr = _ckp_parent(m, {"1": {"wait_stop": True, "result": _ckp_res(interrupted=True)}, "2": {"wait_stop": True, "rc": 1}},
                                             patch={"_choice_shard_popen": popen})
    finally:
        _sig.signal(_sig.SIGINT, old)
    _ck_cleanup(rr)
    check("S34 收過 SIGINT 後第 2 份沒有結果檔就結束 → 算中斷、不印異常那句、印中斷:、rc 2", "異常結束" not in out and "中斷:判定完整" in err and rc == 2
          and (2, "stop seen") in rows, f"rc={rc} {rows}\n{out[-400:]}{err[-300:]}")


def t_choice_kill_parallel_stop_file_only_parent():
    """[選擇點變異平行 S35] 只對主程序送一個 SIGTERM(兩份都在合併基準那次 Gradle 呼叫裡睡 60 秒)→ 每份沒收到任何訊號、由監看執行緒看到 RUN 不在(判準:主程序 30 秒內結束,遠早於合併呼叫的 60 秒)、走 _on_first
    當場收掉合併呼叫(合併的停止原因記「中斷」)、停在配方之間、run interrupted 真,主程序等各份結束 rc 2(遠早於 60 秒);只對主程序送兩個 SIGTERM(間隔 3 秒)→ 主程序強制離開、
    印 git worktree list 那句,每份不強制結束、跑完手上那條配方後停(各記 interrupted 的 run)。判準來源:計劃預期值表 S35 列(〈範圍〉5 表格;設計審 r4 B1、C1)。
    翻紅釘:監看執行緒只設旗標不叫 _on_first → 合併呼叫睡滿 60 秒而紅;主程序轉送 → 子程序印中斷提示而紅。"""
    import signal as _sig
    import time as _time
    if _os_mod.name == "nt":
        raise _SrcOnly("非 POSIX,這段沒驗到")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckp-"))
    try:
        mark, log = tmp / "mark", tmp / "run.log"
        cfg = {"test_profile": "kotlin-junit", "test": {"run_cmd": _CKM_CMD}, "choice_kill": {"parallel": 2}}
        root, fake = _ckm_repo(4, {"__mark__": {"names": ",".join(_CKM_TESTS), "state": "base", "sleep": 60}}, config=cfg)
        _CKP_CLEAN.extend([tmp, root, fake])
        p = subprocess.Popen([sys.executable, GRAPHCTL, "--vault", str(Path(root) / _KSP_V), "choice-kill", "--diff", "main..HEAD"], cwd=root,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=_ck_env(fake, log, floor="60", CK_MARK=str(mark), PYTHON_CPU_COUNT="10"),
                             stdin=subprocess.DEVNULL, start_new_session=True, preexec_fn=_ppc_sigint_default)
        _ckp_wait(lambda: mark.exists() or p.poll() is not None, 120)
        _time.sleep(1.0)   # 兩份都進了合併基準
        t1 = _time.time()
        p.send_signal(_sig.SIGTERM)
        out, err = p.communicate(timeout=150)
        secs = _time.time() - t1
        runs = _ck_gov(root, kind="run")
        o1, o2 = _ckp_shard_out(out, 1), _ckp_shard_out(out, 2)
        check("S35 只對主程序 SIGTERM → 各份沒收到訊號(沒有中斷提示)、由監看停下(各印一次監看那行)", _ckp_hint(o1) == 0 and _ckp_hint(o2) == 0
              and _ckp_watch_line(o1) == 1 and _ckp_watch_line(o2) == 1, out[-1200:])
        # wall-ok 逾時 正常3 壞了60:監看只設旗標、不當場收的話會等合併呼叫睡滿 60 秒
        check("S35 合併呼叫當場收(遠早於 60 秒)、各份 run interrupted、合併停止原因「中斷」、rc 2", secs < 30 and p.returncode == 2 and len(runs) == 2
              and all(x.get("interrupted") is True and x.get("merge_off") == {"kotlin-junit": "中斷"} for x in runs), f"{secs:.1f}s rc={p.returncode} {runs}")
        # 兩個 SIGTERM 間隔 3 秒:主程序強制離開,各份跑完手上那條才停
        log2 = tmp / "b.log"
        root, fake = _ckp_repo(6, {"alphaCase": {"kill": [1, 2, 3, 4, 5, 6], "slow": 5}})
        _CKP_CLEAN.extend([root, fake])
        p = _ckp_popen(root, fake, log=log2, floor="30")
        _ckp_wait(lambda: _ckp_both_started(log2) or p.poll() is not None, 120)
        p.send_signal(_sig.SIGTERM)
        _time.sleep(3)
        p.send_signal(_sig.SIGTERM)
        out, err = p.communicate(timeout=60)
        _ckp_wait(lambda: len(_ck_gov(root, kind="run")) >= 2, 60)
        runs = _ck_gov(root, kind="run")
        check("S35 兩個 SIGTERM → 主程序強制離開、印 git worktree list 那句", "git worktree list" in err and p.returncode == 2, f"rc={p.returncode}\n{err[-300:]}")
        check("S35 各份不強制結束、跑完手上那條後停(各一筆 interrupted 的 run)", len(runs) == 2 and all(x.get("interrupted") is True for x in runs), repr(runs))
        _ckp_wait(lambda: not _ckp_alive(_ckp_pids(log2)), 30)
    finally:
        _ckp_flush_clean()


def t_choice_kill_parallel_stop_file_idempotent():
    """[選擇點變異平行 S36] 某份先直接收到一個 SIGINT、之後 RUN 也被刪 → 監看執行緒不再叫 _on_first、只當第一次中斷(len(st.got) 是 1、不設看過停止);對照:沒收過訊號時
    RUN 不見 → 設看過停止、叫一次回呼,之後才 attach 的回呼也立刻叫;getppid 變了同樣觸發;主程序刪 RUN 兩次都成功、不丟例外;建 RUN 失敗(暫存資料夾唯讀)→ 印一行原因、
    照單份跑(_choice_shard_parent 回 None)。判準來源:計劃預期值表 S36 列(〈用詞〉監看執行緒、看過停止;設計審 r4 B2)。
    翻紅釘:監看不看 st.got → 叫了回呼而紅;刪檔不吞「不在」→ 第二次丟例外而紅;建 RUN 失敗照開 → 回 rc 而紅。"""
    import signal as _sig
    import types
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckp-"))
    try:
        run = tmp / "RUN"
        st = types.SimpleNamespace(got=[_sig.SIGINT])
        w = m._ChoiceShardWatch(st, str(run), 100, getppid=lambda: 100)
        calls = []
        w.attach(lambda: calls.append(1))
        done = w.tick()
        check("S36 先收到 SIGINT、RUN 不在 → 監看不叫 _on_first、不設看過停止、len(st.got) 1", done and calls == [] and w.seen is False and len(st.got) == 1,
              f"{done} {calls} {w.seen}")
        st2 = types.SimpleNamespace(got=[])
        run.write_text("", encoding="utf-8")
        w2 = m._ChoiceShardWatch(st2, str(run), 100, getppid=lambda: 100)
        check("S36 RUN 在、父程序沒變 → 不觸發", w2.tick() is False and w2.seen is False)
        run.unlink()
        calls2 = []
        check("S36 RUN 不見 → 設看過停止(回呼還沒交)", w2.tick() is True and w2.seen is True)
        w2.attach(lambda: calls2.append(1))
        check("S36 之後才 attach 的回呼立刻叫一次;之後再 tick 不再叫", calls2 == [1] and w2.tick() is True and calls2 == [1], repr(calls2))
        pp = [100]
        run.write_text("", encoding="utf-8")
        w3 = m._ChoiceShardWatch(types.SimpleNamespace(got=[]), str(run), 100, getppid=lambda: pp[0])
        c3 = []
        w3.attach(lambda: c3.append(1))
        check("S36 RUN 在、getppid 等於主程序編號 → 不觸發", w3.tick() is False and not c3)
        pp[0] = 1
        check("S36 getppid 變了 → 觸發、叫回呼一次", w3.tick() is True and w3.seen and c3 == [1], repr(c3))
        # 主程序在監看建起來之前就死了(代碼審 r2 A1、R1):建的當下 getppid 已是 1,比的是環境交進來的主程序編號,不是建的當下的 getppid
        w4 = m._ChoiceShardWatch(types.SimpleNamespace(got=[]), str(run), 100, getppid=lambda: 1)
        check("S36 建的當下主程序就已不在(getppid 1、主程序編號 100)→ 第一次看就觸發", w4.tick() is True and w4.seen is True)
        # 逐條件補(代碼審 r2 整族掃):st.got 已有訊號而 RUN 還在 → 這條執行緒該結束(訊號直接送到這份,照單份規則);
        # 第一次看時 st.got 還空、進鎖之前訊號才到(兩次讀 st.got 之間)→ 不設看過停止、不叫回呼
        run.write_text("", encoding="utf-8")
        w5 = m._ChoiceShardWatch(types.SimpleNamespace(got=[_sig.SIGINT]), str(run), 100, getppid=lambda: 100)
        check("S36 st.got 已有訊號、RUN 還在 → 這條執行緒結束、不設看過停止", w5.tick() is True and w5.seen is False)

        class LateGot:
            def __init__(self):
                self.n = 0

            @property
            def got(self):
                self.n += 1
                return [] if self.n == 1 else [_sig.SIGINT]
        run.unlink()
        w6 = m._ChoiceShardWatch(LateGot(), str(run), 100, getppid=lambda: 100)
        c6 = []
        w6.attach(lambda: c6.append(1))
        check("S36 看到 RUN 不見之後、進鎖之前訊號才到 → 不設看過停止、不叫回呼", w6.tick() is True and w6.seen is False and not c6, f"{w6.seen} {c6}")
        w7 = m._ChoiceShardWatch(types.SimpleNamespace(got=[]), str(run), 100, getppid=lambda: 100)
        c7 = []
        w7.attach(lambda: c7.append(1))
        w7.close()
        check("S36 close() 之後 RUN 不見 → 這條執行緒結束、不設看過停止、不叫回呼(子程序已走完,主程序收尾刪 RUN 不該再觸發)", w7.tick() is True
              and w7.seen is False and not c7, f"{w7.seen} {c7}")
        run.write_text("", encoding="utf-8")
        check("S36 主程序刪 RUN 兩次都成功、不丟例外", m._choice_shard_drop_run(str(run)) is True and m._choice_shard_drop_run(str(run)) is True and not run.exists())
        import tempfile as _tf
        real = _tf.mkdtemp

        def ro(*a, **kw):
            d = real(*a, **kw)
            if str(kw.get("prefix", "")).startswith("lumos-ckshard-"):
                _os_mod.chmod(d, 0o500)
            return d
        _tf.mkdtemp = ro
        try:
            rc, out, _err, rows, rr = _ckp_parent(m, {"1": {"result": _ckp_res()}, "2": {"result": _ckp_res()}})
        finally:
            _tf.mkdtemp = real
        _ck_cleanup(rr)
        check("S36 建 RUN 失敗(暫存資料夾唯讀)→ 印一行原因、回 None(呼叫端照單份跑)、沒開子程序", rc is None and "建不起停止標記" in out and not rows,
              f"rc={rc} {rows}\n{out[-300:]}")
    finally:
        _ck_cleanup(tmp)


def t_choice_kill_parallel_unrun_count():
    """[選擇點變異平行 S37] 某份異常結束、主程序沒收過中斷訊號 → 那份的「沒跑」數 = 分到的 5 行 − 這批新增的判定事件(同一行兩筆只算一次、run 與 invalid 不算)2 = 3;
    主程序開跑時記的偏移大於結束時帳的長度(帳被截短)→ 那份退回分到的全部(5)當沒跑、印原因。判準來源:計劃預期值表 S37 列(〈範圍〉6)。
    翻紅釘:同一行兩筆算兩次 → 2 而紅;invalid 也算 → 1 而紅;不檢查偏移 → 截短那案讀到空、照 5 − 0 碰巧對,所以另驗印原因。"""
    m = _load_lumos_inproc()

    def ev(kind, fp, **kw):
        return dict({"ts": "2026-12-03T10:00:00", "commit": "c", "gate": "choice-kill", "kind": kind, "hard": False, "nodes": [], "note": "x",
                     "file": _CHOICE_MAIN, "fp": fp, "token": _os_mod.urandom(4).hex()}, **kw)
    # 10 行兩份:第 2 份分到 2、4、6、8、10(fp2、fp4、…)
    # 別的閘(guard-kill)也有 kind 叫 choice-kill、fp 命中第 2 份的行 → 不算(代碼審 r3 U3:拿掉 gate 篩選會算成 3 筆而沒跑 2)
    evs = [ev("choice-kill", "fp2", verdict="killed"), ev("choice-kill", "fp2", verdict="killed"), ev("choice-kill", "fp4", verdict="survived"),
           ev("invalid", "fp6"), ev("run", "fp8"), ev("choice-kill", "fp1", verdict="killed"), ev("choice-kill", "fp8", verdict="killed", gate="guard-kill")]
    # 開跑前的帳裡有一筆命中第 2 份分到的行(fp10)的舊 choice-kill 判定 → 不算這批的(代碼審 r3 U2:從帳頭讀起會算成 3 筆而沒跑 2)
    import json as _j
    pre = '{"gate": "x", "kind": "y"}\n' * 3 + _j.dumps(ev("choice-kill", "fp10", verdict="killed"), ensure_ascii=False) + "\n"
    rc, out, _err, _rows, rr = _ckp_parent(m, {"1": {"result": _ckp_res(killed=5)}, "2": {"ledger": evs, "rc": 1}}, nlines=10, pre_ledger=pre)
    _ck_cleanup(rr)
    check("S37 異常那份沒跑 = 5 − 2 = 3(同一行兩筆只算一次、run 與 invalid 不算、別份的不算)", "第 2 份異常結束" in out and "沒跑 3、" in out and rc == 2,
          out[-500:])
    rc, out, _err, _rows, rr = _ckp_parent(m, {"1": {"result": _ckp_res(killed=5)}, "2": {"truncate": True, "rc": 1}}, nlines=10, pre_ledger=pre)
    _ck_cleanup(rr)
    check("S37 帳被截短(偏移大於帳長)→ 那份 5 個全當沒跑、印原因", "沒跑 5、" in out and "治理帳比開跑時短" in out, out[-500:])
    # 偏移剛好等於帳長(這批一筆都沒寫)→ 不是截短:5 個全當沒跑、不印截短的原因(代碼審 r3 整類規則:比較的兩側都要有案例)
    rc, out, _err, _rows, rr = _ckp_parent(m, {"1": {"result": _ckp_res(killed=5)}, "2": {"rc": 1}}, nlines=10, pre_ledger=pre)
    _ck_cleanup(rr)
    check("S37 這批沒寫任何帳(偏移剛好等於帳長)→ 5 個全當沒跑、不印截短的原因", "第 2 份異常結束" in out and "沒跑 5、" in out
          and "治理帳比開跑時短" not in out, out[-500:])


def t_choice_kill_parallel_stop_during_prep():
    """[選擇點變異平行 S38] 子程序還在準備階段(覆蓋基準那次 Gradle 呼叫在跑、睡 60 秒)時 RUN 被刪 → 那支帶合併標記的程序當場被收掉(判準:整份 25 秒內結束,遠早於它自己的 60 秒)、
    一條配方都不跑、記一筆 interrupted 為真的 run。判準來源:計劃預期值表 S38 列(設計審 r4 C2、R1)。翻紅釘:停止只在配方之間看 → 睡滿 60 秒而紅。"""
    import time as _time
    if _os_mod.name == "nt":
        raise _SrcOnly("非 POSIX,這段沒驗到")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckp-"))
    roots = [tmp]
    try:
        log, mark = tmp / "a.log", tmp / "mark"
        root, fake = _ckc_repo(1, {"__cov__": {"mark": "bravoCase"}})
        roots += [root, fake]
        env = _ck_env(fake, log, floor="60", CK_MARK=str(mark), **_ckp_child_env(tmp / "o"))
        p = subprocess.Popen([sys.executable, GRAPHCTL, "--vault", str(Path(root) / _KSP_V), "choice-kill", "--diff", "main..HEAD"], cwd=root,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env, stdin=subprocess.DEVNULL, preexec_fn=_ppc_sigint_default)
        _ckp_wait(lambda: mark.exists() or p.poll() is not None, 120)
        t1 = _time.time()
        (tmp / "o" / "RUN").unlink()
        _out, err = p.communicate(timeout=120)
        secs = _time.time() - t1
        runs = _ck_gov(root, kind="run")
        # wall-ok 逾時 正常3 壞了60:停止只在配方之間看的話會睡滿 60 秒
        check("S38 準備階段刪 RUN → 帶合併標記的程序當場收(遠早於 60 秒)", secs < 25, f"{secs:.1f}s\n{err[-300:]}")
        check("S38 一條配方都不跑、interrupted 為真的 run", not _ck_gov(root, kind="choice-kill") and len(runs) == 1 and runs[0].get("interrupted") is True
              and p.returncode == 2, f"rc={p.returncode} {runs}")
    finally:
        _ck_cleanup(*roots)


def t_choice_kill_parallel_parent_killed():
    """[選擇點變異平行 S39] 主程序跑到一半被 SIGKILL → 每份在 2 秒內由監看執行緒看到 getppid 變了、停在配方之間(之後不再開始新的壞法)、帳上各一筆 interrupted 為真的 run、
    結束後沒有留下工作樹。判準來源:計劃預期值表 S39 列(設計審 r4 C3、W2、R3;GitHub Actions 取消文件)。翻紅釘:監看不看 getppid → 各份照跑完全部而紅。"""
    import signal as _sig
    import time as _time
    if _os_mod.name == "nt":
        raise _SrcOnly("非 POSIX,這段沒驗到")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckp-"))
    try:
        log = tmp / "run.log"
        root, fake = _ckp_repo(8, {"alphaCase": {"kill": list(range(1, 9)), "slow": 2}})
        _CKP_CLEAN.extend([tmp, root, fake])
        p = _ckp_popen(root, fake, log=log)
        _ckp_wait(lambda: _ckp_both_started(log) or p.poll() is not None, 120)
        t1 = _time.time()
        p.send_signal(_sig.SIGKILL)
        p.communicate(timeout=30)
        _ckp_wait(lambda: len(_ck_gov(root, kind="run")) >= 2, 60)
        runs = _ck_gov(root, kind="run")
        late = [i for i, _w, t, *_r in _ckp_muts(log) if t > t1 + 1.0 + 2.5]
        check("S39 每份由 getppid 停下、各一筆 interrupted 的 run", len(runs) == 2 and all(x.get("interrupted") is True for x in runs), repr(runs))
        check("S39 2 秒內看到:SIGKILL 1 秒加正在跑的那條(2 秒)之後不再開始新的壞法", not late and len(_ckp_muts(log)) < 8, f"late={late} {len(_ckp_muts(log))}")
        _ckp_wait(lambda: not _ckp_wts(root), 30)
        check("S39 結束後沒有留下工作樹", not _ckp_wts(root), repr(_ckp_wts(root)))
        # 主程序在子程序建好監看之前就被 SIGKILL(代碼審 r2 A1、R1):RUN 還在、子程序一啟動 getppid 就已不是主程序。直接開一份子程序模式、
        # 環境帶的主程序編號是一個不在的 pid → 一條配方都不跑、記一筆 interrupted 的 run、rc 2(比的是環境交進來的編號,不是啟動當下的 getppid)
        root2, fake2 = _ckp_repo(2, {"alphaCase": {"kill": [1, 2]}}, par=None)
        _CKP_CLEAN.extend([root2, fake2])
        r = _ck_run(root2, fake2, runlog=tmp / "dead.log", **_ckp_child_env(tmp / "dead", parent=999999999))
        runs = _ck_gov(root2, kind="run")
        check("S39 主程序在監看建好前就死 → 一條配方都不跑、一筆 interrupted 的 run、rc 2", not _ckp_muts(tmp / "dead.log") and len(runs) == 1
              and runs[0].get("interrupted") is True and r.returncode == 2, f"rc={r.returncode} {runs} 跑了 {len(_ckp_muts(tmp / 'dead.log'))}\n{r.stderr[-300:]}")
        sl, seen = _ckp_watch_sleeps(_load_lumos_inproc())
        check("S39 監看每次最多睡 1 秒(真跑的時間門檻放寬給機器忙,間隔改大要在這裡紅;代碼審 r2 U3)", seen and sl and max(sl) <= 1.0, f"{sl} {seen}")
    finally:
        _ckp_flush_clean()


def t_choice_kill_parallel_run_marker_gone():
    """[選擇點變異平行 S40] 平行跑到一半有人刪掉 RUN(另案刪掉整個 lumos-ckshard- 暫存資料夾)、主程序沒收到任何訊號 → 每份在 2 秒內停在配方之間、記 interrupted 為真的 run,
    主程序照常等各份結束、rc 2。判準來源:計劃預期值表 S40 列(〈用詞〉RUN 標記)。翻紅釘:監看只看 getppid → 各份跑完全部、rc 0 而紅。"""
    import shutil
    import time as _time
    if _os_mod.name == "nt":
        raise _SrcOnly("非 POSIX,這段沒驗到")
    try:
        for whole in (False, True):
            before = _ckp_shard_dirs()
            box = {}

            def do(p, log, tmp, whole=whole):
                d = Path(_os_mod.path.realpath(tempfile.gettempdir())) / sorted(_ckp_shard_dirs() - before)[0]
                box["t"] = _time.time()
                if whole:
                    shutil.rmtree(d)
                else:
                    (d / "RUN").unlink()
            rc, out, err, root, log, secs, _pid = _ckp_sig_case({"alphaCase": {"kill": list(range(1, 9)), "slow": 2}}, do, n=8)
            runs = _ck_gov(root, kind="run")
            late = [i for i, _w, t, *_r in _ckp_muts(log) if t > box.get("t", 0) + 1.0 + 2.5]
            name = "整個暫存資料夾" if whole else "RUN"
            check(f"S40 刪 {name} → 每份停在配方之間(之後不再開始新的壞法)、各一筆 interrupted 的 run、rc 2", len(runs) == 2 and all(x.get("interrupted") is True for x in runs)
                  and not late and rc == 2 and "收到中斷" not in out, f"rc={rc} late={late} {runs}\n{out[-600:]}")
        sl, seen = _ckp_watch_sleeps(_load_lumos_inproc())
        check("S40 監看每次最多睡 1 秒、RUN 不見那次就停(真跑的時間門檻放寬給機器忙,間隔改大要在這裡紅;代碼審 r2 U3)", seen and sl and max(sl) <= 1.0, f"{sl} {seen}")
    finally:
        _ckp_flush_clean()


def t_choice_kill_parallel_default_off():
    """[選擇點變異平行 S13] 設定沒有 choice_kill 區塊、或 parallel 1 另帶不合法的 share_cpus → 輸出(不多一行)、run 那筆欄位(沒有 shard、batch)、子程序數(一棵工作樹)
    跟改動前相同;parallel 是 "4" → 只多那一句提醒;設定 4 而 CPU 只夠 1 份 → 只多「CPU 只夠 1 份」那一行;前置檢查期間(掃描中)收到的第一個 SIGINT 照現行當場中斷
    (設定 4 與沒有區塊兩案一樣:沒有 run、rc 相同、不等掃描跑完)。判準來源:計劃預期值表 S13 列(使用者 2026-11-23 裁「預設不改現行為」;設計審 r4 G1、B3、K4)。
    翻紅釘:parallel 1 也讀 share_cpus → 多一句提醒而紅;份數 1 也提早裝處理器 → SIGINT 那案記了 run 而紅。"""
    import re as _re
    import signal as _sig
    import time as _time
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckp-"))
    roots = [tmp]
    try:
        def norm(s, root):
            s = s.replace(str(root), "<root>").replace(_os_mod.path.realpath(str(root)), "<root>")
            return _re.sub(r"耗時 \d+ 秒", "耗時 N 秒", s)

        def go(name, cfg):
            root, fake = _ck_repo(3, {"alphaCase": {"kill": [1]}}, config=cfg, extra={"tests/run.py": _CKP_RUNNER})
            roots.extend([root, fake])
            r = _ck_run(root, fake, runlog=tmp / f"{name}.log")
            return norm(r.stdout, root), norm(r.stderr, root), _ck_gov(root, kind="run"), {w for _i, w, *_r in _ckp_muts(tmp / f"{name}.log")}, r.returncode
        a = go("a", _CK_CFG)
        b = go("b", _ckp_cfg(1, share="x"))
        c = go("c", _ckp_cfg("4"))
        d = go("d", _ckp_cfg(4, share=64))
        for name, x in (("parallel 1 + share_cpus \"x\"", b), ("parallel \"4\"", c), ("設定 4、CPU 只夠 1 份", d)):
            check(f"S13 {name}:run 那筆沒有 shard/batch、一棵工作樹、rc 相同", len(x[2]) == 1 and not ({"shard", "batch"} & set(x[2][0])) and len(x[3]) == 1
                  and x[4] == a[4], f"{x[2]} {x[3]}")
        check("S13 parallel 1 + share_cpus \"x\":輸出跟沒有區塊逐行相同", b[0] == a[0] and b[1] == a[1], f"{b[0][-300:]}\n---\n{a[0][-300:]}")
        extra_c = [ln for ln in c[1].splitlines() if ln not in a[1].splitlines()]
        check("S13 parallel \"4\":標準輸出相同、標準錯誤只多那一句提醒", c[0] == a[0] and len(extra_c) == 1 and "choice_kill.parallel" in extra_c[0], repr(extra_c))
        extra_d = [ln for ln in d[0].splitlines() if ln not in a[0].splitlines()]
        check("S13 設定 4、CPU 只夠 1 份:只多「CPU 只夠 1 份」那一行", d[1] == a[1] and len(extra_d) == 1 and "CPU 只夠 1 份" in extra_d[0]
              and len(d[0].splitlines()) == len(a[0].splitlines()) + 1, repr(extra_d))
        # 前置檢查期間(掃描中)收到第一個 SIGINT:照現行當場中斷
        got = []
        for cfg in (_CK_CFG, _ckp_cfg(4, share=64)):
            root, fake = _ck_repo(3, {"alphaCase": {"kill": [1]}}, config=cfg)
            mark = tmp / f"m{len(got)}"
            sg = _ckp_slow_sg(fake, mark, 60)
            roots.extend([root, fake, sg])
            env = _ck_env(fake)
            env.update(_ckp_run_path(fake, sg))
            p = subprocess.Popen([sys.executable, GRAPHCTL, "--vault", str(Path(root) / _KSP_V), "choice-kill", "--diff", "main..HEAD"], cwd=root,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env, stdin=subprocess.DEVNULL, preexec_fn=_ppc_sigint_default)
            _ckp_wait(lambda: mark.exists() or p.poll() is not None, 60)
            t1 = _time.time()
            p.send_signal(_sig.SIGINT)
            p.communicate(timeout=120)
            got.append((p.returncode, _time.time() - t1, len(_ck_gov(root, kind="run"))))
        check("S13 掃描中 SIGINT:設定 4 與沒有區塊一樣當場中斷(沒有 run、rc 相同、不等 60 秒的掃描)", got[0][0] == got[1][0] and got[0][2] == got[1][2] == 0
              # wall-ok 逾時 正常2 壞了60:沒當場中斷會等假掃描睡完 60 秒
              and got[0][1] < 20 and got[1][1] < 20, repr(got))
    finally:
        _ck_cleanup(*roots)
