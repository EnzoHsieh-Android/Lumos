severity: major
我讀完整份 spec,逐條對過 `scripts/lumos` 與 `scripts/hooks/pre-push`,結論是有 5 條 major、3 條 minor。我沒有建任何實驗 repo,只讀程式碼,結尾已刪自己那層目錄。

1. **S1 的 rc 3 情境跑不出來。**
severity: major
   blocking: 是,條款照字面寫出來的測試會紅,因為預期值本身不成立。
   - 段落:〈驗收條款〉S1、〈預期值表〉第 2 列。
   - 重現:宣告 csharp-xunit,範圍只改 `Svc/Foo.cs`,PATH 沒有 ast-grep,跑 `choice-points`。
   - 走到的段:`_choice_compute` 先呼叫 `_choice_changed`,範圍裡沒有 `.kt` 增行就直接回,不跑 ast-grep。
   - 壞在哪:不會丟 `_ChoiceNoTool`,所以回 rc 0,不是 rc 3。要得到 rc 3,範圍必須同時含 `.kt` 增行。
   - 引句:「ast-grep 不在時也 應 先印這行再回 rc 3」
   - file: `scripts/lumos:81731`(`cmd_choice_points`)、`_choice_compute` docstring 寫明「沒有改到的 .kt 正式碼時不跑 ast-grep」。
   - 預期值表第 2 列的來源「前掃:提早結束會略過統計行之後的輸出」也錯,`.cs`-only 根本沒有提早結束。

2. **「沒看的檔」的計法跟 `--name-status` 對不上。**
severity: major
   blocking: 是,選擇點的口徑「有增行」用 `--name-status` 判不出來,實作者必須自己選別的 git 輸出,spec 沒講。
   - 段落:〈效能〉與〈用詞〉「選擇點」那條。
   - 問題一:`--name-status` 只給狀態碼,不給增刪行數。
     - 純改名(R100 `Foo.cs` 到 `Bar.cs`)沒有增行,卻會被算進「沒看」。
     - 只刪檔(D)也沒有增行。
     - 要判「有增行」得用 `--numstat`,或沿用 `_kt_sit_hunks` 那種解析。
   - 問題二:spec 沒規定 `-z` 與 `core.quotePath=false`。
     - 檔名含中文、空白、換行時,git 預設會輸出 `"\346\234\215.cs"` 這種帶引號的字串,副檔名比對就落空,`.cs` 被靜默漏掉。
     - 既有的 `_lint_new_changed_files` 與 `_tg_changes` 都用 `-z`,spec 沒要求沿用。
   - 引句:「共用判斷每道多跑一次 git diff 名單(`--name-status`),只讀檔名不讀內容」
   - file: `scripts/lumos:46533`(`_lint_new_changed_files`,`-c core.quotePath=false … -z`)。
   - file: `scripts/lumos:43512`(`_kt_sit_hunks`,檔名含引號或換行就丟 `_KtSitUnverifiable`)。
   - 順帶:二進位檔的 numstat 是 `-`,spec 沒講怎麼算。

3. **測試檔的判法在兩道之間不一致,`Tests/` 目錄與 `X.Tests/` 專案目錄會被判錯。**
severity: major
   blocking: 是,同一支檔在同一份輸出裡,選擇點算它「測試」、作弊比對算它「正式碼」,計數互相矛盾,S2 也沒有條款釘住。
   - 段落:〈用詞〉「沒看的檔」兩條,以及 S2。
   - 作弊比對那條規定沿用 `_rg_is_test_path`,再加 `*Tests.cs`/`*Test.cs` 檔名。
   - `_rg_is_test_path` 只認 `src/<test…>/` 這種 Android 版面,不認 C# 慣例的 `Tests/` 目錄或 `X.Tests/` 專案目錄。
   - `X.Tests/Helpers/Builder.cs` 與 `Tests/Fixture.cs` 在作弊比對這邊會算「正式碼」。
   - 選擇點那條用 `_choice_is_test`,背後的 `_testmap_is_test` 認 `(^|/)tests?/` 目錄,所以 `Tests/Fixture.cs` 算測試。但 `X.Tests/` 目錄邊界不符,同樣漏掉。
   - 結果:`Tests/Fixture.cs` 在「選擇點」被排除,在「作弊比對」被算成正式碼。
   - S2 只測 `X.Tests/FooTests.cs`,剛好靠檔名規則過關。
   - spec 沒解釋為什麼不用現成、已認得 `cs` 的 `_testmap_is_test`。
   - 引句:「測試判法沿用 `_rg_is_test_path`,再加 `*Tests.cs`/`*Test.cs` 檔名」
   - file: `scripts/lumos:55703`(`_rg_is_test_path`)、`scripts/lumos:80740`(`_choice_is_test`)。
   - file: `scripts/lumos:70015`(`_TESTMAP_EXTS` 含 `cs`)。

4. **「讀不到宣告就不判」的錯誤清單跟 `load_platforms` 的真實行為對不上。**
severity: major
   blocking: 是,S5 說「指令不出錯」,但有三條實際路徑會出錯或誤判,S5 只測了 3 種輸入。
   - 段落:〈用詞〉「測試平台宣告」、S5。
   - (a) 設定檔 JSON 壞掉不會丟錯。
     - `load_platforms` 自己吞掉例外,印一行「提醒:.lumos/config.json 讀不了」,回 csharp-xunit 預設。
     - spec 若照字面用 `load_platforms` 讀,壞 JSON 專案每次改 `.cs` 都會被唸,跟 S5 預期相反。
     - 實作者必須另寫一套 JSON 解析,spec 沒說。
   - (b) 設定檔最外層是合法 JSON 但不是物件(例如 `[]`)。
     - `cfg.get("platforms")` 會丟 `AttributeError`,spec 只寫 `ValueError`。
   - (c) `exts` 陣列含非字串元素(例如 `[1]`)。
     - `_apply_test_overrides` 的 `e.startswith` 會丟 `AttributeError`,同樣不是 `ValueError`。
   - (d) `test_profile` 寫了未知名稱(打錯字)。
     - 程式靜默改成 csharp-xunit,所以「明寫」了卻被當成宣告 C#。
   - (e) 〈用詞〉的程式語言清單漏了 `node-vitest`。
     - 它是 `TEST_PROFILES` 裡的別名,config 寫它時 `profile_name` 就是 `node-vitest`,不在清單裡,這種專案永遠不唸。
   - 引句:「設定檔不存在、存在但兩者都沒寫、或讀設定丟錯(`ValueError`、JSON 壞掉)→ 一律不判、不唸、不讓指令出錯」
   - file: `scripts/lumos:6503`(`load_platforms`)、`scripts/lumos:6451`(`_apply_test_overrides`)、`scripts/lumos:6416`(`node-vitest` 別名)。

5. **放行小結「三道合併、同一範圍只算一次」做不到,`_cl_say_ok_extras` 也拿不到範圍。**
severity: major
   blocking: 是,spec 對合併計數的說法跟三道實際範圍互相矛盾,實作者無從照著寫。
   - 段落:〈範圍〉4、〈實務隱患〉效能。
   - 三道的範圍與口徑各不相同:
     - 選擇點用 `_choice_range`,口徑是「有增行」。
     - 作弊比對用 `_tg_start` 的主線分岔點,口徑是「任何改動」。
     - 新增告警閘用 `diff_range`。
   - 一個含 `.cs` 只刪檔的推送,作弊比對算 1 支、選擇點算 0 支。
   - 範例「5 支 .cs 沒被選擇點、作弊比對、新增告警閘看過」把三個不同數字寫成一個 N。
   - `_cl_say_ok_extras(dv)` 只收 `dv`,沒有 `diff_range`、`repo_root`、`at_sha`。
     - 呼叫點在 `scripts/lumos:87273`,spec 沒講怎麼把範圍帶進去。
     - 既有慣例是用 `_codeloop_guard_verdict.last_*` 屬性暫存。
   - 另外,`_lv`(`last_lint_new`)為 None 時(閘關掉、`LUMOS_SKIP_LINT_NEW`),spec 沒講新增告警閘那一份計數怎麼算。
   - 引句:「推送判定合併三道時同一範圍只算一次」
   - file: `scripts/lumos:87494`(`_cl_say_ok_extras`)、`scripts/lumos:57294`(`_tg_start`)、`scripts/lumos:81669`(`_choice_range`)。

6. **改過的新增告警閘那一行仍然沒有「提醒」字樣,照樣會被掛鉤吞掉;S4 的「四種狀態各一」也湊不出來。**
severity: minor
   blocking: 否,有第二行「提醒:」彙總兜底,使用者不會完全看不到,只是 spec 與 S4 的承諾說得過頭。
   - 「作弊比對只看 Kotlin/Java 的改動(…;N 支 .cs 沒比)」仍掛在 `新增告警閘:沒有新增的告警(…)` 那行裡。
   - 這行不含「提醒」,過不了 `grep -E '提醒|受波及合約測試|表態閘|安全證據'`。
   - S3 斷言的是過濾前的輸出,S4 又沒列這一行,所以測試綠了,使用者還是看不到這句限定。
   - `no-config` 與 `no-files` 時 `_cl_say_lint_ok` 一字不印(`scripts/lumos:87516`)。這兩種狀態的唯一載體是新增的彙總行,S4 說的「四種狀態各一」只有 not-checked 與 env-unavailable 真的各有一行。
   - 引句:「新增告警閘那行的「作弊比對看過改動」:有沒看的檔時改成「作弊比對只看 Kotlin/Java 的改動(…;N 支 .cs 沒比)」」
   - file: `scripts/hooks/pre-push:687`(過濾樣式)。
   - 順帶:放行路徑與 `scripts/hooks/pre-push:719` 的安全證據路徑各有一條相似的 `grep -E`。S4 說「從掛鉤檔讀出那條樣式」,沒講怎麼挑對那一條。

7. **「單行不超過一百字」沒有條款釘住,設定覆蓋的副檔名也沒有長度與跳脫保護。**
severity: minor
   blocking: 否,後果只是提醒行偏長,不改判定與 rc。
   - 〈範圍〉2、3 讓多種副檔名、測試與正式碼各自計數合進同一行。
   - 宣告 node-jest(8 種副檔名)加 python、dart、swift 等多種語言時,行長沒有截斷規則。
   - 副檔名來自 `exts` 覆蓋值,可以是任意長字串或含控制字元,spec 沒提 `_kill_esc` 這類跳脫。
   - S1 到 S5 沒有任何一條驗行長。
   - 引句:「提醒行要短,單行不超過一百字」

8. **〈實務隱患〉與〈範圍〉2 對「檔名列在哪」的說法互相矛盾。**
severity: minor
   blocking: 否,不影響判定,只是實作與測試可能各讀各的。
   - 〈範圍〉2 的 `choice-points` 提醒行只有計數、沒有檔名。
   - 〈實務隱患〉卻說檔名會在 `choice-points` 的輸出列出。
   - 引句:「檔名只在 `choice-points`、`test-guard` 指令輸出列,推送小結只給計數」

**逐類實務隱患**
- **金流、對外送出、不可逆:** spec 已排除。我核對過沒有寫檔或呼叫外部服務,沒有補充。
- **空範圍、新專案首推空樹:** `_range_start_sha` 與 `_tg_read` 都認空樹,沒找到洞。
- **一支檔、上千支檔:** 輸出只給計數,效能上沒找到洞。但 `_vendored_skip` 在改動路徑含工具檔名時會逐檔跑 `git show`(`scripts/lumos:37632`),「只讀檔名不讀內容」不完全成立。⚠ 我沒量實際耗時。
- **`.cs` 放 `src/test` 或 `Tests`:** 見第 3 條。
- **只刪檔、只改名、二進位檔、檔名特殊字元:** 見第 2 條。

最嚴重 severity: major;blocking 共 5 條(第 1、2、3、4、5 條)。
