severity: minor

## S1 範圍提醒的計劃文字用 `_esc_clean` 印出,Unicode 標籤字元與零寬字元照樣進終端
severity: minor
blocking: 否
file: `scripts/lumos:15319` 附近的 `_scope_cover` 問題清單、`_scope_cover_hints` 的 `_esc_clean(snippet, 30)`、`_spec_trace_scope_lines` 的 `_esc_clean(it['noclause'], 80)`

攻擊路徑:
- 誰:別人分支上的計劃筆記作者。
- 從哪:`lumos spec-gate`、推送前閘、`lumos spec-trace` 印出提醒或擋下原因時。
- 送什麼:範圍項首 40 字、`[noclause:…]` 理由前 80 字、疑似變體前 30 字裡,塞 U+E0000 系列標籤字元。
- 拿到什麼:這些字進到給 AI 讀的終端輸出,肉眼看不見。

我實測了:`_esc_clean("ab"+標籤字元("ignore")+"\u200b\u2028x", 40)` 原樣回傳標籤字元、U+200B、U+2028。同一個字串走 `_kill_esc(hidden=True, wide=True)` 會全部變成 `\U000e0069` 這種看得見的寫法。

這是看得見的跳脫(`_kill_esc` 帶 hidden/wide)和有損清洗(`_esc_clean`)兩種慣例選錯的問題。`_esc_clean` 的 docstring 明講它不處理零寬類字元。每處長度上限 30 到 80 字,而且只是外來文字回顯。依威脅模型這不算洞,只給 minor,可以順手改成 `_kill_esc(hidden=True, wide=True)` 或放行。

引句:`snippet = vis[pos:pos + 30].replace("\0", "")`

## S2 其餘四項檢查都沒有發現
- **寫帳欄位有長度上限:** `scope-missing` 事件只帶 `plan`、`stage`、`fp`。`note` 是 `[:300]` 和 `[:400]`,問題清單全文不進帳,所以帳上沒有無上限的外來文字欄位。
- **正則沒有 ReDoS:**
  - `_SCOPE_TAG_RE` 和 `_NOCLAUSE_TAG_RE` 的 `[^\[\]\n]*` 加固定收尾,是線性的。
  - `_SCOPE_MARK_VARIANT_RE` 的 `\s*` 後面接固定字面。我實測 `"[" + 20 萬個空白 + "["` 重複三次,0.015 秒。
  - `_scope_value_ok` 的 `re.split` 只用單字元集合。
  - `_SCOPE_ITEM_RE` 和 `_SCOPE_VAL_RE` 有長度上限。
- **沒有新增 git 或子程序呼叫:** diff 裡只用既有的 `_plan_head`、`_plan_sources_is_new`、`_gate_event`。推送前建議指令的計劃名經過 `_sh_quote(Path(prel).stem)`。
- **選擇點提示與 JSON 輸出:**
  - 選擇點提示的計劃名經過 `_kill_esc`,條款編號只由 `S\d+` 組成。
  - `_choice_scope_fill` 整段包在 `try/except`。
  - spec-trace 的 JSON 走 `json.dumps`,控制字元由 JSON 跳脫。
  - `scope_error` 截 200 字。
- **環境變數 `LUMOS_SCOPE_COVER_SINCE`:** 它只改生效日,會往 stderr 講一次,寫法和既有的 `_plan_sources_since` 一致。刻意設它屬範圍外。

最嚴重 severity:minor;blocking 共 0 條
