severity: minor

整合面沒有擋下級的問題。以下四條都是文件精度或漏改。

**實跑查過、結果符合的部分**(臨時 repo,用複本裡的 `scripts/lumos`):
- **沒有任何設定的消費專案**:改 Swift 斷言期望值,`lint-new` 與 `code-loop check` 都擋下。只改 `.xctestplan` 停用目標時,`code-loop check` 也擋下。
- **預期值表抽跑**:拿掉 `XCTestCase`、換成自家基底類別、`setUp` 裡加跳過、資料列、快照門檻、逾時、改副檔名、刪檔、快照圖、小寫 `__snapshots__`、辨識圖目錄,結果都跟文件一致。
- **條款**:S1–S13 綁的測試都存在,S13 列的輸入種類在測試裡都有。S14 的兩支測試存在,S15 的量測檔存在。我沒有跑測試本身。
- **行數上限 12 萬→20 萬**:理由成立。改動前主程式 119294 行,現在 120593 行。超過上限的檔是整支跳過,放寬判定只看 `gate` 模式,新值本次推送就生效。這個值只給新增告警閘用,沒有讓別的檢查變鬆。
- **掛鉤與 CI**:`pre-push` 對分支會呼叫 `code-loop check`。這一點是讀碼確認,掛鉤本身沒有實跑。

## F1 指令用途說明與兩處程式說明沒跟著加 Swift
severity: minor
blocking: 否(措辭漏改,行為正確)
引句:「一起改:`test-guard` 的指令說明、指令手冊」
依據: file: `scripts/lumos:118074`
- `test-guard` 的用途說明仍寫「C# 測試(xUnit、NUnit、MSTest)另看刪資料列、Verify 快照」。Swift 的資料列、快照與 `.xctestplan` 都沒提。同一指令的 argparse help 有改到。
- `_tg_split_hints` 的說明(`scripts/lumos:75020`)與 `scripts/lumos:60325` 的註解仍寫「Kotlin/Java 與 C#」,實際 `_TG_HINT_EXTS` 已含 `.swift`。
- 改法:三處各補上 Swift。

## F2 天花板清單沒講 Swift 不比紅燈版與正式碼偵測測試環境
severity: minor
blocking: 否(文件缺一句限制,沒有指令會因此做錯)
引句:「Swift 的紅燈版:C# 也沒收,之後兩種一起決定。」
依據: repro: 臨時 repo 把 `Sources/A.swift` 加上 `if NSClassFromString("XCTest") != nil` 分支後跑 `lumos test-guard --diff`,再讀 `_TG_LIMITS`
```
env-sniff rc 0 [] []
紅燈版 in Swift lines: False
```
(第二行的判斷同時涵蓋「紅燈版」與「偵測測試環境」兩個詞,範圍是 `Swift:` 與 `共通:` 開頭的句子。)
- C# 的限制明寫「C# 正式碼偵測測試環境、C# 規格閘紅燈版都不比」。Swift 的六句都沒講。
- 測試品質標準的〈抓什麼〉一面列「正式程式偵測測試環境」與 `tq/redbase-*`,一面寫 Swift「同一套規則」。接手的人會以為 Swift 新測試有紅燈版保護。
- 改法:`_TG_LIMITS` 與標準同步加一句「Swift:正式碼偵測測試環境、規格閘紅燈版都不比」。

## F3 計劃寫「用正式程式重量」的數字跟量測檔對不上
severity: minor
blocking: 否(紀錄數字,不影響行為)
引句:「305568 句斷言;實作後用正式程式重量」
依據: file: `governance/review-reports/iOS測試防竄改/measure-正式程式.md:37`
- 量測檔是 305770 句斷言,計劃寫 305568。
- 預期值表 S5 的「實測語料 253 處」(斷言前的 `return`),量測檔第 45 行的 `return` 命中是 278。兩者口徑可能不同,⚠ 判不準。
- `@available` 那列的分母 26793,也跟 27235 支 `@Test` 不同,看起來是原型的舊數字。
- 改法:換成量測檔的數字,或註明是原型量的。

## F4 標準對「哪些 Swift 檔算測試檔」的描述比程式窄
severity: minor
blocking: 否(措辭精度)
引句:「Swift 測試檔(剝掉註解與字串後有 `@Test`,或匯入 XCTest、路徑像測試而且有 `test` 開頭的方法)同一套規則」
依據: file: `scripts/lumos:77775`
- `_tg_sw_is_test_text` 認 `@Test` 或 `@Suite`,只有 `@Suite` 宣告的檔也會比。
- 另一條路是「有 `func test…()` 或跳過呼叫」,再加上匯入測試框架、寫到 `XCTestCase`、路徑像測試三者任一。標準寫起來像匯入與路徑都要符合。
- 改法:照計劃〈讀檔與切函式〉那一段的寫法。

## 圖譜鏡頭固定席
判斷依據是改動 hunk 所在的函式清單,加上三支舊測試檔的 diff。
- **guard-kill**:不影響。沒有 hunk 落在 `guard kill`,兩條合約的路徑沒動。
- **lumos-cli-read**:不影響。`search` 的 superseded 過濾沒動。
- **pitfalls-code-loop**:只動到 `_cl_say_lint_ok` 的小結字樣,擋不擋與順序不變。
- **bound-tests-gate**:不影響。合約測試的挑選與執行沒動。
- **測試假綠形態**:這是新功能,不是修 bug 的還原翻紅釘,那條合約不適用。
- **lumos-cli-lifecycle**:不影響。re-inject 與 sentinel 沒動。
- **測試執行器**:三支舊測試檔只改斷言字串,切片與執行方式沒動。
- **loop-convergence-recording**:不影響。沒有 hunk 落在記帳或收斂判定。
- **只列名的其餘節點**:沒有逐篇開。它們牽連的是同一支 `scripts/lumos`,而改到的函式集中在 `_tg_*`、`_unseen_*`、剝註解入口與 `cmd_lint_new`。
  - 剝註解入口 `_strip_c_comments` 是共用的,只多了預設為 `False` 的 `swift` 參數。

臨時目錄 `/tmp/lumos-seat-work/code-iOS測試防竄改/整合-sonnet` 已刪除。

最嚴重等級 minor,blocking 0 條。
