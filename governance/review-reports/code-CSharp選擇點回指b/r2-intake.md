# 第二輪收貨紀錄(code-CSharp選擇點回指b r2)

preflight-4: ran

- 凍結材料:r2-snapshot.patch(修前 07e659930 → 修後 beffb40f6 的修補鏡頭另附 r2-repair*.patch、r2-behavior-cases.md)。
- 九席全數交回;通才、文件、資安三席結尾寫成英文「max severity」被正規化工具擋,退回原席只改結尾那行重交(內容一字未動,重交版與初交版只差最後一行)。
- 機械收貨:report-normalize 九份皆過;quote-check 九份全數錨定;refcheck 唯一 missing 是 `governance/residual-index.json`(席位在查「這次有沒有新增殘留」時提到它,該檔本來就不存在於這個分支,屬查證敘述,不是證據引用);seat-check 只有「派工單列的 behavior-cases 沒被提到」的觀測提醒,不擋。
- 圖譜鏡頭這輪照第一輪做法由編排者事先算好手動貼進派工詞(lens 掛鉤 45 秒上限算不完,實算 3 分多鐘),各席「殘留段算不出來」那句是手貼版本的已知限制,四席自己翻差異確認沒有新增殘留。

## 發現清單與歸因

編號照席位字首:c=正確性、b=邊界、m=資源、u=通才、n=整合、d=文件、p=規則包、a=架構對齊。多席報同一件事合成一條、標多席。

| id | 席 | 嚴重度 | 一句 | 歸因 | 依據 |
|---|---|---|---|---|---|
| m1 | 資源 | major | C# 壞法測試沒有記憶體上限,刪陳述類壞法可一路吃到逾時(實測 1.7GB/秒) | 原有漏查 | 席位兩版同案例尖峰 2152/2153MB;兩版 grep GCHeapHardLimit 皆 0 |
| n1 | 整合、文件 | major | 測試檔判法被修補放寬(點分段、輔助字樣),計劃範圍 2、skill、test-guard 筆記、依據表沒跟上 | 修復回歸 | 修補 G3 只改程式;兩席同表 Testing/TestUtilities 修前 False 修後 True |
| n2 | 整合 | minor | 開跑前檢查④條文與程式判法不一致,引號值規則沒寫進計劃與 skill | 修復回歸 | 引號分支是修補 G1 新加 |
| n3 | 整合、文件 | minor | 補充 (b)(k) 說「有簽核指紋/要重簽」,帳上其實從沒簽過 | 修復回歸 | (k) 為修補新加;帳上 expected-signed 0 筆 |
| a1 | 架構對齊 | minor | trx 讀取排除符號連結,Kotlin 合併快篩讀結果檔沒有,docstring 卻寫「防護沿用那一組」 | 修復回歸 | 修補 G7 新加篩選,docstring 未改 |
| a2 | 架構對齊 | minor | 修補新增測試取名 r1fix,跟既有 fix<N> 慣例不一 | 修復回歸 | 修補新增 |
| p2 | 規則包 | minor | 規則把 Write 認成記錄方法,`log.Write(stream)` 被當記錄、不挑 CS-15 | 修復回歸 | 修補 G5 新加 Write;方向是少挑 |
| p1 | 規則包 | minor | `Log.ForContext<A>().Information(...)` 不被 CA-1 認出 | 原有漏查 | 席位兩版同結果 |
| c1 | 正確性 | minor | 結果檔宣告未知編碼時 `_choice_trx_read` 丟 LookupError 穿出 | 原有漏查 | 席位兩版皆 RAISED |
| u1 | 通才、文件 | minor | C# 未生效時同一次輸出又說「沒看 C#」又說「只看 Kotlin、C#」 | 原有漏查 | 兩席兩版輸出逐字相同 |
| b1 | 邊界 | minor | UTF-16 的 .cs 只改名或只改權限也被算成改到正式碼 | 原有漏查 | 席位兩版計數相同 |
| d2 | 文件 | minor | guard-kill 筆記與計劃白話說「唯一共用改動是寫檔保留換行」,同篇另有讀不了 UTF-8 記 drifted | 原有漏查 | 修前讀檔處無 UnicodeDecodeError 分支 |
| d5 | 文件 | minor | 條款 S5 綁的測試名是另一支的前綴,規格閘判弱證據 | 原有漏查 | 兩支在修前就並存 |
| d6 | 文件 | minor | 生效日核對與驗收天花板兩項沒有獨立 REVISIT 行 | 原有漏查 | — |
| d7 | 文件 | minor | 退版 grep 只掃 Projects/,漏掉寫在 Systems/ 的合約行 | 未判定 | 沒有修前文件可比 |
| d8 | 文件 | minor | 型錄說錨點「五種」,只列四種、詞表實為八個 | 原有漏查 | 修前修後同句 |

regression 判定(照共用範本 §3.1):修復回歸 = n1、n2、n3、a1、a2、p2;其餘都有兩版同結果的證據,判原有漏查;d7 未判定(文件沒有修前版可比,但修補沒碰那句)。所以記帳 `--regression-set n1,n2,n3,a1,a2,p2`。

## 處置

這輪有 major(m1、n1),依規則原報 major 一律折;原報 minor 放行要帶逐條出處。

- 折:m1、n1、n2、n3、a1、p1、p2、c1、u1、d2、d5、d6、d7、d8。
- 放行(編排者依使用者「無人值守,你代簽」授權代裁,待使用者複核):
  - a2:改名會連帶改計劃、第一輪修正紀錄與已通過的修正關卡引用的測試名,而 r1fix 這個前綴在檔內唯一、可搜尋;成本大於好處。
  - b1:方向是多擋不是漏放,已有逐行放行的出口;要分辨「內容沒變的改名」得另外比對兩端物件編號,是新的判讀面,留到這條路徑有真實誤擋再做。

## 先查世界

- PRIOR-ART:m1 — 查 .NET 官方 GC 設定文件(https://learn.microsoft.com/dotnet/core/runtime-config/garbage-collector):`DOTNET_GCHeapHardLimit` 設 GC 堆積硬上限,環境變數用十六進位;同一條指令下的所有 .NET 程序(含 dotnet test 先跑的編譯)都吃到。另查 Stryker.NET 文件(https://learn.microsoft.com/dotnet/core/testing/mutation-testing、https://github.com/stryker-mutator/stryker-net):同類工具對無窮迴圈壞法只靠逾時,沒有記憶體守衛的現成做法。採用:預設給一個寬鬆上限(4GB,避免壓到大型方案的編譯),使用者自己在環境裡設了就不覆蓋——不加新設定鍵。排除:太低的上限(會讓編譯失敗被誤判成編不過)。
- PRIOR-ART:p1、p2 — 查 SerilogAnalyzer(https://github.com/Suchiman/SerilogAnalyzer):它靠 Roslyn 型別資訊認 Serilog 呼叫。我們的規則包只有語法樹,做不到型別;採用的折衷是收窄字面:`Write` 只在第一個引數以 `LogEventLevel.` 開頭時才算記錄(Serilog 的 Write 多載第一個參數就是等級),並允許接收者是 `ForContext…(…)` 的呼叫鏈。排除:把所有 `Write` 都當記錄(本輪 p2 已證會吞掉寫檔呼叫)。
- PRIOR-ART:c1 — Python 標準函式庫 xml.parsers.expat 對未知編碼宣告丟 LookupError(https://docs.python.org/3/library/pyexpat.html);做法是把 LookupError 併進既有接住的例外組,記成讀不到結果,不另立路徑。
- PRIOR-ART:n1、n2、n3、d2、d5–d8、u1、a1 — 文件與訊息對齊,沒有外部規格可查;照程式現況改文件(u1 是改程式讓訊息只列真的會看的語言,並同步計劃 S13 字面)。

## 修補方向(給修補代理)

見派工詞;每組先寫會紅的測試、逐處改壞驗證,修後重跑相關子集。
