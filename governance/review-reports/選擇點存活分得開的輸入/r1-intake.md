preflight-4: ran

# 選擇點存活分得開的輸入 設計審 r1 收貨紀錄

## 計劃的演變(派審前)

1. 第一版(2026-12-03):借 testland/qa mutant-survival-triage,讓判讀代理讀測試原始碼判第 3 層分「收緊斷言」或「補案例」、寫出分得開的輸入,第 4 層寫為什麼沒有輸入分得開。
2. 世界調研(全新代理,extended 搜尋)後改形狀:二分可機械判(弱變異、Reneri、Veritas),AI 判等價偏向放掉真缺口(Straubinger 2025 抽查 122 個被判等價有 98 個殺得掉),要求寫推理不提高殺掉率;改成工具跑「感染觀測」,不讓 AI 讀碼判、不加無法驗證的文字欄位。使用者 2026-12-03「往下」。
3. 前掃(下節)。

## 前掃(派審前,四項清單,22 條命中)

前掃代理拿固定四項清單掃計劃,並打開 `scripts/lumos` 驗每句機械宣稱的語意。計劃沒有「核心裁定」節,語意類命中依手冊直接改進計劃、前後對照記在這裡。

| # | 類 | 前掃發現 | 修改前 | 修改後 |
|---|---|---|---|---|
| 1.1 | 1 | `_CHOICE_PROBE_SPLIT` 沒定義 | 「最多 `_CHOICE_PROBE_SPLIT` 次」二分 | 改成照合批編譯檢查「依錯誤行拿掉、重編一次」,不二分,不需要這個常數 |
| 1.2 | 1 | 「探針」與合批編譯檢查既有的探針(`_KillPrep.probes`、`_CHOICE_PROBE_SOLO_MAX`)同名 | 感染探針、`probe` 事件、`--no-probe` | 改名「感染觀測」、`infect` 前綴(`_CHOICE_INFECT_*`、`infect` 事件、`--no-infect`),〈用詞〉寫明為什麼不叫探針 |
| 1.3 | 1 | 「隔離樹之外的工作資料夾」沒定義 | 同左 | 定為這一組的 `scratch`(隔離樹上層暫存夾,`with` 結束時刪),讀觀測檔在收尾鉤子內完成 |
| 1.4 | 1 | 「合併基準耗時」沒有存放處 | 剩下時限 < 合併基準耗時 × 2 不做 | 改用觀測測試的單支基準耗時總和 × `_CHOICE_INFECT_BUDGET_K`(=3),逾時上限用 `_choice_merge_base_cap` |
| 1.5 | 1 | 開頭標記、靜態旗標、路徑跳脫、鍵序列化沒定義 | 同左 | 〈用詞〉觀測式寫出完整寫法:每次到達寫 `R`、不同或壞版丟例外寫 `D`;路徑與鍵照 Kotlin 字串字面值跳脫;不用靜態旗標、讀側去重 |
| 1.6 | 1 | 事件欄位名沒給、要登記進 `_GOV_FIELD_TYPES` | 「檔、行指紋、壞法、結果、原因」 | 列出 `file`、`fp`、`new_sha`、`tests_sha`、`infect`、`infect_why`、`infect_tests`,寫明登記兩處;S6 改成只驗 300 秒的人工驗收 |
| 2.1 | 2 | 改 check.py 但沒列它的家 Systems/kotlin規則包 | `lands_in` 兩篇 | 加 Systems/kotlin規則包(lands_in、範圍 1、範圍 4) |
| 2.2 | 2 | 第 3、4 層定義在存活回指那份〈白話〉,不在〈用詞〉 | 「〈用詞〉第 3、4 層補一句」 | 「〈白話〉第 3、4 點補一句」 |
| 3.1 | 3 | 提示表壞了實際是整張選擇點表判壞、選擇點被擋 | 預期值「表壞了 → 不印提示行、其餘照印」 | 刪那一列,〈用詞〉寫明對不上時跟 `CHOICE_TIERS` 一樣整張表判壞 |
| 3.2 | 3 | 「× 2」「3 倍且 ≤300」「一到兩分鐘」對不齊、量測欄位不一 | 三種說法 | 不做門檻 = 單支基準總和 × 3;S6 只驗 `infect_secs` ≤ 300 |
| 3.3 | 3 | 開頭標記的語意與「始終相同 → untouched」衝突 | 一個開頭標記 | 每次到達都寫 `R`(到達記號),觀測檔不存在才全部 `unobserved` |
| 3.4 | 3 | 靜態旗標在 Kotlin 單行替換做不到 | 同鍵寫過不再寫 | 每次到達都追加、讀側去重,加讀檔上限 `_CHOICE_INFECT_FILE_MAX` |
| 3.5 | 3 | 「互不影響」與「一個失敗全部作廢」打架 | 同左 | 壞版包 try、例外算感染,不讓單一觀測式丟例外拖垮整批 |
| 4.1 | 4 | 「跑完壞法、還在同一棵隔離樹」這個時點不存在 | 同左 | 新增收尾鉤子 `prep.after(mctx)`(配方迴圈之後、`with` 之內,跟 `prep.run` 對稱);中斷、時限到、還原失敗、`mstate["unsure"]` 非空時不觀測;補 S9 |
| 4.2 | 4 | 覆蓋判沒有測試經過時測試聯集是空的;覆蓋關閉時清單是全部守的測試 | 「經過的條款綁定測試(依覆蓋選測試那份清單的聯集)」 | 〈用詞〉觀測測試寫明兩種情況;覆蓋判沒有測試經過記 `unobserved`(沒有測試經過) |
| 4.3 | 4 | 合批編譯檢查不二分,是依錯誤行找嫌疑、只在 compile_check 平台、不收 also 與重疊 | 「沿用合批編譯檢查;編不過就二分」 | 照實寫:`_choice_compile_apply` 套、`_choice_compile_cmd` 編、`_choice_compile_suspects` 依錯誤行拿掉重編一次;不做編譯檢查的平台不觀測(〈不做〉加一條) |
| 4.4 | 4 | `_choice_merge_cmd` 的前提(可合併、基準耗時要齊) | 同左 | 可觀測條件加「平台組可合併、沒帶 --no-merge」;觀測測試有沒量過基準的整組 `unobserved`(基準不齊) |
| 4.5 | 4 | `_CHOICE_ATOMIC_RE` 實為 `[\w.?!]+`;壞法 dict 沒有節點起訖與原運算式;`_choice_why_line` 只收 why | 「識別字、屬性鏈、字面值」;直接取運算式 | 寫出實際正規式與收什麼;壞法 dict 新增 `node_s`、`node_e`、`node_old`;`_choice_why_line` 改收 `(why, category, mutant)`,三個呼叫端跟著改 |
| 4.6 | 4 | 多算壞版會丟例外(`/`、`%` 遇 0,拿掉短路守衛遇 `!!`) | 「照原版的值走、行為不變」 | 壞版包 try、例外算 `D`;補 S10;getter 副作用寫進天花板 |
| 4.7 | 4 | 只寫不同時才寫檔,分不出沒到達與到達但相同 | `untouched` 一種 | 分成 `same`(有 R 沒 D)與 `unreached`(沒有行),提示各自一句 |
| 4.8 | 4 | `run {}` 合法性:`when` 條件其實合法;漏列預期型別推論、兩版型別不同、多平台共用程式沒有 `java.io.File`;成員 `run` 可能遮蔽 | 「`when` 分支條件的某些寫法」 | 改列 `const val`、註記參數、預期型別推論、兩版型別不同、多平台共用程式;寫成 `kotlin.run` |
| 4.9 | 4 | `probe` 事件沒有 `new_sha`、`tests_sha`,補測試後會顯示舊結果 | 同左 | 事件帶 `new_sha`、`tests_sha`,對不上不印;〈實務隱患〉加舊觀測顯示 |

改前版本另存在會談暫存區,改後經 lint、規格閘(依據來源 8 列、範圍 4 項、條款 10 條、預期值表 30 列)、prose-lint 全過。

## 收貨(2026-12-03)

六席全部交回後才一次存檔(從各席逐字稿取最後一則以 `severity:` 開頭的回覆):正確性 7 條、邊界 11 條、相容 6 條、資源 4 條、通才 5 條、架構對齊 3 條,共 36 條;blocking 共 25 條(各席總結句:5、8、4、3、4、1)。六份都已是正規化格式(`report-normalize` 不用改)。審查席臨時目錄 `/private/tmp/lumos-seat-work/選擇點存活分得開的輸入` 確認沒有程序開著後刪除。

## 機械重現(錨不到的引句)

| 席 | 條目 | quote-check | 重現 | 結果 |
|---|---|---|---|---|
| 相容 | K1 的第二句引句「在「為什麼行為不同」」 | 短於 10 字下限 | `grep -n '為什麼行為不同' r1-snapshot.md` 第 56、121 行有原文 | HIT,採信 |
| 架構對齊 | 對照紀錄「不另寫執行器」 | 短於 10 字下限 | `grep -n '不另寫執行器' r1-snapshot.md` 第 115 行有原文 | HIT,採信(對照紀錄,不是發現) |
| 邊界 | B3「每次到達追加一行,讀側去重」 | 找不到 | 快照第 94 行「每次到達追加一行,讀檔大小上限 … 讀側去重」:同一行前後兩段被接起來 | HIT,採信 |

refcheck 六份全部對得上(missing 0、out_of_range 0)。

## 根因分組與處置(36 條全折)

| 組 | 條目 | 根因 | 折法 |
|---|---|---|---|
| 時點 | C1、K4、C6、A3、R3、B9 | 收尾鉤子放在單一平台組的配方迴圈之後:最後一條配方的列還沒交出、多平台時別組還沒跑、中斷時鉤子走不到;資料進出沒通道 | 改到 `_ChoiceKillRun.run()` 回來之後呼叫 `infect()`,再用 `prep_only` 那條既有路跑一次 guard kill;`p["verdict"]` 存判定;中斷不寫事件、時限到記時間不夠;`_InfectPrep` 建構子注入 `req` 與 `on_result`;可觀測集合空就早退(不編譯) |
| 觀測式語意 | C2、B2、B11、C7、B7 | 原版先算、寫檔在最後:原版丟例外或非局部離開時一行都不寫;比較語意沒定;鍵的跳脫漏 `$` | 先記 `R`、壞版先算、原版包 try 只在恰好一版丟時記 `D` 再丟回;排除 `?: return/break/continue`;比較用 `!=`(`equals`)並寫進天花板;鍵改流水號 `i<n>`(不寫進原始碼的檔名),路徑沿用架構範本 JSON 編碼加跳脫 `$` 的寫法 |
| 寫端量 | R1、B3 | 每次到達都追加,熱迴圈寫爆檔、拖到逾時,整組作廢 | `System.getProperties().putIfAbsent` 每鍵每 JVM 只寫一次;讀側上限只當防呆、超過只作廢那一批 |
| 歸因 | C4 | 觀測測試取聯集,別的存活的測試造成的差異算到這個存活頭上 | 依觀測測試集合分批,一批一次合併呼叫,只讀這一批的編號;每平台組最多 6 次呼叫;補 S11 |
| 建議邊界值 | G1、C3、B1 | 建議值只看原運算式,不看壞運算子 | 依 N、N+1、N-1 用 Python 整數照原運算子與壞版各算一次,取第一個分得開的;S2 補 `>=`、`<`、`false` 三列 |
| 可觀測範圍與節點 | C5、B4、K5、B8、B5 | C-33 的節點不是運算式;運算元沒定義;位置用位元組會切錯中文;壞版文字沒存;`_CHOICE_ATOMIC_RE` 放行 `..` | 只收運算子錨點與 C-17;編輯要落在節點內;運算元取後設變數原文、判 `_choice_atomic`;改存字元位移與 `node_new`、`operands`、`anchor`;觀測讀 `plan_of` 的壞法(`on_swap` 本來就整個換);補 S13;`unreached` 文案改成「求值到這個運算式(可能被短路)」 |
| 編譯 | G2、B10 | 拿掉嫌疑只重編一次,跟既有兩階段不同,跟 S5「只那一個」對不上;聰明轉型被 `run {}` 破壞 | 照兩階段:列嫌疑、逐個單獨確認、單獨也紅才拿掉;實務隱患補聰明轉型;S5 預期值補「錯誤在別行」 |
| 顯示 | K1、K2、K3、A2、G3、G4、B6 | 呼叫端清單不對、推送閘沒有承接點、既有測試會紅、提示表沒有傳入通道、`same` 措辭像命令、`--no-infect` 與顯示打架、過期判斷比錯對象 | `_choice_why_line` 不改,新增 `_choice_hint_lines`;`hints`、`infect` 以選用參數傳入;列出實際四個印行處與行的順序;推送閘不加(寫進不做);列出要改的 `_cks_after`;`same` 改中性、第 4 層旁加一句;`--no-infect` 只管那一次;過期用現在算的 `tests_sha` 比 |
| 帳讀寫 | A1、K6 | `infect` 沒接既有附帶事件讀路、分類表、計數;欄位型別沒定 | `_choice_ledger_aux` 加 `infect` 與 `_CHOICE_INFECT_TYPES`;關門事件分類表登記;`_gov_choice_count_one` 計數、`gov --stats` 印;`infect_secs` 用 int(ceil);補 S12;回退改寫 |
| 時間 | R2、R4 | 門檻漏算編譯、沒有硬上限、只量一次 | 觀測時窗 = min(剩下的總時限, 600 秒),不到 60 秒不做;每次呼叫上限取時窗餘額;不計入合批編譯預算;S6 改成機械條款(假執行器);拿掉 `_CHOICE_INFECT_BUDGET_K` |
| 出處 | G5 | Reneri 是極端變異;Straubinger 沒有把等價多歸因於推理 | 依據來源與為什麼註明極端變異、刪掉「寫推理更常宣告等價」;Veritas 註明是分支層級 |

## 先查世界

PRIOR-ART:時點——Major(Just 等 ISSTA 2014)的感染監看是在測試跑完後依「哪支測試感染了哪個壞法」分析,不在變異迴圈中間;弱變異加 mutant schemata 一次執行記下全部弱殺(SpringerPlus 2013)。採:全部壞法判完後一次套上全部觀測、一次編譯。來源 https://homes.cs.washington.edu/~mernst/pubs/state-infection-issta2014.pdf 、https://link.springer.com/article/10.1186/2193-1801-2-121
方向:對 — 感染監看放在變異判定之外、一次套上全部觀測是既有做法(上兩個來源);Lumos 沿用既有 `prep_only` 路,不另寫執行器。
PRIOR-ART:觀測式語意——Major 的感染判定是「這一點兩版狀態不同」,例外也算狀態;我們先記到達再算兩版,恰好一版丟例外算不同。來源同上(ISSTA 2014 state infection)。
PRIOR-ART:寫端量——弱變異工具在同一次執行內用全域旗標只記第一次感染(mutant schemata 的控制機制是執行期全域開關,arXiv 2210.17215);採 `System.getProperties()` 當全域旗標。來源 https://www.arxiv.org/pdf/2210.17215
PRIOR-ART:歸因——Major 依「每支測試的覆蓋」只跑會經過壞法的測試,感染歸給那支測試(ISSTA 2014 第 3 節 mutation coverage)。我們拿不到 JUnit 執行中的當前測試名,改用「觀測測試集合相同才併批」得到同樣的歸因。
PRIOR-ART:建議邊界值——DeMillo & Offutt 1991 的限制式測資產生:每種變異有自己的必要條件(`a<b` 改 `a<=b` 需要 `a==b`、改 `a>b` 需要 `a!=b`)。採:依壞運算子代入三個候選值實算,不寫死一條規則。來源 https://www.semanticscholar.org/paper/Constraint-Based-Automatic-Test-Data-Generation-DeMillo-Offutt/6f0e55618d1f4eefb0faddd7288e404dc5e8eb55
PRIOR-ART:可觀測範圍、編譯、顯示、帳讀寫、時間——這幾組是 Lumos 內部介面對不齊(錨點、既有兩階段編譯、印行處、附帶事件讀路、時限),沒有外部做法可借;一律照 repo 既有慣例(`_choice_compile_suspects` 兩階段、`_choice_ledger_aux`、`_KillPrep` 建構子注入、`_CHOICE_COMPILE_BUDGET_K` 那種時窗)。查了:「weak mutation per-test infection instrumentation」「mutant schemata record which test infected」,結果只到上面的論文。
PRIOR-ART:出處——逐一回原文核對 Reneri(arXiv 1909.04770 摘要:undetected extreme transformations)、Straubinger(arXiv 2503.08182)。

折完經 lint、規格閘(依據來源 10 列、範圍 4 項、條款 13 條、預期值表 47 列)、prose-lint、refcheck 全過;fold-check 只有鏡像段複查與摘要單邊提醒(這份沒有摘要行)。

## 鏡像核對

派一個便宜代理只看折入改動與六份席報告核對:舊說法沒有殘留;找到 6 處落差已補——C-33 與運算元不單純的原因字串補進原因表與可觀測條件;總時限到改成照時窗規則(不到 60 秒全記時間不夠);呼叫前先建空檔(全都沒求值到時是 `unreached`,不是觀測檔不存在);觀測檔在 `_InfectPrep.run` 內每次呼叫後當場讀;〈不做〉〈天花板〉補齊排除的種類與平台組;可觀測集合空就不呼叫 guard kill(B9 的折法,原本漏寫)。補後規格閘預期值表 49 列,lint、prose-lint 照過。
