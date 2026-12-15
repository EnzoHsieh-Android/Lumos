severity: clean

資安席(資安-sonnet)第 6 輪報告。我只做了靜態審查,沒有建實驗目錄,也沒有跑指令造輸入,所以沒有東西要刪。

## 發現

已看三類,沒有找到能被利用的洞,所以沒有任何一條發現。

- ① 提示注入:已看,無。修補新增的 `_SO_QUOTE_HID_RE`、`_so_unmarked_test`、`_so_cs_no_constraint` 都只拿文字做比對和判斷。它們沒有把筆記或檔名的文字接進給 AI 的派工詞、hook 附加段或指令。`unchecked` 的 `why` 字串只拼固定中文,加上檔案路徑(`file` 欄位)和例外類別名。
- ② 讀寫與執行越界:已看,無。
  - `_so_unmarked_test` 讀的文字來自 `_so_scan_new`,它走 `_so_read_worktree`,再走 `_retro_read_bytes`,最後走 `_regular_own_fd`。這條路徑不跟著捷徑走,也限制了大小和總量。
  - 路徑來自 `git diff --name-status -z` 與 `git ls-files -o -z`。git 不會列出捷徑資料夾底下的檔,所以讀取不會跑到 repo 外。
  - 這次修補沒有新增寫檔、shell 插值或子程序呼叫,也沒有新寫進程式的密鑰或信箱。
- ③ 非刻意、一步就能繞過的守衛:已看,無。
  - 這次改動的 `_so_hard_limit` 先檢查 `getsignal(SIGALRM) is SIG_DFL`。已有人佔用鬧鐘時,它直接 `return f()`,不去搶鬧鐘,也不動別人的 handler。
  - 修補後 `live[0]=False` 在 `finally` 裡設定。鬧鐘在 `f()` 回傳後、設旗標前才響,例外會被外層 `except _SoTimeUp` 接住,結果是 `None`。這是倒回「只提示」,不會放行任何閘。
  - 收尾時 `setitimer(0)` 與還原 `SIG_DFL` 一定會執行。正常操作下不會留下殘餘鬧鐘,也不會遺失原本的 handler。
  - 這支指令本來就不改任何閘的回傳碼,所以時間上限收尾失敗也不會讓守衛意外放行。
- 特別看的幾項:
  - 讀工作目錄的測試檔會不會跟著捷徑跑到 repo 外:不會,見上面第 ② 類。
  - 舉證表路徑進 `<提交>:<路徑>`、`--base` 被 git 當選項:這次修補差異沒有碰這兩處,舊程式已審過五輪。
  - 印到終端的跳脫、`--answer` 偽造別的節、印給人照抄的指令有沒有加引號:修補差異也沒有碰這三處。

## 三問

- ① 原本的問題修好了嗎:資安角度沒有發現需要修的缺口,但我沒有逐項造輸入跑五處修補,功能面是否修好是未判定,請其他席判。我只讀了修補差異的 `scripts/lumos` 部分,並確認讀檔路徑 `_so_read_worktree` 到 `_regular_own_fd` 的行為。
- ② 修補處的正常、錯誤與相鄰呼叫路徑還成立嗎:`_so_hard_limit` 的三條路徑我只用讀程式推過,都沒有資安上的破口。
  - 正常完成:`live` 設為 False,取消計時並還原 handler。
  - 超時:丟 `_SoTimeUp`,結果是 `None`。
  - `f()` 自己丟例外:例外照常往上拋,`finally` 仍會清掉計時器與 handler。
  - 未跑實測。
- ③ 同一案例修前與修後:沒有新發現,不適用。

## 固定席

- lumos-cli-read(search 預設排除 superseded):不受影響。這次沒有動 search。
- guard-kill(rc 優先序、`--json` 純度):不受影響。這次改動只在 `spec-origin` 那一段。
- pitfalls-code-loop、loop-convergence-recording:不受影響,沒有碰它們的程式。
- bound-tests-gate(綁定測試逐支真跑):不受影響。計劃條款新綁的 20 支測試是正常的綁定,這份改動沒有改這道閘的邏輯。
- lumos-cli-lifecycle(re-inject 保留 sentinel 外內容):不受影響。
- 測試假綠形態:不受影響。
- design-loop(處置閘、條款綁測試):間接相關。新計劃條款的綁定要過這道閘,但這份改動沒有改閘本身。

總結:這一輪最高等級為 clean。
