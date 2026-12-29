# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_test_slots:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
"""本機測試共用名額([[Projects/本機測試共用名額_計劃]])。推送檢查與整套那一隊的舊行為在 t_push_queue_*。
真的開好幾個程序去搶,家目錄用拋棄式的,碰不到這台電腦真的名額。"""


def _slot_go(home, lane, what="甲", want=1, tick=0.05, stuck=60, **kw):
    """另開一支程序領名額:領到印「got 張數」、沒領到印「none 原因」,讀到一行輸入才還。tick:隔幾秒試一次;stuck:前面的人幾秒沒動就不等他。"""
    import subprocess as _sp
    code = ("import importlib.util, sys\n"
            f"s = importlib.util.spec_from_file_location('push_queue', {str(Path(GRAPHCTL).resolve().parent / 'push_queue.py')!r})\n"
            f"m = importlib.util.module_from_spec(s); s.loader.exec_module(m); m.TICK = {tick}; m.TICKET_STUCK = {stuck}\n"
            f"g = m.queue({what!r}, {lane!r}, {want}, load=lambda: 0)\n"
            "print(f'got {len(g.fds)}' if g.fds else f'none {g.missed}', flush=True)\n"
            "sys.stdin.readline(); g.close(); print('bye', flush=True)\n")
    return _sp.Popen([sys.executable, "-c", code], stdin=_sp.PIPE, stdout=_sp.PIPE, stderr=_sp.PIPE, text=True, env=_pq_env(home, **kw))


def _slot_got(p, secs=30):
    """它領到(或沒領到)時印的那一行;超過 secs 秒還沒印回空字串——壞掉時在斷言上紅,不是整支卡到逾時。"""
    import select as _sel
    return p.stdout.readline().strip() if _sel.select([p.stdout], [], [], secs)[0] else ""


def _slot_says(p, secs=30):
    """它在等的時候印的第一行;沒在等(什麼都沒印)回空字串。"""
    import select as _sel
    return p.stderr.readline() if _sel.select([p.stderr], [], [], secs)[0] else ""


def _slot_done(p):
    p.stdin.write("\n")
    p.stdin.flush()
    return _slot_got(p)


def _slot_fill(home, lane, ps):
    """把那一隊的名額全部佔滿,回佔的人。"""
    got = [_slot_go(home, lane, f"佔{i}") for i in range(len(_load_push_queue().SLOT_FILES[lane]))]
    ps.extend(got)
    check(f"★前置★ {lane} 的名額全部佔滿", [_slot_got(p) for p in got] == ["got 1"] * len(got), "")
    return got


def _slot_idle(p, secs=1.0):
    """這段時間內它一直沒領到。"""
    import select as _sel
    return p.poll() is None and not _sel.select([p.stdout], [], [], secs)[0]


def t_slots_cap_and_order():
    """[S1] 超過名額就等、照先來後到一個一個放行。翻紅釘:不看排隊票 → 先後那條紅;名額檔不上鎖 → 等待那條紅。"""
    print("t_slots_cap_and_order")
    _pq_need()
    home, ps = _pq_home("slot-cap"), []
    try:
        held = _slot_fill(home, "long", ps)
        w = []
        for i in range(3):
            w.append(_slot_go(home, "long", f"排{i}", tick=(2.0, 0.5, 0.05)[i]))   # 先來的查得慢:不看排隊票的話,後來的一定先搶到
            ps.append(w[-1])
            check(f"★前置★ 第 {i + 1} 個真的在等", "在等" in _slot_says(w[-1]), "")
        check("S1 名額滿了就一直等", all(_slot_idle(p, 0.5) for p in w), "")
        for i in range(3):
            _slot_done(held[0] if i == 0 else w[i - 1])
            check(f"S1 還一張就換第 {i + 1} 個", _slot_got(w[i]) == "got 1", "")
            check("S1 後面的還在等", all(_slot_idle(p, 0.2) for p in w[i + 1:]), "")
        rows = [json.loads(x) for x in (home / ".cache/lumos/test-queue/events.jsonl").read_text(encoding="utf-8").splitlines()]
        check("S7 等過的有留紀錄", rows and all(r["lane"] == "long" and r["waited"] >= 1 and not r["missed"] for r in rows), rows)
    finally:
        _pq_stop(*ps)


def t_slots_says_position_and_holders():
    """[S2] 在排的人看得到排第幾、在等哪幾個程序、已等多久。"""
    print("t_slots_says_position_and_holders")
    _pq_need()
    home, ps = _pq_home("slot-says"), []
    try:
        held = _slot_fill(home, "long", ps)
        for i in (1, 2):
            ps.append(_slot_go(home, "long", f"排{i}"))
            line = _slot_says(ps[-1])
            check(f"S2 第 {i} 個來的:排第 {i}、每個佔著的程序編號、已等幾秒", f"你排第 {i})" in line and all(str(h.pid) in line for h in held) and "已等 0 秒" in line, line)
    finally:
        _pq_stop(*ps)


def _slot_run_behind(home_held, secs, cmd, meanwhile=lambda: None, **kw):
    """跑一條會排隊的指令:★看到它印「在等」才開始倒數★ secs 秒,時間到把佔著的人全放掉。回跑完的結果(錯誤輸出少了那一行)。
    從啟動就倒數的話,機器一忙、還沒排到隊名額就先放了,測試會假紅。meanwhile:排隊中(放人之前)要做的事,例如改檔。"""
    import subprocess as _sp
    import threading as _th
    p = _sp.Popen(cmd, stdout=_sp.PIPE, stderr=_sp.PIPE, text=True, **kw)
    seen = any("在等" in line for line in iter(p.stderr.readline, ""))
    if seen:
        meanwhile()
    timer = _th.Timer(secs if seen else 0, lambda: [_slot_done(h) for h in home_held])
    timer.start()
    out, err = p.communicate(timeout=150)
    timer.join()
    return seen, _sp.CompletedProcess(cmd, p.returncode, out, err)


def t_slots_paused_waiter_steps_aside():
    """[S3] 排在前面的人被暫停(不是結束):不擋後面的;他醒來之後照樣排得到。翻紅釘:只看鎖不看多久沒動 → 後面的等到逾時。"""
    print("t_slots_paused_waiter_steps_aside")
    import signal as _sg
    _pq_need()
    home, ps = _pq_home("slot-stop"), []
    try:
        held = _slot_fill(home, "long", ps)
        a, b = _slot_go(home, "long", "會被暫停"), None
        ps.append(a)
        _slot_says(a)
        b = _slot_go(home, "long", "後面的", stuck=2)
        ps.append(b)
        check("★前置★ 後面的排第 2", "你排第 2)" in _slot_says(b), "")
        a.send_signal(_sg.SIGSTOP)
        _slot_done(held[0])
        check("S3 前面的被暫停:名額空出來後面的拿得到", _slot_got(b) == "got 1", "")
        a.send_signal(_sg.SIGCONT)
        _slot_done(held[1])
        check("S3 醒來的照樣排得到", _slot_got(a) == "got 1", "")
    finally:
        _pq_stop(*ps)


def t_slots_kill_holder_and_waiter():
    """[S3] 握著的被硬砍 → 名額馬上還;排隊中的被硬砍 → 後面的不會等一個死人;被砍的那一件重敲 → 接回原位。"""
    print("t_slots_kill_holder_and_waiter")
    _pq_need()
    home, ps = _pq_home("slot-kill"), []
    try:
        held = _slot_fill(home, "long", ps)
        w = []
        for name in ("一", "二", "三"):
            w.append(_slot_go(home, "long", name))
            ps.append(w[-1])
            _slot_says(w[-1])
        w[0].kill()
        w[0].wait()
        again = _slot_go(home, "long", "一")
        ps.append(again)
        line = _slot_says(again)
        check("S3 排到一半被砍、重敲同一件事:接回第一個,不是排到最後", "你排第 1)" in line, line)
        again.kill()
        again.wait()
        held[1].kill()
        got = _slot_got(w[1])
        check("S3 握著的與排第一的都被硬砍,第二個接得到", got == "got 1", got)
        check("S3 只還了一張,第三個還在等", _slot_idle(w[2], 0.5), "")
    finally:
        _pq_stop(*ps)


def t_slots_many_at_once():
    """[S4] 同時想要好幾張的只等第一張、其餘有空才拿:兩個人都要全部也不會各握一半互等;有人在排時不多拿。"""
    print("t_slots_many_at_once")
    _pq_need()
    home, ps, n = _pq_home("slot-many"), [], len(_load_push_queue().SLOT_FILES["long"])
    try:
        a = _slot_go(home, "long", "要全部甲", want=n)
        ps.append(a)
        check("S4 沒人搶時一次拿滿", _slot_got(a) == f"got {n}", "")
        b, c = _slot_go(home, "long", "要全部乙", want=n), None
        ps.append(b)
        _slot_says(b)
        c = _slot_go(home, "long", "要全部丙", want=n)
        ps.append(c)
        _slot_says(c)
        _slot_done(a)
        got = sorted([_slot_got(b), _slot_got(c)])
        check("S4 有人在排時第一個只拿一張,兩個都進得去、加起來不超過名額", got[0] == "got 1" and sum(int(g.split()[1]) for g in got) <= n, got)
    finally:
        _pq_stop(*ps)


def t_slots_short_lane():
    """[S5] 長的全滿時短的有自己的名額;沒有長的在等時短的可以借長的;長的在等時不准借。"""
    print("t_slots_short_lane")
    _pq_need()
    q = _load_push_queue()
    n_long, n_short = len(q.SLOT_FILES["long"]), len(q.SLOT_FILES["short"])
    home, ps = _pq_home("slot-short"), []
    try:
        held = _slot_fill(home, "long", ps)
        _slot_fill(home, "short", ps)
        extra = _slot_go(home, "short", "多的短")
        ps.append(extra)
        check("S5 長短都滿:短的也等", _slot_idle(extra, 1.0), "")
        _slot_done(held[0])
        check("S5 長的空出來、沒有長的在等:短的借得到", _slot_got(extra) == "got 1", "")
        big = _slot_go(home, "long", "等著的長", tick=2.0)   # 長的查得慢:沒讓位的話,晚來的短一定先搶到
        ps.append(big)
        check("★前置★ 長的真的在等", "你排第 1)" in _slot_says(big), "")
        late = _slot_go(home, "short", "晚來的短")
        ps.append(late)
        _slot_says(late)
        _slot_done(extra)
        check("S5 長的在等:空出來的長名額給長的", _slot_got(big) == "got 1", "")
        check("S5 晚來的短沒有插隊", _slot_idle(late, 0.5), "")
        check("★前置★ 兩隊的名額數都不是零", n_long > 0 and n_short > 0, (n_long, n_short))
    finally:
        _pq_stop(*ps)


def t_slots_runner_lane():
    """[S6] 執行器照估計秒數分長短;沒登記的新測試用中位數;挑到 0 支、只列名單不排;表讀不懂當長的。"""
    print("t_slots_runner_lane")
    import argparse as _ap
    from unittest import mock as _mock
    _need_src("scripts/push_queue.py")
    q, me = _load_push_queue(), sys.modules[__name__]
    ns = lambda **kw: _ap.Namespace(**{"keyword": None, "suite": None, "shard": None, "list": False, **kw})

    def lane(table, **kw):
        with _mock.patch.object(me, "_load_durations_table", (lambda: (_ for _ in ()).throw(ValueError("壞"))) if table is None else lambda: (table, "x")):
            return _queue_lane(ns(**kw), q)
    name = "t_slots_runner_lane"
    check("S6 剛好 30 秒算短", lane({name: 30}, keyword=name) == q.SHORT, "")
    check("S6 超過 30 秒算長", lane({name: 30.1}, keyword=name) == q.LONG, "")
    check("S6 好幾支要加起來算", lane({k: 20 for k in globals() if k.startswith("t_slots_")}, keyword="t_slots_") == q.LONG, "")
    check("S6 沒登記的用中位數", (lane({"a": 1, "b": 2, "c": 99}, keyword=name), lane({"a": 1, "b": 50, "c": 99}, keyword=name)) == (q.SHORT, q.LONG), "")
    check("S6 表讀不懂、沒有表都當長的", lane(None, keyword=name) == q.LONG and lane({}, keyword=name) == q.LONG, "")
    check("S6 子集與分片當長的、整套排重的", (lane({}, suite="docs"), lane({}, shard="1/2"), lane({})) == (q.LONG, q.LONG, q.HEAVY), "")
    check("S6 挑到 0 支不排", lane({}, keyword="沒有這支") is None, "")
    check("S6 只對到輔助函式、沒對到測試:也是 0 支", lane({}, keyword="_slot_fds") is None and "_slot_fds" in globals(), "")
    with _mock.patch.dict(_os_mod.environ, _pq_env(_pq_home("slot-lane")), clear=True):   # 不帶「上層領過」,不然排隊程式一開頭就回,看不出入口有沒有擋
        check("S6 挑到 0 支:真的入口也回不用排", _full_suite_queue(ns(keyword="沒有這支")) is None, "")
    with _mock.patch.object(me, "_load_push_queue", lambda: 1 / 0):
        check("S7 排隊程式壞掉:測試照跑,結果上面要留得下原因", _full_suite_queue(ns(keyword=name)).missed == "排隊程式跑不起來", "")
    with _mock.patch.object(me, "_load_push_queue", lambda: (_ for _ in ()).throw(AssertionError("不該載入排隊程式"))):
        check("S6 只列名單不排", _full_suite_queue(ns(list=True, keyword=name)) is None, "")


def _slot_fds():
    """這個程序現在開著幾個檔案描述子:領名額的程式忘了關,這個數字回不去。
    先等前面的測試留下的背景執行緒收完(主程式領名額時另開一條列專案的檔,測試不等它就結束):它開著的管線會被算進起點,量到一半又自己關掉。"""
    import threading as _th
    for t in _th.enumerate():
        if t.daemon and t is not _th.current_thread():
            t.join(10)
    return len(_os_mod.listdir("/dev/fd"))


def t_slots_line_tickets():
    """[S3] 排隊票本身的規則(同一個程序內、時間用假的):誰在前面、死票與太舊的票、接回原位的期限、放不進去時不當掉也不漏檔案描述子。"""
    print("t_slots_line_tickets")
    import threading
    import time
    from types import SimpleNamespace as _NS
    from unittest import mock as _mock
    _pq_need()
    q, lu, home = _load_push_queue(), _load_lumos_inproc(), _pq_home("slot-line")
    d = home / ".cache/lumos" / q.LINE_DIR
    age = lambda secs: _mock.patch.object(q._Line, "_age", lambda self, name: secs)
    with _mock.patch.dict(_os_mod.environ, _pq_env(home), clear=True):
        late, was = threading.Event(), len(_os_mod.listdir("/dev/fd"))
        def still_listing():   # 前一支測試留下、還開著檔的背景執行緒
            with open(_os_mod.devnull, "rb"):
                late.set()
                time.sleep(0.3)
        threading.Thread(target=still_listing, daemon=True).start()
        late.wait(10)
        n0 = _slot_fds()
        check("前一支測試還沒收完的背景執行緒:等它收完才數", n0 <= was, (n0, was))
        a, b, s = q._Line(lu, "long", "甲"), q._Line(lu, "long", "乙"), q._Line(lu, "short", "丙")
        check("先來的在前面、別隊的不算", (a.ahead(), b.ahead(), s.ahead()) == (0, 1, 0), (a.ahead(), b.ahead(), s.ahead()))
        check("有沒有別人在等:看得到同隊與別隊的,不算自己", a.waiting("long") and a.waiting("short") and b.waiting("long") and not s.waiting("short"), "")
        with age(q.TICKET_STUCK):
            check("剛好到期限還算在等", b.ahead() == 1, "")
        with age(q.TICKET_STUCK + 1):
            check("超過期限沒動的不等他", b.ahead() == 0, "")
        twin = q._Line(lu, "long", "乙")
        check("同一件事同時敲兩次:各拿一張,不搶人家還活著的票", twin.name != b.name and twin.ahead() == 2, (twin.name, b.name))
        twin.close()
        _os_mod.utime(d / a.name, (1, 1))
        a.ahead()
        check("看前面有幾個時順便更新自己的票", (d / a.name).stat().st_mtime > 1, "")
        a.close()
        a.close()
        check("走了票就不見、後面的往前;再關一次、關了再問都沒事", not (d / a.name).exists() and b.ahead() == 0 and not b.waiting("long") and a.ahead() == 0, "")
        for x in (b, s):
            x.close()
        check("票都收掉、沒有漏檔案描述子", list(d.iterdir()) == [] and _slot_fds() == n0, (list(d.iterdir()), _slot_fds(), n0))

        def dead(what="丁"):   # 排到一半被硬砍:鎖放掉了、票還在
            x = q._Line(lu, "long", what)
            _os_mod.close(x.fd)
            return x.name
        old = dead()
        locked = _NS(_mkdir_trusted_under_home=lambda *a: True, _regular_own_fd=lambda p, *a: None if p.name == old else lu._regular_own_fd(p, *a))
        with age(q.TICKET_KEEP):
            for why, use, what in (("別件事不能接走這張死票", lu, "辛"), ("自己的死票開不了就重新排,不當掉", locked, "丁")):
                x = q._Line(use, "long", what)
                check(why, x.fd is not None and x.name != old and (d / old).exists(), (x.name, old))
                x.close()
            back = q._Line(lu, "long", "丁")
            check("剛好到保留期限:接回原位", back.name == old, (back.name, old))
        other = q._Line(lu, "long", "戊")
        _os_mod.close(back.fd)
        with age(q.TICKET_KEEP):
            check("死票不算在前面,期限內不刪", other.ahead() == 0 and (d / old).exists(), "")
        with age(q.TICKET_KEEP + 1):
            late = q._Line(lu, "long", "丁")
            check("超過保留期限:重新排", late.name != old and late.fd is not None, late.name)
            check("太舊的死票順手刪掉", late.ahead() == 0 and not (d / old).exists(), "")
        check("票不見了當成很舊,資料夾不見了當成沒人", late._age("沒有這張") > q.TICKET_KEEP, "")
        real, other.dir = other.dir, d / "沒有這個資料夾"
        check("資料夾讀不到:沒人在前面、沒人在等", other.ahead() == 0 and not other.waiting("long"), "")
        other.dir = real
        for x in (other, late):
            x.close()
        no_dir = _NS(_mkdir_trusted_under_home=lambda *a: False, _regular_own_fd=lu._regular_own_fd)
        no_fd = _NS(_mkdir_trusted_under_home=lambda *a: True, _regular_own_fd=lambda *a: None)
        for why, fake in (("資料夾不能信任", no_dir), ("票開不了", no_fd)):
            x = q._Line(fake, "long", "己")
            check(f"{why}:沒有票也照走,不建檔", (x.fd, x.ahead()) == (None, 0) and list(d.iterdir()) == [], list(d.iterdir()))
            x.close()
        with _mock.patch.object(q.os, "rename", side_effect=OSError("滿了")):
            check("票改不了名:沒有票也照走", q._Line(lu, "long", "庚").fd is None, "")
        check("這些情況都沒有漏檔案描述子", _slot_fds() == n0, (_slot_fds(), n0))


def t_slots_grant_rules():
    """[S7] 領名額那一步的規則(同一個程序內):張數、記下是誰、什麼時候記一行、開不了鎖與鎖壞掉時照常跑、用完一個檔案描述子都不留。"""
    print("t_slots_grant_rules")
    import contextlib as _ctx
    import io as _io
    from types import SimpleNamespace as _NS
    from unittest import mock as _mock
    _pq_need()
    q, lu, home = _load_push_queue(), _load_lumos_inproc(), _pq_home("slot-grant")
    n = len(q.SLOT_FILES["long"])

    def go(lane="long", want=1, wait="0", **kw):
        err = _io.StringIO()
        with _mock.patch.dict(_os_mod.environ, _pq_env(home, LUMOS_PUSH_QUEUE_WAIT=wait), clear=True), _ctx.redirect_stderr(err):
            g = q.queue("試", lane, want, **{"load_lumos": lambda: lu, "load": lambda: (_ for _ in ()).throw(AssertionError("不該看負載")), **kw})
        return g, err.getvalue()
    n0 = _slot_fds()
    g, err = go()
    check("領一張就只拿一張、只多開一個檔、不印字、挑測試的不等負載", (len(g.fds), g.missed, _slot_fds() - n0, err) == (1, "", 1, ""), (g.fds, _slot_fds() - n0, err))
    rest, _e = go(want=99)
    check("想要很多張:拿到剩下的全部", len(rest.fds) == n - 1, rest.fds)
    full, err = go()
    check("滿了等到上限:沒領到、寫原因、印在等誰", full.fds == [] and "等到上限" in full.missed and str(_os_mod.getpid()) in err and "你排第 1)" in err, (full.missed, err))
    gone, _e = go(alive=lambda: False)
    check("叫它排的人不在了:原因不同", gone.missed == "叫它排隊的程序不在了", gone.missed)
    for x in (g, rest):
        x.close()
    check("還了之後一個檔案描述子都不留", _slot_fds() == n0, (_slot_fds(), n0))
    heavy, _e = go("heavy", load=lambda: 0)
    again, err = go("heavy")
    check("整套那一隊沒領到就不再等負載", again.fds == [] and "等到上限" in again.missed, err)
    heavy.close()
    calls = []

    def nth(k):   # 第 k 個鎖檔開不了
        def opener(*a):
            calls.append(a)
            return None if len(calls) == k else lu._regular_own_fd(*a)
        return _NS(**{**vars(lu), "_regular_own_fd": opener})
    bad, err = go(load_lumos=lambda: nth(2))
    check("第二個鎖檔開不了:照常跑、講原因、開過的都關掉", bad.fds == [] and "鎖檔開不了" in bad.missed and "照常跑" in err and _slot_fds() == n0, (bad.missed, err, _slot_fds() - n0))
    with _mock.patch.object(q, "_flock_fn", lambda: lambda fd: (_ for _ in ()).throw(OSError(45, "不支援"))), _mock.patch.object(q, "_Line", lambda *a: _NS(ahead=lambda: 0, waiting=lambda lane: False, close=lambda: None)):
        bad, err = go()
    check("上鎖丟錯:照常跑、講原因、都關掉", bad.fds == [] and "鎖用不了" in bad.missed and "照常跑" in err and _slot_fds() == n0, (bad.missed, err, _slot_fds() - n0))
    with _mock.patch.object(q, "_flock_fn", lambda: None):
        check("沒有檔案鎖的平台:照常跑、留原因", go()[0].missed == "這個平台沒有檔案鎖", "")
    check("主程式載不進來:照常跑、留原因", go(load_lumos=lambda: 1 / 0)[0].missed == "主程式載不進來", "")
    check("在雲端不領,而且用呼叫端給的主程式", go(load_lumos=lambda: _NS(_in_ci=lambda: True))[0] is None, "")
    key, me = q.CARRY_ENV, _os_mod.getpid()
    with open(home / "名額", "w") as fh, _mock.patch.dict(_os_mod.environ, _pq_env(home), clear=True):
        got = []
        with _mock.patch.object(q.os, "execv", lambda *a: got.append((a, _os_mod.get_inheritable(fh.fileno()), _os_mod.environ[q.HELD_ENV]))):
            q.Grant([fh.fileno()], "原因").restart()
        check("重新啟動:同一個直譯器、同樣的參數,名額跟得過去,標成上層領過", got == [((sys.executable, [sys.executable, *sys.orig_argv[1:]]), True, "1")], got)
        raw = _os_mod.environ[key]
        back = q.carried()
        check("接手:同一張名額、同一個原因,底下的程序帶不走,交接的紀錄拿掉", (back.fds, back.missed, back.waited, _os_mod.get_inheritable(fh.fileno()), key in _os_mod.environ) == ([fh.fileno()], "原因", 0.0, False, False), "")
        check("不是重新啟動來的:沒有東西可接", q.carried() is None, "")
        for why, bad in (("別的程序的", raw.replace(str(me), str(me + 1))), ("看不懂的", "{"), ("少一格的", "{}"), ("檔案描述子不在了", raw.replace(f"[{fh.fileno()}]", "[9999]"))):
            _os_mod.environ[key] = bad
            check(f"交接紀錄是{why}:不接、不當掉", q.carried() is None, "")
    t = iter([0.0, 0.0, 7.0, 7.0, 7.0, 7.0])
    late, _e = go(clock=lambda: next(t), wait="3600")
    check("領到時記著等了幾秒", late.waited == 7.0, late.waited)
    late.close()
    rows = []
    rec = _NS(_home_cache_append_line=lambda parts, name, line: rows.append(json.loads(line)))
    for waited, missed in ((0.9, ""), (1, ""), (0, "沒排到")):
        q._log(rec, "long", "試", waited, q.Grant([], missed))
    check("等過一秒以上、或沒領到的才記", [(x["waited"], x["missed"]) for x in rows] == [(1, ""), (0, "沒排到")], rows)
    with open(home / "鎖", "w+b") as fh:
        q._write_holder(fh.fileno(), "很長很長很長很長很長很長的名字")
        q._write_holder(fh.fileno(), "短")
        check("換人之後看到的是新的人,沒有前一個人的殘字", "(短," in q._holder(fh.fileno()), q._holder(fh.fileno()))


def _slot_box():
    """仿工具鏈本體的沙盒:只有假測試的執行器,加上排隊程式。"""
    import shutil as _sh
    box, runner, marks = _fan_box()
    (box / "skills" / "lumos-project-notes").mkdir(parents=True)
    _sh.copy(Path(__file__).resolve().parent / "push_queue.py", box / "scripts" / "push_queue.py")
    runner.write_text(runner.read_text(encoding="utf-8").replace(_FAN_EXTRA, _FAN_EXTRA + _PQ_EXTRA, 1), encoding="utf-8")
    return box, runner, marks


def _slot_run(box, runner, marks, home, **kw):
    """真的跑沙盒裡的執行器 → (結果, 測試看到的「上層領過」標記, 機讀摘要)。"""
    import subprocess as _sp
    out = box / "sum.json"
    for f in marks.glob("held-*"):
        f.unlink()
    r = _sp.run([sys.executable, str(runner), "-k", "t_zzfan_held", "--json-summary", str(out)], capture_output=True, text=True, timeout=300, check=False,
                env=_pq_env(home, ZZFAN_DIR=str(marks), ZZFAN_MODE="", **kw))
    return r, [f.read_text() for f in marks.glob("held-*")], json.loads(out.read_text(encoding="utf-8"))


def t_slots_runner_quiet_when_free():
    """[S8] 真的執行器帶關鍵字、有名額:一個字都不多印、照常跑完;底下的程序看得到「上層領過」,不會再排。"""
    print("t_slots_runner_quiet_when_free")
    import shutil as _sh
    _pq_need()
    box, runner, marks = _slot_box()
    try:
        r, held, s = _slot_run(box, runner, marks, _pq_home("slot-free"))
        check("S8 有名額:不多印一個字、照常跑完", r.returncode == 0 and "排隊" not in r.stderr and "沒排到" not in r.stdout and s["no_slot"] == "" and s["passed"] == 1, (r.stdout[-300:], r.stderr[-300:]))
        check("S8 底下的程序帶著「上層領過」", held == ["1"], held)
    finally:
        _sh.rmtree(box, ignore_errors=True)


def t_slots_runner_waits_then_runs_all():
    """[S7] 名額滿了、等到上限:照樣把測試跑完,而且輸出、機讀摘要、紀錄檔三處都留下「沒排到就跑」。
    翻紅釘:等到上限直接結束 → 跑完那條紅。"""
    print("t_slots_runner_waits_then_runs_all")
    import shutil as _sh
    _pq_need()
    box, runner, marks = _slot_box()
    home, ps = _pq_home("slot-run"), []
    try:
        _slot_fill(home, "long", ps)   # 沙盒沒有耗時表,算長的
        r, held, s = _slot_run(box, runner, marks, home, LUMOS_PUSH_QUEUE_WAIT="1")
        check("S7 等到上限:測試照樣跑完", r.returncode == 0 and held == ["1"] and s["passed"] == 1, (r.returncode, held, s))
        check("S7 結果上面看得到沒排到就跑,機讀摘要也有", "沒排到名額就跑:等到上限(1 秒)" in r.stdout and "等到上限" in s["no_slot"], (r.stdout[-300:], s))
        ev = [json.loads(x) for x in (home / ".cache/lumos/test-queue/events.jsonl").read_text(encoding="utf-8").splitlines()]
        check("S7 紀錄檔數得出來", [e["what"] for e in ev if e["missed"]] == ["測試 -k t_zzfan_held"], ev)
    finally:
        _pq_stop(*ps)
        _sh.rmtree(box, ignore_errors=True)


_SLOT_FRESH = '''

def t_zzfresh_main():
    import subprocess, time
    d = Path(os_mod_env("ZZFAN_DIR"))
    check("主程式", _load_lumos_inproc()._PUSH_QUEUE_HELD_ENV == "LUMOS_PUSH_QUEUE_HELD", "")
    subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)   # 測試留下的程序不能把名額帶走
    (d / "running").write_text("")
    end = time.time() + 60
    while os_mod_env("ZZFRESH_HOLD") and not (d / "go").exists() and time.time() < end:
        time.sleep(0.05)


def os_mod_env(k):
    import os
    return os.environ.get(k)
'''


def t_slots_waited_run_reads_again():
    """[S7] 排隊中有人改了檔:領到之後主程式、測試檔、挑到的名單都用新的。沿用排隊前讀好的,改壞了會照綠。"""
    print("t_slots_waited_run_reads_again")
    import shutil as _sh
    _pq_need()
    box, runner, marks = _slot_box()
    home, ps = _pq_home("slot-fresh"), []
    good = runner.read_text(encoding="utf-8").replace(_FAN_EXTRA, _FAN_EXTRA + _SLOT_FRESH, 1)
    prog = box / "scripts" / "lumos"
    src = prog.read_text(encoding="utf-8")
    old = '_PUSH_QUEUE_HELD_ENV = "LUMOS_PUSH_QUEUE_HELD"'

    def go(change):
        runner.write_text(good, encoding="utf-8")
        prog.write_text(src, encoding="utf-8")
        held = _slot_fill(home, "long", ps)
        seen, r = _slot_run_behind(held, 1.5, [sys.executable, str(runner), "-k", "t_zzfresh_", "--json-summary", str(box / "s.json")], meanwhile=change,
                                   env=_pq_env(home, ZZFAN_DIR=str(marks), ZZFAN_MODE=""))
        return seen, r, json.loads((box / "s.json").read_text(encoding="utf-8"))
    try:
        check("★前置★ 要改壞的那一行只有一處", src.count(old) == 1, src.count(old))
        seen, r, s = go(lambda: None)
        check("★前置★ 排過隊、什麼都沒改:綠", seen and r.returncode == 0 and s["passed"] == 1 and s["no_slot"] == "", (seen, r.stdout[-300:], r.stderr[-300:]))
        _seen, r, s = go(lambda: prog.write_text(src.replace(old, '_PUSH_QUEUE_HELD_ENV = "壞掉"'), encoding="utf-8"))
        check("排隊中改壞主程式:紅", r.returncode == 1 and s["failed_names"] == ["t_zzfresh_main"], (r.returncode, s, r.stdout[-300:]))
        more = good.replace(_SLOT_FRESH, _SLOT_FRESH.replace('check("主程式", ', 'check("主程式", not ') + "\n\ndef t_zzfresh_new():\n    check('後來加的', True, '')\n", 1)
        _seen, r, s = go(lambda: runner.write_text(more, encoding="utf-8"))
        check("排隊中改壞測試:紅;後來加的測試也跑到", (r.returncode, s["failed_names"], s["passed"]) == (1, ["t_zzfresh_main"], 1), (r.returncode, s, r.stdout[-300:]))
    finally:
        _pq_stop(*ps)
        _sh.rmtree(box, ignore_errors=True)


def t_slots_waited_run_keeps_slot():
    """[S1] 排過隊的執行器重讀檔案時一直握著名額:跑到一半別人拿不到;跑完馬上還,測試留下的程序帶不走名額。"""
    print("t_slots_waited_run_keeps_slot")
    import shutil as _sh
    import subprocess as _sp
    import time as _time
    _pq_need()
    box, runner, marks = _slot_box()
    home, ps = _pq_home("slot-keep"), []
    runner.write_text(runner.read_text(encoding="utf-8").replace(_FAN_EXTRA, _FAN_EXTRA + _SLOT_FRESH, 1), encoding="utf-8")
    try:
        held = _slot_fill(home, "long", ps)
        p = _sp.Popen([sys.executable, str(runner), "-k", "t_zzfresh_"], stdin=_sp.PIPE, stdout=_sp.PIPE, stderr=_sp.PIPE, text=True,
                      env=_pq_env(home, ZZFAN_DIR=str(marks), ZZFAN_MODE="", ZZFRESH_HOLD="1"))
        ps.append(p)
        check("★前置★ 真的在等", "在等" in _slot_says(p, 120), "")
        _time.sleep(1.2)
        _slot_done(held[0])
        end = _time.time() + 60
        while not (marks / "running").exists() and _time.time() < end:
            _time.sleep(0.05)
        check("★前置★ 測試跑起來了", (marks / "running").exists(), "")
        nxt = _slot_go(home, "long", "下一個")
        ps.append(nxt)
        line = _slot_says(nxt)
        check("跑的時候別人拿不到,而且看得到在等的是它", _slot_idle(nxt, 0.5) and str(p.pid) in line, line)
        (marks / "go").write_text("")
        check("跑完馬上還,測試留下的程序帶不走名額", _slot_got(nxt) == "got 1", "")
        check("照常綠", p.wait(timeout=60) == 0, "")
    finally:
        _pq_stop(*ps)
        _sh.rmtree(box, ignore_errors=True)


_SLOT_RUNNER = '''import os, sys
if not os.environ.get("LUMOS_PUSH_QUEUE_HELD"):
    sys.exit("上層沒先領名額")   # 真的執行器會在這裡排隊,時間就算進外層的逾時;假的直接失敗,判定馬上不一樣
import prod
ok = prod.LIMIT == 5
print("1 passed, 0 failed" if ok else "✗ FAILED TestLimitFive")
sys.exit(0 if ok else 1)
'''


def _slot_kill_env():
    """仿工具鏈本體的小專案:一條合約、一條壞法,測試指令是上層沒先領名額就失敗的假執行器。"""
    import subprocess as _sp
    root, v = _mk_attr_env(_SLOT_RUNNER)
    (root / "skills" / "lumos-project-notes").mkdir(parents=True)
    (root / "skills" / "lumos-project-notes" / "SKILL.md").write_text("x\n", encoding="utf-8")
    (root / "scripts").mkdir(exist_ok=True)
    (root / "scripts" / "test_lumos.py").write_text("\n", encoding="utf-8")
    (root / ".lumos" / "config.json").write_text(json.dumps({"test_profile": "python", "test": {
        "method_regex": r"(?m)^def (\w+)\(", "run_cmd": "{python} fake_runner.py {method}"}}), encoding="utf-8")
    run(v, "guard", "kill-add", "Systems/Limit", "上限恆為5", "--file", "prod.py", "--old", "LIMIT = 5", "--new", "LIMIT = 99")
    _sp.run(["git", "-C", str(root), "add", "-A"], capture_output=True, check=False)
    _sp.run(["git", "-C", str(root), "commit", "-qm", "slot"], capture_output=True, check=False)
    return root, v


def t_slots_wait_never_counts_as_timeout():
    """[S9] 殺傷力驗證與合約測試排隊時,判定跟沒排隊時一模一樣:等得比逾時還久也不會多出逾時、弱證據或紅。
    翻紅釘:主程式不先領名額 → 假執行器失敗,前置那條與判定都紅。"""
    print("t_slots_wait_never_counts_as_timeout")
    import subprocess as _sp
    _pq_need()
    root, v = _slot_kill_env()
    home, ps = _pq_home("slot-wait"), []
    env = _pq_env(home, LUMOS_KILL_TIMEOUT_FLOOR="10", LUMOS_TEST_TIMEOUT="10", PYTHONDONTWRITEBYTECODE="1")
    bound = ("import importlib.machinery, importlib.util, sys, pathlib\n"
             f"l = importlib.machinery.SourceFileLoader('lm', {GRAPHCTL!r}); m = importlib.util.module_from_spec(importlib.util.spec_from_loader('lm', l)); l.exec_module(m)\n"
             f"r, e = m._run_bound_tests(pathlib.Path({str(root)!r}), [('S', 'python', 'TestLimitFive', 'real')])\n"
             "print([x[3] for x in r], e)\n")
    cmds = {"殺傷力驗證": [sys.executable, GRAPHCTL, "--vault", str(v), "guard", "kill", "Systems/Limit", "--json"],
            "合約測試": [sys.executable, "-c", bound]}

    def verdict(name, r):
        if name == "合約測試":
            return r.stdout.strip()
        return [(x["verdict"], x.get("weak")) for x in json.loads(r.stdout)["results"]]

    def go(name):
        return _sp.run(cmds[name], capture_output=True, text=True, timeout=300, env=env, cwd=root, check=False)
    try:
        free = {n: go(n) for n in cmds}
        check("★前置★ 沒排隊時:壞法被抓到、合約測試綠", verdict("殺傷力驗證", free["殺傷力驗證"])[0][0] == "killed" and "green" in verdict("合約測試", free["合約測試"]),
              {n: (r.stdout[-400:], r.stderr[-400:]) for n, r in free.items()})
        for n, cmd in cmds.items():
            held = _slot_fill(home, "long", ps)
            seen, r = _slot_run_behind(held, 12, cmd, env=env, cwd=root)   # 排 12 秒,比逾時的 10 秒久
            check(f"S9 {n}真的排過隊", seen, r.stderr[-300:])
            check(f"S9 {n}排過隊的判定跟沒排隊一樣", verdict(n, r) == verdict(n, free[n]), (r.stdout[-400:], free[n].stdout[-400:]))
    finally:
        _pq_stop(*ps)


def t_slots_wait_not_in_recorded_secs():
    """[S9] 合約測試閘回報與記帳的秒數不含排隊:那個數字之後要拿來判要不要縮小範圍,排隊混進去會誤判成測試變慢。"""
    print("t_slots_wait_not_in_recorded_secs")
    _pq_need()
    root = Path(_mk_bound_tests_repo(tempfile.mkdtemp(prefix="gctl-slot-secs-")))
    (root / "skills" / "lumos-project-notes").mkdir(parents=True)
    (root / "skills" / "lumos-project-notes" / "SKILL.md").write_text("x\n", encoding="utf-8")
    (root / "scripts").mkdir(exist_ok=True)
    (root / "scripts" / "test_lumos.py").write_text("\n", encoding="utf-8")
    home, ps = _pq_home("slot-secs"), []
    try:
        held = _slot_fill(home, "long", ps)
        _seen, r = _slot_run_behind(held, 20, [sys.executable, GRAPHCTL, "bound-tests", "--diff", "HEAD~1..HEAD", "--json", "--repo", str(root)],
                                    env=_pq_env(home, LUMOS_SKIP_BOUND_TESTS=""))
        waited = [json.loads(x)["waited"] for x in (home / ".cache/lumos/test-queue/events.jsonl").read_text(encoding="utf-8").splitlines()]
        v = json.loads(r.stdout)
        check("★前置★ 真的排過隊、測試綠", waited and waited[0] >= 5 and v["status"] == "green", (waited, v))
        check("S9 秒數不含排隊", v["secs"] < waited[0], (v["secs"], waited))
    finally:
        _pq_stop(*ps)


def t_slots_changed_while_waiting():
    """[S9] 主程式自己開測試的兩條路,排隊中讀過的東西被改了:合約測試不算綠、講明要重跑;殺傷力驗證擋下。沒改到讀過的東西就照常。"""
    print("t_slots_changed_while_waiting")
    import subprocess as _sp
    _pq_need()
    root, v = _slot_kill_env()
    home, ps = _pq_home("slot-moved"), []
    env, cfg = _pq_env(home, PYTHONDONTWRITEBYTECODE="1"), root / ".lumos" / "config.json"
    kill = [sys.executable, GRAPHCTL, "--vault", str(v), "guard", "kill", "Systems/Limit", "--json"]
    bound = [sys.executable, "-c", _SLOT_BOUND % (GRAPHCTL, str(root))]

    def go(cmd, change):
        held = _slot_fill(home, "long", ps)
        seen, r = _slot_run_behind(held, 1.5, cmd, meanwhile=change, env=env, cwd=root)
        check("★前置★ 真的排過隊", seen, r.stderr[-300:])
        return r
    try:
        r = go(bound, lambda: (root / "extra.py").write_text("x = 1\n", encoding="utf-8"))
        check("合約測試:排隊中改了檔,不算綠、講是哪支、叫人重跑", "['unproven']" in r.stdout and "extra.py" in r.stdout and "重跑" in r.stdout, r.stdout + r.stderr[-300:])
        r = go(bound, lambda: None)
        check("合約測試:沒人改就照常綠", "['green']" in r.stdout, r.stdout + r.stderr[-300:])
        r = go(kill, lambda: (root / "extra.py").write_text("x = 2\n", encoding="utf-8"))
        check("殺傷力驗證:改的不是它讀的(它驗的是已提交的版本),照常", r.returncode == 0 and json.loads(r.stdout)["results"][0]["verdict"] == "killed", (r.returncode, r.stdout[-300:], r.stderr[-300:]))
        r = go(kill, lambda: cfg.write_text(cfg.read_text(encoding="utf-8") + "\n", encoding="utf-8"))
        check("殺傷力驗證:排隊中改了設定,擋下、叫人重跑", r.returncode == 2 and "重跑" in r.stderr and "config.json" in r.stderr, (r.returncode, r.stdout[-300:], r.stderr[-300:]))
        r = go(kill, lambda: _os_mod.utime(v / "Systems" / "Limit.md"))
        check("殺傷力驗證:排隊中動了那篇筆記,也擋下", r.returncode == 2 and "Limit.md" in r.stderr, (r.returncode, r.stderr[-300:]))
        # 「改了沒有」的判法(同一個程序內)
        m = _load_lumos_inproc()
        git = lambda *a: _sp.run(["git", "-C", str(root), *a], capture_output=True, text=True, check=True).stdout.strip()
        git("add", "-A")
        git("commit", "-qm", "clean")

        def moved(change, waited=5.0, **k):
            s = m._TestSlot(root, "x", 0)
            s.waited, s._began, s._head = waited, __import__("time").time(), git("rev-parse", "HEAD")
            s._list_before()
            s._before.join()
            __import__("time").sleep(0.02)
            change()
            return s.moved(**k)
        check("還沒有任何提交的專案:問得到、不當掉", m._TestSlot(tempfile.mkdtemp(prefix="gctl-slot-nogit-"), "x", 0)._commit() == "", "")
        check("沒改:空的", moved(lambda: None) == "", "")
        check("沒真的等過就不看", moved(lambda: (root / "prod.py").touch(), waited=0.9) == "", "")
        check("剛好等一秒就要看", moved(lambda: (root / "prod.py").touch(), waited=1.0) == "prod.py", "")
        real = m._nodehome_git
        with __import__("unittest.mock").mock.patch.object(m, "_nodehome_git", lambda rr, *a: None if a[0] == "ls-files" else real(rr, *a)):
            check("問不到有哪些檔:當成被改了,不當掉也不放行", "問不到" in moved(lambda: None), "")
        for when, bad in (("排隊前", 1), ("領到後", 2)):
            asked = []
            with __import__("unittest.mock").mock.patch.object(m, "_nodehome_git", lambda rr, *a, n=bad, seen=asked: None if a[0] == "ls-files" and (seen.append(1) or len(seen) == n) else real(rr, *a)):
                check(f"只有{when}那次問不到:一樣不放行", "問不到" in moved(lambda: None) and len(asked) == 2, asked)
        s, files = m._TestSlot(root, "x", 0), m._TestSlot._files
        with __import__("unittest.mock").mock.patch.object(m._TestSlot, "_files", lambda self, n=[1.5, 0]: (__import__("time").sleep(n.pop(0)), files(self))[1]):
            s._list_before()
            s.waited, s._began, s._head = 5.0, __import__("time").time(), git("rev-parse", "HEAD")
            check("排隊前的清單還沒列完就問:等它列完再判", s.moved() == "", "")
        check("改了追蹤中的檔", moved(lambda: (root / "prod.py").touch()) == "prod.py", "")
        check("只有工具自己的帳本變了:不算", moved(lambda: ((root / "docs/.ledger/governance").mkdir(parents=True, exist_ok=True), (root / "docs/.ledger/governance/a.jsonl").write_text("{}\n"))) == "", "")
        one = root / sorted(m._BOOKKEEPING_FILES)[0]
        one.parent.mkdir(parents=True, exist_ok=True)
        check("單獨一支的帳本檔也不算", moved(lambda: one.write_text("{}\n")) == "" and one.exists(), one)
        check("同時在跑的測試寫到一半的暫存檔:不算", moved(lambda: (root / "a.json.1-2.lumos-tmp").write_text("x")) == "", "")
        (root / "a.json.1-2.lumos-tmp").unlink()
        check("多了一個提交", "提交" in moved(lambda: git("commit", "-q", "--allow-empty", "-m", "n")), "")
        check("刪了檔", moved(lambda: (root / "prod.py").unlink()) == "prod.py", "")
        check("排隊前就刪掉的不算", moved(lambda: None) == "", "")
        check("刪了檔而且已暫存(清單裡已經沒有它)", moved(lambda: git("rm", "-q", "fake_runner.py")) == "fake_runner.py", "")
        (root / "loose.py").write_text("x\n", encoding="utf-8")
        check("刪了沒追蹤的檔", moved(lambda: (root / "loose.py").unlink()) == "loose.py", "")
        (root / "a.json.1-2.lumos-tmp").write_text("x")
        check("寫到一半的暫存檔收掉了:不算", moved(lambda: (root / "a.json.1-2.lumos-tmp").unlink()) == "", "")
        commit = lambda: git("commit", "-q", "--allow-empty", "-m", "n")
        check("只看指定的幾支:多了提交不算,除非講明也要看提交", (moved(commit, paths=[]), moved(commit, paths=[], head=True)) == ("", "目前的提交"), "")
    finally:
        _pq_stop(*ps)


def t_slots_changed_reason_shown():
    """[S9] 排隊中專案被改了:合約測試閘、推送前、規格閘都原樣講「被改了、這次沒跑、請重跑」,照擋;
    不說「跑完回成功」、不叫人去查測試指令、不給跳過的指令,也不算審查漏掉的洞。選擇點的壞法是照提交算的,提交變了要擋。"""
    print("t_slots_changed_reason_shown")
    import contextlib as _ctx
    import io as _io
    from unittest import mock as _mock
    root, v = _slot_kill_env()
    m, items = _load_lumos_inproc(), [("S", "python", "TestLimitFive", "real")]
    wrong = ("跑完回成功", "run_cmd", "一支都沒跑到", "跳過", "--skip")

    def said(call):
        err = _io.StringIO()
        with _ctx.redirect_stderr(err), _ctx.redirect_stdout(_io.StringIO()):
            rc = call()
        return rc, err.getvalue()

    def right(text):
        return "a.py" in text and "重跑" in text and not any(w in text for w in wrong)
    with _mock.patch.dict(_os_mod.environ, {"LUMOS_PUSH_QUEUE_HELD": "1"}), _mock.patch.object(m._TestSlot, "moved", lambda *a, **k: "a.py"), \
            _mock.patch.object(m, "_bound_tests_for_diff", lambda *a, **k: (items, "")):
        bt = said(lambda: m._bound_tests_check(root, "HEAD~1..HEAD"))[0]
        check("合約測試閘:照擋、原因講對", bt["status"] == "unfilterable" and bt["ran"] == 0 and right(bt["reason"]), str(bt))
        rows = [json.loads(ln) for f in (root / "docs").rglob("*.jsonl") for ln in f.read_text(encoding="utf-8").splitlines()]
        last = [x for x in rows if x.get("gate") == "bound-tests"][-1:]
        check("帳本:記成擋下,理由也講對", bool(last) and "被改了" in json.dumps(last, ensure_ascii=False) and "證不出" not in json.dumps(last, ensure_ascii=False), str(last))
        rc, err = said(lambda: m.cmd_bound_tests("HEAD~1..HEAD", repo=str(root)))
        check("手動指令:擋下、話講對", rc == 1 and right(err), (rc, err))
        rc, err = said(lambda: m.cmd_bound_tests("HEAD~1..HEAD", repo=str(root), advisory=True))
        check("手動指令,只提醒的:不擋、講明不擋、話講對", rc == 0 and right(err) and "提醒(不擋)" in err, (rc, err))
        for blocked in (True, False):
            err = said(lambda b=blocked: m._cl_say_bound(bt, {}, b))[1]
            check(f"推送前({'擋下' if blocked else '低風險只提醒'}):話講對,這次擋不擋也講", right(err) and ("只提醒不擋" in err) == (not blocked), err)
        rows, _err = m._spec_gate_judge_items(root, items, lambda pl: "python", lambda pl: None)
        check("規格閘:弱證據、原樣講", rows[0][3] == "weak" and right(rows[0][4]), str(rows))
        check("規格閘:不算審查漏掉的洞", m._sg_env_reason(rows[0][4]) and not m._sg_env_reason("弱證據:那一支被跳過(skipped/xfail)"), "")
        check("規格閘:沒接裝置那類照舊不算漏洞", all(m._sg_env_reason(w) for w in m._ENV_MISSING_WHYS) and m._ENV_MISSING_WHYS, "")
    seen = []
    with _mock.patch.dict(_os_mod.environ, {"LUMOS_PUSH_QUEUE_HELD": "1"}), \
            _mock.patch.object(m._TestSlot, "moved", lambda self, paths=None, head=False: (seen.append(head), "目前的提交" if head else "")[1]):
        recipe = {"file": "prod.py", "old": "LIMIT = 5", "new": "LIMIT = 99", "test": "TestLimitFive"}
        rc, err = said(lambda: m.cmd_guard_kill(m.Env(v), "Systems/Limit", recipes_override=[recipe]))
        check("選擇點:提交變了就擋、叫人重跑", rc == 2 and "提交" in err and "重跑" in err, (rc, err))
        said(lambda: m.cmd_guard_kill(m.Env(v), "Systems/Limit"))
        check("筆記登記的壞法:不看提交(開跑時才從提交取)", seen == [True, False], seen)


_SLOT_BOUND = '''import importlib.machinery, importlib.util, pathlib
l = importlib.machinery.SourceFileLoader("lm", %r); m = importlib.util.module_from_spec(importlib.util.spec_from_loader("lm", l)); l.exec_module(m)
r, e = m._run_bound_tests(pathlib.Path(%r), [("S", "python", "TestLimitFive", "real")])
print([x[3] for x in r], [x[4] for x in r], e)
'''


_SLOT_OVERLAP = '''import os, pathlib, sys, time
d = pathlib.Path(os.environ["SLOT_MARKS"])
me = d / f"on-{os.getpid()}"
me.write_text("")
time.sleep(0.8)
(d / f"seen-{os.getpid()}").write_text(str(len(list(d.glob("on-*")))))
time.sleep(0.8)
me.unlink()
print("1 passed, 0 failed")
'''


def t_slots_parallel_follows_grant():
    """[S4] 設定寫同時跑 4 支、只領到 1 張:真的一支一支跑;名額全空時才同時跑。翻紅釘:主程式不照領到的張數跑 → 第一條紅。"""
    print("t_slots_parallel_follows_grant")
    from unittest import mock as _mock
    _pq_need()
    root, _v = _slot_kill_env()
    (root / "overlap.py").write_text(_SLOT_OVERLAP, encoding="utf-8")
    cfg = json.loads((root / ".lumos" / "config.json").read_text(encoding="utf-8"))
    cfg["test"]["run_cmd"], cfg["bound_tests"] = "{python} overlap.py {method}", {"parallel": 4}
    (root / ".lumos" / "config.json").write_text(json.dumps(cfg), encoding="utf-8")
    m, home, ps, n = _load_lumos_inproc(), _pq_home("slot-par"), [], len(_load_push_queue().SLOT_FILES["long"])

    def most(name):
        marks = root / name
        marks.mkdir()
        with _mock.patch.dict(_os_mod.environ, _pq_env(home, SLOT_MARKS=str(marks)), clear=True):
            res, _err = m._run_bound_tests(root, [("S", "python", f"T{i}", "real") for i in range(3)])
        return len(res), max(int(f.read_text()) for f in marks.glob("seen-*"))
    try:
        ps.append(_slot_go(home, "long", "佔到剩一張", want=n - 1))
        check("★前置★ 只剩一張", _slot_got(ps[0]) == f"got {n - 1}", "")
        check("S4 只領到一張:三支都跑,同時最多一支", most("one") == (3, 1), "")
        _slot_done(ps[0])
        ran, top = most("all")
        check("S4 名額全空:三支都跑,真的同時跑", ran == 3 and top >= 2, (ran, top))
    finally:
        _pq_stop(*ps)


def t_slots_callers_give_back():
    """[S3] 合約測試與殺傷力驗證跑完就還、半路丟例外也還:★同一個程序還活著★時,別的程序馬上領得滿、環境標記也清掉。
    只看子程序跑完是看不出來的(程序一結束鎖自然放掉)。翻紅釘:兩個呼叫端任一處不還 → 對應那兩條紅。"""
    print("t_slots_callers_give_back")
    import contextlib as _ctx
    import io as _io
    from unittest import mock as _mock
    _pq_need()
    root, v = _slot_kill_env()
    m, home, ps, full = _load_lumos_inproc(), _pq_home("slot-back"), [], len(_load_push_queue().SLOT_FILES["long"])
    calls = {"合約測試": lambda: m._run_bound_tests(root, [("S", "python", "TestLimitFive", "real")]),
             "殺傷力驗證": lambda: m.cmd_guard_kill(m.Env(v), "Systems/Limit")}
    try:
        for name, call in calls.items():
            for how in ("跑完", "半路丟例外"):
                seen = []

                def fake(*a, real=m._kill_run, bad=how != "跑完", saw=seen, **k):
                    saw.append(_os_mod.environ.get("LUMOS_PUSH_QUEUE_HELD"))
                    if bad:
                        raise RuntimeError("半路壞掉")
                    return real(*a, **k)
                with _mock.patch.dict(_os_mod.environ, _pq_env(home), clear=True), _mock.patch.object(m, "_kill_run", fake), \
                        _ctx.redirect_stdout(_io.StringIO()), _ctx.redirect_stderr(_io.StringIO()):
                    with _ctx.suppress(RuntimeError):
                        call()
                    left = _os_mod.environ.get("LUMOS_PUSH_QUEUE_HELD")
                again = _slot_go(home, "long", "再領", want=full)
                ps.append(again)
                got = _slot_got(again)
                _pq_stop(again)
                check(f"S3 {name}{how}:跑的時候領著、之後標記清掉、別的程序馬上領得滿", seen and set(seen) == {"1"} and left is None and got == f"got {full}", (seen, left, got))
    finally:
        _pq_stop(*ps)


def t_slots_queue_leaves_no_early_lumos():
    """排隊與估時間會先載入主程式,那時測試環境還沒隔離:隔離之後要丟掉重載,不然整輪測試拿著真環境的設定跑。
    用情境題的型錄看:隔離時換成一份不會中的小表,主程式載入那一刻讀到的就是哪一份。"""
    print("t_slots_queue_leaves_no_early_lumos")
    m = _load_lumos_inproc()
    real = m._kt_decision_table(Path(GRAPHCTL).resolve().parent.parent / m._KT_CATALOG_REL)[0]
    small = m._kt_decision_table(_os_mod.environ["LUMOS_KT_CATALOG"])[0]
    check("★前置★ 真型錄讀得到,而且跟隔離用的小表不同", bool(real) and real != small, (len(real), len(small)))
    check("測試裡用的主程式是隔離之後才載入的", m._KT_DT_ROWS == small, len(m._KT_DT_ROWS))
    # 上層領過名額的分片不會提早載入,上面那條碰不到:另開程序照「先載入、再隔離」走一次,不管怎麼啟動都驗得到
    import subprocess as _sp
    probe = ("import importlib.machinery as M, importlib.util as U, os, sys\n"
             "ld = M.SourceFileLoader('_tl_probe', sys.argv[1]); t = U.module_from_spec(U.spec_from_loader('_tl_probe', ld)); ld.exec_module(t)\n"
             "old = t._load_lumos_inproc(); t._isolate_environment(); new = t._load_lumos_inproc()\n"
             "print('GOT', len(old._KT_DT_ROWS), len(new._KT_DT_ROWS), old is new)\n")
    env = {k: v for k, v in _os_mod.environ.items() if k != "LUMOS_KT_CATALOG"}
    r = _sp.run([sys.executable, "-c", probe, str(Path(GRAPHCTL).resolve().parent / "test_lumos.py")], capture_output=True, text=True, timeout=120, check=False, env=env)
    check("先載入再隔離:隔離前拿到真型錄,隔離後重載、拿到小表", f"GOT {len(real)} {len(small)} False" in r.stdout, (r.returncode, r.stdout[-300:], r.stderr[-500:]))


def t_slots_broken_queue_never_blocks():
    """排隊程式壞掉(語法錯、少了函式、跑到一半丟例外):主程式照常把測試跑完、講一聲,不當掉;上層領過時根本不載入它。"""
    print("t_slots_broken_queue_never_blocks")
    import contextlib as _ctx
    import io as _io
    from unittest import mock as _mock
    _pq_need()
    root, _v = _slot_kill_env()
    m, home, box = _load_lumos_inproc(), _pq_home("slot-brk"), Path(tempfile.mkdtemp(prefix="gctl-slot-broken-"))
    key = "LUMOS_PUSH_QUEUE_HELD"
    for why, body in (("語法錯", "def (:\n"), ("少了函式", "LONG = 'long'\n"), ("丟例外", "LONG = 'long'\ndef queue(*a, **k):\n    raise RuntimeError('x')\n")):
        (box / "push_queue.py").write_text(body, encoding="utf-8")
        for held in ({}, {key: "1"}):
            err = _io.StringIO()
            with _mock.patch.dict(_os_mod.environ, _pq_env(home, **held), clear=True), _mock.patch.object(m, "__file__", str(box / "lumos")), _ctx.redirect_stderr(err):
                s = m._TestSlot(root, "x", 3)
                during = _os_mod.environ.get(key)
                s.close()
                after = _os_mod.environ.get(key)
            check(f"排隊程式{why}、{'上層領過' if held else '自己要領'}:照常跑", (s.n, during, after, "排隊" in err.getvalue()) == (3, "1", held.get(key), not held),
                  (s.n, during, after, err.getvalue()[-200:]))
    for why, body in (("沒有這支檔", None), ("說不用排(雲端)", "LONG = 'long'\ndef queue(*a, **k):\n    return None\n")):
        (box / "push_queue.py").unlink(missing_ok=True)
        if body:
            (box / "push_queue.py").write_text(body, encoding="utf-8")
        err = _io.StringIO()
        with _mock.patch.dict(_os_mod.environ, _pq_env(home), clear=True), _mock.patch.object(m, "__file__", str(box / "lumos")), _ctx.redirect_stderr(err):
            s = m._TestSlot(root, "x", 3)
            got = (s.n, s.waited, _os_mod.environ.get(key), err.getvalue())
            s.close()
        check(f"排隊程式{why}:照原本的跑、不標、不印字", got == (3, 0.0, None, ""), got)


def t_slots_other_projects_untouched():
    """[S10] 不是工具鏈本體的專案、上層領過的、要跑 0 支的:主程式不領名額、同時跑幾支照設定;領過之後環境會還原。"""
    print("t_slots_other_projects_untouched")
    from unittest import mock as _mock
    _pq_need()
    m, home = _load_lumos_inproc(), _pq_home("slot-other")
    other = Path(tempfile.mkdtemp(prefix="gctl-slot-other-"))
    root, _v = _slot_kill_env()
    cache = home / ".cache"
    with _mock.patch.dict(_os_mod.environ, _pq_env(home), clear=True):
        check("S10 別的專案:不領、照原本同時跑 4 支", m._TestSlot(other, "x", 4).n == 4 and not cache.exists(), "")
        for part in ("skills/lumos-project-notes/SKILL.md", "scripts/test_lumos.py"):   # 只像一半的專案也不算工具鏈本體
            half = Path(tempfile.mkdtemp(prefix="gctl-slot-half-"))
            (half / part).parent.mkdir(parents=True)
            (half / part).write_text("x\n", encoding="utf-8")
            check(f"S10 只有 {part} 的專案:不領", m._TestSlot(half, "x", 4).n == 4 and not cache.exists(), "")
        check("S10 沒跑過測試時,排隊秒數是 0", m._BtReasons().queued == 0.0, "")
        check("S10 要跑 0 支:不領", m._TestSlot(root, "x", 0).n == 0 and not cache.exists(), "")
        s = m._TestSlot(root, "x", 4)
        full = len(_load_push_queue().SLOT_FILES["long"])
        check("S10 工具鏈本體:拿到幾張就同時跑幾支", s.n == min(4, full) and _os_mod.environ.get("LUMOS_PUSH_QUEUE_HELD") == "1", s.n)
        s.close()
        check("S10 還了之後環境沒有殘留", "LUMOS_PUSH_QUEUE_HELD" not in _os_mod.environ, "")
        _os_mod.environ["LUMOS_PUSH_QUEUE_HELD"] = "1"
        s.close()
        check("S10 重複還:不會清掉別人後來標的", _os_mod.environ.pop("LUMOS_PUSH_QUEUE_HELD", None) == "1", "")
        again = _slot_go(home, "long", "再領", want=full)
        check("S10 還了之後別的程序馬上領得滿", _slot_got(again) == f"got {full}", "")
        _pq_stop(again)
        check("主程式認的標記跟排隊程式同一個", m._PUSH_QUEUE_HELD_ENV == _load_push_queue().HELD_ENV, m._PUSH_QUEUE_HELD_ENV)
        _os_mod.environ["LUMOS_PUSH_QUEUE_HELD"] = "1"
        s = m._TestSlot(root, "x", 4)
        s.close()
        check("S10 上層領過:不領,標記留著", s.n == 4 and _os_mod.environ.get("LUMOS_PUSH_QUEUE_HELD") == "1", s.n)
