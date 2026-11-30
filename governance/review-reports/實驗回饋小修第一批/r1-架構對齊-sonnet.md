severity: major

**1. 分層與依賴方向**

改動都落在 `scripts/lumos` 裡既有的函式內,沒有跨層直呼,呼叫方向也沒變。有一處新增的分支違反既有的單一源慣例,算在第 3 問。

severity: minor
blocking: 否
- 第 1 項要在 `_codeloop_record_valid_ex`(`scripts/lumos:76852`)額外加一道放行清單專用的模式檢查,擋 `100755` 與 `120000`。
- 既有做法是所有「簿記資料夾裡有沒有程式」的判斷都交給 `_codeloop_bookkeeping_code`(`scripts/lumos:76892`)。它已經擋 `100755`,內容與副檔名也走同一套檢查。
- 計劃把放行清單排除在那個函式之外,再另寫一道模式檢查。同一類判斷因此出現兩處實作。
- `.json` 不在 `_nodehome_code_kind` 的程式副檔名清單裡(`scripts/lumos:50380`),所以不排除也不會誤判成程式。傳進去只缺 `120000`,可以在那個函式補上。
引句:「排除之後少了那支函式的「可執行模式」檢查,所以放行清單另做一道」

**2. 命名與錯誤處理**

- 測試名 `t_record_valid_waivers_bookkeeping`、`t_pass_dirty_lists_waivers`、`t_kill_merge_need_counts_uncached`、`t_bj_steps_use_missing`、`t_choice_kill_no_recipe_survived_banner` 的前綴風格跟既有一致。既有測試名有 `t_codeloop_pass_lists_dirty_bookkeeping`(`scripts/test_lumos.py:809`)、`t_codeloop_pass_survives_bookkeeping_commits`(`:27778`)和 `t_choice_kill_*` 系列。
- 前三條用 `t_record_valid_…`、`t_pass_dirty_…` 這種不帶 `codeloop` 的前綴,跟既有 `t_codeloop_*` 不完全一致,但只是命名差異。
- 新常數 `_RECORD_VALID_EXTRA_FILES` 的命名跟 `_BOOKKEEPING_FILES` / `_BOOKKEEPING_DIRS` 風格一致。它的問題是結構上多了第二份清單,放在第 3 問。
- 訊息語氣沿用既有的「放行檔」。

severity: minor
blocking: 否
- 第 4 項的判斷條件寫成 `source` 是 `_CHOICE_KILL_GATE`。
- 既有的旁路判斷是用 `src_tag != _CHOICE_KILL_GATE`(`scripts/lumos:28769-28770`)。`src_tag` 是 `source or (_SITUATION_RULE_SOURCE if recipes_override is not None else None)`。
- 計劃沒有說明該比 `source` 還是 `src_tag`。行為上相同,因為 `_SITUATION_RULE_SOURCE` 不等於 `_CHOICE_KILL_GATE`。但同一個函式內該用同一個變數。
引句:「`cmd_guard_kill` 在 `source` 是 `_CHOICE_KILL_GATE` 時不印「✗ 有配方 SURVIVED……」與「✗ 全部弱證據……」兩句」

**3. 第二種做法**

severity: major
blocking: 是
- 新常數 `_RECORD_VALID_EXTRA_FILES` 跟 `_BOOKKEEPING_FILES` 並列了第二份「哪些檔算簿記」的清單。
- 專案已經多次明文反對這種做法:
  - `scripts/lumos:42555` 寫「簿記檔白名單(單一源…兩處分開寫過會漂移)」。
  - `scripts/lumos:14115` 寫「自開正則=第二套判準會漂」。
  - `scripts/lumos:74823` 寫「不自開第二份判準」。
  - `pitfalls-code-loop` 的 KEY 行寫明「共用同一組常數」。
- 同類先例是往 `_BOOKKEEPING_FILES` 補檔。canary-log、bypass-log 在 2026-08-27 補入,kill-log、signoff-log 在 2026-09-06 補入,`governance/drift-acks.jsonl` 與 `drift-fixes.jsonl` 也是同樣補法。連 `.lumos/e2e-records/` 都是補進 `_BOOKKEEPING_DIRS`。
- 計劃只用「八個以上呼叫端」當理由不補進單一源。那個理由其實是「放行清單不該被小改動閘等其他消費者當簿記」,屬於範圍決定,不是結構理由。
- 既有的 `_codeloop_bookkeeping_code` 對 `_BOOKKEEPING_FILES` 裡的檔本來就不做模式檢查(`scripts/lumos:76854` 的過濾)。放行清單走「在單一源之外加例外清單」的方式,是專案裡原本沒有的做法。
- 既有的 `_BOOKKEEPING_FILES` 是否同時是八個以上消費者共用,我只掃了 grep 結果,沒逐個確認每個消費者的語意。
引句:「新增常數 `_RECORD_VALID_EXTRA_FILES = (_LINT_NEW_WAIVERS_REL,)`;`_codeloop_record_valid_ex` 判「其後的檔皆簿記」時,這個常數裡的檔也算」

severity: major
blocking: 是
- `_codeloop_print_dirty_bookkeeping`(`scripts/lumos:74837`)寫明只沿用 `_BOOKKEEPING_FILES`,不自開第二份判準。計劃要讓它再讀第二個常數,等於在這支函式裡也並列兩份來源。
引句:「`code-loop pass` 留痕之後印「這幾個簿記檔還沒提交」的那份清單也把放行清單列進去」

severity: minor
blocking: 否
- 用 `source` 分流輸出有先例。`scripts/lumos:28770` 是用 `src_tag != _CHOICE_KILL_GATE` 決定寫不寫殺傷力帳本。
- 另外 `_backing_kill_rows` 也是以 `source` 非空略過。
- 但先前都是分流「寫帳」,第 4 項是第一次用它分流「標準錯誤的橫幅」。沒有新機制,屬於同一個參數的擴用。
- Systems/guard-kill 的 WHY 行也把 `source` 說成「記到殺傷力帳本」(`guard-kill.md:49`)。第 4 項補寫時要順手改那句的語意。
引句:「第 3、4 項是訊息修正,沒有新機制。」

第 2 項(`need` 改成只算缺基準的支數)與第 3 項(`_kt_bj_howto` 加 `--missing`)沿用既有函式與參數,沒有新做法,對齊。

**4. 落點**

- Systems/guard-kill 已經管 `cmd_guard_kill` 與 `_kill_merge_ready`,而且已有 `source`、`merge`、`_kill_merge_ready` 的 WHY(`guard-kill.md:49,55`)。第 2、4 項補在這篇合理,對齊。
- Systems/pitfalls-code-loop 有簿記白名單豁免的 KEY(`pitfalls-code-loop.md:47,50,64`),落點也是它。第 1 項補在這篇對。
- 第 3 項的 `_kt_bj_howto` 是盲判步驟。計劃的 lands_in 沒列出這項的落點,只在範圍 5 寫補 skill 與 command 文件。我沒查到盲判在圖譜裡的歸屬篇(⚠ 沒做 `lumos search` 確認)。

severity: minor
blocking: 否
- 範圍 3 改了 `_kt_bj_howto` 與 `--missing` 的步驟,但範圍 5 的文件清單沒把它寫進任何 Systems 筆記。
- 既有做法是每個行為改動都寫回該檔的家(CLAUDE.md 鐵則 5)。
- 第 3 項至少該指出寫進哪一篇。
引句:「第 3、4 項是訊息修正,沒有新機制。」

不對齊共 5 條,其中 major 2 條
