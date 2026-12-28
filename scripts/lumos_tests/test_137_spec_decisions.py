# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_137_spec_decisions:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ───────────── 選擇點與人裁依模組換指令 S2:同一個平台多個模組組時,各項狀態各歸各組(Projects/選擇點與人裁依模組換指令_計劃)─────────────
# 判準來源:計劃〈預期值表〉S2 十五列(535–549 行)。組鍵一律兩格 (平台名, 模組資料夾或 None)。
# 行程內那幾列(到齊判定、換候選、抽查)用「半手造」:專案樹、設定與 _ChoiceKillRun 都是真的,組配方走真的 add(),
# 只把「這一行由哪幾支測試守」與寫帳兩處換成探針;組鍵由守衛資料的 gkeys 給(計劃〈選擇點端〉)。
_MCD_PLAN = "Projects/選擇_計劃.md"
_MCD_APP_CMD = "gradlew :app:testDebugUnitTest --tests '*{method}'"
_MCD_TABLE = {"core/money": "gradlew :core:money:test --tests '*{method}'",
              "feature/checkout/impl": "gradlew :feature:checkout:impl:testDebugUnitTest --tests '*{method}'",
              "feature/cart": "gradlew :feature:cart:testDebugUnitTest --tests '*{method}'"}
_MCD_BUILDS = ("app", "core/money", "feature/checkout/impl", "feature/cart", "lib/extra")
_MCD_KT = {"app/src/test/kotlin/AppTest.kt": ("appOnly", "appTwo"),
           "core/money/src/test/kotlin/MoneyTest.kt": ("moneyOnly", "moneyTwo"),
           "feature/checkout/impl/src/test/kotlin/CheckoutTest.kt": ("checkoutOnly", "checkoutTwo"),
           "feature/cart/src/test/kotlin/CartTest.kt": ("cartOnly", "cartTwo")}
_MCD_NO, _MCD_MONEY = ("android", None), ("android", "core/money")
_MCD_CO, _MCD_CART = ("android", "feature/checkout/impl"), ("android", "feature/cart")
_MCD_GK = {"appOnly": _MCD_NO, "appTwo": _MCD_NO, "moneyOnly": _MCD_MONEY, "moneyTwo": _MCD_MONEY,
           "checkoutOnly": _MCD_CO, "checkoutTwo": _MCD_CO, "cartOnly": _MCD_CART, "cartTwo": _MCD_CART}
_MCD_SRC_A = "feature/checkout/impl/src/main/kotlin/Checkout.kt"
_MCD_SRC_B = "feature/checkout/impl/src/main/kotlin/Other.kt"
# 540 行的對照值:動程式之前(平台名 android、測試名 sameCase、測試指紋 mcdblob0001、覆蓋腳本版本固定成 mcdver000001)算出的續跑快取檔名
_MCD_CACHE_BEFORE = "8e94884a8172086b35a4ed37.exec"


def _mcd_call(what, fn, default=None):
    """叫一支(可能還沒實作的)函式:丟例外就記一條失敗的 check(例外文字放細節)、回 default,整支測試繼續往下。"""
    try:
        return fn()
    except Exception as e:   # 還沒實作:AttributeError、TypeError;實作後真的錯也會在這裡紅,不會被吃掉
        check(f"S2 {what}:叫得起來、不丟例外", False, f"{type(e).__name__}: {e}"[:300])
        return default


def _mcd_cfg(table=None, **kw):
    return {"platforms": {"android": {"profile": "kotlin-junit", "root": ".", "run_cmd": _MCD_APP_CMD,
                                      "module_cmds": dict(_MCD_TABLE if table is None else table), **kw}}}


def _mcd_unit_repo(m):
    """行程內那幾列用的小專案(真的 git repo、例設定的樹與設定)→ (專案根, 引擎那一支載入出來的平台設定)。"""
    top = _mc_tmp("mcd")
    _kr_init_repo(top)
    _mc_tree(top, builds=_MCD_BUILDS, tests=_MCD_KT)
    for rel in (_MCD_SRC_A, _MCD_SRC_B):
        (top / rel).parent.mkdir(parents=True, exist_ok=True)
        (top / rel).write_text("val a = 1\nval b = 2\n", encoding="utf-8")
    _kr_commit(top, "base")
    pd, _err = _mc_load(m, top, _mcd_cfg())
    return top, pd


def _mcd_ident(rel, tag="a"):
    return {"file": rel, "fp": (tag * 16)[:16], "row": "C-7", "old": "val a = 1", "new": f"val a = 1 /*{tag}*/", "new_sha": (tag * 16)[:16]}


def _mcd_kr(m, top, pd, by_file):
    """半手造的 _ChoiceKillRun:by_file {正式碼檔: 守它的測試名們}。守衛資料帶 gkeys(每支測試的組鍵)與 kpdata(引擎那一份設定)。
    → (kr, 判定事件清單, 其他事件清單 [(kind, extra)], 還原函式)。寫帳兩支換成收進清單的探針、守的測試排序換成照 by_file。"""
    import io
    import types
    names = list(dict.fromkeys(n for ns in by_file.values() for n in ns))
    tests = [{"plat": "android", "name": n, "ref": f"android:{n}", "clauses": [f"Projects/選擇_計劃#S{i}"], "plans": [_MCD_PLAN],
              "keys": [(_MCD_PLAN, i)]} for i, n in enumerate(names, 1)]
    guard = {"tests": tests, "live": [_MCD_PLAN], "pdata": pd, "kpdata": pd, "gkeys": {("android", n): (_MCD_GK[n], None) for n in names}}
    recs, evs = [], []
    saved = (m._choice_record, m._choice_gate_event, m._choice_test_order)
    m._choice_record = lambda _rr, _h, extra: recs.append(extra) or True
    m._choice_gate_event = lambda _rr, kind, _note, _what, **kw: evs.append((kind, kw.get("extra"))) or True
    m._choice_test_order = lambda g, rel: [t for t in g["tests"] if t["name"] in by_file[rel]]

    def restore():
        m._choice_record, m._choice_gate_event, m._choice_test_order = saved
    kr = m._ChoiceKillRun(types.SimpleNamespace(find=lambda _n: _MCD_PLAN), top, "d" * 40, guard, {}, "s" * 16, 60)
    kr.out, kr.rel = io.StringIO(), _MCD_PLAN
    return kr, recs, evs, restore


def _mcd_add(kr, rel, line, tag="a", more=None):
    x = {"file": rel, "line": line, "fp": (tag * 16)[:16], "status": "mutant", "mutant": {"row": "C-7", "identity": _mcd_ident(rel, tag)}}
    if more is not None:
        x["more"] = more
    _mcd_call(f"組配方 add({rel}:{line})", lambda: kr.add(x))
    return f"{rel}:{line}"


def _mcd_row(m, r, verdict, **kw):
    """引擎交給逐列回呼的列(形狀照 _KillHooks.flush:模組組的列帶當前那一組的 module)。"""
    mod = _MCD_GK[r["test"]][1]
    return {"recipe_id": m._kill_recipe_id(_MCD_PLAN, r), "platform": r["platform"], "group": r["group"], "verdict": verdict, "weak": False, "weak_why": [],
            "detail": "", "compile_error": False, "fail_excerpt": "", **({"module": mod} if mod is not None else {}), **kw}


def _mcd_state_ready(m):
    """535 行:跨兩個模組組的行,只到一組的覆蓋資料時不判定、兩組到齊才判。"""
    top, pd = _mcd_unit_repo(m)
    kr, recs, _evs, restore = _mcd_kr(m, top, pd, {_MCD_SRC_A: ("checkoutOnly", "cartOnly"), _MCD_SRC_B: ("checkoutOnly",)})
    try:
        check("S2 [535 前置] 例設定載入沒有表的錯、三個模組都有模組平台資料", not pd["platforms"]["android"].get("module_cmds_error")
              and sorted((pd.get("derived") or {}).get("android") or {}) == sorted(_MCD_TABLE), str(pd)[:400])
        la, lb = _mcd_add(kr, _MCD_SRC_A, 1, "a"), _mcd_add(kr, _MCD_SRC_B, 1, "b")
        pa = kr.plan_of.get(la) or {}
        check("S2 [535 前置] 跨組那一行的 plats 是兩個組鍵、有兩條配方(每支測試一條)", pa.get("plats") == {_MCD_CO, _MCD_CART}
              and sorted(r["test"] for r in kr.recipes if r["group"] == la) == ["cartOnly", "checkoutOnly"], f"{pa.get('plats')} {kr.recipes}"[:500])

        def none():
            return {"cls": "none", "why": "", "keep": set(), "pass": set()}
        _mcd_call("on_prep(checkout 那一組的組鍵)", lambda: kr.on_prep(_MCD_CO, {la: none(), lb: none()}))
        check("S2 [535] 只有 (android, feature/checkout/impl) 交回覆蓋資料 → 跨兩組的那一行還沒有判定事件", not [e for e in recs if e["file"] == _MCD_SRC_A],
              str(recs)[:400])
        check("S2 [535 ★對照★] 同一次回呼裡只被 checkout 那一組守的行已經到齊、有判定(回呼真的在判)",
              [(e["verdict"], e["via"]) for e in recs if e["file"] == _MCD_SRC_B] == [("survived", "cov")], str(recs)[:400])
        _mcd_call("on_prep(cart 那一組的組鍵)", lambda: kr.on_prep(_MCD_CART, {la: none()}))
        check("S2 [535] 另一組 (android, feature/cart) 也交回之後才有判定事件(依覆蓋判的存活一筆)",
              [(e["verdict"], e["via"]) for e in recs if e["file"] == _MCD_SRC_A] == [("survived", "cov")], str(recs)[:400])
    finally:
        restore()
        _mc_cleanup(top)


def _mcd_state_swap(m):
    """536 行:一組換候選只清那一組的列、另一組的列留著;取配方只拿那一組的。"""
    top, pd = _mcd_unit_repo(m)
    kr, _recs, _evs, restore = _mcd_kr(m, top, pd, {_MCD_SRC_A: ("checkoutOnly", "cartOnly")})
    try:
        id2 = _mcd_ident(_MCD_SRC_A, "b")
        la = _mcd_add(kr, _MCD_SRC_A, 1, "a", more=lambda skip=(): {"row": "C-7", "identity": id2} if "b" * 16 not in skip else None)
        p = kr.plan_of.get(la) or {"rows": {}}
        got = _mcd_call("recipes_of(行, checkout 組鍵)", lambda: kr.recipes_of(la, _MCD_CO), default=None)
        check("S2 [536] recipes_of(行, (android, feature/checkout/impl)) 只回綁 checkoutOnly 的那一條(不拿 cart 那一組的)",
              got is not None and [r["test"] for r in got] == ["checkoutOnly"], str(got)[:300])
        got = _mcd_call("recipes_of(行, cart 組鍵)", lambda: kr.recipes_of(la, _MCD_CART), default=None)
        check("S2 [536 ★對照★] recipes_of(行, (android, feature/cart)) 回綁 cartOnly 的那一條", got is not None and [r["test"] for r in got] == ["cartOnly"],
              str(got)[:300])
        old = {"verdict": "survived", "weak": False, "compile_error": False, "module": "feature/cart", "platform": "android"}
        p["rows"][("android", "cartOnly")] = dict(old)
        p["rows"][("android", "checkoutOnly")] = dict(old, module="feature/checkout/impl")
        check("S2 [536 前置] 換候選之前兩支測試都有列", sorted(p["rows"]) == [("android", "cartOnly"), ("android", "checkoutOnly")], str(p["rows"]))
        new = _mcd_call("on_swap(checkout 組鍵, 行, 編不過的候選)", lambda: kr.on_swap(_MCD_CO, la, {"a" * 16}), default=None)
        rows = (kr.plan_of.get(la) or {}).get("rows") or {}
        check("S2 [536 前置] 真的換到下一個候選(這一行現在的壞法是候選 b)",
              ((kr.plan_of.get(la) or {}).get("x") or {}).get("mutant", {}).get("identity", {}).get("new_sha") == "b" * 16, str(kr.plan_of.get(la))[:300])
        check("S2 [536] 換完之後 cartOnly 那一列還在", ("android", "cartOnly") in rows, str(rows))
        check("S2 [536] 換完之後 checkoutOnly 的舊列不在", ("android", "checkoutOnly") not in rows, str(rows))
        check("S2 [536] 換完之後這一行的 plats 仍是兩個組鍵", (kr.plan_of.get(la) or {}).get("plats") == {_MCD_CO, _MCD_CART},
              str((kr.plan_of.get(la) or {}).get("plats")))
        check("S2 [536] on_swap 回的新配方只有這一組的(綁 checkoutOnly、壞法是候選 b)",
              new is not None and [(r["test"], r["new"]) for r in new] == [("checkoutOnly", id2["new"])], str(new)[:300])
    finally:
        restore()
        _mc_cleanup(top)


def _mcd_state_audit(m):
    """539 行:抽查判「殺掉它的測試在不在經過的測試裡」用組鍵的第一格組測試鍵。"""
    import contextlib
    import io

    def go(killer):
        top, pd = _mcd_unit_repo(m)
        kr, recs, evs, restore = _mcd_kr(m, top, pd, {_MCD_SRC_A: ("checkoutOnly", "checkoutTwo")})
        kr.audit_n = 1
        la = _mcd_add(kr, _MCD_SRC_A, 1, "a")
        seen = {}

        def fake_gk(_env, _node, recipes_override=None, on_row=None, **_kw):
            # 引擎的順序:這一組先交覆蓋分類(只有 checkoutOnly 經過),再逐條交列
            seen["prep"] = _mcd_call("on_prep(checkout 組鍵;clause、只有 checkoutOnly 經過)", lambda: kr.on_prep(
                _MCD_CO, {la: {"cls": "clause", "why": "", "keep": {"checkoutOnly"}, "pass": {"checkoutOnly"}}}), default="x")
            for r in recipes_override or []:
                on_row(_mcd_row(m, r, "killed" if r["test"] == killer else "survived"))
            return 0
        keep = m.cmd_guard_kill
        m.cmd_guard_kill = fake_gk
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                _mcd_call("_ChoiceKillRun.run(抽查那一案)", kr.run)
        finally:
            m.cmd_guard_kill = keep
            restore()
            _mc_cleanup(top)
        return kr, recs, [ex for kind, ex in evs if kind == "cov-audit"], la
    kr, recs, aud, la = go("checkoutOnly")
    check("S2 [539 前置] 這一行被抽到(clause 的行抽 1 行)、照跑全部、判殺掉", kr.audits.get(la) == "clause"
          and [(e["verdict"], e["killing_test"]) for e in recs] == [("killed", "android:checkoutOnly")], f"{kr.audits} {recs}"[:400])
    check("S2 [539] 被經過的 checkoutOnly 殺掉 → 抽查那筆事件 wrong 是否", len(aud) == 1 and aud[0].get("wrong") is False and aud[0].get("killed") is True,
          str(aud)[:300])
    check("S2 [539] 抽查那筆事件 killing_test 是 android:checkoutOnly", len(aud) == 1 and aud[0].get("killing_test") == "android:checkoutOnly", str(aud)[:300])
    _kr2, _recs2, aud2, _la2 = go("checkoutTwo")
    check("S2 [539 ★對照★] 改成被沒經過的 checkoutTwo 殺掉 → wrong 是真(wrong 不是固定回否)",
          len(aud2) == 1 and aud2[0].get("wrong") is True and aud2[0].get("killing_test") == "android:checkoutTwo", str(aud2)[:300])


def _mcd_state_paths(m):
    """540、541、542 行:續跑快取檔名、結果資料夾與覆蓋資料檔的位置、組鍵排序與標籤。"""
    import types
    # 540:續跑快取檔名(第一個參數收組鍵;查測試指紋用組鍵第一格加測試名;有模組時雜湊輸入尾端多接一格)
    keep_ver = m._CHOICE_COV_INIT_VER
    m._CHOICE_COV_INIT_VER = "mcdver000001"
    try:
        prep = m._KillPrep(_ckm_time.monotonic() + 600, set(), {}, None, cache="/mcd-cache", blob_of={("android", "sameCase"): "mcdblob0001"})
        got = {g: _mcd_call(f"_cache_path({g}, sameCase)", lambda g=g: prep._cache_path(g, "sameCase")) for g in (_MCD_MONEY, _MCD_CART, _MCD_NO)}
        base = {g: (_os_mod.path.basename(v) if isinstance(v, str) else v) for g, v in got.items()}
        check("S2 [540] 三個組鍵都算得出檔名(不是 None:查測試指紋用組鍵第一格加測試名)、都在快取資料夾底下",
              all(isinstance(v, str) and _os_mod.path.dirname(v) == "/mcd-cache" for v in got.values()), str(got))
        check("S2 [540] 兩個模組組 (android, core/money)、(android, feature/cart) 的檔名不同",
              isinstance(base[_MCD_MONEY], str) and isinstance(base[_MCD_CART], str) and base[_MCD_MONEY] != base[_MCD_CART], str(base))
        check("S2 [540] 第二格是無的那一次,檔名跟動程式之前用平台名 android 算的對照值逐字相同", base[_MCD_NO] == _MCD_CACHE_BEFORE, f"{base[_MCD_NO]} != {_MCD_CACHE_BEFORE}")
        check("S2 [540] 模組組的檔名都跟無模組組的不同(有模組時多算一格)", base[_MCD_NO] not in (base[_MCD_MONEY], base[_MCD_CART]), str(base))
        miss = _mcd_call("_cache_path(組鍵, 指紋表裡沒有的測試名)", lambda: prep._cache_path(_MCD_MONEY, "notThere"), default="x")
        check("S2 [540 ★對照★] 測試指紋表裡沒有的測試名 → None(算得出檔名不是因為一律回字串)", miss is None, str(miss))
    finally:
        m._CHOICE_COV_INIT_VER = keep_ver
    # 541:模組組找測試結果與覆蓋資料檔用表的鍵當資料夾(指令裡的 Gradle 路徑寫成 :checkout: 也一樣)
    wt = _mc_tmp("mcd-wt")
    out = _mc_tmp("mcd-out")
    try:
        for d in ("feature/checkout/impl", "checkout"):
            (wt / d).mkdir(parents=True)
        real = _os_mod.path.realpath(str(wt))
        shape = m._choice_merge_shape("gradlew :checkout:testDebugUnitTest --tests '*{method}'")
        check("S2 [541 前置] 指令的 Gradle 路徑是 :checkout:(不是資料夾 feature/checkout/impl),推得出形狀",
              bool(shape) and list(shape["parts"]) == ["checkout"] and shape["task"] == "testDebugUnitTest", str(shape))
        mod = "feature/checkout/impl"
        want_res = _os_mod.path.join(real, "feature", "checkout", "impl", "build", "test-results", "testDebugUnitTest")
        want_exec = _os_mod.path.join(real, "feature", "checkout", "impl", "build", "outputs", "unit_test_code_coverage", "debugUnitTest", "testDebugUnitTest.exec")
        got = _mcd_call("_choice_merge_results_dir(…, module=)", lambda: m._choice_merge_results_dir(str(wt), str(wt), shape, module=mod))
        check("S2 [541] 測試結果資料夾在執行目錄的 feature/checkout/impl 底下,不是 checkout 底下", got == want_res, f"{got}\n{want_res}")
        old = m._choice_merge_results_dir(str(wt), str(wt), shape)
        check("S2 [541 ★對照★] 不給 module(無模組組)照舊用 Gradle 路徑各段:在 checkout 底下",
              old == _os_mod.path.join(real, "checkout", "build", "test-results", "testDebugUnitTest"), str(old))
        got = _mcd_call("_choice_merge_results_dir(執行目錄在工作樹外, module=)", lambda: m._choice_merge_results_dir(str(out), str(wt), shape, module=mod), default="x")
        check("S2 [541] 圍欄不變:模組組的位置不在工作樹裡 → None", got is None, str(got))

        def ctx(module, run_dir=wt):
            return types.SimpleNamespace(run_dir=str(run_dir), wt=str(wt), plat="android", module=module, gkey=("android", module))
        got = _mcd_call("_choice_cov_exec_path(模組組的現場資料)", lambda: m._choice_cov_exec_path(ctx(mod), shape))
        check("S2 [541] 覆蓋資料檔在執行目錄的 feature/checkout/impl 底下,不是 checkout 底下", got == (want_exec, "debug"), f"{got}\n{want_exec}")
        old = _mcd_call("_choice_cov_exec_path(無模組組的現場資料)", lambda: m._choice_cov_exec_path(ctx(None), shape))
        check("S2 [541 ★對照★] 現場資料的 module 是 None(無模組組)照舊:在 checkout 底下",
              old == (_os_mod.path.join(real, "checkout", "build", "outputs", "unit_test_code_coverage", "debugUnitTest", "testDebugUnitTest.exec"), "debug"), str(old))
        got = _mcd_call("_choice_cov_exec_path(執行目錄在工作樹外)", lambda: m._choice_cov_exec_path(ctx(mod, out), shape), default="x")
        check("S2 [541] 圍欄不變:模組組的覆蓋資料檔不在工作樹裡 → None", got is None, str(got))
    finally:
        _mc_cleanup(wt, out)
    # 542:組鍵排序(None 不能跟字串比)與印給人看的標籤
    src = [("android", "core/money"), ("android", None), ("ios", None), ("android", "app2")]
    got = _mcd_call("sorted(…, key=_kill_gkey_sort)", lambda: sorted(src, key=m._kill_gkey_sort))
    check("S2 [542] 同一個平台的無模組組與模組組並存,帶 _kill_gkey_sort 排序不丟例外、無模組組排在它的模組組前面",
          got == [("android", None), ("android", "app2"), ("android", "core/money"), ("ios", None)], str(got))
    check("S2 [542] _kill_gkey_label:第二格是 None 回平台名本身", _mcd_call("_kill_gkey_label(無模組組)", lambda: m._kill_gkey_label(("android", None))) == "android", "")
    check("S2 [542] _kill_gkey_label:模組組回「平台 <平台名> 模組 <資料夾>」",
          _mcd_call("_kill_gkey_label(模組組)", lambda: m._kill_gkey_label(_MCD_CO)) == "平台 android 模組 feature/checkout/impl", "")
    odd = ("and\u200broid", "core/mo\x1bney")
    shown = [m._module_cmds_show(v) for v in odd]
    check("S2 [542] _kill_gkey_label:兩格各過 _module_cmds_show(看不見的字與控制字元不原樣印)", shown[0] != odd[0] and shown[1] != odd[1]
          and _mcd_call("_kill_gkey_label(含看不見的字)", lambda: m._kill_gkey_label(odd)) == f"平台 {shown[0]} 模組 {shown[1]}", str(shown))



# 端到端那幾列(537、538、543–549)用另一位交付的「例設定」固定件(_mcx_*),這裡只包一層「讓某一次測試呼叫變慢」:
# 假 gradlew 的 __mark__ 只對得到單一個壞法編號,平行那一列要「每個子程序各自的壞法都慢」,所以在它前面疊一支小腳本。
# 環境變數 MCD_SLOW=<測試名>:<壞法編號或 *>:<秒>:這次是只帶那一支測試的呼叫、樹上套著那個壞法(* 是任何壞法)時,先建 MCD_MARK 指的檔(有給才建)、
# 睡那麼久,再照原樣交給真的假 gradlew(gradlew-real)。沒設 MCD_SLOW 時就是直接轉交。
_MCD_SLOW = r"""import os, re, sys, time
real = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gradlew-real")
spec = os.environ.get("MCD_SLOW", "")
if spec:
    test, state, secs = spec.split(":")
    args = sys.argv[1:]
    names = [args[i + 1].lstrip("*") for i, a in enumerate(args[:-1]) if a == "--tests"]
    top = os.getcwd()
    while not os.path.exists(os.path.join(top, "tests", "beh.json")):
        top = os.path.dirname(top)
    muts = []
    for d, subs, files in os.walk(top):
        subs[:] = sorted(x for x in subs if x not in (".git", "build", "docs", "tests", ".lumos", ".gradle"))
        if "/src/main/" in d.replace(os.sep, "/") + "/":
            for f in sorted(files):
                if f.endswith(".kt"):
                    muts += re.findall(r"a(\d+) !== b\1", open(os.path.join(d, f), encoding="utf-8").read())
    if names == [test] and muts and state in ("*", muts[0]):
        if os.environ.get("MCD_MARK"):
            open(os.environ["MCD_MARK"], "w").close()
        time.sleep(float(secs))
os.execv(real, [real] + sys.argv[1:])
"""
# 平行那一列的主程序:另開 Python 載入 lumos,把讀結果檔那一支包一層「先把結果檔原文抄一份出來」再照原樣讀(結果檔在主程序收尾時就刪了)
_MCD_PARENT = ("import importlib.machinery, importlib.util, json, sys\nfrom pathlib import Path\n"
               "ld = importlib.machinery.SourceFileLoader('_lumos_mcd', sys.argv[1])\nsp = importlib.util.spec_from_loader('_lumos_mcd', ld)\n"
               "m = importlib.util.module_from_spec(sp)\nld.exec_module(m)\nreal = m._choice_shard_read_result\n\n\n"
               "def spy(path):\n    try:\n        raw = Path(path).read_text(encoding='utf-8')\n    except OSError:\n        raw = ''\n"
               "    with open(sys.argv[3], 'a', encoding='utf-8') as fh:\n        fh.write(json.dumps(raw) + '\\n')\n    return real(path)\n\n\n"
               "m._choice_shard_read_result = spy\n"
               "sys.exit(m.cmd_choice_kill(m.Env(Path(sys.argv[2])), diff='main..HEAD', max_seconds=float(sys.argv[4])))\n")
_MCD_RESULT_KEYS = {"rc", "killed", "survived", "no_result", "unrun", "wrote_fail", "interrupted"}   # 平行結果檔原本那七個鍵(字面值,不讀程式的常數)
_MCD_CO_TASK, _MCD_CART_TASK = ":feature:checkout:impl:testDebugUnitTest", ":feature:cart:testDebugUnitTest"
_MCD_CROSS_HEAD = "的守衛測試分在多個組"
_MCD_ONLY_HEAD = "  lumos choice-kill --only"


def _mcd_slow_wrap(fake):
    """在固定件的假 gradlew 前面疊上 _MCD_SLOW(原本那支改名 gradlew-real)。"""
    g = Path(fake) / "gradlew"
    g.rename(Path(fake) / "gradlew-real")
    g.write_text(f"#!{sys.executable}\n" + _MCD_SLOW, encoding="utf-8")
    g.chmod(0o755)


def _mcd_popen(root, fake, info, args=(), floor="3", cmd=None, **env):
    """背景開一次 lumos choice-kill --diff main..HEAD(形狀同 _ck_run;cmd 給了就跑那一條)→ Popen。幾個情境同時跑,省牆上時間。"""
    cmd = cmd or [sys.executable, GRAPHCTL, "--vault", str(Path(root) / _KSP_V), "choice-kill", "--diff", "main..HEAD", *args]
    return subprocess.Popen(cmd, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=_ck_env(fake, info.log, floor, **env),
                            stdin=subprocess.DEVNULL, preexec_fn=_ppc_sigint_default)


def _mcd_has(calls, name, state, task=None, tag="end"):
    """假 gradlew 的記錄裡有沒有「只帶這一支測試、樹上是這個狀態」的呼叫(預設看跑完的那一筆)。"""
    return any(c.names == [name] and c.state == state and c.tag == tag and (task is None or c.task == task) for c in calls)


def _mcd_after(lines, head):
    """輸出裡第一個含 head 的行之後的那幾行(找不到回空清單)。"""
    i = next((k for k, ln in enumerate(lines) if head in ln), None)
    return [] if i is None else lines[i + 1:]


def _mcd_cross_left(root):
    """最後一筆 run 事件的 cross_left(沒有這一鍵回字串 "無",整筆都沒有回 None)。"""
    runs = _ck_gov(root, kind="run")
    return None if not runs else runs[-1].get("cross_left", "無")


def _mcd_state_units(m):
    """變異檢查補的行程內小斷言(各自對一處「模組組讀的是哪一份」的判斷):逾時提示看模組那條指令、跨組沒到齊只算真的跨組且跑過的行、
    觀測測試用組鍵查覆蓋分類、組鍵查到模組平台資料、覆蓋檔與合併結果資料夾在表的鍵底下(任務路徑跟資料夾不同名時分得出來)。"""
    import types
    top, pd0 = _mcd_unit_repo(m)
    try:
        # 逾時提示:平台指令不是 Gradle、模組那條是 → 模組組的逾時列要印 Gradle 的逾時提示,無模組組的不印
        pd, _err = _mc_load(m, top, {"platforms": {"android": {"profile": "kotlin-junit", "root": ".", "run_cmd": "sh run.sh {method}", "module_cmds": dict(_MCD_TABLE)}}})
        kr, recs, _evs, restore = _mcd_kr(m, top, pd, {_MCD_SRC_A: ("checkoutOnly",), _MCD_SRC_B: ("appOnly",)})
        try:
            la, lb = _mcd_add(kr, _MCD_SRC_A, 1, "a"), _mcd_add(kr, _MCD_SRC_B, 1, "b")
            ra = next(r for r in kr.recipes if r["group"] == la)
            rb = next(r for r in kr.recipes if r["group"] == lb)
            kr.rid_map = {(m._kill_recipe_id(_MCD_PLAN, r), r["platform"]): (r["group"], (r["platform"], r["test"])) for r in kr.recipes}   # 同 run() 開頭建的那一份
            _mcd_call("on_row(模組組的逾時列)", lambda: kr.on_row(_mcd_row(m, ra, "timed_out_weak")))
            n1 = kr.out.getvalue().count(m._CHOICE_GRADLE_TIMEOUT_HINT)
            _mcd_call("on_row(無模組組的逾時列)", lambda: kr.on_row(_mcd_row(m, rb, "timed_out_weak")))
            n2 = kr.out.getvalue().count(m._CHOICE_GRADLE_TIMEOUT_HINT)
            check("S2 [補] 平台指令不是 Gradle、模組那條是:模組組的逾時列印 Gradle 逾時提示一次(看的是那一組實際用的指令),無模組組的逾時列不印",
                  len(recs) == 2 and (n1, n2) == (1, 1), f"{n1} {n2} {recs}"[:400])
        finally:
            restore()
        # 跨組沒到齊:只算「分在兩個以上的組、還沒判、而且已有真的跑過的列」的行
        tk1, tk2 = ("android", "checkoutOnly"), ("android", "cartOnly")

        def ln(n, plats, rows, done=False):
            return {"x": {"file": f"f{n}.kt", "line": n}, "done": done, "plats": set(plats), "rows": rows}
        ran, pre = {"verdict": "survived"}, {"verdict": "error", "pre": True}
        fake = types.SimpleNamespace(plan_of={"a": ln(1, (_MCD_CO, _MCD_CART), {tk1: ran}), "b": ln(2, (_MCD_CO,), {tk1: ran}),
                                              "c": ln(3, (_MCD_CO, _MCD_CART), {tk1: pre}), "d": ln(4, (_MCD_CO, _MCD_CART), {tk1: ran}, done=True),
                                              "e": ln(5, (_MCD_CO, _MCD_CART), {}), "f": ln(6, (_MCD_CO, _MCD_CART), {tk1: pre, tk2: ran})})
        got = _mcd_call("_choice_kill_cross_left", lambda: m._choice_kill_cross_left(fake), default=None)
        check("S2 [補] 跨組沒到齊的行:跨兩組且有跑過的列才算(只在一組的、只有預先錯誤列的、已判的、還沒有列的都不算)",
              got == [{"file": "f1.kt", "line": 1}, {"file": "f6.kt", "line": 6}], str(got))
        # 觀測測試:覆蓋分類以組鍵為鍵,要用組鍵查(抽查時只留經過的那支)
        p = {"order": [("android", "checkoutOnly"), ("android", "checkoutTwo")], "rows": {},
             "cov": {_MCD_CO: {"cls": "clause", "why": "", "keep": {"checkoutOnly", "checkoutTwo"}, "pass": {"checkoutOnly"}}}}
        got = _mcd_call("_choice_infect_tests", lambda: m._choice_infect_tests(p, lambda tk: _MCD_CO), default=None)
        check("S2 [補] 觀測測試用組鍵查那一組的覆蓋分類:照跑全部時只留經過這一行的 checkoutOnly", got == [("android", "checkoutOnly")], str(got))
        # 組鍵 → 那一組實際用的平台資料
        g = {"pdata": pd0, "kpdata": pd0}
        e_mod = _mcd_call("_choice_gkey_entry(模組組)", lambda: m._choice_gkey_entry(g, _MCD_CO), default=None) or {}
        e_no = _mcd_call("_choice_gkey_entry(無模組組)", lambda: m._choice_gkey_entry(g, _MCD_NO), default=None) or {}
        want = (m._platform_module_entry(pd0, "android", "feature/checkout/impl") or {}).get("run_cmd")
        check("S2 [補] 組鍵查平台資料:模組組回模組那一份(指令是表裡那條)、無模組組回平台那一份(★對照★ 兩條指令不同)",
              bool(want) and e_mod.get("run_cmd") == want and ":feature:checkout:impl:" in want and e_no.get("run_cmd") == pd0["platforms"]["android"]["run_cmd"]
              and e_no.get("run_cmd") != want, f"{e_mod.get('run_cmd')} {e_no.get('run_cmd')}")
        # 任務路徑跟資料夾不同名(表的鍵 feature/cart、任務 :cart:…):覆蓋檔與合併結果資料夾跟著表的鍵走
        cmd = "gradlew :cart:testDebugUnitTest --tests '*{method}'"
        shape = m._choice_merge_shape(cmd)
        c = _ckm_ready_ctx(top, run_cmd=cmd, module="feature/cart", gkey=_MCD_CART)
        ep = _mcd_call("_choice_cov_exec_path", lambda: m._choice_cov_exec_path(c, shape), default=None)
        want_ep = _os_mod.path.join(_os_mod.path.realpath(str(top)), "feature", "cart", "build", "outputs", "unit_test_code_coverage")
        check("S2 [補] 現場的 module 是 feature/cart、任務是 :cart:testDebugUnitTest → 覆蓋資料檔在 feature/cart 底下(不是照任務路徑的 cart 底下)",
              bool(shape) and bool(ep) and str(ep[0]).startswith(want_ep + _os_mod.sep), str(ep))
        pre_, why = _mcd_call("_kill_merge_pre", lambda: m._kill_merge_pre(c, shape, ["cartOnly", "cartTwo"]), default=(None, "例外"))
        want_rd = _os_mod.path.join(_os_mod.path.realpath(str(top)), "feature", "cart", "build", "test-results")
        check("S2 [補] 同一個現場:合併前置算出的結果資料夾在 feature/cart 底下", pre_ is not None and str(pre_["rdir"]).startswith(want_rd + _os_mod.sep), f"{pre_} {why}")
    finally:
        _mc_cleanup(top)


def _mcd_state_e2e(m, cfg=None, p2=""):
    """537、538、543–549 行:端到端(真的跑 lumos choice-kill,十個情境各一個臨時專案、同時跑)。
    cfg、p2 只給「腳本時序先驗」用:預設(None、空字串)就是例設定;還沒實作時,例設定底下每支測試都被拿去跑平台指令、基準就紅,情境走不到截斷那一步,
    所以寫這段時另用「兩個平台同一個根、各用一條指令」的類比設定(cart 的測試掛在第二個平台,p2 是它的前綴)在沒實作的程式上先驗過時序與前置。"""
    import json as _j
    import signal as _sig
    tmp = _mc_tmp("mcd-e2e")
    made, procs = [], {}
    co2 = ("checkoutOnly", p2 + "cartOnly")

    def repo(lines, **kw):
        root, fake, info = _mcx_repo(lines, cfg=cfg, **kw)
        made.extend([info, fake])
        _mcd_slow_wrap(fake)
        return root, fake, info

    def one_c(**kw):
        return [_mcx_line(_MCX_C, tests=co2, **kw)]
    try:
        # 543 時限到(單一程序、沒帶 --only)、544 被中斷、545 單獨跑那一行:同一種專案(一行被 checkoutOnly 與 cartOnly 守)各一份
        ra, rb, rc_ = repo(one_c()), repo(one_c()), repo(one_c())
        # 546 兩行、兩個子程序平行
        rd = repo(one_c() + one_c())
        _ckp_set_cfg(rd[0], parallel=2)
        # 547 一行被 zeroIsRejected(被拒:沒有組、只有一列預先寫的錯誤)、checkoutOnly、cartOnly 守——兩個真的組,時限短到兩組都還沒交回任何列。
        # 少了 checkoutOnly 這一行只有一組,「組鍵不只一個」那個條件就先擋掉,走不到「只有預先錯誤列的行不算」(代碼審 r1 測試丙席 cb2)
        re_ = repo([_mcx_line(_MCX_C, tests=("zeroIsRejected", "checkoutOnly", p2 + "cartOnly"))])
        # 548 兩行跨組沒到齊,其中一支檔名含空白
        sp_file = "app/src/main/java/x/Pay Service.kt"
        rf = repo([_mcx_line(_MCX_APP, tests=co2, file=sp_file), _mcx_line(_MCX_M, tests=co2)])
        # 537 六行、四支測試:前五個壞法對 checkout 的合併呼叫逾時(逐支由 checkoutOnly 殺掉),第六個存活
        t4 = ("checkoutOnly", "checkoutTwo", p2 + "cartOnly", p2 + "cartTwo")
        rg = repo([_mcx_line(_MCX_C, tests=t4, kill=("checkoutOnly",) if i <= 5 else ()) for i in range(1, 7)],
                  beh={"__merge_by__": {"checkoutOnly,checkoutTwo": {str(i): "hang" for i in range(1, 6)}}})
        # 538 一行只被 cartOnly 一支守
        rh = repo([_mcx_line(_MCX_CART, tests=(p2 + "cartOnly",))])
        # 549 兩行:第一行的壞法讓先跑那一組的 checkoutOnly 逾時;一份跑完、一份在逾時那一次之後時限就到
        ri = repo([_mcx_line(_MCX_C, tests=co2, hang=("checkoutOnly",)), _mcx_line(_MCX_C, tests=co2)])
        rj = repo([_mcx_line(_MCX_C, tests=co2, hang=("checkoutOnly",)), _mcx_line(_MCX_C, tests=co2)])
        mark, res_log = tmp / "b.mark", tmp / "d.results"
        # 時限到的那幾份:--max-seconds 30、checkoutOnly 跑壞法的那一次先睡 32 秒(比時限長,所以那一次一開始跑,回來時時限一定已到;
        # 壞法的逾時下限設 90 秒,不會被當成逾時)。平行那一份主程序給 60 秒:扣掉它預留收尾的 30 秒,子程序剩不到 30 秒。
        slow = {"floor": "90", "MCD_SLOW": "checkoutOnly:*:32"}
        procs["a"] = _mcd_popen(*ra, ("--max-seconds", "30"), **slow)
        procs["b"] = _mcd_popen(*rb, floor="90", MCD_SLOW="checkoutOnly:*:3", MCD_MARK=str(mark))
        procs["c"] = _mcd_popen(*rc_, ("--only", rc_[2].lines[0]["loc"], "--max-seconds", "30"), **slow)
        procs["d"] = _mcd_popen(*rd, floor="90", MCD_SLOW="checkoutOnly:*:32", PYTHON_CPU_COUNT="10",
                                cmd=[sys.executable, "-c", _MCD_PARENT, GRAPHCTL, str(Path(rd[0]) / _KSP_V), str(res_log), "60"])
        procs["e"] = _mcd_popen(*re_, ("--max-seconds", "0.01"))
        procs["f"] = _mcd_popen(*rf, ("--max-seconds", "30"), floor="90", MCD_SLOW="checkoutOnly:2:32")
        procs["g"] = _mcd_popen(*rg, floor="2")
        procs["h"] = _mcd_popen(*rh)
        procs["i"] = _mcd_popen(*ri, floor="2")
        procs["j"] = _mcd_popen(*rj, ("--max-seconds", "30"), floor="32")
        t0 = _ckm_time.time()
        while not mark.exists() and procs["b"].poll() is None and _ckm_time.time() - t0 < 150:
            _ckm_time.sleep(0.05)
        sig_sent = mark.exists() and procs["b"].poll() is None
        procs["b"].send_signal(_sig.SIGINT)
        got = {}
        for k, p in procs.items():
            try:
                o, e = p.communicate(timeout=240)
            except subprocess.TimeoutExpired:
                p.kill()
                o, e = p.communicate()
            got[k] = (p.returncode, o.splitlines(), e.splitlines())

        def ctx(key, r):
            rc, out, err = got[key]
            return rc, out, err, _mcx_calls(r[2].log, tag=None), "\n".join(out[-12:] + ["--"] + err[-12:])[-900:]

        def crossed(calls, states):
            """情境真的成立:先跑的 checkout 那一組對這幾個壞法都跑完單支(列交回了),cart 那一組一次都沒被叫。"""
            return all(_mcd_has(calls, "checkoutOnly", s, _MCD_CO_TASK) for s in states) and not any("cartOnly" in c.names for c in calls)

        # ── 543:時限到 → 標準輸出點名
        rc, out, err, calls, tail = ctx("a", ra)
        loc = ra[2].lines[0]["loc"]
        check("S2 [543 前置] checkout 那一組交回這個壞法的列(單支跑完)、cart 那一組還沒開跑就時限到(印「還有 1 個沒跑」)",
              crossed(calls, ["1"]) and any("還有 1 個沒跑" in ln for ln in out), f"{[(c.names, c.state, c.tag, c.task) for c in calls]}\n{tail}")
        check("S2 [543] 被時限截斷、跨組沒到齊的那一行沒有判定事件", _ck_gov(ra[0], kind="choice-kill") == [], str(_ck_gov(ra[0], kind="choice-kill"))[:300])
        after = _mcd_after(out, "還有 1 個沒跑")
        check("S2 [543] 標準輸出在「還有 1 個沒跑」那一句之後接一行以「⚠ 有 1 行的守衛測試分在多個組」開頭",
              bool(after) and after[0].startswith("⚠ 有 1 行" + _MCD_CROSS_HEAD), tail)
        check("S2 [543] 再下一行是可照抄的「  lumos choice-kill --only <那支檔>:<那一行>」", len(after) > 1 and after[1] == f"{_MCD_ONLY_HEAD} {loc}", tail)
        check("S2 [543] 時限到時標準錯誤沒有這兩行", not any(_MCD_CROSS_HEAD in ln or ln.startswith(_MCD_ONLY_HEAD) for ln in err), "\n".join(err[-8:]))
        xl = _mcd_cross_left(ra[0])
        check("S2 [543] run 事件 cross_left 是 1", xl == 1 and type(xl) is int, repr(xl))

        # ── 544:被中斷 → 標準錯誤點名
        rc, out, err, calls, tail = ctx("b", rb)
        loc = rb[2].lines[0]["loc"]
        check("S2 [544 前置] checkout 那一組跑這個壞法時送出中斷訊號、那一支跑完才停、cart 沒開跑,rc 2、印「中斷:…還有 1 個沒跑(rc 2)」",
              sig_sent and rc == 2 and crossed(calls, ["1"]) and any("中斷:" in ln and "還有 1 個沒跑(rc 2)" in ln for ln in err),
              f"sig={sig_sent} rc={rc} {[(c.names, c.state, c.tag) for c in calls]}\n{tail}")
        after = _mcd_after(err, "還有 1 個沒跑(rc 2)")
        check("S2 [544] 標準錯誤在「中斷:…還有 1 個沒跑(rc 2)」那一句之後有同樣的兩行",
              len(after) > 1 and after[0].startswith("⚠ 有 1 行" + _MCD_CROSS_HEAD) and after[1] == f"{_MCD_ONLY_HEAD} {loc}", tail)
        check("S2 [544] 被中斷時標準輸出沒有這兩行", not any(_MCD_CROSS_HEAD in ln or ln.startswith(_MCD_ONLY_HEAD) for ln in out), "\n".join(out[-8:]))
        xl = _mcd_cross_left(rb[0])
        check("S2 [544] run 事件 cross_left 是 1", xl == 1 and type(xl) is int, repr(xl))
        check("S2 [544] 被中斷截斷、跨組沒到齊的那一行沒有判定事件", _ck_gov(rb[0], kind="choice-kill") == [], str(_ck_gov(rb[0], kind="choice-kill"))[:300])

        # ── 545:已經是單獨跑那一行 → 改印調大時限
        rc, out, err, calls, tail = ctx("c", rc_)
        loc = rc_[2].lines[0]["loc"]
        check("S2 [545 前置] 帶 --only 單獨跑那一行,仍在兩組之間時限到", crossed(calls, ["1"]) and any("還有 1 個沒跑" in ln for ln in out),
              f"{[(c.names, c.state, c.tag) for c in calls]}\n{tail}")
        check("S2 [545] 輸出裡沒有任何以「  lumos choice-kill --only」開頭的行(不叫人再跑同一條)", not any(ln.startswith(_MCD_ONLY_HEAD) for ln in out + err), tail)
        check("S2 [545] 標準輸出有一行以「⚠ <那支檔>:<那一行> 的守衛測試分在多個組,單獨跑這一行仍跑不完;調大 --max-seconds」開頭",
              any(ln.startswith(f"⚠ {loc} 的守衛測試分在多個組,單獨跑這一行仍跑不完;調大 --max-seconds") for ln in out), tail)
        xl = _mcd_cross_left(rc_[0])
        check("S2 [545] run 事件 cross_left 是 1", xl == 1 and type(xl) is int, repr(xl))

        # ── 546:平行 → 各子程序自己印、結果檔的鍵不變
        rc, out, err, calls, tail = ctx("d", rd)
        locs = {x["loc"] for x in rd[2].lines}
        runs = _ck_gov(rd[0], kind="run")
        i_left = next((k for k, ln in enumerate(out) if "還有 2 個沒跑" in ln and not ln.startswith("[")), None)
        check("S2 [546 前置] 開了兩個子程序(兩筆 run:1/2、2/2),各自的壞法都在 checkout 那一組跑完、cart 沒開跑,父程序印「還有 2 個沒跑」",
              sorted(str(x.get("shard")) for x in runs) == ["1/2", "2/2"] and crossed(calls, ["1", "2"]) and i_left is not None,
              f"{[(x.get('shard')) for x in runs]} {[(c.names, c.state, c.tag) for c in calls]}\n{tail}")
        hint = {k: [(i, ln[len(f"[{k}/2] {_MCD_ONLY_HEAD} "):]) for i, ln in enumerate(out) if ln.startswith(f"[{k}/2] {_MCD_ONLY_HEAD} ")] for k in (1, 2)}
        check("S2 [546] 父程序的標準輸出有兩條帶前綴的 --only 提示([1/2]、[2/2] 各一條),各指一行、合起來是那兩行",
              len(hint[1]) == 1 and len(hint[2]) == 1 and {hint[1][0][1], hint[2][0][1]} == locs, f"{hint}\n{tail}")
        check("S2 [546] 兩條提示都出現在父程序的「還有 2 個沒跑」那一句之前", i_left is not None and all(h and h[0][0] < i_left for h in hint.values()), f"{hint} {i_left}")
        check("S2 [546] 沒有不帶前綴的同類提示(父程序不接清單、不再印)",
              not any(ln.startswith(_MCD_ONLY_HEAD) or (ln.startswith("⚠ ") and _MCD_CROSS_HEAD in ln) for ln in out + err), tail)
        raws = [_j.loads(ln) for ln in res_log.read_text(encoding="utf-8").splitlines()] if res_log.is_file() else []
        keys = []
        for raw in raws:
            try:
                keys.append(set(_j.loads(raw)))
            except (ValueError, TypeError):
                keys.append(None)
        check("S2 [546] 兩個子程序的結果檔仍恰好是原本那七個鍵", len(keys) == 2 and all(k == _MCD_RESULT_KEYS for k in keys), f"{raws}")
        check("S2 [546] 兩筆 run 事件的 cross_left 各是 1", len(runs) == 2 and all(x.get("cross_left") == 1 for x in runs), str([x.get("cross_left", "無") for x in runs]))

        # ── 547:只有預先寫入的錯誤列的行不算
        rc, out, err, calls, tail = ctx("e", re_)
        groups = next((ln for ln in out if ln.startswith("依模組分組:")), "")
        check("S2 [547 前置] zeroIsRejected 被拒(同名落在兩個模組,預先寫了一列錯誤)、另外兩支分在 checkout 與 cart 兩個組(分組說明列出這兩組各 1 支);"
              "兩組都還沒交回任何列就時限到:假腳本一次都沒被叫、印「還有 1 個沒跑」、沒有判定事件",
              any(ln.startswith("⚠ 模組指令表:有 1 支守衛測試同名落在多個模組") for ln in err) and not [c for c in calls if c.tag == "start"]
              and "模組 feature/cart 1 支測試" in groups and "模組 feature/checkout/impl 1 支測試" in groups
              and any("還有 1 個沒跑" in ln for ln in out) and _ck_gov(re_[0], kind="choice-kill") == [],
              f"{groups} {[(c.names, c.state, c.tag) for c in calls]}\n{tail}")
        check("S2 [547] 標準輸出沒有以「⚠ 有」開頭、講分在多個組的那一行(引擎沒交回過列的行不算)",
              not any(ln.startswith("⚠ 有") and _MCD_CROSS_HEAD in ln for ln in out + err), tail)
        check("S2 [547] run 事件沒有 cross_left 這一鍵(對照:543 那一份同一鍵是 1)", _mcd_cross_left(re_[0]) == "無" and _mcd_cross_left(ra[0]) == 1,
              f"{_mcd_cross_left(re_[0])!r} {_mcd_cross_left(ra[0])!r}")

        # ── 548:兩項、檔名含空白的加單引號
        rc, out, err, calls, tail = ctx("f", rf)
        xs = [{"file": x["file"], "line": x["line"]} for x in rf[2].lines]
        check("S2 [548 前置] 兩行的壞法都在 checkout 那一組跑完、cart 沒開跑就時限到(印「還有 2 個沒跑」);第一行那支檔名含空白",
              crossed(calls, ["1", "2"]) and any("還有 2 個沒跑" in ln for ln in out) and xs[0]["file"] == sp_file and " " not in xs[1]["file"],
              f"{[(c.names, c.state, c.tag) for c in calls]}\n{tail}")
        after = _mcd_after(out, "⚠ 有 2 行" + _MCD_CROSS_HEAD)
        check("S2 [548] 檔名含空白的那一項印成有單引號的「  lumos choice-kill --only '<檔>:<行>'」",
              bool(after) and after[0] == f"{_MCD_ONLY_HEAD} '{sp_file}:{xs[0]['line']}'", tail)
        check("S2 [548] 另一項印成沒有引號的「  lumos choice-kill --only <檔>:<行>」", len(after) > 1 and after[1] == f"{_MCD_ONLY_HEAD} {xs[1]['file']}:{xs[1]['line']}", tail)
        want = ["  " + m._kill_esc(m._choice_rerun_only([x])) for x in xs]
        check("S2 [548] 兩行各等於兩格縮排加 _kill_esc(_choice_rerun_only([那一項]))(依檔與行排序)", after[:2] == want, f"{after[:2]}\n{want}")
        check("S2 [548] run 事件 cross_left 是 2(清單的長度)", _mcd_cross_left(rf[0]) == 2, repr(_mcd_cross_left(rf[0])))

        # ── 537:一組的斷路器跳開,另一組的快篩照常
        rc, out, err, calls, tail = ctx("g", rg)
        starts = [c for c in calls if c.tag == "start"]
        co_m = [c.state for c in starts if c.names == ["checkoutOnly", "checkoutTwo"] and c.task == _MCD_CO_TASK]
        cart_m = [c.state for c in starts if c.names == ["cartOnly", "cartTwo"] and c.task == _MCD_CART_TASK]
        run_ev = (_ck_gov(rg[0], kind="run") or [{}])[-1]
        mgs = run_ev.get("module_groups")
        by_mod = {g.get("module"): g for g in mgs} if isinstance(mgs, list) and all(isinstance(g, dict) for g in mgs) else {}
        check("S2 [537 前置] 套上壞法之後對 checkout 的合併呼叫連續 5 次逾時、斷路器跳開(印一行、merge_tripped 真),六個壞法都判完",
              any("合併連續 5 次沒跑乾淨" in ln for ln in err) and run_ev.get("merge_tripped") is True and len(_ck_gov(rg[0], kind="choice-kill")) == 6,
              f"{run_ev}\n{tail}")
        check("S2 [537] (android, feature/checkout/impl) 的合併基準有跑而且通過:基準那次合併呼叫之後,前五個壞法各有一次合併呼叫(快篩有啟動,不是因基準失敗而關)",
              co_m[:1] == ["base"] and [s for s in co_m if s != "base"][:5] == ["1", "2", "3", "4", "5"] and "merge_off" not in by_mod.get("feature/checkout/impl", {"merge_off": 1}),
              f"{co_m} {mgs}")
        check("S2 [537] (android, feature/cart) 的快篩開關仍是開:checkout 跳開之後,cart 對還沒結案的那個壞法照常跑合併呼叫、那一項沒有 merge_off",
              cart_m[:1] == ["base"] and [s for s in cart_m if s != "base"] == ["6"] and "merge_off" not in by_mod.get("feature/cart", {"merge_off": 1}),
              f"{cart_m} {mgs}")
        check("S2 [537] run 事件的 module_groups 是兩項(依模組資料夾排:feature/cart、feature/checkout/impl),每項帶 platform android",
              isinstance(mgs, list) and [(g.get("platform"), g.get("module")) for g in by_mod.values()] == [("android", "feature/cart"), ("android", "feature/checkout/impl")],
              str(mgs))
        check("S2 [537] module_groups 裡只有 feature/checkout/impl 那一項帶 merge_trips(1 次)",
              by_mod.get("feature/checkout/impl", {}).get("merge_trips") == 1 and "merge_trips" not in by_mod.get("feature/cart", {"merge_trips": 1}), str(mgs))
        check("S2 [537] run 事件的 merge_trips 是空物件(既有欄位只放無模組組)", run_ev.get("merge_trips") == {}, repr(run_ev.get("merge_trips", "無")))

        # ── 538:一組只有一支守衛測試 → 那一組的快篩不啟動
        rc, out, err, calls, tail = ctx("h", rh)
        evs = _ck_gov(rh[0], kind="choice-kill")
        run_ev = (_ck_gov(rh[0], kind="run") or [{}])[-1]
        check("S2 [538 前置] cartOnly 用 cart 那條指令量了基準、跑了壞法,這一行有判定",
              _mcd_has(calls, "cartOnly", "base", _MCD_CART_TASK) and _mcd_has(calls, "cartOnly", "1", _MCD_CART_TASK) and len(evs) == 1,
              f"{[(c.names, c.state, c.tag, c.task) for c in calls]}\n{tail}")
        check("S2 [538] 快篩沒有啟動:假腳本沒有收到一次帶兩個測試名的呼叫", bool(calls) and not any(len(c.names) >= 2 for c in calls), str([c.names for c in calls]))
        mk = (evs[0] if evs else {}).get("module_merge_kind")
        check("S2 [538] 判定事件 module_merge_kind 只有 (android, feature/cart) 那一項、kind 是 none",
              isinstance(mk, list) and [(g.get("platform"), g.get("module"), g.get("kind")) for g in mk if isinstance(g, dict)] == [("android", "feature/cart", "none")],
              repr(mk))
        mgs = run_ev.get("module_groups")
        check("S2 [538] run 事件 module_groups 那一項的 merge_off 是「合併道不足 2 支」",
              isinstance(mgs, list) and [(g.get("platform"), g.get("module"), g.get("merge_off")) for g in mgs if isinstance(g, dict)]
              == [("android", "feature/cart", "合併道不足 2 支")], repr(mgs))

        # ── 549:先跑的組弱逾時 → 立刻記跑不出結果、另一組不跑這個壞法
        rc, out, err, calls, tail = ctx("i", ri)
        ev1 = _mcx_ev(ri[0], 1, ri[2])
        check("S2 [549 前置] checkout 那一組跑第一行的壞法時逾時(假腳本有開始、沒有結束)",
              _mcd_has(calls, "checkoutOnly", "1", _MCD_CO_TASK, tag="start") and not _mcd_has(calls, "checkoutOnly", "1"),
              f"{[(c.names, c.state, c.tag) for c in calls]}\n{tail}")
        check("S2 [549] 這一行有一筆跑不出結果的判定事件", [e.get("verdict") for e in ev1] == ["no_result"], str(ev1)[:300])
        check("S2 [549] 假腳本沒有為這個壞法收到 cart 那一組的呼叫", not any("cartOnly" in c.names and c.state == "1" for c in calls),
              str([(c.names, c.state, c.tag) for c in calls]))
        check("S2 [549 ★對照★] 同一次執行沒逾時的第二行,cart 那一組照跑(用 cart 那條指令)", _mcd_has(calls, "cartOnly", "2", _MCD_CART_TASK),
              str([(c.names, c.state, c.tag, c.task) for c in calls]))
        rc, out, err, calls, tail = ctx("j", rj)
        ev1 = _mcx_ev(rj[0], 1, rj[2])
        check("S2 [549] 立刻:逾時那一次之後時限就到、cart 那一組一次都沒跑(前置),第一行仍已記下跑不出結果",
              _mcd_has(calls, "checkoutOnly", "1", _MCD_CO_TASK, tag="start") and not any("cartOnly" in c.names for c in calls)
              and [e.get("verdict") for e in ev1] == ["no_result"], f"{[(c.names, c.state, c.tag) for c in calls]} {ev1}\n{tail}"[:900])
    finally:
        for p in procs.values():
            if p.poll() is None:
                p.kill()
                p.communicate()
        _mcx_cleanup(*made)
        _mc_cleanup(tmp)


def t_choice_kill_module_state():
    """[選擇點與人裁依模組換指令 S2] 一行的守衛測試分到同一個平台的多個模組組時,各項狀態各歸各組。
    涵蓋(預期值表 S2 十五列):兩組都交回覆蓋資料才判定;一組換候選只清那一組的列;一組的合併快篩斷路器跳開不關另一組;一組只有一支守衛測試時快篩不啟動;
    抽查用組鍵第一格組測試鍵;續跑快取檔名兩組不同、無模組組跟改之前相同;結果資料夾與覆蓋資料檔用表的鍵;組鍵排序不丟例外;
    截斷時跨組沒到齊的行不寫判定、收尾點名並印 --only 指令(時限到印標準輸出、被中斷印標準錯誤、單獨跑一行改印調大時限、平行由子程序印、run 事件帶 cross_left、
    只有預先錯誤列的行不算);先跑的組弱逾時立刻記跑不出結果。
    判準來源:計劃〈預期值表〉S2 各列(輸入與預期照抄),〈狀態逐項去向〉〈選擇點端〉〈治理帳〉。
    應抓到的錯:到齊判定仍比平台名 → 535 紅;換候選清整個平台的列或不清 → 536 紅;斷路器、快篩開關仍以平台名為鍵 → 537 紅;抽查直接拿組鍵組測試鍵 → 539 紅;
    快取檔名不多算模組那一格或無模組組檔名變了 → 540 紅;結果位置仍用 Gradle 路徑 → 541 紅;排序不帶鍵 → 542 丟例外而紅;
    截斷提示沒印、印錯流、算進只有預先錯誤列的行、結果檔多鍵 → 543–548 各自紅;弱逾時後還跑另一組 → 549 紅。"""
    m = _load_lumos_inproc()
    _mcd_state_ready(m)
    _mcd_state_swap(m)
    _mcd_state_audit(m)
    _mcd_state_paths(m)
    _mcd_state_units(m)
    _mcd_state_e2e(m)
    print("  ✓ t_choice_kill_module_state")


# ───────────── 選擇點依模組換指令:治理帳、舊帳、不用改的三處(Projects/選擇點與人裁依模組換指令_計劃 S4、S7)─────────────
# 判準來源:計劃〈預期值表〉S4 二十列、S7 四列(「例設定」定義在那張表開頭);端到端固定件是 _mcx_*(例設定的臨時 repo、假 gradlew、讀記錄)。
_MCE_MOD_KEYS = ("killing_module", "modules", "module_merge_kind", "module_groups", "cross_left")
_MCE_MONEY, _MCE_CHECKOUT = "core/money", "feature/checkout/impl"
_MCE_MONEY_CMD = "gradlew :core:money:test --tests '*{method}'"                              # 例設定表裡的三條指令(計劃 525 行照抄)
_MCE_CHECKOUT_CMD = "gradlew :feature:checkout:impl:testDebugUnitTest --tests '*{method}'"
_MCE_CART_CMD = "gradlew :feature:cart:testDebugUnitTest --tests '*{method}'"


def _mce_call(fn):
    """叫計劃點名、還沒實作的函式或參數 → (值, None);丟例外 → (None, 例外文字)。呼叫端把例外文字放進那一條 check 的細節、判成失敗,
    整支測試照樣跑到底(還沒實作時是 TypeError/AttributeError;實作後真的錯也會變成那一條紅,不會被吃掉)。"""
    try:
        return fn(), None
    except Exception as e:   # noqa: BLE001
        return None, f"呼叫丟例外 {e.__class__.__name__}: {e}"


def _mce_h(m, cmd):
    """H(資料夾):那條指令字串的短雜湊(計劃 525 行:_choice_sha 取前 8 碼)。"""
    return m._choice_sha(cmd, 8)


_MCE_NO_TESTS_OF = object()   # _mce_pick 的 guards:只傳 mods_of、不傳 tests_of


def _mce_pick(m, ev, mods, bound=("android:moneyOnly", "android:appOnly"), given=True, guards=None, **kw):
    """直接叫 _choice_kill_pick(一行、帳上最新一筆是 ev、這一行現在的模組清單是 mods)→ "rerun" 要跑 | "carried" 帶過去 | "done" 已處置 | "?"。
    given=False 不傳 mods_of 也不傳 tests_of(對照:舊呼叫法)。guards:這一行現在的守衛測試鍵(「平台:測試名」;tests_of 回的那一份),
    預設跟 bound 相同(全部計劃綁的測試都還守著這一行);給 _MCE_NO_TESTS_OF 是只傳 mods_of、不傳 tests_of。"""
    x = {"file": _CHOICE_MAIN, "line": 5, "fp": "f" * 16, "status": "mutant", "mutant": {"row": "C-7", "identity": {"new_sha": "n" * 16}}}
    idx = {(x["file"], x["fp"]): [dict(ev, file=x["file"], fp=x["fp"])]}
    if given:
        kw["mods_of"] = lambda _x: [list(i) for i in mods]
        if guards is not _MCE_NO_TESTS_OF:
            kw["tests_of"] = lambda _x: set(bound if guards is None else guards)
    todo, carried, done, _nu = m._choice_kill_pick({"lines": [x]}, idx, set(), set(bound), "T", None, **kw)
    return "rerun" if todo else "carried" if carried else "done" if done else "?"


def _mce_pick_rows(m):
    """S4 舊帳十三列的純函式層(_choice_kill_pick 的新選填參數 mods_of):每列的輸入照預期值表 564–576 行;端到端那一半在 _mce_ledger_e2e。"""
    hm, hc = _mce_h(m, _MCE_MONEY_CMD), _mce_h(m, _MCE_CHECKOUT_CMD)
    now_m, now_c = [[_MCE_MONEY, hm]], [[_MCE_CHECKOUT, hc]]
    surv = {"verdict": "survived", "via": "run", "tests_sha": "T", "new_sha": "n" * 16, "killing_test": ""}
    killed = {"verdict": "killed", "via": "run", "tests_sha": "T", "new_sha": "n" * 16, "killing_test": "android:moneyOnly"}
    cov = dict(surv, via="cov", tests_sha="cov:x", cov_sha="c" * 16, head_sha="h1")
    cov_kw = {"cov_sha_of": lambda _x: "c" * 16}

    def got(label, want, ev, mods, **kw):
        r, boom = _mce_call(lambda: _mce_pick(m, ev, mods, **kw))
        check(label, boom is None and r == want, boom or f"得到 {r}、預期 {want}")
    got("S4 純函式:殺掉列沒有 killing_module、例設定 → 照認(已處置)", "done", killed, now_m)
    got("S4 純函式:存活列沒有 modules 鍵、這一行現在有模組 → 重跑", "rerun", surv, now_m)
    check("S4 純函式 ★對照★ 同一筆存活列、不傳 mods_of(舊呼叫法)→ 照既有規則帶過去", _mce_pick(m, surv, now_m, given=False) == "carried")
    got("S4 純函式:依覆蓋判的存活列沒有 modules 鍵(覆蓋指紋沒變)→ 重跑", "rerun", cov, now_c, **cov_kw)
    got("S4 純函式 ★對照★ 依覆蓋判的存活列 modules 等於現在的 → 帶過去", "carried", dict(cov, modules=now_c), now_c, **cov_kw)
    got("S4 純函式:存活列 modules 等於現在的、帶 aborted [moneyTwo] → 帶過去(不比 aborted)", "carried", dict(surv, modules=now_m, aborted=["moneyTwo"]), now_m)
    got("S4 純函式:存活列沒有 modules、這一行現在也沒有模組(兩邊都空)→ 帶過去", "carried", surv, [])
    got("S4 純函式:存活列 modules 是 core/money、現在的清單是空的(表拿掉)→ 重跑", "rerun", dict(surv, modules=now_m), [])
    got("S4 純函式:存活列 modules 的指令雜湊跟現在的不同(指令字串改過)→ 重跑", "rerun", dict(surv, modules=now_m), [[_MCE_MONEY, "0" * 8]])
    km = dict(killed, killing_module=_MCE_MONEY, modules=now_m)
    got("S4 純函式:殺掉列帶 killing_module、只改指令字串(模組還在清單裡)→ 不重跑", "done", km, [[_MCE_MONEY, "0" * 8]])
    got("S4 純函式:殺掉列帶 killing_module、模組已不在現在的清單裡 → 重跑(不當已處置)", "rerun", km, [])
    got("S4 純函式:同一筆殺掉列、模組仍在清單裡 → 照認", "done", km, now_m)
    # 代碼審 r1(選擇點端席 xd1):重跑只在「殺掉它的那支測試還是這一行現在的守衛測試」時才成立——表被拿掉、測試搬到別的模組、測試同名被拒三種都是;
    # 殺掉它的測試屬於已完成的計劃(仍被條款綁著、但不在現在的守衛測試裡)時,重跑只會用現在的測試判,原本的已處置就丟了
    got("S4 純函式:殺掉列帶 killing_module、模組不在現在的清單裡,但殺掉它的 moneyOnly 不在這一行現在的守衛測試裡(只剩 appOnly 守)→ 不重跑(照認)",
        "done", km, [], guards=("android:appOnly",))
    got("S4 純函式:同上,現在的清單換成別的模組(這一行改由 checkout 的測試守)→ 一樣不重跑", "done", km, now_c, guards=("android:checkoutOnly",))
    got("S4 純函式 ★對照★ 同一筆殺掉列、同樣的清單,moneyOnly 仍在這一行現在的守衛測試裡 → 重跑", "rerun", km, now_c,
        guards=("android:checkoutOnly", "android:moneyOnly"))
    got("S4 純函式:測試搬到別的模組(殺掉列 killing_test 是 checkoutOnly、killing_module 是 core/money;checkoutOnly 現在在 feature/checkout/impl)→ 重跑",
        "rerun", dict(km, killing_test="android:checkoutOnly"), now_c, bound=("android:checkoutOnly",))
    got("S4 純函式:只傳 mods_of、沒傳 tests_of(問不到這一行現在的守衛測試)→ 殺掉列照認、不重跑(兩個都給才檢查)", "done", km, [], guards=_MCE_NO_TESTS_OF)
    got("S4 純函式:殺掉列(appOnly)沒有 killing_module、現在的清單是空的 → 照認", "done", dict(killed, killing_test="android:appOnly"), [])
    got("S4 純函式:存活列 modules 每項是字串不是兩格 → 重跑(逐項相同才帶)", "rerun", dict(surv, modules=[_MCE_MONEY]), now_m)
    got("S4 純函式:存活列 modules 的值是字串不是清單 → 當空清單、跟現在的不同 → 重跑", "rerun", dict(surv, modules=_MCE_MONEY), now_m)
    got("S4 純函式 ★對照★ modules 的值是字串、這一行現在也沒有模組 → 當空清單、相同 → 帶過去", "carried", dict(surv, modules=_MCE_MONEY), [])


def _mce_ck_ev(kind="choice-kill", **kw):
    """治理帳一行 choice-kill 閘的事件(形狀同 _ckp_gov_ev;每個壞法那筆補上讀端要的基本欄位)。"""
    base = {"file": _CHOICE_MAIN, "row": "C-7", "attempt": 1, "via": "run"} if kind == "choice-kill" else {}
    return _ckp_gov_ev(kind=kind, **{**base, **kw})


def _mce_by_row(seg, row="C-7"):
    """gov --stats 選擇點段「依列號」那一列的文字(沒有回空字串)。"""
    tail = seg[seg.find("依列號"):] if "依列號" in seg else ""
    return next((ln.strip() for ln in tail.splitlines() if ln.strip().startswith(row + ":")), "")


def _mce_stats_exclude(m):
    """S4(預期值表 579 行):依列號統計把原因以 _MODULE_CMDS_TAG 開頭的跑不出結果排除;原因分類照舊多出「模組指令表」一類。"""
    why = m._MODULE_CMDS_TAG + "測試 zeroIsRejected 同名落在多個模組(core/money、feature/checkout/impl)"
    pair = [_mce_ck_ev(fp="甲", verdict="no_result", reason=why), _mce_ck_ev(fp="甲", verdict="survived", attempt=2)]
    seg = _ckp_stats(pair, prefix="gctl-mce-st-")
    check("S4 同檔同行指紋同列號兩筆(跑不出結果·模組指令表、存活)→ 依列號那個列號只記到存活", _mce_by_row(seg) == "C-7:壞法 1、殺掉 0、存活 1、跑不出結果 0;放行 0",
          seg[-600:])
    line = next((ln for ln in seg.splitlines() if "跑不出結果原因前 5" in ln), "")
    check("S4 跑不出結果的原因分類裡「模組指令表」計 1", "模組指令表 1" in line, line or seg[-400:])
    # 表列那兩筆不論排不排除都印成同一行(曾存活就算存活);要抓「沒加進排除」得另放一行只有模組指令表的跑不出結果(計劃〈治理帳〉讀端:加進同一個排除)
    more = pair + [_mce_ck_ev(fp="乙", verdict="no_result", reason=why), _mce_ck_ev(fp="丙", verdict="no_result", reason="壞法編不過:Unresolved reference")]
    seg2 = _ckp_stats(more, prefix="gctl-mce-st-")
    check("S4 另一行只有模組指令表的跑不出結果 → 不算進依列號的壞法數(★對照★ 壞法編不過那一行照算:壞法 2、跑不出結果 1)",
          _mce_by_row(seg2) == "C-7:壞法 2、殺掉 0、存活 1、跑不出結果 1;放行 0", _mce_by_row(seg2) or seg2[-400:])


def _mce_gov_inproc(m, rows, drop=()):
    """行程內跑 gov --stats(治理帳只有 rows 這幾行)→ (rc, 選擇點段, 標準錯誤, _render_gov_choice 收到的統計列)。
    drop:先從治理帳事件的型別表拿掉這幾個鍵(有才拿、用完還原;模擬舊版的讀端)。"""
    import contextlib
    import io
    import shutil
    root, vault = _stats_fixture("gctl-mce-gov-", rows)
    saved, real, seen = {k: m._GOV_FIELD_TYPES[k] for k in drop if k in m._GOV_FIELD_TYPES}, m._render_gov_choice, []
    out, err, o_cwd = io.StringIO(), io.StringIO(), _os_mod.getcwd()

    def spy(rs):
        seen.extend(rs)
        return real(rs)
    try:
        for k in saved:
            del m._GOV_FIELD_TYPES[k]
        m._render_gov_choice = spy
        _os_mod.chdir(root)
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = m.cmd_gov(m.Env(vault), since_days=9999, stats=True)
    finally:
        _os_mod.chdir(o_cwd)
        m._render_gov_choice = real
        m._GOV_FIELD_TYPES.update(saved)
        shutil.rmtree(root, ignore_errors=True)
    text = out.getvalue()
    return rc, (text[text.find("改動選擇點"):] if "改動選擇點" in text else ""), err.getvalue(), seen


def _mce_stats_new_fields(m):
    """S7(預期值表 589 行):帶新欄位的判定事件與 run 事件,治理帳統計讀得完、數字不變;型別表拿掉那五列(舊版讀端)再讀也一樣。
    另釘型別表真的有這五列(字串/清單/清單/清單/整數):每個鍵給對的型別收、給錯的型別整列不收。"""
    hm = _mce_h(m, _MCE_MONEY_CMD)
    mk = [{"platform": "android", "module": _MCE_MONEY, "kind": "pass"}]
    verdict = {"fp": "甲", "verdict": "killed", "killing_test": "android:moneyOnly", "new_sha": "a" * 16, "tests_sha": "t" * 16, "reason": "", "run_id": "r1",
               "merge_kind": {}, "judged": "single", "single_runs": 1}
    run = {"run_id": "r1", "changed": 3, "points": 1, "mutant_lines": 1, "ran": 1, "counts": {"killed": 1, "survived": 0, "no_result": 0}, "secs": 7,
           "interrupted": False, "merged": 0, "single": 1}
    plain = [_mce_ck_ev(**verdict), _mce_ck_ev(kind="run", **run)]
    rich = [_mce_ck_ev(**verdict, killing_module=_MCE_MONEY, modules=[[_MCE_MONEY, hm]], module_merge_kind=mk),
            _mce_ck_ev(kind="run", **run, module_groups=[{"platform": "android", "module": _MCE_MONEY, "merge_off": "合併道不足 2 支"}], cross_left=2)]
    rc0, seg0, err0, seen0 = _mce_gov_inproc(m, plain)
    rc1, seg1, err1, seen1 = _mce_gov_inproc(m, rich)
    rc2, seg2, err2, seen2 = _mce_gov_inproc(m, rich, drop=_MCE_MOD_KEYS)
    n_ck = [sum(1 for r in s if r.get("gate") == "choice-kill") for s in (seen0, seen1, seen2)]
    check("S7 前置:不帶新欄位的同兩筆 → 統計讀到兩筆(呼叫 1 次、第一次跑殺掉率 1/1、依列號殺掉 1)", not rc0 and n_ck[0] == 2 and "choice-kill 呼叫 1 次" in seg0
          and "第一次跑殺掉率 1/1" in seg0 and _mce_by_row(seg0) == "C-7:壞法 1、殺掉 1、存活 0、跑不出結果 0;放行 0", f"rc={rc0} n={n_ck}\n{seg0[:500]}")
    check("S7 帶 killing_module、modules、module_merge_kind 的判定事件與帶 module_groups、cross_left 2 的 run 事件 → 讀得完、結束碼 0、兩筆都沒被跳過、標準錯誤沒有多出任何字",
          not rc1 and n_ck[1] == 2 and err1 == err0 and "型別" not in err1, f"rc={rc1} n={n_ck} err={err1[-300:]}")
    check("S7 帶新欄位的統計數字跟不帶的相同(新欄位不改任何一個數)", bool(seg0) and seg1 == seg0, f"{seg0[:400]}\n----\n{seg1[:400]}")
    check("S7 型別表暫時拿掉那五列(舊版讀端)再讀同兩筆 → 一樣讀得完、結束碼 0、數字相同", not rc2 and n_ck[2] == 2 and err2 == err0 and bool(seg1) and seg2 == seg1,
          f"rc={rc2} n={n_ck} err={err2[-300:]}\n{seg2[:400]}")
    good = {"killing_module": _MCE_MONEY, "modules": [[_MCE_MONEY, hm]], "module_merge_kind": mk, "module_groups": [{"platform": "android", "module": _MCE_MONEY}],
            "cross_left": 2}
    bad = {"killing_module": ["x"], "modules": "core/money", "module_merge_kind": {"android": "pass"}, "module_groups": {"android": {}}, "cross_left": "2"}
    for k, label in zip(_MCE_MOD_KEYS, ("字串", "清單", "清單", "清單", "整數")):
        check(f"S7 型別表有 {k}({label}):對的型別收、錯的型別那一列不收", k in m._GOV_FIELD_TYPES and m._gov_event_types_ok({"gate": "choice-kill", k: good[k]})
              and not m._gov_event_types_ok({"gate": "choice-kill", k: bad[k]}), f"表裡{'有' if k in m._GOV_FIELD_TYPES else '沒有'}這一鍵")


def _mce_fit(m):
    """S4(預期值表 578 行):判定事件整筆超過 4096 位元組要縮時只丟 aborted;modules、module_merge_kind 完整、沒有 modules_truncated。
    走 _choice_record(寫每個壞法那筆的唯一入口),換掉 _gate_event 收下實際要寫的那一筆。"""
    import contextlib
    import io
    import json as _j
    hm = _mce_h(m, _MCE_MONEY_CMD)
    mods = [[_MCE_MONEY, hm], [_MCE_CHECKOUT, _mce_h(m, _MCE_CHECKOUT_CMD)]]
    mk = [{"platform": "android", "module": _MCE_CHECKOUT, "kind": "unclean", "why": "逾時"}, {"platform": "android", "module": _MCE_MONEY, "kind": "pass"}]
    root = _sit_repo({"README2.md": "x\n"}, {"README2.md": "y\n"})
    ident = {"file": _MC_MONEY_KT, "fp": "0" * 16, "row": "C-7", "new_sha": "b" * 16}
    saved, got = m._gate_event, []
    try:
        m._gate_event = lambda *_a, **k: got.append(k) or True
        ex = m._choice_event_extra(ident, "no_result", "", [], ["Projects/選擇_計劃"], "t" * 16, "基準不綠沒跑", "run", 1, "r" * 12,
                                   aborted=[f"someFairlyLongTestMethodNameForTheChoiceKillBaseline{i}" for i in range(100)])
        ex["modules"], ex["module_merge_kind"] = [list(x) for x in mods], [dict(x) for x in mk]
        with contextlib.redirect_stderr(io.StringIO()):
            m._choice_record(root, "d" * 40, ex)
        kw = got[-1] if got else {"extra": {}}
        w = kw["extra"]
        ev = m._gate_event_build(root, "choice-kill", "choice-kill", f"選擇點 {_MC_MONEY_KT} C-7 no_result", head_sha="d" * 40, nodes=kw.get("nodes"), extra=w)
        size = len((_j.dumps(ev, ensure_ascii=False) + "\n").encode("utf-8"))
        check(f"S4 前置:100 支基準不綠的 aborted 讓整筆超過 4096 → 寫進帳的那一筆 aborted 變短、有 aborted_truncated(整行 {size})",
              bool(got) and 0 < len(w.get("aborted") or []) < 100 and w.get("aborted_truncated") is True and size <= 4096, f"{size} {len(w.get('aborted') or [])}")
        check("S4 縮帳後 modules、module_merge_kind 完整(一項都沒少)", w.get("modules") == mods and w.get("module_merge_kind") == mk,
              f"{w.get('modules')} {w.get('module_merge_kind')}")
        check("S4 縮帳後沒有 modules_truncated(也沒有 module_merge_kind_truncated)", "modules_truncated" not in w and "module_merge_kind_truncated" not in w,
              str([k for k in w if k.endswith("_truncated")]))
    finally:
        m._gate_event = saved
        _ck_cleanup(root)


def _mce_counted(m, name, fn):
    """叫 fn(),同時數主程式的 m.<name> 被叫了幾次(換成會計數的替身、用完還原)→ (fn 的回傳, 次數)。"""
    real, n = getattr(m, name), [0]

    def counting(*a, **k):
        n[0] += 1
        return real(*a, **k)
    setattr(m, name, counting)
    try:
        return fn(), n[0]
    finally:
        setattr(m, name, real)


class _MceStop(BaseException):
    """_mce_ck 的探針記完就中止這次 choice-kill(不跑壞法、不寫帳);用 BaseException 免得被途中的 except Exception 接走。"""


def _mce_ck(root, fake, info, dry=True, **env):
    """行程內跑一次 lumos choice-kill --diff main..HEAD,把 _choice_kill_pick 換成探針(收尾還原)→ SimpleNamespace:
    got {行指紋: "rerun" 要跑 | "carried" 帶過去 | "done" 已處置}:_choice_kill_body → _choice_kill_ledger 實際叫 _choice_kill_pick 得到的判法;
    ctl 同一次呼叫拿掉 mods_of 再問一次真的那支(對照:不看模組清單時的判法,用來證明舊列的指紋對得上、重跑不是別的原因);
    given(body 有沒有把 mods_of 傳下來)、tsha / nsha / csha {行指紋: 這一行現在的守衛測試指紋 / 壞法內容雜湊 / 覆蓋指紋(沒開覆蓋是 None)}、
    guards(body 有沒有把 tests_of 傳下來)、tks {行指紋: tests_of 回的這一行現在的守衛測試鍵(排序過)}、
    orders(真的那支挑行的過程中 _choice_test_order 被叫了幾次:守衛測試排序只跟檔有關,同一支檔只該算一次)、
    rc / out / err、boom(整次丟例外的文字)。dry:探針記完就中止(只看挑行);False 照常跑完。"""
    import types
    cap = types.SimpleNamespace(rc=None, out="", err="", got={}, ctl={}, given=None, tsha={}, nsha={}, csha={}, boom=None, guards=None, tks={}, orders=None)
    names = ("res", "idx", "waived", "bound", "tests_sha", "only", "cov_sha_of", "cov_wrong", "mods_of", "tests_of")

    def kind(ret, x):
        if any(y["file"] == x["file"] and y["line"] == x["line"] for y in ret[0]):
            return "rerun"
        return "carried" if (x["file"], x["fp"]) in ret[1] else "done"

    def run(m):
        real = m._choice_kill_pick

        def spy(*a, **k):
            ret, cap.orders = _mce_counted(m, "_choice_test_order", lambda: real(*a, **k))
            kw = {**dict(zip(names, a)), **k}
            cap.given, cap.guards = kw.get("mods_of") is not None, kw.get("tests_of") is not None
            ctl = real(**{n: v for n, v in kw.items() if n not in ("mods_of", "tests_of")})
            for x in kw["res"]["lines"]:
                if x.get("status") != "mutant":
                    continue
                fp = x["fp"]
                cap.got[fp], cap.ctl[fp] = kind(ret, x), kind(ctl, x)
                cap.tks[fp] = sorted((kw.get("tests_of") or (lambda _x: ()))(x))   # 沒傳 tests_of 時是空清單
                cap.tsha[fp], cap.nsha[fp] = m._choice_tsha(kw["tests_sha"], x["file"]), x["mutant"]["identity"]["new_sha"]
                cap.csha[fp] = kw["cov_sha_of"](x) if kw.get("cov_sha_of") else None
            if dry:
                raise _MceStop()
            return ret
        m._choice_kill_pick = spy
        try:
            return m.cmd_choice_kill(m.Env(info.kg), diff="main..HEAD")
        except _MceStop:
            return None
        finally:
            m._choice_kill_pick = real
    try:
        cap.rc, cap.out, cap.err = _ckm_inproc(root, fake, run, log=info.log, **env)
    except Exception as e:   # noqa: BLE001
        cap.boom = f"choice-kill 丟例外 {e.__class__.__name__}: {e}"
    return cap


def _mce_say(cap, lines=None):
    """_mce_ck 結果的細節文字(哪一行判成什麼;整次沒走到挑行時帶標準錯誤的尾巴)。"""
    if cap.boom or not cap.got:
        return f"{cap.boom or '沒走到挑行'} rc={cap.rc} {cap.err[-300:]}"
    by = {ln["fp"]: ln["n"] for ln in lines or ()}
    return f"mods_of 有傳={cap.given};" + "、".join(f"行{by.get(fp, fp[:6])}:{g}(不看模組清單:{cap.ctl.get(fp)})" for fp, g in cap.got.items())


def _mce_row(ln, cap, verdict, kt="", **kw):
    """帳上一筆這一行的判定事件(形狀同 _ckp_ev;守衛測試指紋與壞法雜湊取 cap 量到的現值,所以「指紋沒變」成立)。kw 蓋掉或多帶欄位。"""
    fp = ln["fp"]
    return {**_ckp_ev(fp, verdict, kt, rel=ln["file"], tests_sha=str(cap.tsha.get(fp)), new_sha=str(cap.nsha.get(fp))), **kw}


def _mce_spawn(S, root, fake, info, **env):
    """背景開一次子程序 lumos choice-kill --diff main..HEAD(輸出寫進 info.top 底下的檔,不佔管線)→ Popen;記進 S.procs 供收尾。
    逾時下限放寬到 20 秒:這支測試沒有掛住的情境,機器忙時別讓假 gradlew 的啟動時間被判成逾時。"""
    with open(info.top / "ck.out", "w", encoding="utf-8") as out, open(info.top / "ck.err", "w", encoding="utf-8") as err:
        p = subprocess.Popen([sys.executable, GRAPHCTL, "--vault", str(info.kg), "choice-kill", "--diff", "main..HEAD"], cwd=root, stdout=out, stderr=err,
                             env=_ck_env(fake, info.log, "20", **env), stdin=subprocess.DEVNULL)
    S.procs.append(p)
    return p


def _mce_wait(p, info, secs=120):
    """等 _mce_spawn 的子程序 → SimpleNamespace(returncode(沒等到是 None)、stdout、stderr)。"""
    import types
    try:
        rc = p.wait(timeout=secs)
    except subprocess.TimeoutExpired:
        rc = None
    return types.SimpleNamespace(returncode=rc, stdout=(info.top / "ck.out").read_text(encoding="utf-8", errors="replace"),
                                 stderr=(info.top / "ck.err").read_text(encoding="utf-8", errors="replace"))


def _mce_repo(S, *a, **kw):
    """_mcx_repo,順手記進 S.repos 供收尾清掉 → SimpleNamespace(root, fake, info)。"""
    import types
    root, fake, info = _mcx_repo(*a, **kw)
    r = types.SimpleNamespace(root=root, fake=fake, info=info, proc=None)
    S.repos.append(r)
    return r


_MCE_FOUR = ("appOnly", "appTwo", "checkoutOnly", "checkoutTwo")
_MCE_PAR = ("checkoutOnly", "checkoutTwo", "cartOnly", "cartTwo")
_MCE_W = "rc 不是 0"   # 合併快篩沒跑乾淨的原因字串 W(假 gradlew 的 rc1 模式:結果檔正常但離開碼 1;既有分類的字樣)


def _mce_start(S):
    """建好要真的跑壞法的七個臨時專案、背景同時開跑(牆上時間跟其他段重疊)→ {代號: repo}。
    p1/p2/p3/r 是 561–563、577 四列;pa/pb 是 580 行(單一程序與兩個子程序);k 是 575 行(帶 killing_module 的殺掉列、表拿掉後真的重跑)。"""
    both = {"1": "rc1"}
    par = [_mcx_line(_MCX_C, tests=_MCE_PAR, kill=("checkoutOnly",)), _mcx_line(_MCX_C, kill=("checkoutTwo",)), _mcx_line(_MCX_CART, kill=("cartOnly",)),
           _mcx_line(_MCX_CART)]
    rs = {"p1": _mce_repo(S, [_mcx_line(_MCX_C, tests=_MCE_FOUR)]),
          "p2": _mce_repo(S, [_mcx_line(_MCX_C, tests=_MCE_FOUR)], beh={"__merge_by__": {"checkoutOnly,checkoutTwo": both, "checkoutTwo,checkoutOnly": both}}),
          "p3": _mce_repo(S, [_mcx_line(_MCX_C, tests=("checkoutOnly", "checkoutTwo"))]),
          "r": _mce_repo(S, [_mcx_line(_MCX_M, tests=("appOnly", "moneyOnly"), kill=("appOnly",))]),
          "pa": _mce_repo(S, par),
          "pb": _mce_repo(S, par, cfg={**_mcx_cfg(), "choice_kill": {"parallel": 2}}),
          "k": _mce_repo(S, [_mcx_line(_MCX_M, tests=("appOnly", "moneyOnly"), kill=("moneyOnly",))])}
    k = rs["k"]
    _ckp_commit(k.root, evs=[{**_ckp_ev(k.info.lines[0]["fp"], "killed", "android:moneyOnly", rel=k.info.lines[0]["file"]), "killing_module": _MCE_MONEY}])
    _mcx_set_cfg(k.root, _mcx_cfg(_MC_NONE))
    for name, r in rs.items():
        r.proc = _mce_spawn(S, r.root, r.fake, r.info, **({"PYTHON_CPU_COUNT": "10"} if name == "pb" else {}))
    return rs


def _mce_last(r, n=1):
    """那個專案第 n 個壞法那一行最新一筆判定事件(沒有回空字典)。"""
    evs = _mcx_ev(r.root, n, r.info)
    return evs[-1] if evs else {}


def _mce_fields(m, rs):
    """S4(預期值表 561–563、577 行)與計劃〈治理帳〉判定事件、run 事件的新欄位:四個專案各真的跑一次 choice-kill 後看帳。"""
    hm = _mce_h(m, _MCE_MONEY_CMD)
    co = {"platform": _MCX_PLAT, "module": _MCE_CHECKOUT}
    got = {k: _mce_wait(rs[k].proc, rs[k].info) for k in ("p1", "p2", "p3", "r")}

    def pair_calls(r, state):   # 假 gradlew 收到的「checkout 兩支一起跑」的呼叫(合併快篩)
        return [c for c in _mcx_calls(r.info.log) if set(c.names) == {"checkoutOnly", "checkoutTwo"} and c.state == state]
    e1, e2, e3, e7 = _mce_last(rs["p1"]), _mce_last(rs["p2"]), _mce_last(rs["p3"]), _mce_last(rs["r"])
    say = {k: f"rc={got[k].returncode} {got[k].stdout[-300:]} {got[k].stderr[-300:]}" for k in got}
    # 561
    check("S4 前置(四支守、兩組快篩都通過):這一行判存活,假 gradlew 收到 checkout 兩支在自己模組任務上一起跑壞法的呼叫",
          e1.get("verdict") == "survived" and any(c.task == ":feature:checkout:impl:testDebugUnitTest" for c in pair_calls(rs["p1"], "1")),
          f"{e1.get('verdict')} {e1.get('reason')} {say['p1']}")
    check("S4 四支守、兩組快篩都通過 → 判定事件 merge_kind 是 {android: pass}(只放無模組組)", e1.get("merge_kind") == {_MCX_PLAT: "pass"}, str(e1.get("merge_kind")))
    check("S4 同上 → module_merge_kind 是 [{platform: android, module: feature/checkout/impl, kind: pass}]", e1.get("module_merge_kind") == [dict(co, kind="pass")],
          str(e1.get("module_merge_kind")))
    check("S4 同上 → 沒有 merge_why 鍵(★對照★ 同一筆有 merge_kind 鍵)", "merge_kind" in e1 and "merge_why" not in e1, str(sorted(e1)))
    # 562
    check("S4 前置(checkout 那一組快篩沒跑乾淨):假 gradlew 在 checkout 的任務上收到兩支一起跑壞法的呼叫(行為檔讓它 rc 1),無模組組照常通過",
          any(c.task == ":feature:checkout:impl:testDebugUnitTest" for c in pair_calls(rs["p2"], "1")) and e2.get("merge_kind") == {_MCX_PLAT: "pass"},
          f"{e2.get('merge_kind')} {say['p2']}")
    check(f"S4 模組組快篩沒跑乾淨 → module_merge_kind 那一項 kind 是 unclean、why 是「{_MCE_W}」", e2.get("module_merge_kind") == [dict(co, kind="unclean", why=_MCE_W)],
          str(e2.get("module_merge_kind")))
    check("S4 同上 → 判定事件沒有 merge_why 鍵(無模組組跑乾淨了;模組組的原因不放這裡)", bool(e2) and "merge_why" not in e2, str(e2.get("merge_why")))
    run2 = (_ck_gov(rs["p2"].root, kind="run") or [{}])[-1]
    mg2 = run2.get("module_groups")
    # 「rc 不是 0」這個原因不進斷路器的累計(_choice_merge_classify 第三格是 False,無模組組也一樣),所以 run 那筆的 merge_unclean 兩邊都沒有;
    # 模組組帶 merge_ 欄位的情境在 t_choice_kill_module_state 的 537 列
    check("S4 同上 → run 事件 merge_unclean 是空物件、module_groups 只有那一組一項且只有 platform 與 module 兩格(不計數的原因不累計,有值的才帶)",
          run2.get("merge_unclean") == {} and mg2 == [co], f"{run2.get('merge_unclean')} {mg2}")
    # 563
    check("S4 前置(行 C 只被 checkoutOnly、checkoutTwo 守):這一行判存活(兩支的基準在自己模組的任務上是綠的、快篩跑了)",
          e3.get("verdict") == "survived" and bool(pair_calls(rs["p3"], "1")), f"{e3.get('verdict')} {e3.get('reason')} {say['p3']}")
    check("S4 測試全在模組組 → 判定事件 merge_kind 是空物件", e3.get("verdict") == "survived" and e3.get("merge_kind") == {}, f"{e3.get('verdict')} {e3.get('merge_kind')}")
    run3 = (_ck_gov(rs["p3"].root, kind="run") or [{}])[-1]
    six = ("merge_unclean", "merge_off", "merge_trips", "merge_reopen", "merge_init_off", "merge_isolated")
    check("S4 同上 → run 事件六個 merge_ 字典欄位都是空物件(★對照★ 同一筆 run 的 ran 是 1、module_groups 有 checkout 那一組)",
          all(run3.get(k) == {} for k in six) and run3.get("ran") == 1 and run3.get("module_groups") == [co],
          f"{ {k: run3.get(k) for k in six} } ran={run3.get('ran')} module_groups={run3.get('module_groups')}")
    head = [ln for ln in got["p3"].stdout.splitlines() if ln.startswith("依模組分組:")]
    check("S4 同上 → 標準輸出有一行以「依模組分組:」開頭、含「平台 android 模組 feature/checkout/impl 2 支測試」",
          len(head) == 1 and "平台 android 模組 feature/checkout/impl 2 支測試" in head[0], f"{head} {say['p3']}")
    # 577
    check("S4 一行被 appOnly 與 moneyOnly 守、壞法被 appOnly 殺掉 → killing_test 是 android:appOnly",
          e7.get("verdict") == "killed" and e7.get("killing_test") == "android:appOnly", f"{e7.get('verdict')} {e7.get('killing_test')} {say['r']}")
    check("S4 同上 → modules 是 [[core/money, H(core/money)]](從這一行全部守衛測試算,不看是哪一組殺的)", e7.get("modules") == [[_MCE_MONEY, hm]], str(e7.get("modules")))
    check("S4 同上 → 沒有 killing_module(殺掉它的測試在無模組組;★對照★ 同一筆有 modules 鍵)", "modules" in e7 and "killing_module" not in e7,
          str(sorted(e7)))


def _mce_parallel(rs):
    """S4(預期值表 580 行):同一批四行,單一程序與兩個子程序平行跑,每行的判定、killing_test、killing_module 相同;分組說明各只印一次。
    「兩行被 checkout 守、兩行被 cart 守」照程式是四行都被四支守(守衛測試不是逐行的):前兩行在 checkout 模組、後兩行在 cart 模組,
    各自預期被誰殺掉寫死在 want(獨立於兩種跑法互比)。"""
    a, b = rs["pa"], rs["pb"]
    ga, gb = _mce_wait(a.proc, a.info), _mce_wait(b.proc, b.info)

    def verdicts(r):
        return {ln["n"]: (e.get("verdict"), e.get("killing_test"), e.get("killing_module")) for ln in r.info.lines for e in [_mce_last(r, ln["n"])] if e}
    va, vb = verdicts(a), verdicts(b)
    want = {1: ("killed", "android:checkoutOnly", _MCE_CHECKOUT), 2: ("killed", "android:checkoutTwo", _MCE_CHECKOUT), 3: ("killed", "android:cartOnly", _MCX_CART),
            4: ("survived", "", None)}
    shards = sorted(str(x.get("shard")) for x in _ck_gov(b.root, kind="run"))
    check("S4 前置(平行):設定 choice_kill.parallel 2 的那次真的開了兩個子程序(run 事件 shard 1/2、2/2),單一程序那次一筆 run、沒有 shard",
          shards == ["1/2", "2/2"] and [x.get("shard") for x in _ck_gov(a.root, kind="run")] == [None], f"{shards} rc={gb.returncode} {gb.stdout[-400:]} {gb.stderr[-300:]}")
    check("S4 單一程序與兩個子程序:四行每行的判定、killing_test、killing_module 相同", len(va) == 4 and va == vb, f"{va}\n{vb}")
    check("S4 同上,而且就是各行該有的結果(行 1、2 被 checkout 的兩支各殺一行並帶 killing_module,行 3 被 cartOnly 殺,行 4 存活)", va == want and vb == want,
          f"{va}\n{vb}\n{ga.stdout[-300:]} {ga.stderr[-300:]}")
    na, nb = [[ln for ln in g.stdout.splitlines() if "依模組分組:" in ln] for g in (ga, gb)]
    check("S4 「依模組分組:」那一行兩種跑法各只出現一次(平行時由父程序印),兩個模組組各 2 支測試",
          len(na) == 1 and len(nb) == 1 and all("模組 feature/cart 2 支測試" in x[0] and "模組 feature/checkout/impl 2 支測試" in x[0] for x in (na, nb)), f"{na}\n{nb}")


def _mce_old_rows(m, S):
    """S4 舊帳(預期值表 564–576 行)端到端的前半:建專案、放舊列、背景開跑例設定那一次;改設定的兩次與另外三個專案只看挑行(_mce_ck 的探針)。
    同一個專案十一行都在 core/money、守衛測試 moneyOnly、moneyTwo、appOnly(每行現在的模組清單是 [[core/money, H]]),一行放一種舊列;
    三份內容相同的專案(行指紋、指紋都相同):x 照例設定真的跑(背景,_mce_old_real 驗)、xc 把 core/money 那條指令改掉、xb 把表拿掉。→ (x, 放進去的舊列對照)。"""
    hm = _mce_h(m, _MCE_MONEY_CMD)
    now = [[_MCE_MONEY, hm]]
    lines = [_mcx_line(_MCX_M, tests=("moneyOnly", "moneyTwo", "appOnly"), kill=("moneyOnly",))] + [_mcx_line(_MCX_M, kill=("moneyOnly",)) for _ in range(10)]
    x, xc, xb = _mce_repo(S, lines), _mce_repo(S, lines), _mce_repo(S, lines)
    cap = _mce_ck(x.root, x.fake, x.info)
    L = {ln["n"]: ln for ln in x.info.lines}
    km = {"killing_module": _MCE_MONEY, "modules": now}
    rows = [_mce_row(L[1], cap, "killed", "android:moneyOnly"), _mce_row(L[2], cap, "survived"),
            _mce_row(L[3], cap, "survived", modules=now, aborted=["moneyTwo"]), _mce_row(L[4], cap, "killed", "android:moneyOnly", **km),
            _mce_row(L[5], cap, "survived", modules=[_MCE_MONEY]), _mce_row(L[6], cap, "survived", modules=_MCE_MONEY),
            _mce_row(L[7], cap, "survived", modules=now), _mce_row(L[8], cap, "killed", "android:appOnly"),
            _mce_row(L[9], cap, "survived", modules=now), _mce_row(L[10], cap, "killed", "android:moneyOnly", **km)]
    same = all([ln["fp"] for ln in r.info.lines] == [ln["fp"] for ln in x.info.lines] for r in (xc, xb))
    check("S4 前置(舊帳):量得到十一行各自的守衛測試指紋與壞法雜湊,三份專案的行指紋相同;還沒放舊列時每一行都要跑",
          len(cap.tsha) == 11 and same and set(cap.got.values()) == {"rerun"}, _mce_say(cap, x.info.lines))
    for r in (x, xc, xb):
        _ckp_commit(r.root, evs=[dict(e) for e in rows])
    x.proc = _mce_spawn(S, x.root, x.fake, x.info)
    fp = {n: ln["fp"] for n, ln in L.items()}
    # 把 core/money 那條指令改掉(多加一個參數),模組沒變
    _mcx_set_cfg(xc.root, _mcx_cfg({**_MCX_TABLE, _MCX_M: _MCX_TABLE[_MCX_M] + " --offline"}))
    c = _mce_ck(xc.root, xc.fake, xc.info)
    say = _mce_say(c, x.info.lines)
    check("S4 前置(改指令那次):不看模組清單時行 9 的存活列會被帶過去(指紋對得上)、行 10 的殺掉列算已處置", c.ctl.get(fp[9]) == "carried" and c.ctl.get(fp[10]) == "done", say)
    check("S4 _choice_kill_body 在守衛資料有組鍵時把 mods_of 傳到 _choice_kill_pick(經 _choice_kill_ledger)", c.given is True, say)
    want_tks = ["android:appOnly", "android:moneyOnly", "android:moneyTwo"]
    check("S4 _choice_kill_body 同時把 tests_of 傳下去,回的是這一行現在的守衛測試鍵(「平台:測試名」,跟帳上 killing_test 同一個形狀)",
          c.guards is True and len(c.tks) == 11 and all(v == want_tks for v in c.tks.values()), f"tests_of 有傳={c.guards} {list(c.tks.values())[:2]}")
    # 代碼審 r1(選擇點端席 xd2):十一行同一支檔,其中八行(六筆指紋對得上的存活列、兩筆帶 killing_module 的殺掉列)要問這一行現在的模組清單
    check("S4 讀舊帳時守衛測試排序以檔快取:十一行同一支檔、八行要問模組清單 → 挑行的過程中 _choice_test_order 只算一次(不是每行重算)", c.orders == 1,
          f"_choice_test_order 被叫 {c.orders} 次")
    check("S4 端到端:存活列 modules 是 [[core/money, H]]、把表裡 core/money 那條指令字串改掉再跑 → 這一行重跑", c.got.get(fp[9]) == "rerun", say)
    check("S4 端到端:殺掉列帶 killing_module、把那條指令字串改掉再跑 → 這一行不重跑(殺掉照認,不看 modules)", c.got.get(fp[10]) == "done", say)
    # 把表拿掉
    _mcx_set_cfg(xb.root, _mcx_cfg(_MC_NONE))
    b = _mce_ck(xb.root, xb.fake, xb.info)
    say = _mce_say(b, x.info.lines)
    check("S4 前置(拿掉表那次):不看模組清單時行 7 的存活列會被帶過去、行 4 與行 8 的殺掉列算已處置",
          b.ctl.get(fp[7]) == "carried" and b.ctl.get(fp[4]) == "done" and b.ctl.get(fp[8]) == "done", say)
    check("S4 端到端:存活列 modules 是 [[core/money, H]]、把設定裡的表拿掉再跑 → 這一行重跑(清單變了)", b.got.get(fp[7]) == "rerun", say)
    check("S4 端到端:最新一筆是帶 killing_module core/money 的殺掉列、把表拿掉再跑 → 挑行時不當已處置(真的重跑、帳多一筆在下面另一條)", b.got.get(fp[4]) == "rerun", say)
    check("S4 端到端:殺掉列 killing_test 是 android:appOnly、沒有 killing_module,把表拿掉再跑 → 不重跑(★對照★ 行 1 沒有 killing_module 的 moneyOnly 殺掉列也照認)",
          b.got.get(fp[8]) == "done" and b.got.get(fp[1]) == "done", say)
    return x, rows


def _mce_done_plan(S):
    """代碼審 r1(選擇點端席 xd1)端到端:殺掉它的測試屬於已完成的計劃(仍被條款綁著,但不在這一行現在的守衛測試裡)→ 不重跑;
    對照:殺掉它的測試還在現在的守衛測試裡、只是已不在當時那個模組(搬到別的模組)→ 重跑。
    專案:進行中的計劃綁 appOnly、checkoutOnly(兩行都在 core/money 的檔;每行現在的模組清單是 [[feature/checkout/impl, H]]),另一份已完成的計劃綁 moneyTwo。
    行 1 的殺掉列是 moneyTwo 殺的、行 2 的是 checkoutOnly 殺的,兩筆的 killing_module 都是 core/money(不在現在的清單裡)。只看挑行(_mce_ck 的探針)。"""
    old_plan = _CK_PLAN.format(status="done", clauses="- [S1] 當使用者給舊輸入,系統 應 顯示舊結果 [test:moneyTwo]\n").replace("# 選擇_計劃", "# 舊選擇_計劃")
    r = _mce_repo(S, [_mcx_line(_MCX_M, tests=("appOnly", "checkoutOnly")), _mcx_line(_MCX_M)], extra={f"{_KSP_V}/Projects/舊選擇_計劃.md": old_plan})
    l1, l2 = r.info.lines
    _ckp_commit(r.root, evs=[{**_ckp_ev(l1["fp"], "killed", "android:moneyTwo", rel=l1["file"]), "killing_module": _MCE_MONEY},
                             {**_ckp_ev(l2["fp"], "killed", "android:checkoutOnly", rel=l2["file"]), "killing_module": _MCE_MONEY}])
    c = _mce_ck(r.root, r.fake, r.info)
    say = _mce_say(c, r.info.lines) + f" 守衛測試 {c.tks}"
    now = ["android:appOnly", "android:checkoutOnly"]
    check("S4 前置(已完成計劃的測試殺的):不看模組清單時兩行的殺掉列都算已處置(moneyTwo 仍被已完成的計劃綁著);這兩行現在的守衛測試只有 appOnly、checkoutOnly",
          c.ctl.get(l1["fp"]) == "done" and c.ctl.get(l2["fp"]) == "done" and c.tks.get(l1["fp"]) == now and c.tks.get(l2["fp"]) == now, say)
    check("S4 端到端:殺掉列帶 killing_module core/money(不在現在的清單裡)、殺掉它的 moneyTwo 屬於已完成的計劃(不在現在的守衛測試裡)→ 不重跑(照認)",
          c.got.get(l1["fp"]) == "done", say)
    check("S4 端到端 ★對照★ 同一個專案另一行:殺掉它的 checkoutOnly 還在現在的守衛測試裡、但已不在 core/money(搬到別的模組)→ 重跑",
          c.got.get(l2["fp"]) == "rerun", say)


def _mce_old_other(m, S):
    """S4 舊帳端到端的另外三個專案(守衛測試跟上面那一份不同,得分開):從頭沒寫表(574 行後半)、只被 appOnly 守(568 行)、開覆蓋的依覆蓋判存活(566 行)。"""
    one = [_mcx_line(_MCX_APP, tests=("appOnly",))]
    f, d = _mce_repo(S, one, cfg=_mcx_cfg(_MC_NONE)), _mce_repo(S, one)
    lf, ld = f.info.lines[0], d.info.lines[0]
    _ckp_commit(f.root, evs=[_ckp_ev(lf["fp"], "killed", "android:appOnly", rel=lf["file"])])
    cf = _mce_ck(f.root, f.fake, f.info)
    check("S4 端到端:殺掉列 killing_test 是 android:appOnly、沒有 killing_module,用從頭就沒寫表的設定跑 → 不重跑",
          cf.got.get(lf["fp"]) == "done" and cf.ctl.get(lf["fp"]) == "done", _mce_say(cf, f.info.lines))
    # 兩個專案內容相同、只差設定:守衛測試指紋不含指令,所以拿上面量到的值放舊列(對不上的話下面的前置會紅)
    _ckp_commit(d.root, evs=[_mce_row(ld, cf, "survived")])
    cd = _mce_ck(d.root, d.fake, d.info)
    say = _mce_say(cd, d.info.lines)
    check("S4 前置(只被 appOnly 守):存活列的指紋對得上(不看模組清單時會被帶過去)", lf["fp"] == ld["fp"] and cd.ctl.get(ld["fp"]) == "carried", say)
    check("S4 端到端:存活列沒有 modules、這一行只被 appOnly 守(無模組組)、例設定 → 不重跑(兩邊都是空清單)", cd.got.get(ld["fp"]) == "carried", say)
    e = _mce_repo(S, [_mcx_line(_MCX_C, tests=("checkoutOnly", "checkoutTwo"))], cfg=_mcx_cfg(coverage=True))
    le = e.info.lines[0]
    c0 = _mce_ck(e.root, e.fake, e.info)
    head = _cpc_git(e.root, "rev-parse", "HEAD")
    _ckp_commit(e.root, evs=[_mce_row(le, c0, "survived", via="cov", tests_sha="cov:" + str(c0.tsha.get(le["fp"])), cov_sha=str(c0.csha.get(le["fp"])), head_sha=head,
                                      judged="cov")])
    ce = _mce_ck(e.root, e.fake, e.info)
    say = _mce_say(ce, e.info.lines)
    check("S4 前置(依覆蓋判的存活列):這次開著覆蓋、覆蓋指紋對得上(不看模組清單時會被帶過去)", bool(c0.csha.get(le["fp"])) and ce.ctl.get(le["fp"]) == "carried",
          f"cov_sha={c0.csha.get(le['fp'])} {say}")
    check("S4 端到端:行 C 的存活列 via 是 cov、沒有 modules、沒有 aborted,指紋都沒變,例設定 → 這一行重跑(兩種存活都算)", ce.got.get(le["fp"]) == "rerun", say)


def _mce_old_real(x, rows):
    """S4 舊帳端到端的後半:例設定真的跑完那一次(564、565、567、573、575、576 六列)。重跑=假 gradlew 收到那一行的壞法呼叫、帳上多一筆那一行的判定事件;
    不重跑=兩樣都沒有(同一份記錄檔裡行 11 沒有舊帳、一定跑,當「查得到」的對照)。"""
    g = _mce_wait(x.proc, x.info)
    states = {c.state for c in _mcx_calls(x.info.log)} - {"base"}
    old = {e["fp"]: e for e in rows}
    new = {}
    for e in _ck_gov(x.root, kind="choice-kill"):
        if e.get("run_id") != "r1":
            new.setdefault(e.get("fp"), []).append(e)
    fp = {ln["n"]: ln["fp"] for ln in x.info.lines}
    say = f"收到壞法呼叫的行 {sorted(states)};帳上多了判定事件的行 {sorted(n for n, f in fp.items() if f in new)} rc={g.returncode} {g.stderr[-300:]}"

    def ran(n):
        return str(n) in states and len(new.get(fp[n]) or []) == 1

    def same_sha(n):   # 重跑寫下的那一筆,指紋與壞法跟舊列相同:重跑不是因為守衛測試變了或挑到別的壞法
        return all(e.get("tests_sha") == old[fp[n]]["tests_sha"] and e.get("new_sha") == old[fp[n]]["new_sha"] for e in new.get(fp[n]) or [{}])

    def skipped(n):
        return str(n) not in states and fp[n] not in new
    check("S4 前置(例設定真的跑的那次):沒有舊帳的行 11 跑了(假 gradlew 收到它的壞法呼叫、帳上多一筆)", g.returncode is not None and ran(11), say)
    check("S4 端到端:舊帳是 moneyOnly 的殺掉列、沒有 killing_module,例設定再跑 → 這一行不重跑(照認)", ran(11) and skipped(1), say)
    check("S4 端到端:舊帳的存活列沒有 modules 鍵、守衛測試指紋沒變,例設定再跑(被 moneyOnly 守)→ 這一行重跑", ran(2) and same_sha(2), say)
    check("S4 端到端:存活列 modules 等於現在的、aborted 是 [moneyTwo],例設定 → 這一行不重跑(照既有規則帶過去)", ran(11) and skipped(3), say)
    check("S4 端到端:殺掉列帶 killing_module core/money,例設定不變(模組仍在清單裡)→ 這一行不重跑", ran(11) and skipped(4), say)
    check("S4 端到端:存活列 modules 是 [core/money](每項是字串不是兩格)→ 這一行重跑", ran(5) and same_sha(5), say)
    check("S4 端到端:存活列 modules 的值是字串 core/money(不是清單)→ 這一行重跑", ran(6) and same_sha(6), say)


def _mce_kill_rerun(rs):
    """S4(預期值表 575 行):最新一筆是帶 killing_module core/money 的殺掉列,把表拿掉再真的跑 lumos choice-kill → 重跑、帳上多一筆這一行的判定事件。
    順帶釘〈治理帳〉原則:沒有模組組的執行寫出來的事件沒有任何新欄位。"""
    k = rs["k"]
    g = _mce_wait(k.proc, k.info)
    evs = _mcx_ev(k.root, 1, k.info)
    calls = [c for c in _mcx_calls(k.info.log) if c.state == "1"]
    check("S4 最新一筆是 moneyOnly 的殺掉列、killing_module 是 core/money,把表拿掉再跑 choice-kill → 這一行重跑(假 gradlew 收到壞法呼叫)、帳上多一筆這一行的判定事件",
          len(evs) == 2 and evs[0].get("killing_module") == _MCE_MONEY and evs[-1].get("run_id") != "r1" and bool(calls),
          f"這一行的判定事件 {len(evs)} 筆、壞法呼叫 {len(calls)} 次 rc={g.returncode} {g.stdout[-300:]} {g.stderr[-300:]}")
    run = (_ck_gov(k.root, kind="run") or [{}])[-1]
    extra = sorted(set(_MCE_MOD_KEYS) & (set(evs[-1] if len(evs) == 2 else {}) | set(run)))
    check("S4 沒寫表的執行(上面重跑的那次)寫出來的判定事件與 run 事件沒有任何新欄位(有才寫)", len(evs) == 2 and run.get("ran") == 1 and not extra,
          f"多出的鍵 {extra};判定事件 {len(evs)} 筆、run.ran={run.get('ran')}")


def _mce_norm(s):
    """比對用:把提交編號(7 碼以上的十六進位)換成 #(兩種設定差一個提交,範圍那一行的編號本來就不同)。"""
    import re as _re
    return _re.sub(r"\b[0-9a-f]{7,40}\b", "#", str(s))


def _mce_read(r, which=("choice-points", "推送前判定", "pass 預判")):
    """行程內跑三處讀端(lumos choice-points、推送前的選擇點判定、code-loop pass 的選擇點預判)→ {名字: (回傳或結束碼, 標準輸出, 標準錯誤)}(提交編號已換掉)。"""
    root, tip = r.root, _cpc_git(r.root, "rev-parse", "HEAD")
    fns = {"choice-points": lambda m: m.cmd_choice_points(m.Env(r.info.kg), diff="main..HEAD", repo=str(root)),
           "推送前判定": lambda m: [str(x) for x in m._choice_push_round(None, Path(root), "main..HEAD", None, site="push")],
           "pass 預判": lambda m: m._codeloop_pass_choice(Path(root), tip, "feat/sit")}
    out = {}
    for w in which:
        got, boom = _mce_call(lambda w=w: _ckm_inproc(root, r.fake, fns[w], log=r.info.log, LUMOS_CHOICE_SINCE="2000-01-01"))
        out[w] = tuple(_mce_norm(x) for x in got) if boom is None else ("丟例外", boom, "")
    return out


def _mce_readers(m, rs):
    """S7(預期值表 588、590、591 行):不用改的三處讀端只讀帳、不看設定裡的表、不看 modules,也不跑測試。用 577 行那個專案(行 M、守衛測試 appOnly 與 moneyOnly)。"""
    r = rs["r"]
    ln, ev0 = r.info.lines[0], _mce_last(r)
    ledger = Path(r.root) / "docs" / ".governance-log.jsonl"
    base = ledger.read_text(encoding="utf-8") if ledger.is_file() else ""
    before = len(_mcx_calls(r.info.log, tag=None, clear=True))
    _cpc_git(r.root, "remote", "add", "origin", str(r.info.top / "no-remote"))
    _cpc_git(r.root, "update-ref", "refs/remotes/origin/main", _cpc_git(r.root, "rev-parse", "main"))
    hm = _mce_h(m, _MCE_MONEY_CMD)
    import json as _j

    def put(row):   # 帳=原本那幾筆+這一筆(兩份帳其餘相同),提交
        ledger.write_text(base + _j.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
        _ckp_commit(r.root)
    surv = _ckp_ev(ln["fp"], "survived", rel=ln["file"], tests_sha=str(ev0.get("tests_sha")), new_sha=str(ev0.get("new_sha")))
    # 591:兩份帳各一筆存活列,modules 一份等於現在算的、一份第二格是別的雜湊;例設定
    put({**surv, "modules": [[_MCE_MONEY, hm]]})
    p1 = _mce_read(r, ("推送前判定",))["推送前判定"]
    put({**surv, "modules": [[_MCE_MONEY, "0" * 8]]})
    p2 = _mce_read(r, ("推送前判定",))["推送前判定"]
    n1, n2 = (_ckp_block_lines(p[0], "存活") for p in (p1, p2))
    check("S7 前置:這個專案真的跑過一次(假 gradlew 有呼叫紀錄、帳上有這一行的判定事件可取壞法雜湊)", before > 0 and bool(ev0.get("new_sha")), f"呼叫 {before} 筆 {ev0}")
    check("S7 兩份帳只差存活列的 modules(等於現在算的/第二格是別的雜湊)→ 推送前判定的輸出與回傳相同", p1[0] != "丟例外" and p1 == p2, f"{p1}\n{p2}")
    check("S7 同上 → 兩份都把這一行當存活擋下(存活 1 行),modules 不同的那一份沒有被當成沒有紀錄(缺紀錄 0 行)、也沒有被放行",
          n1 == 1 and n2 == 1 and _ckp_block_lines(p2[0], "缺紀錄") == 0, f"{p2}")
    # 588、590:行 M 的殺掉列帶 killing_module、modules、module_merge_kind;例設定與拿掉表各跑三處
    put({**_ckp_ev(ln["fp"], "killed", "android:moneyOnly", rel=ln["file"], tests_sha=str(ev0.get("tests_sha")), new_sha=str(ev0.get("new_sha"))),
         "killing_module": _MCE_MONEY, "modules": [[_MCE_MONEY, hm]], "module_merge_kind": [{"platform": _MCX_PLAT, "module": _MCE_MONEY, "kind": "pass"}]})
    with_tbl = _mce_read(r)
    _mcx_set_cfg(r.root, _mcx_cfg(_MC_NONE))
    no_tbl = _mce_read(r)
    for w in with_tbl:
        check(f"S7 帶 killing_module、modules、module_merge_kind 的殺掉列:{w} 在例設定與拿掉表的設定下輸出與結束碼相同", with_tbl[w][0] != "丟例外" and with_tbl[w] == no_tbl[w],
              f"{with_tbl[w]}\n{no_tbl[w]}")
    cp = no_tbl["choice-points"]
    check("S7 三處讀到的是那筆殺掉列(choice-points 那一行印「殺掉 by android:moneyOnly」、結束碼 0;不是空轉:同一處對上面的存活列是擋下)",
          cp[0] == "0" and "殺掉 by android:moneyOnly" in cp[1] and n1 == 1, f"{cp}")
    push, pas = no_tbl["推送前判定"], no_tbl["pass 預判"]
    check("S7 最新一筆是帶 killing_module core/money 的殺掉列、表拿掉、不先跑 choice-kill → 推送前判定照舊當殺掉(不擋、沒有任何選擇點擋下原因),pass 預判放行",
          push[0] == "[]" and "[選擇點]" not in push[1] and with_tbl["推送前判定"][0] == "[]" and pas[0] == "True", f"{push}\n{pas}")
    left = _mcx_calls(r.info.log, tag=None)
    check("S7 三處讀端在兩種設定下都沒有叫過假 gradlew(記錄檔清空後一筆都沒有;★對照★ 清空前有 choice-kill 那次的紀錄)", before > 0 and not left,
          f"清空前 {before} 筆、之後 {[(c.names, c.state, c.tag) for c in left[:5]]}")


def t_choice_kill_module_ledger():
    """[選擇點與人裁依模組換指令 S4、S7] 選擇點依模組換指令之後的治理帳、舊帳相容、不用改的三處讀端與平行。
    涵蓋:預期值表 S4 二十列(561–580 行)、S7 四列(588–591 行);計劃〈治理帳〉、〈選擇點端〉舊帳與開跑的分組說明、〈不用改的三處與平行〉。
    ・判定事件與 run 事件(561–563、577):merge_kind / merge_why 只放無模組組,模組組放 module_merge_kind(沒跑乾淨帶 why)、run 的 module_groups;
      modules 從這一行全部守衛測試算;killing_module 只在殺掉它的測試在模組組時帶;開跑印一行「依模組分組:」。
    ・舊帳要不要重跑(564–576):每列一條純函式層(_choice_kill_pick 的 mods_of)加一條端到端——例設定那幾列真的跑(看假 gradlew 有沒有收到那一行的壞法呼叫、
      帳有沒有多一筆),改設定的與另外三種守法的看 _choice_kill_body 經 _choice_kill_ledger 實際叫 _choice_kill_pick 得到的判法(探針,不改它的回傳)。
    ・縮帳(578)只丟 aborted;統計(579)把原因以 _MODULE_CMDS_TAG 開頭的跑不出結果排除出依列號統計;平行(580)與單一程序逐行相同。
    ・S7:choice-points、推送前判定、code-loop pass 預判三處在有表與沒表的設定下輸出與結束碼相同、不跑測試;帶新欄位的事件統計讀得完、
      型別表有那五列;推送前那一道不看 killing_module 與 modules。
    判準來源:計劃〈預期值表〉各列的預期欄(H(資料夾)是表裡那條指令字串的 _choice_sha 前 8 碼);各行該被誰殺掉、哪幾行該重跑都寫死在測試裡,不取程式自己的輸出當預期。
    應抓到的錯:_choice_kill_body 沒把 mods_of 傳下去(純函式層綠、端到端紅);存活列只比指紋不比 modules(565、566、569、570、575、576 紅);
    比的時候形狀不對把相同的清單判成不同(567 紅)或把空清單與沒有這一鍵分開看(568 紅);殺掉列去比指令雜湊(571 紅)或不看 killing_module(572 紅);
    殺掉它的測試已不在這一行現在的守衛測試裡(屬於已完成的計劃)仍被重跑(「已完成計劃」那幾條紅);讀舊帳時每行重算守衛測試排序(「以檔快取」那一條紅);
    沒寫表的專案被新規則波及(574 紅);模組組的結果寫進 merge_kind / merge_why(561–563 紅);modules 只在模組組殺掉時才寫(577 紅);縮帳丟了 modules(578 紅);
    統計沒排除模組指令表的跑不出結果(579 紅);平行少帶 killing_module 或分組說明印了兩次(580 紅);推送前那一道跟著看 modules 或 killing_module(590、591 紅);
    型別表漏列新鍵(589 紅)。"""
    import types
    m = _load_lumos_inproc()
    S = types.SimpleNamespace(repos=[], procs=[])
    try:
        rs = _mce_start(S)                 # 背景開跑七個專案
        _mce_pick_rows(m)
        _mce_stats_exclude(m)
        _mce_stats_new_fields(m)
        _mce_fit(m)
        x, rows = _mce_old_rows(m, S)      # 舊帳:背景再開一個,其餘只看挑行
        _mce_old_other(m, S)
        _mce_done_plan(S)
        _mce_fields(m, rs)
        _mce_parallel(rs)
        _mce_kill_rerun(rs)
        _mce_readers(m, rs)
        _mce_old_real(x, rows)
    finally:
        for p in S.procs:                  # 只收自己開的子程序(正常都已結束)
            if p.poll() is None:
                p.kill()
                p.wait()
        for r in S.repos:
            _mcx_cleanup(r.info, r.fake)
    print("  ✓ t_choice_kill_module_ledger")


def _sd_mat(v, kind, *extra, rc=0):
    """出材料 → (第一份, 清單編號, 結果)。"""
    import re as _re
    r = run(v, "spec-origin", "P_計劃", "--decisions", kind, *extra, expect_rc=rc)
    m = _re.search(r"清單 ([0-9a-f]{12})", r.stderr)
    return r.stdout, m.group(1) if m else "", r


def _sd_rec(d, v, lid, rows, rc=0):
    import json as _j
    p = Path(f"{d}-ans.json")
    p.write_text(rows if isinstance(rows, str) else _j.dumps(rows), encoding="utf-8")
    try:
        return run(v, "spec-origin", "P_計劃", "--record", str(p), "--list", lid, expect_rc=rc)
    finally:
        p.unlink()


def _sd_row(sit="清單是空的時候", now="顯示空白", alt="顯示一句說明", quote="", file=None, clause="S1", same=None):
    """那位 AI 交回來的一筆;給了 file 就是寫完程式後的寫法。"""
    return {"situation": sit, "now": now, "alt": alt, **({"clause": clause} if file is None else {"file": file}), "quote": quote, **({"same_as": same} if same is not None else {})}


def _sd_doc(d, kind):
    import json as _j
    p = d / "governance" / "spec-decisions" / f"P_計劃.{kind}.json"
    return _j.loads(p.read_text(encoding="utf-8")) if p.is_file() else None


_SD_KT = "app/src/main/java/x/Menu.kt"
_SD_KT_OLD = "package x\n\nclass Menu {\n    fun title(name: String): String {\n        return name.trim()\n    }\n}\n"
_SD_KT_NEW = "package x\n\nclass Menu {\n    fun title(name: String): String {\n        if (name.isEmpty()) return \"\"\n        return name.uppercase()\n    }\n}\n"
_SD_CL = "- [S1] 當印配料,系統 應 帶標記 [test:plus]\n- [S2] 當沒有配料,系統 應 印空白 [test:empty]\n"
_SD_PLUS = "app/src/test/java/x/MenuTest.kt"


def t_spec_decisions_before_material():
    """[直接列 S1] 動工前的材料:開頭是實驗封存的那一句提示,接著原話、條款、預期值表;沒有人回答過就沒有別的;第一份印在標準輸出、不寫進版控。
    判準來源:計劃預期值表 S1(提示的 sha256 是實驗開跑前封存的)。翻紅釘:提示改一個字 → 雜湊那條紅;不附條款 → S2 那條紅。"""
    import hashlib
    import shutil
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL, table="| S1 | 一份加蛋 | 印出 ※ Egg | 甲乙丙丁 |"))
    try:
        t, lid, r = _sd_mat(v, "before")
        check("直接列 S1 開頭那一句是 12-21 的六類提示、一字不差(動工前;決定分類與等價證據與有值斷言 範圍 1)", hashlib.sha256((t.split("\n", 1)[0] + "\n").encode()).hexdigest() == "768fde98922717c30933816fa638c32ca715b85f47812c2941a6277b37048aa8", t[:400])
        check("直接列 S1 其餘只有要求依據的那一段、原話、條款、預期值表", t.split("\n", 1)[1].split("\n", 1)[1] == "\n# 材料\n\n## 人說過的話(只有這一節算「人說過」)\n\n[Q1] 使用者 2026-12-01\n> 配料帶標記\n\n## 條款\n\n- [S1] 當印配料,系統 應 帶標記\n- [S2] 當沒有配料,系統 應 印空白\n\n## 預期值表\n\n- S1:輸入「一份加蛋」→ 預期「印出 ※ Egg」\n", t)
        check("列決定 S1 編號與收件指令印在標準錯誤", len(lid) == 12 and f"--list {lid}" in r.stderr and "--record" in r.stderr and "材料 1 份" in r.stderr, r.stderr)
        check("列決定 S1 材料寫在工作目錄自己的資料夾、不進版控、不動計劃", (d / ".lumos/note-audit/spec-decisions" / f"{lid}.json").is_file() and "spec-decisions" not in _so_git(d, "status", "--porcelain", "-uall"), _so_git(d, "status", "--porcelain", "-uall"))
        g = run(v, "spec-origin", "P_計劃", "--part", "1", "--list", lid, expect_rc=0)
        check("列決定 S1 用編號取第 1 份,跟剛才印的一樣", g.stdout == t)
        old = d / ".lumos/note-audit/spec-decisions/old.md"
        old.write_text("x", encoding="utf-8")
        _os_mod.utime(old, (1, 1))
        _sd_mat(v, "before")
        check("列決定 S1 超過 14 天的材料下次出材料時清掉、剛出的還在", not old.exists() and (old.parent / f"{lid}-1.md").is_file())
        old.write_text("x", encoding="utf-8")
        _os_mod.utime(old, (1, 1))
        _sd_rec(d, v, lid, [_sd_row()])
        check("列決定 S1 收答案時也清", not old.exists())
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_decisions_after_material():
    """[列決定 S2、直接列 S1] 寫完後的材料:開頭是實驗封存的那一句;改動前後的行、沒追蹤的新檔全文都附;計劃的條款、圖譜、governance 不附;不是程式的檔列在沒附;6 MB 的檔改一行也附得了。
    判準來源:計劃預期值表 S2 兩列。翻紅釘:不排除 governance → 那條紅;先讀整支檔再比 → 6 MB 那條紅;不看沒追蹤的檔 → C# 那條紅。"""
    import hashlib
    import shutil
    big = "app/src/main/java/x/Big.kt"
    rows = "".join(f"val v{i} = \"{'a' * 60}\"\n" for i in range(80_000))
    long = "".join(f"// 行{i} \n" for i in range(30))
    new = {_SD_KT: _SD_KT_NEW, "api/Limit.cs": "public class Limit\n{\n    public int Max() => 70;\n}\n", "run.log": "紀錄\n", "governance/x.json": "{\"卷證\": 1}\n",
           "docs/x-knowledge/Systems/家.py": "圖譜裡的程式\n", "app/Long.kt": long.replace("行15 ", "改15 "), big: rows.replace("val v40000 = ", "val changed40000 = "), "app/old.kt": None, "a b/圖.png": "x"}
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL, table="| S1 | 甲 | 印「※」 | 甲乙丙丁 |"), base={_SD_KT: _SD_KT_OLD, "governance/x.json": "{}\n", "app/Long.kt": long, big: rows, "app/old.kt": "val gone = 1\n", "a b/圖.png": "y"}, new=new)
    try:
        t, lid, _r = _sd_mat(v, "after")
        body = t.split("## 這次的程式改動", 1)[-1]
        check("直接列 S1 開頭那一句是 12-21 的六類提示、一字不差(寫完後;決定分類與等價證據與有值斷言 範圍 1)", hashlib.sha256((t.split("\n", 1)[0] + "\n").encode()).hexdigest() == "0628de353faaa40816da44baf52ab26b79a7a982de220633fa7e3ddba2024a23", t[:400])
        check("列決定 S2 ★前置★ 那支檔真的超過 6 MB", (d / big).stat().st_size > 6_000_000)
        check("列決定 S2 新舊兩行都在", "-        return name.trim()" in body and "+        return name.uppercase()" in body and " class Menu {" in body, body[:1500])
        check("列決定 S2 沒追蹤的新檔附全文", "### api/Limit.cs" in body and "+    public int Max() => 70;" in body, body[:1500])
        check("列決定 S2 刪掉的檔附舊的行", "-val gone = 1" in body, body[:1500])
        check("列決定 S2 差異段前後各附 8 行,再遠的不附", all(f" // 行{i} " in body for i in (*range(7, 15), *range(16, 24))) and "// 行6 " not in body and "// 行24 " not in body, body[:2500])
        check("列決定 S2 條款、圖譜、governance 的內容都沒附", "[S1]" not in t and "帶標記 [test" not in t and "系統 應" not in t and "圖譜裡的程式" not in t and "卷證" not in body, t[-1500:])
        check("直接列 S1 沒有人回答過 → 不附已經問過的題,預期值表的值也不附", "已經問過的題" not in t and "※" not in t, t[-1500:])
        lost = body.split("## 沒附或沒附完的檔", 1)[-1]
        check("列決定 S2 不是程式的檔(沒追蹤的、改過的)列在沒附", "- run.log:" in lost and "- a b/圖.png:" in lost and "Limit.cs" not in lost, lost)
        check("列決定 S2 6 MB 的檔附了改的那一行、沒有整支附上", "+val changed40000 = " in body and len(t) < 20_000, str(len(t)))
        r = _sd_rec(d, v, lid, [_sd_row(file=big, quote="val changed40000 = ")])
        check("列決定 S2 引大檔那一行的答案收得進來", "收下 1 筆" in r.stdout and _sd_doc(d, "after")["rows"][0]["found"], r.stdout + r.stderr)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL), base={_SD_KT: _SD_KT_OLD}, new={_SD_KT: _SD_KT_NEW, **{f"logs/{i:03}.log": "x\n" for i in range(102)}})
    try:
        lost = _sd_mat(v, "after")[0].split("## 沒附或沒附完的檔", 1)[-1]
        check("列決定 S2 沒附的檔最多列 100 支,其餘講還有幾支", lost.count(".log:") == 100 and "另有 2 支" in lost, lost[-300:])
        m = _load_lumos_inproc()
        got = [m._sd_changes(d, "main", "docs/x-knowledge/", dl) for dl in (m._so_deadline(), m._so_deadline() - 10_000)]
        check("列決定 S2 時間用完 → 讀不出改動(不當成沒有改動)", got[0] and _SD_KT in got[0]["files"] and got[1] is None, str(got[1]))
        raw = m._ns_diff(d, "main", "--")
        check("列決定 S2 逐支算指紋也看時間上限", _SD_KT in m._sd_sums(raw, m._so_deadline()) and m._sd_sums(raw, m._so_deadline() - 10_000) is None)
        real = m._ns_diff
        for name, dead in (("第一次", lambda args: True), ("認出改名後再問的那一次", lambda args: "--no-renames" in args)):
            with _sd_swap(m, _ns_diff=lambda rr, *args, dead=dead, **kw: None if dead(args) else real(rr, *args, **kw) + b"\nrename from x\n"):
                check(f"列決定 S2 git 讀不到差異({name})→ 讀不出改動", m._sd_changes(d, "main", "docs/x-knowledge/", m._so_deadline()) is None)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_decisions_refuse():
    """[列決定 S3] 沒有原話、沒有條款、沒有改動、算不出起點:各講原因、回 2、不留檔;參數湊錯也是。判準來源:計劃預期值表 S3。
    翻紅釘:拿掉任何一道檢查 → 對應那條紅。"""
    import shutil
    cases = [("沒有原話", _so_plan_text(clauses=_SD_CL), {_SD_KT: _SD_KT_NEW}, "before", "需求原話"), ("沒有條款", _so_plan_text(quotes=_SO_Q), {_SD_KT: _SD_KT_NEW}, "before", "條款"),
             ("程式沒改", _so_plan_text(quotes=_SO_Q, clauses=_SD_CL), {}, "after", "還沒有改動"), ("只改了不是程式的檔", _so_plan_text(quotes=_SO_Q, clauses=_SD_CL), {"a.log": "x\n"}, "after", "1 支"),
             ("只有 AI 的話", _so_plan_text(quotes="- [Q1] Claude 2026-12-01\n  > 我覺得\n", clauses=_SD_CL), {_SD_KT: _SD_KT_NEW}, "after", "需求原話")]
    for name, plan, new, kind, word in cases:
        d, v = _so_repo(plan, base={_SD_KT: _SD_KT_OLD}, new=new)
        try:
            out, _lid, r = _sd_mat(v, kind, rc=2)
            check(f"列決定 S3 {name} → 講原因、沒有材料", word in r.stderr and not out, r.stderr)
            check(f"列決定 S3 {name} → 沒留下清單", not list(d.glob(".lumos/note-audit/spec-decisions/*.json")) and _sd_doc(d, kind) is None)
        finally:
            shutil.rmtree(d, ignore_errors=True)
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q), base={_SD_KT: _SD_KT_OLD}, new={_SD_KT: _SD_KT_NEW})
    try:
        _t, lid, _r = _sd_mat(v, "after")
        check("列決定 S3 ★對照★ 沒有條款時寫完後那份照出", bool(lid))
        for name, word, a in (("--record 沒帶 --list", "--list <編號>", ("--record", "x.json")), ("--list 單獨用", "--list <編號>", ("--list", lid)), ("--part 沒帶 --list", "--list <編號>", ("--part", "1")),
                              ("兩個一起用", "一次只能用一個", ("--decisions", "after", "--part", "1", "--list", lid)), ("收件帶 --base", "--base 只跟", ("--record", "x.json", "--list", lid, "--base", "HEAD")),
                              ("出材料帶 --json", "--json 只給", ("--decisions", "after", "--json")), ("編號不存在", "清單不在了", ("--part", "1", "--list", "0" * 12)), ("編號不合格式", "清單不在了", ("--record", "x.json", "--list", "../x")),
                              ("沒有那一份", "共 1 份", ("--part", "9", "--list", lid)), ("結果檔不存在", "讀不到", ("--record", "x.json", "--list", lid))):
            r = run(v, "spec-origin", "P_計劃", *a, expect_rc=2)
            check(f"列決定 S3 {name} → 擋下並講原因", word in r.stderr and not r.stdout, r.stdout + r.stderr)
        wd = d / ".lumos/note-audit"
        shutil.copy(wd / f"spec-decisions/{lid}.json", wd / "x.json")
        shutil.copy(wd / f"spec-decisions/{lid}-1.md", wd / "x-1.md")
        check("列決定 S3 編號帶路徑 → 就算那裡真的有檔也不讀", "清單不在了" in run(v, "spec-origin", "P_計劃", "--part", "1", "--list", "../x", expect_rc=2).stderr)
        for bad in ("{}", "不是 JSON"):
            check("列決定 S3 結果不是陣列 → 整份不收", "JSON 陣列" in _sd_rec(d, v, lid, bad, rc=2).stderr and _sd_doc(d, "after") is None)
        (v / "Projects" / "別_計劃.md").write_text(_so_plan_text(quotes=_SO_Q), encoding="utf-8")
        (d / "a.json").write_text("[]", encoding="utf-8")
        r = run(v, "spec-origin", "別_計劃", "--record", str(d / "a.json"), "--list", lid, expect_rc=2)
        check("列決定 S3 拿別份計劃的編號來交 → 不收", "P_計劃" in r.stderr, r.stderr)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_decisions_parts():
    """[列決定 S4] 改動超過 12 萬字元才分份、一支檔只在一份;單一支檔自己超過就截斷並講明。判準來源:計劃預期值表 S4。
    翻紅釘:不分份 → 份數那條紅;截斷不講 → 檔名那條紅。"""
    import shutil
    def body(n, tag):
        return "".join(f"val {tag}{i} = \"{'b' * 80}\"\n" for i in range(n))
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q), new={f"a/F{i}.kt": body(520, f"f{i}x") for i in range(3)})
    try:
        t, lid, r = _sd_mat(v, "after")
        t2 = run(v, "spec-origin", "P_計劃", "--part", "2", "--list", lid, expect_rc=0).stdout
        check("列決定 S4 三支各約 5 萬字 → 兩份", "材料 2 份" in r.stderr and "共 2 份" in t and "共 2 份" in t2, r.stderr)
        check("列決定 S4 每支檔只在一份", [(f"### a/F{i}.kt" in t, f"### a/F{i}.kt" in t2) for i in range(3)] == [(True, False), (True, False), (False, True)])
        check("列決定 S4 每一份都有原話與作答格式", all("> 配料帶標記" in x and x.startswith("這裡有一份需求原文") for x in (t, t2)))
        rec = _sd_rec(d, v, lid, [_sd_row("第二份的第一筆", file="a/F2.kt", quote="val f2x7 = ")])
        check("列決定 S4 第二份的答案也收得進來,並講每一份都要交", "收下 1 筆;" in rec.stdout and "材料共 2 份,每一份的答案都要交;到這次為止清單共 1 筆" in rec.stdout and _sd_doc(d, "after")["rows"][0]["found"], rec.stdout + rec.stderr)
        rec = _sd_rec(d, v, lid, [_sd_row("第一份的第一筆", file="a/F0.kt", quote="val f0x7 = "), _sd_row("第一份的第二筆", file="a/F0.kt", quote="val f0x8 = ")])
        check("直接列 S5 第二次交 → 講兩次合計", "清單共 3 筆" in rec.stdout, rec.stdout)
        got = [x["decisions"][0]["situation"] for x in _so_json(v)["decisions"]["ask"]]
        check("直接列 S5 材料分兩份、各交一次 → 合在一起,各份的第一筆先排", got == ["第二份的第一筆", "第一份的第一筆", "第一份的第二筆"], str(got))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q), new={"a/Huge.kt": body(2100, "h"), "a/Small.kt": "val s = 1\n"})
    try:
        t, lid, r = _sd_mat(v, "after")
        part = t.split("### a/Huge.kt\n\n", 1)[-1].split("\n\n", 1)[0]
        lost = t.split("## 沒附或沒附完的檔", 1)[-1]
        check("列決定 S4 20 萬字的檔截到 12 萬、講明是哪一支", 119_800 <= len(part) <= 120_000 and "- a/Huge.kt:太長,只附前 12 萬字" in lost and "Small" not in lost, f"{len(part)} {lost[:300]}")
        check("列決定 S4 截斷切在行尾", part.split("\n")[-1].endswith("\""), part[-120:])
        _sd_rec(d, v, lid, [_sd_row(file="a/Huge.kt", quote="val h2000 = ")])
        check("列決定 S4 引截掉的那一段 → 收下,標引句不在材料裡", _sd_doc(d, "after")["rows"][0]["found"] is False)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_decisions_record_checks():
    """[直接列 S3、S4、S5] 形狀都對就全收、照順序;引句不在材料裡標出來;有一筆不合整份不收、原本的不動;再交整份換掉;較舊的編號不收。
    判準來源:計劃預期值表 S3、S4、S5。翻紅釘:退了不合的、收了其他的 → S4 紅;不看先後 → 較舊那條紅。"""
    import shutil
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL), base={_SD_KT: _SD_KT_OLD}, new={_SD_KT: _SD_KT_NEW})
    try:
        _t, lid, _r = _sd_mat(v, "after")
        sits = lambda: [x["situation"] for x in _sd_doc(d, "after")["rows"]]
        rows = [_sd_row("丙", file=_SD_KT, quote="return name.uppercase()"), _sd_row("甲", file=_SD_KT, quote="return name.lowercase()"), _sd_row("乙", file=_SD_KT, quote="if (name.isEmpty()) return \"\"\n        return name.upper")]
        r = _sd_rec(d, v, lid, rows)
        check("直接列 S3 三筆都收、照交的順序", sits() == ["丙", "甲", "乙"] and "收下 3 筆" in r.stdout, r.stdout)
        check("直接列 S3 引句:對得上、對不上、跨行對得上", [x["found"] for x in _sd_doc(d, "after")["rows"]] == [True, False, True], str(_sd_doc(d, "after")["rows"]))
        out = run(v, "spec-origin", "P_計劃", expect_rc=0).stdout
        marked = [ln for ln in out.splitlines() if "引的那一句不在材料裡,問之前先核對" in ln]
        check("直接列 S3 印的時候只標對不上的那一筆", len(marked) == 1 and "lowercase" in marked[0], out)
        keep = _sd_doc(d, "after")
        r = _sd_rec(d, v, lid, [rows[0], _sd_row("缺做法", now=" 。", file=_SD_KT), rows[2]], rc=2)
        check("直接列 S4 三筆裡第 2 筆沒寫 now → 整份不收、講第幾筆、檔不動", "整份沒收" in r.stderr and "第 2 筆 now 要寫" in r.stderr and "第 1 筆" not in r.stderr and not r.stdout and _sd_doc(d, "after") == keep, r.stderr)
        r = _sd_rec(d, v, lid, [_sd_row(now="") for _i in range(12)], rc=2)
        check("直接列 S4 十二筆都不合 → 列前 10 筆、講還有幾筆", "第 10 筆" in r.stderr and "第 11 筆" not in r.stderr and "另有 2 筆" in r.stderr, r.stderr)
        r = _sd_rec(d, v, lid, [_sd_row(f"情況{i}", file=_SD_KT) for i in range(201)], rc=2)
        check("直接列 S4 一次 201 筆 → 整份不收", "201" in r.stderr and _sd_doc(d, "after") == keep, r.stderr)
        r = _sd_rec(d, v, lid, "[" * 1000 + "]" * 1000, rc=2)
        check("列決定 S5 巢狀太深的結果檔 → 講讀不到,不印堆疊", "不是一個 JSON 陣列" in r.stderr and "Traceback" not in r.stderr, r.stderr[-400:])
        _sd_rec(d, v, lid, [_sd_row(f"情況{i}", file=_SD_KT) for i in range(200)])
        check("直接列 S5 剛好 200 筆照收;同一份材料再交 → 整份換掉", sits() == [f"情況{i}" for i in range(200)])
        r = _sd_rec(d, v, lid, [_sd_row("沒引句", file=_SD_KT), _sd_row("另一筆", file=_SD_KT), _sd_row("沒引句", file=_SD_KT, alt="只有這一欄不同")])
        check("直接列 S3 只差「也說得通」的算同一筆、留前面那筆,而且講出來", "收下 2 筆(另有 1 筆" in r.stdout and "材料共" not in r.stdout and "只有這一欄不同" not in str(_sd_doc(d, "after")["rows"]), r.stdout)
        out = run(v, "spec-origin", "P_計劃", expect_rc=0).stdout
        check("直接列 S3 沒寫引句的照收、標沒有引句;內容完全相同的兩筆算一筆、排在第一次出現的位置", sits() == ["沒引句", "另一筆"] and out.index("沒引句 →") < out.index("另一筆 →") and out.count("(沒有引句,問之前先核對)") == 2 and "不在材料裡" not in out, out)
        _t, lid2, _r = _sd_mat(v, "after")
        r = _sd_rec(d, v, lid2, [])
        check("列決定 S5 空清單算收過、請人看一眼", "請人看一眼" in r.stdout and sits() == [], r.stdout)
        r = _sd_rec(d, v, lid, [_sd_row("晚到的", file=_SD_KT)], rc=2)
        check("直接列 S5 較舊編號的答案晚到 → 不收、講原因、檔不動", "早出" in r.stderr and sits() == [] and _sd_doc(d, "after")["list"] == lid2, r.stderr)
        p = d / "governance/spec-decisions/P_計劃.after.json"
        old = '{"v": 1, "plan": "Projects/P_計劃.md", "kind": "after", "list": "a", "made": 1, "base": null, "sha": "s", "rows": [{"id": "d-00000001", "situation": "甲", "now": "乙", "alts": ["丙"], "quotes": [], "where": {"file": "a"}, "state": "ai", "same_as": null}]}'
        for junk in ("<<<<<<< HEAD\n{}", "[]", old):
            p.write_text(junk, encoding="utf-8")
            check("列決定 S16 清單檔壞掉或是舊格式 → 講讀不懂,報告照印", "讀不懂" in run(v, "spec-origin", "P_計劃", expect_rc=0).stdout)
        r = _sd_rec(d, v, lid2, [_sd_row("重交", file=_SD_KT)])
        check("列決定 S16 壞掉之後重交 → 換成好的、講一句", sits() == ["重交"] and "這次整份換掉" in r.stderr, r.stderr)
    finally:
        shutil.rmtree(d, ignore_errors=True)


_SD_RS = "## 用自己的話重述\n\n- 目標:配料要一眼看得出來\n- 要解決的問題:現在配料跟主餐混在一起,看不出加了什麼\n\n"


def _sd_rs_plan(rs=_SD_RS, quotes=_SO_Q, clauses=_SD_CL, **kw):
    """計劃加一節重述(放在驗收條款前面);rs 是空字串就不加。"""
    t = _so_plan_text(quotes=quotes, clauses=clauses, **kw)
    return t.replace("## 驗收條款", rs + "## 驗收條款", 1) if rs else t


def _sd_rs_id(out):
    import re as _re
    m = _re.search(r"\b(g-[0-9a-f]{8})\b", out)
    return m.group(1) if m else ""


def t_spec_restate_print():
    """[動工前重述 S1] 有原話與完整的重述:題目之前印重述兩行、需求原話、g- 題號、還沒有人確認;先問的題跟沒寫重述時一樣;--json 有 restate。
    判準來源:計劃預期值表 S1。應抓到的錯:重述印在題目後面(順序那條紅);算進五題(題目那條紅);沒印原話對照(原話那條紅)。"""
    import shutil
    table = "".join(f"| S{1 + i % 2} | 甲{i} | 印「※{i}」 | 甲乙丙丁 |\n" for i in range(7))
    quotes = _SO_Q + "- [Q2] 使用者 2026-12-02 同意 P1\n  > 照建議做\n- [Q3] 使用者 2026-12-03 同意 P1\n  > bbaaa\n"
    prop = "## AI 提案\n\n- [P1] Claude 2026-12-01\n  > 標記用星號\n\n## 驗收條款"
    d, v = _so_repo(_sd_rs_plan(rs="", table=table, quotes=quotes).replace("## 驗收條款", prop, 1))
    try:
        bare = _so_json(v)
        (v / "Projects/P_計劃.md").write_text(_sd_rs_plan(table=table, quotes=quotes).replace("## 驗收條款", prop, 1), encoding="utf-8")
        out = run(v, "spec-origin", "P_計劃", expect_rc=0).stdout
        gid = _sd_rs_id(out)
        head, ask = out.find("動工前先對一下目標(不占五題"), out.find("動工前先問人這")
        check("動工前重述 S1 ★前置★ 這份計劃有先問的題", bare["ask"] and ask > 0, out)
        check("動工前重述 S1 印重述那一段,而且在先問的題之前", 0 < head < ask, out)
        part = out[head:ask]
        check("動工前重述 S1 兩行與原話都印出來", "目標:配料要一眼看得出來" in part and "要解決的問題:現在配料跟主餐混在一起,看不出加了什麼" in part and "[Q1] 配料帶標記" in part, part)
        check("動工前重述 S1 同意提案的那句、同意不成立而看起來只是代號的那句,都不當成講需求的原話印", "[Q2]" not in part and "照建議做" not in part and "[Q3]" not in part and "bbaaa" not in part, part)
        check("動工前重述 S1 有 g- 題號、標還沒有人確認、附記回答的指令", gid and f"{gid} 還沒有人確認" in part and f"--answer {gid}" in part, part)
        j = _so_json(v)
        check("動工前重述 S1 先問的題與其餘的題跟沒寫重述時一樣(不占名額)", [x["id"] for x in j["ask"]] == [x["id"] for x in bare["ask"]] and [x["id"] for x in j["rest"]] == [x["id"] for x in bare["rest"]], str(j["ask"])[:400])
        check("動工前重述 S1 --json 有 restate", j.get("restate", {}).get("id") == gid and "- 目標:配料要一眼看得出來" in j["restate"]["text"].split("\n") and j["restate"]["state"] == "open" and j["restate"]["missing"] == [], str(j.get("restate")))
        (v / "Projects/P_計劃.md").write_text(_sd_rs_plan(rs=_SD_RS.replace(":", "\uff1a"), table=table), encoding="utf-8")
        check("動工前重述 S1 全形冒號也認,題號一樣", _sd_rs_id(run(v, "spec-origin", "P_計劃", expect_rc=0).stdout) == gid)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_restate_missing():
    """[動工前重述 S2] 有原話卻沒有重述、或少一行:spec-origin 與規格閘各印一行提醒,回傳碼照舊;沒有原話的不提。
    判準來源:計劃預期值表 S2 兩列。應抓到的錯:少一行也當寫了(少一行那條紅);沒原話也提醒(最後一條紅);擋下(回傳碼那條紅)。"""
    import shutil
    d, v = _so_repo(_sd_rs_plan(rs=""))
    try:
        out = run(v, "spec-origin", "P_計劃", expect_rc=0).stdout
        check("動工前重述 S2 沒有重述 → spec-origin 提醒一行、只提示不擋", out.count("## 用自己的話重述") == 1 and "只提示不擋" in next(ln for ln in out.splitlines() if "## 用自己的話重述" in ln) and "g-" not in out, out)
        g = run(v, "spec-gate", "P_計劃", "--no-run")
        line = [ln for ln in g.stdout.splitlines() if ln.startswith("[spec-gate] 細節出處")]
        check("動工前重述 S2 規格閘那一行接一句提醒", len(line) == 1 and "用自己的話重述" in line[0], g.stdout)
        (v / "Projects/P_計劃.md").write_text(_sd_rs_plan(rs="## 用自己的話重述\n\n- 目標:配料要一眼看得出來\n\n"), encoding="utf-8")
        out = run(v, "spec-origin", "P_計劃", expect_rc=0).stdout
        check("動工前重述 S2 少了要解決的問題 → 提醒講少哪一行、不給題號", "少了「要解決的問題」" in out and "g-" not in out, out)
        check("動工前重述 S2 --json 記少了哪一行", _so_json(v)["restate"]["missing"] == ["要解決的問題"])
        (v / "Projects/P_計劃.md").write_text(_sd_rs_plan(rs="<!--\n" + _SD_RS.rstrip("\n") + "\n-->\n\n"), encoding="utf-8")
        out = run(v, "spec-origin", "P_計劃", expect_rc=0).stdout
        check("動工前重述 S2 整節寫在 HTML 註解裡 → 當成沒寫,照樣提醒、不給題號", "計劃還沒有 ## 用自己的話重述" in out and "g-" not in out, out)
        (v / "Projects/P_計劃.md").write_text(_sd_rs_plan(rs="", quotes=""), encoding="utf-8")
        out = run(v, "spec-origin", "P_計劃", expect_rc=0).stdout
        check("動工前重述 S2 沒有需求原話 → 不提重述", "用自己的話重述" not in out, out)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_restate_shapes():
    """[動工前重述 S1、S2] 重述與需求原話整段原樣印:怎麼折行、底下接什麼都不丟字、不併到別項;重述改任何一個字就換題號。
    判準來源:計劃〈AI 自己補的決定〉1;代碼審第 2、3 輪正確性席與架構席的案例。應抓到的錯:只印第一行(但書與多行原話那幾條紅);猜哪些行算同一項(接在後面那幾條紅);寫兩次取第一次;別處有註解就讀不到。"""
    import contextlib
    import io
    import shutil
    m = _load_lumos_inproc()

    def show(text):      # 直接叫印重述那一支(指令怎麼接到它,由 t_spec_restate_print 與 t_spec_restate_missing 守)
        _has, quotes, bad = m._so_quotes(text)
        b = io.StringIO()
        with contextlib.redirect_stdout(b):
            m._sd_print_restate({"quotes": quotes, "bad_quotes": bad, "restate": m._sd_restate(text, quotes)}, "P_計劃")
        return b.getvalue()

    def out(rs, **kw):
        o = show(_sd_rs_plan(rs=rs, **kw))
        return o[o.find("需求原話:", o.find("動工前先對一下目標")):] if "動工前先對一下目標" in o else o
    d, v = _so_repo(_sd_rs_plan(rs=_SD_RS + _SD_RS))
    try:
        base = out(_SD_RS)
        tails = ("  {}", "{}", "  - {}", "\n  {}", "- 備註:{}", "1. {}", "> {}", "| {} | 乙 |", "---\n{}", "### 補充\n{}", "\n另起一段 {}", "```\n{}\n```")
        for tail in tails:
            a, b = (out(_SD_RS.rstrip("\n") + "\n" + tail.format(x) + "\n\n") for x in ("只給金卡", "所有人都給"))
            rows = [ln.strip() for ln in a.splitlines()]
            check(f"動工前重述 S1 接「{tail!r}」:每一行各自照印、改了就換題號", all(x in rows for x in tail.format("只給金卡").split("\n") if x.strip() for x in [x.strip()]) and "- 要解決的問題:現在配料跟主餐混在一起,看不出加了什麼" in rows and len({_sd_rs_id(x) for x in (base, a, b)}) == 3, a)
        o = show(_sd_rs_plan(rs="") + "\n" + _SD_RS.rstrip("\n"))
        check("動工前重述 S1 重述在檔案最後、結尾沒換行 → 最後一行照讀", _sd_rs_id(o) == _sd_rs_id(base) != "", o)
        o = out(_SD_RS + _SD_RS.replace("一眼看得出來", "可以加價"))
        check("動工前重述 S2 寫了兩次 → 提醒哪一行重複、不給題號,規格閘也提醒", "寫了兩次" in o and "「目標」" in o and "g-" not in o and "寫了兩次" in run(v, "spec-gate", "P_計劃", "--no-run").stdout, o)
        o = out("## 用自己的話重述\n\n- 目標:\n  - 配料看得出來\n- 要解決的問題:\n\n")
        check("動工前重述 S2 內容寫在底下子項算有寫;整項空的算少了", "少了「要解決的問題」" in o and "「目標」" not in o and "g-" not in o, o)
        for tail in ("- 備註:別的事\n", "\n### 補充\n", "\n### 補充\n別的事\n", "\n另起的段落\n"):
            o = out("## 用自己的話重述\n\n- 目標:甲乙\n- 要解決的問題:\n" + tail + "\n")
            check(f"動工前重述 S2 空的那一項後面接「{tail!r}」 → 還是算少了", "少了「要解決的問題」" in o and "g-" not in o, o)
        o = out("## 用自己的話重述\n\n- 目標:\n  - 要解決的問題:乙\n\n")
        check("動工前重述 S2 空的那一項底下縮排接的是另一項 → 空的那一項算少了", "少了「目標」那一行" in o and "g-" not in o, o)
        o = out("## 用自己的話重述\n\n```\n- 目標:甲\n- 要解決的問題:乙\n```\n\n")
        check("動工前重述 S2 兩項只寫在程式碼區塊裡 → 當成沒寫", "少了「目標」、「要解決的問題」" in o and "g-" not in o, o)
        o = out(_SD_RS.rstrip("\n") + "\n\n```\n- 目標:範例\n```\n\n")
        check("動工前重述 S1 底下附的程式碼區塊照印、不算寫了兩次", "寫了兩次" not in o and "- 目標:範例" in o and _sd_rs_id(o), o)
        o = out("<!-- 草稿 -->\n\n" + _SD_RS)
        check("動工前重述 S1 註解在別處時重述照讀", _sd_rs_id(o) == _sd_rs_id(base), o)
        o = out(_SD_RS.rstrip("\n") + "\n" + "".join(f"  - 細項{i}\n" for i in range(60)) + "\n")
        check("動工前重述 S1 太長的只印前 40 行、講還有幾行", "- 細項37" in o and "- 細項38" not in o and "另有 22 行沒印" in o, o)
        q = "- [Q1] 使用者 2026-12-01\n  > 票券功能:\n  >\n  > 一張只能用一次,不是折扣碼\n- [Q2] 使用者 2026-12-02 同意 P1\n  > 照建議做\n  > 但是金卡以外的人一律不能用\n- [Q3] 使用者 2026-12-02 同意 P1\n  > 照建議做\n"
        o = out("## AI 提案\n\n- [P1] Claude 2026-12-01\n  > 標記用星號\n\n" + _SD_RS, quotes=q)
        rows = [ln.strip() for ln in o.splitlines()]
        check("動工前重述 S1 多行的原話每一行都印", "[Q1] 票券功能:" in rows and "一張只能用一次,不是折扣碼" in rows, o)
        check("動工前重述 S1 但書換行寫也印;單純同意的不印但講有幾筆", "但是金卡以外的人一律不能用" in rows and "[Q3]" not in o and "另有 1 筆" in o, o)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_restate_nothing_lost():
    """[動工前重述 S1] 對照區的不變條件:原文每個字不是照順序印出來,就是明講還有幾行沒印,不會無聲截掉。
    判準來源:代碼審第 4 輪正確性席第 1 條(單行 436 字、但書在最後被無聲截掉);不看程式怎麼切行。固定種子的隨機輸入,四種情況各要撞到 50 次以上。
    應抓到的錯:長行截斷(長行那格紅);上限差一或沒講(沒印那格紅)。"""
    import contextlib
    import io
    import random
    m, rnd = _load_lumos_inproc(), random.Random(20261222)
    hit, bad = {"短": 0, "長行": 0, "多行": 0, "沒印": 0}, []
    for _i in range(400):
        sizes = rnd.choice(((0, 1, 30, 400), (0, 399, 401, 1300)))
        text = "\n".join("".join(chr(rnd.randrange(0x4E00, 0x9FA5)) for _k in range(rnd.choice(sizes))) for _j in range(rnd.choice((1, 1, 3, 12, 41, 60))))
        b = io.StringIO()
        with contextlib.redirect_stdout(b):
            m._sd_print_block(text, "[Q1] ")
        *rows, last = b.getvalue().splitlines() or [""]
        cut = "沒印" in last
        got = "".join((rows if cut else [*rows, last])).replace("[Q1] ", "").replace(" ", "")
        want = text.replace("\n", "")
        lines = [x for x in text.split("\n") if x]
        hit["沒印" if cut else "長行" if any(len(x) > 400 for x in lines) else "多行" if len(lines) > 1 else "短"] += 1
        over = sum(-(-len(x) // 400) for x in lines) - 40
        if (cut and not (want.startswith(got) and len(rows) == 40 and f"另有 {over} 行沒印" in last)) or (not cut and got != want):
            bad.append((cut, len(got), len(want), len(lines)))
    check("動工前重述 S1 隨機 400 份:印的字照順序一個不少,少印的一定有講", not bad, str(bad[:5]))
    check("動工前重述 S1 ★前置★ 四種情況各撞到 50 次以上", min(hit.values()) >= 50, str(hit))
    said = m._sd_restate_text({"text": "字" * 900})
    check("動工前重述 S3 記回答附的那一行太長 → 講沒抄完", len(said) < 480 and "共 " in said and "字" * 300 in said, said[-60:])
    lab = lambda b: m._sd_basis_label(b, {"quotes": [{"id": "Q3", "agree": []}, {"id": "Q4", "agree": []}], "claims": {}})
    both = "[Q3] 人說的、[Q4] 人說的"
    check("動工前重述 S7 開頭的編號:全形逗號、分號、斜線、連字號、句點後接句子都認", [lab(x) for x in ("Q3\uff0cQ4", "Q3\uff1bQ4", "Q3/Q4", "Q3-Q4", "Q3. 使用者講過", "Q3:使用者講過")] == [both] * 4 + ["[Q3] 人說的"] * 2, str([lab(x) for x in ("Q3\uff0cQ4", "Q3\uff1bQ4", "Q3/Q4", "Q3-Q4", "Q3. 使用者講過", "Q3:使用者講過")]))


def t_spec_restate_answer():
    """[動工前重述 S3] 照這樣 → 人確認過;改重述 → 新題號、回到還沒有人確認;不是現在的題號擋下。
    判準來源:計劃預期值表 S3。應抓到的錯:題號不含內容(改字那條紅);舊題號照記(擋下那條紅)。"""
    import shutil
    d, v = _so_repo(_sd_rs_plan(), base={_SD_KT: _SD_KT_OLD}, new={_SD_KT: _SD_KT_NEW})
    try:
        gid = _sd_rs_id(run(v, "spec-origin", "P_計劃", expect_rc=0).stdout)
        r = run(v, "spec-origin", "P_計劃", "--answer", gid, "--quote=對,就是這個意思", "--as-is", expect_rc=0)
        plan = (v / "Projects/P_計劃.md").read_text(encoding="utf-8")
        check("動工前重述 S3 記進需求原話,附問的是什麼", f"答 {gid} 照這樣" in plan and "(問的是:" in plan.split(f"答 {gid}", 1)[1][:400], plan)
        out = run(v, "spec-origin", "P_計劃", expect_rc=0).stdout
        check("動工前重述 S3 照這樣 → 標人確認過、不再附記回答的指令", f"{gid} 人確認過(原話見 Q2)" in out and f"--answer {gid}" not in out, out)
        (v / "Projects/P_計劃.md").write_text(plan.replace("一眼看得出來", "一眼就看得出來"), encoding="utf-8")
        out = run(v, "spec-origin", "P_計劃", expect_rc=0).stdout
        gid2 = _sd_rs_id(out)
        check("動工前重述 S3 改了重述 → 新題號、回到還沒有人確認", gid2 and gid2 != gid and f"{gid2} 還沒有人確認" in out, out)
        r = run(v, "spec-origin", "P_計劃", "--answer", gid, "--quote=對,就是這個意思", "--as-is")
        check("動工前重述 S3 舊題號 → 擋下、計劃不動", r.returncode == 2 and (v / "Projects/P_計劃.md").read_text(encoding="utf-8").count(f"答 {gid}") == 1, r.stderr)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_restate_against():
    """[動工前重述 S4] 另有說法 → 標人說理解不對;重述的回答不進給列決定那位 AI 的〈已經問過的題〉。
    判準來源:計劃預期值表 S4。應抓到的錯:另有說法也標確認過;重述的回答混進材料(材料那條紅)。"""
    import shutil
    d, v = _so_repo(_sd_rs_plan(), base={_SD_KT: _SD_KT_OLD}, new={_SD_KT: _SD_KT_NEW})
    try:
        gid = _sd_rs_id(run(v, "spec-origin", "P_計劃", expect_rc=0).stdout)
        check("動工前重述 S4 ★前置★ 有重述的題號", gid)
        run(v, "spec-origin", "P_計劃", "--answer", gid, "--quote=不對,配料是要另外收費", expect_rc=0)
        out = run(v, "spec-origin", "P_計劃", expect_rc=0).stdout
        check("動工前重述 S4 另有說法 → 標人說理解不對", f"{gid} 人說理解不對(原話見 Q2)" in out and _so_json(v)["restate"]["state"] == "against", out)
        t = _sd_mat(v, "after")[0]
        check("動工前重述 S4 給列決定的材料不放重述的題", gid not in t and "已經問過的題" not in t, t[-800:])
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_decisions_basis_material():
    """[動工前重述 S6] 兩個時間點的材料:第一行仍是列決定的提示(2026-12-21 起是六類那一版)、一字不動,下一段要求每筆多給 basis 與 changed;重述不放進材料。
    判準來源:計劃預期值表 S6;提示的雜湊同 t_spec_decisions_before_material。應抓到的錯:把兩欄塞進前面那一段提示(雜湊紅);只改了一個時間點(after 那條紅)。"""
    import hashlib
    import shutil
    d, v = _so_repo(_sd_rs_plan(), base={_SD_KT: _SD_KT_OLD}, new={_SD_KT: _SD_KT_NEW})
    try:
        for kind, sha in (("before", "768fde98922717c30933816fa638c32ca715b85f47812c2941a6277b37048aa8"), ("after", "0628de353faaa40816da44baf52ab26b79a7a982de220633fa7e3ddba2024a23")):
            t = _sd_mat(v, kind)[0]
            first, second = t.split("\n")[0], t.split("\n\n# 材料")[0].split("\n", 1)[-1]
            check(f"動工前重述 S6 列決定的提示一字不動,依據那段接在後面({kind})", hashlib.sha256((first + "\n").encode()).hexdigest() == sha, first)
            check(f"動工前重述 S6 下一段要 basis 與 changed、講留空就是自己定的({kind})", '"basis"' in second and '"changed"' in second and "留空" in second and "basis" not in first, second)
            check(f"動工前重述 S6 條款是 AI 寫的,不叫它拿條款當依據({kind})", "[S1]" not in second and "條款編號" not in second, second)
            check(f"動工前重述 S6 重述不放進材料({kind})", "配料要一眼看得出來" not in t)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_decisions_basis_record():
    """[動工前重述 S5] 交回的每筆帶 basis 與 changed 照收、存進清單;沒寫照收;太長或不是字串整份不收、講第幾筆;題號不因依據改寫而變。
    判準來源:計劃預期值表 S5 兩列。應抓到的錯:兩欄沒存(存檔那條紅);沒查長度(601 字那條紅);依據進了題號(題號那條紅)。"""
    import shutil
    d, v = _so_repo(_sd_rs_plan())
    try:
        _t, lid, _r = _sd_mat(v, "before")
        rows = [{**_sd_row("配料是空的"), "basis": "[Q1] 說的", "changed": "不這樣會每次重查"}, _sd_row("沒寫依據")]
        r = _sd_rec(d, v, lid, rows)
        got = _sd_doc(d, "before")["rows"]
        check("動工前重述 S5 帶兩欄的照收、存進清單;沒寫的存空字串", "收下 2 筆" in r.stdout and [(x["basis"], x["changed"]) for x in got] == [("[Q1] 說的", "不這樣會每次重查"), ("", "")], str(got))
        first = got[0]["id"]
        _sd_rec(d, v, lid, [{**rows[0], "basis": "需求 Q1 有講", "changed": "另一種寫法"}, rows[1]])
        check("動工前重述 S5 依據改寫不換題號", _sd_doc(d, "before")["rows"][0]["id"] == first)
        keep = _sd_doc(d, "before")
        r = _sd_rec(d, v, lid, [rows[1], {**rows[0], "basis": "字" * 601}], rc=2)
        check("動工前重述 S5 basis 601 字 → 整份不收、講第 2 筆、檔不動", "第 2 筆" in r.stderr and "600" in r.stderr and _sd_doc(d, "before") == keep, r.stderr)
        r = _sd_rec(d, v, lid, [{**rows[0], "changed": 3}], rc=2)
        check("動工前重述 S5 changed 不是字串 → 整份不收", "第 1 筆" in r.stderr and _sd_doc(d, "before") == keep, r.stderr)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_decisions_basis_print():
    """[動工前重述 S7、S8] 有依據的清單:每題印依據與分類、改了哪個選擇,標頭講有依據幾個、寫不出幾個;整份沒有依據時跟以前一字不差(拿掉兩欄後的輸出當對照)。
    判準來源:計劃預期值表 S7 兩列。應抓到的錯:分類對錯編號(Q9 那條紅);只看第一個編號以外的(P、S 那條紅);舊清單多印字(S8 紅)。"""
    import json as _j
    import re as _re
    import shutil
    quotes = _SO_Q + "- [Q2] 使用者 2026-12-02 同意 P1\n  > 照建議做\n"
    plan = _sd_rs_plan(quotes=quotes).replace("## 用自己的話重述", "## AI 提案\n\n- [P1] Claude 2026-12-01\n  > 一次最多印 5 個配料\n\n## 用自己的話重述", 1)
    d, v = _so_repo(plan)
    try:
        _t, lid, _r = _sd_mat(v, "before")
        rows = [{**_sd_row("甲"), "basis": "[Q1] 說配料帶標記", "changed": "不這樣會不帶標記"}, {**_sd_row("乙"), "basis": "[Q9] 說的", "changed": "會印兩次"},
                {**_sd_row("丙"), "basis": "", "changed": ""}, {**_sd_row("丁"), "basis": "既有的 PriceRule.cs 都先四捨五入", "changed": "不這樣會無條件捨去"},
                {**_sd_row("戊"), "basis": "[P1] 與 [S2]", "changed": "會全部印"}]
        _sd_rec(d, v, lid, rows)
        out = run(v, "spec-origin", "P_計劃", expect_rc=0).stdout
        block = {k: _re.split(r"\n  (?=\S)", out[out.find(f"{k} →"):])[0] for k in "甲乙丙丁戊"}
        check("動工前重述 S7 標頭講有依據幾個、寫不出幾個", "寫得出依據的 4 個、寫不出的(AI 定的)1 個" in out, out)
        check("動工前重述 S7 引 Q1 → 人說的,附改了哪個選擇", "依據:[Q1] 說配料帶標記([Q1] 人說的)" in block["甲"] and "改了這個選擇:不這樣會不帶標記" in block["甲"], block["甲"])
        check("動工前重述 S7 引不存在的 Q9 → 標引的編號不在計劃裡", "[Q9] 引的編號不在計劃裡" in block["乙"], block["乙"])
        check("動工前重述 S7 空的 → AI 定的、不印改了哪個選擇", "依據:沒有(AI 定的)" in block["丙"] and "改了這個選擇" not in block["丙"], block["丙"])
        check("動工前重述 S7 只寫文字 → AI 說原本就這樣,沒核對", "(AI 說原本就這樣,沒核對)" in block["丁"], block["丁"])
        check("動工前重述 S7 引 P1 與 S2 → 舊寫法那一節不再讀,兩個都講沒查,不說成 AI 補的", "[P1] 舊寫法,沒查" in block["戊"] and "[S2] 沒查" in block["戊"] and "AI 補的" not in block["戊"], block["戊"])
        j = _so_json(v)["decisions"]
        check("動工前重述 S7 --json 每筆有 basis 與 changed", [x["decisions"][0]["basis"] for x in j["ask"]][:2] == ["[Q1] 說配料帶標記", "[Q9] 說的"] and j["ask"][0]["decisions"][0]["changed"] == "不這樣會不帶標記", str(j["ask"])[:600])
        p = d / "governance/spec-decisions/P_計劃.before.json"
        doc = _j.loads(p.read_text(encoding="utf-8"))
        for r in doc["rows"]:
            r["basis"] = r["changed"] = ""
        p.write_text(_j.dumps(doc, ensure_ascii=False), encoding="utf-8")
        empty = run(v, "spec-origin", "P_計劃", expect_rc=0).stdout
        for r in doc["rows"]:
            del r["basis"], r["changed"]
        p.write_text(_j.dumps(doc, ensure_ascii=False), encoding="utf-8")
        old = run(v, "spec-origin", "P_計劃", expect_rc=0).stdout
        check("動工前重述 S8 整份沒有依據、跟沒有這兩欄的舊清單印得一字不差", empty == old and "依據" not in old and "都是 AI 補的" in old, old)
        _t, lid, _r = _sd_mat(v, "before")
        _sd_rec(d, v, lid, [{**_sd_row("己"), "basis": "Q1 與 S1、DS9 [P1](開頭的編號)", "changed": "會不帶"}])
        out = run(v, "spec-origin", "P_計劃", expect_rc=0).stdout
        check("動工前重述 S7 編號沒加方括號也照分類,夾在別的字裡的不算(實跑那位 AI 寫 Q3、S21)", "依據:Q1 與 S1、DS9 [P1](開頭的編號)([Q1] 人說的、[S1] 沒查、[P1] 舊寫法,沒查)" in out, out)
        _t, lid, _r = _sd_mat(v, "before")
        _sd_rec(d, v, lid, [{**_sd_row(f"檔{i}"), "basis": x, "changed": "不同"} for i, x in enumerate(("Q1Report.kt 也這樣", "既有的 S1Handler.cs", "Q1-report.ts 也這樣", "照 S1 儲存服務"))])
        out = run(v, "spec-origin", "P_計劃", expect_rc=0).stdout
        check("動工前重述 S7 檔名開頭像編號的(Kotlin、C#)不當成編號", out.count("(AI 說原本就這樣,沒核對)") == 4 and "[Q1] 人說的" not in out and "[S1]" not in out.split("沒講定的決定(", 1)[1], out)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_decisions_basis_mixed():
    """[動工前重述 S8] 動工前那份是舊格式(沒有依據欄)、寫完後那份有依據:沒人回答的舊題不印依據,也不說成 AI 定的;新題空的才印 AI 定的。
    判準來源:計劃〈AI 自己補的決定〉7;代碼審第 1 輪正確性席。應抓到的錯:沒這兩欄跟填空字串不分(舊題那條紅)。"""
    import json as _j
    import shutil
    d, v = _so_repo(_sd_rs_plan(), base={_SD_KT: _SD_KT_OLD}, new={_SD_KT: _SD_KT_NEW})
    try:
        _sd_rec(d, v, _sd_mat(v, "before")[1], [_sd_row("舊題")])
        p = d / "governance/spec-decisions/P_計劃.before.json"
        doc = _j.loads(p.read_text(encoding="utf-8"))
        del doc["rows"][0]["basis"], doc["rows"][0]["changed"]
        p.write_text(_j.dumps(doc, ensure_ascii=False), encoding="utf-8")
        _sd_rec(d, v, _sd_mat(v, "after")[1], [{**_sd_row("新題", file=_SD_KT), "basis": "[Q1]", "changed": "不帶"}, {**_sd_row("空題", file=_SD_KT), "basis": "", "changed": ""}])
        out = run(v, "spec-origin", "P_計劃", expect_rc=0).stdout
        old = out[out.find("舊題 →"):].split("\n     記回答", 1)[0]
        check("動工前重述 S8 舊格式的題不印依據", out.count("舊題 →") == 1 and "依據" not in old, out)
        check("動工前重述 S8 新格式留空的照印 AI 定的", out.count("依據:沒有(AI 定的)") == 1, out)
        j = _so_json(v)["decisions"]
        check("動工前重述 S8 --json 分得出沒問過(null)與留空(空字串)", j["unconfirmed"][0]["decisions"][0]["basis"] is None and [x["decisions"][0]["basis"] for x in j["ask"]] == ["[Q1]", ""], str(j)[:800])
        q = d / "governance/spec-decisions/P_計劃.after.json"
        new = _j.loads(q.read_text(encoding="utf-8"))
        del new["rows"][1]["basis"], new["rows"][1]["changed"]
        q.write_text(_j.dumps(new, ensure_ascii=False), encoding="utf-8")
        out = run(v, "spec-origin", "P_計劃", expect_rc=0).stdout
        check("動工前重述 S8 同一份裡當時沒問依據的另外數,不算寫不出", "寫得出依據的 1 個、寫不出的(AI 定的)0 個、當時沒問的 1 個" in out, out)
        doc["rows"][0].update(basis="[Q1] 配料帶標記", changed="不帶標記")
        p.write_text(_j.dumps(doc, ensure_ascii=False), encoding="utf-8")
        _sd_rec(d, v, _sd_mat(v, "after")[1], [{**_sd_row("空題", file=_SD_KT), "basis": "", "changed": ""}])
        out = run(v, "spec-origin", "P_計劃", expect_rc=0).stdout
        check("動工前重述 S7 標頭跟題目底下說的一致,不說都是 AI 補的", "寫得出依據的 0 個、寫不出的(AI 定的)1 個" in out and "都是 AI 補的" not in out, out)
        check("動工前重述 S7 舊題自己有依據、這份清單都沒有 → 舊題的依據照印", out.count("依據:沒有(AI 定的)") == 1 and out.count("依據:") == 2 and "依據:[Q1] 配料帶標記([Q1] 人說的)" in out[out.find("舊題 →"):], out)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_decisions_basis_langs():
    """[動工前重述 S9] 寫完後改的是 Kotlin 與 C# 的檔:各一筆帶依據都收下,位置是那兩支檔,依據照印。
    判準來源:計劃預期值表 S9;派工說明 4(Kotlin 與 C# 都要適用)。應抓到的錯:只認某一種副檔名(其中一筆沒收或位置錯)。"""
    import shutil
    cs = "api/Limit.cs"
    d, v = _so_repo(_sd_rs_plan(), base={_SD_KT: _SD_KT_OLD, cs: "public class Limit\n{\n    public int Max() => 50;\n}\n"}, new={_SD_KT: _SD_KT_NEW, cs: "public class Limit\n{\n    public int Max() => 70;\n}\n"})
    try:
        _t, lid, _r = _sd_mat(v, "after")
        rows = [{**_sd_row("名字是空的", file=_SD_KT, quote="if (name.isEmpty()) return \"\""), "basis": "既有的 Menu.kt 都先 trim", "changed": "不這樣會印空白"},
                {**_sd_row("上限", file=cs, quote="public int Max() => 70;"), "basis": "[Q1] 配料帶標記", "changed": "不這樣會維持 50"}]
        r = _sd_rec(d, v, lid, rows)
        got = _sd_doc(d, "after")["rows"]
        check("動工前重述 S9 Kotlin 與 C# 各一筆都收、位置對、引句對得上", "收下 2 筆" in r.stdout and [(x["at"], x["found"]) for x in got] == [(_SD_KT, True), (cs, True)], str(got))
        out = run(v, "spec-origin", "P_計劃", expect_rc=0).stdout
        check("動工前重述 S9 兩支檔的依據都印", "依據:既有的 Menu.kt 都先 trim(AI 說原本就這樣,沒核對)" in out and "依據:[Q1] 配料帶標記([Q1] 人說的)" in out, out)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_spec_decisions_dedup():
    """[直接列 S2、S7、S8] 有人回答過的題附進下一份材料;指到答過照這樣的不再問、逐條印;說過不要而現在還是這樣的在五題之前;指到沒問過的題號當沒填。
    判準來源:計劃預期值表 S2、S7、S8。翻紅釘:去掉的不印 → 紅;說不要的也去掉 → 紅;same_as 不查 → 00000000 那條紅。"""
    import shutil
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL, table="| S1 | 甲 | 印「※」 | 甲乙丙丁 |"), base={_SD_KT: _SD_KT_OLD}, new={_SD_KT: _SD_KT_NEW})
    try:
        vid = _so_json(v)["ask"][0]["id"]
        _t, lid, _r = _sd_mat(v, "before")
        _sd_rec(d, v, lid, [_sd_row(f"早{i}") for i in range(3)])
        yes, no, wait = [x["id"] for x in _sd_doc(d, "before")["rows"]]
        for a in ((yes, "--quote=照這樣就好", "--as-is"), (no, "--quote=不要,要印說明"), (vid, "--quote=標記就用這個", "--as-is")):
            run(v, "spec-origin", "P_計劃", "--answer", *a, expect_rc=0)
        t, lid, _r = _sd_mat(v, "after")
        asked, _sep, rest = t.split("\n## 已經問過的題\n\n", 1)[-1].partition("\n\n## 動工前問過、還沒有人回答的題\n")
        asked = asked.split("\n")
        check("直接列 S2 答過的三題各一行:題號、當時問的、回答", asked[2:] == [f"- {yes} 早0;當時的做法:顯示空白;人回答:照這樣(原話見 Q2)", f"- {no} 早1;當時的做法:顯示空白;人回答:不要這樣(原話見 Q3)", f"- {vid} 值是「※」;人回答:照這樣(原話見 Q4)", ""] and f"- {wait} 早2" in rest and t.count(wait) == 1, "\n".join(asked) + rest)
        check("直接列 S2 請它填題號,只在有這一節時才講", "same_as" in asked[0] and "same_as" not in t.split("## 已經問過的題")[0])
        w = {"file": _SD_KT, "quote": "return name.uppercase()"}
        rows = [_sd_row("晚0", same=yes, **w), _sd_row("晚1", same=no, **w), _sd_row("指錯的", same="d-00000000", **w), _sd_row("指到沒答過的", same=wait, **w), *(_sd_row(f"新{i}", **w) for i in range(5))]
        _sd_rec(d, v, lid, rows)
        row = {x["situation"]: x for x in _sd_doc(d, "after")["rows"]}
        check("直接列 S2 指到不在問過的題裡 → 當沒填,照收", [row[k]["same_as"] for k in ("晚0", "晚1", "指錯的", "指到沒答過的")] == [yes, no, None, wait], str(row)[:600])
        j, out = _so_json(v)["decisions"], run(v, "spec-origin", "P_計劃", expect_rc=0).stdout
        sit = lambda gs: [[x["situation"] for x in g["decisions"]] for g in gs]
        check("直接列 S7 答過照這樣的不再問、逐條印出題號與情況", sit(j["dropped"]) == [["晚0"]] and "去掉 1 題" in out and any(yes in ln and "晚0" in ln for ln in out.splitlines()) and "晚0" not in str([j["ask"], j["rest"], j["against"]]), out)
        check("直接列 S8 說過不要的自成一段、排在五題之前、不占名額", sit(j["against"]) == [["晚1"]] and 0 < out.find("人說過不要這樣,現在還是這樣(1 題") < out.find("先問人這 5 題") and sit(j["ask"]) == [["指錯的"], ["指到沒答過的"], ["新0"], ["新1"], ["新2"]] and sit(j["rest"]) == [["新3"], ["新4"]], f"{j}\n{out}")
        run(v, "spec-origin", "P_計劃", "--answer", row["晚1"]["id"], "--quote=想過了,照這樣", "--as-is", expect_rc=0)
        j = _so_json(v)["decisions"]
        check("直接列 S7 用這次的題號改口說照這樣 → 記在原本那題、以後面那筆為準", not j["against"] and sit(j["dropped"]) == [["晚0"], ["晚1"]] and f"答 {no} 照這樣" in (v / "Projects/P_計劃.md").read_text(encoding="utf-8"), str(j["dropped"]))
        t, lid, _r = _sd_mat(v, "after")
        check("直接列 S2 同一題答過兩次 → 只列後面那次", t.count(f"- {no} ") == 1 and f"- {no} 晚1;當時的做法:顯示空白;人回答:照這樣(原話見 Q5)" in t, t[-900:])
        _sd_rec(d, v, lid, [_sd_row("再列一次", same=no, **w), _sd_row("又一筆", same=no, **w)])
        j, out = _so_json(v)["decisions"], run(v, "spec-origin", "P_計劃", expect_rc=0).stdout
        check("直接列 S7 換了清單還是不再問;兩筆指到同一題算一題", sit(j["dropped"]) == [["再列一次", "又一筆"]] and not j["ask"] and "去掉 1 題" in out, str(j))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    d, v = _so_repo(_so_plan_text(quotes=_SO_Q, clauses=_SD_CL, table="| S1 | 甲 | 印「※」 | 甲乙丙丁 |"), base={_SD_KT: _SD_KT_OLD}, new={_SD_KT: _SD_KT_NEW})
    try:
        vid = _so_json(v)["ask"][0]["id"]
        run(v, "spec-origin", "P_計劃", "--answer", vid, "--quote=標記換一個", expect_rc=0)
        vals = lambda j: [x for k in ("ask", "rest") for g in j[k] for x in g["values"]]
        for same, want in ((None, ["※"]), (vid, [])):
            _t, lid, _r = _sd_mat(v, "after")
            _sd_rec(d, v, lid, [_sd_row("標記是哪個字", file=_SD_KT, quote="return name.uppercase()", same=same)])
            j = _so_json(v)["decisions"]
            check(f"直接列 S8 寫死的值答了不要:決定{'指到它 → 只在「說過不要」那段出現一次' if same else '沒指到它 → 照舊列在題目裡'}", vals(j) == want and len(j["against"]) == (1 if same else 0), str(j))
        run(v, "spec-origin", "P_計劃", "--answer", _sd_doc(d, "after")["rows"][0]["id"], "--quote=想過了,照這樣", "--as-is", expect_rc=0)
        _t, lid, _r = _sd_mat(v, "after")
        _sd_rec(d, v, lid, [_sd_row("別件事", file=_SD_KT, quote="return name.uppercase()")])      # 換一份沒指到它的清單,看那個值自己算不算人說過
        check("直接列 S8 用決定的題號改口照這樣 → 那個寫死的值跟著算人說過,不再問", vals(_so_json(v)["decisions"]) == [] and f"答 {vid} 照這樣「※」" in (v / "Projects/P_計劃.md").read_text(encoding="utf-8"), str(_so_json(v)["decisions"]))
    finally:
        shutil.rmtree(d, ignore_errors=True)
