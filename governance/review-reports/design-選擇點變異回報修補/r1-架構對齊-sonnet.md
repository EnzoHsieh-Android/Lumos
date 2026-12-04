severity: major

## 1. 分層與依賴方向:不對齊(一條 major,其餘對齊)

**對齊的部分**
- **規則包常數與自檢。**
  - `CHOICE_FIRST_CAND` 放規則包 `check.py`,由 `choice_tables` 多交一鍵 `first`。
  - 對照鄰居 `CHOICE_TIERS`、`CHOICE_KILL_HINTS`:同樣是常數、`choice_tables` 帶出、主程式用 `tables.get(...)` 取。
  - file: `configs/ast-grep/kotlin-android/check.py:1420`、`1534`,`scripts/lumos:81900`。
  - 自檢要看解析後的列,所以放在讀完列之後。這跟 `_choice_retired_problems(text, out["choice"], rules_dir)`(`check.py:1560` 附近)同一做法,結構對。
- **挑壞法加參數。** `_choice_pick_iter` 與 `_choice_pick` 各多一個具名參數 `first`,跟 `tiers` 一樣只轉手。file: `scripts/lumos:81730`、`81789`。
- **判 Gradle。** 用既有的 `_gradle_task_list`(`scripts/lumos:80745`,內部已經走 `_is_gradle_head`),沒有另寫判法。
- **`_choice_kill_judge` 回傳多一個元素。** 唯一呼叫端是 `scripts/lumos:83354`,改動範圍可控。

**不對齊:`gradle` 欄放進共用的 `cmd_guard_kill`**
- 設計要在 `cmd_guard_kill` 裡判 run_cmd 是不是 Gradle,結果列多一欄 `gradle`,還要加進三處白名單(`_KillHooks.flush` 的 `on_row`、`result_out["rows"]`、kill-log)。
- 這個欄位只有 choice-kill 的 `finish` 會讀,拿來印 Android 閒置上限提示。
- 既有慣例相反:只為 choice-kill 用的派生資訊放在 `_KillHooks`。
  - 例如「壞法編不過」的 `_compile_err`,由 `_KillHooks.note`(`scripts/lumos:29668`)標,再由 `flush` 輸出成 `compile_error`(`scripts/lumos:29655` 附近)。
  - 這個欄位平常不給使用者看,只在 choice-kill 傳 hooks 時才存在。
- 設計改成寫進 `result_out["rows"]` 與 kill-log,連不傳 hooks 的一般 `guard kill`(含 `--json`)輸出都會多一欄。這會動到 guard-kill 合約行(`--json` 純度)所在的輸出面。
- 引句:「這兩欄要進三處白名單:`_KillHooks.flush` 交給 `on_row` 的列(連同 `cmd_guard_kill` docstring 的 on_row 欄位清單)、`result_out["rows"]`、kill-log 列。」
- 替代做法:`timeout_s` 是這次 guard-kill 呼叫自己才知道的事實(`m_timeout`,`scripts/lumos:29482`),放共用層合理。`gradle` 可以由 choice-kill 呼叫端用它手上的 run_cmd 自己判,或比照 `_compile_err` 走 hooks,不必進共用層與三處白名單。
- 這是跨層的第二種放法,所以判 major。
severity: major
blocking: 是

## 2. 命名與錯誤處理:大致對齊(一條 minor)

**對齊的部分**
- **擋下訊息。** 「擋下:…」加 rc 2 就是 `_situation_rule_say`(`scripts/lumos:80135`),鄰居衝突訊息都這樣寫,例如 `scripts/lumos:85586`、`86390`。
- **自檢回報。** 回報問題的格式 `(<選擇點表>, 原因)` 與 `_choice_tier_problems`(`check.py:1565`)、`_choice_hint_problems` 一致。
- **規則包常數名。** `CHOICE_FIRST_CAND` 跟 `CHOICE_TIERS`、`CHOICE_KILL_HINTS` 的前綴一致。

**不對齊:帳上 reason 前段寫成字面字串**
- 治理帳統計靠 reason 冒號前段當鍵。既有做法是把它抽成具名常數 `_CHOICE_BASE_RED`(`scripts/lumos:18578`),統計處(`18766`)與判定處(`82366`)共用這一個。
- 設計卻把「壞版測試跑超過時限」寫成字面,放在 `_choice_kill_judge` 與 `finish` 兩處,統計又要靠它。這兩處日後漂移,統計就會悄悄拆成兩個鍵。
- 引句:「帳上 reason 的冒號前段(治理帳統計「跑不出結果原因」用它當鍵)固定成「壞版測試跑超過時限」」
- 結構對,只是沒用同一種常數寫法。
severity: minor
blocking: 否

## 3. 第二種做法:大致沒有(一處 ⚠)

- **選項衝突表。**
  - 設計寫了一張四模式對九個選項的互斥表,不用 argparse 的 `add_mutually_exclusive_group`。
  - 專案裡處理選項衝突的主流是 parse 後的內嵌判斷或小 helper,例如 `_choice_reach_only_clash`(`scripts/lumos:85578`,`(旗標, 是否給了)` 清單加一句擋下)、`scripts/lumos:19901`、`23203`、`86390`。
  - `add_mutually_exclusive_group` 只在 `blind-judge` 用過一處(`scripts/lumos:90312`),沒有「專案標準做法」可對。
  - 設計的表跟 `_choice_reach_only_clash` 是同一家族,只是更大、改成資料驅動。這算是同家族的放大,不算第二套。
  - ⚠ 交編排者:專案裡找不到第二張資料驅動的互斥表。四主模式全寫成矩陣,可能比逐模式一個 `_xxx_clash` helper 多一種寫法。要不要統一我不硬判。
- **Gradle 判法。** 沒有另一種,見第 1 問。
- **自檢慣例。** 沒有另一種,見第 1、2 問。

## 4. 落點:對齊(⚠ 一則提醒)

- **`Systems/規格閘`**
  - 它的 responsibility 已明列 choice-layer 的判讀材料、記錄與撤回,以及每行挑壞法。choice-kill 逾時與存活訊息的 WHY 也放這裡。
  - 既有選擇點 WHY 都集中在這篇,所以不另開。
  - ⚠ 這篇已 152KB、293 行,檔案很大。但這是專案既有的集中放法,不是新做法。
- **`Systems/guard-kill`**
  - 逾時列的 `timeout_s` 與 detail 字樣在它的範圍內(193 行,管 1 支檔)。
  - 它已經收了 choice-kill 傳進來的選用參數的 WHY,例如 `docs/lumos-toolchain-knowledge/Systems/guard-kill.md:49`。
  - 若依第 1 問把 `gradle` 移出共用層,這篇就不必寫那個欄位。
- **`Systems/kotlin規則包`**
  - `CHOICE_FIRST_CAND` 與自檢跟 `CHOICE_TIERS`、`CHOICE_KILL_HINTS` 同寫法,WHY 先例就在這篇(`docs/lumos-toolchain-knowledge/Systems/kotlin規則包.md:109`、`112`)。
  - 165 行,管 5 支檔,落點合理。
- 專案裡沒有專屬的 choice-kill 節點(`Systems/` 下 grep 無),所以不拆新篇是順著現況。

不對齊共 2 條,其中 major 1 條
