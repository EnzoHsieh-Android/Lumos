---
type: system
status: done
created: 2026-07-04
updated: 2026-12-31
self_audit: gpt-5.6-sol/2026-10-03
about_code_stamp: batch-2026-08-23/2026-08-23/a57f70871fa9
tags:
  - type/system
  - status/done
  - risk/守衛面
  - scope/loop-engineering
verified_by:
  - "[[Verification/2026-07-04_pitfalls-code-loop]]"
  - "[[Verification/2026-07-05_code-loop必用守衛]]"
  - "[[Verification/2026-07-10_合約鏈補強234]]"
  - "[[Verification/2026-08-05_panel-K2與抽查落地]]"
  - "[[Verification/2026-08-14_canary協議停用none制落地]]"
  - "[[Verification/2026-08-21_L4交叉審計30節點清帳]]"
  - "[[Verification/2026-09-11_代碼審資安席落地]]"
  - "[[Verification/2026-09-11_全報vs抑噪試點]]"
  - "[[Verification/2026-09-29_代碼審資料狀態鏡頭]]"
  - "[[Verification/2026-09-29_前端卡小實驗]]"
  - "[[Verification/2026-10-03_代碼審修復穩定性試行落地]]"
  - "[[Verification/2026-10-03_修復穩定性試行第1案]]"
  - "[[Verification/2026-10-04_代碼審收斂根因盤點]]"
  - "[[Verification/2026-10-04_代碼審改道生效驗證]]"
  - "[[Verification/2026-10-04_治理帳寫讀設計遭鎖競態擋下]]"
  - "[[Verification/2026-10-06_附件種子修復獨立驗收]]"
  - "[[Verification/2026-10-06_審查附件影響修復主線CI]]"
  - "[[Verification/2026-10-06_引用座標依實際換行_驗證]]"
  - "[[Verification/2026-10-06_引用座標修復主線CI]]"
  - "[[Verification/2026-10-06_異常派工單輸入驗證]]"
  - "[[Verification/2026-10-06_派工單輸入修復主線CI]]"
  - "[[Verification/2026-11-02_留痕驗過審查實作驗證]]"
  - "[[Verification/代碼審收尾順序首輪自我變異]]"
  - "[[Verification/2026-12-11_高風險改動要高風險審查留痕實作驗證]]"
  - "[[Verification/2026-12-24_資安檢查補三個缺口]]"
  - "[[Verification/合併請求查審查留痕重放與重演_2026-12-26]]"
  - "[[Verification/檢查變鬆要講出來_甲_2026-12-30]]"
summary: |-
  WHY:高風險代碼審的鏡頭5 通才照 Claude Code 官方 `/code-review` 的八角度審法看(範本 §7.9),仍用 Lumos 子代理跑 [出處:[[Projects/原生代碼審當通才席_計劃]];使用者 2026-10-14 裁] [因:要官方的審法,又要保住子代理的唯讀隔離、自寫引句與嚴重度規則] [不選:無頭跑官方工具再轉格式(設計審 r1 四席指出隔離變弱、第二套引句與等級規則、注入假等級行)] [代價:官方更新不會自動跟上,靠回頭條件定期比對] [test:t_templates_generalist_lens_section]
  WHY:[2026-10-07 [[Projects/合併進主線認合進來那側的留痕_計劃]]]推送檢查遇到合併提交時,審查留痕與表態在目標分支沒有或過期時,改認「合進來那一側」的紀錄:第一個母是推送範圍原始起點(2026-12-04 起推送前掛鉤另傳 --push-old 時改比推送前的遠端舊值)、第一個母是第二個母的祖先、合併結果只差簿記檔、紀錄從第二個母那棵樹的帳本讀、紀錄那個提交包含第一個母且之後只動簿記檔(不看分支名);判不了一律不認;2026-12-11 起分級 high 時那一側的通過紀錄還要拿得出 high 審查的證據,最新一筆拿不出而那一側自己的提交上有較早的 high 審查就補足([[Projects/高風險改動要高風險審查留痕_計劃]]) [出處:PR #28 合進主線後 CI 紅燈;設計審三輪,每條都是審查席實測打穿過的洞] [因:主線檢查只讀 branch=main 的紀錄,高風險合併請求一合進主線就紅] [不選:合併後在主線補記一筆(沒審過任何東西的紀錄)] [test:t_codeloop_check_merge_side_pass] [test:t_codeloop_check_merge_side_dispositions]
  PITFALL:[2026-09-28 筆記形狀擋全零修正的代碼審通才席]code-loop check --diff 的起點是 40 個 0(新分支首推)或本機找不到(force-push 後)時,原本原樣交給 pitfalls、它回 rc2、這裡走 fail-open 不擋;現在先照筆記形狀擋與每支檔有家共用的判法換成真的起點(頂端落後或等於主線頂端就沒有新東西;找不到主線時照它原本拿到空樹的做法、不截上線點);工具鏈 CI 的代碼審那步也改成原樣交前一版 [test:t_push_base_zero_or_missing]
  PITFALL:[2026-09-22 rtb-production-agent-demo 回報]★代碼審記帳漏帶凍結快照,原本要到問處置閘才爆★:既有規則只在「這條迴圈已經有一筆帶發現清單」之後才強制留痕,而代碼審的慣例是先記非載體席、再記載體席,第一席記帳時還沒定錨,漏帶 --snapshot 會安靜通過,之後以「資安席留痕對不上」這種看不出原因的訊息擋下,帳本又不能撤銷,只能整輪換編號重記。現在代碼審從第一筆起就寫側當場擋,訊息直接講缺哪個;設計審照舊用定錨規則。★「code 開頭卻不是 code-」這種看不出是哪一種審查的,照最嚴的當代碼審★——代碼審 r1 說這會誤擋 codestage 這類真的設計審,r2 說同檔三處既有呼叫點對這個灰色地帶一律從嚴、就是為了擋「取個 codeX 的編號就繞過」;兩輪方向相反,照既有慣例裁從嚴,而 r1 真正的傷(訊息硬說它是代碼審、誤導人去找不存在的凍結 patch)改用既有那幾處的說法老實講來解。從嚴的代價:走新處置閘的設計審本來也要帶這兩個所以沒差;★舊的 panel 型設計審從沒要求過★(codestage 那九筆就是),目前打不到只是因為更早那條「審查席一定要附 --report」先擋了,以後動那條規則或開補記舊帳的旁路時要重新想 [test:t_code_loop_record_requires_provenance_from_first_row]
  PITFALL:[2026-09-22 同上]★把本機提交壓成一個或 rebase 之後,表態與審查留痕都會失效,內容沒變也一樣★:兩者都只認「同一個提交、或是它的祖先且中間只動簿記檔」,壓過之後原本記的提交不再是祖先。原本擋下訊息只丟兩個 sha,看不出是自己剛壓的提交造成的;現在訊息會點出這個原因並給重來的兩條指令。順序上要先壓、再表態與留痕 [test:t_codeloop_record_invalid_after_squash_says_why]
  KEY:[代碼審 r1 折入 2026-09-16]★對不齊就不算分級,範圍原本訂太寬★——當初的理由是「真正擋新帶進來的告警的是推送前那道閘」,而那道閘★不跑★沒有帶檔清單佔位符的宣告(把它降級成只報不擋)。那種宣告如果分級這邊也放掉就兩邊都漏。現在每條發現會記下它是哪種宣告報的,降級只套在推送閘真的接得住的那種 [test:t_pitfalls_lint_gets_the_changed_files]
  KEY:[linter 那隻手 2026-09-16]算風險有兩隻手:自己的規則、和專案宣告的 linter。★linter 那隻手在 2026-09-16 之前從來沒真的檢查過任何一行★——指令裡「要檢查哪些檔」的佔位符沒被換成真檔名,原樣送給工具,工具回報「找不到檔」;而那條錯誤自己被當成一條發現、把分級撐成最高級。修法:換佔位符走共用那支、執行入口對沒換掉的佔位符 fail-closed(記成「這條沒跑」不是「乾淨」)、棧別辨識改用會看第一行 shebang 的那支(主程式沒有副檔名,在此之前對整道檢查隱形)。★修完量到的副作用與處置★:linter 真的讀檔之後,對不齊座標時(工作目錄不乾淨、或審比目前版本舊的範圍)會把改到的檔裡所有舊有問題全收進來——本 repo 實測 1446 條、分級必定最高級;對齊時只有 3 條且都落在新增行上。★對不齊時 linter 的發現照樣列出來但不參與分級★:分級問的是「這次改動有多危險」,對不齊時分不出哪條是這次帶進來的;真正擋「新帶進來的告警」的是推送前那道閘(比對兩份快照,跟對齊無關)。出身見 [[Issues/風險掃描的linter那隻手沒送檔進去]] [test:t_pitfalls_lint_gets_the_changed_files]
  KEY:★[2026-08-14]canary 協議停用(單源=[[Systems/canary-audit]] d5)★——植入/三道防污染/判定/missed 懲罰全停;輪記帳改 `canary record none`;panel 輪有效=記帳席≥2(Landmark r5「單席 caught<2 白跑」型不再發生);repro triage 觸發改「可疑席(引句錨不到/通用回應)」;落地驗證=[[Verification/2026-08-14_canary協議停用none制落地]]
  KEY:[2026-08-05]UI 層驗收慣例(MCP 接驗證層,Enzo 靈感;立慣例不綁案)——test-layers 宣告 layer 含「UI 驗收」的棧被 diff 命中時,終審驗收=agent 以 Playwright MCP(乾淨瀏覽器)/claude-in-chrome(真登入態)真開頁執行驗收條款,截圖+console 證據存 governance/review-reports/<loop-id>/ui-evidence/ 由 Verification 引用(哲學同 quote-check:證據可重放非口頭);起不了環境=明記未驗+原因不得靜默跳;Landmark .lumos/test-layers.json 已宣告 vue/html/js→UI 驗收、cs→dotnet test;首用=下一個天然帶 UI 面的工作(RSNO 暫緩,人裁);★Android 通道(2026-08-11,[[Projects/Android側UI測試綁圖譜工作流_計劃]])★=maestro MCP list_devices→inspect_screen→run,與 Playwright/chrome 並列;★前置:只准對「已標可自動且測試門店已確認」的 flow 自動跑★(否則會在真裝置真後端開真單),未達條件的 flow 一律僅手動、終審走 lumos code-loop skip --note 留痕;★截圖基準通道(2026-09-10,[[Projects/截圖基準驗收流程_計劃]])★=專案 .maestro/ 有 visual-check.sh 的畫面,終審跑 `.maestro/visual-check.sh <畫面> <證據目錄>` 代替「開頁看一眼」,退出 1 照抄它印的「相符率/門檻/diff 路徑」那行回報;agent 不動基準圖、不降門檻;沒有基準圖的畫面照舊
  KEY:[2026-08-05]pitfalls --diff 排除 governance/review-reports/ 路徑——歸檔證物(席報告/canary 快照 .patch)★故意★含 bug,當代碼掃=push 被自己的留痕擋下(C 慣例落地首推實錄);排除不外溢(收緊釘:同內容在該路徑外照掃) [test:t_pitfalls_diff_skips_review_report_artifacts]
  KEY:[2026-08-11]同型第二例——簿記帳也排除(_BOOKKEEPING_FILES/_DIR:治理帳/usage-log/ci-log/anchor-baseline/code-loop 留痕)。★自我餵食迴圈★:治理帳裡記的 skip 理由本身在描述「命中 open(...)」→掃自己的紀錄再次命中→再 skip→再寫一行理由進治理帳,實測誤觸發 9 次(3978732、837bbff 等皆此形態)。白名單與 code-loop 留痕失效豁免★共用同一組常數★(原本 code-loop 端寫成區域變數,兩處會漂移) [test:t_pitfalls_diff_skips_bookkeeping_ledgers]
  KEY:[2026-08-05]missed 席 findings 改★機械 repro triage★(取代直接丟)——canary 硬閘不動(該席判決仍作廢),但 findings 逐條試真碼/真跑證實;證實走通道 a 折入(note 記「機械證實非席信用」)、repro 不出才丟。實證=T8 r1 missed 席兩條真 major 靠 repro 撈回,原「撈」是編排者裁量現為硬步驟(結構性誤殺的機制化補丁;與 design-loop d4 分流不變:代碼有真 oracle 故走 repro 不走「不作廢」)
  KEY:[2026-08-05]席報告留痕慣例+收貨 quote-check(advisory)——報告落 governance/review-reports/<loop-id>/(原躺 scratchpad 蒸發,帳上 note 指空;T8 實錄);record 帶 --report/--snapshot 讓 sha 落帳(不帶 findings_set 不觸 T6 定錨);逐席 quote-check 對工作副本驗引句(§3 錨定紀律的機械收貨端;不進 gate,panel 判準一字不動)
  KEY:[2026-08-04]pass/skip 留痕的簿記白名單豁免([[Issues/code-loop-pass自失效追尾]])——留痕 sha 之後的 commit 只動簿記檔(治理帳/usage-log/anchor-baseline/code-loop 留痕)且留痕 sha 為目標祖先 → 留痕仍有效;其他檔一動照樣失效、改寫史拒認。「HEAD 移動→作廢」原意=pass 不得蓋到新代碼,此為精化非放寬(原嚴格等值下 pass 自己 append 的治理帳行被 commit 即自失效→追尾) [test:t_codeloop_pass_survives_bookkeeping_commits]
  KEY:[2026-07-18]codestage S1/S5 落地(設計[[Projects/code階段強化_計劃]],4輪審計30條折入+實質收斂人裁)——S1 真跑優先(綁約合約 pass 前必真跑綁定測試,解析三順位不得靜默跳過;紀律層)+確定性驗證器三通道參與(不佔canary席;M2帳下capture advisory裁決歸機械證實通道)/S5 辯方預設Codex+tier-high雙Codex角色(帶餌finder佔W+無餌否決席外掛,落閘=M2記disputed-major)+家族否決保護+fail分級(high外家缺席不得收斂攤人)(更正 2026-10-12：辯方預設 Codex 與 high 雙外家席已在 2026-09-30 改成辯方預設同門、外家席條件派,見 [[Systems/design-loop]] d11)
  KEY:[2026-07-10]panel 追加 spec-conformance slot(tier=high 且有收斂 spec→對答案審查員,四類:已實作/縮水/多做/未實作;templates §7.5)
  FLOW:pitfalls spec 模式(剝除對齊 assess_spec+防呆→掃 PITFALL_CLASSES 四類→印通用 4 問(3 固定+1 風險類反問,2026-08-08 追加;★原記 3(2026-08-21 程式碼實證)★)+命中類追問)｜--check(命中類且無「## 實務隱患」節→rc1)｜--diff(掃新增行 Check H 骨架+代碼形態 pattern→manifest(★(2026-08-21 程式碼實證)欄位依來源而異:內建 regex 類={file,line,class,pattern,question};lint 來源={file,line,source,rule,message}★)+stack_questions(命中 kt/cs/vue/sql 附該棧效能問,源=[[效能檢核目錄]])+尾行 tier;line 由 @@ 推導;rc 恆0)→ 尾行 tier 分流:trivial 跳(commit 註明)/standard 走單 reviewer 終審/high 觸發 lumos-code-loop 終審對抗審(bug canary 四型+辯方+K-streak∧G2 收斂,loop status --gate 無 --spec G1 skip);★2026-09-09 起另一條不看 tier 的分支:stack_questions_applicable(增刪行觸發到的棧題)有題 → 推送前每題表態(code-loop dispositions),check 擋;見[[Systems/棧別提問表態閘]]★
  KEY:兩層隱患兩錨點——設計決策級(冪等鍵/重試策略)錨 spec 層 pitfalls --check;代碼級(N+1/race/資源洩漏)錨終審 --diff+code-loop。補審計火力頭重腳輕(spec 有整套對抗機器、代碼原只兩道普通眼)
  KEY:三道防污染(不可違反)——真代碼永不含(fix 錨真 diff file:line、canary hunk 不在真 diff)｜低耦合植入(canary 座標在真改動集外=pillar-1 機械前提)｜溯源排除(含間接聯想幻影,未顯式引用亦排;偏多排)
  KEY:PITFALL_CLASSES 四類名 ≡ difficulty.RISK_CLASSES、_PITFALL_BLACKLIST ≡ difficulty._BLACKLIST——漂移守衛落 test_autonomous_loop.py(toolchain-only、非 vendored);詞表/pattern 表自帶 scripts/lumos(difficulty.py 不 vendored)
  KEY:diff class 用代碼形態類軸(併發/效能/資源)非四業務類;pattern 去重疊(SELECT→效能 N+1、INSERT/UPDATE/DELETE→併發交易);SQL 注入題另走資安類軸、獨立判定不參與去重疊,同一行可跟 N+1 或交易題並列;過濾繼承 Check H 全套(skip .md/.txt/.rst+測試檔+註解行;不可逆提示跳測試檔時 Gradle 預設版面的測試原始碼集也算,見 [[Systems/gradle模組認法]])
  KEY:★[2026-09-11 d6 取代 d5]高風險代碼審一律必派一席「資安」★(Enzo 裁;所有專案,工具鏈自己也算;只在 tier high,不改風險掃描觸發)——處置閘加「資安席」一步(第六步,第五步是條款綁定):整個迴圈要有資安席帳列、報告 sha 對、看過的檔涵蓋最後一版;編制表新值 required-gated;生效日 2026-09-12(2026-09-11 落地,驗證 [[Verification/2026-09-11_代碼審資安席落地]];代碼審待跑) [test:t_disposal_security_seat_required] [test:t_roster_code_high_has_security_seat];單源 [[Projects/代碼審資安席_計劃]]。舊 d5(2026-08-27 刻意排除,理由單人私有 repo)前提已不成立:repo 公開、一行安裝、09-06 hook 信任邊界事件(工具鏈本 repo 的派工範圍見 Systems/pitfalls-code-loop d8 與 RULE)
  RULE:工具鏈本 repo(根有 skills/lumos-project-notes/SKILL.md)的代碼審,資安席只看提示注入、讀寫與執行越界(含 hook、安裝腳本、CI 執行不可信的檔、安裝腳本下載來源,新寫進程式範本公開文件的密鑰與信箱;卷證的本機路徑不報)、非刻意一步就能繞過三類;刻意多步偽造(git 內部物件或 ref、手填帳本欄位、換編號或改檔名重來、為繞過刻意設環境變數)是系統天花板,資安席標 minor,編排者記進 Issues/工具鏈範圍外手法紀錄、只在散文才拿掉不存在的保護說法,不加機制;消費專案照舊 [依據:人] [since:2026-10-14] [retire:人裁] [until:2027-04-14] [confirmed:2026-10-14]
  RULE:工具鏈本 repo 的代碼審,資安席報的提示注入、外來文字(設定值、紀錄欄位、檔名)原樣印進擋下訊息或偽造輸出行這一類,只要不會讓判定錯誤放行或資料消失,一律判範圍外、附理由放行,不追加機制;派資安席時把這條寫進派工詞的範圍外 [依據:人] [since:2026-10-27] [retire:人裁] [until:2027-04-27] [confirmed:2026-10-27] [出處:2026-10-27 使用者在 code-e2e-gate 第五輪說「自用框架，不用過度修正資安風險」;那個迴圈五輪每輪都在新的輸出點找到這一類,修補又引出回歸、不收斂]
  RULE:工具鏈本 repo 的代碼審,原併發與資源席改成資源鏡頭,只看孤兒行程、逾時誤擋、記憶體與大輸入耗時,§3 第 1 點只問重跑與對外重試,不審多人或多會談同時寫入的競態;消費專案照舊 [依據:人] [since:2026-10-14] [retire:人裁] [until:2027-04-14] [confirmed:2026-10-14]
  KEY:誠實天花板——pattern 提示器非偵測器(單行掃描,跨行語境小行窗啟發為限)｜canary 校準+溯源排除靠自律｜--check 只驗節存在不驗內容｜mutation 冒煙抽樣非覆蓋｜code-loop 少一道 G1(--spec 可選、G1 skip)｜事故語料進圖譜留 v2
  KEY:[2026-09-18 Enzo 裁]改動風險分級單一算法 _pitfall_tier(★維持 vault-free★,代碼審 r1 兩席):殘留索引升 high 最先判(2026-10-14 [[Projects/審查收斂規則_計劃]]:改到索引列的 about_code 或綁定測試所在的檔(都整檔)、推送範圍裡新增殘留(頂端有起點沒有)、拿掉殘留(起點有頂端沒有)或縮小同一筆殘留守的檔(殘留身分=節點、合約指紋、殘留指標)、頂端索引讀不出而起點有殘留或這次動過索引、起點索引 git 讀不出、檔名清單失敗而索引有殘留、起點版本治理帳的 residual-ask 列頂端少了,理由各寫一句;這裡只列主要幾種,完整觸發另含合約改字、改到存著殘留決策的筆記、新增判 untestable 的問答、治理帳讀不出,見下面講分級理由與 notes 欄的兩行);專案宣告的敏感路徑命中、改到清單本身、或有清單而讀不出時 → high,理由接在殘留理由後面,排在 light 之前,所以只改文件但命中清單也是 high(2026-12-19 [[Projects/人工指定高風險路徑_計劃]],見下面敏感路徑那三條 WHY);命中風險型樣/新告警 → high(2026-12-06 起推送閘接得住的檢查工具命中不算,見下面那條 WHY);上面幾種升 high 的都沒命中時,改動裡沒有「需要有家的程式檔」(_is_code_file:副檔名清單或首行 #!)是 light、有就是 standard,審查帳有全靠人驗留痕時多印一句「跑 spec-gate --push-check 看是不是 light」;「計劃風險低且全靠人驗且小改動閘過、選擇點那一道沒有沒查成或靠放行 → light」由 spec-gate --push-check 印(只有它有圖譜、本來就在 pre-push 跑,不重跑測試)。JSON 多 tier_reason [test:t_pitfalls_tier_light_sources]
  KEY:[2026-09-17 小改動閘 r2]簿記目錄單一源 _BOOKKEEPING_DIR 擴成 _BOOKKEEPING_DIRS(當時是 governance/code-loop、review-reports、replay 三個,之後陸續加了別的;現在有哪些以程式為準):三個消費者(pitfalls --diff 掃描排除、code-loop 留痕失效豁免、小改動閘的擴散量)共用;效果=卷證/凍結判定的提交不再讓 pass 留痕失效 [test:t_prepush_small_change_gate]
  WHY:簿記目錄加上 .lumos/e2e-records/(Android 端到端驗收的查證紀錄,細節在 [[Systems/android-e2e-acceptance]]) [出處:[[Projects/Android端到端驗收_計劃]] 第 3 步] [因:紀錄是推送檢查的輸入、不是程式;驗收跑完才提交,不該讓代碼審留痕失效,也不該讓下一次驗收的開跑前檢查當成工作目錄有改動] [test:t_android_e2e_judge_dirty_tree]
  KEY:[2026-09-18 純文件推送不跑全套]`pitfalls --diff --json` 多六欄:`suite`(docs|full)、`suite_reason`、`affected_keys`、`light_ok`、`suite_graph`(docs 且範圍碰到 docs/<名>-knowledge/ → 執行器加 --graph 跑讀真圖譜的測試)、`suite_computed`(改動清單算不算得出來,2026-11-05 起);給了 `--pushed-ref` 再多 `pushed_mainline`(見 [[Projects/推送只跑受影響測試_計劃]])。docs=改到的每一支都過兩層白名單:路徑(README/根目錄 .md/LICENSE/docs/assets/diagrams/governance)★且★副檔名在文件清單 _DOCS_ONLY_EXTS(不分大小寫);沒副檔名、.rb/.PY 這種一律不算文件(代碼審 r1 邊界席 blocker+正確性席:第一版「路徑對且不在程式清單」被繞兩次,改成反過來列文件)。scripts/skills/.github 任一支、從 scripts/ 搬進 docs/(--no-renames 看成刪程式檔)都 full;★守衛本身★(governance/anchor-baseline.json、governance/code-loop/)碰到就 full(r3 資安席:只推基準線會跳過 t_anchor);其餘簿記帳不算;範圍算不出 → full。affected_keys=改到的檔(非純文件、非簿記,含測試檔、技能檔、設定檔;碰到守衛檔也照給,2026-12-23 起,[[Projects/推送排隊與挑測試修復_計劃]])裡動到的★頂層★函式名(cmd_x 也給子命令 x;縮排的 def 不算,check 會選中全部)、檔名,說明檔與設定檔另加資料夾名、技能檔加技能名,只留 [A-Za-z0-9_.-]{3,}。light_ok=非文件檔全是程式檔(資安席:測試檔/skills 這種既非文件也非程式的不准跟著 light 少跑全套)。三點範圍起點用 merge-base(_range_base)。執行器 `--suite docs` 直接讀 _DOCS_ONLY_PATHS,不抄第二份
  DEP:[[risk-tiered-review]](分級哲學延伸到 diff 層)｜[[convergence-evidence-gate]](gate --spec 改可選)｜[[lumos-refcheck]]｜doctor Check H(diff 掃描骨架)
  TEST:t_pitfalls_spec(9)+t_pitfalls_diff(截至 2026-08-21 為 12;★原記 11(2026-08-21 程式碼實證)★,含行號值+併發寫入)+TestPitfallsDrift(2,類名+黑名單)+t_loop_gate 案14翻契約+t_loop_gate_no_spec;當時 374 passed(★全量數字已漂,以 CI 為準★)
  VERIFY:[[2026-07-04_pitfalls-code-loop]]
  WHY:[2026-09-29 [[Projects/代碼審資料狀態鏡頭_計劃]]]代碼審派工詞正確性鏡頭加 DDIA 資料狀態五問(新舊互讀/寫一半/衍生資料/時間/不可逆),冪等與併發擴寫同次讀兩次與對外送出重試;只寫進審查員鏡頭、不做推送前表態閘——推送前表態版經設計審 r1 撤案(會在 60–85% 推送上亮、放大無圖譜死結),小實驗只量到鏡頭形式多抓一次已知 bug([[Projects/代碼審鏡頭對照DDIA_調研]]);多席時五問只留給正確性席(靠編排者照做);範本內容由 t_data_state_lens_in_code_template 等三支測試釘住
  WHY:[2026-09-29 [[Projects/代碼審前後端角色鏡頭_計劃]]]代碼審正確性席派工詞加 `LUMOS-ROLE-CARDS: on` 時,依改到前端或後端附角色鏡頭卡(前端 6 題、後端 2 題,題號 fe-/be- 不得改:撤除條件靠它計數);判定建立在既有題組鍵上不另造分類,宣告讀起點版本(被審分支不能自己關卡);推送前分級只在人讀輸出多一行角色統計、不進 JSON。只接 Claude 通道,Codex 領席每席同一份文字做不到只給正確性席(d4)
  PITFALL:[2026-09-29 代碼審角色鏡頭 r1 正確性席與外家席各自重現]角色段放在「參考資料」框外(框外=審查員照做的指令區),壞宣告的警告若回填專案寫的 role/path 值,被審專案就能往指令區塞字;警告只准寫第幾條與固定原因 [test:t_review_role_warning_never_echoes_config_values]
  WHY:風險分級多一條升 high:這次改到的檔(git diff --no-renames,改名的舊路徑也算)落在殘留索引起點或頂端版本(git show 讀;頂端是工作目錄就讀工作目錄那份)列的 about_code 或綁定測試所在的檔(兩種都整檔)裡 → high,理由寫「改到帶殘留合約守的程式」;頂端有、起點沒有的殘留(節點、合約指紋、殘留指標)→ high,理由寫「這次推送新增了殘留,要過高風險代碼審(派工鏡頭把殘留決策與問答附給審查席逐條答)」——「同一反例只准問一次」只是方便,靠字面身分擋不住換編號、改節點名、改字重問(代碼審 r1–r3 同類三次),改成外層看門:挑答案的那次推送要過一輪高風險代碼審(只保證跑一輪高風險代碼審,審查席有沒有答沒有機械核對);起點有、頂端沒有的殘留 → high(拿掉殘留,分兩次推送也躲不掉);同一筆殘留起點守的檔頂端少了 → high(先縮守備範圍、下次再改程式也躲不掉);頂端索引讀不出或形狀不對、而起點有殘留或這次推送動過索引 → high;起點索引 git 讀不出(不是路徑不存在)→ high;檔名清單失敗而索引有殘留 → high;起點版本治理帳(舊帳加分段,見 [[Systems/分段帳]])的 residual-ask 列頂端少了 → high(刪掉 testable 那列就能重問;比兩版帳直接從 git 物件讀出的列、以整列去頭尾空白為單位計數相減(重複的整列各算一筆,代碼審 r4),不看 diff 文字——代碼審 r3:.gitattributes 標 -diff 或塞一個 NUL 就沒有刪除行可數,帳尾續寫、重排、改 CRLF 又誤升;檔名清單失敗時照比、任一版讀不出當成有);頂端帳新增了判 untestable 的 residual-ask 列(讀不出判定的也算)→ high,理由寫「這次推送新增了判測不到的問答(記殘留的來源),要過高風險代碼審」(代碼審 r4:同一筆決策追加反例不動索引的鍵,殘留的來源是問答,看問答比看可手改的索引貼近要擋的動作);同一篇、同一筆殘留,起點那條合約的指紋頂端沒了、頂端多一條新指紋 → high,理由寫「合約句子改了(舊的拿掉、新的加入),要過代碼審」(不再寫成拿掉殘留);git replace 由主程式入口統一關掉(main 開頭設 GIT_NO_REPLACE_OBJECTS,lumos 自己叫的 git 都吃得到,使用者的測試拿回他原本的環境,見 [[Systems/lumos-cli-lifecycle]] d8;代碼審 r4 資安席找到、r5 從逐呼叫帶環境改成入口一次),本機偽造不了起點;起點也沒有殘留就什麼都不做。仍不載圖譜(分級 vault-free 不動),升 high 後交給既有的代碼審留痕要求 [出處:[[Projects/審查收斂規則_計劃]]〈做法〉5] [因:帶殘留的合約是測試守不住的地方,只能靠人看;讀起點版本才擋得住同一提交拿掉標記又改程式] [不選:放在推送前規格閘讀主線版圖譜(拿不到被推的提交、CI 不跑、直推主線時主線版就是頂端,設計審 r3)] [不選:測試檔只在 diff 增刪行或 hunk 標頭碰到綁定測試名才算(代碼審 r1 試過;r2 四席實測縮排在 class 裡的測試方法只改本體、只改輔助函式都判不到——hunk 標頭只帶頂格的 class 名)] [代價:節點管很多檔時,跟那條合約無關的小改動也要代碼審;本 repo 的測試全在 scripts/test_lumos.py 一支檔,改到它的推送常升 high] [test:t_pitfalls_tier_high_on_residual_index] [test:t_pitfalls_residual_test_file_whole] [test:t_pitfalls_residual_guard_shrunk] [test:t_pitfalls_residual_git_failures] [test:t_pitfalls_residual_ask_rows_dropped] [test:t_pitfalls_residual_added_needs_review] [test:t_pitfalls_residual_ask_rows_compare_versions] [test:t_pitfalls_residual_key_has_contract] [test:t_pitfalls_residual_new_untestable_ask] [test:t_pitfalls_residual_ignores_git_replace] [test:t_pitfalls_residual_ask_rows_counted]
  WHY:派工鏡頭的合約行徽章多一格「⚠帶殘留 N 筆」(N=不同殘留決策數),不依賴綁定測試徽章(平台設定讀不到時照樣標);範本 §3 代碼審派工詞第 3 點加一句:看到徽章去讀那幾筆殘留決策、逐型答 [出處:[[Projects/審查收斂規則_計劃]]〈做法〉4] [因:鏡頭只印合約行前 200 字,戳記常在後半(設計審 r1 數過 36 條有 22 條),放在行文字裡審查席看不到] [test:t_dispatch_lens_badge_shows_residual]
  WHY:派工鏡頭在固定席之後多附一段自帶框的「這次新增的殘留」:範圍內新增的殘留(索引頂端有、起點沒有)或新增的判 untestable 問答,每條合約列殘留指標、決策內容(單行、拆框線、300 字上限)與那條合約在頂端帳的問答列(編號、判定、checker、ts,標這次新增),框外一題逐條必答「這筆殘留的問答有沒有換編號或改字重問?第二個代理是不是另一個代理?」(殘留段被整段截斷截掉時,這題換成叫席位自己跑 lumos dispatch-lens 看完整殘留再逐條必答);內容從頂端版本讀(新增的殘留只在這次的提交裡),讀法跟分級同一套(git replace、grafts 與差異選項環境變數由主程式入口統一關掉,代碼審 r5);lumos-code-loop 派審查員那步與範本 §3 各補一句 [出處:代碼審 code-審查收斂規則 r4 合約席] [因:文件說把關是審查席看殘留決策與問答,手冊與派工卻沒有任何一席被要求去看,升 high 只保證跑一輪審] [不選:只在文件改口說「把關是要跑一輪審」(那等於承認換編號重問沒人看)] [test:t_dispatch_lens_residual_new_section]
  WHY:風險分級再多一條升 high:改到起點殘留索引 notes 欄記的、存著殘留決策的那篇筆記(整篇算,改哪一段都升);那筆沒記在哪篇(舊索引)而這次改到圖譜的檔 → 也升;頂端索引記的那篇跟起點不同 → 也升。派工鏡頭把這幾筆也列進「這次新增的殘留」;兩版索引或帳任一邊讀不出、時間不夠時印「算不出來」並照附必答題;合約清單真的殘留變化排最前、不在殘留索引的問答標出來排後面,問答列這次新增的先列;這段接鏡頭的時間預算。治理帳讀不出跟刪改問答分成兩句理由 [出處:代碼審 code-審查收斂規則 r5 資安席 F1、正確性席、通才席、邊界席、併發席] [因:反例清單寫在決策內容裡,逐種比對內容被不同手法連續打穿,改成看「動了那篇沒有」的外層看門] [不選:比對決策內容有沒有變(下一種手法又繞過)] [代價:碰到那篇筆記就要過一輪高風險代碼審] [test:t_pitfalls_residual_decision_note_touched] [test:t_dispatch_lens_residual_unreadable_says_so]
  WHY:「不知道殘留決策在哪篇」分成講得出原因的幾種:索引 notes 欄解不出時記 {"unresolved": 原因}(--add/--reindex 寫,指標指的筆記找不到、格式不合或撞名、筆記在 repo 外),理由句照講原因、不叫人跑 --reindex;舊格式(沒有 notes 欄)叫人 --reindex;起點記的路徑不在起點的樹裡(照 git 存的字串比,大小寫不同也算不在)當成不知道在哪;doctor 把舊格式另報一行、不算成內容不一致。「改到圖譜的檔」只認 _vault_slug_of(bare=True,docs/<名>-knowledge/ 與 docs/knowledge/)底下的 .md [出處:代碼審 code-審查收斂規則 r6 正確性席、邊界席、通才席、架構對齊席] [因:解不出的那筆原本每次改圖譜都升 high、理由叫人跑一次修不好的指令;notes 寫錯路徑或大小寫時靜默判 light;圖譜檔判定另寫一套,非 .md 與任何層級叫 Projects 的資料夾都算、圖譜根目錄的指標算不進來] [不選:解不出就不記(跟舊格式分不開);notes 用不分大小寫比(macOS 上對、git 與 CI 上錯)] [代價:圖譜放在 docs/ 以外(獨立 vault)的專案,舊格式或解不出的那筆改了決策筆記判不到,要靠 --reindex 記下路徑] [test:t_pitfalls_residual_note_unresolved_reason] [test:t_pitfalls_residual_note_path_checked] [test:t_pitfalls_residual_note_nfd_path] [test:t_doctor_residual_index_legacy_format] [test:t_pitfalls_residual_graph_file_any_vault]
  WHY:派工鏡頭新增殘留段排序拆級——這次新增(含合約改字)排 0,改到存著殘留決策的筆記與索引記的筆記換了排 1,問答指到不在殘留索引的排 2;起點索引不知道決策在哪篇的那幾筆不逐條展開,彙總成一行(幾筆、原因、這次改了哪幾篇圖譜);時間預算用完時先判兩版有沒有殘留索引、這次有沒有改治理帳,都沒有就不出段;段裡「算不出來」的那次不寫鏡頭快取 [出處:代碼審 code-審查收斂規則 r6 併發席(5000 筆舊格式殘留加 1 筆新增,新增那條出現 0 次)、正確性席] [因:鏡頭一次只列 5 條合約,同排級照節點名排,位置未知的大批舊殘留把真正新增的擠掉;沒殘留的 repo 多一題沒對象的必答題;暫時讀不出被快取到範圍改變] [不選:提高 5 條上限(大索引照樣擠掉)] [test:t_dispatch_lens_residual_new_not_crowded] [test:t_dispatch_lens_residual_no_index_no_section] [test:t_dispatch_lens_residual_unknown_not_cached]
  SEE:[[Systems/test-guard]] [[Projects/Android測試防竄改檢查_計劃]]
  WHY:[2026-11-02 [[Projects/留痕驗過審查_計劃]]]`code-loop pass` 寫入前讀凍結判定,有審查帳就必帶 `--loop`;閘放在 pass 不放 check,因為 check 不知道分支對應哪個迴圈,綁定只在 pass 當下才產生 [出處:本案設計審 r1 r2] [因:留痕原本寫了就算,有沒有審完只靠手冊提醒] [不選:pass 內重跑處置閘;code-loop check 讀判定;先只印四週]
  RULE:`pass` 放行不代表這個迴圈審的是這條分支;判定檔沒有提交或範圍資訊,拿別的綠編號頂替擋不到 [依據:人] [since:2026-11-02] [retire:人裁] [until:2026-12-15] [confirmed:2026-11-02] [status:superseded] [被取代:[[Systems/審過的內容]]] [因:2027-01-02 起記通過會拿最後看過的那一版跟現在這版比,實測三個等級拿別條分支的編號都擋下並點名沒看過的檔;沒涵蓋的部分改寫成下一條]
  RULE:記通過時有兩種情況仍核對不出審的是不是這條分支,放行不能當成看過(2027-01-02 生效前一律還沒開始比,也一樣):生效後 7 天過渡期內沒用新材料的舊迴圈;標準與輕量沒帶編號、這個工作目錄又沒有審查帳也沒有代碼審卷證(看不出開過迴圈) [依據:人] [since:2026-12-27] [confirmed:2026-12-27] [retire:人裁] [until:2027-01-31] [test:t_cover_grace_window] [test:t_cover_no_ledger]
  REVISIT:2027-03-31 下次發版在 CHANGELOG 寫明 governance/redbase/ 是新的簿記資料夾:還沒 lumos update 的協作者沒有這項豁免,別人提交的紅燈版夾在他的留痕與推送之間會被判留痕過時([[Projects/規格閘紅燈測試快照_計劃]]) (2026-12-22 查:最近一次發版是 v1.5,之後沒發過;CHANGELOG 規定不留未發布區塊,只能等發版時寫)
  WHY:新增告警閘多認 `.lumos/config.json` 的 `lint_new.include_test_paths`(副檔名清單,預設空=照舊排除測試路徑),只接在閘的呼叫處、不改測試路徑樣式本身 [出處:2026-11-05 [[Projects/Android協程與API寫法機械檢查標準_計劃]] 範圍 5] [因:Kotlin 的 src/test/ 被排除,型錄 TEST 主題規則永遠不響] [test:t_lint_new_include_test_paths]
  WHY:新增告警閘的擋下訊息每條告警印到 120 字(跟解析 SARIF 截斷同數) [出處:2026-11-05 同計劃 S5 實跑] [因:規則包訊息的修法在後半段,原本截 70 字把修法切掉] [test:t_lint_block_message_shows_fix]
  WHY:規則包樣本目錄 `configs/ast-grep/<包>/samples/` 跟審計證物同理,風險分級、棧別題、新增告警閘(含測試防竄改比對)與 Room 守衛都不當產品碼掃 [出處:2026-11-05 [[Systems/kotlin規則包]]] [因:樣本故意埋壞寫法,改一條規則的樣本會讓分級把教材當新 bug] [不選:每支樣本登記有家] [test:t_rulepack_sample_dir_skips_risk_scan]
  WHY:pitfalls 加 --pushed-ref(只判主線、不改 --diff 範圍、不需要遠端名所以單獨收),--json 多 pushed_mainline(標籤、空字串、main/master、遠端 HEAD 指的分支 → true,沿用 _note_reread_mainline_names 不看遠端名)與 suite_computed(_test_suite_for_range 回傳 computed,改動清單算不出為 false) [出處:[[Projects/推送只跑受影響測試_計劃]]] [因:推送前掛鉤要知道推的是不是功能分支、範圍算不算得出來,才能決定能不能不跑全套] [不選:掛鉤自己比對分支名(設計審 r2–r3:第三套主線判法、綁遠端名是已淘汰的舊形狀)] [test:t_pitfalls_pushed_mainline]
  WHY:新增告警閘對逗號佔位符({LINT_FILES_CSV})的命令:路徑含逗號或分號的檔從那條命令拿掉、列進「檔太大沒檢查」同一組(擋,可逐檔放行,指紋跟大檔同形),一條命令的檔全被拿掉時判沒被檢查;換完超過 100,000 位元組對半切分批跑、合併結果;開程序丟參數太長記成那條沒跑到並擋 [出處:2026-11-06 [[Projects/Android的detekt推送前真的擋_計劃]] 範圍 2、3] [因:detekt 拿逗號與分號分 --input,那種路徑整條拒跑;Linux 單一參數上限 128 KB,改動檔多時命令會撐爆;參數太長原本是例外、整道閘例外放行] [不選:分隔字元路徑自動放行(改檔名就能繞過的可重現繞道);舊 {LINT_FILES} 也分批(不改既有行為)] [test:t_lint_new_csv_separator_path] [test:t_lint_new_csv_batches] [test:t_lint_new_detekt_csv_blocks_new] [test:t_lint_new_detekt_real_two_files]
  WHY:`lumos code-loop pass` 記通過之前先跑新增告警與表態兩道:用推送檢查那支判定函式的收集模式加「只跑兩道」(mech_only,安全證據、端到端驗收、合約測試與代碼審留痕不跑),範圍跟推送前同一個起點到 HEAD(_codeloop_default_range:沒推過是分岔點、推過是遠端那一版、合過主線是分岔點);排在留痕驗證那兩條提早返回(沒有審查帳、light)之前;擋下不留痕、rc2、治理帳記一筆 code-loop-pass blocked [出處:[[Projects/Android寫法寫完當下自動檢查_計劃]] 範圍 2] [因:使用者要審查迴圈裡就檢查乾淨,不等到推送] [不選:另寫一支共用判定(兩套判法會漂開)] [test:t_codeloop_pass_requires_clean_mechanical]
  WHY:`lumos lint-new --diff <範圍>` 呼叫推送前同一支新增告警判定、不寫治理帳(只有收工鉤子用的 --record-stop-block 會記一筆 stop-lint 擋停);八種狀態分三類:擋 rc1、乾淨或刻意不查 rc0、沒檢查到 rc3;整專案命令跑到一半被中斷另回 130(不屬於這三類;這支指令的 rc3 不是其他指令的找不到知識圖譜) [出處:[[Projects/Android寫法寫完當下自動檢查_計劃]] 範圍 1] [因:派審查席前自己先查,又不讓放行帳多出推送以外的筆數] [test:t_lint_new_cli_status_codes]
  PITFALL:新增頂層指令自己寫了 description 時不會被灌入「什麼時候用」,又漏列 commands 索引,本機推功能分支只跑文件子集看不到、PR 的 CI 全套才紅 [出處:2026-11-06 PR #165 CI(lint-new)] [根因:_fill_help_when 只灌沒有 description 的子指令;兩支守衛測試不在功能分支推送的文件子集] [修法:自訂 description 開頭自己接 "什麼時候用:" + HELP_WHEN[名]] [test:t_command_index_complete]
  WHY:code-loop check 的表態那一道多核情境題(kt-situation):用算適用題的同一個範圍,在被推版本上重算情境段、逐段逐列核對表態與證據樣式(缺段缺列與段算不出來擋,超過時間預算時,已查出的照擋,還沒查出的在本機放行並記帳、帶 --strict 時擋;證據樣式對不上只提醒並記帳、附段放行指令,見 [[Systems/棧別提問表態閘]]);pitfalls --diff 的 JSON 多 situation_segments、人讀輸出每段一行;沒超時而且表態形狀對時,同一道也核盲判紀錄(_kt_bj_check) [出處:2026-11-06 [[Projects/Android寫法語意情境表態與盲判_計劃]] 範圍 3] [因:表態對程式要在推送前那一道就擋,不靠審查席] [test:t_dispositions_situation_evidence_pattern]
  SEE:[[Systems/回合結束寫法檢查]] [[Projects/Android寫法回合結束檢查與改檔前推列_計劃]]
  WHY:lint-new 工作樹模式白名單通過的命令不交給 shell:照整詞展開佔位符組參數清單、shell=False 執行、SARIF 由程式把標準輸出接到檔案;佔位符不准當旗標值 [出處:governance/review-reports/code-android寫法回合結束檢查/r1-intake.md 甲組(正確性席 F1 實跑 --filter {LINT_FILES} 加檔名 $(touch…) 造出記號檔)] [因:Python 官方 subprocess Security Considerations:不開 shell 時每個字元原樣傳給程式;白名單同一類第二次被打穿,依手冊換形狀] [不選:繼續補白名單禁字] [代價:推送前 --diff 模式照舊走 shell,這輪不動] [test:t_lwt_r1_shellfree_argv]
  WHY:lint-new 工作樹模式讀 HEAD 內容只讀要用的:碰過的檔超過 50 支在讀任何內容之前回 rc3,刪除檔只讀有同名新增檔要配對的那幾支;git cat-file --batch 以行尾 missing 判、格式對不上或 git 失敗整次 rc3 [出處:governance/review-reports/code-android寫法回合結束檢查/r1-intake.md 乙、丙組(資源席 F1 實測刪 200 個 5MB 資產檔約 4GB、9 秒;正確性席 F2、資源席 F2 實跑含空白路徑崩潰)] [因:git 官方 BATCH OUTPUT 不存在的物件是 <object> SP missing LF、object 名可含空白] [不選:git 失敗時當全部是新檔(會把舊告警全報成新增)] [test:t_lwt_r1_reads_only_needed] [test:t_lwt_r1_file_cap] [test:t_lwt_r1_space_path_blob]
  WHY:lint-new 工作樹模式的 git 呼叫一律關掉 repo 設定裡每個內容過濾器(-c filter.<名>.clean= process= required=false;r2 起併進 [[Systems/hook信任邊界]] 那份單一來源 _git_untrusted_c,多關 smudge 與固定三項、status 不進子 repo),名字收不了(含 = 或換行)整次 rc3;r3 起整段作廢,見 [[Systems/hook信任邊界]] 不跑會經過濾器的指令 [status:superseded] [被取代:[[Systems/hook信任邊界]]] [出處:governance/review-reports/code-android寫法回合結束檢查/r1-intake.md 戊組(資安席 F2 實跑 git status 觸發 clean 指令)] [因:被打開的目錄可以自帶 .git/config 與 .gitattributes;過濾器名字由設定決定、不能寫死,先列出再逐一關;git 2.39.2 實測給空指令不跑、不設 required=false 會讓 status 失敗] [不選:只在推送前閘處理(收工鉤子是開資料夾就自動跑的)] [代價:LFS 這類合法過濾器在這條路也被關掉,racy 檔可能被看成有改動]
  REVISIT:2026-11-20 推送前閘的 git 呼叫還沒避開內容過濾器(同族;收工點名的 git status 已在回合結束檢查代碼審 r3 改走 _wt_changed_nofilter),開 Issue 列全部呼叫點再決定統一做法
  WHY:lint-new --worktree --json 多一欄 unchecked_kind 明寫 rc3 是 deliberate(刻意不查:合併中、宣告檔不乾淨、超過 50 支、不在白名單、宣告形狀不讓跑)、timeout(預算或參數長度不夠)還是 failed(過濾器關不掉、git 算不出或讀不出、工具跑不出結果、整專案報告沒涵蓋改到的檔而且那一版建置失敗);判定裡沒寫明的 rc3 一律 failed [出處:governance/review-reports/code-android寫法回合結束檢查/r2-intake.md 乙組(通才席 F1)] [因:這三條內部失敗的 undone 是空的,鉤子從 undone 推測時當成刻意不查記 ok,每回合 git 失敗的專案在 lumos enforcement 上永遠是綠的] [不選:往 undone 補一筆 git 種類讓鉤子再推測(外層仍靠猜)] [test:t_lwt_r2_unchecked_kind_json]
  WHY:佔位符展開只有一份核心 _lint_placeholder_words(佔位符 → 詞、逗號串的相對路徑改寫),shell 字串版 _lint_cmd_with_files 與參數清單版 _lint_wt_argv 都呼叫它;用不用 shell 只有一種傳法,_lint_spawn 收 argv= 而不看型別,參數清單版只把找不到執行檔或沒權限當沒裝 [出處:governance/review-reports/code-android寫法回合結束檢查/r2-intake.md 丙組(架構對齊席 F1、F2、F5)] [因:_lint_cmd_with_files 宣告過唯一實作(曾因三處各寫一份漏一處出事),工作樹模式又寫了第二份相對路徑改寫] [不選:兩份並存加等價守衛] [test:t_lwt_r2_placeholder_one_core]
  WHY:lint-new 工作樹模式讀 HEAD 內容先問大小:工作樹那一版已超過大小或行數上限的不讀基準,HEAD 那一版超過 max_file_bytes 的只問大小、整支當新檔列 skipped,走既有帶上限讀法 _nodehome_cat_blobs_capped;工具輸出的 SARIF 超過 64MB 當跑不出可解析結果;開跑前也清系統暫存區超過一天的自己的 lumos-lint-*.sarif [出處:governance/review-reports/code-android寫法回合結束檢查/r2-intake.md 戊組(資源席 F1、F2、F3)] [因:40 支 4.3MB 的 kt 各加一行時最大常駐約 1GB 而這些檔最後全被略過;SARIF 整份讀進來約吃 8 倍記憶體;被 SIGKILL 或 SIGHUP 時暫存 SARIF 沒人掃] [不選:另寫一套帶上限的 cat-file 讀法] [test:t_lwt_r2_blob_size_cap] [test:t_lwt_r2_sarif_cap] [test:t_lwt_r2_stale_sarif_sweep]
  REVISIT:2027-02-07 工作樹模式白名單通過的 ast-grep 已擋 PATH 空項、相對路徑與 repo 裡的同名檔(代碼審 r3),但還沒像 _trusted_lumos 那樣驗擁有者與可寫位元(回合結束檢查代碼審 r2 資安席 F2,縱深題,舊 shell 版同樣),專案自帶的 bin 進了 PATH(direnv、node_modules/.bin)就會跑到同名程式;要不要比照驗來源交人裁
  PITFALL:lint-new 工作樹模式把 git 出錯(rev-parse --verify -q 回 128、cat-file -e 失敗)當成刻意不查,收工鉤子記 ok [出處:governance/review-reports/code-android寫法回合結束檢查/r3-正確性-sonnet.md F1] [根因:只判退出碼非 0,沒分「真的沒有」(1)與 git 出錯(128)] [修法:只有回 1 算沒有 HEAD;宣告檔在不在 HEAD 改用 ls-tree 問,其他退出碼一律 failed] [test:t_lwt_r3_git_error_not_deliberate]
  PITFALL:SARIF 64MB 讀取上限原本對推送前閘也生效,大型舊專案的 SARIF 超過上限被歸成環境不可用、自動放行 [出處:governance/review-reports/code-android寫法回合結束檢查/r3-正確性-sonnet.md F2(70MB 合法 SARIF 回沒跑)] [根因:上限是為工作樹模式的記憶體加的,判斷沒限定模式] [修法:只在工作樹模式(參數清單或有工具群組登記)套上限,推送前閘照舊整份解析] [test:t_lwt_r3_sarif_cap_worktree_only]
  WHY:工作樹模式沒檢查到的種類由每條 not-checked 出口自己寫、不補預設(代碼審 r4 照實改寫:寫的地方是 _lint_wt_unready 與 _lint_wt_pairs 回的種類、_lint_new_wt_verdict 的白名單全擋與時間不夠 _LINT_WT_TIMEOUT、_lint_new_classify 的 report_only 與 sep_emptied 兩處 deliberate、沒被報告涵蓋那處依建置是否失敗寫 failed 或 deliberate),沒寫明的交給 JSON 層一律落 failed;判定層不補預設 [出處:governance/review-reports/code-android寫法回合結束檢查/r3-通才-sonnet.md F2、r3-架構對齊-sonnet.md F1、r3-合約-sonnet.md F3] [因:判定層先補 deliberate,JSON 層的 failed 預設永遠走不到,日後新增一條沒標的失敗路徑會被記成綠] [不選:兩層都補預設] [test:t_lwt_r3_unchecked_kind_one_place]
  WHY:工作樹模式的檢查工具先用 shutil.which 照 PATH 逐項解成絕對路徑再跑:先碰到的是空項、. 或相對路徑(含解到 repo 外的 ../)、解出來落在 repo 根底下、或找不到,一律不跑(這條當跑不出結果,unchecked_kind failed);子程序設 RLIMIT_FSIZE(SARIF 讀取上限加 1MB) [出處:governance/review-reports/code-android寫法回合結束檢查/r3-資安-sonnet.md F3(PATH 空項時跑到 repo 根的同名檔)、r3-資源-sonnet.md F1(失控工具一秒寫 1.3GB)] [因:Popen 不開 shell 時照 PATH 找,空項等於子程序的工作目錄(repo 根)] [不選:只把 PATH 空項寫進回頭條件] [代價:沒有 resource 模組的平台不設寫檔上限] [test:t_lwt_r3_tool_path_resolve] [test:t_lwt_r3_tool_fsize_limit]
  WHY:「超過行數或位元組上限」只有一支判斷 _lint_over_limit,超大檔規則與工作樹模式的讀基準前預判都呼叫它;_nodehome_cat_blobs_capped 的 pre 一律往下傳(既有測試替身一併收 pre) [出處:governance/review-reports/code-android寫法回合結束檢查/r3-架構對齊-sonnet.md F2、F4] [因:同一條規則兩份算法、同一參數兩種呼叫形狀,改一邊另一邊不會跟] [test:t_lwt_r3_small_fixes]
  PITFALL:被檢查的目錄是 repo 子目錄(monorepo)時,不跑 status 的找改動把乾淨的樹報成一堆刪除與改名、子目錄裡改過的檔整次回 None [出處:governance/review-reports/code-android寫法回合結束檢查/r4-正確性-sonnet.md F1、r4-邊界-sonnet.md F1、r4-通才-sonnet.md F1] [根因:ls-tree --full-tree 與 hash-object --stdin-paths 從 repo 根算路徑,ls-files 從 -C 的目錄算,兩邊對不起來] [修法:_wt_changed_nofilter(兩份逐字複本)先取 rev-parse --show-toplevel,之後每個 git 指令帶 -C 根、ls-files 加 --full-name、paths 前面補 --show-prefix,lstat 與索引檔位置都用根接(索引檔接錯時沒動的檔也會全部算雜湊),回傳路徑從 repo 根算(同 git status --porcelain);lint-new --worktree 的 --repo 指子目錄時改在 repo 根判(r5 起取根收成 _git_toplevel);影響分析 _impact_wt_nofilter 從 repo 根讀工作樹檔] [test:t_r4wt_monorepo_subdir]
  PITFALL:檔名結尾是 CR 的已追蹤檔改過時,hash-object --stdin-paths 把結尾的 CR 當行尾吃掉、整次失敗,找改動回 None,收工檢查與收工點名在那個 repo 每回合都沒作用 [出處:governance/review-reports/code-android寫法回合結束檢查/r4-正確性-sonnet.md F2] [根因:_wt_changed_nofilter 只把含換行與開頭是引號的路徑當改過,沒想到行尾的 CR] [修法:結尾 CR 的也當改過(多查)、不送去算雜湊;同批補時間等於索引檔時間、時間同大小不同、雜湊行數對不上、兩支同內容刪除檔四個邊界案例] [test:t_r4wt_cr_name] [test:t_r4wt_racy_equal_mtime] [test:t_r4wt_same_time_size_diff] [test:t_r4wt_hash_count_mismatch] [test:t_r4wt_twin_deletes]
  PITFALL:sparse-checkout 圈外的檔(索引有、磁碟沒有)被不跑 status 的找改動報成刪除,標了 skip-worktree 或 assume-unchanged 又改過的檔報成改過,git status 兩者都是空的;收工點名把圈外每支碼檔當已刪除擋一次 [出處:governance/review-reports/code-android寫法回合結束檢查/r5-正確性-sonnet.md F1] [根因:_wt_changed_nofilter 只看 ls-files -s 的模式與物件,沒看索引旗標,磁碟上缺檔就當刪除] [修法:ls-files 改帶 -v,標 S(skip-worktree)或小寫(assume-unchanged)的條目不比工作樹、Y 留空白,HEAD 對索引照比(同 git status:暫存過再標 skip-worktree 的照報 M 空白);兩份逐字複本一起改] [test:t_r5wt_sparse_checkout_no_delete] [test:t_r5wt_skip_worktree_unchanged]
  WHY:取 repo 根只有 _git_toplevel 一支(已經是根回原路徑、子目錄回 git 的根、問不出來回 None),lint-new --worktree(問不出來照原值)、影響分析 _impact_wt_nofilter(問不出來整次 None)、cmd_impact_diff 的 --worktree-nofilter 判 git 專案、code-loop 入口判 --repo 是不是最上層(問不出來放行)都呼叫它 [出處:governance/review-reports/code-android寫法回合結束檢查/r5-架構對齊-sonnet.md F1] [因:原本 _lint_wt_toplevel 與 _impact_wt_nofilter 各寫一份、失敗語意不同,改一邊另一邊不會跟] [不選:鉤子也匯入它(鉤子是獨立檔,_wt_changed_nofilter 是逐字複本自己取根)] [test:t_r5sub_impact_cli]
  WHY:新增告警閘的要掃清單與太大檢查跳過原封不動的工具副本:_lint_new_tools 把 _vendored_skip(帶改動路徑清單,沒有工具檔名就不跑 git)傳給既有 _stack_changed_ok 的 skip;依賴宣告檔那一路照舊;lint-new --diff 的起點也走 _range_start_sha 認空樹縮寫(代碼審 r1) [出處:[[Projects/實驗回饋小修第二批_計劃]] 範圍 1] [因:新專案第一次推送,八萬多行的工具主檔被當成太大沒檢查的新檔擋推送;風險分級、派工鏡頭、選擇點早就用同一支跳過] [不選:另立工具檔判法(第二套判準會漂)] [test:t_lint_new_skips_vendored] [test:t_lint_new_diff_accepts_empty_tree]
  WHY:本機不帶範圍的 code-loop check、code-loop pass 的兩道與盲判樣板,版本是 HEAD 而且 HEAD 是分支時起點改問 _push_range_start(舊值取本機的遠端舊值:<分支>@{push} 解成同名遠端追蹤分支才用,否則 refs/remotes/<遠端>/<分支>,都沒有當首推;主線候選照推送閘再加本機 main/master、拿掉目前分支自己);分離 HEAD 或版本不是 HEAD 照舊 _lens_default_base [出處:Projects/代碼審收尾順序_計劃 範圍 1] [因:本機原本只算跟主線的分岔點,推過的功能分支本機看整條、推送只看沒推的;在 main 上本機 main 被當成自己的主線而印 merge-base == HEAD 放行,推送卻從空樹擋(2026-12-03 Android 小專案實驗 T26)] [不選:讀上游設定當舊值(從 origin/main 開的分支上游是主線,會拿主線頂端當起點、把主線新改動算成反向差,設計審 r1 三席實跑)] [test:t_codeloop_check_local_range_matches_push] [test:t_blind_judge_default_range_matches_check]
  WHY:表態與留痕因之後動了非簿記檔而過期時,原因句點名最多 5 支非簿記檔(多的寫還有幾支;全是簿記檔卻因簿記資料夾裡的程式檔失效時列那幾支),不是祖先時講記錄之後壓過提交或 rebase(收尾順序第 3 步);收尾順序單源是 _FINISH_ORDER,放行、回頭重讀產項目檔與擋下、表態過期、code-loop pass 因過期擋下五處印它 [出處:Projects/代碼審收尾順序_計劃 範圍 2] [因:2026-12-03 Android 小專案實驗 T24、T25:放行檔與筆記在表態之後提交,過期訊息沒講是哪支檔害的、順序也沒人講] [不選:放行檔或純筆記改動不讓表態與留痕過期(實驗回饋小修第一批設計審 r1 否決,事後加放行或改合約行可繞過已審的判定)] [test:t_record_expired_names_files] [test:t_finish_order_hint_printers] [test:t_finish_order_docs_match]
  WHY:合併提交認合進來那一側時,推送範圍起點是空樹或全零(遠端還沒有這個分支)而目標是兩個母的合併提交,不認的原因接一句為什麼與 --carry --branch <原分支> 的做法;_merge_side_start 回傳不改,不是合併提交照舊不講 [出處:Projects/代碼審收尾順序_計劃 範圍 7] [因:2026-12-03 實驗 T26:main 首推時合併側不適用卻沒講,人看不出要帶原分支的表態] [test:t_merge_side_first_push_says_why]
  WHY:一個遠端都沒有(git remote 跑成功而列不出任何遠端)、本機不帶範圍的預設起點會算成空樹時,_codeloop_default_range 回起點哨兵 _CODELOOP_NOT_JUDGED、範圍 None、原因句 _CODELOOP_NO_REMOTE_NOTE:check 排在 merge-base == HEAD 之前認哨兵(== 比,同既有字串哨兵 _PUSH_START_UNKNOWN),放行、tier unknown、回 not_judged、記一筆 code-loop fail-open;code-loop pass 看到 not_judged 把原因句印到 stderr、兩道不判照記通過;git remote 跑失敗當有遠端、照舊從空樹算(跟 _codeloop_pass_choice 方向相反,兩處註解互指) [出處:Projects/代碼審收尾順序_計劃 範圍 1、做法 15;2026-12-06 使用者裁定原話「直接放行」;Issues/無遠端repo本機check從空樹算] [因:沒有遠端推不了,推送閘第一次推送照樣從空樹整段判,本機每次掃整段歷史只是重(代碼審三輪資源席量到約 60 秒)] [不選:有遠端但沒主線也放行(下次推送就被同一支算法擋);只看沒有遠端不看起點(有本機 main 時分岔點便宜);用 _lens_default_remote 回 None 判(多遠端沒 origin 也回 None);比原因句字串認出口(專案沒有拿說明字串當暗號的先例);pass 照從空樹算兩道] [test:t_codeloop_check_no_remote_releases] [test:t_codeloop_check_no_remote_only_when_no_remote] [test:t_codeloop_pass_no_remote_exit]
  WHY:收尾順序「回哪一步」只剩常數 _FINISH_ORDER_BACK 一句:第 ② 步之後(含第 ③ 步解衝突、第 ⑤ 步折入)改了非簿記檔一律回第 ② 步往下走(回頭重讀照範圍自己判有沒有篇要對照,沒有就直接過;做過的第 ④–⑥ 步一定要重來),只壓提交才回第 ③ 步;_finish_order_hint 與兩份手冊〈收尾順序〉第 5 條與節尾照它(手冊把圈號換成阿拉伯數字) [出處:Projects/代碼審收尾順序_計劃 範圍 2、做法 16;Issues/收尾順序第5步漏了回頭重讀] [因:原句回第 ③ 步會跳過回頭重讀,推送前 reread-check 又擋並印第 2 步,工具自己前後不一(代碼審三輪整合席)] [不選:照守不守檔分兩種(要人判哪支檔有筆記守,判錯就跳過);維持原句] [test:t_finish_order_back_to_reread]
  WHY:兩份手冊(lumos-code-loop SKILL 與 lumos-project-notes 06)〈收尾順序〉第 5 條改成「折入之後回哪一步見節尾」,節尾「回哪一步」換成 _FINISH_ORDER_BACK 全文(圈號換阿拉伯數字;「過期規則不放寬」與「點名是哪幾支檔害的」那半句照留);〈合回主線再推〉的盲判沿用改成逐格、末句的沒有遠端改成本機不判與怎麼帶 --diff [出處:Projects/代碼審收尾順序_計劃 2026-12-06 修訂,做法 14、15、16、17] [因:回哪一步只剩一條規則,手冊照常數寫才不會跟工具印的分家;沒有遠端放行與逐格合併改了手冊原本描述的行為;寫在這篇是因為手冊的家 Systems/每輪修補差異派工 不管這次改的程式檔,提交閘不收] [test:t_finish_order_back_to_reread]
  WHY:合約候選(還沒標成合約行,代碼審驗兌現後照 guard scaffold、bind、audit 再升):code-loop check、盲判樣板、盲判寫入、situation-rule 與 code-loop pass 的兩道不帶範圍時共用 _codeloop_default_range,連沒有遠端不判的出口也共用;本機的遠端舊值不讀上游設定;沒有遠端的出口只在 git remote 列不出任何遠端、起點會算成空樹兩件都成立時走,git remote 失敗當有遠端 [出處:governance/review-reports/design-代碼審收尾順序/contract-candidates.md 第 2、3 條;2026-12-06 Projects/代碼審收尾順序_計劃〈合約候選重裁〉第 3 條與新候選] [因:分家就出現 check 要盲判票、樣板算不出範圍的死鎖;讀上游會在最常見的從 origin/main 開分支形狀算錯起點] [test:t_blind_judge_default_range_matches_check] [test:t_codeloop_check_local_range_matches_push]
  WHY:lint-new --diff 沒宣告檢查工具(狀態 no-config)退出碼照舊 0,但多印一句「退出碼 0 在這裡是刻意不查、沒有任何類別被機器檢查,派審時要在派工詞寫明」;代碼審手冊步驟 1 同步寫明沒宣告時比照 rc3 在派工詞寫明、不套用「類別席位不報」 [出處:[[Issues/沒宣告檢查工具時新增告警閘回成功碼]]] [因:rc0 跟檢查過且乾淨同一碼,編排者照手冊 rc0 才派差點沒在派工詞寫明沒有類別被機器檢查] [不選:沒宣告改回非零退出碼(沒宣告=刻意不查是寫完當下自動檢查計劃的既有決定,改了會讓沒接 linter 的消費專案推送行為變)] [test:t_lint_new_no_config_says_nothing_machine_checked,t_code_loop_skill_says_how_to_handle_no_config]
  WHY:code-loop check 收選填 --push-old <遠端舊值>,兩處用:合併提交認合進來那一側比「第一個母=推送前的現況」,以及帶 --choice-only 單獨問選擇點時算要查哪一段;前一處推送前掛鉤在遠端舊值不是全零而且本機找得到時才傳,後一處一律原樣傳、由 lumos 判首推或算不出(2026-12-21 起不再判 lumos 認不認得這個旗標,版本由開頭的握手保證,見 [[Projects/拆掉推送掛鉤配舊版lumos的相容_計劃]]),其他會擋的步驟照舊用 push-range 的範圍 [出處:governance/review-reports/code-代碼審收尾順序/r2-intake.md G5] [因:範圍起點改問 push-range 後,合過主線的一般增量推送起點是主線分岔點,git-flow 推 develop 時合併側被誤擋(代碼審 r2 正確性實跑)] [不選:從遠端追蹤 ref 猜推送前的現況(可能沒 fetch)] [test:t_codeloop_check_push_old_merge_side] [test:t_prepush_incremental_range_unchanged]
  WHY:推送判定的沒看提醒(last_unseen)算在判定函式的單一收尾、三格共用「本分支自己的改動」一個範圍與 20 秒截止時間,例外只記文字不寫帳 [出處:[[Projects/CSharp誠實層_沒檢查要講_計劃]] 設計審 r2] [因:放行早退有五條路,算在中途會漏印,重現回靜默放行;其中沒有本分支自己的改動的不算] [不選:三道各算各的範圍(判定函式拿不到遠端名、git 呼叫疊加逾時)] [test:t_honest_code_loop_ok_names_unseen]
  PITFALL:_CodeloopKg 這類常駐類別的方法裡直接寫到推送判定的函式名,公開精簡版就把推送判定整串收進去(精簡版多一萬行、t_slim_gen 報 _fin、_norm 懸空) [出處:[[Projects/CSharp誠實層_沒檢查要講_計劃]] 推送前全套] [根因:slim-gen 把每個類別的內容都當起點保留,類別方法引用到的函式一路展開] [修法:類別方法只收呼叫端組好的可呼叫物,函式名留在判定函式裡] [test:t_slim_gen]
  PITFALL:測試要走「在主線上、沒有本分支自己的改動」的放行早退時,遠端還沒有 main 會改從空樹算而不走早退 [出處:2026-12-05 合併 C# 誠實層與代碼審收尾順序後 t_honest_unseen_step_edges 紅] [根因:本機不帶範圍改問推送範圍起點,遠端沒有主線時起點是空樹;一個遠端都沒有時改走放行(2026-12-06)] [修法:測試先加遠端並把 refs/remotes/origin/main 指到 HEAD] [test:t_honest_unseen_step_edges]
  PITFALL:拿 code-loop check 輸出比對事先錄好 golden 的測試,golden 若在「主線上、沒有遠端」錄成早退,本機改問推送範圍起點後輸出不同 [出處:2026-12-05 PR 258 CI 第 13–14 份紅] [根因:合成 repo 沒有遠端主線,起點變空樹;一個遠端都沒有時改走放行(2026-12-06)] [修法:合成 repo 加遠端並把 refs/remotes/origin/main 指到 HEAD] [test:t_secev_s01_no_registration_unchanged]
  WHY:新增告警那道的輸出多兩欄:uncovered(改到但沒被整專案報告涵蓋的檔,算沒檢查到、回 3)與 suppressed_new(這次新增的已抑制告警,只提醒) [出處:Projects/CSharp檢查閘真的擋_計劃] [因:沒涵蓋不是乾淨,要讓推送判定與擋下訊息講得出是哪幾支檔] [test:t_cs_gate_project_coverage]
  WHY:新增告警那道的輸出再多兩欄 report_only_files(沒帶檔案清單佔位、沒跑的命令該看的檔)與 report_only_modules(這些檔落在哪些 Gradle 模組,查不到留空),推送摘要在放行與擋下兩條路各多印一行以「提醒:」開頭的話;結論與回傳碼不變,結論是沒檢查到時不印 [出處:[[Projects/多模組設定漏列模組要講_計劃]];2026-12-11 實測寫死掃 app 的命令對別模組 0 條、推送時一個字都不印] [因:結論乾淨的摘要行不含「提醒」字樣、推送放行時被掛鉤吞掉;命令沒跑是事實,猜它掃哪裡會錯] [不選:從命令字面猜掃哪些模組再改結論(設計審 r1 三席打穿,又牴觸沒帶佔位只降級那一條的既有決定)] [test:t_lint_new_report_only_files]
  WHY:風險掃描的併發型樣改窄:threading 只認帶點的模組用法、global 後面接 using 不算 [出處:Projects/CSharp檢查閘真的擋_計劃] [因:C# 的 System.Threading 命名空間與 global using 每支檔都有,原型樣讓 C# 改動一律被判成碰併發] [test:t_cs_gate_threading_pattern]
  WHY:誠實層「這次改動有哪些檔沒被看」那一格把整專案宣告算成有宣告(宣告檔讀不了時不算,那些檔照舊列成沒看) [出處:Projects/CSharp檢查閘真的擋_計劃] [因:不算的話接好整專案宣告的 C# 專案每次推送都被說成沒檢查] [test:t_cs_gate_unseen_counts_project_decl]
  WHY:推送閘接得住的檢查工具宣告(帶檔清單佔位的命令),命中一律不算進改動風險分級,座標對齊與否都一樣;命中照樣列出,沒算進去的條數放 JSON 的 lint_not_in_tier,人讀輸出多一行只指向 lumos lint-new、不替新增告警閘講它判不判(閘的模式與掃描範圍在這裡重講,代碼審連兩輪各漏一種);對不齊時講明數字含原有告警。沒帶佔位的宣告推送閘不跑,命中照舊算進分級 [出處:2026-12-06 [[Issues/pitfalls與code-loop-check分級不一致]]] [因:code-loop check 依 d7 用 --no-lint 算分級,手跑卻在對齊時把這種命中算進去,同一段改動手跑 high、推送閘 standard;新帶進的告警本來就由新增告警閘另外判(閘設 block 才擋)] [不選:讓 check 也跑檢查工具算分級(翻掉 d7 照舊快算的裁定,推送更慢)] [代價:只改測試檔、簿記目錄或文件檔帶進的告警,新增告警閘不掃那些檔、分級也不升,兩邊都不擋;新增告警閘設成 warn 或 off 的專案,這種命中手跑也不再升 high;推送閘原本就是這樣,這次只是手跑跟上] [test:t_tier_lint_only_matches_codeloop_check]
  REVISIT:2027-03-06 查消費專案有沒有宣告沒帶檔清單佔位的檢查工具命令:有的話那種命中手跑仍升 high、推送前的 code-loop check 看不到(手跑與推送閘分級唯一還不一致的形狀,見 [[Issues/pitfalls與code-loop-check分級不一致]]),決定要不要讓 check 也跑那類命令或要求宣告改帶佔位
  WHY:通過代碼審前的選擇點預判,開頭從「不是 Kotlin 專案直接放行」改成「專案沒宣告選擇點語言表裡任何語言的平台才直接放行」,其餘跟推送前同一份判定 [出處:[[Projects/CSharp選擇點回指_計劃]] 範圍 3] [因:否則只有 C# 的專案會先記通過、推送時才被選擇點擋下;留痕綁版本,補完處置又得重審一次] [test:t_cs_choice_requirement]
  WHY:推送判定小結的選擇點那一格維持只印支數,不加「對 C# 還沒生效」「只看哪些語言」的原因字樣;原因只印在列出選擇點的提醒行 [出處:[[Projects/CSharp選擇點回指_計劃]] 範圍 7] [因:小結的格式放不下原因,不為一種語言改格式;支數本身已經跟著選擇點實際看的語言算(C# 宣告了且已生效才算看過)] [test:t_cs_choice_honest_layer]
  WHY:代碼審的材料一律用 `lumos code-loop freeze` 產,不手打差異指令;卷證資料夾排除,夾在裡面的程式檔照樣放進材料(做法在 [[Systems/審過的內容]]);修補差異那條(範本)照舊自己帶排除的路徑規格 [出處:[[Projects/卷證壓縮存放與凍結排除卷證_計劃]]、[[Projects/記通過認看過的內容_計劃]]] [因:每輪快照把前幾輪的卷證(含前幾輪快照)層層包進去,幾輪之後單檔超過推送上限;手打的材料看不出審的是哪一版] [不選:只排除快照檔名(報告與收貨紀錄一樣會被包進去)] [test:t_code_loop_freeze_cmd_excludes_evidence_dir]
  WHY:_lint_spawn 多兩個選用參數(錯誤輸出寫到哪支檔、環境變數加哪幾個與拿掉哪幾個),不給時行為不變;不加工作目錄參數 [出處:[[Projects/秘密掃描與套件弱點接進推送前_計劃]] 範圍 1、設計審 r2 架構對齊席與正確性席] [因:秘密掃描要讀工具的錯誤輸出(筆數與錯誤行)、要設 GIT_DIR 並拿掉工具的兩個設定變數;另寫一支開程序的函式會少掉程序群組登記、中止時收尾與寫檔上限;第二個參數本來就是子程序的工作目錄;環境從原本交給子程序的那份增減,主程式入口設的 git 防護才會跟著進去] [不選:另寫一支開程序的函式;加工作目錄參數] [test:t_lint_spawn_stderr_and_env_optional]
  WHY:[2026-12-11 [[Projects/高風險改動要高風險審查留痕_計劃]]]分級 high 時通過紀錄要帶迴圈編號、而且迴圈定錨剛好是 high 才算數(skip 照舊算);定錨分級在記通過那一刻抄進紀錄與治理帳事件,推送閘比分級只看紀錄欄位、不看審查帳的內容;同版、追尾豁免、合併那一側三處用同一支判定;記通過時改動判 high 而沒有審查帳或迴圈定錨不是 high 就拒絕 [出處:Issues/高風險改動用輕量審查通過也能推送;設計審四輪] [因:推送閘原本只看有沒有紀錄,輕量迴圈的通過紀錄也能讓高風險改動推上去,該派的多席與資安席沒被要求] [不選:推送閘自己讀審查帳(消費專案的審查帳不進版控,本機與 CI 會判得不一樣)] [test:t_codeloop_check_high_blocks_light_anchored_pass] [test:t_codeloop_pass_refuses_low_anchor_for_high_diff]
  PITFALL:推送判定被別的閘擋下時「這個分支改到、沒被看過的檔」那行整段不印,放行小結遇新增告警閘 no-config 也整行不印;現在 _CodeloopKg.fin 放行與擋下都算沒看的檔、擋下訊息後接著印,no-config 印一行「提醒:」開頭的說明 [出處:[[Issues/CSharp測試被動手腳新增告警閘回乾淨也不講沒比過]]] [根因:收尾掛勾只在放行時叫,_cl_say_lint_ok 把 no-config 跟 off 當同一類] [test:t_code_loop_block_still_says_unseen]
  WHY:改動行的風險型樣加一題 SQL 注入(類軸 資安):這一行有 SQL 形狀、又用加號拼接、插值或格式化把變數帶進字串就問參數化;這一題獨立判、不受每行只取第一條的限制,跟同一行的 N+1 或交易題並列 [出處:[[Issues/風險分級把SQL字串拼接問成N加1]]] [因:注入跟 N+1、交易是不同的題,排在前面會吃掉原本的效能與交易題,排在後面又被它們吃掉;每行多題只放寬這一題,原本六條的取第一條行為不變] [不選:把注入排進原表最前面(會丟掉 N+1 題);整張表改成每行多題(動到既有題的計數與輸出)] [test:t_pitfalls_diff_sql_injection]
  WHY:SQL 注入題不把 EF Core 收 FormattableString 的 API(FromSql、FromSqlInterpolated、ExecuteSql 與 ExecuteSqlInterpolated 系列)的插值字串算成動態組字串,換成空字串字面後其餘照判(後面再接拼接照問);FromSqlRaw 與 SqlQuery 照問(EF6 的 Database.SqlQuery 收一般字串,分不出版本);Python 的 % 運算先挖空字串字面才判,字串裡的 % 是 LIKE 萬用字元,% 後接字典也算 [出處:代碼審 code-CSharp問題單資安批 r1;EF Core 官方 SQL Queries〈Passing parameters〉] [因:題目一命中整批升 high,官方推薦的安全寫法與常數 LIKE 被問會逼人改走 Raw] [不選:只在題目文字註明會自動參數化(判定照中,升級照發生)] [test:t_pitfalls_diff_sql_injection]
  WHY:風險分級多一個人工來源:專案宣告的敏感路徑,改到清單裡的檔就升 high;程式長相(付款字樣、並行寫法)不拿來升級 [出處:[[Projects/人工指定高風險路徑_計劃]];使用者 2026-12-11 裁「主訊號用宣告路徑、長相只對帳」] [因:拿四個公開電商庫 828 個提交量過,用付款字樣升級六次有五次誤判、每十個提交多一個要過最高級審;最危險的「先讀、判斷、再寫」沒用鎖的並行沒有任何長相可比,只有知道那支檔是敏感區才抓得到] [不選:用程式長相升級;用提交訊息標記(合併主線、壓提交會讓標記失效)] [代價:清單寫太寬整個專案每次推送都是 high;寫錯的樣式比不到檔也不出聲] [test:t_risk_paths_declared_hit_goes_high]
  WHY:改到敏感路徑清單檔本身就升 high,不接裁判檔簽名;整個 repo 第一次推、範圍從空樹算時清單檔本身不算改動,清單列到的程式檔照樣升級 [出處:使用者 2026-12-18 改裁,原話「甲、照建議」,取代 2026-12-11「改清單要人簽」;[[Projects/人工指定高風險路徑_計劃]]] [因:接簽名的設計連三輪設計審在同一段出問題:記是誰簽的沒人讀、第一次建立時基準線沒提交也推得出去、沒有簽名基準線的專案一寫清單就被拖進掛鉤資料夾的名單檢查而且核可解不開;同類工具的做法是把清單檔自己列成受保護的路徑] [不選:照字面留簽名(要先解決簽名基準線在消費專案的那幾個問題)] [代價:不是逐次簽名,只保證改清單那次留下一筆最高級審過或帶理由略過的紀錄] [test:t_risk_paths_list_change_goes_high]
  WHY:敏感路徑清單以跟主線分岔點那一版為主,再一律併本機找得到的每一個主線頂端(不看範圍是怎麼算的),有分岔點時加範圍起點那一版(樣式取聯集、只會多升),被審分支自己改的清單合進主線才生效;有清單而讀不懂、或算不出該讀哪一版時當成改到 [出處:使用者 2026-12-11 裁「讀主線分叉點那一版」;[[Projects/人工指定高風險路徑_計劃]]] [因:讀被審分支自己的版本,分兩次推送就能先拿掉清單再改程式;只讀分岔點一版時,本機主線落後或範圍從空樹算就讀不到主線上的清單;主線頂端只在特定範圍形狀才補讀時,連兩輪代碼審被新的範圍形狀打穿,所以改成一律併(同類工具一律讀合併目標分支那一版);推送前掛鉤與推送判定對分級指令失敗一律放行(線上帶 --strict 的那道會擋),讀不出若當成沒宣告,宣告了清單的專案反而沒審] [不選:讀不出時當成沒宣告] [代價:分支開出去之後主線才加清單時,本機看得到新的主線頂端就提早升 high;本機的主線與遠端追蹤分支全都落後時分支照沒清單審,合進主線後主線的檢查才判 high、找不到最高級留痕而紅,要補審或帶理由略過;主線頂端等補讀候選裡帶清單、內容不同的超過 8 份時讀不完,一律當成改到(只改簿記檔除外),不改看範圍終點那一版] [test:t_risk_paths_unreadable_goes_high]
  WHY:code-loop 的 --repo 指到 git 工作樹的子資料夾時,走共用入口的子指令都擋下(回 2)並印最上層(check 的 --security-only 與 --choice-only 不走那裡,只給掛鉤用、帶的就是最上層),不自動改用最上層;只有 freeze 例外,站在或指到子資料夾照樣以最上層為準(它印出來的指令要能在子資料夾照抄,也不寫留痕) [出處:[[Projects/多平台寫法讀設定與站錯資料夾小修_計劃]]] [因:子資料夾當根會讓範圍與各道判定算錯,pass、skip 還會把留痕寫進子資料夾] [不選:自動換成最上層(默默換資料夾比擋下講明難查,也跟實機驗收的擋法不一致)] [test:t_code_loop_repo_not_toplevel]
  SEE:[[Projects/審查發現收成檢查規則_計劃]] [[Systems/審查發現收成規則]]
  SEE:[[Systems/審查發現收成規則]]
  WHY:兩支迴圈技能的停用流程與入口頁舊文只放各自的 history.md,參考檔與派工範本不留第二份(現行規則旁的短例子不算) [出處:[[Projects/技能檔矛盾清理與拆檔_計劃]]] [因:舊制夾在現行步驟裡,有幾處跟程式行為相反,照做會做錯] [不選:直接刪掉(舊迴圈的帳還要能回放判讀)] [test:t_loop_skill_reference_no_stopped_flow]
  WHY:代碼審的凍結指令只在入口頁寫一處,參考檔用指路 [出處:[[Projects/技能檔矛盾清理與拆檔_計劃]]] [因:參考檔原本另寫一份、還叫人產工作副本,兩份走散後引句錨不到、指紋對不上] [不選:兩邊都寫再靠守衛比對] [test:t_code_loop_freeze_cmd_excludes_evidence_dir]
  WHY:`lumos code-loop pass` 與 `skip` 先寫治理帳再寫本機記號,治理帳寫不進去就回 2、不說已留痕(不管有沒有啟用分段帳);記號寫不進去只提醒,沒有治理帳的專案才擋 [出處:[[Projects/帳本拆成分段檔_計劃]] 2026-12-23 代碼審第二、三輪] [因:線上檢查只看治理帳,說了已留痕卻沒寫進去,推上去才發現找不到] [不選:照舊回 0 只多印一句警告] [test:t_lsplit_second_look]
  SEE:[[Projects/iOS改動選擇點_計劃]] [[Systems/swift規則包]]
  PITFALL:代碼審擋下時在寫帳那一步當掉,帳上沒有這次,總表照更早那次說後來沒看到沒放行的 [出處:2026-12-26 接上合併前查審查留痕] [根因:寫帳時直接讀判定後段才設的一格,更早就擋下時還沒有] [觸發:判定多一條提早結束的路] [不適用:測試抓到真 bug 時別改預期值] [修法:那一格沒有就當空的] [test:t_newproj_unjudged_check_not_said_as_passed]
  WHY:記代碼審通過前的選擇點預判跟推送前是同一支判定,沒查成(例如沒裝 ast-grep、沒有圖譜)也不記通過;單次略過 LUMOS_SKIP_CHOICE=1 兩邊都認、各記一筆 [出處:[[Projects/選擇點沒查成就不放行_計劃]] 〈單次略過〉] [因:預判先放行、推送才擋的話,留痕會因為補提交而失效] [test:t_choice_pass_precheck_same_verdict] [test:t_codeloop_pass_choice_skips]
  WHY:每個單次略過的設定,主程式裡每一處讀它的地方都要配一個「不略過就會擋」的現場,驗畫面講了是哪個設定、治理帳多一筆、那句話經過推送掛鉤還在;不配的寫進例外表並附理由 [出處:[[Projects/檢查變鬆要講出來_計劃]]] [因:代碼審留痕被略過時,那句話一直被推送掛鉤的轉印樣式濾掉,既有測試只看指令自己的輸出所以沒抓到] [不選:只驗每個設定名一次(同一個設定可能在別處又被讀)] [test:t_skip_once_all_say_and_log]
  WHY:雲端變數 CI、GITHUB_ACTIONS 在主程式只准判斷雲端的那一支函式讀,掛鉤一律不准讀 [出處:[[Projects/檢查變鬆要講出來_計劃]]] [因:各處自己讀,本機殘留的雲端變數就能在某一處安靜關掉檢查] [test:t_cloud_env_single_reader]
  WHY:只提示的九條規則要判過才停止提示,判過要指紋、編號、理由開頭三件都對 [出處:[[Projects/假告警多的規則改提示與純文件少跑_計劃]] 2026-12-31 設計審第 1 輪] [因:指紋是雜湊推不回規則,只在指令那邊擋會被不帶編號的放行繞過] [代價:判真假會改放行檔,那支檔要提交,代碼審留痕會失效] [test:t_lint_new_hint_counts]
decisions:
  - content: 共用層(手動 pipeline + 自主 loop 都吃);checklist=通用3問+類專屬追問;載體=lumos 新指令;--check 機械擋;code-loop 風險分級觸發;醒著訊號=reviewer bug-canary+mutation 冒煙
    id: d1
    context: 效能/併發主戰場在業務專案、治理面在 loop,擇一都缺半;純 prompt 違反 mechanical-not-motivational;全分支跑 code-loop 日常太貴
    why_chosen: 每軸都選機械可驗+分級控總量;bug canary 驗審查層醒著、mutation 驗測試層守著,兩者正交
    decided: 2026-07-04
    valid: true
  - content: 代碼 canary 用三道防污染(真代碼永不含+低耦合植入+溯源排除),不採純 mutation
    id: d2
    context: 使用者質疑代碼 canary 污染風險比 spec 嚴重(假 hunk 改變語意、reviewer 推導衍生幻影 findings)
    why_chosen: 需醒著訊號(無則蓋章 reviewer 連 2 LGTM 空轉收斂,r9 opus 都漏抓);mutation 只驗測試層抓不到審查層敷衍;三道防污染把污染封到「必留可見痕跡」
    decided: 2026-07-04
    valid: true
  - content: code-loop check 在 marker 檔不在時退讀 tracked 的治理帳(最後一筆該分支 code-loop 事件;2026-12-23 起含分段,見 [[Systems/分段帳]])。起因:governance/code-loop/ 被 gitignore,CI 後盾(#5)的乾淨 checkout 永遠沒有 marker,上線後第一筆 tier=high 推送(6097b85)假紅。放行/封鎖規則不變(同 sha 或純簿記增量才放行),只是來源多一個;reason 會標「來源 marker/治理帳」。
    id: d3
    decided: 2026-08-22
    valid: true
  - content: code-loop 擋推鏈(pre-push 與 CI 的 code-loop gate)恆以 --no-lint 跑 pitfalls——lint SARIF 發現在整條擋推鏈結構上不可見,兩側同跳(--no-lint 寫死在共用判定函式 _codeloop_guard_verdict,不是 pre-push 單邊省時間、CI 兜底——那個敘事對 lint 不成立)
    id: d4
    context: lint接線收口 [S2]:原裁定只存在 hook 註解;設計審 s2-f3 抓到「CI 兜底」誤導面後如實明文化
    why_chosen: 速度(pre-push 已 11 分鐘)+lint 告警屬審查品質面非擋推面;[F] 檢守宣告健康、pitfalls 帶 lint 屬手動加跑
    decided: 2026-08-26
    valid: false
    superseded_by: 擋推鏈改成會跑檢查工具:代碼審那一關多一道獨立判定(新增告警閘),對每一次推送都跑、不看風險分級,只擋這次改動新增的告警。既有的風險分級計算維持原樣(照舊帶 --no-lint 快算),兩件事分開
    ended: 2026-09-13
  - content: 安全缺陷型審查鏡頭★刻意排除★(Enzo 2026-08-27 D2 裁):類軸只留代碼形態(併發/效能/資源),不加對抗性安全鏡頭。理由=單人私有 repo、非對抗威脅模型(IssueTrojanBench 66.5% 對抗基準不適用);真正的威脅=幻覺 agent 寫錯圖譜/碼,由既有正確性鏡頭+測試+人 signoff 覆蓋,非安全鏡頭。邊界/回頭條件=當工具鏈真的吃不可信外部輸入(日報吸收管線是已標的 future 不可信面)上線時,重新拉進安全鏡頭
    id: d5
    context: 調研 D2:兩家 skill 全文零 security、regex 類軸註解明寫排除安全、效能 2026-08-21 降建議級=無席能因安全缺陷判 major
    why_chosen: 明文宣告排除比空白留著好——空白讓人以為漏了,明文+邊界讓下一個 session 知道是刻意的、何時該重新評估
    decided: 2026-08-27
    valid: false
    superseded_by: d6
    ended: 2026-09-11
  - content: 高風險代碼審一律必派一席「資安」(Enzo 2026-09-11 裁;所有專案,工具鏈自己也算):只在代碼審本來就跑的 tier high 加席、不改風險掃描觸發;機械擋=處置閘加「資安席」一步(整個迴圈要有資安席帳列、報告 sha 對、看過的檔涵蓋最後一版;細節以計劃為準),生效日 2026-09-12;看什麼/不報什麼/每條必附攻擊路徑見 templates.md §7.8;單源 Projects/代碼審資安席_計劃
    id: d6
    context: 2026-09-11 治理日報(agent 設定倉庫 16% 帶安全缺陷、判定該擋在動手那一刻)觸發重查:d5 排除的前提「單人私有 repo」已不成立——repo 在 GitHub 公開、README 教一行 curl|bash 安裝、2026-09-06 hook 信任邊界事件=吃不可信輸入(d5 自己的回頭條件),且消費專案(會員/金流後端、App)照樣繼承了排除;兩個獨立來源查到代碼審全無資安席、9 個消費專案派工單零資安鏡頭
    why_chosen: 消費專案與公開分發的工具鏈都有真實攻擊面;資安席照 Anthropic claude-code-security-review+OWASP 借清單,不自己發明;只在 high 加是人裁的成本取捨(限制與 REVISIT 記在計劃)
    decided: 2026-09-11
    valid: true
  - content: 擋推鏈改成會跑檢查工具:代碼審那一關多一道獨立判定(新增告警閘),對每一次推送都跑、不看風險分級,只擋這次改動新增的告警;既有的風險分級計算維持原樣(照舊帶 --no-lint 快算),兩件事分開。翻掉 d4
    id: d7
    context: 翻掉 2026-08-26 的 d4(擋推鏈恆以 --no-lint 跑 pitfalls)。當時理由兩條:①推送前已經十一分鐘,再加檢查工具太慢 ②lint 告警屬審查品質面、不屬擋推面。2026-09-12 Enzo 立了「用自然語言寫任何程式語言,但要社群經驗覆蓋每一次提交」這個方向,前提就變了——不擋就不叫覆蓋。單源 [[Projects/新增告警閘_計劃]]
    alternatives_considered:
      - "維持不跑:完全不動既有裁定,但「覆蓋每一次提交」這個方向就不成立"
      - "只在高風險跑:成本低,但低風險改動根本不派席,覆蓋率等於看運氣"
      - "跑但只報告不擋:摩擦最小,但歷史上預設不擋的東西很少有人回頭看"
    why_chosen: 速度那條用機制回應而不是無視:只跑改動檔、只解那幾支檔的兩份快照、整條閘有時間預算、單檔有行數與位元組雙門檻,數字是實測訂的(843 行 1.8 秒、26718 行 105 秒)。品質面那條是前提變了——這道閘只擋「這次新增的」,舊債一概不管,所以它擋的不是品質分數,是你這次帶進來的新問題
    trade_offs: "檢查工具太慢會直接擋人(預算用完、沒跑到的命令判擋不判放行);環境不可用(工具沒裝、逾時、拉不到規則)走自動放行,所以它防疏忽不防惡意——把工具移掉或弄慢就能繞過,配套是健檢會數自動放行次數。零真專案實證,這個 repo 自己也還沒宣告檢查工具"
    decided: 2026-09-13
    valid: true
  - content: 工具鏈本 repo 代碼審的資安與併發鏡頭收窄:資安席只看提示注入、讀寫與執行越界、非刻意一步就能繞過三類,原併發與資源席改成資源鏡頭;必派與處置閘照舊(不取代 d6),消費專案照舊
    id: d8
    context: 使用者 2026-10-14 原話:「工具開發的併發鏡頭和資安鏡頭到底該不該存在,這工具是讓人在本機使用,並不是雲端系統,也需要這兩個鏡頭,耗費過度設計在這些防範上嗎」;裁定:「先照新範圍收尾手上五項,再開一份計劃把規則正式改掉。但消費專案用舊規則」;更早 2026-10-13:「先不用過度設計,只要思考中英文、一個人使用,全權讓AI操作的時候也沒什麼併發問題」。單源 [[Projects/工具鏈代碼審資安與資源鏡頭範圍_計劃]]
    why_chosen: 工具是一個人在本機、讓 AI 依序操作;刻意多步偽造要先能改帳本與程式,改得動的人也改得動閘,追著加機制沒有盡頭;多會談同時寫入不是這個工具的使用情境。不選(alternatives):①照舊(每輪被偽造類發現拖著加輪)②整個拿掉資安席(使用者要留)③所有專案一起收窄(使用者指定消費專案照舊)④只留使用者講的三類字面、不含執行邊界(d6 的起因是 hook 執行陌生 repo 的程式,不能拿掉)。代價(trade_offs):工具鏈本 repo 不再有人找刻意偽造與多會談競態;登入與權限、加密與傳輸(安裝腳本下載來源那部分併進讀寫與執行越界)、行動端三類照使用者裁定的範圍不看;範圍靠編排者照 loop next 那一行選逐類清單,資安席一步看不出貼的是哪一份
    decided: 2026-10-14
    valid: true
  - content: 分級 high 時,通過紀錄要帶迴圈編號且迴圈定錨剛好是 high 才放行;先前那筆「marker 不在時退讀治理帳,放行與封鎖規則不變」的決策在 high 上另看定錨分級(來源仍是 marker 或治理帳兩種)。生效日之前的紀錄不追溯,環境變數 LUMOS_CODELOOP_TIER_MATCH_SINCE 設遠期可整個停用。
    id: d9
    context: "2026-11-09 設計審抓到:推送閘只看有沒有這一版的通過或 skip 紀錄,不比那次審查的等級;使用者 2026-12-11 裁先修這個洞再做宣告敏感路徑"
    why_chosen: 高風險改動該有高風險編制(五個審查角度加資安席)的審查;把定錨分級抄進紀錄讓本機與 CI 判得一樣,不必讓推送閘讀不進版控的審查帳
    decided: 2026-12-11
    valid: true
  - content: 高風險審查等級比對的生效日判定,紀錄時間讀不動時拿判定當下的時間比;這是同類生效日裡的例外(原本只有這一個;[[Systems/審過的內容]] 那一格後來也這樣判),其他生效日(例:發現記出處席位)照舊是讀不動一律照新規則。新寫生效日預設照舊例,只有同時帶「環境變數一設、所有生效的地方一起停」這種回退要求時才用這個例外。
    id: d10
    context: 代碼審第一輪架構對齊席指出這是第二套讀不動語意,接手的人要猜用哪套;設計審第一輪三席指出照舊例寫的話,壞時間的紀錄會是停用開關關不掉的一類
    why_chosen: 這條規則的應急回退只靠環境變數,不能有關不掉的紀錄;工具自己寫的紀錄一定帶時間,會走到這裡的只有手寫或損壞的紀錄,影響面小;把例外的適用條件寫明,比讓兩處各自解釋清楚
    decided: 2026-12-11
    valid: true
related:
  - "[[Projects/impact-diff橋接_計劃]]"
  - "[[Projects/新增告警閘_計劃]]"
  - "[[Projects/代碼審修復穩定性試行_計劃]]"
about_code:
  - scripts/lumos
aliases:
  - lumos pitfalls
  - tier: high 代碼審
  - pitfalls --diff
  - 資安席
---
# pitfalls-code-loop

`lumos pitfalls` 三模式 + `lumos-code-loop` skill——**實務隱患意識 + 代碼審計對齊**。

## 動機
AI 開發仰賴模型自決實作方式、只需通過最終驗證,但實作選型的實務隱患(效能/冪等/併發/資源)沒人逼它回答;且審計火力頭重腳輕——spec 有 canary/辯方/跨家族/證據閘一整套對抗機器,代碼只有 task reviewer + 終審兩道普通眼睛。

## 修復穩定性試行的理由

WHY: 2026-10-03 對話中，使用者指出代碼審常因前輪修復造成新問題而跑滿三輪，並同意先試行五次。這是待驗證的觀察，不能當作已量測的缺陷來源比例；試行決定與登記見 [[Projects/代碼審修復穩定性試行_計劃]]。

WHY: 本次優先補正常行為保護與新問題歸因，因為只證明原問題消失，無法說明修復是否傷到鄰近行為；增加輪數也不能回答這個問題。先沿用審查證據與計劃記事，避免未量效益就新增計數器或判定機制；來源為上述對話及該計劃設計審。

試行尚未證實能降低缺陷或耗時；第五案收尾由計劃入口觸發回顧，未滿五案也有日期檢查，不能自動變成其他專案的永久要求。
REVISIT:2026-11-03 依試行計劃檢查樣本與成本，決定停止、縮減或經使用者裁決後延長。

## 組件
- `scripts/lumos` `cmd_pitfalls`:三模式(spec 提問 / --check 缺節擋 / --diff 代碼風險 manifest+tier),詞表自帶;分級不讀筆記庫。會讀的只有兩處提醒:計劃模式比已知坑,以及碰到敏感面時查有沒有登記資安護欄(改動側讀提交樹那一版)。
- `cmd_loop_status --gate` 的 `--spec` 改可選(缺 → G1 skip;供 code-loop 吃 G2 枯竭錨)。
- `skills/lumos-code-loop/SKILL.md`:對抗代碼審(bug canary 四型+三道防污染+辯方+證據閘+mutation 冒煙),tier high 觸發。
- 接線:orchestrator-prompt(步驟1節名+2.8 pitfalls --check)/graph-discipline(終審前 --diff→code-loop)/design-loop skill(審前 --check)/project-notes(指令表+gate 契約)。

## 代碼審留痕的簿記豁免不只看路徑前綴(2026-10-01)

留痕之後「中間只動簿記檔」才算有效。原本只比路徑前綴,而且用 git 預設的改名偵測:把程式檔改名搬進簿記資料夾(順便換成 .json)時只看到新路徑,「程式檔被刪」整個看不見,留痕照算有效;在簿記資料夾裡新增一支 .py 也照算簿記。回頭重讀代碼審 r1 資安席實測重現。現在這一個消費者改成:關掉改名偵測(搬家看成「刪程式檔+加新檔」)、簿記資料夾底下副檔名是程式檔的不算簿記。另外四個共用簿記名單的消費者(風險掃描、小改動閘、推送前測試範圍、來源髒檔合併)沒動——它們誤判的後果是多掃或多跑,不是放過沒審的碼。順手修掉一個舊病:git 預設把中文檔名加引號印出,簿記資料夾裡中文命名的卷證比不到前綴、會讓留痕無故失效,改用 -z 照原樣比。改之前查過:當時版控裡五個簿記資料夾共 4275 支檔,沒有一支是程式副檔名;本機未追蹤的 `governance/review-reports/maestro-visual-baseline-2026-09-10/` 有一支 .kt,若在留痕之後提交它,留痕會失效(照新規矩這是對的)。測試 `t_code_loop_bookkeeping_rejects_code_moved_in`;設計與取捨在 [[Projects/守檔筆記對照改動_計劃]] 的〈實作紀錄〉。

第二輪(回頭重讀代碼審 r2 架構對齊席,major):第一版只接了「副檔名是程式」那一半,沒副檔名、首行 `#!` 的腳本放進簿記資料夾照樣豁免(席位重現:`governance/replay/run` 內容 `#!/bin/sh`)。現在判法跟每支檔有家同一套:副檔名在清單裡,或沒副檔名、首行是 `#!`;★首行用 git 讀目標提交裡那一版,不讀磁碟★(判的是那個版本),那一版刪掉了讀留痕那一版,兩邊都讀不到保守當程式檔(跟 `_is_code_file` 一樣)。戳記、游標這類沒副檔名的簿記檔首行不是 `#!`,照舊豁免。副檔名大小寫照舊敏感(大寫 `.PY` 不算程式,跟另外四份副檔名清單同口徑)。測試 `t_code_loop_bookkeeping_shebang_script_not_exempt`。

第三輪(回頭重讀代碼審 r3,2026-10-01;上限輪,修完經使用者裁定不再派席,只經測試與翻紅核對):
- **檔名結尾的 \r 會讀到別支檔**(資安席,major):git 的批次讀取把每行結尾的 `\r` 當換行的一部分吃掉,查「run\r」拿回的是同目錄另一支「run」的內容。攻擊做法是放一支結尾帶 \r 的 `#!` 腳本、再放一支同名不帶 \r 的戳記當誘餌,第二輪的首行判法就讀到誘餌、整批算簿記。現在沒副檔名、要讀首行的路徑只要帶控制字元(跟回頭重讀同一組 Unicode 類別,不含非 UTF-8 的替身字元),就當判不了、保守算程式檔。共用的批次讀取函式沒改:它有十幾個呼叫端,有的把「整批讀不了」當空清單接著用,改它的行為要逐一確認,這次只修這一個消費者。測試 `t_code_loop_bookkeeping_ctrl_char_path_not_exempt`。
- **可執行的一律算程式、首行先去 BOM 與行首空白**(資安席):BOM 開頭、行首空白的 `#!` 腳本,以及有執行權限但沒寫 `#!` 的檔,bash 都照樣跑得起來(沒有可用 `#!` 的可執行檔,bash 會改用 sh 直接跑內容)。現在改用 `git diff --raw` 連檔案模式一起拿:簿記資料夾底下目標那一版(刪掉了就看留痕那一版)是 100755 的一律算程式,有副檔名也一樣;首行判 `#!` 前先去掉 UTF-8 BOM 與行首空白(只有這個消費者這樣去;每支檔有家維持嚴格口徑)。改之前查過:版控裡五個簿記資料夾(4295 支檔)沒有一支是可執行的。測試 `t_code_loop_bookkeeping_exec_mode_and_bom`。
- **`#!` 在第二行不算**:核心只認檔案最開頭兩個位元組的 `#!`,第二行的 `#!` 不會讓檔案變成那個直譯器的腳本。這種檔要嘛有執行權限(上一條的模式判法已經算它是程式),要嘛得有人明寫 `sh 檔名` 去跑——那樣任何文字檔都跑得起來,跟一般紀錄分不出來;把「任一行有 `#!`」都算進來,只會讓內文引用到 `#!` 的卷證與紀錄被誤判。跟每支檔有家同口徑。
- **讀首行走帶上限的批次讀取**(架構對齊席):改用同檔既有的 `_nodehome_cat_blobs_capped`,單支上限 1 MB,超過就讀不到、保守算程式。現在簿記資料夾裡沒副檔名的只有 .weekly-stamp(9 位元組)與 .rotation-cursor(約 5.6 KB,每輪加一行),以及分段帳的 FORMAT 與 .gitattributes(各十位元組以內),離上限很遠。目標那一版在不在改由 diff 的模式判(000000 就是刪掉了),不再用「讀不到」來猜——不然超過上限的會被誤當成刪掉、改讀留痕那一版。測試 `t_code_loop_bookkeeping_head_read_capped_and_deleted_stamp`(也守「刪掉的是一般戳記 → 退回讀留痕那一版、照舊豁免」那個分支,通才席指出原本拿掉它沒有測試會紅)。

## 合併提交認合進來那一側的留痕(2026-10-07)

主線的推送檢查原本只讀記在主線名下的紀錄,合併請求的留痕記在它自己的分支,高風險合併請求一合進主線就判「留痕過時」(PR #28 是第一次)。現在目標分支沒有有效紀錄時(沒有、或過期兩條路都接,審查與表態兩關都接),`_codeloop_merge_side_lookup` 判目標是不是「可以認合進來那一側」的合併提交,條件全部成立才認:第一個母等於推送範圍原始起點(判定函式改寫全零起點之前存下的值;2026-12-04 起 code-loop check 帶 --push-old 時改比推送前的遠端舊值,見 `_codeloop_merge_range`——合過主線的一般增量推送起點是主線分岔點,不是推送前的現況);第一個母是第二個母的祖先(分支合併前跟上主線);合併結果對第二個母只差簿記檔(沿用 `_codeloop_record_valid_ex`,含改名偵測關閉、簿記資料夾裡的程式照算程式);紀錄從第二個母那棵樹的帳本讀,head_sha 落在第二個母往回第一母鏈 20 個提交內,紀錄那個提交包含第一個母而且之後只動簿記檔;分級是 high 時,那筆通過紀錄的「審過的內容」那一格也要算數(生效日前寫的不看,見 [[Systems/審過的內容]])。整段一個期限(`_DISP_BUDGET`),判不了或超時一律不認——這是放寬,跟表態閘超時放行相反。三輪設計審每輪都有找繞法的席實測打穿前一版:只驗第二個母(未審分支擺第一個母的假合併)、逐檔等於其中一個母(挑分支舊版檔退掉主線修補、改名藏刪檔)、紀錄只要對頂端有效(還原提交把內容退回主線舊版、借主線舊紀錄)。

不認(照舊擋)的形狀:起點全零或空樹(新分支首推)、沒給推送範圍(本機直接叫 check)、不是兩個母的提交(壓成單一提交的合併、章魚合併)——這幾種不適用;其中起點全零或空樹而目標是兩個母的合併提交時,原因後面接一句遠端還沒有這個分支、在這個分支用 --carry --branch <原分支>(2026-12-04,[[Projects/代碼審收尾順序_計劃]] 範圍 7),其餘不多接一句;其餘條件不成立時原因後面接「為什麼沒認」(合併提交被擋時改照〈嚴格旗標與紅燈怎麼分類〉那節講,不印這句)。放行訊息裡帳本來的分支名先清控制字元再印。帳本沒有簽章:在分支上手寫一筆指向自己頂端的 pass 一樣能過——直推主線本來就能手寫帳本,不是本案新增。

既有行為(本案沒改,測試時發現):目標分支自己名下的舊紀錄,只要之後只動簿記檔就有效——內容被還原成那個審過的舊版本也算(留痕證明的是「內容被審過」)。

REVISIT:2026-12-31 決定要不要擋「主線內容被整個還原成某個審過的舊版本、把之後的修補拿掉」:目前目標分支自己名下的舊紀錄會放行這種還原,強制覆寫推送主線時掛鉤又把起點改寫成分岔點、起點條件形同不檢查。

2026-12-11 補([[Projects/高風險改動要高風險審查留痕_計劃]]):分級 high 時,那一側有效的通過紀錄還要過審查等級那支判定(`_codeloop_record_tier_ok`),不算數就繼續試較舊的候選。都不算數、但有「版本有效只差分級」的候選時走補足規則(`_codeloop_merge_side_earlier_high`):那一側自己的提交上(不是第一個母的祖先、也不等於它)有一筆較早的 high 審查,就認最新那筆有效的,放行句會寫是哪一筆補的。較早那筆不要求「之後只動簿記檔」——它證明這個分支的高風險改動有人用 high 編制審過,之後的改動由最新那筆負責;限定不在主線上,是因為候選視窗伸得進主線歷史,不限定的話主線上任何舊的 high 紀錄都能拿來補。認到的那一筆(分級過關的、靠補足規則的都算)在分級 high 時還要過 `_codeloop_merge_side_cell`,看 [[Systems/審過的內容]] 那一格;那一格不算數就回它自己的原因、不再試較舊的候選。因為分級而整側不算數時只講分級那一句,不接在「無留痕」後面。逐筆候選的判斷拆成兩支小函式:`_codeloop_merge_side_cand_valid` 判版本上算不算數(時間不夠回判不了),`_codeloop_merge_side_tier_pick` 再比分級並記住最新一筆只差分級的候選;表態那一關不傳分級,只走前一支。

## 相關
- 設計稿:`docs/design/2026-07-04-pitfalls-code-loop.md`(design-loop 8 輪 K=3 收斂;qwen major 機械反證後 endorsed-after-refute)。
- 實作計畫:`docs/superpowers/plans/2026-07-04-pitfalls-code-loop.md`。

## 新增告警閘怎麼判（2026-09-13，[[Projects/新增告警閘_計劃]]，翻案 d4→d7）

> 白話：推送前多一道判定——這次改動有沒有帶進新的告警。舊債一概不管。

- **位置**：判定序列裡排在表態之後、留痕之前。**跟表態一樣不看風險分級**——「覆蓋每一次提交」是這件事的目的，只在高風險跑就不成立。既有的風險分級計算維持原樣（照舊快算、不跑檢查工具），這是獨立的一條路。算的部分在 [[Systems/pitfalls-lint-adapter]]。
- **兩類失敗分開，對齊既有的兩套慣例**：
  - **環境不可用**（工具沒裝、命令逾時、拉不到規則、版本代號解析不出、放行檔讀不了）→ 自動放行並自動記一筆帳，不要求人手寫說明；線上帶 --strict 時只有確定沒裝工具照舊放行，其他都擋。跟既有合約測試遇到環境問題的做法一致。
  - **真的有未放行的新增告警(只提示的那九條 Kotlin 規則除外,見 [[Systems/kotlin規則包]])、檔太大沒被檢查、預算不足沒跑到的命令** → 擋，逃生門是人手動放行並寫理由。
  - **檔太大不走自動放行**：那會變成「把檔案撐大就能繞過」的可重現繞道。大檔有自己的指紋（綁路徑不綁內容），登記過就不再擋、但照樣列出來讓人知道那支沒被檢查。**上限不是時間防線**（時間防線是預算）——實測同一支兩萬八千行的檔，ruff 0.05 秒、社群規則掃描器 105 秒，掃不掃得動是工具的性質不是檔案的性質。
  - **放行檔讀不了不可以當成「沒有放行紀錄」**：那會讓所有既有放行瞬間復活、整批擋人。(2026-11-02 起:這時作弊比對有候選就改成擋下、不自動放行,見 [[Systems/test-guard]]。)
- **放行**：`lumos lint-waive <指紋> --note "<理由>"`(2026-11-02 起理由去掉空白至少 10 個字,沒有互動終端時記成 AI 放的、要人 `--ack` 看過,見 [[Systems/test-guard]])，寫進 `.lumos/lint-waivers.json`（**這個檔要進版本控制**，只活在本機的話換台機器整批復活）。整條條款放行(`choice-clause:`,[[Projects/選擇點減輕人工負擔_計劃]])仍是每個存活各一筆,多兩欄:`clause`(哪一條條款)、`clause_confirmed`(找不找得到人確認過那一條的紀錄;假的在 `--list` 與健檢一直標出來,標過看過也照標)。讀改寫要上鎖——只做原子換名的話，兩個工作階段同時放行不同指紋，後寫的會整份蓋掉先寫的。
- **關得掉**：環境變數 `LUMOS_SKIP_LINT_NEW` 整道關(2026-11-02 起作弊比對例外:關閘時照樣在背後跑、有候選或比對出錯時留帳,用環境變數略過的一律留一筆,環境變數只認 1,見 [[Systems/test-guard]])；設定檔 `.lumos/config.json` 的 `lint_new` 區塊有三態（擋／只報告／關閉）與各項門檻。**設定不可以放 `.lumos/lint.json`**——那個檔的每個頂層鍵都被當成「副檔名→命令清單」嚴格驗證。
- **自動放行要被數**：健檢會唸「最近 30 天自動放行幾次、放行清單幾條」。自動放行是已知的繞道向量（把工具移掉或弄慢就能過；線上帶 --strict 時弄慢過不了），沒有人去數就等於沒有守衛。
- **誠實邊界**：它防疏忽不防惡意；整批重新縮排的提交會產生一批假新增（刻意選誤報不選漏擋）；零真專案實證。
- **逗號佔位符的命令多兩件事**(2026-11-06,[[Projects/Android的detekt推送前真的擋_計劃]] 範圍 2、3;佔位符本身在 [[Systems/pitfalls-lint-adapter]]):
  - **路徑含逗號或分號的檔**(detekt 拿這兩個字分 `--input`,整條會拒跑):從那條命令拿掉、其餘照跑,那支放進「檔太大沒檢查」同一組清單——擋,可逐檔放行,指紋跟大檔同形(`separator-path` 加分隔字元加路徑取雜湊);擋下訊息點名那支、印填好指紋的放行指令、說明改檔名也行。放行後列成「放行過、沒檢查」。**一條命令要檢查的檔全被拿掉時不准說乾淨**(判成沒被檢查,跟「一條都沒跑不准說乾淨」同一條規則)。舊 `{LINT_FILES}` 的命令不動。
  - **分批**:逗號佔位符換完後整條命令超過 100,000 位元組(UTF-8,含引號)就把檔清單對半切到每批都在上限內、各跑一次、合併結果——推送前只跑不用型別的規則,每支檔各自判,分批不影響結果。長度用真的替換結果量,不估算。舊 `{LINT_FILES}` 不分批。
  - **參數太長**:萬一還是超過(只剩一支檔、或命令本身就太長),開程序時系統回「參數太長」,執行入口接住、閘記成那條命令沒跑到並擋——跟預算沒跑到同類,不歸自動放行(工具好好的,是命令太長)。

WHY:[2026-10-06 附件種子第二輪]模式與首行必須同出凍結版本；共用 raw 解析器提供模式及物件，舊留痕消費者仍只取原模式對，避免影響分析另建解析器漂移。既有簿記程式例外測試子集已驗 5 案例25條全綠，不代表整個分支放行。[出處:[[Verification/2026-10-06_附件種子修復獨立驗收]]] [因:只共享目錄或副檔名仍有跨層分類不一致] [test:t_code_loop_bookkeeping_exec_mode_and_bom] [test:t_code_loop_bookkeeping_shebang_script_not_exempt]

WHY:[2026-10-06 角色功能驗收時間控制]凍結內容正確性不應同時承諾機器負載下三秒必讀完；兩個真 Git 功能案例顯式給30秒測試預算，正式3秒與期限降級仍由原專門案例驗。原斷言不改，不用自動重試掩盖紅燈。[出處:[[Verification/2026-10-06_附件種子修復獨立驗收]]] [因:可控3.1秒觀測使原內容案例必紅、充足測試預算使原內容斷言全綠] [test:t_review_role_changed_files_population] [test:t_review_role_reads_head_content_base_config] [test:t_review_role_file_cap_and_budget]

WHY:[2026-10-06 零角色預算先做讀取反例]budget=0 的真時間斷言曾紅，禁止 Git／選檔的探針也先0過2敗；沒有時間可用應先回超時空結果，不先耗設定與 metadata 查詢。此修復保留原零預算三秒斷言，沒有放寬正式預設時間。[出處:[[Verification/2026-10-06_附件種子修復獨立驗收]]] [因:耗盡預算後才檢查讓派工仍做無用讀取] [test:t_review_role_zero_budget_no_git] [test:t_review_role_file_cap_and_budget]

WHY:角色新增簿記查詢承接剩餘預算，不再自開固定timeout；一般角色改名仍取新路徑，只有被終點附件排除遮住的舊程式要保留 [出處:審查附件不作程式影響種子設計審r1] [因:小幅正預算會被新增查詢穿透，跨簿記改名也曾令角色輸入全空] [test:t_review_role_bookkeeping_remaining_budget,t_impact_diff_bookkeeping_boundary_rename]

WHY:[2026-10-06 第三輪角色統計補強]固定帳檔與未知首行終點也需要舊側角色證據；只對確定排除的目錄補償，不能兌現完整跨簿記改名承諾。採同一分類入口的「已確認」口徑，不另建簿記表、不改一般改名只取新側。[出處:code-review-artifact-impact-inputs/r3-correctness.md、r3-architecture.md] [因:避免角色消費者與影響分析消費者分岔，降低同類修復再次漏邊界] 防回歸：t_review_role_bookkeeping_rename_uncertainty，含三種真 R100、超限／逾期未知與角色不重複計數。

WHY:表態的來源座標必須共用引用驗證入口，避免同一個不存在的第三行在不同證據閘得到相反結果；本次只修座標計數，不把存在性檢查升格為語意正確性 [出處:source-coordinates 最小重現、r1設計審與countercontrol] 防回歸：t_refcheck_physical_dispositions。 [因:避免表態證據與引用檢查對同一來源座標矛盾]

## 架構對齊段多了目標架構兩鍵(2026-10-09,[[Projects/架構對齊可宣告目標架構_計劃]])

`pitfalls --diff --json` 的 arch_alignment 在專案宣告了 arch_targets 時才多 targets(節點→檔清單)與 warnings(壞宣告的固定警告);沒宣告的專案輸出逐字不變,files 的值型別也沒改。目標組的檔不找鄰居、沒有鄰居也照列,也不算張力候選。這一段只讀起點版設定、不讀節點、不載圖譜(會載圖譜的是另一段:改動碰到敏感寫法時的沒登記資安護欄提醒);規則內容由派工鏡頭附(見 [[Systems/arch-alignment-lens]])。code-loop check 用跟表態同一個範圍印「架構對齊基準:目標 <節點> N 支檔」,範圍內改了宣告或目標節點再多印一行,兩行都不改判定。

`pitfalls --diff --json` 的輸出改成無損跳脫(2026-10-09,[[Projects/架構對齊可宣告目標架構_計劃]] 代碼審 r2):行與段分隔、控制、雙向覆寫這幾類字元寫成 JSON 的 \uXXXX,讀回來的值不變。原因是檔名由被審分支決定,U+2028 原樣輸出時 code-loop check 與 pre-push 用逐行方式找 JSON 那一行會切壞,走 fail-open 放行。讀 diff 那一端同理(r3):解析 git diff 只照換行切行,不用 splitlines——它也在 U+2028、U+0085、單獨的 CR 切,內容或檔名帶這些字元時,一行新增碼會被切成「新增的前半」加「當成脈絡的後半」,風險寫法漏掃、分級被繞過。r4 再補兩處:git 輸出改用位元組讀(文字模式會先把單獨的 CR 換成換行),檔頭認得 git 加了 C 式引號的檔名(檔名含 tab、雙引號、反斜線時 git 整段包引號,原本認不得,那支檔的新增行被算到上一支檔頭上或整支消失);切行與檔頭跟派工鏡頭共用同兩支函式。

## pitfalls --stage(2026-10-12,[[Projects/後端工程提問與證據擴充_計劃]] S3)

計劃模式多一個 `--stage <階段>`:先列那一階段的需求風險面(表在 [[Systems/情境出題]]),再列開頭欄位 `pending_questions` 那一階段還沒結(待查、待人)的題,阻塞在前、不可逆其次、同級照題號數字;清單讀不懂照印風險面再回 2;`--json` 有題才多 `questions` 鍵、讀不懂多 `questions_error`。讀法只吃檔案文字、不需要筆記庫(做法見 [[Projects/待決問題改存開頭欄位_計劃]])。[test:t_qfm_stage_lists_open_questions]
REVISIT:2027-01-31 `--stage` 目前不列待決問題:開頭欄位版上線後把題目清單接回 `--stage`,還沒做就決定續做或撤案 [closed:2026-10-12 開頭欄位版上線:規格閘讀 pending_questions 擋阻塞沒結的需求與架構題,--stage 接回題目清單,見 [[Projects/待決問題改存開頭欄位_計劃]]]
不帶 `--stage` 時輸出不變;階段寫錯、或跟 `--diff` 一起用回 2(`--diff` 只收改動範圍、不接計劃)。綁的測試 `t_backend_qo_stage_facets_only`。`--stage` 的參數檢查(階段值、不能和 `--diff` 並用、要給計劃路徑)放在 `--stage` 自己的函式裡,讓主指令只多一個分支(推送前新增告警閘:主指令在合併基準時複雜度就已超標,這次只多 1)。

## 手動 code-loop check 的預設起點取最近的主線(2026-10-13)

WHY:手動 `code-loop check` 不帶範圍時,起點改成「主線候選合起來跟 HEAD 的最近共同祖先」(2026-12-04 起只剩分離 HEAD 或版本不是 HEAD 時這樣算;版本是 HEAD 而且 HEAD 是分支時改問 `_push_range_start`,見 [[Projects/代碼審收尾順序_計劃]] 範圍 1):候選沿用推送閘的 `_push_mainlines`(遠端取這條分支上游所在的遠端,沒有就用 origin),只多加本機 main/master(手動檢查在推送前跑,本機主線可能有還沒推的提交);不再照「先本機 main、再 master」的固定順序取第一個 [出處:2026-10-13 本會談實測:本機 main 落後遠端 52 個提交,範圍把別人已合併的高風險改動算進來、印出 tier=high] [因:推送閘的起點早就因同一個理由改成全部候選一起算,候選清單與挑法(`_push_pick_base`)都重用,不另立第三套主線判法(代碼審 r1 架構對齊席)] [不選:掃全部遠端(過期 fork 的 main 若含 HEAD,整條分支會被當成沒有改動而少擋,r1 單審席)、改成優先遠端 main(遠端可能落後本機未推的主線提交,一樣是固定順序)] [test:t_codeloop_default_base_prefers_newest_mainline]

2026-10-14 起算法本體搬到推送起點那一區成為共用的 `_lens_default_base(repo_root, tip=None, include_local=True, deadline=None)`,`_codeloop_default_base` 留成呼叫它的薄包裝(行為不變);第二個消費者是回頭重讀 v2 指紋在沒有遠端舊值時的分岔點(傳解析好的頂端、不加本機 main/master;推主線時推送前掛鉤給了遠端舊值,分岔點直接取頂端與遠端舊值的 merge-base,不經它),理由見 [[Projects/回頭重讀指紋不因主線前進失效_計劃]]〈做法〉3。改這支的候選或挑法時兩邊一起跑 `-k codeloop_default_base` 與 `-k reread_fp`。

REVISIT:2026-11-13 `_codeloop_guard_verdict` 算表態適用範圍那一步仍用 `_mainline_ref`(固定順序取第一個),本機 main 落後或有多個遠端時可能跟上面算分級的範圍不同;到期在一個本機 main 落後的工作樹各跑一次兩種範圍,不同就改成共用 `_lens_default_base`(`_codeloop_default_base` 是它的薄包裝;回頭重讀沒有遠端舊值時的分岔點也走它,改的時候 `-k reread_fp` 要一起綠),相同就刪這行(代碼審 r2 架構對齊席)

## code-loop check --keep-going(2026-10-14,[[Projects/推送前一次列出全部擋下原因_計劃]]〈做法〉5)

白話:`code-loop check` 本來是第一道沒過就停(安全證據 → Android 端到端驗收 → 合約測試 → 表態 → 新增告警 → 審查留痕,先中的先報;安全證據那一道只在有資安登記時出現、Android 那一道只在有 e2e 段時出現);帶 `--keep-going` 時每一道都判完(2026-10-27 起有 e2e 段時多一道 Android 端到端驗收,共六道)、每道擋下各印各的原句,推送前掛鉤用它一次看到這個 ref 的全部原因。不帶旗標時行為與輸出一字不變,CI 與其他呼叫者不受影響。例外:四本帳讀不完整時,在這幾道之前就擋下,只報那一種,後面都不判([[Systems/分段帳]])。

WHY:判定函式裡所有 return 都經過同一個收尾函式 `_fin`:keep-going 下擋下累積進清單,清單非空就回擋下(第一筆的欄位、`blocks` 清單、tier 一律是算出來的分級),清單是空的才照原樣放行——放行站點(pitfalls 失敗、沒有 JSON、例外、tier 不是 high、留痕有效、留痕過時但屬簿記豁免、留痕被環境變數跳過、合併側放行)的意思變成「這一道過了」,不能蓋掉前面記下的擋下 [出處:[[Projects/推送前一次列出全部擋下原因_計劃]] 第一輪設計審(代碼審內部放行蓋掉擋下)] [因:收集模式下最大的風險是某個放行站點直接回傳、把前面記下的擋下吞成放行] [test:t_code_loop_keep_going_pass_sites_keep_blocks]

WHY:keep-going 下 pitfalls 失敗時,表態(要 pitfalls 的資料)與代碼審留痕(要 tier)照舊 fail-open 不判,新增告警閘只看改動範圍,照跑;合約測試先紅時照樣算分級、判後面幾道,兩個合約測試擋下點(一般的、與帶低風險提醒旗標卻算出 tier=high 重跑的那個)都記成 `bound_tests`。所以推送前(掛鉤一律帶旗標,2026-12-20 起不再讀 lumos 原文判認不認得,[[Projects/拆掉推送掛鉤配舊版lumos的相容_計劃]])比直接跑 CLI 嚴:pitfalls 失敗又有新增告警時,不帶旗標放行,帶旗標擋下 [出處:[[Projects/推送前一次列出全部擋下原因_計劃]]〈做法〉5;第一輪代碼審正確性席要求寫明這個差異] [因:一次列出全部原因,前提是每一道在它需要的資料拿得到時都判] [test:t_code_loop_check_keep_going] [test:t_code_loop_keep_going_pf_fail_stricter]

WHY:收集模式的分流(唯一收尾 `fin`、「這一道擋下」`hit`、pitfalls 失敗時照跑新增告警閘)集中在 `_CodeloopKg`;跑 pitfalls 取分級那一步拆成 `_codeloop_pitfalls_tier`。判定函式的複雜度 40→32(改動前 35);之後接上安全證據那一步多一個分支,ruff C901 量到 33 [出處:第一輪代碼審通才席:新增告警閘把這支的 C901 當成新告警擋下] [因:放行站點不經收尾的守衛照舊成立(每個回傳是 `_fin(...)`,或 `hit` 指派的變數、而且緊接在判它非空的 `if <那個變數>:` 底下——不帶旗標時 `hit` 回的就是 `fin(v)`,帶旗標時回 None,無條件 `return` 那個變數會讓整個判定函式回 None、下游 `.get` 崩);函式定義那一行多了參數,指紋已經變了,所以另用 lint-waive 附理由留痕] [test:t_code_loop_keep_going_pass_sites_keep_blocks]

輸出契約:文字模式最後多印一行 `LUMOS-BLOCKS: <reason_kind 以逗號分隔>`(沒有擋下時是空的),是推送前掛鉤唯一的機讀通道(掛鉤只記種類,句子由 `push-summary` 翻,見 [[Systems/bound-tests-gate]]);`--json` 不印這一行,改多一個 `blocks` 清單(每筆 `reason_kind`、`reason`),`blocked`、`reason`(第一筆)照舊。合約測試狀態那幾句照「合約測試有沒有記成擋下」選:沒記成擋下(低風險只提醒)就照印「只提醒不擋」。治理帳照舊一次判定一筆 `code-loop` `blocked`(統計的筆數意義不變),`extra` 多一個 `blocks` 種類清單。例外:帳讀不完整那條路沒有 `blocks` 清單、也不寫這筆事件(四本帳任一本壞就直接擋下返回,不去試寫;治理帳自己可能還寫得進去)。掛鉤那一頭怎麼讀見 [[Systems/bound-tests-gate]]〈推送前一次列出全部擋下原因〉。

## 工具鏈本 repo 的代碼審鏡頭範圍(2026-10-15,[[Projects/工具鏈代碼審資安與資源鏡頭範圍_計劃]],決策 d8)

`lumos loop next` 對 `code-` 開頭的編號,在帳本所在 repo(或 `--repo`)根有 skills/lumos-project-notes/SKILL.md 時,緊接在「應派」席位之後多印一行固定的「鏡頭範圍: 帳本所在 repo 是工具鏈本 repo——被審分支也在這個 repo 時,派資安席照 templates.md §7.8〈工具鏈三類〉、派併發與資源鏡頭改資源、§3 第 1 點併發兩問不問;審別的 repo 的分支時看那個 repo 的根自己判(消費專案照舊)」(用條件語氣,因為那一行看的是帳本所在 repo,寫成命令語氣會讓審消費專案分支的人照貼、少審;帶 `--repo` 時判的是 `--repo` 那個目錄,開頭照實寫成「--repo 指的 repo 是工具鏈本 repo」);`--json` 常駐兩欄:`lens_scope`(`toolchain` 或 `default`,讀 JSON 的人不必分辨沒欄位與預設)與 `lens_scope_root`(判別用的根是哪一種:`ledger` 是帳本所在 repo、`--repo` 是 `--repo` 指的目錄;只講根是怎麼來的,被審 repo 是不是同一個仍由編排者看)。設計審編號、沒連字號的舊 `code…` 編號、算 root 或判別丟例外時都不印、取 `default`;編號只看開頭是不是 `code-`,所以 `code-`、`code- x`、`code-　x` 也當代碼審;判別只看那一個根目錄上的那支檔是不是一般檔、不往上找,SKILL.md 是目錄、壞符號連結、`--repo` 不存在都取 `default`;退出碼與其他輸出不變。跨 repo 派工時這一行看的是帳本所在 repo,被審 repo 由編排者自己看(範本的填空寫明,範本的家見 [[Systems/每輪修補差異派工]]);不要為了這一行帶 `--repo`,它也是在審材料等的解析根。

工具鏈資安範圍那條 RULE 的判別邊界(照程式行為寫的說明,不是使用者裁定的內容,不帶那條 RULE 的效力):判別看的就是上一段那支檔,所以沒有 `.git` 的副本、`--repo` 指到子目錄、從 repo 外跑都判成消費專案,方向是多審;反過來,任何 repo 根放一支同名空檔就會被判成工具鏈,這屬刻意手法,照那條 RULE 的「刻意多步偽造不防」歸範圍外,不為它加機制。

測試 t_loop_next_lens_scope_toolchain_vs_consumer、t_loop_next_lens_scope_design_untouched、t_loop_next_lens_scope_fail_open、t_loop_next_lens_scope_loose_code_ids、t_loop_next_lens_scope_marker_odd_kinds、t_loop_next_lens_scope_root_kind。

## 每個分級都講要派誰(2026-10-15,[[Projects/記帳與迴圈工具小修_計劃]] 第 6 節)

WHY:`pitfalls` 的人可讀輸出在 `tier:` 那行下面多印「這級仍要代碼審:<席位(要求)>」與開審指令,席位從應派名冊 `_TIER_ROSTER[("code", tier)]` 讀(`_pitfall_tier_review_lines`),`--json` 不動 [出處:後端示範代理把 standard 讀成不用審,補審抓到 1 major] [因:輸出只講分級、沒講分級的意思] [test:t_pitfalls_tier_prints_review_seats]

## 角色鏡頭認得 React(2026-10-15,[[Projects/前端框架從vue分出_計劃]])

`.ts/.js` 的棧鍵多了 `react`(依賴只有 react 家族的前端),`_review_role_for` 把 vue 與 react 兩個棧鍵都判前端(`_ROLE_FRONT_KEYS`),所以 React 專案裡沒有 `.tsx` 副檔名兜底的 `.ts` 也拿得到前端卡。`.tsx/.jsx` 仍先靠副檔名判前端,行為不變。測試 t_review_role_react_ts_frontend。

## 角色鏡頭認得 Kotlin 伺服端(2026-10-15,[[Projects/前端框架從vue分出_計劃]] 決策 d2)

`.kt` 檔沒有畫面匯入時,改用跟棧別題同一支判定(見 [[Systems/棧別提問表態閘]] 的 Kotlin 那段)看建置檔外掛:判成伺服端就給後端卡,其他照舊判不出。派工路徑讀的是起點版:建置檔候選併進批次讀取清單,受同一個檔數上限與時間預算管。這翻掉 [[Projects/代碼審前後端角色鏡頭_計劃]]〈已知限制〉裡「Kotlin 後端判不出」的設計取捨。`.java` 維持「沒有 android 匯入就判後端」、不看建置檔:Java 那邊沒有誤判回報,而 Kotlin 在 Android 的資料層、ViewModel 大量沒有 android 匯入,不能照抄 Java——兩套判法是刻意的。建置檔超過讀取上限時停在那一層判不出(見下面 r2 那段;r3 起只對建置檔與 package.json 這樣做,被審的原始檔沒讀照舊判不出)。測試 t_review_role_kt_spring_backend。

## 測試檔判定認得 *.test.* 與 __tests__/(2026-10-15,[[Projects/前端框架從vue分出_計劃]] S43)

推送前分級、棧別題、角色鏡頭與架構對齊共用的測試檔字面樣式(`_PITFALL_DIFF_TEST_PAT`;2026-12-17 起提問類改經 `_scan_test_path` 問,見本節最後一段)多認 JS/TS 的兩種主流寫法:檔名帶 `.test.` 與 `__tests__/` 目錄(Jest/Vitest 預設的比對)。原本只認 `.spec.`,React 專案的 `App.test.tsx` 會被當成產品程式拿題目與風險型樣。點號與目錄斜線都要在,`latest`、`contest`、`attest` 這類名字不受影響;這個 repo 與 order-web 裡命中新樣式的檔全是真測試(2026-10-15 用 git ls-files 核對)。測試 t_pitfalls_test_pat_js_conventions。

代碼審 r1(2026-10-15)折入:角色路的分類迴圈也算進預算——超時就停用讀到的內容,剩下的照既有規則退回只看副檔名並標 `timed_out`(每支檔的讀檔函式把當下那份讀取結果綁進參數,迴圈中途換掉也不會讀錯);時間來源是 `_review_roles` 的 `now=` 參數(預設真實時鐘,照 `_drift_old_sentence_check` 的先例),測試傳虛擬時鐘,預算判定的測試才不會在高負載下時紅時綠;一份建置檔的判定以文字記憶,不每支 `.kt` 重掃;批次讀取帶整批 16MB 上限(`_ROLE_MAX_TOTAL_BYTES`)。不可逆提示那份掃描(`_scan_diff_for_irreversible_hints`)改用同一個測試檔判定(現在是 `_scan_test_path`),不再留一份舊副本;判定另認檔名本身就是 `test.*`/`spec.*` 的檔。測試 t_review_roles_kt_build_verdict_memo、t_review_roles_classify_loop_respects_budget、t_review_roles_batch_total_bytes_capped、t_test_pat_bare_names_and_irreversible_shared。

代碼審 r2(2026-10-15)折入:角色路的批次讀取對「物件在、但超過單檔或整批上限沒讀」的檔回空字串(在但讀不了,停在那一層判不出),跟工作樹路徑同語意——原本回 None 會被當成沒有這個檔往上找,Android 子模組建置檔超限、根是 Spring 時被判成後端;角色與 Kotlin 判定用的匯入樣式行首空白只收空格與 tab(`^\s*` 搭多行旗標一大段空行會二次方回溯,全檔由 t_no_multiline_caret_whitespace_star 守);測試檔判定裡「檔名本身是 test/spec」只認小寫加 JS/TS 副檔名(`Test.tsx` 元件、`test.py` 正式檔不算),repo 根的 `tests/`、`test/` 也算。測試 t_review_roles_oversize_build_stops_not_climbs、t_review_roles_total_cap_stops_not_climbs、t_role_import_regexes_blank_lines_fast、t_test_pat_lowercase_test_ext_only。

代碼審 r3(2026-10-15)折入:批次讀取「在但沒讀 → 空字串」只給建置檔與 package.json(`_role_marker_file`);被審的原始檔(.java、.kt…)超過單檔或整批上限沒讀時維持 None、判不出——空字串會讓 .java 走到「沒有 android 匯入 → 後端」。問大小的 `_nodehome_cat_sizes` 遇到含換行的路徑整批回 None(跟 `_nodehome_cat_blobs` 一樣,避免輸出行數錯位)。測試檔判定的 `test_` 只認檔名開頭或 / 之後(contest_form.tsx 不算)。測試 t_review_roles_huge_source_stays_unknown、t_review_roles_total_cap_source_stays_unknown、t_nodehome_cat_sizes_newline_path_whole_batch_none、t_test_pat_test_underscore_anchored。


2026-12-17([[Projects/原始碼集分類統一判測試_計劃]]):「這支檔算不算測試、要不要出題」改問 `_scan_test_path`——字面樣式照舊,再加 Gradle 預設版面的測試原始碼集(`testDebug`、`androidTestDemo`、`commonTest` 這類資料夾底下的 Kotlin、Java 檔;名字規則與會認錯的情況只寫在 [[Systems/gradle模組認法]])。問它的是提問類:棧別題與情境題出不出、決策列、角色鏡頭算不算、平台排除、不可逆提示、沒登記資安護欄的提醒,以及推送前分級後段逐檔的三處。專案在主線設定的 `source_sets` 宣告成測試的資料夾也不出題、宣告成正式碼的照出([[Projects/原始碼集專案宣告_計劃]];入口各讀一次主線可信版本、當參數傳給 `_scan_test_path`;不可逆提示那一處不傳,照名字規則;規則寫在 [[Systems/gradle模組認法]]〈專案宣告〉)。刻意不跟的(這幾處也不讀宣告):

- 逐行掃風險型樣的那一段照舊只用字面樣式——測試原始碼集裡的危險寫法照掃、照算進風險分級。名字規則裡「以 Test 結尾」那一半沒有官方保證(產品風味叫 `abTest` 時是正式碼),認錯時少掉的只能是提問,不能是分級。
- 架構對齊與舊檔清單(`_arch_code_file`、`_arch_alignment_hints`)與 `_stack_changed_ok` 本體照舊用字面樣式(情境段是在它外面多問一次 `_scan_test_path`):變體與跨平台測試資料夾的檔照舊會被拿去對齊(多問)。後一半裁成不跟(舊檔清單的條款明訂含這類檔,代價是多問、不少查),見 [[Projects/原始碼集專案宣告_計劃]]〈不做〉。
- 新增告警閘照舊照規則包的檔案樣式認測試(只認 `src/test`),跟風險掃描對這些檔的答案不一致;規則包樣式是另一份真相來源。後一半裁成不收,見 [[Projects/原始碼集專案宣告_計劃]]〈不做〉。

## 前端面、infra 題組與測試基礎設施路徑(2026-10-15,[[Projects/前端知識與風險詞_計劃]])

- `pitfalls --stage` 與計劃模式:計劃全文提到前端字樣(`_REQ_FE_WHEN`)時多列 role 為 frontend 的十個需求風險面;計劃模式多印一段「前端面」、`--json` 多一個 `frontend_facets` 鍵;`--check` 在 ✓ 與 ✗ 兩條路都多印一行「提醒:」開頭的前端提醒,回傳碼不變。前端字樣只決定多列題,不決定設計審方向。內容源在 [[Systems/情境出題]]。
- `_stack_key_for_file` 第一條規則:`.sh` 與 `_TEST_INFRA_PATH_RE`(`e2e/` 資料夾而且那個 e2e 不在 src、lib 底下,或 `.e2e.` 檔名)裡的 sh/py/ts/js 家族 → `infra`(`_is_test_infra_file`;題目見 [[Systems/效能檢核目錄]]),其他副檔名照原本的棧;前端框架分流排在它之後。根目錄的 `tests/e2e/…` 沒被 `_PITFALL_DIFF_TEST_PAT` 擋(它比 `/tests?/`),也落在這條。(2026-10-15 起根目錄的 tests/ 也算測試目錄,根目錄 tests/e2e/… 跟巢狀的一樣整支當測試檔排除;直接問 _stack_key_for_file 仍回 infra)
- `_pitfall_diff_collect` 掃代碼型樣時問 `_skip_product_claims`:e2e 樣式內的檔都不掃,只有 kt、java、cs、swift、dart 這類有自己語言題的程式檔照掃(e2e 腳本與種子 SQL、compose 不問交易包裹、分級不因它變 high;`db/seeds`、`scripts/seed-prod.sh` 不在樣式內,照掃);只跳 claims 那一圈,`_stack_changed_ok` 不動(它也給棧別觸發用)。`scripts/deploy.sh` 這種不在樣式內的腳本照掃。
- 架構對齊對照檔排除原封不動的工具自帶檔(見 [[Systems/arch-alignment-lens]])。
- 綁的測試:`t_pitfalls_stage_frontend_facets_listed`、`t_pitfalls_spec_mode_lists_frontend_facets`、`t_pitfalls_check_frontend_hint_keeps_rc`、`t_stack_key_e2e_path_is_infra`、`t_pitfalls_diff_e2e_sql_not_product_claim`、`t_pitfalls_diff_plain_shell_sql_still_claimed`、`t_test_infra_path_skips_e2ee_source`、`t_test_infra_data_files_no_stack_key`。

- 2026-10-20 code-loop check 多一道安全證據(reason_kind `security_evidence`),排在所有放行早退之前、不看 tier;沒登記資安護欄的專案不判;2026-12-24 起改動碰到敏感寫法時由 `_secgap_diff` 多印兩行提醒、`--json` 多 `security_gap` 鍵,不進分級([[Projects/資安檢查補三個缺口_計劃]])。說明的家在 [[Systems/安全證據閘]]。
- 2026-10-20 `--stage` 的觸發判法收成 `_facet_triggered`:既有各項照舊用 `when`(任一條命中);資安七項改用選填鍵 `triggers`(`[{"words": [...], "min_distinct": 2}, {"words": [...], "min_distinct": 1, "plus_any": [...]}]`,任一條規則成立就觸發),一項只能有其中一個;選填鍵 `hint` 由通用迴圈在問題句後多印一行。`--stage --json` 照舊原樣序列化整列,新項多 `triggers`、`hint` 鍵、沒有 `when`,既有各項逐字不變(`t_secq_s08_s11_existing_unchanged`)。表的內容源在 [[Systems/情境出題]]。

## 新增告警那一步接作弊比對(2026-11-02)

- 新增告警那一步多接測試防竄改比對,判法與取捨在 [[Systems/test-guard]]。這一層只管兩件事:判定函式把要寫的治理帳放進回傳值、由這一步寫(照「判定函式不直接寫帳」的既有慣例);擋下與放行小結怎麼印。
- 擋下訊息:作弊候選(`tq/` 開頭)最多印 50 條,每條附「該確認什麼」與填好規則和檔名的放行指令,超過時印列出全部的指令;其他告警照舊印 8 條。比對沒跑完、放行檔讀不了各講各的,後者不印放行指令。
- 放行小結:設成 warn 時新增告警逐條以「提醒:」開頭印(推送前掛鉤在放行路徑只轉印命中轉印樣式的行:提醒、受波及合約測試、表態閘、安全證據、新增告警閘);只有比對在跑、沒有檢查命令時不印「跑了 0 條檢查命令」;還沒人看過的 AI 放行,擋下與放行都印一行提醒(跟 Android 端到端驗收同一個位置)。

## 代碼審記通過前先跑新增告警與表態兩道(2026-11-06,[[Projects/Android寫法寫完當下自動檢查_計劃]])

白話:以前機械檢查要等推送才跑,審查迴圈可以先記「通過」、推送時才發現有新增告警;現在 `code-loop pass` 寫留痕之前先跑推送前那兩道,不乾淨就不准記。另給 `lumos lint-new --diff` 讓派審查席之前自己先查。

- 判定沿用推送檢查同一支判定函式:收集模式(每道都判完)加「只跑兩道」選項,所以兩道的判法、起點等於 HEAD(或頂端已在主線上)直接放行、算不出起點記放行帳、工具沒裝自動放行記帳、pitfalls 失敗時新增告警照跑,都跟推送前同一條路。不帶這個選項時判定一字不變。
- 擋下時每道印推送前同一段擋下訊息(含放行指令與補表態指令),再多印一段「代碼審還不能記通過」與重跑 pass 的指令;治理帳的閘名是 `code-loop-pass`、種類 `blocked`(`extra.blocks` 帶這次擋下的種類),撤除條件數的是這一種。`code-loop skip` 不跑這兩道。
- 用法上要知道:pass 之後又提交程式、再 pass 一次時,舊表態綁的是舊提交,會被表態那道擋下;照擋下訊息重答表態再 pass(推送前閘本來就會在這裡擋)。
- `lint-new` 的輸出:擋下逐條印「檔:行、規則訊息」與填好指紋的放行指令,最多 20 條,其餘提示加 `--all` 全部列出(不指去會寫治理帳、真跑合約測試的 `code-loop check`,代碼審 r1 正確性席);沒檢查到時印哪條命令沒跑,確定沒裝工具就寫「沒裝 <工具>」(怎麼算確定見〈嚴格旗標與紅燈怎麼分類〉;整專案命令看它轉接哪支工具,看不出就印那一項自己記的原因),結尾一句「這次沒有被檢查,不算乾淨」;只給一個版本時提醒要給兩端。--diff 與 --worktree 這兩條檢查路徑不記帳(--record-stop-block 例外,只記收工擋停),所以環境不可用時不沿用判定函式「已自動放行並記帳」那句話。

2026-12-11 補([[Projects/高風險改動要高風險審查留痕_計劃]]):那兩道算出來的分級現在順手交給留痕驗證(`_codeloop_pass_mech` 回傳多帶分級),不另算一次。分級 high 而且規則生效時多擋兩種:工作目錄沒有審查帳(代碼 high-needs-loop,帶不帶 `--loop` 都拒)、迴圈定錨不是 high(代碼 tier-mismatch,排在輕量形狀判定之前——那邊的擋下會叫人開 standard 迴圈,在 high 的改動上照做又會被這條拒絕)。

## 代碼審記通過前的選擇點預判(2026-11-21,[[Projects/代碼審通過前自動跑選擇點_計劃]])

WHY:`code-loop pass` 在新增告警與表態兩道之後、留痕驗證之前,多一道選擇點預判(`_codeloop_pass_choice`),只讀帳與掃語法樹、不跑測試 [出處:[[Projects/代碼審通過前自動跑選擇點_計劃]];使用者 2026-11-21 裁「pass 只預判不跑測試」] [因:選擇點的處置會改非簿記檔,必須在記通過之前做;受波及合約測試那條方針「跑測試的閘掛 check 不掛 pass」照守] [不選:pass 內自動跑 choice-kill(最壞 20 分鐘以上、違反方針)] [test:t_codeloop_pass_choice_blocks] [test:t_codeloop_pass_choice_skips]

- 呼叫關係:`_codeloop_pass_choice` 跟推送前的 `_spec_gate_push_check` 一樣直接呼叫 `_choice_push_round`(多傳 `site="pass"`),不經 `_codeloop_guard_verdict`;那一圈本來就是推送前規格閘的一段,`site` 參數就是為這個呼叫端加的(代碼審 r1 架構對齊席標 ⚠,判為不是跨層直呼)。
- 分支名用共用的 `_redbase_branch_name`。範圍照推送前掛鉤的輸入模擬一次推送:遠端舊值=本機追蹤的 `refs/remotes/<遠端>/<分支>`(沒有就全零),交給推送前那一圈 `_choice_push_round(..., site="pass")`;專案沒宣告語言表裡任何語言的平台就直接放行不印字,detached HEAD、沒有遠端,或有多個遠端卻沒有 origin、分支也沒設上游(判不出要比對哪個遠端,訊息教 `git config branch.<分支>.remote`),都印一行、留給推送前判。
- 擋下:照推送前原文印原因,再印 `_CHOICE_PASS_TAIL` 那句出口(同新增告警與表態兩道的做法),記 `code-loop-pass` 擋下(`blocks` 帶 `choice`);判定本身見 [[Systems/規格閘]]〈選擇點的 pass 預判〉。

## 高風險改動要高風險審查留痕(2026-12-11,[[Projects/高風險改動要高風險審查留痕_計劃]])

推送閘原本只看這一版有沒有通過或跳過的紀錄,不比那次審查開的是哪個等級,輕量迴圈的通過紀錄也能讓判 high 的改動推上去。現在分級 high 時,通過紀錄要帶迴圈編號、而且迴圈定錨剛好是 high 才算數;跳過的紀錄照舊算數(那是帶理由、會被統計的出口)。

- **證據怎麼來**:記通過那一刻把迴圈編號與定錨分級抄進本機紀錄檔與治理帳事件(沒值就省略欄位)。推送閘比分級只看紀錄欄位,不看審查帳的內容——消費專案的審查帳不進版控,拿它來判本機與 CI 會不一樣(開頭另外確認四本帳有沒有缺,那一步不看內容判分級)。
- **三處同一支判定**:同版、紀錄之後只多簿記提交、合併提交認合進來那一側,都走 `_codeloop_record_tier_ok`;它只算不印,原因句有三種(沒帶審查迴圈、沒記審查等級、定錨不是 high),都以推送前掛鉤記逃逸帳認的那串字開頭(`t_codeloop_tier_reasons_keep_escape_prefix` 盯),換開頭會讓逃逸帳靜默失效。
- **不追溯,也是停用開關**:生效日比的是紀錄時間(被記通過那個提交的提交時間)。環境變數 `LUMOS_CODELOOP_TIER_MATCH_SINCE` 設成遠期,推送閘比對停、記通過時「迴圈等級不是 high」那種拒絕也停;應急回退用它(本機與 CI 設定都設),不改常數、不用 git revert。例外:2027-01-02 起,用過代碼審迴圈的專案在沒有審查帳的地方記通過照樣會擋,那是另一條規則([[Systems/審過的內容]]),這個環境變數停不了它,要停就改那條自己的生效日常數。
- **生效日被推遲不靜默**:環境變數讓一筆照常數本來不算數的紀錄算數(或本來會拒絕的記通過放行)時,往 stderr 印一行以「提醒:」開頭的字(推送前掛鉤放行時只轉印命中特定字樣的行,這個開頭在裡面),並在代碼審這道閘記一筆 warned 事件,內文以 tier-match-since-overridden 開頭,不去重。發事件只有 `_codeloop_tier_deferred_event` 一處,推送檢查認紀錄的三條路與記通過都走它。事件記在這道閘而不是審查帳事件那邊,所以寫在這一篇。
- **環境變數的值寫壞不靜默**:有設但讀不動(不是真的日期、也不是帶時區的時間)時照常數判,並往 stderr 印一行提醒(`_codeloop_tier_env_warn`,推送檢查與記通過各叫一次)。環境變數只在 `_codeloop_tier_env_key` 一處讀,取值與提醒都問它:原本兩邊各判一次,日曆上沒有的日期(例 2099-02-30)長得像純日期、補上時間後才讀不動,取值退回常數而提醒不響。退回常數是照同類先例;多印這一行是因為這個變數是應急停用開關,寫壞了會以為關掉、其實沒關。
- **紀錄時間讀不動時拿當下比**:空的、沒這個欄位、不是字串、沒帶時區,都拿判定當下的時間當紀錄時間(決策 d10 寫明這個例外與適用條件;d10 說的「唯一」只到 2026-12-28,[[Systems/審過的內容]] 那一格也這樣判:時間讀不動就照現在判,不當成舊紀錄;它沒有環境變數開關,停用要改程式裡的生效日)。同類的兩條生效日先例是「讀不動一律照新規則」;這裡不同,因為這份有「開關一設、所有生效的地方一起停」的回退要求,照先例寫的話壞時間的紀錄會是開關關不掉的一類。工具自己寫的紀錄一定帶時間,會走到這裡的是手寫或損壞的紀錄。
- **測試怎麼不看日曆**:測試總檔開頭把環境變數預設到遠期,既有測試停在生效前;新測試用過去的日期讓規則生效,要比常數的用寫死在 2090 年的紀錄時間。2026-12-11 把常數暫設成過去日期跑過 31 支會碰到 high 分級與代碼審的既有測試,沒有一支因此變紅。

## 新增告警閘放行小結補兩句(2026-12-19,[[Projects/測試沒跑或跑壞時輸出講原因_計劃]])

`_cl_say_lint_ok` 原本在閘關掉(`off`)與沒檔可查(`no-files`)時一個字不印,跟「檢查過、乾淨」分不出來;現在關掉印「提醒:新增告警閘:這次關掉沒檢查(原因)」,沒檔印「新增告警閘:這次改動沒有它要查的檔」。這兩句與既有「沒宣告檢查工具」那一句一起抽在 `_cl_say_lint_quiet`(`_cl_say_lint_ok` 先問它,不讓原函式複雜度超過門檻)。推送前掛鉤的放行轉印樣式加了「新增告警閘」一詞,乾淨那一行從此也轉印得出來(合約測試閘那幾句的家在 [[Systems/bound-tests-gate]])。

## 記通過前看最後那次修補有沒有人看過(2026-12-22,[[Projects/末輪修補複看_計劃]])

WHY:代碼審最後一輪有重大問題而且修了東西,`lumos code-loop pass` 擋下,要再開一輪複看輪只看那次修補 [出處:使用者 2026-12-22 核可] [因:沒人看過最後修補的迴圈後來出事的比例較高,而修補本身常帶新問題] [不選:只印提醒不擋、整份重審、只記錄不擋([[Projects/留痕驗過審查_計劃]] 的舊裁定,這條取代它)] [代價:一個月約多 20 輪,每輪一到兩席] [test:t_fix_recheck_pass_blocks] [test:t_fix_recheck_pass_after_clean_round]

2027-01-02 起不只重大問題(生效前就開始、而且確認沒用過新材料的迴圈另有 7 天過渡):最後一席看過之後,程式、測試或手冊又變了就要補看,上限後第一輪同樣不用人裁,見 [[Systems/審過的內容]]。

- 檢查在三條路都做:凍結判定過了、判定沒過但人裁接受風險(接受的是當時那一版,之後內容又變就擋,見 [[Systems/審過的內容]])、沒有凍結判定的輕量迴圈。要不要複看由 [[Systems/loop-convergence-recording]] 講的那支決定函式回答,這裡只照結論擋或放。
- 擋下訊息只印當下走得通的出口:沒到上限只有開複看輪與 skip;剛好到上限多一個接受風險(人裁到上限才記得了;治理帳讀不到時不提,因為記了會被拒);超過上限而還沒有人裁,只剩記人裁與 skip;人裁了再開一輪之後,出口回到開複看輪、接受風險與 skip [test:t_fix_recheck_exits_match_round]。
- 判不了就擋,不當成沒事:審查紀錄的時間或欄位壞掉(含最後一輪嚴重度缺了或讀不懂)、輪次順序亂了、超過上限而治理帳讀不到。合併留下的重複列打亂輪次時也算順序亂,不自己去重(去重會認錯最後一輪)。輪次順序亂要在這裡擋,因為凍結判定比的是指紋集合,合併打亂順序照樣對得上 [test:t_fix_recheck_scrambled_rounds_block]。
- 人裁接受風險而放行時,印出那次修補沒有人看過,並補寫一筆收斂記號:處置閘那次因為要複看沒寫,不補的話逃逸統計會少掉這種迴圈 [test:t_fix_recheck_accept_risk_passes]。
- 生效日前開的迴圈與已寫的留痕照舊有效;環境變數 `LUMOS_FIX_RECHECK_SINCE` 能改生效日,但只有測試執行器認 [test:t_fix_recheck_scope]。

## 專案宣告的敏感路徑也會升 high(2026-12-19,[[Projects/人工指定高風險路徑_計劃]])

白話:分級原本只認幾種寫法,改到付款、訂單狀態這類程式時照樣說沒命中([[Issues/付款與並行的程式改動沒被判成高風險]])。現在專案可以在 `.lumos/risk-paths.json` 自己列敏感路徑,改到清單裡的檔、或改到清單檔本身,這次改動就升 high。宣告檔怎麼寫寫在 lumos-project-notes 的代碼審與推送那一份與指令參考,這裡只記程式看不出來的理由。

- **為什麼用路徑、不用程式長相**:拿四個公開電商庫 828 個提交量過,用付款字樣當升級條件,六次有五次是誤判(帳單地址欄位、畫面文字、改名搬家),而且每十個提交就多一個要過最高級審。並行寫法誤判少但量太小;最危險的那種(先讀、判斷、再寫,完全沒用鎖)沒有任何長相可比,只有知道那支檔是敏感區才抓得到。長相只拿來提醒人補清單,那一半還沒做(見下面的回頭條件)。
- **為什麼讀主線分岔點那一版**:讀被審分支自己的版本,分兩次推送就能先拿掉清單再改程式。代價是清單合進主線前不生效,第一次加清單的分支自己不受它管。
- **為什麼不只讀一版、主線頂端一律併**:只讀分岔點那一版時,本機 main 落後又沒設上游,分岔點會算到還沒有清單的舊提交,整份清單讀不到;只讀被推分支自己那一版時,分支拿掉清單就躲得掉。原本是照範圍的形狀逐種補(範圍起點是另一個提交時併起點那一版、範圍從空樹算時併主線頂端),連兩輪代碼審被沒補到的範圍形狀打穿(跟主線沒有共同祖先的分支第二次推送、本機 main 落後而分兩次推),所以改成不看範圍形狀:本機找得到的每一個主線頂端(含只存在於遠端追蹤分支的)一律併,有分岔點時再併範圍起點那一版,樣式取聯集,只會多升。同類工具(GitHub 與 GitLab 的 CODEOWNERS)一律讀合併目標分支那一份;這裡在推送前拿不到「目標分支」這個概念,用本機看得到的主線頂端頂上。主線不叫 main 或 master、遠端也沒設 HEAD 時主線頂端一個也列不到,第三輪代碼審被「新分支第一次推、一個提交拿掉清單又改付款的檔」打穿,所以再併遠端已有的提交(被推的提交裡不在任何遠端追蹤分支上的那些的父提交,新分支推送時找哪些是新的常見寫法);補讀失敗只代表少併,分岔點那一版的清單照比(原本整份丟掉、只看終點那一版,也被第三輪打穿)。第四輪又被「主線叫別的名字、分支開出去之後主線才加清單」與「遠端已有的提交超過上限時連主線頂端一起丟掉」打穿,所以認合併目標不再靠名字:每條遠端追蹤分支的頂端都併(一次 `cat-file --batch-check` 查各頂端的清單物件編號、照內容去重,大家通常同一份);每一類補讀各自失敗、各自略過,不丟其他類讀到的。跟已經讀過的版本是同一個提交的不重複讀,常見流程宣告檔還是只讀一次。代價:遠端任何一條分支的清單都併進來,別人的分支把清單寫寬或寫壞,大家的推送都跟著多升;被審分支在更早一次推送加進清單的樣式,這次範圍起點那一版讀得到,也會算(只會多升);第五輪又被「推 8 條各帶不同清單的遠端分支,讓那一類超過上限整類丟掉」打穿,所以每一類只算真的帶清單、內容不同的版本,超過 8 份讀不完時當成改到(只改簿記檔除外),不再整類略過後只看終點那一版——遠端分支很多、清單各不同的專案每次推送都是 high,`git fetch --prune` 就回復。同一輪也把樣式補齊 git 規則:只有一段、結尾帶斜線的 `Payments/` 比任何層級;結尾 `/**`、`/*` 或斜線的樣式另比資料夾路徑本身,子模組換指標時改動檔名只列那一筆路徑,這條刻意比 git 忽略檔規則寬、只會多升;補讀候選的宣告檔位置是子模組時照留、判讀不懂(第六輪補)。
- **為什麼改清單本身升 high、不接簽名**:使用者 2026-12-11 原本裁「改清單要人簽」,設計時把它接到裁判檔簽名那一道,連三輪設計審都在那一段出問題(記是誰簽的沒人讀;第一次建立時基準線沒提交也推得出去;沒有簽名基準線的專案一寫清單就被拖進掛鉤資料夾的名單檢查,而且核可解不開)。查了同類工具的做法(把清單檔自己列成受保護的路徑)後,使用者 2026-12-18 改裁,原話「甲、照建議」:改到清單檔本身就升最高級,取代「改清單要人簽」。這不是逐次簽名,是改清單那次一定留下一筆最高級審過或帶理由略過的紀錄。整個 repo 第一次推(範圍從空樹算)不算這一條:那時每支檔都是新增,算了首推永遠是 high。
- **讀不出時往多審的方向**:推送前掛鉤與推送判定對分級指令失敗一律放行(線上帶 --strict 的那道會擋),所以判定出錯不能穿出去,也不能當成沒宣告——那樣宣告了清單的專案反而沒審。只提交帳本與卷證的推送另外豁免,不然一份壞清單會把記帳也卡成 high。「沒有共同祖先」比「範圍從空樹算」嚴:空樹是真的沒有更早的版本,照終點那版的清單逐條比;前者是有但找不到,終點那版有清單就當成改到(主線頂端的清單另外照樣逐條比)。
- **審查席看不到分級理由**:理由句只印在分級指令的輸出,派工鏡頭不另附敏感路徑段(計劃〈不做〉)。靠清單升 high 時,編排者要把理由句寫進派工詞;這件事寫在代碼審手冊講分級來源的那一段。
- **掛鉤的固定句改成不講原因**:推送前掛鉤在 high 時原本印一句寫死的「程式碼裡有高風險寫法」,靠清單升級時這句講錯原因,改成請人看 tier 那行的理由。掛鉤跟主程式是分開複製到消費專案的,專案更新了主程式而還沒更新掛鉤的那段時間,仍會印舊的那一句(講錯原因,不影響擋不擋)。
- **本機與 CI 要讀同一版清單**:CI 推功能分支時取出來只有遠端追蹤分支、沒有本機主線,不補的話讀的是範圍起點,跟本機推送前讀的分岔點不同。所以本 repo 的 CI 在代碼審後盾那一步之前先補本機主線;消費專案的 CI 沒補時,理由句會講「本機沒有主線,讀的是範圍起點那一版的清單」;遠端追蹤分支的主線頂端照樣併進來,所以清單不會整份讀不到。
- **已知會遇到的紅**:分支開出去之後主線才加清單,本機看得到新的主線頂端(抓過遠端)時分支推送就會升 high;本機的主線與遠端追蹤分支全都落後時,分支推送照沒清單審,合進主線後,主線的檢查讀到新清單判 high、找不到最高級留痕而紅。這個紅是對的,補救是抓遠端後重判並補審,或帶理由略過。
- **跟規格閘的小改動判定是兩套**:計劃風險低、全靠人驗時規格閘會印 light,同一次推送改到敏感路徑時分級是 high,兩句話會同時出現,以分級為準。

REVISIT:2027-01-31 開「清單外的檔出現付款或並行寫法時提醒補清單、清單裡比不到任何檔的樣式也提醒」那一份計劃,或在 [[Projects/人工指定高風險路徑_計劃]] 寫明不做的理由
REVISIT:2027-03-18 在有宣告的專案用 git 歷史離線重跑分級,數靠敏感路徑升級的提交,補量「該列沒列」的漏判

## 嚴格旗標與紅燈怎麼分類(2026-12-26)

白話:線上最後一道查核不能把「判不出來」當成通過。`code-loop check --strict` 就是把判定裡每一個「判不出就放行」的出口改成擋下,印「判不清」與是哪一樣。只有線上帶;本機掛鉤不帶,行為不變。設計在 [[Projects/合併前查審查留痕_計劃]]。

- **檢查工具沒裝不算判不清**:那是新增告警閘的既有規則。但只有「確定沒裝」才算:命令只叫一支工具(前面可有環境變數,結尾最多蓋掉離開碼),而且跑命令的同一個殼層說找不到。改了 `PATH`、前面還有別的步驟、帶路徑或括號的都算判不清。不看離開碼,因為宣告的命令結尾常把離開碼吞掉。
- **宣告檔壞掉算判不清**:檢查宣告少一個括號時,原本會被當成沒宣告而放行。嚴格而且新增告警那道設成會擋時,不管這次改了什麼都看,所以只改文件也會紅,這是刻意的。
- **同一批改動把新增告警那道放寬時,嚴格照放寬前的設定判**:看判定結果裡的模式,不看設定檔。
- **合併提交被擋時照原因分開講**:沒跟上主線、找不到紀錄、審過後程式又改、紀錄之後有改動但分不出是誰改的(git 太舊、有三個母以上的合併,或專案設了自訂合併程式、查不出有沒有設)、記完後只接了主線、判不清,各印接下來的指令;都不像時印原本的原因,指令照樣寫成使用者在自己分支上照得做的樣子。只影響怎麼講,不影響擋不擋;分類自己出錯也只會變成「判不清」。
- **「自己改了什麼」問 git 每個提交改了哪些檔,不拿內容比主線**:兩邊改到同一支檔、把檔退回主線版、只改權限時,比內容會講錯。
- **只接了主線照舊要重記**:使用者 2026-12-26 裁定先維持。內容沒變就免重記的比對設計留在計劃裡,沒有做。
