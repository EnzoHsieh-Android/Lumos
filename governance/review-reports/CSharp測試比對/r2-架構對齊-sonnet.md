severity: major

整體判斷:這份設計大致照 Kotlin/Java 那條路走,也照選擇點那批的掃描器做法。有兩處引入了第二種做法,其餘是命名與來源的小出入。快照只讀到範圍 1 到 9 與驗收條款的部分,預期值表和回退節沒細讀。

## 四問

**1. 分層與依賴方向:大致對齊,沒有另開新路。**
- 比對仍接在既有的比對入口、候選指紋、`lint-waive` 與新增告警閘上。`_lint_new_guard` 改呼叫 `_tg_analyze_full`,舊的 `_tg_analyze` 留成薄包裝(`scripts/lumos:58417`)。
- 讀檔沿用 `_nodehome_cat_blobs_capped`,和 Kotlin 的 `_tg_read` 同一個底層(`scripts/lumos:58368`、`:53195`)。
- 規則包 `csharp-test-guard` 的命名照 `kotlin-choice` 與 `csharp-choice`;規則包只負責切,判讀留在 `scripts/lumos`。
- 工具路徑、輸出上限、記憶體看門、`_LINT_WT_REG` 單槽都共用(`scripts/lumos:45255`)。
- 事件記在 `_codeloop_lint_new_step` 這一層,帶 `extra`。這和既有「判定函式只回傳,帳由這一層寫」一致,`extra` 的用法也有先例(`scripts/lumos:88440`、`:15385`)。
- 舊的「另開 ast-grep 規則包」否決已在〈舊否決比對〉逐條處理。
- 兩處不對齊見 F1、F2。

**2. 命名與格式:大致對齊。**
- 測試名 `t_tq_guard_cs_*` 照鄰居 `t_tq_guard_*`。
- 常數 `_TG_CS_*` 照 `_TG_*`。
- 規則代號 `tq/*`、`tg-*` 對得上 `kt-*` 的描述式命名。
- 事件 kind `guard-run` 有 `spec-gate-run` 當先例。
- 暫存前綴 `lumos-tg-` 對得上 `lumos-choice-` 一類。
- 不齊的在 F5。

**3. 第二種做法:提醒清單、截止時間、分級表、暫存清理都沒有另起一套。**
- 提醒清單:`_cl_say_lint_guard_notes` 是既有的印提醒處,擴充它沒問題。
- 截止時間:`_TG_CS_*` 三個常數對應選擇點的 `_CHOICE_BATCH_SHARE` 與 `_CHOICE_CLI_SCAN_TIMEOUT`(兩者在 l2b 的 cdd0f361d)。
- 分級表:只收 C#,Kotlin/Java 照舊一律擋,沒動既有行為。
- 暫存清理:前綴元組加一個分支,而且和綁定測試那份共用,只寫一次。
- 屬性名判法:逐方法判和整檔判都走 `_cs_test_attr_pattern(extra)`,預篩樣式從常數組出,這兩處符合編排者前提。確認自訂屬性那步例外,見 F1。
- 不對齊或拿不準的見 F1、F2、F3、F4,以及後面的 ⚠。

**4. 落點:大致合理,有兩點要記。**
- `Systems/test-guard` 約 19.7KB,負責範圍已含「接進新增告警閘那一層」與關閘留帳,放 C# 比對判讀合適。
- `Systems/test-quality-cli`(約 18KB)管測試品質標準文件,放 C# 小節合適。
- `Systems/規格閘`(約 160KB)的責任文字含「語法樹掃描」,共用掃描器的新參數放它對。
- `Systems/pitfalls-lint-adapter` 負責 `_lint_wt_*` 與殘骸清理,放它對。但計劃說「`_LINT_WT_REG` 收尾的說明也在那篇」,實際上這篇完全沒提 `_LINT_WT_REG` 與 `_lint_new_clean_stale`。這些原本只在 `Projects/新增告警閘_計劃`,落地時是首次寫進去,不是補寫。
- `Systems/pitfalls-code-loop` 約 112KB,沒有負責範圍。計劃已寫「先補負責範圍」,方向對。
- `Systems/csharp規則包` 在會談目錄不存在,依賴選擇點那批合進主線,計劃已寫明前提。

## 不對齊的 finding

F1. 自訂屬性確認步驟自己再判一次「是不是測試屬性名」
severity: major
blocking: 是 — 屬性名的判法出現第二份(字串比對加 Fact/Theory 結尾規則),日後換掃描器要改兩處,違反編排者前提
引句:「第一個基底型別過名字化簡函式後是已知測試屬性名(常數裡的名字、`Fact`/`Theory` 結尾的名字,或前幾輪已收的自訂名)」
說明:
- 範圍 1 另一處寫「判是不是測試屬性仍只經 `_cs_test_attr_pattern()`」,和這句互相矛盾。
- 這句用字串比對加「Fact/Theory 結尾」,是在 `_cs_test_attr_pattern()` 之外重做共用清單已定案的名字判法。
- 一致的做法是:把基底名(去 `Attribute` 尾後)交給 `_cs_test_attr_pattern(extra)` 判,`extra` 帶前幾輪已收的自訂名。
file: `/Users/enzo/harness/lumos-csharp-l3/governance/review-reports/CSharp測試比對/r2-snapshot.md:85`、`:89`

F2. 「這支沒檢查到」有兩條輸出路徑,沒有單一歸屬
severity: major
blocking: 是 — 同一件事(C# 沒檢查到的檔)由誠實層那一格和新增告警閘提醒兩處各印一次,接手的人要猜以誰為準
引句:「它現在只印 warn 的新增告警、比對沒跑完與起點是空樹時的候選,這份加印這兩樣」
說明:
- 既有慣例是「沒檢查到」只由誠實層的 `_unseen_*` 與 `_codeloop_unseen_step` 那條路講(`scripts/lumos:88265`、`:88301`);`_cl_say_lint_guard_notes` 只印候選(`scripts/lumos:89641`)。
- 範圍 6 讓 `_cl_say_lint_guard_notes` 無條件加印 C# 的 `unseen`,范圍 9 的 `_unseen_guard_lines` 與 `_codeloop_unseen_step` 那一格也印同一批。
- 範圍 9 只說「那些情況(沒宣告測試平台或推主線)下由新增告警閘自己印」,範圍 6 與 S26 沒有這個條件,也沒寫兩處同時跑時怎麼去重。
- 建議:寫成一條單一規則。要嘛新增告警閘只在誠實層那格早退時才印,要嘛把誠實層那格的早退條件改掉、全由它印。
file: `/Users/enzo/harness/lumos-csharp-l3/governance/review-reports/CSharp測試比對/r2-snapshot.md:184`、`:246`

F3. C# 副檔名手寫一份,沒從平台表衍生
severity: minor
blocking: 否 — 結構對,但來源和選擇點那批不同
引句:「另立 C# 自己的副檔名常數(例如 `_TG_CS_EXTS = (".cs",)`)」
說明:
- 選擇點那批的 `_choice_lang_exts(lang)` 從 `TEST_PROFILES[profile]["exts"]` 衍生,註解寫明「不另寫一份」(l2b 的 cdd0f361d `scripts/lumos:84246` 一帶);`_RULEPACK_SAMPLE_RE` 也照這樣衍生。
- 計劃已說明不能把 `.cs` 放進 `_TG_SRC_EXTS`(原因合理)。
- 但 `_TG_SRC_EXTS` 那行註解寫「誠實層讀同一個常數」(`scripts/lumos:57593`),現在要改成兩處呼叫端各傳「`_TG_SRC_EXTS` 加 `.cs` 的聯集」。
- 建議:C# 那一份取 `_choice_lang_exts("csharp")`,不要手寫字面值;並在 `_TG_SRC_EXTS` 的註解記上「C# 另有一份」。

F4. 規則包設定檔改成「收規則包名」,和語言表的 `pack_cfg` 並存
severity: minor
blocking: 否 — 規則包路徑有兩個決定處,但落地時可併成一處
引句:「改成收規則包名(選擇點傳 `csharp-choice`、這份傳 `csharp-test-guard`)」
說明:
- 現有 `_choice_pack_cfg(lang)` 從 `_CHOICE_LANGS[lang]["pack_cfg"]` 取路徑,掃描副檔名 `scan_ext` 也從同一列取。
- 計劃把路徑改由規則包名決定,副檔名仍走語言表。選擇點傳的 `csharp-choice` 字面值會和那列的 `pack_cfg` 重複。
- 建議:語言表那列加一個規則包對照(例如 `pack_cfgs` 或多一個鍵),規則包名只當鍵,不要另起字串。

F5. 兩支測試名和行為或鄰居對不上
severity: minor
blocking: 否 — 只是命名,但會誤導找測試的人
引句:`[test:t_tq_guard_cs_tool_missing_blocks]`
說明:
- S24 的行為是沒裝 ast-grep 時只報不擋、不記成沒跑完,名字卻寫 `blocks`。鄰居的 `*_blocks`(如 `t_tq_guard_cs_skip_attr_blocks`)都指「進候選會擋」。
- S33 的 `t_tq_guard_cs_redbook_rejects_cs` 中的「redbook」應是 `redbase`,鄰居都叫 `t_tq_guard_redbase_*`。
file: `/Users/enzo/harness/lumos-csharp-l3/governance/review-reports/CSharp測試比對/r2-snapshot.md:465`、`:474`

## ⚠ 交編排者(鄰居本身不一致,或專案沒有既有做法可對,不硬判)

- **`_TG_WHY` 的鍵形狀。** 計劃把鍵從規則擴成(語言, 規則),查不到再退回原本只用規則的那列(引句:`_TG_WHY` 的鍵從規則擴成(語言, 規則))。目前 `_TG_WHY` 只有字串鍵(`scripts/lumos:58299`)。同一個字典混兩種鍵,和另開 `_TG_WHY_CS` 相比哪個更合鄰居,專案沒有先例。
- **共用規則代號的意思不同。** `tq/test-removed`(C# 是「淨減少才報」)與 `tq/not-run`(理由集合不同)沿用 Kotlin 的代號,意思卻不同。計劃已寫是刻意的,但放行指紋、`lint-waive --rule` 與按規則統計時會混在一起。
- **「是不是測試檔」的兩種判法。** C# 比對看內容,選擇點與誠實層走 `_choice_is_test` 與 `_cs_choice_test_name`(看路徑,`scripts/lumos:88265` 一帶)。同一支 `.cs` 在比對那格可能是 `test`,在選擇點那格是 `main`。計劃有說理由(路徑判法會漏 `Latest.cs` 這類),但這是專案裡第二套判法。
- **殘骸清理漏掉 `lumos-choice-`。** 新的前綴元組只收 `lumos-tg-` 與綁定測試那份的前綴。`_choice_scan` 本身的 `lumos-choice-` 暫存夾(`scripts/lumos:82522`)現在不在 `_lint_new_clean_stale` 收的範圍內,是既有的缺口,不是這份造成的。
- **彙總事件寫進哪一篇。** 計劃寫進 `Systems/pitfalls-code-loop`(112KB、沒有負責範圍),但 `Systems/test-guard` 的負責範圍已含「關閘留帳」。事件的程式在 `_codeloop_lint_new_step`,歸屬兩邊都說得通。

子一範圍:共用清單那份的有界量詞、上限常數與 S4 效能形狀,這輪我沒看到需要另外回報的問題。

不對齊共 5 條,其中 major 2 條

臨時目錄 `/tmp/lumos-seat-work/CSharp測試比對/架構對齊-sonnet` 已照給定的字面指令刪除。
