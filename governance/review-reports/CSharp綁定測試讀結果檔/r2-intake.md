# r2 收貨紀錄(CSharp綁定測試讀結果檔)

第二輪,只審第一輪折入差異(派工附 `r2-delta.patch`)。開第二輪:編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核;0b 同意 r1 代決並要求本輪邊界席驗 Failed/NotExecuted/Passed 三種混合組合。

## 席位收貨(六席全部交回後一次寫入)

審材:`r2-snapshot.md`(sha256 0cbf43044138ed507ca643c101c8ae4ed7b99be8b5acdbc825a1dadfcbf44b8a,308 行;LUMOS-SPEC `fe26faa6fcceb5c343b8d92523ec39bd5705f866`),另附 `r2-delta.patch`(292 行)。六席全新、全部 sonnet;外家未派,結論是「只有同一家模型審過」。邊界席派工詞多一段編排者指定的三種組合實跑,其餘與 `r2-dispatch.json` 一致。

席位與報告:正確性 9 條(major 0)、邊界 9 條(major 0)、整合 9 條(major 0)、資源併發 5 條(major 0)、回滾 6 條(major 3)、架構對齊 5 條(major 1)。共 43 條,major 4(r1 45/13)。

圖譜鏡頭:每席派工前一刻暖鏡頭,逐席依序派;六席逐字稿都有「lumos 自動附加」段(各 2 處)。

收貨四道:
- report-normalize:六份都已是正規化格式。
- quote-check:五份全數錨定;回滾席 6 句有 1 句錨不到(#4,快照原句在「指向翻回那筆」後面接全形右括號,席位引句漏了括號)。那條改走機械重現,重現得出,照撈回(見下表 RB4)。
- refcheck:六份 missing 0。
- seat-check:派工單沒列材料清單,vacuous 豁免(只觀測)。

臨時目錄:六席交齊後編排者確認迴圈臨時目錄是空的、`lsof +D` 沒有程序開著,用字面路徑刪掉 `/tmp/lumos-seat-work/CSharp綁定測試讀結果檔`。

編號:C=正確性,B=邊界,I=整合,R=資源併發,RB=回滾,A=架構對齊(F 序號);數字照各席報告的條目序號。

### 編排者重現(佐證通道)

| id | 席位宣稱 | 重現 | 結果 |
|---|---|---|---|
| RB1 | 選擇點那批的改程式退法(拿掉語言表 C# 那一列)會讓本篇壞,兩份〈回退〉都沒對上 | 選擇點那批 `cdd0f361d` 的 `Projects/CSharp選擇點回指_計劃`〈回退〉寫「改程式退:語言表的 `csharp` 那一列拿掉」,全節沒提本篇;本篇快照依賴那一列的 `run_env` | HIT |
| RB2、I9 | 撤除條件要逐筆判誤擋,事件上沒有可判的資料 | 主線 `_bound_tests_log` 只寫 `gate`、`kind`、`hard`、`nodes`、`note` 與 `secs` 類欄位;`unfilterable` 只在沒有紅時才記 | HIT |
| RB3 | 〈回退〉第 7 項的 `when-status` 回頭條件在回退那次推送就成立 | 快照該行 `REVISIT:[when-status:Projects/CSharp綁定測試讀結果檔_計劃=superseded]…這一行回退時不加 [closed:]`;主線 `_drift_probe_check` 判定成立就放進 `must` | HIT |
| RB4 | `decision-supersede` 的 `--by` 是必填 | 主線 `--by` 為 `required=True`;快照〈回退〉第 6 項寫「指向翻回那筆」又寫不另記 `decision-add` | HIT(引句錨不到,機械重現撈回) |
| A1、C5、B4 | C# 判定兩個入口,`_ran_evidence_check` 的 C# 分支在正式路徑走不到 | 快照範圍 1:results 迴圈對 C# 直接叫判定表,其餘語言經 `_ran_evidence_check`;主線 `_ran_evidence_check` 只有一個正式呼叫端 | HIT |
| C1、B1 | 判定表第 7 列條件與括號矛盾,同名跨類別 Passed+NotExecuted 沒有列接住 | 邊界席照七列實跑落空;選擇點那批 `_choice_cs_no_result` 對這型回「分不出」 | HIT(兩席獨立一致) |
| C3、I4 | 修正關卡把原因截成 200 字,修法落在後面被截 | 主線 `cmd_loop_fix_check` 有 `str(bt.get('reason') or '')[:200]` | HIT |
| C6、I3 | 修正關卡的事件寫進隔離工作樹的帳、跟樹一起刪 | 主線 `Systems/bound-tests-gate` WHY 行明寫「帳與測試快取落在樹裡、跟著刪」 | HIT |

其餘條目是讀快照原句或席位附的 file:line 就能確認的缺漏與矛盾(說明文字對整套跑與解析失敗講錯修法、回傳字典缺欄位、平台根相對路徑、推送前規格閘逃逸分類、`_secev_tq` 宣稱、圖譜舊文字清單、`guard-kill` 那行的因與不選、參數化名字、單專案篩不到樣本、`TreatNoTestsAsError=false` 與 runsettings、平行建置互踩、刪夾吞錯、暖身、SIGTERM 子程序、依賴項 `_classify_test_refs`、`lands_in` 漏篇、說明標記格式、黏合碼重複、修正關卡出口、回退反向提醒、文件落點);編排者逐條讀過快照原句。邊界席三種組合實跑:Failed+Passed 紅、Failed+NotExecuted 紅、同類別 NotExecuted+Passed 綠,與 S1 條款文字一致,預期值表缺這三列(B2)。

### 判讀

- 組一 判定入口與判定表(A1、C5、B4;A2;C1、B1、B2;B3;C4、I1;A5):觀察成立。判準:C# 只有判定表一個入口,`_ran_evidence_check` 不為 C# 加參數(C# 那列在 results 迴圈直接走判定表,`_ran_evidence_check` 對帶 `read_results` 的列不會被叫到,寫明);判定表「算不算執行過」直接用 `_choice_cs_no_result(...) == ""`,表只負責分原因碼;第 7 列條件改成「有命中、不構成綠、沒有失敗」並給同名跨類別一個明確原因;表尾兜底列;輸入帶 profile;預期值表補三種組合;回傳字典寫明帶出哪些欄位讓呼叫端決定印不印通用那句;說明標記照 `撞名:` 鄰居的原樣回法。
- 組二 回退與撤除(RB1、RB2、RB3、RB4、RB5、RB6;I8、I9;B6):觀察成立。這組連兩輪有 major。判準:
  - 依賴被拿掉時本篇要 fail-closed(語言表沒有 C# 那列 → 判沒證據、原因寫明,不丟例外),條款與預期值綁;〈回退〉與〈落地順序〉寫明「選擇點那批若走拿掉那一列的退法,本篇要先退或同時退」,選擇點那份計劃的對應一句交編排者轉給那份的作者(本篇不改兄弟計劃)。
  - 撤除條件改成量得到的:事件每條 C# 證不出或 C# 判紅的綁定各帶 `method`、`root`、原因碼(含紅那條路,事件在紅時也寫);抽樣 0 筆時不判、延到下一次;判法寫明人怎麼判(重跑那支、看結果檔)。
  - 回退那行回頭條件改成回退提交自己寫一行帶日期的 REVISIT,不用 `when-status`。
  - `decision-supersede --by` 寫一句回退理由;翻案後的連鎖待辦逐個處理寫進〈回退〉。
  - 修正關卡的出口照實寫 `LUMOS_SKIP_FIX_CHECK`。
- 組三 修正關卡與規格閘路徑(C3、I4、C6、I3、I2、I5、B7):觀察成立。判準:C# 說明把修法放最前面;修正關卡的事件量不到照實寫進〈到期重看〉量法;推送前規格閘的逃逸分類對新原因碼判一次(哪些算環境問題);平台根算不出相對路徑時的寫法與不丟例外。
- 組四 說明文字與實測前提(C2、B5、B8、C7、C8、R1、I6、I7、C9、B9、I8):觀察成立。判準:`over-limit` 對沒有 `{method}` 的指令教別的修法;解析失敗與主機當掉的說明另給句;`TreatNoTestsAsError` 提醒認 `=false` 不印、runsettings 寫進限制;NUnit/MSTest 參數化名字與單專案篩不到的樣本列為落地前必驗(驗不過該框架不開);範圍 2 圖譜清單補兩條 KEY 與 `guard-kill` 那行的因、不選;S7 的 `_secev_tq` 宣稱限縮;依賴項補 `_classify_test_refs` 的 profile 那步、排除理由一致。
- 組五 資源(R2、R3、R4、R5):觀察成立。判準:C# 專案 `parallel` 大於 1 會互踩建置寫進〈實務隱患〉與說明;刪夾吞錯;暖身不做寫明理由或放寬第一支逾時;SIGTERM 留下的子程序照實寫。
- 組六 其他(A3、A4):A3 黏合碼重複,判準:本篇照留各建各的,理由改寫成站得住的(不改別人的函式、選擇點那批未合併),另把「抽共用函式」作為建議交編排者轉選擇點那批;A4 `lands_in` 補 `Systems/測試假綠形態`。
- 重複報的同一件:A1≈C5≈B4;C1≈B1;C3≈I4;C6≈I3;RB2≈I9≈B6;C4≈I1。

### 先查世界

連兩輪出現且本輪有 major 的組:回退與撤除(r1 RB1、RB4;r2 RB1–RB3)、判定入口與第二種做法(r1 A1;r2 A1)。

- 組二(撤除條件量法):
  PRIOR-ART: Google 的靜態分析經驗(Tricorder 與 CACM 2018 那篇)量「有效誤報」靠的是當下記下的人回饋(點「沒用」),不是事後回頭重建(https://research.google/pubs/tricorder-building-a-program-analysis-ecosystem/ 、https://cacm.acm.org/research/lessons-from-building-static-analysis-tools-at-google/ )。採用:判誤擋要用的資料(綁定名、平台根、原因碼)在事件當下寫進帳,抽樣 0 筆不判。排除:事後只看 `nodes` 回頭重建。
  方向:對 — 量法不換(抽樣判誤擋),只把判讀資料改成當下記下。
- 組一(判定入口):
  PRIOR-ART: 換實作時讓所有呼叫端經過同一個抽象縫(branch by abstraction),不讓新舊兩條路並存(https://martinfowler.com/bliki/BranchByAbstraction.html 、https://trunkbaseddevelopment.com/branch-by-abstraction/ )。採用:C# 只走判定表一個入口,不在 `_ran_evidence_check` 為 C# 另開一條只有測試走得到的分支。
  方向:對 — 收成一個入口,不換大方向。
- 其餘組:repo 內查證,沒有對外查。

### 處置

43 條全折(r3 前折入),沒有放行。第二輪仍有 major(4 條),照 high 規則進第三輪(上限內最後一輪,只審折入差異)。

### 代決(編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核)

1. C# 只走判定表一個入口,`_ran_evidence_check` 不為 C# 加參數。
2. 撤除條件的判讀資料在事件當下寫進帳(紅那條路也寫),抽樣 0 筆不判。
3. 選擇點那批拿掉 C# 那列時本篇 fail-closed;兄弟計劃的對應一句交編排者轉達,本篇不改它。
4. 回退的回頭條件改成回退提交自己寫一行帶日期的 REVISIT。
5. NUnit、MSTest 參數化名字與單專案篩不到,列為落地前必驗;驗不過的框架不開讀結果檔。
