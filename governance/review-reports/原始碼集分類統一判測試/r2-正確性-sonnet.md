severity: minor

整份我都重審了,只有 8 條 minor 的精度與漏列問題。

**實算結果**
- 我照 spec 文字把名字規則三支函式、`_scan_test_path`、`scan_ok`、新的 `_nodehome_layout` 第二格和 `_nodehome_in_stack_test_dir`、`_e2e_default_excluded`、`_choice_is_test` 都寫成 Python,用現行程式核對舊答案。
- S1 的 `_srcset_name_kind`、`_srcset_kind`、`_srcset_is_test_code` 各列,以及 S3 的函式層各列,跟預期值表一格都沒有不同。
- S5 的七條路徑乘四支判斷共 28 格,只有 `src/loadTest/Runner.java` 的實機驗收那一格改變,其餘 27 格跟舊答案相同。
- 版型語料:加第 28 條後,只有測試地圖一欄有 15 格答錯。總格數 222+7+28=257,「六十格收成十五格」的算式也對。
- 用 20 萬個隨機名字比對,順序 1 或 2 認的集合跟 `_SRCSET_TEST_NAME_RE` 完全一致,沒有差異。`\w` 會認 `testDémo` 這類 Unicode 或底線名字,無害,不算 finding。
- 我把改動套進主程式副本,在暫存 git 專案實跑 `_pitfall_diff_collect`。
  - 改 `commonTest` 的提交:`situation_segments` 為空,`stack_questions` 為空。
  - 改 `commonMain` 的對照提交:兩者照舊都有。
  - 改之前 `commonTest` 那個提交的 `stack_questions` 是 `['kt']`、`situation_segments` 有那支檔,所以新舊差異屬實。
- 「不帶版面資訊的呼叫端答案不變」成立:`_is_code_file` 呼叫 `_nodehome_is_test(path)` 時沒帶版面,新旁證條件在空版面下為假。
- 「`_stack_changed_ok` 不改所以送檢範圍不變」成立:新增告警閘只呼叫 `_stack_changed_ok`(`scripts/lumos:51701`、`:55288`)。
- 「測試棧對照表的名字都被名字規則認成測試」成立:只有 `kotlin-junit` 與 `java-junit` 兩棧限 `src/`,名字是 `test`、`androidTest`。
- 「九處」可對上:現有 `_PITFALL_DIFF_TEST_PAT` 的直接使用點是 7560(經別名)、49268、49280、49438、49872、81551、81561、81568、84708,共九處。

**逐條 finding**

**2zq1**
severity: minor
blocking: 否。實作者照 S6 的表寫成純文字搜尋會立刻紅,改成語法樹或字界即可,不會做出壞系統。
引句:「`_TEST_PAT` 與 `_CHOICE_COV_TEST_SRCSET_RE` 兩個名字在原始碼裡搜不到」
- S6 表格這句寫的是文字搜尋,但 `_TEST_PAT` 是 `_PITFALL_DIFF_TEST_PAT` 的子字串,逐字搜尋永遠搜得到,守衛永遠紅。
- 同一格開頭說「用語法樹走」,但這句沒說。要寫明「語法樹的名字節點」或「字界比對」。
file: `scripts/lumos:7560` 現有唯一獨立的 `_TEST_PAT` 使用點;`grep -c "_TEST_PAT" scripts/lumos` 為 16,其餘 15 筆全是 `_PITFALL_DIFF_TEST_PAT` 或註解。

**2zq2**
severity: minor
blocking: 否。多出來的消費者只會多跳測試檔,方向跟本案一致,但現況表與〈逐個呼叫點〉沒列到,也沒有測試釘它。
引句:「風險掃描、棧別題、情境題、決策列、角色鏡頭、架構對齊、不可逆提示、新增告警閘的送檢範圍」
- `_kt_sit_path_ok` 還有兩個沒列進現況表的消費者,本體改成 `_scan_test_path` 後行為會變。
  - 派工鏡頭的外部碼表補選:`_lens_changed_lines` 用它過濾改動行。改 `commonTest` 的 Kotlin 檔以後,補選看不到那些行。
  - 型錄自檢反查(`check.py`)。
- 〈同步清單〉沒有要更新的守檔筆記講到前者。S3 表也只驗 `_kt_sit_path_ok` 本身,沒驗 `_lens_changed_lines` 的輸出。
file: `scripts/lumos:86182` `_lens_changed_lines` 呼叫 `_kt_sit_path_ok`;`scripts/lumos:86240` 外部碼表補選用它
file: `configs/ast-grep/kotlin-android/check.py:1158` 型錄反查呼叫 `lumos._kt_sit_path_ok`

**2zq3**
severity: minor
blocking: 否。只影響副檔名大寫的 `.KT` 檔,沒有任何預期值表的列會答錯。
引句:「檔名以 `.kt` 或 `.java` 結尾(大小寫有別,跟測試防竄改的判法一致)」
- 這句的理由只對測試防竄改成立。風險掃描下游的 `_stack_key_for_file` 用小寫副檔名,所以 `app/src/commonTest/kotlin/a/T.KT` 的實算結果:`_stack_changed_ok` 為真、棧別鍵為 `kt`、`_srcset_is_test_code` 為假。
- 它仍被風險掃描當 Kotlin 正式碼出棧別題,但每支檔有家(副檔名轉小寫比)判它是測試。同一支檔兩道閘答案不同,spec 沒講。
file: `scripts/lumos:49293` `_stack_key_for_file` 取小寫副檔名
file: `scripts/lumos:82462` `_testmap_ext` 回小寫副檔名(每支檔有家走這支)

**2zq4**
severity: minor
blocking: 否。這是〈實務隱患〉的說明寫錯,實作行為不受影響。
引句:「正式的風味資料夾裡有叫 `src.test` 的套件、而且套件底下又有 `kotlin` 或 `java` 資料夾」
引句:「只有實機驗收預設排除會受影響(它不要求語言資料夾),方向是少重跑」
- 前半:`app/src/demo/kotlin/a/src/test/kotlin/X.kt` 在改之前就被 `_PITFALL_DIFF_TEST_PAT` 的 `(?:^|/)tests?/` 當測試。這不是新增的誤認,把它寫成「新版會誤認」是錯的。
- 後半(涵蓋範圍):「只有實機驗收受影響」不成立。`_choice_is_test` 與 `_nodehome_in_stack_test_dir` 都掃每一個 `src` 位置,不是由左到右認到就停。
  - 實算:`src/androidTestApp/src/main/kotlin/X.kt`,`_choice_is_test` 改之前為假、改之後為真。
  - 改後選擇點會把這個正式碼模組整個當測試跳過。
  - 例子很冷僻,但 spec 寫的「只有」是錯的。
file: `scripts/lumos:50217` `_PITFALL_DIFF_TEST_PAT` 定義
file: `scripts/lumos:95380` `_choice_is_test` 掃每個 `src` 位置

**2zq5**
severity: minor
blocking: 否。S5 靠七條路徑的表驗證,表跟實算都對得上,只是敘述句本身不成立。
引句:「當路徑不是預設版面的測試原始碼集時,改過的每支判斷 應 跟改之前答得一樣」
引句:「`_nodehome_is_test` 收 `app/src/androidTestDemo/X.kt`(沒有語言資料夾)」
- S5 的全稱句只留一個例外(實機驗收那一格),但 S3 表還有兩個「沒有語言資料夾、改前後答案不同」的列。
  - `app/src/androidTestDemo/X.kt` 每支檔有家:實算改前假、改後真。
  - `app/src/androidTestDemo/res/raw/x.json` 選擇點:實算改前假、改後真。
- 「預設版面」全文沒有定義。S3 的範圍說明把這類路徑算進「預設版面」,S5 的例外又把沒有語言資料夾的路徑當成非預設版面,兩邊互相矛盾。
- 範圍 5 若照全稱句寫成性質測試,會對這兩格紅。

**2zq6**
severity: minor
blocking: 否。跟現在 `src/test` 的待遇一致,S3 與 S8 驗的欄位也不會被影響,只是效果欄寫得比實際寬。
引句:「不掃風險型樣、不收它的改動行當棧別題的觸發行(跟現在 `src/test` 裡的檔同待遇)」
- `scan_ok` 只擋逐行的風險型樣與棧別觸發行,擋不到 lint 層。
- `_pitfall_diff_collect` 在 `added` 沒過濾測試檔的情況下,把它交給 `_lint_stacks_for_diff`。專案宣告了 `.kt` 的 lint 命令時,`commonTest` 的檔照樣被檢查工具跑、產出 claims,也照樣參與分級(`src/test` 現在也是這樣)。
- 所以 S3 的「`claims` 裡沒有這支檔」只在沒有 lint 設定的暫存專案成立。S8 的「已有工具設定」副本若宣告了 `kt` lint,`claims` 欄會帶檔名。S8 只驗情境段與棧別題,不受影響。
file: `scripts/lumos:81526` `added.setdefault(...)` 在測試檔判斷之前就收進去
file: `scripts/lumos:81612` `cmds = _lint_stacks_for_diff(added, config, repo_root)`

**2zq7**
severity: minor
blocking: 否。這是測試設計的維護成本,不影響這份的行為正確性。
引句:「`_stack_changed_ok` 的函式本體跟主線 `1e7378ab1` 那一版逐字相同(測試裡留那一版本體的雜湊)」
引句:「後一半計劃改規則包樣式時一起收」
- S4 用雜湊把 `_stack_changed_ok` 整支釘死,但〈實務隱患〉自己寫後一半計劃要動它。
- 之後任何人為了無關的原因(例如多一個簿記目錄)改這支函式,都得先改這支測試。
- 雜湊算不算 docstring 也沒講,改一句註解就會紅。
- 要釘「測試檔判斷不變」,直接斷言它對 S4 那幾條路徑的答案就夠,不必釘整支本體。
file: `scripts/lumos:80864` `_stack_changed_ok`

**2zq8**
severity: minor
blocking: 否。只有同一條路徑裡有兩組巢狀的 `src/<正式碼名>` 時才會有差,公開專案沒見過。
引句:「同一個模組的併在一起」
- 現行 `_nodehome_layout` 找到第一個 `src/main` 就 `break`。spec 只說第二格改記每個正式碼原始碼集,沒說 `break` 要不要留、是第一個還是每個。
- 實算:`a/src/commonMain/kotlin/b/src/main/X.kt` 這種巢狀路徑下,「留 break」和「不留」的結果不同。
- 這會讓 S5 的「改之前說是測試的應仍說是測試」在這類巢狀路徑上被其中一種寫法違反。
- 一般的多模組與頂層 `src` 專案(`src/app/src/main/…`)兩種寫法答案相同,旁證不會配錯模組。
file: `scripts/lumos:60703` 現行 `break` 與模組鍵 `"/".join(parts[:k + 1])`

**逐節與實務隱患**
- 名詞、為什麼、需求原話、現況、範圍、做法、不做、驗收條款、預期值表、依據來源、回退:已讀,除上列外無 finding。
- 內部交叉引用(〈名字規則〉〈逐個呼叫點〉〈同步清單〉〈實務隱患〉〈不變的幾處怎麼釘〉〈跟測試棧對照表的關係〉)目標都存在。
- 筆記十項、程式註解七處的計數對得上。
- 既有測試翻紅:除 spec 已列的三支外,我讀過下列測試,新規則下都仍成立。
  - `t_extcode_single_source`(`_kt_sit_path_ok` 仍直接呼叫 `_stack_changed_ok`)
  - `t_nodehome_stack_test_dirs_not_required` ⑤(手造 `({}, {"mod/src": exts})`,第二格仍是字典對副檔名集合)
  - 選擇點、新增告警閘、架構對齊清單、`_choice_cov_test_srcset` 等測試
- 效能:純字串運算。10 萬行的 `_stack_changed_ok` 約 1.7 秒、新增的 `_srcset_is_test_code` 約 0.19 秒。5000 層 `src` 的路徑每次約 3.7 毫秒。
- 回退/升級影響:實機驗收指紋會變一次,spec 已寫。選擇點覆蓋快取的鍵看樹內容,不受影響。
- 金流、對外送出、不可逆、併發:無,只改路徑判斷。
- 守衛面:是,放寬測試判定。誤認為測試時不留帳也不出訊息,spec 已承認,以〈實務隱患〉第一條的回頭條件處理。

**圖譜鏡頭(附到的節點清單)**
- `Systems/gradle模組認法`:不影響。名字規則是新增,這份只擴寫它。
- `Systems/pitfalls-code-loop`:不影響。「測試檔判定共用」那兩段本來就要改叫 `_scan_test_path`,spec 已列入同步。
- `Systems/每支檔有家`:不影響合約,但那條 KEY 行(「同模組 src/main 有同一種副檔名的檔」「名單從對照表推」)會被改寫。
  - spec 已列入同步,且「測試地圖自己的判定不動」仍成立。
  - 節點目前掛 0 條合約行,沒有 ★INVARIANT★ 被破壞。
- `Systems/android-e2e-acceptance`:不影響既有行為,只放寬預設排除。升級後指紋會變一次,spec 已寫入回退。
- `Systems/規格閘`:不影響。選擇點只多跳測試檔,方向是少挑。
- `Issues/各棧測試資料夾被當成要家`:不影響,「不動測試地圖的判定」仍成立。
- `Systems/doctor-irreversible-hint`:不影響。跳測試檔的範圍變寬,筆記那兩句只需補一句。
- `Systems/棧別提問表態閘`:不影響合約。`_kt_sit_path_ok` 仍是單一來源,但消費者比筆記寫的多(見 2zq2)。

最嚴重 severity: minor;blocking 共 0 條。
