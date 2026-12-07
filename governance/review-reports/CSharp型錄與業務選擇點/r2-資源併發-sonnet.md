severity: minor

我只用程式碼與卷證證據核對,沒有跑 dotnet,也沒有碰 repo。ast-grep 的實驗在我自己的暫存目錄做完,暫存目錄已用編排者給的那行字面指令刪掉。

## 成本界線對不對得上程式

這四項都對得上程式,不算 finding。
- **每趟上限**:`file: scripts/lumos:84202-84203` 是 `_CHOICE_MAX_MUTANTS = 30`、`_CHOICE_MAX_SECONDS = 1800.0`。`todo[:max_mutants]` 在 `_choice_kill_add_todo`(`scripts/lumos:87345`)截,平行模式也一樣是總量截。
- **重跑順序**:`_choice_kill_pick`(`scripts/lumos:84924`)回傳 `first + again`,沒紀錄與過期的排前面,存活與跑不出結果的重跑排後面。
- **處置後停跑**:disp 是 waived 或 killed 的直接 `done += 1`,不再排進去。
- **依列號的數**:`_gov_choice_by_row`(`scripts/lumos:18803`)的口徑跟〈用詞〉寫的一致。

## 發現

1. 範圍 5 的成本補量要拿 demo 探針跑 choice-kill,但 demo 沒有可建置的專案,量不出秒數。
   引句:「補量一趟推送的成本:拿 biz 與 demo 探針,各跑一趟 choice-kill,記壞法行數與總秒數」
   - 證據:`file: /private/tmp/claude-501/s/634972713162/scratchpad/w40/work/demo/.lumos/config.json`。demo 的 `run_cmd` 是 `true {method}`,tracked 檔裡沒有 csproj。〈用詞〉自己也寫 demo 只看挑法、沒編譯。
   - 後果:demo 的「總秒數」約等於 0,壞法也不會被殺掉。能量出來的只剩行數與趟數。真正的耗時只剩 biz 這個 23 檔玩具專案,估一趟要再跑幾趟時偏低。
   - 修法:改成只有 biz(或另找真有測試的專案)量秒數,demo 只用來數行。
severity: minor
   blocking: 否 — 實作者會得到一個沒意義的秒數,但〈實務隱患〉的結論靠行數與 biz 的數字仍可補救。

2. 重跑的成本寫成「每次付一個必敗的建置」,漏了每趟固定的基準與暖身成本。
   引句:「編不過的行在人處置(放行)之前,每趟 choice-kill 都重跑、每次付一個必敗的建置、帳上多一筆事件」
   - 證據:`file: /private/tmp/claude-501/s/634972713162/scratchpad/w44/out/c-biz.stdout.txt` 與 `c-biz-b.stdout.txt`。同一個 biz 探針,30 個壞法耗時 1101 秒,9 個壞法耗時 767 秒。代入 a+30b=1101、a+9b=767,每趟固定成本 a 約 620 秒。`c-auth-2`(2 個壞法 62 秒)與 `c-biz2`(2 個壞法 80 秒)的基準較小,所以固定成本因專案而異。
   - 後果:只剩 1 到 2 行沒處置的 no_result,一趟仍要付完整基準加暖身,遠大於必敗建置本身。
   - 範圍 5 只記「壞法行數與總秒數」,拆不出固定與變動兩部分,算不出「再跑幾趟」。
   - 另外,`again` 沒有排序,是檔案順序。超過 30 行的未處置編不過行會佔滿每趟的額度,排在後面、真正要判讀的存活行輪不到重跑,要等前面的先放行。
severity: minor
   blocking: 否 — 只影響成本估算與收斂速度,不會做出壞系統。

3. 範圍 8 與 S14 的「用 `--only` 重跑 67 行」照字面做,biz 會被截掉。
   引句:「照 w44 的 67 行用 `choice-kill --only` 在合併後的主線引擎上重跑」
   - 證據:`file: scripts/lumos:87335-87345`。`--only` 給的行超過 `--max-mutants`(預設 30)就印警告並截掉。
   - 證據:`file: /private/tmp/claude-501/s/634972713162/scratchpad/w44/out/rerun-compare.txt` 的 biz 有 39 行。`c-biz.stdout.txt` 印出「還有 9 個沒跑(--max-mutants 30、--max-seconds 5400)」,所以 w44 是拆成兩趟、並且把總時限提到 5400 秒才跑完。預設是 1800 秒。
   - 後果:照字面不帶旗標,biz 有 9 行沒跑,rc 是 2。S14 要求「判定跟 w44 相同」,會被這 9 行誤擋,或被實作者隨手略過。
   - 修法:範圍 8 要寫明拆趟或給 `--max-mutants` 與 `--max-seconds`,並說明 w44 用的是 5400 秒。
severity: minor
   blocking: 否 — 警告與 rc 2 會當場提示,實作者會發現並補跑。

4. 撤除條件「放行過半」的分子與分母不是同一批行。
   引句:「算這一半時,不算理由開頭是編不過處置寫法」
   - 證據:`file: scripts/lumos:18813-18815`。「壞法」只算有跑出殺掉、存活或跑不出結果事件的行,放行則是另算的最後一筆。
   - 證據:`file: scripts/lumos:88758-88781`(`_choice_waive_target`)。放行不要求那行先跑過,只要它是有壞法的改動行。
   - 證據:`file: scripts/lumos:88700-88717`(`_choice_push_fix`)。推送閘本身建議,建置環境在這裡跑不起來時,逐行放行標「不適用」。
   - 後果:沒跑就放行的行只進分子、不進分母。例如某列 20 行有跑,另有 15 行因建置跑不起來而直接標「不適用」,15/20 超過一半,會誤判該列要收窄或撤掉。
   - 計劃只扣掉理由寫「編不過」的放行,這個來源沒扣。
   - 另外,放行檔 `.lumos/lint-waivers.json` 沒有列號欄,「從放行檔那一列扣」要靠帳上的 file 加 fp 去對應列號。
severity: minor
   blocking: 否 — 撤列由人讀完再決定,不會自動動作,但門檻有被灌高的可能。

5. 兩條讀 `gov --stats` 的回頭條件沒指定資料範圍,而指令的預設窗口是 90 天、只看當前 repo 的帳。
   引句:「REVISIT:2027-03-05 跑 `lumos gov --stats`,讀〈依列號〉`CS-48` 到 `CS-75` 各列」
   - 證據:`file: scripts/lumos:19587-19594`。`cmd_gov` 預設 `since_days=90`,帳讀的是 `env.vault.parent` 底下。統計輸出自己也印「窗口: 近 N 天」(`scripts/lumos:19222`)。
   - 窗口問題:暫填上線日 2026-12-07 到 2027-03-05 是 88 天,只比 90 天窗口短 2 天。晚幾天讀,最早的事件就掉出窗口,「壞法」加總與重複事件都被低估。計劃沒寫 `--since`。
   - 資料範圍問題:C# 專案的 choice-kill 事件記在各專案自己的 `docs/.governance-log.jsonl`(探針的 tracked 檔就有這個帳)。計劃的前提寫「至少一個專案宣告了 C#」,沒說到哪個 repo 讀。在工具鏈自己的 repo 跑,讀到的是 0 筆。
   - ⚠ 交編排者:我沒找到跨專案彙整帳的機制。若有,請補上指令。
severity: minor
   blocking: 否 — 回頭條件讀不到資料時動作只是不觸發或順延,不會做出壞系統。

6. 編不過重跑的 REVISIT 觸發條件近乎必然成立,沒有鑑別力。
   引句:「有任何一個(檔, 行指紋)的編不過事件重複出現(同一行白跑過不只一趟),就開前半的另案」
   - 後果:計劃自己說未處置的編不過行「每趟 choice-kill 都重跑」。只要有一行在放行前被跑過兩趟,這個條件就成立。
   - 證據:cf 探針 10 個壞法行有 8 行編不過(計劃〈開工前硬門〉)。
   - 修法:改成比例或筆數門檻(例如重複筆數超過編不過行數的某個比例),否則 2027-03-05 一到就必然開案。
severity: minor
   blocking: 否 — 只是白開一個評估案。

## 已讀,無 finding

- **範圍 0 的存證大小**:`w40/out` 約 1.7MB、`w44/out` 約 784K、`w60/out` 56K、兩個差異共約 76K。九個探針的 tracked 檔都只有 6 到 23 支,`.gitignore` 已排除 `bin/` 與 `obj/`。合計約幾 MB,遠小於 `governance/review-reports` 已有的 1.5G。repo 內已有 `*.bundle` 先例(`code-carrier-quote-preflight/`)。
- **探針工作樹**:探針的工作樹有未提交的 `docs/.governance-log.jsonl`,bundle 不會帶走這些事件。這對範圍 8 反而好,重跑從乾淨帳開始;事件本身已存在 `.after.txt`。
- **超長鏈輸出量**:我用 w44 的 CS-64 規則,對 1000 個 `.Include` 的鏈實掃,輸出約 54.4MB、常駐記憶體 71MB;2000 環約 219MB,與計劃的 58MB 同量級。引擎另有 1GB 的記憶體保護(`scripts/lumos:83042` 的 `_CHOICE_SG_RSS_MAX`),計劃沒提,但結局同樣是記「算不出來」。批次掃描超過 64MB 會退回逐檔掃(`scripts/lumos:83171`),也與計劃寫的一致。
- **六支樣本併成一支 `choice-batch2.cs`**:我把 w44 的六支樣本串成一支,用 ast-grep 掃 `rules-syntax/error.yml`,語法錯誤命中 0 筆。多個 `namespace Sample;` 與重複的 `using` 不會讓語法樹出錯。
- **日期算術**:2026-12-07 加 56 天等於 2027-02-01,2027-03-05 是第 88 天。
- **`_choice_file_points`**:這個函式存在(`scripts/lumos:83800`),符合範圍 1 說的「單一檔案列選擇點那一層」。

## 圖譜鏡頭

[[Systems/規格閘]]、[[Systems/kotlin規則包]]、[[Systems/csharp規則包]] 這三個固定席,本輪我只核對了程式現況。這份設計只新增規則、樣本、型錄列與兩個測試期望,不改引擎、不改挑法,所以我判這三個節點宣稱的行為與合約都不受影響。`csharp規則包` 在會談目錄還沒有這篇,我沒法對它的合約逐條判,這點交編排者。

## 風險類

| 類別 | 結論 |
|---|---|
| 資源與併發 | 見發現 1、2、3 |
| 統計量測 | 見發現 4、5、6 |
| 金流 | 無,不碰付款程式 |
| 對外送出 | 無,不新增送出動作 |
| 不可逆 | 無,只新增檔與表列 |
| 守衛面 | 已讀,逃生口與留痕與程式一致 |

最嚴重 severity:minor,blocking 共 0 條。
