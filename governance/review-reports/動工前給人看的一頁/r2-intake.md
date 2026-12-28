# 第 2 輪收貨

- 四席都是 claude-sonnet-5-6。引句全部錨得到,引的程式行都在。
- 44 條(正確性 12、邊界 12、整合 12、架構對齊 8),照字面做會做錯的 29 條。第 1 輪是 44 條、31 條。
- **沒有收斂。照協調者裁定(兩輪不收斂就停),這一輪不折、不放行,停下來回報。** 處置閘因此不會過,照實留著。

編號:c1–c12 正確性、b1–b12 邊界、i1–i12 整合、a1–a8 架構對齊。

## 依根因分組(只列會做錯的 29 條)

| 組 | 條 | 根因 |
|---|---|---|
| 甲 工具要記得人回過什麼,再跟改過的計劃對起來 | c1 c2 c8、b1 b5 b6 b7、i1 i2 i3 i4、a5 | 計劃會變、題目會變、狀態會變,每一種都要一條對應規則 |
| 乙 工具要從一句整批的話核對有沒有漏 | c4 c5 c6 c7、b2 b3 b4、i7、a1 a2 a3 | 中文數字、範圍、舊號、數量、只講名稱,認得一種就漏另一種 |
| 丙 頁面本身 | c3 c9、i5 i6 i8、a4 | 待問列掛在不急的題底下會看不到;沒標旗標的待人題沒有人判急不急;工具原本會問的其他幾種題沒寫怎麼辦;人在別處回過的沒印 |

甲 12 條、乙 11 條、丙 6 條。甲跟乙共 23 條,占八成,而且都是第 1 輪修補才加的機制(項號固定、回過就不佔位、展開三道核對)自己帶來的。

## 重現

| 條 | 怎麼試 | 結果 |
|---|---|---|
| c1、b1、i1 | 三席各自把工具要印的那句來源餵進現有讀法 | HIT,三席都得到讀不懂,主流程走不通 |
| b2、c7、a1、i9 | 照條文走:重新展開不寫紀錄檔,行數不變 | HIT |
| c5、b3、a2、i7 | 看實驗程式:只抽阿拉伯數字 | HIT |

## 先查世界

PRIOR-ART: 甲:GitHub 的「有新提交就作廢舊的核准」是一刀切,不去判斷哪一部分沒變、還能沿用。政府網站的「送出前看一次」頁面也是每次從現在的答案重印,不記得上次看過什麼。https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches 、 https://design-system.service.gov.uk/patterns/check-answers
方向:要換 — 同一個根因(工具從人的話推出答案、再跟會變的計劃對起來)在停案的那一段三輪、在這一份兩輪都沒收斂;外面的做法是不記、重印。https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches 、 https://design-system.service.gov.uk/patterns/check-answers
