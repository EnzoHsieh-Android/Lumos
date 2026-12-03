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

1. **感染觀測**:choice-kill 判完全部壞法之後,對存活的運算子類壞法(比較、算術、邏輯、取反、空值合併),另開一棵隔離樹,在那一點同時算原版和壞版的值、記下有沒有求值到、兩版有沒有不同,但照原版的值往下走。每個存活只用它自己的守衛測試觀測,得出**沒求值到**(測試沒跑到這個運算式)、**求值到但相同**(可能缺分得開的輸入,也可能真等價)還是**觸發了差異**(差異沒傳到斷言或斷言太鬆)。結果印在存活清單、交給判讀代理當事實、附在「建議等價」旁給放行的人看。
2. **類別提示**:每個壞法類別一句「怎麼殺掉它」(比較運算測邊界值、刪陳述要驗副作用……);比較運算的另一邊是整數常數時,依原運算子與這次的壞運算子算出一個分得開的建議值。

使用者 2026-12-03 原話:「好，我要借這兩個來完善選擇點功能」;世界調研後改成機械觀測形狀,使用者「往下」。

## 為什麼

- 起點是 testland/qa 的 mutant-survival-triage:它用「經過的測試有沒有跑過分得開的輸入」分出「斷言太鬆」與「少一個案例」,但交給 AI 讀原始碼判。
- 世界調研(2026-12-03)顯示這個二分可以機械判,而且不該讓 AI 猜:變異被殺要「跑到、感染(值不同)、傳到斷言」三步;只看「有沒有測試經過」分不開,PIT 存活裡約 53% 根本沒觸發、約 47% 觸發了沒被抓到(Veritas,2026 預印本;它的「觸發」是分支結果層級,跟這裡的「感染」相近不相同);Reneri(2019)對原版與壞版比對執行中的值,對 312 個沒被抓到的**極端變異**(整個方法體換掉,不是運算子壞法)全產得出建議,63% 已有感染。弱變異(Howden 1982)只看感染,成本最低。
- AI 判等價不可靠而且偏向放掉真缺口:允許 AI 宣告等價時,人工抽查被判等價的 122 個裡 98 個其實殺得掉(Straubinger 等 2025)。所以第 4 層不加「寫推理」這種無法驗證的文字,改附觀測事實給人。
- 有效的是「實跑、看殺不殺得掉、再試」這個迴圈(Meta ACH、MuTAP、MUTGEN、Straubinger 2025 一致);Lumos 第 2、3 層「補到壞法被殺掉才算處置完」已經是這個迴圈,這份不改它。

## 用詞

- **感染**:在壞法那一點,原版和壞版的運算式算出不同的值,或其中恰好一版丟出例外。兩版都丟例外不算。
- **感染觀測**(不叫「探針」:合批編譯檢查已經把「舊無效候選拿來試編」叫探針,`_KillPrep.probes`、`_CHOICE_PROBE_SOLO_MAX`,同名會混):常數與欄位一律用 `_CHOICE_INFECT_*`、`infect` 前綴。
- **觀測時點**:`cmd_choice_kill` 在 `_ChoiceKillRun.run()` 回來之後、寫 run 事件之前,呼叫新方法 `_ChoiceKillRun.infect()`。這時全部平台組都跑完、全部壞法都判完。`finish` 與依覆蓋判的那條路判完時把判定存進 `p["verdict"]`;觀測只收 `p["done"]` 為真、`p["verdict"]` 是 `survived` 的行。這次被中斷(`self.interrupted`)、只量覆蓋(`--reach-only`)時不觀測、不寫任何 `infect` 事件(跟 choice-kill 對沒判完的壞法「不記」同一個慣例);總時限到(`self.halted`)時,已判成存活的那幾行照樣算時窗:剩下的秒數不到 60 秒,全記 `unobserved`(時間不夠)。可觀測的存活一個都沒有時直接略過,不呼叫 guard kill、不編譯,只寫不可觀測那幾行的事件。
- **觀測怎麼跑**:`infect()` 把可觀測的存活組成「每個存活每支觀測測試一條」的臨時配方,再呼叫一次 `cmd_guard_kill(..., recipes_override=配方, prep=_InfectPrep(...), prep_only=True)`,包在同一套 `_situation_rule_signals` 裡。每次合併呼叫前 `_InfectPrep` 先建一個空的觀測檔,呼叫結束當場在同一個 `run(mctx)` 裡讀完、交 `on_result`,趕在 `with` 結束刪掉暫存資料夾之前。這樣沿用 guard kill 每個平台組既有的取指令、建隔離樹(`_isolated_worktree`)、算執行目錄與收尾;`prep_only` 這條路在 `prep.run(mctx)` 之後就 `continue`,不跑任何配方(`--reach-only` 已在用)。`_InfectPrep` 照 `_KillPrep` 的慣例由建構子注入資料與回呼:`req`({平台: [觀測項…]})、`on_result(定位, 平台, 結果, 原因, 測試名)`;它不碰治理帳,帳由 `_ChoiceKillRun` 寫。觀測用的編譯不計入 `_CHOICE_COMPILE_BUDGET_K`(那份管配方迴圈前的合批編譯檢查),只受下面的觀測時窗管。
- **觀測時窗**:`_CHOICE_INFECT_MAX_SECS = 600`(觀測那一段的硬上限)、`_CHOICE_INFECT_MIN_SECS = 60`。時窗 = min(這次 `--max-seconds` 剩下的秒數, 600);時窗不到 60 秒就不觀測、可觀測的存活全記 `unobserved`(時間不夠)。每次編譯與合併呼叫的逾時上限取時窗剩下的秒數;時窗用完,還沒輪到的記 `unobserved`(時間不夠)。不為觀測預留時間:預設總時限 1800 秒下,壞法多的專案常常整次跑不完、觀測拿不到時間,要觀測得調大 `--max-seconds` 或分批跑。
- **可觀測的存活**:同時符合 ①類別是 ROR、AOR、LCR、UOI、NUL;②那一列的錨點是「運算子」,或類別是 UOI 而錨點是「運算元起始」(C-17)——NUL 因此只剩 C-32(C-33 的錨點是安全呼叫符,節點 `?.名稱` 不是運算式);不符合的記「不在可觀測的錨點」;③壞法的每個編輯都落在節點範圍內或兩端邊界上(落在節點外的,例如插在節點前的 `!!`,記「節點不是運算式」);④運算元取自規則的後設變數 `$A`、`$B` 的原文(沒有後設變數的列,例如 C-17,取節點本身),每個運算元都不含 `(`、`"`、`'`,且 `_choice_atomic` 為真(含屬性鏈、`?.`、`!!`,不含呼叫、字串與字元字面值、負號字面值、`..` 區間);不符合的記「運算元不是單純的名字或數字」;⑤ C-32 的右邊是 `return`、`break`、`continue` 的不收(原版會非局部離開,觀測式寫不到差異);⑥覆蓋分類不是「沒有測試經過」;⑦所在平台組 `_choice_compile_cmd` 與 `_choice_merge_shape` 都推得出來(跟 `--no-merge` 無關:觀測只用合併指令的形狀,不用合併快篩)。不符合的記 `unobserved`,原因寫是哪一條;SBR、API 類記「這類壞法不觀測」。
- **壞法的節點資訊**:`_choice_pick_iter` 交出的壞法 dict 新增 `node_s`、`node_e`(節點在身分 `old` 那段文字裡的起訖**字元**位移,由位元組位移減去 `old` 起點的位元組、解碼後取長度換算;檔案有中文時用位元組切字串會切錯)、`node_old`(原運算式文字)、`node_new`(只套落在節點範圍內與兩端邊界上的編輯得到的壞版文字,包括 UOI 插在開頭的 `!` 與外層包的括號)、`operands`(④取的運算元原文清單)、`anchor`(錨點)。觀測讀 `plan_of[定位]["x"]["mutant"]`,不讀配方列;`on_swap` 換候選時本來就把整個壞法 dict 換成新候選的,新 dict 帶齊這幾欄。
- **觀測式**:把身分 `old` 裡 `[node_s, node_e)` 那段換成下面這段,再交 `_choice_compile_apply` 套(它照 `old` 對位置,不用位移):
  `kotlin.run { val __lumosT = Any(); val __lumosF = java.io.File(<路徑>); fun __lumosW(k: String) { if (java.lang.System.getProperties().putIfAbsent("lumos.infect." + k, "1") == null) __lumosF.appendText(k + "\n") }; __lumosW("R <編號>"); val __lumosM: Any? = try { (node_new) } catch (__lumosE: Throwable) { __lumosT }; val __lumosO = try { (node_old) } catch (__lumosE: Throwable) { if (__lumosM !== __lumosT) __lumosW("D <編號>"); throw __lumosE }; if (__lumosM === __lumosT) __lumosW("D <編號>") else if (__lumosO != __lumosM) __lumosW("D <編號>"); __lumosO }`
  - 先記到達(`R`)、再算壞版、最後算原版:原版自己丟例外時已經記了到達,例外原樣丟回去;只有一版丟例外算不同(`D`)。照原版的值往下走。
  - 每個鍵在同一個 JVM 裡只寫第一次(`System.getProperties().putIfAbsent` 是執行緒安全的全域表,不用另宣告頂層變數);熱迴圈裡只多一次查表,觀測檔最多「鍵數 × 2 × JVM 數」行。
  - 比較用 Kotlin 的 `!=`(呼叫 `equals`;裝箱後 NaN 等於 NaN、`0.0` 不等於 `-0.0`)。
  - `<編號>` 是這次觀測給每個存活的流水號(`i0`、`i1`…),對照表留在 Python 這邊;檔名、行指紋不寫進 Kotlin 原始碼,不用跳脫。
  - `<路徑>` 是這棵隔離樹上層暫存資料夾(`mctx.scratch`,收尾整個刪)裡的 `lumos-infect.txt`,寫成 Kotlin 字串字面值:照架構範本填 `SCOPE_LIST` 那處的寫法,JSON 編碼後把 `$` 跳脫成 `\$`(抽成一支共用函式,兩處都用它)。
- **觀測測試**:每個存活自己的守衛測試——依覆蓋選測試留下的清單 `p["order"]` 與覆蓋通過的那幾支 `p["cov"][平台]["pass"]` 的交集;覆蓋關閉時用 `p["order"]` 全部。
- **歸因**:同一個平台組裡,觀測測試集合完全相同的存活併成一批,一批跑一次合併呼叫,讀觀測檔時只算這一批存活的編號;每次呼叫前刪掉觀測檔。一個存活的結果只來自它自己的守衛測試。每個平台組最多 `_CHOICE_INFECT_CALLS_MAX = 6` 次合併呼叫,依批裡的存活數由多到少排,排不進的記 `unobserved`(呼叫次數上限)。
- **觀測結果**:每個存活在每個平台組得 `infected`(有 `D` 行)、`same`(有 `R` 行、沒有 `D` 行)、`unreached`(那次呼叫跑乾淨、觀測檔在,但沒有它的行)或 `unobserved`(附原因)。合併呼叫要 `_choice_merge_classify` 判 pass 才讀觀測檔,其他一律這一批 `unobserved`(觀測那一次跑不乾淨);呼叫前已建好空檔,呼叫後觀測檔不見(寫不進去或被刪)記 `unobserved`(觀測檔不存在),不當成 `unreached`;觀測檔超過 `_CHOICE_INFECT_FILE_MAX = 8 * 1048576` 位元組記這一批 `unobserved`(觀測檔超過上限);不認得的行略過。多個平台組的結果合成一個:任一 `infected` 就是 `infected`;否則任一 `same` 就是 `same`;否則全部平台組都是 `unreached` 才是 `unreached`;其餘 `unobserved`,原因取第一個 `unobserved` 的平台組。
- **觀測式編不過**:照合批編譯檢查的兩階段:全部觀測式一起套上編一次;紅了,`_choice_compile_errors` 對錯誤行,`_choice_compile_suspects` 依錯誤行列嫌疑(同檔全算、依距離排、最多 `_CHOICE_COMPILE_SOLO_MAX` 個),每個嫌疑單獨套上再編一次,單獨也紅的拿掉、記 `unobserved`(觀測式編不過);再把其餘一起編一次,還紅、錯誤對不回、輸出被截斷、或嫌疑超過上限時,這個平台組可觀測的存活全記 `unobserved`(觀測式編不過)。每次寫檔都在 try/finally 裡還原、還原後比對內容等於原版;對不上就停止這個平台組,剩下的記 `unobserved`(還原失敗)。`_choice_compile_apply` 判重疊、套不上的記 `unobserved`(跟其他觀測重疊)。
- **`unobserved` 的原因**:固定字串表 `_CHOICE_INFECT_WHY`,每個原因標一種:「資格」(這類壞法不觀測、不在可觀測的錨點、運算元不是單純的名字或數字、節點不是運算式、原版會非局部離開、沒有測試經過、平台組不能合併或編譯)、「時間」(時間不夠)、「套不上」(觀測式編不過、觀測那一次跑不乾淨、觀測檔不存在、觀測檔超過上限、跟其他觀測重疊、呼叫次數上限、還原失敗)。RETIRE-IF 的分母只算「套不上」與觀測得到結果的。
- **類別提示**:`configs/ast-grep/kotlin-android/check.py` 的 `CHOICE_KILL_HINTS`,跟 `CHOICE_TIERS` 同一種寫法(鍵與 `CHOICE_CATEGORIES` 一一對上、值非空,`choice_tables` 自檢;對不上時跟 `CHOICE_TIERS` 對不上一樣,整張選擇點表判壞、choice-points 與 choice-kill 照既有慣例擋下),`choice_tables` 輸出多一個 `hints`。

| 類別 | 提示(初版文字,實作照這個) |
|---|---|
| ROR | 用比較的邊界值附近當輸入(門檻 100 就測 100 與它兩側),不只測遠離門檻的值 |
| AOR | 別只用 0 或 1 這種單位元素,挑運算前後結果不同的數 |
| LCR | 讓兩個條件一真一假,兩種組合各測一次 |
| UOI | 條件為真、為假各測一次,斷言結果不同 |
| SBR | 斷言這一句造成的副作用(寫入、呼叫了誰、狀態改變),不只斷言回傳值 |
| NUL | 用 null 或空值當輸入,斷言預期的預設值或錯誤 |
| API | 照型錄那一列「為什麼行為不同」寫的情境,造出兩種寫法結果不同的那個情境 |

- **建議邊界值**:ROR 類、列是 C-1 到 C-8、運算元一邊是十進位整數字面值 `N`(數字與底線,可帶 `L`;負號字面值不收)時,把另一邊依序代入 `N`、`N+1`、`N-1`,用 Python 整數照原運算子與這次的壞版(`template`,含 `true`、`false`)各算一次,取第一個讓兩版結果不同的值 `v`;另一邊是單一識別字 `A` 時印「建議輸入:A = v」,其他印「建議輸入:讓另一邊等於 v」;三個值都分不開就不印。例:`total > 100` 壞成 `>=` 得 100、壞成 `<` 或 `false` 得 101、壞成 `true` 得 100。

## 範圍

1. 類別提示:`check.py` 加 `CHOICE_KILL_HINTS` 與自檢、`choice_tables` 輸出 `hints`;`scripts/lumos` 讀進來(同讀 `tiers` 那條路)。`_choice_why_line(why)` 不改;新增 `_choice_hint_lines(mutant, hints)` 回「怎麼殺掉它:…」與建議邊界值那幾行(縮排同為什麼那行)。`hints` 一律以參數傳入:`_choice_points_lines` 新增選用參數 `hints=None`、`infect=None`,choice-kill 的批次物件建構時收 `tables["hints"]`;不給就不印,舊呼叫的輸出不變。印在四處:choice-points(`_choice_points_lines`)、choice-kill 判成存活的兩處(一般與依覆蓋判)、choice-kill 結尾的「存活與分類」清單(`_choice_kill_survivor_list`);判讀材料(`choice-layer --template`)每個存活多一行同樣的提示。行的順序固定:存活那行 → 為什麼行為不同(有才印)→ 怎麼殺掉它 → 觀測(有才印)→ 範圍項。推送閘的存活示例(`_choice_push_show`)維持一行一例,不加。既有測試要跟著改:`_cks_after` 改成略過為什麼、怎麼殺掉它、觀測三種行再找範圍項(`t_choice_kill_scope_hint` 一族靠它);`t_choice_survivor_why` 的一參數呼叫與 `_choice_points_lines` 不帶新參數的行數斷言照舊。[[Systems/guard-kill]] [[Systems/kotlin規則包]]
2. 感染觀測:`_choice_pick_iter` 的壞法多帶節點資訊;`finish` 與依覆蓋判的那條路存 `p["verdict"]`;新增 `_ChoiceKillRun.infect()` 與 `_InfectPrep`(〈用詞〉觀測時點、觀測怎麼跑、觀測時窗、可觀測的存活、觀測式、歸因、觀測結果、觀測式編不過)。每個判成存活的行(含不可觀測的)記一筆治理帳 `infect` 事件:`file`、`fp`、`new_sha`、`tests_sha`(同存活那一筆)、`infect`(四種結果之一)、`infect_why`(原因,沒有就空字串)、`infect_tests`(觀測測試名清單,最多 20 個)。讀側接既有附帶事件那條路:`_choice_ledger_aux` 的種類白名單加 `infect`、新增 `_CHOICE_INFECT_TYPES`(上面六個字串欄位)並驗 `infect` 是四種之一,同鍵取最後一筆;關門事件分類表加 `("choice-kill", "infect")`;`_gov_choice_count_one` 加 `infect` 的計數(四種結果與三種原因各幾筆),`gov --stats` 的選擇點段印一行;`_GOV_FIELD_TYPES` 登記 `infect`(str)、`infect_why`(str)、`infect_tests`(list)、`infect_secs`(int,`math.ceil` 進位)。run 事件記 `infect`(`on`|`off`)與 `infect_secs`。`--no-infect` 只管那一次 choice-kill:不觀測、不寫 `infect` 事件、run 記 `infect off`;`LUMOS_SKIP_CHOICE_INFECT=1` 同義。[[Systems/guard-kill]]
3. 觀測結果的顯示:choice-points 與「存活與分類」清單,依那個存活最新一筆 `infect` 事件多印一行;事件的 `new_sha` 要等於現在的壞法、`tests_sha` 要等於現在用 `_choice_tests_sha(guard["tests"], blobs)` 算出的值才印,對不上印「觀測:測試或壞法已變,觀測過期(重跑 choice-kill)」。`same`「觀測:這次跑的測試求值到了這個運算式,但沒有一次讓原版和壞版算出不同的值——可能缺分得開的輸入,也可能真的等價」;`infected`「觀測:已讓兩版算出不同的值(或其中一版丟例外),差異沒傳到斷言,或斷言沒驗到」;`unreached`「觀測:這次跑的測試沒有一支求值到這個運算式(可能被短路或條件擋掉)」;`unobserved` 印「觀測:沒有觀測(<原因>)」。判讀材料每個存活附同一行當事實。第 4 層「建議等價」旁:`infected` 另加「觀測到兩版的值不同,放行前確認差異真的看不到」,`same` 另加「跟建議等價不衝突;放行前確認找不到能分開兩版的輸入」。[[Systems/guard-kill]] [[Systems/規格閘]]
4. 文件 [noclause:只改系統筆記與手冊措辭]:Systems/guard-kill、Systems/規格閘、Systems/kotlin規則包 補 WHY;選擇點存活回指那份計劃〈白話〉第 3、4 點補一句指過來。

## 不做

- 不讓 AI 讀測試原始碼判「有沒有跑過分得開的輸入」(上一版的設計):機械觀測判得出來,AI 判沒有準確度證據。
- 不要求判讀寫「分得開的輸入」或「為什麼等價」的文字欄位:無法驗證。
- 不分「感染了但沒傳播」與「傳播了但斷言沒看到」:要比對測試看得到的輸出(Reneri、Veritas 的做法,要記錄執行軌跡),成本與複雜度高一截,先看兩分夠不夠用。
- 不改四層、不改擋不擋的判定與回報上限、不自動判等價、不自動改寫或產生測試。
- SBR、API 類、不在可觀測錨點(例 C-33)、編輯落在節點外、運算元不是單純的名字或數字、`?: return` 這類會非局部離開的存活不觀測。
- 不在推不出編譯或合併指令的平台組觀測:沒有既有的編譯與合併路可沿用。
- 不把觀測用在被殺掉的壞法、也不用在選壞法或判殺掉;不在配方迴圈中間觀測。
- 不為觀測預留總時限:預留會讓判殺掉少跑壞法。
- 推送閘的存活示例不加提示與觀測行:那裡一例一行、指向 choice-points 看細節。

## 舊否決比對

2026-12-03 讀 `lumos rejections` 裡跟選擇點、判讀、等價、存活、合併有關的條目:

- [[Projects/選擇點存活回指條款_計劃]] 否決「完整 mutant schemata(要把壞法改成執行期開關,改動套壞法的方式)」:那是拿來判殺掉與換候選的替代套壞法方式。感染觀測不改套壞法、不判殺掉,只在全部壞法判完後對存活多做一次觀察,照原版的值走;兩者目的不同,不算翻案。
- 同篇否決「判讀說等價就直接排除」:照守,第 4 層仍只記建議、要人放行;觀測只是多給放行的人一項事實。
- 同篇否決「由跑 choice-kill 的同一個會談自己判;推送閘裡直接呼叫模型」:照守,觀測是程式,不呼叫模型。
- [[Projects/選擇點變異加速_計劃]] 等否決「合併也判殺掉」:觀測的合併呼叫只觀察感染、不判殺掉。
- [[Projects/選擇點覆蓋快取看內容_計劃]] 否決「開跑前的單支基準先合併跑」:無關,觀測在全部壞法之後,不依賴單支基準。

## 實務隱患

- 觀測式改壞編譯:Kotlin 的 `const val`、註記參數只收常數,不准放 `kotlin.run {}`;運算式依賴預期型別時包進 `run {}` 可能改推論;條件包進 `run {}` 之後,後面靠它做的聰明轉型(`if (x != null && x.size > 3) x.foo()` 的 `x.foo()`)會失效,錯誤報在別行;Kotlin 多平台專案的共用程式沒有 `java.io.File`。這些都靠兩階段(依錯誤行列嫌疑、逐個單獨確認)處理,拿掉的記 `unobserved`(觀測式編不過)。
- 壞版多算一次:AOR 的 `/`、`%` 遇 0,LCR 拿掉短路守衛後遇 `!!`、`?.` 會丟例外;觀測式把壞版包在 try 裡,原版那條路不多出例外。屬性取值(getter)有副作用的,觀測多呼叫一次、而且壞版先算,這是天花板。
- 原版自己丟例外(測試專門驗例外):先記了到達,例外原樣丟回,測試照常看到例外。
- 觀測那一次仍出現失敗或逾時:那一批 `unobserved`(觀測那一次跑不乾淨),不猜。
- 寫觀測檔:Robolectric 與一般 JVM 單元測試可寫本機檔;寫不進去時觀測檔不存在,那一批 `unobserved`(觀測檔不存在),不會被當成 `unreached`。
- 熱迴圈:每個鍵每個 JVM 只寫第一次,百萬次迴圈不會寫爆觀測檔或拖慢到逾時;讀檔上限 `_CHOICE_INFECT_FILE_MAX` 只當防呆。
- 時間:觀測在全部壞法之後,受觀測時窗(最多 600 秒)管;2026-12-03 實驗專案批 4b 整次 4574 秒,預設總時限 1800 秒下根本輪不到觀測,要觀測得帶大 `--max-seconds`;「時間不夠」與「套不上」分開記,前者不算進 RETIRE-IF。
- 舊觀測顯示:補了測試之後 `tests_sha` 變了,顯示端拿現在算的值比,對不上就印「觀測過期」,不把舊結果當事實。
- 守衛面:這份改選擇點存活的提示與判讀材料、在 choice-kill 多一段執行(連到 Systems/guard-kill),走完整設計審
- 已排除:金流:不碰付款與點數
- 已排除:對外送出:只讀本機檔案與 git、只在隔離樹裡跑測試
- 已排除:不可逆:觀測式只在隔離樹裡套、跑完還原;治理帳只追加

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 存活分「沒觸發」與「觸發了沒被抓到」,機械判 | 變異被殺要跑到、感染、傳播三步;PIT 存活約 53% 沒觸發、約 47% 觸發了沒被抓到(預印本;觸發是分支結果層級) | Rahman 等,Covered Is Not Checked,https://arxiv.org/html/2610.33708 |
| 對原版與壞版比對執行中的值、給改法建議 | Reneri:312 個沒被抓到的極端變異(整個方法體換掉)全產得出建議,63% 已有感染;運算子壞法上的效果要本計劃自己量 | Vera-Pérez 等 2019,https://arxiv.org/abs/1909.04770 |
| 只看感染的觀測成本低、效果接近完整變異 | 弱變異 | Howden 1982;Offutt & Lee,How strong is weak mutation?,https://www.semanticscholar.org/paper/How-strong-is-weak-mutation-Offutt-Lee/4ff848929ff6483e396d6d6febf346cf0195e004 |
| 監看感染狀態判「這支測試殺不掉這個壞法」、依測試覆蓋只跑會經過的測試 | 沒感染的測試必然殺不掉,可省執行 | Just 等,Efficient mutation analysis by propagating and partitioning infected execution states,ISSTA 2014,https://homes.cs.washington.edu/~mernst/pubs/state-infection-issta2014.pdf |
| 一次套上全部觀測、一次執行記下全部弱殺 | 弱變異加 mutant schemata | https://link.springer.com/article/10.1186/2193-1801-2-121 |
| 第 4 層不加推理文字、改附觀測事實 | AI 宣告等價時抽查 122 個有 98 個殺得掉 | Straubinger 等 2025,https://arxiv.org/html/2503.08182 |
| AI 判等價準確度有限、有資料洩漏 | 只下提示 F1 約 56–60%;換新資料全部變差 | Tian 等 ISSTA 2024,https://dl.acm.org/doi/10.1145/3650212.3680395 ;Tandon 等 ISSTA 2026 |
| 實跑回饋迴圈才是有效關鍵 | ACH、MUTGEN 一致 | https://arxiv.org/html/2501.12862 ;https://arxiv.org/html/2506.02954 |
| 類別提示、刪陳述要驗副作用 | mutant-survival-triage Step 3;MUTGEN 刪 void 呼叫最難殺 | https://tessl.io/registry/testland/mutant-survival-triage/1.2.15 ;https://arxiv.org/html/2506.02954 |
| 比較運算的建議邊界值依壞運算子算 | 每種變異各有必要條件(`a<b` 改 `a<=b` 需要 `a==b`;改成 `a>b` 需要 `a!=b`) | DeMillo & Offutt,Constraint-Based Automatic Test Data Generation,IEEE TSE 1991,https://www.semanticscholar.org/paper/Constraint-Based-Automatic-Test-Data-Generation-DeMillo-Offutt/6f0e55618d1f4eefb0faddd7288e404dc5e8eb55 |

PRIOR-ART:弱變異(Howden 1982)與感染、傳播分析(Just 2014、Reneri 2019、Veritas 2026)是同一條路;Lumos 的壞法本來就自己套、自己編、自己跑,觀測沿用既有的隔離樹、合批編譯與依錯誤行找嫌疑、合併呼叫,不另寫執行器 [出處:2026-12-03 世界調研] [因:二分可機械判,AI 讀碼判沒有準確度證據] [不選:AI 讀測試原始碼判二分(上一版);Reneri 式完整傳播分析(要記執行軌跡,先看兩分夠不夠);配方迴圈中間觀測(存活還沒判完,設計審 r1)]
RETIRE-IF:上線後累計 60 個可觀測而且有給時間的存活(原因屬「時間」的不算),`unobserved` 屬「套不上」的超過三成,或人處置時 `same` 的存活照「補輸入」做之後仍殺不掉的超過一半——觀測退回只當選用旗標、預設關;類別提示另看:處置時照提示寫的測試仍殺不掉的超過一半,改寫那一類的提示。

## 驗收條款

- [S1] 當 `check.py` 的 `CHOICE_KILL_HINTS` 少一個類別、多一個類別或值是空字串,`choice_tables` 應把整張表判壞並報原因;齊全時輸出 `hints` 七類 [test:t_choice_kill_hints_table] [scope:1]
- [S2] 當存活屬於 ROR 類,存活提示應在為什麼那行之後、範圍項之前多印「怎麼殺掉它:…」;原運算式 `total > 100` 壞成 `>=` 時接「建議輸入:total = 100」、壞成 `<` 時接「建議輸入:total = 101」;`total > limit` 不接建議值;為什麼欄是空的時提示照印在存活那行之後 [test:t_choice_kill_hint_line] [scope:1]
- [S3] 當存活是 ROR 類、錨點是運算子、運算元都是識別字或整數字面值、覆蓋不是沒有測試經過、平台組推得出編譯與合併指令,應判可觀測;運算元含呼叫(`f() > 1`)、類別是 SBR 或 API、C-33(`?.名稱`)、C-32 右邊是 `return`、覆蓋判沒有測試經過、平台組推不出編譯指令時應判不可觀測、記 `unobserved` 並附對應原因;全部存活都不可觀測時應不呼叫 guard kill [test:t_choice_infect_eligible] [scope:2]
- [S4] 當觀測檔裡編號甲有 `D` 行、乙只有 `R` 行、丙沒有任何行、另有一行看不懂,觀測結果應分別是 `infected`、`same`、`unreached`,看不懂的行略過;觀測檔是空的時應全部 `unreached`;呼叫後觀測檔不見、超過上限、或那次呼叫不是 pass 時,這一批應全部 `unobserved` 並記對應原因 [test:t_choice_infect_classify] [scope:2]
- [S5] 當一批觀測式編不過、單獨確認時只有其中一個也紅,應只把那一個記 `unobserved`(觀測式編不過)、其餘一起重編一次照跑;重編仍編不過時應整個平台組 `unobserved` [test:t_choice_infect_compile_drop] [scope:2]
- [S6] 當觀測時窗剩不到 60 秒,應不觀測、可觀測的存活全記 `unobserved`(時間不夠);觀測那一段的耗時 `infect_secs` 應不超過 `_CHOICE_INFECT_MAX_SECS` 加一次呼叫收尾的寬限 [test:t_choice_infect_window] [scope:2]
- [S7] 當觀測結果是 `same`、`infected`、`unreached`、`unobserved`,choice-points、存活與分類清單、判讀材料應各多印對應那一句;第 4 層建議等價時 `infected` 與 `same` 各另加那一句;事件的 `tests_sha` 跟現在算出的不同時應印「觀測過期」 [test:t_choice_infect_hint_lines] [scope:3]
- [S8] 當帶 `--no-infect` 或設 `LUMOS_SKIP_CHOICE_INFECT=1`,那次 choice-kill 應不呼叫觀測、不寫 `infect` 事件、run 事件記 `infect off`;帳上先前對得上的觀測照印 [test:t_choice_infect_off] [scope:2]
- [S9] 當 choice-kill 被中斷,應不寫任何 `infect` 事件;總時限到時,已判成存活的可觀測行應記 `unobserved`(時間不夠);觀測時還原失敗時,那個平台組剩下的應記 `unobserved`(還原失敗) [test:t_choice_infect_halt] [scope:2]
- [S10] 當觀測式在 Kotlin 裡實際跑,觀測檔與測試結果應如下:`a / b` 壞成 `a % b`、`b = 0`(兩版都丟)記 `R`、不記 `D`,原版的例外照丟;`x ?: d` 壞成 `x!!`、`x = null` 記 `D`;`a / b` 壞成 `a`、`b = 0`(只有原版丟)記 `D`、原版的例外照丟;百萬次迴圈裡的觀測式只寫兩行以內 [manual:實驗專案造四支測試各套一個觀測式跑一次,讀觀測檔與測試結果] [scope:2]
- [S11] 當存活甲只由 T1 守、存活乙只由 T2 守,而 T2 也會求值到甲的運算式,觀測應分兩批呼叫,甲的結果只看 T1 那一批 [test:t_choice_infect_attribution] [scope:2]
- [S12] 當帳上有 `infect` 事件,`_choice_ledger_aux` 應收進那一行的 `infect`;`infect` 值不在四種之內或欄位型別不對時略過;帶 `infect_secs` 的 run 事件 `gov --stats` 仍讀得到並印觀測計數 [test:t_choice_infect_ledger] [scope:2]
- [S13] 當節點前面同一行有中文(`val 上限 = 3; if (n > 上限)`),`node_s`、`node_e` 應對到 `n > 上限` 這段字元、`node_new` 是壞版文字 [test:t_choice_infect_node_chars] [scope:2]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | `CHOICE_KILL_HINTS` 少 NUL | 整張表判壞,原因含 NUL | 〈用詞〉類別提示 |
| S1 | 多一個 XYZ 類 | 整張表判壞,原因含 XYZ | 〈用詞〉類別提示 |
| S1 | ROR 的值是空字串 | 整張表判壞 | 〈用詞〉類別提示 |
| S1 | 七類齊全 | `hints` 有七個鍵 | 〈用詞〉類別提示 |
| S2 | ROR、`total > 100` 壞成 `>=` | 「建議輸入:total = 100」 | 〈用詞〉建議邊界值 |
| S2 | ROR、`total > 100` 壞成 `<` | 「建議輸入:total = 101」 | 〈用詞〉建議邊界值 |
| S2 | ROR、`total > 100` 壞成 `false` | 「建議輸入:total = 101」 | 〈用詞〉建議邊界值 |
| S2 | ROR、`total > limit` | 印提示、不印建議輸入 | 〈用詞〉建議邊界值 |
| S2 | 為什麼欄是 `(無)` | 提示印在存活那行之後 | 〈範圍〉1 行的順序 |
| S2 | AOR 存活 | 印「別只用 0 或 1 這種單位元素…」 | 〈用詞〉類別提示表 |
| S3 | ROR、`total > 100`、條款經過、可合併平台 | 可觀測 | 〈用詞〉可觀測的存活 |
| S3 | ROR、`f() > 1` | `unobserved`,運算元不是單純的名字或數字 | 〈用詞〉可觀測的存活 ④ |
| S3 | SBR 存活 | `unobserved`,這類壞法不觀測 | 〈用詞〉可觀測的存活 ① |
| S3 | C-33 存活 | `unobserved`,不在可觀測的錨點 | 〈用詞〉可觀測的存活 ② |
| S3 | C-32、`x ?: return` | `unobserved`,原版會非局部離開 | 〈用詞〉可觀測的存活 ⑤ |
| S3 | 覆蓋判沒有測試經過 | `unobserved`,沒有測試經過 | 〈用詞〉可觀測的存活 ⑥ |
| S3 | 平台組推不出編譯指令 | `unobserved`,平台組不能合併或編譯 | 〈用詞〉可觀測的存活 ⑦ |
| S3 | 全部存活都是 SBR | 不呼叫 guard kill、不編譯,只寫不可觀測的事件 | 〈用詞〉觀測時點 |
| S4 | 觀測檔:甲有 `D` 行 | 甲 `infected` | 〈用詞〉觀測結果 |
| S4 | 觀測檔:乙只有 `R` 行 | 乙 `same` | 〈用詞〉觀測結果 |
| S4 | 觀測檔:丙沒有任何行 | 丙 `unreached` | 〈用詞〉觀測結果 |
| S4 | 那一批全都沒求值到、檔是空的 | 全部 `unreached`,不是觀測檔不存在 | 〈用詞〉觀測結果 |
| S4 | 一行 `X junk` | 略過,不影響其他 | 〈用詞〉觀測結果 |
| S4 | 觀測檔不存在 | 這一批 `unobserved`,觀測檔不存在 | 〈用詞〉觀測結果 |
| S4 | 觀測檔 9MB | 這一批 `unobserved`,觀測檔超過上限 | 〈用詞〉觀測結果 |
| S4 | 那次呼叫有失敗 | 這一批 `unobserved`,觀測那一次跑不乾淨 | 〈用詞〉觀測結果 |
| S5 | 三個觀測式、單獨確認只有一個紅 | 那一個 `unobserved`,其餘重編後照跑 | 〈用詞〉觀測式編不過 |
| S5 | 錯誤落在觀測式以外的行、單獨確認找到兇手 | 只拿掉兇手 | 〈用詞〉觀測式編不過 |
| S5 | 重編仍編不過 | 整個平台組 `unobserved` | 〈用詞〉觀測式編不過 |
| S6 | 剩下總時限 30 秒 | 全記 `unobserved`,時間不夠 | 〈用詞〉觀測時窗 |
| S6 | 假執行器每次呼叫 400 秒 | 第二次呼叫上限只剩時窗餘額;`infect_secs` 不超過上限加寬限 | 〈用詞〉觀測時窗 |
| S7 | `same` | 印「…可能缺分得開的輸入,也可能真的等價」 | 〈範圍〉3 觀測結果的顯示 |
| S7 | `infected` | 印「已讓兩版算出不同的值(或其中一版丟例外)…」 | 〈範圍〉3 觀測結果的顯示 |
| S7 | `unreached` | 印「沒有一支求值到這個運算式(可能被短路或條件擋掉)」 | 〈範圍〉3 觀測結果的顯示 |
| S7 | 第 4 層建議等價、觀測 `infected` | 另印「放行前確認差異真的看不到」 | 〈範圍〉3 觀測結果的顯示 |
| S7 | 第 4 層建議等價、觀測 `same` | 另印「跟建議等價不衝突…」 | 〈範圍〉3 觀測結果的顯示 |
| S7 | 存活與事件的 `tests_sha` 都是舊的、現在算的不同 | 印「觀測過期」 | 〈範圍〉3 觀測結果的顯示 |
| S8 | 先預設跑一次、再帶 `--no-infect` 跑 | 第二次不寫 `infect` 事件、run 記 `infect off`;choice-points 照印第一次的觀測 | 〈範圍〉2 開關只管那一次 |
| S9 | 中斷 | 沒有 `infect` 事件 | 〈用詞〉觀測時點 |
| S9 | 總時限到、已有兩行判成存活 | 兩行 `unobserved`,時間不夠 | 〈用詞〉觀測時點 |
| S9 | 還原後內容對不上 | 那個平台組剩下的 `unobserved`,還原失敗 | 〈用詞〉觀測式編不過 |
| S10 | Int `a / b` 壞成 `a % b`、`b = 0` | 有 `R`、沒有 `D`,原版例外照丟 | 〈用詞〉觀測式 |
| S10 | `x ?: d` 壞成 `x!!`、`x = null` | 有 `D` | 〈用詞〉觀測式 |
| S10 | `a / b` 壞成 `a`、`b = 0` | 有 `D`,原版例外照丟 | 〈用詞〉觀測式 |
| S10 | 百萬次迴圈 | 觀測檔那個編號不超過兩行 | 〈用詞〉觀測式 |
| S11 | 甲由 T1、乙由 T2 守,T2 經過甲 | 兩批呼叫;甲只看 T1 那批 | 〈用詞〉歸因 |
| S12 | `infect` 值是 `maybe` | `_choice_ledger_aux` 略過 | 〈範圍〉2 帳的讀寫登記 |
| S12 | run 事件帶 `infect_secs` | `gov --stats` 照讀、印觀測計數 | 〈範圍〉2 帳的讀寫登記 |
| S13 | `val 上限 = 3; if (n > 上限)` | `node_old` 是 `n > 上限` | 〈用詞〉壞法的節點資訊 |

## 回退

還原這次提交:類別提示表、觀測那一段(`infect()`、`_InfectPrep`)、觀測結果的顯示、`infect` 事件與欄位登記一起拿掉;治理帳裡已寫的 `infect` 事件留著,`_choice_ledger_aux` 種類白名單拿掉 `infect` 後就不讀它(`_choice_ledger_index` 本來就只收 `choice-kill` 種類)。

## 天花板

1. 觀測只判求值到與感染,不判傳播:`infected` 的存活可能是差異在半路被吃掉,也可能是斷言太鬆,兩者要人看。
2. `same` 只代表「這次跑的那幾支測試」求值到了卻沒觸發差異,不代表任何輸入都觸發不了;它可能是缺輸入,也可能真等價,不是等價的證明。
3. 〈不做〉列的那幾種存活(SBR、API 類、C-33、編輯落在節點外、運算元不單純、會非局部離開),以及不能合併或編譯的平台組,沒有觀測,照舊靠判讀與處置迴圈。
4. 屬性取值有副作用時,觀測多呼叫一次而且壞版先算;測試結果仍被判為跑乾淨時看不出來。
5. 比較走 `equals`:自訂型別的運算子結果沒覆寫 `equals` 時永遠判成不同(`infected`)。
6. 預設總時限下,壞法多的專案輪不到觀測;觀測不跟判殺掉搶時間。
7. 等價仍然是人裁;觀測只多給一項事實。

REVISIT:2027-03-15 跟選擇點存活回指那份同一天:讀 `gov --stats` 的觀測計數(四種結果的比例、「套不上」的原因分佈)、`same` 照「補輸入」處置後的殺掉率,照 RETIRE-IF 判

## 審計修正紀錄

- r1(2026-12-03,6 席):36 條/blocking 25/收尾鉤子放在配方迴圈之後拿不到已判定的存活,改成全部判完後另跑一次只做準備的 guard kill;觀測式改成先記到達、壞版先算、同鍵每個 JVM 只寫一次;歸因改成依觀測測試集合分批;建議邊界值依壞運算子算;可觀測範圍限運算子錨點、節點位置改字元;顯示點、帳的讀寫登記、時窗補齊。
- 席報告與收貨紀錄:`governance/review-reports/選擇點存活分得開的輸入/`
