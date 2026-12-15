severity: major

## 逐節結果

名詞、問題與最小解、依據來源、不做、驗收條款、預期值表:已讀。這幾節的問題都併進下面的 finding 逐條寫。

範本腳本(範圍 6):已讀,無 finding。我 grep `scripts/test_lumos.py`,沒有任何測試或腳本依賴「提醒:settings.gradle 列了…」那串輸出字樣。`apps` 變數只在 `scripts/templates/android-e2e-run.sh:363-364` 用,刪掉安全。

回退節:已讀,無 finding。實查 `_e2e_cfg_err` 與 `_e2e_paths_err`(`scripts/lumos:53654`、`53900`),e2e 段沒有「不認得的鍵就報錯」的檢查,舊版設定檢查不會因 `non_app_dirs` 報錯。

## Findings

### c1
severity: major
blocking: 是——不改的話,實作者會寫出一條永遠走不到的路,或為了讓它走到而動白名單,撞上既有 RULE。

規則檢查那道的「工作樹模式」這條路,沒帶佔位的命令永遠到不了 `report_only_targets`。工作樹模式先用 `_lint_wt_allow` 過濾命令,白名單只收 `ast-grep scan`,而且要求命令必須有檔案清單佔位,否則回「沒有檔案清單佔位」。`detekt --input app/src/main/java ...` 這類寫死路徑的命令,第一個詞就被擋成 `wt_rejected`,不會進 `_lint_new_run_cmds`。

預期值表「工作樹模式,同第一列的命令與模組」那一列(S5)因此無法成立。實際結果是整批命令走「不在白名單」的 not-checked,原因不會含模組名。想讓它成立就得放寬白名單,而 `Systems/回合結束寫法檢查` 有一條 RULE 禁止放寬,`lands_in` 也沒列這一篇。

引句:「工作樹模式給 `HEAD`(還沒提交的新模組建置檔看不到,那個模組這次認不出來、照舊不判,提交後推送那條路會認到)」
file: `scripts/lumos:47331-47400` `_lint_wt_allow` 只放行 ast-grep,且第 47397 行起要求「沒有檔案清單佔位」就回 None。
file: `scripts/lumos:47748-47754` 被白名單拒絕的命令進 `wt_rejected`,不進 `_lint_new_run_cmds`。
file: `docs/lumos-toolchain-knowledge/Systems/回合結束寫法檢查.md:19` RULE 寫「專案設定放寬不了」,綁 `t_lint_new_worktree_allowlist`。

### c2
severity: major
blocking: 是——spec 向使用者承諾「補 `non_app_dirs` 不用重跑驗收」,實作照它寫就做不到,這是對使用者說錯的行為。

`_e2e_canon` 只管比對設定是否相同的那幾處,指紋本身不經它。`_e2e_fingerprint` 在 `scripts/lumos:54064` 自己對整個 e2e dict 做 `json.dumps` 再算雜湊,把設定接進指紋。所以 e2e 段多一個 `non_app_dirs`,指紋就整個變掉。

實際後果:分支同時改了 app 檔和 money 檔,app 檔已有驗收紀錄(舊指紋)。被擋之後使用者補 `non_app_dirs`,新指紋對不到舊紀錄,整套要重驗。這跟實務隱患的承諾相反。S4 那列「只差 `non_app_dirs` 判 not-required」能過,是因為兩端用同一份設定算指紋,不能證明舊紀錄還有效。

`Projects/Android端到端驗收_計劃` 兩處明寫指紋含 e2e 段雜湊,改 e2e 段本身舊紀錄全對不上(第 129 行、S2 條款第 282 行),spec 沒提要改這兩處。要嘛指紋也先拿掉 `non_app_dirs`,要嘛改掉實務隱患那句承諾。

引句:「補 `non_app_dirs` 不用重跑驗收,補 `app_dirs` 要」
引句:「推送前判定裡比對驗收設定的幾處(`_e2e_gate_need`、`_e2e_gate_fps`)都經這一支」
file: `scripts/lumos:54064` `_e2e_fingerprint` 直接 `json.dumps(e2e…)` 接進指紋,沒走 `_e2e_canon`。
file: `docs/lumos-toolchain-knowledge/Projects/Android端到端驗收_計劃.md:129` 寫「改了…`e2e` 段本身,指紋就全變、舊紀錄都對不上」。

### c3
severity: major
blocking: 是——「點到哪些模組」的判法會把報告、設定檔路徑當成掃描目標,推送前會誤判。

範圍 5 步驟 1 把命令每個詞切成小段,凡是相對路徑都拿去比模組。但 `--report sarif:app/build/reports/detekt.sarif`、`--config config/detekt.yml`、`--baseline app/detekt-baseline.xml` 這類路徑不是掃描範圍,它們落在 `app` 底下,就被算成「點到 app」。

例如 `detekt --baseline app/detekt-baseline.xml --config config/detekt.yml` 沒寫來源目錄,detekt 預設掃整個工作目錄。這條被判成「只點到 app」,改 `money` 就被誤判 not-checked。反過來,命令沒寫任何掃描目錄、只在報告路徑帶了 app,就從「看不出掃哪裡、不判」變成「判了」。

spec 的預期值表只有 `--input` 與 `{LINT_SARIF_OUT}` 的例子,沒測過旗標值是報告、設定檔的情況。

引句:「每個詞再照 `=`、`,`、`;`、`:` 切成小段,每一小段去掉開頭的 `./`、結尾的 `/` 後當成相對路徑」
file: `scripts/lumos:51498-51530` `_lint_new_run_cmds` 只拿到命令字串,沒有旗標語意可分辨輸入與輸出路徑。

### c4
severity: major
blocking: 是——把一個擋整道結論的新狀態,建在一條會誤報的判斷上,而且跟 S1 的逐命令降級精神牴觸。⚠ 是否照 S1 字面算牴觸我不確定,但會誤報這點成立。

範圍 5 步驟 4 對每條「沒佔位」的命令單獨看,不扣掉「同一支檔其實已被另一條帶佔位的命令掃過」。專案同時留著舊的寫死路徑 detekt 宣告和新的 `{LINT_FILES_CSV}` detekt 宣告(升級中途很常見),`money/M.kt` 其實已被後者掃過。但只要舊命令沒點到 money,整道結論還是翻成 `not-checked`。

summary 的標頭是 `_cl_say_lint_ok` 的「★這次改動沒有被檢查★」(`scripts/lumos:98729`),這句話在有命令真的跑過時是錯的。

這跟 `Projects/新增告警閘_計劃` S1 的精神不合:「那一條命令的告警只報不擋(不是整道閘降級…不能拖累同一個專案裡合格的新宣告)」。spec 的依據來源最後一列引 S1 說自己遵守,但實際把整道閘結論改了。

引句:「該看的檔逐支用 `_gradle_module_of` 找模組;有模組、而且不在點到的集合裡 → 記一筆」
file: `docs/lumos-toolchain-knowledge/Projects/新增告警閘_計劃.md:67` S1 寫「那一條命令的告警只報不擋(不是整道閘降級…)」。
file: `scripts/lumos:98729` 標頭文字在 `not-checked` 時固定印「這次改動沒有被檢查」,不管有沒有命令跑過。

### c5
severity: major
blocking: 是——Gradle 根不在 repo 根的專案,會被誤擋,而且補救路徑被自己訂的重疊規則封死。

「模組」的定義以 git 專案根為天花板。但工具支援 Gradle 專案放在子目錄(`scripts/test_lumos.py:145413` 有 `android/settings.gradle.kts` 的範例)。這種 repo 裡 `android/` 自己有 `build.gradle.kts`,依 spec 它是一個「模組」,凡是落在 `android/` 底下、不屬於更近模組的檔(`android/build.gradle.kts`、`android/gradle/…`)都會被判成「沒涵蓋的模組 `android`」。

訊息建議的兩種補法都走不通:
- 加進 `non_app_dirs: ["android"]`,會跟 `app_dirs: ["android/app"]` 觸發 S2 的「一個包住另一個就算重疊」錯誤。
- 加進 `app_dirs: ["android"]`,會把整個 `android/` 都納入指紋,範圍大幅擴大。

spec 沒提到「Gradle 根不是專案根」這種版型。

引句:「一路找到專案根都沒有(或只有專案根有)就不屬於任何模組」
file: `scripts/lumos:89920-89931` 現有 `_gradle_module_candidate` 的天花板是平台根(`proot`),不是 git 專案根;spec 改成吃「專案根相對路徑」,兩者不等價。
file: `scripts/test_lumos.py:145411-145413` 有 `android/settings.gradle.kts` 版型。

### c6
severity: minor
blocking: 否——不改的話只是文件過期,不影響實作者做出的判定行為。

範圍 7 的筆記同步清單不齊,以下幾處寫了跟這次改動相反或會過期的話:
- `README.md:499` 與 `README.en.md:499`:仍寫「`app_dirs` 漏列某個模組時…被判成不用驗,而且不出聲」。
- `Projects/Android端到端驗收_計劃` 第 70 行(設定步驟):還教人用 `--preflight` 看「settings.gradle 列了卻不在 `app_dirs` 的模組」,而範圍 6 已把那段刪了。
- 同篇第 56-57 行的設定鍵清單沒有 `non_app_dirs`。
- `Issues/多模組專案設定只列一個模組時別的模組安靜漏掉` 的〈什麼條件算修好〉要求「讀 Gradle settings 檔 include」,跟 spec「不解析 settings 檔」直接衝突,範圍 7 只說更正「也沒講」那一句,沒說這節要改。
- `Systems/回合結束寫法檢查`(見 c1)不在 `lands_in`。

引句:「[[Projects/Android端到端驗收_計劃]]〈實務隱患〉那條補指向;兩篇 Systems 各加一條 WHY」
file: `README.md:499` 與 `README.en.md:499`。
file: `docs/lumos-toolchain-knowledge/Projects/Android端到端驗收_計劃.md:70`、`56-57`、`164`。
file: `docs/lumos-toolchain-knowledge/Issues/多模組專案設定只列一個模組時別的模組安靜漏掉.md` 的〈什麼條件算修好〉第一條。

### c7
severity: minor
blocking: 否——訊息漏一句話不會讓判定變壞,實作者最多寫出少一句說明的擋下訊息。

〈實機驗收〉最後一段說「分岔後主線才加的 `non_app_dirs` 這個分支看不到,照訊息把主線合進來即可」。但步驟 4 規定的擋下訊息只有「兩種補法」,沒有「先把主線合進來」這一句,也沒有帶 `merge_main=True`。既有的 `_e2e_gate_block` 在類似情況有帶(`scripts/lumos:55361` 附近)。照訊息做的人只會看到「請加進 `non_app_dirs`」,不知道主線其實已經加了。

另外,這個擋下發生在 `_e2e_gate_fps` 裡,早於讀放行紀錄(`_e2e_gate_load`)。也就是 `lumos android-e2e waive` 放不掉它,唯一出口是 `LUMOS_SKIP_ANDROID_E2E=1`。spec 的逃生門只提 `non_app_dirs`,沒提 waive 無效。

引句:「分岔後主線才加的 `non_app_dirs` 這個分支看不到,照訊息把主線合進來即可」
file: `scripts/lumos:55590-55612` `_e2e_gate_body`:`_e2e_gate_fps` 在 `_e2e_gate_load` 與 waiver 判斷之前。

## 對固定席節點的判斷
- `Systems/android-e2e-acceptance`:會被破壞。指紋範圍與「只改設定也要驗」的敘述要改,見 c2。
- `Systems/pitfalls-lint-adapter`:不影響既有行為宣稱。「沒帶佔位只降級那一條」這條,在 c4 提到的整道結論翻轉上有張力。
- `Systems/回合結束寫法檢查`:會被破壞。白名單 RULE 使 spec 的工作樹那條路走不通,見 c1。

總結:這輪最高等級是 major,blocking 共 5 條
