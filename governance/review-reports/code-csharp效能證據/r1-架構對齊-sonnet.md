severity: minor

審查範圍：r1-snapshot.patch 全 660 行，另對照 `scripts/test_lumos.py` 與 `skills/csharp-idioms/SKILL.md` 的鄰居寫法。我沒有跑測試，也沒有改任何檔。

## 三問

**1. 分層與依賴方向：對齊。**
- 技能檔新節 `## 效能證據怎麼留` 放在 `## 指標當驗收證據`（`skills/csharp-idioms/SKILL.md:200`）之後、`## 選擇點` 之前。小節切法是壞例、好例、條款範例、機檢或坑，跟鄰居同一形狀。
- 測試放在 `t_csharp_idioms_metric_good_bad_examples` 之後（`scripts/test_lumos.py:145225` 起）。
- 輔助函式 `_csperf_skill_section` 重用既有的 `_cssec_md_section`（`test_lumos.py:143627`），圍欄也走既有的 `_kt_fence_blocks`（`test_lumos.py:131586`）。沒有另寫取節或取圍欄，上一個迴圈的 major 沒有重犯。
- 條款文法與正則走 `_lng_module()` 的 `_clause_grammar`、`MANUAL_REF_RE`、`TEST_REF_RE`，跟 `t_csharp_idioms_metric_clause_section` 同一組。
- `scripts/lumos` 沒動，測試只讀技能檔，沒有跨層直呼。
- 筆記寫在 `Systems/csharp規則包`（`lands_in` 與鄰居相同），計劃放 `Projects/`，frontmatter 與 `CSharp_OpenTelemetry指標條款_計劃.md` 一致。
- 測試是 `t_` 開頭、靠名稱自動發現，不需要登記，所以沒漏掛。

**2. 命名與錯誤處理：大致對齊，一處 minor（a1）。**
- 測試名 `t_csharp_idioms_perf_evidence_*`、輔助函式前綴 `_csperf_`、常數 `_CSPERF_*`，對應鄰居的 `_csmc_` 與 `_CSMC`。
- `print("t_…")`、`check("★前置★ …")`、`check("S3 …")` 的訊息格式與鄰居相同。
- 守衛測試以 check 回報，沒有自己 `sys.exit`，離開碼的處理沒有分歧。
- 圖譜裡 WHY 與 PITFALL 的欄位（`[出處:]`、`[因:]`、`[不選:]`、`[test:]`）符合鄰居寫法。

**3. 第二種做法：沒有 major，一處 minor（a2）。**
沒有自創工具函式，也沒有另起參數解析。

## 發現

### a1 計劃缺〈舊否決比對〉一節
severity: minor
blocking: 否
引句:「| 推送前只收次數、不收毫秒 | 2026-10-01 裁定 | [[Projects/併發與效能表態要合約背書_計劃]](2026-12-08 讀過原文;主線另有四篇引用、沒有翻案) |」
file: `docs/lumos-toolchain-knowledge/Projects/CSharp_OpenTelemetry指標條款_計劃.md:159`
具體情況：同族 7 份 C# 計劃都有 `## 舊否決比對` 一節。我只在目錄裡 grep 到這七份，另一份是 `CSharp測試比對_計劃.md`。這份新計劃沒有，舊裁定與主線其他引用篇的比對散在〈依據來源〉一格的括號裡。規格閘已過，我也沒查到強制要求，所以只算結構上跟鄰居不一致。
⚠ 建議交編排者判斷：全專案 478 篇計劃只有 26 篇有這節，所以我不確定它是不是該層必備。

### a2 守衛測試把 S7 的檢查邏輯整段複寫
severity: minor
blocking: 否
引句:「    pay = _re.findall(r"(?i)pay|付款|收費|扣款|金流", sec)」
file: `scripts/test_lumos.py:145219`、`scripts/test_lumos.py:145213`
具體情況：同一條收費字眼正則現在在 S7 與新的 S1 各寫一份。`t_csharp_idioms_perf_evidence_clauses` 也把 S7 的「條款分類、文法、三要素、標記在行尾」整段照抄一份（`mm = m.MANUAL_REF_RE.search(x)` 到 `_re.split(r"[;;]", mm.group(1))`），只多了 `吞吐` 與 `mm.end()==len(x)`。
影響：日後改收費字眼清單或三要素規則，要改兩處；漏改一處時，兩節的守衛會各說各話。
我講不出目前會讓測試照綠的具體改壞，所以只列 minor。

## 圖譜鏡頭固定席（逐條）

- `測試假綠形態`（★INVARIANT★，修 bug 的還原翻紅釘要有前置斷言）：不影響。
  - 這次不是修 bug。
  - 三支新測試都先做 `★前置★ 技能檔有〈效能證據怎麼留〉一節`，等於有前置斷言。
- `arch-alignment-lens`、`測試執行器`、`test-quality-handbook`：不影響。三支新測試都是 `t_` 自動發現，沒動執行器或分級，也沒有新的守衛類別。
- `授權與歸屬`（★INVARIANT★）：不影響。沒動 `_VENDORED_TOOLKIT`，也沒動 `scripts/lumos` 檔頭；新增的是 `test_lumos.py` 內的函式，授權標示仍在。
- `bound-tests-gate`、`canary-audit`、`guard-kill`（間接相依 INVARIANT）：不影響。
  - 計劃的 S1 到 S3 各綁一支真實存在的測試。
  - 兩處 `[test:]`（WHY 與 PITFALL）指到的 `t_csharp_idioms_perf_evidence_section` 與 `_examples` 都存在（`test_lumos.py:145280`、`145301`）。
  - 沒動 canary 或 guard-kill 的程式。
- 其餘超出上限只列名的節點（`lumos-cli-lifecycle`、`slim-*`、`design-loop`、各計劃等）：沒有牽連檔落在這份 diff 裡，判不影響。

## 已驗與未驗

- 已驗：
  - 鄰居對照（`t_csharp_idioms_metric_*`、`_csmc_skill_section`、`_cssec_md_section`）。
  - 新測試沒有被別處登記的需求。
  - `Systems/csharp規則包` 的 WHY 與 PITFALL 格式。
- 未驗：
  - 範例程式能不能編譯，計劃已說明沒有東西會再編它。
  - 測試實際翻紅情形，我沒有跑測試。
  - 規格閘對〈舊否決比對〉是否有隱性要求。
