severity: major

找到 1 條實際記錯(違反 S6 的字面)、1 條測試缺口、1 條文件精度問題。

### F1 正常(沒跳過)的只改訊息修改,仍被記成跳過
severity: major
blocking: 是
引句:「② 沒有記號,但這次有程式、沒帶圖譜 .md:這種提交過不了 pre-commit,能落地就是跳過了。」
依據: repro: 在拋棄式 repo 把 `core.hooksPath` 指到本分支的 `scripts/hooks`,暫存一支 `a.py`,然後依序執行 `git commit -qm a`(被擋)、`git commit --no-verify -qm a`、`git commit --amend -m a-reworded`(第三步不帶 `--no-verify`)
```
== 3 normal amend message only
記下了:這次 commit 有 1 個程式碼檔沒帶筆記改動,已寫進跳過紀錄(不擋,只留痕)。
rc=0
{... "subject": "a", ... "reason": "改了程式沒動圖譜"}
{... "subject": "a-reworded", "code_file_count": 1, "code_files": ["a.py"]}
```
1. 第三步跑提交前檢查時,暫存區跟 HEAD 沒有差異,走 `[[ -z "$STAGED" ]] && _lumos_pass`,正常放行並清掉記號。
2. 提交後掛鉤的操作紀錄是 `commit (amend)`,沒有記號,於是走規則 ②。它用 `diff-tree HEAD` 看到整筆提交的內容:有 `a.py`、沒有筆記。
3. 結果多記一筆,還印「記下了」。所以引句那句前提不成立:提交前檢查只看相對 HEAD 的差異,提交後掛鉤看的是整筆提交。
4. 這違反 S6「當提交前檢查放行時……那次與之後的正常提交不記」。跳過率會被灌水,訊息也說錯。
5. ⚠ 交編排者:非首個提交的這個行為是舊規則 ② 本來就有的。本次新加的 `--root` 把它擴到第一個提交(以前檔案清單是空的,不記)。第一個提交那一例我是讀程式推的,沒有另外實跑。
6. S6 的「只改訊息」測試抓不到:它先 `reset --hard`,被修改的是只有筆記夾的 base 提交,裡面沒有程式。

### F2 拿掉記號內容驗證,跳過紀錄的測試照樣全綠
severity: major
blocking: 是
引句:「case "$_reason" in "找不到 Python 3.14"|"改了程式沒動圖譜") ;; *) _reason="" ;; esac」
依據: repro: 把 repo 複製到我的實驗夾,`sed` 刪掉 `scripts/hooks/post-commit` 裡這一行,跑 `python3.14 scripts/test_lumos.py -k t_skip_`
```
 scripts/hooks/post-commit | 1 -
230 passed, 0 failed
```
1. 計劃〈用詞〉明寫:空檔、半截、資料夾、別的內容都當沒有記號。
2. 測試只造了「資料夾」這一種(S5),沒有任何一支寫入半截或別的內容的記號檔。
3. 刪掉這行後,記號裡的任何非空內容都算數。例如磁碟滿時留下的半個字串,會讓帶筆記或沒有程式的 `--no-verify` 提交被記一筆,`reason` 是亂碼。當時掛鉤說的是「不保證會留下紀錄」。
4. 另外兩支沒被 `-k t_skip_` 選到的新測試(`t_bypass_log_shell_json`、`t_prepush_no_py314_says_not_recorded`),我讀過,裡面也沒有手寫記號內容。
5. 補法:寫一個內容是半截原因的記號檔,跳過一筆帶筆記的提交,預期 0 筆。

### F3 說明漏掉「被別道檢查擋下後跳過」也不會記
severity: minor
blocking: 否
引句:「以及沒被擋過就直接跳過、而且帶筆記、沒程式或是合併收尾的提交。跳過推送一律不會留下紀錄。」
依據: file: `scripts/hooks/pre-commit:216`
1. 被筆記格式、筆記形狀或每支檔有家擋下時,掛鉤不寫記號。
2. 之後用 `--no-verify` 提交,只要帶筆記或沒有程式,就不會記。這個人是「被擋過」的。
3. `08-自動跑的.md` 寫成只有「沒被擋過」才不記,中英文 README 那句(`without ever being blocked`)也一樣。
4. 計劃〈已知限制〉第二條寫得對,三處說明沒跟上。

### 查過、沒發現問題的地方
- **提交前檢查的出口**:放行的出口都走 `_lumos_pass`。擋下的出口裡,只有兩道說「會記」,兩道都先寫記號、寫成功才說。併跑路徑的 `block` 不寫記號,那幾道的訊息也沒說會記。
- **bash 3.2**:`set -u` 下對空陣列做 `"${src_files[@]:0:10}"` 不會炸(`/bin/bash` 3.2.57 實跑)。
- **工作樹與挑揀、還原、變基**:各工作樹記號分開;相關測試在複本上全過。
- **推送那支**:只改了訊息參數。
- **沒驗到**:磁碟滿時 bash 3.2 的 `printf` 回傳值(試了一次沒拿到輸出);衝突後 `git rebase --continue` 我沒有重跑。

### 固定席筆記逐條

| 筆記 | 會不會破壞它宣稱的行為或合約 |
|---|---|
| `Issues/code-loop守衛main-direct盲區` | 不會。推送掛鉤只改訊息文字,分支判定沒動。 |
| `Systems/測試執行器` | 不會。跳過上限仍是 0,判紅條件沒變,只換訊息。 |
| `Systems/reversibility-governance-ledger` | 帳多一個 `reason` 欄,舊列照讀。F1 的多記會影響這本帳的準確度。 |
| `Systems/測試假綠形態`(還原翻紅要配前置斷言) | 新測試有前置斷言。F2 是少一個輸入案例,不屬這條合約。 |
| `Systems/lumos-cli-read`(search 排除 superseded) | 不會。沒碰搜尋。 |
| `Systems/bound-tests-gate` | 不會。合約測試閘邏輯沒動。 |
| `Systems/pitfalls-code-loop`、`Systems/loop-convergence-recording` | 不會。`scripts/lumos` 只改 `cmd_gov` 裡跳過帳那一列的說明欄。 |
| 只列名的其餘筆記 | 沒逐篇打開。本次程式改動限於三支掛鉤、上述那一列、測試與註解,我沒看到會動到它們合約的路徑。 |

角色鏡頭卡沒有附上,略過。實驗夾已用指定的那一行刪掉;repo 沒有改動,`git status` 只有原本就未追蹤的審查卷證資料夾。
