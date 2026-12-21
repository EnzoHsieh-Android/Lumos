---
type: project
status: doing
created: 2026-12-21
updated: 2026-12-21
tags:
  - type/project
  - status/doing
  - scope/node-content
lands_in:
  - Systems/筆記內容閘
  - Systems/記憶過期清掃
  - Systems/存量漂移守衛
related:
  - "[[Systems/筆記內容閘]]"
  - "[[Systems/記憶過期清掃]]"
  - "[[Systems/存量漂移守衛]]"
  - "[[Projects/守檔筆記對照改動_計劃]]"
  - "[[Projects/筆記格子寫法與過期檢查_計劃]]"
  - "[[Projects/回頭條件消失式與生來成立_計劃]]"
---
# 教訓適用範圍與符號改動回頭_計劃

> 白話:兩件記憶路線的小改。第一件,寫回去的教訓(筆記裡的踩坑紀錄、Claude 的回饋記憶)要講清楚「什麼情況適用、什麼情況不適用」,特別是「改測試、改預期值、略過」這類動作型的教訓,要點名它不適用於「測試抓到真 bug」——論文量到代理會把一次性的「這支測試過時了、改掉」記成「失敗的測試就改」,之後遇到真 bug 也照改。第二件,作者可以在筆記裡寫一條回頭條件,綁住某支程式檔裡的某個函式或類別;那段程式的本體一改,那次推送就點名這一行(只點名、不擋),`drift scan` 會一直列到有人加上結案標記或重新定錨。兩件的提醒都不擋推送與提交;唯一會擋的是新條件「寫錯文法」,那是既有「回頭條件寫錯在提交時擋」的規則(見〈不做〉)。

## 需求原話

- 主人 2026-12-21:「這三條可以排在優化計劃裡」(指調研報告 `/Users/enzo/.orca/bots/jacob/memory/reports/2026-12-21-x-research-project-memory.md` 的三條建議,報告在 repo 外;這次只做前兩條,第三條「消融探針重量圖譜」不做)。
- 派工詞(編排者轉述主人):第一件「寫回的教訓每條要寫『只在什麼情況適用、什麼情況不適用』;教訓如果是『改測試、改預期值、略過』這類動作,要點名它不適用於『測試抓到真 bug』」「放進筆記內容閘的提醒(只提醒不擋……)以及記憶過期清掃的檢查項。先查現有 WHY、[因]、[出處]、RETIRE-IF 欄位與這件的關係,能併進既有欄位就不要另開新格式」。
- 派工詞:第二件「筆記掛在檔案加符號上,符號一改筆記就標待處理……同樣先只提醒不擋。要同時適用 Kotlin、Java、C#(主人 2026-12-12 裁:選擇點類功能要同樣適用 C#)」。
- 編排者 2026-12-21 代裁(待主人複核):第二件選「作者自己宣告的綁定 [when-changed:路徑::符號],只提醒不擋,留到加 [closed:] 為止」;條件是計劃寫明跟 2026-09-30 報告的差別並引那次的數字、Kotlin/Java/C#/Python 都要有先紅的測試、合併請求說明寫一句「沒有自動回填既有筆記的綁定」。

## 為什麼

- **Memory Trap(arXiv 2611.07554)**:代理修過一次過時測試後把它記成「失敗的測試就改」;之後遇到真 bug,Sonnet、Opus 改測試讓它過的比例從 3～12% 升到 41～82%(上面那份 repo 外調研報告第 18–19 行轉述,原文沒逐字核對)。lumos 的教訓寫回有三個出口:圖譜摘要的 PITFALL 行、Claude 自動記憶的回饋檔、技能說明;三處目前都沒有要求寫「什麼情況不適用」。
- **既有欄位查過,能併就併,併不進的只開一個鍵**:
  - `[出處:]` 是這條從哪來,`[因:]`(WHY)與 `[根因:]`(PITFALL)是為什麼會發生,`RETIRE-IF:` 是計劃裡「看到什麼就把整個機制撤掉」(時間軸上的撤除,不是情境上的適用)。四者都不是「適用範圍」。
  - 「什麼情況適用」併進既有鍵:PITFALL 本來就認 `[觸發:]`(什麼情況會踩到,範本有列)與 `[applies:]`(哪個路徑或模組;格子白名單收、但範本的 PITFALL 列還沒列,〈範圍〉4 補);兩個任一寫了就算有寫適用。
  - 「什麼情況不適用」併不進既有鍵:`[applies:]` 已被 [[Projects/筆記格子寫法與過期檢查_計劃]]〈範圍(G)〉規定「只寫具體路徑或模組」,把情境寫進去會跟它打架;`[觸發:]` 講的是正向情境。所以只開一個新鍵 `[不適用:]`,文法跟既有格子完全相同(`[鍵:值]`,可重複),不另開新格式。
  - 回饋記憶不開欄位:要求正文寫一句「不適用:…」。
- **第二件跟 2026-09-30 否決的不是同一件**:那次量的是「自動抓段落提到的所有程式名稱,名稱的定義在段落寫完後被改過就標可能過時」(`governance/eval/stale-ref/report-2026-09-30.md`):rtb 20 處真漂移只標到 8 處、其中只有 3 處是因為讓它失效的那次改動;抽 30 段被標的只有 2 段真;全圖譜 2,685 段標 665 段;誤報主要是 `append`、`env` 這種同名不同物,以及只加欄位、補測試的改動。結論「不能用,不做」。本案:
  - 不自動抓名稱:只有作者自己寫下 `[when-changed:路徑::符號@指紋]` 的那一行才綁,路徑必帶,同名不同物的誤報來源不存在。
  - 不回填:既有筆記一條都不加綁定(合併請求說明照寫)。
  - 量的是「那個符號的本體」,不是整支檔或段落最後修改時間。
  - 2026-12-21 在本 repo 用「自動抓提到的符號」重做原型:101 篇家筆記、431 個符號,當下就有 20 篇會被標,多半是 `main` 這種大函式被別的功能順手改到——自動綁照樣吵,印證 09-30 的結論;作者宣告的綁定把選擇權交給知道「這段說明靠哪段程式成立」的人。
  - 09-30 量到「一半的漂移段落根本沒寫程式名稱」,本案也救不回那一半;本案只服務「作者知道這段說明靠某個函式成立」的情況。
- **為什麼掛在條件式回頭條件上**:條件式回頭條件本來就有「寫在筆記一行、條件成立就點名、加 `[closed:]` 才結束」的整條路(推送時判轉變、`drift scan` 列全部、`[by:]` 期限、doctor 到期唸、`drift ack` 表態),也已經有 `when-symbol`(判定義在不在)。缺的只是「本體改了沒」這一種條件。

PRIOR-ART:①最小解層級——第一件「適用」併進既有 `[觸發:]`/`[applies:]`,「不適用」只開一個同文法的鍵;提醒照既有「新寫句子寫法提醒」(wording)的先例自成一套容器與開關,掛在筆記內容閘同一個上線點;記憶清掃多一段唯讀檢查。第二件在既有條件式回頭條件多一個條件鍵,判轉變、列出、結案、表態全部沿用,只在推送判定裡把這種條件的結果歸到既有的「只列出」那一類 ②世界解過——Doorstop 的 suspect 連結(項目存被連目標的雜湊章,目標一變就標 suspect,要人跑 `doorstop clear` 或 `doorstop review` 才清掉;https://pypi.org/project/doorstop/1.1 的版本紀錄)、Swimm 的 code-coupled docs(文件綁程式片段,程式改了文件沒跟上就標「Review required」;https://docs.swimm.io/ide-integrations/vs-code/ide-plugins-vscode-keep-docs-up-to-date )、Git 判「改動落在哪個函式」對大括號語言用正規式比對宣告行、已知巢狀時會判錯(https://www.kernel.org/pub/scm/git/git.git/log/userdiff.c )、Python 官方語法樹節點帶起訖行號(https://docs.python.org/3/library/ast.html );2026-07-07 圖譜〈先問世界_存量掃描裁定〉已把 Doorstop 式 suspect 語意列為該做的中型項 ③裁定=borrow-design:借 Doorstop 的指紋綁定與明確清除;Python 用語法樹,其他三種語言借專案既有「選擇點」的層級判法(`_kt_sit_levels` 與宣告樣式):只認頂層與類別層的行首宣告、本體收到下一個同層宣告之前——跟 Git 判函式名(行首宣告樣式,https://lore.kernel.org/git/7214a40b-c067-0465-28da-fb303591d876@kdbg.org/t/ )與 ctags 的所在範圍加結尾行(https://docs.ctags.io/en/latest/output-tags.html )同一個形狀;r1 自創的「從敘述邊界往前看」兩輪被打穿,不用。
RETIRE-IF:①教訓適用範圍提醒:上線 8 週後,治理帳 `note-shape` 的 hinted 事件裡 check=lesson-hints 出現 0 次(沒人寫新教訓或提醒沒觸發),或抽 10 次觸發裡被照做補上 `[不適用:]` 的不到 2 次(提醒沒人理),就撤那條提醒;記憶清掃那一段:REVISIT 那天對同一個記憶目錄跑一次清掃(`python3 scripts/hooks/claude/memory-sweep.py --dir <記憶目錄>`),點名篇數沒有比基準少就撤(基準:實作完成當天用最終的點名條件對同一個記憶目錄跑一次的篇數,寫進本計劃〈審計修正紀錄〉後面的「基準」一行) ②`when-changed`:上線 8 週後 `lumos drift scan` 認得的條件式回頭條件裡沒有任何一行含 `when-changed`(用 scan 數,不用 grep——計劃與指令說明本身就寫著這個字面),或用了的行裡被點名後結案理由是「回頭看了、沒事」的超過九成,就撤這個條件鍵。
REVISIT:2027-03-15 照 RETIRE-IF 兩條量一次:治理帳 hinted 的 lesson-hints 次數與抽樣、記憶清掃點名篇數、全圖譜 `when-changed` 行數與結案理由;結果寫進本計劃。

## 範圍

1. **教訓適用範圍提醒(lesson-hints)**:落在 [[Systems/筆記內容閘]]。提交時,這次新寫的摘要 PITFALL 行:沒有 `[觸發:]` 也沒有 `[applies:]`,就提醒補「什麼情況適用」;沒有 `[不適用:]`,就提醒補「什麼情況不適用」;同一行的提醒合成一條。照既有 wording 提醒的先例自成一套:自己的容器、自己的子開關 `note_shape.lesson_hints`(warn 預設/off)、自己的例外隔離、hinted 帳記 check=lesson-hints;不進違規清單、不改回傳碼;冒號後空的骨架行不唸;只看摘要行、只看新寫的行。
2. **動作型教訓要點名「測試抓到真 bug」**:同樣落在 [[Systems/筆記內容閘]] 的 lesson-hints。新寫的摘要 PITFALL 或 RULE 行,核心一句或 `[修法:]` 的值裡有「對測試動手」的字眼(字表與「同一小句裡命中位置前面有禁止詞的不算」都見〈做法〉1),而且所有 `[不適用:]` 的值裡沒有真 bug 字樣(〈做法〉1 那份,全案唯一),就提醒「這條教的是改測試或略過,`[不適用:]` 要點名『測試抓到真 bug』」。WHY 行不看(決策紀錄不是教訓)。
3. **記憶過期清掃多一段「動作型教訓沒寫不適用」**:落在 [[Systems/記憶過期清掃]] 管的那支清掃程式。開場掃記憶時,開頭欄位 type 是 feedback 的記憶檔,正文有「對測試動手」的字眼、又沒有真 bug 字樣 → 逐篇點名(最多 10 篇,超過講還有幾篇);框外附一句下一步「在正文補一句 不適用:測試抓到真 bug」。只印、不改檔,不需要圖譜也照跑,吃同一個時間預算。不做「所有回饋記憶都要寫不適用」那一項(理由見〈不做〉)。
4. **文件**:紀律範本〈寫筆記時〉那張表的 PITFALL 列常用選填加 `[applies:]` 與 `[不適用:]`、RULE 列加 `[不適用:]`(提醒會叫人寫的鍵,範本都要列;範本出現的鍵都在 `_SLOT_KEYS`,`t_slots_single_table` 照過),表下加一句寫法;範本鐵則第 6 條(記憶)加一句「回饋記憶寫動作型教訓,正文要寫『不適用:測試抓到真 bug』這類不適用的情況」;寫回圖譜那份指令說明的 PITFALL 寫法補同一句;改完照既有注入流程同步 repo 根的 `CLAUDE.md` 與 `AGENTS.md`。這三份是 Markdown 文件,不屬於「每支程式檔要有家」的範圍,落點不用加。另把 [[Systems/記憶過期清掃]] 的負責範圍欄改成「負責:點名動作型回饋記憶沒寫不適用;不負責:改寫記憶內容」(原本寫「不負責記憶該寫什麼」,新段落會跟它衝突)。 [noclause:只改文件措辭;範本與兩份注入副本的同步由既有 t_claude_block_matches_template 釘]
5. **條件鍵 `when-changed`**:落在 [[Systems/存量漂移守衛]]。寫法 `REVISIT:[when-changed:<路徑>::<符號>@<指紋>][by:YYYY-MM-DD] 一句要做什麼`;路徑必帶;符號是一個 ASCII 識別字(`[A-Za-z_][A-Za-z0-9_]*`;Kotlin 反引號名、C# `@` 前綴名不支援,寫了算文法錯);指紋是 8 個十六進位字(大小寫都收,存成小寫),可以先不寫(見第 8 項)。**一行只能有這一個條件**:同一行另有任何 `when-*` 條件算文法錯——兩個條件在既有判定是「全部成立才成立」,混寫會讓漏報靜默,也會讓本來會擋的條件因為混了一個只提醒的鍵就不擋。條件成立 = 那支檔現在的那個符號本體算出的指紋跟寫下的不同,或檔不在、符號不在。只收在 REVISIT;RULE 的 `[retire:]` 不收(撤除條件要的是「該撤了」,不是「該回頭看」)。
6. **四種語言的符號本體**:同落在 [[Systems/存量漂移守衛]]。Python(副檔名 .py,或沒副檔名、開頭是 Python 的 #! 腳本)用語法樹;Kotlin(.kt、.kts)、Java(.java)、C#(.cs)借既有層級判法認行首宣告(〈做法〉4)。其他副檔名判不了。同名的多個定義(多載、不同類別的同名方法)照在檔裡出現的順序全部算進同一個指紋。
7. **推送與掃描只提醒**:同落在 [[Systems/存量漂移守衛]]。推送前的存量漂移檢查:含 `when-changed` 的行,判定迴圈與候選篩選對它產生的任何結果——成立、判不了、沒寫指紋、超過預算——都變成一筆種類 `changed` 的「只列出」發現,不進「要處理」也不進「判不了」(那兩類在 block 模式會擋);整段準備失敗而條件行全部是 changed 時也一樣(那條出口只在有條件行時才走得到)。整段檢查在進條件判定之前就失敗(讀不出頂端筆記、預算在開始前就用完、算不出範圍事件,三處都在 `_drift_check_core`)的既有出口不改:那三處不看有沒有條件行,既有就會擋。`drift scan` 照列全部成立的行,直到那一行加了 `[closed:]` 或被第 8 項重新定錨。
8. **補指紋**:同落在 [[Systems/存量漂移守衛]]。`lumos drift fix <節點> <行號> --kind changed`(行號是位置參數):把那一行 `when-changed` 的指紋改成工作目錄現在的值(沒寫就補上);`--dry-run` 只印現在的指紋、不寫。這個種類不做乾淨檢查(剛寫下、還沒提交的筆記也能補),只改那一行的指紋那一段。用途兩個:剛寫下綁定時補指紋;回頭看過、說明還成立、要繼續盯時重新定錨。
9. **文件**:條件鍵清單出現的每一處加 `when-changed`(寫回圖譜指令說明的條件鍵段、技能入口的回頭條件段、`reference.md` 的撤除條件段寫明「不收 when-changed」、紀律範本與兩份注入副本的 RULE 撤除條件清單不加);主程式裡否定現況句提醒裡教人「其他語言只看名字有沒有出現,改用 when-file」的那一句(撤除條件那句 `_rule_when_symbol_non_py` 不改,撤除條件不收 changed)改成「非 Python 的函式要盯本體改動用 when-changed,只盯檔在不在用 when-file」;[[Systems/存量漂移守衛]] 那條「check 判不了算要處理,唯一例外是 RULE 撤除條件」的 WHY 補上第二個例外。另外列舉了全部鍵、種類、開關的文件一起改:`docs/指令參考.md` 與 `docs/command-reference.md` 的設定表加 `note_shape.lesson_hints`、`drift fix` 的種類加 changed;`drift fix` 與 `--kind`、`--dry-run` 的說明字串寫明 changed 不做乾淨檢查;自檢指令說明裡 `drift fix` 的種類清單;`reference.md` 可以重複寫的鍵與鍵的意思加 `[不適用:]`;技能入口「五種鍵怎麼選」的數字。寫回圖譜指令說明裡「when-symbol 只認 Python 定義」那句照留(有測試釘)。 [noclause:只改文件與提示措辭;提示字串若有測試釘字面,照改那支測試的期望]

## 不做

- 不自動替筆記綁符號、不回填既有筆記(09-30 量測否決的形狀)。
- 不改「推送前回頭重讀」:那道看「這次也被改過的家筆記」,本案看作者綁的單一符號,兩道並存。
- 不做 doctor 的待複核清單:doctor 不評估條件是既有決定(見 [[Systems/存量漂移守衛]] 筆記格子那條 WHY),要看全部成立的就跑 `drift scan`。
- 不擋:兩件都只提醒;`when-changed` 這個條件本身的任何結果都不會造成擋。整道存量漂移檢查在進條件判定之前就失敗(讀不出頂端筆記、預算在開始前就用完、算不出範圍事件)時,既有就會擋,不管筆記裡有沒有 `when-changed`,本案不改這三條出口(改了等於放寬既有守衛,超出派工範圍);整段準備失敗而條件行全是 changed 時改成只列出(見〈範圍〉7)。另一個例外是「條件寫錯」(路徑空、名稱不是識別字、指紋不是 8 個十六進位字、一行混寫別的條件):那是既有規則「新寫的 REVISIT 條件寫錯在提交時擋」管的,新鍵照同一條走,不另開例外——寫錯的條件永遠不會成立或會讓漏報靜默。
- 不做「所有回饋記憶都要寫不適用」的開場點名:2026-12-21 實測本機 100 篇回饋記憶只有 1 篇寫了「不適用」,這一項會讓開場清掃每次都出聲、安靜模式形同沒有;對新寫的回饋記憶只靠第 4 項的文件要求。
- 不判 Markdown、設定檔、其他語言的符號;不判「改了但意思沒變」(指紋只看文字);不判「字面上寫了真 bug 但意思寫反」(只提醒、看字樣)。

## 做法

### 1. 動作字表與真 bug 字樣(第 2、3 項共用)

- 主程式放常數 `_LESSON_LEXICON`(動詞、中間詞、名詞、禁止詞、真 bug 字樣五組)與比對函式 `_lesson_action_hit(text)`、`_lesson_has_real_bug(text)`;記憶清掃那支檔抄一份同名、逐字相同(那支檔不 import 主程式)。守衛測試照既有 `t_r5path_hooks_verbatim` 的做法,用語法樹取兩支檔裡這個常數與兩支函式的原始碼逐字比對(條款 S5),所以字表與比對規則(小句切法、大小寫)任何一邊改了都會紅。
- 動作字表(比對前不分大小寫):動詞「改、修改、更新、放寬、刪、刪掉、拿掉、跳過、略過、關掉」後面(中間可隔「這支、那支、失敗的、紅的」)接「測試、預期值、預期、期望值、斷言、快照、基準」;或「測試、預期值、斷言、快照、基準」後面接「改、放寬、刪、更新」;或 `xfail`、`@Ignore`、`@Disabled`、整字 `skip`。同一小句(從上一個 `,`、`,`、`。`、`;`、`;`、`!`、`?` 或行首起)裡命中位置前面有禁止詞「不准、不要、禁止、不可、不能、切勿、請勿、別再、別去、別直接」的不算(那是禁止的規矩,不是要人去做的教訓)。單字「別」「勿」不收:會誤中「特別、類別、區別」。
- 真 bug 字樣:「真 bug」「真的 bug」「真錯」「真的錯」「真缺陷」(中間空白可有可無,bug 不分大小寫)。
- 2026-12-21 對本機 100 篇回饋記憶試跑:字表命中 4 篇,其中 1 篇是真的動作型教訓(改字要同步改斷言)、1 篇是講改測試的危險,誤報可接受;最寬的字表(含「預期值」「略過」單字)命中 19 篇,多半是禁止略過的規矩,不採。

### 2. lesson-hints 怎麼接

- 照 `_ns_wording_collect` 的形狀寫一組:`_note_shape_lesson_hints_parse`(走既有 `_note_shape_mode_parse`,鍵 `lesson_hints`)、`_ns_lesson_hints_prepare`、`_ns_lesson_hints_collect`(在 `_note_shape_eval` 逐篇呼叫鏈上、緊接 `_ns_tag_hints_collect` 之後)、`_ns_lesson_hints_collected`、`_ns_lesson_hints_emit`;容器、例外、開關各自獨立,出錯只清自己、印一句「教訓適用範圍提醒這次沒跑完(例外類別名)」,不影響前綴提醒與 wording 提醒;doctor 照 `_ns_tag_hints_doctor_lines` 的先例在關掉或寫錯值時講一行。接線點:`_note_shape_eval` 的簽名多一個容器參數(現有 hints、tags、slots、relaxed、wording 五個之後);`cmd_note_shape` 裡 prepare、傳入、collected、emit 四處各加一行;`_note_shape_doctor_lines` 加呼叫 `_ns_lesson_hints_doctor_lines`。
- 鍵用既有 `slot_parse` 取;`[不適用:]` 加進 `_SLOT_KEYS` 與 `_SLOT_REPEATABLE`(不加進必有鍵,不影響既有格子的擋)。沒有新文法鍵的舊寫法 PITFALL 也照判。
- 一行一條提醒(缺適用、缺不適用、動作型缺真 bug 合成一句);hinted 帳的 lines 數的是行數。

### 3. 記憶清掃怎麼接

- 新函式 `lesson_scope(files, tally, deadline)`:自己建一個既有的 `_Clock(deadline)`;判 type:先用既有 `_scannable` 剝掉開頭欄位裡 `|-`、`>` 這類文字區塊,再用正規式找鍵名剛好是 `type` 的行(頂層,或在頂層 `metadata:` 底下縮排一層;值可帶引號、後面可接 `#` 註解;`node_type:` 不算),值是 feedback 才算;沒有開頭欄位的檔略過;正文用既有 `_body` 取。
- 結果:點名行與「還有 N 篇沒列」寫進 `tally.lines`,排在逐條檢查前面、跟圖譜對帳的衝突之後(衝突由 `cross_check` 最後前插,自然排最前);Tally 多一個計數 `lesson` 併進 `changed`,開場的安靜模式才會出聲;時間到了往 `tally.flood` 寫「教訓適用範圍這段時間預算用完,只看了一部分」;出錯照 `cross_check` 的先例 `tally.lines` 加一句「! 教訓適用範圍這段出錯(類別名),跳過」並 `tally.broken += 1`。
- 下一步那句是工具自己的指示,照既有規矩放安全框外(在 `_emit` 的框外段落,有 `lesson` 才印)。
- 檔名照既有 `_clean` 清過才印。

### 4. 符號本體怎麼切

- **讀檔**:被綁的檔用既有 `_DriftProbeTree._read_raw` 的讀法讀原始位元組,但它的上限 `_DRIFT_GONE_MAX_BYTES`(2 MB)寫死在裡面、快取 `_raw` 也共用,所以給它加一個上限參數,上限不同的讀法各用一份快取(when-gone 照舊 2 MB 與原快取)。本案上限:Python `_CHANGED_PY_MAX_BYTES = 8 MB`(主程式 7 MB 進得來;語法樹記憶體見下),Kotlin/Java/C# `_CHANGED_BRACE_MAX_BYTES = 32 MB`;超過判不了。解碼用 `utf-8-sig` 嚴格解(去開頭的 BOM,解不了判不了;跟 `when-gone` 的 `_drift_gone_text` 同一口徑,不用 `_drift_decode` 的替代字元解碼);含 NUL 判不了;`\r\n` 與單獨的 `\r` 都先換成 `\n`,之後一律用 `split("\n")` 切行(語法樹的行號也照這個算,不用 `splitlines()`)。
- **Python**:用語法樹(`ast.parse`)。收任意深度的 `FunctionDef`、`AsyncFunctionDef`、`ClassDef` 名稱相同的節點,以及模組最上層 `Assign`/`AnnAssign` 目標是單一名稱、而且是這個名稱的(元組解包 `a, b = …`、連續指派 `P = Q = 1`、類別裡的屬性不收,見〈誠實界線〉);本體是從第一個裝飾器的行(`decorator_list` 裡最小的 `lineno`,照既有 `_lens_py_defs` 的取法)到 `end_lineno` 的原文行。解析丟 `SyntaxError`、`ValueError`、`MemoryError`、`RecursionError` → 判不了(跟既有 `_drift_py_names` 接的同一組)。
  - 一支檔一版只解析一次,解析完當場把這支檔裡所有被綁名稱的本體行範圍算好存下,語法樹本身不留;兩版依序解析,不同時留兩棵樹。2026-12-21 r2 正確性席實測解析主程式 7.5 秒、尖峰常駐記憶體約 764 MB。
  - 同一支 Python 檔同時被 `when-symbol` 與 `when-changed` 綁到時會解析兩次(`when-symbol` 照舊走 `_drift_py_names`,只存名稱集合),見〈誠實界線〉。
- **Kotlin、Java、C#:借既有「選擇點」的層級判法,只認類別層與頂層的行首宣告**(r2 改方向:r1 的「從敘述邊界往前看」是自創規則,兩輪被打穿;Git 判函式名與 ctags 都是「行首宣告樣式加所在範圍」這個形狀):
  1. 剝註解與字串:Kotlin、C# 用既有 `_choice_strip`,Java 用 `_strip_c_comments(原文, blank_strings=True, keep_length=True)`。C# 另把剝過後行首是 `#` 的整行換成空白(C# 規定預處理指示自己佔一整行;`#region`、`#nullable`、`#pragma` 不再混進宣告)。剝完 `()`、`{}`、`[]` 各自左右個數不相等就判不了(既有 `_tg_functions` 的判法多加 `[]`)。
  2. 每一行在不在頂層或類別層:用既有 `_kt_sit_levels(剝過的全文, 標頭關鍵字表, 類別層關鍵字)`;Kotlin 用 `_KT_SIT_HDR_KW_RE`/`_KT_SIT_HDR_CLASS_KWS`,C# 用 `_CS_HDR_KW_RE`/`_CS_HDR_CLASS_KWS`,Java 新加一組 `_JAVA_HDR_KW_RE`(`class|interface|enum|record` 與 `@interface`)/`_JAVA_HDR_CLASS_KWS`。方法本體、lambda、匿名類別的本體不是類別層,裡面的呼叫、區域變數一律不會被當成宣告。
  3. 宣告行:在頂層或類別層、括號深度 0、而且是一個新敘述的開頭(Kotlin:符合既有 `_KT_SIT_DECL_RE`,或行首是 `init`、`constructor`、`typealias`;C#、Java:上一個程式字是 `;`、`{`、`}`,或上一行只有標註、或檔頭)。只有標註或屬性的行(`@Override`、`[HttpGet]`)不是宣告行,算下一個宣告的開頭。
  4. 宣告了什麼名稱(只看宣告行到它第一個深度 0 的 `{`、`=`、`=>`、`;` 之前那段,叫宣告頭):型別關鍵字(`class`、`interface`、`object`、`enum`、`record`、`struct`)後面那個識別字;Kotlin 的 `fun` 後面跳過泛型 `<…>`、取到 `(` 之前那串 `A.B.name` 的最後一段(擴充函式的接收者不算名稱);C#、Java 是宣告頭裡第一個深度 0 的 `(` 緊前面那個識別字(方法與建構子)。宣告頭裡 `(` 之前就出現 `=` 的是欄位或屬性,不收名稱(不支援),但照樣是宣告行。
  5. 本體範圍:從宣告行(往上連著的標註行一起收)到「下一個同層或更外層的宣告行(往上連著的標註行不算)」或「包住它的區塊收尾的 `}`」之前,再把尾端在剝過的文字裡是空白的行去掉(尾巴的空行與純註解行不收)。層深用剝過文字的 `{` `}` 計數。不分大括號本體、`=`/`=>` 運算式本體、沒有本體的宣告,一律同一條:運算式本體裡的 lambda 大括號不會截斷本體,`data class P(val x: Int)` 後面接 `private const val TAG` 或 `class Q` 時只收 P 那一行,`fun f() = 1` 後面接 `val x`、`init { }` 時只收 f 那一行。
  - 不直接用 `_kt_sit_decl_end` 與 `_choice_enclosing_decls` 的理由:前者有 120 行上限、碰到第一個 `{` 收回就結束(運算式本體裡的 lambda 會截斷),後者只認型別宣告;兩支都不動,本案只借層級計算、宣告樣式與剝註解。
- **指紋** = sha256(`"lumos-when-changed-v" + 版本常數 _CHANGED_FP_VERSION(整數,起始 1)` + 換行 + 各段正規化本體,段與段之間用 `\n\x1e\n`)前 8 個十六進位字(小寫)。正規化逐行做、不跨行合併:
  - Kotlin/Java/C#:原文每一行去頭尾空白,去掉之後是空的行不收。只改縮排、行尾空白、空行不變;改換行位置、字串內容、註解內容都會變(單行字串裡的空白在行中間,照留)。
  - Python:縮排有語意:每一行若開頭至少有定義那一行(第一個裝飾器或 `def`/`class` 那行)的縮排,就減掉那段縮排,不到的照原樣;每行去行尾空白;空行照留(多行字串裡的空行是內容)。整段搬進更深一層、本體裡沒有多行字串時不變;一行改變所屬區塊會變。
  - 改正規化或分隔方式要升版本常數。

### 5. 推送與掃描

- **條件鍵表分兩張**:既有 `_PROBE_KEYS` 不動(撤除條件照舊只認它);新加 `_REVISIT_PROBE_KEYS = _PROBE_KEYS + ("changed",)`。`_probe_parse`、`_probe_check_value`、`_probe_value_err` 三支都多一個參數 `keys`(這次認哪幾個鍵),**預設 `_REVISIT_PROBE_KEYS`**——REVISIT 的呼叫端(`_probe_lines`、提交時擋條件寫錯的 `_ns_revisit_cond_viol`,以及其他直接呼叫 `_probe_parse` 解 REVISIT 的地方)都吃預設;撤除條件的兩條路(`_retire_lines` 呼叫 `_probe_parse`、`_slot_retire_err` 呼叫 `_probe_check_value`)明寫傳 `_PROBE_KEYS`——撤除條件寫 `when-changed` 自然得到既有「不認得的條件鍵」錯誤,推送與 scan 也不會收,不用另外擋。「不是機器式」那句說明列可用鍵時照舊用 `_PROBE_KEYS`。
- **值的檢查與切法**:`_probe_value_err` 加 changed 分支——必帶 `::`、路徑照 `_probe_bad_path`、名稱是 ASCII 識別字、`@` 後若有就必須是 8 個十六進位字;`_probe_check_value` 與 `_probe_norm_value` 照 symbol 的路轉反斜線、正規化路徑、指紋轉小寫;`_drift_cond_split(v, "changed")` 回(路徑, 名稱)、把 `@指紋` 那段切掉,另一支 `_drift_changed_fp(v)` 用同一個切法回指紋或 None——切法只寫在這一處。`prefetch` 與 `_drift_row_unread` 認 changed 帶路徑那支檔。`_probe_parse` 在一行有 changed 又有別的條件時記錯誤「when-changed 要自己一行」**並設 `bad=True`**(推送與 scan 看 `bad` 決定評不評估;只記進 `errs` 的話,舊的或略過檢查寫進去的混寫行在推送時照樣被評估)。
- **判定**:`_DriftProbeTree.one` 加 changed:路徑不在樹上、符號不在 → 成立;讀不出、超過上限、解不了、判不了切法 → None,原因照既有 `gone_why` 的慣例另一支 `changed_why(v)` 給;沒寫指紋 → 成立(原因「還沒寫指紋」,讓推送與 scan 都當成發現列出、掛得上補指紋的提示);其他照指紋比。另寫 `_DriftProbeTree.changed_now(v)` 回現在的指紋或 None,給發現說明與 drift fix 用。
- **候選篩選**同帶路徑的 symbol:那支檔這次有改到才是候選;新寫或改了條件的行一律是候選(既有規則)。
- **推送判定 `_drift_probe_check`**:進來就把行分成「含 changed」與「其他」兩組。其他組照既有流程一字不改。只有含 changed 那組有行時,其他組空的也照樣進整段準備。含 changed 那組在候選篩選與判定迴圈的每一種輸出都組成一筆發現 dict(`kind: "changed"`、`path`、`line`、`text`、`why`;why 前面加「只提醒:」,判不了寫原因、沒寫指紋另附現在的指紋)放進第二個回傳值。種類 `changed` 加進種類總表 `_DRIFT_KINDS`(`_DRIFT_SCAN_KINDS` 由它推出、`drift ack --kind` 的選項與驗證也讀它)與 `_DRIFT_KIND_NAMES`;`_drift_check_c` 對「只列出」照既有只印不擋、`drift ack --kind changed` 的表態照既有能扣。整段準備(`_drift_probe_prepare`)失敗時:其他組有行就照既有回判不了;**其他組是空的(全部是 changed 行)就把失敗原因組成一筆 changed 發現放進只列出**——這幾條出口只在有條件行時才走得到,只有 changed 行時照舊回判不了等於新鍵引進新的擋(r2 正確性席)。
- **發現的提示**:`_drift_fix_hint` 對 kind changed 印補指紋的指令;`_DRIFT_NO_FIX` 不動(probe 照舊說沒有工具改法)。
- `drift scan`:`_drift_probe_scan` 已經收一個 `kind` 參數;scan 把含 changed 的行與其他行分開,各呼叫一次(含 changed 的傳 `kind="changed"`),成立的照列、判不了照列,直到加 `[closed:]` 或重新定錨。新寫就成立的照 `_drift_born_annotate` 的既有做法加「生來成立」說明。

### 6. 補指紋

- 照 `drift fix --kind count` 的路:讀工作目錄那一行、恰好一個 `when-changed` 才改,否則請人手動;算現值用工作目錄的樹與 `_DriftProbeTree.changed_now`;現值算不出就印 `changed_why` 給的原因、不寫;寫之前把改好的那一行重抽一次,指紋真的是現值才寫;寫入走既有 drift fix 的原子寫入與治理帳。
- 要登記的表:`_DRIFT_FIX_KINDS`、`_DRIFT_FIX_SELF_JUDGED`、`_DRIFT_FIX_ALLOWED`、`_DRIFT_FIX_KIND_ARGS`、`_DRIFT_FIX_COMPUTE`;`--kind` 的說明字串加 changed。
- 乾淨檢查:`_drift_fix_load` 裡「只看不寫的不做乾淨檢查」那條件多收 changed。理由:乾淨檢查擋的是「工具整篇重寫時蓋掉別人沒提交的改動」;changed 只替換那一行裡 `@` 後面 8 個字(其他字逐字保留),而它的主要用途就是剛寫下、還沒提交的那一行。

## 誠實界線

- Kotlin/Java/C# 的宣告判法是形狀比對,不是編譯器:`#if`/`#else` 各開一個 `{` 的預處理分支(整支檔判不了,只列出)、Kotlin 反引號名、C# `@` 名、欄位與屬性(C# 屬性、Kotlin `val`/`var`)、方法本體裡的區域函式不支援;Python 的元組解包、連續指派、類別屬性不支援;綁了不支援的種類,第一次推送會以「這次新寫的回頭條件,條件已經成立」點名(既有的生來成立說法),作者看得到。
- 指紋只看文字,不看意思:改了變數名、重排參數、改換行位置也算改。Python 函式本體裡有縮排的多行字串內容時,整段搬深一層也算改。
- 同一支 Python 檔同時被 `when-symbol` 與 `when-changed` 綁到時,一版會解析兩次(主程式一次約 7.5 秒);Python 檔超過 8 MB、其他語言超過 32 MB 判不了(只列出)。
- 推送只在「從不成立變成立」那一次點名;後續推送不再列,要看全部跑 `drift scan`。

## 驗收條款

- [S1] 當這次提交新寫一行摘要 PITFALL 而且沒有 `[觸發:]`、`[applies:]`、`[不適用:]`,提交前應印一條含「什麼情況適用」與「什麼情況不適用」的教訓適用範圍提醒,提交照樣成功;寫了 `[觸發:改名時]` 與 `[不適用:只改文件]` 的行不應有這條提醒 [scope:1] [test:t_lesson_scope_hint_pitfall]
- [S2] 當新寫的摘要 PITFALL 有 `[applies:scripts/lumos]` 但沒有 `[不適用:]`,應只印缺「什麼情況不適用」的提醒;同樣的句子寫在正文、或是這次沒改的舊行,不應提醒;note_shape.lesson_hints 設成 off 時不應有這條提醒,而且前綴提醒(W4)照印;lesson-hints 那段丟例外時,前綴提醒照印、另印一句沒跑完 [scope:1] [test:t_lesson_scope_hint_isolated]
- [S3] 當新寫的摘要 PITFALL 或 RULE 的核心一句或 `[修法:]` 有「改預期值」這類字眼、`[不適用:]` 沒寫真 bug,應印含「測試抓到真 bug」的提醒;`[不適用:測試抓到真 bug]` 就不應印這一條;同樣字眼的 WHY 行、或寫成「不准改預期值」的行不應印;「特別是改預期值之前要先確認」應印(「特別」的「別」不算禁止詞);「禁止在這種情況下改測試」不應印 [scope:2] [test:t_lesson_scope_action_needs_real_bug]
- [S4] 當記憶目錄有一篇 type 為 feedback、正文寫「改字要同步改斷言」而且沒有真 bug 字樣的記憶,開場安靜模式的清掃輸出應點名那一篇、框外有補不適用的下一步;同樣內容但 type 是 project 的、正文寫了「不適用:測試抓到真 bug」的、或沒有開頭欄位的,不應被點名;沒有圖譜時照樣點名;type 是 project、但 `description: |-` 區塊裡有一行 `type: feedback` 的記憶不應被點名 [scope:3] [test:t_memory_sweep_lesson_scope]
- [S5] 當主程式與記憶清掃程式兩份動作字表或真 bug 字樣有一個字不同,守衛測試應紅 [scope:3] [test:t_lesson_lexicon_copies_agree]
- [S6] 當回頭條件寫成 `[when-changed:src/a.kt::f@0123abcd]`,解析應成功;沒有路徑、名稱不是識別字、指紋不是 8 個十六進位字、同一行另有 `[when-file:…]` 時應回寫錯的原因;不寫 `@指紋` 與大寫指紋不應算寫錯(大寫存成小寫);RULE 的 `[retire:when-changed:…]` 應得到不認得的條件鍵錯誤;混寫的那一行解析結果應標成寫錯(bad),推送時不評估 [scope:5] [test:t_when_changed_grammar]
- [S7] 當 Python 檔裡被綁的函式本體改了一行,指紋應改變;只改同檔另一支函式、改兩支函式之間的頂格註解、或把被綁函式整段搬進更深一層時,指紋不應改變;多行簽名的函式改了本體最後一行指紋應改變;把 if 區塊裡的一行退回外層時指紋應改變;多行字串常數改了內容指紋應改變;本體含頂格多行字串的函式整段搬深一層而字串內容沒動時不應改變;被綁函式刪掉時條件應成立 [scope:6] [test:t_when_changed_fp_python]
- [S8] 當 Kotlin 檔裡被綁的函式(大括號本體、`=` 多行本體、`= if … else { … }` 本體各一支)改了本體,指紋應改變;只改另一支函式不應改變;`data class A(val x: Int)` 後面接 `class B { … }`,只改 B 時 A 的指紋不應改變;擴充函式 `fun String.shout()` 改了本體指紋應改變;`fun f() = 1` 後面接 `val x = 2` 與 `init { }`,只改 x 或 init 時 f 不應改變;`fun h() = foo(1)` 後面隔一行接 `@Test fun g() {}`,只把 `@Test` 改成 `@Ignore` 時 h 不應改變 [scope:6] [test:t_when_changed_fp_kotlin]
- [S9] 當 Java 檔裡被綁的方法改了本體,指紋應改變;只改呼叫它的那一行(`foo(x);`、`x.foo(x);`、`new Foo(x);`、`boolean b = a > foo(x);`、`Runnable r = () -> foo();`)不應改變它的指紋;兩個同名多載改了其中一個,指紋應改變;只改字串外的縮排不應改變、改字串裡的兩個空白成一個應改變;方法本體裡 `String name = name();` 這種跟方法同名的區域變數那行改了,不應被當成 `name` 的宣告;參數分好幾行寫的方法改了本體指紋應改變 [scope:6] [test:t_when_changed_fp_java]
- [S10] 當 C# 檔裡被綁的方法(大括號本體與 `=>` 本體各一支)改了本體,指紋應改變;只改另一個方法、或只改 `int Bar() => Foo();` 的 Bar 時 Foo 的指紋不應改變;運算式本體裡含 lambda 大括號時,改大括號後面的部分指紋應改變;`record P(int X);` 後面接 `class Q { … }`,只改 Q 時 P 不應改變;副檔名是 .rb 的檔與不是 UTF-8 的檔應判不了;被綁方法前一行是 `#region Helpers` 時應認得、改本體指紋應改變;開頭有 BOM 的 .cs 檔照常判 [scope:6] [test:t_when_changed_fp_csharp]
- [S11] 當 drift_check.gate 是 block、推送改了某個被 `when-changed` 綁住的函式本體,推送前的存量漂移檢查應把那一行以種類 changed 列出、含「只提醒」與補指紋的指令,回傳碼應是 0;同一行沒寫指紋時也應列出、印出現在的指紋,回傳碼照樣是 0;被綁的檔不是 UTF-8 時也只列出、回傳碼是 0;同次推送裡另一篇的 when-file 行成立時照舊擋;全 repo 的條件行只有一行 when-changed、而整段準備失敗(起點的筆記讀不出)時,應以種類 changed 列出、回傳碼 0 [scope:7] [test:t_when_changed_push_lists_not_blocks]
- [S12] 當一行 `when-changed` 的條件已經成立,`drift scan` 應列出它;那一行加上 `[closed:2026-12-21 回頭看過說明還成立]` 之後不應再列;`lumos drift ack <節點> <行號> --kind changed` 應被接受 [scope:7] [test:t_when_changed_scan_until_closed]
- [S13] 當某行 `when-changed` 沒寫指紋或指紋過期、而且那篇筆記有沒提交的改動,`lumos drift fix <節點> <行號> --kind changed` 應把指紋改成現值、同一行其他字不變;之後 `drift scan` 不應再列這一行;`--dry-run` 應只印現值不寫檔;被綁的檔讀不出時應不寫並印原因 [scope:8] [test:t_when_changed_fix]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 新寫 `PITFALL:推送前漏跑 [出處:2026-12-21 事故] [根因:掛鉤沒裝] [test:t_x]` | stderr 有「什麼情況適用」「什麼情況不適用」;提交回傳 0 | 派工詞第一件 |
| S1 | 同上加 `[觸發:改名時] [不適用:只改文件]` | stderr 沒有教訓適用範圍提醒 | 派工詞第一件 |
| S2 | 同 S1 加 `[applies:scripts/lumos]` | 有「什麼情況不適用」、沒有「什麼情況適用」 | 本計劃範圍第 1 項 |
| S2 | 同 S1 句子寫在正文;設 lesson_hints=off 再提交那行(另一行新寫 RULE 缺鍵) | 兩次都沒有教訓提醒;第二次有 W4 | 既有 wording 先例的開關與隔離 |
| S2 | lesson-hints 收集時丟例外,同次有一行 W4 | 有 W4、有「教訓適用範圍提醒這次沒跑完」 | [[Systems/筆記內容閘]] 前綴提醒那條 WHY |
| S3 | `PITFALL:預期值過時 [出處:a] [根因:b] [修法:改預期值] [觸發:規格改了] [不適用:只改文件] [test:t_x]` | stderr 有「測試抓到真 bug」 | 派工詞第一件 |
| S3 | 同上但 `[不適用:測試抓到真 bug]` | 沒有「測試抓到真 bug」 | 派工詞第一件 |
| S3 | `WHY:決定改預期值 [出處:a] [因:b]`;`RULE:不准改預期值 [依據:人] [since:2026-12-21] [retire:人裁] [until:2027-01-01]` | 兩行都沒有「測試抓到真 bug」 | 本計劃範圍第 2 項 |
| S3 | `PITFALL:特別是改預期值之前要先確認 [出處:a] [根因:b] [觸發:c] [不適用:只改文件] [test:t_x]`;`PITFALL:禁止在這種情況下改測試 [出處:a] [根因:b] [觸發:c] [不適用:只改文件] [test:t_x]` | 第一行有「測試抓到真 bug」;第二行沒有 | 本計劃〈做法〉1 |
| S4 | feedback 記憶正文「改字要同步改斷言。」,安靜模式 | 輸出含那篇檔名與「不適用:測試抓到真 bug」 | 派工詞第一件 |
| S4 | 同內容 type: project;或正文加「不適用:測試抓到真 bug」;或沒有開頭欄位 | 輸出不含那篇檔名 | 本計劃範圍第 3 項 |
| S4 | 開頭欄位 `type: project`、`description: \|-` 區塊裡有一行 `  type: feedback`,正文「改字要同步改斷言。」 | 輸出不含那篇檔名 | 本計劃〈做法〉3 |
| S5 | 把記憶清掃那份字表的「放寬」改成「放松」 | 守衛測試紅 | 本計劃〈做法〉1 |
| S6 | `[when-changed:src/a.kt::f@0123abcd]`、`[when-changed:f@0123abcd]`、`[when-changed:src/a.kt::@0123abcd]`、`[when-changed:src/a.kt::f@xyz]`、`[when-changed:src/a.kt::f]`、`[when-changed:src/a.kt::f@0123ABCD]`、`[when-changed:src/a.kt::f][when-file:x]` | 第 1、5、6 個沒有錯誤且第 6 個存成小寫;第 2、3、4、7 個各有錯誤 | 本計劃範圍第 5 項 |
| S6 | `RULE:x [依據:人] [since:2026-12-21] [retire:when-changed:src/a.kt::f@0123abcd]` | 錯誤說明含「不認得的條件鍵」 | 本計劃範圍第 5 項 |
| S6 | `REVISIT:[when-changed:src/a.kt::f@0123abcd][when-file:x][by:2027-06-30] y` 解析 | 結果 bad 為真、errs 含「要自己一行」 | 本計劃〈做法〉5 |
| S7 | `def f():\n    return 1` 改 `return 2`;另一支 `def g()` 改;f 與 g 之間的頂格註解改;f 整段放進 `if True:` 底下;`def h(\n    a,\n):\n    return 1` 改最後一行;f 裡 `if x:` 底下的 `y()` 退回同層;`P = """\n頂格\n"""` 改「頂格」;`def q():\n    return """\n頂格\n"""` 整段放進 `if True:` 底下、字串那兩行不動;刪掉 f | 變、不變、不變、不變、變、變、變、不變、成立 | 本計劃範圍第 6 項 |
| S8 | `fun f(): Int { return 1 }` 改 `2`;`fun h() = foo(\n  1\n).also { }` 改 `2`;`fun k() = if (c) { 1 } else { 2 }` 改 `2` 成 `3`;另一支 `fun g()` 改;`data class A(val x: Int)` 接 `class B { val y = 1 }` 改 B | f 變、h 變、k 變;只改 g 時 f、h 不變;只改 B 時 A 不變 | 主人 2026-12-12 裁(C# 同樣適用)與派工詞 |
| S8 | `fun String.shout(): String = this.uppercase()` 改成 `lowercase()`;`class A {\n fun f() = 1\n val x = 2\n init { println() }\n}` 改 x、改 init;`fun h() = foo(1)\n\n@Test\nfun g() {}` 把 `@Test` 改 `@Ignore` | shout 變;f 兩次都不變;h 不變 | 主人 2026-12-12 裁(C# 同樣適用)與派工詞 |
| S9 | `int foo(int x) { return x; }` 改 `x+1`;`void bar() { foo(1); }` 改 `foo(2);`;`boolean b = a > foo(1);` 改 `foo(2)`;`Runnable r = () -> foo(1);` 改;`void baz() { x.foo(1); new Foo(1); }` 改成 `x.foo(2); new Foo(2);`;加 `int foo(String s) { return 0; }` 改成 `return 1;`;foo 本體縮排改;foo 本體 `"a  b"` 改 `"a b"` | 變、不變、不變、不變、不變、變、不變、變 | 派工詞第二件 |
| S9 | `class C { String name() { return "a"; } void k() { String name = name(); } }` 把 k 裡那行改成 `String name = name() + "b";`(看 name);`void m(int a,\n       int b) { return; }` 本體改成 `a = b;` | name 不變;m 變 | 派工詞第二件 |
| S10 | `int Foo() { return 1; }` 改 `2`;`int Bar() => Foo();` 改成 `=> Foo() + 1;`(看 Foo);`int Sum() => xs.Select(x => { return x; }).Sum();` 把 `.Sum()` 改成 `.Count()`(看 Sum);另一個方法改;`record P(int X);` 接 `class Q { int z = 1; }` 改 Q;`x.rb::foo`;Big5 編碼的 .cs | Foo 變;Bar 改時 Foo 不變;Sum 變;只改另一個時不變;只改 Q 時 P 不變;.rb 判不了;Big5 判不了 | 主人 2026-12-12 裁 |
| S10 | `class A {\n#region Helpers\n    public void Foo() { }\n#endregion\n}` 把 Foo 本體改成 `{ Bar(); }`;同一份內容前面加 BOM 再改一次 | 兩次都變 | 主人 2026-12-12 裁 |
| S11 | gate=block,一行 `REVISIT:[when-changed:src/a.py::f@<舊指紋>][by:2027-06-30] 回頭看`,推送改了 f | 輸出含那一行、「只提醒」與 `--kind changed`;回傳 0 | 派工詞第二件「先只提醒不擋」 |
| S11 | 同上但沒寫指紋;另一次被綁的檔換成 Big5 內容 | 都列出、第一次含現在的指紋;都回傳 0 | 派工詞第二件「先只提醒不擋」 |
| S11 | 同次推送另一篇有 `REVISIT:[when-file:src/b.py][by:2027-06-30]`,推送新增 src/b.py | changed 那行只列出;when-file 那行要處理、回傳 1 | 既有條件式回頭條件的擋 |
| S11 | 全 repo 條件行只有一行 `REVISIT:[when-changed:src/a.py::f@<舊指紋>][by:2027-06-30] 回頭看`,推送的起點在筆記讀不出 | 輸出以 changed 列出那一行;回傳 0 | 派工詞第二件「先只提醒不擋」 |
| S12 | 成立的一行;再加 `[closed:2026-12-21 回頭看過說明還成立]` | 第一次列出;第二次不列 | 既有結案規則 |
| S12 | 成立的一行跑 `lumos drift ack <節點> <行號> --kind changed --note 看過` | 回傳 0,之後推送不再列這一行 | 既有表態規則 |
| S13 | 沒寫指紋的一行、那篇筆記沒提交;跑 fix 後跑 scan;再跑一次 `--dry-run`;被綁的檔改成 Big5 再 fix | 補上現值、其他字不變、scan 不列;dry-run 印現值、檔案位元組不變;Big5 那次不寫、印原因 | 本計劃範圍第 8 項 |

## 實務隱患

- 守衛面:推送前的存量漂移檢查預設會擋;新條件鍵的結果如果漏進「要處理」或「判不了」,就變成新的擋。處理:進來就分兩組,含 changed 那組在候選篩選與判定迴圈的輸出一律組成只列出的發現(整段出口照既有,見〈不做〉);條款 S11 用 block 模式驗回傳碼,並驗另一篇的既有條件照擋。
- 守衛面:一行混寫 changed 與別的條件會變成繞過擋的路——處理:文法層就拒收混寫(〈範圍〉5)。
- 流程:`scripts/hooks/claude/memory-sweep.py` 與 `scripts/test_lumos.py` 都在簽章基準線(`governance/anchor-baseline.json`)裡,改之前要 `lumos anchor approve`;無人值守時照授權代簽、備註引主人原話並標待複核。
- 守衛面:記憶清掃是開場鉤子、審過十一輪的唯讀程式;新段落出錯不能拖垮其他段,也不能讓輸出變長到擠掉衝突。處理:新段落照 `cross_check` 的先例兜例外、記 broken、時間到喊不完整;點名最多 10 篇;不做每次都會出聲的全量點名。
- 效能:Python 用語法樹,主程式一版約 7.5 秒,只在綁到它時付;Kotlin/Java/C# 實測 5.4 MB 的檔切一遍 0.1~0.3 秒(r1 邊界席在臨時目錄量)。一支檔一版只解析一次。
- 誤判:大括號語言的宣告判法是形狀比對,見〈誠實界線〉;判不了只列出、不擋。
- 已排除:金流:不碰任何金流程式。
- 已排除:對外送出:不連網、不寄送。
- 已排除:不可逆:只有 drift fix 會寫筆記,只改一行裡的 8 個字、走既有原子寫入,git 退得回來;放寬乾淨檢查只對這一種。
- 相容:撤除條件的鍵表不變;舊版 lumos 讀到 `when-changed` 會判成「不認得的條件鍵」而在提交時擋,讀到 `[不適用:]` 會當成正文的一部分——消費專案要先 `lumos update` 再寫這兩種寫法;範本改了要照既有注入流程同步 CLAUDE.md、AGENTS.md。

## 回退

- 整案還原那一個提交就回到現況:兩件都是只提醒的新增;已經寫進筆記的 `when-changed` 行在舊版會被提交時的檢查當成寫錯,回退時要一併拿掉或改成日期式回頭條件(`grep -r "when-changed:" docs/` 找得到);`[不適用:]` 在舊版只是正文,不用動。記憶與筆記內容都沒有被程式改寫(drift fix 只在作者下指令時改那一行),不用救資料。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 教訓要寫不適用的情況 | 代理把一次性修測試記成通則,真 bug 時改測試比例 3～12% 升到 41～82% | https://arxiv.org/abs/2611.07554 (The Memory Trap;數字照調研報告轉述,原文沒逐字核對) |
| 適用併進 `[觸發:]`/`[applies:]`、不適用另開一個同文法的鍵 | `[applies:]` 已規定只寫路徑或模組;派工詞要求能併就併 | [[Projects/筆記格子寫法與過期檢查_計劃]]〈範圍(G)〉 |
| lesson-hints 自成一套容器與開關 | 前綴提醒那條 WHY:共用容器一邊出錯拖垮另一邊、關一個也關到另一個;wording 提醒是自成一套的先例 | [[Systems/筆記內容閘]] |
| 字表收窄、排除禁止字 | 寬字表在 100 篇回饋記憶命中 19 篇多半是禁止略過的規矩;窄字表 4 篇 | 實測 2026-12-21:兩組字表各對本機 100 篇回饋記憶跑一次、數命中篇數 |
| 不做全量點名 | 100 篇回饋記憶只有 1 篇寫了不適用,全量點名每次開場都出聲 | 實測 2026-12-21:r1 整合席對本機記憶目錄 grep「不適用」 |
| 作者宣告綁定、不自動抓名稱 | 自動抓提到的名稱精度 2/30、召回 3/20;原型當下 20 篇被標 | `governance/eval/stale-ref/report-2026-09-30.md`;實測 2026-12-21:原型腳本對本 repo 101 篇家筆記算一次 |
| 指紋存在綁定裡、不符就點名、明確結案 | Doorstop 的 suspect 連結、clear 與 review 雜湊章 | https://pypi.org/project/doorstop/1.1 |
| 程式片段一變就標文件過時 | Swimm 的 code-coupled docs 與 Review required 狀態 | https://docs.swimm.io/ide-integrations/vs-code/ide-plugins-vscode-keep-docs-up-to-date |
| 掛在條件式回頭條件 | 既有一行寫條件、推送判轉變、scan 列、closed 結案、ack 表態整條路 | [[Systems/存量漂移守衛]] |
| 推送只列出不擋 | 既有「只列出」類在推送閘不擋;派工詞「先只提醒不擋」 | [[Systems/存量漂移守衛]] c2–c5 那條 WHY |
| Python 用語法樹 | 縮排掃描被多行簽名、三引號、頂格註解打穿(r1 三席);既有 when-symbol 已對綁到的檔用語法樹;官方節點帶起訖行號 | https://docs.python.org/3/library/ast.html ;`scripts/lumos` 的 `_drift_py_names`、`_lens_py_defs` |
| 大括號語言用宣告形狀比對、限敘述開頭 | Git 判函式範圍也用宣告形狀的正規式,巢狀時判錯;零依賴家規不能用語法分析器 | https://www.kernel.org/pub/scm/git/git.git/log/userdiff.c |
| 大括號語言改借既有層級判法、只認行首宣告 | r1 自創的敘述邊界規則被擴充函式、比較運算、`#region`、`=` 本體吞屬性連兩輪打穿;Git 與 ctags 都是行首宣告樣式加所在範圍 | https://lore.kernel.org/git/7214a40b-c067-0465-28da-fb303591d876@kdbg.org/t/ ;https://docs.ctags.io/en/latest/output-tags.html ;`scripts/lumos` 的 `_kt_sit_levels` |
| 讀檔上限另開、BOM 去掉、解析錯誤收四類 | 既有 2 MB 上限會讓 7 MB 的主程式判不了;BOM 讓語法樹解析失敗 | 實測 2026-12-21:r2 正確性席與邊界席各在臨時目錄量主程式大小、解析時間與記憶體,並對帶 BOM 的字串跑 ast.parse |
| 禁止詞只收多字詞、看同一小句 | 單字「別」誤中「特別、類別」 | 實測 2026-12-21:r2 正確性席與邊界席各自拿「特別是改預期值」推演 |
| 一行只准一個 when-changed | 既有判定是全部成立才成立,混寫漏報靜默、也能繞過擋 | `scripts/lumos` 的 `_drift_probe_line` |
| 撤除條件用原鍵表 | 撤除條件與回頭條件共用解析,加鍵就會被收下 | `scripts/lumos` 的 `_retire_lines`、`_slot_retire_err` |
| 補指紋放寬乾淨檢查 | 乾淨檢查擋的是整篇重寫蓋掉別人改動;changed 只改 8 個字,主要用途就是剛寫的那行 | `scripts/lumos` 的 `_drift_fix_load` |
| C# 同樣適用 | 主人 2026-12-12 裁,經派工詞轉述 | 使用者 2026-12-12:「選擇點類功能要同樣適用 C#」 |

## 審計修正紀錄

- r1(2026-12-21,4 席):46 條/blocking 19/根因八組——Python 縮排掃描被打穿(改語法樹)、大括號宣告判法吃到呼叫處與下一個宣告(限敘述開頭加上界)、推送分流的出口與發現形狀沒對上(組成 changed 種類的發現、整段出口不改)、補指紋被乾淨檢查擋、W5 共用容器違反既有決定(自成一套)、記憶全量點名會變噪音(拿掉)、`[applies:]` 已規定只寫路徑(不適用另開一個鍵)、文件散落的條件鍵清單與範本同步沒列全(補齊)。卷證在 `governance/review-reports/教訓適用範圍與符號改動回頭/`。
- r1 鏡像核對(2026-12-21,便宜代理只看折入差異):46 條部分 3 條、新引入 9 項,全部再折(Kotlin 換行邊界、空前綴與點號呼叫、運算式本體先後、Python 頂格字串、整段出口照擋寫進〈不做〉、禁止字口徑、清掃基準、模組層解包、S6 綁定拆開)。卷證同目錄 r1-intake.md。
- 不加新機制的最小解為什麼不夠:①`[不適用:]` 新鍵——塞進 `[applies:]` 會違反〈範圍(G)〉,塞進 `[觸發:]` 意思相反;②`note_shape.lesson_hints` 子開關——共用 tag_hints 會違反「關一個也關到另一個」那條既有決定;③發現種類 changed——只列出那一類的元素要有種類,借 probe 會讓提示說「沒有工具改法」;④`_REVISIT_PROBE_KEYS` 第二張鍵表——不分表就得在撤除條件三條路各自擋,r1 已查到其中兩條會漏。
- r2(2026-12-21,4 席,只看修正差異加全貌):37 條/blocking 15/根因六組——大括號宣告判法第二次被打穿(方向:要換,改借既有層級判法)、讀檔口徑與大檔、推送掃描表態接線、記憶清掃字表與欄位、文件散落清單、Python 縮排與命名。卷證同目錄 r2-intake.md。
- 清掃基準:實作完成時填(最終點名條件對本機記憶目錄跑一次的篇數)。
