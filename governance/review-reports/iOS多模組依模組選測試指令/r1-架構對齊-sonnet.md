severity: major

**四問**

**1. 分層與依賴方向:對齊(落點結構)**
- 表的載入與檢查仍走 `_module_cmds_*`,認模組仍走共用查法 `_module_cmd_items`,平台差異收在 `TEST_PROFILES` 與一張對照表。呼叫方向跟鄰居一樣,沒有跨層直呼。
- 對照:`scripts/lumos:7463`、`scripts/lumos:98152`、`scripts/lumos:7044`。
- 「看一層有沒有建置檔」的單一入口被繞開,歸在第 3 問。

**2. 命名與錯誤處理:錯誤處理對齊,命名不對齊(第 2 條)**
- 錯誤仍是「不丟例外、回一句訊息」,`_module_cmds_check` 的形狀不變。
- 對照:`scripts/lumos:7463`、`scripts/lumos:7441`。

**3. 第二種做法:不對齊(第 1 條)**
- 其餘部分對齊:
  - 沿用 `module_cmds` 表,沒有另立一套。
  - 略過資料夾做成格式定義的選填格,跟 `file_must_match`、`file_name_match` 的加法一樣(`scripts/lumos:7101`、`scripts/lumos:7963`)。
  - 不動 `CODE_SKIP_DIRS` 有寫理由(`scripts/lumos:6880`)。C# 的建置產物也是不放進共用清單、另外判(`scripts/lumos:45074`)。
- ⚠ 交編排者:「按格式略過資料夾」在專案裡是第一次出現。前例 `.build`、`DerivedData` 是直接加進共用清單。我判為有理由的擴充,不另計一條。

**4. 落點:大致合理,漏一篇(第 3 條)**
- `Systems/test-profile-multiplatform` 的責任欄已包含模組指令表與平台測試索引,寫進去合理。它已約 50KB,但新增內容仍在它的範圍內,不必另開。
- `Systems/gradle模組認法` 要寫進「Swift 共用同一支歸屬判斷」,量很小,計劃也寫了要改責任欄(S6),不必另開。名稱會跟內容不符,併在第 2 條。
- 對照:`docs/lumos-toolchain-knowledge/Systems/test-profile-multiplatform.md:8`。

**不對齊清單**

**1. 認建置檔多出第二套做法。**
- 現行約定寫在 `_gradle_has_build` 的說明裡:在檔案系統上看一層有沒有建置檔只有這一支,認模組與檢查鍵共用。
- 計劃讓 `_gradle_build_dirs_fs` 在給了檔名時改走另一段直接查檔的邏輯。
- 檢查鍵那邊(`_module_cmds_key_issue` 現在呼叫 `_gradle_has_build`)照平台格式換檔名時,也得再寫一段,計劃沒說用哪一支。
- 計劃給的理由(測試替身只收一個參數)只能說明不該改 `_gradle_has_build` 的簽名,不能說明要各處自己查檔。
- 對齊的做法:抽一支收檔名清單的底層函式,`_gradle_has_build` 改成呼叫它(簽名不變,三處替身照過),Swift 的認模組與檢查鍵都呼叫同一支。
- 同一處的小尾巴:快取鍵有時兩格、有時三格,而 `_ModuleCmdCache` 的說明只寫了兩格的形狀,實作時說明要一起改。

severity: major
blocking: 是
引句:「沒給就照舊叫 `_gradle_has_build(資料夾)`,給了才直接看那幾個檔在不在」
file: `scripts/lumos:102402`、`scripts/lumos:102457`、`scripts/lumos:7454`、`scripts/test_lumos.py:222948`

**2. `_gradle_*` 命名的函式改去認 `Package.swift`。**
- `_gradle_build_dirs_fs`、`_gradle_module_of`、`_gradle_dir_prefixes` 之後同時服務 Swift,名字只講 Gradle。
- 節點名 `gradle模組認法` 也一樣。
- 結構沒問題。計劃應寫明是改成中性名,還是保留舊名並在函式說明寫明 Swift 也用。
- 模組指令表那一區的註解(「認模組只看 Gradle 建置檔」)要跟著改。

severity: minor
blocking: 否
引句:「`_gradle_module_of` 只看資料夾集合,不用改。」
file: `scripts/lumos:102320`、`scripts/lumos:102457`、`scripts/lumos:7335`

**3. `lands_in` 漏了初始化那一篇。**
- 範圍第 4 項改的是 `_SWIFT_PKG_SKELETON_RUN_CMD`。
- 這句替代指令的脈絡記在 `Systems/lumos-cli-lifecycle`,不在 `lands_in` 列的兩篇裡。
- `gradle模組認法` 的責任欄也寫明,初始化怎麼產骨架歸 `lumos-cli-lifecycle`。
- 舊篩選寫法漏掉帶參數測試的教訓,應寫進那一篇。

severity: minor
blocking: 否
引句:「初始化印給 Swift 純套件的替代指令,篩選改成帶參數的測試也跑得到的寫法。」
file: `docs/lumos-toolchain-knowledge/Systems/lumos-cli-lifecycle.md:61`、`scripts/lumos:45243`

本席全程唯讀,沒有改 repo、沒有跑測試,也沒有建立暫存目錄,所以沒有要清的東西。

不對齊共 3 條,其中 major 1 條
