severity: minor

### A1 新問題單的 about_code 沒指到出問題的那份技能文件
severity: minor
blocking: 否,只是筆記掛點跟鄰居不一致,問題單的結構本身是對的
引句:「照 C# 技能文件〈檢查閘接法〉最後一條驗接法(開分支、加一條沒用到的變數、提交、跑新增告警閘)」
依據: file: `docs/lumos-toolchain-knowledge/Issues/資安護欄手冊的工具清單欄位漏列兩個必填鍵.md:8`

- **既有做法**:缺陷出在技能文件或手冊時,問題單的 `about_code` 指向那份文件。例子有 `資安護欄手冊的工具清單欄位漏列兩個必填鍵.md:7-8`、`派工鏡頭跨repo用不了的說明埋太深.md`、`放行檔要在表態前提交的順序沒人講.md`(後者同時列了 `scripts/lumos` 與技能文件)。
- **這裡哪裡不一樣**:`Issues/CSharp檢查閘接法的驗法會被提交掛鉤擋下.md` 要改的是 `skills/csharp-idioms/SKILL.md:182`,它的〈什麼條件算修好〉也這樣寫,`about_code` 卻只列了 `scripts/lumos`。以後改那份技能文件時,按檔查牽連可能查不到這張單。
- **建議**:`about_code` 改列 `skills/csharp-idioms/SKILL.md`;要保留提交掛鉤那一面,就再加掛鉤的檔。

### 問一:分層與依賴方向
對齊。
- 這次修補在 `scripts/lumos` 只改了 `_swift_lint_advice`(`scripts/lumos:44743`)回傳的字串,沒有新增函式、呼叫或依賴。
- 它仍跟 `_kt_lint_advice`(`scripts/lumos:44776`)並列,同由健檢 F 段呼叫(`scripts/lumos:4608`、`4612`)。
- 技能文件的改動留在 `skills/swift-idioms/SKILL.md` 的〈檢查閘接法〉節內,「怎麼接」放技能文件,跟 C# 那一節的放法一樣。
- 測試仍改在原本的 `t_swift_lint_template_valid`(`scripts/test_lumos.py:127122`)。

### 問二:命名與錯誤處理
除 A1 外對齊。
- 「先更新專案內附的工具」的講法跟 C# 的「先更新工具再加宣告」(`skills/csharp-idioms/SKILL.md:165`)同義。
- 測試檔預設不擋、用 `lint_new.include_test_paths` 打開的寫法,跟 C#(`skills/csharp-idioms/SKILL.md:167`)同一個設定鍵、同一種 JSON 寫法。
- `no-files`、`no-config` 直接沿用閘既有的狀態名,沒有另取名字。
- 新問題單的 `FLAG`、`PITFALL` 加 `[出處:]` `[根因:]` `[repro:]`,以及四段標題(症狀、根因、現在怎麼繞、什麼條件算修好),跟 `Issues/新增告警閘的快照路徑讓工具設定檔的相對排除失效.md` 一致。
- 測試的新斷言沿用 `check(...)` 加編號標籤。比對前把全形逗號換半形,也有前例(`scripts/test_lumos.py:6799`)。

### 問三:第二種做法
沒有引入。
- Swift 的驗法(不提交、用 `git stash create` 比對)跟 C# 那一節的「開分支再提交」(`skills/csharp-idioms/SKILL.md:182`)不同。計劃〈範圍〉第 3 項寫了理由:宣告檔會跟著實驗提交一起被退掉,提交掛鉤也會擋下只改程式的提交。
- 這個理由成立,C# 那邊的舊寫法也已另開問題單追蹤,所以不報。
- 「不偵測 `parent_config`,改教人用行為驗」在計劃〈不做〉有交代理由,也成立。
- 沒有新增測試輔助函式,也沒有重做鄰居已有的函式。

不對齊共 1 條,其中 major 0 條。
