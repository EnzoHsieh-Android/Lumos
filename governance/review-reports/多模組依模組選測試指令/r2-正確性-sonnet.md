severity: major

## F1 表有錯時,規格閘把「設定壞掉」的紅當成新行為的紅,風險低計劃會過關
severity: major
blocking: 是 — 照字面實作,表寫錯會讓風險低計劃的規格閘用假的紅燈放行,推送前還會自動記一筆不實的漏網。

- **spec 位置**:〈合約測試閘〉「回了錯誤(表有錯):這支測試判紅,說明是…」,以及〈外面四處〉「回了錯誤時四處一律當成『照跑』」。
- **spec 原文**:
  引句:「回了錯誤時四處一律當成「照跑」:不延後、不略過、不先記失敗,交給 `_run_bound_tests` 判紅並講原因」
- **重現輸入**:
  - 某風險低計劃的條款綁 `[test:moneyOnly]`,沒標 keeps。
  - 專案設定的表鍵寫成 `:core:money`,於是 `module_cmds_error` 成立。
- **照設計走到的結果**:
  1. `_spec_gate_runnable` 回 True,`_run_bound_tests` 對 `moneyOnly` 回靜態的 `("red", "平台 android 的模組指令表有錯…")`。
  2. 靜態紅沒有輸出尾巴,`_ran_count` 回 None。`_spec_gate_verdict` 走到 `n is None`,判定 `verdict=="red"` 就回 `("red", detail)`,不會降成弱證據。
  3. `_spec_gate_twoway_run_verdict` 把「沒標 keeps 且紅」當作新行為還沒做的合格紅燈,所以這條 spec 得到 PASS(風險低)。
  4. 實際上測試根本沒跑,紅燈來自設定錯誤。
  5. 規格閘留痕與 `_redbase_collect` 還把這句錯誤當成紅燈基準記下。
  6. 到推送時,留痕重跑(`:18476` 的路徑)會再判紅。`real` 為真,就走 `_auto_escape(... "推送閘擋下:風險低計劃…條款測試沒全綠")`,在審查帳記一筆「漏網」。這筆紀錄其實是設定打錯字造成的。
- **現況為什麼沒擋**:現行的「指令沒跑起來」降為弱證據,只靠 `tails.noresult`,而那一支只在退出碼非 0 且確定沒有測試結果時才填。靜態判紅不經過它。
- **缺口**:spec 的預期值表和〈實務隱患〉只講高風險推送被擋,沒有任何一列管規格閘或留痕重跑。要補的是讓表有錯的紅走弱證據,或讓 `_spec_gate_judge_items` 認得這種靜態紅。
- file: `scripts/lumos:17218`(`_spec_gate_verdict`的 `n is None` 分支)
- file: `scripts/lumos:16376`(`_spec_gate_twoway_run_verdict`,紅才算合格)
- file: `scripts/lumos:18476`(推送前留痕重跑,判紅後 `_auto_escape`)

## F2 證不出時印設定鍵的兩個印出處拿不到平台與模組,S6 第 251 列推不出來
severity: minor
blocking: 否 — 只會把人指到錯的設定鍵,不產生錯判定。

- **spec 位置**:範圍 6 與〈設定鍵的印法〉第二個項目;預期值表 S6 的「證不出」列。
- **spec 原文**:
  引句:「合約測試閘「證不出」時印的那一行設定檔位置(兩處)」
- **問題**:
  - 兩處實際是 `cmd_bound_tests` 的 `unfilterable` 分支(`:88342`)和 `_cl_say_bound`(`:100776`)。它們只拿到 `bt` 字典,內容是 `status`、`reason`、`non_cs_unproven` 這幾欄,而且印的是寫死的通用句。
  - spec 同時規定「結果元組的形狀…都不變」,也沒有替 `unfilterable` 字典新增平台或模組欄。
  - 所以預期值「`platforms.android.module_cmds["core/money"]`」照描述做不出來。
  - 同一批若有多個平台或模組證不出,要印哪一個鍵,spec 沒說。
  - 過濾探針失敗(`_bad.append(_why)`)只知道指令字串,也沒有模組。
- **後果**:實作時會落回通用句「test.run_cmd(多平台在 platforms.<平台>.run_cmd)」。這正是 r1 要避免的,會把人指去改 `run_cmd`。
- file: `scripts/lumos:88342`
- file: `scripts/lumos:100776`
- file: `scripts/lumos:88163`(字典欄位只有 `cs_reason_codes` 和 `non_cs_unproven`)

## F3 索引過濾遇到子模組會把真的測試全濾掉,安靜落回平台指令
severity: minor
blocking: 否 — 結果是紅,不是綠,但錯誤原因會誤導。

- **spec 位置**:〈共用查法〉第 3 步。
- **spec 原文**:
  引句:「對平台根叫一次 `git ls-files -z --cached --others --exclude-standard`(已追蹤的,加上未追蹤但沒被忽略的)」
- **重現輸入**:
  - 表列 `payments/legacy-pay-impl`,而這個資料夾是 git 子模組。
  - 綁定 `[test:legacyOnly]`。
- **走到哪一步**:
  1. `git ls-files` 從上層只回子模組的那一條 gitlink,不回裡面的檔。
  2. 索引裡 `legacyOnly` 的檔全被丟掉,第 5 步判「名字不在索引裡」,回 `(None, run_cmd, False)`。
  3. 實際用 `RUN app` 去跑,Gradle 回「找不到測試」,判紅。
  4. 說明講的是「找不到測試」,不會指到表或子模組。
- **缺口**:
  - 預期值表只列了被忽略的副本和非 git 專案,沒有子模組、平台根是 repo 子資料夾的列。
  - spec 也沒說 `git ls-files` 回的相對路徑要相對哪裡才能對上索引裡的絕對路徑。
  - 這與 r1 追求的「鍵對不到不能安靜落回 `run_cmd`」同一類,只是路徑換成檔案層。

## F4 一般殺傷力驗證在分組階段記的錯誤列,不在蓋章區間內
severity: minor
blocking: 否 — 缺的是帳本欄位,不影響判定。⚠ 取決於實作把錯誤列放在哪個階段,請編排者決定要不要在 spec 補一句。

- **spec 位置**:〈一般殺傷力驗證〉分組鍵的三種錯誤:表有錯、多項、平台不在設定裡。
- **問題**:
  - 表有錯和多項兩種錯誤要在分組時判,也就是 `marks.append` 之前。這時列直接進 `results`。
  - 迴圈後的蓋章段只處理 `marks[0].start` 之後的列,補 `head_sha`、`recipe_id`、`covers`、`weak`。分組時記的列不在區間內。
  - 這些列寫進帳本和 `--json` 時,`recipe_id` 是空字串,`head_sha` 是空字串。
  - 現況的「平台不在 config」是在迴圈裡才記,有 mark,所以不會缺。
- **spec 缺口**:spec 沒說這兩類錯誤列掛在哪個 mark 底下,預期值表 S5 兩列也只驗訊息和平台欄。
- file: `scripts/lumos:31772`(迴圈內 `marks.append` 後才記 `_kill_err_all`)
- file: `scripts/lumos:31951`(蓋章段從 `mk["start"]` 起算)

## F5 範圍 6 的「四處」有一處不存在、另一處不可能到達
severity: minor
blocking: 否 — 計數與清單不符,實作者要自己猜第四處。

- **spec 位置**:範圍 6 與〈空窗期提示〉。
- **spec 原文**:
  引句:「以及 `cmd_guard_kill` 裡替選擇點印的那一處」
- **問題**:
  - `cmd_guard_kill` 裡印設定鍵的只有「沒設定指令」那行(`:31730`)。所有呼叫端共用它,不是替選擇點印的。
  - 有表就必有 `run_cmd`,這行對有表的平台永遠不會觸發。
  - 真正印 `platforms.{plat}.run_cmd` 的第四處是 `_choice_cs_precheck`(`:31610`)。它只在 C# 平台走,而 C# 不能有表,所以空窗期提示永遠不會被印。
  - `_situation_rule_platform_for` 的印出(`:90835`)只在 `run_cmd` 不是字串時才走。這時表也會因為 `run_cmd` 不是非空字串而有錯,提示句「不要為此改 `run_cmd`」會跟「run_cmd 本身寫錯」的訊息互相矛盾。

## 其他檢查結論

- **預期值表**:58 列逐列照〈做法〉推過,除了上面幾條,數字與排序(同名兩項的次序、依指令去重、各種鍵錯誤的訊息)對得上。
- **殘留舊說法**:全文搜過,沒有 `_plat_entry`、`_plat_cmd_key`、合成平台名、只寫表、人裁重新分組的殘留。S6 的測試標籤 `t_plat_cmd_key` 與函式名 `_platform_cmd_key` 不同,只是名字對不上,不影響行為。
- **`cmd_guard_kill` 分組鍵改兩格後**:
  - `coll_cache` 只用於標題式篩選語言。
  - `top_ctx` 以平台根為鍵,同平台各組答案相同。
  - `cr_decl` 以 profile 為鍵,同平台各組答案相同。
  - `baselines` 是每組一份。
  - 沒找到同平台多組互相蓋掉狀態的地方。
- **規格閘開跑前少收一個資料**:`cmd_spec_gate` 取得的 `front` 元組只帶 `plats`,沒有整份載入結果。要傳第二個參數得改 `_spec_gate_front` 的回傳形狀,屬實作細節,不另列。
- **附加段節點**:
  - `bound-tests-gate` 的 INVARIANT 說「unfilterable 判定一律擋」。F1 的靜態紅在規格閘走的是另一條判定,不碰這條合約。
  - `guard-kill` 的兩條 INVARIANT(rc 優先序、`--json` 純度)不受影響。`--json` 多一個 `module` 欄不破壞「恰一行合法 JSON」。
  - `lumos-cli-lifecycle` 的 re-inject 合約、`gradle模組認法`、`test-profile-multiplatform`、`規格閘`:不影響,設計不碰這些行為。

最嚴重等級:major;blocking 共 1 條(F1)。
