---
type: project
status: doing
created: 2026-11-23
updated: 2026-12-25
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
  - "[[Projects/選擇點對應需求路線_計劃]]"
decisions:
  - content: 這批提前做,排在到期回頭條件清理後續那五段之後;照完整的設計審與代碼審走
    id: d1
    context: 真專案收款段漏寫回金額會收錯錢,現有的選擇點表挑不到
    why_chosen: 使用者原話「提前」;「刪掉賦值」那一列正好會挑到這種錯
    decided: 2026-12-22
    valid: true
---
# 選擇點表第四批常用語法_計劃

## 白話

選擇點表([[Projects/改動選擇點都要有需求守住_計劃]])每列是「一個語法節點換成兄弟寫法」的機械壞法:換了測試還綠,就表示沒有測試守住那個選擇,推送前要作者補測試、寫回規格或寫理由放行。前三批收了運算子、集合與 Flow 兄弟寫法、空值處理、Compose 副作用、協程與業務情境寫法。這是路線總圖 [[Projects/選擇點對應需求路線_計劃]] 的第 4 步:補「常用語法」——2026-11-23 調研裡別的變異工具有、我們表裡沒有、價值列為高的六類。

這一批收(候選 20 列,範圍 7 的實測門檻過了才給號,接在已上線列號之後):
- **回傳值換成預設值**(新類別 RET,6 列):函式宣告了回傳型別 `Boolean`、`Int`/`Long`、`List<…>`、`Set<…>`、`Map<…>`、可空型別時,回傳的那個運算式換成 `true`/`false`、`0`、`emptyList()`、`emptySet()`、`emptyMap()`、`null`。問:「這個函式算出來的結果,有哪條需求在檢查?」
- **刪掉跳出**(SBR,2 列):`break`、`continue`、不帶值的 `return`/`return@標籤`,以及「沒有 else 的 if」裡的提早 `return 值`。問:「遇到這個條件時,要不要就此停下或跳過?」
- **範圍邊界**(ROR,3 列):`..` → `..<`、`..<` → `..`、`until` → `..`。問:「上限那個值本身算不算在內?」
- **屬於/不屬於**(ROR,3 列):`a in b` ↔ `a !in b`,`when` 分支的 `in …` → `!in …`。問:「條件是『在裡面』還是『不在裡面』?」
- **刪掉賦值**(SBR,1 列):陳述層級的 `x = …`、`a.b = …`、`x += …`(例 `_state.value = …`)。問:「這一步要不要更新這個狀態?」
- **反向保留與漏一個鏈式呼叫**(API,5 列):`takeIf` ↔ `takeUnless`;拿掉 `.trim()`、`.distinct()`、`.sorted()`。問:「條件成立時留下還是丟掉?」「前後空白算不算有效輸入?」「重複的要不要合併?」「順序有沒有要求?」

不收:`is` ↔ `!is`(換了會打斷智慧轉型而編不過)、拿掉 `.take(n)`(Flow 上會掛住)等,理由見〈不做〉。

## 為什麼

2026-12-22 真專案的例子([[Verification/選擇點在收款金額段的真專案試跑]]):收款段把扣完津貼的金額寫回付款資料,那一行刪掉會收錯錢;當時沒有測試守、選擇點也沒提到。「刪掉賦值」這一列會挑到它。同一段的兩個金額引數對調也沒被挑到,那一類這批照舊不收,要不要補看第四批上線後的數字。

使用者 2026-11-23:選擇點變異的主要價值是把「規格沒寫、AI 寫程式時自己默默做的細規則決定」機械地翻出來交人拍板(原話見路線總圖〈白話〉:「這個功能的價值,是在抓出這種AI自己做決定,人也沒想到的隱患」);這六類是日常程式裡最常藏著這種決定的寫法(上限算不算、空的時候回什麼、要不要提早離開、要不要去重排序)。

PRIOR-ART: 同前三批的論文〈Practical Mutation Testing at Scale〉https://arxiv.org/pdf/2102.11378 (2.2 在語法樹上產生、表 1 的 ROR 與 SBR、3.1 乾節點、3.2.1 編不過的壞法事前擋;SBR 原本就是刪陳述,這批把刪的對象從呼叫擴到跳出與賦值)。各類的來源(2026-11-23 調研,全文在使用者的私人實驗 repo `research-choice-point-feasibility.md`):回傳值替換是 PIT 預設壞法 https://pitest.org/quickstart/mutators/ ;刪 return/break/continue 與漏一個鏈式呼叫是 Just 2014 列為「要更強的壞法才對得上的真 bug」(刪 return/break 12 個、漏一個鏈式呼叫 4 個)https://cs.ubc.ca/~rtholmes/papers/fse_2014_just.pdf ;刪欄位賦值、刪鏈式呼叫、刪 distinct/sorted/limit 是 Arcmutate 的擴充壞法 https://docs.arcmutate.com/docs/extended-operators ;範圍邊界對應 Defects4J 好修的 bug 裡差 1 占 13.7%、比較運算子錯 11.7%(未逐字)https://arxiv.org/pdf/2402.14471 ;反向判斷是 UOI 延伸。語意出處:Kotlin 官方 Ranges and progressions(`..`、`..<`、`until`)https://kotlinlang.org/docs/ranges.html ;`..<` 是 Kotlin 1.9 起穩定的 `rangeUntil` 運算子 https://kotlinlang.org/docs/whatsnew19.html ;`takeIf`/`takeUnless` https://kotlinlang.org/docs/scope-functions.html ;智慧轉型 https://kotlinlang.org/docs/typecasts.html 。ast-grep 實跑(本機 0.51.2,2026-11-23,試做規則與樣本另存在使用者私人實驗資料夾 plan-trace-samples/,結果寫進〈預期值表〉):`$A in $B` 用預設比對會同時命中 `!in`,要用 `strictness: cst` 才分得開;`..` 與 `..<` 都是 range_expression、記號不同,樣式分得開;`until` 是 infix_expression 中間夾識別字。不採:`is` ↔ `!is`(智慧轉型,見〈不做〉);拿掉 `.take(n)`(型錄「不收」清單已列 `take`/`takeLast`,Flow 上拿掉會掛住);同型別引數對調(沒有型別資訊難做,調研列中);刪 `when` 分支(母計劃〈不做〉列不收,要翻案另開)。
RETIRE-IF: 同第二、三批:上線日起滿兩個月,讀 `gov --stats` 選擇點段的「依列號」數字:第四批任一列放行至少 5 筆、其中理由是「等價」或「不是需求」的超過八成(「不適用」算分母不算分子),或那一列至少 5 個壞法、其中跑不出結果超過一半(「基準不綠沒跑」不算),就把那一列撤掉(〈回退〉第 1 項)。RET 六列另看:被殺掉的壞法裡,八成以上是由 `gov --stats`「單一測試殺掉 3 支以上不同檔」點名的測試殺掉的(只在測呼叫有沒有發生、沒在驗結果),就撤掉那幾列。這個比例工具不印,到期時人從治理帳算:取 RET 列、判成殺掉的那幾筆,數 `killing_test` 在點名名單裡的占幾成。
REVISIT:2027-03-31 第四批上線滿兩個月(2026-12-22 重排:還沒開工,先照 2027 年 1 月底上線估,上線日在合併時補進 Verification),讀第四批各列的殺掉率、跑不出結果比例與放行理由,決定留哪幾列;同時看 J-BARE-IF 那列 `Unit` 換法在真實專案的編不過比例
REVISIT:2027-03-31 看 RET 六列與路線總圖第 1 步(覆蓋率)的關係:沒被任何條款跑到的函式,RET 壞法必定存活,第 1 步上線後改成先看覆蓋、沒跑到的不再產 RET 壞法

## 舊否決比對

- 母計劃〈範圍〉SBR「只刪呼叫陳述」:這份把 SBR 擴到跳出陳述與賦值陳述(論文表 1 的 SBR 是刪陳述,沒限呼叫;母計劃當時只收呼叫是第一版的範圍),不翻母計劃的 A.1.12 不刪清單,另加跳出自己的排除(範圍 2)。
- 型錄〈選擇點表〉說明段「不收」清單有 `take`/`takeLast`:那是兄弟互換;這份的「拿掉 `.take(n)`」也照不收(Flow 上會掛住),一致。
- 母計劃〈不做〉「不收數字常數、字串常數、`when` 分支刪除」:RET 換的是回傳的整個運算式、換成型別預設值,不是改數字常數;`when` 分支刪除照舊不收。
- 第二批〈不做〉「回傳型別不同的互換」:這份每一列換完型別不變(RET 換成同型別的預設值;範圍邊界在整數、字元上型別不變,其他型別見〈實務隱患〉)。
- 母計劃〈不做〉「不讓 AI 自動判等價」:照舊;RET 的等價(函式本來就回 0)靠規則排除字面值與人放行。
- [[Systems/kotlin規則包]] 否決過「把 Detekt 規則點名的寫法全收」:這份每列有調研來源與要問的業務問題,不是照規則清單收。

## 用詞

- **論文**、**選擇點表**、**乾節點規則**、**錨點**、**型別前提**:同 [[Projects/改動選擇點都要有需求守住_計劃]]〈用詞〉。
- **宣告的回傳型別**:`function_declaration` 底下、在 `function_value_parameters` 之後(不是接收者型別 `fun String.f()` 那個)的 `user_type` 或 `nullable_type`;沒寫回傳型別、寫成型別別名的,不命中。
- **回傳的運算式**:`return 運算式`(不帶標籤)那個運算式,或運算式本體 `fun f(): T = 運算式` 那個運算式;往外找最近一層 `function_declaration` 或匿名函式 `fun() { }`,停在匿名函式時不算(那是匿名函式的回傳)。
- **早退 if**:沒有 `else`、當陳述用(父節點是陳述清單)、條件裡沒有 `null` 字面值、沒有 `!` 開頭的記號(含 `!is`、`!=`、`!in`、前綴 `!`)、沒有 `isNullOrEmpty`/`isNullOrBlank` 的 `if`。條件有這些時,本體裡的跳出拿掉會讓後面的智慧轉型斷掉、編不過,所以排除(寧可漏)。
- **跳出陳述**:`jump_expression` 的 `break`、`continue`、`return`、`return@標籤`、`return 值`。

## 範圍

1. **型錄**:`skills/kotlin-idioms/checks-catalog.md`〈選擇點表〉新增第四批列,欄位同前三批;類別多一種 `RET`;錨點不新增(用既有的運算元起始、陳述起始、方法名)。列號照第二批規則在範圍 7 過門檻後才給(第五批先上線、用到 C-71,這批從 C-72 起依本節順序,被擋下的不給號、後面的往前補)。各列(型別前提一律(無),排除寫在規則;需補的 import 一律(無);對應決策表一律 —,決策表沒有談這幾種的列):
   - RET-1 回傳 `Boolean`:錨點運算元起始、候選 `true`、`false`;回傳的運算式本身是 `true`/`false` 字面值的不收。
   - RET-2 回傳 `Int` 或 `Long`:候選 `0`;運算式本身是 `0`、`0L` 的不收。
   - RET-3 回傳 `List<…>`:候選 `emptyList()`;運算式本身是 `emptyList()`、`listOf()` 的不收。
   - RET-4 回傳 `Set<…>`:候選 `emptySet()`;本身是 `emptySet()`、`setOf()` 的不收。
   - RET-5 回傳 `Map<…>`:候選 `emptyMap()`;本身是 `emptyMap()`、`mapOf()` 的不收。
   - RET-6 回傳可空型別:候選 `null`;本身是 `null` 的不收。
   - SBR 跳出(大括號):錨點陳述起始、候選(刪掉);命中範圍 2 第 2 條。
   - SBR 跳出(不帶大括號):錨點陳述起始、候選 `Unit`(`if (n > 100) return 100` → `if (n > 100) Unit`;不帶大括號的本體刪掉會剩下沒有本體的 if,編不過);命中範圍 2 第 3 條。
   - SBR 賦值:錨點陳述起始、候選(刪掉)。
   - ROR `$A..$B`:錨點運算元起始、候選 `$A..<$B`(整個節點重組,照通用路徑在不安全的位置加括號);任一運算元是浮點字面值的不收。
   - ROR `$A..<$B`:候選 `$A..$B`。
   - ROR `$A until $B`:候選 `$A..$B`。
   - ROR `$A in $B`:錨點運算元起始、候選 `$A !in $B`。
   - ROR `$A !in $B`:候選 `$A in $B`。
   - ROR `when` 分支 `in …`:錨點運算元起始、候選 `!$X`(在分支開頭插 `!`,通用路徑既有的樣板)。
   - API `takeIf`、`takeUnless`:錨點方法名、候選互換。
   - API `.trim()`、`.distinct()`、`.sorted()`:錨點方法名、候選(拿掉呼叫)(同 C-31,只刪 `.方法名()` 加空括號;帶引數或 lambda 的 `trim { }` 不收)。
   - 「為什麼行為不同」欄照第三批寫成要問作者的那句業務問題(〈白話〉各類的「問」),後面接一句行為差異。
   - 說明段同步:類別清單補 `RET`(論文表 1 沒有這一類,出處寫 PIT 預設壞法);補「第四批來源與不收理由」一段;〈統計〉列數改成實際上線列數。
2. **規則**(ast-grep 0.51.2 實跑過的形狀;實作時規則 id 等於列號,樣本寫進新檔 `samples/choice-batch4.kt`):
   - RET 六列放新規則檔 `rules-choice/ret.yml`:命中「回傳的運算式」節點本身(〈用詞〉),節點種類用一份列舉(call_expression、simple_identifier、navigation_expression、各種二元與前綴運算式、check_expression、elvis_expression、if_expression、when_expression、parenthesized_expression、integer_literal、long_literal、string_literal、as_expression、indexing_expression、infix_expression、range_expression、try_expression、this_expression;ast-grep 規則一定要能推出節點種類,單寫 `pattern: $E` 會被拒),排除 label、字面值(各列自己的那個預設值);父節點分兩種:開頭是 `return` 而且後面不是 `@` 的 `jump_expression`(`return@標籤 值` 與 `throw` 不收),或運算式本體的 `function_body`(`fun f(): T = 運算式` 沒有 `jump_expression`);再往上找最近的 `function_declaration`(stopBy 是 function_declaration 或 anonymous_function)並看宣告的回傳型別——往上超過兩層,照 [[Systems/kotlin規則包]] 雙重否定形狀的判準外包 `not: {not: …}`。實測:一個函式裡 500 個 `if (c == i) return c + i`、回傳 `Int`,正面寫輸出 17.5MB、雙重否定 244KB,命中都是 501 處。
   - SBR 跳出(大括號)放 `sbr.yml`:`jump_expression` 在陳述清單裡,而且①不帶值的跳出——`continue` 與不帶值的 `return`/`return@標籤` 是函式本體、lambda 或迴圈本體的最後一個陳述時不收(拿掉等價);在 if 本體大括號裡時那個 if 要是早退 if;或②`return 值` 而且在早退 if 本體大括號裡(帶值的 return 只收這種:早退 if 沒有 else,原本就走得到 if 後面,拿掉不會讓函式少一條回傳路徑而編不過)。外包雙重否定:實測一個函式裡 1000 個 `if (c > i) { n = i; return … }`,正面寫輸出 101MB(超過 64MB 讀取上限)、雙重否定 516KB,命中都是 1000 處。
   - SBR 跳出(不帶大括號):`jump_expression` 是早退 if 的 `control_structure_body` 的直接子節點;外包雙重否定(實測 1000 行 `if (c > i) return i`:正面 59MB、雙重否定 480KB)。
   - SBR 賦值:`assignment` 的父節點是陳述清單(不帶大括號的 `if (c) x = 0` 不收)、不在 `init { }` 與次建構子裡(那裡可能是 `val` 的初始化,刪了編不過);「父節點是陳述清單」照 C-18 寫成「不在非陳述清單裡」的雙重否定(實測巢狀 300 層:正面 41.6MB、雙重否定 240KB)。
   - ROR 範圍與屬於:放 `ror.yml`,用 `pattern: {context: …, strictness: cst}`(預設的 smart 比對略過目標裡的匿名記號,`$A in $B` 會連 `3 !in xs` 一起命中;cst 才分得開,實跑確認);`$A..$B` 另加 `not: {has: {kind: real_literal}}`;`when` 分支用 `kind: range_test` 而且沒有 `!` 子記號(`has: {regex: '^!$'}` 認得到匿名記號,實跑確認)。這幾條不用關聯規則往上找,不包雙重否定。
   - API 五列放 `api.yml`:照 C-31 的 `navigation_suffix` 形狀(regex `^(\?\.|\.)\s*名稱$`,含 `?.`),拿掉呼叫的三列另限後面接空括號的呼叫。`takeIf`、`takeUnless` 只往上兩層,照第一版正面寫;拿掉呼叫的三列要往下找空括號,照 [[Systems/kotlin規則包]] 的判準外包雙重否定(2026-12-25 實測巢狀 200 層:正面約 2MB、雙重否定約 0.1MB)。
3. **lumos 產壞法**:不改程式。實跑讀過的編法(choice-points 的 `_choice_edits` 通用路徑):`true`、`0`、`emptyList()`、`null`、`Unit` 換掉整個節點;`$A..<$B`、`$A !in $B` 用後設變數重組整個節點(樣板 `$A !in $B` 中間有空白,但運算元起始錨點的 `op` 是 None,不會走「只換運算子記號」那條);`!$X` 在節點開頭插 `!`;(刪掉)刪整個節點;方法名兩種照第一版。實作第一步先用 choice-points 對 `samples/choice-batch4.kt` 跑一次,逐列確認組出來的新行跟〈預期值表〉一樣;有一列對不上才改程式,改的那一處另寫條款。
4. **check.py 與既有測試**:`CHOICE_CATEGORIES` 尾端加 `RET`,`CHOICE_TIERS` 同時加 `"RET": 2`(第 2 級,見 [[Projects/選擇點挑法易混淆寫法優先_計劃]]),`CHOICE_KILL_HINTS` 同時加 `RET` 一句「斷言回傳的內容,輸入要讓正確結果不等於預設值(空清單、0、false、null)」;三處漏一處,自檢會把整張表判壞。這三個常數 Kotlin、C#、Swift 共用,後兩種的表裡沒有 RET 列,挑出的壞法不變;樣本核對照舊;〈統計〉列數照實際上線改。既有 `t_choice_samples_batch3` 與 `t_choice_samples_batch2` 只看自己那批的列號範圍(2026-12-25 讀過,兩支都篩自己的列號);第四批的 S7 照第三批只釘第一版六支樣本檔、第二到五批語法的行排除在釘值外;第五批的列號用固定清單篩(`_CB5_IDS`),這批照做。既有測試有六支會因為這批而紅,一起改:三支寫死七個類別或等級的(`t_choice_pick_tier_api_first`、`t_choice_kill_hints_table`、`t_cs_choice_biz_no_new_vocab`)補 `RET`;三支讀真型錄釘值的(`t_choice_points_batch2_stable`、`t_choice_points_batch3_stable`、`t_choice_points_batch5_stable`)收表時先濾掉第四批列號再挑,釘值常數與排除樣式一個字都不改(改排除樣式會連帶少驗舊的行)。測試寫在 `scripts/lumos_tests/` 新開的一支分檔;改測試檔照規定要先簽章。
5. **統計** [noclause:沿用既有統計,不改程式]:沿用第二批的「依列號」,不改程式。RETIRE-IF 的「同一支測試殺掉 3 支以上不同檔」名單沿用母計劃 `--stats` 已印的那一項,RET 列的占比照 RETIRE-IF 寫的算法人工算。
6. **文件** [noclause:只改筆記與型錄說明]:Systems/kotlin規則包:`about_code` 加 `rules-choice/ret.yml`、`samples/choice-batch4.kt`;雙重否定那條 PITFALL 的 `[同族:]` 與下一條選形狀的 WHY 都補 RET 六列、跳出兩列、賦值一列、拿掉呼叫三列;補一條 WHY(SBR 擴到跳出與賦值、跳出用早退 if 排除智慧轉型)。母計劃〈天花板〉第 1 條補指向這份。新開一篇 Verification(上線前實測與上線日),掛進 Systems/kotlin規則包 的 `verified_by`。
7. **上線前實測門檻**:照第二批範圍 7(兩個真實 Kotlin 專案甲、乙,各最近 10 個改到 `.kt` 的非合併提交;改動行有選擇點的比例增加不超過 10 個百分點、每個提交挑壞法不超過 10 秒、驗不了的檔數與壞法超過 30 的提交數不增加、最大檔掃描輸出不超過 16MB),超過時依單獨增量拿掉列。另加一項**實編**:本機沒有 kotlinc,在測試品質實驗室的 Android 副本(位置與怎麼跑見 [[Verification/2026-11-15_改動選擇點真實Android端到端驗收]])把 `samples/choice-batch4.kt` 每一列的壞法套上去編一次(開 `allWarningsAsErrors` 與不開各一次),編不過的列不上線或補規則排除;`Unit` 那一列特別看會不會出警告。

## 不做

- `is` ↔ `!is`:`if (x is Foo) x.bar()`、`x is Foo && x.bar`、`if (x !is Foo) return` 之後用 `x`,換了都會打斷智慧轉型而編不過;K2 起連 `val ok = x is Foo; if (ok) x.bar()` 這種存進區域變數的也會智慧轉型,語法樹判不出哪些安全。同母計劃把「跟 null 比較」列為乾節點(論文附錄 A.1.10)的理由。
- `when` 分支 `!in …` → `in …`:要新增「拿掉分支開頭的 `!`」這種編法,通用路徑沒有;這批不改程式,REVISIT 看 `in` 那一列的數字再說。
- 拿掉 `.take(n)`:Flow 的 `take(1)` 拿掉後收集一個熱流會永遠等下去,測試掛住、落成跑不出結果;語法樹分不出接收者是集合還是 Flow。型錄「不收」清單已列 `take`/`takeLast`。
- 回傳 `String` 換成 `""`、`Double` 換成 `0.0`、`Flow` 換成 `emptyFlow()`:調研的高價值類只列空集合、null、true、false、0;`emptyFlow()` 還要補 import。看 RET 六列的數字再決定。
- 回傳字面值 `true`/`false` 互換:字面值回傳的函式多半是覆寫的旗標,先不收。
- 刪「帶值的 return」在早退 if 以外的位置(函式最後一個 return、if/else 兩邊都 return):拿掉會讓函式少一條回傳路徑,一定編不過。
- 同型別引數對調、刪 `when` 分支、Elvis 右值換值、相似字串方法:調研價值列中,不在這批。
- 不改一行一個壞法、回報上限、乾節點表、殺傷力判定、處置鍵與推送前那一道。

## 實務隱患

- 編不過(語法樹沒有型別):①範圍 `..` → `..<` 要 Kotlin 1.9 以上;接收者是 `Comparable`(例 `LocalDate`)時 `..` 回 `ClosedRange`、`..<` 回 `OpenEndRange`,存進宣告了型別的變數會編不過;浮點字面值由規則排除,浮點變數排除不了。②`until` 只有整數與字元有,換成 `..` 一定有。③賦值刪掉後,延後初始化的區域變數(`val x: Int` 下一行 `x = 1`)讀它時編不過。④`.sorted()` 接在 `Set` 上回 `List`,拿掉後變回 `Set`,後面用索引或存進 `List` 型別時編不過;`.distinct()` 接在陣列上同理。⑤RET 換掉回傳值後,原本只在回傳運算式裡用到的區域變數變成沒人用,只有警告;專案開 `allWarningsAsErrors` 時編不過。⑥不帶大括號的跳出換成 `Unit`,會不會出「沒用到的運算式」警告沒有實編過(本機沒有 kotlinc),範圍 7 實編確認。⑦早退 if 的排除是近似:條件裡呼叫了帶 contract 的自訂函式(`if (!isValid(x)) return` 之後智慧轉型)排除不到。編不過的都落成跑不出結果、人可判不適用,RETIRE-IF 的「跑不出結果超過一半」會撤列。
- 等價存活:RET 在函式從來沒被規格測試跑到時必定存活(這正是要問的「這個結果有沒有需求在檢查」,但量會多;路線總圖第 1 步上線後改先看覆蓋,見 REVISIT);`_state.value = 同一個值`(StateFlow 相同值不重送)刪掉等價;`.distinct()`、`.sorted()` 在測試資料本來就不重複或已排序時存活——這些存活正是要逼作者補「重複資料」「亂序」的測試,不算白擋。
- 掛住:刪掉 `while (true)` 裡唯一的 `break` 會讓迴圈不停,測試逾時落成跑不出結果;這批沒有排除(`while (true)` 在 Android 程式裡少見),REVISIT 看「測試掛住」的筆數。
- 推送負擔:`return`、賦值、`..` 很常見,有選擇點的行會變多;範圍 7 用實測門檻決定每一列上不上線。
- 跟第五批重疊:`launchSingleTop = true`、`inclusive = true` 這種賦值同一行同時有第五批的列(第 1 級)與這批的刪掉賦值(第 2 級),先挑第五批那列。
- 同一行重疊:`if (n > 100) return 100` 同一行有 ROR(`>`)、UOI、這批的跳出與 RET-2(後兩種同是第 2 級,挑哪個看行指紋),一行只挑一個(論文 4.1);`return s?.trim()` 同一行有第二批 C-33(`?.`)、RET-6 與 `.trim()`。處置以行為單位,不重複要求。
- 輸出量與時間:往上找超過兩層的 RET、跳出、賦值規則與往下找空括號的拿掉呼叫三列都外包雙重否定(範圍 2 的實測數字);樣本掃描時間 0.08 秒(1000 行的合成輸入)、巢狀 300 層 0.79 秒。
- 併發與交易:已排除:沿用前三批,單人單機依序操作。
- 已排除:金流:只改型錄、規則與樣本,不碰付款或金額計算
- 已排除:對外送出:掃描與殺傷力都在本機跑,不對外送任何資料
- 已排除:不可逆:治理帳照舊逐筆追加,撤列後新推送不再產那一列的壞法,已記的處置照第一版以行為單位續用
- 守衛面:不排除——新列會改推送前選擇點那一道挑出的壞法,所以走設計審;S7 守住第一版六支樣本檔裡不含第二到五批語法的行,挑選結果不變;型錄、規則、樣本任一項半套會讓整張表判壞、所有 Kotlin 推送被擋,〈回退〉要一次做齊並先跑 check.py。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 一對一機械壞法、在語法樹上產生、編不過的事前擋、乾節點 | 論文 2.2、表 1、3.1、3.2.1 | https://arxiv.org/pdf/2102.11378 |
| 回傳值換成預設值 | PIT 預設壞法(return values) | https://pitest.org/quickstart/mutators/ |
| 刪 return/break、漏一個鏈式呼叫對得上真 bug | Just 2014 | https://cs.ubc.ca/~rtholmes/papers/fse_2014_just.pdf |
| 刪欄位賦值、刪 distinct/sorted、刪鏈式呼叫 | Arcmutate 擴充壞法 | https://docs.arcmutate.com/docs/extended-operators |
| 範圍邊界差 1 常見 | Defects4J 好修 bug 分析(未逐字) | https://arxiv.org/pdf/2402.14471 |
| `..`、`..<`、`until` 的語意 | Kotlin 官方 Ranges and progressions;1.9 的 rangeUntil | https://kotlinlang.org/docs/ranges.html 、https://kotlinlang.org/docs/whatsnew19.html |
| `takeIf`/`takeUnless` | Kotlin 官方範圍函式 | https://kotlinlang.org/docs/scope-functions.html |
| `is`/`!is` 與 null 檢查的智慧轉型 | Kotlin 官方 Type checks and casts | https://kotlinlang.org/docs/typecasts.html |
| `strictness: cst` 分得開 `in` 與 `!in` | ast-grep 比對嚴格度文件;本機 0.51.2 實跑 | https://ast-grep.github.io/advanced/match-algorithm.html |
| 關聯規則往上超過兩層外包雙重否定 | Systems/kotlin規則包 雙重否定形狀的 WHY 與 PITFALL;本機實測 | [[Systems/kotlin規則包]] |
| Kotlin 語法樹節點名 | tree-sitter-kotlin grammar.js | https://github.com/fwcd/tree-sitter-kotlin |
| 收這批 | 路線總圖第 4 步;使用者 2026-11-23 目的 | [[Projects/選擇點對應需求路線_計劃]] |

## 驗收條款

測試做法同第二、三批:S1–S4 測 lumos 這一側,規則文字寫在測試裡、跟合成的型錄列一起放進暫存目錄;規則本身該不該命中由 S5 讀真規則與真樣本核對;要 ast-grep 的測試在本機沒裝時用 `_SrcOnly` 標成跳過,不准空 return。

- [S1] 當改動行是宣告了回傳型別的函式裡的 `return 運算式` 或運算式本體,choice-points 應 依型別把那個運算式換成 `true`/`false`、`0`、`emptyList()`、`emptySet()`、`emptyMap()` 或 `null`;運算式本身就是那個預設值、帶標籤的 return、匿名函式裡的 return、沒寫回傳型別的 應 不產生 [scope:1,2,3] [test:t_choice_points_batch4_return]
- [S2] 當改動行有大括號裡的 `break`、`continue`、不帶值的 `return`,或早退 if 裡的 `return 值`,choice-points 應 刪掉那個跳出;不帶大括號的早退 if 本體 應 換成 `Unit`;條件有 `null`、`!` 開頭記號、`isNullOrEmpty` 或 `isNullOrBlank` 的 if、有 else 的 if、`?: return`、函式或迴圈本體最後一個 `continue`/不帶值 `return` 應 不產生 [scope:1,2,3] [test:t_choice_points_batch4_jump]
- [S3] 當改動行有 `0..n`、`0..<n`、`0 until n`、`3 in xs`、`3 !in xs`、`when` 分支 `in 1..3`,choice-points 應 分別換成 `0..<n`、`0..n`、`0..n`、`3 !in xs`、`3 in xs`、`!in 1..3`;`1.0..2.0` 與 `for (x in xs)` 的 `in` 應 不產生 [scope:1,2,3] [test:t_choice_points_batch4_range_in]
- [S4] 當改動行有陳述層級的賦值、`.takeIf`、`.trim()`、`.distinct()`、`.sorted()`,choice-points 應 刪掉那個賦值、換成 `takeUnless`、拿掉那一段呼叫;`init { }` 與次建構子裡的賦值、不帶大括號的 if 本體賦值、`trim { … }` 應 不產生 [scope:1,2,3] [test:t_choice_points_batch4_assign_api]
- [S5] 當第四批樣本檔跑過選擇點樣本核對,表裡還在的每條第四批規則 應 命中該命中的、不命中不該命中的(表裡已沒有的列號跳過、樣本檔不存在時整個跳過,撤列不會讓它紅);命中與不命中的清單照〈預期值表〉S5 各列 [scope:2] [test:t_choice_samples_batch4]
- [S6] 當型錄加入第四批列,check.py 應 認得類別 RET 與既有錨點,類別、等級、提示三個常數少補一個 應 整張表判壞,〈統計〉列數 應 等於表裡實際列數 [scope:1,4] [test:t_choice_table_batch4]
- [S7] 當第四批列加入後,第一版六支樣本檔裡不含第二到五批語法的行 應 挑出跟加入前相同的壞法(加入前的結果在實作第一步先跑一次、釘成測試裡的常數) [scope:4] [test:t_choice_points_batch4_stable]
- [S8] 當第四批規則在兩個真實 Kotlin 專案最近 10 個改到 `.kt` 的提交上跑過,照第二批範圍 7 的門檻 應 全部通過,超過時依單獨增量拿掉列 [scope:7] [manual:照範圍 7 在兩個真實專案各量加入前後,數字、每列命中次數與拿掉的列寫進 Verification]
- [S9] 當用到往上找超過兩層或往下找的第四批規則掃合成輸入(RET:一個回傳 `Int` 的函式裡 500 行 `if (c == i) return c + i`;跳出:1000 行 `if (c > i) { n = i; return … }` 與 1000 行 `if (c > i) return i`;賦值:巢狀 300 層 if 每層一個賦值;拿掉呼叫:`.trim()`、`.distinct()`、`.sorted()` 各放進巢狀 200 層帶尾隨 lambda 的呼叫;測試直接呼叫 ast-grep),ast-grep 輸出 應 各不超過 1MB,命中 應 跟不包雙重否定時相同,不包雙重否定的輸出 應 至少是 10 倍;表裡沒有那一列時那一列跳過 [scope:2] [test:t_choice_batch4_rule_output]
- [S10] 當第四批規則用到往上找超過兩層或往下找的關聯規則,`rule:` 應 外包 `not: {not: …}`;ROR 六列與 `takeIf`、`takeUnless` 應 不包 [scope:2] [test:t_choice_rule_shape_batch4]
- [S11] 當 `samples/choice-batch4.kt` 每一列的壞法套在測試品質實驗室 Android 副本上編譯,每一列 應 編得過(開與不開 `allWarningsAsErrors` 各記一次),編不過的那一列不上線或補規則排除 [scope:7] [manual:範圍 7 的實編,結果寫進 Verification]

## 預期值表

S1–S5 的命中結果是 2026-11-23 用 ast-grep 0.51.2 對試做規則實跑的(試做規則與樣本另存在使用者私人實驗資料夾 plan-trace-samples/,實作時照範圍 2 寫進真規則檔再跑一次)。

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | `fun a(xs: List<Int>): Boolean = xs.isNotEmpty()` | 壞法 `= true` 或 `= false` | PIT 預設壞法;實跑命中 |
| S1 | `fun b(xs: List<Int>): Boolean { return xs.any { it > 0 } }` | 挑到 RET-1 時 `return true` 或 `return false`(同一行另有 `any` 那一列) | PIT 預設壞法;實跑命中 |
| S1 | `fun c(): Boolean { return true }` | 不產生 | 範圍 1 RET-1 字面值不收;實跑不命中 |
| S1 | `fun total(xs: List<Int>): Int { return xs.sum() }` | `return 0` | PIT;實跑命中 |
| S1 | `fun names(xs: List<String>): List<String> { return xs.map { it.trim() } }` | 挑到 RET-3 時 `return emptyList()`(同一行另有 `.trim()` 那一列) | PIT 預設壞法(return values) |
| S1 | `fun d(s: String?): String? { return s?.trim() }` | 挑到 RET-6 時 `return null` | PIT;實跑命中 |
| S1 | `fun e(s: String?): String? { return null }` | 不產生 | 範圍 1 RET-6;實跑不命中 |
| S1 | 回傳 `Boolean` 的函式裡 `val g = fun(): Boolean { return xs.isEmpty() }` 與 `xs.forEach { return@forEach }` | 兩處都不產生 | 〈用詞〉回傳的運算式;實跑不命中 |
| S1 | `fun Boolean.toBit(): Int { return if (this) 1 else 0 }` | 只命中 RET-2(壞法 `return 0`),接收者型別 `Boolean` 不讓 RET-1 命中 | 〈用詞〉宣告的回傳型別;實跑確認 |
| S1 | `fun f() = 1`(沒寫回傳型別) | 不產生 | 〈用詞〉宣告的回傳型別;實跑不命中 |
| S1 | `fun ids(xs: List<Int>): Set<Int> { return xs.toSet() }` | `return emptySet()` | PIT 預設壞法(return values) |
| S1 | `fun idx(xs: List<Int>): Map<Int, Int> { return xs.associateWith { it } }` | `return emptyMap()` | PIT 預設壞法(return values) |
| S1 | `fun big(): Long { return 5L }`、`fun zero(): Long { return 0L }` | 前者 `return 0`、後者不產生 | 範圍 1 RET-2 |
| S1 | `fun boom(): Boolean { throw IllegalStateException() }` | 不產生 | 範圍 2 RET 的父節點只收 `return` 與運算式本體 |
| S2 | 迴圈裡 `if (x > 10) break` | `if (x > 10) Unit` | 範圍 2 不帶大括號;實跑命中 |
| S2 | 迴圈裡 `if (x < 0) { count--; break }` | `if (x < 0) { count--; }` | 範圍 2 大括號;實跑命中 |
| S2 | `if (c) { log(); return }`(c 是 Boolean 參數) | 刪掉 `return` | 範圍 2 早退 if;實跑命中 |
| S2 | `if (n > 100) return 100`(回傳 Int 的函式,後面還有 `return n`) | `if (n > 100) Unit` | 範圍 2 帶值 return 只收早退 if;實跑命中 |
| S2 | `if (n < 0) { log(); return 0 }` | 刪掉 `return 0` | 同上;實跑命中 |
| S2 | `if (x == null) continue`、`if (s.isNullOrEmpty()) return`、`if (s == null) { log(); return }`、`if (x != null) { use(x); continue }` | 不產生 | 〈用詞〉早退 if 排除智慧轉型;實跑不命中 |
| S2 | `if (x == 3) return else count = 1`、`val v = s ?: return` | 不產生 | 〈用詞〉早退 if 沒有 else;elvis 不是陳述 |
| S2 | 函式最後一行 `return`、`while (c) { step(); continue }`、`s.let { log(); return@let }` | 不產生(拿掉等價) | 範圍 2 最後一個陳述;實跑不命中 |
| S2 | `fun hasAny(xs: List<Int>): Boolean { return xs.isNotEmpty() }` 的 `return` | 跳出那兩列不產生(只有 RET-1) | 範圍 2 帶值 return 只收早退 if;實跑確認 |
| S2 | `xs.forEach { if (it == 1) { log(); return@forEach }; log() }` | 刪掉 `return@forEach` | 範圍 2;實跑命中 |
| S3 | `for (i in 0..n) { }` | `for (i in 0..<n) { }` | Kotlin ranges;實跑命中 |
| S3 | `for (i in 0 until n) { }` | `for (i in 0..n) { }` | Kotlin 官方 Ranges and progressions |
| S3 | `val r = 0..<n` | `val r = 0..n` | Kotlin 官方 Ranges and progressions |
| S3 | `val d = 0.0..1.0` | 不產生 | 範圍 2 浮點字面值;實跑不命中 |
| S3 | `val ok = 3 in 1..n` | 挑到 in 那一列時 `val ok = 3 !in 1..n`(同一行另有 `..` 列) | 實跑兩列都命中;論文 4.1 一行一個 |
| S3 | `val b = 3 !in xs` | `val b = 3 in xs` | 實跑:預設比對 `$A in $B` 會連 `!in` 命中,cst 才分得開 |
| S3 | `when (n) { in 1..3 -> a(); !in 5..6 -> b() }` | `in` 那一列只命中 `in 1..3`,壞法 `!in 1..3` | 實跑命中一處 |
| S3 | `for (x in xs) { }` | `in` 那兩列不產生 | 實跑不命中 |
| S4 | `this.count = 3`、`count += 2`、`_state.value = v` | 刪掉那一行陳述 | Arcmutate 刪欄位賦值;實跑命中 |
| S4 | `init { name = "a" }`、`constructor(x: Int) : this() { count = x }`、`if (n > 0) count = 0` | 不產生 | 範圍 2 賦值;實跑不命中 |
| S4 | `val t = s.takeIf { it.isNotBlank() }` | `val t = s.takeUnless { it.isNotBlank() }` | Kotlin 範圍函式;實跑命中 |
| S4 | `val t2 = s.takeUnless { it.isBlank() }` | `val t2 = s.takeIf { it.isBlank() }` | Kotlin 範圍函式 |
| S4 | `val v = s.trim()` | `val v = s` | Arcmutate 刪鏈式呼叫 |
| S4 | `val u = xs.distinct().sorted()` | 挑到 distinct 時 `xs.sorted()`、挑到 sorted 時 `xs.distinct()` | Arcmutate;實跑兩處都命中 |
| S4 | `val w = s.trim { it == 'x' }` | 不產生 | 範圍 2 只收空括號;實跑不命中 |
| S5 | 上面 S1–S4 標「實跑命中」與「實跑不命中」的各列與沒標的各列都寫成樣本的 HIT 與 MISS 標記,20 列每列至少一個 HIT | 每條規則命中該命中的、不命中不該命中的 | 本計劃範圍 2 |
| S6 | 三個共用常數各少 `RET` 一次 | 每一次整張表都判壞,訊息點名缺 `RET` 的那個常數 | 既有自檢的規矩([[Projects/選擇點挑法易混淆寫法優先_計劃]]、[[Projects/選擇點存活分得開的輸入_計劃]]) |
| S6 | 型錄加第四批列後跑 `check.py --catalog-only` | 不報錯;類別 RET 認得;列數等於表裡列數 | 第二批範圍 4 |
| S7 | 第一版六支樣本檔裡不含第二到五批語法的行 | 行指紋與挑出的壞法等於加入前釘下的常數 | 論文 4.1;第三批 S7 做法 |
| S8 | 甲、乙兩個真實 Kotlin 專案各最近 10 個改到 `.kt` 的非合併提交,加入第四批前後 | 有選擇點的行比例增加不超過 10 個百分點、每提交挑壞法不超過 10 秒、最大檔掃描輸出不超過 16MB;超過時依單獨增量拿掉列 | 第二批範圍 7 的門檻 |
| S9 | 回傳 `Int` 的函式裡 500 行 `if (c == i) return c + i` | RET-2 輸出 ≤1MB(試做實測雙重否定 244KB、正面 17.5MB),命中 501 處 | 本計劃範圍 2 雙重否定 |
| S9 | 1000 行 `if (c > i) { n = i; return c in 0..i }` | 跳出(大括號)輸出 ≤1MB(試做實測 516KB、正面 101MB) | 本計劃範圍 2 雙重否定 |
| S9 | 1000 行 `if (c > i) return i` | 跳出(不帶大括號)輸出 ≤1MB(試做實測 480KB、正面 59MB) | 本計劃範圍 2 雙重否定 |
| S9 | 函式 `fun f(c: Int): Int { var n = 0; … return n }` 裡巢狀 300 層:第 i 層是 `if (c > i) { n = i;`,最後補 300 個 `}` | 賦值輸出 ≤1MB(試做實測 240KB、正面 41.6MB) | 本計劃範圍 2 雙重否定 |
| S10 | 真規則檔的第四批列 | RET 六列、跳出兩列、賦值一列、拿掉呼叫三列包雙重否定;ROR 六列、`takeIf`、`takeUnless` 不包 | Systems/kotlin規則包 雙重否定形狀的 WHY |
| S11 | `samples/choice-batch4.kt` 每列壞法套在實驗室 Android 副本上編譯(開與不開 allWarningsAsErrors) | 每列編得過;`if (n > 100) Unit` 那一列在開 allWarningsAsErrors 時也編得過,否則那一列不上線或補排除 | 本計劃範圍 7 實編 |

## 回退

1. 單列撤掉:照第二批〈回退〉第 1 項(拿掉型錄列、規則、樣本標記,列號加進 `已撤列號:`,撤之前抄「依列號」數字進 Verification,推之前跑 check.py)。
2. 整批撤掉:第 1 項對第四批每一列各做一次,刪掉 `samples/choice-batch4.kt` 與 `rules-choice/ret.yml`;`CHOICE_CATEGORIES` 的 `RET` 可以留(表裡沒有 RET 列時不會擋);型錄說明段的第四批段落、〈統計〉、Systems/kotlin規則包 的 `about_code` 與 WHY、母計劃〈天花板〉第 1 條逐一改回或補一句「第四批已撤」。S5、S6、S9、S10 照各自的跳過條件,不用改測試。
3. 已記的處置照第一版以 (檔, 行指紋) 為單位續用,撤列後的外溢同第三批〈回退〉第 3 項。

## 天花板

1. 只收這六類;路線總圖第 5 步(取整、時區、時間邊界、時間單位)另開。
2. 語法樹沒有型別:RET 只認寫明的回傳型別(型別別名、推斷的回傳型別漏判),回傳的運算式是 lambda、函式參照(`::foo`)、`object : …` 時不收;範圍與賦值的編不過見〈實務隱患〉;早退 if 的智慧轉型排除是字面近似。
3. 跳出那兩列不收函式最後一個 `return 值`、有 else 的 if 裡的 return;`?: return`、`?: continue` 不收。
4. 處置以「行」為單位(第一版取捨)。
