---
type: project
status: doing
created: 2026-12-14
updated: 2026-12-14
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/android-e2e-acceptance
  - Systems/pitfalls-lint-adapter
  - Systems/gradle模組認法
related:
  - "[[Issues/多模組專案設定只列一個模組時別的模組安靜漏掉]]"
  - "[[Issues/多模組專案只能設一條測試指令]]"
  - "[[Projects/Android端到端驗收_計劃]]"
  - "[[Projects/新增告警閘_計劃]]"
  - "[[Projects/Android流程與搶票功能_調研]]"
---
# 多模組設定漏列模組要講_計劃

白話:Android 專案拆成多個模組(各自有建置檔的資料夾)時,工具有兩份「要看哪些資料夾」的設定常常只寫 app。這次改到別的模組,實機驗收那道判「不用驗」、規則檢查那道推送時一個字都不印,都不講有模組沒被看。這份計劃讓兩道在那個當下講出來:實機驗收擋下並點名模組;規則檢查的結論不變,但推送時多印一行「有命令沒跑、這幾支檔沒被它檢查、在哪些模組」。

## 名詞

- **模組**:專案根底下、自己有 Gradle 建置檔(`build.gradle.kts` 或 `build.gradle`)的資料夾。一支檔的模組 = 從它所在資料夾往上找,最近一層有建置檔的資料夾;一路找到專案根都沒有(或只有專案根有)就不屬於任何模組。專案根指 git 專案的根。
- **實機驗收那道**:推送前判這次改動要不要有通過的實機驗收紀錄(`_e2e_gate_body`)。它靠 `.lumos/macrobench.json` 的 `e2e.app_dirs`(App 程式在哪些資料夾)算內容指紋,指紋跟分岔點一樣就判不用驗。
- **被推送提交、分岔點、e2e 段**:被推送提交是這次推送的頭提交;分岔點是它跟主線的共同祖先(`_e2e_gate_mainline` 算出);e2e 段是 `.lumos/macrobench.json` 裡的 `e2e` 物件。
- **指紋範圍、`exclude`**:算內容指紋時看的檔 = `app_dirs` 底下的檔扣掉 `e2e.exclude`(選填的子路徑清單;沒寫這個鍵時改扣每個模組的 `src/test/`、`src/androidTest/`),加上驗收素材(flow、基準圖、門檻檔)。指紋最後還接上 e2e 段內容的雜湊(現況是整個 e2e 段;這份計劃做完後,雜湊前先拿掉 `non_app_dirs`)。判定結果 `not-required` 是不要求驗收紀錄,`blocked` 是擋下。
- **規則檢查那道**:推送前的新增告警閘(`_lint_new_verdict`)。宣告的檢查命令帶檔案清單佔位(`{LINT_FILES}` 或 `{LINT_FILES_CSV}`)才會被它執行;沒帶的整條不跑,記進「只報不擋」(`report_only`)。
- **工作樹模式**:新增告警閘在回合結束時對還沒提交的改動跑的那條路(`_lint_new_wt_verdict`),跟推送前那條路分開。
- **沒帶佔位的命令**:多半是命令字面寫死要掃的資料夾(例:`detekt --input app/src/main/java`),或由建置工具自己決定掃哪裡(例:`./gradlew detekt`)。兩種在這道閘都一樣:整條不跑。
- **推送放行時的轉印**:推送前掛鉤在放行那條路只把含「提醒」等固定字樣的行印給人看,其他行吞掉。

## 問題與最小解

- 2026-12-11 三模組實驗專案實跑([[Issues/多模組專案設定只列一個模組時別的模組安靜漏掉]]):`app_dirs` 只列 app 時,只改金額模組的分支被判不用驗;detekt 命令寫死 app 的原始碼目錄時,別模組的壞寫法 0 條、結論乾淨。
- 規則檢查那道的摘要行其實有一小項「N 條命令沒有檔案清單佔位、只報不擋」,但結論乾淨時那一整行不含「提醒」字樣,推送放行時被吞掉;而且它沒講哪些檔因此沒被檢查。所以推送當下確實一個字都看不到。
- [[Projects/Android端到端驗收_計劃]]〈實務隱患〉已承認「`app_dirs` 漏列影響 App 行為的檔(其他模組、根目錄 gradle 檔、混淆設定),改了它們不會要求重驗」,當時的補償是範本腳本開跑前讀 settings 檔印提醒。那個提醒只在真的跑驗收腳本時印、不擋,而且只認帶冒號開頭的模組名。
- 最小解的位置:兩道閘各自在判定當下看「這次改到的檔」,只對改到的講話。不做「列出專案所有模組逐一比設定」:沒改到的模組(效能測試模組、建置邏輯)每次都吵,會被當雜訊。
- 模組怎麼認:不解析 settings 檔。settings 檔的寫法太多(不帶冒號、跨多行、另外指定資料夾、用迴圈產生),讀錯一種就漏一個模組;而每個模組都有自己的建置檔,從檔案位置往上找最近的建置檔不必懂任何一種寫法。工具已有同一套認法(`_gradle_module_candidate`,在檔案系統上找、只用來寫錯誤提示),這次把「往上找最近建置檔」抽成吃「有建置檔的資料夾集合」的純函式,檔案系統與提交樹兩種來源共用;[[Issues/多模組專案只能設一條測試指令]] 之後也用它。
- 規則檢查那一半不猜命令掃哪裡。設計審第一輪三席各自指出:從命令字面猜「它點到哪些模組」會被 Gradle 的冒號寫法、報告檔與設定檔路徑、跟模組同名的詞打穿,而且把整道結論改成「沒檢查到」牴觸 [[Projects/新增告警閘_計劃]] S1(沒帶佔位的命令只降級那一條、不拖累合格的新宣告)。改成只講確定的事實:這條命令沒跑,所以這次改到、該由它看的檔都沒被它檢查。

PRIOR-ART:Bazel 的套件歸屬是「有 BUILD 檔的資料夾連同底下的子資料夾,扣掉自己也有 BUILD 檔的子資料夾」,不靠任何清單(https://bazel.build/versions/7.0.0/concepts/build-ref);Gradle 官方文件說模組路徑預設把冒號換成斜線對到資料夾、但可在 settings 檔用 `project(":a").projectDir = file("…")` 另外指定(https://docs.gradle.org/current/userguide/multi_project_builds.html 、https://docs.gradle.org/8.2/userguide/fine_tuning_project_layout.html),所以靜態讀 include 清單推資料夾會漏掉另外指定的;Dropbox 的 AffectedModuleDetector 把改到的檔對到模組再決定跑哪些任務(https://github.com/dropbox/AffectedModuleDetector/),它是 Gradle 外掛、拿得到 Gradle 算好的模組資料夾,本工具在推送前不跑 Gradle(慢),所以採 Bazel 式的就地認法。回報「分析不完整」這件事,SARIF 規格把工具自身的狀況放在 invocation 的通知與 `executionSuccessful`,由讀報告的一方檢查(GitHub 文件 https://docs.github.com/en/code-security/reference/code-scanning/sarif-files/sarif-support ;GitLab 依規格附錄判不完整結果的討論 https://gitlab.com/gitlab-org/security-products/analyzers/report/-/merge_requests/52):做法是回報工具實際做了什麼,不替工具猜它涵蓋哪裡——本計劃規則檢查那一半照這個方向。借用:`_gradle_module_candidate` 的認法、`_e2e_scope_dirs` 與 `_e2e_under` 的範圍判斷、`_e2e_default_excluded` 的單元測試目錄排除、`_ls_tree_items` 的列樹、推送摘要既有的「提醒:」行寫法(`_cl_say_lint_guard_notes`)。

RETIRE-IF:實機驗收那一半——連續 12 週治理帳裡這個擋下原因零觸發,而且消費專案都已把模組列齊時可以拿掉;或擋下之後被 `LUMOS_SKIP_ANDROID_E2E=1` 略過的次數多過照訊息補設定的次數(誤擋多過真擋)時改回提醒。規則檢查那一半——消費專案的宣告都改成檔案清單佔位、`report_only` 連續 12 週是空的時可以拿掉。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 從檔案位置往上找最近的建置檔認模組 | Bazel 套件歸屬同一種認法;工具既有 `_gradle_module_candidate` 同一種認法 | https://bazel.build/versions/7.0.0/concepts/build-ref ;`scripts/lumos`(`_gradle_module_candidate`) |
| 不解析 settings 檔的 include | Gradle 允許另外指定模組資料夾、模組名可不帶冒號,靜態讀清單推資料夾會錯 | https://docs.gradle.org/8.2/userguide/fine_tuning_project_layout.html |
| 實機驗收:改到沒涵蓋的檔就擋 | 2026-12-11 實測只列 app 時別模組的分支判不用驗;使用者裁「擋,逃生門是明寫不進 App」 | [[Issues/多模組專案設定只列一個模組時別的模組安靜漏掉]];使用者 2026-12-14:「好」(回覆「兩件都照建議嗎」,建議一是擋、逃生門是設定明寫不進 App) |
| 新開 `non_app_dirs`、不沿用 `exclude` | `exclude` 只在 `app_dirs` 底下有意義(從指紋扣掉子路徑),而且一寫這個鍵,預設的單元測試目錄排除就整個失效(`_e2e_scope_hit` 看的是有沒有這個鍵);拿它宣告模組不進 App,會讓單元測試的改動變成要驗 | `scripts/lumos`(`_e2e_scope_hit`、`_e2e_default_excluded`);設計審第一輪架構對齊席要求寫明否決理由 |
| `non_app_dirs` 不算進設定比對、也不算進指紋 | 把資料夾寫進這個鍵不會讓任何原本要驗的檔變成不用驗(它本來就不在指紋範圍);指紋最後接了整個 e2e 段的雜湊,不一起拿掉的話,補這個鍵會讓已經驗過的紀錄全部對不上 | [[Systems/android-e2e-acceptance]] 與 `scripts/lumos`(`_e2e_gate_fps` 說明「只改設定也要驗」防的是拿掉 flow、關記憶體這類縮小驗收的改動;`_e2e_fingerprint` 接 e2e 段雜湊的那兩行);設計審第一輪正確性、整合兩席 |
| 同一支檔兩個鍵都包住時 `app_dirs` 贏 | `app_dirs` 常寫得比模組窄(只列模組的原始碼子資料夾)、Gradle 專案也常放在子資料夾;要能寫「這個資料夾其餘的部分不進 App」,就得允許 `non_app_dirs` 的項目包住 `app_dirs` 的項目 | 設計審第一輪正確性、邊界、整合三席;`scripts/test_lumos.py`(`android/settings.gradle.kts` 夾具,子資料夾版型) |
| 規則檢查:結論不變,推送時多印一行提醒 | 沒帶佔位的命令只降級那一條、不拖累整道閘是既有決定;命令沒跑是事實,猜它掃哪裡會錯 | [[Projects/新增告警閘_計劃]] S1;設計審第一輪正確性、邊界、整合三席;使用者 2026-12-14:「結論不變,摘要講清楚」(回覆「改成哪一種」的選項一) |
| 提醒另起一行、以「提醒:」開頭 | 推送放行時掛鉤只轉印含固定字樣的行,結論乾淨的摘要行整行被吞 | `scripts/hooks/pre-push`(`_cl_ok_forward_re`);`scripts/lumos`(`_cl_say_lint_ok` 的說明) |

## 範圍

1. 共用認法:一支純函式,給「有建置檔的資料夾集合」與一支檔的相對路徑,回它的模組資料夾(沒有回 None);另一支從提交樹查「這幾支檔的上層資料夾哪些有建置檔」。`_gradle_module_candidate` 改成呼叫同一支純函式。新開一篇 Systems 筆記管這三支函式。
2. 實機驗收設定多一個選填鍵 `e2e.non_app_dirs`(字串清單):明寫「這些資料夾底下、沒被 `app_dirs` 包住的檔不進 App,改了不用驗」。格式檢查同 `exclude` 的路徑規則;某一項跟 `app_dirs` 的一項相同、或位在 `app_dirs` 的一項底下時報錯(那一項永遠不生效)。
3. 實機驗收那道:被推送提交的 e2e 段合格時,算指紋之前先看這次改到的檔(分岔點到被推送提交),有檔屬於某個模組、卻沒被 `app_dirs` 也沒被 `non_app_dirs` 包住,就擋,訊息點名模組資料夾與兩種補法。三種檔不算:驗收素材(flow、基準圖、門檻檔,本來就在指紋範圍)、`.lumos/` 底下的檔、單元測試目錄(處理跟指紋範圍一致)。
4. `non_app_dirs` 不算進驗收設定的比對,也不算進指紋:只加、只改這個鍵,不觸發重驗,已有的驗收紀錄照樣對得上。
5. 規則檢查那道(推送前那條路):有沒帶佔位的命令、而且這次改到的檔有該由它看的,推送摘要多印一行以「提醒:」開頭的話,講幾條命令沒跑、幾支檔沒被這幾條命令檢查、落在哪些模組;判定結論與回傳碼不變。工作樹模式不做:沒帶佔位的命令在更前面就被那條路的白名單擋掉、結論已經是沒檢查到。
6. 範本腳本拿掉自己讀 settings 檔印提醒的那一段(`gradle_modules`、開跑前檢查裡用它的三行,以及只給那三行用的 `apps` 那一行):推送前那道已經會擋,而且只點名改到的。
7. 筆記與說明同步:Issue 更正並改寫〈什麼條件算修好〉;[[Projects/Android端到端驗收_計劃]] 的設定鍵清單、設定步驟、指紋定義兩處、實務隱患,共五處;兩篇既有 Systems 各加一條 WHY;`README.md` 與 `README.en.md` 講這個缺口的那一句。

## 做法

### 共用認法(範圍 1)

- `_gradle_module_of(build_dirs, rel)`:`rel` 是相對專案根、用斜線的路徑;`build_dirs` 是資料夾相對路徑的集合。從 `rel` 的上一層開始逐層往上(用集合查表,一層一次),第一個在集合裡的資料夾就是模組,回它的相對路徑;走到專案根(空字串)為止、不含專案根,沒有回 None。
- `_gradle_build_dirs_at(root, rev, rels, timeout)`:收集 `rels` 每支檔的所有上層資料夾(去重、不含專案根),每個資料夾配 `build.gradle.kts`、`build.gradle` 兩個候選路徑;候選不超過 1000 個時用 `_ls_tree_items(root, rev, spec=候選)` 只查這些路徑,超過時不帶 spec 列整棵樹再留檔名相符的。回「樹裡真的有建置檔」的資料夾集合;`_ls_tree_items` 回 None(git 失敗、逾時、解析不了)時回 None。路徑照 git 存的位元組解成 UTF-8(解不了的那一項略過),跟 `git diff --name-only -z` 給的檔名同一種寫法,兩邊直接比。
- `_gradle_module_candidate(proot, src_abs)` 的行為不變(回 `:a:b` 或 None、有一層名字不合就不給、天花板是平台根):它沿用現在的檔案系統查法收集「往上各層哪些有建置檔」(相對平台根),歸屬判斷改走 `_gradle_module_of`。它的既有測試不動。
- 巢狀模組取最近的那一層。凡是有建置檔的資料夾都算模組,不看 settings 檔有沒有 include 它:`buildSrc/`、用 includeBuild 拉進來的建置邏輯、範例專案、放在子資料夾的 Gradle 專案的根(例:`android/build.gradle.kts` 讓 `android` 成為一個模組)都算。
- 新開 [[Systems/gradle模組認法]](`lumos new system`)管這三支函式,寫明負責「從檔案位置認 Gradle 模組」、不負責「模組該跑哪個測試任務」;另兩篇 Systems 用連結指它。

### 實機驗收(範圍 2、3、4)

- **設定檢查**:`_e2e_paths_err` 的路徑清單迴圈加 `non_app_dirs`(選填,規則同 `exclude`);另外查:`non_app_dirs` 的某一項跟 `app_dirs` 的某一項相同、或位在它底下(`_e2e_under(那一項, app_dirs 的項)`),回錯誤「non_app_dirs 的 X 在 app_dirs 的 Y 底下(app_dirs 優先,這一項永遠不生效)」。反過來 `non_app_dirs` 的項包住 `app_dirs` 的項是允許的,意思是「這個資料夾裡除了 `app_dirs` 列的,其餘不進 App」。
- **不算進比對與指紋**:新增 `_e2e_cfg_core(e2e)`:輸入是 dict 時回一份拿掉頂層 `non_app_dirs` 的淺拷貝,不是 dict 原樣回。`_e2e_canon` 改成序列化 `_e2e_cfg_core(e2e)`;`_e2e_fingerprint` 裡接 e2e 段雜湊的那一行也改成序列化 `_e2e_cfg_core(e2e)`(序列化參數不動,所以沒有這個鍵的設定,指紋跟改之前逐位元相同)。按功能跑寫紀錄前比「工作目錄的 e2e 段跟 HEAD 提交的」那一處(現在直接比兩個物件)改成比 `_e2e_canon` 的結果。
- **判定**:新增 `_e2e_gate_modules(root, base, sha, e2e, deadline)`,在 `_e2e_gate_fps` 裡呼叫:被推送提交的 e2e 段過了合格檢查(`_e2e_cfg_err`)之後、算兩端指紋之前;被推送提交沒有 e2e 段時不呼叫(那幾條路照舊)。放在合格檢查之後,是因為下面的範圍判斷要讀 `app_dirs`、`flows`,設定不合格時直接讀會丟例外。步驟:
  1. 列這次改到的檔:跟 `_e2e_gate_need` 同一條 `git diff --no-ext-diff --name-only -z --no-renames <分岔點> <被推送提交>`,抽成共用的小函式 `_e2e_gate_changed`,兩處都呼叫它(失敗照舊擋「列不出這次改了哪些檔」;檔名帶控制字元照舊在源頭擋)。
  2. 逐檔先濾(每 1000 支查一次截止時間,同 `_e2e_gate_owners`):被 `app_dirs` 的任一項包住的不看(在指紋範圍裡,或被 `exclude` 明寫扣掉);被 `non_app_dirs` 的任一項包住的不看;驗收素材(`_e2e_scope_hit` 第二格為真)不看;`.lumos/` 底下的不看;設定沒寫 `exclude` 鍵、而路徑落在單元測試目錄(`_e2e_default_excluded`)的不看——跟指紋範圍同一個條件,寫了 `exclude` 鍵的專案這一條不套用。都濾光就結束,不碰 git。
  3. 還有剩才呼叫 `_gradle_build_dirs_at(root, sha, 剩下的檔, 剩餘時間)`;回 None → 擋「查不出被推送提交裡哪些資料夾有建置檔(git 失敗或逾時)」。逐檔用 `_gradle_module_of` 找模組,沒有模組的略過。
  4. 有模組的收成 {模組資料夾: 第一支命中的檔}(模組排序)。非空就 `_e2e_gate_block`:原因「這次改到的檔在這幾個模組裡、驗收設定沒涵蓋:<模組資料夾(例:其中一支檔),最多列 10 個,超過加總數>;會進 App 的把資料夾或檔加進 `.lumos/macrobench.json` 的 e2e.app_dirs(加了要重新驗收),不進 App 的(效能測試、建置邏輯、說明檔)加進 e2e.non_app_dirs(不用重新驗收);這一步放行指令放不掉」,並帶 `uncovered_modules=<模組清單>`、`commit=<被推送提交>`。
- 既有的整道略過(`LUMOS_SKIP_ANDROID_E2E=1`、CI、這個專案不用 E2E)都在 `_e2e_gate_fps` 之前就回傳,不受影響。這一步在讀驗收紀錄之前,所以 `lumos android-e2e` 的放行(放行綁在紀錄上)放不掉它;出口是補設定,或整道略過。
- 判定讀的是被推送提交自己的 e2e 段(跟算指紋同一份)。

### 規則檢查(範圍 5)

- `_lint_new_run_cmds` 遇到沒帶佔位的命令時,除了照舊把命令放進 `out["report_only"]`,另把它的 `want_files` 併進 `out["report_only_files"]`(去重、保持順序的清單)。`_lint_new_out` 的骨架加 `report_only_files`、`report_only_modules` 兩個鍵(預設空清單)。
- `_lint_new_verdict` 推送那條路,在呼叫 `_lint_new_classify` 之前:`report_only_files` 非空時,`_gradle_build_dirs_at(repo_root, 終點提交, report_only_files, 剩餘時間)`,逐檔 `_gradle_module_of`,有模組的去重排序放進 `out["report_only_modules"]`。回 None(git 失敗)時留空——這個鍵只用來把話講細,不影響判定,提醒行照印、只是少了模組名。
- `_lint_new_classify` 不動:結論、回傳碼、既有各格的順序都照舊。
- 推送摘要:`_cl_say_lint_guard_notes`(已經負責印這道閘「只報不擋」的提醒行、每行以「提醒:」開頭)加一段:`report_only` 與 `report_only_files` 都非空時印一行「  提醒:新增告警閘有 N 條檢查命令沒有檔案清單佔位、沒跑,這次改到的 M 支檔沒被這幾條命令檢查」,`report_only_modules` 非空時接「(在模組 <最多 5 個,超過加總數>)」,最後接「;命令改成用 {LINT_FILES} 或 {LINT_FILES_CSV},要整個專案一起編的工具寫進 .lumos/lint-project.json」。模組名來自 git 路徑,整行照那支函式既有的做法在印的那一刻消毒(`_lint_show`)。結論是擋下、只報告、沒檢查到、乾淨時都印(實作時核對那支函式在這幾條路都被呼叫;沒被呼叫的那條路補上)。
- `_cl_say_lint_ok` 括號裡既有的那一小項「N 條命令沒有檔案清單佔位、只報不擋」不動。
- `lint-new` 指令(人手動跑的那支)的輸出不動:它在沒檢查到時已經逐條印沒跑的命令。

### 範本腳本(範圍 6)

- `scripts/templates/android-e2e-run.sh` 刪掉 `gradle_modules()`、`preflight()` 裡用它的三行,以及上面只給那三行用的 `apps = …` 那一行。已安裝在消費專案的舊腳本照舊印它的舊提醒,不影響判定。

### 筆記與說明(範圍 7)

- [[Issues/多模組專案設定只列一個模組時別的模組安靜漏掉]]:症狀那句補「摘要行有一小項但推送放行時整行被吞」;〈現在怎麼繞〉寫工具現在怎麼擋、怎麼提醒;〈什麼條件算修好〉第一條從「讀 settings 檔的 include」改成「從改到的檔往上找建置檔認模組」並寫為什麼不讀 settings;還沒做的(根目錄 gradle 檔、整個模組被刪)留在 Issue。
- [[Projects/Android端到端驗收_計劃]]:設定鍵清單加 `non_app_dirs`;設定步驟拿掉「用 `--preflight` 看哪些模組不在 `app_dirs`」;指紋定義兩處(〈資料怎麼流〉與 S2 條款旁)補「`non_app_dirs` 不算」;〈實務隱患〉那條改寫成現在擋什麼、還漏什麼。
- [[Systems/android-e2e-acceptance]]、[[Systems/pitfalls-lint-adapter]]:各加一條 WHY(綁對應測試),連到 [[Systems/gradle模組認法]]。
- `README.md` 與 `README.en.md` 講「`app_dirs` 漏列某個模組…不出聲」的那一句改成現況。

## 不做

- 不解析 settings 檔、不跑 Gradle 取模組清單。
- 不列出「專案所有沒涵蓋的模組」:只講這次改到的。
- 不猜沒帶佔位的命令掃哪些資料夾;不改它「整條不跑、只降級那一條」的既有規則;不改新增告警閘的結論與回傳碼。
- 規則檢查的提醒不做在工作樹模式(回合結束那條路):不放寬它的白名單。
- 不處理 `.lumos/lint-project.json` 的整專案命令涵蓋清單(Kotlin 沒有涵蓋清單這件事另案)。
- 不做依模組選測試任務([[Issues/多模組專案只能設一條測試指令]] 另一份計劃;這次只把共用認法抽出來)。
- 不把沒涵蓋的檔算進指紋:靠擋下逼人列進設定。
- 不管不屬於任何模組的檔:專案根的 `settings.gradle.kts`、`gradle.properties`、`gradle/libs.versions.toml` 改了照舊不要求(既有文件要人自己列進 `app_dirs`)。
- 不替 Maven 或其他建置工具認模組。

## 驗收條款

- [S1] 當一支檔的上層資料夾有多層建置檔時,共用認法 應 回最近的那一層;只有專案根有建置檔、或一路都沒有時 應 回 None;從提交樹查建置檔資料夾時 應 只回樹裡真的有建置檔的資料夾;`_gradle_module_candidate` 對既有輸入的回傳 應 跟改之前相同 [test:t_gradle_module_of] [scope:1]
- [S2] 當 `non_app_dirs` 不是字串清單、有一項不合路徑規則、或有一項跟 `app_dirs` 的一項相同或位在它底下時,設定檢查 應 回錯誤並點名那一項;`non_app_dirs` 的項包住 `app_dirs` 的項、或兩者不相干時 應 通過 [test:t_e2e_non_app_dirs_cfg] [scope:2]
- [S3] 當被推送提交的 e2e 段合格、這次改到的檔屬於某個模組卻沒被 `app_dirs` 與 `non_app_dirs` 包住時,實機驗收那道 應 擋下、原因點名那個模組資料夾、結果帶 uncovered_modules;把那個模組(或那支檔)列進 `non_app_dirs`、設定沒寫 exclude 而只改到它的單元測試目錄、改到的檔不屬於任何模組、改到的是驗收素材或 `.lumos/` 底下的檔、或改到的檔都在 `app_dirs` 底下時 不應 因這一步擋下;被推送提交的 e2e 段不合格時 應 照舊回「e2e 段不合格」 [test:t_e2e_gate_uncovered_module] [scope:3]
- [S4] 當分岔點與被推送提交的 e2e 段只差 `non_app_dirs` 一個鍵、其餘檔都沒變時,實機驗收那道 應 判不要求(not-required);同一棵檔案樹配上只差 `non_app_dirs` 的兩份 e2e 段,算出的指紋 應 相同,沒有這個鍵的 e2e 段算出的指紋 應 跟改之前的算法相同;同時改了 `app_dirs` 時 應 照舊要求驗收 [test:t_e2e_non_app_dirs_fingerprint] [scope:4]
- [S5] 當有沒帶佔位的命令、而且這次改到的檔有該由它看的時,新增告警閘的判定結果 應 帶這些檔與它們的模組,結論 應 跟沒有這份計劃時相同;推送摘要 應 多印一行以「提醒:」開頭、含命令條數、檔數與模組資料夾的話;沒有沒帶佔位的命令、或它沒有該看的改到的檔時 不應 印這一行 [test:t_lint_new_report_only_files] [scope:5]
- [S6] 範本腳本 不應 再含讀 settings 檔的 `gradle_modules`;開跑前檢查的其他步驟 應 照舊 [test:t_e2e_template_no_settings_parse] [scope:6]
- [S7] 當實作完成時,範圍 7 列的 Issue、端到端驗收計劃五處、兩篇 Systems、兩份 README 應 都改成現況並指到這份計劃或共用認法那篇 [manual:實作後逐處打開核對,結果記進本計劃實作紀錄] [scope:7]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 建置檔資料夾 {`app`, `core`, `core/money`},檔 `core/money/src/main/kotlin/A.kt` | `core/money` | 巢狀取最近一層(本計劃〈共用認法〉) |
| S1 | 同上集合,檔 `core/src/main/kotlin/B.kt` | `core` | 巢狀取最近一層(本計劃〈共用認法〉) |
| S1 | 同上集合,檔 `build.gradle.kts`(專案根) | None | 專案根不算模組 |
| S1 | 同上集合,檔 `notes/readme.md`(示意) | None | 往上沒有建置檔 |
| S1 | 空集合,檔 `app/src/A.kt` | None | 沒有任何建置檔 |
| S1 | 提交樹有 `app/build.gradle.kts`、`money/build.gradle`、專案根的 `build.gradle.kts`、一支不在模組裡的說明檔;查 `app/src/A.kt`、`money/src/M.kt` 與那支說明檔的上層 | {`app`, `money`} | 只回樹裡真的有建置檔的資料夾,不含專案根 |
| S1 | 同上提交樹,另查 1001 支各在不同資料夾的檔(候選超過 1000,走列整棵樹那條路) | 仍是 {`app`, `money`} | 候選太多時換列整棵樹,答案不變 |
| S2 | `non_app_dirs` 是 `"benchmark"`(字串不是清單) | 錯誤,訊息含 non_app_dirs | 同 `exclude` 的清單規則 |
| S2 | `app_dirs` 是 [`app`],`non_app_dirs` 是 [`app/internal`] | 錯誤,訊息含 `app/internal` 與「永遠不生效」 | `app_dirs` 優先,底下的項是死的 |
| S2 | `app_dirs` 是 [`app`],`non_app_dirs` 是 [`app`] | 錯誤,訊息含「永遠不生效」 | 相同的項同樣永遠不生效 |
| S2 | `app_dirs` 是 [`app/src/main`],`non_app_dirs` 是 [`app`] | 通過(None) | 設計審第一輪:`app_dirs` 只列子資料夾時要能宣告模組其餘部分不進 App |
| S2 | `app_dirs` 是 [`android/app`],`non_app_dirs` 是 [`android`] | 通過(None) | 設計審第一輪:Gradle 專案放在子資料夾的版型 |
| S2 | `app_dirs` 是 [`app`],`non_app_dirs` 是 [`benchmark`] | 通過(None) | 兩個清單不相干、格式合格 |
| S3 | 三模組(app、money、checkout),`app_dirs` 只列 `app`;分支只改 `money/src/main/kotlin/M.kt` | blocked;原因含 `money`;`uncovered_modules` 是 [`money`] | 2026-12-11 實測:這種分支原本被判不用驗 |
| S3 | 同上,但 `non_app_dirs` 列了 `money` | 不因這一步擋下(判 not-required) | 使用者 2026-12-14 裁:逃生門是明寫不進 App |
| S3 | 同上設定(只列 `app`、沒寫 exclude),分支只改 `money/src/test/kotlin/MTest.kt` | 不因這一步擋下 | 單元測試目錄跟指紋範圍同一個條件 |
| S3 | 只列 `app`,設定寫了 `exclude: []`,分支只改 `money/src/test/kotlin/MTest.kt` | blocked;`uncovered_modules` 是 [`money`] | 寫了 exclude 鍵,預設的單元測試排除不套用(跟 `_e2e_scope_hit` 一致) |
| S3 | 只列 `app`,分支只改專案根底下不在任何模組裡的一支說明檔 | 不因這一步擋下 | 不屬於任何模組 |
| S3 | 只列 `app`,分支同時改 `money/src/main/kotlin/M.kt` 與 `checkout/build.gradle.kts` | blocked;`uncovered_modules` 是 [`checkout`, `money`] | 去重排序、建置檔本身也算模組裡的檔 |
| S3 | `app_dirs` 是 [`app/src/main`],分支只改 `app/build.gradle.kts` | blocked;`uncovered_modules` 是 [`app`] | 模組裡沒被包住的檔(建置檔會影響 App) |
| S3 | 同上,`non_app_dirs` 加 [`app`] | 不因這一步擋下 | `non_app_dirs` 的項可以包住 `app_dirs` 的項 |
| S3 | `app_dirs` 是 [`android/app`]、`non_app_dirs` 是 [`android`],樹裡有 `android/build.gradle.kts`;分支改 `android/gradle.properties` 與 `android/app/src/main/A.kt` | 不因這一步擋下;`android/app/src/main/A.kt` 照舊在指紋範圍(不是 not-required) | 兩個鍵都包住時 `app_dirs` 贏 |
| S3 | 只列 `app`,樹裡有 `e2e/build.gradle.kts`,`flows` 指到 `e2e/flows/login.yaml`;分支只改那支 flow | 不因這一步擋下(flow 在指紋範圍,照舊要求驗收) | 驗收素材本來就算進指紋,不必再列進設定 |
| S3 | 只列 `app`,樹裡有 `.lumos/build.gradle.kts`(示意);分支只改 `.lumos/` 底下的一支設定檔 | 不因這一步擋下 | 工具自己的設定資料夾不看 |
| S3 | 被推送提交的 e2e 段少了必填的 `flows`,分支改到 `money` 模組 | blocked;原因含「e2e 段不合格」 | 模組檢查排在合格檢查之後 |
| S3 | 只列 `app`,分支把整個 `money` 模組刪掉(含它的建置檔) | 不因這一步擋下 | 被推送提交的樹裡沒有那個建置檔,認不出模組(本計劃〈實務隱患〉列為已知漏擋) |
| S4 | 分岔點 e2e 段沒有 `non_app_dirs`,被推送提交只加 `non_app_dirs: ["money"]`,其餘檔相同 | not-required | 加這個鍵不減少任何原本要驗的範圍 |
| S4 | 同一棵檔案樹;e2e 段甲沒有 `non_app_dirs`、乙多了 `non_app_dirs: ["money"]` | 兩個指紋相同 | 補這個鍵之後已有的驗收紀錄要對得上(設計審第一輪) |
| S4 | 沒有 `non_app_dirs` 的 e2e 段,用改之前的算法(直接序列化整個 e2e 段)算的指紋 | 跟改之後算的相同 | 既有紀錄不能因升級全部失效 |
| S4 | 被推送提交同時把 `app_dirs` 從 [`app`] 改成 [`app`, `checkout`] | 不是 not-required(照舊要求驗收) | 「只改設定也要驗」照舊 |
| S4 | 按功能跑寫紀錄前,工作目錄的 e2e 段比 HEAD 提交的只多 `non_app_dirs` | 不因「e2e 段不一樣」不寫紀錄 | 同一支 `_e2e_canon`,只差這個鍵不算不一樣 |
| S5 | 兩條命令:一條帶 `{LINT_FILES}` 有跑、沒有新告警,一條 `detekt --input app/src/main/java` 沒帶佔位;這次改到 `money/src/main/kotlin/M.kt` 與 `app/src/main/java/A.kt`;樹裡 `app`、`money` 各有建置檔 | 結論 clean;`report_only_files` 是那兩支檔;`report_only_modules` 是 [`app`, `money`] | 命令沒跑,所以兩支都沒被它檢查;不猜它掃哪裡 |
| S5 | 上一列的判定結果交給推送摘要 | 多一行以「提醒:」開頭,含「1 條」「2 支」與 `money` | 結論乾淨的摘要行推送放行時被吞,要另起提醒行 |
| S5 | 同第一列,但另一條命令有 1 條新告警 | 結論 blocked(跟沒有這份計劃時相同);提醒行照印 | 不改判定,只多講一句 |
| S5 | 所有命令都帶佔位 | `report_only_files` 是空的;不印那一行 | 沒有沒跑的命令 |
| S5 | 有沒帶佔位的 `.kt` 命令,但這次只改到 `.md` | `report_only_files` 是空的;不印那一行 | 它沒有該看的改到的檔 |
| S5 | 第一列的輸入,查建置檔資料夾時 git 失敗 | 結論照舊 clean;`report_only_modules` 是空的;提醒行照印、不含模組 | 模組名只用來把話講細 |
| S6 | 範本腳本原文 | 不含 `gradle_modules`、不含 `settings.gradle` | 本計劃範圍 6 |
| S7 | 實作完成後的 Issue、端到端驗收計劃五處、兩篇 Systems、兩份 README | 都改成現況;Issue〈什麼條件算修好〉不再要求讀 settings 檔 | 本計劃範圍 7:筆記與說明同步 |

## 回退

- revert 實作提交:實機驗收那道回到「改到沒列的模組判不用驗」,規則檢查那道推送時不再印那一行提醒;判定結論本來就沒變。
- 已經寫了 `non_app_dirs` 的消費專案:舊版工具的設定檢查沒有「不認得的鍵就報錯」(`_e2e_cfg_err` 只查它認得的鍵),不會報錯;但舊版把整個 e2e 段算進指紋,所以帶著這個鍵回到舊版,已有的驗收紀錄會對不上、要重驗一次。回退步驟:先從設定拿掉 `non_app_dirs` 再換回舊版,紀錄就照樣對得上。「舊版不會因這個鍵報錯」實作時用主線版實跑一次確認,結果記進〈實作紀錄〉。
- revert 之後本計劃條款綁的 `[test:]` 會懸空,status 改 superseded 或在〈實作紀錄〉記一句「已撤回」。

## 實務隱患

- 守衛面(誤擋):凡是有建置檔的資料夾都算模組,所以效能測試模組、`buildSrc/`、建置邏輯、範例專案、放在子資料夾的 Gradle 專案的根,升級後第一次改到它們裡面沒被 `app_dirs` 包住的檔(連說明檔也算)會被擋下,要照訊息補一次設定;補 `non_app_dirs` 不用重跑驗收,補 `app_dirs` 要。`app_dirs` 只列模組子資料夾的專案,改模組的建置檔也會被擋一次。
- 守衛面(漏擋):①資料夾裡沒有 `build.gradle.kts` 或 `build.gradle` 的模組(建置檔另外取名)認不到;②不屬於任何模組的檔(專案根的 settings、`gradle.properties`、版本目錄)改了照舊不要求;③整個模組連建置檔一起刪掉的那次推送認不出模組;④既有的單元測試目錄判法只看路徑裡有沒有 `src/test` 相連的兩段,套件名剛好叫 `src.test` 的正式碼會被當成單元測試。四種都是照舊判不用驗、不會多擋。
- 守衛面(可繞):把真的會進 App 的資料夾寫進 `non_app_dirs` 就不用驗,而且這個鍵的改動不觸發重驗;它在差異裡看得到,交給代碼審(工具的威脅模型不防刻意偽造)。
- 守衛面(規則檢查):提醒行只講「沒跑的命令沒檢查這些檔」,同一支檔可能已經被另一條帶佔位的命令查過;這行不說那些檔完全沒被檢查,措辭要照〈做法〉寫的「沒被這幾條命令檢查」。
- 成本:實機驗收那道只在有檔落在兩個清單外時才問 git(一次 `ls-tree`,只查候選路徑;候選超過 1000 個才列整棵樹),吃這道閘既有的截止時間;規則檢查那道只在有沒帶佔位的命令時才問。
- 已排除:金流:只讀 git 樹與設定,不碰金額與交易。
- 已排除:對外送出:只讀 git 樹與設定,不送出任何東西。
- 已排除:不可逆:不寫任何檔、不改任何紀錄,只改判定結果與印出的話。
REVISIT:2027-03-14 看治理帳裡實機驗收因「驗收設定沒涵蓋」擋下的次數、之後補設定還是略過;照 RETIRE-IF 判要不要改回提醒;順便看漏擋②③有沒有人踩到,要不要補
REVISIT:[when-status:Issues/多模組專案只能設一條測試指令=done][by:2027-03-14] 確認依模組選測試任務用的是這次抽出的共用認法,沒有另寫一套

## 實作紀錄

(實作後補)

## 審計修正紀錄

- r1(2026-12-14,4 席):30 條/blocking 14/規則檢查那一半從命令字面猜掃哪些模組被三席打穿、又牴觸新增告警閘 S1,整個換成「結論不變、推送時多印一行提醒」(使用者裁);`non_app_dirs` 也不算進指紋(原本只拿掉比對、補鍵會讓已驗紀錄全對不上);兩個鍵都包住時 `app_dirs` 贏,解掉只列子資料夾與 Gradle 專案放子資料夾兩種版型的死路;列樹改用既有的 `_ls_tree_items`、只查候選路徑;工作樹模式不做;同步清單補 README 與端到端驗收計劃五處。
- 卷證:`governance/review-reports/多模組設定漏列模組要講/`
