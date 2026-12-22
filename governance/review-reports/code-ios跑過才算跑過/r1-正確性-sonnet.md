severity: minor

我逐個 hunk 讀完整份 diff,也在本機實測了。這一輪沒有找到 blocker 或 major。

我做了四件事:
- 在 Swift 6.4 自造一個同時含 Swift Testing 與 XCTest 的套件,實跑替代指令的篩選字面。
- 把新正規式當兩個讀者(先用 `_ANSI_RE` 去色再整段找、不去色逐行找)各跑一遍,輸入 14 種變形行首。
- 對測試做兩組改壞實驗:拿掉 `.build`,以及把 `[1-9]` 放寬成 `\d+`。
- 追過 `_run_cmd_expand` 的單引號狀態,確認替代指令的引號與代換。

### F1 提示裡的 `fix_hint` 後半句沒有任何測試守住
severity: minor
blocking: 否
依據: file: `scripts/lumos:91015`
引句:「"沒帶 -quiet 就是篩選條件對不到任何測試"」
`_RAN_EVIDENCE["swift-xctest"]["fix_hint"]` 多了一句區分「帶了 -quiet」和「篩選對不到」的話。我把這句改成空字串,再跑 `-k t_swift_ran`,輸出是 15 passed、2 failed。紅的兩條是我同時放寬 `[1-9]` 造成的(④、⑮),不是這句造成的。測試 ⑪ 只檢查提示含「-quiet」與「Swift Testing」,所以這句被刪掉測試也照綠。

這句只影響給人看的修法文字,沒有改變行為。我只標為覆蓋面可更完整,不當作行為缺陷。

### 逐項判定

**1. 假綠與誤判**
- 實測到的行首形態都判對:`✔`、`✘`、`━`、SF Symbols 私用區字元加兩個空白、`\x1b[2K\x1b[1G` 這類游標碼、`\x1b[32;1m` 色碼、CRLF。
- 這些都不算證據:`note:`、`[12:00]`、`1✔`、`_`、`Test run with 1 testing`。
- 總結行寫 0 支不算證據,`Test run with 10 tests` 判對。
- `: Test run with` 與 `> Test run with` 這種純符號開頭會被認。這屬於計劃筆記已承認的「不防刻意偽造」天花板,我不另外報。
- 真實輸出裡沒有 `\r`,所以兩個讀者因 `\r` 判得不一樣(去色讀者拒、逐行讀者認)沒有實際場景。逐行那個讀者只負責截斷時保留行,多保留不會誤判。
- `swift test --filter nonexist` 只印 `No matching test cases were run`,沒有 `Test run` 那行,跟筆記寫的一致。
- 篩到兩支 Swift Testing 時印 `Test run with 2 tests`,判對。
- 兩個讀者對同一份輸出的結論,在我試的輸入下一致。

**2. 略過資料夾清單(九個讀者共用)**
- 九處讀者我都對過原始碼,它們走訪或比對的都是 `rel` 或目錄名。
- 唯一例外是 `scripts/lumos:31243`,它用絕對路徑的 `d.parts` 比對。這代表專案根目錄若放在名為 `DerivedData` 或 `.build` 的資料夾底下,偵測測試目錄會被誤略過。
- 這個風險跟舊有的 `build` 同型,而且該分支只在 `rglob_under == "src"`(Kotlin/Java)時用到,Swift 走不到。我不另外報。
- 測試的獨立性夠。拿掉 `.build` 後 ①②都紅,拿掉 `DerivedData` 後 ②紅,③也一併守住真測試。

**3. 替代指令 `swift test --filter '[./]{method}(\(\)|$)'`**
- 單引號對:`_run_cmd_expand` 換出來是 `swift test --filter '[./]zeroIsFree(\(\)|$)'`。
- 實跑對到的情形:
  - 自由函式 `zeroIsFree` 只對到那一支,不連到 `zeroIsFreeExtra`。
  - Suite 裡的 `inSuite()` 對到一支。
  - XCTest 的 `testOld` 對到一支,印 `Executed 1 test`。
  - 只用 `[./]zeroIsFree`(沒有結尾)會連到兩支,印 `Test run with 2 tests`。這支持筆記說的「結尾要寫成 `(\(\)|$)`」。
- 正規式語意正確:`[./]` 錨左邊,`(\(\)|$)` 同時收「帶括號」和「行尾」。

**4. 測試品質與條款 S1 到 S8**
- S1、S2、S3、S4、S8 由 `t_swift_ran_evidence_two_frameworks` 守住,各條款都有對應的改壞會翻紅。
- 我實測的改壞:把 `[1-9]` 放寬成 `\d+`,④與⑮翻紅。
- 前綴個數上限由 ⑰ 守住(12 個認、13 個不認)。
- 去色與不去色兩個讀者由 ⑩ 與 ⑬ 分別守住,⑬ 是直接對逐行讀者的色碼。
- S5 由 `t_swift_discovery_skips_build_dirs` 守住,S6、S7 由 `t_swift_init_run_cmd_package_vs_xcode` 守住。
- ⑯ 的效能測試只打到整段讀者(去色後)。逐行讀者的線性行為我用推論確認:`(?:^|(?<=\n))` 在行中位置會快速失敗,前綴成員互斥且上限 12。

**5. 筆記與實測事實**
- 筆記寫「`.build` 底下的測試進入點檔有 8 個 test 函式、5 支找到 13 支」。我的自造套件裡同一支檔有 12 個 `func test`。這是歷史數字,跟套件內容有關,不影響行為,也不到 minor 的門檻。
- 筆記寫的「`swift test` 對不到只印 No matching test cases、結束碼 0」跟我實測一致。

### 固定席筆記判定
這次派工的圖譜鏡頭計算逾時,沒有附固定席節點,所以沒有節點要逐條答。我只確認 diff 內的筆記跟程式吻合:
- `bound-tests-gate` 新增的 PITFALL 與 RULE,描述的行為跟 `_RAN_EVIDENCE_SWIFT_RE` 一致。
- `test-profile-multiplatform` 的「九個讀者」,跟我在原始碼數到的 `CODE_SKIP_DIRS` 讀者處數一致。
- `lumos-cli-lifecycle` 的 WHY:「不換預設、只加提示」跟 `_init_swift_note` 實作一致。

我的臨時目錄已刪。

severity: minor
