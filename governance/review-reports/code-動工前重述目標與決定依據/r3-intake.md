# 第 3 輪收貨

兩席都由命令列派、模型是 claude-sonnet-5-6。第 2 輪修正關卡全過(259 秒)。

| id | 席 | 等級 | 重現 | 去向 | 歸因 |
|---|---|---|---|---|---|
| F1 | 正確性-sonnet | major | HIT:t_spec_restate_shapes「但書換行寫也印」「多行的原話每一行都印」,修前紅 | 折 | 多行只印第一行是原有漏查;但書那個形狀在第 2 輪之前是整筆不印,那次修補只涵蓋單行 |
| F2 | 正確性-sonnet | minor | HIT:t_spec_decisions_basis_print 檔名那條(Q1-report.ts),修前紅 | 折 | 原有漏查 |
| F3 | 正確性-sonnet | minor | HIT:t_spec_restate_shapes 接「### 補充」那條,修前紅 | 折 | 修補造成 |
| F4 | 正確性-sonnet | minor | HIT:t_spec_decisions_basis_mixed 標頭那條,修前紅 | 折 | 修補造成 |
| A1 | 架構對齊-sonnet | minor | HIT:t_spec_restate_shapes 接數字清單、分隔線、表格、引用那四條,修前紅 | 折 | 修補造成(跟 F3 同一處) |

三輪都有「照字面猜哪些字算數」被打穿,所以不補規則、換做法:重述與需求原話整段原樣印,題號從整節算;沒加方括號的編號只認寫在依據最開頭的;要不要印依據改看這次會印出來的全部題目。

對新寫的判斷改壞 14 處:11 處紅,3 處存活(檔尾沒換行、依據以檔名開頭、同一份清單新舊格式混用的計數)補案例後都紅。八萬行的重述 0.13 秒讀完;十萬個編號的依據 0.02 秒。

## 先查世界

- PRIOR-ART: 整段原樣印、不猜:RFC 9413 講寬容地接受不合預期的輸入長期會有害、主張主動維護規格(https://www.rfc-editor.org/rfc/rfc9413.html ;只讀到摘要與目錄,第 4 節本文沒有讀到);航空複誦要把要緊的部分逐項念回去,不是只念大意(https://skybrary.aero/articles/read-back-or-hear-back )。採用。
- PRIOR-ART: 排除「照 CommonMark 清單項規則判折行」:規格裡沒縮排的接續行、清單、分隔線、表格各有規則(https://spec.commonmark.org/0.31.2/#list-items ),這裡只要給人看,做完整解析不值得。
- 方向:要換 — 從解析自由格式改成原樣呈現給人(上面 RFC 9413 與 SKYbrary 兩個來源)。無人值守期間由 AI 照建議裁,待主人複核。
