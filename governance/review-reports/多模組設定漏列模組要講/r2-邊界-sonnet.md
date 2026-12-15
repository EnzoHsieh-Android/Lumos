severity: major

我讀完整份 spec,每一節都讀過。能在臨時目錄實跑的都實跑了:從 `scripts/lumos` 載入函式、造小 git 專案、直接跑 `git ls-tree`。臨時目錄已用字面路徑刪掉。

## 逐節結論
- **名詞、問題與最小解、依據來源、範圍、不做、預期值表、回退、實務隱患、審計修正紀錄**:已讀。除下列 finding 外無問題。
- **已核對無誤的引用**:`_e2e_gate_fps`、`_e2e_gate_need`、`_e2e_gate_owners`、`_e2e_scope_hit`、`_e2e_default_excluded`、`_e2e_under`、`_ls_tree_items`、`_cl_say_lint_guard_notes`、`_lint_show` 都存在,語意跟 spec 說的相符。
- **`_e2e_canon` 的使用處**:實際用到它的只有 `_e2e_gate_need`、`_e2e_gate_fps` 兩處,加上 `_e2e_gate_full_note` 的 `_cfg`。把它換成拿掉 `non_app_dirs` 後再序列化,沒有漏處。
- **`e2e` 段的直接比較**:另一處直接比兩個 `e2e` 物件的在 `_e2e_feature_record`(spec 範圍 3 點名的那處),沒有漏列。
- **指紋雜湊**:`e2e-config` 只在 `_e2e_fingerprint` 出現一次。
- **`_e2e_gate_out` 的清理**:它已經對 reason 與 kw 統一做 `_out_clean`,所以擋下訊息裡的模組名與檔名不另需消毒,我沒有就此報 finding。
- **`_e2e_under` 的邊界**:`app2` 對 `app`、`.lumos2` 對 `.lumos` 都不會誤中。

## b1
severity: major
blocking: 是。照字面實作,依 spec 自己的補法操作後,巢狀模組會永遠安靜漏掉,等於這份計劃要消滅的缺口又出現了。
引句:「被 `non_app_dirs` 的任一項包住的不看」
- **位置**:〈做法〉實機驗收 step 2 與擋下訊息,〈預期值表〉S2、S3 的 `android` 兩列,〈實務隱患〉守衛面(誤擋)。
- **問題**:
  - `non_app_dirs` 比的是路徑前綴,「包住」就整棵子樹不看。
  - 擋下訊息叫人把「模組資料夾」加進 `non_app_dirs`。
  - 子資料夾版型下,`android/build.gradle.kts` 讓 `android` 成為模組,放在 `android/` 直下的 `android/settings.gradle.kts`、`android/gradle.properties` 都會被擋。使用者最省事的補法是 `non_app_dirs: ["android"]`,spec 自己的 S2、S3 範例就是這樣寫。
  - 補完後 `android/money/…` 這種真的會進 App 的兄弟模組,在 step 2 被「包住」直接濾掉,不再被擋,也不再被點名。S1 的集合 {`app`, `core`, `core/money`} 是同一個問題:補了 `core`,`core/money` 就跟著消音。
  - 「app_dirs 贏」只保護 `app_dirs` 列到的路徑,不保護沒列的巢狀模組。
- **佐證**:spec 的 step 2 把「被 `non_app_dirs` 的任一項包住」寫成純前綴濾除,沒有看那支檔的最近模組是不是被宣告的那個。
- **處置**:實作者要在兩條裡選一條,spec 現在沒選。
  - 讓 `non_app_dirs` 只免除「最近模組正好等於該項的檔」。
  - 或在擋下訊息與設定檢查裡,偵測 `non_app_dirs` 的項底下還有別的建置檔資料夾並提醒。

## b2
severity: minor
blocking: 否。這是新增的誤擋面,而且放行指令放不掉,但檔名須帶零寬字元,出現機率低。
引句:「檔名帶控制字元照舊在源頭擋」
- **位置**:〈做法〉step 1「檔名帶控制字元照舊在源頭擋」。
- **問題**:
  - 現況下 `_e2e_gate_need` 只有在指紋不同時才會被呼叫。純文件的 not-required 推送根本不跑 `git diff`,也不檢查檔名。
  - spec 的 `_e2e_gate_modules` 在 `_e2e_gate_fps` 裡、算指紋之前就呼叫共用的 `_e2e_gate_changed`。若檔名檢查放進這個共用函式,任何採用 E2E 的專案,只要這次改動裡有一支帶零寬連接字元的檔(例如 `docs/👨‍👩‍👧.md`),就會被「先改名再推」擋下,即使完全沒碰 Android。
  - 同理,`git diff` 失敗或逾時,過去不影響純文件推送,現在會擋。
- **佐證**:`_path_special_chars("docs/👨‍👩‍👧.md", surrogate=False)` 實跑回 True。呼叫鏈在 file: `scripts/lumos:55590`(`_e2e_gate_body` 只在 `_e2e_gate_fps` 沒提前 return 時才呼叫 `_e2e_gate_need`)。
- **處置**:spec 要寫明檔名檢查留在 `_e2e_gate_need`,或只對「已通過 step 2 濾除、準備查模組」的剩餘檔做。

## b3
severity: minor
blocking: 否。只在病態路徑或超大改動出現,而且是 fail-closed。
引句:「候選不超過 1000 個時用 `_ls_tree_items(root, rev, spec=候選)` 只查這些路徑」
- **位置**:`_gradle_build_dirs_at`,「候選不超過 1000 個」用 pathspec,超過才列整棵樹。
- **問題**:
  - 上限是數量,不是位元組。一支 480 層深的檔(路徑約 2.9KB)產生 960 個候選,沒超過 1000 個,但參數總長 1.4MB,超過 ARG_MAX。
  - `_lens_git` 把 OSError 吞成 None,於是被判成「查不出…(git 失敗或逾時)」並擋下。訊息誤導,而 spec 說放行指令放不掉,只能整道略過。
  - 超過 1000 個候選時退回列整棵樹,成本跟整個 repo 的檔數成正比,不是跟改動成正比。一次改動只要碰到約 500 個資料夾(套件改名這類)就會整棵列。
- **佐證**:
  - 實測 `git --literal-pathspecs ls-tree -r -z --full-tree HEAD -- <960 個候選>` 丟出 `OSError: [Errno 7] Argument list too long`,`getconf ARG_MAX` 是 1048576。
  - `_lens_git` 把 OSError 吞成 None 的寫法在 file: `scripts/lumos:81131`。
- **處置**:改成依位元組總長與數量一起分批,或改用 `cat-file --batch-check` 走標準輸入。
- **另一個小項**:`ls-tree -r` 配 pathspec 時,若有名叫 `build.gradle.kts` 的資料夾,會回 `core/build.gradle.kts/x`。spec 沒規定要逐項比對完整路徑與模式(符號連結、子模組也會被算成建置檔),實作者要自己決定。

## b4
severity: minor
blocking: 否。spec 已承認要補,只是現況沒接線。
引句:「實作時核對那支函式在這幾條路都被呼叫;沒被呼叫的那條路補上」
- **位置**:〈做法〉規則檢查「推送摘要」那條,與預期值表 S5 第三列(blocked 時提醒行照印)。
- **問題**:
  - `_cl_say_lint_guard_notes` 全檔只有一個呼叫點,在 `_cl_say_ok_extras`(放行路徑)。擋下走的是 `_cl_say_lint_block`,不經過這支函式。S5 第三列所說的「blocked 仍印提醒行」,現況做不到。
  - spec 只寫「實作時核對…沒被呼叫的那條路補上」,沒說印到 stdout 還是 stderr。
  - 背景描述有一處與現況不符:「結論乾淨時那一整行不含提醒字樣」只對 `clean` 成立。全部命令都沒帶佔位時狀態是 `not-checked`,`_cl_say_lint_ok` 已經用「提醒:」開頭並含「N 條命令沒有檔案清單佔位」。那種情況新加的一行會跟既有那行重複。
- **佐證**:
  - file: `scripts/lumos:98690` 是唯一呼叫點。
  - file: `scripts/lumos:98605` 是 `_cl_say_lint_block`。
  - file: `scripts/lumos:98731` 的 `_pre = "提醒:" if _st in ("env-unavailable", "not-checked")`。
- **處置**:把「擋下路徑要補呼叫、not-checked 時不重複印」寫進做法,不要留到實作時核對。

## b5
severity: minor
blocking: 否。出現機率極低,但一旦發生就沒有補救出口。
引句:「格式檢查同 `exclude` 的路徑規則」
- **位置**:擋下訊息要人把資料夾加進 `app_dirs` 或 `non_app_dirs`,以及範圍 2 的路徑規則。
- **問題**:
  - 資料夾名含 `[`、`*`、`?`、反斜線時,`_e2e_relpath_err` 會拒收。這種模組永遠擋下,兩個鍵都寫不進去,只剩整道略過。
  - 名稱頭尾帶空白的資料夾(如 `money `),驗證通過,但 `_e2e_norm` 會 `strip()`,比對對不到真正的資料夾,擋下訊息叫人補了也沒用。
  - 路徑超過 `E2E_PATH_DEPTH_MAX`(64 層)的模組同樣寫不進去。
- **佐證**:`_e2e_relpath_err("feature[beta]")` 與 `("a*b")` 實跑都回錯誤。`("money ")` 回 None,但 `_e2e_norm("money ")` 變成 `money`。
- **處置**:spec 要寫明這些模組怎麼處理,例如擋下訊息偵測到寫不進去時改講整道略過,或擴充鍵的語意。

## b6
severity: minor
blocking: 否。
引句:「收集 `rels` 每支檔的所有上層資料夾(去重、不含專案根)」
- **位置**:`_gradle_build_dirs_at`「收集每支檔的所有上層資料夾(去重)」,與 `_gradle_module_of` 的逐層往上。
- **問題**:
  - spec 沒有限制祖先列舉的總量。巢狀很深的路徑,逐層組出所有祖先字串是平方成本。現有的 `_e2e_prefixes`(file: `scripts/lumos:53985`)正是為了避開這件事才只切前 maxd 段。
  - 實測一支 20000 層、路徑 40KB 的檔,祖先集合吃約 384MB。
  - 規則檢查那半的 `report_only_files`,spec 只說「去重、保持順序」,沒指定用 `dict.fromkeys`。上萬支檔時若用 list 的 `in` 去重是平方。
  - 規則檢查那半的 `剩餘時間` 在 `deadline=None` 時沒有定義。`_git_timeout(None)` 回的是上限秒數,而不是用完。
- **佐證**:`python3.14` 實測 20000 層路徑的祖先集合,0.44 秒、384MB。
- **處置**:加一個層數或總長的上限(超過就不查模組、照 b3 的 fail-closed 走),並寫明去重的資料結構。

## 圖譜鏡頭
- **`Systems/android-e2e-acceptance`、`Systems/pitfalls-lint-adapter`**:不破壞它們宣稱的行為與合約。兩篇各掛 0 條合約,spec 只新增 WHY,不改既有判定的結論或回傳碼。
- **不影響的理由**:`pitfalls-lint-adapter` 的結論不變、只多印一行,`_lint_new_classify` 不動。
- **仍受影響之處**:`android-e2e-acceptance` 的「只改設定也要驗」(指紋接整個 e2e 段雜湊)被刻意改成不含 `non_app_dirs`,spec 已寫明並給了 S4 條款。這是 b1 以外的合約變動,現況合理。
- **`Systems/gradle模組認法`**:是新開節點,不是缺連結的錯字。

最嚴重 severity 是 major,blocking 共 1 條(b1)。
