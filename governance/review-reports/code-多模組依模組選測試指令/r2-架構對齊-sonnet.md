severity: minor

## 三問

**1. 分層與依賴方向:對齊。**
- `_canon_caseless` 放在 `nfc()` 與 `_nfc_child` 旁邊(`scripts/lumos:458`),是最底層的字串工具。它只被 `_module_cmds_disk_issue` 呼叫,沒有反向依賴。
- `_module_cmds_dir_probe`、`_module_cmds_warn_once`、`_module_cmds_top_ignored_warn` 都放在 `_module_cmds_*` 那一區(`scripts/lumos:7120`、`7197`、`7208`)。檔頭的三種開頭命名說明也一併更新了。
- 殺傷力驗證區的 `_kill_module_group`(`scripts/lumos:29828`)呼叫合約測試閘區的 `_module_cmds_some`、`_MODULE_CMDS_TAG`。修前它就已經呼叫同區的 `_module_cmd_items`,方向沒變。
- 沒有底層函式去認功能專屬型別。`_bt_mc_cache`(`scripts/lumos:88021`)只用 `getattr` 取旁路物件的屬性,不依賴 `_BtTails` 或 `_BtReasons` 的型別。

**2. 命名與錯誤處理:大致對齊,一處參數不一致(k1)。**
- `_module_cmds_dir_probe` 的 errno 分流對得上既有寫法:
  - `_pa_open`(`scripts/lumos:54464`)同樣先接 `(FileNotFoundError, NotADirectoryError)`,再分流其他 OSError。
  - `_repo_walk_lstat`(`scripts/lumos:85283`)對 ENAMETOOLONG 的處理方式相同。
  - 函式內 `import errno` 也是鄰居的寫法。
- `_module_cmds_warn_once` 的警告格式照搬 `_config_has_top_run_cmd` 呼叫處的「⚠ config 同時有 platforms 與 …不生效」(`scripts/lumos:32005`)。
- 函式說明裡的「代碼審 rN」出處標記,全檔有 1570 處,是既有慣例。
- 一次執行只講一次:新舊有三套。舊的 `_PLATFORM_ROOT_WARNED`(`scripts/lumos:7040`)與 `_BT_PARALLEL_WARNED`(`scripts/lumos:88440`)是「印了就記」,新的 `_MODULE_CMDS_WARNED` 是「標準錯誤是真的才記」。它在 `_MODULE_CMDS_WARNED` 的註解裡寫明了規則不同的理由,這次只是把重複的印出程式抽成 `_module_cmds_warn_once`,沒有新增做法。

**3. 第二種做法:沒有 major,留兩個輕度發現(k1、k2)和一個 ⚠。**
- `_canon_caseless` 的理由我查過:
  - `U+1E9B U+0323` 與 `U+1E69` 在 `NFD(casefold(NFD))` 下相同,在 `nfc().casefold()` 下不同(Python 實測 True 與 False)。
  - 理由成立,所以不算第二種做法。
- `_module_cmds_top_ignored_warn` 與 `_config_has_top_run_cmd`(`scripts/lumos:88497`):
  - 兩者的判斷不同:新的從已載入的 `cfg` 判,舊的重讀檔。
  - 兩者印的位置也不同:新的在載入設定時印,舊的在兩個用到指令的地方印。
  - 函式說明已寫明「表有四條路會用」的理由,理由成立。
- `_BT_VERDICT_ZH` 搬到模組層後全檔只有這一份。`scripts/lumos:17588` 的 `{"red","green","weak"}` 鍵集合不同(多一個 weak,少 unproven 與 no-cmd),不是同一張表。
- `_ModuleCmdCache` 的索引鍵 `(平台根, 平台名)`:全檔沒有其他以平台為鍵的同型快取,無可對照。

## Findings

### k1 `_module_cmds_show` 的 `_kill_esc(hidden=True)` 少了 `wide=True`
severity: minor
blocking: 否
依據: file: `scripts/lumos:9437`、`scripts/lumos:16353`、`scripts/lumos:29914`、`scripts/lumos:48238`、`scripts/lumos:49147`、`scripts/lumos:85151`
引句:「return _kill_esc(_out_clean(str(v), _MODULE_CMDS_SHOW), hidden=True)」

- **既有做法**:全檔其他 `_kill_esc(..., hidden=True)` 都成對帶 `wide=True`,只有新增的這一行例外。
- **為什麼要成對**:`_kill_esc` 的說明(`scripts/lumos:29926` 起)寫明,不帶 `wide` 時超出基本平面的字元會跳成 `\u` 加 5 碼,讀的人分不出 `U+E0041` 與「`U+E004` 加字元 1」(代碼審 r6 邊界 1)。
- **新寫法的後果**:`hidden=True` 會把標籤字元之類的 Default_Ignorable 補充平面字元跳脫成 `\ue0041`。
  - 這個輸出有歧義,正是 `wide` 要解決的問題。
  - 新說明寫的「每個字最多變成六個字」也不成立,實際是七個。
- **接手的人會猜錯的地方**:同樣是 `hidden=True`,這一處為什麼不帶 `wide`。
歸因:有證據的修復回歸(修前 `_module_cmds_show` 只有 `return _out_clean(str(v), _MODULE_CMDS_SHOW)`,`hidden=True` 這一行是本次修補新增的)

### k2 同一份快取在同一個功能裡有三種傳法
severity: minor
blocking: 否
依據: file: `scripts/lumos:88148`(`_run_bound_tests` 說明裡既有的 noresult 先例)、`scripts/lumos:17495`(`_test_cmd_unfilterable` 的 `cache` 參數)
引句:「tails.mc_cache = cache」

- **既有做法**:全檔把快取往下傳,主流是明確的 `cache` 參數。這次新增的 `_spec_gate_judge_items(…, cache=None)` 等函式也照這個寫。
- **這次的三種傳法**:
  - 函式參數:`_spec_gate_runnable`、`_spec_gate_judge_items`、`_spec_gate_run_clauses`、`_spec_gate_regress` 都用 `cache` 參數。
  - 掛在 `_BtTails`:建好之後才賦值,`tails.mc_cache = cache`。
  - 掛在 `_BtReasons`:建構時傳入,`_BtReasons(_mc_cache)`。
- **理由我驗過**:
  - 說明寫「`_run_bound_tests` 簽名不能動」,出處是函式說明裡本來就有的一句「簽名一動,既有的告警會被新增告警閘當成新的」。這句在修前就在,也有 noresult 掛 `_BtTails` 的先例。
  - 所以兩條旁路各自站得住,不算 major。
  - 我沒有開新增告警閘的程式驗證簽名一動會不會被當成新增告警,這一點是引用既有說明。
- **兩條旁路之間的不一致**:`_BtTails` 用賦值,`_BtReasons` 用建構參數。
- **接手的人會猜錯的地方**:新增第三個呼叫端時,要選哪一條旁路,沒有判準。
- **提醒編排者**:`_BtReasons` 只為了帶快取而新增,另一條路是讓合約測試閘外層改傳 `_BtTails`。但那會讓 `_run_bound_tests` 開始填 tails,改變行為。這是取捨,不是疏漏。
歸因:有證據的修復回歸(修前 `_run_bound_tests` 一律 `_ModuleCmdCache()` 自建,沒有任何旁路帶快取,見 4f8a22b 的 `plan, jobs, coll_cache, mc_cache = [], {}, {}, _ModuleCmdCache()`)

## ⚠ 交編排者(不計入 finding)

- `_canon_caseless` 與檔內另外幾處「NFC 再 casefold」找名字的寫法分開存在:
  - `scripts/lumos:37497`(列目錄找真實拼法)
  - `scripts/lumos:30089`、`30103`、`30117`
  - `scripts/lumos:73382`(`_drift_c4_dir_key`)
- `_module_cmds_disk_issue` 的新說明寫「要改『Unicode 寫法怎麼比』時,這裡與上面三支是分開的四處」,漏了上面這幾處,所以實際是更多處。
- 新的比對法在正確性上較好(已實測),差異是有理由的。但專案裡沒有既有做法能對,也沒有統一入口。
- 要不要把這幾處收斂到 `_canon_caseless`,是設計取捨,我不硬判。

總結:不對齊共 2 條,其中 major 0 條
