severity: minor

整體判斷:這一版的文件放法(資安總表併進 C# 型錄、行為測試範本放 `skills/csharp-idioms/test-templates.md` 並用 T1 編號)和 Kotlin 既有做法一致。沒有第二套做法,也沒有跨層直呼。有 4 條 minor 不對齊,其中 3 條是計劃自己講了理由、但跟 Kotlin 不同的地方,標 ⚠ 請編排者看一眼。沒有 major。

## 1. 分層與依賴方向:對齊

- 共用自檢的改動(`_alert_read`、`_load_rule_dirs`、`alert_load_rules`)都落在 Kotlin 自檢的家。file: `configs/ast-grep/kotlin-android/check.py:74`、`:2368`、`:2539`。
- C# 規則包底下不放自檢程式,地基已有守衛測試。file: `scripts/test_lumos.py:143259`(`t_csharp_rulepack_no_own_check_py`)。
- 規則檔仍是一條規則一個檔、檔名等於 id,放在停放級目錄。file: `configs/ast-grep/csharp/rules-unwired/cs-async-void.yml`。這跟地基與 `alert_rule_problems` 的檢查一致。file: `configs/ast-grep/kotlin-android/check.py:2380`。
- 測試仍是 `t_csharp_*` 前綴,寫在 `scripts/test_lumos.py`,和 `t_csharp_rulepack_*` 並排。file: `scripts/test_lumos.py:142467`。
- 範本節的認法沿用 `template_sections` 與 `TEMPLATE_HEADING_RE`(`## T<n>`),沒另寫一套。file: `configs/ast-grep/kotlin-android/check.py:1419`、`:2001`。
- 範本檔的歸屬也跟 Kotlin 一樣,由該語言的規則包節點管。Kotlin 的在 `Systems/kotlin規則包`(file: `docs/lumos-toolchain-knowledge/Systems/kotlin規則包.md`),C# 的在 `Systems/csharp規則包`(file: `docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:9`)。

## 2. 命名與錯誤處理:大致對齊,1 條 minor

- 讀檔失敗的訊息措辭「讀不到X(類別名:原因)」「不是 UTF-8:第 N 個位元組讀不了(原因)」,和鄰居同一個寫法。file: `configs/ast-grep/kotlin-android/check.py:940`、`:1888`、`:2032`、`:2547`。
- `_alert_read` 照舊用 `(None, (tag, 問題))` 的出口,呼叫端不用改。
- 不對齊(條 A):`_load_rule_dirs` 要加一個選填的傳出參數 `errors`(清單,由函式往裡塞)。既有同族寫法是用回傳值帶錯誤,例如 `_alert_read`、`template_problems`。file: `configs/ast-grep/kotlin-android/check.py:2539`、`:2032`。結構是對的,只是錯誤傳遞的形狀跟鄰居不同。計劃有講理由:`UnicodeDecodeError` 不帶檔名,只能在逐檔讀的地方接,而那個函式 Kotlin 整套也在用。「誰」欄用 `rules-unwired/<檔名>` 而不是 `<xxx>` 角括號,也有先例(`sgconfig-unwired.yml:`)。
severity: minor
  blocking: 否
  引句:「加選填參數 `errors`(預設 `None`)」

## 3. 第二種做法:3 條 minor,都標 ⚠

沒有條目夠到 major 的錨(計劃都講了理由),但有 3 處跟 Kotlin 既有做法形狀不同。

**條 B ⚠ 〈資安涵蓋〉是型錄裡新的第五張表,「誰抓」另成一套寫法**
- Kotlin 沒有獨立的資安總表。資安檢查就是主表(12 欄)的「現成規則」欄,例如 `資安包:<檢查 id>`,並由 `catalog_problems` 這類共用自檢守。file: `skills/kotlin-idioms/checks-catalog.md:154`、`:625`。
- C# 型錄沒有那種主表,〈選擇點表〉是 CS- 列號的另一種表。file: `skills/csharp-idioms/checks-catalog.md:34`。所以計劃新開一張 5 欄的表(錯法、誰抓、級別、出處、實測狀態),放在〈告警型錄〉後面。
- 影響:規則 id 與級別同時出現在〈告警型錄〉和〈資安涵蓋〉兩張表。升級一條規則要同步改兩處(附錄 G 有列),而且只靠專案自己的測試 S15 守,共用自檢不讀這一節。
- 「放進同一支檔」跟 Kotlin 一致,「表的形狀與守法」不一致。因為 C# 沒有既有做法可對,判不準,⚠ 交編排者。
severity: minor
  blocking: 否
  引句:「兩節對不對得上由 S15 的測試守(共用自檢不讀這一節)」

**條 C ⚠ 範本節的核對改用專案測試,不走共用自檢的 `template_problems`**
- Kotlin 的型錄寫「範本 T<n>」,由共用自檢的 `template_problems` 核對有沒有那一節。file: `configs/ast-grep/kotlin-android/check.py:2009`、`:1418`。
- C# 照 T<n> 編號和「範本 T<n>」寫法,但核對改由 `scripts/test_lumos.py` 的測試(S24)做。理由是告警包那條路沒有對應欄位,要接就得加命令列參數,而〈不做〉第 9 條不准。
- 理由站得住,但同一件事會有兩個守法(Kotlin 在自檢、C# 在測試)。
severity: minor
  blocking: 否
  引句:「不接共用自檢的範本節核對,改用測試守指路」

**條 D ⚠ 資安自寫規則的證據門檻和升級線跟 Kotlin 資安先例不同**
- 升級線:C# 用 10 處、誤報一成以下(沿用地基的 RULE,file: `docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:58`)。Kotlin 資安三批用的是「樣本外至少 20 處命中且誤報不超過一成」。file: `docs/lumos-toolchain-knowledge/Systems/kotlin規則包.md:76`。計劃自己在〈要人裁〉第 3 項標了「待使用者複核」。
- 證據:Kotlin 有一行 WHY,規定自寫規則的逐例測試要附逐項改壞證據,並綁測試 `t_kotlin_rulepack_security_rules`。file: `docs/lumos-toolchain-knowledge/Systems/kotlin規則包.md:88`。C# 這一版裁定採乙:停放級不附,升級前才補。計劃另外新增 `known-miss-` 樣本前綴,這在 Kotlin 沒有對應。
- 理由是停放級不擋人、規則形狀還會動,而且已有 REVISIT 與升級四道條件。但這是替 C# 包定了跟 Kotlin 不同的證據時點,值得使用者複核時一起看。
severity: minor
  blocking: 否
  引句:「停放級這一版不附逐項拿掉規則條件的改壞證據」

## 4. 落點:對齊(附一個小提醒)

- `Systems/csharp規則包` 已存在、管 20 支檔、有負責範圍,拿來接新規則、型錄節、`test-templates.md` 是對的。
- `Systems/kotlin規則包` 是 `check.py` 的家,範圍 7 的 PITFALL 寫在這裡是對的。
- `Systems/安全證據閘` 管 4 支檔、有負責範圍。把 `10-資安護欄.md` 補進它的 `about_code` 合理。
- `Systems/linter精選目錄` 管 2 支檔、沒寫負責範圍,只加一個 C# 資安分析器列。這是小增量,不需要另開一篇,但它缺負責範圍是舊帳。
- 不另開新節點、不新增 `security-checks.md`。這一點和 Kotlin 的放法一致。
- `Systems/資安威脅類別表` 不替 C# 補列,有 REVISIT 2027-01-15 當回頭條件,不算不對齊。
- 還有一個機械風險:檔頭那句「這支檔有四張表」要改成五張,計劃自己寫明沒有測試釘它。若落地漏改,會和條 B 的新表不一致。這條算在條 B 裡,不另列。
  引句:「檔頭「這支檔有四張表」那一句改成五張並點名新的一節」(內含「」,僅供對位,不計為獨立發現)

不對齊共 4 條,其中 major 0 條
