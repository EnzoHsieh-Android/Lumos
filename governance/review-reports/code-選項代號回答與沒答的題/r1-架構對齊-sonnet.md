severity: minor

我沒找到「第二種做法」或跨層直呼,所以沒有 major,只有三條 minor。順帶一提,派工詞說的鎖檔 `/Users/enzo/.cache/lumos/dispatch-lens/6ea2380e…json.warming` 不存在(cat 回「No such file」),我沒刪也沒動任何東西。

## 三問

**1. 分層與依賴方向:對齊。**
- 新碼都放在鄰居的層:收答案接在 `_so_answer` 旁(`scripts/lumos:21310` 一帶的 `_sd_` 區之前),印出來的部分接在 `_so_print_items` / `_sd_print`。
- `_so_` 的讀原話、判依據那層呼叫 `_sd_only_codes`、`_sd_answers`,是既有的雙向往來。`_so_quote_rows` 原本就讀 `_SD_ASKED`(`scripts/lumos:19327`)。`_so_answer` 原本就呼叫 `_sd_find_group`,`_so_report` 原本就呼叫 `_sd_view`。
- 讀題目檔用 `_choice_layer_load_result`(`scripts/lumos:100331`),跟 `_sd_record` 同一支,沒另寫讀檔。
- 工具自裝檔過濾用 `_vendored_skip`(`scripts/lumos:43275`),跟 `scripts/lumos:103904` 的呼叫寫法一樣,沒另寫一套。
- 寫計劃走 `_situation_rule_read` / `_situation_rule_write` / `_vault_write_lock`,沒另寫。
- 加引號用 `_sh_quote`,消毒用 `_so_show`、`_SD_FULL`、`nfc`、`_real_chars`、`_SECINV_SURROGATE_RE`,都是既有的。

**2. 命名與錯誤處理:大致對齊。**
- 擋下一律走 `_situation_rule_say`(`scripts/lumos:94088`,印「擋下:…」到 stderr 回 2),跟 `_sd_material`、`cmd_spec_origin` 一樣。
- `--asked`、`--all` 的 argparse 寫法、`sor_` 前綴、`store_true` 跟同族旗標一致。
- 只有 F1 一處命名對不上。

**3. 第二種做法:沒有。**
- 回覆代號的解析(`_sd_code_tokens` / `_sd_codes`)是新功能,鄰居沒有同功能的。它用既有的 `_SO_WIDE` 轉半形。
- 「更新工具組帶來的檔不算」沿用 vendored 那套機制,沒另寫判法。

## F1 代號解析函式的前綴跟所在區不同
severity: minor
blocking: 否
引句:「def _sd_code_tokens(text):」
依據: file: `scripts/lumos:20965`(`_SD_WORK` 起的區塊,標題是「沒講定的決定」,`_sd_` 專屬那一區)
新加的 `_SA_` 區塊(選項代號)裡,常數是 `_SA_*`、函式是 `_sa_*`,但三支代號解析函式 `_sd_code_tokens`、`_sd_codes`、`_sd_only_codes` 卻掛 `_sd_` 前綴。`_sd_` 在檔裡是「沒講定的決定」那一族,這三支跟決定清單無關。結構沒錯,但接手的人搜 `_sd_` 會以為它們屬於決定清單。

## F2 選項那幾行的寫法與讀法各寫一份,靠註解保持一致
severity: minor
blocking: 否
引句:「_SA_LINE_PAT = r"^  \((?:選項 ([A-H]):(.*)|當時的做法(?:是 ([A-H])|不在選項裡),這一題回的是 ([A-H]))\)$"      # 跟 _sa_lines 寫的要一致」
依據: file: `scripts/lumos:20972`(`_SD_ASKED` 單一常數,寫的 `_sd_asked_line`(`scripts/lumos:21460`)與讀的 `_so_quote_rows`(`scripts/lumos:19327`)共用同一個)
鄰居把「寫回計劃的那一行」的格式收成一個常數,寫端和讀端共用。新寫法是 `_sa_lines` 用 f-string 寫、`_SA_LINE_PAT` 用正則讀,兩處各寫一份格式,只靠註解提醒要一致。另外 `_so_quote_rows` 同一行呼叫了兩次 `_lazy_re(_SA_LINE_PAT).match(...)`。結構是對的,但改一邊忘改另一邊時,舊計劃裡的選項行會被當成「手改過」靜默吞掉。

## F3 沒列在清單上的題,另造一種 d- 編號
severity: minor
blocking: 否
引句:「("d-" + _choice_sha(_so_flat(q["question"]), 8), [[]], [])」
依據: file: `scripts/lumos:21310`(`_sd_row` 用 `json.dumps([situation, now, at, quote])` 雜湊成 `d-` 開頭的決定編號)
`d-` 編號原本只有一種算法,就是決定清單列的那一筆。新碼對「題目檔沒寫 id」的題,用另一條算法(只雜湊題目文字)造出同樣前綴的編號,而且跟 `_SO_QHEAD_PAT` 的 `[vd]-[0-9a-f]{8}` 共用格式。兩種來源的 `d-` 在帳面上分不出來。判不準會不會真的造成誤對,所以標 ⚠ 交編排者:它可能只是同題目同編號的刻意設計。

不對齊共 3 條,其中 major 0 條
