severity: minor

整份沒有「第二種做法」或跨層直呼,結構對。有三條命名與落點上的小出入。

## 1. 分層與依賴方向:對齊
- `_gradle_android_evidence` 與 `_gradle_module_android` 放在 `_gradle_blocked_tasks` 前面(`scripts/lumos:95629`)。`_gradle_` 開頭,跟 `_gradle_test_module`(`scripts/lumos:95552`)、`_gradle_module_parts` 同一帶。
- 旁證 c 重用 `_srcset_name_kind`(`scripts/lumos:95577`)判出 `_SRCSET_DEVICE`,沒有另寫一套名字規則。專案裡沒有現成的清單檔或 `res` 偵測(搜過 `AndroidManifest`、`src/main/res` 都沒有),所以旁證本身不是重複。
- 呼叫方向沒變:`_situation_rule_android_cmd_problem`(`scripts/lumos:95792`)呼叫 `_gradle_blocked_tasks`,後者呼叫新的 `_gradle_module_android`。
- 合併那一行用 `_gradle_task_list`(`scripts/lumos:95537`)判「找得到 Gradle 段」。`_choice_merge_shape`(`scripts/lumos:35418`)本來就這樣判,沒有第三種認 Gradle 段的寫法。
- 新增的 `_kill_gradle_tests_hint` 放在 `_kill_fail_excerpt`(`scripts/lumos:33162`)旁邊,命名跟這一帶的 `_kill_` 開頭一致。

## 2. 命名與錯誤處理:大致對齊,有兩條不一致
- 失敗時回空字串、回 None 表示判不出,跟 `_kill_fail_excerpt` 和 `_gradle_test_module` 一致。
- 任務名先 `_kill_esc` 再截 60 字,跟 `scripts/lumos:95822` 一致。
- 「合併」補充句走既有的 `_kill_merge_off(..., note=)`(`scripts/lumos:36798`),原因字串不變。
- 兩句翻譯句最長約 193 字,在 `_KILL_EXCERPT_LINE = 200`(`scripts/lumos:33141`)以內。
- 剝色碼用 `_ANSI_RE`(`scripts/lumos:91224`),跟測試輸出證據那一帶同一支。

a1
severity: minor
blocking: 否
對照:`cmd_guard_kill` 組結果列的那一段(`scripts/lumos:35090-35098`)與 `_kill_merge_emit`(`scripts/lumos:37181`)。設計要在這兩處各寫一遍「說明欄接 `;` 加句子、失敗摘錄第一行放句子、再整個截 `_KILL_EXCERPT_MAX`」。專案對這種拷貝有前例:`_gradle_module_parts` 的說明寫著「原本複製兩份」,被架構席點過。`_kill_gradle_tests_hint` 本身共用,但組兩個欄位的接法沒有共用。另外,既有 C# 寫法(`scripts/lumos:35098`)接完不再截,設計多加一次截斷。
引句:「回了句子就放兩個欄,照選擇點 C# 跑法在同一處的既有寫法」

a2
severity: minor
blocking: 否
對照:`_gradle_args_tasks` 的 `values`(`scripts/lumos:50715`)是中性名字。這個檔裡的 `why` 慣例是「一句原因字串」,例如 `pre, why = _kill_merge_pre(...)` 和 `_kill_merge_off(..., why, ...)`。設計把字典參數取名 `why`,而且呼叫端 `_situation_rule_android_cmd_problem` 已有一個清單叫 `whys`(`scripts/lumos:95808`),同一個函式裡會出現 `why` 字典和 `whys` 清單。結構(呼叫端給字典、函式往裡填)是對的,只是名字會讓人猜。
引句:「`_gradle_blocked_tasks` 多一個選填參數 `why=None`」

## 3. 第二種做法:沒有
- 回報原因給呼叫端:`why` 字典就是 `_gradle_args_tasks` 已有的 out-param 寫法。
- 剝色碼、截字、跳脫:都用既有的 `_ANSI_RE`、`_kill_esc`、`_KILL_EXCERPT_MAX`。
- 逐行整行比對:沿用 `_kill_fail_excerpt` 的切法(`\n` 切、去行尾 `\r`)。
- 原因同時放兩欄:照 `cmd_guard_kill` 裡選擇點 C# 跑法的既有做法(`scripts/lumos:35094-35098`)。

## 4. 落點:大致合理,有一條小缺口
- **`Systems/gradle模組認法`(118 行)**:合理。旁證與 `_srcset_name_kind` 的分類同屬「認模組」。它的 responsibility 寫「不負責拿模組去擋什麼」,擋的部分留在別篇,所以補一句 responsibility 就夠,不必另開。
- **`Systems/guard-kill`(310 行)**:合理。結果列、`fail_excerpt` 和合併快篩的 `_kill_merge_off` 本來就在這篇(第 65 行)。
- **`Systems/棧別提問表態閘`(248 行)**:大致合理,因為「Android 任務檢查讀模組資料夾的建置檔」已寫在第 102、241 行。

a3
severity: minor
blocking: 否
對照:`Systems/棧別提問表態閘.md` 的 responsibility(第 6 行)只寫「棧別效能檢核題與 Android 情境題的表態、盲判、情境題出處核對與段放行」。事前檢查「擋下的 test 任務」不只人裁在用,選擇點的 `_choice_kill_precheck` 也呼叫它,而 Systems 下沒有任何一篇點名 `_choice_kill_precheck`。同步清單替 `gradle模組認法` 補了 responsibility,但這篇只新增一條 WHY,沒補 responsibility。
引句:「另新寫一條 WHY 講擋下的 test 任務怎麼判(這篇現在沒有一段講這條規則)與原因句會點名依據」

不對齊共 3 條,其中 major 0 條。我沒有建臨時目錄,字面指令 `rm -rf /tmp/lumos-seat-work/模組種類看旁證與任務不收篩選要講/架構對齊-sonnet` 已跑,該層不存在。
