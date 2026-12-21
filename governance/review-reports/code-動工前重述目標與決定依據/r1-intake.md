# 第 1 輪收貨

兩席都交回,模型是 claude-sonnet-5-5(從逐字稿的模型欄核對)。正確性席第一次交的報告末行多一句總結、收貨格式不收,請原席重交,內容沒有改。

| id | 席 | 等級 | 重現 | 去向 |
|---|---|---|---|---|
| F1 | 正確性-sonnet | minor | HIT:t_spec_restate_missing 新增「整節寫在 HTML 註解裡」那條,修正前紅 | 折:先去掉註解再找節 |
| F2 | 正確性-sonnet | minor | HIT:t_spec_decisions_basis_mixed,修正前兩條都紅 | 折:沒有依據欄的舊題不印依據 |
| A1 | 架構對齊-sonnet | minor | HIT:兩處各自用字面前綴判斷 | 折:收成一支 _sd_is_restate |

架構對齊席另標一個交編排者決定的點(用 .get 讀 restate):不改,單元測試會自己組沒有這一欄的報告。

席位提到治理統計也讀回答:核對過,那裡只數清單裡的題號,重述的回答不會算進去。

## 先查世界

- PRIOR-ART: F1 沿用專案既有的 _plan_sources_uncomment,它照 CommonMark 0.31.2 第 4.6 節 HTML 區塊(https://spec.commonmark.org/0.31.2/ );〈需求原話〉已經走同一支,這次沒有另外再查。
- PRIOR-ART: F2 Protocol Buffers 把「沒有設」跟「設成預設值」分開,只存值的寫法分不出來(https://protobuf.dev/programming-guides/field_presence/ )。採用:缺欄與空字串分開判。
- PRIOR-ART: A1 是收攏重複判斷,沒有外部做法要查。
