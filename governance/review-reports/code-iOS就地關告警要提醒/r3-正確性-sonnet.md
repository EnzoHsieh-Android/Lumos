severity: minor

### F1 理由整段寫成 Unicode 跳脫時照擋,這次修補帶進來的

severity: minor

blocking: 否

引句:「has: { any: [ { kind: line_str_text }, { kind: multi_line_str_text } ], regex: '[\p{L}\p{N}]' }」

file: `configs/ast-grep/swift/rules/sw-suppress-no-reason.yml:26`

依據: repro: `swiftc -typecheck -swift-version 5` 加上 `ast-grep scan --filter sw-suppress-no-reason`,修前與修後規則各掃一次

```
@diagnose(DeprecatedDeclaration, as: ignored, reason: "\u{820A}\u{7CFB}\u{7D71}") func q() { old() }
swiftc=SILENCED  new=1 old=0
```

- **輸入與路徑**:上面這行的理由實際是三個中文字,編譯器收下,告警也關掉了。語法樹把每個 `\u{…}` 當跳脫節點,字串裡沒有任何 `line_str_text`,所以 `not has` 不成立,照報。
- **影響**:寫了理由卻被擋。實務上很少有人這樣寫,改寫成一般字元就能過。
- **歸因**:有證據的修復回歸。同一案例修前(8d19d59d8)報 0,修後(f93122956)報 1。

### F2 disable 後面是空格加 tab 時,SwiftLint 真的關掉,規則抓不到

severity: minor

blocking: 否

引句:「regex: '^//([^/].*)?swiftlint:\s*disable(:(next|this|previous))? +\S'」

file: `configs/ast-grep/swift/rules/sw-suppress-no-reason.yml:17`

依據: repro: `swiftlint lint --no-cache --reporter json A.swift` 對照 `ast-grep scan`,A.swift 第二行是 `let z = try! load()`

```
'// swiftlint:disable \tforce_try'       disabled=True reported=0   old=0
'// swiftlint:disable:next \tforce_try'  disabled=True reported=0   old=0
'// swiftlint:disable  \tforce_try'      disabled=True reported=0   old=0
```

- **輸入與路徑**:` +` 吃掉空格後,下一個字是 tab,`\S` 對不上,整條不成立。SwiftLint 照樣把 `force_try` 關掉。
- **範圍**:只有 tab、沒有空格時 SwiftLint 不認,這點計劃寫的是對的。漏的只有空格後面接 tab。這種寫法很刻意,一般不會出現。
- **歸因**:有證據的原有漏查。註解那一半修前修後沒改,兩版都報 0。

### F3 訊息裡新加的 gates.md 指路拿掉,測試照樣全綠

severity: minor

blocking: 否

引句:「_SWIFT_PACK_TEMPLATE_HOME = "swift-idioms 技能的 gates.md〈回合結束檢查〉"」

file: `scripts/lumos:44750`

依據: repro: 在複本把 `scripts/lumos` 裡的 `技能的 gates.md〈` 全改回 `技能的〈`(3 行),再跑 `-k t_swift` 與 `-k t_init_swift`

```
151 passed, 0 failed
9 passed, 0 failed
```

- **壞在哪**:兩節已經搬頁,健檢、初始化與建議句要靠 `gates.md` 這個字才指得到地方。現有斷言只查節名。
- **影響**:改壞後還能靠入口頁的指路表找到,所以只算覆蓋不足。
- **同類小缺口**:原本整份 SKILL.md 都不准出現 `swiftlint --reporter sarif`,現在只查 gates.md。我在入口頁加回這句,`t_swift_lint_template_valid` 與 `t_swift_rulepack_docs` 仍然全綠。
- **歸因**:未判定。這是搬頁帶出的測試缺口,跟這次修補無關。

### 修補鏡頭三問

**① 原問題的修復效果有什麼行為證據?** 同一案例修前、修後各掃一次,編譯器都確認告警真的被關掉(`SILENCED`)。

| 修復案例 | 修前 | 修後 |
|---|---|---|
| 群組名前的行註解含逗號 | 0 | 1 |
| 群組名前的區塊註解含逗號與引號 | 0 | 1 |
| 註解裡寫 `reason: "x"` | 0 | 1 |
| `@ diagnose(` | 0 | 1 |
| `@diagnose (` | 0 | 1 |

另外 `@/* c */diagnose(`、`@` 換行再接 `diagnose(`、`@diagnose/*c*/(` 三種也是修前 0、修後 1。

**② 正常、錯誤與相鄰路徑是否仍成立?**

| 保留案例 | 修前 | 修後 |
|---|---|---|
| 單行理由 | 0 | 0 |
| 多行字串理由 | 0 | 0 |
| `as: warning` | 0 | 0 |
| 空理由 | 1 | 1 |

- 跳脫引號理由與 `as: error` 只由修後的測試涵蓋(`-k t_swift` 共 151 過、0 敗),修前沒有逐案重跑。
- 註解那一半的規則段落沒有改動。
- 宣告位置掃過約 40 種(型別、extension、init、deinit、subscript、各種 accessor、區域宣告、import、case、typealias、協定需求等)。凡是編譯器確實關掉告警的,修後規則都有報;例外只有上面 F1 那種反向誤擋。
- 模組限定寫法 `@Swift.diagnose` 編不過,不算漏。

**③ 新發現的同一案例修前、修後結果?** F1 是修前 0、修後 1。F2 兩版都是 0。F3 與修前修後無關。

**未驗範圍**:其他版本的 swiftc 與 SwiftLint、Linux、在真的 Xcode 專案裡跑。

### 這輪五個重點的結果

- **① 抓不到的關法**:SwiftLint 實跑約 35 種註解,只找到 F2。陣列、呼叫參數、鏈式呼叫、switch、字串插值、BOM、只用 CR 換行等位置都有抓到。
- **② 有理由卻照擋**:只找到 F1。
- **③ 照訊息做能不能過**:兩種補法實測都通過,而且告警仍然是關掉的。S3 的端到端測試通過。
- **④ 搬頁**:拿 5f18e8d57 的原入口頁逐行比對,少掉的行都是刻意改寫(指路改成 gates.md、兩條改三條、「閘看不到」那句補充),沒有漏搬。`scripts/lumos`、技能手冊與 linter 目錄裡的指路都改到了。安裝是整個資料夾做連結,新頁會跟著走。
- **⑤ 改過的測試**:只有 F3 那兩處小缺口。

### 固定席筆記

- **lumos-cli-lifecycle**:不影響。`scripts/lumos` 只改字串與一個上限數字,沒碰重新注入的邏輯。
- **bound-tests-gate、guard-kill**:不影響。閘的判定、回傳碼與 JSON 輸出都沒改。
- **測試假綠形態**:不影響。新增的 S3 測試先確認擋得下,再用補理由做對照;修補新增的案例在舊規則下確實不報,走得到被測分支。
- **design-loop、lumos-cli-read**:不影響。沒碰處置閘與搜尋濾網。
- **swift規則包**:一致。筆記寫接閘三條、停放兩條,並收了新頁與新規則檔。
- **lumos-refcheck 與「超出上限只列名」的各篇**:一起答。這次沒改它們管的邏輯,只有說明字串、技能上限數字與測試,我沒有逐篇打開。
- **新增殘留**:派工鏡頭說算不出來,我自己查了。`docs/.governance-log.jsonl` 在審查範圍內新增的行沒有含 residual 的,`governance/residual-index.json` 沒有差異。所以沒有換編號或改字重問的情形,第二代理那一問不適用。
- **pitfalls**:沒有新命中。

### 實際跑過的指令

- `git clone --shared` 到本席暫存目錄,修改實驗都在複本做。
- `swiftc -typecheck -swift-version 5`、`ast-grep scan`(修前與修後規則)、`swiftlint lint`。
- `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k`:

| 關鍵字 | 結果 |
|---|---|
| `t_swift` | 151 過、0 敗 |
| `t_lint_new_worktree_swift` | 6 過、0 敗 |
| `t_skill` | 130 過、0 敗 |
| `t_xcodebuild_sarif_docs` | 5 過、0 敗 |

本席暫存目錄已刪。我沒有改 `/Users/enzo/harness/lumos-ios-l1`。收尾時那裡的 `docs/.governance-log.jsonl` 顯示有改動,多出的一行是 18:12 的 fix-check 通過紀錄,應是編排者背景在跑的那一項寫的。

總結:最高等級 minor。
