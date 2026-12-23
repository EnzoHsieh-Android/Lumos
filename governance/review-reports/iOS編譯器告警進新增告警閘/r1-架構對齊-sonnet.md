severity: minor

沒有看到引入第二種做法或跨層直呼的地方,4 條都是 minor。

## 逐節結果

- **白話、需求原話、為什麼、實測**:已讀,無 finding。
- **〈範圍〉1**:有 F1 到 F3。整體擺法照了 `cmd_dotnet_sarif`(file: `scripts/lumos:88415`):
  - `--out-dir` 加 `--` 之後的額外參數;
  - 建置輸出轉到標準錯誤;
  - 失敗回 2,訊息以「擋下:」開頭;
  - 建置失敗時補一條錯誤和空涵蓋清單。
- **讀結果檔的既有函式**:`scripts/lumos` 裡沒有呼叫 `xcodebuild` 或 `xcresulttool` 的函式,只有註解和訊息字串提到,所以沒有可重用的。
- **建置資料夾位置**:放在 `<資料夾>` 底下。閘裡的 `<資料夾>` 是 `wt.scratch` 下的 `sarif-{side}-{n}`(file: `scripts/lumos:58550` 附近的 `_lint_project_side`),收樹時整個刪掉,和既有暫存目錄收法相容。
- **〈範圍〉2**:已讀,無 finding。
  - 改在 `_lint_project_collect`(file: `scripts/lumos:58616`)是對的層:`skip` 由 `_lint_project_uncovered` 算出,只在這裡套用到告警。
  - 「沒檢查到」的點名與 `_lint_project_cross` 都不必動。
- **〈範圍〉3**:已讀,無 finding。
- **〈範圍〉4**:有 F4。
- **驗收條款、預期值表**:已讀,無 finding。用 PATH 上的假執行檔餵輸出,跟 `t_cs_gate_dotnet_sarif_bridge` 同一做法(file: `scripts/test_lumos.py:197458` 起)。沒有工具時照實說沒驗到,跟 dart 真機段一致(file: `scripts/test_lumos.py:32535`)。
- **不做、依據來源、實務隱患、回退、審計修正紀錄**:已讀,無 finding。

## 圖譜節點

- **`Systems/pitfalls-lint-adapter`:不破壞。**
  - 閘只讀 SARIF、不含語言規則:轉接指令照舊在外層產 SARIF。
  - 「一份清單都沒交時不核對涵蓋」:〈範圍〉2 與它同向。
  - 「連帶的編譯錯誤證明不了改動前就在的算新增」:`_lint_project_cross` 沒改。
  - 「沒被涵蓋的檔上 error 不丟」:沒交清單的命令改走一般比對,error 仍會進比對。
  - 「建置失敗原因接在沒涵蓋後面」:沒改。
- **`Systems/lint-declaration-health`:不破壞。**
  - 宣告用的是既有的 `{LUMOS}` 與 `{LINT_SARIF_DIR}`,lint-check 的兩種佔位符判法照用。
  - SwiftLint 範本不變。
  - swift 棧別建議句本來就是要改的地方。

## F1 產 SARIF 與 driver 名沒指到既有寫法

severity: minor

blocking: 否。只是可能多一份手刻的 SARIF 組裝,行為有驗收測試守著。

引句:「告警寫 warning 級、錯誤寫 error 級,類別當規則代號,行號加 1。」

- file: `scripts/lumos:88320`:`_dotnet_build_sarif_doc` 已經做了「項目清單 → 2.1 版報告」,位置寫成 `file://` 加百分號跳脫,沒位置的不寫 `locations`。這正是預期值表 S1(中文與空白路徑)與 S4 要的。它只把 level 寫死成 error、driver 寫死成 `dotnet-build`,加兩個參數就能共用。
- file: `scripts/lumos:57207`:讀端遇到沒有 `tool.driver.name` 的 run 會整個跳過。spec 沒提 driver 名,漏寫的話整份報告會被讀成零條。
- 建議:spec 寫明共用這支(或抽成通用的一支),driver 名固定。

## F2 舊報告清除與寫入失敗沒照 dotnet 轉接指令的做法

severity: minor

blocking: 否。閘每次給全新的報告資料夾,只有手動跑(文件教的驗接法)碰得到。

引句:「找不到工具、兩個專案參數都給、或建置離開碼是 0 但結果檔不在或讀不懂:不寫報告,回 2。」

- file: `scripts/lumos:88399`:`_dotnet_sarif_prepare` 開跑前先刪上次留下的固定檔名,建不了資料夾或刪不掉就印「擋下:」回 2。
- `cmd_dotnet_sarif` 與 `cmd_dart_sarif` 寫不進報告時,也是「擋下:」回 2(file: `scripts/lumos:88415` 起、`scripts/lumos:88476` 起)。
- spec 的固定檔名是 `xcodebuild.sarif` 與 `.covered`,但沒寫開跑前清掉。回 2「不寫報告」時,上次的乾淨報告會留在原地。
- spec 也沒寫「寫一半」怎麼辦。如果 `.sarif` 寫成而 `.covered` 沒寫成,依〈範圍〉2 的新規則,這條會被當成沒交清單,不做涵蓋核對。
- 建議:開跑前刪兩個固定檔名;先寫 `.covered` 再寫 `.sarif`,或用既有的 `_write_bytes_atomic`(file: `scripts/lumos:40137`);寫失敗回 2。

## F3 去掉建置資料夾路徑應重用既有的字首函式

severity: minor

blocking: 否。S10 的方向對,只是路徑的兩種寫法沒講全。

引句:「訊息裡出現建置資料夾路徑時換成固定字樣」

- file: `scripts/lumos:57142`:`_lint_tree_prefixes` 已經處理「字面與實體路徑都要換、長的先換」,`_lint_sarif_text` 用它去掉取出樹路徑。
- 這個函式不涵蓋「拿到的是 `/private/tmp/…`、訊息裡印 `/tmp/…`」這種情況。spec 的實測記到同一次建置兩種寫法混用,所以訊息替換要連拿掉 `/private` 的寫法一起換。
- 判斷「位置落在建置資料夾裡」可用 `_lint_rel_to_root(path, 建置資料夾, uri=False)`,dotnet 轉接就是這樣判的。
- 建議:spec 點名重用,S10 加一個兩種寫法混用的案例。

## F4 同步清單漏了兩處列橋接指令的地方

severity: minor

blocking: 否。純文件列舉,不影響行為。

引句:「新增子指令要一起改的地方:指令說明表(`HELP_WHEN`)、swift 的棧別建議那句」

- file: `ARCHITECTURE.md:131`:流程圖節點逐一列出 `sqlfluff-sarif · stylelint-sarif · dart-sarif · dotnet-sarif`。
- file: `skills/lumos-project-notes/reference.md:85`:「linter→SARIF 橋接」表格列逐支列橋接指令。
- spec 只提到這兩支檔裡的命令總數。建議把這兩處列舉也寫進〈範圍〉4。

最嚴重等級 minor,blocking 0 條。
