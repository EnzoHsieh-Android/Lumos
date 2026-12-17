severity: major

四問都對照過 `/Users/enzo/harness/lumos-toolchain-srcset` 的 `scripts/lumos` 與 `Systems/` 五篇筆記。

**問 1 分層與依賴方向:部分不對齊**

`_scan_test_path` 這個新名字取代舊樣式的作法,跟既有方向一致。`_kt_sit_path_ok`(`scripts/lumos:49868`)就是把「不是測試加 `_stack_changed_ok`」收成一支。計劃把它改成包 `_scan_test_path`,而且由 `t_kt_situation_segments` 釘住字面只出現一次,這個擺法對齊。

有兩處依賴方向跟既有慣例不同:

- **每支檔有家間接變寬。** `_nodehome_is_test`(`scripts/lumos:60740`)第一步呼叫 `_testmap_is_test`(`scripts/lumos:82479`)。計劃讓 `_testmap_is_test` 去問 `_srcset_is_test_code`,每支檔有家就跟著變寬。
  - 測試地圖原本是刻意窄的規格,`_nodehome_is_test` 的 docstring(`scripts/lumos:60741-60743`)明寫「測試地圖的規格刻意只認 test/tests 資料夾與檔名,不動它」。
  - 當時要放寬每支檔有家,是在 `_nodehome_in_stack_test_dir`(`scripts/lumos:60708`)這一層加,沒有動測試地圖那一支。
  - 這份計劃反過來,從最底層的測試地圖放寬,讓「測試地圖索引」和「每支檔有家」兩道不相干的閘同時變寬。計劃自己在〈回退〉也承認升降版後要 `lumos testmap build` 重建索引。
- **實機驗收去問跟測試棧無關的名字規則。** `_e2e_default_excluded`(`scripts/lumos:58129`)目前是純粹的字面比對。計劃讓它直接呼叫 `_srcset_kind`,而且不要求語言資料夾。這讓它的答案跟 `_srcset_is_test_code` 不同,見 jg2。

jg1
- 引句:「每支檔有家經由測試地圖那一支跟著變寬。」
- file: `scripts/lumos:60741-60743` 寫明測試地圖刻意窄、不動它;既有的放寬走 `_nodehome_in_stack_test_dir`(`scripts/lumos:60708`)。
severity: minor
- blocking: 否。結構(測試地圖到每支檔有家)本來就是既有的單向依賴,只是放寬的落點跟舊例不同,判準是擺放不一致、結構對。

**問 2 命名與參數慣例:大致對齊,有一處不一致**

- 新函式名 `_srcset_name_kind`、`_srcset_kind`、`_srcset_is_test_code`、`_scan_test_path`,都是 `_前綴_動作` 的小寫底線風格。`_testmap_is_test`、`_nodehome_is_test`、`_choice_is_test`、`_rg_is_test_path` 的 `is_test` 命名跟 `_srcset_is_test_code` 對得上。
- `_stack_changed_ok` 現有的選填參數是 `keep_test_ext=frozenset()`(`scripts/lumos:80864`),預設值等於「舊行為」,呼叫端要變才傳。
- 新參數 `srcset` 預設真,預設等於「新行為」,舊行為的呼叫端(新增告警閘)要傳假。兩個參數方向相反,而且兩個都管「這個測試檔要不要掃」,同一支函式出現預設方向相反的兩個旗標。
- 另外,`keep_test_ext` 的 docstring(`scripts/lumos:80876-80877`)寫「只有新增告警閘傳,其他呼叫端不給=照舊排除測試檔」。計劃讓同一批呼叫端再多傳 `srcset=False`,等於新增告警閘要傳兩個旗標才回到舊行為。

jg2
- 引句:「多一個參數 `srcset`(預設真):測試判定=字面樣式中,或(`srcset` 為真而且 `_srcset_is_test_code` 為真)」
- file: `scripts/lumos:80864` 的 `keep_test_ext=frozenset()` 預設是舊行為。
severity: minor
- blocking: 否。命名與預設方向不一致,但結構對。計劃已用範圍 3 的四組測試釘住。
- 補充:`_e2e_default_excluded` 那一列「不限副檔名、不要求語言資料夾」,所以它跟 `_srcset_is_test_code` 的答案不同(計劃預期值表 S5 自己列了這一格例外)。同一份共用分類在不同閘用兩種嚴寬,這是設計內的差異,但等於共用函式沒有真的收成單一答案。

**問 3 第二種做法:不對齊,有一條 major**

- **測試資料夾名單有兩套來源並存。**
  - `_nodehome_stack_test_dirs`(`scripts/lumos:60663`)的 docstring 寫「不另寫清單(對照表多一個,這裡跟著認;t_nodehome_stack_test_dirs_not_required 的漂移守衛釘住)」。
  - Kotlin 的測試資料夾名來自 `TEST_PROFILES["kotlin-junit"]` 的 `dirs`(`scripts/lumos:6795-6801`,只有 `test`、`androidTest`)。
  - 這份計劃另立 `_srcset_name_kind` 的一套名字形狀規則(`test`/`androidTest` 加大寫尾、`*Test` 結尾、`*Main` 結尾),完全不讀 `TEST_PROFILES`。
  - 兩套並存後,`_nodehome_in_stack_test_dir` 認 `src/test`、`src/androidTest`,`_srcset_*` 認變體與跨平台。
  - 計劃寫了「`_nodehome_in_stack_test_dir` 不改……留著,給沒有語言資料夾的舊版面用」,但沒有交代兩套名單衝突時誰說了算,也沒有漂移守衛釘兩者的包含關係。
  - 計劃只釘住「`_rg_is_test_path` 包住共用分類」(S6),沒有釘共用分類包住 `TEST_PROFILES` 的 dirs。
- **「原本的答案,或共用分類」疊加式改法並非專案慣例。**
  - 疊加式本身有先例:`_nodehome_is_test`(`scripts/lumos:60740`)先問 `_testmap_is_test` 再疊 `_nodehome_in_stack_test_dir`;`_choice_is_test`(`scripts/lumos:95375`)先問 `_nodehome_is_test` 再疊 `src/` 下一段的 `Test` 結尾與 `testing`。
  - 這個疊法的共同形狀是只往寬疊一層、單向。
  - 這份計劃讓七處呼叫點各自「原本的答案或共用分類」。`_testmap_is_test` 疊到 `_nodehome_is_test` 再疊到 `_choice_is_test`,等於同一組名字規則被三層重複疊;`_choice_is_test` 裡舊的 `ss.endswith("Test") or ss.startswith("test")` 片段跟 `_srcset_name_kind` 回本機測試或裝置測試是重疊的,計劃沒說要拿掉舊片段。
  - 既有慣例對這種重疊是直接換掉,例如 `_kt_sit_path_ok` 把兩處內聯條件收成一支、原本的內聯被拿掉。
- **跟「四處不共用」註解打架。**
  - 註解在 `scripts/lumos:50221-50224`:「認 e2e、測試路徑的有四處,用途不同、不共用(代碼審 r2 架1,編排者裁放行)」,四處指 `_PITFALL_DIFF_TEST_PAT`、`_testmap_is_test`、`_nodehome_is_test`、`_TEST_INFRA_PATH_RE`。
  - 這份計劃讓前三處都改問同一支 `_srcset_is_test_code`,部分共用;而且七個呼叫點裡的 `_choice_is_test`、`_e2e_default_excluded` 不在那四處之內,等於認測試的地方變成六處以上,共用方式又各不相同。
  - 計劃〈筆記同步清單〉沒有一條要更新這段註解,註解會變成錯的,留給下一個接手的人猜。
  - 這是 code 註解,不是筆記;計劃有「改程式要寫說明」的慣例,但註解更新不在 S7 的清單裡。

jg3
- 引句:「窄判法改問共用分類,一律是「原本說是測試,或共用分類說是測試」」
- file: `scripts/lumos:50221-50224`「認 e2e、測試路徑的有四處,用途不同、不共用」,以及 `scripts/lumos:60663-60664`「從測試棧對照表 TEST_PROFILES 推各棧的測試資料夾,不另寫清單」。
severity: major
- blocking: 是。兩套測試資料夾名單並存(`TEST_PROFILES` 推出來的與 `_srcset_name_kind` 的名字形狀),設計沒有交代誰說了算,也沒有釘兩者的包含關係,是「第二種做法」。之後接手的人要在兩套之間猜。
- 補充:最小改法是讓 `_srcset_name_kind` 的 `test`、`androidTest` 前綴從 `TEST_PROFILES` 的 dirs 推,或在計劃裡明寫兩套的優先序,並加一支測試釘 `_nodehome_stack_test_dirs` 的 `src/` 下名字都被 `_srcset_name_kind` 認。同時更新 `scripts/lumos:50221` 那段註解。

jg4
- 引句:「`_nodehome_in_stack_test_dir` 不改:它原本那條(`src/test`、`src/androidTest` 加同模組 `src/main` 有同副檔名)留著,給沒有語言資料夾的舊版面用。」
- file: `scripts/lumos:60708` 的 docstring 寫「別種語言的測試輔助檔……寧可過嚴,逃生口是 node_home.ignore;要認就把那一棧補進測試棧對照表,這裡自動跟著認」。
severity: major
- blocking: 是。專案的既有逃生路徑是補測試棧對照表,這份改成在對照表之外另立名字規則,等於另開了第二條放寬路徑,也不再用 `node_home.ignore` 當逃生口(後者只對每支檔有家,對風險掃描與實機驗收無效)。這跟 jg3 同根,但落在每支檔有家的擺法,所以單獨列,修 jg3 時一起處理。

**問 4 落點合不合理:部分不對齊**

- `Systems/gradle模組認法`(30 行,管 1 支檔)的 responsibility 是「從檔案位置認出一支檔屬於哪個 Gradle 模組……不負責拿模組去擋什麼」。
- 新共用分類回答的是「這個原始碼集是正式碼還是哪種測試」,跟「屬於哪個模組」是不同的問題。
- 但該節點已經有 WHY 行講版型語料(`t_android_layout_corpus`),而共用分類是語料的主要修補對象,節點小(30 行),有 `src/` 版面脈絡,主題最近。把名字規則講進來,責任描述要跟著擴寫,不然責任欄位與內容對不上。
- 這份計劃寫「新增一節講共用分類的名字規則」,但沒有同時更新 responsibility 欄,這點不一致。
- 另外四篇的擺法:
  - `pitfalls-code-loop`(409 行,20 行 KEY、沒寫負責範圍)已經很大,補一段合理但不該把名字規則全文放在那裡。
  - `每支檔有家`(121 行)補兩行豁免說明可以。
  - `android-e2e-acceptance` 補預設排除與指紋變動合理。
  - `規格閘` 補一句可以。
- 沒有必要另開一篇,但要把 `gradle模組認法` 的 responsibility 擴到包含「原始碼集名稱分類」,並在 `pitfalls-code-loop` 等四篇只放指向它的連結,不重複寫規則。

jg5
- 引句:「[[Systems/gradle模組認法]]:新增一節講共用分類的名字規則、三支函式各自的用途、認不出的四種情況」
- file: `docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md:6` 的 responsibility 欄。
severity: minor
- blocking: 否。落點選對,但責任欄位沒跟著改,說明擺放與鄰居(責任欄要涵蓋內文)不一致。

不對齊共 5 條,其中 major 2 條
