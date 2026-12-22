severity: major

### F1 `.swiftlint.yml` 的 `excluded`/`included` 在快照裡全部失效,範本會擋下專案自己排除的檔
severity: major
blocking: 是,照範本接上後,使用者排除的資料夾(Pods、Carthage、Generated 之類)只要被改到就會被誤擋,且加 `--force-exclude` 也救不了。
引句:「SwiftLint 會自己找專案根目錄的設定檔,沒有就用預設規則」

位置:〈實務隱患〉設定檔那條,以及〈範圍〉3 的範本命令。

原因:閘在專案根目錄執行命令,檔案卻是 `.lumos/lintbase-*/head/…` 底下的快照。SwiftLint 讀到的是根目錄那份 `.swiftlint.yml`,它的 `excluded`/`included` 是相對專案根解析的,對不上快照路徑。巢狀設定檔不處理這兩個鍵。

重現(自造 repo,宣告就是範本命令):
- 設定檔寫 `excluded: [Pods, Carthage]`。提交只改 `Pods/AFN/A.swift` 與 `Carthage/Checkouts/X/B.swift`,各新加一個 `try!`。
- `lumos lint-new --diff HEAD~1..HEAD` 輸出:
  ```
  擋下:... (2 條新增告警)(狀態 blocked)
  - Pods/AFN/A.swift:2 [force_try] ...
  - Carthage/Checkouts/X/B.swift:2 [force_try] ...
  ```
- 同一份設定直接跑 `swiftlint lint --quiet`(不給檔案),Pods/Carthage 的告警是 0 條。
- 設定改成 `excluded: [Excluded]`,範本命令加 `--force-exclude` 後閘照樣擋 `Excluded/Ex.swift:4`。
- `included: [Sources]` 下,直接 `swiftlint lint Excluded/Ex.swift` 也照掃,所以 `included` 同樣失效。

Pods 與 Carthage 是 iOS 專案裡最常被 `excluded` 的目錄,閘本身也不略過它們(`_stack_changed_ok` 只略過測試路徑等)。spec 沒把這項寫進已知的洞,也沒規劃配套。

### F2 命令長度的窗口:不是「擋下」而是靜默自動放行
severity: minor
blocking: 否,這是文字與已知限制不精確,閘本身沿用既有行為。
引句:「閘會把這條命令記成「命令太長沒跑到」並擋下(不是放行)」

位置:〈實務隱患〉的佔位符那條。

重現:用 `_lint_cmd_with_files` 與 `_lint_spawn` 組出不同檔數的命令,另以 `subprocess.run(shell=True)` 跑同一條命令對照(macOS `ARG_MAX`=1048576)。
- 命令約 970KB 與 998KB:能開起 sh,swiftlint 跑得動。
- 命令 1,026,071 位元組:`_lint_spawn` 開得起來,但 `/bin/sh` 去 exec swiftlint 時回 `rc 126 Argument list too long`,沒有產出報告。
- 命令 1,053,831 位元組以上:`_lint_spawn` 回 `too_long`,這才是 spec 說的擋下。
- 7000 個檔的真實 `lint-new` 輸出 `狀態 env-unavailable ... 這條命令跑不出可解析的結果(工具沒裝/逾時/拉不到規則)`,等於自動放行,耗時 2:43。

所以約 1.00 到 1.05MB 的窗口,以及更大的案子遇到逾時,都是 fail-open,不是 spec 寫的擋下。對照:2000 個檔正常完成,耗時 54 秒、clean。首次推送整個專案的情形(空樹起點)最容易碰到。

### F3 檔名含 `%XX` 時報告位置被錯誤解碼
severity: minor
blocking: 否,只影響報告與放行指令的檔名精確度,差集仍然運作。
引句:「給檔案清單時位置是專案相對路徑、對得上」

重現:SwiftLint 的 SARIF `uri` 是原始路徑(`"uri" : "dir 100%/a%20b #1.swift"`,沒有百分號編碼)。`_lint_rel_to_root` 對它做 `urllib.parse.unquote`:
- `a%20b #1.swift` 被報成 `a b #1.swift`
- `d%41.swift` 被報成 `dA.swift`

專案目錄名含空白、中文、單引號都正常;含 `%` 的檔名才會錯。檔名錯了之後,`_lint_new_key` 讀不到該檔的片段(推論,我沒實測比對結果),可能退成「規則+檔名+訊息」的弱比對。這屬於既有程式問題,spec 的「對得上」宣稱沒涵蓋它。

### F4 S6 的「沒裝就略過、不算通過」做不到
severity: minor
blocking: 否,這是措辭與機制不符。
引句:「本機沒裝 SwiftLint 時這支測試要明講跳過、不算通過」

位置:S6 與〈實務隱患〉最後一條。

`check()` 只計 ✓ 與 ✗,印一行字後 `return` 在執行器裡就是通過。已寫好的測試也只印 `(本機沒有 swiftlint,略過真跑)`,而且前面的靜態那一條 `check` 已經先記了 ✓。沒有「略過」這個狀態,CI(ubuntu-latest)會把它當通過。detekt 那兩支測試是同樣寫法。

S6 的案例穩定:我照測試內容造了 Alpha/Beta,新增只有 `force_try` 一條,沒有連帶報別的規則。Beta.swift 用的 `data` 與 `value` 都不觸發識別字長度,所以斷言不會被擾動。

### F5 〈實務隱患〉的設定檔描述與實際行為不符,也漏了幾個限制
severity: minor
blocking: 否,這些該寫進已知限制。
引句:「那種專案在快照裡會用預設規則跑」

- **根目錄的設定檔來自工作樹,不是快照**:命令在專案根執行,根目錄 `.swiftlint.yml` 一律用工作樹那份。把它改成停用 force_try 但不提交,閘判 clean。快照只影響祖先目錄裡的巢狀設定檔(`Sources/.swiftlint.yml` 有被複製進快照並生效)。
- **`.swiftlint.yaml` 的描述不對**:SwiftLint 本身不讀 `.yaml` 副檔名。我把根設定改名後,直接跑 SwiftLint 也套用不到,所以不是閘特有的缺口。
- **`parent_config`**:根目錄的相對 `parent_config` 正常生效。
- **`analyzer_rules`**:`swiftlint lint` 不執行它,報告裡完全沒有,不會報錯。閘因此永遠看不到分析器規則的告警,spec 沒提。
- **Swift 語法錯誤**:`func ( {{{` 只會產出無關的 `trailing_whitespace` 之類告警,SwiftLint 不報語法錯,rc 為 0。語法壞掉的檔會被當乾淨。
- **自訂規則**:`custom_rules` 的正規式在快照裡跑得動,結果與直接跑一致。以 `^Sources/` 開頭的 `included` 在兩邊都對不上(比對的是絕對路徑),不是閘的問題。

### 沒問題的實測項
- **範本與 lint-check**:範本命令存成宣告檔後,`lint-check` 與 `lint-check --smoke` 都回健康。
- **路徑**:檔名或資料夾名含空白、中文、單引號,深層子資料夾,專案根目錄名含 `%`、空白、中文、單引號,經 `/tmp` 與 `/private/tmp` 符號連結,以及子目錄符號連結下的專案,報告檔名都對得回專案檔。
- **改動型態**:改名(內容沒動)、刪除、新增、只改空白的檔都符合預期。只改空白會產生新的 `trailing_whitespace` 與 `vertical_whitespace`,屬於正確的新增。
- **既有告警下移**:舊 `try!` 往下移三行(上方加三行註解),不被算成新增。
- **空結果**:乾淨的檔會產生 `results: []` 的報告檔,閘判 clean。
- **旗標**:不加 `--quiet` 只多印進度文字,報告內容相同。`--strict` 把 warning 升成 error、`--lenient` 降成 warning,報告內容不變,而閘的指紋不含等級,不受影響。
- **`<實測>` 表重跑**:假執行檔(rc 133、不產報告)與路徑裡沒有 swiftlint 都是 `env-unavailable`,訊息分別是「跑不出可解析的結果」與「沒裝 swiftlint」,與表一致。「下一行停用」註解的告警不出現在報告,也一致。
- **資料夾參數的路徑**:資料夾或絕對路徑參數時,SARIF `uri` 是 `tmp/lumos…`,少掉 `/private`,與 spec 說法一致。我在 `/private/tmp` 實體路徑底下也一樣,所以我沒辦法證明它「只在符號連結下才發生」。閘給的是快照絕對路徑且在專案根執行,報告位置是專案相對路徑,所以不受影響。
- **快取**:SwiftLint 快取在 `~/Library/Caches/SwiftLint`,只有 704K。

### 實務隱患鏡頭
- **可用性/誤擋**:有,見 F1。
- **靜默放行**:有,見 F2。工具沒裝與工具鏈崩潰的自動放行 spec 已寫。逾時也走同一條 fail-open。
- **效能**:2000 個檔約 54 秒,7000 個檔約 163 秒。預算 300 秒,更大的首次推送會逾時而放行。
- **資安/注入**:無。檔名經 `shlex.quote`,單引號與空白實測都沒問題,也不呼叫外部服務。
- **資料/不可逆**:無。快照在 `.lumos/lintbase-*`,跑完會刪,我跑完沒有殘留。
- **併發**:依指示判範圍外。

總結:最高等級 major,blocking 共 1 條
