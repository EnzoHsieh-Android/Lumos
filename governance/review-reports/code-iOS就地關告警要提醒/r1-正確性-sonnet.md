severity: major

發現一個能真的關掉告警、規則卻抓不到的寫法(F1),其餘三條是 minor。

### F1 `swiftlint:` 後面多一個空白,告警照樣關掉,規則完全不報
severity: major
blocking: 是
引句:「regex: 'swiftlint:disable'」
file: `configs/ast-grep/swift/rules/sw-suppress-no-reason.yml:14`
依據: repro: `printf 'func f() {\n// swiftlint: disable:next force_try\nlet a = try! g()\n}\n' > A.swift; swiftlint lint --quiet --no-cache A.swift; ast-grep scan -c /Users/enzo/harness/lumos-ios-l1/configs/ast-grep/swift/sgconfig.yml A.swift`

```
swiftlint:
A.swift:3:5: error: Identifier Name Violation: Variable name 'a' should be between 3 and 40 characters long (identifier_name)
(沒有 force_try,已被關掉;同一段拿掉註解那行會報 force_try)
ast-grep:
(無任何輸出,rc=0)
```

- **輸入與結果**:SwiftLint 0.65.1 下,以下寫法都真的關掉了 `force_try`,規則全部 0 筆:
  - `// swiftlint: disable:next force_try`
  - `// swiftlint:  disable:next force_try`(兩個空白)
  - `// swiftlint:` 後接一個 tab 再接 `disable:next force_try`
  - `// swiftlint: disable all`
  - `// swiftlint: disable force_try`
  - 行尾的 `// swiftlint: disable:this force_try`
- **壞在哪**:第 14 行要求 `swiftlint:disable` 連在一起,註解節點比不到,第 15 行的理由檢查根本不會走到。整個檔案都能不寫理由關掉,收工前與推送前兩道閘都放行。
- **已知漏清單**:規則檔頭、型錄和計劃都沒有列這一型。
- **修法方向**:兩行的 `swiftlint:` 後面都改成允許空白(`swiftlint:\s*disable`),並在 S1 測試補這幾個輸入。`swiftlint : disable` 這種冒號前有空白的寫法,實測不會關掉告警,不用收。

### F2 有寫理由的 `@diagnose` 仍被擋:多行字串,或理由以跳脫引號開頭
severity: minor
blocking: 否
引句:「not: { regex: '\breason\s*:\s*#*"[^"]*[\p{L}\p{N}]' }」
file: `configs/ast-grep/swift/rules/sw-suppress-no-reason.yml:20`
依據: rule:Projects/iOS就地關告警要提醒_計劃#S2

- **輸入一**:`reason: """` 換行 `legacy API` 換行 `"""`。
- **輸入二**:`reason: "\"old\" api"`。
- **結果**:兩個都通過 `swiftc -typecheck`,棄用告警確實被關掉,但規則仍報「沒寫理由」。
- **原因**:`[^"]*` 在第一個引號之後馬上又碰到引號,找不到任何文字。
- **影響**:違反 S2 的「有理由的不報」。改寫成一般單行字串就能過,而且這兩種寫法少見,所以列 minor。

### F3 `as:` 與 `ignored` 之間夾註解,告警關掉但不報
severity: minor
blocking: 否
引句:「regex: '\bas\s*:\s*ignored\b'」
file: `configs/ast-grep/swift/rules/sw-suppress-no-reason.yml:19`
依據: rule:Projects/iOS就地關告警要提醒_計劃#S2

- **輸入**:`@diagnose(DeprecatedDeclaration, as: /* c */ ignored)` 接 `func q() { old() }`。
- **結果**:swiftc 6.4.4 編譯通過且沒有棄用告警,規則 0 筆。
- **影響**:要刻意才寫得出來,在單人、依序操作的威脅模型下影響小。可以列進已知漏。

### F4 區塊註解與 `///` 文件註解其實關不掉告警,卻照擋,文件也說它們算
severity: minor
blocking: 否
引句:「單行、行尾、區塊註解與四種變體都算」
file: `docs/lumos-toolchain-knowledge/Projects/iOS就地關告警要提醒_計劃.md:65`
依據: repro: `swiftlint lint --quiet --no-cache` 掃下列各例,輸出仍有 `(force_try)`

```
/* swiftlint:disable force_try */                  -> force_try 照報,規則報 1
let a = try! g() /* swiftlint:disable:this force_try */ -> force_try 照報,規則報 1
/* swiftlint:disable:next force_try - why */       -> force_try 照報,規則放行
/// swiftlint:disable:next force_try               -> force_try 照報,規則報 1
```

- **實測結果**:0.65.1 不認區塊註解和 `///` 裡的關閉指令。
- **影響**:擋下訊息教人「補一句理由」,補完閘會過,但那行指令本來就沒有作用,SwiftLint 的告警照樣在。這是多擋,不是漏擋。
- **附帶**:型錄與規則檔頭列的已知漏「一段區塊註解放兩個關閉指令」,在這個版本也不會真的關掉任何東西。
- ⚠ 其他 SwiftLint 版本的行為我沒有驗。

### 其他鏡頭(沒有發現)

- **照擋下訊息做**:`disable`、`disable all`、`:next`、`:this`、`:previous` 加上 ` - 理由` 後,SwiftLint 仍然關得掉,規則也放行。帶 `reason:` 的 `@diagnose` 也一樣(F2 的兩種寫法除外)。
- **搬頁**:兩節拿 `5f18e8d57` 的原文對過,差異只有三處:「兩條」改「三條」、新增 SGS-5 三行、「已知的洞」第一條補半句,沒有漏搬或改字。
- **指路**:入口頁有連到 `gates.md`,並列出兩個節名。`scripts/lumos` 與 lumos-project-notes 裡仍寫「swift-idioms〈檢查閘接法〉」,從入口頁分流表找得到。
- **改過的測試**:改讀新頁後,斷言沒有放寬。S1、S2 測試缺 F1、F2 那幾種輸入。
- **註解位置**:陣列、enum case、switch、鏈式呼叫、SwiftUI body、`#if`、字串與 regex 之後等約 20 種位置的行尾註解都抓得到。

### 固定席筆記

- **lumos-cli-lifecycle**:不影響。`scripts/lumos` 只改一個技能大小上限值,re-inject 沒動。
- **bound-tests-gate、guard-kill、design-loop、lumos-cli-read**:不影響。擋閘邏輯、guard kill、處置閘、search 的程式都沒改。
- **測試假綠形態**:不影響。這次沒有修 bug 的還原釘;S3 有「先擋下、補理由後放行」的對照。
- **swift規則包**:筆記已同步成接閘三條。但「就地關掉沒寫理由才擋」在 F1 的寫法上不成立。
- **lumos-refcheck 與超出上限只列名的節點**:依 diff 內容判不受影響,改動只有新規則、文件、測試和一個上限常數;我沒有逐篇打開。
- **新增殘留**:範圍內 `governance/residual-index.json` 沒變。`.governance-log.jsonl` 新增三列是 spec-gate、anchor-approve、nodehome-check,沒有 residual-ask。所以沒有換編號或改字重問,也沒有第二個代理需要比對。
- **角色卡與證據包**:派工詞尾端沒附前後端卡,也沒有證據包。

### 實際跑過的指令

- `git clone --shared` 到自己的席位目錄。
- 用小檔案對照跑 `swiftlint lint`、`swiftc -typecheck -swift-version 6`、`ast-grep scan`。
- `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k t_swift`:146 passed。
- 同上 `-k suppress`:36 passed。
- 同上 `-k skill`:332 passed。
- `git diff --stat`、`git status`,以及兩節原文比對。

做完已刪掉自己那一層臨時目錄,沒有改動 `/Users/enzo/harness/lumos-ios-l1`。
