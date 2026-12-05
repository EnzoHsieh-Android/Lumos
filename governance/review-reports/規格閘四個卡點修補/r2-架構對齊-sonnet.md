severity: major

**1. 分層與依賴方向:不對齊**

- 現況是 `_nogo_full_review_gate` 只被 `_spec_gate_push_light` 呼叫。證據在 `scripts/lumos:17662` 與 `scripts/lumos:17667`。
- 兩個上層呼叫端 `_spec_gate_push_one`(`scripts/lumos:17732`)與 `_spec_gate_push_nogo_only`(`scripts/lumos:17711`)只經由 `_spec_gate_push_light` 取得「這份計劃要不要審」的判定。`_spec_gate_push_light` 也包辦兩條出口的組句。
- 修訂稿範圍 2 要這兩支在規則密集時直接呼叫 `_nogo_full_review_gate`,等於繞過 `_spec_gate_push_light`,屬跨層直呼。
- 較一致的接法,是讓 `_spec_gate_push_light` 或它的同層兄弟(例如傳入「規則密集」旗標的 -std-only 版)吃這個判定。
- 其餘對齊:
  - 生效日走 `_plan_effective_day`,與預期值表同一支(`scripts/lumos:14745`)。
  - 輸出路徑 `_nogo_light_cmd(…, std=True)` 對得上(`scripts/lumos:16219`)。
  - 不比內容指紋、只綁 `_nogo_review_unbound` 的路徑與快照檢查,沿用既有組件。
  - 門判定不動,對齊。

**2. 命名與錯誤處理:大致對齊,有 minor**

- 常數 `_DENSE_*` 與 `_DENSE_RULE_VERSION` 比照 `_DOOR_RULE_VERSION`(`scripts/lumos:14275`)與 `_SMALL_CHANGE_RULE_VERSION`(`scripts/lumos:14319`)的命名,可以。
- 回字串原因的做法與 `_spec_gate_push_light` 一致。
- `voluntary` 欄位登記在 `_GOV_FIELD_TYPES`(`scripts/lumos:19285`)與 `_gov_row` 白名單(`scripts/lumos:19425`),與 `origin` 同處,對齊。
- 事件寫法、留痕欄位與提示印法有不一致,見發現 4 到 9。

**3. 第二種做法:不對齊**

- 預期值表列數另寫一套計數(發現 2)。
- 條款數字另寫一套標記與前綴剝除(發現 3)。
- 留痕與推送前讀簽另有小分歧(發現 5、7)。

**4. 落點:對齊**

- 計劃的 `lands_in` 四篇都已存在,寫進既有節點、不另開,合理。
- `Systems/規格閘` 的 about_code 是 `scripts/lumos`。它的責任範圍已涵蓋判門、簽核寫入、推送前讀留痕與範圍覆蓋,規則密集與自願簽放這裡對。
- `Systems/lumos-cli-write` 已有 `_about_code_path` 與 `new --code` 的 KEY(該篇第 28 行),範圍 1 放這裡對。
- `skills/lumos-design-loop/SKILL.md` 確實沒有任何節點的 about_code 列它。我用 `grep` 查過,只有 `templates.md` 掛在 `每輪修補差異派工`。
- 把它認到 `Systems/design-loop` 合理:該篇正文開頭就寫「`skills/lumos-design-loop/SKILL.md` ——…」。
- `templates.md` 留在 `每輪修補差異派工`,有該篇已記 §0、§5、§6、§3.1 派工詞的先例(該篇第 77、79 行),對齊。
- 對 `Projects/雙向門放行_計劃` 用 `decision-add`,該篇本來就有 `decisions:`(該篇第 20 行),對齊。
- 同步點清單與各檔的家先查,屬流程,不判。

**發現**

1.
severity: major
blocking: 是
引句:「命中就走 `_nogo_full_review_gate`(-std 編號,或原編號帶輪次)判」
- 兩個上層呼叫端直接叫底層 `_nogo_full_review_gate`,繞過 `_spec_gate_push_light`。
- 對照:`scripts/lumos:17662`、`scripts/lumos:17667`、`scripts/lumos:17711`、`scripts/lumos:17732`。
- 這個函式現在只有 `_spec_gate_push_light` 呼叫(用 `grep` 對過)。

2.
severity: major
blocking: 是
引句:「行首最多 3 個空白、以 `|` 開頭的行才算(縮排 4 格是程式碼區塊,不算)」
- 預期值表列數另寫一套計數:分隔列用「只含 `|-:` 空白」判、表頭用「緊接分隔列上一行」判、空列用「每格都空」判。
- 現成的是:
  - `_expected_table_lines`(`scripts/lumos:14891`,同一個 `lead_ok` 判法,只取第一段)。
  - `_expected_split_cells`(`scripts/lumos:14867`,「每格皆空」本來就要靠它拆格)。
  - `_EXPECTED_SEP_RE`(`scripts/lumos:14629`)。
- 修訂稿沒有說重用或擴充這幾支,等於同一份「什麼是一列表格」的規則存兩份。
- 預期值表檢查日後改 lead 判法時,規則密集的計數會漂掉。

3.
severity: major
blocking: 是
引句:「先拿掉行首的清單編號(`1.`、`-`、`a.`、`一、`這類前綴)」
- 條款數字計數另寫標記與前綴剝除,而專案已有統一路徑。
- `_clause_body_of(line, keep_code=True)`(`scripts/lumos:14122`)已經:
  - 用 `_CLAUSE_LEAD_RE` 與 `_CLAUSE_ENUM` 剝行首清單前綴與 `[SN]`(`scripts/lumos:13967` 到 `13968`)。
  - 剝 `INV_TAG_RE`、`MANUAL_REF_RE`、`[keeps]`,並用 `_scope_marks_strip` 剝 `[scope:]`。
  - 保留反引號內文字,正好是修訂稿要的「反引號裡的數字照數」。
- 修訂稿說 `INV_TAG_RE` 認得 `[scope:]`,但 `_INV_TAG_KEYS`(`scripts/lumos:6115`)沒有 scope。
- 這說明作者沒對到既有剝除路徑。實作若照字面寫,會再開一套會與條款正文判法漂移的剝除規則。
- 應改成「先 `_clause_body_of(行, keep_code=True)`,再多剝 YYYY-MM-DD 日期」。

4.
severity: minor
blocking: 否
引句:「擋下記治理事件 kind=dense-review-missing(另立種類,不混進 `nogo-light-review-missing` 的計數;寫法同 `_nogo_light_block_event`,hard 為真)」
- `_nogo_light_block_event`(`scripts/lumos:17685`)把 kind 寫死,而且兩個呼叫點(`scripts/lumos:17734`、`scripts/lumos:17886`)對任何非空的 `light` 原因都記 `nogo-light-review-missing`。
- 規則密集的擋下若走同一個 `light` 變數,會被誤記成輕量審的計數。修訂稿沒寫怎麼切開。
- 同一份計劃的 `low-after-impl` 走 `_gate_event`(`scripts/lumos:1850`),`dense-review-missing` 卻走較舊的 `_append_governance_log`(`scripts/lumos:1992`)。
- 同為 hard 擋下的鄰居 `sources-missing`、`scope-missing`、`expected-unsigned`(`scripts/lumos:15368`、`15606`、`17967`)都走 `_gate_event`。
- 前兩者還有帶指紋去重的 `_*_block_event` 包裝。`low-after-impl` 直接內聯、不去重(〈實務隱患〉已承認)。
- 結構還算對,但同一份計劃裡兩種寫帳方式並存,建議統一。

5.
severity: minor
blocking: 否
引句:「留痕多記 `dense: {rows, numeric_clauses, version}`,`needs_light_review` 照舊只看不做清單,另記 `needs_full_review`」
- 鄰居的留痕欄位是頂層平鋪:`door_rule`、`small_change_rule`、`nogo_skipped_n`、`needs_light_review`(`scripts/lumos:15787` 到 `15794`)。
- 修訂稿新增巢狀的 `dense` 加版本,另加第二個「要不要審」布林。
- `needs_light_review` 只寫不讀(`scripts/lumos:15794` 的註解自承推送前現算,`grep` 全檔也只有這一處),`needs_full_review` 會是第二個無讀者的旗標。
- 屬欄位形狀不一致,結構沒壞。

6.
severity: minor
blocking: 否
引句:「比對理由字串結尾、或讓 `_about_code_path` 多回一個理由代碼」
- `_about_code_path`(`scripts/lumos:34722`)的慣例是回 `(路徑, None)` 或 `(None, 理由字串)`,有 3 個呼叫端(`scripts/lumos:13069`、`34781`、`36361`)。
- 修訂稿把「怎麼分出找不到」留給實作,其中一個選項是比對訊息字串結尾,這是專案沒有的做法(靠訊息文字判分支)。
- 建議計劃就定案為理由代碼或第三個回傳值,並說明 lint 呼叫端要跟著處理。

7.
severity: minor
blocking: 否
引句:「有任一筆的 table_sha 等於現在的表指紋就印」
- 規格閘新印的簽核一行,「同推送前的判法」是在 `_expected_push_one` 內聯的 list comprehension 裡寫的(`scripts/lumos:17966`)。
- 修訂稿沒說抽成共用的一支。實作時很可能第二次手寫同樣的「kind、plan、table_sha 型別與 NFC 比對」。
- 建議在計劃寫明抽共用函式。

8.
severity: minor
blocking: 否
引句:「沒過擋下並只講 -std 那一條出口」
- 推送前擋下的標題與尾段由 `_spec_gate_push_bad_head` 與 `_spec_gate_push_bad_tail`(`scripts/lumos:17969` 到 `17998`)依種類標籤組。
- 預設標題是「風險低計劃沒過(風險低不派審,推送閘是它唯一的閘)」,規則密集擋下會顯示與新規則矛盾的字樣。
- 不做清單的輕量審擋下也走這個預設標題,是既有現況;但新增擋下種類時,鄰居的慣例是補標籤與標題分支。
- 修訂稿沒提這兩支,也沒把它們列進同步點。

9.
severity: minor
blocking: 否
引句:「環境變數 `LUMOS_DENSE_REVIEW_SINCE` 供測試覆寫(同 `_expected_since` 的寫法)」
- 較新的鄰居 `_plan_sources_since`(`scripts/lumos:14993` 起)在覆寫生效時往 stderr 講一次,防止殘留變數讓守衛無聲失效(該函式註解提到代碼審 r1 資安 F1)。
- 修訂稿只比照較舊的 `_expected_since`(`scripts/lumos:14758`),少這道守護。
- 屬同一類生效日常數的做法分歧。

不對齊共 9 條,其中 major 3 條

沒有標 ⚠ 的項目:

- 各條都能對到具體程式位置。
- 修訂稿沒指定 `_DENSE_RULE_VERSION` 的「常數指紋」(S6)怎麼算,不知道是仿 `_door_rule_fingerprint`(`scripts/lumos:14548`)還是另一套。這不影響上面的判定,實作時要補。

臨時目錄 `/tmp/lumos-seat-work/design-規格閘四個卡點修補/架構對齊-sonnet` 只建了空目錄,沒有放任何東西。該刪的整行字面指令照編排者給的:`rm -rf /tmp/lumos-seat-work/design-規格閘四個卡點修補/架構對齊-sonnet`。我沒有自己跑它。
