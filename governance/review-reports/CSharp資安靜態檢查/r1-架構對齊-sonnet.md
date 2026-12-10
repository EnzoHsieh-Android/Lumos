severity: major

我只讀、沒改檔、沒碰 `/Users/enzo/backend`。實驗沒用到臨時目錄,所以沒有東西要刪。

## 1. 分層與依賴方向:對齊

- 共用自檢的寫法對齊。C# 告警包自檢本來就住在 Kotlin 的 `check.py`,計劃範圍 7 沒另開一支檔,也沒讓 `scripts/lumos` 直呼它。
  - file: `configs/ast-grep/kotlin-android/check.py:2368`(`alert_load_rules` 直接呼叫 `_load_rule_dirs`)
  - file: `configs/ast-grep/kotlin-android/check.py:74`(`_load_rule_dirs` 的 docstring 寫明 Kotlin 整套與 `--alert-pack` 共用一套讀法)
- 範圍 7 改法二是給 `_load_rule_dirs` 加預設關的選填參數 `errors`。Kotlin 整套 `load_rules`(`check.py:99`)不傳這個參數,行為不變。依賴方向沒有反轉,也沒跨層。
- 範圍 8、9 改 `scripts/test_lumos.py`,沿用地基已有的 `t_csharp_idioms_*`、`t_csharp_rulepack_*` 測試。沒有新的跨層呼叫。

## 2. 命名與錯誤處理:大體對齊,一條不對齊

- 讀檔失敗的處理方式對齊。`_alert_read` 本來就回 `(None, (tag, "…"))`,範圍 7 改法一只多接 `OSError`。
  - file: `configs/ast-grep/kotlin-android/check.py:2539`
  - 鄰居同樣用 `except (OSError, UnicodeDecodeError)`,見 `check.py:939`、`check.py:1887`。
- 規則檔命名也對齊。C# 一條規則一個檔、檔名等於 id,這是 `alert_rule_problems` 逼的;Kotlin 是按主題合檔(`api.yml`、`data.yml`)。這是地基已定的 C# 做法,計劃沒偏離。
- 不對齊的一點是問題的「誰」欄。既有的標籤都是規則 id 或 `<catalog>`、`<skill>`、`<pack>`、`<templates>` 這種角括號標記。
  - file: `configs/ast-grep/kotlin-android/check.py:2028`(`("<templates>", "找不到範本檔")`)
  - file: `configs/ast-grep/kotlin-android/check.py:2556`(`("<pack>", …)`)
  - 計劃新增的「誰」是 `rules-unwired/<檔名>.yml` 這種路徑形狀,結構對但寫法跟鄰居不同。
  - 措辭也有兩種:`_alert_read` 同函式是「不在/不是 UTF-8」,`check.py:939` 是「讀不到X(類別名:原因)」。計劃兩邊都沒對齊,建議挑一種。

severity: minor
blocking: 否
引句:「誰 = `<級別目錄>/<檔名>`(例 `rules-unwired/cs-auth-config-flag-false.yml`)」

## 3. 第二種做法:有兩條 major

**3a. 行為測試範本放在 `security-checks.md` 附錄,跟 Kotlin 的做法不同。**
- Kotlin 的做法:範本放獨立檔 `skills/kotlin-idioms/test-templates.md`,每個範本是 `## T<n>` 一節。
  - file: `skills/kotlin-idioms/test-templates.md:7-8`
- 型錄的「通電批次」欄用「範本 T<n>」指過去,自檢 `template_problems` 會驗那一節存在。
  - file: `docs/lumos-toolchain-knowledge/Systems/kotlin規則包.md:58`(WHY)
  - file: `configs/ast-grep/kotlin-android/check.py:2028`
- 計劃把 C# 的範本原文放進 `security-checks.md` 附錄,編號用 `SEC00–SEC03`,沒有指路欄,也沒有自檢核對。
- 這是同功能的第二套放法,計劃沒講為什麼不比照。
- 建議放 `skills/csharp-idioms/test-templates.md`,編號沿用 `T<n>`;或在計劃寫明不比照的理由。

severity: major
blocking: 是
引句:「原文放 `skills/csharp-idioms/security-checks.md` 附錄;程式碼照工作二十七報告 (a) 節那一份」

**3b. 判〈交設計審席判〉那題:建議併進 `checks-catalog.md`,不另開 `security-checks.md`。**
- 我判併成一支檔,理由有四點:
  1. Kotlin 沒有獨立的資安總表。資安的「誰抓」就是主型錄裡的「現成規則」欄(例如 `資安包:DefaultCleartextTraffic`),非規則包的項目也在同一張主表。
     - file: `skills/kotlin-idioms/checks-catalog.md:178`(API-23 那列)
     - file: `skills/kotlin-idioms/checks-catalog.md:19`(「資安包」簡稱)
  2. 計劃說「總表有一大半列不是規則包的東西」,但 Kotlin 主表正是這樣混放的,這個理由撐不起另開一支檔。
  3. 總表跟〈告警型錄〉都要寫同一組代號與規則 id,只好另加 S15 測試對代號。併成一支檔,這份同步債就不用另外守。
  4. `--alert-pack` 只比〈告警型錄〉那一節,第五節併進去不影響它。
- 併的寫法:新增一節,例如〈資安涵蓋總表〉,放「誰抓」表與〈沒檢查的〉。範本(3a)移去 `test-templates.md`。
- 風險:C# 型錄還有別的表格自檢(例如 `t_csharp_*` 一類測試可能數節數或表頭)。我沒逐一檢查,併之前先確認。

severity: major
blocking: 是
引句:「另一個做法是把總表併進 `checks-catalog.md` 成第五節」

⚠ 以下兩點是既有做法本身就不一致,不硬判,交編排者:
- **升級線**:C# 規則包的 RULE 是樣本外 10 處以上、誤報一成以下才升,Kotlin 資安 WHY 是至少 20 處、誤報一成以下。
  - file: `docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:58`
  - file: `docs/lumos-toolchain-knowledge/Systems/kotlin規則包.md:76`
  - 計劃照 12-07 裁定寫 10 處,但裁定只是人拍板的選擇,不是兩邊差異的理由。
- **逐項改壞證據**:Kotlin 的 WHY 要求自寫規則附逐項拿掉條件的改壞證據(`kotlin規則包.md:88`),C# 地基做了 37 筆。
  - file: `docs/lumos-toolchain-knowledge/Projects/CSharp規則包地基與回合結束檢查_計劃.md:31`
  - 這 11 條只有樣本層證據,改成升級前才補(裁定乙)。
  - Kotlin 那條 WHY 是否涵蓋停放級我判不準。

## 4. 落點合不合理:大體合理,一處存疑

- 四篇 `lands_in` 都是既有節點,沒有該新開卻硬塞的。
  - `Systems/csharp規則包`:已管 20 支檔,有 responsibility,掛 0 份計劃,正好管型錄與告警規則。
  - `Systems/kotlin規則包`:`check.py` 的家,PITFALL 該寫這裡。
  - `Systems/安全證據閘`:寫 PITFALL 合理。
  - `Systems/linter精選目錄`:本身有 C# 段,但沒寫負責範圍。
- 存疑的是 `skills/lumos-project-notes/commands/10-資安護欄.md` 的家。
  - `安全證據閘.md` 的 `about_code` 沒列這支檔,只在正文提到名字(`安全證據閘.md:37`),全 `Systems/` 沒有任何一篇把它列進 `about_code`。
  - 鐵則 5 要求改到的檔先有家,計劃沒處理這件事。
- 另外,若採 3b 併檔,`Systems/csharp規則包` 的 `about_code` 就不用新增 `security-checks.md`。

severity: minor
blocking: 否
引句:「`Systems/csharp規則包`(已在主線,地基已把告警規則包寫進它):用 `lumos append` 把 11 支規則檔與 `skills/csharp-idioms/security-checks.md`(新增) 加進 `about_code`」

不對齊共 4 條,其中 major 2 條(3a、3b 各一條;前述 ⚠ 兩點與 4 的存疑家歸屬不計入主計,第 2 問的「誰」欄與第 4 問的家歸屬各算 minor 1 條)。

不對齊共 4 條,其中 major 2 條
