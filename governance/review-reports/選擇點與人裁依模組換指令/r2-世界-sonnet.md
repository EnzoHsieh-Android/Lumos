severity: minor

## 查到的世界做法

**1. 共用工作樹**
- 我查了 Gradle 增量建置、檔案系統監看、Kotlin 增量編譯、cargo-mutants 的 in-place 模式。
- Gradle 增量建置官方頁:輸入輸出各做內容雜湊指紋。但「檔案的 `lastModified` 與大小沒變時,沿用上次的指紋」,而且「Gradle 不會偵測 stats 沒變的檔案改動」。
- 所以「改壞再還原」只在兩次寫入的修改時間不同時才安全。設計的做法正好對應這點:`_kill_wait_new_second`、`_kill_after_write`、`_kill_revert` 與 `mstate` 都在錯開修改時間,錯不開就降成弱證據(`scripts/lumos` 約 33911–33928、35665–35675 行)。
- 這樣改壞又還原後,不會誤用改壞時的產物。把存活判成殺掉、或反過來的風險,設計已用既有機制擋住。
- 檔案系統監看頁:沒有講「程式快速連續改檔會漏事件」,只說 VFS 狀態遺失、網路磁碟不支援,且「輸入輸出宣告正確就不該發生」。查不到公開的反例。
- Kotlin 增量編譯:搜尋沒找到「同修改時間改了沒重編」的已知 bug。官方建議出問題時開 `kotlin.build.report.verbose=true` 或設 `kotlin.incremental=false`。
- cargo-mutants:預設複製整棵樹,`--in-place` 較快、且能重用 `target`。風險是中斷或 panic 時還原失敗,殘留壞法,建議用一次性的 checkout。設計的「沿用前先驗乾淨、不乾淨就換樹」正是這個緩解。
- 來源:https://docs.gradle.org/current/userguide/incremental_build.html 、https://docs.gradle.org/current/userguide/file_system_watching.html 、https://mutants.rs/in-place.html 、https://kotlinlang.org/docs/gradle-compilation-and-caches.html

**2. 成本**
- 我查了官方頁與公開量測。官方只說設定階段每次都跑、設定快取可以略過它(https://docs.gradle.org/current/userguide/performance.html)。
- 「換模組第一次編譯」沒有公開的量級數字,所以設計自己標「下界、S11 實跑校正」是誠實的,沒有世界依據推翻它。

**3. 時限截斷不保存**
- StrykerJS 增量模式:被中斷時「把目前收集到的部分結果存進增量報告」,下次接著跑(https://stryker-mutator.io/docs/stryker-js/incremental/)。
- cargo-mutants `--iterate`:不是續跑。它只讀前次的 `caught.txt` 等檔,跳過已抓到的壞法(https://mutants.rs/iterate.html)。
- Google 差異式變異測試(摘要):只改動行、「限制每行與每次審查的壞法數」,沒查到跑不完時的續跑機制(https://arxiv.org/abs/2102.11378)。PDF 無法解析,只能看摘要。
- 沒有來源說「不保存半份結果會出事」。設計以 `--only` 單行重跑代替,又有〈實務隱患〉的 REVISIT,取捨站得住。

**4. 舊帳相容**
- Stryker 增量:靠 git 式差異比對程式與測試檔,且明寫「其他環境變動不會被偵測」。測試指令與設定變動不在比對內,跟設計同一缺口(https://stryker-mutator.io/docs/stryker-js/incremental/)。
- Stryker.NET 的 `since`/baseline:原始碼或單元測試一變就重置受影響的壞法(https://stryker-mutator.io/docs/stryker-net/configuration/)。
- Bazel:action 的定義含「輸入、輸出名、指令列、環境變數」(https://bazel.build/remote/caching)。指令列是快取鍵的一部分。
- Gradle:任務輸入含已註解的屬性與任務實作,頁面沒提命令列參數(https://docs.gradle.org/current/userguide/incremental_build.html)。
- 結論:世界上有兩種做法。Bazel 把指令併進鍵,Stryker 與設計一樣不比。設計的缺口有先例,但不是業界慣例(見 F2)。

**5. 回退**
- 搜尋找到 Google SRE Workbook 的 Canarying Releases 章,講「好或壞的評估」與整合進發佈流程(https://sre.google/workbook/canarying-releases/)。沒讀到它對 kill switch 或回退觸發條件的原文。
- 可確認的是:設計的觸發條件帶數字,有確認指令,也明寫「數字是 AI 定的」。我沒找到來源要求「每個新機制都必須有獨立開關」。
- 設計沒給共用工作樹單獨的開關,理由是它退回「每組一棵」要整包退。這是取捨,不是世界已知的錯。

**6. 〈依據來源〉逐列核對**
- cargo-mutants 預設只跑被改套件的測試:支持。
- gradle-pitest-plugin:「測試在別的子專案」要明寫 `mainSourceSets` 與 `additionalMutableCodePaths`:支持。
- Stryker.NET:多個測試專案時從被測專案資料夾跑:支持。
- 論壇串(https://discuss.gradle.org/t/multi-module-build-fails-with-tests-filter/25835):「從根目錄廣播會失敗」支持,但「唯一的解法」是過度表述(見 F3)。
- 共用工作樹那列:只有一半支持(見 F1)。
- 不開建置快取那列:build_cache 頁沒有明寫「改了原始碼就不命中」,只是從「鍵由輸入算出」推得。可接受。
- StrykerJS 增量:支持。
- Google arXiv:摘要支持「限制每行與每次審查壞法數」。
- 連結失效:無。

方向:對 — 差異式只動改到的行與一組一指令符合 PIT、cargo-mutants、Stryker 的多模組做法(https://mutants.rs/workspaces.html 、https://github.com/szpak/gradle-pitest-plugin/blob/master/README.md);原地改壞再還原是 cargo-mutants 官方支援的模式(https://mutants.rs/in-place.html),設計加的修改時間錯開與乾淨檢查正好補它的已知風險。

## Finding

### F1 〈依據來源〉共用工作樹那列與 PRIOR-ART ⑥:引的句子不在來源裡
severity: minor
blocking: 否 — 承重的決定(共用樹)還有自己的實測撐著,只是引文對不上來源。
- spec 位置:〈依據來源〉「同一個平台的各組共用一棵隔離工作樹」那列。
引句:「Gradle 官方:輸入與輸出自上次執行沒變的任務會被略過,這種重用只限同一個工作目錄的上一次建置」
- 來源:performance.html 只說「輸入沒變的任務被略過」,沒提只限同一工作目錄。build_cache.html 說快取輸出可「從本機任何位置的更早建置」重用,輸入預設以絕對路徑辨識。
- 不合:「只限同一個工作目錄」與「換目錄只能靠建置快取」這兩句不是官方原文,只有「絕對路徑辨識」那半句有來源。這句該改成引 build_cache 頁的原文,或標明是自己的實測推論。

### F2 〈選擇點端〉舊帳:指令字串不在比對內,業界有兩種做法
severity: minor
blocking: 否 — 設計已明文承認缺口,且 Stryker 同樣不比對,不是已知會出錯的做法。
- spec 位置:〈選擇點端〉舊帳「沒涵蓋的」那條。
引句:「沒涵蓋的:模組沒變、只改了表裡那個模組的指令字串。」
- 來源:Bazel 的 action 定義含指令列(https://bazel.build/remote/caching)。Stryker 增量明寫其他環境變動不偵測(https://stryker-mutator.io/docs/stryker-js/incremental/)。
- 不合:設計跟 Stryker 同側。「只改指令字串、舊存活列照帶」會讓用舊指令量的存活被沿用。這是承認的缺口,沒有來源說它會出事,所以不到 major。若要補,最小解是把 `modules` 比對延伸成「模組加指令的雜湊」。

### F3 PRIOR-ART ⑤:對論壇串的描述過度
severity: minor
blocking: 否 — 只影響引用精確度,不影響任何設計決定。
- spec 位置:PRIOR-ART ⑤。
引句:「論壇那串唯一的解法是把測試任務設成「沒有符合的測試也不算失敗」」
- 來源:該串原文只有提問者描述失敗,與後面一則回覆提到 `setFailOnNoMatchingTests(false)`「或可解決」,並未確認這是被接受的或唯一的解法。
- 不合:「唯一」是過度表述。改成「串中有人提到」即可。

總結:最嚴重等級 minor,blocking 共 0 條。
