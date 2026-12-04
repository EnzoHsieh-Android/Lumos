# code-新專案接入修補 r1 收貨紀錄

七席全回(正確性、資源、邊界、合約與圖譜、通才、架構對齊、資安),都是 sonnet,沒派外家席(使用者裁)。報告從各席逐字稿原樣存檔(完成通知會把角括號轉成跳脫字,所以不從通知抄)。架構對齊席報告用 `lumos report-normalize --write` 做了一處純格式搬移(第 38 行行首縮排的 `severity:` 移成獨立行),其餘六份不用改。收貨時 repo 沒被動過(`git status` 只有本卷證目錄與治理帳;`git reflog` 最新仍是派工時的 ef8f20725)。

邊界席交回後另送一段更正:它在自己的複本裡背景跑的 `-k nodehome` 結果(576 passed、139 failed)是在跑的途中換過檔的版本上量的,不能當改壞翻紅的證據;第 1 條的證據不變(改壞後 `-k newsys` 8 passed、`-k nodehome_new` 16 passed,直接跑 `lumos home check --staged` 原版會唸、改壞版不唸)。這段更正沒改條數與等級,存檔的是它第一次交回的正式報告。編排者自己對同一處改壞重跑過(見 G2),結論相同。

本輪發現共 11 條:正1、源1、邊1、邊2、合1、合2、通1、通2、通3、架1、安1。

## 機械重現(quote-check 錨不到的)

| id | 錨不到的引句 | 重現 | 判定 |
|---|---|---|---|
| 源1 | 要另建用 --name 加 slug;要在既有 vault 上重裝/更新 hooks 與工具組用 --force | `grep -n '要另建用 --name <slug>;要在既有 vault 上重裝/更新 hooks 與工具組用 --force' scripts/lumos` → 第 39409 行(cmd_init 既有 vault 分支,不在 diff hunk 內) | HIT,採信 |
| 合2 | 或沒 CLAUDE.md、且兩道 git 掛鉤 inactive 時改建議 | `grep -rn '或沒 CLAUDE.md、且兩道 git 掛鉤 inactive 時改建議' docs/lumos-toolchain-knowledge/Issues/` → `Issues/新專案跑install不會提示要init.md` 第 38 行 | HIT,採信 |

refcheck:正確性席有兩個 `file:` 佐證指到席位自己造的假專案檔(`scripts/tool.kts` 等),repo 裡本來就沒有,不影響該席唯一一條 finding(它的引句與 `scripts/lumos` 佐證都對得上)。

## 根因分組與處置

同輪有 major(正1、源1、邊1、通1),原報 major 全折;原報 minor 除安1 外也都折,安1 附理由放行(載體帶 `--finding-source` 逐條指回)。

- **G1 提示的指令不對專案狀態**(正1、源1、邊2、合2、架1):install 結尾提示與 enforcement 建議共用的「接上沒」判準只回真假,一律教 `lumos init`;可是有圖譜、沒工具檔的專案(`init --no-hooks` 只建圖譜就是這樣)照跑 `lumos init` 會進「既有 vault 非 force」分支,只刷紀律區塊就結束,提示原地打轉。enforcement 的測試現場兩個條件同時成立,拿掉任一個條件照綠(合2)。install 的 ⚠ 提示走 stdout,同一指令其他 ⚠ 都走 stderr(架1)。→ 判準改成 `_project_wire_cmd` 回「該跑哪一句、缺了什麼」:沒圖譜 `lumos init`;有圖譜但缺工具檔或 CLAUDE.md `lumos init --force`;兩處共用;enforcement 理由照實寫缺什麼;install 提示改走 stderr。
- **G2 空殼豁免的兩個條件沒有測試守**(邊1、通1、通2):提交時 [S15] 只豁免「這次才新建、而且還是範本空殼」的節點,但測試的對照組都有正文,拿掉「這次才新建」或拿掉空殼判法的摘要那半,測試照綠。→ 程式不改,補一支測試讓兩個條件各自單獨決定結果。
- **G3 測試讀來源 repo 專用檔**(通3):`t_lint_new_no_config_says_nothing_machine_checked` 最後一段讀 `skills/lumos-code-loop/SKILL.md`,消費專案沒有 skills/,更新後這支會紅。→ 手冊那段拆成獨立測試、掛 `_need_src`(筆記內容閘既有 PITFALL 的做法)。
- **G4 文件沒寫連帶行為**(合1):`*.gradle.kts` 不再算進技術棧之後,只有建置腳本、還沒 .kt 原始碼的專案,init 骨架推測從猜 Kotlin 變成偵測不到。這是 Issue 修法本來就要的「init 推測不被建置腳本灌水」的直接結果,有 .kt 的專案照常猜得出;骨架照舊提示手填。→ 寫進 Issue〈修法〉,不改程式。
- **放行 安1**(資安席 minor):工具鏈 repo 在稀疏簽出排除 skills/、或刪掉那支 SKILL.md 時被判成消費專案,錨點少一支 `scripts/test_autonomous_loop.py`。前提是稀疏簽出或刪檔,不是平常操作(席位自己也只給 minor、沒有升級);判「是不是工具鏈 repo」沿用全檔共用的 `_is_toolchain_repo`,同一判準在技術棧計數等多處早已共用,為這一處另立判法就是第二種做法。延後條件:真的有人在工具鏈 repo 用稀疏簽出時,整個 `_is_toolchain_repo` 一起改,不只改錨點這一處。

## 先查世界

- G1 `PRIOR-ART:` 查「CLI 錯誤訊息給下一步指令」的業界寫法。PatternFly CLI 手冊與 Salesforce CLI 訊息指引都要求錯誤訊息告訴使用者怎麼從這個狀態復原;一份 CLI 錯誤樣式指引要求只在復原方法明確時給一句提示、偏好一句明確的而不是多句猜測的;heddle-cli 甚至用測試檢查每條錯誤路徑都有非空的下一步指令,但它只檢查「有」、不檢查「做了會不會好」。採用:提示依狀態給唯一一句、而且用一支測試照那句真跑一次、確認真的接上(比 heddle-cli 多一步)。來源:https://www.patternfly.org/developer-resources/cli-handbook/writing-guidelines 、 https://developer.salesforce.com/docs/platform/salesforce-cli-plugin/guide/messages-writing-guidelines.html 、 https://lbnl-ucb-sti.github.io/consist/cli-error-style 、 https://docs.rs/crate/heddle-cli/0.11.0/source/tests/cli_integration/error_envelope_lint.rs
- G2 `PRIOR-ART:` 查變異測試對「守衛條件的單一運算元被拿掉而測試存活」的處理。PIT 的 RemoveConditionals 與 Roy van Rijn 的講稿示範:存活的條件變異要補一個「那個運算元單獨決定分支結果」的案例,再確認變異被殺。採用:對兩個條件各造一個只有它不成立的現場,逐道改壞確認各自翻紅。來源:https://pitest.org/quickstart/mutators 、 https://www.slideshare.net/slideshow/kill-the-mutants-and-test-your-tests-roy-van-rijn/41698062
- G3 `PRIOR-ART:` 查「測試依賴 repo 版面上的檔」的做法。pytest 的 skipif/skip 文件:依賴的資源不存在就以條件跳過、寫明理由,不讓它變成失敗。採用:本 repo 既有的 `_need_src`(同義:檔不在就記成 skip),不另寫。來源:https://docs.pytest.org/skipping.html
- G4 `PRIOR-ART:` 文件補述,不涉及新做法;查了「gradle kts build script language detection」這類詞沒有直接對應的規則可借,照 Issue 既有判法寫清楚連帶行為。

## 出處清單(修前先列)

- G1 同一判準的讀者:`cmd_install` 結尾(`_install_project_hint`)、`cmd_enforcement` 結尾建議段;`_project_unwired` 只有這兩個呼叫者(`grep -n _project_unwired scripts/lumos` 兩處,測試與文件另有三處說法)。說法出處:`Issues/新專案跑install不會提示要init` 修法段、`Systems/lumos-cli-lifecycle` 的 WHY 行(含 [test:])、兩支既有測試 docstring。反向案例:已接上(有圖譜、工具檔、CLAUDE.md)不提示;非 git 目錄不提示;只有一道掛鉤 inactive 照舊 install --force;專案層齊了、掛鉤沒裝照舊 install --force。
- G2 同一判準:`_nodehome_evaluate` [S15] 的跳過條件兩半(起點沒有這篇、`_nodehome_is_skeleton`)、`_nodehome_is_skeleton` 的兩半(摘要只有空前綴、正文只有標題)。說法出處:`Issues/new-system範本一建好就被提交提醒唸` 修法段。反向案例:剛建的空殼不唸(既有測試)、新節點寫了正文照唸(既有測試)、舊空殼多掛檔照唸(新)、新節點摘要有字照唸(新)。
- G3 同族:這次新增讀 `skills/` 的測試只有這一支(`git diff 96297778a..HEAD -- scripts/test_lumos.py | grep -n 'skills'` 只命中它)。
- G4 說法出處:`Issues/doctor把gradle建置腳本算成掃不到的測試檔` 修法段;`Systems/lumos-cli-lifecycle` 沒寫 init 推測的連帶行為,只改 Issue。

## 修前紅、修後綠(原始輸出見 r1-repro.txt)

- G1:把修後的測試檔放到修前版本(ef8f20725)的乾淨複本跑:`t_enforcement_suggestion_follows_each_condition` 2 條紅(只缺 CLAUDE.md 時建議不是 init --force、理由寫錯)、`t_wire_suggestion_actually_wires_half_project` 2 條紅(照建議跑完工具檔沒裝進來、enforcement 仍說沒接上)、`t_install_hints_init_in_uninit_repo` 2 條紅(提示在 stdout、只有圖譜時沒帶 --force)。修後三支全綠。對新判準逐道改壞:拿掉 pre-push inactive、拿掉 CLAUDE.md 檢查、有圖譜也給不帶 --force、提示改回 stdout,各有測試紅;拿掉工具檔檢查起初存活(現場缺工具檔時也同時缺 CLAUDE.md),補「只缺工具檔」案例後翻紅。
- G2:修後原樣 `-k newsys` 13 passed;拿掉「這次才新建」→ 12 passed 1 failed(舊的空殼節點多掛一支照唸);摘要那半改成不判 → 12 passed 1 failed(新節點摘要寫了內容照唸)。
- G3:在拿掉 skills/ 的複本(模擬消費專案)跑:修前測試檔 `-k lint_new_no_config` 1 failed(讀不到 SKILL.md 的例外);修後 7 passed、手冊那支記成 skip。
- 保留案例:既有的 `t_enforcement_suggests_init_when_project_unwired`、`t_vendor_message_first_init_vs_refill`、`t_newsys_code_not_hinted_unmentioned_at_commit`、`t_newsys_template_placeholder_rule_not_hinted_at_commit`、`t_lint_new_no_config_says_nothing_machine_checked` 修後照綠(相關子集結果見 r1-repro.txt)。`t_install_hints_init_in_uninit_repo` 的「已接上」現場補上 CLAUDE.md:真的 init 過的專案一定有它,新判準把缺 CLAUDE.md 也算沒接上。

## 修補因果核對

第 1 輪,沒有上一輪修補,`--regression-set` 不適用。
