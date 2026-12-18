severity: minor

整合與知識同步鏡頭的結論:照這份 spec 實作不會做出壞系統,但有五條 minor 的漏講或講錯。

**固定席對照(三個計劃連結節點)**
- `Systems/gradle模組認法`:不影響合約。建置根的定義沿用的是設定檔那一種,`_gradle_build_dirs_fs` 等認模組的函式沒改。但這篇裡有一句寫實的話會變錯,見 finding 3。
- `Systems/android-e2e-acceptance`:不影響。推送前判定(`_e2e_gate_evaluate`)不經過新擋。`code-loop check` 的 repo_root 來自 `--repo` 或往上找 `.git`,pre-push 傳的是 `$REPO_ROOT`,所以沒有繞過或誤擋。
- `Systems/lint-declaration-health`:不影響。A1、A2、A3 的判定式不動,只是掃描讀到的檔變多,退出碼也不變。

**未發現問題的項目**
- 第四個呼叫端:全檔 grep 只有 `_android_build_texts` 的五處引用(定義一處、三個呼叫端、一處測試註解)。`libs.versions.toml` 只出現在該函式本體。`_ANDROID_SCAN_NAMES` 只在它本身和掃描函式用。沒有別處複製「三層」假設。
- 實跑表三列我重跑了(git 根 4、`android/` 3、`apps/mobile/android/` 2),跟 spec 一致。
- 〈做法〉的 `max_depth=0`、`r1..r7` 總深度上限、`a/b/c/d` 到不了這幾列,逐步推演都跟預期值表一致。現有的 `t_lint_android_ci_advice` 第四層不掃那條在新規則下仍成立。
- 引用的 `gradle模組認法` 那一句、總路線的 REVISIT 行,以及現成檢查計劃的「最多三層」與「掃建置檔」兩處,都跟筆記現況對得上。
- 金流、對外送出、不可逆三類的排除理由站得住。唯一的寫入動作 `waive` 被新擋擋下是更保守。
- 〈需求原話〉三項代裁:未發現跟圖譜裡的決策或合約行衝突。總路線 d1 只裁了四件待裁,沒有這幾項。

**實務隱患逐類**
- 併發:無,只讀檔和多一次 `git rev-parse`。
- 效能:`_situation_rule_android_cmd_problem`(file: `scripts/lumos:95675`)每個來源檔都重掃一次整棵樹。深度上限從 3 放寬到最多 6,但 spec 的「大輸入耗時」留在〈實作紀錄〉,目前沒有數字。這是未量測,不是已知問題。
- 資源:每個建置根最多往下 3 層,檔數上限仍是 200。
- 回退:升版後會看到的變化,spec 寫了大部分,漏的見 finding 4;退版是 revert,沒有持久狀態。

---

1.
severity: minor
blocking: 否(不改,使用者照寫法設定會在下一次動 `android/` 底下的 Gradle 檔時被推送前擋下,擋下訊息自己會講怎麼補,不會壞系統)
引句:「`app_dirs`、`apk` 從 git 根寫起(`android/app`、`android/app/build/outputs/apk/debug/app-debug.apk`)」
- 位置:〈規則寫明〉與 S5 的最小 e2e 設定。只列 `app_dirs` 放 `android/app`、`apk`、`build`,沒提 `android/` 本身是「帶 App 的建置根」。
- 重現:我在臨時專案放 `android/settings.gradle.kts`、`android/app/build.gradle.kts`,設定寫 `app_dirs: ["android/app"]`。第二個提交改 `android/settings.gradle.kts` 和 `android/build.gradle.kts`,再跑 `lumos android-e2e check --range-start <前一提交>`。結果是 `blocked`,`gate_code` 為 `uncovered-build-file`。
- 結論:README 和 SKILL 要補的那一句「子資料夾版型的設定寫法」必須同時講:`android/settings.gradle.kts`、`android/build.gradle.kts`、`android/gradle/libs.versions.toml`、`android/gradle.properties` 和包裝器設定要逐檔列進 `app_dirs` 或 `non_app_dirs`。S5 的最小設定也要照此補,否則實機驗收的 manual 條款驗不到這一擋。

2.
severity: minor
blocking: 否(這是補洞,不影響這份計劃現有項目的正確性)
引句:「三個呼叫端不改;`_lint_android_ci_advisories` 因此在子資料夾版型下讀得到版本目錄與較深的模組建置檔」
- 位置:〈做法〉結尾「三個呼叫端不改」,加〈回退〉的「骨架可能從純 JVM 的換成 Android 的」。
- file: `scripts/lumos:44618`:`_ANDROID_SKELETON_RUN_CMD = "./gradlew :YOUR_MODULE:testDebugUnitTest ..."`,假設 gradlew 在平台根。
- 問題:`lumos init` 對 `apps/mobile/android/` 這類版型,現在會改挑 Android 骨架,但平台根預設仍是 `.`,指令在 git 根找不到 `./gradlew`。骨架附的說明(`_ANDROID_SKELETON_NOTE`,file: `scripts/lumos:44619`)也沒講要把平台根設成 `android` 或在指令前加 `cd`。
- spec 的第六批補項只寫「健檢要不要講宣告的平台根底下沒有設定檔」,漏了 init 骨架說明這一塊。三個月後接手的人從〈回退〉會以為換骨架只是無害。

3.
severity: minor
blocking: 否(筆記精度,不影響程式行為)
引句:「[[Projects/Android多模組支援總路線_計劃]]:第四批後半那一項改成連到這份並寫做了什麼;那一行 REVISIT 拿掉」
- 位置:〈同步清單〉。
- file: `docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md:28` 那條 WHY 的 `[因:Android 偵測讀版本目錄的寫死路徑…]` 在這份落地後就是錯的,但清單對這篇只列了「兩者怎麼對」那一句(file: `docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md:51`)。
- file: `docs/lumos-toolchain-knowledge/Projects/Android多模組支援總路線_計劃.md:98` 第四批總述寫「Android 偵測、版本目錄改成以平台根為準」。file: `docs/lumos-toolchain-knowledge/Projects/Android多模組支援總路線_計劃.md:80` 根因七和 file: `docs/lumos-toolchain-knowledge/Projects/Android多模組支援總路線_計劃.md:62` 表格寫「只往下探三層、版本目錄只讀根目錄那一份」。這三處跟代裁後的做法(以建置根為準)直接矛盾。清單只列「後半那一項」和 REVISIT,沒列這三處。
- file: `docs/lumos-toolchain-knowledge/Projects/人裁殺傷力在真實Android專案跑得起來_計劃.md:37` 和 file: `docs/lumos-toolchain-knowledge/Projects/人裁殺傷力在真實Android專案跑得起來_計劃.md:152` 寫「建置檔深過三層判不到」,而且沒在清單裡。這一篇是 `_android_build_texts` 的另一個消費者的現況描述。

4.
severity: minor
blocking: 否(守衛面描述不實,但這些情況是既有判法的延伸,不是新缺口)
引句:「掃描讀到的檔變多,只會讓提醒多印、讓選指令多擋一種誤用,不會讓任何一道放行原本會擋的東西。」
- 位置:〈回退〉「選指令時原本沒被認成 Android 的深層模組可能開始被擋 `test` 任務」,加〈實務隱患〉守衛面「只會讓選指令多擋一種誤用」。
- file: `scripts/lumos:95528`:`_gradle_blocked_tasks` 的平台根那一支,沒有模組前綴的 `test` 或 `:test`,對 `proot` 全樹跑預設層數的掃描,結果是任一檔命中就算 Android。
- 失敗場景:平台根是 `.`(spec 自己指出 init 對多技術棧寫的就是 `.`),git 根是 JVM 後端的建置根,`apps/mobile/android/` 是另一個獨立的建置根,Android 外掛只宣告在它的版本目錄(正是 spec 實跑表第三列的形狀)。以前讀不到,現在讀得到,後端那條 `./gradlew test --tests ...` 就被當成 Android 擋下。
- 這個擋下是跨建置根混判,不是「Android 模組誤用純 JVM 的 test 任務」。回退段和守衛面都沒講到平台根這支,也沒講它會混判。

5.
severity: minor
blocking: 否(沒擋的是同一個「站錯資料夾回成功」的洞,但那條指令的下游會有聲失敗,不會讓人誤以為驗過)
引句:「`lumos macrobench --check-config`,只看 `.lumos/macrobench.json` 的格式與必填鍵對不對」
- 位置:〈站錯資料夾〉只擋 `android-e2e` 六個子指令(分派在 file: `scripts/lumos:60646`)。
- 重現:我在臨時專案的 `android/` 裡跑 `lumos macrobench --check-config`,輸出「這個專案沒有 .lumos/macrobench.json;門檻檔合格。」,rc 0。同資料夾跑 `lumos android-e2e history` 回「還沒有檢測紀錄」,是同類的安靜答案,但六個子指令那一擋會蓋掉它。
- 範本腳本的 `load_config`(file: `scripts/templates/android-e2e-run.sh:167`)先叫 `macrobench --check-config`,這一步在子資料夾會綠燈,之後才在讀 JSON 那步失敗。所以 spec 說的「範本本來就會擋(讀不到設定)」成立,但訊息是 JSON 讀不了,不是設定檢查有聲。
- 〈名詞〉把「設定檢查」定義成 `lumos macrobench --check-config`,S5 只在 git 根跑它。spec 沒說這條在子資料夾的安靜成功要不要處理,也沒列進〈不做〉。

最嚴重 severity:minor。blocking 共 0 條。

臨時目錄 `/tmp/lumos-seat-work/子資料夾裡的Gradle根/整合-sonnet` 已照字面指令刪除。
