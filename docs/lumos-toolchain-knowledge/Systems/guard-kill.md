---
type: system
status: done
created: 2026-07-10
updated: 2027-01-02
self_audit: gpt-5.6-sol/2026-10-07
about_code_stamp: batch-2026-08-23/2026-08-23/2faf3eec082c
responsibility: guard kill 殺傷力驗證:合約配方(kill-add/kill-rm)、隔離工作樹裡套宣告式壞法跑綁定測試的八態判定、殺傷力帳本與背書讀者;也是人裁(situation-rule)與改動選擇點(choice-kill)臨時配方的放行證據唯一判法(它們只用選用參數接上;AI 想的換法只提示、不當證據,自己判,在 AI想的換法 那篇);choice-kill 準備物件在每個平台組建樹後、跑配方前的呼叫點(prep、prep_only)與它在那棵樹裡做的合批編譯檢查(原樹對照、批次套上與還原、單獨確認、編譯預算)與合併快篩共用的量齊單支基準(_kill_measure_singles);逐支流程、合併快篩、合批編譯、感染觀測與 AI 想的換法共用的寫檔圍欄(_kill_target)與還原步驟(_kill_revert)。不負責:挑哪些行產生壞法(規格閘的選擇點那段)、治理帳的判定紀錄
tags:
  - type/system
  - status/done
  - risk/守衛面
  - scope/guards-gates
summary: |-
  WHY:[2026-10-02 Projects/代碼審修正關卡第0步_計劃]建、收隔離工作樹那段抽成共用的 `_isolated_worktree`(with 區塊,寫法照 _vault_write_lock;修正關卡也用);guard kill 照舊在平台根下 `git -C` 建樹、測試在樹裡的平台根跑(2026-11-13 起;原本在樹的最上層)、建樹失敗記 error 繼續下一個平台、--keep-worktree 的「現場保留」由 guard kill 自己印(--json 時印到標準錯誤),行為不變 [test:t_isolated_worktree_shared]
  RULE:[since:2026-09-22][confirmed:2026-09-22][retire:連續兩季沒有任何專案用 guard plan,或誤擋多過真擋]合約可以「預告」:`lumos guard plan … --name <短名>` 一次寫好預告標記(`★INVARIANT-PLANNED★`,既有合約抓取撈不到它)與一個待完成的守衛驗證節點並雙向連好;查那篇功能節點時預告會另起一段印出來(還沒有測試在守、最遲哪天);逾期讓自檢出 issue(推送與 CI 靠它擋)、七天內先唸不擋、**到期當天不算過期**、**不准延期**;★本機推送只擋「這次改動碰到的」那幾條★(靠守衛節點→家節點→about_code 兩跳算交集;算不出來本機放行、CI 仍擋),別人的逾期會列出來但不擋你的推送;做完 `guard settle` 就地轉正,不做了 `guard abandon` 立墓碑(要先 `signoff --ref`)。★威脅模型是防忘記不防繞過★:改日期、改型別、刪節點檔都繞得過,刻意不補,寫在計劃的誠實界線。單源 [[Projects/必要合約清單_計劃]] [test:t_guard_plan_creates_marker_and_node]
  PITFALL:[2026-09-22 代碼審 r2 blocker]預告行是「合約文字 + 指令接在行尾的 `[watch:…] [due:…]`」,轉正與棄置要靠還原出原始合約文字才找得到那一行。★只能剝行尾那一對,不能把整行同樣字樣都剝掉★:合約文字自己寫到那兩個字樣時(這個 repo 滿篇都是方括號標籤寫法)就還原不出原文,那條預告從此轉不了正也棄置不掉、逾期還一直擋推送,只剩手改檔案一條路 [test:t_guard_claim_with_bracket_tags_still_settles]
  RULE:[since:2026-09-23][confirmed:2026-09-23][retire:有專案反映必填短名擋掉了正常流程(例如批次腳本登記大量預告)]★守衛節點的檔名要人給短名★:`--name` 必填、24 字內、只收中英數字底線連字號,檔名 = 日期_短名。原本拿合約原文前 40 字當檔名,斷在句子中間(rtb-production-agent-demo 回報)。舊規則截斷出來的檔名,自檢會在不擋的那一層點出來——判法是精確比對(檔名等於原文被截斷的樣子、而且原文真的比截斷長度長),手取的名字不會被點到。單源 [[Projects/必要合約清單_計劃]] 〈守衛節點的檔名〉 [test:t_guard_plan_requires_short_name]
  WHY:[2026-09-22 提交 eca5f218 合約預告]規則只認「節點身上有 guards 欄位」的守衛節點,不看 status 字面值——手寫 `status: pending` 的人不該被拖進整套規則;判準跟著節點走,改名搬家都對得上
  WHY:[2026-09-28 Projects/存量漂移防線_計劃]settle 轉正時把 guard plan 寫的四種預告句改成歷史說法(TEST 句改成哪天轉正、由家筆記的正式行守,不寫測試名;WHY 行尾加已轉正;正文兩句改寫),status、標籤與句子同一次寫入。原本轉正後守衛紀錄照樣寫著「還沒有測試在守」(rtb 考卷 A4–A6)。句型比對跟 [[Systems/存量漂移守衛]] 的 c1 共用同一支,從行首比、第四句含反引號
  PITFALL:[2026-09-28 設計審 r3 外家席]plan、settle、abandon 原本改家筆記都在寫入鎖外,兩個指令同時改同一篇家筆記,後寫的會用舊內容蓋掉先寫的(例:settle 蓋掉同時 plan 寫的預告行,留下 pending 守衛紀錄卻沒有預告行);現在三支各自從讀到寫整段拿鎖。settle 第一步做完、第二步失敗時重跑只補第二步,守衛紀錄已是 pass 就回 0 [test:t_guard_commands_hold_vault_lock] [test:t_guard_settle_recovers_half_done]
  KEY:★INVARIANT★ guard kill rc 優先序:survived→rc1、drifted/abort/error→rc2、弱證據(unattributed/timeout)不放行執行錯誤 [test:t_guard_kill_rc_precedence] [audit:sonnet/2026-07-29]
  KEY:★INVARIANT★ guard kill --json 模式**成功跑完時(rc 0/1)** stdout 恰一行合法 JSON(所有診斷走 stderr;rc2 早退路徑不印 JSON=範圍外,明文收窄) [test:t_guard_kill_json_purity] [audit:sonnet/2026-07-29]
  KEY:宣告式壞法(人寫,從業務行為推導非實作反轉;繞開等價變異不可判定)｜run_cmd由config宣告(platforms.X.run_cmd/legacy test.run_cmd,{method}佔位+shlex.quote+killpg;平台寫了模組指令表 module_cmds 時,筆記登記的配方與臨時配方都照綁定測試所在的模組換成表裡那條,表的寫法見 [[Systems/test-profile-multiplatform]])｜**八態**(2026-07-29 oracle品質包升級,取代舊六態):killed(強證據,歸因到綁定測試)/killed_unattributed(紅了但歸不到該測試)/timed_out_weak(**不再計為 killed**,舊版歸 killed 是假強殺)/survived(稻草人rc1)/drifted/abort/error/skipped(2026-11-14 改動選擇點起:只在傳了 stop_group_on 時出現,同一組已有決定性結果就略過,不算進 rc)
  KEY:baseline前置(cargo-mutants)防假殺;timeout=baseline×5下限20s(LUMOS_KILL_TIMEOUT_FLOOR可覆寫;C# 與 Swift 另跟同一棵樹量過最久的基準取大、有總時限時壓到剩下的秒數);worktree只隔離原始碼不隔離DB(hermetic警語);HEAD基準(dirty大聲警告)
  KEY:★DEBT★ hydration(未提交帶入)與lockfile v1砍(否決位裁);E2E maestro {method}不適用;冷build成本;submodule不init
  KEY:★誠實界線[2026-07-23 日報吸收]★——殺傷率有天花板:「殺得掉」≠「殺得準」。研究(arXiv 2606.10417)實測突變殺傷率 7-9 成的測試仍漏一大片未真正驗到的行為,且很多「殺掉」是程式碰巧崩(rc≠0)、非斷言真的檢查了被改壞的行為。(更正 2026-10-12：原文數字是殺傷率超過九成、甚至百分之百的方法仍有一半以上漏驗行為,7–9 成那兩桶只占 5.6%;「很多殺掉是碰巧崩」原文找不到,原文反而以「殺掉要靠斷言偵測」為前提。「killed 只證翻紅、不證斷言指到被改的欄位」是 Lumos 自己的推論)**對 lumos 兩重意義**:①guard-kill 判 killed 只證「綁定測試對這個壞法翻紅」,不證斷言指到被改的業務欄位——高風險合約可加一句「準殺」檢查(失敗測試斷言須提及被弄壞的欄位/行為,非只看 rc)②**打臉 2026-07-22 日報 inspiration「把 Check K 健康指標從『數測試』換成『殺傷率』」**(該 inspiration 未落地)——別把可鑽的『數量』換成另一個可鑽的『殺傷率』;真要換,健康指標得是『準殺』(斷言驗到規則),不是裸殺傷率。載重合約留「這條到底驗了哪些行為」比留一個殺傷率數字誠實
  DEP:[[Systems/check-t-sentinel]][[Systems/test-profile-multiplatform]]
  TEST:t_guard_kill(八態+M1/M2殺手測試)+t_guard_kill_attribution+t_guard_kill_rc_precedence+t_guard_kill_json_purity+全套923綠 | VERIFY:[[Verification/2026-07-10_guard殺傷力驗證]]
  WHY:[2026-09-29 Projects/存量漂移改法_計劃]guard settle 對「已 pass 但預告句還在」補改句(以前一律回 0 印已轉正),前提不符回 2——把 settle 當重跑無害在腳本裡呼叫的地方會看到新的失敗;--test 只在待完成時要、--date 只給補改句用。轉正日期依序取 --date、那篇已寫的日期、守衛紀錄第一次變成 pass 的提交(那筆也是檔案第一次出現就不算、shallow 擋),★不拿今天充數★;不用 git log -S 合約文字:settle 是原地換行、出現次數不變,找不到轉正那次(設計審 r1 四席報到)
  WHY:[2026-09-30 [[Projects/漂移修法補強_計劃]] 第 3 節]settle 找不到某種預告句時的提醒改成「找不到<名稱>——可能已經是轉正後的說法(不用改),或被手改過(看一下)」:rtb 用 drift fix --kind c1 修時,已經手改成轉正說法的句子被講得像出錯。不區分兩種情形(前兩版要工具自己辨認轉正後的說法,設計審 r2 整類拿掉),由人看;drift fix c1 的結果訊息接同一支函式的同一句,不改判定與回傳值 [test:t_drift_fix_c1_missing_message]
  WHY:[2026-09-29 Projects/存量漂移改法_計劃]改句、前提、轉正日期推導放 guard 這邊,drift fix 往下呼叫、guard 不呼叫 drift;settle 句下一個非空行已經是人手補的「已轉正」段時刪掉 settle 句、不再疊一行,待完成的轉正與補改走同一支——同一種句子不因入口不同而結果不同
  WHY:[2026-10-01 [[Projects/併發與效能表態要合約背書_計劃]]]kill-add 多 --covers(驗過的題目 id,只收標了 needs_backing 的題;同一條配方只多帶 covers 就只更新 covers);配方身分改由共用函式 _kill_recipe_key 判(同筆記、invariant、file、old 的 json 序列化雜湊)——kill-add 判重、kill-log 的 recipe_id、寫表態分組三處共用
  WHY:[2026-10-01 同上]kill-log 每筆多 covers、recipe_id、head_sha(沙盒實際檢出的完整 sha,先取 sha 再用它建沙盒)、weak(整套一起跑、flaky 平台、配方所在筆記有未提交改動、寫檔後修改時間沒能錯開任一成立;最後一項 2026-10-02 加,見 [[Projects/殺傷力驗證編譯快取誤判_計劃]]);既有 commit 欄語意不變;kill-log 現在有兩個讀者(gov 統計、寫表態算背書),都走 repo 既有的 errors=replace 逐行容錯讀(代碼審 r1 架構席:原本另寫的位元組讀法與寫入前補殘行換行是第二種做法,已拿掉);guard 層的 kill-add 因 --covers 多了一條對題目表(_stack_spec_by_id)的依賴
  WHY:[2026-10-01 [[Projects/殺傷力配方失配提醒_計劃]]]配方失配(程式重構後原文找不到或出現好幾次)原本只有手動跑 guard kill 才看得到(rtb 2026-10-01 巡檢一次 10 條)。現在三處補上:kill-add 寫入時驗「這次要寫進去的那一條」,不是恰好一次就在標準錯誤多印一行提醒、照舊寫入(保留「宣告不擋、跑時擋」,既有測試刻意用失配配方測 guard kill);doctor P2 每次逐條數(只提醒,--ci 記 check-p2);kill-rm 給失配配方一條修法(身分含原文,不先移掉舊的就改不了)。guard kill 的判法不改,判斷函式重演它的走法(2026-10-02 [[Projects/殺傷力配方當場試跑_計劃]] 給它加了挑配方與交回結果的選用參數;2026-11-13 [[Projects/情境題答案要引規格出處與回寫循環_計劃]] 另加臨時配方 recipes_override,見下方那行 WHY) [出處:[[Projects/殺傷力配方失配提醒_計劃]]] [因:配方失配原本只有手動跑 guard kill 才看得到] [test:t_guard_kill_add_warns_drifted_recipe] [test:t_doctor_kill_recipe_drift] [test:t_guard_kill_rm]
  WHY:[2026-10-06 [[Projects/殺傷力配方綁的測試要在合約清單_計劃]]]配方綁的測試不在合約行的 `[test:]` 清單上時提醒(kill-add 寫入當下一行、doctor P2 第三則):合約清單是推送前會真跑的綁定測試,配方驗的是清單外另一支時,殺傷力證明的不是推送閘守的那支(rtb 一條 F7 合約就是)。比的是 guard kill 實際的跑法,方法名在清單上而平台不同另講(清單寫 `ios:Foo`、kill-add 沒帶 --test/--platform 時配方存成帶前綴字串、會在預設平台跑) [出處:rtb 第三輪提案 D3、設計審 r1 六席] [因:kill-add 帶 --test 時完全不比對] [不選:擋下(清單外可能是刻意更細的測試,要人判)] [test:t_kill_add_warns_test_not_bound] [test:t_doctor_kill_test_not_bound]
  WHY:[2026-10-02 [[Projects/殺傷力配方當場試跑_計劃]]]rtb 修配方時重加一條要跑整篇才知道殺不殺得掉,P2 也看不出「原文對得上卻殺不掉」。guard kill 加 --id(對整篇比對、規則跟 kill-rm 同一支,在合約片段過濾之前;對到格式壞的回 2 叫人先 kill-rm,判法跟 P2 同一支 _kill_recipe_judge,不讓人照列表抄短身分踩進既有的崩潰;代碼審 r1 抓到原本只擋不是物件、r2 抓到另寫一支判法跟 P2 結論不同);kill-add --try 寫完只跑那一條,回傳碼照 guard kill、★不看 weak★(筆記剛寫沒提交、weak 一定是 true,看它的話回傳碼分不出殺不殺得掉),另印背書不採信;doctor P2 另列最近一次真跑判 survived 的配方,閘名另開 check-p2s(照 check-s/check-s2 先例,kind 用 warned 治理帳的多日沒人理與折疊才算得到) [test:t_guard_kill_only_ids] [test:t_guard_kill_add_try] [test:t_doctor_p2_lists_survived]
  WHY:[2026-10-02 同上 設計審 r1 正確性席]P2 的 survived 清單取每條配方「最近一筆」比 ts、不比檔內順序:本 repo 的 kill-log 進版控,多個會談各自追加再合併後檔內順序可能倒。跟合約背書刻意不同——背書判 survived 看這版任何一筆、跟順序無關;同 ts 取先出現的,跟背書取最新那筆同一個規則。ts 是當地時間不帶時區,guard kill 寫 ts 那句改成帶時區時一起改
  PITFALL:[2026-10-02 同上 代碼審 r1–r3]guard kill --id 擋格式壞的配方,同一類問題連三輪:r1 只擋不是物件、r2 另寫一套判法跟 P2 結論不同、r3 改用 P2 判法但它在 file 不是正式寫法時停在 path、不看 old/new。第三次換形狀:guard kill 在當掉的兩步原地擋(數原文前、原文恰好一次之後,記 error「配方欄位格式不對」),第四輪(另開一輪)發現原地擋只抄了判法的一部分,改成判法與 guard kill 共用 _kill_old_issue/_kill_new_issue 兩支——同一個判斷只寫一次;落單替身字元那一類試過讓寫 kill-log 與印 --json 經 _kill_esc,上限輪發現壞字元會寫進進版控的帳、讓 lumos gov 當掉,撤回、整類留在 [[Issues/guard kill遇到格式壞的配方整支崩潰]];--id 只擋判法說的 malformed;對照測試把「配方欄位格式不對」也算 malformed ↔ error [test:t_guard_kill_only_ids] [test:t_kill_recipe_check_matches_guard_kill]
  PITFALL:[2026-10-02 同上 設計審 r1 三席實測]「原文那段已列過的不重複列」原本收所有不是 ok 的配方,設定檔壞時每條都判「設定讀不了」→ survived 清單整段變空;只收真的逐條列出的狀態碼,cfg 與 noroot 不收 [test:t_doctor_p2_lists_survived]
  PITFALL:[2026-10-01 設計審 r2–r3 正確性席實跑]在工作目錄用 realpath 前綴判圍欄,跟 guard kill 判得不一樣:它的工作樹是「暫存資料夾/wt」、從 HEAD 檢出,所以 `../wt/x` 爬回來算在內、解析到 repo 頂本身算逃逸、連結迴圈是開檔失敗不是逃逸、沒提交/被忽略/子模組裡的檔它沒有。判斷函式原本照這些重演,代碼審四輪都被抓到新的對不上(大小寫、Unicode 寫法、檔案連結還原、記憶體),2026-10-01 改成規定 `file` 必須是提交裡的正式路徑、其他一律提醒改寫不預測;對照測試每一格用獨立 repo 真跑 guard kill(同一組的格子會被 guard kill 的還原互相污染) [test:t_kill_recipe_check_matches_guard_kill]
  WHY:合約審計第 3 問的反例可以記成「殘留」:`lumos guard residual-ask` 記第二個獨立代理的判定(治理帳閘名 residual-ask;同一條合約——節點加去標記、NFKC、空白壓成一個、剝零寬與控制字元(Unicode 類別 Cf、Cc)、去頭尾空白與句尾標點後的宣稱文字指紋(句尾加句號不算新合約,改字詞、改句中的小數點負號括號都算)——同一個反例只准一筆(編號比正規形:NFKC、casefold、連續非字母數字合成一個 -、去頭尾 -、再拿掉夾在字母與數字之間的 -,c1/C1/c-1/c_1 同一個、c1.1 與 c1-1 同一個、c11 不同);判過 testable 的反例記在同一把鍵(節點、指紋、編號)上——只准問一次是方便不是保證,換編號、改節點名、改字重問,靠推送分級的「新增了殘留」升 high 給高風險代碼審看([[Systems/pitfalls-code-loop]]);判定值不認得的帳列當成沒問過),`lumos guard residual --add/--remove/--reindex` 在合約行尾寫 `[residual:<資料夾>/<節點>#dN]` 並重寫殘留索引(每條帶殘留的合約一筆:節點、指紋、殘留決策、about_code、綁定測試所在的檔、殘留決策所在筆記 notes——解不出時記 {"unresolved": 原因},代碼審 r5、r6)。寫入當下驗:決策在且沒翻案(跟待決問題共用 _pq_decision_state)、內容非空且含每個 --case 那筆問答的 checker:、問答判 untestable、只收帶資料夾全名、合約行已有 [audit:];殘留指標比正規形(_pq_decision_target 解出的正式路徑+#dN;寫進合約行的也是正規形);--checker 只收半形真日期;已有同一個指標也照驗這次 --case 的問答;驗法只有一份 _residual_check(--add、--reindex、doctor 共用);寫入形狀照 guard audit(鎖、_contract_locate——guard audit、kill-add 也走它——、atomic_write_verify);每條路(含已經有了、沒有這個標記)結束前都重算索引、跟重算結果相同就不碰檔案(沒事可做的路補好了印「索引原本沒跟上,已補好」),索引寫不進去回 1、照實說合約行已改、跑 --reindex;--add 另驗這條合約最近一次 guard audit 的治理帳事件(閘名 guard-audit,guard audit 每次蓋戳記都記一筆;帳是捷徑或有別的硬連結時不寫、印「這次審計沒記進治理帳」——寫入端會跟著捷徑寫到別處、讀帳的一律拒收,代碼審 r4)晚於那個反例最晚一筆 untestable 問答(比完整時間戳記、ts 解析走共用的 _gov_ts、同一秒看帳裡先後;找不到事件或問答時間讀不出就擋;手冊順序 問答 → guard audit → decision-add → --add);residual 進 INV_TAG_RE,guard audit 重審只換 [audit:] 那段 [出處:[[Projects/審查收斂規則_計劃]]] [因:第 3 問只要肯重寫設計永遠構造得出壞法,2026-10-13 後端示範只能靠人喊停;分類與同意要由想收斂以外的一方做、而且留痕可回溯] [不選:把殘留塞在 [audit:] 值裡(第二種行內寫法、重審會抹掉,設計審 r1)] [test:t_guard_residual_write]
  WHY:doctor 在 Check T 未審那段旁多驗三件事:每個 [residual:] 過 _residual_check(問答、checker:、[audit:],手寫的標記在這裡現形);每個 [residual:] 指到的決策還在、沒被翻案(錯了印「去 <節點> 補回那筆決策,或 guard residual --remove」);殘留索引跟圖譜一致(整份比多重集合,鍵是節點、指紋、殘留決策、about_code、綁定測試所在的檔、殘留決策所在筆記(notes 欄,代碼審 r5)——代碼審 r4:原本拿節點加指紋當字典鍵,同一篇插一條同句合約、手寫索引只留舊的那筆就對得上;舊索引的 tests 欄不比;找測試所在的檔先剝註解,跟 discover_test_methods 同一支 _strip_test_comments),對不上給 guard residual --reindex;條目沒有 notes 欄的舊格式另報一行「舊格式,跑 --reindex 補上」,那幾筆的 notes 不算進不一致(代碼審 r6 通才席) [出處:[[Projects/審查收斂規則_計劃]]〈做法〉3、5] [因:pitfalls 分級只讀索引不載圖譜,索引漂掉就會漏升 high] [test:t_doctor_checks_residual_ref] [test:t_doctor_residual_index_legacy_format]
  TEST:殘留那一套另有 t_guard_residual_ask_once(只准問一次這個方便、索引一致性)+t_guard_residual_index_records_decision_note(索引記決策所在筆記、doctor 比這欄)+t_guard_audit_residual_hardlink_ledger(帳有硬連結不寫)+t_doctor_residual_index_multiset(索引比多重集合)+t_residual_ev_order_extreme_ts(極端 ts 不崩)+t_guard_audit_residual_symlink_ledger(捷徑帳不寫)+t_residual_ask_block_message_honest(擋下訊息照實講)+t_guard_audit_keeps_residual(重審不抹殘留)+t_inv_tag_strips_residual(剝標記)+t_residual_identity_normalized(身分正規形)+t_guard_residual_index_write_failure(索引寫一半)+t_residual_check_shared(三處同一套驗法)+t_residual_test_files_skip_comments+t_residual_decision_shared_resolve+t_guard_audit_and_kill_add_share_contract_locate+t_contracts_shows_residual+t_residual_identity_keeps_meaningful_punct(句中符號與編號分隔符不抹)+t_residual_testable_sticks_to_case(同一條合約判過 testable 不准改判,改字重問交給推送分級)+t_guard_residual_noop_keeps_index(沒事可做不碰索引)+t_residual_unknown_verdict_ignored+t_residual_add_audit_after_ask(審計在問答之後)+t_residual_add_audit_event_order(比 guard-audit 事件的時間戳記、取最晚一筆問答)+t_residual_case_key_joins_letter_digit(c-1 與 c1 同一個)+t_residual_claim_fp_strips_invisible(指紋剝零寬與控制字元)
  WHY:cmd_guard_kill 多一個選用參數 recipes_override(一串臨時配方,給了就不讀筆記的配方、只跑這幾條,建隔離工作樹前清殘骸;同一個平台的各組共用一棵樹之後,被強殺留下的那一棵比以前單一組的大,一般 guard kill 跑筆記配方時仍不清),搭既有 result_out 交回判定(rows 多 detail、weak_why 與殺傷力帳本那筆實際的 log_recipe_id,人裁照抄進治理帳、兩本帳接得起來);那幾筆殺傷力帳本多帶 source: situation-rule,doctor P2 最近一次 survived、表態背書、資安背書都經 _backing_kill_rows 讀帳、碰到就跳過(只認筆記宣告的配方);_kill_run 被 Ctrl-C 打斷時收掉測試的程序群組再往上丟(人裁那段另把 SIGTERM、SIGHUP 轉成同一條收尾);keep=True(--keep-worktree)保留的現場寫保留標記 .lumos-keep,清殘骸跳過。其他呼叫端不傳、行為不變 [出處:[[Projects/情境題答案要引規格出處與回寫循環_計劃]] 範圍 4] [因:人裁要當場證明這一段換寫法測試會紅,判法要跟 guard kill 同一支] [不選:另抽一支共用的殺傷力函式(判法逐項對齊 cmd_guard_kill 的既有約定)] [test:t_guard_kill_recipes_override] [test:t_kill_log_situation_rule_rows_skipped]
  WHY:人裁的訊號處理(_situation_rule_signals)照業界兩段式:第一個 SIGTERM、SIGHUP、Ctrl-C 印「再按一次…強制結束」並轉成 KeyboardInterrupt,經過 _isolated_worktree 的 finally 溫和收尾(worktree remove、刪暫存資料夾);第二個訊號強制結束——收掉還在跑的測試程序群組(_KILL_RUN_LIVE)、刪自己建的寫入鎖檔、印目前進度(計劃已寫帳沒記時先印補記事件)後 os._exit,工作樹與暫存資料夾留給一天後的清殘骸(人裁開 sweep_repo);寫回段只從拿到寫入鎖之後才把第一個訊號延後到檢查點,等鎖時照樣中斷;跟 lint 工作樹(_lint_wt_on_term,任何地方都立刻 os._exit)不同的只在第一個訊號:人裁的收尾在 finally 裡,只有轉成例外才經過;keep=True 但樹沒建起來時不寫保留標記、照一般收掉、on_keep 給 None(guard kill 印沒建成) [出處:governance/review-reports/code-情境題引規格出處/r3-intake.md 分組 1、4;https://github.com/h3js/srvx/pull/163] [因:os._exit 不跑 finally;r2 把第二個訊號改成只記下後,收尾卡住時實測 20 秒停不下來、等寫入鎖時最長 60 秒不理 Ctrl-C] [不選:第二個以後只記下(r2 做法,沒有逃生口);抽一支兩邊共用的訊號處理(要不要經過 finally 是兩邊需求不同)] [代價:強制結束留工作樹殘骸,一天後才被清] [test:t_situation_rule_double_signal] [test:t_situation_rule_force_kills_live_group] [test:t_situation_rule_write_phase_signals] [test:t_situation_rule_signal_during_write] [test:t_isolated_worktree_keep_failed_build]
  WHY:臨時配方(recipes_override,只有人裁在用)多認一欄連帶替換 also(清單、這一版最多一筆,只由人裁 --import 產生):主替換之後在記憶體逐行套,old 那一行要恰好一行整行相等;格式不合(共用小檢查 _kill_also_issue:old 是一整行、new 以 old 開頭、多出來每一行都是 import 行)或套不上判 error、不寫檔、不跑壞法那一次;筆記宣告的配方帶了也不理。判定是 killed_unattributed、timed_out_weak、abort 時,kill-log 那筆與 result_out 每列多 fail_excerpt:先把工作樹的字面與 realpath 遮成 <worktree>、家目錄遮成 ~(只在路徑邊界換:後面接 / 或不是檔名字元,/Users/a2 不會被 /Users/a 換掉)再挑 e:、error:、E  、FAILED 開頭與 FAILED 結尾的行和 What went wrong 區塊,每行 200 字、總共 800 字,挑不到才退回結尾;既有 tail 欄不動 [出處:[[Projects/人裁殺傷力在真實Android專案跑得起來_計劃]] 範圍 2、6] [因:真實 Android 專案逐一 import 時換成兄弟寫法編譯失敗、人裁一律被拒,而帳本只留 Gradle 固定的結尾提示、看不出原因] [不選:工具依觸發字猜 import 的套件(設計審 r1 四席:型錄觸發字混著成員名與跨套件名,會補出不存在的 import);另抽一支共用的殺傷力函式] [代價:連帶替換放寬了只改這一段,所以只准多加 import 行] [test:t_guard_kill_also_rejects_non_import] [test:t_guard_kill_also_only_override] [test:t_kill_log_fail_excerpt]
  WHY:guard kill 的基準與壞法在隔離工作樹裡的平台根跑 run_cmd(工作樹加上平台根相對所在 repo 最上層的路徑,_kill_run_dir),跟推送前的合約測試閘(_run_bound_tests 在平台根跑)同一處;平台根就是 repo 最上層時是工作樹本身、行為不變;平台根在 HEAD 那一版不是資料夾(沒提交)判 error、基準不跑;配方的 file 照舊從工作樹最上層算,撞名判定與人裁的模組候選本來就從平台根算 [出處:[[Projects/人裁殺傷力在真實Android專案跑得起來_計劃]] 範圍 2;代碼審 code-人裁殺傷力android r1 g1] [因:原本殺傷力在工作樹最上層跑、合約測試閘在平台根跑,平台根是子資料夾時同一條 run_cmd 只能顧一邊——人裁叫人加 cd <平台根> && 讓殺傷力過,之後每次推送的合約測試閘都紅] [不選:run_cmd 前面加 cd 的慣例(只顧殺傷力一邊);兩處各一條 run_cmd(同一個設定兩種語意)] [代價:平台根是子資料夾、run_cmd 原本寫成從 repo 最上層跑的舊設定要改成從平台根寫(合約測試閘本來就照平台根跑,這種設定原本在推送前就是紅的)] [test:t_guard_kill_runs_at_platform_root] [test:t_isolated_worktree_shared]
  WHY:cmd_guard_kill 多四個選用參數給改動選擇點的 choice-kill(都不傳時行為與輸出不變):source 決定寫不寫殺傷力帳本(是 choice-kill 時整個不寫帳本)、choice-kill 時也不印配方層橫幅(「有配方 SURVIVED」「全部弱證據」,2026-12-01 [[Projects/實驗回饋小修第一批_計劃]] 範圍 3)、stop_group_on(配方的 group 同一組出現強 killed、編不過、逾時就把其餘記 skipped 略過,skipped 不算進 rc)、on_row(每條配方結束就交出那一列,weak 當場蓋好)、should_stop(配方之間問要不要停);活著的隔離工作樹登記在 _KILL_WT_LIVE,第二個終止訊號強制結束時印出路徑 [出處:論文 2.1 每個壞法只跑相關測試的近似 https://arxiv.org/pdf/2102.11378;[[Projects/改動選擇點都要有需求守住_計劃]] 範圍 2] [因:沒有覆蓋率挑最小測試集,一個壞法已判定就不該再花 Gradle 時間] [不選:另抽一支共用的殺傷力函式(本篇既有否決)] [test:t_choice_kill_batch]
  WHY:背書讀者(_backing_kill_rows:doctor P2、表態與資安背書)改成殺傷力帳本那筆 source 非空就略過,不再只認 situation-rule:臨時配方不是筆記宣告的配方,任何呼叫端帶的都不算背書 [出處:[[Projects/改動選擇點都要有需求守住_計劃]] 範圍 5] [因:將來別的臨時配方呼叫端帶 source 時不用再改讀者] [test:t_kill_log_situation_rule_rows_skipped]
  PITFALL:帶弱證據的 killed(修改時間沒錯開、平台標 flaky)也被當成決定性結果,stop_group_on 停組、同組其餘測試記略過,壞法落成 no_result,本來能強殺它的下一支測試沒跑 [出處:代碼審 code-改動選擇點 r1 b21;論文 2.1 https://arxiv.org/pdf/2102.11378] [根因:_KillHooks.flush 的停組鍵三元式兩邊都回 killed] [修法:弱證據的 killed 記成 killed_weak(不在 stop_group_on 裡)] [test:t_choice_kill_weak_evidence]
  PITFALL:兩個平台各有一支同名測試守同一個壞法時,配方身分(_kill_recipe_id 不含平台)撞號,choice-kill 收列時一支永遠收不到、存活被記成缺結果、殺掉被記到另一個平台 [出處:代碼審 code-改動選擇點 r1 b22] [根因:_ChoiceKillRun 只用配方身分對回列] [修法:對回時用 (配方身分, 平台);列上本來就帶平台] [test:t_choice_kill_same_name_two_platforms]
  PITFALL:guard kill 原地數 old 與配方判讀用 str.count(不算重疊出現),old 在檔裡重疊出現兩次時被當成恰好一次、replace 第一處改到的可能是別處 [出處:代碼審 code-改動選擇點 r1 b11 同族] [根因:Python str.count 只算不重疊 https://docs.python.org/3/library/stdtypes.html#str.count] [修法:兩處改走 _count_overlapping(重疊也算;說明字面照舊「命中 N 次」「原文出現 N 次」)] [test:t_choice_unique_overlapping]
  WHY:cmd_guard_kill 的新選用參數(stop_group_on、on_row、should_stop、source)另有一支直接守「不傳時同組兩條都跑、沒有略過列;傳 stop_group_on 時略過列不算進 rc 與全部 killed 的配方數」 [出處:代碼審 code-改動選擇點 r1 k4;[[Projects/改動選擇點都要有需求守住_計劃]] 範圍 2] [因:rc 優先序與 --json 純度兩條合約原本只靠 choice-kill 的端到端測試間接守] [test:t_choice_guard_kill_new_params]
  WHY:cmd_guard_kill 多一個選用參數 merge(_KillMerge,跟 _KillHooks 同形)給 choice-kill 的合併快篩:能合併的平台組(_kill_merge_ready:run_cmd 是帶模組的 Gradle 單元測試任務、恰好一個 {method} 接在 --tests 後、名稱檢查都過、不 flaky、筆記沒未提交、剩下時限夠量齊、結果資料夾在工作樹裡、指令不超長)開跑先在乾淨樹上量齊單支基準、再跑一次合併基準;每個壞法先把單支基準綠的測試合成一次 Gradle 呼叫,結果檔逐檔交 _secev_junit_facts,乾淨而且沒有失敗才整批記存活,其餘配方原樣交回逐支迴圈本體(_kill_merge_iter 是產生器,本體一字不改;合併有失敗時先跑名單裡的,見 [[Projects/選擇點變異加速第二段_計劃]]);同一平台組連續 5 次沒跑到測試就逾時、讀不出、沒有結果檔或被系統收掉就停用(斷路器;〔第四段起跑到測試後逾時另外數、連續 15 次才停用,見 [[Projects/選擇點變異加速第四段_計劃]]〕;〔第三段起停用後每 10 個壞法試探一次,試探讀得到結果檔就恢復,見 [[Projects/選擇點變異加速第三段_計劃]]〕);不傳時行為與輸出不變 [出處:[[Projects/選擇點變異加速_計劃]];Gradle 文件多個 --tests 都生效 https://docs.gradle.org/current/userguide/java_testing.html] [因:存活的壞法要跑完全部測試,每次 Gradle 呼叫的固定成本是大頭;合併只判存活,判錯的方向是多擋不是放行] [不選:合併也判殺掉(兩輪設計審卡在歸因);另抽一支共用的殺傷力函式(本篇既有否決)] [test:t_choice_kill_merge_all_survive]
  WHY:合併快篩照計劃做法 3 的步驟分成套壞法 _kill_merge_apply、讀結果檔 _choice_merge_facts、斷路器 _kill_merge_breaker、交存活列 _kill_merge_emit,_kill_merge_screen 只留順序 [出處:2026-11-23 代碼審派審前 lint-new] [因:新增告警閘擋複雜度超過 10 的函式,這個 repo 正式程式的先例是拆函式、不放行,只有一次性量測腳本放行過] [不選:lint-waive 放行] [test:t_choice_kill_merge_breaker]
  WHY:訊號處理 _situation_rule_signals 的狀態物件多一個選用回呼 on_first:第一個訊號(SIGINT、SIGTERM、SIGHUP 一樣)記下之後呼叫一次,回呼出錯不擋;choice-kill 由 _ChoiceKillRun._on_first 組回呼:有合併快篩叫它的 on_signal、有覆蓋準備物件(_KillPrep)也叫它的 on_signal,兩者都走共用的 _kill_signal_marked,當場收掉 _KILL_RUN_LIVE 裡帶合併標記的程序群組(_kill_run 的 merge 給任一個帶 interrupted 的標記物件時在 Popen 物件上設 _lumos_merge、先標再登記,登記後再看一次 interrupted),合併快篩那個壞法不交列、合併基準那次不合併,接著停;單支基準與逐支配方照現在等那一支跑完;套完壞法、開快篩之前再看一次停止旗標;不設回呼的呼叫端(人裁 situation-rule、guard kill)行為不變 [出處:[[Projects/選擇點變異加速_計劃]] 做法 4;第三輪設計審資源席的兩個空窗] [因:合併呼叫一次可能 2.5–5 分鐘,對話工具逾時與 timeout 先送 SIGTERM、隔幾秒送 SIGKILL,不當場收會拖過寬限期] [不選:另開一張程序登記表;第一個訊號就收所有測試程序(逐支流程照現在只等一支)] [test:t_choice_kill_merge_interrupt]
  PITFALL:合併快篩開跑量齊單支基準時,單支實際比「支數 × 10 秒 × 1.5」那道門的單價貴,會把總時限吃光、一個壞法都不判(--no-merge 同情境至少判 1 個) [出處:代碼審 code-選擇點變異加速 r1 正確性 #1、資源 #3、r2 邊界 #1、r4 通才 #1、邊界 #1 #3] [根因:門檻只用固定單價估、被截斷而逾時的那支照寫進基準又丟停止] [修法:量完一支就用實測平均重估剩下的(〔第三段起平均不含這次量到的第一支、已量少於 2 支只看「照第一支再量一支夠不夠」〕;業界 Stryker、Blinky 用不帶壞法那一輪實測的耗時估),不夠就不合併、退回逐支、已量的留著,截斷的那支不寫進基準(_kill_merge_singles)] [test:t_choice_kill_merge_budget_reestimate] [test:t_choice_kill_merge_budget_edge]
  PITFALL:第一個訊號落在看完停止旗標之後、合併程序登記之前,回呼收不到、合併呼叫跑完整段 [出處:代碼審 code-選擇點變異加速 r1 正確性 #2、資源 #1、通才 #4] [根因:收程序只靠回呼看登記表] [修法:_kill_run 登記合併程序之後再看一次 interrupted、是就當場收(pthread_sigmask 包 Popen 不可靠,bpo-1975)] [test:t_choice_kill_merge_signal_race]
  PITFALL:快篩逾時上限不受剩下總時限約束,一次快篩可能超出 --max-seconds 好幾分鐘;只測上限的純函式時,呼叫端改回舊算式測試照綠 [出處:代碼審 code-選擇點變異加速 r1 資源 #2、r2 通才 #1、r3 通才 #1、邊界 #1] [根因:上限只看合併基準耗時與下限] [修法:快篩上限加 min(…, max(剩下總時限, 1))(_choice_merge_screen_cap),合併基準呼叫端同族(r3 邊界 #1);測試攔下 _kill_run 斷言兩處收到的逾時值,不用真實睡眠的端到端案例(負載下隨機紅,r3 通才 #1)] [test:t_choice_kill_merge_cap_wiring]
  PITFALL:壞法的配方一支都不在合併道(那幾支單支基準全紅)時照開一次快篩,還把它記成合併判 [出處:代碼審 code-選擇點變異加速 r1 通才 #2] [根因:開快篩前沒看配方跟合併道有沒有交集] [修法:_kill_merge_in_lane 先看,沒有交集就不套壞法、直接交逐支] [test:t_choice_kill_merge_no_lane_chunk]
  PITFALL:判法(judged)在交出的列與收尾各記一份,交出列上那份沒有讀者、兩份可能不一致 [出處:代碼審 code-選擇點變異加速 r1 整合 #4、通才 #1、架構對齊 #2、r4 整合 #1] [根因:建構後才設的合併旗標讓兩處各算一次] [修法:判法只在 _ChoiceKillRun 收尾算一份,結果列不帶 judged(on_row 與 result_out 照欄位白名單另組列,只有 --json 會整列吐出,測試看 --json)] [test:t_choice_kill_merge_cap_wiring] [test:t_choice_kill_merge_ledger_counts]
  PITFALL:比對兩次各自卡總時限的 choice-kill 測試(合併對 --no-merge),把睡眠與時限同比例縮小會在機器忙時隨機紅,兩邊跑到的壞法數誰多誰少都會發生(合併要先量基準、多一段開銷) [出處:代碼審 code-選擇點變異加速 r2 修正關卡,減半版並行三份兩份紅] [根因:固定開銷不隨比例縮小,絕對餘裕不夠] [修法:這類測試保留原本的絕對時限;要縮短耗時改用直接呼叫函式、換掉執行與剩餘時限的卡線測試] [test:t_choice_kill_merge_budget_reestimate]
  WHY:合併快篩有失敗時,_kill_merge_iter 照先紅順序交出這個壞法的配方(_kill_merge_failed_first:合併失敗名單裡的排前面、其餘接後面,兩邊各自維持守的測試排序;名單空照原順序);名單由 _choice_merge_classify 的選用參數 failed 在有失敗那一支照合併道原排序從寬算(任一筆 failure 或 error 案例的完整名等於它或以「. 加它」結尾就列),掛在平台現場 c.merge_failed、每個壞法開快篩前清空;判定仍由逐支單支結果決定,殺掉它的是先紅順序第一支強殺掉的那支 [出處:[[Projects/選擇點變異加速第二段_計劃]] 做法 1] [因:被殺的壞法成本大頭在逐支依序找第一支紅的(實測 19–96 次),合併結果已指出哪幾支紅] [不選:合併直接判殺掉;用結果檔歸因記殺掉者] [代價:開或關合併(含 --no-merge 重判),同一個壞法的判定可能在殺掉與跑不出結果之間不同、殺掉它的測試也可能不同,帳上會出現分歧;兩邊都不會記成存活,逾時變多由 [[Projects/選擇點變異加速第二段_計劃]] RETIRE-IF ④ 盯] [test:t_choice_kill_merge_failed_first] [test:t_choice_kill_merge_failed_names]
  WHY:一個壞法也合併(_kill_merge_ready 拿掉「壞法少於 2 個」那道,_KillMerge 不再收壞法數);一個平台組不合併時 _kill_merge_off 把固定原因記進 _KillMerge.plats[組鍵] = (False, 原因)(組鍵是(平台名, 模組資料夾或 None);無模組組寫進帳時攤平回平台名,模組組另放 module_groups;只這一處,run 的 merge_off 由它算出)並印一行「⚠ <平台>:這次不合併(<原因>),照逐支跑」(印不印由呼叫端傳 quiet:合併基準不乾淨照既有那行印、中斷與時限到只記不印;量基準途中停下時收到訊號記中斷、總時限到記時限到,常數 _CHOICE_MERGE_HALT_SIGNAL、_CHOICE_MERGE_HALT_DEADLINE;要記基準量不齊或合併道不足 2 支之前先看停止旗標(_kill_merge_halt_check),已停就照中斷或時限到記;_KillMerge.on_signal 在建訊號處理時就交給 on_first,不留空窗),守的不同名字不到 2 支先於時限門判,時限門排最後,時限不夠與基準量不齊同一行接要帶多大的 --max-seconds(已花秒數加約需秒數加 60 進位到百;基準量不齊時約需照 _kill_merge_need 估(進入量基準前缺基準的支數 × 已量平均,加上已有基準那幾支的實測耗時,再乘 1.5;缺 0 支時改說合併基準約需);〔第三段起平均不含這次量到的第一支〕);快篩沒跑乾淨的計斷路器原因(classify 原字串;〔第四段起跑到測試後逾時這種另外數的原因也記;清不掉舊的結果資料夾時快篩沒開跑,記的是固定那句原因、不是 classify 的字串〕)分組(同樣以組鍵)累計進 unclean、跳開那行印最後一次 [出處:[[Projects/選擇點變異加速第二段_計劃]] 做法 2–4] [因:--only 單點的存活壞法逐支 169 支約 30 分鐘、合併 16–18 秒;預設時限對 169 支整次靜默不合併;11-25 斷路器跳開原因沒記、事後查不出] [不選:把預設 --max-seconds 調大(對話裡跑會被工具逾時砍掉)] [test:t_choice_kill_merge_single_mutant] [test:t_choice_kill_merge_budget_hint] [test:t_choice_kill_merge_off_reasons] [test:t_choice_kill_merge_unclean_reasons]
  PITFALL:測試總檔新加的小工具函式跟既有的同名時,後定義的會靜靜蓋掉前面那個,兩處都改用新版本、本機子集照綠,只有全套的重複定義檢查會紅 [出處:2026-11-24 選擇點加速 PR CI 紅] [根因:功能分支推送前只跑文件子集,重複定義檢查只在全套跑] [修法:新工具函式先 grep 測試總檔有沒有同名] [test:t_test_file_no_duplicate_defs]
  WHY:合併快篩的斷路器跳開後改成半開:_kill_merge_iter 在斷路器停用(plats 是 (False, _CHOICE_MERGE_TRIPPED))時,每累計 _CHOICE_MERGE_PROBE_EVERY(10)個能跑快篩的壞法就拿下一個跑一次試探快篩;_kill_merge_breaker 收到試探結果是通過或有失敗就恢復(啟用、streak 歸零、reopen 加一、標準錯誤印「試探快篩跑乾淨了,恢復合併」),編不過與沒跑乾淨都不恢復、計數類只累計原因;跳開時 trips 加一。_kill_merge_singles 量基準時這次量到的第一支(含冷編譯)不拿來估、已量少於 2 支不判收手。_choice_merge_facts 的讀不出來帶拒收代碼「結果檔讀不出來(<代碼>)」,_kill_merge_screen 把快篩沒跑乾淨的原因記進 whys [出處:[[Projects/選擇點變異加速第三段_計劃]];2026-11-25 實驗專案完整跑法斷路器跳開後剩 137 個壞法要 13–14 小時、單點重跑第一支 27.7 秒讓合併沒開] [因:沒跑乾淨重現不出、屬偶發,跳開一次整次停用代價是剩下全部壞法;第一支含冷編譯不是單支代表耗時] [不選:調高斷路器門檻(只是延後);讓有失敗也歸零平常的計數(第一段設計審裁的口徑)] [test:t_choice_kill_merge_half_open]
  WHY:合併快篩帶事件初始化腳本、沒跑乾淨照事件排序、跑到測試後逾時另外數:_kill_merge_ready 算出 <scratch>/lumos-merge-events.init.gradle(scratch 是 _isolated_worktree 的上層暫存資料夾;現場沒有就不帶、Windows 路徑含 cmd.exe 特殊字元也不帶),_kill_merge_base 寫檔(寫不進去印一行、不帶)並把 --init-script 插在 --tests 段之後,帶腳本的合併基準沒產生結果檔(「找不到 JUnit 結果檔」,Gradle 拒收腳本的樣子)就不帶再跑一次(上限照剩下的總時限重算)、通過就照常合併並記 merge_init_off,其他不通過不重試;_choice_merge_events 讀頂格的 Gradle 事件行(類別 > 測試名 STARTED|PASSED|FAILED|SKIPPED),快篩沒跑乾淨時 _kill_merge_screen 把紅層放 merge_failed、掛住層加通過層放 merge_back,_kill_merge_failed_first 排成紅、未知、掛住、通過(輸出被截斷時不判掛住);_choice_merge_classify 判逾時時輸出有 STARTED 就回「逾時(跑到測試後掛住)」、不計原本的 streak,_kill_merge_breaker 另數 hang_streak,連續 _CHOICE_MERGE_HANG_BREAKER(15)次才跳開,通過或有失敗歸零;跳開與試探恢復時兩個連續計數都歸零(共用 _kill_merge_trip);_choice_merge_shape 在含 {method} 的那一段緊接殼層元字元(&、;、|、<、>)時判形狀不支援、不合併(切不出乾淨的一段) [出處:[[Projects/選擇點變異加速第四段_計劃]];2026-11-26 實驗專案重跑 142 個壞法,快篩逾時 11 個裡 10 個逐支後判殺掉、斷路器被逾時連 5 次跳開] [因:Gradle 逾時被收掉時沒有 JUnit 結果檔,只剩輸出;逾時多半是壞法讓測試掛住,但工具上限不夠時也會跑到測試才逾時,要保留煞車] [不選:讀部分結果檔(Gradle 結束才寫);跑到測試的逾時完全不計(沒有煞車);掛住的排最前(逐支遇到掛住就判跑不出結果並停)] [test:t_choice_kill_merge_events_order]
  PITFALL:Kotlin 反引號測試名含 `(` 時,事件行的身分照 `_choice_merge_fullname` 從第一個 `(` 截掉,對不到那支、落未知層,排序退回原順序(只影響順序、不改判定) [出處:[[Projects/選擇點變異加速第四段_計劃]] 代碼審 r1 邊界席] [根因:參數尾巴的截法跟 JUnit 結果檔那條路共用] [repro:_choice_merge_events("x.V > foo (bar) FAILED", ["foo (bar)"]) 回 failed 空]
  WHY:cmd_guard_kill 多兩個選用參數 prep(_KillPrep 或感染觀測的 _InfectPrep,形狀同 _KillMerge)與 prep_only:每一組(平台組或模組組)拿到隔離工作樹(新開的,或沿用同平台前一組的那一棵)、跑任何配方之前呼叫 prep.run(現場) 一次,回傳這組要跑的配方(先合批編譯換候選、拿掉候選用完的行,開了覆蓋再依覆蓋選,最後依抽查排序;只開合批編譯時配方照原順序;還原不乾淨回空清單);呼叫點獨立於合併快篩(--no-merge、LUMOS_SKIP_CHOICE_MERGE=1、合併道不足 2 支都照樣呼叫);prep_only(choice-kill --reach-only 與感染觀測都會帶)做完準備就換下一組、不跑任何配方;沒傳 prep 時行為不變 [出處:[[Projects/選擇點存活回指條款_計劃]] 範圍 2、7;設計審 r3 整合、架構對齊席] [因:覆蓋基準就是合併快篩本來要先量齊的單支基準,同一棵暖樹、同一份基準快取,壞法第一次不會冷編譯;guard-kill 仍是唯一建樹與跑測試的地方] [不選:choice-kill 自建一棵樹量基準再交進去(r2 版);準備物件掛在合併那條路上] [test:t_choice_cov_baseline_once]
  WHY:量齊單支基準抽成共用的 _kill_measure_singles(c, uniq, cmd_of, remaining, wrap=None, after=None, partial=None),合併快篩的 _kill_merge_singles 只剩一行呼叫、行為不變;準備物件用 wrap 加覆蓋初始化腳本、開跑前刪 AGP 固定位置的覆蓋資料檔、回當場收的標記,after 跑完當場複製覆蓋資料檔、數專案類別、掛覆蓋紅就不掛重跑一次;基準快取的鍵仍是不加覆蓋的指令,壞法階段直接用;partial(回真假的函式)給了而且回真時,兩道「估出來量不完」的收手判斷照樣量下一支,不給時行為不變(誰在什麼時候給見 [[Systems/規格閘]]) [出處:[[Projects/選擇點存活回指條款_計劃]]〈用詞〉量齊基準;設計審 r3 架構對齊席;[[Projects/選擇點寫回實跑問題修補_計劃]]〈範圍〉4] [因:實測平均重估收手、被截斷那支不進基準這套規則只寫一份] [不選:準備物件另寫一個量基準迴圈] [test:t_choice_cov_baseline_once] [test:t_choice_kill_merge_budget_reestimate]
  WHY:合併快篩對依覆蓋選過的壞法只帶子集:這個壞法的配方只剩合併道的一部分時(_kill_merge_subset),合併指令與 _choice_merge_classify 的名字都用那個子集,合併基準仍是整組那一條;配方蓋滿合併道時照原本傳進來的指令 [出處:[[Projects/選擇點存活回指條款_計劃]] 範圍 3、S23] [因:拿整組名字比會對不到結果檔裡的名字,白退回逐支] [test:t_choice_cov_subset_judge]
  PITFALL:覆蓋基準的 Gradle 呼叫照單支基準的規則等手上那支跑完,第一個中斷訊號要等一整支 Robolectric 測試才停 [出處:[[Projects/選擇點存活回指條款_計劃]] S7] [根因:_kill_measure_singles 預設不帶當場收的標記] [修法:wrap 回傳 _KillPrep 當 _kill_run 的 merge 標記,_KillPrep.on_signal 收帶標記的程序群組,after 看到 interrupted 丟 _KillHalt;choice-kill 的第一個訊號回呼同時叫合併快篩與準備物件的 on_signal] [test:t_choice_cov_interrupt]
  PITFALL:掛覆蓋紅的測試原本不進任何煞車、每支多跑一趟不掛的重跑,而且量基準的耗時預估只記不掛那趟,覆蓋設定讓測試跑不起來時會把總時限吃光 [出處:代碼審 code-選擇點存活回指條款第一段 r1 資源 s1、s2、邊界 b6] [根因:斷路器只數專案類別有紀錄數、紅的不算;_kill_measure_singles 只收 after 回傳那份的秒數] [修法:連續 3 支掛覆蓋紅不掛綠就斷路,一支掛覆蓋跑滿單支上限而不掛綠當場斷路(不掛也逾時不斷路);after 固定回 6 項,多「實際花的秒數」給預估用與「被剩下時限截斷」(代碼審 r2 改成固定形狀:不掛的重跑被截斷也不寫基準);不掛重跑那次帶當場收的標記、上限照剩下的總時限重算] [test:t_choice_cov_red_breaker]
  WHY:準備物件的 ① 合批編譯檢查(_KillCompile)在 guard-kill 那棵隔離樹、覆蓋基準之前做:先編一次沒套壞法的原樹當對照組(紅或逾時 → compile env,一個都不記無效;被第一個訊號中斷則照當場收的規則丟 _KillHalt);同一支檔的好幾個壞法一次寫入(_choice_compile_apply:old 要恰好一次、依位置排、重疊的留到下一批,記每個 new 佔的行範圍),編一次,依 Kotlin 錯誤所在的檔(兩種形狀,_choice_compile_errors)找嫌疑:錯誤所在檔的壞法都算(型別錯誤常報在別行),一批最多單獨確認 8 個、依跟錯誤行的距離排、最近的先(_choice_compile_suspects),單獨也紅才算無效,其餘照現在交給測試階段;換了候選的行再一批,最多 3 批;錯誤落在沒有壞法的檔、輸出被截斷而且中段的 e: 行沒留全、單獨編也綠都不記無效;寫入後修改時間沒錯開或 mstate 有還原沒錯開的檔是「這次沒驗」(_CHOICE_COMPILE_UNVERIFIED),不記無效也不記補償;帶 also、old 或 new 有問題(_kill_old_issue、_kill_new_issue,同 _kill_merge_apply)、真實路徑落在工作樹 .git 底下的壞法不進合批;編譯指令、覆蓋資料檔位置、分析指令共用取變體與換任務的 _choice_unit_variant、_choice_task_swap;合批幾批、預算、探針都在同一棵樹 [出處:[[Projects/選擇點存活回指條款_計劃]] 範圍 2 ①、〈用詞〉合批編譯檢查] [因:原樹就紅時把所有壞法判無效會變成放行;合批時錯誤可能是別的壞法連累的,不單獨確認會冤枉] [test:t_choice_compile_env_failopen]
  WHY:合批編譯檢查的寫檔沿用 _kill_wait_new_second 與 mstate 錯開,每次寫入都包在 try/finally 裡還原(git checkout,讀回比對內容等於原版;對不上就直接寫回原文再比一次,還不對丟 _KillPrepAbort、這組每條配方記 error 不跑);編譯呼叫帶當場收的標記(_KillPrep 當 _kill_run 的 merge),第一個訊號來就先還原再丟 _KillHalt;程式自己出錯也先還原、記 compile env、照現在交給測試階段;花的時間受編譯預算管(--max-seconds 的四分之一,含對照組、確認、換候選、探針),不夠就停在批與批之間記 budget [出處:[[Projects/選擇點存活回指條款_計劃]] 範圍 2 ①、中斷、〈用詞〉編譯預算] [因:之後的覆蓋基準與壞法都在同一棵樹跑,樹上留著壞法會讓基準與判定全錯;不設預算時合批對不回會逐個再編吃光總時限] [test:t_choice_compile_restore]
  PITFALL:choice-kill 的合批編譯檢查只認「錯誤落在壞法改的行範圍」時,Kotlin 型別錯誤報在呼叫端或函式簽章那行(實驗專案 FakeServer.kt:184 的壞法錯誤在 186 行、:215 的在 200 行),整批對不回、0 個無效,到測試階段才記壞法編不過 [出處:2026-11-27 實驗專案用第二段版本實跑 40 個壞法] [根因:Kotlin 型別錯誤常報在呼叫端或簽章行,不在改的那一行] [修法:錯誤所在檔有壞法就把那支檔的壞法都列成嫌疑、逐個單獨確認(受編譯預算管;一批最多單獨確認 8 個、依跟錯誤行的距離排、最近的先,其餘照現在交給測試階段),錯誤落在沒有壞法的檔才算對不回] [test:t_choice_compile_suspect_same_file]
  WHY:guard-kill 寫檔與還原的兩步各只有一份:路徑圍欄 _kill_target(逃逸工作樹、落在 .git 底下含 .GIT 變體都擋)與還原 _kill_revert(等新一秒、git checkout、讀回修改時間),逐支流程、合併快篩、合批編譯、感染觀測與 AI 想的換法共用;換候選只清這一組(平台加模組)的列 [出處:議題 選擇點存活回指第一段末輪小問題第二段先修 第 13、14 條,第三段開工] [因:三處各寫一份時合批編譯那份多擋 .git、另兩處沒擋;換候選清掉前面別組已跑的列,那一行永遠湊不齊、落成缺結果] [test:t_kill_target_git_shared] [test:t_kill_revert_shared] [test:t_choice_compile_swap_keeps_other_plat]
  WHY:_kill_target 擋 .git 的那一道一般的 guard kill(合約配方、人裁臨時配方)也吃:配方的 file 落在工作樹的 .git 底下(含 .GIT 變體)記 error「file 落在工作樹的 .git 底下」、不寫檔;還原後讀回修改時間抽成 _kill_mtime_settle,_kill_revert 的後半與合批編譯直接寫回原文那條路共用 [出處:代碼審 code-選擇點存活回指第三段 r1 通才圖譜鏡頭、架構對齊 #1] [因:寫進版控資料會讓隔離工作樹壞掉;兩份讀回寫法會分岔] [test:t_kill_target_git_shared] [test:t_kill_mtime_settle_shared]
  WHY:choice-kill --only 改成可給多次(同 choice-layer --redo 的 append 加 _choice_loc_parse),收成 (檔, 行) 集合;每行不受守的測試沒變不重跑限制、先全驗(壞的全部列出再 rc 2、一個壞法都不跑)、已放行的行只印那一行、壞法數超過 --max-mutants 照截但 stderr 印截掉幾個(截在 _choice_kill_add_todo;截掉幾個的提示由 _choice_kill_trunc_warn 印,平行主程序也直接呼叫它) [出處:[[Projects/選擇點存活處置提速_計劃]] 做法 2;實驗專案批 4b 補 66 筆測試人手驗紅約 70 分鐘] [因:補測試的代理補完一批就一次驗、殺掉直接記帳,不必人手套壞法也不必最後整批重跑] [不選:逗號串成一個參數(跟 --redo 兩種寫法);驗到壞行就停(漏報後面的壞行要來回多次)] [test:t_choice_kill_only_multi]
  WHY:合併基準有失敗時移出紅的測試、剩下的再跑合併基準:_kill_merge_base 在結果是「有失敗」、紅案例全都對得到合併道(_choice_merge_classify 的 stray 出參為空;failed 與 stray 兩份出參由 _choice_merge_fail_lists 填)、移掉後還剩 2 支以上時移出並重跑(最多 _CHOICE_MERGE_ISOLATE_ROUNDS 次;上限取第一次的上限與剩下總時限的小者;帶不帶事件腳本照第一次最後用的;每次之前 hk.between),通過就回傳移出後的合併道與通過那次的指令與耗時、記 mg.isolated、印一行到標準錯誤;不帶腳本的 init_off 改在出口統一判;快篩通過時 _kill_merge_emit 把「單支綠卻不在合併道」的配方回傳、_kill_merge_iter 接著交逐支流程補跑,有補跑列的壞法不進 mg.survived(judged single) [出處:[[Projects/選擇點變異加速第五段_計劃]];2026-11-28 使用者裁;實驗專案批 4b 83 個壞法整組退回逐支] [因:一起跑才紅的多半是順序相依的受害者,只拖慢它們自己,不該讓整組失去合併] [不選:整組逐支(原做法);找干擾源(要跑多種順序,比逐支慢);讀 mg.isolated 名單判誰要補跑(只留前 20 支,名單長時會漏補跑、把沒跑的記成存活)] [test:t_choice_kill_merge_isolate_failing] [test:t_choice_kill_merge_isolate_solo]
  WHY:逐測試覆蓋續跑快取資料夾改用程式內容指紋命名(_choice_cov_key:ls-tree 的模式、編號、路徑(列樹與解析走跟 _e2e_fingerprint 共用的 _ls_tree_items,時限 120 秒),扣掉 _choice_cov_key_excluded 的 docs/、governance/ 與 repo 根 .lumos/ 非 config.json 的檔,格式與雜湊走 _tree_items_hash,同 _e2e_fingerprint),清舊資料夾搬進 _choice_cov_dir(只在開覆蓋時);快取檔超過 _CHOICE_COV_TTL_SECS(24 小時)不沿用(_choice_cov_fresh);全部命中時分析上限加一次完整編譯(_choice_cov_analyze_cap);run 那筆多 cov_cached [出處:[[Projects/選擇點覆蓋快取看內容_計劃]];實測 2026-11-29 實驗專案批 4b cov_secs 2259、只提交卷證就整份重量] [因:資料夾綁提交編號,只改卷證或筆記也讓 752 個快取檔作廢重量 38 分鐘;命中會連乾淨樹上是綠的基準一起沿用,所以要期限] [不選:沿用 _choice_tree_oids(不給模式、不給符號連結與子模組編號,一個符號連結就讓指紋算不出);直接重用簿記清單當排除(意思是不讓代碼審留痕失效,跟覆蓋不變不等價)] [test:t_choice_cov_dir_content_key]
  WHY:choice-kill 合併快篩的時限門改用「(缺基準的支數 × 單價 + 已有基準那幾支的實測耗時總和)× 1.5」估(_kill_merge_need,時限門與量基準收手的提示共用;提示的支數是缺的支數、缺 0 支只說合併基準約需幾秒),原本照全部支數 × 單價估;choice-kill 經 cmd_guard_kill 跑時不印配方層的「有配方 SURVIVED」「全部弱證據」兩句橫幅、回傳碼照舊 [出處:[[Projects/實驗回饋小修第一批_計劃]]] [因:分帳本實驗覆蓋快取 376 支全命中仍照 5640 秒估、退回逐支跑(實際合併基準 58 秒);choice-kill 判的是整個壞法有沒有被任一支測試殺掉,配方層橫幅在那邊是誤導(存活 0 卻印 SURVIVED)] [不選:全部已有基準時 need 降成 0 或固定 1 支(設計審 r1:合併基準成本隨支數成長,剩餘時限會被注定逾時的合併基準吃光)] [test:t_choice_kill_merge_need_counts_uncached] [test:t_choice_kill_merge_need_message_missing] [test:t_choice_kill_no_recipe_survived_banner]
  WHY:感染觀測在 choice-kill 判完全部壞法之後另開一棵隔離樹,帶 _InfectPrep 再叫一次 cmd_guard_kill(prep_only、source 是 choice-kill 不寫殺傷力帳、標準輸出收起來),只對存活的運算子類壞法(ROR、AOR、LCR、UOI、NUL;錨點是運算子,UOI 另收運算元起始)觀測守的測試有沒有求值到、原版與壞版有沒有算出不同的值,照原版的值往下走、不判殺掉不改擋不擋;每個判成存活的行記一筆 infect 事件(infected、same、unreached、unobserved 附原因),run 記 infect 與 infect_secs,--no-infect 或 LUMOS_SKIP_CHOICE_INFECT=1 只關那一次 [出處:[[Projects/選擇點存活分得開的輸入_計劃]] 範圍 2] [因:第 3 層「測試沒驗到」分不出缺分得開的輸入還是斷言太鬆,感染與傳播分開看判得出來,AI 讀碼判沒有準確度證據] [不選:配方迴圈中間觀測(存活還沒判完,設計審 r1);AI 讀測試原始碼判;Reneri 式完整傳播分析(要記執行軌跡)] [test:t_choice_infect_guard_call]
  WHY:合批編譯檢查的寫檔、編譯、還原、依錯誤行列嫌疑抽成共用的 _KillCompileCore,壞法(_KillCompile:編不過換同一行下一個候選、受編譯預算管)與觀測式(_InfectCompile:兩階段後單獨也紅的拿掉、記 unobserved,上限取觀測時窗餘額、不計入編譯預算)各給處置;apply_compile 的 keep=True 編綠就留在樹上,跑完全部合併呼叫才由 release() 一起還原;_kill_merge_ready 裡跟合併快篩無關的前置檢查(測試名、讀結果檔的模組、結果資料夾、指令長度)抽成 _kill_merge_pre,觀測照用 [出處:[[Projects/選擇點存活分得開的輸入_計劃]]〈用詞〉寫檔、編譯與還原、可觀測的存活 ⑦] [因:不另寫一套寫檔與還原,兩邊同一個路徑圍欄與修改時間錯開] [test:t_choice_infect_compile_drop]
  WHY:觀測時窗不為觀測預留總時限:取 min(--max-seconds 剩下的秒數, 600),不到 60 秒不觀測、每次編譯與合併呼叫前餘額不到 60 秒也不開跑,被時窗上限砍掉的呼叫記時間不夠(不記編不過或跑不乾淨);依觀測測試集合分批、一批一次合併呼叫、最多 6 次,讀觀測檔只算這一批的編號(一個存活的結果只來自它自己的守衛測試) [出處:[[Projects/選擇點存活分得開的輸入_計劃]]〈用詞〉觀測時窗、歸因] [因:預留會讓判殺掉少跑壞法;時間與環境類的 unobserved 不算進 RETIRE-IF] [不選:為觀測預留時間] [test:t_choice_infect_window]
  WHY:合併跑測試前清不掉舊的結果資料夾就不開那次合併呼叫:清理函式刪完再看還在不在、回報清乾淨了沒,合併基準整組改逐支,合併快篩在套壞法之前清、退回逐支並交斷路器計一次,感染觀測記觀測不到(原因歸「時間與環境」),三處同一句原因 [出處:[[Issues/選擇點檢查讀到清不掉的舊測試結果]]] [因:指令回 0 卻沒寫結果檔時,留下的全綠舊結果會被判成這次通過] [不選:每次寫到新的資料夾(要靠初始化腳本改 Gradle 的輸出位置,腳本會被拒收,還得留退路);跑前後比檔案時間(時間精度粗時會誤判)] [代價:每次多一次路徑查詢] [test:t_choice_stale_baseline] [test:t_choice_stale_screen] [test:t_choice_stale_infect]
  WHY:「跑不出結果」的原因只在判定依據是「變紅但對不到測試」、而且同一平台組的快篩正是清不掉時,才以「舊的結果資料夾清不掉」開頭 [出處:[[Issues/選擇點檢查讀到清不掉的舊測試結果]]] [因:鎖著時 Gradle 自己失敗就是這個樣子;編不過、逾時、配方對不上另有原因,印成清不掉會帶錯方向] [不選:快篩清不掉就一律帶這個原因] [test:t_choice_stale_reason_on_screen]
  WHY:感染觀測幾支函式照複雜度上限拆成有名字的小步驟、行為不變:_InfectPrep 的 _apply 拆出 _compile_why(一次編譯的結果對應原因)與 _solo(依錯誤行列嫌疑、逐個單獨確認),_batches 拆出 _batch_gate(unsure、呼叫次數、時窗三道)與 _present(重讀觀測字樣),_call 拆出 _call_gate(開跑前的上限、清結果資料夾、截空觀測檔);_ChoiceKillRun._infect_run 拆出 _infect_eligible、_infect_req、_infect_guard;choice-kill 收尾的觀測呼叫點拆成 _choice_kill_infect;gov 計數拆出 _gov_choice_count_killed [出處:[[Projects/選擇點存活分得開的輸入_計劃]] 實作後 lint-new 的 C901] [因:新增告警閘不放行新的複雜度超標,用拆函式而不是放行] [test:t_choice_infect_compile_drop]
  PITFALL:套觀測式那一次因時窗餘額不到 60 秒沒跑時,存活原本被記成「平台組沒進準備」 [出處:代碼審 code-選擇點存活分得開的輸入 r1 資源 R1、通才 G2] [根因:apply_compile 沒跑回 (None, {}, …),_apply 先看空的 ranges 就回傳、沒回報,落到 _infect_run 結尾的補記] [修法:每次 apply_compile 回來先判 None、還沒定案的記時間不夠] [test:t_choice_infect_apply_out_of_time]
  PITFALL:感染觀測與合批編譯讀寫目標檔時若保留原換行(newline=""),CRLF 檔上以 \n 相接的多行身分 old 會對不上、被記成跟其他觀測重疊;單獨 \r(舊 Mac 換行)的檔照文字模式讀會被轉成 \n、而身分 old 仍帶 \r,屬已知不支援、記套不上 [出處:代碼審 code-選擇點存活分得開的輸入 r1 邊界 B1(誤判)、r2 正確性 C1 與邊界 B1、B2、r3 測試合約 T1 T5] [根因:_kt_sit_read_many 只把 \r\n 正規化成 \n 再算身分,目標檔要用同樣的文字模式讀才對得上] [修法:_KillCompileCore 讀寫、還原與 _choice_file_text 照 _kill_merge_apply 用文字模式] [防回歸:無 已作廢;換行改由本篇「套壞法寫回檔案時保留原檔的換行」那條 WHY 管,t_choice_infect_crlf_apply 移到那條] [status:superseded] [被取代:[[Projects/CSharp選擇點回指_計劃]]]
  WHY:_situation_rule_signals 多一個選用參數 debounce(秒,預設 0 行為不變):給了時跟上一個記下的訊號同號、在 debounce 秒內(monotonic)到的不記進 st.got、不叫回呼;choice-kill 平行的主程序給 2.0 [出處:[[Projects/選擇點變異平行_計劃]] 範圍 5;GNU coreutils timeout.c] [因:timeout 到期先送被監看的程序再送整個群組,主程序幾毫秒內收到兩個同號 SIGTERM,不該當成使用者再按一次而強制離開] [不選:主程序一律忽略第二個訊號(使用者真的再按一次時要能強制離開)] [代價:2 秒內真的連按兩次同一個訊號只算一次] [test:t_choice_kill_parallel_interrupt]
  WHY:[2026-12-05 [[Projects/選擇點變異回報修補_計劃]]]壞法那一次逾時的結果列多帶 timeout_s(實際用的逾時上限,一般是 max(基準秒數×5, LUMOS_KILL_TIMEOUT_FLOOR),無條件進位的整數秒,下限帶小數如 4.2 也進位成 5)、detail 以「逾時:壞版測試跑超過時限 N 秒」開頭;這一欄進三處白名單(on_row 交的列、result_out 的列、殺傷力帳本那筆,共用 _kill_timeout_field,沒逾時不帶);是不是 Gradle 不進這層的列(只有 choice-kill 的提示用得到,由它自己判)。還沒標成合約行的不變式:逾時仍是弱證據——verdict 照舊 timed_out_weak、choice-kill 記 no_result 不算殺掉、rc 2,訊息與 reason 字樣怎麼改都不動 verdict 與 rc [出處:2026-12-03 新 Android 小專案實驗 T14;設計審 design-選擇點變異回報修補 r1 架構對齊席] [因:原本只記 timed_out_weak,看不出是逾時、上限幾秒] [不選:把 gradle 欄放進共用層(只有一個讀者);逾時算殺掉(PIT、Stryker 算偵測到,但整條命令逾時可能是環境,選擇點變異加速第四段計劃也否決過)] [test:t_guard_kill_timeout_detail_secs]
  PITFALL:程式裡把選項名寫成帶引號的 diff 字樣(例如選項表的鍵)會被「取差異內容要帶防護旗標」的掃描測試當成 git 差異呼叫 [出處:2026-12-05 PR 260 CI 第 15–16 份紅;同型 2026-12-04 PR 253] [根因:掃描只看該行與後 3 行有沒有帶引號的 diff 字樣] [修法:選項鍵改名 diff_range] [防回歸:無 已作廢] [status:superseded] [被取代:[[Issues/防護掃描把字典鍵diff當成git取差異呼叫]]]
  WHY:共用的隔離工作樹在建樹途中被打斷時照樣收一次,只解除自己那一筆登記、不下整批清理(怎麼認自己的見 [[Systems/暫存工作樹收尾]];新增告警閘的整專案命令也用這個工作樹,靠原本就有的目錄前綴與清掃對象參數分開自己的殘骸) [出處:Projects/CSharp檢查閘真的擋_計劃] [因:git 建樹到一半被砍會留下登記但不完整的工作樹,下一次同名建樹會失敗] [test:t_cs_gate_project_interrupt_cleanup]
  WHY:scripts/lumos 每一處 git diff 都帶 --no-ext-diff(完整一個參數、直接寫在同一份清單或呼叫的位置參數、排在 diff 之後、在 -- 與 --end-of-options 之前、後面沒有 --ext-diff),只取檔名/統計的也不例外;掃描測試用語法樹找 diff,只排除字典鍵、下標、get/pop/setdefault 參數、比較式(含 in 右邊的清單),範圍取最內層那份清單或那次呼叫的位置參數 [出處:[[Issues/防護掃描把字典鍵diff當成git取差異呼叫]] 2026-12-05 三輪審查] [因:只取檔名的豁免靠列舉會輸出完整差異的旗標,實測 --stat -p、--unified=3、--binary、-pw 都會跑外部驅動器,連兩輪被繞;旗標對只取檔名的呼叫沒有副作用] [不選:補完整的危險旗標清單(同類第二次被打穿)] [代價:39 處呼叫多一個參數] [test:t_lumos_content_diffs_all_disable_external_drivers]
  WHY:C# 專屬的跑法(關常駐編譯、打開結果檔與設記憶體上限的六個環境變數、暖身、壞法逾時改算、期限、讀結果檔歸因、開跑前檢查)只在「選擇點的兩個呼叫端明確打開」而且「專案宣告了 C# 平台」時生效,由 choice_run 參數傳進執行核心;一般的破壞測試指令與 Kotlin 平台除了兩處共用改動與關 Gradle 檔案監看(2026-12-13 起,見本篇摘要關監看那條 WHY)之外不變;另有一項不分呼叫端:凡字面叫到 dotnet 的命令都設 MSBUILDDISABLENODEREUSE=1、UseSharedCompilation=false 並給專屬暫存目錄(見本篇摘要那條 WHY)(合約測試閘 2026-12-07 起不在此列:它帶其中五個環境變數(不帶記憶體上限 DOTNET_GCHeapHardLimit:那是替跑壞法設的,合約測試跑正常程式,帶了只多一種假紅)、讀結果檔,見 [[Systems/bound-tests-gate]]〈C# 讀結果檔〉;它依 profile 名判 C#、含舊式預設,跟這行否決的「依平台名一律套用」不同——合約測試閘本來就以 profile 名查跑過證據、舊式預設的專案早就照 C# 判,這次只換證據來源、不擴大套用的專案;破壞測試指令原本沒有任何依 profile 分的行為,依 profile 名套用才會改到不相干的專案):寫檔保留換行(下面那條 WHY)、讀不了 UTF-8 的 .cs 目標記 drifted 不丟例外(查語言表 strict_utf8,下面那條 PITFALL) [出處:[[Projects/CSharp選擇點回指_計劃]] 範圍 3 與設計審第三輪] [因:這幾段程式是一般破壞測試指令也共用的,而且沒宣告測試平台的專案預設就被當成 C# 平台,寫成「對 C# 平台」會改到不相干的專案] [不選:依平台名一律套用] [test:t_cs_choice_run_env]
  WHY:選擇點那批的 _ChoiceCsRun.run 改走共用的 _cs_trx_run、_choice_run_row 的取列改走 _cs_lang_row、TreatNoTestsAsError 的偵測改用 _cs_treat_no_tests_on(值是 true 才講,=false 不再提醒);合約測試閘是 _choice_trx_read、_choice_cs_bound_hit、_choice_cs_no_result 與共用的 _cs_trx_run 的第二個使用者(讀法、比對與跑一次都共用,差異只在參數) [出處:[[Projects/CSharp綁定測試讀結果檔_計劃]] 範圍 1 與〈落地順序〉] [因:兩邊各寫一份跑法會各自漂;原本用子字串偵測,=false 也提醒是誤報] [不選:合約測試閘自己另寫一份建夾與讀檔] [test:t_bound_tests_cs_result_dir_per_run] [test:t_bound_tests_cs_treat_no_tests_hint] [test:t_cs_choice_run_env]
  WHY:選擇點的 C# 跑法判「哪支測試紅了」讀測試平台自己產生的結構化結果檔(trx),用環境變數打開、不為了讀結果改寫使用者的指令(沿用上一次建置時工具加的旗標另有一條 WHY);判的順序是逾時、編不過、沒有結果、歸因;只綁方法名而基準那次同名方法跑到兩個以上類別時算弱證據 [出處:[[Projects/CSharp選擇點回指_計劃]] 範圍 3 與設計審第三輪] [因:讀主控台文字連三輪被語系、安靜輸出、自訂顯示名稱、巢狀類別各打穿一次] [不選:掃主控台結果行、強制英文輸出] [test:t_cs_choice_attribution]
  WHY:選擇點的 C# 跑法另帶 GC 堆積上限 `DOTNET_GCHeapHardLimit=100000000`(十六進位 4GB);使用者環境已經設了這個變數、它的 Percent 或 COMPlus_ 舊前綴的寫法(共四個名字,代碼審 r3 m1)任一個有值就不蓋(值是空白不算:.NET 當成沒設,code-CSharp型錄與業務選擇點 r1 c1),其餘幾個變數照舊以工具帶的為準(_CHOICE_RUN_ENV_USER_FIRST) [出處:代碼審 code-CSharp選擇點回指b r2 資源席;.NET 官方 GC 設定文件 https://learn.microsoft.com/dotnet/core/runtime-config/garbage-collector] [因:刪陳述類壞法可以讓測試一路吃記憶體(實測每秒約 1.7GB)直到逾時,同類工具 Stryker.NET 只靠逾時;使用者為大型方案自己調大的上限蓋掉會讓本來編得過的建置被砍] [不選:設低上限(會讓編譯失敗被誤判成壞法編不過)、新增設定鍵] [test:t_cs_choice_fix5_gc_heap_limit]
  PITFALL:結果檔裡全是被跳過的測試(例如連線字串沒設定時的 SkippableFact)會被當成「有結果、沒有紅」而判存活 [出處:2026-12-06 實作階段對真實專案的盤點,190 支測試有 163 支是可跳過的] [根因:被跳過的結果也是一筆結果列,而且結果檔的計數欄把它寫成 0,不能信] [修法:被跳過的不算有結果,筆數自己數結果列;全部被跳過記跑不出結果並在原因列出筆數] [test:t_cs_choice_trx_corpus]
  WHY:套壞法寫回檔案時保留原檔的換行(整檔 CRLF 的檔寫回仍是 CRLF),這是共用寫檔的改動,對一般的破壞測試指令也生效 [出處:[[Projects/CSharp選擇點回指_計劃]] 範圍 5] [因:Windows 上寫的 C# 檔多半是 CRLF,寫回變 LF 會讓整支檔在差異裡每行都變、也讓編譯警告與行號對照失準] [不選:只在 C# 路徑保留、加開關讓一般破壞測試指令照舊寫 LF(換行保留跟語言無關,哪個語言的 CRLF 檔寫回變 LF 都一樣是錯)] [test:t_cs_choice_newlines,t_cs_choice_r1fix_crlf_shared_write,t_choice_infect_crlf_apply]
  PITFALL:選擇點的 C# 跑法一個配方要跑暖身、基準、壞法三次 dotnet,停止檢查原本只在配方之間,按一次中斷後要等三次各自的上限才停 [出處:代碼審 code-CSharp選擇點回指 r1 資源席] [根因:暖身與基準在 _ChoiceCsRun.baseline 裡連著跑、基準之後直接套壞法,中間沒有問 should_stop] [修法:_choice_cs_stop_check 在暖身與基準之間、基準之後套壞法之前各問一次,回真就丟 _KillHalt 走既有停在配方之間的路;第二個訊號照舊由 choice-kill 的處理器強制結束] [test:t_cs_choice_r1fix_stop_between_runs]
  PITFALL:不是 UTF-8 的 C# 原始檔(Big5、UTF-16)在套壞法時讀檔會丟例外讓整批中斷 [出處:[[Projects/CSharp選擇點回指_計劃]] 條款 S16 與 2026-12-06 實作回歸] [根因:C# 編譯器吃得下這些編碼,掃描之後才被換掉編碼的檔會走到讀檔] [修法:只對語言表標嚴格 UTF-8 的語言(C#、Swift)接住、記成對不上並說明編碼不是 UTF-8;其他語言的檔照舊往外丟] [test:t_cs_choice_scan_scope]
  PITFALL:開跑前檢查用列舉符號當選項名的邊界時,選項後面緊接右括號、分號、直線、&& 就放行(例 (dotnet test --no-build)、--blame-crash; true) [出處:2026-12-06 實作後第二次獨立找錯] [根因:邊界只列了空白、引號、等號、冒號] [修法:前後一個字不是英文字母、數字、底線、連字號就算邊界,前面是 ~ 例外;掛住傾印的值只要有一個不是 none 就擋] [test:t_cs_choice_fix2_cmd_boundaries]
  PITFALL:綁定的測試被跳過、同一次有別支測試通過時,選擇點的 C# 跑法判成存活,實際是那支測試根本沒執行 [出處:2026-12-06 實作後第二次獨立找錯,真 .NET 9 專案重現] [根因:只在整次全部被跳過時才算沒有結果] [修法:看綁定的那一支有沒有一筆非跳過的結果;沒有時,離開碼不是 0 且有別支失敗照舊是弱證據,其餘記跑不出結果] [test:t_cs_choice_fix2_bound_skipped]
  PITFALL:綁定名對到兩個以上類別的同名測試時,一個被跳過、另一個通過,選擇點的 C# 跑法判成存活 [出處:2026-12-06 另一個會談的最小 .NET 專案重現] [根因:看綁定那支有沒有被執行時,只要對到的任一筆跑過就算,同名的另一個類別替被跳過的那支頂了] [修法:對到兩個以上類別時要全部執行過才算;有一筆被跳過記跑不出結果並建議改綁 類別.方法] [test:t_cs_choice_fix3_same_name_skipped]
  WHY:人裁(situation-rule)殺傷力沒過時,判定字樣經對照表不露內部字(error 寫跑不出結果、abort 寫基準不綠),下一步建議依判定分開講,原因句取逐列結果的 cs_why(殺傷力的 result_out 為此多帶 cs_why 與 compile_error) [出處:[[Projects/CSharp選擇點回指_計劃]] 實作階段補充 (j)] [因:原本一律講補強測試或帶 {method},跟被跳過、同名、編不過、等價對不上,照做會補錯地方] [test:t_cs_choice_fix4_wording]
  PITFALL:外部語法樹工具對一支檔的輸出隨行數平方成長(長鏈式運算式、沒收尾的原始字串),兩萬行可吃到約 8GB [出處:2026-12-06 獨立找錯順帶挖到,主線就有] [根因:它把整支檔的全部命中先組在記憶體才寫出,每個命中帶一份節點原文] [修法:等它時監看子程序記憶體,超過約 1GB 收掉、那支檔照沒檢查到回報] [test:t_choice_scan_mem_cap]
  WHY:C# 平台在合併快篩因「指令形狀不支援」被略過時(只有這一種原因),印出那行補一句:C# 平台是「合併快篩只認 Gradle 單元測試任務,C# 一律逐支跑,改 run_cmd 也不會合併」,指令裡有 Gradle 任務的是講合併只認哪一種寫法、其他寫法照逐支跑而且判定不受影響的那一句([[Projects/模組種類看旁證與任務不收篩選要講_計劃]]〈合併那一行〉),兩者都不是就不補;原因字串照固定清單記帳,補充只接在印出那行 [出處:C# 實驗 findings 第 21 項,2026-12-11] [因:實驗的 AI 看到「指令形狀不支援」以為改 run_cmd 就能合併,白試好幾輪] [test:t_csharp_lab_fixes2_merge_msg] [test:t_kill_merge_gradle_note]
  WHY:基準不綠而輸出裡有 Gradle 回報「任務不收 --tests」那相鄰兩行時,說明欄與失敗摘錄都帶一句翻譯(哪個任務、該改成哪一種),逐支跑與合併之後交列兩處共用一支小函式 [出處:[[Projects/模組種類看旁證與任務不收篩選要講_計劃]]〈事後翻譯〉] [因:事前認不出是 Android 的模組把測試指令寫成 模組:test 帶 --tests,Gradle 的原句不講該改成什麼;選擇點那條路只看得到失敗摘錄,只放說明欄它看不到] [不選:事前印「判不出」(純 JVM 模組每次都多一行對不上事實的提醒);對整份輸出跑跨行正則(輸出上限內的病態輸入會是二次方);對不是 test 的任務也建議變體單元測試任務(對裝置測試是錯的)] [代價:原本合約測試閘與規格閘那兩條路不翻譯,2026-12-19 起兩條路都經 _kill_fail_why 帶這一句,見 [[Issues/合約測試閘與規格閘不翻譯Gradle任務不收篩選]]] [test:t_kill_gradle_tests_hint]
  WHY:殺傷力驗證的每一次測試程序(逐支、選擇點、合併快篩、合批編譯、覆蓋分析、感染觀測)都在 JAVA_OPTS 與 GRADLE_OPTS 後面接 -Dorg.gradle.vfs.watch=false 關 Gradle 檔案監看,不分平台;測試指令自己寫了蓋得過它的東西(整詞 --watch-fs、值不是 false 的監看屬性、同時寫到兩個環境變數)時整組配方記 error、不判存活 [出處:[[Projects/殺傷力驗證Gradle沿用舊編譯_計劃]]] [因:監看開著時純 Kotlin 模組的壞法被判存活,關掉就判殺掉(2026-12-22 重現:機器忙著進出大量檔案時,改完檔立刻跑,Gradle 會說編譯不用重做、跑到舊程式,關監看就不會;數字見 [[Verification/Gradle檔案監看漏判根因重現_2026-12-22]]);這個屬性只有 Gradle 讀,其他工具不受影響,所以跟 C# 跑法那條否決的依平台名套用不同,不必判平台] [不選:讀 Gradle 輸出判編譯已是最新——輸出格式隨版本變、設計審第一輪拿掉;在測試指令裡插 --no-watch-fs——要拆包裝腳本與多段指令] [test:t_kill_run_disables_gradle_watch] [test:t_kill_nowatch_only_kill_sites] [test:t_kill_nowatch_problem_is_error]
  WHY:命令字面叫到 dotnet 時,_kill_run、_lint_run_and_parse 與 dotnet-sarif 自己開的建置都給子程序自己的 TMPDIR/TMP/TEMP、跑完整個刪,並設 MSBUILDDISABLENODEREUSE=1 與 UseSharedCompilation=false(使用者已設照他的) [出處:[[Issues/CSharp實跑查到的三個小毛病]];2026-12-15 .NET 9 實跑] [因:dotnet 在 Linux/macOS 取 TMPDIR 當暫存目錄,dotnet test 每跑一次在系統暫存區留 GUID 空目錄與 MSBuildTemp、NuGetScratch 沒人收;換了暫存目錄卻不關常駐程序,每次多掛一個帶著被刪目錄的編譯伺服器] [不選:所有命令一律換 TMPDIR(Gradle、Xcode 的常駐程序可能靠它找彼此)、事後掃系統暫存區刪空目錄(分不出是誰的)] [test:t_dotnet_child_tmpdir_cleaned]
  PITFALL:叫 dotnet 的子程序專屬暫存目錄只在正常結束時刪過測試,逾時、開不了程序、被中斷與工作樹模式收到 SIGTERM 的路沒人守 [出處:代碼審 code-CSharp問題單輸出批 r1] [根因:原測試只走正常路徑;工作樹模式的 SIGTERM 處理器 os._exit 不跑 finally,暫存目錄要登記在登記表 borrowed_dirs 格才刪得到] [test:t_dotnet_child_tmpdir_cleaned_on_abort]
  WHY:外層 _kill_run 也把 lumos 的 dotnet-sarif 轉接命令當成叫 dotnet、給專屬暫存目錄整棵刪 [出處:代碼審 code-CSharp問題單輸出批 r2] [因:外層逾時或中斷對整個群組 SIGKILL,dotnet-sarif 自己的 finally 不跑、它開的暫存目錄留在系統暫存區;外層給的 TMPDIR 讓它再開的落在那棵底下一起刪] [不選:讓 dotnet-sarif 自己接訊號清理(SIGKILL 接不到)] [test:t_dotnet_child_tmpdir_sarif_outer_timeout]
  WHY:殺傷力驗證(筆記登記的配方,2026-12-16 起臨時配方也是)的分組鍵是「平台加模組資料夾」兩格,配方綁的測試落在表內模組就用那個模組的平台資料量基準與跑壞法;結果列與殺傷力帳本的平台欄照舊是原平台名,模組那一組的列另帶 module 欄,沒有表的專案一欄都不多 [出處:[[Projects/多模組依模組選測試指令_計劃]]〈一般殺傷力驗證〉] [因:平台指令跑不到別模組的測試,量基準就不綠;模組平台資料沒有名字,所以帳上用原平台名加一欄模組來記] [不選:替模組造一個有名字的平台;設組數上限或替它開建置快取(五個模組的實驗專案量到每組多半分鐘到一分鐘,依序跑不疊加資源,見 [[Verification/Android多模組實驗專案實跑基線]])] [代價:每多一組多一次那個模組的編譯與基準(同一個平台的各組共用一棵隔離工作樹,2026-12-16 起),依序跑、只會跑得久] [test:t_guard_kill_module_cmd]
  WHY:配方綁的測試同名落在多個模組(都在表內而且指令不同,或一半表內一半表外)時那條配方不跑、記一列錯誤並列出模組資料夾,同批其他配方照跑 [出處:[[Projects/多模組依模組選測試指令_計劃]]〈一般殺傷力驗證〉] [因:殺傷力驗證要一支明確的測試,替它挑一支跑,挑錯就是拿不相干的測試替合約背書] [不選:替使用者挑一支跑(例如排序在前的那一支)] [代價:上線前留下的同名測試「殺掉」列在程式碼沒再改動的期間仍會替那條配方背書] [test:t_guard_kill_module_cmd]
  WHY:結果列與殺傷力帳本的 module 欄只認分組結果:配方自己帶的 module 欄在蓋章時先拿掉,模組那一組才由工具填上 [出處:[[Projects/多模組依模組選測試指令_計劃]] 實作] [因:配方是使用者手寫在筆記裡的資料,結果列是從配方展開的;不拿掉的話手寫一個 module 欄就能讓帳本列看起來像用過某個模組的指令] [不選:信任配方帶的欄位] [test:t_guard_kill_module_cmd]
  WHY:選擇點流程、人裁與感染觀測借這支函式跑臨時配方時,跟筆記登記的配方一樣依模組分組、一樣看表的錯;配方自帶的 module 欄進來就丟掉,交回呼叫端的列與逐列回呼帶引擎分到的模組 [出處:[[Projects/選擇點與人裁依模組換指令_計劃]]〈組鍵〉;取代 [[Projects/多模組依模組選測試指令_計劃]] 當時「臨時配方不分」的暫時做法] [因:不分的話,有表的專案同一支表內模組的測試在合約測試閘與一般殺傷力驗證綠、在選擇點與人裁找不到;選擇點與人裁的事前檢查已改成看同一組的指令,不會事前看一條、實際跑另一條] [不選:信任呼叫端配方帶的 module 欄(兩邊各算一次分組,由選擇點逐列核對保底)] [代價:選擇點端與引擎各掃一次測試檔索引] [test:t_guard_kill_module_cmd] [test:t_choice_kill_module_cmd]
  WHY:殺傷力驗證因模組指令表拒跑的三種錯誤說明(表有錯、同名都在表內、一半表內一半表外)都以固定標記「模組指令表:」開頭,同名那句的模組項數最多列五項 [出處:governance/review-reports/code-多模組依模組選測試指令/r1-intake.md 的 a4、r1] [因:跟合約測試閘、規格閘認同一個標記,讀結果的一個開頭就認得出這一列為什麼沒跑;同名測試遍佈幾百個模組時一列錯誤不會長到幾萬字] [test:t_guard_kill_module_cmd]
  WHY:同一次殺傷力驗證裡,同一個平台、同一個起點提交的各組依序共用一棵隔離工作樹(_KillTrees),沿用前用既有的簿記判法驗樹乾淨,不乾淨或查不到就另開;樹留到那個平台的最後一個組才收,平台交錯時同時開著的樹數上限是平台數 [出處:[[Projects/選擇點與人裁依模組換指令_計劃]]〈共用工作樹〉與〈成本〉] [因:新樹沒有建置產物,每組各開一棵等於每組從頭建置,實驗專案量到一次 34 到 52 秒,三十組會吃掉選擇點總時限的一半以上] [不選:開 Gradle 建置快取(不想讓殺傷力判定依賴建置快取的正確性);設模組組數上限(沒有量過真實專案);把樹留到下一次呼叫給感染觀測用(收尾綁在一次呼叫裡,中斷清理靠這一點)] [代價:--keep-worktree 留下的不再是單一組的現場;樹佔的磁碟是各組建置產物的聯集;沒有版控又影響測試的殘留後面的組看得到] [test:t_guard_kill_shared_tree]
  WHY:開跑前的未提交警告改用既有的簿記判法(_dirty_non_bookkeeping,連沒被追蹤的檔一起算),只有簿記檔沒提交時不印 [出處:[[Projects/選擇點與人裁依模組換指令_計劃]]〈問題單 13 點處置〉第 13 點] [因:選擇點每跑一行就寫治理帳、接著人裁再叫殺傷力驗證,原本自己讀 git status 原文的寫法每次都警告,而簿記檔沒提交不代表配方或測試沒提交] [不選:只扣治理帳一支(同一個症狀開第二套清單)] [代價:留痕資料夾裡有沒提交的檔時不再提醒;知識庫放在 repo 子資料夾的佈局路徑對不上清單,警告照印] [test:t_guard_kill_dirty_gov_only]
  WHY:選擇點的 C# 跑法在同一份壞版配第二支以後的測試時,由工具在 dotnet test 後面加 --no-build 沿用上一次建置;只在工具確定上一次 dotnet 呼叫建置的就是同一份壞版時才加(那一次是壞法、沒逾時、有結果、沒有編譯錯誤行、寫檔後修改時間有錯開),基準與暖身一律清掉這個記號;沿用那一次逾時就不重跑、照逾時記;沒逾時而沒有結果才照原指令重跑一次、判定只看原指令那一次,重跑之前有人要求停下或總時限已用完就不重跑、那一處不記判定;LUMOS_SKIP_CHOICE_CS_REUSE=1 關掉 [出處:[[Projects/CSharp改壞檢查同一壞法只建置一次_計劃]];使用者 2026-12-18「甲、照建議」] [因:同一份壞版還原又寫回後內容沒變、只有修改時間變新,建置工具照修改時間又編一次;量到逐支各自建置 48 到 51 秒、沿用後 37 到 39 秒] [不選:合併快篩(要改判定來源,另開計劃)、指令旗標與帳欄(設計審第二輪拿掉:要動參數鏈與凍結的帳字面)] [代價:測試主機啟動與找測試的時間每支照付;建置時依篩選條件產碼的專案工具看不出來,靠環境變數關掉] [test:t_cs_choice_reuse_build]
  WHY:壞法那次如果是 xcodebuild-test 自己說沒跑成,記錯誤、不找測試名歸因 [出處:[[Projects/iOS測試照名字自動對到完整名稱_計劃]] 設計審 r1] [因:壞法讓測試變成跳過時沒有抓到壞法,而 Xcode 印的「0 failures」含失敗字樣,會被當成強證據;Stryker 也把測試執行出錯列為無效、不算殺掉] [不選:一律照結束碼非 0 算抓到] [applies:Swift 平台] [test:t_xcodebuild_test_guard_kill_not_run]
  WHY:測試指令的 {LUMOS} 換成跑這次檢查的 Python 加這支主程式,兩個各自加過引號的詞;指令叫到 swift test 時測試名照正規式跳脫 [出處:[[Projects/iOS測試照名字自動對到完整名稱_計劃]] 範圍 4、5] [因:全機安裝的 lumos 可能比跑檢查的這一份舊、沒有新指令;swift test 的篩選收正規式,名稱帶直線會跑到別支] [代價:這個佔位符不能寫在引號裡,健檢會點名] [test:t_run_cmd_lumos_token] [test:t_swift_test_filter_escapes_name]
  WHY:有 Swift 壞法時選擇點一律只跑一份,不照 choice_kill.parallel [出處:[[Projects/iOS改動選擇點_計劃]]] [因:同一台模擬器上同一個 App 只有一份,後裝的會蓋掉先裝的] [不選:每份各開一台模擬器(記憶體與開機時間沒量過)] [代價:壞法多的時候比較久] [applies:Swift 平台] [test:t_sw_choice_timeout_and_single]
  WHY:Swift 的壞法時限跟這棵隔離樹量過最久的基準取大,逾時時連子孫程序一起收 [出處:[[Projects/iOS改動選擇點_計劃]]] [因:只有第一支測試的基準含冷編譯,後面的很短、壞法重編很久;Xcode 的編譯程序各自另開群組,沒收掉會繼續寫同一個建置資料夾、弄壞下一個壞法] [不選:每個壞法開新的建置資料夾(每次都冷編譯)] [applies:Swift 平台] [test:t_sw_choice_timeout_and_single]
  WHY:隔離工作樹裡跑 Swift 測試時,建置資料夾放在那棵樹旁邊、收尾一起刪;靠隔離樹登記表認,殺傷力驗證與修正關卡共用同一處 [出處:[[Projects/iOS改動選擇點_計劃]]] [因:不指定時 Xcode 照工作目錄在使用者資料夾留一個,每跑一次多一個] [不選:替執行合約測試的函式加參數(每個呼叫端都要記得傳)] [applies:Swift 平台] [test:t_sw_choice_derived_data]
  WHY:雲端試跑的改壞測試驗證不走 guard kill,判得比這裡嚴(例外、逾時、編不過都不算抓到) [出處:[[Projects/雲端試跑_計劃]]] [因:那邊是臨時指定、在雲端重複多次,不寫配方也不記殺傷力帳本] [不選:共用歸因函式]
  WHY:選擇點帳各處的編號改成 CHOICE- 加 8 個小寫十六進位字,舊帳不改、新舊都讀得懂 [出處:[[Projects/Lumos自己打開秘密掃描_計劃]] 範圍 2] [因:原本 16 個十六進位字會被秘密掃描當成金鑰] [不選:替舊格式寫放行規則] [test:t_record_id_new_format] [test:t_record_id_old_and_new_readable]
  SEE:[[Systems/推送排隊]]
  WHY:排隊中設定或那篇筆記被動過就擋下叫人重跑,改了別的檔照常 [出處:[[Projects/本機測試共用名額_計劃]]] [因:壞法與設定是排隊前讀的;程式與測試在隔離樹裡,領到之後才從提交取,不受影響] [test:t_slots_changed_while_waiting]
  WHY:選擇點給的壞法,排隊中提交變了就擋下叫人重跑 [出處:代碼審 code-本機測試共用名額 r4] [因:那些壞法是照排隊前的提交算的,照跑會把新提交的結果記在舊提交名下] [test:t_slots_changed_reason_shown]
  PITFALL:推送前的檢查在隔離工作樹裡跑到一半被中止,工作樹登記與暫存資料夾會留在 repo 裡 [出處:代碼審 code-資料庫升級守衛 r1] [根因:中止時走的是統一收尾,那裡只認得登記過的程序與資料夾,隔離工作樹沒登記] [觸發:工作樹模式的檢查(C# 告警、資料庫升級守衛)被 Ctrl-C 或逾時中止] [不適用:要求保留現場的呼叫;不走統一收尾的指令,照舊靠自己的 finally 收] [修法:開資料夾與登記放在同一段不接訊號的空窗裡,全部收完才取消登記] [test:t_efg_no_leftovers]
  PITFALL:隔離工作樹改給解開後的路徑之後,工具印的沒解開那種寫法沒被遮,暫存路徑寫進帳本 [出處:2026-12-30 資料庫升級守衛推送前測試] [根因:遮路徑只認給進來的寫法與它解開後的樣子,不會倒推沒解開的那種] [修法:要從輸出裡認路徑的都用共用的那支(各種寫法一次給齊),不要各寫各的] [觸發:macOS 的暫存資料夾與 /private 開頭的路徑] [不適用:Linux 的暫存資料夾沒有這層連結] [test:t_kill_log_fail_excerpt]
  PITFALL:摘錄裡網址與連線字串帶的簽章會原樣印出來 [出處:代碼審 code-資料庫升級守衛 r3,當時放行、推送前補修] [根因:遮憑證的共用函式只認密碼類的名稱,不認簽章參數] [觸發:雲端儲存的共用存取簽章、預先簽名的網址] [不適用:方法簽名那種 signature=,要照印] [test:t_choice_cov_analyze_fail_says_why]
related:
  - "[[Projects/guard殺傷力驗證_計劃]]"
  - "[[Systems/check-t-sentinel]]"
  - "[[Systems/test-profile-multiplatform]]"
  - "[[Verification/2026-07-10_guard殺傷力驗證]]"
  - "[[Projects/併發與效能表態要合約背書_計劃]]"
  - "[[Projects/殺傷力配方失配提醒_計劃]]"
aliases:
  - 殺傷力驗證
decisions:
  - content: 拿掉 2026-07-10 那份已 stale 的驗證背書(態數升級後前提不成立,E1 連喊 24 天 207 次沒人理——機制空轉週報首批)。目前 guard kill 沒有有效驗證紀錄;重驗要在有 kill 配方的消費端專案跑一輪,排進下一批。
    id: d1
    decided: 2026-08-22
    valid: false
    superseded_by: Systems/guard-kill.md#d3
    ended: 2026-10-07
  - content: 歸因需要測試輸出把「失敗標記」和「測試名」放同一行或 5 行內:test_lumos.py 的 runner 在每支失敗測試後印「✗ FAILED <名>(N 條斷言)」。2026-08-22 第一次真跑 kill(canary-audit 落盤自驗配方)判 killed_unattributed 就是因為這個。
    id: d2
    decided: 2026-08-22
    valid: true
  - content: 保留移除2026-07-10失效背書的決定，不再用零有效統稱。2026-08-22首次真跑只保留當時單配方的歷史觀測，未記產品提交，不能作當前版本背書；產品驗證按已記固定版本與案例解讀，2026-10-07固定fd0d2526的一條killed、weak:false配方限該版本與案例。doctor與kill-add的33項子集另列，不代答全部guard kill或全部合約。
    id: d3
    context: 舊d1同時記了移除失效背書與當時零有效狀態；後續真跑紀錄已加入，後半句仍valid會誤導新session。可保留舊零聲稱或改按限定案例解讀。
    why_chosen: 保留原棄舊背書的理由，改由限定版本與案例的驗證紀錄承接；單一成功不外推全部守衛。
    decided: 2026-10-07
    valid: true
verified_by:
  - "[[Verification/2026-08-22_guard-kill首次真跑]]"
  - "[[Verification/2026-09-22_預告合約首個真專案]]"
  - "[[Verification/2026-10-07_合併前最新主線整合]]"
  - "[[Verification/2026-11-15_改動選擇點真實Android端到端驗收]]"
  - "[[Verification/2026-11-26_選擇點變異加速第四段實驗專案實測]]"
  - "[[Verification/選擇點感染觀測式Kotlin實跑_2026-12-03]]"
  - "[[Verification/2026-12-03_選擇點平行前置量測]]"
  - "[[Verification/2026-12-06_CSharp選擇點實機驗收]]"
  - "[[Verification/2026-12-11_選擇點存活回指實驗專案驗收]]"
  - "[[Verification/多模組依模組選測試指令實驗專案實跑]]"
  - "[[Verification/選擇點與人裁依模組換指令實驗專案實跑]]"
  - "[[Verification/2026-12-19_模組種類旁證與任務不收篩選實驗專案實跑]]"
  - "[[Verification/Gradle檔案監看漏判根因重現_2026-12-22]]"
  - "[[Verification/2026-12-24_iOS測試照名字對到完整名稱實跑]]"
  - "[[Verification/Swift選擇點在開源套件實跑_2026-12-24]]"
about_code:
  - scripts/lumos
---
# guard-kill（殺傷力驗證）

## 概述

合約鏈最後一哩：`★INVARIANT★→[test:]` 只證「保鑣存在」，`guard kill` 真的打一拳——隔離 worktree 裡故意弄壞被守護的行為，綁定測試必須翻紅；全綠＝稻草人證據（rc 1）。設計三輪 panel 收斂見 [[Projects/guard殺傷力驗證_計劃]]，golden 凍結 `governance/golden/guard-kill/`。

## CLI

- `lumos guard kill-add <node> "<KEY子字串>" --file F --old X --new Y [--test 名] [--platform P] [--note] [--covers 題目id,…] [--try]`:寫入成功時「下一步」印只跑這一條的 `guard kill --id`。`--try` 寫完(含只更新 covers)當場只跑這一條,回傳碼照 guard kill;試跑那筆一定是弱證據(筆記剛寫沒提交),另印一句合約背書不採信、提交後跑哪一行;試跑回 2(drifted/abort/error)時標準錯誤印「配方已寫進筆記,試跑沒跑成」,跟寫入失敗的「擋下」分得開。
- `lumos guard kill <node> ["<KEY子字串>"] [--platform P] [--json] [--keep-worktree] [--id <短身分> …]`:`--id` 可重複,只跑對到的那幾條;比對規則跟 kill-rm 同一支(對整篇、8 碼以上前段、零條或多條擋),在合約片段過濾之前;對不到時標準錯誤列出這篇每條配方、結尾印「只跑某一條」;對到格式壞的配方(跟 P2 同一套判法:guard kill 會拒跑或程式出錯的那幾種)回 2 叫人先 kill-rm。
- `lumos guard kill-rm <node> --id <短身分>`:移除一條配方(短身分是共用身分函式算出的前 12 字元,kill-add 提醒與 doctor P2 逐條列出的修法裡都有、guard kill 每條結果行 `id=` 也有;平台根找不到那種整個平台合併成一行的不附;給 8 到 64 個十六進位字元,從頭比對)。不帶 `--id` → 唯讀列出這篇每條配方的短身分、合約片段、檔、原文前 30 字、test、平台(原文對得上的也列;[[Projects/殺傷力配方修補體驗_計劃]])。
- kill-add 的 `--file` 從配方平台根**所在 repo 的最上層**算起(guard kill 在那個 repo 開工作樹,實際就是這樣算;平台根是子資料夾時要把子資料夾寫進路徑)。
- guard kill 每次寫檔(套壞法、還原)之前,等到跟同一棵隔離樹上一次寫檔、上一次跑測試結束都不同秒(同平台的各組共用一棵樹,這本紀錄跟著樹走)(最多等 3 秒),寫完讀回修改時間確認錯開(只到 2 秒的檔案系統會再碰一次,最多 3 次;還是不行就把那條結果記成弱證據、標準錯誤整次印一行)。理由:測試工具靠「修改時間到秒 + 大小」判斷要不要重編(Python 編譯快取、macOS 內建 make),同一秒寫出同大小的檔會沿用上一次的編譯結果,誤判雙向——無害壞法被判 killed、傷害壞法被判 survived。不把時間設到未來(綁定測試拿修改時間跟現在比時會造出新的假 killed)。代價每條配方多約 1.4–1.9 秒([[Projects/殺傷力驗證編譯快取誤判_計劃]])。還原沒錯開的檔在被成功重寫之前、以及在那期間跑出來的 baseline,同一棵樹後面(含同平台後面的組)沿用到的結果都記弱證據。
- 還原(`git checkout`)用的是解開連結後實際被改的那支檔、照字面認路徑(`:(literal)`);原本用配方寫的字串,`file` 是連結時只還原連結本身、真檔一直壞著,同組後面的配方被判成強證據的 killed(2026-10-02 代碼審第 3 輪抓到,改動前就有)。
- guard kill 人讀輸出每條結果行在判定之後附 `id=<短身分>`(放在人寫的合約片段與 test 名前面,偽造的 id 只會出現在真的後面);`--json` 不變(旁路欄 `_rid` 與 `_logged` 一起濾掉,既有 `recipe_id` 照舊)。
- rc（2026-07-29 八態後的優先序，`[test:t_guard_kill_rc_precedence]`）：任一 survived=1；drifted/abort/error 存在且無 survived=2；**全部只有弱證據（`killed_unattributed`／`timed_out_weak`）=1**(這裡的弱證據指這兩種判定;`weak` 欄是另一件事,不影響 rc——修改時間沒錯開只讓 `weak` 為 true)（不放行——弱證據不算接住）；有強證據 killed 且無錯誤=0。舊版「全 killed（含 timed_out）=0」已作廢：把逾時當殺掉是假強殺。
- `lumos gov` 第 5 支 load 撈 kill 留痕；guard list 顯示 `[kill✓]`。

## 配方失配提醒(kill-add 提醒、doctor P2、kill-rm)

設計與三輪審計見 [[Projects/殺傷力配方失配提醒_計劃]]。三處共用 `scripts/lumos` 的 `_kill_recipe_judge`(判一條)與 `_kill_recipe_id`(身分)。

**規定正式路徑**(Enzo 2026-10-01 裁,代碼審第 4 輪後):配方的 `file` 必須是提交裡的正式路徑——`git ls-tree` 列出的寫法、一般檔(不是連結或子模組)、組合寫法、不以冒號開頭(git 還原時會當成特殊語法)、這條路徑與任一層上層不分大小寫與寫法後不跟提交裡別的路徑撞名(macOS 上檢出會互蓋、可能繞連結跑到 repo 外)、Windows 上不含反斜線或冒號。判成正式路徑後讀的是提交裡的內容(`git cat-file blob HEAD:<file>`),不讀工作目錄(代碼審第 5 輪資安席:讀工作目錄會被撞名繞到 .git 或 repo 外)。不是的一律判「不是提交裡的正式路徑」並請人改寫(提交裡有去掉 `./` 與多餘斜線、不分大小寫與寫法後相同的正式路徑就點名;含 `..` 的不建議),★不預測 guard kill 會怎樣★——前四輪代碼審一路模擬它怎麼解析怪路徑,每輪都被抓到修正自己引進的 major。

**正式路徑時,判斷函式跟 guard kill 的對照**(兩邊不分家靠 `t_kill_recipe_check_matches_guard_kill`,一格一格真跑 guard kill):

| 判斷函式的結果 | guard kill 跑到同一條 | 什麼情況 |
|---|---|---|
| ok | 套上壞法、還原得回去,照常判殺得掉或沒殺掉 | 原文恰好一次 |
| hits | drifted「old 命中 N 次」 | 原文 0 次或好幾次 |
| undecodable | 讀檔時程式出錯、回傳碼 1;目標是語言表標嚴格 UTF-8 的語言(C# 的 `.cs`、Swift 的 `.swift`)時改記 drifted「編碼不是 UTF-8」([[Projects/CSharp選擇點回指_計劃]]) | 讀不成 UTF-8 |
| malformed | error「test 名不合法」或程式出錯 | 不是物件、platform 是清單或物件、test 轉成字串後過不了名稱規則(`_test_name_ok`;2026-10-15 前是白名單)、file 不是字串或含 NUL(平台與 test 都過了才判);old 不是字串(讀得到檔時)、old 或 new 沒寫、new 不是字串或含寫不成 UTF-8 的替身字元(原文恰好一次時) |
| path | 不預測 | 不是提交裡的正式路徑 |

**判的順序照 guard kill 走到哪一步**:分平台 → test 名稱規則(`_test_name_ok`) → file 型別 → 正式路徑 → 讀檔 → 數原文 → 套壞法(new);欄位讀法也照它(old/file/test 沒寫當空字串、test 先轉字串)。

判不了的:設定檔讀不了(壞 JSON、不是物件、`load_platforms` 丟例外)、平台不在設定裡、平台根找不到、不在 git repo 或提交讀不了——kill-add 印一行「沒驗原文」照舊寫入,P2 各自列出(平台根找不到每個平台只列一條)。設定檔讀不了時 P2 照樣逐條走,不用讀設定就判得出的格式不對照列。

**kill-add**:判重之後、寫入成功並放掉鎖之後驗「這次實際寫進去的那一條」(只補 `--covers` 時驗既有那條、用它自己的平台);不是恰好一次就在標準錯誤多印一行(含可直接貼的 kill-rm 修法),標準輸出與回傳碼不變。同一條再比合約行的測試清單(2026-10-06):配方的測試不在清單上、或方法名在清單上但平台不同,再多印一行(兩行各至多一行,先原文失配後測試清單,都在 `--try` 之前);合約行用鎖內定位到的那份,鎖外不重讀。`--old` 或 `--new` 整欄等於 kill-rm 範本的待填字樣就擋下回 2(待填字樣原樣寫進去,guard kill 會把程式換成這串字、語法錯誤讓測試變紅而判成殺得掉;只是含有這串字的照寫)。讀—改—寫整段拿筆記庫寫入鎖;驗原文(要跑 git,每支最多等 10 秒)放在寫入成功、鎖放掉之後(鎖 30 秒沒放會被別人接手)。

**人寫的字怎麼印**:配方的檔名、平台、合約片段印進提醒前一律加引號、跳脫引號與控制字元(類別走共用的 `_PATH_SPECIAL_CATS`);設定檔來的字(平台根、讀不了的原因)、例外訊息、筆記路徑、kill-add 成功行的 test 名與舊 covers、Check T 那段的筆記路徑與平台名也跳脫;可以照貼的修法與 kill-rm 範本裡,帶控制字元的筆記名與欄位改印佔位字(引號擋得住 shell 斷字、擋不住終端把整行蓋掉)——筆記與設定可能來自不可信的提交(代碼審第 1、2 輪資安席)。

**doctor P2**:放在 P 段之後,跳過的節點照 P 段(verification 型、superseded、stale),再多跳沒有配方的。用 warn_soft 印(回傳碼不變,一般與 `--strict` 一樣),預設每段最多 3 條、`--verbose` 全列、`--ci` 沒帶 `--capped` 時全列(推送前掛鉤帶 `--capped`,照每段前幾條);`--ci` 跑時記 `check-p2` 事件。每條、每篇、整段各自包例外保護。

同一段第二個提醒(2026-10-02):殺傷力帳本裡現有配方最近一次真跑判 survived 的,列短身分(從筆記那條配方算)、合約前段、那次日期與版本、重跑與 kill-rm 兩個指令;原文那段已逐條列過的不重複列,設定檔讀不了時照列。行尾提示:那次證據弱、配方指的檔之後改過(單一檔 `diff --quiet`,檔名照字面、標準錯誤收掉,整段 20 秒上限)。綁定測試改過不觸發行尾那句(配方不記測試檔),所以標題寫「之後補強過測試的先重跑」。自己一個例外保護;`--ci` 記 `check-p2s`。帳本只在跑過 guard kill 的機器有。

同一段第三個提醒(2026-10-06,[[Projects/殺傷力配方綁的測試要在合約清單_計劃]]):每條配方用跟 kill-add 同一支定位對回合約行,配方綁的測試不在那行 `[test:]` 清單上(或平台不同)就列節點、合約前 30 字與修法;對不回合約行、欄位壞、設定檔讀不了的不列(前兩則或 guard kill 自己會講)。比的是 guard kill 實際的跑法:配方的 platform 欄或預設平台、方法名去前綴;兩邊方法名都去空白與 Kotlin 反引號,單平台不切冒號。修法:方法名過名稱規則(`_test_name_ok`,2026-10-15 起句子名也算)就給 `guard bind` 指令(名稱經 `_kill_cmd_arg` 加引號;非預設平台帶 `--platform`,並提醒綁上後這條合約有多支測試),過不了才講 bind 綁不了、改配方;平台不同叫人帶 `--platform` 重新 kill-add。修法指令裡要貼的字(合約片段、平台名——平台名來自設定檔鍵,可以是任意字串)一律走 `_kill_cmd_arg`:含控制字元或以減號開頭(照貼會被當成選項)就不印可貼的指令,否則加 shell 引號(代碼審 r1:平台名原樣接進指令,照貼會執行任意指令)。guard audit 定位合約行改走共用的 `_contract_locate`(它內部用 `_kill_find_contract`)。逐篇逐條各自例外保護;`--ci` 記 `check-p2t`(本機帳)。

**kill-rm**:對到零條、對到不同完整身分的多條、短身分太短都擋下回 2;對到的全是同一完整身分(手改造成的重複)一起移除。移除前印每一條的完整內容與 kill-add 範本(`--old` 與 `--new` 都是待填字樣、不抄舊壞法——程式改過之後舊壞法常常也套不上,rtb 上線回饋;舊壞法在完整內容那一行對照);剩下的配方都對不到的 KEY 行拿掉 `[kill:recipes]`;寫後自驗用自己的一支(kill-add 那支遇到格式壞的元素會崩潰)。kill-log 舊紀錄不刪。

**誠實界線**:只驗「原文還找得到、而且只有一處」,不驗套用壞法之後測試還會不會翻紅;讀的是提交(HEAD)裡的內容,跟 guard kill 的工作樹同一份(沒提交的改動不算、檢出時的 eol/smudge/LFS 轉換不涵蓋)——照提醒改寫後先提交,再跑 `lumos guard kill <節點>` 確認。

## 實作位置

`scripts/lumos`：`_kill_read_recipes`/`cmd_guard_kill_add`/`_kill_run`/`cmd_guard_kill` + INV_TAG_RE 擴 kill + KILL_REF_RE + gov/gitignore/cochange 三處同步。測試 `t_guard_kill`。挑配方 `_guard_kill_pick`(共用 `_kill_norm_prefix`、`_kill_match_prefix`、`_guard_kill_rm_rows`)、試跑 `_kill_add_try`、P2 第二個提醒 `_kill_p2_survived`/`_kill_log_latest`/`_kill_file_changed_since`、跳過規則 `_kill_note_skipped`、測試清單比對 `_kill_test_binding`/`_kill_binding_msg`/`_kill_find_contract`(kill-add 與 guard audit 經共用的 `_contract_locate` 間接用它)/`_kill_add_warn_binding`/`_kill_p2_unbound`/`_doctor_p2_unbound`。

## 相關模組

- [[Projects/guard殺傷力驗證_計劃]]
- [[Systems/check-t-sentinel]]
- [[Systems/test-profile-multiplatform]]

## 句子名的配方(2026-10-15)

- 配方的名稱合法性改用 `_test_name_ok`(句子名不再判「test 名不合法」),跑的時候照平台 `name_filter` 跳脫;跑之前跟推送前閘共用撞名判定(`_name_collision_reason`),撞名的配方不跑、記錯誤——篩選連帶選中別支時,壞法打紅的可能是別支,殺傷力證不出 [test:t_guard_kill_shares_collision_check];未定義、長得像平台名、冒號後緊接名稱的前綴(`android:Foo`)照舊版剝掉 [test:t_kill_method_name_prefix_rules];`_kill_method_name` 改走 `_split_test_ref`,多平台 test 欄的前綴是已定義平台才剝(`API: 逾時 顯示重試` 整串保留)。 [test:t_kill_free_string_name_paths]
- 配方不在合約清單的提醒:印的 `lumos guard bind` 指令名稱經 `_kill_cmd_arg` 加引號;`guard settle` 收句子名,失敗時印的補救指令同樣加引號。單源 [[Projects/測試名收自由字串_計劃]]。 [test:t_kill_free_string_name_paths]

## 依模組選指令(模組指令表)

白話:平台寫了「哪個模組用哪條指令」的表之後,殺傷力驗證會看配方綁的那支測試在哪個模組,用那個模組的指令量基準、跑壞法。表怎麼寫、同名測試怎麼歸,主說明在 [[Systems/test-profile-multiplatform]];設計在 [[Projects/多模組依模組選測試指令_計劃]](筆記登記的配方)與 [[Projects/選擇點與人裁依模組換指令_計劃]](臨時配方、共用工作樹)。

**筆記登記的配方與臨時配方都依模組分**(2026-12-16 起)。選擇點流程、人裁與感染觀測借這支函式跑臨時配方時,同樣依模組分組、同樣看表的錯。呼叫端交來的配方自帶 `module` 欄時,進來就丟掉:這一欄只認引擎自己分組的結果。選擇點與人裁各自的事前檢查已改成看同一組的指令(選擇點那一側見 [[Systems/規格閘]],人裁那一側見 [[Systems/棧別提問表態閘]]),所以不會再有「事前檢查看一條指令、實際跑另一條」。

REVISIT:[when-test:t_choice_kill_module_cmd][by:2027-01-31] 第一批後半(選擇點與人裁依模組換指令)做完之後,改掉上面那一段與摘要裡講「臨時配方不依模組分組」的那一行 WHY。 [closed:2026-12-16 選擇點與人裁已依模組換指令,上面那一段與摘要那行已改成現況]

### 組鍵

- 形狀一律兩格:平台名加「模組資料夾或空」。兩格分開放、不接成一個字串,所以平台名或資料夾裡有冒號、斜線、空白都分得開。沒寫表的專案每一組的第二格都是空的,一個平台一組,跟沒有這個功能時相同。
- 排序一律帶 `_kill_gkey_sort`:空值不能跟字串比大小,不帶會丟例外。同一個平台的無模組組排在它的模組組前面。
- 印給人看一律過 `_kill_gkey_label`:無模組組印平台名本身(輸出跟以前逐字相同),模組組印「平台 X 模組 Y」,跟合約測試閘、規格閘點名模組的字樣相同。
- 同名多模組那一組用的哨兵不會出現在任何一份現場資料的組鍵裡:那一組只記錯誤列、不建樹。
- 寫出去的東西(結果列、殺傷力帳本、`--json`、治理帳的既有欄位)平台欄一律取組鍵的第一格;兩格的鍵不能當 JSON 物件的鍵,模組另外用 `module` 欄帶。
- 交給逐列回呼的列,模組取自當前那一組的起點記號,不是取自結果列:交列的當下結果列還沒蓋上 `module`(整個走訪跑完才蓋)。引擎是「先交出上一組的列、再替下一組加記號」,這個先後不能動,動了回呼拿到的會是下一組的模組。

### 分組

分組鍵是「平台加模組資料夾」兩格。同一個平台的各組共用一棵隔離工作樹(見下面〈共用工作樹〉),各量各的基準。配方落到哪一組:

| 配方綁的測試 | 落到哪一組 | 結果 |
|---|---|---|
| 平台沒有表 | 平台那一組 | 跟沒有這個功能時完全相同 |
| 只有一份,在表內的模組 | 那個模組的組 | 用表裡那條指令;列多一欄 `module` |
| 只有一份,不在表內 | 平台那一組 | 用平台的 run_cmd,照舊 |
| 同名、落在多個模組(都在表內而且指令不同,或一半表內一半表外) | 不跑 | 記一列錯誤,訊息列出模組資料夾與測試檔,請使用者把其中一支改名 |
| 平台的表有錯 | 不跑 | 這個平台每條配方各記一列錯誤,訊息是表的那句錯誤 |

- 平台名照舊只在設定宣告的平台裡查。配方的平台欄或 `--platform` 寫什麼都指不到某個模組;硬寫合成的名字會得到「平台不在設定裡」。
- 配方綁定帶平台前綴或反引號時,查模組前先去掉(跟這支函式其他地方取測試名的寫法相同)。不去掉的話名字對不到索引,會安靜分到平台那一組。
- 三種「不跑」的錯誤說明(同名都在表內、一半表內一半表外、表有錯)都以固定標記「模組指令表:」開頭,跟合約測試閘、規格閘認的是同一個標記;讀結果的人或程式用一個開頭就認得出「這一列沒跑是因為模組指令表」。同名那句列模組資料夾與測試檔時最多列五項,其餘寫「等 N 處」——同名測試遍佈幾百個模組時不讓一列錯誤長到幾萬字。
- 兩種「不跑」的錯誤列跟其他列一樣帶配方身分與提交:它們是在迴圈裡、那一組的起點記號之後才記的,不是在分組時記。之後要在分組階段加新的拒跑原因,也要照這個位置寫,不然那一列的配方身分會是空的。
- 同一個平台分成多組後,「平台根有未提交變更」只查一次、提醒只印一次。

### 共用工作樹

白話:新開的隔離工作樹裡沒有任何建置產物,每一組各開一棵等於每一組都從頭建置。組一多,總時限幾乎都花在這上面(實驗專案量到新樹第一次跑單支測試要 34 到 52 秒,三十組就佔掉選擇點總時限的一半以上)。所以同一次呼叫裡,同一個平台的各組依序共用一棵樹、只換指令(`_KillTrees`)。

- **什麼時候沿用:** 這個平台已有開著的樹、樹建成了、起點提交跟這一組取到的相同、而且樹是乾淨的。任一項不成立就收掉舊樹、另開一棵。平台之間不共用。
- **乾淨怎麼判:** 重用既有的簿記判法(`_dirty_non_bookkeeping`,家在 [[Systems/代碼審修正關卡]]),對樹的路徑問、不算沒被追蹤的檔。回空清單才算乾淨;回非空、或查不到,都另開新樹——只多付一次建置,不會判錯。樹裡的簿記檔被測試改過仍算乾淨:它們不是建置的輸入,樹跑完就丟;例外是簽章檔(`governance/anchors/`),工具鏈自己的驗簽測試會讀,但只有核可指令會寫它。
- **為什麼敢共用:** 每條配方套完壞法都還原那支檔,還原失敗時那一組剩下的配方作廢;所以一組正常跑完時,樹裡有版控的檔跟起點相同,多出來的只有建置產物。乾淨檢查只看有版控的檔:Kotlin Gradle 外掛自己的增量編譯快取也在樹的建置資料夾裡、沒有版控,沿用前不驗它;沒查到「改壞又還原」會讓它出錯的公開案例,回頭條件(共用樹與全新樹的判定有一筆不同就回頭)在 [[Projects/選擇點與人裁依模組換指令_計劃]]〈實務隱患〉。
- **哪些跟著樹、哪些不跟:** 「還原後修改時間沒錯開」的紀錄講的是樹裡的檔,跟著樹走、各組共用一本;基準快取以展開後的完整指令為鍵,照舊每組一本、不跨組。樹上層的暫存資料夾也各組共用,放進去的檔都要是用之前重寫(2026-12-16 逐檔看過);之後新增放進去的檔要守同一條,不然後一組會讀到前一組留下的。例外是 Swift 的建置資料夾:刻意各組沿用,省掉重編。
- **收樹的時機:** 一組跑完,它是這個平台的最後一個組就收,不是就留給下一組。只記錯誤列、沒用到樹的組照樣算一組:輪到下一組之前,會把「最後一個組已經過去」的平台的樹收掉。走訪結束、丟例外、被中斷時,外層把還開著的全部收掉。
- **同時開著幾棵:** 走訪順序是配方第一次出現的順序(不改,改了沒寫表的多平台專案順序會跟著變),平台會交錯;前一個平台的樹要留到它的最後一個組,所以同時開著的樹數上限是平台數。沒寫表的專案一個平台只有一組,開一棵、用完收掉、再開下一棵,跟以前相同。
- **為什麼用 `ExitStack`:** 平台交錯時一棵樹的壽命會跨過別的平台的組,套不進巢狀的 `with`;所以每棵樹各用一個 `contextlib.ExitStack` 包住。AI 想的換法開自己的工作樹時也照這個寫法。
- **感染觀測那一次是另一次呼叫:** 不沿用第一次的樹(那棵在第一次呼叫結束時已收掉),每個平台再付一次從頭建置。樹的收尾綁在一次呼叫裡,中斷的清理靠這一點;跨呼叫保留要另訂誰負責收,沒做。
- **磁碟:** 樹活到那個平台的最後一個組,裡面是各組用到的模組的建置產物聯集;平行時再乘上子程序數。換模組第一次跑的秒數與共用樹的大小由 [[Projects/選擇點與人裁依模組換指令_計劃]]〈實務隱患〉的回頭條件管。
- **殘留的風險:** 沒有版控、又會影響測試結果的東西(例如測試自己寫在樹裡的暫存檔),以前每組一棵新樹看不到,現在同一個平台後面的組看得到。

### 未提交警告

開跑前「平台的 repo 有未提交變更」那一句,改用既有的簿記判法(`_dirty_non_bookkeeping`,連沒被追蹤的檔一起算):只有簿記檔(治理帳、用量帳、殺傷力帳本、留痕資料夾等工具自己一直在寫的)沒提交時不印。原因:選擇點每跑一行就寫治理帳、接著人裁再叫殺傷力驗證,原本的寫法每次都警告,而那些檔不代表「配方或測試還沒提交」。

- 用的是整份簿記清單,不是只扣治理帳:同一個症狀用同一個判法,不開第二套清單。之後改簿記清單,這句警告跟著變。
- 查不到(git 跑不起來或逾時)當成沒有、不印。
- 兩個既有限制照舊:知識庫放在 repo 子資料夾的佈局,簿記檔的實際路徑多一段前綴、對不上清單,警告照印;留痕資料夾的上層整個還沒有任何已追蹤的檔時,git 只回一行上層資料夾,也對不上、照印。

### module 欄

- 模組那一組的每一列帶 `module`(模組資料夾),平台欄仍是原平台名。`--json` 與殺傷力帳本都有;帳本裡放在 `weak` 之後,有才寫。
- 沒有表的專案,結果列、帳本列、`--json` 一欄都不多。
- **這一欄只認分組結果。** 配方自己手寫的 `module` 欄不算數:蓋章時先拿掉,再由工具替模組那一組填上。同名拒跑那一組的列不帶 `module`。
- 讀帳本算背書的讀者不看這一欄(只比配方身分、測試名、平台名與提交)。所以上線前留下的舊列照樣有效;一支同名測試在上線前留下的「殺掉」列,在程式碼沒再改動的期間仍會替那條配方背書,即使新版已拒跑它。這是接受的殘留:那一列是真的紀錄,程式一改就要重新背書,那時新版會要求改名。

### --keep-worktree 留下的是每個平台一棵

共用工作樹之後,`--keep-worktree` 留下的是每個平台一棵,不再是每組一棵;中途因為樹不乾淨或起點提交變了而換樹時,被換掉的那一棵也留。「現場保留」那一行每棵樹印一次。

留下的樹不是單一組的現場:裡面混著這個平台各組的建置產物(Swift 的放在樹旁邊的暫存資料夾,不在樹裡,清的時候要連那一層一起刪),有版控的檔是最後一組跑完還原後的狀態。要看單一組的現場,只跑那一組(`guard kill --id …`,選擇點用 `choice-kill --only …`)。

每棵是整個專案的一份加編譯產出,而且各在主倉庫多一筆工作樹登記。工具不為它加上限或提醒。清法:

```
git worktree list
git worktree remove --force <路徑>
```

逐棵清。不帶 `--keep-worktree` 時,樹留到那個平台的最後一個組跑完才拆;平台交錯時同時存在的樹不只一棵(上限是平台數)。被強殺或當機時留下的那一棵,裝的是這個平台到當時為止各組的建置產物(Swift 的在樹旁邊),比以前單一組的大;清殘骸的時機不變(帶臨時配方的呼叫與 AI 想的換法在建樹前清超過一天的,一般 `guard kill` 不清)。

### 讀哪一棵樹

分組時認模組讀的是工作目錄的平台根,之後測試在 HEAD 的隔離樹裡跑。工作目錄有未提交的搬檔時兩邊會不一致;開跑前既有的「有未提交變更」提醒就是在講這件事。

## 跑測試失敗時一律講原因(2026-12-19,[[Projects/測試沒跑或跑壞時輸出講原因_計劃]])

**統一規則**:凡是跑一次測試指令、判成不綠的地方,說明一律由 `_kill_fail_why` 組:開頭段是 Gradle 說篩選對不到的那一行與任務不收 `--tests` 時的改法那一句(都有才有,上限 300 字),內文段是 `_kill_fail_excerpt` 挑的關鍵行再補輸出最後 120 字;兩段接成一行、每行過 `_kill_esc`,整串 600 字,超過從內文段中間截。合約測試閘判紅、規格閘「指令沒跑起來」的說明、殺傷力驗證基準不綠的提示、選擇點基準不綠的原因都吃這一支——新增一個會跑測試的地方,說明也接它,不另寫一套。例外是 AI 想的換法:原版不綠時只印固定的原因,不附測試輸出;它只提示、不擋。

REVISIT:[when-file:scripts/lumos_tests/test_one_list.py][by:2027-02-28] AI 想的換法原版不綠時的說明接上 `_kill_fail_why`

- 殺傷力驗證不帶 `--json` 時,判 abort 的那一列後面接著印失敗摘錄(`_kill_excerpt_show`);跟前面某一列一字不差只印「摘錄同上」,摘錄不同的照印全文(兩支測試各自的壞基準各印一次)。人裁那條路因此不再自己重印一次。
- 帳上的 `tail` 欄沿用舊截法(只是輸出最後一小段,Gradle 的關鍵句常被截掉);**看原因以 `fail_excerpt` 為準**。
