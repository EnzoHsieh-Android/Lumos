severity: minor

## 1. 分層與依賴方向

大致對齊,有一處落點的缺口。

- 呼叫方向和 Kotlin 一樣:`cmd_doctor` 的 Check F 先呼叫判斷函式,再呼叫 `warn`。init 收尾的 `_init_*_hint(root)` 也呼叫同一支判斷函式。
  - Kotlin 的做法見 `scripts/lumos:4590-4592`(Check F)和 `scripts/lumos:44146`、`scripts/lumos:44194-44200`(init)。
  - 句子與範本只存一份、兩處共用,對齊 `scripts/lumos:44204-44206` 和 `scripts/lumos:44240-44244`。
  - 設計寫的「Swift 印了就不印通用那則」,對應 `scripts/lumos:4609` 那條 `elif not _lfv["declared"] and _kt_unwired: pass`。Swift 要把那個條件擴成 `(_kt_unwired or _sw_unwired)`,仍是同一種做法。
  - 沒有跨層直呼。
- ⚠ 設計沒寫 Swift 提醒和 eslint 那則(`scripts/lumos:4593-4600`)能不能同時印。
  - Kotlin 是在 eslint 之前獨立判,兩則可並存。這一點有測試守著:`t_doctor_lint_templates_pass_lint_check` 的「Kotlin 加 eslint」那條(`scripts/test_lumos.py:122532` 起)。
  - `t_swift_lint_unwired_hint` 沒有對應的並存案例。排序沒寫清楚,但鄰居的做法是明確的,照抄即可,所以不當作不對齊。
- 落點(lands_in)見 A1。

## 2. 命名與錯誤處理

大致對齊。

- 常數前綴跟著宣告鍵走:Kotlin 用鍵 `kt`,對應 `_KT_LINT_*`;Swift 用鍵 `swift`,對應 `_SWIFT_*`。
- `_SWIFT_LINT_TEMPLATE_CMD` 的「常數存一條命令」形狀,跟 `_ESLINT_LINT_CMD`(`scripts/lumos:44153`)一致。
- 錯誤處理與 Kotlin 同一套:工具鏈本體、任一支宣告檔壞掉時回 False,由壞 JSON 那則講(`scripts/lumos:44209-44223`)。
- 提醒字樣沿用 `<工具>沒接:<原因>` 的句型,沒問題。
- 測試命名有兩處不一致(A3、A4)。
  - Kotlin 的健檢與初始化各一支測試(`t_doctor_lint_kotlin_hint`、`t_init_kotlin_lint_hint`)。Swift 把兩條合進一支 `t_swift_lint_unwired_hint`。這是結構上的小差異,不影響判讀,不另列。
  - 可貼範本驗證另開 `t_swift_lint_template_valid`(A3)。

## 3. 第二種做法

a. 抽共用函式。
- 這是合理收斂,不算第三種做法。
- 抽出的內容仍是 Kotlin 專用函式組的形狀:一個判斷函式加具名常數,輸入是「有某副檔名的原始碼、但沒有某宣告鍵」。Kotlin 那支改成呼叫它。
- 沒有新增機制,也沒有兩邊各一份。
- Swift 不該走偵測表那條。
  - eslint 表的觸發條件是「根目錄看到設定檔」,而且只在完全沒宣告時才看(`scripts/lumos:4587`、`scripts/lumos:44159-44181`)。
  - Swift 的觸發條件是「有 .swift 原始碼、沒有 swift 鍵」,跟 Kotlin 同一種,不是設定檔偵測。
  - 若改用偵測表,沒有 `.swiftlint.yml` 的專案(實測的 IceCubesApp 就沒有)根本不會被提醒。已有 `lint.json` 但缺 swift 鍵的專案也會漏掉。
- ⚠ 需要編排者留意的一點:Kotlin 判斷數的是 `.kt`、排除 `.kts`(`scripts/lumos:44212`)。Swift 沒有這類排除,而設計第 58 行已承認 `Package.swift` 與 Carthage 目錄會被算進去。這是設計自己寫明的取捨,不是不一致,但共用函式的參數要能表達「副檔名單一」。

b. 範本形狀不同。
- 不算不一致。Kotlin 範本要填工具鏈路徑(`scripts/lumos:44225-44237`),所以必須由函式產生。Swift 命令是固定字串,常數就夠。
- 命令用常數、外面再包 JSON,跟 eslint 的 `_ESLINT_LINT_CMD` 加 `json.dumps`(`scripts/lumos:44176-44178`)是同一個形狀。
- 設計沒寫「命令常數怎麼變成印出的 JSON 範本」。測試期望值裡有含 swift 鍵的 JSON,所以實作要自己包一層。這是實作細節,不列。

c. C# 與 Swift 該對齊哪邊。
- C# 沒有「沒接」提醒,只靠 `_LINT_STACK_ADVICE` 一句指路(`scripts/lumos:43553-43555`)。這份設計卻要新增「沒接」提醒,所以程式的做法該對齊 Kotlin。
- 技能文件那一半(〈檢查閘接法〉)對齊 C#(`skills/csharp-idioms/SKILL.md:145`)。「指路句改成指到技能文件新節名」也對齊 `scripts/lumos:43553` 的 C# 那條。
- 兩邊疊起來,範本會有兩份,這一點見 A2。

## 4. 落點

不合理,見 A1。

### A1 lands_in 選錯家:掛鉤判斷與提醒的家是 lint-declaration-health,不是 lifecycle 與 linter精選目錄
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Systems/lint-declaration-health.md:36`
依據: file: `docs/lumos-toolchain-knowledge/Systems/lumos-cli-lifecycle.md:8`
引句:「落在 [[Systems/lumos-cli-lifecycle]]。」

- Kotlin 沒接的 WHY(`_KT_LINT_UNWIRED` 與 `_kt_lint_unwired` 的設計脈絡)已經寫在 lint-declaration-health 第 36 行。那一篇的 about_code 是 `scripts/lumos`。
- Swift 這組判斷、提醒與範本是同一個脈絡,該併進同一篇,才不會讓接手的人在兩處找 Kotlin、Swift 的對照。
- lumos-cli-lifecycle 的負責範圍寫的是「安裝、更新、初始化與拆除」,並明說不負責「檢查邏輯」。
  - init 收尾那一行提醒屬於 init,它可以放進去。
  - 判斷函式與健檢 F 段的行為不該放這裡。
  - 那一篇已經 201 行,有 19 行 KEY、7 支檔。
- linter精選目錄的 about_code 只有 `configs/detekt/*.yml`,沒有 `scripts/lumos`,也沒寫負責範圍。把「Swift 段換成這次實測」寫進去合理,那是菜單文字。判斷與提醒不該落在這裡。
- 建議:lands_in 改成 lint-declaration-health 為主,lifecycle 只記 init 收尾那一行,linter精選目錄只換 Swift 菜單段。不需要另開新篇。

### A2 範本在程式常數與技能文件各存一份,Kotlin 是指到圖譜節點而不是抄兩份
severity: minor
blocking: 否
依據: file: `scripts/lumos:44206`
依據: file: `skills/kotlin-idioms/SKILL.md:229`
引句:「swift-idioms 技能補一節〈檢查閘接法〉(完整範本、為什麼給檔案清單、三個已知的洞」

- Kotlin 的可貼範本只存在程式裡(`_kt_lint_template`)。技能文件只放文字說明(`skills/kotlin-idioms/SKILL.md:229` 沒抄完整 JSON)。
- Kotlin 的建議文字還用 `_KT_LINT_TEMPLATE_HOME`(`scripts/lumos:44206`)指到圖譜節點。
- Swift 設計是完整範本同時放程式常數與技能文件,而且沒有「指到哪一節」的常數,也沒提漂移守衛。
- 這不算新機制,但會出現兩份可能走樣的範本。建議二選一:
  - 技能文件只講原因與三個洞,範本留在程式。
  - 或加一條測試,比對兩份字面一致。
- 另外要補一個 `_SWIFT_LINT_TEMPLATE_HOME` 之類的指路常數,對照 `_KT_LINT_TEMPLATE_HOME`。

### A3 範本格式驗證另開一支測試,沒併進既有的參數化範本測試
severity: minor
blocking: 否
依據: file: `scripts/test_lumos.py:122532`
引句:「通過宣告檔的格式驗證,而且命令裡用的是檔案清單佔位符」

- 既有的 `t_doctor_lint_templates_pass_lint_check` 是 `cases` 字典,已經涵蓋 Kotlin、eslint 新式與舊式。它的做法是對每一份健檢印出的範本跑 `_lintcheck_validate`,並檢查檔案佔位符。
- 設計的 S4 另開 `t_swift_lint_template_valid` 做同一件事。新增的 Swift 棧本來只需要多一格 `cases`。
- 這會形成兩套「驗範本」的測試做法。

### A4 重構動到了 `_kt_lint_unwired`,S5 卻只綁健檢那一支 Kotlin 測試
severity: minor
blocking: 否
依據: file: `scripts/test_lumos.py:122458`
引句:「系統應照舊依原本的條件印或不印 Kotlin 沒接的提醒與範本」

- `_kt_lint_unwired` 同時被健檢 F 段(`scripts/lumos:4590`)與 init 收尾(`scripts/lumos:44196`)呼叫。
- 設計說「Kotlin 既有函式改成呼叫共用函式」,兩條路徑都受影響。S5 只列 `t_doctor_lint_kotlin_hint`。
- `t_init_kotlin_lint_hint` 沒有被綁進條款,重構若讓 init 那邊走樣,條款不會點名。

不對齊共 4 條,其中 major 0 條
