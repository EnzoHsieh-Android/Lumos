severity: major

### c1
severity: major
blocking: 是
引句:「`xctrace record`(Time Profiler 加 Hangs),再 `xctrace triage`」

- **問題**:「在算還是在等」這一層選的 `xctrace triage` 只報「卡住」,也就是超過門檻的主執行緒無回應。沒到門檻的退步,例如啟動慢了幾成、某段多花幾十毫秒,triage 會列不出任何東西。接手的人照做,容易判成「沒有主嫌」就停住。
- **筆記只提了一半**:〈查到的〉只說它「不能拿來看滑動掉幀」,讀起來像啟動退步可以用它。
- **實驗蓋不到**:實驗 2 只寫「埋一個已知的慢函式」,沒指定要短於卡住門檻,也沒要求跑 triage 或區分「在算」與「在等」。慢函式埋得夠長就會過,這個承重前提沒有任何實驗驗到。
- **查證**:
  - `xcrun xctrace help triage`:`Analyze an already-recorded trace and report the hangs it holds`,`--style` 只有 `[hangs]`。
  - `xcrun xctrace record --template 'Time Profiler' --show-recording-options`:`"Hangs" : { "hangsThreshold" : 250 }`。
- **對照 Android**:`Android逐層診斷_計劃` 的 L1 要回答任何退步項「是在算(Running)還是在等」,不限於卡住。

### c2
severity: minor
blocking: 否
引句:「這台 Mac 只列得出兩台關著的模擬器,沒有實體 iPhone。」

- **問題**:台數不對。
- **查證**:2026-12-26 跑 `xcrun simctl list devices`,iOS 27.3 底下有 12 台,全部 Shutdown。`xcrun xctrace list devices` 同樣列出 12 台模擬器。
- **不受影響**:「沒有實體 iPhone」屬實。

### c3
severity: minor
blocking: 否
引句:「MetricKit、Xcode Organizer 進閘:總路線已排除。」

- **問題**:總路線只排除了 MetricKit,沒提 Xcode Organizer。
- **查證**:`iOS平移總路線_計劃.md:106` 寫的是「上線後的裝置回傳資料(MetricKit)不當推送前的閘」;在該檔搜 `Organizer` 沒有任何命中。

### c4
severity: minor
blocking: 否
引句:「兩份記憶體快照,`heap -diffFrom` 比」

- **問題**:這一列把 `instances` 跟 `java_growth` 併在一起。Android 的 `instances` 不是比差異,而是數第二份快照裡的實例總數有沒有超過上限。`heap -diffFrom` 只列新出現的物件,第一份快照就已存在的實例不會算進去,照這列做會少算而放過超量。
- **查證**:
  - `man heap`:`-diffFrom=<memgraph> Show only the new objects since the specified memgraph.`
  - `Android記憶體與穩定性驗收_計劃.md:57`:「N 輪後那份 Java 快照 | 宣告的類別實例數超過上限」。

### c5
severity: minor
blocking: 否
引句:「這台 Mac 的 DiagnosticReports,只收這次之後、那個 App 的;加上前後比程序編號有沒有變」

- **問題**:Android 的 `exits` 包含崩潰、原生崩潰、ANR、低記憶體被殺、記憶體上限五種(`Android記憶體與穩定性驗收_計劃.md:59`)。這個 iOS 候選在模擬器上判不到記憶體被砍,效能那篇自己也寫模擬器不會這樣做;卡死不退出也不會進程序編號比對。
- **影響**:`peak_vitals` 那列有寫「在模擬器上判不了」,這一列沒寫,容易被當成整項可判、通過就代表沒有這幾種退出。

### c6
severity: minor
blocking: 否
引句:「設定段、按功能挑著跑、查證紀錄、放行、推送前擋都沿用同一套,查證紀錄的指紋也照同一種算法。」

- **問題**:說得比查過的肯定。下面的「要換的」清單漏了兩處綁 Android 的地方:
  - 執行腳本 `scripts/templates/android-e2e-run.sh` 整支靠 adb。
  - 指紋的預設排除只認 `src/test`、`src/androidTest` 這類 Android 命名(`scripts/lumos:63481` 起的 `_e2e_default_excluded`),iOS 的測試目錄不會被排除,只改測試也要重跑。
- **影響**:接手的人若以為只換表上那幾個零件,會低估工作量。

### 查過、沒發現問題的部分
- **Maestro**:CHANGELOG 的 2.11.0、2.12.0 條目、第 3855 號問題單 2026-12-24 的貢獻者回覆、第 3757 號仍開著、`setAirplaneMode` 官方說明,都與筆記相符。第 3538、3633、3475 號沒有開來看。
- **Apple 工具與文件**:
  - `xctrace show` 的參數、`xcresulttool` 的逐輪 `measurements` 欄位、`leaks --outputGraph`(實跑過,可用)相符。
  - `-enablePerformanceTestsDiagnostics` 與 Apple 的模擬器記憶體、效能基準兩頁文件相符。
- **章節引用與 Android 做法**:〈四層與往下的條件〉、〈一次驗收跑什麼〉、〈定案前要做的最小實驗〉都存在。毫秒類只提醒、快照保存 7 天、三份雜湊的說法屬實。
- **沒查**:`iOS測試防竄改_計劃` 改成 done,我只看到該檔的審查紀錄,沒有驗它的條款是否全數完成。

本席沒有改 repo,也沒開模擬器;自己那一層暫存目錄已刪。
