# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_110_choice_layer:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──

# ── 選擇點判讀誤報修補:旁證與人工驗處置(Projects/選擇點判讀誤報修補_計劃 範圍 2 到 5、S2 到 S6、S8)──
_CKLS_HOME = """---
type: system
status: doing
about_code:
  - {code}
summary: |-
  KEY:★INVARIANT★ 比較用全等,內容一樣但不是同一個實例要判成不同
  KEY:(登入)★CHECKPOINT★ 先驗證身分再顯示結果,沒驗過的不顯示
  WHY:選全等因為兩個實例要分得開才對 [出處:試用] [因:實例不同] [不選:另開一層]
  PITFALL:別用雙等號比較兩個實例 [出處:試用] [根因:雙等號比內容] [test:alphaCase]
  RULE:空清單一律顯示提示文字而不是空白 [依據:人] [since:2026-12-01] [retire:人裁] [until:2027-01-01]
    [status:superseded] [被取代:另一條]
  FACT:每日報表在凌晨三點產生 [來源:人工] [confirmed:2026-12-01]
decisions:
{decs}---
# 選擇
"""
_CKLS_D1 = ("  - id: d1\n    content: 比較兩個物件時用全等,同內容不同實例判成不同\n    context: 先前用雙等號讓不同實例被當成同一個\n"
            "    why_chosen: 全等才分得開兩個實例\n    decided: 2026-12-01\n    valid: true\n")
_CKLS_D2 = "  - id: d2\n    content: 空輸入時直接回傳空清單而不去查詢\n    context: 查詢很貴\n    why_chosen: 省一次查詢\n    decided: 2026-12-02\n    valid: true\n"
_CKLS_DX = "  - id: d9\n    content: 已作廢的舊決定不該出現在旁證\n    decided: 2026-11-01\n    valid: false\n"
_CKLS_D3 = "  - id: d3\n    content: 重試最多三次之後就放棄並顯示錯誤訊息\n    decided: 2026-12-03\n    valid: true\n"
_CKLS_V1 = """---
type: verification
status: done
system_refs:
  - "[[Systems/選擇]]"
---
# 驗證

第 1 層 這是驗證正文判讀過的東西
"""
_CKLS_MSG_A = "修正比較改用全等,同內容不同實例要分開判斷"
_CKLS_HOME_REL = "Systems/選擇.md"


def _ckls_git(root, *a):
    return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True)


def _ckls_setup(n, beh, home=None, msg=_CKLS_MSG_A, more=(), extra=None, clauses=_CKL_CLAUSES):
    """旁證現場:_ck_repo 的 feat/sit 那筆提交(改 Vm.kt)說明改成 msg、家節點換成 home、more 依序再提交 [(檔, 說明)…];跑 choice-kill、choice-layer --template
    → (root, fake, 清單編號, template 結果, 改 Vm.kt 那筆提交的編號)。"""
    ex = dict(extra or {})
    if home is not None:
        ex[f"{_KSP_V}/{_CKLS_HOME_REL}"] = home
    root, fake = _ck_repo(n, beh, clauses=clauses, extra=ex)
    _ckls_git(root, "commit", "--amend", "-qm", msg)
    sha_a = _lens_sha(root, "HEAD")
    for files, m in more:
        _ckcc_commit(root, files, msg=m)
    _ck_run(root, fake)
    t = _ckl_cmd(root, fake, "--template", "--diff", "main..HEAD")
    return root, fake, _ckl_lid(t), t, sha_a


def _ckls_list(root, lid):
    import json as _j
    p = Path(root) / ".lumos" / "note-audit" / "choice-layer" / f"{lid}.json"
    return _j.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}


def _ckls_srcsec(out):
    """材料裡〈旁證〉那一節的原文(沒有那一節回空字串)。"""
    return out.split("\n## 旁證", 1)[1].split("\n## 存活", 1)[0] if "\n## 旁證" in out else ""


def t_choice_layer_manual_hints():
    """[選擇點判讀誤報修補 S2] 推送閘「存活·第3層」處置句含人工驗條款與 lint-waive choice:、「存活·第2層」含旁證與先問人;寫回指令遇第 3 層而引的是人工驗條款 →
    擋下訊息含「人工驗條款」「補一支自動測試」;第 2 層 basis 第二項引提交說明 → 確認畫面含「可信度低」、照常寫回;只引計劃正文 → 不含「可信度低」。
    判準來源:Projects/選擇點判讀誤報修補_計劃 預期值表 S2 列、〈範圍〉2、第八條 WHY。
    翻紅釘:處置句沒改 → 前兩條紅;擋下訊息沒加 → ①紅;只看 basis 第一項 → ②紅;不分出處一律印 → ③紅。"""
    import re as _re
    roots = []
    try:
        kt = _CK_KT_TEST.replace("@@EXTRA@@", "    @Test fun charlieCase() {}\n")
        root, fake, lid, t, sha_a = _ckls_setup(4, {"alphaCase": {"kill": [1]}, "charlieCase": {"kill": [2, 3, 4]}},
                                                extra={"app/src/test/java/x/VmTest.kt": kt})
        roots += [root, fake]
        plan_q = {"plan": _CKL_PLAN_REL, "where": "〈範圍〉", "quote": "兩個物件內容一樣但不是同一個實例時,要判成不同"}
        a2 = dict(_CKL_ANS[2], file=_CHOICE_MAIN, fp=_ck_fp(2, 4), basis=[plan_q, {"plan": f"commit:{sha_a}", "where": "〈提交說明〉", "quote": _CKLS_MSG_A}])
        a3 = dict(_CKL_ANS[3], file=_CHOICE_MAIN, fp=_ck_fp(3, 4), basis=[{"plan": _CKL_PLAN_REL, "where": "S3", "quote": "當人工檢查畫面,系統 應 顯示標題"}])
        a4 = dict(_CKL_ANS[2], file=_CHOICE_MAIN, fp=_ck_fp(4, 4), basis=[plan_q])
        ans = _ckl_write(root, [a2, a3, a4])
        roots.append(ans)
        rec = _ckl_cmd(root, fake, str(ans), "--list", lid)
        check("S2 前置:判讀記得進去(第 2 層引提交說明、第 3 層引人工驗、第 2 層只引計劃)", rec.returncode == 0, f"{t.stderr[-300:]}\n{rec.stderr[-600:]}")
        _ckp_commit(root, [])
        r = _ckp_push(root, fake)
        out = r.stdout
        blocks = {k: _re.search(r"\[選擇點\] " + k + r" \d+ 行[^\n]*\n((?:\s{8}[^\n]*\n)*)", out) for k in ("存活·第2層", "存活·第3層")}
        body = {k: (v.group(0) if v else "") for k, v in blocks.items()}
        check("S2 推送閘第 3 層處置句含「人工驗條款」與「lint-waive choice:」", "人工驗條款" in body["存活·第3層"] and "lint-waive choice:" in body["存活·第3層"],
              out[-2500:])
        check("S2 推送閘第 2 層處置句含「旁證」與「先問人」", "旁證" in body["存活·第2層"] and "先問人" in body["存活·第2層"], body["存活·第2層"] or out[-2500:])

        def sr(i):
            return _sub_sr(root, fake, "--point", _ck_loc(i), "--parent", "none", clause=_sub_clause_n(i), test="charlieCase")
        before = _sub_state(root)
        r1 = sr(3)
        check("S2 ① 第 3 層引人工驗條款 → rc2、擋下訊息含「人工驗條款」與「補一支自動測試」、計劃與帳不動", r1.returncode == 2 and "人工驗條款" in r1.stderr
              and "補一支自動測試" in r1.stderr and _sub_state(root) == before, f"rc={r1.returncode} {r1.stderr[-500:]}")
        r2 = sr(2)
        check("S2 ② 第 2 層 basis 第二項引提交說明 → 寫回 rc0、確認畫面含「可信度低」", r2.returncode == 0 and "可信度低" in r2.stdout,
              f"rc={r2.returncode} {r2.stdout[-500:]} {r2.stderr[-500:]}")
        _ckcc_commit(root, msg="寫回二")
        r3 = sr(4)
        check("S2 ③ 第 2 層只引計劃正文 → 寫回 rc0、確認畫面不含「可信度低」", r3.returncode == 0 and "可信度低" not in r3.stdout + r3.stderr,
              f"rc={r3.returncode} {r3.stdout[-500:]} {r3.stderr[-500:]}")
    finally:
        _ck_cleanup(*roots)


def t_choice_layer_sources_material():
    """[選擇點判讀誤報修補 S3] 材料附旁證:改到那支檔的家節點(合約行兩條、決策、WHY 行)與範圍裡改到那支檔的提交說明各標可信度;WHY 行的 [不選:] 整欄拿掉;
    PITFALL、作廢的 RULE、驗證紀錄正文、沒改到那支檔的提交說明都不收;存活那段列「- 旁證:」、清單檔 sources 恰好兩份。
    判準來源:Projects/選擇點判讀誤報修補_計劃 預期值表 S3 列、〈用詞〉旁證、〈範圍〉3。
    翻紅釘:沒附旁證 → 全紅;不濾 PITFALL 或作廢 → 那條紅;不拿掉 [不選:] → 那條紅;提交不限那支檔 → B 那條紅。"""
    roots = []
    try:
        home = _CKLS_HOME.format(code=_CHOICE_MAIN, decs=_CKLS_D1 + _CKLS_DX).replace("[不選:另開一層]", "[不選:[[Systems/別的]] 另開一層]")
        root, fake, lid, t, sha_a = _ckls_setup(2, {"alphaCase": {"kill": [1]}}, home=home, more=[({"README.md": "y\n"}, "補測試說明")],
                                                extra={f"{_KSP_V}/Verification/V1.md": _CKLS_V1})
        roots += [root, fake]
        out = t.stdout
        sec = _ckls_srcsec(out)

        def label(name):
            return next((ln for ln in sec.splitlines() if ln.startswith("#") and name in ln), "")
        check("S3 材料有〈旁證〉一節", t.returncode == 0 and bool(sec), f"rc={t.returncode} {t.stderr[-400:]}\n{out[:3000]}")
        check("S3 (代碼審 r2 逐行改壞)決策條目逐字是「編號 內容｜背景｜理由」",
              "d1 比較兩個物件時用全等,同內容不同實例判成不同｜先前用雙等號讓不同實例被當成同一個｜全等才分得開兩個實例" in sec, sec[:3000])
        check("S3 兩條合約行與決策在、標「可信度 高」", "可信度 高" in label("〈合約行〉") and "可信度 高" in label("〈決策紀錄〉")
              and "比較用全等,內容一樣但不是同一個實例要判成不同" in sec and "先驗證身分再顯示結果,沒驗過的不顯示" in sec and "比較兩個物件時用全等" in sec, sec[:3000])
        check("S3 摘要標「可信度 中」、含 WHY 行、不含被否決的「另開一層」", "可信度 中" in label("〈摘要〉") and "選全等因為兩個實例要分得開才對" in sec
              and "另開一層" not in out, sec[:3000])
        check("S3 改到那支檔的提交說明在、標「可信度 低」;沒改到那支檔的不在", "可信度 低" in label("〈提交說明〉") and _CKLS_MSG_A in sec and "補測試說明" not in out,
              sec[:3000])
        check("S3 不收 PITFALL、作廢的 RULE 條目、驗證紀錄的正文", "別用雙等號" not in out and "空清單一律" not in out and "這是驗證正文" not in out, sec[:3000])
        item = out.split("### 存活 1:", 1)[-1]
        check("S3 (代碼審 r1 測試席 #6)標 valid: false 的決策不收;[不選:] 欄內夾 [[連結]] 也整欄拿掉",
              "已作廢的舊決定不該出現在旁證" not in out and "Systems/別的" not in sec and "另開一層" not in sec, sec[:3000])
        check("S3 存活那一段有「- 旁證:」列這兩份", f"- 旁證:{_CKLS_HOME_REL}、commit:{sha_a}" in item, item[:1200])
        srcs = [v.get("sources") for v in _ckls_list(root, lid).get("items", {}).values()]
        fmt = out.split("\n## 作答格式", 1)[-1]
        check("S3 作答格式寫明旁證編號整串照抄、含 commit: 前綴(真實專案試用:代理丟掉前綴、整份被拒收)",
              "整串照抄" in fmt and "commit:" in fmt, fmt[:1500])
        check("S3 清單檔那個存活的 sources 恰好是家節點與那筆提交", srcs == [[_CKLS_HOME_REL, f"commit:{sha_a}"]], str(srcs))
    finally:
        _ck_cleanup(*roots)


def t_choice_layer_sources_record():
    """[選擇點判讀誤報修補 S4] 收件認旁證:第 2 層引家節點一筆決策 → 收件、顯示「旁證:家節點,可信度 高」;加另一筆決策不變待複核、改被引那筆變待複核;
    引提交說明 → 收件、顯示「可信度 低」,收件前或收件後改寫那筆提交都照收、不變待複核;跨兩筆決策、不在那一段、不是這個存活的旁證、第 3 層帶旁證項 → 整份拒收。
    判準來源:Projects/選擇點判讀誤報修補_計劃 預期值表 S4 列、〈範圍〉4、5。
    翻紅釘:指紋算整段 → ②紅;指紋綁那一段第一筆而不是含引句那筆 → 引 d2 那兩條紅;收件讀 git → ⑥紅;不分條目比 → ⑦紅;旁證准撐第 3 層 → ⑩紅。"""
    roots = []
    try:
        home = _CKLS_HOME.format(code=_CHOICE_MAIN, decs=_CKLS_D1 + _CKLS_D2)
        root, fake, lid, t, sha_a = _ckls_setup(4, {"alphaCase": {"kill": [1]}}, home=home)
        roots += [root, fake]
        hp = Path(root) / _KSP_V / _CKLS_HOME_REL
        _ckls_git(root, "commit", "--amend", "-qm", _CKLS_MSG_A + "(改寫一)")   # ⑥ 收件之前把那筆提交改寫(換掉提交編號)
        src = lambda plan, where, quote: {"plan": plan, "where": where, "quote": quote}
        d1q = src(_CKLS_HOME_REL, "〈決策紀錄〉", "比較兩個物件時用全等,同內容不同實例判成不同")
        a2 = dict(_CKL_ANS[2], file=_CHOICE_MAIN, fp=_ck_fp(2, 4), basis=[d1q])
        a3 = dict(_CKL_ANS[2], file=_CHOICE_MAIN, fp=_ck_fp(3, 4), basis=[src(f"commit:{sha_a}", "〈提交說明〉", _CKLS_MSG_A)])
        bads = {"⑦ 引句是 d1 結尾接 d2 開頭": dict(a2, basis=[src(_CKLS_HOME_REL, "〈決策紀錄〉", "全等才分得開兩個實例 d2 空輸入時直接回傳空清單")]),
                "⑧ 引句不在〈決策紀錄〉": dict(a2, basis=[src(_CKLS_HOME_REL, "〈決策紀錄〉", "選全等因為兩個實例要分得開才對")]),
                "⑨ plan 填別的 Systems 筆記": dict(a2, basis=[src("Systems/別的.md", "〈決策紀錄〉", "比較兩個物件時用全等,同內容不同實例判成不同")]),
                "⑩ 第 3 層 basis 引 S1 加一項〈合約行〉": dict(_CKL_ANS[3], file=_CHOICE_MAIN, fp=_ck_fp(2, 4), basis=[
                    {"plan": _CKL_PLAN_REL, "where": "S1", "quote": "當使用者開啟頁面,系統 應 顯示輸入框"},
                    src(_CKLS_HOME_REL, "〈合約行〉", "比較用全等,內容一樣但不是同一個實例要判成不同")]),
                "(代碼審 r2 測試席 #4)第 1 層 basis 帶旁證項": dict(_CKL_ANS[1], file=_CHOICE_MAIN, fp=_ck_fp(2, 4), basis=[d1q]),
                "(代碼審 r2 測試席 #4)第 4 層 basis 帶旁證項": dict(_CKL_ANS[4], file=_CHOICE_MAIN, fp=_ck_fp(2, 4), basis=[d1q])}
        for k, (label, it) in enumerate(bads.items()):
            p = _ckl_write(root, [it], name=f"bad{k}.json")
            roots.append(p)
            r = _ckl_cmd(root, fake, str(p), "--list", lid)
            check(f"S4 {label} → 整份拒收 rc2", r.returncode == 2 and "整份沒寫" in r.stderr
                  and ("basis 不能引旁證" in r.stderr if "帶旁證項" in label else True), f"rc={r.returncode} {r.stderr[-400:]}")
        a4 = dict(_CKL_ANS[2], file=_CHOICE_MAIN, fp=_ck_fp(4, 4), basis=[src(_CKLS_HOME_REL, "〈決策紀錄〉", "空輸入時直接回傳空清單而不去查詢")])
        ans = _ckl_write(root, [a2, a3, a4])
        roots.append(ans)
        import json as _j
        lp = Path(root) / ".lumos" / "note-audit" / "choice-layer" / f"{lid}.json"
        orig_list = lp.read_text(encoding="utf-8")
        for label, bad in (("清單某項 sources 寫成字串", lambda d: [v.__setitem__("sources", "1") for v in d["items"].values()][:0] or d),
                           ("清單某項 sources 裡有數字", lambda d: [v.__setitem__("sources", [1]) for v in d["items"].values()][:0] or d),
                           ("清單 src_text 某段寫成字串", lambda d: {**d, "src_text": {"1": {"〈決策紀錄〉": "x"}}})):
            lp.write_text(_j.dumps(bad(_j.loads(orig_list)), ensure_ascii=False), encoding="utf-8")
            r = _ckl_cmd(root, fake, str(ans), "--list", lid)
            check(f"S4 {label} → rc2「清單不在了」、不丟堆疊", r.returncode == 2 and "清單不在了" in r.stderr and "Traceback" not in r.stderr,
                  f"rc={r.returncode} {r.stderr[-300:]}")
        lp.write_text(orig_list, encoding="utf-8")
        r = _ckl_cmd(root, fake, str(ans), "--list", lid)
        check("S4 ①④⑥ 第 2 層引決策、引(收件前已改寫的)提交說明 → 收件 rc0", r.returncode == 0, f"rc={r.returncode} {r.stderr[-600:]}")
        at = _ckl_points(root, fake)
        l2, l3 = at.get(_ck_loc(2), ""), at.get(_ck_loc(3), "")
        check("S4 ① 引決策那行顯示「旁證:家節點,可信度 高」;④ 引提交說明那行顯示「可信度 低」;兩行都不是待複核",
              "旁證:家節點,可信度 高" in l2 and "可信度 低" in l3 and "待複核" not in l2 + l3, f"{l2}\n{l3}")
        _ckls_git(root, "commit", "--amend", "-qm", _CKLS_MSG_A + "(改寫二)")   # ⑤ 收件之後再改寫
        l3 = _ckl_points(root, fake).get(_ck_loc(3), "")
        check("S4 ⑤ 收件之後把那筆提交改寫 → 引提交說明那行不變待複核", "可信度 低" in l3 and "待複核" not in l3, l3)
        _ckcc_commit(root, {str(Path(_KSP_V) / _CKLS_HOME_REL): home.replace(_CKLS_D2, _CKLS_D2 + _CKLS_D3)}, msg="加 d3")
        l2 = _ckl_points(root, fake).get(_ck_loc(2), "")
        check("S4 ② 家節點加另一筆決策並提交 → 引 d1 那行不變待複核", "旁證:家節點" in l2 and "待複核" not in l2, l2)
        _ckcc_commit(root, {str(Path(_KSP_V) / _CKLS_HOME_REL): hp.read_text(encoding="utf-8").replace("同內容不同實例判成不同", "同內容不同實例判成不同,另記一筆紀錄")},
                     msg="改 d1")
        l2 = _ckl_points(root, fake).get(_ck_loc(2), "")
        check("S4 ③ 改被引的那筆決策內容並提交 → 那行的判讀段以「⚠ 計劃改過、待複核」起頭", "⚠ 計劃改過、待複核:第 2 層" in l2, l2)
        l4 = _ckl_points(root, fake).get(_ck_loc(4), "")
        check("S4 ③ (代碼審 r1 測試席 #2)引 d2(那一段第二筆)的判讀:改 d1 之後不變待複核", "旁證:家節點" in l4 and "待複核" not in l4, l4)
        _ckcc_commit(root, {str(Path(_KSP_V) / _CKLS_HOME_REL): hp.read_text(encoding="utf-8").replace("空輸入時直接回傳空清單而不去查詢", "空輸入時直接回傳空清單而不去查詢,另記一筆紀錄")},
                     msg="改 d2")
        l4 = _ckl_points(root, fake).get(_ck_loc(4), "")
        check("S4 ③ (代碼審 r1 測試席 #2)改 d2 並提交 → 引 d2 的那行變「⚠ 計劃改過、待複核」", "⚠ 計劃改過、待複核:第 2 層" in l4, l4)
    finally:
        _ck_cleanup(*roots)


def t_choice_layer_sources_budget():
    """[選擇點判讀誤報修補 S5] 旁證上限:一份 16KB 照順序放、放不下跳過繼續、列「沒附(這份到上限)」;單一條目超過就截到額度內加「(這段截斷)」;
    一支檔最多 3 篇家節點(路徑排序)、5 筆提交(最新的);一份材料合計 48KB、每個存活保底 min(16KB, 48KB÷n)、都拿得到旁證。
    判準來源:Projects/選擇點判讀誤報修補_計劃 預期值表 S5 列、〈用詞〉旁證上限。
    翻紅釘:放不下就停 → 後面短條目那條紅;不截 → 20KB 那條紅;不限篇數或筆數 → 那兩條紅;沒有保底 → 四個或二十個存活那兩條紅。"""
    import json as _j
    m = _load_lumos_inproc()
    K = 1024

    def size(lines):
        return len(("\n".join(lines) + "\n").encode("utf-8"))

    def home(i, secs):
        return {"id": f"Systems/h{i:02d}.md", "kind": "home", "secs": secs}
    summ = [f"WHY:第{i:03d}條 " + "x" * 96 for i in range(1, 61)]
    summ[29] = "WHY:第030條 " + "y" * (14 * K)
    packed, notfit = m._choice_layer_src_pack([("1", [home(1, [("〈摘要〉", summ)])])])
    blk = packed.get("Systems/h01.md") or {}
    txt = "\n".join(blk.get("lines", []))
    check("S5 〈摘要〉照順序附、第 30 條放不下列進「沒附(這份到上限)」、它後面放得下的照附、整塊 ≤ 16KB",
          "沒附(這份到上限):〈摘要〉 第 30 條" in txt and summ[28] in txt and summ[59] in txt and "y" * 100 not in txt and size(blk.get("lines", [])) <= 16 * K,
          f"{size(blk.get('lines', []))} {txt[-400:]}")
    big = "KEY:★INVARIANT★ " + "z" * (20 * K)
    packed, _nf = m._choice_layer_src_pack([("1", [home(2, [("〈合約行〉", [big])])])])
    blk = packed.get("Systems/h02.md") or {}
    check("S5 一條 20KB 沒換行的合約行 → 截到整塊 16KB 內、加「(這段截斷)」", "(這段截斷)" in "\n".join(blk.get("lines", []))
          and 0 < size(blk.get("lines", [])) <= 16 * K, str(size(blk.get("lines", []))))
    four = [(str(i), [home(10 + i, [("〈摘要〉", [f"WHY:{i}-{j:03d} " + "w" * 190 for j in range(100)])])]) for i in range(1, 5)]
    packed, notfit = m._choice_layer_src_pack(four)
    sizes = [size((packed.get(f"Systems/h{10 + i:02d}.md") or {}).get("lines", [])) for i in range(1, 5)]
    check("S5 四個存活各在不同檔、家節點各約 20KB → 各附一份(保底 12KB 讓每份都拿到 8KB 以上、剩的額度才補給前面的)、每份 ≤ 16KB、合計 ≤ 48KB",
          all(8 * K < s <= 16 * K for s in sizes) and sum(sizes) <= 48 * K and not notfit,
          f"{sizes} {notfit}")
    twenty = [(str(i), [home(30 + i, [("〈摘要〉", [f"WHY:{i}-{j:02d} " + "v" * 240 for j in range(20)])])]) for i in range(1, 21)]
    packed, notfit = m._choice_layer_src_pack(twenty)
    sizes = [size((packed.get(f"Systems/h{30 + i:02d}.md") or {}).get("lines", [])) for i in range(1, 21)]
    check("S5 二十個存活各在不同檔、家節點各約 5KB → 每個都附得上、合計 ≤ 48KB", all(s > 0 for s in sizes) and sum(sizes) <= 48 * K, f"{sizes} {notfit}")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckls-"))
    try:
        v = tmp / "v"
        texts = {f"Systems/h{c}.md": f"---\ntype: system\nstatus: doing\nabout_code:\n  - app/F.kt\n---\n# {c}\n" for c in "dcba"}
        tenv = m.Env.from_texts(v, texts)
        check("S5 一支檔有 4 篇家節點 → 只附路徑排序前 3 篇", m._choice_layer_src_homes(tenv, "app/F.kt") == ["Systems/ha.md", "Systems/hb.md", "Systems/hc.md"],
              str(m._choice_layer_src_homes(tenv, "app/F.kt")))
        g = tmp / "g"
        g.mkdir()
        for a in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t.t"), ("config", "user.name", "t")):
            _ckls_git(g, *a)
        (g / "app").mkdir()
        (g / "README.md").write_text("x\n", encoding="utf-8")
        _ckls_git(g, "add", "-A")
        _ckls_git(g, "commit", "-qm", "基底")
        base = _lens_sha(g, "HEAD")
        for i in range(1, 7):
            (g / "app" / "F.kt").write_text(f"val v = {i}\n", encoding="utf-8")
            _ckls_git(g, "add", "-A")
            _ckls_git(g, "commit", "-qm", f"第{i}次改比較的寫法")
        got, why = m._choice_layer_src_commits(g, f"{base}..HEAD", "app/F.kt")
        msgs = [t for _s, t in got or []]
        check("S5 範圍裡改到那支檔的提交有 6 筆 → 只附最新的 5 筆、由新到舊", why is None and [x.strip() for x in msgs] == [f"第{i}次改比較的寫法" for i in range(6, 1, -1)],
              f"{why} {_j.dumps(msgs, ensure_ascii=False)}")
    finally:
        _ksp_sh.rmtree(tmp, ignore_errors=True)


_CKLS_CS_HOME = """---
type: system
status: doing
about_code:
  - {code}
decisions:
  - id: d1
    content: 大於比較相等時不算超過,只有嚴格大於才算超過
    decided: 2026-12-01
    valid: true
---
# 選擇
"""


def t_choice_layer_sources_csharp():
    """[選擇點判讀誤報修補 S6] C# 走同一條路:改到的 .cs 那支檔的家節點決策與範圍裡改到它的提交說明都附進材料;第 2 層引那筆決策 → 收件 rc0。
    判準來源:Projects/選擇點判讀誤報修補_計劃 預期值表 S6 列、〈範圍〉3;使用者 2026-12-11「這個選擇點回指要同樣適用於C#」。
    翻紅釘:旁證只收 .kt → 材料那條紅;收件不認旁證 → 收件那條紅。"""
    import json as _j
    roots = []
    box = _CsrBox()
    try:
        root, fake = _csr_repo(1)
        roots += [fake, root, box.tmp]
        _ckls_git(root, "commit", "--amend", "-qm", "比較改成大於,相等時不算超過")
        _ckcc_commit(root, {f"{_KSP_V}/{_CKLS_HOME_REL}": _CKLS_CS_HOME.format(code=_CS_MAIN)}, msg="家節點補決策")
        env = lambda mm: mm.Env(Path(root) / _KSP_V)
        krc, kout, kerr = _csr_ck(root, fake, box, no_merge=True)
        (rc, out, err, _f) = _cs_run(root, fake, lambda mm: mm.cmd_choice_layer(env(mm), template=True, diff="main..HEAD"), env=box.env())
        sec = _ckls_srcsec(out)
        check("S6 C# 材料含家節點 d1 與那段提交說明", rc == 0 and "大於比較相等時不算超過" in sec and "比較改成大於,相等時不算超過" in sec,
              f"kill rc={krc} {kout[-300:]} {kerr[-300:]}\nrc={rc} {err[-400:]}\n{out[:2500]}")
        lid = _ckl_lid(type("R", (), {"stderr": err})())
        lst = _ckls_list(root, lid)
        keys = list(lst.get("items", {}))
        f, fp = keys[0].split("\t") if keys else ("", "")
        ans = Path(root).parent / f"{Path(root).name}-cs-ans.json"
        roots.append(ans)
        ans.write_text(_j.dumps([dict(_CKL_ANS[2], file=f, fp=fp, basis=[{"plan": _CKLS_HOME_REL, "where": "〈決策紀錄〉", "quote": "大於比較相等時不算超過,只有嚴格大於才算超過"}])],
                                ensure_ascii=False), encoding="utf-8")
        (rc, out, err, _f) = _cs_run(root, fake, lambda mm: mm.cmd_choice_layer(env(mm), result=str(ans), list_id=lid), env=box.env())
        check("S6 C# 第 2 層引家節點那筆決策 → 收件 rc0", rc == 0, f"rc={rc} {err[-600:]}")
    finally:
        _ck_cleanup(*roots)


def t_choice_layer_review_r1():
    """[選擇點判讀誤報修補 代碼審 r1 測試席 #1 #4 #5 #6] ①「依據裡有提交說明」不看順序:排第一、第二、唯一都算,只引計劃不算;
    ②寫回指令第 3 層:只有判讀檔 cite_manual 為真才加人工驗那句,引有綁測試條款或舊判讀檔(沒有那欄)不加;
    ③清單的 sources 只列這份材料實際附上的:五份 15KB 家節點只附得上一部分(前三份整份、第四份截斷,第五份沒附),sources 就只有附上的那幾份、材料列「沒附」;提交說明讀不到時材料印那一行;
    ④提交說明路徑照字面:x[1].kt 不會把只改 x1.kt 的提交算進來;合併提交不收。
    判準來源:Projects/選擇點判讀誤報修補_計劃 第八條 WHY(最弱一環,不論排第幾項)、〈範圍〉2、〈用詞〉存活的旁證、旁證·提交說明。
    翻紅釘:只看最後一項或第一項 → ①紅;人工驗那句不看 cite_manual → ②紅;sources 列全部候選 → ③紅;拿掉字面或 --no-merges → ④那條紅。"""
    import contextlib
    import io
    import shutil
    import subprocess
    import tempfile
    m = _load_lumos_inproc()
    pl = {"plan": "Projects/x.md", "where": "〈範圍〉", "quote": "q"}
    cm = {"plan": m._CHOICE_LAYER_COMMIT_PFX + "a" * 40, "where": "〈提交說明〉", "quote": "q"}
    hc = m._choice_layer_has_commit
    check("r1 ① 提交說明排第一、第二、唯一都算;只引計劃不算", hc({"basis": [cm, pl]}) and hc({"basis": [pl, cm]}) and hc({"basis": [cm]})
          and not hc({"basis": [pl, pl]}) and not hc({}), "")

    def gap(doc):
        e = io.StringIO()
        with contextlib.redirect_stderr(e):
            r = m._situation_rule_point_gap({"seg": ({"layer": 3, "pending": False, "doc": doc},)}, None)
        return r, e.getvalue()
    (r_m, e_m), (r_b, e_b), (r_o, e_o) = gap({"cite_manual": True}), gap({"cite_manual": False}), gap({"basis": []})
    check("r1 ② 第 3 層:cite_manual 為真才加人工驗那句;為假或舊判讀檔不加;三者都擋下 rc2",
          r_m == r_b == r_o == 2 and "人工驗條款" in e_m and "人工驗條款" not in e_b + e_o and "第 3 層" in e_b + e_o, f"{e_m}\n{e_b}\n{e_o}")

    big = [{"id": f"Systems/h{i}.md", "kind": "home", "secs": [("〈摘要〉", [f"WHY:第{i}篇 " + "x" * (15 * 1024)])]} for i in range(5)]
    md, per_file, text = m._choice_layer_src_part({}, [{"file": "a.kt"}], {"a.kt": (big, None)})
    shown = [x["id"] for x in big if x["id"] in text]
    check("r1 ③ 五份 15KB 只附得上一部分:sources 恰好是附上的那幾份、材料列「沒附」", 0 < len(shown) < 5 and per_file.get("a.kt") == shown
          and any("沒附" in ln for ln in md), f"{per_file} {shown}")
    md2, per2, _t2 = m._choice_layer_src_part({}, [{"file": "b.kt"}], {"b.kt": ([], "git log 跑不起來")})
    check("r1 ③ 提交說明讀不到 → 材料印「b.kt:提交說明讀不到(…)」那一行、sources 空", any(ln.startswith("- b.kt:提交說明讀不到(git log 跑不起來)") for ln in md2)
          and per2.get("b.kt") == [], "\n".join(md2))

    d = Path(tempfile.mkdtemp(prefix="gctl-r1lit-"))
    try:
        def g(*a):
            return subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True, check=True).stdout.strip()
        g("init", "-q", "-b", "main")
        for k, v in (("user.email", "t@t"), ("user.name", "t"), ("commit.gpgsign", "false")):
            g("config", k, v)
        (d / "base.txt").write_text("0\n")
        g("add", "-A"); g("commit", "-qm", "起點")
        base = g("rev-parse", "HEAD")
        (d / "x1.kt").write_text("1\n")
        g("add", "-A"); g("commit", "-qm", "只改 x1 那支")
        (d / "x[1].kt").write_text("1\n")
        g("add", "-A"); g("commit", "-qm", "改括號那支")
        g("checkout", "-qb", "side")
        (d / "x[1].kt").write_text("2\n")
        g("commit", "-qam", "側枝改括號那支")
        g("checkout", "-q", "main")
        (d / "x[1].kt").write_text("3\n")
        g("commit", "-qam", "主線另改")
        subprocess.run(["git", "-C", str(d), "merge", "-q", "--no-ff", "side"], capture_output=True, text=True)   # 兩邊都改同一支 → 衝突
        (d / "x[1].kt").write_text("4\n")   # 解成兩邊都不是的第三種內容:合併提交對這支檔有自己的改動,git 帶路徑查才不會把它省掉
        g("add", "-A"); g("commit", "-qm", "合併側枝進來")
        got, why = m._choice_layer_src_commits(str(d), f"{base}..HEAD", "x[1].kt")
        msgs = " ".join(b for _h, b in (got or []))
        check("r1 ④ 路徑照字面:x[1].kt 只收改它的那幾筆;只改 x1.kt 的不收;合併提交不收", why is None and "改括號那支" in msgs and "側枝改括號那支" in msgs
              and "只改 x1 那支" not in msgs and "合併側枝進來" not in msgs, f"{why} {msgs}")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_choice_layer_review_r2():
    """[選擇點判讀誤報修補 代碼審 r2 正確性席 #1、測試席 #1 #2 #4] ①旁證配額邊放邊記帳:記帳算的大小跟真的組出整塊量的逐位元組相同(各種放、拿、截斷順序),
    二十支檔各三篇五百條的家節點只組整塊二十次(每份旁證一次,不隨條目數變多);②同一份旁證出現在兩個存活的檔:標題列兩個存活;
    ③寫回指令第 2 層而依據有提交說明:帶 --gap、或判讀待複核,確認畫面一樣多「可信度低」那行;第 1 層或第 2 層沒有提交說明不加;
    ④可信度尾巴:引〈摘要〉→ 中、引〈合約行〉或〈決策紀錄〉→ 高、有提交說明 → 低;⑤cite_manual 只看判讀引的那一項(cite),依據裡別項是人工驗不算;
    ⑥計劃太大放旁檔時,指路的條款號清單也標「(人工驗)」「(有綁測試)」;⑦範圍起點是空樹時讀終點以前的全部歷史,連第一筆提交都收;
    (以下是 r2 修補後逐行改壞存活補的)⑧段尾「沒附」最多列 20 個、多的寫「…另 N 條」,沒超過不寫;⑨讀提交說明失敗:git 跑不起來、離開碼非零取錯誤輸出最後一行、
    沒有錯誤輸出講離開碼;⑩單一條目超過額度、內文有換行時截在換行處(不留半行);⑪材料的旁證標題照存活所在的檔列存活號;⑫沒有任何旁證時回空材料、空原文;
    ⑬整份旁證放不下的超過 20 份時「沒附」那行寫「…另 N 份」;⑭清單檔 src_text 整個不是物件、parts 形狀壞 → 當清單不在、不丟例外;
    ⑮多平台專案的寫回 --test 先切平台前綴再拆反引號,拆完是空的照擋。
    判準來源:Projects/選擇點判讀誤報修補_計劃〈用詞〉旁證上限、存活的旁證、〈範圍〉1、2、4、第八條 WHY(最弱一環)、〈用詞〉旁證·提交說明。
    翻紅釘:改回每放一條就重組整塊 → ①次數那條紅;記帳漏算段名行或沒附那行 → ①相等那條紅;不合併存活字樣 → ②紅;拿掉 --gap 那支或待複核那支的低可信度 → ③紅;
    〈摘要〉也標高 → ④紅;cite_manual 看任一項 → ⑤紅;旁檔清單不標 → ⑥紅;空樹起點照用範圍 → ⑦紅;⑧–⑮ 各對一個逐行改壞存活(見 r2-mutation.txt)。"""
    import contextlib
    import io
    import random
    import shutil
    import subprocess
    import tempfile
    m = _load_lumos_inproc()

    def size(lines):
        return len(("\n".join(lines) + "\n").encode("utf-8"))
    rnd = random.Random(20261213)
    src = {"id": "Systems/甲.md", "kind": "home", "secs": [("〈合約行〉", ["KEY:★INVARIANT★ 甲" * (k + 1) for k in range(3)]),
                                                         ("〈決策紀錄〉", [f"d{k} 決定 " + "乙\n" * k + "```" * (k % 2) for k in range(9)]),
                                                         ("〈摘要〉", [f"WHY:第{k}條 " + "丙" * rnd.randint(0, 40) for k in range(12)])]}
    bad = []
    for _round in range(200):
        st = m._choice_layer_src_state(src)
        keys = [(si, ei) for si, (_s, es) in enumerate(src["secs"]) for ei in range(len(es))]
        for _step in range(rnd.randint(0, 30)):
            k = rnd.choice(keys)
            if k in st["chosen"]:
                m._choice_layer_src_drop(st, k)
            else:
                txt = src["secs"][k[0]][1][k[1]]
                m._choice_layer_src_put(st, k, txt[: rnd.randint(0, len(txt))] if rnd.random() < 0.3 else txt, cut=rnd.random() < 0.3)
            if m._choice_layer_src_meas(src, st, "1、2") != size(m._choice_layer_src_block(src, st, "1、2")):
                bad.append(sorted(st["chosen"]))
    check("r2 ① 記帳算的大小跟組出整塊量的逐位元組相同(兩百回隨機放、拿、截斷)", not bad, str(bad[:3]))

    calls = [0]
    orig = m._choice_layer_src_block

    def counted(*a, **k):
        calls[0] += 1
        return orig(*a, **k)
    m._choice_layer_src_block = counted
    try:
        groups = [(str(f), [{"id": f"Systems/h{f}_{h}.md", "kind": "home",
                             "secs": [("〈決策紀錄〉", [f"d{i} 決定 " + "x" * 40 for i in range(500)])]} for h in range(3)]) for f in range(20)]
        packed, _nf = m._choice_layer_src_pack(groups)
    finally:
        m._choice_layer_src_block = orig
    check("r2 ① 二十支檔各三篇五百條:只組整塊二十次(每份附上的旁證一次)、合計 ≤ 48KB", calls[0] == len(packed) == 20
          and sum(size(v["lines"]) for v in packed.values()) <= 48 * 1024, f"calls={calls[0]} packed={len(packed)}")

    one = {"id": "Systems/共.md", "kind": "home", "secs": [("〈摘要〉", ["WHY:共用"])]}
    packed, _nf = m._choice_layer_src_pack([("1", [one]), ("2、3", [dict(one)])])
    check("r2 ② 同一份旁證在兩個存活的檔:只附一次、標題列「屬於存活 1、2、3」", list(packed) == ["Systems/共.md"]
          and packed["Systems/共.md"]["lines"][0].endswith("屬於存活 1、2、3)"), str(packed))

    cm = {"plan": m._CHOICE_LAYER_COMMIT_PFX + "a" * 40, "where": "〈提交說明〉", "quote": "q"}
    pl = {"plan": "Projects/x.md", "where": "〈範圍〉", "quote": "q"}

    def gap(layer, pending, basis, flag):
        with contextlib.redirect_stderr(io.StringIO()):
            r = m._situation_rule_point_gap({"seg": ({"layer": layer, "pending": pending, "doc": {"basis": basis}},)}, flag)
        return r.get("lines", []) if isinstance(r, dict) else None
    low = m._CHOICE_LAYER_LOW_TRUST
    flagged, pend = gap(2, False, [pl, cm], "body-only"), gap(2, True, [cm], None)
    check("r2 ③ 第 2 層依據有提交說明:帶 --gap、判讀待複核,確認畫面都有「可信度低」那行(待複核那行也照印)",
          flagged is not None and low in flagged and pend is not None and low in pend and any("待複核" in x for x in pend), f"{flagged} {pend}")
    check("r2 ③ 第 1 層有提交說明、第 2 層只引計劃(帶或不帶 --gap):不加「可信度低」",
          all(x is not None and low not in x for x in (gap(1, False, [cm], None), gap(2, False, [pl], None), gap(1, False, [cm], "spec-missing"),
                                                        gap(2, False, [pl], "body-only"))), "")

    hm = lambda where: {"plan": "Systems/甲.md", "where": where, "quote": "q"}
    tail = lambda *b: m._choice_layer_src_tail({"plans": ["Projects/x.md"], "basis": list(b)})
    check("r2 ④ 可信度尾巴:〈摘要〉中、〈合約行〉與〈決策紀錄〉高、有提交說明低、只引計劃沒有尾巴",
          tail(pl, hm("〈摘要〉")) == "(旁證:家節點,可信度 中)" and tail(hm("〈合約行〉")) == "(旁證:家節點,可信度 高)"
          and tail(hm("〈決策紀錄〉"), hm("〈合約行〉")) == "(旁證:家節點,可信度 高)" and tail(hm("〈摘要〉"), cm) == "(旁證:提交說明,可信度 低)"
          and tail(pl) == "", "")

    class Ctx:
        def view(self, plan):
            return {"manual": {"S3"}, "bound": {"S1"}}
    s1, s3 = {"plan": "Projects/x.md", "where": "S1", "quote": "q"}, {"plan": "Projects/x.md", "where": "S3", "quote": "q"}
    cmf = lambda **d: m._choice_layer_cite_manual(d, Ctx())
    check("r2 ⑤ cite_manual 只看判讀引的那一項:引 S1(依據裡另有人工驗 S3)→ 假;引 S3 → 真;第 2 層 → 假",
          cmf(layer=3, basis=[s1, s3], cite=0) is False and cmf(layer=3, basis=[s1, s3], cite=1) is True and cmf(layer=2, basis=[s3], cite=0) is False, "")

    v = {"clauses": {"S1": "a", "S2": "b", "S3": "c"}, "bound": {"S1"}, "manual": {"S2"}, "sections": [("〈範圍〉", "x")]}
    side = "\n".join(m._choice_layer_plan_md("Projects/x.md", v, side="side.md"))
    check("r2 ⑥ 計劃放旁檔時,條款號清單也標:S1(有綁測試)、S2(人工驗)、S3 不標", "S1(有綁測試)、S2(人工驗)、S3" in side, side)

    d = Path(tempfile.mkdtemp(prefix="gctl-r2tree-"))
    try:
        def g(*a):
            return subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True, check=True).stdout.strip()
        g("init", "-q", "-b", "main")
        for k, val in (("user.email", "t@t"), ("user.name", "t"), ("commit.gpgsign", "false")):
            g("config", k, val)
        (d / "a.kt").write_text("0\n")
        g("add", "-A"); g("commit", "-qm", "第一筆就建了這支檔")
        (d / "a.kt").write_text("1\n")
        g("commit", "-qam", "第二筆改它")
        got, why = m._choice_layer_src_commits(str(d), f"{m._EMPTY_TREE_SHA}..{g('rev-parse', 'HEAD')}", "a.kt")
        msgs = [b for _h, b in (got or [])]
        check("r2 ⑦ 範圍起點是空樹:讀終點以前的全部歷史,第一筆與第二筆都收、新的在前", why is None and msgs == ["第二筆改它", "第一筆就建了這支檔"], f"{why} {msgs}")
    finally:
        shutil.rmtree(d, ignore_errors=True)

    many = {"id": "Systems/多.md", "kind": "home", "secs": [("〈摘要〉", [f"WHY:{k}" for k in range(25)])]}
    line25 = m._choice_layer_src_skipline(many, m._choice_layer_src_state(many)["un"])
    line3 = m._choice_layer_src_skipline(many, [(0, 0), (0, 1), (0, 2)])
    check("r2 ⑯ 依據裡混了不是物件的項目(壞掉的舊判讀檔)→ 判有沒有提交說明不丟例外、只看物件那幾項",
          m._choice_layer_has_commit({"basis": ["x", 3, cm]}) is True and m._choice_layer_has_commit({"basis": ["commit:" + "a" * 40]}) is False, "")
    check("r2 ⑧ 「沒附」最多列 20 個、多的寫「…另 5 條」;只有 3 個時列 3 個、不寫「…另」",
          line25.count("第 ") == 20 and line25.endswith("…另 5 條") and "〈摘要〉 第 21 條" not in line25
          and line3 == "沒附(這份到上限):〈摘要〉 第 1 條、〈摘要〉 第 2 條、〈摘要〉 第 3 條", f"{line25}\n{line3}")

    class R:
        def __init__(self, rc, err):
            self.returncode, self.stderr, self.stdout = rc, err, ""
    og = m._secev_git
    try:
        outs = []
        for ret in (None, R(128, "warning: x\nfatal: bad revision 'zz'\n"), R(1, "")):
            m._secev_git = lambda *a, _r=ret, **k: _r
            outs.append(m._choice_layer_src_commits("/nonexistent", "a..b", "a.kt"))
    finally:
        m._secev_git = og
    check("r2 ⑨ 讀提交說明失敗:跑不起來 → (None, 「git log 跑不起來」);離開碼非零 → 錯誤輸出最後一行;沒有錯誤輸出 → 講離開碼",
          outs == [(None, "git log 跑不起來"), (None, "fatal: bad revision 'zz'"), (None, "git log 離開碼 1")], str(outs))

    body = "".join(f"第{k:02d}行 " + "x" * 900 + "\n" for k in range(30))
    packed, _nf = m._choice_layer_src_pack([("1", [{"id": "Systems/長.md", "kind": "home", "secs": [("〈摘要〉", ["WHY:" + body])]}])])
    got = (packed.get("Systems/長.md") or {}).get("text", {}).get("〈摘要〉", [""])[0]
    check("r2 ⑩ 單一條目 27KB、內文有換行 → 截在換行處:附上的是原文開頭到某一行的結尾、不留半行、標「(這段截斷)」",
          got and ("WHY:" + body).startswith(got + "\n") and got.endswith("x") and "(這段截斷)" in packed["Systems/長.md"]["lines"], got[-80:])

    ha = {"id": "Systems/A.md", "kind": "home", "secs": [("〈摘要〉", ["WHY:甲"])]}
    hb = {"id": "Systems/B.md", "kind": "home", "secs": [("〈摘要〉", ["WHY:乙"])]}
    md, per_file, _t = m._choice_layer_src_part({}, [{"file": "a.kt"}, {"file": "b.kt"}, {"file": "a.kt"}], {"a.kt": ([ha], None), "b.kt": ([hb], None)})
    check("r2 ⑪ 旁證標題照存活所在的檔列存活號:a.kt 的是 1、3,b.kt 的是 2", "### 旁證 Systems/A.md(家節點;屬於存活 1、3)" in md
          and "### 旁證 Systems/B.md(家節點;屬於存活 2)" in md and per_file == {"a.kt": ["Systems/A.md"], "b.kt": ["Systems/B.md"]}, "\n".join(md))
    empty = m._choice_layer_src_part({}, [{"file": "a.kt"}], {"a.kt": ([], None)})
    check("r2 ⑫ 沒有任何旁證 → 材料只有講找不到的那一行(2026-12-15 起,原本整節不出)、沒有任何一份旁證、每支檔空清單、空原文", sum("找不到系統筆記旁證(1 支檔" in x and "a.kt" in x for x in empty[0]) == 1
          and not any(x.startswith("### 旁證") for x in empty[0]) and empty[1:] == ({"a.kt": []}, {}), str(empty))

    xs = [{"file": f"f{k}.kt"} for k in range(700)]
    cache = {f"f{k}.kt": ([{"id": f"Systems/n{k:03d}.md", "kind": "home", "secs": [("〈摘要〉", ["WHY:" + "w" * 300])]}], None) for k in range(700)}
    md, per_file, _t = m._choice_layer_src_part({}, xs, cache)
    nf = [ln for ln in md if ln.startswith("沒附(這份材料的旁證到上限):")]
    left = 700 - sum(len(v) for v in per_file.values())
    check("r2 ⑬ 整份放不下的超過 20 份 → 「沒附」那行列 20 份、結尾「…另 N 份」(N=沒附的份數−20)",
          left > 20 and len(nf) == 1 and nf[0].endswith(f"…另 {left - 20} 份") and nf[0].count("Systems/n") == 20, f"left={left} {nf[:1]}")

    lio = m._choice_layer_list_inner_ok
    good = {"parts": [{"n": 1, "sha": "a", "keys": []}], "items": {}, "src_text": {}}
    check("r2 ⑭ 清單形狀:src_text 整個是清單、parts 的 n 是字串 → 不收(不丟例外);好的照收",
          lio(good) is True and lio(dict(good, src_text=[])) is False and lio(dict(good, src_text={"Systems/x.md": ["WHY:x"]})) is False
          and lio(dict(good, parts=[{"n": "1", "sha": "a", "keys": []}])) is False, "")

    mp = Path(tempfile.mkdtemp(prefix="gctl-r2mp-"))
    try:
        (mp / ".lumos").mkdir()
        (mp / "be").mkdir()
        (mp / ".lumos" / "config.json").write_text('{"default_platform":"android","platforms":{"android":{"profile":"kotlin-junit","root":"."},'
                                                   '"backend":{"profile":"csharp-xunit","root":"be"}}}', encoding="utf-8")
        core = m._situation_rule_test_core(mp, "backend:`x y`")
        why = m._situation_rule_args_problem(_sub_clause_n(1), "backend:``", "a.kt", "x", "y", "好", repo_root=mp)
        ok = m._situation_rule_args_problem(_sub_clause_n(1), "backend:`x y`", "a.kt", "x", "y", "好", repo_root=mp)
    finally:
        shutil.rmtree(mp, ignore_errors=True)
    pv = m._choice_plan_view("---\ntype: project\n---\n# x\n## 驗收條款\n- [S1] 當使用者開啟頁面,系統 應 顯示輸入框 [test:t_choice_layer_review_r2]\n"
                             "- [S2] 當人工檢查畫面,系統 應 顯示標題 [manual:看預覽畫面]\n", m._platform_test_index(Path(GRAPHCTL).resolve().parent.parent))
    check("r2 ⑰ 計劃視圖:S1 綁的測試記在 refs(第 3 層依據要讀它的測試檔)、bound 有 S1、manual 有 S2",
          pv["refs"] == {"S1": ["t_choice_layer_review_r2"], "S2": []} and pv["bound"] == {"S1"} and pv["manual"] == {"S2"}, str(pv["refs"]))
    pw = [m._situation_rule_args_problem(_sub_clause_n(1), "alphaCase", "a.kt", "x", "y", "好", parent=v, repo_root=Path(GRAPHCTL).resolve().parent.parent) for v in ("s1", "S01", "NONE", "S1", "none")]
    check("r2 ⑱ --parent 值不合(s1、S01、NONE)→ 參數檢查講「要是條款編號」;S1、none 沒問題",
          all(w is not None and "要是條款編號" in w for w in pw[:3]) and pw[3:] == [None, None], str(pw))
    class Cv:
        def view(self, plan):
            return {"clauses": {"S1": "當使用者開啟頁面,系統 應 顯示輸入框"}, "sections": [("〈範圍〉", "兩個物件內容一樣但不是同一個實例時,要判成不同")]}
    pls, srcs = ["Projects/x.md"], (["Systems/甲.md"], {"Systems/甲.md": {"〈決策紀錄〉": ["d1 比較兩個物件時用全等,同內容不同實例判成不同"]}})
    bi = lambda b: m._choice_layer_basis_item(1, b, pls, Cv(), srcs)[0] or ""
    pq = lambda where, quote: {"plan": "Projects/x.md", "where": where, "quote": quote}
    errs = {"不是三個字串": bi({"plan": "Projects/x.md", "where": "S1"}), "原始太長": bi(pq("S1", "當" * (m._CHOICE_LAYER_QUOTE_RAW + 1))),
            "少於": bi(pq("S1", "當使用者")), "多於": bi(pq("S1", "當" * (m._CHOICE_LAYER_QUOTE[1] + 1))),
            "條款號或段名": bi(pq("S9", "當使用者開啟頁面,系統 應 顯示輸入框")),
            "旁證的段名": bi({"plan": "Systems/甲.md", "where": "〈摘要〉", "quote": "比較兩個物件時用全等,同內容不同實例判成不同"})}
    want = {"不是三個字串": "恰好有 plan、where、quote 三個字串", "原始太長": "原始長度超過上限", "少於": f"少於 {m._CHOICE_LAYER_QUOTE[0]} 實字",
            "多於": f"多於 {m._CHOICE_LAYER_QUOTE[1]} 實字", "條款號或段名": "不是那份計劃的條款號或段名", "旁證的段名": "不是那份旁證的段名"}
    oks = [m._choice_layer_basis_item(1, pq("S1", "當使用者開啟頁面,系統 應 顯示輸入框"), pls, Cv(), srcs),
           m._choice_layer_basis_item(1, {"plan": "Systems/甲.md", "where": "〈決策紀錄〉", "quote": "比較兩個物件時用全等,同內容不同實例判成不同"}, pls, Cv(), srcs)]
    check("r2 ⑲ 依據單項的每種錯各回自己那句(不是三個字串、原始太長、實字太少或太多、條款號段名不存在、旁證段名不存在);合格的條款與旁證項收下(旁證項的是條款記 None)",
          all(want[k] in errs[k] for k in want) and oks[0][0] is None and oks[0][1][2] is True and oks[1][0] is None and oks[1][1][2] is None,
          str({k: v for k, v in errs.items() if want[k] not in v}) + str(oks))
    check("r2 ⑮ 多平台:backend:`x y` 切前綴拆反引號得 x y、參數檢查沒問題;backend:`` 拆完是空的 → 擋下講「是空的」",
          core == "x y" and ok is None and why is not None and "是空的" in why, f"{core!r} {ok!r} {why!r}")


def t_choice_layer_old_doc_no_manual():
    """[選擇點判讀誤報修補 S8] 舊形狀:沒有 cite_manual 欄的判讀檔(第 3 層引 S1、第 2 層引〈範圍〉)→ choice-points 那兩行跟改動前逐字相同;
    沒有 sources、src_text 欄的舊清單檔 → 引計劃的判讀照常收件。判準來源:Projects/選擇點判讀誤報修補_計劃 預期值表 S8 列、〈範圍〉1、4。
    翻紅釘:讀端把沒有 cite_manual 當真 → 第 3 層那行多了人工驗字樣而紅;收件要求 sources → 舊清單檔那條紅。"""
    import hashlib
    import json as _j
    roots = []
    try:
        root, fake, lid, _t, _rec, _ans = _ckl_setup(3, None)
        roots += [root, fake]
        lp = Path(root) / ".lumos" / "note-audit" / "choice-layer" / f"{lid}.json"
        lst = _j.loads(lp.read_text(encoding="utf-8"))
        lst.pop("src_text", None)
        for v in lst.get("items", {}).values():
            v.pop("sources", None)
        lp.write_text(_j.dumps(lst, ensure_ascii=False) + "\n", encoding="utf-8")
        ans = _ckl_write(root, _ckl_ans(3, {2: 2, 3: 3}))
        roots.append(ans)
        r = _ckl_cmd(root, fake, str(ans), "--list", lid)
        check("S8 沒有 sources、src_text 欄的舊清單檔 → 引計劃的判讀照常收件 rc0", r.returncode == 0, f"rc={r.returncode} {r.stderr[-500:]}")
        gp = Path(root) / "docs" / ".governance-log.jsonl"
        lines = gp.read_text(encoding="utf-8").splitlines()
        out = []
        for ln in lines:
            d = _j.loads(ln) if ln.strip().startswith("{") else None
            if d and d.get("gate") == "choice-kill" and d.get("kind") == "layer" and d.get("judgment"):
                jp = Path(root) / d["judgment"]
                doc = _j.loads(jp.read_text(encoding="utf-8"))
                doc.pop("cite_manual", None)
                body = _j.dumps(doc, ensure_ascii=False, sort_keys=True, indent=1) + "\n"
                sha = hashlib.sha256(body.encode("utf-8")).hexdigest()
                (jp.parent / f"{sha}.json").write_text(body, encoding="utf-8")
                d["judgment"], d["judgment_sha"] = f"governance/choice-layers/{sha}.json", sha
                ln = _j.dumps(d, ensure_ascii=False)
            out.append(ln)
        gp.write_text("\n".join(out) + "\n", encoding="utf-8")
        at = _ckl_points(root, fake)
        check("S8 舊形狀判讀檔:choice-points 第 2、3 層那兩行跟改動前逐字相同",
              at.get(_ck_loc(2), "").endswith("  第 2 層 正文寫了、條款沒收:Projects/選擇_計劃〈範圍〉「兩個物件內容一樣但不是同一個實例時,要判成不同」")
              and at.get(_ck_loc(3), "").endswith("  第 3 層 條款寫了、測試沒驗到:Projects/選擇_計劃#S1"), str(at))
    finally:
        _ck_cleanup(*roots)


def _ckl_gov_drop(root, kind):
    """版控治理帳拿掉某一種 kind 的事件(對照「沒有新事件時」),提交。"""
    p = Path(root) / "docs" / ".governance-log.jsonl"
    keep = [ln for ln in p.read_text(encoding="utf-8").splitlines() if f'"kind": "{kind}"' not in ln]
    p.write_text("\n".join(keep) + "\n", encoding="utf-8")
    _ckp_commit(root, [])


def _ckl_push_lines(r):
    """推送輸出裡選擇點那幾段的示例行(定位)集合與 rc。"""
    import re as _re
    out = r.stdout + r.stderr
    return r.returncode, sorted(set(_re.findall(r"^\s{8}(\S+:\d+)\s", out, _re.MULTILINE)))


def t_choice_reach_push_hint():
    """[選擇點存活回指 S9] 推送閘要求處置存活而那行沒有判讀 → 列在子原因「存活·未判讀」,經過條款的示例行附條款號、處置句含 choice-layer --template;
    子原因行數加總等於沒有 reach 事件時的存活行數,rc 與擋下清單相同。判準來源:計劃預期值表 S9 列、〈範圍〉11。
    翻紅釘:不拆子原因 → 「存活·未判讀」那條紅;示例不附條款號 → 那條紅。"""
    roots = []
    try:
        root, fake = _ckc_repo(2, {"__cov__": {"pass": {"alphaCase": [1]}}})
        roots += [root, fake]
        _ckc_run(root, fake)
        _ckp_commit(root, [])
        r = _ckp_push(root, fake)
        out = r.stdout
        check("S9 子原因「存活·未判讀」2 行、處置句含 choice-layer --template", _ckp_block_lines(out, "存活·未判讀") == 2 and "choice-layer --template" in out,
              out[-1500:])
        check("S9 經過條款的示例行附條款號", any(ln.strip().startswith(_ck_loc(1)) and "經過 Projects/選擇_計劃#S1" in ln for ln in out.splitlines()), out[-1500:])
        got = _ckl_push_lines(r)
        _ckl_gov_drop(root, "reach")
        r2 = _ckp_push(root, fake)
        check("S9 子原因行數加總、rc 與擋下的行跟沒有 reach 事件時相同", _ckl_push_lines(r2) == got and _ckp_block_lines(r2.stdout, "存活") == 2 and got[0] != 0,
              f"{got} {_ckl_push_lines(r2)}")
    finally:
        _ck_cleanup(*roots)


def t_choice_layer_push_hint():
    """[選擇點存活回指 S16] 推送閘要求處置存活而那行有判讀 → 列在 存活·第N層,處置句照〈範圍〉11:第 1 層附業務問題、第 3 層不含 situation-rule、第 4 層含 lint-waive
    與「等價:」;待複核的處置句加重跑提示;第 4 層照樣擋;子原因行數加總、rc、擋下清單跟沒有 layer 事件時相同。判準來源:計劃預期值表 S16 列。
    翻紅釘:層改了擋不擋 → rc 那條紅;處置句共用一句 → 第 3、4 層那幾條紅。"""
    import re as _re
    roots = []
    try:
        root, fake, _lid, _t, rec, _a = _ckl_setup(5, {2: 1, 3: 2, 4: 3, 5: 4})
        roots += [root, fake]
        _ckp_commit(root, [])
        r = _ckp_push(root, fake)
        out = r.stdout
        blocks = {k: _re.search(r"\[選擇點\] " + k + r" \d+ 行[^\n]*\n((?:\s{8}[^\n]*\n)*)", out) for k in ("存活·第1層", "存活·第2層", "存活·第3層", "存活·第4層")}
        body = {k: (v.group(0) if v else "") for k, v in blocks.items()}
        check("S16 前置:記了四層", rec.returncode == 0 and all(_ckp_block_lines(out, k) == 1 for k in body), f"{rec.stderr[-300:]}\n{out[-2500:]}")
        check("S16 第 1 層示例附業務問題、處置句問人與 situation-rule", "當兩個值相等時" in body["存活·第1層"] and "situation-rule --point" in body["存活·第1層"] and "沒人回答就停下來等" in body["存活·第1層"], body["存活·第1層"])
        check("S16 第 2 層處置句照判讀引的那一句(計劃正文或旁證)補條款與邊界測試、依據有提交說明的先問人(2026-12-13 起,Projects/選擇點判讀誤報修補_計劃 第八條 WHY)",
              "旁證" in body["存活·第2層"] and "先問人" in body["存活·第2層"] and "〈範圍〉" in body["存活·第2層"], body["存活·第2層"])
        check("S16 第 3 層附條款號、處置句不含 situation-rule", "Projects/選擇_計劃#S1" in body["存活·第3層"] and "situation-rule" not in body["存活·第3層"]
              and "[test:]" in body["存活·第3層"], body["存活·第3層"])
        check("S16 第 4 層處置句含 lint-waive choice: 與「等價:」、照樣擋", "lint-waive choice:" in body["存活·第4層"] and "等價:" in body["存活·第4層"] and r.returncode != 0,
              body["存活·第4層"])
        got = _ckl_push_lines(r)
        _ckl_plan_edit(root, "系統 應 顯示輸入框 [test:alphaCase]", "系統 應 顯示輸入框與標題 [test:alphaCase]")
        r3 = _ckp_push(root, fake)
        check("S16 待複核的判讀照它的層歸子原因、處置句加重跑提示", _ckp_block_lines(r3.stdout, "存活·第3層") == 1 and "重跑 choice-layer --template 複核" in r3.stdout,
              r3.stdout[-2000:])
        _ckl_gov_drop(root, "layer")
        r2 = _ckp_push(root, fake)
        check("S16 子原因行數加總、rc、擋下的行跟沒有 layer 事件時相同", _ckl_push_lines(r2)[0] == got[0] and _ckl_push_lines(r2)[1] == got[1]
              and _ckp_block_lines(r2.stdout, "存活·未判讀") == 4 and _ckp_block_lines(out, "存活") == 4, f"{got} {_ckl_push_lines(r2)}")
    finally:
        _ck_cleanup(*roots)


# ── 等價要附證據(Projects/決定分類與等價證據與有值斷言_計劃 範圍 2)──
_CKE_TRIED = ["a 與 b 同一個實例 → true → true", "a 與 b 內容相同不同實例 -> false -> false",
              "a 與 b 都是空物件、建立時間相差一秒、其中一個是從快取讀回來的副本、另一個是剛建好的、兩者的雜湊值剛好一樣、比較前都轉成唯讀再排序欄位 → 結果是 false → 結果是 false"]  # 第三項超過 80 字:印出時不准截掉改壞後那段


def _cke_ans(n):
    """第 2 行第 4 層附兩組試過的輸入、第 3 行第 4 層沒附(未決)、第 4 行第 1 層。"""
    four = dict(_CKL_ANS[4], file=_CHOICE_MAIN)
    return [dict(four, fp=_ck_fp(2, n), tried=list(_CKE_TRIED)), dict(four, fp=_ck_fp(3, n)), dict(_CKL_ANS[1], file=_CHOICE_MAIN, fp=_ck_fp(4, n))]


def t_choice_layer_equiv_evidence():
    """[決定分類與等價證據與有值斷言 S6、S7、S9、S14] 第 4 層「等價」要列試過的輸入:形狀不對只退那一筆、第 1 到 3 層帶 tried 退;
    附了 → choice-points 印建議等價、試過幾組並逐項印;沒附 → 印未決、不建議放行與 --redo;〈要人處理的〉多「未決」一類、對帳照算;
    推送閘照舊擋在存活·第4層,建議那一句講未決不建議放行;situation-rule --point 對未決講不建議放行。判準來源:計劃預期值表 S6、S7、S9、S14 各列。
    翻紅釘:拿掉任一道形狀檢查 → S7 那一案被收而紅;未決不分類 → S6 未決那條紅;建議句沒改 → S9 紅。"""
    import json as _j
    m = _load_lumos_inproc()
    errs = m._choice_layer_tried_errs
    ok = [errs(list(_CKE_TRIED)), errs(["0 → 1 → 1"]), errs(["甲 -> 乙 -> 乙"]), errs([f"{i} → 0 → 0" for i in range(8)]), errs(["甲" * 98 + " → " + "乙" * 98 + " → " + "乙" * 98]),
          errs(["空清單 → 回 0 → 回0"]), errs(["{ x -> x + 1 } 套在 1 → 2 → 2"])]
    check("S7 ★對照★ 三組、一組 0 → 1 → 1(2 個實字以上)、ASCII 箭頭、剛好 8 項、剛好 300 字、改壞前後只差空白、輸入帶 -> 而用 → 隔開都收", ok == [[]] * 7, str(ok))
    e = errs(["a->b -> x -> x"])
    check("S7 只用 -> 隔開、輸入本身又帶 -> → 退,訊息教改用 →", bool(e) and "→" in e[0] and "輸入本身" in e[0], e)
    check("S7 作答格式先講輸入帶 -> 的改用 → 隔開(不等退件才講)", "輸入本身帶 -> 的,三段之間改用 →" in m._CHOICE_LAYER_ANSWER, m._CHOICE_LAYER_ANSWER[-400:])
    bad = {"是字串": "a → b", "null": None, "空清單": [], "9 項": [f"{i} → {i}" for i in range(9)], "沒有箭頭": ["輸入一 結果一"], "箭頭左邊空": ["→ 1 → 2"],
           "箭頭右邊空": ["1 → 2 → "], "含換行": ["1 →\n2"], "含控制字元": ["1 → 2\x07"], "重複(去掉空白後相同)": ["1 → 2 → 2", "1→2→2"], "不是字串的項": [3], "只有兩段": ["甲 → 乙"], "四段": ["1 → 2 → 2 → 2"],
           "改壞前後不同(那就不是等價)": ["空清單 → 回 0 → 回 1"], "雙向覆寫字元": ["1 → 2\u202e → 2\u202e"], "零寬字元": ["1 → 2\u200b → 2\u200b"],
           "行分隔字元": ["1 → 2\u2028 → 2\u2028"], "C1 控制字元": ["1 → 2\x85 → 2\x85"],
           "實字不足 2 個": ["1 → "], "箭頭兩邊只有標點": ["- → ."], "超過 300 字": ["甲" * 150 + " → " + "乙" * 150]}
    for name, v in bad.items():
        check(f"S7 第 4 層 tried {name} → 退", bool(errs(v)), f"{v!r} → {errs(v)}")
    roots = []
    try:
        n = 4
        root, fake, lid, _t, _rec, _a = _ckl_setup(n, {}, record=False)
        roots += [root, fake]
        one = dict(_CKL_ANS[1], file=_CHOICE_MAIN, fp=_ck_fp(4, n))
        four = dict(_CKL_ANS[4], file=_CHOICE_MAIN, fp=_ck_fp(2, n))
        for name, items in (("第 1 層帶 tried(空清單)", [dict(one, tried=[])]), ("第 4 層 tried 箭頭左邊空", [dict(four, tried=["→ 1 → 2"])]),
                            ("第 4 層 tried 兩項相同", [dict(four, tried=["1 → 2 → 2", "1 → 2 → 2"])])):
            r = _ckl_cmd(root, fake, str(_ckl_write(root, items, name="bad.json")), "--list", lid)
            check(f"S7 {name} → 那一筆退回、講 tried", r.returncode == 2 and "tried" in r.stderr and not _ck_gov(root, kind="layer"), f"rc={r.returncode} {r.stderr[-400:]}")
        r = _ckl_cmd(root, fake, str(_ckl_write(root, [dict(one, tried=["1 → 2"]), dict(four, tried=["0 → 1 → 1"])], name="mix.json")), "--list", lid)
        check("S7 一筆退、一筆收 → rc 1,只退帶 tried 的第 1 層", r.returncode == 1 and "第 1 筆" in r.stderr and "第 2 筆" not in r.stderr
              and len(_ck_gov(root, kind="layer")) == 1, f"rc={r.returncode} {r.stderr[-400:]}")
        rec = _ckl_cmd(root, fake, str(_ckl_write(root, _cke_ans(n))), "--list", lid)
        last = {e["fp"]: e for e in _ck_gov(root, kind="layer")}      # 同一行記過兩次:看帳上最後一筆指的那份判讀檔
        docs = {fp: _j.loads((Path(root) / e["judgment"]).read_text(encoding="utf-8")) for fp, e in last.items()}
        check("S7 判讀檔存 tried(附了的那筆);沒附的那筆沒有這欄", rec.returncode == 0 and docs.get(_ck_fp(2, n), {}).get("tried") == _CKE_TRIED
              and "tried" not in docs.get(_ck_fp(3, n), {"tried": 1}), f"{rec.returncode} {rec.stderr[-300:]} {list(docs.values())[:2]}")
        cp, _pts = _ckc_points(root, fake)
        out = cp.stdout
        lines = out.splitlines()
        at = lambda i: next((k for k, ln in enumerate(lines) if ln.startswith(f"  {_ck_loc(i)} ")), None)
        k2, k3 = at(2), at(3)
        check("S6 附證據那一行:建議等價、試過 3 組輸入", k2 is not None and "建議等價" in lines[k2] and "試過 3 組輸入" in lines[k2], out[-2500:])
        below = "\n".join(lines[k2 + 1:k2 + 6]) if k2 is not None else ""
        check("S6 附證據那一行底下逐項印三組(超過 80 字那組整句印出)", all(t in below for t in _CKE_TRIED), below)
        check("S6 沒附那一行:未決、不建議放行、--redo <檔:行>", k3 is not None and "未決" in lines[k3] and "不建議放行" in lines[k3] and "--redo <檔:行>" in lines[k3]
              and "建議等價(" not in lines[k3], lines[k3] if k3 is not None else out[-2000:])
        hum = out[out.find("要人處理的("):]
        check("S6〈要人處理的〉:未決 1 個、建議等價 1 個,對帳總數 3", "未決(說等價但沒列試過哪些輸入,不建議放行) 1 個:" in hum and "建議等價(要人放行) 1 個:" in hum
              and "對帳:存活 3 個 = 3(" in hum, hum[:1500])
        check("S6〈要人處理的〉附證據的那一行底下逐項印 tried", all(f"試過:{t}" in hum for t in _CKE_TRIED), hum[:1500])
        r = _sub_sr(root, fake, "--point", _ck_loc(3), "--parent", "none")
        check("S14 未決那一行 situation-rule --point → 擋下,講未決、不建議放行", r.returncode == 2 and "未決" in r.stderr and "不建議放行" in r.stderr, r.stderr[-500:])
        r = _sub_sr(root, fake, "--point", _ck_loc(2), "--parent", "none")
        check("S14 ★對照★ 附了試過的輸入那一行 → 照舊擋下、講先反證,不說未決", r.returncode == 2 and "反證" in r.stderr and "未決" not in r.stderr, r.stderr[-500:])
        _ckp_commit(root, [])
        r = _ckp_push(root, fake)
        body = r.stdout[r.stdout.find("[選擇點] 存活·第4層"):]
        check("S9 推送閘照舊擋在存活·第4層(2 行),建議那一句講未決不建議放行", r.returncode != 0 and _ckp_block_lines(r.stdout, "存活·第4層") == 2
              and "未決" in body[:900] and "不建議放行" in body[:900] and "lint-waive choice:" in body[:900], r.stdout[-2500:])
    finally:
        _ck_cleanup(*roots)


def t_choice_waive_tool_mark():
    """[決定分類與等價證據與有值斷言 S8、S14] lint-waive choice: 放行時另記當下的工具標記(放行檔與治理帳各一欄):未決那一行用等價放行 → 印提醒、照樣放行;
    附證據那一行用等價放行 → 不提醒、印試過的輸入;帳讀不了 → 讀不到、照樣放行;--list 印工具標記與人的標記,沒有這一欄的印沒記。
    判準來源:計劃預期值表 S8 三列、S14 lint-waive --list 那一列。翻紅釘:不記 tool_mark → 放行檔那條紅;標記取錯 → 未決那條紅;不比 label → 提醒那條紅。"""
    import json as _j
    import shutil
    m = _load_lumos_inproc()
    mark = m._choice_layer_tool_mark
    st = lambda layer, pending=False, **d: {"why": None, "seg": ({"layer": layer, "pending": pending, "doc": {"layer": layer, **d}}, None, False)}
    check("S8 工具標記的值:等價、未決、待複核、第 N 層、還沒判讀、讀不到", [mark(st(4, tried=["1 → 2 → 2"])), mark(st(4)), mark(st(4, True, tried=["1 → 2 → 2"])), mark(st(1)), mark(st(2)), mark(st(3)),
                                                         mark({"why": None, "seg": (None, None, False)}), mark({"why": None, "seg": None}), mark({"why": "治理帳讀不出來", "seg": None})]
          == ["等價", "未決", "待複核", "第 1 層", "第 2 層", "第 3 層", "還沒判讀", "還沒判讀", "讀不到"])
    roots = []
    try:
        n = 4
        root, fake, lid, _t, _rec, _a = _ckl_setup(n, {}, record=False)
        roots += [root, fake]
        _ckl_cmd(root, fake, str(_ckl_write(root, _cke_ans(n))), "--list", lid)

        def waive(loc, note, *extra):
            return subprocess.run([sys.executable, GRAPHCTL, "lint-waive", f"choice:{loc}", "--note", note, "--repo", str(root), "--diff", "main..HEAD", *extra], cwd=root,
                                  capture_output=True, text=True, env=_ck_env(fake), stdin=subprocess.DEVNULL, timeout=300)

        def wv():
            p = Path(root) / ".lumos" / "lint-waivers.json"
            return {w["file"] + ":" + w["key"].rsplit(":", 1)[-1]: w for w in (_j.loads(p.read_text(encoding="utf-8"))["waivers"] if p.is_file() else [])}
        fps = {i: _ck_fp(i, n) for i in (2, 3, 4)}
        r = waive(_ck_loc(3), "等價:兩種寫法在這裡結果一樣,輸入一定是同一個實例")
        w = wv().get(f"{_CHOICE_MAIN}:{fps[3]}") or {}
        check("S8 未決那一行用等價放行 → 放行成功、印一行工具的標記是未決", r.returncode == 0 and "工具的標記是未決" in r.stdout + r.stderr, f"rc={r.returncode} {r.stdout[-400:]} {r.stderr[-400:]}")
        check("S8 放行檔那一筆 tool_mark 是未決", w.get("tool_mark") == "未決", str(w))
        ev = [e for e in _ck_gov(root, gate="lint-new", kind="waived") if e.get("fp") == fps[3]]
        check("S8 治理帳那一筆也記 tool_mark,label 照舊", ev and ev[-1].get("tool_mark") == "未決" and ev[-1].get("label") == "等價", str(ev))
        r = waive(_ck_loc(2), "等價:兩種寫法在這裡結果一樣,輸入一定是同一個實例")
        w = wv().get(f"{_CHOICE_MAIN}:{fps[2]}") or {}
        check("S8 附證據那一行用等價放行 → 不提醒、印試過的輸入;tool_mark 是等價", r.returncode == 0 and "工具的標記是" not in r.stdout + r.stderr
              and all(t in r.stdout for t in _CKE_TRIED) and w.get("tool_mark") == "等價", f"rc={r.returncode} {r.stdout[-600:]} {w}")
        gl = Path(root) / "docs" / ".governance-log.jsonl"
        keep = gl.with_name("gov-keep.jsonl")
        shutil.copy(gl, keep)
        gl.unlink()
        gl.symlink_to(keep)
        r = waive(_ck_loc(4), "不是需求:這一行只是重構,沒有業務上的選擇")
        w = wv().get(f"{_CHOICE_MAIN}:{fps[4]}") or {}
        check("S8 治理帳讀不了時放行 → 放行成功、tool_mark 是讀不到", r.returncode == 0 and w.get("tool_mark") == "讀不到", f"rc={r.returncode} {r.stderr[-400:]} {w}")
        gl.unlink()
        shutil.move(keep, gl)
        p = Path(root) / ".lumos" / "lint-waivers.json"
        d = _j.loads(p.read_text(encoding="utf-8"))
        d["waivers"].append({"key": f"choice:{_CHOICE_MAIN}:舊的", "rule": "choice-kill", "file": _CHOICE_MAIN, "reason": "不適用:舊放行沒有工具標記這一欄",
                             "by": "t", "ts": "", "origin": "human", "acked": True})
        p.write_text(_j.dumps(d, ensure_ascii=False), encoding="utf-8")
        ls = subprocess.run([sys.executable, GRAPHCTL, "lint-waive", "--list", "--repo", str(root)], cwd=root, capture_output=True, text=True, env=_ck_env(fake),
                            stdin=subprocess.DEVNULL, timeout=120)
        row = next((ln for ln in ls.stdout.splitlines() if fps[3] in ln), "")
        check("S14 --list 未決那一行:工具標記:未決、人:等價", "工具標記:未決" in row and "人:等價" in row, ls.stdout[-1200:])
        check("S14 --list 沒有這一欄的放行印沒記", "工具標記:沒記(舊放行或整條放行)" in next((ln for ln in ls.stdout.splitlines() if "舊的" in ln), ""), ls.stdout[-1200:])
        root2, fake2, lid2, _t2, _r2, _a2 = _ckl_setup(n, {}, record=False)
        roots += [root2, fake2]
        _ckl_cmd(root2, fake2, str(_ckl_write(root2, _cke_ans(n))), "--list", lid2)
        _ckl_plan_edit(root2, "- [S3] 當人工檢查畫面", "- [S4] 當網路斷線,系統 應 顯示離線提示 [test:bravoCase]\n- [S3] 當人工檢查畫面")
        root, fake = root2, fake2
        r = waive(_ck_loc(2), "等價:兩種寫法在這裡結果一樣,輸入一定是同一個實例")
        w = wv().get(f"{_CHOICE_MAIN}:{fps[2]}") or {}
        check("S8 附證據但判讀待複核那一行用等價放行 → 提醒工具標記是待複核,照樣印試過的輸入(跟〈要人處理的〉同一份證據)",
              r.returncode == 0 and "工具的標記是待複核" in r.stdout and all(t in r.stdout for t in _CKE_TRIED) and w.get("tool_mark") == "待複核",
              f"rc={r.returncode} {r.stdout[-800:]} {r.stderr[-400:]} {w}")
    finally:
        _ck_cleanup(*roots)


def t_choice_layer_gov_stats():
    """[選擇點存活回指 範圍 10] gov --stats 選擇點段多覆蓋分類、判讀(四層與未判讀)、依覆蓋省掉三行:每行只數最新一筆、撤回算未判讀;依覆蓋省掉的
    壞法執行數是 cov_skipped 加總、測試支數是 cov_full - cov_selected 加總。判準來源:〈範圍〉10。翻紅釘:不取最新一筆 → 分類那條紅。"""
    import json as _j
    import shutil

    def ev(kind, **kw):
        return {"ts": "2026-11-27T10:00:00", "commit": "c", "gate": "choice-kill", "kind": kind, "hard": False, "nodes": [], "note": "x",
                "token": _os_mod.urandom(8).hex(), **kw}

    def ck(fp, verdict):
        return ev("choice-kill", file="F.kt", fp=fp, row="C-7", verdict=verdict, attempt=1, via="run", killing_test="", reason="", tests_sha="t", new_sha="n")

    def reach(fp, cls):
        return ev("reach", file="F.kt", fp=fp, new_sha="n", reach=cls, reach_clauses=[], reach_n=0, reach_why="", cov_sha="c", run_id="r")

    def layer(fp, n):
        return ev("layer", file="F.kt", fp=fp, layer=n, new_sha="n", judgment="", judgment_sha="", deps_sha="")
    rows = [ck("a", "survived"), ck("b", "survived"), ck("c", "survived"), ck("d", "killed"), reach("a", "none"), reach("a", "clause"), reach("b", "unknown"),
            layer("a", 3), layer("b", 1), layer("b", 0), ev("run", changed=3, mutant_lines=3, secs=5, cov_skipped=2, cov_full=10, cov_selected=4),
            ev("run", changed=3, mutant_lines=3, secs=5, cov_skipped=1, cov_full=6, cov_selected=6)]
    root, vault = _stats_fixture("gctl-ckl-st-", [_j.dumps(x, ensure_ascii=False) + "\n" for x in rows])
    try:
        out = run(vault, "gov", "--since", "9999", "--stats", expect_rc=0).stdout
        seg = out[out.find("改動選擇點"):]
        check("範圍 10 覆蓋分類每行最新一筆:經過條款 1、沒有條款經過 0、覆蓋不明 1", "覆蓋分類(每行最新一筆):經過條款 1、沒有條款經過 0、覆蓋不明 1" in seg, seg[:1500])
        check("範圍 10 判讀:第 3 層 1、其他 0(b 撤回),存活裡未判讀 2(b、c)", "第 1 層 0、第 2 層 0、第 3 層 1、第 4 層 0;存活裡未判讀 2" in seg, seg[:1500])
        check("範圍 10 依覆蓋省掉的壞法執行 3 個、測試 6 支", "依覆蓋省掉的壞法執行 3 個、測試 6 支" in seg, seg[:1500])
    finally:
        shutil.rmtree(root, ignore_errors=True)


# ── 選擇點存活回指第三段 代碼審 r1 修補 ──

def t_choice_plan_sections_variants():
    """[第三段 r1 M1(正確性 #1、通才 #1、邊界 #2、#3)] 計劃正文不含的二級節要容前後綴:`## 審計修正紀錄(r1)`、`## 審計修正紀錄(lumos-design-loop)`、
    全形括號、`## T3 審計修正紀錄`、`## §2 預期值表`、`## 驗收條款(全部有真測試、綠)` 都不算正文;一般的 `## 範圍` 照收;一級標題前後兩段〈前言〉
    段名不重複(第二段是〈前言〉#2)。判準來源:實際計劃的標題寫法(審查席引的例子)。翻紅釘:整串相等比對 → 變體那幾節被收而紅;初始段名沒登記 → 兩個〈前言〉而紅。"""
    m = _load_lumos_inproc()
    text = ("---\ntype: project\n---\n開頭一句\n# 標題\n標題底下一句\n## 範圍\n正文一句\n## 驗收條款(全部有真測試、綠)\n- [S1] 條款\n## §2 預期值表\n| a |\n"
            "## 審計修正紀錄(r1)\n舊紀錄甲\n## 審計修正紀錄(lumos-design-loop)\n舊紀錄乙\n## 審計修正紀錄(r2)\n舊紀錄丙\n## T3 審計修正紀錄\n舊紀錄丁\n### 子節\n舊紀錄戊\n"
            "## 不做\n不做一句\n")
    secs = m._choice_plan_sections(text)
    names = [n for n, _t in secs]
    body = "\n".join(t for _n, t in secs)
    check("M1 變體標題的審計修正紀錄(含子節)不算正文", "舊紀錄" not in body, str(secs))
    check("M1 r4 讀取器讀不到的驗收條款、預期值表變體留在正文(內容不會兩邊都看不到)", "- [S1]" in body and "| a |" in body, str(secs))
    check("M1 一般的節照收(〈範圍〉、〈不做〉)", "〈範圍〉" in names and "〈不做〉" in names, str(names))
    check("M1 一級標題前後的文字合成一段〈前言〉(r2 N2 起一級標題不切段)、段名不重複", names[0] == "〈前言〉" and "開頭一句" in secs[0][1]
          and "標題底下一句" in secs[0][1] and len(names) == len(set(names)), str(names))


def t_choice_layer_write_preflight():
    """[第三段 r1 M3(邊界 #1、正確性 #2)] 判讀記錄寫任何東西之前先把每份判讀檔組好、預檢大小:超過 _CHOICE_LAYER_DOC_MAX 的只退那一筆、其餘照寫(2026-12-15 起,原本整份拒收;Projects/選擇點減輕人工負擔_計劃);全部超過 → rc 2、一份檔都不寫;
    quote 另有原始字元上限(夾大量空白的引句實字數過得了,原始長度過不了)。翻紅釘:不預檢 → 超過上限那份也寫進去而紅;quote 只限實字數 → 夾空白那案被收而紅。"""
    import json
    import types
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckl-"))
    try:
        subprocess.run(["git", "init", "-q", str(tmp)], check=True)
        ctx = types.SimpleNamespace(deps=lambda d: "d" * 32)
        lst = {"id": "a" * 12, "at_sha": "b" * 40, "items": {"F.kt\tf1": {"new_sha": "n", "plans": ["P.md"]}, "F.kt\tf2": {"new_sha": "n", "plans": ["P.md"]}}}
        res = [{"file": "F.kt", "fp": "f1", "layer": 4, "before": "a", "after": "b", "basis": [], "question": "", "reason": "理由" * 6},
               {"file": "F.kt", "fp": "f2", "layer": 4, "before": "長" * 900, "after": "b", "basis": [], "question": "", "reason": "理由" * 6}]
        o = m._CHOICE_LAYER_DOC_MAX
        m._CHOICE_LAYER_DOC_MAX = 2000
        try:
            import contextlib
            import io
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as er:
                rc_all = m._choice_layer_write(tmp, lst, [(2, res[1])], ctx)
                none = not (tmp / "governance" / "choice-layers").exists() or not any((tmp / "governance" / "choice-layers").iterdir())
                rc = m._choice_layer_write(tmp, lst, [(1, res[0]), (2, res[1])], ctx)
        finally:
            m._CHOICE_LAYER_DOC_MAX = o
        d = tmp / "governance" / "choice-layers"
        fps = [json.loads(p.read_text(encoding="utf-8"))["fp"] for p in d.glob("*.json")] if d.exists() else []
        check("M3 唯一一筆超過單份上限 → rc2、一份判讀檔都不寫", rc_all == 2 and none, f"{rc_all} {er.getvalue()}")
        check("M3 第二份超過單份上限 → 只退第 2 筆、第 1 筆照寫、rc1", rc == 1 and fps == ["f1"] and "第 2 筆" in er.getvalue(), f"{rc} {fps} {er.getvalue()}")
        q = "當使用者開啟頁面,系統" + " " * 3000 + "應 顯示輸入框"
        v = {"clauses": {"S1": "- [S1] 當使用者開啟頁面,系統 應 顯示輸入框 [test:alphaCase]"}, "sections": [], "bound": {"S1"}}
        cx = types.SimpleNamespace(view=lambda p: v)
        errs, _ok = m._choice_layer_basis_errs([{"plan": "P.md", "where": "S1", "quote": q}], ["P.md"], cx)
        check("M3 quote 夾大量空白(實字數合格)→ 原始字元超過上限而拒收", any("引句" in e and "上限" in e for e in errs), str(errs))
    finally:
        _ck_cleanup(tmp)


def t_choice_layer_split_shared_plan():
    """[第三段 r2 N3(資源 #1、通才 #1;編排者實驗專案用 r1 版實跑 75 個存活仍切成 43 份)] 共用的計劃材料(條款、預期值表、正文)跟存活自己的材料分開算:
    共用材料超過 _CHOICE_LAYER_SHARED_MAX(份上限的一半)的計劃整份另存一支旁檔、整份清單共用,材料只附指路與條款號;份上限只拿存活自己的材料比,超過才減半,
    單一存活自己就超過時那份只放它一個、原因寫存活材料太大。三案:大計劃加 25 個小存活 → 2 份、計劃走旁檔;小計劃加一個超大宣告的存活 → 那個存活單獨一份、
    原因是存活材料太大;小計劃加 25 個小存活 → 照 20 個一份、不走旁檔。翻紅釘:計劃材料算進份上限 → 第一案切碎而紅;單一存活超過標成計劃太大 → 第二案紅。"""
    import types
    m = _load_lumos_inproc()
    big = m._CHOICE_LAYER_PART_BYTES
    xs = [{"line": i} for i in range(25)]
    small = lambda its: 1000 * len(its)
    parts = m._choice_layer_split([("P", xs)], small)
    vbig = {"clauses": {"S1": "- [S1] " + "很長的條款" * 40000}, "bound": set(), "expected": "", "sections": []}
    vsmall = {"clauses": {"S1": "- [S1] 短條款"}, "bound": set(), "expected": "", "sections": [("〈範圍〉", "一句")]}
    sides = m._choice_layer_plan_sides(types.SimpleNamespace(view=lambda p: vbig if p == "Big.md" else vsmall), ["Big.md", "Small.md"], "a" * 12)
    check("N3 大計劃(共用材料超過門檻)→ 走旁檔、小計劃不走;25 個小存活 → 2 份(20、5)、沒有超過原因",
          set(sides) == {"Big.md"} and sides["Big.md"].endswith(".md") and [len(p[0]) for p in parts] == [20, 5] and not any(p[1] for p in parts),
          f"{sides} {[(len(p[0]), p[1]) for p in parts]}")
    huge = lambda its: sum((big + 5) if x["line"] == 3 else 1000 for x in its)
    parts = m._choice_layer_split([("P", xs[:6])], huge)
    alone = [p for p in parts if any(x["line"] == 3 for x in p[0])]
    check("N3 一個存活自己就超過 → 它單獨一份、原因寫存活材料太大(不是計劃太大)", len(alone) == 1 and len(alone[0][0]) == 1 and "存活" in alone[0][1]
          and "計劃" not in alone[0][1] and sum(len(p[0]) for p in parts) == 6, str([(len(p[0]), p[1]) for p in parts]))
    parts = m._choice_layer_split([("P", xs)], small)
    check("N3 ★對照★ 小計劃加 25 個小存活 → 照 20 個一份", [len(p[0]) for p in parts] == [20, 5], str([len(p[0]) for p in parts]))


def t_choice_layer_template_parts():
    """[第三段 r1 合約 #3、O1、正確性 #5] 端到端:清單真的有 2 份時 --part 2 --list 取到原本第 2 份(內容雜湊同清單記的);計劃正文太大另存時,同一份計劃的
    正文旁檔整份清單只寫一份、各份共用;讀回第 1 份失敗 → rc2 印原因、不印字面 None。翻紅釘:旁檔每份各寫一份 → 兩個旁檔而紅。"""
    import json as _j
    roots = []
    try:
        clauses = _CKL_CLAUSES + "\n## 背景\n\n" + ("很長的背景說明一句話。" * 12000) + "\n"
        root, fake = _ck_repo(4, {"alphaCase": {"kill": [1]}}, clauses=clauses)
        roots += [root, fake]
        _ck_run(root, fake)

        def go(mm):
            with _sd_swap(mm, _CHOICE_LAYER_PART_MAX=2):      # 整個程序共用同一份模組:不換回,同一片後面的測試會讀到替身
                return mm.cmd_choice_layer(mm.Env(Path(root) / _KSP_V), template=True, diff="main..HEAD")
        rc, _out, err = _ckm_inproc(root, fake, go)
        lid = _ckl_lid(types_ns(stderr=err))
        wd = Path(root) / ".lumos" / "note-audit" / "choice-layer"
        lst = _j.loads((wd / f"{lid}.json").read_text(encoding="utf-8")) if lid else {}
        sides = sorted(wd.glob(f"{lid}-plan-*.md")) if lid else []
        check("合約 #3 前置:3 個存活、每份最多 2 → 2 份", rc == 0 and len(lst.get("parts") or []) == 2, f"{rc} {err[-400:]}")
        p2 = _ckl_cmd(root, fake, "--part", "2", "--list", lid)
        import hashlib
        check("合約 #3 --part 2 --list 取到原本第 2 份(內容雜湊同清單記的)", p2.returncode == 0
              and hashlib.sha256(p2.stdout.encode("utf-8")).hexdigest()[:32] == lst["parts"][1]["sha"], p2.stderr[-300:])
        check("O1 計劃正文另存:同一份計劃的旁檔整份清單只寫一份、兩份材料都指到它", len(sides) == 1 and all(str(sides[0].name) in (wd / f"{lid}-{n}.md").read_text(encoding="utf-8")
                                                                         for n in (1, 2)), f"{sides} {err[-300:]}")

        def bad(mm):
            with _sd_swap(mm, _CHOICE_LAYER_PART_MAX=2, _choice_layer_read_part=lambda wd_, lid_, n: (None, "那一份的內容跟清單記的不同")):
                return mm.cmd_choice_layer(mm.Env(Path(root) / _KSP_V), template=True, diff="main..HEAD", redo=[_ck_loc(2)])
        rc2, out2, err2 = _ckm_inproc(root, fake, bad)
        check("正確性 #5 讀回第 1 份失敗 → rc2、印原因、不印 None", rc2 == 2 and "None" not in out2 and "內容跟清單記的不同" in err2, f"{rc2} {out2[-200:]} {err2[-300:]}")
    finally:
        _ck_cleanup(*roots)
    mm = _load_lumos_inproc()
    check("共用模組換過的都換回來了(不留給同一片後面的測試)", mm._CHOICE_LAYER_PART_MAX != 2 and mm._choice_layer_read_part.__name__ == "_choice_layer_read_part")


def _ckl_fresh_template(root, fake, part_max):
    """另載一份 lumos 模組(不沾別支測試在共用模組上留下的替身)、每份最多 part_max 個存活,行程內跑 choice-layer --template → (rc, 標準錯誤)。"""
    import contextlib
    import importlib.machinery
    import importlib.util
    import io
    loader = importlib.machinery.SourceFileLoader("_lumos_cl_fresh", GRAPHCTL)
    spec = importlib.util.spec_from_loader("_lumos_cl_fresh", loader)
    mm = importlib.util.module_from_spec(spec)
    loader.exec_module(mm)
    mm._CHOICE_LAYER_PART_MAX = part_max
    o_env, o_cwd = dict(_os_mod.environ), _os_mod.getcwd()
    _os_mod.environ.update(_ck_env(fake))
    _os_mod.chdir(root)
    out, err = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = mm.cmd_choice_layer(mm.Env(Path(root) / _KSP_V), template=True, diff="main..HEAD")
    finally:
        _os_mod.chdir(o_cwd)
        _os_mod.environ.clear()
        _os_mod.environ.update(o_env)
    return rc, err.getvalue()


def t_choice_layer_mode_conflict():
    """[選擇點變異回報修補 S1、S2] choice-layer 四種模式(撤回、取份、出材料、記判讀)互斥:主模式照先後取排最前的,其餘模式開關與主模式不讀的選項
    一律 rc 2、點名、治理帳不多一筆、不印材料;結果檔加 --part 那句明講「--part 是印材料用」;結果檔加 --template 兩條路都給。
    取份照手冊帶著出材料那次的 --template 照印;另帶 --diff/--branch/--redo 照清單取份、標準錯誤明講不看。
    判準來源:計劃預期值表 S1、S2 各列(Issue choice-layer給結果檔又帶part時不記帳也不說;選擇點存活回指條款計劃範圍 8 文法)。
    應抓到的錯:先命中的模式直接走、後面給的選項靜默忽略(現行)——S1 那案會印材料 rc 0;取份把出材料選項也擋掉 → 照抄手冊下法那兩案紅。"""
    import hashlib
    import json as _j
    roots = []
    try:
        root, fake = _ck_repo(4, {"alphaCase": {"kill": [1]}}, clauses=_CKL_CLAUSES)
        roots += [root, fake]
        _ck_run(root, fake)
        rc, err = _ckl_fresh_template(root, fake, 2)
        lid = _ckl_lid(types_ns(stderr=err))
        wd = Path(root) / ".lumos" / "note-audit" / "choice-layer"
        lst = _j.loads((wd / f"{lid}.json").read_text(encoding="utf-8")) if lid else {}
        check("S2 前置:3 個存活、每份最多 2 → 清單 2 份", rc == 0 and len(lst.get("parts") or []) == 2, f"{rc} {err[-400:]}")
        ans = _ckl_write(root, _ckl_ans(4, {2: 1}))
        gov = Path(root) / "docs" / ".governance-log.jsonl"

        def n_gov():
            return len(gov.read_text(encoding="utf-8").splitlines()) if gov.is_file() else 0
        loc = _ck_loc(2)
        before = n_gov()
        r1 = _ckl_cmd(root, fake, str(ans), "--list", lid, "--part", "1")
        check("S1 結果檔加 --list --part 1 → rc 2、標準錯誤講 --part 是印材料用、標準輸出空、帳不多一筆",
              r1.returncode == 2 and "--part 是印材料用" in r1.stderr and r1.stdout == "" and n_gov() == before,
              f"rc={r1.returncode}\n{r1.stdout[:300]}\n{r1.stderr[-400:]}")
        bad = (("結果檔加 --template", (str(ans), "--list", lid, "--template"), ("--template",)),
               ("結果檔加 --withdraw", (str(ans), "--list", lid, "--withdraw", loc), ("--withdraw",)),
               ("--withdraw 加 --part", ("--withdraw", loc, "--part", "1", "--list", lid), ("--part",)),
               ("結果檔加 --redo", (str(ans), "--list", lid, "--redo", loc), ("--redo",)),
               ("--template 加 --reason", ("--template", "--reason", "理由寫了十個字以上的說明"), ("--reason",)),
               ("結果檔加 --part 0", (str(ans), "--list", lid, "--part", "0"), ("--part",)))
        for label, args, words in bad:
            before = n_gov()
            r = _ckl_cmd(root, fake, *args)
            check(f"S2 {label} → rc 2、點名 {'、'.join(words)}、帳不多一筆、不印材料",
                  r.returncode == 2 and all(w in r.stderr for w in words) and r.stderr.startswith("擋下:") and n_gov() == before
                  and "## 作答格式" not in r.stdout, f"rc={r.returncode}\n{r.stdout[:200]}\n{r.stderr[-400:]}")
            if label == "結果檔加 --template":
                check("S2 結果檔加 --template → 兩條路都給(拿掉 --template、拿掉結果檔)", "拿掉 --template" in r.stderr and "拿掉結果檔" in r.stderr, r.stderr[-400:])
        want2 = lst["parts"][1]["sha"] if len(lst.get("parts") or []) == 2 else "?"
        g = _ckl_cmd(root, fake, "--template", "--part", "2", "--list", lid)
        check("S2 --template --part 2 --list → rc 0、照印第 2 份(內容雜湊同清單記的)、不講不看", g.returncode == 0
              and hashlib.sha256(g.stdout.encode("utf-8")).hexdigest()[:32] == want2 and "不看" not in g.stderr, f"rc={g.returncode} {g.stderr[-300:]}")
        h = _ckl_cmd(root, fake, "--template", "--diff", "A..B", "--redo", loc, "--part", "2", "--list", lid)
        check("S2 --template --diff --redo --part 2 --list → rc 0、照印第 2 份、標準錯誤講這次的 --diff/--branch/--redo 不看", h.returncode == 0
              and hashlib.sha256(h.stdout.encode("utf-8")).hexdigest()[:32] == want2 and "這次的 --diff/--branch/--redo 不看" in h.stderr,
              f"rc={h.returncode} {h.stderr[-300:]}")
    finally:
        _ck_cleanup(*roots)
    # 每個模式帶齊計劃〈做法〉1 表上它讀的選項(含 --branch)都不擋(編排者首輪自己變異:讀表拿掉 --branch 端到端照綠)
    m = _load_lumos_inproc()
    for mode, reads in (("withdraw", {"reason", "diff_range", "branch"}), ("part", {"list", "template", "diff_range", "branch", "redo"}),
                        ("template", {"diff_range", "branch", "redo"}), ("result", {"list"})):
        got = m._choice_layer_mode_conflict({mode} | reads)
        check(f"S2 {mode} 帶齊它讀的選項({'、'.join(sorted(reads))})→ 不擋", got is None, str(got))


def types_ns(**kw):
    import types
    return types.SimpleNamespace(**kw)


def t_choice_layer_minor_r1():
    """[第三段 r1 邊界 #4、#6、通才 #2、架構對齊 #2] 份清單 parts/items 內層形狀不對 → rc2「清單不在了」不丟堆疊;顯示用的出處取記錄時驗過的那一項(cite),
    取不到不印 None;待複核的重跑提示只加在存活子原因;一筆都不合格時前綴「擋下:」、12 筆全列不截斷(漏列的那筆沒人會補)、結果檔帶 BOM 照讀。
    翻紅釘:各道拿掉 → 對應那條紅。"""
    import json as _j
    m = _load_lumos_inproc()
    roots = []
    try:
        root, fake, lid, _t, _rec, _a = _ckl_setup(3, {}, record=False)
        roots += [root, fake]
        wd = Path(root) / ".lumos" / "note-audit" / "choice-layer"
        good = (wd / f"{lid}.json").read_text(encoding="utf-8")
        many = [dict(_CKL_ANS[1], file=_CHOICE_MAIN, fp=f"nope{i}") for i in range(12)]
        bom = Path(root).parent / f"{Path(root).name}-bom.json"
        bom.write_text(_j.dumps(many, ensure_ascii=False), encoding="utf-8-sig")
        r = _ckl_cmd(root, fake, str(bom), "--list", lid)
        lines = [x for x in r.stderr.splitlines() if x.startswith("  - ")]
        check("架構對齊 #2 帶 BOM 的結果檔照讀;拒收前綴「擋下:」、12 筆逐筆列出不截斷", r.returncode == 2 and r.stderr.startswith("擋下:判讀結果有 12 筆不合")
              and len(lines) == 12 and all(any(f"第 {i} 筆" in x for x in lines) for i in range(1, 13)) and "另有" not in r.stderr, r.stderr[-1500:])
        d = _j.loads(good)
        d["items"] = {"x": 3}
        (wd / f"{lid}.json").write_text(_j.dumps(d), encoding="utf-8")
        r2 = _ckl_cmd(root, fake, str(_ckl_write(root, _ckl_ans(3, {2: 1}))), "--list", lid)
        d["items"], d["parts"] = _j.loads(good)["items"], [3]
        (wd / f"{lid}.json").write_text(_j.dumps(d), encoding="utf-8")
        r3 = _ckl_cmd(root, fake, "--part", "1", "--list", lid)
        check("邊界 #4 清單 items 或 parts 內層形狀不對 → rc2「清單不在了」、不丟堆疊", all(x.returncode == 2 and "清單不在了" in x.stderr and "Traceback" not in x.stderr
                                                                      for x in (r2, r3)), r2.stderr[-300:] + r3.stderr[-300:])
    finally:
        _ck_cleanup(*roots)
    doc = {"layer": 3, "basis": [{"plan": "Projects/P.md", "where": "S9", "quote": "q" * 10}, {"plan": "Projects/P.md", "where": "S1", "quote": "q" * 10}], "cite": 1}
    t = m._choice_layer_text({"layer": 3, "pending": False, "doc": doc})
    t0 = m._choice_layer_text({"layer": 2, "pending": False, "doc": {"layer": 2, "basis": []}})
    check("邊界 #6 顯示取記錄時驗過的那一項(cite);取不到不印 None", t.endswith("Projects/P#S1") and "None" not in t0, f"{t} | {t0}")
    aux = {("F.kt", "f"): {"seg": ({"layer": 3, "pending": True, "doc": doc}, None, False)}}
    xs = [{"file": "F.kt", "fp": "f"}]
    check("通才 #2 待複核的重跑提示只加在存活子原因", "複核" in m._choice_push_fix("存活·第3層", xs, aux) and "複核" not in m._choice_push_fix("跑不出結果", xs, aux), "")


def t_choice_layer_gov_layer_range():
    """[第三段 r1 邊界 #5] gov 的 layer_last 只收 0 到 4(跟讀側 _choice_ledger_aux 同一判法):layer 7 的事件不算。翻紅釘:不限範圍 → 判讀那行多出第 7 層的筆數而紅。"""
    m = _load_lumos_inproc()
    c = {"layer_last": {}}
    m._gov_choice_count_layer(c, {}, {"file": "F", "fp": "a", "layer": 7})
    m._gov_choice_count_layer(c, {}, {"file": "F", "fp": "b", "layer": 2})
    check("邊界 #5 layer 7 不收、layer 2 收", c["layer_last"] == {("F", "b"): 2}, str(c))


def t_choice_layer_bookkeeping():
    """[第三段 r1 合約 #4] governance/choice-layers/ 在簿記豁免裡:只新增判讀檔的提交不讓代碼審留痕失效、不算小改動閘的改動量;放在別的 governance 夾的同一個檔
    (對照組)會讓留痕失效。寫法照 t_note_audit_reread_verdicts_bookkeeping。"""
    m = _load_lumos_inproc()
    check("①在簿記目錄清單裡", "governance/choice-layers/" in m._BOOKKEEPING_DIRS, str(m._BOOKKEEPING_DIRS))
    root, base = _na_repo()
    body = '{"layer": 3, "basis": [{"quote": "subprocess.run(password) UPDATE users SET a=1; eval(y)"}]}\n'
    name = "a" * 64 + ".json"
    _nh_file(root, f"governance/choice-layers/{name}", body)
    _nh_commit(root, "judgment only")
    tip = _na_head(root)
    files, _why = m._sc_changed_files(root, f"{base}..{tip}", _NA_VAULT)
    check("②小改動閘的改動量不算判讀檔", files is not None and not any("choice-layers" in f[0] for f in files), str(files))
    ok, why = m._codeloop_record_valid(root, base, tip)
    check("③只新增判讀檔不讓代碼審留痕失效", ok, why)
    root2, base2 = _na_repo()
    _nh_file(root2, f"governance/other/{name}", body)
    _nh_commit(root2, "not bookkeeping")
    ok2, why2 = m._codeloop_record_valid(root2, base2, _na_head(root2))
    check("④對照組:別的 governance 夾的同一個檔會讓留痕失效", not ok2, why2)


def t_choice_kill_survivor_list_swapped():
    """[第三段 r1 正確性 #4、通才 #4] choice-kill 跑完印的「存活與分類」對這次換過候選的行用換後的壞法:候選 1 編不過、換候選 2、開覆蓋判沒有條款經過 →
    清單那一行印「沒有條款經過 未判讀」(用候選 1 的 new_sha 算 cov_sha 會對不上、印成未分類)。翻紅釘:清單用掃描時的壞法 → 未分類而紅。"""
    import json as _j
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckcc-"))
    roots = [tmp]
    try:
        cat = _ckcc_cat(tmp)
        root, fake = _ckc_repo(1, {"__cov__": {"pass": {}}})
        roots += [root, fake]
        _cp, _ln, ops = _ckcc_points(root, fake, cat)
        cc = tmp / "cc.json"
        cc.write_text(_j.dumps({"bad": [f"a1 {ops.get(_ck_loc(1))} b1"]}), encoding="utf-8")
        r = _ckc_run(root, fake, LUMOS_KT_CATALOG=str(cat), CK_COMPILE=str(cc))
        lines = [ln for ln in r.stdout.splitlines() if ln.startswith("    " + _CHOICE_MAIN)]
        check("正確性 #4 換過候選的行在存活清單印分類(沒有條款經過 未判讀)", _ck_gov(root, kind="invalid") and lines and lines[0].endswith("沒有條款經過 未判讀"),
              f"{lines}\n{r.stdout[-800:]}\n{r.stderr[-300:]}")
    finally:
        _ck_cleanup(*roots)


def t_choice_compile_suspect_cap():
    """[第三段 r1 資源 #2] 同一支檔嫌疑多時,每批單獨確認最多 _CHOICE_COMPILE_SOLO_MAX 個,依跟錯誤行的距離排(最近的先);其餘照現在交給測試階段。
    12 個同檔壞法、只有 1 個真的編不過(錯誤報在它上一行)→ 單獨編不超過上限、那一個記 invalid。翻紅釘:不限次 → 單獨編 12 次而紅;不照距離排 → 那一個沒輪到而紅。"""
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckcc-"))
    try:
        n = 12
        files = {"A.kt": "".join(f"val v{i} = 1\n" for i in range(n))}
        plist = [{"group": f"A:{i}", "file": "A.kt", "old": f"val v{i} = 1", "new": f"val v{i} = {'BAD' if i == n - 1 else 2}", "test": "t"} for i in range(n)]
        kc, calls, log = _ckcc_unit(m, tmp, files, plist, shift=-1)
        kc.batches(kc.units())
        snaps = len(log.read_text(encoding="utf-8").splitlines())
        check("資源 #2 單獨確認不超過上限、最近錯誤行的那一個記 invalid", calls == [(f"A:{n - 1}", False)] and snaps <= 1 + m._CHOICE_COMPILE_SOLO_MAX + 1,
              f"{calls} {snaps}")
    finally:
        _ck_cleanup(tmp)


def t_kill_mtime_settle_shared():
    """[第三段 r1 架構對齊 #1] 還原後讀回修改時間只有一份(_kill_mtime_settle):_kill_revert 的後半、合批編譯 git checkout 失敗改直接寫回原文那條路都走它。
    翻紅釘:restore 那條路改回手寫 → 寫回原文那案沒記到而紅。"""
    import types
    m = _load_lumos_inproc()
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ckcc-"))
    seen = []
    orig = m._kill_mtime_settle
    try:
        m._kill_mtime_settle = lambda t, ms: (seen.append(Path(t).name), orig(t, ms))[1]
        (tmp / "A.kt").write_text("val a = 3\n", encoding="utf-8")
        c = types.SimpleNamespace(wt=str(tmp), wt_real=_os_mod.path.realpath(str(tmp)), mstate={"w": 0, "r": 0, "unsure": set()}, results=[], plat="p", gkey=("p", None), module=None,
                                  run_cmd="x", floor=20.0, run_dir=str(tmp), plist=[])
        kc = m._KillCompile(m._KillPrep(_ckm_time.monotonic() + 600, set(), {}, None), c)
        t = _os_mod.path.realpath(str(tmp / "A.kt"))
        kc.restore([t], {t: "val a = 1\n"})
        check("架構對齊 #1 git checkout 失敗、直接寫回原文 → 修改時間走 _kill_mtime_settle、內容回原版", seen == ["A.kt"]
              and (tmp / "A.kt").read_text(encoding="utf-8") == "val a = 1\n", str(seen))
    finally:
        m._kill_mtime_settle = orig
        _ck_cleanup(tmp)


def t_choice_plan_sections_exact_names():
    """[第三段 r2 N1(邊界 #1、通才 #3、架構對齊 #1)] 不算正文的節要「整個標題就是那個節名」:可帶一個節號前綴(§數字或大寫字母加數字的代號)加空白、節名後只容空白
    或一個括號說明(半形或全形括號到行尾)。該排除:審計修正紀錄(r1)、審計修正紀錄（design-loop，…）、T3 審計修正紀錄、§5 審計修正紀錄、驗收條款(全部有真測試、綠)、
    預期值表;不該排除:審計修正紀錄外篇、驗收條款與範例、預期值表格式說明、預期值表的說明、非驗收條款。翻紅釘:只錨開頭 → 不該排除那組被排除而紅。"""
    m = _load_lumos_inproc()
    out_ = ["審計修正紀錄(r1)", "審計修正紀錄（design-loop，r3）", "T3 審計修正紀錄", "§5 審計修正紀錄", "預期值表",
            "審計修正紀錄外篇"]   # r3 H 起含「審計修正紀錄」一律排除(明文取捨,見 _choice_layer_not_body)
    keep = ["驗收條款與範例", "預期值表格式說明", "預期值表的說明", "非驗收條款", "驗收條款(全部有真測試、綠)"]   # r4:讀取器讀不到的留在正文
    text = "".join(f"## {t}\n內文{k}\n" for k, t in enumerate(out_ + keep))
    names = [n for n, _t in m._choice_plan_sections(text)]
    check("N1 該排除的一個都不在正文", not any(f"〈{t}〉" in names for t in out_), str(names))
    check("N1 不該排除的都在正文", all(f"〈{t}〉" in names for t in keep), str(names))


def t_choice_plan_sections_preface():
    """[第三段 r2 N2(邊界 #2)] 第一個二級標題之前的文字(一級標題前後都算)合成同一段〈前言〉,一級標題不切段:只有一級標題下有導言 → 一段〈前言〉;
    一級標題前後都有文字 → 一段〈前言〉含兩句;沒有導言 → 不產生空的〈前言〉。翻紅釘:一級標題切段 → 第二案兩段或段名帶 #2 而紅。"""
    m = _load_lumos_inproc()
    a = m._choice_plan_sections("---\ntype: project\n---\n# 標題\n導言一句\n## 範圍\n正文\n")
    b = m._choice_plan_sections("---\ntype: project\n---\n開頭一句\n# 標題\n導言一句\n## 範圍\n正文\n")
    c = m._choice_plan_sections("---\ntype: project\n---\n# 標題\n## 範圍\n正文\n")
    check("N2 只有一級標題下有導言 → 一段〈前言〉", a == [("〈前言〉", "導言一句"), ("〈範圍〉", "正文")], str(a))
    check("N2 一級標題前後都有文字 → 合成一段〈前言〉", [n for n, _t in b] == ["〈前言〉", "〈範圍〉"] and "開頭一句" in b[0][1] and "導言一句" in b[0][1], str(b))
    check("N2 沒有導言 → 不產生空的〈前言〉", c == [("〈範圍〉", "正文")], str(c))


def t_choice_layer_text_old_doc():
    """[第三段 r2 正確性 #1、通才 #2] 舊判讀檔沒有 cite 欄位時退回舊判法(取第一個符合該層條件的 basis 項:第 3 層是條款號、第 2 層是段名),不顯示「(出處讀不到)」;
    有 cite 照 cite。翻紅釘:沒有 cite 就印出處讀不到 → 兩案紅。"""
    m = _load_lumos_inproc()
    d3 = {"layer": 3, "basis": [{"plan": "Projects/P.md", "where": "〈範圍〉", "quote": "q" * 10}, {"plan": "Projects/P.md", "where": "S4", "quote": "q" * 10}]}
    d2 = {"layer": 2, "basis": [{"plan": "Projects/P.md", "where": "S1", "quote": "q" * 10}, {"plan": "Projects/P.md", "where": "〈範圍〉", "quote": "那一句" * 4}]}
    t3 = m._choice_layer_text({"layer": 3, "pending": False, "doc": d3})
    t2 = m._choice_layer_text({"layer": 2, "pending": False, "doc": d2})
    check("正確性 #1 沒有 cite 的舊檔 → 第 3 層取第一個條款號、第 2 層取第一個段名", t3.endswith("Projects/P#S4") and "〈範圍〉「那一句" in t2
          and "讀不到" not in t3 + t2, f"{t3} | {t2}")


# 第三段 r3 H:repo 裡真的計劃二級標題(2026-11-27 從 docs/lumos-toolchain-knowledge/Projects/ grep 出全部含這三個詞的),逐條歸類。True = 不算正文(整節排除)。
_CKL_REAL_HEADS = {
    "M1 審計修正紀錄": True, "M2 審計修正紀錄": True, "T3 審計修正紀錄": True, "r1/r2 審計修正紀錄": True, "審計修正紀錄": True,
    "審計修正紀錄(lumos-design-loop)": True, "審計修正紀錄(r1)": True, "審計修正紀錄（design-loop，loop=multiplatform-test-binding，2026-07-02）": True,
    "補設計審裁定與審計修正紀錄": True,
    "設計(第三版:light r1 十一條+std r1 十七條折入,各條出處見〈審計修正紀錄〉)": False,   # 〈…〉裡是交叉引用,這一節是設計正文
    "預期值表": True, "驗收條款": True,
    # r4 架構對齊 #1:驗收條款、預期值表照讀取器判(_KT_SIT_ACCEPT_H2_RE、_EXPECTED_H2_RE);讀取器讀不到的帶說明標題留在正文,內容才不會兩邊都看不到
    "驗收條款(2026-09-17 落地版;每條綁一支 fixture 測試,全綠;S6/S7 各併了草稿兩條)": False, "驗收條款(全部有真測試、綠)": False,
    "驗收條款(半套;17 條測試已寫且綠,2026-09-17;r5 加 S12–S14;相依回歸 S15–S17)": False, "驗收條款：候選規格，實作前轉成真測試綁定": False,
}


def t_choice_plan_sections_real_heads():
    """[第三段 r3 H(邊界 #1、通才 #2、合約 #1);r4、r5 改判法] 二級標題文字裡含「審計修正紀錄」就整節排除(〈…〉交叉引用不算);驗收條款、預期值表照讀取器
    (_KT_SIT_ACCEPT_H2_RE、_EXPECTED_H2_RE)那幾節的整段排除,讀取器讀不到的帶說明標題(例「驗收條款(全部有真測試、綠)」)留在正文。語料是 repo 裡真的計劃標題
    (_CKL_REAL_HEADS,逐條歸類),另加人造反例:r1/r2、§5.1、t3 前綴、審計修正紀錄——r1、審計修正紀錄外篇(明文取捨:排除)都排除;§2 預期值表、驗收條款與範例、
    預期值表格式說明、預期值表的說明、非驗收條款是正文。
    翻紅釘:改判法讓任一條歸類變了 → 那一條紅。"""
    m = _load_lumos_inproc()
    fake = {"§5.1 審計修正紀錄": True, "t3 審計修正紀錄": True, "審計修正紀錄——r1": True, "審計修正紀錄外篇": True, "§2 預期值表": False,
            "〈審計修正紀錄〉": True, "〈審計修正紀錄 〈x〉": True, "〈審計修正紀錄 〈x〉 附錄": True, "驗收條款 ": True,
            "驗收條款與範例": False, "預期值表格式說明": False, "預期值表的說明": False, "非驗收條款": False, "範圍": False}
    heads = {**_CKL_REAL_HEADS, **fake}
    text = "".join(f"## {t}\n內文 {k}\n" for k, t in enumerate(heads))
    got = {n for n, _t in m._choice_plan_sections(text)}
    wrong = [t for t, out in heads.items() if (f"〈{t}〉" in got) == out]
    check("H 真實標題與反例逐條歸類對", not wrong, str(wrong))


def t_choice_plan_sections_reader_complement():
    """[第三段 r5 C(通才 #1、正確性 #1、邊界 #1、架構對齊 #1、合約 #2)] 計劃正文 = 讀取器沒讀走的行:每一行內容不是在正文、就是被驗收條款或預期值表的讀取器
    (_h2_section_lines 配 _KT_SIT_ACCEPT_H2_RE、_EXPECTED_H2_RE)讀走,恰好一邊。語料:repo 真標題(_CKL_REAL_HEADS 裡驗收條款、預期值表那幾條)加 CommonMark 合法的
    結尾井號(`## 驗收條款 ##`、`## 預期值表 #`)、前面沒有二級標題的 `### 驗收條款`、tab 與全形空白。翻紅釘:正文改回照標題字面判 → 結尾井號那幾案兩邊都沒有而紅。
    [r6 F(合約 #1)] 讀取器只回圍欄外的行,正文改扣讀取器那幾節的整段區間(_h2_section_lines 的 spans):節中間、節尾、檔尾、同名兩節的圍欄都不進正文;
    翻紅釘:區間在下一節、同名新節、檔尾任一處不收 → 對應那案紅。"""
    m = _load_lumos_inproc()
    heads = [f"## {t}" for t in _CKL_REAL_HEADS if "審計修正紀錄" not in t] + [
        "## 驗收條款 ##", "## 預期值表 #", "## 驗收條款 #####", "##\t驗收條款", "## 驗收條款\u3000", "## 驗收條款 ## x", "## 預期值表 \\#"]
    bad = []
    for k, h in enumerate(heads):
        for pre in ("", "# 標題\n\n", "### 驗收條款\n前文\n"):
            text = f"---\ntype: project\n---\n{pre}{h}\n- [S1] 內容{k}號\n\n## 範圍\n範圍{k}號\n"
            body = "\n".join(t for _n, t in m._choice_plan_sections(text))
            read = "\n".join(ln for rx in (m._KT_SIT_ACCEPT_H2_RE, m._EXPECTED_H2_RE) for _no, ln in (m._h2_section_lines(text, rx) or []))
            for word in (f"內容{k}號", f"範圍{k}號", "前文" if pre.startswith("###") else None):
                if word and (word in body) == (word in read):
                    bad.append((h, pre[:6], word, word in body))
    check("C 每一行恰好在正文或讀取器其中一邊", not bad, str(bad[:6]))
    t = "## 驗收條款\n- [S1] 甲\n### 子節\n乙\n## 範圍\n丙\n"
    got = dict(m._choice_plan_sections(t))
    check("C ★對照★ 讀取器讀得到的驗收條款(含三級子節)不進正文,範圍照收", got == {"〈範圍〉": "丙"}, str(got))
    fenced = {"節中間": "## 驗收條款\n- [S1] 甲\n```\n圍欄內字\n```\n乙\n## 範圍\n丙\n",
              "節尾": "## 預期值表\n| a |\n~~~\n圍欄內字\n~~~\n## 範圍\n丙\n",
              "檔尾": "## 範圍\n丙\n## 驗收條款\n- [S1] 甲\n```\n圍欄內字\n```\n",
              "兩節": "## 驗收條款\n- [S1] 甲\n```\n圍欄內字\n```\n## 驗收條款\n- [S2] 乙\n## 範圍\n丙\n"}
    leak = {k: m._choice_plan_sections(t) for k, t in fenced.items()}
    leak = {k: v for k, v in leak.items() if dict(v) != {"〈範圍〉": "丙"}}
    check("C 驗收條款、預期值表節裡的圍欄(節中間、節尾、檔尾)整段不進正文", not leak, str(leak))


def t_choice_plan_view_body_drops_clause_lines():
    """[第三段 r7 W(世界 #1)] 條款定義行只歸條款:驗收條款標題帶說明(讀取器讀不到那一節)時,條款讀取器 clause_bindings 照樣從全文抓到定義行,
    計劃正文要扣掉這些行(條款旁的說明句照樣留在正文),第 2 層才不會把條款原文當成「正文寫了」。語料:自造一份加 repo 裡真的 Projects/逃逸自動記_計劃
    (## 驗收條款(全部有真測試、綠))。翻紅釘:正文不扣條款定義行 → 兩案的條款原文都出現在正文而紅。"""
    m = _load_lumos_inproc()
    root = Path(__file__).resolve().parent.parent
    tidx = m._platform_test_index(root)
    text = "---\ntype: project\n---\n## 驗收條款(全部有真測試、綠)\n- [S1] 條款甲原文 [manual:人工看一次]\n說明句留在正文\n## 範圍\n丙\n"
    v = m._choice_plan_view(text, tidx)
    body = "\n".join(t for _n, t in v["sections"])
    check("W 自造:條款定義行不在正文、說明句與範圍在正文", v["clauses"].get("S1", "").find("條款甲原文") >= 0 and "條款甲原文" not in body
          and "說明句留在正文" in body and "丙" in body, f"{v['clauses']} {v['sections']}")
    real = root / "docs" / "lumos-toolchain-knowledge" / "Projects" / "逃逸自動記_計劃.md"
    rt = real.read_text(encoding="utf-8")
    rv = m._choice_plan_view(rt, tidx)
    rbody = "\n".join(t for _n, t in rv["sections"])
    leaked = [c for c, raw in rv["clauses"].items() if raw.strip() and raw.strip() in rbody]
    check("W 真計劃:每條條款定義行都不在正文", rv["clauses"] and not leaked, str(leaked[:3]))


def t_choice_plan_view_continuation_is_body():
    """[第三段 r8 W(世界 #1)] 條款只算定義那一行(跟條款讀取器 clause_bindings「一行一條」、規格閘算綁定同一個口徑):定義行底下的縮排續行與子項歸計劃正文,
    子項自己的 [test:] 也不算進那條條款的綁定——第 2 層把它判成「正文寫了、條款沒收」、建議補成獨立條款,跟規格閘一致(條款寫在驗收條款節裡時,續行跟整節一起排除,釘現狀)。兩邊口徑一起斷言:
    改成把續行併進條款(正文扣掉續行)而條款讀取器沒跟著改 → 正文那條紅;條款讀取器改成收續行的綁定 → 綁定那條紅,提醒正文要一起改。"""
    m = _load_lumos_inproc()
    tidx = m._platform_test_index(Path(__file__).resolve().parent.parent)
    text = "---\ntype: project\n---\n## 範圍\n- [S1] 條款甲 [manual:人工看一次]\n  - 子項乙只在安卓 [test:t_not_a_real_test_xyz]\n丙\n"
    v = m._choice_plan_view(text, tidx)
    body = "\n".join(t for _n, t in v["sections"])
    _pd, split, default, methods_for, hay_for, _l = tidx
    s1 = [r for r in m.clause_bindings(text, split, default, methods_for, hay_for) if r["id"] == "S1"]
    check("W 子項不算條款 S1 的綁定(條款讀取器一行一條)", s1 and not any("t_not_a_real_test_xyz" in str(x) for x in s1[0].get("refs") or []), str(s1))
    check("W 一般段落裡的條款:續行子項歸正文、條款只有定義行", "子項乙只在安卓" in body and "子項乙" not in v["clauses"].get("S1", "")
          and "條款甲" not in body and "丙" in body, f"{v['clauses']} {v['sections']}")
    t2 = "---\ntype: project\n---\n## 驗收條款\n- [S1] 條款甲 [manual:人工看一次]\n  - 子項乙只在安卓\n## 範圍\n丙\n"
    v2 = m._choice_plan_view(t2, tidx)
    check("W ★現狀★ 驗收條款節裡的續行跟整節一起排除(不在正文;要不要給判讀看見另議,見 Issues 第 20 條)",
          dict(v2["sections"]) == {"〈範圍〉": "丙"}, str(v2["sections"]))


def t_choice_layer_plan_sides_total():
    """[第三段 r3 S(正確性 #1、#2;資源 #1、邊界 #2、通才 #3)] 旁檔看「這一組實際附上的計劃加總」:依共用材料大小由大到小逐一改成旁檔,直到內嵌加總 ≤
    _CHOICE_LAYER_SHARED_MAX。5 份各約 84KB 的計劃 → 至少 4 份改旁檔、內嵌加總 ≤ 上限;單一小計劃 → 不產生旁檔。走旁檔的計劃材料仍附段名清單、開頭寫「只看這份材料
    與它指到的旁檔」。翻紅釘:照單份大小判 → 第一案 0 份旁檔而紅。"""
    import types
    m = _load_lumos_inproc()
    views = {f"P{i}.md": {"clauses": {"S1": "- [S1] " + "條" * 28000}, "bound": set(), "expected": "", "sections": [("〈範圍〉", "一句")]} for i in range(5)}
    views["Small.md"] = {"clauses": {"S1": "- [S1] 短"}, "bound": set(), "expected": "", "sections": [("〈範圍〉", "一句")]}
    ctx = types.SimpleNamespace(view=lambda p: views.get(p))
    sides = m._choice_layer_plan_sides(ctx, [f"P{i}.md" for i in range(5)], "a" * 12)
    inline = sum(len("\n".join(m._choice_layer_plan_md(p, views[p])).encode("utf-8")) for p in views if p.startswith("P") and p not in sides)
    check("S 五份約 84KB 的計劃 → 至少 4 份旁檔、內嵌加總 ≤ 上限", len(sides) >= 4 and inline <= m._CHOICE_LAYER_SHARED_MAX, f"{len(sides)} {inline}")
    check("S ★對照★ 單一小計劃 → 不產生旁檔", m._choice_layer_plan_sides(ctx, ["Small.md"], "a" * 12) == {}, "")
    md = "\n".join(m._choice_layer_plan_md("P0.md", views["P0.md"], "x/side.md"))
    check("S 走旁檔的計劃材料:指路、條款號、段名清單都在,沒有條款全文", "x/side.md" in md and "S1" in md and "〈範圍〉" in md and "條" * 100 not in md, md[:400])
    check("S 材料開頭改成「只看這份材料與它指到的旁檔」", "只看這份材料與它指到的旁檔" in m._CHOICE_LAYER_INTRO, "")


def t_choice_layer_side_content():
    """[第三段 r3 T(通才 #1)] 旁檔內容:那份計劃的每條條款原文、預期值表、每一段正文(拿 _choice_plan_view 算出的內容逐項比)都在;走旁檔的材料裡有指路、條款號清單、
    段名清單,沒有正文全文。翻紅釘:旁檔寫成空殼 → 逐項比那條紅。"""
    roots = []
    try:
        clauses = _CKL_CLAUSES + "\n## 背景\n\n" + ("很長的背景說明一句話。" * 12000) + "\n"
        root, fake = _ck_repo(3, {"alphaCase": {"kill": [1]}}, clauses=clauses)
        roots += [root, fake]
        _ck_run(root, fake)
        t = _ckl_cmd(root, fake, "--template", "--diff", "main..HEAD")
        lid = _ckl_lid(t)
        wd = Path(root) / ".lumos" / "note-audit" / "choice-layer"
        sides = sorted(wd.glob(f"{lid}-plan-*.md"))
        m = _load_lumos_inproc()
        tidx = m._platform_test_index(Path(root))
        v = m._choice_plan_view((Path(root) / _KSP_V / _CKL_PLAN_REL).read_text(encoding="utf-8"), tidx)
        side = sides[0].read_text(encoding="utf-8") if sides else ""
        miss = [c for c, raw in v["clauses"].items() if raw not in side] + (["預期值表"] if v["expected"] not in side else []) \
            + [n for n, txt in v["sections"] if n not in side or txt not in side]
        check("T 旁檔有每條條款原文、預期值表、每一段正文", len(sides) == 1 and not miss and v["sections"], f"{len(sides)} {miss}")
        out = t.stdout
        check("T 走旁檔的材料:有指路、條款號清單、段名清單,沒有正文全文", sides and sides[0].name in out and "S1" in out and "〈背景〉" in out
              and "很長的背景說明一句話。" * 3 not in out, out[:1500])
    finally:
        _ck_cleanup(*roots)


_SKD_DEBUG = "app/src/debug/x/A.kt"
_SKD_DEBUGGER = "app/src/debugger/A.kt"
_SKD_FILES = (_SKD_DEBUG, "app/src/debugger/A.kt", _CHOICE_MAIN)
_SKD_CFG0 = {"test_profile": "python", "test": {"method_regex": "(?m)^def (test_[A-Za-z0-9_]+)\\s*\\(", "run_cmd": "true"}}


def _skd_cfg(dirs, why="除錯版資料夾不進正式版"):
    return dict(_SKD_CFG0, choice={"skip_dirs": [{"dir": d, "why": why} for d in dirs]})


def _skd_repo(main_cfg=None, branch_cfg=None):
    """三支 .kt(除錯版、debugger、main)各加一行 `if (a > b) go()`;main_cfg 是主線版設定,branch_cfg 給了就在分支上改設定。"""
    import json as _j
    change = {f: _choice_wrap("        go()\n        if (a > b) go()\n") for f in _SKD_FILES}
    if branch_cfg is not None:
        change[".lumos/config.json"] = _j.dumps(branch_cfg)
    return _sit_repo({f: _choice_wrap("        go()\n") for f in _SKD_FILES}, change, config=main_cfg or _SKD_CFG0)


def _skd_git(root, *a):
    return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True)


def _skd_incremental(branch_cfg):
    """增量推送:主線沒有 skip_dirs;分支第一個提交只加設定 branch_cfg,第二個提交才改三支 .kt。範圍 HEAD~1..HEAD 的起點在分支上。"""
    import json as _j
    root = _sit_repo({f: _choice_wrap("        go()\n") for f in _SKD_FILES}, {".lumos/config.json": _j.dumps(branch_cfg)}, config=_SKD_CFG0)
    for f in _SKD_FILES:
        (Path(root) / f).write_text(_choice_wrap("        go()\n        if (a > b) go()\n"), encoding="utf-8")
    _skd_git(root, "add", "-A")
    _skd_git(root, "commit", "-qm", "kt")
    return root


def _skd_no_mainline(main_cfg):
    """_skd_repo(main_cfg) 之後刪掉 main、把分支改名 develop:repo 沒有 main/master,也沒有它們的 upstream;範圍起點那個提交帶 main_cfg。"""
    root = _skd_repo(main_cfg)
    _skd_git(root, "branch", "-m", "feat/sit", "develop")
    _skd_git(root, "branch", "-D", "main")
    return root


def _skd_changed(m, root, rng=None):
    """行程內跑 _choice_changed → (改到的檔集合, 略過的檔清單, 標準錯誤)。rng 不給就用 HEAD~1..HEAD。"""
    import contextlib
    import io
    r0, sha, _w = m._choice_range(root, "HEAD~1..HEAD", None)
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        changed, _big, skipped = m._choice_changed(root, rng or r0, sha)
    return set(changed), skipped, err.getvalue()


def t_choice_points_skip_dirs():
    """[選擇點存活處置提速 S1] 主線版設定 choice.skip_dirs 列的 source set 資料夾不挑選擇點:app/src/debug 不吃 app/src/debugger、不吃 main;
    結尾斜線同樣生效;設定只在被審分支或新分支首推(從空樹起)→ 全挑;dir 壞形狀(空字串、.、app、app/src、app/src/main、/abs/src/debug、
    app/../src/debug、KMP 等同正式碼的 shared/src/commonMain 與 app/src/androidMain、帶 glob 字元的 app/src/*)或 why 只有 3 字 → 整個鍵不用、全挑、警告到標準錯誤。choice-points 統計行印「略過(只在除錯版的資料夾):1 支有改動的檔」。
    增量推送(範圍起點在分支上、設定是分支第一個提交加的)與沒有主線(只有 develop、起點帶設定)→ 全挑、略過 0 支;
    壞形狀另含 glob 的 app/src/de[bug]、app/src/deb?g 與根目錄單模組 src/debug。
    判準來源:計劃預期值表 S1 列(批 4b 116 個存活 20 個在 app/src/debug);代碼審 r2(可信版本保護與形狀邊界缺測試)。
    翻紅釘:比對改用字串前綴 → debugger 那條紅;讀範圍終點或工作目錄的設定 → 只在分支那條紅;改讀範圍起點(不算分叉點)→ 增量推送那條紅;
    沒有主線時改成讀起點 → 沒有主線那條紅;拿掉形狀檢查 → 壞設定各案紅;glob 字元只擋 * → de[bug]、deb?g 兩案紅;段數下限改 2 → src/debug 那案紅;
    拿掉 source set 名以 Main 結尾的判斷 → commonMain、androidMain 兩案紅。"""
    m = _load_lumos_inproc()
    roots = []
    try:
        root = _skd_repo(_skd_cfg(["app/src/debug"]))
        roots.append(root)
        got, skipped, err = _skd_changed(m, root)
        check("S1 主線設 app/src/debug → debug 那支不挑、debugger 與 main 照挑", got == {_SKD_DEBUGGER, _CHOICE_MAIN}, f"{got} {err[-300:]}")
        check("S1 略過的檔清單恰好是 debug 那支", skipped == [_SKD_DEBUG], str(skipped))
        fake = _choice_fake_sg({})
        roots.append(fake)
        r = _choice_cli(root, path=fake)
        check("S1 choice-points 統計行印「略過(只在除錯版的資料夾):1 支有改動的檔」並列出那支",
              r.returncode == 0 and "略過(只在除錯版的資料夾):1 支有改動的檔" in r.stdout and _SKD_DEBUG in r.stdout, r.stdout[-500:] + r.stderr[-300:])
        # choice-kill --only 指到被略過的檔:錯誤訊息講那支檔在 choice.skip_dirs 裡,整支不挑
        def scan(mm):
            rng, at, _w = mm._choice_range(Path(root), "HEAD~1..HEAD", None)
            return mm._choice_kill_scan(Path(root), rng, at, {(_SKD_DEBUG, 6)})
        got, _o, kerr = _ckm_inproc(root, fake, scan)
        check("S1 choice-kill --only 指到被略過的檔 → rc 2、訊息寫「那支檔在 choice.skip_dirs 裡,整支不挑」", got == 2 and "那支檔在 choice.skip_dirs 裡,整支不挑" in kerr,
              f"{got if isinstance(got, int) else type(got)} {kerr[-300:]}")
        # 推送前那一道(判要不要求那一段)有略過時印一行到標準錯誤
        root = _skd_repo(dict(_skd_cfg(["app/src/debug"]), test_profile="kotlin-junit", test={"run_cmd": "true {method}"}))
        roots.append(root)
        import contextlib as _cl
        import io as _io
        rng, sha, _w = m._choice_range(root, "HEAD~1..HEAD", None)
        perr = _io.StringIO()
        with _cl.redirect_stderr(perr), _cl.redirect_stdout(_io.StringIO()):
            try:
                m._choice_requirement(root, rng, sha)
            except Exception as e:   # 後半(碰到的計劃)在這個臨時 repo 算不出來沒關係,這裡只看略過那一行
                perr.write(f"({e.__class__.__name__})")
        check("S1 推送前那一道:標準錯誤印「略過(只在除錯版的資料夾):1 支有改動的檔」與那支檔",
              "略過(只在除錯版的資料夾):1 支有改動的檔" in perr.getvalue() and _SKD_DEBUG in perr.getvalue(), perr.getvalue()[-400:])
        root = _skd_repo(_skd_cfg(["app/src/debug/"]))
        roots.append(root)
        got, skipped, err = _skd_changed(m, root)
        check("S1 dir 寫成 app/src/debug/(結尾斜線)→ 同樣生效", got == {_SKD_DEBUGGER, _CHOICE_MAIN} and skipped == [_SKD_DEBUG], f"{got} {skipped} {err[-300:]}")
        root = _skd_repo(None, branch_cfg=_skd_cfg(["app/src/debug"]))
        roots.append(root)
        got, skipped, err = _skd_changed(m, root)
        check("S1 設定只在被審分支(主線版沒有)→ 全挑、不出聲", got == set(_SKD_FILES) and skipped == [] and "skip_dirs" not in err, f"{got} {skipped} {err[-300:]}")
        root = _skd_repo(_skd_cfg(["app/src/debug"]))
        roots.append(root)
        _r0, sha, _w = m._choice_range(root, "HEAD~1..HEAD", None)
        got, skipped, err = _skd_changed(m, root, rng=f"{m._EMPTY_TREE_SHA}..{sha}")
        check("S1 新分支首推(範圍從空樹起)→ 全挑", got == set(_SKD_FILES) and skipped == [], f"{got} {skipped} {err[-300:]}")
        root = _skd_incremental(_skd_cfg(["app/src/debug"]))
        roots.append(root)
        got, skipped, err = _skd_changed(m, root)
        check("S1 增量推送(主線沒有、分支第一個提交加設定、範圍取第二個提交)→ 全挑、略過 0 支", got == set(_SKD_FILES) and skipped == [],
              f"{got} {skipped} {err[-300:]}")
        root = _skd_no_mainline(_skd_cfg(["app/src/debug"]))
        roots.append(root)
        got, skipped, err = _skd_changed(m, root)
        check("S1 沒有主線(只有 develop、範圍起點帶設定)→ 全挑、略過 0 支", got == set(_SKD_FILES) and skipped == [], f"{got} {skipped} {err[-300:]}")
        # 形狀檢查逐案(純函式);再拿一案走整條路,確認壞設定真的全挑、警告到標準錯誤
        for label, cfg in [(f"dir={d!r}", _skd_cfg([d])) for d in ("", ".", "app", "app/src", "app/src/main", "/abs/src/debug", "app/../src/debug",
                                                                              "shared/src/commonMain", "app/src/androidMain", "app/src/*",
                                                                              "app/src/de[bug]", "app/src/deb?g", "src/debug")] \
                + [("why 只有 3 字", _skd_cfg(["app/src/debug"], why="除錯版")), ("一項好一項壞", _skd_cfg(["app/src/debug", "app"]))]:
            dirs, warns = m._choice_skip_dirs_config(cfg)
            check(f"S1 壞設定 {label} → 整個鍵不用、有一句警告", dirs == [] and len(warns) == 1 and "choice.skip_dirs" in warns[0] and "不用" in warns[0],
                  f"{dirs} {warns}")
        dirs, warns = m._choice_skip_dirs_config(_skd_cfg(["app/src/debug", "feature/pay/src/debug/"]))
        check("S1 好設定兩項 → 收兩項、沒有警告", dirs == [("app", "src", "debug"), ("feature", "pay", "src", "debug")] and warns == [], f"{dirs} {warns}")
        for label, cfg in (("dir=app", _skd_cfg(["app"])), ("why 只有 3 字", _skd_cfg(["app/src/debug"], why="除錯版")),
                           ("dir=shared/src/commonMain(KMP 正式碼)", _skd_cfg(["app/src/debug", "shared/src/commonMain"]))):
            root = _skd_repo(cfg)
            roots.append(root)
            got, skipped, err = _skd_changed(m, root)
            check(f"S1 壞設定 {label} 走整條路 → 全挑、警告到標準錯誤",
                  got == set(_SKD_FILES) and skipped == [] and "choice.skip_dirs" in err and "不用" in err, f"{got} {skipped} {err[-300:]}")
    finally:
        _ck_cleanup(*roots)


def _skd_orphan(cfg_text):
    """_skd_repo 再開一條跟主線沒有共同祖先的分支(兩個提交):範圍 HEAD~1..HEAD 的分叉點算不出來;工作目錄的 .lumos/config.json 寫 cfg_text
    (None=刪掉這個檔)。"""
    root = _skd_repo(_skd_cfg(["app/src/debug"]))
    def g(*a):
        return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True)
    g("checkout", "-q", "--orphan", "lone")
    cfg = Path(root) / ".lumos" / "config.json"
    if cfg_text is None:
        g("rm", "-q", "--cached", ".lumos/config.json")
        cfg.unlink()
    else:
        cfg.write_text(cfg_text, encoding="utf-8")
    g("add", "-A")
    g("commit", "-qm", "lone1")
    (Path(root) / "README.md").write_text("y\n", encoding="utf-8")
    g("add", "-A")
    g("commit", "-qm", "lone2")
    return root


def t_choice_skip_setting_silent_when_unused():
    """[選擇點存活處置提速 S1] 讀不到可信版本(起點跟主線沒有共同祖先)的提醒只在工作目錄的 .lumos/config.json 原文提到 skip_dirs 時才印:
    沒設定檔、或設定檔沒提 skip_dirs → 標準錯誤沒有那句;工作目錄設了 skip_dirs → 照印「沒有共同祖先……不讀 choice.skip_dirs」。
    判準來源:代碼審 r1(沒用這個功能的專案不該出聲)。翻紅釘:拿掉工作目錄原文判斷 → 沒設定那兩案紅;永遠不印 → 有設定那案紅。"""
    import json as _j
    m = _load_lumos_inproc()
    roots = []
    try:
        for label, text, want in (("沒有設定檔", None, False), ("設定檔沒提 skip_dirs", _j.dumps(_SKD_CFG0), False),
                                  ("工作目錄設了 skip_dirs", _j.dumps(_skd_cfg(["app/src/debug"])), True)):
            root = _skd_orphan(text)
            roots.append(root)
            _got, _skipped, err = _skd_changed(m, root)
            said = "沒有共同祖先" in err and "choice.skip_dirs" in err
            check(f"S1 分叉點算不出、{label} → {'印' if want else '不印'}讀不到可信版本那句", said == want, err[-300:])
    finally:
        _ck_cleanup(*roots)

def t_choice_skip_dirs_no_mainline_note():
    """[選擇點存活處置提速 S1] 主線不叫 main/master(分支叫 develop、沒有 main/master 與它們的 upstream):工作目錄設了 skip_dirs →
    標準錯誤印「找不到主線(只認 main、master 與它們的 upstream),這次不讀 choice.skip_dirs、全挑」、全挑;工作目錄沒設 → 沒有那句。
    判準來源:代碼審 r2(主線不叫 main 時完全不出聲,用了這功能的人不知道為什麼沒略過)。翻紅釘:永遠不印 → 有設定那案紅;
    拿掉工作目錄原文判斷 → 沒設那案紅。"""
    m = _load_lumos_inproc()
    roots = []
    try:
        for label, cfg, want in (("工作目錄設了 skip_dirs", _skd_cfg(["app/src/debug"]), True), ("工作目錄沒設", _SKD_CFG0, False)):
            root = _skd_no_mainline(cfg)
            roots.append(root)
            got, skipped, err = _skd_changed(m, root)
            said = "找不到主線(只認 main、master 與它們的 upstream),這次不讀 choice.skip_dirs、全挑" in err
            check(f"S1 主線叫 develop、{label} → {'印' if want else '不印'}找不到主線那句、全挑",
                  said == want and got == set(_SKD_FILES) and skipped == [], f"{got} {skipped} {err[-300:]}")
    finally:
        _ck_cleanup(*roots)


def t_choice_kill_only_multi():
    """[選擇點存活處置提速 S3] choice-kill --only 可給多次:只跑這幾行的壞法、各自不受「守的測試沒變不重跑」限制;同一行給兩次只跑一次;
    有一行不是選擇點行 → 列出那一行(壞的全部列)、rc 2、不跑任何壞法;加 --no-merge 照跑;跟 --reach-only 同給照報互斥;其中一行已放行 → 只印那一行
    不重跑、另一行照跑;壞法數超過 --max-mutants → 標準錯誤印截掉幾個。判準來源:計劃預期值表 S3 八列。
    翻紅釘:只收最後一個 --only → 兩行那條紅;多行時不跳過「沒變不重跑」→ 兩行那條紅;不先全驗 → 壞行那條有跑壞法而紅;截斷不印 → 截掉那條紅。"""
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ck-"))
    root = fake = None
    try:
        log = tmp / "run.log"

        def ran():
            return sorted({i for x in _ck_log(log) if x[1] != "base" for i in x[1].split(",")})
        root, fake = _ck_repo(3, {"alphaCase": {}, "bravoCase": {}})
        _ck_run(root, fake)   # 三行都存活、守的測試沒變:不帶 --only 再跑不會重跑
        r = _ck_run(root, fake, runlog=log)
        check("S3 前提:不帶 --only 再跑一次 → 一個壞法都不跑", ran() == [], f"{ran()} rc={r.returncode} {r.stdout[-300:]}")
        log.unlink(missing_ok=True)
        r = _ck_run(root, fake, "--only", _ck_loc(1), "--only", _ck_loc(3), runlog=log)
        check("S3 --only 第 1 行 --only 第 3 行 → 只跑 1、3 兩個壞法(不受沒變不重跑限制)", ran() == ["1", "3"] and r.returncode == 1,
              f"{ran()} rc={r.returncode} {r.stdout[-300:]}{r.stderr[-300:]}")
        log.unlink(missing_ok=True)
        r = _ck_run(root, fake, "--only", _ck_loc(2), runlog=log)
        check("S3 只給一個 --only → 只跑那一行(同現在)", ran() == ["2"] and r.returncode == 1, f"{ran()} rc={r.returncode} {r.stderr[-300:]}")
        n0 = len(_ck_gov(root, kind="choice-kill"))
        r = _ck_run(root, fake, "--only", _ck_loc(2), "--only", _ck_loc(2))
        check("S3 同一行給兩次 → 只跑一次(帳上多一筆)", len(_ck_gov(root, kind="choice-kill")) - n0 == 1 and r.returncode == 1,
              f"{len(_ck_gov(root, kind='choice-kill')) - n0} rc={r.returncode} {r.stderr[-300:]}")
        log.unlink(missing_ok=True)
        r = _ck_run(root, fake, "--only", _ck_loc(1), "--only", f"{_CHOICE_MAIN}:1", "--only", f"{_CHOICE_MAIN}:2", runlog=log)
        check("S3 有兩行不是選擇點行 → 兩行都列出、rc 2、一個壞法都不跑",
              r.returncode == 2 and f"{_CHOICE_MAIN}:1 " in r.stderr + " " and f"{_CHOICE_MAIN}:2 " in r.stderr + " " and ran() == [],
              f"rc={r.returncode} {ran()} {r.stderr[-400:]}")
        log.unlink(missing_ok=True)
        r = _ck_run(root, fake, "--only", _ck_loc(1), "--only", _ck_loc(2), "--no-merge", runlog=log)
        check("S3 兩個 --only 加 --no-merge → 照跑不報錯", ran() == ["1", "2"] and r.returncode == 1, f"{ran()} rc={r.returncode} {r.stderr[-300:]}")
        r = _ck_run(root, fake, "--only", _ck_loc(1), "--reach-only")
        check("S3 --only 加 --reach-only → 照現在報互斥", r.returncode == 2 and "--reach-only 不能跟 --only" in r.stderr, f"rc={r.returncode} {r.stderr[-300:]}")
        log.unlink(missing_ok=True)
        r = _ck_run(root, fake, "--only", _ck_loc(1), "--only", _ck_loc(2), "--only", _ck_loc(3), "--max-mutants", "2", runlog=log)
        check("S3 --only 三行、--max-mutants 2 → 跑 2 個、標準錯誤印「--only 給的 3 行共 3 個壞法……截掉 1 個」",
              len(ran()) == 2 and "--only 給的 3 行共 3 個壞法" in r.stderr and "截掉 1 個" in r.stderr and "--max-mutants 3" in r.stderr,
              f"{ran()} rc={r.returncode} {r.stderr[-400:]}")
        subprocess.run(["git", "add", "-A"], cwd=root, capture_output=True)
        subprocess.run(["git", "commit", "-qm", "帳"], cwd=root, capture_output=True)
        w = subprocess.run([sys.executable, GRAPHCTL, "lint-waive", f"choice:{_ck_loc(1)}", "--note", "不適用:型別不合換了編不過不是需求", "--repo", str(root)],
                           cwd=root, capture_output=True, text=True, env=_ck_env(fake), stdin=subprocess.DEVNULL)
        subprocess.run(["git", "add", "-A"], cwd=root, capture_output=True)
        subprocess.run(["git", "commit", "-qm", "放行"], cwd=root, capture_output=True)
        log.unlink(missing_ok=True)
        r = _ck_run(root, fake, "--only", _ck_loc(1), "--only", _ck_loc(2), runlog=log)
        said = [ln for ln in r.stdout.splitlines() if "已放行" in ln]
        check("S3 兩行裡第 1 行已放行 → 只印第 1 行不重跑、第 2 行照跑", w.returncode == 0 and len(said) == 1 and _ck_loc(1) in said[0]
              and ran() == ["2"], f"waive rc={w.returncode} {said} {ran()} {r.stdout[-400:]}{r.stderr[-300:]}")
    finally:
        _ck_cleanup(root, fake, tmp)



def t_choice_kill_only_not_runnable():
    """[選擇點存活處置提速 S3] --only 指到有選擇點、但不是可跑壞法的行(乾節點、沒有壞法、候選壞法用完)→ 跟「不是選擇點行」一起先全列、
    每行寫原因、rc 2、一個壞法都不跑(原本只比 (檔, 行) 在不在,三種行過關、之後被靜默跳過、整次 rc 0)。
    判準來源:計劃〈做法〉2 與預期值表 S3「先全驗、壞的全部列」;三種狀態的意思照 _CHOICE_STATUS_TEXT 的用詞。
    翻紅釘:have 改回不看 status → 乾節點走整條路那條與三種合成行那條都紅。"""
    m = _load_lumos_inproc()
    f = _CHOICE_MAIN
    res = {"unverified": [], "skipped": [], "lines": [
        {"file": f, "line": 5, "status": "mutant"}, {"file": f, "line": 6, "status": "not_unique"},
        {"file": f, "line": 7, "status": "arid"}, {"file": f, "line": 8, "status": "none"}, {"file": f, "line": 9, "status": "exhausted"}]}
    probs = m._choice_only_problems(res, {(f, 5), (f, 6)})
    check("S3 --only 指到 mutant 與 not_unique 的行 → 沒有要報的(照跑)", probs == [], str(probs))
    probs = m._choice_only_problems(res, {(f, 5), (f, 7), (f, 8), (f, 9), (f, 1)})
    want = [f"  {f}:1  不是這次範圍裡有選擇點的改到的行(lumos choice-points 看有哪些)",
            f"  {f}:7  乾節點:這一行判乾、不產生壞法",
            f"  {f}:8  沒有壞法",
            f"  {f}:9  候選壞法都編不過、用完了"]
    check("S3 --only 指到乾節點、沒有壞法、候選用完、不是選擇點行 → 四行照 (檔, 行) 排序各寫原因、可跑的那行不列", probs == want, "\n".join(probs))
    tmp = Path(tempfile.mkdtemp(prefix="gctl-ck-"))
    root = fake = None
    try:
        log = tmp / "run.log"
        src, hits = _ck_hits(2)
        arid = _choice_hit(src, "A-1", "val k2 = a2 === b2")
        hits.append({**arid, "mv": {}})
        root, _f = _ck_repo(2, {"alphaCase": {}})
        _ck_cleanup(_f)
        fake = _choice_fake_sg({src: hits})
        r = _ck_run(root, fake, "--only", _ck_loc(1), "--only", _ck_loc(2), runlog=log)
        ran = sorted({i for x in _ck_log(log) if x[1] != "base" for i in x[1].split(",")})
        check("S3 --only 兩行、其中第 2 行是乾節點 → rc 2、標準錯誤列出第 2 行與「乾節點」、一個壞法都不跑",
              r.returncode == 2 and f"{_ck_loc(2)}  乾節點" in r.stderr and _ck_loc(1) + "  " not in r.stderr and ran == [],
              f"rc={r.returncode} {ran} {r.stderr[-400:]}")
        check("S3 擋下標題走共用的「擋下:」開頭", "擋下:--only 有 1 行跑不了" in r.stderr, r.stderr[-400:])
    finally:
        _ck_cleanup(root, fake, tmp)
