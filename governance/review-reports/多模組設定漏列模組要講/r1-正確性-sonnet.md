severity: major

我逐節讀完整份 spec,再把〈做法〉每一步和預期值表對著程式碼跑過。找到 3 條 major、4 條 minor。成立與否都是從程式碼讀出來的,沒有實跑。

## a1
severity: major
blocking: 是。不改的話,實作照字面做出來,「補 `non_app_dirs` 不用重跑驗收」這個承諾對任何同時改了 App 程式的分支都不成立,而且 S4 的前提(這個鍵不算驗收設定)只做了一半。

〈範圍 4〉與〈做法〉只改 `_e2e_canon`,讓它拿掉 `non_app_dirs`。但指紋本身不經 `_e2e_canon`:`_e2e_fingerprint` 自己對整個 e2e 段做 `json.dumps` 再算 sha256,接在指紋最後。所以 `non_app_dirs` 一變,指紋就變。S4 第一列(只加 `non_app_dirs`、其餘檔相同)靠兩端用同一份設定算指紋才碰巧判 not-required。

壞掉的輸入:分支改了 `app/` 程式,也改了 `money/`。
1. 在 C1 整套驗收通過,紀錄綁指紋 fp1。
2. 推送被模組檢查擋下。
3. 照訊息在 C2 加 `non_app_dirs: ["money"]`。
4. C2 的指紋含新鍵,變成 fp2,沒有紀錄。
5. 擋下「這一版沒有查證紀錄」,必須整套重跑。

主線加了 `non_app_dirs` 之後,每個已驗過的舊分支把主線合進來,指紋也會全部作廢。

引句:「不動 `_e2e_scope_hit` 與指紋算法:沒涵蓋的模組不進指紋,靠擋下逼人列進設定。」
引句:「補 `non_app_dirs` 不用重跑驗收,補 `app_dirs` 要。」
file: `scripts/lumos:54063` `_e2e_fingerprint` 內的 `canon = json.dumps(e2e, ...)` 直接雜湊整個 e2e 段,沒經 `_e2e_canon`(`scripts/lumos:55095` 定義、只有 `_e2e_gate_need`、`_e2e_gate_fps` 等比較處在用)。

## a2
severity: major
blocking: 是。S5 工作樹模式那一列的預期值在現行程式裡不可能出現,依它寫的測試不是寫不出來就是紅。〈範圍 5〉宣稱「推送前與工作樹模式兩條路」都改,其中一條是空的。

工作樹模式在命令進 `_lint_new_run_cmds` 之前,先過 `_lint_wt_allow` 白名單。白名單只收 `ast-grep scan`,其他命令(包括 `detekt --input app/src/main/java ...`)直接進 `out["wt_rejected"]`,根本不會到 `_lint_new_run_cmds`。所以:
- `report_only_targets` 不會收到 detekt 那條命令。
- 白名單內的 `ast-grep` 命令裡,路徑詞也不准出現(「其餘每個詞只能是佔位符、--format…」),所以也沒有「寫死資料夾」的形狀可判。
- 全部被拒時,判定走 `not-checked`,原因是「命令都不在自動執行白名單裡」,不含 `money`。

spec 要加的 `_lint_new_fill_module_gaps` 在這條路上永遠拿到空的 `report_only_targets`。

引句:「工作樹模式,同第一列的命令與模組,還沒提交的改動在 `money/src/main/kotlin/M.kt`」
file: `scripts/lumos:47331` `_lint_wt_allow` 的 `words[0] != "ast-grep"` 回 `(None, "第一個詞不是 ast-grep…")`。
file: `scripts/lumos:47757` 一帶:被拒的命令只進 `wt_rejected`,`allowed` 才傳給 `_lint_new_run_cmds`。

## a3
severity: major
blocking: 是。實作者照訊息的兩種補法做,會撞進設定檢查的重疊錯誤,或被逼擴大指紋範圍,逃生門不成立。

模組以「最近一層有建置檔的資料夾」判,粒度是整個模組。但 `app_dirs` 常寫得比模組窄,而且〈範圍 2〉禁止 `non_app_dirs` 與 `app_dirs` 互相包住。

輸入一:`app_dirs: ["app/src"]`,分支只改 `app/build.gradle.kts`(例如升版號)。
- 該檔不在 `app/src` 底下,所屬模組是 `app`,沒被 `app_dirs` 包住,擋下。
- 補法一是把 `app` 加進 `non_app_dirs`,卻與 `app/src` 重疊,設定檢查報錯。
- 補法二是把 `app` 加進 `app_dirs`,指紋範圍被迫擴大。

輸入二:Gradle 根在子資料夾的單一 repo。`android/build.gradle.kts` 存在,`app_dirs: ["android/app"]`,分支改 `android/gradle/wrapper/gradle-wrapper.properties`、`android/gradle.properties` 或 `android/README.md`。
- 這些檔所屬模組是 `android`,擋下。
- 訊息叫人把 `android` 加進 `non_app_dirs`,與 `android/app` 重疊,報錯。

〈名詞〉的「專案根」是 git 根,spec 沒處理 Gradle 根不在 git 根的情形。這裡逃生門只能逐檔列(`android/README.md`),或擴大 `app_dirs`。這個情形文件範例沒有涵蓋(範例是 Gradle 根在專案根),我沒有實測過有多少消費專案是這種形狀 ⚠。

引句:「不進 App 的(效能測試、建置邏輯)加進 e2e.non_app_dirs」
file: `scripts/lumos:54037` `_e2e_scope_hit` 用 `_e2e_under` 逐項比 `app_dirs`,窄路徑不包住模組根的建置檔。

## a4
severity: minor
blocking: 否。方向是漏報,不是誤擋,而且 not-checked 在推送前只是提醒。

〈範圍 5〉步驟 1 把每個詞再照 `=`、`,`、`;`、`:` 切,並規定去完變空字串就當專案根(包住所有模組)。切完出現空字串很常見,不需要刻意構造:
- `cd app; ../gradlew detekt` 經 `shlex.split` 得到詞 `app;`,切出 `app` 與 `""`。
- `""` 被當成專案根,所有模組都算「點到」,gap 全清空,判成 clean。
- 結尾是 `:`、`,`、`=` 的詞也會產生空字串。

該把「`.`」當根,「空字串」不該。

引句:「小段是 `.` 或去完變成空字串時當成專案根(包住所有模組)」

## a5
severity: minor
blocking: 否。同樣是漏報方向,而且只在選項值指到別的模組時才發生。

「點到的模組」是看命令裡每個小段,不分它是掃描目標還是別的選項值。例如 `detekt --input app/src/main/java --baseline money/detekt-baseline.xml`:`money/...` 這一段讓 `money` 被算成點到,改到 `money` 的檔不報 gap。〈做法〉沒有限定只看掃描目標參數,也沒有說明為何可以接受這種誤判。

引句:「跟任一小段相同、或包住任一小段的那些資料夾(小段在模組底下)」

## a6
severity: minor
blocking: 否。成本在預算內,是文件承諾與實況不符、加上一個可靠性小洞。

實機驗收那段,〈實務隱患〉說「只在有檔落在設定外時才列」,聽起來很少發生。但步驟 2 的濾法只濾掉 `app_dirs`、`non_app_dirs`、單元測試目錄與 `.lumos/`。多數分支都會碰到根目錄 README、`.github/`、`docs/` 這類檔,幾乎每次推送都會列整棵樹。大 repo 的輸出會整份讀進記憶體。

此外,`_gradle_build_dirs_at` 寫的是 `git ls-tree -r --name-only -z <rev>`,沒有 `--full-tree`。專案根若不是 git 頂層,`git ls-tree` 只列目前資料夾底下、路徑相對於它,而 `git diff --name-only` 回的是相對 git 頂層的路徑,兩邊對不上。既有的 `_ls_tree_items` 特地帶 `--full-tree`。

建議:只對還剩下的檔逐層查祖先資料夾有沒有建置檔,而不是列整棵樹。

引句:「十萬支檔的專案一次約幾百毫秒到一兩秒,吃這道閘既有的截止時間。」
引句:「一次 `git ls-tree -r --name-only -z <rev>` 列出整棵樹」
file: `scripts/lumos:54085` `_ls_tree_items` 的 args 帶 `--full-tree`。

## a7
severity: minor
blocking: 否。這是承認的缺口沒寫清楚,不是新擋錯。

漏報有三種輸入,〈實務隱患〉只寫了 `buildFileName` 那一種:
- 根目錄的 `gradle/libs.versions.toml`、`settings.gradle.kts`、`gradle.properties` 不屬於任何模組,步驟 3 直接略過。這正是既有文件要人列進 `app_dirs` 的檔,也是這份計劃要解的「漏列」同一類。
- 整個模組被刪掉時(連 `build.gradle.kts` 一起),被推送提交的樹裡已沒有該建置檔,認不出模組,照舊判不用驗。
- 模組資料夾裡任何檔(包括 `.md`)都會算「改到該模組」而擋下,不只是原始碼。

這幾點該寫成回頭條件,不要留成沒說的行為。

引句:「逐檔用 `_gradle_module_of` 找模組,沒有模組的略過」

## 逐節結果
- 名詞、問題與最小解、依據來源、不做:已讀,無 finding 之外的問題(依據來源的出處連結屬外部,未驗)。
- 範圍 1、6:已讀,無 finding。我核對了 `scripts/templates/android-e2e-run.sh:261` 的 `gradle_modules()`、`:363-366` 的 `apps` 與 `loose`,和 spec 描述一致。`_gradle_module_candidate` 在 `scripts/lumos:89920`,起點與停止條件與 `_gradle_module_of` 語意一致。
- 範圍 2 至 4:見 a1、a3。範圍 4 後半(按功能跑寫紀錄前的 e2e 段比對)我另外讀到,該處之前已經用「工作目錄有沒提交的改動」擋住,放寬後多半碰不到,沒有構成獨立 finding。
- 範圍 5:見 a2、a4、a5。
- 範圍 7、回退、驗收條款、預期值表:除 a1 至 a3 涉及的列外,已讀,無 finding。

## 固定席節點判斷
- `Systems/bound-tests-gate` 的 ★INVARIANT★:不影響。這份設計不改該閘跑綁定測試的邏輯,只會新增 `t_*` 測試名;a2 提到的 S5 測試依預期值寫不出來,要先修表再綁。
- `Systems/pitfalls-code-loop` 的 ★RISK★:不影響。我沒有看到設計改動它的風險分級輸入。
- `Systems/android-e2e-acceptance`:該節點管指紋與紀錄綁定,a1 會破壞「只改設定也要重驗」那條規則的現行邊界。
- 既有 `lint-new` 的 `not-checked` 語意:推送前只提醒,spec 的新增格不會擋推送,這一點與設計意圖一致。

## 實務隱患逐類
- 效能:a6。
- 資源:無新增。列樹用既有 git 呼叫,輸出只留名單,不寫檔。
- 回滾:〈回退〉已寫,並要求實跑確認舊版對不認得的鍵不報錯。我確認 `_e2e_cfg_err` 目前沒有鍵白名單,舊版應該不會報錯 ⚠(沒實跑)。
- 金流、對外送出、不可逆:無。spec 只讀 git 樹與設定,不寫檔、不送出。

總結:這輪最高等級是 major,blocking 共 3 條
