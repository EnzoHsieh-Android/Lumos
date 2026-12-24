---
type: system
status: doing
created: 2026-12-22
updated: 2026-12-25
responsibility: 負責 Swift 告警規則包(接閘、覆核、停放三級的規則、設定與樣本)、Swift 選擇點的壞法規則包與說明頁、swift-idioms 技能文件與它的型錄;不負責健檢與初始化的提醒(lint-declaration-health)、閘怎麼判怎麼擋(pitfalls-code-loop、回合結束寫法檢查)、選擇點怎麼挑怎麼換字(規格閘)、共用自檢程式(kotlin規則包)
aliases: []
about_code:
  - configs/ast-grep/swift/rules-unwired/sw-sleep-swallows-cancel.yml
  - configs/ast-grep/swift/rules-unwired/sw-timer-strong-self.yml
  - configs/ast-grep/swift/rules/sw-empty-catch.yml
  - configs/ast-grep/swift/rules/sw-observedobject-owned.yml
  - configs/ast-grep/swift/rules/sw-suppress-no-reason.yml
  - configs/ast-grep/swift/sgconfig-review.yml
  - configs/ast-grep/swift/sgconfig-unwired.yml
  - configs/ast-grep/swift/sgconfig.yml
  - skills/swift-idioms/SKILL.md
  - skills/swift-idioms/checks-catalog.md
  - skills/swift-idioms/gates.md
  - configs/ast-grep/swift-choice/rules-arid/arid.yml
  - configs/ast-grep/swift-choice/rules-choice/aor.yml
  - configs/ast-grep/swift-choice/rules-choice/api.yml
  - configs/ast-grep/swift-choice/rules-choice/lcr.yml
  - configs/ast-grep/swift-choice/rules-choice/nul.yml
  - configs/ast-grep/swift-choice/rules-choice/ror.yml
  - configs/ast-grep/swift-choice/rules-choice/sbr.yml
  - configs/ast-grep/swift-choice/rules-choice/uoi.yml
  - configs/ast-grep/swift-choice/rules-syntax/error.yml
  - configs/ast-grep/swift-choice/samples/arid.swift
  - configs/ast-grep/swift-choice/samples/choice.swift
  - configs/ast-grep/swift-choice/samples/error.swift
  - configs/ast-grep/swift-choice/sgconfig.yml
  - skills/swift-idioms/choice-points.md
tags:
  - type/system
  - status/doing
  - scope/stack-knowledge
summary: |-
  WHY:Swift 規則包另開一包、骨架照 C# 那一包(三級分目錄、共用自檢帶參數),不寫成 SwiftLint 的自訂規則 [出處:[[Projects/iOS規則包接回合結束檢查_計劃]]] [因:SwiftLint 只跑在推送前、自訂規則是正則還要改使用者的設定檔;ast-grep 這條路回合結束就看得到] [不選:SwiftLint 自訂規則;自建 swift-syntax 工具(要編譯、要跟 Swift 版本)] [test:t_swift_rulepack_samples]
  WHY:空 catch 的區塊裡有一行註解就不報,跟 C# 那一包相反 [出處:[[Projects/iOS規則包接回合結束檢查_計劃]]〈實測〉] [因:Checkstyle 與 Dart 官方規則都把有說明的當刻意;開源 App 裡只有註解的 7 處有 5 處寫了理由] [不選:照 C# 那樣補註解不算改] [代價:補一行空話就過關,靠審查看] [test:t_swift_rulepack_empty_catch_shape]
  WHY:空 catch 只在「真的有錯誤傳得到它」時報:try?、try!、閉包、巢狀函式與型別、內層 do 裡的都不算,只丟取消的睡眠也不算;反過來 catch 只綁一個名字或底線、for try await 迴圈都要算 [出處:[[Projects/iOS規則包接回合結束檢查_計劃]] 設計審 r1] [因:原型只認裸 catch 加任一個 try,換個寫法就繞過、錯誤到不了的卻被擋] [不選:只認最常見的寫法] [代價:內層 do 沒接完的錯誤漏到外層空 catch 抓不到] [test:t_swift_rulepack_empty_catch_shape]
  WHY:擋下訊息教人在區塊裡寫一行註解,不教人改成只接 CancellationError [出處:[[Projects/iOS規則包接回合結束檢查_計劃]] 設計審 r1,2026-12-22 用 swiftc 實跑] [因:編譯器推不出其他錯誤已處理完,在不往外丟的函式裡編不過]
  WHY:略過清單只用檔名、每條規則各帶同一份七項,由測試逐條比對;共用自檢那個檢查略過清單的開關寫死 C# 的檔名,Swift 不帶 [出處:[[Projects/iOS規則包接回合結束檢查_計劃]] 設計審 r1] [因:ast-grep 比整條絕對路徑,寫資料夾名時專案放在同名資料夾底下整條規則會靜默失效] [代價:SpeedTest.swift 這種同名正式碼也略過;Pods 提交進版控時第三方的空 catch 會被擋,要逐條放行] [test:t_swift_rulepack_ignores_filename_only]
  REVISIT:2027-03-22 重量兩條停放規則(sw-sleep-swallows-cancel、sw-timer-strong-self):判到 10 處以上且誤報一成以下就升接閘,仍不到 10 處就刪掉那一條
  REVISIT:2027-03-22 用 CI 釘的 ast-grep 版本與當時的新版各跑一次自檢,Swift 文法改名時空 catch 規則會整條抓不到
  SEE:[[Systems/kotlin規則包]] [[Systems/csharp規則包]] [[Systems/回合結束寫法檢查]] [[Systems/lint-declaration-health]]
  WHY:就地關掉告警有寫理由就放行、沒寫才擋,不做成只提醒 [出處:[[Projects/iOS就地關告警要提醒_計劃]]] [因:SwiftLint 與編譯器的報告都不列被關掉的告警;兩個工具本來就有寫理由的正式位置,補一句就過] [不選:只提醒(檔案命令那條路沒有提醒通道,要改閘的程式);上一行的註解也算理由(開源碼抽看 14 處只有 2 處是在講關的理由)] [代價:寫一句空話就過,靠審查看] [test:t_swift_rulepack_suppress_comment]
  REVISIT:2027-03-23 抽看 sw-suppress-no-reason 上線後補上的理由,一半以上是空話就收回這條規則
  WHY:Swift 加進選擇點的語言表,推翻接回合結束檢查那次「刻意不加」的裁定 [出處:[[Projects/iOS改動選擇點_計劃]]] [因:當時不加是怕看起來有選擇點支援、實際沒有;現在壞法表、規則包、跑測試的那一側都補齊了] [不選:另做一套只給 Swift 用的變異工具(Muter 只能指定到檔、不能只換改到的行)] [test:t_sw_choice_lang_table]
  WHY:壞法只收實際換上去編譯過、多數編得過的(取餘數換除法那一列例外,語料沒用到、沒量);`?.` 改寫、`prefix` 換 `suffix` 這類不收 [出處:[[Projects/iOS改動選擇點_計劃]]〈實測〉] [因:編不過的壞法不會換下一個候選,每一筆都要人處置] [代價:空值那一塊只有 `??` 一種] [test:t_sw_choice_catalog_selfcheck]
  PITFALL:鏈接在 #if 裡的呼叫被當成好幾句,刪掉任何一句都編不過 [出處:代碼審 code-iOS改動選擇點 r1] [根因:語法樹把接在條件編譯後面的成員存取拆成從指令起頭的另一句] [觸發:SwiftUI 的修飾鏈中間夾 #if] [修法:從指令起頭的由規則排除,後面緊接 #if 的那一句由主程式一律不刪,不去認是不是鏈] [不適用:#if 裡面的一般呼叫照刪] [test:t_sw_choice_edits]
verified_by:
  - "[[Verification/iOS規則包接回合結束檢查實跑_2026-12-22]]"
  - "[[Verification/Swift選擇點在開源套件實跑_2026-12-24]]"
plan_refs:
  - "[[Projects/iOS改動選擇點_計劃]]"
---
# swift規則包

> 白話:一包 Swift 的「壞寫法」樣式。AI 收工前與推送前各跑一次,這次新寫的壞寫法當場擋下。

- 專案在 `.lumos/lint.json` 的 swift 鍵宣告接閘級設定,範本由健檢印(判斷與範本在 [[Systems/lint-declaration-health]]);命令不寫進技能文件,免得兩份分歧。
- 接閘三條、覆核零條、停放兩條;每條抓什麼、已知漏與誤報、出處寫在 `skills/swift-idioms/checks-catalog.md` 的〈告警型錄〉。
- 自檢用 [[Systems/kotlin規則包]] 的共用程式帶參數跑,這一包不放自己的自檢;要帶齊型錄、節名、技能文件三個參數,少帶就不會比代號。
- 加規則的順序:先寫樣本 → 規則寫定後在沒看過的 App 上量 → 判到 10 處以上、誤報一成以下才放進接閘級。量法與三輪改判法的紀錄在 [[Projects/iOS規則包接回合結束檢查_計劃]]〈實測〉。

## 每支檔負責什麼

- `configs/ast-grep/swift/sgconfig.yml`:接閘級設定,專案宣告的就是這一份;`configs/ast-grep/swift/sgconfig-review.yml`:覆核級,目前沒有規則;`configs/ast-grep/swift/sgconfig-unwired.yml`:停放級,只給自檢與重量誤報用。
- `configs/ast-grep/swift/rules/sw-empty-catch.yml`:空 catch 的判法;`configs/ast-grep/swift/rules/sw-observedobject-owned.yml`:ObservedObject 自己建物件的判法;`configs/ast-grep/swift/rules/sw-suppress-no-reason.yml`:就地關告警沒寫理由的判法。
- `configs/ast-grep/swift/rules-unwired/sw-sleep-swallows-cancel.yml`、`configs/ast-grep/swift/rules-unwired/sw-timer-strong-self.yml`:兩條停放規則。
- 選擇點的規則跟告警規則分開兩個目錄、互不讀;`configs/ast-grep/swift-choice/sgconfig.yml` 是它的設定檔。
- 壞法規則一類一檔:`configs/ast-grep/swift-choice/rules-choice/ror.yml` 比較、相等與範圍;`configs/ast-grep/swift-choice/rules-choice/lcr.yml` 且或;`configs/ast-grep/swift-choice/rules-choice/uoi.yml` 加不加驚嘆號;`configs/ast-grep/swift-choice/rules-choice/aor.yml` 算術;`configs/ast-grep/swift-choice/rules-choice/nul.yml` 空值預設;`configs/ast-grep/swift-choice/rules-choice/sbr.yml` 刪掉一句呼叫;`configs/ast-grep/swift-choice/rules-choice/api.yml` 換方法名。
- `configs/ast-grep/swift-choice/rules-arid/arid.yml` 是不挑的地方;`configs/ast-grep/swift-choice/rules-syntax/error.yml` 找剖析出錯的節點,好略過它們。
- 樣本給自檢用:`configs/ast-grep/swift-choice/samples/choice.swift`、`configs/ast-grep/swift-choice/samples/arid.swift`、`configs/ast-grep/swift-choice/samples/error.swift`。
- `skills/swift-idioms/choice-points.md`:選擇點的 Swift 設定、不挑哪些檔、擋下時的出口。
- `skills/swift-idioms/SKILL.md`:Swift 慣例;`skills/swift-idioms/gates.md`:兩道檢查怎麼接、擋下怎麼改(入口頁太長拆出來的);`skills/swift-idioms/checks-catalog.md`:告警代號對照,以及選擇點的壞法表與不挑的寫法表。
