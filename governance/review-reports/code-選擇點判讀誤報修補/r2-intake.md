# r2 收貨紀錄(code-選擇點判讀誤報修補)

三席:正確性-sonnet(甲包程式+丙包文件+程式修補差異,minor)、測試-sonnet(乙包測試與計劃+測試修補差異,major)、架構對齊-sonnet(甲包+程式修補差異,minor)。三席收齊後一次從逐字稿寫進卷證(完成通知會把角括號轉成跳脫字,引句錨不到)。

機械四道:report-normalize 正確性席、架構對齊席各把清單項裡的 `- severity:` 搬成獨立行(純格式搬移,等級不改);quote-check 三席全數錨定;refcheck 三席 missing 0;seat-check 三席都只提示「報告沒提到某份 patch 檔名」(只觀測)。

圖譜鏡頭:正確性席回報「LUMOS-LENS 這次沒附固定席筆記,證據包沒讀,逐條必答未驗」;架構對齊席回報看到鏡頭快取的暖機鎖檔(`.json.warming`)而沒有對應的快取檔。派工前一刻有暖快取(dispatch-lens 跑了約 60 秒、印了「外部碼表補選因時間上限中止」),但三席同時派時掛鉤沒附上節點。證據包這輪是 0 筆。這一輪的圖譜鏡頭因此只有架構對齊席自己 grep 鄰居;記為這一輪的未驗範圍,下一輪派工前一刻重暖、單席逐一派。

## 發現編號

| id | 席 | 原報 | 一句 | 歸因(席位所報,編排者核過) |
|---|---|---|---|---|
| c1 | 正確性 | minor | 旁證配額每放一個條目就重組整塊再量,條目一多是平方級(20 支檔、每篇 500 條超過 120 秒) | 原有(修補沒碰這段) |
| c2 | 正確性 | minor | 清單切多份時 src_text 是各份聯集,某份的存活可引別份才附的條目 | 原有設計 |
| t1 | 測試 | major | 寫回指令帶 --gap 那支回傳、判讀待複核那支回傳的「可信度低」拿掉,測試照綠 | 原有漏查(修前修後同樣照綠) |
| t2 | 測試 | minor | 可信度尾巴〈摘要〉改成恆「高」,測試照綠;〈摘要〉、〈合約行〉的收件沒有案例 | 原有漏查 |
| t3 | 測試 | minor | 測試名規則「不因名稱擋」只看沒出現舊訊息,換一句新訊息擋人照綠 | 原有漏查 |
| t4 | 測試 | minor | 六個小缺口:旁檔指路清單不標人工驗、兩個 [manual:] 一個撤除、第 1/4 層帶旁證、cite_manual 看任一項、空樹起點、合併存活字樣 | 原有漏查(修後版跑) |
| t5 | 測試 | minor | r1 修補新加的測試說明寫「只附得上三份」,實際第四份截斷附上 | 修補新增 |
| a1 | 架構對齊 | minor | `_choice_layer_src_homes` 說明還寫「同 _choice_test_order 那一套」,修補後已改成直取 | 修補新增 |

## 重現(編排者自己跑)

| id | 怎麼重現 | 結果 |
|---|---|---|
| c1 | 量 `_choice_layer_src_pack`,每支檔 3 篇家節點、每篇 N 條,包一層計數器數 `_choice_layer_src_block` 呼叫次數(scratchpad perf/run.py) | HIT:N=50/100/200、20 支檔 → 0.44/1.37/4.74 秒,組整塊 12700/24700/48700 次,隨 N 線性長、每次又 O(N) |
| c2 | 讀 `_choice_layer_write_parts`:`have += [e for e in ents if e not in have]` 把各份同一篇的附上條目併成一份 src_text | HIT:現象成立;放行,理由見處置 |
| t1 | 讀 `_situation_rule_point_gap`:low 接在 --gap 支、第 1/2 層支兩處;`t_choice_layer_manual_hints` 的 sr() 不帶 --gap、判讀都不是待複核 | HIT:測試只走第 2 層正常支 |
| t2 | 讀 `_choice_layer_src_tail` 與 S4 測試:只引〈決策紀錄〉與提交說明 | HIT |
| t3 | 讀 `t_situation_rule_test_name_shared_rule` 迴圈的斷言:只看 stderr 不含三句舊訊息 | HIT |
| t4 | 逐項讀:`_choice_layer_plan_md` 旁檔分支、`_choice_plan_view` 的 manual 集合、`_choice_layer_rule_errs` 的 `layer != 2`、`_choice_layer_cite_manual`、`_choice_layer_src_commits` 的空樹分支、`_choice_layer_src_dedup` 的 label 合併,各自沒有對應斷言 | HIT:六項都成立 |
| t5 | 跑 `_choice_layer_src_part` 五份 15KB:第四份截斷附上 | HIT |
| a1 | 讀函式說明與本體(本體已是 `homes.get(_nodehome_key(rel), [])`) | HIT |

## 處置

- 折:c1、t1、t2、t3、t4、t5、a1。
  - c1:旁證配額改成邊放邊記帳(`_choice_layer_src_state` 記還沒附的鍵、附上條目那幾行的位元組數、每段附了幾個;`_choice_layer_src_put`/`_choice_layer_src_drop` 改帳;`_choice_layer_src_meas` 照帳算整塊大小),整塊只在最後輸出時組一次;段尾「沒附」那行與標題、段名行抽成共用小函式,記帳與組整塊走同一支,不會算出不同的字。改後同一組輸入的總大小逐位元組不變(49139/49120/49147),N=200 → 0.52 秒、N=500 → 1.91 秒,組整塊次數固定 20。新測試 `t_choice_layer_review_r2` ① 兩條:兩百回隨機放、拿、截斷時記帳等於真組;二十支檔各三篇五百條只組 20 次。
  - t1:`t_choice_layer_review_r2` ③ 直接呼叫 `_situation_rule_point_gap`,帶 --gap 與待複核兩支都要有「可信度低」,第 1 層與只引計劃(帶不帶 --gap)都不加。
  - t2:同上 ④,〈摘要〉中、〈合約行〉與〈決策紀錄〉高、提交說明低、只引計劃沒有尾巴。
  - t3:`t_situation_rule_test_name_shared_rule` 的好名稱另外直接斷言 `_situation_rule_args_problem` 回 None。順手把這支照兩條路拆成兩支(`…_shared_rule` 跑 --point、`…_shared_rule_seg` 跑 --seg):合在一起單支在並行時跑 165 秒、上限 180 秒;拆後各約 60–80 秒。計劃 S7 的 [test:] 補上新那支。
  - t4:旁檔指路標記(r2 ⑥)、cite_manual 只看引的那項(r2 ⑤)、空樹起點讀全部歷史(r2 ⑦)、合併存活字樣(r2 ②)走新測試;兩個 [manual:] 一個撤除(`_CKLM_CLAUSES` 加 S7,`t_choice_layer_manual_clause`)、第 1/4 層帶旁證(`t_choice_layer_sources_record` 加兩個拒收案,斷言要是「basis 不能引旁證」那句)走既有整合測試。
  - t5:r1 測試說明改成「前三份整份、第四份截斷,第五份沒附」。
  - a1:函式說明改成講實際取法(直取圖譜內路徑,不經 `_home_systems`)。
- 放行:c2(minor)。src_text 是整份清單一份、收件端不知道判讀來自第幾份材料;要分份就得在清單記每個存活屬於第幾份、收件按份取原文,改清單形狀。現在的寬鬆只讓代理引到「同一篇家節點、同一個清單裡另一份材料附上的條目」——仍是逐字出自真實家節點的原文,可信度標記照舊,出處沒有變假;而且只在計劃太大要切多份時才會發生。正確性席自己也判影響很小。

## 修補因果(對 r1 修補)

- 有證據屬上一輪修補造成:t5(r1 新加的測試說明)、a1(r1 改取法沒同步說明)。兩條都是文字,不是行為退化。
- 有證據屬原有漏查:c1(修補沒碰配額)、t1、t2、t3(測試席在修前 4e16c2e 套同一個改壞,結果同樣照綠)、c2(原有設計)。
- t4:測試席只在修後版跑,修前版未判定;六項裡空樹起點、cite_manual、合併字樣、第 1/4 層旁證在 r1 修補前就存在(讀 4e16c2e 版本同一段程式),判為原有漏查;旁檔標記與兩個 [manual:] 同。

## 先查世界

- PRIOR-ART:測試缺口組(t1、t2、t3、t4;連兩輪出現、這一輪有 major)——查「差異式變異測試 存活壞法 程式審查」。Google〈Practical Mutation Testing at Scale〉在程式審查時只對改到的行產生壞法、每行限量、把存活的當成補測試目標(https://arxiv.org/pdf/2102.11378 ;https://homes.cs.washington.edu/~rjust/publ/practical_mutation_testing_tse_2021.pdf );cargo-mutants 的 --in-diff 同樣只測跟差異重疊的壞法,文件寫明會漏掉「改一處讓別處變得測不到」的問題(https://mutants.rs/in-diff.html )。採用:這一輪照手冊〈連兩輪測試缺口就機械式改壞一遍〉,對這次分支在 scripts/lumos 改到的每一行用語法樹各挑一個壞法、跑那支函式對應的測試,交統計表(見下),不再只補席位點名的那幾處。排除:只靠席位手挑(每輪挑到新的、不收斂,手冊引的跑滿回顧)。
- 方向:對 — 只改壞這次改到的行、存活就補測試,是 Google 與 cargo-mutants 的做法(https://arxiv.org/pdf/2102.11378 ;https://mutants.rs/in-diff.html );這個迴圈本來就走這條路,缺的是逐行系統化,這輪補上。
- PRIOR-ART:效能組(c1)——查「預算內貪婪裝箱 避免每次重新序列化 增量記大小」。找到的多是一般裝箱演算法(First-fit-decreasing,https://en.wikipedia.org/wiki/First-fit-decreasing_bin_packing ;NVIDIA Megatron-Bridge 的樣本打包照預先算好的長度依序裝到上限,https://docs.nvidia.com/nemo/megatron-bridge/latest/apidocs/bridge/bridge.data.vlm_datasets.step37_flickr8k.packing.html )。採用其中「照預先算好的大小加總、不重組容器」的做法:每個條目的位元組數放上去時加、拿下來時減。沒找到專講「增量算序列化大小」的來源;等式由新測試的隨機放拿比對守住。
- PRIOR-ART:文件不一致組(t5、a1)——不查外部,照程式實際行為改說明。
- PRIOR-ART:材料切份組(c2)——不查外部,放行(理由見處置)。

## 改壞驗證(這輪修補後的程式)

見 r2-mutation.txt(由編排者跑、存原輸出與統計)。
