---
type: system
status: done
created: 2026-06-26
updated: 2026-12-28
self_audit: sonnet/2026-08-21
about_code_stamp: batch-2026-08-23/2026-08-23/c7db662e286f
tags:
  - type/system
  - status/done
  - risk/守衛面
  - scope/guards-gates
verified_by:
  - "[[Verification/2026-06-19_reversibility-governance-ledger]]"
  - "[[Verification/2026-07-10_審計loop研究硬化]]"
  - "[[Verification/2026-07-10_合約鏈補強234]]"
  - "[[Verification/2026-08-21_L4交叉審計30節點清帳]]"
  - "[[Verification/2026-08-21_doctor-run事件落地]]"
  - "[[Verification/2026-10-04_治理帳寫讀設計遭鎖競態擋下]]"
  - "[[Verification/2026-10-05_過期鎖安全接手實作驗證]]"
  - "[[Verification/2026-10-06_修正關卡便宜錯誤先回報_驗證]]"
  - "[[Verification/2026-10-06_修正關卡前置檢查主線CI]]"
  - "[[Verification/測試品質分支第二輪修復驗證]]"
summary: |-
  PITFALL:治理帳檔尾缺換行(磁碟滿寫一半、編輯器刪掉檔尾換行)時,下一筆追加會黏在半行後面,讀側把黏壞的整行當壞行丟掉——寫的一方回成功、事件卻等於沒記 [出處:2026-10-06 代碼審 code-審查跑滿回顧 r1 併發席實跑:人裁紀錄黏行後三個擋點全部失效] [根因:追加前不看檔尾] [修法:`_append_governance_log` 與 `_drift_ledger_append` 追加前呼叫同一支 `_ledger_tail_needs_newline`(安全開檔讀檔尾),檔非空且最後不是換行就先補一個;`_gate_event` 2026-12-04 起改在寫入那把 flock 獨佔鎖裡判帳尾(`_ledger_write_once(heal=True)` → `_ledger_heal_locked`,判法相同,見下面平行追加那條 PITFALL);帳尾檢查跟隨捷徑(版控帳寫入器跟隨捷徑追加,要看同一個檔;r3 合約、邊界席;啟用分段帳的專案不跟隨,分段是捷徑就不寫,見 [[Systems/分段帳]]),讀最後一個位元組用 os.lseek + os.read(os.pread 只有 Unix 有,r3 邊界席);`_append_governance_log` 遇到不能編碼的字串不丟堆疊(r3 正確性、邊界席),而且逐筆組、只略過不能編碼的那筆,同一批其他事件照寫,略過與寫不進去都在 stderr 講一句(r4 邊界席:原本整批組成一個字串,一筆壞就整批靜默丟光);code-loop 的 `_codeloop_gov_log`、`_codeloop_dispositions_gov_log` 後來也接了帳尾檢查與編碼例外;審查帳寫入器 `_jsonl_append_verified` 2026-10-15 起接了帳尾檢查(編碼例外還沒接),見 [[Issues/治理帳與審查帳其他讀寫函式的硬化缺口]]] [test:t_cap_retro_gov_tail_newline] [test:t_cap_retro_r3_writers_portable] [test:t_cap_retro_r3_gov_ledger_rule] [test:t_cap_retro_r4_gov_batch_skips_bad]
  PITFALL:鎖的「是不是我那一把」原本只比裝置與 inode 編號,Linux(ext4、tmpfs)刪檔後馬上建同名檔幾乎必拿到同一個 inode,別人剛換入的新鎖被認成自己的而刪掉;macOS 的 APFS 不馬上重用,所以本機綠、GitHub CI 與雲端必紅 [出處:2026-10-05 合併主線後 t_lens_spawn_failure_preserves_replacement_lock 在 CI 與雲端每次都紅] [根因:inode 編號不是唯一身份,會被重用] [修法:鎖檔第三行寫隨機識別碼,身份改成(裝置,inode,寫入內容),由 _excl_lock_is_mine 判(讀不到要回報清鎖失敗,不當成乾淨);寫到一半出錯的清理(_excl_lock_cleanup_failed)改成趁 fd 還開著比 inode 再刪、最後才關檔(開著時 inode 不會被重用,關檔後才比會把別人換入的空鎖當成自己的);釋放端在別的程序、手上沒有識別碼,照舊比第一行 PID] [test:t_lens_spawn_failure_preserves_replacement_lock] [test:t_excl_lock_creation_failure_cleans_own_file] [test:t_lens_spawn_failure_unreadable_lock_reports_cleanup_error] [同族:[[Issues/過期鎖接手可能雙持]]]
  PITFALL:度量式撤除條件在本機帳不在(新 clone、CI、被刪)時把走本機帳的閘數成零筆、誤報該撤 [出處:2026-10-04 代碼審 code-gov-ledger-split r1 正確性席實跑] [根因:暖機護欄只看版控帳最舊一筆] [修法:走本機帳的組合看本機帳的暖機起點(第二早的時間),本機帳不在就不判] [test:t_gov_split_review_r1_fixes]
  WHY:自動檢查跑出的例行觀察(通過、只提醒的 check-*、doctor-run 等,名單是 _GOV_LOCAL_PAIRS)改寫不進版控的 docs/.governance-local.jsonl,主動決定與硬擋留在版控帳 [出處:Projects/治理帳例行紀錄分流_計劃] [因:例行紀錄每次提交推送都弄髒工作目錄,CI 拿全新副本本來就讀不到] [不選:放 .git/ 底下(另一套路徑規則);整本帳不進版控(CI 要讀代碼審留痕)] [test:t_gov_split_routine_goes_local]
  WHY:_gate_event_fit 是跨閘共用的 4 KB 裁法,舊句檢查帳、筆記形狀擋的 relaxed 帳與回頭重讀有東西那一筆(第三個使用者,2026-10-09)共用、不另寫第二支;list_key 可給一串鍵、照順序丟(回頭重讀先丟 rows 再丟 layer1_fps,各記自己的旗標);留幾筆用二分找——原本逐筆丟再重量是平方時間,補括號的行一多推送閘會卡幾十秒(代碼審 r1 四席實量) [出處:2026-10-03 [[Projects/舊行尾追加不算新寫_計劃]]] [因:兩道閘各寫一支裁法會分岔(設計審 r3 架構席)]
  WHY:[2026-10-02 Projects/代碼審修正關卡第0步_計劃]新閘名 fix-check(kind passed/warned/skipped-env、hard false,欄位 loop/round/record_sha256/head_sha/secs/failed_items/token);讀端對它吐 token(同提交連跑兩次不被折成一筆),_GOV_FIELD_TYPES 補 record_sha256/head_sha/secs/failed_items——加之前掃過本機全部帳沒有型別衝突 [test:t_fix_check_gov_event]
  KEY:[2026-07-10]signoff 簽核留痕(validation 那半:lumos signoff → .signoff-log.jsonl+frontmatter signed_off;gov 第6支load)
  KEY:[2026-07-10]gov 加 canary 分帳段(per-auditor caught/missed+missed-rate+type 分佈;missed-rate 一級指標)
  FLOW:① 可逆性 — Systems KEY 行標 ★IRREVERSIBLE★/★CHECKPOINT★ + [rollback:decisions]/[guard:decisions] → doctor Check R / lint 強制 → ③ findings 經 doctor(僅 --ci)寫進治理帳(啟用分段的專案寫在分段,見 [[Systems/分段帳]])→ lumos gov 唯讀彙整查詢 [來源:人工] [confirmed:2026-12-23]
  KEY:可逆性走平行函式 extract_reversibility,完全不碰 extract_contracts 的 7 個 callsite(invariant 合約家族零靜默失效)[test:t_reversibility_doctor]
  KEY:不可逆標記缺實質回退 → doctor --ci / lint error(硬擋);兩軌任一合規即放行:[rollback:decisions](事後回退)或 [guard:decisions](事前冪等/核可閘)[test:t_reversibility_guard_doctor]
  KEY:checkpoint 標記缺回退只 warn_soft(印但不計 issues)→ doctor --ci 仍 rc0;新增 warn_soft 因既有 warn 會 issues+=1 在 --ci 下誤擋[test:t_reversibility_doctor]
  KEY:可逆性標記僅限 type=system;標在 Issue/Verification → error 標錯型別;type 缺失/非字串不崩不誤報
  KEY:[rollback:]/[guard:] v1 唯一支援形式 = decisions,語義=本節點 decisions[] 有 ≥1 條非空 rollback/guard 內容;其他 ref 值視為未解析
  KEY:lumos gov 唯讀彙整器,不合併寫入路徑(避 bash+python 多寫者搶檔 race);來源見下一行(本數以 count 標記為準);dedup 在讀時做
  KEY:gov 彙整多本帳(7 源 <!--lumos:count=7 re=(?m)^\s+load\((?:\"|CI_LOG_NAME|GOV_LOCAL_LOG_NAME) in=scripts/lumos-->:bypass/governance/governance-local/signoff/kill/canary/ci,ci 與 governance-local 檔不在就跳過;★原記 7 源含 rot-queue,2026-08-22 該 loader 拆除(寫帳的 verification-rot-check 8/21 已撤、本機無此檔,留著只是假名額)——Check N 當天就抓到數字漂,由另一個 session 順手修★),★(2026-08-21 程式碼實證)帳檔**已被 git 追蹤**(bypass/canary/governance/signoff 在 `git ls-files` 內)——原記「皆 gitignore local-only」已不成立;**根因**=scaffold 把 ignore 清單寫在 vault 內、帳檔在上一層 `docs/`,從未生效(同日修,新專案起生效;本 repo 維持追蹤,見 [[Verification/2026-08-21_doctor-run事件落地]])★;仍是本機開發可見性工具,非合規物;L2 無 node、L3 以 Verification 為鍵 → 對 Systems 為部分視圖
  KEY:Check H(後加)僅 --ci 掃 git diff,正則命中疑似不可逆動作(prod/smtp/DROP TABLE…)而無不可逆標記時軟提醒,不擋
  WHY:[2026-09-28 Projects/存量漂移防線_計劃]閘名單加 drift-check:存量漂移守衛的擋下、提醒、跳過、表態都記在這個閘名下;放行不寫帳(同筆記形狀擋;筆記形狀擋 2026-10-03 起推送時舊行尾補括號減掉違規另記 relaxed,見 [[Projects/舊行尾追加不算新寫_計劃]]),doctor Z 段也不寫——存量每天唸同一批會被週報升級成噪音
  KEY:gov 去噪(2026-07-24,呈現層——帳本身一筆不動):advisory(軟/warned/無 token 無 detail,如 Check S 每次 doctor 全名單重喊)同(日,gate,kind,node)跨 commit 折 ×N、同群 >6 節點收單行摘要「N 節點(前3…) ×次數」;--full 回完整逐筆(審計逃生口)。canary/kill/signoff/L2 有 detail/token 恆逐筆;canary 分帳不受影響。實測本日 300 筆→17 行 [test:t_gov_denoise]
  KEY:對抗層增量帳(2026-07-26,borrow arXiv 2605.25665 實戰報告欄)=canary 分帳尾加「折入 N 筆缺陷[severity 分佈]|依審計員」——折入=caught 輪辯方裁決後存活折入的真缺陷(測試綠後仍被抓,天生=測試漏掉的);長期趨零=整套對抗機關裝飾品該砍,這是驗證層對自己的驗證。missed 輪不計;findings 欄 M1(07-21)前舊輪誠實另計。首跑真帳:近 90 天折入 866 筆(blocker 404/major 403/minor 59)——機關非裝飾實證 [test:t_gov_adversarial_increment]
  DEP:scripts/lumos run_doctor(Check R/Check H)｜cmd_lint(單檔 Check R)｜cmd_gov｜extract_reversibility/_rollback_resolved/_guard_resolved｜parse_decisions(吃 rollback/guard sub-key)
  DEP:文件四面同步 — graph-discipline.md 速查｜lumos-project-notes SKILL.md｜NEW_HINT[system]｜lint;漂移測試守衛(碼有強制 → 文件必須提)[test:t_marker_doc_sync](L4 審計 2026-07-24 修:原指 t_reversibility_drift 不存在)
  TEST:全套 1427 綠(2026-07-24);t_reversibility_lint/doctor/guard_doctor + t_governance_log_write/t_gov_query(無 reversibility 前綴)+ t_marker_doc_sync(文件漂移)+ t_gov_denoise(去噪)
  VERIFY:[[Verification/2026-06-19_reversibility-governance-ledger]]
  WHY:post-commit 寫跳過帳★不設 Python 版本下限★,2026-12-28 起整支純 shell、完全不叫 python [出處:[[Projects/最低Python版本改3.14_計劃]]、[[Projects/跳過說實話_計劃]]] [因:沒有 3.14 的機器正是最常用 --no-verify 的機器,這筆帳不能因為下限寫不進去] [test:t_hooks_block_without_python314]
  WHY:[2026-10-15 [[Projects/筆記指令健檢與規格閘小修_計劃]]]治理帳多一種事件 gate=spec-gate、kind=spec-gate-record(規格閘每次留痕一筆,欄位同審查帳那筆),不在 _GOV_LOCAL_PAIRS、寫進版控那本;doctor S12 段只讀 spec-gate-run,不受影響 [出處:規格閘留痕在乾淨 clone 不見] [因:這是推送閘要讀的留痕,不是例行觀察] [test:t_gov_readers_ignore_spec_gate_record]
  WHY:[2026-11-02 [[Projects/留痕驗過審查_計劃]]]code-loop 放行事件的 nodes 只在 pass 驗過判定或輕量放行時帶編號;舊事件、skip、沒有審查帳的專案都是空的,統計要限 kind=passed [出處:本案設計審 r2] [因:nodes 非空要能代表驗過] [不選:skip 也收 --loop]
  WHY:[2026-11-02 [[Projects/留痕驗過審查_計劃]]]pass 被擋落 `kind=blocked`、note 開頭 `pass-refused:`,會併進「硬擋 code-loop」計數且 gov 去重會折同提交連續擋下,要數就讀整本帳(`lumos ledger cat governance`,啟用分段後原檔只有舊的那半);2026-12-11 起另有兩個拒絕代碼 high-needs-loop(改動判 high、工作目錄沒有審查帳)與 tier-mismatch(迴圈定錨不是 high),同樣落 pass-refused:,算撤除條件時要分開數([[Projects/高風險改動要高風險審查留痕_計劃]]) [出處:本案設計審 r1] [因:撤除條件要資料] [不選:新開事件種類]
  WHY:[2026-11-03 [[Projects/紅燈版實跑三缺口_計劃]]]doctor 另起一段唸「治理帳被 git 忽略」(附蓋到的規則與自查指令),不併進本機帳那段,判法 _gov_ledger_ignored 放在帳檔這一區、比對工具與規格閘也呼叫它 [出處:mOrangePos 考場實跑] [因:治理帳被忽略讓 CI 讀不到代碼審留痕與表態、乾淨 clone 推送前找不到規格閘留痕,今天都靜默失效;本機帳那段的提示是叫人補忽略規則,方向相反] [不選:只在紅燈版提醒裡講(不用紅燈版的專案看不到)] [test:t_doctor_gov_ledger_ignored]
  WHY:預期值表簽核寫 signoff 閘 kind expected-signed(plan、table_sha、row_count、origin=human|ai、who、token),推送前沒簽寫 spec-gate 閘 kind expected-unsigned(hard);gov --stats 的「預期值表簽核:人 N 次、AI M 次」讀前者、「因為沒簽被擋」讀後者;plan、table_sha、origin 進欄位型別表 [出處:[[Projects/高風險測試證據加嚴_計劃]] 做法 4、5、d10] [因:不設金鑰、不防代簽,人抽離多少只能從統計看] [test:t_push_check_expected_ai_signed]
  WHY:expected-signed 事件多一個 voluntary 欄位(布林,只有自願簽寫 true)進欄位型別表與 _gov_row(跟 origin 同兩處登記);gov --stats 的「預期值表簽核:人 N 次、AI M 次」只數 voluntary 不為真的必簽,自願簽另印一行「自願簽 K 次」 [出處:[[Projects/規格閘四個卡點修補_計劃]] 範圍 3] [因:人簽/AI 簽兩個數是 [[Projects/高風險測試證據加嚴_計劃]] 撤除條件(AI 簽占比)的依據,自願簽混進去會稀釋或灌水] [不選:另立事件 kind(推送前讀簽只認 expected-signed)] [test:t_sgfix_gov_stats_voluntary_separate]
  WHY:post-commit 開頭先把 PATH 濾成只剩絕對項,它叫的 git 不會是 repo 根的同名檔(2026-12-28 起不叫 python) [出處:governance/review-reports/code-android寫法回合結束檢查/r6-資安-sonnet.md F1] [因:信任邊界見 [[Systems/hook信任邊界]]] [test:t_r6sh_path_attack]
  PITFALL:新功能把欄位登記進 _GOV_FIELD_TYPES 時,另一本帳有同名但不同型的欄位,那本帳每一行都被整行跳過、gov 靜默少算 [出處:2026-11-14 主線 CI t_ci_status_and_gov 紅(改動選擇點把 run_id 登記成字串,CI 回流帳的 run_id 是整數)] [根因:七本帳共用一張型別表,新增欄位時沒對各帳逐欄核對] [修法:run_id 收字串、整數與 null(ci-wait 等不到 run 時寫 null,代碼審 code-選擇點CI紅燈 r1 c1);新增欄位前除了把各帳逐行跑過新舊兩版型別表,還要核對各帳寫端會寫的值] [test:t_ci_status_and_gov]
  WHY:_gate_event 的版控分支改成整行先編成位元組、交 _ledger_write_once(heal=True)用一次 os.write 附加並核對寫入長度(heal 時開檔改讀寫、先拿 flock 獨佔鎖,鎖內判帳尾、要補的換行加在位元組前面),短寫、開檔或寫入例外都回 (False, 原因) 不往外丟;本機帳 _local_ledger_append 也走它(opener 給 _regular_own_fd,照舊擋捷徑、管線與別人的檔) [出處:[[Projects/選擇點變異平行_計劃]] 範圍 9] [因:choice-kill 平行時多個子程序同時追加同一份帳,文字模式的緩衝層可能把一行拆成幾次 write;一次 write 加 O_APPEND 讓每行從當下檔尾整行寫出(本機 3 程序各 300 行含 9000 位元組的行實測不交錯)] [不選:其他寫入器(_append_governance_log、_codeloop_gov_log、_codeloop_gov_append、_drift_ledger_append)一起改——不在平行的路徑上,另案] [代價:Windows 上新舊混寫的帳換行會混用 \r\n 與 \n(讀側兩種都認得)] [test:t_gate_event_concurrent_append] [test:t_choice_kill_parallel_ledger_short_write]
  PITFALL:平行追加治理帳時,Linux 上帳裡多出空行(3 程序各 300 行多出 12 行空行);macOS 本機不會 [出處:2026-12-04 PR #253 CI 全套第 15–16 份 t_gate_event_concurrent_append 紅] [根因:帳尾補換行在鎖外先讀最後一個位元組,Linux 上別的程序一次寫一大行時檔長一頁頁長上去,讀到寫到一半的行就多補一個換行] [修法:_gate_event 改走 _ledger_write_once(heal=True),開檔讀寫、flock 獨佔鎖、同一個代號判帳尾再一次寫出,關檔放鎖;沒有 fcntl 的平台不拿鎖] [同族:其他鎖外判帳尾的寫入器(_append_governance_log、_codeloop_gov_log、_codeloop_gov_append、_drift_ledger_append)不在平行路徑上,沒改] [test:t_gate_event_heal_waits_for_writer]
  WHY:本機帳名單多登記秘密掃描的兩種——沒檢查(skipped)與乾淨或沒有要掃的(passed);命中、沒掃、略過、放寬延後照舊進版控帳 [出處:[[Projects/秘密掃描與套件弱點接進推送前_計劃]] 範圍 1、設計審 r2 整合席與架構對齊席] [因:沒裝工具的機器每推一個 ref 都會記一筆,進版控帳會一直弄髒追蹤中的檔;乾淨不記就分不出掃過與沒經過這道閘] [不選:全部進版控帳;乾淨不記] [test:t_secret_scan_ledger_routing] [test:t_gov_split_pairs_drift]
  WHY:本機帳名單多登記介面契約差異閘(contract-diff)的兩種——沒檢查(skipped)與乾淨或三種不比(passed,用 why 欄分 clean、on-mainline、no-base、nothing-to-compare);有破壞、沒比到、只提醒、略過、放寬延後照舊進版控帳 [出處:[[Projects/CSharp介面契約差異閘_計劃]] 範圍 1 與要人裁第 19 項] [因:照秘密掃描同一個理由——沒裝工具的機器每推一個 ref 都會記一筆,進版控帳會一直弄髒追蹤中的檔;閘開著時每次都記一筆,統計才分得出沒跑與跑了沒東西] [不選:全部進版控帳;只有沒有基準與新加的才記] [test:t_contract_diff_clean_passes] [test:t_contract_diff_tool_missing_unchecked] [test:t_gov_split_pairs_drift]
  WHY:審查帳的依據判讀欄位 basis_items 最多 200 筆、每筆理由 200 字,並帶判法版本 basis_rev [出處:[[Projects/記帳依據判讀與誤報紀錄_計劃]] 設計審 r1 資源併發席] [因:帳只能追加,欄位沒上限會被一份大報告撐爆;判法改了舊筆改不回來,要靠版本在統計時分開] [test:t_basis_items_cap]
  WHY:審查帳的誤報欄位 false_positives 最多 500 筆、每筆理由 200 字 [出處:[[Projects/記帳依據判讀與誤報紀錄_計劃]] 設計審 r1 資源併發席] [因:帳只能追加,一份列了上千個編號的誤報行不能把一筆帳撐爆] [test:t_false_positive_logged]
  WHY:用環境變數跳過檢查時先寫帳再說話:寫成功才說已記,專案沒有治理帳或寫不進去都說沒有留下紀錄;十道檢查共用 `_skip_env_note` [出處:[[Projects/小缺口第一批_計劃]] 範圍 3] [因:原本先說已記才去寫、或寫完不看結果,沒有帳的專案看到的是假話] [代價:帳檔被換成指向黑洞裝置的捷徑時寫入回成功,照樣說已記] [test:t_skip_env_message_matches_ledger]
  WHY:提交跳過檢查靠「記號」認:pre-commit 擋下而且說了跳過會記時,在這個工作樹自己的 git 目錄寫 lumos-skip-promised,放行才清;post-commit 看到它就記一筆帶原因 [出處:[[Projects/跳過說實話_計劃]]] [因:git 不告訴任何掛鉤這次有沒有加 --no-verify;原本只認「有程式、沒筆記」,四種跳過三種說了會記卻沒記] [不選:提交後重查 3.14(每次多約 1.4 秒)、檢查通過才留收據(變基與挑揀會被誤記)、一開始就清記號(中途中斷會漏記)] [代價:兩支掛鉤要一起退版,只退 pre-commit 會讓正常提交一直被多記] [test:t_skip_after_block_is_recorded,t_skip_marker_cleared_by_next_check]
  WHY:跳過帳看操作紀錄(reflog)分辨是不是真的提交:開頭是 commit、或 repo 關掉了操作紀錄(空的)才往下判,有紀錄時沒衝突的挑揀、還原、變基不記 [出處:[[Projects/跳過說實話_計劃]] 設計審第一輪正確性席 F1] [因:它們本來就不跑提交前檢查、不是跳過,卻會叫 post-commit,只有程式的提交每搬一次就多記一筆,2026-12-28 前的跳過率因此偏高] [不適用:repo 特意關掉操作紀錄(core.logAllRefUpdates=false)時分不出來,只有程式的挑揀照樣多記] [test:t_skip_marker_only_real_commits]
  WHY:用 shell 手工跳脫組 JSON 只准 post-commit 寫跳過帳用,別本帳一律走 lumos 的 Python 寫入 [出處:[[Projects/跳過說實話_計劃]] 設計審第一輪架構對齊席 F1] [因:這本帳要在沒有 Python 時寫得進去,別本沒有這個限制;兩套並存會讓人猜該用哪套] [test:t_bypass_log_shell_json]
  RULE:post-commit 判「沒有記號的跳過」時,列檔要跟 pre-commit 用同一個指令(git diff --name-only)與同一個基準(提交前的 HEAD),合併與修改上一筆都不另開特例 [不適用:repo 特意關掉操作紀錄時認不出是修改上一筆,只能跟第一個父提交比] [依據:相容] [since:2026-12-28] [retire:when-gone:scripts/hooks/post-commit::diff --name-only] [confirmed:2026-12-28] [test:t_skip_rule_same_as_precommit] 理由:官方說改名偵測設定不管底層指令,混用會把正常提交記成跳過;來由見 [[Projects/跳過說實話_計劃]]
decisions:
  - content: 可逆性走自己的平行函式 extract_reversibility,完全不碰 extract_contracts 管線
    id: d1
    context: design-loop R1-BLOCKER-1 / R2-BLOCKER-A — 若把可逆性塞進 extract_contracts,其 7 個 callsite(Check T、cmd_contracts、guard 家族、_html_model)語義被牽動,有靜默失效風險
    why_chosen: 平行路讓 ★INVARIANT★/★DEBT★ 家族全維持原狀、零回歸;CHECKPOINT_RE/IRREVERSIBLE_RE 寫死對齊 INVARIANT_RE 形狀
    decided: 2026-06-19
    valid: true
  - content: KEY 行 [rollback:](獨立 extractor 自剝 tag)與 decisions[].rollback(frontmatter 欄位)是兩個不同結構的機制,實作分清
    id: d2
    context: design-loop R2-BLOCKER-B — 原稿把二者混為一談;[rollback:] 是指針、decisions[].rollback 是實際回退內容,_rollback_resolved 要求指針指到 decisions 真有非空 rollback
    why_chosen: 不碰 INV_TAG_RE/strip_test_refs(避動到 guard bind 比對語義);要求解析到實質內容,不能只是冒號後有字
    decided: 2026-06-19
    valid: true
  - content: ③ 治理帳改唯讀彙整器,doctor 是唯一新寫者且只在 --ci append,dedup 在讀時做
    id: d3
    context: design-loop R1-BLOCKER-3 / R2-MAJOR-2 — 原提案合併多 hook 寫入路徑,bash+python 多寫者搶檔有 race / schema 不一;且 doctor 非 --ci 不該寫(R2-MINOR-2)
    why_chosen: 既有 bypass-log/rot-queue 維持原樣;doctor 純 append(不必為了去重每 push 讀全檔)、gov 顯示時才 dedup(key=commit+frozenset(nodes)+gate+kind+token);非 git / 取不到 HEAD 則跳過寫入不報錯
    decided: 2026-06-19
    valid: true
  - content: CHECKPOINT 類 warning 走新增 warn_soft()(印但不計 issues),不走會計 issues 的 warn()
    id: d4
    context: design-loop R3-MAJOR-3 — run_doctor 既有 warn() 一律 issues += len,任何 warn 在 --ci 下會 rc1,會誤擋只有 checkpoint 缺 rollback 的情況
    why_chosen: Check R 只對 error 級(irreversible 缺實質回退、標錯型別)呼叫 warn(),對 checkpoint/懸空呼叫 warn_soft();回歸測 t_reversibility_doctor 斷言「只有 checkpoint 缺回退 → rc0」
    decided: 2026-06-19
    valid: true
about_code:
  - scripts/lumos
  - scripts/hooks/post-commit
aliases:
  - lumos gov
  - 治理帳彙整
  - 六本帳來源
  - 七本帳來源
  - 治理帳本機帳
  - signoff 簽核留痕
related:
  - "[[Projects/過期鎖安全接手_計劃]]"
---
# reversibility-governance-ledger

治理日報點名的方法論兩盲點，一起補：四道把關只問「有沒有寫、真不真」，不問**改動能不能安全收回**（可逆性）；治理訊號散在多個 hook，無法**一次查某節點歷來被哪幾道閘攔過**（稽核軌跡）。

源起：日報 2026-06-19（reversibility + audit-trail 兩軸，點名為 lumos 方法論盲點）。

## 是什麼
PITFALL:2026-10-04 [[Issues/過期鎖接手可能雙持]] 與 [[Verification/2026-10-04_治理帳寫讀設計遭鎖競態擋下]]：治理帳多寫者方案若直接沿用 `_excl_lock_try`，過期判斷與按路徑換名的間隙可讓兩程序同時持鎖；重現順序與輸出見 Issue。再次啟動 [[Projects/code-loop治理帳寫讀契約_計劃]] 前，先用 Issue「什麼算修好」的確定性交錯測試驗鎖，再驗四個寫者同鎖，不得拿歷史「換名原子」敘述當已通過的證據。
2026-10-05 訂正：[[Projects/過期鎖安全接手_計劃]] 已以跨程序紅燈釘住這個 ABA，改採既有鎖不自動接手；這只處理共享鎖地基，不代表 [[Projects/code-loop治理帳寫讀契約_計劃]] 的其他設計缺口已通過。治理帳續案仍需逐一處理原設計審發現並驗四個寫者同鎖；新舊工具混用時舊版仍能偷新版鎖，進場條件見鎖計劃。
- **功能 ①（Check R）**：在 Systems 節點 summary 的 KEY 行用 `★IRREVERSIBLE★`/`★CHECKPOINT★` 標記不可逆/難救動作，逼作者在動手前寫下 undo 路徑（`[rollback:decisions]`）或事前防護（`[guard:decisions]`）。doctor 與 lint 強制。
- **功能 ②（`lumos gov`）**：唯讀彙整器，把分散的治理事件 log 合成一條時間軸，或查某節點歷來被哪幾道閘攔過。gov 寫路徑（各閘經 `_gate_event` 寫帳；例行觀察寫 `.governance-local.jsonl`、其餘寫 `.governance-log.jsonl`，啟用分段的專案寫在分段，見 [[Systems/分段帳]]）是本功能的子機制，非獨立功能。

## 關鍵機制
### Check R 標記與強制
- `★IRREVERSIBLE★`：收不回（上架、prod DB 遷移）。缺實質回退 → **error**（doctor `--ci` / pre-push 擋，同裸合約）。
- `★CHECKPOINT★`：改了難救，動手前先存還原點。缺回退只 **warning**（文件性，不擋）。
- 強制行為見 `scripts/lumos` `run_doctor` 的 Check R 區段（約 L736）與 `cmd_lint` 單檔版（約 L2083）（行號 2026-07-24 L4 審計刷新；隨碼成長會再漂，以函式名 grep 為準）。
- 「實質回退」判定（`_rollback_resolved` 約 L1823／`_guard_resolved` 約 L1830）：ref 字面必須是 `decisions`，且本節點 `decisions[]` 有 ≥1 條非空 `rollback`（或 `guard`）內容；其他 ref 值一律視為未解析。

### 兩軌合規（spec 後擴充，commit eb73b22）
原 spec v1 只有 `[rollback:decisions]`（事後回退）。實作另加 `[guard:decisions]` 事前預防路徑：`★IRREVERSIBLE★` 只要 `_rollback_resolved` **或** `_guard_resolved` 任一為真即放行 —— 對「寄信／送外部 API」這類無回退但可用冪等鍵／核可閘事前防護的動作開一條合規路。`★CHECKPOINT★` 不讀 guard_ref。

### 天花板（誠實表述）
硬擋的語義是「逼你寫下 undo 路徑」，**證明你寫了補償步驟，不證明補償跑得動、不證明與現行 schema 一致**（那是 validation，工具到不了）。「有 `[rollback:]`」≠「驗過能用」。措辭刻意與硬擋一致：硬擋的是「有沒有寫下實質 undo」，不是「undo 能不能跑」。

### `lumos gov` 唯讀彙整
- 七來源（`cmd_gov`；治理、審查、殺傷力三本在啟用分段的專案是舊帳加分段合起來讀，見 [[Systems/分段帳]]）：`.bypass-log.jsonl`（L2 繞過）、`.governance-log.jsonl`（主動決定：代碼審留痕、表態、修正關卡、核可等，進版控）、`.governance-local.jsonl`（自動檢查跑出的例行觀察，不進版控；2026-10-04 分流，見 [[Projects/治理帳例行紀錄分流_計劃]]）、`.canary-log.jsonl`（canary 審計）、`.kill-log.jsonl`（殺傷力驗證，2026-07-10）(2026-10-01 起每筆多 covers/recipe_id/head_sha/weak 四欄,gov 只取既有欄位;另一個讀者是寫表態算背書,見 [[Systems/guard-kill]])、`.signoff-log.jsonl`（業務簽核，2026-07-10）。
- `cmd_gov` 讀帳原本用 `splitlines()` 切行,U+2028/U+2029 也會被切開(2026-10-01 起改走帳檔共用的 `_drift_jsonl_parse`(位元組 errors=replace 解碼、只在換行切行),不再在這兩個字元切行,[[Projects/併發與效能表態要合約背書_計劃]]);一行合法 JSON 但不是物件(切出來的 `[1]`、`[]`、`null`)跳過,不丟例外(2026-10-01 回頭重讀代碼審 r2 資安席:帳裡一筆帶 U+2028 的路徑就讓 gov 每次當掉;寫帳那側的路徑過濾在 [[Systems/筆記內容審]])。測試 `t_gov_skips_non_object_lines`。
- 物件行但 gov 用到的欄位型別不對(nodes 是 null、ts 是數字、當鍵用的 kind 或 commit 是陣列、findings 是字串…)也在同一處整行跳過(2026-10-01 回頭重讀代碼審 r3 資安席:原本只擋非物件行,這種行照樣讓 gov 當掉;治理帳在簿記白名單裡,直接提交一行進去不會讓代碼審留痕失效)。欄位與型別表是 `_GOV_FIELD_TYPES`,七本帳共用;當天對本 repo 八本帳十萬多筆物件逐筆驗過,沒有一筆被跳過,新舊版 `gov`、`--stats`、`--full` 的輸出逐位元組相同。mapper 新用到欄位時要一起補進表裡。測試 `t_gov_skips_bad_field_types`。逃逸帳(`_escape_rows_for`)與 hook 事件檔不走這支 load,沒在這次範圍。
- dedup 在**讀時**做，key = `(commit, frozenset(nodes), gate, kind, token)`；`nodes` 寫入即 stem 化，讀時 stem 比對。
- 預設 `--since 90`（單位：天）；★(2026-08-21 程式碼實證)帳檔已入 git 追蹤,非 gitignore★；**本機開發可見性工具，非合規物**（移除了原提案的歐盟 Art.12 合規宣稱）。
- 已知限制（輸出明確標示）：L2 繞過無 node、L3 以 Verification 為鍵 → 對 Systems 節點為**部分**視圖；v1 不載 vault graph 做 Systems↔Verification 反查 join。

### Check H（spec 後加，commit 2482746）
`run_doctor` 另有 Check H（約 L955），僅 `--ci` 掃 `git diff`，正則命中疑似不可逆動作（`prod`/`smtplib`/`DROP TABLE`/`requests.post`/`boto3`… 見 `IRREVERSIBLE_HINT_PATTERNS` 約 L1751）而該節點無 `★IRREVERSIBLE★` 時軟提醒、不擋。這正是原 spec §5 YAGNI 砍掉的「commit-time 軟提醒」之後以 push-time / 純軟提醒形式回歸（掃 diff 而非檔名 stem 配對）。

## 關鍵決策
見上方 decisions[]（四條，皆 design-loop 四輪對抗審計揪出的 blocker/major）。完整 alternatives 與逐輪修正史見設計稿末「審計修正紀錄」（四輪 CONVERGED）。

## 已知限制
- 跳過帳記不到這些:被沒說「跳過會記」的那幾道(筆記格式、筆記形狀、每支檔有家等)擋下後跳過,或沒被擋過就直接跳過,而且帶筆記或沒程式;環境設了 `GIT_REFLOG_ACTION`;跳過推送。
- 跳過帳的原因可能過期:中間用舊版掛鉤提交過、或卸載後重裝,第一次提交就跳過時會寫到舊的原因。那筆確實是跳過。
- 帳檔進版控的專案在變基途中跳過提交,寫帳會讓 `git rebase --continue` 停下;先 `git add` 帳檔再繼續,會多一個只有帳檔的提交。
- `gov <node>` 對 L2/Systems 為部分視圖（見上）。
- `[rollback:]`/`[guard:]` v1 無寫入指令（手寫進 KEY 行），對比 `guard bind` 寫 `[test:]` 的不對稱明確接受，留 v2。
- 工具天花板：證明「有寫」≠ 證明「能跑」。

## 相關
- 設計稿：`docs/design/2026-06-19-reversibility-and-governance-ledger.md`（design-loop 四輪 CONVERGED）。
- 實作計畫：`docs/design/2026-06-19-reversibility-and-governance-ledger-plan.md`（6 任務 TDD）。
- 後續擴充計畫：`docs/superpowers/plans/2026-06-24-check-r-guard.md`（[guard:] 兩軌）、`docs/superpowers/plans/2026-06-25-doctor-irreversible-hint.md`（Check H）。
- 實作落點：`scripts/lumos` `run_doctor`(Check R/H)、`cmd_lint`、`cmd_gov`、`extract_reversibility`/`_rollback_resolved`/`_guard_resolved`、`CHECKPOINT_RE`/`IRREVERSIBLE_RE`/`ROLLBACK_REF_RE`/`GUARD_REF_RE`。

WHY:未執行階段另行留痕，不能從失敗項清單推測哪段跑過 [出處:Projects/修正關卡先驗便宜條件_計劃 設計審 integration-F1] [因:同一 consumer HEAD 與紀錄的兩種執行路徑產生相同失敗事件] [test:t_fix_check_preflight_not_run_is_durable]

## 繞過觀察的檔案歸属

WHY: post-commit 的繞過觀察歸本篇治理帳責任 [出處:本檔既有 2026-09-29 跳過帳決策與 code-test-quality-native-push/r2-邊界-codex.md] [因:沒有記號時靠「有程式、沒筆記」判,那一半列檔的指令、比較的基準與程式分類都必須和提交前同口徑，否則會漏記或產生幽靈事件;有記號時不看分類]。新增 PHP／Node 模組分類沿既有五份一致性控制，不改帳的追加格式與成功失敗語意。
