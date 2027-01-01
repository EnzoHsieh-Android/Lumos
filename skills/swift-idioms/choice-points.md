# Swift 選擇點(swift-idioms 的參考檔)

改到 `.swift` 正式碼、要跑選擇點,或要寫測試指令時讀;`SKILL.md` 是入口。

「選擇點」是改到的那一行裡,換一種寫法照樣編得過、行為卻不同的地方(例:`>` 換成 `>=`、`first` 換成 `last`)。工具把改到的每一行換成一個這樣的壞寫法,跑這次碰到的計劃條款綁的測試:紅了表示有測試守著,照綠就要人處置。操作流程(`choice-points` → `choice-kill` → 存活判讀與處置)跟 Kotlin、C# 同一套,寫在 lumos-code-loop 的 `choice-points.md`;這一頁只寫 Swift 專屬的部分([[Projects/iOS改動選擇點_計劃]])。壞法表在同資料夾的 `checks-catalog.md`(列號 `SW-` 開頭,不挑的地方 `SA-` 開頭)。

## 怎麼打開

在 `.lumos/config.json` 明寫 `swift-xctest` 測試平台才會被要求;沒寫就不判、不擋。設定檔是標準 JSON,不能寫註解:

```json
{ "test_profile": "swift-xctest",
  "test": { "run_cmd": "{LUMOS} xcodebuild-test --scheme App --destination 'platform=iOS Simulator,name=iPhone 17e' --test {method}" } }
```

- 測試指令用轉接指令 `xcodebuild-test`,`{LUMOS}` 不要加引號。`--scheme` 與 `--destination` 換成專案自己的。
- 只在 Mac 上跑、不需要模擬器的套件,`--destination 'platform=macOS'`。
- 多模組專案在平台底下加 `module_cmds`,見 lumos-project-notes 的 `reference.md`〈多模組專案依模組選測試指令〉。
- 另外要裝 ast-grep(`brew install ast-grep`);沒裝時 `choice-points` 回 3,推送那一道會擋(訊息第一行就是安裝指令)。

**用 `swift test` 也跑得起來,但有兩個代價**。不用 iOS 專屬介面的套件用它比較快,篩選照 `reference.md` 那一節的寫法:

- 名字沒對到任何測試時它回 0,會被當成「測試沒抓到」,多問你一次。
- 測試取了自訂顯示名稱時,紅燈的輸出沒有函式名,只能記成弱證據,要人看過。轉接指令會自己補上函式名。

## 生效日

Swift 有自己的生效日(工具裡的常數),碰到的計劃都比它早就不要求。以前可以用環境變數 `LUMOS_CHOICE_SINCE_SWIFT` 改這一天,現在只有 lumos 自己的測試認;還設著的話,推送時會印一句「這個設定已無效」。

它只管要不要求。跑壞法的時限算法、逾時連子孫程序一起收、紅燈多印的那一行、建置資料夾的位置不受它影響。

## 哪些檔、哪些行不挑

- **測試檔**:只看路徑。某一段資料夾以複數 `Tests` 結尾,或是測試輔助資料夾(`TestKit`、`TestHelpers`、`TestUtils`、`TestSupport`、`TestsFoundation`、`TestingSupport` 這一族,或整段就叫 `Testing`)。`Sources/ABTest/` 這種單數的、`Sources/ABTesting/` 這種只是以 Testing 結尾的,當正式碼照挑。
  - 放在一般資料夾、檔名是單數的測試(`Checks/PriceTest.swift`),和 `SharedTesting/` 這種輔助資料夾,會被當正式碼問:逐行放行、整個資料夾寫進 `choice.skip_dirs`,或搬進測試資料夾。
  - `RunTests.swift` 這種檔名的正式碼會被當測試略過。
- **自動產生的檔**:路徑有一段是 `Pods`、`Carthage`、`.build`、`DerivedData`、`SourcePackages`、`Generated`;檔名以 `.generated.swift`、`.pb.swift` 結尾;檔頭註解有「Generated using」或「DO NOT EDIT」。
- **套件清單** `Package.swift`、`Package@swift-6.0.swift`,而且開頭是 `// swift-tools-version`:沒有測試守得到它。叫 `Package.swift` 的一般程式照挑。
- `import` 行、註解。
- 記錄輸出、斷言、`Task.sleep`、`==` 與 `hash(into:)` 與 `description` 的本體、預覽。SwiftUI 的畫面本體照挑。

## 跟 Kotlin、C# 不一樣的地方

- **一次只跑一份**。`choice_kill.parallel` 設多少都一樣,工具會印一行原因:同一台模擬器上同一個 App 只有一份,後裝的會蓋掉先裝的。自己同時開兩個終端跑也會互相蓋掉,工具擋不到。
- **不先合批編譯、不量逐測試覆蓋、不做合併快篩**。平台設定寫 `compile_check: true` 或 `coverage: true` 沒有作用。
- **編不過要人處置**。輸出有 `檔.swift:行:欄: error:` 而且沒有測試失敗時,記成壞法編不過,不換下一個候選。確認這個壞法本來就不適用,就放行:

  ```
  lumos lint-waive choice:<檔>:<行> --note "不適用:<理由>"
  ```

  最常遇到的:`+=`、`-=` 右邊是字串或陣列變數(看不出型別,沒有減)。
- **寫回成子條款時,父條款照計劃範圍找**,跟 C# 同一套:管這支檔的那篇筆記連到計劃〈範圍〉的哪一項,那一項底下帶 `[scope:N]` 的條款。找到一條自動帶,多條或沒有就請人帶 `--parent S<n>`。
- **壞法的時限**取這幾個裡最長的:自己基準耗時的 5 倍、下限 20 秒、量過最久的那次基準;再跟剩下的總時限取小。原因是只有第一支測試的基準含冷編譯。

## 時間不夠時

- 每個壞法都要重編、裝到模擬器。總時限預設 1800 秒,用 `choice-kill --max-seconds` 調大;放背景跑。
- 冷編譯超過 600 秒時基準會逾時。`LUMOS_KILL_TIMEOUT_FLOOR=<秒>` 可以調高,但它同時是每個壞法的時限下限,掛住的壞法也會等那麼久,所以先把總時限一起調大。

## 建置資料夾與模擬器

- 跑壞法與修正關卡時,工具用環境變數 `LUMOS_XCT_DERIVED_DATA` 指定 Xcode 的建置資料夾,放在暫存的隔離工作樹旁邊,跑完一起刪。測試指令後面自己加了 `-- -derivedDataPath <路徑>` 就照你的,那個資料夾要自己清。
- 被強制結束時會留在系統暫存區;下次在同一個 repo 跑選擇點時,超過一天的會清掉。
- 壞法讓 App 停不下來時,模擬器裡的 App 不會跟著收掉。跑完覺得電腦變慢就關掉模擬器。

## 推送被擋、這台機器又跑不起來

- 「無規格」:在計劃補 `lands_in` 或連結,讓改動碰到進行中的計劃。
- 「缺紀錄」而這台機器沒有 Xcode:逐行放行寫明原因,或推送指令前面加 `LUMOS_SKIP_CHOICE=1` 只略過這一次。後者會留一筆帳、照樣列出要補的行,不算查過;這些行本機之後不會再看,雲端流程接了 `lumos choice-ci` 的話,推分支會在雲端再擋一次、補好才會綠;直接推主線只會紅那一次,當下就要補。
- 某一支檔工具查不了(編碼、太大、掃太久、語法樹看不懂):先修那支檔;修不了就 `lumos lint-waive choice-file:<檔> --note "<為什麼查不了、怎麼確認過>"` 後提交放行檔。只放行這一版內容,查得了的檔不收。

## 已知看不準的

- 語法樹會把 Swift 的運算子分組剖錯。工具因此只換記號、不動別的字;`左邊 ?? 右邊` 換成 `左邊!` 需要動到左邊,旁邊有比較或且或時就不產生。
- `#"…"#` 裡面再有引號時,註解與字串剝不乾淨,判讀材料寫的「在哪個型別裡」可能不對;挑哪一行、怎麼換不受影響。
