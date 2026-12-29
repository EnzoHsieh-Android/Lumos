# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_090_kt_situation:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 情境題代碼審 r1 的修補(governance/review-reports/code-android情境題與表態對程式/r1-intake.md 裁決 D1–D11)──────────
def _sit_env(**over):
    """跑 lumos 子行程的環境:預設拿掉 LUMOS_KT_CATALOG(要的話 over 裡給);值給 None 表示拿掉那個變數。"""
    env = {k: v for k, v in _os_mod.environ.items() if k != "LUMOS_KT_CATALOG"}
    for k, v in over.items():
        if v is None:
            env.pop(k, None)
        else:
            env[k] = str(v)
    return env


def _sit_pf_with(root, script, env):
    import json as _j
    r = subprocess.run([sys.executable, str(script), "pitfalls", "--diff", "HEAD~1..HEAD", "--json", "--repo", str(root)],
                       capture_output=True, text=True, env=env, cwd=root)      # 不站在真專案裡:那裡可能沒取出證據,單獨複製出來的 lumos 會被擋
    lines = [ln for ln in r.stdout.splitlines() if ln.startswith("{")]
    return (_j.loads(lines[0]) if lines else {}), r


_SIT_REAL_KT = ("package app\n\nclass Repo(private val api: Api) {\n    suspend fun load(): Ui = coroutineScope {\n"
                "        val a = async { api.a() }\n        val b = async { api.b() }\n        Ui(a.await(), b.await())\n    }\n}\n")


def t_kt_situation_catalog_location():
    """[代碼審 r1 D5、D4] 型錄位置與覆寫:①被複製進消費專案的 lumos(旁邊沒有 skills/)照 _lumos_src()(LUMOS_HOME)找到工具鏈的型錄,
    真型錄的觸發字 coroutineScope 會切出情境段;LUMOS_HOME 指到沒有型錄的地方 → 讀不到、印提醒、不出段(對照)。
    ②LUMOS_KT_CATALOG 只在測試執行器裡生效(TMPDIR 是 gctl-run-* 根目錄、家目錄在它底下):不在執行器裡時照預設型錄出段、印一句沒採用;
    在執行器裡才換成那份型錄(永遠不亮的小表 → 不出段)。用到型錄時 stderr 印用的是哪一份。
    預期:真型錄 D-1 的觸發字是 coroutineScope(型錄原文),所以 _SIT_REAL_KT 第 4 行要出段。"""
    import shutil as _sh
    src_repo = Path(GRAPHCTL).resolve().parents[1]
    root = _sit_repo({"README2.md": "x\n"}, {"app/Repo.kt": _SIT_REAL_KT})
    consumer = Path(tempfile.mkdtemp(prefix="gctl-sitconsumer-"))
    (consumer / "scripts").mkdir()
    _sh.copy(GRAPHCTL, consumer / "scripts" / "lumos")
    data, r = _sit_pf_with(root, consumer / "scripts" / "lumos", _sit_env(LUMOS_HOME=src_repo))
    segs = data.get("situation_segments") or []
    check("D5 消費專案的 lumos 照 LUMOS_HOME 找到工具鏈型錄 → 切出情境段", any(s["file"] == "app/Repo.kt" and 4 in s["lines"] for s in segs),
          str(segs)[:300] + r.stderr[-300:])
    check("D5 用到型錄時印出用的是哪一份(工具鏈裡那份)", f"情境題型錄:{src_repo / _KTCAT_REL}" in r.stderr, r.stderr[-300:])
    nowhere = Path(tempfile.mkdtemp(prefix="gctl-sitnohome-"))
    data, r = _sit_pf_with(root, consumer / "scripts" / "lumos", _sit_env(LUMOS_HOME=nowhere))
    check("D5 ★對照★ LUMOS_HOME 底下沒有型錄 → 不出段、印讀不到", not data.get("situation_segments") and "情境決策表讀不到" in r.stderr,
          r.stderr[-300:])
    frozen = _sit_catalog(_SIT_FROZEN_CATALOG)
    outside = Path(tempfile.mkdtemp(prefix="gctl-notrunner-"))
    data, r = _sit_pf_with(root, GRAPHCTL, _sit_env(LUMOS_KT_CATALOG=frozen, TMPDIR=outside))
    check("D4 不在測試執行器裡:LUMOS_KT_CATALOG 不採用、照預設型錄出段", bool(data.get("situation_segments")), r.stderr[-300:])
    check("D4 不在測試執行器裡:印一句這個變數沒被採用", "只在測試執行器裡生效" in r.stderr, r.stderr[-300:])
    inside = Path(tempfile.mkdtemp(prefix="gctl-run-sit"))
    data, r = _sit_pf_with(root, GRAPHCTL, _sit_env(LUMOS_KT_CATALOG=frozen, TMPDIR=inside))
    check("D4 只有暫存目錄的名字像、家目錄不在它底下:不算測試執行器,照預設型錄出段",
          bool(data.get("situation_segments")) and "只在測試執行器裡生效" in r.stderr, r.stderr[-300:])
    (inside / "home").mkdir()
    data, r = _sit_pf_with(root, GRAPHCTL, _sit_env(LUMOS_KT_CATALOG=frozen, TMPDIR=inside, HOME=inside / "home"))
    check("D4 ★對照★ 在測試執行器裡:換成那份型錄(永遠不亮)→ 不出段、印用的是那份", not data.get("situation_segments") and str(frozen) in r.stderr,
          r.stderr[-300:])


def t_kt_situation_catalog_single_reader():
    """[代碼審 r1 D7、D10] 讀表只有一套:lumos 讀到的列跟 check.py 的 dt_table 一模一樣;換列的列只認「不適用時」格子的(換列)標記
    (把標記拿掉、只留「見下一列」字樣 → 不是換列的列;加上標記 → 是),標了換列而例外不是(無)兩邊都當讀不懂。"""
    m = _load_lumos_inproc()
    kp = _ktpack()
    real = Path(GRAPHCTL).resolve().parents[1] / _KTCAT_REL
    rows, err = m._kt_decision_table(real)
    rows2, probs = kp.dt_table(real.read_text(encoding="utf-8"))
    check("D7 lumos 讀到的列跟 check.py 的 dt_table 一模一樣", err is None and not probs and rows and rows == rows2, str(err) + str(probs[:2]))
    check("D10 真型錄的換列列 = 「不適用時」標了(換列)的列", [r["id"] for r in rows if r["switch"]]
          == [r["id"] for r in rows if r["alt"].replace("（", "(").replace("）", ")").startswith("(換列)")] and any(r["switch"] for r in rows),
          str([r["id"] for r in rows if r["switch"]]))
    plain = _sit_catalog(_SIT_CATALOG.replace("(換列)第二支", "第二支"))
    r1, e1 = m._kt_decision_table(plain)
    check("D10 拿掉標記、只剩「見下一列」字樣 → 不是換列的列(不從中文用語推)", e1 is None and r1 and r1[0]["switch"] is False, str(e1))
    r2, e2 = m._kt_decision_table(_sit_catalog())
    check("D10 ★對照★ 有(換列)標記 → 是換列的列", e2 is None and r2 and r2[0]["switch"] is True, str(e2))
    both = _SIT_CATALOG.replace("主:`\\basync\\s*\\{` `\\bcoroutineScope\\b` `\\.await\\(\\)`;例外:(無)",
                                "主:`\\basync\\s*\\{` `\\bcoroutineScope\\b` `\\.await\\(\\)`;例外:`runCatching`")
    _r3, e3 = m._kt_decision_table(_sit_catalog(both))
    _r4, p4 = kp.dt_table(both)
    check("D10 標了(換列)而例外不是(無) → lumos 不用這張表、check.py 報出來", e3 and "換列" in e3 and any("換列" in b for _a, b in p4), str(e3) + str(p4))


def t_kt_situation_decl_header():
    """[代碼審 r1 D8] 宣告頭視窗:函式前面有一行沒大括號的宣告(data class、interface、typealias)時,函式本體不能被當成類別本體、
    函式裡的區域 val 不能被當成宣告起點。預期按檔案手數:fun loadAll2 從第 5 行到第 10 行;四處命中(第 5 行 coroutineScope、
    第 6、7、8 行)同一段。"""
    for label, pre in (("data class", "data class Item(val id: Int)"), ("interface", "interface Marker"), ("typealias", "typealias Ids = List<Int>")):
        kt = ("package app\n\n" + pre + "\n\n"
              "suspend fun loadAll2(api: Api, ids: List<Int>): List<Int> = coroutineScope {\n"     # 5
              "    val sem = Semaphore(8)\n"                                                         # 6
              "    val deferred = ids.map { id -> async { sem.withPermit { api.load(id) } } }\n"     # 7
              "    val results = deferred.awaitAll()\n"                                              # 8
              "    results\n"                                                                        # 9
              "}\n")
        cat = _sit_catalog(_SIT_CATALOG.replace("| D-3 | 失敗各自承擔 |", "| D-3 | 多筆同型 |").replace(
            "| supervisorScope | 主:(無);例外:`runCatching\\|catch\\s*\\(` |", "| Semaphore、withPermit、awaitAll | 主:`\\.awaitAll\\(\\)` `\\basync\\b`;例外:(無) |"))
        segs = _sit_segs_ip(cat, {"README2.md": "x\n"}, {"app/A.kt": kt})
        check(f"D8 前面有一行 {label}:四處命中同一段、段材料是整個函式(第 5 到 10 行)",
              segs is not None and len(segs) == 1 and segs[0]["lines"] == [5, 6, 7, 8] and segs[0]["material"] == [5, 10], str(segs)[:400])
    _sit_decl_header_ctor()


def _sit_decl_header_ctor():
    """[代碼審 r2 通才 F1、正確性 F1] class 之後的 constructor(@Inject constructor、private constructor、constructor)屬於同一個宣告頭
    (Kotlin 主建構子文法),類別本體照樣是類別層:bad() 的段材料只到 bad() 本身,不擴成整個類別;12 個參數的長建構子也一樣
    (視窗從上一個 { } ; 起算,不截 300 字)。預期按檔案手數:bad() 第 N+1 到 N+4 行(N=建構子結束那行)。"""
    m = _load_lumos_inproc()
    body = ("    fun good() = coroutineScope {\n        val a = async { api.a() }\n        a.await()\n    }\n"
            "    fun bad() = coroutineScope {\n        val a = async { api.a() }\n        a\n    }\n}\n")
    long_params = ",\n".join(f"    private val dependencyNumber{i:02d}: SomeVeryLongRepositoryTypeName{i:02d}" for i in range(12))
    cases = (("@Inject constructor", "class UserViewModel @Inject constructor(private val api: Api) : ViewModel() {\n"),
             ("private constructor", "class UserViewModel private constructor(private val api: Api) : ViewModel() {\n"),
             ("constructor", "class UserViewModel constructor(private val api: Api) : ViewModel() {\n"),
             ("12 個參數的長建構子", "class UserViewModel @Inject constructor(\n" + long_params + "\n) : ViewModel() {\n"))
    for label, head in cases:
        src = "package app\n\n" + head + body
        lines = src.split("\n")
        bad_at = next(i for i, ln in enumerate(lines, 1) if "fun bad()" in ln)
        stripped = m._strip_c_comments(src, blank_strings=True, keep_length=True, kotlin=True).split("\n")
        levels = m._kt_sit_levels("\n".join(stripped))
        mat = m._kt_sit_material(stripped, levels, bad_at + 1, {})
        check(f"r2 宣告頭 {label}:bad() 的段材料只到 bad() 本身(第 {bad_at} 到 {bad_at + 3} 行)", mat == (bad_at, bad_at + 3), f"{mat}")
    check("r2 ★對照★ 次建構子(constructor 開頭)的本體是程式,不是類別層", m._kt_sit_hdr_is_class("constructor(x: Int) : this(x) ") is False, "")
    # 代碼審 r3 通才 F5:init、get、set、次建構子前面接一行沒本體的 data class,本體照樣是程式(不是類別層)
    for label, blk in (("init", "    init {"), ("get", "    val x: Int\n        get() {"), ("次建構子", "    constructor(a: Int) : this() {")):
        src = "class VM {\n    data class State(val a: Int)\n" + blk + "\n        coroutineScope { }\n    }\n}\n"
        st = m._strip_c_comments(src, blank_strings=True, keep_length=True, kotlin=True)
        lv = m._kt_sit_levels(st)
        inner = next(i for i, ln in enumerate(src.split("\n")) if "coroutineScope" in ln)
        check(f"r3 宣告頭:前一行 data class、接著 {label} → 本體那行不是類別層", lv[inner] is False, str(lv))
    # 代碼審 r3 邊界 F3:多行主建構子的參數行不當成下一個宣告,class 標頭命中的段材料是整個類別
    src = "class A @Inject constructor(\n    private val api: Api,\n    private val db: Db,\n) : ViewModel() {\n    fun a() = 1\n}\n"
    st = m._strip_c_comments(src, blank_strings=True, keep_length=True, kotlin=True).split("\n")
    lv = m._kt_sit_levels("\n".join(st))
    check("r3 多行主建構子:class 標頭的段材料是整個類別(第 1 到 6 行)", m._kt_sit_material(st, lv, 1, {}) == (1, 6), str(m._kt_sit_material(st, lv, 1, {})))


def t_kt_situation_git_config_pinned():
    """[代碼審 r1 D6] 切段讀 diff 釘住形狀:本機設 diff.interHunkContext、diff.noprefix、color.ui/color.diff=always 都不改段
    (跟沒設定的同一份檔一樣切出兩段,第 3 行與第 7 行)。快取關掉跑,免得被前一案的結果蓋過。"""
    m = _load_lumos_inproc()
    rows, _e = m._kt_decision_table(_sit_catalog())
    base = "package app\n\nfun a() {\n    val x = 1\n}\n\nfun b() {\n    val y = 2\n}\n"
    chg = "package app\n\nfun a() { coroutineScope { } }\n    \n}\n\nfun b() { supervisorScope { } }\n    \n}\n"
    want = None
    orig_get = getattr(m, "_kt_sit_cache_get", None)
    if orig_get is not None:
        m._kt_sit_cache_get = lambda key: None
    try:
        for label, cfgs in (("沒設定", []), ("diff.interHunkContext 10", [("diff.interHunkContext", "10")]),
                            ("diff.noprefix", [("diff.noprefix", "true")]), ("color.ui always", [("color.ui", "always")]),
                            ("color.diff always", [("color.diff", "always")])):
            root = _sit_repo({"app/A.kt": base}, {"app/A.kt": chg})
            for k, v in cfgs:
                subprocess.run(["git", "config", k, v], cwd=root, capture_output=True)
            sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
            got = [(s["file"], s["lines"], s["rows"]) for s in m._kt_situation_segments(root, "HEAD~1..HEAD", sha, table=rows)]
            if want is None:
                want = got
                check("D6 ★前置★ 沒設定時切出兩段(第 3 行 D-1、第 7 行 D-3)", got == [("app/A.kt", [3], ["D-1"]), ("app/A.kt", [7], ["D-3"])], str(got))
            else:
                check(f"D6 本機設了 {label} → 段不變", got == want, f"{got} 應為 {want}")
    finally:
        if orig_get is not None:
            m._kt_sit_cache_get = orig_get


def t_kt_situation_unverifiable_blocks():
    """[代碼審 r1 D3] 算不出情境段一律判無法驗證、擋下(不當成沒有段放行):範圍不存在、沒有範圍、被推版本不存在、
    有 .kt 的檔名 git 加了引號讀不出來;pitfalls 那次算不出來時樣板寫一句要重跑(不給一份答不了的空樣板)。
    對照:範圍與版本都對時照常過。"""
    m = _load_lumos_inproc()
    cat = _sit_catalog()
    rows, _e = m._kt_decision_table(cat)
    root = _sit_repo({"README2.md": "x\n"}, {"app/Screen.kt": _SIT_S2_KT})
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
    ent = {"status": "satisfied", "question": "x", "segments": [{"seg": "x", "rows": {"D-1": {"applies": False}}}]}
    orig = m._KT_DT_ROWS
    m._KT_DT_ROWS = rows
    try:
        for label, rng, at in (("範圍不存在", "nonexistent..HEAD", sha), ("沒有範圍", None, sha), ("被推版本不存在", "HEAD~1..HEAD", "0" * 40)):
            pr = m._kt_sit_verdict_one(str(root), rng, at, ent, {})
            check(f"D3 {label} → 無法驗證、擋下", isinstance(pr, str) and "無法驗證" in pr, repr(pr))
        good = m._kt_sit_verdict_one(str(root), "HEAD~1..HEAD", sha, {"status": "satisfied", "question": "x", "segments": [
            {"seg": s["seg"], "rows": {rid: {"applies": False} for rid in s["rows"]}} for s in m._kt_situation_segments(root, "HEAD~1..HEAD", sha, table=rows)]}, {})
        check("D3 ★對照★ 範圍與版本都對、每段每列都答 → 過", good is None, repr(good))
        qroot = _sit_repo({"README2.md": "x\n"}, {'app/q"uo te.kt': _SIT_S2_KT})
        qsha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=qroot, capture_output=True, text=True).stdout.strip()
        pr = m._kt_sit_verdict_one(str(qroot), "HEAD~1..HEAD", qsha, ent, {})
        check("D3 有 .kt 的檔名被 git 加了引號 → 無法驗證(不當成沒有這支檔)", isinstance(pr, str) and "無法驗證" in pr and "檔名" in pr, repr(pr))
    finally:
        m._KT_DT_ROWS = orig
    tpl = m._dispositions_template({"stack_questions_meta": {"kt": [{"id": "kt-situation", "question": "情境", "applicable": True,
                                                                      "situation_error": "git diff 跑不起來"}]}}, str(root))
    note = (tpl.get("kt-situation") or {}).get("note") or ""
    check("D3 pitfalls 那次算不出來 → 樣板寫明這份答不了、要重跑(通才 F5)", "重跑" in note and "git diff 跑不起來" in note, str(tpl.get("kt-situation")))


def t_kt_situation_budget_and_cache():
    """[代碼審 r1 D9] 效能與預算:①一次核對裡被推版本的檔用一個批次讀取(cat-file --batch)讀完,不逐檔開 git;
    ②增行原文連觸發字的字都沒有的檔不讀、不剝;③同一範圍、同一版本、同一份型錄第二次直接用快取(把 diff 那一步弄壞也拿得到同一份);
    ④超過期限 → 無法驗證、擋下。"""
    import time as _t
    m = _load_lumos_inproc()
    cat = _sit_catalog()
    rows, _e = m._kt_decision_table(cat)
    hit = "package app\n\nfun f() {\n    coroutineScope { }\n}\n"
    root = _sit_repo({"README2.md": "x\n"}, {"app/A.kt": hit, "app/B.kt": hit.replace("f()", "g()"), "app/C.kt": hit.replace("f()", "h()"),
                                            "app/Plain.kt": "package app\n\nfun p() = 1\n"})
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
    calls = []
    orig_blobs, orig_hunks, orig_get = m._nodehome_cat_blobs, m._kt_sit_hunks, m._kt_sit_cache_get
    def spy(repo, specs, timeout=60, pre=(), env=None):
        calls.append(list(specs))
        return orig_blobs(repo, specs, timeout=timeout, pre=pre, env=env)
    m._nodehome_cat_blobs = spy
    try:
        segs = m._kt_situation_segments(root, "HEAD~1..HEAD", sha, table=rows)
        check("D9 ①三支命中的檔一個批次讀完(只開一次批次讀取)", len(calls) == 1 and len(calls[0]) == 3, str(calls))
        check("D9 ②沒有觸發字的檔不讀", calls and not any("Plain.kt" in s for s in calls[0]), str(calls))
        check("D9 ★前置★ 三支檔各一段", sorted(s["file"] for s in segs) == ["app/A.kt", "app/B.kt", "app/C.kt"], str(segs)[:300])
        def broken(*_a, **_k):
            raise m._KtSitUnverifiable("快取沒用上")
        m._kt_sit_hunks = broken
        again = m._kt_situation_segments(root, "HEAD~1..HEAD", sha, table=rows)
        check("D9 ③同一範圍同一版本第二次直接用快取", again == segs, str(again)[:200])
        m._kt_sit_cache_get = lambda key: None
        try:
            m._kt_situation_segments(root, "HEAD~1..HEAD", sha, table=rows)
            check("D9 ★對照★ 不用快取時真的會再算(diff 那步壞了就算不出來)", False, "沒有丟出算不出來")
        except m._KtSitUnverifiable:
            check("D9 ★對照★ 不用快取時真的會再算(diff 那步壞了就算不出來)", True, "")
    finally:
        m._nodehome_cat_blobs, m._kt_sit_hunks, m._kt_sit_cache_get = orig_blobs, orig_hunks, orig_get
    m._kt_sit_cache_get = lambda key: None
    orig_rows = m._KT_DT_ROWS
    m._KT_DT_ROWS = rows
    try:
        ent = {"status": "satisfied", "question": "x", "segments": [{"seg": s["seg"], "rows": {"D-1": {"applies": False}}} for s in segs]}
        cache = {}
        pr = m._kt_sit_verdict_one(str(root), "HEAD~1..HEAD", sha, ent, cache, deadline=_t.monotonic() - 1)
        check("D9 ④超過期限 → 不判無法驗證,記 over_budget 交給表態閘既有規則(代碼審 r2 架構 F5)", pr is None and cache.get("over_budget") is True, repr(pr) + str(cache))
        segs2 = m._kt_situation_segments(root, "HEAD~1..HEAD", sha, table=rows)
        try:
            m._kt_sit_check(ent, segs2, table=rows, deadline=_t.monotonic() - 1)
            check("D9 ④核對迴圈本身也看期限", False, "沒有丟出")
        except m._KtSitOverBudget:
            check("D9 ④核對迴圈本身也看期限", True, "")
    finally:
        m._kt_sit_cache_get, m._KT_DT_ROWS = orig_get, orig_rows


def t_kt_situation_filename_escaped():
    """[代碼審 r1 D11] 問題句裡的檔名照既有的 _kill_esc 跳脫:缺段、缺列、evidence 不在段範圍三種句子都不帶控制字元。"""
    m = _load_lumos_inproc()
    bad = "app/a\x1b[31mX\x07.kt"
    sg = {"seg": "s1", "file": bad, "start": 1, "end": 3, "lines": [2], "rows": ["D-1"], "material": [1, 3], "_mat": "", "_code": ["", "", ""]}
    table = [{"id": "D-1", "switch": False, "evidence": {"main": None, "alt": None}, "alt": "", "standard": ""}]
    cases = (("缺段", {"status": "satisfied", "question": "x", "segments": [{"seg": "other", "rows": {}}]}),
             ("缺列", {"status": "satisfied", "question": "x", "segments": [{"seg": "s1", "rows": {}}]}),
             ("evidence 不在段範圍", {"status": "satisfied", "question": "x", "segments": [{"seg": "s1", "rows": {"D-1": {"applies": True, "variant": "main", "evidence": "x\x1b.kt:2"}}}]}))
    for label, ent in cases:
        pr = m._kt_sit_check(ent, [sg], table=table)
        check(f"D11 {label}的問題句不帶控制字元", pr and not any(ch in "".join(pr) for ch in "\x1b\x07"), repr(pr))


def _sit_gov_events(root):
    import json as _j
    evs = []
    for name in (".governance-log.jsonl", ".governance-local.jsonl"):
        lp = Path(root) / "docs" / name
        if lp.is_file():
            evs += [_j.loads(ln) for ln in lp.read_text(encoding="utf-8").splitlines() if ln.strip().startswith("{")]
    return evs


def _sit_waive_data():
    """段放行那幾支共用的資料:一個有兩段情境題的專案,加一份第一段第一列證據樣式對不上的答案(只造資料,不寫表態、不跑 check);
    回 (root, cat, sha, tpl, segs, 表態答案)。"""
    cat = _sit_catalog()
    root, tpl, sha = _sit_s2_setup(cat)
    segs = [{"seg": s["seg"], "rows": list(s["rows"])} for s in (tpl.get("kt-situation") or {}).get("segments") or []]
    wrong = {"applies": True, "variant": "main", "evidence": "app/Screen.kt:11"}      # 第 11 行沒有 async {:證據樣式對不上
    main19 = {"applies": True, "variant": "main", "evidence": "app/Screen.kt:19"}
    return root, cat, sha, tpl, segs, _sit_ans(segs, wrong, main19)


def _sit_waive_box():
    """`_sit_waive_data` 之後寫好表態與跟作者同票的第一盲判,再跑一次 code-loop check;多回最後一項:check 的結果。"""
    root, cat, sha, tpl, segs, ans = _sit_waive_data()
    _sit_s2_put(root, cat, tpl, ans)
    return root, cat, sha, tpl, segs, ans, _sit_waive_check(root, cat, sha)


def _sit_waive_check(root, cat, sha):
    """跑一次人讀輸出的 code-loop check(JSON 會把引號跳脫,照抄不了指令)。"""
    return _sit_run(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "feat/sit", "--repo", str(root)], cat)


def t_kt_situation_evidence_hint():
    """[代碼審 r1 D2、r2 換形狀] 證據樣式對不上不擋:推送前印提醒(哪一段、哪一列、哪條樣式),每條記一筆治理帳
    (閘 code-loop、kind warned、scope kt-situation、pending blind-judge),同一版本重跑不多記。
    從 t_kt_situation_waive 拆出來:一次 check 要十幾秒,全擠在一支會超過單支時限。"""
    root, cat, sha, _tpl, segs, _ans, c0 = _sit_waive_box()
    out = c0.stdout + c0.stderr
    check("r2 證據樣式對不上 → 不擋(rc 0)", c0.returncode == 0, out[-500:])
    check("r2 提醒講出哪一段、哪一列、哪條樣式", segs and "證據樣式提醒" in out and segs[0]["seg"] in out and "D-1" in out and "不在 evidence 那一行" in out, out[-600:])
    check("盲判上線後:那一格第一盲判已判照做 → 提醒照印但講明盲判已判照做(多半是樣式誤報)", "盲判已判照做" in out and "待盲判" not in out, out[-600:])
    evs = [e for e in _sit_gov_events(root) if e.get("gate") == "code-loop" and e.get("kind") == "warned"]
    check("r2 每條提醒記一筆帳(scope kt-situation、待盲判、帶段與列)",
          any(e.get("scope") == "kt-situation" and e.get("pending") == "blind-judge" and e.get("row") == "D-1" and e.get("seg") == segs[0]["seg"] for e in evs),
          str(evs[-2:])[:500])
    n_before = len([e for e in _sit_gov_events(root) if e.get("kind") == "warned"])
    for _ in range(2):
        _sit_waive_check(root, cat, sha)
    check("r3 同一版本重跑兩次 check → 提醒帳筆數不變(以(版本,段,列)去重)",
          len([e for e in _sit_gov_events(root) if e.get("kind") == "warned"]) == n_before, str(n_before))


def t_kt_situation_waive():
    """[代碼審 r1 D2、r2 換形狀] 證據樣式提醒後面附照抄就能用的段放行指令;照抄放行(沒有互動終端 → 記成 AI 放的、要人 ack)後
    那段不再提醒、印 ⚠;缺段照擋而且不給段放行出口(r2 通才 F4),放行過的段缺答也照擋。"""
    import json as _j
    import re as _re
    import shlex as _shlex
    root, cat, sha, tpl, segs, ans, c0 = _sit_waive_box()
    out = c0.stdout + c0.stderr
    m = _re.search(r"`(lumos lint-waive kt-situation:[0-9a-f]{16}[^`]*)`", out)
    check("D2 提醒後面印好段放行指令(指紋 kt-situation:<段身分>)", m is not None and segs and segs[0]["seg"] in (m.group(1) if m else ""), out[-600:])
    cmd = (m.group(1) if m else "").replace('"<為什麼放行>"', '"第十一行的寫法是照型錄寫的,證據樣式誤報這一段"')
    wv = _sit_run(_shlex.split(cmd)[1:] + ["--repo", str(root)], cat)
    check("D2 照抄放行指令 → 放行成功、記成 AI 放的(沒有互動終端)", wv.returncode == 0 and "AI 放的" in wv.stdout, wv.stdout[-400:] + wv.stderr[-300:])
    rec = _j.loads((root / ".lumos" / "lint-waivers.json").read_text(encoding="utf-8")) if (root / ".lumos" / "lint-waivers.json").is_file() else {}
    it = next((x for x in rec.get("waivers", []) if str(x.get("key", "")).startswith("kt-situation:")), {})
    check("D2 放行紀錄有理由、origin=ai、還沒 ack(會被 doctor 數到)", it.get("origin") == "ai" and it.get("acked") is False and len(it.get("reason", "")) >= 10, str(it))
    c = _sit_waive_check(root, cat, sha)
    o = c.stdout + c.stderr
    check("D2 有段放行 → 那段不再提醒、放行並印 ⚠", c.returncode == 0 and "段放行" in o and "證據樣式提醒" not in o, o[-500:])
    only2 = {"status": "satisfied", "question": "x", "segments": [ans["segments"][1]]}
    _sit_s2_put(root, cat, tpl, only2)
    c = _sit_waive_check(root, cat, sha)
    o = c.stdout + c.stderr
    check("r2 放行過的段缺答 → 照擋(段放行只管證據提醒)", c.returncode == 1 and "缺段" in o and segs[0]["seg"] in o, o[-500:])
    check("r2 缺段的擋下不附段放行出口(通才 F4)", c.returncode == 1 and "缺段" in o and "lint-waive kt-situation:" not in o, o[-500:])


def t_kt_situation_waive_unreadable():
    """[代碼審 r3 通才 F7] 放行檔壞掉 → 當沒有放行、印一行提醒、不擋。"""
    root, cat, sha, tpl, _segs, ans = _sit_waive_data()
    (root / ".lumos").mkdir(exist_ok=True)
    (root / ".lumos" / "lint-waivers.json").write_text("{壞掉", encoding="utf-8")
    _w, rc, o = _sit_s2_try(root, cat, sha, tpl, ans)
    check("r3 放行檔讀不了 → 當沒有放行:不擋、證據提醒照印、多一行講放行檔讀不了(通才 F7)",
          rc == 0 and "證據樣式提醒" in o and "當沒有放行" in o, o[-500:])


def t_kt_situation_over_budget():
    """[代碼審 r2 架構 F5] 情境題切段或核對超過時間預算,照表態閘既有的 over_budget 規則:沒查出別的問題 → 放行並標 over_budget
    (呼叫端記 fail-open 帳),不判無法驗證;已查出問題 → 照擋、註明沒查完。"""
    m = _load_lumos_inproc()
    root = _sit_repo({"README2.md": "x\n"}, {"app/Screen.kt": _SIT_S2_KT})
    q = "情境題"
    pf = {"stack_questions_applicable": {"kt": [q]}, "stack_questions_meta": {"kt": [{"id": "kt-situation", "question": q, "applicable": True}]}}
    ent = {"status": "satisfied", "question": q, "segments": [{"seg": "x", "rows": {"D-1": {"applies": False}}}]}
    orig = (m._disp_record_for, m._kt_situation_segments)
    def boom(*_a, **_k):
        raise m._KtSitOverBudget("情境段切段超過時間預算")
    m._disp_record_for = lambda repo, sha, br, ms, dl: ({"dispositions": {"kt-situation": ent}}, True, "", dl)
    m._kt_situation_segments = boom
    try:
        out = m._dispositions_verdict(str(root), pf, "0" * 40, "feat/sit", "0" * 40, "high", diff_range="HEAD~1..HEAD")
        check("r2 逾時、沒有別的問題 → 不擋、標 over_budget、不判無法驗證",
              out.get("over_budget") is True and out["blocked"] is False and not any("無法驗證" in p for p in out["problems"]), str(out)[:400])
        pf2 = {"stack_questions_applicable": {"kt": [q, "x"]}, "stack_questions_meta": {"kt": [
            {"id": "kt-coroutines", "question": "x", "applicable": True}, {"id": "kt-situation", "question": q, "applicable": True}]}}
        out = m._dispositions_verdict(str(root), pf2, "0" * 40, "feat/sit", "0" * 40, "high", diff_range="HEAD~1..HEAD")
        check("r2 ★對照★ 逾時但別題已查出問題(缺表態)→ 照擋並註明沒查完",
              out.get("over_budget") is True and out["blocked"] is True and any("沒查完" in p for p in out["problems"]), str(out)[:400])
    finally:
        m._disp_record_for, m._kt_situation_segments = orig



def t_kt_situation_r2_minor():
    """[代碼審 r2 通才 F2、F3,架構 F7,資安 F2] ①切段快取寫入時清掉同目錄超過保鮮期的舊檔、留下保鮮期內的;②快取鍵不看 lumos 檔
    的時間(換一份同內容的 lumos 鍵不變,切法改了靠 schema 常數);③AI 下、還沒人看過的放行,新增告警與情境段分開數;
    ④樣板的 where 欄位跳脫檔名。"""
    import json as _j
    import os as _o
    import time as _t
    m = _load_lumos_inproc()
    rows, _e = m._kt_decision_table(_sit_catalog())
    root = _sit_repo({"README2.md": "x\n"}, {"app/Screen.kt": _SIT_S2_KT})
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
    d = Path.home() / ".cache" / "lumos" / "kt-situation"
    d.mkdir(parents=True, exist_ok=True)
    _o.chmod(d, 0o700)
    old, fresh = d / ("0" * 64 + ".json"), d / ("1" * 64 + ".json")
    for f in (old, fresh):
        f.write_text('{"segs": []}', encoding="utf-8")
    _o.utime(old, (_t.time() - m._KT_SIT_CACHE_TTL - 60,) * 2)
    m._kt_situation_segments(root, "HEAD~1..HEAD", sha, table=rows, skip=frozenset({"x" + str(_t.time())}))   # 新鍵 → 一定會寫
    check("r2 ①快取寫入時清掉過期的舊檔", not old.exists(), str(list(d.iterdir()))[:300])
    check("r2 ①★對照★ 保鮮期內的照留", fresh.exists(), "")
    k1 = m._kt_sit_cache_key(root, "HEAD~1..HEAD", sha, rows, frozenset())
    orig = m.__file__
    try:
        m.__file__ = str(Path(tempfile.mkdtemp(prefix="gctl-sitkey-")) / "lumos")
        Path(m.__file__).write_text("x", encoding="utf-8")
        k2 = m._kt_sit_cache_key(root, "HEAD~1..HEAD", sha, rows, frozenset())
    finally:
        m.__file__ = orig
    check("r2 ②快取鍵不看 lumos 檔的大小與時間", k1 is not None and k1 == k2, f"{k1} {k2}")
    (root / ".lumos").mkdir(exist_ok=True)
    (root / ".lumos" / "lint-waivers.json").write_text(_j.dumps({"waivers": [
        {"key": "abc", "origin": "ai", "acked": False}, {"key": "kt-situation:0123456789abcdef", "origin": "ai", "acked": False},
        {"key": "kt-situation:fedcba9876543210", "origin": "ai", "acked": False}]}), encoding="utf-8")
    check("r2 ③AI 放行分開數:新增告警 1 條、情境段 2 條",
          (m._lint_waivers_ai_pending(str(root)), m._lint_waivers_ai_pending(str(root), situation=True)) == (1, 2),
          str((m._lint_waivers_ai_pending(str(root)), m._lint_waivers_ai_pending(str(root), situation=True))))
    tpl = m._kt_sit_template("q", [{"seg": "s", "file": "app/a\x1b[31m.kt", "start": 1, "end": 3, "rows": ["D-1"]}])
    check("r2 ④樣板 where 欄位跳脫檔名", "\x1b" not in tpl["segments"][0]["where"], repr(tpl["segments"][0]["where"]))
    orig_max, orig_get = m._KT_SIT_READ_MAX, m._kt_sit_cache_get
    m._KT_SIT_READ_MAX, m._kt_sit_cache_get = 10, (lambda key: None)
    try:
        m._kt_situation_segments(root, "HEAD~1..HEAD", sha, table=rows)
        check("r2 ⑤讀檔有大小上限(超過就算不出來,不讀進記憶體;架構 F6)", False, "沒有丟出")
    except m._KtSitUnverifiable as e:
        check("r2 ⑤讀檔有大小上限(超過就算不出來,不讀進記憶體;架構 F6)", "超過" in str(e), str(e))
    finally:
        m._KT_SIT_READ_MAX, m._kt_sit_cache_get = orig_max, orig_get


def t_kt_situation_r3_cache_symlink():
    """[代碼審 r3 正確性 F1、資源 F2、通才 F6] 快取清理先過 _trusted_private_dir:kt-situation 快取目錄被換成指向別處的捷徑時,
    別處的舊檔不被刪(drift 那個呼叫端行為不變);目錄可信時只留最新 max_files 份;切法常數與宣告頭正規式在快取鍵裡。"""
    import os as _o
    import time as _t
    m = _load_lumos_inproc()
    base = Path.home() / ".cache" / "lumos"
    base.mkdir(parents=True, exist_ok=True)
    _o.chmod(base, 0o700)
    d = base / "kt-situation"
    if d.is_symlink():
        d.unlink()
    elif d.exists():
        import shutil as _sh
        _sh.rmtree(d)
    elsewhere = Path(tempfile.mkdtemp(prefix="gctl-sitelse-"))
    precious = elsewhere / "precious.txt"
    precious.write_text("x", encoding="utf-8")
    _o.utime(precious, (_t.time() - 3 * 86400,) * 2)
    d.symlink_to(elsewhere, target_is_directory=True)
    try:
        m._home_cache_evict(d, m._KT_SIT_CACHE_TTL)
        check("r3 快取目錄是捷徑 → 別處的舊檔不被刪", precious.exists(), str(list(elsewhere.iterdir())))
    finally:
        d.unlink()
    d.mkdir()
    _o.chmod(d, 0o700)
    for i in range(5):
        f = d / f"{i}.json"
        f.write_text("{}", encoding="utf-8")
        _o.utime(f, (_t.time() - 100 + i,) * 2)
    m._home_cache_evict(d, m._KT_SIT_CACHE_TTL, max_files=2)
    check("r3 ★對照★ 目錄可信時只留最新 2 份", sorted(f.name for f in d.iterdir()) == ["3.json", "4.json"], str(sorted(f.name for f in d.iterdir())))
    # 代碼審 r3 通才 F6、正確性 F4:切法常數與宣告頭正規式在快取鍵裡,改了切法不必記得升 schema
    root = _sit_repo({"README2.md": "x\n"}, {"app/Screen.kt": _SIT_S2_KT})
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
    rows, _e = m._kt_decision_table(_sit_catalog())
    k0 = m._kt_sit_cache_key(root, "HEAD~1..HEAD", sha, rows, frozenset())
    for name, val in (("_KT_SIT_GAP", 5), ("_KT_SIT_CTX", 4), ("_KT_SIT_HDR_KW_RE", r"(fun)\b")):
        old = getattr(m, name)
        setattr(m, name, val)
        try:
            k1 = m._kt_sit_cache_key(root, "HEAD~1..HEAD", sha, rows, frozenset())
        finally:
            setattr(m, name, old)
        check(f"r3 改了 {name} → 快取鍵跟著變", k0 is not None and k1 != k0, f"{k0} {k1}")


def t_kt_situation_r3_ledger():
    """[代碼審 r3 資源 F1、接手 F1、通才 F9、邊界 F2、正確性 F3] 證據提醒記帳以 (head_sha, seg, row) 去重、每次封頂:
    同一份提醒重記 3 次帳上筆數不變;2000 條提醒只逐筆記 _KT_SIT_LEDGER_CAP 筆加一筆總數、耗時有上限,總數那筆收的(段,列)
    下次也不重記;判定函式只回傳不記帳(帳由 code-loop check 那一層寫)。"""
    import json as _j
    m = _load_lumos_inproc()
    root = _sit_repo({"README2.md": "x\n"}, {"app/Screen.kt": _SIT_S2_KT})
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
    rem = [{"seg": f"s{i:04d}", "file": "app/A.kt", "row": "D-1", "variant": "main", "text": f"段 s{i:04d} 的 D-1 證據樣式對不上"} for i in range(3)]
    def warned():
        return [e for e in _sit_gov_events(root) if e.get("gate") == "code-loop" and e.get("kind") == "warned"]
    for _ in range(3):
        m._kt_sit_reminder_log(str(root), sha, rem)
    check("r3 同一版本同一份提醒記 3 次 → 帳上只有 3 筆(每個(段,列)一筆)", len(warned()) == 3, str(len(warned())))
    check("r3 每筆帶被推版本的 head_sha", all(e.get("head_sha") == sha for e in warned()), str(warned()[:1]))
    m._kt_sit_reminder_log(str(root), "f" * 40, rem[:1])
    check("r3 ★對照★ 換一個版本 → 照記", len(warned()) == 4, str(len(warned())))
    big = [{"seg": f"b{i:04d}", "file": "app/A.kt", "row": "D-1", "variant": "main", "text": "x"} for i in range(2000)]
    t0 = _cpu_now()
    n = m._kt_sit_reminder_log(str(root), sha, big)
    dt = _cpu_now() - t0
    check(f"r3 2000 條提醒只記 {m._KT_SIT_LEDGER_CAP} 筆加一筆總數、5 秒內({dt:.2f}s)", n == m._KT_SIT_LEDGER_CAP + 1 and dt < 5.0, f"{n} {dt:.2f}")
    m._kt_sit_reminder_log(str(root), sha, big)
    check("r3 同一份 2000 條再記一次 → 一筆都不多(總數那筆收的也去重)", len(warned()) == 4 + m._KT_SIT_LEDGER_CAP + 1, str(len(warned())))
    lines = m._kt_sit_reminder_lines(rem)
    check("r3 判定函式只回傳提醒句、不記帳", len(lines) == 3 and len(warned()) == 4 + m._KT_SIT_LEDGER_CAP + 1, str(lines[:1]))


def t_kt_situation_r3_partial_over_budget():
    """[代碼審 r3 通才 F1、正確性 F2] 核對迴圈中途逾時時,逾時前已查出的缺段照擋:3 段、第 1 段沒答,第 2 次期限檢查逾時 →
    _kt_sit_verdict_one 回擋下句(含缺段)並標 over_budget;_kt_sit_check 丟出的逾時帶著已查出的問題。"""
    m = _load_lumos_inproc()
    segs = [{"seg": f"s{i}", "file": "app/A.kt", "start": 1, "end": 3, "lines": [2], "rows": ["D-1"], "material": [1, 3], "_mat": "", "_code": ["", "", ""]}
            for i in range(3)]
    ent = {"status": "satisfied", "question": "x", "segments": [{"seg": s["seg"], "rows": {"D-1": {"applies": False}}} for s in segs[1:]]}
    calls = [0]
    orig = (m._kt_sit_deadline_check, m._kt_situation_segments, m._KT_DT_ROWS)
    def dl(deadline, what):
        calls[0] += 1
        if calls[0] >= 2:
            raise m._KtSitOverBudget(f"{what}超過時間預算")
    m._kt_sit_deadline_check = dl
    m._kt_situation_segments = lambda *a, **k: segs
    m._KT_DT_ROWS = [{"id": "D-1", "switch": False, "evidence": {"main": None, "alt": None}, "alt": "", "standard": "", "retired": False, "triggers": ["x"]}]
    try:
        cache = {}
        pr = m._kt_sit_verdict_one(str(_sit_repo({"README2.md": "x\n"}, {"README3.md": "y\n"})), "HEAD~1..HEAD", "0" * 40, ent, cache, deadline=1.0)
        check("r3 中途逾時、第 1 段沒答 → 照擋(缺段)並標 over_budget", isinstance(pr, str) and "缺段 s0" in pr and cache.get("over_budget") is True, repr(pr))
        calls[0] = 0
        try:
            m._kt_sit_check(ent, segs, deadline=1.0)
            check("r3 _kt_sit_check 逾時帶著已查出的問題", False, "沒有丟出")
        except m._KtSitOverBudget as e:
            check("r3 _kt_sit_check 逾時帶著已查出的問題", any("缺段 s0" in x for x in e.probs), str(e.probs))
    finally:
        m._kt_sit_deadline_check, m._kt_situation_segments, m._KT_DT_ROWS = orig


def t_loop_close_kinds_situation_warned():
    """[代碼審 r3 通才 F2] 情境題證據提醒 (code-loop, warned) 登記在「不算關門」;寫一筆這種事件進帳後,照分類守衛的判法照綠。"""
    import json as _j
    m = _load_lumos_inproc()
    root = _sit_repo({"README2.md": "x\n"}, {"README3.md": "y\n"})
    m._kt_sit_reminder_log(str(root), "e" * 40, [{"seg": "s", "file": "a.kt", "row": "D-1", "variant": "main", "text": "x"}])
    seen = {(e.get("gate"), e.get("kind")) for e in _sit_gov_events(root) if e.get("gate") in ("design-loop", "code-loop")}
    classified = set(m.LOOP_CLOSE_EVENTS) | set(m.LOOP_CLOSE_EVENTS_BY_DETAIL) | set(m.LOOP_NOT_CLOSE_EVENTS)
    check("r3 ★前置★ 帳上真的有一筆 (code-loop, warned)", ("code-loop", "warned") in seen, str(seen))
    check("r3 寫進帳的 (code-loop, warned) 有歸類、而且歸在不算關門", not (seen - classified) and ("code-loop", "warned") in set(m.LOOP_NOT_CLOSE_EVENTS), str(seen - classified))

# 席報告點名的寫法(代碼審 r1 接手 F1–F6、F10,邊界 F2、F3,正確性 F1):(列, 寫法, 程式, 該放行嗎)。
# 該放行=照型錄標準寫法或例外寫法寫的;不該放行=對應檢查列的壞寫法。那一段證據樣式是(無)時,壞寫法交盲判、不算漏擋。
_SIT_NAMED = [
    ("D-34", "main", "@Composable\nfun Row1(onClick: () -> Unit) {\n    Box(Modifier.clickable { onClick() }.padding(8.dp))\n}\n", True),
    ("D-34", "main", "@Composable\nfun Row1(vm: Vm) {\n    Box(Modifier.clickable(onClick = { vm.go(item(1)) }).padding(8.dp))\n}\n", True),
    ("D-34", "alt", "@Composable\nfun Row1(onClick: () -> Unit) {\n    Box(Modifier.padding(8.dp).clickable { onClick() })\n}\n", True),
    ("D-23", "main", "interface Api {\n    @DELETE(\"users/{id}\") suspend fun delete(@Path(\"id\") id: Long): Response<Unit>\n}\n", True),
    ("D-47", "main", "val format = Json { coerceInputValues = true }\n", True),
    ("D-21", "main", "class VmTest {\n    private val dispatcher = StandardTestDispatcher()\n    @Test\n    fun loads() = runTest(dispatcher) { vm.load(); runCurrent(); advanceTimeBy(500) }\n}\n", True),
    ("D-1", "main", "suspend fun f(api: Api) = coroutineScope {\n    val a = async(Dispatchers.IO) { api.a() }\n    val b = async(Dispatchers.IO) { api.b() }\n    Ui(a.await(), b.await())\n}\n", True),
    ("D-20", "main", "class Repo(private val io: CoroutineDispatcher = Dispatchers.IO) {\n    suspend fun load() = withContext(io) { read() }\n}\n", True),
    ("D-20", "main", "class UserRepository(\n    private val api: Api,\n    private val ioDispatcher: CoroutineDispatcher,\n) {\n    fun a() = 1\n    fun b() = 2\n    fun c() = 3\n    suspend fun load(): User {\n        return withContext(ioDispatcher) { api.user() }\n    }\n}\n", True),
    ("D-8", "main", "suspend fun load(api: Api): Ui = coroutineScope { val d = async { api.fail() }; try { Ui(d.await()) } catch (e: Exception) { Ui.Error } }\n", False),
    ("D-10", "main", "suspend fun open(): Res {\n    val r = withTimeout(1000) { openResource() }\n    return r\n}\n", False),
    ("D-16", "main", "fun Flow<Int>.unbounded() = buffer(Channel.UNLIMITED)\n", False),
    ("D-16", "main", "fun events(src: Source) = callbackFlow {\n    val l = Listener { v -> trySend(v) }\n    src.add(l)\n    awaitClose { src.remove(l) }\n}\n", False),
    ("D-32", "main", "@Composable\nfun Screen(viewModel: Vm, onClick: () -> Unit, list: List<Item>) {\n    LaunchedEffect(viewModel, onClick, list) { viewModel.load() }\n}\n", False),
    ("D-14", "main", "@Composable\nfun Step(navController: NavController) {\n    val parent = navController.getBackStackEntry(\"checkout\")\n}\n", False),
    ("D-13", "main", "@Composable\nfun Editor(bigObject: Big) {\n    val s = rememberSaveable { bigObject }\n}\n", False),
    ("D-45", "main", "fun req(bigJson: String) = OneTimeWorkRequestBuilder<Up>().setInputData(workDataOf(\"list\" to bigJson)).build()\nclass Up(c: Context, p: WorkerParameters) : CoroutineWorker(c, p)\n", False),
]


def _apidp_set(text, name, attr=None, reason=None, drop=False):
    """〈API 決策點〉表裡改一列(歸屬或理由)或拿掉一列 → 新的型錄文字;找不到那一列回原文(測試會因此看不到問題而紅)。"""
    import re as _re
    sec_at = text.find("\n## API 決策點")
    end = text.find("\n## ", sec_at + 1)
    sec = text[sec_at:end]
    pat = _re.compile(r"^\|\s*`?" + _re.escape(name) + r"`?\s*\|([^|\n]*)\|([^\n]*)\|\s*$", _re.M)
    m = pat.search(sec)
    if not m:
        return text
    new = "" if drop else f"| {name} | {attr if attr is not None else m.group(1).strip()} | {reason if reason is not None else m.group(2).strip()} |"
    sec2 = sec[:m.start()] + new + sec[m.end() + (1 if drop else 0):]
    return text[:sec_at] + sec2 + text[end:]


def _apidp_trig(text, did, old, new):
    """決策表某一列觸發字格子把 old 換成 new(new 是空字串就拿掉,連同前面的頓號)。"""
    import re as _re
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        if _re.match(r"^\|\s*" + _re.escape(did) + r"\s*\|", ln):
            lines[i] = ln.replace("、" + old, "、" + new if new else "", 1) if ("、" + old) in ln else ln.replace(old, new, 1)
    return "\n".join(lines)


def _apidp_has(probs, name, *needles):
    return any(k == name and all(n in why for n in needles) for k, why in probs)


def t_kt_catalog_api_decision_points():
    """[情境決策點窮舉與壞寫法要叫得出 S1、S3] 〈API 決策點〉自檢:協程核心函式庫公開名稱每個恰好分類一次;歸到情境列的要被
    那列觸發字搜到、觸發字搜到的要歸到那列(每列各自覆蓋);停用字不准默默標無決策;母體核雜湊、錨點與下限。
    判準來源:計劃〈用詞〉公開名稱/可見寫法/比對形狀、範圍 1 五種歸屬、範圍 2 每一條,與預期值表 S1、S3 列。"""
    import shutil as _sh
    import hashlib as _hl
    kp = _ktpack()
    lm = _load_lumos_inproc()
    text = kp.CATALOG.read_text(encoding="utf-8")
    run = lambda t, d=None: kp.api_decision_problems(t, kp.main_rows(t), api_dir=d, lumos=lm)
    probs = run(text)
    check("S1 真型錄 → 回空", probs == [], str(probs[:5]))
    names, _p = kp._api_names(kp.coroutines_api_dir(), "1.10.2")
    check("S1 抽法:IO 的可見寫法是 Dispatchers.IO(頂層擴充屬性,接收者給出)", names.get("IO") == {"Dispatchers.IO"}, str(names.get("IO")))
    check("S1 抽法:伴生物件那段拿掉(SharingStarted.Lazily、Channel.UNLIMITED)",
          names.get("Lazily") == {"SharingStarted.Lazily"} and names.get("UNLIMITED") == {"Channel.UNLIMITED"}, str((names.get("Lazily"), names.get("UNLIMITED"))))
    check("S1 抽法:列舉值 CoroutineStart.LAZY 有可見寫法;擴充函式 flatMapLatest 沒有",
          "CoroutineStart.LAZY" in names.get("LAZY", ()) and names.get("flatMapLatest") == set())
    check("S1 抽法:fun interface 與巢狀泛型的行抽得出 SharingStarted、Runnable、toCollection、CopyableThrowable,沒有 > 或 interface",
          all(n in names for n in ("SharingStarted", "Runnable", "toCollection", "CopyableThrowable")) and ">" not in names and "interface" not in names)
    check("S1 抽法:只在 JS 的 promise 不在、沒標平台的 coroutineContext 在、JVM 讀取函式 getJob 與別名 flowCombine 不在",
          "promise" not in names and "coroutineContext" in names and "getJob" not in names and "flowCombine" not in names)
    check("S1 抽法:伴生物件本身(Companion、Factory)不是名稱", "Companion" not in names and "Factory" not in names)
    # 正向:D-4 觸發字拿掉 flatMapMerge,表上 flatMapMerge 歸 D-4 → 搜不到(S3)
    t1 = _apidp_trig(text, "D-4", "flatMapMerge", "")
    check("S1/S3 D-4 觸發字拿掉 flatMapMerge → 報歸屬搜不到", _apidp_has(run(t1), "flatMapMerge", "D-4", "搜不到"), str(run(t1)[:3]))
    # 反向:flatMapMerge 改標無決策 → D-4 搜得到它卻沒歸
    t2 = _apidp_set(text, "flatMapMerge", "無決策", "測試")
    check("S1 D-4 觸發字有 flatMapMerge 而表上歸無決策 → 報", _apidp_has(run(t2), "flatMapMerge", "D-4"))
    t3 = _apidp_set(text, "UNLIMITED", "無決策", "測試")
    check("S1 D-16 觸發字 UNLIMITED 搜得到 UNLIMITED 而表上歸無決策 → 報", _apidp_has(run(t3), "UNLIMITED", "D-16"))
    if "indexOf" in names:
        t4 = _apidp_set(text, "indexOf", "無決策", "測試")
        check("S1 觸發字 indexOf( 搜得到 indexOf( 而表上歸無決策 → 報", _apidp_has(run(t4), "indexOf", "D-60"))
    t5 = _apidp_set(text, "stateIn", "D-15", None)
    check("S1 stateIn 只寫 D-15 → 報其他搜得到它的列沒覆蓋", _apidp_has(run(t5), "stateIn", "歸屬要有"), str([p for p in run(t5) if p[0] == "stateIn"][:3]))
    t6 = _apidp_set(text, "emptyFlow", "撞名 D-4", "測試")
    check("S1 標撞名 D-4 而 D-4 觸發字搜不到那個名稱 → 報", _apidp_has(run(t6), "emptyFlow", "撞名 D-4", "搜不到"))
    t7 = _apidp_set(text, "IO", "無決策", "沒有前綴的理由")
    check("S1 停用字 Dispatchers.IO 對到 IO、標無決策而理由沒有停用字前綴 → 報", _apidp_has(run(t7), "IO", "停用字"))
    check("S1 理由以「停用字,不帶決策:」開頭(全形冒號也認)→ 不報停用字",
          not _apidp_has(run(_apidp_set(text, "IO", "無決策", "停用字,不帶決策:測試")), "IO", "停用字"))
    t8 = _apidp_set(text, "launch", "決策不問 代碼審", "測試")
    check("S1 launch 標決策不問 代碼審而情境列對應檢查的片段寫到 launch → 報", _apidp_has(run(t8), "launch", "代碼審"))
    if "DEFAULT" in names:
        t9 = _apidp_set(text, "DEFAULT", "決策不問 ARCH-76", "測試")
        check("S1 決策不問 ARCH-76(DEFAULT 只在散文、或不是對應檢查)→ 報", _apidp_has(run(t9), "DEFAULT", "決策不問 ARCH-76"))
    for bad in ("D-04", "撞名D-4", "無決策、D-4"):
        check(f"S1 歸屬欄寫「{bad}」→ 報格式", _apidp_has(run(_apidp_set(text, "flatMapLatest", bad, "測試")), "flatMapLatest", "歸屬欄寫法不對"))
    tb = _apidp_set(text, "flatMapLatest", "D-4、 D-4", "測試")
    check("S1 頓號後多空白不算格式錯(同一項重複才報)", _apidp_has(run(tb), "flatMapLatest", "歸屬欄寫法不對"))
    check("S1 理由空白 → 報", _apidp_has(run(_apidp_set(text, "flatMapLatest", None, "")), "flatMapLatest", "理由"))
    check("S1 表上多一個母體沒有的名稱 → 報", _apidp_has(run(text.replace("\n## 叫不出的壞寫法", "\n| notARealName | 無決策 | 測試 |\n\n## 叫不出的壞寫法", 1)), "notARealName", "母體沒有"))
    check("S1 拿掉一列 → 報母體裡有、表上沒有", _apidp_has(run(_apidp_set(text, "flatMapLatest", drop=True)), "flatMapLatest", "表上沒有"))
    # 母體改壞:複製到暫存目錄
    tmp = Path(tempfile.mkdtemp(prefix="gctl-apidp-"))
    try:
        for f in kp.coroutines_api_dir().iterdir():
            _sh.copy(f, tmp / f.name)
        k = tmp / "kotlinx-coroutines-core-1.10.2.klib.api"
        k.write_bytes(k.read_bytes() + b" ")
        check("S1 母體改一個位元組 → 報雜湊", any(n == "<api>" and "sha256" in w for n, w in run(text, tmp)))
        add = ("final fun <#A: kotlin/Any?> (kotlinx.coroutines.flow/Flow<#A>).kotlinx.coroutines.flow/associate(): kotlin/Unit "
               "// kotlinx.coroutines.flow/associate|associate@kotlinx.coroutines.flow.Flow<0:0>(){0§<kotlin.Any?>}[0]\n")
        k.write_text(kp.coroutines_api_dir().joinpath(k.name).read_text(encoding="utf-8") + add, encoding="utf-8")
        new_sha = _hl.sha256(k.read_bytes()).hexdigest()
        old_sha = _hl.sha256(kp.coroutines_api_dir().joinpath(k.name).read_bytes()).hexdigest()
        check("S1 暫存母體加 1.11.0 才有的 associate(更新雜湊)→ 報沒分類", _apidp_has(run(text.replace(old_sha, new_sha), tmp), "associate", "表上沒有"))
        k.write_text("// Klib ABI Dump\nfinal val kotlinx.coroutines/x // kotlinx.coroutines/x|{}x[0]\n", encoding="utf-8")
        thin = run(text.replace(old_sha, _hl.sha256(k.read_bytes()).hexdigest()), tmp)
        check("S1 抽出的名稱太少、抽不到錨點 → 報抽法壞了", any(n == "<api>" and "抽法壞了" in w for n, w in thin))
        _sh.copy(kp.coroutines_api_dir() / k.name, k)
        (tmp / "jvm-only.txt").write_text("nothingLikeThis | definitelyNotInJvmApi\n", encoding="utf-8")
        check("S1 jvm-only.txt 右欄不在 JVM 清單 → 報", any(n == "<api>" and "jvm-only.txt" in w for n, w in run(text, tmp)))
        (tmp / "jvm-only.txt").write_text("只有名稱沒有直線\nflatMapLatest | public static final fun\n", encoding="utf-8")
        jp = [w for n, w in run(text, tmp) if n == "<api>" and "jvm-only.txt" in w]
        check("S1 jvm-only.txt 少了「|」→ 報格式", any("名稱 | JVM 清單裡的寫法" in w for w in jp), str(jp))
        check("S1 jvm-only.txt 手列 klib 已有的名稱 → 報", any("klib 已有" in w for w in jp), str(jp))
        _sh.copy(kp.coroutines_api_dir() / "jvm-only.txt", tmp / "jvm-only.txt")
        j = tmp / "kotlinx-coroutines-core-1.10.2.api"
        j.write_bytes(j.read_bytes() + b" ")
        check("S1 JVM 母體改一個位元組 → 報 jvm 雜湊", any(n == "<api>" and "jvm 母體" in w for n, w in run(text, tmp)))
        _sh.copy(kp.coroutines_api_dir() / j.name, j)
        k.write_text("".join(ln for ln in kp.coroutines_api_dir().joinpath(k.name).read_text(encoding="utf-8").splitlines(True)
                             if "/flatMapLatest|" not in ln), encoding="utf-8")
        miss = run(text.replace(old_sha, _hl.sha256(k.read_bytes()).hexdigest()), tmp)
        check("S1 名稱數夠但抽不到錨點 flatMapLatest → 報抽法壞了", any(n == "<api>" and "抽法壞了" in w and "flatMapLatest" in w for n, w in miss))
        _sh.copy(kp.coroutines_api_dir() / k.name, k)
    finally:
        _sh.rmtree(tmp, ignore_errors=True)
    old_min = kp._API_MIN_NAMES
    try:
        kp._API_MIN_NAMES = 10 ** 6
        check("S1 錨點都在但名稱少於下限 → 報抽法壞了", any(n == "<api>" and "抽法壞了" in w for n, w in run(text)))
    finally:
        kp._API_MIN_NAMES = old_min
    dup = text.replace("\n| flatMapLatest |", "\n| flatMapLatest | D-4 | 重複一列 |\n| flatMapLatest |", 1)
    check("S1 同一名稱兩列 → 報", _apidp_has(run(dup), "flatMapLatest", "兩列"))
    check("S1 歸到停用列 D-38 → 報停用列", _apidp_has(run(_apidp_set(text, "flatMapLatest", "D-4、D-38", "測試")), "flatMapLatest", "停用列"))
    dt_rows, _e = kp.dt_table(text)
    retired = {r["id"] for r in dt_rows if r["retired"]}
    check("S1 停用列的對應檢查不算「被情境列引用」",
          all(c not in kp._referenced_checks(dt_rows) or any(c in r["checks"] for r in dt_rows if not r["retired"])
              for r in dt_rows if r["id"] in retired for c in __import__("re").findall(r"[A-Z]+-\d+", r["checks"])))
    check("S1 last 標決策不問 代碼審、理由沒寫同名異義 → 報", _apidp_has(run(_apidp_set(text, "last", "決策不問 代碼審", "測試")), "last", "代碼審"))
    check("S1 last 理由以「同名異義:」開頭 → 不報", not _apidp_has(run(_apidp_set(text, "last", "決策不問 代碼審", "同名異義:測試")), "last", "代碼審"))


def _reach_route_guards(kp, lm, text):
    """[情境決策點窮舉與壞寫法要叫得出 S2、S7] 改由核對每一道各自有會紅的案例(代碼審 r1 正確性 F1–F6、邊界 F1–F4)。"""
    import shutil as _sh
    rows = kp.main_rows(text)
    rules = kp.load_rules()
    by_rule = {r["id"]: r for r in rules}
    cid = next(c for c, cells in rows.items() if kp.behavior_value(cells[9]) == "範本 T2")
    tpl = f"## T2 x\n### 壞寫法:{cid} y\n```kotlin\nval out = query.flatMapConcat {{ search(it) }}\n```\n"
    env = {"lumos": lm, "rows": rows, "by_rule": by_rule, "samples": kp.HERE / "samples", "templates": tpl, "scan_index": None}
    rp = lambda s, r: kp._route_problems(env, cid, s, r, "測試")   # noqa: E731
    check("S2 範本:片段在那組該對應檢查的壞寫法小節程式裡 → 不報", rp("query.flatMapConcat { search(it) }", "範本 T2") == [])
    check("S2 範本:片段不在小節程式裡 → 報", any("不在範本" in w for w in rp("query.flatMapMerge { search(it) }", "範本 T2")))
    check("S2 範本:跟通電批次的範本對不上 → 報", any("對不上" in w for w in rp("query.flatMapConcat { search(it) }", "範本 T3")))
    env["templates"] = "## T2 x\n### 壞寫法:API-10 y\n```kotlin\nval out = query.flatMapConcat { search(it) }\n```\n"
    check("S2 範本:那組沒有這個對應檢查的壞寫法小節 → 報", any("沒有" in w for w in rp("query.flatMapConcat { search(it) }", "範本 T2")))
    ok = next(r for r in rules if r["dir"] == "rules")
    env["by_rule"] = {**by_rule, ok["id"]: {**ok, "dir": "rules-hints", "message": f"[{cid}]x"}}
    check("S2 規則:不在會擋的 rules/ → 報", any("rules/" in w for w in kp._route_problems(env, cid, "x y", f"規則 {ok['id']}", "測試")))
    env["by_rule"] = {**by_rule, ok["id"]: {**ok, "message": "[NOPE-1]x"}}
    check("S2 規則:訊息開頭的編號不是這個對應檢查 → 報", any("rules/" in w for w in kp._route_problems(env, cid, "x y", f"規則 {ok['id']}", "測試")))
    check("S2 片段依序比:build()…OkHttpClient 對 OkHttpClient.Builder().build() 不算",
          not kp._parts_in_order(lm, "build()…OkHttpClient", kp._norm_code("val c = OkHttpClient.Builder().build()")))
    check("S2 片段只有 … 或空白 → 不算比到", not kp._parts_in_order(lm, "…", "anything") and not kp._parts_in_order(lm, "   ", "x"))
    check("S2 片段的 \\| 還原成 |", kp._snippets("`a \\| b`") == ["a | b"])
    tbl = "\n## 叫不出的壞寫法\n\n| 列編號 | 對應檢查 | 片段 | 改由 | 理由 |\n|---|---|---|---|---|\n| D-1 | API-1 | `a \\| b` | 代碼審 | x |\n"
    check("S2 表上片段格的 \\| 也還原", kp._unreach_table(tbl)[0][0][2] == "a | b")
    check("S2 片段格反引號外還有字 → 照整格原文(不吞掉尾巴,才會被報成不是反查單位)",
          kp._unreach_table(tbl.replace("`a \\| b`", "`a` 垃圾"))[0][0][2] == "`a` 垃圾")
    check("S2 片段格不是整格一段反引號時,照整格原文但 \\| 一樣還原",
          kp._unreach_table(tbl.replace("`a \\| b`", "x `a \\| b` y"))[0][0][2] == "x `a | b` y")
    tpl_open = f"## T2 x\n### 壞寫法:{cid} y\n```kotlin\nval a = 1\nval out = query.flatMapConcat {{ search(it) }}"
    check("S2 範本小節的圍欄沒關到檔尾 → 最後一行照算圍欄內文(CommonMark)",
          kp._fence_body(tpl_open, "T2", cid).endswith("query.flatMapConcat { search(it) }"), repr(kp._fence_body(tpl_open, "T2", cid)))
    leak = tpl_open + f"\n## T3 q\n### 壞寫法:{cid} w\nval other = 1"   # 沒關的圍欄吃到下一組:T3 的程式也被算進 T2
    check("S2 範本檔有沒關的圍欄 → 範本改由報問題(判不準小節到哪裡為止,不拿外洩的內文背書)",
          any("沒關的圍欄" in w for w in kp._route_problems({**env, "templates": leak}, cid, "val other = 1", "範本 T2", "測試")))
    tmp = Path(tempfile.mkdtemp(prefix="gctl-badlines-"))
    try:
        d = tmp / "bad" / "kt-x"
        d.mkdir(parents=True)
        (d / "a.kt").write_text("val a = 1 //BAD\nval b = 2 // BADGE\n// BAD-NEXT\nrepo.sync()\n    .onCompletion { done() }\n"
                                "// BAD:網址在字串裡\nval u = \"http://x/y\".let { go(it) }\n// BAD:跳過註記\n@Foo\nfun z() = 3\n", encoding="utf-8")
        (d / "b.kt").write_bytes(b"\xff\xfe bad")
        (d / "c.kt").write_text("val s = 1 // a\x0cb\nval x = bar() // BAD\nval q = \"see // BAD\"\n// BAD\n"
                                "@Composable fun A(vm: Vm = viewModel()) { }\nval z = 1\nval w = \"a b\" // BAD\n", encoding="utf-8")
        got_c = {no: ln for f, no, ln in kp._bad_lines(lm, tmp, "kt-x")[0] if f.endswith("c.kt")}
        check("S2 前一行註解裡有換頁字元,// BAD 仍對到自己那一行", got_c.get(2) == "val x = bar()", str(got_c))
        check("S2 字串裡的 // BAD 不是標記", 3 not in got_c, str(got_c))
        check("S2 // BAD 下一行是「@註記 + 同一行的程式」→ 標到那一行,不跳過", got_c.get(5, "").startswith("@Composable fun A"), str(got_c))
        check("S2 同一行字串裡有 U+2028,行尾的 // BAD 照認", 7 in got_c, str(got_c))
        e = tmp / "bad" / "kt-y"
        e.mkdir(parents=True)
        shapes = {"巢狀括號": "@Foo(bar(1))", "具名參數帶呼叫": "@Foo(x = bar())", "泛型": "@Foo<Int>",
                  "方括號一組": "@[Foo Bar]", "參數跨行": "@Suppress(\n    \"a\",\n)", "兩個註記同一行": "@A @B(c(1))"}
        for k, (name, ann) in enumerate(shapes.items()):
            (e / f"s{k}.kt").write_text(f"// BAD\n{ann}\nfun z{k}() = 3\n", encoding="utf-8")
        (e / "open.kt").write_text("// BAD\n@Foo(\nfun w() = 1\n", encoding="utf-8")
        got_e = {Path(f).name: ln for f, _no, ln in kp._bad_lines(lm, tmp, "kt-y")[0]}
        for k, name in enumerate(shapes):
            check(f"S2 // BAD 下一行是只有註記的行({name})→ 跳過,標到函式", got_e.get(f"s{k}.kt") == f"fun z{k}() = 3", str(got_e))
        check("S2 註記的括號到檔尾都沒關 → 不當註記,標到那一行", got_e.get("open.kt") == "@Foo(", str(got_e))

        class _MisLines:   # 去註解後多一行:三份行數對不上要報問題,不能照錯位的行判
            @staticmethod
            def _strip_c_comments(text, **_kw):
                return text + "\n"
        check("S2 去註解後行數對不上 → 報問題", any("行數對不上" in p for p in kp._bad_lines(_MisLines, tmp, "kt-y")[1]))
        got, probs = kp._bad_lines(lm, tmp, "kt-x")
        lines = {no: ln for f, no, ln in got if f.endswith("a.kt")}
        check("S2 //BAD(沒空格)也認", 1 in lines, str(lines))
        check("S2 // BADGE 不是標記", 2 not in lines, str(lines))
        check("S2 // BAD-NEXT 標的是下一個語句,續行併進來", lines.get(4, "").endswith(".onCompletion { done() }"), str(lines))
        check("S2 下一行字串裡的 // 不當註解截斷", ".let { go(it) }" in lines.get(7, ""), str(lines))
        check("S2 // BAD:說明 下一行是 @ 註記就跳過,標到函式", lines.get(10, "").startswith("fun z()"), str(lines))
        check("S2 壞例檔不是 UTF-8 → 報問題,不崩", any("讀不了" in p for p in probs), str(probs))
    finally:
        _sh.rmtree(tmp, ignore_errors=True)
    env = {"lumos": lm, "rows": rows, "by_rule": by_rule, "samples": kp.HERE / "samples", "templates": "", "scan_index": None}
    unit = next((r, c, s, ro) for r, c, s, ro, _w in kp._unreach_table(text)[0] if ro.startswith("規則 "))
    rule_id = unit[3].split()[1]
    lines, _p = kp._bad_lines(lm, kp.HERE / "samples", rule_id)
    f, no = next((f, no) for f, no, ln in lines if kp._parts_in_order(lm, unit[2], ln))
    env["scan_index"] = {(rule_id, f): [(no - 1, no - 1)]}
    check("S2/S7 節點起訖行在那一行之前結束(上界沒涵蓋)→ 報", any("起訖行" in w for w in kp._route_problems(env, unit[1], unit[2], unit[3], "測試")))
    env["scan_index"] = {(rule_id, f): [(no, no)]}
    check("S2/S7 節點起訖行恰好涵蓋那一行 → 不報", kp._route_problems(env, unit[1], unit[2], unit[3], "測試") == [])
    dup = text.replace("\n## 統計", "\n| D-13 | STATE-14 | <無片段> | 代碼審 | 重複 |\n\n## 統計", 1)
    check("S2 表上同一個單位出現兩列 → 報", any("兩列" in w for _r, w in kp.bad_snippet_reach_problems(dup, kp.main_rows(dup), lumos=lm)))


def t_kt_catalog_bad_snippets_reach_rows():
    """[情境決策點窮舉與壞寫法要叫得出 S2、S4] 〈叫不出的壞寫法〉反查:情境列每個對應檢查的每段壞寫法片段(沒片段算 <無片段>)
    照推送前同一套路徑篩選與切段叫不出時,表上要有一列並寫明改由;改由在片段層級驗(規則看 // BAD 行、範本看壞寫法小節)。
    判準來源:計劃〈用詞〉反查單位/叫得出/改由、範圍 3 每一條與預期值表 S2、S4 列。"""
    import shutil as _sh
    kp = _ktpack()
    lm = _load_lumos_inproc()
    text = kp.CATALOG.read_text(encoding="utf-8")
    run = lambda t, **kw: kp.bad_snippet_reach_problems(t, kp.main_rows(t), lumos=lm, **kw)
    probs = run(text)
    check("S2 真型錄 → 回空", probs == [], str(probs[:5]))
    rows, _ = kp._unreach_table(text)
    keyset = {(r, c, s) for r, c, s, _ro, _w in rows}
    check("S2 TEST- 的片段(TEST-15 UnconfinedTestDispatcher)判叫不出、表上有列",
          any(c == "TEST-15" and "UnconfinedTestDispatcher" in s for _r, c, s in keyset))
    check("S2 沒有片段的(D-13、STATE-14)表上有一個 <無片段> 列", ("D-13", "STATE-14", "<無片段>") in keyset)

    def drop_row(t, rid, cid, snip_sub):
        out = []
        for ln in t.split("\n"):
            cells = [c.strip() for c in ln.split("|")]
            if len(cells) > 4 and cells[1] == rid and cells[2] == cid and snip_sub in ln:
                snip_sub = "\0never"   # 只拿掉第一列
                continue
            out.append(ln)
        return "\n".join(out)

    def set_route(t, rid, cid, snip_sub, route, why="測試"):
        out = []
        for ln in t.split("\n"):
            cells = ln.split("|")
            if len(cells) > 6 and cells[1].strip() == rid and cells[2].strip() == cid and snip_sub in ln and "\0" not in snip_sub:
                cells[4], cells[5] = f" {route} ", f" {why} "
                ln = "|".join(cells)
                snip_sub = "\0never"
            out.append(ln)
        return "\n".join(out)

    t1 = drop_row(text, "D-13", "STATE-14", "<無片段>")
    check("S2 拿掉 <無片段> 列 → 報", any(r == "D-13" and "STATE-14" in w and "沒有這一列" in w for r, w in run(t1)))
    t2 = _apidp_trig(text, "D-4", "flatMapMerge", "")
    check("S4 D-4 觸發字拿掉 flatMapMerge → 報 API-8 片段 flatMapMerge 叫不出", any(r == "D-4" and "API-8" in w and "flatMapMerge" in w for r, w in run(t2)), str(run(t2)[:3]))
    t3 = _apidp_set(text, "flatMapMerge", drop=True)
    check("S4 只拿掉〈API 決策點〉flatMapMerge 那一列 → 反查不受影響", run(t3) == [])
    stale = text.replace("\n## 統計", "\n| D-4 | API-8 | `flatMapMerge` | 代碼審 | 測試 |\n\n## 統計", 1)
    check("S2 表上多一列叫得出的單位 → 報過期", any(r == "D-4" and "過期" in w for r, w in run(stale)))
    fake = text.replace("\n## 統計", "\n| D-4 | API-8 | `notInCatalog()` | 代碼審 | 測試 |\n\n## 統計", 1)
    check("S2 表上的片段在壞寫法欄找不到 → 報", any(r == "D-4" and "不是反查單位" in w for r, w in run(fake)))
    if any(c == "API-2" and s.startswith("forEach") for _r, c, s in keyset):
        t4 = set_route(text, "D-3", "API-2", "forEach", "規則 kt-map-await-deferred")
        check("S2 forEach { it.await() } 寫規則 kt-map-await-deferred → 報不在 // BAD 行", any("// BAD" in w for _r, w in run(t4)))
    single = next(((r, c, s) for r, c, s in keyset if kp._SINGLE_IDENT_RE.match(s) and c != "" and not c.startswith("TEST-")), None)
    if single:
        t5 = set_route(text, single[0], single[1], f"`{single[2]}`", "範本 T1")
        check("S2 單一識別字片段寫範本 → 報", any("單一" in w or "識別字" in w for _r, w in run(t5)))
    t6 = set_route(text, "D-13", "STATE-14", "<無片段>", "規則 kt-map-await-deferred")
    check("S2 <無片段> 寫規則 → 報只准代碼審", any("只准改由代碼審" in w for _r, w in run(t6)))
    t7 = set_route(text, "D-13", "STATE-14", "<無片段>", "隨便寫")
    check("S2 改由是四種以外的值 → 報", any("改由只收" in w for _r, w in run(t7)))
    t8 = set_route(text, "D-13", "STATE-14", "<無片段>", "代碼審", why="")
    check("S2 理由空白 → 報", any("改由只收" in w for _r, w in run(t8)))
    # 規則改由的片段層級驗:用暫存樣本目錄,片段只出現在註解、或出現在沒標 // BAD 的行 → 都報;在 // BAD 行 → 不報
    ok_unit = next(((r, c, s) for r, c, s, ro, _w in rows if ro.startswith("規則 ")), None)
    check("S2 真型錄至少有一列改由是規則(後面幾案要用)", ok_unit is not None)
    if ok_unit:
        rid, _cid, snip = ok_unit
        rule = next(ro for r, c, s, ro, _w in rows if (r, c, s) == ok_unit).split()[1]
        tmp = Path(tempfile.mkdtemp(prefix="gctl-reach-"))
        try:
            d = tmp / "bad" / rule
            d.mkdir(parents=True)
            (d / "x.kt").write_text(f"// {snip}\nval y = 1 // BAD\n{snip}\n", encoding="utf-8")
            got = run(text, samples_dir=tmp)
            check("S2 片段只在註解、或在沒標 // BAD 的行 → 報", any(r == rid and "// BAD" in w for r, w in got), str(got[:3]))
            (d / "x.kt").write_text(f"// BAD:說明\n{snip}\n", encoding="utf-8")
            check("S2 單獨一行 // BAD:說明 標下一行 → 認", not any(r == rid and snip in w for r, w in run(text, samples_dir=tmp)))
            idx = {(rule, str((d / "x.kt").resolve())): [(2, 2)]}
            check("S2/S7 掃描結果的起訖行涵蓋那一行 → 不報", not any(r == rid and snip in w for r, w in run(text, samples_dir=tmp, scan_index=idx)))
            idx2 = {(rule, str((d / "x.kt").resolve())): [(5, 9)]}
            check("S2/S7 起訖行沒涵蓋 → 報", any(r == rid and "起訖行" in w for r, w in run(text, samples_dir=tmp, scan_index=idx2)))
            check("S2/S7 掃描失敗(SCAN_FAILED)→ 報,不當通過", any(r == rid and "掃描" in w for r, w in run(text, samples_dir=tmp, scan_index=kp.SCAN_FAILED)))
        finally:
            _sh.rmtree(tmp, ignore_errors=True)
    check("S2 片段含 … 時切段依序比:OkHttpClient.Builder()…build() 在 kt-okhttp-no-calltimeout 的 // BAD 行",
          kp._parts_in_order(lm, "OkHttpClient.Builder()…build()", kp._norm_code("fun plainClient(): OkHttpClient = OkHttpClient.Builder().build()")))
    check("S2 範本小節標題:API-1 不會被 API-10 的小節頂替",
          kp._fence_body("## T1 x\n### 壞寫法:API-10 y\n```kotlin\nval a = 1\n```\n", "T1", "API-1") == "")
    _reach_route_guards(kp, lm, text)
    check("S2 範本小節標題:同編號多節取聯集、全形冒號也認",
          kp._fence_body("## T1 x\n### 壞寫法:API-1 a\n```kotlin\nval a = 1\n```\n### 壞寫法:API-1 b\n```kotlin\nval b = 2\n```\n", "T1", "API-1").count("val") == 2)


def t_kt_situation_api_family_e2e():
    """[情境決策點窮舉與壞寫法要叫得出 S5] 搜尋 ViewModel 分別用 flatMapMerge、flatMapConcat、mapLatest、transformLatest 接查詢輸入、
    沒有 debounce、檔在 app/src/main 底下時,真的走推送前 pitfalls --diff 的情境段切法,每種都出情境段、候選列含 D-4。
    型錄明確指到真型錄(測試執行器預設的小表觸發字永遠不中)。判準來源:計劃 S5 條款與預期值表 S5 列。"""
    real = Path(GRAPHCTL).resolve().parents[1] / _KTCAT_REL
    base = {"app/src/main/java/app/SearchViewModel.kt": "package app\n\nclass SearchViewModel {\n    val x = 1\n}\n"}
    for op in ("flatMapMerge", "flatMapConcat", "mapLatest", "transformLatest"):
        vm = ("package app\n\nclass SearchViewModel {\n    val x = 1\n"
              f"    val results = query.{op} {{ q -> flow {{ emit(repo.search(q)) }} }}\n"
              "        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())\n}\n")
        segs, _data, r = _sit_segs(None, real, base, {"app/src/main/java/app/SearchViewModel.kt": vm})
        rows = sorted({rid for sg in segs for rid in sg.get("rows", [])})
        check(f"S5 {op}(沒加 debounce)→ 出情境段且候選列含 D-4", "D-4" in rows, f"rows={rows} rc={r.returncode} {r.stderr[-200:]}")


def t_kt_situation_evidence_samples():
    """[代碼審 r1 D1] 證據樣式附正反例自測(ast-grep test 的 valid/invalid、Semgrep 的 ok/ruleid):①真型錄每列的樣本經 lumos 真的切段
    與核對全過(正例放行、反例擋);②席報告點名的寫法逐條照真型錄核:該放行的放行、該擋的擋,那一段樣式是(無)的交盲判;
    ③改壞複本要抓到:拿掉一列的正例、把 D-10 放回會放過 withTimeout 的舊樣式(反例沒擋)、把 D-34 放回只認圓括號的舊樣式(正例被擋)、
    樣本檔對不到列、反例沒中觸發字。列數不寫死。"""
    m = _load_lumos_inproc()
    kp = _ktpack()
    probs = kp.situation_sample_problems(lumos=m)
    check("D1 ①真型錄的證據樣式自測全過", probs == [], str(probs[:5]))
    rows, _e = m._kt_decision_table(Path(GRAPHCTL).resolve().parents[1] / _KTCAT_REL)
    by = {r["id"]: r for r in rows}
    for rid, var, code, ok in _SIT_NAMED:
        row = by[rid]
        if not row["evidence"][var]:
            check(f"D1 ②{rid}({var})樣式是(無):{'標準寫法不會被擋' if ok else '壞寫法交盲判'}", True, "")
            continue
        segs = [s for s in m._kt_sit_text_segments(f"{rid}.kt", code, rows) if rid in s["rows"]]
        got, why = kp._sit_first_pass(m, segs, row, var)
        check(f"D1 ②{rid}({var}){'標準寫法對得上' if ok else '壞寫法會提醒'}:{code.splitlines()[min(1, len(code.splitlines()) - 1)].strip()[:60]}",
              segs and ((got is not None) == ok), f"segs={len(segs)} got={got and got[1]} why={why}")
    mc = _ktpack(copy=True)
    sdir = mc.situation_dir()
    (sdir / "D-1.kt.txt").write_text("\n".join(ln for ln in (sdir / "D-1.kt.txt").read_text(encoding="utf-8").split("\n")
                                               if True).replace("// === main-ok", "// === bad main"), encoding="utf-8")
    t = mc.CATALOG.read_text(encoding="utf-8")
    t = t.replace("主:`\\bcallTimeout\\(\\|\\bHttpTimeout\\b\\|\\bwithTimeoutOrNull\\(`", "主:`\\bcallTimeout\\(\\|\\bHttpTimeout\\b\\|\\bwithTimeout(?:OrNull)?\\(`")
    old34 = "主:`\\.clickable\\b` `\\.clickable\\s*\\((?:[^()]\\|\\([^()]*\\))*\\)\\s*\\.padding\\s*\\(`"
    t = __import__("re").sub(r"主:`\\\.clickable\\b` `[^`]*`", lambda _m: old34, t, count=1)
    mc.CATALOG.write_text(t, encoding="utf-8")
    (sdir / "D-99.kt.txt").write_text("// === main-ok x\nfun x() = 1\n", encoding="utf-8")
    with open(sdir / "D-3.kt.txt", "a", encoding="utf-8") as fh:
        fh.write("// === bad 沒中觸發字\nfun y() = ids.map { it.await() }\n")
    got = mc.situation_sample_problems(lumos=m)
    txt = "\n".join(f"{a}: {b}" for a, b in got)
    check("D1 ③改壞:拿掉 D-1 的正例 → 報缺正例", "D-1: 證據樣式的主沒有正例" in txt, txt[:600])
    check("D1 ③改壞:D-10 放回會放過 withTimeout 的舊樣式 → 反例沒提醒", any(a == "D-10" and "反例" in b and "沒提醒" in b for a, b in got), txt[:600])
    check("D1 ③改壞:D-34 放回只認圓括號的舊樣式 → 尾隨 lambda 的正例對不上", any(a == "D-34" and "正例" in b and "尾隨 lambda" in b and "對不上" in b for a, b in got), txt[:600])
    check("D1 ③改壞:樣本檔對不到列 → 報出來", any(a == "D-99.kt.txt" for a, _b in got), txt[:600])
    check("D1 ③改壞:反例沒中觸發字 → 報測不到樣式", any(a == "D-3" and "切不出" in b for a, b in got), txt[:600])
    mc = _ktpack(copy=True)      # 另一份複本:F12 的放寬跟上面的改壞分開,免得互相蓋掉
    # 代碼審 r2 邊界 F12:放寬到碰不到順序與型別參數也要被反例抓到
    t = mc.CATALOG.read_text(encoding="utf-8")
    t = __import__("re").sub(r"主:`\\\.clickable\\b` `[^`]*`", lambda _m: "主:`\\.clickable\\b` `\\.padding\\b`", t, count=1)
    t = t.replace("主:`\\bResponse<Unit>\\|\\.isSuccessful\\b`", "主:`\\bResponse\\b\\|\\.isSuccessful\\b`")
    mc.CATALOG.write_text(t, encoding="utf-8")
    got = mc.situation_sample_problems(lumos=m)
    txt = "\n".join(f"{a}: {b}" for a, b in got)
    check("D1 ③改壞(r2 邊界 F12):D-34 主樣式放寬成不管順序 → 順序顛倒的反例沒提醒", any(a == "D-34" and "反例" in b and "padding 在前" in b for a, b in got), txt[:900])
    check("D1 ③改壞(r2 邊界 F12):D-23 放寬成任何 Response → Response<User> 的反例沒提醒", any(a == "D-23" and "反例" in b and "Response<實體>" in b for a, b in got), txt[:900])



# ── 盲判(Projects/Android寫法語意情境表態與盲判_計劃 範圍 4、6、7,S3–S7)──────────────────────────────
# 用 S2 那支檔:段一(第 8 到 14 行)候選列 D-1、段二(第 15 到 21 行)候選列 D-3。作者答:段一 D-1 適用照標準寫法(第 12 行)、段二 D-3 不適用。
_BJ_MAIN12 = {"applies": True, "variant": "main", "evidence": "app/Screen.kt:12"}


def _bj_run(root, cat, *args):
    return _sit_run(["code-loop", "blind-judge", *args, "--diff", "HEAD~1..HEAD", "--branch", "feat/sit", "--repo", str(root)], cat)


def _bj_setup(cat, question="x", kt=_SIT_S2_KT):
    """建 S2 的 repo、寫好作者表態(段一 D-1 適用照做、段二 D-3 不適用)→ (root, sha, 段身分清單 [段一, 段二])。"""
    import json as _j
    root, tpl, sha = _sit_s2_setup(cat, kt)
    segs = [s["seg"] for s in (tpl.get("kt-situation") or {}).get("segments") or []]
    sit = {"status": "satisfied", "question": question,
           "segments": [{"seg": segs[0], "rows": {"D-1": _BJ_MAIN12}}, {"seg": segs[1], "rows": {"D-3": {"applies": False}}}]}
    doc = dict(tpl)
    doc["kt-situation"] = sit
    f = root / "disp.json"
    f.write_text(_j.dumps(doc, ensure_ascii=False), encoding="utf-8")
    w = _sit_run(["code-loop", "dispositions", str(f), "--branch", "feat/sit", "--repo", str(root)], cat)
    assert w.returncode == 0, w.stderr[-400:]
    return root, sha, segs


def _bj_check(root, cat, sha):
    c = _sit_run(["code-loop", "check", "--diff", "HEAD~1..HEAD", "--at-sha", sha, "--branch", "feat/sit", "--repo", str(root)], cat)
    return c.returncode, c.stdout + c.stderr


def _bj_write(root, cat, doc, *flags):
    import json as _j
    f = root / "bj.json"
    f.write_text(_j.dumps(doc, ensure_ascii=False), encoding="utf-8")
    return _bj_run(root, cat, str(f), *flags)


def _bj_ans(segs, d1=(True, True), d3=(False, None), reason="看段材料判的"):
    """盲判答案:段一 D-1、段二 D-3 各一票;票是 (applies, followed)。"""
    def v(t):
        return {"applies": t[0], **({"followed": t[1]} if t[0] else {}), "reason": reason}
    return {"segments": [{"seg": segs[0], "rows": {"D-1": v(d1)}}, {"seg": segs[1], "rows": {"D-3": v(d3)}}]}


def _bj_events(root):
    return [e for e in _sit_gov_events(root) if e.get("gate") == "code-loop" and e.get("kind") == "blind-judge"]


def t_codeloop_writers_add_missing_tail_newline():
    """代碼審 code-android情境題盲判 r3 通才 F1:治理帳最後一行沒換行(寫一半、手改、別的工具截斷)時,code-loop 的兩支追加寫入器
    (表態與盲判共用的 _codeloop_gov_append、pass/skip 的 _codeloop_gov_log)要先補換行再寫——不然新事件黏在舊的最後一行後面,
    兩行一起解不開,表態寫成功卻讀不回、前一筆留痕也被吃掉。判準來源:JSON Lines 規格(https://jsonlines.org/ :最後一筆後的
    換行建議但不強制,所以帳尾可能沒換行)與同檔 _gate_event 既有的 _ledger_tail_needs_newline 做法。"""
    import json as _j
    import tempfile
    from pathlib import Path as _P

    def _parse(text):
        out = []
        for ln in text.splitlines():
            if not ln.strip():
                continue
            try:
                out.append(_j.loads(ln))
            except ValueError:
                return None
        return out

    m = _load_lumos_inproc()
    prev = {"ts": "2026-01-01T00:00:00+08:00", "gate": "code-loop", "kind": "pass", "branch": "feat/x", "head_sha": "a" * 40}
    with tempfile.TemporaryDirectory() as d:
        led = _P(d) / "docs" / ".governance-log.jsonl"
        led.parent.mkdir()
        led.write_text(_j.dumps(prev, ensure_ascii=False), encoding="utf-8")   # 帳尾刻意不留換行
        check("前置:帳尾真的沒換行", not led.read_bytes().endswith(b"\n"), repr(led.read_bytes()[-20:]))
        ev = {"ts": "2026-01-02T00:00:00+08:00", "gate": "code-loop", "kind": "dispositions", "branch": "feat/x",
              "head_sha": "b" * 40, "dispositions": {}}
        ok, why = m._codeloop_gov_append(d, ev)
        rows = _parse(led.read_text(encoding="utf-8"))
        check("表態寫入器:帳尾沒換行時寫完每一行都解得開、前一筆還在", ok and rows is not None and [r.get("kind") for r in rows] == ["pass", "dispositions"],
              f"ok={ok} why={why} {led.read_text(encoding='utf-8')[-300:]}")
        rec = m._codeloop_read_dispositions(d, "feat/x")
        check("表態寫入器:寫完讀得回來", bool(rec) and rec.get("head_sha") == "b" * 40, str(rec)[:200])
        led.write_text(_j.dumps(prev, ensure_ascii=False), encoding="utf-8")
        m._codeloop_gov_log(d, "feat/x", "skip", "因為 x", "c" * 40, "2026-01-03T00:00:00+08:00")
        rows = _parse(led.read_text(encoding="utf-8"))
        check("pass/skip 寫入器:帳尾沒換行時寫完每一行都解得開、前一筆還在", rows is not None and [r.get("kind") for r in rows] == ["pass", "skip"],
              led.read_text(encoding="utf-8")[-300:])
        led.write_text(_j.dumps(prev, ensure_ascii=False) + "\n", encoding="utf-8")
        m._codeloop_gov_append(d, ev)
        check("帳尾本來有換行時不多補空行", b"\n\n" not in led.read_bytes(), repr(led.read_bytes()[-40:]))
        bad = dict(ev, dispositions={"x": {"reason": "x\udcff"}})
        try:
            ok2, why2 = m._codeloop_gov_append(d, bad)
            raised = ""
        except Exception as e:   # noqa: BLE001 — 測的就是會不會丟
            ok2, why2, raised = None, "", e.__class__.__name__
        check("帶不能編碼字串的表態:回寫不進去、不丟例外(Issues/治理帳與審查帳其他讀寫函式的硬化缺口)", ok2 is False and not raised, f"ok={ok2} why={why2} raised={raised}")


def t_blind_judge_record_required():
    """[Android寫法語意情境表態與盲判 S3] 有情境段卻沒有盲判 → code-loop check 擋並印跑盲判的指令;結果檔一筆段身分對不上、
    列不在候選列、票不是布林、有不認得的欄位 → 整份拒收(rc2),治理帳不寫;寫入成功後放行、不留本機標記檔(紀錄只有治理帳一份,
    代碼審 r1 甲);同一格第二筆不覆蓋(整份都是已有的格 → rc2、帳不加);rebase(改提交訊息)後段材料不變的段照樣算有盲判;段材料改一行就變成沒有盲判;
    同一支檔兩段內容相同各有身分。判準來源:計劃範圍 4 與 S3 字面;段身分從工具樣板拿,不手算。"""
    cat = _sit_catalog()
    root, sha, segs = _bj_setup(cat)
    rc, out = _bj_check(root, cat, sha)
    check("S3 沒有盲判 → check 擋", rc == 1 and "缺第一盲判" in out, out[-800:])
    check("S3 擋下訊息印跑盲判的指令(--template 與寫入)", "要跑盲判" in out and "code-loop blind-judge --template" in out, out[-800:])
    ln = next((x for x in out.splitlines() if "缺第一盲判" in x), "")
    check("S3 缺盲判訊息一段一句、每段的身分只印一次(S8 實跑:同段多列重複印位置太長)", segs and all(ln.count(sg) == 1 for sg in segs), ln[:400])
    marker = root / "governance" / "code-loop" / "feat__sit.blind-judge.json"
    bad_cases = (
        ("段身分對不上", {"segments": [{"seg": "0" * 16, "rows": {"D-1": {"applies": False, "reason": "x"}}}] + _bj_ans(segs)["segments"]}),
        ("列不在候選列", {"segments": [{"seg": segs[0], "rows": {"D-3": {"applies": False, "reason": "x"}}}]}),
        ("applies 不是布林", {"segments": [{"seg": segs[0], "rows": {"D-1": {"applies": "yes", "reason": "x"}}}]}),
        ("適用時 followed 不是布林", {"segments": [{"seg": segs[0], "rows": {"D-1": {"applies": True, "reason": "x"}}}]}),
        ("不認得的欄位", {"segments": [{"seg": segs[0], "rows": {"D-1": {"applies": False, "reason": "x", "author": "y"}}}]}),
        ("同一段出現兩次", {"segments": _bj_ans(segs)["segments"] + _bj_ans(segs)["segments"][:1]}),
        ("不適用卻填了 followed", {"segments": [{"seg": segs[0], "rows": {"D-1": {"applies": False, "followed": True, "reason": "x"}}}]}),
        ("reason 空白", {"segments": [{"seg": segs[0], "rows": {"D-1": {"applies": False, "reason": "  "}}}]}),
        ("仲裁(--arbiter)但那格還沒有第一盲判", _bj_ans(segs), "--arbiter"),
    )
    for label, doc, *flags in bad_cases:
        w = _bj_write(root, cat, doc, *flags)
        check(f"S3 結果檔{label} → 整份拒收 rc2、帳不寫", w.returncode == 2 and not _bj_events(root) and not marker.exists(),
              w.stdout[-200:] + w.stderr[-300:])
    w = _bj_write(root, cat, _bj_ans(segs))
    check("S3 合格的結果 → 寫入 rc0、治理帳一筆 blind-judge、不留本機標記檔", w.returncode == 0 and len(_bj_events(root)) == 1 and not marker.exists(),
          w.stdout[-300:] + w.stderr[-300:])
    ev = _bj_events(root)[0] if _bj_events(root) else {}
    check("S3 治理帳那筆帶分支、版本、角色與 written_at", ev.get("branch") == "feat/sit" and ev.get("head_sha") == sha and ev.get("role") == "first"
          and ev.get("written_at"), str(ev)[:300])
    rc, out = _bj_check(root, cat, sha)
    check("S3 有第一盲判而且跟作者一致 → check 放行", rc == 0, out[-800:])
    m = _load_lumos_inproc()
    first = m._kt_bj_read(root, "feat/sit")
    w = _bj_write(root, cat, _bj_ans(segs, d1=(False, None)))
    rebuilt = m._kt_bj_read(root, "feat/sit")
    check("S3 同一格第二筆第一盲判 → 不覆蓋(整份都是已有的格:rc2、帳不加)、從治理帳折出的紀錄不變",
          w.returncode == 2 and len(_bj_events(root)) == 1 and rebuilt == first and first, w.stderr[-300:] + str(rebuilt)[:300])
    rows, _e = m._kt_decision_table(cat)
    ent = {"status": "satisfied", "question": "x",
           "segments": [{"seg": segs[0], "rows": {"D-1": _BJ_MAIN12}}, {"seg": segs[1], "rows": {"D-3": {"applies": False}}}]}
    subprocess.run(["git", "commit", "--amend", "-qm", "改提交訊息當作 rebase"], cwd=root, capture_output=True)
    sha2 = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
    segs2 = m._kt_situation_segments(root, "HEAD~1..HEAD", sha2, table=rows)
    probs, _notes = m._kt_bj_check(segs2, ent, rebuilt)
    check("S3 rebase 後段材料不變 → 段身分相同、照樣算有盲判", sha2 != sha and [s["seg"] for s in segs2] == segs and probs == [], str(probs))
    root3 = _sit_repo({"README2.md": "x\n"}, {"app/Screen.kt": _SIT_S2_KT.replace("val fifth = 5", "val fifth = 55")})
    sha3 = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root3, capture_output=True, text=True).stdout.strip()
    segs3 = m._kt_situation_segments(root3, "HEAD~1..HEAD", sha3, table=rows)
    ent3 = {**ent, "segments": [{"seg": segs3[0]["seg"], "rows": {"D-1": _BJ_MAIN12}}, {"seg": segs3[1]["seg"], "rows": {"D-3": {"applies": False}}}]}
    probs, _notes = m._kt_bj_check(segs3, ent3, rebuilt)
    check("S3 段材料裡改一行 → 那段換身分、判成沒有盲判(另一段照算)", segs3[0]["seg"] != segs[0] and segs3[1]["seg"] == segs[1]
          and len(probs) == 1 and "缺第一盲判" in probs[0] and segs3[0]["seg"] in probs[0], str(probs))
    twin = "package app\n\nclass A {\n    suspend fun f() = coroutineScope { 1 }\n}\n\nclass B {\n    suspend fun f() = coroutineScope { 1 }\n}\n"
    ts = m._kt_sit_text_segments("app/T.kt", twin, rows)
    check("S3 同一支檔兩段內容相同 → 各有身分", len(ts) == 2 and ts[0]["seg"] != ts[1]["seg"], str([s["seg"] for s in ts]))


def _bj_seg(sid, rows, file="app/A.kt"):
    return {"seg": sid, "file": file, "start": 1, "end": 9, "lines": [3], "rows": rows, "material": [1, 9], "_mat": "", "_code": [""] * 9}


def _bj_cell(first=None, arbiter=None):
    out = {}
    for k, t in (("first", first), ("arbiter", arbiter)):
        if t is not None:
            out[k] = {"applies": t[0], **({"followed": t[1]} if t[0] else {}), "reason": f"{k} 的理由"}
    return out


def t_blind_judge_majority():
    """[Android寫法語意情境表態與盲判 S4] 三方票的判法(行程內直接核 _kt_bj_check):作者票同第一盲判 → 過;第一盲判判適用但沒照做、
    或判不適用,沒有仲裁 → 擋(缺仲裁、印 --disagreements 指令);仲裁同作者 → 過並記仲裁採作者;兩位盲判一致判適用但沒照做 → 不擋、出多數決提醒(三方票與理由;
    其餘三方組合見 t_blind_judge_two_blinds_needed_for_majority);
    兩列都適用照做 → 過;作者選 alt 而盲判判照做 → 過;段放行的段不出多數決提醒,缺盲判照擋。整條路再跑一次:多數決提醒印在 check 輸出、
    記一筆 verdict=majority-against-author 的提醒帳,同一版本重核不重記。判準來源:計劃範圍 4(2026-11-06 改寫)與 S4 字面。"""
    m = _load_lumos_inproc()
    A = {"applies": True, "variant": "main", "evidence": "app/A.kt:3"}
    def run1(cell, ans=A, waived=frozenset()):
        segs = [_bj_seg("s1", ["D-1"])]
        ent = {"status": "satisfied", "question": "x", "segments": [{"seg": "s1", "rows": {"D-1": ans}}]}
        return m._kt_bj_check(segs, ent, {"s1": {"D-1": cell}} if cell is not None else {}, waived=waived)
    probs, notes = run1(_bj_cell((True, True)))
    check("S4 作者票同第一盲判 → 過,記下這格盲判終局判照做(證據提醒據此標誤報)", probs == [] and notes["majority"] == []
          and notes["followed"] == {("s1", "D-1")}, str(probs) + str(notes))
    probs, notes = run1(_bj_cell((True, False)))
    check("S4 作者判適用、第一盲判判適用但沒照做 → 不一致、沒仲裁就擋並印 --disagreements",
          len(probs) == 1 and "缺仲裁" in probs[0] and "--disagreements" in probs[0], str(probs))
    probs, notes = run1(_bj_cell((False, None)))
    check("S4 作者判適用、第一盲判判不適用、沒有仲裁 → 擋", len(probs) == 1 and "缺仲裁" in probs[0], str(probs))
    probs, notes = run1(_bj_cell((False, None), (True, True)))
    check("S4 仲裁票同作者 → 過並記仲裁採作者", probs == [] and notes["arbiter_author"] == 1 and notes["majority"] == [], str(notes))
    probs, notes = run1(_bj_cell((True, False), (True, False)))
    mj = notes["majority"]
    check("S4 兩位盲判一致判適用但沒照做(仲裁同第一盲判)→ 不擋、出一條多數決提醒,印三方票與理由",
          probs == [] and len(mj) == 1 and mj[0]["row"] == "D-1" and mj[0]["verdict"] == "majority-against-author"
          and "first 的理由" in mj[0]["text"] and "arbiter 的理由" in mj[0]["text"] and "作者" in mj[0]["text"], str(mj))
    probs, notes = run1(None)
    check("S4 ★對照★ 沒有任何盲判 → 擋缺第一盲判", len(probs) == 1 and "缺第一盲判" in probs[0], str(probs))
    segs = [_bj_seg("s2", ["D-1", "D-3"])]
    ent = {"status": "satisfied", "question": "x", "segments": [{"seg": "s2", "rows": {"D-1": A, "D-3": {**A, "variant": "alt"}}}]}
    probs, notes = m._kt_bj_check(segs, ent, {"s2": {"D-1": _bj_cell((True, True)), "D-3": _bj_cell((True, True))}})
    check("S4 一段兩列都適用、作者與盲判都判兩列照做(其中一列作者選 alt)→ 過", probs == [] and notes["majority"] == [], str(probs))
    probs, notes = run1(_bj_cell((True, False), (True, False)), waived=frozenset({"s1"}))
    check("S4 段放行的段 → 不出多數決提醒", probs == [] and notes["majority"] == [] and notes["waived_majority"] == 1, str(notes))
    probs, notes = run1(None, waived=frozenset({"s1"}))
    check("S4 段放行的段缺第一盲判 → 照擋(放行只關提醒)", len(probs) == 1 and "缺第一盲判" in probs[0], str(probs))
    root = _sit_repo({"README2.md": "x\n"}, {"app/Screen.kt": _SIT_S2_KT})
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
    both = [{"seg": "s1", "file": "app/A.kt", "row": "D-1", "variant": "main", "text": "證據樣式對不上"},
            {"seg": "s1", "file": "app/A.kt", "row": "D-1", "variant": "main", "verdict": "majority-against-author", "text": "多數判沒照做"}]
    m._kt_sit_reminder_log(str(root), sha, both)
    m._kt_sit_reminder_log(str(root), sha, both)
    w = [e for e in _sit_gov_events(root) if e.get("kind") == "warned"]
    check("S4 同一(段,列)的證據提醒與多數決提醒各記一筆(去重分種類)、重記不加",
          len(w) == 2 and {e.get("verdict") for e in w} == {None, "majority-against-author"}
          and [e.get("pending") for e in w if not e.get("verdict")] == ["blind-judge"], str(w)[:400])
    m._kt_sit_reminder_log(str(root), sha, [{"seg": f"t{i}", "file": "app/A.kt", "row": "D-1", "variant": "main", "text": "x"} for i in range(m._KT_SIT_LEDGER_CAP + 2)])
    w = [e for e in _sit_gov_events(root) if e.get("kind") == "warned"]
    check("S4 這些提醒是「有發現」、不是判不了:逐筆與總數那筆都寫明 0 項沒判完", any("count" in e for e in w) and {e.get("undecided", "沒寫") for e in w} == {0}, str(w)[-400:])
    _bj_majority_e2e()


def _bj_majority_e2e():
    cat = _sit_catalog()
    root, sha, segs = _bj_setup(cat)
    w = _bj_write(root, cat, _bj_ans(segs, d1=(True, False)))
    rc, out = _bj_check(root, cat, sha)
    check("S4 整條路:第一盲判判沒照做、沒仲裁 → check 擋並印 --disagreements", w.returncode == 0 and rc == 1 and "缺仲裁" in out
          and "--template --disagreements" in out, out[-800:])
    arb = {"segments": [{"seg": segs[0], "rows": {"D-1": {"applies": True, "followed": False, "reason": "兩支呼叫其實是串行"}}}]}
    w = _bj_write(root, cat, arb, "--arbiter")
    rc, out = _bj_check(root, cat, sha)
    check("S4 整條路:仲裁同第一盲判 → check 放行、印多數決提醒與三方理由", w.returncode == 0 and rc == 0 and "多數決" in out
          and "兩支呼叫其實是串行" in out, w.stderr[-300:] + out[-900:])
    def mj():
        return [e for e in _sit_gov_events(root) if e.get("kind") == "warned" and e.get("verdict") == "majority-against-author"]
    n1 = len(mj())
    _bj_check(root, cat, sha)
    check("S4 整條路:多數決提醒記一筆提醒帳(帶段與列),同一版本重核不重記", n1 == 1 and len(mj()) == 1 and mj()[0].get("seg") == segs[0]
          and mj()[0].get("row") == "D-1" and mj()[0].get("scope") == "kt-situation", str(mj())[:400])


def t_blind_judge_template_excludes_dispositions():
    """[Android寫法語意情境表態與盲判 S5] 先寫一份帶獨特字串的表態再印盲判材料:含每段的身分、檔名、段範圍、段材料(帶行號)、
    候選列的情境/標準寫法/不適用時三欄與出處(對應檢查的名稱、來源縮寫展開成網址),不含獨特字串;--missing 只列還缺第一盲判的
    (段,列)、--disagreements 只列作者與第一盲判不一致又沒仲裁的;超過 30 段分份、--part 印指定那份。判準來源:計劃範圍 4 與 S5 字面。"""
    import json as _j
    cat = _sit_catalog(_SIT_CATALOG.replace("| API-1 | 測 |\n| D-2", "| API-1 | SC |\n| D-2", 1) + _BJ_CATALOG_TAIL)
    uniq = "UNIQ-作者答案-7f3a9c"
    root, sha, segs = _bj_setup(cat, question=uniq)
    t = _bj_run(root, cat, "--template")
    doc = _j.loads(t.stdout) if t.stdout.strip().startswith("{") else {}
    ss = doc.get("segments") or []
    check("S5 材料是一份 JSON、兩段", t.returncode == 0 and [s.get("seg") for s in ss] == segs, t.stderr[-400:] + t.stdout[:300])
    s1 = ss[0] if ss else {}
    r1 = (s1.get("rows") or [{}])[0]
    check("S5 每段有檔名、段範圍、段材料(帶行號,含第 12 行原文)", s1.get("file") == "app/Screen.kt" and s1.get("range") == [8, 14]
          and "12| " in s1.get("material", "") and "val a = async { api.a() }" in s1.get("material", ""), str(s1)[:400])
    check("S5 候選列帶情境、標準寫法、不適用時三欄", r1.get("id") == "D-1" and r1.get("situation") == "互不依賴的呼叫"
          and "coroutineScope" in r1.get("standard", "") and "第二支要用第一支的結果" in r1.get("when_not", ""), str(r1)[:400])
    chk = (r1.get("checks") or [{}])[0]
    check("S5 候選列帶出處:對應檢查名稱、來源縮寫展開成網址(決策表那列的來源格也帶)", chk.get("id") == "API-1" and chk.get("name") == "互不依賴的呼叫要並行"
          and "https://example.com/sc-rules" in (chk.get("refs") or []) and "https://example.com/sc-rules" in (r1.get("source_refs") or []), str(r1)[:600])
    check("S5 材料不含表態裡的獨特字串、不含 variant 與 evidence", uniq not in t.stdout and "variant" not in t.stdout and "app/Screen.kt:12" not in t.stdout,
          t.stdout[:200])
    check("S5 材料帶作答格式與份數", doc.get("parts") == 1 and doc.get("part") == 1 and "answer_format" in doc and doc.get("role") == "first", str(doc.keys()))
    w = _bj_write(root, cat, {"segments": [_bj_ans(segs)["segments"][0]]})
    t = _bj_run(root, cat, "--template", "--missing")
    miss = _j.loads(t.stdout).get("segments") if t.stdout.strip().startswith("{") else None
    check("S5 --missing 只列還缺第一盲判的段與列", w.returncode == 0 and [(s["seg"], [r["id"] for r in s["rows"]]) for s in miss or []] == [(segs[1], ["D-3"])],
          str(miss)[:300] + t.stderr[-300:])
    t = _bj_run(root, cat, "--template", "--disagreements")
    dis = _j.loads(t.stdout).get("segments") if t.stdout.strip().startswith("{") else None
    check("S5 --disagreements:還沒有不一致 → 空清單", dis == [], str(dis)[:300] + t.stderr[-300:])
    _bj_write(root, cat, {"segments": [_bj_ans(segs, d3=(True, True))["segments"][1]]})
    t = _bj_run(root, cat, "--template", "--disagreements")
    doc = _j.loads(t.stdout) if t.stdout.strip().startswith("{") else {}
    dis = doc.get("segments")
    check("S5 --disagreements 只列不一致的(段,列)、角色是仲裁、不含第一盲判的理由", [(s["seg"], [r["id"] for r in s["rows"]]) for s in dis or []] == [(segs[1], ["D-3"])]
          and doc.get("role") == "arbiter" and "看段材料判的" not in t.stdout and uniq not in t.stdout, t.stdout[:400] + t.stderr[-300:])
    _bj_template_parts_and_same_function(cat)


_BJ_CATALOG_TAIL = r"""
## 來源縮寫

| 縮寫 | 網址 |
|---|---|
| SC | https://example.com/sc-rules |

## 主表

| 編號 | 名稱 | 壞寫法形狀 | 標準寫法 | 後果 | 現成規則 | 級 | 情境怎麼認 | 接電方式 | 通電批次 | 實測狀態 | 來源 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| API-1 | 互不依賴的呼叫要並行 | 串行 | 並行 | 慢 | 無 | B | 語意 | 表態對程式、盲判席 | 批三 | 無 | SC |
"""


def _bj_template_parts_and_same_function(cat):
    import json as _j
    # 同一個函式裡兩段(行號差 5 以上):各帶自己的段範圍
    body = ["        coroutineScope { }"] + ["        val k%d = %d" % (i, i) for i in range(6)] + ["        coroutineScope { }"]
    root = _sit_repo({"app/A.kt": _sit_file()}, {"app/A.kt": _sit_file(*body)})
    t = _sit_run(["code-loop", "blind-judge", "--template", "--diff", "HEAD~1..HEAD", "--branch", "feat/sit", "--repo", str(root)], cat)
    ss = _j.loads(t.stdout).get("segments") if t.stdout.strip().startswith("{") else []
    check("S5 同一個函式裡兩段 → 段材料相同、各帶自己的段範圍與命中行", len(ss) == 2 and ss[0]["material"] == ss[1]["material"]
          and ss[0]["range"] != ss[1]["range"] and ss[0]["hit_lines"] == [5] and ss[1]["hit_lines"] == [12], str([(s.get("range"), s.get("hit_lines")) for s in ss]))
    many = "".join("    suspend fun f%d() = coroutineScope { %d }\n" % (i, i) for i in range(35))
    root = _sit_repo({"app/B.kt": "package app\n\nclass B {\n}\n"}, {"app/B.kt": "package app\n\nclass B {\n" + many + "}\n"})
    outs = [_sit_run(["code-loop", "blind-judge", "--template", *extra, "--diff", "HEAD~1..HEAD", "--branch", "feat/sit", "--repo", str(root)], cat)
            for extra in ((), ("--part", "2"), ("--part", "3"))]
    d1 = _j.loads(outs[0].stdout) if outs[0].stdout.strip().startswith("{") else {}
    d2 = _j.loads(outs[1].stdout) if outs[1].stdout.strip().startswith("{") else {}
    check("S5 35 段 → 分兩份:第 1 份 30 段、--part 2 印其餘 5 段,stderr 講份數", d1.get("parts") == 2 and len(d1.get("segments") or []) == 30
          and d2.get("part") == 2 and len(d2.get("segments") or []) == 5 and "--part 2" in outs[0].stderr, outs[0].stderr[-300:])
    check("S5 --part 超出份數 → rc2", outs[2].returncode == 2, outs[2].stderr[-200:])


def t_pitfalls_situation_blind_judge_hint():
    """[Android寫法語意情境表態與盲判 S6] 有情境段時 pitfalls --diff 人讀輸出印「要跑盲判」與四步指令,推送前擋下訊息也有;
    沒有情境段時不印;blind-judge 在不算迴圈收尾的事件清單;同一個提交兩筆 blind-judge 在 gov 讀入時不被去重成一筆;
    AI 下的段放行在 doctor 列出直到 --ack(lint-waive 既有那套)。判準來源:計劃範圍 6 與 S6 字面。"""
    cat = _sit_catalog()
    root = _sit_repo({"README2.md": "x\n"}, {"app/Screen.kt": _SIT_S2_KT})
    r = _sit_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--repo", str(root)], cat)
    out = r.stdout + r.stderr
    check("S6 有情境段 → pitfalls 印要跑盲判與指令", "要跑盲判" in out and "code-loop blind-judge --template" in out and "--arbiter" in out, out[-900:])
    root0 = _sit_repo({"app/A.kt": _sit_file()}, {"app/A.kt": _sit_file("        val y = 1")})
    r0 = _sit_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--repo", str(root0)], cat)
    check("S6 ★對照★ 沒有情境段 → 不印", "要跑盲判" not in (r0.stdout + r0.stderr), r0.stdout[-400:])
    root2, sha, _segs = _bj_setup(cat)
    rc, out = _bj_check(root2, cat, sha)
    check("S6 推送前擋下訊息含要跑盲判與指令", rc == 1 and "要跑盲判" in out and "code-loop blind-judge --template" in out, out[-900:])
    m = _load_lumos_inproc()
    check("S6 blind-judge 在不算迴圈收尾的事件清單", ("code-loop", "blind-judge") in m.LOOP_NOT_CLOSE_EVENTS, "")
    import json as _j, shutil
    def ev(wa):
        return _j.dumps({"ts": "2026-11-06T10:00:00+08:00", "commit": "abc1234", "gate": "code-loop", "kind": "blind-judge", "hard": False,
                         "nodes": [], "note": "", "branch": "f", "head_sha": "abc1234" + "0" * 33, "role": "first", "written_at": wa,
                         "blind_judge": {"s1": {"file": "app/A.kt", "rows": {"D-1": {"applies": False, "reason": "x"}}}}}) + "\n"
    groot, vault = _stats_fixture("gctl-bj-", [ev("2026-11-06T10:00:00.000001+08:00"), ev("2026-11-06T10:00:00.000002+08:00")])
    try:
        r = run(vault, "gov", "--since", "9999", "--stats", expect_rc=0)
        line = next((ln for ln in r.stdout.splitlines() if ln.strip().startswith("code-loop")), "")
        check("S6 同一個提交兩筆 blind-judge → gov 讀入不去重成一筆(去重後 2)", line.split()[1:2] == ["2"], line)
    finally:
        shutil.rmtree(groot, ignore_errors=True)
    _bj_doctor_ai_waiver()


def _bj_doctor_ai_waiver():
    """AI 下的段放行(沒有互動終端)→ doctor 的新增告警放行段列出「情境題段放行裡 N 條是 AI 放的」;--ack 只認互動終端,所以 AI 標不掉。"""
    m = _load_lumos_inproc()
    root = _sit_repo({"README2.md": "x\n"}, {"app/Screen.kt": _SIT_S2_KT})
    ok, err = m._lint_waivers_add(root, "kt-situation:abcdef0123456789", "kt-situation", "app/Screen.kt", "測試用的段放行理由寫滿十個字", "t", origin="ai")
    check("S6 AI 段放行寫得進放行檔", ok, str(err))
    check("S6 AI 段放行還沒 ack → 情境段的待看計數 1(doctor 與推送前小結用這個數)", m._lint_waivers_ai_pending(root, situation=True) == 1, "")
    r = subprocess.run([sys.executable, GRAPHCTL, "lint-waive", "--ack", "--all", "--repo", str(root)], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    check("S6 沒有互動終端 --ack → 標不掉,計數照舊", m._lint_waivers_ai_pending(root, situation=True) == 1, r.stdout[-200:] + r.stderr[-200:])


def _bj_stats_events(n, pattern, row="D-1"):
    """造 n 個(段,列)的作者表態與第一盲判事件:pattern(i) → (作者適用?, 盲判 (applies, followed))。"""
    import json as _j
    base = {"ts": "2026-11-06T10:00:00+08:00", "commit": "abc1234", "gate": "code-loop", "hard": False, "nodes": [], "note": "", "branch": "f"}
    segs, judg = [], {}
    for i in range(n):
        a, (ba, bf) = pattern(i)
        sid = f"{row}-{i:014d}"[-16:]
        segs.append({"seg": sid, "rows": {row: ({"applies": True, "variant": "main", "evidence": "app/A.kt:3"} if a else {"applies": False})}})
        judg[sid] = {"file": f"app/F{i}.kt", "rows": {row: {"applies": ba, **({"followed": bf} if ba else {}), "reason": "x"}}}
    d = {**base, "kind": "dispositions", "head_sha": "abc1234" + "0" * 33, "written_at": f"2026-11-06T10:00:00.{n:06d}+08:00",
         "dispositions": {"kt-situation": {"status": "satisfied", "question": "q", "segments": segs}}}
    b = {**base, "kind": "blind-judge", "head_sha": "abc1234" + "0" * 33, "role": "first", "written_at": f"2026-11-06T10:01:00.{n:06d}+08:00",
         "blind_judge": judg}
    return [_j.dumps(d, ensure_ascii=False) + "\n", _j.dumps(b, ensure_ascii=False) + "\n"]


def t_gov_stats_situation_agreement():
    """[Android寫法語意情境表態與盲判 S7] gov --stats 情境段:每列作者判適用數、正一致率、相符率、二元 Cohen's kappa。
    手算樣本:25 個(段,列),作者判適用 15(i<15)、盲判判適用且照做的是 i<12 與 i 在 20..21(14 個):
    兩方都「適用且照做」12、作者適用盲判其他 3、作者其他盲判適用 2、兩方其他 8 → 相符 20/25=0.80;
    偶然一致 = 15/25*14/25 + 10/25*11/25 = 0.336+0.176 = 0.512;kappa = (0.80-0.512)/(1-0.512) = 0.590;正一致率 12/15 = 0.80。
    只有 10 個 → kappa 無意義留相符率;作者全判同一種 → kappa 無意義;被證據提醒過的(段,列)依盲判終局分真陽性、誤報、待確認;
    同一段後來又表態一次只認最早那筆。"""
    import json as _j, shutil
    m = _load_lumos_inproc()
    k = m._kappa2([(True, True)] * 12 + [(True, False)] * 3 + [(False, True)] * 2 + [(False, False)] * 8)
    check("S7 kappa 函式對手算樣本 0.590", k is not None and abs(k - 0.5902) < 0.001, str(k))
    check("S7 kappa 函式:一方全同一類 → None", m._kappa2([(True, True), (True, False)]) is None, "")
    def pat(i):
        return (i < 15, (True, True) if (i < 12 or 20 <= i <= 21) else (False, None))
    gov = _bj_stats_events(25, pat)
    gov += _bj_stats_events(10, lambda i: (i < 5, (True, True) if i < 4 else (False, None)), row="D-3")
    gov += _bj_stats_events(22, lambda i: (True, (True, True) if i < 20 else (True, False)), row="D-5")
    # 證據提醒:D-1 第 0 段(盲判判照做 → 誤報)、第 13 段(盲判判不適用 → 真陽性)、一個沒盲判的段(待確認)
    def warned(seg, row="D-1"):
        return _j.dumps({"ts": "2026-11-06T10:02:00+08:00", "commit": "abc1234", "gate": "code-loop", "kind": "warned", "hard": False, "nodes": [],
                         "note": "x", "head_sha": "abc1234" + "0" * 33, "scope": "kt-situation", "seg": seg, "row": row,
                         "variant": "main", "pending": "blind-judge"}) + "\n"
    sid = lambda i, row="D-1": f"{row}-{i:014d}"[-16:]
    # 第 13 段作者判適用、第一盲判判不適用 → 要仲裁才有終局;仲裁也判不適用 → 多數判作者錯 = 真陽性
    gov.append(_j.dumps({"ts": "2026-11-06T10:03:00+08:00", "commit": "abc1234", "gate": "code-loop", "kind": "blind-judge", "hard": False,
                         "nodes": [], "note": "", "branch": "f", "head_sha": "abc1234" + "0" * 33, "role": "arbiter",
                         "written_at": "2026-11-06T10:03:00.000001+08:00",
                         "blind_judge": {sid(13): {"file": "app/F13.kt", "rows": {"D-1": {"applies": False, "reason": "x"}}}}}) + "\n")
    gov += [warned(sid(0)), warned(sid(1)), warned(sid(13)), warned("ffffffffffffffff")]
    # 同一段後來又有一筆表態(作者改判不適用):統計只認最早那筆,D-1 的數字不變
    later = _j.loads(_bj_stats_events(1, lambda i: (False, (False, None)))[0])
    later["written_at"] = "2026-11-06T11:00:00.000001+08:00"
    later["dispositions"]["kt-situation"]["segments"][0]["seg"] = sid(0)
    gov.append(_j.dumps(later, ensure_ascii=False) + "\n")
    root, vault = _stats_fixture("gctl-bjst-", gov)
    try:
        r = run(vault, "gov", "--since", "9999", "--stats", expect_rc=0)
        out = r.stdout
        d1 = next((ln for ln in out.splitlines() if "D-1:" in ln and "作者判適用" in ln), "")
        check("S7 25 個樣本:印作者判適用 15、正一致率 0.80、相符率 0.80、kappa 0.59", "作者判適用 15" in d1 and "正一致率 0.80" in d1
              and "相符率 0.80" in d1 and "kappa 0.59" in d1, out[-1500:])
        d3 = next((ln for ln in out.splitlines() if "D-3:" in ln and "作者判適用" in ln), "")
        check("S7 只有 10 個 → kappa 無意義、留相符率", "kappa 無意義" in d3 and "相符率 0.90" in d3, d3)
        d5 = next((ln for ln in out.splitlines() if "D-5:" in ln and "作者判適用" in ln), "")
        check("S7 作者全判同一種(22 個全適用)→ kappa 無意義", "kappa 無意義" in d5 and "作者判適用 22" in d5, d5)
        conf = next((ln for ln in out.splitlines() if "提醒確認" in ln and "D-1" in ln), "")
        check("S7 證據提醒依盲判終局:D-1 真陽性 1(仲裁同第一盲判)、誤報 2(第一盲判同作者照做)、待確認 1(沒盲判)",
              "真陽性 1、誤報 2、待確認 1" in conf, out[-1500:])
        check("S7 仲裁採盲判 1", "仲裁採作者 0、採盲判 1" in out, out[-1500:])
    finally:
        shutil.rmtree(root, ignore_errors=True)
