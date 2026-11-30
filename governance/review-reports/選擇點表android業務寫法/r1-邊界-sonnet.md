severity: major

先說明:這份是依你的格式要求重排的整份重交,內容沒改。我對規則形狀、極端寫法和編譯性實跑了 ast-grep 0.51.2,試寫的規則和輸入放在 /tmp/lumos-seat-work/選擇點表android業務寫法/邊界-sonnet/。

## 〈白話〉、〈範圍〉1~6、〈驗收條款〉的 finding

### finding 1:WorkManager 較舊的專案會編不過,驗收卻只實編最新版

severity: major
blocking: 是

判準:〈實務隱患〉斷言「一定編得過」,但有一種真實專案環境會編不過,而且驗收只在最新版專案上實編,會把這個洞當成沒有。

段落:〈實務隱患〉第一點,加〈範圍〉6 的實編。

引句:「列舉常數同型別互換一定編得過。」

- 問題:`ExistingPeriodicWorkPolicy.KEEP` → `UPDATE`、`CANCEL_AND_REENQUEUE` → `UPDATE`、`UPDATE` → `KEEP` 這三列會產出 `UPDATE`。`UPDATE` 與 `CANCEL_AND_REENQUEUE` 是 WorkManager 較晚才加進來的列舉值,我憑記憶認為是 2.8.0。⚠ 官方頁沒寫這兩個值的「Added in」,這個版本號未驗證。
- 後果:WorkManager 較舊的專案裡,壞法會編不過。
- 驗收漏洞:S11 的實編只套在調研用的最新版專案,過了也證明不了消費專案的版本都行。
- 查證:官方頁列出 `UPDATE` 與 `CANCEL_AND_REENQUEUE`,並註明 `REPLACE` 已棄用。
- file: `/Users/enzo/harness/lumos-lab-followups/scripts/lumos:79524` 這支 `_choice_also` 只處理補 import,沒有任何版本判斷。
- 要補的做法:這三列的「跑不出結果」要算進 RETIRE-IF 的口徑,並在〈天花板〉寫明依賴 WorkManager 版本。

### finding 2:Worker 重試只覆蓋 doWork

severity: minor
blocking: 否

判準:Worker 的重試選擇只覆蓋 `doWork`,同樣的業務決定在其他 Worker 寫法會靜默漏掉;〈天花板〉沒有承認這條路徑。

段落:〈範圍〉1 與〈用詞〉doWork 本體。

引句:「名稱是 `doWork`;`doWork` 裡另宣告的區域函式不算。」

- 問題:以下三種都不會中,卻都在問同一個「錯是暫時的還是永久的」。
  - 非協程版 `ListenableWorker.startWork()` 裡的 `Futures.immediateFuture(Result.retry())`
  - `RxWorker.createWork()` 裡的 `Single.just(Result.retry())`
  - 完整限定寫法 `ListenableWorker.Result.retry()`
- 實跑佐證:
  - 三種在 t5.kt 都不中。
  - 第三種的外層 navigation_expression 第一個子節點是另一個 navigation_expression,不是識別字 `Result`。
- 這個形狀不中不是偶然:批三 C-54 的「接收者最後一段是 Result 不收」已把 `ListenableWorker.Result.retry()` 排除。
- file: `/Users/enzo/harness/lumos-lab-followups/configs/ast-grep/kotlin-choice/rules-choice/api.yml:674` 是 C-54 的排除說明,同一檔 C-54 的 constraints 寫著接收者排除 `Result`。
- 矛盾:〈舊否決比對〉聲稱 C-54 與新列「互不重疊」,但實際上這個寫法兩邊都漏。

### finding 3:完整套件名、import 別名與直接 import 列舉項不中

severity: minor
blocking: 否

判準:完整套件名、import 別名與直接 import 列舉項這些寫法規則不中,而〈天花板〉第 2 點只提同名自訂型別與位置引數,沒有承認這幾種。

段落:〈範圍〉2「列舉常數各列:照 C-51 的 navigation_suffix 寫法」。

引句:「列舉常數各列:照 C-51 的 navigation_suffix 寫法」

實跑結果(t1.kt,規則同 C-51 形狀):

| 寫法 | 結果 |
|---|---|
| `OnConflictStrategy.REPLACE` | 中 |
| `OnConflictStrategy\n.REPLACE`(換行) | 中 |
| `OnConflictStrategy?.REPLACE` | 中 |
| `androidx.room.OnConflictStrategy.REPLACE`(完整套件名) | 不中 |
| `import … OnConflictStrategy as OCS` 後寫 `OCS.REPLACE` | 不中 |
| `OnConflictStrategy. /* c */ REPLACE`(註解夾在中間) | 不中 |
| `import androidx.work.ExistingWorkPolicy.*` 後寫裸 `KEEP` | 不中 |

- 原因:第一個子節點必須是單一識別字。完整套件名時外層第一個子節點是 navigation_expression。
- 影響:這些寫法的選擇點完全不產壞法,不留痕。

### finding 4:`popBackStack<T>(true)` 其實分得出 inclusive,卻被當成分不出

severity: minor
blocking: 否

判準:`popBackStack<T>(true)` 的第一個位置引數語法樹其實分得出是 `inclusive`,〈不做〉卻把它歸入「分不出」。

段落:〈不做〉第 3 條。

引句:「位置引數寫法的 `popBackStack("x", true)`(語法樹分不出第二個位置引數是不是 `inclusive`)。」

- 問題:型別安全導覽的 `popBackStack<Login>(true)`,reified 形式只有 `inclusive` 與 `saveState` 兩個參數,第一個位置引數就是 `inclusive`。
- 實跑:t4.kt 第 15 行不中,具名寫法 `popBackStack<Login>(inclusive = true)` 第 14 行中。
- 結論:這是可偵測卻被當成不可偵測而漏掉的平行路徑。
- 同類:`this.inclusive = true` 與 `this.launchSingleTop = true` 也因 `directly_assignable_expression` 的文字不是單純名稱而不中(t4.kt 第 6、24 行)。

### finding 5:PRIOR-ART 殘留「17 列」

severity: minor
blocking: 否

判準:內部數字不一致,是文件殘留,不影響實作。

段落:PRIOR-ART。

引句:「17 列各自的官方出處見〈依據來源〉。」

- 問題:全文其他處(〈白話〉「共 16 列」、〈範圍〉2「16 條」、S10)都是 16 列。r1-intake 說已把 17 改成 16,但這一處漏改。

### finding 6:週期工作兩列對應的決策表 D-12 不準

severity: minor
blocking: 否

判準:D-12 的對應不夠準,屬於可追溯性瑕疵,不改變行為。

段落:〈範圍〉1 `ExistingPeriodicWorkPolicy` 兩列。

引句:「不產生已棄用的 `REPLACE`」

- 問題:
  - D-12 的主觸發字是 `enqueueUniqueWork(`。
  - 週期工作用的是 `enqueueUniquePeriodicWork`,而且 KEEP 與 UPDATE 問的是「要不要更新排程設定」,不是「防重複送出」。
  - 後果:這兩列對得上的決策表是錯的,詰問的業務問題會被帶偏。
- file: `/Users/enzo/harness/lumos-lab-followups/skills/kotlin-idioms/checks-catalog.md:751` 是 D-12 那一列。
- D-11、D-12、D-13、D-41 這四個交叉引用目標本身都存在(第 750、751、752、780 行)。

## 已讀、無 finding 的部分

- 〈為什麼〉、〈舊否決比對〉、〈用詞〉、〈依據來源〉:已讀,無 finding。
- S9 的巢狀輸出量:我用 200 層與 1500 層巢狀 `popUpTo`、500 行 `Result.retry()` 實測。輸出分別約 35KB、270KB、67KB,0.7 秒內完成,遠低於 1MB。
- `rememberSaveable` 的形狀(S1、S5):規則形狀可行,無 finding。
  - 位置引數與尾隨 lambda、含 `==` 的引數、具名引數(`saver =`、`key =`、`inputs =`、`k2 =`)、巢狀內層具名引數,實跑都照預期。
  - 在 `Column {}` 裡的 `rememberSaveable(saver = S) {}` 也被正確排除。
  - 多行參數清單與 `rememberSaveable<String> {}` 都中。
  - 括號 lambda 寫法與完整套件名不中,屬漏判但可接受,與 finding 3 同類。
- doWork 區域函式(S5):`stopBy` 停在最近一層 `function_declaration`,物件運算式裡的 `run()` 不中,與規格一致。
- `Result.failure( )`、`Result.failure(/* c */)`、`Result.failure(\n)` 的空引數判定:以 `not has value_argument` 實跑,三種都中,`Result.failure(data)` 與具名引數都不中。
- 實作時要留意:doWork 名稱判定要用 `has simple_identifier`,不能用 `nthChild: 1`。`override suspend fun doWork` 的 modifiers 會佔掉第一個具名子節點。
- `_choice_also` 補 import(S1):`_situation_rule_has_import` 的別名與萬用判斷,對規格新增的原寫法小表沒有衝突。

## 實務隱患鏡頭

- 編不過:見 finding 1。
- 輸出量與時間:無,以上實測已排除。
- 併發、金流、對外送出、不可逆:無,規格自述的排除理由成立。這批只改型錄、規則與樣本,掃描都在本機。
- 守衛面:`t_choice_samples_batch3` 的 `have` 只含 C-38 到 C-55,新列號 C-56 起不會被它錯收,也不會讓它變紅。

最嚴重 severity:major;blocking 共 1 條(finding 1)。
