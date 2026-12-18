severity: minor

我先按〈做法〉第 1 到 5 步寫了一份原型,把〈預期值表〉S1 各列都跑了一遍。逐列結果都跟表一致:git 根與 `android/` 與 `apps/mobile/android/` 各讀 4 支且順序相同、`feature/search/impl` 讀到、`a/b/c/d` 讀不到、`r1` 到 `r6` 讀到而 `r7` 讀不到、`misc/gradle` 不讀、`build`/`.hidden` 不讀、`max_depth=0` 只讀自己那層、250 支截斷後留下 `android/build.gradle.kts` 與版本目錄。〈做法〉的規則本身推得通。下面都是 minor。

1. 〈做法〉第 4 步與 S4、〈回退〉的「改之前相同」說太滿
severity: minor
   blocking: 否。實作照字面寫不會做錯;這只是文件說了做不到的保證,實作者最多誤以為 S4 該逐字相同。
   引句:「Gradle 檔都在 git 根的專案,兩個數相同,順序跟現在一樣。」
   只要 git 根專案裡有任何巢狀設定檔,離建置根的層數就會比離掃描根的層數小,這句就不成立。常見例子是 `buildSrc/settings.gradle.kts` 或 `build-logic/settings.gradle.kts`。
   - 排序:`buildSrc/build.gradle.kts` 變成零層,排到 `app/build.gradle.kts`(一層)前面。檔數超過 `max_files` 時,截斷丟的是不同的檔。
   - 讀取範圍:巢狀建置根往下可以再走三層,最深到第六層。原本只走到第三層,所以第 4 到 6 層的 `build.gradle` 現在也會被讀進來。git 根專案的 A1、A2 提醒因此可能跟改之前不同。
   - 矛盾:〈回退〉把「Gradle 檔都在 git 根的專案提醒跟改之前不同」列為該退的條件,這種合法的變化也會觸發它。
   - 佐證:file: `scripts/lumos:50767` 現行只用 `depth` 排序,取前 `max_files` 支。

2. 〈站錯資料夾〉說 `code-loop check` 不受影響,但帶 `--repo <子資料夾>` 時仍會踩到同一個坑
severity: minor
   blocking: 否。範圍 3 只列實機驗收各子指令,實作不會因此做錯;漏的是同一類問題的平行路徑。
   引句:「推送前掛鉤與 `code-loop check` 不經過這支分派(直接叫 `_e2e_gate_evaluate`,傳的是它們自己算出的 repo 根」
   - 不帶 `--repo` 時,`cmd_code_loop` 會自己往上找 git 根,這句成立。
   - 帶 `--repo` 時,它直接用 `Path(repo)` 原樣傳給 `_codeloop_e2e_step`,沒有校正。
   - 結果:`lumos code-loop check --repo android/` 會跟 `android-e2e check` 一樣讀不到設定檔,安靜判成「沒有要驗的」。這正是本計劃要修的現象,但新增的 `_e2e_wrong_root` 沒擋這條路。
   - 佐證:file: `scripts/lumos:105573`(`cmd_code_loop` 的 repo_root 解析)與 file: `scripts/lumos:105074`(`_codeloop_e2e_step`)。

3. 〈規則寫明〉與 S5 漏了其他要照子資料夾寫法調整的鍵
severity: minor
   blocking: 否。只影響文件完整度,不影響程式行為。
   - 規則只列了 `app_dirs`、`apk`、`build`。
   - 範本腳本的 `macrobench_cmd` 也是 `cwd=root`(git 根)執行,gradle 指令同樣要 `cd android &&`。
   - `results_dirs` 是 `os.path.join(root, d)`,也要從 git 根寫起。
   - 子資料夾版型的專案若開效能塊,照這份寫會在建置那步之後才失敗。
   - S5 的「最小 e2e 設定」不含效能塊,驗不到這一點。
   - 佐證:file: `scripts/templates/android-e2e-run.sh:429`(`run(..., cwd=root)`)、file: `scripts/templates/android-e2e-run.sh:516`(`macrobench_cmd` 照原樣執行)、file: `scripts/templates/android-e2e-run.sh:437`(`results_dirs` 的 `os.path.join(root, d)`)。

4. 〈回退〉與〈實務隱患〉把 `_gradle_blocked_tasks` 的後果講成「多擋一種誤用」,但實際會誤擋合法的 `test`
severity: minor
   blocking: 否。這是已知會發生的後果,實作者做不出壞系統,只是描述不準。
   引句:「掃描讀到的檔變多,只會讓提醒多印、讓選指令多擋一種誤用」
   - 場景:平台根是 `.`(`lumos init` 對多技術棧專案的預設值),git 根底下有一個純 JVM 的 Gradle 專案,另在 `apps/mobile/android/` 放了 Android 專案。
   - 改之前:Android 的版本目錄與第 4 層模組讀不到,掃不出 Android,沒有模組前綴的 `test` 不擋。
   - 改之後:Android 被認出,JVM 專案合法的 `./gradlew test` 被當成「Android 誤用純 JVM」擋下。
   - 原因:沒有模組前綴的 `test` 看的是整個平台根掃到的任一支建置檔(`any(...)`),不分哪個建置根。
   - 〈回退〉只提到「原本沒被認成 Android 的深層模組」。
   - 佐證:file: `scripts/lumos:95528`(`_gradle_blocked_tasks` 的 `top` 判定)。

5. 預期值表兩列的輸入寫得不完整
severity: minor
   blocking: 否。只影響測試怎麼寫,不影響程式怎麼寫;但照這兩列的輸入造夾具,測試會寫錯。
   - S1 第 250 支那列:輸入只寫「`android/` 有設定檔與 250 支模組建置檔」。預期卻斷言留下 `android/build.gradle.kts` 與版本目錄,輸入沒說這兩支存在,照輸入造夾具斷言會落空。
   - S3「用符號連結走進 git 根再跑」那列:走進 git 根的連結底下本來就有 `.lumos/macrobench.json`,第一個條件就不擋,測不到「兩邊解析成實際路徑再比」。要測這一步,輸入得是指向子資料夾的連結。
   - 佐證:file: `scripts/lumos:60646`(`_android_e2e_dispatch` 現行的 `--repo` 只做 `Path(root).resolve()`)。

各節結論:

- 〈為什麼〉實跑表、〈名詞〉、〈現況〉、〈範圍〉、〈不做〉、〈依據來源〉:已讀,無 finding。〈現況〉的 `_android_build_texts` 簽名、`_ANDROID_SCAN_NAMES`、`_GRADLE_SETTINGS_NAMES`、`_nodehome_git`、`_say_block` 都查到存在且與描述相符,3 個呼叫端(`_lint_android_ci_advisories`、`_init_android_probe`、`_gradle_blocked_tasks`)也確認。
- 內部交叉引用:〈預期值表〉的「來源」欄指到〈掃描〉第 1 到 5 步、〈站錯資料夾〉、〈規則寫明〉、〈同步清單〉,目標節都存在。〈依據來源〉第三列引的「〈實作紀錄〉大輸入」現在是空節,屬待實作時補。
- 同步清單:`Systems/gradle模組認法` 的「留給總路線第四批後半」、總路線的 REVISIT 2027-01-31、`Android現成檢查接上CI與推送前_計劃` 的「最多三層」、README「怎麼接」都查到存在。
- 〈實務隱患〉的排除:金流、對外送出、不可逆三類的排除理由成立。新增的擋下只在指令開頭多一次 `git rev-parse` 與一次檔案存在檢查,不寫檔、不呼叫對外。`_nodehome_git` 失敗時回 None、不擋。
- 圖譜三篇固定席節點(`Systems/lint-declaration-health`、`Systems/android-e2e-acceptance`、`Systems/gradle模組認法`):已讀,無合約行與本計劃的新行為衝突。
  - `lint-declaration-health` 與 `android-e2e-acceptance` 的正文沒有掃描層數或 `libs.versions.toml` 的斷言,不影響。
  - `gradle模組認法` 的「建置根」定義(git 根、設定檔所在資料夾、`buildSrc`)與掃描的「歸零」條件略有出入:`buildSrc` 在掃描裡只有自己放設定檔才歸零。只影響讀取範圍,不破壞該節點宣稱的行為。

最嚴重 severity 是 minor,blocking 共 0 條。
