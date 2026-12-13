severity: minor

審查範圍是 r7 修補差異(修前 fd9ac4ba3 到修後 e6eb8fd6d,只動 `scripts/lumos`)。我也核對了 `scripts/hooks/pre-push` 的接法。三個修補點是 `_ss_swapped`、`_ss_leaned_on_others` 和 `_ss_ml_ranges`。不對齊共 1 條,其中 major 0 條。

### 三問

**1. 分層與依賴方向:對齊。**
- 修補沒有動 `scripts/hooks/pre-push`。掛鉤仍是用 grep 偵測子指令是否存在,再直接叫 `secret-scan` 這支獨立子指令(`scripts/hooks/pre-push:811-814`)。
- 離開碼處理和記帳走 `pp_record_block secret-scan`(`:822`),和 `room-guard`(`:791-800`)、`drift check`(`:773-782`)的接法一致。
- 新增的三支函式都是 `_ss_` 前綴的私有函式,只被同一組秘密掃描程式碼呼叫:`_ss_cfg_hint`(`scripts/lumos:59180`)、`_ss_scan`(`:60423`)、`_ss_multiline`(`:59861` 起)。
- `_ss_leaned_on_others` 用的 `_lens_git`(`:77865`)、`_LENS_SHA_RE`(`:77298`)、`_ZERO_SHA_RE`(`:77328`)都是鄰居已在用的共用件。
- 沒有跨層直呼。

**2. 命名與錯誤處理:對齊。**
- 新函式的命名和鄰居相同:`_ss_` 加動詞或名詞,docstring 開頭寫行為、再寫代碼審編號出處。
- `_ss_leaned_on_others` 的 git 失敗、逾時、輸出不是數字時一律當成「有」,只多印提醒、不擋、不判沒掃。這和同檔 `_ss_scope` 對 git 失敗的保守作法一致。
- 提醒字串沿用既有常數 `_SS_STALE_NOTE`(`:59128`)。「沒有要掃的」(`:60361`)和「只有合併提交」(`:60368`)兩處用 `")。" + NOTE`,乾淨那一行(`:60423`)寫成 `")" + f"。{NOTE}"`,輸出文字相同。
- 記帳 `_ss_record_passed` 的欄位沒有增減,記帳方式未變。

**3. 第二種做法:大致對齊,有一條小的不一致,見 C1。**
- 子程序、放行檔、設定讀取都沒有改動,沒有另開一套。
- `_ss_ml_ranges` 只是把原本內嵌的串接式抽成一支函式,多了去重與排序,沒有引入新機制。

### C1 近名比對的「相鄰對調」只加在秘密掃描,lint 欄位鍵那個呼叫端沒有
severity: minor
blocking: 否
⚠ 判不準,交編排者:我找不到既有規矩能裁這條,所以標 minor。
- 事實:`scripts/lumos:24321` 與 `:94704` 的說明都寫「這個 repo 已經有兩支同型工具,不要再開第三支」。
- 新增的 `_ss_swapped`(`:59161`)是在 `_levenshtein_le1`(`:12848`)旁邊另補一支私有的對調判斷,沒有改共用函式。
- 它不是完整的第三套相似度判準。`_ss_cfg_hint` 還是先用 `_levenshtein_le1`,再 `or` 上 `_ss_swapped`(`:59180`),所以不算 major。
- 不一致的結果:同樣的「相鄰兩字打反」(例如 `secert` 對 `secret`),在秘密掃描設定會出提醒,在 lint 開頭欄位鍵的呼叫端(`:12933`)不會。
- 原因是 `_levenshtein_le1` 對長度相同的兩個字串只數「恰好一個位置不同」(`:12853-12854`),對調有兩個位置不同,判不中。
- 兩個呼叫端處理同一種打錯,規則卻不一樣。作者在 docstring 裡明講是刻意不動共用函式。
- 歸因:未判定。我沒有跑修前修後兩版,只讀了 `:12848-12860` 的程式。修前 `_ss_cfg_hint` 也判不中對調,這是修補新增的行為,不是回歸;lint 那邊則修前修後都一樣。

引句:「只給秘密掃描的近名比對用(代碼審 r6 w1:git 的 levenshtein.c 把對調算一次編輯);共用的 _levenshtein_le1 不動」

### 已驗與未驗
- 已驗:
  - 修補差異全文,對照固定版本 e6eb8fd6d 的 `scripts/lumos` 與 `scripts/hooks/pre-push`。
  - `_levenshtein_le1`、`_el_near_name` 的實作與使用處。
  - 掛鉤接法。
  - `_SS_STALE_NOTE` 的全部使用處。
  - `scope["old"]` 與 `scope["extra"]` 只在信追蹤分支的回傳裡才有,而 `_ss_scan` 只在 `excluded_of` 存在時才讀,兩者同一條路徑,不會 KeyError。
- 未驗:
  - 行為案例的修前修後實跑(G1 到 G3 對應的 `t_secret_scan_*` 測試)。這一席只判一致性,沒有重跑測試。
  - gitleaks 真跑。
  - 測試檔與筆記修補差異(`r7-pkg-合約.patch`)。

我的暫存目錄已刪;repo 內沒有任何改動。

severity: minor
