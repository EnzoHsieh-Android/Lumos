# 第三輪收貨

兩席全到(修補再掃、架構對齊),都是前兩輪沒參與的新代理,模型 claude-sonnet-5-6。引句全部錨定。

## 發現與處置

| id | 席 | 等級 | 內容 | 重現 | 處置 |
|---|---|---|---|---|---|
| G1 | 修補再掃-sonnet F1 | minor | 有登記的筆記存成別的編碼時,提醒說成「一條都沒登記」 | HIT 新案例先紅 | 折:盤點有錯又沒看到登記時,再問預檢;預檢說可能有就印「算不出來」 |
| G2 | 修補再掃-sonnet F2 | minor | 參數叫 cryptoObject 的包裝函式換行寫,對不上證據樣式;欄位指派反而對得上 | HIT 樣本先紅 | 折前半;後半單行樣式分不出來,寫進計劃的已知限制 |
| G3 | 修補再掃-sonnet F3 | minor | getStripeColor 這種單數條紋名會被叫成付款 | HIT 讀樣式 | 放行:只多一句不擋人的提醒;同一組樣式已改過兩輪,再逐字收窄又會漏掉真的付款寫法,寫進計劃 |
| G4 | 修補再掃-sonnet F4 | minor | create、new、init 三個前綴沒有測試 | HIT 三個逐個拿掉,補案例後都翻紅 | 折 |
| G5 | 修補再掃-sonnet F5 | minor | 筆記說提醒不走預檢,多個筆記庫時其實走 | HIT 讀碼 | 折 |

架構對齊席沒有發現。沒有重現不到的發現。這一輪沒有重大問題,照〈末輪修補複看〉不用再開一輪。

歸因:五條都是第二輪修補帶進來的,都只影響提醒的措辭、測試或說明。

## 改壞驗證

這次的判斷改壞 4 處(預檢條件拿掉、三個前綴逐個拿掉),全部翻紅。

## 先查世界

- G1(登記狀態;連三輪出現在同一支函式,這輪不是重大):PRIOR-ART: Semgrep 把只掃到一部分的檔另外列出,不當成掃過沒事(https://docs.semgrep.dev/kb/semgrep-code/semgrep-scan-troubleshooting )。採用同一個原則:讀不出來就講算不出來,不講成沒有。
- G2:PRIOR-ART: 官方參考頁的第二個參數名是 crypto(https://developer.android.com/reference/kotlin/androidx/biometric/BiometricPrompt ),原始碼是 Java 檔,Kotlin 不能對它用具名引數,所以具名寫法只出現在自家包裝函式;樣本照這點改正。
- G3、G4、G5:沒有新機制,沒有另外查。
