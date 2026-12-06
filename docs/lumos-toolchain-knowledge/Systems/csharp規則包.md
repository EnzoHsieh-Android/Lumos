---
type: system
status: doing
created: 2026-12-05
updated: 2026-12-06
responsibility: 負責 C# 選擇點的 ast-grep 規則包(規則、樣本)、C# 型錄 checks-catalog.md 的內容與列號,以及選擇點語言表 C# 那一列的說明;不負責型錄自檢程式本身(在 kotlin規則包)、不負責選擇點掃描與跑壞法的判定(在 guard-kill 與規格閘)
aliases: []
about_code:
  - skills/csharp-idioms/checks-catalog.md
  - skills/csharp-idioms/SKILL.md
  - configs/ast-grep/csharp-choice/rules-arid/arid.yml
  - configs/ast-grep/csharp-choice/rules-choice/aor.yml
  - configs/ast-grep/csharp-choice/rules-choice/api.yml
  - configs/ast-grep/csharp-choice/rules-choice/lcr.yml
  - configs/ast-grep/csharp-choice/rules-choice/nul.yml
  - configs/ast-grep/csharp-choice/rules-choice/ror.yml
  - configs/ast-grep/csharp-choice/rules-choice/sbr.yml
  - configs/ast-grep/csharp-choice/rules-choice/uoi.yml
  - configs/ast-grep/csharp-choice/rules-syntax/error.yml
  - configs/ast-grep/csharp-choice/samples/api-guards.cs
  - configs/ast-grep/csharp-choice/samples/api.cs
  - configs/ast-grep/csharp-choice/samples/arid.cs
  - configs/ast-grep/csharp-choice/samples/broken.cs
  - configs/ast-grep/csharp-choice/samples/choice.cs
  - configs/ast-grep/csharp-choice/samples/error.cs
  - configs/ast-grep/csharp-choice/sgconfig.yml
  - scripts/lumos
tags:
  - type/system
  - status/doing
  - scope/stack-knowledge
summary: |-
  WHY:C# 的選擇點表放在 C# 慣例 skill 的資料夾、語法樹規則另放一個規則包目錄,讀表與自檢共用 [[Systems/kotlin規則包]] 那支自檢程式(帶參數);C# 專屬的資料(比較列排第一的對照表)放語言表、當參數傳進去,不寫進那支自檢程式 [出處:[[Projects/CSharp選擇點回指_計劃]] 範圍 4] [因:類別、錨點、型別前提的詞表兩個語言本來就共用,另抄一份自檢會變成兩套實作;自檢程式載入時若去讀 C# 的表,C# 表壞會連 Kotlin 的情境題一起壞] [不選:替 C# 另寫一支自檢程式;把 C# 的對照表寫進自檢程式] [test:t_cs_choice_catalog_selfcheck]
  WHY:語言表只放選擇點這條鏈專用的東西(型錄、規則包、列號前綴、文字編輯的語法、C# 跑法要帶什麼、要不要暖身、錯誤行樣式);測試工具通用的讀法(骨架指令、跑過幾支、環境缺件)留在以 profile 為鍵的表,副檔名由 profile 表衍生、不另寫 [出處:[[Projects/CSharp選擇點回指_計劃]] 範圍 1,設計審架構席要求說明落在這一篇] [因:接手的人找「某個測試工具的輸出怎麼讀」只去 profile 表、找「選擇點對某個語言怎麼做」只來語言表;同一份資料兩處各寫一份會漂] [不選:語言表另寫副檔名與輸出讀法] [test:t_cs_choice_lang_table]
  WHY:C# 的列號前綴用 CS-(選擇點)、CA-(乾節點),跟 Kotlin 的 C-、A- 不重疊 [出處:[[Projects/CSharp選擇點回指_計劃]] 範圍 2、4 與〈實務隱患〉資料遷移] [因:掃描輸出靠前綴分選擇點、乾節點與表壞;治理帳的壞法事件不加語言欄,依列號分組的統計靠前綴才不會把兩個語言併成同一列;舊版工具讀到 CS- 只是排到最後、不會出錯] [不選:兩個語言共用同一組前綴、帳上另加語言欄(要改帳的形狀)] [test:t_cs_choice_mixed_langs]
  WHY:第一批只收 47 列選擇點加 3 列乾節點(運算子、空值、刪陳述與通用的 API 兄弟寫法);後端業務寫法另開 「CSharp型錄與業務選擇點」計劃(還沒開,開了再接回連結),型別敏感的互換留第二批 [出處:[[Projects/CSharp選擇點回指_計劃]]〈為什麼〉與〈不做〉] [因:引擎改動碰推送閘、要高風險審查,型錄是內容、量大而風險型態不同,合在一起一輪審不完;C# 這一版不做合批編譯,編不過的壞法每筆都要人處置,所以實測會編不過的幾組先不收] [代價:冪等、補償、對帳捨入這類業務選擇這一版沒有壞法可挑]
  PITFALL:需要運算元的列只寫「節點種類加正則」時命中位置一樣、卻不回傳運算元,那一列悄悄產不出候選;寫成裸樣式則整包規則被語法樹工具拒收 [出處:[[Projects/CSharp選擇點回指_計劃]]〈實測〉1 與範圍 4] [根因:C# 的裸運算式不是合法的頂層程式,樣式要帶外框程式才剖得出來] [修法:一律用帶外框程式的樣式加選擇器寫;自檢擋命中沒帶回運算元的列] [test:t_cs_choice_catalog_selfcheck]
  PITFALL:條件存取那一列沿用 Kotlin 的錨點時產不出任何候選,而且沒有警告 [出處:[[Projects/CSharp選擇點回指_計劃]] 設計審第三輪] [根因:C# 的規則命中的是整個條件存取運算式,沒法直接命中問號加點那兩個字元] [修法:另立「條件存取符」錨點,從接收者結尾往後找第一個問號加點、原地換掉;中間夾註解時定位不到、不產生候選,自檢會回報] [test:t_cs_choice_edits]
  SEE:[[Projects/CSharp選擇點回指_計劃]] [[Systems/kotlin規則包]] [[Systems/規格閘]] [[Systems/guard-kill]] [[Systems/test-profile-multiplatform]]
verified_by:
  - "[[Verification/2026-12-06_CSharp選擇點實機驗收]]"
---
# csharp規則包

> 白話:改動選擇點([[Projects/改動選擇點都要有需求守住_計劃]])對 C# 用的兩樣東西——一張「這種寫法可以換成哪幾種壞寫法」的表(型錄),與一包用語法樹找出這些寫法在哪裡的規則(規則包)。這一篇另外說明工具裡那張「語言表」:選擇點對每個語言各自怎麼做,都查它。來源計劃:[[Projects/CSharp選擇點回指_計劃]]。

## 檔案與分工

- `skills/csharp-idioms/checks-catalog.md`:型錄,只有選擇點要讀的兩節〈選擇點表〉〈乾節點規則〉。壞法(候選樣板、型別前提、錨點)以它為單一來源;列號只准往後加,撤掉的列號記在表格前面那一行「已撤列號」。
- `configs/ast-grep/csharp-choice/sgconfig.yml`(設定檔)、`configs/ast-grep/csharp-choice/rules-choice/` 底下依類別分檔的選擇點規則(`ror.yml` 比較與相等、`lcr.yml` 邏輯、`uoi.yml` 前綴否定、`aor.yml` 算術、`sbr.yml` 刪陳述、`nul.yml` 空值處理、`api.yml` API 兄弟寫法)、`configs/ast-grep/csharp-choice/rules-arid/arid.yml`(乾節點)、`configs/ast-grep/csharp-choice/rules-syntax/error.yml`(語法錯誤):規則包。規則只負責「命中哪個語法節點、帶回哪些運算元」,規則 id 等於型錄列號;換成什麼不寫在規則裡。語法錯誤規則另收語法樹會剖錯的形狀,命中範圍內的選擇點略過(少檢查的方向)。
- `configs/ast-grep/csharp-choice/samples/`:樣本。每一列至少一筆命中與一筆不中,標記寫在行尾註解裡,自檢拿真的語法樹工具掃過核對。分六支:`choice.cs`(運算子、空值、刪陳述各列)、`api.cs`(API 兄弟寫法)、`api-guards.cs`(API 列的位置限定,逐列各放)、`arid.cs`(乾節點)、`error.cs`(語法樹會剖錯的形狀)、`broken.cs`(文法不認得的語法;故意編不過,另放一支免得剖壞別的樣本)。樣本只求剖得出語法樹,不求編得過。
- `skills/csharp-idioms/SKILL.md`:C# 慣例 skill。跟型錄同資料夾所以歸這一篇管;它的〈選擇點〉節是給消費專案看的設定與注意事項,內容變了(開跑前檢查擋什麼、哪些情形記跑不出結果、哪些檔不挑)要跟著改。
- 讀表與自檢的程式不在這裡:兩個語言共用 [[Systems/kotlin規則包]] 的那支自檢程式(帶參數),這一篇不另有一份。掃描、挑壞法、要不要求的判定在 [[Systems/規格閘]];跑壞法的執行核心與 C# 專屬的跑法在 [[Systems/guard-kill]]。

## 自檢

改型錄或規則包之後跑這一條,要「問題 0 個」(2026-12-06 實跑:選擇點表 47 列,乾節點規則 3 列,問題 0 個):

```
python3.14 configs/ast-grep/kotlin-android/check.py --choice-pack --catalog skills/csharp-idioms/checks-catalog.md --rules configs/ast-grep/csharp-choice --choice-prefix CS- --arid-prefix CA- --sample-ext .cs --first 'CS-1=$A >= $B' --first 'CS-2=$A <= $B' --first 'CS-3=$A > $B' --first 'CS-4=$A < $B'
```

`--first` 那四項是「比較列挑到時哪個候選排第一」的對照表(邊界互換),正式的值放在語言表 C# 那一列;手跑自檢時要照抄一份傳進去,兩邊不一致時以語言表為準、把這裡的命令改掉。要裝 ast-grep。

## 語言表各欄位為什麼這樣分

語言表(`_CHOICE_LANGS`,在選擇點程式旁;家是 [[Systems/規格閘]])以語言為鍵,Kotlin 一列、C# 一列,是選擇點這條鏈唯一的語言來源。欄位的值看程式;這裡記的是分組的理由。

| 組 | 放什麼 | 為什麼放語言表 |
|---|---|---|
| 身分與宣告 | 對應的測試平台 profile 名、訊息裡的語言名、宣告怎麼判、手動入口是不是無條件算 | 選擇點的語言跟「哪個測試平台守它」是一對一;C# 要專案明寫才算宣告、Kotlin 照舊無條件,這個差別是語言的屬性,不是各入口各寫一次的條件 |
| 型錄與規則包 | 型錄路徑與覆寫用的環境變數、規則包設定檔、選擇點與乾節點的列號前綴、排第一對照表、要不要每個比較列都有對照項、候選能不能補匯入 | 一次語法樹呼叫只能帶一個規則包,所以每個語言各掃一次;掃描輸出靠列號前綴歸類,前綴不屬於這個語言就算表壞 |
| 掃描讀檔 | 暫存檔副檔名、剝註解與字串的做法、要不要嚴格照 UTF-8 解、不算改到的行首樣式、測試檔的額外判法、自動產生的檔的判法、判讀材料的宣告樣式與圍欄語言名、外層宣告的取法 | 這些是「這個語言的原始檔長什麼樣」;寫成欄位,Kotlin 那一列填現況的值就逐字不變 |
| 生效日 | 生效日常數與它的環境變數名 | 新語言上線要能單獨開關、單獨回退,不能動到 Kotlin 的生效日 |
| 文字編輯 | 空值合併與非空斷言的字面、換行結不結束陳述、方法名的列命中的是不是識別字本身、字串前綴字元、落在字串或註解裡的命中丟不丟 | 套壞法是文字替換,語法差異集中成參數,編輯函式兩個語言共用一支 |
| 跑法 | 額外帶的環境變數、要不要讀結果檔、支不支援合批編譯、要不要暖身、支不支援逐測試覆蓋、編不過的錯誤行樣式、輸出截斷時要留下的行樣式 | 執行核心是一般的破壞測試指令也共用的;C# 專屬的跑法查這幾欄、而且只在選擇點的呼叫端打開時才生效(見 [[Systems/guard-kill]]) |

不放語言表的:副檔名(由測試平台表那個 profile 的值衍生,不另寫一份)、骨架指令、「跑過幾支」的讀法、環境缺件的樣式——這些是測試工具通用的讀法,留在以 profile 為鍵的那幾張表([[Systems/test-profile-multiplatform]])。分工的理由見摘要的 WHY。

外層宣告的取法是實作階段才加的欄位:C# 的宣告樣式只認型別宣告,而真實的類別常超過 Kotlin 段材料往上找 120 行的上限,沿用會讓判讀材料的外層宣告是空的。

## 怎麼改

1. 加一列:型錄加列(列號往後加)、規則包加同 id 的規則、樣本加命中與不中各至少一筆,跑自檢到 0 個問題。候選先在真的 .NET 小方案換過、建置過、跑過測試,把編不過的形狀寫進型錄說明段。
2. 需要運算元的列(比較、邏輯、算術、空值、前綴 `!`)一律用「帶外框程式的樣式加選擇器」寫(原因見摘要的 PITFALL)。
3. 型別敏感、實測會編不過的互換先不收:C# 這一版不做合批編譯,編不過的壞法每一筆都要人處置。
4. 後端業務寫法的列不加在這一批,走 「CSharp型錄與業務選擇點」計劃(還沒開,開了再接回連結)。

REVISIT:2027-01-31 型錄計劃開了之後把「還沒開」那幾處接回連結
