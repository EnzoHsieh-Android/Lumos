---
type: issue
status: open
created: 2026-12-07
updated: 2026-12-07
aliases: []
about_code:
  - scripts/lumos
  - configs/ast-grep/csharp-choice/rules-arid/arid.yml
tags:
  - type/issue
  - status/open
  - scope/stack-knowledge
summary: |-
  PITFALL:C# 選擇點代碼審第三輪放行 11 條小問題,其中 7 條是第二輪修補帶出的文件落後與規則收窄過頭 [出處:governance/review-reports/code-CSharp選擇點回指b/r3-intake.md] [根因:末輪折入會變成沒人審的改動,照末輪紀律放行並帶到第 2 層後半分支修] [repro:讀 r3-intake〈發現清單〉各條的兩版重現]
related:
  - "[[Projects/CSharp選擇點回指_計劃]]"
---
# CSharp選擇點代碼審末輪放行待修

## 症狀

C# 選擇點回指的代碼審跑到上限第三輪,這輪七席只報小問題(沒有 major 以上),照末輪紀律全部附理由放行。要修的有這些(編號照第三輪收貨紀錄):

- a1:Kotlin 合併快篩讀 JUnit 結果檔(`_secev_junit_facts`、`_choice_merge_facts`)沒接 LookupError,檔頭宣告不認得的編碼會穿出例外;C# 讀 trx 那邊已補。
- a2:「語言已生效」的判斷在 `_unseen_choice_lines` 內聯了一份,沒重用 `_choice_manual_langs`。
- u1:CA-1 把 `Write` 收窄成第一個引數字面以 `LogEventLevel.` 開頭,帶命名空間的 `Serilog.Events.LogEventLevel.X`、變數等級、`Write(logEvent)` 不再算記錄。席位建議放寬成 `(\w+\s*\.\s*)*LogEventLevel`。
- b3:ForContext 巢狀泛型、兩層括號、引數字串含分號或右括號、多行鏈中間有註解時 CA-1 不命中。
- m1:「使用者已設就不蓋」只認 `DOTNET_GCHeapHardLimit`;使用者用 `DOTNET_GCHeapHardLimitPercent` 或 `COMPlus_GCHeapHardLimit` 調大上限時會被工具的 4GB 蓋掉。
- m2:共用的 `_kill_run` 把子程序輸出整份讀進記憶體才截(C# 實測走不到)。
- u2:型錄 CA-1 那一列沒跟規則收窄同步。
- u3:「五個環境變數」舊說法還留在計劃範圍 8、〈實務隱患〉併發段、條款 S17 一處與測試說明數處(實際是六個)。
- n3:CA-1 那條 PITFALL 因認家規則寫在規格閘筆記,規則包的家 `[[Systems/csharp規則包]]` 查不到;在那篇補一行 SEE 指過去。
- n4:計劃「共用路徑改動只有兩處」跟〈回退〉的「三處」打架,也都沒列讀不了 UTF-8 的 `.cs` 記 drifted。
- n5:測試輔助字樣寫「整段等於」,實作是點分段比對。

另外兩件來自第 3 層測試比對子三的設計審(它依賴語言表 C# 那一列的 `run_env`),子三合進主線前要處理:

- 計劃〈回退〉「改程式退:語言表 csharp 那一列拿掉」補一句「拿掉前先退測試比對子三,或同時退」;子三那邊已折成列不在就判沒證據、不丟例外。
- 子三設計審架構對齊席建議:C# 跑法裡「建結果夾、填 run_env、結束刪夾」抽成共用函式,讓子三與壞法批次不各寫一份(建議,不是必修)。

## 根因

迴圈已到上限,這輪若折入,修補就成了沒有任何審查席看過的改動。文件類幾條是第二輪修補只改了部分同句;規則類兩條是語法樹規則只能靠字面判斷(沒有型別資訊)。

## 現在怎麼繞

程式行為正確,方向都是多挑或多擋、不會判錯。m1 可以改設 `DOTNET_GCHeapHardLimit` 本名繞過。

## 什麼條件算修好

第 2 層後半那個分支(C# 型錄與業務選擇點)rebase 上主線後,把上面 11 條一起修進去、各補測試,過它自己的那輪代碼審;修完把本篇狀態改成 resolved 並附那輪的卷證位置。

REVISIT:2027-01-31 第 2 層後半分支合併時確認本篇 11 條都修了,沒修完的寫明原因或另開
