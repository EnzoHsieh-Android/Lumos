severity: minor

## 第 1 問:分層與依賴方向

大致對齊。

- **共用區的擴充方式**:`load_platforms` 呼叫 `_platform_module_cmds` 和 `_module_cmds_check`,行為跟它旁邊既有的 `_platform_compile_flag`、`_platform_cov_flag` 一樣。
  - 對照:`scripts/lumos:6972`(`_platform_compile_flag`)。
  - 它從載入層呼叫選擇點區的 `_choice_compile_cmd`、`_choice_profile_no_compile_batch`。
  - 所以「載入設定的函式往功能區伸手」在這個專案已有先例。
  - 新增的 `_module_cmds_check` 呼叫 `_gradle_has_build`、`_GRADLE_BUILD_NAMES`,方向相同。
- **建置檔判斷的抽取**:`_gradle_has_build` 與 `_gradle_build_dirs_fs` 是從 `_gradle_module_candidate` 抽出來共用,沒有另寫一份。這是對的做法。
- **跨區呼叫 `_e2e_relpath_err`**:這個先例分歧,見 a1,我標 ⚠ 交編排者。載入層呼叫功能區函式有先例,但「把 e2e 專屬函式移到底層共用」也有先例(`_out_clean`)。

## 第 2 問:命名與錯誤處理

大致對齊。

- **兩格回傳**:`_module_cmds_check` 回「(資料, 訊息)」兩格,跟 `_kill_cfg_load`(`scripts/lumos:29688`)同形。
- **警告印法**:用 `print("⚠ …", file=sys.stderr)`,跟 `scripts/lumos:7242` 附近的平台根警告同形。
- **外來字消毒**:`_module_cmds_show` 只是 `_out_clean(v, limit)` 的薄包裝,跟 `_pa_name`(`scripts/lumos:54324`)同形,不算另一套消毒。
- **證不出的標記**:`_MODULE_CMDS_TAG` 照 `_NAME_COLLISION_TAG`(`scripts/lumos:87776`)和 `_BOUND_CS_TAG`(`scripts/lumos:87455`)的寫法。
- **測試用的替換點**:`_module_cmds_listdir`、`_stderr_is_real` 這類「抽成一支讓測試替換」有先例(`scripts/lumos:49574`)。
- 不對齊的點見 a4、a5。

## 第 3 問:第二種做法

計劃自己點名的幾處,我查過,理由成立,程式註解也照寫了,不重報。

- **表有錯不丟 `ValueError`**:不對齊的地方確實存在。
  - `_platform_compile_flag` 對不是布林的值照既有欄位丟 `ValueError`(`scripts/lumos:6972`)。
  - 理由是合約測試閘把載入例外當成「沒有設定」,等於整道閘關掉。
  - 這點從 `_run_bound_tests` 開頭接 `ValueError` 的寫法看得到,成立。
  - `load_platforms` 的 docstring 與 `_platform_module_cmds` 的註解都寫了「這是第二種做法」和理由。
  - 這個理由其實同樣適用於 `compile_check` 這類既有鍵。目前同一支函式裡有兩種壞設定的處理方式,屬已承認、不列問題。
- **警告只講一次的規則**(`_MODULE_CMDS_WARNED` 加 `_stderr_is_real`):理由成立。
  - 全檔 `redirect_stderr` 確實是 5 處:`scripts/lumos:18516`、`28209`、`29707`、`87374`、`99636`。
  - 其中 `_unseen_decl`(`scripts/lumos:99621`)靠備份還原舊集合,逐處還原確實會漏。
  - 註解把兩套規則的差別寫清楚了。
- **原因旁路多收 `module-cmds` 碼**:計劃〈做法〉寫明「各處照那一處既有的寫法」。
  - 合約測試閘外層走旁路,規格閘走標記開頭,各自對應該處既有做法。
  - 程式也寫了「拿到旁路後先分流」的註解,理由成立。

另有 4 條不對齊,見 a1 到 a5(a1 標 ⚠)。

### a1 ⚠ 跨區呼叫實機驗收區的 `_e2e_relpath_err`,處理方式跟 `_out_clean` 的先例不一樣

- **既有寫法**:
  - `_out_clean` 原本是 e2e 專屬函式,被往上呼叫後,先例是移到底層、改註解成「底層共用」,並用 `t_android_e2e_say_single_exit` 守住「e2e 區沒有自己的一份」。
  - 載入層呼叫 `_choice_*` 則是沒移也沒標。所以先例本身不一致,我不硬判 major。
- **這次**:
  - 載入層第一次呼叫 `_e2e_relpath_err`、`_e2e_norm`,只在 `_module_cmds_check` 的註解承認這件事,沒動它們的位置或 docstring。
  - `_e2e_relpath_err` 的 docstring 仍寫「app_dirs、exclude、flows、apk 與功能對照表的 paths 共用」,沒列 module_cmds。
  - 它內建 e2e 專屬的 `E2E_PATH_DEPTH_MAX` 上限與「專案根」措辭。
- **之後的人會猜錯的地方**:改 e2e 路徑規則的人看不到 module_cmds 也吃同一條規則,會連帶改變 module_cmds 能不能載入。
- 引句:「★路徑規則沿用實機驗收那一區的 _e2e_relpath_err、_e2e_norm★:這裡是那一區以外第一個叫它們的地方。」
severity: minor
- blocking: 否
- 依據: file: `scripts/lumos:54806`
- 對照: file: `scripts/lumos:24435`(`_out_clean` 的「底層共用」註解)

### a2 認磁碟資料夾名自己走了一套「逐段比 NFC 加符號連結檢查」

- **既有寫法**:
  - 逐段找 NFC 同名的子項用 `_nfc_child`(`scripts/lumos:458`)和 `_phys_path`(`scripts/lumos:474`)。
  - 逐段 lstat 擋符號連結用 `_repo_walk_lstat`(`scripts/lumos:85198`)。
- **這次**:
  - `_module_cmds_disk_issue` 自己做了一輪逐段列目錄,包括 NFC 加 casefold 的比對和 lstat 的符號連結判斷。
  - 它多了 casefold 和「回磁碟上的寫法」,語意不完全相同,所以我只標 minor。
  - 但註解沒說「為什麼不能用 `_nfc_child`」。
- **之後的人會猜錯的地方**:路徑逐段處理現在有三套,要改 NFC 規則時容易只改到其中一套。
- 引句:「real = next((n for n in sorted(names) if nfc(n).casefold() == want), None)」
severity: minor
- blocking: 否
- 依據: file: `scripts/lumos:458`

### a3 快取用了新的小類別 `_ModuleCmdCache`,既有的快取都是純字典

- **既有寫法**:
  - 純字典,例如 `cmd_guard_kill` 裡的 `coll_cache = {}`。
  - 帶欄位的字典,例如 `_kill_check_ctx`(`scripts/lumos:29714`)回的 `{"tops": …}`。
  - 需要附屬屬性時是 `_BtTails(dict)` 子類(`scripts/lumos:87919`)。
- **這次**:新增一個只放 `index`、`dirs` 兩本字典的專用類別,而且每個呼叫端都要自己建。
- **之後的人會猜錯的地方**:不知道該傳 `{}` 還是這個類別,漏傳時只會在 `_bound_tests_split_by_filterable(..., cache=None)` 這類地方靜默重建。
- 引句:「self.index, self.dirs = {}, {}」
severity: minor
- blocking: 否
- 依據: file: `scripts/lumos:29714`

### a4 同一功能的「證不出」說明,在殺傷力路徑沒有標記開頭

- **既有寫法**:同一批錯誤在合約測試閘一律加 `_MODULE_CMDS_TAG` 前綴(`_run_bound_tests` 的 `_MODULE_CMDS_TAG + terr`),規格閘靠標記辨認。
- **這次**:
  - `_kill_module_group` 回的同名與一半表內一半表外錯誤沒加標記。
  - 同一支函式裡表有錯那一條卻有加(`_kill_err_all(..., _MODULE_CMDS_TAG + …)`)。
  - 兩條都會寫進殺傷力結果列的 `detail`。
- **之後的人會猜錯的地方**:不知道哪些說明該以標記開頭,以後要用標記過濾殺傷力列會漏。
- 引句:「return _KILL_SAME_NAME, f"{err};{tail}"」
severity: minor
- blocking: 否
- 依據: file: `scripts/lumos:87776`

### a5 同一功能的函式名單複數混用

- **這次**:
  - `_module_cmds_check`、`_module_cmds_show`、`_module_cmds_disk_issue` 用複數(對應設定鍵 `module_cmds`)。
  - `_module_cmd_items`、`_module_cmd_targets`、`_ModuleCmdCache` 用單數。
  - `_platform_module_cmds`、`_platform_module_entry`、`_test_cmds`、`_test_cmd_unfilterable` 又是第三種前綴。
- **既有寫法**:同一個設定鍵的函式照鍵名一起排,例如 `_platform_compile_flag` 對 `compile_check`。
- **之後的人會猜錯的地方**:用 grep 找同一功能的函式時,要同時搜單數和複數才找得齊。
- 引句:「def _module_cmd_targets(pdata, plat, method, cache):」
severity: minor
- blocking: 否
- 依據: file: `scripts/lumos:6972`

## 固定席筆記(模組邊界、誰負責什麼)

這次沒附固定席節點。就我讀到的邊界來看:

- **載入層**:`load_platforms`(及 `_platform_module_cmds`)負責載入並檢查表、把錯誤記進平台資料。它不判證不出,判斷由各用到的地方做。
- **共用查法**:`_module_cmd_items` 和 `_module_cmd_targets` 負責「這支測試用哪條指令」。這個劃分清楚。
- **各用到的地方**:合約測試閘、規格閘、修正關卡、殺傷力驗證各自處理「查法回了錯誤」。
- **未完全收斂的邊界**:
  - a1 的 e2e 路徑規則借用。
  - a4 的殺傷力說明沒帶標記。
- 計劃自己承認人裁和選擇點「還不依模組換指令」,並用空窗提示處理。這是明講的邊界缺口,不算不一致。

不對齊共 5 條,其中 major 0 條
