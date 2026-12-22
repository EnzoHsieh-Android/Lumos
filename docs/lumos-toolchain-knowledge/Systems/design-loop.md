---
type: system
status: done
created: 2026-06-26
updated: 2026-12-22
self_audit: sonnet/2026-08-30
about_code_stamp: claude/2026-09-03/4cd5c56bb0bd
tags:
  - type/system
  - status/done
  - risk/守衛面
  - scope/loop-engineering
verified_by:
  - "[[Verification/2026-06-19_design-loop]]"
  - "[[Verification/2026-07-09_loop三輪壓縮]]"
  - "[[Verification/2026-07-10_審計loop研究硬化]]"
  - "[[Verification/2026-07-16_dloop提效M2_cluster帳]]"
  - "[[Verification/2026-07-16_replay校準baseline_v0]]"
  - "[[Verification/2026-08-04_design-loop重設計落地T1-T7]]"
  - "[[Verification/2026-08-06_驗證層自證三件S1S3落地]]"
  - "[[Verification/2026-08-08_風險類反問v1落地]]"
  - "[[Verification/2026-08-14_canary協議停用none制落地]]"
  - "[[Verification/2026-08-18_派工編制資料化落地]]"
  - "[[Verification/2026-08-18_循序tier錨定落地]]"
  - "[[Verification/2026-08-21_L4交叉審計30節點清帳]]"
  - "[[Verification/2026-08-25_設計審收斂重定義落地]]"
  - "[[Verification/2026-08-25_迴圈摩擦兩修落地]]"
  - "[[Verification/2026-08-26_新舊制同料對照_v0]]"
  - "[[Verification/2026-08-30_intake守衛T1-T4落地]]"
  - "[[Verification/2026-09-03_席間覆蓋率離線量測]]"
  - "[[Verification/2026-09-03_派工攔截點實測]]"
  - "[[Verification/2026-09-04_Codex完全支援S2迴圈編排驗收]]"
  - "[[Verification/2026-09-11_skills健檢]]"
  - "[[Verification/2026-09-29_代碼審資料狀態鏡頭]]"
  - "[[Verification/2026-10-06_異常派工單輸入驗證]]"
  - "[[Verification/2026-10-06_派工單輸入修復主線CI]]"
  - "[[Verification/2026-10-06_載體拒收修復主線CI]]"
  - "[[Verification/2026-10-06_負數發現計數拒收驗證]]"
  - "[[Verification/2026-10-06_負數計數拒收主線CI]]"
  - "[[Verification/2026-10-06_快照拒收入口驗證]]"
summary: |-
  SEE:[[Projects/原生代碼審當通才席_計劃]]
  PITFALL:[2026-09-26 兩份設計審過閘後凍結被擋]規格閘的留痕(kind=spec-gate、不帶輪次)跟審查帳記在同一個迴圈編號下;處置閘讀帳本來就略過它,凍結判定與回放(loop replay)讀帳卻沒略過,整個迴圈被判成「有的帶輪次有的不帶」而拒凍——規格閘 09-17 上線後、先跑規格閘再開設計審的迴圈都凍不起來。修法:replay 讀帳同樣略過 spec-gate。凡是按迴圈編號讀審查帳的地方都要記得這一類列 [test:t_loop_replay_ignores_spec_gate_rows]
  PITFALL:[2026-09-25 筆記欄位關卡補齊的設計審與代碼審中實踩]兩個收貨工具的漏:①★report-normalize 對「檔首判成非 clean、但 F 段沒寫 severity」說已正規化★——正確性席報告 F1、F2 都漏寫,工具放行,到記帳時才因報了幾條對不上被擋;現在檔首非 clean 時,★只數數量★:發現段(標題 F<n>,不分大小寫、容許縮排、F1.1 這種編號子標題不算、標題寫明已驗過/沒問題/已看,無 的不算)比 severity 行多就印出來要審查席自己補(不替它填值)。★為什麼只數數量★:代碼審三輪裡,逐段找範圍的做法每輪都被標題寫法的邊界打穿(子標題、層級錯位、同名標題、縮排、編號子標題),而且每輪的洞都是上一輪修正帶進來的——照「同類修兩輪沒乾淨就換形狀」,Enzo 裁改成跟記帳「報了幾條」同一種數法;天花板:指不出哪一條漏,某條寫兩行另一條沒寫時會漏看。只在記帳當下檢查,不回頭驗舊報告(掃 1885 份歷史報告有 8 份會中,都是舊格式,凍結判定不受影響)。②★loop next 印的記帳模板還建議已停用的 caught|missed★(canary 協議 08-14 停用),而且沒帶 --snapshot、照抄會被代碼審的第一筆就要附審材那條擋;改成 none 並補 --snapshot。重現:拿一份檔首 blocker、F 段沒 severity 的報告跑 lumos report-normalize [test:t_report_normalize_flags_finding_without_severity] [test:t_loop_next_record_templates_use_current_kind]
  KEY:[代碼審 r2 折入 2026-09-16]★收尾圍欄改嚴,改得比題目寬★——題目是「不得帶語言標記」,第一版寫成「後面不得有任何東西」,結果★打錯一個字、多敲一鍵,後面到檔尾所有內容(含合約行)就無聲隱形★,正是這支函式自己警告過的最危險模式換個門長出來。改成兩段式:先照 CommonMark 讀,規格讀出「有圍欄一直沒關到檔尾」才整份退回寬鬆讀法。★取捨要講清楚★:同一份文件同時有巢狀範例和沒關到的圍欄時會退回寬鬆、巢狀那題擋不住——那等於回到改動前的行為,不算退步,而且真有沒關到的圍欄本來就該先修那個。影響面重量:跟改動前比 537 篇仍只有 1 篇會變 [test:t_closing_fence_must_not_carry_a_language_tag]
  KEY:[代碼審 r1 折入 2026-09-16]★收尾圍欄不准帶語言標記★——改用共用那支之後冒出反向誤判,根因在★共用那支自己★:判「這行關不關得掉圍欄」只看同字元、長度夠,沒看後面還有沒有東西,而 CommonMark 規定收尾圍欄不得帶標記。於是巢狀範例裡的 ```python / ~~~python 會把外層圍欄關掉,範例裡的樣板文字變成看得見。修在共用那支身上,★改嚴之前先量影響面★:對圖譜 537 篇逐篇比對「看得見哪些行」,只有 1 篇會變(一篇 markdown 範例裡包了 yaml 區塊),而且那篇改嚴才是對的 [test:t_closing_fence_must_not_carry_a_language_tag]
  KEY:[前掃宣告行改走共用剝圍欄 2026-09-16]判斷 intake 檔有沒有那行前掃宣告時,原本自己寫了一個反引號圍欄的正則,★而專案裡那支「全檔唯一的圍欄判定」的說明白紙黑字寫著「所有人都必須走這裡」★(自己寫的正則假設圍欄一定成對、標記一定在第 0 欄)。實測兩種形狀兩邊答案相反:①外層四個反引號、內層三個反引號 ②波浪號圍欄——兩種都讓「把樣板原樣貼進圍欄裡」被算成真的跑過前掃,正是那支判定自己宣稱要防的「模板照抄即偽造」。★只影響觀測數字不擋任何閘★(處置閘印它、體檢滾動窗數它,兩邊都只觀測),但那個數字本來就是拿來看「前掃有沒有真的在跑」的。 [test:t_intake_declaration_uses_shared_fence_stripping]
  KEY:[2026-09-09 審查有沒有用記帳]收貨線多一道機械閘:席報告沒正規化(檔首檔級 severity 行、每條 finding 恰一行獨立宣告)記帳 rc2 並在治理帳留 canary/blocked;`lumos report-normalize` 只搬格式(vault-free);載體必帶 --refuted-set(intake 整字驗、圍欄不算);問閘尾一行「席位報 N(機器數)→存活/重現不到→折/放行」觀測不進合取;單源 [[Projects/審查有沒有用記帳_計劃]]
  KEY:[2026-09-17 Enzo 裁]架構對齊席每個分級都派(_TIER_ROSTER 六組合:design/code × light/standard/high):code/light 以前沒編制、skill 寫可跳,現在=只派架構對齊一席(算人數);design/light 多一席架構對齊(不算人數)。理由:小改動也不能脫離原有架構亂加 [test:t_tier_roster_table] [test:t_loop_next_roster]
  KEY:[2026-09-17 風險低放行]處置閘第五步呼叫 _clause_check 時 door=None(=風險高語意:收 manual、要回退節);風險低的加嚴只在規格閘那一路(plan_risk=low);風險低計劃不會進處置閘(不派審;不做清單略過了危險詞的走推送前要求的一筆 light 輕量審,同樣不進處置閘,見 Systems/規格閘),進來了也照風險高判——判定不會比規格閘鬆(2026-10-14 代碼審 r8 補:那筆輕量審抓到 major 就改開 <編號>-std 的完整設計審,那一條要過處置閘)
  KEY:★INVARIANT★ 處置閘第五步(2026-09-08,[[Projects/條款綁測試算進度_計劃]] d3/d4):設計審迴圈(loop id 不是 code- 開頭;code 開頭但沒連字號的也當設計審)、首筆帳在 2026-09-09T00:00+08:00 之後(換算 UTC 比)→ 審材必須是 .md 計劃(拿 .patch 就 FAIL);計劃有 [SN] 時任一條款定義行沒有 `[test:]`/[manual:≥4 字且含實字] 就不得 PASS(理由印「條款綁定」;★2026-09-17 起判定走跟 lumos spec-gate 同一支 _clause_check([[Systems/規格閘]]):首筆帳晚於 2026-09-18T00:00+08:00 的迴圈另驗句式(一條文法:觸發子句?主體 應 回應;當/在/若啟用/若 開頭要有逗號、停用詞當無條件型、複合觸發擋)與「## 回退」節 ≥20 字含實字,不合不得 PASS;早於的只驗綁定不回溯;懸空只提醒不擋照舊 [test:t_disposal_step5_shares_checker] [test:t_disposal_step5_grammar_skip_only] [test:t_spec_gate_not_retroactive]★;哪些字看得見沿用 _visible_lines(行層級:```/~~~ 各自配對且關的至少要一樣長、縮排 ≤3 才是圍欄)+ _strip_inline_markup(行內:單/雙反引號 span、未閉合反引號之後一律不信);★不偵測 HTML 註解★(註解裡的 [SN] 走認不得→擋);被截掉的段落裡有 [SN]=認不得,擋;一行只認一條,後面的 [SN] 是引用;勾選框/• + — 1) 1、a. aa. 一、十一、甲) ① ㈠ ⅰ 列都算定義行(1–2 字母/中文數字+分隔符=編號,三字母以上=詞);同編號定義兩次擋;[SN] 像清單項卻是不認得的前綴=格式看不懂,擋(不管有沒有別的合法條款、也不管該編號是否已在別處定義);詞+冒號(注:[S1])算散文;只在散文/標題提到 [SN]=視同未啟用跳過;懸空只提醒);code- 迴圈、無 [SN]、舊迴圈、凍結/回放模式跳過;壞 ts 與索引建不起來 fail-closed、計劃讀不到同 G3 擋下 rc2 [test:t_disposal_clause_gate] [audit:sonnet/2026-09-08]
  KEY:[2026-09-08 條款綁定]為什麼加在閘不是 skill 散文:接手席/架構席/簡化席三席獨立查證「設計審出口寫一句流程規則」零約束,跟 spec-trace 33 篇 15 篇零認領同型;閘是設計審往下走的唯一入口(進度從提交推導 d9)。漏洞:整份不寫 [SN] 可繞過 → REVISIT:2026-11-08 那次連「過審計劃有 [SN] 的比例」一起量
  KEY:處置閘第六步「落點」(2026-09-11,[[Projects/每支檔有家_計劃]] [S21]):設計審的計劃(Projects 底下、type: project)要有 lands_in(現況落在哪幾篇、或新開哪一篇,每項 Systems/<名>),空的或格式不對不得 PASS;首筆帳在 2026-09-12T00:00+08:00 之後的迴圈才看、不回溯,形狀照第五步;派工鏡頭(LUMOS-SPEC)附上落點每篇的現況(掛幾份計劃、幾行 KEY、幾條合約、管幾支檔),架構對齊席多第四問「落點合不合理」——節點長成一篇包全部,是因為落點從來沒被審過(更正 2026-10-14:LUMOS-SPEC 也收 lumos spec-freeze 印的「完整提交編號:計劃路徑」,計劃只在別的工作樹也附得到;提交寫法下會談目錄沒有、只在那個提交裡的落點只列名或計數,見 [[Projects/派工鏡頭可指定目標repo_計劃]]) [test:t_disposal_gate_requires_landing] [test:t_design_dispatch_shows_landing_sizes]
  KEY:[2026-08-26]世界對照(governance/review-reports/world-benchmark-2026-08-26.md)——最終形態核心判準與業界主流合流:處置閘≈「all threads resolved 才准 merge」政策、blocking 宣告≈Conventional Comments 但進閘、code嚴/散文寬≈must-fix/nit 分層、K=2 退役=向世界收斂;領先半步=機械重驗審查誠實度(quote-check/留痕 sha/intake);唯一結構差=事後抽查層(世界受監管實務保留,我們由 L4+週巡檢代位,「抽已收斂迴圈冷復審」列觀察不立案
  KEY:★[2026-08-25 甲裁落地]多席 code-loop 統一處置閘([[Projects/probe輪退場_計劃]])★——panel 閘新迴圈 cutoff 拒判(僅舊帳回放)+probe 抽查義務退場(判定降觀測)+code 迴圈輪級加嚴(major 席→accepted 必空,d2;2026-10-15 起原報 major 照舊必折、原報 minor 逐條指回原報可放行,[[Projects/代碼審minor解綁_計劃]];散文維持 d5 制);「20 筆抽查帳」翻案通道具名作廢;[test:t_panel_probe_retired] 三釘
  KEY:★迴圈摩擦兩修落地(2026-08-25,[[Projects/迴圈摩擦三修_計劃]] v2 單輪過處置閘;d3 重寫訊號改形撤回見該案 decisions)★——①卷證規則:引句限逐字出自凍結審材,審材外佐證走「file: 反引號路徑:行號」通道(refcheck 只抽反引號);編排者機械重現留痕 rN-intake.md(命令+輸出+HIT/MISS,MISS=佐證不採信退回該席);carrier 選全錨席=記帳載體非證據總集 ②首輪前掃加「機械宣稱驗語意」(分流:語意類修正含前後對照留痕,動核心裁定升正式 finding) ③rewrite 收尾寫入端 lumos loop rewrite 首用(血緣 prev/successor 入治理帳,連續第二次自動警告;★血緣查=邊界比對 successor=<id> 後必接分號或行尾——裸子字串會讓前綴編號互撞偽造警告,clf r1 主審 PoC 實錘後修,壞 JSON 行同輪加防護★)
  KEY:★d5 落地(2026-08-25,[[Projects/設計審收斂重定義_計劃]] 處置閘單輪 PASS)★——散文設計審回歸處置閘為正閘:新迴圈一律 --disposal,單輪「每發現折掉或附理由接受」即收斂(輪級規則:同輪有 blocker 席→accepted 必空);panel/K=2=舊制帳僅存已定錨 panel 記帳的舊迴圈(code-loop 自 08-08 亦處置閘——d5 原行文「留給 code-loop」誤標,同日 d2 訂正,教訓:下筆前沒回查本篇 08-08 KEY);記帳型態=各席一筆留痕(無 findings_set)+一輪僅一筆彙總 carrier;★首例實證=本案自己:pc-v2 r1 五席 27 審項/缺陷 21 全折,單輪機械收斂★;配套:prose-lint 子命令(排乾,頂層命令 62→63)/blocking↔severity 綁定+判準句入 templates/審計紀錄兩行瘦身/治理帳 rewrite 值獨立分桶;[S6] 實測=下一個真實設計迴圈,d1 升級條件(末輪 ≥major 席數≥2)屆時判
  KEY:★問世界:散文收斂(2026-08-25,調研歸檔 governance/review-reports/prose-convergence/)★——四傳統(Fagan-Gilb 密度門檻/需求工程機器前移/期刊兩輪上限+IETF 粗共識/Google Nit 不擋)零一家用「連續乾淨」審散文;2026 受控實驗:多輪重審散文全劣於單輪(FP+62%,false positive pressure);折入候選:閘改殘餘 blocking 密度+non-blocking 不擋/「新發現全 non-blocking」=收斂成功/weak-word lint 前移+行為斷言配例——動閘語意,已立案並過閘([[Projects/設計審收斂重定義_計劃]]):便宜半全落地(見 d5 落地 KEY),B 軌閘語意改造暫緩掛升級條件
  KEY:★收斂實證(2026-08-25,節點還原案 6 輪+代碼審對照)★——散文 spec 設計審 6 輪全未機械收斂(153 條全折;每折平均新生 1-2 處措辭面,「半改句」單日五發),同日 code 側一輪 minor 收斂+實作後驗證全過:再證「便宜初篩網/正確性歸下游」定位,散文無 oracle;跑滿攤人=panel K=2 下的正常出口非失敗;待加強:①cluster 分群帳(現有機制,首輪就開,「文件精度」群 accepted-minor 不擋收斂)②被審 spec 瘦身(審計史外移)
  KEY:★問閘雙軌(2026-08-24,[[Issues/設計迴圈問閘指令與panel記帳互斥]] d1 落地)★——記帳型態決定閘:單席一輪一筆處置帳→--disposal(2026-10-15 起新的一般代碼審每筆帶輪次,見 [[Projects/記帳與迴圈工具小修_計劃]] d1);多席 panel 每席各記→--gate --panel --min-seats 3(08-06 後 K=2);兩閘互斥,問錯 CLI 會擋下並指路(指令獨立行);漂移守衛 t_loop_status_disposal_panel_routing
  KEY:★[2026-08-14]canary 協議停用(單源=[[Systems/canary-audit]] d5)★——植入/判定/抽樣分權/漏抓懲罰全停;輪記帳改 `canary record none`(純處置帳載體),panel 輪有效=記帳席≥2;skill 頁頂掛告示、植入步驟標停用;「審計員有沒有讀」由 quote-check 引句錨定把關;落地驗證=[[Verification/2026-08-14_canary協議停用none制落地]]
  KEY:[2026-08-04 重設計]★收斂改走處置閘★(--disposal;完整設計=[[Projects/design-loop重設計]],r1 panel 自審收斂+人裁放行)——定位修訂「閘便宜,審不淺」(前提層錯誤明列本層職責:TDD/E2E 對 spec 理解本身無 oracle);★(2026-08-21 程式碼實證)更正:三合一「退場」不準確——只有 capture-recapture 降 advisory;panel 的「輪有效∧存活≤minor」仍是必要合取,且 2026-08-05 起新 loop 加嚴為 K=2(連兩輪各自過);「K-streak」在程式碼專指 legacy 模式(K=2∧G1∧G2),與 panel 合取是兩套;「1/38」全庫查無出處★ capture-recapture 降 advisory(封閉母體前提不成立);canary 降級觀測(d4);錨定紀律=finding 必附逐字引句、quote-check 對凍結快照機械驗。舊 panel 閘保留給 code-loop——★2026-08-08 撤銷:code-loop 亦改走處置閘(Enzo 具名推翻防浮動條款,見[[Projects/驗證層去模型化_計劃]];A 案機制碼保留供舊帳重放)★
  KEY:[2026-08-06 收貨三道,plan:[[Projects/驗證層自證三件_計劃]]]收貨=quote-check(引句↔凍結快照)+refcheck(finding file:line↔repo 實在性)+★seat-check★(有講沒做對帳:dispatch manifest rN-dispatch.json 宣告 materials→unreported/out_of_scope,越界另記 out-of-scope.jsonl 不進收斂帳;lens 觀測不判定/空 materials vacuous 豁免/觀測 rc0、輸入壞損與挑不到席 rc2,見 [[Projects/實驗回饋小修第二批_計劃]])[test:t_s1_seat_check];派工慣例同步=派工當下落 dispatch manifest;新機制準入三問(Growth test,borrow evidra)入 skill 護欄後段
  KEY:★定位★[2026-07-18 使用者裁定,見 decisions d4]——design-loop=抬 spec 質量,非保 spec 正確:一輪 panel 抓便宜的(矛盾/未定義詞/缺失敗路徑)就放行,正確性歸下游 code-loop+測試+驗證、漏網進逃逸帳;**前置加重一律拒**(日報 2026-07-18『保留題接閘』已拒收勿重提——保留題留離線 replay 校準,不進閘)
  KEY:[2026-07-18]S5 跨家族落地(見[[Projects/code階段強化_計劃]])——辯方預設 Codex(成本中性替換,d4 合規;不可用退 opus 註記)+≥3-run 多數決至少 1 run Codex+家族否決保護(外家 blocker 不得僅被同門多數推翻,須執行反證或第二外家);換手效應列 [[Projects/loop數據收集_計劃]] 觀察項(收斂輪數/辯方降級率)(更正 2026-10-12：「辯方預設 Codex」已由本篇 d11 在 2026-09-30 改成預設同門,外家席改條件席)
  KEY:★經濟學★[2026-07-20 使用者裁定,見 decisions d5]——spec 品質目標=成本平衡非精確度漸近線:缺陷分層定價(清單型→pre-flight/撞自家現實型→圖譜接地/語意矛盾→一輪panel/深層錯→下游執行接地)+邊際遞減止損+反偏誤排序(執行接地>機械查>異家族>同家族多取樣,信號種類>家族)+標記不確定比消滅不確定便宜;逃逸帳=調價器。**精確度軍備競賽類提案(更強判官/更多輪/更細spec)一律先過此教義裁**
  KEY:[2026-07-16]提效 M1 落地(見[[Projects/design-loop提效_計劃]])——pre-flight 排乾(panel 前便宜 agent 掃清單型缺陷,cascade)/R2+ 嚴格 delta-scoped(物理只餵 diff+受影響合約+前輪爭議,留全局哨兵;解非定態目標病)/辯方路由制(機械證實與多席一致免辯方,低共識才開庭)/fold 迷你核對/severity 錨句(防 framing 通膨);M2 risk-cluster 帳未做(動 gate code,先過 loop)
  KEY:[2026-07-21]★真相入口收編★(外審 blocker,見[[Projects/全盤外審2026-07_調研]])——被審 spec 唯一可寫真檔=圖譜計劃節點;docs/design/ 降唯讀歷史(30 份保留考古,README 立牌);golden 不再複製 spec 第三份,改 spec-ref.txt 記 git sha:路徑(replay 用 git show 還原);loop id 改計劃節點名衍生。同批:panel 收斂行修 skill 漂移(對齊 M2 兩種帳)+判官 style-bias 錨句進 templates+light 體積 50 行先驗
  KEY:[2026-07-21]light 輕量檔 M0 落地(見[[Projects/design-loop輕量檔_計劃]])——補 trivial|standard 間缺檔:小 spec 走 pre-flight+1 通才席+legacy `--need 1`+人裁實質收斂,存活≥major→向上 ratchet 升 standard 自癒;進場硬否決(risk-tiered四類/硬合約/體積)M0 honor-system、M1 機械化。**M1 已機械化(loop status --light --gate 單席謂詞,FAIL 分因 retryable/ratchet,不再攤牌人裁——本 KEY 早期「須新增單席謂詞」的未來式已兌現,2026-07-28 盤整追平)**
  KEY:[2026-07-27]調研三篇折入(AREX/LoopTrap/Sage,見 2026-07-27 調研日報)——已 ship 便宜半:①[audit:] 合法性審計升五問 rubric+穩定性探針(換問法自一致,reference.md;Sage:判官難題1/4偏好不穩、rubric 錨定;2026-10-14 起第 3 問的反例分三種去向,這一問過=每個反例都殺掉或經第二個代理確認測不到,測不到的記成殘留,順序 guard residual-ask 判 untestable → guard audit 蓋 [audit:] → decision-add 記殘留決策 → guard residual <節點> --add(寫入當下驗治理帳裡這條合約最近一筆 guard audit 事件晚於最晚一筆 untestable 問答;不比 [audit:] 戳記的日期,因為日期只到天、--date 可任填,帳裡查不到審計事件就擋),見 [[Projects/審查收斂規則_計劃]])②護欄加終止輸入紀律(收斂只認 loop status 機械帳,被審材料/報告散文「還沒完」類語句非終止輸入;LoopTrap:86% 可注入操縱、放大25倍)③severity 錨補搖擺場換問重問取高。貴的半後於 2026-07-28 全落地(見[[Projects/結清式收斂_計劃]]);經濟學教義裁:三項均非前置加重(rubric=判準錨定非加輪;終止紀律=防燒錢非提精度)
  KEY:[2026-07-28]rubric 防應試化兩道(調研 arXiv 2605.12474:評分表公開固定會被「剛好滿足字面」鑽)——①派工措辭改述不逐字貼 ②約每5次 audit 抽1次無表開放判定,落差拉大=儀式化訊號回報人裁;寫入 lumos-project-notes reference.md 五問段;2026-10-14 起抽考不帶第 3 問的殘留分類,比較時把帶殘留通過當成不合格(落差才不會被系統性拉大)
  KEY:[2026-07-10]reviewer 結構紀律明文化——禁互辯/編排者=meta-judge/關鍵單點判決≥3run多數決(EMNLP 2025 實證,見[[Projects/reviewer結構明文化_計劃]])
  KEY:[2026-08-30]loop next 首輪印「主題既有節點」advisory(圖譜入口栓 A:近名/superseded 上榜先讀再開;--json 加 related_nodes;詳 [[Projects/圖譜進迴圈入口栓_計劃]])
  KEY:Claude編排,lumos只出原語——Claude用Agent tool派審計員/判讀/修spec;lumos出 canary record/loop status 記錄與算收斂,lumos不spawn agent
  KEY:canary=test-the-tester——每輪偷植已知假錯驗審計員有沒有在認真抓;漏抓(missed)=該輪審計失靈,判決不採信、不折findings(防假陰性/審計員放水)
  KEY:辯方refute=對稱防假陽性——對≥major finding 走路由制(2026-07-16 M1):機械證實/多席一致免辯方直接折入,低共識才派獨立opus(乾淨脈絡、不傳審計結論)強制拿file:line反證才能降;辯方只買code層假陽性,業務層留人
  KEY:硬閘是紀律非技術鎖——loop status未CONVERGED不得進實作,但lumos擋不住「不跑就實作」;靠Claude記得調用+誠實+cap/留痕兜底
  KEY:收斂判準K=2——連2輪 caught 且 severity∈{clean,minor};max cap=6筆record,到頂未收斂則停、攤給人
  KEY:實質收斂 early-exit(2026-07-07 Landmark 實戰調參)——連K輪 caught 無 blocker/major 且新 findings 全為文件精度級 minor → 編排者可提前攤牌請人裁「實質收斂」不跑滿 cap(「你一定找得到」framing 使 G2 數字枯竭壓不到底的誠實出口;僅手動 loop,自主 loop 走 unconverged requeue)
  KEY:★08-25 改制的遲到對照證據(2026-08-26 補齊,[[Verification/2026-08-26_新舊制同料對照_v0]])★:45 個舊制迴圈——26 可比中零「舊擋新放」、1 個「舊放新擋」(歷史已收斂但 d5 處置集合會擋),d5 嚴格度≥舊制實證;收斂後新增凍結步驟(loop replay --freeze,判定入 governance/replay/ 供週跑回放)
  KEY:派工模板權威=skills/lumos-design-loop/templates.md(6角色 dispatch prompt+編排者判讀規則,Landmark 實戰抽取;SKILL 內嵌 framing 是摘要,漂移以模板為準)
  KEY:平行 panel 模式(2026-07-09,≤3輪壓縮,見 [[loop三輪壓縮_計劃]])——買獨立廣度非相關深度:一輪平行 W 個多樣審計員(tier→panel_width);收斂判準改結構信號(無-cluster 兩條合取:輪有效∧存活max≤minor;★(2026-08-21 程式碼實證)2026-08-05 起 cutoff 後的新 loop 為 K=2——最後**兩輪**各自過此合取(`_panel_k2_active` 與呼叫它的 panel 閘判定);今日所有新 panel loop 皆走 K=2★;capture-recapture 殘餘★2026-08-14 降 advisory 不進合取(鑑別力≈0:殘餘<1 組下輪 major+ 67% vs ≥1 對照組 79%,p≈0.25;f1≤1 公式退化;見[[Projects/收斂閘殘餘估計降級_計劃]])★;M2 cluster 帳=兩條合取,詳[[Systems/loop-convergence-recording]])取代 K-streak∧G2 序列;`loop status --gate --panel`;混用守衛防 None phantom 輪;legacy(無--panel)完全不變
  FLOW:brainstorming產spec→[trivial?跳並註明]→前置排乾(refcheck機械核對spec→repo指涉+pitfalls --check補實務隱患節+pre-flight便宜agent掃清單型缺陷;首輪前一次,cascade便宜先掃)→每輪{複製spec→/tmp/<id>-rN(**N/型別/席數問 `lumos loop next`**,2026-07-21 M1包;並 sha256sum 真檔留 reviewed 快照)→植1canary(類型=清單[(N−1)mod4],只進工作副本)→派乾淨審計員(sonnet,連2missed升opus,不告知canary,refute framing)→判讀(canary抓到?+真finding max severity)→辯方路由(機械證實/多席一致直接折入,僅低共識才派獨立opus構造反證file:line;2026-07-16 M1)→該輪severity=辯方存活max→**caught輪:折真finding進真檔+fold迷你核對+grep canary=0 之後才 record(--spec/--reviewed 雙hash;M1包 時序裁定,原 record-先-fold 會使 hash 恆失配);missed輪:當場record**/漏抓不折直接下輪}→loop status --gate exit0(模式擇一:legacy --need 2 K-streak∧G1∧G2∧G3/panel/light/settle 結清)→收斂+天花板提醒+golden凍結→writing-plans｜平行panel模式(現行推薦,一輪W席≤3輪)見下方KEY
  DEP:lumos canary record --loop/--severity｜lumos loop status --need(Component A 原語)｜skills/lumos-design-loop/SKILL.md
  TEST:Component A 原語有 test_lumos.py 覆蓋;B 是 skill 非 code,以 design-loop 自跑收斂為驗證
  VERIFY:[[Verification/2026-06-19_design-loop]]
  WHY:[2026-09-29 [[Projects/代碼審資料狀態鏡頭_計劃]]]範本 §3 代碼審派工詞第 1 點再擴一次(承 d6 的帶例子問句):加資料狀態五問,邊界填空範例拿掉時區改由時間子題固定問;§7 平行 panel 加分流句(五問只留給正確性席)
  WHY:[2026-09-29 [[Projects/代碼審前後端角色鏡頭_計劃]]]範本 §3 代碼審派工詞加第 5 點角色鏡頭與 `LUMOS-ROLE-CARDS: on` 標記行,卡片內容不複製進範本(範本不知道改到哪一邊,只能由程式看改動決定);§7 分流句比照資料狀態五問,標記只留給正確性席,§7.6/§7.8 不放(有守衛測試)
  WHY:合約審計第 3 問的反例分三種去向(局部退化殺得掉=預設、補測試到 killed;局部退化殺不掉、繞過設計=記殘留,要第二個獨立代理同意、同一反例只准問一次(方便不是保證,把關在新增殘留的推送要過高風險代碼審);編排者只能往嚴改分類;三輪上限後攤人裁),寫在 reference.md 五問段;防應試化的定期無表抽考照舊、不帶這套分類,比較兩邊結論時「帶殘留通過」當「不合格」看 [出處:[[Projects/審查收斂規則_計劃]]] [因:有了殘留這條出口,有表的一邊會系統性比無表寬,要照原口徑量落差才看得出儀式化] [test:t_reference_audit_q3_rules]
  WHY:設計審手冊〈修前先查世界〉加一句:折入新增或改動了機制,同一次在計劃〈依據來源〉補或改那一列,出處可以引這一節的網址(代碼審手冊同一句);〈先查世界〉記查證過程,〈依據來源〉表記每個機制現在的依據 [出處:[[Projects/計劃依據來源必填_計劃]] 範圍 5] [因:使用者要開發過程中冒出的機制依據最後都補回計劃]
  WHY:seat-check 讀每席材料:派工單形狀與 loop status --roster 共用 _dispatch_seat_elems(seats 陣列優先於頂層 auditor、頂層陣列、扁平物件),報告檔名完全等於 <round>-<席名>(seat、auditor、id 三欄各算一次)或 --seat 挑恰好一席,挑不到而有席列了材料 rc2;材料相對路徑先目前目錄、再派工單目錄;有一份讀不到就不判出界;roster 依形狀種類對扁平而沒有 auditor 的派工單照舊跳過(不算無名席);挑不到席用專屬例外;共用形狀函式只切形狀,頂層有 auditor 而 seats 空或不是陣列照主線整份算一席是 roster 那側的規則(seat-check 照回 rc2);含孤立代理字元的路徑照收,外來字串不逐欄位跳脫、在三個寫出點統一編碼(--json 與 --ledger 用既有 _json_text_escaped 單行輸出、中文照原樣,文字整行 _kill_esc(hidden, wide));材料先判一般檔(FIFO 當讀不到);超深巢狀派工單當壞損 [出處:[[Projects/實驗回饋小修第二批_計劃]] 範圍 2;代碼審 r1] [因:卷證派工單九成是 seats 陣列,原本只讀最外層 materials、每次回 vacuous 看起來像通過;讀不到的材料判出界會寫假的越界帳] [不選:後綴比對(席名是另一席名的後綴、複審報告沿用原席名加字尾都會挑錯席);只照派工單目錄解(卷證多數寫成 repo 相對路徑)] [test:t_seat_check_reads_seats_array] [test:t_seat_check_seats_unmatched_rc2] [test:t_seat_check_unreadable_materials_no_oos]
  PITFALL:seat-check 讀材料時自己寫「絕對路徑照用、相對接目錄」的判斷,違反只准在 _under_root 寫這種判斷的共用函式守衛,主線 CI 才翻紅 [出處:2026-12-01 主線 CI(PR #245 合併後第 1、2 份)] [根因:補小工具前沒先搜既有的 _under_root] [修法:兩個候選都走 _under_root 再去重] [test:t_nogo_shared_helpers_used]
  SEE:[[Systems/規格閘]] [[Projects/條款回指範圍_計劃]]
  WHY:[2026-12-05 [[Projects/規格閘四個卡點修補_計劃]] 範圍 4]設計審手冊先判門段「規格閘要在實作前跑」補「派實作代理時,範本 §5 已含這個停點」,「新檔換成空殼」後面補空殼的回傳值要避開每一條的預期值 [出處:議題 [[Issues/規格閘先紅證據的補跑說明太繞]]] [因:實驗裡實作代理漏了這個停點;空殼回 0 剛好等於預期而綠] [test:t_sgfix_impl_template_has_spec_gate_stop];同一次把 templates.md(家是 [[Systems/每輪修補差異派工]])§5 實作派工範本第 1 點的 TDD 改成「先寫測試 → 跑 lumos spec-gate <計劃>,風險低要看到新行為各自紅並留下留痕(擋下就照它印的改,不要先寫實作)→ 實作 → 綠」,「測試品質先讀」那句保留(實驗裡實作代理照 TDD 做卻沒停下跑規格閘,事後補跑約 3.4 分鐘、7.8 萬 token;子代理只讀派工詞)
  SEE:[[Projects/審查發現收成檢查規則_計劃]] [[Systems/審查發現收成規則]]
decisions:
  - content: 收斂判準 K=2(連 2 輪 caught 且 severity∈{clean,minor}),寫進 spec 本體與 loop_status --need 預設;漏抓(missed)仍是一筆 record、仍算進 cap,判決不採信但不消失
    id: d1
    context: design-loop r2 canary 護審計揪出真 BLOCKER:K=2 未敘明於 spec 本體;MAJOR:「作廢」vs「算進 cap」矛盾——漏抓那輪到底算不算一輪定義不一致
    why_chosen: 「輪」「cap」「連續漏抓」全以 canary-log 記錄為準才定義一致,不存在「不記錄的 inline 重跑」;K=2 讓收斂=連 2 輪醒著的審計員沒找到 blocker/major,可觀測且有摩擦
    decided: 2026-06-19
    valid: true
  - content: canary 類型由輪序 N 決定 type=清單[(N−1) mod 4](a 壞§ref／b 未定義旗標／c 未定義欄位／d 未定義產物),無需 state 欄;missed 重跑時 N 已+1 故自動換新類型
    id: d2
    context: design-loop r2 MAJOR:rotation 無 state——若 type 要記憶/查 log 的 type 欄,植入者得自管狀態、易錯且不可審
    why_chosen: 由 N 機械推導 a→b→c→d→a 輪替,免狀態、可從 loop_status 輪歷史重現;canary 校準鐵則=「認真審抓得到但不一眼看穿」(太細不公平、太明顯訊號弱)
    decided: 2026-06-19
    valid: true
  - content: 加辯方 refute 階段(對 ≥major 每條 finding 派獨立 opus、不傳審計結論、強制 file:line 反證才能降),該輪 severity 取辯方裁決後存活 findings 的機械 max,取代編排者自剝誤判
    id: d3
    context: finding-refute 後續 spec(3 輪自動收斂):原 step4「編排者自剝審計員誤判」是沒閉合的迴歸、會放水;canary 防假陰性,但假陽性(審計員過度報警)無對稱守衛
    why_chosen: 辯方=canary 的對稱面(canary 防假陰性/防審計員放水,辯方防假陽性/防過度嚴重度);效力來源是「方向相反的對抗」+ 強制帶 code 證據,而非 code 證據本身;業務層假陽性留人裁
    decided: 2026-06-24
    valid: true
  - content: design-loop 定位裁定=抬 spec 質量,非保 spec 正確——一輪 panel 抓便宜的(矛盾/未定義詞/缺失敗路徑)就放行;正確性歸下游 code review+測試+驗證,漏網進逃逸帳。前置加重一律拒:日報 2026-07-18 提的『保留題接閘』(收斂前抽歷史考卷考審計員)拒收,理由=①信任階梯反面論證:spec 階段只有最弱驗證手段(純文字+LLM 判官),重壓在信號最弱處不划算 ②自家實證:自相矛盾測試 spec 撐過 6 輪散文審、實作真測一次現形;test-layers 跳 design-loop 走 TDD,真 bug 全在 code-loop 抓到零代價 ③導入成本:前端壓太重難導入,違反北極星(讓正常改動變快)。保留題想法降級留離線 replay 校準(不進閘不擋人);『收斂前真跑綁定測試』挪 code-loop/驗證側
    id: d4
    context: 使用者裁定:design-loop 本意是提高 spec 質量而非強求完全正確,正確性靠後續 code review 和驗證環節;琢磨太多 spec 問題會難導入(前端花太多時間)。適逢日報 2026-07-18 建議往 spec 收斂閘加保留題,需明確拒收防自主 loop 撿走重做
    why_chosen: 與既有方向同線(三輪壓縮/pre-flight 排乾/辯方路由全是在砍 spec 階段成本);逃逸帳架構本就承認 spec 不完美由下游接;錢花在驗證信號最強處(code 階段有真測試)
    decided: 2026-07-18
    valid: true
  - content: spec 品質經濟學(d4 續章)——目標=成本平衡的品質提升,非精確度漸近線。四原則:①缺陷分層定價:每類缺陷在最便宜層抓——清單型(未定義詞/斷引用)→pre-flight 機械預掃;撞自家現實型(與既有機制/決策衝突)→圖譜接地(impact/contracts);語意矛盾型→一輪廣度 panel(sonnet 夠);深層設計錯→下游執行接地(真測/code-loop,單位準度最高)。不在貴層重複買便宜層能抓的、不在抓不到的層硬砸(自證:自相矛盾 spec 撐 6 輪散文審真測一次現形;codestage 3 blocker 全是撞自家現實型) ②邊際遞減止損:首輪抓大宗(replay 實證:單席首輪廣度驚人,多輪價值在折入迴歸),預設一輪抓便宜就走 ③反偏誤多樣性排序:執行接地>機械查>異家族 LLM>同家族多取樣——信號種類多樣性>家族多樣性(AI 偏誤 universal,交叉審計買的是同門盲點保險非完美) ④精確本身有成本:寫作+審查+漂移面(本週九處漂移即證),「標記不確定(NEEDS CLARIFICATION/範圍刀/誠實天花板)」比「消滅不確定」便宜。逃逸帳=調價器:哪類缺陷漏到哪層的帳回饋抓取層調整,先攢帳後調參
    id: d5
    context: 使用者裁定:論文傾向 spec 精確度軍備競賽(判官更強/審更多輪);但 AI 偏誤 universal 非特定家族,交叉審計也不會有 100% 完美 spec——目標應放在高效、成本最平衡地提高 spec 品質。適逢 2026-07-20 日報判官可靠度專題,需明確此教義防日報/自主 loop 端出精確度最大化提案
    why_chosen: 三自家實證支撐(6輪漏抓/replay首輪廣度/codestage blocker 型態分佈);與 d4 抬質量定位、北極星(正常改動變快)、逃逸帳架構完全同線;分層定價讓每塊錢花在該類缺陷最便宜的抓取層
    decided: 2026-07-20
    valid: true
  - content: code-loop 正確性鏡頭派工措辭升級(2026-08-28):名詞清單(bug/邊界/資源/例外/冪等/併發)改成帶例子的問句+明講排除(風格與架構歸架構對齊席)+借 Meta 半形式推理免費半截『每個可疑處挑一個具體輸入把執行走一遍、別用變數名字猜』。改 templates.md §3 + code-loop reference 兩處摘要;設計審 reviewer 的實務隱患鏡頭本已 Socratic 不動
    id: d6
    context: 先問世界(WebSearch 2026-08):業界最佳實踐兩獨立來源(awesome-reviewers『規則+為什麼+例子』、Cloudflare/DEV『告訴它忽略什麼最值錢』)逐字對上我們自己的架構對齊席(§7.6,2026-08-22 Enzo 下令寫)——它就是範本;最弱的正確性鏡頭反而是名詞清單=業界公認 anti-pattern(『review 這段』→表面觀察)。Meta 半形式推理(前提→追執行路徑→只用可查證證據)真實 patch 用 Opus-4.5 達 93%(vs 86% 無結構)
    why_chosen: 只抄便宜半截(改措辭、零額外 token):把架構席的『規則+例子+排除』形狀套到正確性鏡頭,加 Meta 的『追一個具體案例別用名字猜』(這句本身不加成本)。★Meta 完整技法多燒 2.8× token,撞本專案『審計前置加重一律拒』教義(見 [[Systems/autonomous-iteration-loop]]),故刻意不鋪到每一初審席;貴的『逐 finding 追執行路徑正式憑證』留給 blocker 級或辯方階段(辯方本就深查證)當日後選項,不在本次★。我們的『file:line+grep/Read 真代碼才算數』已是 Meta『只用可查證證據』的一半
    decided: 2026-08-28
    valid: true
  - content: 席位立場與輸出格式(A+C)落地 §7.7(2026-08-29):多席 panel 每席在鏡頭外加立場+預設姿態(七個鏡頭各一);敘述每條 ≤3 句不准模稜兩可(結構欄位不計)。三條硬性配套=預設姿態不放寬證據要求(抑噪紀律逐字保留)/問句是每輪改述的範例池不逐字貼(防應試化)/單席通才不套立場(避免偏食盲區)。B 模型偏見配角色不做
    id: d7
    context: 承 d6(鏡頭措辭升級)再前一步;單源=[[Projects/席位人格化_計劃]] d1(Enzo 裁 A+C)。世界背書:對抗式審查生效三條件 (a)席位夠不一樣 (b)批評扣事實 (c)裁判獎勵可查證——(b)(c) 早有,(a) 原本只做到換鏡頭文字
    why_chosen: 零額外 token、與禁互辯/抑噪/前置加重一律拒全相容;只取差異化不取互相攻擊到共識(諂媚從眾 85.5%、oracle gap 32.3pp、第三輪 23.9% 一致錯誤)。實作用單一新節 §7.7 + 三處指標,不改動每個模板(改動面最小、漂移面最小)
    decided: 2026-08-29
    valid: false
    superseded_by: Systems/design-loop.md#d10
    ended: 2026-09-25
  - content: 圖譜鏡頭擴到每一席(2026-08-29):code-loop 派工時,impact 的固定席(帶硬合約或出過事故的節點)★逐條貼進每一席派工詞★、固定席必答;不再只給架構對齊席,也不採「給 manifest 路徑讓審查員自己讀」。派工詞附兩個填寫雷:①來源是 governance/review-reports/** 凍結快照 patch 的節點要剔掉(審計證物、故意埋 bug,impact 沒排除會頂到滿分)②「還有 N 篇」會少報(非固定席上游已截成 8,真數在 meta.free_total)
    id: d8
    context: "[[Projects/impact鏡頭機械化_計劃]] 兩輪設計審停案後留下的正途:工具層沒有機械強制點(派工在 agent 呼叫裡,無 hook 攔得到),但派工模板層可行——架構對齊席 §7.6 早有一格內插固定席,是今天唯一真在消費圖譜節點的派工路徑;其餘席沒有。實帳:code 迴圈派工單提到 impact 的僅個位數"
    why_chosen: 紀律點從「多跑一道指令」移到「我正在寫的那份派工詞」——後者難跳過得多(填不出那格就交不出派工單)。貼內容而非給路徑:①r2 實測收貨檢查只比檔名字串,給路徑無法驗也易假綠②架構對齊席既有形態就是內插,對齊既有唯一可運作路徑。兩個填寫雷是 r2 邊界席實跑審出的 impact 既有缺陷,不修但要讓填的人知道
    decided: 2026-08-29
    valid: true
  - content: d8 量詞修正(Enzo 2026-09-01 委任裁):code 迴圈固定席以落成核對 capped 節錄為準——上限內貼內容必答、超出列名不必答;證據=爆炸半徑案 M-3 實測固定席 31 篇無上限、規則上線後 0 執行的結構因;design 迴圈維持原樣(pinned 集小)
    id: d9
    decided: 2026-09-01
    valid: true
  - content: 席位立場與輸出格式 §7.7 修訂(2026-09-25):多席 panel 每席在鏡頭外加立場+預設姿態照舊(七個鏡頭各一、三條硬性配套照舊);輸出格式拿掉句數上限,改成敘述只寫到讀的人能重現問題為止(哪個輸入、走到哪一段、壞在哪),不准模稜兩可照留(判不準標 ⚠)
    id: d10
    context: 單源=[[Projects/席位人格化_計劃]] d2(Enzo 2026-09-25 裁拿掉句數上限);取代本篇 2026-08-29 那條 A+C 落地決策
    why_chosen: 數字上限與同一份範本「講清楚哪個輸入走到哪一行」的要求互相拉扯;抑噪靠逐字引句、refcheck、不准模稜兩可,不靠句數
    decided: 2026-09-25
    valid: true
  - content: 外家席改成條件席、預設不派:編制表六組的外家 finder/否決席都從 required-fail-closed / note-if-absent 改成 conditional;code/high 原外家 finder 的名額由同門鏡頭5 補,寬度維持 5;設計審與代碼審的辯方預設同門,要另一家視角時才派 Codex。取代 2026-07-18 S5「辯方預設 Codex、high 雙外家席」。
    id: d11
    context: 外家(Codex)每次高風險審查都要派兩席,額度與成本是額外負擔;使用者不想之後都花這筆成本
    why_chosen: 使用者裁定改成可選、預設不派,空出的找問題席由 Claude 補上(保持並行寬度與審查廣度);另一家視角留作需要時的選項。代價:收斂結論只代表同一家模型的視角,同門共同盲點的風險變高
    decided: 2026-09-30
    valid: true
  - content: 外家席沒派時,處置閘維持不印「單家族」提醒(延續 d11 實作時測試釘住的行為);「收斂結論寫成單家族視角下未發現」只靠守則,代碼審手冊兩處已改成實際行為
    id: d12
    context: "2026-10-11 世界解重新註解核對:代碼審手冊寫處置閘會轉述單家族,程式與測試卻刻意不印,兩份規格矛盾"
    why_chosen: Enzo 2026-10-12 裁定照現狀不印、只改手冊;外家預設不派,若每輪都印會變成噪音
    decided: 2026-10-12
    valid: true
  - content: 外家(Codex)在所有審查位置都預設不派:找問題席、辯方、重要判決三次多數決裡的跨家族那一次,都改成要另一家視角時才派;沒派時多數決照跑,但在 note 註明只壓隨機變異、不壓同門共同盲點
    id: d13
    context: d11 把外家席與辯方改成條件派,但手冊的三次多數決規則仍寫至少一次用 Codex、設計審範本編制仍寫至少一席外家預設 Codex,兩處 d11 沒明講,文件各說各話
    why_chosen: 使用者 2026-10-13 裁:Codex 預設不加入外家,要省成本;程式的編制表 2026-09-30 起已把外家標成條件席,這條把剩下的文件位置一次對齊
    decided: 2026-10-13
    valid: true
about_code:
  - scripts/lumos
aliases:
  - 處置閘
  - disposal gate
  - 設計審查迴圈
  - loop status --disposal
---
# design-loop

`skills/lumos-design-loop/SKILL.md` —— **canary-護的設計審計 loop**,進實作前的硬閘。對齊 lumos 治理的 loop-engineering 方向:讓「每個計畫都先進 loop 打磨、再進最終實作」成為標準路徑。

## 源起
日報 2026-06-18 gap:「內迴圈派 Sonnet 當審計員,卻從沒檢查它這一輪到底有沒有在認真抓。」suggestion 借 Codex『驗收要比迴圈本身可靠』:每輪審計先偷塞一個已知假錯(canary),看審計員抓不抓得到,抓不到代表這輪審計失靈、回報的「乾淨」作廢重跑。此 gap 直接催生 Component A(`canary record` 原語)與 Component B(本 skill,把 canary-護的對抗審計 loop 編排成標準路徑)。

## 定位:Component A / B 分工
- **Component A**(`docs/design/2026-06-19-convergence-recording.md`(唯讀歷史)):lumos 出**原語** —— `lumos canary record --loop/--severity`(寫 `.canary-log.jsonl`)+ `lumos loop status --need`(讀 log 算收斂)。有 `test_lumos.py` 覆蓋。
- **Component B**(本節點 = 本 skill):Claude 的**編排層** —— 用 Agent tool 派審計員、判讀、修 spec。**lumos 不 spawn agent**;Claude 照 SKILL.md 跑程序。

> **⛔ 下面三節(程序/收斂演算法/護欄)是 2026-08-14 前的舊制歷史**(植 canary、record caught|missed、K-streak)——**現行做法看上方 KEY**:08-14 canary 停用改 `record none`、08-25 起散文審一律處置閘 `--disposal`(d5)、08-27 摩擦兩修。自足審計 2026-08-30 抓到本篇「KEY 新、正文舊」同篇打架,保留舊文當歷史、以此告示斷開。

## 每一輪的程序(SKILL.md §「每一輪」)
1. 複製 `docs/design/<id>.md` → `/tmp/<id>-rN.md`;**N = `lumos loop status <id>` 已有輪數 + 1**(不靠記憶)。
2. 植 1 個 **canary**(additive、只進工作副本、**真檔永不含**):類型由 N 機械決定 `清單[(N−1) mod 4]`(a 壞§ref／b 未定義旗標／c 未定義欄位／d 未定義產物),嵌唯一 token 定位。
3. 派**乾淨審計員**(Agent tool、`model: sonnet`、不告知有 canary、refute framing 逐節找洞)。連 2 次 missed 後升 opus。
4. **判讀**:① canary 是否被清楚且正確點出性質(光 token 出現不算);② 排掉 canary 後最嚴重真 finding(clean/minor/major/blocker);③ **辯方路由**(2026-07-16 M1:機械證實/多席一致直接折入,僅低共識才派獨立 opus 構造 file:line 反證);④ 該輪 severity = 辯方裁決後存活 findings 的機械 max。
5. `lumos canary record caught|missed --loop <id> --severity <存活max> --auditor <model> --note "r<N> type=<a-d> …"`。
6. **漏抓** → 判決不採信、**不折** findings、直接下一輪(仍是一筆 missed record、仍算 cap、自動換 canary 類型 + framing 加碼)。
7. **抓到** → 只折辯方存活的真 finding 進 `docs/design/<id>.md`;**commit 前 `grep -c '<canary token>' docs/design/<id>.md` 必須為 0** 再 commit。
8. `lumos loop status <id> --need 2` → exit 0 出 loop;exit 1 → 回 step 1。

## 收斂演算法(Component A `cmd_loop_status`)
讀 `.canary-log.jsonl` 的 **append 序**(不 ts-sort:ts 只到秒、同秒並列),篩 `loop==id`。tail-K 滑動窗:`converged = len(rounds)≥need 且 last-K 筆皆 good`,`good = kind==caught 且 severity∈{clean,minor}`。missed/缺 severity 視同未收斂。exit 0=CONVERGED／1=未收斂(含無記錄)／2=真錯誤。

WHY:處置閘的即時判定只留一支吃已讀好帳列的入口 `_disposal_judge`;`loop status --disposal`、`loop next` 的代問、規格閘推送前的 -std 出口都叫它,不准在行程裡重導輸出代叫 `cmd_loop_status` 的處置閘;凍結與回放(帶 spec_sha_override、result_out、retro_skip)另走 `_loop_status_disposal`,不在這條規則內(代碼審 r9 架2:之前寫「唯一入口」說過頭)。三處都把讀帳讀不懂的行號交給它、一樣 fail-closed(代碼審 r9 正2:推送前之前沒傳);呼叫端已讀好治理帳人裁紀錄時照 `events=`/`gov_err=` 傳進來,跟 `_cap_retro_status` 同一種傳法(代碼審 r10 架4) [出處:代碼審 code-規格閘不做節 r8 架構對齊、資源、正確性三席] [因:兩份代叫樣板各自整本重讀審查帳(推送前已經讀好一次);推送前那份還因此換成 cmd_loop_status 的讀帳規則——超深巢狀與不是物件的行帶堆疊崩、原字串比編號查不到 NFD 記的帳、整份計劃雜湊擋掉實作後的誠實寫回] [不選:推送前照舊代叫 cmd_loop_status 只多接幾種例外(讀帳規則與比對範圍仍是另一套,下一輪同族再爆)] [代價:loop next 的處置閘代問仍讀第二次帳(它第一次讀走審查輪那一族、不記讀不懂的行號,處置閘要那些行號 fail-closed),但已是逐行讀] [test:t_disposal_judge_shared] [test:t_prepush_nogo_std_reads_ledger_once] [test:t_prepush_nogo_std_truncated_major_fail_closed]

## 護欄與誠實天花板(SKILL.md)
- **連 2 次漏抓**(canary-log 最近 2 筆都 missed;中間一筆 caught 即重置)→ 升級:sonnet→opus +(soft、人工)切小 spec 各自開 loop。
- **max cap = 6 筆 record**:到頂未收斂 → 停、攤給人、記「達 cap 未收斂」,別無限燒。
- **硬閘是紀律非技術鎖**:lumos 擋不住「不跑就實作」(同 pre-commit `--no-verify` 後門),靠 Claude 記得調用 + 誠實 + cap/留痕事後可查。**trivial 改動**(typo/一行/純機械)可跳,但寫一句為什麼跳。
- **誠實天花板**(收斂後務必向人提醒):① 完整性 —— 收斂只證「連 2 輪醒著的審計員沒找到 blocker/major」,不證沒更深問題;② 整合性 —— canary-caught／誤判判定由植入者自判;severity ★2026-08-26 起有寫側機械驗證(低報拒帳,擋疏忽不擋共謀,詳 [[Systems/loop-convergence-recording]])★,其餘仍無外部檢查,是**沒閉合的迴歸**,loop 是可觀測+摩擦+地板,**不是 oracle**。

- **鏡頭措辭升級未量測**(2026-08-28,d6):正確性鏡頭改帶例子的問句+「挑具體輸入走一遍」後,實際有沒有讓審查挖得更深**沒做 A/B**——措辭改動天生難單元測。回頭看條件:下次有兩個以上真 loop 跑過新鏡頭後,人抽看 findings 有沒有比舊名詞清單版更具體(附得出「哪個輸入走到哪行」);若無感、或反而變囉嗦,退回或再調。Meta 完整技法(逐 finding 追執行路徑)的 2.8× 成本效益也只有論文數,本專案未實測。
- ✅ 2026-09-06 抽看完畢:**一個指標明顯上升、兩個沒動,而且變囉嗦了;結論=沒證據說有效,也沒證據說無效**。細節:
  - 量法:每條發現都必附引句,所以用引句當錨點,看它前後各幾行裡有沒有「實際跑過的痕跡」。三個代理指標——①帶「實測/重現/實跑」這類動詞 ②帶具體的檔案:行號 ③帶「輸入→結果」對照。日期用版控裡的加入日,不用檔案時間(我今天動過一些報告檔,檔案時間不可信)。
  - 樣本:改版前 374 份報告 / 1503 條發現;改版後 100 份 / 218 條。**改版後樣本小很多,結論強度有限。**
  - 結果:實測動詞 30%→47%(明顯上升);檔案:行號 50%→44%(略降);輸入→結果對照 42%→43%(沒動)。
  - **噪音變多了**:平均每條發現從 990 字漲到 1493 字(+51%),每份報告 4566→5010 字。**上升的那個指標是拿長度換來的,不是純賺。**
  - ★這不是 A/B★:兩邊的迴圈題材不同(改版後代碼審佔比較高),沒有控制變因;原文說的「措辭改動天生難單元測」仍然成立。所以不宣稱有效,也不退回——留著,等下面那個更硬的條件。
- REVISIT:2026-11-12 若「每條發現字數」再往上走(>1800 字/條)或實測動詞比例回落到 35% 以下,就退回舊鏡頭措辭並記一筆(2026-10-12 延期:到期時沒人量,換口徑粗量代碼審動詞比例剛好壓在35%,要照原口徑重量再裁)

## 已知限制(v1 YAGNI)
- 不做:lumos spawn agent、圖譜自足性審計 loop(v1 只設計/spec)、自動 canary 生成、改 brainstorming/writing-plans skill 本體。
- 三重自判(canary 抓到沒／severity／誤判)根本上不 tamper-proof;辯方 refute 收窄了假陽性那一面、canary 收窄假陰性那一面,但都不是 oracle。

## 相關
- 設計稿(B):`docs/design/2026-06-19-design-loop-skill.md`(design-loop 收斂,5 輪、0 漏抓,severity 單調 blocker→blocker→major→minor→clean)。
- 設計稿(A 原語):`docs/design/2026-06-19-convergence-recording.md`(唯讀歷史)。
- 設計稿(辯方 refute 後續):`docs/design/` finding-refute(3 輪自動收斂)。
- 實作落點:`skills/lumos-design-loop/SKILL.md`(B);`scripts/lumos` `cmd_canary` + `cmd_loop_status`(A 原語)。
- 衍生:`docs/superpowers/plans/2026-06-20-autonomous-iteration-loop.md`(自主迭代 loop 跨輪 headless 跑 design-loop)。

WHY:席位對帳先把派工單的資料形態與路徑編碼錯誤分開，避免 traceback 被誤當成審查內容越界；合法材料仍只觀測，脈絡寫回本節點既有收貨三道範圍，不擴張圖譜 read 原語責任 [出處:2026-10-06 seat-input-validation 設計審 r1、真CLI反例與原S1規格] [因:排除錯材料引起的錯誤診斷，保留既有觀測分工]
## 同一入口的測試不一定同名（2026-10-06）

PITFALL: 改canary載體入口後，只跑名稱含canary的測試，會漏掉透過共用helper或讀側場景進入同一入口的fix_check、panel退場及disposal讀側測試；本案原子集222/2、首次未完成分片2與4、重啟分片7與11的原紅收據為出處。相關子集規劃需核對圖譜合約、共用helper及讀寫兩側；測試名稱不能當成覆蓋全部的證據。重現與防回歸入口：`t_fix_check_record_template`、`t_fix_check_recipe_rerun_note`、`t_disposal_gate_r1_panel_hardening`、`t_panel_probe_retired`；本次仍保留原有判準，沒有為了入口提早拒收而移除讀側舊帳防線。
REVISIT:2026-10-20 在載體入口後續十份真實修補收據，核對首審前選測試是否仍漏同族；若既有testmap穩定涵蓋全部案例，撤掉人工補列，不新造第二套測試映射。

WHY: 本案記帳入口及處置閘的現行說明落在本節點；停用的注意力探針仍留於 [[Systems/canary-audit]]，不因本次改善重啟協議。來源為本案推送home閘與canary-audit的既有停用決策；本篇管轄 `scripts/lumos` 的處置記帳讀寫。

## 負數計數的追加前重驗（2026-10-06）

PITFALL:數量參數以整數轉換不等於有效數量；前案固定來源的真實CLI把-1成功追加後，處置閘再判有發現卻無處置帳，合法0的同材兩席則通過。出處為 [[Projects/負數發現計數在追加前拒收_計劃]] 的最小對照卷證；歷史重現入口 `t_canary_negative_findings_rejected` 的34條版本（測試SHA2cefe1f7、red-source-bind-final收據）在未修CLI84d013c時14通過/20失敗，包含種子帳逐位元不變及首筆不建帳。設計順序折入後擴成38條（測試SHAcc6d8390、red-after-order-fold收據），同未修CLI為16通過/22失敗；兩份原紅各綁自身測試版本，不覆寫成同一數字。目前新CLI52c9c4d7的472條相關綠燈另見 [[Verification/2026-10-06_負數發現計數拒收驗證]]，完整分片與终審的最新實際收據見同篇驗證，CI各依該篇有效範圍；不宣稱真實審查輪數下降。
REVISIT:2026-10-20 在canary寫入與本案卷證入口查十份真實收據，區分輸入錯誤與修復回歸；共用數量守衛若接管全部入口，撤掉局部分支。

WHY:負數數量在報告驗證前拒收，沿用現有非負成本欄的stderr/rc2形狀，沒有另造解析器；出處 [[Projects/負數發現計數在追加前拒收_計劃]] 的六席首輪及resources-F1順序折入。成功canary帳不追加，治理拒收telemetry按原約定；實驗紅燈仍原樣留存，驗證結果另立紀錄，不把輸入錯誤當修補回歸。

## 載體快照編碼的獨立輸入契約（2026-10-06）

PITFALL: 前案有效UTF8範圍之外的快照解碼例外會被當成程式故障，雖不追加錯帳，仍需另定可修正的拒收訊息。出處 [[Projects/載體快照非法編碼受控拒收_計劃]] 的雙来源最小對照、前案preflight探針與 [[Issues/主程式讀取路徑漏接UnicodeDecodeError]]；防回歸入口 t_canary_carrier_invalid_snapshot_encoding，初版34條20/14原紅各綁SHA。本段為實作前紀錄：當時只驗證候選、尚未修改生產；後續狀態須讀該計劃的最新收貨與Verification。
WHY: 沿用既有quote-check及報告入口的特定解碼錯誤處理，維持strict與原bytes指紋；不把replace後文字當證據、不擴成全repo掃除或改非載體政策。出處同計劃的官方Python文檔及獨立唯讀既有方案查證。
REVISIT:2026-10-20 依[[Projects/載體快照非法編碼受控拒收_計劃]]「真實收據入口與限制」人工JSON格式，從本案卷證real-input-receipts入口核對十份編碼/I/O拒收與配對恢復紀錄；測試及注入不计數，未新增自動收集器，不足十份就記實際數，再判斷是否較少重記。

PITFALL:[2026-10-06 快照拒收設計R1 logic-F1]驗句讀取遇一次性I/O失敗後若只清空結果，稍後rawhash讀取恢復會把未驗材料追加，處置閘才quote FAIL而需重記。來源本案R1原報與非法UTF8/不錨對照；防回歸t_canary_carrier_snapshot_io_recovery_rejected，普通/-O首筆及已有帳控制；未知解析RuntimeError另由t_canary_carrier_invalid_snapshot_encoding控制，不用廣捕捉掩蓋。


PITFALL:2026-10-06 R2故障注入把_quote_rows改為OSError，會被快照讀取try誤報成材料讀不到；原報major，辯方判minor診斷錯誤，原報保持。只讓read/decode留在try，parser在外呼叫；成功帳不可因未知parser例外追加。出處：R2 alignment-F1、state-defender及parser48/2→50/0；防回歸t_canary_carrier_invalid_snapshot_encoding同時保留RuntimeError與OSError普通/-O控制。

WHY:計劃在別的工作樹時,手冊第 1 步的工作副本與指紋改用 spec-freeze 寫出的快照,派工單記 `spec_commit` [出處:代碼審 code-派工鏡頭可指定目標repo r1 合約席] [因:第 2 步修過真檔後,工作副本、快照、指紋三者會各是一個版本,席位引到修前的句子在快照上錨不到;撤除條件與回頭檢查數的就是派工單的 `spec_commit`,手冊主入口沒寫就會數到 0] [不選:只寫在 reference.md]

## 工具鏈本 repo 的鏡頭範圍只改代碼審(2026-10-15)

WHY:工具鏈本 repo 的代碼審把資安席收窄到三類、原併發與資源席改成資源鏡頭,設計審不跟著收窄——§1 審計員第 5 點的併發題與 §7 設計審 panel 的資源併發席照舊;範本 §7、§7.7 是兩種審查共用的段落,這次補進去的句子都寫明只限代碼審 [出處:[[Projects/工具鏈代碼審資安與資源鏡頭範圍_計劃]] d1;規則在 [[Systems/pitfalls-code-loop]] d8] [因:使用者原話只講代碼審;先讓代碼審新範圍跑一季,有實際數字再議設計審] [test:t_templates_toolchain_resource_lens]

## 首輪先排乾再凍結的提醒(2026-10-15,[[Projects/記帳與迴圈工具小修_計劃]] 第 9 節)

WHY:設計審 `loop next` 在派工階段印「先排乾再 spec-freeze、才派工」,第一輪多一句先跑前掃;`spec-freeze --out` 撞到內容不同的既有快照照舊拒絕,訊息多半句「還沒派給任何席就可以刪掉重凍」[出處:前端示範先凍了快照才做前掃修補,要 git rm 舊快照才能重凍] [因:手冊有順序、工具沒提醒] [test:t_loop_next_design_first_round_freeze_order]

## 前端補充與網頁前端資安類(2026-10-15,[[Projects/前端知識與風險詞_計劃]] 做法 4–5)

- templates.md §7.7〈前端補充〉:被審計劃要改前端檔時(看 lands_in 與要改的檔,不看正文提不提前端),席位照 A 表原立場再加問前端一句,語意規格、每輪改述;§1 審查要求第 5 點多一個指到它的填空。綁的測試 `t_templates_frontend_lens_supplement`。
- templates.md §7.8〈網頁前端類〉(XSS、CSRF、開放式轉址、CSP、storage 權杖、postMessage、第三方腳本、開發代理):被審改動含網頁前端檔時接在〈消費專案六類〉後面貼;逐類清單填空行與填法說明段都寫了這一句,圍欄另有 infra- 題的選配材料行。〈消費專案六類〉逐字不動。綁的測試 `t_templates_security_web_frontend_class`、`t_templates_security_fill_line_mentions_web_class`。
- templates.md 的家是 [[Systems/每輪修補差異派工]],但那篇的負責範圍是修補差異材料,這兩段的說明寫在設計審流程這篇。
