severity: major

### F1 寫入端的「先確認在取出範圍」沒設前提,完整工作樹和關掉稀疏取出的工作樹會被擋
severity: major
blocking: 是(照字面做,寫證據的指令在沒開稀疏取出的工作樹會失敗)

**哪個輸入**:沒開過稀疏取出,或開過又 `git sparse-checkout disable` 的工作樹,跑凍結快照、記審查帳等寫入指令。

**壞在哪一步**:
- §4 寫「不論有沒有缺檔」都要先確認資料夾在取出範圍裡。
- §1 的兩個短路(沒有規則檔就不開 git;已關掉就沒有東西沒取出)只回答「有沒有沒取出的證據」,§4 沒有引用它們。
- git 在這兩種工作樹的回答是「不在範圍」或直接出錯,接著 `add` 一定失敗。
- §1 規定 git 失敗就算失敗,所以寫入指令被擋下。

關掉稀疏取出正是〈回退〉叫人做的步驟,S1 也把它列為已知狀態。S12、S18 的預期值表只測舊迴圈與目錄模式的稀疏樹,抓不到這一格。

佐證(git 2.54.0,臨時 repo):
```
== never-sparse check-rules
fatal: unable to load existing sparse-checkout patterns     rc=128
fatal: no sparse-checkout to add to                          rc=128
== cone disabled; 規則檔仍在, core.sparsecheckout=false
check-rules newloop/  → 無輸出 rc=0(=不在範圍)
add                   → fatal: no sparse-checkout to add to  rc=128
== nc disabled
check-rules → 只有警告,無輸出 rc=0
add         → fatal: no sparse-checkout to add to  rc=128
```

建議:§4 開頭寫明只有 `core.sparseCheckout` 為真的工作樹才做,並在預期值表加「完整樹」與「關掉後」兩列寫入案例。

引句:「不論有沒有缺檔,都先確認那個迴圈資料夾在取出範圍裡」

### F2 寫入端靠的「現成指令」是 git 2.41 才有的,spec 沒寫版本前提
severity: major
blocking: 是(舊版 git 的稀疏工作樹上,寫證據的指令會全部失敗)

**哪個輸入**:git 早於 2.41 的機器(例如發行版內建的 2.34、2.39)上的稀疏工作樹,跑任何寫證據的指令。

**壞在哪一步**:能回答「這個路徑在不在取出範圍」的現成指令是 `git sparse-checkout check-rules`。舊版沒有這個子指令,§4 第一步就出錯,依 §1 算失敗而擋下。其實同一台機器的 `sparse-checkout add` 是能用的。〈依據來源〉只寫了 git 2.33 的行為,沒有提這個版本下限。

佐證:
- git 2.41.0 的發行說明寫 `"git sparse-checkout" command learns a debugging aid for the sparse rule definitions.`,指的就是 check-rules。
- file: `scripts/lumos:97746` 一帶的註解記過「本機 git 2.39」,所以這個版本在本專案出現過。
- ⚠ 本機只有 2.54,我沒有在舊版實跑。

建議:擇一寫明。可以不問、直接 `add`(要處理 non-cone 模式重複附加規則行),或改用索引記號加自己的判斷,或宣告最低版本並給對應的錯誤訊息。

引句:「確認那個迴圈資料夾在取出範圍裡(git 有現成指令可問)」

### F3 目錄模式下,照「樣式字元要跳脫」做會補不到
severity: minor
blocking: 否(結果是擋下,不會放行;現有迴圈資料夾名沒有任何一個含樣式字元)

**哪個輸入**:目錄模式(cone)的稀疏樹,補取名為 `x[1]` 的資料夾(S20 的例子)。

**壞在哪一步**:
- 目錄模式的 `add` 不論跳脫與否都拒收,要加 `--skip-checks`。
- 加了之後,傳跳脫過的字串會被 git 再跳脫一次,回傳 0 但一個檔都沒出來。傳原字串才補得到。
- 不跳脫加 `--skip-checks` 的規則只在 cone 模式驗過;non-cone 模式下跳脫版本正確。

佐證:
```
add "…/x\[1\]"                → fatal: specify directories rather than patterns … rc=128
add --skip-checks "…/x\[1\]"  → rc=0,規則寫成 x\\\[1\\]/,磁碟上沒有 x[1]
add --skip-checks "…/x[1]"    → rc=0,x[1] 兩檔出現
```

建議:寫成「non-cone 跳脫;cone 傳原字串並加 `--skip-checks`」,S20 兩種模式各測一次。

引句:「資料夾名裡的樣式字元(`*`、`?`、中括號、反斜線)要跳脫,照字面比」

### 實跑過、假設成立的部分(git 2.54.0)
- **轉換指令**:cone 模式下 `reapply --no-cone` 之後,磁碟上的檔完全不變,接著可以用檔名樣式與單一散檔 `add`。
- **範圍判斷**:non-cone 模式只用 `*/*.md` 補過的迴圈,`check-rules` 對資料夾回「不在範圍」;`add` 資料夾後回「在範圍」,S18 的情境成立。
- **全新迴圈**:cone 模式 `add` 一個還不存在的資料夾會成功,寫入後可以 `git add`。
- **合併衝突中**:索引有衝突時 `add` 仍回 0、檔案補得出來,只多一段警告。
- **同名未追蹤檔**:磁碟上有內容不同的同名檔時,git 2.54 視為已取出、顯示成已修改,不會蓋掉內容。
- **index.lock**:`git commit -a` 的掛鉤裡跑 `add` 會撞 `index.lock` 失敗。我看過的 `pre-commit` 前段與各道閘呼叫的指令看起來都不需要補取內容,所以不列 finding。

### 固定席節點
- **guard-kill**(rc 優先序、`--json` 一行):這份只在標準錯誤多印補取行,不破壞。
- **lumos-cli-lifecycle**(re-inject 保留手寫內容):不碰。
- **bound-tests-gate**(合約測試真跑):不改判定,不破壞。
- **lumos-cli-read**(search 排除規則):不碰。
- **loop-convergence-recording、pitfalls-code-loop**:寫入行為受 F1、F2 影響,指令會擋下,不會記錯帳。
- **test-quality-cli**:§7 要把指紋載入法抽成共用。行為照舊的話不受影響,這點我沒有實跑。
- **Issues/CSharp選擇點代碼審末輪放行待修、Verification/測試品質第四輪修補驗證**:跟這份的機制沒有交集。前者我只依附帶的清單判斷,沒有打開全文。

實驗目錄 `/tmp/lumos-seat-work/審查證據不隨工作區取出/邊界-sonnet` 已照指定指令刪除,repo 沒有寫入。

總結:最嚴重等級 major,blocking 2 條(F1、F2),另有 minor 1 條(F3)。
