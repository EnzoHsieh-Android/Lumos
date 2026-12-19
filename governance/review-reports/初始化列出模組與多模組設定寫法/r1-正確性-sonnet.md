severity: major

沒有收到固定席,我改成自己對照 lands_in 的三篇筆記。派工詞尾端有附 `lumos-cli-lifecycle` 的合約 `t_reinject_preserves_outside`。這份設計不影響它:設計只寫 `.lumos/config.json` 與健檢輸出,不碰 CLAUDE.md 的 sentinel 區段。

我在 /tmp 造過一個假專案實測,已用字面路徑刪除,repo 沒有改動。

逐節讀完:名詞、為什麼、現況、範圍、做法四段、同步清單、不做、驗收條款、預期值表、依據來源、回退、實務隱患,全部讀過。文件內部交叉引用(〈做法〉各點、〈需求原話〉第一與第二個差別、〈平台根〉第一到第三點、〈骨架〉前四點與末點)我都核對過,目標都在。引用的函式與常數都存在,包括 `_gradle_has_settings`、`_gradle_has_build`、`_stack_scan_skip`、`_srcset_name_kind`、`_esc_clean`、`_DOCTOR_LINE_MAX`、`_ANDROID_SKELETON_RUN_CMD`。已讀且無 finding 的節:名詞、為什麼、現況、不做、依據來源、回退。

**finding**

1. 巢狀建置根被算進「正好一個」,子資料夾版型的平台根指不過去
severity: major
blocking: 是。不改的話,Gradle 專案放子資料夾又有獨立建置的版型,會落回平台根 `.`,範圍 3 在這種專案上整個失效。
引句:「否則 `scan["roots"]` 正好一個 → 那一個。」
- 輸入:`android/settings.gradle.kts` 加 `android/app`、`android/lib`,另有 `android/build-logic/settings.gradle.kts`。
- 照規則 2,`roots` 是 `["android", "android/build-logic"]`,數量是 2,走到第三點落回 `"."`。
- 名詞節自己說 `build-logic` 也是建置根,預期值表 S1 第二列也把它放進 `roots`。這個巢狀的建置根其實是 `android` 的獨立建置,不是另一個專案。
- 同一個問題也會讓 `_ANDROID_ROOTS_NOTE` 錯講「找到 2 個 Gradle 專案」,並讓健檢 b 的建議候選列出 `android/build-logic`。
- 判斷「正好一個」時,應只數不在別的建置根底下的那一層。

2. Kotlin 加 Java 的 Android 專案會有兩個平台,spec 沒寫怎麼放骨架
severity: major
blocking: 是。不改的話,實作者要自己決定 `<表的位置>` 與重複提示怎麼處理,而這是常見輸入。
引句:「單平台寫法放最上層,多平台寫法放那個平台段裡。」
引句:「`<表的位置>` 單平台是 `test.module_cmds`,多平台是 `platforms.<平台>.module_cmds`。」
- 我實測了現行 `_init_config_skeleton`:Android 專案有 6 個 `.kt` 加 4 個 `.java`,產出多平台寫法,有 `kotlin` 與 `java` 兩個平台,run_cmd 都是 YOUR_MODULE 那條。
- 依 spec 字面,兩個平台都是帶佔位字的 Android 指令,骨架鍵會寫兩份。
- 說明欄只有一個 `<表的位置>` 的位置,沒定義寫哪個平台。
- 健檢 a 與 c 也會各印兩行重複的提醒。
- 預期值表 S2 只測 Kotlin 加 TypeScript,沒有 Kotlin 加 Java 這一列。
- file: `scripts/lumos:44848` 多平台迴圈每個副檔名各給一個平台,Kotlin 與 Java 各自成一個平台,root 都是 `"."`。

3. 健檢 b 對 `-p` 與 `cd` 這類合法寫法會誤報「跑不起來」
severity: major
blocking: 是。不改的話,用 `-p` 指到子資料夾的專案,每次收工都收到一句不實的「跑不起來」,而且 b 沒有任何免除的寫法(spec 只替 c 留了免除)。
引句:「`run_cmd` 裡有 `gradlew` 這個字、平台根資料夾存在、而平台根既沒有設定檔也沒有名叫 `gradlew` 的檔」
- 輸入:單平台,run_cmd 是 `android/gradlew -p android :app:testDebugUnitTest --tests '*{method}'`,repo 根沒有設定檔也沒有 `gradlew`,wrapper 在 `android/` 底下。
- b 的條件全部成立,會印出「測試指令會在這裡執行、跑不起來」。
- 工具自己的 `_gradle_task_list` 明確支援 `-p`/`--project-dir`,所以這是工具認得的合法寫法。
- file: `scripts/lumos:95582` 專案目錄取自 `-p` 或 `--project-dir` 的值。

4. 健檢 c 對只搬一列的部分模組指令表安靜放行
severity: major
blocking: 是。不改的話,照骨架說明只搬一個模組的人,正好落在〈為什麼〉要解的那種安靜漏掉,而且健檢報綠。
引句:「同 c 成立那一列,但已寫 `test.module_cmds`(一列,合法)」
- 預期值表這一列規定有表就不印 c。
- 沒列到表裡的模組會用 run_cmd 跑,而 run_cmd 指向別的模組,行為跟沒寫表一樣。
- c 只要多比一步「有單元測試資料夾的模組不在表的鍵裡」就能補上,spec 沒有這一步。

5. c 的「本機測試資料夾」判法會多算沒有單元測試的模組
severity: minor
blocking: 否。c 只是提醒,誤報只多一行。
引句:「`src` 底下有一個資料夾的名字被 `_srcset_name_kind` 分成本機測試」
- 我實測:`testFixtures`、`sharedTest`、`integrationTest`、`commonTest` 都被分成本機測試。
- 只有 `src/testFixtures` 的模組(java-test-fixtures 外掛)沒有單元測試,卻會算進 c 的「有單元測試資料夾」。
- 空資料夾也算。

6. 健檢新段的段號寫法有歧義
severity: minor
blocking: 否。實作者可自行挑號,但可能插到會切視窗的測試中間。
引句:「段號用實作當下下一個空號」
- 現況 `run_doctor` 的段號有 S1 到 S22,缺 S13,沒有 S23。「下一個空號」可讀成 S13 或 S23。
- 位置也沒寫。程式註解說有測試切 `[S]` 到 `[E1]` 的視窗,插進去會翻紅。
- file: `scripts/lumos:3855` S22 是最後一段;`scripts/test_lumos.py:11479` 切視窗的測試。

7. 模組清單截斷與空鍵的細節沒定義
severity: minor
blocking: 否。預期值表的列大致定了結果,實作者靠表也能做對。
引句:「清單只留照(建置根、路徑)排序的前 `max_modules` 個。」
- 截斷後說明欄寫「N 個模組資料夾」,但掃描只回截斷旗標、沒回總數,N 只能是 200。
- 截斷預算是跨建置根共用的。排在前面的建置根可以擠掉平台根自己的模組,結果平台根的模組少於 2 個、不印骨架,旗標卻是真。
- 規則文字沒說沒有模組的建置根要不要留空清單,只有預期值表 S1 第 13 列(`modules` 是空字典)隱含「不留」。
引句:「根有設定檔;`m/build.gradle` 是資料夾(不是檔)」

8. 兩支函式的回傳約定沒寫清楚
severity: minor
blocking: 否。
引句:「沒有 Kotlin、Java 測試平台時回不適用的標記」
- `_doctor_android_setup_lines` 前面說「回要印的行」,這裡又說回「標記」,標記的型別沒定義,綁定測試 S5 沒法寫死比對。
- spec 把 `_init_android_probe(平台根)` 當成直接回布林來寫,實際上它回的是一個要再呼叫一次的函式。
- file: `scripts/lumos:44784` 回傳 `probe` 閉包。

9. 走訪略過清單會讓特定名字的模組安靜消失
severity: minor
blocking: 否。
引句:「不進 `_stack_scan_skip` 認的資料夾(含 `build`、`node_modules`)與名字以 `.` 開頭的資料夾」
- 這份清單還有 `vendor`、`target`、`dist`、`governance`、`Pods`,以及以 `-knowledge` 結尾的名字。
- 資料夾名叫 `target`、`vendor`、`dist` 的 Gradle 模組不會出現在骨架,也不會算進健檢 c,而且沒有任何說明。
- file: `scripts/lumos:44521` 略過清單的定義。

**我查過、確認沒問題的地方**
- 底線開頭的鍵確實不生效:我對 `load_platforms` 實測,單平台寫法放最上層、多平台寫法放平台段裡兩種,回傳都沒有 `module_cmds`、沒有 `derived`、沒有錯誤,S4 成立。
- 預期值表 S1 逐列互推:第 1 到 13 列照規則 1 到 5 算都對得上。
- 預期值表 S5 與 S6 逐列互推,沒有互相矛盾。
- 既有測試 `t_init_android_run_cmd` 的說明欄檢查只看 YOUR_MODULE、flavor 等關鍵字,spec 在 `_ANDROID_SKELETON_NOTE` 補一句不會讓它翻紅。

**實務隱患鏡頭**
- 併發:`init` 寫設定是「先查在不在再寫」,既有行為,兩個 init 同時跑最多互相覆蓋同一份骨架。健檢唯讀。這是既有風險,這份設計沒有放大。
- 效能:`lumos init` 多一次走訪,深度 6,沒有檔數上限。spec 說的「跟原本同量級」成立。健檢 c 要先過「是 Android」那一關才會走訪,但 spec 沒寫短路順序,實作時要先判 Android 再掃。
- 資源:無新增,走訪不讀檔案內容,只讀目錄清單。
- 回退:整個提交 revert 即可,不改帳的格式,跟 spec 寫的一致。

blocking 共 4 條
