severity: minor

固定席說明:這次有收到「lumos 自動附加」的三個節點與落點現況。我另外自己讀了三篇的 responsibility 與大小,也讀了 `Systems/lumos-cli-read`、`Systems/lint-declaration-health` 對照。

總評:沒有「第二種做法」,也沒有跨層直呼。鄰居裡沒有任何一支會往下列模組或建置根,所以新增 `_gradle_tree_scan` 不算另寫一支。不對齊的地方都是命名、提醒寫法、落點歸屬,結構是對的。

## 第 1 問 分層與依賴方向:對齊(附 7 項小差異)

- 呼叫方向跟鄰居一樣:新掃描只往下呼叫葉子判斷,初始化與健檢再呼叫掃描,掃描不回頭叫初始化或健檢。
  - 掃描用到的 `_stack_scan_skip`、`_gradle_has_settings`、`_gradle_has_build` 都是既有葉子函式。file: `scripts/lumos:44531`、`scripts/lumos:95837`、`scripts/lumos:95831`
  - 對照 `_android_build_texts` 的 `nested_roots` 那一半,同樣只呼叫 `_gradle_has_settings`。file: `scripts/lumos:50848`、`scripts/lumos:50870`
- 走訪規則跟既有走訪一致:`os.walk(followlinks=False)`、略過 `_stack_scan_skip` 與 `.` 開頭資料夾、第 `max_depth` 層自己會被看。file: `scripts/lumos:50848`
  - 層數上限 6,跟 Android 現成檢查提醒「離專案根六層的總上限」(`2 * max_depth`)同量級。
  - `_stack_ext_counts` 也是自己內嵌一份 `os.walk`,沒有共用走訪器,所以新掃描再內嵌一份是同一種寫法。file: `scripts/lumos:44547`
- 初始化改成「Android 判斷改看平台根」,跟 lint-declaration-health 已記的決定一致:初始化與選指令擋 test 任務那兩處「從給的資料夾起算三層」。file: `scripts/lumos:44784`
- 計劃沒寫新函式放在檔案哪一段。依鄰居慣例,掃描該放在 `_gradle_*` 那一塊(`_gradle_build_dirs_fs` 附近),`_init_gradle_root` 放在 `_init_*` 那一塊。檔內前向呼叫是常態:`_init_android_probe` 在 44784,它呼叫的 `_android_build_texts` 在 50848。file: `scripts/lumos:95845`、`scripts/lumos:44796`

## 第 2 問 命名與錯誤處理:大體對齊,有 7 條小不對齊

對齊的部分:
- `_init_gradle_root`、`_doctor_android_setup_lines`、`_ANDROID_MODULES_NOTE`、`_ANDROID_ROOTS_NOTE` 的命名都落在既有家族。file: `scripts/lumos:5257`、`scripts/lumos:44700`
- 讀不了就回空結果、不丟例外,跟 `_init_cs_ambiguous` 的 `except OSError: return []` 一樣。file: `scripts/lumos:44713`
- 提醒行用 `_esc_clean(..., _DOCTOR_LINE_MAX)`,跟 S19、S20、S22 一樣。file: `scripts/lumos:3828`、`scripts/lumos:5257`
- 段裡出例外時照 S22 的 `warn_soft` 印例外類別名,不印綠勾。file: `scripts/lumos:3863`
- 不寫帳,跟 S17 到 S22 一樣。

### 不對齊

**1.**
severity: minor
blocking: 否 — 只是名字會讓人猜,結構沒錯。
引句:「新函式 `_gradle_tree_scan(root, max_depth=6, max_modules=200)`,回一個字典:」
- 鄰居裡 `tree` 指提交樹:`_gradle_tree_present`、`_e2e_gate_tree`。
- 在檔案系統上查的那一支慣例後綴是 `_fs`:`_gradle_build_dirs_fs`。
- 這支是走檔案系統卻叫 `tree`。
- file: `scripts/lumos:95758`、`scripts/lumos:95845`

**2.**
severity: minor
blocking: 否 — 鄰居本身就有兩種寫法,只是這支用了其中一種。
引句:「每項是相對 `root` 的路徑(用 `/` 分隔;`root` 自己寫成 `"."`),照字串排序。」
- `_gradle_*` 家族把根寫成空字串:`_gradle_root_of` 說「沒有回空字串,代表 git 根」,`_gradle_build_dirs_fs` 回的集合「不含根」。file: `scripts/lumos:95817`、`scripts/lumos:95845`
- 設定與初始化那一側寫 `"."`。
- 新函式夾在兩邊中間,又多一個以 `"."` 當鍵、但 `roots` 裡沒有 `"."` 的情形(沒有建置根時,模組記在鍵 `"."` 底下)。

**3.**
severity: minor
blocking: 否 — 沒指定何時掃,可能每次初始化都多走一次整棵樹。
引句:「新函式 `_init_gradle_root(root, scan)` 回相對路徑:」
- 鄰居的做法是「不帶參數的惰性探針」:`_init_android_probe`、`_init_cs_probe` 都是第一次叫才掃、之後沿用,`_init_run_cmd` 也收的是探針。file: `scripts/lumos:44730`、`scripts/lumos:44784`、`scripts/lumos:44774`
- 這裡直接收一個已算好的 `scan`,沒說是惰性。
- Python、C# 專案根本用不到掃描,應該同樣只在 `kotlin-junit` 或 `java-junit` 平台才掃。

**4.**
severity: minor
blocking: 否 — 只差提醒的強度。
引句:「兩個以上時,說明欄多接一句(新常數 `_ANDROID_ROOTS_NOTE`)」
- 這是「工具不挑」的情形,對應 C# 挑不出方案檔。C# 那邊除了說明欄,還由 `_init_cs_warn` 在終端印一行 `⚠`。file: `scripts/lumos:44751`
- 這裡只寫進 JSON 說明欄,終端沒有提醒。
- 而且這種情形下平台根仍是 `.`、指令是不帶佔位的 `./gradlew test --tests`,不會被事前檢查或健檢 a 抓到,比 C# 更安靜。

**5.**
severity: minor
blocking: 否 — 同一件事的寫法不同。
引句:「候選最多列五個,超過五個時在第五個後面接」
- 鄰居上限是 8,字樣是「等 N 支」。
- 鄰居的檔名會先過 `_kill_esc(n)[:80]` 再放進 JSON 說明欄。這裡沒寫跳脫與截長。
- file: `scripts/lumos:44741`、`scripts/lumos:32805`

**6.**
severity: minor
blocking: 否 — 三處各寫一份字面,漂移風險低但有。
引句:**佔位字沒換**:`run_cmd` 含 `YOUR_MODULE`
- C# 有常數 `_CS_SKELETON_PLACEHOLDER`。file: `scripts/lumos:44707`
- Android 的 `YOUR_MODULE` 目前散在 `_ANDROID_SKELETON_RUN_CMD` 與 `_situation_rule_android_cmd_problem` 的 `"YOUR_MODULE" in cmd`。file: `scripts/lumos:44699`、`scripts/lumos:95896`
- 健檢 a 再加一份字面,就有三處。
- 建議補一個同款常數,三處共用。

**7.**
severity: minor
blocking: 否 — 只是少了一道守門。
引句:新函式 `_doctor_android_setup_lines(repo_root)` 回要印的行;
- 計劃沒寫 `repo_root` 是 `None`(圖譜不在 git repo 底下)時怎麼辦。
- `run_doctor` 裡 `repo_root` 會是 `None`:file: `scripts/lumos:2773`。S3 的鄰居先擋掉:`_profile_stack_mismatch` 開頭 `if not root: return []`、`_config_left_blank` 開頭 `if not root`。file: `scripts/lumos:44583`、`scripts/lumos:44651`

## 第 3 問 第二種做法:沒有引入第二種做法

- **列模組的函式:不算第二種。**
  - 既有的 Gradle 函式全是「給一支檔、往上找」,沒有一支往下列。
  - `_android_build_texts` 走一遍樹但回的是建置檔文字,不回資料夾。file: `scripts/lumos:50848`、`scripts/lumos:95749`、`scripts/lumos:95845`
  - 判斷建置檔、設定檔都重用了既有的 `_gradle_has_build`、`_gradle_has_settings`。
- **骨架裡放不生效的鍵:有先例。**
  - `_推測`、`_請先確認`、`_請自己填`、`_這個猜得很弱`、`_說明` 都是底線開頭、`load_platforms` 不讀的鍵。file: `scripts/lumos:44796`
  - 新的 `_module_cmds_骨架` 值是字典而不是字串,形狀有點新,但機制相同。
- **說明欄接句子:對齊。**
  - 一樣是 `note += 常數`,一樣用有佔位字的指令字面判斷要不要接。file: `scripts/lumos:44858`
- **健檢新段的資料來源:跟鄰居不是同一類,但有先例。**
  - S17 到 S22 讀筆記圖譜,新段讀設定檔與檔案樹。
  - 同樣讀設定與檔案樹的是 S3(`_profile_stack_mismatch(repo_root)`),所以不算新花樣。見下面 ⚠3。
- 另有兩個落在第 2 問的小項:第 5 條(inline 偵測單元測試資料夾)與第 7 條(`_init_*` 被健檢呼叫),見下面第 3 問補充的兩條。

### 補充不對齊(屬第 1、3 問交界)

**8.**
severity: minor
blocking: 否 — 同一個判斷有現成的相鄰函式,只是沒放進去。
引句:`src` 底下有一個資料夾的名字被 `_srcset_name_kind` 分成本機測試
- `_gradle_android_evidence` 在 `_gradle_*` 那一塊做幾乎同一件事:列模組的 `src/`、用 `_srcset_name_kind` 找裝置測試資料夾。file: `scripts/lumos:95674`
- 計劃把「模組有沒有本機測試資料夾」直接寫在健檢函式裡。
- 比較順的是在它旁邊加一支 `_gradle_*`,健檢只呼叫它。
- 目前全檔沒有既有函式能判「有本機測試資料夾」,所以不算第二種做法。

**9.**
severity: minor
blocking: 否 — 健檢第一次呼叫 `_init_*` 家族的函式。
引句:`_init_android_probe(平台根)` 說是 Android
- `_init_android_probe` 目前只有初始化呼叫。file: `scripts/lumos:44784`、`scripts/lumos:44814`
- 同一個判斷在非初始化處是直接 `any(_KT_BUILD_ANDROID.search(b) for b in _android_build_texts(...))`,例:`_gradle_blocked_tasks`、`_gradle_module_android`。file: `scripts/lumos:95706`、`scripts/lumos:95694`
- 健檢 c 照後者寫,不必借 `_init_` 開頭的函式。

## 第 4 問 落點合不合理:大體合理,健檢新段的家沒講清楚

- **`Systems/gradle模組認法`:合理。**
  - 33 KB、14 行摘要,三篇裡最小。
  - 「從檔案位置認出模組」「不讀 settings 內容」都涵蓋新掃描。
  - 但 responsibility 只寫「往上找」,實作時要補上「往下列出」,否則範圍字面不含它。
- **`Systems/test-profile-multiplatform`:合理,有條件。**
  - 48.6 KB、29 行。載入端的事實(不生效的底線鍵載入時不讀、`module_cmds` 載入結果)屬它。
  - 骨架怎麼產出的敘述該放 lifecycle,別兩邊各寫一份。
- **`Systems/lumos-cli-lifecycle`:初始化部分合理。**
  - 50.9 KB、39 行,三篇裡最大,管 7 支檔。
  - 它已經有三條初始化骨架的 WHY,新增平台根與模組骨架屬它的範圍。
  - 不需要另開一篇。全庫最大的節點是 200 KB,這三篇都還在中段。

## ⚠ 交編排者(鄰居本身不一致,不硬判,不計入下面的條數)

**⚠1 「建置根」與「模組」的定義變成多個變體。**
- 計劃定義的建置根是「直接放著設定檔的資料夾」,並把 `buildSrc` 整個排除。
- 既有的 `_gradle_build_roots` 把 `buildSrc` 當建置根,`_gradle_module_dirs` 把建置根也算進模組。file: `scripts/lumos:95802`、`scripts/lumos:95825`
- 計劃的〈依據來源〉又寫「模組 = 直接放著建置檔的資料夾,工具既有的認法」,但新掃描另外排掉 `buildSrc`、巢狀建置根的模組、根自己。
- 鄰居本來就有「各用途各一種」的前例(`_gradle_module_dirs` 標「★只給那道用★」),所以不判 major。
- 需要編排者裁:新掃描要不要在 `Systems/gradle模組認法` 明寫成第三種變體並標用途。

**⚠2 健檢新段的家。**
- 計劃的 `lands_in` 把「健檢新段」列在 `Systems/lumos-cli-lifecycle`。
- 但它的 responsibility 不含健檢,只列安裝、更新、初始化、拆除。
- 健檢主體歸 `Systems/lumos-cli-read`(74 KB,`run_doctor` 的家)。
- Android 相關的健檢提醒(A1 到 A3)歸 `Systems/lint-declaration-health`,上一批同類計劃就是落在它。
- 另一方面,lifecycle 已經收了一條關於健檢技術棧對照的 WHY(`.kts` 不算),所以也不是完全沒先例。
- 建議二選一:把健檢段的敘述放 `lumos-cli-read`,或在計劃寫明為什麼放 lifecycle。

**⚠3 健檢新段的對照鄰居。**
- 計劃的〈依據來源〉引的是 `_doctor_plan_sources_lines`(讀筆記)。
- 資料來源最像的是 S3 的 `_profile_stack_mismatch(repo_root)` 與 `_config_left_blank(repo_root)`(讀設定檔加檔案樹)。file: `scripts/lumos:3030`、`scripts/lumos:44583`
- S3 比 S17 到 S22 老:用 `_soft_list` 最多列 8 條、會寫 `gov_events`。新段選了新鄰居的寫法(不寫帳、`warn_soft` 預設上限)。
- 不是缺陷,但依據來源沒提 S3,後來的人會問為什麼不併進 S3。

不對齊共 9 條,其中 blocking 0 條
