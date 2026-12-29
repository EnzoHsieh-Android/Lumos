severity: minor

沒找到會讓壞法被誤記成存活或殺掉的路徑,兩條都是 minor。共用說明末尾那節「第 4 輪複看輪」已照更正整節忽略。

### F1 「看不出在不在」這個分支沒有測試守著
severity: minor
blocking: 否
引句:「False:舊的還在(或看不出在不在),呼叫端不得開這次合併呼叫——」
依據: repro: 在複本把 `_choice_merge_clear` 的 try/except 整段換成 `return not os.path.lexists(rdir)`,跑 `python3.14 scripts/test_lumos.py -k t_stale_results`
```
27 passed, 1 failed
(唯一紅的是同一次套的另一個改壞造成的 t_stale_results_reason_on_screen;清理函式那條與其餘全綠)
```
敘述:
1. `lstat` 丟 `PermissionError` 時,原碼回「沒清乾淨」;`lexists` 版回「清乾淨了」。
2. `t_stale_results_clear_tells` 只測三種現場:刪得掉、本來就不在、捷徑(`lstat` 成功)。沒有一種讓 `lstat` 丟 `FileNotFoundError` 以外的錯。
3. 目前實際後果很小,所以只列 minor。我把父層權限設成 0o600 量過:`lstat` 丟 `PermissionError`、`lexists` 回 False、結果檔的 `glob` 回空清單。分類會走「找不到結果檔」,不會讀到舊的綠結果。
4. 要補的話,假造 `os.lstat` 丟 `PermissionError`、斷言回 False,不靠檔案權限,root 下也成立。

### F2 Issue 說斷路器停用後的壞法不帶原因,但試探快篩那幾個會帶
severity: minor
blocking: 否
引句:「合併基準就清不掉、或斷路器停用之後的壞法不帶,畫面另有一行講整組的原因。」
依據: file: `scripts/lumos:40446`
敘述:
1. 斷路器停用後,`_kill_merge_iter` 每累計 `probe_every` 個壞法,就讓下一個照樣呼叫 `_kill_merge_screen`。
2. 這時資料夾仍清不掉的話,會寫入 `mg.whys`,值是「舊的結果資料夾清不掉」。
3. 該壞法逐支又是「變紅但對不到測試」時,`finish` 會替它加上這句前綴,跟筆記寫的「停用之後不帶」不一致。
4. 程式行為合理,改筆記那句即可。這條是讀程式判的,沒有實跑。

### 查過、沒發現問題的地方
- **清理函式的回傳**:不存在與父層不存在回 True。父層是一般檔案(`ENOTDIR`)、權限不足、捷徑、rdir 本身是檔案,都回 False,方向偏保守。
- **清理搬到套壞法之前**:中間只有套壞法、等新一秒、看停止旗標、重組指令,沒有一步會寫結果檔。
  - 提早回 `single` 時,三份名單已在前面清空。
  - 斷路器啟用中會累計並跳開;試探中只記原因、不恢復。
  - 唯一的行為差別:資料夾清不掉時,套不上的壞法現在也記 `unclean` 並計一次。只在本來就壞掉的現場發生,不列。
- **合併基準提早回傳的六個值**:不會走不帶腳本的重試,也不會走移出紅測試的重跑,走統一出口記「合併基準:舊的結果資料夾清不掉」。耗時 0.0 不會被用到,`base_secs` 由 `finally` 照記。
- **感染觀測**:提早回走 `fail`,跟「時間不夠」同一條路,不算呼叫次數;測試有斷言原樹還原。
- **原因前綴的條件**:跟 `_choice_kill_judge` 的選列順序一致。拿掉 `why.startswith` 守衛時測試會紅(壞法編不過那例)。
- **下游與新舊互讀**:治理帳統計取原因冒號前段,新原因自成一個鍵,沒有白名單會丟掉它。
- **其他讀結果資料夾的地方**:讀 Gradle 單元測試結果的只有 `_choice_merge_facts`,它的呼叫者就是這三處。
- **假現場**:替換 `shutil.rmtree` 有在 `__exit__` 還原,不靠檔案權限,root 與 Linux 上應同樣成立(只在本機 macOS 跑過)。`test_106` 只補了 `sh` 欄位。

### 固定席筆記
- **`guard-kill`**:兩條合約講 `guard kill` 的回傳碼優先序與 `--json` 純淨度。本改動只多了印到標準錯誤的訊息與原因字串,判定不變,不破壞。新增兩行 `WHY` 跟程式一致。
- **`測試假綠形態`**:新測試有對照組,也斷言了刪除次數,能證明現場走到了,不違反。
- **`bound-tests-gate`、`lumos-cli-read`、`lumos-cli-lifecycle`、`design-loop`**:被點到只是因為同在 `scripts/lumos`,改動沒碰它們合約講的路徑。
- **`測試執行器`、`pitfalls-code-loop`**:新增的分檔測試沿用既有載入方式,沒改執行器與 pitfalls,不影響。
- **只列名的那些**:沒逐篇開。

### 其他說明
- 證據包 `items` 是空的,沒有 E 編號可引。`secret-scan` 有一支檔沒掃到,我沒另外查。
- 派工詞寫了 `LUMOS-ROLE-CARDS: on`,但我沒收到任何角色卡內容,這一項沒做。
- 我自己那層實驗目錄已用指定指令刪掉。
- 測試有紅時保留的現場沒刪,因為它在指定目錄之外:`/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-pfup1t9s`。這是本席跑出來的,請編排者處理。
