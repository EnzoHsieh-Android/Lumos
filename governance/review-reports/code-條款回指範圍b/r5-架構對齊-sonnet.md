severity: clean

我沒找到會讓「做法不一致」的 major(第二種做法或跨層直呼)。我也沒做變異或回歸實驗,所以 `INV_TAG_RE` 展開後是否逐字不變,我沒有驗。

## 一、分層與依賴方向:對齊
- `_spec_trace_scope` 放在 `cmd_spec_trace` 旁邊,下一個函式是 `_spec_trace_scope_lines`。這個「取數、排版分兩支」的拆法跟鄰居一致。
- 它只呼叫 `_clause_rows_noindex` 和 `_scope_items`,沒有跨層直呼。
- 例外處理是整段 `try/except` 後回傳原因字串,由呼叫端印「範圍欄不可得」。這個做法跟選擇點「出錯整段不印」一致。

## 二、命名與擺放:對齊
- `_INV_TAG_KEYS` 是底線開頭、全大寫、`_X_KEYS` 的 tuple。
- 專案裡已有同型先例:`_SLOT_KEYS`(`scripts/lumos:4884`)、`_SECINV_CTRL_KEYS`、`_SECEV_ITEM_KEYS` 等。
- 它擺在 `INV_TAG_RE` 正上方,並附一行說明為什麼共用,位置合理。

## 三、有沒有第二種做法:沒有
- 「鍵常數 + `"|".join(...)` 組正則」專案裡已有先例:`_NS_NEG_FIELD_KEYS`(`scripts/lumos:53070`)和 `SYMBOL_RE`(`scripts/lumos:4298`)。
- 這個寫法沒有引入新手法。
- 先例 `_NS_NEG_FIELD_KEYS` 用 `re.escape(k)`,`_INV_TAG_KEYS` 沒有。這六個鍵都是純小寫英文,不影響行為,不算 finding。

## 其他相關正則是否還各自手抄同一組鍵
我查了 `scripts/lumos` 裡以 `test|audit|kill|src|git|residual` 為鍵集的正則,沒有第二份手抄。
- `TEST_REF_RE`、`AUDIT_REF_RE`、`RESIDUAL_REF_RE`、`MANUAL_REF_RE`、`KILL_REF_RE`(`scripts/lumos:6044-6066`)各自只認單一鍵,用途是取值,不是「整組鍵」的集合,沒有該共用而沒共用的地方。
- `_SLOT_KEYS` 是槽位鍵(出處、因、不選等),跟合約標記鍵是不同領域,不需要共用。
- 殺傷力配方鍵的正則沒有複製這組鍵。
- 目前會手抄這六個鍵的只剩 `INV_TAG_RE` 和 `_SCOPE_FIELD_OPEN_RE`,這兩支都已改用 `_INV_TAG_KEYS`。

## 四、`_spec_trace_scope` 反向對照表:對齊
- 它先建 `by_no`(範圍項號到條款清單),再用 `setdefault` 累加,最後照數字排序。
- 這個寫法跟同檔其他「先反向建表再查」的處理一致,沒有自創工具函式。

## 五、skills 兩段新文字:對齊
- `lumos-code-loop/SKILL.md` 的新段是縮排的粗體小段「連兩輪測試缺口就機械式改壞一遍」。它緊接在既有的粗體小段「首輪派審前先自己變異」後面,形狀和位置都一致。
- `lumos-project-notes/SKILL.md` 的新段是頂層 bullet,放在 `## 依據來源` 那條 bullet 之後。它也是「機制、判法、生效日、單源連結」的寫法,跟前一條同型。
- `lumos-design-loop` 和 `templates.md` 只是小幅改字。

## ⚠ 判不準,交編排者
`_SCOPE_FIELD_OPEN_RE` 另外加了 `manual[:：]`(含全形冒號)和 `keeps(?=\]))`,`INV_TAG_RE` 本身只認半形。這是刻意的疑似變體偵測,不是手抄鍵集,我判為不同用途,不列 finding。

最嚴重 severity:clean;blocking 共 0 條

臨時目錄那一行刪除指令已跑。這個目錄本來就不存在,我沒有建過任何檔。
