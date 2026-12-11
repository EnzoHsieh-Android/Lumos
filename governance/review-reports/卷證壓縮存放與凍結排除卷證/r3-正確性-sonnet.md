severity: minor

這一輪我找不到照字面實作會做錯行為或漏掉合約的問題。每個讀側入口都走了一遍,各種狀況的結果都跟條款一致。下面 9 條都是 minor。我另外用實驗驗了這幾件事:
- 解壓迴圈在剛好等於上限時讀得完,上限減一時判超限。
- 後接四個零位元組、兩個串流串接、被截斷的檔都被擋下。
- 宣告 256 MiB 字典的 60 位元組檔,在 64 MiB 記憶體上限下丟 `Memory usage limit exceeded`,沒有上限時 tracemalloc 尖峰是 256.07 MiB。
- 排除寫法 `-- ':/' ':(top,exclude)governance/review-reports/'` 從 `scripts/` 子資料夾執行也排得對。

## 逐格走的結果

| 情形 | `_prov_read` 快照鍵與資安席一步 | 凍結 | 回放 | 壓縮指令 |
|---|---|---|---|---|
| 只有原檔 | 與現行逐字相同 | 與現行相同 | 與現行相同 | 壓 |
| 只有 `.xz`,內容正確 | 對得上 | 改問 `.xz` 的 HEAD 版本 | 解壓後比指紋 | 印「已壓過」,rc0 |
| 兩個都在 | 只讀原檔 | 只問原檔 | 只讀原檔 | 驗 `.xz` 解回指紋,對就只刪原檔 |
| 兩個都不在 | 讀不到,第二欄是帳上路徑 | 擋下 | 判佚失 | rc2 |
| `.xz` 壞或指紋不符 | 讀不到或 mismatch | 照常 | 佚失或內容被動 | 兩份都不動,rc2 |

凍結記的 `git_blob` 對回放不參與判定,回放只比解壓後內容的指紋,所以壓縮前後對得上。

## 發現

### C1 壓縮指令的資料夾 fsync 在 Windows 上一定失敗
severity: minor
blocking: 否
引句:「開 `<p>.xz` 做 `os.fsync`、再開所在資料夾做 `os.fsync`」
`scripts/lumos:67` 有 `_IS_WIN`,工具支援 Windows。Windows 上 `os.open(資料夾)` 會丟 PermissionError,唯讀開啟的檔案 fsync 也會失敗。照條款字面做,每次都會走「fsync 失敗就刪掉剛寫的 `.xz`、rc1」,指令在 Windows 完全不能用。檔案沒有損失,只是功能失效。spec 沒提平台差異,也沒說 Windows 要略過資料夾 fsync。⚠ 專案是單人用 macOS,交編排者決定要不要補一句「Windows 略過資料夾 fsync」。

### C2 〈名詞〉說代碼審的 spec_path「就是那一輪的快照」,帳上實測不成立
severity: minor
blocking: 否
引句:「代碼審另帶 spec_path,值就是那一輪的快照」
查 `docs/.canary-log.jsonl`,`code-` 開頭迴圈有 snapshot_path 的 4404 列裡,1195 列的 spec_path 不等於 snapshot_path。例:`code-entry-latch` r1 的 spec_path 是 `docs/lumos-toolchain-knowledge/Projects/圖譜進迴圈入口栓_計劃.md`,snapshot_path 是 `governance/review-reports/code-entry-latch/r1-snapshot.patch`。
- 壓縮指令判斷不依賴這個假設,最新一輪、判定輪都看四個路徑欄,所以不影響行為。
- 但〈範圍取捨〉說最新一輪快照因為「就是 `--spec`」才不壓,讀者會被誤導。
- 〈現況〉說「`_hash_chain_check` 對 `--spec` 算指紋(代碼審慣例 `--spec` 就是判定輪快照)」也是同一個假設。
建議改成「多數是、也有帶計劃路徑的」。

### C3 `_replay_git_blob` 加參數會讓既有測試丟 TypeError,spec 沒提要改它
severity: minor
blocking: 否
引句:「`_replay_git_blob` 多一層——呼叫端告訴它這個路徑是不是帳上的快照」
`scripts/test_lumos.py:55030` 的 `t_loop_replay_freeze_race_needs_note` 用兩個參數的 `_race(root, rel)` 取代 `_replay_git_blob`。呼叫端多傳一個參數,測試就丟 TypeError、翻紅。實作時會立刻發現,但〈估計改動〉沒列「改既有測試」。

### C4 〈做法〉說 S5 逐字相同,但沒要求先證明資安席那一步真的執行到
severity: minor
blocking: 否
引句:「處置閘的輸出與離開碼應跟壓縮前逐字相同」
對應「測試假綠形態」的 INVARIANT:翻紅釘要有前置斷言。資安席一步在非高風險、生效日前或定錨不符時會印「—」跳過,兩次輸出一樣就綠,但根本沒讀壓縮檔。
- 預期值表只寫了「定錨 high」,測試沒要求兩次輸出都含 `資安席: ✓ —`。
- 內容也沒要求含 CRLF 或單獨的 CR。條文要求跟 `read_text` 的通用換行轉換同義,測試只放了 `\xff`。
- S8 也有同形缺口:只寫「兩輪的迴圈」,沒寫第一輪必須有資安席帳列。沒有的話第一輪快照不在 golden 的 files 裡,「不報被動」會空轉成立。

### C5 壓縮指令讀帳時略過壞行,但會刪原檔
severity: minor
blocking: 否
引句:「呼叫 `_canary_ledger_scan(env)`,用它的 by_loop」
`_canary_ledger_scan` 底層的 `_canary_ledger_rows` 會跳過壞行。處置閘(`_loop_status_disposal` 的 `n_badlines`)遇到壞行是 rc2 fail-closed,spec 自己也說「判不出判定輪就不冒險」。壓縮是破壞性動作,卻對壞行 fail-open。壞行若是最新一輪的列,「最新一輪」就會算成上一輪。實際風險小:`.xz` 已驗過,原檔可無損解回,而且閘本身也會 rc2。不過條文可以明講「帳有壞行也拒絕」,或在〈做法〉說明為什麼可以略過。

### C6 修補差異的 archive_only 清單用了錯的範圍
severity: minor
blocking: 否
引句:「清單用上面那條 `--name-only` 指令取」
「上面那條」是 `<merge-base>..HEAD` 整條分支的範圍。`rN-repair.patch` 的範圍是 `<修前>..<修後>` 兩個固定提交。照字面取,清單會多列這次修補差異根本沒包含的卷證檔,而且 `--diff-filter=d` 會漏掉被刪的卷證檔。條文應寫「用同兩個固定提交跑一次 `--name-only`」。
另外 templates.md §3.1 第 2 步原文是「這份差異含兩版之間全部已提交變動」,加排除後這句要改寫,spec 只處理了第 5 步,沒提這句。

### C7 凍結前人工檢查的覆蓋範圍比條文讀起來窄
severity: minor
blocking: 否
引句:「其中副檔名在既有程式檔清單 `_NODEHOME_CODE_EXTS`」
- `_NODEHOME_CODE_EXTS` 只有 27 個副檔名,沒有 `.rb`、`.pl`、`.bat`、`.cmd`、`.zsh`,也沒有無副檔名的腳本。
- `--summary` 只列新增與模式變更,不列「既有 100755 檔內容變了」。repo 裡有 5 支 100755 的 `.sh.txt`,改了內容不會被叫停。
- 這個清單是 scripts/lumos 的內部常數,技能文件若不內嵌,執行的人得去讀原始碼。若內嵌,就多一份複本,`t_code_exts_lists_agree` 只釘五份,管不到技能文件這份。

〈要人裁〉已承認是人工步驟,這條只是補充覆蓋範圍。

### C8 重凍步驟依賴「凍結接受非綠判定」這個尚未修的 Issue
severity: minor
blocking: 否
引句:「再 `lumos loop replay <編號> --freeze --spec <最後一輪快照> --repo <根> --note "<為什麼重凍>"` 重凍到最後一輪」
壓縮流程的 ② 在最後一輪還沒處置完時就重凍,此時處置閘可能是 rc1,凍出來的是紅色判定檔。`Issues/凍結接受非綠判定` 還是 open,它預計的修法是「凍結時判定非綠預設擋下 rc2」。那個 Issue 一修,② 這一步就會被擋,而這份計劃沒有跟它掛回頭條件。建議加一行「若凍結改成預設擋紅,② 要改成先把最後一輪處置到綠再凍」。

### C9 小的文字精度問題
severity: minor
blocking: 否
引句:「files 的鍵是帳上路徑、sha256 是解壓後內容的」
- S7 的 files.sha256 是凍結程式直接抄帳上的 `snapshot_sha256`,不是重算解壓後內容。兩者在閘綠時相等;閘紅(例如 `.xz` 壞掉)時不等,回放才會報被動。
- 〈現況〉說「`prov_path(...)` 的回傳值加 `.xz`」,但 `_nogo_snapshot_rows` 的 `prov_path` 回傳 `Path`,`Path + ".xz"` 會丟 TypeError。實作要用 `with_name(name + ".xz")`,或先 `str()`。
- `_codeloop_pass_read_verdict` 現行對 `verdict.fails` 是可省略的(`res.get("fails", [])`)。條文「verdict.fails 是清單」若實作成必填,會是新增的嚴格度,而〈相容〉④只說多驗 rows。
- 〈實務隱患〉說 `.gitignore` 補 `*.tmp-wlf` 後「`git status` 看得到」,這只對消費專案成立。本 repo 補了之後,筆記寫入中斷留下的暫存檔也會被忽略。

## 附上的固定席節點

- `Systems/loop-convergence-recording` ★RISK★:不影響合約。判定回放「凍結閉包含卷證 HEAD blob」仍成立,只是壓縮檔的 blob 取代原檔的 blob。PITFALL「重凍沒帶 `--note`」與 S19 的流程相容。
- `Systems/autonomous-iteration-loop` ★RISK★:不影響。`replay_weekly.py` 只掃 `*/verdict.json`,補凍用的是帳上最後一筆 spec_path,仍是原檔。
- `Systems/lumos-cli-read` ★INVARIANT★(search 預設排除 superseded):不影響,這份設計沒碰 search。
- `Systems/測試假綠形態` ★INVARIANT★:需要補強,見 C4。
- `Systems/convergence-evidence-gate`、`Systems/reversibility-governance-ledger` ★RISK★:不影響。唯一的互動是重凍照舊寫 `replay-refreeze` 治理事件,這份設計沒改寫入方式。
- `Issues/凍結接受非綠判定`:見 C8。

## 實務隱患各類(本席範圍)

- 效能:已讀,無新發現。回放 ② 原本就是 `_sha256_file` 整檔 `read_bytes`,改叫快照純讀沒有變差。
- 資源:已讀,無發現。我跑過的解壓迴圈沒有檔案控制代碼洩漏,暫存檔由 `_write_bytes_atomic` 的 `BaseException` 清掉。
- 回退:已讀。還原腳本的 `assert` 在 `python -O` 下會失效,是文件精度層級的小事,不另立一條。
- 不可逆:已讀,無發現。先驗後刪,刪原檔失敗時兩份都在、可重跑。
- 相容:已讀,見 C8 和上表。

最高等級 minor,blocking 0 條。
