---
type: system
status: done
created: 2026-07-10
updated: 2026-12-30
self_audit: sonnet/2026-08-21
tags:
  - type/system
  - status/done
  - scope/retrieval
summary: |-
  KEY:[2026-09-15 尺切換解卡,plan:[[Issues/尺切換恆等斷言反覆不過]]]★2026-08-26 寫好的 condensed 尺三週來一次都沒上線過——本日修掉兩個缺陷後切過去了★(歷史檔帶切換標記 0→1)。缺陷一:恆等斷言拿★全題平均★對★新尺有效題平均★,是兩組不同題目的平均在比,未標歸零也永遠不等;修法=新增 `_macro_on(rows,key,gate_key)` 只算 gate_key 非 None 的題,斷言改吃 `_rn_eq`/`_ln_eq`/`_fp_eq`/`_bp_eq`/`_gp_eq`,★缺鍵 fail-closed 不得靜默當相等★ [test:t_eval_switch_equal_same_question_set]。缺陷二:未標判定只涵蓋綜合那條排法的前 k,而 bm25/graph 各自截前 k 算分、各驅動一道 gate——那兩條窗的未標會實際影響分數卻永遠碰不到;修法=`_touched_edit` 改成★三條窗聯集(綜合那條沿用上游順序不重排,純加法;第一版重排被 t_eval_touched_universe_bounds 抓到破壞上游序)★ [test:t_eval_touched_edit_covers_all_arms]。★兩把尺的計分算法一行未動,改的只有「拿什麼跟什麼比」與「檢查哪些窗」,不涉 2026-08-26 翻案裁定★。副作用:缺陷二讓原本看不見的未標現形(釘定語料下 0→7 筆,已由 A 席獨立標+Enzo 逐筆裁定補完),補標工作量變大
  KEY:★2026-08-26 評測尺翻案(condensed,plan:[[Projects/評測尺翻案_計劃]])★——「未標=0」翻案:全品質尺加 condensed 版(觸及集窗內已判子列表計分,MRR→MRR@10),題級門檻 ceil(k/2) 低覆蓋記 None 不進 macro、面別覆蓋率分算;雙報期 gate 恆以舊尺拍板、新尺走 history 巢狀欄 condensed_preview(一輪一筆不破);切換點=repin(母體未標=0 時兩尺恆等,恆等斷言過才切、棘輪基線跨 metric_rev 繼承僅限該輪);pin_noise 維持未標=噪音(顯式三態);消融 rc3 零容忍不動
  KEY:[2026-09-12 推筆記認家落地,plan:[[Projects/推筆記認家_計劃]]]★確認過的家成為第四條入口★——目標檔的家(狀態 doing/done/stale 的 Systems 節點 about_code 列了它)只要那篇的摘要或正文寫出完整路徑、或反引號裡寫出在受版控檔裡唯一的裸檔名,就直接進必推名單(kind=home、分數 0、標 home);沒確認的家不進必推名單與 JSON(人讀輸出另列一段,見下面那條 PITFALL);家 ≥LUMOS_IMPACT_ABOUT_MAX(預設 8)的大檔整批不當入口、只加標記。必推排序改成 事故 → 家 → 其餘照分數;多檔聚合時家的標記跨檔取或、home_of 記下是哪幾支檔的家;不帶排序的輸出多一個頂層 homes 鍵(派工鏡頭計劃模式用)。旋鈕 LUMOS_IMPACT_HOME=0 回到舊制(about_hit 只加分那條路),只有 impact --file 認。★翻了 [[Projects/固定席扇出降權_計劃]] 的「about 不是第四條入口」★ [test:t_impact_home_confirmed_is_entry_and_pinned] [test:t_impact_diff_keeps_homes]
  KEY:[2026-09-12 推筆記認家代碼審折入]確認「這篇有沒有寫出這支檔」的三條邊界:①完整路徑的掃描不挑語言(中文資料夾與檔名照樣認,原本寫死英數字元類、對中文專案等於整條失效);②★路徑比對區分大小寫,這是刻意的★——git 記錄的路徑是權威,同名不同大小寫本來就是兩支檔,做大小寫不敏感會讓它們互相認到對方的家;打錯大小寫只會少推不會多推,方向安全;③大檔門檻給 0 或負數是無效值、退回預設 8(不擋的話等於把家這條入口對整個專案靜默關掉,而使用者看不出來)。顯示上「★家★」跟種類詞之間要有空白,而且一篇同時是事故又是家時印成「事故·家」——事故是最高優先的安全訊號,不能被蓋掉 [test:t_impact_about_max_has_floor] [test:t_impact_repo_files_reads_bytes]
  KEY:[2026-09-12 推筆記認家驗收輪]一篇同時是事故又是家時,兩個身份都要印得出來(「事故·家」)——事故是最高優先的安全訊號,被家蓋掉等於把「這裡出過事」藏起來;★推送前與計劃模式兩條派工鏡頭都要一致★(計劃模式吃的是不帶排序那條輸出,原本把家的身份整個丟掉)。這一輪的教訓是★五條修正都改對了、卻沒有一條有測試釘住★(把碼還原成壞版本照樣全綠)——顯示類的斷言不能只用子字串比對 [test:t_impact_home_incident_keeps_both_labels] [test:t_impact_home_confirms_non_ascii_path]
  KEY:[2026-08-24 固定席降噪A層落地,plan:[[Projects/固定席降噪A層_計劃]]]硬合約保送——LUMOS_IMPACT_HARD_PIN=1 時 indirect hop≤1 保送只認 INVARIANT/IRREVERSIBLE;RISK·* 類降入★JSON 獨立頂層鍵 lane 參考道★(產生端 cap LUMOS_IMPACT_LANE_N=3、R 公式分數、不進 results/free/P@8、視同 pins 進未標檢查;沒學過 lane 的讀者結構性不受影響=決策 d2)。2026-08-24 起預設 1 [test:t_impact_hard_pin_lane]
  FLOW:tokenize(CJK bigram+ASCII拆分)→BM25F(欄位tf加權於飽和前,平滑IDF)→search --ranked只重排既有候選｜_reco(BFS-decay 2/2^k 即 2^(1-k),k=1 時 B=1.0(★原記 1/2^k,(2026-08-21 程式碼實證)scripts/lumos:5992 為 `min(1.0, 2.0/(2**k))`★)+共引同行×2飽和+Jaccard;G=0.6/0.25/0.15)×BM25F融合(R=0.6L+0.4G)→context --recommend｜impact --ranked(固定席=事故+合約,不占top_k;動態閾;stdin單包JSON prospective)→hook降噪(v1.1待接)
  KEY:★2026-08-03 一次性重新凍結(認領本節點原本掛著的「尚無人認領」待辦)★——eval_head=`8680ac1`、語料釘 snapshot=`285d429`、knobs=frozen-defaults,已入 `governance/eval/retrieval-eval-history.jsonl`:**search nDCG@5 整體 legacy 0.5411→ranked 0.8556(+58.1%,n=30)｜train +46.0%(n=21)｜held +99.6%(n=9,MRR 1.0)｜edit P@8 fusion 0.7298｜必看視野 19/30｜gate 7/7 PASS**。★與 2026-07-20 那次重跑逐項相同 → 尺是穩定可重現的,當初對不上的只有「+106.8%」與「24/30」這兩個★被沿用進句子、卻不對應任何一次實跑★的數★(歷程與三處出處對照見本節點〈數字已統一〉段)
  KEY:[2026-08-18 query 品質閘,plan:[[Projects/edit面查詢品質閘_計劃]]]impact ranked 加 _impact_query_junk——剝 shebang 首行後壓縮殘餘<MINLEN(預設 1=僅 shebang/空白)→視同空查詢(L 臂靜默;事故探針刻意不受閘);held hook P@8 0.6842→0.7467 六閘全綠;★E15 教訓:短真代碼的 L 撐動態閾殺 hop1 噪,「短≠無訊息」,長度分支撤★;旋鈕 LUMOS_IMPACT_QGATE_MINLEN(<=0/NaN/Inf=停用;只有 impact --file 認);觀測=query_gated 欄(--diff 聚合轉發) [test:t_impact_query_junk_unit,t_impact_query_gate_e2e]
  KEY:[2026-08-18 標註刷新落地,plan:[[Projects/標註刷新_計劃]]]語料前進解鎖——delta 補標流水線(refresh_labels.py delta/repin/merge/apply/signal)+重釘機械閘(計分觸及集 unjudged==0 才准動 snapshot_commit,rc1 硬擋)+考卷常設未標率(history 新欄 goldset_snapshot/unjudged_count/unjudged_rate;週閘超 10% 自動產表+LINE 等人放行);評測母體=計分觸及集(search 兩臂各前10/edit free 前8+全固定席)——全召回口徑實測連原快照都 54% 未標故收斂;B 席=Gemini Flash(Codex 到期);build_goldset 裸跑加 --force-full 拆清空金標雷 [test:t_refresh_delta,t_refresh_repin,t_refresh_merge_apply,t_eval_touched_universe_bounds]
  KEY:[2026-08-07 hook必看召回修復落地,plan:[[Projects/hook必看召回修復_計劃]]]①驗屍 11 筆必看 miss 歸因:直連被動態閾砍 6/裸檔名 1/連結缺失 4——★動態閾現行係數=0.65(v1.2)非本節點舊記 .55,以此行為準★ ②R1 直連保底席轉正(第三桶:rescued 恆 pinned:false,threshold/quota 不作用,LUMOS_IMPACT_RESCUE_N 現行預設 3;★原記 1 為 08-07 歷史值,水位案後覆寫為 3,見主程式的 `cmd_impact`★)③R2 裸檔名容錯轉正(原本是反查的第二條抽取路,2026-12-29 起跟完整路徑同一次抽出來;git ls-files 唯一母體,BASENAME_MATCH 預設 1,hit provenance 穿透)④held A/B:P@8 0.6389→0.6944、Σmust 12→14(E14/E15 救回)⑤[2026-08-07 同日續,plan:[[Projects/連結缺失補全_計劃]]]S2 水位謂詞轉正(free direct<N 補至 need=N−count;N=3 train 網格選出;前案「僅零 direct」候選經考卷重裁改寫)——held Σmust→17、P@8→0.7130,★週閘 hook P@top_k ≥0.70 翻綠(v1.1 以來首次)★;新暴露兩紅如實記:p95=11>10(N=3 外加席 vs 席數閘語意未跟)、graph-only 0.7269>fusion(direct 在 fusion 權重偏低的訊號,未動排序);S1=lumos link-candidates 補鏈候選(唯讀,人裁待辦)[test:t_impact_direct_rescue][test:t_s2_waterline_rescue][test:t_link_candidates][test:t_impact_basename_match] | VERIFY:[[Verification/2026-08-07_hook必看召回修復落地]]
  KEY:search面已轉正預設(2026-07-11,goldset §6全過:修正尺 nDCG@5 +58.1%/held +99.6%(2026-08-03 凍結值);--legacy逃生,--regex走舊路,預設全量+逐檔命中明細——資訊零損失);hook面已轉正(2026-07-11:P@8 .707/中位3/p95 9;dyn_coef .55/direct_base .30/名額10;trigger delta-scoped;必看視野19/30=精度代價(2026-08-03 凍結值;原記 24/30 不重現),見[[Verification/2026-07-11_hook面v1.1轉正]]);recommend面dormant;hop≥2需L>0、hop1只受靜態底線;結構前綴停用集(KEY:/FLOW:模板詞不算詞彙訊號);A1型別先驗:moc×0.4乘於詞彙分(train網格凍結,held零倒退,見[[Projects/節點靜態先驗_調研]])
  KEY:★DEBT★ 多詞片語候選=legacy片語語意(0候選不回退)★2026-08-02 部分緩解:`--any` 旗標(預設關)在整串片語全庫無命中時退成各詞 OR 召回;fallback-only 故對既有查詢零回歸(現有 goldset 30 題全部回>0候選,回退條件永不觸發)。Landmark 284 篇真庫實測:10/10 現實多詞查詢在預設下全 0 命中,`--any` 後 7/10 第一名正確。★2026-08-03 人裁翻預設★:多詞回退改為預設開、`--no-any` 逃生、`--any` 留相容。證據=補了 10 題多詞評測(雙評 Claude+Codex 跨家族、分歧交乾淨 opus 裁決):nDCG@5 0→0.767、MRR 0.95、第一名為「必看」7/10;對照組 5 題(現有命中的多詞查詢)逐檔完全相同=零回歸實證。誠實邊界:pooling bias(池半數來自回退自己)、n=10、單一快照。交付版已同步重生。見 [[Projects/檢索多詞回退_計劃]]★｜cochange proxy對圖譜related面太稀(兩vault實證,僅sanity check)｜hook接線v1.1待評測
  DEP:[[Systems/lumos-cli-read]][[Systems/cochange-guard]]
  TEST:t_tokenizer/search_ranked/context_recommend/impact_ranked/impact_diff/impact_hook_v11 全綠+全套1018 | VERIFY:[[Verification/2026-07-11_hook面v1.1轉正]] | VERIFY:[[Verification/2026-07-10_檢索排序v1]][[Verification/2026-07-11_檢索goldset評測]]
  KEY:[2026-09-15 評測尺切換與跨臂對齊]★新尺(condensed)自 2026-09-15 起真的上線了★,歷史帳帶切換標記、切了不回頭。同批改動修掉四處同族缺陷(都是「拿不同批題目的平均互比」):新舊尺之間、編輯面三條排法的視窗、兩條臂之間、恆等斷言用的五個參考值。★原委、重現方式、真實語料量測與還沒補的缺口一律看 [[Issues/尺切換恆等斷言反覆不過]]★;未補的那條在 [[Issues/held閘沒看弱證據旗標]]
  WHY:改檔題的出題母體改成「改檔前掛鉤會觸發的檔」(直接呼叫掛鉤那支單檔判斷,不另抄清單),追加模式多「每支檔最多幾題」(預設 1=每支檔一題,同舊規則;出題母體不管帶不帶都換成新的;擴充時用 3,題庫已有的算進名額,同檔同提交或同改動片段不重出) [出處:[[Projects/改檔題庫擴充_計劃]] 2026-11-12] [因:保留組只有 9 題有效題,逐題差異標準差換算要約 25 題才量得出 5 個百分點;舊理由「同檔候選池幾乎一樣」對常改大檔不成立,不同改動推出的前 8 名兩兩重疊 0–0.2] [不選:不設上限(同檔的題不完全獨立)] [test:t_goldset_edit_cases_hook_eligible]
  WHY:追加改檔題時同一支檔的名額算進題庫已有的題,同檔同提交或同改動片段不重出 [出處:[[Projects/改檔題庫擴充_計劃]] 2026-11-12] [因:上限不算既有題或不比片段,同一題會換個編號再進卷,等於灌水] [test:t_goldset_file_quota_cap]
  PITFALL:用 lumos new system --code 新開的家只在開頭欄位登記管的檔、正文沒寫路徑,impact --file 一篇都不列,看起來像沒人管這支檔;2026-12-15 起人讀的 impact --file(有沒有 --ranked)另列一段「只在開頭欄位登記、正文沒寫路徑的家」並講怎麼讓它被推,推送名單與 JSON 照舊不收它(推筆記認家 d1 不保送沒確認的家) [出處:[[Issues/波及計算不讀開頭欄位登記的檔而新開的家節點看不到]]] [根因:波及計算只認正文寫出的路徑是 d1 的刻意設計,但人讀輸出沒交代被略過的家] [test:t_impact_file_lists_unconfirmed_home]
  WHY:確認過的家與沒確認的家共用 _impact_home_pool 判旋鈕、大檔與缺節點:大檔一律照家對照表的家數(濾掉圖譜裡找不到的節點之前)數,兩邊同一種數法 [出處:代碼審 code-CSharp問題單提示批 r1 a1、c1] [因:家對照表有行程內快取,兩邊各數一次會在快取比圖譜舊時一邊當大檔一邊不當] [不選:沒確認的那邊自己再寫一份旋鈕與門檻判斷] [test:t_impact_home_pool_counts_once] [test:t_impact_unconfirmed_home_knob_and_big_file]
  WHY:反查先看筆記原文有沒有要找的檔名,沒有就整篇跳過;跳過的不可以記成「什麼檔都沒提到」 [出處:[[Projects/查一支檔的筆記加速_計劃]]] [因:兩種命中都一定含檔名,而一支檔通常只有幾篇筆記提到;記成空的,同一次查詢的第二支檔會安靜漏推] [不選:磁碟索引(筆記改了、切分支、多個工作區都會過期,過期會默默推錯)] [test:t_impact_lookup_skips_unrelated]
  WHY:先看檔名就跳過不會漏,靠的是「抽出來的每條路徑,它的檔名一定原樣出現在筆記原文裡」;日後改抽取規則、會產生原文沒有的檔名時,這個先篩要一起改 [出處:[[Projects/查一支檔的筆記加速_計劃]]] [因:先篩只看原文,抽取若會改寫檔名,該推的筆記就安靜漏掉] [test:t_impact_extracted_basename_in_text]
  WHY:每篇的斷詞結果在同一次查詢裡只算一次,存的是全部的詞與加權次數;詞的稀有程度不存 [出處:[[Projects/查一支檔的筆記加速_計劃]]] [因:只存這次查詢用到的詞,下一支檔換了查詢詞會安靜少分;稀有程度跟當次的候選清單有關] [test:t_impact_rank_tokenizes_once]
  PITFALL:拿兩次一般版(不帶 --ranked)的影響查詢逐字比對,會看到「間接相關」順序不同,像是改壞了 [出處:[[Projects/查一支檔的筆記加速_計劃]] 新舊比對 2026-12-28] [根因:走訪的起點取自無序集合,順序跟著 Python 的亂數種子變;內容筆數與排序版不受影響] [觸發:逐字比對兩次一般版輸出] [不適用:排序版輸出不同(那是真的變了)] [修法:兩邊固定 PYTHONHASHSEED 再比] [repro:PYTHONHASHSEED=0 與 =1 各跑一次 lumos impact --file configs/ast-grep/swift/rules/sw-suppress-no-reason.yml --json]
  WHY:調參旋鈕(LUMOS_IMPACT_* 與 LUMOS_RANK_*)平常一律回內建值,只有指令分派的 impact --file、search、context --recommend 三個入口打開才認環境變數 [出處:[[Projects/檢查變鬆要講出來_計劃]]] [因:推送的檢查會直接叫同一支波及查詢,認了旋鈕合約測試就會少選,而且畫面與帳上都看不出來] [不選:看是不是在推送來決定(要再靠一個環境變數,等於換一個開關就能關掉它)] [不選:在波及查詢函式裡面打開(推送判定會跟著打開)] [代價:健檢與 impact --diff 不能再用旋鈕退回舊制] [test:t_tuning_knobs_ignored_by_gates] [test:t_tuning_knobs_work_offline]
related:
  - "[[Projects/檢索優化_計劃]]"
  - "[[Systems/lumos-cli-read]]"
  - "[[Projects/節點靜態先驗_調研]]"
  - "[[Projects/檢索多詞回退_計劃]]"
verified_by:
  - "[[Verification/2026-07-10_檢索排序v1]]"
  - "[[Verification/2026-07-11_檢索goldset評測]]"
  - "[[Verification/2026-07-11_hook面v1.1轉正]]"
  - "[[Verification/2026-08-07_hook必看召回修復落地]]"
  - "[[Verification/2026-08-07_連結缺失補全落地]]"
  - "[[Verification/2026-08-18_標註刷新落地]]"
  - "[[Verification/2026-08-18_edit面查詢品質閘落地]]"
  - "[[Verification/2026-08-21_L4交叉審計30節點清帳]]"
  - "[[Verification/2026-08-24_about_code讀側四項落地]]"
  - "[[Verification/2026-08-24_固定席降噪A層落地]]"
  - "[[Verification/2026-08-26_評測尺翻案落地]]"
  - "[[Verification/2026-09-12_推筆記認家落地]]"
  - "[[Verification/2026-09-15_多詞題在主題庫量不到]]"
  - "[[Verification/2026-09-15_放寬拆詞觸發的前提被實測推翻]]"
  - "[[Verification/2026-09-16_收斂候選規則的篩選量測]]"
  - "[[Verification/2026-09-16_收斂候選實作後的前後對照]]"
  - "[[Verification/2026-09-16_別名欄對檢索的實際貢獻]]"
  - "[[Verification/2026-10-06_附件種子修復獨立驗收]]"
  - "[[Verification/2026-10-06_審查附件影響修復主線CI]]"
  - "[[Verification/測試品質分支推送前修復驗證]]"
  - "[[Verification/測試品質分支第二輪修復驗證]]"
  - "[[Verification/2026-11-13_改檔題庫擴充與新基線]]"
  - "[[Verification/查一支檔的筆記加速_2026-12-29]]"
  - "[[Verification/檢查變鬆要講出來_甲_2026-12-30]]"
aliases:
  - 檢索排序與關聯推薦
about_code:
  - scripts/lumos
  - governance/eval/retrieval_eval.py
  - governance/eval/build_goldset.py
---
# retrieval-ranking（檢索排序與關聯推薦 v1）

設計三輪 panel（Codex 跨家族否決席全勤、5/5 canary 零漏——史上首例）收斂於 [[Projects/檢索優化_計劃]]，golden 凍結 governance/golden/retrieval/。雙盲合併（Claude×GPT-5.6）八處分歧裁定見計劃節點。

## CLI（search 面已轉正；recommend/impact 面 dormant）

- `lumos search <詞> [--top N] [--json]` — **BM25F 排序已是預設**（2026-07-11 轉正；標題權重 4×body；輸出保留逐檔命中明細，只換排檔順序）；`--legacy` 走舊字母序全量、`--regex` 自動走舊路、`--ranked` 保留相容。
- `lumos context <節點> --recommend [--top 8] [--min-score 0.20] [--json]` — 圖分×詞彙融合推薦+姐妹折疊。
- `lumos impact --file F --ranked [--stdin-payload] [--incidents-only]` — 固定席降噪；**已接 PreToolUse hook（v1.1 轉正）**：窗外 ranked top-8、TTL 窗內 incidents-only；content trigger 比對 delta 內容（非整檔）。
- `lumos impact --diff <base>..HEAD [--json]` — **code-loop 橋接（2026-07-11）**：聚合整段 diff 各檔 ranked impact（query=該檔 hunk）成受影響功能面 manifest（固定席全保+top-8+來源檔）；advisory 審計鏡頭(--diff 聚合版不接 hook;單檔版已轉正接 hook)。見 [[Projects/impact-diff橋接_計劃]]。
- **事件帳種子(A2 前置)**:`lumos context` 查閱即 append `docs/.usage-local.jsonl`(2026-10-04 起改名且不進版控,舊 `.usage-log.jsonl` 停寫)({ts,node,cmd},best-effort 靜默;cochange 已排除)——先累語料不進分數,frecency 等語料夠再做(查詢時現算)。
- A3 權威度已消融殺除、A1.5 狀態降權旋鈕預設關——消融數字見 [[Projects/節點靜態先驗_調研]]。
- 評測器 `governance/eval/retrieval_eval.py`（nDCG/MRR/P@k；LUMOS_EVAL_VAULT 覆寫）。

## ✅ 數字已統一(2026-08-03 凍結;原〈數字未對齊〉待辦已認領結案)

本節點 summary 記的 search 提升「+58.1% / held **+106.8%**」**查無來源**——三處記載互不相同,且 held 值三個版本全不一樣:

| 出處 | 整體 | held-out |
|---|---|---|
| [[Verification/2026-07-11_檢索goldset評測]](掛 verified_by 的源頭) | +57.6% | +104.7% |
| [[Projects/檢索優化_計劃]] §6 與**本節點** | +58.1% | **+106.8%** |
| 2026-07-20 釘定快照重跑(可重現) | **+58.1%** | **+99.6%** |
| **2026-08-03 一次性凍結(eval_head 8680ac1)** | **+58.1%** | **+99.6%** |

- 整體值 +58.1% 今日可重現。
- **held +106.8% 對不上任何一次跑出來的數**(源頭是 104.7、今日是 99.6)——最可能同 [[Verification/2026-07-11_hook面v1.1轉正]] 更正註那條:**數字被沿用進新句子**。
- 源頭 07-11 的 57.6/104.7 今日也不完全重現,合理解釋=**其後合併了 A1 型別先驗(moc×0.4)** 等排序改動,語料雖釘定但**程式碼會動**;惟這只解釋得了 ranked 側,legacy 基線同時飄(0.5317→0.5411)尚未查明。
- **★處置(2026-08-03 結案)★**:待辦已認領。今日跑出的數與 2026-07-20 那次**逐項相同**(整體 +58.1%、held +99.6%、必看 19/30、gate 7/7 PASS)——★兩次獨立重跑一致,代表尺本身穩定可重現,當初對不上的只有「+106.8%」與「24/30」這兩個被沿用進句子、卻不對應任何一次實跑的數★。已把三處統一到本組凍結值,code 版本 `8680ac1` 記入`governance/eval/retrieval-eval-history.jsonl`。
- ★保留的誠實邊界★:語料雖釘 snapshot,**排序程式碼會動**(A1 型別先驗等),故凍結值只對 `eval_head` 那版有效;日後重跑若不同,先 `checkout eval_head` 對照再判是漂移還是回歸。2026-07-11 源頭的 57.6/104.7 今日仍不完全重現,ranked 側可用 A1 解釋,**legacy 基線同時飄(0.5317→0.5411)至今未查明,維持掛著**。
- goldset 生成器 `governance/eval/build_goldset.py`：30 search（分層:繁中短詞/identifier/縮寫/單漢字）+20 edit（真 git 案例）；候選池=legacy∪ranked 去識別洗牌（sha256+salt 可重現）；標註表 retrieval-labeling-sheet.md（留白=0 省力制）。人標完解析回 goldset → retrieval_eval 跑 gate。

## 審查附件作影響輸入的事故（2026-10-06）

WHY:[2026-10-06 附件種子獨立驗收]既有版曾把已追蹤的凍結 patch、派工文字與 replay 當 code 片段，造成歷史事故被當本次變動；沿原有簿記分類隔離，保持真正程式、刪檔與相鄰目錄控制。[出處:[[Verification/2026-10-06_附件種子修復獨立驗收]]] [因:歷史片段誤作本次種子，但簿記目錄仍有真正程式例外] [test:t_impact_diff_review_artifacts] [test:t_impact_diff_bookkeeping_code_controls]。目錄排除須保留既有程式例外，以 Git 提交／索引模式為準，刪檔讀舊模式；無副檔名先讀凍結物件首行；未知或超出既有上限時保留，已知普通卷證排除。附件仍追蹤，不靠刪證據加速，也不對單次 timing 宣稱審查輪數下降。

WHY:候選路徑也要沿Git的NUL與無損口徑，且跨簿記改名不可讓終點附件遮住舊程式刪除 [出處:審查附件不作程式影響種子設計審r1] [因:特殊路徑與跨邊界真Git反例均漏種子、家及事故] [test:t_impact_diff_special_paths,t_impact_diff_bookkeeping_boundary_rename]

WHY:[2026-10-06 特殊路徑消費者核對]精確候選列舉與同步核對共用同一份 NUL 解碼清單，避免分類已無損但同步核對仍拆行／剝引號，或混用 bytes/str 而報錯。[出處:審查附件不作程式影響種子/r1-special-home-adjudication.md] [因:單一來源降低修復引入的回歸] 防回歸：t_impact_diff_special_paths 同時驗同步入口及含 tab 的圖譜節點；有效家的前置使用已登記且單檔可確認的家，換行 basename 的既有確認限制不在本次扩充範圍。

WHY:[2026-10-06 特殊檔名驗收裁決]「家仍必推」的控制先登記 about_code，再以單檔查詢證明家確實有效；沒有登記的節點不能拿來證分類弄丟家。保留原換行 basename 的精確種子與事故斷言，另加換行目錄／唯一裸檔名和 tab 完整路徑兩個有效家。[出處:審查附件不作程式影響種子/r1-special-home-adjudication.md] [因:測試前置必須在正式入口可成立，避免以擴充全域 parser 掩蓋錯誤測試判準] 防回歸：t_impact_diff_special_paths。

WHY:[2026-10-06 整合後靜態檢查]新增期限分支令分類函式超出既有複雜度上限，將 raw 讀取與截止期失敗語意集中為 _impact_diff_raw；不放寬上限、不變更逾時保守保留判準。[出處:code-review-artifact-impact-inputs/r2-integrated-lint-new.json] [因:避免分類與子行程成本控制混在同一函式形成後續修復熱點] 防回歸：t_review_role_bookkeeping_remaining_budget 與 impact_diff 子集。

WHY:分類補強的控制分別驗特殊真路徑、跨簿記改名、整批內容上限與剩餘時間傳遞，不能以既有普通小樣本綠燈取代 [出處:審查附件不作程式影響種子設計審r1] [因:六席去重四類缺口，四組控制修前4過11敗] [test:t_impact_diff_special_paths,t_impact_diff_bookkeeping_boundary_rename,t_impact_diff_head_batch_total_cap,t_review_role_bookkeeping_remaining_budget]

WHY:[2026-10-06 第三輪跨簿記改名補償]保守保留未知種子，不代表已確認新側是程式；若把兩者混成同一個 True，會吞掉舊側的後端角色。共用原分類入口以選填 unknown_is_code 區分這兩個問題，同時覆蓋固定帳檔；已確認新程式仍只計新側，避免一律補舊側造成重複計數。[出處:code-review-artifact-impact-inputs/r3-correctness.md、r3-architecture.md 的 R3-COR-1] [因:同一分類來源的兩個消費者必須保住舊角色證據，且不能把未知當證明] 防回歸：t_review_role_bookkeeping_rename_uncertainty 的固定／未知／已確認程式及 backend=1 控制。

WHY:[2026-10-06 非 UTF-8 真 Git 邊界]無損檔名的替身字元需要在機器 JSON 沿標準 encoder escaping；人讀呈現沿既有 _nodehome_show。顯示替字不回寫索引值，避免資料交接成功碼配上不可讀 UTF 位元組。[出處:code-review-artifact-impact-inputs/r3-parent-nonutf8-output.json、r3-orchestrator-utf8.md] [因:讀入無損還要驗輸出與接收端可逆] 防回歸：t_impact_diff_nonutf8_json，同驗預設／嚴格 stdout、位元組可逆、事故及兩個人讀入口。Python 官方 [JSON encoder](https://docs.python.org/3/library/json.html) 提供 escaping 判準，[os 檔案系統編碼](https://docs.python.org/3/library/os.html#os.fsdecode) 提供本工具的位元組轉換口徑；官方資料不替實際反例背書。
REVISIT:2026-10-13 若加入非 Python JSON 消費者，驗孤立替身字元的處理與原路徑可逆口徑；不能直接假設跨語言處理一致。

WHY: 原生驗證增加大量已追蹤XML、TRX、log和zip，原分類未涵蓋eval結果目錄，導致附件成為審查種子 [出處:code-test-quality-native-push/r1-資源-codex.md r4；本輪根因查核788種子其中773附件] [因:重用既有凍結模式與程式例外分類，比忽略附件或另建分類更能保留證據] [防回歸:test_eval_attachments_keep_actual_code_as_impact_seeds及既有impact_diff子集]。這只擴充影響輸入分類，不把eval結果加入code-loop留痕後可改的簿記豁免；真程式、可執行檔、無副檔名腳本和未知模式仍保留。單次種子數下降不是收斂輪數改善量測。


## 收證附件分類的第二輪補洞

PITFALL: 只用 .py 反例驗附件分類，漏掉 PHP 與 Node 模組副檔名，真程式也被排除 [出處:code-test-quality-native-push/r2-邊界-codex.md] [防回歸:test_php_and_node_variants_kept_in_impact、t_code_exts_lists_agree]。補既有共享程式分類的五份清單，不再另建 impact 專用語言表。

PITFALL: 附件排除新增結果目錄後，跨目錄改名的角色鏡頭仍沿舊排除範圍，會漏掉可審的程式來源 [出處:code-test-quality-native-push/r2-資源-codex.md] [防回歸:test_results_rename_preserves_original_role_source]。修前有新側路徑、沒有舊側補償，修後會保留舊側；這兩項分開記，不把原本已有的補償缺口冒稱新發明。
