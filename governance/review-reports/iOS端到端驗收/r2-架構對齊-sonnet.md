severity: major

**第 1 問:分層與依賴方向 — 對齊。**
- 碰模擬器的事全放在新的 `ios-e2e-run.sh`,lumos 只做判定、紀錄和推送前檢查,守住了 `scripts/lumos:63107` 寫的「lumos 不碰裝置」。
- 「三處共用一支」也守住了。「iOS 不套預設排除」改在算指紋、挑功能、推送前三處共用的範圍判斷上,沒有另寫一套(`scripts/lumos:63501`)。
- 新的沒涵蓋檔判法是在推送前模組檢查的同一個位置換成另一條,沒有跨層直呼。

**第 2 問:命名與錯誤處理 — 大致對齊,一處不一致(z1)。**
- 回傳碼 0、1、2、judge 拒寫回 2、`bundle_id`、`app`、`simulator` 設定鍵、`LUMOS_E2E_*` 環境變數、`t_ios_e2e_*` 測試名、鎖目錄命名,都跟 Android 鄰居同形。
- 沿用 `LUMOS_SKIP_ANDROID_E2E` 和 `lumos android-e2e`,計劃有寫理由,理由成立,不列。

**第 3 問:第二種做法 — 一處不對齊(z2)。** 其餘項目對齊:
- 腳本函式照抄、用測試比語法樹,開場掛鉤已有先例;不抽共用模組的理由成立。
- `non_app_dirs` 停在下一個 `Package.swift`,用的是既有歸屬函式。
- 刪檔往上找資料夾、換平台就擋,計劃都有寫理由,理由成立。
- 裝置鎖照 Android 做法。App 套件夾逐檔雜湊是新需求,因為 Android 的 APK 是單一檔,沒有現成做法可套。
- 按平台給字收在一支函式裡;拿不到設定的地方用固定中性字樣。

**第 4 問:落點 — 對齊。**
- 執行腳本另開 `Systems/ios-e2e-acceptance`,跟記憶體收集腳本另有自己一篇(`Systems/android-stability-collector`)的切法一致,也滿足「每支檔有家」。
- 共用的判定與推送前程式留在 `Systems/android-e2e-acceptance` 合理。實作時那篇的 `responsibility` 仍只寫 Android,要順手改成涵蓋兩個平台。

### z1
severity: minor

blocking: 否 — 只是擋下結果的命名跟鄰居不一致,結構是對的。

引句:「結果碼 `uncovered-ios-file`,清單鍵 `uncovered_files`」

1. 鄰居的結果碼和清單鍵一一對得上:`uncovered-module` 配 `uncovered_modules`,`uncovered-build-file` 配 `uncovered_build_files`,名字裡都不帶平台。
2. 新的這組,結果碼多了 `ios`,清單鍵沒有。照鄰居應該是 `uncovered-file` 配 `uncovered_files`;如果要帶平台,兩邊都帶。

file: `scripts/lumos:64878`
file: `scripts/lumos:64891`

### z2
severity: major

blocking: 是 — 推送前要略過 lumos 裝進專案的檔,專案已有固定做法,這裡改用另一種。⚠ 實際影響偏小,請編排者覆核等級。

引句:「lumos 裝進專案的檔(既有的發放清單)」

1. 計劃寫的是照發放清單扣掉,也就是只看檔名。
2. 既有的推送前分級、代碼審鏡頭等路徑走的是 `_vendored_skip`。它只跳過內容跟安裝時指紋一致的工具檔,工具鏈本體則一支都不跳。
3. `_vendored_state` 的說明寫明了為什麼不能只比檔名:專案自己改過工具裝進來的檔,或把自己的程式取成工具的檔名,會整個看不到。
4. 既有做法可以直接套:這一步手上已經有分岔點和被推送提交,正好是它要的範圍。計劃沒寫為什麼不用。
5. 建議改成:扣掉 `_vendored_skip` 回的那一組;如果刻意只看檔名,在計劃寫明理由(例如這些路徑不會編進 App)。
6. 之所以標 ⚠:工具檔都在固定的腳本路徑,被編進 iOS App 的機會很低。

file: `scripts/lumos:45716`
file: `scripts/lumos:45594`
file: `scripts/lumos:91846`

這次只讀程式與筆記,沒跑測試、沒開模擬器、沒改任何檔,也沒建暫存目錄,所以沒有要清的東西。

不對齊共 2 條,其中 major 1 條。
