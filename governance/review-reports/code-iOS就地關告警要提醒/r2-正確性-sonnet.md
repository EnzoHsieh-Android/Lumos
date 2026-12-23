severity: major

### F1 修補造成回歸:diagnose 括號後、群組名前的註解只要含逗號或雙引號,規則就不報了
severity: major
blocking: 是
引句:「regex: '^@diagnose\([^,"]*,(\s|/\*[\s\S]*?\*/」
file: `configs/ast-grep/swift/rules/sw-suppress-no-reason.yml:20`
依據: repro: `swiftc -swift-version 6 -typecheck A.swift`,再用修前與修後兩版規則各跑 `ast-grep scan`

`A.swift` 的內容:

```swift
@available(*, deprecated) func old() {}
@diagnose(
  // legacy API, remove later
  DeprecatedDeclaration, as: ignored)
func g() { old() }
```

```
A.swift swiftc_warnings=0 before=1 after=0
no-attribute control: 2
```

- **走法**:新的正則要求 `(` 到第一個逗號之間不能出現 `,` 或 `"`。上例中 `[^,"]*,` 停在註解裡 `legacy API,` 的逗號,接下來要比到 `as`,實際是 ` remove later`,整條比對失敗。
- **編譯器**:告警確實被關掉,0 條;拿掉標記的對照組有 2 條。
- **同形輸入**:`@diagnose( /* a, b */ DeprecatedDeclaration, as: ignored)` 和 `@diagnose( // see "X"` 換行接群組名,實測也是編譯器 0 告警、修後規則 0 報、修前規則 1 報。
- **違反的約定**:條款 S2 寫明「各段之間夾註解也算」,規則檔開頭也寫各段之間可以夾註解。
- **測試**:`t_swift_rulepack_suppress_diagnose` 的夾註解案例都放在第一個逗號之後,或用不含逗號的 `/* a */`,所以照綠。
- **歸因:有證據的修復回歸**。修前版本是 `962590ca7` 的規則檔,修後是 `8d19d59d8`,同一支檔、同一套 ast-grep,結果由 1 變 0。

### F2 還有兩種寫法能關掉編譯器告警而不被報
severity: minor
blocking: 否
引句:「not: { regex: '\breason(\s|/\*[\s\S]*?\*/」
file: `configs/ast-grep/swift/rules/sw-suppress-no-reason.yml:21`
依據: repro: `swiftc -swift-version 6 -typecheck B.swift`,再用兩版規則各跑 `ast-grep scan`

```
B.swift swiftc_warnings=0 before=0 after=0
```

- **註解裡的 reason 被當成理由**:輸入 `@diagnose(DeprecatedDeclaration, as: ignored /* TODO reason: "later" */)`。`not` 那條正則比的是整個屬性的文字,分不出註解與真參數,所以放行,而真正的 `reason:` 參數並不存在。
- **`@` 與名稱之間有空白或註解**:`@ diagnose(…)` 和 `@/*x*/diagnose(…)` 在預設語言模式下編得過、告警關掉,規則不報。`@ diagnose` 在 Swift 6 模式是編譯錯誤,預設模式只給多餘空白的警告。
- 兩種寫法都很少見。
- **歸因:有證據的原有漏查**。註解 reason 那例兩版都是 0;`@ diagnose` 我也跑了修前規則,同樣是 0。`@/*x*/diagnose` 只跑了修後。

### 其他檢查結果(沒有發現)

- **SwiftLint 註解寫法**:我另跑了約 30 種寫法與位置(檔尾、空區塊、`else` 前、switch、參數列、`#if` 行、多行字串等),沒找到「SwiftLint 真的關掉 force_try、規則卻不報」的情況。
- **寫了理由卻照擋**:
  - `disable:next`、`disable:this`、`disable all` 三種接 `- 理由`,SwiftLint 照樣關得掉,規則不報。
  - 用破折號 `—`、全形空格或 tab 代替空格減號空格時會報。這些寫法 SwiftLint 仍會關告警,但不是文件寫的理由格式,照擋合理。
- **搬頁**:拿 `5f18e8d57` 的兩節與 `gates.md` 逐行比對,只有新增第三條規則的說明、「兩條」改「三條」、「閘看不到」那句改寫,沒有漏搬。`scripts/lumos`、`reference.md` 與入口頁的指路都改到 `gates.md`。
- **改過的測試**:讀接法內容的測試改讀新頁;文件測試同時查入口頁與新頁;沒看到變成抓不到錯的地方。我沒有重做逐項改壞的變異實驗。

### 修補三問

1. **原問題的修復效果**:
   - `//// swiftlint:disable:next force_try`(SwiftLint 不認):修前報 1,修後報 0,SwiftLint 仍列出 force_try。G1 這個案例已修好。
   - 多行字串理由:修前報 1,修後報 0,編譯器 0 告警。G2 這個案例已修好。
   - 冒號後空白、區塊註解、`///`、段間夾註解、跳脫引號:修後的測試通過,但我沒對這些案例跑修前版本,修前狀態未判定。
2. **相鄰與正常路徑**:
   - 行首 `//<tab>swiftlint:disable:next`:兩版都報。
   - `/* /* n */ */` 放在第一個逗號後:兩版都報。
   - 這次跑的 `-k t_swift_rulepack` 38 項與 `-k worktree_swift_suppress` 3 項全過。
   - diagnose 那條路不完全成立,見 F1。
3. **同一案例修前修後**:F1 是 1 變 0;F2 是 0 與 0。

**未驗範圍**:SwiftLint 與 swiftc 的其他版本、非 macOS、iOS 模擬器與 xcodebuild、20 個 App 的 978 處數字、全套測試。

### 固定席筆記

派工附的清單是同一批節點,逐組回答:

- **lumos-cli-lifecycle**:不影響。沒有碰 re-inject 或 sentinel。
- **bound-tests-gate、guard-kill、design-loop、lumos-cli-read**:不影響。`scripts/lumos` 只改了一個技能長度上限與幾句指路文字,閘的判斷、離開碼、JSON 輸出與搜尋都沒動。
- **測試假綠形態**:不影響。新測試有正反兩組案例,S3 有「補上理由就乾淨」的對照。F1 是覆蓋缺口,不是現場走不到。
- **swift規則包**(家筆記):F1 破壞它指向的條款 S2 行為。略過清單七項、分級與代號照舊。
- **lumos-refcheck 與只列名的各篇**:不影響。改動沒有碰它們管的程式路徑;這些只列名的筆記我沒有逐篇打開。
- **殘留**:派工段寫算不出來。我查了這個範圍的 `docs/.governance-log.jsonl` 新增列與 `governance/residual-index.json`,沒有 residual-ask 列,索引沒有改動,所以沒有要答的問答。
- **pitfalls manifest**:沒有命中。角色卡沒有附上,略過。

### 實際跑過的指令

- `git log`、`git diff`、`git show`(範圍 `5f18e8d57..8d19d59d8`,修前 `962590ca7`)
- `ast-grep scan`(修後規則,部分案例另跑修前規則)
- `swiftlint lint --only-rule force_try`
- `swiftc -typecheck`,含 `-swift-version 6`
- `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k t_swift_rulepack` 與 `-k worktree_swift_suppress`

實驗只在本席的 `/tmp` 目錄,已用字面路徑刪除;沒有改 `/Users/enzo/harness/lumos-ios-l1` 裡的檔。

總結:最高等級 major(F1)。
