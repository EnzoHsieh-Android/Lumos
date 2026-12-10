# code-CSharp選擇點回指b 第一輪——收貨紀錄

編號說明:原編號 code-CSharp選擇點回指 第一輪記帳時 `--spec` 誤填計劃筆記,指紋鏈對不上、帳不能撤,換成這個編號整輪重記;審查本身沒有重做,席報告逐字相同(見原編號目錄的〈改編號說明〉)。

## 席報告收貨

七席(正確性、邊界、資源、整合、通才、架構對齊、資安,都是 sonnet)全部交回之後才存檔。報告從各席逐字稿取最後一則以 `severity:` 開頭的回答存成 `r1-<席名>.md`(不從完成通知抄,通知會把角括號轉成跳脫字)。

- 格式:邊界、資源、通才、資安四份結尾有一行 `max severity: minor`,正規化工具判成機器轉不了;編排者沒有自己改,退回該席,四席各自重交整份報告、只把那一行改成「最高嚴重度:minor」(資源、通才、資安另把列表項的 severity 改成獨立行)。重交版重新存檔。正確性那份有一處縮排的 severity 行,用 `report-normalize --write` 純格式搬移。七份最後都是正規化格式。
- 引句:七份對 `r1-snapshot.patch` 全數錨定。
- 引用的檔案與行號:七份全數對得上。
- seat-check 只觀測:邊界、資源各有引句不在自己那一包(派工詞要它們另查包外的字串剝除與執行核心,屬派工允許);整合、架構對齊、資安各列一兩份沒提到的對照材料。不影響採信。
- git:收貨時 `git status` 只多出本卷證目錄,`reflog` 頭三筆都是編排者自己的提交,席位沒有動 repo。

## 派工疏失(照實記,第二輪改正)

1. **審查清單讀不到**:pitfalls manifest 放在 `/tmp/lumos-seat-staging/` 底下,席位守衛擋下讀取,七席都回報沒讀到(資源、整合兩席改跑 `lumos pitfalls --diff` 自取同類提示)。第二輪把清單內容直接貼進派工詞。
2. **固定席筆記沒附上**:鏡頭暖完到派工之間隔太久、計算超過 45 秒,掛鉤附不上固定席節點,派工詞尾端只附了逾時說明;七席都沒有逐節點答。第二輪在派工前一刻再暖一次鏡頭,輪詢到快取命中才派。
3. 測試檔那一包(T,4853 行)這一輪沒有派人逐行審,只由各席在需要時讀相關測試。

## 編號

正確性席 c1;邊界席 e1–e2;資源席 r1–r2;整合席 i1–i6;通才席 g1–g3;架構對齊席 a1–a7(1-a=a1、1-b=a2、1-c=a3、2-a=a4、2-b=a5、3-a=a6、3-b=a7);資安席 s1。共 22 條,major 3 條(a1、a2、i1)。

## 分組與去向

| 組 | 根因 | 哪幾條 | 去向 |
|---|---|---|---|
| 甲 | 語言差異沒走語言表、共用改動沒顯式化:一般破壞測試讀檔處寫死 `"csharp"`;共用寫檔保留換行對所有語言生效卻有兩條筆記互相矛盾、舊 PITFALL 沒作廢;掃描處多一個寫死 `"kotlin"` 的分支;C# 分支以內嵌方式放進核心 | a1 a2 a5 i5 a3 | a1:語言表加一欄(嚴格 UTF-8),讀檔處查表,並掃過整個改動裡其他寫死語言名的比較;a2+i5 合併折:保留換行是正當的共用修正(計劃範圍 5 明寫、語言中立),折法是把它顯式化——舊 PITFALL 標作廢並指向新規則、兩條 WHY 統一說法、補一支「一般破壞測試指令(不開選擇點跑法)對 Kotlin 整檔 CRLF 的檔寫回 CRLF」的測試釘住這個共用行為;a5:拿掉多餘分支;a3:放行(理由見下) |
| 乙 | 文件與筆記跟實作對不上 | i1 i2 i3 i4 i6 | i1:預期值表 S15 那一列改成跑不出結果並在〈用詞〉「沒有結果」補上「綁定的那支全被跳過」,計劃補充 (k) 交代這一列改了、需重簽預期值表;i2:型錄那處改成純文字不加連結;i3:從實機驗收證據整理一篇 Verification 筆記、更新計劃與規則包筆記的 updated 與職責;i4:skill 的設定範例拿掉 `//` 註解改放區塊外;i6:總路線與 C# 規則包各補一行 `REVISIT:` |
| 丙 | C# 的判讀規則漏收常見寫法 | g1 g2 e2 | g1:乾節點規則 CA-1 補 Serilog 的六個等級方法與 Write;g2:剖錯形狀規則的排除改成容許具名引數前綴;e2:測試檔判法補「點分段裡有 Test/Tests 結尾或常見測試輔助字樣」 |
| 丁 | 擋下訊息沒指出怎麼改 | c1 | 帶引號的 none 被擋時訊息講出「拿掉引號」 |
| 戊 | 效能與資源 | e1 r1 r2 g3 a6 | e1:剝除字串的樣式改成不會回溯的寫法並補大輸入測試;r1:暖身、基準、壞法三次之間各查一次要不要停;r2、g3、a6 放行(理由見下) |
| 己 | 同一判法或定義有兩份 | a4 a7 | a4:刪掉舊的那份定義(或改成指向新定義),只留一份;a7 放行 |
| 庚 | 讀結果檔時跟隨捷徑 | s1 | 讀結果檔時略過符號連結 |

**放行(都是 minor;本輪有 major 席,所以記帳時用 `--finding-source` 逐條指回席報告原條)**:
- a3:C# 分支以開關擋著、計劃 r3 已定成「由新參數從選擇點的兩個呼叫端傳進共用執行核心」;改成注入物件是大重構,碰推送閘核心,風險大於風格一致的收益。
- r2:壞法逾時跟暖身耗時取大是計劃範圍 6 的刻意設計(壞法要重新編譯、基準不用,避免編譯慢被誤判逾時變弱證據);卡死的壞法吃掉總時限,後果是後面的壞法記「沒跑」,不會判錯,而且有期限時已取小。
- g3:長串二元運算的輸出量是樣式命中設計本來就有的特性,Kotlin 一樣;只碰到上千項串接(產生碼),產生碼已另被略過。
- a6:記憶體上限用輪詢是因為 macOS 不強制 `RLIMIT_AS`(資源上限對常駐記憶體無效),鄰居的 `RLIMIT_FSIZE` 管的是寫檔大小、不是同一件事;專案裡沒有既有的記憶體防護可重用。
- a7:lumos 執行期不依賴規則包自檢程式能載入(那支載入失敗只回原因、不丟例外),所以不改成呼叫自檢程式那份;兩份的一致由 `t_cs_choice_edits` 守。

## 編排者重現

腳本放在 scratchpad 的 `l2-r1fix/repro.py`(載入 `scripts/lumos` 後直接呼叫函式)。

| 編號 | 做了什麼 | 看到什麼 | 結果 |
|---|---|---|---|
| c1 | `_choice_cs_cmd_problem('dotnet test --blame-hang-timeout 5m --blame-hang-dump-type "none"')` | 訊息說「設成 `(沒有值)`(不是 none)」 | HIT |
| e1 | `_cs_strip_spans("@"*N)` | N=20000 0.76 秒、N=40000 3.04 秒(平方) | HIT |
| e2 | `_cs_choice_test_name` 對 `src/MyApp.Tests.Common/Builders.cs`、`MyApp.TestUtilities/Fakes.cs` | 兩個都回 False(對照 `MyApp.Tests/X.cs` 回 True) | HIT |
| s1 | 在暫存夾放一個指向 `/etc/hosts` 的 `x.trx` 符號連結,照 `_choice_trx_read` 的列檔寫法列 | 符號連結被列進來 | HIT |
| i1 | `grep` 計劃預期值表 S15 那一列 | 預期寫「弱證據」;整合席附的 `_choice_cs_judge` 實跑輸出是 error(綁定的那支全被跳過) | HIT |
| i2 | `grep` 全 repo 與 `Projects/` 目錄 | 型錄那一處用了連結寫法,`Projects/` 底下沒有那篇 | HIT |
| a1 | 讀 `cmd_guard_kill` 讀目標檔那段 | `if _choice_lang_of(...) != "csharp":` 寫死語言鍵,在選擇點開關之外 | HIT |
| a2 i5 | 讀 `_kill_src_write` 與 `Systems/guard-kill` | 共用寫檔對所有語言保留整檔 CRLF;舊 PITFALL 仍教文字模式讀寫、沒作廢;兩條 WHY 說法相反 | HIT |
| a4 | 讀兩處 `_RULEPACK_SAMPLE_RE =` | 同名定義兩次,第一份執行期被第二份蓋掉 | HIT |
| a5 | 讀掃描那行 | `lang == "kotlin"` 兩支呼叫只差一個預設值參數 | HIT |
| r1 | 採信該席附的假 `_kill_run` 實跑輸出(停止旗標已真、暖身與基準照跑、停止檢查 0 次)並讀 `_ChoiceCsRun.baseline` | 兩次 dotnet 之間沒有呼叫停止檢查 | HIT(讀碼) |
| g1 g2 | 採信該席附的 ast-grep 實跑(規則檔讀碼確認接收者字表沒有 Serilog 方法、排除只認 `^out\s`) | 同席報告 | HIT(讀碼) |
| i3 i4 i6 | 讀 `Verification/` 目錄、skill 範例與 `json.loads` 讀設定、兩篇筆記有無 `REVISIT:` | 同席報告 | HIT |

沒有重現不到的條目(`--refuted-set none`)。

## 先查世界

- PRIOR-ART(丙,g1):Serilog 的六個等級是 Verbose、Debug、Information、Warning、Error、Fatal,各有同名方法,另有帶等級參數的 `Write`;靜態的 `Log` 與 `ILogger` 介面方法相同。採用:乾節點規則照這七個方法名補。來源:https://github.com/serilog/serilog/wiki/Configuration-Basics 、https://blog.postsharp.net/serilog-log-levels
- PRIOR-ART(丙,e2):.NET 沒有官方的測試輔助專案命名規範;常見寫法是 `<產品>.Tests.Common`、`<產品>.TestUtilities` 與 `.UnitTests`、`.IntegrationTests` 並列(單數 `.Test` 也有人用)。採用:照點分段判,不靠整個路徑段結尾。來源:https://www.ssw.com.au/rules/follow-naming-conventions-for-tests-and-test-projects 、https://cezarypiatek.github.io/post/structuring-test-projects-for-maintainability
- PRIOR-ART(戊,e1):正規式災難回溯的通則是「重複的前段跟後面的樣式能吃同一段文字」;修法是讓兩段互斥、或用佔有量詞/原子群組(Python 3.11 起支援)。採用:讓前綴只在不是 `$`、`@` 接著的位置起頭,或改用佔有量詞;補大輸入測試並確認改回原寫法會紅。來源:https://github.blog/security/how-to-fix-a-redos/ 、https://rules.sonarsource.com/python/type/Security%20Hotspot/RSPEC-5852
- PRIOR-ART(庚,s1):`Path.rglob` 預設展開 `**` 時不進符號連結的資料夾(3.13 加了 `recurse_symlinks`,預設 False),但對檔案本身的符號連結照列、`is_file()` 會跟隨。採用:列檔時另外排除 `is_symlink()`。來源:https://docs.python.org/3/library/pathlib.html 、https://github.com/python/cpython/pull/102616
- PRIOR-ART(戊,r2 放行的依據):Stryker.NET 的逾時用「初始測試跑的時間 × 倍數 + 額外毫秒」,初始跑是在建置之後量的、不含建置;但它用變異綱要一次編進全部壞法、壞法不必重新編譯,跟我們每個壞法要重新編譯不同,所以不照搬。網上找到寫明公式的頁面不是官方來源,只當線索。來源:https://stryker-mutator.io/blog/2021-30-10-announcing-stryker-net-1/ 、https://learn.microsoft.com/en-us/dotnet/core/testing/mutation-testing
- 其餘各組(甲、乙、丁、己)是本工具內部的一致性問題,沒有外部做法可查。
- 方向:這是第一輪,沒有連兩輪出現的根因組,不用查方向。
