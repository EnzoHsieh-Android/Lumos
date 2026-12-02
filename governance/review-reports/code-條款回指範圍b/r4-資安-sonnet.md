severity: clean

## 資安-sonnet r4 結論

我是攻擊者,範圍用〈工具鏈三類〉。逐項看完,沒有講得出「誰、從哪、送什麼、拿到什麼」的洞,所以沒有 finding。

派工詞要我檢查的鎖 `.../904d33d4...739707.json.warming` 不存在(`cat` 回 No such file),沒有可處理的鎖,也沒刪任何東西。

**① 提示注入(計劃、標記、免條款理由、範圍項、連結文字進派工詞或 AI 指令):已看,無。** 新程式印出或寫帳的路徑裡,沒有任何一條把計劃文字送進給 AI 的派工詞或 hook 附加段。

**② 讀寫與執行越界:已看,無。**
- 差異裡新增的 `+` 行沒有任何 `subprocess`、`git`、`open(` 呼叫,環境變數只多讀 `LUMOS_SCOPE_COVER_SINCE`。
- 新的 git 呼叫只走既有的 `_plan_sources_is_new`、`_plan_head`;`since=` 參數只是日期,不是路徑。
- 選擇點範圍提示路一從帳上的 `reach_clauses` 拼出計劃路徑,但只有路徑在 `live` 進行中計劃名單裡才會被讀(`plan in live`),拼出 `../` 之類的路徑讀不到東西。
- `_spec_gate_push_scope` 用 `(env.vault / prel).read_text` 讀計劃,跟既有的 `_spec_gate_push_sources` 同一個寫法,不算新增的面。
- 推送擋下訊息裡的 `lumos spec-gate <計劃>` 提示,計劃名有過 `_sh_quote`。

**③ 非刻意繞過守衛:已看,無。**
- `LUMOS_SCOPE_COVER_SINCE` 殘留在 shell 時,生效日被推遲、範圍覆蓋變成只提醒,但每個程序會往 stderr 印一次「被環境變數覆寫為 …」。值不合格退回預設也會講。不合格的值不回顯。這比同型的 `LUMOS_HIGH_RISK_EVIDENCE_SINCE`(完全不講)更安全,不構成「靜默繞過」。
- 計劃讀不成文字時推送前是 fail-closed:擋、不寫帳。

**NUL 與控制字元(你點名的修補):**
- 去 NUL 拿掉後,NUL 沒有原樣印出或寫帳。`_scope_show` 走 `_kill_esc(hidden=True, wide=True)`,NUL 屬 C0 控制字元,印成 `\u0000`。
- 我造了一份帶 ESC 序列、BEL、NUL、U+202E、零寬字元、500 字長行的惡意計劃,跑 `_scope_cover`。輸出的 problems 與 hints 掃過一遍,沒有任何原始控制字元或雙向、零寬字元;長行也被截到上限。
- `_scope_item_new` 刻意把 NUL 從免條款理由裡拿掉,是為了判斷「有沒有實字」。顯示端另外由 `_scope_show` 跳脫,兩邊不衝突。
- 範圍項的 `text` 欄位仍帶原始 NUL。它只用來找 `[[Systems/…]]` 連結,從不印出或寫帳。

**寫帳欄位長度:**
- `scope-missing` 的 `note` 在規格閘截 300 字、推送路徑截 400 字。
- 其餘欄位是 `plan`(路徑)、`stage`、`fp`(sha256),沒有無上限的自由文字。
- 帳裡的字都是 `_scope_show` 跳脫過的。

**JSON 輸出:** `spec-trace` 的 `scope_items.noclause` 是原文,沒截長度,也沒做看不見字元跳脫。它走 `json.dumps(ensure_ascii=False)`,控制字元會被 JSON 跳脫,但雙向與零寬字元會原樣輸出。這是外來文字回顯,不算洞,只做記錄。

**病態輸入(只看有沒有新的攻擊面):** 用 20 萬級輸入各跑一次,耗時都在 0.4 秒以內:
- 重複 `[ `
- `[` 後接大量空白
- 20 萬個 `[scope:1]`
- 20 萬個未收尾的 `[test:`
- 夾反引號的 `[sc`o`pe:1]` 重複
- 20 萬個未收尾的 `[noclause:` 與標記剝除

沒有平方或指數行為。

**備註(不構成 finding):** `_scope_cover_hints` 的 `fmt` 在超過 5 行時,會把還沒格式化的 tuple 留在清單裡。`_scope_cap` 立刻截斷並丟掉它們,所以不會印出,也沒有洩漏。

臨時目錄 `/private/tmp/lumos-seat-work/code-條款回指範圍b/資安-sonnet-r4` 已刪。

最嚴重 severity:clean;blocking 共 0 條
