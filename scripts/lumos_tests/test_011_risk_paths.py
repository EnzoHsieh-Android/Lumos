# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_011_risk_paths:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ══ 專案宣告敏感路徑(Projects/人工指定高風險路徑_計劃)══
_RKP_REL = ".lumos/risk-paths.json"
_RKP_CS = "src/Payments/PaymentService.cs"
_RKP_KT = "app/src/main/java/shop/payment/PaymentRepository.kt"
_RKP_CAT = "src/Catalog/CatalogService.cs"
_RKP_OLD = "src/Payments/Old.cs"
_RKP_EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
_RKP_FILES = {
    _RKP_CS: "class PaymentService {\n    decimal Pay(decimal total, decimal fee) {\n        return total;\n    }\n}\n",
    _RKP_KT: "class PaymentRepository {\n    fun pay(total: Long, fee: Long): Long {\n        return total\n    }\n}\n",
    _RKP_CAT: "class CatalogService {\n    int Count(int total, int fee) {\n        return total;\n    }\n}\n",
    _RKP_OLD: "class Old {\n    int Legacy(int total, int fee) {\n        return total;\n    }\n}\n",
}


def _rkp_decl(*paths, **extra):
    import json as _j
    return _j.dumps({"paths": list(paths), **extra}, ensure_ascii=False)


def _rkp_repo(decl=None, extra=None, branch=True):
    """main 上:付款(C# 與 Kotlin 形狀各一)、型錄、一支舊檔,可選的宣告檔(decl 是原樣寫進去的字串或位元組,壞內容也照寫);
    branch=True 時切到 feat。回 (d, g, w, c, base)。"""
    d, g, w, c = _role_git_repo()
    for rel, txt in {**_RKP_FILES, **(extra or {})}.items():
        w(rel, txt)
    if decl is not None:
        p = d / _RKP_REL
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(decl if isinstance(decl, bytes) else decl.encode("utf-8"))
    base = c("base")
    if branch:
        g("checkout", "-qb", "feat")
    return d, g, w, c, base


def _rkp_edit(w, rel=_RKP_CS):
    """預期值表的那種改法:把一行算式的 total 改成 total + fee(不命中任何風險型樣)。"""
    w(rel, _RKP_FILES[rel].replace("return total", "return total + fee"))


def _rkp_run(d, rng):
    """在測試程序裡算一次差異模式的分級(_pitfall_diff_collect、不跑檢查工具)→ dict;錯誤輸出收進 "_err"。"""
    import contextlib
    import io
    m = _load_lumos_inproc()
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        data = m._pitfall_diff_collect(rng, d, no_lint=True)
    data = dict(data or {"tier": None, "tier_reason": ""})
    data["_err"] = err.getvalue()
    return data


def _rkp_cli(d, rng):
    """另開程序跑 lumos pitfalls --diff --json → (執行結果, JSON dict)。"""
    import json as _j
    r = run(d, "pitfalls", "--diff", rng, "--no-lint", "--json", "--repo", str(d))
    lines = [ln for ln in r.stdout.split("\n") if ln.strip().startswith("{")]
    return r, (_j.loads(lines[0]) if lines else {})


def _rkp_quick(d, rng, files=(_RKP_CAT,)):
    """只算敏感路徑那一段再過分級函式(不走整趟差異收集:那一趟一百多次 git 呼叫;矩陣型的案例用這支,接線由走 _rkp_run、_rkp_cli 的案例驗)。
    files 是交給分級函式的增刪行檔清單。回的 dict 形狀同 _rkp_run(只有 tier、tier_reason、risk_paths)。"""
    m = _load_lumos_inproc()
    rp = m._risk_paths_safe(d, rng)
    tier, why = m._pitfall_tier([], list(files), d, rng, risk=rp)
    return {"tier": tier, "tier_reason": why, "risk_paths": m._risk_paths_public(rp)}


def _rkp_one(decl, edit=_RKP_CAT):
    """主線版宣告是 decl、分支改一支檔 → 分級結果(輕量路徑)。"""
    d, g, w, c, base = _rkp_repo(decl)
    _rkp_edit(w, edit)
    c("change")
    return _rkp_quick(d, f"{base}..HEAD", [edit])


def _rkp_index_put(d, mode, oid, rel):
    """不經工作目錄,直接把一筆(模式, 物件, 路徑)寫進索引;路徑從標準輸入給(命令列參數在 macOS 會被轉成合成形式)。"""
    import subprocess as _sp
    r = _sp.run(["git", "-C", str(d), "-c", "core.precomposeunicode=false", "update-index", "--add", "--index-info"],
                input=f"{mode} {oid}\t{rel}\n".encode("utf-8"), capture_output=True)
    return r.returncode == 0


def _rkp_blob(d, data):
    import subprocess as _sp
    return _sp.run(["git", "-C", str(d), "hash-object", "-w", "--stdin"], input=data, capture_output=True).stdout.decode().strip()


def t_risk_paths_declared_hit_goes_high():
    """[S1][S2] 主線分岔點那版的宣告列了付款資料夾,分支改其中一支檔(C# 形狀、Kotlin 形狀各一)而沒有命中風險型樣 → high,
    理由含「敏感路徑」與檔名;讀的是分岔點那一版。翻紅釘:_pitfall_tier 不接敏感路徑理由 → 兩組都回 standard。"""
    d, g, w, c, base = _rkp_repo(_rkp_decl("src/Payments/**"))
    _rkp_edit(w, _RKP_CS)
    c("pay")
    r, data = _rkp_cli(d, f"{base}..HEAD")
    rp = data.get("risk_paths") or {}
    check("S1 前置:這次改動沒有命中任何風險型樣", data.get("claims") == [], str(data.get("claims"))[:300])
    check("S1: C# 形狀的檔在清單裡 → high", data.get("tier") == "high", str(data.get("tier_reason")) + r.stderr[-300:])
    check("S1: 理由含「敏感路徑」與那支檔名", "敏感路徑" in data.get("tier_reason", "") and _RKP_CS in data.get("tier_reason", ""), str(data.get("tier_reason")))
    check("S1: risk_paths 記讀到、讀的是分岔點那一版、命中那支檔、沒改清單",
          rp.get("state") == "ok" and rp.get("why") == "" and rp.get("ref") == base and rp.get("hits") == [_RKP_CS]
          and rp.get("hits_total") == 1 and rp.get("list_changed") is False, str(rp))
    check("S1: risk_paths 只有說好的六個鍵", sorted(rp) == ["hits", "hits_total", "list_changed", "ref", "state", "why"], str(sorted(rp)))
    rh = run(d, "pitfalls", "--diff", f"{base}..HEAD", "--no-lint", "--repo", str(d))
    check("S1: 人讀輸出的 tier 那行也講敏感路徑", any(ln.startswith("tier: high") and "敏感路徑" in ln for ln in rh.stdout.splitlines()), rh.stdout[-400:])
    d2, g2, w2, c2, base2 = _rkp_repo(_rkp_decl("app/src/main/java/shop/payment/**"))
    _rkp_edit(w2, _RKP_KT)
    c2("pay kt")
    data2 = _rkp_run(d2, f"{base2}..HEAD")
    check("S2 前置:沒有命中任何風險型樣", data2.get("claims") == [], str(data2.get("claims"))[:300])
    check("S2: Kotlin 形狀的檔在清單裡 → high、理由有檔名", data2.get("tier") == "high" and _RKP_KT in data2.get("tier_reason", ""), str(data2.get("tier_reason")))
    # 專案有檢查工具設定、不帶 --no-lint 的那個回傳點也接了同一份結果
    w(".lumos/lint.json", "{}")
    m = _load_lumos_inproc()
    full = m._pitfall_diff_collect(f"{base}..HEAD", d, no_lint=False)
    check("S1 前置:走的是有檢查工具設定的那個回傳點", "lint_ran" in full, str(sorted(full)))
    check("S1: 那個回傳點也升 high、也帶 risk_paths", full.get("tier") == "high" and "敏感路徑" in full.get("tier_reason", "")
          and (full.get("risk_paths") or {}).get("hits") == [_RKP_CS], str(full.get("tier_reason")))
    # 修補輪的增量範圍(起點不在主線上):照樣讀分岔點那一版
    _rkp_edit(w2, _RKP_CAT)
    c1 = c2("catalog")
    w2(_RKP_KT, _RKP_FILES[_RKP_KT].replace("return total", "return total - fee"))
    c2("pay again")
    data3 = _rkp_run(d2, f"{c1}..HEAD")
    check("S2: 起點不在主線上的增量範圍,讀的還是分岔點那一版", data3.get("tier") == "high" and (data3.get("risk_paths") or {}).get("ref") == base2,
          str(data3.get("risk_paths")))
    print("  ✓ t_risk_paths_declared_hit_goes_high")


def t_risk_paths_outside_stays_standard():
    """[S3] 只碰清單外的程式檔 → 照舊 standard,理由不含「敏感路徑」。翻紅釘:比對改成一律命中 → 翻紅。"""
    data = _rkp_one(_rkp_decl("src/Payments/**"))
    rp = data.get("risk_paths") or {}
    check("S3: 清單外的改動照舊 standard", data.get("tier") == "standard", str(data.get("tier_reason")))
    check("S3: 理由不含「敏感路徑」、逐字是既有那一句", data.get("tier_reason") == "有程式檔改動、沒命中風險型樣", str(data.get("tier_reason")))
    check("S3: 清單讀到了、沒有命中", rp.get("state") == "ok" and rp.get("hits") == [] and rp.get("hits_total") == 0 and rp.get("list_changed") is False, str(rp))
    print("  ✓ t_risk_paths_outside_stays_standard")


def t_risk_paths_reads_merge_base_version():
    """[S4][S5] 被審分支拿掉清單又改原本命中的檔 → 照分岔點那版判 high;分支才新增清單並改新清單命中的檔 → high、理由說改了清單、
    不列命中的檔(新清單還沒生效)。翻紅釘:改讀範圍終點那一版 → S4 的命中沒了、S5 多出命中。"""
    d, g, w, c, base = _rkp_repo(_rkp_decl("src/Payments/**"))
    w(_RKP_REL, _rkp_decl())
    _rkp_edit(w, _RKP_CS)
    c("drop list + change")
    data = _rkp_run(d, f"{base}..HEAD")
    rp = data.get("risk_paths") or {}
    check("S4: 同一次拿掉清單又改程式 → 照舊清單判 high、命中那支檔", data.get("tier") == "high" and rp.get("hits") == [_RKP_CS], str(rp))
    check("S4: 理由是「改了清單」用分號接命中那一句",
          data.get("tier_reason", "").startswith("改了敏感路徑清單;改到專案宣告的敏感路徑(") and _RKP_CS in data.get("tier_reason", ""), str(data.get("tier_reason")))
    d2, g2, w2, c2, base2 = _rkp_repo(None)
    w2(_RKP_REL, _rkp_decl("src/Payments/**"))
    _rkp_edit(w2, _RKP_CS)
    c2("add list + change")
    data2 = _rkp_run(d2, f"{base2}..HEAD")
    rp2 = data2.get("risk_paths") or {}
    check("S5: 分支才新增清單 → high、理由說改了清單", data2.get("tier") == "high" and "改了敏感路徑清單" in data2.get("tier_reason", ""), str(data2.get("tier_reason")))
    check("S5: 理由不列新清單命中的檔", "PaymentService.cs" not in data2.get("tier_reason", ""), str(data2.get("tier_reason")))
    check("S5: hits 是空的、list_changed 是 true、那一版沒有宣告檔", rp2.get("hits") == [] and rp2.get("list_changed") is True and rp2.get("state") == "missing", str(rp2))
    print("  ✓ t_risk_paths_reads_merge_base_version")


def t_risk_paths_delete_and_rename_count():
    """[S6] 清單內的檔被刪除、或被改名搬到清單外 → high。翻紅釘:改用分級函式收到的增刪行檔清單比 → 純改名那組翻紅。"""
    d, g, w, c, base = _rkp_repo(_rkp_decl("src/Payments/**"))
    g("rm", "-q", _RKP_OLD)
    c("delete")
    data = _rkp_run(d, f"{base}..HEAD")
    check("S6: 刪掉清單內的檔 → high", data.get("tier") == "high" and (data.get("risk_paths") or {}).get("hits") == [_RKP_OLD], str(data.get("risk_paths")))
    d2, g2, w2, c2, base2 = _rkp_repo(_rkp_decl("src/Payments/**"))
    (d2 / "src" / "Misc").mkdir()
    g2("mv", _RKP_OLD, "src/Misc/Old.cs")
    c2("rename out")
    data2 = _rkp_run(d2, f"{base2}..HEAD")
    check("S6: 把清單內的檔改名搬到清單外 → high(舊路徑算改到)",
          data2.get("tier") == "high" and (data2.get("risk_paths") or {}).get("hits") == [_RKP_OLD], str(data2.get("risk_paths")))
    print("  ✓ t_risk_paths_delete_and_rename_count")


_RKP_OLD_JSON_KEYS = ["affected_keys", "arch_alignment", "autoloop_full", "claims", "light_ok", "stack_questions", "stack_questions_applicable",
                     "stack_questions_meta", "suite", "suite_computed", "suite_graph", "suite_reason", "tier", "tier_reason"]


def t_risk_paths_absent_is_silent():
    """[S7][S16] 要讀的那一版沒有宣告檔:別的設定檔壞掉也不升級、輸出沒有敏感路徑字樣;JSON 既有欄位照舊,只多一欄 risk_paths。
    翻紅釘:沒有宣告檔時當成讀不懂 → S7 翻紅;沒放 risk_paths 欄 → S16 翻紅。"""
    d, g, w, c, base = _rkp_repo(None, extra={".lumos/config.json": "{壞"})
    _rkp_edit(w, _RKP_CAT)
    c("change")
    r, data = _rkp_cli(d, f"{base}..HEAD")
    check("S7: 沒有宣告檔、設定檔是壞 JSON → 不升級", data.get("tier") == "standard", str(data.get("tier_reason")) + r.stderr[-300:])
    check("S7: 標準輸出與標準錯誤都沒有「敏感路徑」", "敏感路徑" not in r.stdout + r.stderr, (r.stdout + r.stderr)[-400:])
    rh = run(d, "pitfalls", "--diff", f"{base}..HEAD", "--no-lint", "--repo", str(d))
    check("S7: 人讀輸出也沒有「敏感路徑」", "敏感路徑" not in rh.stdout + rh.stderr, (rh.stdout + rh.stderr)[-400:])
    d2, g2, w2, c2, base2 = _rkp_repo(None)
    _rkp_edit(w2, _RKP_CAT)
    c2("change")
    r2, data2 = _rkp_cli(d2, f"{base2}..HEAD")
    check("S16: 既有欄位一個不少、只多 risk_paths", sorted(data2) == sorted([*_RKP_OLD_JSON_KEYS, "risk_paths"]), str(sorted(data2)))
    check("S16: 既有欄位的值照舊(tier、理由、命中、測試子集)",
          data2.get("tier") == "standard" and data2.get("tier_reason") == "有程式檔改動、沒命中風險型樣" and data2.get("claims") == []
          and data2.get("suite") == "full", str({k: data2.get(k) for k in ("tier", "tier_reason", "claims", "suite")}))
    check("S16: risk_paths 的 state 是 missing、其他格都是空的",
          data2.get("risk_paths") == {"state": "missing", "why": "", "ref": base2, "hits": [], "hits_total": 0, "list_changed": False}, str(data2.get("risk_paths")))
    print("  ✓ t_risk_paths_absent_is_silent")


def t_risk_paths_unreadable_goes_high():
    """[S8][S27] 要讀的那一版的宣告檔讀不懂 → high、理由說讀不懂;只改卷證與自動帳本時不因此升級,多改一支文件檔就升。
    翻紅釘:讀不懂當成沒宣告 → S8 全翻紅;拿掉「只改簿記檔不升」→ S27 第一組翻紅。"""
    many = _rkp_decl(*[f"src/m{i}/**" for i in range(201)])
    cases = {"壞 JSON": "{壞", "paths 不是清單": '{"paths": "src"}', "斜線開頭": _rkp_decl("/abs/**"), "沒有斜線": _rkp_decl("src"),
             "第一段有萬用字元": _rkp_decl("*/pay/**"), "多一個鍵": _rkp_decl("src/a/**", x=1), "201 條": many}
    for name, decl in cases.items():
        data = _rkp_one(decl)
        rp = data.get("risk_paths") or {}
        check(f"S8({name}): high、理由含「讀不懂」", data.get("tier") == "high" and "讀不懂" in data.get("tier_reason", ""), str(data.get("tier_reason")))
        check(f"S8({name}): state 是 unreadable、沒有命中", rp.get("state") == "unreadable" and rp.get("hits") == [], str(rp))
    ok200 = _rkp_one(_rkp_decl(*[f"src/m{i}/**" for i in range(200)]))
    check("S8 邊界:剛好 200 條讀得到、清單外的改動不升", ok200.get("tier") == "standard" and (ok200.get("risk_paths") or {}).get("state") == "ok",
          str(ok200.get("tier_reason")))
    bad_json = _rkp_one("{壞").get("tier_reason") or ""
    check("S8: 理由講是哪一版、講不是 JSON", bad_json.count("分岔點") == 1 and "JSON" in bad_json, bad_json)

    def books(extra_doc):
        d, g, w, c, base = _rkp_repo("{壞", extra={"docs/.governance-log.jsonl": '{"a": 1}\n'})
        w("governance/review-reports/x/r1.md", "# r1\n")
        w("docs/.governance-log.jsonl", '{"a": 1}\n{"a": 2}\n')
        if extra_doc:
            w(extra_doc, "# intro\n")
        c("books")
        return _rkp_run(d, f"{base}..HEAD") if extra_doc == "guide/intro.md" else _rkp_quick(d, f"{base}..HEAD", [])
    b1 = books(None)
    check("S27: 只改卷證資料夾與自動帳本 → 不因敏感路徑升級", b1.get("tier") == "light" and "敏感路徑" not in b1.get("tier_reason", ""), str(b1.get("tier_reason")))
    check("S27: 那一版的狀態照實是 unreadable", (b1.get("risk_paths") or {}).get("state") == "unreadable", str(b1.get("risk_paths")))
    b2 = books("guide/intro.md")
    check("S27: 多改一支文件檔 → high、理由含「讀不懂」", b2.get("tier") == "high" and "讀不懂" in b2.get("tier_reason", ""), str(b2.get("tier_reason")))
    # 帳本住的那兩個資料夾底下、但不是帳本也不在卷證資料夾裡的檔:照樣算改到別的檔
    for other in ("docs/guide.md", "docs/.other-log.jsonl", "governance/notes.md", "governance/review-reports.md", ".lumos/e2e.json"):
        b3 = books(other)
        check(f"S27: 多改一支 {other}(不是帳本、不在卷證資料夾)→ high、理由含「讀不懂」",
              b3.get("tier") == "high" and "讀不懂" in b3.get("tier_reason", ""), str(b3.get("tier_reason")))
    print("  ✓ t_risk_paths_unreadable_goes_high")


def _rkp_orphan(decl):
    """孤兒歷史(跟 main 沒有共同祖先)上兩個提交:第一個帶 decl(None=沒有宣告檔),第二個改型錄那支。回 (d, g, w, c, o1, o2)。"""
    d, g, w, c, base = _rkp_repo(None)
    g("checkout", "-q", "--orphan", "lone")
    if decl is not None:
        w(_RKP_REL, decl)
    o1 = c("orphan root")
    _rkp_edit(w, _RKP_CAT)
    o2 = c("orphan change")
    return d, g, w, c, o1, o2


def t_risk_paths_no_trusted_ref():
    """[S9] 起點跟主線沒有共同祖先:範圍終點那版有不是空的宣告 → high、講算不出分岔點;沒有宣告檔或清單是空的 → 不升;
    淺層複製算不出分岔點 → 理由講淺層;算分岔點時 git 讀不出 → 同樣看終點那一版,終點也讀不出就看工作目錄。
    翻紅釘:算不出時當成沒宣告 → 第一、四組翻紅;空清單也升 → 第三組翻紅。"""
    import subprocess as _sp
    from unittest.mock import patch
    m = _load_lumos_inproc()
    d, g, w, c, o1, o2 = _rkp_orphan(_rkp_decl("src/Payments/**"))
    data = _rkp_run(d, f"{o1}..{o2}")
    rp = data.get("risk_paths") or {}
    check("S9①: 沒有共同祖先、終點版有清單 → high、理由含「算不出」與「敏感路徑」",
          data.get("tier") == "high" and "算不出" in data.get("tier_reason", "") and "敏感路徑" in data.get("tier_reason", ""), str(data.get("tier_reason")))
    check("S9①: 理由講看的是範圍終點那一版", "範圍終點那一版有清單" in data.get("tier_reason", ""), str(data.get("tier_reason")))
    check("S9①: 理由不講淺層;why 是 no-common-ancestor、讀的是終點那一版、不列命中",
          "淺層" not in data.get("tier_reason", "") and rp.get("why") == "no-common-ancestor" and rp.get("ref") == o2 and rp.get("hits") == []
          and rp.get("state") == "ok", str(rp))
    d2, g2, w2, c2, p1, p2 = _rkp_orphan(None)
    data2 = _rkp_quick(d2, f"{p1}..{p2}")
    check("S9②: 終點版沒有宣告檔 → 不升", data2.get("tier") == "standard" and (data2.get("risk_paths") or {}).get("state") == "missing", str(data2.get("tier_reason")))
    d3, g3, w3, c3, q1, q2 = _rkp_orphan(_rkp_decl())
    data3 = _rkp_quick(d3, f"{q1}..{q2}")
    check("S9③: 終點版的清單是空的 → 不升", data3.get("tier") == "standard" and (data3.get("risk_paths") or {}).get("state") == "ok", str(data3.get("tier_reason")))
    d3b, g3b, w3b, c3b, u1, u2 = _rkp_orphan("{壞")
    data3b = _rkp_quick(d3b, f"{u1}..{u2}")
    check("S9: 終點版的宣告檔讀不懂 → high、理由含「讀不懂」與「算不出」",
          data3b.get("tier") == "high" and "讀不懂" in data3b.get("tier_reason", "") and "算不出" in data3b.get("tier_reason", ""), str(data3b.get("tier_reason")))
    # 只提交卷證的範圍:算不出分岔點也不因此升級
    w("governance/review-reports/x/r1.md", "# r1\n")
    o3 = c("books only")
    data_b = _rkp_quick(d, f"{o2}..{o3}", [])
    check("S9: 算不出分岔點、但這次只改卷證 → 不因敏感路徑升級", data_b.get("tier") == "light" and (data_b.get("risk_paths") or {}).get("state") == "ok",
          str(data_b.get("tier_reason")))
    o2 = o3
    # 終點是工作目錄:看工作目錄那支檔
    _rkp_edit(w, _RKP_OLD)
    data_w = _rkp_quick(d, o2)
    check("S9: 終點是工作目錄時看工作目錄的宣告檔", data_w.get("tier") == "high" and (data_w.get("risk_paths") or {}).get("ref") == "worktree",
          str(data_w.get("risk_paths")))
    # 第四組:深度 1 的淺層複製再單獨抓主線——兩邊其實有共同祖先,但算分岔點回的結果跟沒有共同祖先一樣
    src, sg, sw, sc, sbase = _rkp_repo(_rkp_decl("src/Payments/**"))
    _rkp_edit(sw, _RKP_OLD)
    sc("feat work")
    sg("checkout", "-q", "main")
    sw("src/Misc/Other.cs", "class Other {}\n")
    sc("main moves on")
    dst = Path(tempfile.mkdtemp(prefix="gctl-rp-shallow-")) / "clone"
    _sp.run(["git", "clone", "-q", "--depth", "1", "--branch", "feat", f"file://{src}", str(dst)], capture_output=True)
    sh = lambda *a: _sp.run(["git", "-C", str(dst), *a], capture_output=True, text=True)
    sh("config", "user.email", "t@t.t"); sh("config", "user.name", "t")
    sh("fetch", "-q", "--depth", "1", "origin", "main:main")
    tip = sh("rev-parse", "HEAD").stdout.strip()
    (dst / _RKP_CAT).write_text(_RKP_FILES[_RKP_CAT].replace("return total", "return total + fee"), encoding="utf-8")
    sh("commit", "-qam", "change")
    check("S9④ 前置:本機是淺層複製、有本機 main、算分岔點回 1",
          sh("rev-parse", "--is-shallow-repository").stdout.strip() == "true" and sh("rev-parse", "--verify", "-q", "main").returncode == 0
          and sh("merge-base", tip, "main").returncode == 1, sh("merge-base", tip, "main").stderr)
    data4 = _rkp_run(dst, f"{tip}..HEAD")
    check("S9④: 淺層複製算不出分岔點 → high、理由含「淺層」", data4.get("tier") == "high" and "淺層" in data4.get("tier_reason", ""), str(data4.get("tier_reason")))
    check("S9④: why 是 shallow", (data4.get("risk_paths") or {}).get("why") == "shallow", str(data4.get("risk_paths")))
    # 淺層複製、但分岔點算得出來(本機 main 指到淺層的那個頂端):照常讀分岔點那一版,不講淺層
    main_was = sh("rev-parse", "main").stdout.strip()
    sh("branch", "-f", "main", tip)
    data4c = _rkp_quick(dst, f"{tip}..HEAD")
    check("S9④: 淺層複製但算得出分岔點 → 照常逐條比(清單外不升、why 是空的)",
          data4c.get("tier") == "standard" and (data4c.get("risk_paths") or {}).get("why") == "" and (data4c.get("risk_paths") or {}).get("ref") == tip,
          str(data4c.get("risk_paths")))
    sh("branch", "-f", "main", main_was)

    def shallow_times_out(root, timeout=None):
        raise _sp.TimeoutExpired("git", timeout)
    with patch.object(m, "_git_is_shallow", shallow_times_out):
        data4b = _rkp_quick(dst, f"{tip}..HEAD")
    check("S9④: 判淺層逾時當成不是淺層(照沒有共同祖先講)",
          data4b.get("tier") == "high" and (data4b.get("risk_paths") or {}).get("why") == "no-common-ancestor", str(data4b.get("risk_paths")))
    # 算分岔點時 git 讀不出
    real = m._lens_git

    def no_mb(root, *a, **k):
        return None if a and a[0] == "merge-base" else real(root, *a, **k)
    e, eg, ew, ec, ebase = _rkp_repo(_rkp_decl("src/Payments/**"))
    _rkp_edit(ew, _RKP_CAT)
    ehead = ec("change")
    with patch.object(m, "_lens_git", no_mb):
        data5 = _rkp_quick(e, f"{ebase}..{ehead}")
    check("S9: 算分岔點時 git 讀不出、終點版有清單 → high、理由含「算不出」、why 是 git-failed",
          data5.get("tier") == "high" and "算不出" in data5.get("tier_reason", "") and (data5.get("risk_paths") or {}).get("why") == "git-failed"
          and (data5.get("risk_paths") or {}).get("ref") == ehead, str(data5.get("risk_paths")))
    shows = []

    def no_mb_no_tree(root, *a, **k):
        if a and a[0] == "show" and any(_RKP_REL in str(x) for x in a):
            shows.append(a)
        return None if a and (a[0] == "merge-base" or ("ls-tree" in a and _RKP_REL in a)) else real(root, *a, **k)
    with patch.object(m, "_lens_git", no_mb_no_tree):
        data6 = _rkp_quick(e, f"{ebase}..{ehead}")
    rp6 = data6.get("risk_paths") or {}
    check("S9: 看終點那一版時 git 又失敗 → 看工作目錄那支檔(有清單 → high)", data6.get("tier") == "high" and rp6.get("ref") == "worktree" and rp6.get("state") == "ok", str(rp6))
    check("S9: 理由講看的是工作目錄", "工作目錄有清單" in data6.get("tier_reason", ""), str(data6.get("tier_reason")))
    check("S9: 預檢的 git 失敗就不往下讀內容", shows == [], str(shows)[:200])
    (e / _RKP_REL).write_text(_rkp_decl(), encoding="utf-8")
    with patch.object(m, "_lens_git", no_mb_no_tree):
        data7 = _rkp_quick(e, f"{ebase}..{ehead}")
    check("S9: 工作目錄那支是空清單 → 不升", data7.get("tier") == "standard", str(data7.get("tier_reason")))
    (e / _RKP_REL).unlink()
    with patch.object(m, "_lens_git", no_mb_no_tree):
        data8 = _rkp_quick(e, f"{ebase}..{ehead}")
    check("S9: 工作目錄沒有宣告檔 → 不升", data8.get("tier") == "standard" and (data8.get("risk_paths") or {}).get("state") == "missing", str(data8.get("risk_paths")))
    # 有分岔點、但讀那一版的宣告檔時 git 失敗:同樣改看終點那一版
    seen = []

    def tree_fails_once(root, *a, **k):
        if "ls-tree" in a and _RKP_REL in a:
            seen.append(a)
            if len(seen) == 1:
                return None
        return real(root, *a, **k)
    f, fg, fw, fc, fbase = _rkp_repo(_rkp_decl("src/Payments/**"))
    _rkp_edit(fw, _RKP_CAT)
    fhead = fc("change")
    with patch.object(m, "_lens_git", tree_fails_once):
        data9 = _rkp_quick(f, f"{fbase}..{fhead}")
    check("S9: 讀可信版本的宣告檔時 git 失敗 → 改看終點那一版(有清單 → high、不逐條比)",
          data9.get("tier") == "high" and "算不出" not in data9.get("tier_reason", "") and "讀不出" in data9.get("tier_reason", "")
          and (data9.get("risk_paths") or {}).get("ref") == fhead and (data9.get("risk_paths") or {}).get("hits") == []
          and (data9.get("risk_paths") or {}).get("why") == "git-failed", str(data9.get("tier_reason")) + str(data9.get("risk_paths")))
    print("  ✓ t_risk_paths_no_trusted_ref")


_RKP_RESIDUAL_INDEX = ('{"version": 1, "entries": [{"node": "Systems/S", "fp": "x", "residuals": ["Projects/a_計劃#d12"], '
                      '"about_code": ["a.py"], "test_files": []}]}')


def t_risk_paths_reason_joins_residual():
    """[S10][S42] 殘留與敏感路徑同時命中 → 理由兩種都有;沒有敏感路徑理由時殘留加風險型樣的理由句逐字不變;
    敏感路徑加風險型樣 → 敏感路徑那一句後面接「另命中風險型樣或新告警」。翻紅釘:殘留命中時提早回傳 → S10 少了敏感路徑。"""
    base_files = {"a.py": "def a():\n    return 1\n", "tools/io.py": "def load(path):\n    return path\n",
                  "governance/residual-index.json": _RKP_RESIDUAL_INDEX}
    risky = "def load(path):\n    fh = open(path)\n    return fh\n"
    d, g, w, c, base = _rkp_repo(_rkp_decl("src/Payments/**"), extra=base_files)
    w("a.py", "def a():\n    return 3\n")
    _rkp_edit(w, _RKP_CS)
    c("both")
    data = _rkp_run(d, f"{base}..HEAD")
    why = data.get("tier_reason", "")
    check("S10: 殘留與敏感路徑同時命中 → high、兩種理由都有", data.get("tier") == "high" and "殘留" in why and "敏感路徑" in why, why)
    check("S10: 殘留理由在前、敏感路徑用分號接在後、沒有多接風險型樣那句",
          why == "改到帶殘留合約守的程式(a.py;那幾型壞法測試抓不到,要靠代碼審);改到專案宣告的敏感路徑("
          + _RKP_CS + f";清單讀的是跟主線分岔點 {base[:12]} 那一版)", why)
    d1, g1, w1, c1, base1 = _rkp_repo(None, extra=base_files)
    w1("a.py", "def a():\n    return 3\n")
    w1("tools/io.py", risky)
    c1("residual + pattern")
    data1 = _rkp_run(d1, f"{base1}..HEAD")
    check("S42 前置:那一行命中既有風險型樣", any(x.get("file") == "tools/io.py" for x in data1.get("claims") or []), str(data1.get("claims"))[:300])
    check("S42①: 沒有宣告檔時殘留加風險型樣的理由句逐字不變",
          data1.get("tier_reason") == "改到帶殘留合約守的程式(a.py;那幾型壞法測試抓不到,要靠代碼審);另命中風險型樣或新告警", str(data1.get("tier_reason")))
    d2, g2, w2, c2, base2 = _rkp_repo(_rkp_decl("src/Payments/**"), extra={"tools/io.py": base_files["tools/io.py"]})
    _rkp_edit(w2, _RKP_CS)
    w2("tools/io.py", risky)
    c2("list hit + pattern")
    data2 = _rkp_run(d2, f"{base2}..HEAD")
    why2 = data2.get("tier_reason", "")
    check("S42②: 敏感路徑加風險型樣 → 以敏感路徑那一句開頭、以「;另命中風險型樣或新告警」結尾",
          data2.get("tier") == "high" and why2.startswith("改到專案宣告的敏感路徑(") and why2.endswith(";另命中風險型樣或新告警"), why2)
    d3, g3, w3, c3, base3 = _rkp_repo(_rkp_decl("src/Payments/**"), extra={"tools/io.py": base_files["tools/io.py"]})
    w3("tools/io.py", risky)
    c3("pattern only")
    data3 = _rkp_run(d3, f"{base3}..HEAD")
    check("S42: 有清單但沒命中、只命中風險型樣 → 理由逐字是既有那一句", data3.get("tier_reason") == "命中風險型樣或新告警", str(data3.get("tier_reason")))
    print("  ✓ t_risk_paths_reason_joins_residual")


def t_risk_paths_reason_escapes_names():
    """[S15] 命中的檔名含雙向覆寫字元或看不見的填充字 → 理由句印成看得見的跳脫寫法。翻紅釘:理由句原樣放檔名、或用預設的跳脫(認不出填充字)→ 翻紅。"""
    d, g, w, c, base = _rkp_repo(_rkp_decl("src/Payments/**"))
    w("src/Payments/a\u202eb.cs", "class A {}\n")
    w("src/Payments/c\u3164d.cs", "class C {}\n")
    c("odd names")
    data = _rkp_run(d, f"{base}..HEAD")
    why = data.get("tier_reason", "")
    check("S15 前置:兩支都命中", (data.get("risk_paths") or {}).get("hits_total") == 2, str(data.get("risk_paths")))
    check("S15: 理由句含兩個跳脫寫法", "\\u202e" in why and "\\u3164" in why, why)
    check("S15: 理由句不含那兩個字元本身", "\u202e" not in why and "\u3164" not in why, repr(why))
    check("S15: JSON 的 hits 也是跳脫後的寫法", (data.get("risk_paths") or {}).get("hits") == ["src/Payments/a\\u202eb.cs", "src/Payments/c\\u3164d.cs"],
          repr((data.get("risk_paths") or {}).get("hits")))
    print("  ✓ t_risk_paths_reason_escapes_names")


def t_risk_paths_empty_tree_reads_head():
    """[S19] 範圍起點是空樹:照終點那版的清單逐條比(命中 → high、列出那支檔、不算改清單);終點版是空清單 → 不升。
    翻紅釘:空樹起點也算「改清單本身」→ 第二組翻紅;空樹起點當成沒宣告 → 第一組翻紅。"""
    d, g, w, c, head = _rkp_repo(_rkp_decl("src/Payments/**"), branch=False)
    data = _rkp_run(d, f"{_RKP_EMPTY_TREE}..{head}")
    rp = data.get("risk_paths") or {}
    check("S19①: 空樹起點、終點版有清單並有清單內的檔 → high", data.get("tier") == "high" and "敏感路徑" in data.get("tier_reason", ""), str(data.get("tier_reason")))
    check("S19①: hits 含那支檔、list_changed 是 false、why 是 no-base、讀的是終點那一版",
          _RKP_CS in (rp.get("hits") or []) and rp.get("list_changed") is False and rp.get("why") == "no-base" and rp.get("ref") == head, str(rp))
    check("S19①: 理由不說改了清單、講讀的是終點那一版", "改了敏感路徑清單" not in data.get("tier_reason", "") and "空樹" in data.get("tier_reason", ""), str(data.get("tier_reason")))
    # 範圍寫成單一個空樹(終點是工作目錄):讀工作目錄那支檔
    w(_RKP_REL, _rkp_decl())
    datam = _rkp_quick(d, _RKP_EMPTY_TREE, [_RKP_CS])
    check("S19: 空樹起點、終點是工作目錄、本機有主線 → 工作目錄改成空清單也照主線頂端那版的清單升",
          datam.get("tier") == "high" and (datam.get("risk_paths") or {}).get("ref") == "worktree" and "主線頂端" in datam.get("tier_reason", ""),
          str(datam.get("tier_reason")))
    g("branch", "-m", "main", "trunk")
    dataw = _rkp_quick(d, _RKP_EMPTY_TREE, [_RKP_CS])
    check("S19: 空樹起點、終點是工作目錄、本機沒有主線 → 讀工作目錄那支檔(改成空清單就不升)", dataw.get("tier") == "standard"
          and (dataw.get("risk_paths") or {}).get("ref") == "worktree" and (dataw.get("risk_paths") or {}).get("state") == "ok", str(dataw.get("risk_paths")))
    d2, g2, w2, c2, head2 = _rkp_repo(_rkp_decl(), branch=False)
    data2 = _rkp_run(d2, f"{_RKP_EMPTY_TREE}..{head2}")
    check("S19②: 終點版是空清單 → 不升", data2.get("tier") == "standard" and (data2.get("risk_paths") or {}).get("list_changed") is False, str(data2.get("tier_reason")))
    print("  ✓ t_risk_paths_empty_tree_reads_head")


def t_risk_paths_names_unknown_goes_high():
    """[S20] 清單讀到了而且不是空的、列改動檔名的 git 指令失敗 → high、理由說列不出;清單是空的就不升。
    翻紅釘:列不出時當成沒改到 → 翻紅。"""
    import subprocess as _sp
    from unittest.mock import patch
    m = _load_lumos_inproc()
    real = _sp.run
    for label, fake_kind in (("回非零", "rc"), ("逾時", "timeout")):
        def fake(cmd, *a, _kind=fake_kind, **k):
            if isinstance(cmd, list) and "--name-only" in cmd and "--ignore-submodules=none" in cmd:
                if _kind == "timeout":
                    raise _sp.TimeoutExpired(cmd, 1)
                return _sp.CompletedProcess(cmd, 128, "", "boom")
            return real(cmd, *a, **k)
        d, g, w, c, base = _rkp_repo(_rkp_decl("src/Payments/**"))
        _rkp_edit(w, _RKP_CAT)
        c("change")
        with patch.object(m.subprocess, "run", fake):
            data = _rkp_run(d, f"{base}..HEAD")
        check(f"S20({label}): 列不出改了哪些檔 → high、理由含「列不出」與「敏感路徑」",
              data.get("tier") == "high" and "列不出" in data.get("tier_reason", "") and "敏感路徑" in data.get("tier_reason", ""), str(data.get("tier_reason")))
    d2, g2, w2, c2, base2 = _rkp_repo(_rkp_decl())
    _rkp_edit(w2, _RKP_CAT)
    c2("change")
    with patch.object(m.subprocess, "run", fake):
        data2 = _rkp_run(d2, f"{base2}..HEAD")
    check("S20: 清單是空的、列不出檔名 → 不升", data2.get("tier") == "standard", str(data2.get("tier_reason")))
    d4, g4, w4, c4, base4 = _rkp_repo("{壞")
    _rkp_edit(w4, _RKP_CAT)
    c4("change")
    with patch.object(m.subprocess, "run", fake):
        data4 = _rkp_quick(d4, f"{base4}..HEAD")
    check("S20: 宣告檔讀不懂、列不出檔名 → 當成有改到別的檔、high、理由含「讀不懂」",
          data4.get("tier") == "high" and "讀不懂" in data4.get("tier_reason", ""), str(data4.get("tier_reason")))
    d5, g5, w5, c5, base5 = _rkp_repo(None, extra={"a.py": "def a():\n    return 1\n", "governance/residual-index.json": _RKP_RESIDUAL_INDEX})
    _rkp_edit(w5, _RKP_CAT)
    c5("change")
    with patch.object(m, "_diff_changed_names", lambda root, rng: None):
        why5 = m._residual_tier_reasons(m._residual_tier_hits(d5, f"{base5}..HEAD"))
    check("S20: 殘留分級列檔名叫的是同一支共用函式(換成失敗 → 殘留那邊也說列不出)", any("列不出這次改了哪些檔" in x for x in why5), str(why5))
    d3, g3, w3, c3, base3 = _rkp_repo(None)
    _rkp_edit(w3, _RKP_CAT)
    c3("change")
    with patch.object(m.subprocess, "run", fake):
        data3 = _rkp_run(d3, f"{base3}..HEAD")
    check("S20: 沒有宣告檔、列不出檔名 → 不升、不算改了清單",
          data3.get("tier") == "standard" and (data3.get("risk_paths") or {}).get("list_changed") is False, str(data3.get("risk_paths")))
    print("  ✓ t_risk_paths_names_unknown_goes_high")


def t_risk_paths_matches_any_file_kind():
    """[S21] 清單內的測試檔、文件檔照樣算;檔名用分解形式的 Unicode、樣式用合成形式也比得到。
    翻紅釘:比清單前先濾掉測試與文件 → 前兩組翻紅;路徑不轉 NFC → 第三組翻紅。"""
    import unicodedata as _ud
    for rel in ("src/Payments/tests/PayTests.cs", "src/Payments/README.md"):
        d, g, w, c, base = _rkp_repo(_rkp_decl("src/Payments/**"))
        w(rel, "// x\n")
        c("add")
        data = _rkp_run(d, f"{base}..HEAD")
        check(f"S21: 清單內的 {rel.rsplit('/', 1)[1]} → high", data.get("tier") == "high" and (data.get("risk_paths") or {}).get("hits") == [rel], str(data.get("risk_paths")))
    nfc_dir, nfd_dir = _ud.normalize("NFC", "src/付款é"), _ud.normalize("NFD", "src/付款é")
    d, g, w, c, base = _rkp_repo(_rkp_decl(nfc_dir + "/**"))
    check("S21 前置:兩種寫法的位元組不同", nfc_dir != nfd_dir, "")
    check("S21 前置:分解形式的路徑寫進索引", _rkp_index_put(d, "100644", _rkp_blob(d, b"class A {}\n"), nfd_dir + "/A.cs"), "")
    g("commit", "-qm", "nfd path")
    names = g("-c", "core.quotePath=false", "diff", "--name-only", f"{base}..HEAD").stdout
    check("S21 前置:改動檔名真的是分解形式", nfd_dir + "/A.cs" in names and nfc_dir + "/A.cs" not in names, repr(names))
    data = _rkp_run(d, f"{base}..HEAD")
    check("S21: 分解形式的檔名對合成形式的樣式 → high", data.get("tier") == "high" and (data.get("risk_paths") or {}).get("hits_total") == 1, str(data.get("risk_paths")))
    # 樣式用分解形式寫、檔名是合成形式:樣式也轉 NFC
    d2, g2, w2, c2, base2 = _rkp_repo(_rkp_decl(nfd_dir + "/**"))
    check("S21 前置:合成形式的路徑寫進索引", _rkp_index_put(d2, "100644", _rkp_blob(d2, b"class A {}\n"), nfc_dir + "/A.cs"), "")
    g2("commit", "-qm", "nfc path")
    data2 = _rkp_run(d2, f"{base2}..HEAD")
    check("S21: 樣式用分解形式寫也比得到", data2.get("tier") == "high" and (data2.get("risk_paths") or {}).get("hits_total") == 1, str(data2.get("risk_paths")))
    print("  ✓ t_risk_paths_matches_any_file_kind")


def t_risk_paths_shared_glob_rule_keeps_arch_targets():
    """[S23] 「要有斜線、第一段不含萬用字元」抽成共用函式後,目標架構宣告照舊整份不用並印同一句警告;敏感路徑叫的是同一支。
    翻紅釘:抽出時把判斷寫反、或兩邊各寫一份 → 翻紅。"""
    from unittest.mock import patch
    m = _load_lumos_inproc()
    warn = "arch_targets 第 1 條的 path 太寬或有控制字元(第一段要是寫死的資料夾名、而且至少兩段);這次整份不用,全部照鄰居審"
    for pat in ("src", "*/pay/**", "**/*.cs", "s?c/pay/**", "[ab]/pay/**", "**", "src\u202e/pay/**"):
        rules, warns = m._arch_targets_config({"arch_targets": [{"path": pat, "node": "none"}]})
        check(f"S23: 目標架構宣告 {pat!r} 照舊整份不用、同一句警告", rules == [] and warns == [warn], str((rules, warns)))
    rules, warns = m._arch_targets_config({"arch_targets": [{"path": "src/pay/**", "node": "none"}, {"path": "app/*/x.cs", "node": "none"}]})
    check("S23: 合法的目標架構宣告照舊收", rules == [("src/pay/**", "none"), ("app/*/x.cs", "none")] and warns == [], str((rules, warns)))
    check("S23: 共用函式自己的判法(沒有斜線、第一段有萬用字元算太寬)",
          [m._glob_too_wide(p) for p in ("src", "*/a", "a?/b", "[a]/b", "src/a", "src/*")] == [True, True, True, True, False, False], "")
    with patch.object(m, "_glob_too_wide", lambda pat: True):
        rules, warns = m._arch_targets_config({"arch_targets": [{"path": "src/pay/**", "node": "none"}]})
        paths, err = m._risk_paths_shape({"paths": ["src/Payments/**"]})
    check("S23: 目標架構與敏感路徑叫的是同一支共用函式", rules == [] and warns == [warn] and paths is None and "第一段" in (err or ""), str((rules, warns, paths, err)))
    print("  ✓ t_risk_paths_shared_glob_rule_keeps_arch_targets")


def t_risk_paths_prepush_high_text_neutral():
    """[S25] 推送前掛鉤遇到 high 印的固定句不講「程式碼裡有高風險寫法」(靠敏感路徑升級時那句講錯原因),改請人看下面列的理由;
    下一行「命中的地方列在下面」與那次分級呼叫照留。翻紅釘:固定句改回原樣 → 翻紅。"""
    txt = (Path(GRAPHCTL).resolve().parent / "hooks" / "pre-push").read_text(encoding="utf-8")
    check("S25: 掛鉤原文不含「程式碼裡有高風險寫法」", "程式碼裡有高風險寫法" not in txt, "")
    lines = txt.split("\n")
    idx = [i for i, ln in enumerate(lines) if ln.strip() == 'echo "命中的地方列在下面:"']
    check("S25 前置:「命中的地方列在下面」那行只有一處", len(idx) == 1, str(idx))
    prev = lines[idx[0] - 1] if idx else ""
    check("S25: 它上一行是 high 的提示句、含「理由」與 tier=high", prev.strip().startswith('echo "提醒:') and "理由" in prev and "tier=high" in prev, prev)
    check("S25: 提示句不舉寫法當原因", "寫法" not in prev, prev)
    nxt = lines[idx[0] + 1] if idx else ""
    check("S25: 下一行照舊是那次分級指令呼叫", 'pitfalls --diff "$_brange" --no-lint --repo "$REPO_ROOT"' in nxt, nxt)
    print("  ✓ t_risk_paths_prepush_high_text_neutral")


def t_risk_paths_glob_semantics():
    """[S28] 開頭雙星號加資料夾名照任意深度命中、結尾帶斜線的資料夾寫法照整個資料夾命中;中間有雙星號、雙星號黏著別的字、
    方括號、連續斜線、兩個點的一段、開頭雙星號後面直接接萬用字元 → 讀不懂。翻紅釘:逐項拿掉樣式檢查 → 對應那組翻紅。"""
    m = _load_lumos_inproc()
    d, g, w, c, base = _rkp_repo(_rkp_decl("**/Payments/**"))
    w("mod/a/Payments/X.cs", "class X {}\n")
    c("deep")
    data = _rkp_run(d, f"{base}..HEAD")
    check("S28①: **/Payments/** 照任意深度命中", data.get("tier") == "high" and "敏感路徑" in data.get("tier_reason", "")
          and (data.get("risk_paths") or {}).get("hits") == ["mod/a/Payments/X.cs"], str(data.get("tier_reason")))
    d, g, w, c, base = _rkp_repo(_rkp_decl("src/Payments/"))
    w("src/Payments/sub/X.cs", "class X {}\n")
    c("sub")
    data = _rkp_run(d, f"{base}..HEAD")
    check("S28②: 結尾帶斜線的資料夾寫法照整個資料夾命中", data.get("tier") == "high" and "敏感路徑" in data.get("tier_reason", "")
          and (data.get("risk_paths") or {}).get("hits") == ["src/Payments/sub/X.cs"], str(data.get("tier_reason")))
    for pat in ("src/**/Payments/**", "web/app/[locale]/pay/**", "**/*.cs", "src/Payments/***", "src/Pay**/x", "src//Payments/**", "src/../Payments/**"):
        data = _rkp_one(_rkp_decl(pat))
        check(f"S28({pat}): 讀不懂 → high、理由含「讀不懂」", data.get("tier") == "high" and "讀不懂" in data.get("tier_reason", "")
              and (data.get("risk_paths") or {}).get("state") == "unreadable", str(data.get("tier_reason")))
    # 形狀檢查逐項(單元):每一種不收的寫法各一條、訊息講第幾條;合法的照收並正規化
    bad = ["src/**/Payments/**", "src/Pay**/x", "src/Payments/***", "**/**/x/y", "src//Payments/**", "src/../Payments/**", "src/Payments/..",
           "web/app/[locale]/pay/**", "web/app/x]/pay/**", "**/*.cs", "**", "**/src", " src/Payments/**", "src/Payments/** ", "src\\Payments\\**",
           "./src/Payments/**", "", "src/Pay\u202ements/**", "**x/Payments/**", "src/Payments/**/", "src/Pay\\ments/**", "web/app/[x/pay/**",
           "src/a{/b", "   "]
    for pat in bad:
        paths, err = m._risk_paths_shape({"paths": ["src/ok/**", pat]})
        check(f"S28 單元({pat!r}): 不收、訊息講第 2 條", paths is None and "第 2 條" in (err or ""), str((paths, err)))
    check("S28 單元:不是字串的一條不收", m._risk_paths_shape({"paths": [3]})[0] is None, "")
    check("S28 單元:中間雙星號的訊息講怎麼改寫", "**/" in (m._risk_paths_shape({"paths": ["src/**/Payments/**"]})[1] or ""), "")
    paths, err = m._risk_paths_shape({"paths": ["**/Payments/**", "src/Payments/", "libs/pay", "src/*/Pay?ent/**", "**/a/b"]})
    check("S28 單元:合法寫法照收,資料夾寫法補成雙星號,結尾不是 /** 的多一條底下的寫法(S70)",
          paths == ["**/Payments/**", "**/Payments", "src/Payments/**", "src/Payments", "libs/pay", "libs/pay/**", "src/*/Pay?ent/**", "src/*/Pay?ent",
                   "**/a/b", "**/a/b/**"] and err is None,
          str((paths, err)))
    print("  ✓ t_risk_paths_glob_semantics")


def t_risk_paths_single_rev_range():
    """[S29] 範圍寫成沒有兩個點的單一版本(終點是工作目錄):照那個版本當起點正常判。翻紅釘:只認 A..B 的寫法 → 翻紅。"""
    d, g, w, c, base = _rkp_repo(_rkp_decl("src/Payments/**"), branch=False)
    _rkp_edit(w, _RKP_CS)
    data = _rkp_run(d, "HEAD")
    rp = data.get("risk_paths") or {}
    check("S29: 單一版本範圍、未提交的改動 → high、理由含「敏感路徑」", data.get("tier") == "high" and "敏感路徑" in data.get("tier_reason", ""), str(data.get("tier_reason")))
    check("S29: 理由不含「算不出」、命中那支檔、讀的是分岔點那一版", "算不出" not in data.get("tier_reason", "") and rp.get("hits") == [_RKP_CS]
          and rp.get("why") == "" and rp.get("ref") == base, str(rp))
    print("  ✓ t_risk_paths_single_rev_range")


def t_risk_paths_no_mainline_reads_base():
    """[S30] 本機沒有 main 也沒有 master:讀起點那一版,命中 → high、理由講本機沒有主線。翻紅釘:沒有主線時不讀宣告 → 翻紅。"""
    m = _load_lumos_inproc()
    d, g, w, c, base = _rkp_repo(_rkp_decl("src/Payments/**"))
    g("branch", "-m", "main", "trunk")
    w(_RKP_REL, _rkp_decl())
    mid = c("branch drops list")
    _rkp_edit(w, _RKP_CS)
    c("pay")
    check("S30 前置:本機沒有 main 與 master", g("rev-parse", "--verify", "-q", "main").returncode != 0 and g("rev-parse", "--verify", "-q", "master").returncode != 0, "")
    data = _rkp_run(d, f"{base}..HEAD")
    rp = data.get("risk_paths") or {}
    check("S30: 沒有主線、起點版有清單並改到清單內的檔 → high", data.get("tier") == "high" and "敏感路徑" in data.get("tier_reason", ""), str(data.get("tier_reason")))
    check("S30: 理由講本機沒有主線、why 是 no-mainline、讀的是起點", "本機沒有主線" in data.get("tier_reason", "") and rp.get("why") == "no-mainline"
          and rp.get("ref") == base and rp.get("hits") == [_RKP_CS], str(rp))
    data2 = _rkp_run(d, f"{mid}..HEAD")
    check("S30: 起點那版的清單是空的 → 讀到的就是空清單、不升(分兩次推送的已知限制)",
          data2.get("tier") == "standard" and (data2.get("risk_paths") or {}).get("why") == "no-mainline", str(data2.get("risk_paths")))
    # 既有呼叫端不帶新參數時回的還是兩格;帶了才多回原因碼
    check("S30: _trusted_decl_ref 預設照舊回兩格", m._trusted_decl_ref(d, base) == (base, None), str(m._trusted_decl_ref(d, base)))
    check("S30: 開新參數時沒有主線那一格回 no-mainline", m._trusted_decl_ref(d, base, why_text={}, with_why=True) == (base, None, "no-mainline"),
          str(m._trusted_decl_ref(d, base, why_text={}, with_why=True)))
    check("S30: 不讀起點的呼叫端開新參數也拿得到原因碼",
          m._trusted_decl_ref(d, base, no_mainline_reads_base=False, with_why=True) == (None, None, "no-mainline"),
          str(m._trusted_decl_ref(d, base, no_mainline_reads_base=False, with_why=True)))
    g("branch", "-m", "trunk", "main")
    check("S30: 有分岔點時原因碼是空的", m._trusted_decl_ref(d, base, with_why=True) == (base, None, None), str(m._trusted_decl_ref(d, base, with_why=True)))
    print("  ✓ t_risk_paths_no_mainline_reads_base")


def t_risk_paths_file_shapes():
    """[S31][S45] 宣告檔的形狀與種類:空物件、paths 是 null、不是 UTF-8、超過大小上限、符號連結、子模組、資料夾 → 讀不懂;
    開頭帶 BOM 的合法宣告讀得到;超過大小上限的那一版不讀內容;單獨一個點的一段、開頭驚嘆號、大括號 → 讀不懂。
    翻紅釘:逐項拿掉預檢或形狀檢查 → 對應那組翻紅。"""
    import os as _os
    from unittest.mock import patch
    m = _load_lumos_inproc()
    big = '{"paths": ["src/Payments/**"]' + " " * (300 * 1024) + "}"
    for name, decl in (("空物件", "{}"), ("paths 是 null", '{"paths": null}'), ("不是 UTF-8", b'{"paths": ["src/Pay\xffments/**"]}'), ("300 KiB", big),
                       ("頂層是清單", '["src/Payments/**"]')):
        data = _rkp_one(decl)
        check(f"S31({name}): high、理由含「讀不懂」", data.get("tier") == "high" and "讀不懂" in data.get("tier_reason", "")
              and (data.get("risk_paths") or {}).get("state") == "unreadable", str(data.get("tier_reason")))
    d, g, w, c, base = _rkp_repo(b"\xef\xbb\xbf" + _rkp_decl("src/Payments/**").encode("utf-8"))
    w("src/Payments/A.cs", "class A {}\n")
    c("add")
    data = _rkp_run(d, f"{base}..HEAD")
    check("S31(BOM): 開頭帶 BOM 的合法宣告讀得到 → high、理由含「敏感路徑」、不含「讀不懂」",
          data.get("tier") == "high" and "敏感路徑" in data.get("tier_reason", "") and "讀不懂" not in data.get("tier_reason", "")
          and (data.get("risk_paths") or {}).get("hits") == ["src/Payments/A.cs"], str(data.get("tier_reason")))
    # 300 KiB 那一版:讀宣告內容的 git 呼叫次數是 0
    d, g, w, c, base = _rkp_repo(big)
    real = m._lens_git
    shows = []

    def counting(root, *a, **k):
        if a and a[0] == "show" and any(_RKP_REL in str(x) for x in a):
            shows.append(a)
        return real(root, *a, **k)
    with patch.object(m, "_lens_git", counting):
        got = m._risk_paths_at(d, base)
    check("S31(300 KiB): 算讀不懂、沒有把內容讀進來", got[0] == [] and got[1] == "unreadable" and shows == [], str((got[1], got[2], len(shows))))
    with patch.object(m, "_lens_git", counting):
        m._risk_paths_at(_rkp_repo(_rkp_decl("src/Payments/**"))[0], "main")
    check("S31 前置:大小沒超過時那個計數真的數得到讀內容的呼叫", len(shows) == 1, str(len(shows)))
    dd, gg, ww, cc, bb = _rkp_repo(None, branch=False)
    exec_decl = _rkp_decl("src/Payments/**").encode("utf-8")
    check("S31 前置:可執行位元的宣告檔寫進索引", _rkp_index_put(dd, "100755", _rkp_blob(dd, exec_decl), _RKP_REL), "")
    gg("commit", "-qm", "exec bit")
    check("S31: 模式 100755 也是一般檔案、讀得到", m._risk_paths_at(dd, "HEAD") == (["src/Payments/**", "src/Payments"], "ok", ""), str(m._risk_paths_at(dd, "HEAD")))
    check("S31: 預檢回種類、物件編號與大小", m._git_path_precheck(dd, "HEAD", _RKP_REL) == ("file", _rkp_blob(dd, exec_decl), len(exec_decl)),
          str(m._git_path_precheck(dd, "HEAD", _RKP_REL)))
    check("S31: 那一版沒有這個路徑 → missing", m._git_path_precheck(dd, bb, _RKP_REL) == ("missing", None, None), str(m._git_path_precheck(dd, bb, _RKP_REL)))
    check("S31: 版本讀不到(git 回非零)→ 預檢回 None、狀態是 git-failed,不當成那版沒有",
          m._git_path_precheck(dd, "no-such-rev", _RKP_REL) is None and m._risk_paths_at(dd, "no-such-rev")[1] == "git-failed", str(m._risk_paths_at(dd, "no-such-rev")))
    for label, fake_size in (("逾時", None), ("回非零", subprocess.CompletedProcess([], 1, "", "x"))):
        def no_size(root, *a, _r=fake_size, **k):
            return _r if a and a[0] == "cat-file" and "-s" in a else real(root, *a, **k)
        with patch.object(m, "_lens_git", no_size):
            got = m._risk_paths_at(dd, "HEAD")
        check(f"S31: 查大小時 git {label} → git-failed、不往下讀", got[1] == "git-failed", str(got))
    limit = m._RISK_PATHS_MAX_BYTES
    head = '{"paths": ["src/Payments/**"]'
    check("S31 前置:大小上限是 256 KiB、條數上限是 200", limit == 256 * 1024 and m._RISK_PATHS_MAX_PATTERNS == 200, str(limit))
    for size, want in ((limit, "ok"), (limit + 1, "unreadable")):
        body = head + " " * (size - len(head) - 1) + "}"
        dd, gg, ww, cc, bb = _rkp_repo(body)
        check(f"S31 邊界:版本裡 {size} 位元組 → {want}", m._risk_paths_at(dd, bb)[1] == want, str(m._risk_paths_at(dd, bb)[1:]))
        check(f"S31 邊界:工作目錄 {size} 位元組 → {want}", m._risk_paths_at(dd, None)[1] == want, str(m._risk_paths_at(dd, None)[1:]))
    # 版本裡那個路徑是符號連結(目標字串剛好是一份合法宣告)、資料夾、子模組
    d, g, w, c, base0 = _rkp_repo(None, branch=False)
    (d / ".lumos").mkdir(exist_ok=True)
    _os.symlink(_rkp_decl("src/Payments/**"), d / _RKP_REL)
    base = c("symlink")
    g("checkout", "-qb", "feat")
    _rkp_edit(w, _RKP_CAT)
    c("change")
    check("S31 前置:版本裡那個路徑是符號連結", g("ls-tree", base, "--", _RKP_REL).stdout.startswith("120000 "), g("ls-tree", base, "--", _RKP_REL).stdout)
    data = _rkp_quick(d, f"{base}..HEAD")
    check("S31(版本裡是符號連結): high、理由含「讀不懂」、不是 git 讀不出", data.get("tier") == "high" and "讀不懂" in data.get("tier_reason", "")
          and "不是一般檔案" in data.get("tier_reason", "")
          and "讀不出" not in data.get("tier_reason", "") and (data.get("risk_paths") or {}).get("state") == "unreadable", str(data.get("tier_reason")))
    d, g, w, c, base = _rkp_repo(None, extra={_RKP_REL + "/inner.json": _rkp_decl("src/Payments/**")})
    _rkp_edit(w, _RKP_CAT)
    c("change")
    data = _rkp_quick(d, f"{base}..HEAD")
    check("S31(版本裡是資料夾): high、理由含「讀不懂」、不是 git 讀不出", data.get("tier") == "high" and "讀不懂" in data.get("tier_reason", "")
          and "不是一般檔案" in data.get("tier_reason", "")
          and "讀不出" not in data.get("tier_reason", "") and (data.get("risk_paths") or {}).get("state") == "unreadable", str(data.get("tier_reason")))
    check("S31(工作目錄是資料夾): 讀不懂、原因是不是一般檔案", m._risk_paths_at(d, None)[1] == "unreadable" and "不是一般檔案" in m._risk_paths_at(d, None)[2],
          str(m._risk_paths_at(d, None)[1:]))
    d, g, w, c, base0 = _rkp_repo(None, branch=False)
    check("S31 前置:子模組那一筆寫進索引", _rkp_index_put(d, "160000", base0, _RKP_REL), "")
    g("commit", "-qm", "gitlink")
    base = g("rev-parse", "HEAD").stdout.strip()
    g("checkout", "-qb", "feat")
    _rkp_edit(w, _RKP_CAT)
    g("commit", "-qm", "change", "--", _RKP_CAT)
    check("S31 前置:版本裡那個路徑是子模組、範圍沒動到它", g("ls-tree", base, "--", _RKP_REL).stdout.startswith("160000 ")
          and g("diff", "--name-only", f"{base}..HEAD").stdout.split() == [_RKP_CAT], g("diff", "--name-only", f"{base}..HEAD").stdout)
    data = _rkp_quick(d, f"{base}..HEAD")
    check("S31(版本裡是子模組): high、理由含「讀不懂」、不是 git 讀不出", data.get("tier") == "high" and "讀不懂" in data.get("tier_reason", "")
          and "不是一般檔案" in data.get("tier_reason", "")
          and "讀不出" not in data.get("tier_reason", "") and (data.get("risk_paths") or {}).get("state") == "unreadable", str(data.get("tier_reason")))
    # 孤兒歷史上、工作目錄的宣告檔是指向別處的符號連結(終點是工作目錄)
    d, g, w, c, o1, o2 = _rkp_orphan(None)
    w("elsewhere.json", _rkp_decl("src/Payments/**"))
    (d / ".lumos").mkdir(exist_ok=True)
    _os.symlink(d / "elsewhere.json", d / _RKP_REL)
    _rkp_edit(w, _RKP_OLD)
    data = _rkp_quick(d, o2)
    check("S31(工作目錄是符號連結): high、理由含「讀不懂」", data.get("tier") == "high" and "讀不懂" in data.get("tier_reason", "")
          and (data.get("risk_paths") or {}).get("ref") == "worktree" and (data.get("risk_paths") or {}).get("state") == "unreadable", str(data.get("risk_paths")))
    # 工作目錄那條路的其他形狀(同一套檢查、同樣剝 BOM)
    for name, raw, want in (("BOM", b"\xef\xbb\xbf" + _rkp_decl("src/Payments/**").encode(), "ok"), ("不是 UTF-8", b'{"paths": ["a/\xff"]}', "unreadable"),
                            ("壞 JSON", "{壞".encode(), "unreadable"), ("頂層是清單", b'["paths"]', "unreadable"), ("空清單", _rkp_decl().encode(), "ok"),
                            ("巢狀很深", b"[" * 100000 + b"]" * 100000, "unreadable")):
        (d / _RKP_REL).unlink()
        (d / _RKP_REL).write_bytes(raw)
        got = m._risk_paths_at(d, None)
        check(f"S31(工作目錄 {name}): {want}", got[1] == want and (got[0] == ["src/Payments/**", "src/Payments"] if name == "BOM" else got[0] == []), str(got))
    if _os.geteuid() != 0:   # 管理者讀得到任何檔,這一組沒有意義
        (d / _RKP_REL).chmod(0)
        check("S31(工作目錄的檔讀不了): unreadable", m._risk_paths_at(d, None)[1] == "unreadable", str(m._risk_paths_at(d, None)))
        (d / _RKP_REL).chmod(0o644)
    (d / _RKP_REL).unlink()
    check("S31(工作目錄沒有檔): missing", m._risk_paths_at(d, None)[1] == "missing", str(m._risk_paths_at(d, None)))
    for pat in ("src/./Payments/**", "!src/Payments/**", "src/{Payments,Billing}/**", "src/Payments/."):
        data = _rkp_one(_rkp_decl(pat))
        check(f"S45({pat}): 讀不懂 → high", data.get("tier") == "high" and "讀不懂" in data.get("tier_reason", "")
              and (data.get("risk_paths") or {}).get("state") == "unreadable", str(data.get("tier_reason")))
    for pat in ("src/a}/b", "src/a/!b"):
        paths, err = m._risk_paths_shape({"paths": [pat]})
        check(f"S45 單元({pat}): 右大括號不收、不在開頭的驚嘆號照收", (paths is None) == ("}" in pat), str((paths, err)))
    print("  ✓ t_risk_paths_file_shapes")


def t_risk_paths_worktree_file_read():
    """[S46][S47] 讀工作目錄的宣告檔走既有的有界安全讀:超深巢狀算讀不懂(不落到判定出錯)、管線不卡住、最多讀到大小上限、
    讀完關檔、檔不是自己的也讀得到;懸空的符號連結(目標不存在)算讀不懂、不算沒有。
    翻紅釘:例外清單拿掉遞迴過深 → 超深巢狀那組丟例外;「那個路徑有東西」改成跟著連結看 → 懸空連結那組變成 missing。"""
    import os as _os
    from unittest.mock import patch
    m = _load_lumos_inproc()
    d, _g, w, _c, _o1, o2 = _rkp_orphan(None)
    (d / ".lumos").mkdir(exist_ok=True)
    _rkp_edit(w, _RKP_OLD)
    # 超深巢狀(12 萬層、還在大小上限內):解析丟的是遞迴過深,要算讀不懂、不落到「判定出錯」
    (d / _RKP_REL).write_bytes(b"[" * 120000)
    check("S46 前置:那份內容沒超過大小上限", 120000 <= m._RISK_PATHS_MAX_BYTES, str(m._RISK_PATHS_MAX_BYTES))
    got = m._risk_paths_at(d, None)
    check("S46: 工作目錄的宣告檔超深巢狀 → 直接讀那一支就回讀不懂(不丟例外)", got == ([], "unreadable", m._RISK_PATHS_BAD_JSON), str(got))
    deep = _rkp_quick(d, o2)
    check("S46: 走到讀工作目錄那條路 → high、state 是 unreadable、why 不是 error",
          deep.get("tier") == "high" and (deep.get("risk_paths") or {}).get("state") == "unreadable"
          and (deep.get("risk_paths") or {}).get("why") == "no-common-ancestor" and "判定出錯" not in deep.get("tier_reason", ""), str(deep.get("risk_paths")))
    # 讀內容走既有的有界安全讀:管線不會卡住、算不是一般檔案;讀的位元組數不超過上限加一
    (d / _RKP_REL).unlink()
    _os.mkfifo(d / _RKP_REL)
    check("S46: 工作目錄那個路徑是管線 → 讀不懂(不是一般檔案)、不卡住", m._risk_paths_at(d, None) == ([], "unreadable", m._RISK_PATHS_BAD_KIND),
          str(m._risk_paths_at(d, None)))
    (d / _RKP_REL).unlink()
    (d / _RKP_REL).write_bytes(_rkp_decl("src/Payments/**").encode())
    real_capped, limits = m._read_fd_capped, []

    def capped(fd, limit):
        limits.append(limit)
        return real_capped(fd, limit)
    with patch.object(m, "_read_fd_capped", capped):
        got = m._risk_paths_at(d, None)
    check("S46: 讀工作目錄走既有的有界讀、上限是宣告檔的大小上限", got[1] == "ok" and limits == [m._RISK_PATHS_MAX_BYTES], str((got, limits)))
    real_fd, fds = m._regular_own_fd, []

    def own_fd(*a, **k):
        fds.append(real_fd(*a, **k))
        return fds[-1]

    def read_fails(fd, limit):
        raise OSError("boom")
    with patch.object(m, "_regular_own_fd", own_fd), patch.object(m, "_read_fd_capped", read_fails):
        got = m._risk_paths_at(d, None)
    check("S46: 讀內容時作業系統回錯 → 讀不懂(不丟例外)", got[1] == "unreadable" and len(fds) == 1 and fds[0] is not None, str((got, fds)))

    def closed(fd):
        try:
            _os.fstat(fd)
        except OSError:
            return True
        return False
    check("S46: 讀失敗後檔案代號有關掉", closed(fds[0]), str(fds))
    with patch.object(m, "_regular_own_fd", own_fd):
        got = m._risk_paths_at(d, None)
    check("S46: 讀成功後檔案代號也有關掉", got[1] == "ok" and len(fds) == 2 and closed(fds[1]), str((got, fds)))
    if hasattr(_os, "getuid"):
        mine = _os.getuid()
        with patch.object(m.os, "getuid", lambda: mine + 1):
            got = m._risk_paths_at(d, None)
        check("S46: 宣告檔不是自己的(別的帳號取出的專案)也讀得到", got == (["src/Payments/**", "src/Payments"], "ok", ""), str(got))
    # 懸空的符號連結(指向不存在的目標):那個路徑有東西,算讀不懂、不算沒有
    (d / _RKP_REL).unlink()
    _os.symlink(d / "no-such-target.json", d / _RKP_REL)
    check("S47 前置:符號連結的目標不存在", _os.path.islink(d / _RKP_REL) and not _os.path.exists(d / _RKP_REL), "")
    got = m._risk_paths_at(d, None)
    check("S47: 工作目錄的宣告檔是懸空符號連結 → 讀不懂(不是一般檔案)、不是 missing", got == ([], "unreadable", m._RISK_PATHS_BAD_KIND), str(got))
    dang = _rkp_quick(d, o2)
    check("S47: 走到讀工作目錄那條路 → high、理由含「讀不懂」", dang.get("tier") == "high" and "讀不懂" in dang.get("tier_reason", "")
          and (dang.get("risk_paths") or {}).get("state") == "unreadable", str(dang.get("risk_paths")))
    print("  ✓ t_risk_paths_worktree_file_read")


def t_risk_paths_internal_error_goes_high():
    """[S36] 算敏感路徑結果的函式丟例外:工作目錄有宣告檔 → 分級指令照常結束、high、理由說判定出錯;沒有宣告檔 → 跟沒有這個功能時相同。
    翻紅釘:例外穿出去 → 指令離開碼不是 0;有宣告檔時照沒宣告走 → 第一組翻紅。"""
    import json as _j
    from unittest.mock import patch
    m = _load_lumos_inproc()

    def boom(*a, **k):
        raise RuntimeError("x")
    d, g, w, c, base = _rkp_repo(_rkp_decl("src/Payments/**"))
    _rkp_edit(w, _RKP_CAT)
    c("change")
    with patch.object(m, "_risk_paths_result", boom):
        r = run_inproc("pitfalls", "--diff", f"{base}..HEAD", "--no-lint", "--json", "--repo", str(d), vault=d)
    lines = [ln for ln in r.stdout.split("\n") if ln.strip().startswith("{")]
    data = _j.loads(lines[0]) if lines else {}
    rp = data.get("risk_paths") or {}
    check("S36①: 分級指令照常結束(離開碼 0)", r.returncode == 0, str(r.returncode) + r.stderr[-300:])
    check("S36①: high、理由含「判定出錯」", data.get("tier") == "high" and "判定出錯" in data.get("tier_reason", ""), str(data.get("tier_reason")))
    check("S36①: why 是 error", rp.get("why") == "error" and rp.get("hits") == [], str(rp))
    d2, g2, w2, c2, base2 = _rkp_repo(None)
    _rkp_edit(w2, _RKP_CAT)
    c2("change")
    with patch.object(m, "_risk_paths_result", boom):
        data2 = _rkp_run(d2, f"{base2}..HEAD")
    check("S36②: 沒有宣告檔 → 分級跟沒有這個功能時相同", data2.get("tier") == "standard" and data2.get("tier_reason") == "有程式檔改動、沒命中風險型樣",
          str(data2.get("tier_reason")))
    check("S36②: 標準錯誤留一行", "RuntimeError" in data2.get("_err", "") and (data2.get("risk_paths") or {}).get("why") == "", data2.get("_err", "")[-300:])
    # 工作目錄的宣告檔是懸空符號連結(指向不存在的目標):那個路徑有東西,判定出錯時照樣當成改到
    import os as _os
    (d2 / ".lumos").mkdir(exist_ok=True)
    _os.symlink(d2 / "no-such-target.json", d2 / _RKP_REL)
    check("S47 前置:符號連結的目標不存在", _os.path.islink(d2 / _RKP_REL) and not _os.path.exists(d2 / _RKP_REL), "")
    with patch.object(m, "_risk_paths_result", boom):
        data3 = _rkp_quick(d2, f"{base2}..HEAD")
    check("S47: 判定出錯、工作目錄的宣告檔是懸空符號連結 → high、why 是 error", data3.get("tier") == "high" and "判定出錯" in data3.get("tier_reason", "")
          and (data3.get("risk_paths") or {}).get("why") == "error", str(data3.get("risk_paths")))
    print("  ✓ t_risk_paths_internal_error_goes_high")


def t_risk_paths_hit_check_budget():
    """[S37] 改動檔數乘樣式數超過上限 → high、理由說改動檔太多、不逐支比;剛好等於上限照常比。檔數與條數用不對稱的組合
    (3 支乘 1 條、2 支乘 2 條),相乘與相加的結果不同。
    翻紅釘:拿掉上限 → 超過那兩組回 standard;比較寫成大於等於 → 邊界那兩組翻紅;相乘寫成相加 → 3 支乘 1 條剛好等於上限那組翻紅。"""
    from unittest.mock import patch
    m = _load_lumos_inproc()
    check("S37 前置:上限是 200 萬", m._RISK_PATHS_MATCH_MAX == 2_000_000, str(m._RISK_PATHS_MATCH_MAX))
    real = m._glob_first_match
    calls = []

    def counting(path, pats):
        calls.append(path)
        return real(path, pats)

    def budget(d, rng, limit):
        calls.clear()
        with patch.object(m, "_RISK_PATHS_MATCH_MAX", limit), patch.object(m, "_glob_first_match", counting):
            data = _rkp_run(d, rng)
        return data, data.get("risk_paths") or {}, len(calls)
    # 3 支檔乘 1 條樣式(結尾 /** 的另比資料夾本身,展開成 2 條):乘積 6、相加 5
    d1, _g1, w1, c1, base1 = _rkp_repo(_rkp_decl("src/Payments/**"))
    _rkp_edit(w1, _RKP_CAT)
    w1("src/Misc/Other.cs", "class Other {}\n")
    w1("src/Misc/Third.cs", "class Third {}\n")
    c1("three outside")
    data, rp, n = budget(d1, f"{base1}..HEAD", 6)
    check("S37 邊界:3 支檔乘 1 條(展開 2 條)剛好等於上限 6 → 照常逐支比、清單外不升(相乘不是相加)",
          data.get("tier") == "standard" and n == 3 and rp.get("why") == "", str((data.get("tier_reason"), n, rp)))
    data, rp, n = budget(d1, f"{base1}..HEAD", 5)
    check("S37: 3 支檔乘 1 條(展開 2 條)超過上限 5 → high、理由含「改動檔太多」、不逐支比",
          data.get("tier") == "high" and "改動檔太多" in data.get("tier_reason", "") and rp.get("why") == "too-many" and n == 0, str((data.get("tier_reason"), n, rp)))
    # 2 支檔乘 2 條樣式
    d, g, w, c, base = _rkp_repo(_rkp_decl("src/Payments/**", "src/Billing/**"))
    _rkp_edit(w, _RKP_CAT)
    w("src/Misc/Other.cs", "class Other {}\n")
    c("two outside")
    data, rp, n = budget(d, f"{base}..HEAD", 7)
    check("S37: 2 支檔乘 2 條(展開 4 條)超過上限 7 → high、理由含「改動檔太多」與「敏感路徑」",
          data.get("tier") == "high" and "改動檔太多" in data.get("tier_reason", "") and "敏感路徑" in data.get("tier_reason", ""), str(data.get("tier_reason")))
    check("S37: why 是 too-many、不逐支比", rp.get("why") == "too-many" and n == 0 and rp.get("hits") == [], str((rp, n)))
    data2, rp2, n2 = budget(d, f"{base}..HEAD", 8)
    check("S37 邊界:2 支檔乘 2 條(展開 4 條)剛好等於上限 8 → 照常逐支比、清單外不升", data2.get("tier") == "standard" and n2 == 2 and rp2.get("why") == "",
          str((data2.get("tier_reason"), n2)))
    # 超過上限、但這次只改簿記檔:不升(「當成改到」那一類共用的條件)
    d3, g3, w3, c3, base3 = _rkp_repo(_rkp_decl("src/Payments/**", "src/Billing/**"))
    w3("governance/review-reports/x/r1.md", "# r1\n")
    w3("governance/review-reports/x/r2.md", "# r2\n")
    c3("books")
    with patch.object(m, "_RISK_PATHS_MATCH_MAX", 7):
        data3 = _rkp_run(d3, f"{base3}..HEAD")
    check("S37: 超過上限但只改卷證 → 不因敏感路徑升級", data3.get("tier") != "high", str(data3.get("tier_reason")))
    print("  ✓ t_risk_paths_hit_check_budget")


def t_risk_paths_json_lists_capped():
    """[S38] 命中超過 50 支:JSON 的 hits 只列 50 支、另有總數;檔名含行分隔字元時整份 JSON 輸出是跳脫後的寫法。
    翻紅釘:hits 不截 → 第一組翻紅;檔名原樣放進 JSON → 第二組翻紅。"""
    d, g, w, c, base = _rkp_repo(_rkp_decl("src/Payments/**"))
    for i in range(60):
        w(f"src/Payments/N{i:02d}.cs", "class N {}\n")
    c("sixty")
    data = _rkp_run(d, f"{base}..HEAD")
    rp = data.get("risk_paths") or {}
    check("S38①: hits 長度 50、hits_total 是 60", len(rp.get("hits") or []) == 50 and rp.get("hits_total") == 60, str((len(rp.get("hits") or []), rp.get("hits_total"))))
    check("S38①: 理由句列前三支、寫共幾支", "N00.cs、src/Payments/N01.cs、src/Payments/N02.cs 等 60 支" in data.get("tier_reason", "")
          and "N03.cs" not in data.get("tier_reason", ""), str(data.get("tier_reason")))
    d1, g1, w1, c1, base1 = _rkp_repo(_rkp_decl("src/Payments/**"))
    for i in range(3):
        w1(f"src/Payments/N{i:02d}.cs", "class N {}\n")
    c1("three")
    why3 = _rkp_run(d1, f"{base1}..HEAD").get("tier_reason", "")
    check("S38: 剛好三支時全列、不寫「等」", "N02.cs;" in why3 and "等 3 支" not in why3, why3)
    d2, g2, w2, c2, base2 = _rkp_repo(_rkp_decl("src/Payments/**"))
    w2("src/Payments/x\u2028y.cs", "class X {}\n")
    c2("sep")
    r, data2 = _rkp_cli(d2, f"{base2}..HEAD")
    check("S38②: 整份 JSON 輸出不含行分隔字元本身、含跳脫後的寫法", "\u2028" not in r.stdout and "\\u2028" in r.stdout, repr(r.stdout[:300]))
    check("S38②: hits 裡是跳脫後的檔名、輸出只有一行 JSON", (data2.get("risk_paths") or {}).get("hits") == ["src/Payments/x\\u2028y.cs"]
          and len([ln for ln in r.stdout.splitlines() if ln.strip()]) == 1, repr((data2.get("risk_paths") or {}).get("hits")))
    print("  ✓ t_risk_paths_json_lists_capped")


def t_risk_paths_list_change_goes_high():
    """[S40][S41] 這次範圍修改、刪除宣告檔或把它改名搬走 → high、理由說改了敏感路徑清單(只改清單也一樣);
    把宣告檔改成讀不懂的內容 → 理由另講哪一條不過。翻紅釘:改清單本身不升 → 全翻紅。"""
    def change(how):
        d, g, w, c, base = _rkp_repo(_rkp_decl("src/Payments/**"))
        how(d, g, w)
        c("list change")
        return _rkp_quick(d, f"{base}..HEAD", [])
    cases = {"只把宣告改成別的樣式": lambda d, g, w: w(_RKP_REL, _rkp_decl("src/Pay/**")),
             "只刪掉宣告檔": lambda d, g, w: g("rm", "-q", _RKP_REL),
             "把宣告檔改名": lambda d, g, w: g("mv", _RKP_REL, ".lumos/risk-paths.old.json")}
    for name, how in cases.items():
        data = change(how)
        rp = data.get("risk_paths") or {}
        check(f"S40({name}): high、理由含「改了敏感路徑清單」", data.get("tier") == "high" and "改了敏感路徑清單" in data.get("tier_reason", ""), str(data.get("tier_reason")))
        check(f"S40({name}): list_changed 是 true、沒有命中", rp.get("list_changed") is True and rp.get("hits") == [], str(rp))
    check("S40: 合法的新清單不多講讀不懂", change(cases["只把宣告改成別的樣式"]).get("tier_reason") == "改了敏感路徑清單", "")
    d, g, w, c, base = _rkp_repo(None, extra={".lumos/risk-paths.old.json": _rkp_decl("src/Payments/**")})
    g("mv", ".lumos/risk-paths.old.json", _RKP_REL)
    c("rename in")
    data = _rkp_run(d, f"{base}..HEAD")
    check("S40: 別的檔改名成宣告檔(改名的新路徑那一邊)→ high、改了清單", data.get("tier") == "high" and (data.get("risk_paths") or {}).get("list_changed") is True,
          str(data.get("risk_paths")))
    data = change(lambda d, g, w: w(_RKP_REL, _rkp_decl("*/pay/**")))
    check("S41: 把宣告檔改成讀不懂的內容 → high、理由含「改了敏感路徑清單」與「第一段」",
          data.get("tier") == "high" and "改了敏感路徑清單" in data.get("tier_reason", "") and "第一段" in data.get("tier_reason", ""), str(data.get("tier_reason")))
    check("S41: 理由講第幾條、不回填專案寫的樣式", "第 1 條" in data.get("tier_reason", "") and "*/pay" not in data.get("tier_reason", ""), str(data.get("tier_reason")))
    # 終點是工作目錄(還沒提交):讀工作目錄那支檔來講哪一條不過
    d, g, w, c, base = _rkp_repo(_rkp_decl("src/Payments/**"), branch=False)
    w(_RKP_REL, _rkp_decl("src/**/x/**"))
    data = _rkp_quick(d, "HEAD", [])
    check("S41: 還沒提交的壞清單也講得出哪一條不過", data.get("tier") == "high" and "改了敏感路徑清單" in data.get("tier_reason", "")
          and "第 1 條" in data.get("tier_reason", ""), str(data.get("tier_reason")))
    print("  ✓ t_risk_paths_list_change_goes_high")


def t_risk_paths_submodule_ignored_still_listed():
    """[S43] 主線版宣告子模組那個路徑本身、專案把那個子模組設成忽略、分支把子模組往前推一格 → high。
    翻紅釘:列改動檔名時不帶 --ignore-submodules=none → 列不出那個路徑、翻紅。"""
    m = _load_lumos_inproc()
    gm = '[submodule "libs/pay"]\n\tpath = libs/pay\n\turl = ./nowhere\n\tignore = all\n'
    d, g, w, c, first = _rkp_repo(_rkp_decl("libs/pay"), extra={".gitmodules": gm}, branch=False)
    check("S43 前置:子模組那一筆寫進索引", _rkp_index_put(d, "160000", first, "libs/pay"), "")
    g("commit", "-qm", "add submodule")
    base = g("rev-parse", "HEAD").stdout.strip()
    g("checkout", "-qb", "feat")
    check("S43 前置:把子模組指到下一個提交", _rkp_index_put(d, "160000", base, "libs/pay"), "")
    g("commit", "-qm", "bump submodule")
    plain = g("diff", "--name-only", f"{base}..HEAD").stdout
    forced = g("diff", "--name-only", "--ignore-submodules=none", f"{base}..HEAD").stdout
    check("S43 前置:設成忽略時一般的列法列不出、帶旗標才列得到", "libs/pay" not in plain and "libs/pay" in forced, repr((plain, forced)))
    check("S43: 共用的列檔名函式列得到被忽略的子模組", m._diff_changed_names(d, f"{base}..HEAD") == ["libs/pay"], str(m._diff_changed_names(d, f"{base}..HEAD")))
    data = _rkp_run(d, f"{base}..HEAD")
    check("S43: high、hits 含子模組那個路徑", data.get("tier") == "high" and (data.get("risk_paths") or {}).get("hits") == ["libs/pay"], str(data.get("risk_paths")))
    print("  ✓ t_risk_paths_submodule_ignored_still_listed")


def t_risk_paths_ci_gate_has_local_main():
    """[S44] 本 repo 的 CI 代碼審後盾那一步,在叫 code-loop check 之前先確保本機有 main(沿用同檔已有的那一句)。
    翻紅釘:拿掉那一句、或放到 code-loop check 後面 → 翻紅。"""
    _need_src(".github/workflows/ci.yml")
    txt = (Path(GRAPHCTL).resolve().parent.parent / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    line = "git show-ref -q --verify refs/heads/main || git branch --track main origin/main || true"
    start = txt.index("- name: code-loop gate")
    step = txt[start:txt.index("\n      - name:", start + 1)]
    check("S44 前置:那一步真的叫 code-loop check", "lumos code-loop check --strict --diff" in step, step[-400:])
    check("S44: 那一步有「本機沒有 main 才建一條追蹤遠端 main」那一句", line in step, step[:600])
    check("S44: 那一句在叫 code-loop check 之前", line in step and step.index(line) < step.index("lumos code-loop check --strict --diff"), "")
    check("S44: 用的是同檔已有的寫法(別的步驟也有同一句)", txt.count(line) >= 2, str(txt.count(line)))
    print("  ✓ t_risk_paths_ci_gate_has_local_main")


def _rkp_stale_main():
    """本機 main 落後又沒有上游:main 上先有一個沒有清單的提交(old),再一個加了清單的提交(base);從 base 開 feat,
    然後把本機 main 指回 old。回 (d, g, w, c, old, base)。"""
    d, g, w, c, old = _rkp_repo(None, branch=False)
    w(_RKP_REL, _rkp_decl("src/Payments/**"))
    base = c("mainline adds list")
    g("checkout", "-qb", "feat")
    g("update-ref", "refs/heads/main", old)
    return d, g, w, c, old, base


def t_risk_paths_union_range_start():
    """[S48][S49][S50] 清單除了主要那一版(分岔點),範圍起點是另一個提交時再補讀起點那一版,樣式取聯集:
    本機 main 落後、分岔點那版沒有清單而起點那版有 → 照起點那版升;起點那版沒有清單而分岔點那版有 → 照分岔點那版升;
    兩版各一條 → 改到任一條都命中;起點那版讀不懂 → 照讀不懂升(只改帳本不升);補讀時 git 讀不出 → 改看終點那一版。
    翻紅釘:不補讀起點 → S48 回 standard;聯集改成只取起點那一版 → S49 第一組翻紅;上限照主要那一版的條數算 → S49 上限那組翻紅。"""
    from unittest.mock import patch
    m = _load_lumos_inproc()
    d, g, w, c, old, base = _rkp_stale_main()
    _rkp_edit(w, _RKP_CS)
    c("pay")
    check("S48 前置:本機 main 沒有上游、落後在沒有清單的那個提交、分岔點算出來就是它",
          g("rev-parse", "--verify", "-q", "main@{upstream}").returncode != 0 and g("merge-base", base, "main").stdout.strip() == old
          and m._risk_paths_at(d, old)[1] == "missing", g("merge-base", base, "main").stdout)
    r, data = _rkp_cli(d, f"{base}..HEAD")
    rp = data.get("risk_paths") or {}
    check("S48: 分岔點那版沒有清單、範圍起點那版有 → high、命中那支檔", data.get("tier") == "high" and rp.get("hits") == [_RKP_CS] and rp.get("hits_total") == 1,
          str(data.get("tier_reason")) + r.stderr[-300:])
    check("S48: state 是 ok、ref 照舊是分岔點那一版、why 是空的、沒有多出對外的鍵",
          rp.get("state") == "ok" and rp.get("ref") == old and rp.get("why") == "" and rp.get("list_changed") is False
          and sorted(rp) == ["hits", "hits_total", "list_changed", "ref", "state", "why"], str(rp))
    check("S48: 理由講分岔點那一版、也講另併了範圍起點那一版",
          data.get("tier_reason") == f"改到專案宣告的敏感路徑({_RKP_CS};清單讀的是跟主線分岔點 {old[:12]} 那一版,另併了範圍起點那一版的清單)", str(data.get("tier_reason")))
    # 清單外的改動:兩版都讀了也不升
    d0, g0, w0, c0, _old0, base0 = _rkp_stale_main()
    _rkp_edit(w0, _RKP_CAT)
    c0("catalog")
    out0 = _rkp_quick(d0, f"{base0}..HEAD")
    check("S48: 清單外的改動照舊 standard、state 是 ok", out0.get("tier") == "standard" and (out0.get("risk_paths") or {}).get("state") == "ok"
          and (out0.get("risk_paths") or {}).get("hits") == [], str(out0.get("risk_paths")))
    # 沒有要補讀的情形只讀主要那一版一次:起點就是分岔點;本機沒有主線(主要那一版就是起點,範圍寫成縮短的提交編號也一樣)
    real_at, reads = m._risk_paths_at, []

    def counting_at(root, ref):
        reads.append(ref)
        return real_at(root, ref)
    n1, ng1, nw1, nc1, nbase1 = _rkp_repo(_rkp_decl("src/Payments/**"))
    _rkp_edit(nw1, _RKP_CS)
    nc1("pay")
    with patch.object(m, "_risk_paths_at", counting_at):
        plain = _rkp_quick(n1, f"{nbase1}..HEAD", [_RKP_CS])
    check("S48: 範圍起點就是分岔點 → 宣告只讀一次、理由不講另併", reads == [nbase1] and plain.get("tier") == "high" and "另併" not in plain.get("tier_reason", ""),
          str((reads, plain.get("tier_reason"))))
    ng1("branch", "-m", "main", "trunk")
    reads.clear()
    with patch.object(m, "_risk_paths_at", counting_at):
        nomain = _rkp_quick(n1, f"{nbase1[:10]}..HEAD", [_RKP_CS])
    check("S48: 本機沒有主線 → 只讀起點那一版一次", reads == [nbase1[:10]] and (nomain.get("risk_paths") or {}).get("why") == "no-mainline"
          and nomain.get("tier_reason", "").endswith(";本機沒有主線,讀的是範圍起點那一版的清單)"), str((reads, nomain.get("tier_reason"))))
    # 補讀的那一版查不到完整提交編號 / 讀宣告檔時 git 失敗 → 改看終點那一版(有清單就當成改到)
    real = m._lens_git

    def no_base_sha(root, *a, **k):
        return None if a and a[0] == "rev-parse" and any(str(x).startswith(base0) for x in a) else real(root, *a, **k)
    with patch.object(m, "_lens_git", no_base_sha):
        out1 = _rkp_quick(d0, f"{base0}..HEAD")
    check("S50: 範圍起點解不成提交編號(git 失敗)→ 改看終點那一版、有清單就 high、why 是 git-failed",
          out1.get("tier") == "high" and "讀不出" in out1.get("tier_reason", "") and (out1.get("risk_paths") or {}).get("why") == "git-failed"
          and (out1.get("risk_paths") or {}).get("hits") == [], str(out1.get("tier_reason")) + str(out1.get("risk_paths")))
    seen = []

    def tree_fails_on_base(root, *a, **k):
        if "ls-tree" in a and _RKP_REL in a:
            seen.append(a)
            if base0 in a and len([x for x in seen if base0 in x]) == 1:
                return None
        return real(root, *a, **k)
    with patch.object(m, "_lens_git", tree_fails_on_base):
        out2 = _rkp_quick(d0, f"{base0}..HEAD")
    head0 = g0("rev-parse", "HEAD").stdout.strip()
    check("S50: 補讀起點那一版時 git 失敗 → 改看終點那一版、有清單就 high(不逐條比)、why 是 git-failed",
          out2.get("tier") == "high" and "讀不出" in out2.get("tier_reason", "") and (out2.get("risk_paths") or {}).get("why") == "git-failed"
          and (out2.get("risk_paths") or {}).get("ref") == "HEAD" and (out2.get("risk_paths") or {}).get("hits") == [] and head0,
          str(out2.get("tier_reason")) + str(out2.get("risk_paths")))
    # 同族一:分支在更早的範圍拿掉清單,這次的範圍起點那版是空清單、分岔點那版有 → 主要那一版沒被補讀的取代
    d2, g2, w2, c2, base2 = _rkp_repo(_rkp_decl("src/Payments/**"))
    w2(_RKP_REL, _rkp_decl())
    mid2 = c2("earlier push drops list")
    _rkp_edit(w2, _RKP_CS)
    c2("pay")
    out = _rkp_quick(d2, f"{mid2}..HEAD", [_RKP_CS])
    check("S49: 起點那版是空清單、分岔點那版有 → 仍 high、命中、讀的是分岔點那一版",
          out.get("tier") == "high" and (out.get("risk_paths") or {}).get("hits") == [_RKP_CS] and (out.get("risk_paths") or {}).get("ref") == base2,
          str(out.get("risk_paths")))
    check("S49: 補讀的那一版沒有多帶樣式時,理由不講另併", "另併" not in out.get("tier_reason", "") and "分岔點" in out.get("tier_reason", ""), str(out.get("tier_reason")))
    g2("rm", "-q", _RKP_REL)
    mid2b = c2("earlier push deletes list file")
    w2(_RKP_CS, _RKP_FILES[_RKP_CS].replace("return total", "return total - fee"))
    c2("pay again")
    out = _rkp_quick(d2, f"{mid2b}..HEAD", [_RKP_CS])
    check("S49: 起點那版沒有宣告檔、分岔點那版有 → 仍 high、state 是 ok", out.get("tier") == "high" and (out.get("risk_paths") or {}).get("hits") == [_RKP_CS]
          and (out.get("risk_paths") or {}).get("state") == "ok", str(out.get("risk_paths")))
    # 同族三:分岔點那版一條、起點那版另一條 → 改到任一條都命中;兩版相同的那一條不重複算
    d3, _g3, w3, c3, _base3 = _rkp_repo(_rkp_decl("src/Payments/**"))
    w3(_RKP_REL, _rkp_decl("src/Catalog/**"))
    mid3 = c3("earlier push swaps list")
    _rkp_edit(w3, _RKP_CAT)
    h1 = c3("catalog")
    _rkp_edit(w3, _RKP_CS)
    h2 = c3("pay")
    out_a = _rkp_quick(d3, f"{mid3}..{h1}")
    check("S49: 只有起點那版列的檔 → high、命中、理由講另併了範圍起點那一版",
          out_a.get("tier") == "high" and (out_a.get("risk_paths") or {}).get("hits") == [_RKP_CAT] and "另併了範圍起點那一版的清單" in out_a.get("tier_reason", ""),
          str(out_a.get("tier_reason")))
    out_b = _rkp_quick(d3, f"{h1}..{h2}", [_RKP_CS])
    check("S49: 只有分岔點那版列的檔 → high、命中", out_b.get("tier") == "high" and (out_b.get("risk_paths") or {}).get("hits") == [_RKP_CS], str(out_b.get("risk_paths")))
    out_c = _rkp_quick(d3, f"{mid3}..{h2}", [_RKP_CAT, _RKP_CS])
    check("S49: 兩條各改到一支 → 兩支都列", (out_c.get("risk_paths") or {}).get("hits") == [_RKP_CAT, _RKP_CS], str(out_c.get("risk_paths")))
    seen_pats = []
    real_match = m._glob_first_match

    def spy(path, pats):
        seen_pats.append(list(pats))
        return real_match(path, pats)
    with patch.object(m, "_glob_first_match", spy):
        _rkp_quick(d3, f"{mid3}..{h1}")
    check("S49: 聯集保序(主要那一版在前)", seen_pats and seen_pats[0] == ["src/Payments/**", "src/Payments", "src/Catalog/**", "src/Catalog"], str(seen_pats[:1]))
    # 上限照聯集後的條數算:1 支檔乘(1 加 1)條,每條展開成 2 條
    with patch.object(m, "_RISK_PATHS_MATCH_MAX", 3):
        over = _rkp_quick(d3, f"{mid3}..{h1}")
    with patch.object(m, "_RISK_PATHS_MATCH_MAX", 4):
        fits = _rkp_quick(d3, f"{mid3}..{h1}")
    check("S49: 上限照聯集後的條數算(1 支乘 4 條超過 3 → 當成改到;等於 4 → 照常比)",
          over.get("tier") == "high" and (over.get("risk_paths") or {}).get("why") == "too-many" and (fits.get("risk_paths") or {}).get("why") == ""
          and (fits.get("risk_paths") or {}).get("hits") == [_RKP_CAT], str((over.get("risk_paths"), fits.get("risk_paths"))))
    w3(_RKP_REL, _rkp_decl("src/Payments/**", "src/Catalog/**"))
    mid3b = c3("list repeats the mainline pattern")
    w3(_RKP_CAT, _RKP_FILES[_RKP_CAT].replace("return total", "return total - fee"))
    c3("catalog again")
    with patch.object(m, "_RISK_PATHS_MATCH_MAX", 4):
        dedup = _rkp_quick(d3, f"{mid3b}..HEAD")
    check("S49: 兩版都有的那一條不重複算(1 支乘 4 條、上限 4 → 照常比並命中)",
          (dedup.get("risk_paths") or {}).get("why") == "" and (dedup.get("risk_paths") or {}).get("hits") == [_RKP_CAT], str(dedup.get("risk_paths")))
    # 同族二:起點那版讀不懂、分岔點那版正常 → 照讀不懂升,理由講是範圍起點那一版;只改帳本不升
    d4, _g4, w4, c4, base4 = _rkp_repo(_rkp_decl("src/Payments/**"))
    w4(_RKP_REL, "{壞")
    mid4 = c4("earlier push breaks list")
    _rkp_edit(w4, _RKP_CAT)
    h4 = c4("catalog")
    bad = _rkp_quick(d4, f"{mid4}..{h4}")
    check("S50: 起點那版讀不懂 → high、理由含「讀不懂」、state 是 unreadable、ref 照舊是分岔點那一版",
          bad.get("tier") == "high" and "讀不懂" in bad.get("tier_reason", "") and (bad.get("risk_paths") or {}).get("state") == "unreadable"
          and (bad.get("risk_paths") or {}).get("ref") == base4, str(bad.get("tier_reason")) + str(bad.get("risk_paths")))
    check("S50: 理由講讀不懂的是範圍起點那一版(帶那個提交的開頭)、不講分岔點那一版讀不懂",
          f"範圍起點 {mid4[:12]} 那一版" in bad.get("tier_reason", "") and "JSON" in bad.get("tier_reason", "") and "分岔點" not in bad.get("tier_reason", ""),
          str(bad.get("tier_reason")))
    _rkp_edit(w4, _RKP_CS)
    h4b = c4("pay")
    both = _rkp_quick(d4, f"{mid4}..{h4b}", [_RKP_CS])
    check("S50: 起點那版讀不懂時,分岔點那版的清單照樣逐條比(命中的檔照列)",
          both.get("tier") == "high" and (both.get("risk_paths") or {}).get("hits") == [_RKP_CS] and "讀不懂" in both.get("tier_reason", ""), str(both.get("tier_reason")))
    w4("governance/review-reports/x/r1.md", "# r1\n")
    h4c = c4("books only")
    books = _rkp_quick(d4, f"{h4b}..{h4c}", [])
    check("S50 前置:這一段的起點那版也讀不懂", m._risk_paths_at(d4, h4b)[1] == "unreadable", "")
    check("S50: 起點那版讀不懂、但這次只改卷證 → 不因敏感路徑升級、state 照實是 unreadable",
          books.get("tier") == "light" and "敏感路徑" not in books.get("tier_reason", "") and (books.get("risk_paths") or {}).get("state") == "unreadable",
          str(books.get("tier_reason")) + str(books.get("risk_paths")))
    # 分岔點那版讀不懂、起點那版正常:理由照舊講分岔點那一版
    d5, _g5, w5, c5, base5 = _rkp_repo("{壞")
    w5(_RKP_REL, _rkp_decl("src/Payments/**"))
    mid5 = c5("earlier push fixes list")
    _rkp_edit(w5, _RKP_CAT)
    c5("catalog")
    prim = _rkp_quick(d5, f"{mid5}..HEAD")
    check("S50: 分岔點那版讀不懂、起點那版正常 → high、理由講分岔點那一版讀不懂", prim.get("tier") == "high" and "讀不懂" in prim.get("tier_reason", "")
          and f"分岔點 {base5[:12]}" in prim.get("tier_reason", "") and "範圍起點 " not in prim.get("tier_reason", "").replace("範圍起點那一版的清單", ""),
          str(prim.get("tier_reason")))
    check("S50: 分岔點那版讀不懂時,起點那版讀到了也照舊算 unreadable", (prim.get("risk_paths") or {}).get("state") == "unreadable", str(prim.get("risk_paths")))
    w5(_RKP_REL, "[")
    mid5b = c5("earlier push breaks list again")
    w5(_RKP_CAT, _RKP_FILES[_RKP_CAT].replace("return total", "return total - fee"))
    c5("catalog again")
    twice = _rkp_quick(d5, f"{mid5b}..HEAD")
    check("S50: 兩版都讀不懂 → 理由講的是主要那一版(分岔點)", twice.get("tier") == "high" and f"分岔點 {base5[:12]}" in twice.get("tier_reason", "")
          and "讀不懂的是" not in twice.get("tier_reason", ""), str(twice.get("tier_reason")))
    # 起點那版讀不懂、分岔點那版有清單、又列不出改動檔名:理由是「列不出」那一句,裡面講的是清單讀哪一版、不混進「讀不懂的是」
    with patch.object(m, "_diff_changed_names", lambda root, r_: None):
        unk = _rkp_quick(d4, f"{mid4}..{h4}")
    check("S50: 起點那版讀不懂又列不出檔名 → high、理由是列不出那一句、講分岔點那一版",
          unk.get("tier") == "high" and "列不出" in unk.get("tier_reason", "") and f"分岔點 {base4[:12]}" in unk.get("tier_reason", "")
          and "讀不懂的是" not in unk.get("tier_reason", ""), str(unk.get("tier_reason")))
    print("  ✓ t_risk_paths_union_range_start")


def _rkp_orphan_no_list(decl=None):
    """main 上有清單(src/Payments/**)與付款那支檔;切到孤兒分支 lone,把宣告檔換成 decl(None=拿掉)後提交全部的檔。
    回 (d, g, w, c, main 的提交, 孤兒分支的提交)。"""
    d, g, w, c, main_sha = _rkp_repo(_rkp_decl("src/Payments/**"), branch=False)
    g("checkout", "-q", "--orphan", "lone")
    if decl is None:
        g("rm", "-qf", "--cached", _RKP_REL)
        (d / _RKP_REL).unlink()
    else:
        w(_RKP_REL, decl)
    return d, g, w, c, main_sha, c("orphan drops list")


def t_risk_paths_union_mainline_tips():
    """[S51][S52][S53] 範圍從空樹算時,除了終點那一版,再補讀本機找得到的每一個主線頂端(本機 main、master、它們的上游、
    每個遠端的 HEAD、main、master),樣式取聯集:孤兒分支拿掉清單也照主線頂端那版升;本機完全沒有主線時跟原本一樣只讀終點;
    主線候選超過上限或列不出來 → 改看終點那一版、有清單就當成改到。
    翻紅釘:空樹起點不補讀 → S51 回 standard;只認本機 main → 遠端追蹤分支那幾組翻紅;拿掉候選上限 → S53 翻紅。"""
    from unittest.mock import patch
    m = _load_lumos_inproc()
    def rng(tip):
        return f"{_RKP_EMPTY_TREE}..{tip}"
    d, g, _w, _c, main_sha, tip = _rkp_orphan_no_list()
    check("S51 前置:孤兒分支跟主線沒有共同祖先、它那一版沒有宣告檔", g("merge-base", tip, "main").returncode == 1 and m._risk_paths_at(d, tip)[1] == "missing", "")
    # 遠端有主線、本機沒有 main:主線只存在於遠端追蹤分支
    g("update-ref", "refs/remotes/origin/main", main_sha)
    g("branch", "-D", "main")
    check("S51 前置:本機沒有 main 與 master、既有的認主線函式認不到", m._mainline_ref(d) is None, str(m._mainline_ref(d)))
    r, data = _rkp_cli(d, rng(tip))
    rp = data.get("risk_paths") or {}
    check("S51: 遠端有主線、孤兒分支拿掉清單、範圍從空樹算 → high、命中付款那支檔",
          data.get("tier") == "high" and _RKP_CS in (rp.get("hits") or []) and _RKP_CAT not in (rp.get("hits") or []), str(data.get("tier_reason")) + r.stderr[-300:])
    check("S51: 理由講到主線頂端;state 是 ok、why 是 no-base、ref 照舊是終點那一版、不算改清單、沒有多出對外的鍵",
          "另併了主線頂端的清單" in data.get("tier_reason", "") and "空樹" in data.get("tier_reason", "") and rp.get("state") == "ok" and rp.get("why") == "no-base"
          and rp.get("ref") == tip and rp.get("list_changed") is False and sorted(rp) == ["hits", "hits_total", "list_changed", "ref", "state", "why"], str(rp))
    # 主線候選逐種:各自單獨存在時都讀得到
    g("update-ref", "-d", "refs/remotes/origin/main")
    check("S52 前置:一個主線候選都沒有 → 空的", m._risk_paths_mainline_tips(d) == ([], None), str(m._risk_paths_mainline_tips(d)))
    none = _rkp_quick(d, rng(tip), [_RKP_CS])
    check("S52: 空樹起點、本機完全沒有主線、終點那版沒有宣告檔 → 跟原本一樣不升、state 是 missing",
          none.get("tier") == "standard" and (none.get("risk_paths") or {}).get("state") == "missing" and (none.get("risk_paths") or {}).get("ref") == tip,
          str(none.get("risk_paths")))
    for ref in ("refs/remotes/origin/main", "refs/remotes/origin/master", "refs/remotes/fork/main", "refs/heads/main", "refs/heads/master"):
        g("update-ref", ref, main_sha)
        check(f"S51 單元:主線候選 {ref} 讀得到", m._risk_paths_mainline_tips(d) == ([main_sha], None), str(m._risk_paths_mainline_tips(d)))
        one = _rkp_quick(d, rng(tip), [_RKP_CS])
        check(f"S51: 主線只在 {ref} → high、命中", one.get("tier") == "high" and _RKP_CS in ((one.get("risk_paths") or {}).get("hits") or []), str(one.get("risk_paths")))
        g("update-ref", "-d", ref)
    g("update-ref", "refs/remotes/origin/trunk", main_sha)
    check("S51 單元:遠端追蹤分支不叫 main、master 的不算主線", m._risk_paths_mainline_tips(d) == ([], None), str(m._risk_paths_mainline_tips(d)))
    g("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")
    check("S51 單元:遠端的 HEAD 指到的那條算主線", m._risk_paths_mainline_tips(d) == ([main_sha], None), str(m._risk_paths_mainline_tips(d)))
    g("symbolic-ref", "-d", "refs/remotes/origin/HEAD")
    g("update-ref", "-d", "refs/remotes/origin/trunk")
    g("update-ref", "refs/remotes/origin/feature/main", main_sha)
    g("update-ref", "refs/remotes/origin/feature/HEAD", main_sha)
    check("S51 單元:遠端底下更深一層、剛好叫 main 或 HEAD 的分支不算主線", m._risk_paths_mainline_tips(d) == ([], None), str(m._risk_paths_mainline_tips(d)))
    g("update-ref", "-d", "refs/remotes/origin/feature/main")
    g("update-ref", "-d", "refs/remotes/origin/feature/HEAD")
    # 本機 main 落後(指到孤兒分支自己)、上游是遠端一條別的名字的分支:main 的上游算主線
    g("update-ref", "refs/heads/main", tip)
    g("update-ref", "refs/remotes/up/dev", main_sha)
    for key, val in (("remote.up.url", "nowhere"), ("remote.up.fetch", "+refs/heads/*:refs/remotes/up/*"),
                     ("branch.main.remote", "up"), ("branch.main.merge", "refs/heads/dev")):
        g("config", key, val)
    check("S51 前置:main 的上游解得到、指到有清單的那個提交", g("rev-parse", "main@{upstream}").stdout.strip() == main_sha, g("rev-parse", "main@{upstream}").stderr)
    check("S51 單元:main 的上游列、本機 main(那一版沒有清單)不列", m._risk_paths_mainline_tips(d) == ([main_sha], None), str(m._risk_paths_mainline_tips(d)))
    ups = _rkp_quick(d, rng(tip), [_RKP_CS])
    check("S51: 本機 main 落後、它的上游那版有清單 → high、命中", ups.get("tier") == "high" and _RKP_CS in ((ups.get("risk_paths") or {}).get("hits") or []),
          str(ups.get("risk_paths")))
    g("branch", "-m", "main", "master")
    g("config", "branch.master.remote", "up")
    g("config", "branch.master.merge", "refs/heads/dev")
    check("S51 單元:master 的上游也算", m._risk_paths_mainline_tips(d) == ([main_sha], None), str(m._risk_paths_mainline_tips(d)))
    # 跟範圍終點同一個提交的主線頂端不用再讀:宣告只讀一次
    e, eg, _ew, _ec, ehead = _rkp_repo(_rkp_decl("src/Payments/**"), branch=False)
    real_at, reads = m._risk_paths_at, []

    def counting_at(root, ref):
        reads.append(ref)
        return real_at(root, ref)
    with patch.object(m, "_risk_paths_at", counting_at):
        same = _rkp_quick(e, rng(ehead), [_RKP_CS])
    check("S52: 主線頂端就是範圍終點 → 只讀終點那一版一次、理由不講另併",
          reads == [ehead] and same.get("tier") == "high" and "另併" not in same.get("tier_reason", ""), str((reads, same.get("tier_reason"))))
    # 本機完全沒有主線(整個 repo 第一次推):只讀終點;有清單且命中 → high、空清單 → standard
    eg("branch", "-m", "main", "trunk")
    first = _rkp_quick(e, rng(ehead), [_RKP_CS])
    check("S52: 空樹起點、本機完全沒有主線、終點版有清單並命中 → high、理由逐字是原本那一句的寫法",
          first.get("tier") == "high" and first.get("tier_reason", "").endswith(";範圍從空樹算,讀的是範圍終點那一版的清單)")
          and (first.get("risk_paths") or {}).get("why") == "no-base", str(first.get("tier_reason")))
    e2, eg2, _ew2, _ec2, ehead2 = _rkp_repo(_rkp_decl(), branch=False)
    eg2("branch", "-m", "main", "trunk")
    empty = _rkp_quick(e2, rng(ehead2), [_RKP_CS])
    check("S52: 空樹起點、本機完全沒有主線、終點版是空清單 → standard", empty.get("tier") == "standard" and (empty.get("risk_paths") or {}).get("state") == "ok",
          str(empty.get("tier_reason")))
    # 主線頂端那版讀不懂 → 照讀不懂升,理由講是主線頂端那一版
    b, bg, bw, bc, bmain = _rkp_repo("{壞", branch=False)
    bg("checkout", "-q", "--orphan", "lone")
    bw(_RKP_REL, _rkp_decl())
    btip = bc("orphan with empty list")
    bad = _rkp_quick(b, rng(btip))
    check("S51: 主線頂端那版的宣告檔讀不懂 → high、理由講讀不懂的是主線頂端那一版、state 是 unreadable",
          bad.get("tier") == "high" and "讀不懂" in bad.get("tier_reason", "") and f"主線頂端 {bmain[:12]} 那一版" in bad.get("tier_reason", "")
          and (bad.get("risk_paths") or {}).get("state") == "unreadable" and (bad.get("risk_paths") or {}).get("ref") == btip, str(bad.get("tier_reason")))
    # 兩個主線頂端各帶一條不同的樣式:兩條都算,理由只講一次另併
    t, tg, tw, tc, t1 = _rkp_repo(_rkp_decl("src/Payments/**"), branch=False)
    tw(_RKP_REL, _rkp_decl("src/Catalog/**"))
    t2 = tc("mainline swaps list")
    tg("update-ref", "refs/remotes/older/main", t1)
    tg("checkout", "-q", "--orphan", "lone")
    tg("rm", "-qf", "--cached", _RKP_REL)
    (t / _RKP_REL).unlink()
    ttip = tc("orphan drops list")
    two = _rkp_quick(t, rng(ttip))
    hits = (two.get("risk_paths") or {}).get("hits") or []
    check("S51 前置:兩個不同的主線頂端", m._risk_paths_mainline_tips(t) == ([t2, t1], None), str(m._risk_paths_mainline_tips(t)))
    check("S51: 兩個主線頂端的清單都併進來(付款與型錄都命中)、理由只講一次另併了主線頂端",
          two.get("tier") == "high" and _RKP_CS in hits and _RKP_CAT in hits and two.get("tier_reason", "").count("另併了主線頂端的清單") == 1, str(two.get("tier_reason")))
    # 主線候選的上限:剛好到上限照常逐版讀;多一個就不逐版讀,終點那版有清單就當成改到
    cap = m._RISK_PATHS_MAINLINE_MAX
    check("S53 前置:主線候選上限是 8", cap == 8, str(cap))
    k, kg, kw, kc, _kmain = _rkp_repo(None, branch=False)
    shas = []
    for i in range(cap + 1):
        kw(f"notes/n{i}.md", f"# {i}\n")
        kw(_RKP_REL, _rkp_decl(f"docs/n{i}/**"))
        shas.append(kc(f"mainline {i}"))
    kg("checkout", "-q", "--orphan", "lone")
    kw(_RKP_REL, _rkp_decl("src/Payments/**"))
    kw("src/Misc/Other.cs", "class Other {}\n")
    ktip = kc("orphan with list")
    kg("branch", "-D", "main")
    for i, sha in enumerate(shas[:cap]):
        kg("update-ref", f"refs/remotes/r{i}/main", sha)
    check("S53 前置:剛好 8 個不同的主線頂端", m._risk_paths_mainline_tips(k) == (shas[:cap], None), str(m._risk_paths_mainline_tips(k)))
    kg("update-ref", "refs/remotes/dup/master", shas[0])
    check("S53: 指到同一個提交的候選只算一個", m._risk_paths_mainline_tips(k) == (shas[:cap], None), str(m._risk_paths_mainline_tips(k)))
    names = [f"notes/n{i}.md" for i in range(3)]
    with patch.object(m, "_diff_changed_names", lambda root, r_: names):
        at_cap = _rkp_quick(k, rng(ktip), [])
    check("S53: 剛好 8 個 → 照常逐條比(清單外的改動不因敏感路徑升)", "敏感路徑" not in at_cap.get("tier_reason", "") and (at_cap.get("risk_paths") or {}).get("state") == "ok"
          and (at_cap.get("risk_paths") or {}).get("hits") == [], str(at_cap.get("tier_reason")))
    kg("update-ref", f"refs/remotes/r{cap}/main", shas[cap])
    check("S53 單元:第 9 個 → 回「太多」", m._risk_paths_mainline_tips(k) == ([], "too-many-mainlines"), str(m._risk_paths_mainline_tips(k)))
    with patch.object(m, "_diff_changed_names", lambda root, r_: names):
        over = _rkp_quick(k, rng(ktip), [])
    check("S53: 超過上限(內容不同的清單 9 份)→ 往嚴的那邊倒:high、理由講清單太多、不列命中",
          over.get("tier") == "high" and "內容不同的敏感路徑清單超過" in over.get("tier_reason", "") and "當成改到" in over.get("tier_reason", "")
          and (over.get("risk_paths") or {}).get("hits") == [] and (over.get("risk_paths") or {}).get("why") == "no-base", str(over.get("tier_reason")))
    with patch.object(m, "_diff_changed_names", lambda root, r_: ["governance/review-reports/x/r1.md"]):
        over_books = _rkp_quick(k, rng(ktip), [])
    check("S53: 超過上限但只改卷證 → 不因敏感路徑升級", "敏感路徑" not in over_books.get("tier_reason", ""), str(over_books.get("tier_reason")))
    # 列主線候選時 git 失敗、補讀主線頂端那一版時 git 失敗 → 改看終點那一版(先退回 8 份,不讓超過上限蓋掉 git 失敗)
    kg("update-ref", "-d", f"refs/remotes/r{cap}/main")
    real = m._lens_git
    nonzero = subprocess.CompletedProcess([], 128, "", "boom")
    for label, fails, ret in (("列遠端追蹤分支", lambda a: a[0] == "for-each-ref", None), ("列遠端追蹤分支(回非零)", lambda a: a[0] == "for-each-ref", nonzero),
                              ("解本機 main", lambda a: a[0] == "rev-parse" and "refs/heads/main^{commit}" in a, None),
                              ("解本機 master", lambda a: a[0] == "rev-parse" and "refs/heads/master^{commit}" in a, None),
                              ("解 main 的上游", lambda a: a[0] == "rev-parse" and "main@{upstream}^{commit}" in a, None)):
        def failing(root, *a, _f=fails, _r=ret, **kk):
            return _r if a and _f(a) else real(root, *a, **kk)
        with patch.object(m, "_lens_git", failing):
            tips = m._risk_paths_mainline_tips(d)
            gf = _rkp_quick(k, rng(ktip), [])
        check(f"S53: {label}時 git 失敗 → 回 git 讀不出、改看終點那一版(有清單就 high)",
              tips == ([], "decl-git-failed") and gf.get("tier") == "high" and "讀不出" in gf.get("tier_reason", "")
              and (gf.get("risk_paths") or {}).get("why") == "git-failed", str((tips, gf.get("tier_reason"), gf.get("risk_paths"))))

    def tree_fails_on_tip(root, *a, **kk):
        return None if "ls-tree" in a and _RKP_REL in a and shas[3] in a else real(root, *a, **kk)
    with patch.object(m, "_lens_git", tree_fails_on_tip):
        gf2 = _rkp_quick(k, rng(ktip), [])
    check("S53: 補讀其中一個主線頂端時 git 失敗 → 改看終點那一版(有清單就 high)、why 是 git-failed",
          gf2.get("tier") == "high" and "讀不出" in gf2.get("tier_reason", "") and (gf2.get("risk_paths") or {}).get("why") == "git-failed",
          str((gf2.get("tier_reason"), gf2.get("risk_paths"))))
    print("  ✓ t_risk_paths_union_mainline_tips")


def _rkp_lone_second_push(main_decl=None, lone_decl=None):
    """孤兒分支的第二次推送:main 與 refs/remotes/origin/main 同一個提交、宣告檔是 main_decl(預設列付款資料夾);孤兒分支 lone 的
    第一個提交只有 src/Cat/C.cs(lone_decl 不是 None 就再帶一份宣告檔),refs/remotes/origin/lone 指它。回 (d, g, w, c, main 的提交, lone 的第一個提交)。"""
    d, g, w, c, main_sha = _rkp_repo(_rkp_decl("src/Payments/**") if main_decl is None else main_decl, branch=False)
    g("update-ref", "refs/remotes/origin/main", main_sha)
    g("checkout", "-q", "--orphan", "lone")
    g("rm", "-rqf", ".")
    w("src/Cat/C.cs", "class C {}\n")
    if lone_decl is not None:
        w(_RKP_REL, lone_decl)
    o1 = c("orphan root")
    g("update-ref", "refs/remotes/origin/lone", o1)
    return d, g, w, c, main_sha, o1


_RKP_LOST_SRC = "算不出跟主線的分岔點,讀的是範圍終點那一版的清單"
_RKP_SIX_KEYS = ["hits", "hits_total", "list_changed", "ref", "state", "why"]


def t_risk_paths_union_always_orphan_second_push():
    """[S54][S56] 跟主線沒有共同祖先的分支第二次推送(範圍起點是它自己上次推的提交):主線頂端的清單照樣併進來逐支比——
    終點那版沒有宣告檔、改到主線頂端清單列的檔 → high、列出那支檔、理由講另併了主線頂端;沒改到清單列的路徑 → 不升;
    終點那版自己有不是空的清單 → 照舊當成改到(原本的保守行為沒有變弱),命中主線頂端清單的檔另外照列。
    翻紅釘:算不出分岔點的那幾條路不併主線頂端 → 第一組回 standard;拿掉「終點那版有清單就當成改到」→ 保守那組翻紅。"""
    m = _load_lumos_inproc()
    d, g, w, c, main_sha, o1 = _rkp_lone_second_push()
    w("src/Payments/P.cs", "class P {}\n")
    o2 = c("orphan adds payment file")
    check("S54 前置:孤兒分支跟主線沒有共同祖先、它兩個提交都沒有宣告檔、主線頂端有",
          g("merge-base", o1, "main").returncode == 1 and m._risk_paths_at(d, o1)[1] == "missing" and m._risk_paths_at(d, o2)[1] == "missing"
          and m._risk_paths_at(d, main_sha) == (["src/Payments/**", "src/Payments"], "ok", ""), g("merge-base", o1, "main").stderr)
    r, data = _rkp_cli(d, "origin/lone..lone")
    rp = data.get("risk_paths") or {}
    check("S54: 孤兒分支第二次推送、改到主線頂端清單列的檔 → high、命中那支檔",
          data.get("tier") == "high" and rp.get("hits") == ["src/Payments/P.cs"] and rp.get("hits_total") == 1, str(data.get("tier_reason")) + r.stderr[-300:])
    check("S54: 理由講算不出分岔點、讀的是終點那一版、另併了主線頂端的清單",
          data.get("tier_reason") == f"改到專案宣告的敏感路徑(src/Payments/P.cs;{_RKP_LOST_SRC},另併了主線頂端的清單)", str(data.get("tier_reason")))
    check("S54: why 照舊是 no-common-ancestor、state 是 ok、ref 是終點那一版、不算改清單、沒有多出對外的鍵",
          rp.get("why") == "no-common-ancestor" and rp.get("state") == "ok" and rp.get("ref") == "lone" and rp.get("list_changed") is False
          and sorted(rp) == _RKP_SIX_KEYS, str(rp))
    # 主線頂端有清單、這次沒改到清單列的路徑、終點那版沒有宣告檔 → 不升
    w("src/Cat/D.cs", "class D {}\n")
    o3 = c("orphan adds catalog file")
    quiet = _rkp_quick(d, f"{o2}..{o3}", ["src/Cat/D.cs"])
    check("S56: 主線頂端有清單、沒改到清單列的路徑、終點那版沒有宣告檔 → 不升、state 是 ok、沒有命中",
          quiet.get("tier") == "standard" and quiet.get("tier_reason") == "有程式檔改動、沒命中風險型樣"
          and (quiet.get("risk_paths") or {}).get("state") == "ok" and (quiet.get("risk_paths") or {}).get("hits") == [], str(quiet))
    # 終點那版自己有不是空的清單:照舊當成改到、不看有沒有命中
    w(_RKP_REL, _rkp_decl("src/Cat/**"))
    o4 = c("orphan adds its own list")
    w("src/Other/O.cs", "class O {}\n")
    o5 = c("orphan adds another file")
    own = _rkp_quick(d, f"{o4}..{o5}", ["src/Other/O.cs"])
    check("S56: 終點那版自己有清單 → 照舊 high、理由講算不出分岔點與終點那一版有清單、不列命中",
          own.get("tier") == "high" and own.get("tier_reason") == "算不出敏感路徑清單該讀哪一版(起點跟主線沒有共同祖先),範圍終點那一版有清單,當成改到"
          and (own.get("risk_paths") or {}).get("hits") == [], str(own.get("tier_reason")))
    w("src/Payments/Q.cs", "class Q {}\n")
    o6 = c("orphan adds second payment file")
    both = _rkp_quick(d, f"{o5}..{o6}", ["src/Payments/Q.cs"])
    check("S56: 終點那版有清單、又改到主線頂端清單列的檔 → 命中那一句與當成改到那一句都有",
          both.get("tier") == "high" and (both.get("risk_paths") or {}).get("hits") == ["src/Payments/Q.cs"]
          and both.get("tier_reason", "").startswith("改到專案宣告的敏感路徑(src/Payments/Q.cs;")
          and both.get("tier_reason", "").endswith(";算不出敏感路徑清單該讀哪一版(起點跟主線沒有共同祖先),範圍終點那一版有清單,當成改到"), str(both.get("tier_reason")))
    w("governance/review-reports/x/r1.md", "# r1\n")
    o7 = c("books only")
    books = _rkp_quick(d, f"{o6}..{o7}", [])
    check("S56: 終點那版有清單、但這次只改卷證 → 不因敏感路徑升級", books.get("tier") == "light" and "敏感路徑" not in books.get("tier_reason", ""),
          str(books.get("tier_reason")))
    # 主線頂端列不出來(超過上限、列的時候 git 失敗)或那一版 git 讀不出:照原本的退路——終點那版有清單就當成改到、沒有就不升,
    # 原因碼與理由照舊講算不出分岔點(不改口成 git 讀不出)
    from unittest.mock import patch
    real = m._lens_git
    want = "算不出敏感路徑清單該讀哪一版(起點跟主線沒有共同祖先),範圍終點那一版有清單,當成改到"

    def no_refs(root, *a, **k):
        return None if a and a[0] == "for-each-ref" else real(root, *a, **k)

    def no_tip_tree(root, *a, **k):
        return None if "ls-tree" in a and _RKP_REL in a and main_sha in a else real(root, *a, **k)
    for label, ctx in (("主線頂端超過上限", lambda: patch.object(m, "_risk_paths_mainline_tips", lambda root: ([], "too-many-mainlines"))),
                       ("列主線頂端時 git 失敗", lambda: patch.object(m, "_lens_git", no_refs)),
                       ("讀主線頂端那一版時 git 失敗", lambda: patch.object(m, "_lens_git", no_tip_tree))):
        with ctx():
            has = _rkp_quick(d, f"{o4}..{o5}", ["src/Other/O.cs"])
            hasnt = _rkp_quick(d, f"{o2}..{o3}", ["src/Cat/D.cs"])
        check(f"S56({label}): 終點那版有清單 → high、理由與原因碼照舊講沒有共同祖先",
              has.get("tier") == "high" and has.get("tier_reason") == want and (has.get("risk_paths") or {}).get("why") == "no-common-ancestor"
              and (has.get("risk_paths") or {}).get("ref") == o5, str(has))
        if label == "主線頂端超過上限":
            check(f"S56({label}): 終點那版沒有宣告檔 → 清單讀不完、往嚴的那邊倒(high)、原因碼照舊",
                  hasnt.get("tier") == "high" and "內容不同的敏感路徑清單超過" in (hasnt.get("tier_reason") or "")
                  and (hasnt.get("risk_paths") or {}).get("why") == "no-common-ancestor", str(hasnt))
        else:
            check(f"S56({label}): 終點那版沒有宣告檔 → 不升、原因碼照舊",
                  hasnt.get("tier") == "standard" and (hasnt.get("risk_paths") or {}).get("why") == "no-common-ancestor"
                  and (hasnt.get("risk_paths") or {}).get("state") == "missing", str(hasnt))
    # 同一條退路、範圍終點是工作目錄:看的是工作目錄那支檔,ref 寫 worktree
    with patch.object(m, "_risk_paths_mainline_tips", lambda root: ([], "too-many-mainlines")):
        wt = _rkp_quick(d, o5, [])
    check("S56(主線頂端超過上限、終點是工作目錄): 看工作目錄那支檔、ref 是 worktree、理由講工作目錄有清單(遠端分支頂端那版命中的檔另外照列)",
          (wt.get("risk_paths") or {}).get("ref") == "worktree" and wt.get("tier") == "high"
          and (wt.get("tier_reason") or "").endswith("算不出敏感路徑清單該讀哪一版(起點跟主線沒有共同祖先),工作目錄有清單,當成改到"), str(wt))
    print("  ✓ t_risk_paths_union_always_orphan_second_push")


def t_risk_paths_union_always_tip_unreadable():
    """[S57] 算不出分岔點時主線頂端那版的宣告檔讀不懂 → 照讀不懂升、理由講讀不懂的是主線頂端那一版;只改帳本與卷證不升;
    終點那版自己也讀不懂時,理由照舊講算不出分岔點與終點那一版讀不懂。
    翻紅釘:算不出分岔點的路不併主線頂端 → 第一組回 standard;補讀的版本讀不懂不蓋過「沒有宣告檔」→ 第一組翻紅。"""
    m = _load_lumos_inproc()
    d, g, w, c, main_sha, o1 = _rkp_lone_second_push(main_decl="{壞")
    w("src/Cat/D.cs", "class D {}\n")
    o2 = c("orphan adds catalog file")
    bad = _rkp_quick(d, f"{o1}..{o2}", ["src/Cat/D.cs"])
    check("S57: 孤兒分支第二次推送、主線頂端的宣告檔讀不懂 → high、state 是 unreadable、ref 是終點那一版",
          bad.get("tier") == "high" and (bad.get("risk_paths") or {}).get("state") == "unreadable" and (bad.get("risk_paths") or {}).get("ref") == o2
          and (bad.get("risk_paths") or {}).get("why") == "no-common-ancestor", str(bad.get("tier_reason")) + str(bad.get("risk_paths")))
    check("S57: 理由逐字講讀不懂的是主線頂端那一版",
          bad.get("tier_reason") == f"敏感路徑宣告檔讀不懂({m._RISK_PATHS_BAD_JSON};讀不懂的是主線頂端 {main_sha[:12]} 那一版),當成改到", str(bad.get("tier_reason")))
    w("governance/review-reports/x/r1.md", "# r1\n")
    o3 = c("books only")
    books = _rkp_quick(d, f"{o2}..{o3}", [])
    check("S57: 主線頂端讀不懂、但這次只改卷證 → 不因敏感路徑升級、state 照實是 unreadable",
          books.get("tier") == "light" and "敏感路徑" not in books.get("tier_reason", "") and (books.get("risk_paths") or {}).get("state") == "unreadable",
          str(books.get("tier_reason")) + str(books.get("risk_paths")))
    # 終點那版自己有清單、主線頂端讀不懂:理由講的是主線頂端那一版讀不懂(不說成終點那一版讀不懂)
    w(_RKP_REL, _rkp_decl("src/Cat/**"))
    o4 = c("orphan adds its own list")
    w("src/Other/O.cs", "class O {}\n")
    o5 = c("orphan adds another file")
    mix = _rkp_quick(d, f"{o4}..{o5}", ["src/Other/O.cs"])
    check("S57: 終點那版有清單、主線頂端讀不懂 → high、理由講讀不懂的是主線頂端那一版、不說終點那一版讀不懂",
          mix.get("tier") == "high" and f"讀不懂的是主線頂端 {main_sha[:12]} 那一版" in mix.get("tier_reason", "")
          and "範圍終點那一版的宣告檔讀不懂" not in mix.get("tier_reason", ""), str(mix.get("tier_reason")))
    # 終點那版自己也讀不懂:照舊講算不出分岔點、終點那一版讀不懂
    w(_RKP_REL, "[")
    o6 = c("orphan breaks its own list")
    w("src/Other/O2.cs", "class O2 {}\n")
    o7 = c("orphan adds a third file")
    twice = _rkp_quick(d, f"{o6}..{o7}", ["src/Other/O2.cs"])
    check("S57: 終點那版與主線頂端都讀不懂 → 理由照舊講算不出分岔點與終點那一版讀不懂",
          twice.get("tier") == "high" and twice.get("tier_reason", "").startswith("算不出敏感路徑清單該讀哪一版(起點跟主線沒有共同祖先),範圍終點那一版的宣告檔讀不懂(")
          and "讀不懂的是主線頂端" not in twice.get("tier_reason", ""), str(twice.get("tier_reason")))
    print("  ✓ t_risk_paths_union_always_tip_unreadable")


def t_risk_paths_union_always_stale_main_two_pushes():
    """[S55][S58] 有分岔點、或本機沒有主線時,主線頂端的清單也一律併:本機 main 落後又沒設上游、分支分兩次推(第一次刪清單、
    第二次改付款的檔)→ 照遠端追蹤分支那個主線頂端的清單升;本機沒有 main 與 master、只有遠端追蹤分支的 main 有清單 → 同樣升。
    翻紅釘:有分岔點時只補讀範圍起點 → 第一組回 standard;本機沒有主線時不補讀 → 第二組回 standard。"""
    from unittest.mock import patch
    m = _load_lumos_inproc()
    d, g, w, c, c1 = _rkp_repo(None, branch=False)
    w(_RKP_REL, _rkp_decl("src/Payments/**"))
    w("src/Payments/A.cs", "class A {}\n")
    c2 = c("mainline adds list")
    g("update-ref", "refs/remotes/origin/main", c2)
    g("checkout", "-qb", "feat")
    g("update-ref", "refs/heads/main", c1)
    g("rm", "-q", _RKP_REL)
    f1 = c("feat drops list")
    g("update-ref", "refs/remotes/origin/feat", f1)
    w("src/Payments/A.cs", "class A {}\nclass A2 {}\n")
    c("feat edits payment file")
    check("S55 前置:本機 main 沒有上游、落後在沒有清單的提交、分岔點算出來就是它、範圍起點那版也沒有宣告檔",
          g("rev-parse", "--verify", "-q", "main@{upstream}").returncode != 0 and g("merge-base", f1, "main").stdout.strip() == c1
          and m._risk_paths_at(d, c1)[1] == "missing" and m._risk_paths_at(d, f1)[1] == "missing", g("merge-base", f1, "main").stdout)
    r, data = _rkp_cli(d, "origin/feat..HEAD")
    rp = data.get("risk_paths") or {}
    check("S55: 本機 main 落後、分兩次推 → high、命中付款那支檔", data.get("tier") == "high" and rp.get("hits") == ["src/Payments/A.cs"],
          str(data.get("tier_reason")) + r.stderr[-300:])
    check("S55: 理由講分岔點那一版、另併了主線頂端的清單(範圍起點那版沒多帶樣式,不講)",
          data.get("tier_reason") == f"改到專案宣告的敏感路徑(src/Payments/A.cs;清單讀的是跟主線分岔點 {c1[:12]} 那一版,另併了主線頂端的清單)", str(data.get("tier_reason")))
    check("S55: state 是 ok、ref 照舊是分岔點那一版、why 是空的、不算改清單、沒有多出對外的鍵",
          rp.get("state") == "ok" and rp.get("ref") == c1 and rp.get("why") == "" and rp.get("list_changed") is False and sorted(rp) == _RKP_SIX_KEYS, str(rp))
    # 範圍起點那版與主線頂端那版各多帶一條樣式:兩條都算,範圍起點排在主線頂端前面(樣式的順序與理由句的順序都是)
    g("checkout", "-q", f1)
    w(_RKP_REL, _rkp_decl("src/Catalog/**"))
    f2 = c("earlier push adds its own list")
    _rkp_edit(w, _RKP_CAT)
    w("src/Payments/A.cs", "class A {}\nclass A3 {}\n")
    c("catalog and payment")
    seen_pats = []
    real_match = m._glob_first_match

    def spy(path, pats):
        seen_pats.append(list(pats))
        return real_match(path, pats)
    with patch.object(m, "_glob_first_match", spy):
        mix = _rkp_quick(d, f"{f2}..HEAD", [_RKP_CAT, "src/Payments/A.cs"])
    check("S55: 範圍起點與主線頂端各多帶一條 → 兩支都命中、聯集的順序是範圍起點在前",
          mix.get("tier") == "high" and (mix.get("risk_paths") or {}).get("hits") == [_RKP_CAT, "src/Payments/A.cs"]
          and seen_pats and seen_pats[0] == ["src/Catalog/**", "src/Catalog", "src/Payments/**", "src/Payments"], str((mix.get("risk_paths"), seen_pats[:1])))
    check("S55: 理由先講另併了範圍起點那一版、再講另併了主線頂端",
          mix.get("tier_reason", "").endswith(f"清單讀的是跟主線分岔點 {c1[:12]} 那一版,另併了範圍起點那一版的清單,另併了主線頂端的清單)"), str(mix.get("tier_reason")))
    # 本機沒有 main 與 master、只有遠端追蹤分支的 main 有清單;範圍起點是分支上次推的提交(那版是空清單)
    e, eg, ew, ec, ebase = _rkp_repo(_rkp_decl("src/Payments/**"))
    eg("update-ref", "refs/remotes/origin/main", ebase)
    ew(_RKP_REL, _rkp_decl())
    mid = ec("earlier push empties list")
    eg("branch", "-D", "main")
    _rkp_edit(ew, _RKP_CS)
    ec("pay")
    check("S58 前置:本機沒有 main 與 master(既有的認主線函式認不到)、主線頂端只有遠端追蹤分支那一個",
          m._mainline_ref(e) is None and m._risk_paths_mainline_tips(e) == ([ebase], None), str(m._risk_paths_mainline_tips(e)))
    out = _rkp_quick(e, f"{mid}..HEAD", [_RKP_CS])
    orp = out.get("risk_paths") or {}
    check("S58: 本機沒有主線、遠端追蹤分支的 main 有清單 → high、命中、why 是 no-mainline、ref 照舊是範圍起點",
          out.get("tier") == "high" and orp.get("hits") == [_RKP_CS] and orp.get("why") == "no-mainline" and orp.get("ref") == mid and orp.get("state") == "ok", str(orp))
    check("S58: 理由講本機沒有主線、讀的是範圍起點那一版、另併了主線頂端的清單",
          out.get("tier_reason") == f"改到專案宣告的敏感路徑({_RKP_CS};本機沒有主線,讀的是範圍起點那一版的清單,另併了主線頂端的清單)", str(out.get("tier_reason")))
    print("  ✓ t_risk_paths_union_always_stale_main_two_pushes")


def _rkp_shallow_clone(src):
    """把 src 的 feat 分支做成深度 1 的淺層複製、再單獨抓主線成本機 main(算分岔點回的結果跟沒有共同祖先一樣)。回 (複製的路徑, 跑 git 的函式, 頂端提交)。"""
    import subprocess as _sp
    dst = Path(tempfile.mkdtemp(prefix="gctl-rp-shallow-")) / "clone"
    _sp.run(["git", "clone", "-q", "--depth", "1", "--branch", "feat", f"file://{src}", str(dst)], capture_output=True)
    sh = lambda *a: _sp.run(["git", "-C", str(dst), *a], capture_output=True, text=True)
    sh("config", "user.email", "t@t.t"); sh("config", "user.name", "t")
    sh("fetch", "-q", "--depth", "1", "origin", "main:main")
    return dst, sh, sh("rev-parse", "HEAD").stdout.strip()


def t_risk_paths_union_always_shallow_and_git_failed():
    """[S59] 淺層複製算不出分岔點、或算分岔點時 git 失敗,而本機有主線頂端帶清單、終點那版沒有宣告檔:照主線頂端的清單逐支比,
    命中才升、沒命中不升。翻紅釘:這兩條路不併主線頂端 → 命中那兩組回 standard。"""
    from unittest.mock import patch
    m = _load_lumos_inproc()
    src, sg, sw, sc, _sbase = _rkp_repo(_rkp_decl("src/Payments/**"))
    sg("rm", "-q", _RKP_REL)
    sc("feat drops list")
    sg("checkout", "-q", "main")
    sw("src/Misc/Other.cs", "class Other {}\n")
    sc("main moves on")
    dst, sh, tip = _rkp_shallow_clone(src)
    (dst / _RKP_CAT).write_text(_RKP_FILES[_RKP_CAT].replace("return total", "return total + fee"), encoding="utf-8")
    sh("commit", "-qam", "catalog")
    k1 = sh("rev-parse", "HEAD").stdout.strip()
    (dst / _RKP_CS).write_text(_RKP_FILES[_RKP_CS].replace("return total", "return total + fee"), encoding="utf-8")
    sh("commit", "-qam", "pay")
    k2 = sh("rev-parse", "HEAD").stdout.strip()
    check("S59 前置:本機是淺層複製、算分岔點回 1、終點那版沒有宣告檔、本機 main 那版有清單",
          sh("rev-parse", "--is-shallow-repository").stdout.strip() == "true" and sh("merge-base", tip, "main").returncode == 1
          and m._risk_paths_at(dst, k2)[1] == "missing" and m._risk_paths_at(dst, "main")[1] == "ok", sh("merge-base", tip, "main").stderr)
    miss = _rkp_quick(dst, f"{tip}..{k1}")
    check("S59: 淺層複製、主線頂端有清單、沒改到清單列的檔 → 不升、why 是 shallow、state 是 ok",
          miss.get("tier") == "standard" and (miss.get("risk_paths") or {}).get("why") == "shallow" and (miss.get("risk_paths") or {}).get("state") == "ok"
          and (miss.get("risk_paths") or {}).get("hits") == [], str(miss.get("tier_reason")) + str(miss.get("risk_paths")))
    hit = _rkp_quick(dst, f"{k1}..{k2}", [_RKP_CS])
    check("S59: 淺層複製、改到主線頂端清單列的檔 → high、命中、理由講另併了主線頂端",
          hit.get("tier") == "high" and (hit.get("risk_paths") or {}).get("hits") == [_RKP_CS] and (hit.get("risk_paths") or {}).get("why") == "shallow"
          and hit.get("tier_reason") == f"改到專案宣告的敏感路徑({_RKP_CS};{_RKP_LOST_SRC},另併了主線頂端的清單)", str(hit.get("tier_reason")))
    # 算分岔點時 git 讀不出
    real = m._lens_git

    def no_mb(root, *a, **k):
        return None if a and a[0] == "merge-base" else real(root, *a, **k)
    e, eg, ew, ec, _ebase = _rkp_repo(_rkp_decl("src/Payments/**"))
    eg("rm", "-q", _RKP_REL)
    mid = ec("earlier push drops list")
    _rkp_edit(ew, _RKP_CAT)
    h1 = ec("catalog")
    _rkp_edit(ew, _RKP_CS)
    h2 = ec("pay")
    with patch.object(m, "_lens_git", no_mb):
        gmiss = _rkp_quick(e, f"{mid}..{h1}")
        ghit = _rkp_quick(e, f"{h1}..{h2}", [_RKP_CS])
    check("S59: 算分岔點時 git 失敗、主線頂端有清單、沒改到清單列的檔 → 不升、why 是 git-failed",
          gmiss.get("tier") == "standard" and (gmiss.get("risk_paths") or {}).get("why") == "git-failed" and (gmiss.get("risk_paths") or {}).get("state") == "ok",
          str(gmiss.get("tier_reason")) + str(gmiss.get("risk_paths")))
    check("S59: 算分岔點時 git 失敗、改到主線頂端清單列的檔 → high、命中、ref 是終點那一版",
          ghit.get("tier") == "high" and (ghit.get("risk_paths") or {}).get("hits") == [_RKP_CS] and (ghit.get("risk_paths") or {}).get("ref") == h2
          and "另併了主線頂端的清單" in ghit.get("tier_reason", ""), str(ghit.get("tier_reason")) + str(ghit.get("risk_paths")))
    print("  ✓ t_risk_paths_union_always_shallow_and_git_failed")


def t_risk_paths_union_always_no_reread():
    """[S60] 主線頂端跟已經讀過的版本是同一個提交時不重複讀(去重照完整提交編號):常見流程(本機 main、遠端追蹤分支的 main、分岔點
    同一個提交)宣告只讀一次;範圍起點剛好是主線頂端時只讀一次;本機沒有主線、範圍寫成縮短的提交編號或分支名也認得出是同一個提交。
    翻紅釘:拿掉去重 → 讀的次數變多;去重改照字面比 → 縮短編號與分支名那幾組多讀一次。"""
    from unittest.mock import patch
    m = _load_lumos_inproc()
    real_at, reads = m._risk_paths_at, []

    def counting_at(root, ref):
        reads.append(ref)
        return real_at(root, ref)
    d, g, w, c, base = _rkp_repo(_rkp_decl("src/Payments/**"))
    g("update-ref", "refs/remotes/origin/main", base)
    _rkp_edit(w, _RKP_CS)
    c("pay")
    real_git, resolves = m._lens_git, []

    def git_spy(root, *a, **k):
        if a and a[0] == "rev-parse" and "--end-of-options" in a and f"{base}^{{commit}}" in a:
            resolves.append(a)
        return real_git(root, *a, **k)
    with patch.object(m, "_risk_paths_at", counting_at), patch.object(m, "_lens_git", git_spy):
        plain = _rkp_quick(d, f"{base}..HEAD", [_RKP_CS])
    check("S60: 常見流程(本機 main、遠端 main、分岔點同一個提交)→ 宣告只讀一次、理由不講另併",
          reads == [base] and plain.get("tier") == "high" and "另併" not in plain.get("tier_reason", ""), str((reads, plain.get("tier_reason"))))
    check("S60: 主要那一版已經是完整提交編號時不再多問 git 一次(那個編號只在解範圍起點時解一次)", len(resolves) == 1, str(resolves))
    # 本機 main 落後、遠端追蹤分支的 main 剛好就是範圍起點:起點那一版只讀一次,叫法照舊是範圍起點
    s, sg, sw, sc, old, sbase = _rkp_stale_main()
    sg("update-ref", "refs/remotes/origin/main", sbase)
    _rkp_edit(sw, _RKP_CS)
    sc("pay")
    reads.clear()
    with patch.object(m, "_risk_paths_at", counting_at):
        stale = _rkp_quick(s, f"{sbase}..HEAD", [_RKP_CS])
    check("S60: 範圍起點剛好是主線頂端 → 分岔點與起點各讀一次、理由只講另併了範圍起點那一版",
          reads == [old, sbase] and stale.get("tier_reason", "").endswith(f"清單讀的是跟主線分岔點 {old[:12]} 那一版,另併了範圍起點那一版的清單)"),
          str((reads, stale.get("tier_reason"))))
    # 本機沒有主線、主要那一版(範圍起點)寫成縮短的提交編號,遠端追蹤分支的 main 就是它 → 只讀一次
    g("branch", "-m", "main", "trunk")
    reads.clear()
    with patch.object(m, "_risk_paths_at", counting_at):
        nomain = _rkp_quick(d, f"{base[:10]}..HEAD", [_RKP_CS])
    check("S60: 本機沒有主線、主線頂端就是範圍起點(範圍寫成縮短的提交編號)→ 只讀一次、理由不講另併",
          reads == [base[:10]] and (nomain.get("risk_paths") or {}).get("why") == "no-mainline" and "另併" not in nomain.get("tier_reason", ""),
          str((reads, nomain.get("tier_reason"))))
    # 範圍從空樹算、終點寫成分支名,主線頂端就是它 → 只讀一次
    e, _eg, _ew, _ec, _ehead = _rkp_repo(_rkp_decl("src/Payments/**"), branch=False)
    reads.clear()
    with patch.object(m, "_risk_paths_at", counting_at):
        same = _rkp_quick(e, f"{_RKP_EMPTY_TREE}..main", [_RKP_CS])
    check("S60: 範圍從空樹算、終點寫成分支名、主線頂端就是它 → 只讀一次", reads == ["main"] and same.get("tier") == "high" and "另併" not in same.get("tier_reason", ""),
          str((reads, same.get("tier_reason"))))
    # 終點是工作目錄(主要那一版沒有提交編號可解):不拿空值去問 git、主線頂端照讀
    real = m._lens_git
    odd = []

    def none_spy(root, *a, **k):
        if any("None" in str(x) for x in a):
            odd.append(a)
        return real(root, *a, **k)
    reads.clear()
    with patch.object(m, "_lens_git", none_spy), patch.object(m, "_risk_paths_at", counting_at):
        wt = _rkp_quick(e, _RKP_EMPTY_TREE, [_RKP_CS])
    check("S60: 終點是工作目錄 → 讀工作目錄與主線頂端各一次、沒有拿空值當版本去問 git", reads == [None, _ehead] and odd == [] and wt.get("tier") == "high",
          str((reads, odd, wt.get("tier_reason"))))
    # 主要那一版解不成提交編號(git 失敗)→ 不去重、主線頂端照讀(只會多讀,不會少讀)

    def no_head_sha(root, *a, **k):
        return None if a and a[0] == "rev-parse" and "main^{commit}" in a and "--end-of-options" in a else real(root, *a, **k)
    reads.clear()
    with patch.object(m, "_lens_git", no_head_sha), patch.object(m, "_risk_paths_at", counting_at):
        blind = _rkp_quick(e, f"{_RKP_EMPTY_TREE}..main", [_RKP_CS])
    check("S60: 主要那一版解不成提交編號 → 主線頂端照讀一次、照樣 high", len(reads) == 2 and reads[0] == "main" and blind.get("tier") == "high", str((reads, blind.get("tier_reason"))))
    print("  ✓ t_risk_paths_union_always_no_reread")


def t_risk_paths_extra_unreadable_over_missing():
    """[S61] 主要那一版沒有宣告檔、補讀的那一版(範圍起點;另一組是主線頂端)的宣告檔讀不懂 → 照讀不懂升、理由講讀不懂的是哪一版;
    只改帳本與卷證不升。翻紅釘:補讀的版本讀不懂只在主要那一版讀得到時才算 → 兩組都回 standard。"""
    m = _load_lumos_inproc()
    d, g, w, c, base = _rkp_repo(None)
    w(_RKP_REL, "{壞")
    mid = c("earlier push adds broken list")
    _rkp_edit(w, _RKP_CAT)
    head = c("catalog")
    check("S61 前置:分岔點那版沒有宣告檔、範圍起點那版讀不懂", m._risk_paths_at(d, base)[1] == "missing" and m._risk_paths_at(d, mid)[1] == "unreadable", "")
    out = _rkp_quick(d, f"{mid}..{head}")
    check("S61: 分岔點那版沒有宣告檔、範圍起點那版讀不懂 → high、state 是 unreadable、ref 照舊是分岔點那一版",
          out.get("tier") == "high" and (out.get("risk_paths") or {}).get("state") == "unreadable" and (out.get("risk_paths") or {}).get("ref") == base,
          str(out.get("tier_reason")) + str(out.get("risk_paths")))
    check("S61: 理由逐字講讀不懂的是範圍起點那一版",
          out.get("tier_reason") == f"敏感路徑宣告檔讀不懂({m._RISK_PATHS_BAD_JSON};讀不懂的是範圍起點 {mid[:12]} 那一版),當成改到", str(out.get("tier_reason")))
    w("governance/review-reports/x/r1.md", "# r1\n")
    head2 = c("books only")
    books = _rkp_quick(d, f"{head}..{head2}", [])
    check("S61: 同樣的兩版、這次只改卷證 → 不因敏感路徑升級", books.get("tier") == "light" and "敏感路徑" not in books.get("tier_reason", "")
          and (books.get("risk_paths") or {}).get("state") == "unreadable", str(books.get("tier_reason")) + str(books.get("risk_paths")))
    # 另一組:補讀的是主線頂端(本機 main 落後在沒有宣告檔的提交,遠端追蹤分支的 main 那版讀不懂)
    t, tg, tw, tc, old = _rkp_repo(None, branch=False)
    tw(_RKP_REL, "{壞")
    broken = tc("mainline adds broken list")
    tg("checkout", "-qb", "feat", old)
    tg("update-ref", "refs/heads/main", old)
    tg("update-ref", "refs/remotes/origin/main", broken)
    _rkp_edit(tw, _RKP_CAT)
    tc("catalog")
    out2 = _rkp_quick(t, f"{old}..HEAD")
    check("S61: 分岔點那版沒有宣告檔、主線頂端那版讀不懂 → high、理由逐字講讀不懂的是主線頂端那一版",
          out2.get("tier") == "high" and (out2.get("risk_paths") or {}).get("state") == "unreadable"
          and out2.get("tier_reason") == f"敏感路徑宣告檔讀不懂({m._RISK_PATHS_BAD_JSON};讀不懂的是主線頂端 {broken[:12]} 那一版),當成改到", str(out2.get("tier_reason")))
    print("  ✓ t_risk_paths_extra_unreadable_over_missing")


def t_risk_paths_bookkeeping_listed_hits():
    """[S62] 清單列的是簿記檔或卷證資料夾(governance/**、docs/.governance-log.jsonl)而範圍只改那支簿記檔 → 命中、升 high:
    命中清單不套「只改簿記檔不升」那條豁免(那條只管清單讀不懂、算不出這類當成改到的情形)。
    翻紅釘:命中判斷加上簿記豁免 → 兩組都沒有命中。"""
    for pat, rel in (("governance/**", "governance/review-reports/x/r1.md"), ("docs/.governance-log.jsonl", "docs/.governance-log.jsonl")):
        d, g, w, c, base = _rkp_repo(_rkp_decl(pat), extra={"docs/.governance-log.jsonl": '{"a": 1}\n'})
        w(rel, '{"a": 1}\n{"a": 2}\n')
        c("books only")
        out = _rkp_quick(d, f"{base}..HEAD", [])
        check(f"S62({pat}): 只改清單列的簿記檔 → high、命中那支檔",
              out.get("tier") == "high" and (out.get("risk_paths") or {}).get("hits") == [rel] and (out.get("risk_paths") or {}).get("hits_total") == 1,
              str(out.get("tier_reason")) + str(out.get("risk_paths")))
        check(f"S62({pat}): 理由是命中那一句", out.get("tier_reason") == f"改到專案宣告的敏感路徑({rel};清單讀的是跟主線分岔點 {base[:12]} 那一版)", str(out.get("tier_reason")))
    print("  ✓ t_risk_paths_bookkeeping_listed_hits")


def t_risk_paths_list_change_any_route():
    """[S63] 「這次範圍改到宣告檔本身」不看清單讀哪一版:跟主線沒有共同祖先、淺層複製、算分岔點時 git 失敗、本機沒有主線這四條路上,
    範圍裡有刪掉或清空宣告檔的提交 → list_changed 是 true、升 high、理由說改了敏感路徑清單。
    翻紅釘:改清單本身只在有分岔點時才算 → 四條路全翻紅。"""
    from unittest.mock import patch
    m = _load_lumos_inproc()

    def expect(label, out):
        rp = out.get("risk_paths") or {}
        check(f"S63({label}): list_changed 是 true、high、理由說改了敏感路徑清單、沒有命中",
              rp.get("list_changed") is True and out.get("tier") == "high" and out.get("tier_reason") == "改了敏感路徑清單" and rp.get("hits") == [], str(out))
        return rp
    # 跟主線沒有共同祖先(主線沒有宣告檔,所以只有改清單這一條理由)
    for how in ("刪掉", "清空"):
        d, g, w, c, o1, o2 = _rkp_orphan(_rkp_decl("src/Payments/**"))
        g("rm", "-q", _RKP_REL) if how == "刪掉" else w(_RKP_REL, _rkp_decl())
        o3 = c("orphan drops list")
        rp = expect(f"沒有共同祖先、{how}", _rkp_quick(d, f"{o2}..{o3}", []))
        check(f"S63(沒有共同祖先、{how}): why 是 no-common-ancestor", rp.get("why") == "no-common-ancestor", str(rp))
    # 淺層複製(主線頂端有清單,但這次只改宣告檔、沒有命中)
    src, sg, sw, sc, _sbase = _rkp_repo(_rkp_decl("src/Payments/**"))
    _rkp_edit(sw, _RKP_OLD)
    sc("feat work")
    sg("checkout", "-q", "main")
    sw("src/Misc/Other.cs", "class Other {}\n")
    sc("main moves on")
    dst, sh, tip = _rkp_shallow_clone(src)
    sh("rm", "-q", _RKP_REL)
    sh("commit", "-qm", "drop list")
    k1 = sh("rev-parse", "HEAD").stdout.strip()
    (dst / ".lumos").mkdir(exist_ok=True)
    (dst / _RKP_REL).write_text(_rkp_decl(), encoding="utf-8")
    sh("add", "-A")
    sh("commit", "-qm", "empty list")
    k2 = sh("rev-parse", "HEAD").stdout.strip()
    check("S63 前置:本機是淺層複製、算分岔點回 1", sh("rev-parse", "--is-shallow-repository").stdout.strip() == "true" and sh("merge-base", tip, "main").returncode == 1, "")
    rp = expect("淺層複製、刪掉", _rkp_quick(dst, f"{tip}..{k1}", []))
    check("S63(淺層複製、刪掉): why 是 shallow", rp.get("why") == "shallow", str(rp))
    expect("淺層複製、清空(從沒有到空清單)", _rkp_quick(dst, f"{k1}..{k2}", []))
    # 算分岔點時 git 失敗
    real = m._lens_git

    def no_mb(root, *a, **k):
        return None if a and a[0] == "merge-base" else real(root, *a, **k)
    for how in ("刪掉", "清空"):
        e, eg, ew, ec, ebase = _rkp_repo(_rkp_decl("src/Payments/**"))
        eg("rm", "-q", _RKP_REL) if how == "刪掉" else ew(_RKP_REL, _rkp_decl())
        ehead = ec("drop list")
        with patch.object(m, "_lens_git", no_mb):
            rp = expect(f"算分岔點時 git 失敗、{how}", _rkp_quick(e, f"{ebase}..{ehead}", []))
        check(f"S63(算分岔點時 git 失敗、{how}): why 是 git-failed", rp.get("why") == "git-failed", str(rp))
    # 本機沒有主線
    for how in ("刪掉", "清空"):
        n, ng, nw, nc, nbase = _rkp_repo(_rkp_decl("src/Payments/**"))
        ng("branch", "-m", "main", "trunk")
        ng("rm", "-q", _RKP_REL) if how == "刪掉" else nw(_RKP_REL, _rkp_decl())
        nc("drop list")
        rp = expect(f"本機沒有主線、{how}", _rkp_quick(n, f"{nbase}..HEAD", []))
        check(f"S63(本機沒有主線、{how}): why 是 no-mainline", rp.get("why") == "no-mainline", str(rp))
    print("  ✓ t_risk_paths_list_change_any_route")
