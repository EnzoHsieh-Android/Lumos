severity: clean

三問都對齊,沒有發現要列的不一致。

**1. 分層與位置:對齊。**
- `_MCE_NO_TESTS_OF = object()` 放在 `_mce_pick` 正上方(`scripts/test_lumos.py` 補丁後約 216821 行),只有 `_mce_pick` 和 S4 那條案例(`guards=_MCE_NO_TESTS_OF`)用它。
- 鄰居也是這樣放。`_MC_NONE`(211638)放在它的輔助函式 `_mc_cfg` 之前,`_EVX_ABSENT`(57899)放在自己那一塊之前。
- 沒有跨層直呼。`scripts/lumos` 只動了說明文字,沒動程式。

**2. 命名與說明文字:對齊。**
- 命名:`_MCE_` 前綴對上同區的 `_MCE_MONEY`、`_MCE_MOD_KEYS` 與 `_mce_*` 輔助函式,不再借 `_MC_`(那是 `_mc_cfg` 的前綴)。
- 註解:`# _mce_pick 的 guards:只傳 mods_of、不傳 tests_of` 跟 `_MC_NONE` 的 `# _mc_cfg 的 table:不寫 module_cmds 這個鍵` 是同一個形狀,都寫「哪個函式的哪個參數:意思」。
- docstring:`_choice_kill_pick` 補的那句接在原有長句後,用破折號先講前提,再指向下面 `tests_of` 那段。`cov_sha_of` 和 `cov_wrong` 那幾段也是先講規則,再指向後文,寫法一致。
- 計劃筆記:〈依據來源〉兩列改寫後仍是機制、依據、出處三欄。出處欄的連結與 URL 用 ` ;` 分隔,跟其他列相同。〈實作紀錄〉新增的 `### 2026-12-16 代碼審第二輪修補` 小節沿用前面各節的日期標題加條列。

**3. 第二種做法:沒有。** 測試端還是「模組層級 `object()` 哨兵加 `is not` 判斷」的既有手法。docstring 補句沒有新增參數或旁路,測試的案例與斷言也沒變。

不對齊共 0 條,其中 major 0 條
