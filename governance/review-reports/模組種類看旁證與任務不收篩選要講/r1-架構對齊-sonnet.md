severity: minor

整份設計的結構都對得上專案現有的寫法。我沒有找到「第二種做法」,也沒有跨層直呼。有兩條 minor,都是命名或落點的細節。我沒有建臨時目錄,所以沒有東西要刪。

## 1. 分層與依賴方向:對齊

- **認的和擋的分開。** `_gradle_android_evidence` 只回「有沒有旁證」,`_gradle_module_android` 只合併「建置檔字樣加旁證」。「擋不擋」仍留在 `_gradle_blocked_tasks`。
  - file: `scripts/lumos:95629`。這支現在就是自己讀建置檔字樣再決定擋不擋,設計只是把 `<模組>:test` 那一行換成問 `_gradle_module_android`。
  - `_gradle_blocked_tasks` 往上只有 `_situation_rule_android_cmd_problem` 一個呼叫端(`scripts/lumos:95792`),呼叫鏈不變。
  - 兩支新函式放在 `_gradle_blocked_tasks` 前面,和 `_gradle_module_candidate`、`_srcset_*` 同一區,位置合理。
- **事後翻譯不越層。** `_gradle_tests_opt_hint` 只讀輸出全文、回一句字串,由 `cmd_guard_kill` 的兩處組結果列的地方接上。殺傷力那層本來就會讀 Gradle 的輸出字樣,有先例:
  - file: `scripts/lumos:33162` 的 `_kill_fail_excerpt` 會摘 `* What went wrong:`。
  - file: `scripts/lumos:35402` 的 `_CHOICE_MERGE_SYSKILL_RE` 認 Gradle 訊息。
  - 兩個結果列位置是 `scripts/lumos:35096` 與 `scripts/lumos:37181`,現況本來就各自呼叫 `_kill_fail_excerpt`,設計照這個雙點寫法。
- **合併補充句不改結構。** 補充句走 `_kill_merge_off(note=…)` 既有參數(`scripts/lumos:36798`),跟 C# 那句同一個接法(`scripts/lumos:36827`)。判斷「找得到 Gradle 段」用既有的 `_gradle_task_list`(`scripts/lumos:95537`)。

## 2. 命名與錯誤處理:大致對齊,一條 minor

- `_gradle_android_evidence` 讀不到就回 None,與鄰居一致:
  - file: `scripts/lumos:95742` 的 `_gradle_has_build` 用 `os.path.isfile`,出錯就回 False。
  - file: `scripts/lumos:95776` 的 `_gradle_module_candidate` 對不上就回 None。
- 訊息的印法不新增通道。擋下的那一行併進 `_situation_rule_android_cmd_problem` 回傳的多行字串,由既有呼叫端印。翻譯句接在說明欄用 `;`,任務名過 `_kill_esc` 並截 60 字,跟同一個函式裡 `_kill_esc(t)[:60]`(`scripts/lumos:95810`)一樣。合併那句仍走標準錯誤。
- **a1(命名與寫法,minor)。**
severity: minor
  - blocking: 否
  - 引句:「名字整個符合裝置測試原始碼集的名字(`_SRCSET_DEVICE_NAME_RE`」
  - file: `scripts/lumos:95577`。「這個名字是不是裝置測試原始碼集」的共用入口是 `_srcset_name_kind(name) == _SRCSET_DEVICE`。
  - file: `scripts/lumos:95580`。`_SRCSET_DEVICE_NAME_RE` 目前只在 `_srcset_name_kind` 內部使用。
  - 設計改成直接拿正規式比對。結果等價,因為裝置那一組是測試那一組的子集。
  - 但專案的做法是「先分類再看種類」,其他呼叫點都走 `_srcset_name_kind`(`scripts/lumos:61122`、`scripts/lumos:96116`)。
  - 反例:`scripts/lumos:98848` 也直接用 `_SRCSET_TEST_NAME_RE`,所以鄰居自己不完全一致,我只判 minor。建議改成問 `_srcset_name_kind`。

## 3. 第二種做法:沒有

- 「這個模組是不是 Android」仍用 `_KT_BUILD_ANDROID` 加 `_android_build_texts`,沒有另寫一套偵測。新增的只是「旁證」,而專案現在沒有任何檔案系統上的 Android 旁證判斷(我搜了 `AndroidManifest`,沒有現成函式)。
- 「從輸出挑錯誤行」沒有重寫。`_gradle_tests_opt_hint` 認的是一個固定的兩行形狀,跟 `_kill_fail_excerpt` 挑錯誤行是不同功能。
- 說明欄接字用 `;`,與 C# 跑法的 `"".join(f";{w}" for w in cr_red)` 同一種。合併補充句走 `note` 參數,與 C# 一樣。
- 版型語料測試(`t_android_layout_corpus`)擴表、改判斷名,沿用既有「已知答錯清單」機制,沒有新增測試手法。

## 4. 落點:合理,一條 minor

- **`Systems/gradle模組認法`:適合放旁證。**
  - 它的 responsibility 寫了「從檔案位置認模組」「src/ 下一層的原始碼集名分類」,旁證正好是這兩件事的延伸。
  - 它明寫「不負責拿種類去擋什麼」,而設計只放「認」,擋的仍在 `_gradle_blocked_tasks`,不衝突。
  - 同步清單要補 responsibility,這個做法對。
- **`Systems/棧別提問表態閘`:適合放訊息多一行。** 它第 102 行已經講情境題人裁事前檢查與 Android 任務檢查讀模組資料夾。
- **`Systems/guard-kill`:適合放翻譯句與合併補充句。** 它第 55 行講 `_kill_merge_ready`、`_kill_merge_off` 與 C# 補充句的接法,翻譯句屬於「基準不綠的結果列」。
- 三篇都不需要另開一篇。
- **a2(命名與位置,minor)。**
severity: minor
  - blocking: 否
  - 引句:「新增 `_gradle_tests_opt_hint(out)`,放在 `_kill_fail_excerpt` 旁邊。」
  - file: `scripts/lumos:33143`。這一帶的常數與函式都叫 `_kill_*`、`_KILL_EXCERPT_*`。`_gradle_*` 系列則集中在 `scripts/lumos:95537` 到 `scripts/lumos:95776`。
  - 這支新函式名字帶 `_gradle_` 前綴,卻放在 `_kill_*` 區,名字和位置分屬兩個家族。
  - 結構不會因此錯。建議二選一:名字改成 `_kill_gradle_tests_opt_hint` 跟著所在區,或位置挪到 `_gradle_*` 區。

不對齊共 2 條,其中 major 0 條
