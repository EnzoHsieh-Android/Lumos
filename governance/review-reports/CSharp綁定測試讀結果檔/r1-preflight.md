# 設計審首輪前掃報告:CSharp綁定測試讀結果檔_計劃

只讀,沒有改任何檔。「主線」指 l3 工作樹的 `scripts/lumos`。我也確認它自 c555d354e 以來,和本計劃有關的函式都沒變。「選擇點那批」指 l2b 的 `cdd0f361d:scripts/lumos`。

## ① 未定義的詞

1. **「讀取配套沒部署」跟「沒有結果檔」靠什麼區分,計劃沒定義**
   - 計劃原句:「`_choice_trx_read` 依賴 `_secev_tq()` 的 test_quality 配套(取巢狀深度上限),載不到時回空;這時說明要講「結果檔讀取配套沒部署」,原因另給 `no-reader`,不混成 `no-trx`(S7)。」
   - 問題:配套載不到時,`_choice_trx_read` 提早回傳的字典,跟「資料夾裡真的沒有 .trx」回傳的字典完全相同(files 為 0、rows 為空、limits 為 {})。呼叫端分不出 `no-reader` 和 `no-trx`。計劃沒寫要另外呼叫 `_secev_tq()` 判斷。
   - 佐證:`git show cdd0f361d:scripts/lumos` 的 `_choice_trx_read`,內有 `depth = getattr(_secev_tq(), "JUNIT_MAX_DEPTH", None)`,不是 int 就 `return out`。主線的 `_secev_tq`(`scripts/lumos:9150`)在配套缺檔時回 None。
   - 建議改法:明寫判定法,例如先 `getattr(_secev_tq(), "JUNIT_MAX_DEPTH")` 不是 int 才算 `no-reader`,再讀結果夾。S7 的預期值表也要寫成這個判定。
   - 類別:存在類。核心裁定:否(但牽涉 S5、S7)。

2. **四個原因代碼怎麼從現有回傳值算出來,計劃沒定義**
   - 計劃原句:「`no-trx`(一份可讀的結果檔都沒有)、`over-limit`(碰到上限)、`not-executed`(有結果但綁的那支沒被執行)、`no-reader`(讀取配套沒部署)」
   - 問題:有三件事沒寫。
     - 原因代碼怎麼傳到 `_bound_tests_check`。`_ran_evidence_check` 只回 `(bool, str)`,`_run_bound_tests` 的結果元組是 `(node, plat, method, verdict, detail, secs)`,兩邊都沒有原因欄。
     - 優先順序。9MB 單檔超限時 files 為 0,同時符合 `no-trx` 和 `over-limit`。「有結果檔但全是 NotExecuted」時,`_choice_cs_no_result` 判為「沒有結果」,但計劃把它歸 `not-executed`。
     - 計數單位。同一次跑被多條綁定共用時,`reasons` 是按次數數,還是按綁定數。
   - 佐證:主線 `_run_bound_tests`(`scripts/lumos:78684`)的 `results.append((node, plat, method, "unproven", fix, secs))`。選擇點那批 `_choice_cs_no_result` 只回字串。
   - 建議改法:在〈介面怎麼改〉補一條,寫明原因碼的產生處、傳遞欄位(例如 `detail` 前綴或第 7 欄)、優先序(`no-reader` 先於 `over-limit`,再 `no-trx`,再 `not-executed`),以及按綁定數計數。
   - 類別:存在類。核心裁定:否(牽涉 S5 與「不新造 `unproven` 事件」的設計審 r2 決定)。

3. **「結果檔旗標」沒有鍵名**
   - 計劃原句:「`_RAN_EVIDENCE["csharp-xunit"]` 那一列保留(…),改成帶一個結果檔旗標」
   - 問題:鍵名沒定。前綴常數明寫「名字照實作定」,但這個旗標沒有這句。`_ran_evidence_check` 的分支與測試都依賴它。
   - 建議改法:給具名鍵,例如 `"reads_trx": True`,並寫進 S2、S5 的斷言。
   - 類別:存在類。

4. **`strict_utf8` 被誤列為讀結果檔的機制**
   - 計劃原句:「`strict_utf8` 是嚴格解碼」(〈現況〉第一列,放在「讀 C# 結果檔」那一列)
   - 問題:`strict_utf8` 是 `_CHOICE_LANGS["csharp"]` 的欄位,管的是掃描原始碼檔的解碼(「解不了的位元組不換成替代字元」)。`_choice_trx_read` 用 `parser.feed(q.read_bytes())`,沒用到它。計劃後文也沒再用,屬於懸空的詞。
   - 佐證:`git show cdd0f361d:scripts/lumos` 的 `_CHOICE_LANGS["csharp"]`(`"strict_utf8": True, # C# 編譯器吃得下 Big5、UTF-16…`)。
   - 建議改法:從該列刪掉。
   - 類別:語意類。

5. **RETIRE-IF 要的資訊事件裡沒有**
   - 計劃原句:「`no-trx` 裡新測試平台的專案去重後達 2 個 → 開計劃替它寫專屬內建指令;同一個專案連續 4 次推送被 `no-trx` 擋」
   - 問題:事件只帶 `{"lang","reasons":{計數}}`。沒有專案識別,也無法區分「新測試平台」和其他原因造成的 `no-trx`(篩選對不到、自帶 logger 等),同樣沒有推送序。「去重」「連續 4 次」量不出來。
   - 建議改法:事件加上平台根或專案鍵,以及「是否認得為 MTP」的旗標。否則 RETIRE-IF 改成只能量的條件,例如 `no-trx` 總次數。
   - 類別:語意類。

6. **`extra` 在帳上的位置,計劃三處說法不一致**
   - 計劃原句:「`_bound_tests_log` 加可選參數 `extra=None`(同既有 `secs`、`calc_secs` 的可選欄位寫法)」
   - 問題:
     - 主線 `_bound_tests_log`(`scripts/lumos:78232`)的 `secs` 和 `calc_secs` 是直接寫進頂層欄位。
     - `_gate_event_build`(`scripts/lumos:1622`)的 `extra` 卻是 `ev.update(extra)`,會攤平成頂層。
     - 計劃 S5 和 RETIRE-IF 寫 `extra.reasons`(巢狀),〈到期重看〉第一行卻寫「`reasons` 欄位」(頂層)。
   - 三種讀法,帳上的欄位位置都不同,到期重看的量法會對不上。
   - 建議改法:二選一並寫進 S5。若採攤平,把計劃裡所有 `extra.reasons` 改成 `reasons`。若採巢狀,就要明寫 `_rec["extra"] = extra`。
   - 類別:存在類。核心裁定:否(牽涉「不新造 `unproven` 事件」的設計審 r2 決定)。

## ② 壞引用

1. **`_LINT_WT_REG` 能刪結果夾、SIGTERM 能收,這個說法對不上主線**
   - 計劃原句:「結果夾登記進既有收尾登記 `_LINT_WT_REG`,跑完(含逾時與例外)在 `finally` 刪、SIGTERM 由收尾登記刪」
   - 問題:這是引用兄弟計劃寫法時遺漏了前提。對不上的地方有四個。
     - `_LINT_WT_REG` 平常是 None,只有 `_lint_wt_begin` 進工作樹模式才建。`_run_bound_tests` 與 `_bound_tests_check` 不在這個模式,登記會是空動作。
     - SIGTERM 處理器只在 `_lint_wt_begin(handler=True)` 才裝。`_lint_wt_on_term` 還會印 lint 專屬訊息並 `os._exit(3)`。
     - `temps` 集合收的是檔案,`_lint_wt_reap` 用 `os.unlink`。對資料夾會丟 OSError 並被吞掉,不會刪。
     - `work` 是單槽,但〈實務隱患〉明寫「每個工作各一個結果夾」,而且 `_bound_tests_parallel` 會平行跑,單槽放不下。
   - 兄弟計劃 CSharp測試比對_計劃 範圍 2〈暫存與中斷〉已寫「SIGTERM 只有自己開工作樹模式時保證刪」,本篇沒有這個但書。
   - 佐證:`scripts/lumos:45255`(`_LINT_WT_REG = None`)、`:45621-45703`(`_lint_wt_begin`、`_lint_wt_reap`、`_lint_wt_on_term`)、`:78736`(`_bound_tests_parallel`)。
   - 建議改法:S6 的「收到 SIGTERM 後結果夾應被刪」要換成有依據的機制,例如自己裝處理器,或讓 SIGTERM 只靠一天後的 sweep 收並降低條款。至少要拿掉「登記進 `_LINT_WT_REG`」或明寫用哪個槽、怎麼刪資料夾。
   - 類別:語意類。

2. **摘要說只用到〈要人裁〉七、十二、十三,內文另外還引了十七和十八**
   - 計劃原句:「本篇用到的是七、十二、十三;都是編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核」
   - 問題:〈落地順序〉引了「第十七項」,〈回退〉引了「第十八項」。摘要漏列。
   - 佐證:總綱 CSharp測試守衛_計劃 的〈要人裁〉第 17、18 項存在,內容對得上(十七是落地前提,十八是 `TEST_METHOD_RE` 保留)。
   - 建議改法:摘要改成「七、十二、十三、十七、十八」。
   - 類別:存在類。

3. **〈用詞與出處〉說本稿引到的工作編號,實際內文沒引到**
   - 計劃原句:「本稿引到的有工作八、十、十三、十七、十九、二十二、三十五、三十六,以及這次量收窄的工作五十一」
   - 問題:內文實際只引工作十、十三、十七,另有〈用詞〉自己舉的例子(三十六)和前稿(三十八)。八、十九、二十二、三十五、五十一(量收窄)是比對那份的依據,從兄弟計劃抄過來沒改。卷證 `evidence/` 的 w35、w36、w51-narrow 也跟本篇的依據無關。
   - 建議改法:改成「十、十三、十七(以及前稿說明的三十八)」,卷證只列 w17。
   - 類別:存在類。

4. **〈實務隱患〉前三條「已排除」有抄自比對計劃的殘留**
   - 計劃原句:「已排除:不可逆:新增的比對與讀結果檔沒有,只讀 git 物件、寫自己的暫存夾,正常結束、例外與 SIGTERM 都刪」(同樣「新增的比對與讀結果檔」也出現在「金流」「對外送出」兩條)
   - 問題:本篇沒有「比對」,也不讀 git 物件。它跑測試、讀 .trx、寫結果夾。其中「SIGTERM 都刪」又是 ②-1 那個站不住的宣稱。
   - 建議改法:改寫成本篇自己的事實(不碰 git 物件,寫的是結果夾),SIGTERM 那句跟著 ②-1 的結論改。
   - 類別:語意類。

5. **兄弟計劃還寫著本篇「仍是擴充 `_lint_new_clean_stale`」,已過期**
   - 佐證:CSharp測試比對_計劃 第 292 行和第 843 行,都說讀結果檔那份「現在的寫法仍是擴充 `_lint_new_clean_stale`」,但本篇最新提交 `fb2240755` 已改呼叫 `_isolated_worktree_sweep`。
   - 建議改法:這是兄弟計劃要改,但審查本篇時要連動。本篇〈審計修正紀錄〉可加一句,提醒兄弟那兩行待同步。
   - 類別:存在類。

6. **[[Projects/CSharp選擇點回指_計劃]] 在 l3 沒有這篇筆記**
   - 問題:frontmatter `related` 和內文多處連結它,但 l3 的 `git ls-tree` 找不到。它只在 l2b `cdd0f361d` 有,檔名是 `Projects/CSharp選擇點回指_計劃.md`。在 l3 這條分支上 `lumos lint` 可能報斷鏈。兄弟兩份同樣有這個問題。
   - 建議改法:靠〈落地順序〉說明前提即可,但要確認 lint 規則是否容許。
   - 類別:存在類,低風險。

7. **參考網址有兩處疑似筆誤,離線無法驗證**
   - 計劃原句:「https://learn.microsoft.com/en-us/dotnet/Core/tools/dotnet-vstest」與「https://learn.microsoft.com/da-dk/dotnet/core/tools/dotnet-test-mtp」
   - 問題:前一個路徑有大寫 `Core`,後一個語系是 `da-dk`,跟同表其他列用的 `en-us/dotnet/core/…` 不一致。這些可能是從別處複製貼上的,我無法連網確認。
   - 建議改法:統一成 `en-us` 小寫路徑,並重開一次確認。
   - 類別:存在類,低風險。

已逐項核對、沒有問題的引用:
- 〈要人裁〉第七、十二、十三、十七、十八項的內容。
- 兄弟計劃的條款對照:S1←S27、S2←S28、S3←S29、S4←S39、S5←S40、S6←S46、S7←S51、S8←S52、S9←S32。比對計劃的 S40、S29、設計審 r3 架構對齊席(組五 A1)、〈用詞與出處〉原型版本。屬性共用清單的 S1、S2、〈回退〉、〈落地順序〉第一行 REVISIT。
- 卷證 `evidence/w17/files/lib/11-displayname-by-method`、`11-nested-deeper-theory` 存在。lib 底下 55 個資料夾、88 份 .trx 重數吻合。
- `Systems/bound-tests-gate` 的三行 KEY(第 27、29、33 行)、`Verification/2026-09-09_接入靜默失效七項落地` 第 81 行、`Projects/消費專案接入靜默失效_計劃` 第 32 行,都有 TreatNoTestsAsError 的敘述。
- `_SKELETON_RUN_CMD` 上方註解(主線 `scripts/lumos:38754`)的實際字句是「尾巴那段 runsettings 不能省」,計劃寫「尾巴不能省」,是意譯。

## ③ 範圍自相矛盾

1. **`_ran_evidence_check` 讀「結果夾」,跟結果夾「只解析一次、跑完就刪」互相矛盾**
   - 計劃原句:「`_ran_evidence_check` 加收方法名與結果夾兩個參數,**預設 None**(…);帶結果檔旗標的列改讀結果夾」,又寫「同一個 `(root, cmd)` 去重時共用同一次跑與同一個結果夾,**結果夾只解析一次**,結果給所有共用它的綁定(不在 `results` 迴圈裡每條綁定各讀一次;S6)」。
   - 問題:主線 `_ran_evidence_check` 在 `_run_bound_tests` 的 `results` 迴圈裡,逐條綁定呼叫(`scripts/lumos:78778`)。若它收的是資料夾路徑,就是每條綁定各讀一次,違反 S6。而資料夾在 `_one` 的 `finally` 已經刪了,迴圈裡根本讀不到。介面應該收「已解析的結果」,不是結果夾。
   - 建議改法:把參數改成「已解析的結果(`_choice_trx_read` 的回傳)」,在 `_one` 內讀完再刪夾。S6 的「只解析一次」改成可驗的斷言。
   - 類別:語意類。核心裁定:否。

2. **〈回退〉漏列本篇新增的清理呼叫與前綴常數**
   - 計劃原句:「拿掉 `_ran_evidence_check` 的兩個新參數、`_run_bound_tests` 的結果夾、`_bound_tests_log` 的 `extra` 與 C# 列的結果檔版說明」
   - 問題:範圍 1 新增了 `_BOUND_CS_RESULT_PREFIX` 常數,以及 `code-loop check` 路徑上的 `_isolated_worktree_sweep(repo, _BOUND_CS_RESULT_PREFIX)` 呼叫,回退第 2 項都沒列。比對計劃的〈回退〉(第 689、713、724 行)已寫明「各退各的呼叫與前綴常數」,本篇卻沒有。〈依據來源〉那一列也寫「回退逐項列連帶物」。
   - 建議改法:回退第 2 項補上「拿掉 `_BOUND_CS_RESULT_PREFIX` 與 `code-loop check` 那一處 sweep 呼叫」。
   - 類別:存在類。

3. **殘骸清理的呼叫點(只有 `code-loop check` 一處)與結果夾的產生點(三處)不一致**
   - 計劃原句:「在 `code-loop check` 的綁定測試路徑呼叫一次(S6)」
   - 問題:主線建出結果夾的路徑有三條。
     - `_bound_tests_check`:被 `_codeloop_guard_verdict`(`scripts/lumos:88591`、`:88621`)和 `cmd_bound_tests`(`:79202`)呼叫。
     - 修正關卡:`scripts/lumos:24837`,在隔離工作樹裡呼叫。
     - 規格閘:`_spec_gate_judge_items`(`:16644`)。
   - 計劃只在 `code-loop check` 清殘骸,其餘路徑被 SIGKILL 的殘骸要等下次 `code-loop check` 才收。另外 `_codeloop_guard_verdict` 在 tier=high 時會再跑一次 `_bound_tests_check`,「呼叫一次」的語意不清。`mech_only` 或 `--skip` 時整段不跑,也不會清。
   - 建議改法:寫明 sweep 放在哪一層。放進 `_run_bound_tests` 開頭,三條路徑都涵蓋。或寫明只有 `code-loop check` 清,其他路徑殘骸靠它收。S6 的預期值表也要補。
   - 類別:語意類。

4. **讀者清單漏了第三個 `_bound_tests_check` 呼叫端和 `_ran_count`**
   - 計劃原句:「`_bound_tests_check`(決定跳不跳過濾冒煙;`cmd_bound_tests` 與 `_codeloop_guard_verdict` 經它);`_run_bound_tests` 的呼叫端只有規格閘判斷(`_spec_gate_judge_items`)與 `_bound_tests_check`」
   - 問題:`_run_bound_tests` 的呼叫端這句查證屬實(`:16644`、`:79064`)。但 `_bound_tests_check` 的呼叫端除了 `cmd_bound_tests` 和 `_codeloop_guard_verdict`,還有修正關卡 `scripts/lumos:24837`。它在隔離工作樹裡跑,結果夾位置和清理都要考慮。另外 `_ran_count`(`:78433`)也讀 `_RAN_EVIDENCE`,清單沒提。
   - 建議改法:讀者清單補這兩處,並確認 `_RAN_EVIDENCE` 的 C# 列加旗標時 `_ran_count` 不受影響。實際看它讀的是 `count_re`,C# 沒這個鍵,應無影響。
   - 類別:存在類。

5. **「借 `_ChoiceCsRun.run`」與「`_one` 建結果夾」「前綴常數」「keep_re」三處互相打架**
   - 計劃原句:「`_run_bound_tests` 的 `_one` 工作者建結果夾(整套借選擇點那批的 `_ChoiceCsRun.run`)」;「`re` 鍵保留給 `_ran_evidence_re` 當保尾巴的樣式(`_kill_run` 的 `keep_re`)用」;「結果夾前綴給具名常數 `_BOUND_CS_RESULT_PREFIX`(…值不得是別的既有前綴的開頭、也不得以別的既有前綴開頭)」
   - 問題:選擇點那批的 `_ChoiceCsRun.run` 已經做了好幾件事。
     - 自己用 `tempfile.mkdtemp(prefix="lumos-trx-", …)` 建結果夾,前綴寫死。
     - 自己讀結果、自己在 `finally` 刪。
     - 呼叫 `_kill_run(cmd, cwd, timeout, keep_re=self.row["keep_re"], extra_env=env)`。語言表 C# 列的 `keep_re` 是 `\): error `(編譯錯誤行),不是 `_ran_evidence_re` 給的 `Passed:`。
     - 沒有 `started` 參數。主線 `_run_bound_tests` 靠 `started=procs`(`_BtProcs`)在平行跑出錯時收掉整批子程序群組(`:78734`)。借用 `run` 會失去這個收尾,出錯或 Ctrl-C 時留下孤兒程序。
     - 建構需要 `(row, deadline, scratch, wt)`,而 `row` 要靠 `_choice_run_row`(需 `choice_run` 旗標與 `_platform_declares`)取得,依賴項清單沒列這些。
   - 這幾件事讓「`_one` 建夾、登記、`finally` 刪」「自訂前綴常數」「`keep_re` 用 `_ran_evidence_re`」都做不到。除非改 `run`,但計劃沒寫要改它。若前綴常數就沿用 `lumos-trx-`,它又正好是「別的既有前綴」,違反計劃自己的限制,也會掃到 choice-kill 沒帶 scratch 時的殘骸。
   - 佐證:`git show cdd0f361d:scripts/lumos` 的 `_ChoiceCsRun.run`、`_choice_run_row`、語言表 C# 列 `"keep_re": r"\): error "`。主線 `_run_bound_tests` 的 `_one`(`:78732`)。
   - 建議改法:二選一並寫明。
     - 擴充 `_ChoiceCsRun.run`,補 `started`、前綴、keep_re 三個可選參數,並把它列為依賴項的修改。
     - 或不借 `run`,只借語言表的 `run_env`、`_choice_trx_read`、`_choice_cs_bound_hit`、`_choice_cs_no_result`,`_one` 自己用 `_kill_run(extra_env=…)` 和 `mkdtemp(prefix=_BOUND_CS_RESULT_PREFIX)`。
   - 類別:語意類。**核心裁定**(牽涉〈要人裁〉第十二項「沿用選擇點那批的跑法」的實作範圍)。

## ④ 機械宣稱驗語意

查證屬實(都已開檔讀過):
- **`_bound_tests_check` 決定跳過濾冒煙**:`if _RAN_EVIDENCE.get(_pe.get("profile_name") or ""): continue`(`scripts/lumos:79111`),只看這一列在不在。
- **寫死的說明句**:`_bad = ["這一支跑完回成功,但它自己的輸出裡看不到有跑過任何測試(%s [%s])。%s" …]`(`:79102`),原句屬實。
- **`_run_bound_tests` 的去重**:鍵是 `(root, cmd)`(`:78724`),`_one` 取 `jobs[key]`(`:78732`)。
- **`_choice_trx_read` 的上限**:`_CHOICE_MERGE_FILE_MAX`=8MB、`_CHOICE_MERGE_TOTAL_MAX`=64MB,超限檔當沒有並記入 `limits`;DTD 拒收、深度取 `JUNIT_MAX_DEPTH`、筆數取 `_SECEV_FACTS_MAX`。主線也有這兩個常數(`:29840`)和 `_SECEV_FACTS_MAX`(`:8872`)。
- **`_choice_cs_no_result` 的同名處理**:`(all if ncls >= 2 else any)(oc != "NotExecuted" for oc in mine)` 對上計劃「要全部執行過才算」。整套跑時 `bound=None`,`ran>0` 就回空字串。
- **`_choice_trx_limit_note`**:輸出含「結果檔超過上限沒讀」,S4 要的「結果檔超過上限」字樣成立。
- **`_isolated_worktree_sweep`**:掃系統暫存區同前綴的資料夾、超過 `_ISOLATED_WT_STALE_SEC`(86400,一天)、跳過帶 `.lumos-keep` 標記的、有 `wt` 子夾就先 `worktree remove`,再 rmtree 並 prune。計劃描述正確。`_FIX_CHECK_PREFIX = "lumos-fixcheck-"`(`:24233`)存在。
- **`_kill_run`**:主線簽章 `(cmd, cwd, timeout, keep_re=None, started=None, merge=None, keep_max=20)`,沒有 `extra_env`,`extra_env` 確實只在選擇點那批。`guard kill` 走 `_kill_run`(`:29570`)、不經 `_run_bound_tests`,對上。
- **`_bound_tests_log`**:`secs` 和 `calc_secs` 是可選欄位,只在非 None 時才寫進頂層。「可選欄位寫法」屬實,但見 ①-6。
- **`TreatNoTestsAsError` 現況**:`_SKELETON_RUN_CMD["csharp-xunit"]`(`:38757`)和 `_RAN_EVIDENCE["csharp-xunit"]["fix_hint"]`(`:78394`)屬實。

以下是查證後發現語意不符的:

1. **「說明文字點名」的容器遠端、叫人拿掉 `--results-directory`,選擇點那批的說明沒有這些字**
   - 計劃原句:「**綁定測試:測試在容器或遠端跑。** 結果檔不在本機暫存夾,判沒證據。處理:說明文字點名。」「**綁定測試:使用者指令自帶 `--results-directory`。**…處理:說明文字叫人拿掉」
   - 問題:`_CHOICE_NO_RESULT_HEAD` 只列「篩選對不到測試、`run_cmd` 自己帶了 `--logger` 或 `--results-directory`、專案用的是 Microsoft.Testing.Platform、測試主機當掉」。沒有「容器或遠端」,對 `--results-directory` 也只是列為可能原因,沒說「拿掉」。
   - 佐證:`git show cdd0f361d:scripts/lumos` 的 `_CHOICE_NO_RESULT_HEAD`。
   - 建議改法:明寫要在本篇新增的說明句裡補這兩句。或把這兩條處理改成「HEAD 已列」,拿掉「叫人拿掉」「容器」的承諾。
   - 類別:語意類。

2. **`run_env` 帶的不只 trx 兩個變數,耗時副作用沒討論**
   - 計劃原句:「環境變數走語言表 C# 那列的 `run_env`(含 `VSTestLogger=trx`、`VSTestResultsDirectory=<結果夾>`)」
   - 問題:C# 列的 `run_env` 一共五個,另外三個是 `MSBUILDDISABLENODEREUSE=1`、`DOTNET_CLI_USE_MSBUILD_SERVER=0`、`UseSharedCompilation=false`。它們會關掉編譯器伺服器與節點重用,讓每條綁定測試的建置變慢,而綁定測試閘有 180 秒(單支)和 600 秒(整套)的逾時。〈實務隱患〉沒有這個耗時風險,〈現況〉那列也只提兩個。
   - 佐證:`git show cdd0f361d:scripts/lumos` 的語言表 C# 列 `run_env`。
   - 建議改法:〈現況〉列全五個,〈實務隱患〉補一條「建置變慢可能逾時」,或決定只取 trx 兩個變數。
   - 類別:語意類。

3. **TreatNoTestsAsError 提醒已有類似實作,計劃沒說是否重用**
   - 計劃原句:「消費專案自訂的 C# 測試指令含 `TreatNoTestsAsError` 時,綁定測試閘印一行提醒(這個尾巴在多專案方案會假紅、建議拿掉)」
   - 問題:選擇點那批已經有同一件事的實作。`_ChoiceCsRun.base_red` 在 `"TreatNoTestsAsError" in str(run_cmd)` 時加上 `_CHOICE_TREAT_NO_TESTS_HINT`。計劃的 PRIOR-ART 沒提它,可能寫出兩套文字和兩套判斷。
   - 建議改法:PRIOR-ART 補一句,並決定重用該常數或抽共用函式。
   - 類別:語意類,低風險。

4. **`guard kill` 的後果描述有條件沒講**
   - 計劃原句:「拿掉 `TreatNoTestsAsError` 後,`guard kill` 在「篩選選不到」時基準那一次結束碼是 0,會判成存活而不是沒跑到」
   - 問題:`guard kill` 讀的是消費專案設定檔裡的 `run_cmd`,不是內建骨架。只有「新用內建骨架」或「照 S2 改過骨架」的專案才受影響。計劃〈實務隱患〉另一條寫「已經照舊指令寫進設定的專案不會自動改」,兩處描述的受影響對象不同。
   - 建議改法:〈不做〉那條補一句受影響範圍。
   - 類別:語意類,低風險。

## 摘要

| 項 | 命中 |
|---|---|
| ① 未定義的詞 | 6 條(存在類 4,語意類 2) |
| ② 壞引用 | 7 條(存在類 5,語意類 2) |
| ③ 範圍自相矛盾 | 5 條(存在類 2,語意類 3) |
| ④ 機械宣稱驗語意 | 4 條(全為語意類) |

最需要先處理的三條,依影響程度排序:
- ③-5:借 `_ChoiceCsRun.run` 與計劃其他承諾對不上,牽涉核心裁定〈要人裁〉十二。
- ②-1:`_LINT_WT_REG` 收尾說法在主線不成立,S6 的 SIGTERM 斷言寫不出會綠的測試。
- ③-1:`_ran_evidence_check` 讀結果夾與「只解析一次、跑完就刪」互相矛盾。
