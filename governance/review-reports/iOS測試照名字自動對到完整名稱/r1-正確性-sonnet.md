severity: blocker

## F1 停用或跳過造成的結束碼 2,在殺傷力驗證會判成「抓到了」(強證據)
severity: blocker
blocking: 是,照字面實作會讓守不住任何東西的測試被蓋章為有殺傷力。

引句:「合約測試閘照舊判紅並印原因,殺傷力驗證的基準不是綠就中止——兩邊都不用改。」

1. 規格只想到基準階段,沒想到改壞後的階段。
2. 重現:自造 Swift 套件,XCTest 寫成 `if price != 1 { throw XCTSkip("x") }`。基準通過。把正式碼改成 `price = 2` 後,`test-without-building` 結束碼 0,結果檔通過 0、跳過 1。
3. 照規格,轉接指令這時回 2。`cmd_guard_kill` 看到 `m_rc != 0`,就走 `_kill_attribute`。
4. `_KILL_FAIL_MARKS` 含 `FAIL`,比對時先轉大寫。Xcode 在跳過行下面第二行印 `Executed 1 test, with 1 test skipped and 0 failures`,`failures` 含 `FAIL`。
5. 我把實跑的輸出加上固定開頭那一行,丟給現行的 `_kill_attribute(out, "testSkipsOnMutant")`,回傳 `(True, …)`,也就是判 `killed`,不是弱證據。
6. 直接寫 `xcodebuild` 時結束碼是 0,會判 `survived`(正確)。所以這個假陽性是轉接指令帶進來的。
7. 同一條路也吃得到「改壞後名字沒對到、清單或結果檔讀不懂」這些回 2 的情況。這幾種會落在 `killed` 或 `killed_unattributed`,兩者都不是「沒跑成」。
8. 修法方向:殺傷力驗證看到固定開頭那一行時記 error(沒跑成),不做歸因。驗收要加改壞後跳過的案例。

file: `scripts/lumos:35877` `_KILL_FAIL_MARKS` 含 `FAIL`。
file: `scripts/lumos:36721` `m_rc != 0` 就歸因,結束碼 2 沒有特例。

## F2 同名多支時「一支通過就回 0」,綁定的那支停用也判綠
severity: major
blocking: 是,合約守衛假綠,且違反本案自己要補的洞。

引句:「讀結果檔的摘要:通過 0 支就回 2;有通過也有跳過時印一行提醒、回 0。」

1. 重現:`struct A { @Test(.disabled("off")) func testPay() {…會失敗…} }` 加 `struct B { @Test func testPay() { #expect(true) } }`,合約綁 `testPay` 意指 A。
2. 列舉清單兩支都在 `enabledTests`。兩支都給 `-only-testing` 實跑:結束碼 0,結果檔 `passedTests 1`、`skippedTests 1`,輸出有 `Test run with 2 tests in 2 suites passed`。
3. 照規格回 0。`_ran_evidence_check` 對這份輸出回 `(True, '')`,合約測試閘判綠。
4. 規格閘對 swift 讀不出支數(n 是 None),同樣判綠。殺傷力基準也是綠。提醒行只在輸出裡,沒有人讀。
5. 同形的另外兩條路:
   - 綁定的那支被測試計劃關掉(在 `disabledTests`),另一模組有同名的一支:只跑另一支,回 0。S4 只處理「只在」關掉清單的情況。
   - 綁定的那支是 `private func test…` 或帶參數的 XCTest(清單不列),另有同名的一支:只跑別支,回 0。
6. 本 repo 已有先例:C# 的 `_choice_cs_no_result` 規定同名跨類別要全部執行過才算數。
7. 預期值表「通過 2、跳過 1 → 回 0,理由是有一支真的守著」不成立:守著的那支不一定是合約指的那支。`Issues/停用的Swift測試會被當成跑過` 的 `[不適用:]` 宣稱用轉接指令就沒這問題,這句在同名情況下是錯的。
8. 修法方向:選到兩支以上的不同類別且有任何跳過,或任何同名項在 `disabledTests`,就回 2 並列出是哪幾支。

file: `scripts/lumos:36129` C# 同名要全部執行過的現行判法。

## F3 反引號名稱進了認法,套件的 `swift test --filter` 會跑到別支並判綠
severity: major
blocking: 是,放寬認法後出現現在沒有的合約假綠。

引句:「`swift test` 的篩選對不到反引號名稱(列出的名稱帶反引號),照舊判證不出;要綁這種測試就用轉接指令。」

1. 這個宣稱對含正則字元的名稱不成立。
2. 重現(Swift 6.4.4):``@Test func `pay a|b`() { #expect(price == 2) }``(必定失敗)加 `@Test func otherb() { #expect(true) }`。
3. 跑 `swift test --filter '[./]pay a|b(\(|$)'`,這是 init 提示的套件指令代入後的結果。`|` 把樣式切成兩半,第二半 `b(\(|$)` 選到 `otherb()`。
4. 實際輸出是 `✔ Test run with 1 test in 0 suites passed`,結束碼 0。合約測試閘有跑過的證據,判綠;綁定的那支根本沒跑。
5. 現行樣式的名稱只收 `[A-Za-z_]\w*`,這種名字綁不上(判偽證據)。所以是範圍 5 帶進來的。`_test_name_ok` 不擋 `|`。
6. swift 平台沒有設 `name_filter`,走 `ident`,不跳脫、不做撞名檢查。
7. 修法方向擇一:`{method}` 進 swift 篩選前做正則跳脫;或含正則字元的名稱在直接跑 `swift test` 時判證不出。並加對應條款。

file: `scripts/lumos:35473` `_name_filter_escape` 只對 regex 型平台跳脫。
file: `scripts/lumos:46354` `_SWIFT_PKG_SKELETON_RUN_CMD`。

## F4 「沒跑成」併進環境表,推送閘不再記逃逸,原因也被蓋掉
severity: major
blocking: 是,照字面實作會漏掉下游抓到的洞,規格沒有提到這個連帶效果。

引句:「`_ENV_MISSING_EVIDENCE` 加 `swift-xctest` 一列,樣式就是那個固定開頭(錨在行首)。」

1. `_ENV_MISSING_WHYS` 是由 `_ENV_MISSING_EVIDENCE` 各列的 `why` 自動組成的,加一列就自動進去。
2. 推送前的規格閘判 `real = real or (why not in _ENV_MISSING_WHYS …)`。沒過的全是這類時照擋,但不呼叫 `_auto_escape`。
3. 失敗情境:風險低計劃留痕後,有人給綁定測試加 `.disabled`,或測試開始丟 `XCTSkip`,或被測試計劃關掉。推送時轉接指令回 2,被當成「環境沒跑起來」,逃逸帳不記。這些是程式改動造成的,正是下游抓到的洞。
4. 一列只有一句固定的 `why`,規格沒定義它寫什麼。規格閘的 weak 列只印 `why`,所以「名字打錯、全部跳過、清單讀不懂」三種在規格閘看起來一樣,S4 要求講出的種類到不了使用者眼前。
5. 修法方向:只有「工具或環境」那幾種(找不到 Xcode、清單或結果檔讀不懂)進環境表。「沒對到、全部跳過、被關掉」另走一種 weak,不併進 `_ENV_MISSING_WHYS`。

file: `scripts/lumos:98799` `_ENV_MISSING_WHYS` 自動收各列的 `why`。
file: `scripts/lumos:19595` 推送閘的逃逸判斷。

## F5 方案名或目的地打錯,規格閘仍判成新行為的紅
severity: minor
blocking: 否,直接寫 `xcodebuild` 時現在就是這樣,不是本案帶進來的退步。

引句:「結束碼非 0 就原樣回那個結束碼——編譯失敗照舊算紅。」

1. 實測節寫明方案名打錯、找不到目的地時結束碼非 0、沒有輸出檔。這時沒有固定開頭。
2. swift 沒有 `count_re`,`_run_no_result` 回 False。規格閘會判紅,當成「新行為還沒做」放行。
3. S5 只說「斷言失敗與編譯失敗照舊判紅」,沒講設定錯怎麼判。建議寫明:要嘛承認是已知限制,要嘛在列舉失敗且沒有任何編譯錯誤行時印固定開頭。

## 各節核對
- 白話、名詞、需求原話、不做(除 F3)、回退:已讀,無其他 finding。
- 實測:列舉結果與跳過的數字我在 Mac 上用套件重現,與表一致。21 個專案的語料數字沒有重跑。
- `{LUMOS}`:已讀,無 finding。`_posix_fill_in_quote_context` 對 `shlex.quote` 過的詞能正確追引號狀態。
- 認測試的樣式:除 F3 外無 finding。重寫後的正則還不存在,耗時沒有辦法驗。
- S7:`t_swift_init_run_cmd_package_vs_xcode` 現在斷言預設是 `xcodebuild` 骨架,實作時要改期望值,屬預期。

## 實務隱患逐類
- **併發**:同一建置資料夾同時建置會失敗並判紅,無假綠。
- **效能**:列舉多花幾秒。單支逾時 180 秒現在要包含列舉加執行,大 App 沒量過,交 S10。
- **資源釋放**:逾時時 `_kill_run` 用 `SIGKILL` 收整個程序群組,轉接指令的清理段不會執行,暫存結果檔會留下。規格寫的「跑完刪」在逾時這條路不成立,屬文件精度。
- **回滾**:回退節已寫舊版找不到子命令會判紅,無其他。
- **相容**:見 F3。
- **安全**:以參數清單呼叫,不經殼層,無。
- **守衛面**:見 F1 到 F4。

## 圖譜節點逐條
- `Issues/停用的Swift測試會被當成跑過`:`[不適用:]` 的宣稱被 F2 打破。
- `Issues/Swift測試有兩成多認不出來`:範圍 5 是在處理它。該篇說「不會假綠」,放寬後要連 F3 一起看。
- `Systems/pitfalls-lint-adapter`(git 變數事故):S2 沿用 `_git_foreign_env()`,不影響。
- `Systems/bound-tests-gate` 的 ★INVARIANT★(紅、懸空、證不出都擋):條文本身不變,但 F2、F3 讓「證得出跑過」在這兩種輸入下成立得不對。
- `Systems/lumos-cli-lifecycle`:這篇的合約行內容我沒有讀,不下判斷。新子命令屬新增,規格 S9 有列要更新它。

實驗目錄 `/tmp/lumos-seat-work/iOS測試照名字自動對到完整名稱/正確性-sonnet` 已用字面指令刪除。repo 沒有改動。

總結:最嚴重的是 F1(跳過造成的結束碼 2 被殺傷力驗證判成抓到),blocking 共 4 條(F1 到 F4),另 1 條 minor。
