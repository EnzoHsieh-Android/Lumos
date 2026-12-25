severity: major

第 6 輪複看(正確性席)。上一輪三條小修補本身都有效;但修補新加的一支測試,在忽略按停訊號的環境下會誤紅(F1)。

### F1 新的按停測試在背景執行時一定紅
severity: major
引句:「check("t_holdout_run 記到一半按停", False, "沒停")」

- **檔與行**:`governance/eval/route-benchmark/selftest.py`,`t_holdout_run_leaks_nothing_and_leaves_a_record` 的 `press_stop` 段(約 612–624 行)。
- **失敗場景**:
  - 非互動 shell 用 `&` 放背景時,子程序的 SIGINT 是「忽略」。
  - `stop_cleanly` 對本來就忽略的訊號不裝處理器,所以 `os.kill(os.getpid(), signal.SIGINT)` 沒有任何作用。
  - `_main` 正常返回,測試判「沒停」而紅。
  - 產品程式沒有錯,紅的是測試。
- **影響**:`scripts/lumos_tests/test_route_benchmark.py` 用子程序跑 selftest,訊號設定會傳下去。從這種背景環境跑子集、全套或推送,會被這一支擋下。
- **同檔已知的坑**:`_heed_signals` 的說明寫著背景或 nohup 會把忽略設定傳給子程序;這支新測試送訊號前沒有先還原,只在 `finally` 裡還原。
- **修法方向**:送訊號前先把 SIGINT 設回 `signal.default_int_handler`(要在 `run.main` 裝處理器之前)。結束後還原成原本的值,不要像現在這樣固定改成 `SIG_DFL`(`SIGHUP`、`SIGTERM` 也一樣)。
- **歸因:有證據的修復回歸**(只在測試層)。同一指令在修前版通過,修後版紅;前景跑修後版全過。

依據: repro: `sh bg.sh`(在 `governance/eval/route-benchmark` 的複本裡;`bg.sh` 內容是 `python3.14 -B selftest.py t_holdout_run_leaks_nothing_and_leaves_a_record 2>&1 | grep -v '^ok' &` 加下一行 `wait`)
```
== 修後 4ce05160,sh 背景
FAIL t_holdout_run 記到一半按停:沒停
共 1 個失敗
== 修前 b024fd16(修前版自己的 selftest),sh 背景
全部通過
== 修後 4ce05160,前景
全部通過
```

### F2 保留題記錄寫不進去時,錯誤原文照樣印出
severity: minor
引句:「log_use(a.holdout, a, version, f"沒量成({type(e).__name__})")」

- **檔與行**:`run.py` 的 `score_holdout`,`except` 區塊。
- **失敗場景**:開跑那筆寫成功,量測中途出錯,接著寫「沒量成」時磁碟滿(`OSError`)。新例外會帶著前一個錯誤一起印出,裡面可能有題號與位置。
- **範圍**:這次修補只處理了按停那條路(`from None`),這條相鄰路徑沒變。觸發條件很窄。
- **歸因:有證據的原有漏查**。兩版跑同一支腳本,結果相同。

依據: repro: 用 `selftest._main` 走保留題路徑;`measure` 丟 `StackError("祕密題號 …")`,`log_use` 在寫「沒量成」時丟 `OSError(28)`,再檢查整串 traceback 有沒有「祕密」
```
== 修後
disk OSError True
== 修前
disk OSError True
```

### F3 新增的回頭條件與說明寫進了題目內容
severity: minor
引句:「REVISIT:2027-01-31 看換過模型或工具版本之後的結果檔」

- **檔與行**:`docs/lumos-toolchain-knowledge/Systems/從零專案考題.md` 約第 34 行;`governance/eval/route-benchmark/README.md` 第 30 行的同類補句。
- **問題**:同一篇筆記有一條確認過的 RULE:「題目內容不寫進圖譜筆記、提交訊息或回報,只寫題數與位置」。新加的那行點出了兩道公開題在考什麼,跟這條規則不一致。
- **影響**:點到的是公開題,我看不出會改變目前任何分數,所以列低。改成只寫題數與檔案位置即可。
- **歸因:有證據的修復回歸**。`r6-repair-review.patch` 顯示兩處都是本次新增行。

依據: file: `docs/lumos-toolchain-knowledge/Systems/從零專案考題.md:25`

## 三問

**① 原問題修好了嗎**

方法:把修後的 `selftest.py` 套到修前程式上跑,再跑修後版。

| 修補 | 修前 | 修後(前景) |
|---|---|---|
| 立停止旗標後開程序卻正常回傳 | 紅:「停下來之後不再開:當成跑完了」 | 過 |
| 停下來後查不到版本 | 紅:紀錄寫「不明」 | 過(40 碼版本) |
| 出錯時按停,印出錯誤原文 | 紅:「記到一半按停也不講」 | 過;背景環境見 F1 |

三條的行為都已修好。

**② 修補處的正常、錯誤與相鄰路徑**
- 前景跑以下五支全過:
  - `t_nothing_waits_forever`
  - `t_holdout_run_leaks_nothing_and_leaves_a_record`
  - `t_closing_the_terminal_stops_everything`
  - `t_stopping_catches_late_starters`
  - `t_interrupted_review_stops_paying`
- `finish` 丟 `StackError` 的呼叫端:`reviewer.ask` 會接住,記成判不出。
- `stop_live` 只有 `reviewer.panel` 在呼叫,之後沒有收尾指令會因新的丟錯而蓋掉按停例外。這點是讀碼確認。
- `log_use` 改了參數,呼叫端只在 `score_holdout`,紀錄欄位沒變。
- 版本改成開跑前查一次;`git` 起不來時,仍在讀題之前就停下。這點是讀碼確認。
- 一句帶過(與這次修補無關):程序在執行中被 `stop_live` 殺掉時,`finish` 仍正常回傳(實測 `returned rc -9`),跟它的說明「沒跑完一律丟錯」不完全一致。目前 `panel` 會丟掉這些結果,看不到影響。

**③ 同一案例修前、修後**:見 F1、F2 的輸出與上表。

## 清單與固定席

**pitfalls 命中**(都讀過所在行;這次修補沒動兩個 toml)
- 誤報: E4aef298f93ea, E88f65b972569, Ee2dcb88b23bf, Efa7f9d68f32f, E11fc856a5e61, E3abf81a72925, E95c555ccd336 理由:是輪詢或測試裡的 `sleep`,沒有熱路徑問題。
- 誤報: E28c5262d1a5b, E980b17f97b88, E0a8bc5591c33, E8b5ca9053d99, Eb687bff89b5c 理由:是 `threading.Event` 旗標與測試替換,沒有共享資料寫入。
- 誤報: Eaac4fcfd0c3b 理由:`with` 開檔,會自動關閉。
- 誤報: Ee4ad6e2317f1, Ea0de366f9808, Ee469dadd5df4, Ea43bb5ef2892, E4b45a676a94b, E3542575b64fe, E2420834a315a, E1670319611fd, Ecb821a792cda, E30a1b4447034, Eb4c8c5a56db6, E3fb3f86265bc, E65d19a0a4b06 理由:是考題材料裡的 SQL 字串,不是量尺執行的查詢;併發類依派工詞屬範圍外。
- 誤報: E09236ef621ce, Eaf7739815f9b, Ef72568f4de29, Eb1a2e55bab9f, E95fdf94e7974, E00e9a4952da6, E9b8445bc14e1 理由:同上,是考題材料。
- 棧別題(Efd5da2dd1c6e, E876b46d7022a, Ef346573f6e5f, Eec3e726527a6, Ec13ee3166176):這次修補沒有新增外部呼叫、平行化或熱路徑,表態記錄沒有找到反例。

**固定席節點**
- 「測試假綠形態」的合約:新測試在修前確實會紅,按停沒發生時也會紅,有前置證明。
- 「授權與歸屬」:沒有新增會複製到消費專案的檔。
- `lumos-cli-read`、`lumos-cli-lifecycle`、`design-loop`:相關主程式沒有改動。
- 其餘只列名的節點:沒有逐篇讀。

**角色鏡頭**:`be-api-compat` 只涉及 `log_use` 的內部參數,紀錄格式不變;`be-authz` 沒有端點,不適用。

## 未驗
- 沒跑建置、`run.py` 完整流程、整份 selftest 與 `test_lumos.py`。
- 沒有實測 Claude Code 的背景執行或推送掛鉤是否會忽略 SIGINT;F1 只證明到非互動 shell 的 `&`。
- 這些結果不代表整體沒有回歸。

實驗目錄已用指定的字面指令刪除;沒有改 repo 任何檔。
