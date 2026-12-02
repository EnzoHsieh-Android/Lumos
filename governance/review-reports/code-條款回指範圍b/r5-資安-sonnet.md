severity: clean

資安-sonnet 第五輪(`r5-snapshot.patch` 全份)沒有發現,不交任何 finding。以下是這輪四個重點的查證結果。

**1. `INV_TAG_RE` 改由 `_INV_TAG_KEYS` 組出,沒有讓合約行或綁定判讀被繞過**
- 我把改前的字面式和改後用 `"|".join(_INV_TAG_KEYS)` 組出的式子放進 `python3.14`,逐字比對,結果 `==` 為 True。所有讀 `INV_TAG_RE` 的既有路徑行為不變,原本擋的寫法沒有放行。
- 新增的 `_SCOPE_FIELD_OPEN_RE` 用同一份鍵,另加 `manual[:：]` 和 `keeps(?=\])`。它只用在範圍回指判斷「[scope:] 是否寫在其他標記括號裡」,不進任何綁定判讀。
- 計劃明寫 `[scope:]` 與 `[noclause:]` 不進 `INV_TAG_RE`。patch 裡 `_guard_formal_line` 那條仍保持不剝合約行自帶的 `[scope:企業戶]`。

**2. 路一(`_choice_scope_route1`)沒有新的讀檔面**
- 它只經 `ctx.view(plan)` 和 `ctx.scope_items(plan)` 讀計劃,最後走 `_choice_layer_ctx_here` 的 `env_text(tenv, p)`,而且只讀 `p in tenv.notes` 的記憶體圖譜。
- 帳上條款回指 `計劃#S<n>` 組成的路徑要先通過 `plan in live`(進行中計劃名單),才會去讀。帳上的字串帶不進任意路徑,也沒有新的 `open` 或 `read_text` 用到外來路徑。
- 路二只比對圖譜節點裡的連結,同樣不讀檔。
- 提示函式的例外在唯一呼叫端 `_choice_scope_fill` 一律接住,當查不到,不會把整個指令弄崩。

**3. 印出面都過了跳脫或專案慣例 JSON**
- 範圍覆蓋與 spec-trace 印的計劃文字(寫歪的標記、範圍項首行、免條款理由、例外訊息),都經 `_scope_show`,也就是 `_kill_esc(hidden=True, wide=True)`。選擇點提示的計劃名也過 `_kill_esc`。其餘印出的條款號、範圍項號都是整數或 `S<整數>`。
- 節標題只認精確的 `## 範圍` 和 `## 做法`,印出的標題不是外來自由文字。
- 寫進治理帳的 `scope-missing` 事件,說明文字來自已跳脫的 `probs`,指紋用 `json.dumps` 的雜湊。
- spec-trace 的 JSON 輸出走 `json.dumps`,有跳脫。
- 環境變數 `LUMOS_SCOPE_COVER_SINCE` 要先通過 `date.fromisoformat(v).isoformat() == v` 才採用。不合格的值只會走預設,而且 stderr 訊息只回顯該值。它只決定新舊計劃的判法,拿不到讀寫或執行能力,這個值也不會流進路徑或指令。

**4. skills 新段落沒有指示子代理做危險動作**
- `lumos-project-notes`、`lumos-code-loop`、`lumos-design-loop` 的新段落都只是標記寫法與規格閘行為的說明,沒有叫子代理執行指令或寫檔。

兩點旁註,都不是洞:`_spec_gate_push_scope` 的擋下訊息帶 `prel`(筆記相對路徑)沒過 `_kill_esc`,屬檔名回顯,同鄰近函式既有慣例,且外來文字回顯依威脅模型不算洞;`_sh_quote` 已把 `lumos spec-gate <計劃>` 的建議指令引號處理好。

臨時目錄:派工詞指定的 `資安-sonnet-r5` 目錄一直沒建,我只在 scratchpad 外建過一個 `/private/tmp/lumos-r5-sec-A.txt` 切片檔,已用字面路徑刪掉。最後也跑了指定的那一行 `rm -rf`。

最嚴重 severity:clean;blocking 共 0 條
