# r1 收貨紀錄

preflight-4: ran

前掃由編排者自己逐句開檔核對,沒有另派代理。

## 前掃(2026-12-24,派工前)

| 編號 | 修改前 | 修改後 | 核對 |
|---|---|---|---|
| p1 | `{LUMOS}` 照引號狀態跳脫 | 兩個各自加過引號的詞,寫明不要包引號 | HIT:讀 `_run_cmd_expand` 與整專案命令那一行 |
| p2 | 額外參數沒禁 `-quiet` | 列入不准給的 | HIT:`-quiet` 會藏掉支數那兩行 |

## 發現彙整與重現(2026-12-24)

重現用自造套件在 Mac 上跑 Xcode 27.3,每組各用一份套件與建置資料夾。

| 編號 | 席 | 等級 | 內容 | 重現 | 去向 |
|---|---|---|---|---|---|
| c1 | 正確性 1 | blocker | 壞法讓測試跳過,結束碼 2 被判成抓到了(強證據) | HIT:真實跳過輸出加固定開頭丟進 `_kill_attribute` 回 True | 折:記 error,新條款 S11 |
| c2 | 正確性 2 | major | 同名一支通過一支停用,回 0 | HIT:結束碼 0、通過 1、跳過 1 | 折:每一支都要通過 |
| c3 | 正確性 3 | major | 反引號名稱帶直線,`swift test --filter` 跑到別支 | HIT:跑到 otherb、結束碼 0 | 折:跳脫,新條款 S12 |
| c4 | 正確性 4 | major | 沒跑成進環境表,不記漏網、原因被蓋 | HIT(讀程式):`_ENV_MISSING_WHYS` 由整張表組成 | 折:改走 `_run_no_result` |
| c5 | 正確性 5 | minor | 方案名打錯照舊判紅 | HIT:結束碼 65、沒有帶位置的錯誤行 | 折:紅要有證據 |
| b1 | 邊界 1 | major | 列測試回 0 但 errors 有內容,壞掉的包不見 | HIT:清單只剩包名與另一包的測試 | 折:errors 非空算沒跑成 |
| b2 | 邊界 2 | major | 名稱本身帶括號對錯 | HIT:清單是反引號包著 pay (x) 再接括號,原樣餵回去通過 1 | 折:只看反引號外的括號 |
| b3 | 邊界 3 | major | 同 c4 | HIT(讀程式) | 折:同 c4 |
| b4 | 邊界 4 | minor | 同 c1 | HIT | 折:同 c1 |
| b5 | 邊界 5 | minor | 新樣式遇到連續 `@Test` 是平方級 | HIT:2000、4000、8000 個是 0.18、0.73、2.98 秒 | 折:屬性不收 `@Test`,大輸入案例加兩種 |
| b6 | 邊界 6 | minor | 幾種合法寫法沒列 | 部分 HIT:`#if`、正規式字面值、泛型裡的函式型別收不到;原始字串、多行字串、巢狀泛型試作收得到(MISS);剝註解吃掉原始字串之後的內容 HIT | 折:收得到的加進預期值表,收不到的寫進〈不做〉 |
| b7 | 邊界 7 | minor | 沒寫失敗數大於 0 時不回 0 | HIT(讀計劃) | 折:結束碼表 |
| i1 | 整合 1 | major | 同 c4 | HIT(讀程式) | 折:同 c4 |
| i2 | 整合 2 | minor | 沒要求 Xcode 輸出原樣放行 | HIT(讀計劃) | 折:S2 |
| i3 | 整合 3 | minor | S9 漏了要同步的地方 | HIT:INDEX 剩 2 個字額度、命令數寫死 | 折:S9 |
| i4 | 整合 4 | minor | 同 c5 | HIT | 折:同 c5 |
| i5 | 整合 5 | minor | 逾時留下結果資料夾 | HIT(讀程式):逾時走整組強制結束 | 折:固定開頭加清掃,新條款 S13 |
| z1 | 資源 1 | major | 兩次呼叫之間被別人重建,壞的原始碼判綠 | HIT:`test-without-building` 回 0;同樣情況改用 `test` 回 65 | 折:第二步改用 `test` |
| z2 | 資源 2 | major | 同 c1 | HIT | 折:同 c1 |
| z3 | 資源 3 | minor | 同 i5 | HIT(讀程式) | 折:同 i5 |
| z4 | 資源 4 | minor | 同 c4 | HIT(讀程式) | 折:同 c4 |
| k1 | 回滾 1 | blocker | 同 c1 | HIT | 折:同 c1 |
| k2 | 回滾 2 | major | 舊版讀到 `{LUMOS}` 回 127,規格閘當紅放行 | HIT(讀程式):swift 沒有支數樣式,`_run_no_result` 回 False | 折:〈回退〉改寫 |
| k3 | 回滾 3 | major | 同 c4 | HIT(讀程式) | 折:同 c4 |
| k4 | 回滾 4 | major | Xcode 沒跑起來也原樣回,規格閘放行;參數錯沒有固定開頭 | HIT:方案名打錯 65、目的地 70、連結失敗 65 | 折:紅要有證據,參數錯同一個出口 |
| k5 | 回滾 5 | minor | 新名稱在舊版會誤擋並多記漏網 | HIT(讀程式) | 折:〈回退〉 |
| a1 | 架構 1 | major | 讀結果檔的位置與判定詞跟 C# 不同,沒寫為什麼 | HIT(讀程式) | 折:寫明分界;壞法那次的漏洞同 c1 |
| a2 | 架構 2 | major | 該走既有的 `_run_no_result`,不該塞環境表 | HIT(讀程式) | 折:同 c4 |
| a3 | 架構 3 | minor | 同 i5 | HIT(讀程式) | 折:同 i5 |
| a4 | 架構 4 | minor | 落點三篇都不收「跑加判定」 | HIT(讀筆記職責行) | 折:另開一篇,補規格閘與 guard-kill |

## 先查世界

PRIOR-ART:(c1 b4 z2 k1 組)Stryker 文件把測試執行出錯與編譯出錯列為無效,不算殺掉、不進分數(https://stryker-mutator.io/docs/mutation-testing-elements/mutant-states-and-metrics/ );常見問答也寫執行出錯不算殺掉(https://stryker-mutator.io/docs/General/faq/ )。採用:壞法那次沒跑成記 error。
PRIOR-ART:(c5 i4 k4 組)Xcode 的結束碼照 sysexits,65 是籠統的資料錯誤,要看紀錄才知道原因(https://developer.apple.com/forums/thread/121458 、https://circleci.com/blog/xcodebuild-exit-code-65-what-it-is-and-how-to-solve-for-ios-and-macos-builds/ )。採用:不靠結束碼分,紅要看得到編譯錯誤行或結果檔的失敗數。排除:列舉每一種設定錯誤的訊息(會漏)。
PRIOR-ART:(c3 組)`--filter` 收正規式,Swift 官方測試說明有寫(https://github.com/apple/swift/blob/main/docs/Testing.md );名稱怎麼跳脫沒查到官方說法(查過 swift test --filter escape raw identifier),以實跑為準。採用專案既有的 Jest 跳脫函式。
PRIOR-ART:(c2 b1 z1 組)查到同類事故:篩選對不到時照樣印成功(https://hive.tuist.dev/forage/items/github-issue/fde4d966-d361-4530-b81c-35c9924e74bf );沒查到「列完再跑」之間被重建的討論(查過 test-without-building stale products),以實跑為準。同名規則沿用專案的 C# 做法。
PRIOR-ART:(b2 b5 b6 i a k2 k5 組)沿用專案既有做法,沒有外部查詢。
