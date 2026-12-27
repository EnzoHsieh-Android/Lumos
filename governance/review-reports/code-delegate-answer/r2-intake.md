# 第 2 輪收貨紀錄

一席(單reviewer-sonnet,claude-sonnet-5-6),複看第 1 輪的修補。引句全部錨到;沒有動過 repo。報告存自逐字稿最後一則回覆,沒有改字。
派工材料那兩份 patch 報告裡沒有提到名字;引的行都在 patch 裡,判定有看。

## 重現

| 編號 | 席 | 結果 | 怎麼重現 |
|---|---|---|---|
| c8 | 單reviewer F1 | HIT | t_handed_item_every_place 修前紅:同一個 3000 在顯示與退款兩條都出現,退款排後面時寫成功、從先問的清單消失;席位推測的「一支測試綁兩條」也重現 |
| c9 | 單reviewer F2 | HIT | 改回舊寫法 t_handed_push_skips_moved 照綠;補上「另一題讀不懂」的案例後,改回舊寫法會紅 |

## 分組與修法

1. **核對時看的文字少了一塊**(c8;跟第 1 輪 c2 同一組,連兩輪出現而且有重大問題):不再逐洞補,改成先收齊那一題出現過的每一處再判。同族一起掃,多找到五種,都先寫紅測試:
   - 退款那一列的輸入欄自己有這個值,原本算有出處,不列進出現處。
   - 退款那條只在內文寫這個值。
   - 測試沒綁條款,退款只寫在含那個值的字串裡。
   - 計劃有一列沒讀進去(多一格、太長、同一條寫兩次):判不出來,當改不回來擋下。
   - 決定題只看三欄,沒看它講的那一條與引的那一句。
   登記時與每次列清單共用同一個判斷(`_PqMoved.stuck`),不會一邊擋一邊放。
2. **改了行為沒有測試**(c9):補案例。

代價:寫死的值被擋的比例,真流程的計劃從 23% 變 35%;被擋只是多問一次(`governance/eval/delegate-answer-2026-12/words.md`)。

## 先查世界

- 組 1 PRIOR-ART: 查了安全分類的整體等級怎麼定、程式分析怎麼處理一個值有好幾個來源。前者取最高的那一個(高水位),後者取所有來源的聯集,漏一個就不可靠。照用:收齊每一處,有一處改不回來就整題算。https://nvlpubs.nist.gov/nistpubs/legacy/sp/nistspecialpublication800-60v1r1.pdf https://arxiv.org/pdf/1403.4910 https://arxiv.org/pdf/2103.16240
  方向:對 — 用字判斷只當補充、判不出就擋的方向照舊,要換的是收集範圍的形狀:從「想到哪一處補哪一處」改成一次收齊。https://nvlpubs.nist.gov/nistpubs/legacy/sp/nistspecialpublication800-60v1r1.pdf https://arxiv.org/pdf/1403.4910
- 組 2 PRIOR-ART: 沒有上網查,是補測試案例。

preflight-4: ran
