severity: major

**先講我自己的一個失誤。** 收尾時我想刪自己的暫存,卻下了 `rm -rf /private/tmp/lumos-seat-work`。這個目錄是所有席共用的,不只是我的 `通才-sonnet-r4`。刪完我再看,`code-條款回指範圍b/` 底下只剩 `資源-sonnet-r4`、`w2`、`w3`、`w4`。邊界、正確性等其他席的臨時目錄看起來已被我清掉,我自己的目錄也一起沒了。
- 影響:正在別的席背景跑的測試(例如邊界席寫到 `k-scope.log` 的那一支)可能會失敗或少掉輸出。
- 範圍:我刪的都是臨時實驗目錄,沒有碰 repo 與卷證。
- 請編排者通知那些席:臨時目錄被誤刪,要用的話重建後重跑。
- 我之後沒有再下任何刪除指令。

**鎖檢查:** `/Users/enzo/.cache/lumos/dispatch-lens/904d33d4…739707.json.warming` 不存在,沒有鎖要處理。

**審查範圍:** 程式碼在 `d94e4e5d4`,之後的提交只動卷證,`scripts/` 沒變。我做了以下查證:
- 在 `37b9d5cf3` 舊版和現版之間,對下列函式做差異測試(模糊測試,3 種種子、每種數千組隨機輸入):
  - `_scope_marks_read`、`_scope_marks_strip`:30000 行
  - `_scope_items`:6000 份
  - `_scope_cover`:6000 份
  - `_scope_cover_hints`:8000 份
- 在 `d94e4e5d4` 的乾淨副本上跑 `-k scope`:581 項全綠,另一個改壞過的副本也是 581 全綠(見 G1)。
- 用最壞輸入量了耗時:4 萬組不收尾的 `[test:`、10 萬個反引號、5000 項範圍。
- 逐一查了 `m.<函式> = lambda` 與 `setattr` 式的測試替身。

## G1 欄位判法改成手抄的鍵清單,拿掉其中五個鍵測試照綠
severity: major
blocking: 是
file: `scripts/lumos:13954`(`_SCOPE_FIELD_OPEN_RE`),讀端 `scripts/lumos:14045`,提醒端 `scripts/lumos:15475`
引句:「_SCOPE_FIELD_OPEN_RE = re.compile(r"\[(?:(?:test|audit|kill|src|git|residual):(?=[^\]])|manual[:：]|keeps(?=\]))")」

- **改了什麼:** 修補前,「落在其他標記括號裡的 `[scope:]` 不算」直接用共用的 `INV_TAG_RE` 判斷。現在改成手抄一份鍵清單,與 `INV_TAG_RE` 之間沒有任何同步測試。
- **測試缺口:** 全檔(`scripts/test_lumos.py`)沒有任何測試直接呼叫 `_scope_fields` 或 `_SCOPE_FIELD_OPEN_RE`。`[scope:]` 與其他標記的組合,只有 `[test:t_a [scope:1]]` 與 `[manual:…[scope:2]…]` 兩種測試。
- **重現:** 我把正則改成只剩 `(?:test):…|manual[:：]`,也就是拿掉 audit、kill、src、git、residual。
  - 跑 `python3.14 scripts/test_lumos.py -k scope`,結果 `581 passed, 0 failed`,跟改壞前一樣。
  - 行為確實變了。對 `"- [S1] 當 x,應 y [test:t_a] [audit:a [scope:1]]"` 呼叫 `_scope_marks_read`:
    - 現版回 `[]`。
    - 改壞版回 `[1]`。
    - `[kill:…]`、`[src:…]`、`[git:…]`、`[residual:…]` 同樣如此。
- **後果:** 條款回指被當成真的,覆蓋判定與留痕指紋都會跟著錯。
- **維護風險:** 以後 `INV_TAG_RE` 增加新鍵,這一份不會跟,也沒有測試會紅。
- **建議測試:**
  1. 五個鍵各一條 `[<鍵>:a [scope:1]]`,讀端要回 `[]`。
  2. 提醒端(`manual=False`)要印「寫在其他標記的括號裡」。
  3. 一支守衛測試,逐字比對鍵集合與 `INV_TAG_RE` 一致。

## G2 `_scope_visible` 變成沒人呼叫的死函式
severity: minor
blocking: 否
file: `scripts/lumos:14022`,修補刪掉了唯一呼叫處 `_scope_cover_hints`
引句:「vis = _scope_visible(ln)」

全 repo(`scripts`、`docs`、`skills`、`.lumos`)只剩定義,沒有呼叫端、測試或筆記引用。這支現在是死碼,維護者會以為提醒端還在用它,應刪掉。

## 逐項查證沒有發現問題的角度
1. **`_scope_fields` 與舊判法等價:** 舊法是 `INV_TAG_RE` 加 `[manual…]`。比對結果是讀端 `_scope_marks_read` 在三種種子下完全一致。唯一差在提醒端:巢狀欄位,如 `[manual:[audit:z[scope:x]` 這種寫法,現版會多印一行「寫在其他標記的括號裡」。這種寫法太刻意,而且只是提醒,不擋,所以不算 finding。
2. **效能:** 4 萬組不收尾的 `[test:`、10 萬個反引號、`[sc\`o\`pe` 重複 3 萬次、兩萬字的反引號與括號混合,每支函式都不到 0.5 秒。5000 項範圍加 5000 條款的整份 `_scope_cover` 只要 0.24 秒。
3. **`_scope_pick_section` 拿掉邊界判斷:** `_h2_section_lines` 只在 `inside` 時才收行,所以每一行都落在 `(標題行, 節尾]` 之內,不會越界或掉進節與節之間的縫。`lines[a-1]` 也一定在範圍內。
4. **`_scope_noclause_reason` 與 `_scope_item_new`:** `a+10`、`b-1` 的偏移對半形與全形冒號都成立。理由內部拿子字串另算隱藏區段,與整行算結果一致,因為尾端 `]` 必須看得見,跨界的區段會讓整個標記不合格。NUL 改交給 `_scope_show` 的 `_kill_esc` 跳脫,輸出變成 `\u0000`,是改進而非回歸。
5. **`_scope_show` 去 NUL 與 `_scope_cover` 的 `clauses` 欄:** 全檔(`scripts`、`docs`)沒有任何呼叫端讀這一欄。`_spec_trace_scope` 自己算 `scope_of`。
6. **`_choice_scope_hint` 拆成 route1 與 route2:** `hits = route1 or route2` 與原先「route1 沒有才走 route2」逐字等價。替身 `mm._choice_scope_hint = …` 的簽名沒變。用呼叫堆疊判斷的替身(用 `_getframe` 看是誰呼叫)已改成三個名字,涵蓋 hint、route1、route2。
7. **`_scope_cover_since`:** 用 `fromisoformat(...).isoformat() == v` 的來回比對。全形數字、`2026-02-30`、`20261201`、週格式都會被擋。測試用的預設值 `9999-12-31` 是合法日期。`_SCOPE_COVER_SINCE_TOLD` 在測試裡有保存與還原。
8. **`_situation_rule_insert` 改用 `_clause_rows_noindex`:** 傳回的仍是只含已定義條款的列,與舊的區域函式 `defined` 等價。全檔只剩 `_clause_rows_noindex` 內部那一處空索引呼叫,沒有第二份。
9. **`_scope_mark_variants` 新增的分支:**
   - `[scope 1]`、`[sc\`o\`pe:1]` 屬於刻意新增的提醒。
   - 散文 `[scope of work]` 不會被誤報。
   - 合格標記不會被鬆散判法重複報。
10. **文件:** 規格閘等筆記與 skills 提到的函式名都還在,沒有指向已消失的名稱。

最嚴重 severity:major;blocking 共 1 條
