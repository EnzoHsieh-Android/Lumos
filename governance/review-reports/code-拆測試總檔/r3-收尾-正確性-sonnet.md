severity: minor

## F1 入口撞衝突時,「只看分支那側」的結果可能讀不懂,carry 整個停下
severity: minor
blocking: 否
依據: repro: `python3 -c` 匯入 `scripts/suite_split.py`,餵一段衝突文字給 `_branch_side` 與 `_entry_strays`;程式在 `scripts/suite_split.py:298`
引句:「got = units(_branch_side(result[ENTRY]))」

- **輸入**:入口衝突區塊裡,分支那一側含一段三引號字串,字串內有一行剛好是 `=======`,之後是 `"""` 與 `return 7`;主線那側是 `return 3`。
- **走法**:
  1. `units(result[ENTRY])` 因衝突標記丟 `SplitError`,進入 `except`。
  2. `_branch_side` 在字串裡那行 `=======` 就把 `keep` 設成 False,一路丟到 `>>>>>>>`,收尾的 `"""` 也被丟掉。
  3. 第二次 `units` 再丟 `SplitError`,這次沒有人接。
- **實跑結果**:`_branch_side` 回傳 `'def h():\n    s = """\n\ndef main():\n    return 0\n'`,`_entry_strays` 丟出「語法讀不懂:unterminated triple-quoted string literal」。
- **錯的結果**:`main` 印「擋下:語法讀不懂…」並回 2,一個檔都沒搬。訊息沒講下一步,重跑結果相同。修補前這裡回 `[]`,照常寫出衝突標記讓人解。
- **同類情況**:分支側取法加上主線的乾淨改動,拼出來不是合法語法時,走的也是這條路。這一點是讀碼推論,我沒有另造案例。
- **機率**:低。現在的 `scripts/test_lumos.py` 裡沒有整行只有 `=======` 的行。
- **歸因**:這次修補帶進來。
- **測試缺口**:新加的 `_branch_side` 斷言只測衝突區塊外的等號行。

## F2 刷新前被中斷後,直接放棄合併仍會被拒;新測試先跑 git status 把它蓋掉了
severity: minor
blocking: 否
依據: file: `scripts/test_lumos.py:238501`
引句:「_ts_git(root, "status")」

- **輸入**:`carry` 跑到 `--refresh`(`scripts/suite_split.py:375`)時按 Ctrl-C,接著照手冊直接跑 `git merge --abort`。
- **走法**:
  1. `--index-info` 已經完成,登記進去的項目沒有檔案時間。
  2. 中斷發生在還原範圍外,工作目錄與暫存區內容一致,但沒有刷新過。
  3. `git merge --abort` 應回「Entry … not uptodate. Cannot merge.」。
- **依據**:
  - 緊鄰的程式註解寫明「不補一次刷新,git merge --abort 會說 not uptodate 而拒絕」。
  - 既有的 `t_tsplit_carry_old_branch` 寫明「中間不能先跑 git status:它會順手刷新索引,把問題蓋掉」。
  - `r3-資源-sonnet.md` 記錄過:沒有刷新時 abort 回 128。
  - 我沒有自己重現,因為要建臨時 repo 寫檔。
- **測試的問題**:新案例在 abort 之前先跑了 `git diff --name-only` 與 `git status`,兩者都會刷新索引。所以「放棄合併退得回去」這半句斷言怎樣都過。
- **錯的結果**:使用者被拒,重跑 `carry` 又被「沒有還沒解的衝突…要重來先 git merge --abort」擋住,要先碰巧跑過 `git status` 才走得出去。
- **歸因**:原問題 f7 只解了一半(兩版不一致解掉了,abort 被拒沒解掉)。遮住它的測試是這次帶進來的。

## 三問逐件

**① 折法有沒有解掉原問題**

- **f1**:解掉了常見案例。主線把 `return 1` 改 3、分支改 7 並在 `main()` 後加 `t_stray`,走法是 `units` 失敗、改看分支側、找到 `t_stray`,回報後一個檔都不寫。例外見 F1。
- **f2**:解掉了。`scripts/.json` 在 `_anchor_sigs` 得到鍵 `scripts/`,進 `retired`,`as_posix()` 與原字串不同而列進 `odd`,在任何寫檔之前丟錯並指名 `governance/anchors/scripts/.json`。
- **f3**:解掉了。`"scripts/"+"x"*300` 與 `"d/"*600+"x"` 都超過 200 位元組,在 `_anchor_vanished` 讀舊清單時就被濾掉。代理字元會在 `encode` 之前短路,不會因此當掉。
- **f4**:分檔條件兩處都改對了。計劃那行沒提「資料夾與分檔兩條只認工具鏈 repo」(`_anchor_is_split`),但計劃別處寫明消費專案不換模式,我不列為發現。
- **f5**:解掉了。多一支 `scripts/hooks/post-merge` 時 `roster` 非空,會印提示;只有簽章衝突時 `roster` 為空,不印。`_anchor_split_problems` 的兩個呼叫端(驗簽與 `enforcement_status`)都改成收六個值,我沒找到漏改的。
- **f6**:解掉了。掛鉤裡 `status … -- $_BASELINE` 只剩一次,失敗時 git 的原因直接走標準錯誤印出,成功時的警告不進 `_BASELINE_DIRTY`。
- **f7**:只解一半,見 F2。
- **f8**:解掉了。手冊、`_carry_report` 與核可成功訊息都帶上 `docs/.ledger`,本 repo 的治理帳確實寫在那裡。

**② 有沒有帶進新問題**

- **f1**:有,見 F1。
- **f2**:沒看到。`odd` 在兩個寫檔迴圈之前。
- **f3**:沒看到會做錯事的。分檔名長到超過 180 位元組時,訊息會叫人移走一個還不存在的簽章檔,實際上不會發生。
- **f4**:沒看到,只改文字。
- **f5**:沒看到。`roster` 另含「登記過但檔案不在了」,但名單只收存在的檔,一般走不到。
- **f6**:沒看到。
- **f7**:把刷新移出還原範圍本身沒有弄壞正常路徑;中斷路徑的殘留見 F2。
- **f8**:沒看到。

**③ 新測試拿掉修補會不會紅**(讀碼推論,沒有實跑)

- **f1**:會紅。拿掉後回 `[]`,`carry` 寫出檔案,`same` 為 False。
- **f2**:會紅。`A` 的簽章會先寫出,錯誤訊息也不含那個路徑。
- **f3**:會紅。超長檔名寫檔丟 `OSError`,`returncode == 0` 不成立。
- **f4**:沒有測試,純文件。
- **f5**:沒有會因拿掉修補而紅的測試;行為不變,既有的 `t_tsplit_known_hook_message` 只守行為。
- **f6**:會紅,出現次數變 2。
- **f7**:「工作目錄跟暫存區一致」那半會紅(`not left`);「放棄合併退得回去」那半咬不住,見 F2。
- **f8**:沒有斷言。`r3-fix.json` 把它掛在 `t_tsplit_parts_force_split`,但我在那支裡找不到任何治理帳或手冊的檢查。

## 看了什麼、沒驗什麼

- **看了**:
  - 整份 `r3-收尾-repair.patch`、`r3-intake.md`、`r3-fix.json`。
  - 整支 `scripts/suite_split.py`。
  - `scripts/lumos` 的簽章相關函式。
  - 推送掛鉤的簽章段。
  - 相關測試。
- **實跑**:只跑了 F1 那段不落檔的小程式。
- **沒驗**:沒跑任何測試,沒建臨時 repo。F2 的 abort 被拒,以及第 ③ 問全部是讀碼與既有紀錄的推論。
