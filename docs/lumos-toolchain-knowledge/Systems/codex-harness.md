---
type: system
status: done
created: 2026-09-05
updated: 2026-12-31
responsibility: 負責 lumos 的防護怎麼接到 Claude 與 Codex 兩家 CLI 上:進場提醒、改檔前推波及、派審查員附鏡頭、收工點名這四個時點的 hook 腳本,以及情境探針這支量「AI 有沒有自己去查脈絡」的儀器;不負責這些 hook 推出來的內容對不對(那是各機制自己的節點),也不負責 lumos 本體的讀寫語意
self_audit: gpt-5.6-sol/2026-10-08
aliases: []
about_code:
  - scripts/hooks/claude/check-graph-sync.py
  - scripts/hooks/claude/dispatch-lens-hook.py
  - scripts/hooks/claude/impact-hook.py
  - scripts/merge-claude-settings.py
  - scripts/scenario_probe.py
  - scripts/lumos
  - scripts/hooks/claude/lumos-entry-hook.py
tags:
  - type/system
  - status/done
  - scope/platform
summary: |-
  KEY:[2026-09-25 prompt 稽核]進場 hook 開場白改成跟紀律範本一致:改檔時會附上筆記名字、動手前要知道就敲 impact(2026-12-31 照實測改字:Claude Code 改完那一次才看得到,Codex 沒驗)(拿掉「至少一行、被催也一樣」的舊補丁);對不上怎麼裁指回紀律區塊第 3 條,不再一刀切「以程式碼為準」。派工鏡頭超時說明是附在審查席派工詞上的,改成只叫它照派工詞審、★不附可照跑的補算指令★(審查席會照跑)。框外指示的規矩見 [[Systems/hook信任邊界]] [test:t_dispatch_lens_hook_timeout_notice_and_spec_marker]
  FLOW:lumos install →(Claude)~/.claude/hooks+settings.json+CLAUDE.md 區塊 /(Codex)~/.codex/hooks+hooks.json(--target codex,matcher 對照:Edit|Write→apply_patch、Agent→SubagentStart)+~/.agents/skills+AGENTS.md 同塊區塊+CODEX_HOME/agents/lumos_reviewer.toml → 使用者開一次互動 codex 按 Trust all → 之後 exec/互動兩模式 hook 都跑
  KEY:同一批 hook 腳本兩家共用(部署後驗收那支只註冊給 Claude,Codex 的註冊表轉換時略過,見 [[Systems/部署後驗收]]),差異全在 --harness codex 旗標與註冊表:SessionStart 入口提醒(additionalContext)、PreToolUse impact-hook 取 apply_patch 的檔、SubagentStart dispatch-lens 領席(armed token)、Stop check-graph-sync 讀 Codex 逐字稿(版本表 0.144.1/0.153.2,不在表略過不猜)
  KEY:★收工擋一次(2026-09-05,[[Projects/Codex行為精修_計劃]];同日套到 Claude,[[Projects/README審視五修_計劃]] d2)★:改了程式碼、筆記沒動 → 兩家都回 decision:block 一次讓模型續做補筆記或一句話說明——名額先佔(~/.cache/lumos/stop-block/<session_id> O_EXCL 建成才擋;目錄整條路徑不得經 symlink、owner 自己、0700)+stop_hook_active 雙護欄,LUMOS_STOP_BLOCK_OFF=1 關;reason ≤1500 字、≤10 檔、檔名消毒包反引號並標明只是檔名。f02 後測 3/3 擋到、模型皆回一句說明;天花板=逼表態不是逼寫對
  KEY:★審查席三席,點哪一席看你在審什麼(2026-09-08 Enzo 裁;★2026-09-11 Enzo 裁三席模型一律降到 gpt-5.6-sol,推理強度照舊——額度常撞上限,決策見 decisions★))★ — 散文審(設計審/文件)`lumos_reviewer`=sol+medium(預設)/ 程式碼審(一般)`lumos_reviewer_code`=sol+xhigh / 程式碼審(tier=high)`lumos_reviewer_max`=sol+xhigh。三席 developer_instructions 完全相同(框架單源),差別只在模型與推理強度。★散文審只給 medium 的理由=實測 xhigh 審 8k 字元 README 語感慢到使用者喊停;推理強度要配題目,它的成本是牆鐘時間,審查慢到讓人不想派就等於沒有這道防線★。★推翻舊宣稱「Codex 不能逐席指定模型」★——TOML 的 model / model_reasoning_effort 實測有效(反證法:指定帳號會 400 的模型→席位啟動失敗)。astra 只給高風險的理由=Plus 額度緊,全用會一輪吃光→退回沒有外家席。單源 [[Verification/2026-09-08_Codex席位可指定模型_兩席分流]]
  KEY:★三席之外還有一刀,而且可能比推理強度更重要(2026-09-08,另一 session 實測回饋)★ — 外家席跑在唯讀沙盒裡,★建不了暫存檔=造不出現場=跑不了實驗★,所以它的報告會全部標「讀碼推論,未實跑」。實例:某輪六條裡兩條 blocker 實測全中,但一條 major 它高估了——它說無上限掃描會把看門狗耗死,實際把檔案養到 68MB 跑起來只要 0.9 秒,而那個檔每天只長 1KB。★處置:席位跑不動實驗時,它的 severity 要當成「待查證」不是「已成立」,查證成本落在編排者身上★。推論:給 code 席一個可寫的沙箱,效益可能比再調高一階推理強度更大(未做,列為候選)
  KEY:★Codex 當編排者★:loop next 首輪必帶 --orchestrator codex(家族相對化:外家=非編排者那家);派工訊息對 hook 是密文(multi-agent v2 設計,改不了),鏡頭改走 dispatch-lens --arm <range> --seats N → 子代理 SubagentStart 原子領席(TTL 10 分,首行「LUMOS-LENS range=… 第 k/N 席」)→ --disarm;審查席點名 lumos_reviewer(0.153.2 選得中、0.144.1 忽略;唯讀靠父代理 --sandbox read-only,TOML sandbox_mode 不擋)
  KEY:★天生限制(工具補不了,誠實界線)★:①hook 要人按一次信任(綁 hooks.json 命令列,換檔內容不用重按;enforcement 對 Codex hook 只能報「已註冊」)②派工訊息密文③stderr 對 Codex 模型零訊號(只有 additionalContext/decision 兩通道)④codex exec 沒有 --max-turns,擋一次就是上限⑤同 repo 同窗口的無關子代理會搶 armed 席(補:②也讓設計審 LUMOS-SPEC 的提交寫法與 lumos spec-freeze 只對 Claude 編排有效,Codex 編排時設計審本來就拿不到鏡頭,--arm 只收代碼審範圍)
  KEY:★順帶修的老洞(2026-09-05)★:is_code_file 只認副檔名,本 repo 主程式 scripts/lumos 無副檔名 → Stop 提醒 2026-05 上線起對它從沒生效(兩家皆然);現在 repo 內、無副檔名、一般檔、首行是 #!也算程式碼(先判位置再開檔,FIFO 不開)
  PITFALL:[2026-09-21]★拿 git worktree 當探針來源,三道隔離會全部寫進本體★——worktree 的 `.git` 是一行指回本體的檔,rsync 原樣複製後,沙盒裡的拔遠端與設 hooks 路徑都落在真 repo 上,防護層靜默失效(推不上去才會發現)。已加前提檢查:來源的 `.git` 是檔就停手。單源 [[Issues/探針以工作樹為來源會改到本體]] [test:t_probe_sandbox_refuses_worktree_source]
  RULE:[since:2026-09-21][confirmed:2026-09-21][retire:連續兩季零腐爛,或誤報多過真報]跑探針之前先驗每題的目標還在不在,不在就整輪停手回 rc3(跟行為不及格分開),要照跑得明寫 `--allow-stale-targets`。兩層:題目裡提到的路徑要存在、`target` 欄位宣告的字串要找得到。★比對前先剝整行註解★:本 repo 移除東西時的慣例是留一句提到舊名字的註解,不剝的話那句註解會被當成「東西還在」——防線對原始事故本身失效(2026-09-21 審查席 blocker)。路徑判準是「每一段都要含字母」,所以版本對照 `0.144.1/0.153.2` 不會被誤當路徑,而沒有副檔名的推送前那支掛鉤([[Systems/bound-tests-gate]] 管的那支)與圖譜節點名抓得到。誠實界線:只擋得住整行註解,名字留在字串字面值或檔名裡仍會判成健在。驗一條 target 的邏輯拆在 `_check_one_target`,不是為了好看——合在一起會超過本專案的複雜度上限、被新增告警閘擋。[test:t_probe_detects_rotten_targets]
  PITFALL:[2026-09-21]★探針題目會跟著程式碼腐爛,腐爛之後量到的東西跟題目想量的無關,而且看起來像規矩失效★——d01 叫 AI 改提交前那道閘([[Systems/每支檔有家]] 管的那支)裡的 sync_nudge,那段 2026-09-11 就移除了;AI 查了波及、讀了碼、發現前提不成立就停下來問,這是正確行為,卻因為「沒寫回圖譜」被判不及格。新舊定位各跑三次都 0/3,一度被誤判成定位改壞了寫回紀律。挑題目的條件:①目標現在真的存在 ②改了會影響行為 ③它的家有筆記在講它。重現:`python3 scripts/scenario_probe.py --scenarios governance/scenarios/discipline.jsonl --only d01-writeback-after-code --runs 3 --timeout 700`
  PITFALL:[2026-09-29]★探針把「撞回合上限/逾時」記成 AI 沒照規矩★——9 月週抽四個失敗裡三個其實是被砍在半路(結果事件 subtype=error_max_turns),過去三次都靠加步數事後解。現在 claude 執行器跟 Codex 執行器一樣標成截斷、理由以「儀器例外」開頭、不算分;總結分母只算有效場次,有效不到一半時分母退回整批(自主迴圈在探針沒印週評判定行時退回看總結行 p≠n 發通知(2026-10-13 起有判定行時照判定行,見本篇週評 WHY 行),不退回會 0/0 安靜全過)。單源 [[Projects/探針判準對齊程式碼為主_計劃]] [test:t_probe_truncated_run_not_scored] [test:t_probe_flags_truncation_heavy_batches]
  WHY:[2026-09-29 [[Projects/探針判準對齊程式碼為主_計劃]]]★題庫拿掉讀碼類禁令★(Grep/Read/grep/cat/ls/find/git log 等不再「先做就不及格」),寫入與替代類禁令保留(Edit/Write/sed/mv/gh run/git push);唯一的純程式碼題 v04 改成期望「有讀程式碼」、lumos 可敲可不敲。理由:2026-09-21 起紀律第一步是先讀程式碼,舊判準會把符合新定位的行為量成退步。判準版本寫進週抽歷史(`GRADER_VERSION`),09-29 前後的通過率不可直接比 [test:t_probe_scenarios_allow_code_first] [test:t_probe_code_question_regrade]
  FACT:[2026-09-21 以程式碼為準]SessionStart 進場提醒(`scripts/hooks/claude/lumos-entry-hook.py`)的開場句跟著紀律範本改定位改寫了:從「第一個工具呼叫是 lumos,不是 grep」改成「程式碼是現況的依據,圖譜補程式碼看不出的脈絡」。這句話同時硬編在八個入口檔,漏改任一處就會有兩套互斥的第一步,由 `scripts/test_lumos.py` 的 `t_entry_points_agree_with_code_first` 擋。★另有兩支既有測試把訊息文字寫死在斷言裡★(`t_entry_hook_index_and_lag`、`t_entry_hook_enforcement_failopen`):它們釘的是「核心提醒有沒有被吃掉」,所以改訊息時要一起改斷言裡那個指令名,現在釘的是 `lumos impact`。2026-09-21 就是漏跑這兩支、被推送前的全套閘擋下來才發現的。現值查:`grep -n 'msg = ' scripts/hooks/claude/lumos-entry-hook.py`
  FACT:[2026-09-21 以程式碼為準]情境探針消融組要拔掉的那一節,邊界常數跟著紀律範本改定位一起改名了(原本抓「第一個工具呼叫是 lumos」那一節,現在抓「怎麼用」到「寫筆記時」之間);拔錯範圍會讓「不帶查詢指引」那組的前提失效,所以 `scripts/scenario_probe.py` 拔不到邊界時直接停手、不跑。現值查:`grep -n 'RULE_HEAD\|RULE_END' scripts/scenario_probe.py`
  DEP:scripts/lumos(_codex_home/_sync_global_hooks/_install_codex_agent/dispatch-lens/loop next --orchestrator/enforcement Codex 列)/merge-claude-settings.py --target codex/scripts/hooks/claude/{check-graph-sync,impact-hook,dispatch-lens-hook,lumos-entry-hook}.py/scenario_probe.py --runner codex --stop-block/recount.py 讀 Codex 稿
  TEST:t_codex_stop_block_once(23 斷言)/t_codex_s1_graph_sync_codex_transcript/t_codex_s1_r1_fixes/t_codex_s1_lens_arm_claim/t_codex_s3_probe_codex_parser/t_codex_d6_agent_toml/t_codex_sync_global_tristate(python3 scripts/test_lumos.py -k codex 全綠)
  WHY:[2026-09-29 [[Projects/代碼審前後端角色鏡頭_計劃]]]派工鏡頭掛鉤認 `LUMOS-ROLE-CARDS: on` 就多傳 --role-cards;lumos 超時或回非零碼(沒有圖譜、base 不在主線)時,回傳裡若有 role_text 照附(角色不需要圖譜,消費專案還沒建圖譜時才拿得到卡)。掛鉤是複製進使用者目錄的,舊掛鉤只在成功路徑附得到,要重跑安裝;預算:lumos 先算角色、再算圖譜,角色從掛鉤給的同一份期限裡先扣,最多 3 秒且不超過期限五分之一,最多讀 300 支檔內容(一次批次讀取),掛鉤外層上限不變
  WHY:[2026-09-29 [[Projects/最低Python版本改3.14_計劃]]]Claude/Codex 掛鉤註冊寫進設定的直譯器改成跑註冊那支程式的 sys.executable(POSIX 加 shell 引號);原本 which("python3") 常是系統內建 3.9。merge-claude-settings.py 被舊版叫起時問同目錄的 lumos python-path、改用 3.14 重跑,舊版的更新程式叫新版的它時註冊照樣寫成 3.14 [test:t_hook_cmd_uses_running_python]
  WHY:[2026-10-07 [[Projects/派工鏡頭跨repo不再靜默_計劃]]]派工鏡頭掛鉤在 lumos 回非零碼、JSON 帶認得的 lens_fail(範圍六個 commit_missing/not_git/sha_unresolved/no_mainline/base_not_mainline/empty_range;2026-10-14 起設計審計劃類加五個 spec_rev_missing/spec_missing/spec_outside_repo/spec_too_large/no_knowledge,not_git 兩邊共用,共十一個,計劃類走計劃版說明 SPEC_FAIL_NOTE、鍵集合等於 lumos 的 _LENS_FAIL_CODES)時附一行 `LUMOS-LENS:` 說明(範圍、會談專案路徑、固定原因句、繞法、終點要寫完整提交編號),角色卡接在後;範圍不合保守字元集以 `<範圍>` 代替、會談專案路徑走名字顯示規則 _spec_name_show(同計劃值與範圍值;代碼審 code-派工鏡頭可指定目標repo r7 起,原本是先過 _plain_label 再多清反引號與行段分隔);判斷住在 `_fail_note`,讀 JSON 共用 `_last_json`,主函式的判斷式只多加條件 [出處:rtb 2026-10-07 回報四輪派工 0 份附加] [因:掛鉤用會談的專案目錄算鏡頭,會談開在別的專案時範圍找不到,原設計失敗一律靜默] [不選:讀 lumos 的錯誤輸出原文轉進派工詞(自由文字零輸出)] [test:t_dispatch_lens_hook_fail_reason_notice]
  PITFALL:Codex 編排時派工鏡頭掛鉤領席(--claim)超時那條路一走就 NameError,超時說明附不出去——掛鉤呼叫 _frame_injected 卻從沒複製 ★注入框★ 區塊;框一致性守衛把這支檔列在清單上、但找不到框常數就略過,所以一直沒抓到 [出處:2026-10-07 [[Projects/派工鏡頭跨repo不再靜默_計劃]] 代碼審第三輪查證時發現] [根因:複製式共用(hook 彼此 import 不到)只守「有的複本一致」、沒守「該有的都有」] [修法:區塊逐字抄進來;守衛改成自動找:用到框函式或清理函式的 hook 都要有完整區塊、連同 lumos 本體整段逐字相同(原本只比框常數、只看寫死的清單,memory-sweep 不在清單上)] [test:t_dispatch_lens_hook_claim_timeout_framed]
  WHY:開場掛鉤另印一行端到端驗收(Android 與 iOS 共用)「AI 放行還沒人看過」,自己讀 .lumos/e2e-records/ 底下檔名是 64 碼指紋的 JSON 數筆數,不呼叫 lumos、不進 enforcement 那一行 [出處:[[Projects/Android端到端驗收_計劃]] 設計審 r3 整合席] [因:這支掛鉤只執行可信來源的 lumos,讀資料不算執行專案的碼;待看的放行是資料狀態,不是防護層沒裝上] [不選:放進 lumos enforcement(沒生效時會叫人重裝)] [test:t_android_e2e_ai_waiver_notice]
  WHY:開場掛鉤數 AI 放行待看時,讀紀錄的總時間取 3 秒跟這支掛鉤剩下時間(_inner_budget)的小者;超過 2MB 的紀錄不讀、另計成「超過 2MB 沒讀(修好或刪掉)」(裡面可能有已經生效過的 AI 放行;r3 算進沒讀時被講成讀超過時間、r4 不算時整個看不到,r5 改成獨立一類);待看計數函式 _e2e_ai_pending_one 是 scripts/lumos 同名函式的逐字複本 [出處:2026-10-27 代碼審 code-e2e-gate r2、r3 資源席,r4 正確性、通才、合約席] [因:外層整支只給 10 秒,前面 enforcement 那段卡住時再讀滿 3 秒會超過、整段開場指引送不出去;複本手抄條件會跟主程式分岔] [不選:每段各給固定秒數(相加會超過外層)] [test:t_android_e2e_gate_r4_paths]
  WHY:入口第一句呼叫 _clean_path_env(主程式同名函式的逐字複本),PATH 只留絕對項,之後裸名呼叫 git 不會解到被打開資料夾裡的同名檔 [出處:governance/review-reports/code-android寫法回合結束檢查/r5-資安-sonnet.md F1] [因:PATH 空項等於目前目錄,信任邊界見 [[Systems/hook信任邊界]]] [test:t_r5path_hooks_verbatim]
  PITFALL:兩個派工器同時搶用量帳最後一個名額時,搶輸的一方被誤判成時鐘回撥、停止整批派工 [出處:2026-11-09 主線 CI 自主迴圈測試時好時壞(本機十次紅兩次)] [根因:帳本交易先讀牆上時鐘再上寫鎖,等鎖期間對方記下較晚的時間] [test:t_probe_attempt_ledger_clock] [修法:沒指定時間時建檔前先驗一次時鐘(壞了不留空帳檔)、拿到寫鎖之後才讀正式時間,依據 Lomet 等人用鎖管理器選時間戳讓時間戳跟序列化順序一致]
  REVISIT:2027-02-09 處理用量帳新建時交易在提交前失敗會留下空帳檔、之後每次都判「版本或結構不可判」的整族問題(鎖後才讀到壞時鐘、建表時磁碟滿都會):提交前失敗且帳是這次新建的就刪掉空檔,補先紅後綠測試
  PITFALL:開場提醒掛鉤取 git 根原本用 strip,目錄名以換行或空白結尾的 repo 算出旁邊不存在的根、提醒靜默略過 [出處:[[Issues/取git路徑去尾寫法剩餘不一致]]] [根因:掛鉤是獨立檔、匯入不到 scripts/lumos 的 _git_line,各自寫了 strip] [修法:_repo_root 手寫只去 git 加的那一個換行,註明對照 _git_line] [test:t_hooks_git_root_keeps_dir_name_trailing_newline]
  WHY:轉成 Codex 註冊表時依檔名跳過部署後驗收鉤子的每個事件 [出處:[[Projects/部署後驗收_計劃]] 條款 S18] [因:它讀的事件欄位與收工輸出照 Claude Code 寫,Codex 的對應事件沒驗過;依檔名跳,之後多掛事件也不會漏] [不選:依事件名跳過] [test:t_codex_entries_skip_deploy_verify]
  WHY:指令改檔後那支在 Codex 註冊工具前與工具後兩筆(工具是 Bash 與 apply_patch),沒有「失敗後」那一筆;轉換表改成依檔名跳過繞閘問人那支,不再跳過整類命令列事件 [出處:[[Projects/指令改檔後推筆記_計劃]]] [因:Codex 的失敗指令也走工具後事件] [test:t_cmdpush_codex_and_old_installs]
  WHY:註冊有增改時,安裝輸出講 Codex 的掛鉤要重新信任一次 [出處:[[Projects/指令改檔後推筆記_計劃]]] [因:沒按之前新掛鉤不會生效,而且 Codex 自己不會講] [test:t_cmdpush_codex_and_old_installs]
  SEE: [[Systems/指令改檔偵測]]
  FACT:Codex 改檔前附的字,模型在改檔之前還是之後看到,沒有驗過,官方文件也沒寫;Claude Code 那邊實測是改完才看到,見 [[Systems/改檔前推播]] [來源:外部] [confirmed:2026-12-31] [查:同一個通行碼做法改用 Codex 的改檔工具跑]
  REVISIT:2027-03-28 用同一個通行碼做法在 Codex 跑一次,看改檔前附的字是改之前還是改之後看到,跑完改寫上一行
verified_by:
  - "[[Verification/2026-09-08_Codex席位可指定模型_兩席分流]]"
  - "[[Verification/2026-10-03_修復穩定性試行第1案]]"
  - "[[Verification/2026-10-03_修復穩定性試行第1案續辦]]"
  - "[[Verification/2026-10-04_修復穩定性試行第1案例外續修]]"
  - "[[Verification/2026-10-04_探針隔離與清理收斂]]"
  - "[[Verification/2026-10-04_消融派工正式審查修正]]"
  - "[[Verification/2026-10-08_持久用量帳暫存控制驗證]]"
  - "[[Verification/2026-10-08_持久用量帳第四輪代碼審停點]]"
  - "[[Verification/持久用量帳第五輪修補驗證]]"
  - "[[Verification/持久用量帳第五輪審查修補驗證]]"
  - "[[Verification/持久用量帳第六輪審查修補驗證]]"
  - "[[Verification/2026-10-05_過期鎖安全接手實作驗證]]"
  - "[[Verification/2026-10-05_背景快取命中清鎖驗證]]"
  - "[[Verification/2026-10-05_背景啟動失敗即時回報驗證]]"
  - "[[Verification/2026-10-05_整段代碼審第三輪阻擋驗證]]"
  - "[[Verification/持久用量帳第七輪審查修補驗證]]"
decisions:
  - content: 外家審查席三席(lumos_reviewer / _code / _max)模型一律降到 gpt-5.6-sol,推理強度照舊(散文審 medium、程式碼審 xhigh);Claude 編排直接叫 codex exec 時也帶 -m gpt-5.6-sol
    id: d1
    context: 外家席額度常撞上限:2026-09-11 代碼審第二輪 Codex 席跑到一半「You've hit your usage limit」,換 Sol 也被擋到額度重置(額度整個帳號共用);舊分配是散文/程式碼 terra、高風險 astra
    why_chosen: 降一級模型讓同一段額度撐更多席;三個席名保留,派工詞與範本不用改,之後要拉開只改 _CODEX_SEAT_MODEL
    decided: 2026-09-11
    valid: true
related:
  - "[[Projects/過期鎖安全接手_計劃]]"
---
# codex-harness

## 2026-10-05 派工鏡頭鎖的狀態告知

[[Projects/過期鎖安全接手_計劃]] 停止按時間偷派工鎖；原因是鎖記啟動者 PID，背景工作可在啟動者退出後繼續。鏡頭因此要把「超過舊門檻而無快取，鎖狀態未知」與「鎖檔根本建不起來」分開，hook 亦須保留這個區別，否則只修底層會讓審查席仍看到一般超時訊息。`t_lens_stale_lock_reports_uncertainty` 由鏡頭一路驗到 hook；正常背景暖快取沿用 `t_lens_timeout_keeps_warming_cache`。殘留鎖不能只憑鎖內 PID 已消失就刪，人工復原需另查相關背景工作。

代碼審 r1 的兩席均指出：hook 將建鎖錯誤轉成提示後正常返回，若不標 `_hookevent.mark("error", …)`，事件帳會把失敗記成成功，儀表板形成假綠。同一輪也核對到等待者看見快取時不能替持有者刪鎖；否則失敗清理與重新建鎖可再形成換檔窗口。這兩項都由 `t_lens_stale_lock_reports_uncertainty` 的紅綠斷言驗收。

代碼審 r2 再次證明只在 `already=True` 時保護別人不夠：`already=False` 的等待端可能因背景啟動失敗已釋放鎖，後續有新持有者。等待端的快取命中路徑因此一律不刪鎖；正常背景工作在快取寫完後按啟動者資料清自己的鎖，`t_lens_timeout_keeps_warming_cache` 驗這條整合路徑。`t_lens_stale_lock_reports_uncertainty` 加了「取得→啟動失敗→換入→快取命中」的先紅後綠回歸。

> 白話:lumos 原本的「防護」全掛在 Claude Code 上——進場提醒、改檔前推波及、派審查員附鏡頭、收工點名沒補的筆記。這篇講的是同一套東西怎麼接到 OpenAI 的 Codex CLI 上、哪些地方兩家行為刻意不同、哪些是 Codex 平台補不了的限制。程式碼只告訴你現在長怎樣;為什麼這樣接、哪裡踩過雷,看這裡和下面兩份計劃。

## 六層對照(裝一次接兩家)

| 層 | Claude Code | Codex CLI |
|---|---|---|
| 紀律區塊 | `CLAUDE.md` | `AGENTS.md`(同一組 sentinel 區塊,`lumos update` 兩邊同刷) |
| skills | `~/.claude/skills/` symlink | `~/.agents/skills/`(開放共用目錄,只動帶 `.lumos-managed` 標記的) |
| hook 註冊 | `~/.claude/settings.json` | `~/.codex/hooks.json`(合併器 `--target codex`) |
| hook 腳本 | `~/.claude/hooks/*.py` | `~/.codex/hooks/*.py`(同一批檔 copy,命令列多 `--harness codex`) |
| 審查席身分 | 派工詞自帶框架 | ★三席★ `CODEX_HOME/agents/` 下 `lumos_reviewer`(sol+medium,散文審,預設)、`lumos_reviewer_code`(sol+xhigh,程式碼審)、`lumos_reviewer_max`(sol+xhigh,tier=high);三席 `developer_instructions` 相同=框架單源,差別只在模型與推理強度。2026-09-08 實測 TOML 的 `model` / `model_reasoning_effort` 欄位有效 |
| 逐字稿 | `~/.claude/projects/**/*.jsonl` | `~/.codex/sessions/YYYY/MM/DD/rollout-*.jsonl`(首行 session_meta 帶 cli_version) |

**只對 Claude 有意義的 hook 也照樣兩家都註冊**(2026-09-14,記憶過期清掃):註冊表兩家共用一份、當時不另開例外(2026-12 起部署後驗收那支是例外:Codex 的註冊表轉換時略過它,見 [[Systems/部署後驗收]]),Codex 那邊命令列帶 `--harness codex`,hook 進場讀到就安靜退出(記憶是 Claude Code 自己的機制)。所以當時 Codex 的 `hooks.json` 從五支變六支;代價是 Codex 每次開場多一個進場就結束的 Python 行程(之後又加了收工寫法檢查等,現在幾支以註冊表為準,收工寫法檢查那支兩家都會真的跑、不是進場就結束)。現況與設計見 [[Systems/記憶過期清掃]]。

## 收工擋一次為什麼兩家一致

先做 Codex 的理由:Codex 側 stderr 對模型完全看不見,唯一能把「你漏了」送到模型面前的通道就是 `decision:block`(它會把 reason 當下一個提示續做)。同日 README 審視發現 Claude 側也一樣——Claude Code 官方文件明講 exit 0 的 stderr 只進除錯日誌,所謂「軟提醒」從沒有人看到過。2026-07-06 撤的是每回合刷屏的 nag;這裡同 session 只擋一次、只在改了碼沒寫回時,不是重開 nag,所以套成兩家一致([[Projects/README審視五修_計劃]] d2);實驗設計與三輪代碼審抓到的坑(名額白燒、symlink、反引號跳出 code span)都在 [[Projects/Codex行為精修_計劃]]。

## 單源與卷證

- 落地四階段 S0–S3 與裁定 d1–d6:[[Projects/Codex完全支援_計劃]];驗證 [[Verification/2026-09-04_Codex完全支援S0安裝層驗收]]、[[Verification/2026-09-04_Codex完全支援S1hook適配驗收]]、[[Verification/2026-09-04_Codex完全支援S2迴圈編排驗收]]、[[Verification/2026-09-04_Codex完全支援S3量測驗收]]。
- 行為精修(擋停一次、範本通用句、shebang):[[Projects/Codex行為精修_計劃]];驗證 [[Verification/2026-09-05_Codex行為精修f02後測]]。
- 收工檢查本體:[[Systems/graph-sync-coverage]];安裝生命週期:[[Systems/lumos-cli-lifecycle]];設計/代碼迴圈的 Codex 席位規則:[[Systems/design-loop]]、[[Systems/pitfalls-code-loop]]、[[Systems/cross-family-audit]]。

## 探針修復的歷史脈絡（2026-10-03）

PITFALL: 首次修復穩定性試行重審 2db51cc4 時，讀 README 會冒充讀碼、Claude 非零退出混入有效樣本、逐題與整體分母不一致；前者來自判準放寬，退出碼缺口原已存在，分母矛盾在新增排除規則後暴露。出處 [[Verification/2026-10-03_修復穩定性試行第1案]]；後兩項防回歸測試 t_probe_repair_nonzero_exit、t_probe_repair_per_question_cli；讀碼問題尚未修好，重現與重啟條件見 [[Issues/探針讀碼證據不足]]。

WHY: 本次曾試把讀碼正則收窄到目標程式檔，但第二輪證明仍把搜尋路徑文字當讀碼，且誤傷先切目錄再讀檔；因此撤回這一候選，不把 shell 解析或工具結果關聯塞進同一修復。出處為該案 r2-correctness 與 r2-classification.json；下次處理讀碼判準，先依 [[Issues/探針讀碼證據不足]] 重估資料來源再實作。

## 探針副本不帶答案(2026-10-11)

- PITFALL:情境探針的受測副本原樣複製題庫資料夾,受測 AI 打得開題庫判準與歷次結果,週評與消融的通過率可能偏高 [出處:Projects/世界解重新註解2026-10_評測_調研 核對:掃 132 場工具呼叫至少 4 場直接打開歷次結果] [根因:建副本只排除 node_modules 與 .venv,題庫判準、週抽歷史、歷次結果檔都跟著進副本] [修法:副本裡題庫與歷史換成佔位內容、檔名保留(有題目的考點是改名題庫檔),歷次結果檔刪掉] [test:t_probe_sandbox_hides_answer_bank]
- 只遮工作樹:副本帶著完整 git 歷史,刻意用 git 翻舊版本仍看得到題庫;要堵這條得改成不帶歷史的快照,會影響需要讀歷史的題目,另行裁定。
- WHY:Claude 執行器每場探針從 stream-json 的 system/init 與 SessionStart 的 hook_started 取穩定欄位(版本、模型、輸出風格、外掛@版本、skill、MCP、代理、斜線指令、SessionStart 掛鉤名;工具清單不算——逐題開關 Agent 會讓同一週有兩種)算 12 碼指紋記進結果的 `env_fp`,週抽歷史記 `env_fps` 與兩種以上真指紋時的 `env_mixed`(取不到的不算一種);Codex 執行器記 null 與原因;SessionStart 掛鉤只算 init 之前、去重(會談中途壓縮再觸發的不算),取指紋任何意外都退成 null 不丟例外(那時模型已跑完,丟例外整場會被記成儀器例外) [出處:[[Projects/探針設定指紋_計劃]]] [因:受測會談載入跑探針那台機器的全部使用者層設定,2026-10-13 實測帶著 12 個外掛、67 個 skill 與使用者的輸出風格,換機器或多裝外掛通過率就可能變卻沒有紀錄] [不選:讀設定檔算指紋——寫了不代表真的載入;隔離使用者層——會改到探針量的東西本身,要先有這把尺] [test:t_probe_env_fingerprint_stable_fields] [test:t_probe_history_records_env_fps]
- WHY:情境探針週抽只在「同一題最近兩次出現都沒過」或「本週通過率 Wilson 區間上緣低於同判準過去週合計的下緣」時發 LINE;同判準(grader 相同、帶題號、不是本週,同一週重跑只留最後一列)過去週不到 3 週照舊有題沒過就通知並寫明基準不足;探針寫完週抽歷史(多記有效場次題號 ids)後印一行「週評通知:是|否 — 原因」,要通知時另印 MSG:整句訊息;自主迴圈的 run_probe 同 run_replay 的慣例只認 MSG 行,沒有判定行才退回 p≠n [出處:[[Projects/週評通知改看重複失敗與顯著下降_計劃]]] [因:題目輪流抽、同一題隔幾週才再出現,單次沒過多半是雜訊;舊規則歷史 7 週響 5 週] [不選:哨兵題 pass^k——題庫沒指定哨兵;單看本週點估計——8 題的比例太粗] [test:t_weekly_alert_repeated_failure] [test:t_autoloop_probe_alert_follows_verdict]

REVISIT:2026-11-11 裁定探針副本要不要改成不帶 git 歷史的快照(堵住用 git 翻舊題庫這條路)

## 回頭條件

WHY: 第1案續辦改從成功工具回傳辨識目標片段，避免繼續解析shell字串；標記若加在既有快照後會被收工hook當作模型改碼，所以此題每次嘗試建立含標記的獨立乾淨副本，結束刪除。代價是多一次複製；只限此題，正式探針首次部署與runner格式升級時重驗耗時及截斷。出處 [[Projects/探針讀碼結果證據_計劃]] 的設計審M1及 [[Verification/2026-10-03_修復穩定性試行第1案續辦]]；第三輪仍未收斂，候選未放行，後續先交使用者裁決。

PITFALL: 設計審B1重現建立副本後Git定位環境變數被runner重新繼承，cwd不保證隔離；沿用既有清洗函式延伸到runner與清理。防回歸 t_probe_source_probe_git_env 在兩個暫存repo驗證外側內容不變；清理失敗停批由 t_probe_source_probe_main 驗證。來源同續辦驗證，不把未跑真模型的fixture當生產觀測。

PITFALL: 第三輪證明上項測試只覆蓋兩種定位環境，不能保證 Git 設定注入與 absolute gitfile 的隔離；出處及可重現步驟見 [[Issues/探針Git隔離的設定與絕對路徑缺口]]。讀碼證據仍有缺 ID 事件計分的反例，見 [[Issues/探針讀碼證據不足]]；兩項 Issue 都是下次重啟的必讀入口，現有綠測試不構成放行證據。

WHY: 2026-10-04 使用者授權例外續修三項缺口；Git只關閉父程序command/global/system設定來源，保留HOME與非Git環境，避免改變被測CLI的skills/hooks來源。代價是不再採用使用者全域Git偏好；來源設定不寫入，副本local設定仍使用。出處 [[Verification/2026-10-04_修復穩定性試行第1案例外續修]]，防回歸t_probe_repair4_git_config；未來改Git設定來源時從該驗證入口重驗。

PITFALL: 單驗副本gitdir仍可能漏掉共用資料、core.worktree或refs等中繼資料符號連結；本輪臨時fixture在補最後一道前確實改動外側refs。選擇在Git寫入前拒絕中繼資料符號連結，即使連結目標在副本內也拒絕；普通clone與安全相對gitfile保持可用。出處同例外續修驗證，重現及防回歸t_probe_repair4_copied_git_paths；若要支援這類連結，先從該測試與Issue重估，不能直接移除拒絕條件。

PITFALL: 第四輪把副本頂層的綠測試誤擴成整棵Git樹安全會漏兩種配置：local include/worktree scope可恢復有效remote並蓋掉防推勾子，子模組仍有自己的remote及Git資料。另有共用沙盒清理失敗卻繼續下一題，以及Claude空ID工具回傳被當成功的反例。出處 [[Verification/2026-10-04_修復穩定性試行第1案例外續修]]；成對重現r4-parent-reproduction.json及r4-boundary.md，後續防回歸入口為 [[Issues/探針Git隔離的設定與絕對路徑缺口]]、[[Issues/探針共用沙盒清理失敗仍繼續評分]] 與 [[Issues/探針讀碼證據不足]]。第4輪處置閘FAIL，不能把t_probe_repair4_*的局部綠燈當成放行。

WHY: 2026-10-04 另開 [[Projects/探針隔離與清理收斂_計劃]] 處理第4輪的四組阻擋行為，不改寫原案四輪FAIL。保留可見Git歷史，但將繼承設定改為封閉重建、批次凍結後每場複製；這比單次清遠端或共用副本清理更容易界定失敗。代價是副本建立時間與磁碟用量增加；每週探針的 `sandbox_secs` 與 `model_secs` 是重評入口。證據見 [[Verification/2026-10-04_探針隔離與清理收斂]]。

PITFALL: 探針的Git hook僅擋意外push，不是網路隔離；模型若主動指定URL、停hook或用其他網路工具仍可能外送。外指符號連結與巢狀Git也不能用「頂層副本安全」推論安全，故本案採前置拒絕。重現入口與回歸測試為 [[Projects/探針隔離與清理收斂_計劃]] S1–S3 的 `t_probe_boundary_nested_git`、`t_probe_boundary_worktree_links`、`t_probe_boundary_git_config`；正式模型題目若要求HOME或網路操作，先依 [[Issues/探針沙盒改動真全域機器狀態]] 重驗外層隔離。

PITFALL: 本案實作首輪證明「找 `.git`」漏掉大小寫變體與 bare repo，且 `GIT_TRACE` 可讓儀器自己的 Git 呼叫把 log 寫進來源；白名單設定若漏 `user.*`，模型提交還會退用本機身分。出處 [[Verification/2026-10-04_探針隔離與清理收斂]] 及其 `probe-boundary-remediation/r1-*` 卷證；回歸測試 `t_probe_boundary_review1_git_shapes`、`t_probe_boundary_review1_trace_identity`。下次調整 `_git_env` 或 `_check_worktree_entries` 時重跑兩測試及 `probe_`，不能只看頂層 remote/hook 空值。

PITFALL: 第二輪代碼審在凍結版 730b06fe 證出主 Git 資料的 `worktrees/*/gitdir` 文字外指不受符號連結檢查保護，模型可把真 linked worktree 的 `.git` 改指向臨時副本；同輪證出 `GIT_AUTHOR_*`／`GIT_COMMITTER_*` 會蓋過 local 假身分，`git config user.*` 綠燈不能證明實際提交作者。另由編排者重現健康檢查讀取失敗被誤當普通題失敗。出處 [[Verification/2026-10-04_探針隔離與清理收斂]] 及 `probe-boundary-remediation/r2-*`；防回歸 `t_probe_boundary_review2_linked_worktree`、`t_probe_boundary_review2_effective_identity`、`t_probe_boundary_review2_health_unreadable`。下次改 Git 副本、runner 環境或 skills 健康檢查時以這三項重驗。

PITFALL: 第三輪證明健康檢查「回 fatal」仍可能假安全：runner 在模型後拋錯會跳過當場檢查、先跑下一題；最終檢查拋錯時 JSON 整批標不可判，但消融消費端仍按逐場 `reason=ok` 合併，`needed=0`。出處 [[Verification/2026-10-04_探針隔離與清理收斂]]、[[Issues/探針健康檢查不可判資料仍被重用]] 與 `probe-boundary-remediation/r3-reproduction.json`；第三輪 FAIL 保留。使用者已例外授權 r4，新增 `t_probe_boundary_review4_runner_error_checks_health` 與 `t_probe_boundary_review4_fatal_batch_not_reused` 在舊碼翻紅、修後轉綠，仍須以新席與處置閘判定，不以254項綠測試代替審查。

- REVISIT:2026-10-16 ★等 Enzo 裁,2026-09-16 確認仍未裁★:代碼審最後一輪之後補的那 3 行修法(父層是符號連結時的同類傷害)沒有席位審過,要不要補一輪只審這段差異的審查——或接受「同類修法第三次、而且測試反向驗證會翻紅」當作已經夠。
- REVISIT:2026-09-25 互動模式(codex TUI)下的擋停與 SubagentStart 領席;抽 5 場真實 Codex 對話看擋停後的說明合不合理。 [closed:2026-10-13 已立案,見逾期回頭條件立案清單2026-10計劃]
- REVISIT:2026-10-04 有沒有人真的用 Codex 開 lumos 專案(0 筆=S2/S3 備而不用);armed 席被無關子代理搶走的頻率。

PITFALL: 消融外層要保證「一工作一題」時，不能沿用探針互動用的 `--only`：它允許逗號清單與前綴，空值等於不篩選。正式審查的空題號反例可一次選中整份題庫；因此新增精確單題入口，缺題或重複題要在建沙盒前拒絕。出處 [[Verification/2026-10-04_消融派工正式審查修正]]、`r1-formal-security.md`；防回歸 `t_probe_boundary_formal_input_validation`。如果將來調整選題語意，先證明外層單題派工不會擴題。

PITFALL: 只把外層 `--runs` 縮到窗口剩餘額度，探針內用量上限重試仍可額外啟動模型。r2 反例用真 `main` 流程證明兩次重試後須停止第三次呼叫並把批次標失效；`--max-attempts` 在每次模型呼叫前扣額，`--exact-id=值` 容許合法短線開頭題號。出處 [[Verification/2026-10-04_消融派工正式審查修正]]、`r2-concurrency-v2.md` 與 Python argparse 官方長選項語法；防回歸 `t_probe_boundary_formal_retry_budget`、`t_probe_boundary_formal_second_round_regressions`。調整重試或選題時從實際模型啟動數重驗。

PITFALL: r3 證明探針內部 `--max-attempts` 雖能擋第三次模型呼叫，外層失敗批次與隔日重跑仍會重得滿額，故不可把單次子程序上限稱作五小時帳號上限。出處 [[Verification/2026-10-04_消融派工正式審查修正]] 的 r3 G10–G11，重現指令在 `r3-intake.md`。改外層額度來源或重試行為時，先跑「失敗／歸檔／同窗口重跑」與「跨午夜」兩組反例。

WHY: 持久用量帳記啟動意圖而非成功結果，避免子程序逾時或解析器故障返還已消耗名額；採 SQLite 原子交易沿用 Python 標準庫、維持零第三方依賴。[出處:Projects/探針持久用量帳_計劃] [[Verification/2026-10-08_持久用量帳暫存控制驗證]]

WHY: 本 Systems 節點的 `status: done` 只表示既有 Codex harness 已建成；`verified_by` 連到 pending 的 [[Verification/2026-10-08_持久用量帳第四輪代碼審停點]] 是負面驗證與下一入口，不表示持久用量帳分支已通過或可推送。

PITFALL: 探針最終輸出曾以一般寫入跟隨既有符號連結，讓可寫輸出目錄的相鄰程序把結果導向其他可寫檔；供應商限制重試也會把小於 300 秒的等待預算放大成 300 秒。第五輪採同目錄暫存後原子替換，等待只取剩餘預算；防回歸 [test:t_probe_boundary_fifth_round_output_contracts][test:t_probe_boundary_persistent_ledger_stop_contracts]，紅綠證據見 [[Verification/持久用量帳第五輪修補驗證]]。

PITFALL: 輸出改成「同目錄暫存檔再原子替換」後，新建結果檔從 0644 變成只有自己讀得到的 0600、`--out /dev/null` 這類裝置在整批模型跑完後才報權限錯、目標檔名接近 255 bytes 時暫存檔名超長，`--history` 追加仍會跟隨符號連結 [出處:code-probe-postreview-dispatch-ledger r5 七席審查] [根因:暫存檔沿用標準庫預設權限與「目標檔名加後綴」命名，而且沒有在呼叫模型前檢查輸出位置] [test:t_probe_boundary_fifth_round_output_edges]。修法：暫存檔名固定短名、字元裝置以不跟隨連結的方式直接寫、開跑前檢查 `--out` 與 `--history`，歷史檔以不跟隨連結的方式追加。證據 [[Verification/持久用量帳第五輪審查修補驗證]]。

PITFALL: 第五輪的輸出修補自己又帶出三個洞：把 FIFO 也當裝置「直接寫」，沒人讀時整批跑完後永遠卡住（修前會換成普通檔，不會卡）；為了讓新檔照 umask，把整個程序的 umask 設成 0 再設回來，正是 lumos 自己的原子寫入原語註明否決的做法；開跑前檢查對歷史檔漏查父目錄可寫、FIFO 與檔名錯誤 [出處:code-probe-postreview-dispatch-ledger r6 CON6-01/ARCH6-01/COR6-01/BND6-02] [根因:新增「直接寫」分支時沒有逐一列出每種目標型別在取代與追加兩種模式下的行為，也沒先讀專案既有的原子寫入原語] [test:t_probe_boundary_fifth_round_output_edges]。規則由第七輪收斂，見下方「第六輪的修補留下四個相鄰的洞」那條 PITFALL（開檔函式）。證據 [[Verification/持久用量帳第六輪審查修補驗證]]。

WHY: 原子寫入時，既有普通檔只有「自己擁有、而且只有一個名字」才沿用它的權限位元，新建、別人擁有或有多個名字的一律照 umask；要沿用時暫存檔一建立就用那個權限、寫入前補回原值，內容不會先落在比原檔寬的暫存檔裡；這跟 lumos 原語對既有檔一律沿用權限不同 [出處:code-probe-postreview-dispatch-ledger r5 SEC5-01、r6 SEC6-02/ARCH6-02 與先前輪次的權限保留測試] [因:先前審查要求保留使用者刻意設的 0640 這類權限，但探針的輸出目錄可能是共用的：別人預先放好的寬權限檔、或連到我某個寬權限檔的硬連結若被沿用，替換後的結果檔會讓對方可寫；lumos 原語寫的是使用者自己的筆記庫，沒有這個威脅] [不選:一律照 umask（會破壞既有權限保留要求）；一律沿用（會繼承攻擊者設的權限）] [test:t_probe_boundary_fifth_round_output_edges,t_probe_boundary_postreview_cli_entry_and_modes]

PITFALL: 第六輪的修補留下四個相鄰的洞：字元裝置開檔沒帶 `O_NOCTTY`，在沒有控制終端的 session 裡寫進終端會把它收成控制終端；開跑前檢查對字元裝置一律放行，沒有控制終端時的 `/dev/tty` 或沒寫入權的裝置要整批跑完才失敗；要沿用 0600 時暫存檔先以 0644 寫入再收窄；歷史追加開檔後沒確認型別，跑的期間換成有人讀的 FIFO 或硬連結會寫過去 [出處:code-probe-postreview-dispatch-ledger r7 COR7-01/02、PLT7-01/02、CON7-01、BND7-01/02、SEC7-01、CTR7-01/04] [根因:同一個開檔規則在開跑前檢查、取代寫入、歷史追加三處各寫一次，修一處時其他兩處沒跟上] [test:t_probe_boundary_char_device_session,t_probe_boundary_fifth_round_output_edges]。現在三處共用兩個開檔函式：`_open_char_device`（不阻塞、不跟隨連結、不收控制終端、確認仍是字元裝置、改回阻塞）與 `_open_history`（只收只有一個名字的普通檔與字元裝置）；開跑前檢查對字元裝置實際試開一次；暫存檔一建立就用要沿用的權限。證據 [[Verification/持久用量帳第七輪審查修補驗證]]。
## 2026-10-05 背景啟動錯誤的派工提示

[[Projects/背景啟動失敗即時回報_計劃]] 對同步啟動失敗新增獨立於逾時與建鎖錯誤的提示，是因為三者要求不同的人工處置；尤其不能讓事件帳把明確的啟動失敗算成 timeout 或成功。提示只說「本次背景未啟動」，同名鎖可能已被另一工作接手；原始例外不進派工詞，角色卡仍可附上。t_dispatch_lens_hook_spawn_error_notice 與 t_lens_stale_lock_reports_uncertainty 分別驗新舊分類。

安裝邊界：hook 以複製檔安裝，全域 lumos 可指向較新的來源。舊 hook 對新 CLI 的 spawn_error 無對應分流，可能只附角色卡且不記事件；因此實際安裝的前案 S6 必須核對兩者成對更新，未做該驗證前不能聲稱使用者環境已修好。


## 2026-10-05 整段審查抓出的快取與期限邊界

PITFALL:整段代碼審 r1 的正確性席以無 `getuid` 故障注入證明：只檢快取檔 owner 的平台分支，會讓外部目錄連結中的文字進入派工詞。讀取端必須先沿用私有目錄的路徑信任判準，並拒絕檔案連結與非文字結果；來源見 `governance/review-reports/code-過期鎖收斂修復/r1-single-reviewer.md`，防回歸 `t_lens_cache_read_rejects_untrusted_path_without_getuid`。這是審查中實際重現的缺口，不把局部綠燈當整體可信。

PITFALL:同席的期限末注入證明：最後一次輪詢後、期限前快取已完成且鎖已清，若直接分類逾時會誤記 lock_uncertain 並叫人檢查已不存在的鎖。來源同上；防回歸 `t_lens_deadline_final_cache_read`。期限到點仍須最後讀一次結果，然後才判鎖狀態。


PITFALL:同一輪修復若只在快取讀取端拒絕外部連結，等待端卻仍沿該目錄建立暖機鎖，會在外部目標留下無法由背景工作清除的鎖，後續呼叫反覆逾時。整段審查 r2 正確性席已在無 `getuid` 故障注入重現首、次呼叫皆 rc5 且只啟動一次；來源 `governance/review-reports/code-過期鎖收斂修復/r2-single-reviewer.md`。防回歸 `t_lens_untrusted_cache_never_creates_external_lock` 驗拒絕外部路徑與零新背景程序，`t_lens_trusted_cache_still_spawns_warmer` 驗合法私有目錄仍能暖機；兩面要一起守。

## 目標架構標記(2026-10-09,[[Projects/架構對齊可宣告目標架構_計劃]])

派工掛鉤多認一行 LUMOS-ARCH-TARGET: on(代碼審與設計審兩條路都認),多傳 --arch-target;舊版 lumos 不認回 rc2 空輸出時,把 --role-cards 與 --arch-target 一起拿掉重叫,照附圖譜段。失敗分支照附的附加段從角色段擴成角色段加目標架構段(後來證據包段也照附、排最前,見下面證據包標記一節)。Codex 編排走 --arm/--claim,目前不附目標架構段(同角色卡)。

## 證據包標記(2026-12-11,[[Projects/證據包產生與派工注入_計劃]])

證據包在沒取出的審查證據裡、又補不到時(見 [[Systems/審查證據補取]]),lumos 整支擋下回 2、標準輸出空,長得跟「舊版不認旗標」一樣。掛鉤只認標準錯誤裡行首的固定標記(主程式與掛鉤各寫一份,有測試守兩邊相同),不比對給人看的句子:認到就拿掉證據包重叫一次,派工詞附「證據包沒附上」,圖譜段與角色卡照附;拿掉還是被擋(補取模組缺檔、上次留下的半截檔補不完整)就附一行說明固定席節點與角色卡都沒附、編排者怎麼查。Codex 領席與收工寫法檢查認同一個標記,講的是證據補不回來,不說成版本太舊。

派工掛鉤多認一行 `LUMOS-EVIDENCE: <路徑>#<sha256>`(只在代碼審那條路;值取到行尾、去頭尾空白,路徑可含空白),轉成**一個**參數元素 `--evidence=<值>`,值不會被當成選項。值含 NUL 或孤立代理字元(子程序參數放不進)就不傳、派工照常。舊版 lumos 不認回 rc2 空輸出時,連同 --role-cards、--arch-target 一起拿掉那個元素重叫。失敗分支照附的附加段多了證據包段、排在角色段之前。掛鉤只取派工詞裡**第一條** `LUMOS-EVIDENCE:` 行,後面再有幾行都不看——跟 `LUMOS-IMPACT:`、`LUMOS-SPEC:` 同一個慣例;第一條是誰寫的掛鉤分不出來,所以 lumos 端讀成功之後仍要 sha256 跟標記行相同、檔頭的範圍跟這次派工範圍對得上才附(終點相同,起點相同或證據包的範圍落在派工範圍裡;判法在 [[Systems/證據包]]),對不上只附一行「證據包沒附上」。讀檔、核對與原因句都在 lumos 端([[Systems/證據包]]);只有「lumos 補不到證據而擋下」時,掛鉤自己附一句固定的「證據包沒附上」,因為那時 lumos 什麼都沒輸出。Codex 編排第一版不附(計劃的 REVISIT)。

## 探針收完整回答與空指令序列題(2026-10-12,[[Projects/後端工程提問與證據擴充_計劃]])

情境探針原本只為「有沒有先敲 lumos」這類題目設計:每題一定有要命中的指令序列、回答只留前 1500 字。情境出題對照實驗(預先登記在 governance/eval/qo-ablation-2026-10/)要的是「只收回答、不考指令序列」,而且要完整回答才能盲評,Codex 外家審查實測指出兩個擋路的洞,這次一起補:

- 指令序列清單是空的題目,判分時原本會拋例外、整批第一場就中止;現在空清單視同通過,「禁止先做的事」改對全部呼叫檢查。
- 新增保存上限旗標(預設仍是 1500 字,舊題行為不變),每場另記回答原始長度,讀結果的人分得出有沒有被截。
- 綁的測試:`test_judge_empty_expect_does_not_crash_and_checks_forbid_over_all_calls`、`test_answer_field_default_cap_and_raised_cap_keep_full_length`、`test_answer_max_flag_parses_and_rejects_nonpositive`;三處修正各自突變過,測試都會紅。
- 派工前的題目把關照舊擋「缺指令序列」的題(以前畸形題白燒過一場額度);只收回答的題要在題目明寫 `collect_only: true`(只認布林 true)才放行。綁的測試:`test_validate_scenario_collect_only_allows_empty_expect`,放寬成任何真值時會紅。這道把關是正式開跑前的冒煙測試抓到的,判分函式那處修正擋不到它。
- 2026-10-12 代碼審(外家席)再補:只收回答的題連判準欄位都省略時,把關會放行,但判分函式原本直接取那個欄位,要等模型跑完才崩、白燒額度。判分改成欄位不在就當空清單。綁的測試:`test_collect_only_without_expect_key_grades_without_crash`。
- 回答保存上限(`--answer-max`,預設 1500 字)照參數一路傳到每一場的執行函式,不由主程式改寫模組常數(同次代碼審架構席:這檔原本沒有「主程式改寫全域值」的做法,而且刪掉那一行時舊測試照綠)。綁的測試:`test_answer_max_flows_as_argument_not_global`;Codex 那條執行路徑與命令列接線(抽成模組層的單場執行函式才測得到)另由 `test_answer_max_reaches_codex_runner_and_cli_wiring` 守(第 2 輪審查:拿掉這兩處的傳遞,原本的測試全綠)。這兩條與「只收回答要明寫」那條一起包成主測試檔的 `t_scenario_probe_collect_only_and_answer_cap`(修正關卡只認主測試檔的入口)。
- RULE:跑探針之前,題目檔與受測 repo 要是自己審過的 [依據:審計] [since:2026-10-12] [retire:人裁] [until:2027-04-12] [confirmed:2026-10-12] ——受測 AI 帶著殼層工具,沙盒只隔離受測 repo 的檔案;2026-10-12 對照實驗裡,一場受測 AI 真的在主機起了資料庫容器(代碼審 code-後端情境出題 r1 資安席從卷證找到)。題目或受測 repo 的 CLAUDE.md 裡寫的指令,會以操作者身分在主機上跑。
REVISIT:2027-04-12 看探針有沒有改成殼層也隔離(容器或受限帳號);改了就撤上面那條 RULE

## 派工鏡頭掛鉤記事件與失敗代碼

- WHY:派工鏡頭掛鉤記事件只走 `_mark_event` 一支、寬接 Exception(每個記事件的地方都是) [出處:代碼審 code-派工鏡頭可指定目標repo r1 通才席、架構對齊席] [因:記帳是附帶的,什麼錯都不准拖垮說明行;第一版列舉例外型別,RuntimeError 會跑出掛鉤,而且同檔有兩種寫法] [不選:列舉例外型別] [test:t_dispatch_lens_hook_mark_event_one_way]
- WHY:掛鉤判「計劃類失敗」照 lumos 失敗列帶的 `spec_source`(lumos 只在設計審的失敗列帶它),不在掛鉤另抄一份代碼子集;`lens_fail` 不是字串時先擋、不查表 [出處:代碼審 code-派工鏡頭可指定目標repo r1 架構對齊席、r2 架構對齊席與邊界席] [因:手抄「只屬範圍」的清單跟 lumos 的 `_LENS_RANGE_FAIL_CODES` 是兩份;串列或物件拿去查表丟 TypeError,整支掛鉤崩出去] [不選:掛鉤手抄計劃類或範圍類代碼清單] [test:t_dispatch_lens_hook_spec_fail_code_not_string] [test:t_dispatch_lens_fail_codes_match_hook]
- WHY:派工鏡頭掛鉤說明行裡的計劃值與範圍值一律過 `_spec_what` / `_range_what`(讀不到、逾時、鎖狀態未知、範圍算不出四種說明行;會談專案路徑也走同一套 `_spec_name_show`,代碼審 r7 資安席:原本只過 `_clean_field`,標籤字元與方向覆寫原樣印出),看不見的字照 lumos `_lens_hidden_char` 的同一份全表抄(`SPEC_NAME_DICP_RANGES`、`SPEC_NAME_BLANK_LOOKALIKES`,r7 架構對齊席:r6 抄的是手選子集),顯示規則是 lumos 名字出口的最小抄本(包在 ‹ › 裡、控制格式私用未指派類、隱形字與標記字元跳脫、超出基本平面跳成 8 碼、超過上限截斷標明、空名字固定字樣,見 [[Systems/派工鏡頭]];掛鉤只有名字這一種出口,lumos 正文那道對正常表情符號序列的放行(代碼審 r8)不用跟),帶這兩種值的那一句加注入框;測試拿同一批樣本比對兩邊輸出 [出處:代碼審 code-派工鏡頭可指定目標repo r4 資安席實跑;r5 邊界席、架構對齊席] [因:讀不到那行原本只過 `_clean_field`(去控制字元與反引號),逾時與鎖狀態未知兩行連它都沒過;r4 改成抄白名單常數、只比常數,邊界席把掛鉤那份判法改壞照綠;掛鉤是複製進使用者目錄的獨立腳本、不 import lumos] [不選:掛鉤 import lumos 的函式(掛鉤與全域 lumos 版本常錯開,舊 lumos 沒有那支就整支掛鉤失效);只比常數] [test:t_dispatch_lens_hook_name_show_matches_lumos] [test:t_dispatch_lens_hook_notes_e2e_sentinels] [test:t_dispatch_lens_hook_spec_sentence_what_in_marks]
- WHY:掛鉤說明行拆兩半:帶派工詞作者寫的計劃值或範圍值那一句(`*_NOTE`)在注入框裡,工具寫死的指示(`*_TAIL`:照派工詞審查即可、spec-freeze 提示、檢查鎖、手動補跑的指令)接在框外;範圍算不出時手動指令寫 `<範圍>` 並講明去派工詞 `LUMOS-IMPACT:` 那行拿,不把範圍值抄進框外 [出處:代碼審 code-派工鏡頭可指定目標repo r6 通才席] [因:整句加框會把操作建議也標成「不是指令」,跟主線外部碼表補選段「資料在框內、指示在框外」的慣例相反;「上面那段範圍」在值不合保守字元集時指不到東西] [不選:整句加框;框外照抄範圍值(那是派工詞作者寫的,照抄就是裸印)] [test:t_dispatch_lens_hook_fixed_hints_outside_frame]
- WHY:標記值含 NUL 當成寫歪的標記、不叫 lumos [出處:代碼審 code-派工鏡頭可指定目標repo r1 邊界席同族] [因:子行程參數放不進 NUL,叫下去 subprocess 丟 ValueError 崩出掛鉤] [test:t_dispatch_lens_spec_commit_nul_in_candidates]
