severity: clean

資安席(資安-sonnet)讀完 `r2-snapshot.patch` 的 `scripts/lumos` 部分,沒有發現可利用的洞,所以沒有任何發現條目。實驗放在 `/tmp/lumos-seat-work/code-標明細節是誰說的/資安-sonnet/`,做完已用指定的字面路徑刪除。

## 逐類檢查(已看,無)

**①提示注入**
- 計劃、測試、檔名的文字印到終端前,都經過 `_so_show`(即 `_scope_show`)。控制碼、反向文字、零寬字會印成跳脫。
- 逐個查過 `_so_print*`、`_so_gate_line`、`_so_trace_origin` 和 `--answer` 的 stderr 訊息,沒有漏網的未跳脫輸出。
- `--json` 走 `json.dumps`,控制字元由 JSON 跳脫。
- 測試字串的值最多 60 字、12 個進到給 AI 的輸出,而且框在「」裡。值的切法(`_so_tokens`)把空白切掉,sym 類值還會去掉 C/M 類字元,所以換行與雙向控制字元寫不進去。

**②讀寫與執行越界**
- `--base`:`_lens_full_sha` 用 `rev-parse --verify -q --end-of-options`,後面接的全是完整 sha。實跑 `--help` 和 `-q` 都回 None,不會被當選項。
- 舉證表路徑進 `<提交>:<路徑>`:`_so_old_reader` 擋掉 `.md`、絕對路徑和含 `..` 的路徑。我另外跑了 `a\rb`、`HEAD:x`、`.git/config`、`-x`、`x.MD`,結果都是「讀不到」或「不算」。批次讀取遇到換行也會整批放棄(`_nodehome_cat_blobs` 對含 `\n` 的路徑回 None)。
- 讀工作目錄的測試檔:`_so_read_worktree` 用 `lstat` 加 `S_ISREG`。我造了一個指到 repo 外 `Secret.kt` 的符號連結測試檔,`_so_scan` 沒有讀它,只列進「沒查」。
- `--answer` 寫回:
  - 路徑走 `env.find`,只認圖譜內的筆記。
  - 寫入用既有的 `_situation_rule_write`,該函式會拒絕符號連結與多重硬連結,並用原子寫入。
  - 來源用 `" ".join(who.split())` 正規化。原話用 `splitlines` 逐行加 `  > ` 前綴。
  - 標頭要通過 `_SO_QHEAD_RE`。寫前寫後要比對 `_so_clause_marks`。
  - 我實測了原話帶 `<!--`、```` ``` ````、`---`、`\x1b`、`\u202e`、換行加 `[S2]`:只有最後一種被擋,前面幾種寫進計劃後條款標記不變,原話仍能被解析。
- 新程式、範本和文件裡沒有新寫進去的密鑰或信箱。hook、安裝腳本和 CI 沒有新增不可信位置的執行或 shell 插值。

**③非刻意的一步繞過**
- 印給人貼的指令都有加引號:`_sh_quote(stem)`,`--quote="…"` 也有。
- 沒有主線時的新分支,只會多印「起點算不出來」,不會放行任何東西。
- 整份新功能只提示、不改任何閘的回傳碼。

## 範圍外,順手一提(minor,blocking: no,推論)

- `--answer` 的 `--who` 預設是「使用者」。照常操作的 AI 如果自己帶 `--quote`,就能把「AI 補的」值變成「人說的」。但這需要自己編造原話,屬於刻意偽造。程式已用 `_so_who_is_ai` 擋來源像 AI 的,也用 `_real_chars>=2` 擋空洞原話。
- 環境變數 `LUMOS_SPEC_ORIGIN_SINCE` 可以讓規格閘少印一行提醒。程式會往 stderr 講一次,做法和既有的 `_plan_sources_since` 一致。

## 三問

①原本的問題:r1 補的幾處,在修後版本都成立。
- `--quote=` 的寫法已進範本。
- 所有印出文字都走 `_so_show`,逐個查過。
- 時間預算有傳進舊檔讀取。

②相鄰路徑:正常、錯誤和相鄰呼叫路徑都成立。
- `_so_old_reader` 的檢查沒變。
- 寫回路徑的守衛沒變。

③新發現的案例:沒有新發現,所以沒有修前修後對照要比。

我跑過 `_so_put_quote`、`_so_clause_marks`、`_so_old_reader`、`_lens_full_sha`、`_so_scan`(在造出來的小 repo 上,含符號連結測試檔)。

## 固定席

- `lumos-cli-read`、`guard-kill`、`bound-tests-gate`、`lumos-cli-lifecycle`、`測試假綠形態`、`design-loop` 這幾篇的合約:這份改動只新增 `spec-origin` 以及規格閘與 spec-trace 的附加輸出,沒有碰 search 濾網、guard kill 的回傳碼與 JSON、綁定測試真跑、re-inject、還原翻紅釘、處置閘第五步,所以不受影響。
- `pitfalls-code-loop` 與 `loop-convergence-recording` 這兩篇的風險:新程式沒有碰 pitfalls 分級與迴圈收斂記帳,不受影響。

最高等級:clean
