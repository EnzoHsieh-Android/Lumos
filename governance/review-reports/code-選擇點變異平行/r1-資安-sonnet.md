severity: clean

整份 r1-snapshot.patch 我都看過,程式部分是 scripts/lumos 與 scripts/test_lumos.py,其餘是筆記。照三類逐項過,沒有攻擊路徑寫得完整的發現。我只讀了材料和 repo 裡的 `_isolated_worktree_sweep`,沒改 repo。

## 對照紀錄(不是發現)

**①提示注入:已看,無。**
- 子程序的輸出只加 `[k/N] ` 前綴後轉印到終端,不會進給 AI 的派工詞或 hook 附加段。
- 引句:「`sys.stdout.write(f"[{k}/{n}] {s}")`」
- 子程序輸出沒有逐字過 `_kill_esc`,但上游自己印的內容已經跳脫。測試輸出若夾終端控制碼,最多只是回顯,而且是既有慣例。我判成沒有攻擊路徑的推論,不報。

**②讀寫與執行越界:已看,無。**
- **指令組法**:`_choice_shard_cmd` 回傳的是 argv 串列,`Popen` 沒用 `shell=True`,沒有 shell 插值。
  - 引句:「`a = [sys.executable, os.path.abspath(__file__), "--vault", os.path.abspath(str(vault)), "choice-kill"]`」
  - `--diff=`、`--branch=` 與 `--only=<檔>:<行>` 都是單一 argv 項,檔名以 `-` 開頭不會被當選項。
  - `_choice_shard_split` 用 `_choice_loc_parse` 對每一行做回讀比對,解析不回原樣就整次退回單份。
- **暫存資料夾**:`tempfile.mkdtemp(prefix="lumos-ckshard-")` 的權限是 0700 且名稱隨機。
  - `RUN` 標記和 `shard-k.json` 都在這個資料夾裡,別的使用者或捷徑沒辦法預先放標記或結果檔。
  - `RUN` 用 `os.open(…, O_CREAT | O_WRONLY, 0o600)` 建立。
- **結果檔讀回**:`_choice_shard_read_result` 要求恰好七個鍵、前六個 `type is int` 且不小於 0、`interrupted` 是 bool,不合就當異常結束。
  - 偽造結果檔要先寫進 0700 資料夾,等於同一使用者的刻意偽造,屬系統天花板外,標 minor、blocking: 否。
- **清舊**:`_isolated_worktree_sweep(rr, "lumos-ckshard-")` 是既有函式,只掃系統暫存資料夾裡同前綴、超過一天沒動的目錄。
  - 捷徑目錄會被 `shutil.rmtree` 拒絕(錯誤被忽略),不會跟過去刪。
  - 計劃把 `--max-seconds` 限制在清舊時限減一小時以內,跑著的平行批次不會被別次呼叫清掉。
  - 同前綴但不是自己建的目錄,在單人單機、macOS 每人一個 `TMPDIR` 的情況下,不構成越界。
- **密鑰與信箱**:搜過整份 patch,沒有新寫的密鑰或信箱。命中的只有 `secrets.token_hex`、測試裡的假 `"token"` 欄位,以及筆記裡引用的公開郵件串網址。

**③非刻意、一步就能繞過的守衛:已看,無。**
- **環境殘留**:只殘留 `LUMOS_CHOICE_SHARD`、其餘缺或壞時,`_choice_shard_env` 回 `ok: False`,印一行原因後走單份,而且不再往下開平行。
  - 前置檢查、`_choice_kill_precheck` 與時限都沒被跳過,最壞只是少了平行。
- **三個變數都殘留且讀得懂時**:會進子程序模式。
  - 要這樣,暫存資料夾得還在,而且 `OUT` 所在資料夾要存在。
  - 監看執行緒發現 `RUN` 不在,就照「主程序要求停止」處理,記 interrupted、rc 2。
  - 結果是擋住該做的檢查(失敗方向是擋,不是放行),不是被繞過。
  - `LUMOS_CHOICE_SHARD_SECS` 殘留只會改時限,也是往擋的方向。
  - 這要求使用者自己 export 子程序專用的變數,而且可能殘留的資料夾通常早已被刪。我判成低機率的情況,不報。
- **Ctrl-C**:子程序不開新 session、留在主程序的程序群組,終端 Ctrl-C 直接到每一份,不會意外漏停。
  - 主程序在 `_situation_rule_signals` 之後才建 `RUN`,前置階段中斷時 `finally` 會刪暫存資料夾。
  - 主程序被 SIGKILL 時,子程序靠 `getppid` 變動停下。
- **檔名帶空白或中文**:都走單一 argv 項,不經 shell,沒有問題。

**併發類檢核題**(帳檔的單次寫入與 `O_APPEND`)已看,依派工詞判範圍外,標誤報。

最嚴重 severity:clean;blocking 共 0 條
