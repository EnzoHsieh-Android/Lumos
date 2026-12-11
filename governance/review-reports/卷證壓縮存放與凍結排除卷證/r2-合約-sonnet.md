severity: major

審查範圍:凍結快照 `r2-snapshot.md` 全文,對照 `scripts/lumos` 與技能文件逐項查證。我另外在暫存 repo 實跑了 `git diff` 的排除寫法和 `lzma` 的行為,暫存目錄已刪。

### C1 判定檔讀取沿用預設 256 KB 上限,大迴圈永遠壓不了
severity: major
blocking: 是

引句:「存在就用 `_retro_read_bytes` 讀、UTF-8 解碼後 `json.loads`」

- 規格說讀法「照 `_codeloop_pass_read_verdict` 的 fail-closed 步驟」,但只寫了 `_retro_read_bytes`,沒寫 `limit=None`。
- `_retro_read_bytes` 的預設上限是 `_RETRO_MAX_BYTES = 256 * 1024`(`scripts/lumos:25149`、`scripts/lumos:25322`)。超過就回「超過 256KB」,規格會把它歸到「讀不到」而 rc2 拒絕。
- 參照的 `_codeloop_pass_read_verdict` 是 `_retro_read_bytes(path, limit=None)`(`scripts/lumos:79818` 一帶)。
- `verdict.json` 的 `rows` 存整個迴圈每列帳的原文。目前最大的一份是 `governance/replay/code-規格閘不做節/verdict.json`,97,904 B;`governance/replay/code-待決問題改存開頭欄位/verdict.json` 是 108,098 B。輪數與資安席越多越大。
- 輸入「輪數多、帳列多的迴圈,verdict.json 超過 256 KB」,預期「照常判定輪」,照字面實作的結果是「rc2、永遠壓不了」。最需要壓縮的就是這種大迴圈。
- 規格要補明 `limit=None`,並加一個「大於 256 KB 的 verdict.json」的案例。

### C2 凍結前「副檔名不是紀錄類就是碼」的清單太窄,會擋掉正常卷證
severity: major
blocking: 是

引句:「副檔名不是紀錄類(.md、.json、.jsonl、.patch、.xz、.txt、.log)的檔,它就是碼不是紀錄」

- 規格叫操作者「停下,把它搬出卷證資料夾再凍」,對象是副檔名不在白名單內的檔。
- 實測 `git ls-files governance/review-reports` 的副檔名分布,已提交的卷證裡有 `.stdout`(87 支,Codex 席逐字稿)、`.trx`(90)、`.tsv`(54)、`.diff`(27)、`.bundle`(約 29,規格自己提到 101MB 那份)、`.prompt`(9)、`.gz`(5)。這些都不在白名單。
- 照字面做,帶 Codex 席的迴圈每次凍結都被叫停,搬出卷證資料夾又會讓帳上路徑失效。
- 既有的程式檔判法是反向的:`_nodehome_code_kind` 只把 `_NODEHOME_CODE_EXTS` 裡的副檔名當碼(`scripts/lumos:54193`、`scripts/lumos:53972`)。新規則應改成「沿用 `_NODEHOME_CODE_EXTS` 加執行位元」,不要另立紀錄白名單。
- 同一段的執行位元判斷與既有簿記判法一致,沒問題。

### C3 「凍結前多一步」的第二條指令沒給範圍
severity: minor
blocking: 否

引句:「與 `git diff --summary` 看卷證資料夾裡這次多了什麼」

- 字面的 `git diff --summary` 沒有 `<merge-base>..HEAD`,也沒有路徑規格。我在暫存 repo 實跑,它只印工作樹未提交的變動,看不到分支上已提交的新檔,抓不到新加的可執行檔。
- 正確寫法要帶同一組範圍與 `-- ':(top)governance/review-reports/'`。實測 `git diff --summary HEAD~1..HEAD -- ':(top)governance/review-reports/'` 會印出 `create mode 100644 …`。
- 排除用的路徑規格 `-- ':/' ':(top,exclude)governance/review-reports/'`,我從子資料夾實跑過,結果正確。

### C4 解壓記憶體上限的宣稱沒涵蓋解碼器自己的字典記憶體
severity: minor
blocking: 否

引句:「而且把上限常數調小時用 tracemalloc 量的配置尖峰應低於上限加兩塊再加 1 MiB」

- 規格只用 `max_length` 與 bytearray 長度限制輸出,沒設 `LZMADecompressor(memlimit=…)`。
- 實測:一個 76 位元組、標頭 `dict_size=1<<30` 的 xz,`decompress(data, max_length=1<<20)` 的 tracemalloc 尖峰是 1,073,811,498 位元組。RSS 沒漲,但 S3 宣稱的尖峰上限會被打破。
- 對照:`memlimit=64<<20` 時 Python 丟 `LZMAError: Memory usage limit exceeded`,可以直接當「讀不到」處理。
- 單人工具與自家壓縮指令(preset 6,字典 8 MiB)下風險低,但 S3 的斷言要嘛加 `memlimit`,要嘛限定測試輸入。
- S3 表列的「1 GiB 全零壓成的 `.xz`」若用真的 512 MiB 常數,測試會真的累積約 512 MiB。表裡要寫明這條用調小的常數,並用串流方式造 1 GiB 輸入。

### C5 離開碼:刪原檔失敗沒定義,多檔取最大會蓋掉 rc1
severity: minor
blocking: 否

引句:「多個檔逐個處理、彼此不影響,總離開碼取最大」

- 「兩次驗證都過才刪原檔」那步的 `os.unlink` 若丟 OSError,結果是原檔與 `.xz` 並存。這在規格的 rc1 清單(記憶體驗證失敗、寫檔 OSError、讀回不符)裡沒有,S11 也沒涵蓋。
- 取最大值也有副作用:一個檔 rc1(動手後出錯)、另一個檔 rc2(拒絕),總碼是 2,「動手後出錯」被報成「沒動手」。
- 建議把 unlink 失敗明列為 rc1,並說明總碼是否保留 rc1 的訊息。

### C6 「讀的是報告或收貨紀錄」把 seat-check 歸錯類
severity: minor
blocking: 否

引句:「不改,因為讀的是報告或收貨紀錄、壓縮指令不收」

- `cmd_seat_check` 除了讀報告,還會讀派工單 `materials` 列出的檔(`scripts/lumos:42465` 到 `42480`)。代碼審的派工單通常把 `rN-snapshot.patch` 列為材料。
- 對已壓的舊輪快照跑 seat-check,材料會變「讀不到」。結果只是印「讀不到的材料」並跳過出界判定,rc0、「只觀測不擋」(`scripts/lumos:42513` 一帶),所以不影響合約。
- 但〈現況〉的入口清單和〈做法〉的歸類都沒寫到這條路。要補一句「seat-check 讀材料、遇已壓快照只是降級提示」。

### C7 資安席一步的相容分析只想了單向,實際判法也不是「檔名交集」
severity: minor
blocking: 否

引句:「新指令的快照檔更少,只會讓」

- 實際判法在 `scripts/lumos:41445` 到 `41453`:`unseen = 判定輪的檔 − 資安席看過的檔`,另外比每支檔的雜湊。這不是〈做法〉技能文件第一點說的「檔名交集」。
- 相容段只分析了「資安席是舊指令、判定輪是新指令」。反向沒分析:另一台機器的技能文件還沒更新,判定輪用舊指令(含卷證檔),資安席是新指令(不含)。處置閘會印「N 支資安席沒看過:governance/review-reports/…」並判 fail。
- 建議在相容段補一條:判定輪快照要確認用新指令產的,或擋下時的訊息指向升級技能文件。

### C8 「秘密掃描本來就排除卷證資料夾」查無出處
severity: minor
blocking: 否

引句:「秘密掃描本來就排除卷證資料夾,卷證快照裡的程式差異也在分支的程式碼裡被掃過」

- 我在 `scripts/lumos`、`.github/workflows/ci.yml` 與 hooks 搜尋 secret、gitleaks、review-reports 的排除設定,這個 repo 內沒找到對應機制。
- 只有消費專案的 `csharp規則包` 講到 gitleaks,範圍設定在各專案自己手上。
- 這句是對現況的斷言,沒有出處。請補上出處,或改成「各專案自己的掃描設定決定」。

### C9 收尾順序:中途重凍後,第 6 步的凍結沒寫要帶 `--note`
severity: minor
blocking: 否

引句:「第 4 步表態 → 第 6 步凍結判定與 code-loop pass」

- 流程在壓縮前有一次 `loop replay --freeze … --note`(重凍到最後一輪)。之後第 6 步再凍結,`governance/replay/<編號>/verdict.json` 已存在,依 `scripts/lumos:1381` 一帶的規則,沒帶 `--note` 會被擋(`_replay_refreeze_blocked`)。
- 技能文件那段只寫「凍結判定」,沒提要帶 `--note`,也沒提會多一份歸檔檔。照寫的步驟走會被卡一下,補一句即可。

### C10 事故本身就是最新一輪的快照,必須多開一輪才能壓
severity: minor
blocking: 否

引句:「正確的用法是兩件一起做:開新一輪讓第 5 輪變成舊輪,再把第 5 輪的快照壓掉」

- 事故檔(123,776,112 位元組)是第 5 輪、也就是當時最新一輪的快照。規格的解法是先多審一整輪,才能壓它,而且若已有 verdict.json 還要再重凍一次。
- 多一輪可能超過分級的跑滿上限(`_cap_retro_check`、`cap-decision`),觸發人裁與回顧。這個額外成本只在〈要人裁〉一行輕輕帶過,沒寫跑滿時怎麼走。
- 這是設計取捨,規格自己承認,所以只標 ⚠,交編排者決定要不要在〈要人裁〉補一條。

### 其餘各節
- 〈名詞〉〈不做〉〈回退〉〈依據來源〉〈預期值表〉:已讀,無發現。
- 內部交叉引用(〈做法〉「壓縮指令」、「讀側入口」、「範圍取捨」、「記帳提醒」、〈實務隱患〉資源、〈要人裁〉、「第四點」)都對得上。
- `[[Projects/代碼審資安席_計劃]]`、`[[Projects/改制回測_計劃]]`、`[[Projects/代碼審收尾順序_計劃]]`、`[[Issues/審查快照層層包進前幾輪卷證會超過推送單檔上限]]` 在目前的 repo 裡都存在。
- 引用的函式與常數都有開檔核對過,存在:`_prov_read`、`_prov_check`、`_replay_git_blob`、`cmd_loop_replay`、`_disposal_security_step`、`_gated_seat_rows`、`_severity_check_row`、`_report_reader`、`cmd_canary`、`_write_bytes_atomic`、`_spec_freeze_out_path`、`_repo_walk_lstat`、`_loop_review_row`、`_disposal_round_groups`、`_LOOP_ID_PATH_CHARS`、`_ledger_rel_path`、`_vault_repo_root`、`_write_refusal_reason`、`_out_clean`、`_BOOKKEEPING_DIRS`。
- 凍結端 `verdict.json` 的 `round` 與 `rows` 欄位形狀,與規格寫的一致(`cmd_loop_replay` 的 `verdict = {…}`)。
- 其他讀快照的入口,我在 `scripts/lumos` 搜 `snapshot_path`、`spec_path` 與 `_prov_read` 的呼叫端,沒有漏掉的跨輪讀取。
- 週跑補凍結(`governance/autonomous_loop/replay_weekly.py`)會用帳上最後一個 `spec_path` 去凍結。這個路徑被規格的〈`--spec` 指到舊輪快照〉涵蓋,屬極少見情形,不另列。
- fix-check 只用 `git diff --name-only base head` 加隔離工作樹,不讀快照。凍結差異排除卷證資料夾不影響它。已讀,無發現。
- 派工鏡頭掛鉤 `dispatch-lens-hook.py` 只處理 `LUMOS-SPEC` 與設計審的 `spec-freeze`,不讀程式碼審快照。已讀,無發現。
- 技能文件要改的凍結指令:`SKILL.md:33`、`reference.md:607`、`templates.md:237` 三處都有列到。
- 風險類另有「壓縮檔的 `.gitignore`」等:`.xz` 不在 `_NODEHOME_CODE_EXTS` 裡,簿記豁免與 pitfalls 掃描不受影響,`*.tmp-wlf` 目前未被忽略,與規格說法一致。

### 對派工附的固定節點逐條判
- **`Systems/loop-convergence-recording`**
  - 內有 `KEY:… 留痕 sha 重驗(record 完刪改照樣擋)` 與「全讀側可重算」。
  - 本設計對已壓舊輪快照會放行(原檔不在、`.xz` 解壓後指紋對),屬字面例外。但仍用帳上指紋重算,精神上「可重算、改動照擋」不破壞。
  - 該節與 `loop status` 輸出的「record 完刪檔照樣擋」措辭需配合更新。
  - 判「不破壞合約,但節點文字與輸出訊息需補例外」。
- **`Systems/pitfalls-code-loop`**
  - 簿記豁免 `_BOOKKEEPING_DIRS` 與「簿記資料夾底下副檔名是程式檔的不算簿記」:`.xz` 不是程式副檔名,仍屬簿記,不影響。
  - 資安席一步的「看過的檔涵蓋最後一版」在 C7 的反向情形下會判 fail,是相容議題,不是對合約的破壞。
  - 其餘不影響。
- **`Issues/審查快照層層包進前幾輪…`**
  - 寫的「壓縮範圍」條件沒有後來加的「也不是現行判定檔的判定輪」這一條,落地時需同步更新。
  - 不影響本設計行為。

總結:最高等級 major,blocking 2 條(C1、C2),minor 8 條(C3 到 C10,不擋)。
