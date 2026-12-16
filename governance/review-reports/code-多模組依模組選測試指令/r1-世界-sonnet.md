severity: minor

## 八題逐題

**1. 建置檔檔名:對上一半,另一半是已知取捨。**
- `_GRADLE_BUILD_NAMES` 是 `_KT_BUILD_FILES` 篩出 `build.gradle*` 的結果,也就是 `build.gradle.kts` 和 `build.gradle`。這跟 Gradle 預設認的名字一致。
- Gradle 文件另有 `project(":project-a").buildFileName = "project-a.gradle.kts"`。用它換名的模組,工具認不出建置檔。
- `projectDir` 把模組指到別的資料夾:鍵寫實際資料夾,而那個資料夾裡仍有建置檔,所以不受影響。
- 認錯的後果分兩種:
  - 該模組自己列在表裡:鍵檢查會點名「沒有 Gradle 建置檔」,不會安靜。
  - 該模組沒列,但它的上層資料夾在表內:會安靜歸到上層模組。見 w1。
- 來源: https://docs.gradle.org/current/userguide/multi_project_builds.html
- 原文: "Using this descriptor, you can change the name, project directory, and build file of a project:"

**2. 各種模組位置:對得上,以工具實際行為為準。**
- 認模組只看「往上最近一層有建置檔的資料夾」。所以 KMP 的 `commonTest`、`jvmTest`、`androidUnitTest`,Android 的 `src/test`、`src/testDebug`,以及 `src/testFixtures`,都歸到所在模組。
- `buildSrc` 在檔案上就是一個有建置檔的資料夾,規則一致。Gradle 把 `buildSrc` 和 `build-logic` 都當成 included build 處理,見下方原文。計劃把它們歸為「表外」並要求判證不出,方向合理。
- 沒有建置檔的子專案不會有可編譯的測試,不影響。
- 來源: https://docs.gradle.org/current/userguide/composite_builds.html
- 原文: "`buildSrc` is *essentially* an included build that Gradle manages automatically;"

**3. `--tests '*{method}'`:對得上。**
- 萬用字元只做純文字比對,可以跨套件和類別。以 `*` 開頭的樣式不屬於「大寫開頭簡單類名」那一路,走的是全限定名比對,所以 `*{method}` 能比到任何 `Class.method`。
- 過濾完全沒比到時,`failOnNoMatchingTests` 預設是 true,Gradle 會失敗。所以「拿不存在的名字當探針、指令要失敗」成立。
- Android 變體任務 `testDebugUnitTest` 同樣收 `--tests`;Android 文件用的就是這個形式。
- `@DisplayName`、`@Nested`、`@ParameterizedTest` 下方法名過濾還準不準,Gradle 的 java_testing 頁完全沒提。這題沒有出處可引,標 ⚠ 交編排者。
- 來源: https://docs.gradle.org/current/javadoc/org/gradle/api/tasks/testing/TestFilter.html
- 原文: "Returns whether the task should fail if no matching tests where found. The default is true."
- 來源: https://docs.gradle.org/current/userguide/java_testing.html
- 原文: "Note that the wildcard '*' has no special understanding of the '.' package separator. It’s purely text based."
- 來源: https://developer.android.com/studio/test/command-line
- 原文: "./gradlew testVariantNameUnitTest --tests '*.sampleTestMethod'"

**4. 同名測試跨模組:⚠ 沒查到。**
- Gradle 自己的跨專案行為、Bazel、Nx、Turborepo、Develocity 的歧義處理,我沒有打開官方文件讀到原文,不當依據。
- 計劃那列只引了 Go 解析套件和 PEP 20,沒有 Gradle 或 Bazel 的歧義處理出處。

**5. 檔案系統:大部分對得上,有一個真實的比對鍵缺口(w2)。**
- Apple 的 APFS 參考文件確認 APFS 有「對正規化不敏感」這個旗標。
- 但計劃那列引的 eclecticlight 文章寫的是另一件事:APFS 本身不做正規化,是 macOS 的一層幫忙正規化。計劃自己也承認「列目錄回哪一種寫法沒有官方文件證實」。
- 程式用 NFC 加 casefold 比對。Unicode 官方的 canonical caseless matching 定義是先 NFD、再 casefold、再 NFD。
- git 的 `core.precomposeUnicode` 只在 macOS 版 git 作用,是把檔名轉回合成寫法,用於跨平台共用。隔離工作樹由 git 建立,資料夾名是 git 記的寫法,跟原目錄在 macOS 上可能不同。這一點沒有實測,標 ⚠。
- 來源: https://www.unicode.org/versions/Unicode16.0.0/core-spec/chapter-3/
- 原文: "A string X is a canonical caseless match for a string Y if and only if: NFD(toCasefold(NFD(X))) = NFD(toCasefold(NFD(Y)))"
- 來源: https://developer.apple.com/support/downloads/Apple-File-System-Reference.pdf
- 原文: "Filenames on this volume are normalization insensitive."
- 來源: https://git-scm.com/docs/git-config
- 原文: "When core.precomposeUnicode=true, Git reverts the unicode decomposition of filenames done by Mac OS."

**6. 隔離工作樹跑 Gradle:沒找到會讓結果出錯的行為。**
- 設定快取放在專案目錄的 `.gradle/configuration-cache`,每棵樹各自一份。
- 建置快取預設沒開。開了之後,不可搬移的輸入(路徑敏感度為 `ABSOLUTE`)不會被拿來重用。
- daemon 的相容條件只列 Java 版本、JVM 參數和 Gradle 版本,不含專案目錄;每次建置由 client 把專案目錄送給 daemon。我沒找到「記住舊路徑」的官方說法。
- 沒測到的一點:隔離工作樹只含已追蹤的檔案,Android 專案的 `local.properties`(`sdk.dir`)通常不進版控,工作樹裡會沒有。這是舊有行為,不是這份 diff 新增的,標 ⚠ 交編排者。
- 來源: https://docs.gradle.org/current/userguide/gradle_daemon.html
- 原文: "By default, the Gradle Client will look for compatible daemons or start a new one if none are available."
- 來源: https://docs.gradle.org/current/userguide/build_cache.html
- 原文: "By default, the build cache is not enabled."

**7. 文件教的寫法:對得上。**
- 「includeBuild 收進來的建置,指令寫成帶建置名的任務路徑」符合官方語法。
- 來源: https://docs.gradle.org/current/userguide/composite_builds.html
- 原文: "You can call a task in an included build using a fully qualified path, for example, `:included-build-name:project-name:taskName`:"

**8. 〈依據來源〉抽 6 列核對。**

| 列 | 結果 |
|---|---|
| `failOnNoMatchingTests` | 對得上。「預設是 true」與原文一致;「關掉之後全部沒找到也回成功」是推論,計劃自己已註明。 |
| 本機建置快取 | 對得上。「預設沒開」與「可重用任何位置先前建置的輸出」都有原文。 |
| 先認模組再查表(Bazel) | 對得上。原文:「A package includes all files in its directory, plus all subdirectories beneath it, except those which themselves contain a `BUILD` file.」 |
| 表的鍵用資料夾(Settings DSL) | 對得上一半。`projectDir` 可改有原文;`buildFileName` 該頁沒寫,實際在 multi_project_builds 頁。 |
| Unicode 寫法(eclecticlight) | 對不上一半。計劃寫「兩種寫法當同一個名字,存下的名字保留原樣」,文章講的是 macOS 有一層正規化、APFS 本身不正規化,沒講保留原樣。計劃已承認這一點,但行文仍像是文章給的出處。 |
| 任務名不自動拼(Android 文件) | 對得上。Android 文件只講變體任務的命名通則,未列各專案的任務名。 |

## Findings

### w1 自訂建置檔名的巢狀模組會安靜歸到上層表內模組
專案版型:
- `settings.gradle.kts` 裡有 `project(":core:money").buildFileName = "money.gradle.kts"`。
- 資料夾是 `core/build.gradle.kts` 加上 `core/money/money.gradle.kts`。
- 表裡只列 `core`,`core/money` 沒列。

我造了這個專案,載入 `scripts/lumos` 後,`core/money` 的測試 `addsUp` 解析成 `core` 的指令,沒有任何錯誤:
- 後果:實際跑 `:core:test --tests '*addsUp'`,因為 `core` 自己沒有那支測試而失敗。
- 在規格閘裡,這個紅會被當成「新行為還沒做」。
- 跟計劃寫的「認不到」不同:實際是被歸到別的模組,不是被點名。
- 只在表內模組的上層才會發生,且 Gradle 專案很少自訂建置檔名,所以 minor。

引句:「建置檔另外取名的模組認不到」
來源: https://docs.gradle.org/current/userguide/multi_project_builds.html
原文: "Example: `project(":project-a").buildFileName = "project-a.gradle.kts"`"(以 WebFetch 摘要為準,原頁示例為 `project(":project-a").buildFileName = "project-a.gradle.kts"`)
severity: minor
blocking: 否
依據: repro: 以 `python3.14` 用 `SourceFileLoader` 載入 `scripts/lumos`,對上述臨時專案呼叫 `_module_cmd_targets`
```
([('core', "./gradlew :core:test --tests '*{method}'", True)], None)
```

### w2 磁碟寫法比對用 NFC 加 casefold,比 Unicode 官方的 canonical caseless matching 弱
`_module_cmds_disk_issue` 用 `nfc(n).casefold() == nfc(seg).casefold()` 找磁碟上只差大小寫或 Unicode 寫法的資料夾。我實跑一組字串,用的是 `ẛ̣` 和 `ṩ`,碼位分別是 U+1E9B U+0323 和 U+1E69:
- 照官方公式 NFD(casefold(NFD(x))),兩者相等。
- 照程式的 NFC 加 casefold,兩者不相等:一邊變成 U+1E61 U+0323,另一邊是 U+1E69。
- 後果:這種名字在不分大小寫、又做正規化的檔案系統上,磁碟與鍵實際視為同名,工具卻回「磁碟上找不到同名的資料夾」,擋掉合法設定。這個錯有名字、不是安靜錯。
- 這組字在 APFS 實際是否視為同名,我沒有實測,標 ⚠。
- 實務上資料夾名幾乎不會出現這類字,所以 minor。

引句:「real = next((n for n in sorted(names) if nfc(n).casefold() == want), None)」
來源: https://www.unicode.org/versions/Unicode16.0.0/core-spec/chapter-3/
原文: "A string X is a canonical caseless match for a string Y if and only if: NFD(toCasefold(NFD(X))) = NFD(toCasefold(NFD(Y)))"
severity: minor
blocking: 否
依據: repro: `python3.14` 比較上述兩組字串的兩種比對鍵
```
canon caseless: True
nfc+casefold equal: False
['0x1e61', '0x323'] ['0x1e69']
```

共 2 條,blocking 0 條,max severity minor

臨時目錄已刪。
