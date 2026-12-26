---
type: system
status: done
created: 2026-12-24
updated: 2026-12-24
responsibility: 負責 lumos xcodebuild-test:用測試方法名對到 Xcode 的完整名稱、只跑那幾支、把結果翻成三種結束碼,以及「沒跑成」那一行的寫法;不負責各道檢查怎麼讀那一行(規格閘、殺傷力驗證各在自己的家),也不負責認哪些函式是測試(測試 profile 的家)
aliases: []
about_code:
  - scripts/lumos
tags:
  - type/system
  - status/done
  - scope/guards-gates
summary: |-
  SEE:[[Systems/test-profile-multiplatform]] [[Systems/規格閘]] [[Systems/guard-kill]] [[Systems/bound-tests-gate]]
  WHY:同名的測試要全部通過才算,有一支被跳過或在測試計劃裡關掉就說沒跑成 [出處:[[Projects/iOS測試照名字自動對到完整名稱_計劃]] 設計審 r1] [因:合約只寫方法名,一支通過、一支停用時分不出守著的是哪一支;C# 讀結果檔那條同規則] [代價:同名測試裡有一支長期停用時,綁那個名字的合約會一直被擋,要改名或刪掉停用的那支] [test:t_xcodebuild_test_not_run]
  WHY:回 0 時自己多印一行支數 [出處:[[Projects/iOS測試照名字自動對到完整名稱_計劃]] 設計審 r2] [因:平行跑 XCTest 時 Xcode 只印每支通過、不印總支數,合約測試閘會把全過的判成證不出] [test:t_xcodebuild_test_args]
  WHY:有沒有裝好 Xcode 要實際叫一次,不能只看指令在不在 [出處:[[Projects/iOS測試照名字自動對到完整名稱_計劃]] 設計審 r2] [因:只裝命令列工具的 Mac 上兩個指令都找得到,叫了才回非 0] [test:t_xcodebuild_test_not_run]
  PITFALL:測試計劃有好幾個設定時,一支測試在其中一個設定被跳過,結果檔最上層仍寫跳過 0 [出處:[[Projects/iOS測試照名字自動對到完整名稱_計劃]] 設計審 r2 實測] [根因:最上層是每一支的總結,不是每個設定各自的結果] [修法:分裝置與設定的那一段也逐項看] [不適用:帶參數的測試只有部分輸入被跳過,兩處都看不出來] [test:t_xcodebuild_test_not_run]
  RULE:同一個建置資料夾不能同時跑兩條 xcodebuild,iOS 專案不要把 bound_tests.parallel 調大 [依據:外部] [since:2026-12-24] [confirmed:2026-12-24] [retire:人裁] [until:2027-12-31]
  WHY:先叫 Xcode 列出測試、拿方法名對完整名稱,再只跑對到的 [出處:[[Projects/iOS測試照名字自動對到完整名稱_計劃]]〈實測〉] [因:Xcode 的篩選要「測試模組/類別/方法」,合約只寫方法名;寫死類別的指令只跑得到一個類別] [不選:從原始碼推完整名稱(巢狀、擴充、繼承、模組歸屬都要處理,等於重寫 Swift 剖析器)] [代價:每支綁定測試多列一次清單] [test:t_xcodebuild_test_selects]
  WHY:結束碼只有三種意思:選到的每一支都通過才回 0,有失敗的證據(帶位置的編譯錯誤,或結果檔有失敗)才回 Xcode 的結束碼,其餘回 2 說沒跑成 [出處:[[Projects/iOS測試照名字自動對到完整名稱_計劃]]〈實測〉] [因:Xcode 的結束碼 65 同時代表編譯失敗、連結失敗、方案名打錯與測試失敗;停用的測試印「跑了 1 支」而且結束碼 0] [不選:從輸出文字判通過或跳過(結果檔有現成數字)] [test:t_xcodebuild_test_exit_codes] [test:t_xcodebuild_test_not_run]
  WHY:第二步用 xcodebuild test,不用 test-without-building [出處:[[Projects/iOS測試照名字自動對到完整名稱_計劃]]〈實測〉] [因:後者不看原始碼有沒有變,列完之後別人在同一個建置資料夾重建,壞的原始碼也會回 0] [不選:每次開新的建置資料夾(每支測試都從頭編譯)] [test:t_xcodebuild_test_args]
  PITFALL:專案用到網路上的 Swift 套件時,無人看顧的檢查可能卡住十幾分鐘沒有任何輸出 [出處:2026-12-24 在開源 App 複本上實跑] [根因:Xcode 下載套件前要從使用者鑰匙圈讀登入資料,螢幕上等人按授權] [觸發:套件還沒下載過、而且來源是遠端] [修法:公開套件在指令最後加 -- -packageAuthorizationProvider netrc,改成不讀鑰匙圈] [不適用:私有套件要登入才拿得到,得由人先授權或備好登入檔] [repro:全新複本、清掉已下載套件後直接跑轉接指令]
  WHY:判紅而且結果檔有失敗時,多印一行方法名加 FAILED [出處:[[Projects/iOS改動選擇點_計劃]]〈實測〉] [因:測試取了自訂顯示名稱時,Xcode 的輸出沒有函式名,殺傷力驗證歸不了因] [不選:讓殺傷力驗證自己讀結果檔(轉接指令已經讀過一次)] [test:t_sw_choice_red_evidence]
plan_refs:
  - "[[Projects/iOS測試照名字自動對到完整名稱_計劃]]"
verified_by:
  - "[[Verification/2026-12-24_iOS測試照名字對到完整名稱實跑]]"
---
# xcodebuild-test轉接指令

白話:合約上只寫測試方法名,Xcode 卻要「測試模組/類別/方法」才跑得到。這支指令夾在中間:先問 Xcode 有哪些測試,把方法名對到完整名稱,再只跑那幾支,最後把 Xcode 的結果翻成各道檢查看得懂的三種結束碼。

- 寫在 `.lumos/config.json` 的測試指令裡;設定例與限制見 lumos-project-notes 的 reference〈多模組專案依模組選測試指令〉。
- 「沒跑成」的那一行有固定開頭、自成一行、在標準錯誤最後。規格閘與殺傷力驗證靠它分辨「測試失敗」和「根本沒跑到」,改字面要連同那兩邊一起看。
- 直接寫 `xcodebuild` 或 `swift test` 的設定照舊能用;2026-12-26 起合約測試閘會看逐支結果行,綁到停用、跳過的測試也擋得下來([[Projects/iOS綁到停用測試要擋_計劃]]),但有幾種看不出來。兩種設定會從綠變成被擋:`swift test --parallel` 綁 XCTest(通過的也擋,因為它不印結果),與單支跑卻只跑到別支。看不出來的寫在 [[Systems/bound-tests-gate]] 的回頭條件。
