# 第 6 輪收貨紀錄(複看第 5 輪的修補,另加寫法對齊與上網對照兩席)

三席都是 claude-sonnet-5-6(從逐字稿核對)。引句全部錨到,報告存自逐字稿最後一則回覆。沒有動過 repo。單家族視角:沒有派別家模型。

## 重現

| 編號 | 席 | 結果 | 怎麼重現 |
|---|---|---|---|
| c47 | 單reviewer F1 | HIT | 原話標點後面夾網頁換行、實體空白、跳脫的換行,第 5 輪前後兩版都比不出來 |
| c48 | 單reviewer F2 | HIT | 原話包進緊貼的單行註解或角括號,第 1 到 5 版抓到、第 6 版漏(r6-exams.txt) |
| c49 | 單reviewer F3 | HIT | 兩種藏法列進 r6-exams.txt 的限制,第三種(行中開始又跨行的註解)直接載入函式看,仍算看得見 |
| c50 | 單reviewer F4 | HIT | 條款剩三條,驗證紀錄還寫四條 |
| c51 | 單reviewer F5 | HIT | 原則篇寫「改成另外做」,沒有連結也沒有回頭條件 |
| c52 | 架構對齊 F1 | HIT | 開檔看:同類鄰居用有快取的載入 |
| c53 | 架構對齊 F2 | HIT | 搜主程式:那支函式還有別的呼叫端,註解列舉不齊 |
| c54 | 世界 F1 | HIT | 夾很長的標籤、跨行的標籤、很長的實體名稱都漏 |
| c55 | 世界 F2 | HIT | 載入函式:清單項與引用區塊裡的跨行註解、檔案開頭有位元組順序記號的註解,都仍算看得見 |

歸因:c48、c49、c50、c51 是第 5 輪的修補造成的;其餘修之前就有。c47 是第 5 輪宣稱修好、其實只修一半:當時的案例只插在兩個字正中間。

機檢:test-gap 單reviewer-sonnet#F1,F2
機檢:stale-text 單reviewer-sonnet#F4 架構對齊-sonnet#F2
機檢:test-gap 世界-sonnet#F1

## 判準(協調者 2026-12-28 裁定,待主人複核)

找抄本是防不小心多抄一份,不是防刻意躲。第 7 輪若只剩「又一種排版夾法認不出來」,寫進限制、不算重大;誤報正常檔、三條短規則或指路有錯才算重大。

## 分組與修法

1. **比抄本**(c47、c48、c54;第六輪有這一組):不再列「要去掉哪些符號」,改成只留中文字。18 種排版插進三句原話的每個字之間與標點前後、5 種包法,都留成正式測試;另加 7 句用到同樣幾個字的一般句子,不准誤報。
2. **少數藏法漏**(c49、c55):沒有改判定,照兩席的建議寫進計劃〈依據來源〉當已知限制。那是主程式全檔共用判定的行為,守著的那幾支檔現在都沒有這些寫法。
3. **說法跟現況對不上**(c50、c51、c53):四條改三條;原則篇補回頭條件(2027-01-31);主程式那段註解不再列舉誰在用。
4. **載入方式**(c52):改用有快取的那一支。

前幾輪與這一輪的漏洞全部當考題重跑,逐題結果在 `r6-exams.txt`:32 種漏洞現在都會紅,12 種正確寫法不誤報,5 種是寫明的限制。

全部折入,沒有放行。

## 先查世界

- 組 1 PRIOR-ART: OWASP 輸入驗證指南:「Define what the application accepts and reject values outside those rules. Do not try to recognize every malicious string.」場合不同(那裡驗輸入,這裡比文字),借的是「列要留的,不列要去掉的」。https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html
  方向:換 — 列去掉的記號連兩輪都找得到沒列到的,改列要留的。https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html https://spec.commonmark.org/0.31.2/#raw-html
- 組 2 PRIOR-ART: 規格原文由世界席對過,見它的報告。https://spec.commonmark.org/0.31.2/#html-blocks

preflight-4: ran
