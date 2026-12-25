# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_013_android_memstab:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


def t_lint_watch_google_maven():
    """google-maven: registry type — XML maven-metadata.xml; prerelease-in-<latest> 陷阱避開."""
    import importlib.util as U, json as J, os, tempfile
    from importlib.machinery import SourceFileLoader
    spec = U.spec_from_file_location("lm", GRAPHCTL, loader=SourceFileLoader("lm", GRAPHCTL))
    m = U.module_from_spec(spec); spec.loader.exec_module(m)

    agp_url = ("https://dl.google.com/dl/android/maven2/"
               "com/android/tools/build/gradle/maven-metadata.xml")
    only_pre_url = ("https://dl.google.com/dl/android/maven2/"
                    "com/example/only-pre/maven-metadata.xml")

    # Realistic AGP XML: <latest> is alpha (the known trap), stable max = 9.2.1
    agp_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<metadata>'
        '<versioning>'
        '<latest>9.4.0-alpha03</latest>'
        '<release>9.4.0-alpha03</release>'
        '<versions>'
        '<version>8.2.2</version>'
        '<version>9.0.0</version>'
        '<version>9.2.0</version>'
        '<version>9.2.1</version>'
        '<version>9.4.0-alpha03</version>'
        '<version>3.9</version>'
        '</versions>'
        '</versioning>'
        '</metadata>'
    )
    only_pre_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<metadata><versioning><latest>9.4.0-alpha03</latest>'
        '<versions><version>9.4.0-alpha03</version><version>9.3.0-beta01</version></versions>'
        '</versioning></metadata>'
    )

    fixture = {
        agp_url: agp_xml,
        only_pre_url: only_pre_xml,
        # missing_url not present → fetch None
    }
    fx_dir = tempfile.mkdtemp(prefix="gctl-gm-")
    fx = Path(fx_dir) / "fx.json"
    fx.write_text(J.dumps(fixture), encoding="utf-8")
    os.environ["LUMOS_LINT_WATCH_FIXTURE"] = str(fx)
    try:
        # 1. AGP: must NOT use <latest>=alpha03; stable numeric max = 9.2.1
        result = m._registry_latest("google-maven:com.android.tools.build:gradle")
        check("google-maven AGP stable max=9.2.1 (NOT alpha)",
              result == ("9.2.1", None), str(result))

        # 2. Only-prerelease XML → (None, "no stable version")
        result2 = m._registry_latest("google-maven:com.example:only-pre")
        check("google-maven only-prerelease → no stable version",
              result2 == (None, "no stable version"), str(result2))

        # 3. URL not in fixture (fetch returns None) → (None, "registry query failed: ...")
        latest3, reason3 = m._registry_latest("google-maven:com.example:missing")
        check("google-maven missing url → registry query failed",
              latest3 is None and reason3 is not None and "registry query failed" in reason3,
              f"{latest3},{reason3}")

        # 4. _http_get_text: returns XML string for known key, None for missing key
        text = m._http_get_text(agp_url)
        check("_http_get_text fixture returns XML string",
              isinstance(text, str) and "<metadata>" in text, repr(text)[:80])
        missing_text = m._http_get_text("https://dl.google.com/NOTHERE")
        check("_http_get_text missing key → None", missing_text is None, repr(missing_text))

    finally:
        os.environ.pop("LUMOS_LINT_WATCH_FIXTURE", None)
        import shutil; shutil.rmtree(fx_dir, ignore_errors=True)


def t_compose_parse():
    import importlib.util as U, json, tempfile
    from importlib.machinery import SourceFileLoader
    from pathlib import Path
    spec = U.spec_from_file_location("lm", GRAPHCTL, loader=SourceFileLoader("lm", GRAPHCTL))
    m = U.module_from_spec(spec); spec.loader.exec_module(m)
    d = Path(tempfile.mkdtemp(prefix="gctl-cm-"))
    md = d / "metrics"; rd = d / "reports"; md.mkdir(); rd.mkdir()
    (md / "app_release-module.json").write_text(json.dumps({
        "skippableComposables": 96, "restartableComposables": 229, "totalComposables": 233,
        "knownUnstableArguments": 100, "inferredUnstableClasses": 29}), encoding="utf-8")
    # csv: KdsScreen non-skippable(skippable=0,restartable=1); MainFeatureBtn skippable(1,1);
    #      ColZeroWidget non-skippable(0,1) — col-0 bare fun fixture
    (rd / "app_release-composables.csv").write_text(
        "package,name,composable,skippable,restartable,readonly,inline,isLambda,hasDefaults,defaultsGroup,groups,calls,\n"
        "com.citrus.KdsScreen,KdsScreen,1,0,1,0,0,0,0,0,2,15,\n"
        "com.citrus.MainFeatureBtn,MainFeatureBtn,1,1,1,0,0,0,0,0,1,1,\n"
        "com.citrus.GenScreen,GenScreen,1,0,1,0,0,0,0,0,1,1,\n"
        "com.citrus.ColZeroWidget,ColZeroWidget,1,0,1,0,0,0,0,0,1,1,\n", encoding="utf-8")
    # txt: KdsScreen 有 unstable viewModel;GenScreen 為泛型 fun GenScreen<T>(;含空行 default;裸 fun helper 無關鍵字;
    #      ColZeroWidget col-0 裸 fun 有 unstable param(M2 修正驗證)
    (rd / "app_release-composables.txt").write_text(
        'restartable scheme("[androidx.compose.ui.UiComposable]") fun KdsScreen(\n'
        '  unstable viewModel: CentralViewModel\n'
        '  stable askUpdate: Function0<Unit>\n'
        ')\n'
        'restartable skippable fun MainFeatureBtn(\n'
        '  stable status: String = @static {\n'
        '\n'                                # 空行(多行 default)不該斷區塊
        '  }\n'
        ')\n'
        'restartable fun GenScreen<T>(\n'   # 泛型
        '  unstable data: T\n'
        ')\n'
        'fun calculateYOffset(\n'           # 裸 fun 無關鍵字前綴(無 unstable)
        '  stable width: Int\n'
        '): Dp\n'
        'fun ColZeroWidget(\n'             # col-0 裸 fun WITH unstable(M2 核心案例)
        '  unstable data: Foo\n'
        ')\n', encoding="utf-8")
    # module
    mod = m._compose_read_module(str(md), "app_release")
    check("module skippable", mod["skippableComposables"] == 96, str(mod))
    check("module missing→None", m._compose_read_module(str(md), "nope") is None, "")
    # module corrupt JSON → None (M3: parse-error branch)
    (md / "app_release-corrupt.json").write_text("{not json", encoding="utf-8")
    check("module corrupt JSON→None", m._compose_read_module(str(md), "app_release-corrupt") is None, "")
    # composables
    non_sk, fqn2name, umap = m._compose_read_composables(str(rd), "app_release")
    check("non_skippable = KdsScreen+GenScreen+ColZeroWidget(FQN)",
          non_sk == {"com.citrus.KdsScreen", "com.citrus.GenScreen", "com.citrus.ColZeroWidget"}, str(non_sk))
    check("fqn2name", fqn2name["com.citrus.KdsScreen"] == "KdsScreen", str(fqn2name))
    check("unstable KdsScreen", umap.get("KdsScreen") == ["viewModel: CentralViewModel"], str(umap.get("KdsScreen")))
    check("unstable GenScreen(泛型名剝<T>)", umap.get("GenScreen") == ["data: T"], str(umap.get("GenScreen")))
    check("MainFeatureBtn 空行不斷→無 unstable", umap.get("MainFeatureBtn", []) == [], str(umap.get("MainFeatureBtn")))
    check("col-0 fun ColZeroWidget unstable captured(M2)",
          umap.get("ColZeroWidget") == ["data: Foo"], str(umap.get("ColZeroWidget")))
    # csv missing → early-return empty (M1)
    import tempfile as _tf
    empty_rd = Path(_tf.mkdtemp(prefix="gctl-cm-nocsv-"))
    (empty_rd / "x-composables.txt").write_text("fun Orphan(\n  unstable x: Y\n)\n", encoding="utf-8")
    ns2, fn2, um2 = m._compose_read_composables(str(empty_rd), "x")
    check("csv missing→early-return (set(),{},{})", (ns2, fn2, um2) == (set(), {}, {}),
          f"ns2={ns2} fn2={fn2} um2={um2}")


def t_compose_diff():
    import importlib.util as U
    from importlib.machinery import SourceFileLoader
    spec = U.spec_from_file_location("lm", GRAPHCTL, loader=SourceFileLoader("lm", GRAPHCTL))
    m = U.module_from_spec(spec); spec.loader.exec_module(m)
    baseline = {"aggregate": {"skippableComposables": 96, "restartableComposables": 229,
                              "totalComposables": 233, "knownUnstableArguments": 100, "inferredUnstableClasses": 29},
                "non_skippable": ["com.citrus.KdsScreen"]}
    cur_agg = {"skippableComposables": 96, "restartableComposables": 230, "totalComposables": 234,
               "knownUnstableArguments": 108, "inferredUnstableClasses": 29}
    cur_non = {"com.citrus.KdsScreen", "com.citrus.NewScreen"}   # NewScreen 新增
    fqn2name = {"com.citrus.NewScreen": "NewScreen", "com.citrus.KdsScreen": "KdsScreen"}
    umap = {"NewScreen": ["vm: CentralViewModel"]}
    regs = m._compose_diff("app", baseline, cur_agg, cur_non, fqn2name, umap)
    kinds = [(r["kind"], r.get("name") or r.get("metric")) for r in regs]
    check("new_non_skippable NewScreen",
          ("new_non_skippable", "com.citrus.NewScreen") in kinds, str(kinds))
    nn = [r for r in regs if r["kind"]=="new_non_skippable"][0]
    check("unstable_params 附上", nn["unstable_params"] == ["vm: CentralViewModel"], str(nn))
    check("knownUnstableArguments 上升報", ("aggregate", "knownUnstableArguments") in kinds, str(kinds))
    check("inferredUnstableClasses 未升→不報",
          ("aggregate", "inferredUnstableClasses") not in kinds, str(kinds))
    # skippable_ratio: baseline 96/233=.412, current 96/234=.410 → 差 .002 < EPS(.01) → 不報
    check("ratio 微幅<EPS 不報", ("aggregate", "skippable_ratio") not in kinds, str(kinds))
    # ratio 大跌:current skippable=80/234=.342 vs .412 差 .07>EPS → 報
    regs2 = m._compose_diff("app", baseline, dict(cur_agg, skippableComposables=80), cur_non, fqn2name, umap)
    check("ratio 大跌>EPS 報", any(r["kind"]=="aggregate" and r.get("metric")=="skippable_ratio" for r in regs2), str(regs2))
    # 移除的 composable 不報:baseline 有 X 現況無 → 無 regression
    regs3 = m._compose_diff("app", {"aggregate": baseline["aggregate"], "non_skippable": ["com.citrus.KdsScreen","com.citrus.Gone"]},
                            cur_agg, {"com.citrus.KdsScreen"}, {}, {})
    check("移除不報", not any(r["kind"]=="new_non_skippable" for r in regs3), str(regs3))


def t_compose_metrics_cli():
    import subprocess as sp, json, tempfile
    from pathlib import Path
    root = Path(tempfile.mkdtemp(prefix="gctl-cmcli-"))
    (root/".lumos").mkdir()
    md = root/"app"/"m"; rd = root/"app"/"r"; md.mkdir(parents=True); rd.mkdir(parents=True)
    (root/".lumos"/"compose-metrics.json").write_text(json.dumps(
        {"modules":[{"name":"app","metrics_dir":"app/m","reports_dir":"app/r"}]}), encoding="utf-8")
    def write_metrics(skippable, non_sk_rows):
        (md/"app_release-module.json").write_text(json.dumps(
            {"skippableComposables":skippable,"restartableComposables":10,"totalComposables":20,
             "knownUnstableArguments":5,"inferredUnstableClasses":2}), encoding="utf-8")
        rows = "package,name,composable,skippable,restartable,readonly,inline,isLambda,hasDefaults,defaultsGroup,groups,calls,\n"
        for fqn,name in non_sk_rows:
            rows += f"{fqn},{name},1,0,1,0,0,0,0,0,1,1,\n"
        (rd/"app_release-composables.csv").write_text(rows, encoding="utf-8")
        (rd/"app_release-composables.txt").write_text("", encoding="utf-8")
    write_metrics(10, [("com.a.Foo","Foo")])
    # baseline 缺 → baseline_missing、rc 0、無 regressions
    r0 = sp.run([sys.executable,GRAPHCTL,"compose-metrics","--repo",str(root),"--json"],capture_output=True,text=True)
    d0 = json.loads(r0.stdout)
    check("baseline_missing", r0.returncode==0 and d0["baseline_missing"] is True and d0["regressions"]==[], r0.stdout)
    # --update-baseline 立基準
    ru = sp.run([sys.executable,GRAPHCTL,"compose-metrics","--repo",str(root),"--update-baseline"],capture_output=True,text=True)
    check("update-baseline rc0", ru.returncode==0 and (root/".lumos"/"compose-baseline.json").exists(), ru.stderr)
    # 新增 non_skippable Bar → 報 new_non_skippable
    write_metrics(10, [("com.a.Foo","Foo"),("com.a.Bar","Bar")])
    r1 = sp.run([sys.executable,GRAPHCTL,"compose-metrics","--repo",str(root),"--json"],capture_output=True,text=True)
    d1 = json.loads(r1.stdout)
    names = [x.get("name") for x in d1["regressions"] if x["kind"]=="new_non_skippable"]
    check("new_non_skippable Bar", r1.returncode==0 and "com.a.Bar" in names, r1.stdout)
    check("checked_modules 1", d1["checked_modules"]==1, str(d1))
    # Fix #2: --update-baseline 當 0 模組解析時不能覆寫 baseline
    root2 = Path(tempfile.mkdtemp(prefix="gctl-cmcli-noparse-"))
    (root2/".lumos").mkdir()
    md2 = root2/"app"/"m"; rd2 = root2/"app"/"r"; md2.mkdir(parents=True); rd2.mkdir(parents=True)
    (root2/".lumos"/"compose-metrics.json").write_text(json.dumps(
        {"modules":[{"name":"app","metrics_dir":"app/m","reports_dir":"app/r"}]}), encoding="utf-8")
    sentinel = '{"sentinel":true}'
    (root2/".lumos"/"compose-baseline.json").write_text(sentinel, encoding="utf-8")
    # no metrics files → all modules fail to parse → parsed list is empty
    ru2 = sp.run([sys.executable,GRAPHCTL,"compose-metrics","--repo",str(root2),"--update-baseline"],capture_output=True,text=True)
    after = (root2/".lumos"/"compose-baseline.json").read_text(encoding="utf-8")
    check("0-parse baseline not overwritten", ru2.returncode==0 and after==sentinel, f"stdout={ru2.stdout!r} file={after!r}")
    # Fix #1: corrupt baseline → baseline_unreadable=True, baseline_missing=False, rc 0, file intact
    root3 = Path(tempfile.mkdtemp(prefix="gctl-cmcli-corrupt-"))
    (root3/".lumos").mkdir()
    md3 = root3/"app"/"m"; rd3 = root3/"app"/"r"; md3.mkdir(parents=True); rd3.mkdir(parents=True)
    (root3/".lumos"/"compose-metrics.json").write_text(json.dumps(
        {"modules":[{"name":"app","metrics_dir":"app/m","reports_dir":"app/r"}]}), encoding="utf-8")
    corrupt_content = b"not valid json!!!"
    (root3/".lumos"/"compose-baseline.json").write_bytes(corrupt_content)
    write_metrics_into = lambda md_,rd_,sk,rows: (
        (md_/("app_release-module.json")).write_text(json.dumps(
            {"skippableComposables":sk,"restartableComposables":10,"totalComposables":20,
             "knownUnstableArguments":5,"inferredUnstableClasses":2}), encoding="utf-8"),
        (rd_/("app_release-composables.csv")).write_text(
            "package,name,composable,skippable,restartable,readonly,inline,isLambda,hasDefaults,defaultsGroup,groups,calls,\n", encoding="utf-8"),
        (rd_/("app_release-composables.txt")).write_text("", encoding="utf-8"),
    )
    write_metrics_into(md3, rd3, 10, [])
    rc3 = sp.run([sys.executable,GRAPHCTL,"compose-metrics","--repo",str(root3),"--json"],capture_output=True,text=True)
    d3 = json.loads(rc3.stdout)
    after3 = (root3/".lumos"/"compose-baseline.json").read_bytes()
    check("corrupt-baseline rc0", rc3.returncode==0, f"rc={rc3.returncode} stderr={rc3.stderr!r}")
    check("corrupt-baseline unreadable true", d3.get("baseline_unreadable") is True, str(d3))
    check("corrupt-baseline missing false", d3.get("baseline_missing") is not True, str(d3))
    check("corrupt-baseline regressions empty", d3.get("regressions")==[], str(d3))
    check("corrupt-baseline file intact", after3==corrupt_content, f"file changed: {after3!r}")
    # 壞宣告 → rc 2
    (root/".lumos"/"compose-metrics.json").write_text('[]', encoding="utf-8")
    r2 = sp.run([sys.executable,GRAPHCTL,"compose-metrics","--repo",str(root),"--json"],capture_output=True,text=True)
    check("壞宣告 rc2", r2.returncode==2, f"rc={r2.returncode}")


def t_compose_metrics_audit():
    import subprocess as sp, json, tempfile
    from pathlib import Path
    root = Path(tempfile.mkdtemp(prefix="gctl-cmaudit-"))
    (root/".lumos").mkdir()
    md = root/"app"/"m"; rd = root/"app"/"r"; md.mkdir(parents=True); rd.mkdir(parents=True)
    (root/".lumos"/"compose-metrics.json").write_text(json.dumps(
        {"modules":[{"name":"app","metrics_dir":"app/m","reports_dir":"app/r"}]}), encoding="utf-8")
    (md/"app_release-module.json").write_text(json.dumps(
        {"skippableComposables":8,"restartableComposables":10,"totalComposables":20,
         "knownUnstableArguments":5,"inferredUnstableClasses":2}), encoding="utf-8")
    (rd/"app_release-composables.csv").write_text(
        "package,name,composable,skippable,restartable,readonly,inline,isLambda,hasDefaults,defaultsGroup,groups,calls,\n"
        "com.a.Foo,Foo,1,0,1,0,0,0,0,0,1,1,\n"
        "com.a.Bar,Bar,1,0,1,0,0,0,0,0,1,1,\n"
        "com.a.Ok,Ok,1,1,1,0,0,0,0,0,1,1,\n", encoding="utf-8")
    (rd/"app_release-composables.txt").write_text(
        "restartable fun Foo(\n  unstable vm: Baz\n)\nrestartable skippable fun Ok()\n", encoding="utf-8")
    # audit: 無視 baseline(不存在也照列)→ inventory 含全部 non-skippable(Foo+Bar,不含 Ok)
    r = sp.run([sys.executable,GRAPHCTL,"compose-metrics","--repo",str(root),"--audit","--json"],
               capture_output=True,text=True)
    check("audit rc0", r.returncode==0, r.stderr)
    d = json.loads(r.stdout)
    names = sorted(x["name"] for x in d["inventory"])
    check("audit inventory = 全部 non-skippable(無視 baseline)", names==["com.a.Bar","com.a.Foo"], str(names))
    foo = [x for x in d["inventory"] if x["name"]=="com.a.Foo"][0]
    check("audit unstable_params 附上", foo["unstable_params"]==["vm: Baz"], str(foo))
    check("audit aggregate", d["aggregate"]["app"]["skippableComposables"]==8, str(d.get("aggregate")))
    check("audit checked_modules/failed 欄位", d["checked_modules"]==1 and d["failed"]==[], str(d))
    # 缺 config + --audit → audit 形狀(有 inventory 鍵,非 delta 形狀)
    root2 = Path(tempfile.mkdtemp(prefix="gctl-cmaudit2-"))
    ra = sp.run([sys.executable,GRAPHCTL,"compose-metrics","--repo",str(root2),"--audit","--json"],
                capture_output=True,text=True)
    da = json.loads(ra.stdout)
    check("缺config+audit → audit 形狀(inventory 鍵)", ra.returncode==0 and "inventory" in da and "regressions" not in da, ra.stdout)


def _macrobench_mod():
    return _load_lumos_inproc()   # 只讀不改模組狀態,共用快取單例即可


_MB_CFG = {"tolerance_pct": 10.0, "abs_tolerance": 1.0, "higher_is_better": [], "ignore_metrics": ["frameCount"]}
_MB_DEV = {"model": "Pixel Tablet", "fingerprint": "google/tangorpro/tangorpro:14/X/1:user/release-keys"}


def _mb_entry(metrics=None, sampled=None, device=None):
    return {"device": dict(device or _MB_DEV), "metrics": metrics or {}, "sampled": sampled or {}}


def t_macrobench_regression_needs_both():
    """啟動類指標(有 median/min/max)要同時過兩道才算退步:中位數慢超過容差,而且比基準最大值還慢。
    預期值手算:基準中位數 1000、容差 10% → 門檻 1100。"""
    m = _macrobench_mod()
    k = "pkg.StartupBenchmark#coldStartup"
    base = {k: _mb_entry(metrics={"timeToInitialDisplayMs": {"median": 1000.0, "minimum": 950.0, "maximum": 1050.0}})}
    def run(cur_median, base_entries=base):
        cur = {k: _mb_entry(metrics={"timeToInitialDisplayMs": {"median": cur_median, "minimum": cur_median, "maximum": cur_median}})}
        return m._macrobench_compare(base_entries, cur, _MB_CFG)
    r = run(1120.0)
    regs = r["regressions"]
    check("1120 > 1100 且 > 最大值 1050 → 退步", len(regs) == 1 and regs[0]["metric"] == "timeToInitialDisplayMs", str(r))
    check("退步附基準值與現值", regs and regs[0]["baseline"] == 1000.0 and regs[0]["current"] == 1120.0, str(regs))
    check("變快 900 → 不算", run(900.0)["regressions"] == [], str(run(900.0)))


def t_macrobench_single_gate_not_enough():
    """只過其中一道不算退步。手算:基準中位數 1000、容差 10% → 門檻 1100。"""
    m = _macrobench_mod()
    k = "pkg.StartupBenchmark#coldStartup"
    def run(cur_median, lo, hi):
        b = {k: _mb_entry(metrics={"timeToInitialDisplayMs": {"median": 1000.0, "minimum": lo, "maximum": hi}})}
        c = {k: _mb_entry(metrics={"timeToInitialDisplayMs": {"median": cur_median, "minimum": cur_median, "maximum": cur_median}})}
        return m._macrobench_compare(b, c, _MB_CFG)["regressions"]
    check("前置:1120 對窄基準(最大 1050)是退步", len(run(1120.0, 950.0, 1050.0)) == 1, "")
    check("1080 超出最大值 1050 但沒過容差 1100 → 不算", run(1080.0, 950.0, 1050.0) == [], "")
    check("1200 過容差但仍在基準浮動範圍(最大 1300)內 → 不算", run(1200.0, 800.0, 1300.0) == [], "")


def t_macrobench_device_mismatch_skips():
    """換了裝置(型號或系統指紋不同)整項不比,只列出來。對照組:同裝置同數字一定是退步,證明情境成立。"""
    m = _macrobench_mod()
    k = "pkg.StartupBenchmark#coldStartup"
    base = {k: _mb_entry(metrics={"timeToInitialDisplayMs": {"median": 1000.0, "minimum": 950.0, "maximum": 1050.0}})}
    slow = {"timeToInitialDisplayMs": {"median": 3000.0, "minimum": 3000.0, "maximum": 3000.0}}
    same = m._macrobench_compare(base, {k: _mb_entry(metrics=slow)}, _MB_CFG)
    check("前置:同裝置慢三倍 → 退步", len(same["regressions"]) == 1, str(same))
    other_fp = dict(_MB_DEV, fingerprint="google/tangorpro/tangorpro:15/Y/2:user/release-keys")
    r = m._macrobench_compare(base, {k: _mb_entry(metrics=slow, device=other_fp)}, _MB_CFG)
    check("指紋不同 → 不比、不報退步", r["regressions"] == [], str(r))
    check("指紋不同 → 列在 device_changed", [d["key"] for d in r["device_changed"]] == [k], str(r))
    other_model = dict(_MB_DEV, model="SM-T220")
    r2 = m._macrobench_compare(base, {k: _mb_entry(metrics=slow, device=other_model)}, _MB_CFG)
    check("型號不同 → 列在 device_changed", r2["regressions"] == [] and len(r2["device_changed"]) == 1, str(r2))


def t_macrobench_higher_is_better():
    """設定為越大越好的指標反過來判:變小才是退步。對照組:同一組數字放在越小越好時,判斷要相反。"""
    m = _macrobench_mod()
    k = "pkg.X#y"
    base = {k: _mb_entry(metrics={"opsPerSec": {"median": 100.0, "minimum": 95.0, "maximum": 105.0}})}
    hib = dict(_MB_CFG, higher_is_better=["opsPerSec"])
    def cur(v):
        return {k: _mb_entry(metrics={"opsPerSec": {"median": v, "minimum": v, "maximum": v}})}
    check("越大越好:85(< 90 且 < 最小 95)→ 退步", len(m._macrobench_compare(base, cur(85.0), hib)["regressions"]) == 1, "")
    check("越大越好:120 → 不算", m._macrobench_compare(base, cur(120.0), hib)["regressions"] == [], "")
    check("對照:越小越好時 120 → 退步", len(m._macrobench_compare(base, cur(120.0), _MB_CFG)["regressions"]) == 1, "")
    check("對照:越小越好時 85 → 不算", m._macrobench_compare(base, cur(85.0), _MB_CFG)["regressions"] == [], "")


def t_macrobench_nonpositive_baseline():
    """基準是負數或零時不除以零、方向不反。每幀超時(frameOverrunMs)負的代表準時。
    手算:基準 P50 -10、容差 10% → 允許慢 1ms;基準 0 → 用絕對容差 1ms。"""
    m = _macrobench_mod()
    k = "pkg.Scroll#scroll"
    def cmp(base_p50, cur_p50, metric="frameOverrunMs"):
        b = {k: _mb_entry(sampled={metric: {"P50": base_p50, "P90": -50.0, "P95": -40.0, "P99": -30.0}})}
        c = {k: _mb_entry(sampled={metric: {"P50": cur_p50, "P90": -50.0, "P95": -40.0, "P99": -30.0}})}
        return [x for x in m._macrobench_compare(b, c, _MB_CFG)["regressions"] if x["stat"] == "P50"]
    check("-10 → -12 是變快 → 不算", cmp(-10.0, -12.0) == [], str(cmp(-10.0, -12.0)))
    check("-10 → -9.5 慢 0.5 < 1 → 不算", cmp(-10.0, -9.5) == [], str(cmp(-10.0, -9.5)))
    check("-10 → -8.5 慢 1.5 > 1 → 退步", len(cmp(-10.0, -8.5)) == 1, str(cmp(-10.0, -8.5)))
    check("基準 0 → 0.5 未過絕對容差 1 → 不算", cmp(0.0, 0.5, "frameDurationCpuMs") == [], "")
    check("基準 0 → 1.5 過絕對容差 → 退步", len(cmp(0.0, 1.5, "frameDurationCpuMs")) == 1, "")
    # 上面的 -10 剛好讓 10%×|基準| 等於絕對容差 1,分不出「負數用比例」與「負數誤用絕對容差」;下面兩組才分得出
    check("-100 → -95 慢 5 < 10%×100 → 不算", cmp(-100.0, -95.0) == [], str(cmp(-100.0, -95.0)))
    check("-100 → -85 慢 15 > 10%×100 → 退步", len(cmp(-100.0, -85.0)) == 1, str(cmp(-100.0, -85.0)))
    # 容差有下限:取「基準的 10%」與絕對容差兩者較大的那個(2026-10-23 實機:接近 0 的指標只靠比例會被正常抖動誤報)
    check("-0.5 → -0.2 慢 0.3 未過下限 1 → 不算", cmp(-0.5, -0.2) == [], str(cmp(-0.5, -0.2)))
    check("5 → 5.8 慢 0.8:比例只允許 0.5,但下限 1 → 不算", cmp(5.0, 5.8, "frameDurationCpuMs") == [], str(cmp(5.0, 5.8, "frameDurationCpuMs")))
    check("5 → 6.2 慢 1.2 > 下限 1 → 退步", len(cmp(5.0, 6.2, "frameDurationCpuMs")) == 1, str(cmp(5.0, 6.2, "frameDurationCpuMs")))
    cfg = dict(_MB_CFG, abs_tolerance=0.3)
    b0 = {k: _mb_entry(sampled={"frameDurationCpuMs": {"P50": 0.0, "P90": 5.0}})}
    c0 = {k: _mb_entry(sampled={"frameDurationCpuMs": {"P50": 0.5, "P90": 5.0}})}
    got = [x["stat"] for x in m._macrobench_compare(b0, c0, cfg)["regressions"]]
    check("基準 0、自訂絕對容差 0.3 → 0.5 算退步", got == ["P50"], str(got))
    b5 = {k: _mb_entry(sampled={"frameDurationCpuMs": {"P50": 5.0, "P90": 9.0}})}
    c5 = {k: _mb_entry(sampled={"frameDurationCpuMs": {"P50": 5.8, "P90": 9.0}})}
    got = [x["stat"] for x in m._macrobench_compare(b5, c5, cfg)["regressions"]]
    check("自訂下限 0.3:5 → 5.8 慢 0.8 > 比例 0.5 → 退步", got == ["P50"], str(got))


def t_macrobench_sampled_percentiles():
    """滑動類指標只有百分位:P50、P90 過容差算退步;P99 太吵只列出。手算:P90 基準 20 → 門檻 22。"""
    m = _macrobench_mod()
    k = "pkg.Scroll#scroll"
    base = {k: _mb_entry(sampled={"frameDurationCpuMs": {"P50": 10.0, "P90": 20.0, "P95": 30.0, "P99": 40.0}})}
    def cur(p50, p90, p99):
        return {k: _mb_entry(sampled={"frameDurationCpuMs": {"P50": p50, "P90": p90, "P95": 30.0, "P99": p99}})}
    r = m._macrobench_compare(base, cur(10.0, 20.0, 60.0), _MB_CFG)
    check("只有 P99 變慢 → 不算退步", r["regressions"] == [], str(r))
    check("只有 P99 變慢 → 列在 listed", [(x["stat"], x["current"]) for x in r["listed"]] == [("P99", 60.0)], str(r))
    r2 = m._macrobench_compare(base, cur(10.0, 23.0, 40.0), _MB_CFG)
    check("P90 23 > 22 → 退步", [(x["metric"], x["stat"]) for x in r2["regressions"]] == [("frameDurationCpuMs", "P90")], str(r2))
    r3 = m._macrobench_compare(base, cur(10.5, 20.0, 40.0), _MB_CFG)
    check("P50 10.5 < 11 → 不算", r3["regressions"] == [], str(r3))
    r4 = m._macrobench_compare(base, cur(11.5, 20.0, 40.0), _MB_CFG)
    check("P50 11.5 > 11 → 退步", [x["stat"] for x in r4["regressions"]] == ["P50"], str(r4))


def t_macrobench_overrun_crosses_zero():
    """每幀超時 P90 從不大於 0 變成大於 0(開始掉幀)不看差幅就算退步。
    選基準 0 → 0.5:差幅 0.5 沒過絕對容差 1,所以只有「跨零」這條會讓它成立。"""
    m = _macrobench_mod()
    k = "pkg.Scroll#scroll"
    def cmp(metric, base_p90, cur_p90):
        b = {k: _mb_entry(sampled={metric: {"P50": -20.0, "P90": base_p90, "P95": 5.0, "P99": 9.0}})}
        c = {k: _mb_entry(sampled={metric: {"P50": -20.0, "P90": cur_p90, "P95": 5.0, "P99": 9.0}})}
        return [x for x in m._macrobench_compare(b, c, _MB_CFG)["regressions"] if x["stat"] == "P90"]
    check("frameOverrunMs P90 0 → 0.5 跨零 → 退步", len(cmp("frameOverrunMs", 0.0, 0.5)) == 1, str(cmp("frameOverrunMs", 0.0, 0.5)))
    check("對照:別的指標 0 → 0.5 → 不算", cmp("frameDurationCpuMs", 0.0, 0.5) == [], "")
    check("frameOverrunMs P90 0.2 → 0.21 本來就正的、差 0.01 沒過容差 0.02 → 不算", cmp("frameOverrunMs", 0.2, 0.21) == [], "")


def _mb_result_json(benchmarks, model="Pixel Tablet", fingerprint="fp-1"):
    """照 2026-10-21 KDS 實跑結果檔的形狀造假檔(只放讀取器會用到的欄位)。"""
    import json
    return json.dumps({"context": {"build": {"brand": "google", "device": "d", "fingerprint": fingerprint,
                                             "model": model, "version": {"sdk": 34}}},
                       "benchmarks": benchmarks})


def _mb_startup(cls, median, lo, hi):
    return {"name": "coldStartup", "params": {}, "className": cls,
            "metrics": {"timeToInitialDisplayMs": {"minimum": lo, "maximum": hi, "median": median, "runs": [median]}},
            "sampledMetrics": {}}


def _mb_run(root, *args):
    import subprocess as sp
    return sp.run([sys.executable, GRAPHCTL, "macrobench", "--repo", str(root), *args], capture_output=True, text=True)


def t_macrobench_reads_real_kds_file():
    """拿 2026-10-21 Citrus_KDS 在模擬器上真跑出來的結果檔:檔名裡套件名的點變底線、放在子目錄。
    預期值是當天直接從該檔讀出來的數字(不是用讀取器算的)。"""
    import json, shutil, tempfile
    real = Path(GRAPHCTL).resolve().parent.parent / "governance" / "research" / "macrobench" / "2026-10-21-kds-emulator-benchmarkData.json"
    check("前置:真結果檔在 repo 裡", real.exists(), str(real))
    if not real.exists():
        return
    with tempfile.TemporaryDirectory(prefix="gctl-mbreal-") as td:
        root = Path(td)
        (root / ".lumos").mkdir()
        out = root / "app-bench" / "build" / "outputs" / "connected" / "emu"
        out.mkdir(parents=True)
        shutil.copy(real, out / "com_citrus_citruskds_macrobenchmark-benchmarkData.json")
        (root / ".lumos" / "macrobench.json").write_text(json.dumps({"results_dirs": ["app-bench/build/outputs"]}), encoding="utf-8")
        ru = _mb_run(root, "--update-baseline")
        check("真檔 update-baseline rc0", ru.returncode == 0, ru.stdout + ru.stderr)
        bp = root / ".lumos" / "macrobench-baseline.json"
        check("真檔 update-baseline 有寫出基準檔", bp.exists(), ru.stdout)
        bl = json.loads(bp.read_text(encoding="utf-8")).get("entries", {}) if bp.exists() else {}
        st = bl.get("com.citrus.citruskds.macrobenchmark.StartupBenchmark#coldStartup", {})
        check("啟動中位數照真檔", st.get("metrics", {}).get("timeToInitialDisplayMs", {}).get("median") == 2188.0938340000002, str(st)[:300])
        sc = bl.get("com.citrus.citruskds.macrobenchmark.OrderScrollBenchmark#scrollMainOrders", {})
        check("每幀超時 P90 照真檔", sc.get("sampled", {}).get("frameOverrunMs", {}).get("P90") == 213.84345389999996, str(sc)[:300])
        check("裝置型號照真檔", st.get("device", {}).get("model") == "sdk_gphone64_arm64", str(st.get("device")))
        r = _mb_run(root, "--json")
        d = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
        check("同一份檔跟自己比 → 0 退步、2 項都比到", r.returncode == 0 and d.get("regressions") == [] and d.get("checked") == 2, r.stdout[:400])


def t_macrobench_update_baseline_skips_failed():
    """--update-baseline 只用解析成功的檔;壞檔不能把既有基準清掉。全部壞掉時基準檔一個位元組都不動。"""
    import json, tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-mbupd-") as td:
        root = Path(td)
        (root / ".lumos").mkdir()
        res = root / "out"
        res.mkdir()
        (root / ".lumos" / "macrobench.json").write_text(json.dumps({"results_dirs": ["out"]}), encoding="utf-8")
        old = {"version": 1, "entries": {"pkg.Old#kept": {"device": {"model": "m", "fingerprint": "f"},
                                                           "metrics": {"timeToInitialDisplayMs": {"median": 1.0, "minimum": 1.0, "maximum": 1.0}},
                                                           "sampled": {}}}}
        bpath = root / ".lumos" / "macrobench-baseline.json"
        bpath.write_text(json.dumps(old), encoding="utf-8")
        (res / "a-benchmarkData.json").write_text(_mb_result_json([_mb_startup("pkg.New", 500.0, 480.0, 520.0)]), encoding="utf-8")
        (res / "b-benchmarkData.json").write_text("{ not json", encoding="utf-8")
        ru = _mb_run(root, "--update-baseline")
        check("部分壞檔 update rc0", ru.returncode == 0, ru.stdout + ru.stderr)
        entries = json.loads(bpath.read_text(encoding="utf-8")).get("entries", {})
        check("新檔的項目寫進基準", entries.get("pkg.New#coldStartup", {}).get("metrics", {}).get("timeToInitialDisplayMs", {}).get("median") == 500.0, str(entries))
        check("既有項目沒被清掉", "pkg.Old#kept" in entries, str(entries))
        check("壞檔有說出來", "b-benchmarkData.json" in ru.stdout, ru.stdout)
        (res / "a-benchmarkData.json").write_text("[]", encoding="utf-8")
        before = bpath.read_bytes()
        ru2 = _mb_run(root, "--update-baseline")
        check("全部壞掉 → rc0 且基準檔不動", ru2.returncode == 0 and bpath.read_bytes() == before, ru2.stdout)


def t_macrobench_exit_codes():
    """設定檔壞掉回 2;沒接(沒設定檔)與有退步都回 0(只提醒,不擋)。"""
    import json, tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-mbrc-") as td:
        root = Path(td)
        r0 = _mb_run(root, "--json")
        d0 = json.loads(r0.stdout) if r0.stdout.strip().startswith("{") else {}
        check("沒設定檔 → rc0", r0.returncode == 0 and d0.get("regressions") == [], r0.stdout + r0.stderr)
        (root / ".lumos").mkdir()
        cfg = root / ".lumos" / "macrobench.json"
        for bad, why in (("[]", "最外層陣列"), ("{", "JSON 壞掉"), ('{"tolerance_pct": 10}', "缺 results_dirs"),
                         ('{"results_dirs": "out"}', "results_dirs 不是陣列"),
                         ('{"results_dirs": ["out"], "tolerance_pct": "ten"}', "容差不是數字"),
                         ('{"results_dirs": ["out"], "tolerance_pct": 0}', "容差不是正數")):
            cfg.write_text(bad, encoding="utf-8")
            r = _mb_run(root, "--json")
            check(f"壞設定({why}) → rc2 且說哪裡壞", r.returncode == 2 and "macrobench.json" in r.stderr, f"rc={r.returncode} err={r.stderr!r}")
        res = root / "out"
        res.mkdir()
        cfg.write_text(json.dumps({"results_dirs": ["out"]}), encoding="utf-8")
        f = res / "x-benchmarkData.json"
        f.write_text(_mb_result_json([_mb_startup("pkg.S", 1000.0, 950.0, 1050.0)]), encoding="utf-8")
        _mb_run(root, "--update-baseline")
        f.write_text(_mb_result_json([_mb_startup("pkg.S", 2000.0, 1900.0, 2100.0)]), encoding="utf-8")
        r = _mb_run(root, "--json")
        d = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
        check("有退步 → rc0 且列出", r.returncode == 0 and len(d.get("regressions", [])) == 1, r.stdout)
        rt = _mb_run(root)
        check("文字輸出有寫退步的情境名", rt.returncode == 0 and "pkg.S#coldStartup" in rt.stdout, rt.stdout)


def t_macrobench_real_tablet_lab():
    """2026-10-23 實機(SM-X710、Android 16、benchmark-macro 1.4.1)跑小專案三次:正常、注入變慢(啟動多 300ms、
    每列多 8ms)、正常重跑。以正常那次當基準:變慢那次要剛好報出四項,正常重跑那次要一項都不報。
    預期值照三次實跑印出的數字手算(容差 = max(10%×|基準|, 1)):
      啟動中位數 216.1 → 571.1(差 355 > 21.6 且 > 基準最大 226.8);重跑 223.1(差 7 < 21.6)
      幀 CPU P90 4.7 → 10.2(差 5.5 > 1);重跑 4.7
      幀超時 P50 -3.6 → -1.0(差 2.6 > 1);重跑 -3.4(差 0.2)
      幀超時 P90 -1.7 → 3.6(跨零);重跑 -0.9(差 0.8 < 1,只靠比例 0.17 會誤報)
    結果檔名 1.4.1 保留套件名的點(1.2.4 會換成底線),兩種都要掃得到。"""
    import json, shutil, tempfile
    src = Path(GRAPHCTL).resolve().parent.parent / "governance" / "research" / "macrobench" / "2026-10-23-lab-tablet"
    with tempfile.TemporaryDirectory(prefix="gctl-mbtab-") as td:
        root = Path(td)
        (root / ".lumos").mkdir()
        (root / ".lumos" / "macrobench.json").write_text(json.dumps({"results_dirs": ["latest"]}), encoding="utf-8")
        (root / "latest").mkdir()
        dst = root / "latest" / "com.example.mblab.bench-benchmarkData.json"
        shutil.copy(src / "1-base-benchmarkData.json", dst)
        r = _mb_run(root, "--update-baseline")
        check("前置:實機正常版存成基準(檔名帶點也掃得到)", "寫入 2 個情境" in r.stdout, r.stdout + r.stderr)
        shutil.copy(src / "2-slow-benchmarkData.json", dst)
        d = json.loads(_mb_run(root, "--json").stdout)
        got = sorted((x["key"].split("#")[1], x["metric"], x["stat"]) for x in d["regressions"])
        want = sorted([("coldStartup", "timeToInitialDisplayMs", "median"), ("scrollList", "frameDurationCpuMs", "P90"),
                       ("scrollList", "frameOverrunMs", "P50"), ("scrollList", "frameOverrunMs", "P90")])
        check("注入變慢 → 剛好報出四項", got == want, str(got))
        cross = [x for x in d["regressions"] if x["metric"] == "frameOverrunMs" and x["stat"] == "P90"]
        check("注入變慢 → 幀超時 P90 標成跨零", bool(cross) and cross[0].get("zero_crossed") is True, str(cross))
        shutil.copy(src / "3-base-again-benchmarkData.json", dst)
        d = json.loads(_mb_run(root, "--json").stdout)
        check("正常重跑 → 一項都不報", d["regressions"] == [] and d["checked"] == 2, str(d["regressions"]))


def t_macrobench_corrupt_baseline_entry():
    """基準檔某一項缺欄(手改或寫壞)時,當成基準讀不了:rc0、說基準讀不了,不噴 traceback。"""
    import json, tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-mbcb-") as td:
        root = Path(td)
        (root / ".lumos").mkdir()
        (root / ".lumos" / "macrobench.json").write_text(json.dumps({"results_dirs": ["out"]}), encoding="utf-8")
        (root / "out").mkdir()
        (root / "out" / "x-benchmarkData.json").write_text(
            _mb_result_json([_mb_startup("pkg.S", 1000.0, 950.0, 1050.0)]), encoding="utf-8")
        r = _mb_run(root, "--update-baseline")
        check("前置:基準建得起來", r.returncode == 0 and (root / ".lumos" / "macrobench-baseline.json").exists(), r.stdout + r.stderr)
        bp = root / ".lumos" / "macrobench-baseline.json"
        data = json.loads(bp.read_text(encoding="utf-8"))
        key = next(iter(data["entries"]))
        check("前置:基準裡有啟動指標", "timeToInitialDisplayMs" in data["entries"][key]["metrics"], str(data))
        good = json.loads(json.dumps(data))
        # 每一種壞法都要整份當讀不了;基準檔的形狀要跟讀結果檔產出的一樣(啟動類 median/minimum/maximum,
        # 滑動類 P50/P90 必有、P95/P99 有就要是數字,device 是物件)
        def bad_metrics_missing(e): e["metrics"]["timeToInitialDisplayMs"] = {"median": 1000.0}
        def bad_metrics_list(e): e["metrics"] = []
        def bad_device_str(e): e["device"] = "Pixel"
        def bad_entry_list(e): e.clear(); e["x"] = 1
        def bad_sampled_no_p90(e): e["sampled"] = {"frameDurationCpuMs": {"P50": 5.0}}
        def bad_sampled_p99_null(e): e["sampled"] = {"frameDurationCpuMs": {"P50": 5.0, "P90": 8.0, "P99": None}}
        def bad_sampled_p95_str(e): e["sampled"] = {"frameDurationCpuMs": {"P50": 5.0, "P90": 8.0, "P95": "9"}}
        def bad_sampled_list(e): e["sampled"] = [1]
        # 現況也要有滑動類指標,壞掉的基準欄位才會真的被拿來比(沒被比到就看不出會不會噴例外)
        (root / "out" / "x-benchmarkData.json").write_text(json.dumps({
            "context": {"build": {"model": "Pixel Tablet", "fingerprint": "fp-1"}},
            "benchmarks": [{"className": "pkg.S", "name": "coldStartup",
                            "metrics": {"timeToInitialDisplayMs": {"median": 1000.0, "minimum": 950.0, "maximum": 1050.0}},
                            "sampledMetrics": {"frameDurationCpuMs": {"P50": 5.0, "P90": 8.0, "P95": 9.0, "P99": 12.0}}}]}),
            encoding="utf-8")
        r = _mb_run(root, "--update-baseline")
        good = json.loads(bp.read_text(encoding="utf-8"))
        r = _mb_run(root)
        check("前置:形狀正確的基準照常比對", r.returncode == 0 and "比了 1 個情境" in r.stdout, r.stdout + r.stderr)
        for name, breaker in (("metrics 缺欄", bad_metrics_missing), ("metrics 是陣列", bad_metrics_list),
                              ("device 是字串", bad_device_str), ("項目少了 device", bad_entry_list),
                              ("sampled 缺 P90", bad_sampled_no_p90), ("sampled 的 P99 是 null", bad_sampled_p99_null),
                              ("sampled 的 P95 是字串", bad_sampled_p95_str), ("sampled 是陣列", bad_sampled_list)):
            data = json.loads(json.dumps(good))
            breaker(data["entries"][key])
            bp.write_text(json.dumps(data), encoding="utf-8")
            before = bp.read_text(encoding="utf-8")
            r = _mb_run(root)
            check(f"{name} → rc0、沒有 traceback", r.returncode == 0 and "Traceback" not in r.stderr, f"rc={r.returncode} err={r.stderr[-300:]!r}")
            check(f"{name} → 說基準讀不了", "基準檔讀不了" in r.stdout, r.stdout)
            r = _mb_run(root, "--update-baseline")
            check(f"{name} → 更新時不蓋掉它", r.returncode == 0 and bp.read_text(encoding="utf-8") == before, r.stdout + r.stderr)


def t_macrobench_duplicate_scenario():
    """同一個情境出現在兩個結果檔:兩份都不收,而且要說是重複,不能說成檔案讀不了。"""
    import json, tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-mbdup-") as td:
        root = Path(td)
        (root / ".lumos").mkdir()
        (root / ".lumos" / "macrobench.json").write_text(json.dumps({"results_dirs": ["out"]}), encoding="utf-8")
        body = _mb_result_json([_mb_startup("pkg.S", 1000.0, 950.0, 1050.0)])
        for sub in ("a", "b"):
            (root / "out" / sub).mkdir(parents=True)
            (root / "out" / sub / "x-benchmarkData.json").write_text(body, encoding="utf-8")
        r = _mb_run(root, "--update-baseline")
        check("重複情境 → 不寫基準", not (root / ".lumos" / "macrobench-baseline.json").exists(), r.stdout)
        check("重複情境 → 說是重複出現", "重複" in r.stdout, r.stdout)
        check("重複情境 → 不說一個結果檔都沒讀成功", "一個結果檔都沒讀成功" not in r.stdout, r.stdout)
        r = _mb_run(root, "--json")
        d = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
        dup = [f for f in d.get("failed", []) if "pkg.S#coldStartup" in f.get("reason", "")]
        check("重複情境 → --json 的 failed 有這個情境", len(dup) >= 1, r.stdout)
        r = _mb_run(root)
        check("重複情境 → 一般比對的文字輸出說重複", "重複" in r.stdout, r.stdout)
        check("重複情境 → 一般比對不說讀不了", "讀不了" not in r.stdout, r.stdout)


def t_android_evidence_tooling_pins():
    """AndroidCLI效能錄製接入_計劃 S1:skill 工具表釘分析端 trace_processor v58.3 與官方 android-profiler skill 提交 7f7b2173,
    錄製腳本維持 v57.2 標籤(不抓 main);reference.md 的收據 tooling 範例跟工具表同一組版本。
    任一處改版沒同步(例:只升工具表忘了範例、錄製網址改成 main)就紅。"""
    import re
    root = Path(GRAPHCTL).resolve().parent.parent / "skills" / "lumos-android-evidence"
    skill = (root / "SKILL.md").read_text(encoding="utf-8")
    ref = (root / "reference.md").read_text(encoding="utf-8")
    rows = {}
    for line in skill.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.lstrip().startswith("|") and len(cells) >= 3:
            rows[cells[0]] = cells
    prof = rows.get("官方 android-profiler skill", [])
    tp = rows.get("trace_processor", [])
    rec = rows.get("錄製腳本", [])
    commit = "7f7b21730a605d112ca9f79b6e40105ce7b670ee"
    check("工具表:官方 skill 釘 7f7b2173 完整提交", len(prof) >= 2 and prof[1] == f"`{commit}`", str(prof))
    check("工具表:分析端是 Perfetto v58.3", len(tp) >= 2 and tp[1] == "Perfetto v58.3", str(tp))
    check("工具表:錄製腳本是 Perfetto v57.2", len(rec) >= 2 and rec[1] == "Perfetto v57.2", str(rec))
    check("工具表:錄製腳本網址釘 v57.2 標籤", len(rec) >= 3 and "perfetto/v57.2/tools/" in rec[2], str(rec))
    check("工具表:錄製腳本不抓 main 網址", len(rec) >= 3 and "perfetto/main/" not in rec[2], str(rec))
    m = re.search(r'"android_profiler_skill_commit":\s*"([0-9a-f]+)"', ref)
    check("收據範例:官方 skill 提交跟工具表同一個", bool(m) and m.group(1) == commit, m.group(0) if m else "沒找到")
    m = re.search(r'"trace_processor_version":\s*"([^"]+)"', ref)
    check("收據範例:分析端版本是 v58.3", bool(m) and m.group(1).startswith("Perfetto v58.3"), m.group(0) if m else "沒找到")
    m = re.search(r'"perfetto_tools_ref":\s*"([^"]+)"', ref)
    check("收據範例:錄製端標籤是 v57.2", bool(m) and m.group(1) == "v57.2", m.group(0) if m else "沒找到")


def t_android_evidence_rerun_refuses_empty():
    """逐層診斷收據的重跑腳本(scripts/templates/android-receipt-rerun.sh):收據本身寫錯時回 2 並說原因,不能空轉回 0。
    每個案例只踩一道檢查(其他條件都合格、查詢都帶 expect),拿掉任一道檢查,那個案例就會跑去叫分析工具、回 1 而不是 2。
    最後一個案例格式全對,用假的分析工具確認範本真的跑得通、比對相符時回 0。"""
    import json, os, subprocess as sp, tempfile
    tpl = Path(GRAPHCTL).resolve().parent / "templates" / "android-receipt-rerun.sh"
    check("前置:範本檔在 scripts/templates/", tpl.is_file(), str(tpl))
    if not tpl.is_file():
        return
    ok_q = "-- [Q1] session=a trace=t requires=- expect=a:n=1\nselect 'a' as k, 1 as n;\n"
    cases = (("標頭比解析到的多(最後一條漏分號)", ok_q + "-- [Q2] session=a trace=t requires=- expect=a:n=1\nselect 'a' as k, 1 as n\n", ["Q1"], 2, "標頭"),
             ("一條 expect 都沒有", "-- [Q1] session=a trace=t requires=- expect=-\ncreate perfetto table x as select 1;\n", [], 2, "expect"),
             ("manifest 列了不存在的 Q", ok_q, ["Q1", "Q9"], 2, "Q9"),
             ("查詢指到不存在的 Trace", ok_q.replace("trace=t", "trace=zzz"), ["Q1"], 2, "zzz"),
             ("requires 指到不存在的查詢", ok_q.replace("requires=-", "requires=Q7"), ["Q1"], 2, "Q7"),
             ("格式全對、比對相符", ok_q, ["Q1"], 0, "OK  Q1"))
    for why, sql, layer_qs, want_rc, want_text in cases:
        with tempfile.TemporaryDirectory(prefix="gctl-rerun-") as td:
            d = Path(td) / ".lumos" / "receipts" / "x"
            d.mkdir(parents=True)
            (d / "rerun.sh").write_bytes(tpl.read_bytes())
            (d / "queries.sql").write_text(sql, encoding="utf-8")
            (d / "manifest.json").write_text(json.dumps({"artifacts": [{"id": "t", "path": "trace.bin"}],
                                                         "layers": [{"layer": "L1", "queries": layer_qs}]}), encoding="utf-8")
            fake = Path(td) / "fake_tp"
            fake.write_text("#!/bin/sh\nprintf '\"k\",\"n\"\\n\"a\",\"1\"\\n'\n", encoding="utf-8")
            fake.chmod(0o755)
            r = sp.run(["sh", str(d / "rerun.sh")], capture_output=True, text=True, env=dict(os.environ, TP=str(fake)))
            said = r.stderr if want_rc == 2 else r.stdout   # 收據寫錯照 lumos 慣例印到 stderr、以「擋下:」開頭
            check(f"rerun.sh {why} → rc{want_rc} 並說明", r.returncode == want_rc and want_text in said
                  and (want_rc != 2 or said.startswith("擋下:")) and "Traceback" not in r.stderr,
                  f"rc={r.returncode} out={r.stdout[:300]} err={r.stderr[:200]}")


_UI_ATTR_TPL = "android-ui-attribution.sql"


def _ui_attr(frames, other_tracks=()):
    """拿 Python 內建的 sqlite3 建出 Perfetto 的四張表,跑工具鏈範本裡的歸因查詢(scripts/templates/android-ui-attribution.sql)。
    frames:每一幀是一棵樹 (名稱, 毫秒, [子區段…]),放在 com.lab 的主執行緒上;子區段從父區段的起點依序排、不交錯(Perfetto 同一條執行緒上的區段一定是巢狀)。
    other_tracks:(行程名, 是不是主執行緒, 樹) 放到別的執行緒,用來確認查詢只算這個 App 的主執行緒。
    回 {幀起點毫秒: {"xml", "compose", "pipeline", "other", "dur"(毫秒), "fn"(Compose 自身時間最多的函式區段名)}};範本不在回 None。"""
    import sqlite3
    tpl = Path(GRAPHCTL).resolve().parent / "templates" / _UI_ATTR_TPL
    if not tpl.is_file():
        return None
    ms = 1_000_000
    db = sqlite3.connect(":memory:")
    db.executescript("create table process(upid integer primary key, pid int, name text);"
                     "create table thread(utid integer primary key, tid int, name text, upid int);"
                     "create table thread_track(id integer primary key, utid int);"
                     "create table slice(id integer primary key, ts int, dur int, track_id int, name text, depth int, parent_id int);"
                     "insert into process values (1, 100, 'com.lab'), (2, 200, 'com.other');"
                     "insert into thread values (1, 100, 'com.lab', 1), (2, 101, 'RenderThread', 1), (3, 200, 'com.other', 2);"
                     "insert into thread_track values (1, 1), (2, 2), (3, 3);")
    nid = [0]

    def put(node, track, ts, depth, parent):
        name, dur, kids = node[0], node[1], (node[2] if len(node) > 2 else [])
        nid[0] += 1
        me = nid[0]
        db.execute("insert into slice values (?,?,?,?,?,?,?)", (me, ts * ms, dur * ms, track, name, depth, parent))
        at = ts
        for k in kids:
            put(k, track, at, depth + 1, me)
            at += k[1]
    start = 0
    for f in frames:
        put(f, 1, start, 0, None)
        start += 100
    for proc, main, tree in other_tracks:
        put(tree, 1 if proc == "com.lab" and main else 2 if proc == "com.lab" else 3, start, 0, None)
        start += 100
    cur = db.execute(tpl.read_text(encoding="utf-8").replace("__PROCESS__", "com.lab"))
    cols = [c[0] for c in cur.description]
    out = {}
    for row in cur.fetchall():
        r = dict(zip(cols, row))
        if cols[0] != "frame" or r["frame"] != f"f{r['frame_ts']}":
            raise AssertionError(f"第一欄要是字串鍵 frame='f<幀起點>'(重跑腳本拿第一欄當鍵):{cols[:2]} {row[:2]}")
        out[r["frame_ts"] // ms] = {"xml": r["xml_ns"] / ms, "compose": r["compose_ns"] / ms, "pipeline": r["pipeline_ns"] / ms,
                                    "other": r["other_ns"] / ms, "dur": r["frame_dur"] / ms, "fn": r["top_compose_fn"]}
    return out


def _ui_split(got, ts):
    """某一幀的 (xml, compose, pipeline, other) 毫秒;沒有那一幀回 None。"""
    f = (got or {}).get(ts)
    return None if f is None else (f["xml"], f["compose"], f["pipeline"], f["other"])


def t_android_ui_attribution_innermost():
    """外層包著 Compose 時,Compose 那段的自身時間算給 Compose,外層只算扣掉子區段後剩下的。兩種包法:
    畫面管線的 measure 包著 Compose 的排版(Compose 畫面或 XML 裡嵌 ComposeView 的排版階段);
    清單綁定列包著 Compose 重組(XML 清單每列是 ComposeView)。比外層總長的話,Compose 會被整段算給外層。"""
    got = _ui_attr([("Choreographer#doFrame 1", 16, [("traversal", 12, [("measure", 10, [("Compose:measure", 7)])])]),
                    ("Choreographer#doFrame 4", 10, [("animation", 6, [("compose:lazy:prefetch:compose", 5)])]),
                    ("Choreographer#doFrame 2", 10, [("RV onBindViewHolder type=0x0", 6, [("Compose:recompose", 4)])]),
                    ("Choreographer#doFrame 3", 10, [("animation", 6, [("Recomposer:recompose", 4)])])])
    check("前置:範本檔在 scripts/templates/", got is not None, _UI_ATTR_TPL)
    if got is None:
        return
    check("animation 階段包 Recomposer 的重組:Compose 4、管線 2、其他 4", _ui_split(got, 300) == (0.0, 4.0, 2.0, 4.0), str(got))
    # LazyColumn 的預先組合用小寫開頭(2026-10-23 實驗室 Compose 1.9 真實 Trace:每輪約 1 秒)
    check("小寫 compose:lazy:prefetch 也算 Compose:Compose 5、管線 1、其他 4", _ui_split(got, 100) == (0.0, 5.0, 1.0, 4.0), str(got))
    check("管線包 Compose:XML 0、Compose 7、管線 5(traversal 2 + measure 3)、其他 4(doFrame 自身)",
          _ui_split(got, 0) == (0.0, 7.0, 5.0, 4.0), str(got))
    check("清單綁定列包 Compose:XML 2、Compose 4、管線 0、其他 4", _ui_split(got, 200) == (2.0, 4.0, 0.0, 4.0), str(got))


def t_android_ui_attribution_inherit():
    """名稱分不出類的區段(App 自己打的、binder 等)跟著最近一個分得出類的祖先;一路上都分不出的算其他。"""
    got = _ui_attr([("Choreographer#doFrame 1", 30, [("RV onBindViewHolder type=0x0", 8, [("MyApp#bindRow", 5)]),
                                                     ("Compose:recompose", 6, [("RepoLoad", 2)]),
                                                     ("Record View#draw()", 7, [("binder transaction", 4)]),
                                                     ("MyApp#tick", 1)])])
    check("前置:範本檔在 scripts/templates/", got is not None, _UI_ATTR_TPL)
    if got is None:
        return
    xml, comp, pipe, other = _ui_split(got, 0) or (None,) * 4
    check("清單綁定列底下的 App 區段算 XML(3 + 5 = 8)", xml == 8.0, str(got))
    check("Compose 底下的 App 區段算 Compose(4 + 2 = 6)", comp == 6.0, str(got))
    check("繪製底下的 binder 算管線(3 + 4 = 7)", pipe == 7.0, str(got))
    check("直接掛在 doFrame 底下的 App 區段算其他(doFrame 自身 8 + 1 = 9)", other == 9.0, str(got))
    # 名稱是 NULL 的區段(track_event 沒給名稱)照「分不出類、跟祖先」,不能連子樹整段消失(2026-10-24 代碼審 r1 正確性席、邊界席)
    got2 = _ui_attr([("Choreographer#doFrame 1", 10, [(None, 6, [("measure", 3)])])])
    check("名稱 NULL 的區段跟祖先算其他、底下的 measure 照算管線,四類加總等於幀長",
          _ui_split(got2, 0) == (0.0, 0.0, 3.0, 7.0), str(got2))


def t_android_ui_attribution_rv_names():
    """只有 XML 寫法才有的元件區段:清單綁定的新舊名(官方文件寫 RV OnBindView,RecyclerView 主線已改成 RV onBindViewHolder type=0x…)、
    舊清單元件 ListView 的 obtainView 與 setupListItem(實驗室 App 的真實 Trace 裡就是這兩個)、inflate。"""
    names = ("RV OnBindView", "RV onBindViewHolder type=0x0", "obtainView", "setupListItem", "inflate")
    got = _ui_attr([("Choreographer#doFrame 1", 10, [(n, 3)]) for n in names] +
                   [("Choreographer#doFrame 9", 10, [("RVX", 2)])])
    check("前置:範本檔在 scripts/templates/", got is not None, _UI_ATTR_TPL)
    if got is None:
        return
    for i, n in enumerate(names):
        check(f"{n} 算 XML 元件", _ui_split(got, i * 100) == (3.0, 0.0, 0.0, 7.0), str(got.get(i * 100)))
    check("RV 後面沒有空白的不算(只比開頭「RV 」)", _ui_split(got, len(names) * 100) == (0.0, 0.0, 0.0, 10.0),
          str(got.get(len(names) * 100)))


def t_android_ui_attribution_pipeline():
    """兩種寫法共用的畫面管線(input、animation、traversal、measure、layout、draw、Record View#draw()、postAndWait)
    單獨一類、不算成 XML:Compose 畫面也掛在 View 系統上跑,Compose 的繪製沒有自己的區段。"""
    names = ("input", "animation", "traversal", "measure", "layout", "draw", "draw-VRI[MainActivity]@1", "Record View#draw()", "postAndWait")
    got = _ui_attr([("Choreographer#doFrame 1", 10, [(n, 3)]) for n in names])
    check("前置:範本檔在 scripts/templates/", got is not None, _UI_ATTR_TPL)
    if got is None:
        return
    for i, n in enumerate(names):
        check(f"{n} 算管線、不算 XML", _ui_split(got, i * 100) == (0.0, 0.0, 3.0, 7.0), str(got.get(i * 100)))
    # App 自己打的 draw 開頭區段不是框架的繪製,跟祖先(2026-10-24 代碼審 r1 邊界席:原本 draw* 全吸進管線)
    got2 = _ui_attr([("Choreographer#doFrame 1", 100, [("Compose:recompose", 60, [("drawChart", 50)])])])
    check("Compose 底下 App 的 drawChart 跟祖先算 Compose(60),不算管線", _ui_split(got2, 0) == (0.0, 60.0, 0.0, 40.0), str(got2))


def t_android_ui_attribution_compose_fn():
    """有開 composition tracing 時,輸出 Compose 自身時間最多的函式區段名(同名的加總後比,名稱帶檔名與行號);
    Compose: 開頭的框架區段不算函式。函式區段直接掛在 XML 元件底下(清單每列是 ComposeView)也算 Compose。"""
    got = _ui_attr([("Choreographer#doFrame 1", 20, [("Compose:recompose", 12, [("com.a.Row (Row.kt:12)", 2),
                                                                                ("com.a.Row (Row.kt:12)", 2),
                                                                                ("com.a.Header (Header.kt:5)", 3)])]),
                    ("Choreographer#doFrame 2", 10, [("RV onBindViewHolder type=0x0", 6, [("com.a.Card (Card.kt:3)", 4)])]),
                    ("Choreographer#doFrame 3", 5, [("Compose:recompose", 3)])])
    check("前置:範本檔在 scripts/templates/", got is not None, _UI_ATTR_TPL)
    if got is None:
        return
    check("同名加總後最多的是 Row(2+2 > Header 3),不是自身 5 的 Compose:recompose",
          (got.get(0) or {}).get("fn") == "com.a.Row (Row.kt:12)", str(got.get(0)))
    check("函式區段直接在 XML 元件底下 → XML 2、Compose 4", (_ui_split(got, 100) or ())[:2] == (2.0, 4.0), str(got.get(100)))
    check("沒有函式區段的幀不亂填", 200 in got and got[200]["fn"] is None, str(got.get(200)))
    # 同分時照名稱排、取第一個,Python 的 sqlite3 與 trace_processor 才挑得出同一個(2026-10-24 代碼審 r2 正確性席)
    got_tie = _ui_attr([("Choreographer#doFrame 1", 10, [("Compose:recompose", 8, [("a.B (B.kt:1)", 3), ("a.A (A.kt:1)", 3)])])])
    check("兩個函式自身時間同分 → 取名稱排在前面的 a.A", (got_tie.get(0) or {}).get("fn") == "a.A (A.kt:1)", str(got_tie))
    # ART 的鎖競爭區段也帶「(檔.kt:行號)」,但是一整句話;2026-10-23 實驗室真實 Trace 裡被誤算成 Compose 791 毫秒
    lock = ("monitor contention with owner lab-lock-holder (24615) at void com.example.mblab.MainActivity$Companion."
            "startLockHolder$lambda$0(long)(MainActivity.kt:65) waiters=0 blocking from android.view.View "
            "com.example.mblab.MainActivity$RowAdapter.getView(int, android.view.View, android.view.ViewGroup)(MainActivity.kt:44)")
    got2 = _ui_attr([("Choreographer#doFrame 1", 10, [("obtainView", 8, [(lock, 6)])])])
    check("鎖競爭區段不算 Compose 函式,跟著祖先算 XML 元件", _ui_split(got2, 0) == (8.0, 0.0, 0.0, 2.0) and got2[0]["fn"] is None,
          str(got2))


def t_android_ui_attribution_sums():
    """只有某一類的幀其他類是 0,四類加總等於幀長;只算這個 App 的主執行緒:
    別的 App 主執行緒、同一個 App 別的執行緒上的 doFrame(有自己 Choreographer 的背景執行緒)都不算;
    Trace 結束時還沒收尾的幀(Perfetto 記成長度 -1)不輸出;doFrame 掛在 Looper 訊息區段底下(開了訊息迴圈追蹤)照樣算。"""
    got = _ui_attr([("Choreographer#doFrame 1", 10, [("RV OnBindView", 9)]),
                    ("Choreographer#doFrame 2", 10, [("Compose:recompose", 6)]),
                    ("Looper.dispatch: android.view.Choreographer$FrameHandler", 12, [("Choreographer#doFrame 3", 10, [("layout", 4)])]),
                    ("Choreographer#doFrame 4", -1)],
                   other_tracks=(("com.lab", False, ("Choreographer#doFrame 5", 8, [("traversal", 5)])),
                                 ("com.other", True, ("Choreographer#doFrame 9", 30, [("traversal", 25)]))))
    check("前置:範本檔在 scripts/templates/", got is not None, _UI_ATTR_TPL)
    if got is None:
        return
    check("只算 com.lab 主執行緒的三個完整幀(不含別的執行緒、別的 App、沒收尾的)", sorted(got) == [0, 100, 200], str(got))
    check("掛在 Looper 訊息底下的幀:管線 4、其他 6", _ui_split(got, 200) == (0.0, 0.0, 4.0, 6.0), str(got.get(200)))
    check("只有 XML 元件的幀:XML 9、Compose 0、管線 0、其他 1", _ui_split(got, 0) == (9.0, 0.0, 0.0, 1.0), str(got))
    check("只有 Compose 的幀:XML 0、Compose 6、管線 0、其他 4", _ui_split(got, 100) == (0.0, 6.0, 0.0, 4.0), str(got))
    check("四類加總等於幀長", all(abs(sum(_ui_split(got, t)) - v["dur"]) < 1e-9 for t, v in got.items()), str(got))
    # 沒收尾(dur -1)的區段連同底下整棵子樹都不算,時間留給最近一個已收尾的祖先;結果不能隨「這個名稱在別處有沒有出現過」而變
    # (2026-10-24 代碼審 r2 邊界席:名稱只出現一次時子樹消失,名稱在別處出現過時子樹被算進去、祖先又沒扣,加總超過幀長)
    for extra in ([], [("Choreographer#doFrame 2", 10, [("measure", 2)])]):
        got4 = _ui_attr([("Choreographer#doFrame 1", 10, [("traversal", 5, [("measure", -1, [("Compose:a", 3)])])]), *extra])
        check(f"沒收尾的 measure 底下的 Compose 不算、時間留給 traversal(measure 在別處{'有' if extra else '沒有'}出現)",
              _ui_split(got4, 0) == (0.0, 0.0, 5.0, 5.0), str(got4.get(0)))
    # 子區段比父區段長(資料錯或時間重疊)時自身時間取 0,不輸出負數(2026-10-24 代碼審 r1 邊界席)
    got3 = _ui_attr([("Choreographer#doFrame 1", 100, [("Compose:recompose", 150)])])
    check("子區段比幀長時其他類是 0、不是負的", (_ui_split(got3, 0) or (None,) * 4)[3] == 0.0, str(got3))


def t_android_ui_attribution_vendored():
    """歸因查詢範本要登記在工具組複製清單,才會跟其他範本一起進消費專案;skill 要指到它,並說明 expect 的第一欄鍵。"""
    m = _load_lumos_inproc()
    rel = f"scripts/templates/{_UI_ATTR_TPL}"
    check("範本登記在工具組複製清單", rel in m._VENDORED_TREE_FILES, "")
    check("範本檔真的在", (Path(GRAPHCTL).resolve().parent / "templates" / _UI_ATTR_TPL).is_file(), "")
    skill = Path(GRAPHCTL).resolve().parent.parent / "skills" / "lumos-android-evidence" / "SKILL.md"
    if not skill.is_file():
        raise _SrcOnly("skills/ 只在工具鏈 repo 裡")
    s = skill.read_text(encoding="utf-8")
    check("skill 指到範本路徑", rel in s, "")
    check("skill 說明 expect 的第一欄是 f 接幀起點", "f<幀起點>" in s, "")


def t_android_ui_attribution_receipt_rerun():
    """範本整份(含檔頭註解)貼在收據標頭底下,收據的重跑腳本要把完整的查詢交給分析工具。
    重跑腳本拿「第一個以分號結尾的行」當查詢結尾;範本註解要是以分號結尾,查詢會被截在註解、本體整段丟掉,
    而且不會回 2(標頭數照樣對),只會在比對時報不符(2026-10-24 代碼審 code-android-ui-kind r1 整合席)。
    假的分析工具只在收到的查詢從 WITH RECURSIVE 到結尾 ORDER BY 都在時才印出一列,expect 才對得上。"""
    import json, os, subprocess as sp, tempfile
    here = Path(GRAPHCTL).resolve().parent / "templates"
    tpl, rerun = here / _UI_ATTR_TPL, here / "android-receipt-rerun.sh"
    check("前置:兩支範本都在", tpl.is_file() and rerun.is_file(), str(here))
    if not (tpl.is_file() and rerun.is_file()):
        return
    sql = "-- [Q1] session=c trace=t requires=- expect=f100:compose_ns=5\n" + tpl.read_text(encoding="utf-8").replace("__PROCESS__", "com.lab")
    with tempfile.TemporaryDirectory(prefix="gctl-uirerun-") as td:
        d = Path(td) / ".lumos" / "receipts" / "x"
        d.mkdir(parents=True)
        (d / "rerun.sh").write_bytes(rerun.read_bytes())
        (d / "queries.sql").write_text(sql, encoding="utf-8")
        (d / "manifest.json").write_text(json.dumps({"artifacts": [{"id": "t", "path": "trace.bin"}],
                                                     "layers": [{"layer": "L1", "queries": ["Q1"]}]}), encoding="utf-8")
        fake = Path(td) / "fake_tp"
        fake.write_text("#!/bin/sh\n# 用法跟 trace_processor 一樣:<trace> -q <查詢檔>\n"
                        "if grep -q 'WITH RECURSIVE' \"$3\" && grep -q 'ORDER BY f.ts;' \"$3\"; then\n"
                        "  printf '\"frame\",\"compose_ns\"\\n\"f100\",\"5\"\\n'\nfi\n", encoding="utf-8")
        fake.chmod(0o755)
        r = sp.run(["sh", str(d / "rerun.sh")], capture_output=True, text=True, env=dict(os.environ, TP=str(fake)))
        check("整份範本貼進收據 → 重跑腳本交出完整查詢、比對相符回 0", r.returncode == 0 and "OK  Q1" in r.stdout,
              f"rc={r.returncode} out={r.stdout[:300]} err={r.stderr[:200]}")
        # 非 UTF-8 的環境(LC_ALL=C)照樣跑通(2026-10-24 代碼審 r2 邊界席:範本帶中文註解,原本寫暫存檔時 UnicodeEncodeError)。
        # 重跑腳本四處讀寫都要碰到中文才驗得到:manifest 的路徑、分析工具的輸出、印出的比對值(stdout)、收據寫錯時的訊息(stderr)
        env_c = {k: v for k, v in os.environ.items() if not k.startswith(("LC_", "LANG", "PYTHONUTF8", "PYTHONIOENCODING"))}
        env_c.update(LC_ALL="C", PYTHONUTF8="0", PYTHONCOERCECLOCALE="0", TP=str(fake))
        d2 = Path(td) / ".lumos" / "receipts" / "y"
        d2.mkdir(parents=True)
        (d2 / "rerun.sh").write_bytes(rerun.read_bytes())
        (d2 / "queries.sql").write_text(sql.replace("expect=f100:compose_ns=5", "expect=f100:compose_ns=5,top_compose_fn=甲"), encoding="utf-8")
        (d2 / "manifest.json").write_text(json.dumps({"artifacts": [{"id": "t", "path": "trace-甲.bin"}],
                                                      "layers": [{"layer": "L1", "queries": ["Q1"]}]}, ensure_ascii=False), encoding="utf-8")
        fake.write_text("#!/bin/sh\n"
                        "if grep -q 'WITH RECURSIVE' \"$3\" && grep -q 'ORDER BY f.ts;' \"$3\"; then\n"
                        "  printf '\"frame\",\"compose_ns\",\"top_compose_fn\"\\n\"f100\",\"5\",\"甲\"\\n'\nfi\n", encoding="utf-8")
        r2 = sp.run(["sh", str(d2 / "rerun.sh")], capture_output=True, env=env_c)
        out2, err2 = r2.stdout.decode("utf-8", "replace"), r2.stderr.decode("utf-8", "replace")
        check("非 UTF-8 環境:中文路徑、中文輸出、中文比對值照樣比對相符回 0", r2.returncode == 0 and "OK  Q1" in out2 and "甲" in out2
              and "Traceback" not in err2, f"rc={r2.returncode} out={out2[:200]} err={err2[-300:]}")
        (d2 / "queries.sql").write_text(sql.replace("expect=f100:compose_ns=5", "expect=-"), encoding="utf-8")
        r3 = sp.run(["sh", str(d2 / "rerun.sh")], capture_output=True, env=env_c)
        err3 = r3.stderr.decode("utf-8", "replace")
        check("非 UTF-8 環境:收據寫錯照樣回 2 並印出中文原因", r3.returncode == 2 and err3.startswith("擋下:") and "Traceback" not in err3,
              f"rc={r3.returncode} err={err3[-300:]}")
        # 收據檔開頭帶 BOM(2026-10-24 代碼審 r3 邊界席):queries.sql 的 BOM 原本讓第一個標頭配不到、標頭數與條數一起少一,
        # 第一條比對不符也照樣回 0(假過);manifest.json 的 BOM 原本 Traceback
        bom = "\ufeff"
        two = (sql.replace("expect=f100:compose_ns=5", "expect=f100:compose_ns=999")
               + "\n" + sql.replace("-- [Q1]", "-- [Q2]"))
        (d2 / "queries.sql").write_text(bom + two, encoding="utf-8")
        (d2 / "manifest.json").write_text(bom + json.dumps({"artifacts": [{"id": "t", "path": "trace-甲.bin"}],
                                                            "layers": [{"layer": "L1", "queries": ["Q1", "Q2"]}]}, ensure_ascii=False),
                                          encoding="utf-8")
        r4 = sp.run(["sh", str(d2 / "rerun.sh")], capture_output=True, env=dict(os.environ, TP=str(fake)))
        out4, err4 = r4.stdout.decode("utf-8", "replace"), r4.stderr.decode("utf-8", "replace")
        check("queries.sql 與 manifest 帶 BOM:第一條照樣被讀到、比對不符回 1", r4.returncode == 1 and "BAD Q1" in out4 and "OK  Q2" in out4
              and "Traceback" not in err4, f"rc={r4.returncode} out={out4[:200]} err={err4[-300:]}")
        # 分析工具不存在:回 2 說原因,不留暫存查詢檔(2026-10-24 代碼審 r3 資源席:原本 Traceback 回 1、暫存檔留在系統暫存目錄)
        (d2 / "queries.sql").write_text(sql, encoding="utf-8")
        (d2 / "manifest.json").write_text(json.dumps({"artifacts": [{"id": "t", "path": "trace.bin"}],
                                                      "layers": [{"layer": "L1", "queries": ["Q1"]}]}), encoding="utf-8")
        tmp = Path(td) / "tmpdir"
        tmp.mkdir()
        r5 = sp.run(["sh", str(d2 / "rerun.sh")], capture_output=True,
                    env=dict(os.environ, TP=str(Path(td) / "沒有這支工具"), TMPDIR=str(tmp)))
        err5 = r5.stderr.decode("utf-8", "replace")
        check("分析工具不存在 → 回 2、說是找不到分析工具、不留暫存檔", r5.returncode == 2 and err5.startswith("擋下:") and "分析工具" in err5
              and "Traceback" not in err5 and not list(tmp.iterdir()), f"rc={r5.returncode} err={err5[-300:]} tmp={list(tmp.iterdir())}")


def t_macrobench_threshold_trace_section_count():
    """TraceSectionMetric 的次數指標(例 Compose:recompose 的 Count 模式,結果檔叫 Compose:recomposeCount)跟啟動時間一樣是單值指標,
    可以寫門檻:中位數超過上限列沒達、在上限內列達標。"""
    import tempfile

    def bench(med):
        return {"name": "scrollCompose", "params": {}, "className": "pkg.Flow",
                "metrics": {"Compose:recomposeCount": {"minimum": med - 2, "maximum": med + 2, "median": med, "runs": [med]}},
                "sampledMetrics": {}}
    for med, want_fail in ((55.0, True), (40.0, False)):
        with tempfile.TemporaryDirectory(prefix="gctl-mbthr-") as td:
            thr = _mb_thr(scenario="pkg.Flow#scrollCompose", metric="Compose:recomposeCount", stat="median", max=40)
            _, r, d, rt = _mb_thr_root(td, [bench(med)], [thr])
            got = (len(d.get("threshold_failures", [])), len(d.get("threshold_passed", [])))
            check(f"重組次數中位數 {med}、門檻 ≤ 40 → {'沒達' if want_fail else '達標'}",
                  got == ((1, 0) if want_fail else (0, 1)), r.stdout + r.stderr)
            if want_fail:
                check("文字輸出印出指標名與次數", "Compose:recomposeCount" in rt.stdout and "55" in rt.stdout, rt.stdout)


def _ms_result(**over):
    """收集腳本寫的 stability.json 的假檔:預設每個來源都 ok、什麼都沒漏。over 用 來源=dict 整段蓋掉。"""
    d = {"scenario": "pkg.Leak#cycle", "device_model": "SM-X710", "android_sdk": 36, "total_mem_mb": 7213,
         "category": "app", "warmup": 2, "cycles": 5,
         "driver": {"status": "ok", "warmup": {"rc": 0}, "cycles": {"rc": 0}},
         "pids": {"status": "ok", "values": [100, 100, 100]},
         "unreachable": {"status": "ok", "before": {"bytes": 0, "allocations": 0}, "after": {"bytes": 0, "allocations": 0}},
         "heap": {"status": "ok", "before": {"com.sdk.Player": 1}, "after": {"com.sdk.Player": 1}, "classes_seen": {"before": 9000, "after": 9000}},
         "native_heap_kb": {"status": "ok", "before": 7000, "after": 7100},
         "cycle_trace": {"status": "ok", "peak_anon_swap_kb": 200000, "frozen_frames": 0, "max_main_block_ms": 40, "frames": 600},
         "exits": {"status": "ok", "new": []},
         "strictmode": {"status": "ok", "violations": []}}
    d.update(over)
    return d


def _ms_thr(check, **over):
    t = {"scenario": "pkg.Leak#cycle", "check": check, "contract": "Systems/播放器 ★INVARIANT★ 關畫面釋放播放器",
         "decided_by": "Enzo", "decided_at": "2026-10-24"}
    t.update(over)
    return {k: v for k, v in t.items() if v is not None}


def _ms_root(td, thresholds, result, config=None, text=True):
    """暫存專案:門檻檔 + 一份 stability.json;config 給了才寫 .lumos/macrobench.json。
    回 (root, --json 那次, 解析後的 dict, 文字輸出那次)。"""
    import json
    root = Path(td)
    (root / ".lumos").mkdir(exist_ok=True)
    if config is not None:
        (root / ".lumos" / "macrobench.json").write_text(json.dumps(config), encoding="utf-8")
    (root / ".lumos" / "macrobench-thresholds.json").write_text(
        json.dumps({"version": 1, "thresholds": thresholds}, ensure_ascii=False), encoding="utf-8")
    sp = root / "stability.json"
    sp.write_text(result if isinstance(result, str) else json.dumps(result, ensure_ascii=False), encoding="utf-8")
    r = _mb_run(root, "--stability", str(sp), "--json")
    d = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
    return root, r, d, (_mb_run(root, "--stability", str(sp)) if text else r)


def _ms_verdict(d):
    """--json 結果裡寫了 check 的那幾筆 → [(清單名, check, 那筆)]。"""
    return [(k, x.get("check"), x) for k in ("threshold_failures", "threshold_passed", "threshold_skipped")
            for x in d.get(k, []) if x.get("check")]


def t_android_memstab_native_unreachable():
    """S1:兩次掃描的沒人指著原生記憶體差值大於門檻 → 沒過並印差值;等於門檻 → 通過;只比差值不比絕對值。"""
    import tempfile
    cases = [((0, 0), (10485760, 5), None, "threshold_failures"),   # 實驗室實測:沒呼叫 release 5 輪漏 10 MB 5 塊
             ((4096, 1), (4096, 1), None, "threshold_passed"),       # 暖機後就有 4 KB 基線、量測後沒變 → 差值 0
             ((0, 0), (1024, 1), 1024, "threshold_passed"),          # 差值剛好等於門檻
             ((0, 0), (1025, 1), 1024, "threshold_failures")]
    for (b, ba), (a, aa), lim, want in cases:
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            res = _ms_result(unreachable={"status": "ok", "before": {"bytes": b, "allocations": ba},
                                          "after": {"bytes": a, "allocations": aa}})
            _, r, d, rt = _ms_root(td, [_ms_thr("native_unreachable", max_bytes=lim)], res)
            v = _ms_verdict(d)
            check(f"前 {b} 後 {a} 門檻 {lim} → {want}", [x[0] for x in v] == [want], r.stdout + r.stderr)
            if want == "threshold_failures":
                rec = v[0][2]
                check("沒過那筆附差值位元組與塊數", rec.get("delta_bytes") == a - b and rec.get("delta_allocations") == aa - ba, str(rec))
                check("文字輸出印出差值", str(a - b) in rt.stdout and "native_unreachable" in rt.stdout, rt.stdout)
            check("只提醒、回 0", r.returncode == 0 and rt.returncode == 0, r.stderr + rt.stderr)


def t_android_memstab_java_growth():
    """S2:不在排除清單的類別增加量至少 N × 每輪門檻 → 沒過並列出;少一個 → 通過;平台型別增加再多也不算。"""
    import tempfile
    def run(before, after, text=False, **thr):   # 文字輸出只在要看的案例才跑:每案多起一次 lumos(代碼審 r3 通才席)
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            res = _ms_result(heap={"status": "ok", "before": before, "after": after, "classes_seen": {"before": 9000, "after": 9000}})
            _, r, d, rt = _ms_root(td, [_ms_thr("java_growth", **thr)], res, text=text)
            return _ms_verdict(d), r, rt
    v, r, rt = run({"com.sdk.Player": 1, "java.lang.String": 900}, {"com.sdk.Player": 6, "java.lang.String": 5000}, text=True)
    check("SDK 類別 5 輪多 5 個 → 沒過", [x[0] for x in v] == ["threshold_failures"], r.stdout + r.stderr)
    grown = v[0][2].get("grown", []) if v else []
    check("列出增長的類別與增加量,不列平台型別", grown == [{"class": "com.sdk.Player", "delta": 5}], str(grown))
    check("文字輸出印出類別名", "com.sdk.Player" in rt.stdout, rt.stdout)
    v, r, _ = run({"com.sdk.Player": 1}, {"com.sdk.Player": 5})
    check("多 4 個(少一個)→ 通過", [x[0] for x in v] == ["threshold_passed"], r.stdout)
    v, r, _ = run({"byte[]": 10, "androidx.Foo": 1, "kotlin.Bar": 1}, {"byte[]": 99999, "androidx.Foo": 50, "kotlin.Bar": 50})
    check("基本型別陣列與 androidx.、kotlin. 開頭的增加再多也不算", [x[0] for x in v] == ["threshold_passed"], r.stdout)
    v, r, _ = run({"com.sdk.Player": 1}, {"com.sdk.Player": 11}, min_per_cycle=2)
    check("每輪門檻 2:多 10 個 = 5×2 → 沒過", [x[0] for x in v] == ["threshold_failures"], r.stdout)
    v, r, _ = run({"com.sdk.Player": 1}, {"com.sdk.Player": 11}, exclude_prefixes=["com.sdk."])
    check("自訂排除清單蓋掉預設:排除 com.sdk. 後通過", [x[0] for x in v] == ["threshold_passed"], r.stdout)
    v, r, _ = run({}, {"com.sdk.New": 5})
    check("第一份沒有、第二份有 5 個的類別算增加 5", [x[0] for x in v] == ["threshold_failures"], r.stdout)
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        res = _ms_result(heap={"status": "ok", "before": {"a.b": 1}, "after": {"a.b": 6}, "classes_seen": {"before": 9, "after": 9}, "class_names": "raw"})
        _, r, _d, rt = _ms_root(td, [_ms_thr("java_growth")], res)
        check("類別名沒還原時文字輸出標明(沒給 R8 mapping)", "類別名未還原" in rt.stdout, rt.stdout)


def t_android_memstab_instance_limit():
    """S3:宣告類別在第二份快照超過上限 → 沒過並印類別名與實例數;只在第一份有 → 算 0;兩份都沒有 → 跳過並說可能拼錯或混淆。"""
    import tempfile
    def run(before, after, mx=1, text=False):
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            res = _ms_result(heap={"status": "ok", "before": before, "after": after, "classes_seen": {"before": 9000, "after": 9000}})
            _, r, d, rt = _ms_root(td, [_ms_thr("instances", **{"class": "com.sdk.Player", "max": mx})], res, text=text)
            return _ms_verdict(d), r, rt
    v, r, rt = run({"com.sdk.Player": 1}, {"com.sdk.Player": 5}, text=True)
    check("5 個 > 上限 1 → 沒過", [x[0] for x in v] == ["threshold_failures"], r.stdout + r.stderr)
    check("沒過那筆附類別名與實例數", v and v[0][2].get("class") == "com.sdk.Player" and v[0][2].get("count") == 5, str(v))
    check("文字輸出印出類別名與實例數(實例數與上限沒印反)", "com.sdk.Player 有 5 個(上限 1)" in rt.stdout, rt.stdout)
    v, r, _ = run({"com.sdk.Player": 1}, {"com.sdk.Player": 1})
    check("1 個 = 上限 → 通過", [x[0] for x in v] == ["threshold_passed"], r.stdout)
    v, r, _ = run({"com.sdk.Player": 3}, {}, mx=0)
    check("只在第一份有 → 第二份算 0 個 → 通過", [x[0] for x in v] == ["threshold_passed"], r.stdout)
    v, r, _ = run({"com.other.X": 1}, {"com.other.X": 1})
    check("兩份都沒有實例、也沒有類別物件 → 跳過(不是通過)", [x[0] for x in v] == ["threshold_skipped"], r.stdout)
    check("跳過原因提到拼錯或混淆", v and ("拼錯" in v[0][2].get("reason", "") and "混淆" in v[0][2].get("reason", "")), str(v))
    cls = "java.lang.Class<com.sdk.Player>"
    v, r, _ = run({cls: 1}, {cls: 1}, mx=0)
    check("沒有實例但有類別物件(載入過、實例都釋放了)→ 算 0 個 → 通過(2026-10-24 實驗室正常版)", [x[0] for x in v] == ["threshold_passed"]
          and v[0][2].get("count") == 0, str(v))


def t_android_memstab_peak_vitals_floor():
    """S4:依 total_mem_mb 與 category 照官方區間(含下界不含上界)查前景上限;超過 → 沒過;區間外 → 跳過並說原因。"""
    import tempfile
    GB = 1024 * 1024   # KB
    cases = [(7213, "app", 2.25 * GB + 1, "threshold_failures"),    # SM-X710 實測 MemTotal 約 7213 MB → 6800到9216 級 2.25 GB
             (7213, "app", 2.25 * GB, "threshold_passed"),
             (6800, "app", 2.25 * GB + 1, "threshold_failures"),    # 下界含:6800 落 6800到9216 級
             (6799, "app", 2.25 * GB, "threshold_passed"),          # 6799 落 4800到6800 級(也是 2.25)
             (4799, "app", 2.0 * GB + 1, "threshold_failures"),     # 3200到4800 級 2.00 GB
             (4800, "game", 2.75 * GB, "threshold_passed"),         # 遊戲 4800到6800 級 2.75 GB
             (4800, "game", 2.75 * GB + 1, "threshold_failures"),
             (3199, "app", 99 * GB, "threshold_skipped"),           # 低於 3200 沒有官方數字
             (18432, "app", 99 * GB, "threshold_skipped")]          # 至少 18432 沒有官方數字
    for mem, cat, peak, want in cases:
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            ct = dict(_ms_result()["cycle_trace"], peak_anon_swap_kb=peak)
            res = _ms_result(total_mem_mb=mem, category=cat, cycle_trace=ct)
            _, r, d, _ = _ms_root(td, [_ms_thr("peak_vitals")], res, text=False)
            v = _ms_verdict(d)
            check(f"{mem} MB {cat} 峰值 {peak / GB:.4f} GB → {want}", [x[0] for x in v] == [want], r.stdout + r.stderr)
            if want == "threshold_skipped":
                check("跳過說沒有官方數字", "官方" in v[0][2].get("reason", ""), str(v))


def t_android_memstab_exits():
    """S5:新增紀錄裡有崩潰、原生崩潰、ANR、低記憶體被殺、記憶體上限,或三次 pid 不一樣 → 沒過並印種類;只有其他原因 → 通過並回報。"""
    import tempfile
    def run(new, pids=(100, 100, 100), text=False):
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            res = _ms_result(exits={"status": "ok", "new": new}, pids={"status": "ok", "values": list(pids)})
            _, r, d, rt = _ms_root(td, [_ms_thr("exits")], res, text=text)
            return _ms_verdict(d), r, rt
    for typ in ("crash", "native_crash", "anr", "low_memory", "memory_limiter"):
        v, r, rt = run([{"type": typ, "reason": 4, "pid": 100, "timestamp": "2026-10-24 02:37:24.652", "desc": "x"}], text=True)
        check(f"新增一筆 {typ} → 沒過", [x[0] for x in v] == ["threshold_failures"], r.stdout + r.stderr)
        check(f"{typ} 印出種類", typ in rt.stdout, rt.stdout)
    v, r, rt = run([{"type": "other", "reason": 10, "pid": 100, "timestamp": "2026-10-24 02:37:24.652", "desc": "user"}], text=True)
    check("只有使用者要求那種 → 通過", [x[0] for x in v] == ["threshold_passed"], r.stdout)
    check("通過那筆仍回報其他原因的紀錄", v and v[0][2].get("other") == 1, str(v))
    check("文字輸出也逐條印達標那筆(S5 要回報其他原因的結束紀錄)", "[達標] pkg.Leak#cycle exits:只有 1 筆其他原因的結束紀錄" in rt.stdout, rt.stdout)
    v, r, _ = run([], pids=(100, 100, 222))
    check("三次 pid 不一樣 → 沒過", [x[0] for x in v] == ["threshold_failures"], r.stdout)


def t_android_memstab_strictmode():
    """S7:有違規 → 沒過;設定沒宣告 strictmode(收集腳本記 unsupported)或日誌串流中斷(failed)→ 跳過。"""
    import tempfile
    def run(sm):
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            _, r, d, _ = _ms_root(td, [_ms_thr("strictmode")], _ms_result(strictmode=sm), text=False)
            return _ms_verdict(d), r
    v, r = run({"status": "ok", "violations": [{"type": "LeakedClosableViolation"}]})
    check("一筆違規 → 沒過", [x[0] for x in v] == ["threshold_failures"], r.stdout + r.stderr)
    v, r = run({"status": "ok", "violations": []})
    check("零筆且收得到 → 通過", [x[0] for x in v] == ["threshold_passed"], r.stdout)
    v, r = run({"status": "unsupported", "reason": "設定沒宣告 strictmode"})
    check("沒宣告 → 跳過", [x[0] for x in v] == ["threshold_skipped"], r.stdout)
    v, r = run({"status": "failed", "reason": "日誌串流中斷"})
    check("串流中斷 → 跳過(不是通過)", [x[0] for x in v] == ["threshold_skipped"], r.stdout)


def t_android_memstab_frozen_frame():
    """S8:凍結幀 > 0 → 沒過;設了 max_block_ms 而最長阻塞超過 → 沒過;沒設只回報;frames 欄位是 0 → 跳過。"""
    import tempfile
    def run(ct, **thr):
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            full = dict(_ms_result()["cycle_trace"], **ct)
            _, r, d, _ = _ms_root(td, [_ms_thr("frozen", **thr)], _ms_result(cycle_trace=full), text=False)
            return _ms_verdict(d), r
    v, r = run({"frozen_frames": 1})
    check("一幀超過 700ms → 沒過", [x[0] for x in v] == ["threshold_failures"], r.stdout + r.stderr)
    v, r = run({"frozen_frames": 0, "max_main_block_ms": 650})
    check("沒設阻塞上限、最長 650ms → 通過並回報", [x[0] for x in v] == ["threshold_passed"] and v[0][2].get("max_main_block_ms") == 650, str(v))
    v, r = run({"frozen_frames": 0, "max_main_block_ms": 650}, max_block_ms=500)
    check("設了 500ms、最長 650ms → 沒過", [x[0] for x in v] == ["threshold_failures"], r.stdout)
    v, r = run({"frozen_frames": 0, "frames": 0})
    check("frames 是 0(沒錄到幀)→ 跳過", [x[0] for x in v] == ["threshold_skipped"], r.stdout)


def t_android_memstab_source_not_ok_skipped():
    """S11:來源 status 不是 ok、欄位缺、值是 -1 或不是有限數 → 跳過不通過;driver 不是 ok → 需要完整 N 輪的五種跳過,exits 與 strictmode 照判。"""
    import tempfile
    all_checks = [_ms_thr("native_unreachable"), _ms_thr("java_growth"), _ms_thr("instances", **{"class": "com.sdk.Player", "max": 9}),
                  _ms_thr("peak_vitals"), _ms_thr("exits"), _ms_thr("strictmode"), _ms_thr("frozen")]
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        res = _ms_result(driver={"status": "failed", "reason": "FAILURES!!!"},
                         exits={"status": "ok", "new": [{"type": "crash", "reason": 4, "pid": 100, "timestamp": "t", "desc": "x"}]})
        _, r, d, _ = _ms_root(td, all_checks, res, text=False)
        got = {c: k for k, c, _ in _ms_verdict(d)}
        check("前置:七條都有判定", len(got) == 7, str(got))
        check("driver 失敗:五種需要完整 N 輪的跳過",
              all(got.get(c) == "threshold_skipped" for c in ("native_unreachable", "java_growth", "instances", "peak_vitals", "frozen")), str(got))
        check("driver 失敗:exits 照判(量測輪崩潰 → 沒過)", got.get("exits") == "threshold_failures", str(got))
        check("driver 失敗:strictmode 照判", got.get("strictmode") == "threshold_passed", str(got))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        res = _ms_result(pids={"status": "ok", "values": [100, 100, 222]},
                         exits={"status": "ok", "new": [{"type": "crash", "reason": 4, "pid": 100, "timestamp": "t", "desc": "x"}]})
        _, r, d, _ = _ms_root(td, all_checks, res, text=False)
        got = {c: k for k, c, _ in _ms_verdict(d)}
        check("行程換過(中途崩潰後被重啟,2026-10-24 實驗室):五種需要完整 N 輪的跳過",
              all(got.get(c) == "threshold_skipped" for c in ("native_unreachable", "java_growth", "instances", "peak_vitals", "frozen")), str(got))
        check("行程換過:exits 照判沒過", got.get("exits") == "threshold_failures", str(got))
    bad = [("unreachable", {"status": "failed", "reason": "掃描逾時"}, "native_unreachable"),
           ("unreachable", {"status": "ok", "before": {"bytes": 0, "allocations": 0}, "after": {"bytes": float("nan"), "allocations": 0}}, "native_unreachable"),
           ("unreachable", {"status": "ok", "before": {"bytes": 0, "allocations": 0}, "after": {"bytes": True, "allocations": 0}}, "native_unreachable"),
           ("heap", {"status": "unsupported", "reason": "沒宣告測試資料"}, "java_growth"),
           ("cycle_trace", dict(_ms_result()["cycle_trace"], peak_anon_swap_kb=-1), "peak_vitals"),
           ("exits", {"status": "failed", "reason": "沒有全域標頭"}, "exits")]
    for src, val, chk in bad:
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            res = _ms_result(**{src: val})   # NaN 由 _ms_root 的 json.dumps 寫成 NaN 字面
            _, r, d, _ = _ms_root(td, [t for t in all_checks if t["check"] == chk], res, text=False)
            v = _ms_verdict(d)
            check(f"{src}={str(val)[:40]} → {chk} 跳過", [x[0] for x in v] == ["threshold_skipped"], r.stdout + r.stderr)
            check(f"{src} 跳過附原因", v and v[0][2].get("reason"), str(v))


def t_android_memstab_check_compat():
    """S13:沒寫 check 的條目照舊對 Macrobenchmark 結果檔判、結果不變;不認得的 check、缺欄位、門檻不是有限數 → 回 2;
    沒給 --stability 時 check 條目跳過;check 條目沒過時文字輸出不因缺 metric 出錯。"""
    import json, tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        root, r, d, rt = _mb_thr_root(td, [_mb_scroll("pkg.Flow", 3.6)], [_mb_thr(), _ms_thr("exits")])
        legacy = [x for x in d.get("threshold_failures", []) if not x.get("check")]
        check("舊條目照舊判沒達、附現值", len(legacy) == 1 and legacy[0].get("current") == 3.6, r.stdout + r.stderr)
        skipped = [x for x in d.get("threshold_skipped", []) if x.get("check") == "exits"]
        check("沒給 --stability:check 條目跳過並說原因", len(skipped) == 1 and "stability" in skipped[0].get("reason", ""), r.stdout)
        check("兩種條目並存時文字輸出回 0", rt.returncode == 0, rt.stderr)
    for bad, why in ((_ms_thr("leakz"), "不認得的 check"), (_ms_thr("instances", max=1), "instances 缺 class"),
                     (_ms_thr("instances", **{"class": "c"}), "instances 缺 max"),
                     (_ms_thr("native_unreachable", max_bytes=float("inf")), "門檻不是有限數"),
                     (_ms_thr("exits", decided_at="2026-13-40"), "日期不是真的日期"),
                     (_ms_thr("exits", contract=None), "缺 contract")):
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            root = Path(td)
            (root / ".lumos").mkdir()
            (root / ".lumos" / "macrobench-thresholds.json").write_text(json.dumps({"version": 1, "thresholds": [bad]}), encoding="utf-8")
            (root / "s.json").write_text(json.dumps(_ms_result()), encoding="utf-8")
            r = _mb_run(root, "--stability", str(root / "s.json"))
            check(f"{why} → 回 2 並印擋下", r.returncode == 2 and "擋下" in r.stderr, r.stdout + r.stderr)
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        _, r, d, rt = _ms_root(td, [_ms_thr("exits")], _ms_result(exits={"status": "ok", "new": [
            {"type": "anr", "reason": 6, "pid": 100, "timestamp": "t", "desc": "x"}]}))
        check("check 條目沒過時文字輸出回 0、印 check 名", rt.returncode == 0 and "exits" in rt.stdout and "Traceback" not in rt.stderr,
              rt.stdout + rt.stderr)


def t_android_memstab_stability_config():
    """S14:沒有 .lumos/macrobench.json、或只有 stability 段沒有 results_dirs 時照樣判 check 條目;
    只有 stability 段時 --update-baseline 說沒有結果目錄、回 0;結果檔讀不了或不是 JSON → 回 2 擋下。"""
    import json, tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        _, r, d, _ = _ms_root(td, [_ms_thr("exits")], _ms_result(), text=False)
        check("沒有 macrobench.json 也判", [x[0] for x in _ms_verdict(d)] == ["threshold_passed"], r.stdout + r.stderr)
    stab = {"stability": {"package": "com.example.mblab", "scenario": "pkg.Leak#cycle", "driver": "x {{CYCLES}}",
                          "warmup": 2, "cycles": 5}}
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        root, r, d, _ = _ms_root(td, [_ms_thr("exits")], _ms_result(), config=stab)
        check("只有 stability 段也判", [x[0] for x in _ms_verdict(d)] == ["threshold_passed"], r.stdout + r.stderr)
        u = _mb_run(root, "--update-baseline")
        check("只有 stability 段:--update-baseline 說沒有結果目錄、回 0", u.returncode == 0 and "results_dirs" in u.stdout, u.stdout + u.stderr)
        c = _mb_run(root, "--check-config")
        check("--check-config 設定合格 → 回 0", c.returncode == 0, c.stdout + c.stderr)
    for bad, why in (({"stability": dict(stab["stability"], cycles=0)}, "cycles 是 0"),
                     ({"stability": dict(stab["stability"], warmup=0)}, "warmup 是 0"),
                     ({"stability": dict(stab["stability"], package="com.x; rm -rf /")}, "套件名有怪字元"),
                     ({"stability": dict(stab["stability"], category="toy")}, "category 不是 app 或 game"),
                     ({"stability": dict(stab["stability"], test_data=True)}, "test_data 沒署名日期")):
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            root = Path(td)
            (root / ".lumos").mkdir()
            (root / ".lumos" / "macrobench.json").write_text(json.dumps(bad), encoding="utf-8")
            c = _mb_run(root, "--check-config")
            check(f"--check-config:{why} → 回 2 擋下", c.returncode == 2 and "擋下" in c.stderr, c.stdout + c.stderr)
    for content, why in (("{not json", "不是 JSON"), (None, "檔案不存在"), ("[1, 2]", "最外層不是物件")):
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            root = Path(td)
            (root / ".lumos").mkdir()
            (root / ".lumos" / "macrobench-thresholds.json").write_text(json.dumps({"version": 1, "thresholds": [_ms_thr("exits")]}), encoding="utf-8")
            if content is not None:
                (root / "s.json").write_text(content, encoding="utf-8")
            r = _mb_run(root, "--stability", str(root / "s.json"))
            check(f"結果檔{why} → 回 2 擋下", r.returncode == 2 and "擋下" in r.stderr, r.stdout + r.stderr)


def _ms_sql(name, setup):
    """拿 Python 內建 sqlite3 照 Perfetto 文件建同名的表,跑工具鏈範本裡的查詢;範本不在回 None。"""
    import sqlite3
    tpl = Path(GRAPHCTL).resolve().parent / "templates" / name
    if not tpl.is_file():
        return None
    db = sqlite3.connect(":memory:")
    db.executescript("create table process(upid integer primary key, pid int, name text);"
                     "create table thread(utid integer primary key, tid int, name text, upid int);"
                     "create table thread_track(id integer primary key, utid int);"
                     "create table slice(id integer primary key, ts int, dur int, track_id int, name text, depth int, parent_id int);"
                     "create table process_counter_track(id integer primary key, upid int, name text);"
                     "create table counter(id integer primary key, ts int, track_id int, value real);"
                     "create table actual_frame_timeline_slice(id integer primary key, ts int, dur int, upid int);"
                     "create table heap_graph_class(id integer primary key, name text);"
                     "create table heap_graph_object(id integer primary key, upid int, type_id int, reachable int);"
                     "create table heap_profile_allocation(id integer primary key, ts int, upid int, heap_name text, callsite_id int, count int, size int);"
                     "create table stack_profile_callsite(id integer primary key, depth int, parent_id int, frame_id int);"
                     "create table stack_profile_frame(id integer primary key, name text, mapping int, rel_pc int);"
                     "create table stack_profile_mapping(id integer primary key, name text);"
                     "create table stats(name text, idx int, severity text, source text, value int);"
                     "insert into process values (1, 100, 'com.lab'), (2, 200, 'com.other');"
                     "insert into thread values (1, 100, 'com.lab', 1), (2, 101, 'RenderThread', 1), (3, 200, 'com.other', 2);"
                     "insert into thread_track values (1, 1), (2, 2), (3, 3);"
                     "insert into process_counter_track values (1, 1, 'mem.rss.anon'), (2, 1, 'mem.swap'), (3, 2, 'mem.rss.anon');")
    db.executescript(setup)
    sql = tpl.read_text(encoding="utf-8").replace("__PROCESS__", "com.lab")
    return db.execute(sql).fetchall()


def t_android_memstab_cycle_query():
    """S9:追蹤檔查詢一列:cycle、匿名常駐加 swap 最大值(swap 取之前最近一次)、凍結幀(有幀時間線用幀時間線)、主執行緒最長最上層區段、幀數;量不到 -1。"""
    MB, ms = 1024 * 1024, 1_000_000
    setup = (f"insert into counter(ts, track_id, value) values (0, 2, {10 * MB}), (100, 1, {100 * MB}), (200, 1, {150 * MB}),"
             f" (300, 2, {40 * MB}), (400, 1, {120 * MB}), (500, 3, {999 * MB});"   # 別的行程那筆 999 MB 不能算進來
             f"insert into actual_frame_timeline_slice(ts, dur, upid) values (0, {16 * ms}, 1), (100, {701 * ms}, 1), (200, {700 * ms}, 1),"
             f" (300, {900 * ms}, 2);"   # 別的行程的凍結幀不算;剛好 700ms 不算凍結
             f"insert into slice(ts, dur, track_id, name, depth) values (0, {650 * ms}, 1, 'activityStart', 0), (0, {600 * ms}, 1, 'inflate', 1),"
             f" (0, {2000 * ms}, 2, 'DrawFrame', 0), (0, {3000 * ms}, 3, 'other', 0);")
    rows = _ms_sql("android-stability-cycle.sql", setup)
    check("前置:範本在", rows is not None)
    if rows is None:
        return
    check("恰好一列、第一欄是字串 cycle", len(rows) == 1 and rows[0][0] == "cycle", str(rows))
    _key, peak, frozen, block, frames = rows[0]
    # 峰值:200 那點 anon 150 MB 配之前最近的 swap 10 MB = 160 MB;400 那點 120 + 40 = 160 MB;取最大 160 MB
    check("峰值 = anon 加之前最近一次 swap 的最大值,只算這個 App", peak == 160 * 1024, str(rows))
    check("凍結幀只算超過 700ms、只算這個 App", frozen == 1, str(rows))
    check("主執行緒最長最上層區段 650ms(RenderThread 與別的行程不算、子區段不算)", block == 650, str(rows))
    check("幀數 = 這個 App 的幀時間線筆數", frames == 3, str(rows))
    rows = _ms_sql("android-stability-cycle.sql",
                   f"insert into slice(ts, dur, track_id, name, depth) values (0, {800 * ms}, 1, 'Choreographer#doFrame 12345', 0),"
                   f" (900, {16 * ms}, 1, 'Choreographer#doFrame 12346', 0);")
    check("沒有幀時間線時用名稱以 Choreographer#doFrame 開頭的區段(帶幀號也認)", rows and rows[0][2] == 1 and rows[0][4] == 2, str(rows))
    check("沒有記憶體計數 → 峰值 -1", rows and rows[0][1] == -1, str(rows))
    rows = _ms_sql("android-stability-cycle.sql", "")
    check("什麼都沒有 → 峰值 -1、阻塞 -1、幀數 0", rows == [("cycle", -1, 0, -1, 0)], str(rows))


def _ms_stat_names(rows, width):
    """查詢輸出裡的 stat 列 → {統計名: 值}(第一欄 stat、第二欄 hex 統計名、最後一欄值,兩支查詢同一格式)。"""
    return {bytes.fromhex(r[1]).decode("utf-8"): r[width - 1] for r in rows if r[0] == "stat" and len(r) == width}


_MS_LOSS_STATS = (("traced_buf_chunks_overwritten", "info"), ("traced_buf_chunks_discarded", "info"), ("ftrace_cpu_overrun_delta", "info"),
                  ("long_trace_mode_bytes_overwritten", "data_loss"), ("config_write_into_file_no_flush", "error"))


def t_android_memstab_cycle_data_loss():
    """S2:量測錄製檔掉了資料(stats 的 error/data_loss 非 0,或循環緩衝區被蓋、被丟、核心 ftrace 溢位這三個 info 級計數非 0)時,
    循環查詢在 cycle 那列之後多輸出 stat 列(格式跟原生配置排行查詢一樣:第一欄 stat、第二欄 hex 統計名、值在最後一欄);
    每一個遺失計數各自非 0 都要輸出;沒有遺失、或 info 級的其他計數、或值是 0 時不輸出;同名跨 idx 加總;
    收集腳本看到 stat 列就把 cycle_trace 判 failed 並列出名字與值(2026-12-04 實機:舊設定錄 60 秒前 40 秒被蓋掉,最長卡頓從 12ms 變 5ms)。"""
    import tempfile
    for name, sev in _MS_LOSS_STATS:   # 每個名字單獨非 0:清單少一個就紅(代碼審 r1 整合席:原本只給 0,拿掉一個名字測試照綠)
        rows = _ms_sql("android-stability-cycle.sql",
                       f"insert into stats(name, idx, severity, source, value) values ('{name}', 0, '{sev}', 'trace', 3), ('{name}', 1, '{sev}', 'trace', 4),"
                       " ('traced_buf_bytes_written', 0, 'info', 'trace', 123456), ('traced_buf_chunks_read', NULL, 'info', 'trace', 0);")
        check("前置:範本在", rows is not None)
        if rows is None:
            return
        check(f"{name} 非 0 → 第一列照舊是 cycle", rows and rows[0][0] == "cycle", str(rows))
        check(f"{name}({sev})非 0 → 只輸出它一列 stat、跨 idx 加總成 7", _ms_stat_names(rows, 5) == {name: 7} and len(rows) == 2, str(rows))
    rows = _ms_sql("android-stability-cycle.sql", "insert into stats(name, idx, severity, source, value) values"
                   " ('traced_buf_chunks_overwritten', 0, 'info', 'trace', 0), ('config_write_into_file_no_flush', NULL, 'error', 'trace', 0),"
                   " ('traced_buf_bytes_written', 0, 'info', 'trace', 123456);")
    check("值都是 0、其他 info 級計數 → 只有 cycle 一列", rows and len(rows) == 1 and rows[0][0] == "cycle", str(rows))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        fake = Path(td) / "fake"
        fake.mkdir()
        (fake / "tp_cycle_loss").write_text(f'"stat","{"traced_buf_chunks_overwritten".encode().hex().upper()}",0,0,4680\n', encoding="utf-8")
        r, d, _ = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        ct = d.get("cycle_trace", {})
        check("錄製檔掉了資料 → cycle_trace failed", ct.get("status") == "failed", str(ct) + r.stderr)
        check("原因列出掉資料的統計名字與值(hex 解回來)", "traced_buf_chunks_overwritten=4680" in ct.get("reason", ""), str(ct))
    for bad in ('"stat","ZZ",0,0,5\n', f'"stat","{"traced_buf_chunks_overwritten".encode().hex().upper()}",0,0,2.500000\n'):
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:   # stat 列的 hex 或數字壞掉:判 failed,不讓整支收集崩潰、結果檔照寫(代碼審 r2 邊界席、正確性席、通才席)
            fake = Path(td) / "fake"
            fake.mkdir()
            (fake / "tp_cycle_loss").write_text(bad, encoding="utf-8")
            r, d, _ = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
            ct = d.get("cycle_trace", {})
            check(f"stat 列壞掉({bad.strip()})→ 結果檔照寫、cycle_trace failed 說看不懂", ct.get("status") == "failed" and "看不懂" in ct.get("reason", ""), str(ct) + r.stderr[-300:])
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:   # 分析程式回非 0、或輸出沒有 cycle 列:各自都判算不了(代碼審 r2 逐行改壞)
        ns = _ms_collector_ns(td)
        for rc_, rows_ in ((1, [["cycle", "1", "0", "1", "1"]]), (0, [["stat", "00", "0", "0", "1"]]), (0, [])):
            ns["tp_rows"] = lambda *a, rc_=rc_, rows_=rows_, **kw: (rc_, rows_, "boom")
            got = ns["cycle_numbers"]("/x/cycle.pftrace", "com.lab")
            check(f"分析程式回 {rc_}、列 {rows_} → 算不了", got[0] is None and "算不了" in (got[1] or ""), str(got))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        r, d, _ = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        check("沒有遺失列 → cycle_trace 照舊 ok", d.get("cycle_trace", {}).get("status") == "ok", str(d.get("cycle_trace")) + r.stderr)


def t_android_memstab_loss_rule_shared():
    """S5:量測與原生配置排行兩支查詢判「錄製掉了資料」用同一條規則、同一種列格式;收集腳本兩段用同一支函式把 stat 列變成原因
    (代碼審 r1 架構對齊席:原本兩套規則與格式並存,一邊加名單另一邊沒跟上就一邊判掉資料、一邊照採)。"""
    import tempfile
    quiet = (("traced_buf_bytes_written", "info"), ("heapprofd_unwind_samples", "info"),
             ("ftrace_cpu_overrun_begin", "info"), ("ftrace_cpu_overrun_end", "info"))   # 溢位的 begin/end 是核心累計值,開錄前別人留下的也算進去;只看這次錄製期間的 delta(代碼審 r2 正確性席)
    for name, sev in [*_MS_LOSS_STATS, *quiet]:
        cyc = _ms_sql("android-stability-cycle.sql", f"insert into stats(name, idx, severity, source, value) values ('{name}', 0, '{sev}', 'trace', 5);")
        nat = _ms_native([], stats=[(name, sev, 5)])
        check("前置:兩支範本都在", cyc is not None and nat is not None)
        if cyc is None or nat is None:
            return
        check(f"{name}({sev})=5:兩支查詢判得一樣", set(_ms_stat_names(cyc, 5)) == set(nat["stats"]), f"{cyc} {nat}")
        want = {name} if (name, sev) in _MS_LOSS_STATS else set()
        check(f"{name}({sev})=5:{'算' if want else '不算'}掉資料", set(_ms_stat_names(cyc, 5)) == want and set(nat["stats"]) == want, f"{cyc} {nat}")
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        ns = _ms_collector_ns(td)
        hx = "traced_buf_chunks_discarded".encode().hex().upper()
        rows7 = [["site", "00", "00", "00", "1", "0", "5"], ["stat", hx, "", "", "0", "0", "9"]]
        rows5 = [["cycle", "1", "0", "1", "1"], ["stat", hx, "0", "0", "9"]]
        check("同一支函式解兩種寬度的 stat 列", ns["loss_reason"](rows7, 7) == ns["loss_reason"](rows5, 5) and "traced_buf_chunks_discarded=9" in ns["loss_reason"](rows5, 5),
              f"{ns['loss_reason'](rows7, 7)} | {ns['loss_reason'](rows5, 5)}")
        check("沒有 stat 列 → None", ns["loss_reason"]([["cycle", "1", "0", "1", "1"]], 5) is None)
        check("原因截在 300 字內", len(ns["loss_reason"]([["stat", ("x" * 40).encode().hex(), "0", "0", "1"]] * 20, 5)) <= 300)
        # 逐行改壞補的邊界(代碼審 r2:連兩輪測試缺口,對新判斷逐行改壞;下面每條各殺一個存活)
        other = [["stat", hx, "", "", "0", "0", "9"]]   # 寬度不對的 stat 列(另一支查詢的格式)不算
        check("寬度對不上的 stat 列不認", ns["loss_reason"](other, 5) is None, str(ns["loss_reason"](other, 5)))
        two = [["stat", "a".encode().hex(), "0", "0", "1"], ["stat", "名稱".encode().hex(), "0", "0", "2"]]
        check("多個名字用頓號隔開、非 ASCII 名字照 UTF-8 解回", "a=1、名稱=2" in (ns["loss_reason"](two, 5) or ""), str(ns["loss_reason"](two, 5)))
    for q, w in (("android-stability-cycle.sql", 5), ("android-stability-native.sql", 7)):   # 值是 1 也算;同名跨列加總(兩支都要)
        rows = _ms_sql(q, "insert into stats(name, idx, severity, source, value) values ('traced_buf_chunks_discarded', 0, 'info', 'trace', 1),"
                          " ('traced_buf_chunks_overwritten', 0, 'info', 'trace', 3), ('traced_buf_chunks_overwritten', 1, 'info', 'trace', 4);")
        check(f"{q}:值 1 也輸出、同名跨列加總成 7", _ms_stat_names(rows or [], w) == {"traced_buf_chunks_discarded": 1, "traced_buf_chunks_overwritten": 7}, str(rows))


def t_android_memstab_record_template_complete():
    """S1:收集腳本推上裝置的量測錄製設定要錄叫醒(sched_waking、sched_wakeup_new)與時脈(cpu_frequency 事件、sys_stats 每 500ms 輪詢),
    開 compact_sched,並用 write_into_file 邊錄邊寫檔(每 2.5 秒寫、每 10 秒 flush)、檔案上限照錄製上限算(S7,短錄製取下限 1GiB);佔位都換掉。
    (2026-12-04 實機:舊設定只放 64MB 循環緩衝區,錄久了前段被蓋掉;Perfetto 官方長錄製建議 write_into_file)"""
    import re, tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        r, _, _ = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD, stability={"max_record_s": 7})
        cfg_file = Path(td) / "proj" / ".lumos" / "artifacts" / "android" / "run1" / "record.pbtxt"
        check("前置:收集腳本留下了本機那份錄製設定", cfg_file.is_file(), r.stderr[-300:])
        if not cfg_file.is_file():
            return
        cfg = cfg_file.read_text(encoding="utf-8")
        body = "\n".join(x for x in cfg.splitlines() if not x.lstrip().startswith("#"))
        for ev in ("sched/sched_switch", "sched/sched_waking", "sched/sched_wakeup_new", "power/cpu_frequency"):
            check(f"錄 {ev} 事件", body.count(f'ftrace_events: "{ev}"') == 1, body)
        check("開 compact_sched", re.search(r"compact_sched\s*\{\s*enabled:\s*true\s*\}", body) is not None, body)
        check("sys_stats 每 500ms 輪詢時脈", re.search(r'name:\s*"linux\.sys_stats"', body) is not None and "cpufreq_period_ms: 500" in body, body)
        check("邊錄邊寫檔", re.search(r"^write_into_file:\s*true\s*$", body, re.M) is not None, body)
        check("每 2.5 秒寫檔", re.search(r"^file_write_period_ms:\s*2500\s*$", body, re.M) is not None, body)
        check("每 10 秒 flush(沒設時 stats 會報 config_write_into_file_no_flush)", re.search(r"^flush_period_ms:\s*10000\s*$", body, re.M) is not None, body)
        check("錄 7 秒 → 檔案上限取下限 1GiB", re.search(r"^max_file_size_bytes:\s*1073741824\s*$", body, re.M) is not None, body)
        check("錄製上限照 max_record_s(7 秒 → 7000 毫秒)", re.search(r"^duration_ms:\s*7000\s*$", body, re.M) is not None, body)
        check("佔位都換掉、套件名換進去", "__" not in body and 'atrace_apps: "com.lab"' in body, body)


def _ms_pull_interrupted_cases(ns, stop, calls, rec, run_dir, target):
    """S4 的中斷那半:拉到一半按 Ctrl-C 或收到 SIGTERM 時,例外照樣往上丟,本機半截檔也要刪、裝置端照刪、捷徑不刪(代碼審 r3 邊界席)。"""
    for exc in (KeyboardInterrupt, ns["Terminated"]):   # 拉到一半按 Ctrl-C 或收到 SIGTERM:例外照樣往上丟,半截檔也要刪(代碼審 r3 邊界席)
        def adb_interrupted(*args, timeout=None, exc=exc):
            calls.append((args, timeout))
            if args and args[0] == "pull":
                Path(args[2]).write_text("half", encoding="utf-8")
                raise exc()
            return 0, "", ""
        ns["adb"] = adb_interrupted
        raised = None
        try:
            stop([True, False, False, False])
        except BaseException as e:
            raised = e
        check(f"拉檔途中被中斷({exc.__name__})→ 例外照樣往上丟", isinstance(raised, exc), repr(raised))
        check(f"拉檔途中被中斷({exc.__name__})→ 本機半截檔刪掉", not (run_dir / "cycle.pftrace").exists(), str(list(run_dir.iterdir())))
        shells = []
        ns["shell"] = lambda cmd, timeout=None, shells=shells: shells.append(cmd) or (0, "", "")
        try:
            stop([True, False, False, False])
        except BaseException:
            pass
        check(f"拉檔途中被中斷({exc.__name__})→ 裝置上的設定與錄製檔照刪", any(c.startswith("rm -f ") and rec[2] in c for c in shells), str(shells))
        ns["shell"] = lambda cmd, timeout=None: (0, "", "")
    (run_dir / "cycle.pftrace").symlink_to(target)
    ns["adb"] = adb_interrupted
    try:
        stop([True, False, False, False])
    except BaseException:
        pass
    check("拉檔途中被中斷、本機那個名字是捷徑 → 不刪捷徑、也不動它指的檔", (run_dir / "cycle.pftrace").is_symlink() and target.read_text(encoding="utf-8") == "half",
          str(list(run_dir.iterdir())))


def t_android_memstab_trace_pull_long_timeout():
    """S4:量測那段拉回錄製檔用長逾時(T_LONG,完整錄下來每分鐘約 200MB);拉檔失敗時本機留下的半截檔刪掉(代碼審 r1 資源席)。"""
    import tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        ns = _ms_collector_ns(td)
        ns["shell"] = lambda cmd, timeout=None: (0, "", "")
        calls, pull_rc = [], [0]
        def fake_adb(*args, timeout=ns["T_SHORT"]):
            calls.append((args, timeout))
            if args and args[0] == "pull":
                Path(args[2]).write_text("x", encoding="utf-8")
                return pull_rc[0], "", ""
            return 0, "", ""
        ns["adb"] = fake_adb
        run_dir = Path(td) / "run"
        run_dir.mkdir()
        rec = ("4321", "/data/misc/perfetto-configs/c.pbtxt", "/data/misc/perfetto-traces/t.pftrace")
        def stop(seq, *a, **kw):
            alive = iter(seq)
            ns["perfetto_alive"] = lambda pid, tries=3: next(alive)
            calls.clear()
            return ns["stop_record"](rec, str(run_dir), *a, **kw)
        got, why = stop([True, False, False, False])
        pulls = [t for a, t in calls if a and a[0] == "pull"]
        check("前置:拉回了錄製檔", got is not None and len(pulls) == 1, f"{got} {why} {calls}")
        check("拉檔成功 → 回傳的本機檔留著(不被半截檔清理刪掉)", got is not None and Path(got).is_file(), f"{got} {list(run_dir.iterdir())}")
        Path(got).unlink()
        check("量測那段拉錄製檔用長逾時 T_LONG,不是一般的 T_SHORT", pulls == [ns["T_LONG"]] and ns["T_LONG"] > ns["T_SHORT"], str(calls))
        pull_rc[0] = 1
        got, why = stop([True, False, False, False])
        check("拉檔失敗 → 不採用、本機半截檔刪掉", got is None and "拉不回" in why and not (run_dir / "cycle.pftrace").exists(), f"{got} {why} {list(run_dir.iterdir())}")
        def adb_nofile(*args, timeout=None):   # 拉檔回 0 卻沒有檔案、或失敗時根本沒寫出檔案(代碼審 r2 逐行改壞)
            calls.append((args, timeout))
            return (pull_rc[0], "", "")
        ns["adb"] = adb_nofile
        for rc_ in (0, 1):
            pull_rc[0] = rc_
            try:
                got, why = stop([True, False, False, False])
                check(f"拉檔回 {rc_} 但沒有檔案 → 不採用、不崩潰", got is None and "拉不回" in why, f"{got} {why}")
            except OSError as e:
                check(f"拉檔回 {rc_} 但沒有檔案 → 不採用、不崩潰", False, repr(e))
        target = Path(td) / "keep.pftrace"
        target.write_text("keep", encoding="utf-8")
        (run_dir / "cycle.pftrace").symlink_to(target)
        pull_rc[0] = 1
        got, why = stop([True, False, False, False])
        check("拉檔失敗時本機那個名字是捷徑 → 不刪捷徑、也不動它指的檔", got is None and (run_dir / "cycle.pftrace").is_symlink() and target.read_text(encoding="utf-8") == "keep",
              f"{got} {why} {list(run_dir.iterdir())}")
        (run_dir / "cycle.pftrace").unlink()
        _ms_pull_interrupted_cases(ns, stop, calls, rec, run_dir, target)


_MS_PRUNE_OLD = 8 * 86400   # 秒:比 7 天多一天,算「舊的」


def _ms_prune_setup(td, runs, receipts=None):
    """在 td 造產物目錄底下的 run 目錄(各放一份 cycle.pftrace,old 的改成 8 天前)與收據目錄(body 是 None 就不放 manifest)。"""
    import json as _json, os, time
    old_ts = time.time() - _MS_PRUNE_OLD
    base = Path(td) / ".lumos" / "artifacts" / "android"
    for run, age in runs.items():
        (base / run).mkdir(parents=True, exist_ok=True)
        p = base / run / "cycle.pftrace"
        p.write_text("x", encoding="utf-8")
        if age == "old":
            os.utime(p, (old_ts, old_ts))
    for name, body in (receipts or {}).items():
        d = Path(td) / ".lumos" / "receipts" / name
        d.mkdir(parents=True, exist_ok=True)
        if body is not None:
            (d / "manifest.json").write_text(body if isinstance(body, str) else _json.dumps(body), encoding="utf-8")
    return base


def _ms_prune(td):
    _ms_collector_ns(td)["prune_old_artifacts"]()


def _ms_prune_man(*paths):
    return {"artifacts": [{"id": f"a{i}", "path": p} for i, p in enumerate(paths)]}


def _ms_prune_cases_age_and_refs():
    """S9:年紀、收據指到檔或目錄、名字開頭相同的 run 不受保護。"""
    import os, tempfile, time
    old_ts = time.time() - _MS_PRUNE_OLD
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        base = _ms_prune_setup(td, {"old": "old", "new": "new"})
        _ms_prune(td)
        check("沒有收據:超過 7 天的 cycle.pftrace 刪了", not (base / "old" / "cycle.pftrace").exists())
        check("今天的 cycle.pftrace 沒刪", (base / "new" / "cycle.pftrace").exists())
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        base = _ms_prune_setup(td, {"six": "new"})
        six = base / "six" / "cycle.pftrace"
        os.utime(six, (time.time() - 6 * 86400,) * 2)
        (base / "dirrun" / "cycle.pftrace").mkdir(parents=True)   # 同名的是目錄:不刪、不崩潰
        os.utime(base / "dirrun" / "cycle.pftrace", (old_ts, old_ts))
        try:
            _ms_prune(td)
            check("6 天前的(還不到 7 天)沒刪", six.exists())
            check("名字是 cycle.pftrace 的目錄沒刪", (base / "dirrun" / "cycle.pftrace").is_dir())
        except Exception as e:
            check("名字是 cycle.pftrace 的目錄 → 不崩潰", False, repr(e))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        base = _ms_prune_setup(td, {"kept": "old", "dir": "old", "abs": "old", "run": "old", "run2": "old", "gone": "old"},
                     {"r1": _ms_prune_man(".lumos/artifacts/android/kept/cycle.pftrace"),
                      "r2": _ms_prune_man(".lumos/artifacts/android/dir"),
                      "r3": _ms_prune_man(str(Path(td).resolve() / ".lumos" / "artifacts" / "android" / "abs" / "cycle.pftrace")),
                      "r4": _ms_prune_man(".lumos/artifacts/android/run/"),
                      "nomanifest": None})
        _ms_prune(td)
        check("收據指著的(相對路徑)沒刪", (base / "kept" / "cycle.pftrace").exists())
        check("收據指著它所在的 run 目錄 → 沒刪", (base / "dir" / "cycle.pftrace").exists())
        check("收據用絕對路徑指著的沒刪", (base / "abs" / "cycle.pftrace").exists())
        check("收據指著 run 目錄(結尾帶斜線)→ 沒刪", (base / "run" / "cycle.pftrace").exists())
        check("收據指著 run,不保護名字開頭一樣的 run2", not (base / "run2" / "cycle.pftrace").exists())
        check("沒被指著的照刪(沒有 manifest 的收據目錄不影響)", not (base / "gone" / "cycle.pftrace").exists())


def _ms_prune_cases_bad_manifest():
    """S9:收據 manifest 壞掉的各種形狀:這次不刪錄製檔,快照照刪。"""
    import json as _json, os, tempfile, time
    old_ts = time.time() - _MS_PRUNE_OLD
    for label, body in (("JSON 壞了", "{"), ("沒有 artifacts", {"x": 1}), ("artifacts 項目沒有 path", {"artifacts": [{"id": "a"}]}),
                        ("path 不是字串", {"artifacts": [{"id": "a", "path": 3}]}), ("artifacts 不是清單", {"artifacts": 3}),
                        ("頂層不是物件", [1]), ("不是 UTF-8", "\udcff")):
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            base = _ms_prune_setup(td, {"old": "old"}, {"good": _ms_prune_man(".lumos/artifacts/android/x/cycle.pftrace")})
            d = Path(td) / ".lumos" / "receipts" / "bad"
            d.mkdir(parents=True)
            if body == "\udcff":
                (d / "manifest.json").write_bytes(b'{"artifacts": [{"id": "a", "path": "\xff"}]}')
            else:
                (d / "manifest.json").write_text(body if isinstance(body, str) else _json.dumps(body), encoding="utf-8")
            heap = base / "old" / "heap-before.pftrace"
            heap.write_text("x", encoding="utf-8")
            os.utime(heap, (old_ts, old_ts))
            try:
                _ms_prune(td)
                check(f"有一份收據 manifest {label} → 判不出誰被指著,這次不刪錄製檔", (base / "old" / "cycle.pftrace").exists())
                check(f"manifest {label} 時快照的 7 天規則照舊", not heap.exists())
            except Exception as e:
                check(f"有一份收據 manifest {label} → 不崩潰", False, repr(e))


def _ms_prune_cases_odd_files():
    """S9:沒有讀取權限、捷徑、receipts 不是目錄。"""
    import os, tempfile, time
    old_ts = time.time() - _MS_PRUNE_OLD
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        base = _ms_prune_setup(td, {"old": "old"}, {"locked": _ms_prune_man(".lumos/artifacts/android/old/cycle.pftrace")})
        m = Path(td) / ".lumos" / "receipts" / "locked" / "manifest.json"
        m.chmod(0)   # 讀不了(沒有權限):判不出它指著誰,這次不刪
        try:
            _ms_prune(td)
            check("有一份收據 manifest 沒有讀取權限 → 不崩潰、這次不刪錄製檔", os.geteuid() == 0 or (base / "old" / "cycle.pftrace").exists())
        except Exception as e:
            check("有一份收據 manifest 沒有讀取權限 → 不崩潰", False, repr(e))
        finally:
            m.chmod(0o644)
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        base = _ms_prune_setup(td, {"lnk": "new"})
        target = Path(td) / "elsewhere.pftrace"
        target.write_text("keep", encoding="utf-8")
        os.utime(target, (old_ts, old_ts))
        (base / "lnk" / "cycle.pftrace").unlink()
        (base / "lnk" / "cycle.pftrace").symlink_to(target)
        os.utime(base / "lnk" / "cycle.pftrace", (old_ts, old_ts), follow_symlinks=False)
        _ms_prune(td)
        check("cycle.pftrace 是捷徑 → 不刪捷徑、也不動它指的檔", (base / "lnk" / "cycle.pftrace").is_symlink() and target.exists())
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        base = _ms_prune_setup(td, {"old": "old"})
        rdir = Path(td) / ".lumos" / "receipts"
        rdir.parent.mkdir(parents=True, exist_ok=True)
        rdir.write_text("x", encoding="utf-8")   # receipts 是檔不是目錄:等於沒有收據
        _ms_prune(td)
        check("receipts 不是目錄 → 當沒有收據,舊錄製檔照刪、不崩潰", not (base / "old" / "cycle.pftrace").exists())
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        base = _ms_prune_setup(td, {"old": "old"}, {"r1": _ms_prune_man(".lumos/artifacts/android/x/cycle.pftrace")})
        (Path(td) / ".lumos" / "receipts" / "README.md").write_text("x", encoding="utf-8")   # 收據目錄底下的一般檔案不是收據
        _ms_prune(td)
        check("收據目錄底下有一般檔案 → 不算讀不到,沒被指著的舊錄製檔照刪", not (base / "old" / "cycle.pftrace").exists())
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:   # 收據重跑腳本用 utf-8-sig 讀:檔頭帶 BOM 的 manifest 是合法收據
        base = _ms_prune_setup(td, {"old": "old", "kept": "old"})
        d = Path(td) / ".lumos" / "receipts" / "bom"
        d.mkdir(parents=True)
        (d / "manifest.json").write_bytes(b"\xef\xbb\xbf" + b'{"artifacts": [{"id": "a", "path": ".lumos/artifacts/android/kept/cycle.pftrace"}]}')
        _ms_prune(td)
        check("manifest 檔頭帶 BOM → 照樣認得:被指著的留、沒被指著的舊錄製檔照刪",
              (base / "kept" / "cycle.pftrace").exists() and not (base / "old" / "cycle.pftrace").exists())


def _ms_prune_cases_unreadable_receipts():
    """S9:收據讀不到的各種位置——某個收據目錄進不去、整個 receipts 目錄列不出來、manifest 深層巢狀——一律判不出誰被指著:
    這次不刪錄製檔、也不崩潰(快照的 7 天規則照舊);只有「這個收據目錄裡本來就沒有 manifest」才當成沒有收據(代碼審 r4 邊界、資源、整合、通才席)。"""
    import os, tempfile, time
    old_ts = time.time() - _MS_PRUNE_OLD
    for label in ("收據目錄進不去", "receipts 目錄列不出來", "manifest 深層巢狀"):
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            base = _ms_prune_setup(td, {"old": "old"}, {"r1": _ms_prune_man(".lumos/artifacts/android/old/cycle.pftrace"), "empty": None})
            heap = base / "old" / "heap-before.pftrace"
            heap.write_text("x", encoding="utf-8")
            os.utime(heap, (old_ts, old_ts))
            rdir = Path(td) / ".lumos" / "receipts"
            locked = {"收據目錄進不去": rdir / "r1", "receipts 目錄列不出來": rdir}.get(label)
            if label == "manifest 深層巢狀":
                (rdir / "r1" / "manifest.json").write_text("[" * 200000 + "]" * 200000, encoding="utf-8")
            if locked:
                locked.chmod(0)
            try:
                _ms_prune(td)
                check(f"{label} → 這次不刪錄製檔", os.geteuid() == 0 or (base / "old" / "cycle.pftrace").exists())
                check(f"{label} → 快照的 7 天規則照舊", not heap.exists())
            except BaseException as e:
                check(f"{label} → 不崩潰", False, repr(e))
            finally:
                if locked:
                    locked.chmod(0o755)


def t_android_memstab_cycle_trace_prune():
    """S9:開跑時刪產物目錄底下超過 7 天、而且沒有任何收據 manifest 指著的 cycle.pftrace(每份可達 GB,原本永遠不刪);
    收據靠 artifacts 的路徑重跑,被指著(指到檔、或指到它所在的目錄)的不刪;有一份 manifest 讀不了就判不出誰被指著,這次一份都不刪;
    捷徑不刪;快照的 7 天規則照舊(代碼審 r3 資源席)。"""
    _ms_prune_cases_age_and_refs()
    _ms_prune_cases_bad_manifest()
    _ms_prune_cases_odd_files()
    _ms_prune_cases_unreadable_receipts()


def t_android_native_stop_short_pull():
    """S8:原生配置排行那段共用 stop_record,但檔案小、時間預算 NATIVE_TAIL 只留一般 adb 的 T_SHORT,所以那段照舊用 T_SHORT,
    提早結束的原因也不提它沒設的檔案上限(代碼審 r1 資源席、通才席、架構對齊席)。"""
    import tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        ns = _ms_collector_ns(td)
        rec = ("4321", "/data/misc/perfetto-configs/c.pbtxt", "/data/misc/perfetto-traces/t.pftrace")
        run_dir = Path(td) / "run"
        run_dir.mkdir()
        seen = []
        ns["stop_record"] = lambda rec, run_dir, local, **kw: seen.append(kw) or ("/x/heap-native.pftrace", None)
        ns["read_exits"] = lambda pkg: ("ok", [])
        ns["pidof"] = lambda pkg: 100
        ns["SETTLE"] = 0
        ns["driver"] = lambda cmd, n, serial, timeout=None: {"rc": 0, "ok": True}
        ns["start_record"] = lambda *a: ("4321", "c", "t")
        ns["native_query"] = lambda trace, pkg, timeout=None: ([], None)
        ns["native_run"]({"package": "com.lab", "cycles": 5, "warmup": 2, "driver": "d {{CYCLES}}"}, td, {}, None)
        check("原生配置排行那段停錄時拉檔用 T_SHORT(跟 NATIVE_TAIL 的預算一致)", len(seen) == 1 and seen[0].get("pull_timeout") == ns["T_SHORT"], str(seen))
        check("前置:NATIVE_TAIL 的拉檔預算是 T_SHORT", ns["NATIVE_TAIL"] == ns["STOP_WAIT"] + ns["T_SHORT"] + ns["NATIVE_QUERY_S"])
        ns2 = _ms_collector_ns(td)
        ns2["shell"] = lambda cmd, timeout=None: (0, "", "")
        ns2["perfetto_alive"] = lambda pid, tries=3: False
        _, why = ns2["stop_record"](rec, str(run_dir), "heap-native.pftrace", **seen[0])
        check("原生配置排行那段提早結束 → 原因說時間上限、不提它沒設的檔案上限與裝置空間(heapprofd 那段不邊錄邊寫檔)", "max_record_s" in why and "檔案上限" not in why and "空間" not in why, why)


def t_android_memstab_record_file_cap():
    """S7:量測錄製的檔案上限照錄製上限(max_record_s)算,每秒 4MiB、最少 1GiB:實機最重的情境每分鐘約 207MB,
    照這個量時間上限會先到,預設 600 秒不會被 1GiB 提早切掉(代碼審 r1 資源席、正確性席、通才席、邊界席、整合席)。"""
    import tempfile, math
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        ns = _ms_collector_ns(td)
        for s_ in (1, 7, 255, 256, 257, 600, 3600, 86400):
            cap = ns["record_file_cap"](s_)
            check(f"錄 {s_} 秒 → 上限至少 1GiB 且至少每秒 4MiB", cap >= 1 << 30 and cap >= s_ * (4 << 20), f"{s_} {cap}")
            check(f"錄 {s_} 秒 → 實測最重的量(每分鐘 207MB)錄滿時間上限也不會先撞檔案上限", cap >= math.ceil(s_ * 207e6 / 60), f"{s_} {cap}")
            check(f"錄 {s_} 秒 → 上限不超過需要的兩倍與 1GiB 較大者(不無故放大)", cap <= max(1 << 30, 2 * s_ * (4 << 20)), f"{s_} {cap}")
        check("600 秒 → 2400MiB", ns["record_file_cap"](600) == 600 * (4 << 20), str(ns["record_file_cap"](600)))
        check("小數秒無條件進位", ns["record_file_cap"](300.5) == 301 * (4 << 20), str(ns["record_file_cap"](300.5)))
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        r, _, _ = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD, stability={"max_record_s": 600})
        cfg = Path(td) / "proj" / ".lumos" / "artifacts" / "android" / "run1" / "record.pbtxt"
        body = cfg.read_text(encoding="utf-8") if cfg.is_file() else ""
        check("收集腳本把 600 秒的上限 2516582400 換進設定", "\nmax_file_size_bytes: 2516582400\n" in body and "__" not in body, body[-400:] + r.stderr[-300:])


def t_android_memstab_record_old_perfetto():
    """S6:裝置上的 perfetto 太舊、不認得 compact_sched 或 sys_stats 的 cpufreq_period_ms(v24 才有)而開不了錄製時,
    拿掉這兩個欄位再開一次;本機那份錄製設定改成真正用的那份;拿掉之後還開不了才判失敗(代碼審 r1 通才席)。"""
    import tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        fake = Path(td) / "fake"
        fake.mkdir()
        (fake / "perfetto_old").write_text("1", encoding="utf-8")
        r, d, fake = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        starts = _ms_log(fake).count("perfetto --background")
        check("前置:第一次開錄被舊版 perfetto 拒絕、又開了一次", starts == 2, _ms_log(fake)[-600:])
        check("拿掉兩個新欄位後 cycle_trace ok", d.get("cycle_trace", {}).get("status") == "ok", str(d.get("cycle_trace")) + r.stderr[-300:])
        cfg = (Path(td) / "proj" / ".lumos" / "artifacts" / "android" / "run1" / "record.pbtxt").read_text(encoding="utf-8")
        body = "\n".join(x for x in cfg.splitlines() if not x.lstrip().startswith("#"))
        check("本機那份設定是真正用的:沒有 compact_sched、沒有 cpufreq_period_ms,其餘照留", "compact_sched" not in body and "cpufreq_period_ms" not in body
              and 'ftrace_events: "sched/sched_waking"' in body and "write_into_file: true" in body and 'name: "linux.sys_stats"' in body, body)
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        _, _, fake = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        check("新版 perfetto → 只開一次錄製", _ms_log(fake).count("perfetto --background") == 1, _ms_log(fake)[-600:])
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        fake = Path(td) / "fake"
        fake.mkdir()
        (fake / "perfetto_fails").write_text("1", encoding="utf-8")
        r, d, fake = _ms_collect(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        ct = d.get("cycle_trace", {})
        check("拿掉之後還開不了 → failed、原因是開不了錄製", ct.get("status") == "failed" and "開不了錄製" in ct.get("reason", ""), str(ct))
        check("拿掉之後還開不了 → 量測那段只開了兩次", _ms_log(fake).count("perfetto --background") == 2, _ms_log(fake)[-600:])
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:   # 原生配置排行那份沒有新欄位:開不了就不重試同一份
        ns = _ms_collector_ns(td)
        cmds = []
        ns["adb"] = lambda *a, timeout=None: (0, "", "")
        ns["shell"] = lambda cmd, timeout=None: cmds.append(cmd) or ((1, "", "errno: 13") if cmd.startswith("perfetto") else (0, "", ""))
        got = ns["start_record"]("com.lab", td, 60, {}, "android-stability-heapprofd.pbtxt", "lumos-native", "record-native.pbtxt")
        check("沒有新欄位可拿的設定開不了 → 只試一次、回開不了", got[0] is None and "開不了錄製" in got[1] and sum(c.startswith("perfetto") for c in cmds) == 1, f"{got} {cmds}")
    for rc_ in (None, 1):   # 逾時(rc None,多半是無線斷線)不是設定被拒:不再拿掉欄位重試,免得失敗回報再晚一輪 T_SHORT(代碼審 r2 資源席)
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            ns = _ms_collector_ns(td)
            cmds = []
            ns["adb"] = lambda *a, timeout=None: (0, "", "")
            ns["shell"] = lambda cmd, timeout=None, rc_=rc_, cmds=cmds: cmds.append(cmd) or ((rc_, "", "逾時(120 秒)" if rc_ is None else "No field named compact_sched") if cmd.startswith("perfetto") else (0, "", ""))
            got = ns["start_record"]("com.lab", td, 60, {})
            n = sum(c.startswith("perfetto") for c in cmds)
            check(f"量測那份開錄回 {rc_} → {'逾時不重試(只開一次)' if rc_ is None else '被拒才拿掉新欄位重開(開兩次)'}", got[0] is None and n == (1 if rc_ is None else 2), f"{got} {cmds}")
    for rc_, out_ in ((0, "Started"), (1, "4321")):   # 回傳碼 0 但沒有 pid、或有 pid 但回傳碼不是 0:都不算開起來(代碼審 r2 逐行改壞)
        with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
            ns = _ms_collector_ns(td)
            ns["adb"] = lambda *a, timeout=None: (0, "", "")
            ns["shell"] = lambda cmd, timeout=None, rc_=rc_, out_=out_: (rc_, out_, "") if cmd.startswith("perfetto") else (0, "", "")
            got = ns["start_record"]("com.lab", td, 60, {})
            check(f"開錄回 {rc_}、輸出 {out_!r} → 不算開起來", got[0] is None and "開不了錄製" in (got[1] or ""), str(got))


def t_android_memstab_heap_query():
    """S10:快照查詢每個類別一列、第一欄是類別名、只算還有人指著的物件、同名類別加總成一列、只算這個 App。"""
    setup = ("insert into heap_graph_class values (1, 'com.sdk.Player'), (2, 'com.sdk.Player'), (3, 'java.lang.String');"
             "insert into heap_graph_object(upid, type_id, reachable) values (1, 1, 1), (1, 1, 1), (1, 2, 1), (1, 1, 0),"
             " (1, 3, 1), (2, 1, 1), (2, 3, 1);")
    rows = _ms_sql("android-heap-classes.sql", setup)
    check("前置:範本在", rows is not None)
    if rows is None:
        return
    got = dict(rows)
    check("同名類別(兩個 classloader)加總、不算沒人指著的、不算別的行程", got.get("com.sdk.Player") == 3, str(rows))
    check("每個類別一列", got == {"com.sdk.Player": 3, "java.lang.String": 1}, str(rows))
    check("第一欄是類別名字串", all(isinstance(r[0], str) for r in rows), str(rows))


def t_android_memstab_templates_receipt_safe():
    """三支查詢範本的註解沒有以分號結尾的行(收據重跑腳本拿第一個分號結尾的行當查詢結尾),整支只有最後一行以分號結尾。"""
    tdir = Path(GRAPHCTL).resolve().parent / "templates"
    for name in ("android-stability-cycle.sql", "android-heap-classes.sql", "android-stability-native.sql"):
        f = tdir / name
        check(f"前置:{name} 在", f.is_file())
        if not f.is_file():
            continue
        lines = [x.rstrip() for x in f.read_text(encoding="utf-8").splitlines() if x.strip()]
        semi = [i for i, x in enumerate(lines) if x.endswith(";")]
        check(f"{name} 只有最後一行以分號結尾", semi == [len(lines) - 1], str([lines[i] for i in semi]))
