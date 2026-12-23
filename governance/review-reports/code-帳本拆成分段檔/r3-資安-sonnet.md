severity: clean

資安席沒有發現可利用的洞。有一項不屬資安、但跟派工詞「要維持」清單不符的行為改變，寫在三問的第②題，請編排者判斷。

## 三問

### ① 原問題的修復有什麼行為證據

在臨時目錄的兩份複本上各跑一次：修前 `cc2060a93`、修後 `fed0133f9`。

| 案例 | 修前 | 修後 |
|---|---|---|
| 啟用過的專案刪掉舊審查帳，跑 `ledger cat canary` | 回 0，說「沒有這本帳」 | 回 2，擋下並講是哪個檔 |
| 同上，跑 `code-loop skip --note n` | 回 0，說「已留痕」 | 回 2，擋下 |
| 同上，跑 `code-loop check` | 回 0 | 回 1 |
| 同上，連 `docs/.ledger` 也整個刪掉 | `cat`、`skip` 都放行 | 都擋下 |
| 治理帳唯讀時跑 `skip` | 回 0，說「已留痕」，本機留了記號 | 回 2，本機不留記號 |

修後另外實跑了這些：
- **寫入端**：舊帳缺檔時，問「現在寫哪個檔」會丟錯。整個 `.ledger` 不在、或舊帳被列進忽略規則，結果相同。
- **問不到 git**：`.ledger` 整個不在、舊帳還留著說明行時，會放行的入口擋得住。
- **竄改明細的還原指令**：路徑帶換行、ESC、U+2028、U+202E、`\x85`、tab 時，一律改印 `git checkout <起點> -- docs/.ledger`。帶引號與 `$(id)` 的名字有正確加 shell 引號，中文與空白的名字照樣點名。
- **`docs/.ledger` 是指到 repo 外的捷徑**：印「加到哪個檔」的那支函式這次多了建資料夾的動作，但捷徑檢查先擋，repo 外沒有生出任何東西。
- **子資料夾跑 `ledger cat`**：`sub/docs` 是指到外面的捷徑時回 2，不印內容。

`python3.14 scripts/test_lumos.py -k t_lsplit` 在 `fed0133f9` 上是 249 passed、0 failed。

### ② 正常、錯誤與相鄰呼叫路徑是否仍成立

- **修前修後相同**（實跑）：
  - 沒啟用分段的專案刪掉舊帳後跑 `skip`，回 0。
  - 沒有 `docs/` 回 0；非 git 資料夾兩版都回 2。
  - `code-loop pass` 成功時（啟用與沒啟用各一次），本機記號與治理帳那筆的欄位集合相同。
- **有一項改變（不屬資安，不列發現）**：派工詞要求「沒啟用分段的專案、治理帳唯讀，行為跟修前一樣」，實際不一樣。
  - 做法：沒啟用分段，`chmod 444 docs/.governance-log.jsonl`，跑 `code-loop skip --note n`。
  - 修前：回 0，印「已留痕」，本機有記號。
  - 修後：回 2，印「治理帳寫不進去，這次沒有留痕」，本機沒有記號。
  - 歸因：有證據的修復造成的行為改變。
  - 方向是往擋的那邊，沒有可利用之處。修前那句「已留痕」本來就不實。要改的比較像那條「要維持」的敘述，請編排者確認是否刻意。

### ③ 新發現的同一案例修前修後各是什麼

沒有新的資安發現。第②題那項的兩版結果如上。

## 固定席節點

只看了各節點的狀態、職責行與合約行，沒有逐篇讀全文。

| 節點 | 會不會被這份改動破壞 |
|---|---|
| `Issues/code-loop守衛main-direct盲區` | 不會。推送掛鉤只多一個放行時轉印的樣式，擋下條件沒動。 |
| `Systems/autonomous-iteration-loop` | 不會。讀帳改走 `ledger cat`，讀不到時丟錯，不當成零筆。 |
| `Systems/bound-tests-gate` | 不會。帳壞時 `code-loop check` 提早回 1，比原本嚴；竄改比對只提醒。 |
| `Systems/lumos-cli-read` | 不會。`search` 那條合約的路徑沒改到。 |
| `Systems/guard-kill` | 不會。殺傷力帳只換了寫入目標，離開碼順序沒動，新警告走標準錯誤。 |
| `Systems/cross-family-audit` | 不會。相關的只有離線統計腳本的讀帳方式。 |
| `Systems/測試假綠形態` | 不會。我沒有對新測試逐條做改壞驗證。 |
| `Systems/pitfalls-code-loop` | 不會。分級與審查規則沒改，`pass`、`skip` 只在寫不進治理帳時多擋一次。 |

超出上限、只列名的節點沒有作答。

## 其他必答

- **新增殘留**：凍結 patch 裡沒有 `governance/residual-index.json` 的改動，新增的治理帳列裡也沒看到 `residual-ask`。所以沒有殘留問答需要比對有沒有換編號或改字重問。
- **表態記錄**：`py-eventloop`、`py-external` 兩題標不適用，看到的程式不牴觸；新增的外呼只有本機 git 與讀帳子程序，都帶逾時。
- **秘密掃描**：對新增行用樣式掃信箱與常見密鑰格式，只中一個測試假資料 `hunter2@example.invalid`。

## 讀取範圍（照實）

- **修補差異**：程式與筆記部分都讀了。其中兩個帳本分段資料檔只看了開頭。
- **凍結 patch**：讀的是新增行，含 `scripts/lumos`、外部腳本、掛鉤、兩支測試、技能手冊、架構文件與圖譜筆記。
- **沒讀到的**：
  - 刪除行與多數上下文行沒讀（`governance/` 腳本與掛鉤那段有讀完整差異）。
  - 過長的行有截短（約 120–260 字）。
  - 帳本資料列與 `verdict.json` 只看每行開頭。
- **測試**：`test_autonomous_loop.py` 沒有實跑。

臨時目錄已刪，repo 沒有寫入任何東西。

相關檔案：
- `/Users/enzo/orca/workspaces/lumos-toolchain/ledger-split/scripts/lumos`
- `/Users/enzo/orca/workspaces/lumos-toolchain/ledger-split/governance/review-reports/code-帳本拆成分段檔/r3-repair.patch`
- `/Users/enzo/orca/workspaces/lumos-toolchain/ledger-split/governance/review-reports/code-帳本拆成分段檔/r3-snapshot.patch`

模型 ID：`claude-sonnet-5-6`
