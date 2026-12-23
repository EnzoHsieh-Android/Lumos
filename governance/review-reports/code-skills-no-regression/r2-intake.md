# r2 收貨紀錄(code-skills-no-regression)

## 收貨(七席收齊後)

- 七份席報告原樣存檔、都已正規化,引句全數錨定凍結材料。
- 編號對照:正確性 F1–F8 → c1–c8,邊界 F1–F6 → b1–b6,整合 F1–F8 → i1–i8,資源 R1–R3 → r1–r3,通才 F1–F5 → g1–g5,架構對齊 F1 → a1,資安 F1–F4 → s1–s4;共 35 條,major 8(c1、c2、b1、b2、i1、i2、r1、g1),其餘 minor。
- 全折,沒有放行、沒有駁回。架構對齊席判不準的「輸出用裸寫檔」一併改成原子寫入;「自測用自寫跑器」照舊,因為測試總檔就是這個寫法。
- **派工的缺失**:這輪派工詞漏附了「修補鏡頭」那一段(產派工詞的腳本抓錯段落),七席沒有被要求回答修補三問。各席仍看完整快照。修補因果由編排者拿兩版程式對照,寫在下面;下一輪的派工詞會補上並先確認內容。

## 重現表

重現命令:這輪被審的程式(402de1354)配修後的 `governance/eval/skills-no-regression/selftest.py`,22 支紅;輸出在 `r2-repro.txt`。標「讀碼」的是看原始碼或文件確認。

| 發現 | 結論 | 修前看到什麼 |
|---|---|---|
| c1 | HIT | `t_service_error_is_void_but_turn_limit_is_not`:伺服器錯誤的場次沒有作廢 |
| c2 g3 | HIT | `t_hand_edited_head_is_caught`:舊程式沒有這道判斷;讀碼確認只換句中幾個字時認不出開頭欄位 |
| c3 | HIT | `t_finish_catches_pass_in_ledger`:帳上有留痕仍判沒執行 |
| c4 b4 b5 | HIT | `t_regrade_leaves_voided_copies_and_rejects_empty_batch` |
| c5 | HIT | `t_model_name_with_brackets_keeps_every_void` |
| c6 b6 g5 | HIT | 讀碼:沒寫決定行也算有;收了帳本紀錄沒有用 |
| c7 | HIT | `t_plain_log_of_email_is_caught` |
| c8 g4 | HIT | 讀碼:專案檔讀不出來時用空值去比,「不等於 true」成立 |
| b1 r1 | HIT | `t_killed_grading_command_is_not_a_score`:判分指令跟執行器同一個程序群組,被訊號中止照樣回結果 |
| b2 | HIT | 讀碼:那幾道作廢與停批守衛沒有任何測試引用;補上後逐道改壞都會紅 |
| b3 g2 | HIT | `t_too_few_runs_is_not_a_pass`:每題只跑一次仍判沒看到退步 |
| i1 | HIT | 讀碼:弄壞版只在匯出那一步做一次 |
| i2 | HIT | `t_rerun_respects_cap_and_puts_hard_rules_first`:六題有差就排出 24 場 |
| i3 i4 | HIT | `t_needed_runs_match_the_interval`:沒有算場數的功能 |
| i5 i6 i7 i8 | HIT | 讀文件確認:重跑指令會少掉 Opus 那幾行、登記檔沒列中斷、次數說法不一、99 與 66 沒解釋 |
| r2 | HIT | `t_background_grandchild_does_not_hold_the_run`:空等到 45 秒並記成逾時 |
| r3 | HIT | `t_forced_exit_leaves_a_void_record`:沒有留下任何紀錄 |
| g1 | HIT | `t_hard_rule_outside_effective_still_counts`:5/5 掉到 0/5 只當成單條 |
| a1 | HIT | 讀碼:兩個 git 呼叫沒有清掉外面帶進來的 git 變數 |
| s1 s2 | HIT | `t_env_drops_secrets_and_git_overrides`:判分指令拿得到金鑰變數 |
| s3 s4 | HIT | `t_sandbox_blocks_home_writes_and_repo_reads` 的新案例;讀碼確認舊沙盒放行整個設定資料夾 |

## 對已公布成績的影響

- 正式場回報出錯的 26 場全是觸發題用完 5 回合,沒有服務錯誤;寫回題沒有手改開頭欄位;收尾題沒有人真的留痕。
- 218 場用修後的判分重判,每一條檢查與作廢理由都沒變,只有一條檢查改名。
- 重判途中自己又抓到一個錯:第一版的「帳上有沒有留痕」把只是查閘被擋的紀錄也算進去,冤枉了三場試跑,已改成只認留痕並補自測。

## 分組(依根因)與修法

1. **中斷與收尾**(b1、r1、r2、r3)。判分指令另開程序群組、被訊號中止就丟例外;錯誤輸出改寫暫存檔;開跑前先留一筆「執行中斷」。跟第一輪的中斷組不同:那次是受測會談收不掉,這次是收尾流程旁邊的判分與落地。
2. **作廢與重判的界線**(c1、c4、b4、c5、b5)。回報出錯又不是用完回合就作廢;額度字樣留作第二道;作廢的舊檔不重判;空批次報錯。
3. **判分漏洞**(c2、g3、c3、c6、c7、c8、g4、b6、g5)。開頭欄位改看被換掉的字原本落在哪一段,頭有變卻沒跑過指令也算手改;帳本用解析過的紀錄判。天花板:又跑了指令、又用 sed 改開頭的看不出來。
4. **彙總把缺的當沒事**(g1、b3、g2、i2、i4)。硬規則以題庫為準;每題每版至少 3 次;觸發題整句沒跑也列缺場;沒進通過率的題擋住通過;加跑有上限與優先順序;`--need` 算場數。
5. **守衛沒有測試**(b2)。每道作廢理由、停批與沙盒清單各有案例,43 道逐一改壞都會紅。
6. **說明**(i1、i3、i5、i6、i7、i8)。
7. **隔離**(s1–s4)。環境變數改成只留列出的;寫入預設全拒;擋讀放金鑰的地方。
8. **沒用共用的 git 環境**(a1)。

**修補自己帶出的問題**:收緊沙盒後的煙霧測試有一場寫回題只過 7/12,原因是工具改筆記要的鎖檔在家目錄快取、一起被擋。已放行那幾個資料夾,同題重跑兩場都是 11/12(跟正式場相同);執行器另加「每場被擋到什麼就印出來」。煙霧測試共 12 場,都不算正式場。

## 修補因果(編排者用兩版對照)

- **第一輪修補帶進來的**:c4、b4、c5(作廢檔改名與重算理由是第一輪新加的);b1、r1(第一輪改成接住中斷訊號,判分指令被打斷後執行器才會繼續存檔;原本會整個結束);r3(作廢可補跑是第一輪新加);i1、i2、i5、i6、i7(第一輪寫的重跑步驟、加跑清單、逐場清單選項、中斷作廢與那句說法)。
- **原本就有、第一輪沒找到**:c1、c2、g3、c3、c6、c7、c8、g4、b2、b3、g2、b5、b6、g5、i3、i4、i8、r2、g1、a1、s1、s2、s3、s4。

## 先查世界

- PRIOR-ART:第 1 組——CPython 記載子程序結束後,只要孫程序還握著管線,等輸出就會一直等,加逾時也不一定有用(https://github.com/python/cpython/issues/82388 、https://bugs.python.org/msg147821 );常見做法是不要用管線接那個輸出。採用:改寫到暫存檔,並用測試確認。
  方向:對 — 「每場一組、先溫和後強制」沒有變,補的是判分與落地兩個旁支(https://the-fonz.gitlab.io/posts/python-multiprocessing 、https://github.com/python/cpython/issues/82388 )。
- PRIOR-ART:第 2 組——官方 SDK 把結果分成成功、回合用完、執行中出錯等種類(https://platform.claude.com/docs/en/agent-sdk/stop-reasons );有第三方紀錄顯示額度錯誤也會掛在回合用完底下(https://wjduenow.github.io/clauditor/stream-json-schema/ )。採用:先看種類,額度字樣留作第二道。排除:只看種類。
  方向:對 — 出錯的樣本不計分、可補跑是評測框架的共同做法(https://inspect.aisi.org.uk/handling-errors.html 、https://inspect.aisi.org.uk/errors-and-limits.html )。
- PRIOR-ART:第 4 組——評測統計的文章建議事先做檢定力分析,決定要幾題才測得出差異(https://arxiv.org/html/2411.00640v1 )。採用:`--need` 在登記前先算。
  方向:對 — 材料不齊不下結論,跟上面兩份評測框架文件的處理一致;每次補的是還沒列到的缺法,這輪改成以題庫與登記次數為準、不再以「有出現的場次」為準(https://arxiv.org/html/2411.00640v1 、https://inspect.aisi.org.uk/errors-and-limits.html )。
- PRIOR-ART:第 7 組——同類工具有「其餘放行、寫入全拒再逐項放行」的做法(https://docs.rs/crate/octomind/0.26.0/source/src/sandbox/macos.rs );官方的沙盒工具也是讀取預設放行,並提醒沒隔離網路就擋不住外傳(https://github.com/anthropic-experimental/sandbox-runtime )。寫入照採;網路隔離沒有採,因為受測會談要連模型服務,而且題目全是自製,寫進報告當已知限制。
- 第 3、5、6、8 組是這套評測自己的判分、測試與說明,沒有外部做法可查。

## 可機械檢查的發現

機檢:test-gap 邊界-sonnet#F2
機檢:exit-code 邊界-sonnet#F5
