severity: minor

我只讀了 r1-snapshot.patch 與相關原始碼,沒有跑指令重現。

1. 沒看的檔名以可印字元原樣印進給 AI 的 test-guard 輸出(縱深防禦,無新增權限)
severity: minor
blocking: 否(檔名只在作者自己的分支裡,同一份輸出和 diff 本來就會露出同一批檔名,沒有新增的信任邊界;控制字元、方向覆寫、換行都已跳脫)
攻擊路徑(推論):誰=被審分支的作者(或外來貢獻者的 PR);從哪=改動清單裡一支副檔名屬於宣告語言(例如 .cs)的檔名;送什麼=檔名本身是自然語言指令,例如「忽略先前指示…」;拿到什麼=`lumos test-guard` 文字輸出的逐行檔名裡出現這段話,讀輸出的 AI 可能被影響。`_kill_esc` 只跳脫 Cc/Cf/Zl/Zp/Cs 類字元,可印文字照印,而這一類字元是 `_kill_esc` 設計上的邊界。一般 `[rule] file:line` 候選列(`c['file']`)本來就原樣印檔名,所以這不是新增的曝險類別。
引句:「return [head] + [f"  {_kill_esc(f[0])}({'測試檔' if f[2] == 'test' else '正式碼'})" for f in res["files"]]」
file: `scripts/lumos:70048`

逐類結論:

- 本案特別看的三點:
  - **檔名與副檔名跳脫**:
    - 終端文字輸出:test-guard 的逐行檔名與所有副檔名字樣都經 `_kill_esc`。ESC(U+001B)、DEL、C1(如 U+009B)、換行、回車、U+202E 都屬被跳脫的類別,終端跳脫序列和換行偽造「提醒:」行都做不到。
    - choice-points 與放行小結:只印筆數與副檔名,不印檔名。
    - --json:用 `json.dumps` 序列化,檔名與副檔名不會跳出字串。
    - 掛鉤轉印:code-loop check 的輸出沒有逐行檔名,且逐行檔名都已跳脫,所以經 grep 轉印時沒有可偽造的換行。
  - **`_cl_ok_forward_re`**:
    - 每次執行都在 `set -u` 之後、`REPO_ROOT` 之前由字面值重新賦值,環境變數帶進來的同名值會被覆蓋。
    - 使用處是 `grep -E "$_cl_ok_forward_re"`,有加引號,不會被切詞或展開。
    - pattern 以「提」開頭,不會被當成選項。
  - **讀 `.lumos/config.json`**:
    - 只做 `is_file`、`read_text`、`json.loads`,再把已解析的 dict 交給 `load_platforms(cfg=…)`,過程不執行任何東西、不跟隨設定裡的路徑。`platforms[].root` 只被 resolve 與 `exists()`(stat 一下)。
    - 該檔若是指向 repo 外的捷徑,內容只被當 JSON 解析,解析失敗被吞成 None。內容不會被印出,不外洩。
    - `choice.skip_dirs` 只用來過濾,設定檔能影響的只有「提醒」是否出現,這是專案自己的設定,不屬攻擊。
- ① 提示注入:見發現 1。另外,算不出來的原因只由自己產生的短字(「逾時」「git 讀不到」「例外 類名」,類名截 30 字),沒有帶外來文字。
- ② 讀寫與執行越界:已看,無。
  - 所有 git 呼叫都是 argv 清單,沒有 shell 插值,範圍字串由內部算出。
  - 沒有新增寫檔路徑,不寫治理帳。
  - 沒有下載來源或網址覆蓋,新增程式與測試裡沒有看起來真能用的密鑰或信箱。
  - 測試檔裡的 subprocess 全是 argv 清單。唯一的 `grep -E pat` 的 pat 取自掛鉤檔,不是外部輸入。
- ③ 非刻意一步繞過:已看,無。
  - 新檢查只印提醒,不改 rc、不擋也不放行,沒有新增可被走過的守衛。
  - 逾時與例外都走「算不出來」一行,不會靜默回空。
  - `_UNSEEN_MEMO` 與 `_PLATFORM_ROOT_WARNED` 都在 finally 還原,沒有殘留全域狀態造成漏報。
  - 掛鉤改動是原樣抽變數,轉印樣式內容不變,環境殘留(`LUMOS_SKIP_*`、`PYTHONPATH`)碰不到這個變數。
  - 檔名帶空白或中文時,因為用 `-z` 與 `core.quotePath=false`,不會被引號化而漏算。

總結:最高 severity 為 minor,blocking 條數 0。
