severity: major

**1. 分層與依賴方向:大致對齊,有一處例外(見 3)**

- 新碼放的位置跟第三批一致,沒有跨層直呼。
  - 規則:加在 `api.yml`,承接第三批 C-55 之後(r1-snapshot.patch:1)。
  - 樣本:另開 `choice-batch5.kt`,跟 `choice-batch3.kt` 同目錄、同樣不插進既有樣本檔(r1-snapshot.patch:294)。
  - 型錄:加在 `checks-catalog.md`〈選擇點表〉,接在 C-55 後面(r1-snapshot.patch:1316 起)。
  - 測試:加在 `test_lumos.py` 的第三批那組之後,用 `_cb2_row`、`_cb_points`、`_cb3_mut`、`_cb3_ln`、`_choice_wrap` 等既有輔助函式。
  - 工具鏈:`scripts/lumos` 只動 `_choice_also`,仍然呼叫 `_situation_rule_header_scan`、`_situation_rule_header_imports`、`_situation_rule_imports_problem`(scripts/lumos:79527 起),這跟第三批一樣。
- 對照:第二批已有抽出的篩法函式 `_cb2_s6_filter`,用 `_CB2_IDS` 這個常數取交集(scripts/test_lumos.py:148925-148930)。這次新抽 `_cb3_s5_filter` 和 `_cb5_s5_filter` 是沿用這個做法,方向一致。

**2. 命名與錯誤處理:大致對齊,有一處不一致**

對齊的部分:
- 測試名 `t_choice_points_batch5_saveable`、`_enums`、`_bools`、`_result`、`t_choice_samples_batch5`、`t_choice_table_batch5`、`t_choice_rule_shape_batch5`,跟第三批 `t_choice_*_batch3` 同形。
- 輔助函式 `_cb5_*`、`_CB5_SKIP`、`_CB5_RULES` 沿用 `_cb3_*` 的前綴。
- 樣本標記 `// HIT C-56`、`// MISS C-56`,跟 `choice-batch3.kt:6` 的 `// HIT C-38` 同寫法。
- 型錄欄位和列的寫法照舊;列號接續 C-56 到 C-71;`_cb5_s5_filter` 保留 `<choice-samples>` 不准被篩掉,也跟第三批一致。

不一致的部分:
- 規則 message 前綴。第三批是「業務情境 retryWhen(…)」(api.yml 原 C-55 的 message),這批是「Android 業務 rememberSaveable(…)」等。
- 型錄說明段的批次稱呼。前例是「第三批(C-38 起,日期,[[計劃]])」,這批寫成「Android 批(第五批,C-56 起,…)」和「Android 批翻案」,測試 docstring 也用「[Android 批 S1]」。兩種稱呼並存,但結構沒有變。

severity: minor
blocking: 否
引句:「message: Android 業務 rememberSaveable(換成 remember,程序被殺後狀態不再還原)」

**3. 第二種做法:兩處不對齊**

(a) 測試認列號的方式。
- 前兩批用常數:`_CB2_IDS = {f"C-{i}" for i in range(32, 38)}`(scripts/test_lumos.py:148925)、`_CB3_IDS = … range(38, 56)`(:149239)。
- 這批新增 `_cb5_ids(rows)`,改從型錄出處欄讀「Android 批」字樣,用 `_CB5_MARK` 判斷(r1-snapshot.patch:908、926-928)。
- 這是專案裡原本沒有的第二種認法。
- 這批自己的列號是否全部被認進來,現在取決於出處欄有沒有寫那三個字。漏寫的話,列會被靜默略過,樣本核對和型錄核對都不會紅。
- 同一個函式內兩種認法並存:`_cb3_s5_filter` 用常數 `_CB3_IDS`,`_cb5_s5_filter` 用標記。
- 計劃 S5 刻意這樣設計,但按「是否另立第二套」的標準,它就是第二套。

severity: major
blocking: 是
引句:「_CB5_MARK = "Android 批"   # 型錄〈選擇點表〉這批每列的出處欄都帶這幾個字」

(b) `_choice_also` 另立一套 import 判斷。
- 新分支自己解析 import:`re.split(r"\s+as\s+", …)` 去別名、`endswith("." + orig)`、`.*` 與 `pkg.startswith` 判斷「檔頭看得出原寫法是 import 進來的」。
- 既有的 `_situation_rule_has_import`(scripts/lumos:78585)已有同一段別名拆法,只是比對目標不同。新碼沒有重用或抽共用,而是再寫一份。
- 前三批的 `_choice_also` 只做完全比對 `f"{pkg}.{orig}"`,沒有這種萬用和上層套件的分支判斷。
- 可以降到 minor 的理由:原本的比對本來就是 inline 寫的,新分支算是延伸它。⚠ 我判不準,依「第二種做法」錨點先標 major。

severity: major
blocking: 是
引句:「lower = [p for p in paths if p.endswith("." + orig) or (p.endswith(".*") and p[:-2] != pkg and not pkg.startswith(p[:-1]))]」

不對齊共 3 條,其中 major 2 條
