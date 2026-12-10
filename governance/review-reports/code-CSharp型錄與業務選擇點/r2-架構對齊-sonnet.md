severity: clean

這輪沒有 finding。三問都對齊,下面是證據。

## 三問

**1. 分層與依賴方向:對齊**
- 這輪修補只動既有位置:`scripts/lumos:29844` 的 `_ChoiceCsRun.run`、`scripts/lumos:29592` 的註解、`scripts/test_lumos.py` 裡同名測試、`skills/csharp-idioms/SKILL.md`,以及 guard-kill 和兩份計劃筆記。
- 沒有新檔、新函式,也沒有跨層直呼。
- 說明寫在原本管這件事的那幾篇筆記。「值是空白不算設了」寫進 SKILL.md 的 `DOTNET_GCHeapHardLimit` 那一列,和原本「四個名字也算」的句子同一格。

**2. 命名與錯誤處理:對齊**
- 判斷式 `os.environ.get(n, "").strip()` 和鄰居慣用的 `os.environ.get(...).strip()` 同款。對照 `scripts/lumos:1610`、`scripts/lumos:14904`、`scripts/lumos:84462`。
- 測試名沿用 `t_cs_choice_fix6_*` 和 `t_cs_choice_r1fix_*`。
- 沒裝 ast-grep 時,四支測試改丟 `raise _SrcOnly(...)`。這和 `scripts/test_lumos.py:129` 起的既有略過做法、以及 `scripts/test_lumos.py:3806` 等處一致。

**3. 第二種做法:沒有**
- `_CHOICE_RUN_ENV_USER_FIRST` 這個常數在 `scripts/lumos` 只有 `scripts/lumos:29844` 一個讀者,型別沒變,沒有其他讀者不一致。
- 沒有新工具函式。

## 已驗主張的證據

**主張 1:使用者把堆積上限變數設成空字串時,修前不帶工具上限,修後照帶**
- input:`DOTNET_GCHeapHardLimit=`(空字串)
- expected:工具照帶 `100000000`
- case_source:我自己跑的判斷式對照,不是作者的案例。
- before(`166feef`):`any(n in os.environ ...)` 為 True,所以跳過不帶。
- after(`4a82256`):`any(os.environ.get(n,"").strip() ...)` 為 False,所以照帶。
- comparison:空字串這個輸入,修前修後結果相反,和修補意圖一致。
- attribution:有證據的修復效果。
- 限制:`166feef` 的原始碼我沒能取出來並整支跑,這一條只靠上面的最小判斷式對照。

**主張 2:正常路徑和相鄰路徑仍成立**
- 在 `/Users/enzo/harness/lumos-csharp-l2b` 跑 `python3.14 scripts/test_lumos.py -k t_cs_choice_fix6_gc_limit_aliases`,結果 13 passed、0 failed。
- 測試內容:四個名字各自設非空值,工具不帶(子程序看到 unset)。
- 測試內容:四個名字各設空字串與空白,工具照帶。
- 測試內容:不相干的 GC 變數,工具照帶。
- before:未判定。我沒有在修前版本上跑這支測試。
- attribution:只見測試通過,不能單獨證明問題解決;這條只算相鄰路徑仍成立。

## 未驗範圍
- `t_cs_choice_r1fix_old_plans_reminder` 新增的「生效日等於今天」邊界,我沒跑。
- ForContext 三段、四段正例、`_SrcOnly` 改寫的四支測試,以及這幾支在修前的結果,我都沒跑。
- ast-grep 實掃的路徑沒驗。
- 我不給整體無回歸的保證。

## 順帶看到、不算 finding
- `scripts/test_lumos.py:165386` 有 `multi =[`,等號後少一個空白。這是格式小瑕疵,沒有行為後果,ruff 也過。
- `scripts/lumos:84426` 語言表上方的註解只寫「已經設了就不蓋」,沒提空白例外。這句不算錯,而且說明已經補在 SKILL.md 和 `scripts/lumos:29592`。

## 圖譜鏡頭固定席(分組)
- 家:`Systems/csharp規則包.md`、`Systems/guard-kill.md`、`Systems/test-quality-cli.md`、`Systems/lumos-cli-read.md`。這輪只動到 guard-kill 那條 WHY(堆積上限不蓋的規則),它沒標合約行,和程式現況一致。其餘三篇不受影響:這輪沒碰規則檔、`scripts/test_quality.py` 與搜尋路徑。
- ★INVARIANT★ 兩條(guard-kill 的 rc 優先序、`--json` 純度):這輪只動環境變數判斷,不碰 `rc` 計算與 JSON 輸出,不影響。
- 其他列出的 INVARIANT 節點(bound-tests-gate、測試假綠形態、lifecycle):這輪改的是 `_ChoiceCsRun.run` 和測試案例本身。測試假綠那條要求修補有前置斷言證明現場成立;修補的空白測試是真的開子程序印環境變數,等於有這道斷言,所以不影響。
- 殘留索引:鏡頭寫「算不出來」。這輪修補沒有新增殘留或問答,所以沒有要逐條答的殘留。

## pitfalls manifest
這輪沒再讀。manifest 的內建題我沒逐條判;修補差異裡沒有鎖或交易的程式,併發類題目照規定判範圍外、標誤報。

relevant 檔:`/Users/enzo/harness/lumos-csharp-l2b/scripts/lumos`(29592、29844)、`/Users/enzo/harness/lumos-csharp-l2b/scripts/test_lumos.py`(165386 附近)。
