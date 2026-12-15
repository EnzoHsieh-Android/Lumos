# r1 收貨紀錄(code-選擇點判讀誤報修補)

三席:正確性-sonnet(甲包,clean)、測試-sonnet(乙包,major)、架構對齊-sonnet(甲包,major)。三席收齊後一次寫進卷證;正確性席報告最後一行原本是 `max severity: clean`(記帳格式會把它當成一條發現的等級),請該席自己重交、只改那一行成「總結:全份最高 clean」,內容不變。

機械三道:quote-check 測試席、架構對齊席全數錨定(正確性席沒有發現、沒有引句);refcheck 三席 missing 0;seat-check 三席都只提示「報告沒提到 patch 檔名」(只觀測)。

## 發現編號

| id | 席 | 原報 | 一句 |
|---|---|---|---|
| t1 | 測試 | major | 「依據裡有提交說明」改成只看最後一項,S2 測試照綠 |
| t2 | 測試 | major | 旁證指紋改成綁那一段第一筆,S4 測試照綠(測試只引 d1,剛好是第一筆) |
| t3 | 測試 | major | 計劃第 40 行 WHY 的代價欄說寫回指令照舊擋直線,跟〈範圍〉6、S7 與程式不符 |
| t4 | 測試 | major | 清單 sources 改成列全部候選,測試照綠 |
| t5 | 測試 | minor | 寫回指令第 3 層的人工驗那句改成一律加,測試照綠 |
| t6 | 測試 | minor | keeps 排除、valid: false、路徑字面、--no-merges、讀不到那一行、[不選:] 夾連結沒有測試 |
| t7 | 測試 | minor | 預期值表 S4 ② 寫加 d2,測試實際加 d3 |
| a1 | 架構對齊 | major | 另寫一條作廢判法正則,專案已有 _ns_superseded |
| a2 | 架構對齊 | minor | git log 關簽章自己帶 -c,專案已有 _secev_git 包好 |
| a3 | 架構對齊 | minor | 路徑字面用 :(literal),專案主流是 --literal-pathspecs |
| a4 | 架構對齊 | minor | 家節點路徑去 .md 再補回,鄰居直接 homes.get(_nodehome_key(f)) |
| a5 | 架構對齊 | minor | _situation_rule_test_core 跟 _bind_name_problem 各讀一次平台設定 |

## 重現(編排者自己跑)

| id | 怎麼重現 | 結果 |
|---|---|---|
| t1 | 改壞 _choice_layer_has_commit 只看 basis[-1:] / [:1],跑新測試 t_choice_layer_review_r1 | HIT:修前測試只有 [計劃, 提交] 一種排列(讀 t_choice_layer_manual_hints 原文確認);補 ① 後兩種改壞見下方改壞表 |
| t2 | 讀 S4 原文:a2 只引 d1,d1 是〈決策紀錄〉第一筆;src_entry 改回傳第一筆不影響 | HIT:補 a4 引 d2,改 d1 不變待複核、改 d2 變待複核 |
| t3 | 讀計劃第 40 行代價欄原文對照〈範圍〉6、S7 與 _situation_rule_args_problem(沒有直線判斷) | HIT:代價欄是設計審 r2 的舊決定,r3 撤掉後沒改 |
| t4 | 讀 S3、S5:sources 斷言只在全部都附上的情況;S5 直接量 _choice_layer_src_pack | HIT:補 ③ 五份 15KB 只附得上三份 |
| t5 | 讀 S2:第 3 層只有引人工驗那一案 | HIT:補 ② cite_manual 真、假、舊檔三案 |
| t6 | 逐項讀測試:keeps、valid: false、字面、--no-merges、讀不到那行、[不選:[[連結]]] 都沒有斷言 | HIT:各補一案 |
| t7 | 讀預期值表 S4 列與測試 ② 的 _CKLS_D3 | HIT:表改成 d3 |
| a1 | 讀 _ns_superseded(slot_parse 欄位判)與新正則;摘要條目已由 _note_summary_entries 接回續行 | HIT:改用 _ns_superseded |
| a2 | 讀 _secev_git:就是 -c log.showSignature=false 加 _lens_git_dl | HIT:改用 _secev_git |
| a3 | grep --literal-pathspecs 有 4 處、:(literal) 只 1 處 | HIT:改用全域旗標 |
| a4 | 讀 _home_systems(回 link_target 正規化名)與 homes 的值(圖譜內路徑) | HIT:改直接取 homes.get(_nodehome_key(rel)) |
| a5 | 讀 _bind_name_problem:回 (名稱, 原因),不回拆掉平台前綴的名稱 | HIT:現象成立;放行,理由見下 |

## 處置

- 折:t1、t2、t3、t4、t5、t6、t7、a1、a2、a3、a4。
- 放行:a5(minor)。_bind_name_problem 是 guard bind、guard settle 與寫回指令共用的寫入端檢查,回傳 (名稱, 原因);要它順便回拆好平台前綴的名稱得改回傳形狀、動另外兩個呼叫端。多的只是寫回指令一次執行多讀一次本機平台設定小檔,行為與判法都走同一支 _split_test_ref_ex,沒有分歧。

## 先查世界

- PRIOR-ART:測試缺口組(t1、t2、t4、t5、t6)——查「差異式變異測試 存活壞法 補測試」。Google〈Practical Mutation Testing at Scale〉把每個存活壞法當成具體的補測試目標,在代碼審查時呈現(https://arxiv.org/pdf/2102.11378 ;https://research.google/pubs/pub50658/ )。採用:對這輪每一處修補逐一改壞、補到會紅為止,統計表見下。
- PRIOR-ART:路徑字面組(a3)——查「git --literal-pathspecs 與 :(literal) 差別」。--literal-pathspecs 是全域開關、關掉所有路徑魔法字,:(literal) 只關單一路徑的萬用字元(git 郵件串與原始碼 https://code.googlesource.com/git/+/bd30c2e48432c692f9e77d3529c9cf25117066bb%5E%21 ;https://code.googlesource.com/git/+/HEAD/pathspec.c )。這裡只傳一個路徑、不需要其他魔法字,兩者效果相同;採用專案主流的全域旗標。
- PRIOR-ART:重複 helper 組(a1、a2、a4)——不查外部,照手冊〈補防護工具先找既有〉在被改的檔搜同類既有函式重用。
- PRIOR-ART:文件不一致組(t3、t7)——不查外部,照計劃自己的〈範圍〉與條款訂正。

## 改壞驗證(這輪修補後的程式)

見 r1-mutation.txt(由編排者跑、存原輸出)。
