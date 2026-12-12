---
type: system
status: doing
created: 2026-12-11
updated: 2026-12-12
responsibility: "負責 lumos contract-diff 推送前比介面契約這一道:推送前比 OpenAPI 文件兩版的判定、contract_diff 設定讀法、時間預算、contract: 放行前綴與它的治理帳事件,以及推送前掛鉤裡呼叫它的那一段;不負責被它叫的秘密掃描函式(secret-scan)、掛鉤各道閘的順序與 CI 裝工具(bound-tests-gate)、放行檔通用的分桶與 lint-waive 指令本體(pitfalls-lint-adapter)"
aliases: []
about_code:
  - scripts/lumos
  - scripts/hooks/pre-push
tags:
  - type/system
  - status/doing
  - scope/guards-gates
summary: |-
  WHY:這道閘直接叫秘密掃描既有的開程序、等待、狀態檔與例外類別,設定讀法、三版合併、問版本、記帳照同樣結構另寫一份,秘密掃描的程式一行不動 [出處:[[Projects/CSharp介面契約差異閘_計劃]] 範圍 7] [因:那幾支寫死 secret_scan 區塊、gitleaks 字樣與秘密掃描的最低版本,改成共用要動一道已上線的閘] [不選:先抽出兩道閘共用的設定與記帳層] [代價:近名提醒與三版合併有兩份要一起改]
  WHY:推送前的基準是被推那一筆跟主線的分岔點,直接叫推送範圍起點那支、舊值刻意給全零,自己分「已在主線上、判不了、沒有可比的主線、分岔點」四種回傳;沒有主線時才退回遠端舊值,淺層 clone 算不出分岔點判沒比到 [出處:[[Projects/CSharp介面契約差異閘_計劃]] 範圍 3 與設計審第 1 輪 B3] [因:跟主線最新一版比會把別人的改動算到這次頭上;既有的分岔點函式把三種沒有分岔點的情形收成同一個值,分不出;淺層當成沒有基準會把算不出記成放行] [不選:沿用代碼審那支分岔點函式;推主線另判一條路]
  WHY:工具在卻證明不了比完(離開碼不在 0、1,輸出讀不懂或離開碼跟內容對不上,逾時,不是 OpenAPI 3,外部參照,符號連結,超過大小上限)一律算沒比到並擋;只有 oasdiff 沒裝、版本讀不出或太舊、問版本連兩次逾時算沒檢查、不擋 [出處:[[Projects/CSharp介面契約差異閘_計劃]] 〈結果種類〉] [因:實測不帶 --fail-on 時有破壞也回 0、非 OpenAPI 3 的文件一律回空陣列與 0,只信離開碼會把比不出東西當成乾淨] [不選:出錯就放行並記一筆]
  WHY:推送前掛鉤裡這道閘的狀態檔跟秘密掃描分開一支,同一次推送的幾個 ref 只靠它傳用掉的秒數與逾時 [出處:[[Projects/CSharp介面契約差異閘_計劃]] 範圍 1〈時間預算〉與範圍 6] [因:秘密掃描那支的 tips 欄記的是掃完的頂端、後面的 ref 會排除那些提交,共用一支檔會讓這道閘的頂端被秘密掃描當成掃過而少掃] [不選:跟秘密掃描共用 secret-scan-state.json] [test:t_prepush_contract_diff_mapping]
  WHY:掛鉤只有離開碼 1 擋、128 以上整支停下,其他非零(3 是工具沒裝或太舊、2 是用法錯)印一行沒檢查就放行、不記帳;叫之前先讀 lumos 原始檔找這支指令的註冊字樣,找不到就不叫,被推那一版的設定有這道閘的鍵才提醒一句 [出處:[[Projects/CSharp介面契約差異閘_計劃]] 範圍 6 與限制⑲] [因:照秘密掃描那一段:沒裝工具或掛鉤與 lumos 版本對不上的機器要推得出去,被中斷不能當成沒檢查放行;新掛鉤配舊 lumos 時照叫會每次推送多一行看不懂的用法錯] [不選:2 也擋;照叫不先找註冊字樣] [test:t_prepush_contract_diff_mapping]
  WHY:時間預算分兩種上限:叫工具的秒數整次推送合計不超過 contract_diff.budget_sec,叫工具之前的每一次 git 查詢各帶固定上限、不吃合計;問 oasdiff 版本也不吃合計;只有合計用完才記逾時,單一文件撞到每支 20 秒的上限只判那一支沒比到 [出處:[[Projects/CSharp介面契約差異閘_計劃]] 範圍 1〈時間預算〉、設計審第 2 輪 U1、U2] [因:沒碰文件的 ref 推幾個都不該因為時間用完被擋;問版本跟這次推送的內容無關,算進合計會讓前面的 ref 沒檢查、後面的 ref 判時間用完而擋] [不選:每個 ref 各自計時;問版本算進合計(秘密掃描的做法)] [代價:叫工具之前的 git 查詢沒有合計上限,病態的版本庫一個 ref 最壞約 19 分鐘,見正文] [test:t_contract_diff_push_budget_shared]
  PITFALL:Swagger 2.0、空物件這類不是 OpenAPI 3 的文件交給 oasdiff 時它回空陣列與離開碼 0,不先認格式就判乾淨 [出處:[[Projects/CSharp介面契約差異閘_計劃]] 實測 E6] [根因:工具不認得的格式不報錯、當成沒有可比的端點] [修法:兩版都先認是 OpenAPI 3 才叫工具,認不出判沒比到] [test:t_contract_diff_not_openapi3_not_compared]
  SEE:[[Projects/CSharp介面契約差異閘_計劃]] [[Systems/secret-scan]] [[Systems/pitfalls-lint-adapter]] [[Systems/bound-tests-gate]]
  PITFALL:計劃預期值表有兩列的輸入從命令列造不出來(S11「閘是 block 但各版清單合起來是空的」、S46「PATH 第一項是 .」),照表列字面寫端到端測試會寫不出來 [出處:2026-12-11 實作第一步] [根因:block 那一版的清單驗證必帶 1 到 50 支;主程式入口先把 PATH 的相對項洗掉] [修法:這兩列改在程序內驗,S11 換掉讀設定那一支、S46 直接叫找工具那一段] [test:t_contract_diff_specs_union]
  REVISIT:2027-01-31 把 t_contract_diff_ 開頭那批測試的合計耗時從約 11 分鐘壓到 5 分鐘內(共用建好的假 repo、減少真跑 oasdiff 與整支掛鉤的次數),然後拿掉測試總檔個別上限表裡為了它們同機變擠才加的 t_codeloop_guard_prepush
---
# contract-diff

> 這一篇是 `lumos contract-diff`(推送前比介面契約)的家。程式在 `scripts/lumos`(`cmd_contract_diff` 與 `_cd_*` 那一組)與 `scripts/hooks/pre-push` 裡 `contract-diff` 那一段;規格、驗收條款與預期值在 [[Projects/CSharp介面契約差異閘_計劃]]。上面摘要記的是程式碼看不出來的「為什麼」;現況以程式碼為準。

REVISIT:[when-status:Projects/CSharp介面契約差異閘_計劃=superseded][by:2027-06-30] 計劃撤案就照計劃〈回退〉的整包還原拆掉這一篇與兩支檔的 about_code;到期計劃還沒標 done 就回頭查卡在哪。

## 它管什麼

- 指令本體:讀 `contract_diff` 設定(三版取最嚴、近名提醒)、算基準、列兩版文件判存在四格、找工具與問版本、讀內容、認 OpenAPI 3、叫 oasdiff、判讀輸出、指紋與 `contract:` 放行比對、記帳。
- 推送前掛鉤裡呼叫它的那一段:逐 ref 叫一次、離開碼怎麼對映成擋、放行、停下,狀態檔放哪。

## 它不管什麼

- 被它直接叫的秘密掃描函式(開程序、等待、狀態檔、例外類別):[[Systems/secret-scan]]。改那幾支要顧到這道閘。
- 掛鉤裡各道閘的先後與 CI 裝 oasdiff:[[Systems/bound-tests-gate]]。
- 放行檔的分桶、`lint-waive` 指令本體與放行事件的 scope:[[Systems/pitfalls-lint-adapter]]。
- 治理帳哪些種類進本機帳:[[Systems/reversibility-governance-ledger]]。
- C# 專案怎麼產文件、怎麼開閘的採用說明:[[Systems/csharp規則包]] 管的型錄裡〈介面契約差異閘〉那一節。

## 時間

兩種上限分開算(理由在摘要那條 WHY):

- **叫工具的合計**:從版本合格、開始問文件大小那一刻起算,整次推送所有 ref 合計不超過 `contract_diff.budget_sec`(預設 60 秒);每支文件叫工具的上限是 20 秒與剩下秒數取小的。用完那一刻起,這個 ref 還沒比的文件與後面要叫工具的 ref 直接判沒比到,訊息多一條「調高 `contract_diff.budget_sec`」。
- **叫工具之前**:讀設定、找主線、算基準、判淺層、問遠端名這些 git 查詢每一次各帶 20 秒;列兩版檔案模式那兩次各帶 20 秒與 `budget_sec` 取大的;問版本每次 5 秒、逾時再問一次。這一段不吃合計,所以**調高 `budget_sec` 會同時放寬列檔那兩次的上限**。
- **最壞時間**(全部用上限算):叫工具之前一個 ref 約 50 次 20 秒的 git 查詢,約 17 分鐘;加上交叉合併的版本庫每多一個分岔點最多 2 次查詢(分岔點個數沒有上界,這是典型的病態值、不是上界)、兩次列檔各 `budget_sec`、問版本最多 10 秒,約 19 分鐘一個 ref,再乘 ref 數。這是秘密掃描已接受的同一類代價。正常情況一支文件實測 0.07 秒。
- **每個 ref 的固定成本**:掛鉤找到註冊字樣就對每個 ref 叫一次 lumos,沒開這道閘的專案也付這一次啟動(秘密掃描量過約 1.1 秒),跟秘密掃描那一次疊加;推 100 個 tag 約多 110 秒。

REVISIT:2027-03-31 在使用者推送的專案量一次沒開這道閘時掛鉤裡 contract-diff 那一次呼叫花幾秒;超過 2 秒、或有人抱怨推多個 tag 太慢,就把「掛鉤先看被推那一版設定有沒有 contract_diff 再決定叫不叫」攤給使用者裁,沒有就把日期往後推兩季。

## 看不到什麼

清單與每一條的實測在計劃的〈照實講的限制〉;這裡不抄,免得兩邊走樣。計劃之後(代碼審第 1 輪)才補的兩條:

- **推送目標寫成網址、或遠端名在本機沒設定**:帶遠端名的主線候選全部用不上,只剩本機 main/master 的上游;本機主線也沒設上游時算不出主線分岔點,新分支這道閘印一句「沒有基準、不比」就放行。用已設定的遠端名推才比得到。
- **整份用流式寫法的 YAML**(`{openapi: 3.0.0, …}` 這種寫在大括號裡、又不是合法 JSON 的):認格式時會被判成不是 OpenAPI 3(沒比到、擋)。改成一般的區塊寫法(一個鍵一行)或 JSON。

升級那一次推送(主線分岔點那一版還是 Swagger 2.0、被推這一版已經是 OpenAPI 3)照樣判沒比到,沒比到沒有指紋可逐筆放行;訊息會直接講是分岔點那一版的問題、這一次用單次略過,合進主線之後下一次就比得到。

## 測試怎麼找

這一道的測試在測試總檔裡名字帶 `contract_diff` 的那一組(掛鉤那兩支是 `t_prepush_contract_diff_mapping` 與 `t_prepush_contract_diff_off_unchanged`;掛鉤整體的中斷與下一步那兩支 `t_prepush_interrupt_stops_every_gate`、`t_prepush_next_step_is_the_call_the_gate_ran` 也列了這一道);預期值來自計劃的〈預期值表〉,不是照實作抄。假工具是一支當場寫出來的腳本,照實測的 oasdiff 輸出形狀吐;要真 oasdiff 的那幾支,機器上沒裝 1.43.0 以上就記成跳過(CI 有裝)。

## 指令說明頁那一列

代碼審與推送那一頁指令說明(家是 [[Systems/每輪修補差異派工]])的情境表裡有這道閘被擋下時的一列,只是給人照抄的出路;判定與出路以這一篇為準,改這道閘的出路(放行指令、略過變數、設定鍵)時那一列一起改。那一列只加在子檔、不加進指令總目錄,因為總目錄有字數上限(總目錄只在〈代碼審與推送〉那一格列指令名 `contract-diff`);總目錄的守衛掃全部子檔,子檔有就過。這段本來要寫進那一頁的家,但提交檢查只認「這次改到的程式檔的家」,說明頁不算程式檔,所以寫在這裡。
