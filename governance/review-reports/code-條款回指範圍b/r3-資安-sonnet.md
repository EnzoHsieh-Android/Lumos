severity: clean

資安-sonnet 對 r3-snapshot.patch 全份(a6074273a..d74fc0b63)的審查:沒有可利用的洞,也沒有要交的 finding。

**鎖檔**:`/Users/enzo/.cache/lumos/dispatch-lens/f1b35f56…30bea.json.warming` 不存在,我沒有動它。

**工具鏈三類逐類結果**

- **①提示注入(外來自由文字進給 AI 的派工詞、hook 附加段或指令):已看,無。**
  - 計劃筆記文字、標記內容、範圍項文字,只會印到終端、寫進治理帳、或放進 spec-trace 的 JSON。
  - 這些文字沒有任何一條路進派工詞、hook 附加段或指令。
  - 選擇點提示的內容只有計劃短名(經 `_kill_esc`)、整數項號和條款號 `S<n>`。
  - 取計劃用的路徑要先落在 `guard["live"]` 清單內,所以帳上被塞進去的 `reach_clauses` 路徑不會被當成讀檔路徑。
- **②讀寫與執行越界:已看,無。**
  - 整份 diff 沒有新增 `subprocess`、`os.system`、新的 `_git` 呼叫,也沒有寫 repo 外的檔。
  - 唯一新增的 git 路徑是 `_plan_sources_is_new(..., since=)` 傳 `since`,走原有的 `_plan_effective_day`。它只在有問題的計劃上呼叫,數量不比 `_spec_gate_push_sources` 多。
  - `_spec_gate_push_scope` 讀工作目錄的計劃檔,選法和讀法與既有的 `_spec_gate_push_sources` 完全同形,沒有新增面。
  - 密鑰、信箱、網址、安裝腳本下載來源:patch 內沒有新增。
- **③非刻意、一步就能繞過的守衛:已看,無。**
  - `LUMOS_SCOPE_COVER_SINCE` 只認 `YYYY-MM-DD`,值被覆寫時往 stderr 講一次。
  - 測試檔裡的 `setdefault("…", "9999-12-31")` 只在測試程序內生效。

**逐項檢查**

- **印出是否都過 `_kill_esc`**:
  - 範圍覆蓋與 spec-trace 的計劃文字都走 `_scope_show`,也就是 `_kill_esc(hidden=True, wide=True)` 加截長。涵蓋範圍項首行、`[noclause:]` 理由、寫錯的標記、疑似變體與錯位提醒、spec-trace 的例外原因。
  - 直接印出的只剩節標題與 `seen` 標題,它們被 `_SCOPE_H2_RE` 限死成 `## 範圍` 或 `## 做法`。
  - 計劃檔的相對路徑 `rel` 與 `prel` 原樣印出,這是外來文字回顯,在威脅模型內不算洞。
- **JSON 輸出**:`scope_items`、`scope_error` 都走 `json.dumps`。`scope_error` 截到 200 字,`noclause` 理由沒有長度上限,但 JSON 會跳脫特殊字元。
- **寫帳欄位的長度上限**:
  - `scope-missing` 的 note 在規格閘截 300 字、推送前截 400 字。
  - `fp` 是 sha256,`plan` 與 `stage` 是固定形狀。
  - 問題清單裡的外來字串都已先過 `_scope_show`(40 字內),寫進帳的是跳脫過的文字。
- **新判法的病態輸入**:
  - `_SCOPE_TAG_RE` 的值不跨 `[`、`]` 與換行。
  - `_SCOPE_MARK_VARIANT_RE` 的 `\s*` 夾在 `[` 與關鍵字之間,每個起點只掃自己的空白段,沒有指數回溯。
  - 隱藏區段用 `bisect`,`_strip_spans_ws` 是線性。
  - 要是算進資源面,這些都屬資源席範圍。
- **範圍提示出錯處理**:`_choice_scope_fill` 把所有例外當查不到,不印、不改 rc。

**範圍外,只順手記一筆,不算 finding**
- 在條款行加 `[scope:任意字]`,字會被從 `_clause_block_sha` 與 `_clause_body_of` 剝掉,指紋不變。這是 `[keeps]` 與 `[test:]` 本來就有的同類行為。要利用得刻意偽造,屬〈工具鏈範圍外〉。

最嚴重 severity:clean;blocking 共 0 條
