severity: blocker

我讀完整份 spec,並對照 `scripts/lumos` 與本機 Gradle 8.13 實跑。引用的筆記連結沒逐一核對目標是否存在。

## Finding 1
severity: blocker
blocking: 是。實作者照做會讓同組第二支以後的測試、以及合併快篩交回的逐支重跑,全被誤判成「編譯已是最新」。

- spec 段落:〈做法〉第二層與「接上逐支流程」「接上合併快篩」,〈驗收條款〉S5、S6。
- 引句:「輸出任何一行(去掉行尾空白)完全等於 `> Task <模組路徑>:compile<變體><語言> UP-TO-DATE`」
- 問題:spec 把「Gradle 說正式碼編譯 UP-TO-DATE」直接當成沿用舊編譯的證據。同一個壞法在同一棵工作樹上會被連續跑多次,而且每次寫入的內容完全一樣。第二次之後 UP-TO-DATE 是合法的。
- 具體輸入一:同一個壞法 M 綁了 T1、T2 兩支測試。
  - 第 1 次:寫入 M,跑 T1(Gradle 重編),還原。
  - 第 2 次:再寫入 M,跑 T2。Gradle 上一次執行的輸入就是 M,所以 `compileKotlin UP-TO-DATE`。這次跑的是壞版 class,結果是真的,卻被標 `_build_stale`、weak。
  - 影響:一個壞法綁兩支以上測試時,第二支起全被標弱證據。存活變「跑不出結果」,殺掉變非決定性。
- 具體輸入二:合併快篩。
  - 快篩套 M 並編譯,再還原(還原不跑建置),然後交回逐支。
  - 逐支第一次又寫入 M,輸入等於 Gradle 最後一次執行的輸入,所以 UP-TO-DATE。
  - 結果:S6 規定交回逐支重跑,但重跑必然再被判「編譯已是最新」。「重跑多半得到真結果」(〈依據來源〉)是錯的。
- 查證:
  - 我在臨時目錄實跑 Gradle 8.13(`GRADLE_OPTS=-Dorg.gradle.vfs.watch=false`),用最小 Java 專案依序跑:原版、壞版、還原成原版後再寫同一個壞版。
  - 輸出依序是 `> Task :compileJava`、`> Task :compileJava`、`> Task :compileJava UP-TO-DATE`。最後一次就是第二次寫同一壞法。
  - 最後再還原成原版跑一次,又重編。
  - file: `scripts/lumos:30890`(`_kill_wait_new_second` 後接 `_kill_src_write`、`_kill_run`、`_kill_revert`)顯示每條配方都是寫、跑、還原。還原後沒有任何建置。
  - spec 沒有區分「上一次建置的輸入就是這個壞版」和「真的沒察覺改檔」。
  - spec 的 2026-12-11 證據是誤判那次 0.7 秒就成功,但判準只看任務狀態字,沒排除這個合法情況。

## Finding 2
severity: major
blocking: 是。多變體專案會被誤判成沿用舊編譯,誤判後會使判定降級。

- spec 段落:〈做法〉第二層語言與變體規則。
- 引句:「而且變體只由英數組成、不含 `Test`(排除 `compileTestKotlin`、`compileDebugUnitTestKotlin`、`compileDebugAndroidTestKotlin`、`compileTestFixturesKotlin`)→ True」
- 問題:判斷是「任一變體」的編譯任務 UP-TO-DATE 就回真。
- 具體輸入:Android 有 debug 與 release,壞法在 `src/debug/kotlin` 或某個 flavor 專屬目錄。指令同時編 `testDebugUnitTest` 與 `testReleaseUnitTest` 時,`compileReleaseKotlin UP-TO-DATE` 是合法的,因為 release 根本不含被改檔,但 `compileDebugKotlin` 其實重編了。spec 的做法會回真。
- 該對應的是被改檔所屬的 source set 對應的那個變體任務,但 spec 沒有做這個對應。
- 查證:`_gradle_module_candidate`(`scripts/lumos:89466`)只回模組路徑,不回 source set 或變體。

## Finding 3
severity: minor
blocking: 否。這些情形只是漏掉保護,第二層回假,結果不會更糟。

- spec 段落:〈做法〉第二層「已知看不到的情形」,以及 S4。
- 問題:
  - Kotlin Multiplatform 的任務名(`compileKotlinJvm`、`compileDebugKotlinAndroid`)不以 `Kotlin` 結尾或結尾是平台名,正則比不到,回假。
  - `.KT`、`.kts` 大寫副檔名與 Groovy 都落入「其餘副檔名整個回 False」。
  - `--console=rich` 的 ANSI 色碼、或 `-q`、`--quiet`,會讓「完全等於」比對失敗。
- 現況:spec 只列了 `-q` 與 `projectDir`,漏列 KMP 任務名、大小寫副檔名、ANSI。
- 查證:判斷式是整行相等,沒有去 ANSI。

## Finding 4
severity: minor
blocking: 否。命中的是上限被截的大輸出,結果是回假,不會誤殺。

- spec 段落:〈做法〉第二層。
- 問題:spec 只提第二層從 `tail` 找整行相等,沒處理 `_kill_cap` 的 256KB 頭尾截斷。
  - 輸出超過 256KB 時,中段被砍。
  - `compile…UP-TO-DATE` 那行在編譯警告或 `-i` 輸出很大時可能落在被砍掉的中段,判讀回假。
  - 已知看不到的情形清單沒列這項。
- 查證:file: `scripts/lumos:30190`(`_kill_cap`,`_KILL_OUT_CAP = 256 * 1024`)。
- ⚠ spec 的判讀函式拿到的 `tail` 是否是截斷後的字串,沒寫明。

## Finding 5
severity: minor
blocking: 否。這是文字層的漏洞,第二層會兜底。

- spec 段落:〈做法〉第一層。
- 引句:「測試指令自己帶 `--watch-fs` 時以指令為準(Gradle 的命令列旗標優先),由第二層兜底。」
- 問題:指令若帶 `-Dorg.gradle.vfs.watch=true`,同樣會壓過 `GRADLE_OPTS`,spec 沒提。第二層依賴 Finding 1 那個過寬的判準,所以兜底本身有問題。
- 查證:file: `scripts/lumos:89420`(`_gradle_task_list`)只處理 `-p` 與任務名,不看 `-D`。
- 其他我實測過的路徑:`--project-dir=sub` 解析成 `sub`,`-p ../x` 解析成 `../x`。`-psub`(黏著寫法)被當成沒有 `-p`(根 = `run_dir`),這會讓模組路徑算錯,但 Gradle 本身接受這種寫法。這個差異 spec 沒寫。

## 逐節與固定席
- 〈名詞〉〈問題與最小解〉〈依據來源〉〈不做〉〈回退〉:已讀。依據來源第 4 列把「合法 UP-TO-DATE」排除了 FROM-CACHE,但漏了「上一次執行的輸入就是壞版」這一種(見 Finding 1)。
- 實務隱患:唯一寫的是關監看的效能。
  - 風險類「誤判降級」:會誤降,見 Finding 1。
  - 風險類「環境變數傳給非 Gradle 指令」:無。`GRADLE_OPTS` 它們不讀。
  - 風險類「`GRADLE_OPTS` 是空字串、含引號或已有同一個屬性」:spec 的拼接規則已覆蓋空字串與重複屬性(JVM 後者為準)。
  - 引號:原值若帶未成對引號,後面附加的屬性會被 gradlew 當字串吞掉。spec 沒提,影響小。
- 固定席,`Systems/guard-kill`:
  - INVARIANT 一(rc 優先序):不影響。spec 只改 weak 與 verdict 附註,不動 rc 規則。
  - INVARIANT 二(`--json` 純度):不影響,但前提是把 `_build_stale` 加進濾除清單,spec 有寫。
  - 但 Finding 1 會讓弱證據判定大量誤觸發,間接影響帳上存活數字的可信度。

最嚴重 severity:blocker;blocking 共 2 條(Finding 1、Finding 2)。
