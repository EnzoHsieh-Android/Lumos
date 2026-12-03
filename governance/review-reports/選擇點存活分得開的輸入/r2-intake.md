# 選擇點存活分得開的輸入 設計審 r2 收貨紀錄

## 收貨(2026-12-03)

六席全部交回後才一次存檔(從各席逐字稿取最後一則以 `severity:` 開頭的回覆):正確性 12、邊界 9、相容 8、資源 6、通才 6、架構對齊 4,共 45 條;blocking 共 29 條(各席總結句:7、4、6、5、4、3)。六份都已是正規化格式,quote-check 全數錨定,refcheck 全部對得上。審查席臨時目錄 `/private/tmp/lumos-seat-work/` 底下這一輪的六個都已由各席刪除(`ls` 確認沒有殘留)。這輪沒有錨不到的引句,重現表無列;編排者機械重現不到的 0 條。

## 根因分組與處置

| 組 | 條目 | 根因 | 折法 |
|---|---|---|---|
| 呼叫形狀 | A3、K1、C9、K3、C11、A2、B7 | 第二次 `cmd_guard_kill` 只寫了 `...`:沒帶 `source`、`on_row`、沒收輸出、沒走合併前置檢查;沒進準備的平台組沒有結果 | 寫死呼叫形狀(`_recipes` 組配方、`source=_CHOICE_KILL_GATE`、`on_row`、`redirect_stdout`、丟回傳碼);沒回報的記「平台組沒進準備」;`_kill_merge_ready` 跟快篩無關的前置抽成共用、加「測試名不能合併」「指令太長」;補 S14 |
| 中斷與例外 | C4、R4、K2、A4、B8 | 觀測途中的訊號沒有 defer 與 on_first、回傳碼與帳沒定;`infect()` 例外會拖垮 choice-kill | `st.defer`、`on_first` 交 `_InfectPrep.on_signal`;途中中斷不寫事件、rc 2、run 記 `infect interrupted`;外層 try/except 記「觀測程式例外」;擴 S9 |
| 寫檔編譯與生命週期 | A1、K4、C3、R2 | 只點名小函式,會另寫一套寫檔、還原;觀測式在合併呼叫時是否還套著沒寫,照字面全變 `unreached`;修改時間沒錯開 | `_KillCompile` 跟壞法無關的部分抽成共用核心;觀測式一直套到全部呼叫結束;呼叫前重讀檔確認編號字樣(觀測式沒套上);`mstate["unsure"]` 整組不判;補 S15 |
| 時間分類 | R1、R3、R5、B5、C6 | 被時窗砍掉的呼叫、冷編譯、呼叫次數上限都落進「套不上」,灌高 RETIRE-IF | 被時窗餘額砍掉記時間不夠;每次開跑前餘額不到 60 秒不開跑;原樹對照組先編量冷編譯;呼叫次數上限改歸「時間與環境」;擴 S6 |
| 觀測測試與合成 | C1、C2、C5、C7 | 覆蓋不明時交集是空的;基準不綠的測試拖垮整批;多平台合成過度宣稱 `same`;依覆蓋判的存活 `tests_sha` 帶前綴永遠過期 | 以 `p["order"]` 為底、只在抽查或照跑全部時交 `pass`、拿掉 abort;紅的對得到本批名字照 `_kill_merge_base` 移出重跑一次;只觀測單一平台組(跨平台記原因);事件寫不帶前綴的 `tests_sha`;補 S16 |
| 舊存活與 HEAD | B4、K7、C12 | 帶過去的存活永遠沒有觀測;觀測時 HEAD 可能已變 | 明寫用 `--only` 補,沒事件時印「還沒觀測(用 --only 補)」;`infect()` 開跑前比 HEAD |
| 建議邊界值 | B1、B2、B3 | 字面值在左邊沒定位置;N+1 超出型別;字面值正規式會讓 `int()` 丟例外 | 照原式左右位置代入;依 Int/Long 範圍跳過;正規式改成只收 ASCII、底線不在頭尾、轉不了不印;S2 補左邊、型別、底線三列 |
| 運算元判法 | C8 | `_choice_atomic` 會剝掉 `{}`、`[]` | 黑名單加 `{`、`[` |
| 顯示 | G1、G3、G5、C10 | 第 4 層 `same` 那句像背書;提示不看觀測;不可觀測的等價沒標示;觀測前的兩個印行處印不到這次觀測 | `same` 改成「沒有反證等價,但也沒給過分得開的輸入,放行前要寫得出理由」;`unreached`、`unobserved`、沒觀測加「沒有觀測事實支持這個等價」;提示隨觀測換句;那兩處不傳 `infect` |
| 帳與統計 | K5、K8、G2 | `ck` 白名單、`token` 沒列;`secs` 混進觀測時間;RETIRE-IF 第二句讀不到數字 | `_gov_row` 白名單、`token`、`run_id`、`_gate_event_fit`;`secs` 在 `infect()` 前算;`gov --stats` 算「觀測後被殺掉」三組;RETIRE-IF 改讀這個比例並補樣本不足的處置 |
| 測試相容 | K6 | 預設開會讓既有 choice-kill 測試呼叫序列變 | `_ck_env` 預設關觀測,補一支沒可觀測存活時只呼叫一次的對照 |
| 成本描述 | R6、B9 | 熱迴圈不只一次查表 | 鍵改字串字面值、`File` 第一次寫才建;成本照實寫進天花板與實務隱患 |
| 出處 | G6 | Veritas 的 53% 含走到但同結果;Straubinger 設定不同 | 〈為什麼〉照原文改寫、加範圍註記 |
| 語意驗證 | G4 | Kotlin 觀測式只有人工驗收 | **放行**(見下);S10 擴成六個案例逐列寫預期(含 `same` 與 Double),並規定改觀測式產生函式的提交附重跑紀錄 |

G4 放行理由:本機與 CI 都沒有 Kotlin 編譯器(`which kotlinc` 找不到,只有 `/usr/bin/java`),做不出會翻紅的機械測試;用 Python 重寫一份 Kotlin 語意來測只是把實作重寫一次。已把能做的做完:S10 案例補齊、天花板第 8 點照實寫。

## 先查世界

PRIOR-ART:呼叫形狀、中斷與例外、寫檔編譯與生命週期、帳與統計、測試相容——都是 Lumos 內部介面沒對齊(席位一致指出應沿用 `_KillCompile`、`_kill_merge_ready`、`run()` 的呼叫點與訊號處理),沒有外部做法可借;一律照 repo 既有做法抽共用,不另寫。
PRIOR-ART:時間分類——Major(Just 等 ISSTA 2014)把「沒感染」與「沒跑到」當成可以省執行的分析結果,資源不夠沒跑的不計入結論;我們同樣把時間與環境造成的沒觀測從 RETIRE-IF 分母拿掉。來源 https://homes.cs.washington.edu/~mernst/pubs/state-infection-issta2014.pdf
PRIOR-ART:觀測測試與合成——Major 依每支測試的覆蓋只跑會經過壞法的測試;多平台合成沒有外部做法,改成只觀測單一平台組(最小解)。
PRIOR-ART:建議邊界值——DeMillo & Offutt 1991 的必要條件依運算元位置寫(`a<b` 改 `a<=b` 需要 `a==b`),我們照原式左右位置實算;Kotlin 整數字面值文法(底線只能在數字之間)照官方文件 https://kotlinlang.org/docs/numbers.html#literal-constants-for-numbers 。
PRIOR-ART:出處——回原文核對 Veritas(arXiv 2610.33708)與 Straubinger(arXiv 2503.08182),照席位核對結果改寫。

連續兩輪都有 major 的組要查方向:
- 時點與呼叫形狀(r1 時點組、r2 呼叫形狀與中斷):方向:對 — 感染觀測放在變異判定之外、一次套上全部觀測一次執行(Just 等 ISSTA 2014 https://homes.cs.washington.edu/~mernst/pubs/state-infection-issta2014.pdf ;弱變異加 mutant schemata https://link.springer.com/article/10.1186/2193-1801-2-121 );r2 的發現都是沿用既有元件沒寫齊,不是時點選錯。
- 時間(r1 R2、R3;r2 時間分類):方向:對 — 不預留、資源不夠的不算結論(同上兩個來源;PIT 的 timeout 結果也是獨立一類,不算存活也不算殺掉 https://pitest.org/quickstart/basic_concepts/ )。
- 顯示(r1 顯示組;r2 G1、G3):方向:對 — 把觀測事實附在處置旁、不讓工具替等價背書,跟 Straubinger 2025(AI 宣告等價多為真缺口)https://arxiv.org/html/2503.08182 與 mutant-survival-triage 依證據分流 https://tessl.io/registry/testland/mutant-survival-triage/1.2.15 一致;r2 只是措辭與分流補齊。
- 帳讀寫(r1 A1、K6;r2 K5):方向:對 — 照 repo 既有附帶事件讀路補齊白名單與去重鍵,沒有外部方向問題(查了「governance ledger dedupe token」這類詞沒有可比的外部做法)。
- 建議邊界值(r1 G1、C3、B1;r2 B1、B2):方向:對 — 依壞運算子與位置實算是 DeMillo & Offutt 1991 限制式測資的做法 https://www.semanticscholar.org/paper/Constraint-Based-Automatic-Test-Data-Generation-DeMillo-Offutt/6f0e55618d1f4eefb0faddd7288e404dc5e8eb55 ,Kotlin 字面值範圍照官方文件 https://kotlinlang.org/docs/numbers.html 。

折完經 lint、規格閘(依據來源 10 列、範圍 4 項、條款 16 條、預期值表 71 列)、prose-lint、refcheck 全過。

## 鏡像核對

派一個便宜代理只看折入改動與六份席報告核對:找到 7 處殘留(`_CHOICE_INFECT_TYPES` 欄位數、觀測結果還寫「每個平台組」、〈不做〉〈天花板〉漏新增的資格原因、實務隱患只點「時間不夠」、S7 一列的舊比對語意、S6「寬限」沒定義、〈回退〉清單沒列共用重構)與 6 處只做一半(測試名不能合併、指令太長、移出重跑、HEAD 已變、跑到一半餘額不足、跟其他觀測重疊沒有條款或預期值;全形數字沒案例)。全部補上:寬限定成 `_CHOICE_INFECT_GRACE_SECS = 30`;移出重跑算進呼叫次數上限、重跑前同樣清資料夾截空檔;條款 S3、S4、S6、S9、S15 各補一句,預期值表補 7 列(共 78 列)。
