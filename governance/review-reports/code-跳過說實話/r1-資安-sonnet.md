severity: clean

沒有找到可利用的洞。

**三類逐項結果**

① 提示注入:已看,無。
- `post-commit` 印給 AI 的「原因」只認兩個固定字串,記號檔的其他內容一律丟掉。
- 標題、分支名、檔名只寫進帳檔,不會印在掛鉤輸出裡,寫入前會拿掉控制字元,並跳脫反斜線與雙引號。這些字串沒有被當成指令做插值或 `eval`。
- `cmd_gov` 只是把 `reason` 接在原本就會顯示的標題前面。要塞任意 `reason` 得手改帳本,屬範圍外。

② 讀寫與執行越界:已看,無。
- `post-commit` 拿掉找 Python 那段之後,清 PATH 那段仍排在第一個 git 之前。`head`、`date`、`tr`、`sed`、`tail` 也都走清過的 PATH。
- 這支現在不再執行 `LUMOS_PYTHON` 指到的檔,可執行面比原本小。
- 記號檔路徑由 `git rev-parse --git-path` 取得,落在工作樹自己的 git 目錄,clone 帶不進捷徑。
- `docs/.bypass-log.jsonl` 若是捷徑,附加寫入會跟過去。改動前的 Python `open("a")` 也一樣,不是這次引入的。
- 我用樣式搜過整份改動的信箱與常見密鑰格式,沒有命中。沒有新的下載來源。

③ 一步就能繞過的守衛:已看,無新的洞。
- 在 macOS、git 2.54 上實驗:`rebase -x` 的執行環境沒有 `GIT_REFLOG_ACTION`,裡面跳過檢查的提交照樣記到帳。
- `core.logAllRefUpdates=false` 而操作紀錄已經存在時,git 仍會繼續寫,所以不會停在舊條目而漏記。
- `/bin/bash` 3.2 在 `set -u` 下對空陣列取切片不會出錯,沒有程式檔的跳過不會因此無聲中止。
- 中斷檢查時記號會保留。環境裡殘留 `GIT_REFLOG_ACTION` 會漏記,計劃的〈已知限制〉已寫明。
- `pre-push` 只改了訊息文字,判定流程沒動。

新測試用清單形式開子程序。唯一的 `bash -c` 內容取自本 repo 的 `post-commit` 函式,參數另外傳,沒有外來字串拼接。

**固定席筆記**

以下依附加段的摘錄與本次改動判斷,沒有逐篇讀全文。

| 節點 | 會不會破壞它宣稱的行為或合約 |
|---|---|
| Issues/code-loop守衛main-direct盲區 | 不會。`pre-push` 只改找不到 3.14 時的那句話。 |
| Systems/測試執行器 | 不會。只改判紅訊息與註解,上限仍是 0,判紅條件沒動。 |
| Systems/reversibility-governance-ledger(RISK) | 帳仍只在尾端附加,新增 `reason` 欄,舊行照常讀。記帳行為的改變已寫回該篇。 |
| Systems/測試假綠形態(INVARIANT) | 不會。新測試在被測路徑前有「★前置★」斷言。我沒有自己做還原翻紅。 |
| Systems/lumos-cli-read(INVARIANT) | 不會。`search` 的過濾沒動,`scripts/lumos` 只改 `cmd_gov` 的說明欄。 |
| Systems/bound-tests-gate(INVARIANT) | 不會。`code-loop check` 與合約測試閘沒動。 |
| Systems/pitfalls-code-loop、loop-convergence-recording(RISK) | 不會。兩者牽連的程式只有 `cmd_gov` 那一行和 `post-commit`,沒碰收斂或分級邏輯。 |
| 只列名的其餘節點(guard-kill、design-loop、提交檢查併跑、每支檔有家、anchor-integrity、slim 系列、各計劃等) | 我沒逐篇讀。從改動面看,資安上沒有影響:提交閘的擋與放行條件沒變,只多了寫記號和清記號;安裝腳本只改註解。「提交檢查併跑」新增的 RULE 與程式一致,放行出口只剩 `_lumos_pass`。 |

**沒做的部分**
- 沒有跑 repo 的任何測試。
- 實驗只在 macOS 上做,Linux 沒驗。
- git 觸發的掛鉤實驗用的是 PATH 上的 bash,3.2 只單獨驗了空陣列切片。
- `spec-decisions` 那兩個 JSON 只讀了情境、現況、替代做法欄。

讀過的改動包:`/Users/enzo/orca/workspaces/lumos-toolchain/two-small-fixes/governance/review-reports/code-跳過說實話/r1-snapshot.patch`。實驗資料夾已照指定指令刪除。
