# 代碼審第 3 輪收貨紀錄

七席:正確性、邊界、整合、資源、通才、架構對齊、資安。席報告一個字都沒改。資安席零發現,所以沒有引句可核對。整合席交報告時還有一個自己開的等待迴圈沒收,後來兩則通知都只說迴圈結束、報告不變,所以存的是第一次交的那一份。派工鏡頭在這台機器會超時,固定席筆記照舊由共同派工說明直接貼給每一席,七席都逐條答了。

第 2 輪的修正關卡:全部通過(327.4 秒),受波及的殺傷力配方重跑過。這一輪的審材接的是新主線(選擇點減輕人工負擔那一批已合進去),修補差異是「修前提交併上同一個新主線」對修後提交,主線自己的改動不在裡面。

輪內有 major,所以每一條都折,沒有放行。

## 重現表

先寫測試在修之前的程式上跑,紅就是重現。

| id | 席與原編號 | 等級 | 一句話 | 重現 |
|---|---|---|---|---|
| A1 | 架構對齊 F1 | major | 規格閘「是不是新計劃」自己另算一份,讀不到日期時跟共用那支相反 | HIT(t_spec_origin_rc_zero_stays_zero 修前紅) |
| N1 | 通才 F1 | major | 指數七位以上的數字讓整支指令當掉 | HIT(t_spec_origin_odd_numbers) |
| N2 | 通才 F2 | minor | 引用行裡的 `<!-- -->` 被當註解刪掉,原話不再逐字 | HIT(t_spec_origin_plan_wording) |
| N3 | 通才 F3、邊界 F4 後段 | minor | 太長的列同時印「沒讀」與「現在 0 格」 | HIT(同上) |
| N4 | 通才 F4、正確性 F1 | minor | 名字像測試、沒有認得的標註、又不在測試資料夾的檔,不再列成沒查 | HIT(同上) |
| B1 | 邊界 F1 | major | 「.7z」這種「小數點、數字、字母」讓整支指令當掉 | HIT(t_spec_origin_odd_numbers) |
| B2 | 邊界 F2 | minor | `verify(exactly = 1) { … }` 大括號裡的呼叫被當成說明,裡面的值沒人問 | HIT(t_spec_origin_call_shapes) |
| B3 | 邊界 F3 | minor | CsvSource 帶不影響欄位的旗標就整支不查 | HIT(同上) |
| B4 | 邊界 F5 | minor | 原話寫在註解裡時,說成計劃沒有這一節 | HIT(t_spec_origin_plan_wording) |
| C1 | 正確性 F2、邊界 F4 | minor | 分隔列寫一兩個減號就誤報「沒讀進去」 | HIT(同上) |
| C2 | 正確性 F3 | minor | `Assert.That(布林式, "說明")` 把說明當預期值、真正寫死的值沒查 | HIT(t_spec_origin_call_shapes) |
| R1 | 資源 F1 | major | 一支測試有幾十萬個值時,時間上限擋不住 | HIT(整趟 59.9 秒;修後 18.4 秒) |
| R2 | 資源 F2 | major | 一行塞上千個宣告時平方級,而且在看時間之前 | HIT(整趟 49.3 秒;修後 4.2 秒) |
| R3 | 資源 F3 | minor | 改動前的檔整批同時留在記憶體 | HIT(讀碼;自己造的輸入量到的差別比席位小:579 對 552 MB) |
| T1 | 整合 F1 | major | 「回傳碼不變」的測試兩邊本來都是 1,改壞看不出來 | HIT(改壞兩處都照綠;新測試會紅) |
| T2 | 整合 F2 | minor | 「舊版只查這次改到的檔」沒有測試守 | HIT(同上) |
| T3 | 整合 F3 | minor | 規格閘的題數漏算降級,測試照綠 | HIT(同上) |
| D1 | 整合 F4 | minor | 手冊舉的「付款、刪除」其實不會讓風險變高 | HIT(照席位的清單跑) |
| D2 | 整合 F5 | minor | 排乾模糊措辭那一步會掃到逐字原話,手冊沒講不要改 | HIT(讀手冊) |
| D3 | 整合 F6 | minor | 指令索引為了省字數刪掉一句有探針依據的規矩 | HIT(讀差異) |

## 歸因

- 有證據的修復回歸(第 2 輪的修補造成的):N1、N2、N3、N4、B1、B2、B3、B4、C1。席位都附了修前修後兩版的結果。
- 有證據的原有漏查:A1、C2、R1、R2、R3、T1、T2、T3、D1、D3。
- D2 席位寫未判定。編排者補查:排乾那一句在第 2 輪修補前、第 1 輪修補前與主線三個版本都一字不差,而〈需求原話〉這一節在第 1 輪就有了,所以是原有漏查,不是修補造成的。

## 根因分組與折法

1. 時間與記憶體上限(R1、R2、R3):兩個點名的迴圈各自修好;另外在最外面加一道硬上限,超過就整段中斷、只查計劃裡的值並講明。舊檔改成分批讀。
2. 怪輸入讓整支指令當掉(N1、B1):小數點開頭的數字自成一種寫法,整數部分不會再是空的;只有寫得成一般小數的才拿去加減。另外一支檔剖析出錯只丟那一支。新舊兩版用四十萬組亂數字串對照,除了會當掉的那些以外結果完全一樣。
3. 把值認錯或該講沒講(N2、N3、N4、B2、B3、B4、C1、C2):各自改,每一種寫法一個案例。
4. 重做既有的東西(A1):改用全庫同一支。
5. 測試缺口(T1、T2、T3):新夾具本來就回 0,先斷言摘要真的印出來,再比回傳碼。
6. 手冊(D1、D2、D3)。

## 先查世界

- 第 1 組 PRIOR-ART:Semgrep 對單一支檔設逾時,逾時就跳過、掃完列出跳過了哪些(https://docs.semgrep.dev/kb/semgrep-code/semgrep-scan-troubleshooting 、https://docs.semgrep.dev/kb/rules/rule-file-perf-principles );Python 標準庫能做到的對應是鬧鐘訊號,限制是只能在主執行緒、Windows 沒有、單一個很長的 C 呼叫要等它回來(https://docs.python.org/3/library/signal.html )。採用:只當最外層保險,裡面逐段的檢查留著。沒採用:另開子程序跑(多一次啟動,規格閘每次都要付)。
  方向:要換 — 第 1、2、3 輪這一組都有 major,每輪都是「又找到一段沒看時間的迴圈」。兩個來源的做法都是由外面的人計時,不是靠每一段自己記得看。所以這一輪起改成外層計時。無人值守,這個決定由編排者照主人授權的「一路做完不等人」先採用,回報時列出。
- 第 2 組 PRIOR-ART:Decimal 預設的指數上限就是 999999,處理來路不明的數字要自己先設上限(https://www.python.org/pipermail/python-dev/2018-July/154836.html );Semgrep 把剖析不了的檔跳過並列出(同上)。採用。
  方向:對 — 切詞這一組第 1、2 輪也有 major。業界對這種切詞的補強是拿亂數輸入測「不會當掉」這個性質(CPython 對標準庫也這樣做:https://www.python.org/pipermail/python-dev/2018-July/154836.html ),寫法本身不用換,缺的是這種測試,這一輪補上。
- 第 3 組 PRIOR-ART:GFM 的分隔列是一個以上的減號,前後可有冒號(https://github.github.com/gfm/ );NUnit 的 `Assert.That(布林式, 說明)` 等同 `IsTrue`(https://docs.nunit.org/articles/nunit/writing-tests/assertions/assertion-models/constraint.html )。MockK 的 `verify` 有 `exactly`、`atLeast`、`atMost`,要驗的呼叫寫在後面的大括號裡(https://javadoc.io/static/io.mockk/mockk/1.13.1/mockk/io.mockk/verify.html );JUnit 的 CsvSource 裡,去空白、空值、長度上限這幾個旗標不影響欄位位置,換分隔字元、標題列那幾個會(https://docs.junit.org/6.0.1/api/org.junit.jupiter.params/org/junit/jupiter/params/provider/CsvSource.html )。
  方向:對 — 第 1、2 輪也有這一組。這一輪這組沒有 major;純文字比對認不完所有寫法是已知天花板,認不得的照列。
- 第 4、5、6 組 PRIOR-ART:改用 repo 內既有的函式或補測試、補手冊,沒有新機制,不另查。
