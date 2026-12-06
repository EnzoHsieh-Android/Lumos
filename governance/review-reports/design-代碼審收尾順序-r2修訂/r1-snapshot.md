---
type: project
status: doing
created: 2026-12-04
updated: 2026-12-06
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/pitfalls-code-loop
  - Systems/棧別提問表態閘
  - Systems/代碼審修正關卡
  - Systems/筆記內容審
  - Systems/存量漂移守衛
  - Systems/bound-tests-gate
  - Systems/派工鏡頭
  - Systems/每輪修補差異派工
related:
  - "[[Issues/修補只動測試時修正紀錄不知道指哪裡]]"
  - "[[Issues/情境題沿用舊答案時證據行號不跟著位移]]"
  - "[[Issues/放行檔要在表態前提交的順序沒人講]]"
  - "[[Issues/回頭重讀排在表態之後會讓表態與留痕重來]]"
  - "[[Issues/合回主線推送時表態與盲判要整份重來]]"
  - "[[Issues/派工鏡頭跨repo用不了的說明埋太深]]"
  - "[[Issues/推送前其他閘的範圍在合過主線時會多算]]"
  - "[[Projects/新分支首推會擋的閘改用真起點_計劃]]"
  - "[[Projects/實驗回饋小修第一批_計劃]]"
  - "[[Projects/回頭重讀指紋不因主線前進失效_計劃]]"
  - "[[Issues/無遠端repo本機check從空樹算]]"
  - "[[Issues/收尾順序第5步漏了回頭重讀]]"
  - "[[Issues/盲判寫入驗證沒讀後備票]]"
summary: |-
  WHY:推送前會擋的那幾步(遠端舊值全零或本機找得到時)與本機不帶範圍的 code-loop check、盲判樣板,起點一律問 _push_range_start(分岔點不是遠端舊值的祖先時改用分岔點);本機那邊的遠端舊值取同名遠端追蹤分支,不取上游設定 [出處:2026-12-04 功能分支合主線後重推被要求替主線帶進來的高風險改動留痕;2026-12-03 Android 小專案實驗 T26 本機 check 放行、推送卻擋] [因:掛鉤一般增量推送照用遠端舊值..頂端,合過主線就把別人的改動算進來;本機 check 自己算分岔點,兩邊範圍不同] [不選:繞法把遠端分支先指到主線(GitHub 會因頭等於基底自動關 PR);掛鉤另寫一份起點算法(推送閘接漂移檢查 r2 定下起點只算一處);遠端舊值本機找不到也走它(找不到主線時只查最後一個提交,比空樹鬆,舊計劃設計審 r2 否決、本案設計審 r1 三席再確認);本機拿上游設定當舊值(上游常是 origin/main,會回主線頂端、把主線新改動算成反向差,設計審 r1 三席實跑)]
  WHY:表態、留痕與放行檔照舊只對簿記檔豁免,收尾順序改由工具裡一份單源清單印給人(放行、回頭重讀產項目與擋下、表態過期、pass 擋下五處同一份),過期訊息點名是哪幾支非簿記檔害的 [出處:2026-12-03 Android 小專案實驗 T24、T25] [因:放行檔算進過期判斷是設計審否決過放寬的(實驗回饋小修第一批 r1 四席三席 major),筆記算進過期判斷在同一份計劃列為另案評估;卡的是順序沒人講] [不選:放行檔或純筆記改動不讓表態與留痕過期(舊否決,事後加放行或改合約行可繞過已審的判定)]
  WHY:情境題 --carry 帶舊答案時,依新舊段「材料起點」的行號差把 evidence 平移,舊答案沒記材料起點、evidence 不在舊材料內、或平移後不在新段範圍就清空並寫一句要重填 [出處:2026-12-03 Android 小專案實驗 T23;設計審 r1 三席] [因:段身分=檔名、材料原文、候選列、同文出現序號的雜湊,材料原文一字不差,所以材料內相對位置精確;段的 where 窗口跟著這次範圍的命中行走,範圍一變窗口就變,不能拿來算位移] [不選:段身分加行號(插一個函式就讓所有下方段重答);check 放寬 evidence 範圍(會放過真的指錯段);用 where 段首差平移(命中行隨範圍變,同材料會平移到錯行)]
  WHY:一個遠端都沒有、預設起點會算成空樹時,本機不帶範圍的 code-loop check 與盲判樣板改回放行(tier unknown、記 fail-open、原因句講推送閘第一次推送照舊從空樹算與 --diff 帶法);有遠端照舊 [出處:2026-12-06 使用者裁定原話「直接放行」;代碼審三輪資源席量到本 repo 形狀約 60 秒] [因:沒有遠端就推不了,推送閘第一次推送照樣整段看;本機每次都從空樹算整段歷史只是重] [不選:有遠端但沒主線也放行(下次推送就會用同一支算法擋,本機先看到就是議題 5 症狀 3 要的);只看沒有遠端不看起點(有本機 main 時分岔點便宜又有意義);用 _lens_default_remote 回 None 判(多遠端沒 origin 也回 None)]
  WHY:收尾順序第 ④ 步之後(含第 ⑤ 步折入)改了非簿記檔一律回第 ② 步往下走,只壓提交才回第 ③ 步,一句抽成常數 _FINISH_ORDER_BACK [出處:2026-12-06 修訂;代碼審三輪整合席] [因:回第 ③ 步會跳過回頭重讀,推送前 reread-check 又會擋並印第 2 步,工具自己前後不一;回頭重讀照範圍自己算候選與要處理的條目,沒有就直接過] [不選:照守不守檔分兩種(要人判哪支檔有筆記守,判錯就跳過);維持原句]
  WHY:合回主線沿用來源分支的盲判票改成逐格合併(目標分支那格沒有第一盲判才取後備那格,後備的仲裁只配後備的第一盲判),樣板、寫入驗證與 check 讀同一份格 [出處:2026-12-06 修訂;代碼審 r3 正確性席] [因:寫入驗證只讀目標分支的票,仲裁寫不進去;整段替換讓目標分支補一格就整段作廢] [不選:整段替換(現況);逐格但第一盲判與仲裁綁在一起(目標分支的仲裁丟掉);逐角色對稱(後備的仲裁是對另一張第一盲判判的)]
decisions:
  - content: 一個遠端都沒有(git remote 列不出任何遠端)、本機不帶範圍的 code-loop check 預設起點會算成空樹時,改回放行(像判不了那條出口:不擋、tier unknown、記 fail-open,原因句講為什麼放行、推送閘第一次推送照舊從空樹算、怎麼帶 --diff 自己跑);有遠端(含遠端還沒有主線)照舊從空樹算;推送閘不改。翻掉本篇〈實務隱患〉初版「在 main 上、遠端沒有 main 或沒有遠端:改後從空樹算、照擋」的「沒有遠端」那一半。
    id: d1
    context: 使用者 2026-12-06 裁定,原話「直接放行」。代碼審 code-代碼審收尾順序 三輪(r1 正3、r2 源2、r3 正2 源1 通1)都以方向變嚴放行並交人裁;資源席量到本 repo 那種形狀約 60 秒、整段歷史都要表態。議題 Issues/無遠端repo本機check從空樹算。
    why_chosen: 沒有遠端就推不了,推送閘第一次推送照樣從空樹看整段,本機先看只是每次都重;同類工具(pre-commit、lefthook)沒有推送目標時也不替人掃整段、讓人自己帶範圍;本 repo _codeloop_pass_choice 已有「沒有遠端,留給推送前判」的先例。判定只用 git remote 有沒有遠端:有遠端但沒主線不放行(下次推送就會被同一支算法擋,本機先看到才是議題 5 症狀 3 要的同一範圍)。
    decided: 2026-12-06
    valid: true
---
# 代碼審收尾順序_計劃

## 白話

代碼審快收尾的那一段(選擇點、回頭重讀、表態、盲判、留痕、帳本提交、推送)有六個地方讓人白做工,另加今天實際撞到一次。像搬家時「先打包還是先叫車」沒人講,順序一錯整車貨卸下來重裝。這份計劃用三條統一規則收掉大部分,剩下的逐點補:

1. **推送範圍起點只算一處**:推分支時會擋的那幾步、本機不帶範圍的 `code-loop check` 與盲判樣板,起點都問同一支 `_push_range_start`。功能分支合過主線就從分岔點算,不再把主線帶進來的別人改動算成這次的;本機檢查跟推送看同一段。遠端舊值本機找不到(force-push 後沒 fetch)照舊從空樹算,不變鬆。
2. **收尾順序一份單源**:工具裡放一份有順序的清單,五個會讓人「做完才發現要重來」的訊息都印它、兩份手冊照它寫;表態過期時點名是哪幾支不是簿記檔的檔害的。過期規則本身不放寬(舊否決,見下節)。
3. **內容沒變、只是位置動了,紀錄跟著平移**:情境題 `--carry` 依材料起點的位移平移證據行號;盲判紀錄跟著表態的來源分支走(段身分本來就綁材料內容)。

逐點補的:修正紀錄多一個「測試缺口」類別、只改測試時提示 `at` 指測試檔;回頭重讀的報告有預設存檔位置;合併提交首推空樹時講明為什麼不認合進來那一側;推送時簽出的版本跟被推的不同要提醒;跨 repo 派工的說明拉成派工步驟第一條;合主線後回頭重讀要求重對照,先診斷、不預設結論。

**2026-12-06 修訂**(代碼審三輪放行延後的三件,各有議題):
- 一個遠端都沒有的 repo,本機不帶範圍的 `code-loop check` 不再從空樹算整段歷史,改回放行並講清楚為什麼、怎麼自己帶範圍(使用者裁定原話「直接放行」);有遠端照舊,推送閘不改。像家裡還沒裝門鈴,就不用每次出門前把整棟樓巡一遍——真要搬出去(第一次推送)時,門口那關照樣整棟查。
- 表態之後(含審查折入)又改了非簿記檔,一律回第 ② 步往下走:回頭重讀自己判有沒有要重新對照的篇,沒有就直接過;原本寫回第 ③ 步,會跳過回頭重讀。
- 合回主線沿用來源分支的盲判票時,寫入盲判的驗證跟樣板、推送前核對讀同一份票;目標分支某段只寫了部分格,其他格照用來源分支的票(逐格合併),不再因補寫一格就整段作廢。

## 為什麼

- 2026-12-03 新 Android 小專案全流程實驗,工具毛病紀錄 T19、T21、T23、T24、T25、T26 六條(各自的議題見 related)。
- 2026-12-04 實測:功能分支把主線 merge 進來後重推,推送前的 code-loop 檢查從遠端舊值算範圍,把主線帶進來別人的高風險改動算成這次的、要求高風險代碼審留痕;用主線分岔點算就過。當場的繞法是先把遠端分支 ref 指到主線再推,GitHub 因頭等於基底自動關了 PR、要重開。同一次重推前,回頭重讀閘也要求把 5 篇重新對照(當時沒留現場,形狀不明,見範圍 10)。

## 舊否決比對

- 「放行檔(`.lumos/lint-waivers.json`)算簿記、提交它不讓表態與留痕過期」:[[Projects/實驗回饋小修第一批_計劃]] 設計審 r1 四席三席判 major(另立第二份簿記清單、連帶放寬修正關卡與資安背書等六個入口、事後加放行可繞過已審的判定),整項拿掉。本案不重提,改走規則 2(順序單源加過期訊息點名)。
- 「純筆記提交讓表態過期」:同一份計劃〈不做〉列為「夾帶面更大,另案評估」(不是設計審否決,是那一版的範圍刀)。本案同樣不放寬:筆記裡有 ★INVARIANT★ 合約行,`pitfalls` 也會因「改到存著已登記殘留的筆記」升 high,留痕之後改筆記不重審等於合約行可以不經審查改掉。
- [[Systems/pitfalls-code-loop]] 的 WHY「手動 code-loop check 不帶範圍時,主線候選多加本機 main/master」(2026-10-13,本機主線可能有還沒推的提交):本案保留,只在目前簽出的就是 main 或 master 時把它自己從候選拿掉——它被當成自己的主線,才會印「merge-base == HEAD」放行(議題 5 症狀 3)。
- [[Projects/新分支首推會擋的閘改用真起點_計劃]]〈不做〉把「CI、一般增量推送的範圍」排出那一版,〈天花板〉1 把「合過主線」留給 [[Issues/推送前其他閘的範圍在合過主線時會多算]];本案就是接那一半,沿用它選定的 `_push_range_start`,不另起算法。
- 同一份計劃〈不做〉與 WHY〔不選〕的「遠端舊值本機找不到也走 push-range」(設計審 r2 兩席實跑:找不到主線時只查最後一個提交,比空樹鬆):本案**維持**——掛鉤只在遠端舊值全零或本機找得到時問 push-range,找不到照舊空樹;舊計劃的條款 S5(綁 `t_prepush_newbranch_tip_on_main`)照綠;本案對應條款是 S18。
- 本篇〈實務隱患〉初版那句「在 main 上、遠端沒有 main 或沒有遠端:改後從空樹算、照擋」:2026-12-06 使用者裁定(原話「直接放行」)把「一個遠端都沒有」那一半翻掉,改回放行(決策紀錄見本篇 decisions;議題 [[Issues/無遠端repo本機check從空樹算]]);「有遠端、遠端沒有 main」那一半維持。代碼審三輪(r1 正3、r2 源2、r3 正2 源1 通1)都以「方向變嚴、跟第一次推送同口徑」放行,裁定要的是另一個取捨:沒有遠端時本機不卡、第一次推送才一次看整段。
- 本篇範圍 4 初版「第一盲判與仲裁一起沿用,不跟目標分支的票混」「整段沒有票才沿用」:2026-12-06 修訂改成逐格合併(做法 17)。「不混後備的仲裁」保留成「後備的仲裁不配到目標分支自己的第一盲判上」(`t_blind_judge_follows_carried_branch` ⑥ 照綠);「整段」那半翻掉,理由是代碼審 r3 正確性席實讀:目標分支補一格就讓整段後備作廢、仲裁寫不進去。
- 收尾順序初版「⑤折入改了非簿記檔、或要再壓提交,回第 ③ 步」:設計審 r1 沒討論過回第 ② 步(r1 收貨 G7 只補了審查迴圈那一步),代碼審三輪整合席都提、以「改計劃要回設計審」放行;2026-12-06 修訂改回第 ② 步(做法 16)。
- [[Systems/pitfalls-code-loop]] 的 REVISIT(2026-11-13,表態適用範圍那一步仍用 `_mainline_ref`):本案不動表態範圍 `_codeloop_disp_range`——功能分支上它本來就改用「主線..版本」的分岔點、不吃 check 的範圍;只有在主線上它吃 check 傳進來的範圍,那時跟盲判樣板同一個範圍(範圍 1)。那條 REVISIT 照留,到期照它自己的條件判。

## 用詞

- **會擋的範圍**:推送前掛鉤 `pp_block_range_for` 算出、餵給波及計算、風險分級、規格閘、code-loop check、逃逸記帳的那段範圍。
- **主線分岔點**:`_push_range_start` 算的起點——頂端跟主線候選的最佳共同祖先;每一個分岔點都是遠端舊值的祖先時才用遠端舊值(一般增量推送)。
- **本機的遠端舊值**:本機不帶範圍跑 check 或盲判樣板時,拿來代替 pre-push 給的遠端舊值的那個提交:`<分支>@{push}` 解得出、而且解成 `refs/remotes/<遠端>/<同名分支>` 時用它;否則用 `refs/remotes/<遠端>/<分支>`(遠端照 `_lens_default_remote` 選);都沒有就當全零(新分支首推)。**不讀上游設定**(`<分支>@{upstream}`)。
- **收尾順序**:①改碼、選擇點處置與放行 → ②回頭重讀、筆記內容審與改筆記 → ③壓提交或 rebase → ④表態(含情境題盲判;派審查前做)→ ⑤審查迴圈與折入 → ⑥凍結判定與 `code-loop pass` → ⑦只提交帳本 → ⑧推送。第 ④ 步之後(含第 ⑤ 步折入)又改了非簿記檔,回第 ② 步往下走(回頭重讀照範圍自己算有沒有要對照或要處理的,沒有就直接過;第 ④–⑥ 步一定要重來);只要再壓提交、沒改檔,回第 ③ 步。(2026-12-06 修訂,這句就是常數 `_FINISH_ORDER_BACK` 的全文,不含句尾句號;原句「⑤折入改了非簿記檔、或要再壓提交,回第 ③ 步」,見範圍 2。)
- **完全沒有遠端**:`git remote` 一個遠端都列不出來(2026-12-06 修訂,範圍 1)。有遠端、只是遠端還沒有主線(或還沒 fetch)不算;`git remote` 本身跑失敗也不算(當成有遠端,照舊從空樹算)。
- **簿記檔**:`_BOOKKEEPING_FILES` 與 `_BOOKKEEPING_DIRS` 列的帳本與卷證;只有它們的改動不讓表態與留痕過期(簿記資料夾裡的程式檔例外,見 `_codeloop_bookkeeping_code`)。
- **段身分**:情境題一段的身分 = 檔名、材料原文、候選列集合、同文出現序號的雜湊;不含行號,也不含命中窗(where)。
- **材料起點**:段的材料範圍(`material`)第一行的行號;同段身分的兩版之間,材料起點差就是程式整段的位移。

## 範圍

1. **推送範圍起點單源**(議題 5、今天的現象、[[Issues/推送前其他閘的範圍在合過主線時會多算]] 的 code-loop 那一半):
   - 掛鉤 `pp_block_range_for`:推 `refs/heads/*`、遠端舊值全零**或本機找得到**時問 `lumos push-range`(原本只在全零時問);遠端舊值本機找不到照舊 `pp_range_for`(空樹)。
   - 本機:`_codeloop_default_range`(code-loop check 與 `code-loop blind-judge --template` 不帶 `--diff` 時共用的那一支)在頂端就是 `HEAD`、`HEAD` 是分支時,拿〈用詞〉的「本機的遠端舊值」、`refs/heads/<分支>`、那個遠端名交給 `_push_range_start`,主線候選照推送閘(推送閘已排除這次被推的那條,本機也照此)再加本機 main/master(拿掉目前簽出的分支自己)。分離 HEAD、或 `--at-sha` 指的不是 `HEAD`,照現行 `_lens_default_base`。
   - 本機主線沒有未推提交時,本機跟推送算出同一個起點(一個遠端都沒有、起點會是空樹時例外,見下一條)。
   - **完全沒有遠端時本機放行**(2026-12-06 使用者裁定,[[Issues/無遠端repo本機check從空樹算]]):上一條那條路(`HEAD` 是分支)算出的起點是空樹、而且〈用詞〉的「完全沒有遠端」成立時,`_codeloop_default_range` 不從空樹算,改走放行出口——形狀跟「判不了」那條一樣(不擋、tier `unknown`、記一筆 fail-open 帳),原因句講清楚三件事:為什麼放行(一個遠端都沒有、也沒有主線可比,從空樹算等於整段歷史)、推送閘第一次推送照舊從空樹算、要自己判怎麼帶 `--diff`。只有這一種形狀改:有遠端(遠端還沒有主線、只有 develop、還沒 fetch)照舊從空樹算、照擋;沒有遠端但找得到主線(在功能分支上、本機有 main/master)照舊從分岔點算;分離 HEAD、`--at-sha` 不是 `HEAD` 照舊 `_lens_default_base`。`code-loop blind-judge --template` 不帶 `--diff` 走到同一個出口時印同一句、回 0、沒有段(不印「算不出改動範圍」);`code-loop pass` 照它對「判不了」的現行處理。推送閘、CI 不改(推送閘吃 `--diff`,沒有遠端也推不了)。
2. **收尾順序單源**(議題 3、4):scripts/lumos 新增常數 `_FINISH_ORDER`(八步短句)與 `_finish_order_hint(步驟)`;五處印它並各帶自己的步驟:`cmd_lint_waive`(所有放行種類都算第 ① 步的改動:放行檔不是簿記檔,表態或 pass 之後才放行,第 ④–⑥ 步要重來;情境段放行多半在第 ④ 步才遇到,印的步驟仍是 ①,並講明放行之後要重表態)、`reread-prepare` 結尾與 `reread-check` 擋下(第 ② 步)、表態過期(第 ④ 步)、`code-loop pass` 因表態或留痕過期擋下(第 ⑥ 步)。`_codeloop_record_valid_ex` 判「之後動了代碼」時,原因句列出最多 5 支不是簿記檔的檔名(多的寫還有幾支),全是簿記檔、卻因簿記資料夾裡有程式檔而失效時列那幾支程式檔;判「記錄的版本不是目標的祖先」時,原因句講「記錄之後壓過提交或 rebase(第 ③ 步)」。skills/lumos-code-loop/SKILL.md 與 skills/lumos-project-notes/commands/06-代碼審與推送.md 各放一份同順序的〈收尾順序〉清單,並改掉跟它衝突的舊順序句。**2026-12-06 修訂**([[Issues/收尾順序第5步漏了回頭重讀]]):「回哪一步」只剩一條規則,就是〈用詞〉收尾順序那句。這句抽成一個常數 `_FINISH_ORDER_BACK`(新增常數,跟 `_FINISH_ORDER` 放一起),`_finish_order_hint` 與兩份手冊〈收尾順序〉(第 5 條與節尾那句)都照它;原本「第 ④ 步之後改了非簿記檔,第 ④–⑥ 步要重來」與「第 ⑤ 步折入…回第 ③ 步」兩句併成這一句。
3. **情境證據平移**(議題 2):`_kt_sit_template` 每段多寫一欄 `material`(檔:起-訖,材料範圍);`--carry` 帶舊答案時,舊答案那段有 `material`、跟新段同檔、evidence 行號落在舊材料範圍內,就照「新材料起點 − 舊材料起點」平移(同段身分必同檔);平移後不在新段的 where 範圍內、舊答案沒有 `material`(本案之前寫的)、或 evidence 不在舊材料內(段身分含檔名,同段必同檔),清空那列 evidence 並加 `note` 要重填。
4. **盲判跟著表態來源分支**(議題 5):`--dispositions-template --carry --branch <來源>` 在情境題那一項寫 `carried_from: <來源>`(跟一般題的 `carried` 旗標同一層);`code-loop dispositions` 寫帳時讀它,跟寫入分支不同才記進表態紀錄的 `carried_from`,來源分支在治理帳沒有表態紀錄就擋下 rc2 講明;核盲判時目標分支某段**整段**沒有任何盲判票,改讀 `carried_from` 那個分支同一段身分的票(第一盲判與仲裁一起沿用,不跟目標分支的票混);只跟一層,不往來源分支自己的 `carried_from` 再追。**2026-12-06 修訂**([[Issues/盲判寫入驗證沒讀後備票]],取代上一句的「整段」與「不跟目標分支的票混」):①後備票的併法改成**逐格**——同一段身分、同一列的那一格,目標分支那格有第一盲判就整格照用目標分支的(不配後備的仲裁);沒有第一盲判才取 `carried_from` 那個分支那格的第一盲判,仲裁先取目標分支的、目標分支沒有才取後備那格的(細節見做法 17);②`code-loop blind-judge` 的樣板、寫入驗證(含「仲裁要先有第一盲判」與「整份格都已有紀錄就擋」)與 `code-loop check` 讀同一份合併後的格:讀法只在 `_kt_bj_read` 一處,`carried_from` 從表態情境題那一項取也只在一支小函式;寫入路徑跟樣板用同一次讀出的格,不各讀各的。
5. **修正紀錄測試缺口**(議題 1):`_FIX_CHECK_CATEGORIES` 加 `test-gap`;`--record-template` 的提示寫明「只改測試時 `at` 寫測試檔:測試函式、category 填 test-gap」;`_fix_item_record` 擋「標了已修但沒有改動」時,base..修正後改到的檔裡有測試檔(用 `_walk_test_files` 那套專案測試檔判法,不做測試名對檔),就在原因後面接同一句提示。`test-gap` 跟其他類別一樣算進「同類連兩輪」(只有 other 不算,現行規則不改)。
6. **回頭重讀報告預設位置**(議題 4):`reread-prepare` 對每份項目檔印一個報告路徑(項目檔同資料夾——回頭重讀的工作目錄,不進版控、14 天自動清——檔名把 `.md` 換成 `-report.md`),派法那句改成「把報告存到這個路徑」;`reread-record` 的 `--report` 改成選填,不帶就讀那個預設路徑,讀不到照舊 rc2 並印它找的是哪個路徑。派工詞範本 `scripts/templates/note-audit-reread.md` 不改(改字要升版並重跑實驗)。
7. **合併側首推講理由**(議題 5):`_codeloop_merge_side`(已經在拿母的那一支)遇到起點是空樹或全零、而目標版本是兩個母的合併提交時,在不認的原因接一句「推送範圍從空樹算(遠端還沒有這個分支),認不了合進來那一側;在這個分支用 `--carry --branch <原分支>` 帶表態、重記留痕」;`_merge_side_start` 的回傳不改,不是合併提交照舊不講。`--dispositions-template --carry` 讀不到目標分支任何表態時,stderr 印「這個分支沒有表態;要帶別的分支的答案加 --branch <分支>」。
8. **簽出與被推版本不同要提醒**(議題 5):掛鉤在跑讀工作目錄的那幾道(裁判簽名、測試)之前,對推 `refs/heads/*` 的每個 ref,本地頂端不等於 `HEAD` 時印一句「目前簽出 <短碼>,被推的 <ref> 是 <短碼>;簽名與測試讀工作目錄,驗的不是被推的版本」;推標籤與刪除 ref 不比(只比推 `refs/heads/*` 而且不是刪除的)。只提醒,回頭條件見 REVISIT。
9. **手冊**(議題 5、6):兩份手冊加「合回主線再推」一條(`--carry --branch <原分支>`、盲判跟著來源分支、範圍怎麼算、合主線後留痕必失效要重跑 pass);兩份手冊的派工步驟第一條都拉成「會談開在別的 repo 時」:派工鏡頭算不出範圍、照 `LUMOS-LENS:` 說明從目標 repo 的會談派,或手跑 `lumos impact --diff` 貼進派工詞(SKILL 放在第 2 步派工子條目的第一條;06 在派工那一節開頭另起一條,不再只放表格那一列)。
10. **合主線後回頭重讀要求重對照**(今天的附帶現象,根因未確認):本案**只診斷、不改指紋、不預設結論**。重現測試造三種候選形狀各跑一次,把哪幾種會重問寫進本篇〈範圍 10 診斷結果〉:(a)合進分支的主線比本機遠端追蹤 ref 新(本機 main 領先或沒 fetch)——[[Projects/回頭重讀指紋不因主線前進失效_計劃]] 已記這種會多列;(b)主線改到分支改動前後三行內或外層行——既有設計刻意多擋;(c)算不出分岔點退回 v1。三種都不是今天的現象,就開 Issue 另案。條款 S16 只守既有行為「已 fetch、主線改在遠處不重問」。

## 不做

- 放行檔或純筆記改動不讓表態與留痕過期(理由見〈舊否決比對〉)。
- 遠端舊值本機找不到的推送改走 push-range(會變鬆,舊否決維持)。
- 每支檔有家與筆記形狀擋的起點(各有自己的推導;仍歸 [[Issues/推送前其他閘的範圍在合過主線時會多算]])。
- 表態適用範圍 `_codeloop_disp_range` 的主線判法(歸 [[Systems/pitfalls-code-loop]] 既有 REVISIT)。
- CI 的 code-loop check 範圍(CI 只在推主線與合併請求時跑,推主線本來就從主線自己的舊值算)。
- 簽出與被推版本不同時擋下(先提醒、量誤報,REVISIT 再判)。
- 回頭重讀派工詞範本改字(要升 `_NOTE_REREAD_PROMPT_VERSION` 並重跑實驗,成本不成比例)。
- 回頭重讀指紋的算法(範圍 10 只診斷)。
- 自動把表態或留痕重記一次(仍要人或 AI 照順序重跑;工具只講清楚順序與原因)。
- 有遠端但遠端還沒有主線的 repo 本機放行(2026-12-06 修訂只放「一個遠端都沒有」那種;理由見做法 15)。
- 推送閘沒有遠端時的行為(沒有遠端推不了;推送閘吃 `--diff`,不走本機預設範圍)。
- 代碼審 r3 架構對齊席提的「`carried_from` 三處各讀三份資料」整併(那三處讀的是三份不同的帳:表態寫帳、合併側的帳、工作目錄的帳;本次只把盲判樣板與寫入兩條併成同一次讀)。

## 做法

1. 掛鉤 `pp_block_range_for`:條件改成「`refs/heads/*`,而且遠端舊值全零或 `git cat-file -e` 找得到」才問 `lumos push-range`;失敗或怪輸出照舊退回 `pp_range_for`(一般增量時就是遠端舊值..頂端,同今天);被訊號中斷照 `pp_stop_if_signaled` 停下。退回時的說明句改成不分首推與增量;掛鉤〈中斷就停〉清單裡「新分支首推起點(push-range)」的閘名與 `t_prepush_interrupt_stops_every_gate` 認的字樣同步改成不分首推;`t_prepush_newbranch_tip_on_main` 的 ⑥(push-range 失敗退回)期望的說明字樣跟著改,⑤(舊值找不到照舊空樹)不動、照綠。
2. `_codeloop_default_range(repo_root, tip_sha, tip_ref)`:`tip_ref` 是 `HEAD`(或 `tip_sha` 等於 `HEAD`)而且 `HEAD` 是分支時,照〈用詞〉取本機的遠端舊值(`git rev-parse --symbolic-full-name <分支>@{push}` 一次,解不出或不是同名遠端追蹤分支就讀 `refs/remotes/<遠端>/<分支>`),交給 `_push_range_start`;`_push_range_start` 多一個選填參數收「另加的主線候選」,本機呼叫時傳本機 main/master 裡不是目前分支的那幾個——這份清單抽成一支小函式,`_lens_default_base(include_local=True)` 改叫同一支(推送閘不傳,行為不變)。回 None 照「頂端已在主線上,沒有新東西」放行;回 `_PUSH_START_UNKNOWN` 照現行「算不出 merge-base」fail-open 記帳;回空樹時範圍寫 `<空樹>..<頂端>`,空樹取 `_drift_empty_tree`(SHA-256 的 repo 也對;一個遠端都沒有時改走放行出口,2026-12-06 修訂,見做法 15);起點等於頂端照現行「merge-base == HEAD(無 branch diff)」放行。check(`_codeloop_guard_verdict` 不帶 `diff_range`)、`code-loop pass` 的 mech_only、`_kt_bj_segments` 不帶 `--diff`,都經這一支,範圍一致。
3. `_FINISH_ORDER`(八步的短句清單)與 `_finish_order_hint(step)`:回一段「收尾順序:①…⑧;你在第 N 步;<`_FINISH_ORDER_BACK` 那句,見做法 16>;第 ⑦ 步只提交簿記檔,不讓前面重來」(2026-12-06 修訂前是「第 ④ 步之後又改了非簿記檔…第 ④–⑥ 步要重來;第 ⑤ 步折入改了非簿記檔、或要再壓提交,回第 ③ 步」兩句);五個印的地方各傳自己的步驟號(放行一律傳 1)。兩份手冊的〈收尾順序〉節逐條照抄短句;守衛測試從程式讀常數、比對兩份手冊同順序出現。手冊裡跟它衝突的舊句(SKILL〈先表態〉那一句、06 的「筆記內容審 → 代碼審留痕 → 推」與表態那段)改成指到〈收尾順序〉。
4. `_codeloop_record_valid_ex`:「之後動了代碼」那句帶檔名——過濾掉簿記檔之後的清單取前 5 支(檔名過 `_kill_esc`);全是簿記檔、卻因簿記資料夾裡有程式檔而失效時,列那幾支程式檔(`_codeloop_bookkeeping_code` 現在回布林,加一個回清單的版本,原布林版改叫它)。「不是祖先」那句加「記錄之後壓過提交或 rebase(第 ③ 步)」。這支只負責原因句、不印收尾順序(它有六個呼叫端,語境各不同);收尾順序由範圍 2 的五個印的地方各自接。表態過期訊息走 `_codeloop_record_valid_ex` 的原因句(實作時讀表態那一道確認;不是走它的,同樣在那一道的原因句列檔名)。
5. `_kt_sit_template`:每段多寫 `material`;舊答案的 segments 讀 `seg`、`rows`、`where`、`material` 四欄;平移寫成小函式 `_kt_sit_shift_evidence(old_material, new_seg, evidence)`,回 (新 evidence 或空字串, 要不要加 note)。表態驗證對情境題段的欄位不擋多出來的 `material`(實作時讀情境題段的驗證確認;要放寬就只多認這一欄)。
6. 情境題那一項加 `carried_from`(樣板寫、寫帳讀、跟寫入分支不同才進紀錄、來源沒表態紀錄擋 rc2);紀錄裡同樣放在情境題那一項下、欄名相同;表態驗證對情境題項只多認 `carried_from` 這一欄;`--carry` 的來源就是寫入分支時,舊紀錄裡已有的 `carried_from` 照帶進樣板(不會因在主線上再 carry 一次而消失);人手改樣板寫的 `carried_from` 照同一條驗(來源要有表態紀錄);後備票跟目標分支自己的票走同一套核對(含 spec 欄對這次的計劃名單重驗),不另放寬;`_kt_bj_read` 多收一個後備分支參數,對「目標分支整段沒有票」的段才讀後備分支同段身分的票,第一盲判與仲裁一起取(`_kt_bj_check` 只吃算好的格);**2026-12-06 修訂:併法改成逐格,見做法 17**。合併提交認合進來那一側(`_codeloop_merge_side` 傳 `raw`)的路照舊;兩條並存的分工:合併側管「推的是合併提交、合進來那一側的帳可讀」,`carried_from` 管「遠端還沒有這個分支、合併側不適用」。
7. 修正關卡三處(類別常數、骨架提示、擋下原因的提示句)。
8. `reread-prepare` 印預設報告路徑;`reread-record` 參數改選填、預設路徑由項目檔路徑推出。
9. `_codeloop_merge_side` 不認的原因接理由句;`_dispositions_template` 讀不到目標分支表態時的 stderr 一句。
10. 掛鉤加簽出比對那一句(`git rev-parse HEAD` 一次,跟每個推 `refs/heads/*` 的 ref 的本地頂端比)。
11. 手冊兩份:〈收尾順序〉節、合回主線一條、跨 repo 派工拉到派工步驟第一條;06 與 SKILL 原本散落的順序句改成指到〈收尾順序〉。
12. 回頭重讀診斷測試(範圍 10)先寫,三種形狀的結果寫進本篇〈範圍 10 診斷結果〉。
13. 掛鉤與測試檔是錨點檔,改完要對話核可後簽名。
14. 寫回:lands_in 八篇各補一條 WHY 或改既有句(兩份手冊的家是 [[Systems/每輪修補差異派工]]);六篇議題寫明修法後結案;[[Issues/推送前其他閘的範圍在合過主線時會多算]] 先補一段「code-loop 那一半」的現象與本案修法再結那一半(家與筆記形狀那兩道照開著);[[Issues/回頭重讀排在表態之後會讓表態與留痕重來]] 的驗收句「派工詞範本寫明報告存哪裡」改寫成「`reread-prepare` 印預設報告路徑」再結案(範本不改,見〈不做〉)。2026-12-06 修訂另補:兩份手冊〈合回主線再推〉的「main 某段整段沒有盲判票時沿用原分支同一段身分的票」與 [[Systems/棧別提問表態閘]] 講「目標分支整段沒票才沿用」的 WHY 改成逐格(做法 17);三篇 2026-12-06 議題照修法結案。
15. **完全沒有遠端時本機放行**(2026-12-06 修訂,範圍 1):`_codeloop_default_range` 在 `_push_range_start` 回 `_EMPTY_TREE_SHA` 時才多問一次 `git remote`(其他形狀不多花 git);輸出切詞後是空的才算「完全沒有遠端」,`git remote` 跑失敗(`_lens_git` 回 None 或 rc 非 0)當成有遠端、照舊換成這個 repo 的空樹。成立時回 `(版本本身, None, <放行原因句>)`,原因句是一個新增常數 `_CODELOOP_NO_REMOTE_NOTE`(新增常數),內容:「沒有任何遠端、也沒有主線可比:不帶範圍的本機 code-loop check 不判(要判就是從空樹算整段歷史);推送閘第一次推送照舊從空樹算。要自己判:`lumos code-loop check --diff <起點>..HEAD`,整段歷史用 `--diff $(git hash-object -t tree /dev/null)..HEAD`」。check(`_codeloop_guard_verdict` 不帶範圍那段)看到原因句是這個常數時:先 `kg.disarm_unseen()`(範圍是 None,不取消會多印一行「git 讀不到」的沒看提醒,同「merge-base == HEAD」那條的做法),再 `_gate_failopen(repo_root, "code-loop", 原因句)` 記帳、回 `{"blocked": False, "reason": 原因句, "tier": "unknown"}`;不走「merge-base == HEAD」那個 tier standard 的放行(那條是「沒有分支自己的改動」,這條是「不判」,治理帳要分得開才數得到撤除條件)。`_kt_bj_segments` 看到同一個常數時印那句、回 `([], None)`,其他「範圍是 None」的形狀照舊;它的三種用法各自:`--template` 印「這次沒有要盲判的段」、rc 0;給結果檔的寫入模式與 `lumos situation-rule`(`_situation_rule_segments`,第二個呼叫端)走到這個出口時 rc 2,印同一句再加「寫入盲判與人裁要帶 --diff」,不往下報「對不上任何一段」。要跟著改的既有測試:`t_codeloop_check_local_range_matches_push` 的 ③b(SHA-256 那格原本沒有遠端,改成加一個還沒有主線的遠端,照舊驗空樹起點)、`t_codeloop_govlog_with_docs`(它守「docs/ 在時 pass 真的寫治理帳」、在沒有遠端的 main 上跑;改成建 repo 時加一個沒有主線的遠端,照舊驗 passed 那筆——不改驗新出口,改了就失去它守的事)、`t_situation_rule_diff_flag` 的 S7(對照組在分離 HEAD、有 --diff 的那幾格不受影響;實作時確認夾具 `_sra_repo` 有沒有遠端,沒有而又有不帶 --diff 的簽出分支格就同樣加遠端)、`t_codeloop_pass_requires_clean_mechanical` ⑤ 的註解;兩份手冊〈合回主線再推〉末句「沒有主線也沒有遠端時(含只在本機的 main),本機 check 跟第一次推送一樣從空樹算」改成新行為。不選:①「有遠端但沒有主線」也放行——那種 repo 下一次推送就會被推送閘用同一支算法從空樹算(GitHub 剛建好的空 repo 就是這形狀),本機先看到就是議題 5 症狀 3 要的「本機與推送同一範圍」;②只看「沒有遠端」、不看起點是不是空樹——沒有遠端但在功能分支上、本機有 main 時分岔點算得出來又便宜,改前改後都是這個範圍,沒理由放掉;③照 `_lens_default_remote` 回 None 判(多個遠端、沒有 origin、沒設上游時它也回 None,會把「有遠端」誤當沒有;`_codeloop_pass_choice` 也是另問 `git remote` 才分出「沒有遠端」與「判不出哪個遠端」兩種說法,這裡參考它另問 `git remote`,但失敗時方向相反:它把失敗當沒有遠端、放行留給推送前,這裡把失敗當有遠端、照舊從空樹算——這裡放行是少查,查詢失敗不能換來少查)。
16. **收尾順序回哪一步**(2026-12-06 修訂,範圍 2):新增常數 `_FINISH_ORDER_BACK`,全文是〈用詞〉收尾順序那句(用圈號數字,跟 hint 現有寫法一樣);`_finish_order_hint` 把原本兩句換成它。兩份手冊的數字一向寫阿拉伯數字:〈收尾順序〉第 5 條改成「審查迴圈與折入——折入之後回哪一步見節尾」,節尾那句換成常數全文、圈號 ①–⑧ 換成 1–8。`_FINISH_ORDER` 的八步短句不改(回哪一步不在常數裡)。新守衛測試從程式讀 `_FINISH_ORDER_BACK`,把圈號 ①–⑧ 正規化成 1–8 後比對:`_finish_order_hint(5)` 含常數全文;兩份手冊各含正規化後的全文;任一處(hint 或手冊)還含舊句「折入改了非簿記檔、或要再壓提交,回第」就紅並點名那一處。不選:①照議題字面分「改了程式或守檔筆記回第 ②、只動不守檔的檔回第 ③」——要人自己判哪支檔有筆記守(每支程式檔都有家,測試檔、about_code 列的任何檔也算候選),判錯就跳過;回頭重讀本來就會照範圍自己算候選,沒有要重新對照的就直接過,讓工具判比讓人判可靠;②維持原句——三輪代碼審都有席位提,推送前 reread-check 會擋並印「你在第 2 步」,等於工具自己的提示前後不一。回頭重讀「直接過」的條件:範圍裡沒有候選篇;有候選時第一層(這一版程式都對照過)與第二層(點出的規則類條目都處理了)都乾淨才過。
17. **盲判寫入讀同一份票**(2026-12-06 修訂,範圍 4):`_kt_bj_read` 的後備合併改成逐格:對後備分支每一格(段身分、列),目標分支那格沒有第一盲判 → 取後備那格的第一盲判,仲裁先取目標分支的、目標分支沒有才取後備那格的;目標分支那格有第一盲判 → 整格照用目標分支的(不取後備的仲裁:後備的仲裁是對後備那張第一盲判跟作者的分歧判的,配到目標分支自己的第一盲判上意思就變了;現行 `t_blind_judge_follows_carried_branch` ⑥ 守的就是這件,照綠)。新增小函式 `_kt_bj_carried_from(ent)`(新增函式)從表態情境題那一項取 `carried_from`(不是非空字串回 None),check 那一處(現在 `ent.get("carried_from")`)與 `_cmd_codeloop_blind_judge` 都改叫它;`_cmd_codeloop_blind_judge` 在分樣板與寫入之前讀一次表態紀錄、讀一次 `_kt_bj_read(…, fallback=…)`,樣板與寫入(`_kt_bj_validate` 的「仲裁沒有對象」與 `skipped` 的「已有紀錄」)都用這一份。寫入照舊只寫目標分支(帳的 `branch` 欄不變)。結果:①目標分支對後備已有第一盲判的格寫仲裁會收;②對那格再寫第一盲判算「已有紀錄」不寫(每格每角色照舊只認第一筆,現在跨兩個分支也成立);③目標分支在某段補寫了別的格,後備的其他格照用。不選:①整段替換(現況)——目標分支在一段裡寫了任何一格(包括議題要的那筆仲裁),後備的其他格整段作廢,check 改要目標分支重判已判過的格;②逐格但第一盲判與仲裁綁在一起取(目標分支沒有第一盲判就整格取後備、目標分支的仲裁丟掉)——議題要的「在後備的第一盲判上寫仲裁」寫得進帳卻不算數,比現況更隱晦;③逐角色對稱(後備的仲裁也配到目標分支自己的第一盲判上)——理由同上面括號。

PRIOR-ART: 範圍 1 推送範圍——git 的 pre-push 掛鉤只給「遠端舊值、本地新值」兩個端點,範圍怎麼算留給掛鉤(githooks 文件);GitHub 分支保護的「過期核准」以合併基底(目標分支與來源分支最近的共同祖先)為準判 PR 的改動,合併請求的差異也是對分岔點算;本案沿用工具裡已選定的 `_push_range_start`,跟 GitHub 看 PR 的方式同一種。遠端舊值本機沒有時,git-lfs 的 pre-push 只在物件本機找得到時才拿它當排除點、找不到改走別的算法,git 郵件論壇也記過範例掛鉤在這種形狀會壞——本案照舊空樹。本機的遠端舊值用 git 的 `@{push}`(「推的話會推到哪個遠端追蹤分支」),不用 `@{upstream}`:gitrevisions 文件的範例正是 `git switch -c mybranch origin/master` 讓上游是 origin/master、推送目標是同名分支。
RETIRE-IF: pitfalls、impact、spec-gate、code-loop check 都自己吃 --push-remote/--pushed-ref 時,`pp_block_range_for` 與 `lumos push-range` 一起撤掉(同 [[Projects/新分支首推會擋的閘改用真起點_計劃]] 的撤除條件)。
PRIOR-ART: 範圍 2 收尾順序——Gerrit 的核准只在「沒改程式」(changekind NO_CODE_CHANGE、TRIVIAL_REBASE)時沿用,GitHub 分支保護推新提交就讓核准過期;兩者都不放寬「改了東西就要重審」,只把哪種改動算沒改講清楚。本案同樣不放寬,只把順序與過期原因講清楚。
RETIRE-IF: 連續 8 週治理帳沒有「表態記錄過期」緊接在放行檔或筆記提交之後的紀錄,而且新 session 的實驗回報不再出現收尾順序問題,就把五處印的順序提示縮成只在過期訊息印。
PRIOR-ART: 範圍 3 證據平移——Gerrit 的 ported comments 在新 patchset 估算留言該落在哪一行、估不到就退成檔層級留言;git patch-id 對改動算不含行號的指紋,行號位移不改身分。本案的段身分含材料原文、不含行號,材料一字不差時材料起點差就是位移;估不到(舊答案沒記材料起點、平移後出界)就清空要人重填,對應 Gerrit 的退回做法。
RETIRE-IF: 情境題 evidence 改成記「材料內第幾行」而不是檔案行號時,平移函式撤掉。
PRIOR-ART: 範圍 4 盲判跟著來源分支——Gerrit owners 外掛在只因 rebase 造成行號位移、擁有的檔內容沒變時保留核准;本案以段身分(內容雜湊)相同為條件沿用盲判票,跟同一分支裡「段身分不變就沿用舊票」(現行每格只認第一筆)是同一條規則。
RETIRE-IF: 盲判紀錄改成按段身分記、不按分支記時,後備分支參數與 `carried_from` 撤掉。
PRIOR-ART: 範圍 5–9 是錯誤訊息、預設值與手冊修正,沿用既有指令形狀,沒有新機制。
RETIRE-IF: 範圍 5–9 都是錯誤修正,不設撤除條件。
PRIOR-ART: 2026-12-06 修訂一(沒有遠端本機放行)——git 的 pre-push 掛鉤只在 `git push` 時跑,沒有遠端根本不會觸發(githooks 文件);pre-commit 的 pre-push 階段範圍完全靠掛鉤給的 from/to ref,手動才用 `--from-ref/--to-ref` 或 `--all-files` 自己選(pre-commit-run 手冊);lefthook 的 `{push_files}` 在推送目標解不出時直接報 128 失敗,常見繞法是 `git diff HEAD @{push} || git diff HEAD main`(lefthook 議題 #374)——同類工具沒有一家在沒有推送目標時替人掃整段歷史,解不出就是讓人自己帶範圍。git 本身 `@{push}` 在沒有遠端時解不出(2026-12-06 本機實跑 `git rev-parse --symbolic-full-name main@{push}`:`fatal: no upstream configured for branch 'main'`、rc 128;git 郵件論壇 push.autosetupremote 那串補的是「沒設上游但預設推送目標的遠端追蹤分支在」的情形)。本機也有先例:`_codeloop_pass_choice` 沒有遠端時印「沒有遠端,選擇點留給推送前判」。採:沒有遠端時本機不判、講清楚怎麼帶範圍,第一次推送那關照舊。
RETIRE-IF: 連續 8 週治理帳沒有原因是 `_CODELOOP_NO_REMOTE_NOTE` 的 code-loop fail-open 紀錄(沒人在沒有遠端的 repo 跑 check),或出現一次「本機放行、第一次推送才被擋而整段重來」的回報,就撤掉這個出口、回到從空樹算。
PRIOR-ART: 2026-12-06 修訂二(收尾順序回第 ② 步)——make 與 Bazel 這類增量建置從最早可能受影響的那一步重跑、由每一步自己判有沒有事要做(沒變就秒過),不讓人判哪一步可以跳(GNU make 手冊〈Overview〉);GitHub「推新提交就讓核准過期」、Gerrit 只在沒改程式時沿用核准,都是「改了就從頭驗」、不分哪種改動可以少驗一步。採:改了非簿記檔一律回第 ② 步,回頭重讀自己判有沒有篇要重新對照。
RETIRE-IF: `code-loop pass` 自己會在留痕前跑回頭重讀檢查(不再靠人照順序回第 ② 步)時,`_FINISH_ORDER_BACK` 那句縮成只講第 ④–⑥ 步重來。
PRIOR-ART: 2026-12-06 修訂三(盲判後備票逐格合併)——Gerrit 的 copyCondition 逐個標籤、逐張票判要不要沿用到新的 patchset,不是整個變更一起沿用或一起作廢(Gerrit config-labels 文件);本 repo 同分支內本來就是逐格「每格只認第一筆」。採:逐格合併,仲裁只配在同一個分支的第一盲判上、或配在後備的第一盲判上由目標分支補判。
RETIRE-IF: 盲判紀錄改成按段身分記、不按分支記時(同範圍 4 的撤除條件),逐格合併連同後備參數一起撤掉。

## 實務隱患

- **守衛面**:不排除——範圍 1 改了推送前會擋的範圍與本機 check、盲判樣板的範圍。逐形狀:
  - 一般增量推送(沒合主線):`_push_range_start` 回遠端舊值,範圍不變。
  - 合過主線、rebase 後強推(遠端舊值本機找得到):改從分岔點算,看整條分支對主線的改動(比遠端舊值..頂端少了主線帶進來的、多了這條分支先前已推的提交);分支自己的改動一個都不少。下一次一般增量推送又回到遠端舊值,不會每次多擋。
  - 遠端舊值本機找不到:照舊空樹,不變。
  - 新分支首推:同今天(本來就問 push-range)。
- **使用者多做的事**:合過主線後的第一次重推,範圍包含分支先前已推的提交、而且合併提交改了程式,舊的表態與留痕本來就過期(合併帶進非簿記檔)——要照收尾順序重表態、重跑 `code-loop pass`;改之前一樣要重做,只是改之前還得替主線帶進來的別人改動留痕。分支自己有高風險改動時,合主線後的 pass 照樣是 high。
- **本機 check 的變化**(逐形狀,使用者看得到的差別):
  - 在 main 上、有遠端但遠端沒有 main:原本印「merge-base == HEAD」放行,改後從空樹算、照擋——議題 5 症狀 3 要的「本機與推送同一範圍」。
  - 在 main 上(或只有 develop、找不到任何主線)、一個遠端都沒有:原本印「merge-base == HEAD」放行;本案初版改成從空樹算、照擋(代碼審 r3 資源席量到本 repo 那種形狀約 60 秒);**2026-12-06 使用者裁定改回放行**(做法 15),原因句講推送閘第一次推送照舊從空樹算、要判怎麼帶 `--diff`。
  - 在 main 上、遠端有 main、本機有未推提交:原本放行,改後看 `origin/main..HEAD`。
  - 在 main 上、全推過:起點等於頂端,照現行放行。
  - 功能分支、遠端已有同名分支:原本看整條分支對主線,改後只看還沒推的提交(變窄),跟推送一致;表態範圍在功能分支上照舊是主線分岔點(`_codeloop_disp_range`),不受影響。
  - 功能分支、上游設成 origin/main:舊值取同名遠端追蹤分支,沒有就當首推、從分岔點算——不會拿主線頂端當起點。
  - 功能分支、還沒推:同今天(分岔點)。
  - 分離 HEAD、`--at-sha` 不是 HEAD:同今天。
- **時間(2026-12-06 修訂一)**:只在起點算成空樹時多一次 `git remote`(毫秒級);沒有遠端時省掉整段歷史的掃描。
- **時間**:`pp_block_range_for` 在「這次推送改到哪些檔」與逐 ref 會擋的範圍各叫一次,一般增量推送每個分支 ref 多兩次 `lumos push-range`(實測單次約 0.8 秒,約 1.6 秒)。
- **盲判沿用**:只在段身分相同時沿用,2026-12-06 修訂起逐格(目標分支那格沒有第一盲判才取後備那格;後備的仲裁只配後備的第一盲判,見做法 17);段材料改了一字就不沿用。盲判材料裡的 range、hit_lines 隨範圍變、不在段身分裡——同一分支裡段身分不變就沿用舊票本來就是這樣(每格只認第一筆),沿用來源分支的票是同一條規則,不另加條件。來源分支的票本來就是乾淨代理判的,沿用不降低獨立性;手寫 `carried_from` 指到別的分支,只能借到「材料一字不差」的段的票,盲判不看作者答案,借不到放行。
- **舊版混用**:新掛鉤配舊 lumos 時 `push-range` 照有(2026-10 起就有),行為照新;舊掛鉤配新 lumos 時只有首推問 push-range,同今天。舊答案沒有 `material` 欄:carry 時清空 evidence 要重填,不猜。
- 已排除:金流:只改推送前檢查的範圍、訊息與手冊,不碰付款或金額計算
- 已排除:對外送出:都在本機判,不連網、不送資料
- 已排除:不可逆:治理帳照舊逐筆追加;新欄位 carried_from、material 是追加欄位,還原提交後舊程式忽略它
- 併發與交易:已排除:單人依序操作,沿用既有帳本寫法

## 驗收條款

- [S1] [scope:1] 當功能分支已推過、之後把主線(主線上有別人新增的高風險寫法)merge 進來再推時,推送前掛鉤的 code-loop check 範圍 應 從主線分岔點起算,不因主線帶進來的改動要求高風險留痕 [test:t_prepush_merged_main_block_range]
- [S2] [scope:1] 當功能分支沒合主線、只多了新提交的一般增量推送時,會擋的範圍 應 仍是遠端舊值..頂端;`lumos push-range` 失敗時 應 退回同一個範圍 [test:t_prepush_incremental_range_unchanged]
- [S18] [scope:1] 當遠端舊值在本機找不到(force-push 後沒 fetch)時,會擋的範圍 應 照舊從空樹算,不問 push-range [test:t_prepush_newbranch_tip_on_main]
- [S3] [scope:1] 當不帶 --diff 跑本機 code-loop check、本機主線沒有未推提交時,範圍 應 跟推送前掛鉤對同一分支算出的會擋範圍相同(合過主線、一般增量、遠端還沒有主線而在主線上、上游設成 origin/main 的功能分支、沒設上游但遠端有同名分支五種形狀各一次);本機主線領先遠端時 應 照舊以本機主線為候選 [test:t_codeloop_check_local_range_matches_push]
- [S19] [scope:1] 當在主線上不帶 --diff 跑 `code-loop blind-judge --template` 時,範圍 應 跟同一版本不帶範圍的 code-loop check 相同,不印算不出改動範圍 [test:t_blind_judge_default_range_matches_check]
- [S4] [scope:2] 當兩份手冊的〈收尾順序〉節跟程式常數 `_FINISH_ORDER` 的步驟或順序不一致時,守衛測試 應 點名哪一份、哪一步並紅 [test:t_finish_order_docs_match]
- [S5] [scope:2] 當選擇點放行、情境段放行、回頭重讀產項目檔、回頭重讀擋下、表態過期、code-loop pass 因過期擋下六種情形時,輸出 應 各含收尾順序與「你在第幾步」 [test:t_finish_order_hint_printers]
- [S6] [scope:2] 當表態或留痕因之後動了非簿記檔而過期時,原因 應 列出那些檔名(最多 5 支,多的寫還有幾支),簿記檔 應 不列(簿記資料夾裡的程式檔照列);因記錄之後壓過提交或 rebase 而失效時,原因 應 講第 ③ 步 [test:t_record_expired_names_files]
- [S7] [scope:3] 當情境段上方插入兩個函式、段材料不變而材料起點下移時,`--dispositions-template --carry` 應 把舊 evidence 行號照材料起點位移平移,接著 code-loop check 應 不擋 evidence 不在段範圍;材料起點不變而命中窗變了時 應 不平移 [test:t_kt_sit_carry_shifts_evidence]
- [S8] [scope:3] 當舊答案那段沒有 material、evidence 不在舊材料範圍內、或平移後不在新段範圍內時,carry 應 清空那列 evidence 並加一句要重填的 note [test:t_kt_sit_carry_clears_unknown_where]
- [S9] [scope:5] 當修正紀錄某組 category 填 test-gap 時,fix-check 應 收;填 other 以外的未知值 應 照舊擋 [test:t_fix_check_test_gap_category]
- [S10] [scope:5] 當修補只改測試檔、修正紀錄 at 填產品碼函式時,fix-check 的原因 應 接「只改測試時 at 寫測試檔:測試函式、category 填 test-gap」 [test:t_fix_check_test_only_hint]
- [S11] [scope:6] 當 reread-record 不帶 --report、項目檔旁有預設報告檔時,應 照常記錄;預設檔不在時 應 rc2 並印它找的路徑 [test:t_reread_record_default_report]
- [S12] [scope:7] 當推送目標是兩個母的合併提交、推送範圍從空樹算時,code-loop check 擋下的原因 應 說明為什麼不認合進來那一側並給 --carry --branch 的做法;不是合併提交時 應 不多印 [test:t_merge_side_first_push_says_why]
- [S13] [scope:7] 當 `--dispositions-template --carry` 讀不到目標分支任何表態時,stderr 應 印「要帶別的分支的答案加 --branch」 [test:t_disp_template_carry_empty_hint]
- [S14] [scope:4] 當主線上的表態是從功能分支 --carry --branch 帶來(樣板寫 carried_from、寫帳記下)、主線某段整段沒有盲判票時,code-loop check 應 讀功能分支同段身分的盲判票、不擋缺盲判;段身分不在功能分支票裡的段 應 照擋;來源分支在治理帳沒有表態紀錄時,寫帳 應 rc2 [test:t_blind_judge_follows_carried_branch]
- [S15] [scope:8] 當推 refs/heads 的 ref 本地頂端不等於目前簽出的 HEAD 時,推送前掛鉤 應 印簽出與被推版本不同的提醒;相同、推的是標籤、或刪除 ref 時 應 不印 [test:t_prepush_warns_checkout_mismatch]
- [S16] [scope:10] 當功能分支合了已 fetch 的主線、主線只改了同一支程式裡離分支改動三行以外而且不在外層行的地方時,reread-check 應 不要求重新對照分支已對照過的守檔筆記(既有行為守住) [test:t_reread_merged_main_no_reask]
- [S20] [scope:10] 當三種候選形狀(主線比追蹤 ref 新、主線改在三行內或外層行、算不出分岔點)各重現一次時,結果 應 寫進本篇〈範圍 10 診斷結果〉,三種都不是今天的現象就開 Issue [manual:看本篇〈範圍 10 診斷結果〉有三種形狀各一行結果與重現測試名]
- [S21] [scope:1] 當 repo 一個遠端都沒有、不帶 --diff 跑本機 code-loop check 而預設起點會算成空樹時(在 main 上、或只有 develop 的分支上),check 應 放行(rc 0、tier unknown)、印 `_CODELOOP_NO_REMOTE_NOTE` 那句(含「沒有任何遠端」與 `--diff` 帶法)、記一筆 code-loop fail-open 帳,不從空樹算;SHA-256 repo 同樣放行 [test:t_codeloop_check_no_remote_releases]
- [S22] [scope:1] 當 repo 有遠端但遠端沒有主線、`git remote` 跑失敗、或沒有遠端但在功能分支上而本機有 main 時,本機 check 應 不走沒有遠端的放行出口(前兩種照舊從空樹算、第三種從本機 main 的分岔點算) [test:t_codeloop_check_no_remote_only_when_no_remote]
- [S23] [scope:1] 當一個遠端都沒有、在 main 上不帶 --diff 跑 `code-loop blind-judge --template` 時,應 印同一句放行原因、rc 0、沒有段,不印「算不出改動範圍」 [test:t_blind_judge_no_remote_releases]
- [S24] [scope:2] 當 `_finish_order_hint` 印出、或讀兩份手冊〈收尾順序〉時,表態之後(含折入)改了非簿記檔那句 應 是常數 `_FINISH_ORDER_BACK` 的全文(手冊把圈號換成阿拉伯數字),寫回第 2 步、只壓提交才回第 3 步;任一處缺全文或還留舊句「折入改了非簿記檔、或要再壓提交,回第」時守衛測試 應 點名哪一處並紅 [test:t_finish_order_back_to_reread]
- [S25] [scope:4] 當目標分支的表態情境題帶 carried_from、來源分支某格已有第一盲判而目標分支沒有時,在目標分支對那格寫仲裁 應 收下寫帳;在目標分支對那格寫第一盲判 應 算已有紀錄、整份都是這種時 rc2 不寫 [test:t_blind_judge_write_reads_fallback]
- [S26] [scope:4] 當目標分支在某段只寫了部分格、或某格只寫了仲裁時,code-loop check 與盲判樣板 應 對目標分支沒有第一盲判的格照用來源分支那格的第一盲判(仲裁先取目標分支的),目標分支有第一盲判的格 應 整格照用自己的、不配來源分支的仲裁 [test:t_blind_judge_fallback_merges_per_cell]
- [S17] [scope:9] 當讀 skills/lumos-code-loop/SKILL.md 與 skills/lumos-project-notes/commands/06-代碼審與推送.md 的派工步驟時,第一條 應 是「會談開在別的 repo 時」那條 [test:t_dispatch_cross_repo_doc_first]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 分支 f 已推到 o1;主線從分岔點 m0 前進到 m1(m1 新增一支有高風險寫法的檔);f 合 m1 成 f2 再推 | code-loop check 收到的範圍起點是 m1,tier 不因 m1 那支檔變 high | 範圍一推送範圍單源;今天合主線重推實測 |
| S1 | 同上,但 f2 自己也新增一支高風險檔 | tier high、照擋缺留痕 | 範圍一不少擋分支自己帶進的高風險改動 |
| S2 | f 從 o1 多兩個提交、沒合主線 | 範圍 o1..頂端 | 範圍一一般增量推送照舊用遠端舊值 |
| S2 | 同上,假 lumos 的 push-range 回 1 | 範圍 o1..頂端,印退回說明 | 做法一推送範圍指令失敗時退回原範圍 |
| S2 | 遠端已有 main(o1);本機 main 是 o1 加一個 f 的 --no-ff 合併提交;推 main | 範圍起點仍是 o1(被推的那條主線不算主線候選),合併側認定照舊 | 範圍七合併側要求第一個母等於起點 |
| S18 | 推 f,遠端舊值 1111… 本機沒有,遠端有 main | 範圍 空樹..頂端,沒有叫 push-range | 舊計劃不做清單舊值找不到照舊空樹 |
| S3 | 合過主線、一般增量、在主線上遠端沒有主線三種形狀各在本機 check 與掛鉤各算一次 | 兩邊起點相同 | 議題五要求本機檢查與推送用同一範圍 |
| S3 | 在主線上、遠端沒有主線 | 本機 check 從空樹算,不再印 merge-base == HEAD 放行 | 議題五症狀三本機在主線上誤放行 |
| S3 | f 用 `git switch -c f origin/main` 開出(上游 origin/main)、沒推過;主線前進到 m1 | 起點是分岔點 m0,不是 m1 | 設計審第一輪三席實跑上游是主線時起點算錯 |
| S3 | f 推過到 o1 但沒設上游(遠端有 origin/f);本機多一個提交 | 起點 o1,跟推送相同 | 用詞本機的遠端舊值取同名遠端追蹤分支 |
| S3 | 在功能分支、本機 main 比遠端 main 多一個已合進分支的提交 | 起點是本機 main(同改之前) | 舊決定本機主線可能有未推提交 |
| S19 | 在 main(遠端有 main)多一個有情境段的提交,不帶 --diff 跑 blind-judge --template | 材料範圍跟 check 相同,不印算不出改動範圍 | 範圍一盲判樣板與檢查共用預設範圍 |
| S4 | 06 手冊少了第 2 步 | 紅,點名 06 與第 2 步 | 做法三手冊收尾順序要跟程式常數一致 |
| S4 | SKILL 手冊第 3、4 步對調 | 紅,點名 SKILL 與順序 | 做法三手冊收尾順序的先後要跟程式一致 |
| S5 | `lint-waive choice:a.kt:3 --note …` | 輸出含收尾順序、「你在第 1 步」 | 議題三放行檔要在表態之前提交 |
| S5 | `lint-waive kt-situation:<段身分> --note …` | 輸出含收尾順序、「你在第 1 步」與表態後放行要重表態 | 範圍二放行檔不是簿記檔 |
| S5 | reread-check 擋下 | 輸出含收尾順序、「你在第 2 步」 | 議題四回頭重讀要排在表態之前 |
| S5 | 表態後改筆記再 code-loop check | 過期訊息含收尾順序、「你在第 4 步」 | 議題四回頭重讀要排在表態之前 |
| S6 | 表態後提交 `.lumos/lint-waivers.json` 與一篇筆記 | 原因列這兩支,不列治理帳 | 範圍二過期訊息點名不是簿記檔的檔 |
| S6 | 之後動了 7 支非簿記檔 | 列 5 支、「還有 2 支」 | 範圍二過期訊息點名檔案的上限五支 |
| S6 | 留痕後只改了 governance/review-reports/ 底下一支 .py | 原因列那支 .py | 範圍二簿記資料夾裡的程式檔照算 |
| S6 | 留痕後把兩個提交壓成一個 | 原因講壓提交或 rebase、第 3 步 | 範圍二不是祖先時講第三步 |
| S7 | 段材料 a.kt:30-70、where 40-60、evidence a.kt:55;上方插兩個函式共 12 行後材料 a.kt:42-82、where 52-72 | carry 後 evidence 是 a.kt:67,check 不擋這列 | 議題二情境題沿用答案時行號要跟著位移 |
| S7 | 材料 a.kt:30-70 不變;舊範圍命中 40、新範圍只命中 55(where 從 40-60 變 45-65);evidence a.kt:55 | evidence 照舊 a.kt:55,不平移 | 設計審第一輪命中窗隨範圍變不是位移 |
| S8 | 舊答案那段沒有 material | evidence 空字串、note 要重填 | 範圍三舊答案沒記材料起點時清空 |
| S8 | evidence a.kt:20,不在舊材料 30-70 | evidence 清空、note 要重填 | 範圍三證據不在舊材料範圍時清空重填 |
| S8 | 平移後 evidence 落在新 where 之外 | evidence 清空、note 要重填 | 範圍三平移後出界清空 |
| S9 | category test-gap | 不報 category 問題 | 議題一修正紀錄要有測試缺口類別 |
| S9 | category foo | 照舊報不在固定清單 | 修正關卡原有的類別白名單照舊擋 |
| S10 | 只改 tests/x_test.py,at 填 src/a.py:f、tests 列 x_test 的測試 | 原因接 test-gap 提示 | 議題一只改測試時提示修正紀錄指測試檔 |
| S11 | 項目檔 reread-abc-claude.md 旁有 reread-abc-claude-report.md,不帶 --report | 照常記錄 | 範圍六回頭重讀報告有預設存檔位置 |
| S11 | 預設報告檔不在 | rc2,印 reread-abc-claude-report.md | 範圍六預設報告檔不在時講找哪個路徑 |
| S12 | 遠端沒有 main;本機 main 是 f 的 --no-ff 合併提交;推 main、main 沒有表態 | 擋下原因含「遠端還沒有這個分支」與 --carry --branch | 議題五合併提交首推空樹要講不認的理由 |
| S12 | 推一般提交(不是合併提交)、沒有表態 | 擋下原因不多那句 | 範圍七不是合併提交時不多印說明 |
| S13 | 在 main 上 `--dispositions-template --carry`,main 沒有表態 | stderr 含 --branch 提示 | 範圍七沿用答案讀不到時提示帶分支 |
| S14 | main 的表態 carried_from=f;f 有段 s1 的第一盲判與仲裁票;main 段 s1 身分同、main 沒有 s1 的票 | 不擋缺盲判 | 範圍四盲判跟著表態來源分支沿用 |
| S14 | 同上但 main 的段 s2 身分不在 f 的票裡 | 擋缺盲判 s2 | 範圍四段身分不同的段照舊要盲判 |
| S14 | 樣板 carried_from=g,治理帳沒有分支 g 的表態 | `code-loop dispositions` rc2,講來源分支沒有表態紀錄 | 範圍四來源分支要有表態紀錄 |
| S15 | 簽出 f、推 main(main 頂端不等於 HEAD) | 印提醒 | 議題五症狀四簽出與被推版本不同 |
| S15 | 簽出 f、推 f;或推一個標籤;或刪除遠端分支 | 不印 | 範圍八簽出就是被推版本或推標籤時不提醒 |
| S16 | f 對 a.py 函式 g 的改動已對照;已 fetch 的主線改 a.py 裡離 g 十行以上的函式 h;f 合主線再跑 reread-check | 不列需要重新對照 | 範圍十既有行為主線改在遠處不重問 |
| S20 | 三種候選形狀各一支重現測試跑完 | 〈範圍 10 診斷結果〉三行各寫測試名與會不會重問 | 範圍十根因未確認先診斷不預設結論 |
| S21 | 沒有遠端的 repo,只有 main、三個提交,在 main 上不帶 --diff 跑 code-loop check | rc 0、輸出含「沒有任何遠端」與 `--diff`、治理帳多一筆 gate=code-loop kind=fail-open、不印 merge-base == HEAD | 使用者裁定沒有遠端時本機直接放行 |
| S21 | 沒有遠端的 repo 只有 develop 分支(沒有 main/master),在 develop 上跑 | 同上放行 | 議題沒有任何主線可比的形狀含只有 develop |
| S21 | 同第一列但 SHA-256 repo | 同上放行 | 修訂一判定不看雜湊格式 |
| S22 | 有遠端 origin、遠端還沒有任何分支,在 main 上跑 | 範圍 `<空樹>..HEAD`、照舊判、不印「沒有任何遠端」 | 修訂一有遠端照舊從空樹算 |
| S22 | 沒有遠端、本機 main 在 m0,功能分支 f 從 m0 多兩個提交,在 f 上跑 | 範圍 `m0..HEAD`,不放行 | 修訂一找得到主線照舊算分岔點 |
| S22 | 沒有遠端、在 main 上,讓 `git remote` 失敗(假 git 包裝讓 `remote` 子指令 rc 1) | 照舊從空樹算、不放行 | 修訂一查詢失敗不放寬 |
| S23 | 沒有遠端、在 main 上有情境段的提交,不帶 --diff 跑 blind-judge --template | rc 0、stderr 含「沒有任何遠端」、沒有段、不含「算不出改動範圍」 | 修訂一盲判樣板與檢查同一出口 |
| S24 | `_finish_order_hint(5)` | 含 `_FINISH_ORDER_BACK` 全文(含「回第 ② 步往下走」),不含舊句「折入改了非簿記檔、或要再壓提交,回第 ③ 步」 | 議題收尾順序第五步漏了回頭重讀 |
| S24 | SKILL 手冊第 5 條改回舊句「折入改了非簿記檔、或要再壓提交,回第 3 步」;或 06 節尾那句刪掉「回第 2 步往下走」 | 紅,點名那一份手冊 | 修訂二手冊與程式常數同一句 |
| S25 | main 表態 carried_from=f;f 對段 s1 的 D-1 有第一盲判(判適用沒照做、作者答照做);main 沒有任何 s1 的票;在 main 寫 s1 D-1 的仲裁 | rc 0、帳多一筆 role=arbiter branch=main;接著 check 照仲裁判,不擋缺仲裁 | 議題盲判寫入驗證沒讀後備票 |
| S25 | 同上,在 main 寫 s1 D-1 的第一盲判 | rc 2、講全都已有紀錄、帳沒寫 | 修訂三每格每角色只認第一筆跨兩個分支也成立 |
| S26 | f 對段 s1 的 D-1、D-2 都有第一盲判;main 只寫了 s1 D-2 的第一盲判 | check 用 f 的 D-1、main 的 D-2,不擋缺第一盲判 D-1 | 修訂三逐格合併不整段作廢 |
| S26 | main 對 s1 D-1 有自己的第一盲判;f 對 s1 D-1 有第一盲判與仲裁 | 合併後的格:第一盲判是 main 的、沒有仲裁 | 修訂三後備仲裁不配到目標分支自己的第一盲判 |
| S17 | 讀兩份手冊的派工步驟 | 第一個子條目含「會談開在別的 repo」 | 議題六跨倉庫派工說明拉到派工步驟開頭 |

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| pre-push 只給遠端舊值與本地新值,範圍由掛鉤自己算 | git 官方 githooks 文件 | https://git-scm.com/docs/githooks |
| 遠端舊值本機沒有時不能拿它算範圍 | git 郵件論壇範例掛鉤當機回報;git-lfs pre-push 只在物件本機有時才用舊值 | https://lore.kernel.ime.usp.br/git/xmqq37rydn6b.fsf@gitster.mtv.corp.google.com/ ;https://docs.rs/crate/git-lfs/0.6.0/source/src/pre_push.rs |
| 本機的遠端舊值用推送目標、不用上游 | git gitrevisions 文件的 @{push} 與 @{upstream} | https://git-scm.com/docs/gitrevisions |
| PR 的改動與過期核准以合併基底為準 | GitHub 變更紀錄與社群討論 | https://github.blog/changelog/2023-06-06-security-enhancements-to-required-approvals-on-pull-requests/ ;https://github.com/orgs/community/discussions/58535 |
| 只有沒改程式時才沿用核准 | Gerrit copyCondition 的 changekind | https://opendev.org/opendev/gerrit/commit/f5c08415e0b9e71d260de3b32a2031ae85fd8136 |
| 只因 rebase 行號位移、內容沒變時保留核准 | Gerrit owners 外掛 | https://gerrit.googlesource.com/plugins/owners/+/refs/heads/master%5E%21/ |
| 留言跟著新版本搬行、搬不了退成檔層級 | Gerrit ported comments 文件 | https://gerrit-review.googlesource.com/Documentation/user-porting-comments.html |
| 改動指紋不含行號 | git patch-id 文件 | https://git-scm.com/docs/git-patch-id |
| 只在 diff 真的變了才撤核准(比 range-diff) | withgraphite/dismiss-stale-approvals | https://github.com/orgs/community/discussions/12876 |
| 合併佇列在合起來的提交上跑檢查 | GitHub merge queue 文件(對照:本案不採,lumos 推送閘不經佇列) | https://docs.github.com/en/enterprise-server@3.17/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue |
| 起點只算一處;舊值找不到照舊空樹 | 既有計劃 | [[Projects/新分支首推會擋的閘改用真起點_計劃]] |
| 放行檔與筆記不放寬 | 既有設計審否決 | [[Projects/實驗回饋小修第一批_計劃]] |
| 回頭重讀指紋已知會多列的形狀 | 既有計劃 | [[Projects/回頭重讀指紋不因主線前進失效_計劃]] |
| 六條議題 | 2026-12-03 Android 小專案實驗 T19、T21、T23–T26 | [[Issues/修補只動測試時修正紀錄不知道指哪裡]];[[Issues/情境題沿用舊答案時證據行號不跟著位移]];[[Issues/放行檔要在表態前提交的順序沒人講]];[[Issues/回頭重讀排在表態之後會讓表態與留痕重來]];[[Issues/合回主線推送時表態與盲判要整份重來]];[[Issues/派工鏡頭跨repo用不了的說明埋太深]] |
| 沒有推送目標時同類工具不替人掃整段歷史 | githooks 文件;pre-commit-run 手冊;lefthook 議題 #374 | https://git-scm.com/docs/githooks ;https://www.mankier.com/1/pre-commit-run ;https://github.com/evilmartians/lefthook/issues/374 |
| `@{push}` 解不出與 autosetupremote 的範圍 | git 郵件論壇修補;本機實跑 | https://lore.kernel.org/git/pull.1279.git.1657480594123.gitgitgadget@gmail.com/T/ |
| 從最早受影響的步驟重跑、每步自己判有沒有事 | GNU make 手冊 | https://www.gnu.org/software/make/manual/make.html#Overview |
| 逐標籤逐票判沿用 | Gerrit config-labels copyCondition | https://gerrit-review.googlesource.com/Documentation/config-labels.html |
| 沒有遠端時本機改回放行 | 使用者裁定 2026-12-06(原話「直接放行」) | [[Issues/無遠端repo本機check從空樹算]] |
| 合主線後重推被誤要求留痕、PR 被自動關 | 本次工作實際撞到 | 實測 2026-12-04:功能分支 merge 主線後重推,code-loop 檢查從遠端舊值算範圍、要求替主線帶進來的高風險改動留痕;改用主線分岔點算就過;把遠端分支先指到主線再推時 GitHub 自動關了 PR |

## 回退

2026-12-06 修訂三件各自還原:①沒有遠端放行——還原 `_codeloop_default_range` 那個分支與常數,回到從空樹算;治理帳裡已記的 fail-open 紀錄照留(只是觀測)。②收尾順序——`_FINISH_ORDER_BACK` 換回原本兩句、兩份手冊第 5 條與節尾照改,守衛測試跟著改回。③盲判逐格合併——`_kt_bj_read` 換回整段替換、寫入路徑換回只讀目標分支;修訂後在目標分支寫進帳的仲裁(第一盲判在後備的那種)還原後不算數,check 會要目標分支重判第一盲判(帳只追加,不用刪)。

還原本案的提交即可:改的是掛鉤的範圍推導、本機 check 與盲判樣板的預設範圍、訊息、樣板與手冊;新欄位 `carried_from`、`material` 是追加欄位,還原後舊程式不讀它,治理帳不用動。掛鉤是錨點檔,還原後要重新簽名;消費專案要重跑 `lumos update` 才拿到還原後的掛鉤。

## 天花板

1. 每支檔有家與筆記形狀擋的範圍照舊,合過主線時仍可能多算。
2. 收尾順序靠訊息與手冊,不機械擋「順序錯」;做錯照舊要重來一次,只是會講清楚為什麼。
3. 遠端還沒有主線時第一次推主線,表態仍要 `--carry --branch` 帶一次、留痕仍要重記。
4. 本機主線有還沒推的提交時,本機 check 的範圍比推送窄(舊決定刻意保留本機主線當候選);推送前掛鉤照算,不會漏擋。
5. 功能分支推過之後,本機 check 只看還沒推的提交(跟推送同一段);想看整條分支對主線的風險,帶 `--diff <分岔點>..HEAD`。
6. 盲判沿用不比 range 與 hit_lines,跟同一分支裡沿用舊票同一個天花板。
7. 範圍 10 只診斷,今天的現象若是新形狀,修法另案。
8. 一個遠端都沒有的 repo,本機不帶範圍的 check 不判(2026-12-06 修訂一);設了遠端之後第一次推送,推送閘才一次從空樹看整段歷史——想先看就照放行原因句帶 `--diff`。

REVISIT:2027-01-15 看治理帳與推送紀錄:範圍 8 的簽出不同提醒出現幾次、幾次是真的推錯版本;真推錯有一次就改成擋下,零次而誤報多就撤掉

## 範圍 10 診斷結果

(實作時填:三種形狀各一行,寫重現測試名與會不會重問。)

## 審計修正紀錄

- r1(2026-12-04,4 席:通才、邊界、整合、架構對齊,全 sonnet):34 條/blocking 17/範圍起點的兩個變鬆形狀(舊值找不到、上游當舊值)、盲判樣板範圍分家、carried_from 資料流、證據平移基準、範圍 10 預設結論、收尾順序缺審查迴圈七組 major 全折,minor 一併折。
- 卷證:governance/review-reports/design-代碼審收尾順序/(r1-*.md、r1-intake.md 含〈先查世界〉與分組)。
- 新增機制的最小解檢查:`material` 欄——不加它只能用 where 段首差,命中窗隨範圍變會平移到錯行(三席實證),最小解不夠;`carried_from` 欄——原計劃就有,本輪只補資料流;本機的遠端舊值改讀 `@{push}`——不加的最小解是讀上游,三席實跑會算錯;同名追蹤分支直接讀 `refs/remotes/<遠端>/<分支>` 已是最小解,`@{push}` 只為三角工作流(推 fork、拉正本)多一次 rev-parse。
- 行為斷言具體例:見〈預期值表〉S3 第 3、4 列、S7 第 2 列、S8 第 3 列、S14 第 3 列、S18、S19(本輪新增)。
