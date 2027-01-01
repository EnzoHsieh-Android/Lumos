severity: minor

上一輪的兩條重大發現(查計劃日期的 git 失敗就放行、名字相近的分支被誤擋),同一個案例修前壞、修後好。這次沒找到重大問題,只有兩條小的,都是修前就有。

### F1 計劃日期的判斷有一種少見情況會算早
severity: minor
blocking: 否
file: `scripts/lumos`
引句:「known = _plan_first_day(rr, prel, at, "note")」
依據: file: `scripts/lumos:17181`

歸因:原有漏查。修前與修後結果相同。

(這一段刪節過:講的是一個還沒修的缺口怎麼發生,原文暫存本機,指紋見 r12-原文指紋.md。Oreo 代裁,待主人複核。)

### F2 時限在某支 git 跑到一半時用完,訊息講成讀取失敗、歷史沒取完整
severity: minor
blocking: 否
file: `scripts/lumos:99182`
引句:「raise _ChoiceGitLate("git " + " ".join(str(a) for a in args)[:120])」
依據: file: `scripts/lumos:99184`

歸因:原有漏查(修前走同一條訊息)。這次新增的「時限用完」說法沒有涵蓋到它。

- 輸入:呼叫 `_lens_git_dl` 時還剩一點時間,git 跑到一半逾時。
- 走到哪:重試用同一個剩餘秒數,第二次也逾時,丟的是 `_ChoiceGitLost`,不是 `_ChoiceGitLate`。
- 壞在哪:使用者看到「重跑這個工作」和「歷史沒取完整,git fetch --refetch」,看不到該做的「拆成幾個合併請求」。擋的結果是對的。
- 既有考題沒蓋到:`_ckg_time_up` 只模擬兩支 git 之間時間用完(直接回 -1)。

重現:開著 `_GIT_STRICT`,呼叫 `_lens_git_dl(repo,'log','-1','--format=%H',deadline=time.monotonic()+0.0005)`。

```
D raised _ChoiceGitLost git log -1 --format=%H(跑不起來或逾時)
D msg: git 讀取失敗(重試過一次):git log -1 --format=%H(跑不起來或逾時)
        → 重跑這個工作;連續兩次都這樣就把這句回報給 Lumos;重跑還是這樣,就是歷史沒取完整:在有完整歷史的地方查,或 git fetch --refetch 補齊
```

## 上一輪各組的修前、修後對照

做法:把 `test_lumos` 當模組載入,`GRAPHCTL` 分別指向修前主程式複本與現在的 `scripts/lumos`,再呼叫考題或它的輔助函式。沒有跑 `-k` 或整套測試。

| 案例 | 修前 | 修後 | 判定 |
|---|---|---|---|
| 查計劃日期的 `git log --diff-filter=AR` 一直失敗 | 離開碼 0,訊息「早於生效日」 | 離開碼 1,訊息「讀取失敗」 | 已修復 |
| 同一專案,git 正常 | 1,「沒有有效處置」 | 1,「沒有有效處置」 | 正常路徑仍成立 |
| 遠端多了 `master/1.x`,沒有 `master` | 原本 0,多了之後 1「讀取失敗」 | 前後都是 0 | 已修復 |
| `t_choice_ci_git_unwired_blocks`(有一支 git 沒接保護) | 3 過 2 紅,照樣放行 | 3 過 0 紅 | 已修復 |
| 時限在 15 個查詢位置各用完一次(「正在修預設分支設定」布局) | 5 個位置放行 | 15 個全擋,其中 14 個講「時限用完」 | 已修復 |
| 把「分出去之後才加的」改成別的字 | 舊考題要求的兩句指令仍在,會照綠(依 diff 裡的舊 `_ckx_why` 推定) | 新考題紅,印出「沒講」 | 已收掉 |

- **未判定:** `t_choice_ci_plan_date` 在修後是 12 過 2 紅,紅的是「不帶檔案內容、又連不到遠端」那一格。我的環境裡 git 回「filtering not recognized by server, ignoring」,複本裡 10 個 blob 都在,部分複製沒有成立。所以這一格沒驗到,不當成發現。同一支考題的修前版超過 58 秒被我停掉,沒有結果。
- **未判定:** 合併提交裡才加進來的計劃,我沒有另做修前對照。

## 其他查過、沒有發現的
- **攔截:** 從 `cmd_choice_ci` 走得到的函式裡,抓 `BaseException` 的只有 `_lint_wait`,它會原樣往外丟。沒看到 `finally` 裡用 `return` 吃掉例外。掛鉤只在 `_GIT_STRICT` 有東西時動作,指令結束會清掉。
- **掃原始碼的考題:** 別名、`from subprocess import`、模組層級 `if`/`try` 裡定義的函式,現在的程式都沒有會漏掃的寫法。
- **分支名:** 大小寫、斜線、標籤同名,沒找到這次改出來的錯認。
- **本機行為:** `_sc_numstat` 改走 `_lens_git` 後,20 秒上限先到時的字樣理論上會變。目前唯一看這個字樣的呼叫端總時限也是 20 秒,走不到,不列發現。

## 固定席筆記
- **`lumos-cli-lifecycle`(re-inject 合約):** 這次沒動安裝與注入的程式,不影響。
- **`bound-tests-gate`:** 沒動 code-loop 的合約測試閘,不影響。
- **`guard-kill`(離開碼優先序、JSON 輸出):** 沒動 guard kill 路徑,不影響。
- **`lumos-cli-read`(search 預設排除):** 沒動搜尋,不影響。
- **`測試假綠形態`:** 新考題多數有「S3 前提」斷言證明現場成立,沒看到違反。
- **`pitfalls-code-loop`、`測試執行器`、`專案檢查總表`:** 這份修補沒改分級、執行器或總表的行為。
- **只列名的其餘節點:** 沒有逐篇讀,這次改動集中在補查的 git 保護與考題,我沒看到牽到它們的合約。
- **新增殘留:** 沒有新增。diff 裡沒有新的殘留索引或問答列。
- **證據包:** 0 筆,無需回答。

臨時目錄已刪,repo 沒有改動。

最高等級:minor
