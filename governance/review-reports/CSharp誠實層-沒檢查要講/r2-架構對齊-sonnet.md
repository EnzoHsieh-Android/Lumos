severity: major

## 1. 分層與依賴方向

整體結構對齊。計劃用 `_codeloop_guard_verdict.last_unseen` 存結果,開頭跟其他 `last_*` 一起清空,放行小結 `_cl_say_ok_extras` 只讀它。這跟 `last_lint_new`、`last_arch`、`last_security`、`last_e2e` 的做法一致。
- file: `scripts/lumos:86490-86495`(逐條清空)
- file: `scripts/lumos:87494-87510`(`_cl_say_ok_extras` 只用 `getattr(..., "last_*")` 讀取)

在判定函式裡算「只印、不改判定」的資料,既有先例是 `last_arch`。
- file: `scripts/lumos:86608-86612`

改名與刪檔的口徑沿用 `_sc_changed_files`。既有的第二個呼叫端 `_choice_push_files` 也是這樣用,沒有另寫 numstat 解析。
- file: `scripts/lumos:85438-85439`

有一處依賴需要看清楚。共用判斷的家在 `Systems/pitfalls-code-loop`,但 `cmd_choice_points`(規格閘的家)和 `cmd_test_guard` 也要呼叫它。既有方向是推送判定呼叫選擇點與作弊比對。新增後,選擇點與作弊比對反過來依賴 code-loop 節點的函式。因為共用判斷只吃參數(範圍、副檔名、口徑),不回頭呼叫 `_choice_*` 或 `_tg_*`,所以沒有循環。我判這不構成 major。

severity: minor
blocking: 否。節點層的依賴方向反轉,但函式層沒有循環,程式都在 `scripts/lumos` 單檔內。
引句:「這支函式的家是 [[Systems/pitfalls-code-loop]]。」
file: `scripts/lumos:86470`

## 2. 命名與錯誤處理

「算不出來」的處理跟既有 fail-open 一致:
- 例外只記成文字,不改 rc。`last_arch` 的 `目標架構基準算不出來(...),這次不印` 就是這個形狀。
- file: `scripts/lumos:86612`
- 計劃不呼叫 `_gate_failopen` 寫帳。既有的 fail-open 有寫帳(例如 `scripts/lumos:86421`、`scripts/lumos:86625`),但計劃明說「不寫檔、不改帳」,而 `last_arch` 也不寫帳,所以不算不一致。

「不回空」這點比既有慣例更嚴格(git 讀失敗要印算不出來)。這是刻意的,方向沒問題。

命名上,`_cl_ok_forward_re` 跟掛鉤既有的 `_cl_out`、`_cl_ks`、`_sec_done` 同一個命名風格。
- file: `scripts/hooks/pre-push:675-687`

severity: minor
blocking: 否。逾時另立一個寫死 20 秒的 timeout 參數,而既有時限的慣例是具名 `_..._BUDGET` 常數加 `deadline=time.monotonic()+...`。`_sc_changed_files` 現在沒有任何時限參數。
引句:「加一個逾時參數(推送判定給 20 秒上限)」
file: `scripts/lumos:86422`(`budget_sec` 轉成 deadline)
file: `scripts/lumos:86627`(`_DISP_BUDGET`)
file: `scripts/lumos:57294`(`_tg_start(..., deadline=None)`)

severity: minor
blocking: 否。掛鉤放行路徑有兩處過濾:`pre-push:687` 和 `pre-push:719`(`提醒|安全證據|沿用結果`)。計劃只抽第一處成具名變數,第二處仍是內嵌樣式,形成一處具名、一處內嵌。計劃的 S4 只守第一處,所以這在範圍內可以接受,但行為不一致。
引句:「推送前掛鉤放行路徑的過濾樣式抽成一個具名變數(`_cl_ok_forward_re`,內容一字不改)」
file: `scripts/hooks/pre-push:719`

## 3. 第二種做法(新常數、新屬性、新參數)

severity: major
blocking: 是。判準:計劃宣稱「引用各道既有的常數」,但那些常數不存在,只能新抄一份,形成第二個來源。
引句:「引用各道既有的常數或對應,不另抄一份」
- 作弊比對認得的副檔名,在 `_tg_kind` 裡是行內字面值 `name.endswith((".kt", ".java"))`。
- 選擇點只看 `.kt`,在 `_kt_sit_hunks` 與 `_choice_*` 也是字面值。
- 只有新增告警閘有真正的對應(`_lint_new_cmd_targets`)。
- 實作者只能新寫一個「認得副檔名」常數,而各道自己的判斷仍是字面值。
- 計劃沒有要求把各道改成讀同一個常數,所以以後有人讓選擇點認得 `.cs` 時,可能漏改共用常數,提醒會一直誤報或漏報。
- 計劃的 RETIRE-IF 還依賴「某道認得某語言後提醒自然消失」,這一點需要兩邊同源才成立。

file: `scripts/lumos:56500`(`_tg_kind` 的 `.kt/.java` 字面值)
file: `scripts/lumos:55696`(`_RG_SRC_EXTS`,規則包用,不是這三道的來源)
file: `scripts/lumos:46454`(新增告警閘唯一有對應的那條)

severity: minor
blocking: 否。「宣告的程式語言」排除清單另立一個 `TEST_PROFILES` 旁的常數。profile 本身已是屬性字典(含 `exts`、`scaffold_ext`、`dir_mode` 等),別名也用 `TEST_PROFILES["node-vitest"] = ...` 這種就地寫法。把「是不是測試工具型」放進 profile 屬性,比旁邊一個集合更貼近既有做法。⚠ 計劃的理由是「新增 profile 時同一處看得到」,但這只是常數放哪裡的取捨。
引句:「排除清單寫成 `TEST_PROFILES` 旁邊一個常數,新增 profile 時同一處看得到」
file: `scripts/lumos:6295`
file: `scripts/lumos:6416`

severity: minor
blocking: 否。「測試檔判法」跟各道自己的既有判法不同。選擇點自己的是 `_choice_is_test`,它在 `_nodehome_is_test` 之外還加了 source set 名稱、`sharedTest`、`testing/test-utils` 路徑段這幾條規則。作弊比對自己的是 `_tg_kind`,走 `_rg_is_test_path`。計劃卻一律用裸的 `_nodehome_is_test`,並明說「不另加檔名規則」。對 `.cs` 來說差異多半很小,所以我判 minor。⚠
引句:「版面取被讀版本的檔案清單(同 `_choice_is_test` 的來源);兩道檢查用同一套,不另加檔名規則」
file: `scripts/lumos:80740-80752`
file: `scripts/lumos:56485-56505`

severity: minor
blocking: 否。計劃決定「新判斷自己讀 `.lumos/config.json` 一次」,另立一條讀設定的路徑。既有有兩種讀法:`load_platforms` 讀工作目錄,還會對壞 JSON 印 stderr 提醒;選擇點和架構目標則用 `_lumos_config_at_ref` 與 `_choice_skip_dirs_at`,讀範圍起點與主線分岔點那一版,避免被推送的提交自己改設定。
- 計劃選讀工作目錄,跟 `load_platforms` 一致,但跟選擇點那道不同。
- 把 `cfg=` 交給 `load_platforms`、避免重複印壞設定提醒,這一步是對的。
- 要不要用 ref 版,計劃沒講理由。⚠

引句:「新判斷自己讀 `.lumos/config.json` 一次」
file: `scripts/lumos:6503-6520`
file: `scripts/lumos:67863`
file: `scripts/lumos:80822`

## 4. 落點(lands_in 四篇)

`Systems/bound-tests-gate` 合理。它的 responsibility 寫明「推送前掛鉤的閘順序」,而且 `scripts/hooks/pre-push` 在它的 about_code 內。本次只改掛鉤的過濾樣式與測試,歸這一篇正確。

其餘三篇各有對應:
- `pitfalls-code-loop`:共用判斷與 `last_unseen`。
- `test-guard`:`test-guard` 文字與 `--json` 的 `unseen` 欄位。
- `規格閘`:`choice-points`。

沒有發現不對齊。有兩個旁證:
- 計劃新增 `_sc_changed_files` 的 timeout 參數,但我在 Systems 筆記裡沒找到提到它的節點,所以沒有第五個該補的家。
- `Systems/pitfalls-code-loop` 沒寫 responsibility(管 1 支檔),新增共用判斷後建議順手補,但這不屬於本問的不對齊。

不對齊共 6 條,其中 major 1 條

(已依指示刪除 `/tmp/lumos-seat-work/CSharp誠實層-沒檢查要講/架構對齊-sonnet`。)
