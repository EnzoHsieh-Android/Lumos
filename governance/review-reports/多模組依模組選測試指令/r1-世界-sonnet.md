severity: minor

## 查到的世界做法

**1. 〈依據來源〉逐列核對**

- Gradle 多專案文件(https://docs.gradle.org/current/userguide/multi_project_builds_intermediate.html):我讀到的內容只講「`gradle test` 往下走整個階層,子專案沒有該任務會報錯」,以及 `:子專案:任務` 可指名單一專案。頁面完全沒提 `--tests`。它只支持「用模組路徑指名任務」,不支持「廣播篩選會失敗」。
- 論壇串(https://discuss.gradle.org/t/multi-module-build-fails-with-tests-filter/25835):發文者在根目錄用 `--tests`,沒有該測試的子專案會失敗。串裡給的解法是在測試任務的 `filter` 設 `setFailOnNoMatchingTests(false)`,不是逐模組指名。搜尋結果另有 https://discuss.gradle.org/t/how-can-i-make-the-test-task-run-a-given-test-that-exists-in-only-one-subproject-without-failing-in-all-others/4171 ,以及 Lucene 的做法:關掉失敗,再於建置結束時檢查是否至少跑了一個測試(https://apache.googlesource.com/lucene-solr/+/refs/heads/LUCENE-9670/gradle/testing/fail-on-no-tests.gradle)。PRIOR-ART 寫「官方論壇的解法同樣是逐模組指名」與此串不符,見 F1。
- `Settings`(https://docs.gradle.org/current/dsl/org.gradle.api.initialization.Settings.html):`include` 之後可改 `project(':baz').projectDir = file('foo/baz')`。「表的鍵用資料夾」這列成立。
- 建置快取(https://docs.gradle.org/current/userguide/build_cache.html):預設不啟用,用 `--build-cache` 或 `org.gradle.caching=true` 開。`Test` 在可快取任務清單內,輸入沒變時會 FROM-CACHE 而不執行。這列成立。UP-TO-DATE 是另一個機制,不開快取也會發生。隔離新樹沒有舊輸出,所以對這份設計無影響。
- Android 命令列(https://developer.android.com/studio/test/command-line):頁面說頂層 `test` 會跑每個模組,`mylibrary:任務` 可指定模組,變體任務是 `test<變體>UnitTest`,`--tests` 範例用的是變體任務。頁面沒講產品風味命名,也沒講純 Kotlin 模組的 `test`,所以「有風味的沒有 testDebugUnitTest」這句不在這頁。
- cargo-mutants(https://mutants.rs/workspaces.html):預設每個變異只跑被改套件的測試,可用 `--test-workspace` 或 `--test-package` 改變。這列成立。
- PIT(https://pitest.org/quickstart/commandline/):`targetTests` 吃 glob,範例都帶套件名。「類別全名」大致成立,但準確說是帶套件的 glob。
- Bazel 套件(https://bazel.build/concepts/build-ref):套件含所有子資料夾,但不含自己有 BUILD 檔的那些。內容成立。凍結副本引的 `versions/7.0.0/...` 網址我取到 404,見 F4。

**2. 現成的自動依測試名找模組**

- 官方開關確實存在,但不是命令列旗標。`TestFilter.failOnNoMatchingTests` 要在建置腳本或 init script 設。我取 TestFilter 的 DSL 頁得到 404,只能靠論壇串與 Lucene 腳本佐證。
- 用 init script 在命令列注入這個設定後,`./gradlew test --tests X` 就能在根目錄廣播。壞處:全模組都沒命中時也回成功,所以 Lucene 另外加了「至少跑到一個」的結尾檢查。對這份設計的探針(拿不存在的測試名,指令要失敗)來說,這個做法會把探針打成假綠。這個做法算「單獨用會漏」,不該採用。「廣播加結尾檢查」則是這份設計沒比較過的替代方案,見 F2。
- 測試分片與受影響模組偵測(Tooling API、Bazel 式目標)我沒有查到能從測試名直接得到 Gradle 任務的現成做法,Bazel 靠 BUILD 檔宣告目標,等於也是人手維護的表。

**3. 同名測試定位**

我只確認了 JUnit 與 Android 的 `class=全名#方法` 寫法(Android 頁面 Table 3),以及 PIT 用帶套件的 glob。Stryker、mutmut、Infection 的定位方式我沒有逐一取得頁面,⚠ 交編排者決定是否補查。已知的兩個外部做法(Android 的 `類別全名#方法`、PIT 的帶套件 glob)都比單用方法名多帶一層類別或套件,所以「只用方法名」是少數做法。這份設計用「撞名時全跑取最差、殺傷力驗證拒絕」補這個缺口,方向合理,也已寫進〈不做〉並排了 REVISIT。

**4. 探針**

- 失敗的 Gradle 任務不會被判 UP-TO-DATE,也不會寫進快取。篩選字串是任務輸入,換成不存在的名字等於新輸入。所以快取命中或最新跳過不會讓探針把「不存在」判成成功。
- 會回成功的情況:(a) 專案腳本已把 `failOnNoMatchingTests` 設成 false;(b) 任務沒有任何測試類別而整個被跳過。Gradle 文件寫明「沒偵測到測試就整個跳過 Test 任務」(https://docs.gradle.org/current/userguide/java_testing.html)。(a) 這份設計已處理,探針不過就整批改判成分不出。(b) 需要該模組有測試檔才會被索引到,風險低。結論:探針沒有被我找到會給錯結論的路徑。

**5. 隔離樹與冷編譯成本**

我沒有取得變異工具控制組數與共用樹的公開紀錄。cargo-mutants 預設只跑被改套件,算是「只跑受影響」的同類控制。對「不設上限、不開快取」我沒找到會出事的公開反例。要補的話得查 PIT Gradle 外掛的增量分析與 CI 分片資料,這次沒查到,⚠ 交編排者。

**6. 〈不做〉清單**

沒有哪一項我找得到世界經驗說「不做會出事」。「不開快取」有依據:啟用後測試任務可能不實際執行。

方向:對 — Gradle 文件與 Android 文件都以 `:模組:任務` 指名模組(https://docs.gradle.org/current/userguide/multi_project_builds_intermediate.html 、https://developer.android.com/studio/test/command-line),cargo-mutants 也是一模組一份設定(https://mutants.rs/workspaces.html);官方「不算失敗」的開關要改建置腳本,不能靠一條命令,所以這張表仍是合理的。

## Finding

### F1
severity: minor
blocking: 否 — 來源對不上,但結論(逐模組指名)仍有 Gradle 與 Android 文件支持。
引句:「官方論壇的解法同樣是逐模組指名」
來源:https://discuss.gradle.org/t/multi-module-build-fails-with-tests-filter/25835 。該串的解法是 `failOnNoMatchingTests=false`,不是逐模組指名。〈依據來源〉第一列引的 `multi_project_builds_intermediate` 頁面也沒提 `--tests`。「廣播篩選會失敗」這句只能靠該論壇串與計劃自己的實測支持。措辭應改成「論壇串描述了現象,解法是關閉失敗開關」。

### F2
severity: minor
blocking: 否 — 〈依據來源〉缺一個已知替代方案的比較,不影響表的正確性。
引句:「這張表與衍生平台可以拿掉,回到一平台一指令」
來源:Lucene 的 `fail-on-no-tests.gradle`(https://apache.googlesource.com/lucene-solr/+/refs/heads/LUCENE-9670/gradle/testing/fail-on-no-tests.gradle),做法是在 init script 關掉失敗、結尾檢查至少跑到一個測試。RETIRE-IF 寫的「官方開關」其實已存在,只是在建置腳本層。建議把撤除條件改成能機械判斷的版本,並補一行說明這個替代方案為何不取:它會讓探針失效,而且要動使用者的建置。

### F3
severity: minor
blocking: 否 — 引的頁面不含這句話,但命名因風味而異是 Android 通則。
引句:「Android 是 test 加變體加 UnitTest、純 Kotlin 是 test、有風味的沒有 testDebugUnitTest」
來源:https://developer.android.com/studio/test/command-line 只寫了頂層 `test`、`模組:任務` 與 `test<變體>UnitTest`,沒寫風味與純 Kotlin 模組的命名。此句的實際依據是實驗專案實測,應在出處欄改指驗證紀錄。

### F4
severity: minor
blocking: 否 — 網址失效,內容在現行頁面成立。
引句:「Bazel 的套件同樣不含自己有建置檔的子資料夾」
來源:https://bazel.build/versions/7.0.0/concepts/build-ref 我取到 404。https://bazel.build/concepts/build-ref 明寫套件包含子資料夾,但排除自己含 BUILD 檔的那些,支持原句。出處網址需換成現行頁。

### F5
severity: minor
blocking: 否 — 措辭過強,不影響「撞名不跑」的決定。
引句:「變異測試工具同樣要求測試可定位(PIT 以類別全名指定)」
來源:https://pitest.org/quickstart/commandline/ 的 `targetTests` 吃 glob,範例全帶套件名;不是嚴格的類別全名。https://mutants.rs/workspaces.html 的 cargo-mutants 預設是整個套件的測試,不要求單支定位,所以「變異測試工具同樣要求」不是通則。應改成「PIT 的 targetTests 用帶套件的 glob 限定測試」。

最嚴重等級 minor,blocking 共 0 條。
