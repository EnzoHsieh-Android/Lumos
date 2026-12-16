severity: major

沒有附加段的另一半:附加段有列固定席節點,逐條判如下。
- `Systems/bound-tests-gate`(合約 1 條):會受影響。設計讓 `_run_bound_tests` 與過濾探針依模組換指令,F1 與 F2 都會動到「沒 run_cmd/設定壞 → 不擋」與「綠要有證據」這兩個面。
- `Systems/guard-kill`(合約 2 條):rc 優先序不被破壞,因為新增的「多項」只是 error 列,仍落在 rc2。`--json` 純度也不被破壞,因為 `module` 欄只加在結果列。F3 與 F4 是分組與前置檢查的洞。
- `Systems/lumos-cli-lifecycle`(合約 1 條,re-inject 保留 sentinel 之外):不影響,設計不碰 CLAUDE.md 注入。
- `Systems/test-profile-multiplatform`、`Systems/gradle模組認法`、`Issues/多模組專案只能設一條測試指令`:沒有合約,只受 F5 到 F8 影響。

## F1 設定寫錯會讓整道合約測試閘安靜關掉
severity: major
blocking: 是。照字面實作,最常見的寫錯(把 `:core:money` 當鍵)會讓全部合約測試不跑,而且不擋推送,這是安靜漏跑。

- spec 段落:〈設定與載入〉格式檢查丟 `ValueError`、「各入口照『設定錯誤』處理」。
- 問題:`load_platforms` 一丟例外,`_run_bound_tests` 就回 `(None, "config platforms 壞…")`。閘的狀態變成 `no-config`,只印一行「提醒」,不擋。
  - 影響範圍是所有平台、所有綁定測試,不只那張表。
  - 其他呼叫端用 `except Exception: return {}` 吞掉例外,例如 `_residual_test_files`,結果是 pitfalls 的殘留索引整個變空,風險分級只會往低走。
  - 以前打錯 `module_cmds` 只是被忽略,現在變成把閘整個關掉。
  - spec 的〈實務隱患〉說最要緊的是不開假綠入口,這一條沒被它列到。
- 引句:「各入口照「設定錯誤」處理」
- 佐證:
  - file: `scripts/lumos:87669-87700` 的 `_run_bound_tests` 開頭把 `ValueError` 轉成 `(None, "config platforms 壞…")`。
  - file: `scripts/lumos:88099-88102` 與 `88323-88325` 對 `no-config` 只 `print("提醒:…")`,不擋。
  - file: `scripts/lumos:7066-7084` 的 `coverage` 先例雖相同,但 `coverage` 不是最常寫錯的鍵。
- 修法方向:格式錯的表只丟掉那一個平台的表並印警告,或在閘裡把「設定壞」判成擋。

## F2 平台根底下的重複副本(例如 `.claude/worktrees`)讓唯一的測試被當成同名多模組,產生假紅
severity: major
blocking: 是。有表的專案只要樹裡有一份被忽略的副本,原本綠的綁定測試會變紅,殺傷力配方會變 error。

- spec 段落:〈共用查法〉步驟 2 到 6 與〈合約測試閘〉「同名測試…每項都跑…取最差」。
- 問題:索引來自 `_platform_name_files`,走的是 `_walk_test_files`,只略過 `CODE_SKIP_DIRS`。
  - 這個集合不含 `.claude`、`.worktrees`、`out`、`target`,也不含 vendored 或 submodule 目錄。
  - 在 `.claude/worktrees/feat/core/money/src/test/...` 放一份 `MoneyTest.kt`,`moneyOnly` 就對到兩個檔。
  - 副本自己有 `build.gradle.kts`,模組認成 `.claude/worktrees/feat/core/money`,不在表裡,落到 `run_cmd`(app 那條)。
  - app 那條找不到 `moneyOnly`,回 `No tests found`,整支判紅。
  - 一般殺傷力驗證則走〈範圍 5〉的「多項 → error」,而且 rc 變 2。
  - 以前索引裡檔案是集合、只跑一次,副本無害。spec 只防了真的同名,沒防副本。
- 引句:「同名測試落在多個模組時每條指令都跑、合成一個判定」
- 佐證:我在臨時專案(已刪)實跑:
  - `_platform_name_files` 回 `moneyOnly` 對到兩個檔(`.claude/worktrees/feat/core/money/...` 與 `core/money/...`)。
  - `_gradle_module_of` 把它們認成 `.claude/worktrees/feat/core/money` 與 `core/money`。
  - file: `scripts/lumos:6601` 的 `CODE_SKIP_DIRS` 只有 `.git node_modules bin obj dist build __pycache__ publish vendor .vs .idea`。
- 修法方向:認模組的結果要先排除不在表、也不在平台設定宣告範圍內的副本,或被 git 忽略的路徑不進索引。

## F3 人裁路徑把分組套用在模組指令上,但前置檢查仍只看平台的 `run_cmd`
severity: major
blocking: 是。人裁(`lumos situation-rule`)在 spec 自己的 S3 型設定(平台沒寫 `run_cmd`、只有表)下會被誤拒,在另一種設定下則擋錯指令。

- spec 段落:〈範圍 5〉適用範圍「與人裁借它跑的那一筆」,對照〈範圍 6〉「選擇點與人裁路徑裡的四處留給後半計劃」。
- 問題:人裁在進 `cmd_guard_kill` 之前,先過兩道只讀 base 平台的檢查。
  - `_situation_rule_platform_for` 在 `pentry.get("run_cmd")` 為空時直接拒絕,理由是「專案沒有宣告測試平台」。
  - `_situation_rule_android_cmd_problem` 用 base `run_cmd` 查「Android 的 test 任務不收 `--tests`」。
  - 只有表的專案:人裁一律被拒,模組指令永遠沒機會跑。
  - base 指令合法、模組指令不合法:前置檢查放行,後面基準不綠,訊息對不上。
  - spec 只把這兩處的「提示字串」列為後半計劃,沒提這兩道閘本身。
- 引句:「適用範圍:筆記登記的配方(一般殺傷力驗證)與人裁借它跑的那一筆。」
- 佐證:
  - file: `scripts/lumos:90829-90835` 的 `_situation_rule_platform_for`。
  - file: `scripts/lumos:90997-91020` 的人裁直接呼叫 `cmd_guard_kill(..., recipes_override=[recipe], choice_run=True)`,沒帶 `source`,所以會落進 spec 的重新分組。
- 修法方向:人裁排除在重新分組之外(與選擇點一致),或前置檢查也改用共用查法。

## F4 `_plat_entry` 會認得手寫的衍生平台名,與 S5 預期值互相矛盾
severity: minor
blocking: 否。結果只是接受了不該接受的名字,不會安靜過關。

- spec 段落:〈範圍 5〉「查平台資料改叫 `_plat_entry`」與「含有人手寫了衍生平台名:照現況…平台不在設定裡」。
- 問題:分組鍵來自 `r.get("platform") or platform_override or default_plat`,之後用 `_plat_entry` 查。
  - 配方的 `platform` 欄寫 `android@core/money`,或 `--platform android@core/money`,都會在 `derived` 查到,不會報「不在設定裡」。
  - 這與預期值表 S5 那一列矛盾。
  - spec 沒說怎麼區分「分組後算出的衍生名」和「使用者給的名字」。
- 引句:「配方的平台欄手寫 `android@core/module` 」找不到原文時,請改看〈做法〉那句:「使用者不能在設定或筆記裡寫這個名字。」
- 佐證:file: `scripts/lumos:31716` 與 `31726`,分組鍵取自使用者欄位後直接 `plats.get(plat)`。

## F5 表的鍵對不到任何模組時沒有任何提示
severity: minor
blocking: 否。結果多半是判紅,不是假綠。

- spec 段落:〈不做〉「寫錯的結果是那條指令找不到測試,合約測試閘會判紅或證不出,不會安靜過」。
- 問題:鍵只在「恰好等於認出的模組資料夾」時才命中。以下情形都靜默落回 `run_cmd`,沒有訊息:
  - 鍵是沒有建置檔的上層資料夾(`core`,模組在 `core/money`)。
  - 鍵打錯,或在大小寫不分的檔案系統上大小寫不同。
  - 鍵含 NFC/NFD 差異。
  - 平台 profile 根本不是 Gradle(`module_cmds` 對任何 profile 都收,但認模組只看 `build.gradle*`)。
  - `run_cmd` 沒有 `{method}`(整套跑)時,落回 `run_cmd` 還可能是綠,使用者以為用了模組指令。
- 引句:「寫錯的結果是那條指令找不到測試,合約測試閘會判紅或證不出,不會安靜過。」
- 佐證:file: `scripts/lumos:91433-91448`(`_gradle_dir_prefixes`、`_gradle_module_of`)是字串精確比對,`_GRADLE_BUILD_NAMES` 在 `91424` 附近只收 `build.gradle*`。我跑 `_e2e_relpath_err`:`Core/Money`、`café/x`、`core/money:` 全部通過檢查,`_e2e_norm` 不做大小寫或 Unicode 正規化。

## F6 `test.module_cmds` 與 `platforms` 並存時被靜默忽略
severity: minor
blocking: 否。行為等同現況,但沒有任何提醒。

- spec 段落:〈設定與載入〉「單平台寫法寫在 `test.module_cmds`」,以及要求「單平台寫法與多平台寫法」各自生效。
- 問題:`load_platforms` 只要 `platforms` 非空就走多平台分支,不讀 `test`。
  - 現有的警告只偵測 `test.run_cmd`(`_config_has_top_run_cmd`)。
  - 同時有 `platforms` 與 `test.module_cmds` 的專案,表不生效也沒有提醒。
- 引句:「單平台寫法寫在 `test.module_cmds`」找不到逐字時,請改看:「另有一處靠「平台數等於一」做判斷」。
- 佐證:file: `scripts/lumos:7046-7056` 的多平台分支不讀 `test`;file: `scripts/lumos:87980-87986` 的 `_config_has_top_run_cmd` 只看 `run_cmd`。

## F7 S2「綁定寫成 `MoneyTest.moneyOnly`」那一列對 Kotlin 走不到,與「同一種呼叫法」互相矛盾
severity: minor
blocking: 否。只是預期值表與程式現況對不上。

- spec 段落:〈共用查法〉步驟 2 與預期值表 S2。
- 問題:閘判「測試存在」走 `_test_ref_hit(dotted=False)`,非 C# 平台用整串比。
  - Kotlin 的 `MoneyTest.moneyOnly` 在閘裡已是懸空,到不了共用查法。
  - 共用查法照步驟 2 呼叫 `_test_ref_method(name, profile)`,預設 `dotted=True`,取的是最後一段。
  - 實測 `_test_ref_method("MoneyTest.moneyOnly","kotlin-junit")` 回 `moneyOnly`,`dotted=False` 回整串。
  - 兩處口徑不同。S2 那一列(例設定是 Kotlin)驗不到任何真實路徑。
- 引句:「查的名字先過 `_test_ref_method`(綁定寫成 `類別.方法` 時取方法那一段」找不到完整原文時,改看:「用跟合約測試閘判測試存不存在時相同的呼叫法」。
- 佐證:file: `scripts/lumos:28111` 的 `_classify_one` 與 `29355-29380` 的 `_test_ref_method`。

## F8 衍生平台名用 `@` 串接,會與含 `@` 的平台名或資料夾名撞名
severity: minor
blocking: 否。極罕見,結果是 `derived` 其中一列被覆蓋。

- spec 段落:〈名詞〉「名字是『平台名@模組資料夾』」。
- 問題:平台名與表的鍵都沒禁 `@`。
  - 平台 `a` 加鍵 `b@c`,與平台 `a@b` 加鍵 `c`,都產生 `a@b@c`。
  - `derived` 是 dict,後者安靜覆蓋前者。
  - `_plat_entry` 也先查 `platforms`,所以平台名等於 `x@y/z` 的使用者平台會蓋掉同名衍生。
- 引句:「名字是「平台名@模組資料夾」(例 `android@core/money`)」找不到時,請改看:「使用者不能在設定或筆記裡寫這個名字。」
- 佐證:file: `scripts/lumos:7068-7087` 的平台名只檢查 `profile` 合法,沒檢查字元。

## F9 「一個平台只建一次索引」只靠 `cache` 參數,四處外圍判斷各自建
severity: minor
blocking: 否。只是成本比〈實務隱患〉寫的高。

- spec 段落:〈實務隱患〉成本、〈共用查法〉的 `cache`。
- 問題:`_bound_tests_split_by_filterable`、`_run_bound_tests`、過濾探針、`_spec_gate_runnable` 各自呼叫 `_test_cmds`,簽名都是各自傳 `cache`。
  - spec 沒說這些呼叫共用同一個 `cache` 物件。
  - 逐一照字面實作,一次推送會完整走並讀取一次全部測試檔的次數可達四、五次。
  - 測試檔數上千時,每次都是整棵樹的讀檔成本。
- 引句:「一次執行一個平台只建一次」
- 佐證:file: `scripts/lumos:34399-34411` 的 `_platform_name_files` 每次都 `_walk_test_files` 讀所有檔。

最嚴重等級:major,blocking 共 3 條(F1、F2、F3)。
