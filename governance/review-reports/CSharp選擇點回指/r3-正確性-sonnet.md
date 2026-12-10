severity: major

審查範圍：`r3-snapshot.md` 全文，含預期值表與回退。已對照 `scripts/lumos` 與本機實驗。實驗用 ast-grep 0.51.2 和 dotnet 9.0.117，臨時目錄已用字面路徑刪除。實驗中沒有用 pkill 或 killall，也沒有留下程序。

## 一、發現

### F1 測試結果行的「完整名稱」遇到空白就截斷，會把別支測試的紅算成綁定測試殺掉

severity: major
blocking: 是。照字面做，會把「沒有需求守住」記成「殺掉」，這是 spec 自己說的最壞方向。
引句:「完整名稱**取 `Failed ` 之後到第一個空白或 `(` 之前(參數化測試括號裡的內容不算)」
- 位置：〈用詞〉測試結果行、範圍 3 的歸因規則、預期值表 S15。
- 場景：測試用 `[Fact(DisplayName = "Total is negative")]` 標在方法 `Total_Negative` 上，條款綁方法名 `Total`。
  - 篩選 `FullyQualifiedName~Total` 會連 `Total_Negative` 一起跑，因為篩選比的是類別加方法的完整名稱，不是顯示名稱。
  - 壞法只弄紅 `Total_Negative` 時，輸出的結果行是 `Failed Total is negative [1 ms]`。
  - 照 spec 取名字到第一個空白，得到 `Total`。最後一段等於綁定名，又只有一個不同名稱、也沒有兩支以上測試檔的弱證據條件，所以判成強殺。
  - 實際紅的是 `Total_Negative`，綁定的 `Total` 還是綠的。
- 佐證：我在 xunit 小方案上實測，`DisplayName = "Total price is wrong"` 的測試印出 `Failed Total price is wrong [1 ms]`，沒有命名空間和類別。
- 預期值表 S15 沒有任何空白名稱的列。
- 缺口：「完整名稱」的定義沒有排除不含 `.` 的名稱。

### F2 `?.` 的壞法沒法沿用現有「安全呼叫符」錨點與編輯

severity: major
blocking: 是。範圍 5 的 `a?.M()` 換成 `a!.M()`（S9）照字面實作不出來，spec 也沒給替代做法。
引句:「安全呼叫 `?.` 的壞法是換成 `!.`;非空斷言樣板是 `$A!`」
- 位置：範圍 4 規則寫法、範圍 5 第一條、S9。
- 問題：
  - 範圍 4 要求「空值」列用帶外框程式的樣式寫、並帶回 `$A`、`$B`。實測這樣的規則，命中節點是整個 `conditional_access_expression`，從接收者開頭起算。
  - 例：`a?.M` 的命中範圍是 28 到 32，`?.` 落在 29 到 31，`$A` 是 `a`，`$B` 是 `M`。
  - `?` 是匿名記號。我試了 `kind: "?"` 與 `regex` 兩種寫法，這版 ast-grep 都拒收，所以無法直接命中 `?.` 本身。
- 現有做法對不上，兩處都不能用：
  - file: `scripts/lumos:82242`（`_choice_anchor`）的「安全呼叫符」錨點只認 `b.startswith(b"?.", hit["s"])`，也就是命中節點本身要從 `?.` 開頭。Kotlin 的 C-33 規則命中的是從 `?.` 開頭的 `navigation_suffix`。
  - file: `scripts/lumos`（`_choice_anchor_edits`，「安全呼叫符」那段，緊接 `_choice_anchor` 之後）的編輯只認 `tpl == "!!."`，做法是把 `?.` 換成 `.`，再在前一個非空白字元之後插 `!!`，不是單純字面替換。
  - 「`NUL` 類」的運算子錨點寫死比 `?:`。spec 只說把它參數化成 `??`，不涵蓋 `?.`。
- 後果：照「沿用現有編輯函式、語法差異靠參數」實作，`?.` 那一列產不出任何候選壞法，也沒有警告。
- 缺口：spec 沒定義 C# 的 `?.` 錨點，要從 `$A` 結尾跳過空白與註解後找 `?.`，也沒定義編輯做法。

### F3 引號不成對的 `run_cmd` 沒法建在 `_detekt_walk_segments` 上偵測，有效的 shell 反而被悄悄放過檢查

severity: major
blocking: 是。範圍 3 說「建在共用切段函式上、不另寫」，同一條又要求切不開就擋下。兩句靠這支函式同時成立做不到。
引句:「`run_cmd` 缺、是清單或數字、或有一行切不開(例如引號不成對):擋下不跑、離開碼 2 加原因,不丟例外。」
- file: `scripts/lumos:44613`（`_detekt_walk_segments`）呼叫 `_detekt_split_segments`，後者回 None 時走 `if segs is None: continue`，悄悄跳過那一行，沒有任何訊號傳出來。
- 實作者只呼叫 walk，就偵測不到「切不開」。S6 的「引號不成對 → 離開碼 2」測試會紅。
- 反方向的洞（用 shlex 剛好切不開的例子，不是引號不成對）：`dotnet test --no-build --filter X # don't`。這行 shell 完全合法，但 shlex 因為 `'` 切失敗。
  - 現在這行會被當成「沒有 dotnet test 段」，`--no-build` 檢查被繞過。
  - `--no-build` 會讓編不過的壞法拿舊 dll 跑出綠燈，記成存活。
- 另外 `bash -lc '…'` 也不被展開，同樣繞過檢查。
- 要嘛要求另行逐行呼叫 `_detekt_split_segments` 判成敗，要嘛要改 walk 的回報方式。spec 兩者都沒選，改 walk 還會牽動 detekt 判定。

### F4 歸因、暖身、逾時、編不過偵測的適用範圍，範圍 3、範圍 6 與回退、S17 互相對不上

severity: major
blocking: 是。字面實作會讓既有 C# 專案的一般 guard kill 與合約殺傷力退步。
引句:「額外的四個環境變數、基準跑兩次、開跑前檢查、結果行歸因、數總結行——都只在選擇點這條路、只對語言表的 C# 那一列生效」
- 位置：〈回退〉第二段對上範圍 3「C# 平台的歸因換成」與範圍 6「C# 平台量基準時…跑兩次」。
- 範圍 3、範圍 6 的歸因、暖身、逾時算法、編不過偵測，都用「C# 平台」描述，沒有限定在選擇點這條路。〈回退〉卻說都只在選擇點這條路。S6、S17 只對四個環境變數與開跑前檢查寫了「一般 guard kill 不做」。
- file: `scripts/lumos:29294`（`cmd_guard_kill`）是共用函式，下面幾條路都走它：
  - 一般 `guard kill`、kill-add、合約殺傷力：source 為 None 或 `situation-rule`，不帶 `_CHOICE_KILL_GATE`。
  - `choice-kill`：用 `source=_CHOICE_KILL_GATE`。
  - `situation-rule --point`（file: `scripts/lumos:81282`）：source 不是 `_CHOICE_KILL_GATE`，spec 卻要它帶環境變數與檢查。
- 問題：不能靠 `source` 或 `hk.on` 單一鍵分流，需要新參數，spec 只在 `_kill_run` 規定了環境變數那一個。
- 後果：若以「平台 profile 是 csharp-xunit」判斷，一般 guard kill 就會套新的結果行歸因，但沒有英文環境變數。
  - 在 zh-TW 機器上輸出是 `失敗 Shop.X [..]`，我實測 `DOTNET_CLI_UI_LANGUAGE=zh-TW` 確實如此。
  - 結果是每個殺掉都變成弱證據，一般 guard kill 會全面退步成 rc1。
- 缺口：要寫明兩條路的分流依據，並對 `situation-rule --point` 補一個分流鍵。

## 二、minor（三條）

### F5 「基準跑兩次」與「只暖身一次」互相矛盾

severity: minor
blocking: 否。實作者會自己挑一邊，最多 S17 的測試寫錯，不會做出壞系統。
引句:「每個隔離工作樹、每個平台只暖身一次(那個工作樹第一次要量這個平台的基準時);之後的基準照現在各跑一次。」
- 範圍 6 前一條寫「C# 平台量基準時,同一條基準指令跑兩次」，S17 也寫「C# 平台量基準時同一條指令 應 跑兩次」。
- file: `scripts/lumos:29466` 附近的基準是按測試指令快取的，一個工作樹裡綁了兩支測試就有兩條基準指令。照 S17 字面，第二支測試的基準也要跑兩次。
- 範圍 6 的「只暖身一次」是另一個結論，兩邊給的次數不同。

### F6 「同一個測試名出現在兩支以上測試檔」比對的是任何字詞，不是方法宣告

severity: minor
blocking: 否。方向是多弱、不是多殺，使用者改綁 `類別.方法` 就能解。
引句:「只綁方法名而這個名字在測試碼裡出現在兩支以上的測試檔時(用 `_choice_test_blobs` 找守的測試所在檔的結果:它本來就把同名的檔全收)」
- file: `scripts/lumos:83328`（`_choice_test_blobs`）用 `git grep -z -o -w -F` 找測試名，只要出現這個字就算，不分宣告或使用。
- 例：`order.Total` 在 `CartTests.cs` 與 `OrderTests.cs` 兩處都被斷言引用，綁方法名 `Total` 就一律弱證據。
- S15 的預期值表寫成「兩支測試檔都有這個名字」，語意比實作窄，實作會比預期值表多出很多弱證據。
- 還有一個沒定義的分支：`_choice_test_blobs` 查不完時回 `_CHOICE_TESTS_UNKNOWN`，spec 沒說這時要算弱還是不算。

### F7 `run_cmd` 帶 `-v q` 時沒有任何結果行，歸因永遠失敗，開跑前檢查沒擋也沒提示

severity: minor
blocking: 否。方向是全部落到弱證據、要人處置，不會記錯成殺掉。
引句:「輸出裡認不出任何測試結果行時,也是沒有歸因的弱證據。」
- 實測 `dotnet test -v q --filter ...`：只印 `[xUnit.net ...] Shop.OrderTests.Total [FAIL]` 與總結行，沒有 `  Failed X [ms]` 那種結果行。`-v m` 與 `--nologo` 則有。
- 帶 `-v q`（想壓噪音的常見寫法）的專案，每個壞法都會記成弱證據、`killed_unattributed`，弱證據訊息卻只說「建議 run_cmd 加 filter」，與實際原因無關。
- skill 清單與開跑前檢查都沒提 verbosity。REVISIT 那條是日後量比例，不是現在擋。

## 三、各節與新機制核對

- **基準跑兩次與逾時算式**：S17 三組數字（40/2/20→40、剩 30 秒→30、3/2/20→20）和算式一致。已讀，除 F5 外沒有 finding。
- **數總結行**：實測 `Failed!  - Failed: 1, Passed: 1, Skipped: 0, Total: 2, ...` 的形狀與 spec 描述相符。崩潰（堆疊溢位）時沒有結果行也沒有總結行，會落到「數不到測試」。結果是記跑不出結果，方向安全，只是原因文字「篩選對不到…」對崩潰是誤導，我不另列。
- **編不過偵測**：實測錯誤行是 `/…/Vm.cs(2,69): error CS0029: … [/…/T1.csproj]`，沒有 `(行,欄,行,欄)` 寬格式，與樣式相符。已讀，無 finding。
- **結果行解析**：除 F1 的空白截斷外，`Failed Shop.OrderTests.Th(x: 1) [< 1 ms]` 這種參數化寫法的取名正確。
- **四個環境變數**：`DOTNET_CLI_UI_LANGUAGE` 確實決定輸出語言，實測 zh-TW 會本地化。被刪掉英文變數時歸因整個失效，這是 F4 的後果依據。
- **測試檔與產生檔判法、換行規則**：已讀，無 finding。
  - BOM 開頭的 `.cs` 在 ast-grep 能掃，位移是位元組，一致。
  - `_kt_sit_read_many`（file: `scripts/lumos:43760` 附近）本來就把 CRLF 轉成 LF。
- **條款讀取端認 `類別.方法`**：已讀，無 finding。
  - 實際判條款存不存在的 `_classify_test_refs` 已經認 `Class.Method`（file: `scripts/lumos:77960`）。
  - 要補的只有 `_classify_one`（file: `scripts/lumos:26372`）。spec 說「守的測試也經它」，對推送閘走的 `clause_bindings` 不一定精確，但補了不傷。
- **風險類**（併發、效能、資源釋放、回滾、守衛面）：
  - 併發：只有 F4 的分流缺口。`choice_kill.parallel` 設大於 1 時，C# 每份子程序各自暖身、各自冷建置，spec 沒提；預設是 1，不算 finding。
  - 效能：基準跑兩次與壞法逾時取暖身耗時，spec 已承認取捨。
  - 資源釋放：傾印與崩潰傾印由開跑前檢查擋，實驗也確認 `--blame-hang-dump-type none` 沒留傾印。
  - 回滾：〈回退〉寫了兩種退法，無缺口。
  - 守衛面（多擋或漏擋，與把編不過當成殺掉）：F1 是會把別支的紅算成強殺的漏擋方向。編不過只靠錯誤行樣式判、不靠離開碼，實測樣式成立，這一條判對。F7、F6 是安全方向的多弱。

## 四、七個圖譜節點的判斷

- **Systems/kotlin規則包**：不破壞。Kotlin 規則包與型錄不改，列號前綴搬進語言表不改值。唯一影響是 CRLF 寫檔保留，spec 已明寫，且 S18 守 LF 位元組不變。
- **Systems/guard-kill**：有條件地不破壞。
  - 「rc 優先序」合約要求 survived→1、drifted/abort/error→2、弱證據不放行。C# 的「數不到測試」與「編不過」要映射到既有判定值，spec 沒指明映射，實作者需自己選。
  - 若映射成弱證據或 error，優先序不變。
  - 若實作成 `survived` 且沒帶弱證據旗標，就會破壞「弱證據不放行」。這個映射缺口併入 F4 的修補即可。
  - 「`--json` 成功時 stdout 恰一行 JSON」合約：spec 要求的提醒都寫成標準錯誤，不破壞。
- **Systems/規格閘**：不影響。`_classify_one` 只對 C# 平台加 `類別.方法`，Kotlin 與其他平台結果不變。
- **Systems/test-profile-multiplatform**：不影響。`_platform_compile_flag` 對非布林仍丟 ValueError。C# 原本預設就是 false，只有明寫 `true` 的專案行為會變，spec 已列。
- **Systems/pitfalls-code-loop**：不影響。通過代碼審前的預判改成「宣告語言表任一語言才不放行」，與推送前共用同一份判定。
- **Systems/test-guard**：不影響。誠實層改查「選擇點實際看的語言」，Kotlin 照舊算看過，C# 只在宣告且生效時才算。
- **Systems/bound-tests-gate**：不影響。「綁的測試懸空或證不出跑過則擋」合約不變。C# 的 `OrderTests.Total` 從「懸空」變「真綁」是預期修正。`_run_bound_tests` 不帶四個環境變數，不受影響。

最嚴重 severity 是 major，blocking 共 4 條（F1、F2、F3、F4）。
