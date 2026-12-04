---
type: project
status: doing
created: 2026-12-04
updated: 2026-12-04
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
summary: |-
  WHY:推送前會擋的那幾步與本機不帶範圍的 code-loop check,起點一律問 _push_range_start(分岔點不是遠端舊值的祖先時改用分岔點),不再只在新分支首推時問 [出處:2026-12-04 功能分支合主線後重推被要求替主線帶進來的高風險改動留痕;2026-12-03 Android 小專案實驗 T26 本機 check 放行、推送卻擋] [因:掛鉤一般增量推送照用遠端舊值..頂端,合過主線就把別人的改動算進來;本機 check 自己算分岔點,兩邊範圍不同] [不選:繞法把遠端分支先指到主線(GitHub 會因頭等於基底自動關 PR);掛鉤另寫一份起點算法(推送閘接漂移檢查 r2 定下起點只算一處)]
  WHY:表態、留痕與放行檔照舊只對簿記檔豁免,收尾順序改由工具裡一份單源清單印給人(lint-waive、回頭重讀、表態過期、pass 擋下四處同一份),過期訊息點名是哪幾支非簿記檔害的 [出處:2026-12-03 Android 小專案實驗 T24、T25] [因:放行檔算進過期判斷是設計審否決過放寬的(實驗回饋小修第一批 r1 四席三席 major),筆記算進過期判斷在同一份計劃列為另案評估;卡的是順序沒人講] [不選:放行檔或純筆記改動不讓表態與留痕過期(舊否決,事後加放行或改合約行可繞過已審的判定)]
  WHY:情境題 --carry 帶舊答案時,依新舊段首行號差把 evidence 平移,段的舊位置讀不到就清空 evidence 並寫一句要重填 [出處:2026-12-03 Android 小專案實驗 T23] [因:段身分是段內容雜湊,身分相同代表段內容一字不差,段內相對位移精確] [不選:段身分加行號(插一個函式就讓所有下方段重答);check 放寬 evidence 範圍(會放過真的指錯段)]
---
# 代碼審收尾順序_計劃

## 白話

代碼審快收尾的那一段(選擇點、回頭重讀、表態、盲判、留痕、帳本提交、推送)有六個地方讓人白做工,另加今天實際撞到一次。像搬家時「先打包還是先叫車」沒人講,順序一錯整車貨卸下來重裝。這份計劃用三條統一規則收掉大部分,剩下的逐點補:

1. **推送範圍起點只算一處**:推分支時會擋的那幾步、本機不帶範圍的 `code-loop check`,起點都問同一支 `_push_range_start`。功能分支合過主線就從分岔點算,不再把主線帶進來的別人改動算成這次的;本機檢查跟推送看同一段。
2. **收尾順序一份單源**:工具裡放一份有順序的清單,四個會讓人「做完才發現要重來」的訊息都印它、兩份手冊照它寫;表態過期時點名是哪幾支不是簿記檔的檔害的。過期規則本身不放寬(舊否決,見下節)。
3. **內容沒變、只是位置動了,紀錄跟著平移**:情境題 `--carry` 依段首位移平移證據行號;盲判紀錄跟著表態的來源分支走(段身分本來就綁內容)。

逐點補的:修正紀錄多一個「測試缺口」類別、只改測試時提示 `at` 指測試檔;回頭重讀的報告有預設存檔位置;合併提交首推空樹時講明為什麼不認合進來那一側;推送時簽出的版本跟被推的不同要提醒;跨 repo 派工的說明拉成派工步驟第一條。

## 為什麼

- 2026-12-03 新 Android 小專案全流程實驗,工具毛病紀錄 T19、T21、T23、T24、T25、T26 六條(各自的議題見 related)。
- 2026-12-04 實測:功能分支把主線 merge 進來後重推,推送前的 code-loop 檢查從遠端舊值算範圍,把主線帶進來別人的高風險改動算成這次的、要求高風險代碼審留痕;用主線分岔點算就過。當場的繞法是先把遠端分支 ref 指到主線再推,GitHub 因頭等於基底自動關了 PR、要重開。同一次重推前,回頭重讀閘也要求把 5 篇重新對照。

## 舊否決比對

- 「放行檔(`.lumos/lint-waivers.json`)算簿記、提交它不讓表態與留痕過期」:[[Projects/實驗回饋小修第一批_計劃]] 設計審 r1 四席三席判 major(另立第二份簿記清單、連帶放寬修正關卡與資安背書等六個入口、事後加放行可繞過已審的判定),整項拿掉。本案不重提,改走規則 2(順序單源加過期訊息點名)。
- 「純筆記提交讓表態過期」:同一份計劃〈不做〉列為「夾帶面更大,另案評估」(不是設計審否決,是那一版的範圍刀)。本案同樣不放寬:筆記裡有 ★INVARIANT★ 合約行,`pitfalls` 也會因「改到存著已登記殘留的筆記」升 high,留痕之後改筆記不重審等於合約行可以不經審查改掉。
- [[Systems/pitfalls-code-loop]] 的 WHY「手動 code-loop check 不帶範圍時,主線候選多加本機 main/master」(2026-10-13,本機主線可能有還沒推的提交):本案保留,只在目前簽出的就是 main 或 master 時把它自己從候選拿掉——它被當成自己的主線,才會印「merge-base == HEAD」放行(議題 5 症狀 3)。
- [[Projects/新分支首推會擋的閘改用真起點_計劃]]〈不做〉把「CI、一般增量推送的範圍」排出那一版,〈天花板〉1 把「合過主線」留給 [[Issues/推送前其他閘的範圍在合過主線時會多算]];本案就是接那一半,沿用它選定的 `_push_range_start`,不另起算法。

## 用詞

- **會擋的範圍**:推送前掛鉤 `pp_block_range_for` 算出、餵給波及計算、風險分級、規格閘、code-loop check、逃逸記帳的那段範圍。
- **主線分岔點**:`_push_range_start` 算的起點——頂端跟主線候選的最佳共同祖先;每一個分岔點都是遠端舊值的祖先時才用遠端舊值(一般增量推送)。
- **收尾順序**:選擇點處置與放行 → 回頭重讀與改筆記 → 壓提交或 rebase → 表態(含情境題盲判)→ 凍結判定與 `code-loop pass` → 只提交帳本 → 推送。
- **簿記檔**:`_BOOKKEEPING_FILES` 與 `_BOOKKEEPING_DIRS` 列的帳本與卷證;只有它們的改動不讓表態與留痕過期。
- **段身分**:情境題一段材料的內容雜湊(不含行號)。

## 範圍

1. **推送範圍起點單源**(議題 5、今天的現象、[[Issues/推送前其他閘的範圍在合過主線時會多算]] 的 code-loop 那一半):掛鉤 `pp_block_range_for` 對所有 `refs/heads/*` 推送都問 `lumos push-range`(原本只在遠端舊值全零時問);本機 `code-loop check` 與 `code-loop pass` 不帶 `--diff` 時,主線候選照現行(推送閘的候選再加本機 main/master),但拿掉目前簽出的分支自己;遠端舊值取目前分支的上游(沒有上游當新分支首推),挑法跟推送同一支 `_push_pick_base`。本機主線沒有未推提交時,跟推送算出同一個起點。
2. **收尾順序單源**(議題 3、4):scripts/lumos 新增常數 `_FINISH_ORDER` 與 `_finish_order_hint(步驟)`;`cmd_lint_waive`(選擇點與情境段放行)、`reread-prepare` 結尾與 `reread-check` 擋下訊息、表態過期訊息、`code-loop pass` 因表態或留痕過期擋下,四處都印「你在第幾步、之後再動哪幾步的檔會讓哪幾步重來」。`_codeloop_record_valid_ex` 判「之後動了代碼」時,原因句列出最多 5 支不是簿記檔的檔名(多的寫還有幾支)。skills/lumos-code-loop/SKILL.md 與 skills/lumos-project-notes/commands/06-代碼審與推送.md 各放一份同順序的〈收尾順序〉清單。
3. **情境證據平移**(議題 2):`_kt_sit_template` 帶舊答案時,舊答案那段的 `where`(檔:起-訖)跟新段同檔而且 evidence 行號落在舊範圍內,就照「新段首 − 舊段首」平移;舊段沒有 `where`、檔名不同或行號不在舊範圍內,清空 evidence 並在那一列加 `note` 要重填。
4. **盲判跟著表態來源分支**(議題 5):`code-loop dispositions` 寫入時,樣板是從別的分支 `--carry` 來的就在紀錄記 `carried_from: <分支>`;核盲判時目標分支沒有某段的盲判票,改讀 `carried_from` 那個分支同一段身分的票(段身分相同=材料一字不差)。
5. **修正紀錄測試缺口**(議題 1):`_FIX_CHECK_CATEGORIES` 加 `test-gap`;`--record-template` 的提示寫明「只改測試時 `at` 寫測試檔:測試函式、category 填 test-gap」;`_fix_item_record` 擋「標了已修但沒有改動」時,base..修正後改到的檔裡有測試檔(照專案的測試檔判法,不做測試名對檔),就在原因後面接同一句提示。`test-gap` 跟其他類別一樣算進「同類連兩輪」(只有 other 不算,現行規則不改)。
6. **回頭重讀報告預設位置**(議題 4):`reread-prepare` 對每份項目檔印一個報告路徑(項目檔同資料夾、檔名把 `.md` 換成 `-report.md`),派法那句改成「把報告存到這個路徑」;`reread-record` 的 `--report` 改成選填,不帶就讀那個預設路徑,讀不到照舊 rc2 並印它找的是哪個路徑。派工詞範本 `scripts/templates/note-audit-reread.md` 不改(改字要升版並重跑實驗)。
7. **合併側首推講理由**(議題 5):`_merge_side_start` 遇到空樹或全零起點、而目標版本是兩個母的合併提交時,回一句「推送範圍從空樹算(遠端還沒有這個分支),認不了合進來那一側;在這個分支用 `--carry --branch <原分支>` 帶表態、重記留痕」;不是合併提交照舊不講。`--dispositions-template --carry` 讀不到目標分支任何表態時,stderr 印「這個分支沒有表態;要帶別的分支的答案加 --branch <分支>」。
8. **簽出與被推版本不同要提醒**(議題 5):掛鉤在跑讀工作目錄的那幾道(裁判簽名、測試)之前,任一被推 ref 的本地頂端不等於 `HEAD` 時,印一句「目前簽出 <短碼>,被推的 <ref> 是 <短碼>;簽名與測試讀工作目錄,驗的不是被推的版本」。只提醒,回頭條件見 REVISIT。
9. **手冊**(議題 5、6):兩份手冊加「合回主線再推」一條(`--carry --branch <原分支>`、盲判跟著來源分支、範圍怎麼算);派工步驟第一條拉成「會談開在別的 repo 時」:派工鏡頭算不出範圍、照 `LUMOS-LENS:` 說明從目標 repo 的會談派,或手跑 `lumos impact --diff` 貼進派工詞。
10. **合主線後回頭重讀要求重對照**(今天的附帶現象):先在測試裡重現「功能分支合過主線、主線改了同一支程式的別處」;重現得出來就找出指紋裡哪一段吃到了主線的改動、改成不吃;重現不出來就在這篇寫明條件、該條款改記成既有行為守住。

## 不做

- 放行檔或純筆記改動不讓表態與留痕過期(理由見〈舊否決比對〉)。
- 每支檔有家與筆記形狀擋的起點(各有自己的推導;仍歸 [[Issues/推送前其他閘的範圍在合過主線時會多算]])。
- CI 的 code-loop check 範圍(CI 只在推主線與合併請求時跑,推主線本來就從主線自己的舊值算)。
- 簽出與被推版本不同時擋下(先提醒、量誤報,REVISIT 再判)。
- 回頭重讀派工詞範本改字(要升 `_NOTE_REREAD_PROMPT_VERSION` 並重跑實驗,成本不成比例)。
- 自動把表態或留痕重記一次(仍要人或 AI 照順序重跑;工具只講清楚順序與原因)。

## 做法

1. 掛鉤 `pp_block_range_for`:拿掉「遠端舊值全零才問」的條件,改成 `refs/heads/*` 都問 `lumos push-range`;失敗或怪輸出照舊退回 `pp_range_for`(一般增量時就是遠端舊值..頂端,同今天);被訊號中斷照 `pp_stop_if_signaled` 停下。退回時的說明句改成不分首推與增量;掛鉤〈中斷就停〉清單裡「新分支首推起點(push-range)」的閘名與 `t_prepush_interrupt_stops_every_gate` 認的字樣同步改成不分首推。
2. `_codeloop_guard_verdict` 不帶 `diff_range` 那段:範圍照現行看 `HEAD`(`--branch` 只換記帳分支、不換範圍);`HEAD` 是分支時,取 `<分支>@{upstream}` 的提交當舊值(沒有上游給全零)、上游的遠端名當 remote(上游是本機分支、遠端名是 `.` 或查不到時,照 `_lens_default_remote` 的選法)、`refs/heads/<分支>` 當 pushed_ref,交給 `_push_range_start`;`_push_range_start` 多一個選填參數收「另加的主線候選」,本機呼叫時傳本機 main/master 裡不是目前分支的那幾個(推送閘不傳,行為不變)。回 None 照「頂端已在主線上,沒有新東西」放行;回 `_PUSH_START_UNKNOWN` 照現行「算不出 merge-base」fail-open 記帳;回空樹時範圍寫 `<空樹>..HEAD`,空樹取 `_drift_empty_tree`(SHA-256 的 repo 也對);分離 HEAD 照舊走 `_codeloop_default_range`。`code-loop pass` 的 mech_only 走同一條路。
3. `_FINISH_ORDER`(七步的短句清單)與 `_finish_order_hint(step)`:回一段「收尾順序:①…⑦;你在第 N 步,之後再改第 1–3 步的檔,第 4–6 步要重來」;四個印的地方各傳自己的步驟號。兩份手冊的〈收尾順序〉節逐條照抄短句;守衛測試從程式讀常數、比對兩份手冊同順序出現。
4. `_codeloop_record_valid_ex` 最後那句「之後動了代碼」改成帶檔名:過濾掉簿記檔之後的清單取前 5 支(檔名過 `_kill_esc`);全是簿記檔、卻因簿記資料夾裡有程式檔而失效時,列 `_codeloop_bookkeeping_code` 認出的那幾支。這支只負責原因句、不印收尾順序(它有五個呼叫端,語境各不同);收尾順序由範圍 2 的四個印的地方各自接。
5. `_kt_sit_template`:舊答案的 segments 讀 `seg`、`rows`、`where` 三欄;平移寫成小函式 `_kt_sit_shift_evidence(old_where, new_seg, evidence)`,回 (新 evidence 或空字串, 要不要加 note)。
6. 表態紀錄加 `carried_from`(只有 `--carry --branch` 跟寫入分支不同時寫);`_kt_bj_read` 多收一個後備分支參數,核對時目標分支缺票才讀後備分支、同段身分才算。
7. 修正關卡三處(類別常數、骨架提示、擋下原因的提示句)。
8. `reread-prepare` 印預設報告路徑;`reread-record` 參數改選填、預設路徑由項目檔路徑推出。
9. `_merge_side_start` 回理由句的分支,與 `_dispositions_template` 讀不到目標分支表態時的 stderr 一句。
10. 掛鉤加簽出比對那一句(`git rev-parse HEAD` 一次,跟每個 ref 的本地頂端比)。
11. 手冊兩份:〈收尾順序〉節、合回主線一條、跨 repo 派工拉到派工步驟第一條;06 與 SKILL 原本散落的順序句改成指到〈收尾順序〉。
12. 回頭重讀重現測試(範圍 10)先寫,依結果決定改不改指紋。
13. 掛鉤與測試檔是錨點檔,改完要對話核可後簽名。
14. 寫回:lands_in 七篇各補一條 WHY 或改既有句;六篇議題與 [[Issues/推送前其他閘的範圍在合過主線時會多算]] 寫明修法後結案(後者只結 code-loop 那一半,家與筆記形狀那兩道照開著);[[Issues/回頭重讀排在表態之後會讓表態與留痕重來]] 的驗收句「派工詞範本寫明報告存哪裡」改寫成「`reread-prepare` 印預設報告路徑」再結案(範本不改,見〈不做〉)。

PRIOR-ART: 範圍 1 推送範圍——git 的 pre-push 掛鉤只給「遠端舊值、本地新值」兩個端點,範圍怎麼算留給掛鉤(githooks 文件);GitHub 分支保護的「過期核准」以合併基底(目標分支與來源分支最近的共同祖先)為準判 PR 的改動,合併請求的差異也是對分岔點算;本案沿用工具裡已選定的 `_push_range_start`,跟 GitHub 看 PR 的方式同一種。
RETIRE-IF: pitfalls、impact、spec-gate、code-loop check 都自己吃 --push-remote/--pushed-ref 時,`pp_block_range_for` 與 `lumos push-range` 一起撤掉(同 [[Projects/新分支首推會擋的閘改用真起點_計劃]] 的撤除條件)。
PRIOR-ART: 範圍 2 收尾順序——Gerrit 的核准只在「沒改程式」(changekind NO_CODE_CHANGE、TRIVIAL_REBASE)時沿用,GitHub 分支保護推新提交就讓核准過期;兩者都不放寬「改了東西就要重審」,只把哪種改動算沒改講清楚。本案同樣不放寬,只把順序與過期原因講清楚。
RETIRE-IF: 連續 8 週治理帳沒有「表態記錄過期」緊接在放行檔或筆記提交之後的紀錄,而且新 session 的實驗回報不再出現收尾順序問題,就把四處印的順序提示縮成只在過期訊息印。
PRIOR-ART: 範圍 3 證據平移——Gerrit 的 ported comments 在新 patchset 估算留言該落在哪一行、估不到就退成檔層級留言;git patch-id 對改動算不含行號的指紋,行號位移不改身分。本案的段身分本來就不含行號,平移只需要新舊段首的差,估不到(舊位置缺)就清空要人重填,對應 Gerrit 的退回做法。
RETIRE-IF: 情境題 evidence 改成記「段內第幾行」而不是檔案行號時,平移函式撤掉。
PRIOR-ART: 範圍 4 盲判跟著來源分支——Gerrit owners 外掛在只因 rebase 造成行號位移、擁有的檔內容沒變時保留核准;本案以段身分(內容雜湊)相同為條件沿用盲判票,同一種「內容沒變就沿用」。
RETIRE-IF: 盲判紀錄改成按段身分記、不按分支記時,後備分支參數撤掉。
PRIOR-ART: 範圍 5–9 是錯誤訊息、預設值與手冊修正,沿用既有指令形狀,沒有新機制。
RETIRE-IF: 範圍 5–9 都是錯誤修正,不設撤除條件。

## 實務隱患

- **守衛面**:不排除——範圍 1 改了推送前會擋的範圍與本機 check 的範圍。一般增量推送(沒合主線)時 `_push_range_start` 回遠端舊值,範圍不變;合過主線、rebase 後強推時改從分岔點算,看的是整條分支對主線的改動(比遠端舊值..頂端少了主線帶進來的、多了這條分支先前已推的提交)。先前已推的提交在那次推送時已經判過,這次再判一次只會多擋、不會少擋自己的改動。
- **本機 check 會變嚴**:在主線上、遠端還沒有主線時,本機 check 原本印「merge-base == HEAD」放行,改後跟推送一樣從空樹算、照擋——這正是議題要的「本機與推送同一範圍」,但使用者會看到原本過的本機檢查變成擋。
- **時間**:每次推分支多一次 `lumos push-range`(實測單次約 0.8 秒)。
- **盲判沿用**:只在段身分相同時沿用,段材料改了一字就不沿用;來源分支的票本來就是乾淨代理判的,沿用不降低獨立性。
- **舊版混用**:新掛鉤配舊 lumos 時 `push-range` 照有(2026-10 起就有),行為照新;舊掛鉤配新 lumos 時只有首推問 push-range,同今天。
- 已排除:金流:只改推送前檢查的範圍、訊息與手冊,不碰付款或金額計算
- 已排除:對外送出:都在本機判,不連網、不送資料
- 已排除:不可逆:治理帳照舊逐筆追加;新欄位 carried_from 是追加欄位,還原提交後舊程式忽略它
- 併發與交易:已排除:單人依序操作,沿用既有帳本寫法

## 驗收條款

- [S1] [scope:1] 當功能分支已推過、之後把主線(主線上有別人新增的高風險寫法)merge 進來再推時,推送前掛鉤的 code-loop check 範圍 應 從主線分岔點起算,不因主線帶進來的改動要求高風險留痕 [test:t_prepush_merged_main_block_range]
- [S2] [scope:1] 當功能分支沒合主線、只多了新提交的一般增量推送時,會擋的範圍 應 仍是遠端舊值..頂端;`lumos push-range` 失敗時 應 退回同一個範圍 [test:t_prepush_incremental_range_unchanged]
- [S3] [scope:1] 當不帶 --diff 跑本機 code-loop check、本機主線沒有未推提交時,範圍 應 跟推送前掛鉤對同一分支算出的會擋範圍相同(合過主線、一般增量、遠端還沒有主線而在主線上三種形狀各一次);本機主線領先遠端時 應 照舊以本機主線為候選 [test:t_codeloop_check_local_range_matches_push]
- [S4] [scope:2] 當兩份手冊的〈收尾順序〉節跟程式常數 `_FINISH_ORDER` 的步驟或順序不一致時,守衛測試 應 點名哪一份、哪一步並紅 [test:t_finish_order_docs_match]
- [S5] [scope:2] 當選擇點放行、回頭重讀產項目檔、表態過期、code-loop pass 因過期擋下四種情形時,輸出 應 各含收尾順序與「你在第幾步」 [test:t_finish_order_hint_printers]
- [S6] [scope:2] 當表態或留痕因之後動了非簿記檔而過期時,原因 應 列出那些檔名(最多 5 支,多的寫還有幾支),簿記檔 應 不列 [test:t_record_expired_names_files]
- [S7] [scope:3] 當情境段上方插入兩個函式、段內容不變而段首下移時,`--dispositions-template --carry` 應 把舊 evidence 行號照段首位移平移,接著 code-loop check 應 不擋 evidence 不在段範圍 [test:t_kt_sit_carry_shifts_evidence]
- [S8] [scope:3] 當舊答案那段沒有 where、或 evidence 不在舊段範圍內時,carry 應 清空那列 evidence 並加一句要重填的 note [test:t_kt_sit_carry_clears_unknown_where]
- [S9] [scope:5] 當修正紀錄某組 category 填 test-gap 時,fix-check 應 收;填 other 以外的未知值 應 照舊擋 [test:t_fix_check_test_gap_category]
- [S10] [scope:5] 當修補只改測試檔、修正紀錄 at 填產品碼函式時,fix-check 的原因 應 接「只改測試時 at 寫測試檔:測試函式、category 填 test-gap」 [test:t_fix_check_test_only_hint]
- [S11] [scope:6] 當 reread-record 不帶 --report、項目檔旁有預設報告檔時,應 照常記錄;預設檔不在時 應 rc2 並印它找的路徑 [test:t_reread_record_default_report]
- [S12] [scope:7] 當推送目標是兩個母的合併提交、推送範圍從空樹算時,code-loop check 擋下的原因 應 說明為什麼不認合進來那一側並給 --carry --branch 的做法;不是合併提交時 應 不多印 [test:t_merge_side_first_push_says_why]
- [S13] [scope:7] 當 `--dispositions-template --carry` 讀不到目標分支任何表態時,stderr 應 印「要帶別的分支的答案加 --branch」 [test:t_disp_template_carry_empty_hint]
- [S14] [scope:4] 當主線上的表態是從功能分支 --carry --branch 帶來、主線沒有盲判票時,code-loop check 應 讀功能分支同段身分的盲判票、不擋缺盲判;段身分不同的段 應 照擋 [test:t_blind_judge_follows_carried_branch]
- [S15] [scope:8] 當被推 ref 的本地頂端不等於目前簽出的 HEAD 時,推送前掛鉤 應 印簽出與被推版本不同的提醒;相同時 應 不印 [test:t_prepush_warns_checkout_mismatch]
- [S16] [scope:10] 當功能分支合過主線、主線只改了同一支程式的別處時,reread-check 應 不要求重新對照分支已對照過的守檔筆記 [test:t_reread_merged_main_no_reask]
- [S17] [scope:9] 當讀 skills/lumos-code-loop/SKILL.md 的派工步驟時,第一條 應 是「會談開在別的 repo 時」那條 [test:t_dispatch_cross_repo_doc_first]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 分支 f 已推到 o1;主線從分岔點 m0 前進到 m1(m1 新增一支有高風險寫法的檔);f 合 m1 成 f2 再推 | code-loop check 收到的範圍起點是 m1,tier 不因 m1 那支檔變 high | 範圍一推送範圍單源;今天合主線重推實測 |
| S1 | 同上,但 f2 自己也新增一支高風險檔 | tier high、照擋缺留痕 | 範圍一不少擋分支自己帶進的高風險改動 |
| S2 | f 從 o1 多兩個提交、沒合主線 | 範圍 o1..頂端 | 範圍一一般增量推送照舊用遠端舊值 |
| S2 | 同上,假 lumos 的 push-range 回 1 | 範圍 o1..頂端,印退回說明 | 做法一推送範圍指令失敗時退回原範圍 |
| S2 | 遠端已有 main(o1);本機 main 是 o1 加一個 f 的 --no-ff 合併提交;推 main | 範圍起點仍是 o1(被推的那條主線不算主線候選),合併側認定照舊 | 範圍七合併側要求第一個母等於起點 |
| S3 | 三種形狀各在本機 check 與掛鉤各算一次 | 兩邊起點相同 | 議題五要求本機檢查與推送用同一範圍 |
| S3 | 在主線上、遠端沒有主線 | 本機 check 從空樹算,不再印 merge-base == HEAD 放行 | 議題五症狀三本機在主線上誤放行 |
| S3 | 在功能分支、本機 main 比遠端 main 多一個已合進分支的提交 | 起點是本機 main(同改之前) | 舊決定本機主線可能有未推提交 |
| S4 | 06 手冊少了第 2 步 | 紅,點名 06 與第 2 步 | 做法三手冊收尾順序要跟程式常數一致 |
| S4 | SKILL 手冊第 3、4 步對調 | 紅,點名 SKILL 與順序 | 做法三手冊收尾順序的先後要跟程式一致 |
| S5 | `lint-waive choice:a.kt:3 --note …` | 輸出含收尾順序、「你在第 1 步」 | 議題三放行檔要在表態之前提交 |
| S5 | 表態後改筆記再 code-loop check | 過期訊息含收尾順序、「你在第 4 步」 | 議題四回頭重讀要排在表態之前 |
| S6 | 表態後提交 `.lumos/lint-waivers.json` 與一篇筆記 | 原因列這兩支,不列治理帳 | 範圍二過期訊息點名不是簿記檔的檔 |
| S6 | 之後動了 7 支非簿記檔 | 列 5 支、「還有 2 支」 | 範圍二過期訊息點名檔案的上限五支 |
| S7 | 段 a.kt:40-60、evidence a.kt:55;上方插兩個函式後段變 a.kt:52-72 | carry 後 evidence 是 a.kt:67,check 不擋這列 | 議題二情境題沿用答案時行號要跟著位移 |
| S8 | 舊答案那段沒有 where | evidence 空字串、note 要重填 | 範圍三舊段位置缺時清空要人重填 |
| S8 | evidence a.kt:30,不在舊段 40-60 | evidence 清空、note 要重填 | 範圍三證據不在舊段範圍時清空重填 |
| S9 | category test-gap | 不報 category 問題 | 議題一修正紀錄要有測試缺口類別 |
| S9 | category foo | 照舊報不在固定清單 | 修正關卡原有的類別白名單照舊擋 |
| S10 | 只改 tests/x_test.py,at 填 src/a.py:f、tests 列 x_test 的測試 | 原因接 test-gap 提示 | 議題一只改測試時提示修正紀錄指測試檔 |
| S11 | 項目檔 reread-abc-claude.md 旁有 reread-abc-claude-report.md,不帶 --report | 照常記錄 | 範圍六回頭重讀報告有預設存檔位置 |
| S11 | 預設報告檔不在 | rc2,印 reread-abc-claude-report.md | 範圍六預設報告檔不在時講找哪個路徑 |
| S12 | 遠端沒有 main;本機 main 是 f 的 --no-ff 合併提交;推 main、main 沒有表態 | 擋下原因含「遠端還沒有這個分支」與 --carry --branch | 議題五合併提交首推空樹要講不認的理由 |
| S12 | 推一般提交(不是合併提交)、沒有表態 | 擋下原因不多那句 | 範圍七不是合併提交時不多印說明 |
| S13 | 在 main 上 `--dispositions-template --carry`,main 沒有表態 | stderr 含 --branch 提示 | 範圍七沿用答案讀不到時提示帶分支 |
| S14 | main 的表態 carried_from=f;f 有段 s1 的兩位盲判票;main 段 s1 身分同 | 不擋缺盲判 | 範圍四盲判跟著表態來源分支沿用 |
| S14 | 同上但 main 的段 s2 身分不在 f 的票裡 | 擋缺盲判 s2 | 範圍四段身分不同的段照舊要盲判 |
| S15 | 簽出 f、推 main(main 頂端不等於 HEAD) | 印提醒 | 議題五症狀四簽出與被推版本不同 |
| S15 | 簽出 f、推 f | 不印 | 範圍八簽出就是被推版本時不提醒 |
| S16 | f 對 a.py 的函式 g 改動已對照;主線改 a.py 的函式 h;f 合主線再跑 reread-check | 不列需要重新對照 | 範圍十今天合主線後回頭重讀要求重對照 |
| S17 | 讀 SKILL 派工步驟 | 第一個子條目含「會談開在別的 repo」 | 議題六跨倉庫派工說明拉到派工步驟開頭 |

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| pre-push 只給遠端舊值與本地新值,範圍由掛鉤自己算 | git 官方 githooks 文件 | https://git-scm.com/docs/githooks |
| PR 的改動與過期核准以合併基底為準 | GitHub 變更紀錄與社群討論 | https://github.blog/changelog/2023-06-06-security-enhancements-to-required-approvals-on-pull-requests/ ;https://github.com/orgs/community/discussions/58535 |
| 只有沒改程式時才沿用核准 | Gerrit copyCondition 的 changekind | https://opendev.org/opendev/gerrit/commit/f5c08415e0b9e71d260de3b32a2031ae85fd8136 |
| 只因 rebase 行號位移、內容沒變時保留核准 | Gerrit owners 外掛 | https://gerrit.googlesource.com/plugins/owners/+/refs/heads/master%5E%21/ |
| 留言跟著新版本搬行、搬不了退成檔層級 | Gerrit ported comments 文件 | https://gerrit.googlesource.com/gerrit/+/HEAD/Documentation/user-porting-comments.txt |
| 改動指紋不含行號 | git patch-id 文件 | https://git-scm.com/docs/git-patch-id |
| 只在 diff 真的變了才撤核准(比 range-diff) | withgraphite/dismiss-stale-approvals | https://github.com/orgs/community/discussions/12876 |
| 合併佇列在合起來的提交上跑檢查 | GitHub merge queue 文件(對照:本案不採,lumos 推送閘不經佇列) | https://docs.github.com/en/enterprise-server@3.17/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue |
| 起點只算一處 | 既有計劃 | [[Projects/新分支首推會擋的閘改用真起點_計劃]] |
| 放行檔與筆記不放寬 | 既有設計審否決 | [[Projects/實驗回饋小修第一批_計劃]] |
| 六條議題 | 2026-12-03 Android 小專案實驗 T19、T21、T23–T26 | [[Issues/修補只動測試時修正紀錄不知道指哪裡]];[[Issues/情境題沿用舊答案時證據行號不跟著位移]];[[Issues/放行檔要在表態前提交的順序沒人講]];[[Issues/回頭重讀排在表態之後會讓表態與留痕重來]];[[Issues/合回主線推送時表態與盲判要整份重來]];[[Issues/派工鏡頭跨repo用不了的說明埋太深]] |
| 合主線後重推被誤要求留痕、PR 被自動關 | 本次工作實際撞到 | 實測 2026-12-04:功能分支 merge 主線後重推,code-loop 檢查從遠端舊值算範圍、要求替主線帶進來的高風險改動留痕;改用主線分岔點算就過;把遠端分支先指到主線再推時 GitHub 自動關了 PR |

## 回退

還原本案的提交即可:改的是掛鉤的範圍推導、本機 check 的預設範圍、訊息、樣板與手冊;新欄位 `carried_from` 是追加欄位,還原後舊程式不讀它,治理帳不用動。掛鉤是錨點檔,還原後要重新簽名;消費專案要重跑 `lumos update` 才拿到還原後的掛鉤。

## 天花板

1. 每支檔有家與筆記形狀擋的範圍照舊,合過主線時仍可能多算。
2. 收尾順序靠訊息與手冊,不機械擋「順序錯」;做錯照舊要重來一次,只是會講清楚為什麼。
3. 遠端還沒有主線時第一次推主線,表態仍要 `--carry --branch` 帶一次、留痕仍要重記。
4. 本機主線有還沒推的提交時,本機 check 的範圍比推送窄(舊決定刻意保留本機主線當候選);推送前掛鉤照算,不會漏擋。

REVISIT:2027-01-15 看治理帳與推送紀錄:範圍 8 的簽出不同提醒出現幾次、幾次是真的推錯版本;真推錯有一次就改成擋下,零次而誤報多就撤掉
