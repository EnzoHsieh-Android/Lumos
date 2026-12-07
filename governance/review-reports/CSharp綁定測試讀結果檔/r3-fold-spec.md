# r3 折入規格(CSharp綁定測試讀結果檔)

改 `docs/lumos-toolchain-knowledge/Projects/CSharp綁定測試讀結果檔_計劃.md`。席位原報告在同目錄 `r3-*-sonnet.md`,判讀在 `r3-intake.md`;編排者 0b 的上限裁示寫在本規格各組。本規格與它們衝突時以本規格為準並回報。

規矩同 `r1-fold-spec.md` 開頭那段(只用 Edit;frontmatter 只准 `python3.14 scripts/lumos set/append`;不寫程式行號;條款句式 `當…時…應…不得…` 加 `[test:]`、綁本篇既有 `t_bound_tests_cs_*` 測試名、不新增測試名;同一件事所有出處一起改一致)。〈審計修正紀錄〉加一段「r3 設計審(2026-12-07)」逐組條列,上限裁示與代決項寫明「編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核」;另記一句「r3 到 high 上限仍有 major,編排者 0b 裁破例開 r4、只審折入差異;r4 仍有 major 就接受風險收」。

## 組一 第二種做法(A1、A2;A3≈I5、A4、A5、A7)

- A1(0b 裁:抽共用):把「建結果夾、照語言表那列的 `run_env` 填環境變數、呼叫 `_kill_run`(帶 `extra_env` 與 `started`)、該讀時讀結果檔、`finally` 刪夾(`ignore_errors=True`)」抽成一支模組層函式(名字由計劃定一個,例如 `_cs_trx_run`),參數帶前綴、放夾的上層目錄(可為空=系統暫存區)、`started`、要不要讀(配套不在時不讀)。綁定測試閘的 `_one` 與選擇點那批的 `_ChoiceCsRun.run` 都改走它。
  - 範圍 1〈借什麼、不借什麼〉〈分工〉兩條改寫:刪「不改選擇點那批的函式(那批還沒合進主線,改它要重審)」與「各建各的」;改成兩邊差異都是參數(上層目錄、前綴、`started`、逾時與非 0 時讀不讀)。
  - 寫明落點:子三實作分支 rebase 上主線之後,在那個分支改 `_ChoiceCsRun.run` 改走共用函式,算子三實作的一部分(那個分支自己的代碼審會審到);選擇點那批不另改。改完選擇點那批既有的 `t_cs_choice_*` 測試要照綠(寫進〈落地順序〉)。
  - 〈要人裁〉第 1 列(跑一次與結果夾自己做)改寫成抽共用,依據欄寫 0b 裁示;〈回退〉補一句:回退本篇時共用函式留著(選擇點那批在用),只拿掉綁定測試閘的呼叫。
  - 全文搜「還沒合進主線」「各建各的」「改它要重審」,只准留在〈審計修正紀錄〉與〈落地順序〉講開工前提的那幾句。
- A2:「環境沒跑起來」只留一處判斷:兩句 `no-reader` 整句常數併進 `_ENV_MISSING_WHYS` 這個集合(例如由 `_ENV_MISSING_EVIDENCE` 衍生的集合再加上這兩句),推送前那處的判斷不動;刪「推送前那處的判斷多認這兩句」。函式名改正(I4):呼叫 `_spec_gate_judge_items`、用 `_ENV_MISSING_WHYS` 判逃逸的是 `_spec_gate_push_one`(`_spec_gate_push_check` 經 `_spec_gate_push_scan` 呼叫它),範圍 1、讀者清單、S10 一起改。
- A3≈I5:刪自訂的「最多 50 條、`cs_items_total`」。改成沿用帳本既有的單行大小政策:寫帳前照 `_gate_event_fit` 的做法(整行超過 4096 位元組就從清單尾端丟、記 `cs_items_truncated`)。`_bound_tests_log` 現在不經 `_gate_event_fit`;改稿前讀 `_gate_event_fit` 與 `_bound_tests_log`,寫明是直接呼叫它、或照它的規則對 `cs_items` 做一次(擇一,寫理由)。S5 那列「60 條得 50 條」改成照這個規則的預期。
- A4:`hints` 寫明為什麼不沿用 `not_run`/`not_run_reason`(語意不同就寫語意),或併進去(擇一)。`cs_reason_codes`、`non_cs_unproven` 兩欄同樣各一句理由;能由既有欄位算出就不另加。
- A5:`TreatNoTestsAsError` 偵測只留一套規則(值是 true 才提醒、不分大小寫),做成一支判斷兩邊共用(選擇點那批的偵測改用它,同 A1 的落點寫法);話術常數各自保留。寫明選擇點那批原本 `=false` 也提醒的行為會變。
- A7:「這個 profile 走判定表」只留一個來源:語言表那一列(選列判準跟選擇點那批一致:`profile` 對上、`run_env` 為真)。`_RAN_EVIDENCE["csharp-xunit"]` 不加 `read_results` 旗標;`_ran_evidence_check` 那句防呆改成依語言表那一列判。全文搜 `read_results`,跟著改一致(說「語言表那列本來就有的 `read_results`」可以留,但不得拿它當選列判準以外的第二個來源)。

## 組二 靜態判紅(C1≈B5≈I2)

- 懸空、偽證據、名字不合法在 `plan` 階段就判紅,不跑、不進判定表:寫明它們不進 `cs_items`、不帶原因碼(沒跑過,不在 RETIRE-IF 抽樣母體);事件的 `lang` 照判。S5 加一句、預期值表加一列(一條 C# 綁定懸空、另一條 `failed` → `cs_items` 只有 `failed` 那條)。

## 組三 提醒與說明文字(C2≈I3;B2;B4;C3≈B3;巢狀深度)

- `hints`:寫明 `cmd_bound_tests` 的 `red`、`unfilterable` 兩個分支也印(跟該分支其他提示同一個通道),`_cl_say_bound` 各分支同;S8 預期值指定夾具落在 `red`(舊設定帶 `TreatNoTestsAsError=true` 的多專案方案 rc=1)。
- B2:`no-match` 的說明多一句「或結果夾裡的檔不是 VSTest 結果檔」。
- B4:S10 的 `no-reader` 修法分兩句:配套沒部署教 `lumos update`;語言表沒有 C# 那一列講要跟選擇點那批一起退。正文與預期值表對齊。
- C3≈B3:〈落地順序〉引〈到期重看〉「第一行」改成按內容指(例如「〈到期重看〉講 `no-trx` 訊號計數那一行」)。
- 巢狀深度造成的 `over-limit`(r2 留下):說明不教收窄篩選,講「結果檔結構異常(巢狀過深)」;預期值表補一列。

## 組四 回退與撤除(RB1≈I1;RB2;RB3;RB4)

- 範圍 2 與〈回退〉清單補:`Verification/2026-09-09_接入靜默失效七項落地`、`Projects/消費專案接入靜默失效_計劃` 各一處;`CHANGELOG.md` 那句;兩句 `no-reader` 常數與說明標記常數、併進 `_ENV_MISSING_WHYS` 的那步;三個呼叫端讀 `hints` 的地方;選擇點那批 `t_cs_choice_run_env` 那條斷言與說明(本篇上線後 `_run_bound_tests` 會帶 `extra_env`,那條斷言要改;改 `scripts/test_lumos.py` 要先簽,寫進〈落地順序〉)。
- RB2:〈回退〉單平台出口寫明:拿掉那個平台的 `run_cmd` 也會讓 `guard kill` 對那個平台直接回 2,不只綁定測試閘停擺;〈不做〉那句對齊。
- RB3:RETIRE-IF 與〈到期重看〉寫明母體看不到走跳過出口的專案:判讀時另數同期 C# 專案的 `skipped-flag`、`skipped-env`、`no-config` 事件數一起看;`red-advisory` 不擋,只算誤判、不算誤擋;抽到 0 筆延期加上限(例如連兩次 0 筆就記一句「沒有接上的 C# 專案」交人裁,不再延)。
- RB4:S7 與範圍 1 的 fail-closed 寫明只涵蓋「拿掉語言表 C# 那列或沒有 `run_env`」;選擇點那批整批撤掉時名字不存在會丟例外,所以〈回退〉的順序是硬規定(本篇先退或同時退),並寫明不在程式另做防呆的理由。

## 組五 資源與邊界(B1;R1;R2;R3;C4)

- B1:〈依賴項〉講 `_choice_trx_read` 例外那句,依選擇點那批現在的行為寫(0b 告知選擇點那批 r2 已把 `LookupError` 加進接住的例外組,檔頭宣告不認得的編碼不會崩;編排者已核對 `csharp-l2-2026-12` 分支的 `_choice_trx_read` 含 `LookupError`)。
- R1:S6 同時跑那一列改成「超過一天後由同前綴清理收,一天內的殘骸會留著」。
- R2:配套不在或語言表沒那列時照樣真跑:〈實務隱患〉寫明取捨(真跑能給出具體的紅;代價是白付建置時間,更新後要再付一次)。不改行為。
- R3:「不暖身」的理由改正:暖身不會多建,只是把第一支的建置搬出來;不做的理由照實寫(例如逾時要另設一個數字、第一支綁定以外沒有好處),並寫明修正關卡冷建置容易撞第一支逾時、出口是調大 `LUMOS_TEST_TIMEOUT` 或 `LUMOS_SKIP_FIX_CHECK`。
- C4:平台根在 repo 外時,`cs_items.root` 與 `cs_reasons` 鍵寫設定裡的原字串(相對路徑),不寫解析後的絕對路徑(版控帳不帶本機帳號路徑、跨機器去重鍵穩);預期值表那列跟著改;〈實務隱患〉補「本機路徑不進版控帳」一句。

## 交回前自查

`python3.14 scripts/lumos lint Projects/CSharp綁定測試讀結果檔_計劃`(0 問題)、`python3.14 scripts/lumos spec-gate Projects/CSharp綁定測試讀結果檔_計劃`(rc0)、`python3.14 scripts/lumos refcheck docs/lumos-toolchain-knowledge/Projects/CSharp綁定測試讀結果檔_計劃.md --repo .`、`python3.14 scripts/lumos prose-lint docs/lumos-toolchain-knowledge/Projects/CSharp綁定測試讀結果檔_計劃.md`;全文搜「各建各的」「改它要重審」「cs_items_total」「多認這兩句」,只准留在〈審計修正紀錄〉。交回列:每組改了哪幾處、改前→改後各一兩句;預期值表新增與改動的列;照程式做不到或規格沒講清楚而自己決定的地方;計劃總行數、條款數、預期值表列數。
