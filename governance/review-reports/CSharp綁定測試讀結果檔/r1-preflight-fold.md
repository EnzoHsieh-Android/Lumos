# r1 前掃折入規格(CSharp綁定測試讀結果檔)

改 `docs/lumos-toolchain-knowledge/Projects/CSharp綁定測試讀結果檔_計劃.md`。前掃報告在同目錄 `r1-preflight.md`(編號照它:①1…④4)。改檔一律用 Edit 工具;frontmatter 只准用 `python3.14 scripts/lumos set/append` 改;不准用 python、sed、Write 改計劃檔。程式行號不寫進筆記(寫函式名)。條款句式照既有 `當…時…應…不得…` 加 `[test:]`;新條款綁既有測試名,不新增測試名。每改一處,計劃裡同一件事的其他出處(摘要、範圍、〈實務隱患〉、條款、預期值表、〈回退〉、〈落地順序〉、RETIRE-IF、〈到期重看〉、〈依據來源〉、〈用詞與出處〉)一起改到一致。

**不改**:③5(借 `_ChoiceCsRun.run` 的實作範圍)牽涉總綱〈要人裁〉第十二項,前掃不得自改,升成正式題交第一輪席位審;本規格裡跟它相鄰的改法(②1、③1、③3)只改「不依賴怎麼借」的部分。兄弟計劃 [[Projects/CSharp測試比對_計劃]] 不改(②5 只在本篇〈審計修正紀錄〉記一句)。

## 存在類(直接修)

- ①3:`_RAN_EVIDENCE["csharp-xunit"]` 的結果檔旗標給具名鍵 `reads_trx`(值 `True`),範圍 1 與 S2、S5 用同一個名字。
- ①6:帳的欄位位置照主線 `_bound_tests_log` 現況(`secs`、`calc_secs` 是直接寫進頂層欄位):新增的 `lang`、`reasons` 也寫頂層;計劃裡所有 `extra.reasons` 改成頂層 `reasons`,參數名可留 `extra` 但寫明「逐鍵寫進頂層,同 `secs` 的寫法」。S5 條款與預期值表、〈到期重看〉、RETIRE-IF 一致。
- ②2:摘要「本篇用到的是七、十二、十三」改成「七、十二、十三、十七、十八」。
- ②3:〈用詞與出處〉的工作編號改成本篇實際引到的(十、十三、十七,前稿說明的三十八);卷證只列 `evidence/w17/`。先全文搜工作編號核對。
- ③2:〈回退〉第 2 項補「拿掉 `_BOUND_CS_RESULT_PREFIX` 常數與 `_isolated_worktree_sweep` 那一處呼叫」。
- ③4:範圍 1 讀者清單補:修正關卡也呼叫 `_bound_tests_check`(在隔離工作樹裡跑,函式名照程式查);`_ran_count` 也讀 `_RAN_EVIDENCE`(讀 `count_re`,C# 那列沒有這個鍵,不受影響——開檔核對後照實寫)。
- ②7:兩個網址改成 `https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-vstest`、`https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-test-mtp`(同表其他列的形狀)。

## 語意類(修,並在交回時逐條列「改前→改後」)

- ①1:範圍 1 寫明 `no-reader` 的判法:先看 `getattr(_secev_tq(), "JUNIT_MAX_DEPTH", None)` 是不是 int,不是才記 `no-reader`(這時不讀結果夾);是才讀結果夾、再分 `no-trx`。S7 條款與預期值表照這個判法寫。
- ①2:範圍 1〈介面怎麼改〉補一條「原因碼」:在讀完結果的那一層產生,隨結果元組多帶一欄 `reason` 傳到 `_bound_tests_check`(主線 `_run_bound_tests` 的結果元組現在是 `(node, plat, method, verdict, detail, secs)`,寫明加在哪);優先序 `no-reader` > `over-limit` > `no-trx` > `not-executed`(9MB 單檔超限、檔數為 0 時記 `over-limit`;有結果但綁的那支全是 NotExecuted 記 `not-executed`);計數單位是綁定條數(共用同一次跑的幾條各計一次)。S5 預期值表補一列「單檔超限且沒有別的結果檔 → `over-limit` 計 1、`no-trx` 0」。
- ①4:〈現況〉讀 C# 結果檔那列刪掉 `strict_utf8` 那句(它管原始碼檔解碼,`_choice_trx_read` 不用)。
- ①5:事件另帶頂層 `root`(平台根,相對 repo 的路徑);RETIRE-IF 與〈到期重看〉改成量得到的:「`no-trx` 事件依 `root` 去重達 2 個,而且人工確認那兩個是新測試平台」才開計劃;「同一專案連續 4 次推送」改成「同一 `root` 在 4 個不同日期的 `no-trx` 事件」(或照帳能量的寫法,寫明怎麼量)。
- ②1:範圍 1 與〈實務隱患〉資源、〈實務隱患〉已排除不可逆、S6:拿掉「結果夾登記進 `_LINT_WT_REG`」「SIGTERM 由收尾登記刪」(主線 `_LINT_WT_REG` 只在 `_lint_wt_begin` 開的工作樹模式才有、`temps` 刪檔不刪夾、`work` 單槽放不下平行工作);改成:正常結束、逾時、例外在 `finally` 刪;SIGTERM、SIGKILL 留下的結果夾一律由一天後的 `_isolated_worktree_sweep` 收。S6 條款與預期值表把「收到 SIGTERM 之後結果夾應被刪」改成「SIGTERM 中斷留下的結果夾,一天後由下一次清理收掉」。
- ②4:〈實務隱患〉前三條「已排除」改寫成本篇自己的事實:本篇不比對、不讀 git 物件,新增的是讀結果檔與寫自己的結果夾;SIGTERM 那句照 ②1。
- ③1:`_ran_evidence_check` 新參數從「結果夾」改成「已解析的結果」(`_choice_trx_read` 的回傳):`_one` 跑完在刪夾之前讀一次,解析結果放進共用它的每條綁定;`results` 迴圈裡不再讀檔。S6「只解析一次」改成可驗的斷言(例:計數 `_choice_trx_read` 被呼叫的次數等於不重複的 `(root, cmd)` 數)。
- ③3:清理的位置改成 `_run_bound_tests` 開頭、這一次要跑的綁定裡有 C# 的才呼叫一次(三條路徑——`code-loop check`、修正關卡、規格閘判斷——都經它);`mech_only`、`--skip` 不跑就不清,寫明殘骸等下一次有跑時收。S6 條款、預期值表、〈實務隱患〉資源、〈回退〉、〈審計修正紀錄〉開審前排乾那段一起改(那段原本寫「在 `code-loop check` 的綁定測試路徑呼叫一次」)。
- ④1:〈實務隱患〉「容器或遠端」「自帶 `--results-directory`」兩條:寫明說明文字是本篇在 `_choice_cs_no_result` 的文字之外**另加**的兩句(選擇點那批的 `_CHOICE_NO_RESULT_HEAD` 沒有「容器或遠端」、對 `--results-directory` 只列為可能原因),並寫明加在哪個說明裡。
- ④2:〈現況〉那列寫全 `run_env` 的五個變數;〈實務隱患〉補一條「關掉編譯器伺服器與節點重用讓建置變慢,單支 180 秒、整套 600 秒逾時可能先到」,處理寫成:沿用五個(跟選擇點那批一致,理由是多專案並行建置互踩),逾時照既有判法記沒跑完。開檔核對 180、600 兩個數字的常數名再寫。
- ④3:PRIOR-ART 補一句:選擇點那批已有 `_CHOICE_TREAT_NO_TESTS_HINT`(`_ChoiceCsRun.base_red` 用),本篇的提醒重用這個常數,不另寫一套文字。S8 跟著寫。
- ④4:〈不做〉`guard kill` 那條補受影響範圍:只有用內建骨架或照 S2 改過指令的專案;設定裡自訂指令還帶尾巴的專案不受影響。

## 升成正式題(不改,交第一輪席位)

- O1(③5):範圍 1 寫「整套借選擇點那批的 `_ChoiceCsRun.run`」,但那個函式自己用 `lumos-trx-` 前綴建結果夾、自己讀結果並刪夾、`_kill_run` 帶的 `keep_re` 是語言表 C# 列的 `\): error `、沒有 `started` 參數(主線 `_run_bound_tests` 靠 `started` 在出錯時收掉整批子程序群組),而且建構要 `(row, deadline, scratch, wt)`、`row` 靠 `_choice_run_row`。跟本篇「`_one` 建夾、自訂前綴常數、`keep_re` 用 `_ran_evidence_re`、只解析一次」互相打架。判:擴充 `_ChoiceCsRun.run`(補 `started`、前綴、`keep_re` 選填參數並列為依賴項的修改),還是不借 `run`、只借語言表 `run_env` 與讀結果那幾個函式、`_one` 自己用 `_kill_run(extra_env=…)` 與自己的前綴建夾?哪個跟總綱〈要人裁〉第十二項「沿用選擇點那批的跑法」相容?

## 審計修正紀錄

〈審計修正紀錄〉加一段「r1 前掃(2026-12-07)」:逐條一行(編號+改了什麼);②5 寫「兄弟計劃 [[Projects/CSharp測試比對_計劃]] 兩處仍寫本篇擴 `_lint_new_clean_stale`,那份暫停待人裁,不改」;③5 寫「升成正式題 O1 交第一輪」。

## 交回前自查

`python3.14 scripts/lumos lint Projects/CSharp綁定測試讀結果檔_計劃`(0 問題)、`python3.14 scripts/lumos spec-gate Projects/CSharp綁定測試讀結果檔_計劃`(rc0)、`python3.14 scripts/lumos refcheck docs/lumos-toolchain-knowledge/Projects/CSharp綁定測試讀結果檔_計劃.md --repo .`、`python3.14 scripts/lumos prose-lint docs/lumos-toolchain-knowledge/Projects/CSharp綁定測試讀結果檔_計劃.md`;全文搜 `_LINT_WT_REG`、`extra.reasons`、`strict_utf8`,只准留在〈審計修正紀錄〉。交回列:每條改了哪幾處;語意類每條的改前→改後(各一兩句);預期值表新增與改動的列;照程式做不到而改寫的地方與理由;計劃總行數、條款數、預期值表列數。
