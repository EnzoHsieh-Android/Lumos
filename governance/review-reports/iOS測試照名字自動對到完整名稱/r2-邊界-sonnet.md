severity: major

## F1 「找不到 Xcode」沒定義怎麼判,Mac 上照現成寫法判不出來

severity: major
blocking: 是,照字面實作時,沒裝 Xcode 的機器推送會被多記漏網,違反 S5。

引句:「那是機器的問題,照擋、不記漏網;`_run_no_result` 對這一種不算。」

1. 做法叫轉接指令沿用 `cmd_xcodebuild_sarif` 旁的小函式,那裡判有沒有 Xcode 用的是 `shutil.which("xcodebuild")` 與 `shutil.which("xcrun")`。
2. Mac 上 `/usr/bin/xcodebuild` 和 `/usr/bin/xcrun` 是系統墊片,沒裝 Xcode、只裝命令列工具時兩支也在。
3. 實跑 `DEVELOPER_DIR=/Library/Developer/CommandLineTools /usr/bin/xcodebuild test -scheme x`,印 `xcode-select: error: tool 'xcodebuild' requires Xcode, …`,結束碼 1。同環境的 `xcrun xcresulttool` 印 `unable to find utility`,結束碼 72。`DEVELOPER_DIR` 指到不存在的路徑時結束碼 1。
4. 於是 `which` 檢查通過,列測試回 1,沒有帶位置的錯誤,落到一般的「沒跑成」,原因不是「找不到 Xcode」。
5. 輸出不符 `_ENV_MISSING_EVIDENCE` 的樣式,推送前照擋並記漏網。S5 要求的是不記。
6. S5 的測試用假輸出餵固定字樣,抓不到這個洞。
7. 改法:寫明判法,例如開跑前跑 `xcodebuild -version` 與 `xcrun --find xcresulttool`,任一非 0 就用這個原因。預期值表加一列「墊片在、實際沒有 Xcode」。授權條款沒按同意也屬於機器問題,要一起寫明歸哪邊。⚠ 授權未同意的情況我沒有實跑。

佐證:
file: `scripts/lumos:89829` 起的 `_xcb_refuse`,用 `shutil.which` 判。

## F2 摘要是「每支彙總」的數字,有跳過或已知問題的執行仍回 0

severity: minor
blocking: 否,每支至少有一次真的通過,屬於要寫進限制或補條件的邊界。

引句:「結束碼 0,失敗 0、跳過 0,通過數不少於選到的支數」

實跑 Xcode 27.3,最上層的 `passedTests`、`skippedTests`、`expectedFailures` 是每支測試彙總後的結果:

1. 測試計劃有兩個設定。`testCfg` 在第一個通過、第二個 `XCTSkip`;`testExpected` 在第二個是預期失敗。最上層是通過 3、跳過 0、預期失敗 0。`devicesAndConfigurations` 第二項才看得到跳過 1、預期失敗 1。
2. 帶參數的 `halfKnown(x:)` 兩組輸入,一組包在 `withKnownIssue` 裡。最上層通過 1、預期失敗 0。
3. 帶參數的 `halfCancel(x:)` 一組呼叫 `Test.cancel`。最上層通過 1、跳過 0。
4. 三種都會回 0。表裡寫標成已知問題的測試不算證明、任何一支跳過回 2,這三種漏在外面。
5. 全部輸入都取消、空參數清單、全部標已知問題,三種我都跑過,分別是跳過 1、跳過 1、預期失敗 1,都正確回 2。
6. 改法:在〈不做〉寫明「部分輸入或部分設定跳過、已知問題看不出來」,或另外檢查 `devicesAndConfigurations` 各項的跳過與預期失敗。參數層級的要讀逐支明細。

## F3 「帶位置的編譯錯誤」沒有定義比對規則

severity: minor
blocking: 否,屬於精度不足,補一段規則與案例即可。

引句:「結束碼非 0,而且輸出有帶位置的編譯錯誤,或結果檔的失敗數大於 0」

1. 全文只有〈實測〉給了形狀,預期值表只有 `/a/T.swift:3:26` 這一種無空白路徑。
2. 實跑看到的真實輸出:
   - 路徑含空白與中文:`…/r2-邊界/c 路徑/Sources/CLib/a.c:1:10: error: 'nope.h' file not found (in target 'CLib' from project 'cp')`。用 `\S+` 比路徑就抓不到,編譯失敗會變成回 2,規格閘判證不出而不是紅。
   - 巨集錯誤:`T.swift:13:12: error: … (from macro 'Test ')`,抓得到。
   - XCTest 斷言失敗:`…/T.swift:31: error: -[PayTests.Fl testFlaky] : …`,有行沒有欄。規則要寫明欄必填。
   - `Package.swift` 寫錯:結束碼 74,印 `…/Package.swift:3:42: error: extra argument 'bogus' in call`。照字面規則回 74,規格閘當成新行為的紅。這跟表裡「設定錯不是新行為的紅」的理由相衝。
3. 改法:寫出規則(行首起任意路徑含空白、`:行:欄: error:`),寫明清單檔的錯誤算不算,預期值表加「路徑含空白」「只有行沒有欄」「Package.swift」三列。

## F4 名稱含逗號或方括號的反引號測試,認得了但綁不了

severity: minor
blocking: 否,結果是擋下而不是假綠,缺的是把限制寫明。

引句:「重寫 `SWIFT_TEST_RE`:標記的括號收巢狀(到五層)與字串;標記與 `func` 之間收任意屬性與修飾詞;名稱收中文與反引號」

1. `` @Test func `加入購物車, 金額會更新`() `` 是自然語言函式名常見的寫法,新樣式認得。
2. `_test_name_ok` 不收 `[ ] ,`,也不收超過 200 字的名稱。綁這支會落在「方法名不合法」,合約測試閘擋下。`[test:a, b]` 另外會被半形逗號切成兩支。
3. 〈不做〉只列了名稱含斜線的情況。S8 只驗掃描認得,沒驗綁得上。
4. 改法:〈不做〉加上這一條,並在說明文件寫明。

佐證:
file: `scripts/lumos:8635` 的 `_test_name_ok`,排除 `"[],"`。

## F5 打錯選填旗標走的是最上層剖析器,固定開頭會漏掉,測試表的例子測不到

severity: minor
blocking: 否,做法已要求旗標打錯走同一出口,缺的是指出機制與能測到的案例。

引句:「回 2 的每一種情況,最後一行都以固定開頭 `擋下:xcodebuild-test 沒跑成:` 加原因印在標準錯誤;少給參數、旗標打錯也走這個出口。」

1. 用 `python3.14` 驗過 argparse 行為:`x --tset a` 由子剖析器報缺 `--test`;`x --test a --workspce W` 由最上層剖析器報 `unrecognized arguments`。
2. 實作者只改子剖析器的 `error` 時,S4 的 `--tset` 案例會過,`--workspce` 這種情況沒有固定開頭。
3. 沒有固定開頭的回 2,`_run_no_result` 判為有結果,規格閘當紅放行。
4. 改法:預期值表加「必填都給、另外多一個打錯的旗標」這一列。

佐證:
file: `scripts/lumos:117079` 是 `args = ap.parse_args()`。
file: `scripts/lumos:115567` 起是 `_LumosParser.error`。

## 逐節結果

- 白話、名詞、需求原話:已讀,無 finding。
- 實測:
  - 清單名稱形狀、反引號與中文名稱原樣餵回 `-only-testing`、`swift test` 跳脫後恰好跑到一支,都重現成功。另外驗了 `$`、`()`、`.*+?^{}`。
  - 兩份測試計劃的情況,我沒有重現「同一支重複列」:不給 `-testPlan` 時只列預設那一份。去重無害,不列 finding。
- 範圍:已讀,無 finding。
- 做法:見 F1、F3、F4、F5。`-retry-tests-on-failure` 與 `-test-iterations` 帶進列測試那一步不會出錯,通過數仍按支算。繼承的測試只跑選到的子類別。
- 不做:見 F2、F4。
- 驗收條款與預期值表:見 F1、F2、F3、F5。新的 `swift test` 提示樣式對 XCTest、套組、帶參數、反引號名稱都實跑對得到。
- 依據來源、回退、審計修正紀錄:已讀,無 finding。

## 實務隱患

- **併發**:同一建置資料夾鎖住時回 2,已寫明。無新發現。
- **效能**:每支多列一次,已寫明待 S10 量。無新發現。
- **資源釋放**:固定開頭加清掃;`_isolated_worktree_sweep` 用在沒有 `wt` 子目錄的資料夾可行。無 finding。
- **回滾**:〈回退〉已講 127 與新名稱兩件事。無新發現。
- **相容**:見 F4。
- **安全**:方法名以參數清單交給 Xcode;`swift test` 路徑仍由既有的引號跳脫處理。無 finding。

## 圖譜節點

- `Systems/bound-tests-gate` 的不變量:不破壞。非 0 照舊判紅;名稱不合法本來就擋,見 F4。
- `Systems/guard-kill` 兩條不變量:不影響。新增的 `error` 落在既有的 rc2 那一類,`--json` 輸出形狀沒改。
- `Systems/規格閘`:多一支「沒跑成」判法。F1 與 F5 會讓它判錯漏網或紅燈。
- `Systems/pitfalls-lint-adapter`:只抽出組 `{LUMOS}` 值的共用函式,沿用清 git 變數的做法。非 Windows 不影響;Windows 改用 `_cmd_arg_quote`,我沒有 Windows 可驗。
- `Systems/lumos-cli-lifecycle` 的 re-inject 不變量:不影響,本案不碰注入區塊。
- 兩篇 `Issues`:一篇結案、一篇沿用為限制,不影響合約。

## 上一輪改法核對(r1-intake 對照)

- c2、b1、b2、c3、c5、c1 的改法在實跑下成立。c2 的「每一支都要通過」在支的層級成立,設定與參數層級的缺口見 F2。
- c4 改走 `_run_no_result` 成立,新帶進的缺口是環境那一半的判法,見 F1。

## 清理

我的實驗目錄 `/private/tmp/lumos-seat-work/iOS測試照名字自動對到完整名稱/r2-邊界` 已刪。前兩次列測試我漏給 `-resultBundlePath`,Xcode 在系統暫存區留下兩個錯誤結果包(`…/T/ResultBundle_2026-24-12_12-27-0002.xcresult` 與 `…12-28-0000.xcresult`),也已刪。repo 沒有改動。

總結:最嚴重的是 F1(Mac 上判不出沒有 Xcode),blocking 共 1 條;其餘 4 條 minor。
