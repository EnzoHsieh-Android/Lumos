# 第 1 輪收貨紀錄(高風險)

七席都是 claude-sonnet-5-6(從逐字稿的型號欄核對)。引句全部錨到;報告存自逐字稿最後一則回覆,沒有改字;收齊之前沒有動過被審的檔。資源、通才、架構對齊三席沒有發現。

這一輪開始前接上了主線,而且有兩處修補先前沒有人再看過(協調者要求順便看)。七席各自判過,兩處都對,先前「接受風險」那一筆到此結掉:
- 對照測試改成人讀版整份比:七席都判對,六席有實跑這支測試。
- 手冊補「先問的五題扣掉它就沒題可問時加 `--all`」:七席都判對,整合席實際把五題全交出去跑過。

秘密掃描放行的 23 筆:資安席逐筆打開核對,全是治理帳自己的舊格式流水編號,沒有放得比那一行寬。

## 重現

| 編號 | 席 | 結果 | 怎麼重現 |
|---|---|---|---|
| h1 | 資安 F1(major)、邊界 F1(minor) | HIT | 直接呼叫 `_pq_handed_problems`:「先照 A:只留勾的;沒選的直接刪掉;沒選 B:全部保留」回空清單,換成「沒勾的」就擋;另外自己補出一種:整段只有「先照 A:只留勾的;沒選的直接刪掉」也收 |
| h2 | 邊界 F2 | HIT | 450 字的題目印出來尾巴不見,沒有任何記號 |
| h3 | 正確性 F1 | HIT | 兩行「問的是」中間空一行,第二題回「下面沒有寫當時問的是什麼」 |
| h4 | 整合 F1(major) | HIT | 新測試裡把題目改成已決、保留 undo,再用拿掉新欄位的讀法讀:清單讀不懂;清掉 undo 就讀得懂 |
| h5 | 整合 F2 | HIT | 題目寫「A 隱藏、B 直接刪除」,先照 A 仍被「刪」擋下;跟計劃寫的一樣,錯的是現況筆記那一句 |
| h6 | 整合 F3 | HIT | 讀程式:`question-add` 的預設狀態是待查 |
| h7 | 整合 F4 | HIT | source 寫成「不選 B」,訊息只叫人留待人再問 |
| h8 | 資安 F2 | HIT | 路徑帶空白時,印出來的指令沒有引號 |

觀察(沒有列為發現):正確性席指出人改口、題目退回待人之後,舊的那筆交給 AI 的原話還能再拿來登記一次。要 AI 違反手冊才會發生,不在威脅模型內;寫進計劃〈已知限制〉。

## 分組與修法

1. **分隔字會出現在內容裡**(h1):切在最後一個「;沒選 」,而且「沒選」後面要空一格。只做前一半不夠,沒寫另一個做法時照樣切錯。
2. **印出來的字不完整或照貼會壞**(h2、h7、h8):三格共用一個截斷寫法,都講共幾字;擋下訊息分「寫法不對就改」與「留待人」;路徑加引號,同一個函式與 `spec-origin` 那句一起改。
3. **空行被當成一筆結束**(h3):只對交給 AI 的那種原話,中間空行不算結束。
4. **文件跟程式不一致**(h4、h5、h6):回退步驟改成每一題有 `undo` 的都清;筆記那句寫明題目整段都掃;手冊加 `--status 待人`。

每道新檢查各改壞一次(共 7 種),測試都紅。

## 先查世界

- 組 1 PRIOR-ART: MITRE 的分隔字弱點條目說,要預期分隔字會在輸入裡被插入、拿掉或弄亂(https://cwe.mitre.org/data/definitions/140.html )。採用:把它當成一定會出現在做法裡,切法挑「寧可多掃」的那一邊,而且分隔字寫得更窄。查「first vs last occurrence」沒找到現成準則,方向是照「多擋一次只是多問人」自己定的。
- 組 2 PRIOR-ART: 命令列寫作指引要錯誤訊息講出怎麼修(https://www.atlassian.com/blog/it-teams/10-design-principles-for-delightful-clis 、https://www.patternfly.org/developer-resources/cli-handbook/writing-guidelines )。採用。截斷要講出來沒查到明文,沿用本專案已有的「共 N 字」寫法;引號用標準函式 `shlex.quote`(本專案的 `_sh_quote`)。
- 組 3 PRIOR-ART: 沒有對應的外部規格,是本專案自己的格式;沿用同一支讀法對第一行之前的空行本來就放過的做法。
- 組 4 PRIOR-ART: 改資料格式的退版慣例是先確認沒有舊版讀不懂的資料才退(https://www.devx.com/technology/how-to-design-a-safe-rollback-strategy-for-schema-changes/ 、https://docs.aws.amazon.com/wellarchitected/latest/devops-guidance/dl.ads.5-ensure-backwards-compatibility-for-data-store-and-schema-changes.html )。採用。

preflight-4: ran
機檢:shell-quote 資安-sonnet#F2
