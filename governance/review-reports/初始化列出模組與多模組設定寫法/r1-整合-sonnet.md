severity: major

**固定席:** 附的固定席只有 `Systems/lumos-cli-lifecycle` 的 ★INVARIANT★「re-inject 只覆蓋 sentinel 之間 body」(綁 `t_reinject_preserves_outside`)。這份設計只改 `lumos init` 產設定骨架與健檢新段,不碰 CLAUDE.md 的 re-inject 與 sentinel,所以不影響。另一處風險:`lumos init` 只在沒有 `.lumos/config.json` 時才寫骨架(`scripts/lumos:44796`),既有專案不會被改寫。

**已讀各節:** 名詞、為什麼、現況、範圍、〈做法〉四小節、不做、驗收條款、預期值表、依據來源、回退、實務隱患,每節都對過程式碼或筆記。審查期間沒有改 repo 任何檔,也沒設 LUMOS_SKIP_ 環境變數。

**無 finding 的節:**
- 名詞(程式碼部分):已讀,無 finding。`_gradle_has_settings`、`_gradle_has_build`、`load_platforms` 回傳的四格、`_situation_rule_android_cmd_problem` 只有選擇點與人裁兩個呼叫端(`scripts/lumos:95050`、`:102443`),都對得上。
- 現況、依據來源(repo 內各列)、需求原話:已讀,無 finding。總路線第六批原話與根因七的引文逐字對得上(`docs/lumos-toolchain-knowledge/Projects/Android多模組支援總路線_計劃.md:80,103`)。實驗專案的四個模組資料夾與 `legacy-pay` 的 `projectDir` 也對得上。

---

1. 平台根只認「正好一個建置根」,但建置根的計法會把巢狀的獨立建置也算進去。
severity: major
blocking: 是,照字面實作,最常見的子資料夾 Android 版型會落回舊行為而且訊息誤導。
引句:「否則 `scan["roots"]` 正好一個 → 那一個。」
- 〈列模組〉規則 2 把每個有設定檔的資料夾都列為建置根,預期值表 S1 第二列也證實 `build-logic` 另算一個建置根。
- 專案放在 `android/` 而且有 `android/build-logic/settings.gradle.kts` 時,`roots` 是兩個,`_init_gradle_root` 判成「兩個以上」。結果平台根仍是 `"."`,還印「往下找到 2 個 Gradle 專案……工具不挑」。
- 實際上只有一個頂層專案,另一個是被它 `includeBuild` 的建置邏輯。
- 預期值表 S3 沒有「頂層一個加底下巢狀」這一列。建議用「不在別的建置根底下的建置根」來數,並補一列 S3。
- file: `docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md:15` 此篇寫明 build-logic 的模組歸最近的建置根,頂層與巢狀本來就分得開。

2. 健檢遇到「模組指令表寫錯」時會印綠勾,而這是最常見的寫錯法。
severity: major
blocking: 是,照字面實作,這段會對自己要抓的錯誤報平安。
引句:「表載入有錯(平台資料帶 `module_cmds_error`)時不看表的值(載入時已經印過錯在哪)。」
- 這個前提只在「載入時真的印到標準錯誤」成立。`_module_cmds_warn_once` 在標準錯誤被收起來時不記也可能被收掉(`scripts/lumos:7222`)。
- 健檢目前沒有任何一段讀 `module_cmds_error`;用到它的只有各道閘(`scripts/lumos:35035`、`:91697`、`:94986`、`:98419`)。
- 預期值表 S5 的「鍵寫錯」那列要求不印 a、也不印 c,所以輸出是綠勾「Android 測試設定沒有看到常見的漏寫」。
- `scripts/lumos:7287` 的註解明說,把 Gradle 模組路徑(`:core:money`)當鍵是最容易寫錯的情形。
- 建議改成有 `module_cmds_error` 就印一行,內容用那句錯誤訊息。

3. 〈同步清單〉要改 `_ANDROID_SKELETON_NOTE`,卻又多處宣稱 Android 骨架「跟改之前相同」。
severity: major
blocking: 是,條款與預期值彼此衝突,字面實作一定違反其中一邊。
引句:「不加鍵、不印那一行,骨架跟現在相同。」
- `_ANDROID_SKELETON_NOTE`(`scripts/lumos:44700`,於 `:44859` 併進 `_請先確認`)只要判成 Android 就會接上,不分單模組或多模組。補一句「多個模組都有測試時另寫 module_cmds」之後,所有 Android 骨架的 `_請先確認` 都變長。
- 因此預期值表 S2 第二列(「其餘跟改之前相同」)、S3 第一列(「跟改之前相同」)、S7、S8,以及〈回退〉的退版條件「repo 根就是 Gradle 專案的骨架跟改之前不同」,字面上都不成立。退版條件會在新版第一天就觸發。
- 單模組專案也會被叫去「另寫 module_cmds」,跟〈骨架〉末點的意圖相反。
- 要嘛不改 `_ANDROID_SKELETON_NOTE`,把這句只放在多模組分支;要嘛把「相同」改成「只差這一句」。
- file: `scripts/test_lumos.py:149915` 既有 `t_init_android_run_cmd` 只比對子字串,所以這個衝突不會被它抓到。

4. 骨架說明與健檢 a 沒講「搬完表之後頂層 `run_cmd` 要改成什麼」,導致這一段永遠唸。
severity: major
blocking: 是,照字面做會把使用者導回原本要解的單模組問題,或讓提醒清不掉。
引句:「平台 <平台> 的 run_cmd 還留著 YOUR_MODULE 佔位:換成測試所在模組的 Gradle 路徑(設定鍵 <鍵>)」
- 有表就必須有 `run_cmd`(`scripts/lumos:7180` 的檢查)。骨架的 `run_cmd` 帶佔位字,表搬好之後它是「沒列到的模組」的預設指令。
- 骨架說明只教使用者把表的值換掉,沒講這條預設指令該怎麼處理。
- 健檢 a 則叫人把它「換成測試所在模組的 Gradle 路徑」,也就是又綁回一個模組。
- 預期值表 S10 第三列寫「填好 `run_cmd`」,沒說填什麼。
- 計劃要補明確寫法:預設指令用不帶模組的任務,或明說「想留佔位就不得」。同時為「有表時 `run_cmd` 的佔位」定出健檢 a 的行為。
- file: `skills/lumos-project-notes/reference.md:591` 此處 `run_cmd` 缺 `{method}` 時退版會假綠,說明預設指令有這個風險。

5. 〈同步清單〉漏掉規則檢查範本的單一來源 `Systems/linter精選目錄`。
severity: major
blocking: 是,漏掉會讓手冊的多模組寫法與正本的單模組範本互相矛盾。
引句:「各模組的報告怎麼併成一份(官方的合併任務)、基準檔兩種放法(每模組一份、根層共用一份)與各自的取捨」
- detekt 與 Android Lint 的標準接法範本正本在 `Systems/linter精選目錄`,範本是單模組的:`baseline = file("config/detekt/baseline.xml")`、單一 `detekt<變體>` 任務。
- 程式的指路也指向它(`scripts/lumos:44283`、`:4654`、`:50834`),`kotlin-idioms` 也寫「寫法照 linter 目錄」。計劃只改 `kotlin-idioms` 與 `07-安裝維運`,並沒有改這篇。
- 同步清單沒列這一篇,實作後會出現兩份互相矛盾的寫法。
- file: `docs/lumos-toolchain-knowledge/Systems/linter精選目錄.md:159` 單一基準檔寫法。
- file: `docs/lumos-toolchain-knowledge/Systems/linter精選目錄.md:171-172` 單一 `detektBaseline<變體>` 與 `detekt<變體>` 步驟。
- file: `skills/kotlin-idioms/SKILL.md:228-231` 這幾行把接法指到 linter 目錄。

6. 「逐道完整跑一次」的列沒定義設定,Gradle 專案放子資料夾時座標系也沒講。
severity: minor
blocking: 否,是驗證步驟的精度問題,不影響程式行為。
引句:「在填好設定的複本上開一條分支,同時改 `core/money` 與 `feature/checkout/impl` 各一支正式碼與測試,接上本機的空白遠端、裝好推送前的掛鉤,照流程推送」
- 實驗專案複本沒有 `.lumos/`,也沒有 `macrobench.json`。「不是因為設定而整道跳過」要成立,得先寫 e2e 的 `app_dirs`/`non_app_dirs`、規則檢查宣告、選擇點設定。計劃只寫「填好設定」。
- 沒寫 `app_dirs` 時,改 `core/money` 與 `feature/checkout/impl` 會被實機驗收的「模組沒涵蓋」那一擋攔下(`scripts/lumos:59828`),不會得到「各道都有結論」。
- 〈同步清單〉與骨架說明都沒提:`module_cmds` 的鍵相對平台根,而 `app_dirs`、`results_dirs`、`choice.skip_dirs` 從 git 根寫起。平台根指到 `android` 後兩套座標會差一層。
- 整專案命令在 `_isolated_worktree` 裡跑(`scripts/lumos:55789`)。實驗專案的 `local.properties` 在 `.gitignore` 裡,抽出的暫存樹沒有它。Android 模組可能死在找不到 SDK,不是「下載不到外掛」。
- file: `docs/lumos-toolchain-knowledge/Systems/android-e2e-acceptance.md:123` 子資料夾版型下 `app_dirs` 從 git 根寫起。
- file: `~/harness/lumos-android-lab-multimodule/.gitignore` 內容含 `local.properties`。

7. 〈健檢〉c 的條件把一個回傳「函式」的東西寫成「說是 Android」的布林。
severity: minor
blocking: 否,字面理解有歧義,測試會抓到。
引句:「`_init_android_probe(平台根)` 說是 Android、而且」
- 現有 `_init_android_probe(root)` 回的是一個不帶參數的函式,要再呼叫一次才得到布林(`scripts/lumos:44784-44793`)。
- 照字面把它放進 `if`,函式物件永遠為真,純 JVM 專案也會印 c,跟預期值表 S5 的「純 JVM 沒有 c」那列衝突。
- 同樣的寫法也出現在〈現況〉。

8. 〈健檢〉新段的段號與位置沒定。
severity: minor
blocking: 否,只影響實作者與位置紀律。
引句:「新的一段(段號用實作當下下一個空號),」
- 目前 S13 與 S23 都沒人用,「下一個空號」有兩種讀法。
- 程式碼註解寫明軟段的位置紀律:`t_doctor_soft_sections_truncate_by_default` 切的是 `[S]` 到 `[E1]` 的窗口(`scripts/test_lumos.py:11479`、`scripts/lumos:3868`)。計劃沒說新段放哪。
- 預設軟段最多印 3 條(`scripts/lumos:2503-2510`),有 kotlin 與 java 兩個平台時 a、b、c 會被截掉。

9. 骨架列出的資料夾,有些搬進表之後會被載入檢查拒絕,有些根本不會被列。
severity: minor
blocking: 否,罕見的資料夾名才會碰到。
引句:「值是一個字典,鍵是各個模組資料夾(相對平台根,照字串排序),值一律是 `_ANDROID_SKELETON_RUN_CMD`。」
- 表的鍵過 `_e2e_relpath_err`,名字含 `*`、`?`、`[` 會被拒,而且一個鍵不合就讓整張表記成 `module_cmds_error`(`scripts/lumos:58077`、`:7180`)。計劃的掃描不做這項過濾。
- 反向:掃描不進 `_stack_scan_skip` 認的名字(`vendor`、`dist`、`target`、`governance`、`-knowledge` 結尾)。`Systems/gradle模組認法` 的認法不跳過這些名字,所以這幾個資料夾即使是真模組,骨架也會漏掉。
- 〈依據來源〉第二列宣稱「模組=直接放著建置檔的資料夾,工具既有的認法」,跟這兩處不一致。
- file: `scripts/lumos:44531` 定義 `_stack_scan_skip`。

10. 健檢 b 會誤判帶路徑前綴的 gradlew 寫法。
severity: minor
blocking: 否,計劃已承認 b 是推測,但訊息是斷言語氣。
引句:「`run_cmd` 裡有 `gradlew` 這個字、平台根資料夾存在、而平台根既沒有設定檔也沒有名叫 `gradlew` 的檔」
- `./android/gradlew -p android test --tests '*{method}'` 是能跑的寫法,而 `gradlew` 在子資料夾。
- 這種寫法會被 b 判成「測試指令會在這裡執行、跑不起來」,並叫人改 root。
- 建議只對 `run_cmd` 以 `./gradlew` 或 `gradlew` 開頭的情形判,或把訊息改成「可能」。

11. 〈同步清單〉有幾處現況描述不全,三個月後接手的人會找不到該同步的位置。
severity: minor
blocking: 否,文件同步的精度。
引句:「`skills/lumos-project-notes/commands/07-安裝維運.md`:補模組指令表的最小範例(單平台與多平台各一)、`lumos init` 會列模組;」
- `module_cmds` 的完整寫法與範例已經在 `skills/lumos-project-notes/reference.md` 〈多模組專案依模組選測試指令〉(約 `:535-591`、`:697`),README 也有一段(`README.md:408`)。計劃把「最小範例」放進 `07-安裝維運.md`,等於出現第三份,健檢 c 的指路也寫「寫法見 07」,而 07 目前沒有 `module_cmds`。
- 筆記 `Systems/lint-declaration-health` 有一條 WHY 說 `lumos init` 挑骨架維持從給的資料夾起算三層、代價是第四層以後掃不到。這份設計會讓 init 改看平台根,但同步清單沒列這一篇。
- `skills/lumos-android-evidence/SKILL.md:92` 也有 Compose 指標 `metrics_dir` 的設定句,計劃只說設定寫在 `reference.md`。
- file: `docs/lumos-toolchain-knowledge/Systems/lint-declaration-health.md:40` 這一條 WHY。
- file: `docs/lumos-toolchain-knowledge/Projects/子資料夾裡的Gradle根_計劃.md:61` 「init 與選指令維持原樣」的原決定。
- file: `README.md:408` 目前仍把多模組寫成「已知問題」。

---

**風險類:**
- 併發:無。init 只在沒有設定檔時一次性寫入,健檢只讀。
- 效能/資源:
  - 健檢新段只在宣告 Kotlin、Java 測試平台時才走訪,另有深度與模組數上限,沒有發現新風險。
  - `lumos init` 對非 Gradle 專案也多走一次整棵樹,量級與既有的數副檔名相同,計劃已承認(〈實務隱患〉)。
- 回滾:無新問題。多出的骨架鍵不生效,載入檢查也不認它。
- 升版時既有專案看到什麼:見第 2 點(寫錯表時的健檢輸出)與第 3 點(「相同」的宣稱)。

blocking 共 5 條
