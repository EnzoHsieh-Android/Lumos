severity: major

**固定席節點逐條判**
- `Issues/CSharp測試被動手腳新增告警閘回乾淨也不講沒比過`:不影響。範圍 1 沿用它的「提醒:」形狀,沒動新增告警閘的行為。
- `Systems/安全證據閘`:判定、離開碼、治理帳行為不變,該篇沒有合約行。但「沒登記的專案輸出不變」這個說法會失效,見 F4。
- `Systems/kotlin規則包`:規則分級不動。決策表新列的觸發字與守備範圍有缺口,見 F1 到 F3。
- `Systems/csharp規則包`:不影響它的升級 RULE。新規則放停放級,跟「停放時不做改壞證據」的 WHY 一致。

**逐節**
- 需求原話、重述、為什麼、不做、預期值表、依據來源、實務隱患、回退:已讀,除下列各條外無 finding。
- 範圍 1:見 F4。新 JSON 鍵 `security_gap` 不用提醒時不帶;我看過的舊輸出 golden 走早退或沒有圖譜的路,沒找到會被打紅的。
- 範圍 2:見 F1、F2、F3、F5、F6。
- 範圍 3:已讀,無 finding。條數與措辭的改動已由「各處文字與測試」概括涵蓋。

### F1 D-61 的觸發字叫不出要抓的壞寫法

改動新增 `biometricPrompt.authenticate(promptInfo)` 或 `prompt.authenticate(info)`,`BiometricPrompt` 的宣告在沒改到的行。觸發字只有 `BiometricPrompt`、`CryptoObject`,分大小寫而且要整字比對,所以 `biometricPrompt` 不算命中。情境段只看增行,D-61 不出現。我用 `_kt_sit_text_segments` 實跑,這兩段都回 `[]`。

標準寫法那一行含 `CryptoObject`,會被問;沒綁加密物件的寫法反而不問。這跟「改由 D-61 每次改到生物辨識都問」相反,而 `kt-biometric-no-crypto` 又維持不接閘。S6 的樣本是整支當新增,容易帶著型別宣告而轉綠,實際改動照漏。

severity: major
blocking: 是(這一列存在的目的就是在推送前問到沒綁加密物件的寫法)
引句:「改由 D-61 每次改到生物辨識都問。」
file: `scripts/lumos:51067`、`scripts/lumos:51936`、`skills/kotlin-idioms/checks-catalog.md:538`

### F2 拿掉防護不會被問

改動刪掉 `window.setFlags(FLAG_SECURE, FLAG_SECURE)`,或刪掉設 `filterTouchesWhenObscured = true` 的那幾行,沒有新增含觸發字的行。`_kt_sit_hits` 只走 `hunk[0]`(增行),刪行只用來排除只改空白的行,D-62、D-63 不出現。

範圍 1 明寫「拿掉 `[Authorize]` 也算」,S6 寫「改動碰到」就該列出,接手的人會以為範圍 2 也管刪除。〈不做〉列的限制(沒用到觸發字的畫面、XML、Java)沒有這一項。防護被拿掉是這幾列最該問的情況。

severity: major
blocking: 是(S6 的「碰到」做不到刪除,計劃也沒把它列為已知限制)
引句:「當改動碰到生物辨識、密碼欄遮罩、FLAG_SECURE、Play Integrity 或金鑰證明的寫法時」
file: `scripts/lumos:51936`

### F3 View 的敏感資料標記在 Kotlin 裡叫不出 D-62

Kotlin 改動新增 `view.setAccessibilityDataSensitive(View.ACCESSIBILITY_DATA_SENSITIVE_YES)`。官方簽名是 `void setAccessibilityDataSensitive(int)` 配 `boolean isAccessibilityDataSensitive()`,型別不對稱,我判斷 Kotlin 只能呼叫 setter(這點是推論,沒有編譯實測)。觸發字 `accessibilityDataSensitive` 前面要求非英數字元,比不到 `setAccessibilityDataSensitive`;常數名也不在觸發字裡。實跑回 `[]`。

這是 D-62 標準寫法點名的做法,照抄它的樣本會讓 S6 紅。把這一行改成 `..._NO` 拿掉防護時也不會問。觸發字要加 `setAccessibilityDataSensitive`。API 34 與 `setHideOverlayWindows` 這些名稱與等級本身沒錯。

severity: minor
blocking: 否(補一個觸發字即可)
引句:「API 34 起敏感節點標 `isSensitiveData` 或 `ACCESSIBILITY_DATA_SENSITIVE_YES`」
file: `scripts/lumos:51067`;官方頁 https://developer.android.com/reference/android/view/View

### F4 範圍 1 讓幾處「沒登記輸出不變」變成錯話,沒列進一起改

沒登記的專案改到 `[Authorize]` 後,`code-loop check` 放行小結會多兩行提醒。下列文字就錯了:
- `skills/lumos-project-notes/commands/06-代碼審與推送.md:12`:「沒登記的專案輸出不變」。這份手冊會發到消費專案。同檔第 17 行的 `security evidence` 說明也少了「怎麼登記」。
- `docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:387`:同一句。這篇也不在 `lands_in`。
- `scripts/lumos:114510`(「沒登記的專案一字不多」)、`scripts/lumos:113380` 與 `scripts/lumos:113606`(「輸出一字不變」)的註解。
- 範圍 2 另有一處:`Projects/Android資安與崩潰靜態檢查補齊_計劃.md:50` 寫明 lint 判得了的「不另開情境決策表列」。D-62 對到 ARCH-75(由 TapjackingVulnerable 判),翻了這個裁定。計劃只收掉第 67 行回頭條件的一半。

severity: minor
blocking: 否(只是文字過期)
引句:「`lumos code-loop check` 放行時的小結:它本來就開子程序跑」
file: `skills/lumos-project-notes/commands/06-代碼審與推送.md:12`

### F5 測試總檔釘死的不只總列數

主表加 ARCH-92 到 94 之後,`_KT_STATS_LINES` 裡逐字寫死的這些值都要跟著改:`ARCH 91`、各級、級的組合、`語意類 107`、`逐列查證 540`;補叫不出清單時還有 `111 個` 與 `代碼審 104`。計劃只寫「總列數」。

另外 `scripts/test_lumos.py:160541` 要求技能文件含「沒有任何機檢」。第 160603 行的改壞案例也靠這個字串。計劃要把措辭改成「沒有會擋的機檢」,這兩處得一起改。

severity: minor
blocking: 否(測試會明著紅,不會靜默放過)
引句:「一起改:四支情境樣本、〈統計〉的列數、〈叫不出的壞寫法〉、測試總檔裡釘死的總列數」
file: `scripts/test_lumos.py:149256`、`scripts/test_lumos.py:160541`

### F6 消費專案推送會多出要答的題,進行中的表態可能失效

消費專案更新工具鏈後,改到含新觸發字的 `.kt` 會多出情境段,沒答完由表態那一道擋。段身分的雜湊含候選列清單(`",".join(rows)`)。原本已命中舊列、現在又多命中 D-61 到 D-64 的段,身分會變,更新前寫好的表態對不上,要重填。

計劃只講範圍 1「只提醒、不擋」,範圍 2 與〈回退〉都沒寫這個升級影響。

severity: minor
blocking: 否(是加列的預期行為,缺的是一句說明)
引句:「決策表:D-61 對 ARCH-91,D-62 對 ARCH-75、ARCH-93」
file: `scripts/lumos:51971`

最高等級 major,blocking 2 條(F1、F2)。實驗目錄 `/tmp/lumos-seat-work/資安檢查補三個缺口/整合-sonnet` 已刪,repo 沒有改動。
