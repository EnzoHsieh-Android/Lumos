severity: minor

**1. 分層與依賴方向:對齊。**
- `_sa_line_read` 和 `_SA_LINES` 都放在 `_SA_` 區塊,和 `_sa_lines`、`_sa_pick` 同層。
- 解析層 `_so_quote_rows`(scripts/lumos:19320 一帶)呼叫 `_sa_line_read`,和它原本直呼 `_lazy_re(_SA_LINE_PAT)` 的方向一樣,沒有新增跨層呼叫。
- `_sd_code_tokens`、`_sd_codes`、`_sd_only_codes` 改名成 `_sa_`,對上它們所在的 `_SA_` 區塊。repo 內已查不到舊名。

**2. 命名與錯誤處理:大致對齊。**
- 擋下訊息仍走 `_situation_rule_say` 和 `_so_answer_refuse` 回字串,和鄰居一致(scripts/lumos:20726 一帶)。
- 新增的訊息「看起來只有選項代號…」格式照舊,沒有改走 stderr 以外的路徑。
- 不一致處見 F1、F2。

**3. 第二種做法:有一處不同,見 F1;另有一處小重複,見 F2。**

## F1 寫與讀共用同一份格式字串,再從中推出正規式
severity: minor
blocking: 否
引句:「pats = (re.escape(x).replace(r"\{t\}", "(?P<t>.*)").replace(r"\{k\}", "(?P<k>[A-H])")」
依據: file: `scripts/lumos:19294`(`_SO_QHEAD_PAT`,對應的寫端是另一條 f-string;同一個做法見 `_SO_PHEAD_PAT:19295` 與 `_SD_ASKED:20989`)
專案裡「寫回計劃再讀回來」的既有寫法有兩種:讀端是寫死的 `_XXX_PAT` 常數,由測試對齊寫端;或是前綴常數加 `startswith`。這次改成「格式字串列表,讀端再用 `re.escape` 加 `.replace` 動態推出正規式」。repo 內查不到第二處這種寫法(`re.escape(...).replace` 只出現在 scripts/lumos:20826)。
- 結構上沒有壞:`_lazy_re` 快取只會長出這三條固定 pattern,不違反它的 docstring(scripts/lumos:7715)。
- 但每讀一行都重做一次字串替換和 `_lazy_re` 查詢。
- 這是新慣例,不是鄰居的做法。

## F2 又寫了一處手拼「問的是」行
severity: minor
blocking: 否
引句:「[f"{_SD_ASKED}{last['asked']})"] if last.get("asked") else []」
依據: file: `scripts/lumos:21477`(`_sd_asked_line`,同一行格式的既有寫端)
`_so_answer_target` 新增的分支手拼 `_SD_ASKED + … + ")"`,而 `_sd_asked_line(g)` 已經是這個格式的寫端,同函式上方的分支用的就是它。同一行格式現在有兩處寫端。輸入來源不同(`last['asked']` 對 `g['rows'][0]`),所以不能直接呼叫,但可以抽出共用的組字函式。

⚠ F1 算不算「第二種做法」我判不準:專案裡沒有同類的由格式字串推出正規式的先例,但三條 pattern 都固定、沒有擴散風險。我先照結構正確處理,請編排者再裁。

不對齊共 2 條,都不擋
