severity: major

### F1 carry 留下衝突後,`git merge --abort` 退不回去
severity: major
blocking: 是

1. 在臨時 repo 建好情境:主線把一支總檔切成入口加 `parts/p1.py`、`parts/p2.py`;舊分支改了 `t_a`、`t_c`,加了 `t_new`;舊分支 `git merge main` 撞在入口。
2. 照範圍 7 模擬 carry:`p1.py` 乾淨合併,只寫工作目錄;`p2.py` 衝突,三版登記進索引;新主題檔 `test_new.py` 只寫工作目錄。
3. `git merge --abort` 離開碼 128:`error: Entry 'parts/p1.py' not uptodate. Cannot merge.`、`fatal: Could not reset index file to revision 'HEAD'.`,工作目錄停在半套狀態。原因是 `p1.py` 由主線合進索引,carry 又改了它的工作目錄內容而沒登記。真實的舊分支通常同時改好幾個分檔,只要有一個乾淨寫入、另一個衝突就會中。carry 寫到一半被中斷也一樣。
4. 先把 `p1.py` 加進索引再放棄合併,離開碼 0,但 `parts/test_new.py` 仍以未追蹤檔留著。舊分支若已含第一個合併請求的載入器,留下的新檔跟還原回來的總檔會同名,載入器直接停下;這一點是照範圍 1 推得,沒有實跑。
5. S14 的預期值只有「兩邊改同一支測試的同一行」這一種,沒有別的乾淨寫入,所以測試會綠,抓不到這個錯。
6. 修法:carry 寫出的每一個檔(入口、乾淨合併的分檔、新主題檔)都要登記進索引,衝突檔登記三版。S14 的案例要改成「一檔衝突、一檔乾淨改、外加 `--new-file`」,放棄合併後工作目錄要乾淨。

引句:「`carry` 失敗時什麼都沒寫,或留下 git 認得的衝突;兩種都能用 `git merge --abort` 回到接之前」
file: `scripts/test_lumos.py:1`

### F2 解衝突後的 `carry --check` 只比名單,分支改過的斷言可以安靜消失
severity: major
blocking: 是

1. 「分支改過或新加的每一個單位,原文都在結果裡」只在沒有衝突時比。有衝突時,之後只剩 `carry --check` 比名單。
2. 舊分支在同一個分檔改了 `t_a`(主線沒動)和 `t_c`(主線也改了)。carry 在那個檔對 `t_c` 留衝突,三版登記進索引。
3. 解的人只想讓 `t_c` 用主線版,下 `git checkout --theirs <分檔>`。臨時 repo 實跑:結果整檔換成主線版,`t_a` 回到 `assert 1`,分支原本改成的 `assert 10` 不見。
4. 測試名單沒變,`carry --check` 通過;接著 `lumos anchor approve` 簽下去,驗簽綠。分支加強的斷言就此消失,沒有任何一道會講。手解衝突標記時整段選錯邊,結果相同。
5. 修法:`--check` 要重跑「分支改過或新加的單位原文都在」這一比。兩邊都改過的衝突單位逐支列名要人確認,其餘單位缺一支就離開碼 1。

引句:「離開碼 1。解完用 `carry --check` 再比一次名單。」
file: `scripts/lumos:50330`

### F3 解過衝突後再跑一次 `carry`,手解的內容被蓋掉
severity: minor
blocking: 否

1. carry 一律從 git 讀三個版本再寫檔,合併狀態還在就能重跑。
2. 人解完衝突、也手改了某個乾淨分檔後,打成 `carry`(漏掉 `--check`)。
3. 衝突檔的標記會重新出現,看得出來。乾淨分檔的手改則被覆蓋,不會提示。
4. 修法:目標檔的工作目錄內容跟 carry 上次會寫的不同時就停下,要明講才覆蓋。

引句:「三個版本一律從 git 讀,不讀工作目錄,所以中斷後重跑結果相同」
file: `scripts/lumos:50330`

### F4 照〈回退〉和擋下訊息打指令,第一下不一定走得通
severity: minor
blocking: 否

1. 〈回退〉叫人跑 `lumos anchor approve`。範圍 5 自己說全域的 `lumos` 可能是舊版,用它重簽會改壞指路檔。照〈回退〉打就可能踩到,之後驗簽擋下,要再用 repo 那份跑一次。應寫成 `python3.14 scripts/lumos anchor approve --note "<理由>"`。
2. 範圍 5 規定印出的指令是 `python3.14 scripts/lumos anchor approve`,沒帶 `--note`。現行程式沒帶就擋下、離開碼 2。S9 的「照它印的指令跑一次就恢復」照字面做不到。

引句:「`git revert` 後跑一次 `lumos anchor approve`,分檔的簽章補成墓碑、總檔重簽」
file: `scripts/lumos:50337`

### F5 誤刪分檔時,照印出的指令核可就把刪除合法化
severity: minor
blocking: 否

1. 分檔連簽章被誤刪並提交,例如解衝突時選了刪除。驗簽擋下並指名那個檔。
2. 訊息只規定要印 `anchor approve`。照做後,範圍 4 會從舊版本找出它、補墓碑,之後驗簽綠,那批測試不再跑。墓碑雖逐一印出,但指令本身沒教人先還原。
3. 現行訊息先講「不是故意改的就用 git checkout 還原」。新模式應保留這條,並對「消失」與「該簽而檔不在」兩類給出從舊提交取回檔與簽章的指令。

引句:「擋下的訊息與推送前掛鉤的訊息,在這個模式下都印 repo 自己那份的指令」
file: `scripts/lumos:50330`

### 其他走過的路(沒有另外的發現)
以下是讀計劃與現行程式推得,沒有實跑:
- **搬移後還原**:還原提交會一併刪掉分檔簽章。緊接著核可時,能從第一父提交比出來並補墓碑;墓碑與總檔簽章提交後,驗簽與推送前掛鉤走得完。
- **換模式中斷**:資料夾已在、指路檔還是版本 1 時,會判成一檔一份模式並擋下,再核可一次可以補齊。
- **別的分支接主線**:舊分支重簽過清單檔的,會在指路檔撞一次。跑 repo 那份 `anchor approve` 會寫回指路檔,之後要自己 `git add`。手冊應寫明這個順序(carry、解衝突、`carry --check`、核可、`git add`、提交),併在 F2 的修法裡處理即可。

暫存目錄 `/tmp/lumos-seat-work/拆測試總檔/回滾-sonnet` 已刪。repo 內沒有改任何檔。

總結:最高等級 major,blocking 2 條(F1、F2),另有 minor 3 條。
