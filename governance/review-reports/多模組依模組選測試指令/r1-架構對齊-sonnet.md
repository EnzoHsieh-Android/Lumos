severity: minor

沒有附加段(派工詞尾端的圖譜節點段只供參考,沒有「目標架構」規則段)。

## 發現

### F1 路徑檢查借用實機驗收區的函式
severity: minor
blocking: 否
引句:「再用 `_e2e_norm` 正規化(去掉頭尾空白、結尾斜線與開頭的 `./`)」
file: `scripts/lumos:54538`(`_e2e_relpath_err`)、`scripts/lumos:54560`(`_e2e_norm`)

- `_e2e_relpath_err` 目前只有實機驗收設定在用,呼叫處在 `scripts/lumos:54606`、`54621`、`54791`、`54809`。
- 平台設定拿它會是第一個跨區使用。
- 它的錯誤訊息寫死「相對專案根的路徑」(`scripts/lumos:54555`),平台根未必等於專案根,訊息會誤導。
- 它還帶 `E2E_PATH_DEPTH_MAX` 這個 e2e 命名的常數。
- 這不算 major,理由有兩個:
  - `load_platforms` 本來就會呼叫選擇點區的函式(`_platform_compile_flag` 呼叫 `_choice_compile_cmd`,見 `scripts/lumos:6972-6992`)。
  - 我找不到更中性的共用路徑檢查。`_path_special_chars` 只管特殊字元,不管相對、`..`、深度。
- ⚠ 交編排者:要不要把檢查抽成中性名字,或至少讓訊息改成「相對平台根」。

### F2 新函式前綴跟鄰居不同
severity: minor
blocking: 否
引句:「一支小函式 `_plat_entry(pdata, 名字)`:先查 `platforms`、再查 `derived`、都沒有回 None。」
file: `scripts/lumos:6963`、`6972`、`7014`、`28039`、`29367`、`34399`

- 平台相關的既有 helper 一律叫 `_platform_*`:`_platform_cov_flag`、`_platform_compile_flag`、`_platform_declares`、`_platform_test_index`、`_platform_profile_of`、`_platform_name_files`。
- 全檔沒有 `_plat_` 開頭的函式。
- 設計新增的 `_plat_entry`、`_plat_cmd_key` 是第一批。
- 新鍵 `base` 在全檔多半指 git 的基準(`scripts/lumos:21801` 的 `doc.get("base")`、`12100`)。放在平台資料裡有歧義,`base_platform` 較清楚。這點只是順帶提,不另立一條。

### F3 設定錯誤訊息的前綴格式沒寫明
severity: minor
blocking: 否
引句:「格式檢查(不合就丟 `ValueError`,跟 `coverage` 寫錯同一條路」
file: `scripts/lumos:6968`、`6979`、`7071`

- 既有的 `ValueError` 訊息一律是「設定檔 {where}.鍵 要是…,現在是 …」,`where` 是 `platforms['<平台>']` 或 `test`。
- 設計只寫「訊息點名鍵」。
- 實作會把 `_e2e_relpath_err` 回的字串(沒有 `where`)包成 `ValueError`。S1 預期值表也只要求訊息含 `module_cmds`。
- 建議在條款裡寫明沿用 `設定檔 {where}.module_cmds[...]` 的格式,不然會多出一種訊息長相。
- 型別檢查丟 `ValueError`、各入口照設定錯誤處理這條路是對齊的。

### F4 落點:四篇各補一行,其中一篇的負責範圍明寫不收
severity: minor
blocking: 否
引句:「[[Systems/test-profile-multiplatform]]、[[Systems/bound-tests-gate]]、[[Systems/guard-kill]]、[[Systems/gradle模組認法]] 各補摘要行」
file: `docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md:6`(responsibility 欄)

- `gradle模組認法` 只有 3.3KB,責任欄寫「不負責模組該跑哪個測試任務」。補「模組指令表」摘要行會超出它的範圍。它只該收 `_gradle_build_dirs_fs` 這個抽出的函式。
- `test-profile-multiplatform` 是 `load_platforms` 與 `compile_check`、`coverage` 這類平台鍵的家(23KB)。設定鍵、衍生平台、共用查法的主說明該住這篇。它目前沒寫責任欄,補主說明時要順手補上。
- `bound-tests-gate`(70KB)與 `guard-kill`(91KB)已經很大。這兩篇只寫各自的判定與分組差異,加連結指回主說明。
- 四篇各寫一份,以後會漂移。專案已有這方面的前例:記憶「散落同步要守衛」。
- 判斷是「既有那一篇」而不是另開一篇,因為內容主要是 `load_platforms` 的延伸。
- 不另開一篇的條件是主說明保持短。如果寫出來超過一屏,再考慮另開。

## 四問

**1. 分層與依賴方向:部分對齊。**
- `load_platforms` 回傳目前是 `{multiplatform, default_platform, platforms}`(`scripts/lumos:7131`)。多加一個頂層鍵 `derived`、`platforms` 內容不變,是純加法。
- 不放進 `platforms` 的理由站得住:`resolve_test_refs`、`_split_test_ref` 把 `platforms` 當前綴表。衍生名含 `@`,不符合 `_TEST_PLAT_LIKE_RE` 的 `[A-Za-z0-9_-]+`,也不會跟使用者寫的前綴撞。
- 抽 `_gradle_build_dirs_fs` 跟 `_gradle_build_dirs_at`(`scripts/lumos:91450`)成對,`_gradle_module_candidate`(`91474`)現有的內嵌段正好是它。方向對。
- 呼叫方向是 `_run_bound_tests` 與 `cmd_guard_kill` 呼叫 `_module_cmd_targets`,再呼叫 `_platform_name_files` 與 `_gradle_module_of`,沒有反向依賴。
- `_e2e_` 借用見 F1。

**2. 命名與錯誤處理:大致對齊。**
- 鍵名 `module_cmds` 跟 `run_cmd`、`compile_check` 同風格。
- 結果列只在有衍生平台時才多 `module` 欄,跟既有「列上附帶欄位」的做法一致(`scripts/lumos:29538` 的 `**extra`)。
- 不對齊的部分見 F2、F3。

**3. 第二種做法:沒有引入。**
- (a) 對齊。設計沒有另建索引,直接用 `_platform_name_files(p)` 加呼叫端自帶的 `cache` 字典。`_residual_test_files`(`scripts/lumos:34437`)和 `_redbase_find_one`(`16489`)已是同一寫法。
  - 它也沒有給 `_platform_test_index` 加回傳值,避開了 `test-profile-multiplatform.md:44` 否決過的兩條路:多加回傳值、判讀端自掛快取。
- (b) 專案裡沒有「同根多平台」或「平台別名」的機制,衍生平台是新概念。不過它只用兩處查表,範圍收得很窄,而且是在被點名的流程裡才用。⚠ 沒有既有做法可對,不硬判。
- (c) 專案裡沒有針對合約測試判定的合成規則。慣例是命名的 `_X_RANK` 字典加 `max` 或 `min`(`scripts/lumos:9426`、`21567`、`25815`、`41729`)。
  - 設計的「紅 > 證不出 > 沒指令 > 綠」是自訂優先序,但形狀符合慣例,實作時也寫成 `_X_RANK` 表即可。⚠ 順序本身沒有前例,不硬判。
- 另有一點:選擇點與人裁路徑還留 4 處手拼設定鍵(`scripts/lumos:31610`、`90835`、`91511`、`94016`)。目前計劃明寫留給後半,但在那之前同一件事會有兩種拼法。這是已申報的暫時狀態,不列為發現。

**4. 落點:見 F4。**
- 主說明放 `test-profile-multiplatform`。
- `gradle模組認法` 只記 `_gradle_build_dirs_fs`。
- 另兩篇各寫自己判定的差異並連回主說明。

不對齊共 4 條,其中 major 0 條。
