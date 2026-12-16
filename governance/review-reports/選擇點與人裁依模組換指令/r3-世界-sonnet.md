severity: minor

## 查到的世界做法

**1. 〈依據來源〉新增與改過的列逐列核對。** 我用 WebFetch 打開各網址讀了原文。

- **Gradle 增量建置頁**(https://docs.gradle.org/current/userguide/incremental_build.html):原文是「`lastModified` 與 `size` 沒變就沿用上次的指紋」,並寫明「Gradle does not detect changes when the stats of a file did not change」。支持表裡那句話。
- **共用工作樹那列**:官方講的與自己的推論已經分開。「每組新開一棵樹就沒有上一次建置可沿用」標成「自己的推論」,和 performance 頁、build_cache 頁的原文(任務輸入輸出沒變就略過、輸入檔預設以絕對路徑辨識)對得上。
- **cargo-mutants 原地模式**(https://mutants.rs/in-place.html):原文是可能因中斷或 panic 還原失敗,建議用 dedicated disposable checkout。與設計描述相符。
- **Bazel 遠端快取頁**(https://bazel.build/remote/caching):原文是「Each action has inputs, output names, a command line, and environment variables」,動作快取是 action hash 對到結果。「指令列變了就不沿用」標成從兩句推出來的推論,標法誠實。順帶一提,頁面也把環境變數列進動作定義。
- **StrykerJS 增量頁**(https://stryker-mutator.io/docs/stryker-js/incremental/):我開了兩次。〈Limitations〉原文是「Any other changes to your environment are not detected」,例子有環境變數、`.snap`、依賴更新。全頁沒有點名「設定」(`stryker.config`)。設計寫「不偵測環境與設定的變動」,「設定」兩字原文沒有,見 F1。
- **ExitStack**(https://docs.python.org/3/library/contextlib.html):文件確實寫了反序收掉。但設計用「」引起來的那句「要管理的資源個數或壽命在寫程式時定不下來」不是原文。原文講的是 variable number of context managers 與 optional / input-driven 的清理,見 F2。
- **`shlex.quote`**(https://docs.python.org/3/library/shlex.html):描述正確。另有 POSIX shell 專用的警告,macOS 不受影響。
- **`os.path.abspath`**(https://docs.python.org/3/library/os.path.html):原文是「大多數平台等同 `normpath(join(os.getcwd(), path))`」。設計的描述沒問題。頁面沒有講工作目錄不在時會丟什麼例外,設計是靠問題單的現象才寫 `OSError`,沒有宣稱文件支持,不算過度表述。
- **PRIOR-ART ⑤ 論壇串**(https://discuss.gradle.org/t/multi-module-build-fails-with-tests-filter/25835):串裡只有發問者一人兩則,第二則是他自己找到 `setFailOnNoMatchingTests(false)`,沒有人確認。設計寫「有人提到、沒人確認」,描述精確。
- **其他列**:PIT basic_concepts 頁的 NO_COVERAGE 與 SURVIVED 定義、gradle-pitest-plugin README、Stryker.NET 設定頁、cargo-mutants workspaces 頁都支持表裡的話。「前提是覆蓋量得完整」是設計自己的推論,可接受。
- **未重核**:arxiv 2102.11378 是 r1 就有的列,這輪沒重新開。
- **連結失效**:無。

**2. 部分測試跑不了的變異怎麼分類。**
- Stryker 把「沒有測試覆蓋」(NoCoverage,計入未偵測)與「測試跑出錯誤」(RuntimeError、CompileError,不計入分數)分開;Ignored 也不計入。來源:https://stryker-mutator.io/docs/mutation-testing-elements/mutant-states-and-metrics/ 。
- PIT 把 NO_COVERAGE、SURVIVED、NON_VIABLE、RUN_ERROR 分成不同狀態:https://pitest.org/quickstart/basic_concepts/ 。
- cargo-mutants 的 unviable 預設「計數但不印」(https://mutants.rs/mutants.html)。
- 設計把「被表拒絕的測試」記成跑不出結果(`no_result`),不算存活,也不走依覆蓋判存活。這等於 RuntimeError 或 NON_VIABLE 那一類,與通行做法同方向。差別是這裡的跑不出結果會重跑並擋推送,比各工具「排除出分數」更嚴,但對守衛工具是合理的。

**3. 指令列入舊結果沿用的比對。**
- Bazel 動作含指令列與環境變數。
- Gradle 的 `Test` 任務把 `--tests` 的內容記成輸入屬性 `filter.commandLineIncludePatterns`,改了就不算 up-to-date(https://discuss.gradle.org/t/build-cache-miss-the-task-was-not-up-to-date-because-of-the-following-reasons-value-of-input-property-filter-commandlineincludepatterns-has-changed-for-task/27988)。這是論壇討論,不是官方頁。
- Stryker 增量把「環境變動不偵測」列為限制,屬已知缺口。
- 設計只比指令字串,不比 Gradle 版本、JDK、環境變數。我沒找到某篇公開事故明講「只比指令會出事」。世界通行做法有兩種:把環境一併列入(Bazel),或明列限制(Stryker)。設計屬於後者,但它在〈依據來源〉把 Stryker 當反例,見 F3。

**4. 比例門檻與基準線。**
- Spinnaker 的 canary 最佳實踐說每個指標至少要約 50 筆時間序列才能得準確結果(https://spinnaker.io/guides/user/canary/best-practices/),並建議基準線與 canary 同版本同設定。
- Google SRE Workbook〈Canarying Releases〉:https://sre.google/workbook/canarying-releases/ 。
- 我沒找到有來源直接說「沒有基準線的比例門檻會大量誤觸發」。查過的詞:canary analysis ratio threshold minimum sample size baseline false positives。
- 設計有 10 筆樣本下限、標明數字暫定、實跑後重定,而且觸發條件是人讀帳後決定退版,不是自動回滾。這與樣本下限加實測後校正的做法一致。

**5. AGP 與 Kotlin 增量編譯在「內容還原、修改時間較新」時的行為。**
- 查過的詞:Kotlin Gradle incremental compilation restored content newer lastModified、Gradle incremental build same size same timestamp、GRADLE-2096。
- 沒找到「內容相同但修改時間較新」造成錯誤的公開 issue。
- 找到的是相反方向:Gradle 指紋含檔案內容雜湊,只有 `lastModified` 與 `size` 都沒變才跳過重算,內容變而兩者都沒變會漏偵測(GRADLE-2096:https://issues.gradle.org/browse/GRADLE-2096 )。設計既有的錯開修改時間機制 `_kill_wait_new_second`、`_kill_after_write` 正是在擋這種情形。
- Kotlin JVM 增量用 classpath snapshot(https://kotlinlang.org/docs/gradle-compilation-and-caches.html)。我沒找到它對「內容還原、修改時間較新」的明確說法,這一小項判不準。

方向:對 — 一個模組一份設定一次執行(https://mutants.rs/workspaces.html、https://github.com/szpak/gradle-pitest-plugin/blob/master/README.md)、原地改壞加還原搭可丟棄工作目錄(https://mutants.rs/in-place.html)、「測不出」與「沒覆蓋」分開報(https://stryker-mutator.io/docs/mutation-testing-elements/mutant-states-and-metrics/、https://pitest.org/quickstart/basic_concepts/),與世界做法同向。

## Findings

### F1 StrykerJS 增量那句多了「設定」兩字
severity: minor
blocking: 否 — 這句是「這裡不照它」的旁證,不支撐承重決定,所以不到 major。
- spec 位置:PRIOR-ART ⑨ 末句,以及〈依據來源〉舊帳那一列,兩處都寫「不偵測環境與設定的變動」。
- 來源:https://stryker-mutator.io/docs/stryker-js/incremental/ 〈Limitations〉。
- 來源怎麼說:只列「Any other changes to your environment are not detected」,例子是環境變數、`.snap`、依賴更新。全頁沒有點名 config 或 `stryker.config`。「設定」是設計審 r2 世界席轉述加上去的,頁面本身不支持。
- 不合處:引用文件原話時多出文件沒有的字。改成「不偵測環境變動(環境變數、依賴更新等)」即可。
引句:「設計審 r2 世界席回報它的文件明寫不偵測環境與設定的變動」

### F2 ExitStack 那列把自己的說法放進「標準庫文件:」並加上引號
severity: minor
blocking: 否 — `ExitStack` 本身適用於這個用法,只是引號內的話不是原文。
- spec 位置:〈依據來源〉「每棵樹用 `ExitStack` 收」那一列。
- 來源:https://docs.python.org/3/library/contextlib.html 。
- 來源怎麼說:「supporting a variable number of context managers and other cleanup operations in a single with statement」,並說回呼以註冊的反序呼叫,等同巢狀 `with`。文件沒有「壽命定不下來」這個說法。
- 不合處:設計真正需要的是「各棵樹壽命交錯、不能巢狀」。這是設計從 `ExitStack` 的行為推出來的,不是文件原話。應把引號拿掉,或改成「文件講可變數量的資源與清理;壽命交錯是自己的推論」。
引句:「的情形,離開時依登記的反序收掉」

### F3 把 StrykerJS 列為反例,自己卻有同樣缺口
severity: minor
blocking: 否 — 只影響存活列的沿用,不影響殺掉判定,且有〈回退〉與重跑出口。
- spec 位置:〈依據來源〉舊帳那一列,以及〈選擇點端〉舊帳比對只比 `modules` 的指令短雜湊。
- 來源:https://stryker-mutator.io/docs/stryker-js/incremental/ 、https://bazel.build/remote/caching(動作含環境變數)。
- 來源怎麼說:Stryker 把環境變動列為限制;Bazel 把指令列與環境變數都放進動作定義。
- 不合處:設計說「這裡不照它」,但實際上 Gradle 版本、JDK、環境變數改了,舊存活列照樣被沿用,跟 Stryker 的缺口同一類。這不是錯,最小解可以接受。建議在〈實務隱患〉明寫「不比 Gradle/JDK/環境,同 Stryker 的已知限制」,並帶一個回頭條件。目前文字讓人以為這個缺口已被排除。
引句:「StrykerJS 的增量模式不偵測環境與設定的變動、文件把它列為限制」

最嚴重等級 minor,blocking 共 0 條。
