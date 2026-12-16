# 代碼審第 2 輪收貨紀錄

七席:正確性、邊界、整合、資源、通才、架構對齊、資安。整合席第一次交的有一句引句包了引號、總結句提到比檔首高的等級,退回原席自己重交;編排者沒有改報告。資安席零發現,所以沒有引句可核對。派工鏡頭在這台機器會超時,固定席筆記改由共同派工說明直接貼給每一席,七席都逐條答了。

第 1 輪的修正關卡:全部通過(402.7 秒),受波及的殺傷力配方另外重跑過。

輪內有 major,所以每一條都折,沒有放行。

## 重現表

先寫測試在修之前的程式上跑,紅就是重現。

| id | 席 | 等級 | 一句話 | 重現 |
|---|---|---|---|---|
| P1 | 資源、通才 | major | 很長的逗號數字串越比越慢,四萬字 3 秒以上 | HIT(t_spec_origin_outer_limits 修前 15.7 倍) |
| P2 | 資源 | major | 「數字+一長串萬」算出天文數字,指令直接崩 | HIT(同上,修前 ValueError) |
| P3 | 資源 | major | 像斷言而不認得的呼叫一層包一層時平方級 | HIT(照報告的輸入修前 16 秒、修後 0.02 秒) |
| P4 | 資源 | minor | 不含預期值的斷言包很多層時平方級 | HIT(同上) |
| P5 | 資源 | minor | 宣告很多又沒有分號的檔平方級 | HIT(20 萬個宣告修前 17 秒) |
| P6 | 資源 | minor | 每條斷言引用很多大常數時全部搬完才截 | HIT(3.5 MB 的檔修前 15 秒、修後 3 秒) |
| P7 | 資源 | minor | 算起點的 git 不吃同一個時間上限 | HIT(讀碼) |
| G1 | 邊界、通才 | major | 規格閘那行印「0 題」,其實有檔沒查成或整段沒查 | HIT(t_spec_origin_screen_details) |
| G2 | 邊界、正確性 | major | 表少了分隔列,第一列資料無聲不見 | HIT(同上) |
| G3 | 邊界 | minor | 註解掉的原話照樣算人說的 | HIT(同上) |
| G4 | 邊界 | minor | `.25` 被當成 25;指數很大的數字不見 | HIT(同上) |
| G5 | 邊界 | minor | 完全沒有改動時沒講,看起來像查過 | HIT(同上) |
| A1 | 架構對齊 | major | 測試檔的判法另寫一套,`Latest.kt` 也被當測試檔 | HIT(t_spec_origin_which_test_files) |
| A2 | 架構對齊 | major | 有上限的讀檔另寫一份 | HIT(讀碼;既有 `_retro_read_bytes` 結果相同) |
| A3 | 架構對齊 | minor | Kotlin 測試標註名單在新碼裡有兩份,漏 `@TestFactory` 等 | HIT(t_spec_origin_which_test_files) |
| A4 | 架構對齊 | minor | 寫回回答沒有治理帳、中斷訊號處理 | HIT(讀碼;是取捨,寫進計劃〈不做〉) |
| C1 | 正確性 | minor | 一題兩個值、人只否決一個時,兩個都不算 | HIT(t_spec_origin_screen_details;印出怎麼留其中一個) |
| C2 | 正確性 | minor | 測試名與斷言尾端的說明被當成測試輸入 | HIT(t_spec_origin_more_asserts) |
| C3 | 正確性 | minor | `@CsvSource(value = [...])` 第二列起對錯位置 | HIT(同上) |
| C4 | 正確性 | minor | `Assert.That` 的說明字串被當預期值 | HIT(同上) |
| C5 | 正確性 | minor | C# 驗證呼叫次數的數字沒查 | HIT(同上) |
| C6 | 正確性 | minor | 題號受大小寫與測試順序影響 | HIT(t_spec_origin_screen_details) |
| C7 | 正確性 | minor | Kotlin 鏈上的反引號 as 把斷言切斷 | HIT(t_spec_origin_more_asserts) |
| N1 | 通才 | minor | 沒空格的「100,200,300」併成一個數 | HIT(t_spec_origin_screen_details) |
| N2 | 通才 | minor | 兩個輸入加減算得出來的值只印個數,看不到是哪些 | HIT(t_spec_origin_more_asserts) |
| I1 | 整合 | minor | 排序裡「越多測試用到越先問」改壞照綠 | HIT(補 t_spec_origin_screen_details) |
| I2 | 整合 | minor | 控制字元跳脫改壞照綠 | HIT(同上) |
| I3 | 整合 | minor | 規格閘的題數改壞照綠 | HIT(同上) |
| I4 | 整合 | minor | 手冊範例照抄後條款 S2 仍是 AI 補的;題號長什麼樣沒講 | HIT(讀手冊) |

整合席的 I1 自己標 minor,並請主審決定要不要算 major。維持 minor:改壞只影響先問哪五題,其餘題目照列。反正這一輪全折。

## 歸因

- 有證據的修復回歸:P1、P2、P3(第 1 輪新寫的千分位、單位換算、像斷言而不認得的掃描)、N1(千分位)。
- 有證據的原有漏查:P4、P5、P6、P7、G1、G2、G3、G4、G5、A1、A2、A3、C1 到 C7、I1、I2。
- 還沒判定:A4(席位寫未判定;那是取捨,不是行為)、N2、I3、I4(席位沒有跑修前版本)。所以記帳時不帶修補因果那一欄。

## 根因分組與折法

1. 越比越慢(P1 到 P7):千分位只在一串數字的開頭試一次;單位最多四個字;外層沒有寫死的值就整段跳過;先看名字再切參數;分號只在同一行找;值滿了就停;起點的 git 吃同一個時間上限。原話、依據格、條款、表格列的每一行都設 4000 字上限。新測試量「輸入四倍、時間幾倍」,不是只量一個大小。
2. 沒查成卻看起來像查過(G1、G2、G5、N2):各自在同一處講出來。
3. 把不是值的字當成值,或把值認錯(G3、G4、C2 到 C5、C7、N1、A3)。
4. 重做既有的東西(A1、A2):改用 `_choice_is_test` 與 `_retro_read_bytes`,自己那兩份刪掉。
5. 題號與回答(C1、C6、A4)。
6. 測試與手冊缺口(I1 到 I4)。

## 先查世界

- 第 1 組 PRIOR-ART:CodeQL 對這類寫法的建議是「改掉會從每個位置重試的寫法,或確保比對的字串夠短」,範例就是先擋超過 1000 字的輸入;網址 https://codeql.github.com/codeql-query-help/java/java-polynomial-redos 。Semgrep 另外用單檔大小、平均行長與逐規則逾時三道上限:https://docs.semgrep.dev/kb/rules/rule-file-perf-principles 。兩個都採:比對改成線性,計劃文字的每一行設上限;測試檔本來就有單檔、行數、行長三道上限。Python 把大整數轉字串的 4300 位限制也是為了擋平方級(https://github.com/python/cpython/issues/96874 ),所以不調高上限,改成不產生那種大數。
  方向:對 — 這一組第 1、2 輪都有 major。世界上的做法是「線性寫法加外層上限」,不是換工具;上面兩個來源都是這樣。查過但沒採的:先試過「括號疊超過 200 層就不查」,改成線性寫法之後不需要,而且會讓深層輸入沒查到,已拿掉。
- 第 2 組 PRIOR-ART:同一個 repo 的既有慣例「沒檢查到不等於乾淨」(新增告警閘把沒檢查到列成另一種結果);照用,不另查。
  方向:對 — 第 1 輪也有「看不懂就要講」那一組而且有 major。找測試異味的工具同樣漏掉自訂斷言(https://arxiv.org/abs/2108.04639 ),CodeQL 與 Semgrep 也都把跳過的檔另外列出(https://docs.semgrep.dev/kb/semgrep-code/semgrep-scan-troubleshooting );形狀沒錯,缺的是摘要那一行也要講。
- 第 3 組 PRIOR-ART:逗號後沒有空格照慣例是同一個數(https://unicode.org/mail-arch/unicode-ml/y2011-m03/0065.html );人打字常省空格,所以只在原話這一邊兩種都收。斷言參數的順序照 NUnit、Moq、NSubstitute、AssertJ、JUnit 5 的簽名。
  方向:對 — 第 1 輪也有同一組而且有 major。純文字比對本來就認不完所有斷言寫法(https://arxiv.org/abs/2108.04639 、https://arxiv.org/abs/2405.04063 );換成真的語法剖析器要加依賴,跟零依賴家規衝突,這一段只提示不擋,認不得的照列,夠用。
- 第 4、5、6 組 PRIOR-ART:都是改用 repo 內既有的函式或補測試、補手冊,沒有新機制,不另查。
