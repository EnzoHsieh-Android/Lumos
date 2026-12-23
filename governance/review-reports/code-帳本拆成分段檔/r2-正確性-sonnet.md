severity: minor

## 發現

### F1 修補讓 `recount.py` 多了兩條新告警,推送會被新增告警閘擋下
severity: minor
blocking: 否
引句:「from autonomous_loop.run_ledger import merged  # noqa: E402  要先加路徑」
依據: E157dd80152ab

- **位置**:`governance/eval/seat-coverage/recount.py:13`(RUF100,多餘的 `noqa`)和 `:28`(E741,變數名 `l`,依據另見 E8c6f6c8e500f)。
- **失敗情境**:在目前版本跑 `lumos code-loop check --diff d5410f43f..HEAD --keep-going`,最後一行是 `LUMOS-BLOCKS: dispositions,lint_new,review`。其中 `lint_new` 就是這兩條。`dispositions` 和 `review` 是收尾流程還沒走完,屬正常。
- **派工詞的落差**:派工詞寫「機械已查新增告警,狀態乾淨」,這跟實跑結果不符。推送前要修掉,或用 `lint-waive` 放行。
- **歸因**:有證據的修復回歸。
  - 修後:`python3.14 scripts/lumos lint-new --diff d5410f43f..HEAD` 印「擋下…帶進了新的問題(2 條新增告警)」,兩條都在 `recount.py`。
  - 修前:在 `60dbe1b59` 跑 `lint-new --diff 5f18e8d57..HEAD`(起點是兩者的分岔點),`recount.py` 沒有任何告警。

### F2 「把這一行加到尾端」現在可能指向一個資料夾還不存在的檔
severity: minor
blocking: 否
引句:「return f"docs/{book.target(create=False).relative_to(book.docs).as_posix()}"」
依據: repro: 在臨時目錄 `git init` 後跑 `lumos ledger enable`,再呼叫 `_gov_ledger_append_at(".")`,然後照印出的位置用 `>>` 追加

```
修後: at= docs/.ledger/governance/20261223T133040326011Z-f7ed90e3.jsonl parent exists: False
      對同一資料夾下的檔做 echo x >> … → no such file or directory
修前: old at= docs/.ledger/governance/20261223T133106699617Z-854191ff.jsonl exists: True
```

- **失敗情境**:剛啟用分段、`docs/.ledger/governance/` 還沒有任何分段時,情境規則的補記失敗訊息(`_situation_rule_miss_text`)叫人把事件行加到這個路徑。照做用 `>>` 追加會失敗,因為上層資料夾不存在。
- **影響範圍**:只有這條少見的救援路徑。本 repo 已經有治理分段,不受影響。
- **測試缺口**:`t_lsplit_*` 只檢查回傳字串的前綴,抓不到這件事。
- **修法方向**:訊息裡附上 `mkdir -p`,或只建資料夾、不建檔。
- **歸因**:有證據的修復回歸。修前 `target()` 會先建資料夾和空檔。

## 核對三問

**① 原問題的修復效果有什麼行為證據?**
- `-k t_lsplit` 在目前版本跑出 236 passed、0 failed。
- 把一個有追蹤的治理分段從磁碟刪掉:`loop status`、`loop list`、`ledger cat governance` 都回 2,訊息點名缺的檔和救法,沒有堆疊。
- 把 `FORMAT` 改成 2:`spec-gate --push-check` 和 `code-loop check` 都回 1。掛鉤只認 1 當擋下,所以會擋住。
- 這些案例我沒有逐一在修前版本重跑對照。

**② 修補處的正常、錯誤與相鄰路徑是否仍成立?**
- 除上面兩條外,我追過的路徑沒找到問題:
  - `tail()` 改成只讀尾端幾個分段後,回傳位移的分支成立。
  - `open()` 改成先讀分段再開舊帳,分段讀不動時不會留下沒關的檔。
  - `merged()` 改成丟例外後,`replay_weekly` 有接住;`autonomous-loop.sh` 會走「算不出來」那一支。
  - 推送掛鉤新加的樣式對得上 `_ledger_tamper_lines` 印的 `git checkout` 行。
  - 舊名 `_ledger_append_verified` 沒有殘留呼叫。
- 帳壞時 `doctor --ci` 仍回 0,只印警告。這不在本次宣稱要擋的入口裡,我也沒比對修前,不列發現。
- 沒做的事:全套測試、`test_autonomous_loop`、掛鉤端到端、部分簽出的親自重現。

**③ 新發現的案例在修前、修後各是什麼結果?** 見 F1、F2,兩條都是修前正常、修後出問題。

## 證據包逐條
- **E157dd80152ab、E8c6f6c8e500f**:屬實,見 F1。
- 誤報: Ee3b116087163, Eb9665e9afe00, E0956277f678b, E7141884d4484, E07ecb5ac4af3, Ed2e418311b1c, E45d12558b40a, E9c7f804b9198, Ec4472fa7e49f 理由:檔案代號不是當場關閉、由 `with` 管理,就是交給呼叫端的 `_LedgerChain` 關;`dup2` 那處是 Python 官方處理斷管的寫法,程序隨即結束。
- **Efd5da2dd1c6e、E876b46d7022a**(事件迴圈、外呼):同意「不適用」,這次只有本機 git 和子程序呼叫,帶逾時。

## 角色卡
- **be-api-compat**:`ledger cat` 的輸出內容沒變。`merged()` 在帳讀不到時由回空清單改成丟 `RuntimeError`。`cd_fix.py`、`ledger_analysis.py` 這兩支評估腳本會直接噴錯,我認為比默默當成零筆合理。
- **be-authz**:沒有端點。`ledger cat` 新增了舊帳是捷徑或有硬連結就拒讀的檢查,只會更嚴。

## 圖譜固定席
| 節點 | 這份改動會不會破壞 |
|---|---|
| `code-loop守衛main-direct盲區` | 不會。掛鉤只多一個轉印樣式,推送範圍和分支判定沒動。 |
| `autonomous-iteration-loop` | 不會。讀帳失敗改成明講,主流程照舊不擋。 |
| `bound-tests-gate` | 合約判定沒改。`check` 在帳壞時提早回 1,屬於擋下,不會放行。 |
| `lumos-cli-read` | 不會。搜尋濾網沒動。 |
| `guard-kill` | 不會。離開碼優先序和 `--json` 純淨度沒改;kill 帳寫不進去仍被原有的 `OSError` 分支接住。 |
| `測試假綠形態` | 本次沒看到違反。我沒有逐支做還原翻紅驗證。 |
| `cross-family-audit` | 不會。`cd_fix`、`ledger_analysis` 只換讀帳入口。 |
| `pitfalls-code-loop` | 不會。分級邏輯沒動。 |

其餘超出上限只列名的節點依派工詞不逐篇答。

**新增殘留**:沒有。`governance/residual-index.json` 在這個範圍沒有差異,治理帳的新增列裡沒有 `residual-ask`。所以沒有換編號重問、也沒有第二代理要核對。

我的臨時目錄 `/tmp/lumos-seat-work/code-帳本拆成分段檔/正確性-sonnet` 已刪除,沒有改動原 repo。

模型 ID:`claude-sonnet-5-6`
