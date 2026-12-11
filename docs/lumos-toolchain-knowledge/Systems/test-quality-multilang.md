---
type: system
status: doing
created: 2026-10-07
updated: 2026-12-11
responsibility: 選配本機 Semgrep 的來源自比辨識與失敗狀態；不執行來源、不保證完整測試框架或算法同源分析
self_audit: GPT-6-Codex-clean-agent/2026-10-08
about_code_stamp: claude/2026-10-08/5e59066aaa5e
aliases: []
about_code:
  - scripts/test_quality_semgrep.py
  - governance/eval/test_quality_corpus.py
  - scripts/test_test_quality_scan.py
tags:
  - type/system
  - status/doing
  - scope/evals
summary: |-
  WHY: 選配固定版本的本機語法工具，避免自建多語言 parser [出處:2026-10-07 跨語言測試品質計劃] [因:保持核心零依賴，缺工具或未掃快照時明確回報不完整]
  PITFALL:Semgrep 的自比樣式不帶類別前綴時,Assert.assertEquals(x, x)、MatcherAssert.assertThat(x, equalTo(x)) 這類帶前綴的寫法一條都抓不到 [出處:2026-11-02 Semgrep 1.183.0 實跑,[[Projects/Android測試防竄改檢查_計劃]]] [根因:Semgrep 對 Kotlin 與 Java 不帶前綴的樣式只配沒有前綴的呼叫] [修法:每種樣式另加一條 $Q. 前綴版] [repro:governance/eval/results/android-test-guard-drill-20261102/ 的 Semgrep 實跑輸出]
  WHY:找不到 Semgrep 執行檔時回報「沒裝或不在 PATH」,不再把系統錯誤原文當原因 [出處:C# 實驗 findings 第 24 項,2026-12-11] [因:原本沒裝 Semgrep 時也回報不能用,但原因是英文錯誤碼原文,看不出是沒裝]
related:
  - "[[Systems/test-quality-scan]]"
verified_by:
  - "[[Verification/2026-10-07_測試品質掃描固定考卷]]"
  - "[[Verification/測試品質工具接線_Node與Laravel原生消費驗證]]"
  - "[[Verification/測試品質工具接線_CSharpAndroidiOS原生消費驗證]]"
  - "[[Verification/測試品質分支推送前修復驗證]]"
  - "[[Verification/測試品質分支第二輪修復驗證]]"
  - "[[Verification/測試品質第四輪修補驗證]]"
  - "[[Verification/2026-11-02_Android測試防竄改檢查實跑]]"
---
# test-quality-multilang

## 選配 backend 的決策

WHY: 本機固定規則掃暫存快照，而不沿用來源專案設定 [出處:2026-10-07 測試品質掃描試行] [因:要讓重跑範圍可確認且不受 ignore 或遠端規則變動影響]。核心與 Python 分析仍只依賴標準庫；選配工具由明確路徑指定、版本從結果留痕。

WHY: 未收到快照已掃描的證據就回報不完整 [出處:固定 backend 反例考卷] [因:零結果也可能是工具缺失、解析錯、逾時或整支檔被略過]。此層只驗來源自比候選，方法身份、算法同源與執行情境仍須其他證據。

PITFALL: 同一 Swift 規則混入 #expect 會令 XCTest 掃描也失敗 [出處:Semgrep CE 1.179.0 固定考卷實跑] [根因:該版本不能解析 #expect 的規則語法] [防回歸:test_swift_testing_macro_is_not_claimed_supported]。分開公布 XCTest 與 Swift Testing 的介面能力；後者接入時須新增原始樣本、解析失敗與抓錯案例，不能僅看 Swift 語言名稱就啟用。

## 本篇的檔案邊界

- `scripts/test_quality_semgrep.py` 的選配依賴、快照隔離與有限介面支援決策歸本篇，候選通用語義歸 [[Systems/test-quality-scan]]。
- `scripts/test_test_quality_scan.py` 內送入 fake Semgrep 報告、驗 backend 邊界與失敗狀態的控制歸本篇；Python 候選判準的控制仍歸 [[Systems/test-quality-scan]]。
- `governance/eval/test_quality_corpus.py` 的獨立固定標註、未知／未分析結果與跨語言外推限制歸本篇，不把考卷符合率當真實專案品質。

WHY: PHP先沿成熟parser辨識明示斷言自比 [出處:[[Projects/測試品質工具接線_計劃]]] [因:PHPUnit與Pest介面可有限接入，不能從介面匹配推論Laravel框架情境或演算法同源]。原生PHPUnit與框架證據見[[Verification/測試品質工具接線_Node與Laravel原生消費驗證]]，Pest執行資格另驗。

## 推送前結果形狀修復

WHY: 結果映射抽成同責任函式以維持複雜度上限 [出處:code-test-quality-native-push/r1-fix.json] [因:沿固定 backend 結果合約拆分，沒有增加第二個 parser；配對控制與 [[Verification/測試品質分支推送前修復驗證]] 分開記錄來源掃描與原生執行資格]。

PITFALL: check_id 非字串會在 split 拋未收斂例外，失去結構化不完整報告 [出處:code-test-quality-native-push/r2-邊界-codex.md 與 r2-資安-codex.md] [防回歸:test_invalid_semgrep_rule_has_structured_shape_error]。反例走真 CLI 與無害假 backend，驗輸出不完整而非重抄結果映射算法。

PITFALL: Semgrep 每筆 finding 重複 decode/split 同一份來源，finding 增加時會把純呈現成本線性重做；第四輪改成每份來源只解碼一次，並在取 snippet 前驗行號界線 [出處:[[Verification/測試品質第四輪修補驗證]]] [防回歸:test_semgrep_findings_decode_once_and_reject_out_of_range_line]。控制用兩筆合法 finding 驗解碼次數與 snippet，再用越界行號驗拒收；這項修補只改固定 backend 的結果轉換，不擴張支援語法或品質裁決範圍。

PITFALL: 選配 Semgrep backend 用 `subprocess.run` 時只會處理 launcher，正常同群 worker 可在成功、非零或逾時後留下；繼承管線的 worker 還會把 launcher 已退出誤報成 timeout [出處:code-test-quality-r4-repair/r2-boundary-report.md B1 與 r2-defender-report.md] [防回歸:test_semgrep_backend_stops_worker_after_launcher_exit、test_semgrep_backend_outcomes_stop_stream_holding_worker]。backend 改共用 capture runner 的獨立程序群與返回前清理；固定 corpus 凍結 scanner 時也要帶齊這項遞移 sidecar，不能只複製 adapter。成功、非零與逾時三種出口都以握住管線的 worker 控制，同時核對 backend 在隔離 rules 目錄執行且帶 `SEMGREP_SEND_METRICS=off`；逾時預算是模組常數 `BACKEND_TIMEOUT`，控制把它調短而不改判讀。

WHY: Semgrep backend 輸出沿用 capture runner 的 10 MiB 上限，超過時回結構化 unavailable [出處:code-test-quality-r4-repair/r3-回歸正確性-sonnet.md REG-1、r3-邊界-sonnet.md BND-2] [因:整套工具對外部證據一律設同一上限並 fail-closed；單檔掃描加 --quiet 的實際輸出遠小於上限] [不選:backend 另開無上限讀取，等於第二套程序與輸出政策] [代價:超大但合法的 Semgrep 報告會被記成不完整，需拆小輸入重掃]。
