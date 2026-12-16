severity: minor

## 世界對照

**A. 增量變異測試遇到「殺掉它的測試不見了」**

世界上怎麼做:
- StrykerJS 的增量文件寫:殺掉的變異體要「the culprit test still exists, and it didn't change」才沿用。文件沒有明講失效怎麼處理,但這個沿用條件推得出:殺掉它的測試被移除或改了就重跑。
- 同一頁也承認限制:「Any other changes to your environment are not detected, such as updates to other files, updated (dev) dependencies」。
- swift-mutation-testing 的討論串寫得最直白:「Removed test files invalidate `.killed` entries whose killer was in the deleted file」,改了則「invalidate both `.killed` and `.survived` entries」。
- PIT 的增量分析:殺掉它的類別與殺掉它的測試都沒變,才假設仍是殺掉。測試改了只是「優先重跑」,不是直接沿用。「測試被移除」這個情形文件沒講。PIT 也寫這些捷徑「introduce a degree of potential error into the analysis」,並說相依套件變動影響不大的假設「unproven」。
- Stryker.NET 的 baseline 頁:「Any changed source code or unit test results in a reset of the mutants affected by the change」。頁面標示實驗性,寫「Results can contain false positives and false negatives」。
- cargo-mutants 沒有跨次沿用機制,我沒查到它對這題的說法。

我們怎麼做:
- 殺掉它的測試仍是這一行現在的守衛測試,而模組已不在清單裡時,重跑。
- 殺掉它的測試已不在現在的守衛測試裡時(例如只被已完成的計劃綁著),照舊當已處置。

差在哪:
- 我查到的工具都是「殺掉它的測試不見或改了就重跑」。我們在「它不在守衛集合」這一格選了相反的「照舊認」。
- 沒有任何工具明講「這樣會留下過期的殺掉結果」。最接近的是 PIT 與 StrykerJS 對自己捷徑的誤差免責。
- 有道理的部分:世界上「測試被移除」是測試真的消失,重跑用剩下的測試判。我們這格是測試仍在 repo、只是不再被進行中計劃綁著。重跑只會用現在的守衛測試判,那支測試不會再跑,原本「殺掉」的事實反而被覆蓋掉。站得住,但這是我們自己的語意,不是世界通行做法。
- 缺口:計劃〈依據來源〉那列仍拿 discussion/59 當旁證。那段話講的是「檔被移除就作廢」,方向與新例外相反,列裡沒說明分歧。

**B. 共用工作樹與 Kotlin 增量編譯快取**

世界上怎麼做:
- Kotlin 文件頁只說:增量編譯預設開;JVM 靠 classpath snapshot 判斷何時重編;關閉用 `kotlin.incremental=false`,而且「The parameter should be added to each subsequent build」。
- 頁面承認:「Sometimes problems with incremental compilation become visible several rounds after the failure occurs」。
- 頁面沒有講快取放哪、有沒有版控,也沒有講檔案改了又改回的行為。
- Gradle incremental_build 頁:指紋含路徑與內容雜湊;「If the stats of a file (i.e. `lastModified` and `size`) did not change, Gradle will reuse the file's fingerprint」;「Gradle does not detect changes when the stats of a file did not change」。頁面沒提 Kotlin。
- cargo-mutants in-place 頁:原地改壞再還原,中斷或 panic 時可能還原失敗,建議用可丟棄的 checkout。
- 我搜了「還原後產物過期」的官方議題,沒找到對應案例。找到的 KT-34862、KT-55482、KT-75416 只有搜尋摘要,我沒開頁,也看不出症狀。

我們怎麼做:不為 Kotlin 快取驗乾淨,補一句說明加一行回頭條件。

差在哪:
- 「沒查到公開案例」與我的搜尋結果一致。
- 增量編譯是拿輸入跟上次建置的快照比,檔案改壞又改回,對它來說各是一次變動。這個風險低,承認缺口加回頭條件合理。
- 回頭條件裡的「關掉增量編譯」要在每次建置都帶旗標,文件沒寫這一點。

**C. 暫存專案根在 macOS 是符號連結**

世界上怎麼做:
- macOS 的 `/var` 是 `/private/var` 的符號連結,所以 `/var/folders/...` 下的暫存路徑,被 realpath 式的呼叫解成 `/private/var/...`,測試比對才會假紅。
- 通行修法是先把預期路徑解成真實路徑再比。Dart `path` 套件、shac 都這樣修,Python pyfakefs 的測試兩邊都用 `os.path.realpath`。
- Python 官方文件:`os.path.realpath` 回傳「canonical path... eliminating any symbolic links encountered in the path」。
- 這三個專案的說法只看到搜尋摘要,沒開頁。Python 文件那頁我親自開到了。

我們怎麼做:建好專案根之後立刻取真實路徑。

差在哪:同形,沒有分歧。

## 文件對來源

逐句判斷:
1. 〈依據來源〉新列「Gradle 自己判要不要重做任務看的是輸入的內容指紋(incremental_build 頁)」。來源真的這樣說,只是略去「修改時間與大小沒變就沿用舊指紋」。同一列後半與既有列的「錯開修改時間」機制已涵蓋。
2. 〈依據來源〉新列「Kotlin Gradle 外掛另有自己的增量編譯快取,放在模組的建置資料夾裡(gradle-compilation-and-caches 頁)」。「外掛有自己的增量編譯快取」來源有說。「放在建置資料夾裡」我親自開頁,頁面沒講,是作者的推論卻掛成該頁的轉述。見 sj1。
3. 同一列「它是沒有版控的檔」。該頁沒講,是作者的推論。
4. 同一列與〈實務隱患〉「沒查到『改壞又還原』會出錯的公開案例」。這是作者自己的查證結論,寫法正確,與我的搜尋一致。
5. Systems/guard-kill「Kotlin Gradle 外掛自己的增量編譯快取也在樹的建置資料夾裡、沒有版控」。同第 2、3 點,來源沒講,但這裡沒掛來源,屬作者的陳述。
6. 〈依據來源〉那列的旁證「快取的殺掉結果綁在殺掉它的那支測試檔上,那支檔改了或移除了,只作廢受影響的那幾筆」。對 discussion/59 轉述忠實。但新例外與它方向相反,見 sj2。
7. 〈依據來源〉其餘既有列沒被修補改動,我沒有重審。

### sj1
severity: minor
blocking: 否
依據: rule:https://kotlinlang.org/docs/gradle-compilation-and-caches.html
引句:「Kotlin Gradle 外掛另有自己的增量編譯快取,放在模組的建置資料夾裡(gradle-compilation-and-caches 頁)」

我開了這一頁,它只講增量編譯預設開、JVM 靠 classpath snapshot、關閉用 `kotlin.incremental=false`(「The parameter should be added to each subsequent build」)。頁面沒有講快取的位置,也沒有講有沒有版控,更沒有講改了又改回的行為。

「放在模組的建置資料夾」與「沒有版控」是作者的推論(實務上多半成立),卻寫成該頁的轉述。

建議:把括號裡的出處縮成只掛「外掛有自己的增量編譯、可用 `kotlin.incremental=false` 關」。位置與版控那兩句標成作者推論。回頭條件的「關掉增量編譯」補一句「每次建置都要帶旗標」。

來源:https://kotlinlang.org/docs/gradle-compilation-and-caches.html 。我在那一頁看到:「Sometimes problems with incremental compilation become visible several rounds after the failure occurs.」

### sj2
severity: minor
blocking: 否
依據: rule:https://github.com/ericodx/swift-mutation-testing/discussions/59
引句:「重跑只會用現在的守衛測試判,那支測試不會再跑,原本的已處置就丟了」

世界上的增量工具遇到殺掉它的測試被移除或改了,是重跑。我查到的工具都沒有明講「沿用過期殺掉結果」的後果,所以我們的選擇站得住,而且理由(不讓已成立的殺掉事實被較弱的現行守衛集合覆蓋)有自己的道理。

問題在文件:〈依據來源〉那列仍把 discussion/59 的「那支檔改了或移除了,只作廢」當旁證,新例外卻走相反方向,列裡沒有講這是有意分歧。

來源:
- https://github.com/ericodx/swift-mutation-testing/discussions/59 :「Removed test files invalidate `.killed` entries whose killer was in the deleted file」。
- https://stryker-mutator.io/docs/stryker-js/incremental/ :a killed mutant is reused when 「the culprit test still exists, and it didn't change」。

建議:在那一列補一句「新增的例外(殺掉它的測試仍在 repo 但不在守衛集合)與這類工具的做法相反,理由是……」。回頭條件沿用〈回退〉那句手動重驗即可。

方向:對 — A、B、C 的核心做法都有外部佐證:A 的「殺掉它的測試仍守著才重跑」與增量工具的沿用條件同形(https://stryker-mutator.io/docs/stryker-js/incremental/ 、https://pitest.org/quickstart/incremental_analysis/);B 的「沒查到公開案例、先承認缺口加回頭條件」與 Kotlin 與 Gradle 文件相符(https://kotlinlang.org/docs/gradle-compilation-and-caches.html 、https://docs.gradle.org/current/userguide/incremental_build.html);C 的取真實路徑是通行修法(https://docs.python.org/3/library/os.path.html)。需要改的只是兩處文件轉述(sj1、sj2)。
