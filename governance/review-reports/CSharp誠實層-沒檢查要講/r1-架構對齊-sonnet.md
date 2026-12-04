severity: major

**架構對齊審查(r1,計劃提交 120ce00a)**

**1. 分層與依賴方向**

不對齊。

- 共用判斷放哪一層,計劃沒講。它要在 `choice-points`、`test-guard`、`_cl_say_ok_extras` 三處被呼叫,但計劃只寫「一支函式」,沒寫它放在哪一層、依賴誰。
- 鄰居的放法是各道檢查自己拿改動。`_choice_changed` 走 `_kt_sit_hunks` 加 `_vendored_skip` 加 `_choice_is_test`(file: `scripts/lumos:80854` 一帶)。`test-guard` 走 `_lens_git diff -M … -- *.kt *.java`(file: `scripts/lumos:56208`、`56211`)。
- 計劃要新增的「每道多跑一次 `git diff --name-status`」,是又一條取得改動檔清單的路。repo 已有至少三支同型的:`_lint_new_changed_files`(file: `scripts/lumos:46533`)、`_nodehome_git` 的 `diff-tree --name-status`(file: `scripts/lumos:52033`)、`_lens_git` 的 `--name-status`(file: `scripts/lumos:43156`)。

另外,`_cl_say_ok_extras` 的對照做法是放行小結只讀 `last_*` 這類由別處算好存起來的結果,例如 `getattr(_codeloop_guard_verdict, "last_lint_new")`(file: `scripts/lumos:87494`、`87508`)。計劃要在這一層裡「另起一段、自己算三道的計數」,等於在印字的函式裡做運算,方向跟鄰居相反。

severity: minor
blocking: 否
判準:共用函式的位置與呼叫方向沒寫清楚,而鄰居的慣例是「判定層算好、印字層只讀」;結構上還補得回來。
引句:「在 `_cl_say_ok_extras` 裡另起一段、不依賴新增告警閘有沒有跑」

**2. 命名與錯誤處理**

部分不對齊。

- 提醒行對齊。「提醒:」開頭、單行,與 `_cl_say_lint_guard_notes`、`_cl_say_lint_waive_notes` 一致(file: `scripts/lumos:87544`、`87562`)。
- 讀設定失敗的處理不對齊。`load_platforms` 讀不了 config 時,會往 stderr 印「提醒:.lumos/config.json 讀不了(…),先用預設的單一設定跑」(file: `scripts/lumos:6503` 一帶)。計劃卻定「一律不判、不唸」。同一份設定壞了,`load_platforms` 會講、新判斷不講,使用者看到兩種態度。
- 選擇點那一道本身有「略過」的字樣慣例:`_choice_skip_text` 用「標籤:N 支有改動的檔(前 5 支:…)」(file: `scripts/lumos:80854`)。計劃的字樣另立一套「這次改到 N 支 .cs 正式碼,選擇點只看 Kotlin」。計劃有講理由(推送小結只給計數),所以我不另列。

severity: minor
blocking: 否
判準:設定壞掉時 `load_platforms` 會印提醒,計劃寫成靜默,與鄰居處理方式不同。
引句:「讀設定丟錯(`ValueError`、JSON 壞掉)→ 一律不判、不唸、不讓指令出錯」

**3. 第二種做法**

不對齊。我找到三處。

(a) 測試檔判斷

- 計劃說作弊比對「測試判法沿用 `_rg_is_test_path`,再加 `*Tests.cs`/`*Test.cs` 檔名」。
- `_rg_is_test_path` 只認 `src/<名>/` 這種資料夾(file: `scripts/lumos:55703`),完全不看檔名,也不認 `.cs`。
- repo 已有認得 `.cs` 駝峰後綴的 `_testmap_is_test`(`_TESTMAP_EXTS` 含 `cs`,file: `scripts/lumos:70015`、`70036`),後面還有 `_testmap_camel_suffixes(ext)`。`_nodehome_is_test`(file: `scripts/lumos:51655`)也已套上它。
- 所以「再加 `*Tests.cs`」是第二份、而且功能較弱的 C# 測試判斷。
- 選擇點那邊用的 `_choice_is_test`(file: `scripts/lumos:80740`)本來就繞進 `_nodehome_is_test`,所以兩道檢查在同一份計劃裡用了兩套測試判法。

severity: major
blocking: 是
判準:鄰居已有認得 `.cs` 的測試判斷(`_testmap_is_test` / `_nodehome_is_test`),計劃卻要在 `_rg_is_test_path` 上疊另一套檔名規則,等於第二種做法。
引句:「測試判法沿用 `_rg_is_test_path`,再加 `*Tests.cs`/`*Test.cs` 檔名」

(b) 「這道認得的副檔名」各自宣告

- 計劃說「三道檢查各在一處宣告自己認得的副檔名」。
- 作弊比對已有 `_RG_SRC_EXTS = (".kt", ".java")`(file: `scripts/lumos:55696`)。選擇點的 `.kt` 判斷埋在 `_kt_sit_hunks`、`_kt_sit_path_ok`,新增告警閘的來源是 `.lumos/lint.json` 的宣告。
- 計劃沒寫「引用這些既有常數」,看起來是要在新函式旁再宣告一份,日後 `.kt`/`.java` 範圍改了,兩處會漂移。

severity: minor
blocking: 否
判準:同一事實(這道認得哪些副檔名)可能被宣告兩份,但計劃沒明說是新建還是引用,所以降為 minor;⚠ 判不準。
引句:「三道檢查各在一處宣告自己認得的副檔名,不在各處重寫判斷」

(c) 程式語言清單

- 〈用詞〉另列「csharp-xunit、kotlin-junit、java-junit、dart、python、swift-xctest、node-jest」七個 profile 名當「程式語言型」。
- repo 裡已有判程式檔的共用清單 `_NODEHOME_CODE_EXTS`(file: `scripts/lumos:51460`)、`_is_code_file`(file: `scripts/lumos:17123`)。另有 `TEST_PROFILES` 本身。
- 新清單是硬編的 profile 名單,新增平台時要記得同步。

severity: minor
blocking: 否
判準:`TEST_PROFILES` 已是 profile 名的單一源,計劃另寫一份「語言型」名單,日後新增 profile 要改兩處。
引句:「profile 屬於程式語言型的那些:csharp-xunit、kotlin-junit、java-junit、dart、python、swift-xctest、node-jest」

**4. 落點合不合理**

部分合理,有一處要補。

- 判定與放行小結的改動,實際落在 `scripts/lumos` 單一檔。三個 lands_in 節點的 `about_code` 都只列這一支檔,這符合「每支檔有家」的規則。
- 問題在計劃說「動到的每支檔要有家」:計劃〈範圍〉第 5 條與〈依據來源〉寫的 `scripts/hooks/pre-push` 轉印過濾,以及新增的守衛測試 `scripts/test_lumos.py`,沒對應到 lands_in 的節點。
- `Systems/回合結束寫法檢查` 只出現在 related 與〈不做〉裡,沒進 lands_in,這個處理合理。
- 三個節點的取捨:
  - `Systems/pitfalls-code-loop` 管推送判定放行小結,放這裡合理。
  - `Systems/規格閘` 管選擇點推送前那一道,「提醒不在那道印」這條決定可記在這裡。
  - `Systems/test-guard` 管作弊比對,合理。
- 新的「共用判斷」沒有人管。計劃沒說它歸哪篇,建議明寫歸 `Systems/pitfalls-code-loop`,另兩篇用 `[[連結]]` 指過去,不要三篇都寫它。
- `pitfalls-code-loop` 的家節點「沒寫負責範圍」,新增這塊責任前應先補。

severity: minor
blocking: 否
判準:lands_in 沒涵蓋 `scripts/hooks/pre-push` 與測試檔的家,共用函式也沒指定歸屬節點。
引句:「推送前選擇點那一道(`_choice_push_round`,由規格閘推送前檢查呼叫)對沒有 kotlin-junit 平台的專案本來就不跑、不印」

**小結**

不對齊共 5 條,其中 major 1 條。第 1 問 1 條 minor(共用函式位置與印字層算數)。第 2 問 1 條 minor(讀設定失敗靜默)。第 3 問 1 條 major(第二套 `.cs` 測試判斷)加 2 條 minor(副檔名重複宣告、程式語言名單)。第 4 問 1 條 minor(落點歸屬)。

我沒有跑任何程式。以上對照都是用 grep 與 sed 讀 `scripts/lumos` 得出的。
我沒有建 `/tmp/lumos-seat-work/CSharp誠實層-沒檢查要講/架構對齊-sonnet`,所以沒有東西要刪。
