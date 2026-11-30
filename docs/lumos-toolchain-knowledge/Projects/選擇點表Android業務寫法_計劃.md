---
type: project
status: doing
created: 2026-12-01
updated: 2026-12-01
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/kotlin規則包
  - Systems/規格閘
related:
  - "[[Projects/改動選擇點都要有需求守住_計劃]]"
  - "[[Projects/選擇點表第二批常見誤用寫法_計劃]]"
  - "[[Projects/選擇點表第三批業務情境寫法_計劃]]"
  - "[[Projects/選擇點表第四批常用語法_計劃]]"
  - "[[Projects/選擇點對應需求路線_計劃]]"
---
# 選擇點表Android業務寫法_計劃

## 白話

選擇點表([[Projects/改動選擇點都要有需求守住_計劃]])每列是「一個語法節點換成兄弟寫法」的機械壞法:換了測試還綠,就表示沒有測試守住那個選擇,推送前要作者補測試、寫回規格或寫理由放行。前三批收的是 Kotlin 語言與協程、Flow、Compose 副作用的寫法;Android 框架本身「兩邊都合法、哪邊對看需求」的設定值一列都沒有。

這一批(第五批;檔名與測試名照前幾批用批次序號 batch5,計劃名照主題叫 Android)收 Android 框架的業務選擇,共 16 列(從 C-56 起依〈範圍〉順序;[[Projects/選擇點表第四批常用語法_計劃]] 還沒上線,誰先上線誰先佔號,後上線的接在後面):

- **畫面狀態撐不撐得過程序被殺**:`rememberSaveable { … }` → `remember { … }`。問:「使用者切去別的 App、回來時程序已經被系統收掉,這個輸入或選擇要不要還在?」
- **Room 主鍵衝突怎麼處理**:`OnConflictStrategy.REPLACE`、`IGNORE`、`ABORT` 互換(3 列)。問:「同一個 id 已經存在時,要用新的蓋掉、保留舊的,還是當錯誤處理?」
- **導覽返回堆疊**:`popUpTo` 裡與 `popBackStack`/`popUpTo` 具名引數的 `inclusive = true/false` 互換(2 列)、`launchSingleTop = true/false` 互換(2 列)。問:「到了新頁以後按返回,要不要還能回到那一頁?」「已經在這一頁時又導到同一頁,要疊一份新的還是沿用?」
- **WorkManager 同名工作**:`ExistingWorkPolicy.KEEP`、`REPLACE`、`APPEND_OR_REPLACE`(3 列)與 `ExistingPeriodicWorkPolicy.KEEP`、`UPDATE`、`CANCEL_AND_REENQUEUE`(3 列)。問:「同一件工作還在排隊或還在跑時又被觸發,要沿用舊的、取消舊的重來,還是排在後面?」
- **背景工作失敗要不要重試**:Worker 的 `doWork` 裡 `Result.retry()` ↔ `Result.failure()`(2 列)。問:「這個錯是暫時的還是永久的?」

## 為什麼

使用者 2026-12-01 原話:「查世界，Android有什麼需要收錄的選擇點，就加進去」,同時交代「無人值守，把這個實驗專案的經驗，優化落地到工具鏈」。

分帳本 Android 實驗(2026-11-22~12-01,四批實作)量到:選擇點存活扣掉等價後約三分之一是「規格沒提、AI 自己做的決定」——這正是選擇點表要翻出來的東西;但實驗裡最常碰到的 Android 決定(畫面狀態要不要存、主鍵衝突、返回堆疊)表裡一列都沒有。實例:除錯設定頁的輸入用 `rememberSaveable` 保存,換成 `remember` 照樣編得過、程序被殺後輸入就不見;推送前的情境題要求引規格、規格沒寫,只能手寫條款補上(實驗私人紀錄的 D-44)。

PRIOR-ART: 同前三批的論文〈Practical Mutation Testing at Scale〉https://arxiv.org/pdf/2102.11378 (2.2 在語法樹上產生、表 1、3.2.1 編不過的壞法事前擋)與 MutApi 的 API 兄弟改寫表(https://sqlab-sustech.github.io/files/paper/ICSE2019-mutapi.pdf)。Android 專屬變異算子的論文(MDroid+ https://arxiv.org/abs/1801.06267 的 38 個算子)多是故障注入(拿掉權限、塞 null、改 Manifest),不是「兩邊都合法」的業務選擇,不照收。16 列對應的官方出處見〈依據來源〉。2026-12-01 調研 21 個候選,其中 14 組在 Robolectric 本機測試實測過「兩種寫法都編得過、測試分得出」(共 30 支斷言,有的組比了三種寫法)(證據存使用者私人實驗資料夾 android-choice-evidence-2026-12-01/),這批收實測過、分級是「高」的那 7 組(〈用詞〉調研分級)。

RETIRE-IF: 同第二、三批:上線日起滿兩個月,讀 `gov --stats` 選擇點段的「依列號」數字:任一列放行至少 5 筆、其中理由是「等價」或「不是需求」的超過八成(「不適用」算分母不算分子),或那一列至少 5 個壞法、其中跑不出結果超過一半(「基準不綠沒跑」不算),就把那一列撤掉(〈回退〉第 1 項)。
REVISIT:2027-02-01 這批上線滿兩個月(上線日在合併時補進 Verification,這一天先照 2026-12-01 估),讀各列殺掉率、跑不出結果比例與放行理由,決定留哪幾列;同時看調研中級的 7 組(`getStateFlow` → `MutableStateFlow`、外鍵 `CASCADE`、`unique = true`、`Lifecycle.State.STARTED`/`RESUMED`、`BackHandler(enabled = …)`、分頁 `saveState`/`restoreState`、`DisposableEffect`/`produceState` 的 key)要不要收第二批

## 舊否決比對

- 第二批計劃的 PRIOR-ART、型錄〈選擇點表〉說明段「第二批(C-32 起…)」那一段的「不收:」清單、Systems/kotlin規則包 第二批那條 WHY 都有 `remember`↔`rememberSaveable`,理由是「單元測試分不出」。2026-12-01 調研實測:`StateRestorationTester` 在 Robolectric 本機測試裡分得出(`rememberSaveable` 版還原後是輸入的值、`remember` 版回到初值),官方 state-saving 頁也寫「要保存哪些狀態取決於 App 的使用流程」——不是永遠只有一邊對。**翻案**,只收 `rememberSaveable` → `remember` 這個方向;反方向(`remember` → `rememberSaveable`)照舊不收:存不進 Bundle 的型別換了會在儲存時崩潰,壞法本身就是錯的寫法。翻案由編排者依使用者 2026-11-26 起的無人值守授權(「你有簽核權、決策權」)裁,照第三批翻案的做法另寫一行「第五批翻案:…」,原理由保留可查。
- 型錄說明段「不收」有 `SharingStarted.*`(`WhileSubscribed` ↔ `Eagerly`):調研確認「沒有訂閱者時要不要先開始上游」測得出,但多數測試只看值、存活多半是等價雜訊,照舊不收。
- 第三批 C-54(`retry`)排除接收者是 `Result` 的寫法(WorkManager `Result.retry()` 拿掉呼叫會編不過):這批的 `Result.retry()` ↔ `Result.failure()` 是換方法名不是拿掉呼叫,兩批命中的寫法不重疊;完整限定寫法 `ListenableWorker.Result.retry()` 兩批都不收(漏判,〈天花板〉)。
- 母計劃〈不做〉「不收數字常數、字串常數」:這批換的是列舉常數與布林字面值,前例是第三批的 `BufferOverflow.DROP_*`(列舉)與 `replay = 1`(字面值,只限特定具名引數)。
- [[Systems/kotlin規則包]] 否決過「把 Detekt 規則點名的寫法全收」:這份每列有調研實測與要問的業務問題,不是照規則清單收。
- 型錄 STATE-27(文字輸入用 `remember` 不用 `rememberSaveable`)與 DATA-36(Worker 遇到永久錯誤也回 `retry`)是看情境的提示:哪些輸入要存、哪些錯算永久正是業務決定;選擇點在那一行存活時,作者照 STATE-27/DATA-36 判斷後補測試或寫回規格,放行理由不能只寫「不是需求」而不看那兩列。
- `collectAsStateWithLifecycle` → `collectAsState`:官方一律建議用 lifecycle 版,永遠只有一邊對,歸靜態告警(型錄 STATE-5、UI-4),不收。
- 型錄 DATA-22(`OnConflictStrategy.REPLACE` 用在有外鍵 CASCADE 的父表)與 DATA-30(`ExistingWorkPolicy.REPLACE` 打斷進行中的工作)是看情境的提示,不是「永遠只有一邊對」(DATA-30 自己寫「語意:要判斷」);同一行可同時有提示與選擇點,選擇點問的是「這裡要哪一種」,不衝突。

## 用詞

- **論文**、**選擇點表**、**錨點**、**型別前提**、**需補的 import**:同 [[Projects/改動選擇點都要有需求守住_計劃]]〈用詞〉與第三批。
- **具名引數**:`value_argument` 底下有 `=` 記號的引數(`f(saver = s)`);位置引數沒有。
- **doWork 本體**:往上找到的第一個 `function_declaration`(最近的那一層)名稱是 `doWork`;`doWork` 裡另宣告的區域函式不算。`val cb = fun(): Result { … }` 這種匿名函式不是 `function_declaration`,算進 `doWork` 本體(lambda 同理)。
- **調研分級**:2026-12-01 調研把 21 個候選依「真實專案常見度 × AI 會默默選一邊的機率 × 測得出」分成高 7、中 7、低 7 組;這批收高那 7 組。
- **分帳本實驗專案**:使用者私人的 Android 實驗專案(Compose、Room、Navigation 都有),範圍 6 的實測專案之一。**調研實驗專案**:調研用的最小 Android Gradle 專案(私人實驗資料夾 android-choice-evidence-2026-12-01/,能整專案編譯並跑 Robolectric 測試),範圍 6 的實編用它。

## 範圍

1. **型錄**:`skills/kotlin-idioms/checks-catalog.md`〈選擇點表〉新增第五批 16 列,類別一律 API,欄位同前三批;列號照第二批規則在範圍 6 過門檻後才給(從 C-56 起依本節順序,被擋下的不給號、後面的往前補)。各列:
   - `rememberSaveable`:錨點「運算元起始」(命中呼叫名那個識別字)、候選 `remember`、需補的 import `androidx.compose.runtime.remember`、對應決策表 D-13。呼叫要帶尾隨 lambda、而且沒有任何具名引數(`saver =`、`stateSaver =`、`key =`、`inputs =` 都排除:`remember` 沒有這些參數,換了編不過);只帶位置引數的照收(`remember(vararg keys)` 收得下)。
   - `OnConflictStrategy.REPLACE` → `IGNORE`、`IGNORE` → `REPLACE`、`ABORT` → `IGNORE`:錨點「方法名」(命中型別名後那一段)、對應決策表 —。
   - `inclusive` 兩列(`true` → `false`、`false` → `true`):錨點「運算元起始」(命中布林字面值本身);命中位置是①`popUpTo(…) { … }` 大括號裡 `inclusive = 字面值` 的賦值右邊,或②呼叫名是 `popBackStack`、`popUpTo` 的呼叫裡具名引數 `inclusive = 字面值`;其他函式裡同名的 `inclusive` 不收;位置引數 `popBackStack("x", true)` 不收(漏判,〈天花板〉)。對應決策表 D-41(標題就是「起點畫面留不留在返回堆疊」)。
   - `launchSingleTop` 兩列(`true` → `false`、`false` → `true`):錨點「運算元起始」;命中賦值 `launchSingleTop = 字面值` 的右邊。對應決策表 —。
   - `ExistingWorkPolicy.KEEP` → `REPLACE`、`REPLACE` → `KEEP`、`APPEND_OR_REPLACE` → `KEEP`:錨點「方法名」、對應決策表 D-12(防重複送出,例子正是 `enqueueUniqueWork(name, ExistingWorkPolicy.KEEP, req)`)。
   - `ExistingPeriodicWorkPolicy.KEEP` → `UPDATE`、`UPDATE` → `KEEP`、`CANCEL_AND_REENQUEUE` → `UPDATE`:錨點「方法名」、對應決策表 —(D-12 談的是防重複送出,週期工作問的是「排程設定要不要更新」,決策表沒有那一列);不產生已棄用的 `REPLACE`。
   - `Result.retry()` → `failure`、`Result.failure()` → `retry`:錨點「方法名」、只收 doWork 本體裡、接收者是 `Result` 這個識別字的;`failure` 那一列只收不帶引數的呼叫(`retry()` 不收引數,`Result.failure(data)` 換了編不過);對應決策表 D-11。
   - 「為什麼行為不同」欄照第三批寫成要問作者的那句業務問題(〈白話〉),後面接一句行為差異。
   - 說明段同步:「第二批(C-32 起…)」那一段的「不收:」清單拿掉 `remember`↔`rememberSaveable`(Systems/kotlin規則包 第二批 WHY 的同一句一起改),另寫一行「第五批翻案:…」(理由與日期,同第三批翻案的寫法);補「第五批來源與不收理由」一段;〈統計〉選擇點表列數改成實際列數。
2. **規則**:`configs/ast-grep/kotlin-choice/rules-choice/api.yml` 補 16 條(規則 id 等於列號),樣本寫進新檔 `samples/choice-batch5.kt`。形狀(2026-12-01 用 ast-grep 0.51.2 試做實跑,命中結果見〈預期值表〉S5):
   - 列舉常數各列:照 C-51 的 navigation_suffix 寫法,用 inside 限定外層 navigation_expression 第一個子節點是 `OnConflictStrategy`、`ExistingWorkPolicy` 或 `ExistingPeriodicWorkPolicy`;每列一個常數名(`KEEP` 在兩個型別都有,型別名要分開寫)。
   - `inclusive`、`launchSingleTop`:命中 `boolean_literal`,inside 外層 assignment 的 `directly_assignable_expression` 是那個名稱;`inclusive` 的賦值另要求往上(stopBy end)有呼叫名是 `popUpTo` 的 call_expression;具名引數寫法 inside value_argument 名稱是 `inclusive`、而且外層呼叫名是 `popBackStack` 或 `popUpTo`。
   - `rememberSaveable`:命中 call_expression 第一個子節點的識別字,call_suffix 有 annotated_lambda、value_arguments 裡沒有帶 `=` 記號的 value_argument(具名引數用 `has: {regex: '^=$'}` 認匿名記號,實跑確認位置引數不受影響)。
   - `Result` 兩列:navigation_suffix inside navigation_expression 第一個子節點是 `Result`,往上第一個 function_declaration(`inside` 的 stopBy 設成 `{kind: function_declaration}`,停下那一層也算)名稱是 `doWork`(名稱用 `has` 找 `simple_identifier`,不能用 `nthChild: 1`:`override suspend` 這類修飾字會佔掉第一個具名子節點);`failure` 那列另要求外層呼叫的 value_arguments 是空的。
   - 照前三批的判準(Systems/kotlin規則包 雙重否定形狀那條 WHY):規則用到往下找(`has`、`precedes`)或往上超過兩層就外包 `not: {not: …}`;這批 16 條都用到 `has`(列舉常數照 C-51 也是),所以全部外包。
3. **lumos 產壞法**:列舉與方法名換識別字、運算元起始換整個節點都走既有路徑,不改程式。唯一要改的是 `_choice_also`(補 import):它現在用兄弟寫法的套件拼出「原寫法的 import」(`import androidx.compose.runtime.rememberSaveable`)去檔頭找,找不到就不補;而 `rememberSaveable` 真正的 import 在 `androidx.compose.runtime.saveable` 套件,一定找不到,壞法缺 import 編不過(前掃查證)。改法不另立第二個來源(r1 架構對齊席):`_choice_also` 的「檔頭有原寫法 import 才補」只用在兄弟寫法與原寫法同套件的列(前三批全是);檔頭找不到 `import <兄弟寫法套件>.<原寫法名>`(比對前剝掉 ` as 別名`)時,當成兩者可能不同套件,但只在檔頭看得出原寫法是從別的套件 import 進來的時候才補:單獨 import 了別的套件的同名寫法,或有萬用 import(兄弟寫法套件的上層套件不算,例 `kotlinx.coroutines.*` 帶不進 `kotlinx.coroutines.flow`);再判「檔頭還不能用兄弟寫法」——已有 `import <兄弟寫法完整名>`、`import <兄弟寫法套件>.*` 或別名指到同一個完整名時不補,其餘補一行(沿用既有的已有 import 判斷 `_situation_rule_has_import`,拆 import 敘述共用 `_situation_rule_import_path`)。檔頭看不出原寫法的出處(沒有任何 import、預設 import、同套件或寫完整套件名)時照舊不補。原本的字面判法「找不到就當不同套件、還不能用兄弟寫法就補」實作時改掉:它會讓前三批 Flow 列在集合上的 `filter`、`firstOrNull` 等沒有 import 也補 `kotlinx.coroutines.flow` 的 import,第三批「沒有 import → 不補」的測試翻紅、沒有協程依賴的專案編不過(Systems/規格閘 的 WHY);代價見〈天花板〉第 6 條。
4. **check.py 與既有測試**:類別、錨點都用既有的,`CHOICE_TIERS` 不動(API 照舊);〈統計〉列數照實際上線改。既有 `t_choice_samples_batch3` 只看 C-38 到 C-55(實作時確認;不是的話照第三批範圍 4 的做法改成只看自己那批的列號範圍),新測試 `t_choice_samples_batch5` 只看這批的列號範圍。S7 照第三批做法只釘第一版六支樣本檔。改 `scripts/test_lumos.py` 照規定要先簽章(無人值守時依授權代簽)。
5. **文件**:Systems/規格閘(`scripts/lumos` 的家)補一條 WHY:`_choice_also` 在兄弟寫法與原寫法不同套件時改成「還不能用就補」、不另立原寫法套件表的理由,綁 `[test:t_choice_points_batch5_saveable]`。Systems/kotlin規則包:`about_code` 加 `samples/choice-batch5.kt`;補一條 WHY(這批收 Android 框架的業務選擇、翻案 `rememberSaveable` 的理由);雙重否定形狀那條 WHY 的同族清單補這批用到往上超過兩層的列。型錄〈統計〉括號補「第五批加 N 列」與日期。新開一篇 Verification(上線前實測與上線日),掛進 Systems/kotlin規則包 的 `verified_by`。[[Projects/選擇點表第四批常用語法_計劃]] 的「從 C-56 起」改成「接在已上線列號之後」。
6. **上線前實測門檻**:照第二批範圍 7 的量法與門檻(兩個真實 Kotlin 專案,各最近 10 個改到 `.kt` 的非合併提交;改動行有選擇點的比例增加不超過 10 個百分點、每個提交挑壞法不超過 10 秒、驗不了的檔數與壞法超過 30 的提交數不增加、最大檔掃描輸出不超過 16MB),超過時依單獨增量拿掉列;其中一個專案用分帳本實驗專案(Android、Compose、Room 都有)。另做**實編**:把 `samples/choice-batch5.kt` 每一列的壞法套在調研實驗用的 Android 專案(私人實驗資料夾 android-choice-evidence-2026-12-01/,Robolectric 本機測試可跑)編一次,編不過的列不上線或補規則排除;Verification 要寫實編用的 AGP、Kotlin、Compose、Room、Navigation、WorkManager 版本(調研實驗專案在私人資料夾,記版本讓接手的人能照版本另建一個重做)。

## 不做

- 調研分級中、低的 14 組(見 REVISIT);`SharingStarted`、`collectAsState`、`LifecycleStartEffect` ↔ `ResumeEffect`(換了編不過)、退避策略與延遲數字(只能讀設定值)。
- `remember` → `rememberSaveable` 這個方向(見〈舊否決比對〉)。
- 位置引數寫法的 `popBackStack("x", true)`(語法樹分不出第二個位置引數是不是 `inclusive`)。
- 不改一行一個壞法、回報上限、乾節點規則、殺傷力判定、處置鍵與推送前那一道的規則;不加新類別、不加新錨點。

## 實務隱患

- 編不過:`rememberSaveable` → `remember` 要補 import(範圍 3);帶具名引數的由規則排除。`Result.failure(data)` → `retry(data)` 編不過,由規則排除帶引數的。列舉常數同型別互換在新版依賴上編得過;但 `ExistingPeriodicWorkPolicy.UPDATE` 與 `CANCEL_AND_REENQUEUE` 是 WorkManager 2.8.0-alpha03 才加的(官方版本紀錄),WorkManager 2.7 以下的專案,週期工作那三列換成 `UPDATE` 的壞法編不過、落成跑不出結果(RETIRE-IF 的「跑不出結果超過一半」會算到它們);〈天花板〉第 5 條。同名的自訂 `rememberSaveable`、自訂 `Result` 型別(有 `retry`/`failure` 但語意不同)語法樹分不出,落成跑不出結果或放行。
- 等價存活:Room 衝突策略在測試從沒造出重複主鍵時等價;`inclusive` 在 `popUpTo` 目標不在堆疊、或 `popUpTo(0)` 這種清到底的寫法時等價;`launchSingleTop` 在目的地不可能是目前頁時等價;WorkManager 政策在測試沒有排隊中的同名工作時等價;`rememberSaveable` 在值一定被 ViewModel 重新蓋掉、或 state 從沒被寫入時等價。這些存活正是要逼作者補「重複資料」「同名工作還在排」「程序被殺」的測試,其餘靠放行理由「等價」承接,RETIRE-IF 看比例。
- 測試成本:守門測試要 Robolectric(`StateRestorationTester`、Room 記憶體庫、`TestNavHostController`、`WorkManagerTestInitHelper`、`TestListenableWorkerBuilder`);skills/kotlin-idioms/test-templates.md 對得上的範本:T8 WorkManager 只有 `TestListenableWorkerBuilder`(對得上 `Result` 兩列;同名工作政策六列要的 `WorkManagerTestInitHelper` 沒有範本)、T9 Compose UI(`StateRestorationTester`、`TestNavHostController`);Room 記憶體庫在 T6,但那份範本寫跑在模擬器、官方不建議用 Robolectric 跑 Room(調研是在 Robolectric 跑通的,作者照範本會走模擬器、比較慢);作者寫不出守門測試時多半放行「不是需求」,會墊高 RETIRE-IF 的比例。這批不補範本,REVISIT 回頭看。
- 推送負擔:Compose 專案的 `rememberSaveable` 很常見,有選擇點的行會變多;範圍 6 用實測門檻決定每列上不上線。
- 輸出量與時間:`inclusive` 的 `popUpTo` 限定、`Result` 的 `doWork` 限定往上找超過兩層,照判準外包雙重否定;S9 實測合成巢狀輸入的輸出量。
- 併發與交易:已排除:沿用前三批,單人單機依序操作。
- 已排除:金流:只改型錄、規則與樣本,不碰付款或金額計算
- 已排除:對外送出:掃描與殺傷力都在本機跑,不對外送任何資料
- 已排除:不可逆:治理帳照舊逐筆追加,撤列後新推送不再產那一列的壞法,已記的處置照第一版以行為單位續用
- 守衛面:不排除——新列會改推送前選擇點那一道挑出的壞法,所以走設計審;S7 守住第一版六支樣本檔挑選結果不變;型錄、規則、樣本任一項半套會讓整張表判壞、所有 Kotlin 推送被擋,〈回退〉要一次做齊並先跑 check.py。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 一對一機械壞法、在語法樹上產生、編不過的事前擋 | 論文 2.2、表 1、3.2.1 | https://arxiv.org/pdf/2102.11378 |
| API 兄弟寫法寫成改寫表 | MutApi | https://sqlab-sustech.github.io/files/paper/ICSE2019-mutapi.pdf |
| Android 專屬變異算子多是故障注入 | MDroid+ | https://arxiv.org/abs/1801.06267 |
| 要保存哪些畫面狀態取決於使用流程;`rememberSaveable` 撐過程序被殺 | Android 官方 Save UI state in Compose | https://developer.android.com/develop/ui/compose/state-saving |
| 用 `StateRestorationTester` 測還原 | Android 官方 Compose testing common patterns | https://developer.android.com/develop/ui/compose/testing/common-patterns |
| Room 主鍵衝突的三種策略 | Room OnConflictStrategy API 文件 | https://developer.android.com/reference/kotlin/androidx/room/OnConflictStrategy |
| `popUpTo` 的 `inclusive`、`launchSingleTop` | Android 官方 Navigation back stack | https://developer.android.com/guide/navigation/backstack |
| `UPDATE`、`CANCEL_AND_REENQUEUE` 在 2.8.0-alpha03 加入 | WorkManager 官方版本紀錄 | https://developer.android.com/jetpack/androidx/releases/work |
| 同名工作政策 | WorkManager ExistingWorkPolicy、ExistingPeriodicWorkPolicy API 文件 | https://developer.android.com/reference/kotlin/androidx/work/ExistingWorkPolicy 、https://developer.android.com/reference/kotlin/androidx/work/ExistingPeriodicWorkPolicy |
| Worker 回傳 retry 與 failure | WorkManager ListenableWorker.Result API 文件 | https://developer.android.com/reference/kotlin/androidx/work/ListenableWorker.Result |
| 具名引數用 `=` 匿名記號認;關係規則 inside 與 stopBy | ast-grep 規則文件;本機 0.51.2 實跑 | https://ast-grep.github.io/guide/rule-config/relational-rule.html |
| 兩種寫法都編得過、測試分得出 | 調研在 Robolectric 本機測試實跑 14 組 | 實測 2026-12-01:14 組各寫兩到三種寫法的 Robolectric 斷言、共 30 支全綠(證據存使用者私人實驗資料夾 android-choice-evidence-2026-12-01/) |
| 收這批 | 使用者方向 | 使用者 2026-12-01:「查世界，Android有什麼需要收錄的選擇點，就加進去」 |

## 驗收條款

測試做法同前三批:S1–S4 測 lumos 這一側,規則文字寫在測試裡、跟合成的型錄列一起放進暫存目錄;規則本身該不該命中由 S5 讀真規則與真樣本核對;要 ast-grep 的測試在本機沒裝時用 `_SrcOnly` 標成跳過,不准空 return。

- [S1] 當改動行有不帶具名引數、帶尾隨 lambda 的 `rememberSaveable { … }` 或 `rememberSaveable(k) { … }`,choice-points 應 挑出 `remember`,檔頭單獨或萬用 import `androidx.compose.runtime.saveable` 的 `rememberSaveable` 而沒有 import `remember` 時 應 補 `import androidx.compose.runtime.remember`,已有那行或用 `androidx.compose.runtime.*` 時 應 不補,檔頭沒有任何 import(看不出原寫法從別套件 import 進來)時 應 不補 [test:t_choice_points_batch5_saveable]
- [S2] 當改動行有 `OnConflictStrategy.REPLACE`、`OnConflictStrategy.IGNORE`、`OnConflictStrategy.ABORT`、`ExistingWorkPolicy.KEEP`、`ExistingWorkPolicy.REPLACE`、`ExistingWorkPolicy.APPEND_OR_REPLACE`、`ExistingPeriodicWorkPolicy.KEEP`、`ExistingPeriodicWorkPolicy.UPDATE`、`ExistingPeriodicWorkPolicy.CANCEL_AND_REENQUEUE`,choice-points 應 照方法名錨點分別換成 `IGNORE`、`REPLACE`、`IGNORE`、`REPLACE`、`KEEP`、`KEEP`、`UPDATE`、`KEEP`、`UPDATE` [test:t_choice_points_batch5_enums]
- [S3] 當改動行有 `popUpTo(…) { inclusive = true }`、`popBackStack(r, inclusive = false)`、`launchSingleTop = true`,choice-points 應 把那個布林字面值換成相反值 [test:t_choice_points_batch5_bools]
- [S4] 當改動行在 `doWork` 本體裡有 `return Result.retry()` 或不帶引數的 `return Result.failure()`,choice-points 應 照方法名錨點換成 `failure`、`retry` [test:t_choice_points_batch5_result]
- [S5] 當第五批樣本檔跑過選擇點樣本核對,表裡還在的每條第五批規則 應 命中該命中的、不命中不該命中的(表裡已沒有的列號跳過、樣本檔不存在時整個跳過,撤列不會讓它紅;這批的列號照前幾批用固定常數(C-56 到 C-71,跟表取交集);整份樣本掃描失敗(`<choice-samples>` 那類問題)照樣算紅,不因篩列號被濾掉);命中與不命中的清單照〈預期值表〉S5 各列 [test:t_choice_samples_batch5]
- [S6] 當型錄加入第五批列,check.py 應 認得(類別 API、錨點方法名與運算元起始),〈統計〉列數 應 等於表裡實際列數;表裡還有 `rememberSaveable` 那一列時,「第二批(C-32 起」開頭那一段的「不收:」清單 應 不再列 `remember`↔`rememberSaveable`,而且 應 有一行以「第五批翻案:」開頭(撤掉那一列後這一項跳過,〈回退〉第 1 項) [test:t_choice_table_batch5]
- [S7] 當第五批列加入後,第一版六支樣本檔裡的行 應 挑出跟加入前相同的壞法(加入前的結果在實作第一步先跑一次、釘成測試裡的常數) [test:t_choice_points_batch5_stable]
- [S8] 當第五批規則在兩個真實 Kotlin 專案最近 10 個改到 `.kt` 的提交上跑過,照第二批範圍 7 的門檻 應 全部通過,超過時依單獨增量拿掉列 [manual:照範圍 6 在兩個真實專案各量加入前後,數字、每列命中次數與拿掉的列寫進 Verification]
- [S9] 當用到往上超過兩層的第五批規則掃合成輸入(`popUpTo` 巢狀 200 層每層一個 `inclusive = true`、`doWork` 裡 500 行 `if (c == i) return Result.retry()`;測試直接呼叫 ast-grep),ast-grep 輸出 應 各不超過 1MB,命中 應 跟同一條規則不包雙重否定時相同 [test:t_choice_batch5_rule_output]
- [S10] 當第五批規則用到往下找(`has`、`precedes`)或往上超過兩層,`rule:` 頂層 應 是 `not: {not: …}`;規則檔裡沒有第五批規則時整段跳過 [test:t_choice_rule_shape_batch5]
- [S12] 當第五批某列在型錄裡、`samples/choice-batch5.kt` 卻缺它的命中標記,`t_choice_samples_batch3` 應 不紅(它只看 C-38 到 C-55) [test:t_choice_samples_batch3]
- [S11] 當 `samples/choice-batch5.kt` 每一列的壞法套在調研用的 Android 專案上編譯,每一列 應 編得過,編不過的那一列不上線或補規則排除 [manual:範圍 6 的實編,結果寫進 Verification]

## 預期值表

S5 的命中結果是 2026-12-01 用 ast-grep 0.51.2 對試做規則實跑的(試做規則與樣本在會談暫存區,實作時照範圍 2 寫進真規則檔再跑一次);各列行為差異由調研在 Robolectric 實跑(私人實驗資料夾的證據)。

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | `var a by rememberSaveable { mutableStateOf("") }` | `var a by remember { mutableStateOf("") }` | 官方 state-saving;試做規則命中 |
| S1 | `var b by rememberSaveable(k1) { mutableStateOf(0) }` | `var b by remember(k1) { mutableStateOf(0) }` | `remember(vararg keys)`;試做規則命中 |
| S1 | 檔頭只有 `import androidx.compose.runtime.saveable.rememberSaveable` | 補 `import androidx.compose.runtime.remember` | 範圍 3 補 import(兩者不同套件) |
| S1 | 檔頭只有 `import androidx.compose.runtime.saveable.*` | 補 `import androidx.compose.runtime.remember` | 範圍 3 原寫法萬用 import |
| S1 | 檔頭同時有 `import androidx.compose.runtime.saveable.rememberSaveable` 與 `import androidx.compose.runtime.*` | 不補 import | 範圍 3 兄弟寫法已可用 |
| S1 | 檔頭同時有 `import androidx.compose.runtime.saveable.rememberSaveable` 與 `import androidx.compose.runtime.remember` | 不補 import | 範圍 3 已有兄弟寫法 import |
| S1 | 檔頭沒有任何 import | 不補 import | 範圍 3 看不出原寫法從別套件 import 進來 |
| S1 | Flow 列(`filter` → `filterNot`)檔頭只有上層套件萬用 import `kotlinx.coroutines.*` | 不補 import | 範圍 3 上層套件的萬用 import 不算;前三批這一列行為不變(無關萬用 import 時會多補,見天花板第 6 條) |
| S2 | `@Insert(onConflict = OnConflictStrategy.REPLACE)` | `OnConflictStrategy.IGNORE` | Room API 文件;試做命中 |
| S2 | `@Update(onConflict = OnConflictStrategy.ABORT)` | `OnConflictStrategy.IGNORE` | Room API 文件;試做命中 |
| S2 | `ExistingWorkPolicy.APPEND_OR_REPLACE` | `ExistingWorkPolicy.KEEP` | WorkManager API 文件;試做命中 |
| S2 | `ExistingPeriodicWorkPolicy.CANCEL_AND_REENQUEUE` | `ExistingPeriodicWorkPolicy.UPDATE` | WorkManager API 文件;試做命中 |
| S3 | `n.navigate("home") { popUpTo("login") { inclusive = true } }` | `inclusive = false` | 官方 back stack;試做命中 |
| S3 | `n.popBackStack("login", inclusive = true)` | `inclusive = false` | 官方 back stack;試做命中 |
| S3 | `n.navigate("d") { launchSingleTop = false }` | `launchSingleTop = true` | 官方 back stack;試做命中 |
| S4 | `doWork` 裡 `if (x) return Result.retry()` | `Result.failure()` | ListenableWorker.Result;試做命中 |
| S4 | `doWork` 裡 `if (y) return Result.failure()` | `Result.retry()` | ListenableWorker.Result;試做命中 |
| S5 | `rememberSaveable(saver = S) { … }`、`rememberSaveable(stateSaver = T) { … }`、`rememberSaveable(key = "x") { … }`、`rememberSaveable(inputs = arrayOf(1)) { … }` | 不命中 | 範圍 1 具名引數排除;試做不命中 |
| S5 | `var g by remember { mutableStateOf("") }` | 不命中 | 只收 `rememberSaveable` 方向 |
| S5 | `@Insert(onConflict = Other.REPLACE)` | 不命中 | 型別名限定;試做不命中 |
| S5 | `val inclusive = true`、`other { inclusive = true }` | 不命中 | `inclusive` 限定在 `popUpTo` 裡;試做不命中 |
| S5 | `n.popBackStack("login", true)` | 不命中 | 位置引數不收(〈不做〉) |
| S5 | `doWork` 裡 `Result.failure(data)` | 不命中 | `retry()` 不收引數;實作時規則補空引數限定 |
| S5 | `doWork` 以外的 `fun k() = Result.failure()`(不帶引數) | 不命中 | doWork 本體限定(帶引數的會被空引數限定先排掉,分不出) |
| S5 | `doWork` 裡的區域函式 `fun helper(): Result { return Result.failure() }` | 不命中 | 〈用詞〉doWork 本體只看最近一層 |
| S5 | `doWork` 以外的 `fun r() = Result.retry()` | 不命中 | doWork 本體限定(retry 那一列) |
| S5 | `ExistingWorkPolicy.UPDATE`(不存在的組合)、`ExistingPeriodicWorkPolicy.APPEND_OR_REPLACE` | 都不命中;`ExistingWorkPolicy.KEEP` 只命中 KEEP → REPLACE 那一列、不命中週期工作的 KEEP → UPDATE | 型別名分開寫 |
| S5 | `val launchSingleTop = true` | 不命中 | 只收賦值右邊 |
| S5 | 近似名稱:`rememberSaveableX { … }`、`MyOnConflictStrategy.REPLACE`、`OnConflictStrategy.REPLACE_X`、`inclusiveX = true`、`popUpToX(…)`、`launchSingleTopX = true`、`MyExistingWorkPolicy.KEEP`、`MyExistingPeriodicWorkPolicy.KEEP`、`MyResult.retry()`、`fun doWorkHelper(): Result = Result.retry()` | 都不命中 | 名稱錨定 `^…$`(代碼審 r2 樣本補行) |
| S5 | `rememberSaveable(k1 == 0) { … }`(引數裡有 `==`) | 命中 C-56 | 具名引數只認單獨的 `=` 記號 |
| S6 | 加入第五批後的型錄(表裡有 `rememberSaveable` 那列) | check.py 0 錯、第二批那段「不收:」清單沒有 `rememberSaveable`、有「第五批翻案:」那行 | 範圍 1 說明段同步 |
| S7 | 第一版六支樣本檔(`choice.kt`、`arid.kt`、`chain.kt`、`error.kt`、`multibyte.kt`、`nested.kt`) | 挑出的壞法跟加入前逐行相同 | 第二、三批 S7 做法 |
| S8 | 兩個真實 Kotlin 專案(其一是分帳本實驗專案)各最近 10 個改到 `.kt` 的提交 | 有選擇點的行比例增加不超過 10 個百分點、每提交挑壞法不超過 10 秒 | 第二批範圍 7 門檻 |
| S9 | `popUpTo` 巢狀 200 層、`doWork` 裡 500 行 `return Result.retry()` | 輸出各不超過 1MB,命中跟不包雙重否定時相同 | Systems/kotlin規則包 雙重否定形狀 WHY |
| S10 | 這批 16 條規則(都用到 `has`) | `rule:` 頂層都是 `not: {not: …}` | 雙重否定形狀 WHY 的判準 |
| S11 | `samples/choice-batch5.kt` 每列壞法套進調研用的 Android 專案(WorkManager 2.8 以上) | 全部編得過 | 第二批範圍 7 實編;調研實測 |
| S12 | 型錄有第五批列、`choice-batch5.kt` 缺一個命中標記 | `t_choice_samples_batch3` 照綠 | 第三批 S10 同做法 |

## 回退

1. 單列撤掉:照第二批〈回退〉第 1 項(拿掉型錄列、規則、樣本標記,列號加進 `已撤列號:`,撤之前抄「依列號」數字進 Verification,推之前跑 check.py)。撤 `rememberSaveable` 那列時,第二批那段的「不收:」清單加回 `remember`↔`rememberSaveable`、翻案那一行改成撤回的理由與日期。
2. 整批撤掉:第 1 項對每一列各做一次,刪掉 `samples/choice-batch5.kt`,把這份計劃改過的文件逐一改回或補一句「第五批已撤」(型錄說明段與〈統計〉、Systems/kotlin規則包 的 `about_code` 與 WHY 行、第四批計劃的列號那句)。
3. 已記的處置照第一版以 (檔, 行指紋) 為單位續用;撤列時從治理帳篩 `row` 等於被撤列號的放行與殺掉事件,列進撤列提交的說明(同第三批〈回退〉第 3 項)。

## 天花板

1. 只收調研實測過、有官方出處的 7 組;中、低級候選與沒查到的 Android 決定照樣不管。
2. 語法樹沒有型別:同名自訂函式或型別分不出;以下寫法漏判(不產壞法、不留痕):位置引數的 `inclusive`(含型別安全導覽 `popBackStack<Login>(true)`,它的第一個位置引數其實就是 `inclusive`,REVISIT 看要不要收)、`this.inclusive = …`、`this.launchSingleTop = …`、完整套件名 `androidx.room.OnConflictStrategy.REPLACE`、import 別名、直接 import 列舉項後的裸 `KEEP`、`.` 與常數名之間夾註解(型別名與 `.` 之間夾註解照樣命中)、完整限定的 `ListenableWorker.Result.retry()`、非協程 `ListenableWorker.startWork()` 與 `RxWorker.createWork()` 裡的 `Result.retry()`、完整套件名的 `androidx.compose.runtime.saveable.rememberSaveable { … }`、`this.rememberSaveable { … }`、括號包住的字面值 `launchSingleTop = (true)`、接收者不是 `this` 的 `builder.launchSingleTop = true`。這份清單是舉例:規則認的是呼叫的「第一個識別字」或賦值「左邊整段字串」,同型的寫法(賦值左邊或型別名前面加接收者、完整套件名、包括號、改別名、反引號識別字)一律漏判;呼叫名前面加接收者的不算(`x.popUpTo(…)`、`n?.popBackStack(…)` 照樣命中)。
3. 「哪一邊對看需求」是調研依官方文件判的,沒有頻率統計;放行理由「不是需求」的比例由 RETIRE-IF 看。
4. 處置以「行」為單位(第一版取捨)。
5. 週期工作三列換出的 `UPDATE` 要 WorkManager 2.8.0-alpha03 以上;更舊的專案落成跑不出結果。
6. `_choice_also` 判「原寫法是從別的套件 import 進來」靠檔頭:單獨 import 別套件的同名寫法,或萬用 import(兄弟寫法套件的上層套件不算;兄弟寫法套件本身的萬用 import 算進來,但下一步判兄弟寫法已可用、不補);沒有型別資訊,檔頭有無關的萬用 import(例 `import java.util.*`)時,集合的同名寫法也會被補兄弟寫法的 import(實作時改字面判法而來的取捨,字面判法會讓前三批 Flow 列在沒用協程的專案亂補 import,見 Systems/規格閘 的 WHY)。
7. 兄弟寫法用別名 import(例 `import androidx.compose.runtime.remember as rem`)時,`_situation_rule_has_import` 把別名當成已有同名、不補,但 Kotlin 用別名 import 後原名 `remember` 不能用,壞法編不過、落成跑不出結果;罕見,不改共用判斷(情境題也用它;Kotlin 官方 Packages and imports https://kotlinlang.org/docs/packages.html )。
8. 單行極長的檔(數千個命中擠在同一行,例如壓縮過或產生的程式碼)ast-grep 每筆命中都附整行原文,輸出隨行長平方成長;這是既有規則就有的問題,這批多了 `true`/`false`、`Result.` 這類常見觸發詞,遇到時落成那支檔驗不了(輸出上限照舊)。
