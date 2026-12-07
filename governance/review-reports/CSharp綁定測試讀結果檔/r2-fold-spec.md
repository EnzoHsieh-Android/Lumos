# r2 折入規格(CSharp綁定測試讀結果檔)

改 `docs/lumos-toolchain-knowledge/Projects/CSharp綁定測試讀結果檔_計劃.md`。席位原報告在同目錄 `r2-*-sonnet.md`,判讀與代決在 `r2-intake.md`〈判讀〉〈先查世界〉〈代決〉;本規格與它衝突時以本規格為準並回報。

規矩同 `r1-fold-spec.md` 開頭那段(只用 Edit;frontmatter 只准 `lumos set/append`;不寫程式行號;條款句式 `當…時…應…不得…` 加 `[test:]`、綁本篇既有 `t_bound_tests_cs_*` 測試名、不新增測試名;同一件事所有出處一起改一致)。〈審計修正紀錄〉加一段「r2 設計審(2026-12-07)」逐組條列,代決項寫明「編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核」。〈依據來源〉補 `r2-intake.md`〈先查世界〉組一、組二那幾個網址各一列。

## 組一 判定只有一個入口(A1、C5、B4;A2;C1、B1、B2;B3;C4、I1;A5)

- 範圍 1:C# 那列在 results 迴圈直接走判定表;`_ran_evidence_check` **不為 C# 加參數、簽名不變**,寫明「帶 `read_results` 的列不會被叫到 `_ran_evidence_check`」並在 `_ran_evidence_check` 那裡加一句防呆(帶 `read_results` 的列被叫到時判沒證據、說明寫「C# 走判定表,不該到這裡」)。刪掉「加收方法名與已解析結果兩個參數」與 S7 那一列 `parsed=None` 的預期值(改成上面那句防呆的預期)。
- 判定表第 3 列「算不算執行過」改成直接用 `_choice_cs_no_result(res, bound, profile) == ""`(不另寫 all/any);判定表只負責分原因碼。
- 第 7 列條件改寫成不跟括號矛盾,同名跨類別「有通過也有被跳過」給明確歸屬(原因碼照實定,例如仍記 `not-executed`,說明用 `_choice_cs_no_result` 回的「分不出」那句、教改綁 `類別.方法`);表尾加兜底列(前面都不中 → 沒證據,原因碼寫明,不准落空)。
- 判定表輸入寫明帶 profile(`_choice_cs_bound_hit` 要它才認中文方法名),預期值表補一列中文方法名(w17 `11-chinese-method` 那型)。
- 預期值表補三種組合(邊界席實跑結果):綁的那支 Failed+Passed → 紅;Failed+NotExecuted → 紅;同類別 NotExecuted+Passed → 綠;另補一列「非 Passed 非 NotExecuted 的其他值(例如 Error)→ 紅」,讓「任一筆 Failed」這種偷懶寫法會紅。
- `_bound_tests_check` 回傳字典寫明多帶什麼(例如 C# 原因碼集合、有沒有非 C# 的證不出),讓 `cmd_bound_tests` 與 `_cl_say_bound` 判得出「通用那句」印不印;S10 跟著寫。
- `_spec_gate_verdict` 的新標記照 `撞名:` 鄰居:看到標記就原樣回那段說明,不另加「弱證據:」(或寫明為什麼不同,擇一)。

## 組二 回退與撤除(RB1、RB2、RB3、RB4、RB5、RB6;I8、I9;B6)

- 依賴被拿掉:語言表沒有 C# 那列(或缺 `run_env`)時,判沒證據、原因碼寫明(可併入 `no-reader` 或另一碼,擇一寫明),不得丟例外;S7 加一句、預期值表加一列。〈回退〉與〈落地順序〉寫明「選擇點那批若走『拿掉語言表 C# 那一列』的退法,本篇要先退或同時退;拿掉之後本篇 fail-closed,不會靜默判綠」。兄弟計劃(選擇點那份)不改;〈審計修正紀錄〉記一句「對應一句交編排者轉給選擇點那份」。
- 事件欄位:C# 綁定證不出或判紅時都寫事件欄位(紅那條路 `red-blocked`/`red-advisory` 也帶 `lang` 與每條 C# 綁定的明細),明細每條帶 `method`、`root`、原因碼(紅的原因碼例如 `failed`、`timeout`,名字照實作定);寫明明細上限(例如最多 50 條,超過記總數)。`cs_reasons` 由明細算得出就不另存,或保留並寫明兩者關係(擇一)。
- RETIRE-IF 量法:抽樣母體是帶 C# 明細的 `unfilterable` 與 `red-*` 事件;人判法寫明(在那個專案照明細的 `root`、`method` 重跑那一支看結果檔);抽到 0 筆時不判、延到下一次到期;同一提交重跑只算一次。〈到期重看〉同步。
- 修正關卡的事件寫在隔離工作樹的帳、跟樹一起刪:〈到期重看〉與 RETIRE-IF 照實寫「量不到修正關卡那條路」,並加一行回頭條件(要不要讓修正關卡寫回主工作目錄的帳)。
- 〈回退〉第 7 項:刪掉 `when-status:…=superseded` 那行回頭條件;改成「回退那次提交自己在計劃裡寫一行 `REVISIT:YYYY-MM-DD`(回退日加 4 週)逐個問消費專案加回尾巴」。
- 〈回退〉第 6 項:`decision-supersede --by "回退:<一句理由>"`(必填);翻案後的連鎖待辦用 `lumos` 照提示逐個 confirm/prune,寫進步驟。
- 修正關卡的出口:照實寫 `LUMOS_SKIP_FIX_CHECK`(整道修正關卡,留痕)。
- 回退後遺留無尾巴設定(RB6):寫明不做反向提醒的理由(回退後本篇的程式都拿掉了,沒有地方印),或做(擇一,做就寫條款)。
- 「文件寫一句舊設定怎麼改」與「回退那次的說明」(I8):各指一個落點(哪一篇筆記或哪一份說明),沒有落點就照實寫並加回頭條件。

## 組三 修正關卡與規格閘路徑(C3、I4、I2、I5、B7)

- C# 說明把原因碼對應的修法放在最前面(修正關卡截 200 字也看得到);預期值表補一列「修正關卡第 5 項的那行含修法」。
- 推送前規格閘(`_spec_gate_push_check` 那條)把弱證據原因拿去判要不要記逃逸:寫明新原因碼哪些算環境問題(例如 `no-reader`)、哪些不算;讀者清單補這條路。
- 平台根算相對路徑:根在 repo 外或路徑含符號連結時不得丟例外(寫明寫法,例如先 resolve 兩邊、算不出就寫絕對路徑),預期值表補一列。

## 組四 說明文字與落地前必驗(C2、B5、B8、C7、C8、R1、I6、I7、C9、B9)

- `over-limit`:指令沒有 `{method}` 時說明教「在 `run_cmd` 加 `{method}` 或拆測試專案」;〈實務隱患〉寫出量級(依 w17 樣本每筆約 1.35KB,單檔上限約 6000 筆;整套跑與大型 Theory 容易碰到)。
- 結果檔解析失敗(半份、DTD、壞位元組)與主機當掉而結束碼被吞:說明另給一句(檔案不完整或主機當掉),不要教拿掉 `--logger`;做不到分辨就照實寫進〈實務隱患〉。
- `TreatNoTestsAsError` 提醒:`=false` 不印;放在 `.runsettings` 的認不出,寫進限制。
- 落地前必驗(寫進〈落地順序〉並綁 S3):NUnit `[TestCase]`、MSTest `[DataRow]` 在結果檔的名字形狀;單一測試專案篩選對不到時有沒有寫零筆結果檔。驗不過的框架不開讀結果檔(照舊路),寫明怎麼關。
- 範圍 2 圖譜清單補:`Systems/bound-tests-gate` 整套跑天花板那條 KEY、`keep_re` 保證據行那條;`Systems/guard-kill` 那一行連同〔因〕〔不選〕一起改,並寫明本篇依 profile 判 C# 跟那行否決過的做法差在哪(或用 `decision-add` 記一筆,擇一)。
- S7 的 `_secev_tq` 宣稱限縮成「配套不在時工作不讀;前置檢查先載入,工作裡的呼叫走快路徑」。
- 依賴項補選擇點那批 `_classify_test_refs` 改走 `_test_ref_method(..., profile)` 那一步(`外層+內層.方法` 靠它過靜態檢查);排除 `_ChoiceCsRun` 的理由改成不靠「第十二項清單不含」(同段也借了清單外的 `_choice_trx_limit_note`、`_CHOICE_TRX_NOT_FAILED`),改寫成組六的理由。
- 預設 profile(I 隱患段):沒設 `test_profile` 的舊式專案預設是 `csharp-xunit`,事件的 `lang` 會標成 C#;寫進〈實務隱患〉。

## 組五 資源(R2、R3、R4、R5)

- C# 專案 `bound_tests.parallel` 大於 1 會讓同一根底下兩個 `dotnet test` 互踩建置目錄:〈實務隱患〉寫明,說明或文件建議 C# 專案維持循序。
- `finally` 刪夾寫明 `ignore_errors=True`(刪不掉留給一天後的清理),S6 那格補。
- 暖身:寫明不比照選擇點那批暖身的理由,或第一支放寬逾時(擇一);冷建置撞逾時的出口照實寫。
- SIGTERM、SIGKILL 時 dotnet 子程序會留著(既有行為),寫進〈實務隱患〉資源那條。

## 組六 其他(A3、A4)

- A3:各建各的理由改寫成:不改選擇點那批的函式(那批未合併、改它要重審)、兩邊只重複建夾與填環境變數幾行;〈審計修正紀錄〉記「抽共用函式」交編排者轉給選擇點那批當建議。
- A4:`lands_in` 用 `python3.14 scripts/lumos append` 加 `Systems/測試假綠形態`。

## 交回前自查

`python3.14 scripts/lumos lint Projects/CSharp綁定測試讀結果檔_計劃`(0 問題)、`python3.14 scripts/lumos spec-gate Projects/CSharp綁定測試讀結果檔_計劃`(rc0)、`python3.14 scripts/lumos refcheck docs/lumos-toolchain-knowledge/Projects/CSharp綁定測試讀結果檔_計劃.md --repo .`、`python3.14 scripts/lumos prose-lint docs/lumos-toolchain-knowledge/Projects/CSharp綁定測試讀結果檔_計劃.md`;全文搜 `when-status`、`parsed=None`、`加收方法名`,只准留在〈審計修正紀錄〉。交回列:每組改了哪幾處、改前→改後各一兩句;預期值表新增與改動的列;照程式做不到或規格沒講清楚而自己決定的地方;計劃總行數、條款數、預期值表列數。
