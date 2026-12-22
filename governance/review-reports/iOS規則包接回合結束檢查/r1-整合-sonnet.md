severity: major

本席只做讀碼和比對,沒有跑測試,也沒有建臨時 repo,所以沒有需要清的暫存。

## F1 文件那一項沒有守衛,`[noclause]` 的理由不成立
severity: major
blocking: 是(spec 宣稱有守衛,但照條款實作出來可以沒有)

引句:「[noclause:只改文件,沒有判斷行為;自檢與範本測試守住代號、節名與命令不重複]」

- **代號:** 共用自檢只有帶 `--skill`、`--catalog`、`--catalog-section` 才比對代號,不帶就不比,照樣通過。file: `configs/ast-grep/kotlin-android/check.py:2607`(`alert_pack_problems`,`catalog`、`skill` 預設是 None)。
- **條款沒要求帶:** S1 和它的預期值只寫「跑共用自檢、印 4 條規則」,沒列參數。C# 另有 `t_csharp_idioms_skill_codes_match_rules` 守這件事,本篇沒有對應的條款。
- **節名與命令:** 現有的 `t_swift_lint_template_valid` 只禁技能文件出現 `swiftlint lint `,只驗〈檢查閘接法〉這個節名。新的〈回合結束檢查〉節存不存在、有沒有另貼一份 `ast-grep scan` 命令,沒有任何測試看。file: `scripts/test_lumos.py:127937`。
- **失敗場景:** 實作者寫的 S1 測試不帶 `--skill`。三個月後有人把停放規則升級或改代號,型錄與技能文件沒跟上,全部照綠。
- **建議:** S1 寫死完整參數(`--alert-pack --rules … --id-prefix sw- --code-prefix SGS- --catalog … --catalog-section 告警型錄 --skill …`),節名與命令不重複另立條款,或改掉 `[noclause]` 的理由。

## F2 接上規則包後,SwiftLint 提醒與技能文件有幾句變成錯的,spec 沒列
severity: minor
blocking: 否(只是提示文字與文件失準,不影響閘的判定)

引句:「`.lumos/lint.json` 的 swift 鍵底下全是 ast-grep 命令時,不能當成 SwiftLint 接了。」

- **提醒理由:** S8 情況下印的是 `_SWIFT_LINT_WHY`,內容是「推送前的新增告警閘看不到 Swift 告警」。這時逐檔宣告裡的規則包在推送前是會跑的,這句是錯的。健檢與 init 共用這一句。file: `scripts/lumos:44982`。
- **技能文件:** 〈檢查閘接法〉的「沒接的時候閘看不到任何 Swift 告警」同樣失準。
- **技能文件第 2 步:** 它寫健檢「會印一份」,然後叫人存成 `lint-project.json`。兩樣都沒接時現在會印兩份。把規則包那份存進 `lint-project.json` 過不了整專案格式校驗。
- **現有測試抓不到:** 它們只比對「SwiftLint 沒接」這幾個字,這些句子不改也全綠。

## F3 「規則包沒接」只看有沒有 swift 鍵,跟範圍 3 修掉的是同一種毛病
severity: minor
blocking: 否(只少一則提醒,不擋人也不放錯)

引句:「只看逐檔宣告有沒有 swift 鍵(整專案宣告有沒有不影響)。」

- **漏講的情況:** `lint.json` 的 swift 只有 swiftlint 命令(S8 與既有測試都認可的形狀),規則包沒接,健檢卻永遠不講。
- **全靜默:** `"swift": []` 時兩則提醒都不印。
- **「ast-grep 命令」沒定義:** spec 沒說怎麼認。用絕對路徑 `/opt/homebrew/bin/ast-grep` 或包一層腳本時算不算,實作者得自己猜。
- **建議:** 寫明判法(例如命令切詞後第一個詞的檔名是 `ast-grep`)。規則包那則要嘛改看命令有沒有指到 `swift/sgconfig`,要嘛在〈不做〉寫明接受。

## F4 略過清單說由 S5 守,但 S5 只碰到一部分
severity: minor
blocking: 否(測試覆蓋缺口,現在的行為沒有錯)

引句:「這一包不帶它,略過清單由條款 S5 的測試守。」

- **七個檔名只驗三個:** S5 預期值只放 `ATests.swift`、`A.test.swift`、`A.generated.swift`。`*Test.swift`、`*TestCase.swift`、`*.pb.swift`、`*.grpc.swift` 沒有案例。
- **四條規則只驗一條:** S5 的例子全是空 catch。任一條規則漏抄某個樣式,測試不會紅。C# 是用 `--require-ignores` 加「四條都驗」守的。file: `scripts/test_lumos.py:159208`。
- **另一個方向的漏沒講:** `SpeedTest.swift`、`ABTest.swift` 這類正式碼檔名會被 `*Test.swift` 整支略過,而閘本身不把它們當測試。〈實務隱患〉只寫了偏嚴的那一邊。

## F5 樣本排除多認 `.swift`,`Systems/kotlin規則包` 那句沒列入同步
severity: minor
blocking: 否(只有筆記失準)

引句:「主程式裡樣本路徑的那條比對式、`.lumos/config.json` 的認家略過清單。」

- **筆記現況:** `Systems/kotlin規則包` 寫樣本排除只認「`.kt/.kts` 加選擇點語言表各語言的副檔名」。`.swift` 不在語言表裡,要另外加字面值,這句就不對了。
- **前例:** C# 那次特地把這篇放進 `lands_in` 更新這一行,本篇的 `lands_in` 和〈範圍〉4 都沒有。
- **程式註解:** `scripts/lumos:104091` 的副檔名說明也要一起改。

## 各節

- **白話、需求原話、為什麼、實測:** 已讀,無 finding。實測數字沒有重量。
- **範圍 1、2、3、4:** 見上面各條。指令白名單收得下照 Kotlin 形狀寫的 `swift/sgconfig.yml` 命令(`_lint_wt_allow` 只要求設定檔在工具鏈 `configs/ast-grep/` 底下)。
- **驗收條款、預期值表:** 見 F1、F4,其餘已讀,無 finding。
- **不做、依據來源、回退:** 已讀,無 finding。
- **同步與守衛:** 沒查到任何測試會列舉 `configs/ast-grep` 底下有哪些包。spec 點名要改的兩支既有測試屬實。

## 隱患(逐類)

| 風險類 | 判定 |
|---|---|
| 守衛面 | 有。多兩條會擋的規則,有放行指令;提醒與文件的缺口見 F1、F2 |
| 誤擋與漏抓 | 有。見 F4 的檔名漏抓;空 catch 的已知冤枉 spec 已寫 |
| 自動執行命令 | 不影響。沿用既有白名單,程式不改 |
| 金流、個資、登入權限、對外呼叫 | 無 |
| 不可逆、寫使用者檔案 | 無 |
| 併發 | 無 |
| 效能 | 只多一支規則包,沿用既有的檔數上限。spec 的 2 秒數字沒有重量 |

## 固定席節點

- **`Systems/回合結束寫法檢查`:** 不影響。判定與擋下的程式不改,新命令落在現有白名單內。
- **`Systems/kotlin規則包`:** 行為不影響(範本抽共用函式由 S9 守)。樣本排除那句描述會失準,見 F5。
- **`Systems/csharp規則包`:** 不影響。共用的 `check.py` 只用既有參數,不改碼。
- **`Systems/lint-declaration-health`:** 不破壞合約,沒有新增佔位符替換點。健檢多一則提醒,文字問題見 F2、F3。

最嚴重等級是 major,blocking 1 條(F1)。
