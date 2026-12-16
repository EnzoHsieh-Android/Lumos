severity: major

## 查到的世界做法

**1. 多模組變異測試怎麼決定「一個變異跑哪些測試」**
- 查了:cargo-mutants workspaces、PIT 聚合文件、gradle-pitest-plugin README、Stryker.NET configuration。
- cargo-mutants 預設「每個壞法只跑被改套件的測試」,要跑全工作區得加 `--test-workspace` 或 `--test-package`。頁面沒講 `--in-diff` 怎麼選套件。https://mutants.rs/workspaces.html
- PIT 的 Gradle 外掛要在每個要處理的子專案各自套用。測試放在別的子專案(例如 `itest`)時,要明寫 `mainSourceSets`、`additionalMutableCodePaths`。README 說 Android 不直接支援,只指向一個社群分支。https://github.com/szpak/gradle-pitest-plugin/blob/master/README.md
- pitest.org 的 aggregating 頁只講「各模組報告彙總」,Maven 用 `report-aggregate`。它沒提 Gradle,也沒提跨模組的測試怎麼配置。https://pitest.org/aggregating_tests_across_modules
- Stryker.NET 預設在測試專案資料夾執行。只有一個被測專案對多個測試專案時,才用 `test-projects` 並改在被測專案資料夾執行。它明說「一個被測專案可以對多個測試專案」。https://stryker-mutator.io/docs/stryker-net/configuration/
- 跨模組殺掉怎麼報:這幾份文件都沒有針對「測試在別模組」的報告規則。
- mutmut、Infection 是單專案工具,沒有 monorepo 語意,所以沒有可對照的做法。
- 對設計的判斷:「依測試所在模組換指令」比 cargo-mutants 的「依被改檔所在套件」多走一步。Stryker.NET 的多測試專案與 PIT 的 `itest` 例子支持這個方向。

**2. Google 差異式變異測試與 Bazel**
- 查了 Practical Mutation Testing at Scale 全文(我讀了 PDF 文字)。
- 全文只說「只對變更行做」「限制每行與每個審查的壞法數」,另有一個上限:最多回報變更檔數的 7 倍。
- 它也說 Google 用 Bazel,測試覆蓋分析會回報哪個測試目標覆蓋某一行。這是「用覆蓋決定跑哪些測試目標」,不是用模組換指令。https://arxiv.org/pdf/2102.11378
- 〈Does mutation testing improve testing practices?〉我沒有開。
- 對設計的判斷:「逐測試覆蓋挑測試」與 Google 的覆蓋到測試目標同方向。Gradle 的模組在這裡對應 Bazel 的測試目標。

**3. Gradle 多專案成本與 `--tests`**
- 官方寫明任務選項「必須緊接在任務名之後」,所以 `gradle :a:testX --tests A :b:testY --tests B` 是合法寫法。https://docs.gradle.org/current/userguide/command_line_interface.html
- 論壇 Gradle 人員說 `--tests` 不是全域選項,只作用在它前面那個任務。https://discuss.gradle.org/t/gradle-chaining-test-tasks-with-tests-filter/44310
- 預設一個任務失敗就整個建置停下;`--continue` 才會讓其他任務繼續跑。
- 一次呼叫帶多個模組任務可行,但失敗歸因、各自逾時與各自旗標(合批編譯、覆蓋)都會混在一起。「一組一次呼叫」合理,我沒找到更省的官方做法。
- 建置快取的 key 由任務輸入決定,改了原始碼就是 cache miss,同機各工作目錄可共用本機快取。絕對路徑會影響可重用性。https://docs.gradle.org/current/userguide/build_cache.html
- 「不開建置快取」是保守選擇,Gradle 文件不支持「壞法產物會被污染」這個擔心。設計自己也承認沒驗過,這是慢但安全的取捨,我不判錯(見 F3)。

**4. 同名測試跨模組**
- Gradle `--tests` 的語意:以大寫開頭的是簡單類別名,否則是全名,`*` 只是純文字萬用字元。同一個任務可以接多個 `--tests`。https://docs.gradle.org/current/userguide/java_testing.html
- 「簡單方法名」不在官方語意裡。設計的 `'*{method}'` 是萬用字元寫法。
- 這份文件沒講跨模組同名怎麼分辨。要分辨只能靠 `:模組:任務`,也就是設計的分組方式。
- 設計把同名判成「跑不出結果」,是最保守的處理。

**5. 快篩合併執行與斷路器**
- 搜了 mutant schemata、timeout 歸因。找到的是:schemata 把所有變異放進同一個建置、執行時用旗標選一個,逾時無法判定是無窮迴圈還是只是變慢。
- Stryker 把 Timeout 算成 detected(killed 加 timeout)。https://stryker-mutator.io/docs/mutation-testing-elements/mutant-states-and-metrics/
- 設計把 timeout 與弱證據判成 `no_result`,不算殺掉,比 Stryker 保守,方向對。
- 斷路器門檻(按組計數、樣本變少)沒有文獻或工具的數字可對照。這是我查不到,不是找到問題。

**6. 設定錯整次擋 vs 部分結果照寫**
- 查了這類慣例的一般做法。「設定錯是 error、不是 failure」與 fail fast 是通行慣例,但我沒找到專門講「整次擋會出事」或「部分寫會出事」的公開經驗。
- Stryker 把測試跑壞(RuntimeError)排除在分數外。這支持「結果不明不算守住也不算殺掉」。
- 設計的整次擋(開跑前、帳不動)與這些慣例一致。

**7. 〈依據來源〉表核對**
- 表有 19 列;我開了所有帶外部網址的來源,對 `[[...]]` 內部連結的列沒有核對。
- 支持的:
  - cargo-mutants 預設只跑被改套件(第 1 列)。
  - 論壇那串確認從根目錄廣播 `--tests` 會讓沒有該測試的子專案失敗。
  - arxiv 的「每行與每次審查限制壞法數」。
  - RFC 8259 §4 的「物件鍵是字串」是通則,我沒再開。
- 不支持或有出入的(詳見 F1、F2):
  - 第 2 列的 pitest.org 頁面沒講「測試在別模組要明寫設定」。
  - 第 1 列與 PRIOR-ART ③ 的 Stryker.NET「從被測專案起跑」不準。
  - PRIOR-ART ⑤ 說論壇的解法是「指名子專案的任務」。實際那串的解法是 `failOnNoMatchingTests=false`。
- 連結都沒失效。

**8. 〈不做〉、〈回退〉與帳加欄位**
- 沒找到「這樣會出事」的公開經驗。
- 只增不改的帳加欄位,業界通行的是 tolerant reader:讀端忽略不認得的欄位。https://martinfowler.com/bliki/TolerantReader.html
- 設計的作法是新欄位「有才寫」、既有欄位不變,並在回退節要求用假帳驗證舊讀端是略過不是出錯。這符合通行做法。

方向:對 — 一個模組一份設定、一次執行、結果再合併,是 cargo-mutants(https://mutants.rs/workspaces.html)與 gradle-pitest-plugin(https://github.com/szpak/gradle-pitest-plugin/blob/master/README.md)的共同形狀。Stryker.NET 允許多個測試專案對一個被測專案(https://stryker-mutator.io/docs/stryker-net/configuration/),也支持「依測試所在模組」。

## 發現

### F1 依據來源表第 2 列:PIT 頁面不支持被引的那句話
severity: major
blocking: 是 — 依據來源表的來源不支持一個承重的設計決定。
- spec 段落:〈依據來源〉第 2 列「照測試所在的模組換指令」。
- 引句:「守衛測試可以在別的模組;PIT 文件也把」
- 來源 https://pitest.org/aggregating_tests_across_modules 只講跨模組報告彙總(Maven `report-aggregate`、Java `ReportAggregator`),沒提 Gradle,也沒有把「測試在別的模組」列為要明寫設定的情形。
- 不合處:這一列支撐的是整份設計最承重的決定。能支持它的是 gradle-pitest-plugin README 的 `itest` 與 `additionalMutableCodePaths` 段,以及 Stryker.NET 的 `test-projects`,不是這個網址。要改成引這兩個,或把 PIT 那句刪掉。
- 設計方向本身不受影響。

### F2 Stryker.NET 與 Gradle 論壇的描述與原文有出入
severity: minor
blocking: 否 — 只是引述不準,不影響承重決定。
- spec 段落:〈依據來源〉第 1 列;〈PRIOR-ART〉③、⑤。
- 引句:「Stryker.NET 從被測專案起跑;Gradle 從根目錄廣播篩選會讓沒有那支測試的模組失敗」
- Stryker.NET 預設從測試專案資料夾執行,只有多個測試專案時才改在被測專案資料夾執行。
- 論壇那串的解法是 `setFailOnNoMatchingTests(false)`。PRIOR-ART ⑤ 寫成「指名子專案的任務」,與原文不同。
- 另一串提到指名 `:sub:test` 仍可能失敗。https://discuss.gradle.org/t/multi-module-build-fails-with-tests-filter/25835
- 要改成與原文一致的說法。

### F3 〈不做〉「不開建置快取」的理由與 Gradle 文件不一致
severity: minor
blocking: 否 — 不開快取只是慢、不會做出錯誤結果;設計也已承認沒驗過。
- spec 段落:〈不做〉第 1 項。
- 引句:「但建置快取是跨工作樹共用的本機狀態,壞法編出來的產物會不會被下一棵樹拿去用沒有驗過」
- Gradle 文件說快取 key 由任務輸入決定,改了原始碼就 miss,所以壞法產物被誤用的路徑不明。https://docs.gradle.org/current/userguide/build_cache.html
- 設計把風險說成「沒驗過」,這個用語誠實。建議把理由改寫成「為了不依賴快取的正確性而放棄約一半的加速」。要真的排除污染,得做一次實驗。這是文字問題,不影響結論。

總結:最高等級 major,blocking 共 1 條。
