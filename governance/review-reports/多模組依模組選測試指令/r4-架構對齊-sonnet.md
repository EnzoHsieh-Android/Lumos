severity: minor

審查範圍:凍結副本 r4-snapshot.md,對照 `scripts/lumos` 與六篇落點節點。沒有附加的目標架構段,只有「lumos 自動附加」的圖譜節點段,已照它對照。

## 發現

### F1 原因旁路混進非 C# 的碼,C# 專用命名沒跟著改
severity: minor
blocking: 否
引句:「值是 `module-cmds` 的那幾支先分到另一個集合、從 C# 那本拿掉」
file: `scripts/lumos:87669`(`_run_bound_tests` 的說明寫 reasons 是「C# 綁定證不出與判紅的原因碼」,填的那一端 87810 也只在 `_cs` 時填)
file: `scripts/lumos:88096`(外層 `_cs_why`)、`scripts/lumos:88120`(`_bound_cs_event_extra` 會把旁路裡每個碼都寫成 lang csharp)、`scripts/lumos:88166`(`cs_reason_codes`)

- 外層已有原因旁路,所以沿用它、不再另寫標記開頭比對,這個理由成立。專案裡沒有「先填進同一本、外層再分出來」的鄰居。
- 鄰居是 `_BtTails` 上掛 `noresult` 與 `cs_ran`(87651),由填的那一端分兩本。合約測試閘傳的是一般 dict、拿不到這兩本(87675 寫明),所以設計守住簽名不動,站得住。
- 代價是旁路的定義從「C# 專用」變成「兩種語言混用」,而 `_cs_why`、`cs_reason_codes`、`_bound_cs_event_extra` 的說明與名字都還寫 C#。任何新增的讀 `_cs_why` 的人忘了先分流,就會把 `module-cmds` 當 C# 寫進帳。
- 建議:實作時一併改 `_run_bound_tests` 的 reasons 說明,寫明現在收兩種碼,並把先分流的規定寫進外層註解。

### F2 `module_gap` 公開欄位的露出方式跟鄰居不一致
severity: minor
blocking: 否
引句:「`--json` 的結果列會帶出這個欄位」
file: `scripts/lumos:31968`(`--json` 輸出會濾掉 `_logged`、`_weak_why`、`_compile_err`、`_ran_solo`、`_cs_why`)
file: `scripts/lumos:31951`(`result_out` 的列才把內部旗標抄成不帶底線的 `compile_error`、`cs_why`)
file: `scripts/lumos:91060`(`_situation_rule_kill_advice` 依 `compile_error` 換句子)

- 結果列上「只給下游讀」的旗標,慣例是結果列用底線開頭,再抄進 `result_out` 的列。
- 設計把 `module_gap` 做成公開欄位並進 `--json`,跟 `_compile_err` 與 `_cs_why` 的處理不同。`weak`、`flaky_risk` 雖是公開欄位,但它們是判定語意,不是給下游的暫時旗標。
- 設計沒寫 `result_out` 的列要不要抄這個欄位,而人裁讀的正是那份。
- `_situation_rule_kill_advice` 依旗標換句子,跟 `compile_error` 的寫法一致。人裁印訊息多接一句常數,跟既有接 `cs_why` 一致。
- 兩句常數的命名:既有提示常數是 `_…_HINT`,例如 `_SITUATION_RULE_KILL_HINT`(90868)。但 `_situation_rule_kill_advice` 現有的句子都是內嵌字面。照 `_…_HINT` 命名成常數沒有衝突,只是設計沒給名字。
- 建議:要嘛改成底線欄位加 `result_out` 抄一格,要嘛在註解寫明為什麼要公開給 `--json`。

### F3 快取字典混放兩種鍵,而且「同一份索引」的說法不精確
severity: minor
blocking: 否
引句:「用的是同一份,兩邊看到的檔一樣」
file: `scripts/lumos:28039`(`_classify_one` 的 `methods_for` 來自 `discover_test_methods`,7783)
file: `scripts/lumos:34399`(`_platform_name_files` 是殘留索引、紅燈版、涵蓋報告用的另一支掃描)
file: `scripts/lumos:16482`(`_redbase_find_one` 把索引存進 `idx[plat]`,掃描丟 `OSError` 等時退成空字典)
file: `scripts/lumos:87626`(`_name_collision_reason` 的快取鍵是 `(str(root), profile 名)`)

- `_platform_name_files` 與 `discover_test_methods` 是兩支平行的掃描,不是同一份。
- 兩者唯一的差別是字串標題型語言會多濾一次 `_test_name_ok`。表只收 Gradle profile,所以實際上沒有差,但設計裡那句話不成立。
- 用 `_platform_name_files` 本身是對的,它已有三個呼叫端。設計該寫的是「跟殘留索引同一份」。
- 快取鍵的形狀(絕對根字串打頭的元組)跟鄰居一致。
- 設計把「測試名到檔」索引與資料夾查詢結果放進同一本字典。鄰居都是一種用途一本(`coll_cache`、`idx`)。
- 設計也沒寫索引掃描丟 `OSError` 時怎麼辦,鄰居是吞掉並退成空字典。
- 建議:改正那句說明,索引與資料夾查詢各用一本,或鍵加種類標記,並寫明丟例外時的處理。

### F4 人裁印訊息那兩句沒有落點
severity: minor
blocking: 否
引句:「寫分組鍵、模組欄、同名拒跑、`--keep-worktree` 留的樹會變多、`module_gap` 欄位,連回主說明」
file: `docs/lumos-toolchain-knowledge/Systems/棧別提問表態閘.md:86`(情境題人裁 `lumos situation-rule` 的 WHY 住在這篇)
file: `docs/lumos-toolchain-knowledge/Systems/guard-kill.md:8`(責任欄只說它是人裁的判法,不含人裁印訊息)

- 同步清單把 `module_gap` 欄位放進 guard-kill,但人裁印的空窗期句子與 `_situation_rule_kill_advice` 的換句沒有被分到任何節點。
- 六篇 `lands_in` 都不含人裁的家。
- 建議:加一條指向 `Systems/棧別提問表態閘`,或在 guard-kill 的 WHY 明寫「這兩句的家在哪」。

## 四問

1. 分層與依賴方向:對齊。
   - `load_platforms`(7031 一帶)向上叫 Gradle 認法與實機驗收區的路徑檢查,確實是新依賴。鄰居 `_platform_compile_flag`(6972)同樣在載入器裡叫選擇點的 Gradle 判斷,設計也寫了理由,所以不算跨層直呼。
   - `_gradle_build_dirs_fs` 的命名與 `_gradle_build_dirs_at` 成對,對齊。
   - `_GRADLE_SETTINGS_NAMES` 與 `_ANDROID_SCAN_NAMES`(47388):常數定義一次、既有常數改成組出來,沒有第二套。
   - 不對齊:F1(原因旁路的語意被改寬)、F3(索引的說明)。

2. 命名與錯誤處理:大致對齊。
   - 鍵的錯誤訊息自己組、只用 `_e2e_relpath_err` 回的「合不合」:對齊。
   - 該函式有三個分支會把鍵原文整串帶出(54538 起),設計的顧慮屬實。
   - Unicode 比對專案已有 `nfc()`(455)。實作時請用它,不要另寫 `unicodedata.normalize`。
   - 規格閘逐支判定多認一個標記:對齊,17227 本來就是 `startswith((_NAME_COLLISION_TAG, _BOUND_CS_TAG))` 的元組寫法,多一個進去即可。
   - 推送前重跑(`_spec_gate_push_one`,18483)改用開頭比對,理由我查證成立:
     - 該處的 `_ENV_MISSING_WHYS` 是整句常數集合(87198)。
     - 撞名與 C# 的帶變數句子不在集合裡,所以照舊記漏網;表有錯那句也放不進去。
     - 判成「設定打錯字不是審查漏掉的洞」合理。不算違規,只需照設計把理由寫進註解。
   - 不對齊:F2。

3. 有沒有引入原本沒有的第二種做法:沒有 major。
   - `module_cmds_error` 記在資料裡、不丟 `ValueError`,是新的處理方式。設計明寫理由:載入例外在合約測試閘會落到 no-config(88100 一帶)。
   - 設計說「同類先例是 `_kill_cfg_load`」,其實先例只到回傳「資料, 錯誤」兩格(29473),不是把錯誤放進資料裡。理由本身成立,只是「同類」的說法偏寬。
   - 哨兵物件 `_KILL_SAME_NAME`:對齊,專案有多個同形先例,例如 `_RETRO_NO_BAD`(26468)、`_CHOICE_MERGE_NO_FILES`(32205)、`_CONFIG_UNREADABLE`(87932)。
   - 警告集合另開一個、記號三格:
     - 既有記號是 `(平台, 根)` 兩格,三格不衝突。
     - `_unseen_decl`(99145)確實已備份還原舊集合,`_kill_cfg_load`(29492)確實沒有。
     - 設計只還原新集合,理由是舊集合不還原是既有行為、不動,站得住。
     - ⚠ 這會讓同一個函式裡兩個集合的還原規則不同,請在程式註解寫明,避免後人以為是漏做。
   - 快取參數的形狀:專案裡「選填的 `cache=None`」有 `_pq_*` 一類鄰居(14415)。形狀照鄰居,只有 F3 的混放問題。

4. 落點合不合理:大致合理。
   - `Systems/test-profile-multiplatform` 目前沒有責任欄,是 `load_platforms` 與平台鍵的家,放主說明合理,順手補責任欄也合理。
   - `Systems/gradle模組認法` 的責任欄寫「不負責模組該跑哪個測試任務、不解析 settings 檔」。設計把「另一個建置」的判斷放在 test-profile-multiplatform,這篇只補責任欄一句並連過去,符合它的負責範圍,是對的切法。
   - 規格閘、代碼審修正關卡、bound-tests-gate、guard-kill 的分配合理。
   - 缺口只有 F4。

不對齊共 4 條,其中 major 0 條。
