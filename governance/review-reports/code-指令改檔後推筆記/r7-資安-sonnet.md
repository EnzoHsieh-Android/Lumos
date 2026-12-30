severity: clean

資安鏡頭沒有發現能被利用的洞，也沒有要放保密段的內容。

**先講一件我造成的事：** 我跑了 `python3.14 scripts/lumos anchor verify`，它會往真的 repo 寫一筆治理帳，違反了「只讀」。多出的檔是 `/Users/enzo/orca/workspaces/lumos-toolchain/notes-on-any-edit/docs/.ledger/governance/20261230T172120609866Z-e0e2e5e7.jsonl`，內容是 `gate: anchor, kind: blocked`。派工只准我刪自己的實驗資料夾，所以我沒刪，請編排者決定去留。

工作區另外還有三處變動，不是我下指令寫的，我也沒動：
- `docs/.ledger/canary/20261230T172151011897Z-3960614e.jsonl`：內容是 r6 的記帳，`auditor` 欄寫著「資安-sonnet」。
- `docs/.ledger/escape/20261230T172200503602Z-71a219d5.jsonl`
- `governance/review-reports/code-指令改檔後推筆記/r6-fix.json`（已修改）

看起來是別的程序在記帳，請確認來源。

### 三類逐項
- **① 提示注入：已看，無。** 差異裡進到給 AI 文字的只有條款與考題敘述，以及 `reread-verdicts` 那份 JSON。JSON 的欄位是固定值和指紋，`rows` 是空的。
- **② 讀寫與執行越界：已看，無。**
  - 假 git 寫在考題的臨時 `bin/` 裡，只透過考題自己組的 `env()` 放進 PATH。
  - `env()` 是整組重建的：`HOME`、`TMPDIR` 指向臨時夾，設了 `GIT_CONFIG_NOSYSTEM=1`，不繼承 `GIT_DIR`。所以碰不到真的 git 設定與家目錄。
  - `c.spy = {"clock": 60}` 只在掛鉤的子程序裡撥時鐘。
  - 改過的樣式 `*--verify*commit*` 只是 shell `case` 的比對，沒有新增任何外部輸入插值。
- **③ 一步就繞過的守衛：已看，無。**

### 特別點名的幾項
- **考題放寬後防護有沒有變鬆：沒有。**
  - `t_cmdpush_failure_orders` 停下之後的篩選，我把新舊條件各列舉一次：舊的 4 組、新的 5 組，多出 `(比對失敗, 列檔失敗, 比對失敗)`，沒有少掉任何一組。乘上第四步 3 種，正好是 15 種。
  - 假 git 的樣式比原本窄。兩支用到它的考題都有「補不到」的斷言，信號永遠不觸發的話會紅。
  - 實跑結果：`-k cmdpush_retaken` 為 21 passed、0 failed；`-k cmdpush_promise` 為 12 passed、0 failed。
- **放行清單合併解衝突：沒有多放也沒有漏。** `.lumos/lint-waivers.json` 可正常解析。以條目為單位比對 `90891dd53` 與 `20a0cad0c` 的聯集和修後版本：多出 0 條、遺失 0 條。
- **公開內容：** 材料裡沒看到尚未修的重現步驟，也沒看到真的可用的憑證或信箱。放行理由裡提到的帳密是考題假資料。

### 順手看到、不算資安發現
- **簽章在修後版本對不上。**
  - `anchor verify` 在 `651611aed` 失敗，共 10 支檔，含五支掛鉤與 `test_command_notes.py`。
  - 三份 `governance/anchors/...json` 的衝突取了主線那一側，跟合併後的檔案內容不符。
  - 這會擋下推送，不會放行壞東西，但推之前需要重新簽章。我沒驗修前版本是否通過。
- **歸因說明有一句跟提交紀錄不符。** `r7-repair-binding.json` 的 `attribution_limits` 寫「兩端之間沒有接主線」，但 `90891dd53..651611aed` 之間有合併提交 `66e61fe51`（接上 `20a0cad0c`）。做歸因判斷時請別依賴這句。

### 固定席、三問與沒驗的部分
- **固定席筆記：** 這次沒有附任何節點（鏡頭算不出範圍），沒有可逐條判的。
- **第六輪重大問題（t1）是否修好：** 不在資安鏡頭內，我沒判。
- **有沒有弄壞別的行為或夾帶無關改動：** 資安面沒看到。差異裡除了考題、條款與卷證，還有接主線解衝突的結果（放行清單與三份簽章）。
- **新函式與旁邊同類的做法：** 這一輪沒有新函式。
- **沒驗的：** 沒跑 `-k cmdpush_failure_orders`；沒做「拿掉存檔條件任一半會不會紅」的改壞實驗；沒重跑假 git 的穩定性；沒逐字核對條款 S20。

實驗資料夾 `/tmp/lumos-seat-work/code-指令改檔後推筆記/資安-sonnet` 已照指定的指令刪掉。

**一行總結：** 資安面 clean；要處理的是我誤寫的那筆治理帳，以及推送前得重新簽章。
