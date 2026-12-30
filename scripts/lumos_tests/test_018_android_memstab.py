# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_018_android_memstab:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──
_MS_FAKE_TP = r"""#!/usr/bin/env python3
import os, sys, time
d = os.environ["FAKE_DIR"]
q = open(sys.argv[3]).read()
if "heap_profile_allocation" in q:   # 原生配置排行:輸出照 native.out(測試用 _ms_native_out 寫),沒有就一列都沒有
    open(os.path.join(d, "tp_native.log"), "a").write(sys.argv[1] + "\n")
    if os.path.exists(os.path.join(d, "native_hang")):
        time.sleep(30)
    if os.path.exists(os.path.join(d, "native_fails")):
        sys.stderr.write("Error: trace is corrupt\n")
        sys.exit(1)
    print('"kind","a","b","c","d","e","f"')
    if os.path.exists(os.path.join(d, "native.out")):
        sys.stdout.write(open(os.path.join(d, "native.out")).read())
elif "heap_graph_object" in q:
    tag = "after" if "heap-after" in sys.argv[1] else "before"
    print('"class","instances"')
    if not os.path.exists(os.path.join(d, "heap_empty")):   # 套件名跟快照裡的行程對不上時:回傳碼 0、一列都沒有
        sys.stdout.write(open(os.path.join(d, f"heap.{tag}")).read())
else:
    print('"key","peak_anon_swap_kb","frozen_frames","max_main_block_ms","frames"')
    print('"cycle",200000,0,40,600')
    if os.path.exists(os.path.join(d, "tp_cycle_loss")):
        sys.stdout.write(open(os.path.join(d, "tp_cycle_loss")).read())
"""
_MS_FAKE_JHD = r"""#!/usr/bin/env python3
import os, subprocess, sys, time
d = os.environ["FAKE_DIR"]
open(os.path.join(d, "jhd.log"), "a").write(" ".join(sys.argv[1:]) + "\n")
if os.path.exists(os.path.join(d, "jhd_hangs")):   # 真的 java_heap_dump 是 shell 腳本,底下的 adb 會握著輸出管線
    subprocess.Popen([os.path.join(d, "sleeper")])
    time.sleep(30)
open(sys.argv[sys.argv.index("-o") + 1], "w").write("hprof")
"""
_MS_EXIT_HEAD = "ACTIVITY MANAGER PROCESS EXIT INFO (dumpsys activity exit-info)\nLast Timestamp of Persistence Into Persistent Storage: 2026-10-24 02:12:32.070\n"


def _ms_exit_rec(i, pid, ts, reason, name, desc="x"):
    return (f"        ApplicationExitInfo #{i}:\n"
            f"          timestamp={ts} pid={pid} realUid=10229 packageUid=10229 definingUid=10229 user=0\n"
            f"          process=com.lab reason={reason} ({name}) subreason=0 (UNKNOWN) status=0\n"
            f"          importance=100 pss=0.00 rss=0.00 description={desc} state=empty trace=null\n")


def _ms_collect_env(fake):
    """收集腳本用的假工具環境;LUMOS_STABILITY_SETTLE 把腳本裡等 App 起來、等日誌跟上的兩秒縮短(測試用,預設 2)。"""
    import os
    # 全域 git 設定隔離:使用者的全域 gitignore(~/.gitconfig 指的檔、或 $XDG_CONFIG_HOME/git/ignore)有 .lumos/ 時,
    # 「產物目錄沒被忽略」那幾條會誤紅(代碼審 r2、r3 通才席);XDG_CONFIG_HOME 指到不存在的目錄

    return dict(os.environ, ADB=str(fake / "adb"), TP=str(fake / "tp"), JAVA_HEAP_DUMP=str(fake / "jhd"), FAKE_DIR=str(fake),
                GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", XDG_CONFIG_HOME=str(fake / "xdg-empty"),
                LUMOS_STABILITY_SETTLE="0.1", LUMOS_STABILITY_STOP_TIMEOUT="2")


def _ms_collect(td, **kw):
    """在暫存專案跑工具鏈的收集腳本,adb、trace_processor、java_heap_dump 與驅動都用假的。回 (CompletedProcess, 結果 dict, 假工具目錄)。"""
    import json, subprocess as sp
    root, fake, script = _ms_prepare(td, **kw)   # 參數與預設值只寫在 _ms_prepare 一處
    r = sp.run(["sh", str(script), "run1"], cwd=root, capture_output=True, text=True, env=_ms_collect_env(fake), timeout=120)
    out = root / ".lumos" / "artifacts" / "android" / "run1" / "stability.json"
    return r, (json.loads(out.read_text(encoding="utf-8")) if out.is_file() else {}), fake


def _ms_prepare(td, *, exit_before, exit_after, pids=("100", "100", "100"), unreachable=("0 bytes in 0 unreachable allocations",) * 2,
                driver_out="INSTRUMENTATION_CODE: -1", driver_rc=0, stability=None, heap=({"com.sdk.Player": 1}, {"com.sdk.Player": 6}),
                logcat="", thresholds=None):
    """備好暫存專案與假工具,不跑收集腳本。回 (專案根, 假工具目錄, 收集腳本路徑)。"""
    import json
    root, fake = Path(td) / "proj", Path(td) / "fake"
    (root / ".lumos").mkdir(parents=True, exist_ok=True)
    fake.mkdir(exist_ok=True)
    for name, body in (("adb", _MS_FAKE_ADB), ("tp", _MS_FAKE_TP), ("jhd", _MS_FAKE_JHD)):
        (fake / name).write_text(body, encoding="utf-8")
        (fake / name).chmod(0o755)
    # 第幾次呼叫(driver.n):原生配置排行那段是第 3、4 次,driver_fail_at / driver_sleep_at 指定從第幾次起失敗、在第幾次睡
    (fake / "driver").write_text(f"#!/bin/sh\necho \"$@\" >> \"$FAKE_DIR/driver.log\"\n[ -f \"$FAKE_DIR/driver_sleeps\" ] && [ \"$1\" = 5 ] && \"$FAKE_DIR/sleeper\"\n"
                                 "n=$(($(cat \"$FAKE_DIR/driver.n\" 2>/dev/null || echo 0) + 1)); echo $n > \"$FAKE_DIR/driver.n\"\n"
                                 "[ -f \"$FAKE_DIR/driver_sleep_at\" ] && [ $n = \"$(cat \"$FAKE_DIR/driver_sleep_at\")\" ] && \"$FAKE_DIR/sleeper\"\n"
                                 "[ -f \"$FAKE_DIR/driver_fail_at\" ] && [ $n -ge \"$(cat \"$FAKE_DIR/driver_fail_at\")\" ] && { echo boom; exit 3; }\n"
                                 f"echo '{driver_out}'\nexit {driver_rc}\n", encoding="utf-8")
    (fake / "driver").chmod(0o755)
    # 驅動底下的子程序:自己睡、不另開 sleep,命令列一直帶假工具目錄,孤兒查得到(代碼審 r4 測試資安席)
    (fake / "sleeper").write_text("#!/usr/bin/env python3\nimport time\ntime.sleep(60)\n", encoding="utf-8")
    (fake / "sleeper").chmod(0o755)
    (fake / "exitinfo.0").write_text(exit_before, encoding="utf-8")
    (fake / "exitinfo.1").write_text(exit_after, encoding="utf-8")
    for i, v in enumerate(pids):
        (fake / f"pid.{i}").write_text(v + "\n", encoding="utf-8")
    for i, v in enumerate(unreachable):
        (fake / f"unreachable.{i}").write_text(f" Unreachable memory\n  {v}\n  ABI: 'arm64'\n", encoding="utf-8")
    for tag, counts in zip(("before", "after"), heap):
        (fake / f"heap.{tag}").write_text("".join(f'"{k}","{v}"\n' for k, v in counts.items()), encoding="utf-8")
    (fake / "logcat.txt").write_text(logcat, encoding="utf-8")
    st = {"package": "com.lab", "scenario": "pkg.Leak#cycle", "driver": f"{fake / 'driver'} {{{{CYCLES}}}}", "warmup": 2, "cycles": 5}
    st.update(stability or {})
    (root / ".lumos" / "macrobench.json").write_text(json.dumps({"stability": st}), encoding="utf-8")
    if thresholds is not None:
        (root / ".lumos" / "macrobench-thresholds.json").write_text(json.dumps({"version": 1, "thresholds": thresholds}), encoding="utf-8")
    return root, fake, Path(GRAPHCTL).resolve().parent / "templates" / "android-stability-collect.sh"


def t_android_memstab_exit_info_diff():
    """S6:只留後一份多出來的紀錄(pid 加 timestamp 比)並依 reason 與描述分類;只有全域標頭沒有套件區段是零筆 ok;沒有全域標頭是 failed。"""
    import tempfile
    pkg = "  package: com.lab\n    Historical Process Exit for uid=10229\n"
    old = _ms_exit_rec(0, 90, "2026-10-23 23:52:02.173", 10, "USER REQUESTED")
    new_recs = (_ms_exit_rec(0, 100, "2026-10-24 03:00:05.000", 4, "APP CRASH(EXCEPTION)") +
                _ms_exit_rec(1, 101, "2026-10-24 03:00:06.000", 5, "APP CRASH(NATIVE)") +
                _ms_exit_rec(2, 102, "2026-10-24 03:00:07.000", 6, "ANR") +
                _ms_exit_rec(3, 103, "2026-10-24 03:00:08.000", 3, "LOW MEMORY") +
                _ms_exit_rec(4, 104, "2026-10-24 03:00:09.000", 13, "OTHER KILLS BY SYSTEM", desc="MemoryLimiter:AnonSwap") +
                _ms_exit_rec(5, 105, "2026-10-24 03:00:10.000", 10, "USER REQUESTED"))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        r, d, _ = _ms_collect(td, exit_before=_MS_EXIT_HEAD + pkg + old, exit_after=_MS_EXIT_HEAD + pkg + new_recs + old)
        ex = d.get("exits", {})
        check("收集腳本回 0 並寫出結果檔", r.returncode == 0 and d, r.stdout + r.stderr)
        check("結束紀錄 status ok", ex.get("status") == "ok", str(ex))
        types = [e.get("type") for e in ex.get("new", [])]
        check("只留後一份多的 6 筆,舊的那筆不算", len(types) == 6, str(ex))
        check("依 reason 與描述分類", types == ["crash", "native_crash", "anr", "low_memory", "memory_limiter", "other"], str(types))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        _, d, _ = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        check("只有全域標頭、沒有套件區段 → 零筆且 ok", d.get("exits") == {"status": "ok", "new": []}, str(d.get("exits")))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        _, d, _ = _ms_collect(td, exit_before="Error: unknown command\n", exit_after=_MS_EXIT_HEAD)
        check("連全域標頭都沒有 → failed", d.get("exits", {}).get("status") == "failed", str(d.get("exits")))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        other = "  package: com.other\n    Historical Process Exit for uid=1\n" + _ms_exit_rec(0, 7, "2026-10-24 03:00:01.000", 4, "APP CRASH")
        _, d, _ = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD + other)
        check("別的套件的崩潰不算", d.get("exits") == {"status": "ok", "new": []}, str(d.get("exits")))


def t_android_memstab_collect_test_data_gate():
    """S15:沒宣告測試資料 → 不錄快照、heap 是 unsupported;開跑先刪產物目錄底下超過 7 天的 heap-*.pftrace(與沒有收據指著的 cycle.pftrace,S9),不刪別的檔;
    宣告了才錄快照,且結果檔只存有增減的類別與門檻檔宣告的類別。"""
    import os, tempfile, time
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        art = Path(td) / "proj" / ".lumos" / "artifacts" / "android" / "old"
        art.mkdir(parents=True)
        old_ts = time.time() - 8 * 86400
        for name in ("heap-before.pftrace", "cycle.pftrace", "heap-notes.txt"):
            (art / name).write_text("x", encoding="utf-8")
            os.utime(art / name, (old_ts, old_ts))
        (art / "heap-after.pftrace").write_text("x", encoding="utf-8")   # 新的(今天)不刪
        r, d, fake = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        check("回 0", r.returncode == 0, r.stderr)
        check("沒宣告 → heap 是 unsupported", d.get("heap", {}).get("status") == "unsupported", str(d.get("heap")))
        check("沒宣告 → 沒有呼叫 java_heap_dump", not (fake / "jhd.log").exists())
        check("超過 7 天的 heap-*.pftrace 刪了", not (art / "heap-before.pftrace").exists())
        check("超過 7 天但不是快照樣式的檔沒刪", (art / "heap-notes.txt").exists())
        check("超過 7 天、沒有收據指著的量測錄製檔開跑時也刪了(S9)", not (art / "cycle.pftrace").exists())
        check("今天的快照沒刪", (art / "heap-after.pftrace").exists())
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        elsewhere = Path(td) / "elsewhere"
        elsewhere.mkdir()
        (elsewhere / "heap-x.pftrace").write_text("x", encoding="utf-8")
        os.utime(elsewhere / "heap-x.pftrace", (time.time() - 9 * 86400,) * 2)
        base = Path(td) / "proj" / ".lumos" / "artifacts" / "android"
        base.mkdir(parents=True)
        (base / "linked").symlink_to(elsewhere, target_is_directory=True)
        _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        check("產物目錄底下的捷徑指到別處時,別處的舊快照不刪", (elsewhere / "heap-x.pftrace").exists())
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        td_decl = {"test_data": {"value": True, "decided_by": "Enzo", "decided_at": "2026-10-24"}}
        heap = ({"com.sdk.Player": 1, "com.app.Same": 3, "com.app.Declared": 2}, {"com.sdk.Player": 6, "com.app.Same": 3, "com.app.Declared": 2})
        thr = [{"scenario": "pkg.Leak#cycle", "check": "instances", "class": "com.app.Declared", "max": 5,
                "contract": "c", "decided_by": "Enzo", "decided_at": "2026-10-24"}]
        r, d, fake = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD, stability=td_decl, heap=heap, thresholds=thr)
        h = d.get("heap", {})
        check("宣告了 → heap ok 並錄兩份", h.get("status") == "ok" and (fake / "jhd.log").read_text().count("-n com.lab") == 2, str(h) + r.stderr)
        check("只存有增減的與宣告的類別", set(h.get("after", {})) == {"com.sdk.Player", "com.app.Declared"}, str(h))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        heap = ({"java.lang.Class<com.app.Declared>": 1, "com.app.Other": 1}, {"java.lang.Class<com.app.Declared>": 1, "com.app.Other": 1})
        r, d, fake = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD, stability=td_decl, heap=heap, thresholds=thr)
        check("宣告類別沒有實例時,它的類別物件照樣存進結果檔", d.get("heap", {}).get("after") == {"java.lang.Class<com.app.Declared>": 1}, str(d.get("heap")))
        log = (fake / "adb.log").read_text()
        check("錄製設定推到 /data/misc/perfetto-configs/(放 /data/local/tmp 時 perfetto 讀不到,2026-10-24 實機)",
              "/data/misc/perfetto-configs/" in log and "/data/local/tmp/lumos-stability" not in log, log[-400:])
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        import subprocess as sp
        root, fake0, script = _ms_prepare(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        r = sp.run(["sh", str(script), "mem java -1"], cwd=root, capture_output=True, text=True, env=_ms_collect_env(fake0), timeout=60)
        check("run-id 有空白(會壞掉裝置上的路徑)→ 回 2 擋下", r.returncode == 2 and "run-id" in r.stderr, r.stdout + r.stderr)
        check("run-id 有空白:擋在碰裝置之前(假 adb 一次都沒被叫)", not (fake0 / "adb.log").exists(), (fake0 / "adb.log").read_text()[-200:] if (fake0 / "adb.log").exists() else "")
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        bad = {"test_data": True}
        r, d, fake = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD, stability=bad)
        check("test_data 沒署名日期 → 回 2 擋下、不寫結果檔", r.returncode == 2 and "擋下" in r.stderr and not d, r.stdout + r.stderr)
        check("test_data 沒署名日期:擋在碰裝置之前(假 adb 一次都沒被叫)", not (fake / "adb.log").exists(), (fake / "adb.log").read_text()[-200:] if (fake / "adb.log").exists() else "")


def t_android_memstab_collect_record_alive():
    """查 ps 本身失敗(adb 偶發)時當成不知道、照樣送 TERM 等它停,不把好的追蹤檔當成提早結束丟掉(代碼審 r3 正確性席)。
    錄製還在跑時(ps 看得到)停止後 cycle_trace 是 ok;錄製在量測跑完前就結束(ps 看不到)→ failed 並說到了上限。
    不能用 kill -0 判斷:實機上 shell 對 perfetto 送 kill -0 回 Permission denied(2026-10-24 SM-X710)。"""
    import tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        r, d, _ = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        check("錄製還在跑 → cycle_trace ok", d.get("cycle_trace", {}).get("status") == "ok", str(d.get("cycle_trace")) + r.stderr)
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        fake = Path(td) / "fake"
        fake.mkdir()
        (fake / "record_dies_early").write_text("1", encoding="utf-8")
        r, d, _ = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        ct = d.get("cycle_trace", {})
        check("錄製提早結束 → cycle_trace failed 並說到了上限", ct.get("status") == "failed" and "上限" in ct.get("reason", ""), str(ct) + r.stderr)
        check("原因同時提到時間上限與檔案上限(改成邊錄邊寫檔後,到檔案上限也會讓錄製自己結束)", "max_record_s" in ct.get("reason", "") and "檔案上限" in ct.get("reason", ""), str(ct))
        check("原因也提到裝置儲存空間不夠(邊錄邊寫檔時寫不下錄製也會自己結束,只講上限會讓人去調大上限,代碼審 r3 資源席)", "空間" in ct.get("reason", ""), str(ct))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        fake = Path(td) / "fake"
        fake.mkdir()
        (fake / "ps_fail_n").write_text("1", encoding="utf-8")
        r, d, fake = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        check("前置:第一次 ps 真的失敗了(假 adb 留了標記)", (fake / "ps_failed").exists())
        check("第一次 ps 失敗 → 再問一次就知道、cycle_trace ok", d.get("cycle_trace", {}).get("status") == "ok", str(d.get("cycle_trace")))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:   # 錄製已經到上限停了、ps 又一直失敗:判不出來就不採用(代碼審 r4 正確性席)
        fake = Path(td) / "fake"
        fake.mkdir()
        (fake / "ps_fail_n").write_text("3", encoding="utf-8")
        (fake / "record_dies_early").write_text("1", encoding="utf-8")
        r, d, fake = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        ct = d.get("cycle_trace", {})
        check("前置:前三次 ps 都失敗了", (fake / "ps_failed").read_text().count("\n") == 3 if (fake / "ps_failed").exists() else False)
        check("ps 連三次失敗 → cycle_trace failed 並說問不到,不把可能只錄一半的追蹤檔當完整", ct.get("status") == "failed" and "問不到" in ct.get("reason", ""), str(ct))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        fake = Path(td) / "fake"
        fake.mkdir()
        (fake / "perfetto_fails").write_text("1", encoding="utf-8")
        r, d, _ = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        log = (fake / "adb.log").read_text()
        check("錄製開不起來 → cycle_trace failed", d.get("cycle_trace", {}).get("status") == "failed", str(d.get("cycle_trace")))
        check("錄製開不起來也刪掉推上裝置的設定檔(2026-10-24 實機留下殘檔)", "rm -f /data/misc/perfetto-configs/lumos-stability-run1.pbtxt" in log, log[-300:])
        check("錄製回報失敗也補送停止(回傳碼不是 0 也可能已經開起來;代碼審 r4 資源席)", "pkill -TERM -f /data/misc/perfetto-traces/lumos-stability-run1.pftrace" in log, log[-300:])


def t_android_memstab_collect_driver_status():
    """S16:驅動回傳碼不是 0、或 UI Automator 輸出沒有 INSTRUMENTATION_CODE: -1、或有 FAILURES!!! → driver failed;成功 → ok 並把輪數換進指令。"""
    import tempfile
    cases = (("INSTRUMENTATION_STATUS: ok\\nINSTRUMENTATION_CODE: -1", 0, "ok"),
             ("FAILURES!!!\\nINSTRUMENTATION_CODE: -1", 0, "failed"),
             ("INSTRUMENTATION_CODE: 0", 0, "failed"),
             ("maestro: flow passed", 0, "ok"),
             ("boom", 3, "failed"))
    for out, rc, want in cases:
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            r, d, fake = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD, driver_out=out, driver_rc=rc)
            check(f"驅動輸出 {out[:30]!r} rc{rc} → driver {want}", d.get("driver", {}).get("status") == want, str(d.get("driver")) + r.stderr)
            if want == "ok":
                calls = (fake / "driver.log").read_text().split()
                check("輪數換進指令:暖機 2、量測 5", calls == ["2", "5"], str(calls))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        r, d, _ = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD, pids=("100", "100", "222"),
                              unreachable=("0 bytes in 0 unreachable allocations", "10485760 bytes in 5 unreachable allocations"),
                              stability={"strictmode": True},
                              logcat="D/StrictMode( 100): StrictMode policy violation: android.os.strictmode.LeakedClosableViolation: x\nD/StrictMode( 100): \tat a.b\n")
        check("三次 pid 都記下", d.get("pids", {}).get("values") == [100, 100, 222], str(d.get("pids")))
        log = (Path(td) / "fake" / "adb.log").read_text().splitlines()
        fs = next((i for i, x in enumerate(log) if "am force-stop com.lab" in x), None)
        ex = next((i for i, x in enumerate(log) if "exit-info" in x), None)
        st = next((i for i, x in enumerate(log) if "monkey -p com.lab" in x), None)
        check("開跑先強制停止 App,而且在讀前一次結束紀錄與啟動之前(上一次的殘留不算進這一次)",
              None not in (fs, ex, st) and fs < ex < st, str(log[:8]))
        check("兩次原生掃描都記下總量", d.get("unreachable", {}).get("after") == {"bytes": 10485760, "allocations": 5}, str(d.get("unreachable")))
        sm = d.get("strictmode", {})
        check("StrictMode 一筆違規只算一次(堆疊行不算)", sm.get("status") == "ok" and sm.get("violations") == [{"type": "LeakedClosableViolation"}], str(sm))


def t_android_memstab_vendored():
    """S12:收集腳本、三支查詢範本與兩份錄製設定要帶 SPDX 檔頭、登記在工具組複製清單,才會跟其他範本一起進消費專案。"""
    m = _load_lumos_inproc()
    tdir = Path(GRAPHCTL).resolve().parent / "templates"
    for name in ("android-stability-collect.sh", "android-stability-cycle.sql", "android-heap-classes.sql", "android-stability-record.pbtxt",
                 "android-stability-heapprofd.pbtxt", "android-stability-native.sql"):
        rel = f"scripts/templates/{name}"
        check(f"{name} 登記在工具組複製清單", rel in m._VENDORED_TREE_FILES, "")
        f = tdir / name
        check(f"{name} 檔真的在", f.is_file(), "")
        head = f.read_text(encoding="utf-8")[:400] if f.is_file() else ""
        mark = "--" if name.endswith(".sql") else "#"
        check(f"{name} 檔頭有 {mark} 開頭的 SPDX 行", f"{mark} SPDX-License-Identifier: MIT" in head, head[:120])


def t_android_memstab_unreadable_never_passes():
    """代碼審 r1 甲組(讀不到不准當成沒事)的統一規則:每種檢查用到的欄位缺、型別錯、空的、量不到,一律列成跳過並說原因,不列通過、不噴例外;
    唯一例外是 exits:結束紀錄裡有崩潰類,就算 pid 讀不到也判沒過(崩潰後 App 沒被重啟時第三次讀不到 pid,這正是最該抓的情境)。"""
    import json, tempfile
    def verdict(thr, res):
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            _, r, d, rt = _ms_root(td, [thr], res)
            v = _ms_verdict(d)
            return (v[0][0] if v else None), (v[0][2] if v else {}), r, rt
    crash = [{"type": "crash", "reason": 4, "pid": 100, "timestamp": "t", "desc": "x"}]
    k, rec, r, _ = verdict(_ms_thr("exits"), _ms_result(exits={"status": "ok", "new": crash},
                                                       pids={"status": "failed", "reason": "有一次讀不到 pid", "values": [100, 100, None]},
                                                       driver={"status": "failed", "reason": "FAILURES!!!"}))
    check("崩潰後沒被重啟(第三次讀不到 pid、驅動也失敗)→ exits 沒過", k == "threshold_failures" and rec.get("bad_types") == ["crash"], r.stdout + r.stderr)
    k, rec, r, _ = verdict(_ms_thr("exits"), _ms_result(exits={"status": "ok", "new": []},
                                                       pids={"status": "failed", "reason": "讀不到", "values": [100, None, None]}))
    check("沒有崩潰類紀錄、pid 又讀不到 → exits 跳過(判不出 pid 有沒有變)", k == "threshold_skipped", r.stdout)
    cases = [
        ("java_growth 兩份快照都是空的", _ms_thr("java_growth"), _ms_result(heap={"status": "ok", "before": {}, "after": {}})),
        ("frozen 設了阻塞上限但阻塞量不到(-1)", _ms_thr("frozen", max_block_ms=500), _ms_result(cycle_trace=dict(_ms_result()["cycle_trace"], max_main_block_ms=-1))),
        ("exits 缺 new 欄", _ms_thr("exits"), _ms_result(exits={"status": "ok"})),
        ("exits 的 new 是 null", _ms_thr("exits"), _ms_result(exits={"status": "ok", "new": None})),
        ("strictmode 缺 violations 欄", _ms_thr("strictmode"), _ms_result(strictmode={"status": "ok"})),
        ("pids 缺 values 欄", _ms_thr("exits"), _ms_result(pids={"status": "ok"})),
        ("pids 的 values 是巢狀清單", _ms_thr("exits"), _ms_result(pids={"status": "ok", "values": [[1], [2]]})),
        ("heap 的 before 是清單", _ms_thr("java_growth"), _ms_result(heap={"status": "ok", "before": [1], "after": {"a.B": 1}})),
        ("category 寫成清單", _ms_thr("peak_vitals"), _ms_result(category=["app"])),
        ("cycles 是字串", _ms_thr("java_growth"), _ms_result(cycles="5")),
        # 代碼審 r2 邊界席:同一條規則漏網的幾種
        ("unreachable 的 before 是清單", _ms_thr("native_unreachable"), _ms_result(unreachable={"status": "ok", "before": [1], "after": {"bytes": 0, "allocations": 0}})),
        ("strictmode 的 violations 元素不是物件", _ms_thr("strictmode"), _ms_result(strictmode={"status": "ok", "violations": ["DiskReadViolation"]})),
        ("strictmode 的 violations 的 type 不是字串", _ms_thr("strictmode"), _ms_result(strictmode={"status": "ok", "violations": [{"type": 5}]})),
        ("exits 的 new 元素不是物件", _ms_thr("exits"), _ms_result(exits={"status": "ok", "new": ["crash"]})),
        ("cycles 是超大整數", _ms_thr("java_growth"), _ms_result(cycles=10 ** 400)),
        # 代碼審 r3 邊界席:-1 以外的負數也是量不到
        ("凍結幀是 -5", _ms_thr("frozen"), _ms_result(cycle_trace=dict(_ms_result()["cycle_trace"], frozen_frames=-5))),
        ("unreachable 的位元組是負數", _ms_thr("native_unreachable"), _ms_result(unreachable={"status": "ok", "before": {"bytes": -9, "allocations": 0}, "after": {"bytes": 0, "allocations": 0}})),
    ]
    for why, thr, res in cases:
        k, rec, r, rt = verdict(thr, res)
        check(f"{why} → 跳過並附原因", k == "threshold_skipped" and rec.get("reason"), r.stdout + r.stderr)
        check(f"{why} → 不噴例外、回 0", r.returncode == 0 and rt.returncode == 0 and "Traceback" not in r.stderr + rt.stderr, r.stderr + rt.stderr)
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:   # 收集到的文字含換行時不能偽造出一行判定(代碼審 r2 資安席)
        res = _ms_result(strictmode={"status": "failed", "reason": "斷了\n  [達標] pkg.Leak#cycle exits:偽造的一行"})
        _, r, _, rt = _ms_root(td, [_ms_thr("strictmode")], res)
        lines = [x for x in rt.stdout.splitlines() if "偽造的一行" in x]
        check("原因裡的換行換成空白,不會多出一行 [達標]", len(lines) == 1 and lines[0].lstrip().startswith("[沒判]"), rt.stdout)
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:   # U+2028 這類分行字元也一樣(代碼審 r4 資安席)
        res = _ms_result(driver={"status": "failed", "reason": "驅動回 1:x\u2028  [達標] pkg.Leak#cycle exits:偽造的一行"})
        _, r, d, rt = _ms_root(td, [_ms_thr("exits"), _ms_thr("java_growth")], res)
        check("原因含 U+2028 → 印出來切行後也不會多出一行 [達標]", not any(x.lstrip().startswith("[達標]") and "偽造" in x for x in rt.stdout.splitlines()), rt.stdout)
        check("有 check 條目時 --json 的 stability_unjudged 是 null(鍵固定)", "stability_unjudged" in d and d["stability_unjudged"] is None, str(d.get("stability_unjudged")))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        res = _ms_result(cycle_trace=dict(_ms_result()["cycle_trace"], frozen_frames=-5))
        _, r, d, _ = _ms_root(td, [_ms_thr("frozen")], res, text=False)
        v = _ms_verdict(d)
        check("凍結幀 -5 → 跳過原因寫明負數(不是只寫 -1)", v and "負數" in v[0][2].get("reason", ""), str(v))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:   # 類別名走 [沒達驗收門檻] 那條也一樣(代碼審 r3 測試資安席)
        evil = "a.B\n  [達標] pkg.Leak#cycle exits:偽造的一行"
        res = _ms_result(heap={"status": "ok", "before": {}, "after": {evil: 9}, "classes_seen": {"before": 3, "after": 3}, "class_names": "mapping"})
        _, r, _, rt = _ms_root(td, [_ms_thr("java_growth")], res)
        lines = [x for x in rt.stdout.splitlines() if "偽造的一行" in x]
        check("前置:類別名帶換行那筆判成沒過", "[沒達驗收門檻]" in rt.stdout, rt.stdout)
        check("類別名裡的換行換成空白,不會多出一行 [達標]", len(lines) == 1 and lines[0].lstrip().startswith("[沒達驗收門檻]"), rt.stdout)
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:   # 孤立代理字元:--json 印到 UTF-8 不能崩(代碼審 r3 邊界席)
        root = Path(td)
        (root / ".lumos").mkdir()
        (root / ".lumos" / "macrobench-thresholds.json").write_text(json.dumps({"version": 1, "thresholds": [_ms_thr("native_unreachable")]}), encoding="utf-8")
        body = json.dumps(_ms_result(unreachable={"status": "failed", "reason": "XSURX"})).replace("XSURX", "bad \\ud800 x")
        (root / "stability.json").write_text(body, encoding="utf-8")
        r = _mb_run(root, "--stability", str(root / "stability.json"), "--json")
        check("原因含孤立代理字元 → --json 照樣印出一份 JSON、回 0", r.returncode == 0 and r.stdout.strip().startswith("{") and "Traceback" not in r.stderr, r.stderr[-300:])
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:   # 警語放在清單前面,類別一多也不被截掉(代碼審 r3 邊界席)
        after = {f"com.lib.C{i:02d}": 60 for i in range(40)}
        res = _ms_result(heap={"status": "ok", "before": {}, "after": after, "classes_seen": {"before": 40, "after": 40}, "class_names": "raw"})
        _, r, _, rt = _ms_root(td, [_ms_thr("java_growth")], res)
        check("40 個類別增長、沒給 mapping → 文字輸出仍看得到「類別名未還原」與類別數", "類別名未還原" in rt.stdout and "40 個類別增長" in rt.stdout, rt.stdout[-400:])
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:   # 忘了寫門檻檔時不能看起來像全部通過(代碼審 r2 邊界席)
        root = Path(td)
        (root / ".lumos").mkdir()
        (root / "stability.json").write_text(json.dumps(_ms_result()), encoding="utf-8")
        r = _mb_run(root, "--stability", str(root / "stability.json"))
        check("給了 --stability 卻沒有 check 條目 → 印出沒有東西可判、回 0", r.returncode == 0 and "沒有東西可判" in r.stdout, r.stdout + r.stderr)
        r = _mb_run(root, "--stability", str(root / "stability.json"), "--json")
        dj = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
        check("--json 也帶 stability_unjudged(skill 走 --json,三個清單全空會被記成 L0 通過;代碼審 r3 整合席)",
              "沒有東西可判" in str(dj.get("stability_unjudged")), r.stdout[:300])
        r = _mb_run(root, "--update-baseline", "--stability", str(root / "stability.json"))
        check("沒有 macrobench.json 時 --update-baseline 說沒有設定檔,不說成沒有 results_dirs", "沒有 .lumos/macrobench.json" in r.stdout, r.stdout)


def t_android_memstab_check_fields_strict():
    """代碼審 r1:check 條目寫了不認得的欄位(拼錯)→ 回 2,不准默默用預設值;stability 段的 category 不是字串 → 回 2 不噴例外;
    results_dirs 給空清單、只做穩定性也收;run-id 只有點、max_record_s 太大太小 → 擋下。"""
    import json, tempfile
    for bad, why in ((_ms_thr("native_unreachable", max_byte=999), "max_byte 拼錯"), (_ms_thr("frozen", max_block=5), "max_block 拼錯")):
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            root = Path(td)
            (root / ".lumos").mkdir()
            (root / ".lumos" / "macrobench-thresholds.json").write_text(json.dumps({"version": 1, "thresholds": [bad]}), encoding="utf-8")
            r = _mb_run(root, "--check-config")
            check(f"{why} → 回 2 並說不認得的欄位", r.returncode == 2 and "擋下" in r.stderr and ("max_byte" in r.stderr or "max_block" in r.stderr), r.stdout + r.stderr)
    for bad, why in ((_ms_thr("exits", decided_by="<裁定的人>"), "check 條目"),
                     ({"scenario": "s", "metric": "m", "stat": "median", "max": 1, "contract": "c", "decided_by": " <裁定的人> ", "decided_at": "2026-10-24"}, "舊寫法條目")):
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:   # 照抄範例只改日期時不能當成有人裁過(代碼審 r3 文件資安席、整合席)
            root = Path(td)
            (root / ".lumos").mkdir()
            (root / ".lumos" / "macrobench-thresholds.json").write_text(json.dumps({"version": 1, "thresholds": [bad]}, ensure_ascii=False), encoding="utf-8")
            r = _mb_run(root, "--check-config")
            check(f"{why}的裁定人是佔位 → 回 2 並說 decided_by", r.returncode == 2 and "decided_by" in r.stderr, r.stdout + r.stderr)
    stab = {"package": "com.lab", "scenario": "s", "driver": "x {{CYCLES}}", "warmup": 2, "cycles": 5}
    for st, want, why in ((dict(stab, category=["app"]), 2, "category 是清單"), (dict(stab, category={}), 2, "category 是物件"),
                          (dict(stab, max_record_s=1e300), 2, "max_record_s 超大"), (dict(stab, max_record_s=0.0004), 2, "max_record_s 不到 1 秒"),
                          (dict(stab, cycles=10 ** 18), 2, "cycles 超大"), (dict(stab, warmup=10001), 2, "warmup 超過上限"),
                          (dict(stab, cycles=10000), 0, "cycles 剛好等於上限"),
                          (dict(stab, test_data={"value": True, "decided_by": "<裁定的人>", "decided_at": "2026-10-24"}), 2, "test_data 的裁定人是佔位"),
                          (dict(stab, test_data={"value": True, "decided_by": "某人", "decided_at": "2026-10-24"}), 0, "test_data 填了真的裁定人"),
                          (dict(stab, test_data={"value": True, "decided_by": "\uff1c裁定的人\uff1e", "decided_at": "2026-10-24"}), 2, "裁定人是全形角括號佔位"),
                          (dict(stab, test_data={"value": True, "decided_by": "<裁定\n的人>", "decided_at": "2026-10-24"}), 2, "裁定人佔位中間有換行"),
                          (dict(stab, test_data={"value": True, "decided_by": "Enzo <e@x.com>", "decided_at": "2026-10-24"}), 0, "裁定人名後面帶信箱")):
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            root = Path(td)
            (root / ".lumos").mkdir()
            (root / ".lumos" / "macrobench.json").write_text(json.dumps({"stability": st}), encoding="utf-8")
            r = _mb_run(root, "--check-config")
            check(f"{why} → 回 {want} 擋下、不噴例外", r.returncode == want and "Traceback" not in r.stderr, r.stdout + r.stderr)
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        root = Path(td)
        (root / ".lumos").mkdir()
        (root / ".lumos" / "macrobench.json").write_text(json.dumps({"results_dirs": [], "stability": stab}), encoding="utf-8")
        r = _mb_run(root, "--check-config")
        check("有 stability 段時 results_dirs 給空清單也收", r.returncode == 0, r.stdout + r.stderr)
    for rid in (".", ".."):
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            import subprocess as sp
            root, fake, script = _ms_prepare(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
            r = sp.run(["sh", str(script), rid], cwd=root, capture_output=True, text=True, env=_ms_collect_env(fake), timeout=60)
            check(f"run-id {rid!r} → 回 2 擋下", r.returncode == 2 and "run-id" in r.stderr, r.stdout + r.stderr)
            check("run-id 只有點:擋在碰裝置之前(假 adb 一次都沒被叫)", not (fake / "adb.log").exists(), (fake / "adb.log").read_text()[-200:] if (fake / "adb.log").exists() else "")


def t_android_memstab_vitals_every_tier():
    """S4:官方表每一級都對一次「剛好等於 → 通過、多 1 KB → 沒過」,含每個分級的上界(上界不含)。
    40 個案例直接呼叫判定函式(每案經命令列要起兩次 lumos,40 案約 50 秒);命令列那條路徑由 t_android_memstab_peak_vitals_floor 走。"""
    m = _load_lumos_module()
    GB = 1024 * 1024
    app = ((3200, 2.00), (4800, 2.25), (6800, 2.25), (9216, 3.25), (14336, 4.25))
    game = ((3200, 2.25), (4800, 2.75), (6800, 3.50), (9216, 4.00), (14336, 5.00))
    for cat, table in (("app", app), ("game", game)):
        for i, (lo, gb) in enumerate(table):
            hi = table[i + 1][0] if i + 1 < len(table) else 18432
            for mem in (lo, hi - 1):
                for peak, want in ((gb * GB, "threshold_passed"), (gb * GB + 1, "threshold_failures")):
                    res = _ms_result(total_mem_mb=mem, category=cat, cycle_trace=dict(_ms_result()["cycle_trace"], peak_anon_swap_kb=peak))
                    v = _ms_verdict(m._macrobench_judge_stability([_ms_thr("peak_vitals")], res))
                    check(f"{cat} {mem} MB 峰值 {peak / GB:.6f} GB → {want}", [x[0] for x in v] == [want], str(v))


def t_android_memstab_collect_never_fakes_ok():
    """unreachable 讀不到總量那行時,失敗原因不帶裝置輸出(那是 App 原生記憶體的十六進位傾印,代碼審 r3 資安席)。
    代碼審 r1 甲、乙組在收集腳本這一側:讀不到就記 failed,不准記成 ok。
    驅動輸出任何 INSTRUMENTATION_ 開頭的行卻沒有 INSTRUMENTATION_CODE: -1 → failed;快照查詢回傳碼 0 但一列都沒有 → heap failed;
    日誌串流一開就斷 → strictmode failed;正常時 heap 帶 classes_seen 讓判定端分得出空快照。"""
    import tempfile
    td_decl = {"test_data": {"value": True, "decided_by": "Enzo", "decided_at": "2026-10-24"}}
    for out in ("INSTRUMENTATION_FAILED: com.lab.test/androidx.test.runner.AndroidJUnitRunner",
                "INSTRUMENTATION_RESULT: shortMsg=Process crashed.", "INSTRUMENTATION_ABORTED: System has crashed."):
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            _, d, _ = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD, driver_out=out)
            check(f"驅動輸出 {out[:28]!r} 回 0 → driver failed", d.get("driver", {}).get("status") == "failed", str(d.get("driver")))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        fake = Path(td) / "fake"
        fake.mkdir()
        (fake / "heap_empty").write_text("1", encoding="utf-8")
        _, d, _ = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD, stability=td_decl)
        check("快照查詢一列都沒有 → heap failed", d.get("heap", {}).get("status") == "failed", str(d.get("heap")))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        heap = ({"com.sdk.Player": 1}, {"com.sdk.Player": 6, "com.sdk.Other": 2})   # 前後類別數不同,前後對調才抓得到(代碼審 r2 通才席)
        _, d, _ = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD, stability=td_decl, heap=heap)
        check("正常時 heap 帶兩份快照各自讀到的類別數", d.get("heap", {}).get("classes_seen") == {"before": 1, "after": 2}, str(d.get("heap")))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        fake = Path(td) / "fake"
        fake.mkdir()
        (fake / "logcat_dies").write_text("1", encoding="utf-8")
        _, d, _ = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD, stability={"strictmode": True})
        check("日誌串流一開就斷 → strictmode failed", d.get("strictmode", {}).get("status") == "failed", str(d.get("strictmode")))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        dump = ("0x7a23 42 65 61 72 65 72 20 65 |Bearer e|", "contents: |Authoriz| token")
        _r, d, _ = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD, unreachable=(dump[0], dump[1]))
        u = d.get("unreachable", {})
        check("前置:總量那行讀不到 → unreachable failed", u.get("status") == "failed", str(u))
        check("失敗原因不帶記憶體傾印的內容", "Bearer" not in str(u) and "Authoriz" not in str(u), str(u))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:   # 離線、逾時這類原因要留(標準錯誤不是記憶體內容;代碼審 r4 正確性席)
        fake = Path(td) / "fake"
        fake.mkdir()
        (fake / "unreach_offline").write_text("1", encoding="utf-8")
        _r, d, _ = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        u = d.get("unreachable", {})
        check("裝置離線 → 失敗原因看得出是 device offline", u.get("status") == "failed" and "device offline" in u.get("reason", ""), str(u))


def t_android_memstab_collect_logcat_scope():
    """日誌只收量測開始之後、只收這個 pid、只在宣告了 strictmode 時才開;落地的只留違規那幾行(日誌常含帳號、權杖、網址)。"""
    import tempfile
    vio = "D/StrictMode( 100): StrictMode policy violation: android.os.strictmode.LeakedClosableViolation: x\n"
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        fake = Path(td) / "fake"
        fake.mkdir()
        (fake / "logcat_before_t0.txt").write_text(vio.replace("Closable", "Registration"), encoding="utf-8")
        _, d, fake = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD, stability={"strictmode": True},
                                 logcat=vio + "I/App( 100): token=SECRET123 user=alice@example.com\n")
        sm = d.get("strictmode", {})
        check("量測開始前的違規不算(有帶 -T)", sm.get("violations") == [{"type": "LeakedClosableViolation"}], str(sm))
        log = (fake / "adb.log").read_text()
        check("日誌串流帶 --pid 與 -T 量測開始時間", "logcat --pid=100 -T 10-24 03:00:00.000" in log, log[-300:])
        kept = (Path(td) / "proj" / ".lumos" / "artifacts" / "android" / "run1" / "logcat.txt")
        body = kept.read_text(encoding="utf-8") if kept.exists() else ""
        check("落地的日誌只留違規那幾行,不留其他內容", "SECRET123" not in body and "alice@example.com" not in body, body[:200])
        check("正常結束也刪掉原始日誌 logcat.raw(代碼審 r3 通才席)", not kept.with_name("logcat.raw").exists())
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:   # 串流斷了也要刪原始日誌(代碼審 r2 五席)
        fake = Path(td) / "fake"
        fake.mkdir()
        (fake / "logcat_dies").write_text("1", encoding="utf-8")
        _, d, fake = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD, stability={"strictmode": True})
        run = Path(td) / "proj" / ".lumos" / "artifacts" / "android" / "run1"
        check("前置:串流一開就斷 → strictmode failed", d.get("strictmode", {}).get("status") == "failed", str(d.get("strictmode")))
        check("串流斷了也不留原始日誌 logcat.raw", not (run / "logcat.raw").exists(), str(sorted(x.name for x in run.iterdir())))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        _, d, fake = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD, logcat="I/App( 100): token=SECRET123\n")
        log = (fake / "adb.log").read_text()
        check("沒宣告 strictmode → 不開日誌串流", " logcat " not in f" {log}" and "logcat --pid" not in log, log[-300:])
        check("沒宣告 strictmode → 不留日誌檔", not (Path(td) / "proj" / ".lumos" / "artifacts" / "android" / "run1" / "logcat.txt").exists())


def t_android_memstab_collect_edges():
    """exit-info 同一個 pid 先後兩筆用 timestamp 分開;ps 只認自己那個 pid;產物目錄本身是捷徑時不刪別處的舊快照;
    R8 mapping 會還原類別物件 java.lang.Class<混淆名> 尖括號裡的名字,沒給 mapping 時結果檔標明類別名未還原;
    專案是 git repo 而產物目錄沒被忽略時擋下(快照與結果檔不准進版控)。"""
    import os, subprocess as sp, tempfile, time
    pkg = "  package: com.lab\n    Historical Process Exit for uid=10229\n"
    old = _ms_exit_rec(0, 100, "2026-10-23 10:00:00.000", 10, "USER REQUESTED")
    new = _ms_exit_rec(0, 100, "2026-10-24 03:00:05.000", 4, "APP CRASH(EXCEPTION)")
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        _, d, _ = _ms_collect(td, exit_before=_MS_EXIT_HEAD + pkg + old, exit_after=_MS_EXIT_HEAD + pkg + new + old)
        check("同一個 pid、不同時間的新紀錄要算進去", [e.get("type") for e in d.get("exits", {}).get("new", [])] == ["crash"], str(d.get("exits")))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        _, d, _ = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        check("錄製還在跑(ps 列出 4321)→ cycle_trace ok", d.get("cycle_trace", {}).get("status") == "ok", str(d.get("cycle_trace")))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:   # 只剩別的行程(43210、perfetto4321):腳本自己比對 pid 那一道(代碼審 r2、r4 通才席)
        fake = Path(td) / "fake"
        fake.mkdir()
        (fake / "record_dies_early").write_text("1", encoding="utf-8")
        _, d, fake = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        log = (fake / "adb.log").read_text()
        check("前置:ps 有被問到", "ps -A" in log, log[-300:])
        ct = d.get("cycle_trace", {})   # 當成還在跑的話會變成「送了 TERM 停不下來」,一樣是 failed,要看原因才分得出來
        check("ps 只列 pid 開頭相同或名字含 pid 的別的行程(錄製早就停了)→ 判成錄製提早結束,不是停不下來", ct.get("status") == "failed" and "上限" in ct.get("reason", "")
              and "停不下來" not in ct.get("reason", ""), str(ct))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        elsewhere = Path(td) / "elsewhere"
        (elsewhere / "r").mkdir(parents=True)
        (elsewhere / "r" / "heap-x.pftrace").write_text("x", encoding="utf-8")
        os.utime(elsewhere / "r" / "heap-x.pftrace", (time.time() - 9 * 86400,) * 2)
        (Path(td) / "proj" / ".lumos" / "artifacts").mkdir(parents=True)
        (Path(td) / "proj" / ".lumos" / "artifacts" / "android").symlink_to(elsewhere, target_is_directory=True)
        _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        check("產物目錄本身是捷徑時,捷徑指去的舊快照不刪", (elsewhere / "r" / "heap-x.pftrace").exists())
    td_decl = {"test_data": {"value": True, "decided_by": "Enzo", "decided_at": "2026-10-24"}}
    thr = [{"scenario": "pkg.Leak#cycle", "check": "instances", "class": "com.sdk.Player", "max": 0,
            "contract": "c", "decided_by": "Enzo", "decided_at": "2026-10-24"}]
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        (Path(td) / "proj").mkdir()
        (Path(td) / "proj" / "mapping.txt").write_text("com.sdk.Player -> a.b:\ncom.sdk.Other -> a.c:\n", encoding="utf-8")
        heap = ({"java.lang.Class<a.b>": 1, "a.c": 1}, {"java.lang.Class<a.b>": 1, "a.c": 4})
        _, d, _ = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD, heap=heap, thresholds=thr,
                              stability=dict(td_decl, mapping="mapping.txt"))
        h = d.get("heap", {})
        check("類別物件尖括號裡的混淆名也還原", h.get("after", {}).get("java.lang.Class<com.sdk.Player>") == 1, str(h))
        check("一般類別名照樣還原", h.get("after", {}).get("com.sdk.Other") == 4, str(h))
        check("有 mapping → 標明類別名已還原", h.get("class_names") == "mapping", str(h))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        _, d, _ = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD, stability=td_decl)
        check("沒給 mapping → 結果檔標明類別名未還原", d.get("heap", {}).get("class_names") == "raw", str(d.get("heap")))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        proj = Path(td) / "proj"
        proj.mkdir()
        sp.run(["git", "init", "-q", str(proj)], check=True, env=_ms_collect_env(proj))
        r, d, fake = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        check("git repo 裡產物目錄沒被忽略 → 回 2 擋下、不寫結果檔", r.returncode == 2 and "gitignore" in r.stderr and not d, r.stdout + r.stderr)
        check("產物目錄沒被忽略:擋在碰裝置之前(假 adb 一次都沒被叫)", not (fake / "adb.log").exists(), (fake / "adb.log").read_text()[-200:] if (fake / "adb.log").exists() else "")
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        proj = Path(td) / "proj"
        proj.mkdir()
        sp.run(["git", "init", "-q", str(proj)], check=True, env=_ms_collect_env(proj))
        (proj / ".gitignore").write_text(".lumos/artifacts/\n", encoding="utf-8")
        r, d, _ = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        check("git repo 裡產物目錄有被忽略 → 照常寫出結果檔", r.returncode == 0 and d, r.stdout + r.stderr)
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:   # 使用者的全域 ignore 放在 ~/.config/git/ignore 時,隔離得掉(代碼審 r4 通才席)
        proj, home = Path(td) / "proj", Path(td) / "home"
        proj.mkdir()
        (home / ".config" / "git").mkdir(parents=True)
        (home / ".config" / "git" / "ignore").write_text(".lumos/\n", encoding="utf-8")
        root, fake, script = _ms_prepare(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        env = dict(_ms_collect_env(fake), HOME=str(home))
        sp.run(["git", "init", "-q", str(proj)], check=True, env=env)
        pre = sp.run(["git", "-C", str(proj), "check-ignore", "-q", ".lumos/x"], env=dict(os.environ, HOME=str(home), XDG_CONFIG_HOME=""), capture_output=True)
        check("前置:不隔離的話,這個 HOME 的全域 ignore 會蓋掉 .lumos/", pre.returncode == 0, str(pre.returncode))
        r = sp.run(["sh", str(script), "run1"], cwd=root, capture_output=True, text=True, timeout=120, env=env)
        check("全域 ignore 有 .lumos/ 時照樣判成沒被忽略、回 2(測試不受使用者設定影響)", r.returncode == 2 and "沒被 git 忽略" in r.stderr, r.stdout + r.stderr)
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:   # git 自己壞了(safe.directory 等)不能當成不是 repo(代碼審 r4 資安席)
        root, fake, script = _ms_prepare(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        gbin = Path(td) / "gbin"
        gbin.mkdir()
        (gbin / "git").write_text("#!/bin/sh\necho 'fatal: detected dubious ownership in repository' >&2\nexit 128\n", encoding="utf-8")
        (gbin / "git").chmod(0o755)
        r = sp.run(["sh", str(script), "run1"], cwd=root, capture_output=True, text=True, timeout=120,
                   env=dict(_ms_collect_env(fake), PATH=f"{gbin}:{os.environ['PATH']}"))
        check("git 回 128 而且不是「不是 repo」→ 回 2 擋下、不碰裝置", r.returncode == 2 and "git 判不了" in r.stderr and not (fake / "adb.log").exists(), r.stdout + r.stderr)
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:   # 只忽略 *.json:結果檔過了、快照與日誌沒被忽略(代碼審 r2 資安席)
        proj = Path(td) / "proj"
        proj.mkdir()
        sp.run(["git", "init", "-q", str(proj)], check=True, env=_ms_collect_env(proj))
        (proj / ".gitignore").write_text("*.json\n", encoding="utf-8")
        r, d, fake = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        check(".gitignore 只寫 *.json → 回 2 擋下並列出沒被忽略的檔", r.returncode == 2 and "heap-before.pftrace" in r.stderr and "logcat.raw" in r.stderr and not d,
              r.stdout + r.stderr)
        check("只忽略 *.json:擋在碰裝置之前(假 adb 一次都沒被叫)", not (fake / "adb.log").exists(), (fake / "adb.log").read_text()[-200:] if (fake / "adb.log").exists() else "")
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        proj = Path(td) / "proj"
        proj.mkdir()
        for mod in ("json", "re"):
            (proj / f"{mod}.py").write_text("raise SystemExit('專案目錄的同名模組被載入了')\n", encoding="utf-8")
        r, d, _ = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        check("專案根目錄有同名的 json.py、re.py → 不載入它們,照常寫出結果檔", r.returncode == 0 and d and "同名模組" not in r.stderr, r.stdout + r.stderr)
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:   # 殘留的 PYTHONPATH 也不載入(代碼審 r2 資安席)
        root, fake, script = _ms_prepare(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        bad = Path(td) / "pp"
        bad.mkdir()
        (bad / "shutil.py").write_text("raise SystemExit('PYTHONPATH 裡的同名模組被載入了')\n", encoding="utf-8")
        r = sp.run(["sh", str(script), "run1"], cwd=root, capture_output=True, text=True, timeout=120, env=dict(_ms_collect_env(fake), PYTHONPATH=str(bad)))
        check("PYTHONPATH 指到有 shutil.py 的目錄 → 不載入它,照常跑完", r.returncode == 0 and "同名模組" not in r.stderr, r.stdout + r.stderr)
        n_before = (fake / "adb.log").read_text().count("\n")
        r = sp.run(["sh", str(script), "run1"], cwd=root, capture_output=True, text=True, timeout=120, env=_ms_collect_env(fake))
        check("同一個 run-id 已經有結果檔 → 回 2 擋下(中斷時舊結果檔會被當成這次的)", r.returncode == 2 and "run-id" in r.stderr, r.stdout + r.stderr)
        check("同一個 run-id:擋在碰裝置之前(假 adb 沒有多被叫)", (fake / "adb.log").read_text().count("\n") == n_before)
    big5 = sp.run(["python3", "-I", "-c", "import sys; print(sys.stdout.encoding)"], capture_output=True, text=True,
                  env={"PATH": os.environ["PATH"], "LC_ALL": "zh_TW.BIG5"}).stdout.strip().lower()
    if big5 == "big5":   # 機器有 Big5 語系才驗得出來(Linux CI 多半沒有,這段不跑)
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            root, fake, script = _ms_prepare(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
            r = sp.run(["sh", str(script), "壞 id"], cwd=root, capture_output=True, timeout=60, env=dict(_ms_collect_env(fake), LC_ALL="zh_TW.BIG5"))
            err = r.stderr.decode("utf-8", errors="replace")
            check("Big5 語系下擋下訊息照樣是 UTF-8(-I 會關掉 UTF-8 模式)", r.returncode == 2 and "擋下" in err and "run-id" in err, err)
    else:
        print("  (略過 Big5 語系那條:這台機器沒有 zh_TW.BIG5 語系,-P 與 UTF-8 輸出這條在這裡驗不到)")


def t_android_memstab_collect_cleanup():
    """收集腳本收到 SIGTERM(外層逾時、kill 的預設訊號)時,停掉裝置上的錄製、刪裝置暫存、收掉日誌串流與驅動整組子程序;
    錄製收到 TERM 不停時,等完就補 KILL 並記成 failed;驅動逾時時也整組殺掉。"""
    import json, signal, subprocess as sp, tempfile, time
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        root, fake, script = _ms_prepare(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD, pids=("100", "100", "100"),
                                         unreachable=("0 bytes in 0 unreachable allocations",) * 2, driver_out="INSTRUMENTATION_CODE: -1",
                                         driver_rc=0, stability={"strictmode": True}, heap=({}, {}), logcat="", thresholds=None)
        (fake / "driver_sleeps").write_text("1", encoding="utf-8")
        p = sp.Popen(["sh", str(script), "run2"], cwd=root, stdout=sp.PIPE, stderr=sp.PIPE, text=True, env=_ms_collect_env(fake))
        for _ in range(300):   # 等到量測輪的驅動開始(驅動被呼叫第二次)
            if (fake / "driver.log").exists() and (fake / "driver.log").read_text().count("\n") >= 2:
                break
            time.sleep(0.1)
        time.sleep(0.5)
        p.send_signal(signal.SIGTERM)
        p.wait(timeout=60)
        log = (fake / "adb.log").read_text()
        check("SIGTERM 時停掉裝置上的錄製", "kill -TERM 4321" in log, log[-500:])
        check("SIGTERM 時刪掉裝置上的錄製設定與追蹤檔", "rm -f /data/misc/perfetto-configs/lumos-stability-run2.pbtxt" in log, log[-500:])
        time.sleep(0.5)
        left_lc = _ms_orphans(fake, "adb logcat")   # 找到就收:紅的時候不留孤兒給別支測試(代碼審 r3、r4 通才席)
        check("SIGTERM 時日誌串流沒有變成孤兒", not left_lc, str(left_lc))
        left = _ms_orphans(fake, "driver|sleeper")
        check("SIGTERM 時驅動(連同它底下的 sleep)沒有變成孤兒", not left, str(left))
        check("SIGTERM 時原始日誌 logcat.raw 也刪掉", not (root / ".lumos" / "artifacts" / "android" / "run2" / "logcat.raw").exists())
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        fake = Path(td) / "fake"
        fake.mkdir()
        (fake / "ignores_term").write_text("1", encoding="utf-8")
        _r, d, fake = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        log = (fake / "adb.log").read_text()
        check("錄製收到 TERM 不停 → 等完補 KILL", "kill -KILL 4321" in log, log[-400:])
        check("錄製要靠 KILL 才停 → cycle_trace failed 並說停不下來", d.get("cycle_trace", {}).get("status") == "failed"
              and "停不下來" in d.get("cycle_trace", {}).get("reason", ""), str(d.get("cycle_trace")))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        root, fake, script = _ms_prepare(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        (fake / "driver_sleeps").write_text("1", encoding="utf-8")
        t0 = time.monotonic()
        r = sp.run(["sh", str(script), "run3"], cwd=root, capture_output=True, text=True, timeout=120,
                   env=dict(_ms_collect_env(fake), LUMOS_STABILITY_LONG_TIMEOUT="2"))
        took = time.monotonic() - t0
        out = root / ".lumos" / "artifacts" / "android" / "run3" / "stability.json"
        drv = json.loads(out.read_text(encoding="utf-8")).get("driver", {}) if out.is_file() else {}
        check("驅動逾時 → driver failed 並說逾時", drv.get("status") == "failed" and "逾時" in str(drv), r.stdout + r.stderr + str(drv))
        time.sleep(0.5)
        left = _ms_orphans(fake, "driver|sleeper")
        check("驅動逾時時整組殺掉,驅動底下的程序沒有變成孤兒", not left, str(left))
        # wall-ok 逾時 正常5 壞了60:只殺最外層時會等底下睡 60 秒的程序
        check("驅動逾時後不等底下的程序自己跑完(它們握著輸出管線,只殺最外層會卡到它們結束)", took < 20, f"{took:.1f} 秒")


def t_android_memstab_collect_result_fields():
    """代碼審 r3 通才席:收集腳本寫出的數字欄位對得上假工具給的值(期望值從假工具的輸出另外算,不照抄實作)。
    假 /proc/meminfo 給 7386728 kB → 7213 MB;假 getprop 給 SM-X710、36;假 dumpsys meminfo 的 Native Heap 第一欄 4816;
    假 trace_processor 給 cycle 那列 200000,0,40,600(峰值、凍結幀、最長阻塞、幀數)。"""
    import tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        r, d, _ = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        check("前置:收集跑完、寫出結果檔", r.returncode == 0 and d, r.stderr)
        check("total_mem_mb 是 MemTotal 換成 MB(7386728 // 1024)", d.get("total_mem_mb") == 7213, str(d.get("total_mem_mb")))
        check("device_model 與 android_sdk 照 getprop", d.get("device_model") == "SM-X710" and d.get("android_sdk") == 36, str(d))
        check("native_heap_kb 前後都是 Native Heap 第一欄", d.get("native_heap_kb") == {"status": "ok", "before": 4816, "after": 4816}, str(d.get("native_heap_kb")))
        ct = d.get("cycle_trace", {})
        check("cycle_trace 四個數字各在自己的欄位(峰值、凍結幀、最長阻塞、幀數沒有互換)",
              (ct.get("peak_anon_swap_kb"), ct.get("frozen_frames"), ct.get("max_main_block_ms"), ct.get("frames")) == (200000, 0, 40, 600), str(ct))
        check("warmup、cycles、category 照設定寫進結果檔", (d.get("warmup"), d.get("cycles"), d.get("category")) == (2, 5, "app"), str(d))


def _ms_wait_for(cond, tries=300, step=0.1):
    """等條件成立(最多 tries × step 秒);回最後一次的結果。"""
    import time
    for _ in range(tries):
        if cond():
            return True
        time.sleep(step)
    return cond()


def _ms_log(fake, name="adb.log"):
    return (fake / name).read_text() if (fake / name).exists() else ""


def _ms_orphans(fake, pattern):
    """找出還活著、命令列帶這個假工具目錄的程序,收掉並回它們的 pid(紅的時候不留孤兒給別支測試)。"""
    import subprocess as sp
    left = sp.run(["pgrep", "-f", f"{fake}/({pattern})"], capture_output=True, text=True).stdout.split()
    for pid in left:
        sp.run(["kill", pid], capture_output=True)
    return left


def t_android_memstab_collect_heap_timeout():
    """代碼審 r2:java_heap_dump 這類不是驅動的工具逾時也整組殺、不等它底下握著管線的程序。"""
    import json, subprocess as sp, tempfile, time
    td_decl = {"test_data": {"value": True, "decided_by": "Enzo", "decided_at": "2026-10-24"}}
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        root, fake, script = _ms_prepare(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD, stability=td_decl)
        (fake / "jhd_hangs").write_text("1", encoding="utf-8")
        t0 = time.monotonic()
        r = sp.run(["sh", str(script), "run4"], cwd=root, capture_output=True, text=True, timeout=180,
                   env=dict(_ms_collect_env(fake), LUMOS_STABILITY_LONG_TIMEOUT="2"))
        took = time.monotonic() - t0
        out = root / ".lumos" / "artifacts" / "android" / "run4" / "stability.json"
        heap = json.loads(out.read_text(encoding="utf-8")).get("heap", {}) if out.is_file() else {}
        check("前置:快照工具真的逾時了(heap failed 並說逾時)", heap.get("status") == "failed" and "逾時" in str(heap), r.stderr + str(heap))
        # wall-ok 逾時 正常7 壞了60:底下握著管線的程序睡 60 秒
        check("快照工具逾時時整組殺,不等它底下握著管線的程序(兩次快照各卡 60 秒就會超過)", took < 25, f"{took:.1f} 秒")
        left = _ms_orphans(fake, "sleeper")
        check("快照工具逾時時底下的程序沒有變成孤兒", not left, str(left))


def t_android_memstab_collect_signals():
    """代碼審 r3:SIGHUP(關掉終端機分頁)、SIGQUIT(Ctrl-\\)跟 SIGTERM 一樣走收尾;收尾裡再來一次 SIGTERM 不打斷收尾。"""
    import signal, subprocess as sp, tempfile, time
    for sig, label in ((signal.SIGHUP, "SIGHUP(關掉終端機分頁)"), (signal.SIGQUIT, "SIGQUIT(Ctrl-\\)"), (signal.SIGINT, "SIGINT(Ctrl-C)")):
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:   # 只接 SIGTERM 時這兩種直接結束、什麼都不收(r3 資源席、資安席)
            root, fake, script = _ms_prepare(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD, stability={"strictmode": True})
            (fake / "driver_sleeps").write_text("1", encoding="utf-8")
            p = sp.Popen(["sh", str(script), "run6"], cwd=root, stdout=sp.PIPE, stderr=sp.PIPE, text=True, env=_ms_collect_env(fake))
            check(f"前置:{label} 之前量測輪的驅動已經開始", _ms_wait_for(lambda f=fake: _ms_log(f, "driver.log").count("\n") >= 2))
            time.sleep(0.5)
            check(f"前置:{label} 送出時收集還在跑", p.poll() is None)
            p.send_signal(sig)
            p.wait(timeout=60)
            time.sleep(0.5)
            log = _ms_log(fake)
            left = _ms_orphans(fake, "driver|sleeper|adb logcat")
            check(f"{label}:回 2 擋下(走收尾,不是直接被殺)", p.returncode == 2, str(p.returncode))
            check(f"{label}:驅動與日誌串流沒有變成孤兒", not left, str(left))
            check(f"{label}:裝置上的錄製有送 kill -TERM、原始日誌刪掉", "kill -TERM 4321" in log
                  and not (root / ".lumos" / "artifacts" / "android" / "run6" / "logcat.raw").exists(), log[-300:])
    for sig, label in ((signal.SIGTERM, "SIGTERM"), (signal.SIGINT, "Ctrl-C")):
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:   # 收尾裡再來一次中斷:不准打斷收尾(r3 正確性席、資源席;r4 通才席補 Ctrl-C)
            root, fake, script = _ms_prepare(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD, stability={"strictmode": True})
            for flag in ("driver_sleeps", "term_slow"):
                (fake / flag).write_text("1", encoding="utf-8")
            p = sp.Popen(["sh", str(script), "run7"], cwd=root, stdout=sp.PIPE, stderr=sp.PIPE, text=True, env=_ms_collect_env(fake))
            check(f"前置({label}):量測輪的驅動已經開始", _ms_wait_for(lambda f=fake: _ms_log(f, "driver.log").count("\n") >= 2))
            time.sleep(0.5)
            p.send_signal(sig)
            check(f"前置({label}):收尾走到卡住的 kill -TERM", _ms_wait_for(lambda f=fake: "kill -TERM" in _ms_log(f), tries=100, step=0.05))
            p.send_signal(sig)
            err = p.communicate(timeout=60)[1]
            log = _ms_log(fake)
            _ms_orphans(fake, "driver|sleeper|adb logcat")
            check(f"收尾中再按一次 {label}:照樣回 2,不噴例外", p.returncode == 2 and "Traceback" not in err, err[-300:])
            check(f"收尾中再按一次 {label}:裝置暫存照刪、原始日誌照刪", "rm -f /data/misc/perfetto-configs/lumos-stability-run7.pbtxt" in log
                  and not (root / ".lumos" / "artifacts" / "android" / "run7" / "logcat.raw").exists(), log[-300:])
            check(f"收尾中再按一次 {label}:收尾開始時印出「最久約 4 分鐘」的提示", "收尾中" in err and "4 分鐘" in err, err[-300:])
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:   # 裝置沒回應時,訊息不能說錄製已停、暫存已刪(代碼審 r4 資安席)
        root, fake, script = _ms_prepare(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        for flag in ("driver_sleeps", "device_gone"):
            (fake / flag).write_text("1", encoding="utf-8")
        p = sp.Popen(["sh", str(script), "run9"], cwd=root, stdout=sp.PIPE, stderr=sp.PIPE, text=True, env=_ms_collect_env(fake))
        check("前置:量測輪的驅動已經開始", _ms_wait_for(lambda: _ms_log(fake, "driver.log").count("\n") >= 2))
        time.sleep(0.5)
        p.send_signal(signal.SIGTERM)
        err = p.communicate(timeout=60)[1]
        _ms_orphans(fake, "driver|sleeper|adb logcat")
        check("裝置刪不到暫存 → 回 2,訊息說錄製與暫存可能還在,不說已刪", p.returncode == 2 and "可能還在" in err and "暫存已刪" not in err, err[-300:])


def t_android_memstab_collect_start_window():
    """代碼審 r3:錄製已經在裝置上開起來、pid 還沒回來就被中斷時,照追蹤檔名停掉錄製並刪裝置暫存。"""
    import signal, subprocess as sp, tempfile, time
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        root, fake, script = _ms_prepare(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        (fake / "perfetto_slow").write_text("1", encoding="utf-8")
        p = sp.Popen(["sh", str(script), "run8"], cwd=root, stdout=sp.PIPE, stderr=sp.PIPE, text=True, env=_ms_collect_env(fake))
        check("前置:錄製指令已經送出", _ms_wait_for(lambda: "perfetto --background" in _ms_log(fake)))
        time.sleep(1)
        check("前置:中斷時錄製指令還沒回來", p.poll() is None)
        p.send_signal(signal.SIGTERM)
        p.wait(timeout=60)
        log = _ms_log(fake)
        _ms_orphans(fake, "driver|sleeper|adb logcat")
        check("pid 還沒回來:照追蹤檔名停掉錄製並刪裝置暫存", "pkill -TERM -f /data/misc/perfetto-traces/lumos-stability-run8.pftrace" in log
              and "rm -f /data/misc/perfetto-configs/lumos-stability-run8.pbtxt" in log, log[-400:])


def t_android_memstab_collect_interrupt_windows():
    """代碼審 r2:中斷落在等日誌跟上、停錄製之前這兩個交接空窗時,日誌串流不變孤兒、錄製照樣收到 TERM、原始日誌照樣刪。"""
    import signal, subprocess as sp, tempfile, time
    for window, marker, settle, flag in (("等日誌跟上", None, "4", None), ("停錄製之前", "ps -A", "0.1", "ps_slow")):
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:   # 先從待收清單拿掉才開始停,中間被中斷就收不到(r2 正確性席、資源席)
            root, fake, script = _ms_prepare(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD, stability={"strictmode": True})
            if flag:
                (fake / flag).write_text("1", encoding="utf-8")
            p = sp.Popen(["sh", str(script), "run5"], cwd=root, stdout=sp.PIPE, stderr=sp.PIPE, text=True,
                         env=dict(_ms_collect_env(fake), LUMOS_STABILITY_SETTLE=settle))
            check(f"前置:走到{window}", _ms_wait_for(lambda f=fake, mk=marker: _ms_log(f, "driver.log").count("\n") >= 2 and (mk is None or mk in _ms_log(f))))
            time.sleep(1)
            check(f"前置:中斷時還在{window}(收集還沒結束)", p.poll() is None)
            p.send_signal(signal.SIGTERM)
            p.wait(timeout=60)
            time.sleep(0.5)
            log = _ms_log(fake)
            left = _ms_orphans(fake, "adb logcat")
            check(f"中斷落在{window}:日誌串流沒有變成孤兒", not left, str(left))
            check(f"中斷落在{window}:裝置上的錄製有送 kill -TERM", "kill -TERM 4321" in log, log[-400:])
            check(f"中斷落在{window}:原始日誌 logcat.raw 刪掉", not (root / ".lumos" / "artifacts" / "android" / "run5" / "logcat.raw").exists())


def t_macrobench_rejects_nonfinite():
    """NaN 與正負無限大在每個讀數字的地方都不收(JSON 解析器收這三個字面值,型別檢查也當成數字):
    門檻值→回 2;設定檔容差→回 2;基準檔的統計值→整份當讀不了;結果檔的統計值→那個檔記成讀不了。
    不擋的話:門檻 max 寫 NaN 時「現值 > NaN」恆假→永遠判達標;容差寫 Infinity→永遠不算退步。"""
    import json, tempfile
    for lit in ("NaN", "Infinity", "-Infinity"):
        for bound in ("max", "min"):
            with tempfile.TemporaryDirectory(prefix="gctl-mbnf-") as td:
                root, _, _, _ = _mb_thr_root(td, [_mb_scroll("pkg.Flow", 3.6)], [_mb_thr()])
                t = _mb_thr(max=None)
                t[bound] = 12345
                body = json.dumps({"version": 1, "thresholds": [t]}, ensure_ascii=False)
                (root / ".lumos" / "macrobench-thresholds.json").write_text(body.replace("12345", lit), encoding="utf-8")
                r = _mb_run(root, "--json")
                check(f"門檻 {bound}={lit} → rc2 且說第 1 條", r.returncode == 2 and "第 1 條" in r.stderr, f"rc={r.returncode} {r.stdout[:200]} {r.stderr[:200]}")
        for key in ("tolerance_pct", "abs_tolerance"):
            with tempfile.TemporaryDirectory(prefix="gctl-mbnf-") as td:
                root = Path(td)
                (root / ".lumos").mkdir()
                (root / ".lumos" / "macrobench.json").write_text('{"results_dirs": ["out"], "%s": %s}' % (key, lit), encoding="utf-8")
                r = _mb_run(root, "--json")
                check(f"設定 {key}={lit} → rc2", r.returncode == 2 and "macrobench.json" in r.stderr, f"rc={r.returncode} {r.stderr[:200]}")
        with tempfile.TemporaryDirectory(prefix="gctl-mbnf-") as td:
            root = Path(td)
            (root / ".lumos").mkdir()
            (root / "out").mkdir()
            (root / ".lumos" / "macrobench.json").write_text('{"results_dirs": ["out"]}', encoding="utf-8")
            (root / "out" / "x-benchmarkData.json").write_text(_mb_result_json([_mb_startup("pkg.S", 1000.0, 950.0, 1050.0)]), encoding="utf-8")
            base = {"version": 1, "entries": {"pkg.S#coldStartup": {"device": {"model": "Pixel Tablet", "fingerprint": "fp-1"},
                    "metrics": {"timeToInitialDisplayMs": {"median": 12345, "minimum": 1.0, "maximum": 2.0}}, "sampled": {}}}}
            (root / ".lumos" / "macrobench-baseline.json").write_text(json.dumps(base).replace("12345", lit), encoding="utf-8")
            r = _mb_run(root, "--json")
            d = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
            check(f"基準統計值 {lit} → 整份當讀不了", d.get("baseline_unreadable") is True, r.stdout[:300])
            res = _mb_result_json([_mb_startup("pkg.S", 12345, 950.0, 1050.0)]).replace("12345", lit)
            (root / "out" / "x-benchmarkData.json").write_text(res, encoding="utf-8")
            (root / ".lumos" / "macrobench-baseline.json").unlink()
            r = _mb_run(root, "--json")
            d = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
            check(f"結果檔統計值 {lit} → 那個檔記成讀不了", any(f.get("kind") == "unreadable" for f in d.get("failed", [])), r.stdout[:300])
        with tempfile.TemporaryDirectory(prefix="gctl-mbnf-") as td:
            root = Path(td)
            (root / ".lumos").mkdir()
            (root / "out").mkdir()
            (root / ".lumos" / "macrobench.json").write_text('{"results_dirs": ["out"]}', encoding="utf-8")
            (root / "out" / "x-benchmarkData.json").write_text(_mb_result_json([_mb_scroll("pkg.Flow", 1.0)]), encoding="utf-8")
            base = {"version": 1, "entries": {"pkg.Flow#scrollList": {"device": {"model": "Pixel Tablet", "fingerprint": "fp-1"},
                    "metrics": {}, "sampled": {"frameOverrunMs": {"P50": -3.0, "P90": 12345, "P95": 1.0, "P99": 1.0}}}}}
            (root / ".lumos" / "macrobench-baseline.json").write_text(json.dumps(base).replace("12345", lit), encoding="utf-8")
            r = _mb_run(root, "--json")
            d = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
            check(f"基準滑動類 P90 {lit} → 整份當讀不了", d.get("baseline_unreadable") is True, r.stdout[:300])
            (root / ".lumos" / "macrobench-baseline.json").unlink()
            (root / "out" / "x-benchmarkData.json").write_text(_mb_result_json([_mb_scroll("pkg.Flow", 12345)]).replace("12345", lit), encoding="utf-8")
            r = _mb_run(root, "--json")
            d = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
            check(f"結果檔滑動類 P90 {lit} → 那個檔記成讀不了", any(f.get("kind") == "unreadable" for f in d.get("failed", [])), r.stdout[:300])
    huge = "1" + "0" * 400   # JSON 整數讀成 Python int,轉 float 會溢位
    with tempfile.TemporaryDirectory(prefix="gctl-mbnf-") as td:
        root, _, _, _ = _mb_thr_root(td, [_mb_scroll("pkg.Flow", 3.6)], [_mb_thr(max=12345)])
        p = root / ".lumos" / "macrobench-thresholds.json"
        p.write_text(p.read_text(encoding="utf-8").replace("12345", huge), encoding="utf-8")
        r = _mb_run(root, "--json")
        check("門檻 max 是超大整數 → rc2 不噴例外", r.returncode == 2 and "Traceback" not in r.stderr, f"rc={r.returncode} {r.stderr[-200:]}")
    with tempfile.TemporaryDirectory(prefix="gctl-mbnf-") as td:
        root = Path(td)
        (root / ".lumos").mkdir()
        (root / ".lumos" / "macrobench.json").write_text('{"results_dirs": ["out"], "tolerance_pct": %s}' % huge, encoding="utf-8")
        r = _mb_run(root, "--json")
        check("設定容差是超大整數 → rc2 不噴例外", r.returncode == 2 and "Traceback" not in r.stderr, f"rc={r.returncode} {r.stderr[-200:]}")


def t_macrobench_baseline_records_source():
    """--update-baseline 把每個情境來自哪個結果檔(相對 repo 的路徑與 sha256)寫進基準;
    這次讀不了而沿用的舊項目保留它原本的來源;沒有來源欄的舊基準照樣能比。"""
    import hashlib, json, tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-mbsrc-") as td:
        root = Path(td)
        (root / ".lumos").mkdir()
        (root / "out" / "run1").mkdir(parents=True)
        (root / ".lumos" / "macrobench.json").write_text(json.dumps({"results_dirs": ["out"]}), encoding="utf-8")
        f = root / "out" / "run1" / "x-benchmarkData.json"
        f.write_text(_mb_result_json([_mb_startup("pkg.S", 1000.0, 950.0, 1050.0)]), encoding="utf-8")
        want = hashlib.sha256(f.read_bytes()).hexdigest()
        r = _mb_run(root, "--update-baseline")
        bp = root / ".lumos" / "macrobench-baseline.json"
        e = json.loads(bp.read_text(encoding="utf-8"))["entries"].get("pkg.S#coldStartup", {}) if bp.exists() else {}
        check("基準記下來源檔的相對路徑", e.get("source", {}).get("file") == "out/run1/x-benchmarkData.json", r.stdout + str(e))
        check("基準記下來源檔的 sha256", e.get("source", {}).get("sha256") == want, str(e.get("source")))
        g = root / "out" / "run1" / "y-benchmarkData.json"
        g.write_text(_mb_result_json([_mb_startup("pkg.T", 500.0, 480.0, 520.0)]), encoding="utf-8")
        f.write_text("{ broken", encoding="utf-8")
        _mb_run(root, "--update-baseline")
        es = json.loads(bp.read_text(encoding="utf-8"))["entries"]
        check("這次讀不了的檔,沿用的舊項目保留原本的來源", es.get("pkg.S#coldStartup", {}).get("source", {}).get("sha256") == want, str(es)[:400])
        check("新讀到的項目記新檔的來源", es.get("pkg.T#coldStartup", {}).get("source", {}).get("file") == "out/run1/y-benchmarkData.json", str(es)[:400])
        old = {"version": 1, "entries": {"pkg.T#coldStartup": {k: v for k, v in es["pkg.T#coldStartup"].items() if k != "source"}}}
        bp.write_text(json.dumps(old), encoding="utf-8")
        r2 = _mb_run(root, "--json")
        d = json.loads(r2.stdout) if r2.stdout.strip().startswith("{") else {}
        check("沒有來源欄的舊基準照樣能比", d.get("baseline_unreadable") is False and d.get("checked") == 1, r2.stdout[:300])


def t_macrobench_mag_only_at_20():
    """[S1] 基準與現況都記著至少 20 輪時,啟動類只看中位數差幅:不再要求比基準最大值還慢;任一邊少於 20 輪照舊兩道。
    手算:基準中位數 1000、容差 10% → 門檻 1100;基準最大值 1300,所以 1120 過了容差、沒超出最大值。
    應抓到的錯:輪數條件沒接上(永遠兩道 → ①紅)、條件寫成任一邊 ≥20 就放寬(→ ②③紅)、放寬時連容差也拿掉(→ ④紅)。"""
    m = _macrobench_mod()
    k = "pkg.StartupBenchmark#coldStartup"
    def run(cur_median, base_iters, cur_iters):
        b = _mb_entry(metrics={"timeToInitialDisplayMs": {"median": 1000.0, "minimum": 950.0, "maximum": 1300.0}})
        c = _mb_entry(metrics={"timeToInitialDisplayMs": {"median": cur_median, "minimum": cur_median, "maximum": cur_median}})
        if base_iters is not None:
            b["iterations"] = base_iters
        if cur_iters is not None:
            c["iterations"] = cur_iters
        return m._macrobench_compare({k: b}, {k: c}, _MB_CFG)["regressions"]
    check("前置:兩邊都沒記輪數時,1120 沒超出基準最大值 1300 → 不算(舊判法)", run(1120.0, None, None) == [], "")
    regs = run(1120.0, 20, 20)
    check("① 兩邊都 20 輪:1120 過了容差 1100 → 算變慢,不看基準最大值", len(regs) == 1 and regs[0]["current"] == 1120.0, str(regs))
    check("② 基準 20 輪、現況 19 輪 → 照舊兩道,不算", run(1120.0, 20, 19) == [], "")
    check("③ 基準 10 輪、現況 20 輪 → 照舊兩道,不算", run(1120.0, 10, 20) == [], "")
    check("④ 兩邊都 20 輪但 1080 沒過容差 1100 → 不算", run(1080.0, 20, 20) == [], "")
    check("⑤ 兩邊都 40 輪也放寬(至少 20)", len(run(1120.0, 40, 40)) == 1, "")


def t_macrobench_low_iterations_notice():
    """[S3] 現況某情境少於 20 輪時,文字輸出印一行提醒並寫出輪數,--json 的 low_iterations 列出情境與輪數;判定不變。
    應抓到的錯:不提醒(①紅)、提醒但沒寫輪數(②紅)、滿 20 輪也提醒(③紅)、提醒時改了判定(④紅)。"""
    import json, tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-mbiter-") as td:
        root = Path(td)
        (root / ".lumos").mkdir()
        (root / "out").mkdir()
        (root / ".lumos" / "macrobench.json").write_text(json.dumps({"results_dirs": ["out"]}), encoding="utf-8")
        f = root / "out" / "x-benchmarkData.json"
        five = _mb_startup("pkg.S", 1000.0, 950.0, 1050.0)
        five["metrics"]["timeToInitialDisplayMs"]["runs"] = [1000.0, 990.0, 1010.0, 950.0, 1050.0]
        twenty = _mb_startup("pkg.T", 500.0, 480.0, 520.0)
        twenty["metrics"]["timeToInitialDisplayMs"]["runs"] = [500.0] * 18 + [480.0, 520.0]
        f.write_text(_mb_result_json([five, twenty]), encoding="utf-8")
        _mb_run(root, "--update-baseline")
        r = _mb_run(root, "--json")
        d = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
        low = d.get("low_iterations")
        check("① --json 的 low_iterations 列出 5 輪的情境", isinstance(low, list) and any(x.get("key") == "pkg.S#coldStartup" for x in low), r.stdout[:400])
        check("② 附上輪數 5", isinstance(low, list) and any(x.get("key") == "pkg.S#coldStartup" and x.get("iterations") == 5 for x in low), str(low))
        check("③ 滿 20 輪的情境不列", isinstance(low, list) and not any(x.get("key") == "pkg.T#coldStartup" for x in low), str(low))
        check("④ 判定不變:同一份結果對自己的基準沒有變慢", d.get("regressions") == [] and d.get("checked") == 2, r.stdout[:400])
        t = _mb_run(root)
        line = [l for l in t.stdout.splitlines() if "pkg.S#coldStartup" in l]
        check("⑤ 文字輸出有一行提醒,寫出情境與「只跑了 5 輪」", any("只跑了 5 輪" in l for l in line), t.stdout[:600])
        u = _mb_run(root, "--update-baseline")
        check("⑥ 存基準時也提醒(這份少於 20 輪的基準會讓 20 輪規則一直不生效)",
              any("pkg.S#coldStartup" in l and "只跑了 5 輪" in l for l in u.stdout.splitlines()), u.stdout[:600])
        check("⑦ 存基準時滿 20 輪的情境不提醒", not any("pkg.T#coldStartup" in l and "輪數不足" in l for l in u.stdout.splitlines()), u.stdout[:600])


def t_macrobench_baseline_records_iterations():
    """[S4] --update-baseline 時基準每個情境記下輪數,啟動類每個指標另記各輪的變異係數(母體標準差除以平均);
    runs 缺、不是清單或含非數字時那一項不記,照樣能比、能存。
    手算:runs [90,100,110] 平均 100、母體標準差 sqrt((100+0+100)/3)=8.1650 → 0.081650;滑動類 runs 兩輪 → 輪數 2、不記變異係數。
    應抓到的錯:沒記輪數(①紅)、用樣本標準差 10/100=0.1(②紅)、壞 runs 讓整份讀不了或噴例外(④⑤紅)、只看好的那個指標就記輪數(⑤b紅)、
    平均 0 除以零讓整檔讀不了(⑤d⑥紅)、無限大的變異係數寫進基準後自己讀不回來(⑥紅)、相加溢位讓整檔讀不了(⑤g⑥紅)。"""
    import json, tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-mbrec-") as td:
        root = Path(td)
        (root / ".lumos").mkdir()
        (root / "out").mkdir()
        (root / ".lumos" / "macrobench.json").write_text(json.dumps({"results_dirs": ["out"]}), encoding="utf-8")
        st = _mb_startup("pkg.S", 100.0, 90.0, 110.0)
        st["metrics"]["timeToInitialDisplayMs"]["runs"] = [90.0, 100.0, 110.0]
        sc = {"name": "scrollList", "params": {}, "className": "pkg.L", "metrics": {},
              "sampledMetrics": {"frameOverrunMs": {"P50": -3.0, "P90": -1.0, "P95": -1.0, "P99": -1.0, "runs": [[-3.0, -1.0], [-2.0, -1.5]]}}}
        bad = _mb_startup("pkg.B", 200.0, 190.0, 210.0)
        bad["metrics"]["timeToInitialDisplayMs"]["runs"] = [200.0, "x"]
        nor = _mb_startup("pkg.N", 300.0, 290.0, 310.0)
        del nor["metrics"]["timeToInitialDisplayMs"]["runs"]
        mix = _mb_startup("pkg.M", 400.0, 390.0, 410.0)
        mix["metrics"]["timeToInitialDisplayMs"]["runs"] = [400.0, 390.0, 410.0]
        mix["metrics"]["timeToFullDisplayMs"] = {"minimum": 500.0, "maximum": 520.0, "median": 510.0, "runs": [510.0, None]}
        zero = _mb_startup("pkg.Z", 0.0, 0.0, 0.0)
        zero["metrics"]["timeToInitialDisplayMs"]["runs"] = [0.0, 0.0, 0.0]
        neg = _mb_startup("pkg.G", -10.0, -12.0, -8.0)
        neg["metrics"]["timeToInitialDisplayMs"]["runs"] = [-12.0, -10.0, -8.0]
        inf = _mb_startup("pkg.I", 5e-324, -1e300, 1e300)
        inf["metrics"]["timeToInitialDisplayMs"]["runs"] = [1e300, -1e300, 5e-324, 5e-324, 5e-324]
        ovf = _mb_startup("pkg.O", 1e308, 1e308, 1e308)
        ovf["metrics"]["timeToInitialDisplayMs"]["runs"] = [1e308, 1e308]
        (root / "out" / "x-benchmarkData.json").write_text(_mb_result_json([st, sc, bad, nor, mix, zero, neg, inf, ovf]), encoding="utf-8")
        r = _mb_run(root, "--update-baseline")
        bp = root / ".lumos" / "macrobench-baseline.json"
        es = json.loads(bp.read_text(encoding="utf-8"))["entries"] if bp.exists() else {}
        s = es.get("pkg.S#coldStartup", {})
        check("① 啟動類情境記下輪數 3", s.get("iterations") == 3, r.stdout + str(s)[:300])
        cv = (s.get("cv") or {}).get("timeToInitialDisplayMs")
        check("② 變異係數是母體標準差除以平均 0.081650", isinstance(cv, float) and abs(cv - 0.0816497) < 1e-5, str(s.get("cv")))
        l = es.get("pkg.L#scrollList", {})
        check("③ 滑動類記輪數 2、不記變異係數", l.get("iterations") == 2 and "cv" not in l, str(l)[:300])
        check("④ runs 含非數字的情境照樣存進基準、不記輪數", "pkg.B#coldStartup" in es and "iterations" not in es["pkg.B#coldStartup"], str(es.get("pkg.B#coldStartup"))[:300])
        check("⑤ 沒有 runs 的情境照樣存進基準、不記輪數", "pkg.N#coldStartup" in es and "iterations" not in es["pkg.N#coldStartup"], str(es.get("pkg.N#coldStartup"))[:300])
        check("⑤b 同一情境一個指標 runs 正常、另一個壞掉 → 整個情境不記輪數(保守照舊兩道)", "pkg.M#coldStartup" in es and "iterations" not in es["pkg.M#coldStartup"], str(es.get("pkg.M#coldStartup"))[:300])
        mcv = es.get("pkg.M#coldStartup", {}).get("cv") or {}
        check("⑤c 那個情境裡 runs 正常的指標仍記變異係數、壞掉的不記", "timeToInitialDisplayMs" in mcv and "timeToFullDisplayMs" not in mcv, str(mcv))
        z = es.get("pkg.Z#coldStartup", {})
        check("⑤d 平均為 0:記輪數 3、不記變異係數(除不出)、照樣存進基準", z.get("iterations") == 3 and "timeToInitialDisplayMs" not in (z.get("cv") or {}), str(z)[:300])
        gcv = (es.get("pkg.G#coldStartup", {}).get("cv") or {}).get("timeToInitialDisplayMs")
        check("⑤e 平均為負:用 |平均| 算,變異係數 sqrt(8/3)/10=0.163299 為正", isinstance(gcv, float) and abs(gcv - 0.1632993) < 1e-5, str(gcv))
        i_ = es.get("pkg.I#coldStartup", {})
        check("⑤f 極端數字讓標準差爆成無限大:不記變異係數,這個情境照樣存進基準", "pkg.I#coldStartup" in es and "timeToInitialDisplayMs" not in (i_.get("cv") or {}), str(i_)[:300])
        check("⑤g 相加會溢位的數字:這個情境照樣讀進來、存進基準、不記變異係數", "pkg.O#coldStartup" in es and "timeToInitialDisplayMs" not in (es["pkg.O#coldStartup"].get("cv") or {}) if "pkg.O#coldStartup" in es else False, str(es.get("pkg.O#coldStartup"))[:300])
        r2 = _mb_run(root, "--json")
        d = json.loads(r2.stdout) if r2.stdout.strip().startswith("{") else {}
        check("⑥ 帶輪數與變異係數的基準照樣能比(寫進去的值自己讀得回來)", d.get("baseline_unreadable") is False and d.get("checked") == 9, r2.stdout[:300])
        good = json.loads(bp.read_text(encoding="utf-8"))
        for label, field, val in (("⑦ 輪數寫成 true", "iterations", True), ("⑧ 輪數寫成 0", "iterations", 0),
                                  ("⑨ 變異係數不是數字", "cv", {"timeToInitialDisplayMs": "x"})):
            broken = json.loads(json.dumps(good))
            broken["entries"]["pkg.S#coldStartup"][field] = val
            bp.write_text(json.dumps(broken), encoding="utf-8")
            r3 = _mb_run(root, "--json")
            d3 = json.loads(r3.stdout) if r3.stdout.strip().startswith("{") else {}
            check(f"{label} → 基準整份當讀不了(跟其他欄位壞掉一樣,不比、不噴例外)", d3.get("baseline_unreadable") is True and r3.returncode == 0, r3.stdout[:300] + r3.stderr[-300:])


def _mb_scroll(cls, p90, p50=-3.0):
    return {"name": "scrollList", "params": {}, "className": cls, "metrics": {},
            "sampledMetrics": {"frameOverrunMs": {"P50": p50, "P90": p90, "P95": p90, "P99": p90, "runs": [[p90]]}}}


def _mb_thr(**over):
    t = {"scenario": "pkg.Flow#scrollList", "metric": "frameOverrunMs", "stat": "P90", "max": 0,
         "contract": "Systems/結帳 ★INVARIANT★ 從主頁進結帳", "decided_by": "Enzo", "decided_at": "2026-10-23"}
    t.update(over)
    return {k: v for k, v in t.items() if v is not None}


def _mb_thr_files(td, benchmarks, thresholds, model="Pixel Tablet"):
    """暫存專案:一份結果檔 + 門檻檔,沒有基準檔;只寫檔,不跑指令。thresholds 給字串就照原樣寫(壞掉的門檻檔),給 None 就不寫門檻檔。"""
    import json
    root = Path(td)
    (root / ".lumos").mkdir(exist_ok=True)
    (root / "out").mkdir(exist_ok=True)
    (root / ".lumos" / "macrobench.json").write_text(json.dumps({"results_dirs": ["out"]}), encoding="utf-8")
    (root / "out" / "x-benchmarkData.json").write_text(_mb_result_json(benchmarks, model=model), encoding="utf-8")
    if thresholds is not None:
        body = thresholds if isinstance(thresholds, str) else json.dumps({"version": 1, "thresholds": thresholds}, ensure_ascii=False)
        (root / ".lumos" / "macrobench-thresholds.json").write_text(body, encoding="utf-8")
    return root


def _mb_thr_root(td, benchmarks, thresholds, model="Pixel Tablet"):
    """_mb_thr_files 寫好檔之後真的跑兩次。回 (root, --json 那次的 CompletedProcess, 解析後的 dict, 文字輸出那次的 CompletedProcess)。"""
    import json
    root = _mb_thr_files(td, benchmarks, thresholds, model)
    r = _mb_run(root, "--json")
    d = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
    return root, r, d, _mb_run(root)


def t_macrobench_threshold_fail():
    """門檻 P90 ≤ 0,這次 3.6 → 列為沒達,附現值、門檻值與合約;仍回 0;--json 有三欄。"""
    import tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-mbthr-") as td:
        _, r, d, rt = _mb_thr_root(td, [_mb_scroll("pkg.Flow", 3.6)], [_mb_thr()])
        fails = d.get("threshold_failures", [])
        check("沒達門檻 → rc0(只提醒)", r.returncode == 0, r.stdout + r.stderr)
        check("--json 有三欄", all(k in d for k in ("threshold_failures", "threshold_passed", "threshold_skipped")), r.stdout)
        check("列進沒達且附現值與門檻", len(fails) == 1 and fails[0].get("current") == 3.6 and fails[0].get("max") == 0,
              str(fails))
        check("沒達那筆附合約", fails and fails[0].get("contract") == "Systems/結帳 ★INVARIANT★ 從主頁進結帳", str(fails))
        check("文字輸出說沒達驗收門檻並印合約", rt.returncode == 0 and "沒達驗收門檻" in rt.stdout and "從主頁進結帳" in rt.stdout,
              rt.stdout)


def t_macrobench_threshold_rc_and_fields():
    """只提醒不擋:同時有退步與沒達門檻,文字與 --json 兩種輸出都回 0;--json 一律有三欄,沒門檻檔時三欄是空清單。"""
    import json, tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-mbthr-") as td:
        root, _, _, _ = _mb_thr_root(td, [_mb_scroll("pkg.Flow", 3.6)], [_mb_thr()])
        (root / ".lumos" / "macrobench-baseline.json").write_text(json.dumps({"version": 1, "entries": {
            "pkg.Flow#scrollList": {"device": {"model": "Pixel Tablet", "fingerprint": "fp-1"}, "metrics": {},
                                    "sampled": {"frameOverrunMs": {"P50": -3.0, "P90": -1.0, "P95": -1.0, "P99": -1.0}}}}}),
            encoding="utf-8")
        r = _mb_run(root, "--json")
        d = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
        check("前置:同時有退步與沒達門檻", d.get("regressions") and d.get("threshold_failures"), r.stdout[:300])
        check("--json 回 0", r.returncode == 0, r.stderr)
        check("文字輸出也回 0", _mb_run(root).returncode == 0)
        check("--json 三欄都在而且是清單", all(isinstance(d.get(k), list)
              for k in ("threshold_failures", "threshold_passed", "threshold_skipped")), r.stdout[:300])


def t_macrobench_threshold_pass_edge():
    """剛好等於門檻、或在門檻內 → 達標;min 型(越大越好)低於 min 才算沒達。"""
    import tempfile
    for p90, want_fail in ((0.0, False), (-0.5, False), (0.01, True)):
        with tempfile.TemporaryDirectory(prefix="gctl-mbthr-") as td:
            _, r, d, _ = _mb_thr_root(td, [_mb_scroll("pkg.Flow", p90)], [_mb_thr()])
            got = (len(d.get("threshold_failures", [])), len(d.get("threshold_passed", [])))
            check(f"P90={p90} 門檻 max 0 → {'沒達' if want_fail else '達標'}", got == ((1, 0) if want_fail else (0, 1)),
                  r.stdout)
    for med, want_fail in ((500.0, False), (499.9, True)):
        with tempfile.TemporaryDirectory(prefix="gctl-mbthr-") as td:
            thr = _mb_thr(scenario="pkg.S#coldStartup", metric="timeToInitialDisplayMs", stat="median", max=None, min=500)
            _, r, d, _ = _mb_thr_root(td, [_mb_startup("pkg.S", med, med - 10, med + 10)], [thr])
            got = (len(d.get("threshold_failures", [])), len(d.get("threshold_passed", [])))
            check(f"min 500、中位數 {med} → {'沒達' if want_fail else '達標'}", got == ((1, 0) if want_fail else (0, 1)), r.stdout)


def t_macrobench_threshold_device():
    """門檻寫了 device_model 而這次裝置不同 → 換了裝置沒判,不判達標也不判沒達;沒寫 device_model 照判。"""
    import tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-mbthr-") as td:
        _, r, d, rt = _mb_thr_root(td, [_mb_scroll("pkg.Flow", 3.6)], [_mb_thr(device_model="SM-X710")], model="Pixel 6a")
        sk = d.get("threshold_skipped", [])
        check("裝置不同 → 不列沒達也不列達標", not d.get("threshold_failures") and not d.get("threshold_passed"), r.stdout)
        check("裝置不同 → 列進沒判並說是裝置", len(sk) == 1 and "裝置" in sk[0].get("reason", ""), str(sk))
        check("文字輸出說換了裝置", "換了裝置" in rt.stdout, rt.stdout)
    with tempfile.TemporaryDirectory(prefix="gctl-mbthr-") as td:
        _, r, d, _ = _mb_thr_root(td, [_mb_scroll("pkg.Flow", 3.6)], [_mb_thr(device_model="SM-X710")], model="SM-X710")
        check("裝置相同 → 照判(沒達)", len(d.get("threshold_failures", [])) == 1, r.stdout)


def t_macrobench_threshold_without_baseline():
    """沒有基準檔、或基準檔讀不了,門檻照判;不受基準影響。"""
    import tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-mbthr-") as td:
        root, r, d, _ = _mb_thr_root(td, [_mb_scroll("pkg.Flow", 3.6)], [_mb_thr()])
        check("前置:沒有基準檔", d.get("baseline_missing") is True, r.stdout)
        check("沒基準 → 門檻照判", len(d.get("threshold_failures", [])) == 1, r.stdout)
        (root / ".lumos" / "macrobench-baseline.json").write_text("{ broken", encoding="utf-8")
        import json
        r2 = _mb_run(root, "--json")
        d2 = json.loads(r2.stdout) if r2.stdout.strip().startswith("{") else {}
        check("前置:基準檔讀不了", d2.get("baseline_unreadable") is True, r2.stdout)
        check("基準讀不了 → 門檻照判", len(d2.get("threshold_failures", [])) == 1, r2.stdout)


def _mb_bad_thresholds():
    """每一種壞門檻檔 → (檢查的名字, 門檻檔內容, 錯誤訊息裡一定要有的字, 不准有的字)。"""
    whole = [("JSON 壞掉", "{ nope", "JSON 格式壞了"), ("最外層陣列", "[]", "最外層要是物件"),
             ("thresholds 不是清單", '{"version": 1, "thresholds": {}}', "thresholds 清單")]
    out = [(f"壞門檻檔({why}) → rc2 且說是門檻檔", body, ("macrobench-thresholds.json", say), ()) for why, body, say in whole]
    items = [*((f"缺 {k}", _mb_thr(**{k: None}), f"缺 {k}") for k in ("scenario", "contract", "decided_by", "metric", "stat", "decided_at")),
             ("decided_at 不是日期", _mb_thr(decided_at="昨天"), "真的日期"),
             ("max 與 min 都寫", _mb_thr(min=1), "恰好寫一個"), ("max 與 min 都沒寫", _mb_thr(max=None), "恰好寫一個"),
             ("max 不是數字", _mb_thr(max="0"), "有限的數字"), ("max 是布林", _mb_thr(max=True), "有限的數字"),
             ("stat 不認得", _mb_thr(stat="P75"), "stat 只能是"), ("滑動指標卻用 median", _mb_thr(stat="median"), "不能用 median"),
             ("device_model 不是字串", _mb_thr(device_model=7), "device_model 要是字串"),
             ("decided_at 格式對但不是真的日期", _mb_thr(decided_at="2026-13-45"), "真的日期")]
    out += [(f"壞門檻檔({why}) → rc2 且說是門檻檔、第 2 條", [_mb_thr(), item], ("macrobench-thresholds.json", "第 2 條", say), ()) for why, item, say in items]
    # 壞的那條排第 1 條:編號要對得上檔案順序,不能剛好等於最後一條
    out.append(("壞的排第 1 條 → 說第 1 條", [_mb_thr(contract=None), _mb_thr()], ("第 1 條",), ("第 2 條",)))
    # stat 寫錯而且那個情境這次沒跑到:要在讀檔時就擋,不能靠比對時才發現(比對時情境沒跑到只會列成沒判)
    out.append(("stat 不認得、情境沒跑到 → 仍 rc2", [_mb_thr(scenario="pkg.Other#x", stat="P75")], ("第 1 條",), ()))
    return out


def t_macrobench_threshold_bad_file():
    """門檻檔壞掉或欄位不對 → rc2 並說第幾條哪裡壞;沒有門檻檔照舊不報錯。
    案例在測試程序裡跑同一個命令列入口(每次真的啟動要一兩秒,全部真的啟動會貼近單支時限);第一種壞檔另外真的啟動一次,
    守「離開碼真的傳到外面」。整組倒過來再跑一次,結果要一樣:前一個案例留下的狀態不准影響下一個。"""
    import json, tempfile

    def go(body, runner):
        with tempfile.TemporaryDirectory(prefix="gctl-mbthr-") as td:
            root = _mb_thr_files(td, [_mb_scroll("pkg.Flow", 3.6)], body)
            r = runner(root)
            return r.returncode, r.stdout.replace(td, "<專案>"), r.stderr.replace(td, "<專案>")

    def inproc(root):
        return run_inproc("macrobench", "--repo", root, "--json")
    bads = _mb_bad_thresholds()
    cases = [*((name, body) for name, body, _say, _no in bads), ("沒門檻檔 → rc0、三欄都空", None)]
    got = {name: go(body, inproc) for name, body in cases}
    for name, _body, say, no in bads:
        rc, _out, err = got[name]
        check(name, rc == 2 and all(x in err for x in say) and not any(x in err for x in no), f"rc={rc} err={err!r}")
    name = cases[-1][0]
    rc, out, err = got[name]
    d = json.loads(out) if out.strip().startswith("{") else {}
    check(name, rc == 0 and d.get("threshold_failures") == [] and d.get("threshold_passed") == [] and d.get("threshold_skipped") == [], out + err)
    again = {name: go(body, inproc) for name, body in reversed(cases)}
    check("倒過來的順序再跑一次,每一種的離開碼與印出的字都一樣", again == got, str([n for n in got if again[n] != got[n]]))
    name, body = cases[0]
    real = go(body, lambda root: _mb_run(root, "--json"))
    check("真的啟動一次:離開碼 2、講是門檻檔壞了,跟同程序跑的一字不差", real[0] == 2 and "macrobench-thresholds.json" in real[2] and real == got[name], f"{real} / {got[name]}")


def t_macrobench_threshold_missing_scenario():
    """門檻指的情境或指標這次沒跑到 → 沒判,並說缺哪個;不得當成達標。"""
    import tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-mbthr-") as td:
        thrs = [_mb_thr(scenario="pkg.Other#scrollList"), _mb_thr(metric="frameDurationCpuMs")]
        _, r, d, rt = _mb_thr_root(td, [_mb_scroll("pkg.Flow", -1.0)], thrs)
        sk = d.get("threshold_skipped", [])
        check("缺情境與缺指標 → 兩條都沒判", len(sk) == 2 and not d.get("threshold_passed") and not d.get("threshold_failures"),
              r.stdout)
        reasons = " ".join(s.get("reason", "") for s in sk)
        check("沒判理由分得出缺情境與缺指標", "情境" in reasons and "frameDurationCpuMs" in reasons, reasons)
        check("文字輸出兩條都列成沒判、沒有沒達的行", rt.stdout.count("[沒判]") == 2 and "[沒達驗收門檻]" not in rt.stdout, rt.stdout)


def t_pitfalls_no_lint():
    """--no-lint:--diff 只跑 regex 層,即使有 .lumos/lint.json 也不跑 lint(pre-push advisory 用)。"""
    import json as _json, subprocess as sp, sys as _sys
    root = Path(tempfile.mkdtemp(prefix="gctl-pfnl-"))
    def git(*a): sp.run(["git", *a], cwd=root, capture_output=True)
    git("init"); git("config", "user.email", "t@t"); git("config", "user.name", "t")
    (root / "a.kt").write_text("l1\n", encoding="utf-8")
    git("add", "-A"); git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-m", "c1")
    # 假 linter:寫最小 SARIF 到 {LINT_SARIF_OUT}
    hd = Path(tempfile.mkdtemp(prefix="gctl-pfnl-h-"))
    sarif = _json.dumps({"runs": [{"tool": {"driver": {"name": "FakeLint"}}, "results": []}]})
    (hd / "lint.py").write_text(f"import sys\nopen(sys.argv[1],'w').write({repr(sarif)})\n", encoding="utf-8")
    (root / ".lumos").mkdir()
    (root / ".lumos" / "lint.json").write_text(
        _json.dumps({"kt": [f"{_sys.executable} {hd/'lint.py'} {{LINT_SARIF_OUT}}"]}), encoding="utf-8")
    # diff 新增一個含風險 pattern 的 .kt 行(INSERT → 併發類命中,確保 tier=high/有 claim)
    (root / "a.kt").write_text("l1\nval q = \"INSERT INTO t VALUES(1)\"\n", encoding="utf-8")
    git("add", "-A"); git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-m", "c2")
    def run(extra):
        r = sp.run([_sys.executable, GRAPHCTL, "pitfalls", "--diff", "HEAD~1..HEAD", "--json", "--repo", str(root)] + extra,
                   capture_output=True, text=True)
        return _json.loads(r.stdout)
    d_full = run([])
    d_nl = run(["--no-lint"])
    check("預設(有 lint.json)→ lint 真的有跑(lint_ran 非空)", bool(d_full.get("lint_ran")), str(d_full.get("lint_ran")))
    check("--no-lint → 無 lint_ran 鍵(regex-only)", "lint_ran" not in d_nl, str(sorted(d_nl.keys())))
    check("--no-lint 仍有 regex claims + tier", "claims" in d_nl and "tier" in d_nl, str(sorted(d_nl.keys())))


def t_lint_sarif_v1():
    """SARIF v1.0(dotnet/Roslyn ErrorLog 預設)——tool.name/resultFile.uri/message 字串,與 v2.1 不同。"""
    import importlib.util as U, json as J, tempfile
    from importlib.machinery import SourceFileLoader
    spec = U.spec_from_file_location("lm", GRAPHCTL, loader=SourceFileLoader("lm", GRAPHCTL))
    m = U.module_from_spec(spec); spec.loader.exec_module(m)
    root = Path(tempfile.mkdtemp(prefix="gctl-s1-"))
    sarif_v1 = {
        "version": "1.0.0",
        "runs": [{
            "tool": {"name": "Microsoft (R) Visual C# Compiler"},
            "results": [
                {"ruleId": "CA1805", "message": "member explicitly initialized to default",
                 "locations": [{"resultFile": {"uri": f"file://{root}/App/Foo.cs",
                                               "region": {"startLine": 8}}}]},
                {"ruleId": "CA0000", "message": "no-loc"},  # location-less → 跳不連坐
            ]
        }]
    }
    sf = root / "v1.sarif"; sf.write_text(J.dumps(sarif_v1), encoding="utf-8")
    claims, ok = m._lint_run_and_parse(f"cp {sf} {{LINT_SARIF_OUT}}", root)
    check("v1 ok", ok is True, "")
    check("v1 1 claim(location-less 跳)", len(claims) == 1, str(claims))
    c = claims[0]
    check("v1 tool.name → source", c["source"] == "lint:Microsoft (R) Visual C# Compiler", c["source"])
    check("v1 resultFile.uri → repo 相對", c["file"] == "App/Foo.cs", c["file"])
    check("v1 message 字串 + line/rule", c["line"] == 8 and c["rule"] == "CA1805" and c["message"] == "member explicitly initialized to default", str(c))


def t_lint_watch_nuget():
    """nuget registry type:index.json versions 過濾 prerelease 取數值 max。"""
    import importlib.util as U, json as J, os, tempfile
    from importlib.machinery import SourceFileLoader
    spec = U.spec_from_file_location("lm", GRAPHCTL, loader=SourceFileLoader("lm", GRAPHCTL))
    m = U.module_from_spec(spec); spec.loader.exec_module(m)
    url = "https://api.nuget.org/v3-flatcontainer/stylecop.analyzers/index.json"  # id 小寫
    fixture = {url: {"versions": ["1.1.0", "1.1.118", "1.2.0-beta.556", "1.0.2"]}}
    fx = Path(tempfile.mkdtemp(prefix="gctl-ng-")) / "fx.json"
    fx.write_text(J.dumps(fixture), encoding="utf-8")
    os.environ["LUMOS_LINT_WATCH_FIXTURE"] = str(fx)
    try:
        check("nuget 過濾 beta 取穩定 max",
              m._registry_latest("nuget:StyleCop.Analyzers") == ("1.1.118", None),
              str(m._registry_latest("nuget:StyleCop.Analyzers")))
        fixture[url] = {"versions": ["1.2.0-beta.1", "1.2.0-beta.2"]}
        fx.write_text(J.dumps(fixture), encoding="utf-8")
        check("nuget 全 beta → no stable",
              m._registry_latest("nuget:StyleCop.Analyzers") == (None, "no stable version"),
              str(m._registry_latest("nuget:StyleCop.Analyzers")))
    finally:
        os.environ.pop("LUMOS_LINT_WATCH_FIXTURE", None)


def t_lint_runner_stdout_isolation():
    """linter 寫 stdout(如 dotnet 警告走 stdout)不可污染 lumos --json(Landmark 真機暴露的 bug)。"""
    import importlib.util as U, json as J, tempfile, sys as _sys
    from importlib.machinery import SourceFileLoader
    spec = U.spec_from_file_location("lm", GRAPHCTL, loader=SourceFileLoader("lm", GRAPHCTL))
    m = U.module_from_spec(spec); spec.loader.exec_module(m)
    root = Path(tempfile.mkdtemp(prefix="gctl-iso-"))
    # 假 linter:先大量印到 stdout(模擬 dotnet 警告),再寫合法 SARIF 到 {LINT_SARIF_OUT}
    sarif = J.dumps({"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "Noisy"}}, "results": []}]})
    hd = Path(tempfile.mkdtemp(prefix="gctl-iso-h-"))
    (hd / "noisy.py").write_text(
        "import sys\nprint('WARNING junk to stdout line1')\nprint('WARNING junk line2')\n"
        f"open(sys.argv[1],'w').write({repr(sarif)})\n", encoding="utf-8")
    cmd = f"{_sys.executable} {hd/'noisy.py'} {{LINT_SARIF_OUT}}"
    # _lint_run_and_parse 本身回 (claims, ok);污染測的是它不讓 child stdout 冒出來——
    # 用 subprocess 捕捉本進程 stdout:呼叫 _lint_run_and_parse 期間 child 的 stdout 應被 DEVNULL 吞掉
    import subprocess as sp
    probe = hd / "probe.py"
    probe.write_text(
        "import importlib.util as U,sys\n"
        "from importlib.machinery import SourceFileLoader\n"
        f"s=U.spec_from_file_location('lm',{repr(GRAPHCTL)},loader=SourceFileLoader('lm',{repr(GRAPHCTL)}))\n"
        "m=U.module_from_spec(s); s.loader.exec_module(m)\n"
        f"claims,ok=m._lint_run_and_parse({repr(cmd)}, {repr(str(root))})\n"
        "print('RESULT', ok)\n", encoding="utf-8")
    r = sp.run([_sys.executable, str(probe)], capture_output=True, text=True)
    check("child stdout 未污染(無 WARNING junk 洩漏)", "WARNING junk" not in r.stdout, r.stdout[:200])
    check("_lint_run_and_parse 仍正常回 (ok=True)", "RESULT True" in r.stdout, r.stdout[:200])


def t_sqlfluff_sarif_bridge():
    """sqlfluff --format json → lumos sqlfluff-sarif → SARIF → _lint_run_and_parse 吃得到(MSSQL 進 lint-adapter)。"""
    import importlib.util as U, json as J, subprocess as sp, sys as _sys, tempfile
    from importlib.machinery import SourceFileLoader
    root = Path(tempfile.mkdtemp(prefix="gctl-sqlb-"))
    sf_json = J.dumps([{"filepath": "db/001.sql", "violations": [
        {"start_line_no": 3, "code": "CP01", "description": "Keywords must be consistently upper case."},
        {"start_line_no": 5, "code": "LT05", "description": "Line is too long."}]}])
    out = root / "o.sarif"
    r = sp.run([_sys.executable, GRAPHCTL, "sqlfluff-sarif", "--out", str(out)],
               input=sf_json, capture_output=True, text=True)
    check("sqlfluff-sarif rc0", r.returncode == 0, r.stderr)
    d = J.loads(out.read_text(encoding="utf-8"))
    check("SARIF v2.1 + driver sqlfluff", d.get("version") == "2.1.0" and d["runs"][0]["tool"]["driver"]["name"] == "sqlfluff", str(d)[:120])
    check("2 results 映射", len(d["runs"][0]["results"]) == 2, str(len(d["runs"][0]["results"])))
    # 再過 _lint_run_and_parse:應得 lint:sqlfluff claims
    spec = U.spec_from_file_location("lm", GRAPHCTL, loader=SourceFileLoader("lm", GRAPHCTL))
    m = U.module_from_spec(spec); spec.loader.exec_module(m)
    claims, ok = m._lint_run_and_parse(f"cp {out} {{LINT_SARIF_OUT}}", root)
    check("lint-adapter 吃到 sqlfluff claim", ok and len(claims) == 2 and claims[0]["source"] == "lint:sqlfluff", str(claims))
    check("claim 映射 file/line/rule", claims[0]["file"] == "db/001.sql" and claims[0]["line"] == 3 and claims[0]["rule"] == "CP01", str(claims[0]))
    # 空 stdin → 空 results 不崩
    r2 = sp.run([_sys.executable, GRAPHCTL, "sqlfluff-sarif"], input="", capture_output=True, text=True)
    check("空 stdin 不崩", r2.returncode == 0 and '"results": []' in r2.stdout, r2.stdout[:80])


def t_stylelint_sarif_bridge():
    """stylelint --formatter json → lumos stylelint-sarif → SARIF → _lint_run_and_parse(CSS 進 lint-adapter)。"""
    import importlib.util as U, json as J, subprocess as sp, sys as _sys, tempfile
    from importlib.machinery import SourceFileLoader
    root = Path(tempfile.mkdtemp(prefix="gctl-stylb-"))
    sl_json = J.dumps([{"source": "src/a.css", "warnings": [
        {"line": 3, "rule": "color-no-invalid-hex", "text": "Invalid hex color"},
        {"line": 7, "rule": "block-no-empty", "text": "Empty block"}]}])
    out = root / "o.sarif"
    r = sp.run([_sys.executable, GRAPHCTL, "stylelint-sarif", "--out", str(out)],
               input=sl_json, capture_output=True, text=True)
    check("stylelint-sarif rc0", r.returncode == 0, r.stderr)
    d = J.loads(out.read_text(encoding="utf-8"))
    check("SARIF driver stylelint + 2 results",
          d["runs"][0]["tool"]["driver"]["name"] == "stylelint" and len(d["runs"][0]["results"]) == 2, str(d)[:120])
    spec = U.spec_from_file_location("lm", GRAPHCTL, loader=SourceFileLoader("lm", GRAPHCTL))
    m = U.module_from_spec(spec); spec.loader.exec_module(m)
    claims, ok = m._lint_run_and_parse(f"cp {out} {{LINT_SARIF_OUT}}", root)
    check("lint-adapter 吃到 stylelint claim",
          ok and len(claims) == 2 and claims[0]["source"] == "lint:stylelint"
          and claims[0]["file"] == "src/a.css" and claims[0]["line"] == 3 and claims[0]["rule"] == "color-no-invalid-hex",
          str(claims))
    r2 = sp.run([_sys.executable, GRAPHCTL, "stylelint-sarif"], input="", capture_output=True, text=True)
    check("空 stdin 不崩", r2.returncode == 0 and '"results": []' in r2.stdout, r2.stdout[:80])


def t_dart_sarif_bridge():
    """dart analyze --format=json → lumos dart-sarif → SARIF → _lint_run_and_parse(Dart/Flutter 進 lint-adapter)。
    ★跟另外兩支橋接不一樣的地方:讀不懂就失敗,不吐空結果★——照宣告寫法(錯誤訊息丟掉),dart 沒裝或
    沒跑起來時標準輸出是空的;吐一份「零條告警」的 SARIF 等於替一條根本沒跑的檢查報平安,
    正是新增告警閘 2026-09-13 修掉的那種假綠。閘那一層的接線另見 t_dart_gate_with_fake_analyzer。"""
    import importlib.util as U, json as J, subprocess as sp, sys as _sys, tempfile, os as _os, shutil as _sh
    from importlib.machinery import SourceFileLoader
    root = Path(tempfile.mkdtemp(prefix="gctl-dartb-"))
    # 形狀照 2026-09-14 實跑 Dart 3.13.3 的輸出(檔名是絕對路徑、行號在 range.start)
    def diag(code, sev, line, msg):
        return {"code": code, "severity": sev, "type": "STATIC_WARNING",
                "location": {"file": str(root / "lib" / "a.dart"),
                             "range": {"start": {"offset": 1, "line": line, "column": 3},
                                       "end": {"offset": 5, "line": line, "column": 7}}},
                "problemMessage": msg}
    dj = J.dumps({"version": 1, "diagnostics": [
        diag("unused_local_variable", "WARNING", 6, "The value of the local variable 'unused' isn't used."),
        diag("expected_token", "ERROR", 4, "Expected to find ';'.")]})
    out = root / "o.sarif"
    r = sp.run([_sys.executable, GRAPHCTL, "dart-sarif", "--out", str(out)], input=dj,
               capture_output=True, text=True, cwd=str(root))
    check("dart-sarif rc0", r.returncode == 0, r.stderr)
    d = J.loads(out.read_text(encoding="utf-8"))
    res = d["runs"][0]["results"]
    check("SARIF driver dart + 2 results", d["runs"][0]["tool"]["driver"]["name"] == "dart" and len(res) == 2, str(d)[:160])
    check("路徑原樣交給適配器(橋接層不自己算路徑,r1 架構對齊席)",
          res[0]["locations"][0]["physicalLocation"]["artifactLocation"]["uri"] == str(root / "lib" / "a.dart"), str(res[0])[:200])
    check("嚴重度對到 SARIF level", [x.get("level") for x in res] == ["warning", "error"], str([x.get("level") for x in res]))
    spec = U.spec_from_file_location("lm", GRAPHCTL, loader=SourceFileLoader("lm", GRAPHCTL))
    m = U.module_from_spec(spec)
    spec.loader.exec_module(m)
    claims, ok = m._lint_run_and_parse(f"cp {out} {{LINT_SARIF_OUT}}", root)
    check("lint-adapter 吃到 dart claim",
          ok and len(claims) == 2 and claims[0]["source"] == "lint:dart" and claims[0]["file"] == "lib/a.dart"
          and claims[0]["line"] == 6 and claims[0]["rule"] == "unused_local_variable", str(claims))
    # 乾淨:dart 真的跑了、零條 → 這才准吐空結果
    r_clean = sp.run([_sys.executable, GRAPHCTL, "dart-sarif"], input='{"version":1,"diagnostics":[]}',
                     capture_output=True, text=True)
    check("真的跑了而且零條 → rc0、空結果", r_clean.returncode == 0 and '"results": []' in r_clean.stdout, r_clean.stdout[:120])
    # ★讀不懂就失敗★:空輸入(dart 沒裝/沒跑起來)、混了別的字、形狀不對、清單裡混進看不懂的項目
    _ok_diag = J.dumps(diag("x", "WARNING", 1, "m"))
    for name, bad in (("空輸入(dart 沒裝時標準輸出是空的)", ""),
                      ("前面混了別的字(不是整段 JSON)", "Some banner\n" + dj),
                      ("JSON 但不是 dart 的形狀", '{"hello": 1}'),
                      ("清單裡混進不是物件的項目(r1 正確性席/外家席)", '{"version":1,"diagnostics":[42]}'),
                      ("好項目後面跟一個看不懂的項目", '{"version":1,"diagnostics":[' + _ok_diag + ',"x"]}'),
                      ("位置欄位型別不對(r1 正確性席)", J.dumps({"version": 1, "diagnostics": [
                          {"code": "x", "severity": "WARNING", "location": {"file": "/a.dart", "range": {"start": [1, 2]}},
                           "problemMessage": "m"}]}))):
        o2 = root / "bad.sarif"
        if o2.exists():
            o2.unlink()
        rb = sp.run([_sys.executable, GRAPHCTL, "dart-sarif", "--out", str(o2)], input=bad, capture_output=True, text=True)
        check(f"讀不懂 → rc 非 0 而且不寫結果檔:{name}", rb.returncode != 0 and not o2.exists(), f"rc={rb.returncode} exists={o2.exists()}")
    # ★編譯期錯誤不收★(r1 外家席實測:快照只有改動檔,import 的檔找不到→新碼上報假的「找不到函式」)
    dj_ce = J.dumps({"version": 1, "diagnostics": [
        dict(diag("undefined_function", "ERROR", 3, "The function 'Helper' isn't defined."), type="COMPILE_TIME_ERROR"),
        diag("unused_local_variable", "WARNING", 4, "unused")]})
    r_ce = sp.run([_sys.executable, GRAPHCTL, "dart-sarif"], input=dj_ce, capture_output=True, text=True)
    check("編譯期錯誤不收、警告照收", r_ce.returncode == 0 and "undefined_function" not in r_ce.stdout
          and "unused_local_variable" in r_ce.stdout, r_ce.stdout[:200])
    # ★共用路徑正規化比真實路徑★:專案根是符號連結、工具回報真實路徑時,照樣算成專案相對
    real = root / "realproj"
    (real / "lib").mkdir(parents=True)
    link = root / "linkproj"
    link.symlink_to(real, target_is_directory=True)
    one = J.dumps({"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "dart"}}, "results": [
        {"ruleId": "r", "message": {"text": "m"}, "locations": [{"physicalLocation": {
            "artifactLocation": {"uri": _os.path.realpath(str(real / "lib" / "a.dart"))}, "region": {"startLine": 1}}}]}]}]})
    (root / "one.sarif").write_text(one, encoding="utf-8")
    c_link, ok_link = m._lint_run_and_parse(f"cp {root / 'one.sarif'} {{LINT_SARIF_OUT}}", link)
    check("專案根是符號連結、回報真實路徑 → 照樣算成專案相對", ok_link and c_link and c_link[0]["file"] == "lib/a.dart",
          str(c_link))
    r_out = sp.run([_sys.executable, GRAPHCTL, "dart-sarif", "--out", str(root / "沒有這個目錄" / "o.sarif")],
                   input='{"version":1,"diagnostics":[]}', capture_output=True, text=True)
    check("結果檔路徑的目錄不存在 → rc2 講清楚,不丟追蹤訊息(r1 邊界席)",
          r_out.returncode == 2 and "寫不進去" in r_out.stderr and "Traceback" not in r_out.stderr, r_out.stderr[:200])
    rb2 = sp.run([_sys.executable, GRAPHCTL, "dart-sarif"], input="", capture_output=True, text=True)
    check("讀不懂時講清楚為什麼(stderr),而且標準輸出不吐假的空結果", "dart" in rb2.stderr and '"results"' not in rb2.stdout, rb2.stderr[:120])
    claims_bad, ok_bad = m._lint_run_and_parse(f"printf '' | {_sys.executable} {GRAPHCTL} dart-sarif --out {{LINT_SARIF_OUT}}", root)
    check("閘那一層:dart 沒產出時判「跑不動」,不是「乾淨」", ok_bad is False and claims_bad == [], str((claims_bad, ok_bad)))
    # 真機端到端(這台有 dart 才跑;CI 沒有 dart 時照實說沒驗到)
    dart = _sh.which("dart")
    if not dart:
        print("  ⚠ 這台沒有 dart,真機端到端那段沒驗到(轉換本身上面已驗)")
        return
    proj = root / "proj"
    (proj / "lib").mkdir(parents=True)
    (proj / "pubspec.yaml").write_text("name: probe\nenvironment:\n  sdk: ^3.0.0\n", encoding="utf-8")
    (proj / "lib" / "b.dart").write_text("int bad(int x) {\n  var unused = 1;\n  return x;\n}\n", encoding="utf-8")
    claims_real, ok_real = m._lint_run_and_parse(
        f"{dart} analyze --format=json lib/b.dart 2>/dev/null | {_sys.executable} {GRAPHCTL} dart-sarif --out {{LINT_SARIF_OUT}}", proj)
    check("真機:真的 dart analyze 接起來,抓到沒用到的變數、路徑是專案相對",
          ok_real and any(c["rule"] == "unused_local_variable" and c["file"] == "lib/b.dart" and c["line"] == 2 for c in claims_real),
          str((ok_real, claims_real))[:300])


def t_dart_gate_with_fake_analyzer():
    """★新增告警閘那一層的接線★(2026-09-14 代碼審 r1 外家席:原測試只呼叫適配器,沒走閘)。
    用一支假的「dart analyze」(照真 dart 的 JSON 形狀、回報絕對路徑)接 lumos dart-sarif,走 _lint_new_verdict:
    ①舊函式已有的告警不報、新函式的才擋 ②新碼上的編譯期錯誤(快照解析不到造成的)不擋
    ③工具不存在 → 跑不動、放行並記帳,不是乾淨。CI 沒有 dart 也跑得到。"""
    import sys as _s
    m = _lng_module()
    root, git = _lng_repo("gctl-dartgate-")
    helper = Path(tempfile.mkdtemp(prefix="gctl-dartfake-"))
    fake = helper / "fake_dart.py"
    fake.write_text(
        "import sys, json, os\n"
        "diags = []\n"
        "for t in sys.argv[1:]:\n"
        "    for i, ln in enumerate(open(t, encoding='utf-8').read().splitlines(), 1):\n"
        "        for mk, code, typ in (('UNUSED', 'unused_local_variable', 'STATIC_WARNING'),\n"
        "                              ('UNRESOLVED', 'undefined_function', 'COMPILE_TIME_ERROR')):\n"
        "            if mk in ln:\n"
        "                diags.append({'code': code, 'severity': 'WARNING', 'type': typ,\n"
        "                              'location': {'file': os.path.abspath(t), 'range': {'start': {'line': i}, 'end': {'line': i}}},\n"
        "                              'problemMessage': code})\n"
        "print(json.dumps({'version': 1, 'diagnostics': diags}))\n", encoding="utf-8")
    cmd = f"{_s.executable} {fake} {{LINT_FILES}} 2>/dev/null | {_s.executable} {GRAPHCTL} dart-sarif --out {{LINT_SARIF_OUT}}"
    _lng_declare(root, [cmd], ext="dart")
    (root / "lib").mkdir()
    (root / "lib" / "a.dart").write_text("int add() {\n  var x = 1; // UNUSED\n  return 1;\n}\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-m", "base")
    base = git("rev-parse", "HEAD").stdout.strip()
    (root / "lib" / "a.dart").write_text(
        "int add() {\n  var x = 1; // UNUSED\n  return 1;\n}\n\nint bad() {\n  Helper(); // UNRESOLVED\n  var y = 2; // UNUSED new\n  return 2;\n}\n",
        encoding="utf-8")
    git("add", "-A")
    git("commit", "-m", "head")
    v = m._lint_new_verdict(root, f"{base}..HEAD")
    new = [(x["file"], x["line"], x["rule"]) for x in v.get("new") or []]
    check("閘:只擋新函式裡的沒用到的變數", v["status"] == "blocked" and new == [("lib/a.dart", 8, "unused_local_variable")],
          str((v["status"], new)))
    check("閘:新碼上的編譯期錯誤不擋(快照解析不到造成的假告警)",
          all(r != "undefined_function" for _f, _l, r in new), str(new))
    _lng_declare(root, [cmd.replace(str(fake), str(helper / "沒有這支.py"))], ext="dart")
    v2 = m._lint_new_verdict(root, f"{base}..HEAD")
    check("閘:工具跑不起來 → 跑不動、放行,不是乾淨", v2["status"] == "env-unavailable" and not v2["blocked"],
          str((v2["status"], v2.get("reason"))))


def t_lintcheck_smoke_fills_lint_files():
    """★冒煙要跟閘一樣把 {LINT_FILES} 換成真檔★(2026-09-14 代碼審 r1 整合席實測):原本字面原樣送出,
    讀不懂就失敗的工具(dart-sarif)會被判「跑不動」,照文件接好的宣告驗收時現場翻紅。"""
    import subprocess as sp, sys as _s
    root, git = _lng_repo("gctl-smokefill-")
    helper = Path(tempfile.mkdtemp(prefix="gctl-smokefake-"))
    strict = helper / "strict.py"
    # 參數裡任何一支檔不存在就不產結果——模擬「讀不懂就失敗」的工具
    strict.write_text("import sys, os, json\nout, files = sys.argv[1], sys.argv[2:]\n"
                      "if not files or not all(os.path.isfile(f) for f in files): sys.exit(2)\n"
                      "json.dump({'version': '2.1.0', 'runs': [{'tool': {'driver': {'name': 'S'}}, 'results': []}]}, open(out, 'w'))\n",
                      encoding="utf-8")
    (root / "lib").mkdir()
    (root / "lib" / "a b.dart").write_text("int a() => 1;\n", encoding="utf-8")
    _lng_declare(root, [f"{_s.executable} {strict} {{LINT_SARIF_OUT}} {{LINT_FILES}}"], ext="dart")
    git("add", "-A")
    git("commit", "-m", "x")
    r = sp.run([_s.executable, GRAPHCTL, "lint-check", "--repo", str(root), "--smoke"], capture_output=True, text=True, timeout=60)
    check("冒煙把 {LINT_FILES} 換成專案裡的真檔(檔名含空白也行)→ 通過", r.returncode == 0, r.stdout[-300:] + r.stderr[-200:])
    # ★還沒 git add 的檔也要算★(r2 修正差異席):剛寫好第一支檔就先冒煙
    root2, _git2 = _lng_repo("gctl-smokefill2-")
    (root2 / "lib").mkdir()
    (root2 / "lib" / "first.dart").write_text("int a() => 1;\n", encoding="utf-8")
    _lng_declare(root2, [f"{_s.executable} {strict} {{LINT_SARIF_OUT}} {{LINT_FILES}}"], ext="dart")
    r2 = sp.run([_s.executable, GRAPHCTL, "lint-check", "--repo", str(root2), "--smoke"], capture_output=True, text=True, timeout=60)
    check("冒煙:還沒 git add 的檔也拿來換 → 通過", r2.returncode == 0, r2.stdout[-300:] + r2.stderr[-200:])
