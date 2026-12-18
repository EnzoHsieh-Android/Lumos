severity: major

審查範圍:r1-snapshot.md 全文,對照 `scripts/lumos`、`scripts/test_lumos.py`,並在複本上實跑多模組實驗專案的 Gradle(加 `--offline`)。臨時目錄已刪。

## 發現

**c1**
severity: major
blocking: 是。實作者照〈範圍 2〉做完會誤以為選擇點(推送前閘)也看得到翻譯句,但它看不到,要改放的位置。
- spec 段落:〈範圍 2〉〈事後翻譯〉。
- 引句:「三條會跑殺傷力的路(`guard kill`、`choice-kill`、`situation-rule`)都走這兩處,不用各自接。」
- 問題:翻譯句只接在結果列的 `detail` 欄,但 choice-kill 全數基準不綠時,原因與帳上字串取的是「失敗摘錄優先、說明欄墊底」。
  - 基準不綠的列,`fail_excerpt` 必定非空。沒有可挑的錯誤行時,會退回輸出結尾字。
  - 所以 choice-kill 的原因與治理帳只有英文摘錄(`Problem configuring task…`),翻譯句永遠不會出現。
  - spec 〈為什麼〉想解決的「基準不綠、要自己從摘錄推改法」,正是 choice-kill 這條路,它沒被解決。
  - `guard kill` 與 situation-rule 有印 `detail`,所以那兩條路有效。
  - 條款 S5、S10 只驗結果列的說明欄,綠燈也抓不到這個缺口。
- 佐證:file: `scripts/lumos:98218`(`rows[t].get("fail_excerpt") or rows[t].get("detail")`)、file: `scripts/lumos:98243`、file: `scripts/lumos:35099` 與 file: `scripts/lumos:37182`(`fail_excerpt` 的來源)、file: `scripts/lumos:95182`(situation-rule 印 `detail`)。
- 建議:翻譯句也要進 `fail_excerpt`(例如放在最前面),或 `_choice_kill_judge` 另外接。預期值表補一列 choice-kill 的原因字串。

**c2**
severity: major
blocking: 是。守衛面「碰得到」的主要緩解寫的做不到,實作者會照字面做出診斷不了的硬擋。
- spec 段落:〈實務隱患〉第一條對〈做法〉第四點。
- 引句:「擋下訊息多的那一行就是給這種情形看的(看得出是哪種東西害的)」
- 問題:
  - 〈做法〉規定那一行是固定字串,三種旁證全列、不點名是哪一種。
  - `_gradle_blocked_tasks` 回傳「不變」,只回任務名。
  - `_gradle_android_evidence` 回的旁證字串在 `_gradle_module_android` 被壓成布爾值,沒有任何消費者。
  - 所以誤擋時使用者看不出是 `src/main/res` 還是清單檔害的。
  - 同一段又承認「沒有放行的開關」。選擇點的事前檢查是推送前閘,純 JVM 模組若因旁證被誤擋,沒有使用者端的繞法。
  - REVISIT 只靠有人回報。
- 佐證:file: `scripts/lumos:95629`(只回 `bad` 任務名清單)、file: `scripts/lumos:95808`(唯一呼叫端只拿任務名)。
- 建議:二選一。
  - 讓擋下訊息點名實際命中的旁證,為此要改回傳形狀,並補預期值列。
  - 或刪掉「看得出是哪種」的宣稱,另寫放行或繞法。

**c3**
severity: minor
blocking: 否。認不到時退回現況(沒有翻譯句),不會講錯。
- spec 段落:〈事後翻譯〉,條款 S4。
- 問題:spec 處理了行尾 `\r`,沒處理 ANSI 色碼。
  - 在實驗專案複本用 `--console=rich` 實跑,第二行實際是 `^[[33m> ^[[39mUnknown command-line option '--tests'.`,字面 `> Unknown…` 比不上。
  - `--console=plain` 與 `-q` 下兩行相鄰、無色碼,認得到。
  - 專案的 `gradle.properties` 設 `org.gradle.console=rich`,或 run_cmd 帶 `--console=rich`,就會踩到。
  - 檔內已有現成的色碼剝除(`_ANSI_RE`),不必另寫。
- 佐證:file: `scripts/lumos:91224`。
- 建議:S4 補一列帶色碼的輸入,實作時先剝色碼再比對。

**c4**
severity: minor
blocking: 否。只是多一句不準的建議,判定不受影響。
- spec 段落:〈事後翻譯〉。
- 問題:只要 Gradle 回「不認得 `--tests`」就一律說「Android 的 test 與跨平台彙總任務都不收,改成帶變體」。但 `:x:check`、`:x:build`、`:x:allTests` 這類非 Test 任務也會回同一句,翻譯會講錯原因。
- 建議:任務名最後一段是 `test` 時才接這句建議,其他任務名只講「該任務不收 --tests」。

**c5**
severity: minor
blocking: 否。
- spec 段落:〈做法〉第四點,條款 S3。
- 問題:固定那一行在「原因裡有擋下的 test 任務」時就印。
  - 頂層 `test`、`:test` 被擋是看平台根的建置檔字樣,完全不看旁證。這時印「或模組資料夾有 src/main/AndroidManifest.xml…」會誤導。
  - S3 只測了模組那條。
  - 同一件事還有繞過口:`./gradlew -p <模組資料夾> test --tests …` 是頂層 `test`,不看旁證,事前不擋,到 Gradle 才失敗,與 `:模組:test` 的處理不一致。
- 建議:S3 補頂層 `test` 被擋的列。擇一處理:只在有模組型被擋時才印那一行;或明寫 `-p` 的情形留給事後翻譯。

**c6**
severity: minor
blocking: 否。
- spec 段落:〈事後翻譯〉句子長度。
- 問題:情境題人裁印說明欄時,先 `_kill_esc` 再截 300 字。
  - 翻譯句約 197 字,任務名 60 字、前綴 `baseline 非綠(rc=1) whole-suite;` 時總長約 260 字。
  - 若 `_kill_esc` 展開控制字元,後半(`./gradlew tasks --all` 那段)可能被截掉。
  - 判定不受影響,只是句尾會缺。
- 佐證:file: `scripts/lumos:95182`。
- 建議:句子縮短,最重要的「改成 test<Variant>UnitTest」放前面。

## 已核對、沒問題的部分

- 〈現況〉各項宣稱屬實:
  - `_gradle_blocked_tasks` 只有一個呼叫端 `_situation_rule_android_cmd_problem`,後者由 `scripts/lumos:95005` 與 `scripts/lumos:102350` 呼叫,`guard kill` 不經過它。
  - 「基準不綠」結果列正好兩處:`scripts/lumos:35096`、`scripts/lumos:37181`。
  - `_SRCSET_DEVICE_NAME_RE`(`scripts/lumos:95570`)、`_gradle_task_list`、`_kill_fail_excerpt`、`mg.plats` 都存在。
  - `_kill_run` 回傳的是全文(上限 256KB),不是 tail200,所以翻譯函式拿得到整份輸出。
- 〈為什麼〉實跑表:對照實驗專案,`feature/checkout/impl`、`payments/legacy-pay-impl`、`core/money` 底下確實沒有清單檔或資源資料夾。plain 模式的 Gradle 輸出與引用的兩行相鄰、逐字相同。
- 範圍 3 補充句:`_choice_merge_shape` 的拒絕原因(`{method}` 數量不為 1、Gradle 段不為 1、任務不為 1 個單元測試任務、`--tests` 前綴)都被「只認…用 --tests 帶 {method}」涵蓋。
- 預期值表的排序列:S1「`androidInstrumentedTest` 排在 `androidTestDemo` 前」成立(`I` 小於 `T`)。S2 各列照〈做法〉的規則都推得出預期。
- 版型語料測試:已知答錯清單的鍵與格子數斷言位置(`scripts/test_lumos.py:22492` 附近)與 spec 描述一致。
- 語料測試與 `t_situation_rule_android_run_cmd_check` 的既有案例沒有「有清單檔或資源資料夾卻預期不擋」的夾具,S7 的 keeps 沒看到衝突。

## 固定席節點(guard-kill)

- INVARIANT guard kill rc 優先序:不影響。判定與離開碼不變,只多說明欄文字與 stderr 的合併補充句。
- INVARIANT `--json` 成功跑完時 stdout 恰一行合法 JSON:不影響。合併補充句走 stderr;說明欄多的字由 `json.dumps` 序列化,不破壞單行 JSON。
- `Systems/gradle模組認法`、`棧別提問表態閘`:派工只附了落點統計,沒附內容,無從逐條判。

## 實務隱患鏡頭

- 併發:無,只讀檔案系統存在與否,不寫檔。
- 效能:`src` 底下多列一次資料夾,數量通常是個位數,事前檢查每次殺傷力只問一次。
- 資源:無新增。
- 回滾:revert 即可,spec 已寫。
- 漏列:守衛面「擋的範圍變大」的誤擋沒有使用者端放行路徑(見 c2),且症狀診斷靠固定字串(見 c2、c5)。

總結:最嚴重是 major,blocking 共 2 條(c1、c2),其餘 4 條 minor 不阻擋。
