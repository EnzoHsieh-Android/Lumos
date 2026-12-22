severity: clean

沒有 finding。

## 已驗主張與證據

所有實驗在 `/tmp/lumos-seat-work/code-ios跑過才算跑過/正確性-sonnet/` 的複本裡跑。

**主張 A(repair-1 已修):修法提示「沒帶 -quiet 就是篩選條件對不到」那半句有測試守住。**
- 輸入:把 `_RAN_EVIDENCE["swift-xctest"]["fix_hint"]` 的後半句刪掉。
- 預期:`t_swift_ran_evidence_two_frameworks` 變紅。
- 修後(`c31a401`)複本改壞:`-k t_swift_ran_evidence` 得 17 passed, 1 failed,紅的是「⑪b修法提示也講沒帶 -quiet 的那種原因」。
- 修前(`d1d96d5`):它的測試檔沒有 ⑪b,同一個改壞不會紅。我只在修前版本原樣跑測試(17 passed),沒對它做這個改壞。
- 可比較:是。修前沒守衛,修後有。

**主張 B(repair-2 / preserve-1):探測改成跟 C# 同一種形狀後,行為不變。**
- 看 `d1d96d5..c31a401` 的 `scripts/lumos` 差異:只是把 `_init_swift_pkg(root)` 包進 `_init_swift_probe`(第一次叫才掃),`_init_swift_note` 改收 `swift_pkg()`。
- 修前版本:`-k t_swift_init_run_cmd` 得 9 passed, 0 failed。
- 修後版本:同一指令得 9 passed, 0 failed。
- 改壞實驗(修後版本):把 `.xcworkspace` 判斷拿掉,⑥ 紅;預設指令與 xcodebuild 那條不變的斷言照綠。
- 可比較:是,兩版同一測試案例。

**主張 C(preserve-2):C# 與 Android 的初始化提示不受影響。** 修後版本 `-k t_init_` 得 93 passed, 0 failed。修前未另跑,這次差異沒碰 `_init_cs_note` 與 Android 佔位。

**主張 D(新正規式不假綠、不假紅)。**
- 本機 swift 6.4 實跑 Swift Testing 套件:XCTest 行印 `Executed 0 tests`,Swift Testing 印 `✔ Test run with 1 test in 0 suites passed`。新正規式命中(輸出 `True`)。
- `swift test --filter nonexistent` 只印 `warning: No matching test cases were run`,結束碼 0。這種輸出沒有證據。
- 我造的輸入:`Test run with 10 tests` 認,`Test run with 1,000 tests` 不認(`[1-9]\d*` 後面接逗號,`tests?` 對不上),`Test run with 0 tests` 不認。
- 實驗(改壞):行首前綴放寬成允許字母(把 `[^\w\s\x1b]` 換成 `[^\s\x1b]`),只有 ⑮ 紅,表示「前面有文字不算」有守住。⑦、⑧ 在這個改壞下仍綠:它們的前綴超過 12 個上限,所以不能單獨分辨。但 ⑮ 與兩個讀者共用同一條字串,實際有被守住,不另開 finding。
- 實驗(改壞):拿掉略過清單的 `DerivedData`,②紅。
- 筆記的實測事實對得上:`.build` 底下的 `test_entry_point.swift` 有 8 個不重複、以 test 開頭的函式名(`testCase`、`testSuite`、`testCaseWillStart` 等)。我另測 `swift test --filter '[./]one(\(\)|$)'` 對到剛好一支。

**未驗範圍。**
- 沒開模擬器,所以 `xcodebuild` 的輸出沒實跑。
- 沒測 `xcodebuild` 套用 `-quiet` 的行為。
- 沒測中文語系下 Swift Testing 的字樣。
- 沒測 repo 絕對路徑本身含 `.build` 或 `DerivedData` 的情形。`scripts/lumos:31243` 對 `d.parts` 用絕對路徑比對略過清單,這兩個新名字會讓這條舊有行為多涵蓋兩個名字。我想不出實際會發生的場景,所以不報。
- 兩個讀者邊界差異:`"progress\r✔ Test run with 1 test…"`,逐行讀者(`splitlines` 會在 `\r` 斷開)認得,整段讀者不認。方向是多保留,不會假綠,所以不報。

## 固定席五篇逐條判定

- **Systems/bound-tests-gate ★INVARIANT★:不影響。**
  - 「證不出跑過」仍擋。新分支要求 `Test run with N`(N 至少 1)且錨在行首,沒有證據時照樣回修法提示並擋。
  - 放寬範圍只限「Swift Testing 真的印了總結行」,沒有放進假綠,上面的改壞實驗與 0 支、`-quiet`、無匹配警告的輸入都判沒證據。
  - 「跳過的測試也算跑過」是計劃已承認、帶回頭條件的既有天花板。
- **Systems/guard-kill:不影響。**
  - `_kill_cap` 對每行呼叫 `re.search(keep_re, ln)`,新正規式的 `^` 與 `(?<=\n)` 在單行字串裡仍成立。
  - rc 優先序與 `--json` 一行 JSON 都沒被碰到。
  - 保留行上限 `keep_max` 沒動。
- **Systems/測試假綠形態:不影響。**
  - 新測試帶前置斷言:先確認 XCTest 行是 0 支,才斷言 Swift Testing 行認得。
  - 已用改壞驗證(拿掉 `-quiet` 提示後半句、放寬前綴、拿掉 `DerivedData`),測試都會翻紅。
- **Systems/lumos-cli-lifecycle:不影響。**
  - 這次只動 `init` 產生骨架時的 `_請先確認` 文字,沒碰 re-inject 的 sentinel 區間。
  - `t_init_` 93 項全綠。
- **Systems/lumos-cli-read:不影響。**
  - 搜尋預設排除 superseded 的行為沒被碰到,diff 只動筆記與 `scripts/lumos` 的上述幾處。

## 殘留題

- diff 沒動 `governance/residual-index.json`。
- `docs/.governance-log.jsonl` 的新列(`grep -c residual r2-snapshot.patch` 為 0)全是 spec-gate、design-loop、canary 這類紀錄,沒有 residual-ask。所以沒有換編號或改字重問的殘留問答。

## 三問

1. **原問題的修復效果:有行為證據。**
   - 主張 A:修後改壞會翻紅,修前沒有這道守衛。
   - 主張 B:探測重構兩版測試結果相同。
2. **修補處的正常、錯誤與相鄰路徑:仍成立。**
   - 正常路徑:純套件有提示,有 Xcode 專案檔、工作區、子資料夾 Package.swift、不是 Swift 專案都沒有提示。
   - 錯誤路徑:根目錄列不出來時視為非純套件,不拋例外。
   - 相鄰路徑:C# 與 Android 的 `t_init_*` 全綠。
3. **新發現的同一案例修前修後各是什麼結果:無新發現。**

總結:最高等級 clean
