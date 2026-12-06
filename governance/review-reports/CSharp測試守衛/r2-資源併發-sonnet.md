severity: major

我拿 ast-grep 0.51.2 在臨時目錄做了實驗(實驗目錄已刪)。規則用 4 條「抓所有 invocation、method、class、attribute」的假規則,真正的 `csharp-test-guard` 規則包還不存在。下面的倍數和速度只當量級看。

## 風險類逐類回答

- **金流、對外送出、不可逆:** 同意排除。新增的部分只讀 git 物件、寫自己的暫存夾,理由具體。
- **併發(同機兩次推送):** 暫存夾各用各的、檔名用序號,沒問題。ast-grep 的暫存夾若在 `_choice_scan` 自己開的登記裡,SIGTERM 會收;結果夾的缺口見 finding 8。
- **資源:** 見 finding 1 到 3、6 到 9。
- **守衛面:** 這份是推送閘,沒排除是對的。最重的風險是「逾時或超限被歸成不擋」,結果實作上會漏擋,或走到另一條會擋的路。

## 逐節

- 摘要、白話、為什麼、PRIOR-ART、RETIRE-IF、現況、〈不做〉、〈落地順序〉、〈只提醒的類別到期重看〉、〈回退〉、〈要人裁〉、〈對不上〉、〈用詞與出處〉:已讀,無資源面 finding。這幾節的交叉引用都找得到目標。
- 範圍 2、8:見 finding 1 到 4。
- 範圍 1:見 finding 5。
- 範圍 6、9:見 finding 6。
- 範圍 10:見 finding 7、8。
- S31:見 finding 9。

## Findings

**1.**
severity: major
blocking: 是 — 不改,掃描會吃掉整個截止時間,後面的 git 步驟全部逾時,整次比對被記成「沒跑完」,block 專案反而被擋,跟 `cs_scan_timeout` 只報不擋的設計相反。
引句:「時限用完還沒掃的檔歸 `cs_scan_timeout`(範圍 8)。」
- 規格寫「整批最多占一半、剩下給逐檔」,所以掃描用掉 100% 的剩餘時間,沒有為後面的步驟留尾巴。
- file: `scripts/lumos:74279`、`74287`:`_git_timeout` 在剩餘 ≤0 時回 ≤0,`_lens_git_dl` 直接回 None。
- file: `scripts/lumos:58417`:`_tg_analyze` 迴圈開頭就 `raise TimeoutError`,之後的 `_tg_test_rules`、`_tg_redbase_cands` 也都吃同一個 deadline。
- file: `scripts/lumos:47816`:`_lint_new_guard` 把 TimeoutError 記成 `error`,走 kind=guard 沒跑完,block 專案被擋。
- 所以 S24 的「掃描時限用完…不記成沒跑完」做不出來,除非另外預留尾端時間。規格沒寫預留多少。

**2.**
severity: major
blocking: 是 — 沿用的逐檔掃描沒有單檔上限,一支卡住的檔會讓排在它後面的檔全部歸 `cs_scan_timeout`(不擋),預期值表的「另 2 支照比」做不出來。
引句:「自造:改動含 3 支 C# 測試檔,其中 1 支逐檔掃描逾時」
- file: `scripts/lumos`(選擇點那批 csharp-l2b 工作樹):`_choice_scan_each` 每支檔拿到的 timeout 都是 `deadline - now`,也就是整個剩餘時間。
- 逾時那支用光全部剩餘,下一支開頭 `left <= 0` 就記「沒掃到」。
- 規格寫了 S24、預期值表(單支逾時、其餘照比),卻沒定單檔上限的數字,也沒寫要改 `_choice_scan_each`。
- 單支掃很久的檔(例如超大輸出,見 finding 3)就足以讓整個推送範圍的 C# 測試檔全部靜默漏比。

**3.**
severity: major
blocking: 是 — 輸出超限在推送路徑上實際表現成 rc=-25,規格的分類規則會把它歸 `cs_parse_error`,兩版都超限時走「當成改到、擋」,跟「輸出超限歸 `cs_scan_timeout`、只報不擋」正好相反。
引句:「逐檔掃描時那支回傳碼不是 0 或 1。」
- 推送路徑用 `_lint_wt_fsize_cap`(RLIMIT_FSIZE = 64MB + 1MB 餘量)。輸出一過上限,ast-grep 先被 SIGXFSZ 殺掉。
- 我實測:同樣的限制下回傳碼是 -25,輸出檔停在 68,157,440 位元組。
- file: `scripts/lumos`(csharp-l2b)`_choice_scan_one`:`rc not in (0, 1)` 先 raise「掃描回 -25」,事後 `st_size > _LINT_SARIF_MAX_BYTES` 那支檢查在實務上走不到。
- 規格要把「回傳碼非 0/1」歸 `cs_parse_error`、「輸出超限」歸 `cs_scan_timeout`。但 `_choice_scan_each` 回的只有 `{檔: 自由文字原因}`,沒有原因類別。規格沒寫要改這個介面,也沒寫 -25 屬於哪一類。
- 實測觸發輸入:一支 3.1 MB 的平鋪 NUnit 測試檔(2 萬個方法),低於 `_TG_MAX_BYTES` 的 5 MB,但輸出 89.6MB。
- 同一個檔改前改後都這樣,等於兩版都剖不出,走範圍 8 的「當成改到、擋」,該檔變成 `tq/unparsable` 候選。
- 另外,`_TG_MAX_BYTES` 5 MB 其實不是有效上限。用上面那組規則,輸出約是原始碼的 28 倍,實際可掃上限約 2.3MB,規格沒標。

**4.**
severity: minor
blocking: 否 — 照這個例子寫 S24 的測試會做出一支其實掃得過的檔;實作者可能去改上限湊結果,但這是例子數字錯,不是設計錯。
引句:「1500 層巢狀類別、檔才 2 萬多位元組,ast-grep 輸出就超過 50MB」
- 〈依據來源〉自己寫的輸出是 52,490,624 位元組、常駐記憶體約 65MB。
- file: `scripts/lumos:47466`(csharp-l2b 同):`_LINT_SARIF_MAX_BYTES = 64 * 1024 * 1024` = 67,108,864。
- 52.49MB 小於 64MiB,65MB 小於 `_CHOICE_SG_RSS_MAX` 的 1GB,兩個上限都不會觸發。這支檔會被正常讀進來,不是 `cs_scan_timeout`。
- 我用 22,938 位元組的 1500 層巢狀實測,輸出約 60MB,同樣在上限內。
- S24 預期值表那列和〈實務隱患〉對 `cs_scan_timeout` 的例子,要換成真的會超過 64MiB 的輸入(例如更深的巢狀),並標明量測時用的規則。

**5.**
severity: minor
blocking: 否 — 讀檔第 1 步的樣式沒定義,讀取量也沒上限,但能在實作時補;只是現在照規格寫不出來。
引句:「`git grep -l -E '<繼承測試屬性的宣告字樣>' <版本> -- '*.cs'`」
- 這個佔位符全文沒有定義,第 2 步的 `<測試屬性字樣>` 也只有範圍 1 的清單,沒有正則。
- 第 1 步讀「宣告檔」的內容,沒套 `_TG_MAX_BYTES`、`_TG_MAX_LINES`、`_TG_MAX_TOTAL`。第 3 步才套。
- 宣告檔的數量和總位元組都沒有上限,起訖兩版各一次。
- 樣式沒寫死,就無法估這一步的讀取量。

**6.**
severity: minor
blocking: 否 — 提醒行數沒有上限,大改動時推送輸出會灌爆,但只是難讀,不會判錯。
引句:「新增告警閘的提醒由 `_cl_say_lint_guard_notes` 印」
- 既有的候選輸出有上限:file: `scripts/lumos:47685`:`_LINT_NEW_TQ_SHOW = 50`,超過印「另有 N 條」。
- 誠實層的沒檢查到清單也有上限:file: `scripts/lumos:88141`:`_UNSEEN_LIST_MAX = 20`。
- 新的 `notes` 規格沒寫上限。
- 推送前掛鉤放行時,`_cl_out` 整份進 grep 轉印(file: `scripts/hooks/pre-push:709`)。
- 提醒又「不用放行」,同一批提醒每次推送都會重印,不會消失。
- 一次改 500 支 C# 測試檔,斷言風格大改時(`tq/assert-weakened`、`tq/no-assertion` 是逐測試一筆),`notes` 可到數千行。

**7.**
severity: minor
blocking: 否 — 大量綁定共用整套指令時重複解析結果檔,只是慢,不會判錯。
引句:「同一個 `(root, cmd)` 去重時共用同一次跑與同一個結果夾」
- file: `scripts/lumos:78778`:`_ran_evidence_check` 是在 `results` 迴圈裡每個項目各呼叫一次。
- 規格要它每次讀結果夾,但沒說去重後只解析一次。
- 整套跑的指令(沒有 `{method}`)底下掛 N 條綁定,就會重複解析同一個結果夾 N 次。
- 我實測 13.6MB 的 trx 單次約 0.165 秒,推到 64MB 上限約 0.8 秒,100 條綁定約 80 秒。

**8.**
severity: minor
blocking: 否 — 結果夾在被中斷時會留殘骸,不影響判定,但規格寫的收尾保證超過它做得到的。
引句:「既有殘骸清理(超過一天的暫存)的掃描擴到這份新的暫存前綴與範圍 10 的結果夾前綴」
- `_one` 的 `finally` 刪結果夾,收到 SIGTERM 時 Python 不跑 `finally`(預設 SIGTERM 行為,沒登記進 `_LINT_WT_REG`)。S46 也只測跑完、逾時、例外三種,沒測 SIGTERM。
- 平行模式下 `_one` 在 daemon 執行緒,主流程 Ctrl-C 收掉子程序後,`finally` 跟程式結束搶時間,可能沒跑完。
- 殘骸清理是 `_lint_new_clean_stale`,file: `scripts/lumos:47556`。它只掃 `lumos-lint-*.sarif` 與 `.lumos/lintbase-*`,所以「擴到」需要寫程式,規格沒指名函式與呼叫處。
- 它的呼叫處在 `_lint_new_tools`(`47899`)與工作樹模式(`45903`),但 `_lint_new_tools` 在沒宣告檢查工具(no-config)時開頭就提早返回,走不到。單獨跑 `lumos test-guard` 與 `code-loop check` 的綁定測試路徑也不經過它。
- 沒有程序保護寫入量:`dotnet test` 的結果檔輸出沒有大小上限,只有時間上限。

**9.**
severity: minor
blocking: 否 — 120 秒、500 支小檔的門檻能過,但它沒綁位元組數,大一點的推送會無聲落到 `cs_scan_timeout`。
引句:「當一次改動含 500 支 C# 小測試檔時,比對 應 在 120 秒內結束」
- S31 沒定「小」是多少位元組。
- 我用 100 支 24KB 檔逐檔跑,約 1.3MB/秒(4 條假規則)。120 秒大約 150MB。
- 正式規則包的規則更多,速度只會更慢。`_TG_MAX_TOTAL` 的 200MB 讀取上限(起訖兩版合計)在 120 秒內做不完,尾端的檔會無聲歸 `cs_scan_timeout`。
- 500 支 24KB 的檔(合計約 12MB)整批掃的輸出約 322MB。這個量超過 64MB 輸出上限,整批必然失敗、退回逐檔,規格沒提這個常態。
- 另外,範圍 2 寫 `lumos test-guard` 單獨跑給 120 秒時限。引句見範圍 2:「`lumos test-guard` 單獨跑(`cmd_test_guard` 現在呼叫 `_tg_analyze` 不帶截止時間)時給固定 120 秒總時限」。
- 沒寫這個 deadline 是只給 C# 掃描,還是傳進 `_tg_analyze`。若傳進去,Kotlin/Java 單獨跑時 git 讀取也會有時限,跟〈不做〉「不改 Kotlin 與 Java 的任何行為」衝突;若只給掃描,則要另說。

**10.**
severity: minor
blocking: 否 — 兩個讀檔額度各算各的,混合推送的記憶體上限放大,但不影響判定。
引句:「只把第 2 步篩出的檔的兩版內容讀進來(這時才套 `_TG_MAX_BYTES`、`_TG_MAX_LINES`、`_TG_MAX_TOTAL`)」
- file: `scripts/lumos:58417` 起的 `_tg_analyze`:Kotlin/Java 的 `_tg_read` 加紅燈版補讀用 `consumed` 串接同一個 `_TG_MAX_TOTAL`。
- 規格要 C# 另走 `git cat-file` 取位元組(範圍 8 嚴格解碼),沒說這份 C# 讀取量要不要併進 `consumed`。
- 若不併,混合改動時起訖兩版合計最多 `_TG_MAX_TOTAL` × 2 以上都被讀進記憶體。

## 圖譜鏡頭(固定席)

- **`Systems/bound-tests-gate` 的 ★INVARIANT★:「對 impact 固定席上合約綁的測試逐支真跑,任一紅/懸空/偽證據/證不出跑過 → 擋」。** 判不影響合約本身。
  - 規格只換「跑過的證據」來源:從主控台文字改成結果檔。
  - 規格也寫了「證不出仍判沒證據」,懸空仍走非 real 分支、結束碼非 0 仍先判紅。
  - `_RAN_EVIDENCE["csharp-xunit"]` 那一列保留,不動 `_codeloop_guard_verdict` 靠它在不在決定跳不跳過濾冒煙測試的行為。
  - 唯一要補的是 finding 7 的重複解析,屬效能,不是合約破壞。
- **`Systems/test-guard`:** 0 行 KEY、0 條合約,「比對出錯不放行」那條 WHY(綁 `t_lint_new_test_guard_failure_blocks`)是檔案內的描述。
  - finding 1 會讓「逾時」這條路徑連動到整體記成沒跑完,是設計一致的方向。
  - finding 3 會讓一部分超限檔走到擋的路,偏離規格自己寫的「只報不擋」。
- **`Systems/規格閘`:** 規格沿用其整批掃與失敗退回逐檔。沒有新的合約衝突。

最嚴重等級:major,blocking 共 3 條(finding 1、2、3)。
