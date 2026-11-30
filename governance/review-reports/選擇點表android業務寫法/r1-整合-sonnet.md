severity: minor

整份讀完,最高只到次要問題。我另外確認了兩件事:`rememberSaveable` 與 `Result.retry` 的規則形狀,在 CI 釘的 ast-grep 0.51.1 和本機 0.51.2 命中一致;`_choice_also` 現況確如 spec 所述,一定找不到 saveable 套件的 import。以下 9 條都是接手者會撞到的 minor。

**1. 〈為什麼〉PRIOR-ART 殘留舊列數**
severity: minor
blocking: 否 — 只是文字不一致,不影響實作。
引句:「17 列各自的官方出處見〈依據來源〉」
- 全文其他地方都是 16 列。〈依據來源〉那張表是依機制列的,不是依列。
- r1-intake 說 17 改 16 已修,這一句漏掉了。

**2. 〈實務隱患〉測試範本宣稱過頭**
severity: minor
blocking: 否 — 只影響作者寫守門測試的成本,不擋上線。
引句:「skills/kotlin-idioms/test-templates.md 已有對得上的範本」
- file: `skills/kotlin-idioms/test-templates.md:4118` 的 T8 只有 `TestListenableWorkerBuilder`(測 Worker 本體)。
- 整份範本檔沒有 `WorkManagerTestInitHelper`。
- 所以 6 條 `ExistingWorkPolicy`、`ExistingPeriodicWorkPolicy` 列(同名工作政策)沒有範本。作者寫不出守門測試,會多放行「不是需求」,墊高 RETIRE-IF 比例。spec 把這 6 列也算成有範本。

**3. 範圍 5 沒交代 `_choice_also` 改動寫進哪篇筆記**
severity: minor
blocking: 否 — 會在提交時被擋,但可當場補。
引句:「Systems/kotlin規則包:`about_code` 加 `samples/choice-android.kt`;補一條 WHY」
- 範圍 3 改 `scripts/lumos` 的 `_choice_also`(加「原寫法名→套件」小表),照鐵則 5 要寫進該檔的家。
- frontmatter 的 `lands_in` 列了 `Systems/規格閘`,但範圍 5 整節沒有任何一項寫進規格閘。
- file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md` 完全沒有 `_choice_also`(grep 為空),要補的 WHY 和測試名沒人認領。

**4. S5/預期值表的「不命中」覆蓋缺三處**
severity: minor
blocking: 否 — 守衛有洞,但規則本身沒錯。
引句:「`doWork` 以外的 `fun k() = Result.failure()`(不帶引數)」
- `Result.retry` 那一列沒有 doWork 以外的 MISS。S5 只拿 `failure` 列證明 doWork 限定。把 `retry` 規則的 function_declaration 限定拿掉,測試仍綠。
- `ExistingWorkPolicy.KEEP` 與 `ExistingPeriodicWorkPolicy.KEEP` 互為跨型別 MISS:範圍 2 自己說「型別名要分開寫」,預期值表沒有對應的不命中列。
- `launchSingleTop` 沒有「非賦值」的不命中樣本(例如 `val launchSingleTop = true`)。只有 `inclusive` 有。
- 這三處規則被改壞都不會翻紅,不符合「每道檢查各改壞一次要紅」。

**5. 新測試的篩法沒綁條款,範圍寫錯會空轉變綠**
severity: minor
blocking: 否 — check.py 的全樣本核對還能補抓。
引句:「新測試 `t_choice_samples_android` 只看這批的列號範圍」
- file: `scripts/test_lumos.py:149239` 的 `_CB3_IDS` 是「暫定」常數。spec 沒說 Android 的範圍怎麼取。
- 第四批若先上線、列號往後挪,範圍寫錯時 `have` 變空集合。S5 又寫「表裡已沒有的列號跳過」,結果是 0 檢查也綠。
- 缺口一:第三批有 S10(第三批缺 HIT 時 `t_choice_samples_batch2` 應不紅),這份沒有對稱條款。spec 只在範圍 4 寫「實作時確認」,沒有驗收條款,日後有人放寬 `t_choice_samples_batch3` 的篩法就沒測試擋。
- 缺口二:file: `scripts/test_lumos.py:148930`(`_cb2_s6_filter`)與 file: `docs/lumos-toolchain-knowledge/Systems/kotlin規則包.md:106`(PITFALL)指出,篩列號會把整批掃描失敗(`<choice-samples>`)濾掉而變綠。S5 沒要求把它算進紅。

**6. `ExistingPeriodicWorkPolicy.UPDATE` 要 WorkManager 2.8 以上,spec 沒列為編不過來源**
severity: minor
blocking: 否 — 只會影響各列的「跑不出結果」統計。
引句:「不產生已棄用的 `REPLACE`」
- `KEEP → UPDATE`、`CANCEL_AND_REENQUEUE → UPDATE` 在 WorkManager 低於 2.8 的專案一定編不過。我印象中 `UPDATE` 是 2.8.0 加入的,沒有上網查證 ⚠。
- 〈實務隱患〉「編不過」那條沒提這點。S11 只在最新依賴的調研專案編一次。
- 老專案多的話,這幾列的「跑不出結果」比例會拖累 RETIRE-IF 的「超過一半就撤」判準。

**7. 全限定的 `ListenableWorker.Result.retry()` 會被靜默漏掉,〈天花板〉沒寫**
severity: minor
blocking: 否 — 屬於已知範圍的缺口,只差沒寫進去。
引句:「只收 doWork 本體裡、接收者是 `Result` 這個識別字的」
- 規則要求 navigation 第一個子節點是 `Result`。全限定寫法第一個子節點是 navigation_expression,不會命中。
- 這種寫法真實存在:file: `configs/ast-grep/kotlin-choice/samples/choice-batch3.kt:133`、`:134` 已有 `ListenableWorker.Result.retry()` 的 MISS 樣本。
- 〈天花板〉只列了同名自訂型別與位置引數,沒列這條漏判。

**8. S8、S11 兩條 manual 依賴 repo 外的私人資料夾,接手者無法重做**
severity: minor
blocking: 否 — 屬可執行性缺口,不影響上線判準本身。
引句:「證據存使用者私人實驗資料夾 android-choice-evidence-2026-12-01/」
- 實編專案、「30 支斷言」和分帳本專案都在 repo 外。
- 範圍 6、S8、S11 要求寫進 Verification,但沒有可在 repo 內重現的最小 Gradle 專案(AGP、WorkManager、Room、Navigation 版本)。
- 換人接手時,S11 實編只能照字面叫人去找那個資料夾。

**9. 對既有行為與合約的逐條判定(固定席)**
severity: minor
blocking: 否 — 以下各項判「不影響」,只有一個小提醒。
- `kotlin規則包`:不影響既有合約。samples 檔名落在 `_RULEPACK_SAMPLE_RE`(file: `scripts/lumos:67037`),Room 守衛與作弊比對對新樣本的處理與第三批一致。
- `CHOICE_TIERS`:不影響。Android 列全是 API(第 1 級),`CHOICE_TIERS` 不動;第四批的 `RET` 若先進表,也不會改動這批的級別。
- 第四批列號:衝突只在文字層。spec 已把第四批兩處「從 C-56 起」改成「接在已上線列號之後」(file: `docs/lumos-toolchain-knowledge/Projects/選擇點表第四批常用語法_計劃.md:25`、`:63`),測試常數的取法見第 5 條。
- 第三批 C-54 的 `Result` 排除:不影響。C-54 排除 `Result.retry()`、新列是換方法名,互不重疊。
- 既有測試:`t_choice_samples_batch3` 的篩法(file: `scripts/test_lumos.py:149312`)是依檔名、列號與 `<choice-samples>` 篩。新樣本不含 `choice-batch3.kt`,列號也不在 `have` 內,不會誤紅。
- 既有測試:`t_choice_points_batch3_stable` 的六支樣本檔沒有任何 Android 語法(grep 確認)。
- 既有樣本:`choice-batch2.kt:128` 的 `rememberSaveable(k) { 3 } // MISS C-37` 只核 C-37,新列命中它不衝突。
- `gov --stats` 依列號:只在列號沿用時成立,列號不重用的規則不變,不影響。

最嚴重 severity:minor。blocking 共 0 條。
