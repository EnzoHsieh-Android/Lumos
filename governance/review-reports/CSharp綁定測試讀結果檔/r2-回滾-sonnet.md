severity: major

我只審「回滾與退場」這個鏡頭。已讀完 r2-delta 與整份 308 行。

1. 選擇點那批自己的輕量退法(拿掉 `_CHOICE_LANGS` 的 csharp 那一列)會讓這份壞掉,兩份〈回退〉都沒對上
severity: major
blocking: 是 — 不改,實作者會讓選擇點那批用文件寫明的小退法退場,綁定測試閘跟著壞,而這份〈回退〉沒有順序與守衛可擋。
引句:「這份疊在那批之上,要一起退(〈落地順序〉)」
這份只寫「那批被撤回時要一起退」,沒寫順序,也沒有守衛(例如 `when-symbol` 回頭條件或測試)偵測依賴被拿掉。
- 這份靠 `_CHOICE_LANGS` 那一列的 `run_env`、`_choice_trx_read`、`_CHOICE_TRX_NOT_FAILED` 等。
- 選擇點那份計劃的〈回退〉第二種退法是「語言表的 `csharp` 那一列拿掉」,而且沒提這份。
- 拿掉那一列後,`_one` 讀 `run_env` 會取不到。每個 C# 綁定要嘛丟例外,要嘛被判 `no-trx` 而擋下。
- 沒有任何一邊提醒,退選擇點的人不會知道要先退這份。

file: `/Users/enzo/harness/lumos-csharp-l2b` 的 `cdd0f361d:docs/lumos-toolchain-knowledge/Projects/CSharp選擇點回指_計劃.md`〈回退〉:退法是「語言表的 `csharp` 那一列拿掉」,全節沒有出現本篇名。
file: `cdd0f361d:scripts/lumos:84246` 起的 `_CHOICE_LANGS`,C# 那列在 84295 帶 `run_env`。

2. RETIRE-IF 要人「逐筆判誤擋或真擋」,但治理帳的事件上做不到
severity: major
blocking: 是 — 不改,撤除條件永遠判不出來,機制只進不退,而〈回退〉整半退的唯一機械觸發就是它。
引句:「人逐筆判是誤擋(綁的那支其實跑過且通過)還是真擋」
`_bound_tests_log` 寫 `unfilterable` 時,只有 `gate`、`kind`、`hard`、`nodes`、`note`,加上 `secs` 這類欄位。這份新增的也只有 `lang` 與 `cs_reasons`。
- 沒有綁定名、沒有指令、沒有結果檔內容。結果夾在 `finally` 就刪了,事後無從驗證綁的那支有沒有跑過。
- `nodes` 是整批 `results` 的節點(`sorted({r[0] for r in results})`),不是證不出的那幾條。
- `commit` 是記帳當下的 HEAD 短 sha,不是被測內容(推送前閘跑時可能含未提交的改動)。
- 同一批若有 `red`,走 `red-*` 分支,不寫 `unfilterable`,那批的 `cs_reasons` 不會進帳。
- 沒寫「抽到 0 筆」(例如沒有 C# 消費專案接上、`unfilterable` 事件為 0)怎麼算。「不足就全看」會讓 0 筆也過,誤擋不會多於真擋,機制永遠不退。

file: `scripts/lumos:78232-78261`(`_bound_tests_log`)、`scripts/lumos:79122-79127`(`unfilterable` 只在沒有 `red` 時才記)、`scripts/lumos:2001-2020`(`commit` 是 `git rev-parse --short HEAD`)。

3. 〈回退〉第 7 項的 REVISIT 會在回退那次推送自己觸發,而且寫明不准結案
severity: major
blocking: 是 — 不改,回退那次推送會被自己寫的回頭條件點名處理,唯一能讓它過的做法(加 `[closed:]`)正好廢掉它存在的目的。
引句:「回退後逐個問接上的 C# 消費專案,設定裡的 C# 測試指令還是無尾巴的就請它加回」
這行寫 `[when-status:Projects/CSharp綁定測試讀結果檔_計劃=superseded]`,而第 7 項要在同一個回退提交裡 `lumos set ... status superseded`。
- 推送判定 `_drift_probe_check` 的規則是:終點成立、起點沒有或不成立,就列入「要處理」。這一行的條件在這次推送正好由假變真。
- 這一行是為「回退之後」的追問而設,卻在回退那一刻就成立。
- 實作者要嘛被擋,要嘛加 `[closed:]` 讓它過,而〈回退〉明說不加。
- 提醒的對象(消費專案)這一輪也做不到,屬於整體設計問題。我只讀了判定邏輯,沒跑推送閘,所以「預設擋下」那一步 ⚠ 交編排者核實。

file: `scripts/lumos:64200-64243`(`_drift_probe_check` 在 `verdict` 為真時放進 `must`)。

4. `decision-supersede` 必須帶 `--by`,而〈回退〉第 6 項禁止先記一筆新決策,而且漏了連鎖待辦單
severity: minor
blocking: 否 — 回退照做也能完成,但會留下沒指向任何東西的翻案與沒處理的待辦單,是收尾品質問題。
引句:「舊的標無效並指向翻回那筆,不另用 `decision-add` 記一筆,免得兩筆方向相反的決策同時有效」
- `lumos decision-supersede` 的 `--by` 是必填自由文字,沒有「翻回那筆」可指。
- 結果是舊決策標無效,圖譜裡再沒有有效決策說明為什麼加回尾巴,也沒記為什麼退。
- 成功翻案後會 `rel_cascade_create` 開一本連鎖帳並列出鄰居,要逐個 `confirm`/`prune`。〈回退〉七項都沒有這一步,doctor 的連鎖待辦會一直唸。

file: `scripts/lumos:91138-91141`(`--by` required)、`scripts/lumos:92434-92459`(supersede 成功後開 cascade 並列鄰居)。

5. 「單一平台的出口」對修正關卡不是出口,而這正是新建隔離工作樹冷建置撞逾時的場景
severity: minor
blocking: 否 — 計劃已寫「修正關卡例外」,只是沒給出口,實作者不會做錯,使用者會卡住。
引句:「修正關卡例外,它把有平台沒跑記成受波及合約測試那一項沒過」
- `cmd_loop_fix_check` 看到 `not_run` 就 `fail("bound-tests", ...)`。拿掉那個平台的 `test.run_cmd` 等於讓修正關卡永遠不過。
- 唯一的繞法是整道修正關卡的 `LUMOS_SKIP_FIX_CHECK`(`scripts/lumos:24849` 附近的提示字串提到它),這份〈回退〉沒寫。
- 〈實務隱患〉說修正關卡「每次都是冷建置,更容易撞到」逾時。最容易過不去的就是它,出口卻最缺。

file: `scripts/lumos:24846-24851`。

6. 回退後遺留的無尾巴設定,沒有機械擋,只靠「盡力」說明
severity: minor
blocking: 否 — 計劃已承認,而且只有新測試平台不理篩選卻照印 `Passed` 的窄情況才假綠。
引句:「處理是回退那次的說明加一句請各專案加回尾巴,這只是盡力」
- S8 已經有「C# 指令含 `TreatNoTestsAsError` 就印提醒」的 `hints` 管線。回退時把方向反過來(C# 自訂指令不含尾巴就提醒)是同一條管線、成本很低。
- 〈回退〉選擇不做。結果是假綠由別人事後自己發現,第 3 條那行回頭條件又觸及不到。
- 第 3 條若依我的建議改成能用,這條的急迫性才會降低。

其他已讀,無 finding:
- 〈到期重看〉與 RETIRE-IF:`when-test` 事件、落地後換成帶日期 REVISIT、`[closed:]` 作廢,三處前後一致。
- 回退後 `cs_reasons`、`lang` 留在治理帳:讀它的只剩被作廢的回頭條件,不影響別的讀者。`unfilterable` 事件走版控帳(`_GOV_LOCAL_PAIRS` 不含 `bound-tests`)。
- `_RAN_EVIDENCE` 的 `read_results` 旗標:退回只需還原那一列。非 C# 的列不受影響,`_ran_count` 只讀 `count_re`。
- 清理前綴常數與呼叫:第 2 項順序合理。前綴不重疊的條件有寫,比對那份自己的呼叫不動。
- `Systems/bound-tests-gate` 的 INVARIANT:紅、懸空、證不出都擋,新設計(`Failed` 判紅、`NotExecuted` 沒證據)與它不衝突,不影響。`Systems/guard-kill` 那句只動說明文字,不影響行為。

實務隱患類逐類判:
- 金流、對外送出:排除理由成立(只讀本機結果檔、寫本機暫存夾)。
- 不可逆:成立。殘骸是暫存區,`finally` 與一天後清理都可逆。
- 守衛面(推送前的閘):不能排除,已逐條寫。我只補第 3、5、6 條對回退的影響。
- 消費專案設定、治理帳欄位:舊設定相容與帳欄位殘留,見第 6 條與上面的無 finding 項。

子一範圍:無。

最嚴重 severity:major。blocking 共 3 條(第 1、2、3 條)。
