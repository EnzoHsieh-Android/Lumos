# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_044_bound_tests:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 棧別提問表態閘(Projects/棧別提問表態閘_計劃,2026-09-09)────────────────────────────────
def _disp_repo(d, kt_body=None, config=None, with_issue=True):
    """建一個 main + feat 分支的 repo:feat 加一支 .kt(預設含 viewModelScope.launch → kt-coroutines 適用,
    註解裡的 GlobalScope 不算),tier standard(沒有 python 形狀的 regex 命中)。config=None → python profile + tests/。"""
    import json as _j, subprocess as _sp
    g = lambda *a: _sp.run(["git", *a], cwd=d, capture_output=True, text=True)
    g("init", "-q", "-b", "main"); g("config", "user.email", "t@t.t"); g("config", "user.name", "t")
    P = Path(d)
    (P / "README.md").write_text("init\n", encoding="utf-8")
    (P / ".lumos").mkdir()
    cfg = config if config is not None else {"test_profile": "python", "test": {"method_regex": "(?m)^def (test_[A-Za-z0-9_]+)\\s*\\(", "run_cmd": "true"}}
    (P / ".lumos" / "config.json").write_text(_j.dumps(cfg), encoding="utf-8")
    (P / "tests").mkdir()
    (P / "tests" / "test_flow.py").write_text("def test_scope_cancel():\n    assert True\n", encoding="utf-8")
    (P / "docs" / "x-knowledge" / "Issues").mkdir(parents=True)
    if with_issue:
        (P / "docs" / "x-knowledge" / "Issues" / "待補協程scope.md").write_text(
            "---\ntype: issue\nstatus: open\ncreated: 2026-09-09\nsummary: |-\n  KEY:x\n---\n# 待補\n", encoding="utf-8")
        (P / "docs" / "x-knowledge" / "Issues" / "已結案.md").write_text(
            "---\ntype: issue\nstatus: resolved\ncreated: 2026-09-09\nsummary: |-\n  KEY:x\n---\n# 已結案\n", encoding="utf-8")
    g("add", "-A"); g("commit", "-qm", "init")
    g("checkout", "-q", "-b", "feat/disp")
    (P / "app").mkdir()
    body = kt_body if kt_body is not None else (
        "class VM : ViewModel() {\n"
        "    // TODO remove GlobalScope later\n"
        "    fun load() { viewModelScope.launch { repo.fetch() } }\n"
        "}\n")
    (P / "app" / "Screen.kt").write_text(body, encoding="utf-8")
    g("add", "-A"); g("commit", "-qm", "kt change")
    return _sp.run(["git", "rev-parse", "HEAD"], cwd=d, capture_output=True, text=True).stdout.strip()


def _disp_run(args, cwd=None):
    import subprocess as _sp
    return _sp.run([sys.executable, GRAPHCTL, *args], capture_output=True, text=True, cwd=cwd)


def _disp_run_inproc(args):
    """同 _disp_run,但在測試程序裡跑:每開一次 lumos 程序,光編譯十一萬行主程式就要好幾秒,而 code-loop check 自己還會再開兩次 lumos pitfalls,
    那兩次也導到程序內跑。給一支裡要跑二十幾次的測試用;真的開程序的那條路由 t_codeloop_check_dispositions_gate 的第一個案例與另一支的最後一個案例驗。"""
    from unittest import mock as _mock
    real = subprocess.run
    me = Path(GRAPHCTL).resolve()

    def run(argv, *a, **kw):
        if isinstance(argv, list) and argv[:1] == [sys.executable] and argv[2:3] == ["pitfalls"] and Path(argv[1]).resolve() == me:
            return run_inproc(*argv[2:], cwd=kw.get("cwd"))
        return real(argv, *a, **kw)
    with _mock.patch.object(subprocess, "run", run):
        return run_inproc(*args)


def t_stack_questions_kotlin_spring_triggers():
    """[後端工程提問與證據擴充 S4] Kotlin 寫 Spring 後端時,交易/資料存取與外呼的寫法要觸發 kt 的後端題;
    只出現 Android 寫法(Room 的 @Entity/@Query("SELECT…")、Retrofit、Compose)不觸發新加的兩題。翻紅釘:拿掉這兩題 → ①② 翻紅。"""
    m = _load_lumos_inproc()
    def hits(lines):
        app, meta = m._stack_applicability({"kt": lines}, 300)
        return {x["id"] for x in meta.get("kt", []) if x["applicable"]}
    spring_data = ['@Transactional', 'fun place(cmd: PlaceOrder) {', 'interface OrderRepo : JpaRepository<Order, Long>',
                   'jdbcTemplate.update("update stock set qty = qty - 1 where id = ?", id)']
    check("① Spring 交易與資料存取寫法觸發 kt-springdata", "kt-springdata" in hits(spring_data), str(hits(spring_data)))
    spring_ext = ['val body = webClient.get().uri("/stock").retrieve()', 'private val rest = RestTemplate()']
    check("② Spring 外呼寫法觸發 kt-springhttp", "kt-springhttp" in hits(spring_ext), str(hits(spring_ext)))
    android = ['@Entity(tableName = "orders")', '@Query("SELECT * FROM orders")', 'val api = Retrofit.Builder().build()',
               '@Composable fun Screen() {}']
    h = hits(android)
    check("③ Android 寫法不觸發新加的兩題", "kt-springdata" not in h and "kt-springhttp" not in h, str(h))
    big = hits(["val x = 1"] * 400)
    check("④ 超過行數門檻也不因門檻而亮(shape_only)", "kt-springdata" not in big and "kt-springhttp" not in big and "kt-coroutines" in big, str(big))
    # 代碼審 r1 邊界席、通才席:Android 自訂類名與通用字誤觸發、Spring 的其他寫法漏觸發
    for line in ('class AppWebClient : WebViewClient() {', 'class RestClient(private val api: Api) {', 'val c = MyRestClient()',
                 'val webClient = MyWebViewClient()', 'val c: DatabaseClient = get()', '@Lock("x") fun f() {}'):
        h = hits([line])
        check(f"⑤ Android 自訂寫法不觸發:{line}", "kt-springdata" not in h and "kt-springhttp" not in h, str(h))
    for line, qid in (('@get:Transactional', "kt-springdata"), ('val rows = jdbcClient.sql("select 1").query()', "kt-springdata"),
                      ('private val jdbc: JdbcClient', "kt-springdata"), ('private val mongo: MongoTemplate', "kt-springdata"),
                      ('@Lock(LockModeType.PESSIMISTIC_WRITE)', "kt-springdata"), ('val db = DatabaseClient.create(factory)', "kt-springdata"),
                      ('val client = RestClient.builder().build()', "kt-springhttp"), ('@HttpExchange("/stock")', "kt-springhttp"),
                      ('private val webClient: WebClient', "kt-springhttp"), ('import org.springframework.web.client.RestClient', "kt-springhttp")):
        check(f"⑥ Spring 寫法要觸發 {qid}:{line}", qid in hits([line]), str(hits([line])))
    # 代碼審 r2 邊界席、正確性席:diff 常常只改呼叫行、宣告不在 diff 裡;小寫變數的 Spring 用戶端呼叫要亮(② 原本靠同一份裡的 RestTemplate() 才綠)
    for line, qid in (('val body = webClient.get().uri("/stock").retrieve()', "kt-springhttp"),
                      ('val r = restTemplate.exchange(url, HttpMethod.POST, entity, String::class.java)', "kt-springhttp"),
                      ('val res = restClient.get().uri("/x").retrieve().body<String>()', "kt-springhttp"),
                      ('restTemplate.getForObject(url, String::class.java)', "kt-springhttp"),
                      ('val rows = databaseClient.sql("select * from t").fetch().all()', "kt-springdata"),
                      # 代碼審 r3 通才席:變數名帶前綴、this. 開頭、安全呼叫、清單外的方法
                      ('val r = paymentWebClient.get().uri("/x").retrieve()', "kt-springhttp"),
                      ('stockRestTemplate.exchange(url, HttpMethod.GET, null, String::class.java)', "kt-springhttp"),
                      ('this.restTemplate.postForLocation(url, body)', "kt-springhttp"),
                      ('restTemplate?.exchange(url, HttpMethod.GET, null, String::class.java)', "kt-springhttp"),
                      ('orderDatabaseClient.sql("select 1").fetch().all()', "kt-springdata")):
        check(f"⑦ 只有呼叫行也要觸發 {qid}:{line}", qid in hits([line]), str(hits([line])))
    for line in ('webView.webViewClient = MyWebViewClient()', 'webClient.onPageFinished(view, url)', 'val webClient = AppWebClient()'):
        h = hits([line])
        check(f"⑧ Android WebView 寫法不觸發:{line}", "kt-springhttp" not in h, str(h))


def t_stack_question_triggers():
    """[表態閘 S2]每題有唯一 id 與非空 when、id 集合釘住(改 id=刻意動作,r3 正確性席 C1);
    比對對增行與刪行、剝字串、跳註解行;stack_questions 語意不變、另有 applicable/meta;依賴有 vue 的前端 .ts 歸 vue
    (只有 react 家族的歸 react,見 t_react_stack_key_from_package_json)。
    翻紅釘:拔掉 _stack_norm_line 的註解跳過 → ③翻紅;把 changed_lines 只收 + 行 → ⑥「純刪除 diff 也觸發」翻紅(r1 合約測試席 f5 訂正編號)。"""
    import json as _j
    m = _load_lumos_inproc()
    ids = [s["id"] for v in m._STACK_QUESTION_SPECS.values() for s in v]
    check("①每題 id 唯一且 when 非空(regex 已在載入時編譯)", len(ids) == len(set(ids)) and all(s["when"] for v in m._STACK_QUESTION_SPECS.values() for s in v), str(ids))
    check("①id 集合釘住(改 id 要來改這條測試——改語意才換 id 的紀律靠這裡逼)",
          set(ids) == {"kt-compose", "kt-coroutines", "kt-dispatchers", "kt-flow", "kt-collections", "kt-leaks", "kt-startup",
                       "kt-springdata", "kt-springhttp",   # 2026-10-12 Kotlin 寫 Spring 後端(後端工程提問與證據擴充 S4)
                       "kt-situation",   # 2026-11-06 Android 寫法情境題(Android寫法語意情境表態與盲判_計劃 範圍 2)
                       "cs-async", "cs-data", "cs-cache", "cs-linq", "cs-connection",
                       "cs-dedupe", "cs-compensate", "cs-comprerun", "cs-timeoutdone",   # 2026-12-13 Projects/CSharp流程證據門檻_計劃
                       "cs-ledger", "cs-recon",   # 2026-12-14 Projects/CSharp對帳不變量範本_計劃
                       "vue-parallel", "vue-lcp", "vue-bundle", "vue-watch", "vue-reactive",
                       # 2026-10-15 React 補棧(Projects/前端框架從vue分出_計劃 d1)
                       "react-effect", "react-race", "react-render", "react-key", "react-strict", "react-bundle", "react-parallel",
                       "sql-nplus1", "sql-index", "sql-transaction", "sql-sargable",
                       "swift-main", "swift-swiftui", "swift-leaks", "swift-startup", "swift-concurrency", "swift-energy",
                       "node-eventloop", "node-parallel", "node-data", "node-external", "node-memory",
                       "py-eventloop", "py-parallel", "py-external", "py-memory", "py-hotpath",
                       "java-concurrency", "java-resources", "java-data", "java-external", "java-memory",
                       "java-collections", "java-android",
                       "dart-build", "dart-list", "dart-dispose", "dart-async", "dart-isolate", "dart-platform",
                       # 外部回應碼(2026-10-03 Projects/外部回應碼語意要有出處_計劃):sql 以外八棧各一題
                       "kt-extcode", "cs-extcode", "vue-extcode", "react-extcode", "swift-extcode", "node-extcode", "py-extcode",
                       "java-extcode", "dart-extcode",
                       # 本機基礎設施腳本(2026-10-15 Projects/前端知識與風險詞_計劃 做法 6)
                       "infra-shared", "infra-timeout", "infra-signal", "infra-pid", "infra-path", "infra-portable"}, str(sorted(ids)))
    # [外部回應碼 S5]命中樣本亮 extcode、不命中不亮;超過行數門檻不因門檻而亮;不進舊語意整組清單
    _xa, _xm = m._stack_applicability({"py": ['if resp_code == "2000":']}, 300)
    _xb, _xmb = m._stack_applicability({"py": ['if year == "2026":']}, 300)
    _xc, _xmc = m._stack_applicability({"kt": ["val x = 1"] * 400}, 300)
    _g = lambda mm, stk: {r["id"] for r in mm.get(stk, []) if r["applicable"]}
    check("S5 命中樣本亮 py-extcode、不命中樣本不亮", "py-extcode" in _g(_xm, "py") and "py-extcode" not in _g(_xmb, "py"), f"{_g(_xm,'py')} {_g(_xmb,'py')}")
    check("S5 超過行數門檻:其他題全表適用,kt-extcode 不因門檻而亮", "kt-extcode" not in _g(_xmc, "kt") and "kt-coroutines" in _g(_xmc, "kt"), str(_g(_xmc, "kt")))
    check("S5 extcode 不進舊語意整組清單(_STACK_PERF_QUESTIONS)", all(m._EXTCODE_Q not in v for v in m._STACK_PERF_QUESTIONS.values()), "")
    import re as _re
    check("①id 格式 ^[a-z]+-[a-z0-9]+$(r3 邊界席 B10)", all(_re.fullmatch(r"[a-z]+-[a-z0-9]+", i) for i in ids), str([i for i in ids if not _re.fullmatch(r"[a-z]+-[a-z0-9]+", i)]))
    app, meta = m._stack_applicability({"kt": ["    fun load() { viewModelScope.launch { repo.fetch() } }"]}, 300)
    got = {r["id"] for r in meta["kt"] if r["applicable"]}
    check("②命中樣本:viewModelScope.launch → kt-coroutines 適用、kt-compose 不適用", "kt-coroutines" in got and "kt-compose" not in got, str(got))
    app2, meta2 = m._stack_applicability({"kt": ["    // TODO remove GlobalScope later", "    val s = \"GlobalScope\""]}, 300)
    check("③註解行與字串字面裡的觸發詞不算", not app2, str(app2))
    app_ic, _ = m._stack_applicability({"kt": ["val n = 1 // TODO GlobalScope 之後拿掉", "val s = 2 /* viewModelScope.launch */"]}, 300)
    check("③行尾註解裡的觸發詞也不算(r1 外家備援席 f2)", not app_ic, str(app_ic))
    # 五棧各一題命中/不命中(r1 合約測試席 f4:原本只有 kt 有直接樣本)
    _samples = {"cs": ("cs-async", "var x = await svc.GetAsync(ct);", "var y = svc.Get();"),
                "sql": ("sql-index", "SELECT id FROM t WHERE a = 1", "INSERT INTO t VALUES (1)"),
                "swift": ("swift-swiftui", "struct V: View { var body: some View { Text(\"x\") } }", "let n = 3"),
                "node": ("node-parallel", "const r = await Promise.all(items.map(fetchOne))", "const r = items.map(f)"),
                "vue": ("vue-lcp", "<img src=\"a.png\" loading=\"lazy\">", "<div class=\"x\"></div>"),
                "py": ("py-parallel", "results = await asyncio.gather(*tasks)", "total = price * qty"),
                "java": ("java-concurrency", "CompletableFuture.allOf(a, b).join();", "int total = price * qty;"),
                "dart": ("dart-async", "final res = await http.get(uri);", "final total = price * qty;")}
    for _stk, (_qid, _hit, _miss) in _samples.items():
        _a1, _m1 = m._stack_applicability({_stk: [_hit]}, 300)
        _a2, _m2 = m._stack_applicability({_stk: [_miss]}, 300)
        _got1 = {r["id"] for r in _m1[_stk] if r["applicable"]}
        _got2 = {r["id"] for r in _m2[_stk] if r["applicable"]}
        check(f"③{_stk}:命中樣本觸發 {_qid}、不命中樣本零觸發", _qid in _got1 and not _got2, f"hit={_got1} miss={_got2}")
    # 反面詞(2026-09-09 Enzo:用爛的方法寫同一個功能要亮同一題,不能不亮):各棧舊法樣本亮的是「同一題」,乾淨舊法樣本零觸發
    _legacy = {
        "kt": [("kt-coroutines", "Thread { Thread.sleep(500) }.start()"), ("kt-compose", "val v = findViewById<TextView>(R.id.t)"), (None, "val n = list.size")],
        "cs": [("cs-async", "Thread.Sleep(1000);"), ("cs-data", 'using var cmd = new SqlCommand("SELECT * FROM t", conn);'), ("cs-connection", "conn.Open();"), (None, "var x = 1;")],
        "vue": [("vue-parallel", "this.$http.get('/api/list')"), ("vue-reactive", "data() { return { list: [] } }"), (None, "const a = 1")],
        "sql": [("sql-nplus1", "DECLARE c CURSOR FOR SELECT id FROM t"), ("sql-sargable", "WHERE YEAR(created_at) = 2026"), (None, "INSERT INTO t VALUES (1)")],
        "swift": [("swift-main", "DispatchQueue.global().async { load() }"), ("swift-swiftui", "func tableView(_ t: UITableView, cellForRowAt i: IndexPath) -> UITableViewCell {"), (None, "let n = 3")],
        "node": [("node-eventloop", "const cp = require('child_process')"), ("node-data", 'db.query("SELECT * FROM t", cb)'), (None, "const r = items.map(f)")],
        "py": [("py-eventloop", "time.sleep(1)"), ("py-external", "resp = urllib.request.urlopen(url)"),
               ("py-memory", "rows = cur.fetchall()"), ("py-hotpath", "for i in range(len(rows)):"),
               ("py-parallel", "t = threading.Thread(target=worker)"), (None, "total = price * qty")],
        # Dart(2026-09-13 補棧):舊法=不用 async/await 改寫成 .then 鏈、清單直接塞 children
        "dart": [("dart-async", "fetch().then((v) => cache = v);"),
                 ("dart-list", "ListView(children: items.map(row).toList())"),
                 ("dart-isolate", "final items = jsonDecode(body) as List;"),
                 (None, "final total = price * qty;")],
    }
    # 看字串只限 when_raw 那幾條(code-反面詞 r1 單席 f1):log/錯誤訊息裡的關鍵字不能變假命中;SQL 字串要長得像 SQL
    for _stk, _line, _bad in [("cs", 'logger.LogError("SELECT query failed, retrying");', "cs-data"),
                              ("node", 'console.log("remember to call JSON.parse on the config")', "node-eventloop"),
                              ("node", 'throw new Error("db.query failed, check createPool settings")', "node-data"),
                              ("swift", "override func viewDidLoad() { super.viewDidLoad() }", "swift-swiftui"),
                              ("cs", "response.Body.Open();", "cs-connection"),
                              ("sql", "SELECT dbo.fn_TotalTrim(name) FROM Users", "sql-sargable"),
                              ("py", 'log.error("time.sleep failed, requests.get timed out")', "py-eventloop"),
                              ("py", "raise ValueError('call fetchall() first')", "py-memory")]:
        _a, _m = m._stack_applicability({_stk: [_line]}, 300)
        _got = {r["id"] for r in _m[_stk] if r["applicable"]}
        check(f"③假命中不回來:{_line[:34]} 不亮 {_bad}", _bad not in _got, str(_got))
    for _stk, rows_ in _legacy.items():
        for _qid, _line in rows_:
            _a, _m = m._stack_applicability({_stk: [_line]}, 300)
            _got = {r["id"] for r in _m[_stk] if r["applicable"]}
            if _qid is None:
                check(f"③{_stk} 乾淨舊法樣本零觸發:{_line[:30]}", not _got, str(_got))
            else:
                check(f"③{_stk} 舊法樣本亮同一題 {_qid}:{_line[:30]}", _qid in _got, str(_got))
    app3, meta3 = m._stack_applicability({"kt": ["x"] * 301}, 300)
    check("④超過門檻全表適用且 triggered_by 註明", len(app3["kt"]) == 7 and meta3["kt"][0]["triggered_by"] == ["行數>300"], str(meta3["kt"][0]))
    with tempfile.TemporaryDirectory() as d:
        _disp_repo(d)
        r = _disp_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--json", "--repo", d])
        data = _j.loads([l for l in r.stdout.splitlines() if l.startswith("{")][0])
        check("⑤stack_questions 語意不變(kt 整組 7 題;Spring 後端兩題是 shape_only 不進整組清單)", len(data["stack_questions"]["kt"]) == 7, str(data.get("stack_questions")))
        check("⑤applicable 只列命中題、meta 列全表", data["stack_questions_applicable"] == {"kt": [m._STACK_QUESTION_SPECS["kt"][1]["q"]]} and len(data["stack_questions_meta"]["kt"]) == 11, str(data.get("stack_questions_applicable")))   # meta 列全表:kt 七題+Spring 後端兩題+extcode+情境題
        # 刪行也算:拿掉 viewModelScope 那行 → kt-coroutines 仍適用
        P = Path(d); (P / "app" / "Screen.kt").write_text("class VM : ViewModel() {\n}\n", encoding="utf-8")
        import subprocess as _sp
        _sp.run(["git", "commit", "-qam", "remove launch"], cwd=d)
        r2 = _disp_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--json", "--repo", d])
        data2 = _j.loads([l for l in r2.stdout.splitlines() if l.startswith("{")][0])
        check("⑥純刪除 diff 也觸發(拿掉 viewModelScope.launch → kt-coroutines 適用)", "kt" in data2["stack_questions_applicable"], str(data2.get("stack_questions_applicable")))
    with tempfile.TemporaryDirectory() as d:
        import subprocess as _sp
        g = lambda *a: _sp.run(["git", *a], cwd=d, capture_output=True, text=True)
        g("init", "-q", "-b", "main"); g("config", "user.email", "t@t.t"); g("config", "user.name", "t")
        (Path(d) / "package.json").write_text('{"dependencies": {"vue": "^3"}}', encoding="utf-8")
        (Path(d) / "a.txt").write_text("x\n", encoding="utf-8"); g("add", "-A"); g("commit", "-qm", "init")
        (Path(d) / "store.ts").write_text("export const s = ref({}); watch(s, () => {})\n", encoding="utf-8"); g("add", "-A"); g("commit", "-qm", "ts")
        r3 = _disp_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--json", "--repo", d])
        data3 = _j.loads([l for l in r3.stdout.splitlines() if l.startswith("{")][0])
        check("⑦前端 .ts 歸 vue 棧且 watch/ref 觸發", "vue" in data3["stack_questions_applicable"], str(data3.get("stack_questions_applicable")))


def t_dispositions_template():
    """[表態閘 S1]樣板:適用題留空、未觸發題自動 na(auto+觸發清單)、含 id 與原文;零命中與 gate=off 印 {};
    --carry 帶舊答案;門檻不合法用預設並印一行。翻紅釘:拔掉 auto 欄 → ②翻紅。"""
    import json as _j
    with tempfile.TemporaryDirectory() as d:
        _disp_repo(d)
        r = _disp_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--dispositions-template", "--repo", d])
        tpl = _j.loads(r.stdout)
        check("①適用題 status 留空、帶原文", tpl["kt-coroutines"]["status"] == "" and tpl["kt-coroutines"]["question"], str(tpl.get("kt-coroutines")))
        check("②未觸發題自動 na 且 auto:true、reason 帶觸發清單", tpl["kt-compose"]["status"] == "na" and tpl["kt-compose"]["auto"] is True and tpl["kt-compose"]["reason"].startswith("未觸發:"), str(tpl.get("kt-compose")))
        check("③stderr 講要答幾題", "要答的題 1 題" in r.stderr, r.stderr[-200:])
        # 寫一份表態,再 --carry
        tpl["kt-coroutines"] = {"status": "na", "question": tpl["kt-coroutines"]["question"], "reason": "這段只是把既有呼叫搬進協程,沒有新的並行點"}
        f = Path(d) / "disp.json"; f.write_text(_j.dumps(tpl, ensure_ascii=False), encoding="utf-8")
        w = _disp_run(["code-loop", "dispositions", str(f), "--repo", d])
        check("④寫入 rc0", w.returncode == 0, w.stdout + w.stderr)
        r2 = _disp_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--dispositions-template", "--carry", "--repo", d])
        tpl2 = _j.loads(r2.stdout)
        check("⑤--carry 帶回舊答案並標 carried", tpl2["kt-coroutines"]["status"] == "na" and tpl2["kt-coroutines"].get("carried") is True, str(tpl2.get("kt-coroutines")))
    with tempfile.TemporaryDirectory() as d:
        _disp_repo(d, kt_body="class VM : ViewModel() {\n}\n")   # 沒有觸發
        r = _disp_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--dispositions-template", "--repo", d])
        check("⑥零命中印 {} 並在 stderr 講一句", r.stdout.strip() == "{}" and "沒有要答" in r.stderr, r.stdout + r.stderr)
    with tempfile.TemporaryDirectory() as d:
        _disp_repo(d, config={"stack_questions": {"gate": "off"}})
        r = _disp_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--dispositions-template", "--repo", d])
        check("⑦gate=off 印 {}", r.stdout.strip() == "{}" and "off" in r.stderr, r.stdout + r.stderr)
    with tempfile.TemporaryDirectory() as d:
        _disp_repo(d, config={"stack_questions": {"ask_all_over_lines": "300", "gate": "sometimes"}})
        r = _disp_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--json", "--repo", d])
        check("⑧門檻/gate 值不合法 → 用預設並印一行", "ask_all_over_lines" in r.stderr and "gate" in r.stderr and r.returncode == 0, r.stderr[-300:])


def t_codeloop_dispositions_write():
    """[表態閘 S4]形狀壞 rc2 不寫並講原因;好 → 寫治理帳(帶 branch/head_sha/commit/ts),不寫本機標記檔(代碼審 code-android情境題盲判 r2 乙);沒 docs/ 明講。
    翻紅釘:把 _dispositions_validate 的 status 檢查拔掉 → ①翻紅。"""
    import json as _j
    m = _load_lumos_inproc()
    with tempfile.TemporaryDirectory() as d:
        sha = _disp_repo(d)
        P = Path(d); f = P / "disp.json"
        q = "x"
        bad_cases = [
            ("status 大寫", {"kt-coroutines": {"status": "Satisfied", "question": q, "evidence": "app/Screen.kt:3"}}, "只認小寫"),
            ("satisfied 缺 evidence", {"kt-coroutines": {"status": "satisfied", "question": q}}, "evidence"),
            ("na 理由太短", {"kt-coroutines": {"status": "na", "question": q, "reason": "不需要。"}}, "太短"),
            ("英文短理由加句號繞不過", {"kt-coroutines": {"status": "na", "question": q, "reason": "not needed here。"}}, "太短"),
            ("todo 缺 issue", {"kt-coroutines": {"status": "todo", "question": q, "reason": "之後另開一題把 scope 生命週期補齊"}}, "issue"),
            ("未知 id", {"kt-nope": {"status": "na", "question": q, "reason": "這段只是把既有呼叫搬進協程沒有新並行"}}, "不是題目表裡的 id"),
            ("evidence 帶 ..", {"kt-coroutines": {"status": "satisfied", "question": q, "evidence": "../x.kt:1"}}, "切不開"),
            ("legacy 帶平台前綴", {"kt-coroutines": {"status": "satisfied", "question": q, "evidence": "test:app:test_scope_cancel"}}, "沒開多平台"),
        ]
        for label, doc, expect in bad_cases:
            f.write_text(_j.dumps(doc, ensure_ascii=False), encoding="utf-8")
            r = _disp_run(["code-loop", "dispositions", str(f), "--repo", d])
            check(f"①{label} → rc2 且講原因", r.returncode == 2 and expect in r.stderr, f"rc={r.returncode} {r.stderr[-300:]}")
        check("①壞形狀一個都沒寫 marker", not (P / "governance" / "code-loop").exists(), "")
        good = {"kt-coroutines": {"status": "satisfied", "question": q, "evidence": "test:test_scope_cancel"},
                "kt-compose": {"status": "na", "question": q, "auto": True, "reason": "未觸發:x"}}
        f.write_text(_j.dumps(good, ensure_ascii=False), encoding="utf-8")
        r = _disp_run(["code-loop", "dispositions", str(f), "--repo", d])
        check("②合法 → rc0", r.returncode == 0, r.stdout + r.stderr)
        check("②不寫本機標記檔(表態只記治理帳,代碼審 code-android情境題盲判 r2 乙)", not (P / "governance" / "code-loop").exists(), "")
        rec = m._codeloop_read_dispositions(d, "feat/disp")
        check("②讀回來帶 head_sha/branch/ts", rec and rec["head_sha"] == sha and rec["branch"] == "feat/disp" and rec["ts"], str(rec)[:200])
        lines = [_j.loads(l) for l in (P / "docs" / ".governance-log.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        ev = [e for e in lines if e.get("kind") == "dispositions"]
        check("②治理帳事件帶 branch/head_sha/commit/dispositions", ev and ev[-1]["branch"] == "feat/disp" and ev[-1]["head_sha"] == sha and ev[-1]["commit"] == sha[:7] and "kt-coroutines" in ev[-1]["dispositions"], str(ev[-1:])[:300])
    with tempfile.TemporaryDirectory() as d:
        import shutil
        _disp_repo(d); shutil.rmtree(Path(d) / "docs")
        f = Path(d) / "disp.json"; f.write_text(_j.dumps({"kt-coroutines": {"status": "na", "question": "x", "reason": "這段只是把既有呼叫搬進協程沒有新並行"}}, ensure_ascii=False), encoding="utf-8")
        r = _disp_run(["code-loop", "dispositions", str(f), "--repo", d])
        check("③沒有 docs/ → rc2 明講治理帳寫不進去", r.returncode == 2 and "docs/" in r.stderr, r.stderr[-200:])


def t_codeloop_dispositions_r1_folds():
    """[代碼審 code-表態閘 r1 折入]①evidence 行號 10-5 / 0 寫側 rc2(邊界席 f1);_validate_repo_ref 對 10-5、5-0 回 line_out_of_range 不炸;
    ②合法 JSON 但 platforms 語意壞:dispositions rc2 講設定檔(正確性席 f2)、check 對 test: 證據 BLOCKED 不 fail-open(正確性席 f1);
    ③單次 git 卡住超過 LUMOS_DISP_GIT_TIMEOUT → 該題「無法驗證」BLOCKED,不放行(併發席 f2);④marker JSON 壞掉退治理帳(併發席 f4);
    ⑤gate=high-only 且 tier standard 樣板印 {}(正確性席 f6);⑥同一顆 sha 表態兩次 gov --stats 各算各的(併發席 f3/合約測試席 f1);
    ⑦鏡頭遇到缺 issue 的 todo 不炸(正確性席 f3)。"""
    import json as _j, os as _os, shutil, stat as _stat, subprocess as _sp
    q = "x"
    m = _load_lumos_inproc()
    with tempfile.TemporaryDirectory() as d:
        sha = _disp_repo(d)
        f = Path(d) / "disp.json"
        for bad in ("app/Screen.kt:10-5", "app/Screen.kt:0"):
            f.write_text(_j.dumps({"kt-coroutines": {"status": "satisfied", "question": q, "evidence": bad}}), encoding="utf-8")
            r = _disp_run(["code-loop", "dispositions", str(f), "--repo", d])
            check(f"①{bad} 寫側 rc2", r.returncode == 2 and "行號" in r.stderr, r.stderr[-200:])
        (Path(d) / "five.txt").write_text("1\n2\n3\n4\n5\n", encoding="utf-8")
        _sp.run(["git", "add", "-A"], cwd=d); _sp.run(["git", "commit", "-qm", "five"], cwd=d)
        h = _sp.run(["git", "rev-parse", "HEAD"], cwd=d, capture_output=True, text=True).stdout.strip()
        check("①_validate_repo_ref 10-5 → line_out_of_range(不 IndexError)", m._validate_repo_ref(Path(d), "five.txt", "10-5", at_sha=h)[0] == "line_out_of_range", "")
        check("①_validate_repo_ref 5-0 → line_out_of_range(不負索引繞回)", m._validate_repo_ref(Path(d), "five.txt", "5-0", at_sha=h)[0] == "line_out_of_range" and m._validate_repo_ref(Path(d), "five.txt", "5-0")[0] == "line_out_of_range", "")
        check("①_validate_repo_ref 2-4 仍 ok", m._validate_repo_ref(Path(d), "five.txt", "2-4", at_sha=h)[0] == "ok", "")
    with tempfile.TemporaryDirectory() as d:
        sha = _disp_repo(d)
        f = Path(d) / "disp.json"; f.write_text(_j.dumps({"kt-coroutines": {"status": "satisfied", "question": q, "evidence": "test:test_scope_cancel"}}), encoding="utf-8")
        w = _disp_run(["code-loop", "dispositions", str(f), "--repo", d]); check("②前置:合法設定下表態寫入", w.returncode == 0, w.stderr[-200:])
        bad_cfg = {"platforms": {"a": {"profile": "python", "root": "."}, "b": {"profile": "python", "root": "."}}}   # 兩個平台沒 default_platform
        (Path(d) / ".lumos" / "config.json").write_text(_j.dumps(bad_cfg), encoding="utf-8")
        r = _disp_run(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "feat/disp", "--json", "--repo", d])
        v = _j.loads(r.stdout.strip().splitlines()[-1])
        check("②platforms 語意壞 → check BLOCKED 講 platforms 不合法(不 fail-open)", r.returncode == 1 and v.get("reason_kind") == "dispositions" and "platforms" in " ".join(v["dispositions"]["problems"]), r.stdout[-400:])
        w2 = _disp_run(["code-loop", "dispositions", str(f), "--repo", d])
        check("②platforms 語意壞 → dispositions rc2 講設定檔(不 traceback)", w2.returncode == 2 and "platforms" in w2.stderr and "Traceback" not in w2.stderr, w2.stderr[-300:])
    with tempfile.TemporaryDirectory() as d:
        sha = _disp_repo(d)
        f = Path(d) / "disp.json"; f.write_text(_j.dumps({"kt-coroutines": {"status": "satisfied", "question": q, "evidence": "app/Screen.kt:3"}}), encoding="utf-8")
        _disp_run(["code-loop", "dispositions", str(f), "--repo", d])
        bindir = Path(d) / "fakebin"; bindir.mkdir()
        real_git = shutil.which("git")
        (bindir / "git").write_text(f"#!/bin/sh\nif [ \"$1\" = show ]; then sleep 2; fi\nexec {real_git} \"$@\"\n", encoding="utf-8")
        _os.chmod(bindir / "git", 0o755)
        env = dict(_os.environ); env["PATH"] = str(bindir) + _os.pathsep + env["PATH"]; env["LUMOS_DISP_GIT_TIMEOUT"] = "0.3"
        r = _sp.run([sys.executable, GRAPHCTL, "code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "feat/disp", "--json", "--repo", d], capture_output=True, text=True, env=env)
        v = _j.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {}
        check("③git show 卡住超過上限 → 該題無法驗證、BLOCKED 不放行", r.returncode == 1 and v.get("reason_kind") == "dispositions" and "無法驗證" in " ".join(v["dispositions"]["problems"]), r.stdout[-400:] + r.stderr[-200:])
        # ④ 本機留著壞掉的舊標記檔也不影響:表態只從治理帳讀(代碼審 code-android情境題盲判 r2 乙)
        mp = Path(d) / "governance" / "code-loop" / "feat__disp.dispositions.json"
        mp.parent.mkdir(parents=True, exist_ok=True)
        mp.write_text("{ broken", encoding="utf-8")
        r = _disp_run(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "feat/disp", "--json", "--repo", d])
        check("④本機舊標記檔壞掉 → 照治理帳讀到合法表態 → 放行", r.returncode == 0, r.stdout[-300:] + r.stderr[-200:])
    with tempfile.TemporaryDirectory() as d:
        _disp_repo(d, config={"stack_questions": {"gate": "high-only"}})
        r = _disp_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--dispositions-template", "--repo", d])
        check("⑤gate=high-only 且 tier standard → 樣板印 {} 並說明", r.stdout.strip() == "{}" and "high-only" in r.stderr, r.stdout + r.stderr[-200:])
    with tempfile.TemporaryDirectory() as d:
        sha = _disp_repo(d)
        (Path(d) / "docs" / "x-knowledge" / "MOC").mkdir(parents=True, exist_ok=True)
        (Path(d) / "docs" / "x-knowledge" / "MOC" / "index.md").write_text("---\ntype: moc\n---\n# i\n", encoding="utf-8")
        f = Path(d) / "disp.json"
        f.write_text(_j.dumps({"kt-coroutines": {"status": "satisfied", "question": q, "evidence": "app/Screen.kt:3"}}), encoding="utf-8")
        _disp_run(["code-loop", "dispositions", str(f), "--repo", d])
        f.write_text(_j.dumps({"kt-coroutines": {"status": "na", "question": q, "reason": "這次只改字串資源沒碰協程呼叫"}}), encoding="utf-8")
        _disp_run(["code-loop", "dispositions", str(f), "--repo", d])
        evs = [_j.loads(l) for l in (Path(d) / "docs" / ".governance-log.jsonl").read_text(encoding="utf-8").splitlines() if '"dispositions"' in l]
        check("⑥同 sha 兩筆事件 ts 相同但 written_at 不同", len(evs) == 2 and evs[0]["ts"] == evs[1]["ts"] and evs[0]["written_at"] != evs[1]["written_at"], str([(e.get("ts"), e.get("written_at")) for e in evs]))
        r = run(Path(d) / "docs" / "x-knowledge", "gov", "--since", "9999", "--stats", expect_rc=0)
        check("⑥gov --stats 兩筆各算(做到了 1、不適用 1),不折成一筆", "kt-coroutines:做到了 1、不適用 1" in r.stdout, r.stdout[-800:])
        # ⑦ 鏡頭:缺 issue 的 todo(治理帳重建來的不重驗形狀)不炸
        mp = Path(d) / "governance" / "code-loop" / "feat-disp.dispositions.json"
        mp.parent.mkdir(parents=True, exist_ok=True)
        mp.write_text(_j.dumps({"head_sha": sha, "branch": "feat/disp", "ts": "t", "dispositions": {"kt-coroutines": {"status": "todo", "question": q, "reason": "r"}}}), encoding="utf-8")
        lines = []
        n = m._lens_dispositions_lines(lines, _j.loads(mp.read_text(encoding="utf-8")))
        check("⑦_lens_dispositions_lines 對缺 issue 的 todo 不炸", n == 1 and any("kt-coroutines todo" in l for l in lines), str(lines))
    with tempfile.TemporaryDirectory() as d:
        # ⑧ 整檔刪除(+++ /dev/null)的刪行也要算(r1 外家 finder f2/否決 f1)
        _disp_repo(d)
        _sp.run(["git", "rm", "-q", "app/Screen.kt"], cwd=d); _sp.run(["git", "commit", "-qm", "delete"], cwd=d)
        r = _disp_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--no-lint", "--json", "--repo", d])
        data = _j.loads([l for l in r.stdout.splitlines() if l.startswith("{")][0])
        check("⑧整檔刪掉含觸發詞的 kt → kt-coroutines 仍適用", "kt-coroutines" in {x["id"] for x in data["stack_questions_meta"].get("kt", []) if x["applicable"]}, str(data.get("stack_questions_applicable")))
    with tempfile.TemporaryDirectory() as d:
        # ⑨ 治理帳裡的 evidence 字串不能冒充已提交的測試(r1 外家 finder f3):未追蹤測試+表態後 commit 治理帳
        sha0 = _disp_repo(d)
        (Path(d) / "tests" / "test_new.py").write_text("def test_untracked():\n    pass\n", encoding="utf-8")
        f = Path(d) / "disp.json"; f.write_text(_j.dumps({"kt-coroutines": {"status": "satisfied", "question": q, "evidence": "test:test_untracked"}}), encoding="utf-8")
        _disp_run(["code-loop", "dispositions", str(f), "--repo", d])
        _sp.run(["git", "add", "docs/.governance-log.jsonl"], cwd=d); _sp.run(["git", "commit", "-qm", "gov"], cwd=d)
        sha1 = _sp.run(["git", "rev-parse", "HEAD"], cwd=d, capture_output=True, text=True).stdout.strip()
        r = _disp_run(["code-loop", "check", "--diff", f"{sha0}~1..{sha1}", "--at-sha", sha1, "--branch", "feat/disp", "--json", "--repo", d])
        v = _j.loads(r.stdout.strip().splitlines()[-1])
        check("⑨樹裡只有治理帳提到那個名字(測試檔未提交)→ 仍 BLOCKED", r.returncode == 1 and v.get("reason_kind") == "dispositions" and "grep 不到" in " ".join(v["dispositions"]["problems"]), r.stdout[-400:])
    with tempfile.TemporaryDirectory() as d:
        # ⑩ checkout 在 main、推的是 feat/disp:表態帶 --at-sha 綁被推的版本(r1 外家 finder f5/否決 f2)
        feat = _disp_repo(d)
        _sp.run(["git", "checkout", "-q", "main"], cwd=d)
        f = Path(d) / "disp.json"; f.write_text(_j.dumps({"kt-coroutines": {"status": "satisfied", "question": q, "evidence": "app/Screen.kt:3"}}), encoding="utf-8")
        w = _disp_run(["code-loop", "dispositions", str(f), "--branch", "feat/disp", "--at-sha", feat, "--repo", d])
        mk = m._codeloop_read_dispositions(d, "feat/disp") or {}
        check("⑩--at-sha 讓表態紀錄綁被推的 sha 不是 checkout HEAD", w.returncode == 0 and mk.get("head_sha") == feat, w.stderr[-200:] + str(mk.get("head_sha")))
        r = _disp_run(["code-loop", "check", "--diff", f"main..{feat}", "--at-sha", feat, "--branch", "feat/disp", "--json", "--repo", d])
        check("⑩check 在 main checkout 下按 feat 的 sha 讀到 → 放行", r.returncode == 0, r.stdout[-300:] + r.stderr[-200:])
        e = _disp_run(["code-loop", "dispositions", str(f), "--at-sha", "deadbeef", "--repo", d])
        check("⑩--at-sha 不存在 → rc2", e.returncode == 2, e.stderr[-200:])
    # ⑪ advisory 旗標對算出 tier=high 的推送無效(r1 外家 finder f4/否決 f3):程序內替身
    from unittest import mock as _mock
    with tempfile.TemporaryDirectory() as d:
        sha = _disp_repo(d)
        R = Path(d)
        real_run = m.subprocess.run if hasattr(m, "subprocess") else __import__("subprocess").run
        import subprocess as _sp2
        def fake_run(argv, *a, **kw):
            if len(argv) > 2 and argv[2] == "pitfalls":
                return _sp2.CompletedProcess(argv, 0, _j.dumps({"tier": "high", "stack_questions_applicable": {}, "stack_questions_meta": {}}), "")
            return real_run(argv, *a, **kw)      # 呼叫替換前存好的那支:呼叫 _sp2.run 會打到替身自己、無限遞迴
        calls = []
        def fake_bt(*a, **kw):
            calls.append(kw.get("advisory")); return {"status": "red", "reason": "模擬:合約測試紅了"}
        g = m._codeloop_guard_verdict.__globals__
        with _mock.patch.object(_sp2, "run", side_effect=fake_run), _mock.patch.dict(g, {"_bound_tests_check": fake_bt, "_codeloop_read": lambda *a: {"status": "passed", "head_sha": sha}, "_gate_failopen": lambda *a: None}):
            v = m._codeloop_guard_verdict(R, diff_range="HEAD~1..HEAD", at_sha=sha, branch="feat/disp", bound_advisory=True)
        check("⑪帶 advisory 但算出 high → 紅測試硬跑一次(advisory=False)並擋", v["blocked"] is True and calls == [True, False], f"blocked={v.get('blocked')} calls={calls} reason={v.get('reason')}")
    # ⑫ 要看字串內容的三題(r1 外家 finder f7)
    a1, m1 = m._stack_applicability({"node": ['socket.on("error", handleError)']}, 300)
    a2, m2 = m._stack_applicability({"sql": ["SELECT 1 FROM t WHERE name LIKE '%foo'"]}, 300)
    a3, m3 = m._stack_applicability({"vue": ['import x from "./local"']}, 300)
    a4, m4 = m._stack_applicability({"vue": ['import x from "lodash"']}, 300)
    ids = lambda mm, k: {r["id"] for r in mm[k] if r["applicable"]}
    check("⑫.on(\"error\") → node-external;LIKE '% → sql-sargable;相對匯入不算 vue-bundle、外部匯入算", "node-external" in ids(m1, "node") and "sql-sargable" in ids(m2, "sql") and "vue-bundle" not in ids(m3, "vue") and "vue-bundle" in ids(m4, "vue"), f"{ids(m1,'node')} {ids(m2,'sql')} {ids(m3,'vue')} {ids(m4,'vue')}")


def _disp_write(d, doc):
    """把一份表態寫成檔、記進去。"""
    import json as _j
    f = Path(d) / "disp.json"
    f.write_text(_j.dumps(doc, ensure_ascii=False), encoding="utf-8")
    return _disp_run_inproc(["code-loop", "dispositions", str(f), "--repo", d])


def t_codeloop_check_dispositions_gate():
    """[表態閘 S5]有適用題(tier standard)不看 tier:缺表態/auto na/證據壞/todo 壞 → BLOCKED 列出;合法 → 放行;工作樹有 WIP 不影響。
    測試名當證據、待辦的 Issue、gate=off、high-only、skip 留痕在 t_codeloop_check_dispositions_evidence_and_modes(一支跑完要一分多鐘,照案例分界拆開)。翻紅釘:拔掉 3.5 步 → ①翻紅。"""
    import json as _j
    import re as _re
    q = "x"
    write_disp = _disp_write
    with tempfile.TemporaryDirectory() as d:
        sha = _disp_repo(d)
        one = ["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "feat/disp", "--json", "--repo", d]
        r = _disp_run(one)          # 這一次真的開程序跑,其餘在測試程序裡跑(見 _disp_run_inproc)
        ri = _disp_run_inproc(one)
        same = lambda x: (x.returncode, _re.sub(r'("\w*secs": )[0-9.]+', r"\1N", x.stdout), x.stderr)     # noqa: E731 — 每次都不同的耗時欄位不比
        check("★前置★ 開程序跑與程序內跑:離開碼、輸出、錯誤輸出都一樣", same(r) == same(ri),
              f"{r.returncode} {r.stdout[-300:]!r} {r.stderr[-300:]!r}\n{ri.returncode} {ri.stdout[-300:]!r} {ri.stderr[-300:]!r}")
        v = _j.loads(r.stdout.strip().splitlines()[-1])
        check("①tier standard 但有適用題且無表態 → BLOCKED(reason_kind=dispositions)", r.returncode == 1 and v.get("reason_kind") == "dispositions" and v["tier"] == "standard", r.stdout[-300:])
        rh = _disp_run_inproc(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "feat/disp", "--repo", d])
        check("①人讀訊息三段式含指令", "表態不完整" in rh.stderr and "--dispositions-template" in rh.stderr and "代碼審" not in rh.stderr, rh.stderr[-500:])
        (Path(d) / "wip.txt").write_text("未提交的東西\n", encoding="utf-8")   # 工作樹髒
        write_disp(d, {"kt-coroutines": {"status": "na", "question": q, "auto": True, "reason": "未觸發:x"}})
        r = _disp_run_inproc(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "feat/disp", "--json", "--repo", d])
        check("②適用題卻 auto na → BLOCKED", r.returncode == 1 and "自動填" in _j.loads(r.stdout.strip().splitlines()[-1])["dispositions"]["problems"][0], r.stdout[-300:])
        write_disp(d, {"kt-coroutines": {"status": "satisfied", "question": q, "evidence": "app/Nope.kt:1"}})
        r = _disp_run_inproc(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "feat/disp", "--json", "--repo", d])
        check("③satisfied 引不存在的檔 → BLOCKED", r.returncode == 1 and "證據對不上" in r.stdout, r.stdout[-300:])
        write_disp(d, {"kt-coroutines": {"status": "satisfied", "question": q, "evidence": "app/Screen.kt:99"}})
        r = _disp_run_inproc(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "feat/disp", "--json", "--repo", d])
        check("③行號超出 → BLOCKED", r.returncode == 1 and "行號" in r.stdout, r.stdout[-300:])
        write_disp(d, {"kt-coroutines": {"status": "satisfied", "question": q, "evidence": "app/Screen.kt:3"}})
        r = _disp_run_inproc(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "feat/disp", "--json", "--repo", d])
        check("④合法 path:line → 放行(工作樹有 WIP 不影響)", r.returncode == 0, r.stdout[-300:] + r.stderr[-300:])


def t_codeloop_check_dispositions_evidence_and_modes():
    """[表態閘 S5 續]測試名當證據要樹裡真的有;待辦要連到還開著的 Issue;gate=off 不擋、high-only 只在 high 擋;skip 留痕一樣要表態。"""
    import json as _j
    q = "x"
    write_disp = _disp_write
    with tempfile.TemporaryDirectory() as d:
        sha = _disp_repo(d)
        (Path(d) / "tests" / "test_new.py").write_text("def test_untracked():\n    pass\n", encoding="utf-8")   # 未追蹤測試
        write_disp(d, {"kt-coroutines": {"status": "satisfied", "question": q, "evidence": "test:test_untracked"}})
        r = _disp_run_inproc(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "feat/disp", "--json", "--repo", d])
        check("⑤未追蹤的測試當證據 → BLOCKED(樹裡 grep 不到)", r.returncode == 1 and "grep 不到" in r.stdout, r.stdout[-300:])
        write_disp(d, {"kt-coroutines": {"status": "satisfied", "question": q, "evidence": "test:test_scope_cancel"}})
        r = _disp_run_inproc(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "feat/disp", "--json", "--repo", d])
        check("⑤已提交的測試名 → 放行", r.returncode == 0, r.stdout[-300:])
        write_disp(d, {"kt-coroutines": {"status": "todo", "question": q, "issue": "Issues/已結案", "reason": "之後另開一題把 scope 生命週期補齊"}})
        r = _disp_run_inproc(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "feat/disp", "--json", "--repo", d])
        check("⑥todo 連到 resolved 的 Issue → BLOCKED", r.returncode == 1 and "open/doing" in r.stdout, r.stdout[-300:])
        write_disp(d, {"kt-coroutines": {"status": "todo", "question": q, "issue": "Issues/待補協程scope", "reason": "之後另開一題把 scope 生命週期補齊"}})
        r = _disp_run_inproc(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "feat/disp", "--json", "--repo", d])
        check("⑥todo 連到 open 的 Issue(樹裡 glob 解析 slug) → 放行", r.returncode == 0, r.stdout[-300:])
    with tempfile.TemporaryDirectory() as d:
        sha = _disp_repo(d, config={"stack_questions": {"gate": "off"}})
        r = _disp_run_inproc(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "feat/disp", "--repo", d])
        check("⑦gate=off 不擋", r.returncode == 0, r.stderr[-200:])
    with tempfile.TemporaryDirectory() as d:
        sha = _disp_repo(d, config={"stack_questions": {"gate": "high-only"}})
        r = _disp_run_inproc(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "feat/disp", "--repo", d])
        check("⑧high-only 在 standard 不擋", r.returncode == 0, r.stderr[-200:])
    with tempfile.TemporaryDirectory() as d:
        # tier high(python requests.post)+ kt 適用題:skip 留痕仍要表態
        sha = _disp_repo(d)
        import subprocess as _sp
        (Path(d) / "app" / "svc.py").write_text("import requests\ndef f():\n    requests.post('http://x')\n", encoding="utf-8")
        _sp.run(["git", "add", "-A"], cwd=d); _sp.run(["git", "commit", "-qm", "high"], cwd=d)
        sha2 = _sp.run(["git", "rev-parse", "HEAD"], cwd=d, capture_output=True, text=True).stdout.strip()
        _disp_run_inproc(["code-loop", "skip", "--note", "刻意不審", "--repo", d])
        r = _disp_run(["code-loop", "check", "--diff", "HEAD~2..HEAD", "--at-sha", sha2, "--branch", "feat/disp", "--json", "--repo", d])
        check("⑨tier high + skip 留痕但沒表態 → 仍 BLOCKED(reason_kind=dispositions)", r.returncode == 1 and _j.loads(r.stdout.strip().splitlines()[-1]).get("reason_kind") == "dispositions", r.stdout[-300:])


def t_codeloop_dispositions_ledger_fallback():
    """[表態閘 S6]marker 不在時從治理帳按 kind 重建(pass/skip 與 dispositions 互不擠掉);簿記豁免下仍認;改碼後過期 → 指向 --carry;
    config 壞掉時 test: 證據 BLOCKED 說明設定檔。翻紅釘:_codeloop_read_dispositions 拿掉 ledger 分支 → ①翻紅。"""
    import json as _j, shutil, subprocess as _sp
    q = "x"
    with tempfile.TemporaryDirectory() as d:
        sha = _disp_repo(d)
        f = Path(d) / "disp.json"; f.write_text(_j.dumps({"kt-coroutines": {"status": "satisfied", "question": q, "evidence": "app/Screen.kt:3"}}, ensure_ascii=False), encoding="utf-8")
        _disp_run(["code-loop", "dispositions", str(f), "--repo", d])
        _disp_run(["code-loop", "pass", "--note", "審過", "--repo", d])   # 之後一筆 pass 事件,不得擠掉表態
        shutil.rmtree(Path(d) / "governance" / "code-loop")   # 模擬 CI 乾淨 checkout
        r = _disp_run(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "feat/disp", "--json", "--repo", d])
        check("①marker 不在 → 從治理帳重建表態(pass 事件在後也不擠掉) → 放行", r.returncode == 0, r.stdout[-300:] + r.stderr[-200:])
        # 簿記豁免:只提交治理帳
        _sp.run(["git", "add", "docs/.governance-log.jsonl"], cwd=d); _sp.run(["git", "commit", "-qm", "gov"], cwd=d)
        sha_b = _sp.run(["git", "rev-parse", "HEAD"], cwd=d, capture_output=True, text=True).stdout.strip()
        r = _disp_run(["code-loop", "check", "--diff", "HEAD~2..HEAD", "--at-sha", sha_b, "--branch", "feat/disp", "--json", "--repo", d])
        check("②祖先 sha 之後只動簿記 → 表態仍有效", r.returncode == 0, r.stdout[-300:])
        # 改碼 → 過期
        (Path(d) / "app" / "Screen.kt").write_text("class VM : ViewModel() {\n    fun load() { viewModelScope.launch { repo.fetch2() } }\n}\n", encoding="utf-8")
        _sp.run(["git", "commit", "-qam", "code"], cwd=d)
        sha_c = _sp.run(["git", "rev-parse", "HEAD"], cwd=d, capture_output=True, text=True).stdout.strip()
        r = _disp_run(["code-loop", "check", "--diff", "HEAD~3..HEAD", "--at-sha", sha_c, "--branch", "feat/disp", "--json", "--repo", d])
        check("③改碼後表態過期 → BLOCKED 且指向 --carry", r.returncode == 1 and "過期" in r.stdout and "carry" in r.stdout, r.stdout[-300:])
    with tempfile.TemporaryDirectory() as d:
        sha = _disp_repo(d)
        f = Path(d) / "disp.json"; f.write_text(_j.dumps({"kt-coroutines": {"status": "satisfied", "question": q, "evidence": "test:test_scope_cancel"}}, ensure_ascii=False), encoding="utf-8")
        _disp_run(["code-loop", "dispositions", str(f), "--repo", d])
        (Path(d) / ".lumos" / "config.json").write_text("{ not json", encoding="utf-8")
        r = _disp_run(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "feat/disp", "--json", "--repo", d])
        check("④config 壞掉時 test: 證據 BLOCKED 並說明是設定檔", r.returncode == 1 and "config.json" in r.stdout, r.stdout[-300:])


def t_codeloop_dispositions_range_and_branch():
    """[表態閘 S5/S4 r3 折入]①適用範圍=merge-base(主線,at_sha)..at_sha:把主線合進分支再推分支,主線帶進來的 kt 不算本次要表態(r3 邊界席 B1);
    ②推主線本身用推送範圍(kt 改動照擋);③dispositions --branch 寫在別的名字下、check --branch 找得到(r3 外家 F11);
    ④沒帶 --at-sha 用 HEAD 對樹驗(未提交的檔當證據 → BLOCKED;r3 邊界席 B5);⑤沒記錄的訊息提到 --branch。
    翻紅釘:拔掉 guard verdict 裡的 merge-base 縮範圍 → ①翻紅。"""
    import json as _j, subprocess as _sp
    q = "x"
    with tempfile.TemporaryDirectory() as d:
        g = lambda *a: _sp.run(["git", *a], cwd=d, capture_output=True, text=True)
        _disp_repo(d, kt_body="class VM\n")          # feat/disp 上的 kt 不含觸發詞
        base_feat = g("rev-parse", "HEAD").stdout.strip()
        # 主線上進一筆有觸發詞的 kt,再合進分支
        g("checkout", "-q", "main")
        (Path(d) / "app").mkdir(exist_ok=True)
        (Path(d) / "app" / "Main.kt").write_text("class M {\n    fun load() { viewModelScope.launch { repo.fetch() } }\n}\n", encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "main kt")
        g("checkout", "-q", "feat/disp"); g("merge", "-q", "--no-edit", "main")
        (Path(d) / "app" / "util.py").write_text("x = 1\n", encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "feat py")
        head = g("rev-parse", "HEAD").stdout.strip()
        # 推送範圍(遠端還在 base_feat)含主線那筆 kt;適用性該算在 main..HEAD(只有 py)
        r = _disp_run(["code-loop", "check", "--diff", f"{base_feat}..{head}", "--at-sha", head, "--branch", "feat/disp", "--json", "--repo", d])
        v = _j.loads(r.stdout.strip().splitlines()[-1])
        check("①合主線後推分支:主線帶進來的 kt 不算本次要表態 → 放行(範圍縮到 merge-base)", r.returncode == 0 and (v.get("dispositions") or {}).get("applicable", -1) == 0, r.stdout[-400:])
        # 推主線本身:推送範圍照用,kt 觸發 → 擋
        g("checkout", "-q", "main")
        mh = g("rev-parse", "HEAD").stdout.strip()
        r = _disp_run(["code-loop", "check", "--diff", f"{mh}~1..{mh}", "--at-sha", mh, "--branch", "main", "--json", "--repo", d])
        v = _j.loads(r.stdout.strip().splitlines()[-1])
        check("②推主線本身:推送範圍照用 → 有適用題無表態 → BLOCKED", r.returncode == 1 and v.get("reason_kind") == "dispositions" and "--branch" in " ".join(v["dispositions"]["problems"]), r.stdout[-400:])
        f = Path(d) / "disp.json"
        # ④ 沒帶 --at-sha:用 HEAD 對樹驗;未提交的檔當證據 → 擋
        (Path(d) / "app" / "Wip.kt").write_text("class W\n", encoding="utf-8")
        f.write_text(_j.dumps({"kt-coroutines": {"status": "satisfied", "question": q, "evidence": "app/Wip.kt:1"}}, ensure_ascii=False), encoding="utf-8")
        _disp_run(["code-loop", "dispositions", str(f), "--repo", d])
        r = _disp_run(["code-loop", "check", "--diff", f"{mh}~1..{mh}", "--json", "--repo", d])
        v = _j.loads(r.stdout.strip().splitlines()[-1])
        check("④沒帶 --at-sha 用 HEAD 對樹驗:未提交的檔不算證據 → BLOCKED", r.returncode == 1 and v.get("reason_kind") == "dispositions", r.stdout[-300:])
        f.write_text(_j.dumps({"kt-coroutines": {"status": "satisfied", "question": q, "evidence": "app/Main.kt:2"}}, ensure_ascii=False), encoding="utf-8")
        _disp_run(["code-loop", "dispositions", str(f), "--repo", d])
        r = _disp_run(["code-loop", "check", "--diff", f"{mh}~1..{mh}", "--json", "--repo", d])
        check("④同一組但證據在 HEAD 樹裡 → 放行", r.returncode == 0, r.stdout[-300:] + r.stderr[-200:])
    with tempfile.TemporaryDirectory() as d:
        # ③ --branch 真的跨分支讀(r1 合約測試席 f2:舊寫法在 main checkout 下 merge-base 短路成零適用題,根本沒走到讀取):
        # checkout feat/disp(kt 有觸發詞、領先 main),表態寫在 release 名下 → check --branch release 讀得到;--branch other 讀不到
        sha = _disp_repo(d)
        f = Path(d) / "disp.json"; f.write_text(_j.dumps({"kt-coroutines": {"status": "satisfied", "question": q, "evidence": "app/Screen.kt:3"}}, ensure_ascii=False), encoding="utf-8")
        w = _disp_run(["code-loop", "dispositions", str(f), "--branch", "release", "--repo", d])
        check("③dispositions --branch release 寫在該名字下", w.returncode == 0 and (_load_lumos_inproc()._codeloop_read_dispositions(d, "release") or {}).get("branch") == "release",
              w.stdout[-200:] + w.stderr[-200:])
        r = _disp_run(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "release", "--json", "--repo", d])
        v = _j.loads(r.stdout.strip().splitlines()[-1])
        check("③check --branch release 有適用題且讀到 release 那筆 → 放行", r.returncode == 0 and (v.get("dispositions") or {}).get("applicable") == 1 and (v.get("dispositions") or {}).get("checked") == 1, r.stdout[-400:])
        r = _disp_run(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "other", "--json", "--repo", d])
        v = _j.loads(r.stdout.strip().splitlines()[-1])
        check("③check --branch other 讀不到 → BLOCKED 且訊息提 --branch", r.returncode == 1 and "'other'" in " ".join(v["dispositions"]["problems"]), r.stdout[-300:])
        e = _disp_run(["code-loop", "dispositions", str(f), "--branch", "", "--repo", d])
        check("③--branch 空字串 → rc2 不悄悄退回 checkout(r1 邊界席 f3)", e.returncode == 2 and "空字串" in e.stderr, e.stderr[-200:])


def t_impact_hook_stack_questions_filtered():
    """[表態閘 S3]hook 另送原始 delta_text(保留換行、2 MB 截斷帶 delta_truncated);impact --file --json 據它算 applicable/meta;
    hook 有 applicable 鍵就只印命中的題(空 → 不注入棧段);legacy 沒鍵退回全表;截斷時註記一句;query 欄語意不變。
    翻紅釘:hook 不送 delta_text → ③翻紅;lumos 拿 query 而不是 delta_text 算 → ②翻紅(query 沒換行,逐行正規化會失效)。"""
    import contextlib, io, json as _j, subprocess as _sp
    m = _load_hook_mod("impact_hook_disp_mod", "impact-hook.py")
    # ① delta_text 形狀
    txt, tr = m.extract_delta_text({"tool_name": "Edit", "tool_input": {"old_string": "a\nb", "new_string": "c\nd"}})
    check("①Edit 的 old+new 保留換行", txt == "a\nb\nc\nd" and tr is False, repr(txt))
    big = "x" * (m.DELTA_TEXT_CAP + 10)
    txt2, tr2 = m.extract_delta_text({"tool_name": "Write", "tool_input": {"content": big}})
    check("①超過 2 MB 截前 2 MB 並標 truncated", tr2 is True and len(txt2.encode("utf-8")) == m.DELTA_TEXT_CAP, str(len(txt2)))
    q = m.extract_delta_query({"tool_name": "Write", "tool_input": {"content": "// GlobalScope\nfun f() { viewModelScope.launch {} }\n"}})
    check("①query 欄語意不變(照舊含詞串)", "viewModelScope.launch" in q and "GlobalScope" in q, q[:80])
    # ② lumos 端 e2e:delta_text 命中 → applicable 只列 kt-coroutines;註解裡的 GlobalScope 不算
    with tempfile.TemporaryDirectory() as d:
        g = lambda *a: _sp.run(["git", *a], cwd=d, capture_output=True, text=True)
        g("init", "-q", "-b", "main"); g("config", "user.email", "t@t.t"); g("config", "user.name", "t")
        P = Path(d)
        (P / "docs" / "x-knowledge" / "MOC").mkdir(parents=True)
        (P / "docs" / "x-knowledge" / "MOC" / "index.md").write_text("---\ntype: moc\n---\n# i\n", encoding="utf-8")
        (P / "app").mkdir(); (P / "app" / "Screen.kt").write_text("class VM\n", encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "init")
        def _impact(payload):
            r = _sp.run([sys.executable, GRAPHCTL, "impact", "--file", str(P / "app" / "Screen.kt"), "--repo", d, "--ranked", "--stdin-payload", "--json"],
                        input=_j.dumps(payload, ensure_ascii=False), capture_output=True, text=True)
            return _j.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {}
        out = _impact({"query": "GlobalScope viewModelScope launch", "prospective": {},
                       "delta_text": "// TODO GlobalScope 之後拿掉\nfun load() { viewModelScope.launch { repo.fetch() } }\n", "delta_truncated": False})
        app = out.get("stack_questions_applicable") or {}
        ids = [r["id"] for r in (out.get("stack_questions_meta") or {}).get("kt", []) if r["applicable"]]
        check("②impact 依 delta_text 算:只有 kt-coroutines 適用(註解裡的 GlobalScope 不算)、全表 stack_questions 照舊", ids == ["kt-coroutines"] and len(app.get("kt", [])) == 1 and len(out.get("stack_questions", {}).get("kt", [])) == 7, str(ids) + str(list(out)))
        out2 = _impact({"query": "nothing", "prospective": {}, "delta_text": "val x = 1\n", "delta_truncated": True})
        check("②零命中 → applicable 是 {} 且鍵存在;delta_truncated 透傳", out2.get("stack_questions_applicable") == {} and out2.get("delta_truncated") is True, str({k: out2.get(k) for k in ("stack_questions_applicable", "delta_truncated")}))
        out3 = _impact({"query": "legacy", "prospective": {}})
        check("②legacy 呼叫沒送 delta_text → 沒有 applicable 鍵", "stack_questions_applicable" not in out3 and "stack_questions" in out3, str(list(out3)))
    # ③ hook 端只格式化
    t1 = m.build_ranked_context({"results": [], "meta": {}, "stack_questions": {"kt": ["問一?", "問二?"]}, "stack_questions_applicable": {"kt": ["問二?"]}})
    check("③有 applicable 鍵 → 只印命中的題", "問二?" in t1 and "問一?" not in t1 and "表態" in t1, t1)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        m.inject_ranked_context({"results": [], "meta": {}, "stack_questions": {"kt": ["問一?"]}, "stack_questions_applicable": {}})
    check("③applicable 空 → 不注入棧段(雖然全表非空)", buf.getvalue() == "", buf.getvalue()[:80])
    t2 = m.build_ranked_context({"results": [], "meta": {}, "stack_questions": {"kt": ["問一?"]}})
    check("③legacy 沒鍵 → 退回全表", "問一?" in t2, t2)
    t3 = m.build_ranked_context({"results": [], "meta": {}, "stack_questions": {"kt": ["問一?"]}, "stack_questions_applicable": {"kt": ["問一?"]}, "delta_truncated": True})
    check("③截斷時註記一句", "只掃了前 2 MB" in t3, t3)
    src = Path(m.__file__).read_text(encoding="utf-8")
    check("③hook 送 delta_text 與 delta_truncated 給 lumos", '"delta_text": delta_text' in src and '"delta_truncated": delta_trunc' in src, "")


def t_dispatch_lens_includes_dispositions():
    """[表態閘 S8]派工鏡頭 diff 模式附表態記錄(有才附;只列人答的題,未觸發只給個數);快取 key 含表態記錄 sha256(重表態後舊快取 miss)。
    翻紅釘:拔掉 _lens_dispositions_lines 呼叫 → ①翻紅。"""
    import json as _j, subprocess as _sp, shutil
    d, v = _mk_lens_bound_repo()
    try:
        r0 = run(v, "dispatch-lens", "main..HEAD", "--repo", str(d), "--json", "--no-cache")
        d0 = _j.loads(r0.stdout.strip().splitlines()[-1]) if r0.stdout.strip() else {}
        check("⓪沒表態記錄 → 不附、JSON dispositions=null", "表態記錄" not in d0.get("text", "") and d0.get("dispositions") is None, d0.get("text", "")[:300])
        f = d / "disp.json"
        f.write_text(_j.dumps({"kt-coroutines": {"status": "satisfied", "question": "q", "evidence": "src/alpha.py:1"},
                               "kt-compose": {"status": "na", "question": "q", "auto": True, "reason": "未觸發:x"}}, ensure_ascii=False), encoding="utf-8")
        w = _sp.run([sys.executable, GRAPHCTL, "code-loop", "dispositions", str(f), "--repo", str(d)], capture_output=True, text=True)
        check("①表態寫入", w.returncode == 0, w.stderr[-300:])
        r1 = run(v, "dispatch-lens", "main..HEAD", "--repo", str(d), "--json", "--no-cache")
        d1 = _j.loads(r1.stdout.strip().splitlines()[-1]) if r1.stdout.strip() else {}
        t = d1.get("text", "")
        check("①鏡頭附表態記錄:人答的題列出、未觸發只給個數、JSON answered=1", "表態記錄" in t and "kt-coroutines satisfied" in t and "kt-compose" not in t and "另有 1 題未觸發" in t and (d1.get("dispositions") or {}).get("answered") == 1, t[:600])
        m = _load_lumos_inproc()
        p_a = m._lens_cache_path(d, "a" * 40, "b" * 40, extra="")
        p_b = m._lens_cache_path(d, "a" * 40, "b" * 40, extra="deadbeef")
        check("②快取 key 含表態記錄 sha:extra 不同 → 路徑不同", p_a != p_b, f"{p_a}\n{p_b}")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_gov_stats_dispositions():
    """[表態閘 S9]gov --stats 多一段按 id 彙總四值;同 sha 兩筆 dispositions 各算各的(去重鍵拿 ts 當鑑別子,r3 接手席 H1);
    人答 ≥10 且全 na → 死題候選;recall-miss ≥3 → 觸發太窄候選;沒這兩種事件 → 段落不印。"""
    import json as _j, shutil
    def ev(ts, kind, **kw):
        base = {"ts": ts, "commit": "abc1234", "gate": "code-loop", "kind": kind, "hard": False, "nodes": [], "note": ""}
        base.update(kw); return _j.dumps(base, ensure_ascii=False) + "\n"
    dead = {"cs-async": {"status": "na", "question": "q", "reason": "這條路徑沒有非同步呼叫,不適用本題"}}
    gov = [ev("2026-09-09T10:00:00+08:00", "dispositions", branch="f", head_sha="abc1234" + "0" * 33,
              dispositions={"kt-coroutines": {"status": "satisfied", "question": "q", "evidence": "a.kt:1"},
                            "kt-compose": {"status": "na", "question": "q", "auto": True, "reason": "未觸發:x"}}),
           ev("2026-09-09T10:05:00+08:00", "dispositions", branch="f", head_sha="abc1234" + "0" * 33,
              dispositions={"kt-coroutines": {"status": "na", "question": "q", "reason": "這次只改字串資源沒碰協程"},
                            "kt-compose": {"status": "todo", "question": "q", "issue": "Issues/x", "reason": "之後另開一題把重組範圍量出來"}})]
    gov += [ev(f"2026-09-09T11:{i:02d}:00+08:00", "dispositions", branch="g", head_sha="abc1234" + "1" * 33, dispositions=dead) for i in range(10)]
    gov += [ev(f"2026-09-09T12:{i:02d}:00+08:00", "recall-miss", recall_miss="kt-flow", note="kt-flow:席位抓到 flow 沒 distinctUntilChanged") for i in range(3)]
    root, vault = _stats_fixture("gctl-disp-", gov)
    try:
        r = run(vault, "gov", "--since", "9999", "--stats", expect_rc=0)
        out = r.stdout
        check("①按 id 彙總、同 sha 兩筆各算(kt-coroutines 做到了 1 不適用 1;kt-compose 待辦 1 未觸發自動 1)",
              "kt-coroutines:做到了 1、不適用 1、待辦 0、未觸發自動 0" in out and "kt-compose:做到了 0、不適用 0、待辦 1、未觸發自動 1" in out, out[-1500:])
        check("②人答 10 次全 na → 死題候選", "cs-async:做到了 0、不適用 10" in out and "死題候選" in out, out[-1500:])
        check("③recall-miss 3 次 → 觸發太窄候選", "kt-flow:審查席抓到未觸發題的問題 3 次 ← 觸發太窄候選" in out, out[-1500:])
    finally:
        shutil.rmtree(root, ignore_errors=True)
    root2, vault2 = _stats_fixture("gctl-disp0-", ['{"ts":"2026-09-09T09:00:00+08:00","commit":"a","gate":"check-s","kind":"warned","hard":false,"nodes":["N1"]}\n'])
    try:
        r = run(vault2, "gov", "--since", "9999", "--stats", expect_rc=0)
        check("④沒表態事件 → 段落不印", "棧別提問表態" not in r.stdout, r.stdout[-400:])
    finally:
        shutil.rmtree(root2, ignore_errors=True)


def t_usage_scan_smoke():
    """scripts/usage_scan.py(2026-09-09 Spotify shunt 調研的唯讀儀器)四個必須對的地方:
    ①同一 message.id 分成多行(逐字稿一個 content block 一行)只算一次請求——不去重會把 context 帳多算一倍;
    ②Read ≥門檻行數的檔算進「大檔讀取」、Bash cat 類算進 bash_read;
    ③壓縮標記把駐留計數歸零;④逐字稿目錄不存在 rc2 而非 traceback。
    翻紅釘:把 scan() 裡 `if mid in seen: continue` 拿掉 → ①翻紅。"""
    import importlib.util, json as _j, subprocess as _sp, tempfile as _tf, shutil
    from pathlib import Path as _P
    repo = _P(GRAPHCTL).resolve().parent.parent
    spec = importlib.util.spec_from_file_location("usage_scan_fx", repo / "scripts" / "usage_scan.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    root = _P(_tf.mkdtemp(prefix="usage-scan-"))
    try:
        big = root / "big.py"; big.write_text("x = 1\n" * 400, encoding="utf-8")
        small = root / "small.py"; small.write_text("y = 2\n" * 10, encoding="utf-8")
        pd = root / "proj"; pd.mkdir()
        def asst(mid, content, usage):
            return {"type": "assistant", "message": {"id": mid, "content": content, "usage": usage}}
        def res(tid, text):
            return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": tid, "content": text}]}}
        u1 = {"input_tokens": 10, "cache_read_input_tokens": 100, "cache_creation_input_tokens": 5, "output_tokens": 3}
        lines = [
            asst("m1", [{"type": "text", "text": "hi"}], u1),
            asst("m1", [{"type": "tool_use", "id": "tu1", "name": "Read", "input": {"file_path": str(big)}}], u1),  # 同 id 第二行
            res("tu1", "A" * 2000),
            asst("m2", [{"type": "tool_use", "id": "tu2", "name": "Bash", "input": {"command": f"cat {small}"}}],
                 {"input_tokens": 1, "cache_read_input_tokens": 300, "cache_creation_input_tokens": 0, "output_tokens": 1}),
            res("tu2", "B" * 1000),
            {"type": "summary", "isCompactSummary": True},
            asst("m3", [{"type": "text", "text": "after"}],
                 {"input_tokens": 1, "cache_read_input_tokens": 50, "cache_creation_input_tokens": 0, "output_tokens": 1}),
        ]
        (pd / "s.jsonl").write_text("".join(_j.dumps(x, ensure_ascii=False) + "\n" for x in lines), encoding="utf-8")
        r = m.scan(str(pd), 14, 350)
        check("①同 message.id 多行只算一次請求(3 不是 4)", len(r["prompts"]) == 3, str(r["prompts"]))
        check("①cache_read 總量不重複計(450)", r["tot"]["cache_read"] == 450, str(r["tot"]))
        check("②Read 400 行檔算大檔:2000 字元/1 次", r["read_big"] == [2000, 1], str(r["read_big"]))
        check("②Bash cat 算進 bash_read:1000 字元/1 次", r["bash_read"] == [1000, 1], str(r["bash_read"]))
        check("③壓縮標記被數到", r["compact_markers"] == 1, str(r["compact_markers"]))
        # 駐留:tu1 之後同段內只有 m2 一次請求(m3 在壓縮後)→ Read 駐留 = 2000×1;tu2 之後同段 0 次
        check("③壓縮後駐留歸零(Read 駐留=2000,Bash 駐留=0)",
              r["by_tool_res"]["Read"] == 2000 and r["by_tool_res"]["Bash"] == 0, str(dict(r["by_tool_res"])))
        out = m.report(r, 14, 350, 5)
        check("報告帶白話段標與門檻數字", "≥350 行大檔" in out and "2,000 字元 / 1 次" in out, out[-600:])
        rc = _sp.run([sys.executable, str(repo / "scripts" / "usage_scan.py"), "--project-dir", str(root / "nope")],
                     capture_output=True, text=True)
        check("④目錄不存在 rc2、訊息給 --project-dir 指引、無 traceback",
              rc.returncode == 2 and "--project-dir" in rc.stderr and "Traceback" not in rc.stderr, rc.stderr[-300:])
    finally:
        shutil.rmtree(root, ignore_errors=True)


# ═══ 兩席相反時端出張力(2026-09-09,Projects/兩席相反時端出張力_計劃):第四種表態 tension + pitfalls 候選 + 文件守衛 ═══


def _tension_good(q="x", chosen="existing", **over):
    ent = {"status": "tension", "question": q, "chosen": chosen, "existing": ["app/Screen.kt:3"],
           "hazard": "循序等待會把兩個互不依賴的網路請求串成兩倍延遲", "suggestion": "改用 coroutineScope 加 async 讓兩個請求並行"}
    ent.update(over)
    return {k: v for k, v in ent.items() if v is not None}


def t_dispositions_tension_validate():
    """[張力 S1]寫側:tension 缺欄/大小寫/上限/切不開 → rc2 講哪一欄;合法 → 事件與 marker 都寫、hint 原樣存、candidates 計數;
    --carry 帶答案不帶 hint;suggested 的 evidence 同 satisfied 認 test:。翻紅釘:把 _dispositions_validate 的 tension 分支拔掉 → ①翻紅。"""
    import json as _j
    with tempfile.TemporaryDirectory() as d:
        _disp_repo(d)
        P = Path(d); f = P / "disp.json"
        def w(doc):
            f.write_text(_j.dumps(doc, ensure_ascii=False), encoding="utf-8")
            return _disp_run(["code-loop", "dispositions", str(f), "--repo", d])
        bad = [
            ("缺 chosen", _tension_good(chosen=None), "chosen"),
            ("chosen 大寫", _tension_good(chosen="Existing"), "小寫"),
            ("缺 existing", _tension_good(existing=None), "existing"),
            ("existing 空", _tension_good(existing=[]), "existing"),
            ("existing 不是清單", _tension_good(existing="app/Screen.kt:3"), "existing"),
            ("existing 21 項", _tension_good(existing=[f"app/Screen.kt:{i + 1}" for i in range(21)]), "20"),
            ("existing 單項超長", _tension_good(existing=["app/" + "x" * 300 + ".kt:1"]), "300"),
            ("existing 帶 ..", _tension_good(existing=["../x.kt:1"]), "切不開"),
            ("hazard 太短", _tension_good(hazard="會慢。"), "太短"),
            ("suggestion 超長", _tension_good(suggestion="改" * 2001), "2000"),
            ("suggested 缺 evidence", _tension_good(chosen="suggested"), "evidence"),
            ("suggested 的 evidence 帶平台前綴(legacy)", _tension_good(chosen="suggested", evidence="test:app:test_scope_cancel"), "沒開多平台"),
        ]
        for label, ent, expect in bad:
            r = w({"kt-coroutines": ent})
            check(f"①{label} → rc2 且講哪一欄", r.returncode == 2 and expect in r.stderr, f"rc={r.returncode} {r.stderr[-300:]}")
        r = w({"kt-coroutines": {"status": "bogus", "question": "x"}})
        check("①status 錯誤訊息列出四值", "satisfied/na/todo/tension" in r.stderr, r.stderr[-300:])
        check("①整份形狀壞的規則提示行列 tension 必填欄", "chosen" in r.stderr and "hazard" in r.stderr, r.stderr[-400:])
        check("①壞形狀一個都沒寫 marker", not (P / "governance" / "code-loop").exists(), "")
        good = {"kt-coroutines": _tension_good(hint="候選張力:app/Screen.kt 新增 launch"),
                "kt-compose": {"status": "na", "question": "x", "auto": True, "reason": "未觸發:x"}}
        r = w(good)
        check("②合法 tension → rc0", r.returncode == 0, r.stdout + r.stderr)
        mk = _load_lumos_inproc()._codeloop_read_dispositions(d, "feat/disp") or {}
        check("②表態紀錄裡 status=tension", (mk.get("dispositions") or {}).get("kt-coroutines", {}).get("status") == "tension", str(mk)[:200])
        ev = [_j.loads(l) for l in (P / "docs" / ".governance-log.jsonl").read_text(encoding="utf-8").splitlines() if '"dispositions"' in l]
        e = ev[-1]
        check("②治理帳事件:hint 原樣存、candidates=1", e["dispositions"]["kt-coroutines"].get("hint", "").startswith("候選張力") and e.get("candidates") == 1, str(e)[:300])
        r2 = _disp_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--dispositions-template", "--carry", "--repo", d])
        tpl = _j.loads(r2.stdout)
        check("③--carry 帶回 tension 答案、不帶舊 hint", tpl["kt-coroutines"]["status"] == "tension" and tpl["kt-coroutines"].get("carried") is True and "hint" not in tpl["kt-coroutines"], str(tpl.get("kt-coroutines"))[:300])
        r = w({"kt-coroutines": _tension_good(chosen="suggested", evidence="test:test_scope_cancel")})
        check("④chosen=suggested 附 test: 證據 → rc0(同 satisfied 規則)", r.returncode == 0, r.stderr[-300:])


def t_codeloop_check_tension_warns():
    """[張力 S2]讀側:existing 指不存在的檔/空清單/缺欄 → BLOCKED 帶 id 與欄名;合法 → 不擋、JSON tensions 帶 files=去重路徑數、
    stderr 印 ⚠ 張力(OK 與因別題 BLOCKED 都印);suggested 的 evidence 走 satisfied 同分支。翻紅釘:拔掉 _one 的 tension 分支 → ③翻紅。"""
    import json as _j
    def w(d, doc):
        f = Path(d) / "disp.json"; f.write_text(_j.dumps(doc, ensure_ascii=False), encoding="utf-8")
        return _disp_run(["code-loop", "dispositions", str(f), "--repo", d])
    def chk(d, sha, js=True):
        a = ["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "feat/disp", "--repo", d]
        return _disp_run(a + (["--json"] if js else []))
    with tempfile.TemporaryDirectory() as d:
        sha = _disp_repo(d)
        w(d, {"kt-coroutines": _tension_good(existing=["app/Nope.kt:1"])})
        r = chk(d, sha); v = _j.loads(r.stdout.strip().splitlines()[-1])
        check("①existing 指不存在的檔 → BLOCKED 帶 id 與欄名", r.returncode == 1 and any("kt-coroutines" in p and "existing" in p for p in v["dispositions"]["problems"]), r.stdout[-400:])
        _disp_ledger_rewrite(d, "feat/disp", lambda dd: dd["kt-coroutines"].update(existing=[]))
        r = chk(d, sha); v = _j.loads(r.stdout.strip().splitlines()[-1])
        check("②帳上那筆被改成 existing 空清單 → 讀側重驗、BLOCKED", r.returncode == 1 and any("existing" in p for p in v["dispositions"]["problems"]), r.stdout[-400:])
        _disp_ledger_rewrite(d, "feat/disp", lambda dd: dd.update({"kt-coroutines": {"status": "tension", "question": "x", "chosen": "existing",
                                                                                      "existing": ["app/Screen.kt:3"]}}))
        r = chk(d, sha); v = _j.loads(r.stdout.strip().splitlines()[-1])
        check("②缺 hazard/suggestion 的紀錄不炸、判無法驗證進 problems", r.returncode == 1 and any("hazard" in p or "suggestion" in p for p in v["dispositions"]["problems"]) and "Traceback" not in r.stderr, r.stdout[-400:] + r.stderr[-200:])
        w(d, {"kt-coroutines": _tension_good(existing=["app/Screen.kt:3", "app/Screen.kt:1", "README.md:1"])})
        r = chk(d, sha); v = _j.loads(r.stdout.strip().splitlines()[-1])
        t = (v.get("dispositions") or {}).get("tensions") or []
        check("③合法 tension → 不擋;JSON tensions 帶 files=2(去重路徑)、chosen、hazard、suggestion",
              r.returncode == 0 and len(t) == 1 and t[0]["files"] == 2 and t[0]["chosen"] == "existing" and t[0]["id"] == "kt-coroutines" and t[0]["hazard"] and t[0]["suggestion"], r.stdout[-400:])
        rh = chk(d, sha, js=False)
        check("③人可讀:rc0、stderr 印 ⚠ 張力、兩個不同路徑、共 2 檔、隱患/建議/不擋",
              rh.returncode == 0 and "張力" in rh.stderr and "app/Screen.kt" in rh.stderr and "README.md" in rh.stderr and "共 2 檔" in rh.stderr and "隱患" in rh.stderr and "建議" in rh.stderr and "不擋" in rh.stderr, rh.stderr[-600:])
        w(d, {"kt-coroutines": _tension_good(chosen="suggested", evidence="test:test_scope_cancel")})
        r = chk(d, sha)
        check("④suggested + 樹裡找得到的測試名 → 放行", r.returncode == 0, r.stdout[-300:])
        (Path(d) / "tests" / "test_new.py").write_text("def test_untracked():\n    pass\n", encoding="utf-8")
        w(d, {"kt-coroutines": _tension_good(chosen="suggested", evidence="test:test_untracked")})
        r = chk(d, sha)
        check("④suggested + 未追蹤測試 → BLOCKED(同 satisfied 的驗法)", r.returncode == 1 and "grep 不到" in r.stdout, r.stdout[-300:])
        # code-loop r1 單reviewer R1:設定檔壞掉時「無法驗證…」不得再被外包成「對不上:無法驗證…」(satisfied 與 tension 同一條路)
        cfgp = Path(d) / ".lumos" / "config.json"; cfg_bak = cfgp.read_text(encoding="utf-8")
        cfgp.write_text("{broken", encoding="utf-8")
        r = chk(d, sha); pr = _j.loads(r.stdout.strip().splitlines()[-1])["dispositions"]["problems"]
        check("④設定檔壞掉 → 訊息以「無法驗證」開頭、不包「對不上:」", r.returncode == 1 and any(p.startswith("kt-coroutines 無法驗證") for p in pr) and not any("對不上:無法驗證" in p for p in pr), str(pr)[:300])
        cfgp.write_text(cfg_bak, encoding="utf-8")
    with tempfile.TemporaryDirectory() as d:
        sha = _disp_repo(d, kt_body="class VM : ViewModel() {\n    fun load() { viewModelScope.launch(Dispatchers.IO) { repo.fetch() } }\n}\n")
        w(d, {"kt-coroutines": _tension_good()})   # kt-dispatchers 也適用但沒表態
        rh = chk(d, sha, js=False)
        check("⑤因別題 BLOCKED 時仍印 ⚠ 張力", rh.returncode == 1 and "表態不完整" in rh.stderr and "張力" in rh.stderr, rh.stderr[-600:])


_CS_FLOW_QIDS = ("cs-dedupe", "cs-compensate", "cs-comprerun", "cs-timeoutdone")


def t_cs_flow_evidence_triggers():
    """[CSharp流程證據門檻 S1 S2]消費者寫法亮 cs-dedupe;多步驟流程寫法同時亮三題流程題;只有外呼重試設定只亮 cs-timeoutdone;
    冪等鍵標頭、一般寫法、400 行一般寫法(超過行數門檻)四題都不亮;四題都帶 shape_only 與 test_evidence_only、其他 cs 題不帶。
    翻紅釘:拿掉四題 → 全紅;拿掉 cs-timeoutdone 的重試設定觸發字 → ④翻紅;拿掉 shape_only → ③翻紅。"""
    m = _load_lumos_inproc()
    F = set(_CS_FLOW_QIDS)
    flow3 = {"cs-compensate", "cs-comprerun", "cs-timeoutdone"}

    def lit(lines, thr=300):
        _a, mm = m._stack_applicability({"cs": lines}, thr)
        return {r["id"] for r in mm.get("cs", []) if r["applicable"]}
    specs = {s["id"]: s for s in m._STACK_QUESTION_SPECS["cs"]}
    check("⓪四題都在 cs 題組、帶 shape_only 與 test_evidence_only,題目原文要求 test:<名>",
          F <= set(specs) and all(specs[q].get("shape_only") and specs[q].get("test_evidence_only") and "test:<名>" in specs[q]["q"] for q in F),
          str({q: (specs.get(q) or {}).get("test_evidence_only") for q in F}))
    check("⓪其他 cs 題不帶 test_evidence_only(對帳兩題另由 t_cs_ledger_recon_triggers 管)",
          not any(s.get("test_evidence_only") for q, s in specs.items() if q not in F and q not in _CS_LEDGER_RECON_QIDS), "")
    for ln in ("public class OrderConsumer : IConsumer<OrderPlaced>", "processor.ProcessMessageAsync += Handle;",
               "channel.BasicConsume(queue, false, consumer);", 'public async Task Run([ServiceBusTrigger("q")] string m)'):
        g = lit([ln])
        check(f"①消費者寫法亮 cs-dedupe:{ln}", "cs-dedupe" in g, str(g))
    g = lit(["var x = 1;", "await db.SaveChangesAsync();"])
    check("②一般寫法四題都不亮、既有題照舊(cs-async 亮)", not (g & F) and "cs-async" in g, str(g))
    g = lit(["var x = 1;"] * 400)
    check("③400 行一般寫法:四題不因行數門檻亮;其餘非 shape_only 的五題照舊亮",
          not (g & F) and {"cs-async", "cs-data", "cs-cache", "cs-linq", "cs-connection"} <= g, str(g))
    for ln in ("public class OrderStateMachine : MassTransitStateMachine<OrderState>", "await CompensateAsync(ctx);",
               "x.AddSagaStateMachine<S, T>();"):
        g = lit([ln])
        check(f"④流程寫法同時亮三題流程題:{ln}", flow3 <= g, str(g))
    for ln in ("services.AddHttpClient<PayClient>().AddStandardResilienceHandler();", "options.Retry.MaxRetryAttempts = 3;"):
        g = lit([ln])
        check(f"④只有外呼重試設定只亮 cs-timeoutdone:{ln}", g & F == {"cs-timeoutdone"}, str(g & F))
    g = lit(['req.Headers.Add("Idempotency-Key", key);'])
    check("⑤冪等鍵標頭四題都不亮", not (g & F), str(g & F))
    # ⑥觸發字逐字釘住(照計劃〈範圍〉1 的清單;代碼審 r1 單審席 F1:拿掉單一觸發字原本測試照綠),每個字各一行樣本要真的亮
    consumer = {"IConsumer\\s*<": "class A : IConsumer<X>", "ConsumeContext\\s*<": "Task Consume(ConsumeContext<X> c)",
                "AddConsumer": "x.AddConsumer<A>();", "IHandleMessages\\s*<": "class A : IHandleMessages<X>",
                "ICapSubscribe": "class A : ICapSubscribe", "\\[CapSubscribe": "[CapSubscribe(q)] void H() {}",
                "\\bWolverine\\b": "using Wolverine;", "(?:Add|Use)Wolverine": "host.UseWolverine();",
                "ServiceBusProcessor": "ServiceBusProcessor p = c.CreateProcessor(q);", "ServiceBusReceiver": "ServiceBusReceiver r = c.CreateReceiver(q);",
                "ProcessMessageAsync": "p.ProcessMessageAsync += H;", "ServiceBusTrigger": "void Run([ServiceBusTrigger(q)] string m) {}",
                "RabbitMQTrigger": "void Run([RabbitMQTrigger(q)] string m) {}", "KafkaTrigger": "void Run([KafkaTrigger(b, t)] string m) {}",
                "EventHubTrigger": "void Run([EventHubTrigger(h)] string m) {}", "QueueTrigger": "void Run([QueueTrigger(q)] string m) {}",
                "EventProcessorClient": "var p = new EventProcessorClient(s, g, c, h);", "BasicConsume": "ch.BasicConsume(q, false, c);",
                "EventingBasicConsumer": "var c = new EventingBasicConsumer(ch);", "ConsumerBuilder\\s*<": "var b = new ConsumerBuilder<K, V>(cfg);",
                "IIntegrationEventHandler\\s*<": "class A : IIntegrationEventHandler<X>", "Paramore\\.Brighter": "using Paramore.Brighter;"}
    flow = {"MassTransitStateMachine": "class S : MassTransitStateMachine<T>", "Automatonymous": "using Automatonymous;",
            "Saga": "x.AddSagaStateMachine<S, T>();", "RoutingSlip": "var b = new RoutingSlipBuilder(id);",
            "Compensat": "await CompensateAsync(ctx);", "TaskOrchestrator": "class O : TaskOrchestrator<I, O2>",
            "OrchestrationTrigger": "void Run([OrchestrationTrigger] TaskOrchestrationContext c) {}", "DurableTask": "using Microsoft.DurableTask;"}
    retry = {"AddStandardResilienceHandler": "h.AddStandardResilienceHandler();", "AddResilienceHandler": "h.AddResilienceHandler(n, b => {});",
             "AddStandardHedgingHandler": "h.AddStandardHedgingHandler();", "AddHedging": "b.AddHedging(o);",
             "\\.AddRetry\\(": "b.AddRetry(o);", "\\.Retry\\(": "r.Retry(3);", "WaitAndRetry": "Policy.Handle<E>().WaitAndRetry(3, f);",
             "RetryAsync": "await Policy.Handle<E>().RetryAsync(3);", "RetryForever": "Policy.Handle<E>().RetryForever();",
             "MaxRetryAttempts": "o.Retry.MaxRetryAttempts = 3;", "DisableForUnsafeHttpMethods": "o.Retry.DisableForUnsafeHttpMethods();",
             "EnableRetryOnFailure": "sql.EnableRetryOnFailure();", "UseMessageRetry": "cfg.UseMessageRetry(r => r.Immediate(3));"}
    check("⑥cs-dedupe 觸發字跟計劃清單逐字一致", set(specs["cs-dedupe"]["when"]) == set(consumer), str(set(specs["cs-dedupe"]["when"]) ^ set(consumer)))
    check("⑥兩題補償題觸發字是流程清單", all(set(specs[q]["when"]) == set(flow) for q in ("cs-compensate", "cs-comprerun")), "")
    check("⑥cs-timeoutdone 觸發字是流程加重試清單", set(specs["cs-timeoutdone"]["when"]) == set(flow) | set(retry),
          str(set(specs["cs-timeoutdone"]["when"]) ^ (set(flow) | set(retry))))
    miss = [p for p, ln in consumer.items() if "cs-dedupe" not in lit([ln])]
    miss += [p for p, ln in flow.items() if not flow3 <= lit([ln])]
    miss += [p for p, ln in retry.items() if "cs-timeoutdone" not in lit([ln])]
    check("⑥每個觸發字各一行樣本都會亮它的題", not miss, str(miss))


def t_cs_flow_evidence_test_only_write():
    """[CSharp流程證據門檻 S3]寫側:四題 satisfied 或 tension 選 suggested 的證據指程式行 → rc2、不寫入、講「這題要指到一支測試」;
    test: 證據照收;cs-async 收 path:line;缺 evidence 的提示句四題講 test:<名>、其他題逐字照舊;形狀已錯(型別、切不開)不再多一句;
    共用規則行補半句。翻紅釘:拿掉 _dispositions_validate 裡的判斷 → ①翻紅;拿掉 fmt 往下傳 → ④翻紅。"""
    import json as _j
    with tempfile.TemporaryDirectory() as d:
        _disp_repo(d)
        P = Path(d); f = P / "disp.json"

        def w(doc):
            f.write_text(_j.dumps(doc, ensure_ascii=False), encoding="utf-8")
            return _disp_run(["code-loop", "dispositions", str(f), "--repo", d])

        def sat(ev=None):
            e = {"status": "satisfied", "question": "x"}
            if ev is not None:
                e["evidence"] = ev
            return e
        for q in _CS_FLOW_QIDS:
            r = w({q: sat("src/Order.cs:12")})
            check(f"①{q} satisfied 證據指程式行 → rc2、講這題要指到一支測試", r.returncode == 2 and f"{q}:這題要指到一支測試(test:<名>)" in r.stderr, f"rc={r.returncode} {r.stderr[-400:]}")
        r = w({"cs-compensate": _tension_good(chosen="suggested", evidence="src/Saga.cs:5")})
        check("①tension 選 suggested 證據指程式行 → rc2、同一句", r.returncode == 2 and "cs-compensate:這題要指到一支測試" in r.stderr, r.stderr[-400:])
        check("①擋下時一個都沒寫", not (P / "governance" / "code-loop").exists()
              and '"dispositions"' not in ((P / "docs" / ".governance-log.jsonl").read_text(encoding="utf-8") if (P / "docs" / ".governance-log.jsonl").exists() else ""), "")
        check("①共用規則行補半句", "帶 test_evidence_only 的題只收 test:" in r.stderr, r.stderr[-500:])
        r = w({"cs-dedupe": sat("test:Dedupe_same_message_twice")})
        check("②四題的 test: 證據照收", r.returncode == 0, r.stderr[-300:])
        r = w({"cs-async": sat("src/Order.cs:12")})
        check("②cs-async 的 path:line 證據照收", r.returncode == 0, r.stderr[-300:])
        r = w({"cs-compensate": _tension_good(chosen="suggested", evidence="test:Compensate_each_step_once")})
        check("②tension 選 suggested 的 test: 證據照收", r.returncode == 0, r.stderr[-300:])
        r = w({"cs-dedupe": sat(), "cs-async": sat(),
               "cs-compensate": _tension_good(chosen="suggested"), "cs-linq": _tension_good(chosen="suggested")})
        check("③缺 evidence:四題 satisfied 講 test:<名>", "cs-dedupe:satisfied 要附 evidence(test:<名>)" in r.stderr, r.stderr[-800:])
        check("③缺 evidence:其他題 satisfied 逐字照舊", "cs-async:satisfied 要附 evidence(path:line 或 test:<名>)" in r.stderr, r.stderr[-800:])
        check("③缺 evidence:四題 tension 講 test:<名>", "cs-compensate:chosen=suggested 要附 evidence(test:<名>)" in r.stderr, r.stderr[-800:])
        check("③缺 evidence:其他題 tension 逐字照舊",
              "cs-linq:chosen=suggested 要附 evidence(這次改動裡採新做法的那一行 path:line,或 test:<名>)" in r.stderr, r.stderr[-800:])
        check("③缺 evidence 不再多一句「這題要指到一支測試」", "這題要指到一支測試" not in r.stderr, r.stderr[-800:])
        r = w({"cs-dedupe": sat([]), "cs-comprerun": sat("src/x")})
        lines = [ln for ln in r.stderr.splitlines() if ln.strip().startswith("- ")]
        check("④型別錯的句子照題講 test:<名> 與只收測試", any("cs-dedupe:" in ln and "test:<名>" in ln and "這題只收測試" in ln for ln in lines), r.stderr[-600:])
        check("④形狀已錯的題只出一句(不再加這題要指到一支測試)",
              sum("cs-dedupe:" in ln for ln in lines) == 1 and sum("cs-comprerun:" in ln for ln in lines) == 1 and "這題要指到一支測試" not in r.stderr, str(lines))
        _m = _load_lumos_inproc()
        _sp_ = _m._stack_spec_by_id("cs-dedupe")[1]
        check("⑤共用判斷遇到空字串、null、非字串一律不出句(呼叫端的形狀函式已先講)",
              all(_m._disp_test_only_err(_sp_, v) is None for v in ("", None, [], 0))
              and _m._disp_test_only_err(_sp_, "src/a.cs:1") and _m._disp_test_only_err(_m._stack_spec_by_id("cs-async")[1], "src/a.cs:1") is None, "")
        r = w({"cs-async": sat([])})
        check("④其他題型別錯的句子逐字照舊", "evidence 要是一個字串(path:line 或 test:<名>),你給的是清單;多個證據挑最直接的一個,其餘寫進 reason" in r.stderr, r.stderr[-400:])


def t_cs_flow_evidence_test_only_check():
    """[CSharp流程證據門檻 S4]讀側:治理帳上四題的 satisfied 或 tension 選 suggested 證據是 path:line(檔與行都存在,繞過寫側直接寫帳)
    → code-loop check 擋下、講「這題要指到一支測試」;存在的 test:<名> → 判過。翻紅釘:拿掉 _one 裡的判斷 → ②③翻紅。"""
    import json as _j, subprocess as _sp
    with tempfile.TemporaryDirectory() as d:
        _disp_repo(d, kt_body="val n = 1\n")   # 分支上的 .kt 不觸發任何題:check 看整條分支,只留 C# 那幾題要答
        P = Path(d)
        (P / "src").mkdir()
        (P / "src" / "Pay.cs").write_text("namespace P;\npublic static class Wire {\n"
                                          "    public static void Add(IServiceCollection s) => s.AddHttpClient<PayClient>().AddStandardResilienceHandler();\n}\n", encoding="utf-8")
        (P / "src" / "Saga.cs").write_text("namespace P;\n\n\n\npublic class OrderStateMachine : MassTransitStateMachine<OrderState> { }\n", encoding="utf-8")
        g = lambda *a: _sp.run(["git", *a], cwd=d, capture_output=True, text=True)
        g("add", "-A"); g("commit", "-qm", "cs flow")
        sha = g("rev-parse", "HEAD").stdout.strip()
        tpl = _j.loads(_disp_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--dispositions-template", "--repo", d]).stdout or "{}")
        live = {k for k, v in tpl.items() if isinstance(v, dict) and not v.get("auto")}
        check("⓪三題流程題在這個改動裡適用", {"cs-compensate", "cs-comprerun", "cs-timeoutdone"} <= live, str(sorted(live)))
        doc = {}
        for k, v in tpl.items():
            if k in live:
                doc[k] = ({"status": "satisfied", "question": v.get("question") or "x", "evidence": "test:test_scope_cancel"} if k in _CS_FLOW_QIDS
                          else {"status": "na", "question": v.get("question") or "x", "reason": "這次只加流程類別與外呼註冊,沒有碰到這一題問的寫法"})
            else:
                doc[k] = v
        f = P / "disp.json"; f.write_text(_j.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r = _disp_run(["code-loop", "dispositions", str(f), "--repo", d])
        check("⓪合法表態寫得進去", r.returncode == 0, r.stderr[-400:])

        def chk():
            r = _disp_run(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "feat/disp", "--repo", d, "--json"])
            v = _j.loads(r.stdout.strip().splitlines()[-1])
            return r, (v.get("dispositions") or {}).get("problems") or []
        r, pr = chk()
        check("①四題都附存在的 test:<名> → 判過", r.returncode == 0 and not pr, str(pr)[:400] + r.stderr[-200:])
        _disp_ledger_rewrite(d, "feat/disp", lambda dd: dd["cs-timeoutdone"].update(evidence="src/Pay.cs:3"))
        r, pr = chk()
        check("②帳上 satisfied 證據是存在的 path:line → 擋下、講這題要指到一支測試",
              r.returncode == 1 and any(p.startswith("cs-timeoutdone") and "這題要指到一支測試" in p for p in pr), str(pr)[:400])
        _disp_ledger_rewrite(d, "feat/disp", lambda dd: (dd["cs-timeoutdone"].update(evidence="test:test_scope_cancel"),
                                                          dd.update({"cs-compensate": _tension_good(q="x", chosen="suggested", existing=["src/Saga.cs:5"], evidence="src/Saga.cs:5")})))
        r, pr = chk()
        check("③帳上 tension 選 suggested 證據是存在的 path:line → 擋下、同一句",
              r.returncode == 1 and any(p.startswith("cs-compensate") and "這題要指到一支測試" in p for p in pr) and not any(p.startswith("cs-timeoutdone") for p in pr), str(pr)[:400])
        _disp_ledger_rewrite(d, "feat/disp", lambda dd: dd["cs-compensate"].update(evidence="test:test_scope_cancel"))
        r, pr = chk()
        check("④tension 選 suggested 附存在的 test:<名> → 判過", r.returncode == 0 and not pr, str(pr)[:400])


_CS_LEDGER_RECON_QIDS = ("cs-ledger", "cs-recon")
# 照 Projects/CSharp對帳不變量範本_計劃 範圍 1 的觸發字清單逐字;每個字一行樣本(預期值表 S1)
_CS_LEDGER_SAMPLES = {"Ledger": "public class GeneralLedger : ILedgerService", "JournalEntr": "var e = new JournalEntry(txId, acct, amt);",
                      "AccountingEntr": "var a = new AccountingEntry(id);", "DoubleEntry": "services.AddDoubleEntryPosting();",
                      "\\bDebit": "public decimal DebitAmount { get; init; }", "Reversal": "await svc.PostReversal(id);"}
_CS_RECON_SAMPLES = {"Reconcil": "var d = Reconcile(ours, theirs);", "Settlement": "public class SettlementReport",
                     "Discrepanc": "report.Discrepancies.Add(x);"}


def t_cs_ledger_recon_triggers():
    """[CSharp對帳不變量範本 S1]帳本寫法(六個觸發字各一例)只亮 cs-ledger、對帳寫法(三個各一例)只亮 cs-recon;餘額、IsDebit、退款呼叫兩題都不亮;
    400 行一般寫法不因行數門檻亮;兩題帶 shape_only 與 test_evidence_only、題目原文要求 test:<名>;觸發字跟計劃清單逐字一致。
    翻紅釘:拿掉任一觸發字 → ②那一列翻紅;拿掉 shape_only → ④翻紅;Debit 拿掉前邊界 → ③翻紅。"""
    m = _load_lumos_inproc()
    Q = set(_CS_LEDGER_RECON_QIDS)

    def lit(lines, thr=300):
        _a, mm = m._stack_applicability({"cs": lines}, thr)
        return {r["id"] for r in mm.get("cs", []) if r["applicable"]} & Q
    specs = {s["id"]: s for s in m._STACK_QUESTION_SPECS["cs"]}
    check("⓪兩題在 cs 題組、帶 shape_only 與 test_evidence_only,題目原文要求 test:<名> 並指到範本 T4",
          Q <= set(specs) and all(specs[q].get("shape_only") and specs[q].get("test_evidence_only") and "test:<名>" in specs[q]["q"]
                                  and "〈T4〉" in specs[q]["q"] for q in Q), str({q: sorted(specs.get(q) or {}) for q in Q}))
    check("①cs-ledger 觸發字跟計劃清單逐字一致", set((specs.get("cs-ledger") or {}).get("when") or ()) == set(_CS_LEDGER_SAMPLES),
          str(set((specs.get("cs-ledger") or {}).get("when") or ()) ^ set(_CS_LEDGER_SAMPLES)))
    check("①cs-recon 觸發字跟計劃清單逐字一致", set((specs.get("cs-recon") or {}).get("when") or ()) == set(_CS_RECON_SAMPLES),
          str(set((specs.get("cs-recon") or {}).get("when") or ()) ^ set(_CS_RECON_SAMPLES)))
    for pat, ln in _CS_LEDGER_SAMPLES.items():
        g = lit([ln])
        check(f"②帳本寫法只亮 cs-ledger({pat}):{ln}", g == {"cs-ledger"}, str(g))
    for pat, ln in _CS_RECON_SAMPLES.items():
        g = lit([ln])
        check(f"②對帳寫法只亮 cs-recon({pat}):{ln}", g == {"cs-recon"}, str(g))
    g = lit(["var balance = account.Balance;", "if (card.IsDebit) return;", "await payments.RefundAsync(id);"])
    check("③餘額、IsDebit、退款呼叫兩題都不亮", not g, str(g))
    g = lit(["var x = 1;"] * 400)
    check("④400 行一般寫法兩題不因行數門檻亮", not g, str(g))


def t_cs_ledger_recon_test_only_write():
    """[CSharp對帳不變量範本 S2]寫側:兩題 satisfied 證據指程式行 → rc2、不寫入、講「這題要指到一支測試」;test: 證據照收。
    翻紅釘:拿掉其中一題的 test_evidence_only → ①那題翻紅。"""
    import json as _j
    with tempfile.TemporaryDirectory() as d:
        _disp_repo(d)
        P = Path(d); f = P / "disp.json"

        def w(doc):
            f.write_text(_j.dumps(doc, ensure_ascii=False), encoding="utf-8")
            return _disp_run(["code-loop", "dispositions", str(f), "--repo", d])
        for q, ev in (("cs-ledger", "src/Ledger.cs:12"), ("cs-recon", "src/Recon.cs:3")):
            r = w({q: {"status": "satisfied", "question": "x", "evidence": ev}})
            check(f"①{q} satisfied 證據指程式行 → rc2、講這題要指到一支測試",
                  r.returncode == 2 and f"{q}:這題要指到一支測試(test:<名>)" in r.stderr, f"rc={r.returncode} {r.stderr[-400:]}")
        check("①擋下時一個都沒寫", not (P / "governance" / "code-loop").exists()
              and '"dispositions"' not in ((P / "docs" / ".governance-log.jsonl").read_text(encoding="utf-8") if (P / "docs" / ".governance-log.jsonl").exists() else ""), "")
        r = w({"cs-ledger": {"status": "satisfied", "question": "x", "evidence": "test:L04_同一筆重送幾次都等同送一次"}})
        check("②cs-ledger 的 test: 證據照收", r.returncode == 0, r.stderr[-300:])


def t_cs_ledger_recon_test_only_check():
    """[CSharp對帳不變量範本 S5]讀側:治理帳上兩題的 satisfied 證據是存在的 path:line(繞過寫側直接寫帳)→ code-loop check 擋下、
    講「這題要指到一支測試」;存在的 test:<名> → 判過。翻紅釘:拿掉 cs-recon 的 test_evidence_only → ③翻紅。"""
    import json as _j, subprocess as _sp
    with tempfile.TemporaryDirectory() as d:
        _disp_repo(d, kt_body="val n = 1\n")
        P = Path(d)
        (P / "src").mkdir()
        (P / "src" / "Ledger.cs").write_text("namespace P;\n\npublic class GeneralLedger : ILedgerService { }\n", encoding="utf-8")
        (P / "src" / "Recon.cs").write_text("namespace P;\n\npublic class SettlementReport { }\n", encoding="utf-8")
        g = lambda *a: _sp.run(["git", *a], cwd=d, capture_output=True, text=True)
        g("add", "-A"); g("commit", "-qm", "cs ledger")
        sha = g("rev-parse", "HEAD").stdout.strip()
        tpl = _j.loads(_disp_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--dispositions-template", "--repo", d]).stdout or "{}")
        live = {k for k, v in tpl.items() if isinstance(v, dict) and not v.get("auto")}
        check("⓪兩題在這個改動裡適用", set(_CS_LEDGER_RECON_QIDS) <= live, str(sorted(live)))
        doc = {}
        for k, v in tpl.items():
            if k in live:
                doc[k] = ({"status": "satisfied", "question": v.get("question") or "x", "evidence": "test:test_scope_cancel"} if k in _CS_LEDGER_RECON_QIDS
                          else {"status": "na", "question": v.get("question") or "x", "reason": "這次只加帳本與對帳的類別宣告,沒有碰到這一題問的寫法"})
            else:
                doc[k] = v
        f = P / "disp.json"; f.write_text(_j.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r = _disp_run(["code-loop", "dispositions", str(f), "--repo", d])
        check("⓪合法表態寫得進去", r.returncode == 0, r.stderr[-400:])

        def chk():
            r = _disp_run(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "feat/disp", "--repo", d, "--json"])
            v = _j.loads(r.stdout.strip().splitlines()[-1])
            return r, (v.get("dispositions") or {}).get("problems") or []
        r, pr = chk()
        check("①兩題都附存在的 test:<名> → 判過", r.returncode == 0 and not pr, str(pr)[:400] + r.stderr[-200:])
        _disp_ledger_rewrite(d, "feat/disp", lambda dd: dd["cs-ledger"].update(evidence="src/Ledger.cs:3"))
        r, pr = chk()
        check("②帳上 cs-ledger satisfied 證據是存在的 path:line → 擋下、講這題要指到一支測試",
              r.returncode == 1 and any(p.startswith("cs-ledger") and "這題要指到一支測試" in p for p in pr), str(pr)[:400])
        _disp_ledger_rewrite(d, "feat/disp", lambda dd: (dd["cs-ledger"].update(evidence="test:test_scope_cancel"),
                                                          dd["cs-recon"].update(evidence="src/Recon.cs:3")))
        r, pr = chk()
        check("③帳上 cs-recon satisfied 證據是存在的 path:line → 擋下、cs-ledger 不再被點名",
              r.returncode == 1 and any(p.startswith("cs-recon") and "這題要指到一支測試" in p for p in pr) and not any(p.startswith("cs-ledger") for p in pr), str(pr)[:400])


_TENS_SEQ = "class {n} {{\n    fun run() {{\n        scope.launch {{\n            val a = repo.fetch()\n            val b = repo.other()\n        }}\n    }}\n}}\n"
_TENS_ASYNC = "class {n} {{\n    fun run() {{\n        scope.launch {{\n            val a = async {{ repo.fetch() }}\n        }}\n    }}\n}}\n"


def _cand_repo(files_base, files_change):
    """base commit 寫 files_base,再一個 commit 套 files_change(值 None=刪檔;bytes=原樣寫)。回 repo 根。"""
    import subprocess as sp
    root = Path(tempfile.mkdtemp(prefix="gctl-tens-"))
    g = lambda *a: sp.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", *a], cwd=root, capture_output=True)
    g("init", "-q", "-b", "main")
    (root / "README.md").write_text("x\n", encoding="utf-8")
    for step in (files_base, files_change):
        for rel, body in step.items():
            p = root / rel; p.parent.mkdir(parents=True, exist_ok=True)
            if body is None:
                p.unlink()
            elif isinstance(body, bytes):
                p.write_bytes(body)
            else:
                p.write_text(body, encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "step")
    return root


def _cand_json(root):
    import json as _json
    r = run(root, "pitfalls", "--diff", "HEAD~1..HEAD", "--repo", str(root), "--json")
    return _json.loads([l for l in r.stdout.splitlines() if l.strip().startswith("{")][0])


def t_pitfalls_tension_candidates():
    """[張力 S3]候選:改動檔增行命中觸發字、對照檔全沒有 → tension_candidates;對照檔有 → 無;只刪行 → 無;行註解/字串不算、
    區塊註解裸行算(既有正規化天花板,釘現況);非 UTF-8 對照檔記 unreadable、只剩不可讀不出候選;沒對照組無候選;
    候選 qid 必適用、簿記路徑不產生候選;人可讀最多 6 行;第 21 個改動檔起不判、candidates_truncated。翻紅釘:拔掉候選計算 → ①翻紅。"""
    import shutil
    S = "app/services/"
    base = {S + f"{n}.kt": _TENS_SEQ.format(n=n) for n in ("A", "B", "C")}
    root = _cand_repo(base, {S + "D.kt": _TENS_ASYNC.format(n="D")})
    try:
        d = _cand_json(root); arch = d.get("arch_alignment") or {}
        c = arch.get("tension_candidates") or []
        check("①三個對照檔都沒 async、改動檔新增 async → 恰一條候選(檔/題/pattern/對照 3 檔)",
              len(c) == 1 and c[0]["file"] == S + "D.kt" and c[0]["question"] == "kt-coroutines" and "\\basync\\b" in c[0]["patterns"] and len(c[0]["siblings"]) == 3 and not c[0].get("unreadable"), str(c)[:400])
        meta = {row["id"]: row for row in (d.get("stack_questions_meta") or {}).get("kt", [])}
        check("①候選的 qid 在適用題裡", meta.get("kt-coroutines", {}).get("applicable") is True, str(meta.get("kt-coroutines"))[:200])
        rh = run(root, "pitfalls", "--diff", "HEAD~1..HEAD", "--repo", str(root))
        check("①人可讀印「可能撞」並指到 tension 表態", "可能撞" in rh.stdout and "tension" in rh.stdout and "D.kt" in rh.stdout, rh.stdout[-600:])
    finally:
        shutil.rmtree(root, ignore_errors=True)
    root = _cand_repo({**base, S + "A.kt": _TENS_ASYNC.format(n="A")}, {S + "D.kt": _TENS_ASYNC.format(n="D")})
    try:
        arch = _cand_json(root).get("arch_alignment") or {}
        check("②某個對照檔已經有 async → 沒有候選鍵", "tension_candidates" not in arch, str(arch)[:300])
    finally:
        shutil.rmtree(root, ignore_errors=True)
    root = _cand_repo({**base, S + "D.kt": _TENS_ASYNC.format(n="D")}, {S + "D.kt": _TENS_SEQ.format(n="D")})
    try:
        arch = _cand_json(root).get("arch_alignment") or {}
        check("③只有刪行含 async → 沒有候選", "tension_candidates" not in arch, str(arch)[:300])
    finally:
        shutil.rmtree(root, ignore_errors=True)
    root = _cand_repo(base, {S + "D.kt": "class D {\n    // async { comment only\n    val s = \"async\"\n    fun run() { scope.launch { repo.fetch() } }\n}\n",
                             S + "E.kt": "/* start of block\n   async { bare line inside block comment\n */\nclass E {\n    fun run() { scope.launch { repo.fetch() } }\n}\n"})
    try:
        c = (_cand_json(root).get("arch_alignment") or {}).get("tension_candidates") or []
        files = sorted(x["file"] for x in c)
        check("④行註解與字串裡的 async 不算命中(D 無候選);區塊註解內裸行算命中(E 有候選,釘既有天花板)", files == [S + "E.kt"], str(c)[:400])
    finally:
        shutil.rmtree(root, ignore_errors=True)
    root = _cand_repo({S + "A.kt": _TENS_SEQ.format(n="A"), S + "B.kt": _TENS_SEQ.format(n="B"), S + "Z.kt": b"\xff\xfe\x00class Z { launch }\n"},
                      {S + "D.kt": _TENS_ASYNC.format(n="D")})
    try:
        c = (_cand_json(root).get("arch_alignment") or {}).get("tension_candidates") or []
        check("⑤非 UTF-8 對照檔記 unreadable、其餘可讀且沒 async → 仍是候選", len(c) == 1 and c[0]["unreadable"] == [S + "Z.kt"] and sorted(c[0]["siblings"]) == [S + "A.kt", S + "B.kt"], str(c)[:400])
    finally:
        shutil.rmtree(root, ignore_errors=True)
    root = _cand_repo({S + "Z.kt": b"\xff\xfe\x00class Z { launch }\n"}, {S + "D.kt": _TENS_ASYNC.format(n="D")})
    try:
        arch = _cand_json(root).get("arch_alignment") or {}
        check("⑤只剩不可讀的對照檔 → 不出候選", "tension_candidates" not in arch, str(arch)[:300])
    finally:
        shutil.rmtree(root, ignore_errors=True)
    root = _cand_repo({}, {"lonely/D.kt": _TENS_ASYNC.format(n="D")})
    try:
        arch = _cand_json(root).get("arch_alignment") or {}
        check("⑥沒有對照組的新檔 → 無候選也無 unreadable", "tension_candidates" not in arch and "lonely/D.kt" not in (arch.get("files") or {}), str(arch)[:300])
    finally:
        shutil.rmtree(root, ignore_errors=True)
    G = "governance/review-reports/"
    root = _cand_repo({G + "A.kt": _TENS_SEQ.format(n="A"), G + "B.kt": _TENS_SEQ.format(n="B")}, {G + "D.kt": _TENS_ASYNC.format(n="D")})
    try:
        d = _cand_json(root); arch = d.get("arch_alignment") or {}
        kt_meta = {row["id"]: row for row in (d.get("stack_questions_meta") or {}).get("kt", [])}
        check("⑦簿記路徑(審計證物目錄)裡的同樣增行 → 無候選、題也不適用(不變量:候選必適用)",
              "tension_candidates" not in arch and not kt_meta.get("kt-coroutines", {}).get("applicable"), str(arch)[:200] + str(kt_meta.get("kt-coroutines"))[:200])
    finally:
        shutil.rmtree(root, ignore_errors=True)
    # 21 個目錄各自有三個循序對照檔(新檔放同一目錄會互為對照、彼此都有 async,測不到候選)
    root = _cand_repo({f"app/s{i:02d}/{n}.kt": _TENS_SEQ.format(n=n) for i in range(21) for n in ("A", "B", "C")},
                      {f"app/s{i:02d}/D.kt": _TENS_ASYNC.format(n="D") for i in range(21)})
    try:
        d = _cand_json(root); arch = d.get("arch_alignment") or {}
        c = arch.get("tension_candidates") or []
        check("⑧21 個改動檔 → 只判前 20 個(每個對照組整組讀完)、candidates_truncated=true", len(c) == 20 and arch.get("candidates_truncated") is True and all(len(x["siblings"]) == 3 for x in c), f"n={len(c)} trunc={arch.get('candidates_truncated')}")
        rh = run(root, "pitfalls", "--diff", "HEAD~1..HEAD", "--repo", str(root))
        n_lines = sum(1 for l in rh.stdout.splitlines() if "可能撞" in l and "另有" not in l)
        check("⑧人可讀最多印 6 行、其餘一句「另有 14 條」、截斷印一句", n_lines == 6 and "另有 14 條" in rh.stdout and "只算了前 20 個" in rh.stdout, rh.stdout[-800:])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_dispositions_template_tension_hint():
    """[張力 S4]樣板:有候選的題帶 hint(改動檔/pattern/對照檔),沒候選的題沒有;帶 hint 的樣板寫入不被拒且進治理帳;--carry 不帶舊 hint。
    翻紅釘:拔掉樣板的 hint 注入 → ①翻紅。"""
    import json as _j, shutil
    S = "app/services/"
    root = _cand_repo({S + f"{n}.kt": _TENS_SEQ.format(n=n) for n in ("A", "B", "C")}, {S + "D.kt": _TENS_ASYNC.format(n="D")})
    try:
        (root / "docs").mkdir(); (root / ".lumos").mkdir()
        (root / ".lumos" / "config.json").write_text(_j.dumps({"test_profile": "python"}), encoding="utf-8")
        r = _disp_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--dispositions-template", "--repo", str(root)])
        tpl = _j.loads(r.stdout)
        h = tpl["kt-coroutines"].get("hint", "")
        check("①有候選的題帶 hint(改動檔、pattern、對照檔、指到 tension)", h.startswith("候選張力") and "D.kt" in h and "async" in h and "A.kt" in h and "tension" in h, str(tpl.get("kt-coroutines"))[:400])
        check("①沒候選的題沒有 hint", "hint" not in tpl["kt-compose"], str(tpl.get("kt-compose"))[:200])
        tpl["kt-coroutines"].update(_tension_good(existing=[S + "A.kt:4"], question=tpl["kt-coroutines"]["question"]))
        f = root / "disp.json"; f.write_text(_j.dumps(tpl, ensure_ascii=False), encoding="utf-8")
        w = _disp_run(["code-loop", "dispositions", str(f), "--repo", str(root)])
        check("②帶 hint 的樣板原樣寫入 rc0", w.returncode == 0, w.stderr[-300:])
        ev = [_j.loads(l) for l in (root / "docs" / ".governance-log.jsonl").read_text(encoding="utf-8").splitlines() if '"dispositions"' in l][-1]
        check("②hint 進治理帳、candidates=1", ev["dispositions"]["kt-coroutines"].get("hint", "").startswith("候選張力") and ev.get("candidates") == 1, str(ev)[:300])
        r2 = _disp_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--dispositions-template", "--carry", "--repo", str(root)])
        tpl2 = _j.loads(r2.stdout)
        check("③--carry 帶答案、不帶舊 hint", tpl2["kt-coroutines"]["status"] == "tension" and "hint" not in tpl2["kt-coroutines"], str(tpl2.get("kt-coroutines"))[:300])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_tension_lens_and_gov():
    """[張力 S5]派工鏡頭對 tension 印四欄;gov --stats 每題多印「張力 N」與候選數,死題分母含 tension。翻紅釘:拔掉 _lens_dispositions_lines 的 tension 尾巴 → ①翻紅。"""
    import json as _j, subprocess as _sp, shutil
    d, v = _mk_lens_bound_repo()
    try:
        f = d / "disp.json"
        f.write_text(_j.dumps({"kt-coroutines": _tension_good(existing=["src/alpha.py:1"])}, ensure_ascii=False), encoding="utf-8")
        w = _sp.run([sys.executable, GRAPHCTL, "code-loop", "dispositions", str(f), "--repo", str(d)], capture_output=True, text=True)
        check("⓪tension 表態寫入", w.returncode == 0, w.stderr[-300:])
        r1 = run(v, "dispatch-lens", "main..HEAD", "--repo", str(d), "--json", "--no-cache")
        t = (_j.loads(r1.stdout.strip().splitlines()[-1]) if r1.stdout.strip() else {}).get("text", "")
        check("①鏡頭表態段對 tension 印選/既有/隱患/建議四欄", "kt-coroutines tension" in t and "選 existing" in t and "既有 src/alpha.py:1" in t and "隱患" in t and "建議" in t, t[:800])
    finally:
        shutil.rmtree(d, ignore_errors=True)
    def ev(ts, **kw):
        base = {"ts": ts, "commit": "abc1234", "gate": "code-loop", "kind": "dispositions", "hard": False, "nodes": [], "note": "", "branch": "f", "head_sha": "abc1234" + "0" * 33, "written_at": ts}
        base.update(kw); return _j.dumps(base, ensure_ascii=False) + "\n"
    tens = _tension_good(hint="候選張力:x")
    na = {"status": "na", "question": "q", "reason": "這次只改字串資源沒碰協程"}
    gov = [ev("2026-09-09T10:00:00+08:00", candidates=1, dispositions={"kt-coroutines": tens})]
    gov += [ev(f"2026-09-09T11:{i:02d}:00+08:00", candidates=0, dispositions={"cs-async": na}) for i in range(8)]
    gov += [ev(f"2026-09-09T12:{i:02d}:00+08:00", candidates=0, dispositions={"cs-async": _tension_good(hint=None)}) for i in range(5)]
    gov += [ev(f"2026-09-09T13:{i:02d}:00+08:00", candidates=0, dispositions={"cs-data": na}) for i in range(10)]
    root, vault = _stats_fixture("gctl-tens-gov-", gov)
    try:
        out = run(vault, "gov", "--since", "9999", "--stats", expect_rc=0).stdout
        check("②每題印張力數與候選數", "kt-coroutines:做到了 0、不適用 0、待辦 0、未觸發自動 0、張力 1、候選題 1(其中答 tension 1)" in out, out[-1500:])
        cs = [l for l in out.splitlines() if l.strip().startswith("cs-async:")]
        check("③8 na + 5 tension → 分母含 tension、不標死題", cs and "張力 5" in cs[0] and "死題候選" not in cs[0], str(cs))
        cd = [l for l in out.splitlines() if l.strip().startswith("cs-data:")]
        check("③10 na + 0 其他 → 仍標死題候選", cd and "死題候選" in cd[0], str(cd))
    finally:
        shutil.rmtree(root, ignore_errors=True)


# Projects/Kotlin慣例對齊Android官方與本機detekt_計劃:判準來源是 Android 官方三頁(架構建議頁 2026-10-05、
# UI 事件頁 2026-05-18、狀態還原頁 2026-10-07)與本機 detekt 1.23.8 的實跑結果,不是 lumos 自己的實作。
_KT_LEAKS_WHEN_BEFORE = ['\\bContext\\b', 'companion object', 'WeakReference', '\\bActivity\\b', '\\bView\\b', 'WeakReference',
                         'static\\s+(?:final\\s+)?(?:Context|Activity|View)\\b', 'TimerTask', 'registerReceiver']


def _kt_question(m, qid):
    return next(s for s in m._STACK_QUESTION_SPECS["kt"] if s["id"] == qid)


def _kotlin_idioms_text():
    _need_src("skills/kotlin-idioms/SKILL.md")
    return (Path(GRAPHCTL).parent.parent / "skills" / "kotlin-idioms" / "SKILL.md").read_text(encoding="utf-8")


def t_kt_flow_question_events_as_state():
    """[S1]Flow 審查題與效能檢核目錄那一列不再教「事件=SharedFlow」,改要求一次性結果化成畫面狀態。
    守的錯:官方 UI 事件頁明講不要用 Channel 或其他串流送一次性事件(沒人收時會漏),審查題卻教反方向。
    翻紅釘:把任一處改回「事件=SharedFlow」或拿掉「化成畫面狀態」→ 紅。"""
    _need_src("docs/lumos-toolchain-knowledge/Systems/效能檢核目錄.md")
    m = _load_lumos_inproc()
    q = _kt_question(m, "kt-flow")["q"]
    check("S1:Flow 題要求一次性結果化成畫面狀態", "化成畫面狀態" in q, q)
    check("S1:Flow 題不再寫事件=SharedFlow", "事件=SharedFlow" not in q, q)
    cat = Path(GRAPHCTL).parent.parent / "docs" / "lumos-toolchain-knowledge" / "Systems" / "效能檢核目錄.md"
    row = next((ln for ln in cat.read_text(encoding="utf-8").splitlines() if ln.startswith("| **Channel/Flow 適用性**")), "")
    check("前置:效能檢核目錄找得到 Channel/Flow 適用性那一列", bool(row), "")
    check("S1:目錄那一列同步要求化成畫面狀態、不再寫事件廣播=SharedFlow",
          "化成畫面狀態" in row and "事件廣播=SharedFlow" not in row, row)
    print("  ✓ t_kt_flow_question_events_as_state")


def t_kt_leaks_question_viewmodel_context():
    """[S2]洩漏審查題問到 ViewModel 收 Context／繼承 AndroidViewModel(官方架構建議頁:ViewModel 不持 Context、不用 AndroidViewModel),
    觸發字跟改之前一字不差(這份計劃刻意不改擋下條件,加觸發字另開計劃走設計審)。
    翻紅釘:題目拿掉 AndroidViewModel → 紅;順手在 when 加字 → 紅。"""
    m = _load_lumos_inproc()
    spec = _kt_question(m, "kt-leaks")
    check("S2:洩漏題問到 ViewModel 收 Context 或繼承 AndroidViewModel",
          "AndroidViewModel" in spec["q"] and "ViewModel 有沒有收 Context" in spec["q"], spec["q"])
    check("S2:觸發字清單跟改之前一字不差(不改擋下條件)", list(spec["when"]) == _KT_LEAKS_WHEN_BEFORE, str(spec["when"]))
    print("  ✓ t_kt_leaks_question_viewmodel_context")


def t_kotlin_idioms_android_official_rules():
    """[S3]Kotlin 慣例手冊有四條對齊官方的條款,而且審查鏡頭寫的條號範圍涵蓋到手冊實際的最後一條。
    守的錯:①官方強烈建議的事件化成狀態、ViewModel 不碰 Context、程序被殺後的狀態還原、假實作測試沒進手冊;
    ②加了新條款卻沒改「對照 R1 到 Rn 逐條掃」,審查員不會看新條款。
    翻紅釘:刪掉任一條的標題 → 紅;審查鏡頭留在 R1 到 R18 → 紅。"""
    import re as _re
    t = _kotlin_idioms_text()
    heads = _re.findall(r"^### R(\d+)\. (.+)$", t, flags=_re.M)
    nums = [int(n) for n, _ in heads]
    check("前置:讀到條款標題且條號連續從 1 起", nums == list(range(1, len(nums) + 1)), str(nums))
    titles = " ".join(h for _, h in heads)
    for need in ("化成狀態", "AndroidViewModel", "程序被系統殺掉", "假實作"):
        check(f"S3:手冊有「{need}」那條", need in titles, titles[-400:])
    # 這四條只適用 Android、每條要有自己的依據行(代碼審 r2 正確性席 G2:原本只驗標題,標題改掉、依據行刪光照綠)
    check("S3:新條款放在「只有 Android 專案適用」那一節", "## 五、Android 特有（只有 Android 專案適用）" in t, "")
    for n in (19, 20, 21, 22):
        body = t.split(f"### R{n}. ", 1)[-1].split("\n### ", 1)[0].split("\n## ", 1)[0]
        check(f"S3:R{n} 有自己的依據行", f"### R{n}. " in t and "\n- 依據：" in body, body[-300:])
    lens = _re.search("對照 kotlin-idioms 的 R1\u2013R(\\d+) 逐條掃", t)   # 手冊用的是長破折號 U+2013
    check("S3:審查鏡頭的條號範圍涵蓋到最後一條", bool(lens) and int(lens.group(1)) == max(nums), (lens.group(0) if lens else "找不到審查鏡頭那句"))
    print("  ✓ t_kotlin_idioms_android_official_rules")


def t_kotlin_idioms_detekt_snippet_runs():
    """[S4]把慣例手冊〈機檢接線〉的 detekt 設定範例照抄跑一次,detekt 要真的分析完、而且範例開的規則真的生效。
    判準來源:detekt 自己的行為——1.23.8 對不存在的規則以 3 結束、設定的 YAML 壞掉(少括號、型別不對)以 1 結束,
    兩種都一條不檢查;分析完有發現時以 2 結束。所以斷言「退出碼 2,且範例開的 GlobalCoroutineUsage 抓到樣本那一行」:
    設定沒載入、整次沒跑、或範例把那條規則關掉,都會紅(代碼審 r1 正確性席 F1:原本只排除退出碼 3,YAML 壞掉照綠)。
    翻紅釘:範例加回 CoroutineLaunchedInTestWithoutRunTest(1.23 系列沒有)→ 紅;範例刪掉一個右大括號 → 紅。
    本機沒有 detekt 時照實印沒驗到(同 dart 真機段的寫法;_SrcOnly 專指缺來源 repo 的產物,不拿來表示缺外部工具)。"""
    import re as _re, shutil as _sh, subprocess as _sp, tempfile as _tf
    t = _kotlin_idioms_text()
    sec = t.split("## 機檢接線", 1)
    check("前置:手冊有〈機檢接線〉段", len(sec) == 2, "")
    blk = _re.search(r"```yaml\n(.*?)```", sec[1], flags=_re.S)
    check("前置:〈機檢接線〉段有 yaml 設定範例", bool(blk), sec[1][:300])
    detekt = _sh.which("detekt")
    if not detekt:
        print("  ⚠ 這台沒有 detekt,照抄設定範例實跑那段沒驗到(只驗到範例存在)")
        return
    root = Path(_tf.mkdtemp(prefix="lumos-kt-idioms-detekt-"))
    try:
        (root / "src" / "p").mkdir(parents=True)
        # 樣本:import 之後寫 GlobalScope.launch——GlobalCoroutineUsage 不需型別資訊,只給 --input 也會報(2026-11-01 實測)
        (root / "src" / "p" / "A.kt").write_text(
            "package p\n\nimport kotlinx.coroutines.GlobalScope\nimport kotlinx.coroutines.launch\n\n"
            "fun g() {\n    GlobalScope.launch { println(1) }\n}\n", encoding="utf-8")
        (root / "idioms.yml").write_text(blk.group(1), encoding="utf-8")
        r = _sp.run([detekt, "--input", str(root / "src"), "--build-upon-default-config", "--config", str(root / "idioms.yml")],
                    capture_output=True, text=True, timeout=300)
        out = r.stdout + r.stderr
        check("S4:照抄範例跑 detekt 有分析完(退出碼 2=分析完有發現;1=設定壞掉、3=規則不存在都算沒跑)",
              r.returncode == 2, f"rc={r.returncode} {out[-400:]}")
        check("S4:範例開的 GlobalCoroutineUsage 真的抓到樣本那一行", "A.kt:7" in out and "[GlobalCoroutineUsage]" in out, out[-400:])
    finally:
        _sh.rmtree(root, ignore_errors=True)
    print("  ✓ t_kotlin_idioms_detekt_snippet_runs")


def t_tension_doc_sync():
    """[張力 S6]口徑住在九處文字,漂移守衛釘九處都含「tension」(同 t_marker_doc_sync 形狀;消費端沒 skills/vault → _SrcOnly)。"""
    repo = Path(__file__).resolve().parent.parent
    kg = repo / "docs" / "lumos-toolchain-knowledge"
    files = [repo / "skills" / "lumos-code-loop" / "SKILL.md", repo / "skills" / "lumos-code-loop" / "reference.md",
             repo / "skills" / "lumos-design-loop" / "templates.md", repo / "skills" / "lumos-project-notes" / "commands" / "06-代碼審與推送.md",
             kg / "Systems" / "棧別提問表態閘.md", kg / "Systems" / "效能檢核目錄.md", kg / "Systems" / "arch-alignment-lens.md",
             kg / "Issues" / "架構對齊席與棧別檢核題可能相反.md", kg / "Projects" / "兩席相反時端出張力_計劃.md"]
    if not all(p.exists() for p in files):
        raise _SrcOnly("消費端沒有 skills/ 或來源圖譜(非來源 repo),這段沒驗到")
    for p in files:
        check(f"drift: tension 在 {p.name}", "tension" in _skill_doc_text(repo, p.relative_to(repo).as_posix()), f"{p} 沒提到 tension")


# 代碼審派工詞第 1 點「正確性」的子題對照表(Projects/代碼審資料狀態鏡頭_計劃):標頭 → 那一行必須含的字樣。
# 只驗標頭會被「留標頭、掏空內容」繞過(設計審 std r1 邊界席),所以每題釘至少一個必要字樣;逐字精修不擋。
_DATA_STATE_NEW_HEADS = ("新舊互讀", "寫一半", "衍生資料", "時間", "不可逆")
_CORRECTNESS_LENS_ITEMS = {
    "邊界": ("空集合",), "資源": ("錯誤路徑和提早 return",), "例外與 None": ("丟例外或回 None",),
    "冪等與併發": ("讀了兩次", "重複生效"),
    "新舊互讀": ("舊程式讀新資料",), "寫一半": ("救得回",), "衍生資料": ("取哪一筆",),
    "時間": ("具體時刻",), "不可逆": ("不該動",),
}


def _code_reviewer_prompt(templates_text):
    """派工範本第 3 節的代碼審派工詞:「## 3. Code-loop reviewer」到下一個二級標題之間,第一個含「審查鏡頭」的 ``` 圍欄;找不到回 None。"""
    import re as _re
    if "## 3. Code-loop reviewer" not in templates_text:
        return None
    sec = templates_text.split("## 3. Code-loop reviewer", 1)[-1].split("\n## ", 1)[0]
    for body in _re.findall(r"```[a-z]*\n(.*?)```", sec, _re.S):
        if "審查鏡頭" in body:
            return body
    return None


def _correctness_lens_missing(prompt):
    """回傳第 1 點缺了哪幾題:標頭那行不在,或在但少了必要字樣;邊界那行帶「時區」也算缺(時間比較改由時間子題固定問)。"""
    import re as _re
    lines = {}
    for ln in (prompt or "").splitlines():
        mm = _re.match(r"\s*·\s*([^：:]+)[：:]", ln)
        if mm:
            lines.setdefault(mm.group(1).strip(), ln)
    missing = []
    for head, needs in _CORRECTNESS_LENS_ITEMS.items():
        ln = lines.get(head)
        if ln is None or not all(n in ln for n in needs) or (head == "邊界" and "時區" in ln):
            missing.append(head)
    return missing


def t_data_state_lens_in_code_template():
    """[資料狀態鏡頭 S1]範本第 3 節派工詞第 1 點:九個子題標頭都在、各含必要字樣、邊界行不再舉時區。
    翻紅釘:刪掉任一新子題、或把冪等與併發改回原文 → 翻紅。"""
    repo = Path(__file__).resolve().parent.parent
    tpl = repo / "skills" / "lumos-design-loop" / "templates.md"
    if not tpl.exists():
        raise _SrcOnly("消費端沒有 skills/(非來源 repo),這段沒驗到")
    prompt = _code_reviewer_prompt(tpl.read_text(encoding="utf-8"))
    check("①找得到第 3 節含審查鏡頭的派工詞圍欄", prompt is not None, "第 3 節沒有含「審查鏡頭」的 ``` 圍欄")
    missing = _correctness_lens_missing(prompt)
    check("②第 1 點九題齊全且各含必要字樣", missing == [], f"缺:{missing}")


def t_data_state_lens_missing_item_named():
    """[資料狀態鏡頭 S2]檢查函式對缺題的副本要點名:拿掉第一個新子題、拿掉最後一個新子題、冪等與併發留標頭刪掉讀兩次那一問。"""
    full = "\n".join(f"   · {h}：" + "、".join(n) for h, n in _CORRECTNESS_LENS_ITEMS.items())
    check("①完整副本不報缺", _correctness_lens_missing(full) == [], str(_correctness_lens_missing(full)))
    first, last = _DATA_STATE_NEW_HEADS[0], _DATA_STATE_NEW_HEADS[-1]
    def drop(h):
        return "\n".join(ln for ln in full.splitlines() if f"· {h}：" not in ln)
    check("②拿掉第一個新子題 → 點名它", _correctness_lens_missing(drop(first)) == [first], str(_correctness_lens_missing(drop(first))))
    check("③拿掉最後一個新子題 → 點名它", _correctness_lens_missing(drop(last)) == [last], str(_correctness_lens_missing(drop(last))))
    hollow = full.replace("讀了兩次", "")
    check("④冪等與併發只留標頭 → 點名它", _correctness_lens_missing(hollow) == ["冪等與併發"], str(_correctness_lens_missing(hollow)))
    check("⑤邊界行帶時區 → 點名邊界", _correctness_lens_missing(full.replace("空集合", "空集合、時區")) == ["邊界"], "邊界帶時區沒被點名")


def t_data_state_lens_doc_sync():
    """[資料狀態鏡頭 S3]鏡像三處:代碼審 reference 現行 refute framing 有五個新子題標頭;代碼審 skill 步驟 2 指到資料狀態;
    範本 §7 平行 panel 節有「五個新子題只留給正確性席」的分流句;歷史檔 history.md 那份 framing 不得被補上新子題(舊帳回放用原文)。"""
    repo = Path(__file__).resolve().parent.parent
    ref = repo / "skills" / "lumos-code-loop" / "reference.md"
    skill = repo / "skills" / "lumos-code-loop" / "SKILL.md"
    tpl = repo / "skills" / "lumos-design-loop" / "templates.md"
    if not all(p.exists() for p in (ref, skill, tpl, ref.with_name("history.md"))):
        raise _SrcOnly("消費端沒有 skills/(非來源 repo),這段沒驗到")
    current = ref.read_text(encoding="utf-8")
    ht = (repo / "skills" / "lumos-code-loop" / "history.md").read_text(encoding="utf-8")
    cut = ht.find("## 歷史與停用")
    check("①歷史區在 history.md、不在 reference", cut > 0 and "## 歷史與停用" not in current, "history.md 找不到「## 歷史與停用」,或 reference.md 又長回來")
    history = ht[max(cut, 0):]
    framing = next((ln for ln in current.splitlines() if ln.startswith("**refute framing**")), "")
    check("②reference 現行 refute framing 五個新子題標頭齊全", framing and all(h in framing for h in _DATA_STATE_NEW_HEADS),
          f"缺:{[h for h in _DATA_STATE_NEW_HEADS if h not in framing]}")
    check("③reference 歷史區不含新子題標頭", not any(h in history for h in ("新舊互讀", "寫一半", "衍生資料")),
          "歷史區被補上了新子題——那段只供回放舊帳,要保持原文")
    step2 = next((ln for ln in _skill_doc_text(repo, "skills/lumos-code-loop/SKILL.md").splitlines() if ln.startswith("2. **派審查員**")), "")
    check("④代碼審 skill 步驟 2 指到資料狀態", "資料狀態" in step2, "步驟 2 沒提資料狀態")
    tt = tpl.read_text(encoding="utf-8")
    s7 = tt.split("## 7. 平行 panel 派工", 1)[-1].split("\n## ", 1)[0] if "## 7. 平行 panel 派工" in tt else ""
    check("⑤§7 平行 panel 節有分流句", "只留給正確性" in s7, "§7 沒寫五個新子題只留給正確性席")


def t_init_writes_config_skeleton():
    """[消費專案接入靜默失效 S1]init 產設定骨架:單語言依偵測、多語言走多平台格式、認不出寫說明;
    骨架標示「推測」;既有設定不覆寫;★產出的必須是合法 JSON★(寫成帶 // 註解的檔會讓整份設定解析失敗)。
    翻紅釘:把 SYMBOL_PROFILES 的 swift 條目拿掉(_stack_guess 反查自它)→ ①翻紅。"""
    import json as _j
    m = _load_lumos_inproc()
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        for n in range(4):
            (root / f"F{n}.swift").write_text("import Foundation\n", encoding="utf-8")
        m._init_config_skeleton(root)
        cfg = root / ".lumos" / "config.json"
        data = _j.loads(cfg.read_text(encoding="utf-8"))   # 合法 JSON 才 parse 得動
        check("①單語言:猜到 swift 的兩個 profile", data.get("test_profile") == "swift-xctest" and data.get("symbol_profile") == "swift", str(data))
        check("①骨架標示是推測的、要人確認", "_請先確認" in data and "推測" in _j.dumps(data, ensure_ascii=False), str(list(data)))
        _rc = data["test"]["run_cmd"]
        check("①測試指令是轉接指令、結尾用 {method},沒有要人填的測試模組與類別", _rc.startswith("{LUMOS} xcodebuild-test --scheme ") and _rc.endswith(" --test {method}") and "/" not in _rc, _rc)
        check("①load_test_profile 讀回來認得 .swift", ".swift" in m.load_test_profile(root).get("exts"), str(m.load_test_profile(root).get("exts")))
        before = cfg.read_text(encoding="utf-8")
        m._init_config_skeleton(root)
        check("②既有設定不覆寫", cfg.read_text(encoding="utf-8") == before, "被覆寫了")
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        for n in range(4):
            (root / f"A{n}.swift").write_text("x\n", encoding="utf-8")
            (root / f"B{n}.ts").write_text("x\n", encoding="utf-8")
        m._init_config_skeleton(root)
        data = _j.loads((root / ".lumos" / "config.json").read_text(encoding="utf-8"))
        check("③多語言走多平台格式(不挑一個猜)", "platforms" in data and len(data["platforms"]) >= 2 and "default_platform" in data, str(list(data)))
    with tempfile.TemporaryDirectory() as d:
        # ★五種語言就要五個平台★(2026-09-12 多語言驗證 repo 實撞:原本 ranked[:3] 只列三個,
        # 其餘語言的測試靜靜掃不到,而掃不到的症狀是合約綁不上、閘靜默放行,不是報錯)。
        root = Path(d)
        for ext in ("swift", "ts", "py", "java", "kt"):
            for n in range(3):
                (root / f"S{n}.{ext}").write_text("x\n", encoding="utf-8")
        m._init_config_skeleton(root)
        data = _j.loads((root / ".lumos" / "config.json").read_text(encoding="utf-8"))
        fams = set(data.get("platforms", {}))
        check("③五種語言全部列進平台表(不是只留前三名)",
              fams == {"swift", "node", "python", "java", "kotlin"}, str(sorted(fams)))
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "a.rs").write_text("x\n", encoding="utf-8")
        m._init_config_skeleton(root)
        data = _j.loads((root / ".lumos" / "config.json").read_text(encoding="utf-8"))
        check("④認不出:留空並寫說明,不亂猜", data.get("test_profile") == "" and "_說明" in data, str(data))


def t_init_gitignore_matches_design():
    """[消費專案接入靜默失效 S6]init 的兩份忽略設定要跟設計一致:治理帳★不在★忽略清單(CI 唯一路徑)、
    本機留痕目錄★要★忽略(per-machine 狀態);既有的不覆寫。翻紅釘:把 governance/.gitignore 那段拿掉 → ②翻紅。"""
    import subprocess as _sp
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        _sp.run(["git", "init", "-q", str(root)])
        _sp.run([sys.executable, GRAPHCTL, "init", "--name", "x", "--no-hooks"], cwd=str(root), capture_output=True, text=True)
        docs_ig = (root / "docs" / ".gitignore").read_text(encoding="utf-8")
        check("①治理帳不在忽略清單(CI 靠它讀留痕與表態)",
              all(l.strip() != ".governance-log.jsonl" for l in docs_ig.splitlines()), docs_ig)
        check("①其餘本機流水帳照舊忽略", ".canary-log.jsonl" in docs_ig and ".usage-log.jsonl" in docs_ig, docs_ig)
        gov_ig = root / "governance" / ".gitignore"
        check("②本機留痕目錄要忽略(per-machine 狀態不版控)",
              gov_ig.exists() and "code-loop/" in gov_ig.read_text(encoding="utf-8"), str(gov_ig))
        # ★hook 事件流水也是 per-machine★(2026-09-09 補):第一版漏了它,第一個接入的真專案
        # 因此把 hook-events.jsonl 提交進版控——工具鏈自己的根目錄忽略清單一直都有這條。
        check("②hook 事件流水也要忽略(同一類 per-machine 狀態)",
              "runtime/" in gov_ig.read_text(encoding="utf-8"), gov_ig.read_text(encoding="utf-8"))
        gov_ig.write_text("# 我自己的\ncode-loop/\n", encoding="utf-8")
        _sp.run([sys.executable, GRAPHCTL, "init", "--name", "x", "--no-hooks"], cwd=str(root), capture_output=True, text=True)
        check("③既有忽略設定不覆寫", "我自己的" in gov_ig.read_text(encoding="utf-8"), gov_ig.read_text(encoding="utf-8"))


def t_bound_tests_rejects_unfilterable_cmd():
    """[消費專案接入靜默失效 S7]★閘不得把「指令回成功」當「測試跑過」★:測試指令對一個不存在的測試名
    也回 0 → 判 unfilterable、不報綠。這是 2026-09-09 在真 iOS 專案上實測到的假綠(xcodebuild 跑 0 支仍回 0)。
    翻紅釘:拔掉 _bound_tests_filter_probe 的呼叫 → ②翻紅。"""
    m = _load_lumos_inproc()
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        ok, why = m._bound_tests_filter_probe(root, "true {method}")
        check("①對不存在的測試名也回 0 → 判不可信", ok is False and "假綠" in why, f"{ok} {why}")
        ok2, why2 = m._bound_tests_filter_probe(root, "false {method}")
        check("①回非零 → 判可信(分得出找不到測試)", ok2 is True, f"{ok2} {why2}")
        ok3, why3 = m._bound_tests_filter_probe(root, "true")
        check("①沒有 {method} 佔位符 → 整套跑,不在這條判", ok3 is True and "整套" in why3, f"{ok3} {why3}")
    with tempfile.TemporaryDirectory() as d:
        dd = _mk_bound_tests_repo(d, run_cmd="python3 tests/always_ok.py {method}")
        # 這支假執行器不管傳什麼都回 0——就是「沒有過濾能力」的樣子。
        # ★先建檔再算範圍★:fixture 最後一筆 commit 才是動到 app/pay.py 的那筆,
        # 新增檔案要塞進同一筆,否則 HEAD~1..HEAD 變成只有這個新檔、固定席落空。
        (dd / "tests" / "always_ok.py").write_text("import sys\nsys.exit(0)\n", encoding="utf-8")
        import subprocess as _sp
        _sp.run(["git", "add", "-A"], cwd=str(dd))
        _sp.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--amend", "--no-edit"], cwd=str(dd))
        v = m._bound_tests_check(dd, "HEAD~1..HEAD")
        check("②端到端:沒有過濾能力的指令 → 不是 green 而是 unfilterable",
              v["status"] == "unfilterable" and "無法確認測試真的跑過" in v["reason"], str(v)[:220])


def t_bound_tests_explains_no_pins():
    """[消費專案接入靜默失效 S4]零覆蓋不再靜默:三種來源(沒節點引用/沒綁測試/找不到知識庫)各自出聲,
    而且訊息帶既有關鍵字(否則會被 pre-push 對 code-loop check 輸出的 grep 過濾器吞掉)。
    翻紅釘:把 _BOUND_ZERO_REASONS 那段印出拿掉 → ②翻紅。"""
    m = _load_lumos_inproc()
    check("①五種零覆蓋來源各有一句人話", set(m._BOUND_ZERO_REASONS) == {"no-vault", "no-pins", "no-contract", "no-bound", "diff-unavailable"},
          str(list(m._BOUND_ZERO_REASONS)))
    for k, v in m._BOUND_ZERO_REASONS.items():
        check(f"①{k} 的說明不是代號、講得出後果或下一步", len(v) > 15 and k not in v, v)
    with tempfile.TemporaryDirectory() as d:
        import subprocess as _sp
        root = Path(d)
        _sp.run(["git", "init", "-q", str(root)])
        (root / "a.py").write_text("x = 1\n", encoding="utf-8")
        _sp.run(["git", "add", "-A"], cwd=str(root))
        _sp.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "x"], cwd=str(root))
        r = _sp.run([sys.executable, GRAPHCTL, "bound-tests", "--diff", "HEAD", "--repo", str(root), "--advisory"], capture_output=True, text=True)
        out = r.stdout + r.stderr
        check("②沒有知識庫時真的印出來(不再回 0 不印字)",
              "受波及合約測試" in out and "找不到知識庫" in out, (out[-200:] or "(空)"))
        check("②訊息帶 pre-push 過濾器認得的關鍵字", "提醒" in out or "受波及合約測試" in out, (out[-160:] or "(空)"))


def t_bound_tests_zero_kinds_listed_in_docs():
    """[代碼審 code-CSharp問題單提示批 r1 a3] 合約測試閘的零覆蓋狀態(_BOUND_ZERO_REASONS 的鍵)會寫進治理帳當類別,
    手冊 reference.md 那一列與 Systems/bound-tests-gate〈帳的類別〉兩處列帳類別的地方都要寫到每一種——新加一種狀態時漏改說明,這支紅。
    diff-unavailable 已經沒有來源(只留著對照舊帳),不要求。翻紅釘:任一處拿掉 no-contract → 紅。"""
    m = _load_lumos_inproc()
    repo = Path(GRAPHCTL).resolve().parents[1]
    ref = (repo / "skills" / "lumos-project-notes" / "reference.md").read_text(encoding="utf-8")
    row = next((ln for ln in ref.splitlines() if "lumos bound-tests --diff" in ln and "帳的類別" in ln), "")
    gate = (repo / "docs" / "lumos-toolchain-knowledge" / "Systems" / "bound-tests-gate.md").read_text(encoding="utf-8")
    sec = gate.split("## 帳的類別", 1)[1].split("\n## ", 1)[0] if "## 帳的類別" in gate else ""
    for k in sorted(set(m._BOUND_ZERO_REASONS) - {"diff-unavailable"}):
        check(f"reference.md 受波及合約測試那一列的帳類別有 {k}", re.search(r"(?<![\w-])" + re.escape(k) + r"(?![\w-])", row) is not None, row[-300:])
        check(f"Systems/bound-tests-gate〈帳的類別〉有 `{k}`", f"`{k}`" in sec, sec[:300])


def t_bound_tests_no_contract_vs_no_pins():
    """[Issues/波及計算不讀開頭欄位登記的檔而新開的家節點看不到] 「沒有節點引用」跟「有節點引用、但那些節點沒有合約」分開講:
    改到的檔被一篇沒有合約的筆記正文寫到 → no-contract(講有節點、沒合約);改到的檔沒有任何筆記寫到 → no-pins(講沒有節點引用);
    合約帶著但沒綁測試照舊是 no-bound。三種各走真的 impact --diff 與 bound-tests 指令。
    翻紅釘:no-contract 那條判斷拿掉 → ①退回 no-pins 印「沒有任何節點引用」;判斷不看 kind 只看有沒有結果 → ②(只有事故或間接)紅。"""
    import subprocess as _sp
    import shutil
    roots = []
    try:
        def run(root):
            r = _sp.run([sys.executable, GRAPHCTL, "bound-tests", "--diff", "HEAD~1..HEAD", "--repo", str(root), "--advisory"],
                        capture_output=True, text=True)
            return r.stdout + r.stderr

        def repo(nodes):
            root = _nh_repo()
            roots.append(root)
            _nh_file(root, "src/pay.py")
            _nh_file(root, "src/other.py")
            for name, kw in nodes:
                _nh_node(root, name, **kw)
            _nh_commit(root, "base")
            _nh_file(root, "src/pay.py", "x = 2\n")
            _nh_commit(root, "change")
            return root
        m = _load_lumos_inproc()
        out = run(repo([("計價", {"about": ["src/pay.py"], "body": "計價寫在 `src/pay.py`。"})]))
        check("①改到的檔有一篇沒合約的筆記寫到 → 講「有節點引用、但沒有合約」,不講「沒有任何節點引用」",
              m._BOUND_ZERO_REASONS["no-contract"] in out and "沒有任何節點引用" not in out, out[-300:])
        root = repo([("別的", {"about": ["src/other.py"], "body": "別的寫在 `src/other.py`。"})])
        out = run(root)
        check("②改到的檔沒有任何筆記寫到 → 照舊講「沒有任何節點引用」", m._BOUND_ZERO_REASONS["no-pins"] in out, out[-300:])
        got = m._bound_tests_for_diff(root, "HEAD~1..HEAD", payload={"results": [{"node": "Issues/x.md", "kind": "incident", "pinned": True, "contract": None},
                                                                               {"node": "Systems/y.md", "kind": "indirect", "pinned": False, "contract": None}]})
        check("②只有事故與間接節點(沒有直接引用、也不是家)→ 照舊是 no-pins", got == ([], "no-pins"), str(got))
        got = m._bound_tests_for_diff(root, "HEAD~1..HEAD", payload={"results": [{"node": "Systems/y.md", "kind": "home", "pinned": True, "home": True,
                                                                                "contract": None}]})
        check("③只有沒合約的家 → no-contract", got == ([], "no-contract"), str(got))
        out = run(repo([("計價", {"about": ["src/pay.py"], "body": "計價寫在 `src/pay.py`。",
                                 "summary": "KEY:★INVARIANT★ 金額不能是負的"})]))
        check("④有合約但沒綁測試 → 照舊是 no-bound 那句", m._BOUND_ZERO_REASONS["no-bound"] in out, out[-300:])
    finally:
        for r in roots:
            shutil.rmtree(r, ignore_errors=True)


def t_doctor_stack_skips_gradle_build_scripts():
    """Gradle 建置腳本(*.gradle.kts)不算成掃不到的測試檔(Issues/doctor把gradle建置腳本算成掃不到的測試檔)。
    輸入:①小 Android 專案:三支建置腳本(build.gradle.kts、settings.gradle.kts、app/build.gradle.kts)+ 兩支 .kt,測試設定 kotlin-junit,跑 doctor
    ②對照:同樣設定,但三支是一般 Kotlin 腳本(scripts/*.kts,不是建置腳本)。
    預期:①doctor 不唸 .kts;②照唸(只排建置腳本,不是整個 .kts 副檔名一起不數)。"""
    import json as _j, subprocess as _sp
    m = _load_lumos_inproc()
    root = _nh_repo(cfg={"test_profile": "kotlin-junit", "symbol_profile": "kotlin"})
    for rel in ("build.gradle.kts", "settings.gradle.kts", "app/build.gradle.kts"):
        _nh_file(root, rel, "plugins {}\n")
    for rel in ("app/src/main/java/a/Main.kt", "app/src/test/java/a/MainTest.kt"):
        _nh_file(root, rel, "class X\n")
    _nh_commit(root, "android")
    r = _sp.run([sys.executable, GRAPHCTL, "doctor", "--verbose"], capture_output=True, text=True, cwd=str(root))
    out = r.stdout + r.stderr
    check("★前置★ doctor 跑完沒崩", r.returncode in (0, 1) and "Traceback" not in out, out[-600:])
    check("★前置★ 掃描真的看到專案的 .kt(不是整段沒跑)", m._stack_ext_counts(root).get(".kt") == 2, str(m._stack_ext_counts(root)))
    check("三支 Gradle 建置腳本:doctor 不唸 .kts 掃不到", "個 .kts 檔" not in out, out[-1200:])
    other = _nh_repo(cfg={"test_profile": "kotlin-junit", "symbol_profile": "kotlin"})
    for i in range(3):
        _nh_file(other, f"scripts/tool{i}.kts", "println(1)\n")
    _nh_file(other, "app/Main.kt", "class X\n")
    msgs = m._profile_stack_mismatch(other)
    check("對照:三支一般 .kts 腳本照唸", any(".kts" in x for x in msgs), str(msgs))


def t_doctor_profile_mismatch_hint():
    """[消費專案接入靜默失效 S2]設定的技術棧跟 repo 實際程式碼不符要出聲,★不論值來自預設或設定檔★
    (寫成「跟預設不符」會被 init 產出的骨架抵銷);相符時不出聲;沒有 repo 時靜默不炸。
    翻紅釘:把判準改回「只在沒有設定檔時檢查」 → ②翻紅。"""
    import json as _j
    m = _load_lumos_inproc()
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        for n in range(4):
            (root / f"F{n}.swift").write_text("x\n", encoding="utf-8")
        check("①完全沒設定(吃 C# 預設)+ 一堆 swift → 出聲",
              any(".swift" in x for x in m._profile_stack_mismatch(root)), str(m._profile_stack_mismatch(root)))
        (root / ".lumos").mkdir()
        (root / ".lumos" / "config.json").write_text(_j.dumps({"test_profile": "csharp-xunit", "symbol_profile": "csharp"}), encoding="utf-8")
        check("②設定檔寫死錯的值也要出聲(不是只看預設)",
              any(".swift" in x for x in m._profile_stack_mismatch(root)), str(m._profile_stack_mismatch(root)))
        (root / ".lumos" / "config.json").write_text(_j.dumps({"test_profile": "swift-xctest", "symbol_profile": "swift"}), encoding="utf-8")
        check("③設對了 → 不出聲", m._profile_stack_mismatch(root) == [], str(m._profile_stack_mismatch(root)))
    check("④沒有 repo(vault 不在 git 底下)→ 靜默不炸", m._profile_stack_mismatch(None) == [], "應該回空 list")
    # ⑤多平台格式(2026-09-10 pos-guest 首個多平台消費專案實撞):平台表裡的 profile 欄位
    # 存的是「攤開後的 profile 物件」不是名字,這裡照名字去查表就會拿 dict 當 key 直接炸,
    # 整支 doctor 中斷在 [S3] 那一段。翻紅釘:把 pe.get("profile") 改回丟進 TEST_PROFILES.get()。
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        for n in range(4):
            (root / f"F{n}.swift").write_text("x\n", encoding="utf-8")
        (root / ".lumos").mkdir()
        (root / ".lumos" / "config.json").write_text(_j.dumps({
            "default_platform": "ios",
            "platforms": {"ios": {"profile": "swift-xctest", "root": "."}},
            "symbol_profile": "swift"}), encoding="utf-8")
        try:
            msgs5 = m._profile_stack_mismatch(root)
            ok5, why5 = True, str(msgs5)
        except Exception as e:
            ok5, why5 = False, f"炸了:{type(e).__name__}: {e}"
        check("⑤多平台設定不得炸,而且設對了要安靜", ok5 and msgs5 == [], why5)
        (root / ".lumos" / "config.json").write_text(_j.dumps({
            "default_platform": "node",
            "platforms": {"node": {"profile": "node-jest", "root": "."}},
            "symbol_profile": "swift"}), encoding="utf-8")
        check("⑥多平台設定挑錯測試工具照樣要出聲",
              any(".swift" in x for x in m._profile_stack_mismatch(root)), str(m._profile_stack_mismatch(root)))


def t_bound_tests_unproven_blocks_push():
    """[消費專案接入靜默失效 S7 · 2026-09-09 r1 折入]★「指令回成功但證不出跑過」要跟紅一樣擋★。

    為什麼要有這支:第一版只把狀態從 green 換成 unfilterable、印一行到 stderr,
    而真正決定推送擋不擋的那支只認 red——所以「假綠改成擋」當時是假的,實際上只換了一行字。
    這支同時釘住新的主力證據:不靠退出碼,改看測試工具自己的輸出有沒有說「執行了 N 支」。

    現場:假執行器對不存在的測試名回非零(所以舊的冒煙測試會判它★可信★),
    但成功時什麼摘要都不印——正是 xcodebuild -quiet 的形態(跑 1 支跟跑 0 支輸出一模一樣)。
    翻紅釘:把擋的條件改回只認 red → ②翻紅;把 _RAN_EVIDENCE 的 python 那條拿掉 → ①翻紅。"""
    m = _load_lumos_inproc()
    import subprocess as _sp
    with tempfile.TemporaryDirectory() as d:
        dd = _mk_bound_tests_repo(d, run_cmd="python3 tests/silent_ok.py {method}")
        (dd / "tests" / "silent_ok.py").write_text(
            "import sys\n"
            "m = sys.argv[1] if len(sys.argv) > 1 else ''\n"
            "if m and m != 't_pay_ok':\n"
            "    sys.exit(2)\n"          # 分得出「找不到測試」→ 冒煙測試會判它可信
            "sys.exit(0)\n",             # 但成功時一個字都不印 → 證不出真的跑過
            encoding="utf-8")
        _sp.run(["git", "add", "-A"], cwd=str(dd))
        _sp.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--amend", "--no-edit"], cwd=str(dd))
        ok, why = m._bound_tests_filter_probe(dd, "python3 tests/silent_ok.py {method}")
        check("★前置★ 現場成立:舊的冒煙測試判這支指令是可信的(所以抓不到這種假綠)", ok is True, why)
        v = m._bound_tests_check(dd, "HEAD~1..HEAD")
        check("①回成功但輸出裡看不到跑過幾支 → 不是 green,是 unfilterable",
              v["status"] == "unfilterable" and "看不到有跑過任何測試" in v["reason"], str(v)[:220])
        verdict = m._codeloop_guard_verdict(dd, diff_range="HEAD~1..HEAD")
        check("②推送真的被擋下來(不是只印一行提醒)",
              verdict.get("blocked") is True and "無法確認測試真的跑過" in verdict.get("reason", ""),
              str(verdict)[:220])
        verdict_adv = m._codeloop_guard_verdict(dd, diff_range="HEAD~1..HEAD", bound_advisory=True)
        check("③低風險那條照舊只提醒不擋(比照紅測試的 2026-09-07 人裁)",
              verdict_adv.get("blocked") is not True, str(verdict_adv)[:180])
    with tempfile.TemporaryDirectory() as d2:
        dd2 = _mk_bound_tests_repo(d2)   # 預設假執行器會印「1 passed in 0.01s」
        v2 = m._bound_tests_check(dd2, "HEAD~1..HEAD")
        check("④輸出裡說得出跑了幾支的,照樣報綠(不是一律擋)", v2["status"] == "green", str(v2)[:180])
    # ★整套跑也要驗★(r2 f5):第一版跳過整套跑那條路,理由是「沒有只跑這一支可言」;
    # 那擋不住「整套跑但那一支被 skip 掉、還是 exit 0」——審查席用假執行器實測到現制照樣報綠。
    with tempfile.TemporaryDirectory() as d3:
        dd3 = _mk_bound_tests_repo(d3, run_cmd="python3 tests/whole_skip.py")   # 無 {method}=整套跑
        (dd3 / "tests" / "whole_skip.py").write_text(
            "print('t_pay_ok: SKIPPED (flaky, disabled by team)')\n", encoding="utf-8")
        _sp.run(["git", "add", "-A"], cwd=str(dd3))
        _sp.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--amend", "--no-edit"], cwd=str(dd3))
        v3 = m._bound_tests_check(dd3, "HEAD~1..HEAD")
        check("⑤整套跑但一支都沒執行 → 也不准報綠", v3["status"] == "unfilterable", str(v3)[:200])
    # ★截斷不得把證據砍掉★(r2 f1):輸出超過上限時 _kill_cap 砍中段,證據若落在中段就會
    # 誤判成「證不出跑過」而擋下一支真的跑過的測試。
    big = ("noise\n" * 40000) + "1 passed in 0.01s\n" + ("noise\n" * 40000)
    capped = m._kill_cap(big, keep_re=m._RAN_EVIDENCE["python"]["re"])
    check("⑥證據行落在被砍掉的中段時,截斷要把它留下來",
          m._ran_evidence_check("python", capped)[0] is True, capped[:120] + " … " + capped[-120:])
    check("⑥沒帶樣式時行為不變(截斷仍會砍掉中段)",
          m._ran_evidence_check("python", m._kill_cap(big))[0] is False, "沒帶 keep_re 卻留住了")


def t_code_loop_check_speaks_about_unproven():
    """[消費專案接入靜默失效 S7 · 2026-09-09 r2 f2/f3,blocker]★決定擋不擋跟決定講什麼是兩個地方★。

    出身:判定那支已經把「證不出跑過」併進擋的條件,但真正把訊息印給人看的 cmd_code_loop
    只認 green/red——低風險推送因此在假綠上★一個字都不印★就放行,高風險擋下時也看不到
    逃生指令。改了判定一定要回頭看列印分流。
    翻紅釘:把列印分流的 unfilterable 那一支拿掉 → ①②都翻紅。"""
    m = _load_lumos_inproc()
    import subprocess as _sp, io as _io, contextlib as _ctx
    with tempfile.TemporaryDirectory() as d:
        dd = _mk_bound_tests_repo(d, run_cmd="python3 tests/silent_ok.py {method}")
        (dd / "tests" / "silent_ok.py").write_text(
            "import sys\n"
            "m = sys.argv[1] if len(sys.argv) > 1 else ''\n"
            "if m and m != 't_pay_ok':\n"
            "    sys.exit(2)\n"
            "sys.exit(0)\n", encoding="utf-8")
        _sp.run(["git", "add", "-A"], cwd=str(dd))
        _sp.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--amend", "--no-edit"], cwd=str(dd))

        def _run(advisory):
            out, err = _io.StringIO(), _io.StringIO()
            with _ctx.redirect_stdout(out), _ctx.redirect_stderr(err):
                rc = m.cmd_code_loop("check", repo=str(dd), diff_range="HEAD~1..HEAD",
                                     bound_advisory=advisory)
            return rc, out.getvalue() + err.getvalue()

        rc_a, txt_a = _run(True)
        check("★前置★ 現場成立:這一筆真的是「證不出跑過」",
              m._codeloop_guard_verdict.last_bound.get("status") == "unfilterable",
              str(m._codeloop_guard_verdict.last_bound)[:160])
        check("①低風險推送不擋,但★必須出聲★(不能一個字都不印就放行)",
              rc_a == 0 and "無法確認測試真的跑過" in txt_a, f"rc={rc_a} 輸出={txt_a[:300]}")
        check("①而且要講明「只提醒不擋」,免得人以為它守住了",
              "只提醒不擋" in txt_a, txt_a[:300])

        rc_b, txt_b = _run(False)
        check("②擋下時要給得出逃生指令(紅測試有,這條原本沒有)",
              "--skip-bound-tests" in txt_b and "--note" in txt_b, f"rc={rc_b} 輸出={txt_b[:400]}")
        check("②而且要講清楚後果,不是只丟一句狀態名",
              "一支都沒跑" in txt_b, txt_b[:400])


def t_stack_guess_derived_from_canonical_tables():
    """[消費專案接入靜默失效 S1 · 2026-09-09 r1 架構對齊席 f4]★猜技術棧的對照表必須反查自正典兩張表★。

    出身:第一版手打了第三份「副檔名→profile」對照,結果 `.vue` 寫成 symbol_profile "vue"、
    `.dart` 寫成 "dart",而正典的 SYMBOL_PROFILES 根本沒有這兩個鍵——init 猜中語言、
    卻把設定寫壞,之後每次讀設定都印一行「未知 symbol_profile」再退回 C#,沒人知道為什麼。
    翻紅釘:在 _stack_guess() 的結果裡塞一個 SYMBOL_PROFILES 沒有的值 → ①翻紅。"""
    m = _load_lumos_inproc()
    g = m._stack_guess()
    bad = [f"{e}:test={v['test']}" for e, v in g.items() if v["test"] and v["test"] not in m.TEST_PROFILES]
    bad += [f"{e}:symbol={v['symbol']}" for e, v in g.items() if v["symbol"] and v["symbol"] not in m.SYMBOL_PROFILES]
    check("①猜出來的每個值都是正典表裡真的有的 profile 名", not bad, "; ".join(bad))
    # ★這條的舉例換過一次(2026-09-13)★:原本拿 `.dart` 當「正典沒認領」的例子,而 Flutter 補棧
    # 之後 `.dart` 有自己的符號 profile 了,例子失效——**這不是測試寫錯,是純新增動到了邊界**。
    # 換成當下仍未被認領的 `.jsx`;斷言的意思沒變:沒人認領就留空,不准硬湊一個表裡沒有的名字。
    # ★又換一次(2026-10-15)★:React 補棧讓 typescript 收了 `.jsx`,符號那邊已經沒有沒人認領的副檔名,
    # 改看測試那邊:`.vue` 沒有任何測試 profile 認領,test 要留空。
    check("②正典沒認領就留空,不硬湊一個不存在的值",
          g[".vue"]["symbol"] in m.SYMBOL_PROFILES and g[".vue"]["test"] == "", str(g[".vue"]))
    check("②被補上 profile 的副檔名就要指到正典裡真的有的那個(Flutter 補棧 2026-09-13)",
          g[".dart"]["symbol"] == "dart" and "dart" in m.SYMBOL_PROFILES, str(g[".dart"]))
    check("③`.js` 挑到跟它的測試 profile 同語言的那個符號 profile(不是清單裡碰巧排前面的)",
          (g[".js"]["test"], g[".js"]["symbol"]) == ("node-jest", "typescript"), str(g[".js"]))
    for ext in (".swift", ".kt", ".cs", ".py"):
        check(f"④{ext} 兩個 profile 都猜得出來", bool(g[ext]["test"]) and bool(g[ext]["symbol"]), str((ext, g[ext])))
    # ★猜得弱要自己招★(r2 f4):.vue/.sql/.ps1 只是碰巧被 csharp 的清單收了,不代表那是 C# 專案。
    check("⑤只是被別人的清單碰巧收進去的,要標成弱猜",
          g[".vue"]["symbol_weak"] and g[".sql"]["symbol_weak"] and not g[".cs"]["symbol_weak"],
          str({e: g[e] for e in (".vue", ".sql", ".cs")}))
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        for i in range(6):
            (root / f"c{i}.vue").write_text("<template></template>\n", encoding="utf-8")
        m._init_config_skeleton(root)
        import json as _j
        cfg = _j.loads((root / ".lumos" / "config.json").read_text(encoding="utf-8"))
        sp = cfg.get("symbol_profile") or (cfg.get("platforms") and "")
        check("⑤產出的骨架讀得回來、而且不會印「未知 symbol_profile」",
              (not sp) or sp in m.SYMBOL_PROFILES, str(cfg)[:200])


def t_bound_filter_cache_uses_trusted_dir():
    """[2026-09-09 r1 兩席同判]過濾能力快取要走跟鄰居同一支私有目錄信任檢查,而且要會過期。

    出身:同一個 ~/.cache/lumos/ 底下的鄰居快取寫入前都呼叫 _trusted_private_dir
    (2026-09-06 全 repo 審視修過的漂移);新的 bound-filter 只裸 mkdir + 寫檔,
    是同一種漂移第三次發生。快取內容直接決定合約測試閘報不報綠,不是裝飾性的。
    翻紅釘:把 _bound_tests_filter_probe 裡的 _trusted_private_dir 判斷拿掉 → ②翻紅。"""
    m = _load_lumos_inproc()
    import os as _os
    check("①快取 key 帶判定規則版本(規則改版舊快取自然 miss)", bool(m._FILTER_PROBE_SCHEMA), "沒有 schema 欄位")
    # ★真的要跑的時候要出聲★(r2 架構席 f4):既有 linter 把「真的跑一次」拆成要顯式旗標才觸發;
    # 這支不拆(跑使用者的測試指令本來就是這道閘的本職),但不得偷偷跑。
    import io as _io2, contextlib as _ctx2
    with tempfile.TemporaryDirectory() as _w:
        _e = _io2.StringIO()
        with _ctx2.redirect_stderr(_e):
            m._bound_tests_filter_probe(Path(_w), "true {method}")
        check("①真的多跑一次時要講出來,不能是看不到的隱形執行",
              "多跑它一次" in _e.getvalue(), _e.getvalue()[:200])
    check("①快取有保鮮期(測試工具升級會讓判定翻面,而指令文字不變)",
          isinstance(m._FILTER_PROBE_TTL, int) and m._FILTER_PROBE_TTL > 0, str(getattr(m, "_FILTER_PROBE_TTL", None)))
    old_home = _os.environ.get("HOME")
    with tempfile.TemporaryDirectory() as home:
        try:
            _os.environ["HOME"] = home
            cache_dir = Path(home) / ".cache" / "lumos" / "bound-filter"
            cache_dir.mkdir(parents=True)
            with tempfile.TemporaryDirectory() as work:
                m._bound_tests_filter_probe(Path(work), "true {method}")
                wrote_ok = list(cache_dir.glob("*.json"))
                check("①正常權限下會寫快取(不然下面測不到差別)", len(wrote_ok) == 1, str(wrote_ok))
                for f in wrote_ok:
                    f.unlink()
                cache_dir.chmod(0o777)          # group/other 可寫=不可信
                m._bound_tests_filter_probe(Path(work), "true {method}")
                check("②目錄不可信時不寫快取(不在別人動得了的目錄上留判定)",
                      not list(cache_dir.glob("*.json")), str(list(cache_dir.glob("*.json"))))
                cache_dir.chmod(0o700)
                # ★讀取端也要走同一支檢查★(r2 f6):第一版只有寫入端走共用檢查,
                # 讀取端裸查檔案自己的 uid/權限——目錄被換掉時照樣讀得到別人塞的判定。
                m._bound_tests_filter_probe(Path(work), "false {method}")   # 先種一筆「可信」進快取
                seeded = list(cache_dir.glob("*.json"))
                check("★前置★ 現場成立:快取裡真的有一筆讀得到的判定",
                      len(seeded) == 1 and m._bound_tests_filter_probe(Path(work), "false {method}")[0] is True,
                      str(seeded))
                cache_dir.chmod(0o777)
                import json as _js
                _js.dump({"trustworthy": False, "why": "別人塞的"}, open(seeded[0], "w"))
                ok3, _why3 = m._bound_tests_filter_probe(Path(work), "false {method}")
                check("③目錄不可信時★不採信★快取裡的判定(重跑一次而不是照讀)",
                      ok3 is True, f"讀到了別人塞的判定:{ok3} {_why3}")
                cache_dir.chmod(0o700)
                # ★保鮮期真的會過期★(r2 f7):原本只斷言常數是正整數,判斷條件被改壞不會翻紅。
                for f in cache_dir.glob("*.json"):
                    f.unlink()
                m._bound_tests_filter_probe(Path(work), "true {method}")
                stale = list(cache_dir.glob("*.json"))[0]
                _js.dump({"trustworthy": False, "why": "舊判定"}, open(stale, "w"))
                import os as _o2, time as _t2
                fresh = _t2.time() - (m._FILTER_PROBE_TTL - 3600)      # 還在保鮮期內
                _o2.utime(stale, (fresh, fresh))
                check("④保鮮期內照讀快取(不然下面測不到差別)",
                      m._bound_tests_filter_probe(Path(work), "true {method}")[1] == "舊判定",
                      "保鮮期內卻沒讀快取")
                expired = _t2.time() - (m._FILTER_PROBE_TTL + 3600)    # 過期
                _o2.utime(stale, (expired, expired))
                check("④過期就重探,不照讀舊判定(測試工具升級會讓判定翻面,而指令文字不變)",
                      m._bound_tests_filter_probe(Path(work), "true {method}")[1] != "舊判定",
                      "過期了還在讀舊判定")
        finally:
            if old_home is None:
                _os.environ.pop("HOME", None)
            else:
                _os.environ["HOME"] = old_home


def t_init_additive_setup_reaches_existing_projects():
    """[2026-09-09 r1 架構對齊席 f2]設定骨架與本機留痕的忽略設定,★既有專案也要拿得到★。

    出身:這兩樣本來寫在 scaffold 裡,而 scaffold 開頭就是「vault 已存在 → return」,
    外層 cmd_init 又對「已有 vault 且沒帶 --force」更早 return。兩層 guard 的用意都是
    保護既有 vault 的內容不被覆寫,但新產出借用同一把鎖等於被連坐——
    ★最需要這兩樣的既有消費專案,不論怎麼跑 init 都拿不到★。
    翻紅釘:把 _init_additive_setup 搬回 _scaffold_project 裡 → ②翻紅。"""
    m = _load_lumos_inproc()
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "docs" / "x-knowledge" / "MOC").mkdir(parents=True)   # 假裝是既有專案
        for i in range(5):
            (root / f"F{i}.swift").write_text("import Foundation\n", encoding="utf-8")
        m._scaffold_project(root, "x")
        check("①既有 vault 照舊不被覆寫(保護資料的行為沒變)",
              not (root / ".lumos" / "config.json").exists(), "scaffold 不該自己產設定")
        m._init_additive_setup(root)
        check("②既有專案拿得到設定骨架", (root / ".lumos" / "config.json").exists(), "沒有 config.json")
        check("②既有專案拿得到本機留痕的忽略設定",
              (root / "governance" / ".gitignore").exists(), "沒有 governance/.gitignore")
        before = (root / ".lumos" / "config.json").read_text(encoding="utf-8")
        m._init_additive_setup(root)
        check("③再跑一次不覆寫已經有的東西",
              (root / ".lumos" / "config.json").read_text(encoding="utf-8") == before, "被覆寫了")


def t_doctor_s3_ignores_vendored_toolchain():
    """[消費專案接入靜默失效 S3]算「這個專案是什麼技術棧」時,★不能把 lumos 自己安裝進來的檔算進去★。

    2026-09-10 在一個小的 Vue 專案上實撞:lumos init 會把自己的 CLI、自己的測試檔、
    五支 hook 一起複製到消費專案的 scripts/ 底下,那是八個 .py。專案自己只有六個 .js,
    於是健檢反過來唸「你有 8 個 .py 但測試設定認的是 .js」——證據全是 lumos 自己的檔,
    而且愈小的專案愈容易被唸。翻紅釘:把跳過清單拿掉 → ②翻紅。"""
    import json as _j
    m = _load_lumos_inproc()
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "src").mkdir()
        for n in range(6):
            (root / "src" / f"m{n}.js").write_text("export const x = 1\n", encoding="utf-8")
        (root / ".lumos").mkdir()
        (root / ".lumos" / "config.json").write_text(
            _j.dumps({"test_profile": "node-jest", "symbol_profile": "typescript"}), encoding="utf-8")
        check("①還沒安裝工具鏈時本來就安靜(基準線)",
              not any(".py" in x for x in m._profile_stack_mismatch(root)),
              str(m._profile_stack_mismatch(root)))
        # 照 _VENDORED_TOOLKIT + 兩個目錄鋪出 lumos init 真的會放進去的東西
        for rel in m._VENDORED_TOOLKIT:
            f = root / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("# lumos\n", encoding="utf-8")
        # 用工具★確實安裝★的那幾支 hook 檔名(跳過清單只認精確檔名,2026-09-10 r1 改)
        for rel in m._VENDORED_TREE_FILES:
            f = root / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("# hook\n", encoding="utf-8")
        mani = root / ".lumos" / "vendored.json"
        check("②a 沒有指紋清單(舊版安裝)→ 工具檔照樣算進去(寧可多唸)",
              any(".py" in x for x in m._profile_stack_mismatch(root)), str(m._profile_stack_mismatch(root)))
        m._vendored_manifest_write(root)
        check("②a 指紋清單寫在 .lumos/vendored.json", mani.is_file(), "")
        msgs = m._profile_stack_mismatch(root)
        check("②裝了工具鏈之後不得因為 lumos 自己的檔而改口",
              not any(".py" in x for x in msgs), str(msgs))
        # ★專案自己放在 scripts/hooks 底下的 python 照樣算★(r1 四席抓到:原本整個目錄都被跳過)
        own = root / "scripts" / "hooks" / "mine"
        own.mkdir(parents=True, exist_ok=True)
        for n in range(9):
            (own / f"own{n}.py").write_text("x = 1\n", encoding="utf-8")
        check("②b 專案自己放在 scripts/hooks 的 python 要算進去",
              any(".py" in x for x in m._profile_stack_mismatch(root)), str(m._profile_stack_mismatch(root)))
        import shutil as _sh
        _sh.rmtree(own)
        # 專案真的自己有一堆 python 時還是要唸(別把整條規則關掉)
        for n in range(9):
            (root / "src" / f"real{n}.py").write_text("x = 1\n", encoding="utf-8")
        check("③專案自己的 python 照樣要唸",
              any(".py" in x for x in m._profile_stack_mismatch(root)),
              str(m._profile_stack_mismatch(root)))


def t_doctor_s3_keeps_symbol_profile_group():
    """[2026-09-09 r1 單reviewer f3/f9]健檢 S3 的兩組提醒各自留額度,截斷要說實話;骨架留空也要抓得到。

    出身:舊寫法把兩組接成一串再截前 8 條,而測試那組永遠排在前面——
    symbol_profile 那整類在副檔名一多的專案會被整批吃掉,標頭照印「有 8 項」,
    看不出還有沒講的。另外「猜不到的語言」(Rust/Go…)骨架會留空字串,
    而讀設定那支對空字串靜默退回 C# 預設,靠副檔名比對的 S3 也抓不到。
    翻紅釘:改回「兩組接起來再 out[:8]」→ ②翻紅;拿掉 _config_left_blank → ③翻紅。"""
    m = _load_lumos_inproc()
    import json as _j
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / ".lumos").mkdir()
        (root / ".lumos" / "config.json").write_text(_j.dumps({"test_profile": "python"}), encoding="utf-8")
        for ext in (".swift", ".kt", ".cs", ".dart", ".ts", ".vue"):
            for i in range(6):
                (root / f"f{i}{ext}").write_text("x\n", encoding="utf-8")
        msgs = m._profile_stack_mismatch(root)
        has_test = [x for x in msgs if "測試設定認的是" in x]
        has_sym = [x for x in msgs if "symbol_profile 認的是" in x]
        check("①測試那組有出聲", has_test, str(msgs)[:200])
        check("②symbol_profile 那組沒有被整批吃掉", has_sym, str(msgs)[:300])
        check("②截斷時會說還有幾條沒列(文案跟健檢既有的截斷提示同一種說法)",
              any("… 還有" in x for x in msgs) or (len(has_test) < 4 and len(has_sym) < 4),
              str(msgs)[:300])
    with tempfile.TemporaryDirectory() as d2:
        root2 = Path(d2)
        (root2 / ".lumos").mkdir()
        (root2 / ".lumos" / "config.json").write_text(
            _j.dumps({"test_profile": "", "symbol_profile": "", "test": {"run_cmd": ""}}), encoding="utf-8")
        for i in range(20):
            (root2 / f"m{i}.rs").write_text("fn main() {}\n", encoding="utf-8")
        blank = m._config_left_blank(root2)
        check("③清單外的語言:骨架留空也要出聲(副檔名比對抓不到這種)",
              len(blank) == 2 and any("test_profile" in x for x in blank) and any("symbol_profile" in x for x in blank),
              str(blank))
        check("③訊息講得出後果,不是只說「沒填」",
              all(("靜默" in x or "視而不見" in x or "綁不上" in x) for x in blank), str(blank))
    # ★猜得弱的那一側★(r2 f4):`.vue` 只是碰巧被 csharp 的副檔名清單收了(那是「C# 店裡也會有
    # 的檔」的意思),所以一個純 Vue 專案反查出來的 symbol_profile 是 csharp——值合法、
    # load_symbol_profile 不警告、上面兩組也都不唸,等於把「猜錯沒人知道」換成更隱蔽的版本。
    # 補這個洞的是「本命副檔名一個都沒有」這條。
    with tempfile.TemporaryDirectory() as d3:
        root3 = Path(d3)
        for i in range(8):
            (root3 / f"c{i}.vue").write_text("<template></template>\n", encoding="utf-8")
        msgs3 = m._profile_stack_mismatch(root3)
        check("④符號設定的本命副檔名一個都沒有 → 要出聲(值合法但八成不是為這個專案挑的)",
              any("本命副檔名" in x for x in msgs3), str(msgs3)[:300])
        check("④而且要講明為什麼上面那條唸不到它",
              any("不會被上面那條唸到" in x for x in msgs3), str(msgs3)[:300])

def t_doctor_about_code_not_linked():
    """[消費專案接入靜默失效 S3]標了 about_code 的★合約★節點,正文沒寫路徑就出聲(波及計算連不到);
    ★只唸有合約且綁測試的★(不縮小的話本 repo 會被唸 40 篇、是計劃自訂門檻的四倍);純文件節點不唸。"""
    v = mkvault()
    write(v, "Systems/有合約沒連上.md",
          "type: system\nstatus: done\nabout_code:\n  - app/pay.py\nsummary: |-\n  FLOW:x\n  KEY:★INVARIANT★ 金額不得為負 [test:t_pay_ok] [audit:x/2026-08-22]",
          body="# A\n這裡不提路徑。\n")
    write(v, "Systems/有合約有連上.md",
          "type: system\nstatus: done\nabout_code:\n  - app/ok.py\nsummary: |-\n  FLOW:x\n  KEY:★INVARIANT★ 另一條 [test:t_ok] [audit:x/2026-08-22]",
          body="# B\n實作在 `app/ok.py`。\n")
    write(v, "Systems/純文件沒合約.md", "type: system\nstatus: done\nabout_code:\n  - app/doc.py",
          body="# C\n不提路徑,但也沒有合約。\n")
    r = run(v, "doctor")
    # ★只看 S4 那一段★:節點名在健檢別的段落(例如「沒被重新確認」)也會出現,
    # 用整份 stdout 判「不唸」會被別段的列舉打臉。
    _sec = r.stdout.split("[S4]", 1)[-1].split("\n[", 1)[0]
    check("①有合約、正文沒路徑 → 唸它", "有合約沒連上" in _sec, _sec[:400])
    check("②有合約、正文有路徑 → 不唸", "有合約有連上" not in _sec, _sec[:400])
    check("③純文件節點 → 不唸(這是把噪音從 40 條壓到 2 條的那一刀)", "純文件沒合約" not in _sec, _sec[:400])
    check("④建議行講得出後果與做法", "反引號" in _sec and "靜默跳過" in _sec, _sec[:400])
