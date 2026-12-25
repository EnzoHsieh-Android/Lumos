# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_130_deploy_cluster:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ───────────────────────── 部署後驗收第二批:觀測項(Projects/部署後驗收第二批_計劃)─────────────────────────
# 不連 Azure 也不連真的 Prometheus:az 是一支照劇本回話的假執行檔,Prometheus 是場地那台本機 HTTP 伺服器;時鐘換成固定值。
_DV_T0 = 1797084000.0       # 2026-12-12T14:00:00 世界協調時間
_DV_AI = {"kind": "app-insights", "app": "orders-ai", "resource_group": "orders-rg", "role": "order-api"}
_DV_PROM = {"kind": "prometheus", "service": "prometheus-server", "port": 9090, "namespace": "monitoring",
            "query": "sum(increase(x_total[$window]))"}
_DV_PROM_EP = {"kind": "prometheus", "endpoint": "https://x.prometheus.monitor.azure.com/", "query": "sum(increase(x_total[$window]))"}


def _dv_obs_checklist(observe, queues=False, seconds=60, grace=0, production=False):
    wl = {"deployment": "order-worker", "observe": observe}
    if queues:
        wl["queues"] = [_dv_queue()]
    ns = {"workloads": [wl]}
    if production is not None:
        ns["production"] = production
    c = _dv_checklist({"dev": ns}, observe=seconds)
    if grace is not None:
        c["ingest_grace_seconds"] = grace
    return c


def _dv_scalar(v):
    return {"status": "success", "data": {"resultType": "scalar", "result": [1797084065.0, v]}}


def _dv_vector(*vals):
    return {"status": "success", "data": {"resultType": "vector", "result": [{"metric": {}, "value": [1797084065.0, v]} for v in vals]}}


def _dv_obs_start(lab, at=_DV_T0):
    lab.clock(at)
    rc, out = lab.run("start")
    return rc == 3 and len(lab.bases()) == 1, f"start rc={rc} {out}"


def _dv_obs_case(observe, after=65, az=None, prom=None, setup=None, finish_clock=None, **ck):
    """開場地 → start → 把時鐘撥到 after 秒後 → finish → 收場地。回 dict(rc、out、收據、az 與 kubectl 的呼叫、Prometheus 收到的請求)。
    setup(lab) 在 start 之後、finish 之前跑(換假回應、改常數;回一個函式的話收場地前會叫它還原)。"""
    lab = _dv_ready_lab(_dv_obs_checklist(observe, **ck))
    undo = None
    try:
        if ck.get("queues"):
            lab.stats("orders", publish=10, ack=10)
        ok, why = _dv_obs_start(lab)
        if not ok:
            return {"rc": None, "out": why, "rcpts": [], "az": [], "calls": [], "prom": []}
        if ck.get("queues"):
            lab.stats("orders", publish=15, ack=15)
        lab.clear()
        lab.scn["az"] = az if az is None or isinstance(az, list) else [az]
        if lab.scn["az"] is None:
            del lab.scn["az"]
        if prom is not None:
            lab.prom = prom
        if setup:
            undo = setup(lab)
        lab.clock(*(finish_clock or (_DV_T0 + after,)))
        try:
            rc, out = lab.run("finish")
        except Exception as e:      # 沒接住的例外就是測試要抓的錯
            rc, out = "例外", repr(e)[:300]
        return {"rc": rc, "out": out, "rcpts": lab.receipts(), "az": lab.az_calls(), "calls": lab.calls(), "prom": list(lab.prom_hits)}
    finally:
        if callable(undo):
            undo()
        lab.close()


def _dv_arg(argv, flag):
    return argv[argv.index(flag) + 1] if flag in argv else None


def t_deploy_observe_checklist_malformed():
    """[S1] 觀測項格式錯(型別、範圍、字元、二擇一、合計超過 8 項)→ 結束碼 2、印欄位、不寫收據、不丟例外;邊界上的合法值不報錯。"""
    ep = "https://x.prometheus.monitor.azure.com"

    def mk(ai=None, prom=None, top=None, drop=(), ep_mode=False, raw=None):
        a, pm = dict(_DV_AI), dict(_DV_PROM_EP if ep_mode else _DV_PROM)
        a.update(ai or {})
        pm.update(prom or {})
        for k in drop:
            a.pop(k, None)
            pm.pop(k, None)
        c = _dv_obs_checklist([a, pm], grace=None)
        c.update(top or {})
        if raw:
            raw(c["contexts"]["kind-lab"]["namespaces"]["dev"])
        return c

    def two_wl(n, m=None):
        def f(ns):
            ns["workloads"] = [{"deployment": "order-worker", "observe": [dict(_DV_AI)] * n},
                               {"deployment": "order-api", "observe": [dict(_DV_AI)] * (n if m is None else m)}]
        return f

    def ep_len(n):              # 形狀合法、總長剛好 n 字的代管網址
        tail = ".prometheus.monitor.azure.com"
        return "https://" + "a" * (n - len("https://") - len(tail)) + tail

    def wl0(**kw):
        return lambda ns: ns["workloads"][0].update(kw)
    bad = [
        ("①observe 寫成物件", mk(raw=wl0(observe={})), "observe"),
        ("②兩個工作負載各 5 項", mk(raw=two_wl(5)), "observe"),
        ("③kind=datadog", mk(ai={"kind": "datadog"}), "不支援"),
        ("④缺 role", mk(drop=("role",)), "role"),
        ("⑤role 含引號", mk(ai={"role": 'a"b'}), "role"),
        ("⑥app=-x", mk(ai={"app": "-x"}), "這一版不支援"),
        ("⑦min_requests=0", mk(ai={"min_requests": 0}), "min_requests"),
        ("⑧min_requests=true", mk(ai={"min_requests": True}), "min_requests"),
        ("⑨max_failure_ratio=1.5", mk(ai={"max_failure_ratio": 1.5}), "max_failure_ratio"),
        ("⑩max_failure_ratio 是字串", mk(ai={"max_failure_ratio": "0.5"}), "max_failure_ratio"),
        ("⑪service 與 endpoint 都寫", mk(prom={"endpoint": ep}), "endpoint"),
        ("⑫兩個都沒寫", mk(drop=("service", "port", "namespace")), "service"),
        ("⑬endpoint 是 http", mk(prom={"endpoint": "http://x.prometheus.monitor.azure.com"}, ep_mode=True), "endpoint"),
        ("⑭endpoint 是別的網域", mk(prom={"endpoint": "https://evil.example.com"}, ep_mode=True), "endpoint"),
        ("⑮endpoint 帶帳密", mk(prom={"endpoint": "https://u:p@x.prometheus.monitor.azure.com"}, ep_mode=True), "endpoint"),
        ("⑯query 空字串", mk(prom={"query": ""}), "query"),
        ("⑰query 2001 字", mk(prom={"query": "a" * 2001}), "query"),
        ("⑱min_value=true", mk(prom={"min_value": True}), "min_value"),
        ("⑲ingest_grace_seconds=901", mk(top={"ingest_grace_seconds": 901}), "ingest_grace_seconds"),
        ("⑳ingest_grace_seconds=-1", mk(top={"ingest_grace_seconds": -1}), "ingest_grace_seconds"),
        ("㉑role 結尾多換行", mk(ai={"role": "order-api\n"}), "role"),
        ("㉒role 是中文", mk(ai={"role": "訂單"}), "role"),
        ("㉓subscription 含分號", mk(ai={"subscription": "a;b"}), "subscription"),
        ("㉔exclude_paths 含空白", mk(ai={"exclude_paths": ["/a b"]}), "exclude_paths"),
        ("㉕exclude_paths 11 項", mk(ai={"exclude_paths": [f"/p{i}" for i in range(11)]}), "exclude_paths"),
        ("㉖service 不是合法名稱", mk(prom={"service": "Prom_Server"}), "service"),
        ("㉗寫 service 沒寫 port", mk(drop=("port",)), "port"),
        ("㉘port=70000", mk(prom={"port": 70000}), "port"),
        ("㉙namespace=-x", mk(prom={"namespace": "-x"}), "namespace"),
        ("㉚寫 endpoint 又寫 port", mk(prom={"port": 9090}, ep_mode=True), "port"),
        ("㉛endpoint 帶埠", mk(prom={"endpoint": ep + ":8443"}, ep_mode=True), "endpoint"),
        ("㉜endpoint 帶路徑", mk(prom={"endpoint": ep + "/api"}, ep_mode=True), "endpoint"),
        ("㉝endpoint 帶查詢字串", mk(prom={"endpoint": ep + "?a=1"}, ep_mode=True), "endpoint"),
        ("㉞query 含控制字元", mk(prom={"query": "up\x07"}), "query"),
        ("㉟min_value 是字串", mk(prom={"min_value": "1"}), "min_value"),
        ("㊺query 中間有換行", mk(prom={"query": "sum(\nup)"}), "query"),
        ("㊻ingest_grace_seconds=true", mk(top={"ingest_grace_seconds": True}), "ingest_grace_seconds"),
        ("㊼ingest_grace_seconds 是字串", mk(top={"ingest_grace_seconds": "180"}), "ingest_grace_seconds"),
        ("㊽ingest_grace_seconds=180.0", mk(top={"ingest_grace_seconds": 180.0}), "ingest_grace_seconds"),
        ("㊾resource_group 含空白", mk(ai={"resource_group": "a b"}), "resource_group"),
        ("㊿寫 endpoint 又寫 namespace", mk(prom={"namespace": "monitoring"}, ep_mode=True), "namespace"),
        ("(51)exclude_paths 只有斜線", mk(ai={"exclude_paths": ["/"]}), "exclude_paths"),
        ("(52)exclude_paths 沒斜線開頭", mk(ai={"exclude_paths": ["health"]}), "exclude_paths"),
        ("(53)exclude_paths 斜線結尾", mk(ai={"exclude_paths": ["/health/"]}), "exclude_paths"),
        ("(54)endpoint 結尾多問號", mk(prom={"endpoint": ep + "?"}, ep_mode=True), "endpoint"),
        ("(55)endpoint 結尾多井號", mk(prom={"endpoint": ep + "#"}, ep_mode=True), "endpoint"),
        ("(56)endpoint 結尾多冒號", mk(prom={"endpoint": ep + ":"}, ep_mode=True), "endpoint"),
        ("(57)endpoint 結尾多換行", mk(prom={"endpoint": ep + "\n"}, ep_mode=True), "endpoint"),
        ("(58)endpoint 沒有工作區那一段", mk(prom={"endpoint": "https://.prometheus.monitor.azure.com"}, ep_mode=True), "endpoint"),
        ("(59)endpoint 用反斜線接網域", mk(prom={"endpoint": "https://evil.example.com\\.prometheus.monitor.azure.com"}, ep_mode=True), "endpoint"),
        ("(60)min_value 是 1 後面 400 個 0", mk(prom={"min_value": 10 ** 400}), "min_value"),
        ("(61)max_failure_ratio 是 NaN", mk(ai={"max_failure_ratio": float("nan")}), "max_failure_ratio"),
        ("(62)min_value 是 Infinity", mk(prom={"min_value": float("inf")}), "min_value"),
        ("(63)kind 是陣列", mk(prom={"kind": ["prometheus"]}), "kind"),
        ("(64)app 是數字", mk(ai={"app": 5}), "app"),
        ("(65)observe 的一項是字串", mk(raw=wl0(observe=["app-insights"])), "observe"),
        ("(66)query 是不成對的代理字元", mk(prom={"query": "\ud800"}), "query"),
        ("(67)service 是空值", mk(prom={"service": None}), "service"),
        # 欄位表每個上限各打「剛好多一」:只測遠超界的值,上限改寬也照綠
        ("(70)app 261 字", mk(ai={"app": "a" * 261}), "app"),
        ("(71)resource_group 261 字", mk(ai={"resource_group": "a" * 261}), "resource_group"),
        ("(72)subscription 261 字", mk(ai={"subscription": "a" * 261}), "subscription"),
        ("(73)role 201 字", mk(ai={"role": "a" * 201}), "role"),
        ("(74)min_requests=1000001", mk(ai={"min_requests": 1000001}), "min_requests"),
        ("(75)max_failure_ratio=1.01", mk(ai={"max_failure_ratio": 1.01}), "max_failure_ratio"),
        ("(76)exclude_paths 一個路徑 101 字", mk(ai={"exclude_paths": ["/" + "a" * 100]}), "exclude_paths"),
        ("(77)port=65536", mk(prom={"port": 65536}), "port"),
        ("(78)port=0", mk(prom={"port": 0}), "port"),
        ("(79)endpoint 301 字", mk(prom={"endpoint": ep_len(301)}, ep_mode=True), "endpoint"),
        ("(80)min_value 是 10 的 15 次方加 1", mk(prom={"min_value": 10 ** 15 + 1}), "min_value"),
        ("(81)min_value 是浮點 1.5e15", mk(prom={"min_value": 1.5e15}), "min_value"),
        ("(82)同一個目標合計 9 項", mk(raw=two_wl(5, 4)), "observe"),
        ("(83)endpoint 混進長 s(不分大小寫會當成 s)", mk(prom={"endpoint": "https://x.prometheuſ.monitor.azure.com"}, ep_mode=True), "endpoint"),
        ("(84)endpoint 混進無點 i", mk(prom={"endpoint": "https://x.prometheus.monıtor.azure.com"}, ep_mode=True), "endpoint"),
    ]
    # 同一個場地換清單重跑(每案重建場地會讓這支測試逼近單支時限)
    lab = _DvLab(bad[0][1])
    try:
        lab.world(_dv_dep())
        for label, c, word in bad:
            lab.set_checklist(c)
            lab.clear()
            try:
                rc, out = lab.run("start")
            except Exception as e:
                rc, out = "例外", repr(e)[:200]
            check(f"S1 {label} → 結束碼 2、輸出含「{word}」、收據沒新增、沒有呼叫 kubectl、沒有例外追蹤",
                  rc == 2 and word in out and "格式錯" in out and "Traceback" not in out and not lab.receipts() and not lab.calls(),
                  f"rc={rc} {out[:300]}")
    finally:
        lab.close()
    good = [
        ("㊱max_failure_ratio=0", mk(ai={"max_failure_ratio": 0})), ("㊲max_failure_ratio=1", mk(ai={"max_failure_ratio": 1})),
        ("㊳ingest_grace_seconds=0", mk(top={"ingest_grace_seconds": 0})), ("㊴ingest_grace_seconds=900", mk(top={"ingest_grace_seconds": 900})),
        ("㊵query 2000 字", mk(prom={"query": "a" * 2000})),
        ("㊶同一個目標合計剛好 8 項", mk(raw=two_wl(4))),
        ("㊷endpoint 大小寫混寫、結尾一個斜線", mk(prom={"endpoint": "https://X.Prometheus.Monitor.Azure.Com/"}, ep_mode=True)),
        ("㊸exclude_paths 空陣列", mk(ai={"exclude_paths": []})), ("㊹role 含空白、冒號、斜線", mk(ai={"role": "order api:v2/x"})),
        ("(68)exclude_paths 大小寫混寫的兩段路徑", mk(ai={"exclude_paths": ["/Health/Live"]})),
        ("(69)min_value 是負數", mk(prom={"min_value": -2.5})),
        ("(85)app、resource_group、subscription 剛好 260 字", mk(ai={"app": "a" * 260, "resource_group": "b" * 260, "subscription": "c" * 260})),
        ("(86)role 剛好 200 字", mk(ai={"role": "a" * 200})),
        ("(87)min_requests 剛好 1000000", mk(ai={"min_requests": 1000000})), ("(88)min_requests=1", mk(ai={"min_requests": 1})),
        ("(89)exclude_paths 剛好 10 項、一個路徑剛好 100 字", mk(ai={"exclude_paths": ["/" + "a" * 99] + [f"/p{i}" for i in range(9)]})),
        ("(90)port=65535", mk(prom={"port": 65535})), ("(91)port=1", mk(prom={"port": 1})),
        ("(92)endpoint 剛好 300 字", mk(prom={"endpoint": ep_len(300)}, ep_mode=True)),
        ("(93)min_value 剛好負 10 的 15 次方", mk(prom={"min_value": -10 ** 15})), ("(94)min_value 浮點 1e15", mk(prom={"min_value": 1e15})),
        ("(95)min_value 剛好 10 的 15 次方", mk(prom={"min_value": 10 ** 15})),
    ]
    lab = _dv_ready_lab(good[0][1])
    try:
        lab.world(_dv_dep(), _dv_dep("order-api"), _dv_rs("order-worker-new"))
        for label, c in good:
            lab.set_checklist(c)
            lab.clear()
            rc, out = lab.run("start")
            check(f"S1 {label} → 不因這個欄位報錯(start 記基準回 3)", rc == 3 and "格式錯" not in out, f"rc={rc} {out[:300]}")
    finally:
        lab.close()
    print("  ✓ t_deploy_observe_checklist_malformed")


def t_deploy_observe_two_phase():
    """[S2] 只有觀測項、沒有佇列的目標也分兩段:start 記基準回 3;時間未到的 finish 回 3、不呼叫 Azure 命令列。"""
    lab = _dv_ready_lab(_dv_obs_checklist([_DV_AI]))
    try:
        lab.clock(_DV_T0)
        rc, out = lab.run("start")
        check("S2 A start → 結束碼 3、含「基準已記」、基準檔存在、收據沒新增、沒有印「不用跑 finish」",
              rc == 3 and "基準已記" in out and len(lab.bases()) == 1 and not lab.receipts() and "不用跑 finish" not in out, f"rc={rc} {out}")
        lab.clock(_DV_T0 + 30)
        rc, out = lab.run("finish")
        check("S2 B 才過 30 秒跑 finish → 結束碼 3、含「還要等 30 秒」、沒有呼叫 az、收據沒新增",
              rc == 3 and "還要等 30 秒" in out and not lab.az_calls() and not lab.receipts(), f"rc={rc} {out} az={lab.az_calls()}")
        lab.clock(_DV_T0 + 59.9995)
        rc, out = lab.run("finish")
        check("S2 C 離觀察秒數不到千分之一秒跑 finish → 結束碼 3、無條件進位成還要等 1 秒(不印等 0 秒)",
              rc == 3 and "還要等 1 秒" in out and "還要等 0 秒" not in out and not lab.az_calls(), f"rc={rc} {out}")
        # 基準檔的時刻不是有限數字(手動改壞或寫壞):當成沒有基準,不炸、不當成已過觀察期往下驗
        import json as _j
        p = lab.bases()[0]
        b = _j.loads(p.read_text(encoding="utf-8"))
        for bad in (float("inf"), float("-inf"), float("nan")):
            p.write_text(_j.dumps(dict(b, ts=bad)), encoding="utf-8")
            lab.clock(_DV_T0 + 300)
            rc, out = lab.run("finish")
            check(f"S2 D 基準時刻是 {bad} → 結束碼 3、說沒有基準先跑 start、沒有例外追蹤、沒有呼叫 az",
                  rc == 3 and "沒有基準" in out and "Traceback" not in out and not lab.az_calls(), f"rc={rc} {out}")
        # 整份基準的形狀在讀進來那一刻一次驗:時刻是轉不成浮點數的大整數或布林、待處理清單、佇列數字、版本表任一欄形狀不對,
        # 都當成沒有基準——不讓後面某一步拿到壞值才炸(大整數讓有限檢查本身丟溢位、清單混數字讓排序丟型別錯)
        big = 10 ** 400
        for tag, over in (("時刻是 400 位正整數", {"ts": big}), ("時刻是 400 位負整數", {"ts": -big}), ("時刻是布林", {"ts": True}),
                          ("待處理清單是數字", {"pending": 5}), ("待處理清單混數字", {"pending": ["a", 1]}),
                          ("佇列表是清單", {"queues": [1]}), ("佇列項不是表", {"queues": {"v\u0000q": 5}}),
                          ("佇列計數是字串", {"queues": {"v\u0000q": {"publish": "1", "processed": 0}}}),
                          ("佇列計數是布林", {"queues": {"v\u0000q": {"publish": 0, "processed": True}}}),
                          ("版本表是清單", {"revisions": ["x"]})):
            p.write_text(_j.dumps(dict(b, **over)), encoding="utf-8")
            lab.clock(_DV_T0 + 300)
            rc, out = lab.run("finish")
            check(f"S2 D 基準{tag} → 結束碼 3、說沒有基準先跑 start、沒有例外追蹤、沒有呼叫 az",
                  rc == 3 and "沒有基準" in out and "Traceback" not in out and not lab.az_calls(), f"rc={rc} {out}")
    finally:
        lab.close()
    print("  ✓ t_deploy_observe_two_phase")


def t_deploy_observe_appinsights_pass():
    """[S3] 請求夠多、失敗比例沒超過 → 結束碼 0、通過收據含觀測項;查詢帶清單的資源與角色名、路徑整段相等排除、時間是世界協調時間。"""
    lab = _dv_ready_lab(_dv_obs_checklist([_DV_AI]))
    old_tz = os.environ.get("TZ")
    try:
        ok, why = _dv_obs_start(lab, _DV_T0 + 0.4)
        check("S3 start 記了基準", ok, why)
        lab.scn["az"] = [{"rows": [40, 2]}]
        lab.clock(_DV_T0 + 64.2)
        rc, out = lab.run("finish")
        rs, az = lab.receipts(), lab.az_calls()
        check("S3 az 回 [40, 2] → 結束碼 0、一張通過收據、檢查清單含「觀測:Application Insights」、不印「不用跑 finish」",
              rc == 0 and len(rs) == 1 and rs[0]["result"] == "pass" and "觀測:Application Insights" in rs[0]["checks"]
              and "不用跑 finish" not in out, f"rc={rc} {out} {rs}")
        a = az[0] if az else []
        q = _dv_arg(a, "--analytics-query") or ""
        check("S3 az 的參數帶清單的資源名與資源群組、只呼叫一次", len(az) == 1 and _dv_arg(a, "--apps") == "orders-ai"
              and _dv_arg(a, "--resource-group") == "orders-rg" and a[:3] == ["monitor", "app-insights", "query"], str(az))
        check("S3 查詢式:角色名、加權筆數、失敗旗標、路徑整段相等排除預設路徑,不用字串包含",
              all(x in q for x in ('cloud_RoleName == "order-api"', "sum(itemCount)", "tobool(success) == false", "parse_url(url).Path",
                                   '!in ("/health", "/healthz", "/ready", "/readyz", "/live", "/livez", "/metrics")'))
              and "contains" not in q, q)
        times = (_dv_arg(a, "--start-time"), _dv_arg(a, "--end-time"))
        want = ("2026-12-12T14:00:00+00:00", "2026-12-12T14:01:05+00:00")
        check("S3 起是基準往下取整秒、訖是現在往上取整秒,都帶 +00:00", times == want, str(times))
        os.environ["TZ"] = "Asia/Taipei"
        time.tzset()
        lab.clear()
        rc, out = lab.run("finish")
        a = (lab.az_calls() or [[]])[0]
        check("S3 本機時區改成 UTC+8 重跑:兩個時間參數不變", rc == 0 and (_dv_arg(a, "--start-time"), _dv_arg(a, "--end-time")) == want, f"rc={rc} {a}")
        for label, paths, need, banned in (("改成 [\"/Ping\"]:比對用小寫", ["/Ping"], ('!in ("/ping")',), ("/health",)),
                                           ("改成空陣列:沒有排除那四段", [], (), ("parse_url", "!in"))):
            lab.set_checklist(_dv_obs_checklist([dict(_DV_AI, exclude_paths=paths)]))
            lab.clear()
            rc, out = lab.run("finish")
            q = _dv_arg((lab.az_calls() or [[]])[0], "--analytics-query") or ""
            check(f"S3 exclude_paths {label}", rc == 0 and all(x in q for x in need) and not any(x in q for x in banned)
                  and "sum(itemCount)" in q, f"rc={rc} {q}")
        lab.set_checklist(_dv_obs_checklist([dict(_DV_AI, subscription="My Sub")]))
        lab.clear()
        rc, out = lab.run("finish")
        check("S3 清單寫了 subscription:帶進 az 的參數", _dv_arg((lab.az_calls() or [[]])[0], "--subscription") == "My Sub", str(lab.az_calls()))
    finally:
        if old_tz is None:
            os.environ.pop("TZ", None)
        else:
            os.environ["TZ"] = old_tz
        time.tzset()
        lab.close()
    print("  ✓ t_deploy_observe_appinsights_pass")


def t_deploy_observe_appinsights_fail():
    """[S4] 過了寬限:失敗比例超過上限、或請求太少 → 結束碼 1、沒過收據、印筆數與門檻;0 筆時依正式環境標記給不同提示。"""
    r = _dv_obs_case([_DV_AI], az={"rows": [40, 21]})
    check("S4 A [40, 21] → 結束碼 1、輸出寫「40 筆請求裡 21 筆失敗」、收據是沒過", r["rc"] == 1 and "40 筆請求裡 21 筆失敗" in r["out"]
          and len(r["rcpts"]) == 1 and r["rcpts"][0]["result"] == "fail", str(r))
    r = _dv_obs_case([_DV_AI], az={"rows": [40, 20]})
    check("S4 B [40, 20] 剛好一半不算超過 → 結束碼 0", r["rc"] == 0, str(r))
    r = _dv_obs_case([_DV_AI], az=[{"rows": [0, 0]}, {"rows": [5, 0]}], grace=120, after=185)
    check("S4 C 觀察期 0 筆、一天內有 5 筆、不是正式環境 → 結束碼 1,提示打一筆真實請求並等 120 秒",
          r["rc"] == 1 and all(x in r["out"] for x in ("觀察期間沒有請求", "打一筆真實請求", "120 秒", "改用佇列或 Prometheus"))
          and r["rcpts"] and r["rcpts"][0]["result"] == "fail", str(r))
    second = r["az"][1] if len(r["az"]) == 2 else []
    import datetime
    try:
        gap = (datetime.datetime.fromisoformat(_dv_arg(second, "--end-time")) - datetime.datetime.fromisoformat(_dv_arg(second, "--start-time"))).total_seconds()
    except (TypeError, ValueError):
        gap = None
    check("S4 C 第二次查的是過去 24 小時、不套排除路徑", gap == 86400 and "parse_url" not in (_dv_arg(second, "--analytics-query") or "parse_url")
          and 'cloud_RoleName == "order-api"' in (_dv_arg(second, "--analytics-query") or ""), f"gap={gap} {second}")
    r = _dv_obs_case([_DV_AI], az=[{"rows": [0, 0]}, {"rows": [5, 0]}], grace=0)
    check("S4 C 延遲寬限是 0 時等待秒數取 60", r["rc"] == 1 and "60 秒" in r["out"], str(r))
    r = _dv_obs_case([_DV_AI], az=[{"rows": [0, 0]}, {"rows": [5, 0]}], grace=120, after=185, production=None)
    check("S4 D 同 C 但沒寫 production(當正式環境)→ 結束碼 1,提示不要往正式環境打測試請求",
          r["rc"] == 1 and "不要往正式環境打測試請求" in r["out"] and "打一筆真實請求" not in r["out"], str(r))
    r = _dv_obs_case([dict(_DV_AI, min_requests=10)], az={"rows": [3, 0]})
    check("S4 E 門檻 10 筆、只有 3 筆 → 結束碼 1、輸出含 3 與 10", r["rc"] == 1 and "3 筆" in r["out"] and "10 筆" in r["out"], str(r))
    r = _dv_obs_case([dict(_DV_AI, min_requests=10)], az={"rows": [10, 0]})
    check("S4 門檻 10 筆、剛好 10 筆 → 結束碼 0", r["rc"] == 0, str(r))
    r = _dv_obs_case([dict(_DV_AI, max_failure_ratio=0)], az={"rows": [40, 1]})
    check("S4 上限設 0、有 1 筆失敗 → 結束碼 1", r["rc"] == 1, str(r))
    print("  ✓ t_deploy_observe_appinsights_fail")


def t_deploy_observe_appinsights_grace():
    """[S5] 還在寬限內(已過時間小於觀察秒數加延遲寬限)而筆數不足或失敗比例過高 → 結束碼 3、不寫收據、印還要等幾秒;剛好等於照過了寬限判。"""
    def case(after, az, **ai):
        return _dv_obs_case([dict(_DV_AI, **ai)], az=az, grace=180, after=after)
    r = case(65, {"rows": [0, 0]})
    check("S5 A 過 65 秒、0 筆 → 結束碼 3、還要等 175 秒、收據沒新增、沒有做 24 小時查詢",
          r["rc"] == 3 and "還要等 175 秒" in r["out"] and not r["rcpts"] and len(r["az"]) == 1, str(r))
    r = case(241, [{"rows": [0, 0]}, {"rows": [5, 0]}])
    check("S5 B 過 241 秒、0 筆、一天內有請求 → 結束碼 1", r["rc"] == 1 and len(r["az"]) == 2, str(r))
    r = case(65, {"rows": [3, 0]}, min_requests=10)
    check("S5 C 門檻 10 筆只有 3 筆、還在寬限內 → 結束碼 3", r["rc"] == 3 and not r["rcpts"], str(r))
    r = case(65, {"rows": [1, 1]})
    check("S5 D 失敗比例過高、還在寬限內 → 結束碼 3、收據沒新增", r["rc"] == 3 and not r["rcpts"], str(r))
    r = case(240, {"rows": [1, 1]})
    check("S5 E 已過時間剛好等於期限 → 照過了寬限判,結束碼 1", r["rc"] == 1, str(r))
    r = case(239, {"rows": [1, 1]})
    check("S5 F 差 1 秒到期限 → 結束碼 3、還要等 1 秒", r["rc"] == 3 and "還要等 1 秒" in r["out"], str(r))
    r = case(65, {"rows": [40, 2]})
    check("S5 寬限內但資料已經夠、比例正常 → 直接通過", r["rc"] == 0, str(r))
    r = case(239.9996, {"rows": [1, 1]})
    check("S5 G 離期限不到千分之一秒 → 結束碼 3、無條件進位成還要等 1 秒(不印等 0 秒)",
          r["rc"] == 3 and "還要等 1 秒" in r["out"] and "還要等 0 秒" not in r["out"], str(r))
    r = _dv_obs_case([_DV_AI], az={"rows": [0, 0]}, grace=None, after=65)
    check("S5 H 清單沒寫 ingest_grace_seconds → 寬限取預設 180 秒:過 65 秒 0 筆是結束碼 3、還要等 175 秒",
          r["rc"] == 3 and "還要等 175 秒" in r["out"] and len(r["az"]) == 1, str(r))
    print("  ✓ t_deploy_observe_appinsights_grace")


def t_deploy_observe_appinsights_unverifiable():
    """[S6] 沒有 az、沒登入、找不到資源、少裝擴充套件、沒權限、逾時、輸出形狀不對、一天內完全沒請求 → 結束碼 2、不寫收據、印原因與下一步。"""
    def no_az(lab):
        (lab.bin / "az").unlink()
        os.environ["PATH"] = str(lab.bin)
    cases = [
        ("②沒登入", {"rc": 1, "err": "Please run 'az login' to setup account."}, ("az login",), ()),
        ("③找不到資源", {"rc": 3, "err": "(ResourceNotFound) The Resource 'microsoft.insights/components/x' was not found."},
         ("找不到 Application Insights 資源",), ()),
        ("④少裝擴充套件(句一)", {"rc": 2, "err": "The command requires the extension application-insights."},
         ("az extension add --name application-insights",), ()),
        ("⑤少裝擴充套件(句二)", {"rc": 2, "err": "'app-insights' is misspelled or not recognized by the system."},
         ("az extension add --name application-insights",), ()),
        ("⑥沒有讀取權限(路徑裡有 extension-rg)", {"rc": 1, "err": "(AuthorizationFailed) The client does not have authorization over scope "
                                          "'/subscriptions/s/resourceGroups/extension-rg/providers/microsoft.insights/components/x'."},
         ("沒有讀取權限",), ("az extension add",)),
        ("⑮權限不足的另一種錯誤碼", {"rc": 1, "err": "InsufficientAccessError: The provided credentials have insufficient access"},
         ("沒有讀取權限",), ()),
        ("⑧輸出不是 JSON", {"out": "not json"}, ("輸出不是預期的形狀",), ()),
        ("⑨筆數是負的", {"rows": [-1, 0]}, ("輸出不是預期的形狀",), ()),
        ("⑩失敗比總數多", {"rows": [3, 5]}, ("輸出不是預期的形狀",), ()),
        ("兩個數都是負的", {"rows": [-1, -2]}, ("輸出不是預期的形狀",), ()),
        ("⑪筆數是布林", {"rows": [True, 0]}, ("輸出不是預期的形狀",), ()),
        ("⑭沒有資料表", {"out": '{"tables": []}'}, ("輸出不是預期的形狀",), ()),
        ("⑫一天內也沒有任何請求", [{"rows": [0, 0]}, {"rows": [0, 0]}], ("一天內沒有任何請求紀錄", "背景工作"), ()),
        ("⑬查詢式被拒", {"rc": 1, "err": "BadArgumentError: x"}, ("BadArgumentError",), ()),
        # 失敗分類的每個比對字各自成案(只測一個字時,刪掉同一條規則的另一個字照綠)
        ("⑯沒登入的另一種寫法(AADSTS 錯誤碼)", {"rc": 1, "err": "AADSTS70043: The refresh token has expired due to inactivity."},
         ("az login",), ("Azure 命令列失敗",)),
        ("⑰找不到資源群組", {"rc": 3, "err": "(ResourceGroupNotFound) Resource group 'orders-rg' could not be found."},
         ("找不到 Application Insights 資源",), ("Azure 命令列失敗",)),
        ("⑱被拒絕存取(Forbidden)", {"rc": 1, "err": "(Forbidden) The caller is not allowed to read this resource."},
         ("沒有讀取權限",), ("Azure 命令列失敗",)),
    ]
    for label, az, need, banned in cases:
        r = _dv_obs_case([_DV_AI], az=az)
        check(f"S6 {label} → 結束碼 2、收據沒新增、輸出含 {'、'.join(need)}",
              r["rc"] == 2 and not r["rcpts"] and all(x in r["out"] for x in need) and not any(x in r["out"] for x in banned), str(r))
    old_path = os.environ.get("PATH")
    try:
        r = _dv_obs_case([_DV_AI], setup=no_az)
    finally:
        os.environ["PATH"] = old_path
    check("S6 ①PATH 裡沒有 az → 結束碼 2、說沒有 Azure 命令列工具", r["rc"] == 2 and not r["rcpts"] and "沒有 Azure 命令列工具" in r["out"], str(r))

    def squeeze(lab):
        m, orig = lab.m, lab.m._DvRun.az

        def az(self, args):
            got = orig(self, args)
            self.deadline = time.monotonic() + 1
            return got
        m._DvRun.az = az
        return lambda: setattr(m._DvRun, "az", orig)
    r = _dv_obs_case([_DV_AI], az=[{"rows": [0, 0]}, {"rows": [5, 0]}], setup=squeeze)
    check("S6 ⑯做 24 小時查詢之前總時限只剩 1 秒 → 結束碼 2、說時間不夠、az 只被呼叫一次",
          r["rc"] == 2 and not r["rcpts"] and "時間不夠" in r["out"] and len(r["az"]) == 1, str(r))
    pidfile = Path(tempfile.mkdtemp(prefix="gctl-dvpid-")) / "pids"

    def short(lab):
        m, old = lab.m, lab.m._DV_CALL_TIMEOUT
        m._DV_CALL_TIMEOUT = 2.0
        return lambda: setattr(m, "_DV_CALL_TIMEOUT", old)
    try:
        t0 = time.time()
        r = _dv_obs_case([_DV_AI], az={"child": str(pidfile), "sleep": 60}, setup=short)
        took = time.time() - t0
        time.sleep(0.5)
        pids = [int(x) for x in pidfile.read_text().split()] if pidfile.exists() else []
        alive = []
        for pid in pids:
            try:
                os.kill(pid, 0)
                alive.append(pid)
            except OSError:
                pass
        check("S6 ⑦az 連同它開的子程序都睡超過單次逾時 → 結束碼 2、說逾時、兩個程序都收掉",
              # wall-ok 逾時 正常4 壞了60:az 與它的子程序睡 60 秒
              r["rc"] == 2 and not r["rcpts"] and "逾時" in r["out"] and len(pids) == 2 and not alive and took < 30,
              f"took={took:.1f} pids={pids} alive={alive} {r}")
        for pid in alive:
            os.kill(pid, 9)
    finally:
        shutil.rmtree(pidfile.parent, ignore_errors=True)
    print("  ✓ t_deploy_observe_appinsights_unverifiable")


def _dv_http_tap(lab, log):
    """把共用讀取函式包一層:記下 (網址, 標頭, 走不走代理),代管 Prometheus 的網址改連場地的假伺服器。回還原用的函式。"""
    m, orig = lab.m, lab.m._dv_http_get

    def tap(url, headers, total, max_bytes, use_proxy):
        log.append((url, dict(headers or {}), use_proxy))
        host = "https://x.prometheus.monitor.azure.com"
        if url.startswith(host):
            return orig(f"http://127.0.0.1:{lab.port}" + url[len(host):], headers, total, max_bytes, False)
        return orig(url, headers, total, max_bytes, use_proxy)
    m._dv_http_get = tap
    return lambda: setattr(m, "_dv_http_get", orig)


def t_deploy_observe_prometheus_pass():
    """[S7] 查詢回單一數字且不小於門檻 → 通過;$window 換成送出前一刻的已過秒數並做網址編碼;叢集內接埠不帶權杖、代管帶去掉換行的權杖。"""
    import urllib.parse
    q = 'sum by (job) (increase(x_total{a="訂單"}[$window]))'
    log = []
    r = _dv_obs_case([dict(_DV_PROM, query=q)], prom=_dv_scalar("12"), finish_clock=(_DV_T0 + 70, _DV_T0 + 75.9),
                     setup=lambda lab: _dv_http_tap(lab, log))
    check("S7 A scalar 12 → 結束碼 0、收據的檢查清單含「觀測:Prometheus」",
          r["rc"] == 0 and len(r["rcpts"]) == 1 and "觀測:Prometheus" in r["rcpts"][0]["checks"], str(r))
    path, hdrs = r["prom"][0] if r["prom"] else ("", {})
    sent = urllib.parse.parse_qs(urllib.parse.urlsplit(path).query).get("query", [""])[0]
    check("S7 A 送出的查詢式:$window 換成 75s(送出前一刻取)、解碼後跟清單一樣", sent == q.replace("$window", "75s"), f"{path} → {sent}")
    check("S7 A 網址做了編碼(沒有原樣的空白與中文)", " " not in path and "訂單" not in path and path.startswith("/api/v1/query?query="), path)
    pf = [c for c in r["calls"] if "port-forward" in c]
    check("S7 A 對清單的 service、port、namespace 做接埠;請求不帶權杖、不走代理、沒有呼叫 az",
          len(pf) == 1 and "service/prometheus-server" in pf[0] and ":9090" in pf[0] and pf[0][pf[0].index("-n") + 1] == "monitoring"
          and "authorization" not in hdrs and log and log[0][2] is False and not r["az"], f"{pf} {hdrs} {log} {r['az']}")
    r = _dv_obs_case([_DV_PROM], prom=_dv_vector("1"))
    check("S7 B 一筆 vector 值 1(等於預設門檻)→ 結束碼 0", r["rc"] == 0 and "觀測:Prometheus" in r["rcpts"][0]["checks"], str(r))
    token = "Ab0._~+/=-" * 4
    log = []

    def managed(lab):
        lab.scn["az_token"] = {"out": token + "\n"}
        return _dv_http_tap(lab, log)
    r = _dv_obs_case([_DV_PROM_EP], prom=_dv_scalar("5"), setup=managed)
    url, sent_h, proxied = log[0] if log else ("", {}, None)
    path, hdrs = r["prom"][0] if r["prom"] else ("", {})
    check("S7 C 代管 → 結束碼 0、檢查清單含「觀測:Prometheus」", r["rc"] == 0 and "觀測:Prometheus" in r["rcpts"][0]["checks"], str(r))
    check("S7 C 網址是 endpoint 去掉結尾斜線加 /api/v1/query(沒有連續兩個斜線)、照環境變數走代理",
          url.startswith("https://x.prometheus.monitor.azure.com/api/v1/query?query=") and proxied is True and path.startswith("/api/v1/query?"), url)
    check("S7 C 標頭是 Bearer 加去掉換行的權杖;整段輸出不含權杖",
          sent_h.get("Authorization") == "Bearer " + token and hdrs.get("authorization") == "Bearer " + token and token not in r["out"],
          f"{sent_h} {hdrs}")
    tok_calls = [a for a in r["az"] if a[:2] == ["account", "get-access-token"]]
    check("S7 C 拿權杖的指令帶代管 Prometheus 的資源網址", len(tok_calls) == 1
          and _dv_arg(tok_calls[0], "--resource") == "https://prometheus.monitor.azure.com", str(r["az"]))
    check("S7 C 沒有做接埠(代管不經叢集)", not any("port-forward" in c for c in r["calls"]), str(r["calls"]))
    log = []
    r = _dv_obs_case([_DV_PROM_EP, dict(_DV_PROM_EP, query="sum(up)")], prom=_dv_scalar("5"), setup=managed)
    check("S7 D 同一個目標兩個代管項:權杖只拿一次、兩個查詢都送了", r["rc"] == 0 and len(r["prom"]) == 2
          and len([a for a in r["az"] if a[:2] == ["account", "get-access-token"]]) == 1, str(r))

    def no_login(lab):
        lab.scn["az_token"] = {"rc": 1, "err": "Please run 'az login' to setup account."}
        return _dv_http_tap(lab, [])
    r = _dv_obs_case([_DV_PROM_EP, dict(_DV_PROM_EP, query="sum(up)")], prom=_dv_scalar("5"), setup=no_login)
    check("S7 D 拿權杖失敗也只試一次:兩個代管項都說 az login、結束碼 2、沒有送查詢",
          r["rc"] == 2 and r["out"].count("az login") >= 2 and not r["prom"]
          and len([a for a in r["az"] if a[:2] == ["account", "get-access-token"]]) == 1, str(r))
    for n in (20, 8192):
        def edge(lab, tk="a" * n):
            lab.scn["az_token"] = {"out": tk + "\n"}
            return _dv_http_tap(lab, [])
        r = _dv_obs_case([_DV_PROM_EP], prom=_dv_scalar("5"), setup=edge)
        check(f"S7 權杖剛好 {n} 字(形狀規則的上下限)→ 收下、結束碼 0", r["rc"] == 0 and len(r["prom"]) == 1, str(r)[:400])
    r = _dv_obs_case([dict(_DV_PROM, min_value=-2.5)], prom=_dv_scalar("-2.5"))
    check("S7 門檻是負數、結果剛好等於門檻 → 通過", r["rc"] == 0, str(r))
    r = _dv_obs_case([{k: v for k, v in _DV_PROM.items() if k != "namespace"}], prom=_dv_scalar("1e3"))
    pf = [c for c in r["calls"] if "port-forward" in c]
    check("S7 沒寫 namespace:接埠用驗收目標的 namespace;指數寫法的數字讀得懂",
          r["rc"] == 0 and len(pf) == 1 and pf[0][pf[0].index("-n") + 1] == "dev", f"{r['rc']} {pf} {r['out']}")
    print("  ✓ t_deploy_observe_prometheus_pass")


def t_deploy_observe_prometheus_fail_or_unverifiable():
    """[S8] 過了寬限結果小於門檻 → 結束碼 1;連不上、非 200、形狀不對、多筆、接埠起不來、權杖有問題、過寬限仍沒資料 → 結束碼 2;寬限內沒資料或太小 → 結束碼 3。"""
    import socket

    def refused(lab):
        sk = socket.socket()
        sk.bind(("127.0.0.1", 0))
        lab.scn["pf_port"] = sk.getsockname()[1]
        sk.close()

    def no_forward(lab):
        m, old = lab.m, lab.m._DV_PF_WAIT
        lab.scn["pf_port"] = None
        m._DV_PF_WAIT = 0.8
        return lambda: setattr(m, "_DV_PF_WAIT", old)

    def token(ent):
        def f(lab):
            lab.scn["az_token"] = ent
            return _dv_http_tap(lab, [])
        return f
    bad = {"status": "success", "data": {"resultType": "vector", "result": [{"metric": {}, "histogram": [1, {}]}]}}
    num = {"status": "success", "data": {"resultType": "scalar", "result": [1.0, 12]}}
    cases = [
        ("①結果 0、門檻預設 1", 1, _dv_scalar("0"), {}, ("0", "1", "小於門檻"), ()),
        ("②結果 9.5、門檻 10", 1, _dv_scalar("9.5"), {"item": dict(_DV_PROM, min_value=10)}, ("9.5", "10"), ()),
        ("③回空 vector", 2, _dv_vector(), {}, ("沒有回任何資料", "抓取間隔"), ()),
        ("④連線被拒", 2, _dv_scalar("5"), {"setup": refused}, ("驗不了",), ()),
        ("⑤HTTP 500", 2, 500, {}, ("500",), ()),
        ("⑥status 是 error", 2, {"status": "error"}, {}, ("回應不是預期的形狀",), ()),
        ("⑦回兩筆 vector", 2, _dv_vector("1", "2"), {}, ("用 sum() 包起來",), ()),
        ("⑧回 NaN", 2, _dv_scalar("NaN"), {}, ("沒有回任何資料",), ()),
        ("⑨回 +Inf", 2, _dv_scalar("+Inf"), {}, ("回應不是預期的形狀",), ()),
        ("⑩接埠起不來", 2, _dv_scalar("5"), {"setup": no_forward}, ("起不來",), ()),
        ("⑪拿不到權杖(沒登入)", 2, _dv_scalar("5"), {"item": _DV_PROM_EP, "setup": token({"rc": 1, "err": "Please run 'az login' to setup account."})},
         ("az login",), ()),
        ("⑫回的不是 JSON", 2, b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\nhello", {}, ("驗不了",), ()),
        ("⑬resultType 是 matrix", 2, {"status": "success", "data": {"resultType": "matrix", "result": []}}, {}, ("回應不是預期的形狀",), ()),
        ("⑭vector 元素沒有 value", 2, bad, {}, ("回應不是預期的形狀",), ()),
        ("⑮數值不是字串", 2, num, {}, ("回應不是預期的形狀",), ()),
        ("⑯頂層是陣列", 2, [1, 2], {}, ("回應不是預期的形狀",), ()),
        ("⑰權杖形狀不對", 2, _dv_scalar("5"), {"item": _DV_PROM_EP, "setup": token({"out": "a b\n"})}, ("權杖不是預期的形狀",), ("a b",)),
        ("⑱HTTP 422", 2, 422, {}, ("422",), ()),
        ("權杖 19 字(少一字)", 2, _dv_scalar("5"), {"item": _DV_PROM_EP, "setup": token({"out": "a" * 19 + "\n"})}, ("權杖不是預期的形狀",), ()),
        ("權杖 8193 字(多一字)", 2, _dv_scalar("5"), {"item": _DV_PROM_EP, "setup": token({"out": "a" * 8193 + "\n"})}, ("權杖不是預期的形狀",), ()),
        ("㉑數字帶底線", 2, _dv_scalar("1_0"), {}, ("回應不是預期的形狀",), ()),
        ("㉒全形數字", 2, _dv_scalar("１２"), {}, ("回應不是預期的形狀",), ()),
        ("數字大到變成無限大", 2, _dv_scalar("1e999"), {}, ("回應不是預期的形狀",), ()),
        ("⑲寬限內回空 vector", 3, _dv_vector(), {"grace": 180}, ("還要等 175 秒",), ()),
        ("⑳寬限內結果 0", 3, _dv_scalar("0"), {"grace": 180}, ("還要等 175 秒",), ()),
        ("㉓寬限內回 NaN", 3, _dv_scalar("NaN"), {"grace": 180}, ("還要等 175 秒",), ()),
    ]
    for label, want, prom, kw, need, banned in cases:
        kw = dict(kw)
        item = kw.pop("item", _DV_PROM)
        r = _dv_obs_case([item], prom=prom, **kw)
        rcpt_ok = (len(r["rcpts"]) == 1 and r["rcpts"][0]["result"] == "fail") if want == 1 else not r["rcpts"]
        check(f"S8 {label} → 結束碼 {want}、{'收據是沒過' if want == 1 else '收據沒新增'}、輸出含 {'、'.join(need)}",
              r["rc"] == want and rcpt_ok and all(x in r["out"] for x in need) and not any(x in r["out"] for x in banned), str(r))
    r = _dv_obs_case([_DV_PROM], prom=_dv_scalar("0"), grace=180, after=240)
    check("S8 已過時間剛好等於期限、結果太小 → 照過了寬限判,結束碼 1", r["rc"] == 1, str(r))
    print("  ✓ t_deploy_observe_prometheus_fail_or_unverifiable")


def t_deploy_observe_combined():
    """[S9] 佇列、Application Insights、Prometheus 同時宣告:每一項都判、取最嚴重的;一項驗不了其他項照做;時間不夠的記驗不了。"""
    items = [_DV_AI, _DV_PROM]
    login = {"rc": 1, "err": "Please run 'az login' to setup account."}
    r = _dv_obs_case(items, az={"rows": [40, 0]}, prom=_dv_scalar("3"), queues=True)
    want = {"部署完成", "佇列有人接", "觀察期間有被處理", "觀測:Application Insights", "觀測:Prometheus"}
    check("S9 A 三種都過 → 結束碼 0、收據的檢查清單含佇列兩項與兩個觀測項", r["rc"] == 0 and len(r["rcpts"]) == 1
          and want <= set(r["rcpts"][0]["checks"]), str(r))
    r = _dv_obs_case(items, az={"rows": [40, 30]}, prom=_dv_scalar("3"), queues=True)
    check("S9 B Application Insights 沒過、其他過 → 結束碼 1", r["rc"] == 1 and r["rcpts"][0]["result"] == "fail" and len(r["prom"]) == 1, str(r))
    r = _dv_obs_case(items, az=login, prom=_dv_scalar("0"), queues=True)
    check("S9 C 一項驗不了、一項沒過 → 結束碼 1,兩項的說明都印", r["rc"] == 1 and "az login" in r["out"] and "小於門檻" in r["out"], str(r))
    r = _dv_obs_case(items, az=login, prom=_dv_scalar("3"), queues=True)
    check("S9 D 一項驗不了、其他過 → 結束碼 2、收據沒新增、Prometheus 照樣查了", r["rc"] == 2 and not r["rcpts"] and len(r["prom"]) == 1, str(r))

    def short(lab):
        m, old = lab.m, lab.m._DV_CALL_TIMEOUT
        m._DV_CALL_TIMEOUT = 2.0
        return lambda: setattr(m, "_DV_CALL_TIMEOUT", old)
    r = _dv_obs_case(items, az={"sleep": 40}, prom=_dv_scalar("3"), queues=True, setup=short)
    check("S9 E az 逾時 → 結束碼 2、說逾時、不中止整段(Prometheus 照樣查了)", r["rc"] == 2 and "逾時" in r["out"] and "已中止" not in r["out"]
          and len(r["prom"]) == 1, str(r))

    def boom(lab):
        m, orig = lab.m, lab.m._dv_ai_rows

        def bad(_out):
            raise RuntimeError("壞了")
        m._dv_ai_rows = bad
        return lambda: setattr(m, "_dv_ai_rows", orig)
    r = _dv_obs_case(items, az={"rows": [40, 0]}, prom=_dv_scalar("3"), queues=True, setup=boom)
    check("S9 F 判讀時丟出沒預料到的例外 → 結束碼 2、說內部錯誤與例外類別、Prometheus 照樣查了",
          r["rc"] == 2 and "內部錯誤" in r["out"] and "RuntimeError" in r["out"] and len(r["prom"]) == 1 and not r["rcpts"], str(r))

    def squeeze(lab):
        m, orig = lab.m, lab.m._dv_queue_numbers

        def numbers(run, q):
            got = orig(run, q)
            run.deadline = time.monotonic() + 1
            return got
        m._dv_queue_numbers = numbers
        return lambda: setattr(m, "_dv_queue_numbers", orig)
    r = _dv_obs_case(items, az={"rows": [40, 0]}, prom=_dv_scalar("3"), queues=True, setup=squeeze)
    check("S9 G 做第一個觀測項之前總時限只剩 1 秒 → 結束碼 2、兩項都說時間不夠、沒有呼叫 az、沒有送 Prometheus 查詢",
          r["rc"] == 2 and r["out"].count("時間不夠") == 2 and not r["az"] and not r["prom"] and not r["rcpts"], str(r))

    # 時間預算:單次上限與總時限剩下的取小。剩下的介於餘額下限與單次上限之間時,給的時限要是剩下的、不是單次上限
    seen = []

    def budget_http(lab):
        m, fwd, get = lab.m, lab.m._DvRun.forward, lab.m._dv_http_get

        def forward(self, *a):
            port = fwd(self, *a)
            self.deadline = time.monotonic() + 7
            return port

        def tap(url, headers, total, max_bytes, use_proxy):
            seen.append(total)
            return get(url, headers, total, max_bytes, use_proxy)
        m._DvRun.forward, m._dv_http_get = forward, tap
        return lambda: (setattr(m._DvRun, "forward", fwd), setattr(m, "_dv_http_get", get))
    r = _dv_obs_case([_DV_PROM], prom=_dv_scalar("3"), setup=budget_http)
    check("S9 H 送 Prometheus 查詢時總時限只剩約 7 秒 → 讀取時限給剩下的(5 到 7 秒),不是單次上限 10 秒",
          r["rc"] == 0 and len(seen) == 1 and 5 <= seen[0] <= 7.01, f"seen={seen} {r}")

    def budget_az(lab):
        m, orig, old = lab.m, lab.m._DvRun.az, lab.m._DV_CALL_TIMEOUT

        def az(self, args):
            self.deadline = time.monotonic() + 7
            return orig(self, args)
        m._DvRun.az = az
        m._DV_CALL_TIMEOUT = 60.0
        return lambda: (setattr(m._DvRun, "az", orig), setattr(m, "_DV_CALL_TIMEOUT", old))
    t0 = time.time()
    r = _dv_obs_case([_DV_AI], az={"sleep": 90}, setup=budget_az)
    took = time.time() - t0
    check("S9 I az 卡住、呼叫前總時限只剩約 7 秒 → 照剩下的時間逾時(整個案例不到 30 秒),不是等滿單次上限 60 秒",
          # wall-ok 逾時 正常9 壞了60:沒照剩下的時間會等滿單次上限 60 秒
          r["rc"] == 2 and "逾時" in r["out"] and took < 30, f"took={took:.1f} {r}")

    def squeeze_pf(lab):
        m, fwd = lab.m, lab.m._DvRun.forward

        def forward(self, *a):
            port = fwd(self, *a)
            self.deadline = time.monotonic() + 1
            return port
        m._DvRun.forward = forward
        return lambda: setattr(m._DvRun, "forward", fwd)
    r = _dv_obs_case([_DV_PROM, dict(_DV_PROM, service="prom-two")], prom=_dv_scalar("3"), setup=squeeze_pf)
    # 每一項開始前先看剩下的時間(分派那段),所以第二項走不到接埠那一步;拿掉那道檢查,第二項會印接埠中止的字
    check("S9 J 第一項接埠之後總時限只剩 1 秒 → 兩項都說時間不夠、第二項沒開接埠、不印接埠中止的字",
          r["rc"] == 2 and r["out"].count("時間不夠") == 2 and "port-forward" not in r["out"]
          and len([c for c in r["calls"] if "port-forward" in c]) == 1 and not r["prom"], str(r))
    print("  ✓ t_deploy_observe_combined")


def t_deploy_observe_http_total_deadline():
    """[S10] 共用讀取函式:整段時間上限(含標頭慢慢送)、本文上限、不跟轉址、例外不當成逾時、走不走代理照指定。"""
    import http.server, threading, io, contextlib
    lab = _DvLab()
    seen = []

    class P(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            seen.append(self.path)
            self.send_response(200); self.send_header("Content-Length", "2"); self.end_headers()
            self.wfile.write(b"ok")
    proxy = http.server.ThreadingHTTPServer(("127.0.0.1", 0), P)
    threading.Thread(target=proxy.serve_forever, daemon=True).start()
    get = lab.m._dv_http_get

    def url(name):
        return f"http://127.0.0.1:{lab.port}/t/{name}"
    try:
        def slow_head(h):
            try:
                for b in b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok":
                    h.wfile.write(bytes([b])); h.wfile.flush(); time.sleep(1)
            except OSError:
                pass

        def slow_body(h):
            h.send_response(200); h.send_header("Content-Length", "100"); h.end_headers()
            try:
                for _ in range(100):
                    h.wfile.write(b"x"); h.wfile.flush(); time.sleep(1)
            except OSError:
                pass

        def late(h):
            time.sleep(1.5)
            h.send_response(200); h.send_header("Content-Length", "2"); h.end_headers()
            try:
                h.wfile.write(b"ok")
            except OSError:
                pass

        def later(h):
            time.sleep(45)

        def redirect(h):
            h.send_response(302); h.send_header("Location", f"http://127.0.0.1:{lab.port}/t/steal"); h.end_headers()
        lab.queues.update({"head": slow_head, "body": slow_body, "late": late, "later": later, "redir": redirect, "missing": 404, "empty": 204,
                           "big": b"HTTP/1.1 200 OK\r\nContent-Length: 2000\r\n\r\n" + b"x" * 2000})
        lab.stats("fine", publish=1, ack=1)
        lab.stats("steal", publish=1, ack=1)
        for label, name in (("A 標頭每 1 秒送一個位元組", "head"), ("B 本文每 1 秒送一個位元組", "body")):
            t0 = time.time()
            got = get(url(name), {}, 2, 4096, False)
            took = time.time() - t0
            # wall-ok 逾時 正常2 壞了40:每 1 秒一個位元組,送完標頭要 40 秒以上
            check(f"S10 {label}、整段上限 2 秒 → 15 秒內回來、分類失敗、說逾時", took < 15 and got[0] == "fail" and "逾時" in got[2], f"took={took:.1f} {got}")
        got = get(url("big"), {}, 5, 1000, False)
        check("S10 C 本文 2000 位元組、上限 1000 → 分類失敗、說過大", got[0] == "fail" and "過大" in got[2], str(got))
        got = get(url("big"), {}, 5, 2000, False)
        check("S10 C 本文剛好等於上限 → 成功、本文完整", got[0] == "ok" and got[1] == 200 and len(got[2]) == 2000, str(got)[:120])
        lab.hits.clear()
        got = get(url("redir"), {}, 5, 4096, False)
        check("S10 D 對方回轉址 → 分類是非 200、狀態 302、沒有連過去", got[:2] == ("status", 302) and not any(h.endswith("/steal") for h in lab.hits),
              f"{got} {lab.hits}")
        os.environ["HTTP_PROXY"] = os.environ["http_proxy"] = f"http://127.0.0.1:{proxy.server_address[1]}"
        got = get(url("fine"), {}, 5, 4096, False)
        check("S10 E 環境變數設了代理、指定不走代理 → 直連成功、代理沒被連", got[0] == "ok" and b"fine" in got[2] and not seen, f"{got} {seen}")
        got = get("http://example.invalid/x", {"X-T": "1"}, 5, 4096, True)
        check("S10 F 指定照環境變數 → 請求經代理送出", got[0] == "ok" and seen == ["http://example.invalid/x"], f"{got} {seen}")
        os.environ.pop("HTTP_PROXY", None); os.environ.pop("http_proxy", None)
        t0 = time.time()
        got = get(url("later"), {}, 1, 4096, False)
        took = time.time() - t0
        # wall-ok 逾時 正常1 壞了45:對方 45 秒都不回
        check("S10 G 呼叫時傳整段上限 1 秒、對方 45 秒都不回 → 15 秒內回來、分類失敗、說逾時", took < 15 and got[0] == "fail" and "逾時" in got[2],
              f"took={took:.1f} {got}")
        err = io.StringIO()
        t0 = time.time()
        with contextlib.redirect_stderr(err):
            got = get(f"http://127.0.0.1:{lab.port}/t/a b", {}, 60, 4096, False)
            time.sleep(0.2)
        took = time.time() - t0
        check("S10 H 網址含空白(函式庫丟例外)→ 立刻回來、分類失敗、說例外類別名、不說逾時、錯誤輸出沒有例外追蹤",
              # wall-ok 逾時 正常0 壞了60:例外沒交回來會乾等滿整段上限 60 秒
              took < 20 and got[0] == "fail" and "InvalidURL" in got[2] and "逾時" not in got[2] and "Traceback" not in err.getvalue(),
              f"took={took:.1f} {got} {err.getvalue()[:200]}")
        # 底層連線自己的逾時跟整段上限同時到點時,誰先到都要說逾時(兩個計時器搶先後,不能一下說逾時、一下說例外名)
        import urllib.request, urllib.error, socket
        open0 = urllib.request.OpenerDirector.open
        for label, exc, want_timeout in (("函式庫丟 TimeoutError", TimeoutError("timed out"), True),
                                         ("函式庫丟 socket.timeout", socket.timeout("timed out"), True),
                                         ("函式庫把逾時包成 URLError", urllib.error.URLError(TimeoutError("timed out")), True),
                                         ("連線被拒(不是逾時)", ConnectionRefusedError(61, "refused"), False)):
            def boom(self, *a, _e=exc, **k):
                raise _e
            urllib.request.OpenerDirector.open = boom
            try:
                got = get(url("fine"), {}, 5, 4096, False)
            finally:
                urllib.request.OpenerDirector.open = open0
            ok = got[0] == "fail" and (got[2].startswith("逾時") if want_timeout else (got[2].startswith("ConnectionRefusedError") and "逾時" not in got[2]))
            check(f"S10 K {label} → 分類失敗、{'說明以逾時開頭' if want_timeout else '說例外類別名、不說逾時'}", ok, str(got))
        # 對方慢、但在整段上限內回完:要等到它、收下(只有「比上限慢要逾時」的案例時,把等待改短照綠)
        t0 = time.time()
        got = get(url("late"), {}, 60, 4096, False)
        took = time.time() - t0
        check("S10 L 對方 1.5 秒後才回、整段上限 60 秒 → 等到它、分類成功、狀態 200、本文完整",
              # wall-ok 逾時 正常2 壞了60:回了還繼續等的話會等滿整段上限 60 秒
              got == ("ok", 200, b"ok") and 1.4 <= took < 20, f"took={took:.1f} {got}")
        # 讀取裡丟出不是一般例外的例外(結束程序那一類):立刻回失敗加「類別名:訊息」,不乾等到上限才說逾時
        def bye(self, *a, **k):
            raise SystemExit("bye-7")
        urllib.request.OpenerDirector.open = bye
        t0 = time.time()
        try:
            got = get(url("fine"), {}, 60, 4096, False)
        finally:
            urllib.request.OpenerDirector.open = open0
        took = time.time() - t0
        check("S10 M 讀取裡丟出結束程序類的例外 → 20 秒內回來、分類失敗、說例外類別名、不說逾時",
              # wall-ok 逾時 正常0 壞了60:例外沒交回來會乾等滿整段上限 60 秒
              took < 20 and got[0] == "fail" and got[2] == "SystemExit:bye-7", f"took={took:.1f} {got}")
        # 處理一般例外那段自己又丟例外(例外轉成文字時出錯):外層照樣接住交回,不讓佇列空著乾等到上限
        class _Bad(Exception):
            def __str__(self):
                raise RuntimeError("轉文字失敗")

        def bad(self, *a, **k):
            raise _Bad()
        urllib.request.OpenerDirector.open = bad
        t0 = time.time()
        try:
            got = get(url("fine"), {}, 60, 4096, False)
        finally:
            urllib.request.OpenerDirector.open = open0
        took = time.time() - t0
        check("S10 N 例外轉成文字時自己又丟例外 → 20 秒內回來、分類失敗、說後來那個例外的類別名、不說逾時",
              # wall-ok 逾時 正常0 壞了60:例外沒交回來會乾等滿整段上限 60 秒
              took < 20 and got[0] == "fail" and got[2].startswith("RuntimeError") and "逾時" not in got[2], f"took={took:.1f} {got}")
        # 結束程序那一類例外本身轉文字就出錯:外層只交類別名,不讓這一步再丟例外、佇列空著
        class _BadExit(BaseException):
            def __str__(self):
                raise RuntimeError("轉文字失敗")

        def bad_exit(self, *a, **k):
            raise _BadExit()
        urllib.request.OpenerDirector.open = bad_exit
        t0 = time.time()
        try:
            got = get(url("fine"), {}, 60, 4096, False)
        finally:
            urllib.request.OpenerDirector.open = open0
        took = time.time() - t0
        check("S10 O 結束程序類例外轉文字時自己出錯 → 20 秒內回來、分類失敗、說明只有類別名",
              # wall-ok 逾時 正常0 壞了60:例外沒交回來會乾等滿整段上限 60 秒
              took < 20 and got == ("fail", None, "_BadExit"), f"took={took:.1f} {got}")
        got = get(url("missing"), {}, 5, 4096, False)
        check("S10 I 對方回 404 → 分類是非 200、狀態 404", got[:2] == ("status", 404), str(got))
        got = get(url("empty"), {}, 5, 4096, False)
        check("S10 J 對方回 204 → 分類是非 200、狀態 204", got[:2] == ("status", 204), str(got))
        sent = {}

        def echo(h):
            sent.update({k.lower(): v for k, v in h.headers.items()})
            h.send_response(200); h.send_header("Content-Length", "2"); h.end_headers(); h.wfile.write(b"ok")
        lab.queues["echo"] = echo
        got = get(url("echo"), {"Authorization": "Bearer abc"}, 5, 4096, False)
        check("S10 傳入的標頭有送出去", got[0] == "ok" and sent.get("authorization") == "Bearer abc", f"{got} {sent}")
    finally:
        proxy.shutdown(); proxy.server_close()
        lab.close()
    print("  ✓ t_deploy_observe_http_total_deadline")


def t_deploy_hook_finish_hint_mentions_observe():
    """[S12] 收工擋下的三種訊息(一般目標、讀不出部署到哪裡、跨所有 namespace)提到 finish 的說明都寫「有宣告佇列或觀測項的目標」。"""
    def setup_a(lab):
        lab.pend("S", "a1")

    def setup_b(lab):
        lab.pend("S", "p2", context=None, namespace=None, scope="unknown", command="bash -c 'kubectl apply -f x.yaml'", why="認不出的寫法")

    def setup_c(lab):
        lab.pend("S", "p1", namespace=None, scope="all", command="kubectl delete pods -l app=worker -A")
        lab.checklist({"dev": {"workloads": []}, "prod": {"workloads": []}})
    for label, setup, mark in (("A 一般目標", setup_a, "lumos deploy-verify finish --context kind-lab --namespace dev"),
                               ("B 讀不出部署到哪裡", setup_b, "讀不出部署到哪裡"), ("C 跨所有 namespace", setup_c, "全部 namespace")):
        lab = _DsLab()
        try:
            setup(lab)
            hit, why = lab.blocked("S", "p1")
            line = next((ln for ln in why.splitlines() if "finish" in ln and "目標" in ln), "")
            check(f"S12 {label}:擋下,提到 finish 的那一句寫「有宣告佇列或觀測項的目標」,沒有只提佇列的舊說法",
                  hit is True and mark in why and "有宣告佇列或觀測項的目標" in line and "有佇列的目標" not in why
                  and "有宣告佇列的目標才需要" not in why, f"{hit} {why}")
        finally:
            lab.close()
    print("  ✓ t_deploy_hook_finish_hint_mentions_observe")


# ───────────────────────── 部署後驗收第三批:叢集保底與清單外服務(Projects/部署後驗收第三批_計劃)─────────────────────────
_DC_JSONPATH = (r'jsonpath={range .items[*]}{.metadata.name}{"\t"}{.metadata.uid}{"\t"}'
                r'{.metadata.annotations.deployment\.kubernetes\.io/revision}{"\n"}{end}')


def _dc_uid(name, salt=""):
    import hashlib
    h = hashlib.sha256((salt + name).encode("utf-8")).hexdigest()
    return f"{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:32]}"


class _DcLab(_DsLab):
    """叢集保底的場地:清單開關、假叢集上各目標的 Deployment、會談的叢集基準檔(其餘沿用收工擋的場地)。"""

    def __init__(self, fallback=True, targets=(("c1", "dev"),), workloads=None):
        super().__init__()
        self.scn["cluster"] = {}
        self.xenv = {}                               # 額外給鉤子的環境變數(例:很長的 KUBECONFIG)
        self.setlist(fallback, targets, workloads)

    def env(self):
        return {**super().env(), **self.xenv}

    def setlist(self, fallback=True, targets=(("c1", "dev"),), workloads=None, repo=None, production=None):
        """寫驗收清單;fallback 是 None 時不寫這個鍵。workloads:{(叢集代號, namespace): [名字…]}。"""
        ctxs = {}
        for ctx, ns in targets:
            ent = {"workloads": [{"deployment": w} for w in (workloads or {}).get((ctx, ns), [])]}
            if production is not None:
                ent["production"] = production
            ctxs.setdefault(ctx, {"namespaces": {}})["namespaces"][ns] = ent
        body = {"contexts": ctxs}
        if fallback is not None:
            body["cluster_fallback"] = fallback
        p = Path(repo or self.repo) / ".lumos" / "deploy-checks.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(body), encoding="utf-8")

    def world(self, ctx, ns, deps, salt=""):
        """假叢集上 ctx/ns 的 Deployment:{名字: 版本註記};給 {"rc"|"out"|"sleep": …} 就照那樣回(造讀不到、逾時、壞格式)。"""
        if isinstance(deps, dict) and ({"rc", "out", "sleep", "child", "stdin"} & set(deps)):
            self.scn["cluster"][f"{ctx}/{ns}"] = deps
        else:
            self.scn["cluster"][f"{ctx}/{ns}"] = [[n, _dc_uid(n, salt), r] for n, r in deps.items()]

    def basefile(self, sid):
        return self.cache() / f"{sid}.cluster.json"

    def set_base(self, sid, targets, repo=None, salt=""):
        """targets:{(叢集代號, namespace): (時刻, {名字: 版本})}。"""
        tg = {f"{c}\t{n}": {"ts": ts, "deps": {d: [_dc_uid(d, salt), r] for d, r in deps.items()}} for (c, n), (ts, deps) in targets.items()}
        self.basefile(sid).write_text(json.dumps({"repos": {str(repo or self.repo): {"targets": tg}}}), encoding="utf-8")

    def base(self, sid, repo=None):
        try:
            return json.loads(self.basefile(sid).read_text(encoding="utf-8"))["repos"][str(repo or self.repo)]["targets"]
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def cluster_recs(self, sid):
        return [r for r in self.pending(sid) if r.get("via") == "cluster"]

    def reads(self):
        """收工時讀叢集的 kubectl 呼叫:[(叢集代號, namespace, argv)…]。"""
        out = []
        for c in self.calls():
            a = c.get("argv") or []
            if c.get("exe") == "kubectl" and "get" in a and "deployment" in a:
                out.append((a[a.index("--context") + 1] if "--context" in a else None, a[a.index("-n") + 1] if "-n" in a else None, a))
        return out

    def cpend(self, sid, pid, revs, context="c1", namespace="dev", ts=None, **kw):
        """直接造一筆叢集補記(revs:{名字: 要的版本})。"""
        more = {"deployments": list(revs), "revisions": dict(revs), "command": "(收工時比叢集版本發現)", "via": "cluster"}
        more.update(kw)
        self.pend(sid, pid, context=context, namespace=namespace, ts=time.time() - 300 if ts is None else ts, **more)

    def events_text(self):
        f = self.repo / "governance" / "runtime" / "hook-events.jsonl"
        return f.read_text(encoding="utf-8") if f.exists() else ""

    def last_event(self):
        f = self.repo / "governance" / "runtime" / "hook-events.jsonl"
        lines = f.read_text(encoding="utf-8").splitlines() if f.exists() else []
        return json.loads(lines[-1]) if lines else {}


def t_deploy_cluster_fallback_switch():
    """[S1] 清單開關:不是布林時驗收指令結束碼 2、收工不讀叢集並記說明;沒寫或 false 收工照舊直接結束;true 時驗收指令多印一行。"""
    lab = _DvLab({"cluster_fallback": "yes", **_dv_checklist()})
    try:
        lab.world(_dv_dep(), _dv_rs("order-worker-new"), _dv_pod("p1", "order-worker-new"))
        lab.scn["get"]["secret/rabbitmq-auth"] = _DV_SECRET
        lab.stats("orders", publish=1, ack=1)
        rc, out = lab.run("start")
        check("S1 A 清單 cluster_fallback 是字串:驗收指令結束碼 2、印出那個欄位、不寫收據", rc == 2 and "cluster_fallback" in out and not lab.receipts(),
              f"rc={rc} {out}")
    finally:
        lab.close()
    for fb, want in ((True, True), (False, False)):
        lab = _DvLab({"cluster_fallback": fb, **_dv_checklist(namespaces={"dev": {"production": False, "workloads": []}})})
        try:
            lab.world(_dv_dep(), _dv_rs("order-worker-new"), _dv_pod("p1", "order-worker-new"))
            rc, out = lab.run("start")
            check(f"S1 D cluster_fallback={fb}:驗收照跑(結束碼 0),{'多' if want else '不'}印「這個專案開了叢集保底」",
                  rc == 0 and ("這個專案開了叢集保底" in out) is want, f"rc={rc} {out}")
        finally:
            lab.close()
    lab = _DcLab(fallback="yes")
    try:
        lab.world("c1", "dev", {"a": "1"})
        rc, obj, raw = lab.stop("B1", "p1")
        ev = lab.last_event()
        check("S1 B 清單寫了不是布林、會談沒有待驗收檔:結束碼 0、不讀叢集、存活事件說明含 cluster_fallback",
              rc == 0 and obj is None and not lab.reads() and "cluster_fallback" in ev.get("note", ""), f"{rc} {raw!r} {lab.reads()} {ev}")
        for label, fb in (("沒寫", None), ("寫 false", False)):
            lab.setlist(fallback=fb)
            before = sorted(p.name for p in lab.cache().iterdir())
            evs0 = lab.events_text()
            n0 = len(lab.calls())
            rc, obj, raw = lab.stop("C" + str(fb), "p1")
            after = sorted(p.name for p in lab.cache().iterdir())
            evs1 = lab.events_text()
            check(f"S1 C 清單{label}、沒有待驗收檔:結束碼 0、沒輸出、沒開任何子程序、快取目錄沒新檔、沒記存活事件",
                  rc == 0 and raw == "" and len(lab.calls()) == n0 and after == before and evs1 == evs0, f"{rc} {raw!r} {after} {evs1[-200:]}")
        lab.setlist(fallback=True)
        rc, obj, raw = lab.stop("Cyes", "p1")
        check("S1 對照:寫 true 就真的讀叢集、寫叢集基準檔", rc == 0 and len(lab.reads()) == 1 and lab.base("Cyes") is not None,
              f"{rc} {raw!r} {lab.reads()}")
    finally:
        lab.close()
    print("  ✓ t_deploy_cluster_fallback_switch")


def t_deploy_cluster_first_stop_baseline():
    """[S2] 第一次收工:平行讀合規目標(全部 repo 合計最多 6 個,cwd 的 repo 優先)、寫叢集基準檔、不補記不擋;不合字元規則的目標不讀。"""
    lab = _DcLab(targets=())
    try:
        body = {"cluster_fallback": True, "contexts": {"-bad": {"namespaces": {"n0": {"workloads": []}}},
                                                       "c1": {"namespaces": {f"n{i}": {"workloads": []} for i in range(1, 8)}}}}
        lab.write(".lumos/deploy-checks.json", json.dumps(body))
        two = lab.root / "two"
        two.mkdir()
        subprocess.run(["git", "init", "-q", str(two)], check=True, capture_output=True)
        (two / ".lumos").mkdir()
        (two / ".lumos" / "config.json").write_text("{}", encoding="utf-8")
        lab.setlist(True, [("c2", "m1")], repo=two)
        lab.pend("S", "b1", context="c2", namespace="m1", repo=str(two), deployments=["x"])
        lab.rcpt(context="c2", namespace="m1", repo=str(two))
        lab.world("-bad", "n0", {"z": "1"})
        lab.world("c2", "m1", {"x": "1"})
        for i in range(1, 8):
            lab.world("c1", f"n{i}", {"sleep": 1.5, "out": f"a{i}\t{_dc_uid(f'a{i}')}\t{i}\n"})
        t0 = time.time()
        rc, obj, raw = lab.stop("S", "p1", budget=25)     # 讀取時限 5 秒
        reads = lab.reads()
        check("S2 讀了 6 次,剛好是 c1 的 n1 到 n6(-bad 不合規則不讀、c2/m1 排在第 8 個不讀)",
              sorted((c, n) for c, n, _a in reads) == [("c1", f"n{i}") for i in range(1, 7)], str([(c, n) for c, n, _a in reads]))
        check("S2 每次讀都只帶叢集代號、namespace、3 秒請求逾時與三欄 jsonpath",
              bool(reads) and all(a == ["--context", c, "-n", n, "get", "deployment", "--request-timeout=3s", "-o", _DC_JSONPATH] for c, n, a in reads),
              str(reads[:1]))
        base = lab.base("S")
        check("S2 六個平行讀(每個睡 1.5 秒,一個一個讀要 9 秒,5 秒的讀取時限內讀不完):六個都讀到了", isinstance(base, dict) and len(base) == 6, str(base)[:400])
        check("S2 叢集基準檔有 6 個目標,內容是讀到的 uid 與版本", isinstance(base, dict) and sorted(base) == sorted(f"c1\tn{i}" for i in range(1, 7))
              and base["c1\tn3"]["deps"] == {"a3": [_dc_uid("a3"), "3"]} and t0 - 1 <= base["c1\tn3"]["ts"] <= time.time() + 1, str(base)[:400])
        mode = lab.basefile("S").stat().st_mode & 0o777
        check("S2 叢集基準檔權限 0600", mode == 0o600, oct(mode))
        check("S2 第一次只寫基準:待驗收沒有新增、沒擋下", rc == 0 and obj is None and [r["id"] for r in lab.pending("S")] == ["b1"],
              f"{rc} {raw!r} {lab.pending('S')}")
    finally:
        lab.close()
    lab = _DcLab()
    try:
        old = time.time() - 8 * 86400
        lab.set_base("S", {("c1", "dev"): (old, {"a": "3"}), ("c9", "gone"): (old, {"x": "1"}), ("c9", "keep"): (time.time() - 60, {"x": "1"})})
        lab.world("c1", "dev", {"a": "4"})
        t0 = time.time()
        rc, obj, raw = lab.stop("S", "p1")
        base = lab.base("S")
        check("S2 B 基準時刻超過 7 天:當第一次讀到,只寫不比(版本變了也不補記、不擋),基準換成這次讀到的",
              rc == 0 and obj is None and lab.pending("S") == [] and isinstance(base, dict) and base.get("c1\tdev", {}).get("deps") == {"a": [_dc_uid("a"), "4"]}
              and base["c1\tdev"]["ts"] >= t0 - 1, f"{rc} {raw!r} {lab.pending('S')} {base}")
        # 代碼審 r2 起:沒讀到的目標不分原因都保留到 7 天(回來時才比得到);超過 7 天的才刪
        check("S2 B 修剪:清單已經沒有的目標,8 天前的 c9/gone 刪掉、1 分鐘前的 c9/keep 保留",
              isinstance(base, dict) and sorted(base) == ["c1\tdev", "c9\tkeep"], str(base))
    finally:
        lab.close()
    print("  ✓ t_deploy_cluster_first_stop_baseline")


def _dc_change_lab(sid="S", rcpt=None):
    """叢集基準 c1/dev 的 a 是 [u, "3"]、目標時刻 T;叢集上現在是 "4"。rcpt(T) 回一張收據的參數。"""
    lab = _DcLab()
    T = time.time() - 600
    lab.set_base(sid, {("c1", "dev"): (T, {"a": "3"})})
    lab.world("c1", "dev", {"a": "4"})
    if rcpt:
        lab.rcpt(context="c1", namespace="dev", **rcpt(T))
    return lab, T


def t_deploy_cluster_change_blocks():
    """[S3] 版本變了、沒有驗過新版的收據 → 擋下(指名目標、說可能不是你部署的、附帶編號的放棄指令);有驗過那一版的收據就放行。"""
    lab, T = _dc_change_lab()
    try:
        hit, why = lab.blocked("S", "p1")
        recs = lab.cluster_recs("S")
        rid = recs[0]["id"] if recs else "沒有補記"
        check("S3 A 沒有收據:擋下,原因含 c1/dev、「可能不是你部署的」、帶那筆編號的放棄指令",
              hit is True and "c1/dev" in why and "可能不是你部署的" in why and f"lumos deploy-verify --waive --pending {rid} --note" in why, f"{hit} {why}")
        check("S3 A 清單沒寫 production(預設當正式環境):擋下訊息含「正式環境:放棄前先問人」", "正式環境:放棄前先問人" in why, why)
        r = recs[0] if len(recs) == 1 else {}
        check("S3 A 補記一筆,欄位齊:named、名字、版本表、目標時刻、固定指令字串、via cluster",
              len(recs) == 1 and r.get("scope") == "named" and r.get("deployments") == ["a"] and r.get("revisions") == {"a": "4"}
              and r.get("ts") == T and r.get("command") == "(收工時比叢集版本發現)" and r.get("kubeconfig_flag") is None
              and r.get("failed") is False and r.get("with_start") is False and r.get("sid") == "S" and r.get("repo") == str(lab.repo)
              and r.get("context") == "c1" and r.get("namespace") == "dev" and re.fullmatch(r"[0-9a-f]{8}", str(r.get("id"))), str(recs))
        base = lab.base("S")
        check("S3 A 補記寫成功之後基準往前推(版本變 4、時刻變新)", base["c1\tdev"]["deps"]["a"][1] == "4" and base["c1\tdev"]["ts"] > T, str(base))
    finally:
        lab.close()
    for label, mk, want, needles, nots in (
        ("B 一張整區收據 start 在基準之後、版本表 a 是 4", lambda T: dict(start=T + 10, revisions={"a": "4"}), False, (), ()),
        ("C 同 B 但 start 早於基準", lambda T: dict(start=T - 10, revisions={"a": "4"}), True, ("可能不是你部署的", "--waive --pending"), ()),
        ("D 同 B 但版本表 a 是 3", lambda T: dict(start=T + 10, revisions={"a": "3"}), True,
         ("可能不是你部署的", "收據驗的是舊版本:a 收據 3、叢集 4"), ("驗收之後又部署了",)),
    ):
        lab, T = _dc_change_lab(rcpt=mk)
        try:
            hit, why = lab.blocked("S", "p1")
            check(f"S3 {label}:{'擋下' if want else '放行'}", hit is want and all(n in why for n in needles) and not any(n in why for n in nots),
                  f"{hit} {why}")
        finally:
            lab.close()
    lab, T = _dc_change_lab()
    try:
        lab.setlist(production=False)
        hit, why = lab.blocked("S", "p1")
        check("S3 A 對照:清單寫 production:false:照樣擋下、說可能不是你部署的,但沒有「正式環境:放棄前先問人」",
              hit is True and "可能不是你部署的" in why and "正式環境" not in why, f"{hit} {why}")
    finally:
        lab.close()
    print("  ✓ t_deploy_cluster_change_blocks")


def t_deploy_cluster_scale_or_delete_ignored():
    """[S4] 只改副本數(版本與 uid 都同)或只刪掉 Deployment:不補記、不擋;對照:uid 換了(刪掉重建)算變了。"""
    lab = _DcLab()
    try:
        T = time.time() - 600
        lab.set_base("S", {("c1", "dev"): (T, {"a": "3", "b": "1"})})
        lab.world("c1", "dev", {"a": "3"})
        rc, obj, raw = lab.stop("S", "p1")
        base = lab.base("S")
        check("S4 a 版本不變、b 被刪:不擋、待驗收沒新增、叢集基準裡沒有 b",
              rc == 0 and obj is None and lab.pending("S") == [] and base is not None and "b" not in base["c1\tdev"]["deps"], f"{rc} {raw!r} {base}")
        lab.world("c1", "dev", {"a": "3"}, salt="re")
        hit, why = lab.blocked("S", "p2")
        check("S4 對照:同名同版本但 uid 換了 → 補記並擋下", hit is True and [r["deployments"] for r in lab.cluster_recs("S")] == [["a"]], f"{hit} {why}")
    finally:
        lab.close()
    lab = _DcLab()
    try:
        lab.set_base("S", {("c1", "dev"): (time.time() - 600, {"a": "", "b": ""})})
        lab.world("c1", "dev", {"a": "v3", "b": "1" * 21})
        rc, obj, raw = lab.stop("S", "p1")
        base = lab.base("S")
        check("S4 補:版本註記不是 1 到 20 個數字(v3、21 個 1)正規化成空字串,跟基準的空字串相同 → 不補記、不擋、基準記空字串",
              rc == 0 and obj is None and lab.pending("S") == [] and isinstance(base, dict)
              and [v[1] for v in base["c1\tdev"]["deps"].values()] == ["", ""], f"{rc} {raw!r} {lab.pending('S')} {base}")
    finally:
        lab.close()
    print("  ✓ t_deploy_cluster_scale_or_delete_ignored")


def t_deploy_cluster_fail_open():
    """[S5] 基準壞掉、沒有 kubectl、讀不到、逾時、格式不合:結束碼 0、不丟例外;讀不到的目標保留舊資料與舊時刻,下次讀到時用它最後讀成功的時刻補記。"""
    lab = _DcLab()
    try:
        lab.world("c1", "dev", {"a": "1"})
        lab.basefile("A").write_text("not json", encoding="utf-8")
        rc, obj, raw = lab.stop("A", "p1")
        check("S5 A 叢集基準檔不是 JSON:結束碼 0、沒有例外追蹤、沒擋、這次只寫不比",
              rc == 0 and obj is None and "Traceback" not in raw and lab.pending("A") == [] and (lab.base("A") or {}).get("c1\tdev") is not None,
              f"{rc} {raw!r}")
        (lab.bin / "kubectl").rename(lab.bin / "kubectl.off")
        try:
            rc, obj, raw = lab.stop("B", "p1")
        finally:
            (lab.bin / "kubectl.off").rename(lab.bin / "kubectl")
        ev = lab.last_event()
        check("S5 B 找不到 kubectl:結束碼 0、沒有例外追蹤、沒擋、存活事件說明目標沒讀到",
              rc == 0 and obj is None and "Traceback" not in raw and "1 個目標沒讀到" in ev.get("note", ""), f"{rc} {raw!r} {ev}")
    finally:
        lab.close()
    lab = _DcLab(targets=[("c1", "n1"), ("c1", "n2")])
    try:
        T0 = time.time() - 1000
        lab.set_base("C", {("c1", "n1"): (T0, {"a": "3"}), ("c1", "n2"): (T0, {"a": "3"})})
        lab.world("c1", "n1", {"a": "3"})
        lab.world("c1", "n2", {"rc": 1})
        rc, obj, raw = lab.stop("C", "p1")
        base = lab.base("C")
        check("S5 C 第一次:n2 讀不到 → 沒補記、基準裡 n2 仍是舊資料與舊時刻;n1 時刻往前推",
              rc == 0 and obj is None and lab.pending("C") == [] and base["c1\tn2"] == {"ts": T0, "deps": {"a": [_dc_uid("a"), "3"]}}
              and base["c1\tn1"]["ts"] > T0, f"{rc} {raw!r} {base}")
        check("S5 C 第一次:存活事件說明 1 個目標沒讀到", "1 個目標沒讀到" in lab.last_event().get("note", ""), str(lab.last_event()))
        lab.rcpt(context="c1", namespace="n2", start=T0 + 100, revisions={"a": "4"})
        lab.world("c1", "n2", {"a": "4"})
        rc, obj, raw = lab.stop("C", "p2")
        recs = lab.cluster_recs("C")
        check("S5 C 第二次:n2 讀到了,補記 a、時刻是它最後一次讀成功的 T0,中間那張收據算數 → 放行",
              rc == 0 and obj is None and [(r["namespace"], r["deployments"], r["ts"]) for r in recs] == [("n2", ["a"], T0)], f"{rc} {raw!r} {recs}")
    finally:
        lab.close()
    lab = _DcLab()
    try:
        T0 = time.time() - 1000
        lab.set_base("D", {("c1", "dev"): (T0, {"a": "3"})})
        lab.world("c1", "dev", {"out": f"a\t{_dc_uid('a')}\nb\t{_dc_uid('b')}\t1\n"})
        rc, obj, raw = lab.stop("D", "p1")
        check("S5 D 有一行只有兩欄:整個目標讀不到 → 沒補記、基準不動、存活事件說明 1 個目標沒讀到",
              rc == 0 and obj is None and "Traceback" not in raw and lab.pending("D") == [] and lab.base("D")["c1\tdev"]["ts"] == T0
              and "1 個目標沒讀到" in lab.last_event().get("note", ""), f"{rc} {raw!r} {lab.last_event()}")
        for label, out in (("uid 不是 36 個十六進位字元", "a\tnot-a-uid\t4\n"), ("名字不合規則", f"A_B\t{_dc_uid('a')}\t4\n"),
                           ("中間有空行", f"a\t{_dc_uid('a')}\t4\n\nb\t{_dc_uid('b')}\t1\n")):
            lab.world("c1", "dev", {"out": out})
            rc, obj, raw = lab.stop("D", "p1")
            check(f"S5 D 補:{label} → 整個目標讀不到、不補記", rc == 0 and obj is None and lab.pending("D") == [] and lab.base("D")["c1\tdev"]["ts"] == T0,
                  f"{rc} {raw!r}")
        lab.world("c1", "dev", {"sleep": 60, "out": ""})
        t0 = time.time()
        rc, obj, raw = lab.stop("D", "p1", budget=12)
        took = time.time() - t0
        ev = lab.last_event()
        check("S5 E 讀叢集卡住:截止時刻就收掉、整次收工不超過時限、記成 timeout、基準不動",
              # wall-ok 逾時 正常5 壞了60:假 kubectl 睡 60 秒;上限就是這次給的外層時限 12 秒
              rc == 0 and obj is None and took < 12 and ev.get("kind") == "timeout" and lab.base("D")["c1\tdev"]["ts"] == T0, f"{rc} {took:.1f}s {ev}")
        lab.world("c1", "dev", {"sleep": 3.5, "out": f"a\t{_dc_uid('a')}\t3\n"})
        rc, obj, raw = lab.stop("D", "p2", budget=12)
        ev = lab.last_event()
        check("S5 F 預算 12 秒(內層剩約 8.4 秒):讀取時限是剩餘減 6 的約 2.4 秒不是 5 秒,睡 3.5 秒的讀取被收掉、記 timeout、基準不動",
              rc == 0 and obj is None and ev.get("kind") == "timeout" and lab.base("D")["c1\tdev"]["ts"] == T0, f"{rc} {raw!r} {ev} {lab.base('D')}")
        n0 = len(lab.reads())
        rc, obj, raw = lab.stop("D", "p3", budget=8)
        ev = lab.last_event()
        check("S5 G 預算 8 秒(內層剩約 5.6 秒,減 6 不到 1 秒):整段不讀、記 timeout 說明",
              rc == 0 and obj is None and len(lab.reads()) == n0 and ev.get("kind") == "timeout" and "不到 1 秒" in ev.get("note", ""),
              f"{rc} {raw!r} {lab.reads()[n0:]} {ev}")
    finally:
        lab.close()
    print("  ✓ t_deploy_cluster_fail_open")


def t_deploy_cluster_second_change_same_turn():
    """[S6] 同一回合被叢集補記擋下後又部署下一版:再擋一次;驗過最新版就放行;同一個變化下次收工不再補記。"""
    lab, T0 = _dc_change_lab()
    try:
        first, _w = lab.blocked("S", "p1")
        t1 = time.time()
        lab.world("c1", "dev", {"a": "5"})
        second, why = lab.blocked("S", "p1")
        recs = lab.cluster_recs("S")
        check("S6 第一次擋、同一回合第二次(a 變 5)再擋一次", first is True and second is True and "c1/dev" in why, f"{first} {second} {why}")
        check("S6 第二筆補記的時刻是第一次收工讀叢集的時刻(不是 T0)", len(recs) == 2 and recs[1]["ts"] > T0 and recs[1]["revisions"] == {"a": "5"},
              str(recs))
        lab.rcpt(context="c1", namespace="dev", start=time.time() + 1, revisions={"a": "5"})
        third, why = lab.blocked("S", "p1")
        check("S6 補一張驗過 5 的整區收據之後第三次收工:放行(沒擋、也沒有給使用者的提醒)", third is False and why == "", f"{third} {why}")
        check("S6 同一個變化不再補記:via cluster 的行還是 2 行", len(lab.cluster_recs("S")) == 2, str(lab.cluster_recs("S")))
        check("S6 對照:基準時刻有往前推", lab.base("S")["c1\tdev"]["ts"] >= t1 - 1, str(lab.base("S")))
    finally:
        lab.close()
    for label, order, want in (("讀指令記的在前、叢集補記(較晚)在後", "cmd-first", True), ("叢集補記在前、讀指令記的(較晚)在後", "cl-first", False)):
        lab = _DcLab()
        try:
            T = time.time() - 600
            lab.world("c1", "dev", {"a": "4"})
            lab.set_base("S", {("c1", "dev"): (time.time() - 60, {"a": "4"})})
            first_ts, second_ts = T, T + 100
            if order == "cmd-first":
                lab.pend("S", "m1", context="c1", namespace="dev", deployments=["a"], ts=first_ts)
                lab.cpend("S", "k1", {"a": "4"}, ts=second_ts)
            else:
                lab.cpend("S", "k1", {"a": "4"}, ts=first_ts)
                lab.pend("S", "m1", context="c1", namespace="dev", deployments=["a"], ts=second_ts)
            lab.rcpt(context="c1", namespace="dev", start=T + 200, revisions={"a": "3"})
            hit, why = lab.blocked("S", "p1")
            check(f"S6 補 同名兩筆、{label}:ts 最晚那筆決定要不要核版本,收據版本 3 → {'擋下' if want else '放行'}",
                  hit is want and (want or why == ""), f"{hit} {why}")
        finally:
            lab.close()
    print("  ✓ t_deploy_cluster_second_change_same_turn")


def t_deploy_verify_unlisted_workload():
    """[S7] 清單有列工作負載的目標上 --workload 只指清單外的:只驗部署完成、一次判完、收據 ready-only 記那幾個名字;含清單有列的結束碼 2。"""
    cl = _dv_checklist(namespaces={"dev": {"production": False, "workloads": [{"deployment": "api", "queues": [_dv_queue()]}],
                                           "source": {"files": ["x.yaml"]}}})
    lab = _DvLab(cl)
    try:
        lab.world(_dv_dep("api"), _dv_rs("api-new", dep="api"), _dv_dep("worker"), _dv_rs("worker-new", dep="worker"))
        lab.scn["get"]["secret/rabbitmq-auth"] = _DV_SECRET
        lab.scn["diff"] = {"rc": 1, "out": "diff -u -N /tmp/LIVE-1/apps.v1.Deployment.dev.api /tmp/MERGED-2/apps.v1.Deployment.dev.api\n-  image: a\n+  image: b\n"}
        rc, out = lab.run("start", workloads=["deployment/worker"])
        rs = lab.receipts()
        r = rs[-1] if rs else {}
        check("S7 A 只指清單外的 worker:結束碼 0、收據 ready-only、workloads 是 [worker]、checks 只有部署完成",
              rc == 0 and len(rs) == 1 and r.get("result") == "ready-only" and r.get("workloads") == ["worker"] and r.get("checks") == ["部署完成"],
              f"rc={rc} {out} {rs}")
        check("S7 A 不分兩段(沒寫起點基準檔)、印「清單沒列的服務只驗就緒」", not lab.bases() and "清單沒列的服務只驗就緒" in out, f"{lab.bases()} {out}")
        subs = set(lab.subs())
        check("S7 A 不做漂移比對、不碰佇列(只有讀 Deployment 那一次)", subs == {"get"} and len(lab.calls()) == 1, str(lab.calls()))
        rc, out = lab.run("finish", workloads=["deployment/worker"])
        check("S7 A 補:finish 也一次判完(不要起點基準)", rc == 0 and len(lab.receipts()) == 2, f"rc={rc} {out}")
        n = len(lab.receipts())
        for label, wls in (("B 指清單有列的 api", ["deployment/api"]), ("B 補:api 與 worker 一起指", ["deployment/api", "deployment/worker"])):
            rc, out = lab.run("start", workloads=wls)
            check(f"S7 {label}:結束碼 2、印「要跑不帶 --workload 的驗收」、不寫收據",
                  rc == 2 and "清單有列的 api 要跑不帶 --workload 的驗收" in out and len(lab.receipts()) == n, f"rc={rc} {out}")
        rc, out = lab.run("start", workloads=["deployment/ghost"])
        check("S7 C 叢集上沒有的名字:結束碼 2、印「找不到可驗的 Deployment」", rc == 2 and "找不到可驗的 Deployment" in out and len(lab.receipts()) == n,
              f"rc={rc} {out}")
    finally:
        lab.close()
    print("  ✓ t_deploy_verify_unlisted_workload")


def t_deploy_stop_unlisted_needs_named_receipt():
    """[S8] 清單有列工作負載的目標:清單外的服務要指名它的收據,有版本表的整區收據不涵蓋;舊版整區收據照第一批涵蓋。"""
    def scene(names, rcpts):
        lab = _DsLab()
        lab.checklist({"dev": {"workloads": [{"deployment": "api"}]}})
        lab.pend("S", "a1", deployments=names)
        for kw in rcpts:
            lab.rcpt(**kw)
        return lab
    whole = {"revisions": {"api": "1"}}
    for label, names, rcpts, want, needles in (
        ("A 記到 worker、只有一張有版本表的整區收據", ["worker"], [whole], True, ("--workload deployment/worker",)),
        ("B A 再加一張 workloads [worker] 的收據", ["worker"], [whole, {"workloads": ["worker"], "revisions": {"worker": "1"}}], False, ()),
        ("C 記到 api 與 worker、只有指名 worker 的收據", ["api", "worker"], [{"workloads": ["worker"], "revisions": {"worker": "1"}}], True, ()),
        ("D 記到 worker、整區收據沒有版本表(舊版)", ["worker"], [{}], False, ()),
        ("E 清單外 12 個名字、兩張指名收據分別涵蓋", [f"w{i}" for i in range(1, 13)],
         [{"workloads": [f"w{i}" for i in range(1, 11)], "revisions": {}}, {"workloads": ["w11", "w12"], "revisions": {}}], False, ()),
    ):
        lab = scene(names, rcpts)
        try:
            hit, why = lab.blocked("S", "p1")
            check(f"S8 {label}:{'擋下' if want else '放行'}", hit is want and all(n in why for n in needles), f"{hit} {why}")
            if label.startswith("C"):
                check("S8 C 補:清單內的 api 要整區收據(擋下訊息有不帶 --workload 的 start)",
                      any("deploy-verify start" in ln and "--workload" not in ln for ln in why.splitlines()), why)
        finally:
            lab.close()
    lab = scene([f"w{i}" for i in range(1, 13)], [])
    try:
        hit, why = lab.blocked("S", "p1")
        starts = [ln for ln in why.splitlines() if "deploy-verify start" in ln]
        check("S8 E 補:沒有收據時清單外名字每 10 個一行印帶 --workload 的 start",
              hit is True and len(starts) == 2 and starts[0].count("--workload") == 10 and starts[1].count("--workload") == 2
              and "deployment/w12" in starts[1], f"{hit} {why}")
    finally:
        lab.close()
    print("  ✓ t_deploy_stop_unlisted_needs_named_receipt")


def t_deploy_stop_listed_whole_receipt():
    """[S9] 待驗收記到的服務都在清單裡、有一張通過的整區收據:放行;對照:只有指名收據不涵蓋清單內的服務。"""
    for label, kw, want in (("整區收據(有版本表)", {"revisions": {"api": "1"}}, False), ("整區收據(舊版)", {}, False),
                            ("對照:只有指名 api 的收據", {"workloads": ["api"], "revisions": {"api": "1"}}, True)):
        lab = _DsLab()
        try:
            lab.checklist({"dev": {"workloads": [{"deployment": "api"}]}})
            lab.pend("S", "a1", deployments=["api"])
            lab.rcpt(**kw)
            hit, why = lab.blocked("S", "p1")
            check(f"S9 {label}:{'擋下' if want else '放行'}", hit is want, f"{hit} {why}")
        finally:
            lab.close()
    print("  ✓ t_deploy_stop_listed_whole_receipt")


def t_deploy_receipt_revisions():
    """[S10] 收據記版本表(沒有註記或不是 1 到 20 個數字記空字串);收工對叢集補記時版本不同或缺名字的收據不算,舊版收據只看時刻。"""
    web = _dv_dep("web")
    web["metadata"].pop("annotations")
    deps = [_dv_dep("api", rev="7"), web, _dv_dep("job", rev="abc"), _dv_dep("big", rev="1" * 21), _dv_dep("max", rev="9" * 20)]
    lab = _DvLab()
    try:
        lab.world(*deps)
        rc, out = lab.run("start", ctx="c1")
        r = lab.receipts()[-1] if lab.receipts() else {}
        check("S10 A 整個 namespace:收據版本表照規則記", rc == 0 and r.get("revisions") == {"api": "7", "web": "", "job": "", "big": "", "max": "9" * 20},
              f"rc={rc} {out} {r}")
        rc, out = lab.run("start", ctx="c1", workloads=["deployment/api"])
        r = lab.receipts()[-1]
        check("S10 A 補:只驗指名的 api:版本表只有 api", rc == 0 and r.get("revisions") == {"api": "7"}, f"rc={rc} {r}")
    finally:
        lab.close()
    lab = _DvLab(_dv_checklist(namespaces={"dev": {"production": False, "workloads": [{"deployment": "api"}]}}))
    try:
        lab.world(*deps)
        rc, out = lab.run("start")
        r = lab.receipts()[-1] if lab.receipts() else {}
        check("S10 A 補:照清單驗:版本表記清單驗的 api", rc == 0 and r.get("revisions") == {"api": "7"}, f"rc={rc} {out} {r}")
    finally:
        lab.close()
    for label, kw, want in (("B 收據版本表沒有 a", {"revisions": {"b": "4"}}, True), ("B 補:收據版本表 a 是 4", {"revisions": {"a": "4"}}, False),
                            ("C 收據沒有 revisions 欄位", {}, False), ("C 補:revisions 不是物件(當成舊版)", {"revisions": ["a", "4"]}, False),
                            ("C 對照:舊版收據但 start 早於補記", {"start": "early"}, True)):
        lab = _DcLab()
        try:
            lab.world("c1", "dev", {"a": "4"})
            T = time.time() - 300
            lab.cpend("S", "c1x", {"a": "4"}, ts=T)
            start = T - 10 if kw.get("start") == "early" else T + 10
            lab.rcpt(context="c1", namespace="dev", start=start, **{k: v for k, v in kw.items() if k != "start"})
            hit, why = lab.blocked("S", "p1")
            check(f"S10 {label}:{'擋下' if want else '放行'}", hit is want, f"{hit} {why}")
        finally:
            lab.close()
    lab = _DcLab()
    try:
        lab.world("c1", "dev", {"a": "4"})
        T = time.time() - 300
        lab.cpend("S", "c2x", {"a": "4"}, ts=T, revisions="壞")
        lab.rcpt(context="c1", namespace="dev", start=T + 10, revisions={"a": "3"})
        hit, why = lab.blocked("S", "p1")
        check("S10 補:待驗收那筆 revisions 型別不對 → 當不要求版本,時刻夠新的收據就放行", hit is False, f"{hit} {why}")
    finally:
        lab.close()
    print("  ✓ t_deploy_receipt_revisions")


def t_deploy_via_cluster_ledger():
    """[S11] 擋下那批含叢集補記時記帳帶 --via-cluster <組數>、帳上記 via_cluster;不含時不帶;記帳入口不認旗標就不帶再記一次;放棄叢集補記記筆數。"""
    lab, _T = _dc_change_lab()
    try:
        _ds_real_lumos(lab)
        (lab.repo / "docs").mkdir()
        hit, _why = lab.blocked("S", "p1")
        evs = _ds_ledger(lab.repo, "deploy-stop")
        check("S11 A 叢集補記擋下:帳上擋下事件 via_cluster 是 1", hit is True and len(evs) == 1 and evs[0].get("via_cluster") == 1, f"{hit} {evs}")
        rid = lab.cluster_recs("S")[0]["id"]
        env = dict(lab.env(), LUMOS_NO_COLOR="1")
        r = subprocess.run([sys.executable, GRAPHCTL, "deploy-verify", "--waive", "--pending", rid, "--note", "這是流水線部署的不是我"],
                           capture_output=True, text=True, env=env, cwd=str(lab.repo), timeout=120)
        wv = _ds_ledger(lab.repo, "deploy-verify")
        check("S11 D 放棄那筆叢集補記:放棄事件 via_cluster 是 1", r.returncode == 0 and len(wv) == 1 and wv[0].get("via_cluster") == 1,
              f"{r.returncode} {r.stdout} {r.stderr} {wv}")
        lab.pend("S", "cmd1", context="c1", namespace="qa", deployments=["x"])
        r = subprocess.run([sys.executable, GRAPHCTL, "deploy-verify", "--waive", "--pending", "cmd1", "--note", "只是測試環境"],
                           capture_output=True, text=True, env=env, cwd=str(lab.repo), timeout=120)
        wv = _ds_ledger(lab.repo, "deploy-verify")
        check("S11 D 對照:放棄讀指令記的待驗收,帳上沒有 via_cluster", r.returncode == 0 and len(wv) == 2 and "via_cluster" not in wv[1], str(wv))
        for label, args in (("值不是非負整數", ["--record-stop-block", "b", "--count", "1", "--prompt", "p", "--repo", str(lab.repo), "--via-cluster", "x"]),
                            ("沒配 --record-stop-block", ["--via-cluster", "1"])):
            r = subprocess.run([sys.executable, GRAPHCTL, "deploy-verify", *args], capture_output=True, text=True, env=env, cwd=str(lab.repo), timeout=120)
            check(f"S11 記帳入口 --via-cluster {label}:結束碼 2", r.returncode == 2, f"{r.returncode} {r.stderr[-200:]}")
    finally:
        lab.close()
    lab, _T = _dc_change_lab()
    try:
        hit, _why = lab.blocked("S", "p1")
        calls = [c["argv"] for c in lab.calls() if c.get("exe") == "lumos"]
        check("S11 A 補:記帳呼叫帶 --via-cluster 1", hit is True and len(calls) == 1 and calls[0][-2:] == ["--via-cluster", "1"], str(calls))
    finally:
        lab.close()
    lab = _DcLab()
    try:
        lab.world("c1", "dev", {"a": "1"})
        lab.pend("S", "q1", context="c2", namespace="prod", deployments=["x"])
        hit, _why = lab.blocked("S", "p1")
        calls = [c["argv"] for c in lab.calls() if c.get("exe") == "lumos"]
        check("S11 B 只有讀指令記的 c2/prod:記帳呼叫不帶 --via-cluster", hit is True and len(calls) == 1 and "--via-cluster" not in calls[0], str(calls))
    finally:
        lab.close()
    lab, _T = _dc_change_lab()
    try:
        (lab.bin / "lumos").write_text(_DH_FAKE_LUMOS % {"py": sys.executable} + "if '--via-cluster' in sys.argv:\n    sys.exit(2)\n", encoding="utf-8")
        hit, _why = lab.blocked("S", "p1")
        calls = [c["argv"] for c in lab.calls() if c.get("exe") == "lumos"]
        ev = lab.last_event()
        check("S11 C 記帳入口不認 --via-cluster(結束碼 2):照樣擋下、假 lumos 被叫兩次、第二次不帶旗標",
              hit is True and len(calls) == 2 and "--via-cluster" in calls[0] and "--via-cluster" not in calls[1] and "--record-stop-block" in calls[1],
              str(calls))
        check("S11 C 重記有記一筆說明的存活事件", "--via-cluster" in ev.get("note", ""), str(ev))
    finally:
        lab.close()
    print("  ✓ t_deploy_via_cluster_ledger")


def t_deploy_cluster_many_changes_split():
    """[S12] 一個目標 45 個 200 字元名字的 Deployment 同時換版:照位元組拆成多筆、每行不超過 3500 位元組、名字一個不少。"""
    lab = _DcLab()
    try:
        names = [f"d{i:02d}" + "x" * 197 for i in range(45)]
        T = time.time() - 600
        lab.set_base("S", {("c1", "dev"): (T, {n: "1" for n in names})})
        lab.world("c1", "dev", {n: "2" for n in names})
        hit, why = lab.blocked("S", "p1")
        raw = [ln for ln in (lab.cache() / "S.pending.jsonl").read_bytes().splitlines() if b'"via": "cluster"' in ln]
        recs = lab.cluster_recs("S")
        got = [n for r in recs for n in r["deployments"]]
        check("S12 拆成多筆、每行加換行不超過 3500 位元組", len(raw) > 1 and all(len(x) + 1 <= 3500 for x in raw), str([len(x) for x in raw]))
        check("S12 各行名字合起來剛好是那 45 個(照順序、沒有重複、沒有被丟)", got == names, f"{len(got)}")
        check("S12 每行的版本表跟名字一一對上", all(r["revisions"] == {n: "2" for n in r["deployments"]} for r in recs), str(recs)[:300])
        check("S12 擋下", hit is True, why[:300])
        check("S12 補:沒用截指令那種縮減(指令字串完整、沒有 truncated)",
              all(r["command"] == "(收工時比叢集版本發現)" and "truncated" not in r for r in recs), str(recs)[:300])
    finally:
        lab.close()
    print("  ✓ t_deploy_cluster_many_changes_split")


def t_deploy_cluster_mixed_listed_unlisted():
    """[S13] 清單內的 api 與清單外的 worker 同時被叢集補記:整區收據核 api、指名收據核 worker,兩張都要。"""
    for label, rcpts, want in (
        ("A 整區收據 api=2 加指名 worker 收據 worker=2", [{"revisions": {"api": "2"}}, {"workloads": ["worker"], "revisions": {"worker": "2"}}], False),
        ("B 只有整區那張", [{"revisions": {"api": "2"}}], True),
        ("B 補:只有指名 worker 那張", [{"workloads": ["worker"], "revisions": {"worker": "2"}}], True),
        ("B 補:指名收據版本表 worker 是舊的 1", [{"revisions": {"api": "2"}}, {"workloads": ["worker"], "revisions": {"worker": "1"}}], True),
    ):
        lab = _DcLab(workloads={("c1", "dev"): ["api"]})
        try:
            T = time.time() - 600
            lab.set_base("S", {("c1", "dev"): (T, {"api": "1", "worker": "1"})})
            lab.world("c1", "dev", {"api": "2", "worker": "2"})
            for kw in rcpts:
                lab.rcpt(context="c1", namespace="dev", start=T + 10, **kw)
            hit, why = lab.blocked("S", "p1")
            check(f"S13 {label}:{'擋下' if want else '放行'}", hit is want, f"{hit} {why}")
        finally:
            lab.close()
    print("  ✓ t_deploy_cluster_mixed_listed_unlisted")


def t_deploy_cluster_gate_off_no_read():
    """[S14] deploy_verify.gate 是 off:不論會談有沒有待驗收檔,收工都不讀叢集。"""
    lab = _DcLab()
    try:
        lab.world("c1", "dev", {"a": "1"})
        (lab.repo / ".lumos" / "config.json").write_text(json.dumps({"deploy_verify": {"gate": "off"}}), encoding="utf-8")
        rc, obj, raw = lab.stop("A", "p1")
        check("S14 A 沒有待驗收檔:不讀叢集", rc == 0 and obj is None and not lab.reads(), f"{rc} {raw!r} {lab.reads()}")
        lab.pend("B", "b1", context="c1", namespace="dev", deployments=["a"])
        rc, obj, raw = lab.stop("B", "p1")
        check("S14 B 有這個 repo 的待驗收:不讀叢集、不出聲", rc == 0 and obj is None and not lab.reads(), f"{rc} {raw!r} {lab.reads()}")
        (lab.repo / ".lumos" / "config.json").write_text(json.dumps({"deploy_verify": {"gate": "warn"}}), encoding="utf-8")
        rc, obj, raw = lab.stop("C", "p1")
        check("S14 對照:gate 是 warn 照讀", rc == 0 and len(lab.reads()) == 1, f"{rc} {raw!r} {lab.reads()}")
    finally:
        lab.close()
    print("  ✓ t_deploy_cluster_gate_off_no_read")


def t_deploy_cluster_switch_off_ignores_records():
    """[S15] 已有叢集補記、之後清單拿掉開關:不再因那些補記擋下、不讀叢集;讀指令記的照舊比對。"""
    lab = _DcLab()
    try:
        lab.world("c1", "dev", {"a": "4"})
        lab.cpend("S", "cl1", {"a": "4"})
        lab.pend("S", "cmd1", context="c1", namespace="web", deployments=["web"], ts=time.time() - 200)
        lab.rcpt(context="c1", namespace="web", start=time.time() - 100)
        hit, why = lab.blocked("S", "p1")
        check("S15 對照:開關開著時,沒收據的叢集補記會擋", hit is True and "c1/dev" in why, f"{hit} {why}")
        n0 = len(lab.reads())
        lab.setlist(fallback=None)
        rc, obj, raw = lab.stop("S", "p2")
        check("S15 拿掉開關:放行、不讀叢集", rc == 0 and obj is None and len(lab.reads()) == n0, f"{rc} {raw!r} {lab.reads()}")
        lab.pend("S", "cmd2", context="c1", namespace="qa", deployments=["x"])
        hit, why = lab.blocked("S", "p3")
        check("S15 讀指令記的待驗收照舊比對(沒收據就擋),叢集補記不列", hit is True and "c1/qa" in why and "c1/dev" not in why, f"{hit} {why}")
    finally:
        lab.close()
    print("  ✓ t_deploy_cluster_switch_off_ignores_records")


def t_deploy_cluster_deleted_name_dropped():
    """[S16] 叢集補記的名字在之後一次讀成功的目標裡已經不在:不再要求那個名字的收據。"""
    for label, world, want in (("讀成功、叢集上沒有 tmp", {"a": "1"}, False), ("對照:叢集上還有 tmp", {"a": "1", "tmp": "1"}, True),
                               ("對照:這次讀不到", {"rc": 1}, True)):
        lab = _DcLab()
        try:
            lab.world("c1", "dev", world)
            lab.cpend("S", "t1", {"tmp": "1"})
            hit, why = lab.blocked("S", "p1")
            check(f"S16 {label}:{'擋下' if want else '不因 tmp 擋下'}", hit is want, f"{hit} {why}")
        finally:
            lab.close()
    print("  ✓ t_deploy_cluster_deleted_name_dropped")


def t_deploy_cluster_write_fail_keeps_baseline():
    """[S17] 補記寫入失敗:叢集基準不往前推(舊內容、舊時刻),下一次收工再比出同樣的變化並補記。"""
    lab, T0 = _dc_change_lab()
    try:
        real = lab.cache().with_name("deploy-verify.real")
        lab.cache().rename(real)
        lab.cache().symlink_to(real)
        rc, obj, raw = lab.stop("S", "p1")
        b = json.loads((real / "S.cluster.json").read_text(encoding="utf-8"))["repos"][str(lab.repo)]["targets"]["c1\tdev"]
        ev = lab.last_event()
        check("S17 A 快取目錄被換成符號連結:沒擋、叢集基準仍是 a=3 與 T0、存活事件說明寫入失敗",
              rc == 0 and obj is None and b == {"ts": T0, "deps": {"a": [_dc_uid("a"), "3"]}} and "寫入失敗" in ev.get("note", ""), f"{rc} {raw!r} {b} {ev}")
        lab.cache().unlink()
        real.rename(lab.cache())
        hit, _why = lab.blocked("S", "p2")
        recs = lab.cluster_recs("S")
        check("S17 A 恢復之後再收工:補記 a、ts 是 T0、擋下", hit is True and [(r["deployments"], r["ts"]) for r in recs] == [(["a"], T0)], f"{hit} {recs}")
    finally:
        lab.close()
    lab, T0 = _dc_change_lab()
    try:
        pf = lab.cache() / "S.pending.jsonl"
        pf.symlink_to(lab.root / "nowhere")
        rc, obj, raw = lab.stop("S", "p1")
        base = lab.base("S")
        ev = lab.last_event()
        check("S17 B 目錄可信但待驗收檔開不了(懸空連結):叢集基準不前進、存活事件說明寫入失敗",
              rc == 0 and obj is None and base["c1\tdev"] == {"ts": T0, "deps": {"a": [_dc_uid("a"), "3"]}} and "寫入失敗" in ev.get("note", ""),
              f"{rc} {raw!r} {base} {ev}")
        pf.unlink()
        hit, _why = lab.blocked("S", "p2")
        recs = lab.cluster_recs("S")
        check("S17 B 恢復之後再收工:補記 a、ts 是 T0", hit is True and [(r["deployments"], r["ts"]) for r in recs] == [(["a"], T0)], f"{hit} {recs}")
    finally:
        lab.close()
    print("  ✓ t_deploy_cluster_write_fail_keeps_baseline")


def _dc_pids(path):
    """假 kubectl 寫的「自己 pid 子程序 pid」;還沒寫或格式不對回 None。"""
    try:
        a, b = Path(path).read_text(encoding="utf-8").split()
        return int(a), int(b)
    except (OSError, ValueError):
        return None


def _dc_alive(pids, wait=3.0):
    """輪詢最多 wait 秒,回還活著的 pid。os.kill(pid, 0) 對殭屍也成功,所以只在開它們的程序(鉤子)已經結束後用:
    孫程序歸 init 收,輪詢到消失為止。"""
    end = time.time() + wait
    while True:
        alive = []
        for p in pids or ():
            try:
                os.kill(p, 0)
                alive.append(p)
            except OSError:
                pass
        if not alive or time.time() >= end:
            return alive
        time.sleep(0.05)


def _dc_reap(pids):
    """測試紅時留下的程序收掉(不連累後面的測試)。"""
    for p in pids or ():
        try:
            os.kill(p, 9)
        except OSError:
            pass


def t_deploy_cluster_read_kills_children():
    """[S5] 讀叢集逾時、或收工讀叢集途中鉤子收到 SIGTERM:kubectl 與它叫起來的子程序都收掉,不留孤兒;結束碼 0。
    判準來源:代碼審 r1 資源席(拿掉兩處收群組照綠、實跑留 12 個程序);應抓到:逾時後不收、例外路徑不收、收工沒接訊號。"""
    lab = _DcLab()
    pids = None
    try:
        pf = lab.root / "kids-a.pid"
        T0 = time.time() - 1000
        lab.set_base("A", {("c1", "dev"): (T0, {"a": "3"})})
        lab.world("c1", "dev", {"sleep": 30, "out": "", "child": str(pf)})
        rc, obj, raw = lab.stop("A", "p1", budget=14)       # 內層約 9.8 秒,讀取時限約 3.8 秒:假 kubectl 夠時間開好子程序
        pids = _dc_pids(pf)
        alive = _dc_alive(pids)
        check("S5 逾時 A 前置:假 kubectl 真的開了子程序並寫下兩個 pid", pids is not None, f"{raw!r}")
        check("S5 逾時 A 讀叢集逾時:結束碼 0、記 timeout,收工結束後 kubectl 與它的子程序都不在",
              rc == 0 and obj is None and pids is not None and not alive and lab.last_event().get("kind") == "timeout",
              f"rc={rc} pids={pids} alive={alive} {lab.last_event()}")
    finally:
        _dc_reap(pids)
        lab.close()
    lab = _DcLab()
    pids = None
    try:
        import signal as _sig
        pf = lab.root / "kids-b.pid"
        lab.world("c1", "dev", {"sleep": 30, "out": "", "child": str(pf)})
        lab.scn_path.write_text(json.dumps(lab.scn), encoding="utf-8")
        ev = {"hook_event_name": "Stop", "session_id": "B", "cwd": str(lab.repo), "stop_hook_active": False, "prompt_id": "p1"}
        p = subprocess.Popen([sys.executable, str(_DH_HOOK), "--budget", "20"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, env=lab.env(), cwd=str(lab.repo))
        p.stdin.write(json.dumps(ev).encode("utf-8"))
        p.stdin.close()
        end = time.time() + 15
        while _dc_pids(pf) is None and p.poll() is None and time.time() < end:
            time.sleep(0.02)
        pids = _dc_pids(pf)
        check("S5 訊號 B 前置:送訊號時鉤子還在讀叢集(假 kubectl 已開子程序、鉤子還沒結束)", pids is not None and p.poll() is None,
              f"pids={pids} poll={p.poll()}")
        p.send_signal(_sig.SIGTERM)
        out, err = p.communicate(timeout=30)
        alive = _dc_alive(pids)
        check("S5 訊號 B 收工讀叢集途中收到 SIGTERM:鉤子結束碼 0、沒有例外追蹤,kubectl 與它的子程序都不在",
              p.returncode == 0 and b"Traceback" not in err and pids is not None and not alive,
              f"rc={p.returncode} pids={pids} alive={alive} {(out + err)[-300:]!r}")
        # 代碼審 r2 整合席 i1:只看「最後沒孤兒」時,開程序狀態沒歸零(訊號只記下、不結束)也會等讀取截止後照綠;
        # 等到讀取截止的話,收工會走完、在存活事件裡記「有 1 個目標沒讀到」;收到訊號就結束的話走不到那一步。看這個記號,不看用了幾秒。
        check("S5 訊號 B 收到 SIGTERM 就結束(不等讀叢集截止:存活事件沒有「目標沒讀到」)", "目標沒讀到" not in lab.events_text(), lab.events_text()[-300:])
    finally:
        _dc_reap(pids)
        lab.close()
    print("  ✓ t_deploy_cluster_read_kills_children")
