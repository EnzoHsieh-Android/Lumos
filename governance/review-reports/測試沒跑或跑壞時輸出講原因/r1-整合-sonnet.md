severity: major

先講固定席的判定:
- `Systems/bound-tests-gate` 的 ★INVARIANT★(unfilterable 要擋、rc1):不影響。S6 只改開頭字樣和 `hard` 欄,沒動判定。前提是實作時 `hard` 的值要跟 `bt_blocked` 一致,見第 8 條。
- `Systems/guard-kill` 的 rc 優先序:不影響。S3 只多印,不碰 `return 2`。
- `Systems/guard-kill` 的 `--json` 純度:spec 沒講新摘錄走哪個輸出通道,見第 5 條。

1. S2 把「Gradle 說篩選對不到」整個當成「一支都沒跑」,混合輸出會判錯。
severity: major
blocking: 是——實作者照字面做,會把真的有測試跑紅的輸出降成弱證據。
- 引句:「輸出裡有「任務不收 `--tests`」那相鄰兩行、或有 Gradle 的「No tests found for given includes」那一行時回真」
- 〈範圍〉2 的判準是「輸出裡有這一行」,但那一行只代表某一個任務沒對到測試。
- spec 自己的 PRIOR-ART 也說,多模組帶 `--tests` 時沒有那支測試的模組會這樣失敗。這時別的模組可能真的跑了、真的紅了,輸出裡兩種訊息並存。
- 照字面做,這種輸出會判成 weak,把真紅的證據降級。
- 預期值表三列(S2)都是單純輸出,沒有混合案例。
- 現有 Python 分支用 `_ran_count` 排除「有跑出支數」的輸出,Gradle 新判斷沒有對應的守衛。
- file: `scripts/lumos:91773` 的 `_run_no_result`,現有 Python 分支靠 `_ran_count` 判是否有結果。
- 只有「任務不收 `--tests`」那兩行是設定階段就失敗,才確定一支都沒跑。

2. S7 漏掉合約測試閘最常見的「沒真的跑」路徑 `whole-suite-deferred`。
severity: major
blocking: 是——推送時合約測試閘仍有一條安靜放行路徑,而這份計劃宣稱已補齊。
- 引句:「沒有圖譜、沒有綁定、沒有合約、沒有釘住的測試、改動算不出這五種沿用 `_BOUND_ZERO_REASONS` 的句子;跳過(`skipped`)與範圍算不出(`range-unavailable`)那張表沒有,新寫兩句」
- file: `scripts/lumos:92628` 的 `_bound_tests_check` docstring 列出的狀態還有 `whole-suite-deferred`,即低風險推送遇到不可過濾的測試指令時不跑。
- file: `scripts/lumos:106849` 的 `_cl_say_bound` 只處理 unfilterable、green、red、no-config,`whole-suite-deferred` 一個字都不印。
- 只有 `cmd_bound_tests`(`scripts/lumos:92945`)會印它,推送走的 `code-loop check` 不印。
- S7 的測試與預期值表都沒涵蓋這一狀態。
- 另外 `mech_only` 造出的 skipped 帶固定字句,沒有使用者的留痕說明,跟「跳過那句帶使用者的留痕說明」對不上。

3. 問題單結案條件跟〈範圍〉不一致。
severity: major
blocking: 是——〈範圍〉8 會把一個結案條件沒達成的點標成已修。
- 引句:「手冊缺口那篇第 10、11 點改已修,第 1 到 9 點照舊等它自己的回頭條件。」
- 該問題單的〈什麼條件算修好〉寫的是「推送前的彙總對每一道都印一行結論(含「沒有合約、沒跑」這種沒真的檢查的情形)」。
- 〈不做〉卻明說彙總區塊不改、整份清單留給拆相容那份計劃。
- 第 10 點只修了三道(合約測試閘、新增告警閘、選擇點),結案條件沒達成就標已修。
- 要嘛改成「第 10 點部分修,彙總那條留到後一份計劃」,要嘛把全部道的一行結論納進這份。
- file: 凍結提交 `78d644e9` 裡的 `docs/lumos-toolchain-knowledge/Issues/多模組實跑看到的手冊缺口與推送輸出.md`,`git show` 可讀。
- 同一篇的「再請沒有脈絡的代理照新手冊做一次」那條也沒被這份涵蓋。因為第 1 到 9 點本來就留著,這一條不算新落差。

4. S7 的「每條安靜放行的路」沒列舉,而且有幾條已經會印。
severity: minor
blocking: 否——實作者可以自己讀程式補,不會做出壞系統。
- 選擇點那一圈的出口不只一條。`_choice_push_scan` 有回 `"skip"` 的路。
- file: `scripts/lumos:103443` 和 `scripts/lumos:103501` 已經印了「[spec-gate 推送前] 選擇點…」開頭的行,spec 沒說哪幾條算新增。
- 新增告警閘的 `status` 為 `off` 與 `no-files` 時,`_cl_say_lint_ok` 什麼都不印(file: `scripts/lumos:106770`)。
- 〈範圍〉7 只說「乾淨時那一行」,這兩條安靜路徑沒著落。
- 預期值表每道只驗一條路。

5. S3 沒規定摘錄走哪個輸出通道,另有兩個呼叫端已經自己印摘錄。
severity: minor
blocking: 否——是重複輸出與通道選擇,不影響判定。
- file: `scripts/lumos:35520` 的結果行在非 `--json` 模式印在 stdout。
- 人裁路徑 `scripts/lumos:95668` 呼叫 `cmd_guard_kill` 沒有重導 stdout,接著 `scripts/lumos:95677` 又自己印一次「殺傷力那一次的失敗摘錄」。照 S3 加印後,同一段摘錄會印兩次。
- `kill-add --try` 路徑(`scripts/lumos:33832`)也走同一個函式。
- 選擇點那邊已用 `contextlib.redirect_stdout` 收起來(`scripts/lumos:100267`),不受影響。
- `--json` 時 rc2 不印 JSON 屬 INVARIANT 範圍外,但新摘錄若走 stdout,仍會破壞 `--json` 的 stdout 慣例,spec 應寫明走 stderr 或只在非 json 時印。

6. 〈實務隱患〉對修正關卡截字長度的描述與程式不符。
severity: minor
blocking: 否——只是長度數字寫錯,實作時看程式就會發現。
- 引句:「修正關卡把原因截 200 字」
- file: `scripts/lumos:29530`:修正關卡第 4 項對紅的測試是 `f"{m}:紅({str(detail)[:100]})"`,截 100 字。
- 200 字是 `_bound_tests_check` 註解講的 C# 判定表那條路,不是這條。
- S1 要求「Gradle 改法在前、關鍵行在後」,在 100 字內,放進去的是「rc=N + 改法」,關鍵行可能被截掉。預期值表 S1 沒驗經過修正關卡後的字面。

7. S2 的 weak 會在推送前那條路被記成逃逸,spec 的「效果只在規格閘那條路」說得太小。
severity: minor
blocking: 否——設計取捨,不會做出壞系統,但會讓逃逸帳多假陽性。
- 引句:「效果只在規格閘那條路(帶 noresult 旁路的)」
- `_spec_gate_judge_items` 同時服務規格閘條款、相依回歸、推送前與修正關卡第 4 項(file: `scripts/lumos:17749`)。
- 推送前那條路(file: `scripts/lumos:18983` 往下),判成 weak 且說明不在 `_ENV_MISSING_WHYS`、也不是 `_MODULE_CMDS_TAG` 開頭時,`real=True` 並呼叫 `_auto_escape`,記成「下游抓到的洞」。
- 「表寫錯、跑錯模組」是設定錯誤,同一段已經把模組指令表的錯因排除,新的 Gradle 弱證據原因該不該排除,spec 沒決定。

8. S6 的 `hard` 欄沒講怎麼接。
severity: minor
blocking: 否——實作者可以自己選接法,選錯會被 S6 的測試抓到。
- file: `scripts/lumos:91405` 的 `_bound_tests_log` 把 `hard` 寫死成 `kind == "red-blocked"`。
- spec 要求 unfilterable 在會擋推送時記真,卻沒說是加參數還是改 kind。
- 帳上種類名 `unfilterable` 要保持,所以只能加參數。
- 高風險路徑會呼叫兩次 `_bound_tests_check`(advisory 一次、再硬跑一次,file: `scripts/lumos:105685`),會寫兩筆帳,第一筆 hard 為假。spec 要說清楚週報的硬擋計數怎麼算。
- 這些新增欄位的讀端只有 `t_gov_split_decisions_stay_tracked` 一處被點名,其他讀 unfilterable 的統計沒盤點。

9. S5「文字輸出印依模組分組一行」沒說落在哪支函式。
severity: minor
blocking: 否——只是落點沒寫清楚,實作者看程式就能決定。
- 手冊缺口第 11 點針對的是推送輸出。推送走 `_cl_say_bound`,`cmd_bound_tests` 是手動指令(file: `scripts/lumos:92874`)。
- 兩處的 green 輸出格式不同,spec 沒指定是兩處都印,還是只印其中一處。

逐節結果:
- 〈為什麼〉「已讀,無 finding」。
- 〈用詞〉與〈需求原話〉:已讀,無 finding。
- 〈不做〉:已讀,第 3 條關聯見第 3 點。
- 〈依據來源〉、〈回退〉:已讀,無 finding(帳上新欄位是附加,見風險類)。

風險類逐類答:
- 併發:無。`_run_bound_tests` 的旁路字典是在平行跑完、回主執行緒判定時才填,新增的「模組與指令」字典同樣在 `_judge` 階段由主執行緒寫入。
- 效能:無明顯隱患。摘錄函式對最多 256KB 的輸出線性掃一次,每個不同指令只算一次。
- 資源:有一處要補。紅的說明欄接上最多 800 字的摘錄,`cmd_bound_tests` 與 `_cl_say_bound` 會列最多 6 支。治理帳 red 事件的 note 不放說明欄,不受影響,但 `reason` 會進程式輸出與逃逸帳 `--desc`(只取 `grep -m1` 第一行)。
- 回滾:成立。新欄位是附加,舊讀者不讀。
- 金流、對外送出、不可逆三類的排除:成立。S1 到 S7 只改印出與治理帳新欄位,不刪檔、不呼叫外部。

總結:最高等級 major,blocking 3 條。
