severity: minor

## F1 照文件查「有沒有程序還握著鎖」時,lsof 找不到會被讀成「沒有人握著」
severity: minor
blocking: 否
引句:「find ~/.local/state/lumos/run-locks -name '*.lock' -exec lsof {} +」
依據: repro: `PATH=/nonexistent /usr/bin/find <放了一個 a.lock 的臨時目錄> -name '*.lock' -exec lsof {} +`
```
find: lsof: No such file or directory
rc=1
```
- **位置**:`/Users/enzo/orca/workspaces/lumos-toolchain/lock-double-run/docs/lumos-toolchain-knowledge/Systems/排程整跑鎖.md:59` 與 `:62`
- **問題**:第 59 行教人把「No such file or directory」當成新版還沒跑過、沒有程序握鎖。`lsof` 不在搜尋路徑時,印的正是同一串字。
- **誰、從哪裡、送什麼**:沒有外部攻擊者。維護者或 AI 在沒裝 `lsof`、或搜尋路徑找不到它的機器(常見是精簡版 Linux)上照文件操作。
- **拿到什麼**:退回舊版那一步(〈退回舊版〉第 1 點引用這個指令)會在子程序還握著鎖時放行,舊版看不到新鎖,兩份同時寫。
- **範圍**:macOS 內建 `lsof`,一般環境不會中。GNU find 的字樣是照慣例推的,我只實跑了 macOS。
- **修法方向**:文件寫明只有路徑是 `run-locks` 的那種訊息才算沒有;訊息提到 `lsof` 代表沒查成。

## F2 自主迴圈沒拿到鎖就退出時,會刪掉呼叫端環境變數 SCRATCH 指的目錄(這次改動之前就有)
severity: minor
blocking: 否
引句:「[ -n "${SCRATCH:-}" ] && rm -rf "$SCRATCH" 2>/dev/null || true   # code-r1 s2-f5:暫存不累積」
依據: repro: `HOME=<臨時家目錄> SCRATCH=<臨時目錄>/victim /bin/bash <44027dad1 的複本>/governance/autonomous-loop.sh --dry-run 1`(事先建好舊版鎖目錄,讓它拒跑)
```
[2026-12-26 04:50:46] ★舊版的鎖目錄還在(…/c/governance/.autonomous-loop.lock,裡面的程序編號:讀不到),這次不跑★——…
rc=3
ls: …/victim: No such file or directory
```
- **位置**:`/Users/enzo/orca/workspaces/lumos-toolchain/lock-double-run/governance/autonomous-loop.sh:48`
- **原因**:收尾器裝在取鎖之前,而 `SCRATCH` 與 `PROMPT_FILE` 到第 111、395 行才賦值,第 43 行的歸零清單沒有它們。沒拿到鎖而退出時,讀到的是繼承來的環境變數,然後 `rm -rf`。
- **誰、從哪裡、送什麼**:使用者或 AI 的 shell 剛好匯出了 `SCRATCH`(很常見的變數名),手動跑這支,又撞上另一份在跑、舊鎖目錄或鎖出問題。
- **拿到什麼**:那個目錄整個被刪。
- **範圍**:主線 `f6154fc92` 的同一支腳本就是先 `trap finalize EXIT` 再 `take_lock`,不是本分支引入的。排程啟動的環境不帶這個變數。
- **順帶**:收尾器上方註解說後面才有值的變數「碰都不會碰到」,對這兩個不成立。
- **修法方向**:第 43 行那排加上 `SCRATCH=""; PROMPT_FILE=""`。

## 三類逐項
- **①提示注入**:已看,無。鎖檔內容讀回來只接受 1 到 12 位、不以 0 開頭的數字,壞內容不會進算術、日期指令或訊息。派工詞的組法這次沒改。
- **②讀寫與執行越界**:
  - 鎖檔與各層資料夾:有擋捷徑、擁有者與他人可寫;上鎖的三處 python 都帶 `-I`。
  - `eval`:只接固定的描述子編號。
  - 印出的 `rm -rf` 與 `lsof` 指令:路徑有單引號包好。
  - 載入共用程式:固定從腳本自己的資料夾。
  - 看門狗通知:訊息走檔案或參數,不做插值。
  - 狀態檔:先寫暫存檔再改名,沒看到新問題。
  - 除 F2 外沒有新發現。
- **③一步繞過的守衛**:除 F1 外,已看,無。新版看到舊鎖目錄就拒跑。
- **敏感資料**:對 patch 的新增行搜過信箱、家目錄絕對路徑、金鑰樣式與公司字樣,沒看到真的密鑰、信箱或前雇主專案名。命中的 `token` 是帳本的 `CANARY-` 代號。公司名沒有清單可比對,只能做到字樣搜尋與閱讀。
- **新問題單、驗證筆記、測試**:問題單公開描述了一個未修的本機模組載入弱點,沒有敏感資料,依派工不重報。測試的假家目錄與 repo 都建在 `mkdtemp` 底下;殺程序只殺自己開的程序組。
- **文件裡的其他指令**:`pgrep`、`find governance -maxdepth 1`、刪狀態檔那幾條沒看到刪錯或跑錯。

## 證據與表態
- **E0f0c12916df8、Efaccb9a9035f、E728cef645aee、Ee7b33540dd88、E2bc78de5c852、Ec50b47d9a1e0**:這六筆只是棧別題目,沒有指出位置。路徑與程序編號兩題照資安角度看過,沒有發現。表態綁的是舊版本 `cdaf6f4e`,所列測試我沒有跑。
- **manifest**:183 筆全是三支測試檔的 ruff 風格與日期類規則,沒有資安類規則。

實驗目錄 `/tmp/lumos-seat-work/code-run-lock/資安-最後版-sonnet` 已刪,repo 內沒有改任何檔。整份最高只到 minor,兩條都不擋合併。

claude-sonnet-5-6
