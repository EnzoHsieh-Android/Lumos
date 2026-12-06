# r1 收貨紀錄(CSharp綁定測試讀結果檔)

第一輪設計審。開審:編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核;0b 原話「子三可以先開…排乾、規格閘過了再派第一輪,同一套」。

## 開審前前掃

preflight-4: ran

- 前掃四項(未定義詞、壞引用、自相矛盾、機械宣稱驗語意)報告在 `r1-preflight.md`,22 條。
- 21 條已在開審前折入,規格在 `r1-preflight-fold.md`,改稿代理交回原文(含語意類每條的改前→改後)在 `r1-preflight-fold-result.md`。
- 語意類改前→改後摘要:
  - ①1 `no-reader` 由「讀結果回空」改成「先看讀取配套的深度常數是不是整數,不是才記、且不讀結果夾」。
  - ①2 原因碼由「沒寫」改成「讀完結果那層產生、結果元組第 7 欄、優先序 no-reader > over-limit > no-trx > not-executed、按綁定條數計」。
  - ①4 刪掉跟讀結果檔無關的嚴格解碼那句。
  - ①5 事件加頂層 `root`,撤除條件改成依 `root` 去重與 4 個不同日期。
  - ②1 結果夾不登記進工作樹收尾登記,SIGTERM/SIGKILL 殘骸改由一天後的同前綴清理收。
  - ②4 〈實務隱患〉已排除三條改寫成本篇自己的事實。
  - ③1 證據檢查的新參數由「結果夾」改成「已解析的結果」,只解析一次。
  - ③3 清理位置改到 `_run_bound_tests` 開頭。
  - ④1–④4 說明文字另加兩句、`run_env` 五個變數與逾時隱患、重用提醒常數、`guard kill` 受影響範圍。
- 碰核心裁定的 ③5(借 `_ChoiceCsRun.run`)沒自改,升成正式題 O1 交本輪整合席判(其餘五席也都點到)。

## 席位收貨(六席全部交回後一次寫入)

審材:`r1-snapshot.md`(sha256 e0037844a43eff856185d857631453da2f5cd89d01088601d5d8e51d77cdad0c,256 行;LUMOS-SPEC `4b77386b86d4f6bc460c4392ad468658a38c96f9`)。六席全新、全部 sonnet;外家未派,結論是「只有同一家模型審過」。整合席派工詞比正確性席多一段指定題 O1,其餘鏡頭段各自不同,與 `r1-dispatch.json` 一致。

席位與報告:正確性 8 條(major 1)、邊界 10 條(major 4)、整合 8 條(major 3)、資源併發 6 條(major 1)、回滾 8 條(major 3)、架構對齊 5 條(major 1)。共 45 條,major 13。

圖譜鏡頭:每席派工前一刻暖鏡頭(`dispatch-lens --spec`),逐席依序派;六席逐字稿都有「lumos 自動附加」段(各 2 處)。

收貨四道:
- report-normalize:六份都已是正規化格式。
- quote-check:六份全數錨定。
- refcheck:六份 missing 0。
- seat-check:派工單沒列材料清單,vacuous 豁免(只觀測)。

臨時目錄:六席交齊後編排者確認迴圈臨時目錄是空的、`lsof +D` 沒有程序開著,用字面路徑刪掉 `/tmp/lumos-seat-work/CSharp綁定測試讀結果檔`。

編號:C=正確性,B=邊界,I=整合,R=資源併發,RB=回滾,A=架構對齊(F 序號);數字照各席報告的條目序號。

### 編排者重現(佐證通道)

| id | 席位宣稱 | 重現 | 結果 |
|---|---|---|---|
| C1、B3、I3、R1、RB3、A1 | 借 `_ChoiceCsRun.run` 會寫死前綴、不登記子程序、一定讀結果 | 選擇點那批 `cdd0f361d` 的 `_ChoiceCsRun.run`:`mkdtemp(prefix="lumos-trx-")`、`_kill_run(cmd, cwd, timeout, keep_re=self.row["keep_re"], extra_env=env)` 不帶 `started`、未逾時一律 `_choice_trx_read(d)`;主線 `_one` 是 `_kill_run(..., keep_re=keep, started=procs)` | HIT |
| C2、B4、I1 | 規格閘判斷也拆 6 欄,計劃只點名 `_bound_tests_check` | 主線 `_spec_gate_judge_items` 有 `for node_id, plat, method, verdict, detail, _secs in results:`;同函式已有旁路字典 `tails` 的先例 | HIT |
| C3、B1、I2、R4 | 「有結果檔但零筆」四個原因碼都對不上 | w17 的 04 篩不到:結果夾 2 份 `.trx`,`<UnitTestResult` 各 0 筆;快照 `no-trx` 定義「一份可讀的結果檔都沒有」 | HIT |
| B2 | 結束碼被指令吞掉時綁的那支 Failed 判成跑過 | 選擇點那批 `_choice_cs_no_result` 判 `oc != "NotExecuted"` 就算執行過,Failed 也算 | HIT |
| I5 | 提醒在推送放行時被濾掉 | 主線 pre-push `_cl_ok_forward_re='提醒|受波及合約測試|表態閘|安全證據'`;`_CHOICE_TREAT_NO_TESTS_HINT` 原文不含這四個詞,且講「基準」 | HIT |
| I8 | 規格閘把弱證據原因蓋成固定句 | 主線 `_spec_gate_verdict` unproven 回固定「弱證據:一支都沒跑到(匯入錯、檔名錯、環境缺?)」 | HIT |
| RB1 | `--skip` 是整道閘、不是單一專案 | 主線 `_bound_tests_check` 一看到 `skip` 或環境變數就整批回 skipped | HIT |
| RB4 | RETIRE-IF 只會開新計劃,不會撤本機制 | 快照 RETIRE-IF 行兩個條件的結果都是「開計劃」;〈回退〉引它當「這一半自己的 RETIRE-IF」 | HIT |
| I7 | 測試假綠形態那篇把 C# 證據寫成 `Passed: 1` | 主線 `Systems/測試假綠形態` 反向型四段列 `Passed: 1`,天花板段「它證的是有東西跑過」 | HIT |

其餘條目是讀快照原句或席位附的 file:line 就能確認的缺漏與矛盾(S6 讀檔次數、平行 Ctrl-C 殘骸、`_secev_tq` 呼叫位置、逾時寫成「沒跑完」、巢狀類別綁定名、整套跑任一筆、同名類別被排除、MTP 混合方案、`rglob` 混入、`O1` 未定義、None 參數、`decision-add` 翻回、`[closed:]` 對象、上線期間殘骸、旗標名 `read_results`、`reasons` 欄名、落點漏 `guard-kill`、量哪本帳);編排者逐條讀過快照原句。

### 判讀

- 組一 借用跑法(C1、B3、I3、R1、RB3、A1;O1):六席一致,觀察成立。判準:不借 `_ChoiceCsRun.run`(整合席判 B,編排者同意):只借語言表 C# 列的 `run_env`、`_choice_trx_read`、`_choice_cs_bound_hit`、`_test_ref_method`、`_choice_cs_no_result`;`_one` 自己建結果夾(新前綴常數)、`_kill_run(..., keep_re=…, extra_env=…, started=procs)`、`finally` 刪夾。理由:總綱〈要人裁〉第十二項代裁清單本來就不含 `_ChoiceCsRun`;`run` 的四個參數(期限、隔離工作樹暫存、工作樹)是 choice-kill 的概念;補參數等於改別人的函式。架構對齊席擔心的「兩套建夾」以寫明分工收:選擇點的夾跟著隔離工作樹收,綁定測試的夾在系統暫存區、靠同前綴清理收,生命週期不同;`run_env` 的 `None` 值填結果夾那一步寫成同一個語言表欄位的同一種填法。〈依賴項〉刪 `_ChoiceCsRun`、`_choice_run_row`。
- 組二 結果元組讀者(C2、B4、I1):觀察成立。判準:不改元組形狀,仿同函式既有的 `tails` 旁路字典帶原因碼(呼叫端傳 `reasons=` 字典);讀者清單列齊 `_spec_gate_judge_items`、`_bound_tests_check`、no-cmd 那一列、`seen` 那一處;加一條規格閘跑 C# 綁定的預期值列。
- 組三 原因碼與量法(C3、B1、I2、R4;A2;B5、I6、RB5;B7):觀察成立。判準:寫一張單一判定表 `(files, rows, 綁定命中, limits)` → 原因碼與說明文字,放在一處;「有結果檔但綁的那支一筆都沒有(含零筆)」另給一個碼,不併進 `no-trx`;原因按平台根分(事件裡每個根各帶自己的原因計數),寫明量哪幾個消費專案的帳、同一次推送重跑只算一次。
- 組四 判綠要看綁的那支結果(B2;C7):觀察成立。判準:綁的那支命中的筆裡,只要有一筆不是 Passed、也不是 NotExecuted(Failed、Error、Timeout 之類),即使結束碼 0 也判紅;S3 的 NUnit、MSTest 手驗加「參數化綁定」與「略過綁定」兩格。
- 組五 只讀一次、殘骸、配套檢查(C6、R3、I4;R2;R5;R6):觀察成立。判準:結束碼非 0 不讀結果;S6 拆成「共用只讀一次」與「逾時、例外後夾被刪」兩格;平行加 Ctrl-C 也列進「靠一天後清理收」;讀取配套檢查在 `_run_bound_tests` 進入工作迴圈前判一次;逾時照實寫「判紅、擋推送、出口 `--skip --note`」。
- 組六 回退與撤除(RB1、RB2、RB4、RB6、RB7、RB8):觀察成立。判準:單一平台的出口改寫成既有的「拿掉那個平台的 `test.run_cmd`」(沒 run_cmd 不擋但寫帳),`--skip` 照實寫成整道閘單次;補一行真正的撤除條件(讀結果檔這一半誤擋多於真擋時退回);翻回用 `decision-supersede`;回退清單照落地後的 REVISIT 實際樣子寫、計劃筆記狀態一起改;回退前先清一次同前綴殘骸。
- 組七 提醒與說明文字(B8、A4、I5、I8):觀察成立。判準:綁定測試閘的尾巴提醒以「提醒:」開頭、措辭不提「基準」(不改選擇點那批的常數,本篇另寫一句並寫明為什麼不能重用);規格閘與修正關卡的弱證據句帶上原因;`unfilterable` 的修法指引依原因碼分。
- 組八 其他 minor(C4、C5、C8、B6、B9、B10、I7、A3、A5、A ⚠ `reasons` 欄名):觀察成立,多為邊界寫明、文件同步與落點。

### 先查世界

- 組一(借用跑法):repo 內查證(總綱〈要人裁〉第十二項代裁清單、主線 `_one` 與 `_BtProcs`、主線 `_isolated_worktree_sweep(rr, "lumos-ckshard-")` 先例),沒有對外查。
- 組四(結果欄位):
  PRIOR-ART: VSTest 的結果檔記錄器把結果寫成 TestOutcome 列舉,原始碼可見 Passed、Failed、NotExecuted、Error、Pending、Completed 等值,轉換器把 NotFound 也轉成 NotExecuted(https://source.dot.net/Microsoft.VisualStudio.TestPlatform.Extensions.Trx.TestLogger/ObjectModel/TestOutcome.cs.html 、https://source.dot.net/Microsoft.VisualStudio.TestPlatform.Extensions.Trx.TestLogger/Utility/Converter.cs.html )。採用:「跑過且通過」只認 Passed,命中的筆有非 Passed、非 NotExecuted 就判紅,不枚舉其他值。排除:「不是 NotExecuted 就算跑過」那種寫法用在綁定測試閘(choice-kill 那邊判殺不殺,Failed 算跑過是對的;這邊要判綠,不能沿用)。
- 其餘組:repo 內查證,沒有對外查。本輪是第一輪,沒有連兩輪的組,不寫方向行。

### 處置

45 條全折(r2 前折入),沒有放行。第一輪有 major,照 high 規則進第二輪(只審折入差異)。

### 代決(編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核)

1. O1 判不借 `_ChoiceCsRun.run`,只借語言表與讀結果那幾支函式;〈依賴項〉刪 `_ChoiceCsRun`、`_choice_run_row`。
2. 原因碼不進結果元組,改走旁路字典。
3. 「有結果檔但綁的那支一筆都沒有」另立原因碼,不算新測試平台訊號。
4. 綁的那支有非 Passed、非 NotExecuted 的筆就判紅。
5. 尾巴提醒不重用選擇點那批的常數(推翻前掃 ④3)。
