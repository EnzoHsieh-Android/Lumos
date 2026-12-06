severity: major

## 範圍與做法

我讀完 r3-snapshot.md 全文(總則、範圍 1 至 8、不做、實務隱患、S1 至 S18 與預期值表、回退)。查證用 dotnet 9.0.117 加 xunit 2.9.2、ast-grep 0.51.2 的真實輸出,加上 scripts/lumos 的程式。沒有改 repo,臨時目錄已用字面路徑刪除。

白話一句:這份設計大方向站得住,但歸因規則寫得比真實輸出窄,有幾個會讓「其實有守」的行永遠變成弱證據,還有一處範圍寫法互相矛盾。

## Findings

### 1. 範圍 3 與 6、S15、〈回退〉對生效範圍說法互斥
severity: major
blocking: 是。實作者無從判斷歸因、數總結行、暖身是只在選擇點這條路,還是整個 C# 平台都生效。
引句:「都只在選擇點這條路、只對語言表的 C# 那一列生效」
- 〈回退〉說結果行歸因、數總結行、基準跑兩次「都只在選擇點這條路」。
- 範圍 3 寫「C# 平台的歸因換成」,範圍 6 寫「C# 平台…量基準時,同一條基準指令跑兩次」,S15 的輸入也只寫「C# 平台」,沒有路徑限定。
- 只有環境變數在 S17 明寫「合約測試閘與一般的破壞測試指令…應不含」。
- file: `scripts/lumos:29467`、`scripts/lumos:29514`、`scripts/lumos:29532`。基準、逾時算式與 `_kill_attribute` 都在 `cmd_guard_kill` 裡,一般的 `guard kill` 也共用。
- 實作者若照平台來做,一般 guard kill 的 C# 平台歸因會悄悄改成只認結果行。
- 這等於動到 guard-kill 節點「八態、killed 要歸因到綁定測試」的語意,而 S15 沒有一列守「一般 guard kill 對 C# 不變」。

### 2. `-v q` 讓所有紅燈都變成弱證據,四道開跑前檢查沒擋
severity: major
blocking: 是。照字面做,帶 quiet 的專案每個殺掉都記成弱證據,推送前每行都要人處置。
引句:「輸出裡認不出任何測試結果行時,也是沒有歸因的弱證據。」
- 實測 `dotnet test T --no-build -v q`:只剩 `[xUnit.net ...] Shop.OrderTests.Gen [FAIL]` 和總結行 `Failed!  - Failed: 5 ...`,沒有任何以 `Failed ` 開頭的結果行。`-v m` 則仍有結果行(實測一行)。
- 範圍 3 的檢查只擋 `--no-build`、`--no-restore`、掛住傾印、崩潰傾印。〈用詞〉的測試結果行定義在 quiet 下拿不到資料,skill 的建議清單(範圍 8)也沒提 verbosity。
- 弱證據的原因訊息只講「認不出結果行」,使用者看不出是自己的 `-v q` 造成。
- 建議:不要靜默降級,加一道檢查或在訊息裡點名 verbosity。

### 3. 結果行的完整名稱比對漏了三種真實形狀
severity: major
blocking: 是。spec 推薦的「綁 `類別.方法`」在這三種形狀下永遠對不上,或在條款端被判懸空。
引句:「完整名稱等於它、或以 `.` 加它結尾,才算這支測試紅了」
- 巢狀類別:實測結果行是 `Failed Shop.OrderTests+Nested.Total [6 ms]`。它以 `+Nested.Total` 結尾,不是 `.Nested.Total`,所以綁 `Nested.Total` 永遠無歸因。S15 沒有一列涵蓋。
- 泛型類別:結果行是 ``Failed Shop.Outer`1.G [1 ms]``,同樣不在 S15 的例子裡。
- 非 ASCII 名稱:條款端要重用 `_dotted_ident`,而它用的 `_DOTTED_IDENT_RE` 只收 ASCII(file: `scripts/lumos:27619`)。
  - 綁 `OrderTests.計算總額` 會被判成非 `類別.方法`,`_classify_one` 照整串查,結果是懸空。
  - 這正是範圍 3 自己說要避免的「悄悄走到沒有測試守」。
  - 工具本身明確支援中文測試名(file: `scripts/lumos:6700` 附近 `_test_name_boundary_re` 的註解)。
- DisplayName 反方向:`[Fact(DisplayName="my named test")]` 的結果行是 `Failed my named test [< 1 ms]`。
  - 完整名稱取到第一個空白,得到 `my`。
  - 反過來,DisplayName 是 `Total with discount` 的別支測試紅了,會得到 `Total`,被算成綁 `Total` 的殺掉。
  - 這是 spec 自己說的最壞方向。條件是那支測試的完整名稱含 `Total`,才會被篩選一起跑到。
- `_classify_one` 的參數只有平台名,spec 沒說它怎麼知道某平台是 C#。

### 4. 「同名出現在兩支以上測試檔」算的是字面出現,不是定義
severity: major
blocking: 是。方法名跟領域屬性同名時,綁定永遠是弱證據。
引句:「不管輸出紅了幾個,一律當弱證據,訊息請使用者改綁 `類別.方法`」
- spec 指定用 `_choice_test_blobs`。它是 `git grep -z -o -w -F` 找整個字,收的是所有含這個字的測試檔(file: `scripts/lumos:83344` 以下)。
- 因此 `Assert.Equal(10, order.Total)` 這種用法,會讓綁 `Total` 的方法名在每一支碰到 `.Total` 的測試檔都「出現」。
- 回傳值是 oid 用 `+` 接起來的字串,或 `_CHOICE_TESTS_UNKNOWN`。spec 沒說怎麼從裡面數檔數,也沒說 UNKNOWN 時算幾支。
- S15 該列寫「兩支測試檔都有這個名字」,沒有區分定義與提及。

### 5. 非 UTF-8 的 C# 檔,spec 只管換行、沒管編碼
severity: major
blocking: 是。C# 編譯器吃得下 CP950、Big5、UTF-16,Kotlin 不行。
引句:「還原一律寫回原始位元組,還原後跟原檔逐位元組相同,混用換行的檔也是」
- 讀檔端 `raw.decode("utf-8", "replace")`(file: `scripts/lumos:43757`)把非 UTF-8 位元組變成 U+FFFD。
- 套壞法的讀檔是嚴格 `open(target, encoding="utf-8")`,而且只接 `except OSError`(file: `scripts/lumos:29483`),`UnicodeDecodeError` 不會被接住。我沒有跑完整流程,只依程式字面判斷。
- 寫檔 `open(target, "w", encoding="utf-8")`(file: `scripts/lumos:29507`)。若字串字面值在壞法前就被改寫,斷言字串的測試會在壞法生效前紅,被記成殺掉。
- 這與範圍 5 的 CRLF 問題同形,spec 只修了換行。

### 6. 內插字串「連洞整段當字串」在洞裡有引號時做不到,行尾終止規則沒寫
severity: major
blocking: 是。⚠ 我判不準實作會不會吞檔,因為 spec 沒寫行尾終止規則。
引句:「內插字串連洞一起整段當字串(見〈不做〉)。」
- 輸入:`var q = $"{s.Replace('"', ' ')}";`,下一行 `if (a > b) {`。這句我用 dotnet 9 實際建置,Build succeeded。
- 引號個數是奇數。剝字串的掃描器若不認洞,會在字元字面值 `'"'` 的引號收尾,最後的 `"` 再開出一個沒收尾的字串。
- 〈不做〉只說「少檢查」,但「整段當字串」本身需要認得洞的巢狀才找得到收尾,兩句互相不成立。
- 範圍 5 的「一般字串(反斜線跳脫)」沒寫沒收尾時是否在行尾收。
  - 現有 `_C_STRIP_PAT` 是行尾收,Kotlin 的 `_KT_STR_STOP` 含 `\n`。
  - 若 C# 版沿用多行語意,後面整檔都被當字串。
- 後果是改到的行被剝成空白,「改到的行沒有 C# 正式碼」,推送前不要求,屬於靜默漏擋。
- S10 只有洞裡沒有引號的例子。

### 7. 語法樹剖錯的形狀不只 `(a) - b`
severity: minor
blocking: 否。方向是少檢查,spec 已承認,但「兩種形狀」的宣稱不準。
引句:「轉型運算式的運算元是負號一元式(`(a) - b` 被當成轉型)」
- 實測 ast-grep 對 `(a) + b`、`(a) * b`、`(a) & b`、`(x) - (y)`、`(a.B) - 1`、`(a[0]) - 1` 都產生 `cast_expression`,沒有 `binary_expression`。`(a) | b`、`(a) / b`、`(a) < b` 則正常。
- 規則只收負號一元式,`+`、`*`、`&` 三種不會進語法錯誤規則,靜默漏挑。

### 8. `using` 不算改到的行,寫的是「帶點的名稱」
severity: minor
blocking: 否。
引句:「`using 命名空間;`(`using` 後面只有一個帶點的名稱就接分號)」
- `using System;`、`using Xunit;` 沒有點。字面讀會把它們當成正式碼。
- 新增這種行可能讓整支檔被算成「改到 C# 正式碼」。S10 只測 `using System.Linq;`。

### 9. 常見的 `dotnet build && dotnet test --no-build` 被擋,理由在這個形狀下不成立
severity: minor
blocking: 否。使用者去掉旗標就能跑,但這個擋法不是 `--no-build` 的理由本身。
引句:「①`--no-build`(編不過的壞法會拿上一次的舊 dll 跑出綠燈,實測)」
- `_detekt_walk_segments` 切段後不保留 `&&` 或 `;` 的分隔符(file: `scripts/lumos:44613`)。
- 前面有 `dotnet build &&` 時,建置失敗就不會跑 test,舊 dll 不會被用到,但同一規則會擋下。
- 若要區分 `&&` 與 `;`,切段函式做不到。

## 其餘逐項判斷

**範圍 3 的 `bash -lc` 繞過**:`_detekt_walk_segments` 只展開恰好是 `-c` 的 `sh`、`bash`、`zsh`。`bash -lc` 的段整段被丟掉,等於不檢查。我判這是 spec 已寫的「看不到選項就照跑」範疇,不列。

**四個環境變數**:`DOTNET_CLI_UI_LANGUAGE=en` 實測有效。在 `LANG=zh_TW.UTF-8` 下不設會印出「失敗 …」「總計」,設了就是英文結果行。

**`--blame-hang-dump-type`**:實測 `None` 大寫會被 dotnet 拒收,spec 寫小寫 `none` 正確。舊式 `--blame:"CollectHangDump;..."` 在 .NET 9 不能用,不是繞過路徑。

**設定檔壞法**:空物件、`platforms` 是陣列、profile 名大小寫不同,和 `_unseen_decl_cfg` 與 `load_platforms` 現有行為一致,已讀,無 finding。

**其他已讀、無 finding**:
- 基準與逾時算式:S17 的三個算例(40s、30s、20s)和範圍 6 一致。
- BOM:帶 BOM 的檔 ast-grep 行號正確。
- `#if`/`#else`:兩個分支都命中,spec 的〈不做〉已承認會多擋,放行處置即可。
- 泛型、lambda、`=>`、`is > 3`:實測符合 S7 與 spec 描述。
- CRLF 讀入端已正規化成 LF(`_kt_sit_read_many` 的 `.replace("\r\n","\n")`),spec「比對用正規化文字」與現況一致。

**圖譜鏡頭**:
- `Systems/guard-kill` 的 JSON 純度合約:新增的提醒走標準錯誤,「離開碼 2 早退不印 JSON」本來就在合約範圍外,不影響。
- `Systems/guard-kill` 的 rc 優先序合約:歸因與暖身的範圍若落到共用的 `cmd_guard_kill`(finding 1),要補測試證明弱證據仍不放行,否則可能破壞「弱證據不放行執行錯誤」。
- `Systems/bound-tests-gate`:改 `_classify_one` 後,C# 的 `類別.方法` 由懸空變為 bound,會改變該閘擋與不擋的結果,屬預期改動;但 finding 3 的 CJK 與巢狀形狀仍會被判懸空。
- `Systems/kotlin規則包`:新增規則包不碰 Kotlin 規則包的檔,其合約不受影響。

**實務隱患**(此計劃命中的風險類):
- 併發:前一次建置留下的編譯伺服器,已由三個環境變數處理。
- 效能:基準跑兩次,真實專案耗時待實機驗收。
- 資源釋放:傾印檔由開跑前檢查擋。
- 回退:〈回退〉與範圍 3 的範圍寫法矛盾,即 finding 1。
- 守衛面:finding 2 與 3 是多擋方向,finding 5 與 6 是漏擋方向。

最嚴重 severity:major。blocking 共 6 條(findings 1 到 6),minor 3 條。
