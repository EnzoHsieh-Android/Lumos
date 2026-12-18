severity: minor

整份設計我已逐節讀完。我沒有找到會讓實作者做出壞系統的洞，只有 5 條 minor。spec 引用的函式、常數和既有測試名都查到了。尚未存在、屬於本次要新增的有 `_gradle_android_evidence`、`_gradle_module_android`、`_gradle_tests_opt_hint` 和三支新測試。

## 各節結果

- 〈名詞〉〈為什麼〉〈需求原話〉〈範圍〉〈不做〉〈回退〉：已讀，無 finding。
- 〈現況〉：已讀，無 finding。
  - `_gradle_blocked_tasks` 只有一個呼叫端，是 `_situation_rule_android_cmd_problem`，其行為與 spec 描述一致。
  - 那支函式有兩個呼叫端（`_situation_rule_platform_for`、`_choice_kill_precheck`），也與 spec 一致。
  - 基準不綠的結果列只有兩處組出來，與 spec 一致。
  - 資料夾不存在時回空清單、不擋，也已實測成立。
- 〈做法〉：見 b1、b2、b3、b4。
- 〈驗收條款〉〈預期值表〉：見 b5。
- 〈同步清單〉〈實務隱患〉：已讀，無 finding，風險類見文末。
- 交叉引用：`Projects/` 與 `Systems/` 下被連結的筆記都存在。

## Findings

### b1：事後翻譯找兩行的規格沒寫「逐行、錨定行首」，最自然的寫法有二次方陷阱
severity: minor
blocking: 否。只有惡意輸出才觸發，輸出有 256KB 上限，而且不影響判定與離開碼。
- spec 段落：〈事後翻譯〉第一點，「在輸出全文裡找相鄰的兩行」。S4 沒有任何大輸入或病態輸入的列。
- 問題：我寫了兩個符合 spec 描述的正則原型，對 256KB（程式碼的輸出上限）的病態輸入量時間，差距很大。
  - 沒有 `^` 錨定的版本 `Problem configuring task (.+?) from command line\.\r?\n> Unknown…`：輸入是同一行重複 `Problem configuring task `，耗時 11.1 秒。
  - 加 `^` 並用 `re.M` 的版本：同一輸入耗時 0.003 秒；50MB 同型輸入耗時 0.65 秒。
  - 沒有 `^` 的版本若放進第二處結果列（`_kill_merge_emit`，每條配方各算一次），會乘上配方數。
  - 若用 `\s*` 連接兩行，還會把 S4「隔了空行 → 空字串」那一列做錯。
- 證據：
  - 輸出被 `_kill_run` 用 `_kill_cap` 限在 256KB，所以不會出現數十 MB。
  - file: `scripts/lumos:34327`（`_KILL_OUT_CAP = 256 * 1024`）。
  - file: `scripts/lumos:33162`（`_kill_fail_excerpt` 現有做法是 `split("\n")` 加 `rstrip("\r")`）。
- 建議：spec 寫明用逐行比對（沿用 `_kill_fail_excerpt` 的切法），並補一列病態輸入。

### b2：Gradle 開 rich 主控台時，第二行會被色碼夾住，翻譯靜默不觸發
severity: minor
blocking: 否。退回改之前的行為，spec 自己也承認這個退路。
- spec 段落：〈事後翻譯〉第一點（只提到行尾 `\r`）；〈實務隱患〉說對不上字樣時會退回舊行為。
- 問題：我用 Gradle 8.13 實測 `--console=rich`，第一行不變，第二行變成 `^[[33m> ^[[39mUnknown command-line option '--tests'.`。
  - 專案若在 `gradle.properties` 設 `org.gradle.console=rich`，即使輸出寫進檔案也可能這樣；我只實測了命令列旗標，沒測 properties 檔。
  - 這時翻譯永遠不出現。
  - S4 沒有 ANSI 這一列，spec 也沒說要先剝色碼，或明講「不處理」。
- 證據：
  - 預設（non-tty）輸出：兩行相鄰、乾淨，`Problem configuring task :feature:checkout:impl:test from command line.` 後面緊接 `> Unknown command-line option '--tests'.`。
  - `--console=rich` 的輸出如上，該行 `> ` 被色碼包住。
- 建議：先剝 ANSI 再比對，或把「rich 模式不翻」寫進〈實務隱患〉。

### b3：模組名含空白或中文時，旁證永遠用不上（含給了 `module_dir`）
severity: minor
blocking: 否。失敗時由翻譯句補上，spec 沒承諾這種名字會被事前擋。
- spec 段落：〈做法〉旁證第三點（改問 `_gradle_module_android`）；預期值表 S2 第 7 列（給 `module_dir` 就看那個資料夾）。
- 問題：`<模組>:test` 這個分支要先過 `_gradle_test_module`，它用 `_SR_MODULE_PART = [A-Za-z0-9_.-]+` 拆模組各段。含空白或中文的段拆不出來，`parts` 是 None。
  - 這時連資料夾真的有旁證、也給了 `module_dir`，都不會擋。
  - S2 沒有這類列，S2 第 7 列「給了 `module_dir` 就擋」對這類名字不成立。
- 證據：我實測 `_gradle_blocked_tasks([":模 組:test"], root, module_dir=<有 com.android.library 的資料夾>)` 回 `[]`，`:模組:test` 也回 `[]`。
- 建議：在 S2 補一列並明講「判不出就靠事後翻譯」，或在〈不做〉註明。

### b4：翻譯句不限任務名，而句子字面只講 test
severity: minor
blocking: 否。回報裡有點出實際任務名，不影響判定。
- spec 段落：〈事後翻譯〉第一點。
  - `<任務>` 取 `Problem configuring task <任務> from command line.` 的任何值。
  - 句子寫「Android 模組的 test 與跨平台模組的彙總測試任務都不收」，並建議改 `test<Variant>UnitTest`。
- 問題：`./gradlew :app:check --tests x` 這類指令也會印同一對相鄰兩行，翻譯句會把 `:app:check` 說成 test 任務。S4 沒有限制任務名形狀的列。
- 建議：任務路徑最後一段限定為 `test` 才給這句；其他任務給一句較泛的話，或不翻。

### b5：S10（手驗）照 spec 現寫的步驟做不出來
severity: minor
blocking: 否。只影響驗收能不能由別人重做，不影響設計本身。
- spec 段落：〈驗收條款〉S10、預期值表 S10 各列、S11。
- 問題：
  - 缺設定與配方。實驗專案目前沒有 `.lumos/config.json`，也沒有殺傷力配方、綁定測試，spec 沒寫這些要放什麼。
    - 證據：實驗專案根目錄只有 `.git`、`.gitignore`、`.gradle`、`.kotlin` 這幾個點檔，沒有 `.lumos`，`git status` 乾淨。
  - 實驗專案不准改，只有第 3 列明說用「複本」，其餘列要在原專案跑殺傷力（會建設定、建工作樹）。
  - 沒說用哪條指令。第 1、3 列問「事前檢查」，第 2、6、7 列跑「殺傷力驗證」。`guard kill` 不經事前檢查，`choice-kill` 與 `situation-rule` 才經過，所以步驟得分開寫。
  - 第 3 列「放一支清單檔」若不提交，會先被「工作目錄有未提交改動」拒絕。
    - 證據：file: `scripts/lumos:95792`、`_situation_rule_clean_platform`（`_situation_rule_dirty` 排在 `_situation_rule_platform` 之前，我讀程式碼推得，沒實跑）。
    - 結果：事前檢查根本跑不到。
  - S11 的「搜一次」沒給搜尋詞。我搜 `不收 --tests` 找到 `README.md`、`README.en.md`、`skills/` 下至少三個檔，但這個詞組本身就是 spec 隱含的。
- 建議：補一段「建複本 → 寫 config → 提交 → 指令清單」的具體步驟，並把每一列對到指令。

## 照你列的輸入逐一套過，沒壞的

- 符號連結、一般檔／壞連結的模組資料夾：
  - 模組資料夾是指到 repo 外的符號連結時，現有建置檔讀取已跟著連結（讀到 1 份），所以旁證「跟著符號連結看」與現況一致。
  - 壞連結讀到 0 份，不擋。
  - 沒有破壞既有行為。
- 大小寫不分的檔案系統（macOS）：
  - 列 `src` 用 scandir，拿到磁碟上的實際名字，`src/androidtest` 不會被當成 `androidTest`，S1 第 7 列在兩種檔案系統上都成立。
  - 但 `src/main/AndroidManifest.xml` 與 `src/main/res` 用 `is_file/is_dir` 直接查，小寫的 `androidmanifest.xml` 或 `RES` 在 macOS 上會被當成旁證，Linux 上不會。
  - 跟上面不一致，只影響跨平台測試要不要造這種列，沒有 spec 列這種輸入，我不另開 finding。
- 其他邊界：
  - `module_dir` 不存在或是一般檔：回空清單、不擋、不崩。
  - `src` 底下一萬個資料夾：只對名字吻合的才查是否為資料夾，成本是一次列目錄，可忽略。
- 任務名含控制字元：
  - Gradle 專案名不准某些符號，但沒禁控制字元，所以只有惡意 repo 才印得出來，用單元測試直接餵字串即可造。
  - `_kill_esc` 加截 60 字沿用現有寫法，沒有新問題。

## 固定席節點判讀

- ‹Systems/guard-kill›：兩條 INVARIANT 都不影響。
  - rc 優先序（`t_guard_kill_rc_precedence`）：這份設計只改說明欄文字和一行 stderr，不改判定與離開碼。
  - `--json` stdout 純度（`t_guard_kill_json_purity`）：翻譯句只進 JSON 字串欄位，合併補充句走 stderr。
- ‹Systems/棧別提問表態閘›：不影響。
  - 第 102 行寫「Android 任務檢查讀那個模組資料夾的建置檔」。
  - 這份設計是在原本的建置檔判斷之外再加一個「或」，只會多擋，不放寬既有的擋，也不改模組分組。
- ‹Systems/gradle模組認法›：不影響。
  - 它管模組歸屬。
  - 這份設計只新增判 Android 的函式，不動歸屬判斷。

## 實務隱患鏡頭

- 併發：無。事前檢查只讀檔案系統、不寫檔。
- 效能：事前檢查只多一次列 `src` 目錄，成本小。翻譯那一步的正則若沒錨定行首會有二次方問題，見 b1。
- 資源：無新增。輸出本來就限 256KB。
- 回滾：整個提交 revert 就好，spec 說只多接自由文字，我查過沒有程式讀取 `baseline 非綠` 的完整字串（只有測試用 `in` 判斷）。
- 誤擋無放行開關：spec 已承認，並綁了 `REVISIT:2027-03-31`。
  - 純 JVM 模組若有 `src/main/res` 資料夾會被誤擋，而且只能改名字才能繞過，我不另開 finding。
  - 建議把撤除條件寫成「每一種旁證一個回報就拿掉」，spec 的 RETIRE-IF 已有這句。
- 資安：翻譯句內容來自測試輸出，經 `_kill_esc` 且截 60 字，沿用現有跳脫，已讀無 finding。

總結：最嚴重 severity 是 minor，blocking 共 0 條（b1～b5 全為 minor、blocking 否）。臨時目錄已用字面指令刪除。
