severity: major

**審查範圍**:我對整份 spec 逐節讀過,並在臨時副本實跑。具體做了四件事。
- 用引擎的 `_choice_file_points` 逐行看 8 支小檔挑到哪一列、換成什麼。
- 在 .NET 9 上編 6 個換出來的壞法。
- 在規則包副本上做了約 45 處改壞實驗,每次跑 `-k cs_choice_b3`。
- 核對硬門表與卷證的數字。

臨時目錄已用字面路徑刪除。

**逐列抽查**:時間長度(CS-76 到 CS-80)、四捨五入(CS-84 到 CS-87)、字串比較(CS-88、CS-89)、排序(CS-90、CS-91)、條件取反(CS-81)、複合指派(CS-82、CS-83)、`JsonIgnoreCondition`(CS-92、CS-93)、`GetValueOrDefault`(CS-117)這幾組,加上 CS-94、CS-95、CS-96、CS-97 到 CS-101、CS-104、CS-105、CS-108、CS-118、CS-119,共 36 列。除下列發現外沒有找到錯。

---

severity: major
**發現 1:CS-76 到 CS-80 只排除「直接當引數」的 `Math.Round(…, MidpointRounding.…)`,同一行看得見的「帶整數算術的引數」沒排除,換出來編不過(CS0121)。**
- spec 段落:〈開工前硬門〉「兄弟寫法回整數、下游把它交給 `Math.Round`…」那條,以及型錄 CS-76 到 CS-80 的規則欄。
- 實跑:`var d3 = Math.Round(ts.TotalMinutes / 60, 2, MidpointRounding.AwayFromZero);` 引擎挑 CS-78,換成 `Math.Round(ts.Minutes / 60, 2, MidpointRounding.AwayFromZero)`。
- 原因:`int / int` 還是整數,在 `decimal` 與 `double` 兩個多載之間模稜兩可。`ts.TotalHours * 2` 也一樣。
- dotnet 9 建置確認 CS0121:`'Math.Round(decimal, int, MidpointRounding)' and 'Math.Round(double, int, MidpointRounding)'`。
- 影響:這是「已經修好捨入模式」的常見寫法,每一行都是跑不出結果、要人逐行放行。
- 用 `/ 60.0` 則編得過,所以排除要看「引數是不是只有 `TotalX` 與帶小數的運算」,不能整個放寬。
- 計劃 §開工前硬門「直接寫在…引數裡的那一種,規則已排除」只涵蓋直接引數,算術包住的那一種沒有列進已知限制。
- 這個形狀規則看得見,照 r1 自己訂的標準(「寫法固定、規則認得出來的要排除」)該排除。
- blocking: 是。照字面實作,消費專案在這種寫法上每次推送都被編不過的壞法擋下。
- file: `configs/ast-grep/csharp-choice/rules-choice/api.yml:943-955`(CS-76 的排除只用 `inside: member_access_expression inside: argument`,深度 1)。

severity: major
**發現 2:CS-108 對「存在性檢查」挑到必然等價的壞法,還蓋掉能殺得掉的比較運算子壞法。**
- spec 段落:型錄 CS-108、CS-109 與〈型錄列一覽〉。
- 實跑:`if (s.IndexOf("@") >= 0)`、`if (s.IndexOf("@") != -1)`、`s.IndexOf(',') > -1 ? …` 都挑 CS-108,換成 `LastIndexOf`。
- 這三種寫法只問「有沒有出現」,`IndexOf` 與 `LastIndexOf` 對任何輸入結果都相同,測試不可能殺掉,只能放行成「等價」。
- 同一行本來由 CS-3 挑 `>= 0` 變 `> 0`(能殺),因為 API 級先挑而被蓋掉。
- 這是舊式 C# 最常見的 `IndexOf` 用法。型錄列文只問「第一個還是最後一個」,沒講存在性檢查等價。
- 規則可排除:`IndexOf(…)` 的父節點是跟 `0`/`-1` 比的二元運算式。
- blocking: 是。常見寫法上必然產生放行雜訊,而且蓋掉有效壞法。
- file: `configs/ast-grep/csharp-choice/rules-choice/api.yml`(CS-108 規則,約 1550-1570 行,只有「被呼叫的成員名」排除)。

severity: major
**發現 3:新規則的排除臂有數處改壞後測試照綠,條款 S2、S9 沒釘住。**
- 做法:在副本逐處改壞,跑 `-k cs_choice_b3`。以下這些改壞後 241 條全綠:
  - uoi.yml CS-81 排除名單拿掉 `IsProduction`、拿掉 `IsStaging`、拿掉 `IsEnvironment`(三個各自單獨拿掉),全綠。型錄與 §實務隱患都宣稱不收,樣本只有 `IsDevelopment` 與 `IsEnabled`。
  - aor.yml CS-82 拿掉「右邊是匿名方法」排除,全綠(CS-83 那份有被釘)。
  - aor.yml CS-83 拿掉「右邊是 `new` 物件」排除,全綠(CS-82 那份有被釘)。
  - aor.yml CS-82、CS-83 拿掉「右邊是 `new(…)` 目標型別推斷」排除,兩列都全綠。
  - aor.yml CS-82 拿掉 `do`-`while` 游標排除,全綠(CS-83 那份有被釘)。
  - aor.yml 兩列的「右邊是同型別區域函式」排除、「左邊是 `event` 屬性式宣告 `event_declaration`」排除,全綠(`event_field_declaration` 那臂有被釘)。
  - uoi.yml CS-81 `? :` 子條件「不在有二元運算式的包住它的運算式內」那一臂,全綠。
- 被釘住的有:`IsEnabled`、`disposing`、`while`/`do` 的 CS-81 自身、CS-82 與 CS-83 的 `for`、方法群組成員臂、`event_field`、深巢狀三處(`inside` 直接寫與子樹檢查排最前,各改回都紅)、`CS-96` 接收者與 `System.` 前綴、`CS-92`/`CS-93` 的 `JsonIgnore` 排除、`CS-118`/`CS-119` 的 switch 排除、`CS-76` 到 `CS-80` 各自的 `Math.Round` 排除。
- 規則是 CS-82 與 CS-83 兩份複製,樣本只給其中一份標了反例,另一份的同一臂沒人釘。
- 正確性 r1 F2 同類(「改壞候選欄原本五支測試全綠」)被評為 major,這裡是同一類。
- blocking: 是。spec 宣稱 S2 釘了這些排除,實際改壞不會紅,日後退化沒人知道。

severity: minor
**發現 4:CS-108 的壞法 `LastIndexOf` 在 `IndexOf(char, StringComparison)` 上編不過,也在更多 `IList` 一族上編不過,已知限制沒列。**
- 實跑:`s.IndexOf('x', StringComparison.Ordinal)` 引擎挑 CS-108,換成 `s.LastIndexOf('x', StringComparison.Ordinal)`。dotnet 9 建置結果是 CS1503:`cannot convert from 'System.StringComparison' to 'int'`。
- `string.IndexOf(string, StringComparison)` 編得過,只有 `char` 那個多載不行。
- 已知限制只列 `IList<int>.IndexOf`(CS1929)。`Collection<T>`、`ReadOnlyCollection<T>` 也沒有 `LastIndexOf`,同樣編不過(我只實測了 `char`+`StringComparison` 這個,後兩個是 API 常識)。
- blocking: 否。每筆放行即可,但型錄限制段不完整,不是寫錯。

severity: minor
**發現 5:「有前綴運算式就不收」排除過寬,連沒有任何既有列可挑的 `-1`、`~x` 也一起擋掉。**
- 實跑(沒有任何列挑):`total += -delta;`、`total -= -delta;`、`if (l.Contains(-1)) total = 1;`、`if (Check(-1)) total = 2;`、`if (Check(~delta)) …`、`var k = Check(-2) ? 1 : 2;` 整行都沒有壞法。
- 原因:UOI 既有列只有 CS-9(`!`),沒有一列會動 `-` 或 `~`。
- 規則註解與 §既有列優先講的是「那一行既有的運算子列會命中」,對 `-1` 這種不成立。
- 影響只是漏挑,不是誤挑;屬於「該命中沒命中」。
- 規則改成只排除 `!` 開頭的前綴運算式即可。
- blocking: 否。只是少問幾題。

severity: minor
**發現 6:單行的 `.OrderBy(…).ThenBy(…)`、`.OrderByDescending(…).ThenByDescending(…)` 永遠輪不到 CS-90、CS-91。**
- 實跑:`xs.OrderBy(x => x.B).ThenBy(x => x.A).ToList()` 引擎挑 CS-27(`OrderBy` 換 `OrderByDescending`),不挑 CS-90。
- 原因:同為 API 級,錨點在左邊的既有列先挑。
- 影響:白話段拿「次要排序由小到大換成由大到小」當頭號例子,但寫在同一行的鏈上問不到這題;只有 `ThenBy` 單獨換行才問得到。
- 這跟 §既有列優先的六行方向相反(舊列贏新列),那一節沒涵蓋。
- S9 用 `_cse_cands` 只餵 CS-90 的命中,所以那支測試測不到「實際推送會不會挑到」。
- blocking: 否。不產生錯誤,只是涵蓋比白話段說的小。

---

**節的逐項結論**

已讀,無 finding 的節:〈用詞〉、〈範圍〉、〈不做〉、〈回退〉、〈依據來源〉、〈舊否決比對〉。

數字核對:
- 硬門表:一般設定 106+6=112、嚴格設定 102+10=112,卷證 `summary-g4` 的 106+8、102+12 扣掉兩個 CS8510 吻合。
- 搶行表:各列加總與百分比(7.2%、0.67%、13.8%、1.9%)重算吻合。
- 日期:2027-02-02(+56 天)、2027-01-05(+28 天)、2027-05-25(+168 天)全吻合。

測試結果:`-k cs_choice_b3` 在副本上 241 條全過。

r1 清單 6 項逐項表態:
- 項 1(調研報告 60 項、「18 組」)已解。報告在卷證,計劃現在寫「一批寫法組」,不再引用 18。
- 項 2(原型三筆數字)已解。`prototype-phase1.md` 有 `Contains` 的 CS1929 與 `++` 的逐形狀輸出。
- 項 3(`.Where` 查不到舊否決)現在計劃改成「調研列為要人裁、這份不做」,不再宣稱撞舊否決,可接受。
- 項 4(驗證筆記「105」)已解。FACT 現寫「硬門 114 個壞法,耗時樣本是其中 105 個」。
- 項 5(第二批 d3 漏 S5)已解。d4 補了。
- 項 6(REVISIT 日期差六天)已解。已對齊 2027-02-02。

r1-preflight 第④類 5 項(Kotlin C-17 描述、已知漏網形狀、`do`-`while` 讓開、預期值表 S1 第 3 列、第二批被取代條款清單)抽查三項:Kotlin C-17 含 `&&`/`||` 的描述、`do`-`while` 讓開都屬實;S1 第 3 列「表壞時讀表自檢先紅」我沒獨立重現,不另表態。

**圖譜節點(`Systems/csharp規則包`)**:不影響其「規則包與型錄對得上」的合約。節點只管規則與樣本的對應,本審查的缺口(上述 1 到 6)都在規則內容與測試強度,不破壞節點宣稱的行為。守檔宣稱的 about_code 列了新樣本,S5 測試有釘。

**實務隱患鏡頭,守衛面**:型錄列錯了、消費專案被白擋的風險,發現 1(編不過)與發現 2(等價)直接命中,其餘列沒找到會編不過或等價的常見形狀。併發、資源釋放:無,靜態資料。回滾:〈回退〉照字面可做,沒找到缺漏。

最嚴重 severity 是 major,blocking 共 3 條(發現 1、2、3)。
