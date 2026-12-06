severity: major

**1. 分層與依賴方向:對齊**
- 語言表放在選擇點程式旁,由選擇點的呼叫端往下傳參數。`_kill_run` 加「額外環境變數」參數,走的是既有的 `merge`、`prep` 往下傳的路。
  - file: `scripts/lumos:29151`(`_kill_run`)
  - file: `scripts/lumos:29467`(`cmd_guard_kill` 內的基準與壞法呼叫)
- 平台載入函式 `_platform_compile_flag` 去讀語言表,方向是平台層指向選擇點層。這有先例:它現在就呼叫 `_choice_compile_cmd`。
  - file: `scripts/lumos:6499`
  - file: `scripts/lumos:6513`
  - file: `scripts/lumos:30206`
- 「宣告了 C# 平台」的判法搬到 `load_platforms` 旁,誠實層與選擇點都往下呼叫它,不互相呼叫。這是把 `_unseen_decl_cfg` 搬位置,沒有另寫一套。
  - file: `scripts/lumos:87714`(`_unseen_decl_cfg`)
  - file: `scripts/lumos:6514`(`load_platforms`)
- 開跑前檢查的切詞建在 `_detekt_walk_segments` 上,跟 `_gradle_task_list` 的做法一致。
  - file: `scripts/lumos:44613`
  - file: `scripts/lumos:81584`
- 沒有發現跨層直呼。
- 有一處計劃沒講清楚,見下面不對齊 3。

**2. 命名與錯誤處理:大致對齊,有兩處不一致**
- 對齊的部分:
  - 開跑前檢查擋下時回離開碼 2 加原因字串,跟 `_situation_rule_android_cmd_problem` 配 `_situation_rule_say` 的形狀相同。
    - file: `scripts/lumos:81643`
    - file: `scripts/lumos:86533`(`_choice_kill_precheck`)
  - 基準不綠沿用現有記法。
  - 設定值不是布林時照現有路徑報 `ValueError`。
    - file: `scripts/lumos:6499`
  - 列號前綴 `CS-`、`CA-` 跟 Kotlin 的 `C-`、`A-` 對得上。
- 不一致的兩處是下面的不對齊 2 與不對齊 3。

**3. 第二種做法:有一處 major,一處 minor**
- 不對齊 1:數總結行是第二種做法。
- 不對齊 2:語言表的鍵跟現有表不同。
- C# 自檢程式沿用 `kotlin-android/check.py` 這支共用引擎,不另抄一份,這點對齊。
  - 現況是這支檔本來就在讀 `kotlin-choice` 的表(`choice_tables`、`CHOICE_CATEGORIES`、`CHOICE_TIERS`、`CHOICE_FIRST_CAND`)。
  - 引擎住在名字叫 kotlin 的目錄,只是命名上的不順,不是結構問題。
  - 資料的擺法也對齊:規則包放 `csharp-choice/`,跟 `kotlin-choice/` 一個語言一個目錄。
  - file: `configs/ast-grep/kotlin-android/check.py:1410`
  - file: `configs/ast-grep/kotlin-android/check.py:1533`
  - file: `scripts/lumos:42890`(`_KT_PACK_CHECK_REL`)
- ⚠ 交編排者:`_SKELETON_RUN_CMD["csharp-xunit"]` 的預設指令,以及 `_RAN_EVIDENCE["csharp-xunit"]` 的 `fix_hint`,都還在建議帶 `-- RunConfiguration.TreatNoTestsAsError=true`。
  - 設計卻說多測試專案的方案帶它基準必紅,並拿掉了這個要求。
  - 計劃沒有說 init 骨架與合約測試閘的建議要不要跟著改。
  - 我判不準這算結構不一致還是內容問題,所以不計入條數。
  - file: `scripts/lumos:38522`
  - file: `scripts/lumos:78086`

**4. 落點合不合理:合理**
- 新開 `Systems/csharp規則包`,跟 `Systems/kotlin規則包` 一個語言一篇的結構對齊。
  - 那篇列了 31 支檔(`check.py` 與 `kotlin-choice` 的規則、樣本),計劃用連結指到共用引擎的家,不重寫。
- 已存在的 7 篇各掛 0 份計劃,沒有被某個計劃佔滿,放進去不擠。
- 管檔數少、沒寫負責範圍的 `test-profile-multiplatform` 與 `pitfalls-code-loop`,接下 `compile_check` 的讀法與預判的小改,規模相稱。
- ⚠ 語言表本身是這份計劃最大的新機制,但計劃沒寫它的說明落在 8 篇裡的哪一篇。我判不準該寫進哪篇,所以不計入條數。

---

**不對齊 1:歸因輸出裡的測試數,另寫了一套讀 `dotnet test` 總結行的做法**

severity: major
blocking: 是
引句:「**數不到測試就記跑不出結果**」

- 專案已有按測試平台 profile 為鍵的「跑過幾支」讀法。
  - `_RAN_EVIDENCE["csharp-xunit"]` 已經用 `Passed:\s*[1-9]` 讀同一種 `dotnet test` 總結行。
  - `_ran_count(profile, out)` 是共用的「篩到幾支」讀法,靠 profile 的 `count_re` 取數字。
  - file: `scripts/lumos:78080`
  - file: `scripts/lumos:78126`
- 設計在範圍 3 另外定義了一套:
  - 對所有總結行的 `Total:` 加總,等於 0 或沒有總結行就記跑不出結果。
  - 判法放在「語言表」,沒有提到 `_RAN_EVIDENCE` 或 `_ran_count`。
- 後果是同一行 `Passed!  - Failed: 0, Passed: 1, … Total: 1` 有兩份解析:
  - 合約測試閘與規格閘看 `Passed:`、取第一個命中。
  - 選擇點看 `Total:`、跨多個組件加總。
  - 之後有人改輸出格式或換測試平台,要同時改兩處。
- 做法建議:把 C# 的總結行樣式與加總規則放進 `_RAN_EVIDENCE["csharp-xunit"]`(例如加 `count_re` 並支援加總),選擇點也經 `_ran_count` 讀。
- 這是計劃自己標的新機制,照字面實作不會錯,但會造成兩套並存。

**不對齊 2:語言表按語言為鍵,卻放了屬於測試工具輸出的欄位**

severity: minor
blocking: 否
引句:「選擇點這條路額外帶的環境變數、壞法編不過的錯誤行樣式、支不支援合批編譯等」

- 既有的對照表鍵是 profile 名或副檔名。`TEST_PROFILES`、`_SKELETON_RUN_CMD`、`_RAN_EVIDENCE`、`_ENV_MISSING_EVIDENCE` 都以測試格式(profile 名)為鍵。`_ARCH_IDIOM_SKILL` 以副檔名為鍵。
  - file: `scripts/lumos:6304`
  - file: `scripts/lumos:38507`
  - file: `scripts/lumos:78060`
  - file: `scripts/lumos:78080`
  - file: `scripts/lumos:68630`
- 設計新增一張鍵是語言(`kotlin`、`csharp`)的表,又把「判哪支測試紅了的方式」「錯誤行樣式」「基準先暖身」「不支援合批編譯」這類屬於測試工具輸出與跑法的欄位塞進去。
- 結構沒有重複:副檔名仍由 `TEST_PROFILES` 衍生。
- 但接手的人要判斷「某個測試工具的輸出怎麼讀」該去 profile 表還是語言表找,會多猜一次。
- 這點跟不對齊 1 同根,可以一起處理。

**不對齊 3:條款讀取端的 `類別.方法` 判法,多了一個條件式的第三份複本**

severity: minor
blocking: 否
引句:「取最後一段去判存在,跟 `_classify_test_refs` 與 `_choice_test_blobs` 現在的做法一致」

- `_classify_test_refs` 已經無平台條件地做同一件事:`method in mset or (_dotted_ident(method) and method.rsplit(".", 1)[-1] in mset)`。
  - file: `scripts/lumos:77960`(判法在 77975 行附近)
  - file: `scripts/lumos:26372`(`_classify_one`)
- 設計要在 `_classify_one` 裡另寫一份,還限定只對 C# 平台生效,Kotlin 與其他平台不變。
- 這會造成同一個綁定名在兩個入口的判法不同:`_classify_test_refs` 對所有平台認 `類別.方法`,`_classify_one` 只對 C# 認。
- 建議抽成一支共用的判存在函式,三處共用。
- 結構上沒有兩套並存,只是行為不一致,所以是 minor。

**不對齊 4:開跑前檢查沒指明掛在哪支既有函式**

severity: minor
blocking: 否
引句:「只在這一趟真的有 C# 平台的壞法要跑時才做」

- 現有的 Android 開跑前檢查是單一函式 `_situation_rule_android_cmd_problem`,依 profile 名分流。
  - 跑壞法的 `_choice_kill_precheck` 與人裁路徑的 `_situation_rule_check` 都呼叫它。
  - file: `scripts/lumos:81643`
  - file: `scripts/lumos:86533`
  - file: `scripts/lumos:81700`(`_situation_rule_check`)
- 設計說兩條路都要做 C# 檢查,但沒說是把現有函式擴成依 profile 分流,還是另寫一支函式讓兩個呼叫端各自呼叫。
- 照字面實作容易做成兩條路各掛一份。
- 這個問題只是沒指明位置,不是已經成立的第二套做法。

不對齊共 4 條,其中 major 1 條
