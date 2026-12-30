---
type: system
status: done
created: 2026-06-26
updated: 2026-12-28
self_audit: sonnet/2026-08-26
about_code_stamp: claude/2026-08-30/be0e9557e400
tags:
  - type/system
  - status/done
  - risk/守衛面
  - scope/loop-engineering
verified_by:
  - "[[Verification/2026-06-19_loop-convergence-recording]]"
  - "[[Verification/2026-07-16_dloop提效M2_cluster帳]]"
  - "[[Verification/2026-07-28_settle收斂閘]]"
  - "[[Verification/2026-07-28_S2S3壓縮與驗證器]]"
  - "[[Verification/2026-08-04_design-loop重設計落地T1-T7]]"
  - "[[Verification/2026-08-04_design-loop處置閘終審硬化]]"
  - "[[Verification/2026-08-05_流程優化六件落地]]"
  - "[[Verification/2026-08-14_殘餘估計降級與重疊報表落地]]"
  - "[[Verification/2026-08-21_L4交叉審計30節點清帳]]"
  - "[[Verification/2026-08-26_roster對帳併入問閘落地]]"
  - "[[Verification/2026-08-26_改制回測落地]]"
  - "[[Verification/2026-08-26_嚴重度綁定寫側硬擋落地]]"
  - "[[Verification/2026-08-27_decision_refs養成T3v4落地]]"
  - "[[Verification/2026-09-07_loop-list開著的迴圈]]"
  - "[[Verification/2026-09-09_審查有沒有用記帳落地]]"
  - "[[Verification/2026-10-13_引句判準第一階段推送前驗證]]"
summary: |-
  WHY:loop next 帶 --spec 代問的閘依編號新舊分流:退役日(_panel_retired_for)之後的新編號問處置閘,之前的舊編號照舊問 panel 閘回放 [出處:[[Issues/loop-next帶spec誤走退役panel閘]]] [因:panel 閘 2026-08-25 退役後新編號問它只會拒判 rc2,手冊第 1 步的寫法照做必擋] [不選:loop next 一律問處置閘(舊 panel 帳沒有處置清單,會全判不過)] [test:t_loop_next_spec_uses_disposal_gate_for_new_loops]
  WHY:[2026-10-02 Projects/代碼審修正關卡第0步_計劃]loop next 對代碼審迴圈多一段修正關卡提醒(最新一輪有要修正紀錄的折入、沒有有效通過紀錄就印;只附加、不改 phase 與回傳碼,--json 多 fix_check 欄);代碼審第 2 輪起處置記帳範本多帶 --regression-set,而且 gate-pending 也給範本(第 2 輪起多半停在那裡) [test:t_loop_next_fix_check_reminder]
  WHY:[2026-09-26 [[Projects/逃逸帳對得起來_計劃]] d1]逃逸帳對得起來:①新列帶 `loop_kind`(code/design/plan,只看 loop 欄與審查紀錄、規格閘留痕不算,`_escape_loop_kind`);②手動記帳要 --sha 或 --defect-ref,沒有就 --missing-defect-ref 講理由(至少 4 字實字);手動記帳與撤回都上寫入鎖、共用符號連結檢查 `_escape_log_guard`;③`loop escape --withdraw <token> --reason --withdrawn-by` 追加撤回紀錄(撤回者自報不驗身分;token 在 --list 每列印出;token 重複不准撤),`_escape_rows_for` 永遠不回撤回紀錄、預設不回被撤的列,自動記的去重用 include_withdrawn(撤過的不會被同觸發補回),清單照列並標已撤回,rule-gap 保留自己找檔再套同一支判斷;④`loop escape-stats`:列上已記的 loop_kind 為準、sha 與 defect_ref 各自比對歸因;單位是迴圈、分母只認 converged 且審查帳有紀錄、下一站接住(實作/code-loop/push-gate*)另列、歸因不明只在分母母體內比、code 類標明只含手動逃逸 [test:t_escape_withdraw_validation] [test:t_escape_withdrawn_not_resurrected_by_auto] [test:t_escape_stats_rate_unit_is_loop] [test:t_escape_manual_requires_defect_ref]
  WHY:[2026-09-26 [[Projects/審查跑滿上限提示_計劃]] d1]多席迴圈輪數到分級上限、或各輪累計折入超過 20 條時,loop next 與處置閘都在輸出尾端印 `[cap-hint]` 段(代碼審最後那次修補要派複看輪或要人決定時,後面還會接一段 `[fix-recheck]`,印不印由 `_fix_recheck_lines` 決定:處置閘沒過不印;只看末輪修補時,生效日前開的迴圈、人裁已接受風險也不印,但看過之後內容又變、或判不出有沒有變時這兩種照印,見 [[Systems/審過的內容]]):每輪折入數(`_review_yield_round` 的折欄;空輪看各席 findings 全 0)、最高嚴重度、閘狀態與一條提示(換做法/可以停/由人裁/判不了;要派複看輪或要人決定時不印這條,改由 `[fix-recheck]` 段講;只有一種照舊印這條:要人決定,而且閘沒過或 loop next 沒帶 --spec;閘沒過而最後一輪要複看或還沒記完時,只叫人先處理閘的原因,見 [[Projects/末輪修補複看_計劃]])。只印不擋、不寫帳、回放不印,處置閘那邊印的時候任何例外都吞掉(代碼審 r1:帳上某輪欄位壞掉曾讓處置閘噴例外);light、不帶輪次的舊循序單審、2026-08-26 以前的舊迴圈不印(2026-10-15 起新的 standard 代碼審每筆帶輪次,照多席格式印)。理由:處置閘一輪全部處置完就過關,多跑的輪是過了閘之後自己再開的,問題在「沒人看得到走勢」而不在出口。分輪抽成 `_disposal_round_groups` 與處置閘共用 [test:t_cap_hint_not_declining_reshape] [test:t_loop_next_cap_hint_appended_without_changing_phase] [test:t_disposal_cap_hint_without_changing_verdict] [test:t_cap_hint_breaker_total_folded]
  WHY:代碼審最後一輪的修補要不要派複看輪,只由 `_fix_recheck_decide` 一支決定(看過之後內容又變也算,不管最後一輪多嚴重;怎麼判在 [[Systems/審過的內容]]),記通過、loop next、處置閘的提示都照它的結論做;canary record 記新的一輪時只問末輪修補、再數輪次,不問內容有沒有又變;要複看時 loop next 回派工(上限後第一輪不用人裁),交給人時回跑滿上限(輕量迴圈改回升級,叫人換編號開完整迴圈)、跑滿而交給人的,canary record 不收新的一輪(原因碼 cap-needs-decision;輕量記滿兩筆後又改由另一道擋、原因碼不同;人裁接受之後又改的,有卷證資料夾時由跑滿回顧擋、沒有卷證資料夾就照收),兩種都不寫收斂記號 [出處:[[Projects/末輪修補複看_計劃]]] [因:設計審第一輪的重大問題多半是各處各判、答案對不上,有一條路能繞過人裁] [不選:各處自己判、在帳上加複看輪欄位] [test:t_fix_recheck_decide_table] [test:t_fix_recheck_next_beyond_cap] [test:t_fix_recheck_record_needs_decision] [test:t_fix_recheck_no_converged_mark]
  WHY:代碼審的複看輪與補看輪只派一位審查員(high 加資安),看上次看過之後的全部改動,派工詞接在修補鏡頭後面另加一段;材料只凍上次看過之後多出來的 [出處:[[Projects/末輪修補複看_計劃]]、[[Projects/記通過認看過的內容_計劃]]] [因:整份材料看不到被撤回的修正;資安有沒有看齊改由判定逐輪核對] [不選:架構對齊席也派(前面的輪次派過了,核可的是再派一席)] [test:t_fix_recheck_next_seats] [test:t_fix_recheck_docs]
  WHY:[2026-10-05 [[Projects/審查跑滿回顧_計劃]] d7]跑滿回顧接進兩個既有擋點:①canary record 要記的列輪次不在這個編號帳上(新一輪)時才讀治理帳,這個迴圈有人裁紀錄又有卷證資料夾而且最新人裁是 accept-risk、或 extra-round 而回顧不合格 → rc2、不寫帳、落 canary blocked(原因碼 cap-accept-risk / cap-retro-missing;帳壞 cap-ledger-bad);同一輪後續席與沒有人裁紀錄的迴圈行為不變(例外一:代碼審已超過上限、最後一輪修了重大問題而沒有涵蓋那一輪的人裁時(有舊人裁但沒涵蓋也算沒有),新一輪也擋,原因碼 cap-needs-decision;「審過的內容」生效後,每筆都帶輪次的 standard、high 代碼審只要超過上限又沒有涵蓋最後一輪的人裁就擋,不看有沒有重大問題、也不要求有卷證資料夾;例外二:治理帳壞,見②;2026-10-15 起這個迴圈的審查帳壞時:有人裁紀錄的照舊落 cap-ledger-bad,沒有人裁紀錄的改由輪次規則擋,見本篇〈記帳的輪次一條規則與幾個記帳小修〉)。②處置閘多第八步「跑滿回顧」,接在第七步落點之後、照落點的接法:要回顧的迴圈沒有或過期 → ✗、整體 FAIL 並印 --template;沒人裁或沒卷證資料夾印 —;★例外:治理帳壞(gov-bad,路徑不合規則或讀不動)時讀不到人裁紀錄不當成沒有★,帳上已到上限、在範圍、有卷證的迴圈 canary record 擋下(原因碼 cap-gov-bad)、第八步 ✗(計劃 S17 後半;代碼審 r3 加、r4 補記);回放與凍結三趟都印 —(凍結第一趟由 loop replay 多帶 retro_skip,因為它跟 loop next 一樣用唯讀模式呼叫);loop next 到上限時 [cap-hint] 的「人裁:」那段印記人裁與回顧指令(內容由 `_cap_retro_next_lines` 決定,r4 起 cap-reached 不再另印一份;--json 多 cap_retro 欄;最後那次修補還要複看時這段不印;閘沒過而最後一輪要複看或還沒記完時不叫人記人裁;要人決定那次修補怎麼辦、而且閘過了時這段也不印,記人裁的指令改印在 `[fix-recheck]` 段,cap_retro 欄照舊由它產生),階段與退出碼不變。判定本體在 [[Systems/loop-retro]] [test:t_cap_retro_record_blocks_new_round] [test:t_cap_retro_gate_fails_without_retro] [test:t_cap_retro_loop_next_hint] [test:t_cap_retro_existing_gate_steps_unchanged]
  PITFALL:[2026-09-26 代碼審 code-逃逸帳對得起來 r3]帳本一行合法但巢狀極深的 JSON 解析時丟遞迴過深錯誤(不是 ValueError),逃逸帳家族讀帳、共用寫完讀回自驗 `_jsonl_append_verified`、判門讀帳的 `_door_map`(2026-12-09 起 `_door_for_loop` 只查它給的表,讀帳走共用的逐行讀法 `_canary_ledger_rows`,壞行與巢狀過深的行在那裡跳過)都改成一起接;寫完讀回沒接會在已寫入後誤報沒記成功。rule-gap 讀帳時就把規則名與說明過 `_esc_clean`(帳是誰都能記的;★要在讀帳時清、不能在輸出時清★——輸出時才清,--json 會漏清,而且清完撞名的兩條規則在 JSON 裡會只剩一條,讀帳時清則次數合併、兩種輸出同一份;讀帳時★只清不截斷★,截斷會讓前段相同的長名字誤合併;小審 r1–r3 通才席)。其餘讀帳點見 [[Issues/帳本讀取沒接遞迴過深]] [test:t_escape_review_r3_fixes]
  PITFALL:[2026-10-06 [[Projects/審查跑滿回顧_計劃]] 第一次實用]代碼審原報 major 一律折入,處置閘折完就判過,`loop next` 走 converged、永遠走不到 cap-reached 的提示——記人裁的指令只放在 cap-reached 那段等於沒人看得到。現在 [cap-hint] 段到上限就帶「人裁:」那段(還沒有人裁而提示不是「可以停」或判到 cap-reached 才叫人記;內容只由 [[Systems/loop-retro]] 的 `_cap_retro_next_lines` 決定,治理帳壞、或已經有人裁紀錄時,這一段不叫人記;它不查人裁涵蓋到哪一輪,涵蓋不到最後那次修補、要再記一次時,由 `[fix-recheck]` 段與 `loop next --json` 的 cap_retro 欄講;代碼審 r4)。首筆帳在 `_FIX_RECHECK_SINCE` 之後的迴圈有一個例外:處置閘過了(或還沒問閘)、最後一輪修了重大問題、還沒人看過那次修補時,剛好到上限也不叫人記人裁,改叫人派複看輪;閘沒過而最後一輪要複看或還沒記完時,也只叫人先處理閘的原因;複看完還有重大問題才叫人記([[Projects/末輪修補複看_計劃]]);看過之後內容又變而已經超過上限、或接受風險之後內容又變,也會叫人記([[Systems/審過的內容]]) [test:t_cap_hint_at_cap_shows_cap_decision] [test:t_cap_retro_r4_cap_decision_single_source]
  PITFALL:[2026-09-21]★留痕之後手打帳本提交的路徑清單,同一天漏掉簽名檔兩次★——每次 `anchor approve` 都會弄髒簽名檔,而推送前的閘會擋「簽名檔改過了但沒提交」(它擋的是本機綠、CI 會紅)。現在 `code-loop pass|skip` 收尾會把還沒提交的帳本檔列成一行可直接貼的提交指令。★只列帳本檔,不列卷證目錄★:一起列會變成上百個檔、混進別的 session 的卷證,照貼等於提交別人的東西。[test:t_codeloop_pass_lists_dirty_bookkeeping];解析 `git status --porcelain -z` 時改名會吐兩個片段(第二個是裸的舊路徑),拆成 `_porcelain_z_paths` 處理——走完整流程測不出這個(切壞的字串本來就不會命中白名單),所以直接餵合成輸出測解析。
  KEY:[2026-09-17 風險低放行].canary-log.jsonl 多一種 kind=spec-gate(規格閘留痕:door/tests/clause_sha/door_rule/exclusions),不是審查輪:_loop_records 與 loop status 讀帳時略過,不算席數、不使輪無效;寫側走同一支 _jsonl_append_verified+vault 寫入鎖;讀它的只有 [[Systems/規格閘]] 的推送前檢查、_door_for_loop 與 _door_map(逃逸帳分門;體檢整段只讀一次帳,[[Projects/體檢變慢_計劃]])與 doctor S14 [test:t_round_valid_ignores_spec_gate]
  PITFALL:手改帳或手打的逐條來源序號是幾千位的數字時,`int()` 丟 ValueError(Python 3.11 起整數字串上限 4300 位),核對噴例外而不是判不過;手改帳的逐條等級或席位等級是清單時,放進集合或拿來查字典丟 TypeError [出處:2026-10-15 代碼審 code-代碼審minor解綁 r1 正確性席] [根因:序號正規式不限長度、讀帳只驗最外層型別] [修法:先比字串長度再轉整數;等級先判是字串、席位等級用清單比對] [test:t_disposal_code_minor_release]
  WHY:代碼審 major 輪要放行原報 minor,載體帶可重複的 `canary record --finding-source <id>=<報告路徑>#<序號>` 逐條指回席報告原條(序號用 `report-normalize --items <報告…>` 列,clean 也佔序號),記帳當下就跑跟處置閘第九步同一支核對、錯了 rc2 不寫帳;帶了來源的載體之後再記同輪席帳 rc2(載體最後記) [出處:[[Projects/代碼審minor解綁_計劃]]] [因:工具直接讀原報等級,擋得住把 major 標成 minor;記帳當下核對讓指錯不會吃掉一輪] [不選:只在問閘時核對(錯了帳撤不掉、只能整輪全折);數量配平(分子自填、分母可灌)] [test:t_canary_record_finding_source]
  KEY:[2026-09-09 審查有沒有用記帳]寫側第三道硬擋:席報告沒正規化(檔首檔級行、每條 finding 恰一行獨立 severity、殘留寫法)→ rc2 並在治理帳留 canary/blocked;`reported` 由機器數落帳、--findings 不得多於它;載體必帶 --refuted-set(intake 整字驗);問閘尾一行「席位報→存活/重現不到→折/放行」(觀測不進合取,舊帳印 ?)[test:t_canary_reported_normalized][test:t_canary_refuted_set][test:t_gov_stats_review_yield];單源 [[Projects/審查有沒有用記帳_計劃]]
  KEY:[2026-08-05]`loop canary-stats [<id>]`——d4 跨輪累積帳的★讀取面★(席位×caught/missed×尾端連續 missed;streak≥2 印「升 opus」提示=該升級規則的機械眼);唯讀恆 rc0、壞行跳過註記、不進任何 gate [test:t_loop_canary_stats]。★[2026-08-14 停用制適配]★協議停用(canary-audit d5)後升級訊號改看 quote-check,本報表轉歷史帳回放;對純 none 的停用制 loop 印停用提示而非「無記錄」(終審 F1:原樣會誤讀成什麼都沒發生),none 輪計數顯示但不入 caught/missed 統計 [test:t_loop_panel_none_kind]
  KEY:[2026-07-28]第四模式 settle(opt-in,`--settle 清單檔`)落地——收斂=清單全結清∧G1∧G3(末筆 result=現檔;K-streak/G2 由逐條存在證明取代,G2 印 advisory);caught 輪收緊=kind∈{caught,none}∧auditor 非空(★(2026-08-21 程式碼實證)實作 `is_caught_round` 收 none;程式碼內舊 docstring 4218 行仍寫 caught-only,屬程式碼註解漂移★);貶值=gate 讀時判不回寫;fail-closed 族(壞行 rc2 全檔/零條目/懸空輪);與 panel/light/need/min-seats 互斥 rc2;設計=[[Projects/結清式收斂_計劃]](五輪 design-loop+實質收斂人裁) [test:t_settle_gate];同計劃 [S2] loop compress(規則式白名單壓縮,[PIN] 口頭約定壓不掉)+[S3] loop verify-progress(結構帳覆核原語,note/clusters 散文免疫) 2026-07-28 落地 [test:t_loop_compress,t_loop_verify_progress]
  KEY:[2026-08-04]第五模式 disposal(opt-in,`--disposal`;design-loop 專用,見[[Projects/design-loop重設計]])——與 panel/light/settle/need/min-seats 互斥;四條合取(★2026-09-08 加⑤條款綁定、2026-09-11 加⑥資安席,之後再加⑦落點、⑧跑滿回顧、2026-10-15 加⑨逐條放行,現為九步——見 Projects/代碼審資安席_計劃★)★全讀側可重算★:G3∧處置集合重算(findings_set/folded/accepted 互斥+聯集+blocker 不得 accepted,輪級不信寫側)∧留痕 sha 重驗(record 完刪改照樣擋)∧quote-check 引句全錨定(對凍結快照防循環自證);★canary caught/missed 不進合取(d4 觀測)★;寫側 record 六選配欄+定錨後留痕強制 [test:t_loop_status_disposal_gate,t_canary_record_disposal_fields_optional];★終審硬化(2026-08-04 code-loop 三輪 panel 對抗審)★——壞行 rc2 fail-closed(訊息附行號;全帳域,同 settle 前例)/round 與 round-less 混用 rc2/round-id 禁 __ 保留字首(撞內部 __seqN 鍵=舊 carrier 冒充判定輪)/round-less 逐筆自成一輪/留痕重驗涵蓋判定輪★全席★(缺欄=FAIL 不跳過)/引句 norm 後 10 字下限+不成對引號(「…』)以格式 miss 入列/留痕路徑以 repo root(_vault_repo_root 向上找 .git,寫讀同根,--repo 顯式覆蓋)相對落帳 [test:t_disposal_gate_r1_panel_hardening,t_disposal_gate_r2_panel_hardening,t_disposal_gate_r3_panel_hardening];★Landmark 真場實測三缺口修(2026-08-04,首次他專案落地即抓到)★——引句標籤容錯(**引句**：/**引句（註記）**：,原只認裸標籤→合規報告抽零條)/CJK 折行空格 fallback(快照句中折行→norm 多一空格,連續引句必 miss;空白全剝再比一次)/blockquote 續行 > 記號剝除(norm 內);首戰績=RSNO r3:4/5 席全錨定、1 條轉寫誤差正確被拒、DISPOSAL GATE PASS [test:t_quote_check_field_test_gaps]
  KEY:[M2 2026-07-16]risk-cluster 三態帳(見[[Projects/design-loop提效_計劃]])——canary record --clusters '名=狀態'(resolved/accepted-minor:理由/disputed-major)→panel gate 首個有效輪定錨後改兩條合取(輪有效∧fold 後無 disputed-major);_round_valid_m2 統一謂詞(caught≥2∧missed=0∧kind 白名單)五處共用;無效輪豁免+警告區列帳;新生 cluster/capture-recapture 降 advisory;★2026-08-14 起無-cluster 帳的 capture 亦降 advisory(合取剩輪有效∧存活,見[[Projects/收斂閘殘餘估計降級_計劃]];原「三條合取不變」作廢)★ [test:t_m2_cluster_gate]
  FLOW:每輪對抗審計 → canary record caught|missed|none --loop <id>(★none=2026-08-14 停用制純處置帳載體(2026-08-21 程式碼實證)★) --severity <max finding> 寫進 .canary-log.jsonl(+loop/+severity 兩選用鍵)→ loop status <id> [--need K] 讀 append 序、篩 loop==id、tail-K(K 預設2,< 1 夾到 max(1,K))滑動窗算收斂 → exit 0/1/2 供編排 skill 讀
  KEY:把 loop 終止判準從「人含糊說看起來收斂了」換成「連 K(預設2)輪 caught 且 severity∈{clean,minor} 這個可重算條件」;留痕=那串 round 記錄本身
  KEY:CONVERGED ⟺ tail-K 滑動窗(append 序最後 K 筆)全為 caught+clean/minor;前面髒輪不影響、只看最後 K 筆[test:t_loop_status]
  KEY:missed 輪 ×tail-K 自然重置——一個 missed 落在窗內就擋收斂,直到隨新輪滑出;無需特例(dogfood R6 逼出)
  KEY:缺 severity 視同未收斂(逼明確宣告、不得當 clean);exit 0=CONVERGED｜1=未收斂(含無記錄=還沒開始)｜2=真錯誤(argparse/IO)
  KEY:★(2026-08-26 嚴重度綁定案落地,舊「severity 自報無寫入端驗證」天花板已拆一半)★寫側硬擋:審查席帳列(loop+auditor;結局帳 --outcome 豁免——★cb3 折入:原 loop+round+auditor 三者齊備觸發=漏打 round 即繞道,已放寬;處置帳另必綁輪次+讀側 round-less 處置帳拒判★)必附 --report,報告要有獨立「severity: <值>」行(逐行 fullmatch,引句/blockquote/跨行天生排除),帳面低於報告最高=拒帳 rc2、高報=放行+提醒;record 並落 spec_path 欄。殘餘天花板(誠實):報告與帳同出編排者之手,擋疏忽不擋共謀,對抗歸 [audit:];severity-check 第四道收貨+問閘尾巴(觀測不進合取,留痕併 roster-alerts.log)當縱深第二層
  PITFALL:`loop replay --freeze` 重凍沒帶 --note 被擋時,governance/replay/<編號>/.verdict.tmp 留在原地,`git add governance` 會把它一起提交(主線上兩個編號帶著它,其中「筆記格子寫法與過期檢查」那份是被擋下的 r3 判定、正式檔仍是 r2);現在 --note 檢查移到跑處置閘、寫暫存檔之前,擋下訊息開頭講明「判定檔沒有更新」與現行是第幾輪,被擋時不印任何 [disposal] 與 GATE PASS(原本擋下訊息走 stderr、PASS 走 stdout,接管線或只看尾端時最後一行是 PASS;代碼審 r2),寫完暫存檔後任何一步失敗都在 finally 清掉;暫存檔名照 _write_lf 每次不同(帶行程編號與隨機尾碼),不然兩個重凍同時跑時先結束的那邊會刪掉另一邊的暫存檔(代碼審 r1);寫檔三步抽成 _replay_write_verdict(歸檔前再判一次 --note:兩個第一次凍結同時跑時開頭判的那一刻還沒有判定檔,t_loop_replay_freeze_race_needs_note),歸檔檔名的時間改用帶時區的取法、值照舊是本地時間;.gitignore 另忽略 .verdict*.tmp [出處:2026-10-07 工具鏈會談回報、本會談重現] [根因:先寫暫存檔才判擋不擋,擋下的提早 return 沒清] [test:t_loop_replay_freeze_leaves_no_tmp] [test:t_loop_replay_freeze_race_needs_note]
  KEY:★判定回放(2026-08-26 改制回測案)★:`loop replay --freeze/--golden`——收斂即凍完整輸入閉包(全列帳原文+逐行 sha 集+spec 窗末 sha+卷證 HEAD blob+engine_rev)入 governance/replay/;回放唯讀(治理帳零寫入、無觀測尾巴),差異四分類:邏輯漂移/帳被動/凍結檔被動=紅,帳本長大/golden 過期(engine_rev 分流)=列出不紅;重凍比照 anchor approve 留痕+歸檔不覆寫;週跑 run_replay 補漏+輪替抽查(便宜自動升全跑);CONVERGED 仍非防竄改正確性證明,但「同輸入同判定」自此可每週機械重問
  KEY:[2026-09-17]逃逸帳多了自動模式:lumos loop escape --auto --range a..b(碰到的計劃各記一筆、對不回不記、去重鍵=迴圈/階段/sha);三個來源自動掛——代碼審 code-<主題> 記到 major 以上、推送閘擋下(fail-open)、CI 紅(範圍=上一個綠..這次紅)。歸因守衛在自動模式放寬成「迴圈在審查帳或計劃檔存在」,帳上 attribution 標 ledger|plan-file;door 欄由規格閘留痕填、上線前一律 unknown。單源:[[Projects/規格落成可驗收條件_計劃]] 第五節
  KEY:[2026-09-17]逃逸自動記(三來源掛勾、--auto、precision 欄、CI 步驟名判準)的單源改成 [[Projects/逃逸自動記_計劃]](從規格落成可驗收條件_計劃拆出);上一行提到的「第五節」已搬走
  DEP:scripts/lumos cmd_canary(+loop/+severity)｜cmd_loop_status｜cmd_gov canary mapper(detail 附 loop/sev 放最前)｜.canary-log.jsonl(複用,不新增 log)
  TEST:t_loop_status + t_canary_loop_fields;258 passed
  VERIFY:[[Verification/2026-06-19_loop-convergence-recording]]
  WHY:逃逸帳可以歸因到殘留:loop escape 加選填 --residual-ref <資料夾>/<節點>#dN(驗法跟 guard residual 寫標記同一支:全名、存在、沒翻案),記進 residual_ref 欄;跟 --list、撤回、--auto 一起用回 2(自動記帳沒有歸因來源);escape-stats 印歸因到殘留的列數(撤回的不算,JSON 是 totals.residual_ref) [出處:[[Projects/審查收斂規則_計劃]]〈做法〉6] [因:審查收斂規則的撤除條件靠它量——殘留裡的缺陷其實是測得到的局部退化,就撤回殘留這條出口] [test:t_loop_escape_residual_ref]
  WHY:[2026-10-15 [[Projects/筆記指令健檢與規格閘小修_計劃]]]kind=spec-gate 留痕另外寫一份進版控治理帳(kind=spec-gate-record),審查帳那份照舊;推送閘兩本合讀取最晚一筆 [出處:消費專案的審查帳被 gitignore,乾淨 clone 推送時規格閘留痕不見] [因:推送閘讀的留痕要進 CI 讀得到的帳] [test:t_spec_gate_record_in_governance_log]
  WHY:[2026-11-02 [[Projects/留痕驗過審查_計劃]]]`_canary_ledger_rows` 加 raw_out 交回解碼原文,閉包指紋對原文算;篩法抽成 `_loop_review_row` 給凍結與 pass 共用,light 棘輪抽成 `_light_ratcheted` 給 loop next 與 pass 共用 [出處:本案設計審 r2 架構席] [因:不另起一套讀帳] [不選:pass 自己整本 read_text 切行]
  WHY:跑滿提示在還沒人裁、提示不是可以停時,記人裁那句前面先接 _CAP_WORLD_HINT(先上網查這條路的方向、至少兩個來源,結論附給人裁);要求情況的人裁之後,_cap_retro_fix_cmd 句尾接 _CAP_WORLD_FILL(擋下訊息、處置閘第八步、已有人裁提示、記完人裁的下一步、doctor、retro-stats 都經過它;記完人裁讀回帳上那筆判,不另讀時鐘,讀不動時照剛記的種類偏嚴判(不當成沒有人裁)——代碼審 r1 抓到另讀時鐘時今天的測試走不到要求那一支),accept-risk 與生效前的不印 [出處:[[Projects/跑滿後查世界方向_計劃]] 做法 1] [因:原本跑滿那一刻只叫人先記人裁,查方向排在人裁之後就沒有意義] [test:t_cap_hint_world_check_first] [test:t_cap_decision_world_fill_reads_ledger]
  WHY:長大的舊輪快照用 `lumos loop evidence-xz` 壓成同資料夾的 <快照>.xz、解回指紋等於帳上才刪原檔;帳格式不動(路徑照舊記原檔、指紋照舊是原內容的),讀側只有快照鍵在原檔不存在時才解壓後援,報告與收貨紀錄不後援、壓縮指令也只收「不被任何迴圈最新一輪與現行判定輪引用」的舊輪快照 [出處:[[Projects/卷證壓縮存放與凍結排除卷證_計劃]]] [因:推送單檔有上限,層層包進的快照會超過;刪掉又會讓凍結過的判定回放判佚失] [不選:Git LFS(檔不在版本庫物件裡,凍結判定記 HEAD blob 的前提不成立)、拆檔、改帳格式] [test:t_evidence_xz_cmd_rejects_out_of_scope]
  WHY:壓縮指令遇到只用 spec_path 引用快照的帳列(拆包審:各席 snapshot_path 記自己那一包),那列的材料指紋 result_sha256 等於快照指紋才收,沒記、不是字串或不相等照舊拒絕 [出處:[[Projects/卷證壓縮存放與凍結排除卷證_計劃]] 條款 S20;2026-12-11 實壓秘密掃描分支] [因:原本一律拒絕,拆包審的迴圈每輪只有資安席把整份記成快照,整份快照全壓不了,正好是這個功能要解的那種大檔] [不選:只用 spec_path 的列一律不管(那一席審的若是另一個版本,壓了之後沒有對得上的指紋可驗)] [test:t_evidence_xz_cmd_split_pack_spec_rows_accepted]
  WHY:共用解壓核心 _evidence_xz_stream 有兩道上限(_evidence_xz_decompress 與 _evidence_xz_sha256 兩個出口都只叫它):輸出超過 512 MiB 立刻丟掉已累積的、解碼器記憶體 64 MiB 由 lzma 自己拒絕;串流後面不准有任何多餘資料(補零、第二個串流、垃圾,含剛好落在讀取邊界之後的),檔尾截斷與非 xz 容器一律讀不到;原檔「存在」(斷鏈、資料夾、沒讀權限都算)就只讀原檔 [出處:[[Projects/卷證壓縮存放與凍結排除卷證_計劃]]] [因:卷證是誰都能提交的檔,壓縮炸彈或後接資料不能讓閘吃光記憶體或讀到別的內容] [不選:只靠指紋擋(指紋驗之前已經解完)] [test:t_evidence_xz_rejects_bomb_truncated_trailing]
  REVISIT:2027-06-30 查各迴圈實際最大的快照有多大:讀側(快照純讀與處置閘)把解開的快照整份解碼成文字再切行,峰值約為快照大小的 4.5 倍(代碼審 code-卷證壓縮存放與凍結排除卷證 r2 資源席實量 300 MiB 快照約 1.36 GiB),解壓上限只管解壓輸出、管不到這段放大;最大快照逼近 200 MiB 就改成逐行串流讀,否則把這行日期往後推
  WHY:壓縮指令離開碼:0 成功、2 拒絕(什麼都沒動,訊息開頭「擋下:」)、1 已動手但失敗(可能留半套要人看,所以多檔時 1 優先於 2;訊息開頭「沒壓完:」,跟鄰居 cap-decision 寫不進去印「沒記到:」同一種分法);原檔逐塊讀、同一趟算指紋與壓縮,記憶體驗證與讀回驗證都邊解邊算指紋、不累積整份(不同時留原檔、壓縮結果、解回的三份);記憶體驗過才用原子寫入寫 .xz、檔與資料夾落盤(macOS 用 F_FULLFSYNC、Windows 略過資料夾)、再從磁碟讀回驗,全過才刪原檔,任何一步失敗刪掉剛寫的 .xz、原檔不動 [出處:[[Projects/卷證壓縮存放與凍結排除卷證_計劃]]] [因:刪原檔不可逆,主要保證是讀回驗過才刪] [不選:照鄰居指令只分 0/非 0(分不出「沒動」與「動了一半」)] [test:t_evidence_xz_cmd_keeps_raw_on_failure]
  WHY:壓縮指令記的治理事件(gate design-loop、kind evidence-xz)歸在 LOOP_NOT_CLOSE_EVENTS「不算關門」,gov --stats 的「審查迴圈結案方式」分母也不算只有這種事件的編號;另有讀原始碼的守衛收集每一處記 design-loop 事件的種類字面值,新種類一寫進程式就要歸類 [出處:[[Projects/卷證壓縮存放與凍結排除卷證_計劃]] 代碼審 r1 甲組] [因:壓的是還開著的迴圈的舊輪快照,算關門會把進行中的迴圈報成關了;原本只靠讀真實治理帳的守衛,第一次真用之後推送與 CI 才紅] [不選:只登記這一種(下一個新種類照樣漏);統計把所有不算關門的事件都排除(會改掉重凍事件的既有算法,另議)] [test:t_loop_close_kinds_source_literals]
  WHY:讀側只有快照純讀會解 .xz;其他碰到舊輪快照的地方只改訊息:loop next 判「上次審的材料在不在」直接叫讀側的快照純讀 _snapshot_read(keep=False:邊解邊算指紋、不留內容),自己不開 .xz、不算指紋(原檔不在時,旁邊 .xz 讀得出來、且指紋等於帳上快照指紋才算在、講已壓縮存放;.xz 讀不出來——含不是一般檔案,例如具名管道——或指紋不符照舊判不在並照實講;帳上指紋只收非空字串,沒記或記了兩種時仍叫共用那支確認讀得出來,只講旁邊有 .xz、沒驗內容;代碼審 r2 邊界 C1、r3 架構對齊 C1 與邊界 C2)。開 .xz 來讀的地方(快照純讀、壓縮指令驗既有 .xz)都只用 _evidence_xz_open,它走既有的安全開檔函式 _regular_own_fd(不查擁有者、跟著符號連結走):不等待地開、再對開到的檔問是不是一般檔案,不是就當讀不出來(r3 邊界 C1;r4 架構對齊 C1 改走既有那支);資安席一步與引句檢查讀不到判定輪快照而旁邊有 .xz 時多講一句「這一輪的快照已壓縮存放、歸檔的舊判定不保證可回放」;回放發現快照被動、而凍結時記的 blob 是 xz 容器時,講取回的是壓縮檔要解壓 [出處:[[Projects/卷證壓縮存放與凍結排除卷證_計劃]] 代碼審 r1 乙、丙組] [因:原本這幾處會把壓縮存放講成「不在了」「邏輯漂移」「可從版控史回復」,誤導下一步] [不選:資安席一步與引句檢查改去讀 .xz(計劃明定判定輪不壓、歸檔判定不保證可回放,擴大後援範圍要重議)] [test:t_evidence_xz_loop_replay_archived_verdict_hint] [test:t_evidence_xz_loop_next_broken_xz_not_compressed] [test:t_evidence_xz_loop_next_uses_snapshot_read] [test:t_evidence_xz_loop_next_ledger_sha_shapes] [test:t_evidence_xz_fifo_not_hang] [test:t_evidence_xz_open_uses_regular_own_fd]
  WHY:代碼審記帳時逐條判讀發現有沒有寫依據(`--evidence`),結果只記進那筆帳並印處理提示,處置閘、凍結判定、回放都不讀這幾欄 [出處:[[Projects/證據先行代碼審_計劃]] d6;[[Projects/記帳依據判讀與誤報紀錄_計劃]]] [因:總綱設計審第二輪證實把判讀接進處置閘會跟既有的逐條放行核對互卡] [不選:沒依據的發現直接擋記帳或擋放行] [test:t_basis_recorded_gates_unchanged]
  WHY:每條發現的範圍只用 severity 宣告行切,完全不讀標題 [出處:[[Projects/記帳依據判讀與誤報紀錄_計劃]]〈舊否決比對〉] [因:依標題結構找範圍在引句錨定那次三輪都被子標題、層級錯位、同名標題打穿,使用者已否決] [代價:依據行寫在別條的 severity 行底下會算給別條] [test:t_basis_item_block_bounds]
  WHY:判讀時 git 失敗、證據包讀不到或形狀不對,一律記「判不了」並帶原因,不記成「沒依據」 [出處:[[Projects/記帳依據判讀與誤報紀錄_計劃]] 設計審 r1] [因:「沒依據」會印降級或先重現的提示,工具自己查不了時不能讓真問題照提示被降掉] [test:t_basis_no_evidence_not_blocking]
  WHY:判讀的時間預算用完時,還沒判的條目記「判不了」(原因 budget),不記成「沒依據」 [出處:[[Projects/記帳依據判讀與誤報紀錄_計劃]] 設計審 r1] [因:同上一條:預算用完是工具自己沒查完,不是席位沒寫依據] [test:t_basis_budget_and_cache]
  WHY:載體記帳印的密鑰去向清單不列已放行(waived)的命中 [出處:2026-12-15 實作前對照程式訂正,AI 代裁、待人複核] [因:派工詞對已放行的命中寫明不用逐條回答,清單追它們只會多出沒人該處理的提示] [不選:已放行的也要有去向] [test:t_secret_hits_without_disposition_listed]
  WHY:依據判讀要知道哪幾行是這次改動的,取差異與解析沿用筆記閘那一套,不另寫解析 [出處:代碼審 code-記帳依據判讀 r1 正確性席、架構對齊席] [因:自寫的解析沒處理 git 在含空白的檔名後補的定位字元,改動行被判成有依據、漏掉提示;既有那支已處理這件事與內容行長得像檔頭的坑] [代價:差異裡有 git 加引號的檔名時,指向沒改動檔的依據記判不了] [test:t_basis_file_uses_head_tree]
  WHY:gov --stats 的「每席 token 與折入數」段(`_render_gov_seat_tokens`)不吃 --since、以切點 `_REVIEW_BASIS_SINCE` 分上線前 90 天與上線後(有證據包的輪、不設尾),乾淨輪的折入數算 0 [出處:[[Projects/每席token統計_計劃]]] [因:證據包撤除條件要比上線前後的每席 token 中位數與每輪折入數,吃預設 90 天窗口會把上線前那段裁掉;乾淨輪排除的話證據包讓乾淨輪變多時折入數量不出下降] [不選:放進 _render_gov_stats(窗口內無資料會提前結束)、中位數用 `:g` 印(大數變科學記號)、tokens 登記型別(型別錯的整列被跳過,審查有沒有用段少算)] [test:t_seat_tokens_ignores_since]
  WHY:`lumos loop next` 對代碼審的迴圈印這一步該讀手冊哪一章,設計審不印 [出處:[[Projects/技能檔機械檢查_計劃]] 範圍 3] [因:手冊拆成章之後,逐條比對找到 14 處規則放在太晚才讀到的章] [不選:只在目錄頁寫順序(長對話壓縮後不一定會再翻目錄)] [test:t_loop_next_names_chapter]
  WHY:選擇點那一道的結果逐語言寫進帳(查了、不用查、只能人驗、沒有指定測試、沒查成、放行、略過,各帶支數與原因),跟著規格閘的通過或出錯放行那筆,擋下與略過寫在選擇點自己那筆;超過 4096 位元組只截檔清單、留總數 [出處:[[Projects/選擇點沒查成就不放行_計劃]] 〈帳〉] [因:帳上原本只有「通過」,看不出這次有沒有真的查] [test:t_choice_ledger_per_language]
decisions:
  - content: 收斂用 tail-K 滑動窗(append 序最後 K 筆全 caught+clean/minor),非「每輪都得乾淨」;排序用檔案 append 序而非 ts
    id: d1
    context: 設計 loop r2 真 major(R2-MAJOR-1):「最後 K 輪」原文義含糊,可讀成全程乾淨;且 ts 只到秒、同秒兩輪會並列無法定序
    why_chosen: tail-K 讓前面髒輪(早期被審計揪出的 blocker)不永久汙染收斂,符合「修了就該往前」;append 序唯一且即時間序,免 ts 秒級碰撞
    decided: 2026-06-19
    valid: true
  - content: 機制定位誠實校正為「可觀測性+摩擦+一個地板」而非「機械自我終止 oracle」;severity 是忠實轉錄審計員 max finding、無寫入端驗證
    id: d2
    context: r1 深層 blocker(R1-BLOCKER-2):原宣稱「機械自我終止」過度;severity 自報、想早收工的編排者可記假 clean——這跟 canary「植入者忠實判定」是同一個沒閉合的迴歸
    why_chosen: 對「無人看顧的自動 loop」夠用(終止從不可查的人判→可查的條件);對「刻意作弊」本就不設防、不該假裝防竄改;誠實標清天花板免下游過度信任
    decided: 2026-06-19
    valid: true
  - content: missed 輪靠 tail-K 機制自然重置乾淨連續數(missed 必 kind!=caught 故落窗內即擋收斂),無需特例
    id: d3
    context: 第六輪 dogfood 實況逼出(R6):一次漏抓 canary 該讓乾淨連續數歸零,否則放水輪被忽略
    why_chosen: tail-K 已天然涵蓋——missed 在窗內就不收斂、隨新輪滑出才放行;加特例反增複雜度
    decided: 2026-06-19
    valid: true
  - content: loop next 要印「帳上最後記到的審查材料(第 rN 輪):<路徑>」,取★最後一筆有 spec_path 的★而不是最後一筆(那個欄位是選配,r1 記了 r2 沒記時取最後一筆會印成「沒記」,語意完全不同);完全沒記要明講不准靜默省略(不然接手的人分不出是帳上沒記還是工具沒印);檔案已不存在要標出來;「少了 --spec」那句提示直接把可貼上的完整指令補完。措辭必須帶輪次——loop next 說「接下來第 N 輪」而帳上那筆是第 N-1 輪的材料,不帶輪次會被誤讀成下一輪要審的東西。
    id: d4
    context: 一個只拿到編號的新 session 跑 loop next,拿到的東西已經夠它直接派工(狀態/分級/第幾輪/幾個人/席位家族全有),唯一斷掉的一步是「在審什麼」——而那個資訊本來就在帳上,只是沒印,接手的人要自己去 tail 帳本。另一個 session 做「新 session 只拿編號能不能接手」的實測時發現的。
    why_chosen: 取最後一筆有值的:實測本庫 209 個迴圈有 0 個落在兩種取法的差異上,所以今天結果一致——但欄位是選配的,一致是現況不是保證,安全取法不花錢。跨輪換過路徑的 10 個迴圈全是每輪各自的快照,取最後一筆是對的(舊輪的路徑對下一輪是過期資訊)。
    decided: 2026-09-07
    valid: true
related:
  - "[[Issues/loop-next吐不可宣告的tier]]"
about_code:
  - scripts/lumos
aliases:
  - canary record
  - loop status --need
  - K-streak 收斂
  - caught missed 記帳
---
# loop-convergence-recording

收斂留痕(Convergence Recording)—— lumos 治理朝 **loop engineering** 方向的 **Component A**(機械層):把對抗審計 loop 的終止判準從「人在判」變成「lumos 從紀錄機械算出、可查詢」。

源起:lumos 治理大方向 memory `lumos-governance-direction-loop-engineering`(朝自主/無人看顧的自我檢查 loop)。非由單日日報 gap 直接觸發——2026-06-19 日報的 gaps/loop_lens 聚焦記憶完整性(STALE/記憶污染/HEARTBEAT),與本功能相鄰但不同路;本設計稿明載其角色來自 loop-engineering 方向。reportProvenance 見回報。

## 定位
- 審計 loop 的終止(「審穩了沒」)原本人在判,無法自我終止、不留痕、無法事後查。
- 收斂留痕 = 每輪審計記下(canary caught/missed + severity)+ 由 lumos 從紀錄算收斂。
- **只做 Component A**(lumos 機械原語)。Component B(編排 skill,讓每個計畫自動進 loop、問 `lumos loop status` 決定停不停)另立子專案,消費 A。

## 資料模型(複用,不新增 log)
複用既有 `.canary-log.jsonl`。`lumos canary record` 的選用鍵（2026-07-21 M1包 起共七類：`loop`/`severity`/`findings`/`round`/`capture_counts`/`clusters`＋M1包 新增 `reviewed_sha256`/`result_sha256`（`--spec`/`--reviewed` 成對）/`tokens`/`wallclock_min`/`tier`（定錨欄），見 [[Projects/loop機械脊椎M1包_計劃]]）＋2026-08-26 自主迴圈結局帳兩鍵：`outcome`（封閉列舉 13 值，主類 converged/unconverged/tier-blocked/skipped/pipeline_fail 帶細類；寫側白名單擋未宣告值）/`usd`（該輪實際美元），供 `run_ledger` 七天彙總回讀，見 [[Projects/自主迴圈修理_計劃]]。初版**兩個選用鍵**:
```
lumos canary record caught|missed|none --loop <id> --severity clean|minor|major|blocker [--auditor] [--token] [--note]
```
- `--loop <id>`:把這輪歸進某設計 loop(slug)。
- `--severity`:這輪審計員自己標的**最嚴重** finding(忠實轉錄其 max,非編排者獨立意見)。
- 寫入時 `if loop: rec["loop"]=loop` / `if severity: rec["severity"]=severity`(沒給就不寫鍵 → 舊 ad-hoc canary 行為不變)。

## 收斂計算(`lumos loop status <id> [--need K]`,K 預設 2,唯讀)
讀 `.canary-log.jsonl` 的 **append 序**(不 ts-sort)、篩 `rec.get("loop")==loop_id` 嚴格等值、tail-K 算收斂:
- **CONVERGED ⟺ tail-K 滑動窗(最後 K 筆)全為 `caught` 且 `severity∈{clean,minor}`**。canary 抓到=審計員醒著;無 blocker/major;**缺 severity 視同未收斂**。
- 否則「⏳ 還需 N 輪」,N = need − (從尾往回連續合格的輪數);最後一輪就髒 → N=need(髒輪不讓 N 虛低)。
- 記錄數 < K(含**無記錄=還沒開始審**)→ 未收斂 exit 1。
- `--need` 防呆:`need = max(1, need)`(< 1 夾到 1,不算參數錯)。
- 輸出:第一行 status,接著每輪一行 tab 分隔(`順位\tkind\tseverity\tts\tnote`)當留痕,讓 B skill 不必 screen-scrape。
- **exit code**(給 B 機器讀):`0`=CONVERGED、`1`=未收斂(含無記錄)、`2`=真錯誤(argparse 錯 / 檔讀不到)。「沒記錄」與「I/O 錯」分開 → B 能分辨「該起一輪」vs「基礎設施壞了」。

## missed × tail-K(無特例的自然重置)
`missed` 也算一輪、且 `kind!=caught` 必不合格 → 一個 missed 落在 tail-K 窗內就擋住收斂,直到它隨新輪滑出窗外。效果 = 一次漏抓 canary 自然重置乾淨連續數(dogfood 第六輪逼出)。

## gov 串接
`cmd_gov` 的第 4 源(canary mapper)`detail` 必附 loop/severity 且**放最前**(避 `[:50]` 截斷):
`f"loop={d['loop']} sev={d.get('severity','?')} · " if d.get("loop")` + auditor/note。舊記錄無 `loop` 鍵 → 前綴空、行為同現在。

## 已知限制(誠實天花板,兩層)
1. **完整性**:收斂只證明「連 K 輪醒著的審計員沒找到 blocker/major」,**不證明沒有更深問題**。完整性靠多輪+多視角的 loop 本身,不靠把門檻調嚴。
2. **整合性**:`severity` ★2026-08-26 起有寫側機械驗證(報告宣告行↔帳面,低報拒帳;見摘要 KEY)★——原「自報、無寫入端驗證」已拆一半;殘餘=報告與帳同出編排者之手,擋疏忽不擋共謀,CONVERGED 仍非防竄改正確性證明、**不是 tamper-proof**。
→ 定位:可觀測性+摩擦+一個地板,**不是 oracle**;對無人看顧 loop 夠用,對刻意作弊不設防(非目標)。

## 相關
- 設計稿:`docs/design/2026-06-19-convergence-recording.md`(canary-護審計 7 輪、用本設計自己的 K=2 判準收斂)。
- 實作落點:`scripts/lumos` `cmd_canary`(+loop/+severity threading)、`cmd_loop_status`、`cmd_gov` canary mapper、`loop` subparser。
- skill 串接:lumos-project-notes 技能的「設計審查迴圈」與「代碼審與推送」兩份指令子檔(怎麼記每一輪、怎麼用 `loop status` 看收斂)。
- 方向 memory:`lumos-governance-direction-loop-engineering`。

## 載體席的引句要全錨,而且記帳當下就驗(2026-09-06)

**背景**:多席同一輪時,只有一席帶處置清單,它等於宣告自己是全輪的帳本載體。規矩一直寫著「記帳前先跑引句檢查,挑每句都對得回審材的那席當載體」。

**踩到的事**:我三席的引句檢查全跑了,結果也印在眼前——一席全錨、兩席各有句子對不回去。然後我還是挑了對不回去的那席。**跑了檢查,但沒拿檢查結果去做決定。**

**為什麼這個錯特別貴**:帳本是只進不出的。閘在讀側照樣會抓到,但那時帳已經寫進去,撤不掉,**只能換迴圈編號把整輪所有席重記一次**。

**現在的做法**:把讀側那道檢查往前挪到寫帳之前。帶處置清單的那一筆如果有引句對不回快照,記帳當場擋下並指路。**代價從「整輪重記」降成「換一席再敲一次」。**

- **只驗載體席**。其他席的引句本來就允許對不回去——那只是不採信,不擋。
- **零引句的乾淨輪不受影響**(抽不到引句就不進這道檢查)。
- 訊息刻意寫成「這席不適合當載體」而不是「這席在造假」。對不回去最常見的原因是**引了既有程式碼**(用來說明「專案本來就有這個做法」),它不在只含改動的快照裡,這種引句不算編造。

**對測試的連帶影響(值得記,因為它是設計訊號)**:加了寫側擋之後,「載體引句對不回去的帳」用現行指令已經產不出來。而閘讀側那道檢查防的正是這種帳,所以驗它的測試改成**直接把帳寫成壞的**——理由是這種帳現在只可能來自舊版本、手改或竄改,這樣建假資料比繞過寫側更貼近真實威脅。工具是測試檔裡的 `_ledger_patch_last`。

## ★記帳是收工動作,不是中途動作★(2026-09-07,同一天踩三次)

`canary record` 會把 `--report` / `--intake` 這些卷證的 sha256 綁進帳。帳是只能加不能撤的,
**所以記完帳之後再去動那些檔案,整輪的留痕就作廢**,而且救不回來:

- 補記一輪 r2 沒有用——處置閘是**逐輪**看的,r1 壞了就永遠壞著(實測過)。
- 唯一的處置是**換編號重記**(這篇別處已經寫過),但那會在帳上留下作廢的編號。

2026-09-07 一天之內踩三次,三次都是同一個動作「想到什麼再補一句」:

1. `code-batch13` — 綁到的席報告其實是子代理的**完整逐字稿**(我把 `.output` 直接複製過去、
   沒看內容),換成真正的報告本體之後 sha 不符 → 換成 `code-batch13b`。
2. `code-batch13b` — 記完帳又往 intake 追加「帳本編號換過一次」那一段 → sha 不符。
3. `code-batch14` — 記完帳又往 intake 追加「閘過之後又改了一次」那一段 → sha 不符。

最後兩批分別換成 `code-batch13c` / `code-batch14b` 才過閘。帳上留著四個作廢編號,
那是這件事發生過的證據,不刪。

**收束**:按下 `canary record` 之前,intake 要**寫完**——包含「我後來又發現什麼」
「我判錯什麼」「留痕紀律哪裡沒做到」那幾段。這幾段恰恰是最容易事後才想到的,
而它們一補下去就把整輪作廢。想補的時候先問一句:這一輪記帳了沒?

**順帶一條**:存席報告之前**打開看一眼**。子代理的 `.output` 是 JSONL 逐字稿不是報告,
存錯了 `quote-check` 會出現一堆莫名其妙的錨不到(它從逐字稿裡撈到各種中間文字當引句),
而那個症狀很容易被誤判成「席位引錯了」。

REVISIT:2026-10-21 補上 loop replay --freeze 寫入端的 --note 防線:提前檢查與真正歸檔之間若有另一個凍結先寫好判定檔,沒帶 --note 的那邊會歸檔舊檔後在 note.strip() 崩潰、繞過重凍要帶理由(代碼審 code-凍結暫存檔清理 r3 正確性席);另開小修正,在 _replay_write_verdict 歸檔前或 _refroze 有值時再判一次 [closed:2026-10-08 寫入端歸檔前再判一次 --note,擋下訊息抽成 _replay_refreeze_blocked 兩處共用;t_loop_replay_freeze_race_needs_note]
REVISIT:2026-12-08 查治理帳與回報有沒有「同一個編號的判定檔被另一個凍結無聲覆蓋」(寫入端 target.exists 與 os.replace 之間的空檔,主線原本就有;代碼審 code-凍結並行重凍防線 r1 正確性席);有一筆就改成 os.link 不覆蓋建立、撞到 FileExistsError 走重凍路徑

## loop next 的人數以應派名冊為準(2026-10-13)

WHY:loop next 印的「這輪要 N 人審」與 --json 的 width/min_seats,新迴圈從應派名冊數(佔人數的必派席;名冊為空才退回 _TIER_PARAMS;複看輪先把名冊縮成一位審查員加必派的資安席再數);首筆帳在 panel 閘退役日前的舊 panel 迴圈維持 _TIER_PARAMS 原值 [出處:2026-10-13 一般分級代碼審記帳帶了 --round,人數印 3、名冊只列一位審查員;第一版連 panel 閘的最少人數一起改(r1 單審席:放寬舊迴圈的閘),第二版只改印的數字(r2 單審席實跑出印 1 人、閘要 3 人)] [因:新迴圈代問處置閘,處置閘不收最少人數,照名冊不會改到判定;舊迴圈代問 panel 閘,這個數字就是每輪最少人數,改它等於改收斂判準,要走設計審] [不選:只修一般分級代碼審那個組合——其他組合目前剛好一致,但同一個病根] [test:t_loop_next_width_matches_roster]

## 引句判準蓋在帳上(2026-10-13,[[Projects/引句錨定整段比對_計劃]] 第一階段)

WHY:載體列寫入時蓋 `quote_rule=<判準版本>`,處置閘與回放照帳上的章選判準(沒有章=legacy,章值不認得=判失敗);寫側用哪一版由程式常數 `_QUOTE_WRITE_RULE` 決定,第一階段是 `legacy`(行為不變) [出處:Projects/引句錨定整段比對_計劃 d1 與設計審 r1–r4] [因:判準跟著程式走時,換判準要嘛推進回放引擎版本(全部黃金抽查跳過重算),要嘛用時間切換(合入當天與時區兩個坑);章在帳上,回放的決定性由章保證] [不選:推進 _REPLAY_ENGINE_REV、時間切換、寫側判準放設定檔(寫壞就悄悄退版,帳只進不出)] [test:t_quote_full_span_rule_stamped_on_ledger] [test:t_quote_full_span_replay_follows_stamp]
RULE:蓋過章的判準不再改它的判定,要改就新增版本值與分支、舊分支原樣留著;只修丟例外不改判定的錯不算 [依據:審計] [since:2026-10-13] [retire:when-symbol:scripts/lumos::_quote_rows_full_span_v1] [confirmed:2026-10-13] [test:t_quote_full_span_v1_pinned]
WHY:處置閘遇到判準本身丟例外時判失敗、不 traceback,回放因此算出跟凍結時不同的判定、週跑報邏輯漂移(紅燈);寫側主檢查丟例外照原政策往外傳 [出處:引句錨定整段比對設計審 r4 邊界、回滾兩席] [因:原本只接住讀檔錯誤,判準一壞就整支 traceback,週跑把它歸成一般錯誤不當紅燈] [test:t_quote_full_span_rule_stamped_on_ledger]
WHY:寫側用引句判準擋下載體(含零引句)時記一筆 canary blocked 事件,note 以 `quote-rule:` 開頭,帶另一版判準算出的 kind、出問題引句的前 60 字與報告指紋;`gov --stats` 的寫側擋下多一格「引句判準」,先判 note 開頭再分其餘四格(2026-12-24 多了「行數跟派工單對不上」) [出處:引句錨定整段比對設計審 r4 接手的人席] [因:擋下那一刻是唯一確定讀得到報告原文的時候,事後報告常被退回重寫覆蓋;第二條 REVISIT 要靠這筆判真抓或誤傷] [test:t_quote_full_span_block_event_and_stats]
WHY:引句判準遇到記憶體不足(`MemoryError`)在處置閘與寫側求 kind 兩處一律照常往外丟,不當成判準丟例外 [出處:代碼審 code-引句錨定整段比對 r1–r3 資源、架構對齊席] [因:暫時性資源不足若被當成判準失敗,會被凍成判失敗的標準答案] [test:t_quote_full_span_rule_stamped_on_ledger] [test:t_quote_full_span_block_event_and_stats]
REVISIT:[when-status:Projects/引句錨定整段比對_計劃=done][by:2026-12-31] 第二階段合入時把本節與〈載體席的引句要全錨〉那節補上「只保證引號裡面那段」並改寫成現況(第一階段寫側仍是舊判準,不能先寫)

## 記帳的輪次一條規則與幾個記帳小修(2026-10-15,[[Projects/記帳與迴圈工具小修_計劃]])

WHY:分級 standard/high 的迴圈每筆記帳都帶 `--round`;寫進去會讓迴圈「有的帶、有的不帶」、或 standard/high 第一筆沒帶輪次,`canary record` 當場擋(rc2、不寫帳、留 canary blocked 事件 `round-format:<原因>`)[出處:[[Projects/記帳與迴圈工具小修_計劃]] d1;前端示範照 `loop next` 的一般分級代碼審範本記了沒輪次的帳,整個迴圈判不了、換編號重記三輪] [因:處置帳必綁輪次,無輪次帳一寫進去讀側就判不了,帳又撤不掉] [不選:只改範本(手打照樣中毒);處置帳放寬成不帶輪次(2026-08-26 為關低報繞道才規定必綁)] [test:t_canary_record_round_format_mix_needs_round]

- 判法一支:`_loop_round_format` 回 empty/all/none/mixed,數法是 `"round" in r`,**結局帳列不算**(讀帳入口用 `_is_outcome_row` 濾掉,判法本身不再濾;結局帳結構上不能帶輪次,原本照算會讓帶輪次的迴圈寫完結局帳就卡死——代碼審 r1 通才 1)。寫側、`loop next`、`loop status --panel`、處置閘(含回放直接呼叫)與跑滿上限提示的範圍全用這一支,讀側也一律先濾結局帳。
- 寫側 `_round_format_write_block`(`cmd_canary` 裡獨立一段,條件 `loop and outcome is None`,讀帳那一次跟「載體最後記」共用):帳讀不懂就擋(這個編號自己有壞列只擋這個編號;整本不是 UTF-8 時任何帶 --loop 的記帳都擋,訊息講「審查帳讀不懂」——讀側也整本判不了);會變成混用就擋,下一步分三種講(補上 --round/拿掉 --round/換新編號——處置帳寫進全無輪次的迴圈、或迴圈已經混用時只能換編號;結局帳不算進既有筆數);有效分級(帳上定錨,沒有就取這筆 `--tier`)是 standard/high 而沒帶輪次就擋,帳上全無輪次的舊循序代碼審補 standard 照舊放行;code- 第一筆沒帶 `--tier` 也沒帶輪次就擋。light 不規定格式(待決問題 Q1)。結局帳(`--outcome`)整段跳過。
- 讀側的格式衝突守衛(分級 high 定錨、帳上卻全都沒帶輪次 → `loop next` rc2)現在只會碰到寫側上線前留下的舊帳;寫側已經擋這種記法,所以測它的 `t_m1_codeloop_r1_fixes` 第 2 步改成直接把舊格式列寫進帳檔,並多驗一句記帳指令確實擋下。
- `loop next`:全新編號的 code standard 不再走循序(`seq` 只留給帳上已有、而且全部不帶輪次的舊迴圈),`record_cmd`、`disposal_cmd` 帶 `--round r1`;文字輸出多印 `disposal_cmd`;派工階段多一個 `hints` 清單(`_loop_next_hints`:高風險代碼審的資安包與記帳順序、設計審先排乾再凍結);範本的 `--snapshot`、`--scope-lines` 佔位字寫明拆包審時填該席那一包,處置範本也帶 `--scope-lines`。名冊 `("code","standard")` 的 mode 改叫 `single`。
- 集合旗標:none 是保留字(d3,代碼審 r2 之後)——整串只寫 none 是「一條都沒有」(`--folded-set`/`--accepted-set`/`--regression-set` 當空集合);任何清單出現叫 none 的發現 id 一律擋(`_none_reserved_lines`)。`--regression-set` 只收 `code-` 開頭的編號(判法同 `--finding-source`)。
- 代碼審 r3 之後(2026-10-19):讀回自驗切行改走 `_ledger_lines`(`splitlines` 會在 U+2028/U+2029/U+0085 把剛寫的那一列劈開、已寫進帳卻報落盤自驗失敗),同族讀帳檔內容的地方一起換、原始碼守衛 `t_cap_retro_r3_ledger_lines_everywhere` 加嚴到抓「先 decode 再切」;結局帳入口清單擴到 verify-progress、loop list、canary-stats、首筆時間、severity-check、逃逸歸因(清單寫在 `_is_outcome_row` 註解);印給人照抄的迴圈編號全檔都走 `_rf_qloop`(含跑滿回顧兩處);`cmd_canary` 讀帳改成參數驗完讀一次、照 `rows=`/`rows_err=` 往下傳(不用閉包快取),編排者對帳與 regression 第一輪檢查排在輪次規則之後,帳壞由輪次規則統一擋、只有結局帳帶 `--orchestrator` 時另擋。
- 讀帳入口:結局帳(`_is_outcome_row`)跟規格閘留痕一樣在讀帳入口濾掉——`_canary_ledger_scan`、`_loop_status_read`、`loop replay` 的讀帳、`_spec_gate_ledger_index`;呼叫端不再各自濾。`canary record` 整本帳只讀一次(用到才讀、參數驗過才讀,跑滿回顧、`--orchestrator`、`--regression-set`、輪次規則、載體最後記、定錨留痕共用),寫入時帳尾沒換行先補換行(`_ledger_tail_needs_newline`),讀回自驗只讀新寫的那一段。帶處置帳的迴圈也寫得進結局帳(定錨留痕那道排除結局帳)。擋下訊息裡照抄的編號先 shell quote、不截斷(`_rf_qloop`)。
- 記帳成功後,帶了 `--report`/`--snapshot`/`--intake` 的,stderr 提醒一行「指紋已經寫進帳,更正另開一份檔」;超過範圍軟上限的提醒多一句拆包審時填該席那一包;填成整份什麼時候會擋,見 [[Systems/canary-audit]]。
- 「載體最後記」([[Projects/代碼審minor解綁_計劃]]):同一輪已經有帶 `--finding-source` 的載體之後,再記同輪任何一席都擋——新報告會讓逐條放行的核對失效;要補只能記下一輪。被擋的是資安席時多印一句「記到下一輪(例如 r2),已到上限先 cap-decision」(看過之後又改、上限後第一輪就是複看輪或補看輪時不用先記,訊息裡有寫),判斷不動。
- REVISIT:2026-12-15 數這段期間新增的 scope_oversize 帳列裡同輪派工單是拆包(各席材料不同)的有幾筆;還有就另開計劃擴 _roster_dispatch_entries 回每席材料,在記帳當下核對 [closed:2026-12-22 跟記帳小修那份計劃同一件事,數完另開問題單]

## 發現出自哪一席(2026-11-21,[[Projects/代碼審發現記出處席位_計劃]])

WHY:載體記帳多一欄 `finding_seats`(`--finding-seat <id>=<席名>`,可重複),生效日後新開的代碼審迴圈必填,處置閘與任何推送前閘都不讀它 [出處:[[Projects/代碼審發現記出處席位_計劃]] 設計審 r1] [因:審查帳記得住每條發現的去向、記不住是誰報的,逐席沒用率只能靠「只有一席報東西的輪」猜] [不選:沿用 `--finding-source`;規定編號字首等於席位;只提醒不擋] [test:t_canary_record_finding_seat]

- 寫側兩段:形式與涵蓋在 `cmd_canary` 的處置集合區呼叫 `_finding_seat_parse`(跟 `--finding-kind` 同規矩,給了就要涵蓋發現清單加重現不到清單);必填與席名比對在讀同迴圈帳之後的 `_finding_seat_write_block`(必填那半拆在 `_finding_seat_required_block`)。必填=迴圈不是設計審(`_roster_kind`,`code` 開頭看不出的從嚴)、首筆帳(沒有帳就看本筆)不早於 `_FINDING_SEAT_SINCE`;帳上有時間讀不動的列時判不了生效前後,不放行。席名去空白、NFC 後比同輪帳上的 `auditor`,帳上存比中那筆的原字串。沒帶 `--loop` 卻帶 `--finding-seat` 直接擋(沒有同輪帳可對)。三種擋下留 canary blocked 事件 `finding-seat-missing`、`finding-seat-unknown`、`finding-seat-badts`,在擋下處直接呼叫 `_gate_event_or_warn`(跟 `refuted-set-missing` 同寫法),迴圈名與席名過一次既有的 `_esc_clean`;本筆時間早於生效日就直接不必填,帳上有壞時間的列也不擋(生效日退回 9999 時才真的變回選填),本筆不早於生效日才看首筆與壞列;席名比不中時列出的同輪席名用 repr 印。派工與記帳的席名不帶輪次(寫 `正確性-sonnet`)。
- 生效日常數比帳上時間,寫法同 `_SECURITY_SEAT_SINCE`;另有 `LUMOS_FINDING_SEAT_SINCE` 覆寫,只有測試執行器認(2026-12-28 起,一般執行設了沒作用;收純日期或帶時區時間,純日期當台北 00:00,跟其他 `*_SINCE` 一樣),測試總檔預設 `9999-12-31`,既有造帳測試停在生效前。覆寫把照常數本來要填的那筆推遲時,stderr 提醒一行並留 canary warned 事件 `finding-seat-since-overridden`(覆寫有生效時事後查得到)。覆寫收純日期又比帳上時間,是兩種既有生效日寫法的組合:帳上時間要跨時區比得對(`_SECURITY_SEAT_SINCE` 那套),測試又要能推到未來(`_choice_since` 那套)。
- 讀側:`_GOV_FIELD_TYPES` 與 canary mapper 都收這欄,型別檢查共用 `_finding_sources_typed`(值是字串清單)。`gov --stats` 的「逐席沒用率」段(`_render_seat_noise`,窗口、取載體、計數各拆一支 `_seat_noise_window_start`/`_seat_noise_carriers`/`_seat_noise_counts`):近 56 天(跟 `--since` 取較短)、每筆載體列各算一次(id 每輪重編,不跨列去重)、同一 (迴圈, 輪) 只取最後一筆、折入=有用、放行或重現不到=沒用、席名先去前後空白與 NFC,再只去夾在角色與模型尾碼之間的輪次記號(`_seat_noise_name`,線性、不用會回溯的尾端正規式;尾碼開頭的 `r2-`、中文角色尾巴緊跟的 `r2`/`2`;數字自成一段的 `正確性-2`、`外家codex-5`、模型名裡的數字與英文字尾的 r 不動;舊帳裡 `鏡頭1`、`鏡頭2` 這種鏡頭編號跟輪次分不出來,會併成同一列,新席名照規定不帶編號)、不併模型、沒有迴圈的列不算、不到 10 條標樣本少、沒資料整段不印。
- `loop next` 的載體範本在不是設計審時多印 ` --finding-seat <id=席名>`;派工階段的提示清單對每個分級的代碼審都加一條「載體最後記、席名不帶輪次」(所以 high 代碼審現在印三條,[[Projects/記帳與迴圈工具小修_計劃]] S27 寫的「兩條」是它當時的範圍)。
- 逐席段自帶 56 天窗口(誤報段另自帶 90 天窗口、起算點同一支算法;每席 token 與折入數段不吃 `--since`、改用依據判讀的生效日當切點;補看段也不吃 `--since`,用「審過的內容」的生效日當切點;其餘統計段只吃 `--since`):使用者 2026-11-21 裁「只看近期」,模型換代才不會跟舊數字混在一起;窗口從 gov 傳入的起算點與現在往前 56 天取較晚的。
- [[Systems/canary-audit]] d4 否決的「跨期統計/席位信譽」不涵蓋這一欄(使用者 2026-11-21 裁,差別寫在計劃〈舊否決比對〉)。

