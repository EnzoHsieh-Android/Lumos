severity: minor

### R1 第二個訊號落在收尾途中時,可能跳過砍程序群組
severity: minor
blocking: 否
引句:「for sig in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):      # 外層逾時、關終端、Ctrl-C」
file: `scripts/hooks/claude/deploy-verify-hook.py:1810`
1. 輸入:鉤子正在讀 `kubectl config view` 或 `kubectl kustomize` 時,連續收到兩個訊號(連按兩次 Ctrl-C,或外層逾時 SIGTERM 之後緊接 SIGHUP)。
2. 第一個訊號的處理器丟出 `SystemExit`,進入 `_kubectl` 的 `except BaseException:` 準備呼叫 `_kill_group`。第二個訊號若剛好在 `killpg` 之前到達,又丟一次 `SystemExit`,`killpg` 沒執行。`Popen` 回傳到 `try:` 之間也有同樣的空窗。
3. 結果:kubectl 的程序群組(自己的 session)沒被砍,會留到它自然結束。窗口只有微秒級,而且 SIGTERM 這個窗口在修前就存在。修補把 SIGHUP、SIGINT 也納入,等於多開了兩種觸發來源。
重現:未能重現。用假 kubectl(忽略 TERM/HUP/INT,另開 `sleep 300` 子程序)實測:
- 單一訊號各 3 種:鉤子約 0.02 到 0.04 秒內以結束碼 0 退出,`ps` 沒有殘留的 kubectl 或 sleep。
- 一次送 2、3 個訊號,重複 30 次,沒有殘留程序。
- 雙 SIGINT 時結束碼有時是 -2。收尾階段 Python 把訊號處理器還原成預設,第二個訊號直接殺掉程序,不影響子程序已被砍掉這件事。
- 有一次 `Popen.__del__` 被第二個訊號打斷,stderr 印出 `SystemExit` traceback,但沒有留下程序。
歸因:未判定(沒能重現)。修前 `hook_old.py`(ee42076e)只裝 SIGTERM,SIGTERM 的窗口兩版相同。SIGHUP、SIGINT 的窗口是修後才有。我不確定這算修補新增還是原本就有。

### 資源類重點(沒有 finding)
- **處理器安裝時機**:在 `_on_bash` 內、`_Recorder.run()` 之前,此時還沒開任何子程序。`entry` 之前的流程沒有子程序。
- **`SystemExit` 的路徑**:`_guard` 只攔 `Exception`,不會吞掉 `SystemExit`。
- **程序群組與等待**:`start_new_session=True` 讓 kubectl 自成程序群組。`killpg(proc.pid)` 砍的是自己開的那組,砍完 `proc.wait(2)`,不會留殭屍。群組已不在或平台沒有 `killpg` 時,退回只殺直接子程序。
- **不會誤砍別人的程序**:`killpg` 只出現在讀取例外路徑,正常讀完 `proc.wait` 回來後不會再砍。
- **`_OutputTooBig`**:與逾時走同一條 `except`,砍完回 None。
- **缺 SIGHUP 的平台**:`signal.SIGHUP` 缺席時,`for` 迴圈在 `AttributeError` 處中斷,後面的 SIGINT 不會裝。目標是 macOS 與 Linux,不構成 finding。
- **`_SECRET_FLAGS` 新增的兩個分支**:實測最壞輸入都在 0.04 秒以內,沒有災難性回溯。測的是約兩萬字的未閉合引號、反斜線、引號交錯與重複旗標。
- **大輸入判讀**:約兩萬字的 `bash -c` 切段、`-o` 選項重複、eval 重複、管線 730 段、`$(` 巢狀 3000 層,整支 `_Recorder.run` 在 0.03 到 0.57 秒。管線那組要寫 730 筆待驗收,修前修後同量級,沒有平方成長。
- **namespace 上限**:指令分開的 namespace 剛好 50 個寫出 50 筆,51 個只寫 1 筆 unknown。超過時一筆 namespace 記錄都還沒寫。
- **掃描成本(`_scan_manifest`)**:4MB 檔案四萬個文件約 0.4 秒、尖峰 100MB 上下。含單行無換行、純 `---`、深層 JSON(`RecursionError` 已接住)。
- **掃描成本(目錄)**:六萬檔的目錄 `_scan_path` 0.15 秒回 None。檔案數上限與管線檔、裝置檔的 `S_ISREG` 檢查照舊有效。每檔讀取前都查 `_left()`,最多超出一支檔的時間。
- **檔尾大檔邊界**:`fh.read(_OUT_MAX)` 只讀前 4MB,超過的檔尾被忽略。這是修前就有的取捨,沒有新的失敗場景。

### 檢核清單 5 條
- 併發 `global _BUDGET_START`(行 90):範圍外,標誤報。
- 資源 行 1158 的 `open(`:`with open(f, "rb") as fh`,確定關閉。誤報。
- 資源 行 1298 的 `os.open(`:`try/finally: os.close(fd)`,確定關閉。誤報。
- 資源 行 1423 的 `open(`(`_read_text`):`with open`。誤報。
- 資源 `scripts/lumos:47863`:`with opener.open(...) as resp`。誤報。`_DV_HTTP_MAX` 與 `_DV_HTTP_TIMEOUT` 的總時限檢查在迴圈內。這次修補沒動主程式,沒有新增問題。

### 圖譜鏡頭
- 固定席附加段只列出 `hook逾時預算.md`(牽連檔 `scripts/merge-claude-settings.py`)與幾篇「超出上限只列名」的筆記,沒有節點內容可逐條答。
- 就我讀到的範圍:這份 diff 沒改預算常數與 `_BUDGET_RATIO`。新增的訊號處理與 `_OutputTooBig` 不改變「每個子程序逾時取剩餘預算(`_left()`)」的做法。我沒有節點正文,不能判定是否破壞該節點的合約。
- 「這次新增的殘留」算不出來,我沒有材料可答。

### 三問
1. **原問題的修復效果**
   - claim:鉤子收到 SIGTERM、SIGHUP、SIGINT 都會收掉子程序並以結束碼 0 退出。
   - input:假 kubectl(忽略 TERM/HUP/INT,另開 `sleep 300`),2 秒後送訊號。
   - expected:鉤子退出、`ps` 沒有 kubectl 與 sleep 殘留。
   - case_source:`dv-r3-fixed`(8ab72c29)的 `hook.py`,另取修前 `ee42076e` 的 `hook_old.py`。
   - before:我只對修後版做了完整訊號實驗,修前只比較了正規式與大輸入耗時,沒有重跑 SIGHUP、SIGINT 的訊號實驗。所以這項修前結果「未判定」。程式上修前只裝了 SIGTERM。
   - after:三種訊號各一次,結束碼都是 0,耗時 0.02 到 0.04 秒,沒有殘留。
   - comparison:修前訊號行為未實測,不能比。
   - attribution:SIGTERM、SIGHUP、SIGINT 在修後版的行為是否為修補造成,未判定。
2. **修補處的正常、錯誤與相鄰路徑**
   - 逾時、輸出超限、例外都走 `_kill_group`,與 `_OutputTooBig` 的改法一致。namespace 上限在 50 與 51 各自如預期。
   - 修前修後在最壞輸入下(未閉合引號 `_redact`、管線、`$(` 巢狀、多選項 `bash`)的耗時同量級,沒有新的平方成長。
   - 正規式的 before 與 after 都已跑。實測載入的是各自 `git show` 出來的檔案。
3. **新發現**
   - 只有 R1,見上方。before 與 after 都沒能重現,歸因未判定。
   - 未驗範圍:主程式 `scripts/lumos` 的 HTTP 讀取,因為這次修補沒動它;Windows 與缺 SIGHUP 的平台。

最高等級是 minor:只有一個窗口極小、沒能重現的訊號競態疑慮,其餘資源路徑實測都乾淨。
