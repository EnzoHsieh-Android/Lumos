severity: major

# 設計審第 3 輪 架構對齊審查報告(效能假設檔與查詢預算)

**對照基準**:`/Users/enzo/harness/lumos-csharp-perf-assume` 的 HEAD 458529db2。檔案行號以這個工作樹為準,可能和計劃寫的主線 1de82654f 有位移。所有檢查都是唯讀,我沒起容器,沒動 repo 檔案。

## 四問

### 1. 分層與依賴方向:大致對齊,有兩處依賴沒講清楚
- **位置對齊。**
  - 新指令放進 `scripts/lumos` 這支單檔主程式,和 `_compose_metrics_mode`(`scripts/lumos:49381`)、`_macrobench_mode`(`scripts/lumos:50489`)同一種做法。
  - 子指令用 argparse 巢狀註冊,先例是 `android-e2e`(`scripts/lumos:93556`)。
  - 資料檔放 `.lumos/`,對應 `macrobench.json`(`scripts/lumos:49616`)。
  - 沒有任何閘或掛鉤反過來呼叫它,方向正確。
- **不對齊的地方:**
  - 計劃說的「找外部工具、強制結束、嚴格 JSON 讀法、清理函式」都是「沿用既有」,但沒有逐一點名函式。
  - 這些函式的名字都帶別的領域:`_lint_wt_resolve_tool`(`scripts/lumos:47334`)、`_kill_proc_group`(`scripts/lumos:29480`)、`_secinv_json_loads`(`scripts/lumos:7694`)、`_secev_loads`(`scripts/lumos:9098`)。
  - 計劃也沒說要不要像 `_out_clean` 那樣改成「底層共用」(`scripts/lumos:22859-22867` 的 docstring 記了 macrobench 往上呼叫 e2e 專屬函式被架構席點名,後來才補成共用)。見 F4。
  - 中斷與訊號處理沒說要用哪一套。見 F1。
  - 計劃用了「一個模式函式」的說法,也沒交代 vault-free 的分派位置。見 F5。

### 2. 命名與錯誤處理:大致對齊,三處有差
- **對齊的部分:**
  - `--repo` 和 `--json` 的寫法同 `scripts/lumos:93541-93553`(`dest` 按指令命名、`as_json`)。
  - 結束碼 0/2 同 macrobench。
  - 「擋下:」走單一出口 `_say_block`(`scripts/lumos:22869`),寫到標準錯誤。
  - 外來名字走 `_out_clean(v, 120)`,截斷後最長 121 字,和計劃寫的一致(`scripts/lumos:22859-22867`)。
  - 沒有假設檔時印一行說明並回 0,同 macrobench 的沒接設定行為。
- **不對齊的部分:**
  - 版本鍵叫 `format`,見 F6。
  - `--json` 的 `findings`、`code` 結構,見 F7。
  - 沒有假設檔時,`check`、`budget`、`calibrate` 加 `--json` 的標準輸出沒寫明,見 F7。

### 3. 第二種做法:一處未交代的做法,兩處交代得不完整
- **工具第一次連資料庫(經由 `psql`)。**
  - `scripts/lumos` 裡沒有任何 `psql` 呼叫,只有 `scripts/lumos:43807` 的一條正則。
  - 這一項有決策 d1,有〈舊否決比對〉,舊筆記 `Projects/Macrobenchmark退步提醒_計劃.md:87-88` 也已標作廢並拆行,還說明了跟舊否決的差別。這一項對齊。
- **開子程序並用管線邊讀邊數。**
  - 範圍 12 自己承認是新寫的,理由也講了(既有做法限制的是寫檔大小)。
  - 但鄰居(`_kill_run` 在 `scripts/lumos:29503-29540`、`_lint_spawn` 在 `scripts/lumos:47381-47420`)都是「輸出接暫存檔、收尾再截」。
  - 計劃沒回答為什麼不用同樣的暫存檔加檔案大小上限。見 F2 和 ⚠2。
- **訊號與中斷處理。** 計劃只描述行為、沒說用哪套,是未交代的第二種做法。見 F1。
- **十進位精確比較。** `scripts/lumos` 沒有任何 `Decimal`,這是新做法。理由(0.7 乘 3)有講,所以不算缺理由,但和嚴格讀法的銜接沒寫。見 F3。
- **新的 `--json` 外殼。** 見 F7。計劃把它歸類成「不是新做法」,這個歸類不成立。
- SQLite 只在測試用,是標準庫,沒問題。

### 4. 落點:合理
- `Systems/效能假設檔` 是新節點,確認目前不存在。
  - 它管指令和檔案格式,對應鄰居各自獨立的 `macrobenchmark-adapter`(17 KB)、`compose-metrics-adapter`(4 KB)。這個切法對齊。
  - `about_code` 列 `scripts/lumos`,和 `macrobenchmark-adapter` 的列法一樣。
- `Systems/csharp規則包` 現在 35,391 位元組、149 行,`about_code` 約 40 個檔。
  - 它的 responsibility 已經把技能文件的各節逐節點名(〈效能證據怎麼留〉等),所以三節新技能節「各階段補一句責任描述」和既有慣例一致。
  - 新增的內容沒有超出「C# 技能文件的節」這個範圍,拆成兩個落點合理。
- 唯一留給編排者的疑慮是技能節放在 `csharp-idioms` 是否合適,見 ⚠1。

## Findings

### F1 訊號與中斷處理:計劃描述的是既有的兩段式處理,卻沒說沿用,也沒處理登記問題
severity: major
blocking: 是
引句:「逾時、Ctrl-C、收到終止或掛斷訊號、中途出例外,都先收掉子程序再離開;收尾中再收到一次訊號就直接結束,不卡住。」
file: `scripts/lumos:82765`(`_situation_rule_signals`,`scripts/lumos:48911`、`scripts/lumos:82859`、`scripts/lumos:82988`、`scripts/lumos:86756`、`scripts/lumos:88492` 都在用)
file: `scripts/lumos:82747`(`_situation_rule_force_exit`)
file: `scripts/lumos:29496`(`_KILL_RUN_LIVE`)
file: `scripts/lumos:46438`(`_lint_wt_on_term`)

- 敘述:
  - 計劃寫的行為(SIGTERM、SIGHUP、Ctrl-C、第一個收尾、第二個強制離開)和 `_situation_rule_signals` 的 docstring 幾乎逐字相同。
  - 這套已有五處以上的呼叫端,另外 `_lint_wt_on_term` 是只管 SIGTERM 的第二套,計劃沒說選哪一套。
  - 範圍 12 只寫「找執行檔與強制結束沿用既有的兩支」,訊號處理不在這兩支裡,讀者會當成又一套新寫的。
- 危險的細節:
  - `_situation_rule_force_exit` 第二個訊號只會收 `_KILL_RUN_LIVE` 裡登記的程序。
  - 新開的 `psql` 子程序如果沒登記,第二次訊號之後會留下孤兒子程序。伺服器那頭語句逾時 5 秒會停,但工具這頭沒收。
  - 預設的提示字串和強制離開訊息(`_SITUATION_RULE_KILL_HINT` 與 `_SITUATION_RULE_KILL_FORCE`)是殺傷力驗證專用的,要像 lint-new 那樣自己傳。
  - 計劃寫「結束碼只有 0 與 2」,但中斷時回幾沒寫。
  - 這支指令不接推送閘,先例 lint-new 為了避開閘的「2 就放行」才用 130,所以不必照抄,但計劃要寫清楚。
- 建議(只講方向):在範圍 12 明寫沿用 `_situation_rule_signals`,並寫明子程序登記進 `_KILL_RUN_LIVE`、提示字串、中斷時的結束碼。

### F2 子程序描述不準確:說的函式其實不等子程序收掉,鄰居的開法慣例也沒帶
severity: minor
blocking: 否
引句:「工具這頭:子程序 20 秒沒結束就強制結束它;標準輸出讀到 64 MiB 就不再讀、強制結束子程序」
file: `scripts/lumos:29480-29494`(`_kill_proc_group` 只送 SIGKILL,不等待)
file: `scripts/lumos:29531-29533`(呼叫端自己接 `proc.wait()`)
file: `scripts/lumos:47408`、`scripts/lumos:29524`(鄰居的開法:`start_new_session=True`、`stdin=DEVNULL`、`env=_choice_shard_scrub_env()`)

- 範圍 12 把 `_kill_proc_group` 描述成「結束整個程序群組並等它收掉」,實際它只殺不等,等待是呼叫端另外接的。照字面實作會漏掉等待,條款 S35 要求「已經收掉」就會對不上。
- 計劃沒寫鄰居都有的三件事:新 session(讓整組殺有效)、`stdin=DEVNULL`、清掉 `LUMOS_CHOICE_SHARD*` 環境變數。
- 計劃沒寫標準輸出與標準錯誤兩條管線怎麼同時排空。`communicate()` 會無上限緩衝,所以需要另一種讀法,但計劃沒說用執行緒還是 selectors。

### F3 嚴格 JSON 讀法沒點名,而且和「十進位精確比較」對不起來
severity: minor
blocking: 否
引句:「JSON 用既有那支嚴格的讀法(同一層有重複的鍵、非有限值都拒絕)」
file: `scripts/lumos:7694-7708`(`_secinv_json_loads`)
file: `scripts/lumos:9098-9111`(`_secev_loads`)
file: `scripts/lumos:51274`(`_e2e_load_json`)

- 「既有那支」其實有三個候選,能力不同。
  - `_secinv_json_loads` 只拒重複鍵和非有限值。
  - `_secev_loads` 再加深度上限。
  - `_e2e_load_json` 加大小上限、深度上限和字元清理,但它不拒重複鍵。
- 範圍 14 要求「大小比較與乘除一律用十進位精確數」,也要求分辨 `5.0`、`2e6` 這種寫法。
  - 這兩支嚴格讀法都沒有 `parse_float` 參數,讀進來已經是浮點數。
  - 浮點數轉 Decimal 可能留下二進位誤差,例如 0.7。
  - 要滿足計劃自己的 S17 那列,必須擴充既有函式或另外包一層,計劃沒說。
- 建議:點名要用哪一支,並寫明怎麼取得 Decimal。

### F4 跨領域借用函式,沒有說明
severity: minor
blocking: 否
引句:「找執行檔與強制結束沿用既有的兩支。」
file: `scripts/lumos:47334`(`_lint_wt_resolve_tool`,docstring 是「工作樹模式的檢查工具」)
file: `scripts/lumos:22859-22864`(先例:`_out_clean` 為了跨領域共用而改寫 docstring)

- 計劃要依賴的函式屬於 lint、choice-kill 和安全證據三個領域,名字和 docstring 都沒有「底層共用」的宣告。
- 先例是 macrobench 往上呼叫 e2e 專屬函式,被架構席點名後改成共用。這份計劃還沒有「改 docstring 與那幾支的家」的步驟。
- 建議在〈落地順序〉寫明點名這幾支,並同步更新它們的說明。

### F5 分派寫法與 vault-free 位置沒交代
severity: minor
blocking: 否
引句:「程式放進主程式那一支,跟既有的效能轉接同一種寫法(一個模式函式、由主入口分派)」
file: `scripts/lumos:53052`(`_android_e2e_dispatch`)
file: `scripts/lumos:93992-93996`(vault-free 指令在 `find_vault` 之前分派,`find_vault` 在 `scripts/lumos:94126`)

- 計劃有四個子指令、五種來源,不像 compose-metrics 或 macrobench 是單一函式。最近的先例是 `android-e2e` 的 dispatch 加巢狀 argparse。「一個模式函式」的說法對不上。
- compose-metrics 的 Systems 筆記把「vault-free(dispatch 置 find_vault 前)」列為關鍵設計。這份計劃的消費專案 C# 後端未必有圖譜,但計劃沒寫分派位置。

### F6 版本鍵名用 `format`,和既有慣例不同
severity: minor
blocking: 否
引句:「`format`(必填,目前只認整數 1)、`engine`(必填,目前只認 `postgresql`,別的值是格式錯)、`engine_major`」
file: `scripts/lumos:49933`、`scripts/lumos:38583`、`scripts/lumos:43142`(既有檔用 `"version": 1`)
file: `scripts/lumos:8705`、`scripts/lumos:9235`(安全證據用 `schema_version`)
file: `scripts/lumos:9128`、`scripts/lumos:10895`(`format` 在現有程式裡是字串,指證據格式 sarif、junit 等)

- 既有的版本欄叫 `version` 或 `schema_version`,而 `format` 已經是「格式種類」的字串。
- 計劃用 `format: 1` 加 `kind` 的組合,同一個鍵在 repo 裡有兩種語意。
- 計劃只引 Protocol Buffers 當依據,沒有說為什麼不用鄰居的鍵名。

### F7 `--json` 的新結構被說成「不是新做法」,而且有兩處沒寫清楚
severity: minor
blocking: 否
引句:「不是新做法,是照既有同類指令補齊原本沒寫的。」
file: `scripts/lumos:49392-49402`(compose-metrics 沒設定時回固定鍵的空骨架)
file: `scripts/lumos:50530`(macrobench 結果字典「鍵固定」的注解)

- 鄰居的 `--json` 是一個平的結果字典,沒有 `format`/`kind`/`findings` 外殼。
- 計劃新定義了 `level`/`code`/`subject`/`message` 的 `findings` 清單。
- 這是新做法,只有 `--repo`、`--json` 這兩個旗標名是沿用。
- 計劃沒有列出 `code` 的清單,也沒有條款綁它。「一種情況一個代號」要靠實作者自己發明。
- 沒有假設檔時,`check`、`budget`、`calibrate` 加 `--json` 的標準輸出沒有寫明。
  - 鄰居的做法是回固定鍵的 JSON。
  - 計劃只在 S46 列了 `profile --source assumptions` 這一個空輸出的情況。

### F8 舊否決比對只對到「不選」那半句
severity: minor
blocking: 否
引句:「記了一筆否決:不仿 Android 的基準比對做一支讀 BenchmarkDotNet 結果檔的比對。」
file: `docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:87`
file: `docs/lumos-toolchain-knowledge/Projects/CSharp效能證據_計劃.md:194`

- 既有 WHY 的主句是「第 5 層的效能只在技能檔寫〈效能證據怎麼留〉一節,不建 BenchmarkDotNet 或 k6 的比對工具」。已裁定 1 也寫「只寫技能節」。
- 這份計劃新增 `lumos perf-assume` 指令,「只在技能檔」這個前半句落地後就不成立了,而那一行還綁著測試 `t_csharp_idioms_perf_evidence_section`。
- 〈舊否決比對〉只引了「不選」那半句並說不衝突,沒處理主句。
- 對照 Macrobenchmark 那條已經做了標作廢並拆行(`Projects/Macrobenchmark退步提醒_計劃.md:87-88`),這裡沒有對應的步驟。

## ⚠ 交編排者(鄰居本身不一致或計劃沒有可對的先例)

1. **技能節放哪。**
   - Android 的效能證據在獨立技能 `lumos-android-evidence`(`skills/lumos-android-evidence/SKILL.md`,174 行),C# 上一份計劃放在 `csharp-idioms`。
   - `csharp-idioms` 已有 475 行、50 KB,而且 frontmatter 自稱「通用不變量層」、「框架選擇不在此裁」(`skills/csharp-idioms/SKILL.md:3`)。
   - 本計劃要加的〈造一個有鑑別力的測試資料庫〉和〈拿實測校正假設檔〉是 PostgreSQL 專屬的建角色、墊檔步驟。
   - 沿用上一份計劃的做法可以,但這是兩邊慣例不同,請編排者裁。
2. **管線 vs 暫存檔。** 鄰居是暫存檔加收尾截斷,計劃選管線邊讀邊數。理由站得住,但沒對比方案,而且既有的 `_lint_wt_fsize_cap`(`scripts/lumos:47367`)是寫死的常數,要通用化才能套用。這點只有編排者能裁要不要在計劃裡寫一句取捨。
3. **資安護欄登記。**
   - 專案規則說「碰對外呼叫」就要先登記資安護欄,`lumos security list` 目前沒有任何登記(`registration_complete: false`)。
   - 計劃的〈實務隱患〉列了對外連線,但沒說要登記還是明確不登記。
   - 這個倉庫是工具鏈本身,規則是否適用要由編排者判。
4. **匯出檔放哪。** 計劃留給技能節自己建議資料夾名。既有慣例是 `.lumos/artifacts/<棧>/`(`scripts/lumos:50678`),但我沒找到它進忽略清單的機制,不確定是否為通則。

不對齊共 8 條,其中 major 1 條

**容器**:本審沒有起過任何容器或映像,不需要移除。
