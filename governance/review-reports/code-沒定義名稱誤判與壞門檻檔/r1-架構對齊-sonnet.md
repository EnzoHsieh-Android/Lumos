severity: clean

沒有發現跟專案既有做法不一致的地方。這次是靜態讀碼比對,沒有跑任何測試;沒有建立臨時目錄,所以也沒有東西要刪。證據包沒有任何命中條目(E 編號為空),其中 lint 那一項是「沒檢查」,不能當成通過。

## 1. 分層與依賴方向跟鄰居一樣嗎?有沒有跨層直呼?

一樣,沒看到新的跨層直呼。

- **同程序呼叫命令列**:壞門檻檔測試改走執行器既有的 `run_inproc`(`scripts/test_lumos.py:289`),底下是共用的 `_cli_inproc`(`scripts/lumos_tests/test_127_contract_diff.py:179`),呼叫點在 `scripts/lumos_tests/test_018_android_memstab.py:1223`。沒有直接叫主程式的內部函式,也保留一次真的啟動來守離開碼。
- **挑測試**:新的認法 `_reads_each_part` 放在 `_reads_main_source`、`_reads_suite_source` 旁邊(`scripts/test_lumos.py:74-81`),仍由 `_keys_suite_select` 使用(`scripts/test_lumos.py:140`)。
- **單檔包**:`t_tsplit_bundle_compiles` 照舊透過 `m._suite_bundle` 取內容(`scripts/lumos_tests/test_142_secgap_diff.py:1414` 起),沒有自己組包。
- **取分檔清單**:`test_038` 改用入口的 `_SUITE_DIR`(`scripts/lumos_tests/test_038_dispatch_lens.py:1773`),跟 `test_142` 其他守衛的寫法一致(`scripts/lumos_tests/test_142_secgap_diff.py:1624`、`:1664`)。

## 2. 命名、錯誤處理、檢查訊息寫法跟鄰居一樣嗎?

一樣。

- **命名**:`_mb_thr_files`、`_mb_bad_thresholds` 沿用 `_mb_` 前綴(`scripts/lumos_tests/test_018_android_memstab.py:1081-1102`);`_TS_NAMES_OK`、`_TS_NAMES_BAD` 沿用 `_TS_` 前綴。
- **函式形狀**:`_ts_undefined_names(texts, alive)` 收「檔名對原文」、回一串問題字串,跟鄰居 `_ts_names_twice(texts)` 同形(`scripts/lumos_tests/test_142_secgap_diff.py:1538`、`:1644`)。
- **錯誤處理**:解析失敗時收集後回報並點名檔案,不吞掉。
- **訊息**:檢查訊息沿用「S16/S18 …」與「★改壞★ …」的寫法,docstring 沿用「翻紅釘:」。

## 3. 有沒有引入「第二種做法」?

沒有。

- **切開編單檔包**:專案已有的分段做法是 `suite_split.units`(`scripts/suite_split.py:51`)。它按行數粗切、給語法樹解析用,遇到語法錯誤會把切點往後延。這裡要驗的是「哪一段編不過」,延切點的行為不適用。新寫法照分檔邊界切 `_suite_bundle` 的實際輸出,目的不同,不算重做同一個功能。
- **查沒定義的名稱**:原本拆位元碼的做法整段換成 `symtable`,舊的沒有並存。我在 `scripts/test_lumos.py` 與 `scripts/lumos_tests` 裡沒找到另一套做同樣事情的程式。
- **認出逐檔讀分檔的守衛**:用原始碼字串比對,跟旁邊認 `_suite_text()` 的寫法相同(`scripts/test_lumos.py:74-81`)。
- **最優先收的那一層**:加在既有的 `_take` 流程裡(`scripts/test_lumos.py:140-142`),沒有另寫挑選器。筆記裡的 RULE 也同步補上「逐檔看的用 `_SUITE_DIR.glob`」。

## 固定席節點逐條判讀

這些是依 diff 與附帶的合約摘要做的靜態判斷。

- **測試執行器**:挑選規則多了一層最優先,筆記同批補了對應的 WHY 行,未見與它宣稱的行為衝突。
- **測試假綠形態**(含合約):新守衛測試有「分檔數大於 100」的前置條件,能證明現場成立,未見破壞。
- **test-quality-handbook**:只改測試與挑選規則,未見破壞。
- **arch-alignment-lens**:沒動到架構鏡頭,不影響。
- **授權與歸屬**(含兩條合約):沒動白名單、授權檔、主程式檔頭,也沒新增會被複製的檔,不影響。
- **lumos-cli-read**(含合約):沒改主程式,search 的預設排除行為不變。
- **design-loop**(含合約):沒改處置閘,不影響。
- **bound-tests-gate**(含合約):改的是關鍵字子集的挑法,沒改合約綁定測試的真跑與擋下邏輯。
- **只列名的節點**(canary-audit、guard-kill、lumos-cli-lifecycle、slim 三篇、節點範圍與索引守衛、cochange-guard、check-r-guard,以及各計劃篇):這次沒改它們對應的產品程式,從 diff 看不出會破壞其宣稱。我沒有逐篇打開讀。
