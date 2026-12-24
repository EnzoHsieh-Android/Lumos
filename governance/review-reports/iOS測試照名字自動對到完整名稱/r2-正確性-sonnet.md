severity: major

上一輪的改法大致成立。結束碼、紅要有證據、殺傷力記 `error`、`swift test` 跳脫這幾項對得上程式碼。我另外找到兩個會假紅或誤記帳的洞,都有實跑。

## F1 XCTest 平行執行時沒有支數行,轉接指令回 0,合約測試閘仍判證不出

severity: major

blocking: 是,照字面實作後,測試全過的專案會被閘一直擋住。

引句:「兩次的輸出都原樣放行(合約測試閘靠裡面的支數、殺傷力驗證靠裡面的測試名)」

引句:「應 對兩個不同類別的綁定測試都判綠、停用的那支不判綠」

1. 輸入是自造套件,兩個類別 `A`、`B` 各有一支 `testPay`。
2. 指令是 `xcodebuild test -scheme Pay-Package -destination 'platform=macOS' -only-testing:PayTests/A/testPay -only-testing:PayTests/B/testPay -parallel-testing-enabled YES`。
3. 結束碼 0,結果檔寫 `passedTests 2`、失敗 0、跳過 0。
4. 輸出只有 `Test case 'A.testPay()' passed on 'My Mac - xctest (...)'` 這種行。沒有任何 `Executed N tests`,也沒有 `Test run with N tests`。
5. 同一套件不帶平行旗標時,會印 `Executed 1 test`。
6. 照設計,轉接指令看結果檔後回 0。
7. 合約測試閘接著走 `_ran_evidence_check("swift-xctest", tail)`。`_RAN_EVIDENCE_SWIFT_RE` 對不到,判 `unproven` 並擋下。
8. 閘給的修法是「拿掉 -quiet,或篩選對不到」,兩個都不是原因。
9. 測試計劃或方案開了平行執行的 App,每一條 XCTest 合約都會這樣。S10 在這種專案上過不了。
10. 直接寫 `xcodebuild` 的舊指令本來就有這個限制。但這次轉接指令手上有結果檔的確切支數,設計卻仍叫閘去讀 Xcode 的文字。
11. 修法方向二擇一,並補進預期值表:轉接指令回 0 時自己印一行閘認得的支數行(數字取自結果檔);或兩次呼叫固定帶 `-parallel-testing-enabled NO`。

file: `scripts/lumos:98765` `_RAN_EVIDENCE_SWIFT_RE` 只認 `Executed N tests` 與行首的 `Test run with N tests`。

file: `scripts/lumos:99630` 附近的 `_run_bound_tests._judge`,結束碼 0 時以 `_ran_evidence_check` 決定綠或 `unproven`。

## F2 「找不到 Xcode」在 macOS 上偵測不到,缺模擬器也不算機器問題,推送前會誤記漏網

severity: major

blocking: 是,機器環境問題會被寫進漏網帳,跟設計自己定的「機器的問題不記漏網」相反。

引句:「樣式是固定開頭加這幾個字),那是機器的問題,照擋、不記漏網」

1. 只裝 Command Line Tools 的 Mac 上,`/usr/bin/xcodebuild` 與 `/usr/bin/xcrun` 這兩個墊片仍然存在。
2. 本機實跑 `DEVELOPER_DIR=/Library/Developer/CommandLineTools`:`command -v xcodebuild xcrun` 兩個都找得到。
3. 同一環境跑 `xcodebuild -version`,印 `xcode-select: error: tool 'xcodebuild' requires Xcode, ...`,結束碼 1。
4. 照既有 `_xcb_refuse` 的做法用 `shutil.which` 判斷,「找不到 Xcode」這一支在 macOS 上永遠不會走到。
5. 結果落到「列測試失敗、沒有帶位置的錯誤」,回 2,原因是一般的沒跑成。
6. 推送前 `real = why not in _ENV_MISSING_WHYS` 為真,`_auto_escape` 記一筆「下游抓到的洞」。
7. 另一條路是設定的目的地在這台機器上沒裝(預期值表寫的「回 70 找不到裝置」)。它同樣只回一般的沒跑成,同樣記漏網。
8. 既有先例是 Android 沒接裝置不記漏網。iOS 缺模擬器是同一類情況,設計只列了「找不到 Xcode」。
9. 要補三件事:「找不到 Xcode」要用實際呼叫的結果判(例如 `xcodebuild -version` 失敗),不能只看指令在不在;明寫目的地找不到算不算環境問題;S5 加對應案例。

file: `scripts/lumos:89835` `_xcb_refuse` 用 `shutil.which("xcodebuild")` 判斷有沒有 Xcode。

file: `scripts/lumos:19585` 附近,推送前只有 `_ENV_MISSING_WHYS` 與模組指令表兩種不記漏網。

## F3 固定開頭行與放行輸出的先後順序沒規定,可能黏在別行中間

severity: minor

blocking: 否,屬於實作精度,寫一句就能守住。

引句:「回 2 的每一種情況,最後一行都以固定開頭」

1. 閘讀的是 `_kill_run` 合併後的輸出,它設了 `stderr=subprocess.STDOUT`。
2. 工具要「原樣放行」又「留一份」,自然會用管道接 Xcode 的輸出,再寫到 `sys.stdout`。標準輸出導到檔案時是整塊緩衝。
3. 之後往標準錯誤印固定開頭行而沒先 flush 標準輸出,這一行會落在緩衝內容之前,或切在某一行中間。
4. 後者讓「行首有固定開頭」不成立。規格閘把結束碼 2 當成真的紅,風險低計劃就此過門。
5. S5 若只餵現成字串,測不到這件事。
6. 要寫明:印固定開頭前先 flush 標準輸出,並讓這行前面必有換行;S4 改成讀合併後的輸出來驗。

file: `scripts/lumos:35746` `_kill_run` 把兩個串流寫進同一支暫存檔。

## 各節閱讀結果

1. 白話、名詞、需求原話、範圍、不做、依據來源、回退、審計修正紀錄:已讀,無 finding。
2. 實測:已讀,無 finding。停用與列測試那幾列我沒有重跑。
3. `{LUMOS}` 與認測試的樣式:已讀,我的鏡頭下無 finding。
4. `swift test` 跳脫(S12):只在指令含 `swift test` 時動,不影響別的語言。`_name_filter_escape(name,"regex")` 存在且行為相符。
5. `_run_no_result` 加 `swift-xctest` 一支:`swift-xctest` 沒有 `count_re`,目前回 `False`。加固定開頭判斷不影響別的格式。

## 上一輪改法核對

1. c1、b4、z2、k1(跳過被記成抓到了):改成記 `error`,解決。
2. c2(同名一過一停):改成要全部通過,解決。
3. c4、b3、i1、z4、k3、a2(沒跑成走哪條路):改走 `_run_no_result`,解決;環境那一支另有 F2。
4. c5、i4、k4(紅要有證據):結束碼表解決。
5. z1(改用 `test`)、i5、z3、a3(暫存清掃):已讀,解決。
6. 「放行輸出讓閘讀支數」這個前提沒被上一輪驗到,見 F1。

## 實務隱患

1. 併發:同一建置資料夾同時建置會失敗,已寫明接受。回 2 後推送前會記漏網,跟直接跑的舊指令回 65 一樣,沒有新增問題。
2. 效能:合約測試閘單支上限預設 180 秒,第一次建置本來就在裡面,只多列測試幾秒。無 finding。
3. 資源釋放:逾時整組強制結束,暫存靠下次清掃。無 finding。
4. 回滾:〈回退〉已寫舊版回 127 的處理。無 finding。
5. 相容:見 F1(開平行的專案)。
6. 安全:參數以清單傳給 Xcode,不經殼層。無 finding。

## 圖譜節點逐條

1. 〈停用的 Swift 測試會被當成跑過〉:轉接指令補上這個洞;直接指令照舊,已寫在〈不做〉。
2. 〈Swift 測試有兩成多認不出來〉:S8 對應,不破壞。
3. `pitfalls-lint-adapter`:沿用 `_git_foreign_env()`,不動 `xcodebuild-sarif`。
4. `規格閘`:沒跑成改判弱證據,方向一致;漏網記帳有 F2。
5. `bound-tests-gate` 的合約(紅、懸空、證不出都擋):不破壞,F1 是多擋,不是漏放。
6. `test-profile-multiplatform`:只改 Swift 的樣式與預設指令,不影響別的語言。
7. `lumos-cli-lifecycle`:只改初始化的 iOS 預設,不影響。
8. `guard-kill`:只多一條「固定開頭記 `error`」,其他語言的輸出沒有這個開頭,不影響。
9. 新節點 `xcodebuild-test轉接指令`:尚不存在,屬實作時新開。

## 實驗紀錄

實驗只在 `/tmp/lumos-seat-work/iOS測試照名字自動對到完整名稱/r2-正確性` 用 `platform=macOS` 做,做完已刪。沒有開模擬器,沒有改 repo。

最嚴重的是 major:平行執行的專案會一直判證不出,機器環境問題會誤記漏網;blocking 共 2 條(F1、F2),另有 1 條 minor。
