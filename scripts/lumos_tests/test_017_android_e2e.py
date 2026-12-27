# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_017_android_e2e:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── Android 端到端驗收:功能對照表涵蓋報告(單源 Projects/端到端驗收對照表涵蓋報告_計劃)──
def _e2ecov_run(root, *args):
    import json
    r = _e2e_run(root, "android-e2e", "coverage", "--repo", str(root), *args, env=_e2eg_env())
    try:
        d = json.loads(r.stdout) if "--json" in args else None
    except ValueError:
        d = None
    return r, d


def t_android_e2e_coverage_unowned():
    """S1:不在任何功能 paths、也不在 shared_paths 的程式檔按資料夾彙總列出(資料夾、沒歸屬幾支、共幾支),--files 逐檔列;
    單元測試檔(預設排除)、驗收素材、指紋範圍外的檔不列;回 0。判準來源是計劃〈報告列什麼〉第 1 項。"""
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root = _e2eg_proj(td, e2e={"shared_paths": ["app/src/main/net/"]})
        _e2eg_commit(root, {"app/src/main/Z.kt": "z\n", "app/src/main/Y.kt": "y\n", "app/src/main/net/Http.kt": "h\n",
                            "app/src/test/Z2.kt": "t\n", "docs/x.md": "x\n"})
        r, d = _e2ecov_run(root, "--json")
        u = {x["dir"]: x for x in d["unowned"]} if d else {}
        check("e2e coverage S1:回 0", r.returncode == 0, r.stderr[-200:])
        check("e2e coverage S1:沒歸屬的兩支在 app/src/main 那一列、共幾支也對(A、B、Y、Z 四支;net 在子資料夾另算)",
              set(u) == {"app/src/main"} and u["app/src/main"]["unowned"] == 2 and u["app/src/main"]["total"] == 4
              and sorted(u["app/src/main"]["files"]) == ["app/src/main/Y.kt", "app/src/main/Z.kt"], str(d))
        check("e2e coverage S1:shared_paths、單元測試、驗收素材、範圍外的檔都不列",
              not any(k.startswith(("app/src/main/net", "app/src/test", ".maestro", "docs")) for k in u), str(u))
        r, _d = _e2ecov_run(root)
        check("e2e coverage S1:預設按資料夾彙總、不逐檔列", "app/src/main/  沒歸屬 2 支 / 共 4 支" in r.stdout and "app/src/main/Z.kt" not in r.stdout, r.stdout)
        r, _d = _e2ecov_run(root, "--files")
        check("e2e coverage S1:--files 逐檔列", "app/src/main/Z.kt" in r.stdout and "app/src/main/Y.kt" in r.stdout, r.stdout)
    print("  ✓ t_android_e2e_coverage_unowned")


def t_android_e2e_coverage_cases_and_materials():
    """S2:功能每個情境都只列效能 → 列成沒有會判情境的功能;e2e.flows、e2e.visual 有沒被任何情境列到的 → 列成沒人用的驗收素材。"""
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root = _e2eg_proj(td, e2e={"macrobench": True, "macrobench_cmd": "true {{TEST}}", "visual": ["home_visual"],
                                   "features": {"login": {"paths": ["app/src/main/A.kt"], "cases": {"ok": {"flows": [".maestro/login.yaml"]}}},
                                                "bench": {"paths": ["app/src/main/B.kt"], "cases": {"s": {"macrobench": ["Bench#scroll"]}}}}},
                           top={"results_dirs": ["r"]})
        r, d = _e2ecov_run(root, "--json")
        check("e2e coverage S2:只列效能的功能列出來", r.returncode == 0 and d and d["features_without_judged_cases"] == ["bench"], str((r.stderr[-200:], d)))
        check("e2e coverage S2:沒人用的流程檔與畫面列出來", d and d["unused_flows"] == [".maestro/other.yaml"] and d["unused_screens"] == ["home_visual"], str(d))
    print("  ✓ t_android_e2e_coverage_cases_and_materials")


def t_android_e2e_coverage_changed_json():
    """S3:--changed 時沒歸屬那一項只看這次改到的檔(跟 --changed 挑功能同一份改動清單,含沒提交的新檔);--json 三項各一個清單。"""
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root = _e2eg_proj(td)
        _e2e_tgit(root, "checkout", "-q", "main")
        _e2eg_commit(root, {"app/src/main/Old.kt": "old\n"})   # 主線上本來就沒歸屬的檔
        _e2e_tgit(root, "checkout", "-q", "feat")
        _e2e_tgit(root, "rebase", "-q", "main")
        (root / "app" / "src" / "main" / "New.kt").write_text("n\n", encoding="utf-8")   # 這次新加、還沒提交
        r, d = _e2ecov_run(root, "--changed", "--json")
        files = [f for u in (d or {}).get("unowned", []) for f in u["files"]]
        check("e2e coverage S3:--changed 只列這次改到的(含沒提交的新檔)", r.returncode == 0 and files == ["app/src/main/New.kt"], str((r.stderr[-200:], d)))
        check("e2e coverage S3:--json 三項各一個清單", d and all(isinstance(d.get(k), list) for k in
                                                       ("unowned", "features_without_judged_cases", "unused_flows", "unused_screens")), str(d))
        r, d = _e2ecov_run(root, "--json")
        files = sorted(f for u in (d or {}).get("unowned", []) for f in u["files"])
        check("★對照★ 不帶 --changed 看工作目錄已追蹤的檔(沒加進 git 的新檔不在裡面)", files == ["app/src/main/Old.kt"], str(d))
    print("  ✓ t_android_e2e_coverage_changed_json")


def t_android_e2e_coverage_bad_config():
    """S4:設定讀不懂、e2e 段不合格、沒有 features 時回 2 並說原因。"""
    import tempfile
    for desc, mutate, word in (("沒有 features", lambda c: c["e2e"].pop("features"), "features"),
                               ("e2e 段不合格", lambda c: c["e2e"].update(visual_threshold=1), "visual_threshold"),
                               ("沒有 e2e 段", lambda c: c.pop("e2e"), "results_dirs")):
        with tempfile.TemporaryDirectory() as td:
            root = _e2eg_proj(td)
            _e2e_set_cfg(root, mutate, commit=desc)
            r, _d = _e2ecov_run(root)
            check(f"e2e coverage S4:{desc}→回 2 並說原因", r.returncode == 2 and word in r.stderr, str((desc, r.returncode, r.stderr[-200:])))
    with tempfile.TemporaryDirectory() as td:
        root = _e2eg_proj(td)
        (root / ".lumos" / "macrobench.json").write_text("{not json", encoding="utf-8")
        _e2e_tgit(root, "commit", "-qam", "broken")
        r, _d = _e2ecov_run(root)
        check("e2e coverage S4:設定讀不懂→回 2", r.returncode == 2 and "JSON 格式壞了" in r.stderr, r.stderr[-200:])
    print("  ✓ t_android_e2e_coverage_bad_config")


def t_android_e2e_coverage_doctor_line():
    """S5:功能對照表有缺口時 lumos doctor 的 AE 段多印一行三個數字與看的指令;三個數字都是 0 時不印。"""
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root = _e2eg_proj(td, vault=True)
        _e2eg_commit(root, {_E2ENOTE_REL: _e2enote(body="流程見 .maestro/login.yaml 與 .maestro/other.yaml")})
        r = _e2e_run(root, "doctor", env=_e2eg_env())
        check("e2e coverage S5:沒有缺口→doctor 不印那一行", "功能對照表有" not in r.stdout + r.stderr, (r.stdout + r.stderr)[-300:])
        _e2eg_commit(root, {"app/src/main/Z.kt": "z\n"})
        r = _e2e_run(root, "doctor", env=_e2eg_env())
        check("e2e coverage S5:有缺口→doctor 印數字與指令(有知識圖譜時多一段情境沒有筆記提到)",
              "功能對照表有 1 支程式檔沒歸屬、0 個功能沒有會判的情境、0 份驗收素材沒人用、0 個情境沒有筆記提到"
              in r.stdout + r.stderr and "lumos android-e2e coverage" in r.stdout + r.stderr, (r.stdout + r.stderr)[-400:])
        _e2eg_commit(root, {_E2ENOTE_REL: _e2enote(body="流程見 .maestro/login.yaml")})
        r = _e2e_run(root, "doctor", env=_e2eg_env())
        check("e2e 情境筆記 S4:有情境沒有筆記提到→doctor 那一行算進去", "、1 個情境沒有筆記提到" in r.stdout + r.stderr, (r.stdout + r.stderr)[-400:])
    with tempfile.TemporaryDirectory() as td:
        root = _e2eg_proj(td)
        _e2eg_commit(root, {"app/src/main/Z.kt": "z\n"})
        line = _load_lumos()._e2e_coverage_line(root) or ""
        check("e2e 情境筆記 S4:沒有知識圖譜→doctor 那一行照印、不加情境那一段",
              line.startswith("功能對照表有 1 支程式檔沒歸屬") and "情境沒有筆記提到" not in line, line)
    print("  ✓ t_android_e2e_coverage_doctor_line")


# 情境與筆記對照(單源 Projects/端到端情境對照筆記_計劃)
_E2ENOTE_REL = "docs/t-knowledge/Systems/登入.md"


def _e2enote(keys=(), body=""):
    """一篇 Systems 筆記:keys 是摘要裡的 KEY 行,body 是正文。"""
    summ = "".join(f"  {k}\n" for k in keys) or "  WHY:測試用 [出處:t] [因:t]\n"
    return f"---\ntype: system\nsummary: |\n{summ}---\n# 登入\n\n{body}\n"


def _e2enote_proj(td, platforms=None):
    """有知識圖譜、ui 平台用 maestro 的假專案:login.yaml 的 name 是 login_ok,other.yaml 的 name 是 other_x。"""
    import json
    root = _e2eg_proj(td, vault=True)
    cfg = {"platforms": platforms if platforms is not None else {"ui": {"profile": "maestro", "root": "."}}}
    _e2eg_commit(root, {".maestro/login.yaml": "appId: com.lab\nname: login_ok\n---\n- launchApp\n",
                        ".maestro/other.yaml": "appId: com.lab\nname: other_x\n---\n- launchApp\n",
                        ".lumos/config.json": json.dumps(cfg)})
    return root


def t_android_e2e_coverage_cases_without_notes():
    """S1:列了流程檔的情境,流程檔沒被任何筆記的合約行綁到、全文也沒提到路徑 → 列「功能.情境」;
    有一支被綁到或被提到就不列;沒有流程檔的情境不列。判準來源是計劃〈報告多列什麼〉第 4 項。"""
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root = _e2enote_proj(td)
        r, d = _e2ecov_run(root, "--json")
        check("★對照★ 沒有任何筆記時兩個情境都列", r.returncode == 0 and d and d["cases_without_notes"] == ["login.ok", "other.x"], str((r.stderr[-300:], d)))
        _e2eg_commit(root, {_E2ENOTE_REL: _e2enote(["KEY:★INVARIANT★ 登入成功看得到首頁 [test:ui:login_ok]"])})
        r, d = _e2ecov_run(root, "--json")
        check("e2e 情境筆記 S1:合約行綁到流程檔的 name → 那個情境不列", d and d["cases_without_notes"] == ["other.x"], str(d))
        _e2eg_commit(root, {"docs/t-knowledge/Systems/其他.md": _e2enote(body="這個情境的流程是 `.maestro/other.yaml`")})
        r, d = _e2ecov_run(root, "--json")
        check("e2e 情境筆記 S1:正文提到流程檔路徑也算 → 不列", d and d["cases_without_notes"] == [], str(d))
        r, _d = _e2ecov_run(root)
        check("e2e 情境筆記 S1:文字版印這一項", "沒有筆記提到的情境(合約行沒綁、正文也沒寫它的流程檔):無" in r.stdout, r.stdout)
    with tempfile.TemporaryDirectory() as td:
        root = _e2enote_proj(td)
        _e2eg_commit(root, {_E2ENOTE_REL: _e2enote(["KEY:★DEBT★ 登入成功看得到首頁 [test:ui:login_ok]"], body="login_ok")})
        r, d = _e2ecov_run(root, "--json")
        check("e2e 情境筆記 S1:只有合約行(★INVARIANT★)的綁定算,★DEBT★ 行與正文寫名字不算", d and "login.ok" in d["cases_without_notes"], str(d))
    with tempfile.TemporaryDirectory() as td:
        root = _e2enote_proj(td, platforms={"ui": {"profile": "maestro", "root": "."}, "py": {"profile": "python", "root": "."}})
        (root / ".lumos" / "config.json").write_text('{"default_platform": "ui", "platforms": {"ui": {"profile": "maestro", "root": "."}, '
                                                     '"py": {"profile": "python", "root": "."}}}', encoding="utf-8")
        _e2eg_commit(root, {_E2ENOTE_REL: _e2enote(["KEY:★INVARIANT★ 同名的單元測試 [test:py:login_ok]"])})
        r, d = _e2ecov_run(root, "--json")
        check("e2e 情境筆記 S1:綁到別的平台(不是 maestro)的同名測試不算", d and "login.ok" in d["cases_without_notes"]
              and d["note_flows_not_in_cases"] == [], str((r.stderr[-300:], d)))
    with tempfile.TemporaryDirectory() as td:
        root = _e2eg_proj(td, vault=True, e2e={"macrobench": True, "macrobench_cmd": "true {{TEST}}",
                                               "features": {"login": {"paths": ["app/src/main/A.kt"], "cases": {"ok": {"flows": [".maestro/login.yaml"]}}},
                                                            "bench": {"paths": ["app/src/main/B.kt"], "cases": {"s": {"macrobench": ["Bench#scroll"]}}}}},
                           top={"results_dirs": ["r"]})
        r, d = _e2ecov_run(root, "--json")
        check("e2e 情境筆記 S1:沒有流程檔的情境不列", r.returncode == 0 and d and d["cases_without_notes"] == ["login.ok"], str((r.stderr[-300:], d)))
    with tempfile.TemporaryDirectory() as td:
        root = _e2enote_proj(td)
        _e2e_set_cfg(root, lambda c: c["e2e"]["features"]["login"]["cases"]["ok"].update(flows=[".maestro/login.yaml", ".maestro/other.yaml"]),
                     commit="兩支流程")
        _e2eg_commit(root, {_E2ENOTE_REL: _e2enote(["KEY:★INVARIANT★ 登入成功看得到首頁 [test:ui:login_ok]"])})
        r, d = _e2ecov_run(root, "--json")
        check("e2e 情境筆記 S1:情境列兩支流程檔、只有一支被綁到 → 不列(另一個只列 other 的情境照列)",
              d and d["cases_without_notes"] == ["other.x"], str((r.stderr[-300:], d)))
    with tempfile.TemporaryDirectory() as td:
        root = _e2enote_proj(td)
        _e2e_set_cfg(root, lambda c: (c["e2e"].update(flows=["./.maestro/login.yaml", "./.maestro/other.yaml"]),
                                      c["e2e"]["features"]["login"]["cases"]["ok"].update(flows=["./.maestro/login.yaml"]),
                                      c["e2e"]["features"]["other"]["cases"]["x"].update(flows=["./.maestro/other.yaml"])), commit="./ 開頭")
        _e2eg_commit(root, {_E2ENOTE_REL: _e2enote(["KEY:★INVARIANT★ 登入成功看得到首頁 [test:ui:login_ok]"], body="流程是 .maestro/other.yaml")})
        r, d = _e2ecov_run(root, "--json")
        check("e2e 情境筆記 S1:對照表寫 ./ 開頭時,綁定與正文提到(沒有 ./)都對得上", r.returncode == 0 and d and d["cases_without_notes"] == []
              and d["note_flows_not_in_cases"] == [], str((r.stderr[-300:], d)))
    for body, want in (("流程是 old/.maestro/login.yaml", True), ("流程是 .maestro/login.yaml.bak", True), ("流程是 x.maestro/login.yaml", True), ("流程是 .maestro/login.yaml/x", True),
                       ("流程是 `./.maestro/login.yaml`", False), ("流程是.maestro/login.yaml。", False), ("(.maestro/login.yaml)", False)):
        with tempfile.TemporaryDirectory() as td:
            root = _e2enote_proj(td)
            _e2eg_commit(root, {_E2ENOTE_REL: _e2enote(body=body)})
            r, d = _e2ecov_run(root, "--json")
            check(f"e2e 情境筆記 S1:正文寫「{body}」→ login.ok {'照列' if want else '不列'}(路徑前後要是邊界)",
                  d and ("login.ok" in d["cases_without_notes"]) is want, str((r.stderr[-300:], d)))
    print("  ✓ t_android_e2e_coverage_cases_without_notes")


def t_android_e2e_coverage_note_flows_not_in_cases():
    """S2:合約行綁到 maestro 平台的名字對不到任何情境列的流程檔 → 列出筆記與名字;對照表 e2e.flows 有列但沒有情境用到的也算。"""
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root = _e2enote_proj(td)
        _e2eg_commit(root, {".maestro/spare.yaml": "appId: com.lab\nname: spare_flow\n---\n- launchApp\n",
                            _E2ENOTE_REL: _e2enote(["KEY:★INVARIANT★ 登入成功看得到首頁 [test:ui:login_ok]",
                                                    "KEY:★INVARIANT★ 已經刪掉的流程 [test:ui:ghost_flow]",
                                                    "KEY:★INVARIANT★ 備用流程沒有情境用 [test:ui:spare_flow]"])})
        _e2e_set_cfg(root, lambda c: c["e2e"].update(flows=c["e2e"]["flows"] + [".maestro/spare.yaml"]), commit="spare")
        r, d = _e2ecov_run(root, "--json")
        got = d["note_flows_not_in_cases"] if d else None
        check("e2e 情境筆記 S2:綁了對不到情境的名字列出筆記與名字;對得到的(login_ok)不列",
              got == [{"note": "Systems/登入.md", "name": "ghost_flow"}, {"note": "Systems/登入.md", "name": "spare_flow"}], str((r.stderr[-300:], d)))
        r, _d = _e2ecov_run(root)
        check("e2e 情境筆記 S2:文字版印名字與筆記", "ghost_flow(Systems/登入.md)" in r.stdout, r.stdout)
    print("  ✓ t_android_e2e_coverage_note_flows_not_in_cases")


def t_android_e2e_coverage_notes_absent():
    """S3:沒有知識圖譜 → 文字版一行說明、--json 兩項是 null;平台設定讀不懂 → 只看正文提到路徑並印原因;都回 0。"""
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root = _e2eg_proj(td)
        r, d = _e2ecov_run(root, "--json")
        check("e2e 情境筆記 S3:沒有知識圖譜→兩項是 null、回 0", r.returncode == 0 and d and d["cases_without_notes"] is None
              and d["note_flows_not_in_cases"] is None, str((r.stderr[-300:], d)))
        r, _d = _e2ecov_run(root)
        check("e2e 情境筆記 S3:沒有知識圖譜→文字版一行說明", r.returncode == 0 and "沒有知識圖譜,不看" in r.stdout, r.stdout)
    with tempfile.TemporaryDirectory() as td:
        root = _e2enote_proj(td, platforms={"ui": {"profile": "no-such-profile"}})
        _e2eg_commit(root, {_E2ENOTE_REL: _e2enote(["KEY:★INVARIANT★ 登入成功看得到首頁 [test:ui:login_ok]"],
                                                   body="流程是 .maestro/other.yaml")})
        r, d = _e2ecov_run(root, "--json")
        check("e2e 情境筆記 S3:平台設定讀不懂→綁定不算、正文提到照算,回 0", r.returncode == 0 and d and d["cases_without_notes"] == ["login.ok"]
              and d["note_flows_not_in_cases"] == [], str((r.stderr[-300:], d)))
        r, _d = _e2ecov_run(root)
        check("e2e 情境筆記 S3:平台設定讀不懂→印原因", "平台設定讀不懂" in r.stdout and "no-such-profile" in r.stdout, r.stdout)
    print("  ✓ t_android_e2e_coverage_notes_absent")


def t_android_e2e_coverage_worktree_cfg():
    """補完對照表、還沒提交就跑涵蓋報告(技能文件教的順序):讀工作目錄的設定,剛補的檔不再列成沒歸屬;
    HEAD 還沒有 features、工作目錄剛補上也照樣印得出報告(代碼審 code-e2e-coverage r1 單審席)。"""
    import json, tempfile
    with tempfile.TemporaryDirectory() as td:
        root = _e2eg_proj(td)
        _e2eg_commit(root, {"app/src/main/Z.kt": "z\n"})
        p = root / ".lumos" / "macrobench.json"
        cfg = json.loads(p.read_text(encoding="utf-8"))
        r, d = _e2ecov_run(root, "--json")
        check("★前置★ 補表之前 Z.kt 列成沒歸屬", r.returncode == 0 and [f for u in d["unowned"] for f in u["files"]] == ["app/src/main/Z.kt"], str(d))
        cfg["e2e"]["features"]["login"]["paths"].append("app/src/main/Z.kt")
        p.write_text(json.dumps(cfg), encoding="utf-8")   # 不提交
        for args in ((), ("--changed",)):
            r, d = _e2ecov_run(root, *args, "--json")
            check(f"e2e coverage 工作目錄設定:{args or '整棵樹'} 補表後不提交就不再列", r.returncode == 0 and d and d["unowned"] == [], str((r.stderr[-200:], d)))
        (root / "app" / "src" / "main" / "Staged.kt").write_text("s\n", encoding="utf-8")
        _e2e_tgit(root, "add", "app/src/main/Staged.kt")   # 加進 git、還沒提交
        r, d = _e2ecov_run(root, "--json")
        check("e2e coverage 工作目錄設定:整棵樹看已追蹤的檔(加進 git 還沒提交的新檔也列)",
              r.returncode == 0 and d and [f for u in d["unowned"] for f in u["files"]] == ["app/src/main/Staged.kt"], str((r.stderr[-200:], d)))
    with tempfile.TemporaryDirectory() as td:
        root = _e2eg_proj(td)
        p = root / ".lumos" / "macrobench.json"
        full = p.read_text(encoding="utf-8")
        _e2e_set_cfg(root, lambda c: c["e2e"].pop("features"), commit="還沒有對照表")
        p.write_text(full, encoding="utf-8")   # 工作目錄剛補上 features,還沒提交
        r, _d = _e2ecov_run(root)
        check("e2e coverage 工作目錄設定:HEAD 沒有 features、工作目錄剛補上→印得出報告", r.returncode == 0, r.stderr[-200:])
    print("  ✓ t_android_e2e_coverage_worktree_cfg")


def t_android_e2e_coverage_judged_keys():
    """只有截圖或只有記憶體情境的功能有會判的情境,不能列成「沒有會判情境」;跟推送前判定分「需驗/只列效能」同一組鍵。"""
    m = _load_lumos()
    feats = {"vis": {"paths": ["a/V.kt"], "cases": {"v": {"visual": ["home_visual"]}}},
             "stab": {"paths": ["a/S.kt"], "cases": {"s": {"stability": ["player"]}}},
             "flow": {"paths": ["a/F.kt"], "cases": {"f": {"flows": [".maestro/f.yaml"]}}},
             "bench": {"paths": ["a/B.kt"], "cases": {"b": {"macrobench": ["Bench#scroll"]}}}}
    rep = m._e2e_coverage_report(None, {"app_dirs": ["a/"], "flows": [".maestro/f.yaml"], "visual": ["home_visual"], "features": feats}, [])
    check("e2e coverage 會判情境:只有 bench 列出來", rep["features_without_judged_cases"] == ["bench"], str(rep))
    print("  ✓ t_android_e2e_coverage_judged_keys")


def t_android_e2e_coverage_same_as_gate():
    """涵蓋報告列的「沒歸屬」加「共用程式」,正好等於推送前判定要整套跑的那批檔(共用同一支逐檔判定):
    同時在功能 paths 與 shared_paths 底下的檔,兩邊都當共用(代碼審 code-e2e-coverage r1 架構對齊席、單審席)。"""
    import json, tempfile
    m = _load_lumos()
    with tempfile.TemporaryDirectory() as td:
        root = _e2eg_proj(td, e2e={"shared_paths": ["app/src/main/net/"]})
        cfg = json.loads((root / ".lumos" / "macrobench.json").read_text(encoding="utf-8"))
        cfg["e2e"]["features"]["login"]["paths"].append("app/src/main/net/")
        (root / ".lumos" / "macrobench.json").write_text(json.dumps(cfg), encoding="utf-8")
        _e2eg_commit(root, {".lumos/macrobench.json": json.dumps(cfg), "app/src/main/Z.kt": "z\n", "app/src/main/net/Http.kt": "h\n"})
        e2e = cfg["e2e"]
        files = ["app/src/main/A.kt", "app/src/main/Z.kt", "app/src/main/net/Http.kt"]
        why, _own = m._e2e_gate_owners(files, e2e, e2e["features"])
        gate = {f for f in files if any(w.startswith(f + "(") for w in why)}
        r, d = _e2ecov_run(root, "--json")
        cov = {f for u in (d or {}).get("unowned", []) for f in u["files"]} | set((d or {}).get("shared") or [])
        check("★前置★ 推送判定要整套的是 Z 與 Http", gate == {"app/src/main/Z.kt", "app/src/main/net/Http.kt"}, str(why))
        check("e2e coverage 跟推送判定同口徑:沒歸屬+共用=要整套的那批", r.returncode == 0 and cov == gate, str((r.stderr[-200:], d)))
        r, _d = _e2ecov_run(root)
        check("e2e coverage 文字版列共用程式支數", "共用程式(列在 shared_paths):1 支" in r.stdout, r.stdout)
        _e2eg_commit(root, {"app/src/main/E\x1b[2JX.kt": "e\n"})
        r, _d = _e2ecov_run(root, "--files")
        check("e2e coverage 文字版:檔名裡的控制字元經清理才印(同 e2e 區其他輸出)", r.returncode == 0 and "\x1b" not in r.stdout and "E" in r.stdout, repr(r.stdout[-300:]))
    print("  ✓ t_android_e2e_coverage_same_as_gate")


def _e2e_rejudge_copy(root, src, dst, mutate):
    """複製一次按功能跑的 run 目錄成 dst,steps.json 交給 mutate 改(結束時間往後推一分鐘),回新的 run 目錄。"""
    import datetime as _dt, json, shutil
    a = root / ".lumos/artifacts/android"
    shutil.copytree(a / src, a / dst)
    st = json.loads((a / dst / "steps.json").read_text())
    st["run_id"] = dst
    st["ended"] = (_dt.datetime.fromisoformat(st["ended"]) + _dt.timedelta(minutes=1)).isoformat(timespec="seconds")
    mutate(st)
    (a / dst / "steps.json").write_text(json.dumps(st))
    return a / dst


def t_android_e2e_feature_record_rules():
    """S27:feature_runs 的覆蓋規則與寫入前提——判讀時工作目錄髒了或 HEAD 換了不寫;這次沒過一律蓋掉先前的通過(重跑的失敗是真訊號);
    還沒看到紅就被中斷時不蓋掉完整的結果,建置沒過就不留(2026-12-27 裁);重判比既有那筆更早的那次不蓋掉;紀錄的 feature_runs 讀不懂就不寫。
    判準來源是計劃〈按功能與使用情境跑〉與〈指紋〉「重跑出現的失敗就是真訊號」(代碼審 code-e2e-by-feature r2 正確性 F3、通才 F2)。"""
    import json, tempfile

    def recs(root):
        d = root / ".lumos" / "e2e-records"
        return sorted(d.glob("*.json")) if d.exists() else []

    def fr(root):
        return (json.loads(recs(root)[0].read_text()).get("feature_runs") or {}).get("login.ok", {}) if recs(root) else {}

    def rejudge(root, rd, env):
        return _e2e_run(root, "android-e2e", "judge", str(rd), "--repo", str(root), "--no-record", env=env)
    with tempfile.TemporaryDirectory() as td:   # 判讀時才變髒、判讀前 HEAD 換了:都不寫
        root, fake, env, script = _e2e_feat_env(td)
        _e2e_script(root, script, env, "--case", "login.ok", "run-j1")
        check("★前置★ 乾淨時寫了紀錄", fr(root).get("run_id") == "run-j1", str(fr(root)))
        recs(root)[0].unlink()
        (root / "notes.txt").write_text("判讀前才加的")
        r = rejudge(root, root / ".lumos/artifacts/android/run-j1", env)
        check("e2e:判讀時工作目錄髒了不寫查證紀錄", recs(root) == [] and "沒提交的改動" in r.stdout, str((recs(root), r.stdout[-300:])))
        (root / "notes.txt").unlink()
        (root / "README.md").write_text("換一版\n", encoding="utf-8")
        _e2e_tgit(root, "commit", "-qam", "換一版")
        r = rejudge(root, root / ".lumos/artifacts/android/run-j1", env)
        check("e2e:判讀前 HEAD 換了不寫查證紀錄", recs(root) == [] and "HEAD 換了" in r.stdout, str((recs(root), r.stdout[-300:])))
    with tempfile.TemporaryDirectory() as td:   # 覆蓋規則
        root, fake, env, script = _e2e_feat_env(td, macrobench=True, macrobench_cmd='echo {{TEST}} >> "$FAKE_DIR/bench.log"')
        (root / "r").mkdir()
        (root / "r" / ".keep").write_text("")
        _e2e_set_cfg(root, lambda c: c["e2e"]["features"]["login"]["cases"]["ok"].__setitem__("macrobench", ["Bench#one"]), commit="perf map")
        _e2e_script(root, script, env, "--case", "login.ok", "run-k1")
        check("★前置★ 先有一筆完整的通過", fr(root).get("result") == "pass" and fr(root).get("complete") is True, str(fr(root)))
        rd = _e2e_rejudge_copy(root, "run-k1", "run-u1", lambda st: st.update(steps=[x for x in st["steps"] if x["block"] != "ui"], interrupted=True))
        r = rejudge(root, rd, env)
        check("e2e:這次還沒看到紅就被中斷,不蓋掉完整的通過", fr(root).get("run_id") == "run-k1" and "沒蓋掉" in r.stdout, str((fr(root), r.stdout[-300:])))
        rd = _e2e_rejudge_copy(root, "run-k1", "run-b1", lambda st: [x.update(rc=1) for x in st["steps"] if x["block"] == "build"])
        r = rejudge(root, rd, env)
        check("e2e:建置沒過時情境記成沒判完、先前的通過不留", fr(root).get("run_id") == "run-b1" and "情境 login.ok:沒判完" in r.stdout,
              str((fr(root), r.stdout[-400:])))
        (fake / "maestro.n").unlink(missing_ok=True)
        (fake / "rcs").write_text("1 1 1 1")
        _e2e_script(root, script, env, "--case", "login.ok", "--no-perf", "run-k2")
        v = fr(root)
        check("e2e:這次沒過一律蓋掉先前的通過(就算不完整)", v.get("run_id") == "run-k2" and v.get("result") == "fail", str(v))
        r = rejudge(root, root / ".lumos/artifacts/android/run-k1", env)
        check("e2e:重判比既有那筆更早的那次不蓋掉比較新的結果", fr(root).get("run_id") == "run-k2", str((fr(root), r.stdout[-300:])))
        p = recs(root)[0]
        rec = json.loads(p.read_text())
        rec["feature_runs"] = ["壞的"]
        p.write_text(json.dumps(rec))
        r = rejudge(root, root / ".lumos/artifacts/android/run-u1", env)
        check("e2e:紀錄的 feature_runs 讀不懂時不寫、說原因", json.loads(p.read_text())["feature_runs"] == ["壞的"] and "feature_runs" in r.stderr,
              str((p.read_text()[-200:], r.stderr[-300:])))
    m = _load_lumos_inproc()   # 保留規則逐格:既有那筆要完整、判完才護住它;這次看過紅一律蓋掉;事後補判舊的一次(ended 是 t1 的那格)沒過才蓋
    t0, t1 = "2026-10-26T10:00:00+08:00", "2026-10-26T11:00:00+08:00"
    for desc, old, new, want in (
            ("既有不完整的通過、這次沒判完 → 蓋掉", {"result": "pass", "complete": False, "ended": t0}, {"result": "unjudged", "complete": False}, False),
            ("既有不完整的通過、這次不完整的通過 → 蓋掉", {"result": "pass", "complete": False, "ended": t0}, {"result": "pass", "complete": False}, False),
            ("既有沒判完、這次不完整的通過 → 蓋掉", {"result": "unjudged", "complete": True, "ended": t0}, {"result": "pass", "complete": False}, False),
            ("既有完整的通過、這次沒看到紅就被中斷 → 留", {"result": "pass", "complete": True, "ended": t0}, {"result": "unjudged", "complete": False, "cut": True}, True),
            ("既有完整的通過、這次沒判完但不是被中斷 → 蓋掉", {"result": "pass", "complete": True, "ended": t0}, {"result": "unjudged", "complete": False}, False),
            ("既有完整的通過、這次不完整的通過 → 留", {"result": "pass", "complete": True, "ended": t0}, {"result": "pass", "complete": False}, True),
            ("既有完整的通過、這次看過紅才通過但不完整 → 蓋掉", {"result": "pass", "complete": True, "ended": t0}, {"result": "pass", "complete": False, "red": True}, False),
            ("既有的時間在未來(寫它的機器時鐘快)、這次沒過 → 蓋掉", {"result": "pass", "complete": True, "ended": "2999-01-01T00:00:00+08:00"}, {"result": "fail", "complete": True}, False),
            ("既有完整的通過、這次沒過 → 蓋掉", {"result": "pass", "complete": True, "ended": t0}, {"result": "fail", "complete": False}, False),
            ("既有更晚結束 → 留", {"result": "fail", "complete": False, "ended": t1}, {"result": "pass", "complete": True}, True)):
        check("e2e:feature_runs 保留規則", m._e2e_keep_old(old, new, old["ended"] == t1, {"interrupted": new.get("cut", False), "ended": "x"},
                                                                    new.get("red", new["result"] == "fail")) is want, desc)
    print("  ✓ t_android_e2e_feature_record_rules")


def t_android_e2e_changed_edges():
    """S23:--changed 的分岔點與改名——主線在分支切出後又前進,只算分支自己的改動;已提交或還沒提交的改名,舊路徑所屬的功能也挑;
    同時改到共用 flow 時照樣列出來提醒;--case 加 --changed、--changed 對不到時照跑指名的;同一份清單寫兩次只跑一次;
    讀 git 失敗時擋下、不當成沒改動。判準來源是計劃〈按功能與使用情境跑〉的 --changed 那段(代碼審 code-e2e-by-feature r2 正確性 F4、邊界、資源席)。"""
    import tempfile
    with tempfile.TemporaryDirectory() as td:   # 主線前進
        root, fake, env, script = _e2e_feat_env(td)
        _e2e_tgit(root, "branch", "-M", "main")
        _e2e_tgit(root, "checkout", "-qb", "feat")
        (root / "app/src/main/A.kt").write_text("a2\n", encoding="utf-8")
        _e2e_tgit(root, "commit", "-qam", "login")
        _e2e_tgit(root, "checkout", "-q", "main")
        (root / "app/src/main/B.kt").write_text("別人改的\n", encoding="utf-8")
        _e2e_tgit(root, "commit", "-qam", "other on main")
        _e2e_tgit(root, "checkout", "-q", "feat")
        rc, sel, err = _e2e_sel(root, "--changed", env=env)
        check("e2e:主線前進時只算分支自己的改動", rc == 0 and sel and sel["cases"] == ["login.ok"], str((rc, sel, err)))
        (root / "app/src/moved").mkdir()
        _e2e_tgit(root, "mv", "app/src/main/A.kt", "app/src/moved/A.kt")
        rc, sel, err = _e2e_sel(root, "--changed", env=env)
        check("e2e:還沒提交的改名,舊路徑所屬的功能也挑", rc == 0 and sel and "login.ok" in sel["cases"] and "app/src/moved/A.kt" in sel["unmatched"],
              str((rc, sel, err)))
        _e2e_tgit(root, "commit", "-qm", "move")
        rc, sel2, err = _e2e_sel(root, "--changed", env=env)
        check("e2e:提交後的改名挑到的一樣", rc == 0 and sel2 and sel2["cases"] == sel["cases"], str((rc, sel2, err)))
    with tempfile.TemporaryDirectory() as td:   # 共用 flow 混合命中、--case 加 --changed、清單內重複
        root, fake, env, script = _e2e_feat_env(td)
        (root / ".maestro/shared").mkdir()
        (root / ".maestro/shared/common.yaml").write_text("- back\n", encoding="utf-8")
        (root / "app/src/main/A.kt").write_text("a2\n", encoding="utf-8")
        rc, sel, err = _e2e_sel(root, "--changed", env=env)
        check("e2e:同時改到共用 flow 時照樣列出來提醒", rc == 0 and sel and ".maestro/shared/common.yaml" in sel["unmatched"], str((rc, sel, err)))
    with tempfile.TemporaryDirectory() as td:
        root, fake, env, script = _e2e_feat_env(td)
        rc, sel, err = _e2e_sel(root, "--case", "other.x", "--changed", env=env)
        check("e2e:--case 加 --changed、--changed 對不到時照跑指名的", rc == 0 and sel and sel["cases"] == ["other.x"] and "對不到" in sel["note"],
              str((rc, sel, err)))
        _e2e_set_cfg(root, lambda c: c["e2e"]["features"]["other"]["cases"]["x"].__setitem__("flows", [".maestro/other.yaml"] * 2))
        rc, sel, err = _e2e_sel(root, "--case", "other.x", env=env)
        check("e2e:同一份清單寫兩次只跑一次", rc == 0 and sel and sel["flows"] == [".maestro/other.yaml"], str((rc, sel, err)))
    with tempfile.TemporaryDirectory() as td:   # 讀 git 失敗
        root, fake, env, script = _e2e_feat_env(td)
        m = _load_lumos_inproc()
        real = m._nodehome_git
        m._nodehome_git = lambda r, *a, **k: None if a and a[0] == "ls-files" else real(r, *a, **k)
        try:
            files, note, gerr = m._e2e_changed_files(root)
        finally:
            m._nodehome_git = real
        check("e2e:讀 git 失敗時擋下、不當成沒改動", gerr and "讀不到改動" in gerr and files == [], str((files, note, gerr)))
    print("  ✓ t_android_e2e_changed_edges")


def t_android_e2e_full_scenarios_judged():
    """S28:整套 judge 對 stability 段本身與每個 stability_scenarios 各判一次,一個情境沒過整套就沒過;
    用了替身收集腳本(LUMOS_E2E_COLLECT)時整套不寫查證紀錄;整套跑時 shell 殘留的 LUMOS_STABILITY_SCENARIO 不帶給 stability 段本身。
    判準來源是計劃〈按功能與使用情境跑〉「整套全部跑」(代碼審 code-e2e-by-feature r2 合約 F2、資安 S2、S3)。"""
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root, fake, env, script, json = _e2e_stab_env(td)

        def res(kind, scen):
            return json.dumps({"threshold_failures": [], "threshold_passed": [], "threshold_skipped": [],
                               "stability_unjudged": None, kind: [{"check": "exits", "scenario": scen}]})
        steps = [{"block": "stability", "rc": 0}, {"block": "stability_judge", "rc": 0, "stdout": "s.json"},
                 {"block": "stability", "name": "player", "rc": 0}, {"block": "stability_judge", "name": "player", "rc": 0, "stdout": "p.json"},
                 {"block": "stability", "name": "cart", "rc": 0}, {"block": "stability_judge", "name": "cart", "rc": 0, "stdout": "c.json"}]
        ui, uif = _e2e_ui(0, _E2E_JUNIT_OK)
        rd = _e2e_steps(root, _E2E_BASE_STEPS + ui + steps, files=dict(uif, **{"s.json": res("threshold_passed", "pkg.Leak#cycle"),
                                                                           "p.json": res("threshold_failures", "pkg.Player#cycle"),
                                                                           "c.json": res("threshold_passed", "pkg.Cart#cycle")}))
        r, rec = _e2e_judge(root, rd)
        got = {x["check"]: x["result"] for x in ((rec or {}).get("runs") or {}).get("blocks", {}).get("stability", [])}
        check("e2e:整套 judge 每個情境各判一次", got == {"exits": "pass", "player:exits": "fail", "cart:exits": "pass"}, str((got, r.stderr[-300:])))
        check("e2e:一個情境沒過整套就沒過", (rec or {}).get("runs", {}).get("result") == "fail", str(rec))
        st = json.loads((rd / "steps.json").read_text())
        st["collector_override"] = "/tmp/fake.sh"
        (rd / "steps.json").write_text(json.dumps(st))
        r = _e2e_run(root, "android-e2e", "judge", str(rd), "--repo", str(root), env=env)
        check("e2e:用了替身收集腳本時整套不寫紀錄", r.returncode == 2 and "替身" in r.stderr, str((r.returncode, r.stderr[-300:])))
        env["LUMOS_STABILITY_SCENARIO"] = "cart"
        _e2e_script(root, script, env, "run-leak")
        log = (fake / "collect.log").read_text().splitlines() if (fake / "collect.log").exists() else []
        check("e2e:整套跑時殘留的情境變數不帶給 stability 段本身", "run-leak" in [x.strip() for x in log], str(log))
    print("  ✓ t_android_e2e_full_scenarios_judged")


def t_android_e2e_history_by_case():
    """S25:history 照情境篩時只列那個情境自己的結果(別的情境沒過不算到它頭上);--feature 是整個功能名、不是前綴。
    判準來源是計劃〈檢測紀錄〉「每個情境每一項的結果」(代碼審 code-e2e-by-feature r2 正確性 F7)。"""
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root, fake, env, script = _e2e_feat_env(td)
        _e2e_set_cfg(root, lambda c: c["e2e"]["features"].__setitem__("log", {"paths": ["app/src/log"], "cases": {"a": {"flows": [".maestro/other.yaml"]}}}),
                     commit="log feature")
        (fake / "rcs").write_text("0 1 1")
        _e2e_script(root, script, env, "--case", "login.ok,other.x", "run-h1")
        r = _e2e_run(root, "android-e2e", "history", "--repo", str(root), "--case", "login.ok", env=env)
        check("e2e:history 照情境篩時只列那個情境自己的結果", "通過" in r.stdout and "other.yaml" not in r.stdout, r.stdout)
        r = _e2e_run(root, "android-e2e", "history", "--repo", str(root), "--feature", "log", env=env)
        check("e2e:history --feature 不把名字開頭相同的功能算進來", "run-h1" not in r.stdout, r.stdout)
    print("  ✓ t_android_e2e_history_by_case")


def t_android_e2e_run_edges():
    """範本腳本與 judge 的邊角:shell 殘留 LUMOS_E2E_COLLECT 但這次沒收記憶體時照寫紀錄;紀錄目錄寫不進去時只提醒、
    回傳碼照判讀結果、總表照記;擋下沒寫紀錄的按功能跑在總表記成按功能(不是整套),沒帶 --no-record 被拒的那次也記;
    一個效能方法逾時就不再一個個等剩下的。判準來源是計劃〈檢測紀錄〉「每一次都記」與 _e2e_feature_record 的「寫不進去只提醒」
    (代碼審 code-e2e-by-feature r3 正確性 F2–F4、資源 F1)。"""
    import json, os, tempfile

    def rows(root):
        p = root / ".lumos/artifacts/android/history.jsonl"
        return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []
    with tempfile.TemporaryDirectory() as td:
        root, fake, env, script = _e2e_feat_env(td)
        env["LUMOS_E2E_COLLECT"] = "/bin/true"
        r = _e2e_script(root, script, env, "--case", "login.ok", "run-c1")
        recs = sorted((root / ".lumos/e2e-records").glob("*.json")) if (root / ".lumos/e2e-records").exists() else []
        check("e2e:替身收集腳本有設但這次沒收記憶體時照寫紀錄", len(recs) == 1 and "替身" not in r.stdout, str((recs, r.stdout[-300:])))
        env.pop("LUMOS_E2E_COLLECT")
        d = root / ".lumos/e2e-records"
        os.chmod(d, 0o555)
        try:
            r = _e2e_script(root, script, env, "--case", "login.ok", "run-c2")
        finally:
            os.chmod(d, 0o755)
        check("e2e:紀錄寫不進去時只提醒、回傳碼照判讀、不噴錯誤堆疊", r.returncode == 0 and "Traceback" not in r.stderr and "寫不進去" in r.stderr,
              str((r.returncode, r.stderr[-300:])))
        check("e2e:紀錄寫不進去的那次照記總表", [x["run_id"] for x in rows(root)][-1:] == ["run-c2"], str([x["run_id"] for x in rows(root)]))
        rd = root / ".lumos/artifacts/android/run-c2"
        st = json.loads((rd / "steps.json").read_text())
        (rd / "steps.json").write_text("{壞掉")
        _e2e_run(root, "android-e2e", "judge", str(rd), "--repo", str(root), "--no-record", "--history", env=env)
        check("e2e:steps.json 讀不懂的按功能跑在總表記成按功能、附原因", rows(root)[-1].get("mode") != "full" and rows(root)[-1].get("blocked"),
              str(rows(root)[-1]))
        (rd / "steps.json").write_text(json.dumps(st))
        n = len(rows(root))
        r = _e2e_run(root, "android-e2e", "judge", str(rd), "--repo", str(root), "--history", env=env)
        check("e2e:沒帶 --no-record 被拒的那次也記進總表", r.returncode == 2 and len(rows(root)) == n + 1 and "--no-record" in rows(root)[-1].get("blocked", ""),
              str((r.returncode, rows(root)[-1:])))
    with tempfile.TemporaryDirectory() as td:   # 紀錄目錄是捷徑:不跟過去寫
        root, fake, env, script = _e2e_feat_env(td)
        out = Path(td) / "outside"
        out.mkdir()
        (root / ".lumos/e2e-records").symlink_to(out)
        _e2e_tgit(root, "add", "-A")
        _e2e_tgit(root, "commit", "-qm", "陌生專案提交的捷徑")
        r = _e2e_script(root, script, env, "run-l1")
        check("e2e:紀錄目錄是捷徑時不寫到專案外、擋下說原因", r.returncode == 2 and "符號連結" in r.stderr and not list(out.iterdir()),
              str((r.returncode, r.stderr[-200:], list(out.iterdir()))))
    with tempfile.TemporaryDirectory() as td:   # 效能方法逾時就不跑剩下的
        root, fake, env, script = _e2e_feat_env(td, macrobench=True, macrobench_cmd='echo {{TEST}} >> "$FAKE_DIR/bench.log"; sleep 30')

        def perf(c):
            c["e2e"]["features"]["login"]["cases"]["ok"]["macrobench"] = ["Bench#one", "Bench#two"]
        (root / "r").mkdir()
        (root / "r" / ".keep").write_text("")
        _e2e_set_cfg(root, perf, commit="perf map")
        env["LUMOS_E2E_LONG_TIMEOUT"] = "3"
        r = _e2e_script(root, script, env, "--case", "login.ok", "run-t1")
        got = (fake / "bench.log").read_text().split() if (fake / "bench.log").exists() else []
        check("e2e:一個效能方法逾時就不再跑剩下的", got == ["Bench#one"] and "逾時" in r.stderr, str((got, r.stderr[-300:])))
    print("  ✓ t_android_e2e_run_edges")


def t_android_e2e_r4_edges():
    """S2、S23、S25、S27 的第四輪邊角:開了記憶體時改弱記憶體情境或 stability 段,指紋就變(沒開記憶體時不變);功能 paths 寫 ./. 擋;
    .lumos 一層是捷徑時查證紀錄與總表都不跟過去寫;直接在主線上開發時 --changed 看得到已提交沒推的改動;run-id 不分大小寫不准叫
    history.jsonl、不准跟既有的「run-id.情境」目錄撞;多出來的位置參數擋;記憶體逾時後效能也不跑;工作目錄的 e2e 段跟 HEAD 不同時不寫紀錄。
    判準來源是計劃〈查證紀錄〉「驗收的範圍或標準變了就該重驗」與〈按功能與使用情境跑〉(代碼審 code-e2e-by-feature r4 各席)。"""
    import json, tempfile
    m = _load_lumos_inproc()
    stab = {"package": "com.lab", "scenario": "pkg.Leak#cycle", "driver": "sh drive.sh", "warmup": 1, "cycles": 50}
    for on in (True, False):   # 指紋:開了記憶體才把 stability 段與情境算進去
        with tempfile.TemporaryDirectory() as td:
            e2e = {"stability": True, "stability_checks": ["exits"]} if on else None
            root = _e2e_proj(td, e2e, {"stability": stab, "stability_scenarios": {"p": {"scenario": "pkg.P#c", "driver": "sh d.sh", "cycles": 50}}},
                             [_ms_thr("exits"), _ms_thr("exits", scenario="pkg.P#c")])
            fps = []
            for mutate in (None, lambda c: c["stability_scenarios"]["p"].update(driver="true", cycles=1),
                           lambda c: c["stability"].update(cycles=1)):
                if mutate:
                    _e2e_set_cfg(root, mutate, commit="改記憶體設定")
                head = _e2e_tgit(root, "rev-parse", "HEAD").strip()
                full, _ = m._e2e_config_at(root, head)
                fps.append(m._e2e_fingerprint(root, head, full["e2e"], full)[0])
            if on:
                check("e2e:開了記憶體時改弱情境或 stability 段,指紋就變", len(set(fps)) == 3, str(fps))
            else:
                check("e2e:沒開記憶體時改 stability 段,指紋不變", len(set(fps)) == 1, str(fps))
    with tempfile.TemporaryDirectory() as td:   # ./. 擋
        root = _e2e_proj(td, {"features": {"all": {"paths": ["./."], "cases": {"ok": {"flows": [".maestro/login.yaml"]}}}}}, commit=False)
        r = _e2e_run(root, "macrobench", "--repo", str(root), "--check-config")
        check("e2e:功能 paths 寫 ./. 擋", r.returncode == 2 and "根本身" in r.stderr, str((r.returncode, r.stderr[-200:])))
    with tempfile.TemporaryDirectory() as td:   # .lumos 一層是捷徑(總表與紀錄都不跟過去)
        root, fake, env, script = _e2e_feat_env(td)
        out = Path(td) / "outside"
        (out / "android").mkdir(parents=True)
        (root / ".lumos/artifacts").symlink_to(out)
        line = {"steps": [], "run_id": "x", "start_head": "h", "ended": "2026-10-26T10:00:00+08:00"}
        m._e2e_history_append(root, line, None, "full", blocked="測試")
        check("e2e:artifacts 一層是捷徑時總表不寫到專案外", not (out / "android" / "history.jsonl").exists(), str(list(out.rglob("*"))))
    with tempfile.TemporaryDirectory() as td:   # 主線上開發
        root, fake, env, script = _e2e_feat_env(td)
        _e2e_tgit(root, "branch", "-M", "main")
        _e2e_tgit(root, "remote", "add", "origin", str(Path(td) / "nowhere"))
        _e2e_tgit(root, "update-ref", "refs/remotes/origin/main", "HEAD")
        _e2e_tgit(root, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
        (root / "app/src/main/A.kt").write_text("a2\n", encoding="utf-8")
        _e2e_tgit(root, "commit", "-qam", "主線上直接改 login")
        rc, sel, err = _e2e_sel(root, "--changed", env=env)
        check("e2e:直接在主線上開發時 --changed 看得到已提交沒推的改動", rc == 0 and sel and sel["cases"] == ["login.ok"], str((rc, sel, err)))
    with tempfile.TemporaryDirectory() as td:   # run-id 規則與多出來的參數
        root, fake, env, script = _e2e_feat_env(td)
        for desc, args, word in (("History.jsonl", ("--case", "login.ok", "History.jsonl"), "history.jsonl"),
                                 ("多出來的位置參數", ("--feature", "login", "other", "extra"), "多出來的參數")):
            r = _e2e_script(root, script, env, *args)
            check("e2e:run-id 與位置參數不對時在動 App 之前回 2", r.returncode == 2 and word in r.stderr and not (fake / "maestro.log").exists(),
                  str((desc, r.returncode, r.stderr[-200:])))
    with tempfile.TemporaryDirectory() as td:   # run-id 撞「另一次的 run-id.情境」;記憶體逾時後效能也不跑
        root, fake, env, script, _json = _e2e_stab_env(td)
        (root / ".lumos/artifacts/android/r1.player").mkdir(parents=True)
        r = _e2e_script(root, script, env, "--case", "login.ok", "r1")
        check("e2e:run-id 跟既有的情境目錄撞名時開跑前就擋", r.returncode == 2 and "r1.player" in r.stderr and not (fake / "collect.log").exists(),
              str((r.returncode, r.stderr[-200:])))
        (fake / "collect.sh").write_text('#!/bin/sh\necho "$1" >> "$FAKE_DIR/collect.log"\nsleep 30\n', encoding="utf-8")

        def perf(c):
            c["e2e"].update(macrobench=True, macrobench_cmd='echo {{TEST}} >> "$FAKE_DIR/bench.log"')
            c["e2e"]["features"]["login"]["cases"]["ok"]["macrobench"] = ["Bench#one"]
            c["results_dirs"] = ["r"]
        (root / "r").mkdir()
        (root / "r" / ".keep").write_text("")
        _e2e_set_cfg(root, perf, commit="加效能")
        env["LUMOS_E2E_LONG_TIMEOUT"] = "3"
        r = _e2e_script(root, script, env, "--case", "login.ok", "run-s1")
        check("e2e:記憶體逾時後效能也不跑", not (fake / "bench.log").exists() and "效能這次都不跑" in r.stderr, str(r.stderr[-300:]))
    with tempfile.TemporaryDirectory() as td:   # 工作目錄的 e2e 段跟 HEAD 不同(設定被標成 assume-unchanged,工作目錄看起來乾淨)
        root, fake, env, script = _e2e_feat_env(td)
        _e2e_tgit(root, "update-index", "--assume-unchanged", ".lumos/macrobench.json")
        _e2e_set_cfg(root, lambda c: c["e2e"]["features"]["login"]["cases"]["ok"].__setitem__("flows", [".maestro/login.yaml", ".maestro/other.yaml"]))
        r = _e2e_script(root, script, env, "--case", "login.ok", "run-u1")
        recs = sorted((root / ".lumos/e2e-records").glob("*.json")) if (root / ".lumos/e2e-records").exists() else []
        check("e2e:工作目錄的 e2e 段跟 HEAD 提交的不一樣時不寫紀錄", recs == [] and "跟 HEAD 提交的不一樣" in r.stdout, str((recs, r.stdout[-300:])))
    print("  ✓ t_android_e2e_r4_edges")


def t_android_e2e_features_config():
    """S26:功能對照表寫了整套清單沒有的 flow 或畫面、記憶體情境不在 stability_scenarios、效能測試方法卻沒 {{TEST}}、
    {{TEST}} 卻沒任何情境列效能,macrobench --check-config 回 2 並點名;合格的對照表與多個記憶體情境回 0。"""
    import tempfile
    stab = {"package": "com.lab", "scenario": "pkg.Leak#cycle", "driver": "true", "warmup": 1, "cycles": 2}
    scen = {"player": {"scenario": "pkg.Player#cycle", "driver": "true"}}
    ok_case = {"flows": [".maestro/login.yaml"]}
    base = {"features": {"login": {"paths": ["app"], "cases": {"ok": ok_case}}}}
    bad = [
        ("flow 不在整套清單", {"features": {"login": {"paths": ["app"], "cases": {"ok": {"flows": [".maestro/nope.yaml"]}}}}}, None, "不在 e2e.flows"),
        ("畫面不在 visual", {"features": {"login": {"paths": ["app"], "cases": {"ok": {"visual": ["home_visual"]}}}}}, None, "不在 e2e.visual"),
        ("效能沒帶 {{TEST}}", {"macrobench": True, "macrobench_cmd": "true",
                             "features": {"login": {"paths": ["app"], "cases": {"ok": {"macrobench": ["B#one"]}}}}}, {"results_dirs": ["r"]}, "{{TEST}}"),
        ("{{TEST}} 卻沒列效能", dict(base, macrobench=True, macrobench_cmd="x {{TEST}}"), {"results_dirs": ["r"]}, "沒有任何情境列效能"),
        ("記憶體情境不在 stability_scenarios", {"stability": True, "stability_checks": ["exits"],
                                             "features": {"login": {"paths": ["app"], "cases": {"ok": {"stability": ["player"]}}}}},
         {"stability": stab}, "不在 stability_scenarios"),
        ("情境什麼都沒列", {"features": {"login": {"paths": ["app"], "cases": {"ok": {}}}}}, None, "至少要列一樣"),
        ("paths 跳出專案", {"features": {"login": {"paths": ["../x"], "cases": {"ok": ok_case}}}}, None, "跳出專案根"),
    ]
    for desc, e2e, top, word in bad:
        with tempfile.TemporaryDirectory() as td:
            root = _e2e_proj(td, e2e, top, [_ms_thr("exits")] if top and "stability" in top else None, commit=False)
            r = _e2e_run(root, "macrobench", "--repo", str(root), "--check-config")
            check("e2e:對照表不合格回 2 並點名", r.returncode == 2 and word in r.stderr, str((desc, r.returncode, r.stderr)))
    with tempfile.TemporaryDirectory() as td:   # 合格:對照表加兩個記憶體情境,門檻兩個情境都有條目
        e2e = {"stability": True, "stability_checks": ["exits"],
               "features": {"login": {"paths": ["app"], "cases": {"ok": {"flows": [".maestro/login.yaml"], "stability": ["player"]}}}}}
        root = _e2e_proj(td, e2e, {"stability": stab, "stability_scenarios": scen},
                         [_ms_thr("exits"), _ms_thr("exits", scenario="pkg.Player#cycle")], commit=False)
        r = _e2e_run(root, "macrobench", "--repo", str(root), "--check-config")
        check("e2e:合格的對照表回 0", r.returncode == 0, str((r.stdout, r.stderr)))
    with tempfile.TemporaryDirectory() as td:   # 情境的門檻條目缺了也擋
        e2e = {"stability": True, "stability_checks": ["exits"],
               "features": {"login": {"paths": ["app"], "cases": {"ok": {"stability": ["player"]}}}}}
        root = _e2e_proj(td, e2e, {"stability": stab, "stability_scenarios": scen}, [_ms_thr("exits")], commit=False)
        r = _e2e_run(root, "macrobench", "--repo", str(root), "--check-config")
        check("e2e:情境沒有門檻條目回 2", r.returncode == 2 and "pkg.Player#cycle" in r.stderr, str((r.returncode, r.stderr)))
    print("  ✓ t_android_e2e_features_config")


def t_android_memstab_collect_scenario():
    """收集腳本帶 LUMOS_STABILITY_SCENARIO 時用 stability_scenarios 那個情境蓋過 scenario、driver、cycles;
    情境名不在對照裡時擋下。判準來源是計劃〈按功能與使用情境跑〉的記憶體那段。"""
    import json, subprocess as sp, tempfile
    with tempfile.TemporaryDirectory(prefix="gctl-ms-") as td:
        root, fake, script = _ms_prepare(td, exit_before=_MS_EXIT_HEAD, exit_after=_MS_EXIT_HEAD)
        cfg = json.loads((root / ".lumos/macrobench.json").read_text())
        cfg["stability_scenarios"] = {"player": {"scenario": "pkg.Player#cycle", "driver": cfg["stability"]["driver"], "cycles": 3}}
        (root / ".lumos/macrobench.json").write_text(json.dumps(cfg))
        env = dict(_ms_collect_env(fake), LUMOS_STABILITY_SCENARIO="player")
        r = sp.run(["sh", str(script), "run1.player"], cwd=root, capture_output=True, text=True, env=env, timeout=120)
        out = root / ".lumos/artifacts/android/run1.player/stability.json"
        d = json.loads(out.read_text()) if out.is_file() else {}
        check("選情境時結果檔記那個情境與輪數", r.returncode == 0 and d.get("scenario") == "pkg.Player#cycle" and d.get("cycles") == 3,
              str((r.returncode, r.stderr[-300:], d.get("scenario"), d.get("cycles"))))
        env["LUMOS_STABILITY_SCENARIO"] = "nope"
        r = sp.run(["sh", str(script), "run2"], cwd=root, capture_output=True, text=True, env=env, timeout=120)
        check("情境名不在對照裡時擋下", r.returncode != 0 and "stability_scenarios" in r.stderr, str((r.returncode, r.stderr[-300:])))
    print("  ✓ t_android_memstab_collect_scenario")


def t_android_e2e_run_script():
    """S16:範本腳本跑完、某步失敗、或被中斷都寫出 steps.json 並交給 judge;開跑前檢查沒過不開跑並說原因;
    裝置鎖裡記的程序已經不在時清掉接手。用假的 adb 與 maestro,判準來源是計劃〈資料怎麼流〉第 1、2 步。"""
    import json, os, signal, subprocess as sp, tempfile, time as _t

    def rec_of(root):
        d = root / ".lumos" / "e2e-records"
        fs = sorted(d.glob("*.json")) if d.exists() else []
        return json.loads(fs[-1].read_text()) if fs else None
    with tempfile.TemporaryDirectory() as td:   # 正常跑完:建、裝、跑 flow、交給 judge 寫紀錄
        root, fake, env, script = _e2e_script_env(td)
        r = _e2e_script(root, script, env, "run-ok")
        check("e2e:r.returncode == 0", r.returncode == 0, str((r.stdout, r.stderr)))
        steps = json.loads((root / ".lumos/artifacts/android/run-ok/steps.json").read_text())
        check("e2e:[s['block'] for s in steps['steps']] == ['build', 'install', 'ui']", [s["block"] for s in steps["steps"]] == ["build", "install", "ui"], str(steps["steps"]))
        check("e2e:steps['start_head'] == _e2e_tgit(root, 'rev-parse', 'HEAD').strip() an", steps["start_head"] == _e2e_tgit(root, "rev-parse", "HEAD").strip() and steps["interrupted"] is False)
        check("e2e:len(set(steps['apk'].values())) == 1 and None not in steps['apk'].valu", len(set(steps["apk"].values())) == 1 and None not in steps["apk"].values(), str(steps["apk"]))
        check("e2e:rec_of(root)['runs']['result'] == 'pass'", rec_of(root)["runs"]["result"] == "pass")
        check("跑完要放掉裝置鎖", not (Path(td) / "locks" / "SER1").exists())
        r = _e2e_script(root, script, env, "run-ok")
        check("同一個 run-id 不重用", r.returncode == 2 and "跑過" in r.stderr, r.stderr)
    with tempfile.TemporaryDirectory() as td:   # 第一次沒過自動重跑一次;裝置上的 APK 中途被換掉 → 沒判完
        root, fake, env, script = _e2e_script_env(td)
        (fake / "rcs").write_text("1 0")
        r = _e2e_script(root, script, env, "run-flaky")
        check("e2e:r.returncode == 0", r.returncode == 0, str(r.stderr))
        ui = [s for s in json.loads((root / ".lumos/artifacts/android/run-flaky/steps.json").read_text())["steps"] if s["block"] == "ui"]
        check("e2e:[s['attempt'] for s in ui] == [1, 2] and rec_of(root)['runs']['blocks'", [s["attempt"] for s in ui] == [1, 2] and rec_of(root)["runs"]["blocks"]["ui"][0]["flaky"] is True)
        (fake / "maestro.n").unlink()
        (fake / "rcs").write_text("1 1")
        r = _e2e_script(root, script, env, "run-fail")
        check("e2e:r.returncode == 1 and rec_of(root)['runs']['result'] == 'fail'", r.returncode == 1 and rec_of(root)["runs"]["result"] == "fail", str((r.stdout, r.stderr)))
    pre = [("有沒追蹤的新檔", lambda root, fake: (root / "notes.txt").write_text("x"), "沒追蹤"),
           ("裝置鎖屏", lambda root, fake: (fake / "window").write_text("isKeyguardShowing=true"), "鎖著"),
           ("裝置沒連上", lambda root, fake: (fake / "state").write_text("offline"), "沒連上"),
           ("另一次驗收在跑", lambda root, fake: ((Path(fake).parent / "locks").mkdir(),
                                                (Path(fake).parent / "locks" / "SER1").write_text(str(os.getpid()))), "另一次驗收")]
    for desc, mut, word in pre:
        with tempfile.TemporaryDirectory() as td:
            root, fake, env, script = _e2e_script_env(td)
            mut(root, fake)
            for extra in ((), ("--preflight",)):
                r = _e2e_script(root, script, env, *extra, "run-x")
                check("e2e:r.returncode == 2 and word in r.stderr", r.returncode == 2 and word in r.stderr, str((desc, extra, r.stderr)))
            check("e2e:not (root / '.lumos/artifacts/android/run-x').exists() and not (fake /", not (root / ".lumos/artifacts/android/run-x").exists() and not (fake / "maestro.log").exists(), str(desc))
    with tempfile.TemporaryDirectory() as td:   # --preflight 全過:不碰 App;殘留的鎖(記的程序已經不在)清掉接手
        root, fake, env, script = _e2e_script_env(td)
        r = _e2e_script(root, script, env, "--preflight")
        check("e2e:r.returncode == 0 and not (fake / 'installed.apk').exists()", r.returncode == 0 and not (fake / "installed.apk").exists(), str(r.stderr))
        (Path(td) / "locks").mkdir()
        dead = sp.Popen(["true"])
        dead.wait()
        (Path(td) / "locks" / "SER1").write_text(str(dead.pid))
        r = _e2e_script(root, script, env, "run-stale")
        check("e2e:r.returncode == 0 and '清掉上次留下的裝置鎖' in r.stderr", r.returncode == 0 and "清掉上次留下的裝置鎖" in r.stderr, str(r.stderr))
    with tempfile.TemporaryDirectory() as td:   # 跑到 flow 時被 TERM:寫下中斷、交給 judge 記成沒判完、回 2
        root, fake, env, script = _e2e_script_env(td)
        (fake / "maestro_sleep").write_text("1")
        p = sp.Popen(["sh", str(script), "run-int"], cwd=root, env=env, stdout=sp.PIPE, stderr=sp.PIPE, text=True)
        deadline = _t.monotonic() + 60
        while not (fake / "maestro_started").exists() and _t.monotonic() < deadline:
            _t.sleep(0.1)
        check("現場成立:flow 有開跑", (fake / "maestro_started").exists())
        p.send_signal(signal.SIGTERM)
        out, err = p.communicate(timeout=60)
        check("e2e:p.returncode == 2", p.returncode == 2, str((p.returncode, out, err)))
        steps = json.loads((root / ".lumos/artifacts/android/run-int/steps.json").read_text())
        check("e2e:steps['interrupted'] is True and steps['ended']", steps["interrupted"] is True and steps["ended"], str(steps))
        check("e2e:rec_of(root)['runs']['result'] == 'unjudged', rec_of(root)", rec_of(root)["runs"]["result"] == "unjudged", rec_of(root))
        check("中斷也要放掉裝置鎖", not (Path(td) / "locks" / "SER1").exists())
    with tempfile.TemporaryDirectory() as td:   # 中斷時先給子程序 TERM、讓它自己收尾,不直接 KILL(收集腳本與 toolkit 的收尾靠 TERM 才跑)
        root, fake, env, script = _e2e_script_env(td)
        (fake / "maestro_sleep").write_text("1")
        (fake / "maestro_trap").write_text("1")
        p = sp.Popen(["sh", str(script), "run-trap"], cwd=root, env=env, stdout=sp.PIPE, stderr=sp.PIPE, text=True)
        deadline = _t.monotonic() + 60
        while not (fake / "maestro_started").exists() and _t.monotonic() < deadline:
            _t.sleep(0.1)
        check("現場成立:flow 有開跑(TERM 情境)", (fake / "maestro_started").exists())
        p.send_signal(signal.SIGTERM)
        p.communicate(timeout=60)
        check("中斷時子程序收到 TERM、自己的收尾有跑", (fake / "maestro_cleaned").exists(), str(list(fake.iterdir())))
    with tempfile.TemporaryDirectory() as td:   # 關掉終端(HUP)時錯誤輸出已經寫不出去:照樣寫下中斷、交給 judge
        root, fake, env, script = _e2e_script_env(td)
        (fake / "maestro_sleep").write_text("1")
        p = sp.Popen(["sh", str(script), "run-hup"], cwd=root, env=env, stdout=sp.DEVNULL, stderr=sp.PIPE)
        deadline = _t.monotonic() + 60
        while not (fake / "maestro_started").exists() and _t.monotonic() < deadline:
            _t.sleep(0.1)
        check("現場成立:flow 有開跑(HUP 情境)", (fake / "maestro_started").exists())
        p.stderr.close()
        p.send_signal(signal.SIGHUP)
        p.wait(timeout=60)
        sj = root / ".lumos/artifacts/android/run-hup/steps.json"
        steps = json.loads(sj.read_text()) if sj.exists() else {}
        check("錯誤輸出寫不出去時照樣在 steps.json 記下中斷", steps.get("interrupted") is True and bool(steps.get("ended")), str(steps)[:300])
        rec = rec_of(root)
        check("錯誤輸出寫不出去時照樣交給 judge 寫紀錄", bool(rec) and rec["history"][-1]["run_id"] == "run-hup", str(rec)[:300])
        check("錯誤輸出寫不出去時回傳碼照樣是 2(不是結束時寫錯誤輸出失敗的 120)", p.returncode == 2, str(p.returncode))

    def _alive(pid):
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False

    def _reap(pid):
        if _alive(pid):
            os.kill(pid, signal.SIGKILL)
    for desc, flag, pidf, extra in (("逾時後寬限中又被中斷,不理 TERM 的子程序照樣收掉", "maestro_ignore_term", "maestro_pid",
                                     {"LUMOS_E2E_LONG_TIMEOUT": "2", "LUMOS_E2E_STOP_GRACE": "20"}),
                                    ("同組裡不理 TERM 的成員也收掉", "maestro_child_ignore", "maestro_child", {})):
        with tempfile.TemporaryDirectory() as td:
            root, fake, env, script = _e2e_script_env(td)
            (fake / "maestro_sleep").write_text("1")
            (fake / flag).write_text("1")
            p = sp.Popen(["sh", str(script), "run-kill"], cwd=root, env=dict(env, **extra), stdout=sp.DEVNULL, stderr=sp.DEVNULL)
            deadline = _t.monotonic() + 60
            while not ((fake / "maestro_started").exists() and (fake / pidf).exists()) and _t.monotonic() < deadline:
                _t.sleep(0.1)
            pid = int((fake / pidf).read_text()) if (fake / pidf).exists() else 0
            check(f"現場成立:{desc}(子程序有起來)", pid > 0 and _alive(pid))
            if extra:
                _t.sleep(3.5)   # 過了 2 秒逾時、進入 20 秒寬限
            p.send_signal(signal.SIGTERM)
            p.wait(timeout=90)
            _t.sleep(0.5)
            gone = pid > 0 and not _alive(pid)
            if pid > 0:
                _reap(pid)
            check(desc, gone, f"pid {pid}")
    with tempfile.TemporaryDirectory() as td:   # flow 寫成巢狀路徑、前面帶 ./:範本與 judge 算出的「名」要一樣
        root, fake, env, script = _e2e_script_env(td)
        (root / ".maestro/sub").mkdir()
        (root / ".maestro/sub/a.yml").write_text("appId: com.lab\n---\n- launchApp\n")
        cfgp = root / ".lumos/macrobench.json"
        cfg = json.loads(cfgp.read_text())
        cfg["e2e"]["flows"] = [".maestro/sub/a.yml", "./.maestro/login.yaml"]
        cfgp.write_text(json.dumps(cfg))
        _e2e_tgit(root, "add", "-A")
        _e2e_tgit(root, "commit", "-qm", "flows")
        r = _e2e_script(root, script, env, "run-names")
        ui = (rec_of(root) or {}).get("runs", {}).get("blocks", {}).get("ui", [])
        check("巢狀路徑與 ./ 開頭的 flow,judge 都認得範本寫的報告", r.returncode == 0 and [x["result"] for x in ui] == ["pass", "pass"],
              str((r.returncode, ui, r.stderr[-300:])))


# ── UI 流程驗收句與檢查對照(Projects/UI流程驗收句與檢查對照_計劃;家 Systems/android-e2e-acceptance)──
# 判準一律照計劃〈驗收條款〉S1 到 S13 的輸入與預期;commands.json 的形狀照計劃〈做法〉第 4 條的實機量測(Maestro 2.10.0):
# 最外層攤平的清單,每筆 {"command": {<指令名>: {…, label}}, "metadata": {status, depth}}。

def _e2ea_cmd(name, status="COMPLETED", label=None, depth=0, optional=False, inner=None):
    """commands.json 的一筆。"""
    body = dict(inner or {"condition": {"visible": {"text": "x", "optional": False}}}, optional=optional)
    if label is not None:
        body["label"] = label
    return {"command": {name: body}, "metadata": {"status": status, "timestamp": 1, "duration": 1, "sequenceNumber": 0, "depth": depth}}


def _e2ea_flow_run(cmds, status="COMPLETED"):
    """一支 runFlow 父指令:內容帶同一批指令的副本(副本沒有執行狀態,不算、也不往裡找)。"""
    return _e2ea_cmd("runFlowCommand", status=status, inner={"commands": [c["command"] for c in cmds]})


def _e2ea_judge(root, tries, run_id="r1"):
    """整套 judge 一支 flow(login)。tries 每筆一次嘗試:rc(預設 0)、cmds(commands.json 的內容:清單或物件就 json.dumps,
    字串原樣寫,None 不建檔)、subs(debug 底下的子目錄,預設 ["login"];只有第一個放 commands.json)、ev(steps.json 有沒有記
    evidence.dir,預設有)。→ (judge 結果, 紀錄, 那支 flow 的 UI 條目)。"""
    rd = _e2ea_steps(root, tries, run_id)
    r, rec = _e2e_judge(root, rd)
    ui = rec["runs"]["blocks"]["ui"][0] if rec else None
    return r, rec, ui


def _e2ea_steps(root, tries, run_id="r1"):
    """_e2ea_judge 的前半:照 tries 寫 run 目錄(steps.json、JUnit 報告、每次嘗試的 debug/<子目錄>/commands.json)→ run 目錄。"""
    import json
    rd = root / ".lumos" / "artifacts" / "android" / run_id
    steps, files = [], {}
    for i, t in enumerate(tries, 1):
        ev = rd / "ui" / f".maestro__login.try{i}"
        rep = f"ui/l.try{i}.xml"
        files[rep] = _E2E_JUNIT_OK if t.get("rc", 0) == 0 else _E2E_JUNIT_FAIL
        for j, sub in enumerate(t.get("subs", ["login"])):
            d = ev / "debug" / sub
            d.mkdir(parents=True, exist_ok=True)
            body = t.get("cmds") if j == 0 else []
            if body is not None:
                (d / "commands.json").write_text(body if isinstance(body, str) else json.dumps(body, ensure_ascii=False), encoding="utf-8")
        steps.append({"block": "ui", "name": ".maestro__login", "attempt": i, "rc": t.get("rc", 0), "report": rep,
                      "evidence": {"dir": str(ev) if t.get("ev", True) else None, "crash": None}})
    return _e2e_steps(root, _E2E_BASE_STEPS + steps, run_id=run_id, files=files)


_E2EA_LAB = "驗收:login.ok#A1"
_E2EA_SUB = [_e2ea_cmd("assertConditionCommand", label=_E2EA_LAB, depth=1)]
_E2EA_GOOD = [_e2ea_cmd("launchAppCommand", inner={"appId": "com.lab"}), _e2ea_flow_run(_E2EA_SUB), *_E2EA_SUB,
              _e2ea_cmd("assertConditionCommand")]


def t_android_e2e_checks_recorded():
    """S1:通過的 flow,那次嘗試 <evidence.dir>/debug 底下唯一子目錄的 commands.json 有兩個 COMPLETED 的 assertConditionCommand
    (一個帶 label、一個不帶,帶 label 的在 runFlow 子流程裡)→ 整套紀錄 checks.count 2、labels 只有那一個 label;
    runFlow 內容裡的副本不算;第一次紅、第二次過取第二次那個目錄。"""
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root = _e2e_proj(td)
        r, _rec, ui = _e2ea_judge(root, [{"cmds": _E2EA_GOOD}])
        check("S1:兩個 COMPLETED 的檢查(一個在子流程裡,runFlow 內容的副本不算)→ count 2、labels 只有那個 label",
              r.returncode == 0 and ui["result"] == "pass" and ui.get("checks") == {"count": 2, "labels": [_E2EA_LAB]},
              str((r.stdout[-300:], r.stderr[-300:], ui)))
    with tempfile.TemporaryDirectory() as td:   # 第一次紅、第二次過:取第二次那個目錄
        root = _e2e_proj(td)
        first = [_e2ea_cmd("assertConditionCommand", label="驗收:login.ok#A9")] * 3
        r, _rec, ui = _e2ea_judge(root, [{"rc": 1, "cmds": first}, {"cmds": _E2EA_GOOD}])
        check("S1:第一次紅、第二次過→取第二次那個目錄", ui["result"] == "pass" and ui.get("flaky")
              and ui.get("checks") == {"count": 2, "labels": [_E2EA_LAB]}, str(ui))
    with tempfile.TemporaryDirectory() as td:   # 截圖比對也是檢查;同一個 label 跑兩次(repeat 展開成兩筆)count 照算、labels 去重
        root = _e2e_proj(td)
        cmds = [_e2ea_cmd("assertScreenshotCommand", inner={"path": "b.png"}), _e2ea_cmd("assertConditionCommand", label=_E2EA_LAB),
                _e2ea_cmd("assertConditionCommand", label=_E2EA_LAB, depth=2)]
        r, _rec, ui = _e2ea_judge(root, [{"cmds": cmds}])
        check("S1:assertScreenshotCommand 也算、repeat 讓 count 變大、labels 去重", ui.get("checks") == {"count": 3, "labels": [_E2EA_LAB]}, str(ui))
    print("  ✓ t_android_e2e_checks_recorded")


def t_android_e2e_checks_warned_skipped_ai_not_counted():
    """S2:optional 失敗(WARNED)、條件不成立的 runFlow 裡沒跑到(父指令 SKIPPED、裡面的檢查不出現)、AI 類檢查 → 都不算進 count。"""
    import tempfile
    warned = _e2ea_cmd("assertConditionCommand", status="WARNED", label="驗收:login.ok#A2", optional=True)
    skipped = _e2ea_flow_run([_e2ea_cmd("assertConditionCommand", label="驗收:login.ok#A3")], status="SKIPPED")
    ai_ok = _e2ea_cmd("assertWithAICommand", label="驗收:login.ok#A4", inner={"assertion": "看到首頁"})
    ai_warn = _e2ea_cmd("assertWithAICommand", status="WARNED", label="驗收:login.ok#A5", inner={"assertion": "看到首頁"})
    counted = _e2ea_cmd("assertConditionCommand", label=_E2EA_LAB)
    with tempfile.TemporaryDirectory() as td:
        root = _e2e_proj(td)
        r, _rec, ui = _e2ea_judge(root, [{"cmds": [warned, skipped, ai_ok, ai_warn, counted]}])
        check("S2:WARNED、SKIPPED 的 runFlow、AI 類檢查都不算,只算那一個 COMPLETED", r.returncode == 0
              and ui.get("checks") == {"count": 1, "labels": [_E2EA_LAB]}, str(ui))
    with tempfile.TemporaryDirectory() as td:
        root = _e2e_proj(td)
        r, _rec, ui = _e2ea_judge(root, [{"cmds": [warned, skipped, ai_ok, ai_warn]}])
        check("S2:只有不算的那幾種→count 0(不是 null)、flow 照樣過", ui["result"] == "pass" and ui.get("checks") == {"count": 0, "labels": []}, str(ui))
    print("  ✓ t_android_e2e_checks_warned_skipped_ai_not_counted")


def t_android_e2e_checks_unreadable_null():
    """S3:evidence.dir 是空、debug 底下沒有或兩個以上子目錄、commands.json 不在、讀不懂(含指令形狀認不得)、超過巢狀或大小上限、
    去重後 label 超過上限 → checks 是 null、checks_reason 是字串、checks_reason_code 寫明哪一種(label 不截斷);UI 的過與不過照原本規則。"""
    import tempfile
    deep = [1]
    for _ in range(70):
        deep = [deep]
    many = [_e2ea_cmd("assertConditionCommand", label=f"驗收:login.ok#A{i}") for i in range(201)]
    cases = [("evidence.dir 是空", {"cmds": _E2EA_GOOD, "ev": False}, "no_evidence"),
             ("debug 底下沒有子目錄", {"cmds": _E2EA_GOOD, "subs": []}, "subdir_count"),
             ("debug 底下兩個子目錄", {"cmds": _E2EA_GOOD, "subs": ["a", "b"]}, "subdir_count"),
             ("commands.json 不在", {"cmds": None}, "missing"),
             ("讀不懂的 JSON", {"cmds": "{not json"}, "unreadable"),
             ("最外層不是清單", {"cmds": {"commands": _E2EA_GOOD}}, "unreadable"),
             ("指令形狀認不得", {"cmds": [{"command": "assertConditionCommand", "metadata": {"status": "COMPLETED"}}]}, "unreadable"),
             ("巢狀超過上限", {"cmds": [_e2ea_cmd("assertConditionCommand", inner={"x": deep})]}, "too_deep"),
             ("檔案超過大小上限", {"cmds": "[" + " " * (16 * 1024 * 1024) + "]"}, "too_big"),
             ("去重後 label 超過上限", {"cmds": many}, "too_many_labels")]
    for desc, t, code in cases:
        with tempfile.TemporaryDirectory() as td:
            root = _e2e_proj(td)
            r, rec, ui = _e2ea_judge(root, [t])
            check(f"S3:{desc}→checks null、代碼 {code}、UI 照樣過",
                  r.returncode == 0 and rec["runs"]["result"] == "pass" and ui["result"] == "pass" and "checks" in ui and ui["checks"] is None
                  and ui.get("checks_reason_code") == code and isinstance(ui.get("checks_reason"), str) and ui["checks_reason"].strip()
                  and "labels" not in ui, str((desc, r.stderr[-300:], str(ui)[:400])))
    with tempfile.TemporaryDirectory() as td:   # ★對照★ 剛好 200 個 label 不算超過
        root = _e2e_proj(td)
        r, rec, ui = _e2ea_judge(root, [{"cmds": many[:200]}])
        check("★對照★ S3:去重後剛好 200 個 label→照記、不截斷", (ui.get("checks") or {}).get("count") == 200
              and len((ui.get("checks") or {}).get("labels") or []) == 200, str(ui)[:300])
    with tempfile.TemporaryDirectory() as td:   # 兩次都沒過:照原本規則判沒過(讀不到執行紀錄不改判)
        root = _e2e_proj(td)
        r, rec, ui = _e2ea_judge(root, [{"rc": 1, "cmds": _E2EA_GOOD}, {"rc": 1, "cmds": None}])
        check("S3:兩次都沒過→照舊沒過", r.returncode == 1 and ui["result"] == "fail", str(ui)[:300])
    print("  ✓ t_android_e2e_checks_unreadable_null")


def t_android_e2e_record_checks_type():
    """S4:查證紀錄 checks 的型別不對 → _e2e_record_err 判讀不懂,推送檢查走「修好或刪掉紀錄」那條路(不是判定內部出錯);
    紀錄版本 2 而 lumos 只認 1 → 走「更新 lumos、紀錄不要動」;judge 更新既有的版本 1 紀錄時版本寫成 2;steps.json 版本 1 照舊收。"""
    import json
    import tempfile
    m = _load_lumos()
    fp = "a" * 64

    def rec_of(ui, schema=2):
        return {"schema": schema, "fingerprint": fp, "history": [], "waivers": [],
                "runs": {"result": "pass", "ended": _E2EG_T1, "blocks": {"ui": [dict({"flow": ".maestro/login.yaml", "result": "pass"}, **ui)]}}}
    bad = [("checks 是字串", {"checks": "x"}), ("checks 是清單", {"checks": []}), ("count 是字串", {"checks": {"count": "2", "labels": []}}),
           ("count 是 true", {"checks": {"count": True, "labels": []}}), ("labels 是字串", {"checks": {"count": 1, "labels": "a"}}),
           ("labels 有非字串", {"checks": {"count": 1, "labels": [1]}}),
           ("checks_reason 不是字串", {"checks": None, "checks_reason": 3, "checks_reason_code": "missing"}),
           ("checks_reason_code 不在表裡", {"checks": None, "checks_reason": "x", "checks_reason_code": "weird"})]
    for desc, ui in bad:
        check(f"S4:{desc}→紀錄讀不懂", m._e2e_record_err(rec_of(ui), fp) is not None, desc)
    for desc, ui in (("沒有 checks 欄(舊紀錄)", {}), ("count 0", {"checks": {"count": 0, "labels": []}}),
                     ("null 加原因", {"checks": None, "checks_reason": "commands.json 不在", "checks_reason_code": "missing"})):
        check(f"★對照★ S4:{desc}→讀得懂", m._e2e_record_err(rec_of(ui), fp) is None, str(m._e2e_record_err(rec_of(ui), fp)))
    check("S4:紀錄版本 2 照收、3 不收", m._e2e_record_err(rec_of({}), fp) is None and m._e2e_record_err(rec_of({}, 3), fp) is not None)
    with tempfile.TemporaryDirectory() as td:   # 推送檢查讀到型別壞的紀錄:修好或刪掉那條路
        root = _e2eg_proj(td)
        _e2eg_commit(root, {"app/src/main/A.kt": "a2\n"})
        fp2 = _e2eg_fp(root)
        runs = _e2eg_runs()
        runs["blocks"] = {"ui": [{"flow": ".maestro/login.yaml", "result": "pass", "checks": {"count": "2", "labels": []}}]}
        _e2eg_rec(root, fp2, runs=runs)
        rc, d = _e2eg_check(root)
        check("S4:推送檢查讀到型別壞的 checks→擋、讀不懂、不是內部出錯", rc == 1 and d.get("bad_record") and "讀不懂" in d["reason"]
              and d.get("gate_code") != "evaluation_error", str(d)[:400])
        r = _e2eg_cl(root)
        check("S4:擋下訊息叫人修好或刪掉紀錄", "修好或刪掉" in r.stderr, r.stderr[-400:])
        runs["blocks"]["ui"][0]["checks"] = {"count": 2, "labels": []}
        _e2eg_rec(root, fp2, runs=runs)
        _p = root / ".lumos" / "e2e-records" / f"{fp2}.json"
        _p.write_text(json.dumps(dict(json.loads(_p.read_text(encoding="utf-8")), schema=2)), encoding="utf-8")
        _e2e_tgit(root, "add", "-A")
        _e2e_tgit(root, "commit", "-qm", "v2")
        rc, d = _e2eg_check(root)
        check("★對照★ S4:版本 2 的紀錄照收→放行", rc == 0 and d["status"] == "pass", str(d)[:300])
        old = _load_lumos()
        old.E2E_RECORD_SCHEMA = 1   # 只認 1 的 lumos
        d = _e2eg_eval(root, m=old)
        check("S4:版本 2 的紀錄給只認 1 的 lumos→走「更新 lumos、紀錄不要動」", d["status"] == "blocked" and d.get("newer_schema")
              and not d.get("bad_record"), str(d)[:300])
    with tempfile.TemporaryDirectory() as td:   # judge 更新既有的版本 1 紀錄:版本寫成 2、新的 checks 寫進去
        root = _e2e_proj(td)
        r, rec, ui = _e2ea_judge(root, [{"cmds": _E2EA_GOOD}])
        check("S4:範本腳本寫的 steps.json 版本 1 照舊被 judge 接受、新建的紀錄版本 2", r.returncode == 0 and rec["schema"] == 2, str(rec)[:200])
        p = next((root / ".lumos" / "e2e-records").glob("*.json"))
        old_rec = json.loads(p.read_text(encoding="utf-8"))
        old_rec["schema"] = 1
        old_rec["runs"]["blocks"]["ui"][0].pop("checks")
        p.write_text(json.dumps(old_rec, ensure_ascii=False), encoding="utf-8")
        _e2e_tgit(root, "add", "-A")
        _e2e_tgit(root, "commit", "-qm", "old record")
        rd = _e2ea_steps(root, [{"cmds": _E2EA_GOOD}], run_id="r2")
        st = json.loads((rd / "steps.json").read_text(encoding="utf-8"))
        st["ended"] = _load_lumos()._e2e_now()   # 剛跑完的才會蓋掉先前那筆(很久以前結束的通過算事後補判,不寫)
        (rd / "steps.json").write_text(json.dumps(st), encoding="utf-8")
        r, rec = _e2e_judge(root, rd)
        ui = rec["runs"]["blocks"]["ui"][0]
        check("S4:judge 更新版本 1 的紀錄→版本寫成 2", r.returncode == 0 and rec["schema"] == 2 and len(rec["history"]) == 2
              and ui.get("checks") == {"count": 2, "labels": [_E2EA_LAB]}, str((r.stderr[-300:], str(rec)[:300])))
    print("  ✓ t_android_e2e_record_checks_type")


_E2EA_NEW = ".maestro/new.yaml"
_E2EA_HINT = "lumos android-e2e waive "


def _e2ea_case(**kw):
    """新情境(login.fresh):兩句驗收句、另派代理審過、不碰單向門;kw 蓋過(值 None=拿掉那個鍵)。"""
    c = {"flows": [_E2EA_NEW], "accept": [{"id": "A1", "text": "登入後看到首頁標題"}, {"id": "A2", "text": "帳密錯時看到錯誤訊息", "state": "錯誤"}],
         "accept_review": {"by": "ai", "who": "claude-sonnet"}, "one_way": []}
    c.update(kw)
    return {k: v for k, v in c.items() if v is not None}


def _e2ea_proj(td, cases=None, flows=(_E2EA_NEW,), vault=False, mutate=None):
    """推送前判定用:_e2eg_proj(主線與分岔點有 login.ok、other.x)之後,在 feat 加新流程與 login 功能底下的新情境並提交。"""
    root = _e2eg_proj(td, vault=vault)
    for f in flows:
        (root / f).parent.mkdir(parents=True, exist_ok=True)
        (root / f).write_text("appId: com.lab\n---\n- launchApp\n", encoding="utf-8")

    def mut(c):
        c["e2e"]["flows"] += list(flows)
        c["e2e"]["features"]["login"]["cases"].update({"fresh": _e2ea_case()} if cases is None else cases)
        if mutate:
            mutate(c)
    _e2e_set_cfg(root, mut, commit="new case")
    return root


def _e2ea_ui(flow, checks="absent", code=None):
    """整套紀錄裡一支 flow 的 UI 條目:checks 給 dict 就記、None 記 null 加原因與代碼、"absent" 不帶 checks 欄(舊版 lumos 寫的)。"""
    e = {"flow": flow, "result": "pass"}
    if checks is None:
        e.update(checks=None, checks_reason=f"讀不到執行紀錄({code})", checks_reason_code=code)
    elif checks != "absent":
        e["checks"] = checks
    return e


def _e2ea_ck(*labels, count=None):
    return {"count": len(labels) if count is None else count, "labels": list(labels)}


def _e2ea_rec(root, ui, waivers=None, result="pass"):
    """這一版的整套紀錄(ui:UI 條目清單;ran.flows 照條目)並提交 → (rc, check 結果)。"""
    fp = _e2eg_fp(root)
    runs = _e2eg_runs(result, flows=[e["flow"] for e in ui])
    runs["blocks"] = {"ui": ui}
    _e2eg_rec(root, fp, runs=runs, waivers=waivers)
    return _e2eg_check(root)


def _e2ea_txt(d):
    import json
    return json.dumps(d, ensure_ascii=False)


_E2EA_OLD = [_e2ea_ui(".maestro/login.yaml"), _e2ea_ui(".maestro/other.yaml")]
_E2EA_FULL = _e2ea_ck("驗收:login.fresh#A1", "驗收:login.fresh#A2")


def t_android_e2e_gate_new_flow_checks():
    """S5:整套通過、新流程 checks.count 是 0、checks 是 null(〈成因與處方〉每個代碼各一例)或沒有 checks 欄 → 以「沒有檢查」擋下、照表印處方;
    只有工具類擋下時附放行指令,同一次有任一條內容類擋下時不附。"""
    import tempfile
    fixes = {"no_evidence": "升級 Maestro 到 2.x", "subdir_count": "跑 lumos update 後重跑整套", "missing": "跑 lumos update 後重跑整套",
             "unreadable": "回報工具鏈", "too_deep": "把流程拆小", "too_big": "把流程拆小", "too_many_labels": "把流程拆小"}
    with tempfile.TemporaryDirectory() as td:
        root = _e2ea_proj(td)
        rc, d = _e2ea_rec(root, [*_E2EA_OLD, _e2ea_ui(_E2EA_NEW, _E2EA_FULL)])
        check("★對照★ S5:新流程有檢查、每句都對到→放行", rc == 0 and d["status"] == "pass", str(d)[:400])
        rc, d = _e2ea_rec(root, [*_E2EA_OLD, _e2ea_ui(_E2EA_NEW, _e2ea_ck(count=0))])
        check("S5:新流程 count 0→以「沒有檢查」擋下", rc == 1 and d.get("gate_code") == "e2e_accept_no_checks"
              and "這支流程沒有任何檢查" in _e2ea_txt(d) and _E2EA_NEW in _e2ea_txt(d), str(d)[:500])
        r = _e2eg_cl(root)
        check("S5:零檢查是內容類→不附放行指令", r.returncode != 0 and "這支流程沒有任何檢查" in r.stderr and _E2EA_HINT not in r.stderr, r.stderr[-800:])
        for code, word in fixes.items():
            rc, d = _e2ea_rec(root, [*_E2EA_OLD, _e2ea_ui(_E2EA_NEW, None, code)])
            r = _e2eg_cl(root)
            check(f"S5:新流程 checks null({code})→擋、印讀不到的原因與處方、只有工具類所以附放行指令",
                  rc == 1 and d.get("gate_code") == "e2e_accept_no_checks" and d.get("accept_classes") == ["e2e_accept_no_checks"]
                  and "讀不到執行紀錄" in r.stderr and word in r.stderr and _E2EA_HINT in r.stderr, str((code, d.get("gate_code"), r.stderr[-700:])))
        rc, d = _e2ea_rec(root, [*_E2EA_OLD, _e2ea_ui(_E2EA_NEW)])
        r = _e2eg_cl(root)
        check("S5:紀錄裡新流程沒有 checks 欄→擋、處方叫人更新 lumos、附放行指令", rc == 1 and d.get("gate_code") == "e2e_accept_no_checks"
              and "紀錄裡沒有檢查欄" in r.stderr and "更新 lumos 後重跑整套" in r.stderr and _E2EA_HINT in r.stderr, r.stderr[-700:])
    with tempfile.TemporaryDirectory() as td:   # 工具類加內容類同時成立:不附
        root = _e2ea_proj(td, cases={"fresh": _e2ea_case(accept_review=None)})
        rc, d = _e2ea_rec(root, [*_E2EA_OLD, _e2ea_ui(_E2EA_NEW, None, "missing")])
        r = _e2eg_cl(root)
        check("S5:讀不到(工具類)加沒有審查紀錄(內容類)→兩類都列、不附放行指令", rc == 1
              and d.get("accept_classes") == ["e2e_accept_no_checks", "e2e_accept_uncovered"]
              and "跑 lumos update 後重跑整套" in r.stderr and "另派代理審" in r.stderr and _E2EA_HINT not in r.stderr, r.stderr[-800:])
    print("  ✓ t_android_e2e_gate_new_flow_checks")


def t_android_e2e_gate_new_case_requires_accept():
    """S6:有 flows 的新情境沒有 accept 或沒有 accept_review、任何新情境沒寫 one_way → 擋下並印對應原因;
    只列截圖(沒有 flows)的新情境沒有 accept 不因此擋。"""
    import tempfile
    for desc, kw, code, word in (("沒有 accept", {"accept": None}, "e2e_accept_uncovered", "新情境要先寫驗收句"),
                                 ("沒有 accept_review", {"accept_review": None}, "e2e_accept_uncovered", "另派代理審"),
                                 ("沒寫 one_way", {"one_way": None}, "e2e_accept_one_way", "要宣告碰哪幾類單向門")):
        with tempfile.TemporaryDirectory() as td:
            root = _e2ea_proj(td, cases={"fresh": _e2ea_case(**kw)})
            rc, d = _e2ea_rec(root, [*_E2EA_OLD, _e2ea_ui(_E2EA_NEW, _E2EA_FULL)])
            check(f"S6:新情境{desc}→擋並印原因", rc == 1 and d.get("gate_code") == code and word in _e2ea_txt(d)
                  and "login.fresh" in _e2ea_txt(d), str(d)[:500])
    vis = {"look": {"visual": ["home_visual"], "one_way": []}}
    with tempfile.TemporaryDirectory() as td:
        root = _e2ea_proj(td, cases=vis, flows=(), mutate=lambda c: c["e2e"].update(visual=["home_visual"]))
        rc, d = _e2ea_rec(root, _E2EA_OLD)
        check("S6:只列截圖的新情境沒有 accept→不因此擋", rc == 0 and d["status"] == "pass", str(d)[:400])
    with tempfile.TemporaryDirectory() as td:
        root = _e2ea_proj(td, cases={"look": {"visual": ["home_visual"]}}, flows=(), mutate=lambda c: c["e2e"].update(visual=["home_visual"]))
        rc, d = _e2ea_rec(root, _E2EA_OLD)
        check("S6:只列截圖的新情境沒寫 one_way→照樣擋", rc == 1 and d.get("gate_code") == "e2e_accept_one_way" and "login.look" in _e2ea_txt(d), str(d)[:400])
    print("  ✓ t_android_e2e_gate_new_case_requires_accept")


def t_android_e2e_gate_accept_coverage():
    """S7:新情境某一句在它所有 flow 的 label 聯集(flows 路徑正規化後對接)找不到→擋並列缺的句子編號;每句都對到不擋、
    多出指到別的情境或不存在情境的 label 不擋;舊情境補了 accept 同樣逐句對照,但不要 accept_review、one_way;
    情境裡有一支 flow 的 checks 是 null→不報句子沒對到,改照那支 flow 的代碼印讀不到的處方。"""
    import tempfile
    a1, a2 = "驗收:login.fresh#A1", "驗收:login.fresh#A2"
    with tempfile.TemporaryDirectory() as td:
        root = _e2ea_proj(td)
        rc, d = _e2ea_rec(root, [*_E2EA_OLD, _e2ea_ui(_E2EA_NEW, _e2ea_ck(a1, "驗收:other.x#A1", "驗收:nope.zz#A7"))])
        check("S7:A2 沒有檢查對到→擋並列 A2(不列 A1)", rc == 1 and d.get("gate_code") == "e2e_accept_uncovered"
              and "A2 沒有檢查對到" in _e2ea_txt(d) and "A1 沒有檢查對到" not in _e2ea_txt(d), str(d)[:500])
        rc, d = _e2ea_rec(root, [*_E2EA_OLD, _e2ea_ui(_E2EA_NEW, _e2ea_ck(a1, a2, "驗收:other.x#A1", "驗收:nope.zz#A7"))])
        check("S7:每句都對到、多出別的情境與不存在情境的 label→不擋", rc == 0 and d["status"] == "pass", str(d)[:400])
    two = ".maestro/new2.yaml"
    with tempfile.TemporaryDirectory() as td:   # 兩支 flow 的聯集;情境寫 ./ 開頭,紀錄是整套清單的寫法
        root = _e2ea_proj(td, cases={"fresh": _e2ea_case(flows=[_E2EA_NEW, "./" + two])}, flows=(_E2EA_NEW, two))
        rc, d = _e2ea_rec(root, [*_E2EA_OLD, _e2ea_ui(_E2EA_NEW, _e2ea_ck(a1)), _e2ea_ui(two, _e2ea_ck(a2))])
        check("S7:兩支 flow 的 label 聯集對到每一句(路徑正規化後對接)→不擋", rc == 0 and d["status"] == "pass", str(d)[:400])
        rc, d = _e2ea_rec(root, [*_E2EA_OLD, _e2ea_ui(_E2EA_NEW, _e2ea_ck(a1)), _e2ea_ui(two, _e2ea_ck("驗收:login.fresh#A3"))])
        check("★對照★ S7:聯集裡沒有 A2→擋", rc == 1 and "A2 沒有檢查對到" in _e2ea_txt(d), str(d)[:400])
    with tempfile.TemporaryDirectory() as td:   # 舊情境自己補了 accept:逐句對照,不要求審查紀錄與 one_way
        root = _e2eg_proj(td)
        _e2e_set_cfg(root, lambda c: c["e2e"]["features"]["login"]["cases"]["ok"].update(accept=[{"id": "A1", "text": "看到首頁"}]), commit="legacy accept")
        rc, d = _e2ea_rec(root, [_e2ea_ui(".maestro/login.yaml", _e2ea_ck()), _e2ea_ui(".maestro/other.yaml")])
        check("S7:舊情境補了 accept、A1 沒對到→擋;不因沒有審查紀錄或 one_way 擋", rc == 1 and d.get("accept_classes") == ["e2e_accept_uncovered"]
              and "A1 沒有檢查對到" in _e2ea_txt(d) and "另派代理審" not in _e2ea_txt(d) and "單向門" not in _e2ea_txt(d), str(d)[:500])
        rc, d = _e2ea_rec(root, [_e2ea_ui(".maestro/login.yaml", _e2ea_ck(_E2EA_LAB)), _e2ea_ui(".maestro/other.yaml")])
        check("S7:舊情境補了 accept、每句都對到→放行", rc == 0 and d["status"] == "pass", str(d)[:400])
        rc, d = _e2ea_rec(root, [_e2ea_ui(".maestro/login.yaml", None, "unreadable"), _e2ea_ui(".maestro/other.yaml")])
        r = _e2eg_cl(root)
        check("S7:情境裡有一支 flow 的 checks 是 null→不報句子沒對到,改歸沒有檢查、印那個代碼的處方",
              rc == 1 and d.get("accept_classes") == ["e2e_accept_no_checks"] and "沒有檢查對到" not in _e2ea_txt(d)
              and "回報工具鏈" in r.stderr and "沒有檢查對到" not in r.stderr, str((d, r.stderr[-500:]))[:900])
    print("  ✓ t_android_e2e_gate_accept_coverage")


def t_android_e2e_gate_one_way_needs_human():
    """S8:新情境 one_way 非空,或功能名、情境名、驗收句經規格閘同一支掃描命中金流、對外送出、不可逆,而 accept_review.by 不是 human
    → 擋並印命中的類別與字;只命中守衛面不算;全形或夾零寬字元的關鍵字照樣命中。"""
    import tempfile

    def acc(t1):
        return [{"id": "A1", "text": t1}, {"id": "A2", "text": "看到完成畫面"}]
    cases = [("宣告 payment、代理審", "fresh", {"one_way": ["payment"]}, "ai", ["金流"]),
             ("宣告 payment、人點頭", "fresh", {"one_way": ["payment"]}, "human", None),
             ("情境名命中 refund", "refund", {}, "ai", ["金流", "refund"]),
             ("驗收句命中送出", "fresh", {"accept": acc("按下送出後看到完成")}, "ai", ["對外送出", "送出"]),
             ("全形的 send", "fresh", {"accept": acc("按 \uff53\uff45\uff4e\uff44 後看到完成")}, "ai", ["對外送出"]),
             ("夾零寬字元的退\u200b款", "fresh", {"accept": acc("看到退\u200b款按鈕")}, "ai", ["金流"]),
             ("只命中守衛面的 canary", "fresh", {"accept": acc("canary 標籤出現")}, "ai", None),
             ("命中了、人點頭", "fresh", {"accept": acc("按下送出後看到完成")}, "human", None)]
    for desc, cn, kw, by, words in cases:
        with tempfile.TemporaryDirectory() as td:
            root = _e2ea_proj(td, cases={cn: _e2ea_case(accept_review={"by": by, "who": "enzo" if by == "human" else "claude-sonnet"}, **kw)})
            rc, d = _e2ea_rec(root, [*_E2EA_OLD, _e2ea_ui(_E2EA_NEW, _e2ea_ck(f"驗收:login.{cn}#A1", f"驗收:login.{cn}#A2"))])
            if words is None:
                check(f"S8:{desc}→不擋", rc == 0 and d["status"] == "pass", str(d)[:400])
            else:
                check(f"S8:{desc}→擋並印命中的類別與字", rc == 1 and d.get("gate_code") == "e2e_accept_one_way"
                      and all(w in _e2ea_txt(d) for w in words), str(d)[:500])
    print("  ✓ t_android_e2e_gate_one_way_needs_human")


def t_android_e2e_gate_new_rules_order_and_waiver():
    """S9:這一版沒有整套紀錄、或整套沒過 → 照原本的路印原本的訊息,新規則不搶先;有放行(人或 AI)→ 在放行那一步放行、
    不算新規則也不印第 7、8 條的提醒,AI 放行照舊被列為待人看。"""
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root = _e2ea_proj(td, cases={"fresh": _e2ea_case(accept=None)})
        rc, d = _e2eg_check(root)
        check("S9:沒有整套紀錄→原本的「沒有查證紀錄」,新規則不搶先", rc == 1 and "沒有查證紀錄" in d["reason"]
              and not str(d.get("gate_code") or "").startswith("e2e_accept") and "驗收句" not in d["reason"], str(d)[:400])
        rc, d = _e2ea_rec(root, [*_E2EA_OLD, _e2ea_ui(_E2EA_NEW, _e2ea_ck(count=0))], result="fail")
        check("S9:整套沒過→原本的「整套結果是沒過」,新規則不搶先", rc == 1 and "整套結果是沒過" in d["reason"]
              and not d.get("accept_classes") and "驗收句" not in _e2ea_txt(d), str(d)[:400])
        rc, d = _e2ea_rec(root, [*_E2EA_OLD, _e2ea_ui(_E2EA_NEW, _e2ea_ck(count=0))],
                          waivers=[{"by": "human", "who": "enzo", "at": _E2EG_T1, "note": "裝置借走先放行這一版", "acked": True}])
        check("S9:人放行→放行、新規則不算、提醒不算", rc == 0 and d["status"] == "waived" and not d.get("accept_notes"), str(d)[:400])
        rc, d = _e2ea_rec(root, [*_E2EA_OLD, _e2ea_ui(_E2EA_NEW, _e2ea_ck(count=0))],
                          waivers=[{"by": "ai", "who": "ai", "at": _E2EG_T1, "note": "沒有終端的流程先放行", "acked": False}])
        r = _e2eg_cl(root)
        out = r.stdout + r.stderr
        check("S9:AI 放行→放行、照舊列為待人看,不印新規則與舊項目、檢查數的提醒", rc == 0 and d["status"] == "waived"
              and r.returncode == 0 and "AI 放行還沒人看過" in out and "驗收句" not in out and "舊情境" not in out
              and "分岔點沒有可比的紀錄" not in out, out[-600:])
    print("  ✓ t_android_e2e_gate_new_rules_order_and_waiver")


def t_android_e2e_gate_legacy_listed_not_blocked():
    """S10:情境或流程在主線與分岔點已經存在(流程路徑正規化後比),或主線與分岔點都沒有 features 表而情境有 flows 且全是舊流程 → 不因此擋,
    整套通過時印出沒有 accept 的舊情境與零檢查的舊流程;第一次導入 features 表時沒有 flows 的情境算新情境、要寫 one_way。"""
    import copy
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root = _e2eg_proj(td)
        _e2eg_commit(root, {"app/src/main/A.kt": "a2\n"})
        rc, d = _e2ea_rec(root, [_e2ea_ui(".maestro/login.yaml", _e2ea_ck(count=0)), _e2ea_ui(".maestro/other.yaml")])
        notes = d.get("accept_notes") or []
        check("S10:舊情境沒有 accept、舊流程零檢查→不擋,列出名字", rc == 0 and d["status"] == "pass"
              and any("login.ok" in n and "other.x" in n for n in notes) and any(".maestro/login.yaml" in n and "檢查" in n for n in notes)
              and all(n.startswith("提醒") for n in notes), str(d)[:600])
        r = _e2eg_cl(root)
        check("S10:整套通過時推送檢查印出這幾行(以「提醒」開頭)", r.returncode == 0 and "提醒" in r.stdout and "login.ok" in r.stdout
              and ".maestro/login.yaml" in r.stdout, (r.stdout + r.stderr)[-600:])
    with tempfile.TemporaryDirectory() as td:   # 流程路徑正規化後比:./ 開頭的寫法還是舊流程
        root = _e2eg_proj(td)

        def dot(c):
            c["e2e"]["flows"] = ["./.maestro/login.yaml", ".maestro/other.yaml"]
            c["e2e"]["features"]["login"]["cases"]["ok"]["flows"] = ["./.maestro/login.yaml"]
        _e2e_set_cfg(root, dot, commit="dot flows")
        rc, d = _e2ea_rec(root, [_e2ea_ui("./.maestro/login.yaml", _e2ea_ck(count=0)), _e2ea_ui(".maestro/other.yaml")])
        check("S10:同一支流程換成 ./ 開頭的寫法→還是舊流程、不擋", rc == 0 and d["status"] == "pass", str(d)[:400])
    feats = {"login": {"paths": ["app/src/main/A.kt"], "cases": {"ok": {"flows": [".maestro/login.yaml"]}}},
             "other": {"paths": ["app/src/main/B.kt"], "cases": {"x": {"flows": [".maestro/other.yaml"]}}}}
    with tempfile.TemporaryDirectory() as td:   # 主線與分岔點都沒有 features 表:第一次導入
        root = _e2eg_proj(td, e2e={"features": None})
        check("現場成立:主線沒有 features 表", "features" not in _e2e_tgit(root, "show", "main:.lumos/macrobench.json"))

        def first(c, solo):
            c["e2e"]["features"] = copy.deepcopy(feats)
            c["e2e"]["visual"] = ["home_visual"]
            c["e2e"]["features"]["login"]["cases"]["solo"] = solo
        _e2e_set_cfg(root, lambda c: first(c, {"visual": ["home_visual"]}), commit="add features")
        rc, d = _e2ea_rec(root, _E2EA_OLD)
        check("S10:第一次導入 features 表:flows 全是舊流程的情境算舊的、沒有 flows 的算新的要寫 one_way", rc == 1
              and d.get("accept_classes") == ["e2e_accept_one_way"] and "login.solo" in _e2ea_txt(d) and "login.ok" not in str(d.get("accept_items")),
              str(d)[:500])
        _e2e_set_cfg(root, lambda c: first(c, {"visual": ["home_visual"], "one_way": []}), commit="solo one_way")
        rc, d = _e2ea_rec(root, _E2EA_OLD)
        check("S10:補了 one_way→放行,舊情境列出", rc == 0 and d["status"] == "pass" and any("login.ok" in n for n in d.get("accept_notes") or []), str(d)[:500])
    with tempfile.TemporaryDirectory() as td:   # 第一次導入時,有任一新流程的情境算新情境
        root = _e2eg_proj(td, e2e={"features": None})
        (root / _E2EA_NEW).write_text("appId: com.lab\n---\n- launchApp\n", encoding="utf-8")

        def first_new(c):
            c["e2e"]["features"] = copy.deepcopy(feats)
            c["e2e"]["flows"].append(_E2EA_NEW)
            c["e2e"]["features"]["login"]["cases"]["ok"]["flows"].append(_E2EA_NEW)
        _e2e_set_cfg(root, first_new, commit="add features with new flow")
        rc, d = _e2ea_rec(root, [*_E2EA_OLD, _e2ea_ui(_E2EA_NEW, _e2ea_ck("x"))])
        check("S10:第一次導入時情境帶新流程→算新情境、要驗收句", rc == 1 and "新情境要先寫驗收句" in _e2ea_txt(d) and "login.ok" in _e2ea_txt(d), str(d)[:500])
    print("  ✓ t_android_e2e_gate_legacy_listed_not_blocked")


def t_android_e2e_gate_check_count_drop_notice():
    """S11:分岔點的紀錄裡同一支 flow 的 checks.count 比這次多 → 印前後數量、不擋;分岔點沒有 e2e 段、找不到、讀不懂或舊紀錄沒有 checks 欄
    → 印「分岔點沒有可比的紀錄,這次不比」、不擋、不出例外。"""
    import tempfile
    m = _load_lumos()
    nolook = "分岔點沒有可比的紀錄,這次不比"

    def base_fp(root):
        head = _e2e_tgit(root, "rev-parse", "HEAD").strip()
        full, _err = m._e2e_config_at(root, head)
        return m._e2e_fingerprint(root, head, full["e2e"], full)[0]

    def base_rec(root, ck="absent", raw=None):
        runs = _e2eg_runs()
        runs["blocks"] = {"ui": [_e2ea_ui(".maestro/login.yaml", ck), _e2ea_ui(".maestro/other.yaml")]}
        _e2eg_rec(root, base_fp(root), runs=runs, raw=raw)
    for desc, ck, raw, now, want in (("從 5 個變 2 個", _e2ea_ck(count=5), None, 2, "檢查從 5 個變 2 個"),
                                     ("數量沒變", _e2ea_ck(count=2), None, 2, None),
                                     ("數量變多", _e2ea_ck(count=1), None, 2, None),
                                     ("分岔點的紀錄讀不懂", "absent", "{bad json", 2, nolook),
                                     ("分岔點的舊紀錄沒有 checks 欄", "absent", None, 2, nolook),
                                     ("找不到分岔點的紀錄", None, None, 2, nolook)):
        with tempfile.TemporaryDirectory() as td:
            root = _e2eg_proj(td)
            if ck is not None:
                base_rec(root, ck, raw)
            _e2eg_commit(root, {"app/src/main/A.kt": "a2\n"})
            rc, d = _e2ea_rec(root, [_e2ea_ui(".maestro/login.yaml", _e2ea_ck(count=now)), _e2ea_ui(".maestro/other.yaml")])
            notes = d.get("accept_notes") or []
            ok = rc == 0 and d["status"] == "pass"
            if want is None:
                ok = ok and not any("檢查從" in n for n in notes) and not any(nolook in n for n in notes)
            else:
                ok = ok and any(want in n for n in notes) and (want == nolook or any(".maestro/login.yaml" in n and want in n for n in notes))
            check(f"S11:{desc}→不擋" + (f"、印「{want}」" if want else "、不印"), ok, str(d)[:500])
    with tempfile.TemporaryDirectory() as td:   # 分岔點沒有 e2e 段(分支切出時還沒導入)
        root = _e2eg_old_branch(td)
        main_cfg = _e2e_tgit(root, "show", "main:.lumos/macrobench.json")
        _e2eg_commit(root, {".lumos/macrobench.json": main_cfg, "app/src/main/A.kt": "a2\n"})
        rc, d = _e2ea_rec(root, [_e2ea_ui(".maestro/login.yaml", _e2ea_ck(count=2)), _e2ea_ui(".maestro/other.yaml")])
        check("S11:分岔點沒有 e2e 段→不擋、印不比、不出例外", rc == 0 and d["status"] == "pass" and any(nolook in n for n in d.get("accept_notes") or []),
              str(d)[:500])
    print("  ✓ t_android_e2e_gate_check_count_drop_notice")


def t_android_e2e_gate_new_rules_next_step():
    """S12:新規則擋下時下一步不印整套重跑那一行;只有讀不到執行紀錄的那類附放行指令(多類同時擋下而有一類不附就不附);
    治理帳記對應類別的 gate_code,多類同時成立時訊息全列、extra.accept_classes 記全部類別。"""
    import tempfile
    rerun = "整套跑,跑完提交紀錄再推"
    with tempfile.TemporaryDirectory() as td:
        root = _e2ea_proj(td, cases={"fresh": _e2ea_case(accept_review=None, one_way=None)}, vault=True)
        rc, d = _e2ea_rec(root, [*_E2EA_OLD, _e2ea_ui(_E2EA_NEW, _e2ea_ck(count=0))])
        allc = ["e2e_accept_no_checks", "e2e_accept_uncovered", "e2e_accept_one_way"]
        check("S12:三類同時成立→gate_code 記最前面那類、accept_classes 記全部", rc == 1 and d.get("gate_code") == allc[0]
              and d.get("accept_classes") == allc, str(d)[:500])
        r = _e2eg_cl(root)
        check("S12:三類訊息全列、不印整套重跑那一行、有內容類所以不附放行指令", "這支流程沒有任何檢查" in r.stderr and "另派代理審" in r.stderr
              and "要宣告碰哪幾類單向門" in r.stderr and rerun not in r.stderr and _E2EA_HINT not in r.stderr, r.stderr[-900:])
        ev = _e2eg_events(root, "blocked")
        check("S12:治理帳記最前面那類的 gate_code 與全部類別", bool(ev) and ev[-1].get("gate_code") == allc[0]
              and ev[-1].get("accept_classes") == allc, str(ev[-1:])[:400])
    with tempfile.TemporaryDirectory() as td:
        root = _e2ea_proj(td, vault=True)
        rc, d = _e2ea_rec(root, [*_E2EA_OLD, _e2ea_ui(_E2EA_NEW, None, "no_evidence")])
        r = _e2eg_cl(root)
        ev = _e2eg_events(root, "blocked")
        check("S12:只有讀不到執行紀錄→附放行指令、不印整套重跑那一行", _E2EA_HINT in r.stderr and rerun not in r.stderr, r.stderr[-700:])
        check("S12:治理帳記沒有檢查那類", bool(ev) and ev[-1].get("gate_code") == "e2e_accept_no_checks"
              and ev[-1].get("accept_classes") == ["e2e_accept_no_checks"], str(ev[-1:])[:400])
    with tempfile.TemporaryDirectory() as td:   # 只有單向門沒人點頭(內容類)
        root = _e2ea_proj(td, cases={"fresh": _e2ea_case(one_way=["payment"])}, vault=True)
        rc, d = _e2ea_rec(root, [*_E2EA_OLD, _e2ea_ui(_E2EA_NEW, _E2EA_FULL)])
        r = _e2eg_cl(root)
        ev = _e2eg_events(root, "blocked")
        check("S12:只有單向門沒人點頭→治理帳記那類、不附放行指令", bool(ev) and ev[-1].get("gate_code") == "e2e_accept_one_way"
              and _E2EA_HINT not in r.stderr and rerun not in r.stderr, (str(ev[-1:]) + r.stderr[-500:])[:900])
    print("  ✓ t_android_e2e_gate_new_rules_next_step")


def t_android_e2e_accept_config_strict():
    """S13:accept、accept_review、one_way 格式不對 → macrobench --check-config 回 2 並印哪一項壞,推送檢查讀到同樣的設定也擋、不出例外;
    三個鍵都不寫的舊設定照舊回 0。"""
    import tempfile
    ok_case = {"flows": [".maestro/login.yaml"], "accept": [{"id": "A1", "text": "看到首頁", "state": "正常"}],
               "accept_review": {"by": "ai", "who": "claude-sonnet"}, "one_way": ["payment", "external-send", "prod-irreversible"]}
    bad = [("accept 是空清單", {"accept": []}, "accept"),
           ("accept 不是清單", {"accept": "看到首頁"}, "accept"),
           ("accept 的項目不是物件", {"accept": ["看到首頁"]}, "accept"),
           ("缺 id", {"accept": [{"text": "看到首頁"}]}, "id"),
           ("id 重複", {"accept": [{"id": "A1", "text": "看到首頁"}, {"id": "A1", "text": "看到標題"}]}, "重複"),
           ("id 含英數字以外的字", {"accept": [{"id": "A-1", "text": "看到首頁"}]}, "id"),
           ("text 空", {"accept": [{"id": "A1", "text": "  "}]}, "text"),
           ("state 不是字串", {"accept": [{"id": "A1", "text": "看到首頁", "state": 1}]}, "state"),
           ("accept_review 不是物件", {"accept_review": "ai"}, "accept_review"),
           ("by 不是 human 或 ai", {"accept_review": {"by": "bot", "who": "x"}}, "by"),
           ("who 空", {"accept_review": {"by": "ai", "who": " "}}, "who"),
           ("one_way 有三個值以外的字", {"one_way": ["payment", "money"]}, "one_way"),
           ("one_way 不是清單", {"one_way": "payment"}, "one_way")]

    def proj(td, case, commit=False):
        return _e2e_proj(td, e2e={"features": {"login": {"paths": ["app/src/main/A.kt"], "cases": {"ok": case}}}}, commit=commit)
    for desc, kw, word in bad:
        with tempfile.TemporaryDirectory() as td:
            root = proj(td, dict(ok_case, **kw))
            r = _e2e_run(root, "macrobench", "--repo", str(root), "--check-config")
            check(f"S13:{desc}→--check-config 回 2 並點名", r.returncode == 2 and word in r.stderr and "features.login.cases.ok" in r.stderr,
                  str((desc, r.returncode, r.stderr[-300:])))
    with tempfile.TemporaryDirectory() as td:   # 寫了 accept 卻沒有 flows:沒有地方帶 label,這些句子永遠不會被對照
        root = _e2e_proj(td, e2e={"visual": ["home_visual"], "features": {"login": {"paths": ["app/src/main/A.kt"], "cases": {
            "ok": {"visual": ["home_visual"], "accept": ok_case["accept"], "one_way": []}}}}})
        r = _e2e_run(root, "macrobench", "--repo", str(root), "--check-config")
        check("S13:寫了 accept 卻沒有 flows(只列截圖)→--check-config 回 2 並說沒有地方帶 label", r.returncode == 2 and "flows" in r.stderr
              and "label" in r.stderr and "features.login.cases.ok" in r.stderr, str((r.returncode, r.stderr[-300:])))
    for desc, case in (("三個鍵都不寫", {"flows": [".maestro/login.yaml"]}), ("三個鍵都合格", ok_case),
                       ("one_way 空清單", dict(ok_case, one_way=[]))):
        with tempfile.TemporaryDirectory() as td:
            root = proj(td, case)
            r = _e2e_run(root, "macrobench", "--repo", str(root), "--check-config")
            check(f"★對照★ S13:{desc}→回 0", r.returncode == 0, str((desc, r.stdout[-200:], r.stderr[-300:])))
    with tempfile.TemporaryDirectory() as td:   # 推送檢查讀到同樣壞的設定:擋、不是判定內部出錯
        root = _e2ea_proj(td, cases={"fresh": _e2ea_case(accept=[])})
        rc, d = _e2eg_check(root)
        check("S13:推送檢查讀到 accept 是空清單→擋(設定不合格)、不是內部出錯", rc == 1 and "不合格" in d["reason"] and "accept" in d["reason"]
              and d.get("gate_code") != "evaluation_error", str(d)[:400])
    print("  ✓ t_android_e2e_accept_config_strict")


def t_android_e2e_checks_preview_and_history():
    """補洞(代碼審 r1):judge 的預覽(整套與按功能兩條路)列出零檢查的流程與沒對到的句子、註明哪些會擋由推送檢查判;
    本機檢測總表那筆 UI 項目帶 checks 數;擋下條目與舊項目清單超過 E2E_ACCEPT_SHOW(10)條時只列前 10 條加總數。"""
    import json
    import tempfile
    feats = {"login": {"paths": ["app/src/main/A.kt"], "cases": {"ok": {"flows": [".maestro/login.yaml"],
                                                                         "accept": [{"id": "A1", "text": "看到首頁"}, {"id": "A2", "text": "看到標題"}]}}}}
    with tempfile.TemporaryDirectory() as td:   # 整套:A2 沒對到
        root = _e2e_proj(td, e2e={"features": feats})
        rd = _e2ea_steps(root, [{"cmds": [_e2ea_cmd("assertConditionCommand", label=_E2EA_LAB)]}])
        r = _e2e_run(root, "android-e2e", "judge", str(rd), "--repo", str(root), "--history")
        rec = json.loads(next((root / ".lumos" / "e2e-records").glob("*.json")).read_text(encoding="utf-8"))
        cov = [n for n in rec["runs"]["notices"] if "沒有檢查對到" in n]
        check("預覽(整套):列出 login.ok 沒對到的 A2、不列 A1、註明由推送檢查判", r.returncode == 0 and len(cov) == 1 and "login.ok" in cov[0]
              and "A2" in cov[0] and "A1" not in cov[0] and "推送檢查" in cov[0] and cov[0] in r.stdout, str((rec["runs"]["notices"], r.stdout[-400:])))
        rows = [json.loads(x) for x in (root / ".lumos/artifacts/android/history.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
        check("總表:那筆 UI 項目帶 checks 數", rows and rows[-1]["items"][0].get("checks") == 1, str(rows[-1:])[:400])
    with tempfile.TemporaryDirectory() as td:   # 按功能:零檢查
        root = _e2e_proj(td, e2e={"features": feats})
        rd = _e2ea_steps(root, [{"cmds": []}])
        st = json.loads((rd / "steps.json").read_text(encoding="utf-8"))
        st["selection"] = {"mode": "case", "cases": ["login.ok"], "flows": [".maestro/login.yaml"], "visual": [], "macrobench": [], "stability": []}
        (rd / "steps.json").write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
        r = _e2e_run(root, "android-e2e", "judge", str(rd), "--repo", str(root), "--no-record", "--history")
        zero = [ln for ln in r.stdout.splitlines() if "沒有任何檢查" in ln]
        check("預覽(按功能):列出零檢查的流程、兩句都沒對到", r.returncode == 0 and len(zero) == 1 and ".maestro/login.yaml" in zero[0]
              and "推送檢查" in zero[0] and any("A1、A2 沒有檢查對到" in ln for ln in r.stdout.splitlines()), r.stdout[-600:])
        rows = [json.loads(x) for x in (root / ".lumos/artifacts/android/history.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
        check("總表(按功能):零檢查也記 checks 數 0", rows and rows[-1]["items"][0].get("checks") == 0, str(rows[-1:])[:400])
    many = tuple(f".maestro/n{i:02d}.yaml" for i in range(12))
    with tempfile.TemporaryDirectory() as td:   # 12 條擋下:只列 10 條、寫總數
        root = _e2ea_proj(td, cases={}, flows=many)
        rc, d = _e2ea_rec(root, _E2EA_OLD + [_e2ea_ui(f, _e2ea_ck(count=0)) for f in many])
        r = _e2eg_cl(root)
        shown = [ln for ln in r.stderr.splitlines() if ln.startswith("    - [")]
        check("12 條擋下→推送檢查只列 10 條、寫總數 12", rc == 1 and len(d.get("accept_items") or []) == 12 and len(shown) == 10
              and "共 12 條" in r.stderr, str((len(shown), r.stderr[-500:])))
    with tempfile.TemporaryDirectory() as td:   # 12 個沒有 accept 的舊情境:提醒只列 10 個、寫總數
        fs = {f"f{i:02d}": {"paths": [f"app/src/main/F{i}.kt"], "cases": {"c": {"flows": [".maestro/login.yaml"]}}} for i in range(12)}
        fs["login"] = {"paths": ["app/src/main/A.kt"], "cases": {"ok": {"flows": [".maestro/login.yaml"]}}}
        longf = ".maestro/" + "a" * 60 + ".yaml"   # 超過 _secinv_names 預設的 40 字:舊流程清單要整段印出來
        fs["other"] = {"paths": ["app/src/main/B.kt"], "cases": {"x": {"flows": [longf]}}}
        root = _e2eg_proj(td, e2e={"features": fs, "flows": [".maestro/login.yaml", longf]})
        _e2eg_commit(root, {longf: "appId: com.lab\n---\n- launchApp\n", "app/src/main/A.kt": "a2\n"})
        rc, d = _e2ea_rec(root, [_e2ea_ui(".maestro/login.yaml"), _e2ea_ui(longf, _e2ea_ck(count=0))])
        line = next((n for n in d.get("accept_notes") or [] if "舊情境" in n), "")
        check("14 個舊情境→提醒只列 10 個、寫「等 14 個」", rc == 0 and "等 14 個" in line and line.count("、") == 9, line[:400])
        zl = next((n for n in d.get("accept_notes") or [] if "舊流程" in n), "")
        check("舊流程清單:超過 40 字的 flow 路徑整段印出(不截在 40 字)", longf in zl, zl[:300])
    m = _load_lumos()
    check("_secinv_names 預設每項照舊截 40 字", m._secinv_names(["x" * 50]) == "x" * 40)
    print("  ✓ t_android_e2e_checks_preview_and_history")


_MS_FAKE_ADB = r"""#!/usr/bin/env python3
import os, sys, time
d = os.environ["FAKE_DIR"]
def nxt(name):
    # 依序回 name.0、name.1…;沒有下一份就一直回最後一份
    c = os.path.join(d, name + ".count")
    i = int(open(c).read()) if os.path.exists(c) else 0
    open(c, "w").write(str(i + 1))
    for k in (i, i - 1, 0):
        f = os.path.join(d, f"{name}.{k}")
        if k >= 0 and os.path.exists(f):
            return open(f).read()
    return ""
a = sys.argv[1:]
open(os.path.join(d, "adb.log"), "a").write(" ".join(a) + "\n")
if a[0] == "push":
    open(os.path.join(d, "pushed.pbtxt"), "w").write(open(a[1]).read())   # 最近推上去的錄製設定:舊版 perfetto 那一案看它
    sys.exit(0)
if a[0] == "pull":
    open(a[2], "w").write("trace")
    sys.exit(0)
if a[0] == "logcat":
    if os.path.exists(os.path.join(d, "logcat_dies")):
        sys.exit(1)   # 裝置斷線、--pid 無效:串流一開就結束
    if "-T" not in a and os.path.exists(os.path.join(d, "logcat_before_t0.txt")):
        sys.stdout.write(open(os.path.join(d, "logcat_before_t0.txt")).read())   # 沒帶 -T 時會倒出量測開始前的舊日誌
    sys.stdout.write(open(os.path.join(d, "logcat.txt")).read() if os.path.exists(os.path.join(d, "logcat.txt")) else "")
    sys.stdout.flush()
    time.sleep(60)
    sys.exit(0)
c = a[1] if a[0] == "shell" else ""
if c.startswith("getprop ro.product.model"): print("SM-X710")
elif c.startswith("getprop ro.build.version.sdk"):
    print(open(os.path.join(d, "sdk")).read() if os.path.exists(os.path.join(d, "sdk")) else "36")   # 原生配置排行測試換版本
elif c.startswith("cat /proc/meminfo"): print("MemTotal:        7386728 kB")
elif c.startswith("dumpsys activity exit-info"): sys.stdout.write(nxt("exitinfo"))
elif c.startswith("pidof"): sys.stdout.write(nxt("pid"))
elif "--unreachable" in c:
    if os.path.exists(os.path.join(d, "unreach_offline")):
        sys.stderr.write("error: device offline\n")   # adb 自己的錯誤走標準錯誤
        sys.exit(1)
    sys.stdout.write(nxt("unreachable"))
elif c.startswith("dumpsys meminfo"): print(" Native Heap:     4816                           7208")
elif c.startswith("date"): print("10-24 03:00:00.000")
elif c.startswith("perfetto"):
    if os.path.exists(os.path.join(d, "perfetto_fails")): print("errno: 13, Permission denied"); sys.exit(1)
    pushed = open(os.path.join(d, "pushed.pbtxt")).read() if os.path.exists(os.path.join(d, "pushed.pbtxt")) else ""
    pushed = "\n".join(x for x in pushed.splitlines() if not x.lstrip().startswith("#"))   # 跟真的 perfetto 一樣不看 # 註解行
    if os.path.exists(os.path.join(d, "perfetto_old")) and ("compact_sched" in pushed or "cpufreq_period_ms" in pushed):
        print("Error parsing config: No field named compact_sched"); sys.exit(1)   # 舊版 perfetto 不認得新欄位,整份設定被拒
    if os.path.exists(os.path.join(d, "termed")):
        os.unlink(os.path.join(d, "termed"))   # 原生配置排行那段再開一次錄製:上一段停錄留下的標記不算這一份
    if os.path.exists(os.path.join(d, "perfetto_slow")):
        time.sleep(5)   # 錄製已經在裝置上開起來、pid 還沒回來
    print("4321")
elif c.startswith("pkill"):
    open(os.path.join(d, "termed"), "w").write("1")
elif c.startswith("rm -f") and os.path.exists(os.path.join(d, "device_gone")):
    sys.stderr.write("error: device not found\n")   # 裝置沒回應:收尾刪不到暫存
    sys.exit(1)
elif c.startswith("kill -TERM"):
    if os.path.exists(os.path.join(d, "term_slow")):
        time.sleep(3)   # 裝置卡住:收尾的裝置呼叫要等很久
    if not os.path.exists(os.path.join(d, "ignores_term")): open(os.path.join(d, "termed"), "w").write("1")
elif c.startswith("kill -KILL"): open(os.path.join(d, "termed"), "w").write("1")
elif c.startswith("kill -0"): print("/system/bin/sh: kill: 4321: Permission denied"); sys.exit(1)   # 實機:shell 不准對 perfetto 送 kill -0
elif c.startswith("ps -A"):
    if os.path.exists(os.path.join(d, "ps_slow")):
        time.sleep(4)   # 慢機器:中斷會落在送出 kill -TERM 之前
    c_ps = os.path.join(d, "ps.count")
    n_ps = int(open(c_ps).read()) if os.path.exists(c_ps) else 0
    open(c_ps, "w").write(str(n_ps + 1))
    f_ps = os.path.join(d, "ps_fail_n")   # 前 N 次 ps 失敗(adb 偶發),失敗時留標記給前置斷言
    if os.path.exists(f_ps) and n_ps < int(open(f_ps).read()):
        open(os.path.join(d, "ps_failed"), "a").write(f"{n_ps}\n")
        sys.exit(255)
    # 別的行程:pid 開頭相同(43210)、名字含錄製 pid 的,都不能被當成錄製還活著
    lines = ["999 surfaceflinger", "43210 other", "555 perfetto4321"]
    if not (os.path.exists(os.path.join(d, "record_dies_early")) or os.path.exists(os.path.join(d, "termed"))):
        lines.append("4321 perfetto")
    print("\n".join(lines))   # 腳本不在裝置上 grep:全部行程照列,只靠腳本自己比對 pid
"""
