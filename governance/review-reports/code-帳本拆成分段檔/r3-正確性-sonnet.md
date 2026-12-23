severity: minor

上一輪的主要問題在我實跑的情境裡都修好了,沒有找到會讓該擋的閘放行的新洞。以下三條都是小問題,不擋。

## 發現

### F1 竄改明細遇到帶控制字元的路徑,還原指令漏掉舊帳檔
severity: minor
blocking: 否

- **位置:** `scripts/lumos:2675` 的 `_ledger_tamper_lines`
- **輸入:** 同一段範圍裡 `docs/.canary-log.jsonl` 被改,又有一個檔名含換行的分段不見。
- **結果:** 指令退回 `git checkout <起點> -- docs/.ledger`,這個資料夾不含舊帳檔。照貼之後舊帳仍是被改的版本,指令本身沒有提示還漏了哪個檔。
- **備註:** 超過 20 處時退回整個資料夾、同樣漏舊帳,是修前就有的行為,與這次修補無關。
- **歸因:** 有證據的修復回歸。

引句:「one = len(back) <= 20 and all(_out_clean(p, len(p) + 1) == p for p in back)」

依據: repro: 分別載入 cc2060a93 與 fed0133f9 的 `scripts/lumos`,呼叫 `_ledger_tamper_lines("a"*40, [("changed","docs/.canary-log.jsonl",…), ("gone","docs/.ledger/canary/x\n/20260101T000000000000Z-aaaaaaaa.jsonl",…)])[-1]`

```
== before
"    git checkout aaaaaaaaaaaa -- docs/.canary-log.jsonl 'docs/.ledger/canary/x\n/20260101T000000000000Z-aaaaaaaa.jsonl'"
== after
'    git checkout aaaaaaaaaaaa -- docs/.ledger'
```

### F2 沒啟用分段的專案,治理帳唯讀時的行為跟修前不同
severity: minor
blocking: 否

- **位置:** `scripts/lumos:98149` 一帶與 `:114110`
- **輸入:** 沒啟用分段的專案,`chmod 444 docs/.governance-log.jsonl` 後跑 `lumos code-loop skip --note n`。
- **結果:** 修前回 0、印「已留痕」並寫本機記號;修後回 2、擋下。
- **判讀:** 新行為是往擋下的方向,訊息講得出原因。但派工詞把「沒啟用分段的專案行為跟修前一樣(含治理帳唯讀)」列為要維持,兩者對不上。編排者要確認這是有意的;是有意的,就把那條「要維持」改掉。
- **歸因:** 有證據的修復回歸(指行為改變;改變本身合理)。

引句:「except (OSError, UnicodeEncodeError) as e:   # 同 _codeloop_gov_append:不能編碼的字串也不丟堆疊」

依據: repro: 上述步驟分別用兩版跑

```
before: rc=0 ⏭ code-loop skipped:刻意跳過審查,已留痕   (governance/code-loop/main.json 有寫)
after : rc=2 寫 …/docs/.governance-log.jsonl 失敗(PermissionError)
        擋下:治理帳寫不進去,這次沒有留痕
```

### F3 寫入順序對調後,本機記號寫不進去時治理帳已經記了「通過/跳過」
severity: minor
blocking: 否

- **位置:** `scripts/lumos:114110` 一帶
- **輸入:** `chmod 555 governance/code-loop` 後跑 `code-loop skip --note n`。
- **結果:** 指令噴 `PermissionError` 堆疊而失敗,但 `docs/.governance-log.jsonl` 已多一筆。修前同樣噴堆疊,治理帳沒有那一筆。
- **影響:** 依這一行的註解,線上檢查只看治理帳,所以使用者看到失敗、線上卻算有留痕(線上那段我沒實跑)。`pass` 要先過判定才會寫到這裡,所以不是繞過審查。
- **歸因:** 有證據的修復回歸。

引句:「if not _codeloop_gov_log(repo_root, branch, status, note or "", head_sha, ts, loop=node, anchor_tier=anchor):      # 先寫治理帳:線上檢查只看它」

依據: repro: 上述步驟分別用兩版跑

```
after : PermissionError: … governance/code-loop/main.json ;wc -l docs/.governance-log.jsonl → 1
before: PermissionError: … governance/code-loop/main.json ;docs/ 不存在任何治理紀錄
```

## 三問

### ① 原問題的修復有什麼行為證據
把新版測試 `t_lsplit_second_look` 配上修前的 `scripts/lumos` 跑(第一條斷言失敗後的 `unlink` 改成容許缺檔,讓後面跑得到):8 條紅、4 條綠(對照組與現場還原)。同一支配修後版本 12 條全綠。`t_lsplit_damaged_told` 修後 13 條全綠。

另外用臨時 repo 對兩版各跑一次:

| 情境 | 修前 | 修後 |
|---|---|---|
| 子資料夾只有散落帳檔 | 讀到散落那本 | 讀 repo 根那本 |
| 子專案沒有這本帳 | 印出根專案的帳 | 講沒有 |
| 子專案自己有帳 | 讀自己的 | 讀自己的 |
| 獨立知識庫(repo 根就是知識庫) | 讀 `root/docs` | 同修前 |
| 啟用過、舊帳在索引但磁碟沒有:`cat` / `check` / `skip` | 回 0、放行 | 回 2 / 1 / 2 |
| `git rm` 刻意刪舊帳 | 照讀分段 | 照讀分段 |
| 沒啟用、舊帳被刪;沒有 `docs/` | 回 0 | 回 0 |
| 啟用過、治理分段資料夾唯讀 | 回 0、說已留痕 | 回 2、沒有本機記號 |

- **部分簽出照訊息做:** 錐形模式第一步就讀得到;第二步對單一檔會報 `fatal`,但此時已不需要。非錐形模式兩步做完讀得到。
- **圖譜裡的重跑指令:** 照改寫後的寫法實跑,治理帳、審查帳、逃逸帳三條都印得出數字;`recount.py` 也正常。
- **與這次修補無關:** 獨立知識庫的寫帳端用 `vault.parent`(在 repo 外),讀帳端用 `root/docs`。這是讀程式推得,沒實跑。

### ② 正常、錯誤與相鄰路徑是否仍成立
- **索引查詢:** 多帶的 `../舊帳檔名` 不會混進分段清單,`_index_names` 與 `enabled` 都用 `帳名/` 前綴過濾。
- **`_codeloop_gov_log` 回傳值:** 呼叫端只有一處。沒有 `docs/` 仍回成功。
- **`_gov_ledger_append_at`:** 現在會建資料夾;建不出來時落到 `OSError`,回分段資料夾。
- **相鄰路徑的差異:** 就是 F1、F2、F3。
- **推送前掛鉤:** 這次修補沒改 `scripts/hooks`。

### ③ 新發現的案例在修前、修後的結果
見各條的兩版輸出。三條都不會造成少讀或錯排紀錄。

## 角色鏡頭
- **be-api-compat:** 拿「子資料夾只有散落帳檔」走一遍,`ledger cat` 輸出改變,是有意的修正(改成跟寫帳端同一本)。帳的欄位與格式沒動。
- **be-authz:** 這次沒有端點或權限判斷的改動。`ledger cat` 換了找帳位置後,仍先過 `_drift_ledger_path_err` 的捷徑守衛(讀程式確認)。

## 證據包
- **誤報:** Edaae277e8a39, E05fddc2c61f9, Ea82aa1378f46, E6b073f7a56f1, E1b1fdf6e77fd, Eece6243cdac4, Eb4910f994713, E0e8d5222024a, Ead7118b03285。理由:逐行看過,分別是開完立刻關、只是說明文字或函式定義、把檔案代號交給呼叫端關、有 `with` 包住、程序即將結束的 `devnull`。
- **Efd5da2dd1c6e、E876b46d7022a:** 同意表態「不適用」。沒有非同步程式,外呼只有本機 git 與子程序。

## 固定席筆記
| 節點 | 會不會破壞 |
|---|---|
| `Issues/code-loop守衛main-direct盲區` | 不會,掛鉤沒改 |
| `Systems/autonomous-iteration-loop` | 不會,修補只動 `recount.py` 的註解與變數名 |
| `Systems/bound-tests-gate` | 不會,帳壞仍在跑合約測試之前回 1 |
| `Systems/lumos-cli-read` | 不會,沒動 `search` |
| `Systems/guard-kill` | 不會,沒動離開碼與 JSON 輸出 |
| `Systems/cross-family-audit` | 不會,修補沒碰它牽連的檔 |
| `Systems/測試假綠形態` | 不違反,新測試有對照組,修前版本確實翻紅 |
| `Systems/pitfalls-code-loop` | 不會,分級判定沒改;記通過的寫入順序改變見 F3 |

**殘留問答:** 沒有新增。`governance/residual-index.json` 在這段範圍沒有變動,治理帳新增的 7 行裡沒有 `residual-ask`。所以沒有換編號、改字重問或第二代理需要核對的對象。

臨時目錄已刪掉我自己那一層。

模型 ID:`claude-sonnet-5-6`
