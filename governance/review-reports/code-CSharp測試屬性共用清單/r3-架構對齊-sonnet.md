severity: clean

我只對照了修補差異(417d56aab → ba0326934)。它動到推送閘 `_run_bound_tests` 一行、測試 `t_bound_tests_cs_custom_regex_keeps_strings` 加 ⑥–⑨、筆記一句和錨點基準。

**1. 分層與依賴方向:對齊**
- 修補只在推送閘印提示時多包一層 `_kill_esc(_hint)`。呼叫方向沒變,也沒有跨層直呼。
- 鄰居是 doctor Check T 那條:`_attr = ...["attr_hint"]` 之後印的是 `_kill_esc(_attr)`(`scripts/lumos` 在 ba0326934 版的第 2499、2503 行)。修補後推送閘(第 79397 行)用同一個函式、同一個層級,兩個讀者的做法一致。
- `_kill_esc` 本來就是這支檔裡「設定檔或筆記來的字,印出前跳脫」的標準函式,第 2487、2494、28049、28101 行都這樣用。

**2. 命名與錯誤處理:對齊**
- 沒有新常數、新函式、新設定鍵。
- 行內註解寫法「(代碼審 r2)」跟鄰居的「(代碼審第 3、4 輪資安席)」同一類,不列。
- 測試 ⑥–⑨ 沿用同一個測試函式裡的 `check("①…")` 編號慣例,輔助函式沿用既有的 `_cs3_repo`、`_cs3_rm`。
- 控制字元用 `"\x1b[31m"` 字面值,與測試檔既有的第 13807、20382、21656 行寫法相同。
- ⑨ 的斷言是 `"\x1b" not in msg`,和第 13810 行「沒有原樣的 ESC」同型。
- 筆記補的一句「兩個讀者印出前都走 `_kill_esc`」已在 `Systems/test-profile-multiplatform` 裡,而那篇是這兩支檔的家。

**3. 第二種做法:沒有**
- 沒有自寫跳脫函式,直接用現有的 `_kill_esc`,沒碰 `_kill_show`、`_json_text_escaped` 等另一套出口。
- 在 ba0326934 版 `scripts/lumos` 搜 `attr_hint` 的讀取點,只剩兩處(第 2499 行 doctor,第 79395 行推送閘),修補後兩處都已跳脫,沒有漏的第三個出口。

**修補鏡頭的正向主張**
- 有核對:我把兩版 `scripts/lumos` 各自載入,對 `_kill_esc` 跑了兩個輸入。
  - 內建的 C# `attr_hint`(含 `[Fact]/[Theory]/…` 與中文)經 `_kill_esc` 後 `repr` 與原字串相同,兩版結果一樣。這支持 preserve 1:方括號與中文不會被跳脫成別的樣子。
  - `platforms['we\x1b[31mb'].method_regex 比得到的寫法` 經 `_kill_esc` 後 ESC 變成 `\u001b`。這支持 repair 1 的跳脫部分。
- 未驗:`_run_bound_tests` 端到端用 ESC 平台鍵的實跑。repair 1 與 repair 2 的行為對比(修前 `why` 帶原樣 ESC、修後不帶),以及 preserve 3 的退出碼,都需要建完整 fixture,屬行為類,非本席鏡頭。
- 未驗:`⑥–⑧` 三個邊界案例為什麼能或不能讓測試紅(改壞程式後翻紅),我沒做。
- 鄰居本身不一致:`_run_bound_tests` 裡 `f"平台 {plat} 沒設測試指令"` 這類訊息沒跳脫平台鍵。這是修補前就有的,不是修補引入,也不在這份差異裡,所以不列為 finding。

不對齊共 0 條,其中 major 0 條

臨時目錄已用編排者給的字面指令刪除。
