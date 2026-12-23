# 第一輪收貨

八席全到(正確性、邊界、整合、資源、通才、架構對齊、規格對照、資安)。引句逐條比對全部錨定;資源、資安兩席沒有發現。
整合席原報告多一行總結的嚴重度字樣,請該席自己重出一次,只少那一行。

派工時自動附的圖譜節點八席都沒附上(派工鏡頭計算超時),席位沒有逐條答合約。下一輪改由編排者手動把固定席貼進派工詞。

## 發現與處置

| id | 席 | 等級 | 內容 | 重現 | 處置 |
|---|---|---|---|---|---|
| A1 | 架構對齊-sonnet F1 | major | loop next 的人裁欄位自己組一句,繞過唯一決定處 | HIT 讀碼確認 | 折:那支加「要再記一次」參數 |
| A2 | 架構對齊-sonnet F2 | minor | 測試重複一支寫人裁的輔助函式 | HIT | 折:併回既有那支 |
| P1 | 規格對照-sonnet | minor | 欄位壞掉這種判不了沒寫進計劃的表 | HIT | 折:補進計劃 |
| Q1 | 正確性-sonnet F1 | minor | 治理帳讀不到、剛好到上限時仍叫人記接受風險 | HIT 新測試先紅 | 折 |
| Q2 | 正確性-sonnet F2 | minor | 接受風險放行沒有收斂記號 | HIT 新測試先紅 | 折(跟 T1 同一件) |
| Q3 | 正確性-sonnet F3 | minor | 第 5 輪仍印可以超過一輪 | HIT 新測試先紅 | 折(跟 I1 同一件) |
| Q4 | 正確性-sonnet F4 | minor | 怎麼派那段文字沒有測試守 | HIT 改壞後測試照綠 | 折:補斷言 |
| B1 | 邊界-sonnet F1 | minor | 最後一輪缺嚴重度當成乾淨 | HIT 新測試先紅 | 折:判不了 |
| B2 | 邊界-sonnet F2 | minor | 交給人那條的跑滿記號沒有測試守 | HIT | 折:補斷言 |
| B3 | 邊界-sonnet F3 | minor | 設計審手冊三處沒補例外 | HIT 新測試先紅 | 折 |
| I1 | 整合-sonnet F1 | minor | 同 Q3 | HIT | 折 |
| I2 | 整合-sonnet F2 | minor | 指令手冊記通過那列沒寫新條件 | HIT 新測試先紅 | 折 |
| I3 | 整合-sonnet F3 | minor | 人裁再開一輪、回顧還沒寫時,輸出跟人裁打架 | HIT 新測試先紅 | 折 |
| I4 | 整合-sonnet F4 | minor | 拿新凍的下一輪材料來問會被叫去記人裁 | HIT 新測試先紅 | 折 |
| T1 | 通才-sonnet F1 | minor | 同 Q2 | HIT | 折 |
| T2 | 通才-sonnet F2 | minor | 複看輪記到一半被叫去記人裁 | HIT 新測試先紅 | 折;複看輪全部記完、而引句等機械問題讓閘不過時,仍照既有的跑滿上限規則 |
| T3 | 通才-sonnet F3 | minor | 合併留下的重複列跨輪時被當成順序亂 | HIT 新測試先紅 | 折:重複列只算一次 |

沒有重現不到的發現。

不列發現的觀察:
- 規格對照席問「閘:」那行對設計審也變了:是把問到的結果傳進去的必然結果,計劃補明。
- 規格對照席提醒生效日要跟合併日對上:合併前校正。
- 邊界席指出「照時間排回來」對往舊輪補記的帳解不開:訊息補上換新編號這個出口。

## 先查世界

只讀了搜尋結果的摘要,沒有逐頁打開。

- 說法兩個產生處、訊息給走不通的出口(A1、Q1、Q3、I1、I3、I4、T2):PRIOR-ART: PatternFly 的命令列手冊要求錯誤訊息講發生什麼、為什麼、怎麼修(https://www.patternfly.org/developer-resources/cli-handbook/writing-guidelines )。採用;做法是同一句只由一支函式產生,而且只給當下照做得通的那一步。
- 放行統計(Q2、T1):PRIOR-ART: SonarQube 把閘沒過就發版的版本照樣列進歷史並標成有風險(https://docs.sonarsource.com/sonarqube-server/quality-standards-administration/managing-quality-gates/quality-gate-history )。採用「照樣算進去」;不改統計的讀法,因為逃逸帳那份計劃裁過分母只認收斂記號。
- 帳列殘缺(B1、T3、P1):PRIOR-ART: 政策閘常見的漏洞是把不明當成安全(https://safeguard.sh/resources/blog/what-does-a-policy-gate-read-from-scan-output );AWS 的掃描彙整工具把沒跑到的標成沒量到、不當成通過(https://awslabs.github.io/automated-security-helper/latest/how-to/set-the-gate/ )。採用。
- 測試缺口與文件(A2、Q4、B2、B3、I2):補斷言與同句變體,沒有新機制,沒有另外查。
