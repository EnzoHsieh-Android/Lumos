severity: minor

核對過、與原始輸出相符的部分:

- **截圖比對**:沒改的畫面在 99.5% 連過 10 次。改一個字在 99.5% 照樣過,在 99.99% 紅(相符率 99.970%)。沒改的畫面在 99.99% 連過 11 次。
- **輸入與閃退**:輸入 20 次全過,由檔案時間推的每次耗時與 19 到 45 秒大致吻合。閃退產物裡有 `crash-report.txt` 與 `.ips`。
- **效能**:主執行緒 Running 1.09 秒;`burnCPU`(`Lab.swift:5`)佔 91.6%;`waitLock`(`:8`)等了 181.69 毫秒。我把兩份 trace 複製出來跑 `xctrace triage --style hangs`,都是 `No Data`。
- **Android 新舊版對照**:流程、逐步紀錄、判定一致。
- **差異圖 PITFALL**:屬實。`vt/new/ev_bad` 沒有差異圖,修過之後的 `ev_fix` 有。
- **門檻與舊裁定**:`visual_threshold` 可設 99.5 到 100,`scripts/lumos` 的 `_e2e_visual_err` 接受,腳本會傳給 `THRESHOLD`。d1、d2 的轉述屬實。

以下是找到的問題,都不需要擋。

### f1
severity: minor
blocking: 否
引句:「承重的最小實驗同一天跑過、工具定案。」

端到端調研正文寫明,UI 與截圖改在模擬器跑是對 d2 的例外,由編排者推得,**等使用者確認**。總路線這一段和該篇摘要的 `WHY:` 只寫「只在模擬器跑、定案」,沒帶這個前提。

這個待確認事項也沒有 `REVISIT:` 行,調研的〈使用者的決定〉沒把它列為未決。只讀總路線或摘要就開實作計劃的人,會以為不用再問。

### f2
severity: minor
blocking: 否
引句:「真的要靠截圖看小改動,就把那個專案的門檻調高,上線前先拿沒改的畫面連跑幾次確認不會誤報。」

建議本身可行,但漏了已經量過的反例:

- `~/harness/maestro-visual-toolkit/reference.md:15,19`:iPad 同一畫面重拍只有 **99.913%**,並寫明「設 99.99 會誤殺」。在那種畫面上,99.97% 的單字改動跟重拍雜訊分不開,調高門檻沒有用。
- `Maestro截圖基準比對_調研.md:26` 建議的範圍是 99.5–99.9,這裡的建議超出它,筆記沒有交代。
- `visual_threshold` 是整個專案一個值,會套到所有畫面。
- 錄基準的連拍守衛固定是 99.9(`lib/visual-record.sh:28`),比調高後的驗收門檻寬。

### f3
severity: minor
blocking: 否
引句:「是;自家截圖工具包要跟著驗」

這句已經過時。工具包在同一天 15:55 修好(提交 `5782228 fix: Maestro 2.12 以上比對沒過時收得到差異圖`),`vt/new/ev_fix` 與 `vis/ev2` 也都驗到差異圖。三篇筆記都沒寫「已修、哪個提交、驗過」,讀的人會再排一次驗證或修補。

### f4
severity: minor
blocking: 否
引句:「[修法:從 maestro-visual-toolkit 重裝 visual-check.sh]」

這個修法照做有兩個坑:

- **沒有單支重裝的指令**:`install.sh` 要給 `--platform --device --app-id`,並且無條件覆寫 `.maestro/visual-env.sh`。那支檔的檔頭寫著「換裝置、換 app 就改這裡」,專案自訂的內容會被蓋掉。穩妥做法是只複製 `lib/visual-check.sh`。
- **修正還沒推上遠端**:`git -C ~/harness/maestro-visual-toolkit status -sb` 輸出 `## main...origin/main [ahead 1]`。別台機器從 GitHub 拉到的仍是舊版。推送是對外動作,我沒做。

### f5
severity: minor
blocking: 否
引句:「實驗用的 App 是自己寫的小 App。」

實驗 2(過、錯、沒跑到分得出來)跑的不是自寫 App。`iost/a2.txt`、`a3.txt` 是 `Launch app "com.apple.Preferences"`,`ios.yaml` 與 `pass.yaml` 也指向系統「設定」。結論不受影響,但實驗條件寫錯了。

另外,實驗 3 的 20 次是帶 `--no-reinstall-driver` 跑的(`loop20.sh`),筆記沒寫。同篇列的 Maestro 第 3757 號問題正是輸入文字弄死驅動。

### f6
severity: minor
blocking: 否
引句:「跟著 [[Projects/Android端到端驗收_計劃]]:現在只提醒;」

iOS 的毫秒類現在是**不判**:同批的端到端調研表寫「不判:沒有實體 iPhone」,效能調研的〈使用者的決定〉寫「這一層先不判」。這一節卻說「現在只提醒」,讀起來像 iOS 要做只提醒的輸出。

總路線同樣留著舊內容:第 6 層表列的「啟動與卡頓量測」和依據表的「效能第一層」,跟新寫的「有沒有變慢先不做」沒有對上。

### f7
severity: minor
blocking: 否
引句:「過:系統呼叫的呼叫樹指到等鎖的那支函式與那一行,共等 182 毫秒」

數字屬實,但少了一個重要限制。`iost/sc_lock.txt` 裡 `waitLock()` 只佔整棵樹的 **1.4%**(181.69 毫秒,總等待 12.82 秒)。同一棵樹裡,持鎖的背景執行緒那一支佔 33.1%,其餘也多是閒置等待。

這次是事先知道埋的函式名才找得到。筆記只提醒要看系統呼叫和呼叫者,沒說目標不會排在前面。實作計劃如果照「取佔比最高的那支」設計,會指錯地方;應先限定主執行緒、排除閒置的 `mach_msg`。

---

沒有開模擬器、沒有跑 `maestro test`,也沒改 repo。我在自己的 `/tmp` 席位目錄複製了兩份 trace 跑 `triage`,跑完已用指定的那行指令刪掉。
