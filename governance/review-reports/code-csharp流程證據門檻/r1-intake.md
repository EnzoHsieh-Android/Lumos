# code-csharp流程證據門檻 r1 收貨紀錄(2026-12-13)

兩席:單審-sonnet(正確性)、架構對齊-sonnet。兩份報告 quote-check 全數錨定、report-normalize 已是正規化格式。
席位全交回後才寫進卷證、才動工作目錄。

## 重現表

| id | 席 | 一句 | 重現 | 去向 |
|---|---|---|---|---|
| u1 | 單審-sonnet | 觸發字清單沒有逐字釘住,拿掉 UseMessageRetry、把 \[CapSubscribe 改壞測試照綠 | HIT:在 clone 複本照席位改壞,修前 -k t_cs_flow_evidence_triggers 全綠(席位實跑 14 passed);修後同樣改壞 3 條斷言翻紅 | 折:測試逐字釘住三份觸發字集合,並每個觸發字各一行樣本要亮 |
| u2 | 單審-sonnet | 表態閘筆記寫「加四題後是 78 題」,實際 79 | HIT:載入 scripts/lumos 加總 _STACK_QUESTION_SPECS 各棧題數 = 79(kt 11、cs 10、vue 6、react 8、sql 4、swift 7、node 6、py 6、java 8、dart 7、infra 6) | 折:改成 79(席位說在效能檢核目錄,實際在棧別提問表態閘,引句錨得到) |
| a1 | 架構對齊-sonnet | 缺證據提示句 satisfied 用 fmt[0] 組句、tension 另開 _disp_suggested_missing,兩種組句方式 | HIT:兩處程式如席位所述 | 放行:計劃〈範圍〉2 要求 tension 預設句逐字保留「這次改動裡採新做法的那一行」前綴,它不等於 fmt[0],不能共用 satisfied 那條組句;抽成小函式正是把這個差異集中在一處,也讓張力形狀函式複雜度不增加 |

另:兩席都提到 scripts/test_lumos.py 的 `_TENS_SEQ = "` 少了一個空格,是本分支改測試檔時誤帶,兩席都沒列 finding;一併補回。

## 先查世界

PRIOR-ART: u1 觸發字清單漏字沒有測試抓——查了「regex trigger list test pin each pattern」「golden list test config drift」;業界做法是把清單本身當快照或黃金檔釘住(snapshot/golden-file testing,例 https://jestjs.io/docs/snapshot-testing 、https://pkg.go.dev/github.com/sebdah/goldie/v2),並對每條規則各給一個正向樣本(ast-grep 規則的 valid/invalid 測試格式 https://ast-grep.github.io/guide/test-rule.html)。採用兩者:集合逐字比對 + 每字一行樣本;不另開黃金檔,本 repo 題目表 id 集合也是直接寫在測試裡(t_stack_question_triggers)。
PRIOR-ART: u2 題數過期——文件數字手寫,同族漏過(補新語言SOP KEY 行記過);這次照實數改,不另做機械守衛(計劃 REVISIT 已列「同類漏第二次就另開文件題數的機械守衛」)。
