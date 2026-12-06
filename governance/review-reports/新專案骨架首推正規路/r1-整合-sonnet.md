severity: major

我覆核了前掃(r1-intake.md),逐節讀完快照,並用 grep 和 read 查證。查證範圍有 `scripts/lumos` 的 `_choice_push_round`、`_choice_push_waivers`、`_nodehome_render`、`_nodehome_candidates`,型錄、規則檔、樣本檢查碼 `check.py`,`test_lumos.py` 的相關測試,以及圖譜節點。

發現 1

severity: major

blocking: 是。判準:計劃留下一句錯的現況描述,還會讓人走回它自己否決的方案(見下方失敗場景)。
- 段落:〈範圍〉4 與〈落點〉(議題〈根因〉)。
- 問題:範圍 4 只改議題正文的〈根因〉第二條。議題 frontmatter 的 summary 有一行 PITFALL,把同一個錯誤根因再寫了一次,而且 `about_code` 指向 `ror.yml`。計劃自己的〈根因〉2 已判定這個說法是錯的。
- 失敗場景:三個月後有人用 `lumos search "乾節點 setContent"` 或 `lumos impact` 撈到這行 PITFALL,以為該加乾節點列。他可能照做 A-15,那正是計劃〈不選〉明列、會把整個 `setContent { }` lambda 判乾的方案。
- 引句:「議題〈根因〉第二條改寫成「刪陳述規則 C-18 沒排除框架必要呼叫」;第三條補「擋下訊息依資料夾分組」;〈症狀〉表態 3 題與 `--branch main` 兩句各註明歸屬(見根因 4、5);〈進度〉加一句指向本計劃。」
- file: `docs/lumos-toolchain-knowledge/Issues/新專案骨架提交與首推沒有正規路.md:16` 的 summary PITFALL 寫著「[根因:…Kotlin 規則包的乾節點規則沒收 Activity 的 super.onXxx 與 setContent]」。
- file: 同檔 frontmatter 的 `about_code` 列的是 `scripts/lumos` 和 `configs/ast-grep/kotlin-choice/rules-choice/ror.yml`。範圍 2 要改的是 `sbr.yml`,不是 `ror.yml`。
- 計劃的〈範圍〉4 與〈落點〉都沒列 summary 那一行,也沒列 `about_code`。

發現 2

severity: minor

blocking: 否。判準:引用的回頭條件並不存在,只是少一個回頭點,不影響本計劃的行為。
- 段落:〈不做〉第一條(效能檢核表態 3 題)。
- 問題:這一條說「觸發詞要不要分 Application 與 Activity 的 `onCreate`,另看 [[Systems/棧別提問表態閘]] 的回頭條件」,但該節點沒有這個回頭條件。
- 引句:「觸發詞要不要分 Application 與 Activity 的 `onCreate`,另看 [[Systems/棧別提問表態閘]] 的回頭條件,不在這份。」
- file: `docs/lumos-toolchain-knowledge/Systems/棧別提問表態閘.md:52,58,65,66,79,81` 的 REVISIT 行都在講背書提醒、情境段升擋、pass/skip 留痕等,沒有一行講 `kt-startup` 的 `onCreate\(` 觸發詞要不要分。
- file: 同檔 196 行只說 `android_only` 旗標會把這三題在伺服端檔案裡排除。
- 影響:新 Android 專案首推仍會多擋 3 題。計劃把它推給一個不存在的回頭點,按 CLAUDE.md 鐵則 4,這句話沒有人會回頭看。

發現 3

severity: minor

blocking: 否。判準:是舊計劃在敘述層的失真,不是程式矛盾,測試也不紅。
- 段落:〈既有刻意決定〉第一列與〈落點〉的 `Systems/規格閘`。
- 問題:母計劃有兩處把「範圍沒碰到進行中計劃 → 擋無規格」寫成無條件,範圍 1 之後都變成不精確。
- 引句:「**不翻**:沒放行的行照擋無規格;只把「人已逐行判過不是需求/等價/不適用」的行先扣掉,扣完還有行照擋」
- file: `docs/lumos-toolchain-knowledge/Projects/改動選擇點都要有需求守住_計劃.md:132` 寫「範圍沒碰到任何進行中計劃 → 擋 reason「無規格」」,同檔 218 行的 S17 條款句同樣是無條件擋。
- file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:77` 的 WHY 描述選擇點一圈的讀取順序。
- 計劃只說在規格閘新增一行 WHY,沒要求在母計劃 132 行補一句「已逐行放行者不算」。
- 另一個已讀過的有關檔:`skills/lumos-project-notes/commands/06-代碼審與推送.md:22` 的選擇點存活那列,範圍 4 有處理。

**實務隱患逐類**
- 並行與時限:範圍 1 在 `guard["live"]` 為空那一支多讀一次放行檔,用既有的 `_CHOICE_GOV_BUDGET`。放行檔逾時或讀不了的分支已寫明,無新增隱患。
- 效能與記憶體(範圍 2):新的 `inside … stopBy: end` 放在 `not: any:` 裡面。這符合 `Systems/kotlin規則包.md` 第 101 行 PITFALL 的修法:否定裡的關聯規則不記次要標記,輸出不會爆。既有的 `t_choice_scan_per_file`(`scripts/test_lumos.py:148972`)用真 ast-grep 跑 1500 條呼叫,會擋住退步。無新增隱患。
- 守衛面(範圍 1):是新的放行出口。〈實務隱患〉已說明 AI 自放行會被既有的 `--ack --all` 機制列出來,我看過 `_choice_push_verdict`(`scripts/lumos:87304`),它不印小結,所以小結是在別處印的。這一點無法在計劃的路徑上證明。⚠ 我沒有追到實際印小結的位置。
- 金流、對外送出、不可逆:無。計劃已排除,我也沒找到反例。

**既有測試與合約是否被弄紅**
- `t_spec_gate_push_choice_no_plan`(`scripts/test_lumos.py:148543`):它的場景沒有放行檔。`_choice_push_waivers` 對缺檔回空集合(`scripts/lumos:87035`),所以仍回「無規格」。不紅。
- `t_choice_samples_batch2`(`scripts/test_lumos.py:152510`):它釘的是 `api.yml` 的 C-34 與 `sbr.yml` 的 C-18 兩處 `value-pos` 區塊要一字不差。範圍 2 只動 `rule.not.any`,不動 `utils.value-pos`。不紅。
- `_CB2_S7_PIN`:既有樣本不改,新樣本放新檔。不紅。
- 樣本與型錄檢查(`check.py:1658-1700`):`choice_sample_problems` 會掃整個 `samples/*.kt`,新樣本的每個 HIT/MISS 都要實測吻合。〈實務隱患〉已承認「只在有 ast-grep 的機器上真跑」。
- 型錄 C-18 列:`scripts/test_lumos.py` 沒有逐字釘 C-18 列。我 grep `checks-catalog` 的引用只看到路徑常數,沒有 C-18 字面釘。
- `t_nodehome_check_message_groups_and_truncates`(`scripts/test_lumos.py:73238`):它用 `.py` 和 `.vue` 檔,不會落進新的 Gradle 建置組。不紅。
- 每支檔有家 KEY「需要家的檔」:把建置腳本合成一組只改訊息排版,不碰判定。該 KEY 與 d2 不受影響。計劃〈既有刻意決定〉第四列提到的「建置夾」指的是 build 輸出資料夾,和 `*.gradle.kts` 建置腳本是兩回事。
- 新樣本的「每支檔有家」:本 repo 的 `.lumos/config.json:38` 的 `node_home.ignore` 已排除 `configs/ast-grep/*/samples/*.kt`,所以新樣本不需要家。
- `scripts/lumos:3514` doctor 的舊帳訊息仍是 `lumos new system <名> --code <檔>`。計劃已寫「不回溯」,這是已承認的範圍,不報。

**逐節結論**
- 白話:已讀,無 finding。
- 既有刻意決定:有 finding 3。
- 範圍 1 到 4 與根因 1 到 5:根因 1 到 3 對程式的描述與我讀到的相符(順序、`_nodehome_candidates`、`_NODEHOME_CODE_EXTS`、`_STACK_QUESTION_SPECS["kt"]`、`_dispositions_verdict` 的 `--branch` 提示)。範圍 4 有 finding 1。
- 做法、不做:不做有 finding 2。
- 驗收條款與預期值表:已讀,無 finding。
- 實務隱患、落點、依據來源、回退:落點有 finding 1 與 3。其餘已讀,無 finding。

最嚴重 severity: major,blocking 共 1 條(finding 1);另有 2 條 minor(finding 2 和 3)。
