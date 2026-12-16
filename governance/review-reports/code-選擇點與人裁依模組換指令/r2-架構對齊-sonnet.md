severity: minor

## 三問

**1. 分層與依賴方向:對齊。**
- `_module_cmds_error_why` 放在 `_module_cmd_items` 正下方(`scripts/lumos:90228`)。它只依賴 `_MODULE_CMDS_TAG` 與 `_module_cmd_items`,方向跟鄰居 `_module_cmd_targets`(`scripts/lumos:90244`)一樣。
- 三個呼叫端是 `cmd_guard_kill`(`scripts/lumos:33951`)、`_situation_rule_test_entry`(`scripts/lumos:93476`)、`_choice_gkeys`(`scripts/lumos:96585`)。它們原本各自手拼同一句,現在改叫共用函式,沒有跨層直呼。
- 同族的其他處我都查過。`scripts/lumos:90305` 與 `scripts/lumos:31607` 也用 `_MODULE_CMDS_TAG` 接 `_module_cmd_items` 的錯誤,但那裡的錯誤不只「表有錯」(還有半表內半表外、同名跨模組),語意不同,不屬同一族。
- `_choice_line_tks_of` 放在 `_choice_line_modules` 後面(`scripts/lumos:96545`),被 `_choice_kill_body`(`scripts/lumos:100411`)與 `_choice_kill_group_say`(`scripts/lumos:100474`)叫。
- `tests_of` 的傳遞鏈是 `_choice_kill_body` → `_choice_kill_ledger` → `_choice_kill_pick`,逐層比照 `mods_of`(`scripts/lumos:96728`、`scripts/lumos:96900`)。
- `_choice_gkeys` 拿掉 `_MODULE_CMDS_WARNED` 的備份還原後,只還原 `_PLATFORM_ROOT_WARNED`,跟 `_unseen_decl` 一致(`scripts/lumos:102845`)。這條也符合 `_stderr_is_real` 與 `_MODULE_CMDS_WARNED` 的註解(`scripts/lumos:7054` 到 `scripts/lumos:7062`):那個集合在收聲時本來就不記。

**2. 命名與錯誤處理:大致對齊,有兩處不一致,都是 minor。**
- 錯誤句的回傳方式沒變:`_module_cmds_error_why` 回字串,呼叫端各自接尾巴。
- `_choice_line_tks_of` 的命名跟鄰居不同,見 jg1。
- `mods_of` 與 `tests_of` 的耦合方式跟既有選填參數不同,見 jg2。

**3. 第二種做法:沒有 major。**
- 「同一件事兩種快取寫法」:`_choice_kill_group_say` 手寫的 `orders` 快取已換成新函式(`scripts/lumos:100474`),同族有掃。
- 但 `_ChoiceKillRun.add` 仍保留自己的 `self.orders` 快取(`scripts/lumos:97521` 到 `scripts/lumos:97524`)。它存的是整份 dict 列(後面要組 `"tests"` 對照表),新函式存的是 `(平台, 名稱)` 鍵。同一支檔的守衛測試排序,現在最多算三次:`add` 一次、`_choice_kill_body` 的閉包一次、`group_say` 另建的閉包一次。docstring 已明講「另建一份」,而且兩邊值的形狀不同,硬併不一定更好,我判不準,標 ⚠ 交編排者,不列為不對齊。
- 測試端的 `_mce_counted`(換成計數替身、用完還原)跟同檔既有做法是同一機制:`scripts/test_lumos.py:214777` 附近與 `scripts/test_lumos.py:212863` 附近是行內包一層再在 finally 還原。只是這次抽成小輔助函式,我不判為第二種做法。同檔其他行內計數沒有改用它,若要統一也是 ⚠ 層級。

### jg1
severity: minor
blocking: 否
依據: file: `scripts/lumos:96013`(`_choice_lang_of(rel)` 直接回值;同檔 `_xxx_of(...)` 一律是取值函式。最近的回閉包例子是 `scripts/lumos:100582`,在 `_choice_kill_cov` 裡以 lambda 跟 `cov_plats` 一起回傳,沒有取名成 `_of`)
引句:「def _choice_line_tks_of(guard):」
說明:同檔 `_xxx_of(x)` 都是「給 x 回值」。`_choice_line_tks_of(guard)` 卻是工廠,回的是一支函式,讀名字的人會以為 `_choice_line_tks_of(guard, x)` 直接回守衛測試鍵,少傳一層呼叫。它的鄰居 `_choice_line_modules(guard, tks)` 也是直接回值。呼叫端把結果存成 `tks_of`、當參數傳,跟名字的暗示正好相反。

### jg2
severity: minor
blocking: 否
依據: file: `scripts/lumos:96728`(`cov_sha_of`、`cov_wrong`、`mods_of` 各自獨立,給了就生效、不給就舊行為;一個參數只管一件事)
引句:「而且 mods_of、tests_of 兩個都給才檢查」
說明:既有的選填參數都是「不給就走舊路、給了就各管各的」。這次 `tests_of` 跟 `mods_of` 綁成「兩個都給才檢查殺掉列」。於是舊的只傳 `mods_of` 的呼叫端,會悄悄失去殺掉列重跑的檢查,而原本是有的。測試還特地釘了這個行為(`_mce_pick` 的 `guards=_MC_NONE` 案例)。同一個 docstring 裡 `mods_of` 那一段仍寫著「帶 killing_module 而模組已不在清單 → 重跑」,沒有那個前提,要讀到後面 `tests_of` 段才知道被收窄。之後的人只傳 `mods_of` 會猜「殺掉列檢查照舊」而猜錯。

### jg3
severity: minor
blocking: 否
依據: file: `scripts/test_lumos.py:211638`(`_MC_NONE` 的定義與註解是「`_mc_cfg` 的 table:不寫 module_cmds 這個鍵」;`_mce_pick` 自己已經有 `given=False` 這個「不傳選填函式」的開關)
引句:「if guards is not _MC_NONE:」
說明:`_MC_NONE` 在 `_mc*` 測試輔助函式裡的意思是「設定表不寫這個鍵」。這次在 `_mce_pick` 另借它當「不傳 `tests_of`」的哨兵,同一個名字有了第二個意思。`_mce_pick` 已有 `given` 旗標管「傳不傳選填函式」,現在多了第二套表達「少傳哪一個」的方式。之後有人看到 `guards=_MC_NONE`,可能去找設定表那一端的關聯而走錯方向。

不對齊共 3 條,其中 major 0 條
