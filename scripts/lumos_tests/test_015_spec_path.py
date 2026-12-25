# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_015_spec_path:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── Android 端到端驗收:推送前判定(單源 Projects/Android端到端驗收_計劃〈資料怎麼流〉第 4、5 步與〈推送前怎麼按功能判〉)──
_E2EG_T1 = "2026-10-26T10:00:00+08:00"
_E2EG_T2 = "2026-10-26T11:00:00+08:00"


def _e2eg_env(extra=None):
    """推送前判定的測試環境:拿掉 CI 與略過旗標(CI 上跑測試時 CI=true,判定會整道不跑)。"""
    import os
    env = {k: v for k, v in os.environ.items() if k not in ("CI", "GITHUB_ACTIONS", "LUMOS_SKIP_ANDROID_E2E")}
    env.update(extra or {})
    return env


def _e2eg_proj(td, e2e=None, top=None, thresholds=None, vault=False):
    """推送前判定用的暫存專案:main 上有 login(app/src/main/A.kt,flow login.yaml)與 other(B.kt,flow other.yaml)兩個功能;
    回到 feat 分支、還沒改。vault=True 另建 docs/t-knowledge(治理帳才寫得進 docs/.governance-log.jsonl)。"""
    feats = {"login": {"paths": ["app/src/main/A.kt"], "cases": {"ok": {"flows": [".maestro/login.yaml"]}}},
             "other": {"paths": ["app/src/main/B.kt"], "cases": {"x": {"flows": [".maestro/other.yaml"]}}}}
    cfg = {"flows": [".maestro/login.yaml", ".maestro/other.yaml"], "features": feats}
    cfg.update(e2e or {})
    root = _e2e_proj(td, e2e=cfg, top=top, thresholds=thresholds, commit=False)
    (root / ".maestro" / "other.yaml").write_text("appId: com.lab\n---\n- launchApp\n", encoding="utf-8")
    (root / "app" / "src" / "main" / "B.kt").write_text("b\n", encoding="utf-8")
    if vault:
        (root / "docs" / "t-knowledge").mkdir(parents=True)
        (root / "docs" / "t-knowledge" / ".keep").write_text("", encoding="utf-8")
    _e2e_tgit(root, "add", "-A")
    _e2e_tgit(root, "commit", "-qm", "init")
    _e2e_tgit(root, "branch", "-M", "main")
    _e2e_tgit(root, "checkout", "-qb", "feat")
    return root


def _e2eg_commit(root, files, msg="change"):
    """files:{相對路徑: 內容或 None(刪掉)} → 提交。"""
    for rel, body in files.items():
        p = root / rel
        if body is None:
            p.unlink()
        else:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(body, encoding="utf-8")
    _e2e_tgit(root, "add", "-A")
    _e2e_tgit(root, "commit", "-qm", msg)


def _e2eg_run(root, *args, env=None):
    """跑 lumos,標準輸入接 /dev/null(放行與標看過會問終端:測試程序自己的終端不能被讀到)。"""
    import subprocess as sp
    return sp.run([sys.executable, GRAPHCTL, *args], capture_output=True, text=True, cwd=root, stdin=sp.DEVNULL,
                  env=_e2e_isolated_env(_e2eg_env(env)))


def _e2eg_check(root, *args, env=None):
    """lumos android-e2e check → (rc, 結果 dict)。"""
    import json
    r = _e2e_run(root, "android-e2e", "check", "--repo", str(root), *args, env=_e2eg_env(env))
    try:
        d = json.loads(r.stdout)
    except ValueError:
        d = {"status": "?", "reason": r.stdout[-300:] + r.stderr[-300:]}
    return r.returncode, d


def _e2eg_eval(root, budget=None, env=None, m=None):
    """在行程內跑判定本體(預算照安全證據閘的做法用參數給,不經環境變數)→ 結果 dict。env:暫時加進 os.environ 的變數。"""
    import os
    m = m or _load_lumos()   # m:測試替換過函式的那一份(_load_lumos 每次載入新的一份)
    saved = {k: os.environ.get(k) for k in ("CI", "GITHUB_ACTIONS", "LUMOS_SKIP_ANDROID_E2E", *(env or {}))}
    try:
        for k in ("CI", "GITHUB_ACTIONS", "LUMOS_SKIP_ANDROID_E2E"):
            os.environ.pop(k, None)
        os.environ.update(env or {})
        return m._e2e_gate_evaluate(root, "HEAD", pushed_branch="feat", budget=budget)
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def _e2eg_runs(result="pass", flows=(".maestro/login.yaml", ".maestro/other.yaml"), visual=(), checks=(), ended=_E2EG_T1):
    return {"result": result, "run_id": "full1", "ended": ended,
            "ran": {"flows": list(flows), "visual": list(visual), "stability_checks": list(checks)}}


def _e2eg_fr(result="pass", flows=(".maestro/login.yaml",), stab=(), skipped=(), ended=_E2EG_T2):
    items = [{"kind": "ui", "name": f, "result": result} for f in flows] + [{"kind": "stability", "name": s, "result": result} for s in stab]
    return {"result": result, "complete": not skipped, "skipped": list(skipped), "items": items, "run_id": "c1", "ended": ended, "commit": "x"}


def _e2eg_rec(root, fp, runs=None, feature_runs=None, waivers=None, commit=True, raw=None):
    """寫一份查證紀錄(raw 給了就原樣寫那串);commit=True 提交它。"""
    import json
    p = root / ".lumos" / "e2e-records" / f"{fp}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    rec = {"schema": 1, "fingerprint": fp, "runs": runs, "history": [], "waivers": waivers or [], "feature_runs": feature_runs or {}}
    p.write_text(raw if raw is not None else json.dumps(rec, ensure_ascii=False), encoding="utf-8")
    if commit:
        _e2e_tgit(root, "add", "-A")
        _e2e_tgit(root, "commit", "-qm", "record")
    return p


def _e2eg_fp(root):
    """這一版的指紋(判定擋下時會帶)。"""
    _rc, d = _e2eg_check(root)
    return d.get("fp")


def _e2eg_events(root, kind=None):
    import json
    p = root / "docs" / ".governance-log.jsonl"
    rows = [json.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()] if p.exists() else []
    return [e for e in rows if e.get("gate") == "android-e2e" and (kind is None or e.get("kind") == kind)]


def t_android_e2e_gate():
    """S8:推送前判定。判準來源是計劃〈資料怎麼流〉第 4 步與〈推送前怎麼按功能判〉的判定順序:
    兩端指紋相同不要求;改了 App 沒紀錄擋、印要跑的指令與帶完整指紋的放行指令;整套 pass 且涵蓋放行;
    分支上次沒驗收、這次只改文件照樣要求;改了又改回不要求;主線版沒有 e2e 段不跑;在 CI 裡不跑。"""
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root = _e2eg_proj(td)
        _e2eg_commit(root, {"README.md": "docs only\n"})
        rc, d = _e2eg_check(root)
        check("e2e gate:只改文件→不要求", rc == 0 and d["status"] == "not-required", str(d))
        _e2eg_commit(root, {"app/src/main/A.kt": "a2\n"})
        rc, d = _e2eg_check(root)
        check("e2e gate:改了 App 沒紀錄→擋(回 1)", rc == 1 and d["status"] == "blocked" and "沒有查證紀錄" in d["reason"], str(d))
        check("e2e gate:擋下訊息說要按功能跑哪個情境", "login.ok" in d["reason"], d["reason"])
        r = _e2e_run(root, "code-loop", "check", "--keep-going", "--at-sha", "HEAD", "--branch", "feat", "--diff",
                     f"{_e2e_tgit(root, 'merge-base', 'main', 'HEAD').strip()}..HEAD", env=_e2eg_env())
        check("e2e gate:推送檢查印出要跑的指令與帶完整指紋、提交的放行指令",
              "--case login.ok" in r.stderr and f"waive {d['fp']} --commit {d['commit']}" in r.stderr, r.stderr[-800:])
        _e2eg_commit(root, {"README.md": "docs again\n"})
        rc, d2 = _e2eg_check(root)
        check("e2e gate:分支上次沒驗收、這次只改文件→照樣擋(看分岔點,不看這次推送範圍)", rc == 1 and d2["fp"] == d["fp"], str(d2))
        _e2eg_rec(root, d["fp"], runs=_e2eg_runs())
        rc, d = _e2eg_check(root)
        check("e2e gate:整套 pass 且涵蓋→放行", rc == 0 and d["status"] == "pass", str(d))
        rc, d = _e2eg_check(root, env={"CI": "true"})
        check("e2e gate:在 CI 裡→不跑", rc == 0 and d["status"] == "ci", str(d))
    with tempfile.TemporaryDirectory() as td:   # 改了又改回來:兩端的樹一樣,不要求
        root = _e2eg_proj(td)
        _e2eg_commit(root, {"app/src/main/A.kt": "tmp\n"})
        _e2eg_commit(root, {"app/src/main/A.kt": "a\n"})
        rc, d = _e2eg_check(root)
        check("e2e gate:改了又改回→不要求", rc == 0 and d["status"] == "not-required", str(d))
    with tempfile.TemporaryDirectory() as td:   # 主線版沒有 e2e 段:不跑(分支自己加了也一樣)
        root = _e2eg_proj(td)
        _e2e_tgit(root, "checkout", "-q", "main")
        _e2e_set_cfg(root, lambda c: c.pop("e2e"), commit="drop e2e on main")
        _e2e_tgit(root, "checkout", "-q", "feat")
        _e2e_tgit(root, "rebase", "-q", "main")
        _e2e_set_cfg(root, lambda c: c.update(e2e={"app_dirs": ["app"], "package": "com.lab", "build": "true", "apk": "b.apk",
                                                   "flows": [".maestro/login.yaml"]}), commit="branch adds e2e")
        _e2eg_commit(root, {"app/src/main/A.kt": "a3\n"})
        rc, d = _e2eg_check(root)
        check("e2e gate:主線版沒有 e2e 段→不跑", rc == 0 and d["status"] == "not-required" and "主線版沒有 e2e 段" in d["reason"], str(d))
    print("  ✓ t_android_e2e_gate")


def _mmg_git_repo(td, files):
    """臨時 git 專案:files {相對路徑: 內容},提交一次 → 專案根。"""
    root = Path(td) / "g"
    for rel, body in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(body, encoding="utf-8")
    _e2e_tgit(root, "init", "-q")
    _e2e_tgit(root, "add", "-A")
    _e2e_tgit(root, "commit", "-qm", "init")
    return root


def t_gradle_module_of():
    """[多模組設定漏列模組要講 S1] 共用認法。判準:計劃預期值表 S1 各列——巢狀取最近一層、專案根不算、沒有建置檔回 None;
    從提交樹只回真的有建置檔的資料夾(候選空的不問 git、候選太多或太長改列整棵樹、名字像建置檔的資料夾與符號連結不算);
    _gradle_module_candidate 對既有輸入的回傳不變。"""
    import os, tempfile
    m = _load_lumos()   # 自己載一份:下面會換掉 _ls_tree_items 與兩個上限,不能動到別的測試共用的那一份
    bd = {"app", "core", "core/money"}
    for rel, want in (("core/money/src/main/kotlin/A.kt", "core/money"), ("core/src/main/kotlin/B.kt", "core"),
                      ("build.gradle.kts", None), ("notes/readme.md", None), ("core/money/build.gradle.kts", "core/money")):
        check(f"S1 模組歸屬 {rel}", m._gradle_module_of(bd, rel) == want, str(m._gradle_module_of(bd, rel)))
    check("S1 空集合 → None", m._gradle_module_of(set(), "app/src/A.kt") is None)
    at_max = "/".join(f"d{i}" for i in range(m.E2E_PATH_DEPTH_MAX))   # 層數上限:第 E2E_PATH_DEPTH_MAX 層還認,再深就不認
    check("S1 模組正好在層數上限那一層 → 認得", m._gradle_module_of({at_max}, at_max + "/x.kt") == at_max)
    check("S1 檔比層數上限深、模組在上限那一層 → 認得", m._gradle_module_of({at_max}, at_max + "/a/b/x.kt") == at_max)
    check("S1 模組比層數上限深 → 不認", m._gradle_module_of({at_max + "/deeper"}, at_max + "/deeper/x.kt") is None)
    with tempfile.TemporaryDirectory() as td:
        root = _mmg_git_repo(td, {"app/build.gradle.kts": "x\n", "app/src/A.kt": "a\n", "money/build.gradle": "x\n", "money/src/M.kt": "m\n",
                                  "build.gradle.kts": "x\n", "notes/readme.md": "r\n", "README.md": "r\n",
                                  "core/build.gradle.kts/x.txt": "不是建置檔,是資料夾\n", "core/src/A.kt": "a\n",
                                  "lib/build.gradle.kts/build.gradle.kts": "資料夾裡有同名的檔\n", "lib/src/L.kt": "l\n"})
        os.symlink("../app/build.gradle.kts", root / "notes" / "build.gradle.kts")
        _e2e_tgit(root, "add", "-A")
        _e2e_tgit(root, "commit", "-qm", "link")
        calls = []
        real = m._ls_tree_items

        def spy(r, rev, spec=None, timeout=120):
            calls.append(spec)
            return real(r, rev, spec, timeout=timeout)
        m._ls_tree_items = spy
        got = m._gradle_build_dirs_at(root, "HEAD", ["app/src/A.kt", "money/src/M.kt", "notes/readme.md"], 20)
        check("S1 提交樹:只回真的有建置檔的資料夾(符號連結不算)", got == {"app", "money"}, str(got))
        check("S1 提交樹:候選不多時只查候選", len(calls) == 1 and calls[0] and "app/build.gradle.kts" in calls[0], str(calls)[:200])
        calls.clear()
        check("S1 提交樹:改到的檔都在專案根 → 空集合", m._gradle_build_dirs_at(root, "HEAD", ["README.md", "build.gradle.kts"], 20) == set())
        check("S1 提交樹:候選是空的不問 git", calls == [], str(calls))
        check("S1 提交樹:名字叫建置檔的資料夾不算", m._gradle_build_dirs_at(root, "HEAD", ["core/src/A.kt"], 20) == set())
        got = m._gradle_build_dirs_at(root, "HEAD", ["lib/src/L.kt"], 20)
        check("S1 提交樹:那種資料夾裡有同名的檔,也不讓上一層變成模組、不回候選以外的資料夾", got == set(), str(got))
        calls.clear()
        many = ["app/src/A.kt", "money/src/M.kt", *(f"d{i}/x.kt" for i in range(1001))]
        got = m._gradle_build_dirs_at(root, "HEAD", many, 20)
        check("S1 提交樹:候選超過上限改列整棵樹,答案不變", calls == [None] and {"app", "money"} <= got and "notes" not in got and "core" not in got,
              f"{calls and calls[0] is None} {sorted(got)}")
        calls.clear()
        deep = "/".join(["s" * 100] * 60) + "/x.kt"
        got = m._gradle_build_dirs_at(root, "HEAD", ["app/src/A.kt", deep], 20)
        check("S1 提交樹:候選路徑總長超過上限也改列整棵樹", calls == [None] and "app" in got, f"{calls and calls[0] is None} {sorted(got)}")
        one = ["app/src/A.kt"]   # 上限的邊界:正好等於上限還只查候選,多一個(一個位元組)才列整棵樹
        n_c = len([d for d in m._gradle_dir_prefixes(one[0])]) * len(m._GRADLE_BUILD_NAMES)
        n_b = sum(len(f"{d}/{n}".encode()) for d in m._gradle_dir_prefixes(one[0]) for n in m._GRADLE_BUILD_NAMES)
        keep = (m.GRADLE_SPEC_MAX, m.GRADLE_SPEC_BYTES_MAX)
        for desc, mx, by, narrow in (("候選數正好等於上限", n_c, keep[1], True), ("候選數比上限多一", n_c - 1, keep[1], False),
                                     ("位元組正好等於上限", keep[0], n_b, True), ("位元組比上限多一", keep[0], n_b - 1, False)):
            m.GRADLE_SPEC_MAX, m.GRADLE_SPEC_BYTES_MAX = mx, by
            calls.clear()
            got = m._gradle_build_dirs_at(root, "HEAD", one, 20)
            check(f"S1 提交樹:{desc} → {'只查候選' if narrow else '列整棵樹'}", len(calls) == 1 and (calls[0] is not None) == narrow and "app" in got,
                  f"{calls and calls[0] is not None} {sorted(got)}")
        m.GRADLE_SPEC_MAX, m.GRADLE_SPEC_BYTES_MAX = keep
        m._ls_tree_items = lambda *a, **k: None
        check("S1 提交樹:git 失敗 → None", m._gradle_build_dirs_at(root, "HEAD", ["app/src/A.kt"], 20) is None)
    with tempfile.TemporaryDirectory() as td:   # 既有的檔案系統版:回傳不變
        r = Path(td) / "p"
        for rel in ("feature/search/build.gradle.kts", "feature/search/src/A.kt", "feature/build.gradle", "bad name/build.gradle.kts",
                    "bad name/src/B.kt", "plain/src/C.kt", "build.gradle.kts", "Top.kt"):
            (r / rel).parent.mkdir(parents=True, exist_ok=True)
            (r / rel).write_text("x\n", encoding="utf-8")
        for rel, want in (("feature/search/src/A.kt", ":feature:search"), ("feature/build.gradle", ":feature"), ("bad name/src/B.kt", None),
                          ("plain/src/C.kt", None), ("Top.kt", None)):
            got = m._gradle_module_candidate(r, r / rel)
            check(f"S1 檔案系統版 {rel}", got == want, str(got))
        check("S1 檔案系統版:平台根以外的檔不給", m._gradle_module_candidate(r / "feature", r / "Top.kt") is None)
    print("  ✓ t_gradle_module_of")


# 版型語料:公開專案實際出現的路徑長相與它該算哪一種(照官方命名寫)。t_android_layout_corpus 與原始碼集分類的幾支測試共用。
_ANDROID_LAYOUT_PATHS = [
    ("app/src/main/kotlin/com/x/A.kt", "正式碼"), ("app/src/demo/kotlin/com/x/D.kt", "正式碼"),
    ("app/src/debug/kotlin/com/x/Dbg.kt", "正式碼"), ("app/src/demoDebug/kotlin/com/x/DD.kt", "正式碼"),
    ("shared/src/commonMain/kotlin/com/x/C.kt", "正式碼"), ("shared/src/androidMain/kotlin/com/x/C.kt", "正式碼"),
    ("feature/search/impl/src/main/kotlin/com/x/S.kt", "正式碼"),            # 巢狀三層
    ("payments/legacy-pay-impl/src/main/kotlin/com/x/L.kt", "正式碼"),       # 模組名另外指定、不等於資料夾
    ("android/app/src/main/java/com/x/A.kt", "正式碼"),                      # Gradle 根在子資料夾
    ("core/money/src/main/kotlin/com/x/M.kt", "正式碼"),                         # 讓 core/money 的測試原始碼集有同模組的正式碼當旁證
    ("app/src/test/kotlin/com/x/ATest.kt", "本機測試"), ("core/money/src/test/kotlin/com/x/MTest.kt", "本機測試"),
    ("feature/search/impl/src/test/kotlin/com/x/STest.kt", "本機測試"),
    ("app/src/testDemo/kotlin/com/x/DTest.kt", "本機測試"), ("app/src/testDebug/kotlin/com/x/DbgTest.kt", "本機測試"),
    ("app/src/testDemoDebug/kotlin/com/x/T.kt", "本機測試"),
    ("shared/src/commonTest/kotlin/com/x/CTest.kt", "本機測試"), ("shared/src/jvmTest/kotlin/com/x/JTest.kt", "本機測試"),
    ("shared/src/androidUnitTest/kotlin/com/x/UTest.kt", "本機測試"), ("shared/src/androidHostTest/kotlin/com/x/HTest.kt", "本機測試"),
    ("app/src/screenshotTest/kotlin/com/x/Shot.kt", "本機測試"), ("core/money/src/testFixtures/kotlin/com/x/Fx.kt", "本機測試"),
    ("app/src/sharedTest/kotlin/com/x/Sh.kt", "本機測試"),                     # 社群慣例,不是官方原始碼集名
    ("app/src/androidTest/kotlin/com/x/UiTest.kt", "裝置測試"), ("app/src/androidTestDemo/kotlin/com/x/UiTest.kt", "裝置測試"),
    ("app/src/androidTestDebug/kotlin/com/x/UiTest.kt", "裝置測試"),
    ("shared/src/androidInstrumentedTest/kotlin/com/x/ITest.kt", "裝置測試"),
    ("shared/src/androidDeviceTest/kotlin/com/x/DTest.kt", "裝置測試"),
]


def t_android_layout_corpus():
    """[Android多模組版型語料與基線 S1] 公開專案實際出現的路徑長相丟給現有每支判斷,「現在答錯的格子」要正好等於已知答錯清單。
    預期答案照官方文件的原始碼集與任務命名寫(來源在計劃〈依據來源〉),不是照現況抄。修掉一格就把它從 known 移走;
    移走之後再答錯、或多答錯一格,這支會紅並點名那一格。格子 = (哪張表, 哪支判斷, 輸入)。"""
    m = _load_lumos_inproc()
    main, unit, device = "正式碼", "本機測試", "裝置測試"
    paths = _ANDROID_LAYOUT_PATHS
    lay = m._nodehome_layout([r for r, _ in paths])   # 兩支判斷另吃版面資訊:用語料自己的路徑算,不傳空的
    judges = {
        "風險掃描": lambda r: bool(m._scan_test_path(r)),
        "實機驗收預設排除": lambda r: bool(m._e2e_default_excluded(r)),
        "測試地圖": lambda r: bool(m._testmap_is_test(r)),
        "每支檔有家": lambda r: bool(m._nodehome_is_test(r, lay)),
        "選擇點": lambda r: bool(m._choice_is_test(r, lay)),
        "測試防竄改": lambda r: m._tg_kind(r) == "test",
        "回頭重讀": lambda r: bool(m._rg_is_test_path(r)),
    }
    wrong, total = set(), 0

    def cell(table, judge, key, got, want):
        nonlocal total
        total += 1
        if got != want:
            wrong.add((table, judge, key))

    for rel, kind in paths:
        for jn, f in judges.items():
            cell("是不是測試", jn, rel, f(rel), kind != main)
    # 原始碼集種類(三分法):語料標測試的要分對本機或裝置;標正式碼的回正式碼,或名字規則不認得的回 None(風味、建置類型)
    plain = {"demo", "debug", "demoDebug"}
    for rel, kind in paths:
        ss = rel.split("/src/")[1].split("/")[0]
        cell("原始碼集種類", "共用分類", rel, m._srcset_kind(rel), None if ss in plain else kind)
    # 任務名:是不是在本機跑的測試任務(跨平台的 jvmTest、新外掛的 testAndroidHostTest 也是;connected 開頭的要裝置)
    for task, want in (("test", True), ("testDebugUnitTest", True), ("testDemoDebugUnitTest", True), ("jvmTest", True),
                       ("testAndroidHostTest", True), ("connectedDebugAndroidTest", False)):
        cell("任務名", "本機測試任務", task, m._gradle_unit_test_task(":m:" + task) is not None, want)
    # 模組是不是 Android:自家外掛名(convention plugin)的模組實際是 Android,建置檔卻沒有 android 字樣以外的線索
    # 2026-12-19 起問的是 _gradle_module_android(建置檔字樣,沒有再看模組資料夾的旁證;Projects/模組種類看旁證與任務不收篩選要講_計劃):
    # 每一列在暫存區建一個模組資料夾(建置檔加這一列的旁證)
    import shutil as _sh_mk
    _mk_root = Path(tempfile.mkdtemp(prefix="gctl-layout-modkind-"))
    try:
        for i, (name, txt, extra, want) in enumerate((
                ("直寫外掛加 android 區塊", 'plugins {\n alias(libs.plugins.android.application)\n}\nandroid {\n namespace = "x"\n}\n', (), True),
                ("字面 com.android.library", "plugins {\n id 'com.android.library'\n}\n", (), True),
                ("自家外掛別名", "plugins {\n alias(libs.plugins.nowinandroid.android.library)\n}\n", (), True),
                ("自家外掛 id", _MK_CUSTOM, (), True),
                ("自家外掛加 android 區塊", _MK_CUSTOM + 'android {\n namespace = "x"\n}\n', (), True),
                ("自家外掛的純 JVM 模組", _MK_JVM, (), False),
                ("自家外掛 id 加清單檔", _MK_CUSTOM, (_MK_MAN,), True),
                ("自家外掛 id 加資源資料夾", _MK_CUSTOM, (_MK_RES + "/",), True),
                ("自家外掛 id 加 src/androidTest", _MK_CUSTOM, ("src/androidTest/",), True),
                ("自家外掛的純 JVM 模組加 src/main/resources", _MK_JVM, ("src/main/resources/",), False))):
            _md = _mk_tree(_mk_root / f"m{i}", ("build.gradle.kts", txt), *extra)
            cell("模組是不是 Android", "建置檔字樣加旁證", name, m._gradle_module_android(_md) is not None, want)
    finally:
        _sh_mk.rmtree(_mk_root, ignore_errors=True)
    # 筆記裡反引號寫的路徑認不認得:每一種開頭都該認得
    noted = ["app/src/main/kotlin/A.kt", "core/money/src/main/kotlin/M.kt", "feature/checkout/impl/src/main/kotlin/C.kt",
             "payments/legacy-pay-impl/src/main/kotlin/L.kt", "android/app/src/main/java/A.kt", "src/x/B.kt"]
    text = "改 " + "、".join(f"`{p}`" for p in noted)
    # 開頭清單照專案根實際的頂層資料夾算(假專案根放語料用到的那幾個);設計審鏡頭與接手視圖共用 _spec_path_dirs / _spec_path_res
    import shutil as _sh
    _noted_root = Path(tempfile.mkdtemp(prefix="gctl-layout-noted-"))
    try:
        for _d in ("app", "core", "feature", "payments", "android"):
            (_noted_root / _d).mkdir()
        _noted_dirs = m._spec_path_dirs(_noted_root)
    finally:
        _sh.rmtree(_noted_root, ignore_errors=True)
    lens = {c[0] for c in m._lens_spec_code_cands(text, _noted_dirs)}
    handoff = set(m._spec_path_res(_noted_dirs)[2].findall(text))
    for p in noted:
        cell("筆記裡的路徑", "設計審鏡頭", p, p in lens, True)
        cell("筆記裡的路徑", "接手視圖", p, p in handoff, True)
    # 模組與資料夾互轉:檔 → 模組資料夾(認最近的建置檔);模組路徑 → 資料夾(另外指定資料夾的模組,各段接起來不是它的資料夾)
    build_dirs = {"app", "core/money", "feature/checkout/impl", "payments/legacy-pay-impl", "build-logic/convention"}
    for rel, want in (("app/src/demo/kotlin/A.kt", "app"), ("feature/checkout/impl/src/test/kotlin/T.kt", "feature/checkout/impl"),
                      ("payments/legacy-pay-impl/src/main/kotlin/L.kt", "payments/legacy-pay-impl"),
                      ("build-logic/convention/src/main/kotlin/P.kt", "build-logic/convention"),
                      ("feature/checkout/readme.md", None), ("gradle/libs.versions.toml", None), ("settings.gradle.kts", None)):
        cell("檔到模組", "往上找建置檔", rel, m._gradle_module_of(build_dirs, rel), want)
    for mod, want in ((":feature:checkout:impl", "feature/checkout/impl"), (":legacy-pay", "payments/legacy-pay-impl")):
        cell("模組路徑到資料夾", "各段接起來", mod, "/".join(m._gradle_module_parts(mod) or []), want)

    # 已知答錯清單(2026-12-15 量到的現況;哪一批修哪幾格見 Projects/Android多模組支援總路線_計劃〈分批順序〉)。
    # 「是不是測試」用原始碼集名(src/ 的下一段)寫,展開成那個名字的每條路徑。
    variant_sets = ["testDemo", "testDebug", "testDemoDebug", "commonTest", "jvmTest", "androidUnitTest", "androidHostTest",
                    "screenshotTest", "testFixtures", "sharedTest", "androidTestDemo", "androidTestDebug",
                    "androidInstrumentedTest", "androidDeviceTest"]
    # 2026-12-17 原始碼集分類統一判測試:風險掃描那一家、每支檔有家、實機驗收預設排除、選擇點修掉了;測試地圖歸後一半計劃
    # 實機驗收預設排除只認有官方保證的前綴那一半(代碼審第一輪正確性席:以 Test 結尾的可能是產品風味的正式碼,排除會放鬆把關);
    # 下面八個名字照舊在驗收範圍(多驗不少驗),等後一半計劃的專案宣告
    known_sets = {"測試地圖": variant_sets + ["androidTest"],
                  "實機驗收預設排除": ["commonTest", "jvmTest", "androidUnitTest", "androidHostTest", "screenshotTest", "sharedTest",
                               "androidInstrumentedTest", "androidDeviceTest"],
                  # 每支檔有家:以 Test 結尾的名字要同模組有跨平台形狀的正式碼原始碼集當旁證;語料裡這兩個在只有 src/main 的
                  # Android 模組,照舊要家(多要求、不漏;產品風味叫 abTest 的正式碼才不會被免家)
                  "每支檔有家": ["screenshotTest", "sharedTest"]}
    known = {("是不是測試", jn, rel) for jn, sets in known_sets.items() for rel, _ in paths
             if rel.split("/src/")[1].split("/")[0] in sets}
    # 下面五格留著不修(Projects/模組種類看旁證與任務不收篩選要講_計劃〈語料與筆記〉):
    # 任務名兩格:跨平台與新外掛的任務名照使用者裁不進合併快篩,退回逐支跑(合併那一行會講它只認哪種寫法)
    known |= {("任務名", "本機測試任務", t) for t in ("jvmTest", "testAndroidHostTest")}
    # 自家外掛兩格:建置檔只有自家外掛名、模組資料夾又沒有旁證時事前認不出(不靠外掛名字猜);寫錯的指令在 Gradle 回報任務不收 --tests 時由事後翻譯講
    known |= {("模組是不是 Android", "建置檔字樣加旁證", n) for n in ("自家外掛別名", "自家外掛 id")}
    # 模組另外指定資料夾:要寫進模組指令表才對得到資料夾;沒寫的同樣由事後翻譯講
    known.add(("模組路徑到資料夾", "各段接起來", ":legacy-pay"))
    extra, fixed = sorted(wrong - known), sorted(known - wrong)
    check("S1 沒有清單以外的格子答錯(有就是回歸,或新加的列還沒歸類)", not extra, f"{len(extra)} 格:{extra}")
    check("S1 清單裡沒有已經答對的格子(修好了要從 known 移走)", not fixed, f"{len(fixed)} 格:{fixed}")
    check("S1 語料格子數(加減列時一起改這個數)", total == 28 * 7 + 28 + 6 + 10 + 12 + 7 + 2, str(total))
    print("  ✓ t_android_layout_corpus")


# ---------------------------------------------------------------------------
# 模組種類看旁證與任務不收篩選要講(Projects/模組種類看旁證與任務不收篩選要講_計劃;預期值照那份計劃的〈預期值表〉逐列)
# ---------------------------------------------------------------------------
_MK_CUSTOM = 'plugins {\n id("lab.android.library")\n}\n'
_MK_JVM = 'plugins {\n id("lab.jvm.library")\n}\n'
_MK_APP = 'plugins {\n id("com.android.application")\n}\nandroid {\n namespace = "x"\n}\n'
_MK_MAN, _MK_RES = "src/main/AndroidManifest.xml", "src/main/res"
_MK_L1 = "Problem configuring task {t} from command line."
_MK_L2 = "> Unknown command-line option '--tests'."
_MK_HINT_TEST = ("Gradle 回報任務 {t} 不收 --tests:測試指令的任務改成帶變體的單元測試任務(例 test<Variant>UnitTest;"
                 "有 flavor 時 test<Flavor>DebugUnitTest;./gradlew tasks --all 看實際名稱)")
_MK_HINT_OTHER = "Gradle 回報任務 {t} 不收 --tests:它不是單一的測試任務,測試指令改用收 --tests 的那一個(./gradlew tasks --all 看實際名稱)"
_MK_WHY_HEAD = "任務 {t} 是 Android 的 test 任務,不收 --tests、也不會只跑那一支"
_MK_MERGE_NOTE = ("合併快篩只認這一種寫法:整條指令一個 Gradle 段、裡面恰好一個帶模組路徑的任務 test 或 test<變體>UnitTest、用 --tests 帶一個 {method};"
                  "其他寫法(例:跨平台的 jvmTest、兩個 Gradle 段)照逐支跑,判定不受影響")


def _mk_tree(base, *items):
    """在 base 底下建東西:以 / 結尾的字串是資料夾、其他字串是空檔、(路徑, 文字) 是有內容的檔。回 base。"""
    for it in items:
        rel, txt = (it, "") if isinstance(it, str) else it
        p = base / rel
        if rel.endswith("/"):
            p.mkdir(parents=True, exist_ok=True)
        else:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(txt, encoding="utf-8")
    return base


def t_gradle_android_evidence():
    """[模組種類看旁證 S1 S2 S3] ①_gradle_android_evidence:模組資料夾有 src/main/AndroidManifest.xml(檔)、src/main/res(資料夾)、
    src 底下名字是裝置測試原始碼集的資料夾 → 回那一種(照這個順序取第一種;裝置測試有好幾個取名字排序最前);型態不對、名字相近、
    放錯位置、資料夾不存在、None、給的是檔 → None;模組資料夾是符號連結照看。②_gradle_blocked_tasks:`<模組>:test` 的模組只有自家外掛名
    但有旁證 → 擋;沒有旁證、純 JVM(有 src/main/resources)、資料夾對不到 → 不擋;給 module_dir 看那個資料夾;頂層 test 不看旁證;
    模組名不是英數的照舊不擋;選填的 basis 字典記每個擋下任務的依據(建置檔字樣排在旁證前面;同名任務只留第一次的),不給 basis 回的清單相同。
    ③_situation_rule_android_cmd_problem 的原因句在原本的字後面接「(判成 Android 的依據:…)」,只擋佔位字時沒有這一段。
    判準來源:計劃預期值表 S1、S2、S3(旁證三種照 Android 官方專案結構與測試設定頁)。
    應抓到的錯:旁證順序錯、不查檔或資料夾型態、直接比字首而把 androidUnitTest 算進來、頂層 test 也看旁證、依據記錯任務或記成固定字、
    建置檔字樣與旁證都有時記成旁證、basis 影響回傳、每段各建一本字典(前一段的依據變 None)、同一個任務的原因句印兩遍。"""
    import os
    import shutil
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-modkind-"))
    n = [0]

    def mod(*items):
        n[0] += 1
        d = tmp / f"m{n[0]}"
        d.mkdir()
        return _mk_tree(d, *items)

    try:
        ev = m._gradle_android_evidence
        for label, items, want in (
                ("有清單檔", [_MK_MAN], _MK_MAN),
                ("有資源資料夾、沒有清單檔", [_MK_RES + "/"], _MK_RES),
                ("只有 src/androidTest", ["src/androidTest/"], "src/androidTest"),
                ("androidTestDemo 與 androidInstrumentedTest → 名字排序在前的", ["src/androidTestDemo/", "src/androidInstrumentedTest/"],
                 "src/androidInstrumentedTest"),
                ("三種都有 → 清單檔", ["src/androidTest/", _MK_RES + "/", _MK_MAN], _MK_MAN),
                ("資源資料夾與裝置測試都有 → 資源資料夾", ["src/androidTest/", _MK_RES + "/"], _MK_RES),
                ("清單檔那個名字是資料夾", [_MK_MAN + "/"], None),
                ("src/main/res 是一般檔", [_MK_RES], None),
                ("src/androidTest 是一般檔", ["src/androidTest"], None),
                ("名字相近但不是(resources、test、小寫 androidtest、androidUnitTest、main/kotlin)",
                 ["src/main/resources/", "src/test/", "src/androidtest/", "src/androidUnitTest/", "src/main/kotlin/"], None),
                ("清單檔放在 src/debug", ["src/debug/AndroidManifest.xml"], None),
                ("清單檔放在模組資料夾最上層", ["AndroidManifest.xml"], None),
                ("res 放在模組資料夾最上層", ["res/"], None),
                ("空的模組資料夾", [], None)):
            d = mod(*items)
            got = ev(d)
            check(f"S1 {label} → {want}", got == want and ev(str(d)) == want, f"{got!r}")
        f = tmp / "afile"
        f.write_text("x", encoding="utf-8")
        check("S1 資料夾不存在、給 None、給的路徑是一般檔 → None", ev(tmp / "nope") is None and ev(None) is None and ev(f) is None,
              f"{ev(tmp / 'nope')!r} {ev(None)!r} {ev(f)!r}")
        d = mod("src")
        check("S1 模組資料夾存在而 src 是一般檔 → None、不丟例外", ev(d) is None, f"{ev(d)!r}")
        dead = tmp / "deadlink"
        os.symlink(tmp / "gone-target", dead)
        check("S1 模組資料夾是斷掉的符號連結 → None、不丟例外", ev(dead) is None, f"{ev(dead)!r}")
        if hasattr(os, "geteuid") and os.geteuid() != 0:   # root 身分跑時權限不生效,這一列跳過
            d = mod("src/androidTest/")
            os.chmod(d / "src", 0)
            try:
                got = ev(d)
            finally:
                os.chmod(d / "src", 0o755)
            check("S1 src 拿掉讀取權限 → None、不丟例外", got is None, f"{got!r}")
        real = mod(_MK_RES + "/")
        link = tmp / "link"
        os.symlink(real, link)
        check("S1 模組資料夾是指到真資料夾的符號連結 → 照看", ev(link) == _MK_RES, f"{ev(link)!r}")
        # ── S2 ──
        root = _mk_tree(tmp / "proj", ("settings.gradle.kts", ""),
                        ("feat/build.gradle.kts", _MK_CUSTOM), "feat/" + _MK_MAN,
                        ("featres/build.gradle.kts", _MK_CUSTOM), "featres/" + _MK_RES + "/",
                        ("bare/build.gradle.kts", _MK_CUSTOM),
                        ("core/build.gradle.kts", _MK_JVM), "core/src/main/resources/", "core/src/test/",
                        ("app/build.gradle.kts", _MK_APP), "app/" + _MK_RES + "/",
                        "m/" + _MK_RES + "/",
                        ("payments/legacy-impl/build.gradle.kts", _MK_CUSTOM), "payments/legacy-impl/" + _MK_RES + "/")
        root2 = _mk_tree(tmp / "proj2", ("settings.gradle.kts", ""), ("feat/build.gradle.kts", _MK_CUSTOM), "feat/" + _MK_MAN)
        ev_man, ev_res, by_txt = "模組資料夾有 " + _MK_MAN, "模組資料夾有 " + _MK_RES, "建置檔有 Android 外掛字樣"
        legacy = root / "payments" / "legacy-impl"
        for label, tasks, proot, mdir, want in (
                ("自家外掛名加清單檔", [":feat:test"], root, None, {":feat:test": ev_man}),
                ("沒有開頭冒號的 feat:test", ["feat:test"], root, None, {"feat:test": ev_man}),
                ("自家外掛名加資源資料夾", [":featres:test"], root, None, {":featres:test": ev_res}),
                ("自家外掛名、沒有任何旁證", [":bare:test"], root, None, {}),
                ("純 JVM、有 src/main/resources 與 src/test", [":core:test"], root, None, {}),
                ("直寫 Android 外掛(另有資源資料夾)→ 依據是建置檔字樣", [":app:test"], root, None, {":app:test": by_txt}),
                ("沒有建置檔、只有 src/main/res", [":m:test"], root, None, {":m:test": ev_res}),
                ("模組另外指定資料夾、沒給 module_dir", [":legacy:test"], root, None, {}),
                ("同上、給 module_dir", [":legacy:test"], root, legacy, {":legacy:test": ev_res}),
                ("變體任務", [":feat:testDebugUnitTest"], root, None, {}),
                ("頂層 test、平台根沒有 Android 字樣、模組有清單檔", ["test", ":test"], root2, None, {}),
                ("頂層 test、平台根有 Android 字樣", ["test"], root, None, {"test": "平台根的建置檔有 Android 外掛字樣"}),
                ("頂層 :test、平台根有 Android 字樣", [":test"], root, None, {":test": "平台根的建置檔有 Android 外掛字樣"}),
                ("模組名是中文或有空白、給 module_dir 指到有清單檔的資料夾", [":模組:test", ":my mod:test"], root, root / "feat", {}),
                ("兩個任務各記各的依據", [":feat:test", ":core:test", ":app:test"], root, None, {":feat:test": ev_man, ":app:test": by_txt})):
            basis = {}
            got = m._gradle_blocked_tasks(tasks, proot, module_dir=mdir, basis=basis)
            plain = m._gradle_blocked_tasks(tasks, proot, module_dir=mdir)
            check(f"S2 {label} → 擋 {sorted(want)}", sorted(got) == sorted(want), f"{got}")
            check(f"S2 {label} → basis 記的依據", basis == want, f"{basis}")
            check(f"S2 {label} → 不給 basis 回的清單相同", plain == got, f"{plain} {got}")
        kept = {":feat:test": "先記的"}
        m._gradle_blocked_tasks([":feat:test", ":app:test"], root, basis=kept)
        check("S2 basis 裡已經記過的任務不蓋掉、沒記過的照記", kept == {":feat:test": "先記的", ":app:test": by_txt}, f"{kept}")
        ma = m._gradle_module_android
        check("S2 _gradle_module_android:建置檔字樣、旁證、都沒有、None", (ma(root / "app"), ma(root / "feat"), ma(root / "bare"), ma(None),
                                                               ma(root / "nope")) == (by_txt, ev_man, None, None, None),
              f"{ma(root / 'app')!r} {ma(root / 'feat')!r} {ma(root / 'bare')!r} {ma(None)!r} {ma(root / 'nope')!r}")

        # ── S3 ──
        def prob(cmd, proot=root):
            pdata = {"default_platform": "kotlin", "multiplatform": False,
                     "platforms": {"kotlin": {"profile_name": "kotlin-junit", "run_cmd": cmd, "root": str(proot)}}}
            return m._situation_rule_android_cmd_problem(pdata, str(proot / "feat" / "src" / "main" / "kotlin" / "A.kt"))

        def reason(t, basis):
            return _MK_WHY_HEAD.format(t=t) + f"(判成 Android 的依據:{basis})"

        for label, cmd, wants in (
                ("自家外掛名加清單檔", "./gradlew :feat:test --tests '*{method}'", [reason(":feat:test", ev_man)]),
                ("自家外掛名加資源資料夾", "./gradlew :featres:test --tests '*{method}'", [reason(":featres:test", ev_res)]),
                ("直寫 Android 外掛", "./gradlew :app:test --tests '*{method}'", [reason(":app:test", by_txt)]),
                ("頂層 test", "./gradlew test --tests '*{method}'", [reason("test", "平台根的建置檔有 Android 外掛字樣")]),
                ("兩個任務各接各的依據", "./gradlew :feat:test :app:test --tests '*{method}'",
                 [reason(":feat:test", ev_man) + ";" + reason(":app:test", by_txt)])):
            got = prob(cmd) or ""
            first = got.split("\n")[0]
            check(f"S3 {label} → 原因句在原本的字後面點名依據", all(w in first for w in wants), first)
            check(f"S3 {label} → 依據只出現在第一行、次數等於擋下的任務數",
                  got.count("判成 Android 的依據") == first.count("判成 Android 的依據") == wants[0].count("判成 Android 的依據"), got)
        got = (prob("./gradlew :feat:test --tests x && ./gradlew :app:test --tests '*{method}'") or "").split("\n")[0]
        check("S3 兩個 Gradle 段 → 兩個任務各一句、各接各的依據(前一段的也查得到)",
              (reason(":feat:test", ev_man) + ";" + reason(":app:test", by_txt)) in got and "None" not in got, got)
        for label, cmd in (("同一段寫兩次", "./gradlew :app:test :app:test --tests '*{method}'"),
                           ("兩段各寫一次", "./gradlew :app:test --tests x && ./gradlew :app:test --tests '*{method}'")):
            got = (prob(cmd) or "").split("\n")[0]
            check(f"S3 同一個任務{label} → 原因句只出現一次", got.count(_MK_WHY_HEAD.format(t=":app:test")) == 1
                  and got.count("判成 Android 的依據") == 1, got)
        got = prob("./gradlew test --tests '*{method}'") or ""
        check("S3 頂層 test 的依據不提模組資料夾", "模組資料夾有" not in got, got)
        got = prob("./gradlew :YOUR_MODULE:testDebugUnitTest --tests '*{method}'") or ""
        check("S3 只因為佔位字而擋 → 有原因、沒有「判成 Android 的依據」", "YOUR_MODULE" in got and "判成 Android 的依據" not in got, got)
        got = prob("./gradlew :YOUR_MODULE:testDebugUnitTest :feat:test --tests '*{method}'") or ""
        check("S3 佔位字加擋下的任務 → 依據只接在任務那一句", got.split("\n")[0].count("判成 Android 的依據") == 1
              and ("YOUR_MODULE 佔位;" + reason(":feat:test", ev_man)) in got, got)
        check("S3 沒有旁證的模組、純 JVM 模組 → 不擋(回 None)", prob("./gradlew :bare:test --tests '*{method}'") is None
              and prob("./gradlew :core:test --tests '*{method}'") is None, "")
        check("S2 `-p feat test`(算頂層的 test、不看旁證)→ 事前檢查不擋", prob("./gradlew -p feat test --tests '*{method}'", root2) is None,
              str(prob("./gradlew -p feat test --tests '*{method}'", root2)))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("  ✓ t_gradle_android_evidence")


def t_kill_gradle_tests_hint():
    """[模組種類看旁證 S4 S5] ①_kill_gradle_tests_hint:輸出裡有相鄰兩行「Problem configuring task <任務> from command line.」
    「> Unknown command-line option '--tests'.」(整行比對;先剝 ESC [ 開頭的終端控制序列——顏色、游標移動、清行,行尾的 \\r 去掉)→ 回一句翻譯:任務最後一段正好是 test 的講改成
    帶變體的單元測試任務,其他任務講它不是單一的測試任務;任務名過 _kill_esc 再截 60 字;找不到回空字串;256KB 的病態輸入 2 秒內。
    ②基準不綠的結果列兩處(逐支跑、合併快篩通過之後交列)都把這一句接進說明欄、放在失敗摘錄第一行;沒有那兩行時兩欄跟原本相同;
    選擇點對全部基準不綠的壞法取到的原因以這一句開頭。
    判準來源:計劃預期值表 S4、S5(那兩行是 2026-12-19 在多模組實驗專案實跑 Gradle 得到的原文;色碼那一列是審查席用 --console=rich 實跑的長相)。
    應抓到的錯:只看後一行、跨空行也算、沒剝色碼、用包含而不是整行比對、任務不是 test 也建議 test<Variant>UnitTest、只放說明欄
    (選擇點先讀失敗摘錄看不到)、只接了兩處的其中一處、沒有那兩行時也改了欄位。"""
    import json
    import os
    import shutil
    import subprocess as sp
    import time
    import types
    m = _load_lumos_inproc()
    h = m._kill_gradle_tests_hint
    t1 = ":feature:checkout:impl:test"

    def two(t, l2=_MK_L2):
        return _MK_L1.format(t=t) + "\n" + l2

    pre, post = "FAILURE: Build failed with an exception.\n\n* What went wrong:\n", "\n\n* Try:\n> Run with --help.\n\nBUILD FAILED in 1s\n"
    as_test, as_other = (lambda t: _MK_HINT_TEST.format(t=t)), (lambda t: _MK_HINT_OTHER.format(t=t))
    long_t, ctl_t = ":" + "a" * 200 + ":test", ":a\x07b:test"
    many_ctl_t = ":" + "\x07" * 100 + ":test"   # 代碼審 r1 c1:控制字元多到跳脫後超過 60 字,釘住「先跳脫、再截」的順序
    many_ctl_want = ":" + "\\u0007" * 9 + "\\u000"   # 跳脫後的前 60 字(1 + 6×9 + 5),手算、不叫被測函式
    for label, out, want in (
            ("相鄰兩行", pre + two(t1) + post, as_test(t1)),
            ("兩行的行尾都是 \\r\\n", (pre + two(t1) + post).replace("\n", "\r\n"), as_test(t1)),
            ("只有後一行、前一行是別的字", pre + "別的字\n" + _MK_L2 + post, ""),
            ("只有前一行", pre + _MK_L1.format(t=t1) + "\n> 別的\n", ""),
            ("兩行之間隔了一個空行", _MK_L1.format(t=t1) + "\n\n" + _MK_L2, ""),
            ("兩行順序反過來", _MK_L2 + "\n" + _MK_L1.format(t=t1), ""),
            ("別的選項 --info2", two(t1, "> Unknown command-line option '--info2'."), ""),
            ("一般的測試失敗", "java.lang.AssertionError: x\n> Task :app:testDebugUnitTest FAILED\nBUILD FAILED in 2s\n", ""),
            ("空字串", "", ""), ("None", None, ""),
            ("任務名是空的", two(""), ""),
            ("兩組取第一組", two(":a:test") + "\nxx\n" + two(":b:test"), as_test(":a:test")),
            ("第一組不成立、第二組成立", _MK_L1.format(t=":a:test") + "\nxx\n" + two(":b:test"), as_test(":b:test")),
            ("後一行被終端色碼夾住", _MK_L1.format(t=t1) + "\n\x1b[33m> \x1b[39mUnknown command-line option '--tests'.\n", as_test(t1)),
            ("前一行被終端色碼夾住", "\x1b[31m" + _MK_L1.format(t=t1) + "\x1b[0m\n" + _MK_L2, as_test(t1)),
            ("前一行前面有清行序列、後一行後面有 ESC[0K", "\x1b[2K" + _MK_L1.format(t=t1) + "\n" + _MK_L2 + "\x1b[0K\n", as_test(t1)),
            ("游標移動序列夾在後一行前面", _MK_L1.format(t=t1) + "\n\x1b[1B" + _MK_L2, as_test(t1)),
            ("前一行前面多了字", "> " + two(t1), ""),
            ("前一行後面多了字", _MK_L1.format(t=t1) + " x\n" + _MK_L2, ""),
            ("後一行後面多了字", two(t1) + " x", ""),
            ("後一行前面多了字", two(t1, " " + _MK_L2), ""),
            ("任務 :app:check", two(":app:check"), as_other(":app:check")),
            ("任務 :app:connectedDebugAndroidTest", two(":app:connectedDebugAndroidTest"), as_other(":app:connectedDebugAndroidTest")),
            ("任務 :app:mytest(最後一段不是正好 test)", two(":app:mytest"), as_other(":app:mytest")),
            ("任務 :test:check(test 不在最後一段)", two(":test:check"), as_other(":test:check")),
            ("任務 test(沒有模組前綴)", two("test"), as_test("test")),
            ("任務 :test", two(":test"), as_test(":test")),
            ("任務名長 200 字 → 截 60 字", two(long_t), as_test(long_t[:60])),
            ("任務名有控制字元 → 跳脫後才放", two(ctl_t), as_test(m._kill_esc(ctl_t)[:60])),
            ("任務名 100 個控制字元 → 先跳脫再截 60 字", two(many_ctl_t), as_test(many_ctl_want))):
        got = h(out)
        check(f"S4 {label}", got == want, f"{got!r}")
    check("S4 兩種句子連同 60 字任務名都不到 200 字、控制字元不原樣出現", len(h(two(long_t))) < 200 and len(as_other("x" * 60)) < 200
          and "\x07" not in h(two(ctl_t)) and len(many_ctl_want) == 60 and len(h(two(many_ctl_t))) < 200,
          f"{len(h(two(long_t)))} {h(two(ctl_t))!r} {len(h(two(many_ctl_t)))}")
    size = 256 * 1024
    for label, out in (("每一行都是前一行的開頭、沒有結尾", ("Problem configuring task " * 8 + "\n") * (size // 201)),
                       ("只有一行", "Problem configuring task " * (size // 25))):
        t0 = time.monotonic()
        got = h(out)
        el = time.monotonic() - t0
        check(f"S4 256KB 病態輸入({label})→ 空字串、2 秒內", got == "" and el < 2.0, f"{got[:80]!r} {el:.2f}s")
    # ── S5:兩欄怎麼接(兩處共用的那一支)──
    hint = as_test(t1)
    orig_ex = "* What went wrong:\n" + two(t1)
    d0 = "baseline 非綠(rc=1)"
    got = m._kill_base_red_hint(d0, orig_ex, pre + two(t1) + post)
    check("S5 有那兩行 → 說明欄接「;翻譯句」、失敗摘錄第一行是翻譯句、後面是原本的摘錄", got == (d0 + ";" + hint, hint + "\n" + orig_ex), str(got))
    got = m._kill_base_red_hint(d0, orig_ex, "java.lang.AssertionError: x\nBUILD FAILED\n")
    check("S5 沒有那兩行 → 兩欄跟原本逐字相同", got == (d0, orig_ex), str(got))
    big = "x" * m._KILL_EXCERPT_MAX
    got = m._kill_base_red_hint(d0, big, two(t1))
    check("S5 翻譯句加原本的摘錄超過上限 → 截在上限、翻譯句完整留在最前面",
          len(got[1]) == m._KILL_EXCERPT_MAX and got[1].startswith(hint + "\nxxx"), f"{len(got[1])} {got[1][:120]!r}")
    # ── S5:合併快篩通過之後交列的那一段 ──
    cmd_t = "./gradlew :a:testDebugUnitTest --tests '*{method}'"
    for label, out, has in (("那兩行", pre + two(t1) + post, True), ("一般的失敗", "java.lang.AssertionError: x\nBUILD FAILED in 2s\n", False)):
        c = types.SimpleNamespace(pdata={}, run_cmd=cmd_t, results=[], plat="kotlin", wt="/nonexistent-lumos-wt",
                                  baselines={m._run_cmd_expand(cmd_t, "alphaCase", name_filter="ident"): (1, out, 0.1, False, False)})
        back = m._kill_merge_emit(c, [{"test": "alphaCase"}], True, "", "ident", ["alphaCase"])
        row = c.results[0] if c.results else {}
        base_ex = m._kill_fail_excerpt(out, "/nonexistent-lumos-wt")
        want_d, want_ex = (d0 + ";" + hint, (hint + "\n" + base_ex)[:m._KILL_EXCERPT_MAX]) if has else (d0, base_ex)
        check(f"S5 合併之後交列、基準輸出是{label} → 判定 abort、說明欄與失敗摘錄照表", not back and row.get("verdict") == "abort"
              and row.get("detail") == want_d and row.get("fail_excerpt") == want_ex, str(row)[:600])
    # ── S5:逐支跑(整段實跑 lumos guard kill)與選擇點讀到的原因 ──
    root, v = _mk_kill_env()
    try:
        def lum(*a):
            return sp.run([sys.executable, GRAPHCTL, "--vault", str(v), *a], capture_output=True, text=True, cwd=root,
                          env=dict(os.environ, LUMOS_KILL_TIMEOUT_FLOOR="3"))

        r = lum("guard", "kill-add", "Systems/Limit", "上限恆為5", "--file", "prod.py", "--old", "LIMIT = 5", "--new", "LIMIT = 99", "--note", "上限被放寬")
        check("S5 前置:配方寫得進去", r.returncode == 0, r.stderr[-300:])
        for label, text, has in (("那兩行", "* What went wrong:\n" + two(t1) + "\n", True), ("一般的失敗", "AssertionError: boom\n", False)):
            (root / "fake_gradle.py").write_text(f"import sys\nsys.stdout.write({text!r})\nsys.exit(1)\n", encoding="utf-8")
            (root / ".lumos" / "config.json").write_text('{"test": {"run_cmd": "python3 fake_gradle.py {method}"}}', encoding="utf-8")
            sp.run(["git", "-C", str(root), "add", "-A"], capture_output=True)   # 殺傷力驗證在隔離複本裡跑,只看得到提交過的檔
            sp.run(["git", "-C", str(root), "commit", "-qm", "fake gradle"], capture_output=True)
            r = lum("guard", "kill", "Systems/Limit", "--json")
            try:
                row = json.loads(r.stdout.strip().splitlines()[-1])["results"][0]
            except (ValueError, IndexError, KeyError):
                row = {}
            base_ex = m._kill_fail_excerpt(text, "/nonexistent-lumos-wt")
            want_d, want_ex = (d0 + ";" + hint, hint + "\n" + base_ex) if has else (d0, base_ex)
            check(f"S5 逐支跑、測試指令印{label}、離開碼 1 → 判定 abort、說明欄照表", row.get("verdict") == "abort" and row.get("detail") == want_d,
                  f"rc={r.returncode} {str(row)[:500]} {r.stderr[-300:]}")
            check(f"S5 逐支跑、{label} → 失敗摘錄照表", (row.get("fail_excerpt") or "").strip() == want_ex.strip(), repr(row.get("fail_excerpt")))
            if has:
                got = m._choice_kill_judge(["k"], {"k": row})
                check("S5 選擇點對全部基準不綠的壞法 → 跑不出結果、原因是基準不綠、摘錄以翻譯句開頭",
                      got[0] == "no_result" and got[2] == m._CHOICE_BASE_RED and got[3].startswith(hint), str(got)[:400])
    finally:
        shutil.rmtree(root, ignore_errors=True)
    print("  ✓ t_kill_gradle_tests_hint")


def t_guard_kill_abort_prints_excerpt():
    """[測試沒跑或跑壞時輸出講原因 S3] lumos guard kill 不帶 --json 時,判定 abort(基準不綠)的那一列後面接著印它的失敗摘錄(_kill_excerpt_show,縮排四格);
    同一次指令裡摘錄跟前面某一列一字不差時只印「摘錄同上」;不是 abort 的列不印;帶 --json 時標準輸出只有一行 JSON。
    判準來源:計劃預期值表 S3(選擇點那篇問題單第 2 件:原因只在帳本、終端看不到)。
    應抓到的錯:abort 不印摘錄、每一列都重印同一段、殺掉的列也印、--json 時多印一段讓標準輸出不是一行 JSON。"""
    import json
    import os
    import shutil
    import subprocess as sp
    root, v = _mk_kill_env()
    try:
        def lum(*a):
            return sp.run([sys.executable, GRAPHCTL, "--vault", str(v), *a], capture_output=True, text=True, cwd=root,
                          env=dict(os.environ, LUMOS_KILL_TIMEOUT_FLOOR="3"))

        for old, new, note in (("LIMIT = 5", "LIMIT = 99", "上限被放寬"), ("n <= LIMIT", "n < LIMIT", "上限那一格被排除")):
            r = lum("guard", "kill-add", "Systems/Limit", "上限恆為5", "--file", "prod.py", "--old", old, "--new", new, "--note", note)
            check(f"前置:配方 {new} 寫得進去", r.returncode == 0, r.stderr[-300:])
        r = lum("guard", "kill", "Systems/Limit")
        check("基準是綠的、壞法被殺掉 → 沒有 abort,也不印摘錄", "abort" not in r.stdout and "AssertionError" not in r.stdout and "摘錄同上" not in r.stdout,
              f"rc={r.returncode} {r.stdout[-600:]}")
        # 假 Gradle 的錯誤句帶上測試名:兩支不同的測試各自一段不同的摘錄(代碼審 r1 測試與筆記席:原本只有一段摘錄,
        # 「前面印過任何一段就一律講摘錄同上」照綠)
        bad = ("FAILURE: Build failed with an exception.\n\n* What went wrong:\nTask 'tst_%s' not found in project ':app'.\n\n"
               "BUILD FAILED in 1s\n")
        (root / "fake_gradle.py").write_text(f"import sys\nsys.stdout.write({bad!r} % sys.argv[1])\nsys.exit(1)\n", encoding="utf-8")
        (root / ".lumos" / "config.json").write_text('{"test": {"run_cmd": "python3 fake_gradle.py {method}"}}', encoding="utf-8")
        with open(root / "test_guard.py", "a", encoding="utf-8") as f:
            f.write("def TestLimitPositive():\n    assert not prod.check(-1) or True\n")
        _note = (v / "Systems" / "Limit.md").read_text(encoding="utf-8")   # 只插一行合約:前面寫進去的兩條配方也存在這篇,整篇重寫會蓋掉
        _key = "  KEY:★INVARIANT★ 上限恆為5,超過必拒 [test:TestLimitFive] [kill:recipes]\n"   # 寫進配方後那一行會多接 [kill:recipes]
        check("前置:筆記裡找得到原本那一行合約", _note.count(_key) == 1, repr(_note[:400]))
        (v / "Systems" / "Limit.md").write_text(_note.replace(_key, _key + "  KEY:★INVARIANT★ 下限另守一支,負數照判 [test:TestLimitPositive]\n"),
                                                encoding="utf-8")
        sp.run(["git", "-C", str(root), "add", "-A"], capture_output=True)   # 殺傷力驗證在隔離複本裡跑,只看得到提交過的檔
        sp.run(["git", "-C", str(root), "commit", "-qm", "fake gradle"], capture_output=True)
        r = lum("guard", "kill-add", "Systems/Limit", "下限另守一支", "--file", "prod.py", "--old", "n <= LIMIT", "--new", "n <= LIMIT + 1",
                "--note", "上限多放一格")
        check("前置:第三條配方(另一支測試)寫得進去", r.returncode == 0, r.stderr[-300:])
        r = lum("guard", "kill", "Systems/Limit")
        lines = r.stdout.splitlines()
        idx = [i for i, ln in enumerate(lines) if " abort " in ln]
        check("前置:三條配方都判 abort", len(idx) == 3, r.stdout[-800:] + r.stderr[-300:])
        if len(idx) == 3:
            def after(k):   # 第 k 列 abort 底下、下一列之前印的那幾行
                return lines[idx[k] + 1:(idx[k + 1] if k + 1 < len(idx) else len(lines))]
            five = [k for k in range(3) if "[TestLimitFive]" in lines[idx[k]]]
            pos = [k for k in range(3) if "[TestLimitPositive]" in lines[idx[k]]]
            check("前置:兩列守 TestLimitFive、一列守 TestLimitPositive", len(five) == 2 and len(pos) == 1, r.stdout[-800:])
            if len(five) == 2 and len(pos) == 1:
                check("TestLimitFive 第一列 abort 後面印出含那一句的摘錄(縮排)",
                      any("Task 'tst_TestLimitFive' not found" in ln and ln.startswith("    ") for ln in after(five[0])), "\n".join(after(five[0])))
                check("TestLimitFive 第二列 abort 後面只印「摘錄同上」", any("摘錄同上" in ln for ln in after(five[1])), "\n".join(after(five[1])))
                check("摘錄不同的那一列(TestLimitPositive)印自己的摘錄,不講摘錄同上",
                      any("Task 'tst_TestLimitPositive' not found" in ln and ln.startswith("    ") for ln in after(pos[0]))
                      and not any("摘錄同上" in ln for ln in after(pos[0])), "\n".join(after(pos[0])))
            check("同一段摘錄在終端只出現一次", r.stdout.count("Task 'tst_TestLimitFive' not found") == 1
                  and r.stdout.count("Task 'tst_TestLimitPositive' not found") == 1 and r.stdout.count("摘錄同上") == 1, r.stdout[-800:])
        r = lum("guard", "kill", "Systems/Limit", "--json")
        out_lines = [ln for ln in r.stdout.splitlines() if ln.strip()]
        ok = len(out_lines) == 1
        try:
            ok = ok and all(x.get("verdict") == "abort" for x in json.loads(out_lines[0])["results"])
        except (ValueError, IndexError, KeyError):
            ok = False
        check("--json:標準輸出只有一行 JSON、不多印摘錄", ok, r.stdout[-600:])
    finally:
        shutil.rmtree(root, ignore_errors=True)
    print("  ✓ t_guard_kill_abort_prints_excerpt")


def t_kill_merge_gradle_note():
    """[模組種類看旁證 S6] 合併快篩因為指令形狀不合併時印的那一行:測試指令是 Gradle 指令(找得到 Gradle 段)、不是 C# 平台 → 在原句後面接一句
    講它只認哪種寫法;不是 Gradle 的指令照舊只印原句;C# 平台照舊是它自己那一句;記進 mg.plats 的原因字串都不變。
    判準來源:計劃預期值表 S6。應抓到的錯:不是 Gradle 的指令也接、C# 平台也接、補充句寫進原因字串、只對單一任務的指令接。"""
    import contextlib
    import io
    import shutil
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckm3-"))
    head = "⚠ app:這次不合併(指令形狀不支援),照逐支跑"
    cs_pentry = {"root": str(tmp), "profile": {"name_filter": "ident", "scaffold_ext": ".cs"}, "profile_name": "csharp-xunit"}
    try:
        for label, kw, want in (
                ("跨平台任務名 jvmTest", {"run_cmd": "./gradlew :shared:jvmTest --tests '*{method}'"}, head + ";" + _MK_MERGE_NOTE + "\n"),
                ("兩個任務", {"run_cmd": "./gradlew :app:testDebugUnitTest :lib:testDebugUnitTest --tests '*{method}'"}, head + ";" + _MK_MERGE_NOTE + "\n"),
                ("頂層 test(沒有模組路徑)", {"run_cmd": "./gradlew test --tests '*{method}'"}, head + ";" + _MK_MERGE_NOTE + "\n"),
                ("兩個 Gradle 段、任務名都合格", {"run_cmd": "./gradlew --stop && ./gradlew :a:testDebugUnitTest --tests '*{method}'"},
                 head + ";" + _MK_MERGE_NOTE + "\n"),
                ("不是 Gradle 的指令", {"run_cmd": "{python} tests/run.py {method}"}, head + "\n"),
                ("C# 平台", {"run_cmd": "dotnet test --filter FullyQualifiedName~{method}", "pentry": cs_pentry}, None)):
            mg = m._KillMerge(_ckm_time.monotonic() + 10 ** 6)
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                got = m._kill_merge_ready(mg, _ckm_ready_ctx(tmp, **kw), ["aCase", "bCase"])
            line = err.getvalue()
            check(f"S6 {label} → 不合併、記下的原因字串不變", got is None and mg.plats == {("app", None): (False, "指令形狀不支援")}, f"{got} {mg.plats}")
            if want is None:
                check(f"S6 {label} → 是 C# 那一句、沒有新的補充句", line.startswith(head + ";") and "只認 Gradle" in line and "改 run_cmd 也不會合併" in line
                      and "帶模組路徑的任務" not in line and line.count("\n") == 1, repr(line))
            else:
                check(f"S6 {label} → 印出的那一行照表", line == want, repr(line))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("  ✓ t_kill_merge_gradle_note")


# ---------------------------------------------------------------------------
# 路徑開頭與測試對應跟著模組走(Projects/路徑開頭與測試對應跟著模組走_計劃;預期值照那份計劃的〈預期值表〉逐列)
# ---------------------------------------------------------------------------
def _spd_root(dirs=(), files=()):
    """假專案根:建資料夾與空檔,回路徑。"""
    root = Path(tempfile.mkdtemp(prefix="gctl-spd-"))
    for d in dirs:
        (root / d).mkdir(parents=True, exist_ok=True)
    for f in files:
        (root / f).parent.mkdir(parents=True, exist_ok=True)
        (root / f).write_text("x\n", encoding="utf-8")
    return root


def t_spec_path_top_dirs():
    """[S1] 計劃裡的路徑認哪些開頭:固定六種加專案根實際的頂層資料夾;隱藏的、略過名單裡的、名字含空白的不認;超過 200 個取排序前 200、
    固定六種名字的實際資料夾不占名額;開頭過 re.escape、較短的名字不吃掉較長的;不傳開頭清單時跟改之前一樣只認固定六種。
    判準來源:計劃〈預期值表〉S1 各列(固定六種是計劃〈名詞〉列的六個名字,這裡寫死一份、不從被測程式取)。
    應抓到的錯:略過名單沒套、沒排序就截、固定名字占掉名額、開頭沒跳脫、預設值變成會讀專案根。"""
    import shutil
    print("t_spec_path_top_dirs")
    m = _load_lumos_inproc()
    six = ["app", "governance", "lib", "scripts", "skills", "src"]
    root = _spd_root(["app", "core", "feature", "notes", "build", ".github", "my dir", "a`b"], ["README.md"])
    roots = [root]
    try:
        dirs = m._spec_path_dirs(root)
        check("S1 固定六種加 core、feature、notes;不含 build、.github、my dir、名字有反引號的、README.md",
              dirs == sorted(six + ["core", "feature", "notes"]), str(dirs))
        os.symlink(root / "core", root / "linkdir")
        os.symlink(root / "README.md", root / "linkfile")
        os.symlink(root / "gone", root / "dangling")
        dirs2 = m._spec_path_dirs(root)
        for n in ("linkdir", "linkfile", "dangling"):
            os.unlink(root / n)
        check("S1 指到資料夾的符號連結算資料夾;指到檔的、斷掉的不算",
              dirs2 == sorted(six + ["core", "feature", "linkdir", "notes"]), str(dirs2))
        bare_re, bt_re, tick_re = m._spec_path_res(["app", "core"])
        got = bare_re.findall("見 ./app/a.kt、../app/b.kt、x/./app/c.kt、././core/d.kt、.../app/e.kt、/./app/f.kt")
        check("S1 開頭的 ./ 去掉再認(幾層都去);上層資料夾、路徑中間的 ./ 照舊不認", got == ["app/a.kt", "core/d.kt"], str(got))
        got = (bt_re.findall("`./app/a.kt` `../app/b.kt` `././core/c.kt` `./x/app/d.kt`"), tick_re.findall("`./app/a b.kt` `../app/c d.kt`"))
        check("S1 反引號裡開頭的 ./ 也去掉再認", got == (["app/a.kt", "core/c.kt"], ["app/a b.kt"]), str(got))
        check("S1 不存在的路徑與一支檔:只回固定六種、不丟例外",
              m._spec_path_dirs(root / "nope") == six and m._spec_path_dirs(root / "README.md") == six,
              f"{m._spec_path_dirs(root / 'nope')} {m._spec_path_dirs(root / 'README.md')}")
        big = _spd_root([f"m{i:03d}" for i in range(201)])
        roots.append(big)
        got = m._spec_path_dirs(big)
        check("S1 201 個合格資料夾:回 206 個,有 m199、沒有 m200",
              len(got) == 206 and "m199" in got and "m200" not in got and set(six) <= set(got), f"{len(got)}")
        big2 = _spd_root(["app", "lib", "src"] + [f"m{i:03d}" for i in range(201)])
        roots.append(big2)
        got = m._spec_path_dirs(big2)
        check("S1 固定六種名字的實際資料夾不占名額:仍是 206 個、m199 在、m200 不在",
              len(got) == 206 and "m199" in got and "m200" not in got, f"{len(got)} {'m199' in got}")

        def cands(text, d=dirs):
            return [k for k, _sp in m._lens_spec_code_cands(text, d)]
        t1 = "改 feature/login/src/main/java/com/x/Login.kt 與 `core/money/src/main/kotlin/Money.kt`"
        t2 = "見 notes/memo.txt、notes/tool.py、`notes/ledger.jsonl`、notes/readme.md"
        t3 = "lib/data.json、app/x.txt"
        t4 = "build/gen/A.kt、.github/x.py"
        check("S1 新認的開頭:兩個模組底下的檔都是候選", cands(t1) == ["feature/login/src/main/java/com/x/Login.kt",
                                                    "core/money/src/main/kotlin/Money.kt"], str(cands(t1)))
        check("S1 只有一套規則:什麼副檔名都收,.md 不收", cands(t2) == ["notes/memo.txt", "notes/tool.py", "notes/ledger.jsonl"],
              str(cands(t2)))
        check("S1 固定六種照舊", cands(t3) == ["lib/data.json", "app/x.txt"], str(cands(t3)))
        check("S1 略過名單與隱藏資料夾底下的不是候選", cands(t4) == [], str(cands(t4)))
        check("S1 不傳開頭清單:只有固定六種開頭的候選",
              [cands(t, None) for t in (t1, t2, t3, t4)] == [[], [], ["lib/data.json", "app/x.txt"], []],
              str([cands(t, None) for t in (t1, t2, t3, t4)]))
        sym = _spd_root(["c++", "a.b"])
        roots.append(sym)
        got = cands("改 c++/x.kt 與 aXb/x.kt、`a.b/y.kt`", m._spec_path_dirs(sym))
        check("S1 開頭含正規式符號:c++ 認得、點不當萬用字元", got == ["c++/x.kt", "a.b/y.kt"], str(got))
        pre = _spd_root(["app", "app2", "core", "core-ui"])
        roots.append(pre)
        got = cands("改 app2/x.kt、core-ui/y.kt", m._spec_path_dirs(pre))
        check("S1 較短的名字不吃掉較長的開頭", got == ["app2/x.kt", "core-ui/y.kt"], str(got))
        # 版型語料「筆記裡的路徑」那一列的六條路徑(跟 t_android_layout_corpus 同一批;那支測試負責已知答錯清單)
        noted = ["app/src/main/kotlin/A.kt", "core/money/src/main/kotlin/M.kt", "feature/checkout/impl/src/main/kotlin/C.kt",
                 "payments/legacy-pay-impl/src/main/kotlin/L.kt", "android/app/src/main/java/A.kt", "src/x/B.kt"]
        lay = _spd_root(["app", "core", "feature", "payments", "android", "src"])
        roots.append(lay)
        ld = m._spec_path_dirs(lay)
        text = "改 " + "、".join(f"`{p}`" for p in noted)
        lens = set(cands(text, ld))
        tick = set(m._spec_path_res(ld)[2].findall(text))
        check("S1 版型語料六條路徑:帶開頭清單時鏡頭與接手視圖都認得", lens == set(noted) and tick == set(noted),
              f"{sorted(set(noted) - lens)} {sorted(set(noted) - tick)}")
        here = os.getcwd()
        os.chdir(lay)   # 目前資料夾有 core 這個頂層資料夾:沒給開頭清單的呼叫不准去讀它
        try:
            bare = [k for k, _s in m._lens_spec_code_cands("改 `core/x.kt` 與 `app/y.kt`")]
        finally:
            os.chdir(here)
        check("S1 沒給開頭清單:只認固定六種,不去讀目前資料夾", bare == ["app/y.kt"], str(bare))
        outside = lay.parent / f"{lay.name}-out.py"   # 專案根外面真的有這支檔:穿越的寫法不准收
        outside.write_text("x", encoding="utf-8")
        try:
            got = m._lens_spec_code_files(lay, f"改 app/../../{lay.name}-out.py 與 `app/../../{lay.name}-out.py`", None, dirs=ld)
        finally:
            outside.unlink()
        check("S1 穿越到專案根外的路徑不收(也不算超過上限)", got[0] == [] and got[3] == [], str(got))
    finally:
        for r in roots:
            shutil.rmtree(r, ignore_errors=True)
    print("  ✓ t_spec_path_top_dirs")


def _spd_plan(root, body, name="甲"):
    _lr_write(root, {f"docs/kg-knowledge/Projects/{name}_計劃.md":
                     f"---\ntype: project\nstatus: doing\n---\n# {name}\n\n{body}\n"})
    return f"docs/kg-knowledge/Projects/{name}_計劃.md"


def _spd_handoff(root, name="甲", as_json=True):
    return run(root / "docs" / "kg-knowledge", "handoff", f"{name}_計劃", *(["--json"] if as_json else []))


def t_spec_path_shared():
    """[S2] 設計審鏡頭與接手視圖用同一支算開頭:三模組專案兩處都列得出三個模組的檔;把 _spec_path_dirs 換成只回固定六種,兩處同時只剩 app。
    判準來源:計劃〈預期值表〉S2 兩列。應抓到的錯:其中一個入口沒把開頭清單往下傳、或自己另算一份。"""
    import contextlib
    import io
    import json as _j
    import shutil
    from unittest.mock import patch
    print("t_spec_path_shared")
    m = _load_lumos_inproc()
    root = _nh_repo()
    files = ["app/src/main/java/A.kt", "core/money/src/main/kotlin/Money.kt", "feature/login/src/main/java/Login.kt"]
    for f in files:
        _nh_file(root, f)
    plan = _spd_plan(root, "會動 " + "、".join(f"`{f}`" for f in files) + "。")
    _nh_commit(root, "init")

    def lens():
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            m.cmd_dispatch_lens_spec(plan, repo=str(root), as_json=True)
        return _j.loads(buf.getvalue().strip().splitlines()[-1]).get("code_files")

    def handoff():
        r = run_inproc("handoff", "甲_計劃", "--json", vault=root / "docs" / "kg-knowledge")
        return sorted(x["path"] for x in _j.loads(r.stdout)["files"])
    real = m._spec_path_dirs
    seen = {}

    def arch_cands(dirs):
        """目標架構段抽到哪些候選:把宣告、比對、出口換成記錄器,只看抽候選那一步。"""
        with patch.object(m, "_arch_targets_at", lambda *_a, **_k: (["規則"], [])), \
                patch.object(m, "_arch_target_lens_split", lambda cands, _rules: (seen.__setitem__("c", list(cands)), ([], []))[1]), \
                patch.object(m, "_arch_legacy_apply", lambda _r, _h, _b, targets, _rules: targets), \
                patch.object(m, "_arch_target_text", lambda *_a, **_k: ""):
            m._dispatch_lens_spec_arch_text(root, "docs/kg-knowledge/", "改 core/money/src/main/kotlin/Money.kt 與 app/x.kt", dirs=dirs)
        return seen.get("c")
    try:
        check("S2 目標架構段的裸路徑:帶開頭清單時認得 core 底下的,不帶時只有 app 底下的",
              arch_cands(m._spec_path_dirs(root)) == ["core/money/src/main/kotlin/Money.kt", "app/x.kt"]
              and arch_cands(None) == ["app/x.kt"], f"{arch_cands(m._spec_path_dirs(root))} {arch_cands(None)}")
        with patch.object(m, "_dispatch_lens_spec_arch_text", lambda *_a, **k: (seen.__setitem__("d", k.get("dirs")), "")[1]), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            m._dispatch_lens_spec_with_arch(plan, repo=str(root), as_json=True)
        check("S2 外層把同一份開頭清單交給目標架構段", seen.get("d") == m._spec_path_dirs(root) and "core" in (seen.get("d") or []),
              str(seen.get("d")))
        n_calls = [0]

        def counting(r_):
            n_calls[0] += 1
            return real(r_)
        with patch.object(m, "_spec_path_dirs", counting), contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            m._dispatch_lens_spec_with_arch(plan, repo=str(root), as_json=True)
            n_arch = n_calls[0]
            rc_bad = m._dispatch_lens_spec_with_arch("docs/kg-knowledge/Projects/沒有_計劃.md", repo=str(root), as_json=True)
        check("S2 帶目標架構段的那條路只列一次專案根(鏡頭與目標架構段共用同一份)", n_arch == 1, str(n_arch))
        check("S2 計劃讀不到時外層照舊擋下、不丟例外", rc_bad == 2, str(rc_bad))
        _nh_file(root, "core/my file.kt")
        hf = m._handoff_files("改 `core/my file.kt`", root, root, m._spec_path_dirs(root))
        check("S2 接手視圖反引號那條(名字可含空白)也用同一份開頭清單", "core/my file.kt" in str(hf), str(hf))
        plan2 = _spd_plan(root, "會動 `core/nope/Missing.kt` 與 `zz/q.kt`。", name="乙")
        buf2 = io.StringIO()
        with contextlib.redirect_stdout(buf2), contextlib.redirect_stderr(io.StringIO()):
            m.cmd_dispatch_lens_spec(plan2, repo=str(root), as_json=True)
        d2 = _j.loads(buf2.getvalue().strip().splitlines()[-1])
        check("S2 鏡頭判認不得時用專案的開頭清單:core 底下不存在的檔不算認不得",
              d2.get("unknown_prefix_files") == ["zz/q.kt"], str(d2)[:300])
        check("S2 鏡頭列得出三個模組的檔", lens() == files, str(lens()))
        check("S2 接手視圖列得出三個模組的檔", handoff() == sorted(files), str(handoff()))
        m._spec_path_dirs = lambda _root: ["app", "governance", "lib", "scripts", "skills", "src"]
        got_l, got_h = lens(), handoff()
        check("S2 開頭清單換成只有固定六種:兩處同時只剩 app 底下那一支",
              got_l == [files[0]] and got_h == [files[0]], f"{got_l} {got_h}")
    finally:
        m._spec_path_dirs = real
        shutil.rmtree(root, ignore_errors=True)
    print("  ✓ t_spec_path_shared")


_SPD_UNKNOWN_ROW = ("`login/Login.kt`、`misc/notes.txt`、`https://x.test/a/b.js`、`../x/y.py`、`/abs/y.py`、`./app/b.kt`、`~/a/b.kt`、"
                    "`$HOME/a.kt`、`build/gen/A.kt`、`.github/x.py`、`login/Login.kt:12`、`Login.kt`")
_SPD_UNKNOWN_ROW2 = ("`**/*.g.cs`、`a/b*.kt`、`{a,b}/c.kt`、`~x/a.kt`、`github.com/x/y.git`、`C:/x/y.kt`、`1/2.0`、`com/x/Foo.kt`、"
                     "`rules/api.yml`")


def t_spec_path_skipped_said():
    """[S3] 略過的要講:存在但超過 5 支上限的檔、反引號裡開頭認不得的路徑,鏡頭各印一行並放進 JSON,接手視圖印認不得那一行;
    名字裡的控制字元不原樣印、整行有字數上限;兩種都沒有時不多印;提交寫法「只在提交裡」那份清單不因為繼續看而變多。
    判準來源:計劃〈預期值表〉S3 各列。應抓到的錯:收滿就跳出(沒有記超過的)、繼續看時往「只在提交裡」加東西、
    認不得的過濾條件少一項、名字沒過出口、整行沒截、沒東西也印。"""
    import shutil
    print("t_spec_path_skipped_said")
    m = _load_lumos_inproc()
    ESC = "\x1b"
    fixed = ["app", "governance", "lib", "scripts", "skills", "src"]
    got = m._spec_path_unknown(_SPD_UNKNOWN_ROW.replace("、", " "), fixed)
    check("S3 認不得的只留兩支(網址、上層、絕對、./ 接認得的開頭、家目錄、變數、略過名單、隱藏、帶行號、沒斜線都不列)",
          got == ["login/Login.kt", "misc/notes.txt"], str(got))
    got0 = m._spec_path_unknown("`app/a.kt` `zz/b.kt`")
    check("S3 沒給開頭清單:認得的是固定六種", got0 == ["zz/b.kt"], str(got0))
    got = m._spec_path_unknown(_SPD_UNKNOWN_ROW2.replace("、", " "), fixed)
    check("S3 萬用字元、~user、網域名、磁碟代號、全數字副檔名不列;套件路徑與子資料夾相對寫法照列",
          got == ["com/x/Foo.kt", "rules/api.yml"], str(got))
    got = m._spec_path_unknown("`zz/readme.md` `zz/../b.kt` `zz/a.kt` `zz/a.kt` `zz/ok.kt`", fixed)
    check("S3 .md 與中間有上層資料夾段的不列;同一支只列一次", got == ["zz/a.kt", "zz/ok.kt"], str(got))
    got = m._spec_path_unknown("`./zz/a.kt` `zz/a.kt` `././yy/b.kt` `./app/c.kt` `./.github/d.py` `./../x/e.kt`", fixed)
    check("S3 開頭的 ./ 去掉再判:開頭認不得的照列(不帶 ./、跟不帶的算同一支),認得的與隱藏、上層的不列",
          got == ["zz/a.kt", "yy/b.kt"], str(got))
    got = m._spec_path_unknown("`zz/e\u0301.kt` `zz/\u00e9.kt` `zz/z.kt`", fixed)
    check("S3 同一支的兩種編碼寫法只列一次,列出來的是 NFC", got == ["zz/\u00e9.kt", "zz/z.kt"], str([ascii(g) for g in got]))
    got = m._spec_path_unknown(" ".join(f"`zz/a{c}b.kt`" for c in "*?[]{}") + " `zz/ok.kt`", fixed)
    check("S3 六個萬用字元各一例都不列", got == ["zz/ok.kt"], str(got))
    got = m._spec_path_unknown(" ".join(f"`zz/f{i}.kt`" for i in range(205)), fixed)
    check("S3 認不得的最多記 200 支", len(got) == 200 and got[-1] == "zz/f199.kt", f"{len(got)}")
    got = m._spec_path_unknown("x" * m._ARCH_TARGET_SPEC_SCAN_MAX + " `zz/late.kt`", fixed)
    check("S3 只掃正文前面那一段(跟目標架構段同一個上限)", got == [], str(got))
    line = m._spec_path_unknown_line(["zz/" + "a" * 200 + ".kt"])
    check("S3 每個名字最長取 120 個字、標明原長", "原長 206 字" in line and "a" * 118 not in line and "a" * 117 in line, line[:260])
    import re as _re

    def whole(ln):   # 名字的標記成對、跳脫序列沒被切一半
        return (ln.count(m._LENS_NAME_OPEN) == ln.count(m._LENS_NAME_CLOSE)
                and "\\" not in _re.sub(r"\\u[0-9a-fA-F]{4}", "", ln))
    wide = [f"zz{i}/{ESC * 110}.kt" for i in range(20)]
    line = m._spec_path_unknown_line(wide)
    k = line.count(m._LENS_NAME_OPEN)
    names_part = line.rsplit("…(", 1)[0]
    check("S3 整行放不下時以整個名字為單位少列:標記成對、跳脫不切半、整行(連行尾那句)不超過 1500 字、寫明只列前幾支",
          0 < k < 20 and whole(line) and len(names_part) < len(line) <= 1500 and "(共 20 支):" in line
          and line.endswith(f"…(只列前 {k} 支)"), f"{k} {len(line)} {line[-40:]!r}")
    one_more = m._spec_path_unknown_line(wide[:k + 1])
    check("S3 整行上限的邊界:剛好放得下的支數全列、不加尾註;多一支才少列",
          m._spec_path_unknown_line(wide[:k]).count(m._LENS_NAME_OPEN) == k and "沒列" not in m._spec_path_unknown_line(wide[:k])
          and one_more.count(m._LENS_NAME_OPEN) == k and one_more.endswith(f"…(只列前 {k} 支)"), one_more[-40:])
    w25 = m._spec_path_unknown_line(wide + [f"zz{i}/b.kt" for i in range(20, 25)])
    o25 = m._spec_path_over_line(wide + [f"app/b{i}.kt" for i in range(5)], False)
    check("S3 名字多又寬:總數與實際列出的支數對得上(只有一句「只列前幾支」,沒有另一個數字)",
          "(共 25 支):" in w25 and w25.endswith(f"…(只列前 {k} 支)") and w25.count(m._LENS_NAME_OPEN) == k and "20" not in w25
          and "另有 25 支" in o25 and o25.endswith(f"…(只列前 {o25.count(m._LENS_NAME_OPEN)} 支)")
          and 0 < o25.count(m._LENS_NAME_OPEN) < 20 and "20" not in o25, w25[:60] + w25[-30:] + o25[:40] + o25[-30:])
    for n_, tail_ in ((1, ""), (19, ""), (20, ""), (21, "…(只列前 20 支)"), (22, "…(只列前 20 支)")):
        ul = m._spec_path_unknown_line([f"zz/u{i}.kt" for i in range(n_)])
        ol = m._spec_path_over_line([f"app/o{i}.kt" for i in range(n_)], False)
        check(f"S3 列名上限的分界({n_} 支):列 {min(n_, 20)} 個名字,{'寫明只列前 20 支' if tail_ else '不加尾註'};認不得那一行一律寫總數",
              ul.count(m._LENS_NAME_OPEN) == min(n_, 20) == ol.count(m._LENS_NAME_OPEN) and f"沒算(共 {n_} 支):" in ul
              and f"另有 {n_} 支超過 5 支上限" in ol and ("只列前" in ul) == bool(tail_) == ("只列前" in ol)
              and ul.endswith(tail_ or "›") and ol.endswith(tail_ or "›"), ul[:50] + ul[-20:] + " | " + ol[:30] + ol[-20:])
    base = m._spec_path_said("", wide[:2])
    pad = "x" * (1500 - len(base))
    check("S3 整行剛好 1500 字照列、多一個字就少列一支;開頭本身就超過上限時第一個名字照列",
          m._spec_path_said(pad, wide[:2]) == pad + base and m._spec_path_said(pad + "x", wide[:2]).endswith("…(只列前 1 支)")
          and m._spec_path_said("x" * 1600, wide[:2]).count(m._LENS_NAME_OPEN) == 1
          and m._spec_path_said("頭:", []) == "頭:", f"{len(base)}")
    x3 = m._spec_path_said(pad, wide[:3])   # 前兩個名字剛好 1500 字、還有第三個:行尾那句也算進上限,所以只列一個
    check("S3 行尾那句也算進整行上限:名字剛好放滿、還要加行尾那句時再少列一支",
          len(x3) <= 1500 and x3.count(m._LENS_NAME_OPEN) == 1 and x3.endswith("…(只列前 1 支)"), f"{len(x3)} {x3[-20:]!r}")
    line = m._spec_path_over_line([f"app/g{i}.kt" for i in range(25)], True)
    check("S3 超過上限那一行:沒看完時寫「至少」、超過 20 支只列前 20 支",
          "另有至少 25 支" in line and line.endswith("…(只列前 20 支)") and line.count(m._LENS_NAME_OPEN) == 20 and "app/g19.kt" in line
          and "app/g20.kt" not in line, line[:200])
    check("S3 超過上限那一行:看完了就不寫「至少」", "另有 1 支" in m._spec_path_over_line(["app/g.kt"], False),
          m._spec_path_over_line(["app/g.kt"], False))
    big = _spd_root((), [f"app/h{i:03d}.kt" for i in range(210)])
    try:
        text = " ".join(f"app/h{i:03d}.kt" for i in range(210))
        cf, only, tr, over, more = m._lens_spec_code_files(big, text, None)
        check("S3 超過上限的最多記 200 支,記滿算沒看完、但不算「算到一半」",
              len(cf) == 5 and only == [] and tr is False and len(over) == 200 and over[0] == "app/h005.kt" and more is True,
              f"{len(cf)} {tr} {len(over)} {more}")
        import time as _t
        real_mono, calls = _t.monotonic, [0]

        def fake_mono():
            calls[0] += 1
            return 0.0 if calls[0] <= 6 else 10.0
        _t.monotonic = fake_mono
        try:
            got7 = m._lens_spec_code_files(big, " ".join(f"app/h{i:03d}.kt" for i in range(7)), None, deadline=5.0)
        finally:
            _t.monotonic = real_mono
        check("S3 收滿之後時間預算用完:停下、記成沒看完,「算到一半」不設",
              got7 == ([f"app/h{i:03d}.kt" for i in range(5)], [], False, ["app/h005.kt"], True), str(got7))
    finally:
        shutil.rmtree(big, ignore_errors=True)
    check("S3 開頭在清單裡的不算認不得", m._spec_path_unknown("`login/Login.kt` `core/M.kt`", fixed + ["login"]) == ["core/M.kt"],
          str(m._spec_path_unknown("`login/Login.kt` `core/M.kt`", fixed + ["login"])))
    roots = []

    def line_of(text, key):
        return next((ln for ln in text.splitlines() if key in ln), "")
    try:
        # ① 7 支存在的檔加認不得的那一列
        root = _nh_repo()
        roots.append(root)
        seven = [f"app/f{i}.kt" for i in range(1, 8)]
        for f in seven:
            _nh_file(root, f)
        plan = _spd_plan(root, "依序 " + "、".join(seven) + "。另見 " + _SPD_UNKNOWN_ROW)
        _nh_commit(root, "init")
        r, d = _lr_lens(root, plan)
        t = d.get("text", "")
        over = line_of(t, "超過 5 支上限")
        unk = line_of(t, "開頭不在認得的頂層資料夾裡")
        check("S3 鏡頭:code_files 是前 5 支、over_cap_files 是第 6、7 支",
              r.returncode == 0 and d.get("code_files") == seven[:5] and d.get("over_cap_files") == seven[5:]
              and d.get("over_cap_more") is False, str(d)[:400])
        check("S3 鏡頭:有一行講另有 2 支超過上限並列出名字、沒有「算到一半」",
              "另有 2 支" in over and "app/f6.kt" in over and "app/f7.kt" in over and "算到一半" not in t
              and d.get("scan_truncated") is False, over or t[:400])
        check("S3 鏡頭:認不得那一行列出那兩支,JSON 同一份",
              "login/Login.kt" in unk and "misc/notes.txt" in unk and "build/gen" not in unk
              and d.get("unknown_prefix_files") == ["login/Login.kt", "misc/notes.txt"], unk or str(d)[:400])
        hj = _spd_handoff(root)
        ht = _spd_handoff(root, as_json=False)
        hunk = line_of(ht.stdout, "開頭不在認得的頂層資料夾裡")
        import json as _j
        check("S3 接手視圖:文字有認不得那一行、JSON 有同一份清單",
              "login/Login.kt" in hunk and "misc/notes.txt" in hunk
              and _j.loads(hj.stdout).get("unknown_prefix_files") == ["login/Login.kt", "misc/notes.txt"], hunk or ht.stdout[:400])
        # ② 只有認不得的:25 支,第一支夾一個 ESC
        root = _nh_repo()
        roots.append(root)
        names = [f"lo{ESC}gin/X.kt"] + [f"zz{i}/F{i}.kt" for i in range(24)]
        plan = _spd_plan(root, "只有 " + " ".join(f"`{n}`" for n in names))
        _nh_commit(root, "init")
        r, d = _lr_lens(root, plan)
        unk = line_of(d.get("text", ""), "開頭不在認得的頂層資料夾裡")
        check("S3 沒有任何找得到的程式檔也印認不得那一行;列 20 個名字、寫明共 25 支;JSON 25 項",
              r.returncode == 0 and "共 25 支" in unk and unk.count(m._LENS_NAME_OPEN) == 20
              and len(d.get("unknown_prefix_files") or []) == 25, unk or str(d)[:400])
        ht = _spd_handoff(root, as_json=False)
        hunk = line_of(ht.stdout, "開頭不在認得的頂層資料夾裡")
        check("S3 控制字元不原樣印:鏡頭與接手視圖的輸出都沒有 ESC,而那支名字有列出來",
              ESC not in d.get("text", ESC) and ESC not in ht.stdout and "gin/X.kt" in unk and "gin/X.kt" in hunk,
              repr(unk[:200]) + repr(hunk[:200]))
        # ③ 整行上限:20 支各含 110 個 ESC 的名字,加 1 支存在的檔
        root = _nh_repo()
        roots.append(root)
        _nh_file(root, "app/real.kt")
        plan = _spd_plan(root, "改 `app/real.kt`。" + " ".join(f"`zz{i}/{ESC * 110}.kt`" for i in range(20)))
        _nh_commit(root, "init")
        r, d = _lr_lens(root, plan)
        unk = line_of(d.get("text", ""), "開頭不在認得的頂層資料夾裡")
        hunk = line_of(_spd_handoff(root, as_json=False).stdout, "開頭不在認得的頂層資料夾裡")
        check("S3 整行上限:兩邊那一行的名字都整個列或整個不列、寫明只列前幾支,鏡頭仍印出找得到的程式檔那一段",
              0 < len(unk) <= 1500 and "…(只列前 " in unk and unk.endswith(" 支)") and whole(unk) and unk == hunk
              and "計劃提到並找得到的程式檔" in d.get("text", "") and d.get("code_files") == ["app/real.kt"],
              f"{len(unk)} {len(hunk)} {d.get('code_files')}")
        # ④ 兩種都沒有:不多印
        root = _nh_repo()
        roots.append(root)
        for f in ("app/a.kt", "app/b.kt"):
            _nh_file(root, f)
        plan = _spd_plan(root, "改 `app/a.kt` 與 `app/b.kt`。")
        _nh_commit(root, "init")
        r, d = _lr_lens(root, plan)
        ht = _spd_handoff(root, as_json=False)
        check("S3 都沒有時不多印這兩行,JSON 兩欄是空清單",
              "超過 5 支上限" not in d.get("text", "x超過 5 支上限") and "開頭不在認得" not in d.get("text", "")
              and "開頭不在認得" not in ht.stdout and d.get("over_cap_files") == [] and d.get("unknown_prefix_files") == [],
              d.get("text", "")[:400])
        # ⑤ 提交寫法:5 支會談目錄存在的檔之後才出現只在提交裡的那一支
        root, wt = _lr_repo()
        roots += [root, wt.parent]
        five = [f"src/s{i}.py" for i in range(5)]
        for f in five:
            _nh_file(root, f)
        full = _lr_commit(wt, {"src/only_late.py": "x = 1\n",
                               _LR_PLAN: "# 甲\n會動 " + "、".join(f"`{f}`" for f in five) + "、`src/only_late.py`。\n"})
        r, d = _lr_lens(root, f"{full}:{_LR_PLAN}")
        check("S3 提交寫法:收滿之後才出現的「只在提交裡」的檔照舊不列,也不算超過上限",
              r.returncode == 0 and d.get("code_files") == five and d.get("only_in_commit") == [] and d.get("over_cap_files") == [],
              str(d)[:400])
        # ⑥ 提交寫法配新認的開頭:會談目錄有 core 這個頂層資料夾,計劃提到的一支只在提交裡
        root, wt = _lr_repo()
        roots += [root, wt.parent]
        _nh_file(root, "core/here.kt")
        full = _lr_commit(wt, {"core/only_late.kt": "x = 1\n", _LR_PLAN: "# 甲\n會動 `core/here.kt`、`core/only_late.kt`。\n"})
        r, d = _lr_lens(root, f"{full}:{_LR_PLAN}")
        check("S3 提交寫法:新認的開頭底下只在提交裡的檔照樣列進「只在提交裡」",
              r.returncode == 0 and d.get("code_files") == ["core/here.kt"] and d.get("only_in_commit") == ["core/only_late.kt"],
              str(d)[:400])
        # ⑦ 帶 ./ 的寫法:鏡頭與接手視圖都算到,不列進認不得
        root = _nh_repo()
        roots.append(root)
        for f in ("app/a.kt", "app/b.kt"):
            _nh_file(root, f)
        plan = _spd_plan(root, "改 `./app/a.kt` 與 ./app/b.kt,另見 `./zz/c.kt`。")
        _nh_commit(root, "init")
        r, d = _lr_lens(root, plan)
        hd = _j.loads(_spd_handoff(root).stdout)
        check("S3 帶 ./ 的寫法:鏡頭與接手視圖都算到那兩支;開頭認不得的列成不帶 ./ 的寫法",
              sorted(d.get("code_files") or []) == ["app/a.kt", "app/b.kt"]
              and sorted(f["path"] for f in hd.get("files") or []) == ["app/a.kt", "app/b.kt"]
              and d.get("unknown_prefix_files") == ["zz/c.kt"] == hd.get("unknown_prefix_files"),
              f"{d.get('code_files')} {hd.get('files')} {d.get('unknown_prefix_files')} {hd.get('unknown_prefix_files')}")
        # ⑧ 超過上限的記滿 200 支:從指令入口看那一行寫「至少」、JSON 標沒看完
        root = _nh_repo()
        roots.append(root)
        many = [f"app/h{i:03d}.kt" for i in range(206)]
        for f in many:
            _nh_file(root, f)
        plan = _spd_plan(root, "依序 " + "、".join(many) + "。")
        _nh_commit(root, "init")
        r, d = _lr_lens(root, plan)
        over = line_of(d.get("text", ""), "超過 5 支上限")
        check("S3 鏡頭:超過上限的記滿時那一行寫「至少 200 支」,JSON 的 over_cap_more 是 true、清單 200 項",
              r.returncode == 0 and "另有至少 200 支" in over and d.get("over_cap_more") is True
              and len(d.get("over_cap_files") or []) == 200, (over[:120] or d.get("text", "")[:300]) + f" {d.get('over_cap_more')}")
    finally:
        for r_ in roots:
            shutil.rmtree(r_, ignore_errors=True)
    print("  ✓ t_spec_path_skipped_said")


def t_reread_orphan_srcset():
    """[S4] 回頭重讀補測試檔的第三條路:跟列管而且改到的正式碼同一個模組、不同原始碼集、套件路徑完全相同的測試檔才補。
    判準來源:計劃〈預期值表〉S4 各列。應抓到的錯:模組沒整段比(core 對到 app)、套件用前綴比(子套件也補)、沒要求語言資料夾、
    列管的測試檔也拿來配、同一個原始碼集也補;走 reread-prepare 的那一列抓「函式寫了但沒接進補測試檔」。"""
    import shutil
    print("t_reread_orphan_srcset")
    m = _load_lumos_inproc()

    def pair(mine, cand):
        return m._note_reread_srcset_pair(cand, m._note_reread_srcset_cuts({mine}))
    foo = "app/src/main/java/com/x/Foo.kt"
    rows = [(foo, "app/src/test/java/com/x/FooTest.kt", True, "同模組同套件不同原始碼集"),
            (foo, "app/src/test/kotlin/com/x/FooTest.kt", True, "語言資料夾不同"),
            (foo, "app/src/androidTest/java/com/x/FooTest.kt", True, "裝置測試原始碼集"),
            (foo, "core/src/test/java/com/x/FooTest.kt", False, "模組不同"),
            (foo, "app/src/test/java/com/y/FooTest.kt", False, "套件不同"),
            (foo, "app/src/test/java/com/x/sub/FooTest.kt", False, "子套件"),
            (foo, "app/src/main/java/com/x/FooTest.kt", False, "同一個原始碼集(這條路不補;同資料夾由第一條路管)"),
            ("feature/login/src/main/java/com/x/Foo.kt", "feature/login/src/test/java/com/x/FooTest.kt", True, "巢狀模組"),
            ("feature/login/src/main/java/com/x/Foo.kt", "login/src/test/java/com/x/FooTest.kt", False, "模組只對到後半段"),
            ("a/core/src/main/java/com/x/Foo.kt", "b/core/src/test/java/com/x/FooTest.kt", False, "模組同深度、上層資料夾不同"),
            ("src/main/java/com/x/Foo.kt", "src/test/java/com/x/FooTest.kt", True, "模組就是專案根"),
            ("app/src/main/java/Foo.kt", "app/src/test/java/FooTest.kt", True, "兩邊都直接在語言資料夾底下"),
            ("app/src/main/Foo.kt", "app/src/test/FooTest.kt", False, "兩邊都沒有語言資料夾"),
            ("app/src/main/java/Foo.kt", "app/src/test/FooTest.kt", False, "測試檔那邊沒有語言資料夾"),
            ("app/src/main/Foo.kt", "app/src/test/java/FooTest.kt", False, "列管那邊沒有語言資料夾"),
            ("app/src/test/java/com/x/FooTest.kt", "app/src/androidTest/java/com/x/BarTest.kt", False, "列管的檔自己在測試原始碼集"),
            ("pkg/a.py", "pkg/test_a.py", False, "不是 Gradle 版型(由原本第一條路補,不走這條)")]
    for mine, cand, want, name in rows:
        check(f"S4 {name}:{'補' if want else '不補'}", pair(mine, cand) is want, f"{mine} × {cand} → {pair(mine, cand)}")
    root = _nh_repo()
    try:
        kt = "class X\n"
        for f in ("app/src/main/java/com/x/Foo.kt", "app/src/test/java/com/x/FooTest.kt",
                  "core/src/main/java/com/x/M.kt", "core/src/test/java/com/x/FooTest.kt"):
            _nh_file(root, f, kt)
        _nh_node(root, "A", about=["app/src/main/java/com/x/Foo.kt"], body="A 的第一行")
        _nh_node(root, "B", about=["core/src/main/java/com/x/M.kt"], body="B 的第一行")
        _nh_commit(root, "init")
        base = _na_head(root)
        for f in ("app/src/main/java/com/x/Foo.kt", "app/src/test/java/com/x/FooTest.kt", "core/src/test/java/com/x/FooTest.kt"):
            _rr_touch(root, f, "// 改")
        _rr_touch(root, _rr_note("A"), "追加")
        _nh_commit(root, "r")
        rc, out, files = _rr_prepare(root, f"{base}..HEAD")
        body = _rr_body(files[0]) if files else ""
        diff = body.split("===== (一) 程式 diff =====\n", 1)[-1].split("\n===== (二)", 1)[0]
        check("S4 走 reread-prepare:同模組同套件的測試檔的改動補進材料、開頭那句有它",
              "b/app/src/test/java/com/x/FooTest.kt" in diff
              and "另加同套件目錄裡沒有家的測試檔(app/src/test/java/com/x/FooTest.kt)" in body, (out + body)[:900])
        check("S4 走 reread-prepare:別的模組的同名測試檔不進材料、只列檔名",
              "core/src/test/java/com/x/FooTest.kt" not in diff and "core/src/test/java/com/x/FooTest.kt" in body, body[:900])
    finally:
        shutil.rmtree(root, ignore_errors=True)
    print("  ✓ t_reread_orphan_srcset")


def _gsm_pick(m, root, near=(), gtype="pure", profile="kotlin-junit", near_why=None, prof=None):
    """在程序裡叫 _detect_test_dir → (相對 root 的結果或 None, 標準錯誤)。near 給相對 root 的字串。"""
    import contextlib
    import io
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        got = m._detect_test_dir(root, gtype, prof or m.TEST_PROFILES[profile], near=[root / n for n in near] if near is not None else None,
                                 near_why=near_why)
    return (got.relative_to(root).as_posix() if got is not None else None), err.getvalue()


def _gsm_repo(dirs, about, git=True, platform_root=None, gtype="pure"):
    """guard scaffold 用的假專案:圖譜一篇帶合約的筆記(about_code 照給)、Kotlin 測試平台設定、範本、指定的資料夾。"""
    import json as _j
    import subprocess as sp
    root = Path(tempfile.mkdtemp(prefix="gctl-gsm-"))
    if git:
        sp.run(["git", "init", "-q", str(root)], capture_output=True)
    vault = root / "docs" / "kg-knowledge"
    for sub in ("Systems", "MOC"):
        (vault / sub).mkdir(parents=True)
    (vault / "MOC" / "idx.md").write_text("---\ntype: moc\n---\n# idx\n", encoding="utf-8")
    ab = "about_code: []" if not about else "about_code:\n" + "\n".join(f"  - {a}" for a in about)
    (vault / "Systems" / "Pay.md").write_text(
        f"---\ntype: system\nstatus: done\n{ab}\nsummary: |-\n  KEY:★INVARIANT★ 金額不得為負\n---\n# Pay\n", encoding="utf-8")
    cfg = ({"platforms": {"kt": {"profile": "kotlin-junit", "root": platform_root}}, "default_platform": "kt"}
           if platform_root else {"test_profile": "kotlin-junit"})
    (root / ".lumos" / "guard-templates").mkdir(parents=True)
    (root / ".lumos" / "config.json").write_text(_j.dumps(cfg), encoding="utf-8")
    proot = root / platform_root if platform_root else root
    (proot / ".lumos" / "guard-templates").mkdir(parents=True, exist_ok=True)
    (proot / ".lumos" / "guard-templates" / f"{gtype}.tmpl").write_text("// {{NODE}}\nclass {{CLASS}} { @Test fun {{METHOD}}() {} }\n",
                                                                        encoding="utf-8")
    for d in dirs:
        (root / d).mkdir(parents=True, exist_ok=True)
    return root, vault


def _gsm_scaffold(vault, *extra, gtype="pure"):
    return run(vault, "guard", "scaffold", "--node", "Systems/Pay", "--invariant", "金額不得為負", "--method", "GsmGuard",
               "--type", gtype, "--claim", "負數金額會被擋", *extra)


def _gsm_new(root):
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("GsmGuardTests.kt"))


def t_guard_scaffold_module_dir():
    """[S5] Kotlin、Java 的測試骨架放哪個資料夾:候選只有一個或全在同一個模組時照舊;分散在好幾個模組時照合約筆記列管的檔所在的模組挑,
    挑不出(切不出模組、分散、那個模組沒有測試資料夾、找不到 git 目錄、都不在平台根底下)就擋下、不寫檔、列出全部候選。
    判準來源:計劃〈預期值表〉S5 各列。應抓到的錯:第一個找得到的名字就停、套件資料夾叫 test 或 src 的被當候選、模組用前綴比、
    空路徑(根模組)被當成切不出、候選同模組還去看列管的檔、指到根外的候選讓它丟例外、Python 那種找法被改到。"""
    import os as _os
    import shutil
    import unicodedata as _ud
    print("t_guard_scaffold_module_dir")
    m = _load_lumos_inproc()
    roots = []

    def tree(*dirs):
        r = _spd_root(dirs)
        roots.append(r)
        return r
    try:
        two = ("app/src/test", "core/src/test")
        r = tree(*two)
        got, err = _gsm_pick(m, r, ["core/src/main/java/M.kt"])
        check("S5 列管的檔在 core:回 core/src/test、標準錯誤講放在哪個模組", got == "core/src/test" and "模組 core" in err, f"{got} {err}")
        link = r.parent / (r.name + "-ln")   # 專案根本身是符號連結:候選照樣找得到(比對前兩邊都解成實體路徑)
        link.symlink_to(r, target_is_directory=True)
        try:
            got, err = _gsm_pick(m, link, ["core/src/main/java/M.kt"])
        finally:
            link.unlink()
        check("S5 專案根是符號連結:照樣回 core/src/test", got == "core/src/test", f"{got} {err}")
        got, err = _gsm_pick(m, r, ["app/src/main/java/A.kt", "core/src/main/java/M.kt"])
        check("S5 列管的檔在兩個模組:擋、列出兩個候選、講分散",
              got is None and all(c in err for c in two) and "分散在好幾個模組" in err, f"{got} {err}")
        for near, name in ((["lib/tool.py"], "不在原始碼集裡的檔"), ([], "筆記沒有 about_code"), (["core"], "只寫到模組資料夾"),
                           (["core/**"], "萬用樣式停在 src 之前"), (["app/src/debug/java/A.kt"], "只有建置變體資料夾裡的檔")):
            got, err = _gsm_pick(m, r, near)
            check(f"S5 {name}:擋、講切不出模組、列出兩個候選", got is None and "切不出模組" in err and all(c in err for c in two),
                  f"{got} {err}")
        got, err = _gsm_pick(m, r, ["core/src/main/**"])
        check("S5 萬用樣式寫到原始碼集:切得出模組", got == "core/src/test", f"{got} {err}")
        got, err = _gsm_pick(m, r, ["feature/src/main/java/F.kt"])
        check("S5 那個模組沒有測試資料夾:擋", got is None and "沒有測試資料夾" in err, f"{got} {err}")
        got, err = _gsm_pick(m, r, ["core/src/main/java/M.kt", "core2/src/main/java/N.kt"])
        check("S5 core 與 core2 是兩個模組(整段比):擋", got is None and "分散在好幾個模組" in err, f"{got} {err}")
        got, err = _gsm_pick(m, r, None, near_why="找不到 git 目錄的說明句")
        check("S5 算不出列管的檔在哪:擋、照印呼叫端給的原因", got is None and "找不到 git 目錄的說明句" in err, f"{got} {err}")
        outside = tree()
        got, err = _gsm_pick(m, r, [str(outside / "core/src/main/java/M.kt")])
        check("S5 列管的檔都不在平台根底下:擋、講不在平台根底下", got is None and "不在平台根底下" in err, f"{got} {err}")
        r = tree("app/src/androidTest", "core/src/test")
        for g in ("behavioral", "state"):
            got, err = _gsm_pick(m, r, ["core/src/main/java/M.kt"], gtype=g)
            check(f"S5 {g}:每個名字都找,被測檔在 core 就寫 core/src/test(不是別的模組的 androidTest)", got == "core/src/test",
                  f"{got} {err}")
        r = tree("app/src/androidTest", "app/src/test", "core/src/test")
        got, err = _gsm_pick(m, r, ["app/src/main/java/A.kt"], gtype="behavioral")
        check("S5 同一個模組有兩個名字:照設定裡名字的順序", got == "app/src/androidTest", f"{got} {err}")
        r = tree("app/src/test")
        got, err = _gsm_pick(m, r, ["core/src/main/java/M.kt"])
        check("S5 只有一個候選:不檢查模組、不印訊息", got == "app/src/test" and err == "", f"{got} {err}")
        r = tree("src/test", "src/main/java/org/acme/test")
        got, err = _gsm_pick(m, r, [])
        check("S5 套件資料夾叫 test 的不算候選", got == "src/test" and err == "", f"{got} {err}")
        r = tree("core/src/test", "app/src/main/java/com/test")
        got, err = _gsm_pick(m, r, ["core/src/main/java/M.kt"])
        check("S5 別的模組裡套件叫 test 的不算候選", got == "core/src/test" and err == "", f"{got} {err}")
        r = tree("a/src/test", "a/src/main/java/src/test")
        got, err = _gsm_pick(m, r, [])
        check("S5 套件資料夾叫 src 的不算候選", got == "a/src/test" and err == "", f"{got} {err}")
        r = tree("src/test", "src/androidTest")
        got_b, err_b = _gsm_pick(m, r, [], gtype="behavioral")
        got_p, err_p = _gsm_pick(m, r, [])
        check("S5 單模組兩個測試資料夾、筆記沒有 about_code:行為類照舊回 src/androidTest、純邏輯類回 src/test,都不擋",
              got_b == "src/androidTest" and got_p == "src/test" and err_b == "" and err_p == "", f"{got_b} {got_p} {err_b}{err_p}")
        r = tree("app/src/test", "app/src/androidTest", "core/src/main")
        got, err = _gsm_pick(m, r, ["core"], gtype="behavioral")
        check("S5 候選全在同一個模組:不看列管的檔", got == "app/src/androidTest" and err == "", f"{got} {err}")
        r = tree("src/test", "core/src/test")
        got, err = _gsm_pick(m, r, ["src/main/java/A.kt"])
        check("S5 根模組(空路徑)是有效的模組", got == "src/test" and "(專案根)" in err, f"{got} {err}")
        r = tree("app/src/test", "core/src")
        _os.symlink(str(tree("x")), str(r / "core/src/test"))
        got, err = _gsm_pick(m, r, ["core/src/main/java/M.kt"])
        check("S5 指到平台根外的候選丟掉、不丟例外:只剩 app/src/test", got == "app/src/test", f"{got} {err}")
        nfd, nfc_ = _ud.normalize("NFD", "café"), _ud.normalize("NFC", "café")
        r = tree(f"{nfd}/src/test", "core/src/test")
        got, err = _gsm_pick(m, r, [f"{nfc_}/src/main/java/A.kt"])
        check("S5 模組名磁碟上是 NFD、筆記寫 NFC:對得上", got is not None and _ud.normalize("NFC", got) == f"{nfc_}/src/test",
              f"{got!r} {err}")
        r = tree("app/src/test", "build/gen/src/test")
        got, err = _gsm_pick(m, r, [])
        check("S5 略過名單裡的資料夾底下的不算候選", got == "app/src/test" and err == "", f"{got} {err}")
        r = tree("build/gen/src/test", "m1/src/test", "m2/src/test")   # 不合格的排在合格的前面:跳過之後還要繼續找
        (r / "aa").mkdir()
        (r / "aa" / "test").write_text("", encoding="utf-8")
        got, err = _gsm_pick(m, r, ["m2/src/main/java/M.kt"])
        check("S5 叫 test 的檔案與略過名單底下的排在前面:跳過、後面的候選照樣找到", got == "m2/src/test" and "模組 m2" in err, f"{got} {err}")
        r = tree(*two)
        got, err = _gsm_pick(m, r, [str(outside / "x/src/main/java/N.kt"), "core/src/main/java/M.kt"])
        check("S5 列管的檔第一支在平台根外、第二支在 core:跳過第一支、照 core 挑", got == "core/src/test" and "模組 core" in err,
              f"{got} {err}")
        for alias, want in (("app-x", "app-x/src/test"), ("appz", "app/src/test")):
            r = tree("app/src/test", "core/src/test", f"{alias}/src")   # 別名(符號連結)指到同一個測試資料夾:同模組同名字有兩個候選
            _os.symlink(str(r / "app/src/test"), str(r / alias / "src/test"))
            got, err = _gsm_pick(m, r, ["app/src/main/java/A.kt"])
            check(f"S5 同模組同名字有兩個候選(別名 {alias}):照路徑字串排序取第一個,不看磁碟列出的順序", got == want, f"{got} {err}")
        r = tree("app/src/test", "app/src/androidTest")
        swapped = {**m.TEST_PROFILES["kotlin-junit"], "dirs": {"pure": (["test", "androidTest"], [])}}
        got, err = _gsm_pick(m, r, [], prof=swapped)
        check("S5 同模組多個名字:照設定裡名字的順序,不是照字母", got == "app/src/test", f"{got} {err}")
        r = tree("src/tests", "pkg/src/tests")
        got, err = _gsm_pick(m, r, [], profile="python")
        check("S5 沒有 src 要求的測試平台設定:就算資料夾在 src 底下也照舊(警告、取排序第一個)",
              got == "pkg/src/tests" and "偵測到多個測試目錄" in err and "取 " in err, f"{got} {err}")
        r = tree("a/src/test", "b/src/test")
        got, err = _gsm_pick(m, r, [], profile="dart")
        check("S5 沒有 src 要求的設定找的名字剛好叫 test、分散在兩個模組:照舊警告取第一個、不擋",
              got == "a/src/test" and "偵測到多個測試目錄" in err and "取 " in err, f"{got} {err}")
        r = tree("tests", "pkg/tests")
        got, err = _gsm_pick(m, r, ["pkg/a.py"], profile="python")
        check("S5 Python 的找法不變:多候選印警告取排序第一個", got == "pkg/tests" and "偵測到多個測試目錄" in err, f"{got} {err}")
        build_dirs = {"app", "core", "feature/login"}
        for rel, want in (("app/src/main/java/A.kt", "app"), ("core/src/main/java/M.kt", "core"),
                          ("feature/login/src/main/java/L.kt", "feature/login")):
            _k, parts, i = m._srcset_hit(rel)
            cut = "/".join(parts[:i - 1])
            check(f"S5 標準版型上兩種認模組的方式答案相同:{rel}", cut == want == m._gradle_module_of(build_dirs, rel),
                  f"{cut} {m._gradle_module_of(build_dirs, rel)}")
        # 走指令:寫進對的模組、擋下時回 2 不寫檔、--out 照舊、平台根在子資料夾、找不到 git 目錄
        root, vault = _gsm_repo(two, ["core/src/main/java/M.kt"])
        roots.append(root)
        rr = _gsm_scaffold(vault)
        check("S5 指令:回 0、骨架寫在 core/src/test、app 底下沒有新檔",
              rr.returncode == 0 and _gsm_new(root) == ["core/src/test/GsmGuardTests.kt"], f"{rr.returncode} {_gsm_new(root)} {rr.stderr}")
        root, vault = _gsm_repo(two, ["app/src/main/java/A.kt", "core/src/main/java/M.kt"])
        roots.append(root)
        rr = _gsm_scaffold(vault)
        check("S5 指令:列管的檔在兩個模組 → 回 2、沒有新檔、標準錯誤列出兩個候選",
              rr.returncode == 2 and _gsm_new(root) == [] and all(c in rr.stderr for c in two), f"{rr.returncode} {rr.stderr}")
        rr = _gsm_scaffold(vault, "--out", str(root / "core/src/test"))
        check("S5 指令:帶 --out 照舊寫進指定的資料夾",
              rr.returncode == 0 and _gsm_new(root) == ["core/src/test/GsmGuardTests.kt"], f"{rr.returncode} {rr.stderr}")
        root, vault = _gsm_repo(("android/app/src/test", "android/core/src/test"), ["android/core/src/main/java/M.kt"],
                                platform_root="android")
        roots.append(root)
        rr = _gsm_scaffold(vault)
        check("S5 指令:平台根在子資料夾、about_code 相對 repo 根 → 寫在 android/core/src/test",
              rr.returncode == 0 and _gsm_new(root) == ["android/core/src/test/GsmGuardTests.kt"],
              f"{rr.returncode} {_gsm_new(root)} {rr.stderr}")
        root, vault = _gsm_repo(two, ["core/src/main/java/M.kt"], git=False)
        roots.append(root)
        rr = _gsm_scaffold(vault)
        check("S5 指令:找不到 git 目錄 → 回 2、沒有新檔、講找不到 git 目錄",
              rr.returncode == 2 and _gsm_new(root) == [] and "找不到 git 目錄" in rr.stderr, f"{rr.returncode} {rr.stderr}")
        root, vault = _gsm_repo(("src/test", "src/androidTest"), [], git=False, gtype="behavioral")
        roots.append(root)
        rr = _gsm_scaffold(vault, gtype="behavioral")
        check("S5 指令:單模組、沒有 git 目錄、筆記沒有 about_code → 行為類照舊寫進 src/androidTest",
              rr.returncode == 0 and _gsm_new(root) == ["src/androidTest/GsmGuardTests.kt"], f"{rr.returncode} {rr.stderr}")
    finally:
        for r_ in roots:
            shutil.rmtree(r_, ignore_errors=True)
    print("  ✓ t_guard_scaffold_module_dir")


_SRCSET_S5_PATHS = ["app/src/main/java/a/testing/TestHelper.kt", "app/src/main/java/a/Contest.kt", "app/src/latest/kotlin/a/L.kt",
                    "app/src/androidTest/kotlin/a/helper.py", "src/loadTest/Runner.java", "app/src/main/java/a/src/test/java/X.kt",
                    "benchmark/src/main/java/a/StartupBenchmark.kt"]
_SRCSET_NAME_RE_PATTERN = r"(?:test|androidTest)(?:[A-Z]\w*)?|[a-z][A-Za-z0-9]*Test"


def _srcset_judges(m, lay):
    """四支改過的判斷(風險掃描那一家、每支檔有家、實機驗收預設排除、選擇點),順序固定。"""
    return [("風險掃描", lambda r: bool(m._scan_test_path(r))), ("每支檔有家", lambda r: bool(m._nodehome_is_test(r, lay))),
            ("實機驗收預設排除", lambda r: bool(m._e2e_default_excluded(r))), ("選擇點", lambda r: bool(m._choice_is_test(r, lay)))]


def t_srcset_kind():
    """[原始碼集分類統一判測試 S1] 名字規則三支函式。判準:計劃預期值表 S1 各列(照官方命名規則寫,不是照實作抄)。"""
    m = _load_lumos_inproc()
    nk, kd, tc = m._srcset_name_kind, m._srcset_kind, m._srcset_is_test_code
    main, unit, device = "正式碼", "本機測試", "裝置測試"
    for want, names in ((main, ["main", "commonMain", "androidMain"]),
                        (device, ["androidTest", "androidTestDemo", "androidTestDemoDebug", "androidInstrumentedTest",
                                  "androidDeviceTest", "androidAndroidTest", "androidTestDebugMain"]),
                        (unit, ["test", "testDebug", "testDemoDebug", "testFixtures", "testFixturesDebug", "commonTest", "jvmTest",
                                "iosSimulatorArm64Test", "androidUnitTest", "androidHostTest", "screenshotTest", "sharedTest",
                                "integrationTest", "testMain", "androidDeviceTestHelperTest", "androidTestsTest"]),
                        (None, ["debug", "demo", "demoDebug", "release", "latest", "contest", "Test", "tests", "testing", "testutil",
                                "androidtest", "androidTestdemo", "screenshotTestDebug", "androidUnitTestDebug", "integration-test", "",
                                "mains", "mainDebug", "commonMainExtra"])):
        got = {n: nk(n) for n in names}
        check(f"S1 名字 → {want}", all(v == want for v in got.values()), str({k: v for k, v in got.items() if v != want}))
    for rel, want in (("app/src/testDemo/kotlin/a/T.kt", unit), ("app/src/androidTestDemo/res/raw/x.json", device),
                      ("shared/src/commonMain/kotlin/a/C.kt", main), ("src/commonTest/kotlin/a/T.kt", unit), ("app/src/test/X.kt", unit),
                      ("app/src/main/java/a/src/test/X.kt", main), ("src/app/src/test/kotlin/X.kt", unit),
                      ("app/src/demo/kotlin/a/D.kt", None), ("app/src/test", None), ("notes/readme.md", None),
                      ("app/androidTest/kotlin/a/T.kt", None), ("app/commonMain/kotlin/a/C.kt", None)):
        check(f"S1 路徑種類 {rel}", kd(rel) == want, str(kd(rel)))
    for rel in ("app/src/testDemo/kotlin/a/T.kt", "shared/src/commonTest/kotlin/a/T.kt", "app/src/androidTestDemo/java/a/T.java",
                "core/money/src/testFixtures/kotlin/a/Fx.kt"):
        check(f"S1 是測試碼 {rel}", tc(rel) is True, str(tc(rel)))
    for rel in ("app/src/test/X.kt", "app/src/test/kotlin", "app/src/androidTest/kotlin/a/helper.py",
                "app/src/androidTestDemo/res/raw/x.json", "app/src/main/kotlin/a/ATest.kt", "app/src/main/java/a/src/test/java/X.kt",
                "src/loadTest/Runner.java", "app/src/test/resources/a/T.kt", "app/src/test/java/a/T.KT",
                "app/src/screenshotTestDebug/kotlin/a/T.kt", "src/integrationTest/groovy/a/T.java"):
        check(f"S1 不算測試碼 {rel}", tc(rel) is False, str(tc(rel)))
    print("  ✓ t_srcset_kind")


_SRCSET_REPO_CACHE = {}


def _srcset_scan_results(m):
    """暫存 git 專案:四個提交各新增一支同內容的 Kotlin 檔(一行 GlobalScope.launch、一行 execSQL),各跑一次風險掃描(不跑檢查工具)。
    回 {資料夾名: (檔, 掃描結果的 JSON)}。兩支測試共用,同一個程序只建一次。"""
    if _SRCSET_REPO_CACHE:
        return _SRCSET_REPO_CACHE
    body = 'package a\nfun f(db: Db) {\n    GlobalScope.launch { }\n    db.execSQL("INSERT INTO t VALUES (1)")\n}\n'
    # 測試執行器把情境題型錄換成一份永遠不會中的小表,而且型錄在 lumos 載入時就讀定了;這裡要看「正式碼出情境段、
    # 測試資料夾不出」,得開子程序明指真型錄,不然三個測試資料夾「不出情境段」的斷言是空過的(對照組 commonMain 負責抓這件事)。
    env = dict(_os_mod.environ, LUMOS_KT_CATALOG=str(Path(GRAPHCTL).resolve().parents[1] / _KTCAT_REL))
    out = {}
    with tempfile.TemporaryDirectory(prefix="gctl-srcset-") as td:
        root = Path(td)
        _e2e_tgit(root, "init", "-q")
        (root / "app/src/main/kotlin/a").mkdir(parents=True)
        (root / "app/src/main/kotlin/a/A.kt").write_text("package a\nclass A\n", encoding="utf-8")
        _e2e_tgit(root, "add", "-A"); _e2e_tgit(root, "commit", "-q", "-m", "base")
        for name, d in (("commonTest", "shared/src/commonTest"), ("testDebug", "app/src/testDebug"), ("abTest", "app/src/abTest"),
                        ("commonMain", "shared/src/commonMain")):
            rel = f"{d}/kotlin/a/X.kt"
            (root / rel).parent.mkdir(parents=True)
            (root / rel).write_text(body, encoding="utf-8")
            _e2e_tgit(root, "add", "-A"); _e2e_tgit(root, "commit", "-q", "-m", name)
            r = subprocess.run([sys.executable, GRAPHCTL, "pitfalls", "--diff", "HEAD~1..HEAD", "--json", "--no-lint", "--repo", str(root)],
                               capture_output=True, text=True, env=env)
            lines = [ln for ln in r.stdout.splitlines() if ln.startswith("{")]
            out[name] = (rel, json.loads(lines[0]) if lines else {"tier": r.stderr[-300:], "claims": []})
        out["兩支檔"] = ("", _srcset_pair_results(m, root))
    _SRCSET_REPO_CACHE.update(out)   # 全部建完才放進快取:建到一半失敗時不留半份給下一支測試當成完整結果
    return _SRCSET_REPO_CACHE


_SRCSET_PAIR_BODY = 'package a\nfun g(db: Db) {\n    GlobalScope.launch { }\n    db.execSQL("DELETE FROM t")\n}\n'
_SRCSET_PAIR_DIRS = (("test", "app/src/test"), ("testDebug", "app/src/testDebug"), ("commonTest", "shared/src/commonTest"),
                     ("abTest", "app/src/abTest"), ("commonMain", "shared/src/commonMain"))
# abTest 是「產品風味的正式碼被名字規則認成測試」的已知代價:提問類把它當測試(少提問),風險型樣與分級照掃(前面 S3 abTest 那幾列)


def _srcset_impact_json(m, root, rel):
    """在程序內跑一次改檔前的影響查詢(--json、完整排序那條路)→ 印出來的那個 JSON 物件;沒印回空字典。"""
    import contextlib
    import io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
        m.cmd_impact(str(root / rel), repo=str(root), as_json=True, ranked=True)
    lines = [ln for ln in buf.getvalue().splitlines() if ln.startswith("{")]
    return json.loads(lines[-1]) if lines else {}


def _srcset_pair_results(m, root):
    """接在 _srcset_scan_results 的暫存專案後面:五個提交各新增兩支同內容的 Kotlin 檔(一行 GlobalScope.launch、一行 DELETE FROM)——
    一支固定放正式碼 app/src/main(每個提交自帶的對照:提示與題目真的會出),另一支放 _SRCSET_PAIR_DIRS 的五個資料夾之一。
    每個提交在程序內各問一次原本只有寫法守衛的幾支函式,回 {資料夾名: {欄位: 值}}。src/test 那一筆是判準(舊字面樣式本來就認)。"""
    out = {}
    # 「只數增行」的行數門檻目前只有 React 那一題在用,Kotlin 題表沒有;這裡暫時替協程題加上兩行的門檻,
    # 才看得出測試檔的增行有沒有被算進去(正式碼那支只有一行命中,加上另一支才滿兩行)。
    spec = next(sp for sp in m._STACK_QUESTION_SPECS["kt"] if sp["id"] == "kt-coroutines")
    old_rows, old_err = m._KT_DT_ROWS, m._KT_DT_ERR
    no_min = object()
    old_min = spec.get("min_lines", no_min)
    fake = [{"id": "D-1", "situation": "s1", "standard": "std1", "alt": "alt1", "triggers": ["alphaWord"], "retired": False}]
    try:
        spec["min_lines"] = 2
        for name, d in _SRCSET_PAIR_DIRS:
            rel, main = f"{d}/kotlin/a/Y.kt", f"app/src/main/kotlin/a/M{name}.kt"
            for f in (rel, main):
                (root / f).parent.mkdir(parents=True, exist_ok=True)
                (root / f).write_text(_SRCSET_PAIR_BODY, encoding="utf-8")
            _e2e_tgit(root, "add", "-A"); _e2e_tgit(root, "commit", "-q", "-m", f"pair-{name}")
            scan = m._pitfall_diff_collect("HEAD~1..HEAD", str(root), no_lint=True) or {}
            kt_meta = {r["id"]: r["applicable"] for r in (scan.get("stack_questions_meta") or {}).get("kt", [])}
            roles = m._review_role_changed_files(root, "HEAD~1", "HEAD")
            out[name] = {"file": rel, "main": main, "不可逆提示": m._scan_diff_for_irreversible_hints(str(root)),
                         "角色檔": None if roles is None else sorted(p for p, _ref in roles), "協程題適用": kt_meta.get("kt-coroutines")}
        # 下面三樣不看提交,看工作樹:伺服端模組(Spring Boot 建置檔)與知識圖譜放到最後才寫,不進前面任何一個提交的差異
        (root / "srv/src/main/kotlin/s").mkdir(parents=True)
        (root / "srv/build.gradle.kts").write_text('plugins { id("org.springframework.boot") }\n', encoding="utf-8")
        (root / "srv/src/main/kotlin/s/S.kt").write_text("package s\nclass S\n", encoding="utf-8")
        (root / "docs/x-knowledge/MOC").mkdir(parents=True)
        (root / "docs/x-knowledge/MOC/index.md").write_text("---\ntype: moc\n---\n# i\n", encoding="utf-8")
        m._WORKTREE_TEXT_CACHE.clear()
        m._KT_BUILD_VERDICT_CACHE.clear()
        m._KT_DT_ROWS, m._KT_DT_ERR = fake, None   # 測試執行器的型錄是一份不會中的小表,決策列要自己給一列會中的
        for name, o in out.items():
            o["平台排除"] = sorted(m._stack_platform_excluded(["srv/src/main/kotlin/s/S.kt", o["file"]], str(root)))
            rows = m._impact_decision_rows(o["file"], str(root), {"delta_new": "val x = alphaWord()\n"})
            o["決策列"] = None if rows is None else [r["id"] for r in rows]
            o["影響的鍵"] = sorted(_srcset_impact_json(m, root, o["file"]))
    finally:
        if old_min is no_min:
            spec.pop("min_lines", None)
        else:
            spec["min_lines"] = old_min
        m._KT_DT_ROWS, m._KT_DT_ERR = old_rows, old_err
    return out


def t_srcset_callers():
    """[原始碼集分類統一判測試 S3] 各道閘改問共用分類後的效果。判準:計劃預期值表 S3 各列。"""
    m = _load_lumos_inproc()
    sp_ = m._scan_test_path
    for rel, want in (("shared/src/commonTest/kotlin/a/CTest.kt", True), ("app/src/testDebug/kotlin/a/T.kt", True),
                      ("app/src/androidTest/kotlin/a/T.kt", True), ("app/src/test/kotlin/a/T.kt", True),
                      ("shared/src/commonMain/kotlin/a/C.kt", False), ("app/src/androidTest/X.kt", False)):
        check(f"S3 風險掃描那一家 {rel}", sp_(rel) is want, str(sp_(rel)))
    for rel, want in (("app/src/testDebug/kotlin/a/T.kt", False), ("app/src/androidTest/kotlin/a/T.kt", False),
                      ("app/src/main/kotlin/a/A.kt", True)):
        check(f"S3 能不能出情境段 {rel}", m._kt_sit_path_ok(rel) is want, str(m._kt_sit_path_ok(rel)))
    res = _srcset_scan_results(m)
    for name in ("commonTest", "testDebug", "abTest"):
        rel, d = res[name]
        seg_files = {s.get("file") for s in d.get("situation_segments") or []}
        check(f"S3 {name}:不出情境段", rel not in seg_files, str(seg_files))
        check(f"S3 {name}:不出棧別題", not d.get("stack_questions"), str(list(d.get("stack_questions") or [])))
        check(f"S3 {name}:棧別題的適用清單與全表也不出(改動行不算進任何一棧)",
              not d.get("stack_questions_applicable") and not d.get("stack_questions_meta"),
              f"適用 {list(d.get('stack_questions_applicable') or [])} 全表 {list(d.get('stack_questions_meta') or [])}")
        check(f"S3 {name}:風險型樣照掃、分級照舊", rel in {c["file"] for c in d["claims"]} and d["tier"] == "high",
              str(d["tier"]) + str(d["claims"])[:200])
    rel, d = res["commonMain"]
    check("S3 對照組 commonMain:情境段、棧別題、命中都在",
          rel in {s.get("file") for s in d.get("situation_segments") or []} and bool(d.get("stack_questions"))
          and rel in {c["file"] for c in d["claims"]},
          f"情境段 {[s.get('file') for s in d.get('situation_segments') or []]} 棧別題 {list(d.get('stack_questions') or [])} "
          f"命中 {sorted({c['file'] for c in d['claims']})}")
    check("S3 對照組 commonMain:棧別題的適用清單與全表都有 kt",
          "kt" in (d.get("stack_questions_applicable") or {}) and "kt" in (d.get("stack_questions_meta") or {}),
          f"適用 {list(d.get('stack_questions_applicable') or [])} 全表 {list(d.get('stack_questions_meta') or [])}")
    # 其餘幾處提問類(原本只有寫法守衛):每筆提交兩支同內容的檔,一支在正式碼 app/src/main、一支在待測資料夾。
    # 判準是「跟放在 src/test 底下一樣」(那一筆舊字面樣式本來就認);對照組 commonMain 每一格都要相反,不然「不出」是空過的
    pair = res["兩支檔"][1]
    for name, _d in _SRCSET_PAIR_DIRS:
        o, prod = pair[name], name == "commonMain"
        known = "(已知代價:正式碼被認成測試)" if name == "abTest" else ""
        tag, no = (f"S3 對照組 {name}", "照") if prod else (f"S3 {name}{known}", "不")
        hint_files = {h.split(":")[0] for h in o["不可逆提示"]}
        check(f"{tag}:這支檔的 DELETE FROM {no}出不可逆提示(同一筆提交的正式碼照出)",
              ("Y.kt" in hint_files) is prod and f"M{name}.kt" in hint_files, str(o["不可逆提示"]))
        check(f"{tag}:這支檔{no}進角色鏡頭的改動檔清單(同一筆提交的正式碼照進)",
              ((o["file"] in (o["角色檔"] or [])) is prod) and o["main"] in (o["角色檔"] or []), str(o["角色檔"]))
        check(f"{tag}:這支檔的增行{no}算進題目的行數門檻(正式碼只有一行命中,門檻兩行)", o["協程題適用"] is prod, str(o["協程題適用"]))
        check(f"{tag}:判 Kotlin 平台時{no}看這支檔(另一支是伺服端 → {'不排除' if prod else '排除 Android 題'})",
              o["平台排除"] == [] if prod else "kt-compose" in o["平台排除"], str(o["平台排除"]))
        check(f"{tag}:改檔前{no}推決策列", o["決策列"] == ["D-1"] if prod else o["決策列"] is None, str(o["決策列"]))
        check(f"{tag}:改檔前的影響查詢{no}帶棧別題", ("stack_questions" in o["影響的鍵"]) is prod and "results" in o["影響的鍵"],
              str(o["影響的鍵"]))
    # 每支檔有家:旁證照留
    ct, cm = "shared/src/commonTest/kotlin/a/CTest.kt", "shared/src/commonMain/kotlin/a/C.kt"
    nh, lay = m._nodehome_is_test, m._nodehome_layout
    check("S3 每支檔有家:同模組有 commonMain 的 .kt → 測試", nh(ct, lay([ct, cm])) is True)
    check("S3 每支檔有家:同模組沒有正式碼 → 照舊要家", nh(ct, lay([ct])) is False)
    check("S3 每支檔有家:沒給版面資訊 → 照舊要家", nh(ct, ({}, {})) is False and nh(ct) is False)
    check("S3 每支檔有家:正式碼只有 .java → 照舊要家", nh(ct, lay([ct, "shared/src/commonMain/kotlin/a/C.java"])) is False)
    nl = "app/src/androidTestDemo/X.kt"
    check("S3 每支檔有家:不要求語言資料夾(用旁證)", nh(nl, lay([nl, "app/src/main/kotlin/a/A.kt"])) is True)
    py = "app/src/androidTest/kotlin/a/helper.py"
    check("S3 每支檔有家:別種副檔名照舊要家", nh(py, lay([py, "app/src/main/b.py", "app/src/main/kotlin/a/A.kt"])) is False)
    td_ = "app/src/testDebug/kotlin/a/T.kt"
    check("S3 每支檔有家:同模組只有裝置測試與風味資料夾的 .kt(沒有正式碼原始碼集)→ 照舊要家",
          nh(td_, lay([td_, "app/src/androidTest/kotlin/a/I.kt", "app/src/demo/kotlin/a/D.kt"])) is False)
    ns = "lib/testDebug/kotlin/a/T.kt"
    check("S3 每支檔有家:不在 src 底下的同名資料夾不算(正式碼那邊也不在 src 底下)→ 照舊要家",
          nh(ns, lay([ns, "lib/main/kotlin/a/A.kt"])) is False)
    # 以 Test 結尾那一半沒有官方保證:每支檔有家是會擋人的判定,這一半另要「同模組有跨平台形狀的正式碼原始碼集」當旁證
    ab, am = "app/src/abTest/kotlin/a/Pay.kt", "app/src/main/kotlin/a/A.kt"
    check("S3 每支檔有家:產品風味 abTest 的正式碼(同模組只有 src/main)→ 照舊要家", nh(ab, lay([ab, am])) is False)
    it_ = "svc/src/integrationTest/java/a/IT.java"
    check("S3 每支檔有家:以 Test 結尾、同模組只有 src/main → 照舊要家(跟改之前一樣)",
          nh(it_, lay([it_, "svc/src/main/java/a/S.java"])) is False)
    au = "shared/src/androidUnitTest/kotlin/a/T.kt"
    check("S3 每支檔有家:跨平台模組(有 commonMain)的 androidUnitTest → 測試", nh(au, lay([au, cm])) is True)
    check("S3 每支檔有家:跨平台旁證也要同副檔名", nh(au, lay([au, "shared/src/commonMain/kotlin/a/C.java", am])) is False)
    check("S3 每支檔有家:同模組 src/main 有同副檔名、跨平台正式碼只有別種副檔名 → 以 Test 結尾的照舊要家",
          nh(au, lay([au, "shared/src/main/kotlin/a/M.kt", "shared/src/commonMain/kotlin/a/C.java"])) is False)
    tdm = "app/src/testDebug/kotlin/a/T.kt"
    check("S3 每支檔有家:test 開頭的變體名只要 src/main 旁證(有官方保證的那一半照舊)", nh(tdm, lay([tdm, am])) is True)
    check("S3 每支檔有家:舊形狀的兩格版面資訊照樣吃(以 Test 結尾那一半沒有旁證 → 要家)",
          nh(ct, lay([ct, cm])[:2]) is False and nh(tdm, lay([tdm, am])[:2]) is True)
    cov = m._choice_cov_test_srcset
    check("S6 選擇點算覆蓋的測試資料夾:上一層要是 src", cov("/r/app/other", "testDebug", "/r") is False)
    got = {n: cov("/r/app/src", n, "/r") for n in ("testDebug", "androidTestDemo", "commonTest", "testing", "tests", "androidTestdemo")}
    check("S6 選擇點算覆蓋的測試資料夾:整個名字比", got == {"testDebug": True, "androidTestDemo": True, "commonTest": True,
                                                  "testing": False, "tests": False, "androidTestdemo": False}, str(got))
    # 實機驗收預設排除
    e2e = {"app_dirs": ["app"], "flows": [".maestro/login.yaml"], "apk": "build/app.apk"}
    trio = ["app/src/testDemo/kotlin/a/T.kt", "app/src/androidTestDemo/res/raw/x.json", "app/src/demo/kotlin/a/D.kt"]
    got = [m._e2e_scope_hit(p, e2e)[1] for p in trio]
    check("S3 實機驗收:沒寫 exclude → 測試原始碼集不在範圍、風味正式碼在", got == [False, False, True], str(got))
    got = [m._e2e_scope_hit(p, {**e2e, "exclude": []})[1] for p in trio]
    check("S3 實機驗收:寫了空的 exclude → 三支都在範圍", got == [True, True, True], str(got))
    # 以 Test 結尾那一半沒有官方保證(產品風味可以叫 abTest):排除會讓改了正式碼卻不用重驗,所以實機驗收只認有保證的前綴那一半
    e2e = {"app_dirs": ["app", "shared"], "flows": [".maestro/login.yaml"], "apk": "build/app.apk"}
    loose = ["app/src/abTest/kotlin/a/A.kt", "app/src/smokeTest/kotlin/a/A.kt", "shared/src/commonTest/kotlin/a/T.kt",
             "app/src/androidUnitTest/kotlin/a/T.kt", "app/src/screenshotTest/kotlin/a/T.kt"]
    got = [m._e2e_scope_hit(p, e2e)[1] for p in loose]
    check("S3 實機驗收:以 Test 結尾、不是 test 或 androidTest 開頭的原始碼集照舊在範圍(不放鬆把關)", got == [True] * 5, str(got))
    sure = ["app/src/test/kotlin/a/T.kt", "app/src/testFixtures/kotlin/a/F.kt", "app/src/testFreeDebug/kotlin/a/T.kt",
            "app/src/androidTest/kotlin/a/T.kt", "app/src/androidTestFreeDebug/assets/x.json"]
    got = [m._e2e_scope_hit(p, e2e)[1] for p in sure]
    check("S3 實機驗收:test、androidTest 開頭(接大寫變體名)的原始碼集不在範圍", got == [False] * 5, str(got))
    got = [m._e2e_default_excluded(p) for p in ("app/src/abTest/kotlin/src/test/X.kt", "app/src/main/java/a/src/testDebug/X.kt",
                                               "app/src/main/java/a/src/test/X.kt", "app/testDebug/kotlin/a/T.kt")]
    check("S3 實機驗收:新認的那一半由左到右認到就停;舊的任一位置 src/test 比對照留", got == [True, False, True, False], str(got))
    # 路徑裡沒有認得的原始碼集時,最後一段(沒有副檔名的檔名)長得像原始碼集名也不算
    got = [m._e2e_default_excluded(p) for p in ("tools/testRunner", "scripts/androidTest", "testDebug")]
    check("S3 實機驗收:不在 src 底下、檔名長得像測試原始碼集名的檔照舊在範圍", got == [False] * 3, str(got))
    # 選擇點
    check("S3 選擇點:變體裝置測試資料夾(沒有語言資料夾、沒有旁證)算測試",
          m._choice_is_test("app/src/androidTestDemo/res/raw/x.json", ({}, {})) is True)
    check("S3 choice.skip_dirs 不收變體裝置測試資料夾", m._choice_skip_dir_ok("app/src/androidTestDemo") is None,
          str(m._choice_skip_dir_ok("app/src/androidTestDemo")))
    check("S3 choice.skip_dirs 照舊收除錯版資料夾", m._choice_skip_dir_ok("app/src/debug") == ("app", "src", "debug"),
          str(m._choice_skip_dir_ok("app/src/debug")))
    cov = m._choice_cov_test_srcset
    got = [cov("/r/app/src", "androidTestDemo", "/r"), cov("/r/app/src", "testMain", "/r"), cov("/r/app/src", "demo", "/r"),
           cov("/r/src", "test", "/r/src")]
    check("S3 算覆蓋時跳過的資料夾答案不變", got == [True, True, False, False], str(got))
    print("  ✓ t_srcset_callers")


def t_srcset_untouched_same():
    """[原始碼集分類統一判測試 S4] 刻意不改的幾處答案跟改之前相同。期望值是 2026-12-17 用主線 1e7378ab1 的程式實算的。"""
    m = _load_lumos_inproc()
    four = ["app/src/test/kotlin/a/T.kt", "app/src/androidTest/kotlin/a/T.kt", "shared/src/commonTest/kotlin/a/T.kt",
            "app/src/testDebug/kotlin/a/T.kt"]
    got = [m._stack_changed_ok(p, set(), frozenset()) for p in four]
    check("S4 送檢範圍那支:不保留測試副檔名時只跳 src/test", got == [False, True, True, True], str(got))
    got = [m._stack_changed_ok(p, set(), frozenset({"kt"})) for p in four]
    check("S4 送檢範圍那支:保留 kt 時四支都送", got == [True] * 4, str(got))
    got = [m._arch_code_file("feature/cart/src/androidTest/java/x/B.kt"), m._arch_code_file("feature/cart/src/testFixtures/java/x/F.kt")]
    check("S4 舊檔清單的判法照舊把測試原始碼集算程式檔", got == [True, True], str(got))
    quad = ["app/src/androidTest/kotlin/a/T.kt", "shared/src/commonTest/kotlin/a/T.kt", "app/src/testDemo/kotlin/a/T.kt",
            "app/src/test/kotlin/a/T.kt"]
    got = [m._nodehome_is_test(p) for p in quad]
    check("S4 不帶版面資訊的每支檔有家(風險分級用)照舊", got == [False, False, False, True], str(got))
    got = [m._testmap_is_test(p) for p in quad]
    check("S4 測試地圖照舊", got == [False, False, False, True], str(got))
    res = _srcset_scan_results(m)
    for name in ("commonTest", "testDebug", "abTest"):
        rel, d = res[name]
        check(f"S4 {name}:風險型樣命中與分級不變", rel in {c["file"] for c in d["claims"]} and d["tier"] == "high", str(d["tier"]))
    print("  ✓ t_srcset_untouched_same")


# 2026-12-17 用主線 1e7378ab1 的程式實算:語料二十八條加 S5 七條(照這個順序編號)裡,四支判斷「改之前就說是測試」的編號。
# 寫死在這裡,不在測試裡重寫舊判法。
_SRCSET_OLD_TRUE = {"風險掃描": [10, 11, 12, 33], "每支檔有家": [10, 11, 12, 23, 33], "實機驗收預設排除": [10, 11, 12, 23, 31, 33],
                    "選擇點": [10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 26, 27, 28, 31, 32, 33]}
_SRCSET_S5_WANT = [(False, False, False, True), (False, False, False, False), (False, False, False, False), (False, False, True, True),
                   (False, False, False, True), (True, True, True, True), (False, False, False, False)]


def t_srcset_only_widens():
    """[原始碼集分類統一判測試 S5] 不是測試原始碼集的七條路徑,四支判斷的答案跟預期值表逐格相同;改之前說是測試的仍說是測試。"""
    m = _load_lumos_inproc()
    allp = [r for r, _ in _ANDROID_LAYOUT_PATHS] + _SRCSET_S5_PATHS
    check("S5 路徑數(語料二十八條加七條)", len(allp) == 35, str(len(allp)))
    check("S5 七條路徑都不是共用分類認的測試碼", not any(m._srcset_is_test_code(p) for p in _SRCSET_S5_PATHS))
    lay = m._nodehome_layout(allp + ["app/src/main/java/a/A.kt", "app/src/main/b.py"])
    judges = _srcset_judges(m, lay)
    for p, want in zip(_SRCSET_S5_PATHS, _SRCSET_S5_WANT):
        got = tuple(f(p) for _n, f in judges)
        check(f"S5 {p}", got == want, str(got))
    for name, f in judges:
        lost = [allp[i] for i in _SRCSET_OLD_TRUE[name] if not f(allp[i])]
        check(f"S5 {name}:改之前說是測試的仍說是", not lost, str(lost))
    print("  ✓ t_srcset_only_widens")


def _srcset_pat_users(tree):
    """語法樹裡每個名字節點是 _PITFALL_DIFF_TEST_PAT 的讀取位置 → 所在最外層函式名的集合(函式外面記成「函式外面」);定義它的那個賦值不算。"""
    import ast
    out = set()
    for node in tree.body:
        where = node.name if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) else "函式外面"
        for n in ast.walk(node):
            if isinstance(n, ast.Name) and n.id == "_PITFALL_DIFF_TEST_PAT" and isinstance(n.ctx, ast.Load):
                out.add(where)
    return out
