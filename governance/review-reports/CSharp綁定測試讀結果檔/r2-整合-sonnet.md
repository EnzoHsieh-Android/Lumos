severity: minor

鏡頭:整合與證據。我把 `_bound_tests_check` 的三個呼叫端、`_spec_gate_judge_items` 的全部呼叫點、`guard kill`、治理帳事件、`_SKELETON_RUN_CMD`、`fix_hint` 和圖譜落點都對過程式碼。主線 `scripts/lumos` 從 `c555d354e` 到現在,在這些函式上沒有改動,計劃〈現況〉的讀碼宣稱大致成立。選擇點那批的函式是在 `cdd0f361d` 驗的:`_choice_trx_read`、`_choice_cs_bound_hit`、`_choice_cs_no_result`、`_test_ref_method`、`_choice_trx_limit_note`、`_CHOICE_TRX_NOT_FAILED`、`_CHOICE_LANGS` C# 列的 `run_env`、`_kill_run` 的 `extra_env`、`_CHOICE_MERGE_FILE_MAX`、`_CHOICE_MERGE_TOTAL_MAX`、`_CHOICE_NO_RESULT_HEAD`,簽名和語意都對得上。下面的 finding 都是「讀者或閘跟著變、計劃沒寫或寫錯」。

1. 〈通用那句「設定檔在 `test.run_cmd`」只在有非 C# 或 `no-trx` 時印〉沒有資料通道
severity: minor
blocking: 否 — 實作者得自己發明欄位,S10 的測試仍可寫;不會做出壞系統。
引句:「只在有非 C# 的證不出、或 C# 的原因碼有 `no-trx` 時印;其餘 C# 原因的修法已在說明裡(S10)」
file: `scripts/lumos:79125-79127` 的 `unfilterable` 回傳只有 `reason`,而且 `reason` 只含 `_bad[0]`。
file: `scripts/lumos:89705-89719` 的 `_cl_say_bound` 與 `scripts/lumos:79244-79257` 的 `cmd_bound_tests` 只拿得到 `bt` 字典。
- 計劃只說 `_bound_tests_check` 的回傳多一個 `hints`,沒說 `cs_reasons` 或「有沒有非 C# 的證不出」要放進回傳字典。
- 兩個呼叫端因此判不出該不該印那一句。
- 同批有多條證不出時,`reason` 只放第一條,條件更判不準。

2. 〈`_spec_gate_judge_items` 的讀者清單漏了推送前 `spec-gate --push-check`〉
severity: minor
blocking: 否 — 行為會跟著函式一起變,只是清單不全,S10 沒涵蓋這條路徑。
引句:「規格閘條款、相依回歸與修正關卡第 4 項都經它」
file: `scripts/lumos:17833`(`_spec_gate_push_check` 內)。
- 這條路每次推送都會重跑風險低計劃留痕裡的 C# 測試,並用 `why` 決定要不要自動記逃逸(`scripts/lumos:17837-17848`)。
- 新增的 C# 弱證據說明(`no-reader`、`no-trx`、`over-limit`)不在 `_ENV_MISSING_WHYS`,會被當成「真的洞」記逃逸。
- 舊的固定句也不在 `_ENV_MISSING_WHYS`,所以這點不是新的退步,但計劃既然逐個列讀者,就該列這條,並判一次這些新原因要不要算環境問題。

3. 〈修正關卡的 `unfilterable` 事件落在隔離工作樹的帳裡,不會進消費專案的治理帳〉
severity: minor
blocking: 否 — 只影響到期重看與 RETIRE-IF 的量測完整度,不影響閘本身的判定。
引句:「記 `unfilterable` 那筆時,`_bound_tests_log` 加可選參數 `extra=None`」
file: `scripts/lumos:24837` 是 `_bound_tests_check(tree, …)`,`tree` 是 `_isolated_worktree` 建的樹。
file: `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md` 的 WHY 行明寫「修正關卡在自己建的隔離工作樹裡呼叫 `_bound_tests_check`(帳與測試快取落在樹裡、跟著刪)」。
- 計劃把修正關卡當成會記帳的呼叫端之一,〈到期重看〉的量法也據此數 `cs_reasons`。
- 實際上修正關卡寫的帳會跟工作樹一起被刪,量法永遠看不到。
- 偏偏〈實務隱患〉說修正關卡「每次都是冷建置」最容易撞逾時,最該量的那條路徑反而沒有數據。
- 計劃要嘛承認這個盲區,要嘛讓修正關卡把事件寫回主工作目錄的帳。

4. 〈修正關卡第 5 項把 `reason` 截成 200 字,C# 的修法會被砍掉〉
severity: minor
blocking: 否 — 說明被截,不影響判定;會讓 S10 的目的在這條路徑落空。
引句:「C# 列改印判定表給的說明(含原因碼對應的修法)」
file: `scripts/lumos:24851`:`fail("bound-tests", f"{st5}:{str(bt.get('reason') or '')[:200]}")`。
- `reason` 組法是 `"無法確認測試真的跑過:" + _bad[0]`。
- 我用 python 算過,`_choice_cs_no_result` 的 `no-trx` 基底文字加前綴已有 159 字,加上 `unfilterable:` 前綴是 172 字。
- 判定表接在後面的修法句(教人拿掉 `--logger`、`--results-directory`、容器或遠端那句)幾乎全落在 200 字之外。
- S10 的測試只驗 `cmd_bound_tests`、`code-loop check` 和規格閘,沒驗修正關卡第 5 項。

5. 〈`cs_reasons` 的鍵(相對平台根)沒定義怎麼算〉
severity: minor
blocking: 否 — 實作者可自行處理,但漏掉就會在 `unfilterable` 路徑上丟例外。
引句:「平台根是相對 repo 的路徑、用 `/` 分隔,等於 repo 根時寫 `.`」
file: `scripts/lumos:6564`:多平台的 `root` 是 `(repo_root / root_str).resolve()`;legacy 模式的 `root` 是未 resolve 的 `repo_root`(`scripts/lumos:6549`)。
- 呼叫端傳進來的 `repo_root` 未必 resolve,例如 repo 放在符號連結底下。
- 平台根也可能設在 repo 外,如 `"root": "../shared-tests"`。
- 這兩種情況下 `Path.relative_to` 都會丟 `ValueError`,而這段新碼就在 `unfilterable` 擋下之後、記帳之前,沒有 try。
- 修正關卡的 `cmd_loop_fix_check` 自己就處理了「平台根在樹外」(`scripts/lumos:24727-24731`),這份計劃沒有對應的規則。

6. 〈S7 說「工作執行緒裡不再呼叫 `_secev_tq()`」,但借來的 `_choice_trx_read` 自己會呼叫它〉
severity: minor
blocking: 否 — 前置檢查先載入配套後,工作裡再呼叫只走快路徑,實際沒有並行重載;只是文字宣稱不成立。
引句:「結果傳給各工作,工作執行緒裡不再呼叫 `_secev_tq()`(S7)」
file: `cdd0f361d:scripts/lumos`(選擇點那批)的 `_choice_trx_read` 第一行就是 `depth = getattr(_secev_tq(), "JUNIT_MAX_DEPTH", None)`。
- 計劃規定 `_one` 在工作執行緒裡用 `_choice_trx_read` 讀,而且不改它。
- 所以正常路徑每個工作都會呼叫 `_secev_tq()`。
- 預期值表 S7 第二列只在配套載不到、不讀結果夾的情境下才成立。
- 若有人照範圍 1 那句寫「正常情況也只呼叫一次」的計數斷言,會寫出紅的測試。
- 宣稱應限縮成「配套不在時工作不讀」,或承認是前置檢查先載入、讓工作裡的呼叫走快路徑。

7. 〈範圍 2 的圖譜舊文字清單不全〉
severity: minor
blocking: 否 — 漏改的是敘述,會讓下一個讀者讀到對 C# 已不成立的規則。
引句:「綁定測試舊文字同步改:`Systems/bound-tests-gate` 講跑過證據(`_RAN_EVIDENCE`)、dotnet 尾巴、」
file: `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md` 有一條 KEY:「整套跑(run_cmd 沒有 {method})那條路也驗證據…★天花板:整套跑只證得出『有測試跑過』,證不出『你綁的那一支跑過』★」。
- 這份計劃的〈整套跑〉明寫改成「綁的那支要有命中且通過才綠」,對 C# 這條天花板已不成立。
- 範圍 2 只列了三行 KEY,沒列這一條。
- 同一篇的「證據行不得被輸出截斷砍掉(`keep_re`)」那條,對 C# 也從「保住證據行」變成「只保摘要給人看」,同樣沒列。

8. 〈「文件寫一句舊設定怎麼改」沒有落點也沒有條款〉
severity: minor
blocking: 否 — 承諾沒有人負責兌現,舊設定的消費專案收不到指引。
引句:「處理:文件寫一句舊設定怎麼改;閘看到自訂指令含 `TreatNoTestsAsError` 時印一行提醒」
- 範圍 2 沒指到哪一篇「文件」,也沒有 `[test:]` 或 `[manual:]` 綁它。
- S8 只管提醒那一行。
- 〈回退〉另有一句「回退那次的說明加一句請各專案加回尾巴」,同樣沒落點。
- 這是給消費專案的指引,但工具鏈沒有消費專案名冊,不寫出落點就不會有人寫。

9. 〈RETIRE-IF 只抽 `unfilterable`,看不到新增的「非 Passed 就判紅」的誤擋〉
severity: minor
blocking: 否 — 撤除條件的量測有盲區,不影響閘的判定。
引句:「從接上的 C# 消費專案治理帳抽 C# 綁定測試的 `unfilterable` 事件」
- 判定表第 2 列是新的判紅路徑,命中的筆不是 Passed 也不是 NotExecuted 就紅,即使結束碼是 0。
- 它記成 `red-blocked`/`red-advisory`,不帶 `lang` 或 `cs_reasons`(`scripts/lumos:79090-79092`)。
- 逾時紅同理。
- 這兩種可能的誤擋不在 RETIRE-IF 的樣本裡,「誤擋多於真擋」只能看到 `unfilterable` 那一半。
- 事件也沒存綁定名與指令,人要「逐筆判是不是其實跑過且通過」得回頭重跑,計劃沒說憑什麼判。

圖譜鏡頭(固定席節點):
- `Systems/bound-tests-gate` 的 ★INVARIANT★(證不出跑過、紅、懸空一律擋)不影響。讀結果檔只是換證據來源,`unfilterable` 與 `red` 仍走同一條擋路徑,`t_bound_tests_g` 綁的判定沒有被改弱。
- `Systems/guard-kill` 的兩條合約不影響。計劃不動 `guard kill`,只在〈不做〉承認拿掉尾巴後基準 rc=0 會判存活而不是沒跑到。這是一個已寫明、有 REVISIT 的行為變化,但沒有任何測試釘住它。

〈實務隱患〉逐類判斷:
- 金流、對外送出、不可逆:排除理由成立。新增的只有讀結果檔和寫自己的暫存夾,殘骸由一天後的清理收。
- 併發:`mkdtemp` 各自唯一,同前綴清理只刪超過一天的夾,不互刪。同時跑時經 `_BtProcs` 收孤兒,主線 `_one` 已有 `started=procs`。無新增隱患。
- 資安與秘密:結果檔含測試輸出,可能帶機密字串。`mkdtemp` 預設 0700,殘骸最多留一天,風險低。`_choice_trx_read` 拒收 DTD 並有大小與深度上限,沒有 XXE 與記憶體問題。
- 版本錯位(舊版 lumos 配新設定、新版配舊設定):〈實務隱患〉「消費專案行為會變」和〈回退〉遺留設定兩處已想到,再加上 finding 8 的落點缺口。
- 預設 profile:`load_platforms` 在沒設 `test_profile` 時預設 `csharp-xunit`(`scripts/lumos:6544`),所以讀結果檔的判定會套到所有沒設 profile 的舊式專案。這些專案本來就會被 `Passed:` 判成證不出,結果相同,但事件的 `lang: "csharp"` 會標錯語言,污染 RETIRE-IF 樣本。

總結:最嚴重 severity 為 minor,共 9 條,blocking 共 0 條。
