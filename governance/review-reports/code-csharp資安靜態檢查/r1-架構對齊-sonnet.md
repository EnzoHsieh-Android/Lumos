severity: minor

整份看下來,結構大致對齊既有做法,沒有跨層直呼,也沒有另起一套參數解析。只有三處不一致,都是 minor。

## 三問

**1. 分層與依賴方向:對齊。**
- `--alert-pack` 仍由 `alert_pack_main` 分派,在 `configs/ast-grep/kotlin-android/check.py:2701` 一帶,跟 `choice_pack_main`(`check.py:2360`)平行,`main`(`check.py:2721`)沒有新增分支。
- `_alert_loaded_problems` 掛進 `alert_sample_problems`,跟 `_alert_bad_good_present`、`_alert_good_problems`、`_alert_level_problems` 同層。問題形狀沿用 `(誰, 問題)`,`("<pack>", …)` 與 `(cfg, …)` 的用法和 `_alert_level_problems` 一致。
- `errors` 選填參數由 `alert_load_rules` 轉傳給 `_load_rule_dirs`。不帶時行為與原本相同,Kotlin 整套與 `--choice-pack` 呼叫 `_load_rule_dirs` 的地方都沒動。
- 規則檔一檔一條,放 `rules-unwired/`,檔名等於 id,跟既有的 `cs-async-void.yml` 一樣。
- 樣本是 `samples/bad/<id>/` 與 `samples/good/<id>/`,已知誤報用 `review-fp-` 前綴,跟既有 `cs-task-result/review-fp-ActionResult.cs` 一樣。
- 型錄的 SGC 列格式與原有列一致。〈資安涵蓋〉另開一節的做法已被設計審裁定,不報。
- 圖譜筆記寫進 Systems/csharp規則包與 Systems/kotlin規則包等既有的家。

**2. 命名與錯誤處理:大致對齊,有一處不一致(a1)。**
- 測試名 `t_csharp_rulepack_*`、`t_csharp_skill_*`、`t_csharp_security_*` 與既有 `t_csharp_rulepack_*` 一致。
- 規則 id `cs-auth-*` 沿用 `cs-` 前綴,代號沿用 `SGC-n`。
- 結束碼沿用 `check.py` 檔頭寫的 0、1、2。
- ⚠ 交編排者:`cs-auth-` 這個子前綴,Kotlin 沒有對照。Kotlin 的資安規則叫 `kt-secretkeyspec-literal-key`,沒有類別前綴。C# 的 `cs-auth-http-endpoint-literal`、`cs-auth-cert-validation-disabled` 其實不是授權類,但這是專案第一次替資安規則定名,沒有既有做法可對,我不硬判。

**3. 第二種做法:有兩處重複(a1、a2),另有一處範本結構不一致(a3)。**

## 發現

### a1 兩個「讀檔、判不是一般檔、對應錯誤」的函式各寫一份
severity: minor
blocking: 否
引句:「        if errors is not None and not stat.S_ISREG(os.stat(f).st_mode):   # 具名管道、裝置、資料夾:去讀會卡住或讀不了,不讀」
引句:「        if not stat.S_ISREG(mode):             # 具名管道、裝置、socket:去讀會卡住或讀不完,不讀」
file: `configs/ast-grep/kotlin-android/check.py:79`、`configs/ast-grep/kotlin-android/check.py:2619`
- 新增的 `_read_rule_file` 與 `_alert_read` 做同一件事:`stat`、`S_ISREG`、`UnicodeDecodeError`、`OSError` 各對應成一行問題。
- 專案原本的寫法是一句 `except (OSError, UnicodeDecodeError)`(`check.py:964`、`check.py:1314`、`check.py:1912`),或 `is_file()` 加 `UnicodeDecodeError`(`check.py:2052` 的 `template_problems`)。
- 具體差異:同一個「路徑是資料夾」的輸入,`_read_rule_file` 報「規則檔不是一般檔(具名管道、裝置、資料夾這類不讀)」,`_alert_read` 報「型錄檔是資料夾、不是檔」。兩邊訊息與判法各自維護。
- 維護風險:日後要加讀不了的情形(例如權限被拒的訊息格式)得改兩處。

### a2 `loaded_rule_ids` 與既有 `loaded_count` 各自重寫「跑 ast-grep 並解析 effectiveRuleCount」
severity: minor
blocking: 否
引句:「    m = re.search(r"effectiveRuleCount=(\d+),skippedRuleCount=(\d+)", r.stderr)」
file: `configs/ast-grep/kotlin-android/check.py:2168`、`configs/ast-grep/kotlin-android/check.py:2186`
- 兩個函式都有:`_TIMED_OUT` 守門、`subprocess.run(... timeout=SCAN_TIMEOUT)`、`TimeoutExpired` 時設 `_TIMED_OUT`、`OSError` 處理、同一條 `effectiveRuleCount` 正規式。差別只在 `--inspect` 的層級(`summary` 對 `entity`)和失敗時回不回原因。
- 計劃只裁定了「`loaded_rule_ids` 跟 `_alert_level_problems` 方向不同、不合併」。它跟 `loaded_count` 的重複沒被裁定。
- 具體失敗場景:日後 ast-grep 摘要行格式改變,`loaded_count` 和 `loaded_rule_ids` 要各改一次。目前只在 0.51.1 與 0.51.2 驗過。
- 這不是行為錯誤,所以只列 minor。

### a3 C# 範本 T1 的小節結構跟 Kotlin 範本不同
severity: minor
blocking: 否
引句:「把應用程式真的啟動起來、列出所有路由端點,逐一看授權中繼資料。」
file: `skills/kotlin-idioms/test-templates.md:137`、`skills/kotlin-idioms/test-templates.md:922`
- Kotlin 的每個 `## T<n>` 節都以「型錄列:…」一行開頭,接 `### 依據`、`### 依賴`、`### 測試`。
- C# 的 T1 改成「四支檢查 / 使用前提 / 範本」。沒有「型錄列:」一行,沒有 `### 依據`,出處放在〈資安涵蓋〉。
- 具體差異:共用自檢的 `template_problems`(`check.py:2036`)只認 `## T<n> ` 標題,所以不會報錯。但讀 Kotlin 範本的人期待的「依據、依賴、測試」三段,在 C# 這份找不到對應。
- ⚠ C# 沒有既有範本可對(T1 是第一份),Kotlin 又只有一份可比。判成 minor,請編排者決定要不要統一。

## 已驗與未驗
- 已驗:引句都用 `grep -F` 對過 `r1-pack-C.patch`,各只命中一行。`_read_rule_file` 與 `_alert_read` 的重複確實在 patch 裡。`loaded_count` 與 `loaded_rule_ids` 的重複,我對照了 `check.py:2157` 與 `check.py:2175` 的現況。
- 已驗:`check.py` 既有的讀檔寫法、Kotlin 型錄與範本的小節結構、C# 既有規則與樣本的目錄形狀。
- 沒做:沒有改壞實驗、沒有跑測試。這個席只判一不一致,不找 bug。
- 沒讀:`r1-pack-D.patch`(圖譜筆記)只看了檔案清單,沒逐段比對摘要行的寫法。
- 殘留鏡頭因超時沒算出來,我沒有核對。
- 鏡頭固定席節點:Systems/kotlin規則包、測試假綠形態、arch-alignment-lens、測試執行器、test-quality-handbook、授權與歸屬、bound-tests-gate、canary-audit。對這份 diff 都不構成合約衝突。
- 理由:`check.py` 的改動不影響 Kotlin 整套與 `--choice-pack` 的輸出,新測試是新增,沒有改動合約綁定的測試。

臨時目錄 `/tmp/lumos-seat-work/code-csharp資安靜態檢查/架構對齊-sonnet` 已照派工詞的字面指令刪除。
