# 代碼審第 1 輪收貨紀錄

七席:正確性、邊界、整合、資源、通才、架構對齊、資安。引句全部錨得到;正確性、整合、資安三份第一次格式不合,退回原席重交,編排者沒有改報告。派工鏡頭在派工當下超時,七席都沒有附到固定席筆記;下一輪派工前先暖快取。

輪內有 major,所以每一條都折,沒有放行。

## 重現表

先寫測試在修之前的程式上跑,紅就是重現。

| id | 席 | 等級 | 一句話 | 重現 |
|---|---|---|---|---|
| C1 | 正確性、通才、邊界、整合 | major | 「一百」「1,000」認不得,人說過的數字當成沒說過;負號丟掉 | HIT(t_spec_origin_number_forms 修前 17 條紅) |
| C2 | 正確性 | major | 引句只共用「系統」兩字就算人說的 | HIT(t_spec_origin_boilerplate_words) |
| C3 | 正確性 | minor | assertTrue(f(15)==31)、InRange 把實際值當預期 | HIT(t_spec_origin_expected_side) |
| C4 | 正確性 | minor | 具名參數、WithMessage、C# 的 \x 跳脫 | HIT(同上與 number_forms) |
| C5 | 正確性 | minor | Should 類的比對鍵不含主詞 | HIT(t_spec_origin_expected_side) |
| B1 | 邊界 | major | 混用認得與不認得的斷言時,不認得的值無聲消失 | HIT(t_spec_origin_unknown_asserts) |
| B2 | 邊界 | minor | 科學記號與二進位消失或拆壞 | HIT(t_spec_origin_number_forms) |
| B3 | 邊界 | minor | 預期值表讀不進去的列、重複編號、第二張表沒講 | HIT(t_spec_origin_table_gaps) |
| B4 | 邊界 | minor | 原話與測試字串沒做 NFC | HIT(同上) |
| B6 | 邊界 | minor | 人改口之後條款仍標人說的 | HIT(同上) |
| B7 | 邊界 | minor | 原話開頭是減號時沒講怎麼寫 | HIT(t_spec_origin_answer_edges) |
| I1 | 整合 | major | AI 名單只測三個名字 | HIT(改壞名單照綠;補 t_spec_origin_ai_names) |
| I2 | 整合 | major | 手冊沒講放原話可能讓風險變高 | HIT(讀手冊) |
| I3 | 整合 | minor | 另外四道檢查改壞照綠 | HIT(四道各補測試) |
| I5 | 整合 | minor | 手冊範例不完整、日期在未來、回傳碼說法不全 | HIT(讀手冊) |
| I6 | 整合 | minor | 大型輸入測試的時間餘裕偏小 | HIT(照報告的量測;修後見〈效能〉) |
| R1 | 資源 | major | C# 斷言後一大段空行平方級 | HIT(t_spec_origin_time_budget) |
| R2 | 資源 | major | 原話標頭一行 0.2 秒、幾百行卡住 | HIT(同上) |
| R3 | 資源 | major | 共用長常數每支測試展開一份 | HIT(同上) |
| R4 | 資源、邊界 | major | 每列舉證重建整份原話的索引 | HIT(同上) |
| R5 | 資源、通才 | major | 每列「原本就這樣」叫兩次 git | HIT(同上) |
| R6 | 資源、架構對齊 | minor | 兩個 git 呼叫沒帶截止時間 | HIT(讀碼) |
| R7 | 資源 | minor | 中文片段逐值掃整份原話,不看時間 | HIT(讀碼) |
| T1 | 通才 | minor | 一步加減的快取鍵沒含那一列的輸入 | HIT(t_spec_origin_table_gaps) |
| T2 | 通才 | minor | 原話中間空一行,後段不見而且沒講 | HIT(同上) |
| T3 | 通才 | minor | 題號在鎖外算,會撞號 | HIT(t_spec_origin_answer_edges) |
| T4 | 通才 | minor | 同一個變數又是輸入又是預期時誤報 | HIT(t_spec_origin_expected_side) |
| T6 | 通才 | minor | 中文數字重做了既有函式 | HIT(讀碼) |
| T8 | 通才 | minor | 資料列算兩次、正式程式也當測試檔剖析 | HIT(讀碼) |
| T9 | 通才 | minor | 不同檔同名測試掛錯條款 | HIT(t_spec_origin_link_and_names) |
| A1 | 架構對齊 | minor | 生效日沒有環境變數覆寫 | HIT(t_spec_origin_plans_without_sections) |
| A2 | 架構對齊 | minor | 擋下訊息多包一層 | HIT(讀碼) |
| A4 | 架構對齊 | minor | 第四份 name-status 解析 | HIT(讀碼) |
| S1 | 資安 | minor | 無人值守時 AI 可能照提示代答 | HIT(輸出沒有提醒;t_spec_origin_answer_edges) |
| S2 | 資安 | minor | 不跟捷徑的守衛沒測試 | HIT(修前就擋得住,只缺測試;補 t_spec_origin_link_and_names) |

證據包 Eb1e4d76b6e2e(開檔沒關)由整合席判誤報:那一處用 `with open`,會關。

## 根因分組與折法

1. 同一個數字有很多寫法(C1、B2、T6、C4 的 \x):切詞只認一種寫法。一次補齊中文到億、千分位、負號、科學記號、二進位;一到九十九改用既有函式;程式碼裡的逗號仍當分隔。順手修掉同族:表情符號寫成兩個 \u 時會整個消失。
2. 比對字詞沒拿掉句式用字(C2)。
3. 看不懂就要講(B1、B3、T2、R3 的上限):斷言、表格列、引用行、值太多的常數,全部改成列出來。
4. 分不清預期與實際那一邊(C3、C4、C5、T4、T1)。
5. 時間上限沒罩住(R1、R2、R4、R5、R6、R7、R3、I6):正則不留兩段相鄰空白;原話與舊檔的索引每份只建一次;截止時間一路傳到舉證核對、單檔解析與 git。
6. 同一個字兩種編碼(B4)、改口(B6)、撞號(T3)、同名測試(T9):各自一處。
7. 照既有慣例(A1、A2、A4、T8)。
8. 測試與手冊缺口(I1、I2、I3、I5、S1、S2、B7)。

## 先查世界

- 第 1 組 PRIOR-ART: 現成套件 cn2an 支援中文數字到億以上(https://pypi.org/project/cn2an/0.5.8 )。零依賴家規,不引入套件,只寫需要的換算;「一萬二」是 12000 的規則照它。
- 第 2 組 PRIOR-ART: 需求追溯的研究比對字詞前先拿掉停用詞(https://www.cs.wm.edu/~denys/pubs/ICPC10-traceability.pdf )。採用,清單只放條款句式與口語裡到處都有的字。
- 第 3、4 組 PRIOR-ART: 找測試裡寫死數字的工具只看認得的斷言參數,自訂斷言會漏(https://arxiv.org/html/2405.04063v1 、https://arxiv.org/pdf/2108.04639.pdf )。業界也沒有通用解,所以不追求認得全部,改成把看不懂的逐處列出。
- 第 5 組 PRIOR-ART: 佔有量詞不回頭重試,Python 3.11 起內建(https://learnbyexample.github.io/python-regex-possessive-quantifier )。採用;專案最低版本是 3.14。
- 第 6、7、8 組 PRIOR-ART: 沒有上網查。改的是沿用 repo 既有函式與補測試,沒有新做法要選。

## 效能

修後量的(機器忙,負載約 18):斷言後十萬個空行 0.1 秒;八千條條款加八千列預期值加八千列舉證 9.7 秒;四千支新測試檔 7.9 秒、記憶體峰值 19 MB。

## 六功能重跑

修補前後幾乎一樣:含降級 96 → 95 條,抓到 11/32 不變,誤報 58 不變。原型抓到的 10 個都還在。修補是看過審查結果才做的,不是看這六個功能的數字調的。
