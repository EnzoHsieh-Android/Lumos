severity: minor

第 2 輪正確性席報告(包 L1)。範圍是 `scripts/lumos` 的 L1 差異。未驗範圍:`cmd_guard_kill` 整條流程我沒有端到端真跑,只在函式層與真實 dotnet 結果檔上驗,也沒有逐行審 pack 之外的 T/C/D 補丁。

## Finding

### 1. `_choice_trx_read` 遇到宣告未知編碼的 .trx 會丟 LookupError
severity: minor
blocking: 否
引句:「用標準函式庫的 XML 解析;不丟例外。防護沿用合併快篩讀 JUnit 結果檔那一組」
file: `scripts/lumos:29640` 附近的 `_choice_trx_read`;它的 except 只接 `(OSError, ValueError, _ET.ParseError, RecursionError)`。

- **失敗場景:** 結果資料夾裡有一份檔頭是 `<?xml version="1.0" encoding="foo"?><TestRun/>` 的 .trx。`parser.feed` 丟 `LookupError: unknown encoding: foo`,例外穿過 `_ChoiceCsRun.run`,不會記成「沒有結果」。
- **後果:** 這發生在壞法已寫入隔離工作樹之後,工作樹只靠 finally 清掉,整支 choice-kill 當掉。trx 記錄器自己寫的是 UTF-8,所以要測試程式或環境寫入怪檔才會觸發,因此只列 minor。
- **歸因:** 有證據的原有漏查。
- **重現與兩版結果:** 在 `r5/a.trx` 放上述檔,對兩版各呼叫一次 `_choice_trx_read`。
  - 修前 07e65993(`git archive` 解到 `before_tree`):`RAISED LookupError`。
  - 修後 beffb40f:`RAISED LookupError`。
  - 帶 DTD、BOM、UTF-16 宣告、含 NUL 的檔都回空結果、不丟例外,只有未知編碼逃出去。

## 三問

### ① 原問題的修復效果(修前與修後都用同一輸入跑過)

| 組 | 輸入 | 預期 | 修前 | 修後 | 結論 |
|---|---|---|---|---|---|
| G1 | `--blame-hang-dump-type "none"` 或 `'none'` | 擋,訊息講「值不要加引號」 | 擋,但訊息說「(沒有值)」 | 擋,訊息講引號 | 已修復 |
| G2 | `$` 或 `@` 各 20 萬個、`$@`/`@$` 交錯、`$@""` 重複 5 萬次 | 快速完成 | 2 萬個就要 0.5 到 0.78 秒(平方成長) | 20 萬個 0.0 秒、最慢 0.03 秒 | 已修復 |
| G3 | `MyApp.Tests.Common/B.cs`、`MyApp.TestUtilities/F.cs`、`src/Shop/Testing/Order.cs` | 判成測試檔 | False | True | 已修復 |
| G7 | 結果資料夾放一個指向資料夾外檔案的 `link.trx` 符號連結 | 不被讀 | 讀到 2 份檔、9 筆 | 讀到 1 份檔、3 筆 | 已修復 |
| G9 | 整檔 CRLF 的檔經 `_kill_src_read` 再 `_kill_src_write` | 位元組保留 CRLF | (沒有修前對照) | CRLF 的檔保留 CRLF;混用、落單 CR 的檔、全 LF 的檔、無換行的檔都照舊寫成 LF;帶 BOM 的檔保留 BOM | 修後行為正確 |

- 案例出處:G1 為計劃範圍 3 開跑前檢查④,G2 為範圍 2 字串剝除,G3 為範圍 1 測試檔額外判法,G7 為範圍 3 讀結果檔,G9 為範圍 5 共用寫檔。
- G9 的修前版沒有跑,原因是 `_kill_src_*` 是修後才新增的函式,所以只算修後正向。
- G4、G8、G10、G11 沒有端到端再跑:G4 只用拿掉守衛的變異驗過、G8 沒驗、G10 只讀程式碼確認樣本排除式只剩一份定義、G11 只讀程式碼確認 `_choice_scan` 預設語言就是 kotlin 所以呼叫等價。
- 這四組在修前沒有跑,結論是未判定。

**拿掉守衛的變異驗證**(複本在 `mut/`,逐道拿掉後跑對應測試):

| 拿掉的守衛 | 測試 | 結果 |
|---|---|---|
| 暖身與基準之間的停止檢查(`_choice_cs_stop_check`) | `t_cs_choice_r1fix_stop_between_runs` | 紅 |
| 基準之後、套壞法之前的停止檢查 | `t_cs_choice_r1fix_stop_between_runs` | 紅 |
| `not q.is_symlink()` | `t_cs_choice_r1fix_trx_symlink` | 紅 |
| CRLF 寫回 | `t_cs_choice_r1fix_crlf_shared_write` | 紅 |
| 字串剝除的前向否定查看 | `t_cs_choice_r1fix_strip_linear` | 紅 |
| 測試輔助字樣 | `t_cs_choice_r1fix_test_helper_dirs` | 紅 |
| 引號分支 | `t_cs_choice_r1fix_quoted_dump_type` | 紅 |

這些測試抓得到各自的改壞。

### ② 修補處的正常、錯誤與相鄰路徑

**preserve 案例**
- G1:不加引號的 `--blame-hang-dump-type none` 修前、修後都放行;`--blame-hang-dump-type full` 都擋、訊息逐字相同。
- G2:`$@"…""…"`、原始字串 `"""…"""`、`$$"""{{a}}"""`、字元 `'"'` 的剝除結果,在修後版本上正確。
- 判定表:22 組 `_choice_cs_judge` 輸入,修前 07e65993 與修後 beffb40f 輸出逐行 diff 相同(SAME)。輸入涵蓋巢狀類別、命名空間、中文方法名、同名跨類別、被跳過、參數化、編不過、`Error`/`Timeout`/`Aborted` 等結果與空結果。
- Kotlin 的 `_test_ref_method`、`_classify_one`、`_RULEPACK_SAMPLE_RE`、`legacy` 分支,讀程式碼確認與修前等價(Kotlin 的 profile 不在 `ref_last_dot` 那一列,走原路)。

**用真實 dotnet 9.0.117 + xunit 2.9.3 產生的 trx 驗過**
- 參數化多筆、被跳過(`NotExecuted`)、同名跨命名空間、巢狀類別、中文方法名,都照計劃 S15 判定。
- 例如綁 `OrderTests.Total` 而 `N1.OrderTests.Total` 被跳過、`N2.OrderTests.Total` 通過時,判 error「分不出綁定的測試有沒有被執行」。

**關鍵不變量**
- `t_guard_kill_rc_precedence`、`t_guard_kill_json_purity` 在修後版本跑,全綠(4 passed、6 passed)。
- 新增的 `_cs_why` 已加進 `--json` 的剔除清單。

### ③ 新發現在修前、修後的結果
只有 finding 1,兩版相同,所以不是修補造成的。

## 本案特定鏡頭:結果檔歸因與判定順序

- `_choice_cs_judge` 的順序是編不過、沒有結果、離開碼 0 為存活、歸因,符合計劃範圍 3 與 S15。
- 同名、被跳過、參數化都不會誤判成存活:綁定的測試被跳過時判 error 或弱證據,參數化有一筆失敗就判 killed。
- 不會誤判成殺掉:失敗的不是綁定的那支時,一律是 `killed_unattributed`。
- `_kill_merge_ready` 靠 `_choice_merge_shape` 只認 Gradle 指令,所以 C# 不會走合併快篩,`cr.info[cmd]` 不會被別的路徑繞過而 KeyError。

## pitfalls manifest

| 位置 | 判定 | 理由 |
|---|---|---|
| `scripts/lumos:28388`(`_kill_src_read`) | 誤報 | 有 `with open(...)` |
| `scripts/lumos:28399`(`_kill_src_write`) | 誤報 | 有 `with open(...)` |
| `scripts/lumos:31071`(合批編譯還原) | 誤報 | 有 `with open(...)` |
| `scripts/lumos:83066`(`/proc/<pid>/statm`) | 誤報 | 有 `with open(...)` |

## 圖譜鏡頭

- **`guard-kill`:** 兩條 ★INVARIANT★ 都沒被破壞,見 ② 的跑法。新增的 C# 編碼 `drifted` 與沒有結果的 `error`,都落在 rc 2 的一類,弱證據不放行。
- **其餘固定席節點:** 判不影響。這次改動沒有碰 `kotlin規則包`、`lumos-cli-read`、`lumos-cli-lifecycle` 的 re-inject、`design-loop`、`測試假綠形態` 的合約。
- **`bound-tests-gate`:** C# 的 `類別.方法` 綁定名改走 `_test_ref_method` 取方法段,Kotlin 平台的比對與修前相同。
- **殘留問答:** 「這次新增的殘留」段寫「算不出來」,我照派工詞翻了差異。`governance/residual-index.json` 在 46bc14c5..beffb40f 之間沒有變動,`docs/.governance-log.jsonl` 新增 48 行、其中沒有 residual-ask 列。所以沒有換編號或改字重問的殘留。

## 暫存

我的臨時目錄 `/tmp/lumos-seat-work/code-CSharp選擇點回指b/正確性-sonnet` 請編排者用給定的整行字面指令刪。

另外,我跑測試時系統暫存區 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 留下了 `gctl-run-*` 現場,時間約 22:40–22:41,我無法確定哪幾份是我的,所以沒刪。其中 `gctl-run-ivllidr6` 有別的 Python 程序開著,明確不是我的。

最高嚴重度:minor
