# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_086_kotlin_rulepack:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── Kotlin 規則包與型錄(Projects/Android協程與API寫法機械檢查標準_計劃 S1–S3)──────────────
_KTPACK_REL = Path("configs") / "ast-grep" / "kotlin-android"
_KTCAT_REL = Path("skills") / "kotlin-idioms" / "checks-catalog.md"
_KTTPL_REL = Path("skills") / "kotlin-idioms" / "test-templates.md"


def _ktpack(copy=False, under=""):
    """載入規則包自檢程式當模組。copy=True:把規則包、型錄與行為測試範本複製到暫存目錄(同樣的相對位置),
    模組改指向複本,給「改壞一份看檢查抓不抓得到」用,不碰真檔。"""
    import importlib.util as U
    import shutil as _sh
    repo = Path(GRAPHCTL).resolve().parents[1]
    src = repo / _KTPACK_REL / "check.py"
    spec = U.spec_from_file_location("ktpack_check", src)
    m = U.module_from_spec(spec)
    spec.loader.exec_module(m)
    if copy:
        root = Path(tempfile.mkdtemp(prefix="gctl-ktpack-")) / under if under else Path(tempfile.mkdtemp(prefix="gctl-ktpack-"))
        _sh.copytree(repo / _KTPACK_REL, root / _KTPACK_REL)
        (root / _KTCAT_REL).parent.mkdir(parents=True, exist_ok=True)
        _sh.copy(repo / _KTCAT_REL, root / _KTCAT_REL)
        if (repo / _KTTPL_REL).is_file():
            _sh.copy(repo / _KTTPL_REL, root / _KTTPL_REL)   # 行為測試範本:改壞範本檔的測試要碰得到複本
        m.HERE = root / _KTPACK_REL
        m.CATALOG = root / _KTCAT_REL
        m.TEMPLATES = root / _KTTPL_REL
        m.TEST_ONLY_ANCESTOR = m.HERE / "samples" / "ancestor-named-test"
    return m


def _ktpack_sg():
    """找 ast-grep;CI 一定要有(計劃 S1:CI 裝釘版本 0.51.1,不略過),本機沒有回 None。"""
    import os as _os
    import shutil as _sh
    sg = _os.environ.get("LUMOS_AST_GREP") or _sh.which("ast-grep")
    if not sg and _os.environ.get("CI"):
        check("CI 上一定要有 ast-grep(釘 0.51.1)", False, "PATH 找不到 ast-grep")
    return sg   # 本機沒有回 None;呼叫端照 detekt 鄰居的做法先跑靜態那半再印沒驗到(_SrcOnly 專指缺來源 repo 的產物)


def _ktpack_edit(path, old, new):
    t = Path(path).read_text(encoding="utf-8")
    assert old in t, f"{path} 找不到要改的字:{old[:40]}"
    Path(path).write_text(t.replace(old, new, 1), encoding="utf-8")



def t_kotlin_rulepack_good_cross_rule():
    """好例樣本也要照每條會擋規則的標準寫:被別條會擋規則命中要報;刻意放別條壞寫法證明不重複報的,搬到 cross- 開頭的檔,
    跨規則檢查略過它,但它一定要被別條規則命中,也不算好例段數;本條規則命中自己的 cross- 檔照算好例誤報
    (Issues/Kotlin規則包代碼審放行的小問題 第 6 項,2026-11-09 逐處判完 17 處都是樣本該改)。
    翻紅釘:拿掉跨規則檢查 → 好例被別條命中那條紅;cross- 也照報 → 對照那條紅;拿掉 cross- 沒被命中的檢查 → 那條紅;
    cross- 算進好例段數 → 段數那條紅;review-fp- 檔一律豁免跨規則 → review-fp 那條紅。"""
    import shutil
    # 不需要 ast-grep 的那半(同 t_kotlin_rulepack_samples 的靜態那半):cross- 檔的宣告不算好例段數
    m0 = _ktpack()
    d0 = Path(tempfile.mkdtemp(prefix="gctl-ktcross-"))
    try:
        (d0 / "good.kt").write_text("fun onlyOne() = 1\n", encoding="utf-8")
        (d0 / (m0.CROSS_PREFIX + "other.kt")).write_text("fun a() = 1\nfun b() = 2\nclass C\n", encoding="utf-8")
        check("★改壞★ cross- 檔的宣告不算好例段數(不靠 ast-grep)", m0.good_cases(d0) == 1, str(m0.good_cases(d0)))
    finally:
        shutil.rmtree(d0, ignore_errors=True)
    sg = _ktpack_sg()
    if not sg:
        print("  (本機沒有 ast-grep,只跑了不靠 ast-grep 的那半;CI 裝了 0.51.1 會跑全部)")
        return
    host, other = "kt-retrofit-body-bang", "kt-okhttp-no-calltimeout"   # 兩條都是會擋規則
    ma = _ktpack(copy=True)
    mb = _ktpack(copy=True)
    mc = _ktpack(copy=True)
    try:
        other_bad = sorted((ma.HERE / "samples" / "bad" / other).rglob("*.kt"))[0].read_text(encoding="utf-8")
        host_bad = sorted((ma.HERE / "samples" / "bad" / host).rglob("*.kt"))[0].read_text(encoding="utf-8")
        ga = ma.HERE / "samples" / "good" / host / "src" / "main" / "kotlin"
        (ga / "OtherBad.kt").write_text(other_bad, encoding="utf-8")
        (ga / "cross-nothing.kt").write_text("fun plainOne() = 1\nfun plainTwo() = 2\n", encoding="utf-8")
        (ga / "cross-self.kt").write_text(host_bad, encoding="utf-8")
        _r, pa = ma.check(sg)
        ta = "\n".join(f"{a}: {b}" for a, b in pa)
        check("★改壞★ 好例被別條會擋規則命中要報", f"{host}: 好例被會擋規則 {other} 命中" in ta, ta[:400])
        check("★改壞★ cross- 檔沒被別條規則命中要報", "cross-nothing.kt 以 cross- 開頭卻沒被別條規則命中" in ta, ta[:400])
        check("★改壞★ 本條規則命中自己的 cross- 檔照算好例誤報", f"{host}: 好例誤報" in ta, ta[:400])
        # review-fp- 只豁免覆核級規則:另一份複本只放一支 review-fp- 檔裝別條會擋規則的壞寫法,照樣要報
        gc = mc.HERE / "samples" / "good" / host / "src" / "main" / "kotlin"
        (gc / "review-fp-other.kt").write_text(other_bad, encoding="utf-8")
        _r, pc = mc.check(sg)
        tc = "\n".join(f"{a}: {b}" for a, b in pc)
        check("★改壞★ review-fp- 檔被別條會擋規則命中也照報", f"{host}: 好例被會擋規則 {other} 命中" in tc, tc[:400])
        gb = mb.HERE / "samples" / "good" / host / "src" / "main" / "kotlin"
        (gb / "cross-okhttp.kt").write_text(other_bad, encoding="utf-8")
        seg = "kt-sequential-independent-await"
        for f in sorted((mb.HERE / "samples" / "good" / seg).rglob("*.kt")):
            f.write_text("fun onlyOne() = 1\n", encoding="utf-8")
        gs = sorted((mb.HERE / "samples" / "good" / seg).rglob("*.kt"))[0].parent
        (gs / "cross-many.kt").write_text(other_bad, encoding="utf-8")
        _r, pb = mb.check(sg)
        tb = "\n".join(f"{a}: {b}" for a, b in pb)
        check("★對照★ 同樣的別條壞寫法放進 cross- 檔就不報", "好例被會擋規則" not in tb and "沒被別條規則命中" not in tb, tb[:400])
        check("★改壞★ cross- 檔的宣告不算好例段數", f"{seg}: 好例至少要兩段" in tb, tb[:400])
    finally:
        shutil.rmtree(ma.CATALOG.parents[2], ignore_errors=True)
        shutil.rmtree(mb.CATALOG.parents[2], ignore_errors=True)
        shutil.rmtree(mc.CATALOG.parents[2], ignore_errors=True)
    print("  ✓ t_kotlin_rulepack_good_cross_rule")


def t_kotlin_rulepack_samples():
    """[S1] 每條規則壞例至少命中兩處、好例零命中且至少兩段、載入條數等於 id 數、
    只掃測試碼的規則對祖先目錄叫 test 的正式碼不命中。另把複本逐項改壞,檢查要各自抓到。"""
    import shlex as _shlex
    import shutil
    sg = _ktpack_sg()
    m = _ktpack()
    # files: 區塊判讀(不需要 ast-grep;代碼審 r3 正確性席):頂格清單要認得、頂格註解不算區塊內容
    top_list = "id: x\nfiles:\n- '**/src/test*/**'\nrule:\n  pattern: a\n"
    top_cmt = "id: x\nfiles:\n  - '**/src/test*/**'\n# 不掃 src/main\nrule:\n  pattern: a\n"
    check("★改壞★ files 頂格清單也算只掃測試碼", m._files_block_is_test_only(top_list) is True, "")
    check("★改壞★ files 區塊後面的頂格註解(提到 src/main)不算區塊內容", m._files_block_is_test_only(top_cmt) is True, "")
    inline = "id: x\nfiles:\n  - '**/src/test*/**'   # 不含 src/main\nrule:\n  pattern: a\n"
    check("★改壞★ files 清單項目的行尾註解(提到 src/main)不算區塊內容", m._files_block_is_test_only(inline) is True, "")
    check("★對照★ 引號裡的 # 不是註解,後面的 src/main 照算",
          m._files_block_is_test_only("files:\n  - '**/src/test*/**'\n  - '**/src/test*/**' # x\n  - '**/a #/src/main/**'\nrule:\n  pattern: a\n") is False, "")
    check("★對照★ files 真的列了 src/main 不算只掃測試碼",
          m._files_block_is_test_only("files:\n  - '**/src/test*/**'\n  - '**/src/main/**'\nrule:\n  pattern: a\n") is False, "")
    if not sg:
        cat_ids, _t = m.catalog_ids()
        check("S1 靜態那半:規則訊息與型錄格式全過", not m.message_problems(m.load_rules(), cat_ids) and not m.catalog_problems(m.load_rules()), "")
        print("  (本機沒有 ast-grep,只跑了靜態那半;CI 裝了 0.51.1 會跑樣本)")
        return
    rules, probs = m.check(sg)
    sample_probs = [p for p in probs if any(k in p[1] for k in ("壞例", "好例", "樣本", "載入", "祖先"))]
    check("S1 真規則包的樣本與載入條數全過", not sample_probs, str(sample_probs[:5]))
    # [情境決策點窮舉與壞寫法要叫得出 S7] --sg 完整模式下反查的「規則」改由要看起訖行;反查與 API 決策點的問題鍵是 <reach>/<api>
    # 或情境列編號,不一定含上面的字樣,另外斷言(不然新的反查問題在完整模式裡沒人看得見)
    reach_probs = [p for p in probs if p[0] in ("<reach>", "<api>") or (str(p[0]).startswith("D-") and ("改由" in p[1] or "叫不出" in p[1] or "// BAD" in p[1] or "起訖行" in p[1] or "掃描" in p[1]))]
    check("S7 完整模式:反查的規則改由起訖行都涵蓋、API 決策點全過", not reach_probs, str(reach_probs[:5]))
    # S7 改壞:複本裡把一條「規則」改由用到的壞例行改成規則不報的寫法(片段兩段照樣依序出現)→ 完整模式要報起訖行沒涵蓋
    mc = _ktpack(copy=True)
    try:
        (mc.HERE.parents[2] / "scripts").mkdir(exist_ok=True)
        shutil.copy(GRAPHCTL, mc.HERE.parents[2] / "scripts" / "lumos")   # 複本的自檢要載得到主程式(反查借它的切段與剝註解)
        bad = mc.HERE / "samples" / "bad" / "kt-okhttp-no-calltimeout"
        f = next(bad.rglob("*.kt"))
        f.write_text(f.read_text(encoding="utf-8").replace("OkHttpClient.Builder()",
                                                            "OkHttpClient.Builder().callTimeout(30, java.util.concurrent.TimeUnit.SECONDS)"),
                     encoding="utf-8")       # 整檔都設了上限:規則一處都不報,片段兩段照樣依序落在 // BAD 行
        _r2, probs2 = mc.check(sg)
        check("S7 改壞:規則不報那一行 → 完整模式報起訖行沒涵蓋", any("起訖行" in w for _k, w in probs2), str([p for p in probs2 if "kt-okhttp" in p[1]][:3]))
    finally:
        shutil.rmtree(mc.HERE.parents[2], ignore_errors=True)
    check("S1 規則包至少一百條(防整包被清空還說全過)", len(rules) >= 100, str(len(rules)))
    # ── 改壞複本:每一道檢查各自要紅(代碼審 r1:原本的改壞字串在規則改寫後對不上,整支例外;另補沒改壞過的幾道)──
    mc = _ktpack(copy=True)
    rid = "kt-sequential-independent-await"
    for f in (mc.HERE / "samples" / "bad" / rid).rglob("*.kt"):      # 整個壞例目錄清空(不靠目錄順序挑一支)
        f.write_text("package bad\n", encoding="utf-8")
    fp_rid = "kt-okhttp-no-calltimeout"      # 把它自己的壞例原樣抄一份進好例目錄:一定誤報,不受規則日後收窄影響
    bad_src = sorted((mc.HERE / "samples" / "bad" / fp_rid).rglob("*.kt"))[0]
    gdir = mc.HERE / "samples" / "good" / fp_rid / "src" / "main" / "kotlin"
    gdir.mkdir(parents=True, exist_ok=True)
    (gdir / "CopiedBad.kt").write_text(bad_src.read_text(encoding="utf-8"), encoding="utf-8")
    # review-fp- 豁免只給語意覆核級規則:會擋的規則的好例就算檔名叫 review-fp- 也要報誤報(代碼審 r2 正確性席)
    fp2 = "kt-retrofit-body-bang"
    b2 = sorted((mc.HERE / "samples" / "bad" / fp2).rglob("*.kt"))[0]
    g2 = mc.HERE / "samples" / "good" / fp2 / "src" / "main" / "kotlin"
    g2.mkdir(parents=True, exist_ok=True)
    (g2 / "review-fp-sneaky.kt").write_text(b2.read_text(encoding="utf-8"), encoding="utf-8")
    # 照檔名挑原本那支好例,不用 rglob 的第一個:Linux 的目錄順序可能先給剛放進去的 review-fp-sneaky.kt,
    # 把它蓋掉會讓上面那條改壞失效(2026-11-05 CI 只在 Linux 紅)
    one = sorted(f for f in (mc.HERE / "samples" / "good" / "kt-retrofit-body-bang").rglob("*.kt")
                 if not f.name.startswith(mc.REVIEW_FP_PREFIX))[0]
    one.write_text("fun onlyOne() = 1\n", encoding="utf-8")
    t_rules = [r for r in mc.load_rules() if r["test_only"]]
    check("★前提★ 規則包裡有只掃測試碼的規則", bool(t_rules), "")
    f = mc.HERE / t_rules[0]["dir"] / t_rules[0]["file"]
    f.write_text(f.read_text(encoding="utf-8").replace("**/src/test*/**", "**/test/**"), encoding="utf-8")
    _r, cp = mc.check(sg)
    txt = "\n".join(f"{a}: {b}" for a, b in cp)
    check("★改壞★ 壞例清空要報命中不足", f"{rid}: 壞例只命中 0 處" in txt, txt[:300])
    check("★改壞★ 好例混入壞寫法要報誤報", f"{fp_rid}: 好例誤報" in txt, txt[:300])
    check("★改壞★ 會擋的規則的 review-fp- 好例照樣要報誤報", f"{fp2}: 好例誤報" in txt, txt[:300])
    check("★改壞★ 好例只剩一段要報", "kt-retrofit-body-bang: 好例至少要兩段" in txt, txt[:300])
    check("★改壞★ 路徑過濾沒錨在 src/ 要報祖先目錄命中", "祖先目錄叫 test" in txt, txt[:300])
    # id 重複另開一份複本:重複 id 會讓 ast-grep 整份拒載,蓋掉同一份複本上的其他改壞
    md = _ktpack(copy=True)
    (md.HERE / "rules" / "zz-dup.yml").write_text(
        "id: kt-retrofit-body-bang\nlanguage: kotlin\nseverity: error\nmessage: '[API-15] 探針;改用 isSuccessful'\nrule:\n  pattern: probeOnly()\n",
        encoding="utf-8")
    _r, cp = md.check(sg)
    check("★改壞★ id 重複要報", any(b == "id 重複:kt-retrofit-body-bang" for _a, b in cp), str(cp[:3]))
    # 掃祖先目錄樣本那一次失敗,不准吞成零命中(代碼審 r1 邊界席重現)
    mf = _ktpack(copy=True)
    wrap = Path(tempfile.mkdtemp(prefix="gctl-ktsg-")) / "sg"
    wrap.write_text("#!/bin/sh\ncase \"$*\" in *ancestor-named-test*) exit 2;; esac\nexec " + _shlex.quote(sg) + " \"$@\"\n", encoding="utf-8")
    wrap.chmod(0o755)
    _r, cp = mf.check(str(wrap))
    check("★改壞★ 掃祖先目錄樣本失敗要報跑不起來", any("ancestor-named-test 跑不起來" in b for _a, b in cp), str(cp[:3]))
    # 掃描逾時:第一次逾時之後剩下的不再各等滿上限(代碼審 r2 邊界席)
    # 判準是「卡住的工具被叫幾次」,不看用了幾秒:沒記住逾時的話每一次掃描都會再叫它一次
    mt = _ktpack(copy=True)
    mt.SCAN_TIMEOUT = 1
    slow = Path(tempfile.mkdtemp(prefix="gctl-ktsg-")) / "sg"
    slow.write_text("#!/bin/sh\necho x >> \"$0.calls\"\nexec sleep 5\n", encoding="utf-8")
    slow.chmod(0o755)
    from unittest import mock as _mock86
    real_popen, asked = subprocess.Popen, []

    def count_popen(argv, *a, **k):
        asked.append([str(x) for x in argv] if isinstance(argv, (list, tuple)) else [str(argv)])
        return real_popen(argv, *a, **k)
    with _mock86.patch.object(subprocess, "Popen", count_popen):
        _r, cp = mt.check(str(slow))
    n1 = sum(a[0] == str(slow) for a in asked)
    check("★改壞★ 掃描逾時要報跑不起來", any("跑不起來" in b for _a, b in cp), str(cp[:3]))
    check("★改壞★ 載入條數那步逾時一次之後不再逐次等滿(卡住的工具只被叫 1 次)", n1 == 1, f"叫了 {n1} 次")
    # 第二條路:讀載入條數立刻回、掃描才卡住 → 由掃描自己設旗標(代碼審 r3 正確性席)
    mt2 = _ktpack(copy=True)
    mt2.SCAN_TIMEOUT = 1
    slow2 = Path(tempfile.mkdtemp(prefix="gctl-ktsg-")) / "sg"
    slow2.write_text("#!/bin/sh\ncase \"$*\" in *--inspect*) exit 0;; esac\nexec sleep 5\n", encoding="utf-8")
    slow2.chmod(0o755)
    asked.clear()
    with _mock86.patch.object(subprocess, "Popen", count_popen):
        _r, cp = mt2.check(str(slow2))
    n2 = sum(a[0] == str(slow2) and not any("--inspect" in x for x in a) for a in asked)
    check("★改壞★ 掃描那步逾時一次之後不再逐次等滿(卡住的那種掃描只被叫 1 次)", n2 == 1, f"叫了 {n2} 次")
    check("讀不到載入條數要講原因,不印「載入 None 條」",
          any("讀不到載入條數" in b for _a, b in cp) and not any("None" in b for _a, b in cp), str(cp[:3]))
    # 下一次自我檢查要重設逾時旗標,不能沿用上一次的
    mt2.SCAN_TIMEOUT = 120
    _r, cp = mt2.check(sg)
    check("★改壞★ 上一次逾時不影響下一次自我檢查", not any("跑不起來" in b or "讀不到" in b for _a, b in cp), str(cp[:3]))
    # ast-grep 吐出讀不懂的輸出:報跑不起來,不噴 traceback
    mj = _ktpack(copy=True)
    junk = Path(tempfile.mkdtemp(prefix="gctl-ktsg-")) / "sg"
    junk.write_text("#!/bin/sh\ncase \"$*\" in *--inspect*) exec " + _shlex.quote(sg) + " \"$@\";; esac\necho 'not json'\nexit 1\n", encoding="utf-8")
    junk.chmod(0o755)
    try:
        _r, cp = mj.check(str(junk))
        ok = any("跑不起來" in b for _a, b in cp)
    except Exception as e:      # 要驗的就是不噴例外,所以接住任何例外
        ok, cp = False, [("exc", repr(e))]
    check("★改壞★ ast-grep 輸出不是 JSON 時報跑不起來、不噴例外", ok, str(cp[:3]))
    # SARIF 自檢(Projects/規則包覆核兩級接新增告警閘_計劃 S2):SARIF 掃出別條規則或讀不懂,都要報含「樣本」的問題,
    # 不然上面 sample_probs 的篩選會把它濾掉、換 ast-grep 版本時 CI 照綠
    _loc = ('{\"physicalLocation\":{\"artifactLocation\":{\"uri\":\"x.kt\"},\"region\":{\"startLine\":1}}}')
    _drv = '\"tool\":{\"driver\":{\"name\":\"ast-grep\"}}'
    for tag, body in (("別條規則", "echo '{\"runs\":[{" + _drv + ",\"results\":[{\"ruleId\":\"kt-other\",\"message\":{\"text\":\"m\"},\"locations\":[" + _loc + "]}]}]}'; exit 0"),
                      ("規則對但沒有檔案位置(閘會靜默略過)", "echo '{\"runs\":[{" + _drv + ",\"results\":[{\"ruleId\":\"kt-livedata-setvalue-background\",\"message\":{\"text\":\"m\"}},{\"ruleId\":\"kt-value-assign-background\",\"message\":{\"text\":\"m\"}}]}]}'; exit 0"),
                      ("讀不懂", "echo 'not json'; exit 0")):
        msx = _ktpack()      # 假 ast-grep 不改檔,用真的規則包(複本沒帶 scripts/lumos,SARIF 探針借不到閘的解析函式)
        fake = Path(tempfile.mkdtemp(prefix="gctl-ktsg-")) / "sg"
        fake.write_text("#!/bin/sh\ncase \"$*\" in *\"--format sarif\"*) " + body + ";; esac\nexec " + _shlex.quote(sg) + " \"$@\"\n",
                        encoding="utf-8")
        fake.chmod(0o755)
        _r, cp = msx.check(str(fake))
        hit = [b for _a, b in cp if "SARIF" in b]
        check(f"★改壞★ SARIF {tag}要報、原因句含「樣本」(才不會被篩掉)",
              len(hit) == 2 and all("樣本" in b for b in hit), str(hit[:3]))
        shutil.rmtree(str(fake.parent), ignore_errors=True)
    # 不接閘目錄的規則也有已知誤報樣本可放(代碼審 r1 正確性 F1、通才 F3:review_ids 擴到 rules-unwired 那條沒人守)
    mu = _ktpack(copy=True)
    _uid = next(r["id"] for r in mu.load_rules() if r["dir"] == "rules-unwired")
    _ubad = next((mu.HERE / "samples" / "bad" / _uid).rglob("*.kt"))
    _ugood = mu.HERE / "samples" / "good" / _uid / _ubad.relative_to(mu.HERE / "samples" / "bad" / _uid).parent
    _ugood.mkdir(parents=True, exist_ok=True)
    (_ugood / (mu.REVIEW_FP_PREFIX + "known.kt")).write_text(_ubad.read_text(encoding="utf-8"), encoding="utf-8")
    _r, cp = mu.check(sg)
    check("★改壞★ 不接閘規則的 review-fp- 樣本不算好例誤報", not any(a == _uid and "好例誤報" in b for a, b in cp), str([p for p in cp if p[0] == _uid][:3]))
    # 規則目錄全空不准判通過
    me = _ktpack(copy=True)
    for d in ("rules", "rules-review", "rules-hints", "rules-unwired"):
        for y in (me.HERE / d).glob("*.yml"):
            y.unlink()
    _r, cp = me.check(sg)
    check("★改壞★ 一條規則都沒讀到要報", any("一條規則都沒讀到" in b for _a, b in cp), str(cp[:3]))
    # 規則包放在祖先目錄叫 good 的地方:命中照樣歸對規則(代碼審 r1 通才、正確性席)
    mg = _ktpack(copy=True, under="good/bad")
    _r, cp = mg.check(sg)
    check("祖先目錄叫 good/bad 時樣本歸屬照樣對", not [p for p in cp if "壞例" in p[1] or "好例誤報" in p[1]], str(cp[:3]))

def t_kotlin_rulepack_messages_cite_catalog():
    """[S2] 每條規則訊息以型錄裡存在的 [編號] 開頭、≤120 字、有分號與改用/改成、不含 $;id 唯一;
    severity 只三種;引用出處不全的列只准放 rules-unwired/(2026-11-08 起,見 t_kotlin_rulepack_unwired_dir)。改壞的訊息要被逐條抓到。"""
    m = _ktpack()
    rules = m.load_rules()
    cat_ids, _t = m.catalog_ids()
    probs = m.message_problems(rules, cat_ids)
    check("S2 真規則包的訊息格式全過", not probs, str(probs[:5]))
    ids = [r["id"] for r in rules]
    check("S2 id 唯一", len(ids) == len(set(ids)), str(len(ids)))
    fake = [
        {"id": "kt-a", "severity": "error", "dir": "rules", "message": "[API-3] 太長;改用 launch" + "字" * 120},
        {"id": "kt-b", "severity": "error", "dir": "rules", "message": "[API-3] 有錢號 $X;改用 launch"},
        {"id": "kt-c", "severity": "error", "dir": "rules", "message": "[API-3] 沒有分號改用 launch"},
        {"id": "kt-d", "severity": "error", "dir": "rules", "message": "[NOPE-9] 編號不存在;改用 launch"},
        {"id": "kt-h", "severity": "error", "dir": "rules", "message": "[D-1] 決策表列編號不是規則該引的;改用 launch"},
        {"id": "kt-e", "severity": "critical", "dir": "rules", "message": "[API-3] 等級不對;改用 launch"},
        {"id": "kt-f", "severity": "hint", "dir": "rules", "message": "[API-3] hint 放錯目錄;改用 launch"},
        {"id": "kt-i", "severity": "info", "dir": "rules", "message": "[API-3] 語意覆核級放進會擋的目錄;改用 launch"},
        {"id": "kt-j", "severity": "info", "dir": "rules-hints", "message": "[API-3] 語意覆核級放進提示級目錄;改用 launch"},
        {"id": "x-g", "severity": "error", "dir": "rules", "message": "[API-3] 前綴不對;改用 launch"},
    ]
    got = m.message_problems(fake, cat_ids)
    want = {"kt-a": "超過", "kt-b": "$", "kt-c": "分號", "kt-d": "不在型錄", "kt-h": "不在型錄", "kt-e": "severity", "kt-f": "只收", "kt-i": "只收", "kt-j": "只收", "x-g": "前綴"}
    for rid, key in want.items():
        check(f"★改壞★ {rid} 要被抓到({key})", any(a == rid and key in b for a, b in got), str([p for p in got if p[0] == rid]))
    weak = next((r for r in m.catalog_ids()[1].splitlines() if "(出處不全)" in r and r.startswith("| ")), None)
    if weak:
        wid = weak.split("|")[1].strip()
        p2 = m.catalog_problems([{"id": "kt-w", "severity": "error", "message": f"[{wid}] 測;改用 x"}])
        check("★改壞★ 非 hint 規則引用出處不全的列要被抓到", any(a == "kt-w" for a, _b in p2), str(p2[-3:]))


def t_kotlin_rulepack_unwired_dir():
    """[[Projects/規則包覆核兩級接新增告警閘_計劃]] S1:引用型錄「出處不全」列的規則只准放在不接閘的 rules-unwired/
    (任何等級);放在 rules/、rules-review/、rules-hints/ 都報;假規則沒有 dir 鍵照「不在 unwired」算;真規則包 0 個問題、
    引用出處不全列的規則全在 rules-unwired/。判準來源是計劃預期值表;預期值來自造的假規則,不拿被測函式算。
    翻紅釘:檢查改回只看等級 → ①紅;rules-unwired 不給全集等級 → ④紅;缺 dir 當成在 unwired → ⑤紅;8 條沒搬 → ⑥紅;
    API-14 或 TEST-31 的(出處不全)被拿掉 → ⑧紅;三條任一搬回 rules/ 或 rules-hints/ → ⑨紅;只檢查提示級以下 → ⑩紅。"""
    import re
    m = _ktpack()
    cat_text = m.catalog_ids()[1]
    weak = [ln.split("|")[1].strip() for ln in cat_text.splitlines() if ln.startswith("| ") and "(出處不全)" in ln.split("|")[2]]
    check("★前置★ 型錄有出處不全的列(不是讀表失敗才變少)", len(weak) >= 1, str(len(weak)))
    wid = weak[0]
    def probs(rule):
        return [b for a, b in m.catalog_problems([rule]) if a == rule["id"]]
    p1 = probs({"id": "kt-u1", "severity": "hint", "dir": "rules-hints", "message": f"[{wid}] 測;改用 x"})
    check("① 出處不全的 hint 規則放在 rules-hints/ 要報", any("rules-unwired" in b for b in p1), str(p1))
    p2 = probs({"id": "kt-u2", "severity": "info", "dir": "rules-review", "message": f"[{wid}] 測;改用 x"})
    check("② 放在 rules-review/ 要報", any("rules-unwired" in b for b in p2), str(p2))
    p3 = probs({"id": "kt-u3", "severity": "warning", "dir": "rules-unwired", "message": f"[{wid}] 測;改用 x"})
    check("③ 放在 rules-unwired/(warning 級)不報出處不全", not any("rules-unwired" in b for b in p3), str(p3))
    cat_ids, _t = m.catalog_ids()
    p4 = [b for a, b in m.message_problems([{"id": "kt-u4", "severity": "warning", "dir": "rules-unwired",
                                             "message": "[API-3] 試水溫的新規則;改用 launch"}], cat_ids) if a == "kt-u4"]
    check("④ rules-unwired/ 收任何等級(warning 不報只收)", not any("只收" in b for b in p4), str(p4))
    p5 = probs({"id": "kt-u5", "severity": "hint", "message": f"[{wid}] 測;改用 x"})
    check("⑤ 假規則沒有 dir 鍵照不在 unwired 算、要報", any("rules-unwired" in b for b in p5), str(p5))
    rules = m.load_rules()
    weak_set = set(weak)
    refs = [r for r in rules if re.match(r"\[([A-Z]+-\d+)\]", r["message"]) and re.match(r"\[([A-Z]+-\d+)\]", r["message"]).group(1) in weak_set]
    # 2026-11-08 再查出處後已沒有規則掛在出處不全列上(refs 可以是空的);偵測能力由 ⑩ 的假規則守
    check("⑥ 真規則包引用出處不全列的規則全在 rules-unwired/", all(r["dir"] == "rules-unwired" for r in refs),
          str([(r["id"], r["dir"]) for r in refs]))
    real = [p for p in m.catalog_problems(rules) if "出處不全" in p[1]]
    check("⑦ 真規則包沒有出處不全的放錯目錄", not real, str(real[:3]))
    # ⑧⑨ [[Projects/Android不接閘資安規則重量_計劃]] 範圍 5(2026-11-08 使用者要求「移掉之前,先查明出處,有的就不用刪」):
    #    API-14、TEST-31 再查三次、設計審三輪,都找不到直接講到規則判定寫法的權威原文,維持出處不全;
    #    引用它們的規則與另外查不到出處的規則一律移出規則包,不再停放在 rules-unwired/(取代同日逐列查證計劃「搬 rules-unwired/」的做法)。
    check("⑧ API-14、TEST-31 名稱標了(出處不全)", {"API-14", "TEST-31"} <= weak_set, str(sorted(weak_set & {"API-14", "TEST-31"})))
    by_id = {r["id"]: r for r in rules}
    gone = ("kt-async-await-immediately", "kt-compose-test-node-by-index", "kt-compose-test-node-by-literal-text",
            "kt-error-by-message-string", "kt-compose-preview-no-theme")
    check("⑨ 查不到出處的五條規則不在規則包", not any(i in by_id for i in gone),
          str([(i, by_id.get(i, {}).get("dir")) for i in gone]))
    p10 = probs({"id": "kt-u10", "severity": "error", "dir": "rules", "message": f"[{wid}] 測;改用 x"})
    check("⑩ 出處不全的規則放在會擋的 rules/ 要報", any("rules-unwired" in b for b in p10), str(p10))


# 資安四條自寫規則的逐例判準([[Projects/Android資安與崩潰靜態檢查補齊_計劃]] 預期值表 S3):(檔案相對路徑, 片段, 規則 id, 該報幾次)。
# 片段照預期值表原文;最後一筆是 src/debug 那列的對照組(同一行放 src/main 要報),證明不報是路徑排除擋的、不是片段寫壞。
_KTSEC_CASES = (
    ("src/main/kotlin/C01.kt", "webView.settings.allowUniversalAccessFromFileURLs = true", "kt-webview-file-url-access", 1),
    ("src/main/kotlin/C02.kt", "settings.apply { allowFileAccessFromFileURLs = true }", "kt-webview-file-url-access", 1),
    ("src/main/kotlin/C03.kt", "s?.setAllowUniversalAccessFromFileURLs(true)", "kt-webview-file-url-access", 1),
    ("src/main/kotlin/C04.kt", "webView.settings.allowFileAccessFromFileURLs = false", "kt-webview-file-url-access", 0),
    ("src/main/kotlin/C05.kt", "if (BuildConfig.DEBUG) { WebView.setWebContentsDebuggingEnabled(true) }", "kt-webview-debugging-enabled", 0),
    ("src/main/kotlin/C06.kt", "if (!BuildConfig.DEBUG) { WebView.setWebContentsDebuggingEnabled(true) }", "kt-webview-debugging-enabled", 1),
    ("src/main/kotlin/C07.kt", "if (BuildConfig.DEBUG) { } else { WebView.setWebContentsDebuggingEnabled(true) }",
     "kt-webview-debugging-enabled", 1),
    ("src/main/kotlin/C08.kt", "if (Build.VERSION.SDK_INT >= 19) { WebView.setWebContentsDebuggingEnabled(true) }",
     "kt-webview-debugging-enabled", 1),
    ("src/main/kotlin/C09.kt", "WebView.setWebContentsDebuggingEnabled(BuildConfig.DEBUG)", "kt-webview-debugging-enabled", 0),
    ("src/main/kotlin/C10.kt", 'SSLContext.getInstance("TLSv1")', "kt-insecure-tls-version", 1),
    ("src/main/kotlin/C11.kt", 'SSLContext.getInstance("TLSv1.2")', "kt-insecure-tls-version", 0),
    ("src/main/kotlin/C12.kt", 'SSLContext.getInstance("TLS")', "kt-insecure-tls-version", 0),
    ("src/main/kotlin/C13.kt", "val spec = ConnectionSpec.Builder(x)\n        .tlsVersions(TlsVersion.TLS_1_0)", "kt-insecure-tls-version", 1),
    ("src/main/kotlin/C14.kt", "val cs = ConnectionSpec.COMPATIBLE_TLS.cipherSuites", "kt-insecure-tls-version", 0),
    ("src/main/kotlin/C15.kt", 'SecretKeySpec("0123456789abcdef".toByteArray(), "AES")', "kt-secretkeyspec-literal-key", 1),
    ("src/main/kotlin/C16.kt", 'SecretKeySpec(byteArrayOf(0x48, 0x65), "AES")', "kt-secretkeyspec-literal-key", 1),
    ("src/main/kotlin/C17.kt", 'SecretKeySpec("$secret&".toByteArray(), "HmacSHA1")', "kt-secretkeyspec-literal-key", 0),
    ("src/main/kotlin/C18.kt", 'SecretKeySpec(byteArrayOf(x, y), "AES")', "kt-secretkeyspec-literal-key", 0),
    ("src/debug/kotlin/C19.kt", "webView.settings.allowFileAccessFromFileURLs = true", "kt-webview-file-url-access", 0),
    ("src/main/kotlin/C20.kt", "webView.settings.allowFileAccessFromFileURLs = true", "kt-webview-file-url-access", 1),
    # 代碼審 r1 審查席 1、2、3:with 區塊不帶接收者的呼叫、setEnabledProtocols、會擋那條也認 BuildConfig.DEBUG 成立那一支
    ("src/main/kotlin/C21.kt", "with(webView.settings) { setAllowUniversalAccessFromFileURLs(true) }", "kt-webview-file-url-access", 1),
    ("src/main/kotlin/C22.kt", 'socket.setEnabledProtocols(arrayOf("TLSv1", "TLSv1.2"))', "kt-insecure-tls-version", 1),
    ("src/main/kotlin/C23.kt", "if (BuildConfig.DEBUG) { webView.settings.allowFileAccessFromFileURLs = true }",
     "kt-webview-file-url-access", 0),
    ("src/main/kotlin/C24.kt", "if (!BuildConfig.DEBUG) { webView.settings.allowFileAccessFromFileURLs = true }",
     "kt-webview-file-url-access", 1),
    # 代碼審 r2:共用除錯判斷(utils/debug-only.yml)的 else、when、「且」三個子條件各自有案例;另兩條既有規則改用同一份
    ("src/main/kotlin/C25.kt", "if (BuildConfig.DEBUG) { } else { webView.settings.allowFileAccessFromFileURLs = true }",
     "kt-webview-file-url-access", 1),
    ("src/main/kotlin/C26.kt", "when { BuildConfig.DEBUG -> webView.settings.allowFileAccessFromFileURLs = true }",
     "kt-webview-file-url-access", 0),
    ("src/main/kotlin/C27.kt", "if (BuildConfig.DEBUG && s != null) { webView.settings.allowFileAccessFromFileURLs = true }",
     "kt-webview-file-url-access", 0),
    ("src/main/kotlin/C28.kt", "if (BuildConfig.DEBUG || s != null) { webView.settings.allowFileAccessFromFileURLs = true }",
     "kt-webview-file-url-access", 1),
    ("src/main/kotlin/C29.kt", "with(webView.settings) { setAllowFileAccessFromFileURLs(true) }", "kt-webview-file-url-access", 1),
    ("src/main/kotlin/C30.kt", 'socket?.setEnabledProtocols(arrayOf("SSLv3"))', "kt-insecure-tls-version", 1),
    ("src/main/kotlin/C31.kt", 'socket.enabledProtocols = arrayOf("SSLv3")', "kt-insecure-tls-version", 1),
    ("src/main/kotlin/C32.kt", "val l = if (BuildConfig.DEBUG) HttpLoggingInterceptor.Level.NONE else HttpLoggingInterceptor.Level.BODY",
     "kt-http-logging-body-unguarded", 1),
    ("src/main/kotlin/C33.kt", "val l = if (BuildConfig.DEBUG) HttpLoggingInterceptor.Level.BODY else HttpLoggingInterceptor.Level.NONE",
     "kt-http-logging-body-unguarded", 0),
    ("src/main/kotlin/C34.kt", "if (!BuildConfig.DEBUG) { builder.fallbackToDestructiveMigration() }", "kt-room-destructive-migration", 1),
    ("src/main/kotlin/C35.kt", "if (BuildConfig.DEBUG) { builder.fallbackToDestructiveMigration() }", "kt-room-destructive-migration", 0),
    # 代碼審 r3:共用判斷改看語法結構(「且」的一項是除錯旗標、帶套件名、!DEBUG 的 else、when 主詞的 true 分支都算除錯版;「或」不算)
    ("src/main/kotlin/C36.kt", "val l = if (x != null && BuildConfig.DEBUG) HttpLoggingInterceptor.Level.BODY else HttpLoggingInterceptor.Level.NONE",
     "kt-http-logging-body-unguarded", 0),
    ("src/main/kotlin/C37.kt", "val l = if (!a && BuildConfig.DEBUG) HttpLoggingInterceptor.Level.BODY else HttpLoggingInterceptor.Level.NONE",
     "kt-http-logging-body-unguarded", 0),
    ("src/main/kotlin/C38.kt", "val l = if (BuildConfig.DEBUG && (a || b)) HttpLoggingInterceptor.Level.BODY else HttpLoggingInterceptor.Level.NONE",
     "kt-http-logging-body-unguarded", 0),
    ("src/main/kotlin/C39.kt", "if (a || b && BuildConfig.DEBUG) { webView.settings.allowFileAccessFromFileURLs = true }",
     "kt-webview-file-url-access", 1),
    ("src/main/kotlin/C40.kt", "if (com.foo.BuildConfig.DEBUG) { webView.settings.allowFileAccessFromFileURLs = true }",
     "kt-webview-file-url-access", 0),
    ("src/main/kotlin/C41.kt", "if (!BuildConfig.DEBUG) { } else { builder.fallbackToDestructiveMigration() }", "kt-room-destructive-migration", 0),
    ("src/main/kotlin/C42.kt", "when (BuildConfig.DEBUG) { true -> builder.fallbackToDestructiveMigration(); false -> Unit }",
     "kt-room-destructive-migration", 0),
    ("src/main/kotlin/C43.kt", "when (BuildConfig.DEBUG) { false -> builder.fallbackToDestructiveMigration(); true -> Unit }",
     "kt-room-destructive-migration", 1),
    ("src/main/kotlin/C44.kt", 'a.b.enabledProtocols = arrayOf("SSLv3")', "kt-insecure-tls-version", 1),
    ("src/main/kotlin/C45.kt", 'socket.apply { enabledProtocols = arrayOf("SSLv3") }', "kt-insecure-tls-version", 1),
    ("src/main/kotlin/C46.kt", 'sock?.setEnabledProtocols(arrayOf<String>("SSLv3"))', "kt-insecure-tls-version", 1),
    ("src/main/kotlin/C47.kt", "if (a && (b || BuildConfig.DEBUG)) { webView.settings.allowFileAccessFromFileURLs = true }",
     "kt-webview-file-url-access", 1),
    # 第二批([[Projects/Android資安靜態檢查補齊第二批_計劃]] 預期值表 S1,片段照原文):混合內容(會擋)
    ("src/main/kotlin/C48.kt", "webView.settings.mixedContentMode = WebSettings.MIXED_CONTENT_ALWAYS_ALLOW", "kt-webview-mixed-content-always", 1),
    ("src/main/kotlin/C49.kt", "webView.settings.mixedContentMode = 0", "kt-webview-mixed-content-always", 1),
    ("src/main/kotlin/C50.kt", "webSettings.mixedContentMode = 0", "kt-webview-mixed-content-always", 1),
    ("src/main/kotlin/C51.kt", "webView.settings.mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW", "kt-webview-mixed-content-always", 0),
    ("src/main/kotlin/C52.kt", "cfg.mixedContentMode = 0", "kt-webview-mixed-content-always", 0),
    ("src/main/kotlin/C53.kt", "webView.settings.setMixedContentMode(resolve(0, 1))", "kt-webview-mixed-content-always", 0),
    ("src/main/kotlin/C54.kt", "webView.settings.setMixedContentMode(0)", "kt-webview-mixed-content-always", 1),
    # 放在 src/test 底下不報;對照組是 C48(同一行放 src/main 要報),證明不報是路徑排除擋的
    ("src/test/kotlin/C55.kt", "webView.settings.mixedContentMode = WebSettings.MIXED_CONTENT_ALWAYS_ALLOW", "kt-webview-mixed-content-always", 0),
    # 第二批不接閘的 15 條(rules-unwired/,四份設定檔照樣掃)
    ("src/main/kotlin/C56.kt", "fun unzip(zis: ZipInputStream, destDir: File) { var entry = zis.nextEntry; while (entry != null) {"
     " val f = File(destDir, entry.name); f.outputStream().use { zis.copyTo(it) }; entry = zis.nextEntry } }", "kt-zip-slip", 1),
    ("src/main/kotlin/C57.kt", "fun unzip(zis: ZipInputStream, destDir: File) { var entry = zis.nextEntry; while (entry != null) {"
     " val f = File(destDir, entry.name); if (!f.canonicalPath.startsWith(destDir.canonicalPath + File.separator)) throw SecurityException();"
     " f.outputStream().use { zis.copyTo(it) }; entry = zis.nextEntry } }", "kt-zip-slip", 0),
    ("src/main/kotlin/C58.kt", 'Cipher.getInstance("RSA/ECB/NoPadding")', "kt-rsa-no-oaep", 1),
    ("src/main/kotlin/C59.kt", 'Cipher.getInstance("RSA/ECB/OAEPWithSHA-256AndMGF1Padding")', "kt-rsa-no-oaep", 0),
    ("src/main/kotlin/C60.kt", "IvParameterSpec(byteArrayOf(0, 0, 0, 0))", "kt-static-iv", 1),
    ("src/main/kotlin/C61.kt", 'MessageDigest.getInstance("MD5")', "kt-weak-message-digest", 1),
    ("src/main/kotlin/C62.kt", 'MessageDigest.getInstance("SHA-256")', "kt-weak-message-digest", 0),
    ("src/main/kotlin/C63.kt", 'webView.loadUrl(intent.getStringExtra("url")!!)', "kt-loadurl-external", 1),
    ("src/main/kotlin/C64.kt", 'val password = "Abc12345xyz"', "kt-hardcoded-secret-name", 1),
    ("src/main/kotlin/C65.kt", 'val passwordKey = "pref_password"', "kt-hardcoded-secret-name", 0),
    ("src/main/kotlin/C66.kt", "webView.settings.allowFileAccess = true", "kt-webview-file-access", 1),
    ("src/main/kotlin/C67.kt", "webView.settings.allowFileAccess = false", "kt-webview-file-access", 0),
    # 生物辨識那條另要同檔出現 BiometricPrompt(真程式會 import 它);片段前加一行帶型別的宣告,第二行才是預期值表原文
    ("src/main/kotlin/C68.kt", "val biometricPrompt: BiometricPrompt = prompt()\n    biometricPrompt.authenticate(promptInfo)", "kt-biometric-no-crypto", 1),
    ("src/main/kotlin/C69.kt", "val biometricPrompt: BiometricPrompt = prompt()\n    biometricPrompt.authenticate(promptInfo, BiometricPrompt.CryptoObject(cipher))",
     "kt-biometric-no-crypto", 0),
    ("src/main/kotlin/C70.kt", 'Runtime.getRuntime().exec("ping -c 1 " + host)', "kt-command-exec-nonliteral", 1),
    ("src/main/kotlin/C71.kt", 'Runtime.getRuntime().exec("ls")', "kt-command-exec-nonliteral", 0),
    # 代碼審 r1 補(審查甲 1:setter 帶常數、getSettings()!!、apply 裡不帶接收者的常數;架構對齊乙 1:六條只驗放置的規則各補一壞一好,形狀照 samples/)
    ("src/main/kotlin/C72.kt", "webView.settings.setMixedContentMode(WebSettings.MIXED_CONTENT_ALWAYS_ALLOW)", "kt-webview-mixed-content-always", 1),
    ("src/main/kotlin/C73.kt", "webView.getSettings()!!.mixedContentMode = 0", "kt-webview-mixed-content-always", 1),
    ("src/main/kotlin/C74.kt", "settings.apply { mixedContentMode = WebSettings.MIXED_CONTENT_ALWAYS_ALLOW }", "kt-webview-mixed-content-always", 1),
    ("src/main/kotlin/C75.kt", "ConnectionSpec.Builder(ConnectionSpec.MODERN_TLS).cipherSuites(CipherSuite.TLS_RSA_WITH_RC4_128_SHA).build()",
     "kt-weak-cipher-suite", 1),
    ("src/main/kotlin/C76.kt", "ConnectionSpec.Builder(ConnectionSpec.MODERN_TLS).cipherSuites(CipherSuite.TLS_AES_128_GCM_SHA256).build()",
     "kt-weak-cipher-suite", 0),
    ("src/main/kotlin/C77.kt", "class DocProvider : ContentProvider() { override fun openFile(uri: Uri, mode: String): ParcelFileDescriptor? {"
     " val file = File(context!!.filesDir, uri.path!!); return ParcelFileDescriptor.open(file, ParcelFileDescriptor.MODE_READ_ONLY) } }",
     "kt-provider-openfile-traversal", 1),
    ("src/main/kotlin/C78.kt", "class DocProvider : ContentProvider() { override fun openFile(uri: Uri, mode: String): ParcelFileDescriptor? {"
     " val base = context!!.filesDir; val file = File(base, uri.path!!);"
     " if (!file.canonicalPath.startsWith(base.canonicalPath + File.separator)) throw SecurityException();"
     " return ParcelFileDescriptor.open(file, ParcelFileDescriptor.MODE_READ_ONLY) } }", "kt-provider-openfile-traversal", 0),
    ("src/main/kotlin/C79.kt", 'val g = KeyPairGenerator.getInstance("RSA")\n    g.initialize(1024)', "kt-weak-key-size", 1),
    ("src/main/kotlin/C80.kt", 'val g = KeyPairGenerator.getInstance("RSA")\n    g.initialize(3072)', "kt-weak-key-size", 0),
    ("src/main/kotlin/C81.kt", "ObjectInputStream(socket.getInputStream()).readObject()", "kt-object-input-stream", 1),
    ("src/main/kotlin/C82.kt", 'ObjectInputStream(ctx.openFileInput("state.bin")).use { it.readObject() }', "kt-object-input-stream", 0),
    ("src/main/kotlin/C83.kt", 'SQLiteDatabase.openOrCreateDatabase(File(ctx.getExternalFilesDir(null), "app.db"), null)', "kt-db-on-external-files", 1),
    ("src/main/kotlin/C84.kt", 'SQLiteDatabase.openOrCreateDatabase(ctx.getDatabasePath("app.db"), null)', "kt-db-on-external-files", 0),
    ("src/main/kotlin/C85.kt", "fun parseOne(input: InputStream): Document { val factory = DocumentBuilderFactory.newInstance();"
     " return factory.newDocumentBuilder().parse(input) }", "kt-xxe-documentbuilder", 1),
    ("src/main/kotlin/C86.kt", "fun parseOne(input: InputStream): Document { val factory = DocumentBuilderFactory.newInstance();"
     ' factory.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true);'
     " return factory.newDocumentBuilder().parse(input) }", "kt-xxe-documentbuilder", 0),
    # 代碼審 r2 補(會擋那條逐條件改壞掃一遍,改壞後照綠的 8 種各補一例;改壞清單見 r2-intake.md〈逐條件改壞〉)
    ("src/main/kotlin/C87.kt", "webView.settings?.setMixedContentMode(0)", "kt-webview-mixed-content-always", 1),
    ("src/main/kotlin/C88.kt", "settings.apply { setMixedContentMode(0) }", "kt-webview-mixed-content-always", 1),
    # 右邊是常數但左邊不是 mixedContentMode:把常數存進自己的變數,規則只認直接給這個屬性
    ("src/main/kotlin/C89.kt", "lastMode = WebSettings.MIXED_CONTENT_ALWAYS_ALLOW", "kt-webview-mixed-content-always", 0),
    # 審查甲二 1:WebView 設定別的屬性給 0 是正常設定,不准被這條會擋的規則報
    ("src/main/kotlin/C90.kt", "webView.settings.textZoom = 0", "kt-webview-mixed-content-always", 0),
    ("src/main/kotlin/C91.kt", "webView.settings?.mixedContentMode = 0", "kt-webview-mixed-content-always", 1),
    ("src/main/kotlin/C92.kt", "if (BuildConfig.DEBUG) { webView.settings.mixedContentMode = 0 }", "kt-webview-mixed-content-always", 0),
    # 名稱只是剛好以這串結尾的自家常數,不是 WebSettings 的那個
    ("src/main/kotlin/C93.kt", "webView.settings.mixedContentMode = Cfg.NO_MIXED_CONTENT_ALWAYS_ALLOW", "kt-webview-mixed-content-always", 0),
    # 字面值要恰好是 0,不是含 0 的別的整數
    ("src/main/kotlin/C94.kt", "webView.settings.mixedContentMode = 10", "kt-webview-mixed-content-always", 0),
    # 第三批([[Projects/Android資安靜態檢查補齊第三批_計劃]] 預期值表 S1 逐列;C100、C110~C112 是桌面四項排除各一例;C116 釘住隱含接收者不報的天花板)
    ("src/main/kotlin/C95.kt", "TextField(value = p, onValueChange = {}, visualTransformation = PasswordVisualTransformation())", "kt-compose-password-keyboard", 1),
    ("src/main/kotlin/C96.kt", "OutlinedTextField(value = p, onValueChange = {}, visualTransformation = if (show) VisualTransformation.None else PasswordVisualTransformation())", "kt-compose-password-keyboard", 1),
    ("src/main/kotlin/C97.kt", "TextField(value = p, onValueChange = {}, visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password))", "kt-compose-password-keyboard", 0),
    ("src/main/kotlin/C98.kt", "TextField(value = p, onValueChange = {}, visualTransformation = PasswordVisualTransformation(), keyboardOptions = opts)", "kt-compose-password-keyboard", 0),
    ("src/main/kotlin/C99.kt", "TextField(value = p, onValueChange = {})", "kt-compose-password-keyboard", 0),
    ("src/desktopMain/kotlin/C100.kt", "TextField(value = p, onValueChange = {}, visualTransformation = PasswordVisualTransformation())", "kt-compose-password-keyboard", 0),
    ("src/main/kotlin/C101.kt", "TextField(value = p, onValueChange = {}, visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(imeAction = ImeAction.Done))", "kt-compose-password-keyboard", 1),
    ("src/main/kotlin/C102.kt", "TextField(value = p, onValueChange = {}, visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions.Default)", "kt-compose-password-keyboard", 1),
    ("src/main/kotlin/C103.kt", "OutlinedTextField(value = p, onValueChange = {}, visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Text))", "kt-compose-password-keyboard", 1),
    ("src/main/kotlin/C104.kt", "TextField(value = p, onValueChange = {}, visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.NumberPassword, imeAction = ImeAction.Done))", "kt-compose-password-keyboard", 0),
    ("src/main/kotlin/C105.kt", "TextField(value = p, onValueChange = {}, visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(keyboardType = kt))", "kt-compose-password-keyboard", 0),
    ("src/main/kotlin/C106.kt", "TextField(value = p, onValueChange = {}, visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions.Default.copy(keyboardType = KeyboardType.Password))", "kt-compose-password-keyboard", 0),
    ("src/main/kotlin/C107.kt", "BasicTextField(value = p, onValueChange = {}, visualTransformation = PasswordVisualTransformation())", "kt-compose-password-keyboard", 1),
    ("src/main/kotlin/C108.kt", "BasicTextField2(value = p, onValueChange = {}, visualTransformation = PasswordVisualTransformation())", "kt-compose-password-keyboard", 1),
    ("src/main/kotlin/C109.kt", "SecureTextField(state = s)", "kt-compose-password-keyboard", 0),
    ("src/jvmMain/kotlin/C110.kt", "TextField(value = p, onValueChange = {}, visualTransformation = PasswordVisualTransformation())", "kt-compose-password-keyboard", 0),
    ("desktop/src/main/kotlin/C111.kt", "TextField(value = p, onValueChange = {}, visualTransformation = PasswordVisualTransformation())", "kt-compose-password-keyboard", 0),
    ("app-desktop/src/main/kotlin/C112.kt", "TextField(value = p, onValueChange = {}, visualTransformation = PasswordVisualTransformation())", "kt-compose-password-keyboard", 0),
    ("src/main/kotlin/C113.kt", "mapper.activateDefaultTyping(mapper.polymorphicTypeValidator, ObjectMapper.DefaultTyping.NON_FINAL)", "kt-jackson-default-typing", 1),
    ("src/main/kotlin/C114.kt", "JsonMapper.builder().activateDefaultTyping(ptv).build()", "kt-jackson-default-typing", 1),
    ("src/main/kotlin/C115.kt", "mapper.registerModule(KotlinModule())", "kt-jackson-default-typing", 0),
    ("src/main/kotlin/C116.kt", "ObjectMapper().apply { activateDefaultTyping(ptv) }", "kt-jackson-default-typing", 0),
    # 代碼審 r1 審查席:逗號分支、兩個 AsProperty 名字各一例;C120 釘住註解裡寫到 KeyboardType.Password 也會被當成已設的天花板
    ("src/main/kotlin/C117.kt", "TextField(value = p, onValueChange = {}, visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Text, imeAction = ImeAction.Done))", "kt-compose-password-keyboard", 1),
    ("src/main/kotlin/C118.kt", "mapper.activateDefaultTypingAsProperty(ptv, ObjectMapper.DefaultTyping.NON_FINAL, \"@class\")", "kt-jackson-default-typing", 1),
    ("src/main/kotlin/C119.kt", "mapper.enableDefaultTypingAsProperty(ObjectMapper.DefaultTyping.NON_FINAL, \"@class\")", "kt-jackson-default-typing", 1),
    ("src/main/kotlin/C120.kt", "TextField(value = p, onValueChange = {}, visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(\n        imeAction = ImeAction.Done, // TODO KeyboardType.Password\n    ))", "kt-compose-password-keyboard", 0),
    # 代碼審 r2 審查席:釘住〈天花板〉的自訂元件名、完整套件名不報(拿掉呼叫名的 ^ 錨點會翻紅),與括號裡再有括號(if (…))不報
    ("src/main/kotlin/C121.kt", "MyTextField(value = p, onValueChange = {}, visualTransformation = PasswordVisualTransformation())", "kt-compose-password-keyboard", 0),
    ("src/main/kotlin/C122.kt", "androidx.compose.material3.TextField(value = p, onValueChange = {}, visualTransformation = PasswordVisualTransformation())", "kt-compose-password-keyboard", 0),
    ("src/main/kotlin/C123.kt", "TextField(value = p, onValueChange = {}, visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Text, imeAction = if (x) ImeAction.Done else ImeAction.Next))", "kt-compose-password-keyboard", 0),
    # [[Projects/Android不接閘資安規則重量_計劃]] 範圍 5:系統時鐘規則只報有權威原文的 API;帶套件前綴的 Clock.System 要報(設計審 r3 抓到原本比對不到)
    ("src/main/kotlin/C124.kt", "fun stampKt() = kotlin.time.Clock.System.now()", "kt-prod-reads-system-clock", 1),
    ("src/main/kotlin/C125.kt", "fun expired() = System.currentTimeMillis() > deadline", "kt-prod-reads-system-clock", 0),
    ("src/main/kotlin/C126.kt", "fun elapsed() = SystemClock.elapsedRealtime() - start", "kt-prod-reads-system-clock", 0),
    # [[Projects/Android形狀列補規則_計劃]] 預期值表 S2(C127~C157):選填第五欄=預期報在哪幾行,有這欄就表示本體是完整 kt 檔
    # (不包進 fun case,Kotlin 不准在函式裡宣告 interface);ast-grep 報節點起始行,ARCH-59 報在函式第一個註解那行。
    # C132 同一支檔兩列:UI-33 不報、既有 UI-32 報。C149~C151 是樣本內調形狀補的(別的分支有真正清理時不報);
    # C152 是樣本外唯一命中(ApplicationComponent 舊名);C153~C157 是代碼審 r1 補的(fromFragment、fromView 對應、多行 @InstallIn、asFlow)。
    ("src/main/kotlin/C127.kt", 'package sec\n\nsuspend fun f(ds: List<Deferred<Int>>) = ds.map { it.await() }\n', "kt-map-await-deferred", 1, (3,)),
    ("src/main/kotlin/C128.kt", 'package sec\n\nsuspend fun f(ds: List<Deferred<Int>>) = ds.map { d -> d.await() }\n', "kt-map-await-deferred", 1, (3,)),
    ("src/main/kotlin/C129.kt", 'package sec\n\nsuspend fun f(ds: List<Deferred<Int>>) = ds.awaitAll()\n', "kt-map-await-deferred", 0, ()),
    ("src/main/kotlin/C130.kt", 'package sec\n\nsuspend fun f(ds: List<Deferred<Int>>) {\n    ds.forEach { it.await() }\n}\n', "kt-map-await-deferred", 0, ()),
    ("src/main/kotlin/C131.kt", 'package sec\n\n@Composable\nfun A(o: Lifecycle, obs: LifecycleObserver) {\n    DisposableEffect(o) {\n        log("x")\n        onDispose { }\n    }\n}\n', "kt-compose-dispose-not-needed", 1, (5,)),
    ("src/main/kotlin/C132.kt", 'package sec\n\n@Composable\nfun A(o: Lifecycle, obs: LifecycleObserver) {\n    DisposableEffect(o) {\n        o.addObserver(obs)\n        onDispose { }\n    }\n}\n', "kt-compose-dispose-empty-cleanup", 1, (5,)),
    ("src/main/kotlin/C132.kt", 'package sec\n\n@Composable\nfun A(o: Lifecycle, obs: LifecycleObserver) {\n    DisposableEffect(o) {\n        o.addObserver(obs)\n        onDispose { }\n    }\n}\n', "kt-compose-dispose-not-needed", 0, ()),
    ("src/main/kotlin/C133.kt", 'package sec\n\n@Composable\nfun A(o: Lifecycle, obs: LifecycleObserver) {\n    DisposableEffect(o) {\n        o.addObserver(obs)\n        onDispose { o.removeObserver(obs) }\n    }\n}\n', "kt-compose-dispose-not-needed", 0, ()),
    ("src/main/kotlin/C134.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @Named("x")\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 1, (6,)),
    ("src/main/kotlin/C135.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @Named("x")\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    fun c(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 2, (6, 17)),
    ("src/main/kotlin/C136.kt", 'package sec\n\n@Qualifier\nannotation class Auth\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @Auth\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 1, (9,)),
    ("src/main/kotlin/C137.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @IntoSet\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 0, ()),
    ("src/main/kotlin/C138.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @Suppress("x")\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 0, ()),
    ("src/main/kotlin/C139.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    fun g(): Gson {\n        return Gson()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 0, ()),
    ("src/main/kotlin/C140.kt", 'package sec\n\n@EntryPoint\n@InstallIn(ActivityComponent::class)\ninterface E {\n    fun foo(): Foo\n}\n\nfun get(x: Any) = EntryPointAccessors.fromApplication(x, E::class.java)\n', "kt-hilt-entrypoint-accessor-mismatch", 1, (9,)),
    ("src/main/kotlin/C141.kt", 'package sec\n\n@EntryPoint\n@InstallIn(SingletonComponent::class)\ninterface E {\n    fun foo(): Foo\n}\n\nfun get(x: Any) = EntryPointAccessors.fromApplication(x, E::class.java)\n', "kt-hilt-entrypoint-accessor-mismatch", 0, ()),
    ("src/main/kotlin/C142.kt", 'package sec\n\n@EntryPoint\n@InstallIn(SingletonComponent::class)\ninterface E {\n    fun foo(): Foo\n}\n\nfun get(x: Any) = EntryPointAccessors.fromActivity(x, E::class.java)\n', "kt-hilt-entrypoint-accessor-mismatch", 1, (9,)),
    ("src/main/kotlin/C143.kt", 'package sec\n\n@EntryPoint\n@InstallIn(SingletonComponent::class)\ninterface E {\n    fun foo(): Foo\n}\n\nfun get(x: Any) = EntryPointAccessors.fromFragment(x, E::class.java)\n', "kt-hilt-entrypoint-accessor-mismatch", 1, (9,)),
    ("src/main/kotlin/C144.kt", 'package sec\n\n@EntryPoint\n@InstallIn(ViewNoFragmentComponent::class)\ninterface E {\n    fun foo(): Foo\n}\n\nfun get(x: Any) = EntryPointAccessors.fromView(x, E::class.java)\n', "kt-hilt-entrypoint-accessor-mismatch", 0, ()),
    ("src/main/kotlin/C145.kt", 'package sec\n\n@EntryPoint\n@InstallIn(ActivityComponent::class)\ninterface E {\n    fun foo(): Foo\n}\n\nfun get(x: Any) = EntryPointAccessors.fromApplication<E>(x)\n', "kt-hilt-entrypoint-accessor-mismatch", 1, (9,)),
    ("src/main/kotlin/C146.kt", 'package sec\n\n@EntryPoint\n@InstallIn(ActivityComponent::class, SingletonComponent::class)\ninterface E {\n    fun foo(): Foo\n}\n\nfun get(x: Any) = EntryPointAccessors.fromApplication(x, E::class.java)\n', "kt-hilt-entrypoint-accessor-mismatch", 0, ()),
    ("src/main/kotlin/C147.kt", 'package sec\n\nfun get(x: Any) = EntryPointAccessors.fromApplication(x, Other::class.java)\n', "kt-hilt-entrypoint-accessor-mismatch", 0, ()),
    ("src/main/kotlin/C148.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @IntoSet\n    @Named("x")\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 0, ()),
    ("src/main/kotlin/C149.kt", 'package sec\n\n@Composable\nfun A(o: Lifecycle, obs: LifecycleObserver) {\n    DisposableEffect(o) {\n        val w = window ?: return@DisposableEffect onDispose { }\n        w.addFlags(FLAG)\n        onDispose { w.clearFlags(FLAG) }\n    }\n}\n', "kt-compose-dispose-not-needed", 0, ()),
    ("src/main/kotlin/C150.kt", 'package sec\n\n@Composable\nfun A(o: Lifecycle, obs: LifecycleObserver) {\n    DisposableEffect(o) {\n        if (window == null) {\n            onDispose { }\n        } else {\n            window.addFlags(FLAG)\n            onDispose { window.clearFlags(FLAG) }\n        }\n    }\n}\n', "kt-compose-dispose-not-needed", 0, ()),
    ("src/main/kotlin/C151.kt", 'package sec\n\n@Composable\nfun A(o: Lifecycle, obs: LifecycleObserver) {\n    DisposableEffect(o) {\n        val w = window ?: return@DisposableEffect onDispose { }\n        log("x")\n        onDispose { }\n    }\n}\n', "kt-compose-dispose-not-needed", 1, (5,)),
    ("src/main/kotlin/C152.kt", 'package sec\n\n@EntryPoint\n@InstallIn(ApplicationComponent::class)\ninterface E {\n    fun foo(): Foo\n}\n\nfun get(x: Any) = EntryPointAccessors.fromApplication(x, E::class.java)\n', "kt-hilt-entrypoint-accessor-mismatch", 0, ()),
    ("src/main/kotlin/C153.kt", 'package sec\n\n@EntryPoint\n@InstallIn(FragmentComponent::class)\ninterface E {\n    fun foo(): Foo\n}\n\nfun get(x: Any) = EntryPointAccessors.fromFragment(x, E::class.java)\n', "kt-hilt-entrypoint-accessor-mismatch", 0, ()),
    ("src/main/kotlin/C154.kt", 'package sec\n\n@EntryPoint\n@InstallIn(ViewComponent::class)\ninterface E {\n    fun foo(): Foo\n}\n\nfun get(x: Any) = EntryPointAccessors.fromView(x, E::class.java)\n', "kt-hilt-entrypoint-accessor-mismatch", 0, ()),
    ("src/main/kotlin/C155.kt", 'package sec\n\n@EntryPoint\n@InstallIn(SingletonComponent::class)\ninterface E {\n    fun foo(): Foo\n}\n\nfun get(x: Any) = EntryPointAccessors.fromView(x, E::class.java)\n', "kt-hilt-entrypoint-accessor-mismatch", 1, (9,)),
    ("src/main/kotlin/C156.kt", 'package sec\n\n@EntryPoint\n@InstallIn(\n    SingletonComponent::class,\n)\ninterface E {\n    fun foo(): Foo\n}\n\nfun get(x: Any) = EntryPointAccessors.fromApplication(x, E::class.java)\n', "kt-hilt-entrypoint-accessor-mismatch", 0, ()),
    ("src/main/kotlin/C157.kt", 'package sec\n\nsuspend fun f(ds: List<Deferred<Int>>) = ds.asFlow().map { it.await() }.toList()\n', "kt-map-await-deferred", 0, ()),
    # 代碼審 r2 換形狀(C158~):逐項拿掉規則裡每個樣式與正規式選項,沒翻紅的那幾項補例(非限定詞清單每一項、多重綁定註解、不帶 key 的 DisposableEffect、泛型 fromFragment/fromView、每個註冊名字)
    ("src/main/kotlin/C158.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    @Singleton\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @Named("x")\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 1, (6,)),
    ("src/main/kotlin/C159.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    @Reusable\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @Named("x")\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 1, (6,)),
    ("src/main/kotlin/C160.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    @JvmStatic\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @Named("x")\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 1, (6,)),
    ("src/main/kotlin/C161.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    @Suppress("UNUSED")\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @Named("x")\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 1, (6,)),
    ("src/main/kotlin/C162.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    @Deprecated("old")\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @Named("x")\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 1, (6,)),
    ("src/main/kotlin/C163.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    @OptIn(ExperimentalApi::class)\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @Named("x")\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 1, (6,)),
    ("src/main/kotlin/C164.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    @ActivityScoped\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @Named("x")\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 1, (6,)),
    ("src/main/kotlin/C165.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    public fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @Named("x")\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 1, (6,)),
    ("src/main/kotlin/C166.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    internal fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @Named("x")\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 1, (6,)),
    ("src/main/kotlin/C167.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    private fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @Named("x")\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 1, (6,)),
    ("src/main/kotlin/C168.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    protected fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @Named("x")\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 1, (6,)),
    ("src/main/kotlin/C169.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    open fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @Named("x")\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 1, (6,)),
    ("src/main/kotlin/C170.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    override fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @Named("x")\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 1, (6,)),
    ("src/main/kotlin/C171.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    suspend fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @Named("x")\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 1, (6,)),
    ("src/main/kotlin/C172.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @IntoMap\n    @StringKey("k")\n    @Named("x")\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 0, ()),
    ("src/main/kotlin/C173.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @ElementsIntoSet\n    @Named("x")\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 0, ()),
    ("src/main/kotlin/C174.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @StringKey("k")\n    @Named("x")\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 0, ()),
    ("src/main/kotlin/C175.kt", 'package sec\n\n@Composable\nfun A(o: Lifecycle, obs: LifecycleObserver) {\n    DisposableEffect {\n        log("x")\n        onDispose { }\n    }\n}\n', "kt-compose-dispose-not-needed", 1, (5,)),
    ("src/main/kotlin/C176.kt", 'package sec\n\n@Composable\nfun A(o: Lifecycle, obs: LifecycleObserver) {\n    DisposableEffect {\n        o.addObserver(obs)\n        onDispose { }\n    }\n}\n', "kt-compose-dispose-empty-cleanup", 1, (5,)),
    ("src/main/kotlin/C177.kt", 'package sec\n\n@EntryPoint\n@InstallIn(SingletonComponent::class)\ninterface E {\n    fun foo(): Foo\n}\n\nfun get(x: Any) = EntryPointAccessors.fromFragment<E>(x)\n', "kt-hilt-entrypoint-accessor-mismatch", 1, (9,)),
    ("src/main/kotlin/C178.kt", 'package sec\n\n@EntryPoint\n@InstallIn(SingletonComponent::class)\ninterface E {\n    fun foo(): Foo\n}\n\nfun get(x: Any) = EntryPointAccessors.fromView<E>(x)\n', "kt-hilt-entrypoint-accessor-mismatch", 1, (9,)),
    ("src/main/kotlin/C179.kt", 'package sec\n\n@Composable\nfun A(o: Source, l: Listener) {\n    DisposableEffect(o) {\n        o.subscribe(l)\n        onDispose { }\n    }\n}\n', "kt-compose-dispose-not-needed", 0, ()),
    ("src/main/kotlin/C180.kt", 'package sec\n\n@Composable\nfun A(o: Source, l: Listener) {\n    DisposableEffect(o) {\n        o.setOnChangeListener(l)\n        onDispose { }\n    }\n}\n', "kt-compose-dispose-not-needed", 0, ()),
    ("src/main/kotlin/C181.kt", 'package sec\n\n@Composable\nfun A(o: Source, l: Listener) {\n    DisposableEffect(o) {\n        listen(l)\n        onDispose { }\n    }\n}\n', "kt-compose-dispose-not-needed", 0, ()),
    ("src/main/kotlin/C182.kt", 'package sec\n\n@Composable\nfun A(o: Source, l: Listener) {\n    DisposableEffect(o) {\n        o.addNetworkCallback(l)\n        onDispose { }\n    }\n}\n', "kt-compose-dispose-not-needed", 0, ()),
    ("src/main/kotlin/C183.kt", 'package sec\n\n@Composable\nfun A(o: Source, l: Listener) {\n    DisposableEffect(o) {\n        registerReceiver(l)\n        onDispose { }\n    }\n}\n', "kt-compose-dispose-not-needed", 0, ()),
    ("src/main/kotlin/C184.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @IntoMap\n    @Named("x")\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 0, ()),
    # 代碼審 r3(C185~):結構條件的例子——型別綁定、同檔限定詞綁定、同檔兩個 entry point、元件名字邊界、巢狀 entry point、註冊名字的錨點
    ("src/main/kotlin/C185.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    fun gson(): Gson {\n        return Gson()\n    }\n\n    @Provides\n    @Named("auth")\n    fun client(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 0, ()),
    ("src/main/kotlin/C186.kt", 'package sec\n\n@Qualifier\nannotation class AuthClient\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @MyScopeLike\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 0, ()),
    ("src/main/kotlin/C187.kt", 'package sec\n\n@javax.inject.Qualifier\nannotation class Auth\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @Auth\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 1, (9,)),
    ("src/main/kotlin/C188.kt", 'package sec\n\n@Qualifier\nannotation class ApiKey\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    fun plain(): String {\n        return String()\n    }\n\n    @Provides\n    @ApiKey\n    fun key(): String {\n        return String()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 1, (9,)),
    ("src/main/kotlin/C189.kt", 'package sec\n\n@EntryPoint\n@InstallIn(FragmentComponent::class)\ninterface E1 {\n    fun a(): A\n}\n\n@EntryPoint\n@InstallIn(SingletonComponent::class)\ninterface E2 {\n    fun b(): B\n}\n\nfun get(x: Any) = EntryPointAccessors.fromFragment(x, E2::class.java)\n', "kt-hilt-entrypoint-accessor-mismatch", 1, (15,)),
    ("src/main/kotlin/C190.kt", 'package sec\n\n@EntryPoint\n@InstallIn(ViewComponent::class)\ninterface E1 {\n    fun a(): A\n}\n\n@EntryPoint\n@InstallIn(SingletonComponent::class)\ninterface E2 {\n    fun b(): B\n}\n\nfun get(x: Any) = EntryPointAccessors.fromView(x, E2::class.java)\n', "kt-hilt-entrypoint-accessor-mismatch", 1, (15,)),
    ("src/main/kotlin/C191.kt", 'package sec\n\n@EntryPoint\n@InstallIn(SingletonComponent::class)\ninterface E1 {\n    fun a(): A\n}\n\n@EntryPoint\n@InstallIn(ActivityComponent::class)\ninterface E2 {\n    fun b(): B\n}\n\nfun get(x: Any) = EntryPointAccessors.fromApplication(x, E2::class.java)\n', "kt-hilt-entrypoint-accessor-mismatch", 1, (15,)),
    ("src/main/kotlin/C192.kt", 'package sec\n\n@EntryPoint\n@InstallIn(ActivityComponent::class)\ninterface E1 {\n    fun a(): A\n}\n\n@EntryPoint\n@InstallIn(SingletonComponent::class)\ninterface E2 {\n    fun b(): B\n}\n\nfun get(x: Any) = EntryPointAccessors.fromActivity(x, E2::class.java)\n', "kt-hilt-entrypoint-accessor-mismatch", 1, (15,)),
    ("src/main/kotlin/C193.kt", 'package sec\n\n@EntryPoint\n@InstallIn(ViewWithFragmentComponent::class)\ninterface E {\n    fun foo(): Foo\n}\n\nfun get(x: Any) = EntryPointAccessors.fromFragment(x, E::class.java)\n', "kt-hilt-entrypoint-accessor-mismatch", 1, (9,)),
    ("src/main/kotlin/C194.kt", 'package sec\n\n@EntryPoint\n@InstallIn(ViewWithFragmentComponent::class)\ninterface E {\n    fun foo(): Foo\n}\n\nfun get(x: Any) = EntryPointAccessors.fromView(x, E::class.java)\n', "kt-hilt-entrypoint-accessor-mismatch", 1, (9,)),
    ("src/main/kotlin/C195.kt", 'package sec\n\n@EntryPoint\n@InstallIn(ActivityRetainedComponent::class)\ninterface E {\n    fun foo(): Foo\n}\n\nfun get(x: Any) = EntryPointAccessors.fromActivity(x, E::class.java)\n', "kt-hilt-entrypoint-accessor-mismatch", 1, (9,)),
    ("src/main/kotlin/C196.kt", 'package sec\n\n@EntryPoint\n@InstallIn(MySingletonComponent::class)\ninterface E {\n    fun foo(): Foo\n}\n\nfun get(x: Any) = EntryPointAccessors.fromApplication(x, E::class.java)\n', "kt-hilt-entrypoint-accessor-mismatch", 1, (9,)),
    ("src/main/kotlin/C197.kt", 'package sec\n\nclass Host {\n    @EntryPoint\n    @InstallIn(ActivityComponent::class)\n    interface Nested {\n        fun foo(): Foo\n    }\n}\n\nfun get(x: Any) = EntryPointAccessors.fromApplication(x, Nested::class.java)\n', "kt-hilt-entrypoint-accessor-mismatch", 1, (11,)),
    ("src/main/kotlin/C198.kt", 'package sec\n\n@Composable\nfun A(o: Source, l: Listener) {\n    DisposableEffect(o) {\n        unregisterReceiver(l)\n        onDispose { }\n    }\n}\n', "kt-compose-dispose-not-needed", 1, (5,)),
    ("src/main/kotlin/C199.kt", 'package sec\n\n@Composable\nfun A(o: Source, l: Listener) {\n    DisposableEffect(o) {\n        o.subscribeOn(l)\n        onDispose { }\n    }\n}\n', "kt-compose-dispose-not-needed", 1, (5,)),
    ("src/main/kotlin/C200.kt", 'package sec\n\n@Composable\nfun A(o: Source, l: Listener) {\n    DisposableEffect(o) {\n        o.setOnClick(l)\n        onDispose { }\n    }\n}\n', "kt-compose-dispose-not-needed", 1, (5,)),
    ("src/main/kotlin/C201.kt", 'package sec\n\n@Composable\nfun A(o: Source, l: Listener) {\n    DisposableEffect(o) {\n        o.addListenerCount(l)\n        onDispose { }\n    }\n}\n', "kt-compose-dispose-not-needed", 1, (5,)),
    # 代碼審 r3 結構條件改壞列舉(C202~):拿掉 has/not/inside、解開綁定、拿掉字邊界與 stopBy 後沒翻紅的那幾項補例
    ("src/main/kotlin/C202.kt", 'package sec\n\nsuspend fun f(ds: List<Deferred<Int>>) = ds.asFlow().toList().map { it.await() }\n', "kt-map-await-deferred", 1, (3,)),
    ("src/main/kotlin/C203.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @MyScopeLike\n    @Provides\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @Named("x")\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 0, ()),
    ("src/main/kotlin/C204.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    private fun helper(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @Named("x")\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 0, ()),
    ("src/main/kotlin/C205.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @BindsOptionalOf\n    @Named("x")\n    abstract fun b(): OkHttpClient\n}\n', "kt-hilt-binding-missing-qualifier", 0, ()),
    ("src/main/kotlin/C206.kt", 'package sec\n\n@Qualifier\nannotation class StringKeyAuth\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @StringKeyAuth\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 1, (9,)),
    ("src/main/kotlin/C207.kt", 'package sec\n\nobject Qualifiers {\n    @Qualifier\n    annotation class Auth\n}\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @Auth\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 1, (11,)),
    ("src/main/kotlin/C208.kt", 'package sec\n\nannotation class Tag\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @Tag\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 0, ()),
    ("src/main/kotlin/C209.kt", 'package sec\n\n@QualifierLike\nannotation class Auth\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @Auth\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 0, ()),
    ("src/main/kotlin/C210.kt", 'package sec\n\n@Composable\nfun A(o: Lifecycle, r: DisposableEffectResult) {\n    DisposableEffect(o) {\n        log("x")\n        r\n    }\n}\n', "kt-compose-dispose-not-needed", 0, ()),
    ("src/main/kotlin/C211.kt", 'package sec\n\ninterface E {\n    fun foo(): Foo\n}\n\nfun get(x: Any) = EntryPointAccessors.fromApplication(x, E::class.java)\n', "kt-hilt-entrypoint-accessor-mismatch", 0, ()),
    ("src/main/kotlin/C212.kt", 'package sec\n\nclass Host {\n    @EntryPoint\n    @InstallIn(SingletonComponent::class)\n    interface Nested {\n        fun foo(): Foo\n    }\n}\n\nfun get(x: Any) = EntryPointAccessors.fromApplication(x, Nested::class.java)\n', "kt-hilt-entrypoint-accessor-mismatch", 0, ()),
    ("src/main/kotlin/C213.kt", 'package sec\n\nclass Host {\n    @EntryPoint\n    @InstallIn(ActivityComponent::class)\n    interface Nested {\n        fun foo(): Foo\n    }\n}\n\nfun get(x: Any) = EntryPointAccessors.fromActivity(x, Nested::class.java)\n', "kt-hilt-entrypoint-accessor-mismatch", 0, ()),
    ("src/main/kotlin/C214.kt", 'package sec\n\nclass Host {\n    @EntryPoint\n    @InstallIn(FragmentComponent::class)\n    interface Nested {\n        fun foo(): Foo\n    }\n}\n\nfun get(x: Any) = EntryPointAccessors.fromFragment(x, Nested::class.java)\n', "kt-hilt-entrypoint-accessor-mismatch", 0, ()),
    ("src/main/kotlin/C215.kt", 'package sec\n\nclass Host {\n    @EntryPoint\n    @InstallIn(ViewComponent::class)\n    interface Nested {\n        fun foo(): Foo\n    }\n}\n\nfun get(x: Any) = EntryPointAccessors.fromView(x, Nested::class.java)\n', "kt-hilt-entrypoint-accessor-mismatch", 0, ()),
    ("src/main/kotlin/C216.kt", 'package sec\n\n@EntryPoint\n@InstallIn(MyActivityComponent::class)\ninterface E {\n    fun foo(): Foo\n}\n\nfun get(x: Any) = EntryPointAccessors.fromActivity(x, E::class.java)\n', "kt-hilt-entrypoint-accessor-mismatch", 1, (9,)),
    ("src/main/kotlin/C217.kt", 'package sec\n\n@EntryPoint\n@InstallIn(CustomViewComponent::class)\ninterface E {\n    fun foo(): Foo\n}\n\nfun get(x: Any) = EntryPointAccessors.fromView(x, E::class.java)\n', "kt-hilt-entrypoint-accessor-mismatch", 1, (9,)),
    # 多重綁定的鍵改成只認 Dagger 內建五個之後,每個 Key 各一例(C218~C221)
    ("src/main/kotlin/C218.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @IntKey(1)\n    @Named("x")\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 0, ()),
    ("src/main/kotlin/C219.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @LongKey(1L)\n    @Named("x")\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 0, ()),
    ("src/main/kotlin/C220.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @ClassKey(Foo::class)\n    @Named("x")\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 0, ()),
    ("src/main/kotlin/C221.kt", 'package sec\n\n@Module\n@InstallIn(SingletonComponent::class)\nobject NetModule {\n    @Provides\n    fun a(): OkHttpClient {\n        return OkHttpClient()\n    }\n\n    @Provides\n    @LazyClassKey(Foo::class)\n    @Named("x")\n    fun b(): OkHttpClient {\n        return OkHttpClient()\n    }\n}\n', "kt-hilt-binding-missing-qualifier", 0, ()),
    # 代碼審 r4(C222~C224):asFlow() 後面接 buffer、flowOn 這類 Flow 算子仍是 Flow,不報;收成 toList() 之後又是清單,照報
    ("src/main/kotlin/C222.kt", 'package sec\n\nsuspend fun f(ds: List<Deferred<Int>>) = ds.asFlow().buffer().map { it.await() }.toList()\n', "kt-map-await-deferred", 0, ()),
    ("src/main/kotlin/C223.kt", 'package sec\n\nsuspend fun f(ds: List<Deferred<Int>>) = ds.asFlow().flowOn(io).map { it.await() }.toList()\n', "kt-map-await-deferred", 0, ()),
    ("src/main/kotlin/C224.kt", 'package sec\n\nsuspend fun f(ds: List<Deferred<Int>>) = ds.asFlow().buffer().toList().map { it.await() }\n', "kt-map-await-deferred", 1, (3,)),
    ("src/main/kotlin/C225.kt", 'package sec\n\nsuspend fun f(ds: List<Deferred<Int>>) = ds.asFlow().toSet().map { it.await() }\n', "kt-map-await-deferred", 1, (3,)),
    ("src/main/kotlin/C226.kt", 'package sec\n\nsuspend fun f(ds: List<Deferred<Int>>) = ds.asFlow().toCollection(mutableListOf()).map { it.await() }\n', "kt-map-await-deferred", 1, (3,)),
    # [[Projects/簡報審查抓到的機制缺口_計劃]] 預期值表 S1(C227~C243):kt-lifecycle-collect-without-repeat 的 Service 例外。
    # 預期值表逐列是 C227、C229、C231、C233、C237、C238;C228、C230、C232 是代碼審 r1 補的;C234~C236、C239 是代碼審 std r1 補的(套件前綴、^ 錨點、Service 裡的 ProcessLifecycleOwner、括號前空白);C240、C241 是代碼審 std r2 補的(非 androidx 同名 Service、介面委派);C242、C243 是代碼審 std r3 補的(規則原有的七種偵測寫法在畫面類別裡各報一行、四種已包生命週期的寫法不報)。
    # 外圍任一層類別自己的繼承清單有 LifecycleService、MediaSessionService、MediaLibraryService 時不報,連 ProcessLifecycleOwner 的收集也不報(C236);
    # 實作 MediaSessionService.Listener 的 Fragment、自寫基底類別、非 Service 類別裡的 ProcessLifecycleOwner、同檔 Service 旁的 Fragment、Activity 裡另有內部 Service 時 Activity 自己的收集照報。
    ("src/main/kotlin/C227.kt", 'package sec\n\nclass SyncService : LifecycleService() {\n    override fun onCreate() {\n        super.onCreate()\n        lifecycleScope.launch { repo.changes.collect { upload(it) } }\n        lifecycleScope.launch(Dispatchers.IO) { repo.more.collect { upload(it) } }\n        repo.pings.onEach { ping(it) }.launchIn(lifecycleScope)\n    }\n}\n', "kt-lifecycle-collect-without-repeat", 0, ()),
    ("src/main/kotlin/C228.kt", 'package sec\n\nclass PlaybackService : androidx.media3.session.MediaSessionService() {\n    override fun onCreate() {\n        super.onCreate()\n        lifecycleScope.launch { player.state.collect { update(it) } }\n    }\n}\n', "kt-lifecycle-collect-without-repeat", 0, ()),
    ("src/main/kotlin/C229.kt", 'package sec\n\nclass LibraryService : MediaLibraryService() {\n    override fun onCreate() {\n        super.onCreate()\n        catalog.updates.onEach { notify(it) }.launchIn(lifecycleScope)\n    }\n}\n', "kt-lifecycle-collect-without-repeat", 0, ()),
    ("src/main/kotlin/C230.kt", 'package sec\n\nclass SyncService : LifecycleService() {\n    inner class Uploader {\n        fun start() {\n            lifecycleScope.launch { repo.changes.collect { upload(it) } }\n        }\n    }\n}\n', "kt-lifecycle-collect-without-repeat", 0, ()),
    ("src/main/kotlin/C231.kt", 'package sec\n\nclass PlayerFragment : Fragment(), MediaSessionService.Listener {\n    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {\n        lifecycleScope.launch { vm.player.collect { draw(it) } }\n    }\n}\n', "kt-lifecycle-collect-without-repeat", 1, (5,)),
    ("src/main/kotlin/C232.kt", 'package sec\n\nclass App : Application() {\n    override fun onCreate() {\n        super.onCreate()\n        ProcessLifecycleOwner.get().lifecycleScope.launch { session.state.collect { show(it) } }\n    }\n}\n', "kt-lifecycle-collect-without-repeat", 1, (6,)),
    ("src/main/kotlin/C233.kt", 'package sec\n\nclass MainActivity : AppCompatActivity() {\n    override fun onCreate(savedInstanceState: Bundle?) {\n        super.onCreate(savedInstanceState)\n        lifecycleScope.launch { vm.state.collect { render(it) } }\n    }\n\n    inner class LocalService : LifecycleService() {\n        override fun onCreate() {\n            super.onCreate()\n            lifecycleScope.launch { repo.changes.collect { upload(it) } }\n        }\n    }\n}\n', "kt-lifecycle-collect-without-repeat", 1, (6,)),
    ("src/main/kotlin/C234.kt", 'package sec\n\nclass S : androidx.lifecycle.LifecycleService() {\n    override fun onCreate() {\n        super.onCreate()\n        lifecycleScope.launch { repo.changes.collect { upload(it) } }\n    }\n}\n', "kt-lifecycle-collect-without-repeat", 0, ()),
    ("src/main/kotlin/C235.kt", 'package sec\n\nclass S : BaseLifecycleService() {\n    override fun onCreate() {\n        super.onCreate()\n        lifecycleScope.launch { repo.changes.collect { upload(it) } }\n    }\n}\n', "kt-lifecycle-collect-without-repeat", 1, (6,)),
    ("src/main/kotlin/C236.kt", 'package sec\n\nclass S : LifecycleService() {\n    override fun onCreate() {\n        super.onCreate()\n        ProcessLifecycleOwner.get().lifecycleScope.launch { session.state.collect { show(it) } }\n    }\n}\n', "kt-lifecycle-collect-without-repeat", 0, ()),
    ("src/main/kotlin/C237.kt", 'package sec\n\nclass BannerFragment : Fragment() {\n    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {\n        ProcessLifecycleOwner.get().lifecycleScope.launch { session.state.collect { show(it) } }\n    }\n}\n', "kt-lifecycle-collect-without-repeat", 1, (5,)),
    ("src/main/kotlin/C238.kt", 'package sec\n\nclass SyncService : LifecycleService() {\n    override fun onCreate() {\n        super.onCreate()\n        lifecycleScope.launch { repo.changes.collect { upload(it) } }\n    }\n}\n\nclass SettingsFragment : Fragment() {\n    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {\n        viewLifecycleOwner.lifecycleScope.launch { vm.state.collect { render(it) } }\n    }\n}\n', "kt-lifecycle-collect-without-repeat", 1, (12,)),
    ("src/main/kotlin/C239.kt", 'package sec\n\nclass S : LifecycleService () {\n    override fun onCreate() {\n        super.onCreate()\n        lifecycleScope.launch { repo.changes.collect { upload(it) } }\n    }\n}\n', "kt-lifecycle-collect-without-repeat", 0, ()),
    ("src/main/kotlin/C240.kt", 'package sec\n\nclass S : com.acme.LifecycleService() {\n    override fun onCreate() {\n        super.onCreate()\n        lifecycleScope.launch { repo.changes.collect { upload(it) } }\n    }\n}\n', "kt-lifecycle-collect-without-repeat", 1, (6,)),
    ("src/main/kotlin/C241.kt", 'package sec\n\nclass F : Fragment(), MediaSessionService.Listener by impl() {\n    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {\n        lifecycleScope.launch { vm.player.collect { draw(it) } }\n    }\n}\n', "kt-lifecycle-collect-without-repeat", 1, (5,)),
    ("src/main/kotlin/C242.kt", 'package sec\n\nclass F : Fragment() {\n    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {\n        lifecycleScope.launch(Dispatchers.IO) { a.collect { show(it) } }\n        viewLifecycleOwner.lifecycleScope.launch(Dispatchers.Main) { b.collect { show(it) } }\n        a.onEach { show(it) }.launchIn(lifecycleScope)\n        b.onEach { show(it) }.launchIn(viewLifecycleOwner.lifecycleScope)\n        lifecycleScope.launch { c.collect(collector) }\n        lifecycleScope.launch { d.collectLatest { show(it) } }\n        lifecycleScope.launch { e.collectLatest(::show) }\n    }\n}\n', "kt-lifecycle-collect-without-repeat", 7, (5, 6, 7, 8, 9, 10, 11)),
    ("src/main/kotlin/C243.kt", 'package sec\n\nclass G : Fragment() {\n    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {\n        lifecycleScope.launch { repeatOnLifecycle(Lifecycle.State.STARTED) { a.collect { show(it) } } }\n        viewLifecycleOwner.lifecycleScope.launch { viewLifecycleOwner.repeatOnLifecycle(Lifecycle.State.STARTED) { b.collect { show(it) } } }\n        lifecycleScope.launch { c.flowWithLifecycle(lifecycle).collect { show(it) } }\n        d.flowWithLifecycle(lifecycle).onEach { show(it) }.launchIn(lifecycleScope)\n    }\n}\n', "kt-lifecycle-collect-without-repeat", 0, ()),
)
# 路徑排除:rules/state.yml 那份七項加 debug 變體目錄(計劃範圍 4)
_KTSEC_IGNORES = ("**/src/test*/**", "**/src/androidTest*/**", "**/src/testFixtures/**", "**/src/*Test/**",
                  "**/src/sharedTest/**", "**/*-test/src/**", "**/*testing/src/**", "**/src/debug*/**")
# 第三批計劃範圍 2:Compose 多平台的桌面原始碼(桌面沒有手機鍵盤快取)
_KTSEC_IGNORES_DESKTOP = (*_KTSEC_IGNORES, "**/src/desktopMain/**", "**/src/jvmMain/**", "**/desktop*/src/**", "**/*-desktop/src/**")
# 規則 id → (放哪個目錄, 哪支檔, 訊息開頭的新型錄列編號[, 路徑排除;沒寫的是 _KTSEC_IGNORES 八項])(計劃範圍 4 與〈實驗〉第二輪的放置)
_KTSEC_PLACE = {
    "kt-webview-file-url-access": ("rules", "api.yml", "API-40"),
    "kt-webview-debugging-enabled": ("rules-unwired", "api.yml", "API-41"),
    "kt-insecure-tls-version": ("rules-unwired", "api.yml", "API-45"),
    "kt-secretkeyspec-literal-key": ("rules-unwired", "data.yml", "DATA-87"),
    # 第二批([[Projects/Android資安靜態檢查補齊第二批_計劃]] 範圍 3 的型錄編號、範圍 4 的放置)
    "kt-webview-mixed-content-always": ("rules", "api.yml", "API-48"),
    "kt-loadurl-external": ("rules-unwired", "api.yml", "API-49"),
    "kt-weak-cipher-suite": ("rules-unwired", "api.yml", "API-50"),
    "kt-webview-file-access": ("rules-unwired", "api.yml", "API-51"),
    "kt-command-exec-nonliteral": ("rules-unwired", "architecture.yml", "ARCH-90"),
    "kt-biometric-no-crypto": ("rules-unwired", "architecture.yml", "ARCH-91"),
    "kt-zip-slip": ("rules-unwired", "data.yml", "DATA-88"),
    "kt-provider-openfile-traversal": ("rules-unwired", "data.yml", "DATA-89"),
    "kt-static-iv": ("rules-unwired", "data.yml", "DATA-90"),
    "kt-weak-key-size": ("rules-unwired", "data.yml", "DATA-91"),
    "kt-object-input-stream": ("rules-unwired", "data.yml", "DATA-92"),
    "kt-db-on-external-files": ("rules-unwired", "data.yml", "DATA-93"),
    "kt-xxe-documentbuilder": ("rules-unwired", "data.yml", "DATA-94"),
    "kt-weak-message-digest": ("rules-unwired", "data.yml", "DATA-96"),
    "kt-hardcoded-secret-name": ("rules-unwired", "data.yml", "DATA-97"),
    "kt-rsa-no-oaep": ("rules-unwired", "data.yml", "DATA-98"),
    # 第三批(計劃範圍 2):密碼欄另帶 Compose 多平台的桌面四項排除
    "kt-compose-password-keyboard": ("rules", "compose.yml", "UI-112", _KTSEC_IGNORES_DESKTOP),
    "kt-jackson-default-typing": ("rules-unwired", "data.yml", "DATA-99"),
    # [[Projects/Android形狀列補規則_計劃]] 範圍 1 的放置(量完升到 rules/ 的,同一個提交改這裡)
    "kt-map-await-deferred": ("rules", "api.yml", "API-2"),
    "kt-compose-dispose-not-needed": ("rules-unwired", "compose.yml", "UI-33"),
    "kt-hilt-binding-missing-qualifier": ("rules", "architecture.yml", "ARCH-59"),
    "kt-hilt-entrypoint-accessor-mismatch": ("rules-unwired", "architecture.yml", "ARCH-62"),
}
# 型錄現成規則欄要寫著「自寫 ast-grep <id>」的規則(形狀列補規則計劃 S4)
_KTSHAPE_CATALOG_IDS = {   # 規則 id → 型錄通電批次欄裡「告警帶寫法=」那段該寫的值(代碼審 r4:量完改的就是這欄,要釘住)
    "kt-map-await-deferred": "告警帶寫法=批一",
    "kt-compose-dispose-not-needed": "告警帶寫法=未接(規則在 rules-unwired/:樣本外誤報超過一成或量不夠)",
    "kt-hilt-binding-missing-qualifier": "告警帶寫法=批一",
    "kt-hilt-entrypoint-accessor-mismatch": "告警帶寫法=未接(規則在 rules-unwired/:樣本外誤報超過一成或量不夠)",
}



def t_kotlin_rulepack_security_rules():
    """[S3][S4] 資安四條自寫規則([[Projects/Android資安與崩潰靜態檢查補齊_計劃]] 範圍 4):預期值表 S3 每一列各寫成一支 kt 檔
    (src/debug 那列放 src/debug/kotlin/ 底下),用規則包四份設定檔(sgconfig*.yml)實跑 ast-grep,該報的恰好被對應那條報一次、
    不該報的不被它報;S4 驗目錄配置、路徑排除八項、訊息以新型錄列編號開頭且不超過 120 字。判準來源是計劃預期值表
    (MASTG-TEST-0252、0227、0217、0212 與設計審 r1 實測的寫法),預期值寫死在 _KTSEC_CASES,不拿規則自己算。
    翻紅釘:賦值那支改回中介變數配整串 → C01 紅;除錯判法改回「條件含 DEBUG 就不報」→ C06 紅;else 分支沒排除 → C07 紅;
    TLS 版本清單加回 "TLS" → C12 紅;tlsVersions 只認同一行 → C13 紅;寫死金鑰認變數組的 byteArrayOf → C18 紅;
    拿掉 src/debug 排除 → C19 紅;拿掉不帶接收者的呼叫 → C21 紅;拿掉 setEnabledProtocols → C22 紅;
    會擋那條拿掉 BuildConfig.DEBUG 判斷 → C23 紅;共用判斷拿掉 else 排除 → C25 紅、拿掉 when 分支 → C26 紅、拿掉「且」→ C27 紅、
    「或」也放行 → C28、C39 紅;「且」那支拿掉 → C36、C37 紅;「且」的一項改成往下找 → C47 紅;拿掉 !DEBUG 的 else → C41 紅;拿掉 when 主詞 → C42 紅;
    API-19、DATA-16 改回舊判法 → C32、C34 紅;四條搬錯目錄或訊息編號寫錯 → S4 紅。沒有 ast-grep 時只跑 S4 那半(照 _ktpack_sg 的做法)。
    第二批([[Projects/Android資安靜態檢查補齊第二批_計劃]] S1、S2 擴充同一組,C48~C71 是預期值表 S1 逐列、C72~C86 是代碼審 r1 補的覆蓋、C87~C94 是代碼審 r2 對會擋那條逐條件改壞後補的,_KTSEC_PLACE 後 16 筆):混合內容 setter 改回 stopBy: end → C53 紅;
    賦值 0 拿掉接收者條件 → C52 紅、接收者條件只認 settings → C50 紅、setter 不認 0 → C54 紅、拿掉 src/test 排除 → C55 紅;
    Zip Slip 拿掉 canonicalPath 排除 → C57 紅;寫死秘密拿掉值的鍵名樣式排除與數字要求 → C65 紅(passwordKey 不是靠名稱排除擋的);
    生物辨識拿掉單參數限制 → C69 紅;指令執行拿掉串接那支 → C70 紅、改成任何參數都報 → C71 紅;
    混合內容搬到 rules-unwired/、訊息編號寫錯、訊息超過 120 字、路徑排除多帶建置腳本三項 → S4 那幾道紅。
    第三批([[Projects/Android資安靜態檢查補齊第三批_計劃]] S1、S2,C95~C116 是預期值表 S1 逐列、C117~C120 是代碼審 r1 補的):
    密碼欄拿掉「字面 KeyboardOptions 沒設密碼鍵盤」那支 → C101~C103 紅;拿掉 keyboardType 字面值後接逗號那支 → C117 紅;
    名單拿掉 BasicTextField2 → C108 紅;放行只認 Password 不認 NumberPassword → C104 紅;拿掉 desktopMain 排除 → C100 與 S4 紅;
    等級改 warning → S2 紅;Jackson 拿掉 AsProperty 兩個名字 → C118、C119 紅;呼叫名拿掉 ^ 錨點 → C121、C122 紅(代碼審 r2)。
    形狀列補規則([[Projects/Android形狀列補規則_計劃]] S2、S4,C127~C226,選填第五欄=預期行號):API-2 拿掉具名參數樣式 → C128 紅;
    UI-33 拿掉「沒註冊」條件 → C132 紅;共用註冊判斷不認 Observer → C132 兩列紅;ARCH-59 拿掉多重綁定排除 → C148 紅、
    不認 @Named → C134 紅、不認同檔 @Qualifier → C136 紅;ARCH-62 拿掉泛型寫法 → C145 紅、fromActivity 或 fromFragment 認錯元件 → C142、C143 紅、
    fromView 不認 ViewNoFragmentComponent → C144 紅、多元件只認第一個 → C146 紅、不認舊名 ApplicationComponent → C152 紅;UI-33 別處有清理的排除失效 → C149、C150 紅;fromFragment 或 fromView 認錯元件 → C153、C154、C155 紅;@InstallIn 比對不跨行 → C156 紅;拿掉 asFlow 排除 → C157 紅;scan 行號差一 → 帶 lines 的各例紅;型錄現成規則欄沒寫規則 id → S4 紅。
    Service 例外([[Projects/簡報審查抓到的機制缺口_計劃]] S1,C227~C243):has 改成往類別本體裡找(加 stopBy: end)→ C233 紅;
    排除的名字換成不存在的名字、或外層 inside 拿掉 stopBy: end → C227~C230、C233、C234、C236、C238、C239 紅;拿掉 androidx.media3.session 前綴 → C228 紅;
    拿掉 androidx.lifecycle 前綴 → C234 紅;只拿掉 ^ 錨點 → C235 紅;只拿掉建構子括號 → C231 紅;只拿掉括號前允許空白的那段 → C239 紅;前綴放寬成任意套件 → C240 紅;括號前允許任意字元 → C241 紅(代碼審 std r1、r2 逐項重放)。
    規則原有的偵測寫法(代碼審 std r3):launch(引數)、$O.launch(引數)、launchIn 兩種、collect(引數)、collectLatest 兩種,任一拿掉 → C242 紅;
    repeatOnLifecycle 兩種排除、collect 分支與 launchIn 分支的 flowWithLifecycle 排除,任一拿掉 → C243 紅。"""
    print("t_kotlin_rulepack_security_rules")
    import shutil as _sh
    m = _ktpack()
    rules = {r["id"]: r for r in m.load_rules()}
    for rid, (d, fname, cat, *extra) in _KTSEC_PLACE.items():
        want_ign = extra[0] if extra else _KTSEC_IGNORES
        r = rules.get(rid)
        check(f"S4 {rid} 在 {d}/{fname}", r is not None and (r["dir"], r["file"]) == (d, fname),
              str(r and (r["dir"], r["file"])))
        msg = (r or {}).get("message", "")
        check(f"S4 {rid} 訊息以 [{cat}] 開頭、不超過 {m.MSG_MAX} 字", msg.startswith(f"[{cat}]") and len(msg) <= m.MSG_MAX,
              f"{len(msg)} {msg}")
        got = set((r or {}).get("ignores", []))   # 讀法只有 check.py 的 load_rules 一套(代碼審 r1 架構對齊 F1)
        check(f"S4 {rid} 路徑排除恰好是 {len(want_ign)} 項", got == set(want_ign), str(sorted(got ^ set(want_ign))))
    rows_all = m.main_rows()   # 主表只有 main_rows 一條讀法(代碼審 code-android形狀列補規則 r1 架構對齊)
    for rid, batch in _KTSHAPE_CATALOG_IDS.items():
        code = _KTSEC_PLACE[rid][2]
        c = rows_all.get(code) or [""] * 12
        check(f"S4(形狀列)型錄 {code} 現成規則欄寫著 自寫 ast-grep {rid}", f"自寫 ast-grep {rid}" in c[5], c[5][:120])
        check(f"S4(形狀列)型錄 {code} 通電批次寫著 {batch}", batch in c[9], c[9][:120])
    pw = rules.get("kt-compose-password-keyboard") or {}
    check("S2(第三批)kt-compose-password-keyboard 是 error", pw.get("severity") == "error", str(pw.get("severity")))
    sg = _ktpack_sg()
    if not sg:
        print("  (本機沒有 ast-grep,只跑了 S4 那半;CI 裝了 0.51.1 會跑 S3 逐例)")
        return
    root = Path(tempfile.mkdtemp(prefix="gctl-ktsec-"))
    try:
        for rel, body, _rid, _n, *opt in _KTSEC_CASES:
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            if opt:   # 有預期行號欄 = 本體是完整 kt 檔
                p.write_text(body, encoding="utf-8")
                continue
            p.write_text("package sec\n\nfun case(webView: WebView, settings: WebSettings, s: WebSettings?, x: ConnectionSpec,"
                         " secret: String, y: Byte) {\n    " + body + "\n}\n", encoding="utf-8")
        hits, at = {}, {}
        for _d, cfg in m.CONFIGS:
            got = m.scan(sg, cfg, root)
            check(f"★前置★ {cfg} 掃得起來", got is not None, cfg)
            for rid, f, line in got or []:
                key = (rid, Path(f).resolve().relative_to(root.resolve()).as_posix())
                hits[key] = hits.get(key, 0) + 1
                at.setdefault(key, []).append(line)
        for rel, body, rid, n, *opt in _KTSEC_CASES:
            got_n = hits.get((rid, rel), 0)
            head = next((x for x in body.splitlines() if x.strip() and not x.startswith("package")), "")
            check(f"S3 {rel} 報 {n} 次({rid}):{head[:60]}", got_n == n, f"命中 {got_n}")
            if opt:
                want = sorted(opt[0])
                check(f"S2(形狀列){rel} 報在第 {want} 行({rid})", sorted(at.get((rid, rel), [])) == want,
                      str(sorted(at.get((rid, rel), []))))
    finally:
        _sh.rmtree(str(root), ignore_errors=True)
    print("  ✓ t_kotlin_rulepack_security_rules")


def t_kotlin_catalog_rows_wired():
    """[S3] 型錄每列欄位數對、編號唯一、標準寫法/接電方式/通電批次非空;形狀類有告警或正向約束;
    語意類有表態對程式、沒標人裁的有盲判席;來源有網址或縮寫且不是未核對;決策表列編號連號、
    觸發字不含常用字、對應檢查存在、每條語意列都被收;〈待查證〉節不在檢查範圍。改壞複本要逐項抓到。"""
    m = _ktpack()
    probs = m.catalog_problems()
    check("S3 真型錄格式全過", not probs, f"{len(probs)} 個:{probs[:5]}")
    mc = _ktpack(copy=True)
    t = mc.CATALOG.read_text(encoding="utf-8")
    lines = t.split("\n")
    i_dt = next(i for i, ln in enumerate(lines) if ln.startswith("## 情境決策表"))
    i_pend = next(i for i, ln in enumerate(lines) if ln.startswith("## 待查證"))
    main_rows = [i for i, ln in enumerate(lines[:i_dt]) if mc._MAIN_ROW_RE.match(ln)]
    sem_i = next(i for i in main_rows if mc._cells(lines[i])[7].startswith("語意") and "(人裁)" not in lines[i])
    shp_i = next(i for i in main_rows if mc._cells(lines[i])[7].startswith("形狀"))
    dt_rows = [i for i in range(i_dt, i_pend) if lines[i].startswith("| D-")]
    sem_id = mc._cells(lines[sem_i])[0]
    c = mc._cells(lines[sem_i]); c[8] = "表態對程式"; lines[sem_i] = "| " + " | ".join(c) + " |"
    c = mc._cells(lines[shp_i]); shp_id = c[0]; c[11] = "無網址(一般知識)"; lines[shp_i] = "| " + " | ".join(c) + " |"
    shp2_i = next(i for i in main_rows if i != shp_i and mc._cells(lines[i])[7].startswith("形狀") and "(出處不全)" not in lines[i])
    c = mc._cells(lines[shp2_i]); tbd_id = c[0]; c[11] = "待補 TBD"; lines[shp2_i] = "| " + " | ".join(c) + " |"
    c = mc._cells(lines[dt_rows[0]]); c[4] = c[4] + "、map"; lines[dt_rows[0]] = "| " + " | ".join(c) + " |"
    c = mc._cells(lines[dt_rows[1]]); c[0] = "D-99"; lines[dt_rows[1]] = "| " + " | ".join(c) + " |"
    c = mc._cells(lines[dt_rows[2]]); none_id = c[0]; c[4] = "\uff08無\uff09"; lines[dt_rows[2]] = "| " + " | ".join(c) + " |"
    c = mc._cells(lines[dt_rows[3]]); empty_id = c[0]; c[4] = ""; lines[dt_rows[3]] = "| " + " | ".join(c) + " |"
    c = mc._cells(lines[dt_rows[4]]); mix_id = c[0]; c[4] = "(無\uff09、foo"; lines[dt_rows[4]] = "| " + " | ".join(c) + " |"
    lines.insert(main_rows[0] + 1, lines[main_rows[0]])           # 編號重複
    pend_row = next(i for i in range(i_pend + 1, len(lines)) if lines[i].startswith("| ") and not lines[i].startswith("| 編號"))
    lines[pend_row] = lines[pend_row] + " 多一格 |"                  # 待查證節壞掉不算
    mc.CATALOG.write_text("\n".join(lines), encoding="utf-8")
    got = mc.catalog_problems()
    txt = "\n".join(f"{a}: {b}" for a, b in got)
    check("★改壞★ 語意列沒盲判席要抓到", f"{sem_id}: 語意類(沒標人裁)要有「盲判席」" in txt, txt[:400])
    check("★改壞★ 來源寫無網址要抓到", f"{shp_id}: 來源還寫著" in txt, txt[:400])
    check("★改壞★ 來源只寫大寫佔位字(沒登記的縮寫)要抓到", f"{tbd_id}: 來源沒有網址或來源縮寫" in txt, txt[:400])
    check("★改壞★ 觸發字含常用字要抓到", "觸發字含常用字:map" in txt, txt[:400])
    check("★改壞★ 列編號不連號要抓到", "列編號要從 D-1 連號" in txt, txt[:400])
    check("觸發字寫「(無)」是刻意不設,不報", not any(a == none_id and "觸發字" in b for a, b in got), txt[:400])
    check("★改壞★ 觸發字空白(沒寫無)要報", any(a == empty_id and "觸發字不准空" in b for a, b in got), txt[:400])
    check("★改壞★ 「(無)」跟其他觸發字並列要報(括號全形半形混寫也認)", any(a == mix_id and "不能跟其他觸發字並列" in b for a, b in got), txt[:400])
    # 「(無)」解析成空清單(第二、三批讀觸發字時才不會把「(無)」當成一個字去比對)
    for cell in ("(無)", "\uff08無\uff09", "(無\uff09", "\uff08無)"):
        check(f"「{cell}」解析成刻意不設", m.dt_triggers(cell) == ([], None), str(m.dt_triggers(cell)))
    check("★改壞★ 全形逗號也拆觸發字", m.dt_triggers("collectAsState\uff0cstateIn") == (["collectAsState", "stateIn"], None), str(m.dt_triggers("collectAsState\uff0cstateIn")))
    check("★改壞★ 「(無)」用全形逗號跟其他觸發字並列也要報", m.dt_triggers("(無)\uff0cfoo")[1] is not None, str(m.dt_triggers("(無)\uff0cfoo")))
    check("一般觸發字照常拆開", m.dt_triggers("collectAsState、`stateIn`") == (["collectAsState", "stateIn"], None), str(m.dt_triggers("collectAsState、`stateIn`")))
    check("★改壞★ 編號重複要抓到", "編號重複" in txt, txt[:400])
    check("★對照★ 待查證節的列不受檢查", "多一格" not in txt and not any("待查證" in b for _a, b in got), txt[:400])
    # 缺〈來源縮寫〉節:記一筆、其他檢查照跑(代碼審 r3 正確性、邊界席)
    ms = _ktpack(copy=True)
    t2 = ms.CATALOG.read_text(encoding="utf-8").replace("\n## 來源縮寫", "\n## 出處簡稱", 1)
    t2l = t2.split("\n")
    r0 = next(i for i, ln in enumerate(t2l) if ms._MAIN_ROW_RE.match(ln))
    t2l.insert(r0 + 1, t2l[r0])
    ms.CATALOG.write_text("\n".join(t2l), encoding="utf-8")
    got2 = ms.catalog_problems()
    check("★改壞★ 缺〈來源縮寫〉節要報", any("找不到〈來源縮寫〉節" in b for _a, b in got2), str(got2[:3]))
    check("★改壞★ 缺〈來源縮寫〉節時其他問題照樣報齊", any("編號重複" in b for _a, b in got2), str(got2[:3]))


# ── 型錄 C 列接到行為測試範本(Projects/Android行為測試範本與架構測試_計劃 S1、S2、S5;
#    後半 Projects/Android儀器測試範本與架構測試_計劃 S1–S3、S6、S7)──────────
# 判準來源是兩份計劃〈範圍〉的清單與〈預期值表〉,不是照實作抄:各組列號、各「未接/不接」值的列數都抄自計劃;
# 後半實驗把某列移出時,那列搬進「未接(儀器批)」並在驗證紀錄記原因(後半〈做法〉2)。
_KT_TEMPLATE_GROUPS = {
    "T0": {"TEST-4", "TEST-5", "TEST-6", "TEST-7", "TEST-9", "TEST-14", "TEST-17", "TEST-18", "TEST-19", "TEST-20"},
    "T1": {"API-1", "API-4", "API-10", "API-32", "API-34", "FLOW-29", "CO-14"},
    "T2": {"API-8", "FLOW-18", "FLOW-20", "FLOW-23", "FLOW-24", "STATE-10"},
    "T3": {"STATE-6", "STATE-26"},
    "T4": {"API-21", "API-26", "API-30"},
    "T5": {"DATA-72", "DATA-73", "DATA-74"},
    "T6": {"DATA-17", "DATA-19", "DATA-21", "DATA-65", "DATA-69"},
    "T7": {"DATA-58", "DATA-60"},
    "T8": {"DATA-38", "DATA-39"},
    "T9": {"STATE-12", "STATE-23", "UI-36", "UI-52", "ARCH-2", "ARCH-3", "TEST-32",
           "UI-106", "UI-110"},
    "T10": {"TEST-35"},
    "T11": {"ARCH-31", "ARCH-35", "STATE-17", "ARCH-56"},
    "T12": {"API-9"},
    "T13": {"UI-39"},
}
_KT_UNWIRED = {
    # TEST-29 實驗移出:Compose 1.11 的無限動畫在 Robolectric 與模擬器都不讓測試卡住,範本抓不到差別(驗證紀錄 E3/E4)
    "未接(儀器批)": {"TEST-29"},
    "不接(代碼審或真機)": {"STATE-20", "CO-39", "UI-109", "DATA-44", "DATA-77", "PERF-1", "PERF-2", "CO-5"},
    # 2026-11-09 查兩輪找不到權威原文而停用的 C 列(名稱標(停用))
    "未接(停用)": {"API-31", "FLOW-3", "DATA-63"},
}
# 後半計劃〈做法〉2、S1:本批後不該再出現的兩個舊值
_KT_RETIRED_VALUES = ("未接(架構測試後續計劃)", "未接(Ktor 範本後續)")


def t_kotlin_test_templates_sections():
    """[S1] 型錄自檢:通電批次寫「範本 T<n>」的列,範本檔要有 `## T<n> ` 開頭的標題;
    指到不存在的組、刪掉一節、範本檔不存在,都要以 (列編號, 原因) 報出;真檔零問題。
    另把 template_problems 的判斷拿掉,三種改壞都轉成不報(證明是這一項在抓)。"""
    m = _ktpack()
    check("S1 真型錄與真範本檔:template_problems 零問題", m.template_problems() == [], str(m.template_problems()[:5]))
    check("S1 真型錄全套格式檢查照樣零問題(含範本那一項)", m.catalog_problems() == [], str(m.catalog_problems()[:5]))

    # 改壞一:API-1 指到範本檔沒有的 T20(T9 後半已有,改用 T20)
    m1 = _ktpack(copy=True)
    _ktpack_edit(m1.CATALOG, "行為測試或正向約束=範本 T1", "行為測試或正向約束=範本 T20")
    rows1 = m1.main_rows()
    moved = next(r for r, c in rows1.items() if m1.behavior_value(c[9]) == "範本 T20")
    p1 = m1.template_problems()
    check("★改壞★ 列指到不存在的範本組要報 (列編號, 範本檔沒有 T20 節)", p1 == [(moved, "範本檔沒有 T20 節")], str(p1))
    check("★改壞★ 這一項掛在 catalog_problems 裡(--catalog-only 與 CI 都走得到)",
          (moved, "範本檔沒有 T20 節") in m1.catalog_problems(), str(m1.catalog_problems()[:5]))

    # 改壞二:刪掉範本檔的 ## T2 那一節,引用 T2 的每一列都要報
    m2 = _ktpack(copy=True)
    tt = m2.TEMPLATES.read_text(encoding="utf-8")
    i2, i3 = tt.index("\n## T2 "), tt.index("\n## T3 ")
    m2.TEMPLATES.write_text(tt[:i2] + tt[i3:], encoding="utf-8")
    p2 = m2.template_problems()
    check("★改壞★ 刪掉 T2 節:引用 T2 的每一列各報一筆",
          sorted(p2) == sorted((r, "範本檔沒有 T2 節") for r in _KT_TEMPLATE_GROUPS["T2"]), str(p2))
    # 標題要以「## T2 」開頭才算:只剩「## T20 …」或正文提到 T2 都不算那一節
    m2b = _ktpack(copy=True)
    tt = m2b.TEMPLATES.read_text(encoding="utf-8").replace("\n## T2 ", "\n## T20 ", 1)
    m2b.TEMPLATES.write_text(tt, encoding="utf-8")
    check("★改壞★ 標題寫成 ## T20 不算 T2 那一節", len(m2b.template_problems()) == len(_KT_TEMPLATE_GROUPS["T2"]), str(m2b.template_problems()))

    # 改壞三:範本檔不存在
    m3 = _ktpack(copy=True)
    m3.TEMPLATES.rename(m3.TEMPLATES.with_name("test-templates.bak"))
    p3 = m3.template_problems()
    check("★改壞★ 範本檔不存在報一筆 (<templates>, 找不到範本檔)", p3 == [("<templates>", "找不到範本檔")], str(p3))

    # 改壞四(代碼審 r1 甲 F1):真的 T3 標題改掉,只在程式圍欄裡留一行「## T3 範例」——圍欄裡的不算那一節
    m4 = _ktpack(copy=True)
    tt = m4.TEMPLATES.read_text(encoding="utf-8").replace("\n## T3 ", "\n## T3X ", 1)
    i_use = tt.index("## 怎麼用\n") + len("## 怎麼用\n")
    tt = tt[:i_use] + "\n```markdown\n## T3 範例\n```\n" + tt[i_use:]
    m4.TEMPLATES.write_text(tt, encoding="utf-8")
    p4 = m4.template_problems()
    check("★改壞★ 程式圍欄裡的假標題不算那一節:引用 T3 的兩列要報",
          sorted(p4) == sorted((r, "範本檔沒有 T3 節") for r in _KT_TEMPLATE_GROUPS["T3"]), str(p4))
    # 對照:標題只寫「## T3」一整行(後面沒字)也算那一節,不誤報
    m4b = _ktpack(copy=True)
    tt = m4b.TEMPLATES.read_text(encoding="utf-8")
    j = tt.index("\n## T3 ") + 1
    tt = tt[:j] + "## T3\n" + tt[tt.index("\n", j) + 1:]
    m4b.TEMPLATES.write_text(tt, encoding="utf-8")
    check("★對照★ 標題只寫「## T3」整行也算那一節", m4b.template_problems() == [], str(m4b.template_problems()))

    # 改壞五(甲 F2):範本檔不是 UTF-8 時報 (<templates>, 原因),不丟例外
    m5 = _ktpack(copy=True)
    m5.TEMPLATES.write_bytes(b"\xff\xfe## T0 x\n")
    try:
        p5 = m5.template_problems()
    except Exception as e:  # noqa: BLE001 — 這支就是要驗不丟例外
        p5 = [("例外", repr(e))]
    check("★改壞★ 範本檔不是 UTF-8:報一筆 (<templates>, 範本檔不是 UTF-8…),不丟例外",
          len(p5) == 1 and p5[0][0] == "<templates>" and p5[0][1].startswith("範本檔不是 UTF-8"), str(p5))

    # 改壞六(架構 F2):「範本 T<n>」只認「行為測試或正向約束=」那一段;寫在別的接電方式那段不算引用
    m6 = _ktpack(copy=True)
    rows6 = m6.main_rows()
    rid6 = next(r for r, c in rows6.items() if "告警帶寫法=批一" in c[9] and m6.behavior_value(c[9]) is None)
    lines6 = m6.CATALOG.read_text(encoding="utf-8").split("\n")
    k6 = next(i for i, ln in enumerate(lines6) if ln.startswith(f"| {rid6} |"))
    lines6[k6] = lines6[k6].replace("告警帶寫法=批一", "告警帶寫法=範本 T9", 1)
    m6.CATALOG.write_text("\n".join(lines6), encoding="utf-8")
    check("★對照★ 「範本 T9」寫在告警帶寫法那段不算引用,不報", m6.template_problems() == [], str(m6.template_problems()))

    # 改壞七(代碼審 r2 其 F1、架 F2):圍欄照 CommonMark 判,跟 lumos 同口徑
    def _t3_case(insert, at_end=False):
        mx = _ktpack(copy=True)
        tt = mx.TEMPLATES.read_text(encoding="utf-8").replace("\n## T3 ", "\n## T3X ", 1)
        if at_end:
            tt = tt + insert
        else:
            k = tt.index("## 怎麼用\n") + len("## 怎麼用\n")
            tt = tt[:k] + insert + tt[k:]
        mx.TEMPLATES.write_text(tt, encoding="utf-8")
        return mx.template_problems()
    want_t3 = sorted((r, "範本檔沒有 T3 節") for r in _KT_TEMPLATE_GROUPS["T3"])
    got = _t3_case("\n~~~\n## T3 假\n~~~\n")
    check("★改壞★ ~~~ 圍欄裡的假標題不算那一節", sorted(got) == want_t3, str(got))
    got = _t3_case("\n````md\n```kotlin\nx\n```\n## T3 假\n````\n")
    check("★改壞★ 四反引號圍欄裡面含三反引號時,內層收尾不會提早關掉外層,假標題仍不算", sorted(got) == want_t3, str(got))
    got = _t3_case("\n````md\n```\n## T2 內層\n```\n````\n## T3 真的那一節\n")
    check("★對照★ 四反引號圍欄關掉之後的真標題照算", got == [], str(got))
    got = _t3_case("\n    ```\n## T3 真的那一節\n    ```\n")
    check("★對照★ 縮排 4 格的 ``` 是縮排程式碼、不是圍欄,夾在中間的真標題照算", got == [], str(got))
    got = _t3_case("\n```kotlin\n## T3 假\n", at_end=True)
    check("★改壞★ 檔尾沒關的圍欄,裡面的假標題不算", sorted(got) == want_t3, str(got))
    # 改壞八(其 F2):「範本」值寫成非標準格式要報,不靜默當沒引用
    m8 = _ktpack(copy=True)
    lines8 = m8.CATALOG.read_text(encoding="utf-8").split("\n")
    k8 = next(i for i, ln in enumerate(lines8) if ln.startswith("| TEST-4 |"))
    lines8[k8] = lines8[k8].replace("行為測試或正向約束=範本 T0", "行為測試或正向約束=範本 T0(備註)", 1)
    m8.CATALOG.write_text("\n".join(lines8), encoding="utf-8")
    p8 = m8.template_problems()
    check("★改壞★ 「範本 T0(備註)」這種非標準寫法要報格式錯",
          any(a == "TEST-4" and "要寫成「範本 T<n>」整段" in b for a, b in p8), str(p8))

    # 架構 F1:主表讀一次共用——catalog_problems 把它讀好的列交給 template_problems,傳進來的列要被照用
    m7 = _ktpack()
    fake_rows = {"API-999": ["API-999"] + [""] * 8 + ["行為測試或正向約束=範本 T20"] + ["", ""]}
    check("S1 template_problems 照用傳進來的主表列(不另讀型錄)",
          m7.template_problems(fake_rows) == [("API-999", "範本檔沒有 T20 節")], str(m7.template_problems(fake_rows)))

    calls7, real7 = [], m7.main_rows

    def _count_rows(*a, **kw):
        calls7.append(1)
        return real7(*a, **kw)
    m7.main_rows = _count_rows
    p7 = m7.catalog_problems()
    check("S1 主表只有 main_rows 一條讀法:catalog_problems 整趟只讀一次,讀好的列交給範本檢查",
          p7 == [] and len(calls7) == 1, f"呼叫 {len(calls7)} 次;{p7[:3]}")

    # 對照:把判斷式拿掉(換成永遠不報),同三種改壞都不報——證明抓到的是 template_problems
    for mx in (m1, m2, m3):
        mx.template_problems = lambda rows=None: []
        check("★對照★ 拿掉 template_problems 後同一份改壞不再報範本問題",
              not any("範本" in b for _a, b in mx.catalog_problems()), str(mx.catalog_problems()[:3]))


def t_kotlin_template_fence_parity():
    """[S1] check.py 的剝圍欄是刻意的另一份(零依賴、不能 import scripts/lumos),口徑要跟 lumos 的
    `_visible_lines`(全檔唯一的圍欄判定)一致:同一組輸入,兩份留下的行要一模一樣(代碼審 r2 架 F2)。"""
    m = _ktpack()
    lm = _load_lumos_module()
    cases = {
        "一般": "a\n```kotlin\n## T1 x\n```\nb",
        "波浪號": "a\n~~~\n## T1 x\n~~~\nb",
        "四反引號包三反引號": "a\n````md\n```kotlin\nx\n```\n## T3 x\n````\n## T9 b",
        "收尾比開頭短不算關": "a\n````\nx\n```\n## T3 x\n````\nb",
        "收尾字元不同不算關": "a\n```\nx\n~~~\n## T3 x\n```\nb",
        "收尾帶 info string 不算關(嚴格)": "a\n```\nx\n```kotlin\ny\n```\nb",
        "縮排 3 格算圍欄": "a\n   ```\n## T1 x\n   ```\nb",
        "縮排 4 格不算圍欄": "a\n    ```\n## T1 x\n    ```\nb",
        "tab 開頭不算圍欄": "a\n\t```\n## T1 x\n\t```\nb",
        "未閉合(嚴格讀不完退回寬鬆)": "a\n```\n## T1 x\n```kotlin\nb\n## T2 y",
        "未閉合到檔尾": "a\n```kotlin\n## T1 x\nb",
    }
    for name, text in cases.items():
        lines = text.split("\n")
        for keep in (False, True):   # keep_fenced 兩條路都比(代碼審 code-情境決策點窮舉 r2:原本只比 False,沒關的圍欄丟最後一行沒人抓)
            mine = [ln for _no, ln in m._visible_lines(lines, keep_fenced=keep)]
            theirs = [ln for _no, ln in lm._visible_lines(lines, keep_fenced=keep)]
            check(f"S1 圍欄判定跟 lumos 一致:{name}(keep_fenced={keep})", mine == theirs, f"check.py={mine} lumos={theirs}")


def _kt_template_sections(m, text):
    """範本檔 → {組代號: {小節標題: 小節內文}}。組的切法呼叫 check.py 的 template_sections
    (跟自檢同一條標題規則、圍欄裡的不算;代碼審 r2 架 F4),小節只看圍欄外的 `### ` 標題。
    鍵 "" 是組標題到第一個小節之間的開頭段(代碼審 code-android儀器測試範本 r2 架構對齊 F1:開頭段也走這支,
    不另外手切字串)。"""
    lines = text.splitlines()
    starts = m.template_sections(text)
    visible = {no - 1 for no, _ln in m._visible_lines(lines)}
    out = {}
    for k, (g, i) in enumerate(starts):
        end = starts[k + 1][1] if k + 1 < len(starts) else len(lines)
        nxt = next((j for j in range(i + 1, end) if j in visible and lines[j].startswith("## ")), end)
        subs, cur = {"": []}, ""
        for j in range(i + 1, nxt):
            if j in visible and lines[j].startswith("### "):
                cur = lines[j][4:].strip()
                subs[cur] = []
            else:
                subs[cur].append(lines[j])
        out[g] = {n: "\n".join(b) + "\n" for n, b in subs.items()}
    return out


def _kt_lang_fences(m, lines, lang):
    """行清單 → 語言是 lang 的圍欄內容範圍 [(第一行索引, 結尾索引不含)]。圍欄區段呼叫 check.py 的
    _fence_regions(跟 lumos 同口徑),不用成對非貪婪正則(看不見未閉合圍欄);語言照 CommonMark 取 info string
    的第一個字整字比對(```kotlinx 不算 kotlin、```kotlin title=… 算)。範本檔取某語言圍欄一律走這支
    (代碼審 r2 架構對齊 F2:原本三處各寫一份、比對方式不同)。"""
    out = []
    for a, b in m._fence_regions(lines, True)[0]:
        s = lines[a].lstrip(" ")
        info = s.lstrip(s[0]).split()
        if info and info[0] == lang:
            out.append((a + 1, b if b is not None else len(lines)))
    return out


def _kt_fence_blocks(m, body, lang):
    """內文 → 每個語言是 lang 的圍欄裡的內容(見 _kt_lang_fences)。"""
    lines = body.splitlines()
    return ["\n".join(lines[a:b]) for a, b in _kt_lang_fences(m, lines, lang)]


def _kt_kotlin_blocks(m, body):
    """小節內文 → 每個 ```kotlin 圍欄裡的程式。"""
    return _kt_fence_blocks(m, body, "kotlin")


def _kt_block_after(code, start):
    """從 code[start] 的 `{` 起配對大括號,回 (區塊內文, 結束位置);沒配到回到結尾。"""
    depth = 0
    for i in range(start, len(code)):
        if code[i] == "{":
            depth += 1
        elif code[i] == "}":
            depth -= 1
            if depth == 0:
                return code[start + 1:i], i
    return code[start + 1:], len(code)


# Turbine 1.2.1 原始碼(channel.kt、ReceiveTurbine.kt、Turbine.kt)裡失敗會丟 TurbineAssertionError
# (或等不到值時丟)的方法,收證不算斷言;〈測試〉一律推到靜止後 cancelAndConsumeRemainingEvents() 再比
_KT_TURBINE_THROWING = ("awaitItem", "awaitEvent", "awaitComplete", "awaitError", "skipItems", "expectNoEvents",
                        "expectMostRecentItem", "ensureAllEventsConsumed", "takeItem", "takeEvent", "takeComplete",
                        "takeError")
_KT_ADVANCE_RE = r"\b(?:advanceUntilIdle|runCurrent|advanceTimeBy)\("


def _kt_turbine_problems(code):
    """一段〈測試〉程式 → 問題清單:用了會丟 TurbineAssertionError 的方法;某個 `.test {` 區塊沒用
    cancelAndConsumeRemainingEvents() 收尾(區塊結束的 Unconsumed events 檢查也丟同一型別);
    cancelAndConsumeRemainingEvents() 之前同一區塊沒有推進呼叫(被測流會掛起時事件還沒發完)。"""
    import re as _re
    code = _re.sub(r"//[^\n]*", "", code)   # 註解裡說「不用 awaitComplete()」不算用了
    probs = [f"用了 {n}()" for n in _KT_TURBINE_THROWING if _re.search(r"\b" + n + r"\(", code)]
    for mt in _re.finditer(r"\.test\s*\{", code):
        block, _end = _kt_block_after(code, mt.end() - 1)
        calls = [c.start() for c in _re.finditer(r"\bcancelAndConsumeRemainingEvents\(", block)]
        if not calls:
            probs.append("有 .test { } 區塊沒用 cancelAndConsumeRemainingEvents() 收尾")
        for pos in calls:
            if not _re.search(_KT_ADVANCE_RE, block[:pos]):
                probs.append("cancelAndConsumeRemainingEvents() 之前同一區塊沒有推進(advanceUntilIdle/runCurrent/advanceTimeBy)")
    return probs

# 後半 S3:儀器與架構範本〈測試〉的禁用寫法(Projects/Android儀器測試範本與架構測試_計劃〈做法〉1、S3)。
# DetectLeaksAfterTestSuccess 在測試本體外丟 NoLeakAssertionFailedError、InstantTaskExecutorRule 讓 postValue
# 同步(壞寫法照綠)、沒包 runCatching 的 assertNoLeaks() 紅的是例外型別名、Konsist 的 assertTrue/assertFalse
# 丟 KoAssertionFailedException——收證工具 assertion_failure 照型別名判,都不算斷言失敗。
_KT_LEAK_WRAPPED_RE = r"runCatching\s*\{\s*LeakAssertions\.assertNoLeaks\(\s*\)\s*\}"


def _kt_instr_test_problems(group, code):
    """T6–T13 某〈測試〉小節的程式 → 問題清單(註解裡提到不算)。"""
    import re as _re
    code = _re.sub(r"//[^\n]*", "", code)
    probs = []
    for word in ("DetectLeaksAfterTestSuccess", "InstantTaskExecutorRule"):
        if _re.search(r"\b" + word + r"\b", code):
            probs.append(f"用了 {word}")
    total = len(_re.findall(r"\bLeakAssertions\.assertNoLeaks\(", code))
    wrapped = len(_re.findall(_KT_LEAK_WRAPPED_RE, code))
    if total > wrapped:
        probs.append("LeakAssertions.assertNoLeaks() 沒包在 runCatching { } 裡")
    if group == "T13" and _re.search(r"\.\s*assert(?:True|False)\s*[({]", code):
        probs.append("T13 用了 Konsist 的 assertTrue/assertFalse(丟 KoAssertionFailedException,改收集違規再 assertEquals)")
    return probs


def _kt_instr_test_guard_selfcheck():
    """S3 守衛自己的對照:每一道各改壞一次要報、正確寫法不報。"""
    ok = ("val leak = runCatching { LeakAssertions.assertNoLeaks() }.exceptionOrNull()\nassertNull(leak)\n"
          "// 不用 DetectLeaksAfterTestSuccess、InstantTaskExecutorRule\n")
    check("★對照★ 包 runCatching 的 assertNoLeaks、註解提到禁用字不報", _kt_instr_test_problems("T10", ok) == [],
          str(_kt_instr_test_problems("T10", ok)))
    cases = (
        ("T10", "@get:Rule val rule = DetectLeaksAfterTestSuccess()", "DetectLeaksAfterTestSuccess"),
        ("T11", "@get:Rule val r = InstantTaskExecutorRule()", "InstantTaskExecutorRule"),
        ("T10", ok + "LeakAssertions.assertNoLeaks()\n", "沒包在 runCatching"),
        ("T13", "Konsist.scopeFromProduction().classes().assertFalse { it.hasVar }", "assertTrue/assertFalse"),
        ("T13", "scope.properties().assertTrue { !it.isVar }", "assertTrue/assertFalse"),
    )
    for g, code, want in cases:
        got = _kt_instr_test_problems(g, code)
        check(f"★改壞★ {g}〈測試〉{want} 要報", any(want in x for x in got), str(got))
    check("★對照★ T12 以外的組用 kotlin.test 的 assertTrue(x) 不算 Konsist 那條",
          _kt_instr_test_problems("T9", "assertTrue(clicked)") == [], "")
    check("★對照★ T13 用 assertEquals(emptyList(), 違規) 不報",
          _kt_instr_test_problems("T13", "assertEquals(emptyList<String>(), violations)") == [], "")


# 後半 S2:範本檔的儀器批與架構測試內容檢查(章節存在之外的內容;Projects/Android儀器測試範本與架構測試_計劃 S2)
_KT_T11_API9_SUB = "測試:API-9 Fragment 畫面銷毀後"
# T12 凍結設定(驗證紀錄 E5、E13):清單不見要紅、新規則與改描述不准靜默凍結;建清單那一步兩個都臨時打開
_KT_T12_FREEZE_PROPS = ("freeze.store.default.path=src/test/resources/archunit_store",
                        "freeze.store.default.allowStoreCreation=false",
                        "freeze.store.default.allowStoreUpdate=false")
_KT_T12_INIT_PROPS = ('systemProperty("archunit.freeze.store.default.allowStoreCreation", "true")',
                      'systemProperty("archunit.freeze.store.default.allowStoreUpdate", "true")')
_KT_T12_INIT_COND = 'if (project.hasProperty("archunitFreezeInit"))'
_KT_T12_OLD_VIOLATION = "壞寫法:CO-1 資料層寫死 withContext"   # 凍結格的舊違規 TagRepository(驗證紀錄 E13 的基準)


def _kt_t12_freeze_rows_problems(mx):
    """T12〈紅綠矩陣〉內文 → 凍結格(結果欄有 StoreUpdateFailedException 或 StoreInitializationFailedException)
    的基準對不上 E13 的地方(代碼審 r2 通才 F1):E13 的清單是〈好寫法〉加舊違規 TagRepository 建的,所以凍結格的
    被測程式要帶 _KT_T12_OLD_VIOLATION;「修掉舊違規」改的是被測程式,寫在被測程式欄、而且拿掉 TagRepository;
    前導句不准再說每一格都用零違規的〈好寫法〉建清單。"""
    probs = []
    lead = mx.split("\n| ", 1)[0]
    if "每一格先用〈好寫法〉" in lead or "TagRepository" not in lead:
        probs.append("T12 矩陣前導句沒分開零違規的基準與凍結格帶舊違規 TagRepository 的基準")
    for ln in mx.splitlines():
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        if not ln.startswith("| ") or len(c) < 3 or not any(
                w in c[2] for w in ("StoreUpdateFailedException", "StoreInitializationFailedException")):
            continue
        test, prog = c[0], c[1]
        if "修掉舊違規" in test:
            probs.append(f"T12 矩陣「{test}」:修掉舊違規改的是被測程式,要寫在被測程式欄")
        elif "修掉舊違規" in prog:
            if _KT_T12_OLD_VIOLATION in prog or "TagRepository" not in prog:
                probs.append(f"T12 矩陣修掉舊違規那格的被測程式要寫明拿掉 TagRepository:{prog}")
        elif _KT_T12_OLD_VIOLATION not in prog:
            probs.append(f"T12 矩陣凍結格「{test}」的被測程式沒帶舊違規〈{_KT_T12_OLD_VIOLATION}〉(E13 的基準)")
    return probs


def _kt_instr_template_problems(m, text):
    """範本檔全文 → 問題清單:T6–T13 八節、〈Android 實驗專案骨架〉與它的三個必有字、每節〈紅綠矩陣〉、
    T12 指到 T11 的小節名、凍結設定與矩陣的 StoreUpdateFailedException 格。節的切法照 template_sections(圍欄裡的不算)。
    凍結設定只認 T12 節圍欄裡整行相等的設定(代碼審 r1 測試 F1:散文也寫了同一串字,只比整節字串時改設定行不會紅)。"""
    import re as _re
    probs = []
    lines = text.splitlines()
    heads = [i for i, ln in enumerate(lines) if ln.startswith("## ")]
    vis_set = {no - 1 for no, _ln in m._visible_lines(lines)}
    skel = [i for i in heads if i in vis_set and lines[i].strip() == "## Android 實驗專案骨架"]
    if not skel:
        probs.append("沒有〈Android 實驗專案骨架〉一節")
    else:
        i = skel[0]
        nxt = next((j for j in heads if j > i and j in vis_set), len(lines))
        body = "\n".join(lines[i:nxt])
        for w in ("sdk=34", "targetSdk = 36", "testInstrumentationRunner", "app/src/main/AndroidManifest.xml"):
            if w not in body:
                probs.append(f"骨架節缺 {w}")
    groups = _kt_template_sections(m, text)
    for k in range(6, 14):
        g = f"T{k}"
        if g not in groups:
            probs.append(f"範本檔沒有 {g} 節")   # 跟 check.py template_problems 同一句(代碼審 r1 架構對齊 F1)
            continue
        if not any(n.startswith("紅綠矩陣") for n in groups[g]):
            probs.append(f"{g} 沒有〈紅綠矩陣〉小節")
    if "T12" in groups:
        starts = m.template_sections(text)
        idx = [i for g, i in starts if g == "T12"][0]
        after = [i for g, i in starts if i > idx]
        seg = lines[idx:after[0] if after else len(lines)]
        if _KT_T11_API9_SUB not in "\n".join(seg):
            probs.append(f"T12 節缺 {_KT_T11_API9_SUB}")
        seg_text = "\n".join(seg)
        fenced = {lang: {ln.strip() for blk in _kt_fence_blocks(m, seg_text, lang) for ln in blk.splitlines()}
                  for lang in ("properties", "kotlin")}
        kotlin_codes = _kt_fence_blocks(m, seg_text, "kotlin")
        for kv in _KT_T12_FREEZE_PROPS:
            if kv not in fenced["properties"]:
                probs.append(f"T12 archunit.properties 圍欄缺 {kv}")
        # 兩個 systemProperty 只准出現在 -ParchunitFreezeInit 條件區塊裡:條件拿掉或改成 if (true) 就是常駐 true
        # (代碼審 r2 通才 F2);區塊用 _kt_block_after 配大括號
        in_cond = set()
        for code in kotlin_codes:
            for mt in _re.finditer(r"^[ \t]*" + _re.escape(_KT_T12_INIT_COND) + r"[ \t]*\{", code, _re.M):
                body, _end = _kt_block_after(code, mt.end() - 1)
                in_cond |= {ln.strip() for ln in body.splitlines()}
        for ln in _KT_T12_INIT_PROPS:
            if ln not in fenced["kotlin"]:
                probs.append(f"T12 建清單的 build.gradle.kts 片段缺 {ln}")
            elif ln not in in_cond:
                probs.append(f"T12 建清單的 {ln} 沒包在 {_KT_T12_INIT_COND} 區塊裡(會常駐 true)")
        mx12 = next((b for n, b in groups["T12"].items() if n.startswith("紅綠矩陣")), "")
        if "StoreUpdateFailedException" not in mx12:
            probs.append("T12 矩陣沒有新規則或改描述被擋的 StoreUpdateFailedException 格")
        probs += _kt_t12_freeze_rows_problems(mx12)
    if "T11" in groups and _KT_T11_API9_SUB not in groups["T11"]:
        probs.append(f"T11 沒有〈{_KT_T11_API9_SUB}〉小節")
    return probs


def t_kotlin_test_templates_content_guards():
    """[S3 的機械那一半] 範本內容的幾條規矩(代碼審 r1 折入;紅綠本身靠實驗與驗證紀錄):
    ①〈測試〉小節不用 Turbine 自己的檢查——它們失敗丟 TurbineAssertionError,收證不算斷言;
    ②每個〈好寫法:…〉〈壞寫法:…〉小節都出現在同組矩陣的「被測程式小節」欄(加了變形就要實跑進矩陣);
    ③T3 預設〈測試〉不用 viewModelScenario(Android 模組本機測試跑不起來),另一版的條件寫在節開頭;
    ④T4 矩陣有並行 401 那支抓「沒加鎖」。"""
    import re as _re
    repo = Path(GRAPHCTL).resolve().parents[1]
    m = _ktpack()
    groups = _kt_template_sections(m, (repo / _KTTPL_REL).read_text(encoding="utf-8"))
    check("範本檔讀得到 T0–T13 十四組", sorted(groups, key=lambda g: int(g[1:])) == [f"T{i}" for i in range(14)],
          str(sorted(groups)))
    # 後半 S3:T6–T13〈測試〉不用收證不算斷言的寫法
    for g in (f"T{i}" for i in range(6, 14)):
        for name, body in groups.get(g, {}).items():
            if name == "測試" or name.startswith("測試:"):
                probs = _kt_instr_test_problems(g, "\n".join(_kt_kotlin_blocks(m, body)))
                check(f"{g}〈{name}〉沒有收證不算斷言的寫法(S3)", not probs, str(probs))
    _kt_instr_test_guard_selfcheck()
    for g, subs in groups.items():
        for name, body in subs.items():
            if name == "測試" or name.startswith("測試:"):
                probs = _kt_turbine_problems("\n".join(_kt_kotlin_blocks(m, body)))
                check(f"{g}〈{name}〉Turbine 寫法收證算得到(不用會丟 TurbineAssertionError 的方法、推到靜止再一次取出)",
                      not probs, str(probs))
        mx = next((b for n, b in subs.items() if n.startswith("紅綠矩陣")), "")
        cols = {c[1].strip() for ln in mx.splitlines() if ln.startswith("| ") and "測試小節" not in ln
                for c in [ln.strip().strip("|").split("|")] if len(c) >= 3}
        for name in subs:
            if name.startswith(("好寫法:", "壞寫法:")):
                check(f"{g}〈{name}〉有進矩陣", name in cols, str(sorted(cols))[:300])
    # 守衛自己的對照(代碼審 r2 其 F3、範 F1):換名繞過、沒推進就取、沒收尾都要抓到;正確寫法不報
    ok = "x.test {\n advanceUntilIdle()\n assertEquals(a, cancelAndConsumeRemainingEvents())\n}"
    check("★對照★ 推進後一次取出的寫法不報", _kt_turbine_problems(ok) == [], str(_kt_turbine_problems(ok)))
    for n in _KT_TURBINE_THROWING:
        check(f"★改壞★ 用 {n}() 要報", any(n in p for p in _kt_turbine_problems(ok.replace("advanceUntilIdle()", f"{n}()\n advanceUntilIdle()"))), n)
    check("★改壞★ cancelAndConsumeRemainingEvents() 前沒推進要報",
          any("沒有推進" in p for p in _kt_turbine_problems("x.test {\n assertEquals(a, cancelAndConsumeRemainingEvents())\n}")), "")
    check("★改壞★ 推進寫在別的 test 區塊不算",
          any("沒有推進" in p for p in _kt_turbine_problems("a.test {\n advanceUntilIdle()\n cancelAndConsumeRemainingEvents()\n}\nb.test {\n cancelAndConsumeRemainingEvents()\n}")), "")
    check("★改壞★ .test 區塊沒收尾要報",
          any("沒用 cancelAndConsumeRemainingEvents" in p for p in _kt_turbine_problems("x.test {\n advanceUntilIdle()\n}")), "")
    t3 = groups["T3"]
    check("T3 預設〈測試〉不用 viewModelScenario", "viewModelScenario" not in t3["測試"], "")
    check("T3 另有〈測試:viewModelScenario 版〉", "測試:viewModelScenario 版" in t3, str(list(t3)))
    t4mx = next(b for n, b in groups["T4"].items() if n.startswith("紅綠矩陣"))
    check("T4 矩陣有「沒加鎖」壞寫法對並行 401 那支斷言紅",
          bool(_re.search(r"壞寫法:API-21 沒加鎖 \| concurrent_401s_refresh_once 斷言紅", t4mx)), t4mx[:300])
    # 後半 S2:儀器批與架構測試的內容檢查,真檔零問題,逐道改壞各自報(代碼審 r1 架構對齊 F1:從
    # t_kotlin_test_templates_sections 搬來——那支是 [S1] 型錄自檢,範本內容的檢查歸這支)
    real = m.TEMPLATES.read_text(encoding="utf-8")
    got = _kt_instr_template_problems(m, real)
    check("S2(後半)真範本檔:T6–T13、Android 骨架、每節矩陣、T12 指路與凍結設定都在", got == [], str(got))

    def _mut(fn):
        return _kt_instr_template_problems(m, fn(real))

    def _drop_sub(txt, group, prefix):
        lines = txt.split("\n")
        starts = m.template_sections(txt)
        gi = [i for g, i in starts if g == group][0]
        j = next(k for k in range(gi + 1, len(lines)) if lines[k].startswith("### " + prefix))
        lines[j] = "### 改名" + lines[j][4:]
        return "\n".join(lines)

    def _in_skel(txt, a, b):
        s = txt.index("## Android 實驗專案骨架")
        e = txt.index("\n## ", s + 5)
        return txt[:s] + txt[s:e].replace(a, b) + txt[e:]

    def _t12_span(txt):
        lines = txt.split("\n")
        starts = m.template_sections(txt)
        i12 = [i for g, i in starts if g == "T12"][0]
        end = next((i for _g, i in starts if i > i12), len(lines))
        return lines, i12, end

    def _in_t12_fence(txt, lang, a, b):
        """只改 T12 節裡 lang 圍欄內含 a 的行(b 是 None 就刪掉那行);散文不動。沒改到任何行就丟例外(改壞不能空轉)。"""
        lines, i12, end = _t12_span(txt)
        seg = lines[i12:end]
        hit = {k for a0, b0 in _kt_lang_fences(m, seg, lang) for k in range(a0, b0) if a in seg[k]}
        if not hit:
            raise AssertionError(f"改壞沒改到 T12 {lang} 圍欄裡含 {a!r} 的行")
        seg = [ln if k not in hit else ln.replace(a, b) for k, ln in enumerate(seg) if not (k in hit and b is None)]
        return "\n".join(lines[:i12] + seg + lines[end:])

    def _in_t12_prose(txt, a, b):
        """只改 T12 節圍欄外的行;改到的行數要大於 0(對照不能空轉)。"""
        lines, i12, end = _t12_span(txt)
        vis = {no - 1 for no, _ln in m._visible_lines(lines)}
        n = 0
        for k in range(i12, end):
            if k in vis and a in lines[k]:
                lines[k] = lines[k].replace(a, b)
                n += 1
        if not n:
            raise AssertionError(f"對照沒改到 T12 散文裡的 {a!r}")
        return "\n".join(lines)

    def _t12_prose_line(txt, line):
        """在 T12 標題下一行插一段散文。"""
        lines, i12, _end = _t12_span(txt)
        return "\n".join(lines[:i12 + 1] + ["", line] + lines[i12 + 1:])

    _cre = "freeze.store.default.allowStoreCreation=false"
    _upd = "freeze.store.default.allowStoreUpdate=false"
    _path = "freeze.store.default.path=src/test/resources/archunit_store"
    _init_upd = 'systemProperty("archunit.freeze.store.default.allowStoreUpdate", "true")'
    _init_cre = 'systemProperty("archunit.freeze.store.default.allowStoreCreation", "true")'
    _init_if = 'if (project.hasProperty("archunitFreezeInit")) {'
    _init_task = "tasks.withType<Test>().configureEach {"
    _t12_base = "好寫法+壞寫法:CO-1 資料層寫死 withContext"
    _t12_fix = "好寫法(修掉舊違規:被測程式拿掉 `TagRepository`)"
    muts = (
        ("拿掉 ## T9 標題", lambda x: x.replace("\n## T9 ", "\n## X9 ", 1), "範本檔沒有 T9 節"),
        ("骨架節標題改名", lambda x: x.replace("\n## Android 實驗專案骨架\n", "\n## Android 骨架\n", 1), "沒有〈Android 實驗專案骨架〉"),
        ("骨架節拿掉 sdk=34", lambda x: _in_skel(x, "sdk=34", "sdk=33"), "骨架節缺 sdk=34"),
        ("骨架節拿掉 targetSdk = 36", lambda x: _in_skel(x, "targetSdk = 36", "targetSdk = 35"), "骨架節缺 targetSdk = 36"),
        ("T8 矩陣改名", lambda x: _drop_sub(x, "T8", "紅綠矩陣"), "T8 沒有〈紅綠矩陣〉"),
        ("T11 小節改名", lambda x: x.replace("### " + _KT_T11_API9_SUB, "### 測試:API-9 Fragment", 1), "T11 沒有"),
        # 代碼審 r1 測試 F1:凍結設定只改 properties 圍欄那一行(散文照留)也要報
        ("T12 圍欄裡 allowStoreCreation 改成 true", lambda x: _in_t12_fence(x, "properties", _cre, _cre.replace("false", "true")), _cre),
        ("T12 圍欄裡刪掉 allowStoreCreation 那行", lambda x: _in_t12_fence(x, "properties", _cre, None), _cre),
        ("T12 圍欄裡刪掉 path 那行", lambda x: _in_t12_fence(x, "properties", _path, None), _path),
        ("T12 圍欄裡 path 改到模組根", lambda x: _in_t12_fence(x, "properties", _path, "freeze.store.default.path=archunit_store"), _path),
        # 代碼審 r1 範本丙 F1:allowStoreUpdate=false 擋新規則與改描述被靜默凍結(驗證紀錄 E13)
        ("T12 圍欄裡 allowStoreUpdate 改成 true", lambda x: _in_t12_fence(x, "properties", _upd, _upd.replace("false", "true")), _upd),
        ("T12 圍欄裡刪掉 allowStoreUpdate 那行", lambda x: _in_t12_fence(x, "properties", _upd, None), _upd),
        ("T12 建清單片段拿掉 allowStoreUpdate 那行", lambda x: _in_t12_fence(x, "kotlin", _init_upd, None), _init_upd),
        ("T12 建清單片段拿掉 allowStoreCreation 那行", lambda x: _in_t12_fence(x, "kotlin", _init_cre, None), _init_cre),
        ("T12 圍欄那行搬到散文", lambda x: _t12_prose_line(_in_t12_fence(x, "properties", _cre, None), f"`{_cre}`"), _cre),
        ("T12 設定行搬進 build.gradle.kts 圍欄", lambda x: _in_t12_fence(_in_t12_fence(x, "properties", _upd, None),
                                                                 "kotlin", _init_upd, _init_upd + "\n" + _upd), _upd),
        ("T12 矩陣拿掉 StoreUpdateFailedException 的格", lambda x: _in_t12_prose(x, "StoreUpdateFailedException", "StoreFailed"),
         "StoreUpdateFailedException"),
        # 代碼審 r2 通才 F2:兩個 systemProperty 要包在 -ParchunitFreezeInit 條件裡,常駐 true 等於沒設 false
        ("T12 建清單條件改成 if (true)", lambda x: _in_t12_fence(x, "kotlin", _init_if, "if (true) {"), "沒包在"),
        ("T12 建清單條件改成別的屬性", lambda x: _in_t12_fence(x, "kotlin", _init_if, 'if (project.hasProperty("other")) {'),
         "沒包在"),
        ("T12 建清單拿掉條件(只剩大括號)", lambda x: _in_t12_fence(x, "kotlin", _init_if, "run {"), "沒包在"),
        ("T12 allowStoreUpdate 那行搬到條件外", lambda x: _in_t12_fence(_in_t12_fence(x, "kotlin", _init_upd, None), "kotlin",
                                                                  _init_task, _init_task + "\n    " + _init_upd), "沒包在"),
        # 代碼審 r2 通才 F1:凍結格的基準是〈好寫法〉加舊違規 TagRepository(驗證紀錄 E13)
        ("T12 凍結格的被測程式改回只有好寫法", lambda x: _in_t12_prose(x, f"| {_t12_base} |", "| 好寫法 |"), "沒帶舊違規"),
        ("T12 修掉舊違規寫回測試欄", lambda x: _in_t12_prose(x, f"| 測試 | {_t12_fix} |", "| 測試+修掉舊違規 `TagRepository` | 好寫法 |"),
         "要寫在被測程式欄"),
        ("T12 修掉舊違規那格被測程式還帶 TagRepository", lambda x: _in_t12_prose(x, f"| 測試 | {_t12_fix} |",
                                                                      f"| 測試 | {_t12_fix}+壞寫法:CO-1 資料層寫死 withContext |"),
         "要寫明拿掉 TagRepository"),
        ("T12 矩陣前導句改回每一格零違規", lambda x: _in_t12_prose(x, "前七格先用〈好寫法〉", "每一格先用〈好寫法〉"), "前導句"),
    )
    for name, fn, want in muts:
        g2 = _mut(fn)
        check(f"★改壞★ {name} 要報", any(want in s for s in g2), str(g2))
    # 代碼審 r2 架構對齊 F2:圍欄語言照 CommonMark info string 第一個字比對,三處同一支(_kt_fence_blocks)
    demo = "```kotlinx\na\n```\n```kotlin title=x\nb\n```\n~~~ properties\nc\n~~~\n```\nd\n```\n"
    check("圍欄語言取第一個字:kotlinx 不算 kotlin、帶註記的 kotlin 算", _kt_fence_blocks(m, demo, "kotlin") == ["b"],
          str(_kt_fence_blocks(m, demo, "kotlin")))
    check("圍欄語言取第一個字:波浪號圍欄、前置空白的 properties 算", _kt_fence_blocks(m, demo, "properties") == ["c"],
          str(_kt_fence_blocks(m, demo, "properties")))
    titled = _in_t12_fence(real, "kotlin", _init_task, _init_task)   # 先確定建清單那個圍欄在
    tl = titled.split("\n")
    k = next(i for i, ln in enumerate(tl) if ln.strip() == _init_task)
    k0 = max(i for i in range(k) if tl[i].strip() == "```kotlin")
    tl[k0] = '```kotlin title="app/build.gradle.kts"'
    titled = "\n".join(tl).replace("```properties\n# app/src/test", "```properties title=x\n# app/src/test", 1)
    check("★對照★ T12 圍欄的語言標籤帶註記照樣認得、不報", titled != real and _kt_instr_template_problems(m, titled) == [],
          str(_kt_instr_template_problems(m, titled)))
    # 對照:散文裡的設定字串改掉、圍欄照舊,不報(判的是圍欄裡的設定行,不是散文)
    prose_only = _in_t12_prose(real, _cre, "allowStoreCreation 設成 false")
    check("★對照★ 只改 T12 散文裡的設定字串、圍欄照舊不報", _kt_instr_template_problems(m, prose_only) == [],
          str(_kt_instr_template_problems(m, prose_only)))
    # 骨架必有字只在骨架節裡算:同一個字只出現在別的節時要報
    sk = real.index("## Android 實驗專案骨架")
    sk_end = real.index("\n## ", sk + 5)
    moved = real[:sk] + real[sk:sk_end].replace("testInstrumentationRunner", "instrumentationRunner") + real[sk_end:]
    g3 = _kt_instr_template_problems(m, moved)
    check("★改壞★ testInstrumentationRunner 只出現在骨架節以外要報", any("testInstrumentationRunner" in s for s in g3), str(g3))
    # 骨架沒列 Manifest 時照抄會停在 processDebugMainManifest(代碼審 r1 修補時實跑發現)
    no_mf = real[:sk] + real[sk:sk_end].replace("app/src/main/AndroidManifest.xml", "app/src/main/x.xml") + real[sk_end:]
    g4 = _kt_instr_template_problems(m, no_mf)
    check("★改壞★ 骨架節拿掉 AndroidManifest.xml 要報", any("AndroidManifest.xml" in s for s in g4), str(g4))
    # 代碼審 r1 範本甲 F1、範本乙 F1/F2、範本丙 F2:範本說法跟實跑結果對齊
    _kt_instr_wording_selfcheck(m, real)
    # 代碼審 r2 通才 F4:計劃與驗證紀錄跟範本對齊
    plan = (repo / _KT_INSTR_PLAN_REL).read_text(encoding="utf-8")
    ver = (repo / _KT_INSTR_VER_REL).read_text(encoding="utf-8")
    got = _kt_instr_records_problems(m, real, plan, ver)
    check("計劃 T4 補 Ktor 列、驗證紀錄 S4 總格數與 T12 格數跟範本對齊", got == [], str(got))
    for name, p2, v2, want in (
        ("驗證紀錄 T12 格數少算 E13 那四格", plan, _re.sub(r"T12 \d+ 格", "T12 7 格", ver, count=1), "T12 格數"),
        ("驗證紀錄總格數沒跟著加", plan, _re.sub(r"\d+ 格全部", "61 格全部", ver, count=1), "總格數"),
        ("計劃 T4 補 Ktor 列寫回純 JVM", _re.sub(r"(?m)^(\| T4 補 Ktor \|.*\| )[^|]*\|$", r"\1純 JVM(前半骨架) |", plan, count=1),
         ver, "T4 補 Ktor"),
    ):
        check(f"★對照★ {name}:改壞真的改到", (p2, v2) != (plan, ver), name)
        g5 = _kt_instr_records_problems(m, real, p2, v2)
        check(f"★改壞★ {name} 要報", any(want in x for x in g5), str(g5))

def _kt_instr_wording_problems(m, text):
    """範本檔全文 → 說法跟驗證紀錄對不上的地方(代碼審 r1 範本甲 F1、範本乙 F1/F2、範本丙 F2;r2 通才 F3)。
    T9、T11、T12 開頭取自 _kt_template_sections 的 "" 鍵(圍欄裡的 ### 不算小節標題);檔頭取到第一個圍欄外的
    `## `,不手切字串。"""
    import re as _re
    probs = []
    # 檔頭 = 第一個圍欄外 `## ` 標題之前;圍欄判定走 check.py 的 _visible_lines(跟 _kt_template_sections 同口徑)
    lines = text.splitlines()
    first_h2 = next((no - 1 for no, ln in m._visible_lines(lines) if ln.startswith("## ")), len(lines))
    head = "\n".join(lines[:first_h2])
    if not _re.search(r"T4 的 Ktor 小節[^。]*Android", head):
        probs.append("檔頭沒把 T4 的 Ktor 小節寫進 Android 模組實跑的那一半")
    groups = _kt_template_sections(m, text)
    t9 = groups.get("T9", {})
    intro = t9.get("", "")
    n_said = _re.search(r"〈測試〉(\d+) 支在 Robolectric", intro)
    n_real = len(_re.findall(r"@Test\b", "\n".join(_kt_kotlin_blocks(m, t9.get("測試", "")))))
    if not n_said or int(n_said.group(1)) != n_real:
        probs.append(f"T9 開頭寫的〈測試〉支數跟〈測試〉小節的 @Test 數({n_real})不一致")
    t9code = "\n".join("\n".join(_kt_kotlin_blocks(m, b)) for b in t9.values())
    if "等不到 idle" in t9code:
        probs.append("T9 程式註解還說自動推進會等不到 idle(1.11 實測兩邊都綠)")
    s17 = next((ln for ln in groups.get("T11", {}).get("", "").splitlines() if ln.startswith("- STATE-17")), "")
    if "總共看到兩筆" in s17 or "通知一次" not in s17:
        probs.append("T11 STATE-17 說明要寫「通知一次、內容兩筆」")
    # 代碼審 r2 通才 F3:改描述時 ArchUnit 另存一份、舊描述的條目留著(驗證紀錄 E13),清單不是只會縮小
    t12 = groups.get("T12", {}).get("", "")
    if "清單只能縮小" in t12:
        probs.append("T12 開頭還寫「清單只能縮小」(改描述時清單會多一份新描述的,E13)")
    if "舊描述" not in t12 or "一起刪" not in t12:
        probs.append("T12 開頭沒寫改描述時要把舊描述的清單條目與檔案一起刪")
    if "新增的違規" not in t12:
        probs.append("T12 開頭沒提醒帶 -ParchunitFreezeInit 那次的清單差異要特別看新增的違規")
    return probs


_KT_INSTR_PLAN_REL = Path("docs") / "lumos-toolchain-knowledge" / "Projects" / "Android儀器測試範本與架構測試_計劃.md"
_KT_INSTR_VER_REL = (Path("docs") / "lumos-toolchain-knowledge" / "Verification"
                     / "2026-11-06_Android儀器測試範本與架構測試實跑.md")


def _kt_instr_records_problems(m, tpl, plan, ver):
    """範本檔、計劃、驗證紀錄全文 → 計劃與驗證紀錄跟範本對不上的地方(代碼審 r2 通才 F4):驗證紀錄 S4 的 T12 格數
    等於範本 T12 矩陣列數、S4 總格數等於各組加總;計劃〈做〉表 T4 補 Ktor 列寫 Android app 模組,不寫純 JVM。"""
    import re as _re
    probs = []
    mx = next((b for n, b in _kt_template_sections(m, tpl).get("T12", {}).items() if n.startswith("紅綠矩陣")), "")
    n12 = sum(1 for ln in mx.splitlines() if ln.startswith("| ") and "測試小節" not in ln)
    s4 = next((ln for ln in ver.splitlines() if ln.startswith("- **S4 矩陣**")), "")
    if f"T12 {n12} 格" not in s4:
        probs.append(f"驗證紀錄 S4 的 T12 格數不是範本 T12 矩陣的 {n12} 格")
    total = _re.search(r"(\d+) 格全部", s4)
    parts = [int(x) for x in _re.findall(r"T\d+(?: Ktor)? (\d+) 格", s4)]
    if not total or int(total.group(1)) != sum(parts):
        probs.append(f"驗證紀錄 S4 總格數跟各組加總({sum(parts)})不一致")
    row = next((ln for ln in plan.splitlines() if ln.startswith("| T4 補 Ktor |")), "")
    last = row.strip().strip("|").split("|")[-1]
    if "純 JVM(前半骨架)" in last or "Android app 模組" not in last:
        probs.append(f"計劃〈做〉表 T4 補 Ktor 列要寫 Android app 模組的本機單元測試:{last.strip()}")
    return probs


def _kt_instr_wording_selfcheck(m, real):
    got = _kt_instr_wording_problems(m, real)
    check("真範本檔:檔頭實跑環境、T9 支數、TEST-29 註解、STATE-17 說法跟實跑對齊", got == [], str(got))
    cases = (
        ("檔頭的 T4 Ktor 拿掉", lambda x: x.replace("T4 的 Ktor 小節", "T4 Ktor", 1), "檔頭"),
        ("T9 支數寫錯", lambda x: __import__("re").sub(r"〈測試〉\d+ 支在 Robolectric", "〈測試〉9 支在 Robolectric", x, count=1), "T9 開頭"),
        ("TEST-29 註解改回等不到 idle", lambda x: x.replace("// 錯的寫法:", "// 錯的寫法:測試等不到 idle;", 1), "等不到 idle"),
        ("STATE-17 改回總共看到兩筆", lambda x: x.replace("通知一次", "總共看到兩筆", 1), "STATE-17"),
        # 代碼審 r2 通才 F3:改描述時舊條目留著、新描述另存(驗證紀錄 E13),「只能縮小」不成立
        ("T12 改回清單只能縮小", lambda x: x.replace("清單裡的違規只准變少", "清單只能縮小", 1), "清單只能縮小"),
        ("T12 拿掉刪舊描述條目那句", lambda x: x.replace("與它指的清單檔一起刪", "留著", 1), "舊描述"),
        ("T12 拿掉特別看新增的違規", lambda x: x.replace("特別看清單裡新增的違規", "照常看", 1), "新增的違規"),
    )
    for name, fn, want in cases:
        bad = fn(real)
        check(f"★對照★ {name}:改壞真的改到", bad != real, name)
        g = _kt_instr_wording_problems(m, bad)
        check(f"★改壞★ {name} 要報", any(want in x for x in g), str(g))
    # 代碼審 r2 架構對齊 F1:T9、T11 開頭取自 _kt_template_sections(圍欄裡的 ### 不算小節標題),不手切字串
    for g, want in (("T9", "T9 開頭"), ("T11", "STATE-17")):
        lines = real.split("\n")
        hi = next(i for i, ln in enumerate(lines) if ln.startswith(f"## {g} "))
        fenced_h3 = "\n".join(lines[:hi + 1] + ["", "```", "### 圍欄裡的假標題", "```"] + lines[hi + 1:])
        got = _kt_instr_wording_problems(m, fenced_h3)
        check(f"★對照★ {g} 開頭圍欄裡的 ### 不算小節標題、不報", not any(want in x for x in got), str(got))
    # 檔頭也不手切字串:圍欄裡的 `## ` 不算檔頭結束(手切 split("\n## ") 會在這裡截斷、漏掉後面的 Ktor 句而誤報)
    lines = real.split("\n")
    fenced_h2 = "\n".join(lines[:1] + ["", "```md", "## 圍欄裡的假組標題", "```"] + lines[1:])
    got = _kt_instr_wording_problems(m, fenced_h2)
    check("★對照★ 檔頭圍欄裡的 ## 不算檔頭結束、不報", not any("檔頭" in x for x in got), str(got))

def t_kotlin_catalog_c_rows_batch_resolved():
    """[S2;後半 S1] 型錄 68 列 C 列的「行為測試或正向約束=」值只准是範本 T0–T13、「未接(儀器批)」、
    「不接(代碼審或真機)」或「未接(停用)」(2026-11-09 停用的列),沒有「批五」與兩個作廢值;各值的列數與各範本組的列號等於計劃〈範圍〉。"""
    m = _ktpack()
    rows = m.main_rows()   # 主表與批次值的讀法都呼叫 check.py,不另抄(代碼審 r2 架 F1、F3)
    c_rows = {r: c for r, c in rows.items() if "C" in c[6]}
    check("S2 型錄級含 C 的列是 68 列", len(c_rows) == 68, str(len(c_rows)))
    vals = {r: m.behavior_value(c[9]) for r, c in c_rows.items()}
    check("S2 不再出現「批五」", not [r for r, v in vals.items() if v == "批五"], str([r for r, v in vals.items() if v == "批五"]))
    allowed = {f"範本 T{i}" for i in range(14)} | set(_KT_UNWIRED)
    check("S2 每列的值都在允許清單裡", not {r: v for r, v in vals.items() if v not in allowed},
          str({r: v for r, v in vals.items() if v not in allowed}))
    for g, want in _KT_TEMPLATE_GROUPS.items():
        got = {r for r, v in vals.items() if v == f"範本 {g}"}
        check(f"S2 範本 {g} 的列等於計劃〈做〉表那一組", got == want, f"多 {sorted(got - want)} 少 {sorted(want - got)}")
    for v, want in _KT_UNWIRED.items():
        got = {r for r, x in vals.items() if x == v}
        check(f"S2 {v} 的列等於計劃〈不做〉清單({len(want)} 列)", got == want, f"多 {sorted(got - want)} 少 {sorted(want - got)}")
    n_tpl = sum(len(v) for v in _KT_TEMPLATE_GROUPS.values())
    check(f"S1 範本 {n_tpl} 列(計劃〈範圍〉:前半 32、T4 補 1、T6–T11 共 25、T12 1、T13 1,扣實驗移出的)",
          sum(1 for v in vals.values() if v and v.startswith("範本 ")) == n_tpl
          and n_tpl + sum(len(v) for v in _KT_UNWIRED.values()) == 68, str(n_tpl))
    for old in _KT_RETIRED_VALUES:
        check(f"S1 不再出現「{old}」", not [r for r, v in vals.items() if v == old], str([r for r, v in vals.items() if v == old]))
    # 預期值表逐列抽查(前半與後半)
    for rid, v in (("TEST-4", "範本 T0"), ("PERF-1", "不接(代碼審或真機)"), ("DATA-19", "範本 T6"),
                   ("API-9", "範本 T12"), ("UI-39", "範本 T13"), ("API-30", "範本 T4"),
                   ("CO-5", "不接(代碼審或真機)")):
        check(f"S2 {rid} 通電批次含「行為測試或正向約束={v}」", f"行為測試或正向約束={v}" in c_rows[rid][9], c_rows[rid][9])
    # 接電方式欄不動:形狀類仍要有告警或正向約束(型錄格式檢查的要求)
    check("S2 C 列的接電方式欄照舊含「行為測試或正向約束」", all("行為測試或正向約束" in c[8] for c in c_rows.values()), "")


_KT_UI39_OLD_STD = "`val` 欄位 + `@Immutable`/`@Stable`,或穩定設定檔"   # 改 UI-39 前好寫法欄的舊說法


def _kt_ui39_problems(rows, io):
    """[後半 S6] 型錄主表列與〈輸入與口徑〉內文 → 問題清單。真檔與改壞的資料跑同一組判準
    (代碼審 r1 測試 F3:改壞對照要拿改壞後的資料跑這裡,不是只比對舊字串)。"""
    probs = []
    ui = rows["UI-39"]
    conseq, std = ui[4], ui[3]
    if "強跳過" not in conseq:
        probs.append("UI-39 後果欄沒提強跳過")
    if "===" not in conseq:
        probs.append("UI-39 後果欄沒提實例相等比較(===)")
    if not ("外部模組型別" in conseq and "輕微多餘重組、不判" in conseq):
        probs.append("UI-39 後果欄沒寫外部模組型別「輕微多餘重組、不判」")
    # 代碼審 r1 測試 F4:`===` 是官方頁原文,只有「畫面被跳過、不更新」是推論
    if "從 `===` 推論" in conseq or "推論" not in conseq or "官方頁原文" not in conseq:
        probs.append("UI-39 後果欄要寫明 === 是官方頁原文、只有畫面不更新那一半是推論")
    for col, label in ((1, "名稱"), (2, "壞寫法")):
        if "外部模組型別" in ui[col] or "java.time" in ui[col]:
            probs.append(f"UI-39 {label}欄還提外部模組型別或 java.time")
    # 代碼審 r1 測試 F2:好寫法欄跟另三欄一起改,改回舊說法(直接標 @Immutable)要報
    if not ("唯讀集合" in std and "copy(" in std and "外部模組型別" in std) or _KT_UI39_OLD_STD in std:
        probs.append("UI-39 好寫法欄沒寫「val 加唯讀集合、copy 產新實例、外部模組型別才考慮 @Immutable」")
    if "https://developer.android.com/develop/ui/compose/performance/stability/strongskipping" not in ui[11]:
        probs.append("UI-39 來源欄沒有強跳過頁網址")
    if "https://dagger.dev/hilt/android-entry-point" not in rows["ARCH-56"][11]:
        probs.append("ARCH-56 來源欄沒有 dagger.dev 網址")
    for old in _KT_RETIRED_VALUES:
        if old in io:
            probs.append(f"〈輸入與口徑〉還寫「{old}」")
    return probs


def t_kotlin_catalog_instrumented_batch_notes():
    """[後半 S6] 型錄內容:UI-39 後果欄提到強跳過與實例相等、外部模組型別「輕微多餘重組、不判」,名稱與壞寫法欄
    不再提外部模組型別與 java.time,好寫法欄是 val 加唯讀集合與 copy,來源欄有強跳過頁網址;〈輸入與口徑〉不再寫
    兩個作廢值;ARCH-56 來源欄有 dagger.dev。判準抄自 Projects/Android儀器測試範本與架構測試_計劃 S6 與預期值表。"""
    m = _ktpack()

    def _io(mm):
        cat = mm.CATALOG.read_text(encoding="utf-8")
        i = cat.index("## 輸入與口徑")
        return cat[i:cat.index("\n## ", i + 5)]
    got = _kt_ui39_problems(m.main_rows(), _io(m))
    check("S6 真型錄:UI-39 四欄、來源、ARCH-56 來源、〈輸入與口徑〉都對", got == [], str(got))
    ui = m.main_rows()["UI-39"]
    # 改壞對照:改壞後的資料跑同一組判準,各自報(證明不是讀錯欄、也不是空轉)
    cases = (
        ("後果欄改回舊說法", ui[4], "不可跳過,多餘重組", "後果欄沒提強跳過"),
        ("好寫法欄改回舊說法", ui[3], _KT_UI39_OLD_STD, "好寫法欄"),
        ("後果欄把 === 也標成推論", "官方頁原文", "官方頁沒逐字寫", "只有畫面不更新那一半是推論"),
        ("來源欄拿掉強跳過頁", "https://developer.android.com/develop/ui/compose/performance/stability/strongskipping",
         "https://example.invalid/x", "強跳過頁網址"),
    )
    for name, old, new, want in cases:
        m2 = _ktpack(copy=True)
        before = m2.CATALOG.read_text(encoding="utf-8")
        _ktpack_edit(m2.CATALOG, old, new)
        check(f"★對照★ {name}:改壞真的改到型錄", m2.CATALOG.read_text(encoding="utf-8") != before, name)
        g2 = _kt_ui39_problems(m2.main_rows(), _io(m2))
        check(f"★改壞★ {name} 要報", any(want in x for x in g2), str(g2))

def t_kotlin_test_templates_linked():
    """[S5] 指路:kotlin-idioms SKILL.md 開頭段、測試品質標準〈Android 本機單元測試的驗收標準〉的協程與 Flow
    兩小段、型錄〈輸入與口徑〉,各有一句提到 test-templates.md。"""
    repo = Path(GRAPHCTL).resolve().parents[1]
    skill = (repo / "skills" / "kotlin-idioms" / "SKILL.md").read_text(encoding="utf-8")
    body = skill.split("\n---\n", 1)[1] if skill.startswith("---") else skill
    first_para = next(p for p in body.split("\n\n") if p.strip() and not p.lstrip().startswith("#"))
    check("S5 SKILL.md 開頭段提到 test-templates.md", "test-templates.md" in first_para, first_para[:200])
    # 代碼審 r1 甲 F3:連結目標要真的存在(打錯字的連結不算指到)
    import re as _re
    targets = _re.findall(r"\]\(([^)\s]*test-templates\.md)\)", first_para)
    check("S5 SKILL.md 開頭段有指到範本檔的連結,而且目標檔存在",
          bool(targets) and all((repo / "skills" / "kotlin-idioms" / t).is_file() for t in targets), str(targets))
    std = (repo / "skills" / "lumos-project-notes" / "commands" / "test-quality-standard.md").read_text(encoding="utf-8")
    sec = std[std.index("### Android 本機單元測試的驗收標準"):]
    sec = sec[:sec.index("\n### ", 5)] if "\n### " in sec[5:] else sec
    co = sec[sec.index("- **協程**"):sec.index("- **Flow**")]
    fl = sec[sec.index("- **Flow**"):sec.index("- **斷言與命名**")]
    check("S5 測試品質標準〈協程〉小段提到 test-templates.md", "test-templates.md" in co, co[-300:])
    check("S5 測試品質標準〈Flow〉小段提到 test-templates.md", "test-templates.md" in fl, fl[-300:])
    # 指路句要真的寫出那兩個坑,不是只留檔名
    co_ptr = next((ln for ln in co.splitlines() if "test-templates.md" in ln), "")
    fl_ptr = next((ln for ln in fl.splitlines() if "test-templates.md" in ln), "")
    check("S5 協程指路句寫出「backgroundScope 的工作 advanceUntilIdle 不推,用 runCurrent」",
          all(w in co_ptr for w in ("backgroundScope", "advanceUntilIdle", "runCurrent")), co_ptr)
    check("S5 Flow 指路句寫出 TurbineAssertionError 收證不算斷言、改用 cancelAndConsumeRemainingEvents",
          all(w in fl_ptr for w in ("TurbineAssertionError", "cancelAndConsumeRemainingEvents")), fl_ptr)
    # 甲 F3:同段既有「錯誤用 awaitError() 收」那句要跟新句對齊,不能各說各的
    old_turbine = next((ln for ln in fl.splitlines() if "錯誤用 `awaitError()` 收" in ln), "")
    check("S5 Flow 段舊的 Turbine 建議句也指到不算斷言的那件事", "TurbineAssertionError" in old_turbine or "awaitEvent" in old_turbine, old_turbine)
    # 丙 F1:畫面重建那條不能再無條件叫人用 ViewModelScenario(Android 模組本機測試跑不起來)
    rec = next((ln for ln in sec.splitlines() if "畫面重建與程序被回收" in ln), "")
    check("S5 〈畫面重建與程序被回收〉寫明 Android 模組照官方「用測試值建新的 SavedStateHandle」",
          "Android 模組的本機單元測試照官方「用測試值建新的 SavedStateHandle」" in rec, rec)
    check("S5 〈畫面重建與程序被回收〉寫明 ViewModelScenario 只在純 JVM 或 KMP 用", "只在純 JVM 或 KMP" in rec, rec)
    cat = (repo / _KTCAT_REL).read_text(encoding="utf-8")
    i = cat.index("## 輸入與口徑")
    io = cat[i:cat.index("\n## ", i + 5)]
    check("S5 型錄〈輸入與口徑〉提到範本檔", "skills/kotlin-idioms/test-templates.md" in io, io[:200])
    # 後半 S7:Room 升級條指到範本 T6;本機單元測試驗收標準有一句提到範本 T7–T11 與 sdk=34
    room = std[std.index("### Android 資料層(Room)的撰寫補充"):]
    room = room[:room.index("\n### ", 5)]
    upg = next((ln for ln in room.splitlines() if ln.startswith("- **升級**")), "")
    check("S7(後半)Room〈升級〉條提到範本 T6", "範本 T6" in upg, upg[-300:])
    # 代碼審 r1 架構對齊 F2:照既有「照抄起手:…(Tx 節)」格式,骨架細節(sdk=34)指到骨架節、不重抄
    ptr = [ln for ln in sec.splitlines() if "照抄起手:" in ln and "(T7–T11 節" in ln]
    check("S7(後半)〈Android 本機單元測試的驗收標準〉有一句「照抄起手:…(T7–T11 節…)」", len(ptr) == 1, sec[-400:])
    check("S7(後半)那句指到範本〈Android 實驗專案骨架〉、不重抄 sdk=34",
          bool(ptr) and "Android 實驗專案骨架" in ptr[0] and "sdk=34" not in ptr[0], str(ptr))
    check("S5 型錄指的範本檔存在", (repo / "skills" / "kotlin-idioms" / "test-templates.md").is_file(), "")


def t_lint_new_astgrep_kotlin_two_files():
    """[S4] 照範本宣告真的規則包、一次提交改兩支 kt 檔,其中一支新增一處 `response.body()!!`、
    基準版另一支已有一處時,新增告警閘只擋新增那一處,訊息帶型錄編號。用真的 ast-grep(CI 一定有)。"""
    import re
    import shlex as _shlex
    sg = _ktpack_sg()
    m = _lng_module()
    pack = Path(GRAPHCTL).resolve().parents[1] / _KTPACK_REL / "sgconfig.yml"
    if not sg:
        check("S4 靜態那半:範本指向的規則包設定存在", pack.is_file(), str(pack))
        print("  (本機沒有 ast-grep,只跑了靜態那半;CI 裝了 0.51.1 會跑)")
        return
    root, git = _lng_repo("gctl-lnkt-")
    cmd = f"{_shlex.quote(sg)} scan --config {_shlex.quote(str(pack))} --format sarif {{LINT_FILES}} > {{LINT_SARIF_OUT}}"
    _lng_declare(root, [cmd], ext="kt")
    src = root / "app" / "src" / "main" / "kotlin"
    src.mkdir(parents=True, exist_ok=True)
    old = ("suspend fun loadUser(api: Api): User {\n    val response = api.user()\n"
           "    return response.body()!!\n}\n")
    (src / "A.kt").write_text(old, encoding="utf-8")
    (src / "B.kt").write_text("fun ok() = 1\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "base")
    base = git("rev-parse", "HEAD").stdout.strip()
    (src / "A.kt").write_text(old + "\nfun touched() = 2\n", encoding="utf-8")
    (src / "B.kt").write_text("fun ok() = 1\n\nsuspend fun loadFeed(api: Api): Feed {\n"
                              "    val response = api.feed()\n    return response.body()!!\n}\n", encoding="utf-8")
    git("add", "-A"); git("commit", "-m", "新增一處")
    v = m._lint_new_verdict(root, f"{base}..HEAD")
    files = sorted(c["file"] for c in v["new"])
    check("S4 擋下", v["blocked"] is True, str(v.get("reason")))
    check("S4 只擋新增那一處(B.kt),基準版已有的 A.kt 不擋", files == ["app/src/main/kotlin/B.kt"], str(files))
    check("S4 訊息帶型錄編號", all(re.match(r"\[[A-Z]+-\d+\]", c.get("message") or "") for c in v["new"]), str(v["new"][:1]))
    check("★對照★ 命令真的跑了(不是環境不可用放行)", v["ran"] and not v["autopass"], str(v.get("autopass_reason")))
