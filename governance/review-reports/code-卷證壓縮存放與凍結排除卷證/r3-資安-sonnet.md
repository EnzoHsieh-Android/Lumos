severity: clean

## 審查範圍與已驗主張

我看了修補程式差異(r3-repair-程式.patch)和 r3-snapshot.patch 裡相關的函式與技能文件。我用 `git -C` 取出修後版 scripts/lumos 到暫存區的唯讀副本來讀。我跑了 `-k t_evidence_xz_blob_is_xz`,結果 4 passed、0 failed。沒有帶任何 LUMOS_SKIP_* 變數,也沒有在被審 repo 寫檔。

**1. `cmd_loop_next` 會去解開帳上路徑旁邊的 .xz**
- 讀取走 `_under_root(root, 帳上路徑)`。帳上路徑若寫成 `../` 或絕對路徑,.xz 可以落在 repo 外。
- 但整段只做讀取:`open(..,"rb")` 後走 `_evidence_xz_sha256`。
- 輸出只有 `ok`、`unverified`、`mismatch`、`unreadable` 四個狀態字。沒有內容外洩,沒有寫入,沒有刪除,也沒有執行。
- 解壓沿用共用核心,有 512MiB 輸出上限和 64MiB 解碼器記憶體上限。檔尾截斷、多餘資料、不是 xz 都回 False。只有「解壓炸彈讓讀帳的閘當掉」這一項,我沒另外實測,依範圍歸資源席。
- 整段包在 `try/except Exception`,出錯一律當 `unreadable`,不會拖垮整個 loop next。
- 路徑欄位是記帳的人手填的,屬於「自己手填帳本欄位」,是範圍外的系統天花板。`_under_root` 的文件也明寫單人威脅模型下不擋。
- 狀態字只能放大 `exists`:`mismatch` 和 `unreadable` 都判「不在」。這是修前「只看 .xz 在不在」的收緊,不是放寬。
- 這一步只影響提示文字,不影響任何閘的通過判定。

**2. `_replay_blob_is_xz`:期限與 git 子程序**
- `blob` 先過 `re.fullmatch(r"[0-9a-f]{40,64}")`,所以不會有參數注入,也不會被 `-` 開頭的參數誤判成選項。
- 用 list 形式的 argv,沒有 shell,路徑用 `-C str(root)`。
- 用 `select` 加 deadline 做逾時,逾時、出錯、讀夠三種情況都在 `finally` 先 `kill` 再 `wait`,不留子程序。
- 例外只攔 `OSError` 和 `ValueError`。`select` 對已關閉的 fd 丟的是 `ValueError`,有包到。
- 它只影響回放訊息的措辭,不影響判紅。逾時回 False,就是「當不是 xz」。

**3. 非刻意繞過的守衛**
- 這一輪沒動壓縮指令本體(寫入順序、原子寫入、讀回驗)。
- 讀側「原檔存在就只讀原檔,不看 .xz」沒變,原檔與 .xz 內容不同時信原檔。
- 凍結指令的路徑規格 `':/' ':(top,exclude)governance/review-reports/'` 在所有技能文件出現處都有引號,可以直接貼。`<merge-base>` 是佔位符,不會被展開。
- 技能文件裡沒有新增的密鑰或信箱。

**可順手提的 minor(依派工詞的範圍規則,不算發現)**
- 帳上路徑若指到 FIFO 並且名稱是 `X.xz`,`open()` 會卡住。這要靠刻意手填帳本欄位才做得到。⚠ 未實跑,也沒修前後對照。

## 三問
1. **原問題的修復效果**:有行為證據。blob-is-xz 的逾時測試通過。loop-next 的四狀態是依程式碼判斷,我沒有另外實跑配對案例。
2. **相鄰呼叫路徑**:原檔在時不碰 .xz 的行為保持不變。這一段的例外不外洩到外層。
3. **新發現的修前修後差異**:無新發現,所以沒有適用的案例。

**未驗範圍**:帳本檔和筆記只做了搜尋式掃過,沒逐行讀。

最高等級:clean
