severity: minor

程式行為跟 S1–S8 對得上,沒有找到會做錯的地方。問題都在文件:有幾處說得比實際寬,一項計劃範圍沒做完。

### F1 README 與手冊漏講「被別道檢查擋下後跳過,也記不到」
severity: minor
blocking: 否
引句:「not recorded: a commit that skipped without ever being blocked and that has notes or no code, and any skipped push」
依據: repro: 拋棄式 repo 裝這兩支掛鉤,暫存 `f.py` 加一篇日期帶引號的筆記,先 `git commit`(被擋),再 `git commit --no-verify`
```
擋下:有筆記的日期欄位被加上了引號(例如 created: "2026-08-21")。
bytes in log:        0
```
1. 中文 README 寫「沒被擋過、一開始就跳過,而且提交帶筆記或沒有程式的,記不到」,英文版意思相同。讀的人會推論「被擋過再跳過就有記」。
2. 實際只有「找不到 3.14」和「改了程式沒動圖譜」兩道會留記號。被格式檢查、每支檔有家、筆記形狀、日期污染擋下後跳過,只要提交帶筆記就不記。這是上面重現的情形,也是計劃〈已知限制〉第 2 點。
3. 合併收尾沒被擋過就跳過,也記不到。兩份 README 都沒提,手冊 08 有提(「以及沒被擋過就直接跳過、而且帶筆記、沒程式或是合併收尾的提交」)。
4. 手冊 08 只分「被這兩道擋下」與「沒被擋過」,被別道擋下的落在哪邊看不出來。
5. `README.en.md:598` 還寫著 `a post-commit hook records every skip`,沒改到,跟同一份檔第 60 行自相矛盾。中文 README 沒有對應這句。file: `README.en.md:598`

⚠ 第 1、2 點算不算「照文件做會做錯」而要升級,交編排者判。我判 minor,因為它不會讓人被擋,也不會弄壞資料。

### F2 計劃說要寫進帳本筆記的已知限制沒寫,另三條限制哪裡都沒寫到使用端文件
severity: minor
blocking: 否
引句:「已知限制寫進 `skills/lumos-project-notes/commands/08-自動跑的.md`、README 那段節錄旁」
依據: file: `docs/lumos-toolchain-knowledge/Systems/reversibility-governance-ledger.md:145`
1. 範圍第 7 項同一句還點名 [[Systems/reversibility-governance-ledger]]。
2. 這次對那篇的改動只有 `updated` 日期、三條改寫的 WHY、三條新 WHY。〈已知限制〉節(第 145 行起)一字未增。
3. 計劃的三條限制在手冊 08、兩份 README、Systems 筆記都搜不到:設了 `GIT_REFLOG_ACTION` 就不記;原因可能過期;被沒說會記的那幾道擋下後跳過。
4. 三個月後接手的人只讀 Systems 筆記,會以為跳過帳沒有這些缺口。

### F3 手冊教的變基收尾會多出一個只含帳檔、標題跟原提交一樣的提交
severity: minor
blocking: 否
引句:「變基途中跳過提交,帳檔進版控的專案要先 `git add` 帳檔再 `git rebase --continue`」
依據: repro: 變基撞衝突,解完後 `git commit`(被擋),`git commit --no-verify -m r`,接著照手冊 `git add docs/.bypass-log.jsonl && git rebase --continue`(git 2.54)
```
== add log + continue
[detached HEAD 7d5b1bd] bchg
 1 file changed, 1 insertion(+)
Successfully rebased and updated refs/heads/b.
7d5b1bd bchg
 docs/.bypass-log.jsonl | 1 +
0779b93 r
 f.py | 2 +-
```
1. 照做能走完,但歷史裡多一個掛著原提交標題 `bchg`、內容只有一行帳的提交。
2. 手冊沒提這件事。補一句「會多出一個只有帳檔的提交,要併掉就自己併」即可。
3. 同一次實驗裡,不先 `git add` 直接 `--continue` 會停下,印的是 `You must edit all merge conflicts…`,沒提帳檔。這點跟計劃描述一致。

## 逐項對照結果

**條款與範圍**
- S1–S8 在程式裡都有對應行為。
- 範圍 1–6 做到了,沒看到多做。
- 範圍 7 少做的部分見 F2。
- 範圍 7 仍列著要改 [[Systems/native-windows-support]] 的已知限制,實際刻意沒改(派工詞已知),計劃那句沒跟著改。
- 「放行出口只走 `_lumos_pass`」:讀程式確認,提交前掛鉤只剩進不了 repo 目錄那一處直接 `exit 0`。

**實跑操作紀錄**
| 操作 | 跑提交前檢查 | 操作紀錄開頭 |
|---|---|---|
| `cherry-pick --continue` | 有 | `commit (cherry-pick)` |
| `revert --continue` | 有 | `commit:` |
| `merge --continue` | 有 | `commit (merge)` |
| `rebase --continue` | 沒有 | `rebase (continue)` |

跟 S3 的判法一致。

**讀帳端**
- `lumos gov` 與 `gov --stats` 餵三種紀錄(合併收尾沒有檔數欄、檔數 0、沒有 `reason` 的舊帳),3 筆都讀到,原因顯示在前,`--stats` 的 L2 算 3 筆。
- `scripts/lumos` 裡讀跳過帳的只有 `cmd_gov`。`reason` 在型別表裡已是字串。
- 沒有別的程式拿檔數欄做統計,也沒有程式在算「跳過率」。掛鉤訊息裡的「跳過率」只是時間軸列表,這是舊有措辭。

**舊說法搜尋**
- 找 Python 那段的份數(七份、三支掛鉤)在掛鉤、安裝腳本與相關 Systems 筆記都改到了。
- 除 F1 第 5 點外,沒看到別處仍教人調高跳過上限,或仍說提交後掛鉤要用 Python 寫帳。
- `slim/` 的掛鉤與 README 仍寫「跳得過,躲不掉帳」。`slim/FROZEN.md` 寫明已凍結、沒有人會拿到,不列發現。

**筆記欄位**:抽查的 `[test:]` 名稱都存在,「設計審第一輪正確性席 F1」「架構對齊席 F1」的席報告都在。

## 固定席筆記

| 筆記 | 會不會破壞它宣稱的行為或合約 |
|---|---|
| code-loop守衛main-direct盲區 | 不會。推送掛鉤只改了一句訊息的參數與註解,守衛判定沒動。 |
| 測試執行器 | 不會。判紅條件與上限值沒動,只換了訊息;切片彙總仍走同一個判法。 |
| reversibility-governance-ledger | 追加格式、去重鍵、★RISK★ 範圍不受影響。缺的限制記載見 F2。 |
| 測試假綠形態 | 合約講修 bug 的翻紅釘要有前置斷言。這次沒改它綁的那幾支測試;作者的改壞實驗我沒重做。 |
| lumos-cli-read | 不會。搜尋合約沒碰到;`cmd_gov` 只改說明欄組法。 |
| bound-tests-gate | 不會。合約測試閘的判定沒動,新增的 WHY 跟掛鉤行為一致。 |
| pitfalls-code-loop、loop-convergence-recording | 不會。分級、收斂記帳都沒改。 |
| 其餘只列名的節點 | 改動面是兩支掛鉤的記號與寫帳、一句推送訊息、`gov` 說明欄、測試訊息和註解。沒看到哪一篇的行為依賴被改掉的部分;這一組我沒有逐篇打開讀。 |

沒有跑任何測試子集。我的實驗資料夾已刪。repo 裡沒有改任何檔;`git status` 只有原本就未追蹤的卷證資料夾。
