severity: major

### F1 這次改的核心判準「跟直接跑一致」沒有任何斷言守住
severity: major
blocking: 是,改回修掉的單向驗法或把方向寫反,測試照樣全綠
引句:「check(f"⑦{where}:驗的步驟講到設定檔引用的那一份也要驗(閘讀不到它時不會提醒)", "引用別份設定" in how, how[:1500])」
依據: repro: 在臨時 clone(0717299)分別改壞,各跑 `env -u FORCE_COLOR LUMOS_TEST_TIMEOUT=600 python3.14 scripts/test_lumos.py -k swift_lint_template_valid`
```
baseline                                                    16 passed, 0 failed
M1 第 3 步判準整段換回「加只有那一份才打開的寫法,兩條都要被擋」  16 passed, 0 failed
M2 「閘不該擋」改成「閘也要擋」                               16 passed, 0 failed
M3 健檢建議的「加一個直接跑 swiftlint 會報的寫法(例:try!)」改回「加一個 try!」  16 passed, 0 failed
```
歸因:未判定。這條雙向判準是本次修補才寫進去的。我讀修補差異,修前的斷言只要求出現「只有那一份」,同樣分不出單向與雙向;我沒有另跑修前版的測試。

失敗場景:日後有人精簡措辭,退回「那一份的規則要被擋」。引用的設定只停用規則時,閘讀不到它反而擋得更多,使用者會當成接好了,而測試不會紅。

建議:對第 3 步與建議文字斷言判準本身,至少守住「直接跑」與「不該擋」兩個方向。更穩的做法是用真的 SwiftLint 造一個「只停用規則、放在 repo 外」的案例,斷言直接跑不報而閘擋。

### F2 測試位置那條斷言只查範例檔名有沒有出現,說法寫反也過
severity: minor
blocking: 否,只影響文件措辭的守衛
引句:「"MyAppTests/FooTests.swift" in sect and not pat.search("MyAppTests/FooTests.swift")」
依據: repro: 把技能文件的「不在內，當正式碼照擋」改成「也在內，預設不擋」後跑同一個子集
```
M5 invert MyAppTests claim   16 passed, 0 failed
```
歸因:未判定。這條斷言是本次新增,修前沒有對應檢查。

失敗場景:文件改成說 Xcode 的測試資料夾預設不擋,跟閘的實際行為相反,⑧ 照綠。閘那一側改認 `MyAppTests/` 時它會紅,這半邊有效。

建議:斷言範圍收到那一條 bullet,並查「照擋」這類結論字樣。

### F3 ⑧ 要求整節恰好一個 json 區塊,之後合理加一段範例就紅
severity: minor
blocking: 否,只是測試太死
引句:「check("⑧技能文件教的「測試位置也擋」設定真的有效", len(cfgs) == 1」
依據: repro: 在〈已知的洞〉加一段無關的 ```json 範例(`{"lint_new": {"gate": "warn"}}`)後跑同一個子集
```
✗ ⑧技能文件教的「測試位置也擋」設定真的有效  [{'lint_new': {'include_test_paths': ['swift']}}, {'lint_new': {'gate': 'warn'}}]
15 passed, 1 failed
```
歸因:未判定。斷言是本次新增。

補充:`sect` 是從〈檢查閘接法〉一路取到檔尾,後面新增的任何節有 json 區塊也會紅。

建議:只取含 `include_test_paths` 的那個區塊來驗。

### F4 健檢的三步沒講設定檔要先加進 git,照 `try!` 範例做會得到「接好了」
severity: minor
blocking: 否,技能文件第 3 步有寫,提交設定檔後閘就會生效
引句:「看有沒有擋,看完把加的刪掉;設定檔引用別份設定的」
依據: repro: `.swiftlint.yml` 打開 `force_unwrapping` 但沒有 `git add`,在 `Sources/Aaa.swift` 加一個 `try!` 和一個強制解包,跑建議的 `lumos lint-new --diff "HEAD..$(git stash create)"`
```
直接跑: force_try、force_unwrapping 兩條
閘:     擋下 …(1 條新增告警)  Sources/Aaa.swift:9 [force_try]
```
歸因:有證據的原有漏查。修補差異顯示修前的建議文字同樣沒有提交設定檔這一句。

失敗場景:第一次接的人照健檢三步只加 `try!`,看到擋下就以為接好了,其實閘用的是預設規則。如果那份設定一直沒提交,打開的規則永遠不會擋。

建議:第 ② 步補一句「`.swiftlint.yml` 要先提交」。

## 驗過成立

以下都在自造的小 Swift repo 用 swiftlint 0.65.1 實跑。
- **健檢三步**:`init --no-hooks` 有印 Swift 沒接的提醒,`doctor` 有印三步與範本。存成宣告檔後加 `try!`,閘擋下。
- **雙向判準,相對路徑指到 repo 外**:
  - 只停用 `force_try`:直接跑不報,閘擋,看得出沒讀到。
  - 打開 `force_unwrapping`:直接跑報,閘沒擋,看得出沒讀到。
  - `child_config` 打開規則:同樣看得出沒讀到。
- **repo 外絕對路徑**:本機上閘讀得到,跟文件一致。遠端網址抓不到時,直接跑與閘都退回預設,兩邊一致。
- **測試位置**:`Tests/AppTests/` 預設不擋(clean),`MyAppTests/` 照擋。`include_test_paths` 併進 `.lumos/config.json` 後,`Tests/` 也擋。
- **「沒有檢查」的理由**:三種都對得上。
  - 只有未加進 git 的新檔:`no-files`。
  - 宣告檔名錯:`no-config`。
  - 沒有 `swift` 鍵:`no-files`(「副檔名沒有對應的檢查工具宣告」)。
- **圖譜與文件**:計劃與問題單 `lumos lint` 都是 0 問題。技能文件、計劃、健檢文字之間沒看到互相矛盾。
- **固定席與角色鏡頭**:這次沒有附固定席節點(鏡頭計算超時),也沒有角色卡內容,照派工詞沒有自行補算,這兩項等於沒審。

**修補三問**
1. **原問題有沒有行為證據**:有。引用設定的雙向比對、測試位置、「沒有檢查」的理由、`include_test_paths` 都實跑對上。
2. **正常、錯誤、相鄰路徑**:上面各案例成立。改壞「第 3 步整點拿掉」(含同時改掉下一個小標)測試會紅。
3. **新發現在修前、修後**:F1 到 F3 是斷言強度問題,只在修後版實跑,修前版靠讀差異判斷。F4 修前修後的建議文字都缺同一句。

沒有跑全套測試,只跑了 `-k swift_lint_template_valid`。臨時目錄已用指定的那一行刪掉,沒有改動 repo。

相關檔案:
- `/Users/enzo/harness/lumos-ios-l1/scripts/test_lumos.py`(`t_swift_lint_template_valid`)
- `/Users/enzo/harness/lumos-ios-l1/skills/swift-idioms/SKILL.md`(第 204、229 行一帶)
- `/Users/enzo/harness/lumos-ios-l1/scripts/lumos`(`_swift_lint_advice`,第 44747 行一帶)
