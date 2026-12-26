# 第一輪收貨

preflight-4: ran

## 前掃(凍結之前,一位 sonnet)

語意類命中,都已改真檔(改前 → 改後):

- 殺傷力驗證碰到停用測試「不會誤報成抓到」→ 分三種情況寫;整套跑或篩選連到別支時,別支紅會算抓到。
- 平行 Xcode 證不出時「指路改用轉接指令」→ 刪掉,現在的提示沒有這句。
- 轉接指令「不會多擋」→ 參數化測試部分輸入跳過、平行時會比它嚴;補 S16。
- 兩道閘「原樣印原因」→ 補上標題也要改、算「其他種類」時要排除。
- 截斷「只留符合樣式的行」→ 頭尾各留一半,中段最多 20 行、比原文、兩種行共用名額。
- `_xct_method` 會切點 → 不會,要另外切。
- S4 與 S11 對「單支跑、被截斷」結果相反 → S4、S5 加「輸出沒有被截斷」。

## 收貨

四席報告格式、引句、引用檢查全過;沒有席位動過 repo。

## 重現表

| 編號 | 席 | 內容 | 怎麼重現 | 結果 | 去向 |
|---|---|---|---|---|---|
| a1 | 架構對齊 | 原因種類改走既有旁路 | 讀 _bound_tests_check:旁路先分走模組指令表那幾條;規格閘只有說明文字、認固定開頭 | HIT | 折 |
| c1 | 正確性 | 平行時 XCTest 沒有逐支結果 | 實跑 swift test --parallel:只印 [n/3] Testing … | HIT | 折 |
| c2 | 正確性 | 判法第 5 列比範圍寬 | 讀計劃兩處,字面不同 | HIT | 折 |
| c3 | 正確性 | 引號名稱怎麼切沒定義 | 實跑:Test "甲 "引號" skipped." passed after | HIT | 折 |
| c4 | 正確性 | 不只標題講錯 | 讀 cmd_bound_tests 與 _cl_say_bound,各有一句「一支都沒跑」 | HIT | 折 |
| c5 | 正確性 | 截斷名額共用 | 讀 _kill_cap:hits[:keep_max] | HIT | 折 |
| c6 | 正確性 | 效能條款量不到截斷 | 上限 262144 字大於 25 萬字 | HIT | 折 |
| b1 | 邊界 | 總結行吃光名額、跳過行消失 | 同 c5;實跑輸出每個類別各印一行 Executed | HIT | 折 |
| b2 | 邊界 | 平行時 XCTest 沒有逐支結果 | 同 c1 | HIT | 折 |
| b3 | 邊界 | 參數化全部取消仍印通過 | 實跑 stAllCancel(n:) with 2 test cases passed,加 -v 也一樣;原始碼只在非參數化時印取消 | HIT | 折 |
| b4 | 邊界 | 判法第 5 列跟範圍矛盾 | 同 c2 | HIT | 折 |
| b5 | 邊界 | 黏行讓通過的被誤擋 | 實跑:dotTest Case … passed、progress...✔ Test noisy() passed | HIT | 折 |
| b6 | 邊界 | 多模組時標記不在開頭 | 讀 _bt_multi_detail;swift-xctest 可以寫模組指令表 | HIT | 折 |
| b7 | 邊界 | 顯示名稱帶引號 | 同 c3 | HIT | 折 |
| b8 | 邊界 | 詳細模式多印函式名 | 實跑 swift test -v:(aka 'stNamed()') | HIT | 折 |
| b9 | 邊界 | 內文仍說一支都沒跑 | 同 c4 | HIT | 折 |
| b10 | 邊界 | 效能條款少一種輸入 | 樣式還沒寫,列進輸入清單 | HIT | 折 |
| b11 | 邊界 | 名稱帶單引號會切錯 | 實跑 swift test 印 Test "it's free";平行 Xcode 沒跑,照其他反引號名稱推 | HIT | 折 |
| i1 | 整合 | 已知問題複數 | 實跑:with 2 known issues. | HIT | 折 |
| i2 | 整合 | 行裡多一段組數 | 實跑:stArgOk(n:) with 2 test cases passed | HIT | 折 |
| i3 | 整合 | 平行時 XCTest 沒有逐支結果 | 同 c1 | HIT | 折 |
| i4 | 整合 | 訊息與掛鉤轉印 | 讀三處訊息與 pre-push 的轉印樣式 | HIT | 折 |
| i5 | 整合 | 有顯示名稱的停用測試修法講錯 | 實跑:Test "自訂名字" skipped | HIT | 折 |
| i6 | 整合 | 截斷漏預期失敗行 | 讀計劃,三類裡沒有它 | HIT | 折 |
| i7 | 整合 | 會不會記漏網沒寫 | 讀 _spec_gate_push_one 的 real 判斷 | HIT | 折 |
| i8 | 整合 | 效能條款量不到截斷 | 同 c6 | HIT | 折 |
| i9 | 整合 | 要改的文件漏列 | reference.md 那句在、總路線那列在 | HIT | 折 |
| i10 | 整合 | 結案後剩下的洞沒有回頭條件 | 讀計劃,沒有 REVISIT | HIT | 折 |

沒重現的:0 條。編排者自己多跑的實驗:自造套件八支測試,`swift test`、加 `--parallel`、加 `-v` 各一次。

## 先查世界

- PRIOR-ART(平行、結果檔):官方套件管理工具有同一張問題單,平行時跳過的 XCTest 在結果檔記成通過(https://github.com/swiftlang/swift-package-manager/issues/7383 )。所以開跑行出現就判證不出,不嘗試讀結果檔。排除:`--xunit-output`。
- PRIOR-ART(黏行):Go 的 `go test -json` 因為測試印字沒換行、認不得結果行(https://github.com/golang/go/issues/38063 、https://github.com/golang/go/issues/57172 )。採:認綁的那支不要求行首。
- PRIOR-ART(參數化取消):swift-testing 原始碼在整支測試結束時只有非參數化的才印取消(https://github.com/swiftlang/swift-testing/blob/main/Sources/Testing/Events/Recorder/Event.HumanReadableOutputRecorder.swift )。查了「parameterized test cancel all cases reported passed」,沒找到別的做法;承認看不到、寫回頭條件。
- 原因旁路、截斷名額:repo 裡既有的做法,沒有另外上網查。
