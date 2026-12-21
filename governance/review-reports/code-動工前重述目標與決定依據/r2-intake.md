# 第 2 輪收貨

兩席都由命令列派、模型是 claude-sonnet-5-6(從回傳的模型用量核對)。架構對齊席 0 條。正確性席 5 條,全部折入。

| id | 席 | 等級 | 重現 | 去向 | 歸因 |
|---|---|---|---|---|---|
| F1 | 正確性-sonnet | minor | HIT:t_spec_restate_shapes「帶但書的同意照印」修前紅 | 折 | 原有漏查 |
| F2 | 正確性-sonnet | minor | HIT:t_spec_restate_shapes 折行四種與寫兩次,修前紅 | 折 | 原有漏查 |
| F3 | 正確性-sonnet | minor | HIT:t_spec_decisions_basis_print 檔名那條,修前紅 | 折 | 原有漏查 |
| F4 | 正確性-sonnet | minor | HIT:t_spec_decisions_basis_material 與 t_spec_decisions_after_material,修前紅 | 折 | 原有漏查 |
| F5 | 正確性-sonnet | minor | HIT:t_spec_decisions_basis_mixed 舊題自己有依據那條,修前紅 | 折 | 原有漏查 |

五條涉及的行都不在第 1 輪修補差異裡(r2-repair.patch 核對過),所以不是修補造成的。

架構對齊席未驗範圍提到 --json 分不出「沒問過」與「留空」:順手改成沒問過的輸出 null。

對新寫的判斷逐處改壞 10 處:9 處紅,1 處(空一行另起的段落不算進上一項)原本沒測到,補案例後也紅。八萬行折行的重述 0.29 秒讀完。

## 先查世界

- PRIOR-ART: F2 折行與子項算同一個清單項,照 CommonMark 0.31.2 第 5.2 節清單項(https://spec.commonmark.org/0.31.2/#list-items );只做到「縮排的、或緊接著沒縮排的文字」,不是完整的 Markdown 解析。
- PRIOR-ART: F2 同一項寫兩次:YAML 1.2.2 規定同一個對應裡的鍵不可重複(https://yaml.org/spec/1.2.2/ ),各家解析器有的取最後一個、有的報錯;採用報錯那一邊,不猜哪個算。
- PRIOR-ART: F1、F3、F4、F5 是自己的判斷條件寫太寬或寫漏,沒有外部做法要查;F4 的依據是既有手冊「不附條款,條款是 AI 寫的、不能當依據」。
