---
type: project
status: doing
created: 2026-12-03
updated: 2026-12-03
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/guard-kill
  - Systems/規格閘
  - Systems/kotlin規則包
related:
  - "[[Projects/選擇點存活回指條款_計劃]]"
  - "[[Projects/選擇點對應需求路線_計劃]]"
---
# 選擇點存活分得開的輸入_計劃

## 白話

選擇點存活(把改到的一行換成壞法,守的測試仍然全綠)之後分四層:1 規格沒寫、2 正文寫了條款沒收、3 條款寫了測試沒驗到、4 建議等價。第 3 層只說「測試沒驗到」,沒告訴人下一步該補新輸入還是改斷言;第 4 層只要一句理由,而研究顯示 AI 很容易把真缺口說成等價。這份補兩件事,都讓工具跑出客觀事實交給判讀與處置的人:

1. **感染觀測**:對存活的運算子類壞法(比較、算術、邏輯、取反、空值),在那一點同時算原版和壞版的值、記下有沒有到達、兩版有沒有不同,但照原版的值往下走。這次所有可觀測的存活一起套上、編譯一次、經過那些行的測試合起來跑一次,得出每個存活是**沒到達**(測試根本沒跑到這行)、**到達但相同**(跑到了,但沒用到分得開的輸入,要補輸入)還是**觸發了差異**(差異沒傳到斷言或斷言太鬆)。結果印在存活提示、交給判讀代理當事實、附在「建議等價」旁給放行的人看。
2. **類別提示**:每個壞法類別一句「怎麼殺掉它」(比較運算測邊界值、刪陳述要驗副作用……);比較運算的另一邊是整數常數時,直接算出建議的邊界值。

使用者 2026-12-03 原話:「好，我要借這兩個來完善選擇點功能」;世界調研後改成機械觀測形狀,使用者「往下」。

## 為什麼

- 起點是 testland/qa 的 mutant-survival-triage:它用「經過的測試有沒有跑過分得開的輸入」分出「斷言太鬆」與「少一個案例」,但交給 AI 讀原始碼判。
- 世界調研(2026-12-03)顯示這個二分可以機械判,而且不該讓 AI 猜:變異被殺要「跑到、感染(值不同)、傳到斷言」三步;只看「有沒有測試經過」分不開,PIT 存活裡約 53% 根本沒感染、約 47% 感染了沒被抓到(Veritas,2026 預印本);Reneri(2019)對原版與壞版各跑一次比對執行中的值,312 個存活全產得出建議,63% 已有感染。弱變異(Howden 1982)只看感染,成本最低。
- AI 判等價不可靠而且偏向放掉真缺口:允許 AI 宣告等價時,人工抽查被判等價的 122 個裡 98 個其實殺得掉(Straubinger 等 2025);要它先寫推理反而更常宣告等價。所以第 4 層不加「寫推理」這種無法驗證的文字,改附觀測事實給人。
- 有效的是「實跑、看殺不殺得掉、再試」這個迴圈(Meta ACH、MuTAP、MUTGEN、Straubinger 2025 一致);Lumos 第 2、3 層「補到壞法被殺掉才算處置完」已經是這個迴圈,這份不改它。

## 用詞

- **感染**:在壞法那一點,原版和壞版的運算式算出不同的值,或壞版丟出例外而原版沒有。
- **感染觀測**(不叫「探針」:合批編譯檢查已經把「舊無效候選拿來試編」叫探針,`_KillPrep.probes`、`_CHOICE_PROBE_SOLO_MAX`,同名會混):常數與欄位一律用 `_CHOICE_INFECT_*`、`infect` 前綴。
- **可觀測的存活**:同時符合 ①這次的存活壞法類別是 ROR、AOR、LCR、UOI、NUL;②被換掉的運算式的每個運算元都符合 `_CHOICE_ATOMIC_RE`(實為 `[\w.?!]+`:識別字、屬性鏈、整數字面值,含 `?.`、`!!`;不含呼叫括號、字串與字元字面值、負號字面值);③它的覆蓋分類是條款經過、或覆蓋關閉時改用這組全部守的測試(覆蓋判沒有測試經過的不觀測,記 `unobserved`、原因「沒有測試經過」);④它所在的平台組做合批編譯檢查(`_choice_kill_compile_plats`)而且能合併(`_choice_merge_shape` 不是 None、沒有帶 `--no-merge`)。SBR、API 類不觀測(前者沒有兩個值可比,後者兩種呼叫都執行可能有副作用)。
- **觀測式**:把原運算式 `E` 換成 `kotlin.run { val __lo = (E原版); val __lm = try { (E壞版) } catch (__e: Throwable) { __LUMOS_THREW }; java.io.File("<觀測檔>").appendText(if (__lm == __LUMOS_THREW \|\| __lo != __lm) "D <鍵>\n" else "R <鍵>\n"); __lo }`,其中 `__LUMOS_THREW` 是同一段裡的 `Any()` 哨兵(寫成 `val __LUMOS_THREW = Any()` 放在 `run` 的第一行);`R` 是到達、`D` 是不同(含壞版丟例外)。照原版的值往下走;壞版的例外被接住,不讓原版那條路多出例外。`<觀測檔>` 是 guard-kill 這一組的 `scratch` 資料夾(隔離樹的上層暫存夾,`_isolated_worktree` 結束時整個刪)裡的 `lumos-infect.txt`,絕對路徑寫進 Kotlin 字串前照 Kotlin 字串字面值跳脫 `\`、`"`、`$`。`<鍵>` 是存活的 `file`、`fp` 用 `\t` 串起、再把 `\` 與 `"` 照字面值跳脫。每次到達都追加一行,讀側去重;不用靜態旗標(Kotlin 沒有函式內靜態變數,要另宣告頂層變數會多改檔)。
- **觀測結果**:讀觀測檔得每個鍵 → `infected`(有 `D` 行)、`same`(有 `R` 行、沒有 `D` 行)、`unreached`(沒有任何行)、`unobserved`(沒觀測或觀測不了,附原因)。`unreached` 只在觀測那一次跑乾淨時才給;觀測檔不存在、或那次跑不乾淨,全部 `unobserved`。
- **觀測時點**:新增準備物件的收尾鉤子 `prep.after(mctx)`,在 `cmd_guard_kill` 每個平台組的配方迴圈之後、`with _isolated_worktree(...)` 之內呼叫(跟 `prep.run(mctx)` 對稱);這一組在迴圈裡收到 `_KillHalt`、總時限到、或還原失敗而提早結束(樹髒),或 `mctx.mstate["unsure"]` 非空,就不觀測、這組的可觀測存活全記 `unobserved`(原因照實寫)。存活要在鉤子呼叫前已判定:鉤子只收這一組已交出 `survived` 列的壞法。
- **觀測的兩個常數**:`_CHOICE_INFECT_BUDGET_K = 3`(剩下總時限至少要有觀測測試單支基準耗時總和的 3 倍才做:一次編譯加一次合併呼叫,合併呼叫的逾時上限本身是耗時總和的 2 倍);`_CHOICE_INFECT_FILE_MAX = 8 * 1048576`(觀測檔讀取上限,同合併結果檔的 `_CHOICE_MERGE_FILE_MAX`)。
- **觀測測試**:這次要觀測的存活,經過的條款綁定測試的聯集(依覆蓋選測試留下的清單 `p["order"]` 與覆蓋通過的那幾支 `p["cov"][plat]["pass"]` 的交集;覆蓋關閉時用這組全部守的測試)。
- **類別提示**:`configs/ast-grep/kotlin-android/check.py` 的 `CHOICE_KILL_HINTS`,跟 `CHOICE_TIERS` 同一種寫法(鍵與 `CHOICE_CATEGORIES` 一一對上、值非空,`choice_tables` 自檢;對不上時跟 `CHOICE_TIERS` 對不上一樣,整張選擇點表判壞、choice-points 與 choice-kill 照既有慣例擋下),`choice_tables` 輸出多一個 `hints`。

| 類別 | 提示(初版文字,實作照這個) |
|---|---|
| ROR | 用比較的邊界值本身當輸入(門檻 100 就測 100),不只測兩側 |
| AOR | 別只用 0 或 1 這種單位元素,挑運算前後結果不同的數 |
| LCR | 讓兩個條件一真一假,兩種組合各測一次 |
| UOI | 條件為真、為假各測一次,斷言結果不同 |
| SBR | 斷言這一句造成的副作用(寫入、呼叫了誰、狀態改變),不只斷言回傳值 |
| NUL | 用 null 或空值當輸入,斷言預期的預設值或錯誤 |
| API | 照型錄那一列「為什麼行為不同」寫的情境,造出兩種寫法結果不同的那個情境 |

- **建議邊界值**:ROR 類壞法、原運算式的一邊是十進位整數字面值 `N` 時,提示後面接「建議輸入:讓另一邊等於 N」(另一邊是單一識別字 `A` 時寫成「建議輸入:A = N」)。
- **壞法的節點資訊**:`_choice_pick_iter` 交出的壞法 dict 新增 `node_s`、`node_e`(被換掉的那個運算式在檔案裡的起訖位元組)與 `node_old`(原運算式文字);觀測式與建議邊界值都從這三欄取,不重掃。

## 範圍

1. 類別提示:`check.py` 加 `CHOICE_KILL_HINTS` 與自檢、`choice_tables` 輸出 `hints`;`scripts/lumos` 讀進來(同讀 `tiers` 那條路);`_choice_why_line` 改收 `(why, category, mutant)`,三個呼叫端(推送前存活提示、choice-points、choice-kill 交出存活)跟著改,在「為什麼行為不同」那一行底下多印「怎麼殺掉它:…」,ROR 帶整數常數時接建議邊界值;判讀材料每個存活多一行同樣的提示。[[Systems/guard-kill]] [[Systems/kotlin規則包]]
2. 感染觀測:`_choice_pick_iter` 的壞法多帶節點資訊;準備物件加收尾鉤子 `prep.after`(〈用詞〉觀測時點);鉤子對這組可觀測的存活一起套上觀測式(沿用 `_choice_compile_apply` 的套法與它對重疊、帶 `also` 的處理:重疊的那幾個這次不觀測、記原因),用 `_choice_compile_cmd` 編一次;編不過就照合批編譯檢查的做法用 `_choice_compile_suspects` 依錯誤行找出那幾個觀測式、拿掉重編一次,還編不過就整組 `unobserved`(原因:觀測式編不過);再用 `_choice_merge_cmd` 對觀測測試跑一次合併呼叫(逾時上限 `_choice_merge_base_cap(觀測測試的單支基準耗時總和, …)`;觀測測試裡有沒量過單支基準的,整組 `unobserved`、原因「基準不齊」),`_choice_merge_classify` 判 pass 才讀觀測檔,其餘整組 `unobserved`;跑完照既有還原把觀測式拿掉。剩下總時限不夠「觀測測試單支基準耗時總和 × `_CHOICE_INFECT_BUDGET_K`」就不做、整組 `unobserved`(時間不夠)。每個可觀測或被排除的存活記一筆治理帳 `infect` 事件:`file`、`fp`、`new_sha`、`tests_sha`(同存活那一筆)、`infect`(結果)、`infect_why`(原因,沒有就空字串)、`infect_tests`(觀測測試名清單,最多 20 個);欄位登記進 `_GOV_FIELD_TYPES` 與 gov 統計欄位白名單。`--no-infect` 關、`LUMOS_SKIP_CHOICE_INFECT=1` 全域關;run 事件記 `infect`(`on`|`off`)與 `infect_secs`。[[Systems/guard-kill]]
3. 觀測結果的顯示:推送前與 `choice-points` 的存活提示,依那個存活最新一筆 `infect` 事件(`new_sha` 與 `tests_sha` 都對上才用;對不上不印)多印一行——`same`「觀測:測試跑到了這一行,但沒有一次讓原版和壞版算出不同的值,要補一個用得到分得開輸入的案例」、`infected`「觀測:已讓兩版算出不同的值(或壞版丟例外),差異沒傳到斷言或斷言沒驗到」、`unreached`「觀測:這次跑的測試沒有一支跑到這一行」、`unobserved` 印原因;判讀材料每個存活附同一行當事實;第 4 層「建議等價」顯示時附觀測結果(`infected` 另加「觀測到兩版的值不同,放行前確認差異真的看不到」)。[[Systems/guard-kill]] [[Systems/規格閘]]
4. 文件 [noclause:只改系統筆記與手冊措辭]:Systems/guard-kill、Systems/規格閘、Systems/kotlin規則包 補 WHY;選擇點存活回指那份計劃〈白話〉第 3、4 點補一句指過來。

## 不做

- 不讓 AI 讀測試原始碼判「有沒有跑過分得開的輸入」(上一版的設計):機械觀測判得出來,AI 判沒有準確度證據。
- 不要求判讀寫「分得開的輸入」或「為什麼等價」的文字欄位:無法驗證,研究顯示寫推理不提高殺掉率、反而讓等價宣告變多。
- 不分「感染了但沒傳播」與「傳播了但斷言沒看到」:要比對測試看得到的輸出(Reneri、Veritas 的做法,要記錄執行軌跡),成本與複雜度高一截,先看兩分夠不夠用。
- 不改四層、不改擋不擋的判定與回報上限、不自動判等價、不自動改寫或產生測試。
- SBR、API 類與運算元有呼叫的存活不觀測。
- 不把觀測用在被殺掉的壞法、也不用在選壞法或判殺掉。
- 不在不做合批編譯檢查、不能合併的平台組觀測:沒有既有的編譯與合併路可沿用,這些組記 `unobserved`。

## 舊否決比對

2026-12-03 讀 `lumos rejections` 裡跟選擇點、判讀、等價、存活、合併有關的條目:

- [[Projects/選擇點存活回指條款_計劃]] 否決「完整 mutant schemata(要把壞法改成執行期開關,改動套壞法的方式)」:那是拿來判殺掉與換候選的替代套壞法方式。感染觀測不改套壞法、不判殺掉,只在壞法跑完後對存活多做一次觀察,照原版的值走、壞版的例外被接住;兩者目的不同,不算翻案。
- 同篇否決「判讀說等價就直接排除」:照守,第 4 層仍只記建議、要人放行;觀測只是多給放行的人一項事實。
- 同篇否決「由跑 choice-kill 的同一個會談自己判;推送閘裡直接呼叫模型」:照守,觀測是程式,不呼叫模型。
- [[Projects/選擇點變異加速_計劃]] 等否決「合併也判殺掉」:觀測的合併呼叫只觀察感染、不判殺掉。
- [[Projects/選擇點覆蓋快取看內容_計劃]] 否決「開跑前的單支基準先合併跑」:無關,觀測在壞法之後、只讀已量好的單支基準。

## 實務隱患

- 觀測式改壞編譯:Kotlin 的 `const val`、註記參數只收常數,不准放 `kotlin.run {}`;運算式依賴預期型別時包進 `run {}` 可能改推論;`__lo != __lm` 兩版型別不同時編不過;Kotlin 多平台專案的共用程式沒有 `java.io.File`。這些都靠「依錯誤行拿掉、重編一次」處理,拿掉的記 `unobserved`(觀測式編不過)。
- 壞版多算一次:AOR 的 `/`、`%` 遇 0,LCR 拿掉短路守衛後遇 `!!`、`?.` 會丟例外;觀測式把壞版包在 try 裡、例外算感染,原版那條路不多出例外。屬性取值(getter)有副作用的,觀測會多呼叫一次,這是天花板。
- 觀測那一次仍出現失敗或逾時:整組 `unobserved`(觀測那一次跑不乾淨),不猜。
- 寫觀測檔:Robolectric 與一般 JVM 單元測試可寫本機檔;寫不進去時觀測檔不存在,整組 `unobserved`,不會被當成 `unreached`。
- 一個存活被呼叫很多次時觀測檔變大:每次到達追加一行,讀檔大小上限 `_CHOICE_INFECT_FILE_MAX`(超過整組 `unobserved`),讀側去重。
- 時間:2026-12-03 實驗專案批 4b 重跑,量基準加合併基準共 59 秒、整次 4574 秒;觀測多一次編譯加一次合併呼叫,估一到兩分鐘(S6 釘上限)。
- 舊觀測顯示:補了測試之後 `tests_sha` 變了,舊的 `infect` 事件對不上就不印,要重跑 choice-kill 才有新觀測。
- 守衛面:這份改選擇點存活的提示與判讀材料、在 choice-kill 多一段執行(連到 Systems/guard-kill),走完整設計審
- 已排除:金流:不碰付款與點數
- 已排除:對外送出:只讀本機檔案與 git、只在隔離樹裡跑測試
- 已排除:不可逆:觀測式只在隔離樹裡套、跑完還原;治理帳只追加

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 存活分「沒感染」與「感染了沒被抓到」,機械判 | 變異被殺要跑到、感染、傳播三步;PIT 存活約 53% 沒觸發、約 47% 觸發了沒被抓到(預印本) | Rahman 等,Covered Is Not Checked,https://arxiv.org/html/2610.33708 |
| 對原版與壞版比對執行中的值、給改法建議 | Reneri:312 個存活全產得出建議,63% 已有感染 | Vera-Pérez 等 2019,https://arxiv.org/abs/1909.04770 |
| 只看感染的觀測成本低、效果接近完整變異 | 弱變異 | Howden 1982;Offutt & Lee,How strong is weak mutation?,https://www.semanticscholar.org/paper/How-strong-is-weak-mutation-Offutt-Lee/4ff848929ff6483e396d6d6febf346cf0195e004 |
| 第 4 層不加推理文字、改附觀測事實 | AI 宣告等價時抽查 122 個有 98 個殺得掉;寫推理更常宣告等價 | Straubinger 等 2025,https://arxiv.org/html/2503.08182 |
| AI 判等價準確度有限、有資料洩漏 | 只下提示 F1 約 56–60%;換新資料全部變差 | Tian 等 ISSTA 2024,https://dl.acm.org/doi/10.1145/3650212.3680395 ;Tandon 等 ISSTA 2026 |
| 實跑回饋迴圈才是有效關鍵 | ACH、MUTGEN 一致 | https://arxiv.org/html/2501.12862 ;https://arxiv.org/html/2506.02954 |
| 類別提示、刪陳述要驗副作用 | mutant-survival-triage Step 3;MUTGEN 刪 void 呼叫最難殺 | https://tessl.io/registry/testland/mutant-survival-triage/1.2.15 ;https://arxiv.org/html/2506.02954 |
| 比較運算的建議邊界值 | 每種變異的必要條件(`a<b` 改 `a<=b` 需要 `a==b`) | DeMillo & Offutt,Constraint-Based Automatic Test Data Generation,IEEE TSE 1991,https://www.semanticscholar.org/paper/Constraint-Based-Automatic-Test-Data-Generation-DeMillo-Offutt/6f0e55618d1f4eefb0faddd7288e404dc5e8eb55 |

PRIOR-ART:弱變異(Howden 1982)與感染、傳播分析(Reneri 2019、Veritas 2026)是同一條路;Lumos 的壞法本來就自己套、自己編、自己跑,觀測接在既有合批編譯、依錯誤行找嫌疑與合併呼叫上,不另寫執行器 [出處:2026-12-03 世界調研] [因:二分可機械判,AI 讀碼判沒有準確度證據] [不選:AI 讀測試原始碼判二分(上一版);Reneri 式完整傳播分析(要記執行軌跡,先看兩分夠不夠)]
RETIRE-IF:上線後累計 60 個可觀測的存活,`unobserved` 超過三成(觀測在真實專案套不上、編不過或跑不乾淨),或人處置時 `same` 的存活照「補輸入」做之後仍殺不掉的超過一半——觀測退回只當選用旗標、預設關;類別提示另看:處置時照提示寫的測試仍殺不掉的超過一半,改寫那一類的提示。

## 驗收條款

- [S1] 當 `check.py` 的 `CHOICE_KILL_HINTS` 少一個類別、多一個類別或值是空字串,`choice_tables` 應把整張表判壞並報原因;齊全時輸出 `hints` 七類 [test:t_choice_kill_hints_table] [scope:1]
- [S2] 當存活屬於 ROR 類,存活提示應在「為什麼行為不同」那行底下多印「怎麼殺掉它:用比較的邊界值本身當輸入…」;原運算式是 `total > 100` 時接「建議輸入:total = 100」;`total > limit` 不接建議值 [test:t_choice_kill_hint_line] [scope:1]
- [S3] 當存活是 ROR 類、運算元都符合 `_CHOICE_ATOMIC_RE`、覆蓋分類是條款經過、平台組做合批編譯檢查且能合併,應判可觀測;運算元含呼叫(`f() > 1`)、類別是 SBR 或 API、覆蓋判沒有測試經過、平台組不做編譯檢查時應判不可觀測、記 `unobserved` 並附原因 [test:t_choice_infect_eligible] [scope:2]
- [S4] 當觀測檔裡某鍵有 `D` 行、另一鍵只有 `R` 行、第三鍵沒有任何行,觀測結果應分別是 `infected`、`same`、`unreached`;觀測檔不存在或觀測那一次跑不乾淨時應全部是 `unobserved` [test:t_choice_infect_classify] [scope:2]
- [S5] 當一批觀測式裡有一個編不過、編譯錯誤行落在它那一行,應只把那一個記 `unobserved`(觀測式編不過)、拿掉後重編一次、其餘照跑;重編仍編不過時應整組 `unobserved` [test:t_choice_infect_compile_drop] [scope:2]
- [S6] 當實驗專案批 4b 重跑,觀測那一段(編譯加合併呼叫)的耗時 `infect_secs` 應不超過 300 秒 [manual:實驗專案批 4b 重跑,讀 run 事件的 infect_secs] [scope:2]
- [S7] 當觀測結果是 `same`、`infected`、`unreached`、`unobserved`,存活提示與判讀材料應各多印對應那一句;第 4 層建議等價且觀測 `infected` 時應另加「放行前確認差異真的看不到」;`infect` 事件的 `tests_sha` 與存活那一筆對不上時應不印 [test:t_choice_infect_hint_lines] [scope:3]
- [S8] 當帶 `--no-infect` 或設 `LUMOS_SKIP_CHOICE_INFECT=1`,choice-kill 應不套觀測式、run 事件應記 `infect off`,存活提示應不印觀測那一行 [test:t_choice_infect_off] [scope:2]
- [S9] 當這一組在配方迴圈裡收到中斷、總時限到、還原失敗,或 `mstate["unsure"]` 非空,收尾鉤子應不觀測、這組可觀測的存活應全記 `unobserved` 並寫明原因 [test:t_choice_infect_dirty_tree] [scope:2]
- [S10] 當壞版運算式在觀測時丟例外(`a / b` 換成 `a % b`、`b = 0`),觀測式應接住例外、記 `D`,原版那條路照常往下走 [test:t_choice_infect_threw] [scope:2]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | `CHOICE_KILL_HINTS` 少 NUL | 整張表判壞,原因含 NUL | 〈用詞〉類別提示 |
| S1 | 多一個 XYZ 類 | 整張表判壞,原因含 XYZ | 〈用詞〉類別提示 |
| S1 | ROR 的值是空字串 | 整張表判壞 | 〈用詞〉類別提示 |
| S1 | 七類齊全 | `hints` 有七個鍵 | 〈用詞〉類別提示 |
| S2 | ROR 存活、原運算式 `total > 100` | 印提示與「建議輸入:total = 100」 | 〈用詞〉建議邊界值 |
| S2 | ROR 存活、原運算式 `total > limit` | 印提示、不印建議輸入 | 〈用詞〉建議邊界值 |
| S2 | AOR 存活 | 印「別只用 0 或 1 這種單位元素…」 | 〈用詞〉類別提示表 |
| S3 | ROR、`total > 100`、條款經過、可合併平台 | 可觀測 | 〈用詞〉可觀測的存活 |
| S3 | ROR、`f() > 1` | 不可觀測,`unobserved`,原因含運算元有呼叫 | 〈用詞〉可觀測的存活 |
| S3 | SBR 存活 | 不可觀測,`unobserved` | 〈用詞〉可觀測的存活 |
| S3 | API 存活 | 不可觀測,`unobserved` | 〈用詞〉可觀測的存活 |
| S3 | 覆蓋判沒有測試經過 | `unobserved`,原因「沒有測試經過」 | 〈用詞〉可觀測的存活 |
| S3 | 平台組不做合批編譯檢查 | `unobserved` | 〈不做〉不在不做編譯檢查的平台觀測 |
| S4 | 觀測檔:鍵甲有 `D` 行 | 甲 `infected` | 〈用詞〉觀測結果 |
| S4 | 觀測檔:鍵乙只有 `R` 行 | 乙 `same` | 〈用詞〉觀測結果 |
| S4 | 觀測檔:鍵丙沒有任何行 | 丙 `unreached` | 〈用詞〉觀測結果 |
| S4 | 觀測檔不存在 | 全部 `unobserved` | 〈實務隱患〉寫觀測檔 |
| S4 | 觀測那一次有失敗 | 全部 `unobserved` | 〈實務隱患〉觀測那一次仍出現失敗 |
| S5 | 三個觀測式、錯誤行落在其一 | 那一個 `unobserved`(觀測式編不過),重編後其餘照跑 | 〈範圍〉2:感染觀測編不過的處理 |
| S5 | 拿掉後重編仍編不過 | 整組 `unobserved` | 〈範圍〉2:感染觀測編不過的處理 |
| S6 | 實驗專案批 4b 重跑 | `infect_secs` ≤ 300 | 〈實務隱患〉時間 |
| S7 | `same` | 印「測試跑到了這一行,但沒有一次讓原版和壞版算出不同的值,要補…」 | 〈範圍〉3:觀測結果的顯示 |
| S7 | `infected` | 印「已讓兩版算出不同的值(或壞版丟例外),差異沒傳到斷言或斷言沒驗到」 | 〈範圍〉3:觀測結果的顯示 |
| S7 | `unreached` | 印「這次跑的測試沒有一支跑到這一行」 | 〈範圍〉3:觀測結果的顯示 |
| S7 | 第 4 層建議等價、觀測 `infected` | 另印「放行前確認差異真的看不到」 | 〈範圍〉3:觀測結果的顯示 |
| S7 | `infect` 事件 `tests_sha` 跟存活那筆不同 | 不印觀測行 | 〈實務隱患〉舊觀測顯示 |
| S8 | `--no-infect` | 不套觀測式、run 記 `infect off`、不印觀測行 | 〈範圍〉2:感染觀測開關 |
| S9 | 配方迴圈收到中斷 | 這組可觀測存活全 `unobserved`,原因寫中斷 | 〈用詞〉觀測時點 |
| S9 | `mstate["unsure"]` 非空 | 全 `unobserved`,原因寫樹髒 | 〈用詞〉觀測時點 |
| S10 | `a / b` 換成 `a % b`、測試給 `b = 0` | 記 `D`,原版照常往下走 | 〈用詞〉觀測式 |

## 回退

還原這次提交:類別提示表、收尾鉤子與觀測那一段、觀測結果的顯示、`infect` 事件與欄位登記一起拿掉;治理帳裡已寫的 `infect` 事件留著,讀側 `_choice_ledger_index` 只收 `choice-kill` 種類、其他種類略過。

## 天花板

1. 觀測只判到達與感染,不判傳播:`infected` 的存活可能是差異在半路被吃掉,也可能是斷言太鬆,兩者要人看。
2. `same` 只代表「這次跑的那幾支測試」到達了卻沒觸發差異,不代表任何輸入都觸發不了;它是「要補輸入」的強訊號,不是等價的證明。
3. SBR、API 類、運算元有呼叫的存活,以及不做編譯檢查或不能合併的平台組,沒有觀測,照舊靠判讀與處置迴圈。
4. 屬性取值有副作用時,觀測多呼叫一次;測試結果仍被判為跑乾淨時看不出來。
5. 等價仍然是人裁;觀測只多給一項事實。

REVISIT:2027-03-15 跟選擇點存活回指那份同一天:讀 `infect` 事件四種結果的比例、`unobserved` 的原因分佈、`same` 照「補輸入」處置後的殺掉率,照 RETIRE-IF 判
