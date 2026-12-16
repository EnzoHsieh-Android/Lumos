severity: major

附加段判讀:附了四條合約,這份設計都不破壞。
- bound-tests-gate 合約(證不出跑過會擋、沒 run_cmd 不擋):不影響。表有錯判證不出,走既有的 unfilterable 路徑,高風險擋、低風險提醒。有表就必有 `run_cmd`,所以不會新增「沒 run_cmd」的情形。
- guard-kill 的 rc 優先序:不影響。同名多模組與表有錯都記成 `error` 列,屬於 rc2 的那一類,不會升成 survived 的 rc1。
- guard-kill 的 `--json` 純度:不影響。新警告走標準錯誤,「有未提交變更」的提醒沿用既有的 `as_json` 分流。
- lumos-cli-lifecycle 的 re-inject 合約:不影響,設計沒碰。

另外一併確認的查證結果:
- 新名字全檔零撞(要求 6)。
- 殺傷力帳本的兩個讀者與 `gov` 都沒有鍵名白名單(要求 1 前半)。
- `reasons=` 全檔只有 `_bound_tests_check` 一個呼叫端(要求 2)。
- REVISIT 兩行機器都認得,見 F3。
- `lands_in` 六篇都在。

## F1 `module_gap` 只寫了「那一列」,沒指明要進人裁讀的那份結果,照字面做出來人裁看不到提示
severity: major
blocking: 是——照字面實作會讓空窗期提示與換掉的下一步建議在人裁上完全不出現,而且〈預期值表〉沒有任何一列會紅。

- 位置:〈設定鍵的印法與空窗期提示〉「做的事」與「人裁怎麼用它」,以及預期值表 S6 第 309、314 列。
- 問題:
  - 人裁讀的不是 `cmd_guard_kill` 內部的 `results`,而是 `result_out["rows"]`。
  - 那份是迴圈後用固定鍵名(`recipe_id`、`verdict`、`detail`、`weak_why`、`fail_excerpt`、`compile_error`、`cs_why`、timeout)逐欄重建的新字典,內部列上多出的鍵不會跟過去。
  - 設計只說「`--json` 會自動帶出」(`--json` 印的是內部 `results`,確實會帶)和「人裁讀那一列」,沒說要改 `result_out["rows"]` 的建構式。
  - 照字面在基準不綠那一列設 `res["module_gap"]=True`:`--json` 看得到,人裁的 `r0.get("module_gap")` 永遠是 None。
  - 結果是兩句常數永遠不印,人裁仍叫人去改 `run_cmd` 或綁定名,正是 r3 要消掉的矛盾。
- 為什麼測試擋不住:
  - S6 第 314 列直接餵一列手造的資料給人裁那一段,不經 `cmd_guard_kill`,綠了也證明不了管線通。
  - 第 309 列用「選擇點來源標記」呼叫。這條路走 `on_row`,而且不寫殺傷力帳本,所以該列「帳本那一列沒有 `module_gap`」的子句在這個呼叫下根本測不到。這一句應改用人裁的呼叫法(不帶來源標記、帶臨時配方),才會真的寫帳本。
  - 沒有任何一列從人裁呼叫走到印出的字串。
- 修法方向:明寫要在 `result_out["rows"]` 建構式加 `module_gap`(有才帶),再加一列用人裁呼叫法的端到端預期值。

引句:「那一列多一個欄位 `module_gap`(真)。不把話接在說明(`detail`)後面」
引句:「`--json` 的結果列會帶出這個欄位」

佐證:
- file: `scripts/lumos:31945-31952` `result_out["rows"]` 逐欄重建,沒有 `module_gap` 的位置。
- file: `scripts/lumos:91019-91023` 人裁用 `out.get("rows")`,`r0 = rows[0]`。
- file: `scripts/lumos:91033-91035` 人裁印訊息與 `_situation_rule_kill_advice(r0)` 只讀 `r0`。
- file: `scripts/lumos:31953-31960` 選擇點來源標記不寫殺傷力帳本。
- 帳本與其讀者沒有鍵名白名單,不會因多一欄被拒:`scripts/lumos:32009-32027`(逐欄寫)、`scripts/lumos:100060-100068`(`_backing_kill_rows` 只驗自己要的欄位)、`scripts/lumos:20441`(`gov` 的對映函式只取固定欄位)。
- `--json` 沒有程式讀者。

## F2 基準不綠的列有兩個產生處,設計只點了一個
severity: minor
blocking: 否——選擇點本來就不讀這個欄位,影響限於 S6 第 309 列的測試形狀與 `--json` 的一致性。

- 位置:〈設定鍵的印法與空窗期提示〉、〈實務隱患〉最後一條、S6 第 309 列。
- 問題:
  - 「基準不綠」的列在 `cmd_guard_kill` 本體(約 31813 行)產生。
  - 選擇點開了合併快篩時(Gradle 單元測試任務正好符合),另一處 `_kill_merge_emit` 也記 `abort` 列。
  - 設計只寫「`cmd_guard_kill` 記基準不綠的那一段」。
  - 照做之後,S6 第 309 列的「帶選擇點來源標記呼叫」在合併道上產生的 abort 列不帶 `module_gap`,同一情境因快篩開關不同而欄位有無不同。
- 修法方向:規定兩處由同一支小函式補記號,或在條款裡寫明合併道不補。

引句:「空窗期的記號加在 `cmd_guard_kill` 記基準不綠的那一段,話加在人裁印訊息的那一段」

佐證:
- file: `scripts/lumos:31813-31817` 本體的 abort 列。
- file: `scripts/lumos:33873-33875` `_kill_merge_emit` 的 abort 列,另寫一份、不帶摘錄以外的欄位。

## F3 日期式 REVISIT 沒講「做完怎麼結案」,也漏一種情形;兩行都沒提 `[closed:]`
severity: minor
blocking: 否——機器認得兩行,問題只在到期時的人怎麼收尾。

- 位置:文末兩行 REVISIT。
- 機器是否認得:
  - 條件式那行:`_revisit_split` 判成 `cond`。`when-status` 的值 `Projects/…=done` 合文法,節點解析得到,現在是 `doing`、不會「寫下即成立」。
  - 日期式那行:判成 `date`。
- 日期式那行的三種情形:
  - 「已經開了」只講「確認範圍含…」,沒講確認完要不要結案、怎麼結。
  - 「已開但範圍不含 `module_gap` 拆除」這個情形沒寫,到期的人不知道該改誰。
  - 「還沒排到」只有「往後改日期」。
- 後果:前兩種情形做完後這行仍是過期行,doctor 的 E5 每次都會唸,直到日期被改走或加 `[closed:日期 理由]`。
- 條件式那行同理:`done` 成立、問完消費專案之後,沒有寫結案標記該怎麼加。

引句:「只是還沒排到 → 在總路線記原因、把這一行的日期往後改。」

佐證:
- file: `scripts/lumos:70455-70472` `_revisit_split` 的 `cond`/`date` 判法。
- file: `scripts/lumos:70490-70500` `_revisit_closed`。
- file: `scripts/lumos:71540` `when-status` 指到的筆記找不到才報錯。
- file: `docs/lumos-toolchain-knowledge/Projects/Android多模組支援總路線_計劃.md:1-4` 現況 `status: doing`。

## F4 同步清單漏列總路線〈依據來源〉的兩列,改完會留下與本計劃相反的說法
severity: minor
blocking: 否——文件一致性,不影響程式行為。

- 位置:〈筆記與說明同步清單〉總路線那一項。
- 問題:清單只改第一批那句、〈成本〉、結果資料夾、第四批版型四處。〈依據來源〉表還有兩列沒列:
  - 「衍生平台(不把同一平台名拆組)」。這列講的是「衍生平台」這種做法,本計劃改成沒有名字的模組平台資料,並讓殺傷力驗證依「平台加模組」分組。
  - 「多開工作樹的成本可靠本機建置快取降低」。本計劃明寫不開快取、不設上限。
- 三個月後的接手者讀總路線〈依據來源〉,會看到與本計劃相反的結論,而同步清單沒有任何地方叫他改。

引句:「第一批改寫成前後兩半;第一批那一項裡」

佐證:
- file: `docs/lumos-toolchain-knowledge/Projects/Android多模組支援總路線_計劃.md:122` 衍生平台那列。
- file: `docs/lumos-toolchain-knowledge/Projects/Android多模組支援總路線_計劃.md:129` 建置快取那列。
- 同步清單其餘項都找得到對應處:
  - bound-tests-gate 的去重鍵在 `Systems/bound-tests-gate.md:36`,沒設指令逐平台在 `:45`,「真跑」那步在 `:125`。
  - guard-kill 的 `run_cmd由config宣告` 在 `Systems/guard-kill.md:24`。
  - gradle模組認法的「不解析 settings 檔」與結尾「之後依模組選測試任務…也用這一支」都在。
  - `Systems/規格閘.md` 與 `Systems/代碼審修正關卡.md` 確實沒有講開跑前看 `{method}` 的段落。
  - `Systems/test-profile-multiplatform.md` 確實沒有負責範圍欄。
  - `skills/lumos-project-notes/reference.md` 的 530、623 兩處都在。

最嚴重等級:major,blocking 共 1 條(F1)。
