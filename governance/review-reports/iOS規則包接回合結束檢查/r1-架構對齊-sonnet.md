severity: minor

審的是凍結快照 `/Users/enzo/harness/lumos-ios-l1/governance/review-reports/iOS規則包接回合結束檢查/r1-snapshot.md`。整體照著鄰居的形狀走，沒有看到第二套引擎、第二套自檢或跨層直呼。

## 1 分層與依賴方向

跟鄰居一樣。
- 規則包只放規則、設定和樣本，判定仍走共用的 `check.py --alert-pack`。
- 消費專案一樣在 `.lumos/lint.json` 宣告，回合結束檢查和新增告警閘的程式不改。
- 健檢提醒沿用共用判斷與 Kotlin 範本的工具鏈路徑算法，再把路徑那段抽成共用函式，方向是收斂。
  - file: `scripts/lumos:44964`（`_lint_stack_unwired`）
  - file: `scripts/lumos:45020`（`_kt_lint_template`）
- 三級目錄加三支 sgconfig、`rules-review/.gitkeep` 與 `configs/ast-grep/csharp/` 相同。

## 2 命名與錯誤處理

跟鄰居一致。
- 規則 id 前綴 `sw-` 對應 `cs-`、`kt-`；型錄代號 `SGS-` 對應 `SGC-`。
- 提醒字句「Swift 規則包沒接」對應既有的「Kotlin 規則包與 detekt 沒接」。
- 不計問題數、工具鏈本體與壞 JSON 不印，跟 `_lint_stack_unwired` 相同。
- 回退時「設定檔不在就記沒檢查到、放行」沿用既有行為。
  - file: `scripts/lumos:4606`
  - file: `scripts/lumos:44964`

空 catch「有註解就不報」跟 C# 那條相反，我查了理由，成立：
- 計劃列了業界判準（Checkstyle、Dart）和實測數字（7 處只有註解，其中 5 處寫了理由）。
- 代價（可以補一行空話過關）也寫明了。
- 這條不列發現。

## 3 第二種做法

沒有引入新的機制。有兩處跟鄰居的守法或單一來源不完全對齊，見 F1、F2。

另外，「`lint.json` 的 swift 鍵底下全是 ast-grep 命令」是照命令內容判斷有沒有接，Kotlin 只看鍵在不在。這是兩支宣告檔並存逼出來的，不列發現。實作時第一個詞的認法宜跟 `_lint_wt_allow` 一致，也就是 shlex 切詞後第一個詞恰好是 `ast-grep`（file: `scripts/lumos:52607`）。

### F1 產生碼與測試檔的略過清單，改用行為測試守，沒用共用自檢的守法

severity: minor
blocking: 否

引句:「共用自檢檢查略過清單的那個開關只認 C# 的檔名,這一包不帶它,略過清單由條款 S5 的測試守。」

鄰居 C# 的不變量是「每條規則都帶同一份 `ignores`」，由共用自檢的 `--require-ignores` 逐規則、逐項檢查。
- file: `configs/ast-grep/kotlin-android/check.py:2411`
- file: `configs/ast-grep/kotlin-android/check.py:2445`

Swift 這邊改成另寫行為測試。照預期值表，S5 只拿空 catch 掃四支檔，沒涵蓋另外三條規則，也沒涵蓋 `*Test.swift`、`*TestCase.swift`、`*.pb.swift`、`*.grpc.swift`。所以某條規則漏抄清單時，沒有東西會紅。

結構仍然對，只是守得比鄰居弱。⚠ 如果認定這算「鄰居已有同功能卻另寫」，可以升 major，我判不到那麼高。

對齊的做法二選一：
- 讓 `--require-ignores` 的必備清單依語言給值。
- 至少讓 S5 的測試逐規則、逐項檢查清單。

### F2 樣本排除要補 `.swift`，但沒說掛在哪個來源

severity: minor
blocking: 否

引句:「主程式裡樣本路徑的那條比對式、`.lumos/config.json` 的認家略過清單。不補的話,Swift 壞例樣本會被風險掃描當成新寫的壞碼。」

既有的 `_RULEPACK_SAMPLE_RE` 不是手列副檔名。除了寫死的 `\.kts?`，其餘由 `_CHOICE_LANGS` 衍生，註解寫明只有這一份定義。C# 是因為有選擇點語言表才自動涵蓋到。
- file: `scripts/lumos:104092`
- file: `scripts/lumos:103787`
- file: `.lumos/config.json:39`

Swift 沒有選擇點包，所以實作時只能在比對式裡再寫死一個副檔名，或硬塞進語言表。後者會讓 Swift 被當成有選擇點支援，是錯的。

計劃應寫明：比照 `\.kts?`，在同一條比對式裡加一項，不進 `_CHOICE_LANGS`，也不另開第二條比對式。⚠

## 4 落點

合理。
- `Systems/swift規則包` 另開：比照 `csharp規則包`、`kotlin規則包` 一語言一篇。`skills/swift-idioms/SKILL.md` 目前沒有任何節點的 `about_code` 列它，歸這篇跟 C# 技能文件歸 `csharp規則包` 相同。型錄放在同名技能資料夾的 `checks-catalog.md`，節名〈告警型錄〉也一致。
- `Systems/lint-declaration-health`：既有的 Kotlin、SwiftLint 健檢提醒決策都記在這篇，續寫在這裡正確。
- `Systems/lumos-cli-lifecycle`：`_swift_lint_unwired` 的判法改了，init 收尾的提醒行為跟著變，那篇已經記著這則提醒，列入正確。
- linter 精選目錄的 Swift 段只指路，跟 Kotlin 的放法相同。

沒有跑任何實驗，沒建臨時目錄，也沒改 repo。

不對齊共 2 條,其中 major 0 條
