severity: minor

這份 diff 沒有跨層直呼,也沒有「第二種做法」,所以沒有 major。我只讀了 diff 和被審版本 `3069b9b93` 的檔案內容,沒有跑測試。

**1. 分層與依賴方向:對齊。**
- 新碼都放在 `scripts/lumos` 單檔裡,位置和呼叫方向跟鄰居一樣。
- `_init_kt_lint_hint` 在 `_init_additive_setup` 裡緊接 `_init_lint_hint` 之後呼叫(`scripts/lumos@3069b9b93:38478`)。新函式放在 `_init_lint_hint`(38516)之後,同一區。
- 健檢 F 段從 `run_doctor` 呼叫 `_kt_lint_unwired` 和 `_kt_lint_advice`,方向跟既有的 `_linter_config_hits`(38491)一致。
- Kotlin 偵測用 `_stack_ext_counts`(38786),同檔另外三處(38831、38973、60187)也都用它。排除工具鏈本體用 `_is_toolchain_repo`(37921),讀宣告用 `_lint_load_and_validate`(44965),取工具鏈路徑用 `_kt_toolchain_root`(43138)。

**2. 命名與錯誤處理:大致對齊,有兩處小差異(見 F1、F2)。**
- 命名(`_init_*_hint`、`_kt_lint_*`、`_KT_LINT_*`)跟同檔的 `_KT_BUILD_ANDROID` 等一致。
- init 收尾是「⚠ 一句」加獨立一行 `    lumos doctor`,同 `_init_lint_hint`。F 段用 `warn([], 標題:, 內文)`,是不計 issues 的空清單提醒,同 `_lint_hits` 那段。宣告檔壞掉時回 False,由 F 段原有的壞 JSON 那則去講。
- `elif ... pass` 有鄰居先例:`scripts/lumos:16431`(`elif n in hay: pass`)和 `:79654`(`elif not check_evidence: pass`),都帶行尾說明。
- 結構上,這份把 Kotlin 那則放在 `if _lint_hits` 之前獨立判斷,`elif` 只負責擋掉通用那句,不是互斥鏈。這是為了讓 Kotlin 加 eslint 設定共存,說得通,所以不列為不對齊。

**3. 第二種做法:沒有 major。**
- Kotlin 偵測沒有另寫一套,見第 1 問。
- 測試取 JSON:`_printed_lint_templates` 用 `raw_decode`,既有測試沒有從人話輸出內嵌取 JSON 的 helper。既有的 `json.loads(r.stdout...splitlines()[-1])`(`scripts/test_lumos.py:1225` 起)取的是整行 JSON,場景不同。所以它是新寫法,但沒有重複既有功能。
- 路徑引號:`_kt_lint_template` 直接用 `shlex.quote`,而 `_sh_quote`(`scripts/lumos:468`)只是同一個呼叫的包裝。兩種寫法在 repo 裡各約 30 處,已是並存狀況,不列。
- 選填參數:`_kt_lint_unwired(root, lf=None)` 見 F1。

### F1 判斷函式加選填「已讀過的結果」參數
severity: minor
blocking: 否

鄰居取宣告資料有兩種做法,各自單一:
- 一種是給 root、函式自己讀,例如 `_linter_config_hits(root)`(`scripts/lumos:38491`)和 `_init_lint_hint(root)`。
- 另一種是呼叫端讀好、傳資料進來,例如 `_lint_shape_advisories(config, repo_root)`、`_lint_detekt_advisories(config, ...)`、`_lint_android_ci_advisories(config, repo_root)`、`_lint_decl_view(lf)`,資料參數都是必填。

`_kt_lint_unwired(root, lf=None)` 把兩種混在同一支函式:init 不傳就自己讀,健檢傳 `_lf`。
- 資料型別仍是既有 `_lint_load_and_validate` 的回傳,沒有新機制。
- 全檔也沒有第二支「選填已讀結果」的函式。
- 鄰居 `_linter_config_hits` 在 F 段是直接重讀 root。

⚠ 我判成 minor。若編排者認為「選填已讀結果」本身就是第二種做法,這條要升 major。

引句:「def _kt_lint_unwired(root, lf=None):」
佐證:file: `scripts/lumos:38541`(對照 `scripts/lumos:38491`、`:44807`、`:46063`、`:47168`)

### F2 測試載入模組用了少數派的 loader
severity: minor
blocking: 否

新測試 `t_doctor_lint_templates_pass_lint_check` 用 `_load_lumos_module()`。它在 `scripts/test_lumos.py:728`,每次重新載入整個 `scripts/lumos`,全檔約 98 處用。同一組 eslint 提示測試(S11 `t_init_mentions_eslint_without_writing_lint_json`、S37 `t_init_eslint_hint_skipped_when_declared`)用 `_load_lumos_inproc()`,它在 `:276`,是快取單例,約 1163 處用。這支測試只呼叫純函式 `_lintcheck_validate`,用快取的那個即可。兩個 loader 都是既有的,所以只算小不一致。

引句:「m = _load_lumos_module()」
佐證:file: `scripts/test_lumos.py:728`(對照 `scripts/test_lumos.py:276`)

不對齊共 2 條,其中 major 0 條

臨時檔我已清掉:兩份匯出檔和 `/tmp/lumos-seat-work/code-Kotlin專案init提示規則包/架構對齊-sonnet` 都已刪除。
