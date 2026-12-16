severity: minor

## 〈世界對照〉

**1. Gradle 跑單支測試**
- 查詢詞:`Gradle test filtering --tests no tests found matching filter`、`java_testing`、Android 命令列測試頁。
- 官方做法:
  - `--tests` 作用在單一 `Test` 任務,找不到符合的測試預設失敗。`failOnNoMatchingTests` 預設為 true,自 Gradle 2.6 起提供。
  - 從根目錄廣播 `--tests` 時,沒有那支測試的子專案會失敗,論壇串 https://discuss.gradle.org/t/multi-module-build-fails-with-tests-filter/25835 就是這個問題。
  - `test` 是 Android 模組上的聚合任務(跑所有變體)。單支過濾要用 `test<Variant>UnitTest --tests`,見 https://developer.android.com/studio/test/command-line。
  - 純 Kotlin/JVM 模組的 `test` 本身就是 `Test` 任務。
- 這批的做法:
  - 只呼叫測試所在模組的任務。
  - 不開 `failOnNoMatchingTests(false)`,理由是打錯測試名也會變綠。
  - 擋 Android 模組上的 `:x:test` 形狀。
- 結論:一樣,而且與官方一致。〈PRIOR-ART〉⑤ 與 `核心對照表` 對這件事的描述都對得上,沒有風險。

**2. Gradle 增量建置與共用工作樹**
- 查詢詞:`Gradle up-to-date checks inputs content hash not timestamp`、`Kotlin Gradle incremental compilation stale output after revert`。
- 官方做法(https://docs.gradle.org/current/userguide/incremental_build.html):
  - 指紋由「輸入路徑加內容雜湊」組成。
  - 檔案的 `lastModified` 與 `size` 沒變時,沿用上次的指紋,不重算雜湊。
  - 原文是「Gradle does not detect changes when the stats of a file did not change」。
- 建置快取的鍵由任務輸入算出(https://docs.gradle.org/current/userguide/build_cache_concepts.html),所以改壞的原始碼不會命中原檔的產物。
- 這批的做法:
  - 沿用 mtime+size 指紋規則,並用 `_kill_wait_new_second` 和 `_kill_after_write` 錯開修改時間。
  - 換組前用 `_dirty_non_bookkeeping` 驗有版控的檔乾淨。
  - 不開 `--build-cache`。
- 結論:這條安全論證站得住,而且程式有對應機制。我沒查到官方文件或已知議題說「還原後吃到舊產物」,但「查不到」不等於「沒有」。
- 風險見 sj1:論證只涵蓋 Gradle 自己的 up-to-date 判斷,沒提 Kotlin 編譯器自己的增量快取。

**3. 變異測試工具**
- 查詢詞:`cargo-mutants workspaces`、`mutants.rs in-place`、`StrykerJS incremental`、`gradle-pitest-plugin multi-module`。
- cargo-mutants(https://mutants.rs/workspaces.html):預設每個壞法只跑被改套件的測試,要全工作區得加 `--test-workspace=true`。
- cargo-mutants 原地模式(https://mutants.rs/in-place.html):
  - 被中斷或 panic 時可能還原不了。
  - 建議用可丟棄的工作目錄。
- StrykerJS 增量(https://stryker-mutator.io/docs/stryker-js/incremental/):
  - 被殺掉的壞法在「那支殺掉它的測試仍存在且沒改」時才重用。
  - 不偵測環境變數、依賴更新和非測試檔的變動。
  - 被中斷時會把部分結果寫進增量檔,下次接著跑。
- PIT Gradle 外掛(https://github.com/szpak/gradle-pitest-plugin/blob/master/README.md):每個子專案各自套用;測試放在別的子專案時要明寫 `mainSourceSets` 和 `additionalMutableCodePaths`。
- 這批的做法:
  - 一組一條指令,照測試所在的模組分組,這與上述各工具一致。
  - 「殺掉列的模組不在清單就重跑」對應 Stryker 的「殺掉它的測試已變或已移除就作廢」,方向相同。
  - 不保留半份結果,與 StrykerJS 不同。計劃在〈不做〉明說,並用 `cross_left` 點名沒跑完的行來補。
  - 只比指令字串、不比環境,與 StrykerJS 列出的限制同類。文件已誠實承認。
- 結論:沒發現文件寫明會漏或誤判而這批沒提到的地方。

**4. git worktree 重複使用**
- 查詢詞:`git worktree remove untracked files`、`git worktree add`。
- https://git-scm.com/docs/git-worktree 說:
  - `remove` 只能移除乾淨的工作樹(沒有未追蹤檔)。
  - 否則要 `--force`。
- 這批的做法:
  - 收樹時用 `worktree remove --force`,與此一致。
  - 驗乾淨時預設 `untracked=False`,不看未追蹤的建置產物。
- 這是刻意的,因為產物本來就會留下,風險已在文件〈實務隱患〉列出。

**總判**
方向:對 — 分組與換指令的方向和 cargo-mutants、PIT、Stryker 一致,共用樹的安全論證有 Gradle 官方指紋規則與程式機制(https://docs.gradle.org/current/userguide/incremental_build.html、https://mutants.rs/in-place.html)撐住,只缺一條 Kotlin 增量快取的說明(sj1)。

## 文件對程式(抽查 7 句,全部對得上)
- 「同一個平台的各組共用一棵」:`file: scripts/lumos:31658-31690`,`_KillTrees.use` 在平台已有樹、起點相同、乾淨時沿用。
- 「沿用前驗乾淨、查不到就另開」:`file: scripts/lumos:31665`。
- 「--keep-worktree 每個平台一棵」:`file: scripts/lumos:33039-33049` 的說明與共用樹寫法相符。
- 「殺掉列帶 killing_module 而模組不在清單就重跑」:`file: scripts/lumos:96733-96734`。
- 「被截斷時前幾組的列隨程序丟掉、點名這些行」:`file: scripts/lumos:99572-99578`。
- 「錯開修改時間機制」:`file: scripts/lumos:33282-33300`。
- 「表有錯整次擋下、結束碼 2」:我只確認 `module_cmds_error` 的處理存在(`file: scripts/lumos:7243`),沒有逐行追到結束碼 2,這句算抽查不完整。
- README 中英兩份講的是同一件事:`module_cmds` 表、選擇點與 situation-rule 照模組換指令、同名跨模組不替你挑、表錯時整次擋下、`--only` 與 `--max-seconds`、檔案監看已關。

## Findings

### sj1
severity: minor
blocking: 否
依據: rule:https://kotlinlang.org/docs/gradle-compilation-and-caches.html
引句:「每組新開一棵樹就沒有上一次建置可沿用,同一棵樹連著用才省得到」
說明:
- 共用樹的安全依據只引了 Gradle 的 up-to-date 與建置快取三句官方話。
- Android/Kotlin 還有 Kotlin Gradle 外掛自己的增量編譯快取,放在樹裡未追蹤的 `build/` 底下。
- `_dirty_non_bookkeeping` 預設不看未追蹤檔,所以沒有機制驗這份快取。
- JetBrains 的說明是增量編譯的問題常在好幾輪之後才浮現。「壞法還原後吃到舊產物」若發生,在這裡會表現成殺掉或存活判錯,而且延後暴露。
- 我查不到公開議題證明「改壞又還原」會出錯。這是文件論證的缺口,不是已證實的錯誤。
- 建議在〈實務隱患〉補一句:Kotlin 增量編譯快取也在共用樹裡沒驗,並給回頭條件。例如對照基準:共用樹與全新樹對同一批壞法判定不同時就回頭。

共 1 條,blocking 0 條,max severity minor。
