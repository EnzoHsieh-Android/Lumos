severity: minor

沒有找到會讓閘誤放行、或少讀、錯排紀錄的 blocker 或 major。三條都是 minor。

## 發現

### F1　印出「把這一行加到某檔尾端」時,那個檔和它的資料夾可能都不存在
severity: minor
blocking: 否
位置:`scripts/lumos:2597`(`_gov_ledger_append_at`)、`:2466`(`target`),呼叫端在 `:103013`
引句:「create=False:要開新檔時只算路徑、不建檔。」

- **輸入**:剛啟用分段帳、`docs/.ledger/governance/` 還沒建立的專案,走到「計劃寫進去了、治理帳沒記到」的補記提示。
- **結果**:提示叫人把一行事件原樣加到 `docs/.ledger/governance/<新檔名>.jsonl` 尾端。這時資料夾不存在,用 `>>` 追加會得到 `No such file or directory`,要自己先 `mkdir`。
- **新測試沒涵蓋**:S25 只斷言「不建檔」(`scripts/test_lumos.py:234858`),沒斷言印出來的路徑寫得進去。
- **歸因:有證據的修復回歸**(修前會順手建好資料夾和空檔)。

依據: repro: 新建 repo → `lumos ledger enable` → 提交 → 匯入 `scripts/lumos`,呼叫 `_gov_ledger_append_at(<repo>)`,修前與修後各跑一次
```
== before
docs/.ledger/governance/20261223T130723510233Z-2ba0ce95.jsonl parent exists: True file exists: True
== after
docs/.ledger/governance/20261223T130727883514Z-987ee37b.jsonl parent exists: False file exists: False
```

### F2　整個 `docs/.ledger` 不見,加上 git 問不出來時,帳本閘仍然放行
severity: minor
blocking: 否
位置:`scripts/lumos:2540`
引句:「if book._index_names() is None and os.path.lexists(book.base):」

- **問題**:「問不到 git 就擋」只在資料夾還在時成立。整個資料夾被部分簽出拿掉,正是這次修補要抓的情境,這時 `lexists` 是假,只讀舊帳就往下走。舊帳裡的說明行(`_has_mark()`)看得出啟用過,但這裡沒用。
- **需要兩個故障同時發生**,所以只列 minor。修法是條件再加 `or book._has_mark()`。
- **歸因:有證據的原有漏查**(修前、修後都放行)。

依據: repro: 啟用並提交一個治理分段 → 把 `docs/.ledger` 移走 → PATH 前面放一個遇到 `ls-files` 就 `exit 128` 的假 git → `lumos code-loop check --repo <repo>`
```
== normal git (after)
擋下:紀錄檔讀不完整,現在判過不過會判錯
rc=1
== ls-files fails (after)
✅ code-loop check: OK——可以推(分支 main,版本 cc7cc2d9,tier=unknown):…
rc=0
== ls-files fails (before 60dbe1b59)
✅ code-loop check: OK——可以推(分支 main,版本 cc7cc2d9,tier=unknown):…
rc=0
```

### F3　治理帳寫不進去時,`code-loop skip` 仍印「已留痕」並回 0
severity: minor
blocking: 否
位置:`scripts/lumos:114093`、`:98110`(`_codeloop_gov_log`)
引句:「# skip 也問:治理帳寫不進去卻說」

- **問題**:修補的註解說要擋「寫不進去卻說已留痕」,實際只檢查讀得讀不得。磁碟唯讀時檢查會過,`_codeloop_gov_log` 寫入失敗後直接 `return`,呼叫端照樣印成功。
- **後果**:開不了新分段時只多一行「分段帳有問題」警告,帳裡 0 筆。之後的檢查找不到這筆,方向是擋下而不是放行,所以列 minor。`pass` 走同一支寫入函式,我只實跑了 `skip`。
- **歸因:有證據的原有漏查**(修前、修後輸出相同)。

依據: repro: `chmod 555 docs/.ledger/governance; chmod 444 docs/.ledger/governance/*.jsonl; lumos code-loop skip --note "…"`,之後用 `grep -c` 找該 note
```
== after
⚠ 分段帳有問題:[Errno 13] Permission denied: '…/docs/.ledger/governance/20261223T130307431213Z-2fd1c034.jsonl'
⏭ code-loop skipped:刻意跳過審查,已留痕(分支 main,版本 cc7cc2d9)——…
rc=0
(grep 該 note:0 筆;before 版相同)
```

## 三個核對問題

**① 原問題的修復有什麼行為證據?**
- `-k t_lsplit` 在修後版是 236 passed、0 failed。其中 `t_lsplit_bookkeeping` 82.7 秒,離 180 秒超時上限的餘裕只剩 2 倍。
- `docs/.ledger` 用部分簽出拿掉後:`ledger cat` 回 2、`code-loop check` 回 1、`code-loop skip` 回 2、`spec-gate --push-check` 回 1,都點名缺的分段,沒有堆疊。
- `tail()` 用隨機舊帳與分段對照整本讀取,572 組 0 筆不符(含空檔、CRLF、沒有結尾換行)。
- `ledger cat` 接 `head` 沒有堆疊;在子資料夾裡跑讀得到。
- 只忽略審查帳時,啟用會跳過那一本,重跑不重複做。

**② 正常、錯誤與相鄰路徑是否仍成立?**
- 帳缺一塊時,我另外跑了 `home check`、`note-shape`、`drift check`、`doctor --ci`、`lint-new`、`bound-tests`、`impact` 等推送相關指令,沒有堆疊。這些指令回 0。
- `_cli` 新接的 `_LedgerDamaged` 會回 2,而掛鉤只把 1 當擋下。我實跑的指令裡沒有因此從擋變放的。
- 除上面三條外,沒發現問題。
- 沒有另外量 5,000 個分段的效能,也沒做兩分支互併實驗。
- 沒有做改壞守衛看測試會不會紅的實驗。

**③ 新發現在修前、修後的結果**:見各條。F1 是修復回歸,F2、F3 是原有漏查。

## 固定席筆記逐條

| 節點 | 判定 |
|---|---|
| `code-loop守衛main-direct盲區` | 不影響。掛鉤只多轉印 `git checkout` 那一行,範圍判定沒動。 |
| `autonomous-iteration-loop` | 不影響。`merged()` 改成丟例外後,週回放接住並記進 `errors`,收尾腳本把錯誤導到 `.err` 並記「算不出來」。 |
| `bound-tests-gate` | 合約不破。帳壞時 `check` 在跑合約測試之前就以 `blocked`、回 1 擋下。 |
| `lumos-cli-read` | 不影響。`search` 的濾網沒動。 |
| `guard-kill` | 兩條合約不破。修補沒動離開碼排序與 JSON 輸出。 |
| `測試假綠形態` | 沒看到違反的證據;我沒有逐支做還原翻紅。 |
| `cross-family-audit` | 不影響。相關腳本只是改由 `lumos ledger cat` 讀帳。 |
| `pitfalls-code-loop` | 行為有變:帳壞時 `skip` 這條逃生路也會擋。註解寫明是刻意的,不算破壞。 |

超出上限只列名的節點依派工詞不逐條答。

**新增殘留**:`governance/residual-index.json` 沒有改動。`docs/.governance-log.jsonl` 新增的 7 列與新增分段裡沒有 `residual-ask` 列,所以沒有殘留問答要答。

## 證據包逐筆

- `誤報: E157dd80152ab 理由:RUF100 只是多寫了一個抑制註記,不影響行為。`
- `誤報: E8c6f6c8e500f 理由:E741 是變數命名風格,那一行不是這次改的。`
- `誤報: Ee3b116087163, Eb9665e9afe00, E0956277f678b, E7141884d4484, E07ecb5ac4af3, Ed2e418311b1c, E45d12558b40a, E9c7f804b9198, Ec4472fa7e49f 理由:逐行看過,代號都有關閉、是說明文字或函式定義,或由 with 接手;2828 行的空裝置代號在程序結束前才開,不需另關。`
- `Efd5da2dd1c6e`(事件迴圈):不適用,這次沒有非同步程式。
- `E876b46d7022a`(外呼):新增的外部呼叫只有本機 git 與讀帳子程序,兩者都有逾時;失敗時的行為見 F2。

我的臨時目錄已刪除,沒有留下背景程序。

模型 ID:claude-sonnet-5-6
