severity: minor

審材沒有附加段以外的目標架構段。派工詞末尾的「lumos 自動附加」只是參考資料,我照它對照。程式碼對照的是 `/Users/enzo/harness/lumos-toolchain-module-cmds/scripts/lumos`。

## 發現

### F1 設定錯誤改掛在資料上,而不是丟例外
severity: minor
blocking: 否
引句:「表有錯時不丟 `ValueError`:那個平台的資料多一格 `module_cmds_error`(一句訊息),表當成沒有」
file: `scripts/lumos:88100`(載入丟例外時,合約測試閘回 `no-config` 且不擋)
file: `scripts/lumos:87125`(「設定檔壞 → fail-open 記 no-config」是刻意寫的)
file: `scripts/lumos:6972`(`coverage` 與 `compile_check` 的壞值都丟 `ValueError`)

- **這是第二種做法,但理由成立。** 同一支 `load_platforms` 裡,`coverage`、`compile_check`、`profile` 丟 `ValueError`。`_apply_test_overrides`(`scripts/lumos:6929`)是印警告後忽略。新鍵會是第三種:把錯誤掛在資料上。
- **理由查過,成立。**
  - 合約測試閘對載入例外回 `no-config`,而 `no-config` 不擋、只提醒(`scripts/lumos:88323`、`scripts/lumos:100786`)。
  - 87125 那行把「設定壞 → 放行」寫成刻意的設計。
- **「改成讓合約測試閘對設定壞一律擋」的做法更對齊,但範圍更大。** 它會推翻 87125 的既有取捨,影響所有設定錯誤,不只這個鍵。這份設計不該一起扛。
- **專案裡有「錯誤掛在資料或回 `(結果, 錯誤)`」的先例,只是不在 `load_platforms`。**
  - `_kill_cfg_load` 回 `(pdata, err)`(`scripts/lumos:29473`)。
  - `_run_bound_tests` 回 `(results, err)`(`scripts/lumos:87669`)。
  - lint 設定的 `parse_error` 掛在資料上,由使用端判擋(`scripts/lumos:51372`)。
- **建議:** 把「為什麼這個鍵不丟例外」寫進 `load_platforms` 的程式註解,並指向 87125。
- 設計文裡的理由站得住,所以不判 major。

### F2 在平台根叫 git 列檔,並在 `_platform_name_files` 外面再濾一次
severity: minor
blocking: 否
引句:「對平台根叫一次 `git ls-files -z --cached --others --exclude-standard`」
file: `scripts/lumos:57540`(`_nodehome_git`:位元組輸出、失敗回 None)
file: `scripts/lumos:82593`(`_lens_git`:通用底層包裝)
file: `scripts/lumos:47712`(新增告警閘用的是裸 `subprocess.run`,同一條 git 指令)
file: `scripts/lumos:7413`(`_walk_test_files` 註解寫「走檔只有這一份」)

- **git 包裝的分界:**
  - `_lens_git` 是通用底層。
  - `_nodehome_git` 疊在它上面,輸出照位元組,專給路徑要無損解碼的列檔(`_nodehome_split_z`)。
  - `_lint_wt_git` 專給不信任目錄的工作樹模式。
  - `_testmap_git` 是 testmap 自用,走文字輸出。
- **設計沒指名要用哪一支。** 依分界,這裡該用 `_nodehome_git` 加 `_nodehome_split_z`(列的是路徑)。新程式不該照抄 47712 那種裸呼叫。建議在設計裡指名。
- **「已追蹤加未追蹤未忽略」沒有現成函式可重用。**
  - `_drift_disk_list`(`scripts/lumos:70890`)最接近,但它的路徑相對 git 根。
  - 平台根可能是子目錄,所以這裡自己叫一次 git 合理。
- **在 `_platform_name_files` 外面再濾,算不算違反「走檔只有這一份」:**
  - 它不是第二份 `os.walk`,所以不算違反。
  - 但 `_platform_name_files` 的其他呼叫端(`_residual_test_files`、`_e2e_note_refs`)看到的是沒濾過的檔集,模組查法看到的是濾過的。同一個平台出現兩種「測試檔」範圍。
  - 這份設計的成本理由(沒表的平台不付 git 成本)也站得住。
  - 建議在 `_walk_test_files` 或 `_platform_name_files` 的註解記下「有表時另加版控過濾」,防止之後漂移。
  - ⚠ 該不該把濾法做成 `_walk_test_files` 的選填參數,專案裡沒有既有慣例可對,交編排者裁。

### F3 錯誤掛在資料上,靠使用端自己記得檢查
severity: minor
blocking: 否
引句:「由用到這個平台的地方判紅(見下面各節),別的平台照常」
file: `scripts/lumos:29493`(其他呼叫端拿 `load_platforms` 的結果直接用)
file: `scripts/lumos:34420`(`_platform_name_files` 的呼叫端同樣不看新格)
file: `scripts/lumos:7077`(載入時對「平台根不存在」的既有做法是印一次警告)

- **`load_platforms` 有約三十個呼叫端。** 設計只列了合約測試閘、規格閘、修正關卡、殺傷力驗證四條路會看 `module_cmds_error`。
- 其餘呼叫端(Check T、doctor、pitfalls、涵蓋報告等)會看到「表當成沒有」。`ValueError` 會逼每個呼叫端面對錯誤,掛在資料上不會。
- **載入時讀檔案系統有先例,所以這點不是問題。** `load_platforms` 已經碰檔案系統:7077 對 `root.exists()` 印警告。鍵的資料夾要有建置檔,放在載入時檢查與這個先例一致。專案裡這類「路徑要存在」的檢查本來就放載入時,而且只警告。這份設計是記錯誤、由使用端判紅,嚴重度更高,是有理由的升級。
- **建議:** 設計補一句,說明 `lumos doctor` 或載入時有沒有對使用者講一聲。否則表寫錯、又沒走到那四條路時,使用者完全看不到。

## 四問

**1. 分層與依賴方向:對齊。**
- `load_platforms` 呼叫 gradle 模組判斷(`_gradle_build_dirs_fs`)有先例。它已經呼叫 `_platform_compile_flag`(`scripts/lumos:6972`),後者又呼叫 `_choice_compile_cmd`。
- 抽出 `_gradle_build_dirs_fs` 給 `_gradle_module_candidate` 與新查法共用,是沿用既有的「檔案系統與提交樹共用 `_gradle_module_of`」分工(`scripts/lumos:91441`、`scripts/lumos:91474`)。
- 新增的 `derived` 在沒有表時不出現,跟「有才加」的鍵一致。沒有跨層直呼。

**2. 命名與錯誤處理:大致對齊,有 F1、F3 兩條 minor。**
- 回傳形狀 `(清單, 錯誤)` 與 `_kill_cfg_load`、`_run_bound_tests` 一致。
- `_platform_*`、`_gradle_*` 前綴、具名的 `_X_RANK` 表(`scripts/lumos:9426`、`scripts/lumos:21567`、`scripts/lumos:25815`)都對齊。
- 排序方向:專案裡 `min`(越小越保守)與 `max`(`_PLUGIN_RANK`,`scripts/lumos:41729`)並存。設計寫了「紅 > 證不出 > 沒指令 > 綠」,實作時要寫明用哪個方向。
- 殺傷力帳本的「有才寫」欄位,現有寫法是 `**({"source": src_tag} if src_tag else {})`(`scripts/lumos:32026`),與設計相同。
- 空窗期提示用一個常數字串,與既有常數字串慣例一致(`scripts/lumos:6987` 的 `_COMPILE_CHECK_IGNORED`、`scripts/lumos:506` 的 `_CI_PY314_NOTE`)。

**3. 有沒有引入第二種做法:有,但設計寫了成立的理由。**
- 唯一一個是 F1:錯誤掛在資料上。
- 其餘兩處是 F2 的「濾檔放在函式外」和同名測試取最差。它們不構成第二套走檔或第二套判定,F2 只是註解層級的提醒。
- 這一輪沒有 major。

**4. 落點是否合理:合理。**
- `Systems/test-profile-multiplatform` 是 `load_platforms` 與平台鍵的家。
  - 它 23.5KB,管 1 支檔,沒有負責範圍欄。設計已寫「順手補」。
  - 主說明放這裡合適。
- `bound-tests-gate`(70KB)與 `guard-kill`(91KB)已經很大,設計只寫差異並連回主說明,方向正確。兩篇都有負責範圍欄,沒有越界。
- `gradle模組認法`(3.3KB)的負責範圍明寫「不負責模組該跑哪個測試任務」,設計也只在它那裡記抽出的 `_gradle_build_dirs_fs`,表的說明不放進去。這一點對齊。

不對齊共 3 條,其中 major 0 條。
