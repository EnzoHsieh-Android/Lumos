severity: minor

### A1 改到的技能文件沒有家,lands_in 也沒列
severity: minor
blocking: 否,不影響程式行為,補一筆落點或在計劃寫明為何不補即可
引句:「swift-idioms 技能補一節〈檢查閘接法〉:怎麼裝(macOS 用 Homebrew;Linux 的 CI 機器通常沒有,那裡這道閘對 Swift 會是」
- 既有做法:CLAUDE.md 鐵則 5 要求改到的每支檔都得先有家。鄰居 Kotlin 與 C# 的技能檔各掛在一篇規則包筆記的 `about_code`,見 `docs/lumos-toolchain-knowledge/Systems/kotlin規則包.md:12` 與 `docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:10`。
- 這份設計哪裡不一樣:`skills/swift-idioms/SKILL.md` 在 `Systems/` 底下沒有任何筆記把它列進 `about_code`,我 grep 過。這次實作改了它 45 行。計劃的 `lands_in` 三篇(`lint-declaration-health`、`linter精選目錄`、`lumos-cli-lifecycle`)沒有一篇管它。計劃沒有提這件事,也沒說這是舊帳。
- 建議:在計劃寫明這支檔的處理。可以新開 Swift 規則包節點掛它,或在計劃寫成已知舊帳(`lumos doctor` S8–S10)並說明本次不補的理由。

### A2 共用只到判斷函式,init 提醒與建議文字整段照抄 Kotlin
severity: minor
blocking: 否,這是輸出句子的重複,不改判定;現在是第二份,第三個技術棧出現前不會出事
引句:「判斷本身跟 Kotlin 既有的那一支是同一件事、只差副檔名與鍵名,所以抽成一支兩邊共用的函式(收鍵名與副檔名)」
- 既有做法:`_kt_lint_unwired` 的判斷已抽成 `_lint_stack_unwired`。這個邊界合理:判斷共用,連 `_stack_ext_counts` 都沒重寫。
- 這份設計哪裡不一樣:`_init_swift_lint_hint` 與 `_init_kt_lint_hint`(`scripts/lumos:44199`)只差常數,其餘逐行相同。`_swift_lint_advice` 與 `_kt_lint_advice`(`scripts/lumos:44290`)是同一個三步骨架。`run_doctor` 的 `warn` 區塊也是複製一份(`scripts/lumos:4590` 一帶)。這不算第二種做法,是同一做法複製了第二份。
- 這是計劃的選擇:計劃寫明「句子與範本各只存一份,兩處共用」,是每個技術棧各一組。但計劃沒說為什麼不收成以鍵名為索引的小表,像旁邊的 `_LINT_STACK_ADVICE`(`scripts/lumos:43555`)那樣。
- 建議:至少在計劃寫一句「兩個技術棧就複製,第三個再收表」之類的撤除條件。或把 init 提醒收成接收(常數組)的小函式。

### A3 測試把健檢與 init 併成一支,並重寫了既有輔助函式做的事
severity: minor
blocking: 否,測試功能與翻紅說明都齊,只是結構與鄰居不同
引句:「系統應在初始化收尾印出同一句提醒並指到健檢,而且不建立也不修改宣告檔 [scope:2] [test:t_swift_lint_unwired_hint]」
- 既有做法:Kotlin 分成 `t_init_kotlin_lint_hint`(`scripts/test_lumos.py:122458`)與 `t_doctor_lint_kotlin_hint`(`scripts/test_lumos.py:122489`),各守一邊。骨架用 `_kt_skeleton`(`scripts/test_lumos.py:122444`)。
- 這份設計哪裡不一樣:
  - S1、S2、S3、S8 全綁同一支 `t_swift_lint_unwired_hint`,一支測試守兩條不同的程式路徑。
  - `_swift_skeleton` 重寫了 `_kt_skeleton` 的「臨時目錄加 git init 加寫檔」迴圈。
  - 內部的 `init(d)` 是 `t_init_kotlin_lint_hint` 裡 `init` 的原樣複本。
  - 編號 ⑲⑳ 排在 ⑩ 之前,讀翻紅說明時要跳著對。
  - S1 到 S3 的條款只綁一支測試,測試出紅時看不出是健檢還是 init 那邊壞。
- 建議:拆成 init 與 doctor 兩支,各自對應條款。把 `_kt_skeleton` 改成收檔案表的通用骨架,或讓 `_swift_skeleton` 轉呼叫它。

### A4 真 SwiftLint 測試沒走鄰居 detekt 的「找工具加版本檢查加 CI 安裝」做法
severity: minor
blocking: 否,計劃已在〈實務隱患〉與 REVISIT 承認並附回頭條件;只是沒用現成的找工具輔助函式
引句:「條款 S6、S7 的測試在沒裝 SwiftLint 的機器(包含 CI 的 Linux)上只驗靜態那一半(範本常數的形狀),印一行略過後返回;」
- 既有做法:`t_lint_new_detekt_real_two_files`(`scripts/test_lumos.py:142029`)用 `_detekt_real_bin`(`scripts/test_lumos.py:142010`)找工具並驗版本是否為釘定值。CI 的 `.github/workflows/` 另有一步裝釘版本的 detekt。
- 這份設計哪裡不一樣:Swift 的兩支測試直接 `shutil.which("swiftlint")`,不驗版本,計劃的所有實測卻都是 0.65.1。CI 不裝,沒有鄰居那種版本釘住。
- 既有機制能否解掉:同檔 `scripts/test_lumos.py:97558` 的 ruff 測試也是 `shutil.which` 後略過,所以「沒裝就印略過」本身有先例,不算第二種做法。「沒有跳過狀態」這點我 grep 後確認成立。
- 建議:至少在 `t_lint_new_swiftlint_*` 加版本或可執行檢查,避免舊版 SwiftLint 的報告形狀不同而假紅。CI 加 macOS 作業已在計劃的 REVISIT,可以保留。

### A5 指路常數的指向跟計劃宣稱的「照 Kotlin 既有」不同,Swift 細節分散兩處
severity: minor
blocking: 否,指路兩種寫法在專案裡都有先例,只是計劃對照說得不準
引句:「並用具名常數 _SWIFT_LINT_TEMPLATE_HOME 指到技能文件的〈檢查閘接法〉節」
- 既有做法:`_KT_LINT_TEMPLATE_HOME`(`scripts/lumos:44211`)指向圖譜 `Systems/linter精選目錄` 的小節。依技術棧的指路文字 `_LINT_STACK_ADVICE`(`scripts/lumos:43555`)則指向技能文件。
- 這份設計哪裡不一樣:計劃 PRIOR-ART 寫「照 Kotlin 既有的做法」,指路目標其實換成了技能文件。同一份計劃又把 `Systems/linter精選目錄` 的三處 SwiftLint 說明改寫。Swift 的接法細節因此在技能文件與圖譜各有一份。計劃有寫技能文件不另貼命令,但沒說兩邊各管什麼。
- 建議:計劃補一句分工,例如技能文件管怎麼接與已知的洞,精選目錄管為什麼選它與實測數字。並把「照 Kotlin 既有」改成「指路常數沿用 Kotlin 的形式、目標選技能文件(同 `_LINT_STACK_ADVICE`)」。

### 對齊成立
- 共用判斷函式 `_lint_stack_unwired` 的邊界合理:只抽鍵名與副檔名兩個參數,沿用 `_stack_ext_counts`、`_is_toolchain_repo`、`_lint_load_and_validate`。`_kt_lint_unwired` 改成薄包裝,Kotlin 對外行為不變。
- 命名與位置跟鄰居一致:`_SWIFT_LINT_UNWIRED`、`_SWIFT_LINT_WHY`、`_SWIFT_LINT_TEMPLATE_HOME`、`_swift_lint_template`、`_swift_lint_advice`、`_init_swift_lint_hint`,都緊接在 Kotlin 那組旁邊。init 掛在 `_init_additive_setup` 與 `_init_kt_lint_hint` 並列。
- 健檢裡通用「沒有接 linter」那則的避讓,改成 `(_kt_unwired or _sw_unwired)`,延伸既有 elif,沒另立機制。Swift 與 Kotlin 各自獨立判,不接在 eslint 那段之後。
- 範本命令單一來源:`_SWIFT_LINT_TEMPLATE_CMD` 一份,技能文件不另貼命令。測試用 `getattr(m, "_SWIFT_LINT_TEMPLATE_CMD")` 對命令字串,並檢查技能文件沒有命令與節名存在。
- S10 把 Swift 加進既有 `t_doctor_lint_templates_pass_lint_check` 的案例表,沒另寫一份格式驗證。範本驗證用 `_lintcheck_validate`、`_printed_lint_templates`、`_doctor_f_section`、`_lint_hint_repo`,沒有重寫。
- 真 SwiftLint 測試用既有的 `_lng_module`、`_lng_repo`、`_lng_declare(ext="swift")`,跟 detekt 那支同形。
- 翻紅說明的寫法跟鄰居一致。Kotlin 的兩支現有測試(S5、S9)原樣保留。
- 〈不做〉與〈實務隱患〉承認的限制,我沒找到哪條其實已有既有機制解掉。沒裝工具時推送前自動放行並記帳是閘對所有技術棧的既有行為。就地關告警、基準檔、回合結束檢查都已指到別的計劃或 Issue。
- `lumos-cli-lifecycle` 與 `lint-declaration-health` 兩篇的落點正確:init 收尾那句進前者,健檢與判斷進後者。

總結:最高等級 minor,blocking 共 0 條
