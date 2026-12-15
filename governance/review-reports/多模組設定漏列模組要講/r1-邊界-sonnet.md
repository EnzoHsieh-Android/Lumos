severity: major

以下為逐條 finding。實驗只用 python 的 `shlex` 與 `re` 對命令字串切詞,沒有動 repo。

### b1
severity: major
blocking: 是。不改的話,Gradle 路徑寫法(`:app:detekt`)的命令永遠被判成點到所有模組,這道新規則在最典型的輸入上整個失效。

範圍 5 第 1 步的規則是「每個詞再照 `=`、`,`、`;`、`:` 切成小段」,「去完變成空字串」就當專案根。照字面切,`./gradlew :app:detekt` 會得到 `['', 'app', 'detekt']`,開頭多出一個空字串。這個空字串被當成專案根,包住所有模組,所以這條命令被判成「點到全部模組」,任何模組的改動都判 clean。

同樣的空段還會出現在:
- `--input=app/src,`(結尾逗號)切出 `['--input','app/src','']`。
- 任何前導或結尾的分隔符。

spec 的預期值表只測了 `detekt --input .`,沒有測帶空段的輸入。spec 沒說要先丟掉空段。照字面實作,S5 在 Gradle 冒號寫法下恆為 clean。

引句:「小段是 `.` 或去完變成空字串時當成專案根(包住所有模組)」
file: `scripts/lumos:89920` 的 `_gradle_module_candidate` 與 spec 引用的 `:a:b` 寫法同源。工具自己就用冒號路徑表示模組,所以命令裡出現 `:app:` 是預期輸入。

### b2
severity: major
blocking: 是。`app_dirs` 只列模組的子資料夾(例如 `app/src/main`,很常見的寫法)時,實機驗收這一半會每次改版號都擋,而且訊息給的逃生門走不通。

範圍 3 與做法第 2 步是逐檔判斷「被 `app_dirs` 包住」。`app_dirs=["app/src/main"]` 時,`app/build.gradle.kts` 或 `app/src/debug/X.kt` 不被包住,第 3 步用建置檔往上找會認出模組 `app`,於是擋下,原因寫「驗收設定沒涵蓋 app」。

訊息建議「不進 App 的加進 non_app_dirs」。但範圍 2 與預期值表第 3 條規定 `non_app_dirs=["app"]` 跟 `app_dirs=["app/src/main"]` 互相包住,報「重疊」。所以對這個模組,兩條規則給出互相矛盾的答案:

- 規則 3 擋下並建議列入 `non_app_dirs`。
- 規則 2 又不准列入。

使用者唯一走得通的是 `app` 列進 `app_dirs`(改變指紋範圍並重驗),或把單支檔寫進 `non_app_dirs`。spec 沒有定義「模組被部分涵蓋」。

規則檢查那一半對同樣輸入答案相反:命令點到 `app/src/main/java`,小段在模組底下,整個 `app` 都算點到,改 `app/src/debug` 判 clean。同形輸入在兩道閘的結論不同。

引句:「被 `app_dirs` 包住的(含被 `exclude` 扣掉的:那是設定明寫的)」
引句:「不進 App 的(效能測試、建置邏輯)加進 e2e.non_app_dirs」
file: `scripts/lumos:53961` 的 `_e2e_scope_hit` 用 `_e2e_under` 做整段字串前綴比對,所以 `app/build.gradle.kts` 不在 `app/src/main` 之下,確認 spec 的 step 2 不會把它濾掉。

### b3
severity: major
blocking: 是。「點到的模組」把命令裡每個路徑形詞都算掃描目標,常見命令寫法會讓這道規則漏判,而規則本身沒把它列為已知限制。

範圍 5 第 2 步的「點到」不分這個詞是掃描目標,還是設定檔、基準檔、輸出檔。下列輸入都會多點到一個模組,把真正沒掃的模組蓋掉:

- `detekt --input app/src --baseline money/detekt-baseline.xml`:`money/...` 在模組 `money` 底下,`money` 算點到,改 `money` 判 clean(實切詞確認是獨立的詞 `money/baseline.xml`)。
- `detekt --input app/src | tee money/out.txt`,或重導向到某模組底下的報告檔。
- `cd app && detekt .`:`.` 被當專案根,包住所有模組,但實際只掃 `app`。
- `--config app/detekt.yml`,設定檔放在模組裡。

另有兩個形狀會讓規則「看不到」,同樣漏判:
- Gradle 巢狀模組 `:feature:home:detekt` 被切成 `feature`、`home`、`detekt`,對不到 `feature/home` 這個資料夾。
- `:core:detekt` 只掃 core,但規則 2 說「小段包住模組時底下模組都算點到」,所以 `core/money` 也被算進去。

實務隱患節只寫了「包在腳本檔裡、用變數組出來的路徑看不到」,沒涵蓋這幾種。

引句:「跟任一小段相同、或包住任一小段的那些資料夾(小段在模組底下)」
file: 沒有對應的現有程式可借;`scripts/lumos:50509` 的 `_lint_new_cmd_targets` 只給出 (命令, 檔清單),命令字串本身沒有區分哪個詞是掃描目標。

### b4
severity: minor
blocking: 否。誤判方向是多報 not-checked,不會漏擋,而且 `not-checked` 在 `_lint_new_classify` 不阻擋推送。

命令裡的詞剛好跟模組資料夾同名時,會被當成點到該模組。例如專案有自訂 lint 規則模組 `lint`,命令 `./gradlew lint` 的詞 `lint` 等於模組資料夾 `lint`,於是這條原本是整專案的命令變成只點到 `lint`。改 `app` 的檔就被判 not-checked,原因要使用者改成檔案清單佔位,但 Gradle 整專案命令不能這樣改。同理 `config`、`tools`、`detekt` 這類資料夾名。預期值表沒有「詞撞名」的列。

引句:「點到的模組是空的 → 這條看不出掃哪裡,略過(整專案任務)」
file: `scripts/lumos:50937` 的 `_lint_new_classify` 在 `report_only`、`uncovered` 這幾格都用 `_LINT_WT_DELIBERATE`,not-checked 不進 blocked 分支。

### b5
severity: minor
⚠
blocking: 否。只有極深路徑加上大量檔案才會顯現;我沒有實測 spec 的實作,所以標 ⚠。

範本函式 `_gradle_module_of` 是「從 `rel` 的上一層開始逐層往上」,spec 沒有限制層數,也沒有說用切字串或集合查表。若逐層切字串,每支檔的成本是層數乘路徑長度。專案其他地方(`_e2e_prefixes`、`E2E_PATH_DEPTH_MAX`)已經因為「深一萬層」被前幾輪審查點過成本。一次改上萬支深層檔時,這支純 Python 迴圈沒有像 `_e2e_gate_owners` 那樣每 1000 支查截止時間,spec 也沒寫要查。

引句:「從 `rel` 的上一層開始逐層往上,第一個在 `build_dirs` 裡的資料夾就是模組,回它的相對路徑」
file: `scripts/lumos:55162`(`_e2e_gate_need`)附近的 `_e2e_gate_owners` 每 1000 支呼叫 `_secev_deadline_check`;spec 新增的逐檔迴圈沒有對應。

### b6
severity: minor
blocking: 否。模組整個被刪的情境,原本就判不用驗,spec 沒讓它變差,只是沒講。

做法第 3 步用被推送提交的樹找建置檔。整個模組被刪、或建置檔被搬走的那次提交,被刪檔案在被推送提交的樹裡往上找不到建置檔,模組是 None,規則「沒有模組的略過」就把它們全部放過。結果:刪掉一個沒列進設定的模組,仍判 not-required。

改名(`--no-renames`)則是被刪的舊路徑略過、新路徑被當新模組擋一次,行為不對稱。

引句:「逐檔用 `_gradle_module_of` 找模組,沒有模組的略過」
file: `scripts/lumos:55162` 的 `_e2e_gate_need` 內 `git diff --name-only -z --no-renames` 會把被刪的檔列進來。

### b7
severity: minor
blocking: 否。

`_gradle_build_dirs_at` 另寫一支 `git ls-tree -r --name-only -z <rev>`,沒有 `--full-tree`;若 repo 根與 git 根不同(子資料夾),輸出路徑相對 cwd,跟 `git diff --name-only`(相對 git 根)不一致,會整批認不出模組、靜默放過。此外專案已有共用的列樹解析,先前審查已點過「不另寫 ls-tree」。

引句:「一次 `git ls-tree -r --name-only -z <rev>` 列出整棵樹」
file: `scripts/lumos:53936` 附近的 `_ls_tree_items` 與 `scripts/lumos:56553` 的 `_nodehome_list` 都帶 `--full-tree`,且 `_nodehome_list` 回 NFC 路徑,spec 的新函式兩者都沒沿用。

### b8
severity: minor
blocking: 否。

做法第 2 步無條件濾掉 `_e2e_default_excluded`,但既有 `_e2e_scope_hit` 只在 `exclude` 沒寫時才套用這個預設。設了 `exclude` 而沒列 `src/test` 的專案,`app/src/test/A.kt` 在指紋範圍內(要驗),`money/src/test/MTest.kt` 卻被新規則濾掉。兩個模組的同一類檔案處理不同。

另外 `_e2e_default_excluded` 只看「路徑任何位置有 `src` 緊接 `test`」。實測 `money/src/main/kotlin/src/test/A.kt`(套件名叫 `src.test`)回傳 True,這支正式碼檔會被當單元測試放過。這是既有行為,但新規則讓它第一次變成未涵蓋模組的洞。

引句:「單元測試目錄(`_e2e_default_excluded`)、`.lumos/` 底下的」
file: `scripts/lumos:53944` 的 `_e2e_default_excluded` 用 `any(parts[i]=="src" and parts[i+1] in ("test","androidTest"))`;`scripts/lumos:53961` 的 `_e2e_scope_hit` 用 `"exclude" not in e2e` 才呼叫它。

### b9
severity: minor
blocking: 否。

「模組」定義是整棵樹裡任何有建置檔的資料夾,不看是否真的在 settings 裡。範例專案、測試夾具、vendored 的第三方資料夾(例如 `docs/sample/build.gradle`)只要有建置檔,改到就被擋,逃生門只有列進 `non_app_dirs`。實務隱患節的誤擋只列了效能測試模組、`buildSrc/`,沒寫這類。

引句:「一支檔的模組 = 從它所在資料夾往上找,最近一層有建置檔的資料夾」
file: `scripts/lumos:89920` 的 `_gradle_module_candidate` 只用在寫錯誤提示,誤判成本低;spec 把它升級成擋下判據,成本不同。

### 其餘各節
- 名詞、問題與最小解、依據來源、不做、回退、範圍 4 與 6:已讀,無 finding。範圍 6 與 `scripts/templates/android-e2e-run.sh:261,363-364` 的 `gradle_modules`、`apps`、`loose` 核對一致,`apps` 只被那三行使用。
- 遇到的怪輸入與結果:
  - 沒有任何模組的專案:`build_dirs` 空,回 None,不擋,結果對。
  - 空白、中文或點的資料夾名:`-z` 輸出不加引號,兩半都能認;但 NFC 與 NFD 的比對規則沒寫(命令字面對 git 樹),屬 b7 同類。
  - Windows 反斜線:設定檔路徑已被 `_e2e_relpath_err` 擋;命令字串裡 `shlex` 會把反斜線當跳脫,命令字面點不到模組、略過,結果是漏判。
  - 單純改非 Android 或 Maven 專案:spec 「不做」已排除,行為一致。
  - 命令的引號不成對:`shlex.split` 丟例外,spec 明寫「切不動就略過」,一致。

總結:這輪最高等級是 major,blocking 共 3 條
