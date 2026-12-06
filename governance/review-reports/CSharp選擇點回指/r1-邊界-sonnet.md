severity: major

# 審查報告:CSharp選擇點回指 r1(邊界輸入席,sonnet)

總覽:實驗在 ast-grep 0.51.2、.NET 9 SDK 與 `scripts/lumos` 的函式上跑過。臨時目錄已用指定那一行字面指令刪除。圖譜鏡頭只取到計劃本文,沒有讀到 `Systems/kotlin規則包`、`Systems/guard-kill` 兩個節點。

## Findings

### F1 範圍 6:合批編譯指令只拿掉 `--filter` 與 `--` 之後的設定,其餘 `dotnet test` 專用旗標都會讓 `dotnet build` 直接拒收
severity: major
blocking: 是。照字面實作,整道合批編譯會安靜失效,而計劃要防的「編不過壞法」又全落回逐支階段。

引句:「推成同一段參數的 `dotnet build`(拿掉 `--filter` 與它的值、拿掉 `--` 之後的執行設定)」

- spec 段落:範圍 6「C# 是 `run_cmd` 為 `dotnet test …` 形狀時,推成同一段參數的 `dotnet build`(拿掉 `--filter` 與它的值、拿掉 `--` 之後的執行設定)」。
- 問題:`dotnet build` 不認得 `dotnet test` 專用的旗標,一遇到就整個拒絕建置。
  - 這包含範圍 8 自己建議寫進 `run_cmd` 的 `--blame-hang-timeout <秒數> --blame-hang-dump-type none`。
  - 實測 `dotnet build --blame-hang-timeout 60s --blame-hang-dump-type none`、`dotnet build --logger trx`、`dotnet build --collect:XPlat`、`dotnet build --results-directory /tmp/x`、`dotnet build --no-build`、`dotnet build --filter=X~y` 都只印 `Switch: <那段旗標>` 加 `For switch syntax, type "MSBuild -help"`,沒有建置。
  - 也就是 MSB1001 類錯誤:輸出沒有 `.cs(行,欄): error CS`。
- 佐證:`file: scripts/lumos:30218`(`_choice_compile_errors`)與 `file: scripts/lumos:30180`(`_CHOICE_COMPILE_ERR_RE`)只用 `error` 行的正規式取嫌疑。
  - 同類別 `_KillCompile` 取得 `(rc, out, to)` 後把 rc 丟掉,只看正規式(約 `scripts/lumos:30282` 起,見該類別的 `compile`)。
  - 結果:建置根本沒跑,卻被當成「編過、無嫌疑」。每個壞法都直接進測試階段,S11 的「換下一個候選」不會發生。
  - S11 只用假建置工具與 `--filter … -- RunConfiguration…` 兩種輸入,抓不到這個失效。
- 同根因的其他輸入,spec 沒寫處理:
  - `--filter=FullyQualifiedName~{method}`(等號形):「拿掉 `--filter` 與它的值」字面做完會留下 `--filter=…`,上面實測一樣被拒。
  - `--filter "A | B"` 這種值含空白或 `|` 的寫法。
  - 專案路徑含空白,例如 `dotnet test "My App.Tests/My App.Tests.csproj"`:不先照 shell 規則切詞再重組,引號會掉,`dotnet build` 會報 MSB1008。
  - `dotnet  test`(兩個空白)、`dotnet.exe`、絕對路徑的 dotnet、`cd src && dotnet test …`、`dotnet restore && dotnet test …`。
  - `{method}` 出現在 `--filter` 以外的位置,例如 `--logger "trx;LogFileName={method}.trx"`:`_run_cmd_expand(got)` 不帶 method,字面 `{method}` 會留在建置指令裡。
  - 「形狀」沒定義,Kotlin 那一支有 `_choice_merge_shape` 的明確形狀,C# 沒有對應規格。
- 建議:
  - 寫明切詞用 shell 規則(例如 `shlex`)。
  - 寫明保留旗標的白名單,例如 `-c`、`--configuration`、`--no-restore`、`-v`、`-p:`、專案路徑。其餘旗標一律「推不出,不做」,並印一行說明。
  - 寫明 `dotnet test` 形狀要認的 token(`dotnet`、`dotnet.exe`、絕對路徑)與前置段(`cd … &&`)怎麼處理。
  - 補 S11 案例:帶 `--blame-hang-timeout`、帶 `--filter=` 的 `run_cmd`。

### F2 範圍 3、範本 `--filter FullyQualifiedName~{method}`:`~` 是「包含」,守的測試會多跑同名前綴的別支測試
severity: major
blocking: 是。壞法可能被「沒綁在條款上的測試」殺掉,記成有需求守住,與選擇點「哪條需求守住這一行」的目的相反。

引句:「`run_cmd` 是 `dotnet test App.Tests --filter FullyQualifiedName~{method} -- RunConfiguration.TreatNoTestsAsError=true` 時推出的編譯指令 應 是 `dotnet build App.Tests`」

- spec 段落:S5、S11 與預期值表都以 `FullyQualifiedName~{method}` 為合規的 `run_cmd`;範圍 3 新增的兩道開跑前檢查(擋 `--no-build`、要求 `TreatNoTestsAsError=true`)沒有檢查篩選是不是精確比對。
- 佐證:`file: scripts/lumos:38522` 是現有 `csharp-xunit` 骨架,本來就寫 `~{method}`。
  - 實驗:xunit 專案裡有 `Alpha`、`AlphaBeta`、`Alpha2` 三支測試,跑 `dotnet test --filter "FullyQualifiedName~UnitTest1.Alpha"`,結果 `Passed: 3, Total: 3`。
  - 條款只綁 `Alpha` 時,壞法被 `AlphaBeta` 殺掉也會記成「殺掉」。
  - 逐支階段的「同組停」也會因為別支測試的結果提早停。
- 建議:二選一寫進 spec。
  - 範圍 3 加第三道檢查,要求 `--filter` 是 `FullyQualifiedName=` 精確比對。
  - 或在〈不做〉明記接受這個過寬並說明代價,同時改掉 S5、S11 範例讓它跟既有骨架一致。

### F3 範圍 3 / S4:生成的 C# 檔(EF Core `Migrations/`、`*.Designer.cs`、`*.g.cs`)沒有排除,一次遷移提交會讓推送前大量多擋
severity: major
blocking: 是。照字面實作,只要改到遷移檔,推送前就會要求處置幾十到幾百個存活點。

引句:「刪掉呼叫陳述:大括號裡、不是區塊唯一一句的呼叫陳述(含 `await` 開頭的);沒大括號的 `if`/`for` 本體不收。」

- spec 段落:範圍 4 的「刪掉呼叫陳述:大括號裡、不是區塊唯一一句的呼叫陳述」,加上範圍 3 的要求條件「改到的行裡有 C# 正式碼」。
  - 〈不做〉只記了 `#if DEBUG` 與測試檔判法的洞,沒提生成檔。
- 問題:EF 遷移的 `Up()` 是一排 `migrationBuilder.CreateTable(…);` 呼叫陳述,`*.Designer.cs`、`*ModelSnapshot.cs` 更多。這些行都會是刪陳述的選擇點。沒有任何條款會守它們,於是全部存活,推送要人處置。
- 佐證:
  - `file: scripts/lumos:68046` 的 `_COCHANGE_DEFAULT_EXCLUDE` 已把 `**/Migrations/**`、`**/*.g.cs`、`**/*.Designer.cs` 當生成檔排除,工具知道這件事。
  - `file: scripts/lumos:43646` 一帶的路徑篩選 `_kt_sit_path_ok` 呼叫的 `_stack_changed_ok`(定義在 `scripts/lumos` 的 `_stack_changed_ok`)沒有任何生成檔排除。
  - `choice.skip_dirs` 的 `_choice_skip_dir_ok`(`scripts/lumos:82000` 前後)規定最後兩段必須是 `src/<source set>`,寫不出 `Migrations/`,所以不能當逃生口。
  - spec 〈不做〉也說 C# 沒有對應 Kotlin 除錯版資料夾的排除設定。
- 建議:語言表的「測試檔的額外判法」旁加一欄「生成檔判法」。至少收 `Migrations/` 路徑段、`*.Designer.cs`、`*.g.cs`、`*.g.i.cs`、`*ModelSnapshot.cs`、`obj/` 這幾種。並補 S4 或 S10 案例:只改遷移檔時「不要求」,原因字樣為「改到的行沒有 C# 正式碼」。

### F4 範圍 5 / S10:字串內插的洞(`$"{a > b}"`)是程式碼,spec 與 S10 的「字串裡的運算子不被挑」互相矛盾
severity: major
blocking: 是。實作者得自己決定洞裡的運算子要不要挑,兩種選擇的行為與測試期望不同。

引句:「註解裡與字串裡的運算子 應 不被挑」

- spec 段落:S10「註解裡與字串裡的運算子 應不被挑」,預期值表同列寫「既有行為(註解與字串不挑),C# 沿用」。
- 佐證:實測 ast-grep 0.51.2 的 C# 剖析,`string P7(int a, int b) => $"{a > b}";` 與 `$"{(a > b ? "x" : "y")}"` 的洞都有 `binary_expression` 命中(`a > b`);逐字字串 `@"…multi a > b…"` 裡的文字沒有命中。
  - 以 Kotlin 模式剝字串(`_strip_c_comments(kotlin=True)`)時,這兩種 C# 字串都被整段清空。這是現有的 Kotlin 規則,實作若沿用,字串剝除與語法樹結果會互相矛盾。
  - 另外:spec 的語言表欄位列了「剝註解的做法」,卻沒寫 C# 那一列的值。現行呼叫點 `scripts/lumos:82075`(`_choice_changed`)與 `scripts/lumos:82733` 都寫死 `kotlin=True`。
  - 實測 `_strip_c_comments(kotlin=True, blank_strings=True, keep_length=True)` 的輸出,三種輸入都剝錯:
    - `var s = @"C:\dir\"; if (a > b) {`:行後半整段被吃成空白,`{` 也一起消失。
    - `$"{(c == '"' ? 1 : 0)}" + (a > b ? 1 : 0);`:字元字面值 `'"'` 在字串內被當成收尾引號,程式碼被剝掉。
    - `$"{(ok ? "y" : "n")}"`:洞裡的內層字串切錯,剩下 `"y"`、`"n"` 殘片。
  - 這份剝過的文字餵給 `_kt_sit_levels`(大括號深度)與 `_kt_sit_material`(往上找宣告)。後者用 Kotlin 的 `_KT_SIT_DECL_RE`,C# 的 `public async Task<int> Foo(` 不一定認得。
  - 後果是 `decl` 與判讀材料抓錯段落。目前只影響顯示與判讀材料,但 spec 完全沒提 C# 要用哪支剝字串、哪個宣告正規式。
- 建議:
  - S10 改寫成「洞裡的運算子照挑(它是程式碼);洞外的字串內容不挑」。
  - 語言表補「剝註解與字串」欄,寫明 C# 用哪一支。需要支援 `@"…"`(`""` 為跳脫、可跨行)、`"""…"""`、`$"…{…}…"`(洞內可含字串)、`'"'`。
  - 補「宣告正規式」欄,或在〈不做〉明說 C# 判讀材料退回前後各 20 行。

### F5 範圍 4:語法樹剖錯的範圍比 spec 寫的兩種形狀寬,「漏挑」的條件沒定義
severity: minor
blocking: 否。方向安全(只會少挑),但規則實作與樣本若照字面寫死兩個例子會漏防。

引句:「語法錯誤規則另收〈實測〉1 的兩種剖錯形狀,命中範圍重疊的選擇點略過。」

- spec 段落:〈實測〉1 與範圍 4「語法錯誤規則另收〈實測〉1 的兩種剖錯形狀」,預期值表 S7 的樣本是 `F(a < b, b > c)` 與 `(a) - b`。
- 佐證:實測 `F(a < b, c > d)`、`F(a < b, c > -d)` 一樣被剖成 `type_argument_list`(`< b, c >`),兩個比較都不命中。
  - 剖錯不看運算元是不是同一個變數,也不管第二個運算子後面接什麼。
  - 還有一個對照:`F(a < b, c > (b))` 剖成正常比較,所以「泛型誤判」取決於 `>` 後的 token。
  - 注意剖錯結果是 `type_argument_list` 節點,不是 `ERROR` 節點。若語法錯誤規則只收 `kind: ERROR`,抓不到。
- 建議:S7 樣本補 `F(a < b, c > d)`,並寫明語法錯誤規則是「`kind: type_argument_list` 且位置在一般呼叫的引數裡」,不要寫死兩個例子。

### F6 範圍 5:運算元是不是字串的判法,漏了 `$$"""`;頂層掃描對原始字串與跳脫的處理沒寫全
severity: minor
blocking: 否。後果是多出編不過的壞法,合批編譯會擋掉。

引句:「算頂層運算子時跳過字元字面值與帶跳脫的字串。」

- spec 段落:範圍 5「運算元以 `"`、`$"`、`@"`、`$@"`、`@$"`、`"""` 開頭都算」,「算頂層運算子時跳過字元字面值與帶跳脫的字串」。
- 問題:C# 11 的內插原始字串 `$$"""{{y}}"""` 以 `$$"` 開頭,不在列表內。`x + $$"""…"""` 會挑到 `+`→`-`,編不過。
- 佐證(實測 `_choice_top_level` / `_choice_top_prec`):
  - `'"""a"b""" + c'` 回傳頂層字 `'b'`、層級 99(應是 `+` 的 5),因為原始字串內含單個引號時引號配對錯位。
  - `'@"a\\" + c'` 回 `'@ + c'`,逐字字串尾端的反斜線不是跳脫。
  - `'"a\\"b" + c'` 現在回 `'b'`、99,spec 要修的是這條;逐字、原始、內插三種字串形式 spec 沒說掃法。
  - 也就是 spec 只說「帶跳脫的字串」,沒涵蓋 `@"…""…"`、`"""…"…"""` 與內插洞內再有字串。
- 建議:字串辨識改成語言表的「字串掃描」欄,用 C# 專用掃描(逐字、原始、內插各一支),並在 S10 補一筆 `$$"""` 與含單個引號的原始字串。

### F7 範圍 6:`load_platforms` 每次讀設定都會呼叫編譯指令推導,spec 沒要求輸入不合法時不丟例外
severity: minor
blocking: 否。但一旦丟例外,C# 專案的所有 lumos 指令都會連帶壞掉。

引句:「平台設定沒寫 `compile_check` 時的預設值現在只對 Android 的兩個 profile 為真,改成查語言表(C# 平台而且推得出編譯指令時為真)。」

- spec 段落:範圍 6「平台預設開:…改成查語言表(C# 平台而且推得出編譯指令時為真)」。
- 佐證:`file: scripts/lumos:6499` 的 `_platform_compile_flag` 目前對非 Android profile 在 `and` 的左邊就短路。改成查語言表後,`file: scripts/lumos:6514` 的 `load_platforms`(單平台分支約 `scripts/lumos:6547`、多平台分支約 `scripts/lumos:6573`)與 `_unseen_decl`(`scripts/lumos:87714` 起)都會對每個 `csharp-xunit` 設定呼叫新的 C# 推導函式。
  - 預設情形 `.lumos/config.json` 只寫 `{"test_profile":"csharp-xunit"}`、`run_cmd` 為 `None`,也要走這條。
  - 現有 Kotlin 的 `_choice_compile_cmd` 我實測對 `None`、數字 `5`、清單 `["dotnet","test"]`、空字串都回 `None`、不丟例外。C# 那支是新寫的,spec 沒要求同樣的保證。
- 建議:S11 補三個案例:C# 平台 `run_cmd` 缺、為清單、為數字,預期都回「推不出」且 `load_platforms` 不丟例外。

### F8 範圍 3:`TreatNoTestsAsError=true` 的檢查沒說比對方式
severity: minor
blocking: 否。後果是多擋一個本來能用的設定,擋下時訊息會講原因。

引句:「`run_cmd` 沒有帶 `TreatNoTestsAsError=true` 就擋下不跑(對不到測試時離開碼是 0,會被記成沒殺掉)。」

- spec 段落:範圍 3「`run_cmd` 沒有帶 `TreatNoTestsAsError=true` 就擋下不跑」,S6。
- 佐證:實測 `dotnet test --filter … -- RunConfiguration.TreatNoTestsAsError=True`(大寫 T)對不到測試時回離開碼 1,效果與 `=true` 相同。
  - 字面子字串比對會把它擋掉。
  - 同一道檢查若只找 `TreatNoTestsAsError=true` 子字串,放在 `--` 之前、放在 `--filter` 的值裡、或放在 `--settings` 檔案裡,都會得到不同結果。spec 沒定義。
  - `--no-build` 檢查同理:要不要排除出現在 `--filter` 值裡的 `--no-build` 字樣?
- 建議:寫明「按 shell 規則切詞,只看 `--` 之後的 token,大小寫不分比對 `RunConfiguration.TreatNoTestsAsError=true`」。`--no-build` 只看獨立 token。

## 逐節與逐類結論

- 白話、為什麼、PRIOR-ART、RETIRE-IF、實測、用詞:已讀。
  - 〈用詞〉的「宣告了 C# 測試平台」我對照 `_unseen_decl_cfg`(`scripts/lumos:87714`)與 `load_platforms`(`scripts/lumos:6514`)讀過:`platforms` 為陣列或空物件時兩邊都退回 `test_profile` 判法,大小寫錯的 profile 名不算宣告,與 S4 一致。
  - 無 finding;單一 profile 名是清單(不可雜湊)時,`_unseen_decl_cfg` 因 `except Exception` 回 None,但 `load_platforms` 會丟 `TypeError`。這是 Kotlin 路徑既有行為,不是這份 spec 造成,不列。
- 範圍 1、2:已讀,無 finding。語言表分流在共用函式內,與六個入口一致。
- 範圍 3:見 F2、F3、F8。生效日逐語言、同語言平台的條款沒有邊界問題。
- 範圍 4:見 F3、F5。
  - 乾節點、`#if` 兩分支:實測 `#if DEBUG … #else` 兩個分支的比較都命中,〈不做〉已說照挑,與 spec 一致。
  - 運算式本體成員 `=> a > b`、一行兩個運算子的 `a < b || c > (b)`、跨行 `a\n > b`、`x.Count<int>() > a`、可空 `?.` 都沒有誤命中泛型、lambda 的 `=>`,只有前述 `F(a < b, c > d)` 類剖錯。
  - 樣式比對 `is > 3`、switch 運算式 `> 3 =>` 不被當二元比較命中,與〈不做〉一致。
- 範圍 5:見 F4、F6。
  - 運算元優先序:`a ?? b`、`x is > 3`、`a & b`、`a << b`、`c ? a : b`、`x => x > 0` 的 `_choice_top_prec` 都回 0(一律加括號),方向安全。
  - `new List<int>()` 回 4(實際是主運算式),方向是多加括號,安全。
- 範圍 6:見 F1、F7。
- 範圍 7、8、〈不做〉、〈實務隱患〉、〈依據來源〉、〈舊否決比對〉、〈回退〉:已讀,無 finding。
  - 範圍 8 建議的 `--blame-hang-timeout` 與 F1 互相牽動,已併入 F1。

## 實務隱患風險類逐類

- 併發:無,spec 沒新增共用可變狀態,且以序列跑壞法。
- 效能:無新增。冷建置成本 spec 已承認要實機量。F3 的遷移檔會放大壞法數量,併入 F3。
- 資源釋放:無。我未實驗 dotnet 常駐建置伺服器,spec 已在〈實務隱患〉講明並建議 `MSBUILDDISABLENODEREUSE=1`。
- 回滾路徑:無新增,〈回退〉兩種方式與現有機制一致。
- 守衛面(多擋或漏擋):
  - 多擋:F3。生成檔未排除,一次遷移就擋;F1 的失效讓編不過壞法落到「跑不出結果」,多出人工處置。
  - 漏擋:F2。`~` 過寬讓非條款綁定的測試殺掉壞法。

## 總結

最嚴重 severity 是 major,共 4 條 blocking(F1、F2、F3、F4);另有 4 條 minor(F5、F6、F7、F8)非 blocking。
