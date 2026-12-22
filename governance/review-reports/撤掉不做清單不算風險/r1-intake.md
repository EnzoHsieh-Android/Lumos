preflight-4: ran

# 第一輪收貨紀錄

## 前掃(派審前,一個便宜代理)

24 條,11 條不符合,全部在凍結前修進計劃。語意類的修改前後:

- 紀錄筆數:2292 → 789。原本把同一本審查帳算兩次,又加上治理帳鏡像;編排者依編號去重重數,略過數全是 0 的結論不變。
- 借用情境的測試:「行切法、審查帳讀不到」→ 移出借用清單。那幾支的內容不靠這條規則。
- 小工具:「兩支都改中性名」→ 一支改名、一支本來就中性、一支刪掉。
- 範圍 2 補上原本漏寫的呼叫端(done 計劃指紋對不上、測試設定讀不動、規格閘自己印的兩處)。
- S6 掃描範圍補上心智模型;S8 寫明是改寫既有測試。

## 四席收貨

引句全部對得上凍結快照,引的檔與行都存在。整合席第一次派出後卡在一條建立臨時複製品的指令(沒有執行),停掉後請它用已讀到的內容交報告;它標「沒有實跑」的只有 h2。

| id | 席 | 等級 | 內容 | 編排者核對 | 處置 |
|---|---|---|---|---|---|
| z1 | 正確性 | major | 預期值表閘會重判門、接手擋 | 讀 `_expected_requirement`,HIT;兩席各自實跑重現 | 折:S5、S9 |
| z2 | 正確性 | major | 舊留痕略過清單非空會硬擋,done 也擋 | 讀 `_spec_gate_push_one` 寬待條件,HIT | 折:做法、S10 |
| z3 | 正確性 | minor | S8 前提的順序沒寫 | HIT | 折:S8 |
| z4 | 正確性 | minor | 共用函式的版本釘值會消失 | 讀 `_NOGO_SKIP_LOGIC_FUNCS` 與 `_DOOR_SCAN_LOGIC_FUNCS`,HIT | 折:做法、S11 |
| b1 | 邊界 | major | 同 z1 | HIT | 折:S5、S9 |
| b2 | 邊界 | major | S6 沒定義說法與範圍 | 讀 `_nogo_manual_lines`,HIT | 折:S6 比對寫明 |
| b3 | 邊界 | minor | 借用情境的測試漏四支 | HIT | 折:範圍 5 |
| b4 | 邊界 | minor | 既有行為的條款沒標、S3 可能空測 | HIT | 折:條款前說明、S3 手動注入 |
| b5 | 邊界 | minor | 同 z2 | HIT | 折:同 z2 |
| b6 | 邊界 | minor | 整列保留的帳列只給 -std 出口用 | HIT | 折:做法 |
| b7 | 邊界 | minor | 同 z4 | HIT | 折:同 z4 |
| h1 | 整合 | major | 範圍 4 沒列 Systems 筆記 | HIT | 折:範圍 4、S6 |
| h2 | 整合 | major | 刪測試後綁定懸空會擋推送 | 設定 test_refs 是 block,HIT(讀設定與程式,沒有實跑) | 折:範圍 6、S12 |
| h3 | 整合 | major | 原計劃 d1、回頭條件、狀態沒收 | HIT | 折:範圍 6、S12 |
| h4 | 整合 | minor | 未結問題單沒收 | HIT | 折:範圍 6 |
| h5 | 整合 | minor | 測試清單漏列三支 | HIT | 折:範圍 5 |
| h6 | 整合 | minor | 英文版沒點名 | 兩檔都在,HIT | 折:範圍 4 |
| h7 | 整合 | minor | 消費專案的紀律區塊 | HIT | 折:做法 |
| h8 | 整合 | minor | 撤除條件沒有量法與日期 | HIT | 折:RETIRE-IF 下補 REVISIT |
| a1 | 架構對齊 | major | 收舊規則的方式跟慣例不同 | 同 h3,HIT | 折:範圍 6 |
| a2 | 架構對齊 | minor | d3「補註記」沒有對應指令 | HIT | 折:改成正文補 WHY |
| a3 | 架構對齊 | minor | 漏了 lumos-cli-read | HIT | 折:範圍 4 |

## 先查世界

- PRIOR-ART: 收舊決策(h3、a1、a2):架構決策紀錄的通行做法是原文不改、只標被取代並指向新的(AWS https://docs.aws.amazon.com/prescriptive-guidance/latest/architectural-decision-records/adr-process.html 、Fowler https://www.martinfowler.com/bliki/ArchitectureDecisionRecord.html )。採用,本圖譜的翻案指令就是這個形狀。
- PRIOR-ART: 撤規則後的舊用法(z1、z2、b5、h7):ESLint 升級說明逐條列出移除的規則與改法(https://eslint.org/docs/v9.x/use/migrate-to-9.0.0 )。採用「擋下訊息直接寫出口」;不採先標棄用、下一大版才刪的兩段式,因為量到零次使用。
- 清文字的比對(b2、h1、h6)與釘值(z4、b7):沿用本 repo 現成的守衛,沒有另外查外部。
