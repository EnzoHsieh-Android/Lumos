severity: minor

## 1. 分層與依賴方向:對齊

- **三處改動各放在鄰居放的位置,沒有跨層直呼。**
- **證據樣式**:改既有的 `_RAN_EVIDENCE["swift-xctest"]` 那一列,不新增表也不新增 profile。
  - `TEST_PROFILES["swift-xctest"]` 本來就把 XCTest 與 Swift Testing 的 `@Test` 兩代並收,見 `scripts/lumos:6873`。這跟 node-jest 一列吃 jest 與 vitest 的做法同一路。
  - 兩個讀者(`_ran_evidence_check`、`_kill_cap`)都從同一格取樣式,見 `scripts/lumos:91119` 與 `scripts/lumos:91590`,設計不用動讀者。
- **略過目錄**:加進共用的 `CODE_SKIP_DIRS`,沒有另建第三張表。
  - `discover_test_methods` 經 `_walk_test_files` 讀 `CODE_SKIP_DIRS`,見 `scripts/lumos:7683`。設計說的「找測試走訪沒略過那個資料夾」與程式相符。
  - 設計還點明另一張 `_STACK_SCAN_SKIP` 本來就有這兩個名字,見 `scripts/lumos:44445`。
- **初始化**:判斷落在 `_init_run_cmd`(`scripts/lumos:44693`),單一語言與多平台兩條路都經它,見 `scripts/lumos:44746` 與 `scripts/lumos:44767`。測試 ⑦ 驗了多平台那條。
  - 範圍 3「只看根目錄這一層」跟 `_init_cs_ambiguous` 只掃根目錄同一個做法,見 `scripts/lumos:44632`。
  - 設計沒寫探測要不要照 `_init_android_probe` 與 `_init_cs_probe` 的「第一次叫才掃、之後沿用」寫法(`scripts/lumos:44649`、`scripts/lumos:44703`)。實作要照那個樣子,在落地時留意即可。

## 2. 命名與錯誤處理:對齊

- **常數命名**:`_SWIFT_PKG_SKELETON_RUN_CMD` 符合 `_<語言>_SKELETON_[修飾]_RUN_CMD` 的形狀,對照 `scripts/lumos:44618` 的 `_ANDROID_SKELETON_RUN_CMD` 與 `scripts/lumos:44627` 的 `_CS_SKELETON_AMBIG_RUN_CMD`。
  - 純套件指令不帶佔位,所以不需要像 Android、C# 那樣另設 `_NOTE` 常數與 init 警告行。這個省略是對的。
- **修法提示**:沿用每格一個 `fix_hint`(單一字串)的寫法。測試 ⑪ 要求提示同時講 `-quiet` 與 Swift Testing,見 `scripts/test_lumos.py:192857`。這跟 jest 那格同時講 reporter 與 vitest 的寫法一致,見 `scripts/lumos:90998`。
- **測試寫法**:新三支測試用 `_load_lumos_inproc`、`_rrf_init`、`_fs_discover`,斷言走 `check(...)`,跟 `t_init_csharp_ambiguous_solution`(`scripts/test_lumos.py:192786`)一樣。
  - 測試名次序是 `t_swift_init_run_cmd_...`,鄰居是 `t_init_csharp_...`。這只是風格,不列。

## 3. 第二種做法:一處不對齊(minor)

- **沒有**引入另一種判讀輸出的方式、另一張略過表、另一種探測方式。
  - 結果檔讀法(C# 那條路)已在 PRIOR-ART 明確不採,並有 RETIRE-IF 掛回。
  - 略過目錄沒另開表。初始化探測沒有另起一套機制。
- **不對齊的一點**:行首錨的定義。
  - jest 的錨是具名常數 `_RAN_EVIDENCE_PREFIX` 加 `(?:^|(?<=\n))` 慣用法,見 `scripts/lumos:90845` 與 `scripts/lumos:90847`。它的前綴片段與個數都有上限,所以刁鑽輸入也是線性。
  - 設計的前綴規則是「行首只有符號與空白」,另起一種寫法。`_RAN_EVIDENCE_PREFIX` 吃不了 ✔、✘:它只收空白、色碼、方括號或 ISO 時間戳、以冒號結尾的前綴,所以另起一種有它的道理。
  - 問題在設計沒說這個新前綴放哪、有沒有長度上限、帶色碼時怎麼辦。
  - 帶色碼要特別提:`_ran_evidence_check` 會先去色碼,但 `_kill_cap` 走的 `_ran_evidence_re` 不去色碼、逐行比,見 `scripts/lumos:91590`。jest 那格的註解專門講這件事,見 `scripts/lumos:90988`。測試 ⑩ 只過得了去色那條路。
  - 引句:「總結行前面的符號隨終端機與版本不同(實測是勾號與叉號)」
  - 建議:在 `scripts/lumos:90845` 旁另設具名常數(例如 `_RAN_EVIDENCE_SWIFT_RE`),符號前綴片段限長,並讓逐行不去色的讀者也吃得到。

severity: minor
blocking: 否

## 4. 落點合不合理:對齊(三項各寫進既有那篇,不用另開)

- **`Systems/bound-tests-gate`**:規格閘筆記把它指為 `_RAN_EVIDENCE` 的家。其中第 27 行 KEY 正在列舉 `swift-xctest` 等 profile 的證據樣式,見 `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md:27`。範圍 1 直接改那一行。
- **`Systems/test-profile-multiplatform`**:它的 responsibility 含「平台測試索引」,筆記裡也有 `discover_test_methods` 與 swift-xctest profile 的 KEY,見 `docs/lumos-toolchain-knowledge/Systems/test-profile-multiplatform.md:35`。第 169 行還寫了「走測試檔時固定略過的資料夾名只有少數幾個」,範圍 2 補在這裡。
  - 沒有任何筆記專管 `CODE_SKIP_DIRS`。九個讀者各有自己的家,只有 `派工鏡頭.md:109` 按名字提到它。這一篇是最近的家,不用另開。
  - 共用清單的影響面(設計「實務隱患」那條)建議也在這篇留一行 `PITFALL:` 或 `WHY:`,免得下一個人只看找測試那一處。
- **`Systems/lumos-cli-lifecycle`**:它的 responsibility 含「初始化(init)」,且已有同類的 C# 初始化 PITFALL,見 `docs/lumos-toolchain-knowledge/Systems/lumos-cli-lifecycle.md:55`。範圍 3 照那個寫法補一條,不用另開。
- 三篇都是 200 至 260 行,有寫負責範圍,各自管的範圍都吃得下這次的小改動。

不對齊共 1 條,其中 major 0 條
