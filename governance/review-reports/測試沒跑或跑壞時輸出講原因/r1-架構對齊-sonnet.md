severity: minor

審查範圍:r1-snapshot.md(計劃 78d644e9f536)對照 `scripts/lumos`(`/Users/enzo/harness/lumos-toolchain-mmfix`)與 `scripts/hooks/pre-push`。我沒改任何檔,也沒跑測試。

**問 1 分層與依賴方向:對齊**
- 整個機制放在 `scripts/lumos` 同一支單檔,跟既有的閘一樣。新的共用摘錄函式,是把 `_kill_base_red_hint` 的「Gradle 改法加挑關鍵行」包起來,再讓 `_kill_base_red_hint` 改叫它。這跟既有方向一致。
- file: `scripts/lumos:33365` `_kill_base_red_hint` 已經是同時用 `_kill_gradle_tests_hint`(`:33343`)和 `_kill_fail_excerpt`(`:33320`)的包裝。
- 合約閘端呼叫殺傷力端的 `_kill_*` 函式不算跨層直呼,因為同檔已有先例。`_run_no_result_why` 用 `_kill_esc`(`:91791`);選擇點分組說明 `_choice_kill_group_say` 用 `_kill_gkey_label`(`:102828`、`:32829`)。計劃範圍 5 要在合約閘用 `_kill_gkey_label`,是同一種寫法。
- 旁路字典的掛法對齊。範圍 5「多一本旁路字典」沿用 `_BtTails`、`_BtReasons` 的做法,不改 `_run_bound_tests` 的簽名和回傳元組(file: `scripts/lumos:92043`、`:92055`、`:92221` 的說明)。
- 範圍 7 的新增告警閘只改一個樣式 `_cl_ok_forward_re`。這是既有的轉印機制(file: `scripts/hooks/pre-push:36`、`:714`)。掛鉤用 `2>&1` 收 check 的輸出(file: `scripts/hooks/pre-push:671`),所以新句子走標準輸出或標準錯誤都穿得過樣式,沒有串流問題。

**問 2 命名與錯誤處理:大致對齊,有兩處計劃沒講死(minor)**
severity: minor
  blocking: 否
  引句:「新增一支共用函式,輸入一次執行的完整輸出與平台根,回「Gradle 改法那一句(有才有)+ `_kill_fail_excerpt` 挑出的關鍵行」」
  說明:計劃沒給新函式的名字。使用端橫跨合約閘(`_run_bound_tests`)與殺傷力驗證(`_kill_base_red_hint`),命名前綴卻不一致:殺傷力那邊都是 `_kill_*`,合約閘這邊是 `_bt_*`、`_run_no_result*`。實作時要挑一個,不要再造第三種前綴。
severity: minor
  blocking: 否
  引句:「治理帳多一欄依模組分組的清單(有表才有;納進截斷規則)」
  說明:計劃的〈實務隱患〉把縮減講成「同一套」,但實際有兩套。合約閘的 `_bound_tests_log` 自己縮(先截 nodes 到 `_BOUND_LOG_NODES_CAP`、再截 `cs_items`),明說不呼叫 `_gate_event_fit`(file: `scripts/lumos:91405` 的說明,`_gate_event_fit` 在 `:2297`)。選擇點走 `_gate_event_fit`。範圍 5 的新欄要接進 `_bound_tests_log` 那套,範圍 4 的新欄才接 `_gate_event_fit`,計劃要寫明各接哪一套。
- 對齊的部分:
  - 失敗訊息開頭維持 `rc=`。
  - 原因冒號前維持「基準不綠沒跑」(`_CHOICE_BASE_RED`,file: `scripts/lumos:22447`)。
  - 範圍 4 的長度上限用既有的 `_CHOICE_REASON_MAX`(file: `scripts/lumos:98242`)。
  - 範圍 3 用 `_kill_excerpt_show`(file: `scripts/lumos:33385`),那支原本就是印失敗摘錄給人看的。
  - 選擇點安靜放行那行沿用 `[spec-gate 推送前] 選擇點:`(file: `scripts/lumos:103443`、`:103460` 的 `{P} 選擇點:`)。
- 治理帳新欄位的名稱計劃沒指定,既有的帳欄位名(`cs_items`、`cs_reasons`、`secs_kind`)是小寫加底線,新欄要照這個寫。⚠ 計劃沒給名字,我沒法判,交編排者在實作時對一次。

**問 3 第二種做法:沒有 major,有兩處要盯**
- 範圍 1 是把既有兩支函式統一接到合約閘,沒有另寫一套摘錄或截斷,符合「借既有」。
severity: minor
  blocking: 否
  引句:「`_run_no_result` 對任何測試平台(新判斷放在 C# 與 Python 兩個分支之前,不然那兩個分支先回值、輪不到它)」
  說明:既有 `_run_no_result` 是依平台分派。C# 看結果檔,Python 看 `_RAN_EVIDENCE` 的摘要行(file: `scripts/lumos:91773`)。docstring 還寫著「其他測試格式還沒有實測過的樣式不判」。新判斷改成不看平台、只看輸出文字,是新的分派方式。結構還是同一支函式,所以不判 major。但計劃〈不做〉又寫「其他平台(Maven、jest)不加」,與「任何測試平台」互相拉扯。建議寫成限定 Gradle 類平台,或在 docstring 同步改原則。
severity: minor
  blocking: 否
  引句:「跳過(`skipped`)與範圍算不出(`range-unavailable`)那張表沒有,新寫兩句」
  說明:計劃沒說這兩句放哪。`_BOUND_ZERO_REASONS`(file: `scripts/lumos:92861`)是「狀態鍵→一句話」的表,測試 `t_bound_tests_zero_kinds_listed_in_docs` 把它綁到手冊與帳類別。新句子該進這張表,或另有同形的表;若只在 `_cl_say_bound` 裡寫死字串,就是第二張句子表。這裡偏向「計劃沒講清」,所以標 minor。⚠ 這張表現有鍵有 `diff-unavailable`,與 `range-unavailable` 是否同一件事,我沒查證,交編排者確認。
- 範圍 4 新增「依組取摘錄接成一串」的函式。既有的 `_choice_kill_judge` 取第一支(file: `scripts/lumos:98824`,`next(...)`)。帳上另有 `merge_why`、`module_merge_kind` 這類依組的欄位(file: `scripts/lumos:98977`、`:98984`)。新函式是補缺口、不是重複,格式要對齊那兩個欄位,不要再創新的分隔寫法。

**問 4 落點:基本合理,有三點提醒**
- 範圍 4、7(選擇點)落到 `Systems/規格閘`,與現況一致。選擇點沒有獨立節點,「選擇點依模組換指令」那段本來就在規格閘裡。
- 範圍 1、5、6 落到 `Systems/bound-tests-gate`,範圍 3 落到 `Systems/guard-kill`,各自管對應的程式,合理。
- 四篇都已經很大:bound-tests-gate 約 81KB、規格閘約 200KB、guard-kill 約 114KB、pitfalls-code-loop 約 129KB。不必為此另開一篇,因為四篇各自的家都對得上。
- ⚠ 範圍 1 的「失敗時講什麼」統一規則要同時寫進 bound-tests-gate 和 guard-kill 兩個家。建議指定一篇為主、另一篇用 `[[連結]]` 指過去,避免兩邊各寫一份而漂移。
- ⚠ `Systems/pitfalls-code-loop` 沒寫負責範圍,而範圍 7 要把三道閘的放行句塞進去。要塞就先補它的負責範圍,或把句子的家放回 bound-tests-gate(`_cl_say_bound` 講的是合約閘狀態)。這點我判不準,交編排者。

總結:最高等級 minor,blocking 0 條。
