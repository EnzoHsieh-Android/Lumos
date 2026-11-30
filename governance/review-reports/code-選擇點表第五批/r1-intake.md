# code-選擇點表第五批 r1 收貨紀錄

七席同輪收齊才落地,從逐字稿存。格式退回兩席(正確性:等級寫在列表項;邊界:缺檔級行、開頭結論句含否定的更高等級字樣),只改格式。收貨:七份引句全錨定。邊界席自承在自己的實驗目錄用萬用字元刪檔(只刪到自己剛建的檔);三個審查席實驗目錄收齊後已用字面路徑刪除。

席:正確性(minor,c1)、邊界(minor,e1–e3)、資源(minor,r1)、整合(minor,i1–i7)、通才(minor,g1–g4)、架構對齊(major,a1–a3)、資安(clean)。

## 分組與去向(全部重現於程式或實跑,沒有駁回;同輪有 major,minor 一律折)

| 組 | 發現 | 一句 | 去向 | 種類 |
|---|---|---|---|---|
| F1 | a3(major)、g4 | `_choice_also` 自己又寫一份拆別名,`_situation_rule_has_import` 已有同一段 | 折:抽共用小函式,兩處都叫它 | code |
| F2 | a2(major)、i5 | 測試從出處欄讀「Android 批」字樣認列號=前幾批用常數之外的第二種認法;標記表寫死列號又說不用改 | 折:改回固定常數 C-56~C-71(照 `_CB3_IDS` 做法),計劃 S5 跟著改 | code |
| F3 | g1、i4、c1 | 剝別名是新行為(舊列也受影響)、沒測試守 | 折:補測試釘住新行為,WHY 補一句 | code |
| F4 | g2 | 天花板第 6 條承認的萬用 import 行為沒測試釘 | 折:補測試釘住 | code |
| F5 | g3 | `p[:-2] != pkg` 是死碼(等價) | 折:拿掉 | code |
| F15 | a1 | 規則 message 前綴與批次稱呼跟前例不一致 | 折:message 前綴照第三批「業務情境」,批次稱呼統一「第五批」 | code |
| F6 | e2 | `remember` 用別名 import 時壞法編不過卻不補 | 折:天花板補這條(罕見、落成跑不出結果,不改共用判斷) | spec |
| F7 | e1 | 天花板「型別名與 . 之間夾註解」漏判寫反了 | 折:改成「. 與常數名之間夾註解」 | spec |
| F8 | e3 | 「區域函式不算」沒涵蓋匿名函式 | 折:用詞補匿名函式算進 doWork | spec |
| F9 | i1 | 計劃範圍 3 正文與 S1 預期值仍寫字面判法 | 折:改成實作判法 | spec |
| F11 | i3 | 規則包 WHY 的包後輸出量數字過期 | 折:改成實測值 | spec |
| F12 | i6 | README 選擇點表列數仍 55 | 折:改 71 並補第五批 | spec |
| F13 | i7 | 規則包第二批 WHY 括號插錯位置 | 折:改寫句子 | spec |
| F14 | r1 | 單行極長檔輸出平方成長(既有問題,新規則多了觸發詞) | 折:天花板記一條 | spec |
| F10 | i2 | Verification、S8、S11 還沒做 | 折:推送前做(範圍 6 實測與實編),結果寫 Verification | process |

## 先查世界

- PRIOR-ART: F1、F2——專案單一源原則(第二種做法即 major,templates §7.6);前幾批測試用常數列號 `_CB2_IDS`、`_CB3_IDS`,照抄。
- PRIOR-ART: F6——Kotlin 別名 import 後原名不可用的語意(Kotlin 官方 Packages and imports:https://kotlinlang.org/docs/packages.html ),改成天花板,不改 `_situation_rule_has_import` 共用語意(情境題也用它)。
