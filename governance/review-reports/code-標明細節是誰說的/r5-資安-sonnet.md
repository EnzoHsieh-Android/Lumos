severity: clean

## 資安席(資安-sonnet)第 5 輪報告

沒有可利用的洞。我讀了整份 r4 修補差異裡 `scripts/lumos` 的部分,也讀了它碰到的周邊程式:`_so_read_worktree`、`_so_read_text`、`_so_changed`、`cmd_spec_origin`、`_so_answer` 和 `_so_print` 一族。這一席沒有造輸入實跑,結論來自讀程式。

### 逐類結果

- ①提示注入:已看,無。這支指令印給 AI 的文字,凡是來自計劃、測試或檔名的都先過 `_so_show`。它把控制字元與看不見的字印成跳脫,並截斷過長的字。檔名、原因與題目的值都是這樣處理。印給人照抄的 `--answer` 指令,計劃名有過 `_sh_quote`。題號 `rep['ask'][0]['id']` 沒加引號,但它是這支指令自己算出的 `v-` 開頭的值,外部灌不進去。
- ②讀寫與執行越界:已看,無。
  - 讀測試檔:走 `_retro_read_bytes`,也就是 `_regular_own_fd`。它帶 `O_NOFOLLOW` 與 `O_NONBLOCK`,開檔後確認是一般檔,而且有大小上限。最後一層是捷徑就讀不到。
  - 中間層捷徑:檔案清單來自 `git diff --name-status` 與 `ls-files -o`,路徑最後一層以外的捷徑,理論上有 `O_NOFOLLOW` 管不到的縫。但 git 只會列出捷徑本身,不會列出捷徑底下的檔。目錄換成捷徑時,舊路徑被當成已刪除而排除。所以我找不到實際走得通的路,不報。
  - `--base`:先過 `_lens_full_sha`,它用 `rev-parse --verify -q --end-of-options`,再用解出的完整 sha 給 `git diff`。以 `-` 開頭的值不會被當成選項。
  - `--answer`:寫入走 `_vault_write_lock` 和 `_situation_rule_write`。寫之前先擋 AI 來源,再擋過長的原話。寫之後用 `_so_answer_after` 檢查三件事:標頭讀得懂、新條目讀得回來、`[S1]` 這類條款標記集合沒變。所以原話偽造不了別的節或條款定義。
  - 新增的 `_so_csv_cells` 只做 `csv.reader` 解析一行字串,不開檔、不執行、不拼命令。
  - 密鑰與信箱:修補差異裡沒有新寫進去的。
- ③非刻意、一步繞過的守衛:已看,無。這支指令本來就只提示,不改任何閘的回傳碼。`LUMOS_SPEC_ORIGIN_SINCE` 只調提醒的生效日,覆寫時會往 stderr 講一次,屬於範圍外的刻意設定。

## 三問

- ①原本的問題修好了嗎:資安角度沒有原本的資安問題要核對。修補只動解析正規式、CSV 切欄和「名字像測試檔」的判斷,不碰讀檔與寫檔的守衛。未判定其他席管的正確性問題。
- ②修補處的相鄰路徑還成立嗎:成立。`_so_read_text` 與 `_so_scan_new` 的「看不出是不是測試」分支(`t is None`)會把原因記進 `unchecked`,原因文字只含固定句子,印出時仍過 `_so_show`。
- ③新發現在修前修後的結果:沒有新發現,不適用。

## 固定席

- `lumos-cli-read.md`、`guard-kill.md`、`lifecycle`、`測試假綠形態`:這份改動只新增 `_so_` 開頭的函式與指令,不碰 search 的排除、guard kill 的回傳碼、re-inject 範圍。不會被影響。
- `bound-tests-gate.md`、`design-loop.md`:新程式不改 `code-loop check` 與處置閘的判定,回傳碼不變。不會被影響。
- `pitfalls-code-loop.md`、`loop-convergence-recording.md`:不影響。

最高等級:clean。
