---
type: issue
status: resolved
created: 2026-12-07
updated: 2026-12-07
aliases: []
about_code:
  - scripts/lumos
  - configs/ast-grep/csharp-choice/rules-arid/arid.yml
tags:
  - type/issue
  - status/resolved
  - scope/stack-knowledge
summary: |-
  PITFALL:C# 選擇點代碼審第三輪放行 11 條小問題,其中 7 條是第二輪修補帶出的文件落後與規則收窄過頭 [出處:governance/review-reports/code-CSharp選擇點回指b/r3-intake.md] [根因:末輪折入會變成沒人審的改動,照末輪紀律放行並帶到第 2 層後半分支修] [repro:讀 r3-intake〈發現清單〉各條的兩版重現] [修法:2026-12-07 在第 2 層後半分支修完 10 條、m2 只寫進計劃〈實務隱患〉並帶 REVISIT;各條位置與守的測試見〈修補紀錄〉]
related:
  - "[[Projects/CSharp選擇點回指_計劃]]"
  - "[[Issues/CSharp選擇點子三連帶改動待辦]]"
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

子三那幾件(第 3 層測試比對子三會連帶改到選擇點的項目)不在這次修補範圍,2026-12-07 搬到 [[Issues/CSharp選擇點子三連帶改動待辦]]。

## 根因

迴圈已到上限,這輪若折入,修補就成了沒有任何審查席看過的改動。文件類幾條是第二輪修補只改了部分同句;規則類兩條是語法樹規則只能靠字面判斷(沒有型別資訊)。

## 現在怎麼繞

程式行為正確,方向都是多挑或多擋、不會判錯。m1 可以改設 `DOTNET_GCHeapHardLimit` 本名繞過。

## 什麼條件算修好

第 2 層後半那個分支(C# 型錄與業務選擇點)rebase 上主線後,把上面 11 條一起修進去、各補測試,過它自己的那輪代碼審;修完把本篇狀態改成 resolved 並附那輪的卷證位置。

## 修補紀錄(2026-12-07,第 2 層後半分支 csharp-l2b-design)

每條先寫會紅的測試再修;那輪代碼審的卷證由這個分支推之前的代碼審補上。

- a1:改在讀法本身 `scripts/test_quality.py` 的 `junit()` 把 LookupError 轉成 `report_unparseable` 的拒收(`scripts/lumos` 的配套指紋 `_TEST_QUALITY_BUNDLE_DIGESTS` 跟著更新),所有讀 JUnit 的路一起受惠:`_secev_junit_facts`(安全證據閘、Maestro 報告)、`_choice_merge_facts`(Kotlin 合併快篩)、`_e2e_junit_ok`、`test-quality capture`。測試 `t_cs_choice_fix6_junit_unknown_encoding`。
- a2:抽出 `_choice_lang_live`,`_choice_manual_langs`、`_unseen_choice_lines` 與推送前那一圈的提醒都呼叫它(推送前那兩支原本叫 `_choice_push_switch`、`_choice_push_scan`,2026-12-28 已移除,併進同一圈)。測試 `t_cs_choice_fix6_live_lang_one_judge`。
- u1、b3:`configs/ast-grep/csharp-choice/rules-arid/arid.yml` 的 CA-1 Serilog 認法改看語法樹結構(`serilog-call`、`sl-base`、`sl-fc1`~`sl-fc4`),樣本 `arid.cs` 補命中與不中。`Write(level, …)`、`Write(logEvent)`、五段以上的 ForContext 鏈寫成已知漏挑(計劃〈不做〉、型錄 CA-1 那列)。測試 `t_cs_choice_fix6_serilog_arid_structure`。
- m1:`scripts/lumos` 的 `_CHOICE_RUN_ENV_USER_FIRST` 改成名字組,`_ChoiceCsRun.run` 認四個名字(`DOTNET_`/`COMPlus_` 前綴的 `GCHeapHardLimit` 與 `GCHeapHardLimitPercent`)。測試 `t_cs_choice_fix6_gc_limit_aliases`。
- m2:沒改程式,只在計劃〈實務隱患〉寫明並帶 REVISIT:既有的有界讀法只讀頭或尾,保不住中段 `keep_re` 命中行(合約測試閘靠它),要改就是改寫共用核心。
- u2、u3、n4、n5:型錄 CA-1 那列、計劃(範圍開頭、範圍 3、範圍 8、〈實務隱患〉、S17、〈回退〉、〈依據來源〉)、`skills/csharp-idioms/SKILL.md`、[[Systems/test-guard]] 摘要、`t_cs_choice_run_env` 的說明與檢查名。測試 `t_cs_choice_fix6_docs_synced`。
- n3:[[Systems/csharp規則包]] 摘要原本就有一行 SEE 連到 [[Systems/規格閘]](發現時沒注意到);這次另補一行 WHY 記 CA-1 認法的取捨,PITFALL 照舊留在規格閘並更新成現在的認法。
