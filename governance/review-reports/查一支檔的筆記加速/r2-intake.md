# r2 收貨(兩席,都是 claude-sonnet-5-6,2026-12-28)

首輪閘已過;因為首輪折入新增了旗標與讀法,自己加開這一輪。格式、引句、引檔、派工材料四道機械檢查離開碼都是 0。

## 重現

| 發現 | 怎麼試 | 結果 |
|---|---|---|
| 正1、邊1 | 讀 `--diff` 的迴圈與 `cmd_dispatch_lens_spec` | HIT:前者固定排序版,後者讀的是一般版的欄位 |
| 正2、邊4 | 讀掛鉤 `_run_impact` | HIT:五種原因都從離開碼與例外來 |
| 正4、邊3 | 半個中文字嚴格轉換;先切行再轉 | HIT:前者丟例外,後者拿得到完整的行 |
| 邊2 | 讀 `cmd_impact`:查詢詞是空的就不算分數 | HIT |
| 正3、正5、邊5、邊6、邊7 | 照計劃字面推演與讀程式 | 採信:計劃沒寫清楚 |

沒有重現不到的。

## 分組與處理(12 條全部折入)

| 組 | 發現 | 改成 |
|---|---|---|
| 1 回哪種格式 | 正1、邊1 | 照命令列旗標;兩個呼叫端各帶什麼寫明 |
| 2 沒跑成怎麼講 | 正2、邊4、正5 | 加對照表,沿用現有五種原因;`null` 列為略過 |
| 3 半個字 | 正4、邊3 | 先切行再轉文字 |
| 4 比對守不守得住 | 邊2、正3、邊7 | 帶真的查詢詞、分數寫字面值、加比 `--diff`;每邊一個程序 |
| 5 量法 | 邊5 | 只走第一父、去重、逾時計 42 秒、加量設計審那條 |
| 6 輸入檢查 | 邊6 | 型別不對一律擋、加 `--node` |

## 先查世界

PRIOR-ART: 組 2 首輪已查過一批裡部分失敗的做法(每項各帶狀態);這次是漏寫「怎麼對到現有的原因」,沿用 repo 既有分類。https://dev.to/jeff_pdc/testing-bulk-endpoint-partial-failure-31nj
方向:對 — 逐項狀態是業界一致做法,缺的是對照表不是形狀;https://dev.to/jeff_pdc/testing-bulk-endpoint-partial-failure-31nj 、https://docs.aws.amazon.com/lambda/latest/dg/services-ddb-batchfailurereporting.html
PRIOR-ART: 組 4 舊輸出當對照時,輸入要真的走到被改的那段,否則比了等於沒比。https://en.wikipedia.org/wiki/Characterization_test
方向:對 — 新舊對照加字面值仍是改既有程式的標準做法,補的是輸入涵蓋;https://en.wikipedia.org/wiki/Characterization_test 、https://www.codecentric.de/en/knowledge-hub/blog/refactoring-algorithmic-code-using-golden-master-record
其他組是計劃漏寫,沒有另外的做法要選。

機檢:decode-error 正確性-sonnet#F4,邊界-sonnet#F3
機檢:test-gap 邊界-sonnet#F2,正確性-sonnet#F3
機檢:type-shape 邊界-sonnet#F6
