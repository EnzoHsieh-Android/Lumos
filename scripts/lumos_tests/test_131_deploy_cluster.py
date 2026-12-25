# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_131_deploy_cluster:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


def t_deploy_spawn_signal_window():
    """開出 kubectl 之後、呼叫端登記之前收到 SIGTERM:那支(連同它的子程序)當場收掉、正常結束(SystemExit 0),不變孤兒。
    判準來源:代碼審 r1 資源席 r2 與同 repo 收工 lint 鉤子的做法(開程序期間收到的訊號先記下、開完補收);
    應抓到:處理器在開程序期間直接丟例外(程序沒人收)、或記下了卻沒補收(繼續往下跑)。"""
    lab = _DcLab()
    pids = None
    try:
        pf = lab.root / "kids-w.pid"
        lab.world("c1", "dev", {"sleep": 30, "out": "", "child": str(pf)})
        lab.scn_path.write_text(json.dumps(lab.scn), encoding="utf-8")
        code = ("import importlib.util, os, signal, subprocess, sys, time\n"
                "spec = importlib.util.spec_from_file_location('dvh', sys.argv[1])\n"
                "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n"
                "pf = sys.argv[2]\n"
                "m._exit_on_signals()\n"
                "real = subprocess.Popen\n"
                "def wrap(*a, **k):\n"
                "    p = real(*a, **k)\n"
                "    end = time.time() + 10\n"
                "    while time.time() < end:\n"            # 等假 kubectl 把子程序開好,訊號才送(才測得到「連子程序一起收」)
                "        try:\n"
                "            if len(open(pf).read().split()) == 2:\n"
                "                break\n"
                "        except OSError:\n"
                "            pass\n"
                "        time.sleep(0.02)\n"
                "    os.kill(os.getpid(), signal.SIGTERM)\n"
                "    time.sleep(0.05)\n"                    # 讓處理器一定在這裡(Popen 回來、還沒回到呼叫端)跑完
                "    return p\n"
                "m.subprocess.Popen = wrap\n"
                "m._spawn_kubectl(['--context', 'c1', '-n', 'dev', 'get', 'deployment'], None, dict(os.environ))\n"
                "sys.exit(3)\n")
        r = subprocess.run([sys.executable, "-c", code, str(_DH_HOOK), str(pf)], capture_output=True, text=True, timeout=60,
                           env=lab.env(), cwd=str(lab.repo))
        pids = _dc_pids(pf)
        alive = _dc_alive(pids)
        check("開程序到登記之間收到 SIGTERM:結束碼 0(當場 SystemExit 0、沒有繼續往下跑)、那支 kubectl 與它的子程序都不在",
              r.returncode == 0 and pids is not None and not alive, f"rc={r.returncode} pids={pids} alive={alive} {r.stderr[-300:]}")
    finally:
        _dc_reap(pids)
        lab.close()
    # 代碼審 r2 資源席的觀察:開程序期間記下訊號後,開程序丟的不是 OSError(例:ValueError)時,補收那步也要跑(不吞訊號、不帶例外追蹤結束)
    code2 = ("import importlib.util, os, signal, subprocess, sys, time\n"
             "spec = importlib.util.spec_from_file_location('dvh', sys.argv[1])\n"
             "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n"
             "m._exit_on_signals()\n"
             "def boom(*a, **k):\n"
             "    os.kill(os.getpid(), signal.SIGTERM)\n"
             "    time.sleep(0.05)\n"
             "    raise ValueError('boom')\n"
             "m.subprocess.Popen = boom\n"
             "m._spawn_kubectl(['version'], None, dict(os.environ))\n"
             "sys.exit(3)\n")
    r = subprocess.run([sys.executable, "-c", code2, str(_DH_HOOK)], capture_output=True, text=True, timeout=60)
    check("開程序期間收到 SIGTERM、開程序又丟 ValueError:結束碼 0、沒有例外追蹤(記下的訊號照樣補收)",
          r.returncode == 0 and "Traceback" not in r.stderr, f"rc={r.returncode} {r.stderr[-300:]}")
    print("  ✓ t_deploy_spawn_signal_window")


def t_deploy_cluster_odd_record_types():
    """[S16] 叢集補記的 context／namespace 不是字串、或名字清單夾了不是字串的元素:收工不丟例外、照常擋下沒收據的待驗收;
    context 怪的那筆整筆照留(要收據,不變放行),名字清單只留字串。判準來源:代碼審 r1 邊界席(TypeError 被吞成放行)。"""
    for label, kw, needle in (("context 是 list", {"context": ["c1"]}, "讀不出部署到哪裡(編號 x1)"),
                              ("namespace 是 dict", {"namespace": {"n": 1}}, "讀不出部署到哪裡(編號 x1)"),
                              ("名字清單夾 list", {"deployments": [["a"], "a"]}, "c1/dev(編號 x1)"),
                              ("名字清單全不是字串", {"deployments": [["a"]]}, "c1/dev(編號 x1)")):
        lab = _DcLab()
        try:
            lab.world("c1", "dev", {"a": "1"})
            lab.set_base("S", {("c1", "dev"): (time.time() - 60, {"a": "1"})})
            lab.pend("S", "m1", context="c1", namespace="qa", deployments=["w"], ts=time.time() - 100)
            lab.cpend("S", "x1", {"a": "1"}, **kw)
            rc, obj, raw = lab.stop("S", "p1")
            why = (obj or {}).get("reason") or ""
            check(f"S16 {label}:結束碼 0、沒有例外追蹤、照常擋下讀指令記的 c1/qa",
                  rc == 0 and "Traceback" not in raw and (obj or {}).get("decision") == "block" and "c1/qa" in why, f"{rc} {raw!r}")
            check(f"S16 {label}:那筆叢集補記照留、照常要求收據(不變成放行)", needle in why, why)
        finally:
            lab.close()
    print("  ✓ t_deploy_cluster_odd_record_types")


def t_deploy_cluster_future_baseline():
    """[S2] 叢集基準某目標的時刻比這次收工開始還晚(時鐘倒退或檔案被改):當基準失效,不補記、不擋,基準時刻推到這次。
    判準來源:代碼審 r1 正確性席 c3、邊界席 b2;Knot Resolver detect_time_jump 的做法。"""
    lab = _DcLab()
    try:
        lab.set_base("S", {("c1", "dev"): (time.time() + 3600, {"a": "3"})})
        lab.world("c1", "dev", {"a": "4"})
        t0 = time.time()
        rc, obj, raw = lab.stop("S", "p1")
        t1 = time.time()
        b = (lab.base("S") or {}).get("c1\tdev") or {}
        check("S2 基準時刻在未來、版本變了:不補記、不擋,基準換成這次讀到的、時刻是這次收工(不在未來)",
              rc == 0 and obj is None and lab.cluster_recs("S") == [] and b.get("deps") == {"a": [_dc_uid("a"), "4"]}
              and t0 - 1 <= b.get("ts", 0) <= t1, f"{rc} {raw!r} {lab.cluster_recs('S')} {b} t0={t0}")
    finally:
        lab.close()
    print("  ✓ t_deploy_cluster_future_baseline")


def t_deploy_cluster_long_kubeconfig():
    """[S12] 鉤子環境的 KUBECONFIG 很長(4000 位元組):叢集補記照常寫得出來並擋下;補記不帶 KUBECONFIG(沒有讀者用它)。
    判準來源:代碼審 r1 正確性席 c1(一行放不下,補記永遠寫不出來)。"""
    lab, _T = _dc_change_lab()
    try:
        lab.xenv = {"KUBECONFIG": "/k" * 2000}
        hit, why = lab.blocked("S", "p1")
        recs = lab.cluster_recs("S")
        check("S12 長 KUBECONFIG:補記一筆、kubeconfig_env 是 None、擋下", hit is True and len(recs) == 1 and recs[0].get("kubeconfig_env") is None
              and "c1/dev" in why, f"{hit} {recs} {why[:300]}")
        check("S12 長 KUBECONFIG:擋下訊息的驗收指令不帶 KUBECONFIG=", "KUBECONFIG=" not in why, why)
    finally:
        lab.close()
    print("  ✓ t_deploy_cluster_long_kubeconfig")


def t_deploy_cluster_other_repo_kept():
    """[S2] 叢集基準存回時:這次沒讀到的目標(不分 repo)原樣保留,但只留時刻不到 7 天、又不在未來的。
    判準來源:代碼審 r1 通才席 g1(回到那個 repo 時被當第一次讀、漏比);r2 通才席 g2(同 repo 沒選到的也一樣)。"""
    lab = _DcLab()
    try:
        now = time.time()
        other = str(lab.root / "repoA")
        dep = {"a": [_dc_uid("a"), "1"]}
        data = {"repos": {
            other: {"targets": {"c1\tdev": {"ts": now - 60, "deps": dep}, "c1\told": {"ts": now - 8 * 86400, "deps": dep},
                                "c1\tfut": {"ts": now + 3600, "deps": dep}}},
            str(lab.repo): {"targets": {"c1\tdev": {"ts": now - 60, "deps": dep}, "c9\tgone": {"ts": now - 60, "deps": dep}}}}}
        lab.basefile("S").write_text(json.dumps(data), encoding="utf-8")
        lab.world("c1", "dev", {"a": "1"})
        rc, obj, raw = lab.stop("S", "p1")
        got = json.loads(lab.basefile("S").read_text(encoding="utf-8"))["repos"]
        check("S2 名單外的 repoA:1 分鐘前的目標原樣搬過來(時刻與內容不變)",
              rc == 0 and got.get(other, {}).get("targets", {}).get("c1\tdev") == {"ts": now - 60, "deps": dep}, f"{rc} {raw!r} {got}")
        check("S2 名單外的 repoA:8 天前與在未來的目標修剪掉", sorted(got.get(other, {}).get("targets", {})) == ["c1\tdev"], str(got))
        mine = got.get(str(lab.repo), {}).get("targets", {})
        check("S2 名單內的 repo:這次沒選到的 c9/gone(1 分鐘前)也原樣保留,選到的 c1/dev 換成這次讀到的",
              sorted(mine) == ["c1\tdev", "c9\tgone"] and mine["c9\tgone"] == {"ts": now - 60, "deps": dep}, str(got))
    finally:
        lab.close()
    print("  ✓ t_deploy_cluster_other_repo_kept")


def t_deploy_cluster_unselected_kept():
    """[S2] 同一個 repo 的清單列了 7 個目標(超過一次最多讀 6 個):沒讀到的第 7 個基準保留;下次輪到它讀、版本變了照常補記。
    判準來源:代碼審 r2 通才席 g2(被擠出前 6 個的基準被刪,回來時當第一次讀、漏比);應抓到:只保留這次讀到的目標。"""
    lab = _DcLab(targets=tuple(("c1", f"n{i}") for i in range(1, 8)))
    try:
        now = time.time()
        lab.set_base("S", {("c1", "n7"): (now - 60, {"a": "1"})})
        for i in range(1, 8):
            lab.world("c1", f"n{i}", {"a": "1"})
        rc, obj, raw = lab.stop("S", "p1")
        b = lab.base("S") or {}
        check("S2 第一次收工:讀了前 6 個、第 7 個沒讀,它的基準原樣保留",
              rc == 0 and len(lab.reads()) == 6 and b.get("c1\tn7", {}).get("ts") == now - 60, f"{rc} {raw!r} {lab.reads()} {sorted(b)}")
        lab.setlist(targets=tuple(("c1", f"n{i}") for i in range(2, 8)))
        lab.world("c1", "n7", {"a": "2"})
        hit, why = lab.blocked("S", "p2")
        recs = [r for r in lab.cluster_recs("S") if r.get("namespace") == "n7"]
        check("S2 下次輪到第 7 個:版本從 1 變 2,照常補記並擋下", hit is True and len(recs) == 1 and recs[0].get("revisions") == {"a": "2"},
              f"{hit} {recs} {why[:300]}")
    finally:
        lab.close()
    print("  ✓ t_deploy_cluster_unselected_kept")


def t_deploy_cluster_base_size_trim():
    """[S2] 保留的舊目標加起來讓叢集基準超過 2 MB:從保留的目標裡先丟時刻最舊的,直到放得下;這次讀到的不丟,基準照常往前推。
    判準來源:代碼審 r2 正確性席 c1、通才席 g1(整份不寫 → 基準卡住、同樣變化每次收工重複補記);
    做法照 TTL 快取加大小上限的常見做法(先丟過期、再丟最舊)。應抓到:超過上限整份不寫、丟到這次讀到的、丟錯順序。"""
    lab = _DcLab()
    try:
        now = time.time()
        other = str(lab.root / "repoA")
        # 舊基準要讀得進來(讀檔本身有 2 MB 上限),所以造成「剛好在上限下 80 位元組」,再由這次讀到的 c1/dev 把整份推過上限
        cap = 2 * 1024 * 1024
        big = {f"d{i:05d}": [_dc_uid(f"d{i:05d}"), "1"] for i in range(11500)}
        tg = {f"c1\tx{k}": {"ts": now - 300 + 100 * k, "deps": dict(big)} for k in range(3)}
        data = {"repos": {other: {"targets": tg}}}
        tg["c1\tx2"]["deps"]["pad"] = [_dc_uid("pad"), ""]
        tg["c1\tx2"]["deps"]["pad"][1] = "1" * (cap - 80 - len(json.dumps(data, ensure_ascii=False).encode("utf-8")))
        lab.basefile("S").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        sz0 = lab.basefile("S").stat().st_size
        check("S2 大小前置:舊基準在上限下 80 位元組(讀得進來)", sz0 == cap - 80, str(sz0))
        lab.world("c1", "dev", {"a": "1"})
        t0 = time.time()
        rc, obj, raw = lab.stop("S", "p1")
        size = lab.basefile("S").stat().st_size
        got = json.loads(lab.basefile("S").read_text(encoding="utf-8"))["repos"]
        keep = sorted(got.get(other, {}).get("targets", {}))
        mine = (got.get(str(lab.repo), {}).get("targets", {})).get("c1\tdev", {})
        check("S2 大小:基準寫成功、不超過 2 MB,這次讀到的 c1/dev 在、時刻推到這次",
              rc == 0 and size <= 2 * 1024 * 1024 and mine.get("ts", 0) >= t0 - 1, f"{rc} {raw!r} size={size} {mine.get('ts')} t0={t0}")
        check("S2 大小:丟的是最舊的 x0,較新的 x1、x2 留著", keep == ["c1\tx1", "c1\tx2"], str(keep))
    finally:
        lab.close()
    # 同一個目標被好幾個 repo 列時,這次讀到的那份會照 repo 數重複,只算這次讀到的就可能超過上限:這時舊的丟光也不丟這次讀到的,整份不寫
    m = _load_hook_mod("dvh_fit", "deploy-verify-hook.py")
    huge = {f"d{i:05d}": ["0" * 36, "1" * 20] for i in range(40000)}
    repos = {"/r1": {"targets": {"c1\tdev": {"ts": 100.0, "deps": huge}}}, "/r0": {"targets": {"c1\told": {"ts": 50.0, "deps": {"a": ["0" * 36, "1"]}}}}}
    check("S2 大小:只算這次讀到的就超過 2 MB → 回 None(整份不寫),不把這次讀到的丟掉換成寫得下",
          m._fb_fit(repos, {("/r1", "c1\tdev")}) is None, str(sorted(repos)))
    # 同一件事走整條收工:三個 repo 都列同樣 6 個目標、每個 500 個長名字,這次讀到的照 repo 數重複後約 2.7 MB:整份不寫、舊基準原樣、記存活事件
    lab = _DcLab()
    try:
        tg6 = tuple(("c1", f"n{i}") for i in range(1, 7))
        lab.setlist(True, tg6)
        for nm in ("two", "three"):
            rp = lab.root / nm
            rp.mkdir()
            subprocess.run(["git", "init", "-q", str(rp)], check=True, capture_output=True)
            (rp / ".lumos").mkdir()
            (rp / ".lumos" / "config.json").write_text("{}", encoding="utf-8")
            lab.setlist(True, tg6, repo=rp)
            lab.pend("S", "t" + nm, context="c1", namespace="qa", repo=str(rp), deployments=["x"])
            lab.rcpt(context="c1", namespace="qa", repo=str(rp))
        for c, n in tg6:
            lab.world(c, n, {("a" * 240) + f"-{n}-{i:04d}": "1" for i in range(500)})
        lab.set_base("S", {("c9", "old"): (time.time() - 60, {"a": "1"})})
        before = lab.basefile("S").read_bytes()
        rc, obj, raw = lab.stop("S", "p1")
        check("S2 大小(整條收工):6 個目標都讀到、三個 repo 份超過 2 MB → 舊基準原樣、存活事件說明整份沒寫",
              rc == 0 and len(lab.reads()) == 6 and lab.basefile("S").read_bytes() == before and "整份沒寫" in lab.events_text(),
              f"{rc} {raw!r} reads={len(lab.reads())} {lab.last_event()}")
    finally:
        lab.close()
    print("  ✓ t_deploy_cluster_base_size_trim")


def t_deploy_cluster_sweeps_old_files():
    """[S2] 開了叢集保底的收工會清掉快取目錄裡超過 7 天沒改的別會談 .cluster.json 與 .cluster.*.tmp,7 天內的留著。
    清理走的是收工先呼叫的共用快取目錄函式(它清整個目錄超過 7 天的檔),不是另寫一套;這支守住「叢集基準檔有清理路徑」。
    判準來源:代碼審 r1 通才席 g2(基準檔與暫存檔長期累積);應抓到:收工不再經過那個共用函式。"""
    lab = _DcLab()
    try:
        lab.world("c1", "dev", {"a": "1"})
        d = lab.cache()
        old = time.time() - 8 * 86400
        day = time.time() - 86400
        for name, ts in (("o1.cluster.json", old), ("o1.cluster.abc123.tmp", old), ("o2.cluster.json", day)):
            (d / name).write_text("{}", encoding="utf-8")
            os.utime(d / name, (ts, ts))
        rc, obj, raw = lab.stop("S", "p1")
        left = sorted(p.name for p in d.iterdir())
        check("S2 清理:8 天前的別會談 .cluster.json 與 .cluster.*.tmp 刪掉",
              rc == 0 and "o1.cluster.json" not in left and "o1.cluster.abc123.tmp" not in left, f"{rc} {raw!r} {left}")
        check("S2 清理:1 天前的別會談 .cluster.json 還在", "o2.cluster.json" in left, str(left))
        check("S2 清理:這個會談自己的基準照常寫好", lab.base("S") is not None, str(left))
    finally:
        lab.close()
    print("  ✓ t_deploy_cluster_sweeps_old_files")


def t_deploy_cluster_rev_rule_matches_main():
    """鉤子的版本註記正規化(_fb_rev)與主程式寫收據用的(_dv_norm_rev)同一組語料輸出逐一相同,而且各自等於人工確認的預期值。
    判準來源:計劃〈做法〉「1 到 20 個數字,其他記空字串」;代碼審 r1 整合席 i1、架構對齊席 a1(兩份複本沒有守同步)。"""
    corpus = ["", "0", "007", "1", "9" * 20, "1" * 21, "-1", "v3", "１", " 1", "1\n", None, 1, []]
    want = ["", "0", "007", "1", "9" * 20, "", "", "", "", "", "", "", "", ""]
    code = ("import importlib.util, json, sys\n"
            "from importlib.machinery import SourceFileLoader\n"
            "def load(n, p):\n"
            "    s = importlib.util.spec_from_file_location(n, p, loader=SourceFileLoader(n, p))\n"
            "    m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m\n"
            "h, g = load('dvh', sys.argv[1]), load('lm', sys.argv[2])\n"
            f"corpus = {corpus!r}\n"
            "print(json.dumps([[h._fb_rev(x), g._dv_norm_rev(x)] for x in corpus]))\n")
    r = subprocess.run([sys.executable, "-c", code, str(_DH_HOOK), GRAPHCTL], capture_output=True, text=True, timeout=120)
    try:
        got = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        got = None
    check("版本註記:語料跑得起來", isinstance(got, list) and len(got) == len(corpus), f"{r.returncode} {r.stdout[-300:]} {r.stderr[-300:]}")
    got = got or []
    check("版本註記:鉤子 _fb_rev 等於預期值", [h for h, _m in got] == want, str(list(zip(corpus, [h for h, _m in got]))))
    check("版本註記:主程式 _dv_norm_rev 等於預期值", [m for _h, m in got] == want, str(list(zip(corpus, [m for _h, m in got]))))
    check("版本註記:兩邊逐一相同", all(h == m for h, m in got), str(got))
    print("  ✓ t_deploy_cluster_rev_rule_matches_main")


def t_deploy_cluster_read_stdin_null():
    """[S2] 讀叢集時 kubectl 的標準輸入接 /dev/null(要人輸入的憑證外掛直接報錯、不停住):事件 JSON 照平常從標準輸入餵進鉤子。
    判準來源:計劃〈做法〉;代碼審 r1 整合席 i2(拿掉 stdin=DEVNULL 照綠)。"""
    lab = _DcLab()
    try:
        probe = lab.root / "stdin.json"
        lab.world("c1", "dev", {"out": f"a\t{_dc_uid('a')}\t1\n", "stdin": str(probe)})
        rc, obj, raw = lab.stop("S", "p1")
        got = json.loads(probe.read_text(encoding="utf-8")) if probe.exists() else None
        check("S2 讀叢集的 kubectl 標準輸入是 /dev/null、不是終端機、一讀就 EOF",
              rc == 0 and got == {"null": True, "tty": False, "eof": True}, f"{rc} {raw!r} {got}")
    finally:
        lab.close()
    print("  ✓ t_deploy_cluster_read_stdin_null")


def t_deploy_cluster_read_edges():
    """[S5][S16] 讀叢集的邊界:一個目標超過 500 個 Deployment 算讀不到(剛好 500 照讀)、輸出結尾沒換行算讀不到、
    兩個 repo 列同一個目標只開一支 kubectl、叢集補記的名字部分被刪只對剩下的要求收據。判準來源:計劃〈做法〉;代碼審 r1 整合席 i4。"""
    lab = _DcLab(targets=[("c1", "n1"), ("c1", "n2")])
    try:
        T0 = time.time() - 1000
        many = {f"d{i:03d}": "1" for i in range(500)}
        lab.set_base("S", {("c1", "n1"): (T0, {"d000": "1"}), ("c1", "n2"): (T0, many)})
        lab.world("c1", "n1", {"out": "".join(f"d{i:03d}\t{_dc_uid(f'd{i:03d}')}\t2\n" for i in range(501))})
        lab.world("c1", "n2", many)
        rc, obj, raw = lab.stop("S", "p1")
        base = lab.base("S") or {}
        b1, b2 = base.get("c1\tn1", {}), base.get("c1\tn2", {})
        check("S5 501 個 Deployment:那個目標算讀不到(不補記、基準時刻不動)",
              rc == 0 and obj is None and lab.cluster_recs("S") == [] and b1.get("ts") == T0, f"{rc} {raw!r} {b1}")
        check("S5 剛好 500 個:照常讀(基準時刻往前、500 個都在)", b2.get("ts", 0) > T0 and len(b2.get("deps", {})) == 500, str(b2.get("ts")))
    finally:
        lab.close()
    lab = _DcLab()
    try:
        T0 = time.time() - 1000
        lab.set_base("S", {("c1", "dev"): (T0, {"a": "3"})})
        lab.world("c1", "dev", {"out": f"a\t{_dc_uid('a')}\t4"})
        rc, obj, raw = lab.stop("S", "p1")
        check("S5 輸出結尾沒換行:整個目標讀不到(不補記、基準時刻不動)",
              rc == 0 and obj is None and lab.cluster_recs("S") == [] and lab.base("S")["c1\tdev"]["ts"] == T0, f"{rc} {raw!r} {lab.base('S')}")
    finally:
        lab.close()
    lab = _DcLab()
    try:
        two = lab.root / "two"
        two.mkdir()
        subprocess.run(["git", "init", "-q", str(two)], check=True, capture_output=True)
        (two / ".lumos").mkdir()
        (two / ".lumos" / "config.json").write_text("{}", encoding="utf-8")
        lab.setlist(True, [("c1", "dev")], repo=two)
        lab.pend("S", "t1", context="c1", namespace="qa", repo=str(two), deployments=["x"])
        lab.rcpt(context="c1", namespace="qa", repo=str(two))
        lab.world("c1", "dev", {"a": "1"})
        rc, obj, raw = lab.stop("S", "p1")
        check("S5 兩個 repo 列同一個目標 c1/dev:只開一支 kubectl,讀到的結果兩個 repo 的基準都有",
              rc == 0 and len(lab.reads()) == 1 and (lab.base("S") or {}).get("c1\tdev") is not None
              and (lab.base("S", repo=two) or {}).get("c1\tdev") is not None, f"{rc} {raw!r} {lab.reads()}")
    finally:
        lab.close()
    lab = _DcLab()
    try:
        lab.cpend("S", "k1", {"aa": "4", "bb": "4"})
        lab.world("c1", "dev", {"aa": "4"})
        lab.set_base("S", {("c1", "dev"): (time.time() - 60, {"aa": "4"})})
        hit, why = lab.blocked("S", "p1")
        check("S16 叢集補記 aa、bb,這次讀到只剩 aa:擋下,驗收指令只點 aa", hit is True and "deployment/aa" in why and "deployment/bb" not in why,
              f"{hit} {why}")
    finally:
        lab.close()
    print("  ✓ t_deploy_cluster_read_edges")


# ---------------------------------------------------------------------------
# 記帳依據判讀與誤報紀錄(Projects/記帳依據判讀與誤報紀錄_計劃,2026-12-15):代碼審記帳時逐條判席報告每個發現的「依據:」行、
# 記誤報、載體記帳時列沒去向的密鑰命中、gov --stats 誤報段;條款 S1 到 S14 一條一支。帳在臨時專案的 docs/,證據包用真的 _evidence_pack_build 造。
# ---------------------------------------------------------------------------
class _rbj_since:
    """暫時改 LUMOS_REVIEW_BASIS_SINCE(記帳依據判讀 範圍 8 生效日);離開時還原測試總檔的預設(比照 _fs_since)。"""
    def __init__(self, val):
        self.val = val

    def __enter__(self):
        self.old = _os_mod.environ.get("LUMOS_REVIEW_BASIS_SINCE")
        _os_mod.environ["LUMOS_REVIEW_BASIS_SINCE"] = self.val
        return self

    def __exit__(self, *a):
        if self.old is None:
            _os_mod.environ.pop("LUMOS_REVIEW_BASIS_SINCE", None)
        else:
            _os_mod.environ["LUMOS_REVIEW_BASIS_SINCE"] = self.old


_RBJ_ON = "2000-01-01T00:00:00+08:00"   # 生效日推到很早:新迴圈一律在生效後
_RBJ_OLD = "src/old.py"                 # base、head 都沒動的 10 行檔
_RBJ_PAY = "src/pay.py"                 # head 改了第 2 行
_RBJ_FIELDS = ("basis_items", "basis_total", "basis_rev", "evidence_path", "evidence_sha256", "false_positives", "false_positives_total")
_RBJ_ROWS = (("lint:*", "checked"), ("secret-scan", "checked"), ("pitfalls", "checked"), ("pitfalls-stack", "checked"))


def _rbj_repo(cfg=None, base_files=None, head_files=None, exec_files=()):
    """臨時 git 專案(圖譜 docs/kg-knowledge、審查帳與治理帳在 docs/,同 _nh_repo):main 上 base 提交有 src/old.py(10 行)、
    src/pay.py、src/link.py(指 old.py 的符號連結)、scripts/a.py;head 提交改 src/pay.py 第 2 行、加 src/new.py。
    base_files / head_files:另外放進 base / head 提交的檔({路徑: 內容})。exec_files:base 提交前改成可執行(模式 100755)的路徑。
    回 dict(root, v, base, head, snap)。"""
    root = _nh_repo(cfg)
    _nh_git(root, "config", "core.fileMode", "true")
    _nh_file(root, _RBJ_OLD, "".join(f"line{i}\n" for i in range(1, 11)))
    _nh_file(root, _RBJ_PAY, "def pay(x):\n    return x\n")
    _nh_file(root, "scripts/a.py", "x = 1\n")
    _os_mod.symlink("old.py", root / "src" / "link.py")
    for rel, body in (base_files or {}).items():
        _nh_file(root, rel, body)
    for rel in exec_files:
        _os_mod.chmod(root / rel, 0o755)
    _nh_commit(root, "base")
    _nh_git(root, "branch", "-M", "main")
    base = _evp_head(root)
    _nh_file(root, _RBJ_PAY, "def pay(x):\n    return x + 1\n")
    _nh_file(root, "src/new.py", "y = 2\n")
    for rel, body in (head_files or {}).items():
        _nh_file(root, rel, body)
    _nh_commit(root, "head")
    head = _evp_head(root)
    snap = root / "governance" / "review-reports" / "snap" / "r1-snapshot.patch"
    snap.parent.mkdir(parents=True, exist_ok=True)
    snap.write_text(_MR_SNAP, encoding="utf-8")
    return {"root": root, "v": root / "docs" / "kg-knowledge", "base": base, "head": head, "snap": snap}


def _rbj_dispatch(ctx, lid, rnd, head=None):
    """派工單 governance/review-reports/<迴圈>/<輪>-dispatch.json,base_commit 預設是 head 提交(派工當下的 HEAD)。"""
    import json as _j
    d = ctx["root"] / "governance" / "review-reports" / lid
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{rnd}-dispatch.json").write_text(_j.dumps({"base_commit": head or ctx["head"]}), encoding="utf-8")


def _rbj_pack(m, ctx, rel, items=(), rows=None, base=None, head=None, mutate=None):
    """用真的 _evidence_pack_build 造證據包、寫進 rel → (--evidence 的值, 證據包物件)。mutate(物件) 改完再重新序列化(造壞形狀)。"""
    import json as _j
    rows = [{"source": s, "state": st, "detail": ""} for s, st in _RBJ_ROWS] if rows is None else rows
    data = m._evidence_pack_build(base or ctx["base"], head or ctx["head"], rows, [dict(x) for x in items])
    if mutate is not None:
        doc = _j.loads(data.decode("utf-8"))
        mutate(doc)
        data = _j.dumps(doc, ensure_ascii=False).encode("utf-8")
    return _evp_write_pack(ctx["root"], data, rel), _j.loads(data.decode("utf-8"))


def _rbj_report(findings, top=None, head="", tail=""):
    """findings: [(等級, 內文)…] → 正規化過的席報告:檔級行、head、每條一段 ## Fn 加一行 severity 加內文、tail。"""
    top = top or max((s for s, _b in findings), key=_MR_ORDER.get)
    return f"severity: {top}\n{head}" + "".join(f"## F{i}\nseverity: {s}\n{b}" for i, (s, b) in enumerate(findings, 1)) + tail


def _rbj_rec(ctx, lid, text, sev, ev=None, rnd="r1", auditor="正確性-sonnet", carrier=None, name=None, extra=(), path=None):
    """寫一份席報告(預設放 governance/review-reports/<迴圈>/<輪>-<席名>.md)並記帳;carrier="c1,c2" 時記成載體(全折)。→ (結果, 報告路徑)。"""
    p = path or ctx["root"] / "governance" / "review-reports" / lid / f"{rnd}-{name or auditor}.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    snap = ctx["snap"]
    args = ["canary", "record", "none", "--loop", lid, "--round", rnd, "--auditor", auditor, "--severity", sev,
            "--report", str(p), "--snapshot", str(snap), "--spec", str(snap), "--reviewed", _sha256_of(snap)]
    if ev is not None:
        args += ["--evidence", ev]
    if carrier:
        args += ["--findings-set", carrier, "--folded-set", carrier, "--accepted-set", "none", "--refuted-set", "none"]
    return run(ctx["v"], *args, *extra), p


def _rbj_last(ctx, lid):
    rows = _mr_rows(ctx["root"], lid)
    return rows[-1] if rows else {}


def _rbj_items(row):
    return {it.get("n"): it for it in row.get("basis_items") or [] if isinstance(it, dict)}


def _rbj_events(ctx, tag):
    """治理帳裡 note 含 tag 的 canary warned 事件。"""
    import json as _j
    p = ctx["root"] / "docs" / ".governance-log.jsonl"
    if not p.exists():
        return []
    out = []
    for ln in p.read_text(encoding="utf-8").splitlines():
        try:
            d = _j.loads(ln)
        except ValueError:
            continue
        if isinstance(d, dict) and d.get("gate") == "canary" and d.get("kind") == "warned" and tag in str(d.get("note") or ""):
            out.append(d)
    return out


def _rbj_inproc(m, ctx, lid, text, sev, ev=None, rnd="r1", auditor="內部-sonnet"):
    """同一個程序裡呼叫 cmd_canary 記一筆席位帳(測試要換掉模組裡的函式時用)→ (rc, stdout, stderr)。"""
    import contextlib as _cl
    import io as _io
    p = ctx["root"] / "governance" / "review-reports" / lid / f"{rnd}-{auditor}.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    out, err = _io.StringIO(), _io.StringIO()
    with _cl.redirect_stdout(out), _cl.redirect_stderr(err):
        rc = m.cmd_canary(m.Env(ctx["v"]), "none", auditor=auditor, loop=lid, severity=sev, round_id=rnd, report=str(p),
                          snapshot=str(ctx["snap"]), spec=str(ctx["snap"]), reviewed=_sha256_of(ctx["snap"]), evidence=ev)
    return rc, out.getvalue(), err.getvalue()


def _rbj_lines(text, word):
    return [ln for ln in str(text).splitlines() if word in ln]


def t_basis_item_block_bounds():
    """[記帳依據判讀 S1] 依據行只用 severity 宣告行切區塊、不讀標題:寫在下一條 severity 行之後的算下一條(中間隔子標題照算);
    寫在第一條之前、圍欄內的不算;行首不是依據寫法的行(例如 `總結:依據: E…`)不算——總結句行與引句行一定以「總結」「引句」這類字開頭,
    過不了依據行的行首比對(_REVIEW_BASIS_LINE_RE 的 fullmatch),所以沒有另一道總結句、引句排除;`- **依據:** E…`、`1. 依據:E…`(全形冒號)都認得;
    clean 不判但佔序號;一行沒依據加一行判不了記判不了、再多一行有依據記有;設計審迴圈不判、不寫新欄位。預期值:計劃〈預期值表〉S1。
    應抓到的錯:照標題找範圍、依據算給上一條、圍欄被讀進去、行首比對放鬆成整行搜尋(總結句裡的依據被算)、全形冒號或粗體寫法認不得、
    clean 進帳或不佔序號、狀態優先序錯(判不了蓋過有)、設計審也判。"""
    import shutil as _sh
    m = _lng_module()
    ctx = _rbj_repo()
    try:
        lid = "code-rb-s1"
        _rbj_dispatch(ctx, lid, "r1")
        ev, doc = _rbj_pack(m, ctx, f"governance/review-reports/{lid}/r1-evidence.json",
                           [{"source": "pitfalls", "rule": "資源", "file": _RBJ_PAY, "line": 2}])
        eid = doc["items"][0]["id"]
        fence = "```\nTraceback: boom\n```\n"
        text = _rbj_report([
            ("minor", f"只有描述,沒寫依據。\n總結:依據: {eid}\n```\n依據: {eid}\n```\n"),
            ("minor", f"#### 子標題\n- **依據:** {eid}\n"),
            ("minor", f"1. 依據：{eid}\n"),
            ("clean", f"依據: {eid}\n"),
            ("major", f"依據: repro: python3 x.py\n依據: {eid}\n"),
            ("minor", f"依據: repro: python3 x.py\n依據: {eid}\n依據: repro: python3 y.py\n\n{fence}"),
        ], head=f"依據: {eid}\n")
        with _rbj_since(_RBJ_ON):
            r, _p = _rbj_rec(ctx, lid, text, "major", ev=ev)
            check("★前置★ S1 帶證據包記帳 rc0", r.returncode == 0, r.stderr[-500:])
            row = _rbj_last(ctx, lid)
            it = _rbj_items(row)
            check("S1 序號照 severity 行(clean 佔序號、不進帳):1、2、3、5、6", sorted(it) == [1, 2, 3, 5, 6], str(sorted(it)))
            check("S1 basis_total 不含 clean = 5", row.get("basis_total") == 5, str(row.get("basis_total")))
            check("S1 第 1 條:檔首、行首不是依據寫法的 `總結:依據:`、圍欄裡的依據都不算 → 沒依據", it.get(1, {}).get("state") == "none", str(it.get(1)))
            check("S1 第 2 條:隔 #### 子標題的 `- **依據:** E…` → 有、種類 E",
                  it.get(2, {}).get("state") == "has" and it.get(2, {}).get("kind") == "E", str(it.get(2)))
            check("S1 第 3 條:`1. 依據:E…`(全形冒號)→ 有", it.get(3, {}).get("state") == "has", str(it.get(3)))
            check("S1 第 5 條(帶證據包):repro 沒圍欄加一行合格 E → 有", it.get(5, {}).get("state") == "has", str(it.get(5)))
            check("S1 第 6 條 → 有", it.get(6, {}).get("state") == "has", str(it.get(6)))
            check("S1 等級照原報", it.get(5, {}).get("sev") == "major" and it.get(1, {}).get("sev") == "minor", str(it))
            r, _p = _rbj_rec(ctx, lid, text, "major", auditor="邊界-sonnet")
            check("★前置★ S1 不帶證據包記帳 rc0", r.returncode == 0, r.stderr[-500:])
            it = _rbj_items(_rbj_last(ctx, lid))
            check("S1 第 5 條(沒證據包):repro 沒圍欄(沒依據)加 E(判不了)→ 判不了",
                  it.get(5, {}).get("state") == "undetermined" and it.get(5, {}).get("why") == "missing", str(it.get(5)))
            check("S1 第 6 條(沒證據包):再多一行有圍欄的 repro → 有、種類 repro",
                  it.get(6, {}).get("state") == "has" and it.get(6, {}).get("kind") == "repro", str(it.get(6)))
            check("S1 第 2 條(沒證據包)→ 判不了", it.get(2, {}).get("state") == "undetermined", str(it.get(2)))
            r, _p = _rbj_rec(ctx, "rb-s1-design", text, "major", ev=ev)
            row = _rbj_last(ctx, "rb-s1-design")
            check("S1 設計審迴圈:記帳 rc0、七個新欄位一個都沒有", r.returncode == 0 and not any(k in row for k in _RBJ_FIELDS),
                  r.stderr[-300:] + str(sorted(row)))
            check("S1 設計審迴圈:不印依據提示", not _rbj_lines(r.stderr, "沒依據"), r.stderr[-300:])
            # 代碼審 r3 邊界席:行首寫法(計劃範圍 1:列表符號 - * + 或 數字.、行首可有空白、粗體只包標籤)與依據值寫法(file: 不帶反引號、全形冒號)
            forms = (("minor", f"**依據**: repro: python3 b.py\n\n{fence}", "repro", "粗體只包標籤、冒號在外"),
                     ("minor", f"* 依據: {eid}\n", "E", "列表符號 *"), ("minor", f"+ 依據: {eid}\n", "E", "列表符號 +"),
                     ("minor", f"   依據: repro: python3 i.py\n\n{fence}", "repro", "行首縮排三格"),
                     ("minor", f"依據: file: {_RBJ_OLD}:3\n", "file", "file: 不帶反引號"),
                     ("minor", f"依據: repro：python3 w.py\n\n{fence}", "repro", "repro 接全形冒號"))
            r, _p = _rbj_rec(ctx, lid, _rbj_report([(s, b) for s, b, _k, _l in forms]), "minor", ev=ev, auditor="寫法-sonnet")
            it = _rbj_items(_rbj_last(ctx, lid))
            check("★前置★ S1 寫法那份記帳 rc0", r.returncode == 0, r.stderr[-300:])
            for n, (_s, _b, kind, label) in enumerate(forms, 1):
                check(f"S1 {label} → 有、種類 {kind}", it.get(n, {}).get("state") == "has" and it.get(n, {}).get("kind") == kind, str(it.get(n)))
    finally:
        _sh.rmtree(ctx["root"], ignore_errors=True)


def t_basis_unknown_evidence_id():
    """[記帳依據判讀 S2] 依據寫的證據編號不在 --evidence 那份證據包裡 → 沒依據;在裡面的 → 有;只差 -2 尾碼的不算同一筆。
    預期值:計劃〈預期值表〉S2。應抓到的錯:只看編號形狀不查證據包、前綴比對(E…-2 當成 E…)。"""
    import shutil as _sh
    m = _lng_module()
    ctx = _rbj_repo()
    try:
        lid = "code-rb-s2"
        _rbj_dispatch(ctx, lid, "r1")
        ev, doc = _rbj_pack(m, ctx, f"governance/review-reports/{lid}/r1-evidence.json",
                           [{"source": "pitfalls", "rule": "資源", "file": _RBJ_PAY, "line": 2}])
        eid = doc["items"][0]["id"]
        text = _rbj_report([("minor", "依據: E000000000000\n"), ("minor", f"依據: {eid}\n"), ("minor", f"依據: {eid}-2\n")])
        with _rbj_since(_RBJ_ON):
            r, _p = _rbj_rec(ctx, lid, text, "minor", ev=ev)
        it = _rbj_items(_rbj_last(ctx, lid))
        check("★前置★ S2 記帳 rc0", r.returncode == 0, r.stderr[-400:])
        check("S2 E000000000000 不在證據包 → 沒依據、種類 E", it.get(1, {}).get("state") == "none" and it.get(1, {}).get("kind") == "E", str(it.get(1)))
        check("S2 在證據包裡的編號 → 有", it.get(2, {}).get("state") == "has", str(it.get(2)))
        check("S2 只差 -2 尾碼的編號 → 沒依據", it.get(3, {}).get("state") == "none", str(it.get(3)))
    finally:
        _sh.rmtree(ctx["root"], ignore_errors=True)


def t_basis_rule_must_exist():
    """[記帳依據判讀 S3] rule:<代號> 要是證據包某筆的 rule、內建題庫的題目編號或類別,或 head 樹裡那篇計劃定義得到的 [S<n>];
    都不是 → 沒依據。只在工作目錄(沒進 head)的計劃不算。預期值:計劃〈預期值表〉S3。
    應抓到的錯:任何 rule: 都算有、題庫或類別漏查、計劃條款讀工作目錄而不是 head 樹、條款沒定義也算有。"""
    import shutil as _sh
    m = _lng_module()
    plan = "# 測試計劃\n\n## 驗收條款\n\n- [S1] 當甲應乙 [test:t_x]\n"
    ctx = _rbj_repo(head_files={"docs/kg-knowledge/Projects/測試計劃_計劃.md": plan, "docs/kg-knowledge/Projects/caf\u00e9_計劃.md": plan})
    try:
        (ctx["v"] / "Projects" / "工作樹計劃_計劃.md").write_text("# 工作樹\n\n- [S3] 只在工作目錄\n", encoding="utf-8")
        lid = "code-rb-s3"
        _rbj_dispatch(ctx, lid, "r1")
        ev, _doc = _rbj_pack(m, ctx, f"governance/review-reports/{lid}/r1-evidence.json",
                            [{"source": "pitfalls", "rule": "pack-rule-x", "file": _RBJ_PAY, "line": 2}])
        cases = (("rule:no-such-rule", "none"), ("rule:kt-compose", "has"), ("rule:Projects/證據先行代碼審_計劃#S3", "none"),
                 ("rule:pack-rule-x", "has"), ("rule:payment", "has"), ("rule:Projects/測試計劃_計劃#S1", "has"),
                 ("rule:Projects/測試計劃_計劃#S9", "none"), ("rule:Projects/工作樹計劃_計劃#S3", "none"),
                 ("rule:Projects/../Projects/測試計劃_計劃#S1", "none"), ("rule:Projects/./測試計劃_計劃#S1", "has"),
                 ("rule:Projects/" + unicodedata.normalize("NFD", "caf\u00e9_計劃") + "#S1", "has"),
                 ("rule：kt-compose", "has"), ("rule:Projects/測試計劃_計劃.md#S1", "has"))   # 代碼審 r3 邊界席:全形冒號、計劃名帶 .md 不再補
        text = _rbj_report([("minor", f"依據: {c}\n") for c, _w in cases])
        with _rbj_since(_RBJ_ON):
            r, _p = _rbj_rec(ctx, lid, text, "minor", ev=ev)
        check("★前置★ S3 記帳 rc0", r.returncode == 0, r.stderr[-400:])
        # 後三條(代碼審 r2 架構席:計劃路徑跟 file: 同一套消毒與正規化):含 .. 一段的一律不收(_repo_ref_token_unsafe,即使解開後檔在)、
        # ./ 先正規化、報告寫 NFD 也認得到(樹裡的路徑是 NFC)
        it = _rbj_items(_rbj_last(ctx, lid))
        for n, (c, want) in enumerate(cases, 1):
            check(f"S3 {c} → {want}", it.get(n, {}).get("state") == want and it.get(n, {}).get("kind") == "rule", str(it.get(n)))
        blob = _nh_git(ctx["root"], "rev-parse", ctx["head"] + ":docs/kg-knowledge/Projects/測試計劃_計劃.md").stdout.strip()
        obj = ctx["root"] / ".git" / "objects" / blob[:2] / blob[2:]
        check("★前置★ S3 計劃的 blob 是鬆散物件", obj.is_file(), str(obj))
        hold = obj.with_name(obj.name + ".away")
        obj.rename(hold)
        try:
            with _rbj_since(_RBJ_ON):
                r, _p = _rbj_rec(ctx, lid, text, "minor", ev=ev, auditor="物件缺-sonnet")
        finally:
            hold.rename(obj)
        it = _rbj_items(_rbj_last(ctx, lid))
        check("S3 計劃檔的物件讀不出:那條判不了 git_failed(不當成沒定義)", r.returncode == 0 and it.get(6, {}).get("state") == "undetermined"
              and it.get(6, {}).get("why") == "git_failed", str(it.get(6)))
        _nh_file(ctx["root"], "docs/kg-knowledge/Projects/測試計劃_計劃.md", "# 測試計劃\n\n## 驗收條款\n\n- [S9] 修補後才有的條款 [test:t_x]\n")
        _nh_commit(ctx["root"], "head 之後:改掉計劃條款")
        check("★前置★ S3 目前 HEAD 已經不是證據包的 head", _evp_head(ctx["root"]) != ctx["head"])
        with _rbj_since(_RBJ_ON):
            r, _p = _rbj_rec(ctx, lid, text, "minor", ev=ev, auditor="修補後-sonnet")
        it = _rbj_items(_rbj_last(ctx, lid))
        check("S3 head 之後另一筆提交改掉條款:照證據包的 head 判(#S1 仍有、#S9 仍沒依據)", r.returncode == 0
              and it.get(6, {}).get("state") == "has" and it.get(7, {}).get("state") == "none", str([it.get(6), it.get(7)]))
    finally:
        _sh.rmtree(ctx["root"], ignore_errors=True)


def t_basis_file_uses_head_tree():
    """[記帳依據判讀 S4] file: `路徑:行號` 照證據包 head 提交的樹判:改動行、head 沒有的檔、跳出 repo、目錄、符號連結、行號 0、
    超出檔長、絕對路徑都沒依據;沒改的既有行有;33 MB 的檔判不了 file_too_large(上限 32 MB,本專案最大的程式檔要判得了);head 的樹物件不見時判不了 git_failed;
    head 之後再提交一筆在檔頭插 10 行的修補,結果不變。預期值:計劃〈預期值表〉S4。
    應抓到的錯:讀工作目錄或 HEAD 而不是證據包的 head、git 失敗記成沒依據、改動行判成有、型別沒驗、大小上限沒擋。"""
    import shutil as _sh
    m = _lng_module()
    ctx = _rbj_repo(base_files={"big/huge.txt": "a" * (33 * 1024 * 1024), "src/nonl.py": "a = 1\nb = 2", "scripts/run.sh": "echo 1\necho 2\n"},
                    exec_files=("scripts/run.sh",))
    root = ctx["root"]
    stash = Path(tempfile.mkdtemp(prefix="gctl-rb-s4-obj-"))
    try:
        check("S4 條目級判不了原因的鍵集合(path_quoted 新增)", set(m._REVIEW_BASIS_REASONS) == {"git_failed", "file_too_large", "diff_too_large",
                                                                                       "budget", "path_quoted"}, str(sorted(m._REVIEW_BASIS_REASONS)))
        _own = max((f.stat().st_size for f in (Path(m.__file__).resolve().parent).iterdir() if f.is_file() and not f.name.startswith(".")), default=0)
        check("S4 單檔上限容得下本專案 scripts/ 底下最大的檔(不然在自己家大部分依據判不了)", 0 < _own <= m._REVIEW_BASIS_FILE_MAX,
              f"最大 {_own} 上限 {m._REVIEW_BASIS_FILE_MAX}")
        check("★前置★ S4 scripts/run.sh 在 head 樹裡是 100755", _nh_git(root, "ls-tree", ctx["head"], "--", "scripts/run.sh").stdout.startswith("100755"),
              _nh_git(root, "ls-tree", ctx["head"], "--", "scripts/run.sh").stdout)
        lid = "code-rb-s4"
        _rbj_dispatch(ctx, lid, "r1")
        ev, _doc = _rbj_pack(m, ctx, f"governance/review-reports/{lid}/r1-evidence.json")
        cases = (("src/pay.py:2", "none", "改動行"), ("src/gone.py:1", "none", "head 沒有的檔"), ("../x.py:1", "none", "跳出 repo"),
                 ("scripts:3", "none", "目錄"), ("src/link.py:1", "none", "符號連結"), ("src/old.py:0", "none", "行號 0"),
                 ("src/old.py:99", "none", "超出檔長"), ("src/old.py:3", "has", "沒改的既有行"),
                 ("big/huge.txt:1", "undetermined", "33 MB 的檔"), ("/etc/hosts:1", "none", "絕對路徑"),
                 ("src/pay.py:1", "has", "改過的檔裡沒改的那一行"), ("src/old.py:10", "has", "最後一行"), ("src/old.py:11", "none", "檔長加一"),
                 ("src/nonl.py:2", "has", "沒換行結尾的最後一行"), ("src/nonl.py:3", "none", "沒換行結尾的檔長加一"),
                 ("scripts/run.sh:2", "has", "可執行檔(100755)算一般檔"), ("src/old.py:3-5", "has", "範圍全在沒改的行"),
                 ("src/pay.py:1-2", "none", "範圍跨到改動行"))
        text = _rbj_report([("minor", f"依據: file: `{c}`\n") for c, _w, _l in cases])

        def states(row):
            it = _rbj_items(row)
            return [(it.get(n, {}).get("state"), it.get(n, {}).get("why")) for n in range(1, len(cases) + 1)]
        with _rbj_since(_RBJ_ON):
            r, _p = _rbj_rec(ctx, lid, text, "minor", ev=ev)
            check("★前置★ S4 記帳 rc0", r.returncode == 0, r.stderr[-400:])
            first = _rbj_last(ctx, lid)
            it = _rbj_items(first)
            for n, (c, want, label) in enumerate(cases, 1):
                check(f"S4 {label}({c})→ {want}", it.get(n, {}).get("state") == want and it.get(n, {}).get("kind") == "file", str(it.get(n)))
            check("S4 33 MB 的檔 → 原因 file_too_large", it.get(9, {}).get("why") == "file_too_large", str(it.get(9)))
            tree = _nh_git(root, "rev-parse", ctx["head"] + "^{tree}").stdout.strip()
            obj = root / ".git" / "objects" / tree[:2] / tree[2:]
            check("★前置★ S4 head 的樹是鬆散物件", obj.is_file(), str(obj))
            _sh.move(str(obj), str(stash / "tree"))
            try:
                r, _p = _rbj_rec(ctx, lid, text, "minor", ev=ev, auditor="邊界-sonnet")
            finally:
                _sh.move(str(stash / "tree"), str(obj))
            it = _rbj_items(_rbj_last(ctx, lid))
            check("S4 head 的樹物件不見:記帳照寫 rc0", r.returncode == 0, r.stderr[-400:])
            check("S4 head 的樹物件不見:寫法不合的(跳出 repo、行號 0、絕對路徑)不讀 git、照記沒依據",
                  all(it.get(n, {}).get("state") == "none" for n in (3, 6, 10)), str([it.get(n) for n in (3, 6, 10)]))
            check("S4 head 的樹物件不見:要讀 git 的 file 條目判不了 git_failed",
                  all(it.get(n, {}).get("state") == "undetermined" and it.get(n, {}).get("why") == "git_failed" for n in (1, 2, 4, 5, 8, 9, 11)),
                  str([it.get(n) for n in (1, 2, 4, 5, 8, 9, 11)]))
            cobj = root / ".git" / "objects" / ctx["head"][:2] / ctx["head"][2:]
            check("★前置★ S4 head 提交是鬆散物件", cobj.is_file(), str(cobj))
            _sh.move(str(cobj), str(stash / "commit"))
            try:
                r, _p = _rbj_rec(ctx, lid, text, "minor", ev=ev, auditor="資安-sonnet")
            finally:
                _sh.move(str(stash / "commit"), str(cobj))
            it = _rbj_items(_rbj_last(ctx, lid))
            check("S4 head 提交物件不見(證據包核不了祖先):記帳照寫、file 條目判不了 git_failed", r.returncode == 0
                  and all(it.get(n, {}).get("state") == "undetermined" and it.get(n, {}).get("why") == "git_failed" for n in range(1, len(cases) + 1)),
                  str(it)[:400])
            got = m._review_basis_ranges(b"diff --git a/x b/x\n--- a/x\n+++ b/x\n@@ -0,0 +1,2 @@\n+++ b/evil\n+y\n"
                                         b"@@ -9,0 +20 @@\n+z\n@@ -5 +7,0 @@\n-gone\n")
            check("S4 改動差異解析:內容行以 +++ 開頭不當檔頭(後面的 hunk 還算原檔)、純刪除的 hunk 不算新側行、存成區間",
                  got == {"files": {"x": [(1, 2), (20, 20)]}, "quoted": False}, str(got))
            big = m._review_basis_ranges(b"diff --git a/x b/x\n--- a/x\n+++ b/x\n@@ -0,0 +1,200000 @@\n" + b"+x\n" * 200000)
            check("S4 大差異不展開成行號集合:20 萬行新增只存一個區間", big == {"files": {"x": [(1, 200000)]}, "quoted": False}, str(big)[:200])
            rng = [(5, 7), (20, 20)]
            check("S4 區間查詢的邊界:4、8、19、21 沒改,5、7、20 改了",
                  [m._review_basis_span_changed(rng, n, n) for n in (4, 5, 7, 8, 19, 20, 21)] == [False, True, True, False, False, True, False],
                  str([m._review_basis_span_changed(rng, n, n) for n in (4, 5, 7, 8, 19, 20, 21)]))
            q = m._review_basis_ranges(b'diff --git "a/q\\"x" "b/q\\"x"\n--- "a/q\\"x"\n+++ "b/q\\"x"\n@@ -1 +1 @@\n-a\n+b\n'
                                       b"diff --git a/gone b/gone\ndeleted file mode 100644\n--- a/gone\n+++ /dev/null\n@@ -1 +0,0 @@\n-x\n")
            check("S4 被 git 加引號的路徑記 quoted、純刪除的檔(/dev/null)不算", q == {"files": {}, "quoted": True}, str(q))
            d = m._review_basis_ranges(b"diff --git a/gone b/gone\ndeleted file mode 100644\n--- a/gone\n+++ /dev/null\n@@ -1 +0,0 @@\n-x\n")
            check("S4 只有純刪除的檔:不記 quoted", d == {"files": {}, "quoted": False}, str(d))
            one = _rbj_report([("minor", "依據: file: `src/old.py:3`\n")])
            blob = _nh_git(root, "rev-parse", ctx["head"] + ":" + _RBJ_OLD).stdout.strip()
            bobj = root / ".git" / "objects" / blob[:2] / blob[2:]
            check("★前置★ S4 src/old.py 的 blob 是鬆散物件", bobj.is_file(), str(bobj))
            _sh.move(str(bobj), str(stash / "blob"))
            try:
                r, _p = _rbj_rec(ctx, lid, one, "minor", ev=ev, auditor="blob缺-sonnet")
            finally:
                _sh.move(str(stash / "blob"), str(bobj))
            it = _rbj_items(_rbj_last(ctx, lid))
            check("S4 ls-tree 成功、blob 讀不出(物件缺):判不了 git_failed(不當成沒依據)", r.returncode == 0
                  and it.get(1, {}).get("state") == "undetermined" and it.get(1, {}).get("why") == "git_failed", str(it) + r.stderr[-200:])
            real_max, real_git = m._REVIEW_BASIS_DIFF_MAX, m._lens_git
            m._REVIEW_BASIS_DIFF_MAX = 10
            try:
                rc, _o, err = _rbj_inproc(m, ctx, lid, one, "minor", ev=ev, auditor="差異大-sonnet")
            finally:
                m._REVIEW_BASIS_DIFF_MAX = real_max
            it = _rbj_items(_rbj_last(ctx, lid))
            check("S4 改動差異超過上限(上限暫設 10 位元組):沒改的既有行判不了 diff_too_large", rc == 0
                  and it.get(1, {}).get("state") == "undetermined" and it.get(1, {}).get("why") == "diff_too_large", str(it) + err[-200:])
            m._lens_git = lambda r, *a, **k: None if "diff" in a else real_git(r, *a, **k)
            try:
                rc, _o, err = _rbj_inproc(m, ctx, lid, one, "minor", ev=ev, auditor="差異壞-sonnet")
            finally:
                m._lens_git = real_git
            it = _rbj_items(_rbj_last(ctx, lid))
            check("S4 只有取改動差異的 git 失敗:沒改的既有行判不了 git_failed(不當成沒改動)", rc == 0
                  and it.get(1, {}).get("state") == "undetermined" and it.get(1, {}).get("why") == "git_failed", str(it) + err[-200:])
            _nh_file(root, _RBJ_OLD, "".join(f"新{i}\n" for i in range(10)) + "".join(f"line{i}\n" for i in range(1, 11)))
            _nh_commit(root, "修補:檔頭插 10 行")
            r, _p = _rbj_rec(ctx, lid, text, "minor", ev=ev, auditor="通才-sonnet")
            check("S4 head 之後多一筆修補提交:判法結果跟第一次相同", r.returncode == 0 and states(_rbj_last(ctx, lid)) == states(first),
                  str(states(_rbj_last(ctx, lid))))
    finally:
        _sh.rmtree(root, ignore_errors=True)
        _sh.rmtree(stash, ignore_errors=True)


def t_basis_file_path_space_and_quoted():
    """[記帳依據判讀 S4 補] file: 指到路徑含空白的檔:git 在 `+++ b/路徑` 後補一個 TAB,改動行仍要認得 → 沒依據、沒改的行有;
    改動差異裡有被 git 加引號的檔名(含 `"`)時,要查的路徑不在改動表裡 → 判不了 path_quoted(不判「沒改到」);在表裡的照判。
    含空白那個專案另設 diff.noprefix=true:取差異沒釘 a/ b/ 前綴就會整批對不上。
    應抓到的錯:檔頭的 TAB 留在路徑裡(改動行判成有)、加引號的檔被當成不存在而判有、自己另寫一套差異解析、取差異沒照 _ns_diff 釘前綴。"""
    import shutil as _sh
    m = _lng_module()
    sp_rel = "src/foo bar.py"
    ctx = _rbj_repo(base_files={sp_rel: "a = 1\nb = 2\nc = 3\n"}, head_files={sp_rel: "a = 1\nb = 22\nc = 3\n"})
    q_ctx = _rbj_repo(base_files={'src/q"x.py': "a = 1\n"}, head_files={'src/q"x.py': "a = 2\n"})
    try:
        _nh_git(ctx["root"], "config", "diff.noprefix", "true")   # 本機設定拿掉 a/ b/ 前綴:取差異要釘前綴(_ns_diff),不然路徑全部對不上
        lid = "code-rb-s4sp"
        _rbj_dispatch(ctx, lid, "r1")
        ev, _doc = _rbj_pack(m, ctx, f"governance/review-reports/{lid}/r1-evidence.json")
        text = _rbj_report([("minor", f"依據: file: `{sp_rel}:2`\n"), ("minor", f"依據: file: `{sp_rel}:3`\n")])
        with _rbj_since(_RBJ_ON):
            r, _p = _rbj_rec(ctx, lid, text, "minor", ev=ev)
        it = _rbj_items(_rbj_last(ctx, lid))
        check("S4 路徑含空白的檔的改動行 → 沒依據", r.returncode == 0 and it.get(1, {}).get("state") == "none", str(it.get(1)) + r.stderr[-300:])
        check("S4 路徑含空白的檔沒改的行 → 有", it.get(2, {}).get("state") == "has", str(it.get(2)))
        lid = "code-rb-s4q"
        _rbj_dispatch(q_ctx, lid, "r1")
        ev, _doc = _rbj_pack(m, q_ctx, f"governance/review-reports/{lid}/r1-evidence.json")
        check("★前置★ S4 git 真的把這個檔名加了引號", '"' in _nh_git(q_ctx["root"], "-c", "core.quotePath=false", "diff", "--stat",
                                                                    q_ctx["base"], q_ctx["head"]).stdout)
        text = _rbj_report([("minor", f"依據: file: `{_RBJ_OLD}:3`\n"), ("minor", f"依據: file: `{_RBJ_PAY}:2`\n"), ("minor", f"依據: file: `{_RBJ_PAY}:1`\n")])
        with _rbj_since(_RBJ_ON):
            r, _p = _rbj_rec(q_ctx, lid, text, "minor", ev=ev)
        it = _rbj_items(_rbj_last(q_ctx, lid))
        check("S4 差異裡有加引號的檔名、要查的檔不在改動表 → 判不了 path_quoted", r.returncode == 0
              and it.get(1, {}).get("state") == "undetermined" and it.get(1, {}).get("why") == "path_quoted", str(it.get(1)) + r.stderr[-300:])
        check("S4 差異裡有加引號的檔名、要查的檔在改動表:改動行沒依據、沒改的行有",
              it.get(2, {}).get("state") == "none" and it.get(3, {}).get("state") == "has", str([it.get(2), it.get(3)]))
        check("S4 path_quoted 印在依據沒判那行", any("path_quoted" in ln for ln in _rbj_lines(r.stderr, "依據沒判")), r.stderr[-400:])
    finally:
        _sh.rmtree(ctx["root"], ignore_errors=True)
        _sh.rmtree(q_ctx["root"], ignore_errors=True)


def t_basis_file_lone_cr():
    """[記帳依據判讀 S4 補] 只用 CR 換行的檔:行數照共用算法把 CR 算換行(4 行),但 git diff 的行號只認 LF(整支檔是 1 行)——
    這種檔在這次改動裡時,兩邊行號對不上,不能拿 git 的改動行說「這一行沒改」→ 一律當成改到、記沒依據;沒在改動裡的照判有。
    應抓到的錯:改過的 CR 檔第 2 行因為 git 只標第 1 行改動而判成有;沒改的 CR 檔被連帶判成沒依據。"""
    import shutil as _sh
    m = _lng_module()
    ctx = _rbj_repo(base_files={"src/cr.py": "a\rb\rc\rd\n", "src/cr2.py": "a\rb\rc\rd\n", "src/crlf.py": "a\r\nb\r\nc\r\n"},
                    head_files={"src/cr.py": "a\rb\rc\rD\n", "src/crlf.py": "a\r\nb\r\nC\r\n"})
    try:
        lid = "code-rb-s4cr"
        _rbj_dispatch(ctx, lid, "r1")
        ev, _doc = _rbj_pack(m, ctx, f"governance/review-reports/{lid}/r1-evidence.json")
        check("★前置★ S4 共用行數算法把只用 CR 的檔算成 4 行", m._repo_ref_source_line_count(b"a\rb\rc\rD\n") == 4)
        text = _rbj_report([("minor", "依據: file: `src/cr.py:2`\n"), ("minor", "依據: file: `src/cr2.py:3`\n"),
                            ("minor", "依據: file: `src/crlf.py:2`\n"), ("minor", "依據: file: `src/crlf.py:3`\n")])
        with _rbj_since(_RBJ_ON):
            r, _p = _rbj_rec(ctx, lid, text, "minor", ev=ev)
        it = _rbj_items(_rbj_last(ctx, lid))
        check("S4 改過的只用 CR 的檔 → 沒依據(行號對不上 git 的行號)", r.returncode == 0 and it.get(1, {}).get("state") == "none",
              str(it.get(1)) + r.stderr[-300:])
        check("S4 沒改的只用 CR 的檔 → 有", it.get(2, {}).get("state") == "has", str(it.get(2)))
        check("S4 CRLF 的檔不受影響:沒改的行有、改的行沒依據", it.get(3, {}).get("state") == "has" and it.get(4, {}).get("state") == "none",
              str([it.get(3), it.get(4)]))
    finally:
        _sh.rmtree(ctx["root"], ignore_errors=True)


def _rbj_put_blob(root, rel, body):
    """把 body 寫成物件、照 rel 的原字(不讓 macOS 的 git 把 NFD 檔名轉成 NFC)放進索引 → 物件編號。"""
    src = Path(tempfile.mkdtemp(prefix="gctl-rb-blob-")) / "b"
    try:
        src.write_bytes(body.encode("utf-8"))
        oid = _nh_git(root, "hash-object", "-w", str(src)).stdout.strip()
    finally:
        import shutil as _sh
        _sh.rmtree(src.parent, ignore_errors=True)
    _nh_git(root, "-c", "core.precomposeunicode=false", "update-index", "--add", "--cacheinfo", f"100644,{oid},{rel}")
    return oid


def t_basis_file_ref_forms():
    """[記帳依據判讀 S4 補] file: 的路徑與行號寫法(代碼審 r2 正確性席、架構席):`./src/old.py`、`src//old.py` 先正規化再查(真實存在的檔有);
    行號收 `起-迄` 範圍:要在檔長內、範圍裡任何一行都不是 base..head 新增或修改的才有(區間相交:範圍迄點碰到改動區間起點、範圍起點碰到
    改動區間迄點都算碰到);倒序、下界 0、超出檔尾都沒依據;只用 CR 換行的檔行數照共用算法(_repo_ref_source_line_count:CR 也算換行);
    提交樹裡 NFD 的檔名(報告寫 NFC 或 NFD 都一樣)認得到、改動表也認得到;子模組不是一般檔;反斜線寫的 `..` 也算跳出 repo;
    整份報告的 head 樹只列一次。預期值:計劃〈預期值表〉S4。
    應抓到的錯:路徑沒正規化、範圍寫法整條記沒依據、相交判斷差一(端點)、行數另算一套、NFD 檔名漏認(樹或改動表任一邊)、每條各列一次樹。"""
    import shutil as _sh
    m = _lng_module()
    ctx = _rbj_repo()
    root = ctx["root"]
    cafe, naive = "src/café.py", "src/naïve.py"

    def nfd(s):
        return unicodedata.normalize("NFD", s)
    try:
        _nh_file(root, "src/mid.py", "".join(f"m{i}\n" for i in range(1, 11)))
        _nh_file(root, "src/cr.py", "a\rb\rc\rd")
        _nh_git(root, "add", "src/mid.py", "src/cr.py")
        _rbj_put_blob(root, nfd(cafe), "c1\nc2\n")
        _rbj_put_blob(root, nfd(naive), "n1\nn2\nn3\n")
        _nh_git(root, "-c", "core.precomposeunicode=false", "commit", "-qm", "base2", "--no-verify")
        base2 = _evp_head(root)
        _nh_file(root, "src/mid.py", "".join((f"新{i}\n" if 5 <= i <= 7 else f"m{i}\n") for i in range(1, 11)))
        _nh_git(root, "add", "src/mid.py")
        _rbj_put_blob(root, nfd(naive), "n1\n改\nn3\n")
        _nh_git(root, "update-index", "--add", "--cacheinfo", f"160000,{base2},vendor/sub")
        _nh_git(root, "-c", "core.precomposeunicode=false", "commit", "-qm", "head2", "--no-verify")
        head2 = _evp_head(root)
        tree = _nh_git(root, "-c", "core.quotePath=false", "ls-tree", "-r", head2).stdout
        check("★前置★ S4 補 head 樹裡的檔名是 NFD、有子模組", nfd(cafe) in tree and cafe not in tree and "160000 commit" in tree, tree[-400:])
        lid = "code-rb-s4forms"
        _rbj_dispatch(ctx, lid, "r1", head=head2)
        ev, _doc = _rbj_pack(m, ctx, f"governance/review-reports/{lid}/r1-evidence.json", base=base2, head=head2)
        cases = (("./src/old.py:3", "has", "./ 開頭"), ("src//old.py:3", "has", "重複斜線"), ("src/./old.py:3", "has", "中間的 ./"),
                 ("src/old.py:3-5", "has", "範圍全在沒改的行"), ("src/old.py:9-10", "has", "範圍到最後一行"),
                 ("src/old.py:9-11", "none", "範圍超出檔尾一行"), ("src/old.py:5-3", "none", "倒序"), ("src/old.py:0-2", "none", "下界 0"),
                 ("src/mid.py:1-4", "has", "範圍在改動區間前"), ("src/mid.py:1-5", "none", "範圍迄點碰到改動區間起點"),
                 ("src/mid.py:7-9", "none", "範圍起點碰到改動區間迄點"), ("src/mid.py:8-10", "has", "範圍在改動區間後"),
                 ("src/mid.py:2-9", "none", "範圍把改動區間包在裡面"), ("src/mid.py:6-6", "none", "單行範圍落在改動區間裡"),
                 ("src/cr.py:4", "has", "只用 CR 換行的檔第 4 行"), ("src/cr.py:5", "none", "只用 CR 換行的檔第 5 行"),
                 (f"{cafe}:2", "has", "樹裡 NFD 檔名、報告寫 NFC"), (f"{nfd(cafe)}:1", "has", "樹裡 NFD 檔名、報告寫 NFD"),
                 (f"{naive}:2", "none", "NFD 檔名改過的那一行"), (f"{naive}:3", "has", "NFD 檔名改過的檔沒改的行"),
                 ("vendor/sub:1", "none", "子模組"), ("..\\x.py:1", "none", "反斜線寫的跳出 repo"), ("src:1", "none", "目錄"),
                 ("src/a/../old.py:3", "none", "中間有 .. 一段(消毒照 _repo_ref_token_unsafe,一律不收)"))
        text = _rbj_report([("minor", f"依據: file: `{c}`\n") for c, _w, _l in cases])
        calls = []
        real_git = m._lens_git
        m._lens_git = lambda *a, **k: calls.append(a[1:]) or real_git(*a, **k)
        try:
            with _rbj_since(_RBJ_ON):
                rc, _o, err = _rbj_inproc(m, ctx, lid, text, "minor", ev=ev, auditor="寫法-sonnet")
        finally:
            m._lens_git = real_git
        check("★前置★ S4 補 記帳 rc0", rc == 0, err[-400:])
        it = _rbj_items(_rbj_last(ctx, lid))
        for n, (c, want, label) in enumerate(cases, 1):
            check(f"S4 補 {label}({c})→ {want}", it.get(n, {}).get("state") == want and it.get(n, {}).get("kind") == "file", str(it.get(n)))
        check("S4 補 子模組的原因寫不是一般檔", "不是一般檔" in str(it.get(21, {}).get("why")), str(it.get(21)))
        check("S4 補 反斜線寫的 .. 原因寫跳出 repo", "跳出 repo" in str(it.get(22, {}).get("why")), str(it.get(22)))
        check("S4 補 整份報告的 head 樹只列一次(一次 ls-tree)", sum(1 for a in calls if "ls-tree" in a) == 1,
              str([a for a in calls if "ls-tree" in a])[:300])
        rng = [(5, 7), (20, 20)]
        spans = ((1, 4), (1, 5), (7, 9), (8, 19), (8, 20), (21, 30), (6, 6), (1, 30))
        got = [m._review_basis_span_changed(rng, lo, hi) for lo, hi in spans]
        check("S4 補 區間相交的端點:1-4、8-19、21-30 沒碰到,1-5、7-9、8-20、6-6、1-30 碰到",
              got == [False, True, True, False, True, False, True, True], str(got))
        check("S4 補 改動表空的時候都沒碰到", m._review_basis_span_changed([], 1, 5) is False)
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_basis_id_regex_bounds():
    """[記帳依據判讀 S2、S10 補] 證據編號的寫法只有一份(_LENS_EVIDENCE_ID_RE),記帳端文中找編號(_REVIEW_BASIS_ID_RE)與依據值開頭的編號
    (_review_basis_kind)都從它組、各自加前後界(代碼審 r2 架構席:原本三份各寫字面)。前界:前面接英數或底線不算;後界:後面接英數、底線、
    連字號不算(13 碼、尾巴多一個 -、序號 7 位都不是編號)。應抓到的錯:前界或後界拿掉(把別的字串裡的片段當編號記進誤報或密鑰去向)。"""
    m = _lng_module()
    ok, ok2 = "E0123456789ab", "E0123456789ab-12"
    find = m._REVIEW_BASIS_ID_RE.findall
    check("S10 補 兩份記帳端正規式都從 _LENS_EVIDENCE_ID_RE 組", m._LENS_EVIDENCE_ID_RE.pattern in m._REVIEW_BASIS_ID_RE.pattern
          and m._LENS_EVIDENCE_ID_RE.pattern in m._REVIEW_BASIS_KIND_E_RE.pattern)
    cases = ((f"誤報: {ok}、{ok2} 理由", [ok, ok2]), (f"x{ok}", []), (f"_{ok}", []), (f"9{ok}", []), (f"{ok}c", []), (f"{ok}_", []),
             (f"{ok}-", []), (f"{ok}-1234567", []), (f"({ok})", [ok]), (f"`{ok2}`", [ok2]), (f"中{ok}文", [ok]))
    for text, want in cases:
        check(f"S10 補 文中找編號:{text!r} → {want}", find(text) == want, str(find(text)))
    kinds = ((f"`{ok}` 說明", ("E", ok)), (f"{ok2}", ("E", ok2)), (f"{ok}c", ("", None)), (f"{ok}-2x", ("", None)), (f"{ok}_", ("", None)))
    for val, want in kinds:
        check(f"S2 補 依據值開頭的編號:{val!r} → {want}", m._review_basis_kind(val) == want, str(m._review_basis_kind(val)))


def t_basis_repro_scale_and_budget():
    """[記帳依據判讀 丁] repro: 找緊接圍欄要用圍欄開頭行的索引(不是每條都掃全部圍欄):量 5 千條與 2 萬條(各帶 repro 與圍欄)的耗時比,
    線性約 4 倍、二次方約 16 倍,門檻取中間的 8 倍(各量三次取最短,不看掛鐘絕對秒數:機器忙時兩邊一起變慢,比值不變);兩個規模都全部判有。
    純 CPU 的 repro 判讀也受預算管:預算已經用完時,頭幾條之後的 repro 記判不了 budget。
    應抓到的錯:逐條線性掃全部圍欄(二次方,耗時比遠超過 8)、repro 判讀不看預算。"""
    import time as _t
    m = _lng_module()
    root = Path(tempfile.mkdtemp(prefix="gctl-rb-scale-"))
    real = m._REVIEW_BASIS_BUDGET_SECS
    try:
        m._REVIEW_BASIS_BUDGET_SECS = 3600   # 規模那段不讓預算介入(只量找圍欄的成長形狀)

        def run(n):
            text = _rbj_report([("minor", f"依據: repro: python3 t{i}.py\n```\nboom {i}\n```\n") for i in range(n)])
            best, states = None, {}
            for _k in range(3):
                t0 = _t.process_time()
                res = m._review_basis_judge(root, text, None, "code-rb-scale", "r1", "規模-sonnet", "")
                dt = _t.process_time() - t0
                best = dt if best is None else min(best, dt)
                states = {}
                for x in res["items"]:
                    states[x["state"]] = states.get(x["state"], 0) + 1
            return best, states
        small, s_states = run(5000)
        big, b_states = run(20000)
        check("丁 兩個規模的 repro 全部判有", s_states == {"has": 5000} and b_states == {"has": 20000}, f"{s_states} {b_states}")
        ratio = big / max(small, 1e-6)
        check("丁 規模放大 4 倍、耗時比低於 8(線性約 4、二次方約 16)", ratio < 8, f"5千條 {small:.2f}s、2萬條 {big:.2f}s、比 {ratio:.1f}")
        m._REVIEW_BASIS_BUDGET_SECS = -1
        res = m._review_basis_judge(root, _rbj_report([("minor", "依據: repro: x\n```\nboom\n```\n")] * 1000), None,
                                    "code-rb-scale", "r1", "規模-sonnet", "")
        bud = [x for x in res["items"] if x["state"] == "undetermined" and x["why"] == "budget"]
        has = [x for x in res["items"] if x["state"] == "has"]
        check("丁 預算已用完:repro 判讀照樣看預算(大部分記 budget、種類照記 repro,只有頭幾條判完)", len(bud) + len(has) == 1000
              and len(has) < 100 and bud and all(x["kind"] == "repro" for x in bud), f"has={len(has)} budget={len(bud)}")
    finally:
        m._REVIEW_BASIS_BUDGET_SECS = real
        import shutil as _sh
        _sh.rmtree(root, ignore_errors=True)


def t_basis_repro_needs_output():
    """[記帳依據判讀 S5] repro: 要在同一條區塊內、只隔空白行緊接一個圍欄內至少一行非空白的輸出才算有:
    沒附輸出(下一條區塊裡有圍欄也不算)、中間隔一段文字、圍欄是空的都沒依據;空一行接非空圍欄有;最後一條沒收尾的圍欄算到檔尾。
    預期值:計劃〈預期值表〉S5。應抓到的錯:跨條找圍欄、隔文字也算、空圍欄也算、沒收尾的圍欄找不到。"""
    import shutil as _sh
    ctx = _rbj_repo()
    try:
        lid = "code-rb-s5"
        text = _rbj_report([
            ("minor", "依據: repro: python3 a.py\n"),
            ("minor", "下一條自己的輸出:\n```\nAssertionError\n```\n"),
            ("minor", "依據: repro: python3 b.py\n中間隔一段說明文字。\n```\nAssertionError\n```\n"),
            ("minor", "依據: repro: python3 c.py\n\n```\nAssertionError: 1 != 2\n```\n"),
            ("minor", "依據: repro: python3 d.py\n```\n\n   \n```\n"),
            ("minor", "依據: repro: python3 e.py\n```\nFAILED test_x\n"),
        ])
        with _rbj_since(_RBJ_ON):
            r, _p = _rbj_rec(ctx, lid, text, "minor")
        check("★前置★ S5 記帳 rc0", r.returncode == 0, r.stderr[-400:])
        it = _rbj_items(_rbj_last(ctx, lid))
        for n, want, label in ((1, "none", "沒附輸出(下一條有圍欄)"), (2, "none", "沒有 repro 行"), (3, "none", "隔一段文字才有圍欄"),
                               (4, "has", "空一行接非空圍欄"), (5, "none", "圍欄只有空白"), (6, "has", "最後一條沒收尾的圍欄")):
            check(f"S5 第 {n} 條 {label} → {want}", it.get(n, {}).get("state") == want, str(it.get(n)))
        check("S5 repro 的種類記 repro", it.get(4, {}).get("kind") == "repro" and it.get(1, {}).get("kind") == "repro", str(it))
    finally:
        _sh.rmtree(ctx["root"], ignore_errors=True)


def t_basis_no_evidence_not_blocking():
    """[記帳依據判讀 S6] 證據包判不了時 E、rule:、file: 記判不了並帶原因代碼,repro: 照判,記帳照寫(rc 跟不判讀時相同)並印一行說明:
    沒帶、少了 #sha256、壞 JSON、符號連結、在卷證目錄外、1.5 MB、sha256 錯一碼、版本 v0、head 是上一輪的 HEAD、base 等於 head、
    base 是無關提交、items 是字串、sources 缺 omitted、判讀途中丟例外(internal)。bad_shape 已登記進證據包讀取失敗代碼表。
    預期值:計劃〈預期值表〉S6。應抓到的錯:證據包壞就擋記帳、判不了記成沒依據、代碼對錯、repro 也跟著判不了、範圍沒核。"""
    import hashlib as _hl
    import json as _j
    import shutil as _sh
    m = _lng_module()
    ctx = _rbj_repo()
    root = ctx["root"]
    try:
        check("S6 bad_shape 登記進證據包讀取失敗代碼表與原因句表", "bad_shape" in m._LENS_EVIDENCE_FAIL_CODES
              and "bad_shape" in m._LENS_EVIDENCE_FAIL_REASONS, str(sorted(m._LENS_EVIDENCE_FAIL_CODES)))
        prev = ctx["head"]
        _nh_file(root, "src/later.py", "z = 3\n")
        _nh_commit(root, "這一輪")
        h2 = _evp_head(root)
        lid = "code-rb-s6"
        _rbj_dispatch(ctx, lid, "r1", head=h2)
        items = [{"source": "pitfalls", "rule": "資源", "file": _RBJ_PAY, "line": 2}]
        good, gdoc = _rbj_pack(m, ctx, f"governance/review-reports/{lid}/good.json", items, head=h2)
        eid = gdoc["items"][0]["id"]
        text = _rbj_report([("minor", f"依據: {eid}\n"), ("minor", "依據: rule:kt-compose\n"), ("minor", f"依據: file: `{_RBJ_OLD}:3`\n"),
                           ("minor", "依據: repro: python3 t.py\n\n```\nAssertionError\n```\n")])
        rel = f"governance/review-reports/{lid}"
        cases = [("不帶 --evidence", None, "missing")]
        cases.append(("值沒有 #sha256", good.rpartition("#")[0], "sha_mismatch"))
        cases.append(("內容 {壞", _evp_write_pack(root, "{壞".encode(), f"{rel}/bad.json"), "bad_json"))
        cases.append(("內容 [](合法 JSON 但不是物件)", _evp_write_pack(root, b"[]", f"{rel}/arr.json"), "bad_json"))
        gbytes = (root / good.rpartition("#")[0]).read_bytes()
        gsha = _hl.sha256(gbytes).hexdigest()
        _os_mod.symlink(str(root / good.rpartition("#")[0]), root / rel / "link.json")
        cases.append(("符號連結", f"{rel}/link.json#{gsha}", "symlink"))
        cases.append(("governance/ 以外", _evp_write_pack(root, gbytes, "docs/rb-s6/out.json"), "outside"))
        cases.append(("1.5 MB", _evp_write_pack(root, gbytes + b" " * (1572864 - len(gbytes)), f"{rel}/big.json"), "too_large"))
        cases.append(("sha256 錯一碼", good[:-1] + ("0" if good[-1] != "0" else "1"), "sha_mismatch"))
        cases.append(("format 是 v0", _rbj_pack(m, ctx, f"{rel}/v0.json", items, head=h2, mutate=lambda d: d.update(format="v0"))[0], "bad_version"))
        cases.append(("head 是上一輪派工的 HEAD", _rbj_pack(m, ctx, f"{rel}/prev.json", items, head=prev)[0], "range_mismatch"))
        cases.append(("base 等於 head", _rbj_pack(m, ctx, f"{rel}/same.json", items, base=h2, head=h2)[0], "range_mismatch"))
        tree = _nh_git(root, "rev-parse", ctx["base"] + "^{tree}").stdout.strip()
        orphan = _nh_git(root, "commit-tree", tree, "-m", "無關提交").stdout.strip()
        check("★前置★ S6 造得出無關提交", len(orphan) == 40, orphan)
        cases.append(("base 是無關提交", _rbj_pack(m, ctx, f"{rel}/orphan.json", items, base=orphan, head=h2)[0], "range_mismatch"))
        cases.append(("items 是字串", _rbj_pack(m, ctx, f"{rel}/items.json", items, head=h2, mutate=lambda d: d.update(items="x"))[0], "bad_shape"))
        cases.append(("sources 缺 omitted", _rbj_pack(m, ctx, f"{rel}/om.json", items, head=h2,
                                                    mutate=lambda d: d["sources"][0].pop("omitted"))[0], "bad_shape"))
        cases.append(("sources 的 omitted 是 true(布林不算整數)", _rbj_pack(m, ctx, f"{rel}/omb.json", items, head=h2,
                                                    mutate=lambda d: d["sources"][0].update(omitted=True))[0], "bad_shape"))
        cases.append(("base 是不存在的提交(git 核不了祖先)", _rbj_pack(m, ctx, f"{rel}/ghost.json", items, base="0123456789" * 4, head=h2)[0], "git_failed"))
        cases.append(("items 的元素不是物件", _rbj_pack(m, ctx, f"{rel}/item-str.json", items, head=h2,
                                                 mutate=lambda d: d["items"].append("x"))[0], "bad_shape"))
        cases.append(("items 的元素缺 id", _rbj_pack(m, ctx, f"{rel}/item-noid.json", items, head=h2,
                                              mutate=lambda d: d["items"][0].pop("id"))[0], "bad_shape"))
        cases.append(("base 只有 39 碼(git 會當縮寫認得)", _rbj_pack(m, ctx, f"{rel}/base39.json", items, head=h2,
                                                         mutate=lambda d: d.update(base=d["base"][:39]))[0], "range_mismatch"))
        cases.append(("items 的元素缺 rule", _rbj_pack(m, ctx, f"{rel}/item-norule.json", items, head=h2,
                                                mutate=lambda d: d["items"][0].pop("rule"))[0], "bad_shape"))   # 代碼審 r3 邊界席:形狀逐鍵驗
        cases.append(("items 的 source 是數字", _rbj_pack(m, ctx, f"{rel}/item-srcnum.json", items, head=h2,
                                                  mutate=lambda d: d["items"][0].update(source=7))[0], "bad_shape"))
        cases.append(("sources 某列的 state 是數字", _rbj_pack(m, ctx, f"{rel}/row-statenum.json", items, head=h2,
                                                      mutate=lambda d: d["sources"][0].update(state=1))[0], "bad_shape"))
        cases.append(("base 是大寫十六進位(git 認得同一個提交)", _rbj_pack(m, ctx, f"{rel}/baseup.json", items, head=h2,
                                                            mutate=lambda d: d.update(base=d["base"].upper()))[0], "range_mismatch"))
        cases.append(("巢狀 45 萬層的 JSON(遞迴爆掉也算壞 JSON;3.14 撐得過十萬層)", _evp_write_pack(root, b"[" * 450000 + b"]" * 450000, f"{rel}/deep.json"),
                      "bad_json"))
        with _rbj_since(_RBJ_ON):
            r, _p = _rbj_rec(ctx, lid, text, "minor", ev=good, auditor="對照-sonnet")
            it = _rbj_items(_rbj_last(ctx, lid))
            check("★前置★ S6 合格證據包 → E、rule、file、repro 都有", r.returncode == 0 and all(it.get(n, {}).get("state") == "has" for n in (1, 2, 3, 4)),
                  r.stderr[-300:] + str(it))
            gpath, _s, gs = good.rpartition("#")
            r, _p = _rbj_rec(ctx, lid, text, "minor", ev=f"{gpath}#{gs.upper()}", auditor="大寫-sonnet")
            it = _rbj_items(_rbj_last(ctx, lid))
            check("S6 sha256 後綴寫成大寫也認得 → E、rule、file 都有", r.returncode == 0 and all(it.get(n, {}).get("state") == "has" for n in (1, 2, 3)),
                  r.stderr[-300:] + str(it))
            for i, (label, val, code) in enumerate(cases):
                n0 = _mr_ledger_n(root)
                r, _p = _rbj_rec(ctx, lid, text, "minor", ev=val, auditor=f"席{i}-sonnet")
                row = _rbj_last(ctx, lid)
                it = _rbj_items(row)
                check(f"S6 {label}:記帳照寫、rc0", r.returncode == 0 and _mr_ledger_n(root) == n0 + 1, r.stderr[-300:])
                check(f"S6 {label}:E、rule、file 判不了 {code}",
                      all(it.get(n, {}).get("state") == "undetermined" and it.get(n, {}).get("why") == code for n in (1, 2, 3)), str(it))
                check(f"S6 {label}:repro 照判(有)", it.get(4, {}).get("state") == "has", str(it.get(4)))
                check(f"S6 {label}:印一行證據包說明帶 {code}", len([ln for ln in _rbj_lines(r.stderr, "證據包判不了") if code in ln]) == 1, r.stderr[-400:])
            r, _p = _rbj_rec(ctx, lid, text, "minor", ev=cases[2][1], auditor="讀得到-sonnet")
            row = _rbj_last(ctx, lid)
            bad_sha = _hl.sha256("{壞".encode()).hexdigest()
            check("S6 讀得到的壞檔:evidence_path 與讀進來那份的 sha256 照寫", row.get("evidence_path") == f"{rel}/bad.json"
                  and row.get("evidence_sha256") == bad_sha, str({k: row.get(k) for k in ("evidence_path", "evidence_sha256")}))
            _rbj_rec(ctx, lid, text, "minor", auditor="沒帶-sonnet")
            row = _rbj_last(ctx, lid)
            check("S6 沒帶 --evidence:不寫 evidence_path、evidence_sha256", "evidence_path" not in row and "evidence_sha256" not in row, str(sorted(row)))
            real = m._review_basis_pack
            m._review_basis_pack = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom"))
            n0 = _mr_ledger_n(root)
            try:
                rc, _o, err = _rbj_inproc(m, ctx, lid, text, "minor", ev=good)
            finally:
                m._review_basis_pack = real
            it = _rbj_items(_rbj_last(ctx, lid))
            check("S6 判讀途中丟例外:記帳照寫 rc0", rc == 0 and _mr_ledger_n(root) == n0 + 1, err[-300:])
            check("S6 判讀途中丟例外:E、rule、file 判不了 internal",
                  all(it.get(n, {}).get("state") == "undetermined" and it.get(n, {}).get("why") == "internal" for n in (1, 2, 3)), str(it))
        check("★前置★ S6 帳上每列都讀得回 JSON", all(isinstance(_j.loads(x), dict) for x in
              (root / "docs" / ".canary-log.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()))
    finally:
        _sh.rmtree(root, ignore_errors=True)


def _rbj_copy_loop(ctx, src, dst, drop=()):
    """把 src 迴圈的每一列照順序複製到 dst(換 token、拿掉 drop 那幾欄)直接附進帳本——造「同一份帳去掉新欄位」的對照組。"""
    import json as _j
    import secrets as _s
    with open(ctx["root"] / "docs" / ".canary-log.jsonl", "a", encoding="utf-8") as f:
        for r in _mr_rows(ctx["root"], src):
            new = {k: v for k, v in r.items() if k not in drop}
            new.update(loop=dst, token="CANARY-" + _s.token_hex(4))
            f.write(_j.dumps(new, ensure_ascii=False) + "\n")


def t_basis_recorded_gates_unchanged():
    """[記帳依據判讀 S7] 生效後、開關 on 時記帳寫 basis_items、basis_rev(七個新欄位);同一份帳去掉七個新欄位,
    處置閘、凍結判定與回放的判定結果相同(新欄位隨帳列進閉包指紋,但判定不讀)。預期值:計劃〈預期值表〉S7。
    應抓到的錯:處置閘、凍結或回放讀了新欄位而改判、帶新欄位的帳凍不起來或回放不過。"""
    import json as _j
    import shutil as _sh
    import subprocess as _sp
    m = _lng_module()
    ctx = _rbj_repo()
    root, v, snap = ctx["root"], ctx["v"], ctx["snap"]
    try:
        lid, lid2 = "code-rb-s7", "code-rb-s7b"
        _rbj_dispatch(ctx, lid, "r1")
        ev, doc = _rbj_pack(m, ctx, f"governance/review-reports/{lid}/r1-evidence.json",
                           [{"source": "pitfalls", "rule": "資源", "file": _RBJ_PAY, "line": 2}])
        eid = doc["items"][0]["id"]
        seat = _rbj_report([("minor", f"依據: {eid}\n"), ("minor", "只有描述\n")], head=_MR_Q, tail=f"誤報: {eid} 理由:工具誤報\n")
        car = _rbj_report([("minor", f"依據: {eid}\n")], head=_MR_Q)
        with _rbj_since(_RBJ_ON):
            r1, _p = _rbj_rec(ctx, lid, seat, "minor", ev=ev)
            r2, _p = _rbj_rec(ctx, lid, car, "minor", ev=ev, auditor="載體-sonnet", carrier="c1")
        check("★前置★ S7 席位與載體記帳 rc0", r1.returncode == 0 and r2.returncode == 0, r1.stderr[-300:] + r2.stderr[-300:])
        rows = _mr_rows(root, lid)
        check("S7 生效後開關 on:每列都寫 basis_items、basis_rev(字串)",
              len(rows) == 2 and all(isinstance(x.get("basis_items"), list) and x["basis_items"] and isinstance(x.get("basis_rev"), str)
                                      and x["basis_rev"] for x in rows), str([sorted(x) for x in rows]))
        check("★前置★ S7 帳上七個新欄位都出現過(對照組真的少了東西)", all(any(k in x for x in rows) for k in _RBJ_FIELDS),
              str([sorted(x) for x in rows]))
        _rbj_copy_loop(ctx, lid, lid2, drop=_RBJ_FIELDS)
        _sh.copytree(root / "governance" / "review-reports" / lid, root / "governance" / "review-reports" / lid2)   # 卷證目錄也要一樣(處置閘會看)
        check("★前置★ S7 對照組沒有新欄位", not any(k in x for x in _mr_rows(root, lid2) for k in _RBJ_FIELDS))
        g1, g2 = _mr_gate(v, root, lid, snap), _mr_gate(v, root, lid2, snap)

        def steps(g):
            import re as _re
            return [_re.sub(r"code-rb-s7b?(?![/\w-])", "<迴圈>", ln) for ln in g.stdout.splitlines() if ln.startswith("[disposal]")]
        check("S7 處置閘:兩份帳 rc 與各步判定相同", g1.returncode == g2.returncode and steps(g1) == steps(g2) and steps(g1),
              f"{g1.returncode}/{g2.returncode}\n{g1.stdout[-500:]}\n{g2.stdout[-500:]}")
        check("S7 處置閘不噴例外", "Traceback" not in g1.stderr + g2.stderr, g1.stderr[-300:])
        for a in (["add", "-A"], ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "卷證", "--no-verify"]):
            _sp.run(["git", "-C", str(root), *a], capture_output=True, check=False)
        vds = []
        for x in (lid, lid2):
            fr = run(v, "loop", "replay", x, "--freeze", "--spec", str(snap), "--repo", str(root))
            golden = root / "governance" / "replay" / x / "verdict.json"
            vd = _j.loads(golden.read_text(encoding="utf-8")).get("verdict", {}) if golden.exists() else {}
            vds.append(vd)
            check(f"S7 凍結({x}):凍結成功", fr.returncode == 0 and golden.exists(), fr.stdout[-300:] + fr.stderr[-300:])
            rp = run(v, "loop", "replay", x, "--golden", str(golden), "--spec", str(snap), "--repo", str(root))
            check(f"S7 回放({x}):判定跟凍結時相同", rp.returncode == 0, rp.stdout[-300:] + rp.stderr[-300:])
        check("S7 凍結判定:兩份帳的判定 rc 相同", len(vds) == 2 and "rc" in vds[0] and vds[0].get("rc") == vds[1].get("rc"), str(vds)[:400])
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_basis_items_cap():
    """[記帳依據判讀 S8] 250 條非 clean 加 3 條 clean、第 230 條是沒依據的 major(原因句 300 字)、其餘 249 條都是沒依據的 minor
    (跟第 230 條搶 200 個名額):basis_items 只記 200 筆、basis_total 250、每筆 why 不超過 200 字、第 230 條在記下的 200 筆裡、
    留下的照序號排、處理提示列到第 230 條。單元那段另驗 major(不只 blocker)先於沒依據的 minor、判不了的 minor 先於有依據的。
    預期值:計劃〈預期值表〉S8。應抓到的錯:照序號截前 200 筆(漏掉 230)、只有 blocker 優先(major 跟 minor 同一層)、why 沒截、
    basis_total 算進 clean、提示只看記下的那批。"""
    import shutil as _sh
    m = _lng_module()
    ctx = _rbj_repo()
    try:
        lid = "code-rb-s8"
        _rbj_dispatch(ctx, lid, "r1")
        ev, _doc = _rbj_pack(m, ctx, f"governance/review-reports/{lid}/r1-evidence.json",
                            [{"source": "pitfalls", "rule": "資源", "file": _RBJ_PAY, "line": 2}])
        clean_at = {10, 100, 240}
        fs = []
        for n in range(1, 254):
            if n in clean_at:
                fs.append(("clean", "沒問題\n"))
            elif n == 230:
                fs.append(("major", "依據: rule:" + "x" * 300 + "\n"))
            else:
                fs.append(("minor", "只有描述,沒寫依據\n"))   # 249 條沒依據的 minor 跟第 230 條的沒依據 major 搶 200 個名額:major 要先留
        with _rbj_since(_RBJ_ON):
            r, _p = _rbj_rec(ctx, lid, _rbj_report(fs), "major", ev=ev)
        check("★前置★ S8 記帳 rc0", r.returncode == 0, r.stderr[-400:])
        row = _rbj_last(ctx, lid)
        items = row.get("basis_items") or []
        ns = [x.get("n") for x in items]
        check("S8 basis_items 只記 200 筆", len(items) == 200, str(len(items)))
        check("S8 basis_total 是 250(不含 clean)", row.get("basis_total") == 250, str(row.get("basis_total")))
        check("S8 第 230 條在記下的 200 筆裡、沒依據", 230 in ns and _rbj_items(row).get(230, {}).get("state") == "none", str(ns[-5:]))
        check("S8 每筆 why 都不超過 200 字", all(len(str(x.get("why"))) <= 200 for x in items), str(max(len(str(x.get("why"))) for x in items)))
        check("S8 第 230 條的 why 截到 200 字", len(_rbj_items(row).get(230, {}).get("why") or "") == 200,
              str(len(_rbj_items(row).get(230, {}).get("why") or "")))
        want = sorted([n for n in range(1, 254) if n not in clean_at and n != 230][:199] + [230])
        check("S8 其餘留序號小的沒依據 minor、照序號排", ns == want, str(ns[:5]) + str(ns[-5:]))
        hint = [ln for ln in _rbj_lines(r.stderr, "先機械重現")]
        check("S8 處理提示列到第 230 條(一行)", len(hint) == 1 and "230" in hint[0], r.stderr[-500:])
        mi = _rbj_lines(r.stderr, "沒依據的 minor")
        check("S8 處理提示用完整判讀結果:被 200 筆上限擠掉的沒依據 minor(第 253 條)也列在提示裡", 253 not in ns and len(mi) == 1
              and "、253 條" in mi[0], (mi[0][-200:] if mi else r.stderr[-300:]))
        real = m._REVIEW_BASIS_ITEMS_MAX
        m._REVIEW_BASIS_ITEMS_MAX = 2
        try:
            got = [x["n"] for x in m._review_basis_capped([{"n": 1, "sev": "minor", "state": "none"}, {"n": 2, "sev": "minor", "state": "undetermined"},
                                                          {"n": 3, "sev": "blocker", "state": "undetermined"}, {"n": 4, "sev": "minor", "state": "has"}])]
            got_ma = [x["n"] for x in m._review_basis_capped([{"n": 1, "sev": "minor", "state": "none"}, {"n": 2, "sev": "minor", "state": "none"},
                                                             {"n": 3, "sev": "major", "state": "none"}, {"n": 4, "sev": "minor", "state": "has"}])]
            got_un = [x["n"] for x in m._review_basis_capped([{"n": 1, "sev": "minor", "state": "has"}, {"n": 2, "sev": "minor", "state": "has"},
                                                             {"n": 3, "sev": "minor", "state": "undetermined"}])]
        finally:
            m._REVIEW_BASIS_ITEMS_MAX = real
        check("S8 上限分層:major 以上的沒依據或判不了先留,再留其餘 minor 裡序號小的(上限暫設 2)", got == [1, 3], str(got))
        check("S8 上限分層:沒依據的 major(不只 blocker)先於沒依據的 minor(上限暫設 2)", got_ma == [1, 3], str(got_ma))
        check("S8 上限分層:判不了的 minor 先於有依據的(上限暫設 2)", got_un == [1, 3], str(got_un))
    finally:
        _sh.rmtree(ctx["root"], ignore_errors=True)


_RBJ_HINT_B = "--finding-source"
_RBJ_HINT_A = "沒依據,依 d1 降成建議"
_RBJ_HINT_C = "blocker 輪只能全折"
_RBJ_HINT_MAJOR = "先機械重現(d5)"


def t_basis_hints_printed():
    """[記帳依據判讀 S9] 一條 minor、一條 major 沒依據:記在有 major 席的輪印 --finding-source 那種 minor 提示與 major 的重現提示,
    每類各一行;只有 minor 席的輪印可附理由放行那種;有 blocker 席的輪印只能全折那種;回傳碼跟不印時(生效前)相同。
    計劃寫「同一份報告換到沒有 major 席的輪」,但報告裡有 major 時記帳等級不能低於報告(會被低報擋下),所以那一種用只有 minor 那條的報告。
    預期值:計劃〈預期值表〉S9。應抓到的錯:三種 minor 提示判錯輪、逐條各印一行、只看本筆不看同輪其他席、提示改了回傳碼。"""
    import shutil as _sh
    ctx = _rbj_repo()
    try:
        both = _rbj_report([("minor", "只有描述\n"), ("major", "只有描述\n")])
        minor_only = _rbj_report([("minor", "只有描述\n")])
        with _rbj_since(_RBJ_ON):
            r, _p = _rbj_rec(ctx, "code-rb-s9a", both, "major")
            mi, ma = _rbj_lines(r.stderr, "沒依據的 minor"), _rbj_lines(r.stderr, "沒依據的 major")
            check("S9 major 輪:rc0", r.returncode == 0, r.stderr[-300:])
            check("S9 major 輪:minor 提示一行、是 --finding-source 那種、列第 1 條", len(mi) == 1 and _RBJ_HINT_B in mi[0] and "第 1 條" in mi[0]
                  and _RBJ_HINT_A not in mi[0] and _RBJ_HINT_C not in mi[0], r.stderr[-600:])
            check("S9 major 輪:major 重現提示一行、列第 2 條", len(ma) == 1 and _RBJ_HINT_MAJOR in ma[0] and "第 2 條" in ma[0], r.stderr[-600:])
            r, _p = _rbj_rec(ctx, "code-rb-s9b", minor_only, "minor")
            mi = _rbj_lines(r.stderr, "沒依據的 minor")
            check("S9 只有 minor 席的輪:可附理由放行那種", r.returncode == 0 and len(mi) == 1 and _RBJ_HINT_A in mi[0] and _RBJ_HINT_B not in mi[0],
                  r.stderr[-600:])
            check("S9 只有 minor 席的輪:沒有 major 提示", not _rbj_lines(r.stderr, "沒依據的 major"), r.stderr[-300:])
            r0, _p = _rbj_rec(ctx, "code-rb-s9c", _rbj_report([("blocker", "依據: repro: x\n\n```\nboom\n```\n")]), "blocker", auditor="資安-sonnet")
            check("★前置★ S9 blocker 席先記", r0.returncode == 0, r0.stderr[-300:])
            r, _p = _rbj_rec(ctx, "code-rb-s9c", both, "major")
            mi = _rbj_lines(r.stderr, "沒依據的 minor")
            check("S9 有 blocker 席的輪:只能全折那種", r.returncode == 0 and len(mi) == 1 and _RBJ_HINT_C in mi[0] and _RBJ_HINT_B not in mi[0], r.stderr[-600:])
            r, _p = _rbj_rec(ctx, "code-rb-s9d", minor_only, "minor")
            check("★前置★ S9 不同迴圈的 major 席不影響", r.returncode == 0, r.stderr[-300:])
            r, _p = _rbj_rec(ctx, "code-rb-s9a", minor_only, "minor", rnd="r2", auditor="下一輪-sonnet")
            mi = _rbj_lines(r.stderr, "沒依據的 minor")
            check("S9 同迴圈上一輪有 major 席、這一輪只有 minor 席:照這一輪算,印可附理由放行那種", r.returncode == 0 and len(mi) == 1
                  and _RBJ_HINT_A in mi[0] and _RBJ_HINT_B not in mi[0], r.stderr[-600:])
            r, _p = _rbj_rec(ctx, "code-rb-s9f", _rbj_report([("minor", "依據: repro: x\n\n```\nboom\n```\n"), ("blocker", "只有描述\n")]), "blocker",
                            auditor="資安-sonnet")
            ma = _rbj_lines(r.stderr, "沒依據的 major")
            check("S9 blocker 等級沒依據的發現也印重現提示、列第 2 條", r.returncode == 0 and len(ma) == 1 and _RBJ_HINT_MAJOR in ma[0]
                  and "第 2 條" in ma[0], r.stderr[-600:])
        r_off, _p = _rbj_rec(ctx, "code-rb-s9e", both, "major")
        check("S9 回傳碼跟不印時(生效前)相同", r_off.returncode == 0 and not _rbj_lines(r_off.stderr, "沒依據"), r_off.stderr[-300:])
    finally:
        _sh.rmtree(ctx["root"], ignore_errors=True)


def t_false_positive_logged():
    """[記帳依據判讀 S10] 席報告的 `誤報: E…[, E…] 理由:…` 逐個編號記進 false_positives(id、source 取證據包那筆、why 前 200 字、seat=--auditor):
    兩行三個編號(含 -2 尾碼)記三筆;引句行(`引句:`、全形冒號的 `引句：` 都是)與圍欄內不算;同份報告重複的編號只記一次;`1. **誤報:** E…` 認得;
    600 個不同編號只記 500 筆、false_positives_total 600。預期值:計劃〈預期值表〉S10。
    應抓到的錯:圍欄或引句也算、重複記兩次、why 沒截、source 沒取或取錯筆、筆數沒上限、total 算成記下的筆數。"""
    import shutil as _sh
    m = _lng_module()
    ctx = _rbj_repo()
    hashes = {"a.txt": "1a2b3c4d5e6f", "b.txt": "222222222222", "c.txt": "222222222222"}
    real = m._evidence_pack_hash
    m._evidence_pack_hash = lambda f: hashes[f[1]] + "0" * 52   # 六欄的第 2 欄是檔名(_EVIDENCE_ID_FIELDS)
    try:
        lid = "code-rb-s10"
        _rbj_dispatch(ctx, lid, "r1")
        ev, doc = _rbj_pack(m, ctx, f"governance/review-reports/{lid}/r1-evidence.json",
                           [{"source": "secret-scan", "rule": "aws", "file": "a.txt", "line": 1, "fingerprint": "a.txt:aws:1"},
                            {"source": "pitfalls", "rule": "r", "file": "b.txt", "line": 1},
                            {"source": "lint:Fake", "rule": "r", "file": "c.txt", "line": 1}])
        m._evidence_pack_hash = real
        ids = {x["id"]: x["source"] for x in doc["items"]}
        check("★前置★ S10 證據包編號照預期", ids == {"E1a2b3c4d5e6f": "secret-scan", "E222222222222": "lint:Fake", "E222222222222-2": "pitfalls"}, str(ids))
        long_why = "長" * 10000
        text = _rbj_report([("minor", "依據: repro: x\n\n```\nboom\n```\n")],
                          head=("誤報: E1a2b3c4d5e6f 理由:測試檔裡的假金鑰\n"
                                "誤報: E1a2b3c4d5e6f 理由:跟 E555555555555 同一類(理由裡的編號不算)\n"
                                f"誤報: E111111111111, E222222222222-2 理由:{long_why}\n"
                                "引句:誤報: E333333333333 理由:引句不算\n"
                                "引句：誤報: E666666666666 理由:全形冒號的引句也不算\n"
                                "```\n誤報: E444444444444 理由:圍欄不算\n```\n"
                                "誤報: E111111111111 理由:重複的不記\n"))
        with _rbj_since(_RBJ_ON):
            r, _p = _rbj_rec(ctx, lid, text, "minor", ev=ev, auditor="誤報席-sonnet")
            check("★前置★ S10 記帳 rc0", r.returncode == 0, r.stderr[-400:])
            row = _rbj_last(ctx, lid)
            fp = row.get("false_positives") or []
            check("S10 三筆紀錄、照出現順序、引句與圍欄裡的不算、重複只記一次",
                  [x.get("id") for x in fp] == ["E1a2b3c4d5e6f", "E111111111111", "E222222222222-2"], str(fp)[:400])
            check("S10 false_positives_total 是 3", row.get("false_positives_total") == 3, str(row.get("false_positives_total")))
            byid = {x.get("id"): x for x in fp}
            check("S10 source 取證據包那筆;不在證據包的寫空字串",
                  byid.get("E1a2b3c4d5e6f", {}).get("source") == "secret-scan" and byid.get("E222222222222-2", {}).get("source") == "pitfalls"
                  and byid.get("E111111111111", {}).get("source") == "", str(fp)[:400])
            check("S10 why:短理由照抄、10000 字理由只留 200 字", byid.get("E1a2b3c4d5e6f", {}).get("why") == "測試檔裡的假金鑰"
                  and byid.get("E111111111111", {}).get("why") == "長" * 200 and byid.get("E222222222222-2", {}).get("why") == "長" * 200,
                  str([len(x.get("why") or "") for x in fp]))
            check("S10 seat 是 --auditor", all(x.get("seat") == "誤報席-sonnet" for x in fp), str(fp)[:300])
            r, _p = _rbj_rec(ctx, lid, _rbj_report([("minor", "依據: E1a2b3c4d5e6f\n")], head="1. **誤報:** E1a2b3c4d5e6f 理由:粗體編號寫法\n"),
                            "minor", ev=ev, auditor="粗體-sonnet")
            fp = _rbj_last(ctx, lid).get("false_positives") or []
            check("S10 `1. **誤報:** E…` 認得", r.returncode == 0 and [x.get("id") for x in fp] == ["E1a2b3c4d5e6f"], str(fp))
            # 代碼審 r3 邊界席:誤報行的行首寫法跟依據行同一套(列表符號 * 與 +、行首縮排、粗體只包標籤)
            for i, (head, label) in enumerate((("* 誤報: E1a2b3c4d5e6f 理由:星號\n", "列表符號 *"), ("+ 誤報: E1a2b3c4d5e6f 理由:加號\n", "列表符號 +"),
                                               ("  誤報: E1a2b3c4d5e6f 理由:縮排\n", "行首縮排兩格"),
                                               ("**誤報**: E1a2b3c4d5e6f 理由:粗體\n", "粗體只包標籤、冒號在外"))):
                r, _p = _rbj_rec(ctx, lid, _rbj_report([("minor", "只有描述\n")], head=head), "minor", ev=ev, auditor=f"誤報寫法{i}-sonnet")
                fp = _rbj_last(ctx, lid).get("false_positives") or []
                check(f"S10 誤報行{label}認得", r.returncode == 0 and [x.get("id") for x in fp] == ["E1a2b3c4d5e6f"], str(fp) + r.stderr[-200:])
            many = "".join(f"誤報: E{i:012x} 理由:批次\n" for i in range(1, 601))
            r, _p = _rbj_rec(ctx, lid, _rbj_report([("minor", "只有描述\n")], head=many), "minor", ev=ev, auditor="大量-sonnet")
            row = _rbj_last(ctx, lid)
            fp = row.get("false_positives") or []
            check("S10 600 個不同編號 → 記 500 筆、total 600", r.returncode == 0 and len(fp) == 500 and row.get("false_positives_total") == 600,
                  f"{len(fp)} {row.get('false_positives_total')}")
            check("S10 留下的是前 500 個", [x.get("id") for x in fp] == [f"E{i:012x}" for i in range(1, 501)], str(fp[-1:]))
    finally:
        m._evidence_pack_hash = real
        _sh.rmtree(ctx["root"], ignore_errors=True)


def t_secret_hits_without_disposition_listed():
    """[記帳依據判讀 S11] 載體記帳時,證據包裡沒放行的密鑰命中,編號沒在這個迴圈任何一份已記帳報告(含前幾輪)的誤報行或發現的依據行出現,
    就印成清單並留一筆 canary warned 事件;已放行(waived)的不列;secret-scan 狀態 not_checked、omitted 大於 0、沒有 secret-scan 那列
    三種沒核完各印「密鑰去向沒核完」並各留一筆事件(每筆都有去向也留);
    某席報告的 sha256 跟帳上對不上時那份跳過並印一行(它的誤報改列進清單);30 筆沒去向時事件只列 20 個編號。
    預期值:計劃〈預期值表〉S11。應抓到的錯:只看本輪、只看誤報行或只看依據行、已放行的也列、沒核完當成都有去向、改過的報告照讀、事件編號沒上限。"""
    import shutil as _sh
    m = _lng_module()
    ctx = _rbj_repo()
    try:
        sec = [{"source": "secret-scan", "rule": "aws", "file": f"k{i}.txt", "line": 1, "fingerprint": f"k{i}.txt:aws:1"} for i in range(3)]
        sec.append({"source": "secret-scan", "rule": "aws", "file": "w.txt", "line": 1, "fingerprint": "w.txt:aws:1", "waived": True})

        def setup(lid, rows=None, n_extra=0):
            _rbj_dispatch(ctx, lid, "r2")
            extra = [{"source": "secret-scan", "rule": "gh", "file": f"x{i:02d}.txt", "line": 1, "fingerprint": f"x{i}"} for i in range(n_extra)]
            ev, doc = _rbj_pack(m, ctx, f"governance/review-reports/{lid}/r2-evidence.json", sec + extra, rows=rows)
            byf = {x["file"]: x["id"] for x in doc["items"]}
            return ev, byf

        car = _rbj_report([("minor", "依據: repro: x\n\n```\nboom\n```\n")], head=_MR_Q)
        with _rbj_since(_RBJ_ON):
            lid = "code-rb-s11a"
            ev, byf = setup(lid)
            a, b, c, w = byf["k0.txt"], byf["k1.txt"], byf["k2.txt"], byf["w.txt"]
            r1, _p = _rbj_rec(ctx, lid, _rbj_report([("minor", "只有描述\n")], head=f"誤報: {b} 理由:測試用假值\n"), "minor", rnd="r1")
            r2, _p = _rbj_rec(ctx, lid, _rbj_report([("minor", f"依據: {a}\n")]), "minor", ev=ev, rnd="r2")
            check("★前置★ S11 r1 席(誤報行)與 r2 席(依據行)記帳 rc0", r1.returncode == 0 and r2.returncode == 0, r1.stderr[-300:] + r2.stderr[-300:])
            e0 = len(_rbj_events(ctx, "review-basis-secret-unresolved"))
            r, _p = _rbj_rec(ctx, lid, car, "minor", ev=ev, rnd="r2", auditor="載體-sonnet", carrier="c1")
            check("★前置★ S11 載體記帳 rc0", r.returncode == 0, r.stderr[-500:])
            lst = _rbj_lines(r.stderr, "密鑰命中沒有去向")
            check("S11 清單只列都沒出現的那一筆(依據行、上一輪誤報行、已放行的都不列)",
                  len(lst) == 1 and c in lst[0] and a not in lst[0] and b not in lst[0] and w not in lst[0], r.stderr[-600:])
            evs = _rbj_events(ctx, "review-basis-secret-unresolved")
            check("S11 留一筆 canary warned 事件、n=1、帶那個編號", len(evs) == e0 + 1 and "n=1" in evs[-1]["note"] and c in evs[-1]["note"],
                  str(evs[-1:])[:300])
            check("S11 核完的不印沒核完", not _rbj_lines(r.stderr, "密鑰去向沒核完"), r.stderr[-300:])
            r, _p = _rbj_rec(ctx, lid, _rbj_report([("minor", "依據: repro: x\n\n```\nboom\n```\n")], head=f"誤報: {b} 理由:x\n"), "minor", ev=ev, rnd="r2",
                            auditor="席位-sonnet")
            check("S11 不是載體的席位記帳不印密鑰清單", r.returncode == 0 and not _rbj_lines(r.stderr, "密鑰"), r.stderr[-300:])

            lid = "code-rb-s11b"
            ev, byf = setup(lid, rows=[{"source": s, "state": ("not_checked" if s == "secret-scan" else "checked"), "detail": ""} for s, _x in _RBJ_ROWS])
            e0 = len(_rbj_events(ctx, "review-basis-secret-unresolved"))
            r, _p = _rbj_rec(ctx, lid, _rbj_report([("minor", "".join(f"依據: {x}\n" for x in byf.values()))], head=_MR_Q), "minor", ev=ev, rnd="r2",
                            auditor="載體-sonnet", carrier="c1")
            check("S11 secret-scan 狀態 not_checked:印「密鑰去向沒核完」、不印都有去向", r.returncode == 0 and _rbj_lines(r.stderr, "密鑰去向沒核完")
                  and not _rbj_lines(r.stderr, "都有去向"), r.stderr[-500:])
            check("S11 not_checked(每筆都有去向):仍留一筆 canary warned 事件、n=0", len(_rbj_events(ctx, "review-basis-secret-unresolved")) == e0 + 1
                  and "n=0" in _rbj_events(ctx, "review-basis-secret-unresolved")[-1]["note"], str(_rbj_events(ctx, "review-basis-secret-unresolved")[-1:])[:300])

            lid = "code-rb-s11e"
            ev, byf = setup(lid, rows=[{"source": s, "state": "checked", "detail": "", "omitted": (2 if s == "secret-scan" else 0)} for s, _x in _RBJ_ROWS])
            e0 = len(_rbj_events(ctx, "review-basis-secret-unresolved"))
            r, _p = _rbj_rec(ctx, lid, _rbj_report([("minor", "".join(f"依據: {x}\n" for x in byf.values()))], head=_MR_Q), "minor", ev=ev, rnd="r2",
                            auditor="載體-sonnet", carrier="c1")
            check("S11 secret-scan 有 omitted 筆沒寫進來:印「密鑰去向沒核完」", r.returncode == 0 and _rbj_lines(r.stderr, "密鑰去向沒核完"), r.stderr[-400:])
            check("S11 omitted 大於 0(每筆都有去向):仍留一筆 canary warned 事件", len(_rbj_events(ctx, "review-basis-secret-unresolved")) == e0 + 1)
            for om, label in ((1, "omitted=1(門檻的下緣)"), (0, "omitted=0")):
                lid = f"code-rb-s11om{om}"
                ev, byf = setup(lid, rows=[{"source": s, "state": "checked", "detail": "", "omitted": (om if s == "secret-scan" else 0)}
                                           for s, _x in _RBJ_ROWS])
                e0 = len(_rbj_events(ctx, "review-basis-secret-unresolved"))
                r, _p = _rbj_rec(ctx, lid, _rbj_report([("minor", "".join(f"依據: {x}\n" for x in byf.values()))], head=_MR_Q), "minor", ev=ev,
                                rnd="r2", auditor="載體-sonnet", carrier="c1")
                bad = bool(_rbj_lines(r.stderr, "密鑰去向沒核完"))
                check(f"S11 secret-scan {label}:{'印' if om else '不印'}「密鑰去向沒核完」", r.returncode == 0 and bad == bool(om)
                      and bool(_rbj_lines(r.stderr, "都有去向")) != bool(om), r.stderr[-400:])
                check(f"S11 secret-scan {label}(每筆都有去向):{'留' if om else '不留'}事件",
                      len(_rbj_events(ctx, "review-basis-secret-unresolved")) == e0 + om)

            lid = "code-rb-s11f"
            _rbj_dispatch(ctx, lid, "r2")
            ev, doc = _rbj_pack(m, ctx, f"governance/review-reports/{lid}/r2-evidence.json", sec,
                                mutate=lambda d: d.update(sources=[x for x in d["sources"] if x["source"] != "secret-scan"]))
            byf = {x["file"]: x["id"] for x in doc["items"]}
            check("★前置★ S11 證據包真的沒有 secret-scan 那列", all(x["source"] != "secret-scan" for x in doc["sources"]), str(doc["sources"]))
            e0 = len(_rbj_events(ctx, "review-basis-secret-unresolved"))
            r, _p = _rbj_rec(ctx, lid, _rbj_report([("minor", "".join(f"依據: {x}\n" for x in byf.values()))], head=_MR_Q), "minor", ev=ev, rnd="r2",
                            auditor="載體-sonnet", carrier="c1")
            check("S11 證據包沒有 secret-scan 那列(當沒檢查):印「密鑰去向沒核完」", r.returncode == 0 and _rbj_lines(r.stderr, "密鑰去向沒核完")
                  and not _rbj_lines(r.stderr, "都有去向"), r.stderr[-400:])
            check("S11 沒有 secret-scan 那列(每筆都有去向):仍留一筆 canary warned 事件", len(_rbj_events(ctx, "review-basis-secret-unresolved")) == e0 + 1)

            lid = "code-rb-s11g"
            ev, byf = setup(lid)
            e0 = len(_rbj_events(ctx, "review-basis-secret-unresolved"))
            r, _p = _rbj_rec(ctx, lid, _rbj_report([("minor", "依據: " + " ".join(byf.values()) + "\n")], head=_MR_Q), "minor", ev=ev, rnd="r2",
                            auditor="載體-sonnet", carrier="c1")
            check("S11 每筆都有去向而且核完(同一行依據列了好幾個編號也算):印「密鑰命中都有去向」、不印清單、不留事件", r.returncode == 0 and _rbj_lines(r.stderr, "密鑰命中都有去向")
                  and not _rbj_lines(r.stderr, "密鑰命中沒有去向") and len(_rbj_events(ctx, "review-basis-secret-unresolved")) == e0, r.stderr[-400:])

            lid = "code-rb-s11c"
            ev, byf = setup(lid)
            a, b, c = byf["k0.txt"], byf["k1.txt"], byf["k2.txt"]
            _r, p1 = _rbj_rec(ctx, lid, _rbj_report([("minor", "只有描述\n")], head=f"誤報: {b} 理由:測試用假值\n"), "minor", rnd="r1")
            _rbj_rec(ctx, lid, _rbj_report([("minor", f"依據: {a}\n")]), "minor", ev=ev, rnd="r2")
            p1.write_text(p1.read_text(encoding="utf-8").replace("測試用假值", "測試用假直"), encoding="utf-8")
            r, _p = _rbj_rec(ctx, lid, car, "minor", ev=ev, rnd="r2", auditor="載體-sonnet", carrier="c1")
            lst = _rbj_lines(r.stderr, "密鑰命中沒有去向")
            check("S11 r1 那份改了一字:印一行跳過", r.returncode == 0 and len([ln for ln in _rbj_lines(r.stderr, "report_sha256") if p1.name in ln]) == 1,
                  r.stderr[-600:])
            check("S11 r1 那份跳過後,它誤報行的那筆改列進清單", len(lst) == 1 and b in lst[0] and c in lst[0] and a not in lst[0], r.stderr[-600:])

            lid = "code-rb-s11d"
            ev, byf = setup(lid, n_extra=27)
            e0 = len(_rbj_events(ctx, "review-basis-secret-unresolved"))
            r, _p = _rbj_rec(ctx, lid, car, "minor", ev=ev, rnd="r2", auditor="載體-sonnet", carrier="c1")
            evs = _rbj_events(ctx, "review-basis-secret-unresolved")
            import re as _re
            got = _re.findall(r"E[0-9a-f]{12}(?:-[0-9]+)?", evs[-1]["note"]) if len(evs) == e0 + 1 else []
            check("S11 30 筆沒去向:事件 n=30、只列 20 個編號", r.returncode == 0 and len(evs) == e0 + 1 and "n=30" in evs[-1]["note"] and len(got) == 20,
                  str(evs[-1:])[:400])
    finally:
        _sh.rmtree(ctx["root"], ignore_errors=True)


def t_basis_pack_strings_sanitized():
    """[記帳依據判讀 乙] 證據包是外來檔:items[].id 帶 ESC 序列與換行時,印到終端的密鑰清單與寫進治理帳的 canary 事件都先過 _esc_clean
    (沒有 ESC、換行不把一筆拆成兩行);false_positives[].source 帶 ESC 與 500 字時,寫進帳的 source 去掉控制字元、截到 200 字。
    應抓到的錯:外來字串原樣印到終端或寫進事件、source 沒上限。"""
    import shutil as _sh
    m = _lng_module()
    ctx = _rbj_repo()
    bad_id = "E\x1b[31mPWN\x1b[0m\nfake"
    good_id = "E0000000000cd"

    long_id = "E" + "x" * 59

    def poison(d):
        d["items"][0]["id"] = bad_id
        d["items"].append({"id": long_id, "source": "secret-scan", "rule": "aws", "file": "l.txt", "line": 1})
        d["items"].append({"id": good_id, "source": "\x1b[2J" + "s" * 500, "rule": "r", "file": "z.txt", "line": 1})
    try:
        lid = "code-rb-esc"
        _rbj_dispatch(ctx, lid, "r1")
        ev, doc = _rbj_pack(m, ctx, f"governance/review-reports/{lid}/r1-evidence.json",
                            [{"source": "secret-scan", "rule": "aws", "file": "k.txt", "line": 1, "fingerprint": "k"}], mutate=poison)
        check("★前置★ 乙 證據包真的帶 ESC 與換行的 id", any(x["id"] == bad_id for x in doc["items"]), str(doc["items"])[:200])
        car = _rbj_report([("minor", "依據: repro: x\n\n```\nboom\n```\n")], head=_MR_Q + f"誤報: {good_id} 理由:x\n")
        with _rbj_since(_RBJ_ON):
            r, _p = _rbj_rec(ctx, lid, car, "minor", ev=ev, auditor="載體-sonnet", carrier="c1")
        check("★前置★ 乙 載體記帳 rc0", r.returncode == 0, r.stderr[-400:])
        lst = _rbj_lines(r.stderr, "密鑰命中沒有去向")
        check("乙 密鑰清單印到終端前消毒:stderr 沒有 ESC、換行沒把那筆拆成兩行", "\x1b" not in r.stderr and len(lst) == 1 and "fake" in lst[0],
              repr(r.stderr[-400:]))
        check("乙 證據包的超長編號印出時截到 40 字", len(lst) == 1 and ("E" + "x" * 39 + "…") in lst[0] and "x" * 40 not in lst[0], repr(lst)[:300])
        evs = _rbj_events(ctx, "review-basis-secret-unresolved")
        check("乙 canary 事件的編號消毒:沒有 ESC、沒有換行", len(evs) == 1 and "\x1b" not in evs[0]["note"] and "\n" not in evs[0]["note"],
              repr(evs)[:300])
        fp = _rbj_last(ctx, lid).get("false_positives") or []
        src = fp[0].get("source") if fp else None
        check("乙 false_positives 的 source 去掉控制字元、最多 200 字", isinstance(src, str) and "\x1b" not in src and 0 < len(src) <= 200,
              repr(src)[:300])
        # 代碼審 r3 邊界席:席報告自填的依據值也是外來字串——看不懂的寫法、file: 路徑帶 ESC 時,寫進帳的 why 先過 _esc_clean
        seat = _rbj_report([("minor", "依據: \x1b[31mX\x1b[0m\n"), ("minor", "依據: file: `src/\x1b[2Jx.py:1`\n")])
        with _rbj_since(_RBJ_ON):
            r, _p = _rbj_rec(ctx, lid, seat, "minor", ev=ev, auditor="控制字元-sonnet")
        it = _rbj_items(_rbj_last(ctx, lid))
        whys = [str(it.get(n, {}).get("why")) for n in (1, 2)]
        check("乙 依據值帶 ESC:兩條都沒依據、寫進帳的 why 沒有 ESC(原字其餘照留)", r.returncode == 0
              and all(it.get(n, {}).get("state") == "none" for n in (1, 2)) and all("\x1b" not in w for w in whys)
              and "X" in whys[0] and "x.py" in whys[1], repr(whys) + r.stderr[-200:])
    finally:
        _sh.rmtree(ctx["root"], ignore_errors=True)


def t_gov_stats_false_positive_dedupe():
    """[記帳依據判讀 S12] gov --stats 的誤報段:同一席同一份報告記了兩筆帳(留痕一筆、當載體一筆)都帶同一筆誤報只算一次,依 source 分;
    別席報同一筆另算;同一席同一份報告兩個不同編號算兩筆;帳上 false_positives 或 basis_items 有一個元素是字串時,那列跳過、gov 照常印完;
    時間窗取 --since 與 90 天較短者(函式層直接驗:60 天前那筆在 --since 7 不算、--since 90 算)。
    預期值:計劃〈預期值表〉S12。應抓到的錯:不去重、去重鍵少了席名或編號、壞元素讓 gov 當掉或把壞列算進去、不看 --since 只看 90 天。"""
    import json as _j
    import shutil as _sh
    m = _lng_module()
    ctx = _rbj_repo()
    root, v = ctx["root"], ctx["v"]
    try:
        lid = "code-rb-s12"
        _rbj_dispatch(ctx, lid, "r1")
        ev, doc = _rbj_pack(m, ctx, f"governance/review-reports/{lid}/r1-evidence.json",
                           [{"source": "secret-scan", "rule": "aws", "file": "a.txt", "line": 1, "fingerprint": "f"}])
        eid = doc["items"][0]["id"]
        text = _rbj_report([("minor", "依據: repro: x\n\n```\nboom\n```\n")], head=_MR_Q + f"誤報: {eid} 理由:測試假值\n")
        p = ctx["root"] / "governance" / "review-reports" / lid / "r1-同席.md"
        with _rbj_since(_RBJ_ON):
            r1, _p = _rbj_rec(ctx, lid, text, "minor", ev=ev, auditor="同席-sonnet", path=p)
            r2, _p = _rbj_rec(ctx, lid, text, "minor", ev=ev, auditor="同席-sonnet", carrier="c1", path=p)
        rows = _mr_rows(root, lid)
        check("★前置★ S12 同席同報告兩筆帳都帶同一筆誤報", r1.returncode == 0 and r2.returncode == 0 and len(rows) == 2
              and all([x.get("id") for x in r.get("false_positives") or []] == [eid] for r in rows), r1.stderr[-300:] + r2.stderr[-300:])

        def fp_line(out):
            return next((ln for ln in out.splitlines() if "AI 判誤報" in ln), "")
        g = run(v, "gov", "--stats", "--since", "90")
        ln = fp_line(g.stdout)
        check("S12 誤報段只算 1 筆、依 source 分", g.returncode == 0 and "共 1 筆" in ln and "secret-scan 1" in ln, g.stdout[-800:])
        check("S12 誤報段印抽查指令", "抽查" in g.stdout and "false_positives" in g.stdout, g.stdout[-500:])
        led = root / "docs" / ".canary-log.jsonl"
        base_row = rows[0]
        with open(led, "a", encoding="utf-8") as f:
            f.write(_j.dumps(dict(base_row, token="CANARY-bad00001", auditor="壞一-sonnet", false_positives=["x"]), ensure_ascii=False) + "\n")
            f.write(_j.dumps(dict(base_row, token="CANARY-bad00002", auditor="壞二-sonnet", basis_items=["x"]), ensure_ascii=False) + "\n")
        g = run(v, "gov", "--stats", "--since", "90")
        check("S12 壞元素的列跳過、gov 照常印完", g.returncode == 0 and "Traceback" not in g.stderr and "共 1 筆" in fp_line(g.stdout)
              and "近 90 天共" in g.stdout, g.stdout[-500:] + g.stderr[-300:])
        # 代碼審 r3 邊界席:元素是物件、但某個鍵的型別不對(source 是物件、basis_items 的 n 是字串)→ 那一列整列跳過、不當掉
        bad_bi = {"n": "1", "sev": "minor", "state": "none", "kind": "", "why": ""}
        with open(led, "a", encoding="utf-8") as f:
            f.write(_j.dumps(dict(base_row, token="CANARY-bad00003", auditor="壞三-sonnet",
                                  false_positives=[dict(base_row["false_positives"][0], source={"x": 1}, seat="壞三-sonnet")]), ensure_ascii=False) + "\n")
            f.write(_j.dumps(dict(base_row, token="CANARY-bad00004", auditor="壞四-sonnet", basis_items=[bad_bi],
                                  false_positives=[dict(base_row["false_positives"][0], seat="壞四-sonnet")]), ensure_ascii=False) + "\n")
        g = run(v, "gov", "--stats", "--since", "90")
        check("S12 元素是物件但鍵的型別不對(source 是物件、basis_items 的 n 是字串):那兩列跳過、gov 照常印完", g.returncode == 0
              and "Traceback" not in g.stderr and "共 1 筆" in fp_line(g.stdout) and "近 90 天共" in g.stdout, g.stdout[-500:] + g.stderr[-300:])
        with open(led, "a", encoding="utf-8") as f:
            f.write(_j.dumps(dict(base_row, token="CANARY-other001", auditor="別席-sonnet",
                                  false_positives=[dict(base_row["false_positives"][0], seat="別席-sonnet")]), ensure_ascii=False) + "\n")
        g = run(v, "gov", "--stats", "--since", "90")
        check("S12 別席報同一筆另算 → 共 2 筆", "共 2 筆" in fp_line(g.stdout), fp_line(g.stdout))
        fp0 = base_row["false_positives"][0]
        with open(led, "a", encoding="utf-8") as f:
            f.write(_j.dumps(dict(base_row, token="CANARY-resha001", report_sha256="f" * 64), ensure_ascii=False) + "\n")
            f.write(_j.dumps(dict(base_row, token="CANARY-nosrc001", auditor="外席-sonnet", false_positives=[dict(fp0, source="", seat="外席-sonnet")]),
                             ensure_ascii=False) + "\n")
            f.write(_j.dumps(dict(base_row, token="CANARY-old00001", auditor="舊席-sonnet", ts="2020-01-01T09:00:00+08:00",
                                  false_positives=[dict(fp0, seat="舊席-sonnet")]), ensure_ascii=False) + "\n")
        g = run(v, "gov", "--stats", "--since", "90")
        ln = fp_line(g.stdout)
        check("S12 同席換了一份報告(sha256 不同)另算、證據包外的標(證據包外)、90 天前的不算 → 共 4 筆",
              "共 4 筆" in ln and "secret-scan 3" in ln and "(證據包外) 1" in ln, ln)
        g = run(v, "gov", "--stats", "--since", "3000")
        ln = fp_line(g.stdout)
        check("S12 --since 比 90 長:誤報段仍只看近 90 天(2020 年那筆不算)", "共 4 筆" in ln and "近 90 天" in ln, ln)
        g = run(v, "gov", "--stats", "--since", "30")
        check("S12 --since 比 90 短時段名照 --since", "近 30 天" in fp_line(g.stdout), fp_line(g.stdout))
        with open(led, "a", encoding="utf-8") as f:
            f.write(_j.dumps(dict(base_row, token="CANARY-twoid001", auditor="雙號-sonnet", report_sha256="e" * 64,
                                  false_positives=[dict(fp0, seat="雙號-sonnet"), dict(fp0, id="E0000000000ab", seat="雙號-sonnet")]),
                             ensure_ascii=False) + "\n")
        g = run(v, "gov", "--stats", "--since", "90")
        check("S12 同一席同一份報告兩個不同編號的誤報算 2 筆(去重鍵含編號)→ 共 6 筆", "共 6 筆" in fp_line(g.stdout), fp_line(g.stdout))
        import contextlib as _cl
        import datetime as _dt
        import io as _io
        old = (_dt.datetime.now().astimezone() - _dt.timedelta(days=60)).isoformat()
        win = [dict(base_row, gate="canary", ts=old, auditor="六十天-sonnet", false_positives=[dict(fp0, seat="六十天-sonnet")])]   # gate 是 gov 讀帳時補的

        def fp_text(since):
            buf = _io.StringIO()
            with _cl.redirect_stdout(buf):
                m._render_gov_false_positives(win, since, (_dt.date.today() - _dt.timedelta(days=since)).isoformat())
            return buf.getvalue()
        check("S12 --since 7:60 天前那筆不算進誤報段(數字跟標籤一致)", "AI 判誤報" not in fp_text(7), fp_text(7))
        check("S12 --since 90:60 天前那筆算進去、標近 90 天", "共 1 筆" in fp_text(90) and "近 90 天" in fp_text(90), fp_text(90))
        buf = _io.StringIO()
        with _cl.redirect_stdout(buf):
            m._render_gov_false_positives(win, 90, (_dt.date.today() - _dt.timedelta(days=90)).isoformat(), "/帳 本/canary log.jsonl")
        check("S12 抽查指令的帳本路徑含空白時加 shell 引號(照貼得上)", "'/帳 本/canary log.jsonl'" in buf.getvalue(), buf.getvalue()[-300:])
    finally:
        _sh.rmtree(ctx["root"], ignore_errors=True)
