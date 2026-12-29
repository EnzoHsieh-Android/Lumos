# r1 收貨(三席,都是 claude-sonnet-5-6,2026-12-29)

風險等級 standard。材料 2319 行超過一席的 1800 行,拆成「程式與筆記」「測試與計劃」兩包各給一席,另加架構對齊席。格式、引句、引檔三道檢查全過;派工材料那道只提醒(報告沒寫材料檔名、兩句引句來自對照用的那一包)。
編號:正=正確性-sonnet、測=測試品質-sonnet、架=架構對齊-sonnet,後面是報告裡的編號。

## 重現

| 發現 | 怎麼試 | 結果 |
|---|---|---|
| 正1 | 讀 `cmd_dispatch_lens_spec`:沒收到、查失敗、開不起來都進同一份略過清單,印的都是「超預算」 | HIT |
| 正2 | 讀 `cmd_impact`:條件是 `ranked or incidents_only`,單支查詢本來就這樣 | HIT |
| 測1 | 改成不帶時間上限,重跑 `-k t_impact_hook_multi` | HIT:補斷言前照綠,補完變紅 |
| 測2 | 同上,重跑 `-k t_dispatch_lens_spec_one` | HIT:補斷言前照綠,補完變紅 |
| 測3 | 把查詢內容換成空物件,重跑 `-k t_impact_hook_multi` | HIT:補斷言前照綠,補完變紅。失敗場景要更正,見下 |
| 測4 | 把接例外搬進 `_impact_one`,重跑 `-k t_impact_files_stdin` | HIT:補題前照綠,補完變紅 |
| 測5 | 讀 `measure-time.py.txt`:只記時間與離開碼 | HIT |
| 測6 | 逐個拿掉三個旗標,重跑 `-k t_impact_files_stdin` | HIT:補題前照綠,補完各自變紅 |
| 測7 | 讀 `compare-old-new.py.txt`:兩邊都空也相等 | HIT |
| 架1 | 讀 `_drift_jsonl_parse`:只在換行切、壞行與非物件略過,可以直接用 | HIT |

沒有重現不到的。

測3 的失敗場景更正:席位說「一次改多支檔時改動文字沒送到,排序失去查詢詞」。實跑掛鉤對補丁格式的抽取,查詢詞與改動文字本來就是空的,加速前的舊版一樣,所以不是這次造成的。這裡只補「有內容就要原樣送到」的斷言;抽不出來另立 [[Issues/改檔前推筆記讀不到補丁格式的改動文字]],不混進「結果不變」的加速。

## 分組與處理(10 條全部折入)

| 組 | 發現 | 改成 |
|---|---|---|
| 1 替身不看參數,少傳了照綠 | 測1、測2、測3、測6 | 斷言時間上限的範圍、查詢內容、三個旗標真的有作用 |
| 2 條款寫了、沒有題目考 | 測4 | `--diff` 其中一支丟例外要整個失敗 |
| 3 量測與比對看不出「其實什麼都沒查到」 | 測5、測7 | 量測另記附了幾篇、略過幾支,新版較少就判無效;比對每段要求每一筆都成功而且有內容 |
| 4 訊息與說明不準 | 正1、正2 | 改印「沒查成(時間不夠或查詢失敗)」;旗標說明寫明只查事故的項一律是排序版 |
| 5 另寫一套逐行讀法 | 架1 | 刪掉 `_impact_files_rows`,改用 `_drift_jsonl_parse`,照檔名對回去 |

同組順便看的鄰近處:組 1 另查了「時間上限有沒有被總預算與掛鉤剩餘時間兩邊壓住」,兩邊各補一條斷言。

## 先查世界

PRIOR-ART: 組 1 替身不會自己逾時,業界做法是直接斷言呼叫時帶的參數(例:把時間上限寫進被斷言的呼叫);採用,但斷言範圍而不是固定秒數,因為值隨剩餘預算變。https://gitlab.ebrains.eu/ri/tech-hub/platform/esd/dedal/-/commit/ca24dca8bfb424b741d9fe927312f0aec5f38e69.patch
PRIOR-ART: 組 2 沿用本 repo 既有的替身丟例外寫法,沒有另外的做法要選。
PRIOR-ART: 組 3 只看回應時間不看內容,會把壞掉的版本當成變快;新舊對照抓不到兩邊共同的錯,所以兩支腳本都改成先確認真的有內容。https://docs.xceptance.com/xlt/knowledgebase/load-test-functional-validation/ 、https://www.testmuai.com/blog/differential-testing-ai-agents/
PRIOR-ART: 組 4、組 5 是本 repo 自己的說法與既有函式,沒有外部做法要查。

機檢:test-gap 測試品質-sonnet#F1,測試品質-sonnet#F2,測試品質-sonnet#F3,測試品質-sonnet#F4,測試品質-sonnet#F6
機檢:dup-impl 架構對齊-sonnet#F1
