---
type: project
status: todo
created: 2026-12-05
updated: 2026-12-08
tags:
  - type/project
  - status/todo
  - scope/guards-gates
lands_in:
  - Systems/csharp規則包
  - Systems/kotlin規則包
  - Systems/安全證據閘
  - Systems/linter精選目錄
related:
  - "[[Projects/CSharp後端平移總路線_計劃]]"
  - "[[Projects/CSharp規則包地基與回合結束檢查_計劃]]"
  - "[[Projects/Android資安與崩潰靜態檢查補齊_計劃]]"
  - "[[Projects/Android資安靜態檢查補齊第二批_計劃]]"
  - "[[Projects/CSharp誠實層_沒檢查要講_計劃]]"
  - "[[Projects/CSharp檢查閘真的擋_計劃]]"
  - "[[Projects/安全主張驗收閘_計劃]]"
  - "[[Projects/規則包覆核兩級接新增告警閘_計劃]]"
---
# CSharp資安靜態檢查_計劃(第 4 層之 2,修訂版五:地基已在主線,落進 2026-12-08 裁定 13 項)

「地基計劃」在這份裡一律指 [[Projects/CSharp規則包地基與回合結束檢查_計劃]](第 4 層之 1)。它已實作、代碼審過,2026-12-08 經 PR #281 合進主線(合併提交 3dd7780b0);本計劃的分支 `csharp-l4-seccheck` 從那個提交開出。範圍 2、4、7、8、9 要落的地方(C# 告警規則包、共用自檢的 `--alert-pack`、型錄〈告警型錄〉、技能文件〈回合結束檢查〉、地基測試)現在都在主線,2026-12-08 逐句對過主線的程式與文件(〈實測〉九)。

「證據目錄」在這份裡一律指 `governance/review-reports/CSharp資安靜態檢查/evidence/`。先前幾次實跑的場地都在暫存區(會被清掉),審查要對照的輸出已複製進證據目錄;下面寫 `l4sec/…`、`w27/…`、`w30/…`、`w9/…` 的相對路徑都從證據目錄起算。證據目錄不放腳本:產生與驗證用的腳本沒有複製,它們做的判斷寫在〈實測〉各節;第一批規則的成品存成一份補丁 `governance/review-reports/CSharp資安靜態檢查/evidence/l4sec/第一批規則包_對主線3dd7780b0.patch`(下稱「規則包補丁」,在工具鏈根跑 `git apply -p2 <補丁>` 套得上主線 3dd7780b0,〈實測〉九)。

## 摘要

- **機制 4 個,加三條地基代碼審放行時併過來的收尾:**
  1. 現成 Roslyn 分析器配方(SDK 內建資安規則全開,加 Sonar),經整專案命令接新增告警閘;這一版只寫文件(範圍 1)。它擋得住「不小心寫出壞寫法」,擋不住「同一批改動連檢查一起關掉」——後者拆成獨立計劃(〈不做〉)。
  2. **第一批 11 條**自寫 ast-grep 資安規則進地基的 C# 告警規則包,全部放停放級、不接閘(範圍 2)。規則檔、壞例好例、型錄列、技能文件的字都已在複本上做出來,共用自檢實跑通過(〈實測〉八)。
  3. 端點授權行為測試範本,四支檢查:空轉防呆、沒掛授權、匿名白名單、白名單過期(範圍 3)。
  4. 資安檢查總表 `security-checks.md`(範圍 4);資安證據閘這一版**只寫限制、不出登記範例**(範圍 5)。
  5. 地基代碼審第二輪放行時併進來的三條(範圍 7、8、9):共用自檢讀檔失敗不要噴 traceback(型錄檔、技能文件,加 2026-12-08 裁定併進來的規則檔)、回合結束範本的 `--format sarif` 要有測試釘、技能文件與型錄節首段補負向斷言與整句釘。
- **這一版照 2026-12-07 編排者裁定改了什麼**(裁定原文複本 `governance/review-reports/CSharp資安靜態檢查/evidence/編排者裁定_2026-12-08.md` 的〈資安靜態檢查〉節;編排者依使用者授權代裁,待使用者複核;逐條在〈已裁定〉):
  - 草稿的 20 條分成四類:第一批 11 條入包;SGC-16 不入包(分析器 ASP0001 已涵蓋);SGC-9、SGC-20、SGC-24 延後;沒有樣本的另外 5 條(SGC-19、21、22、23、25)放第二批,補完樣本再入。
  - 原範圍 6(改新增告警閘:專案檔類改動也跑、比兩版規則生效集)整個移出,拆成獨立計劃;〈假合格的影響面〉那一大節也移出,另存成獨立計劃的素材。
  - 原範圍 5(資安證據閘的 C# 登記範例)縮成只寫限制。
  - 升級線改成跟規則包同一條:判到 10 處以上、誤報一成以下(不另立 20 處)。
- **改稿交回後 2026-12-08 編排者再裁 13 項**(同一份裁定檔最後一節;編排者依使用者授權代裁,待使用者複核;逐項在〈已裁定〉第二張表):代號留空號不重編;第二批是 5 條;範圍 5 的夾具測試跟獨立計劃走;SGC-13 照原樣停放入包、升級前先收窄;SGC-8 與 CA5359 的關係寫「沒實跑」;回合結束白名單只收 `sarif` 不放進這份、留一條回頭條件;規則檔讀不了噴 traceback 一併修(範圍 7);負向斷言當黑名單;關簽章驗證照「沒檢查」寫;`security-checks.md` 與〈告警型錄〉並存、互相指路,要不要合併交設計審席判;`Systems/資安威脅類別表` 這版不替 C# 補列。
- **2026-12-08 在主線複本上重跑過的**(〈實測〉九):規則包補丁套上主線 3dd7780b0 的複本後共用自檢結束碼 0、印「15 條規則(接閘 1、覆核 0、停放 14)」;三級設定重掃全部樣本,命中的檔與行號跟〈實測〉八的表逐列相同;規則檔讀不了、規則檔不是 UTF-8 兩種情況各實跑一次,都是 traceback、結束碼 1。
- **2026-12-08 上一輪在複本上實跑過的**(細節在〈實測〉八,輸出檔在證據目錄的 `l4sec/`):
  - 複本規則包(地基 4 條加第一批 11 條)跑共用自檢:`告警規則包自檢通過:15 條規則(接閘 1、覆核 0、停放 14)`,結束碼 0。
  - 11 條規則各自的壞例用停放設定掃,合計命中 25 處;一般好例三級設定都 0 命中;5 支已知誤報樣本(`review-fp-` 開頭)各被自己那條停放規則命中。
  - 複本逐項改壞 14 種,共用自檢各自以 1 結束並點名(型錄少一列、少一項 `ignores`、規則搬進接閘或覆核、訊息缺分號或超長、缺壞例等)。
  - 把回合結束範本的 `--format sarif` 改成 `--format json` 實跑一次:同一處新增的空 catch,`sarif` 版擋下(結束碼 1),`json` 版變成「沒檢查到、自動放行」(結束碼 3)。
  - 型錄檔讀不了(權限 000)時共用自檢噴 traceback、結束碼 1(重現了範圍 7 要修的現況)。
- **沒實跑、只是推定的**:範圍 1、3、4、5 的文件與測試都還沒寫;本計劃的新測試一支都還沒寫進 `scripts/test_lumos.py`(複本上用小腳本重現了地基測試會查的幾件事,不等於那些測試跑過);所有 dotnet 實跑(〈實測〉一到五)這次沒重跑。

## 白話

登入與權限這一塊最怕三種錯:

- **把保險關掉**(不驗有效期、不驗憑證、關 HTTPS)。有現成工具會認,接上會擋的閘。但實跑發現兩件事:這個工具不認「關簽章驗證」;而且只要同一批改動順手把那條規則關掉,閘就什麼都不說。前者老實列進「沒檢查的」,後者另開一份計劃補。
- **忘了上鎖**(端點沒掛授權)。靜態規則只能猜,改成讓程式真的跑起來、列出所有端點逐一檢查。
- **鎖上了又開後門**(整個控制器有鎖,其中一支動作標成匿名)。加一張「允許匿名的端點白名單」:不在名單上的匿名端點一律紅。

自己寫的那批規則像「看起來可疑就舉手」的實習生:舉手的地方值得看一眼,但常常舉錯(授權其實掛在群組上、框架其實會自動補)。所以先全部停在場邊、不讓它擋人,量夠了再說。這一版先收 11 條有實際命中紀錄的。

另外發現資安證據閘有個洞:它分不出「掃過、沒找到問題」和「那條規則根本沒載入」。這個洞不只 C# 有,另開一份計劃修;這份只把限制寫明,而且不發登記範例,免得大家照著一份已知會假合格的範例做。

## 為什麼

- 總路線第 4 層列了「OAuth2/JWT 等資安靜態檢查」。
- 自寫規則與分析器互補,但自寫規則樣本外誤報高(工作九實測:沒有一條達升級條件)。
- 工作二十七原型實跑推翻了原草稿三處:範本缺匿名白名單、CA5404 不管簽章、資安證據閘對 Roslyn 報告有實跑得出來的假合格。
- 使用者 2026-11-08 規矩:每條納入的檢查都要有憑據、有來源。
- 地基代碼審第二輪放行時留了三條沒修的小洞,裁定併進這份一起收。

PRIOR-ART: 規則包的骨架、自檢與分級全部借地基計劃(它又借 Kotlin 規則包):三級目錄、一條規則一個檔、`review-fp-` 好例、規則層 `ignores`、共用 `kotlin-android/check.py` 的 `--alert-pack`,本計劃不另造;新規則預設先放停放級,升級線跟規則包同一條(判到 10 處以上、誤報一成以下,`Systems/csharp規則包` 的 RULE)。會擋的那道借現成分析器(SDK 內建 CA5xxx、Sonar),不自造;微軟內建分析器已經有的(ASP0001)不重寫成自寫規則。端點清點借 ASP.NET Core 自己的 `EndpointDataSource` 中繼資料。匿名白名單借「允許清單加過期檢查」的常見形狀。讀檔失敗的報法借共用自檢自己讀範本檔那一段(檔不在、不是 UTF-8 都回一行問題),不另造格式。負向斷言借地基測試「只在那一句出現的整句比對」的做法,多加一道「提到某個詞的子句必須同時帶某個詞」。

各機制的撤除條件:

RETIRE-IF:(機制 1,分析器配方)某條分析器規則連續兩季在所有接入專案零命中、而放行紀錄全是誤報 → 從配方的建議清單拿掉那條。

RETIRE-IF:(機制 2,自寫規則)某條自寫規則被分析器同一種檢查涵蓋(在小專案實跑確認分析器對同一個壞例會報)→ 撤掉自寫、型錄改指現成檢查;到 2027-06-05 重量後 11 條裡仍沒有任何一條達升級線 → 只留清單型那一條,其餘刪除。

RETIRE-IF:(機制 3,行為測試範本)ASP.NET Core 內建「未宣告授權的端點啟動時報錯」的官方開關、且涵蓋匿名白名單 → 範本改指官方做法。SEC03(白名單過期)連續兩季在接入專案零次翻紅 → 降成選用。

RETIRE-IF:(機制 4,資安證據閘的限制段)獨立計劃讓閘自己核對規則有沒有生效 → 刪掉限制段,改放登記範例。

RETIRE-IF:(範圍 7 的讀檔防護)共用自檢改成統一的讀檔入口、每種讀檔失敗都在那裡處理 → 這裡的個別處理刪掉。(範圍 8 的格式釘)回合結束檢查改成不靠 `--format` 取得報告(例如程式自己加這個參數)→ 拿掉這條釘。(範圍 9 的負向斷言)連續兩季這幾道斷言零次翻紅、而同期技能文件被改過五次以上 → 降成只留整句釘;誤擋(改寫合理的句子卻翻紅)多過真擋 → 同樣降級。

- **撤除清單(逐檔列;相依順序見〈回退〉):**
  - 機制 2:`configs/ast-grep/csharp/rules-unwired/` 底下 11 支 `cs-auth-*.yml`(檔名見附錄 B)、`samples/bad/cs-auth-*/` 與 `samples/good/cs-auth-*/` 各 11 個子目錄、`skills/csharp-idioms/checks-catalog.md`〈告警型錄〉的 11 列與節首段補的那一句、`skills/csharp-idioms/SKILL.md` 的〈資安自寫規則〉小節與〈回合結束檢查〉改口的那一句、地基測試裡跟著改的期望(見範圍 2「地基測試的期望」)、本計劃的規則包測試。地基的三份設定檔、`rules-review/.gitkeep`、四條地基規則都不是本計劃的,不動。
  - 機制 1、3、4:`skills/csharp-idioms/SKILL.md`〈檢查閘接法〉的〈資安分析器配方〉小節、`skills/csharp-idioms/security-checks.md`(新增) 整支、型錄〈告警型錄〉節首段指到總表的那一句、`skills/lumos-project-notes/commands/10-資安護欄.md` 的 C# 限制段、對應的文件測試。
  - 範圍 7、8、9:`configs/ast-grep/kotlin-android/check.py` 的 `_alert_read` 多接的那一種例外、`_load_rule_dirs` 與 `alert_load_rules` 多的選填參數 `errors` 和 `alert_pack_problems` 傳它的那一行、地基測試 `t_csharp_idioms_stop_recipe_allowed` 多的那一條斷言、兩支新測試(負向斷言、型錄節首段)。
  - 圖譜:本計劃加進 `Systems/csharp規則包` 的 `about_code` 項與摘要行(用 `lumos remove` 與 `lumos summary-line`;節點本身是第 2 層的,留著)、`Systems/kotlin規則包`、`Systems/安全證據閘`、`Systems/linter精選目錄` 各自加的行。改到 `scripts/test_lumos.py`,撤除也要 `anchor approve`。

## 實測

2026-12-05 到 12-07 的實跑(〈一〉到〈七〉)場地在暫存區的 `peer-reports/` 目錄,2026-12-08 的複本實跑(〈八〉)場地在暫存區的 `l4sec/` 目錄;兩處都會被清掉。審查要對照的輸出已複製進證據目錄(2026-12-08):`w27/out/` 整個目錄 28 支輸出檔、`w27/W27-report.md`、`w27/EndpointAuthConventionTests.cs.txt`(範本測試的原始碼)、`w30/W30-report.md`、`w30/W30b-report.md`、`w30/sarif_diff.out.txt`、`w30/rule_effective_diff.out.txt`、`w9/W9-L4-plan-drafts.md`、`w9/auth.yml.txt`(原型 20 條規則檔)、`l4sec/` 底下〈八〉的輸出。沒有複製的:小專案本身(secrepo、authtpl 的專案檔與建置產物)、四份真 SARIF 報告、所有腳本;下面提到它們時只是交代當時怎麼做,現在開不到。環境:dotnet 9.0.117、當時的主線工具唯讀複本 51b8c7b11(函式名 2026-12-07 在 b8434b27a 之上的工作樹重核過,見〈七〉;2026-12-08 在主線 3dd7780b0 再核一次,見〈九〉)。

**用詞:**

- 修訂版三 = 2026-12-07 裁定之前的那一版(20 條規則、含改新增告警閘的原範圍 6);修訂版四 = 上一位編寫員 2026-12-08 照裁定改完、在地基分支複本上做出第一批規則的那一版(〈八〉);修訂版五 = 這一版(地基合進主線後落進圖譜、落進改稿交回後的 13 項裁定)。
- 接閘設定、覆核設定、停放設定 = C# 告警規則包的三份 ast-grep 設定檔 `sgconfig.yml`(只載 `rules/`)、`sgconfig-review.yml`(只載 `rules-review/`)、`sgconfig-unwired.yml`(只載 `rules-unwired/`);「三級設定」指這三份。已知誤報樣本 = 好例目錄裡檔名以 `review-fp-` 開頭的檔。
- 工作 N = 編排者(派工並抽驗結果的主會談)第 N 次派工的原型實驗,產物在 `w<N>/`。工作九 = 原草稿的實測(`w9/W9-L4-plan-drafts.md`);工作二十七 = 這份的原型實跑,報告 `w27/W27-report.md`(下稱「報告」);工作三十 = 這次補跑,報告 `w30/W30-report.md`、`w30/W30b-report.md`。
- secrepo = 工作二十七建的分析器小 repo(暫存區,沒複製;10 條分支,`feat-no-new`、`feat-new-alarm`、`feat-nowarn` 等是情境分支);authtpl = 端點授權範本小專案(暫存區,只複製了測試原始碼 `w27/EndpointAuthConventionTests.cs.txt`)。
- 報告列的「要改 lumos 的七項」(報告〈要改 lumos 的地方〉那張表)與本稿處置:

| # | 報告說要改的 | 本稿處置 |
|---|---|---|
| 1 | 資安證據閘只比工具名與版本,宣告規則沒載入也合格 | 程式部分放〈不做〉第 2 條(獨立計劃);文件部分進範圍 5(這一版只寫限制,不出登記範例) |
| 2 | `sarif_invocation` 對 Roslyn 不是真訊號 | 併進同一份獨立計劃(〈不做〉第 3 條);這一版不寫登記範例,所以不寫碰巧可用的條件 |
| 3 | 版本取 `driver.version`、分析器套件版本不在判定裡 | 程式部分放〈不做〉第 3 條;文件部分進範圍 5(限制段寫明版本要抄全字串) |
| 4 | 只改 `.csproj` 時整道回 no-files | 拆成獨立計劃(〈不做〉第 1 條);現況寫進範圍 1 |
| 5 | 同一批改動關規則或拿掉分析器就不擋 | 拆成獨立計劃(〈不做〉第 1 條);現況寫進範圍 1 與〈實務隱患〉 |
| 6 | 首次開分析器又改到舊檔,存量算新增 | 範圍 1 寫明分提交;「一次性基準」放〈不做〉 |
| 7 | 技能文件沒提第 4–6 項 | 範圍 1(〈資安分析器配方〉小節) |

### 一、沿用原草稿(工作九,沒重跑)

- T1:20 條規則掃自造壞例,13 條命中共 15 處,好例 0(原型:20 條擠在一支檔、id 沒有 `cs-` 前綴;第一批 11 條拆檔後的重跑見〈八〉)。
- T2:順序規則在最上層語句的誤報已修(規則原文見附錄 A)。
- T3:ast-grep SARIF 沒有 `invocations`。
- 樣本外語料 1973 支 `.cs`:沒有一條自寫規則達升級條件(原草稿那張表不變)。
- 官方文件:`WebApplication` 會自動補 `UseRouting`、`UseAuthentication`、`UseAuthorization`(原草稿開過原頁)。

### 二、端點授權範本(工作二十七 (a),九種變體)

指令:`dotnet test AuthTpl.sln -p:UseSharedCompilation=false [-p:Violation=<名>] --nologo -v q --logger "console;verbosity=normal"`。

| 變體 | 造了什麼 | 結束碼 | 紅的 | 輸出檔 |
|---|---|---|---|---|
| clean | 最小 API、控制器、群組、兩個白名單端點 | 0 | 無(3 過) | `w27/out/a-clean.txt` |
| V1 | 最小 API 沒掛授權 | 1 | SEC01,點名 `GET /naked` | `a-V1.txt` |
| V2 | 控制器沒掛 `[Authorize]` | 1 | SEC01,點名 `GET /api/reports/daily` | `a-V2.txt` |
| V3 | 端點漏在授權群組外 | 1 | SEC01,點名 `DELETE /orders/{id:int}` | `a-V3.txt` |
| V4A | 有鎖的控制器裡,動作加 `[AllowAnonymous]` | 1 | SEC02,點名 `GET /api/admin/orders/{id:int}`;**SEC01 是綠的** | `a-V4A.txt` |
| V4B | 授權群組裡的端點 `.AllowAnonymous()` | 1 | SEC02,點名 `GET /orders/export`;**SEC01 是綠的** | `a-V4B.txt` |
| NOEP | 端點對應全拿掉 | 1 | 三支全紅,訊息 `SEC00 一個路由端點都沒列到…` | `a-NOEP.txt` |
| FALLBACK | 設後備政策、無違規 | 0 | 無 | `a-FALLBACK.txt` |
| V1+FALLBACK | 後備政策加裸端點 | 0 | 無(後備政策會擋) | `a-V1+FALLBACK.txt` |

- 群組底下的端點在所有變體都沒被誤點名。
- **沒跑到的**:SEC03 單獨翻紅(白名單多寫一項對不到的)、後備政策加匿名違規(V4 加 FALLBACK)。
- 編排者親手重跑了 clean、V1、V4B,一致。

### 三、分析器那條路的新增告警閘(工作二十七 (b),七種情境)

| 輸出檔(`w27/out/`) | 情境 | 結束碼 | 狀態 |
|---|---|---|---|
| `b02-lint-new-existing.txt` | 改到有既有 S4830 的舊檔 | 0 | clean |
| `b03-lint-new-added.txt`、`b05-…-json.txt` | 新增 `ValidateLifetime = false` | 1 | blocked,點名 `Program.cs:12 [CA5404]` |
| `b06-lint-new-pragma.txt` | 用 `#pragma warning disable CA5404` 關掉 | 0 | clean,另印提醒 |
| `b07-lint-new-nowarn.txt` | 同一批改動在專案檔加 `<NoWarn>CA5404</NoWarn>` | 0 | clean,**沒有任何提醒** |
| `b08-lint-new-drop-analyzer.txt` | 同一批改動拿掉 `AnalysisModeSecurity` 與 Sonar | 0 | clean,**沒有任何提醒** |
| `b09-lint-new-enable-only.txt` | 首次開分析器,只改 `.csproj` | 0 | no-files(整道沒跑) |
| `b10-lint-new-enable-touch.txt` | 首次開分析器,同時改到有存量告警的舊檔 | 1 | blocked(存量 S4830 被算成新增) |

b03 那次同時加了四行,只有一行被抓:

| 寫法 | 告警 |
|---|---|
| `ValidateLifetime = false` | CA5404 |
| `RequireSignedTokens = false` | 沒有(Sonar 也沒報) |
| `ValidateIssuerSigningKey = false` | 沒有 |
| `o.RequireHttpsMetadata = false` | 沒有 |

官方文件(工作二十七開過原頁):CA5404 只管 `RequireExpirationTime`、`ValidateAudience`、`ValidateIssuer`、`ValidateLifetime` 四個屬性。

### 四、資安證據閘對 Roslyn 報告(工作二十七 (b),九種登記)

輸出在 `w27/out/b13-secev-scenarios.txt`;整路指令在 `b15-security-evidence-A/B/C.txt`、`b16-code-loop-check-A/B.txt`。

| # | 登記的 name / version | 正式報告 | 宣告規則 | 判定 |
|---|---|---|---|---|
| 1 | `SonarAnalyzer.CSharp` / `10.38.0.16364` | 基準版 | CA5404 | invalid:tool_version_mismatch |
| 2 | 編譯器名 / `4.12.0-3.25609.5`(原草稿寫法) | 基準版 | CA5404 | invalid:tool_version_mismatch |
| 3 | 編譯器名 / `4.12.0` | 基準版 | CA5404 | invalid:tool_version_mismatch |
| 4 | 編譯器名 / `4.12.0-3.25609.5 (14d5ddef)` | 基準版 | CA5404 | qualified |
| 5 | 同 4,沒寫 `coverage_proof` | 基準版 | CA5404 | invalid:coverage_unproven |
| 6 | 同 4 | 有 CA5404 命中的那版 | CA5404 | failed:finding_unresolved |
| 7 | 同 4 | 基準版 | CA5404、S4830 | failed:finding_unresolved(既有的 S4830) |
| 8 | 同 4 | **沒裝 Sonar 的專案** | CA5404、S4830 | **qualified(假合格)** |
| 9 | 同 4 | 完全沒開分析器設定的專案 | CA5404、S4830 | invalid:coverage_unproven |

整路:repo A(情境 4)`security evidence` 與 `code-loop check` 都回 0;repo B(登記套件名)都回 1;repo C(情境 8)`security evidence` 回 0、整體 sound(`code-loop check` 沒跑)。編排者重跑情境 C 一致。

### 五、這次補跑(工作三十)

**NoWarn 在報告裡長什麼樣。** 把 secrepo 的 `feat-nowarn` 分支另外複製一份建置(複本已刪),報告當時留在暫存區(沒複製),跟工作二十七的三份比(比對輸出 `w30/sarif_diff.out.txt`):

| 報告 | `driver.rules` 條數 | 列有 CA5404 | CA5404 的 `defaultConfiguration` | 嚴重度覆寫裡有 CA5404 | 覆寫條數 | `invocations` |
|---|---|---|---|---|---|---|
| 全開加 Sonar(有 CA5404 命中) | 831 | 有 | `enabled: false` | 有,`warning` | 94 | 有 |
| 同上加 `NoWarn CA5404` | 831 | 有 | `enabled: false` | **沒有** | 93 | 有 |
| 只開內建 | 362 | 有 | `enabled: false` | 有,`warning` | 94 | 有 |
| 兩個都沒開 | 362 | **有** | `enabled: false` | 沒有 | 0 | 整個鍵不存在 |

- **規則列在 `driver.rules` 不等於有啟用。** CA5404 預設關,靠 `AnalysisModeSecurity=All` 產生的嚴重度覆寫才開。完全沒開分析器的專案,報告照樣列著它。
- NoWarn 的效果是把那條覆寫拿掉,規則還在清單裡。
- 沒測:預設就啟用的規則(例如 Sonar 的 S4830)被 NoWarn 時報告長什麼樣。

**規則生效集試算。** 一條規則的生效級別:有覆寫看覆寫,沒覆寫看 `defaultConfiguration`(`enabled: false` 算關)。「變弱」=改動前是 warning 或 error、現在不是。輸出 `w30/rule_effective_diff.out.txt`(腳本沒複製):

| 改動前 → 現在 | 變弱條數 | 其中整條不見 | 含 CA5404 | 含 S4830 |
|---|---|---|---|---|
| 基準 → 新增告警版(沒動設定) | 0 | 0 | — | — |
| 基準 → 加 NoWarn | 1 | 0 | 是 | 否 |
| 基準 → 拿掉 Sonar | 324 | 324 | 否 | 是 |
| 基準 → 兩個都拿掉 | 418 | 324 | 是 | 是 |
| 兩個都沒開 → 基準(首次開分析器) | 0 | 0 | — | — |

這是讀報告的紙上試算,不是改過的 lumos 跑出來的;它是給獨立計劃(〈不做〉第 1 條)用的,這份只用到「規則列著不等於啟用」那個觀察(範圍 5)。

**非 C# 的假合格重現**:已移到獨立計劃素材 `governance/review-reports/CSharp資安靜態檢查/evidence/l4sec/假合格影響面_獨立計劃素材.md` 第二節。

### 六、讀碼核對(當時:主線複本 51b8c7b11 的 `scripts/lumos`;2026-12-07 重核結果見〈七〉)

| 報告講的 | 核對結果 |
|---|---|
| `_secev_judge_sarif`、`_secev_sarif_calibration` 只比 driver 名與版本 | **確認**。校準只做三件事:讀得到、`drivers` 集合相等、每條宣告規則在校準檔有命中。整支判定沒有任何一行讀 `driver.rules`(全檔搜尋 `ruleConfigurationOverrides` 與讀 driver 規則清單的寫法,零筆)。 |
| `_secev_cov_sarif` 對 Roslyn 不是真訊號 | **確認**:要求至少一筆 `invocations`、每筆 `executionSuccessful is True`、每筆的 `toolExecutionNotifications` 裡沒有 error 級(它不看 `toolConfigurationNotifications`;那一種由 `_secev_sarif_run` 另外擋)。沒有 `invocations` 就回否。「值寫死」是 Roslyn 那邊的事,報告自己說沒逐行讀原始碼,我也沒讀。 |
| `_secev_sarif_run` 版本取 `driver.version` | **確認**:取 `version`,沒有才退 `semanticVersion`。所以 Roslyn 一定比全字串。 |
| `_lint_new_project_targets` 只改 `.csproj` 時不觸發 | **確認**:只照宣告的副檔名(`cs`)看要掃的檔、刪掉的檔、沒掃的檔、改名前的舊路徑。`.csproj` 會被當成依賴宣告檔(`_DEP_MANIFEST_SUFFIXES`),所以先通過第一道早退;它不是 `cs`,配不到,落到第二道「這次改動的副檔名沒有對應的檢查工具宣告」,跟 b09 的原文一致。只改 `Directory.Build.props`、`.editorconfig` 時落在更早的第一道「這次改動沒有要掃的程式碼檔或依賴宣告檔」(讀碼,沒實跑)。 |
| `_lint_project_settle` 一帶比對兩版告警 | **函式存在,但位置對不上**。它只做涵蓋核對與分桶。真正比兩版的是 `_lint_new_project_merge` 呼叫的 `_lint_new_diff_claims`。而且報告的規則清單更早就被丟了:`_lint_project_run_one` 讀完每份 SARIF 只留 `_lint_sarif_claims` 抽出的告警。要比規則,得從 `_lint_project_run_one` 開始留。 |
| `_lint_project_keep` 讓存量被算新增 | **函式存在,成因不在它**。它只是過濾器。存量被算新增是因為改動前那版沒開分析器、報告裡沒有那條告警,比對時自然算新增。 |
| `lumos dotnet-sarif` 的注入檔會設 `ErrorLog` 並寫 `.covered` | **確認**(`_DOTNET_SARIF_TARGETS`)。原草稿「拿不準:這兩樣還在 csharp-l2 沒進主線」已解:主線複本裡有。 |
| 處置核可的位置雜湊用到本機絕對路徑 | **確認一半**:`_secev_sarif_hit` 用 `_secev_norm_uri` 規範化後的路徑算雜湊,那支只去掉 `file://` 前綴、反斜線換斜線、去掉開頭 `./`,不轉成專案相對路徑。「換機器重收會對不上」沒實跑。 |

另外讀到一件報告沒提的事:新增告警閘的**檔案命令**那條路(eslint、ruff、detekt 這類),`_LINT_CONFIG_GLOBS` 上方註解寫明「設定檔一律取現在版」,兩次掃描用同一份設定。同一批改動在設定檔關掉規則時,兩邊都不報,新寫的壞寫法一樣不擋。這是讀碼推的,沒實跑;它不在這份計劃範圍,記在獨立計劃素材 `governance/review-reports/CSharp資安靜態檢查/evidence/l4sec/假合格影響面_獨立計劃素材.md` 第四節。

### 七、2026-12-07 對齊地基時的查證(當時地基還在分支 `csharp-l4-rulepack` 的工作樹上,基底主線 b8434b27a;只讀)

這張表是 12-07 當時的狀況(歷史紀錄);地基之後已提交並合進主線、規則層 `ignores` 從四項改成八項檔名樣式,現況以〈九〉為準。

| 查什麼 | 結果 |
|---|---|
| 〈六〉表裡的函式與常數還在不在 | 都在 `scripts/lumos`,各一個定義:`_secev_judge_sarif`、`_secev_sarif_calibration`、`_secev_cov_sarif`、`_secev_sarif_run`、`_secev_sarif_hit`、`_secev_norm_uri`、`_SECEV_COVERAGE_READERS`、`_lint_new_tools`、`_lint_new_project_targets`、`_DEP_MANIFEST_SUFFIXES`、`_lint_project_run_one`、`_lint_project_keep`、`_lint_project_settle`、`_lint_project_settle_ran`、`_lint_new_project_merge`、`_lint_new_diff_claims`、`_lint_new_key`、`_lint_sarif_claims`、`_LINT_CONFIG_GLOBS`、`_isolated_worktree`、`_DOTNET_SARIF_TARGETS`、`cmd_dotnet_sarif`、`_dotnet_build_synth` |
| 只改 `.csproj` 仍不觸發整專案命令 | 仍成立:`_lint_new_project_targets` 現在的觸發是「要掃的檔、刪掉的檔、改到但不掃的檔、改名前的舊路徑裡有那個副檔名」,仍只照宣告的副檔名(`cs`)認;兩句早退理由的字樣「這次改動沒有要掃的程式碼檔或依賴宣告檔」「這次改動的副檔名沒有對應的檢查工具宣告」都還在 `_lint_new_tools` |
| 判定仍不讀規則清單 | 仍成立:全檔搜 `ruleConfigurationOverrides` 零筆;`_secev_sarif_calibration` 仍只比 `drivers` 集合與「每條宣告規則有命中」 |
| 版本取值 | 仍成立:`_secev_sarif_run` 取 `drv.get("version") or drv.get("semanticVersion")` |
| 報告檔名形狀 | 仍成立:`_DOTNET_SARIF_TARGETS` 寫 `$(_LumosName)__$(TargetFramework)__StableStringHash(專案檔完整路徑)`,同名 `.covered` |
| 弱比對的指紋 | 仍成立:`_lint_new_key` 取不到片段時退到「規則+檔+`~msg~`訊息」 |
| 設定檔取現在版 | 仍成立:`_LINT_CONFIG_GLOBS` 上方註解「設定檔一律取現在版」 |
| `Projects/CSharp檢查閘真的擋_計劃`〈不做〉與回頭條件 | 仍成立:〈不做〉那條原文還在;講專案檔類不跑建置的 `REVISIT:2027-01-15` 還在 |
| `10-資安護欄.md` 有沒有 C# 範例 | 沒有:全檔只有一列「各種掃描|`sarif`|…另附覆蓋證明」 |
| 地基規則包現況 | 12-07 當時還沒提交、`ignores` 是四項;**2026-12-08 已提交(頭提交 1d31f3f7b)**:三份設定檔、`rules/cs-empty-catch.yml`、`rules-review/.gitkeep`、`rules-unwired/` 三條、四條規則的壞例好例子目錄,沒有 `check.py`;八項 `ignores` 與共用自檢輸出見〈八〉;型錄〈告警型錄〉四列 SGC-1、2、3、5,寫明 SGC-4 保留給第 5 層 |
| 本計劃綁的測試名 | 2026-12-08 重查 `scripts/test_lumos.py`(當時在地基工作樹,〈九〉在主線再查一次,結果相同):本計劃要新寫的測試名(〈驗收條款〉裡 `t_csharp_rulepack_security_*`、`t_csharp_skill_security_*`、`t_csharp_security_catalog_*`、`t_secev_csharp_doc_states_limits`、`t_csharp_rulepack_alert_read_oserror`、`t_csharp_idioms_skill_no_contradiction`、`t_csharp_alert_catalog_intro_pinned`)都還沒有;`t_csharp_rulepack_samples`、`t_csharp_idioms_stop_recipe_allowed` 是地基已有的,本計劃改它們的期望 |
| 原型 20 條規則檔 | `governance/review-reports/CSharp資安靜態檢查/evidence/w9/auth.yml.txt` 還在,20 條、id 都是 `auth-` 開頭、訊息都是 `SEC <id> 資安寫法告警`、沒有 `ignores`、嚴重度全是 warning |

沒重做的:`lumos decisions`、`lumos rejections`、`lumos contracts` 這次沒重敲(〈舊否決比對〉是 2026-12-06 在 c555d354e 查的);所有 dotnet 實跑(一到五)都沒重跑。

### 八、2026-12-08 第一批規則實作與共用自檢實跑(上一輪;複本,不動任何 git 工作樹)

這一節是地基合進主線之前、在地基分支的複本上做的;同一批成品套到主線複本的重跑在〈九〉。場地當時在暫存區(成品現在是規則包補丁),是地基工作樹(分支 `csharp-l4-rulepack`,頭提交 1d31f3f7b)的 `configs/ast-grep/csharp/`、`configs/ast-grep/kotlin-android/check.py`、`skills/csharp-idioms/SKILL.md`、`skills/csharp-idioms/checks-catalog.md` 的複本,保持相對路徑。工具:本機 ast-grep 0.51.2、python3.14。地基工作樹全程只讀,這次沒有在裡面寫任何檔、沒有跑任何 git 寫入。

**工作期間地基分支動過一次(不是這次工作造成的):** 開工複製時頭提交是 1d31f3f7b;收工前再看,分支已被別的會談重定基底到新的主線(頭提交 2dc4a7d6e,底下多了主線的 PR #279),工作樹另有兩筆治理帳的未提交改動(`docs/.governance-log.jsonl`、`governance/anchor-baseline.json`)。重定前後逐檔比過:共用 `check.py`、三份設定檔、四條地基規則、地基樣本、型錄都逐位元組相同;`scripts/test_lumos.py` 裡 C# 規則包那幾支測試沒有差異;`scripts/lumos` 的差異裡搜 `_lint_wt`、`lint_new`、`LINT_SARIF_OUT` 零筆;技能文件多了主線帶進來的兩行(講測試專案與環境變數,跟本計劃無關)。複本的技能文件已換成重定後那一版、重套本計劃的改動,下面的自檢、命中表、改壞、原型都是換完之後重跑的結果(數字跟換之前相同)。

**地基現況(讀複製來源,取代〈七〉裡 12-07 的舊描述):** 規則包已提交;規則層 `ignores` 是**八項檔名樣式**(`**/*.g.cs`、`**/*.g.i.cs`、`**/*.generated.cs`、`**/*.designer.cs`、`**/*.Designer.cs`、`**/TemporaryGeneratedFile_*`、`**/*.AssemblyInfo.cs`、`**/*.AssemblyAttributes.cs`),不用目錄名(`**/obj/**`、`**/bin/**` 會被絕對路徑的祖先目錄命中、整條規則靜默失效);共用自檢對地基自己的包印「告警規則包自檢通過:4 條規則(接閘 1、覆核 0、停放 3)」(複本加規則前先跑過一次,一致)。

**做了什麼:**

- 把原型 `auth.yml` 裡有壞例實測命中的 13 條扣掉裁定不入包的 SGC-16、延後的 SGC-9,剩 11 條,各拆成一支 `rules-unwired/cs-auth-*.yml`:id 加 `cs-` 前綴、訊息改成 `[SGC-n]…;改用(改成)…`、加八項 `ignores`、檔頭註解寫已知漏與誤報。**規則本體(`rule:` 那一段)用 YAML 解析後跟原型相同(只有排版不同;2026-12-08 逐條解析比對,11 條都相同),沒有調整形狀。**
- 每條各寫壞例(共 12 支檔)與好例(共 17 支檔,其中 5 支是 `review-fp-` 開頭的已知誤報樣本)。
- 型錄〈告警型錄〉加 11 列、節首段補一句保留代號;技能文件加〈資安自寫規則〉小節(11 條各一個「`規則 id`(型錄代號 SGC-n)」標註)、〈回合結束檢查〉「停放級有三條」那句改口成「通用的有三條(另有 11 條資安規則…)」。
- 產生與驗證用的腳本當時留在暫存區、沒有進證據目錄(證據目錄不放腳本):寫規則與樣本的、補型錄與技能文件的(它做的三處改動現在就是規則包補丁裡 `checks-catalog.md` 與 `SKILL.md` 的那幾段差異)、逐條命中表的、逐項改壞的、重現地基測試會查的幾件事的、負向斷言原型的。它們的輸出在證據目錄 `l4sec/`:`hits-final.txt`、`mutate-run.txt`、`emu-run.txt`、`neg-run.txt`、`selfcheck-final.json`。

**共用自檢(在複本根底下,跑法照地基):**

```
python3.14 configs/ast-grep/kotlin-android/check.py --alert-pack --rules configs/ast-grep/csharp --id-prefix cs- --code-prefix SGC- --catalog skills/csharp-idioms/checks-catalog.md --catalog-section 告警型錄 --skill skills/csharp-idioms/SKILL.md --fp-must-hit --require-ignores
```

- 只加規則檔與樣本、還沒補型錄與技能文件時:結束碼 1,「問題 22 個」——11 筆「型錄〈告警型錄〉沒有 SGC-n 這一列」、11 筆「技能文件沒有…這個標註」;訊息格式、`ignores`、壞例命中、好例不命中、`review-fp-` 規矩一筆都沒報。
- 補完之後:結束碼 0,輸出一行 `告警規則包自檢通過:15 條規則(接閘 1、覆核 0、停放 14)`;帶 `--json` 是 `{"rules": 15, "levels": {"rules": 1, "rules-review": 0, "rules-unwired": 14}, "compared": {"catalog": true, "skill": true}, "problems": []}`(存在 `l4sec/selfcheck-final.json`)。

**逐條命中(本機 ast-grep 直接掃,輸出 `l4sec/hits-final.txt`):**

| 代號 | 規則 id | 壞例被自己這條命中(停放設定) | 一般好例被任何規則命中 | 已知誤報樣本(`review-fp-`)被停放級命中 | 接閘、覆核設定掃這條的壞例好例 |
|---|---|---|---|---|---|
| SGC-6 | `cs-auth-read-token-no-validation` | 2 處:`ReadTokenNoValidation.cs` 第 10、15 行 | 0 | (沒有這種樣本) | 0 |
| SGC-7 | `cs-auth-config-flag-false` | 3 處:`ConfigFlagFalse.cs` 第 11、12、17 行 | 0 | (沒有) | 0 |
| SGC-8 | `cs-auth-cert-validation-disabled` | 2 處:`CertValidationDisabled.cs` 第 9、15 行 | 0 | (沒有) | 0 |
| SGC-10 | `cs-auth-cors-any-origin-with-credentials` | 2 處:`CorsAnyOriginWithCredentials.cs` 第 9、14 行 | 0 | (沒有) | 0 |
| SGC-11 | `cs-auth-addauthorization-without-fallbackpolicy` | 2 處:`AddAuthorizationNoFallback.cs` 第 9、14 行 | 0 | `review-fp-BuilderSetFallback.cs` 第 13、18 行 | 0 |
| SGC-12 | `cs-auth-http-endpoint-literal` | 3 處:`HttpEndpointLiteral.cs` 第 10、11、16 行 | 0 | (沒有) | 0 |
| SGC-13 | `cs-auth-tvp-literal-signing-key` | 1 處:`LiteralSigningKey.cs` 第 12 行 | 0 | `review-fp-ConfigKeyName.cs` 第 14 行 | 0 |
| SGC-14 | `cs-auth-signature-validator-returns-token` | 2 處:`SignatureValidatorReturnsToken.cs` 第 13、19 行 | 0 | (沒有) | 0 |
| SGC-15 | `cs-auth-minimal-endpoint-without-authorization` | 3 處:`Program.cs` 第 3、4、13 行 | 0 | `review-fp-GroupAuthorized.cs` 第 8、9 行 | 0 |
| SGC-17 | `cs-auth-useauthorization-without-prior-useauthentication` | 2 處:`Program.cs` 第 4 行、`Startup.cs` 第 10 行 | 0 | `review-fp-MinimalHostAutoAdds.cs` 第 8 行 | 0 |
| SGC-18 | `cs-auth-open-redirect-nonliteral` | 3 處:`OpenRedirect.cs` 第 10、15、18 行 | 0 | `review-fp-CheckedWithIsLocalUrl.cs` 第 17、22 行 | 0 |

合計:壞例自己那條規則命中 25 處(11 條);壞例沒有被別條停放規則順帶命中;每支已知誤報樣本都只被它所屬的那條規則命中。訊息字數(共用自檢讀到的整句,Python `len`)41 到 87 字,逐條在附錄 B2。

**這次寫樣本時發現、原草稿沒寫的三種誤報形狀(都留成 `review-fp-` 樣本當證據):**

- SGC-13:`new SymmetricSecurityKey(Encoding.UTF8.GetBytes(config["Jwt:SigningKey"]))` 會中——規則只看引數裡有沒有字面字串,分不出那是金鑰還是設定鍵名。這是從設定讀金鑰最常見的寫法。
- SGC-11:`services.AddAuthorizationBuilder().SetFallbackPolicy(policy)` 會中——規則只比 `AddAuthorizationBuilder()` 那一節呼叫自己的文字。
- SGC-18:先用 `Url.IsLocalUrl` 檢查過再 `Redirect(returnUrl)` 會中——而這正是規則訊息自己建議的改法之一。

**逐項改壞(每種都在自己的暫存複本上改、跑完刪掉;輸出 `l4sec/mutate-run.txt`):** 14 種都以結束碼 1 結束並點名,對照組(不改)結束碼 0。

| # | 改了什麼 | 共用自檢報什麼 |
|---|---|---|
| M1 | 型錄拿掉 SGC-7 那一列 | `cs-auth-config-flag-false: 型錄〈告警型錄〉沒有 SGC-7 這一列` |
| M2 | 一條資安規則少一項 `ignores` | `cs-auth-config-flag-false: 規則層 ignores 缺:**/*.g.i.cs` |
| M3 | `cs-auth-config-flag-false.yml` 搬進 `rules/` | `…型錄 SGC-7 那一列的級別寫「停放」,規則檔在 rules/(應為「接閘」)` |
| M4 | 清單型(info)搬進 `rules/` | 5 個問題:`rules/ 只收 error/warning 級…`、已知誤報樣本被接閘設定命中 2 筆、它不再被停放級命中、型錄級別不符 |
| M5 | 清單型搬進 `rules-review/` | 4 個問題:已知誤報樣本被覆核設定命中 2 筆、它不再被停放級命中、型錄級別不符 |
| M6 | 訊息拿掉半形分號 | `…message 要有分號,並寫「改用」或「改成」` |
| M7 | 訊息加長到 140 字 | `…message 140 字,超過 120` |
| M8 | 訊息代號改成 SGC-4 | 4 個問題:型錄那一列的規則代號對不上、型錄沒有 SGC-4 這一列、技能文件代號對不上、技能文件多寫了 SGC-6 |
| M9 | 拿掉一條規則的壞例目錄 | `cs-auth-open-redirect-nonliteral: 缺壞例樣本 …` |
| M10 | 已知誤報樣本改名成一般好例 | 2 個問題:`好例 GroupAuthorized.cs 第 8 行、第 9 行被 … 命中(sgconfig-unwired.yml)` |
| M11 | 技能文件拿掉一條規則的標註 | `cs-auth-cors-any-origin-with-credentials: 技能文件沒有「…」這個標註…` |
| M12 | 技能文件零散多寫一個 `SGC-16` | `<skill>: 寫了 SGC-16,但沒有一條規則被標成…` |
| M13 | 順序規則的兩支壞例補上 `UseAuthentication()` | `…壞例沒命中(用它那一級的設定掃,這條規則一筆都沒有)` |
| M14 | 型錄 SGC-8 那一列級別寫成接閘 | `…級別寫「接閘」,規則檔在 rules-unwired/(應為「停放」)` |

M3 推翻了原草稿的一句推定(「規則搬進 `rules/` 共用自檢不會報,只有分級釘擋得住」):地基代碼審後共用自檢多比了型錄的級別欄,所以它也會報。M4、M5 實證了「清單型規則放覆核級或接閘級,帶已知誤報樣本就過不了自檢」。

**地基測試會查、加了 11 條後仍成立的幾件事(用小腳本在複本上重現判斷,不是跑那些測試;輸出 `l4sec/emu-run.txt`):** 15 條規則的標註在技能文件各恰好出現一次;`skill_problems` 回空清單;`t_csharp_idioms_stop_recipe_allowed` 釘的 15 句片語都還在〈回合結束檢查〉小節、整份各恰好一次;小節裡「N 支」只有 50。

**回合結束範本把 `--format sarif` 改成 `--format json` 的實際後果(範圍 8 的「先驗後果」):**

- 做法:另建一個工具鏈複本(地基工作樹的 `scripts/lumos` 複製一份,加上面那個規則包;為了讓它把自己當工具鏈根,旁邊放一個空的 `skills/lumos-project-notes/` 目錄),再建兩個臨時 git 專案,各提交一份 `.lumos/lint.json`(命令照技能文件範本,只差 `--config` 用絕對路徑指到複本、`--format` 一個寫 `sarif` 一個寫 `json`)與一支乾淨的 `.cs`,然後在工作樹裡加一處空 `catch { }`,跑 `lumos lint-new --worktree --json`(`HOME` 指到空的臨時目錄)。輸出在證據目錄 `l4sec/exp/`:`out-sarif.stdout.txt`、`out-sarif.stderr.txt`、`out-json.stdout.txt`、`out-json.stderr.txt`、`direct-json.err.txt`。
- `sarif`:結束碼 1,`"status": "blocked"`,點名 `src/App/Svc.cs:5 [cs-empty-catch]`。
- `json`:結束碼 3,`"status": "env-unavailable"`、`"reason": "有命令跑不動(已自動放行並記帳)"`,人讀訊息是「沒檢查到:1 條命令跑不出可解析的結果(工具沒裝/逾時/拉不到規則)」。同一處空 catch 沒有被擋。
- 原因:白名單 `_lint_wt_allow` 對 `--format` 的值只擋特殊字元,`json` 過得去;但 ast-grep 0.51.2 的 `--format` 只收 `github`、`sarif`,直接跑是結束碼 2、標準輸出 0 位元組、錯誤訊息 `invalid value 'json' for '--format <FORMAT>'`。
- 結論:範本的 `--format sarif` 一旦被改掉,照範本接的專案**每一回合都變成「沒檢查到、自動放行」**,不會報錯、也不會擋;而地基測試現在不釘這個值。
- 沒驗到的:走的是 `lumos lint-new --worktree` 這個指令,不是真的由收工鉤子觸發;範本裡的 `$HOME/harness/lumos-toolchain` 換成了絕對路徑;工具是工作樹 1d31f3f7b 那一版的複本(重定基底後沒有重跑這個實驗;重定帶進來的差異不碰回合結束那幾支函式,見上),不是安裝版。實驗用的兩個臨時專案與工具複本跑完已刪,只留輸出檔。

**型錄檔讀不了時(範圍 7 要修的現況):** 複本另抄一份,把 `checks-catalog.md` 權限改成 000 再跑共用自檢:結束碼 1,標準錯誤是一整段 Python traceback,最後一行 `PermissionError: [Errno 13] Permission denied: 'skills/csharp-idioms/checks-catalog.md'`;沒有「<catalog>: …」那一行、也沒有「問題 N 個」(輸出 `l4sec/exp/perm.out.txt`)。

**負向斷言原型(範圍 9;輸出 `l4sec/neg-run.txt`):** 三道判斷(N1:提到 `sgconfig-review.yml`、`sgconfig-unwired.yml` 的子句要帶否定詞,json 圍欄不准出現這兩個檔名;N2:提到 `` `obj/` ``、`` `bin/` `` 的子句要提到 `.gitignore`,兩份文件不准出現 `**/obj/**`、`**/bin/**`;N3:型錄節首段五句各恰好一次)對地基原文與複本都是 0 個問題。五種改壞(代號照輸出檔):甲、句後另起一個子句說「可以把停放級也寫進去」→ N1 紅;乙、**在同一個子句裡接「除非想多看幾條」→ 三道都沒紅(已知漏)**;丙、補一句「規則也會略過 `obj/`」→ N2 紅;丁、型錄節首段拿掉「不用資料夾名」→ N3 紅;戊、多貼一個接停放級的 json 範本 → N1 紅。

### 九、2026-12-08 地基合進主線後的重核(主線 3dd7780b0;只在暫存區的複本上跑,工作樹的程式一行沒動)

輸出存在證據目錄 `l4sec2/主線複本重跑_2026-12-08.txt`。工具:本機 ast-grep 0.51.2、python3.14。

**規則包補丁對主線。** 把主線的 `configs/ast-grep/csharp/`、共用自檢、`skills/csharp-idioms/SKILL.md`、`skills/csharp-idioms/checks-catalog.md` 複製到暫存區,跟〈八〉的複本逐檔比:三份設定檔、四條地基規則、地基樣本、共用自檢都逐位元組相同;多出來的是 11 支規則檔與 22 個樣本子目錄;型錄與技能文件只差〈八〉寫的那三處。所以〈八〉在地基分支複本上的結果對主線仍然適用。

**〈八〉的複本有一處寫壞,補丁裡已改掉。** 型錄節首段補的那一句(「SGC-6 起是資安規則…這幾個代號保留、不拿去編別的規則。」)在〈八〉的複本裡出現了兩次(補文件的腳本跑了兩次),共用自檢與〈八〉的負向斷言原型都沒報(它們不查這一句的次數)。規則包補丁裡只留一次;範圍 9 的整句釘因此多釘這一句(S22)。〈八〉的自檢、命中表、改壞輸出是在重複那一句還在的複本上跑的;去掉重複後的自檢與命中是下面重跑的結果。

**重跑(主線複本套補丁之後):**

- 共用自檢(指令同〈八〉):套補丁前「告警規則包自檢通過:4 條規則(接閘 1、覆核 0、停放 3)」、結束碼 0;套補丁後「告警規則包自檢通過:15 條規則(接閘 1、覆核 0、停放 14)」、結束碼 0,`--json` 的 `problems` 是空的、`compared` 兩格都是 true。
- 三級設定各掃整個 `samples/`:接閘設定只中 `cs-empty-catch` 3 處、覆核設定 0 處、停放設定 44 處;其中 `cs-auth-` 規則的命中(壞例 25 處、五支已知誤報樣本 8 處)檔名與行號跟〈八〉的命中表逐列相同,沒有任何一支樣本被別條規則命中。
- 補丁能套回去:在主線複本跑 `git apply -p2`,結果跟上面那份逐檔相同。

**規則檔讀不了(2026-12-08 裁定併進範圍 7 的那一種,現況):**

- 把一支規則檔權限改成 000 跑共用自檢:結束碼 1,輸出是 traceback,最後一行 `PermissionError: [Errno 13] Permission denied: '…/rules-unwired/cs-auth-config-flag-false.yml'`;沒有「問題 N 個」。
- 同一支檔尾補兩個不是 UTF-8 的位元組:結束碼 1,traceback,最後一行 `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 1300: invalid start byte`——**這一行沒有檔名**,看不出是哪支規則檔。
- 讀碼:丟例外的是 `_load_rule_dirs` 裡逐檔的 `read_text`;這支函式 Kotlin 整套自檢(`load_rules`)與 `--alert-pack`(`alert_load_rules`)共用。
- 型錄檔、技能文件權限 000 各重跑一次,跟〈八〉一樣是 traceback、結束碼 1。

**對主線逐句核過的(讀 `scripts/test_lumos.py`、`scripts/lumos`、共用自檢、型錄與技能文件):**

| 計劃裡的說法 | 主線現況 |
|---|---|
| 規則層 `ignores` 必備八項 | 共用自檢的 `ALERT_REQUIRED_IGNORES` 與測試的 `_CSPACK_IGNORES` 都是〈八〉列的那八項 |
| 停放級收各級嚴重度、接閘級只收 error 與 warning、覆核級只收 info | 共用自檢的 `_DIR_SEVERITY`:`rules` 收 error、warning;`rules-review` 收 info;`rules-unwired` 四級都收 |
| `_alert_read` 只接「檔不在」與「不是 UTF-8」 | 是:先 `is_file()`,再接 `UnicodeDecodeError`;`OSError` 沒有人接。只被 `alert_pack_problems` 呼叫(兩處:型錄檔、技能文件) |
| 地基測試寫死、加規則要跟著改的地方 | `_CSPACK_LEVELS`(四條);`t_csharp_rulepack_samples` 比「4 條規則」「停放 3」;`t_csharp_rulepack_good_cross_rule` 比已知誤報樣本清單與 `{"cs-task-result"}`;`t_csharp_rulepack_messages_cite_catalog` 比代號清單 SGC-1、2、3、5;`t_csharp_rulepack_catalog_table_checks` 與 `t_csharp_idioms_skill_covers_all_rules` 的前置斷言各寫死 4 |
| 修訂版四沒逐行讀的兩支 | 這次讀了。`t_csharp_rulepack_unwired_dir`:對 `_CSPACK_LEVELS` 裡每條停放規則,斷言接閘設定掃它的壞例 0 命中、停放設定掃它的壞例只中它自己;沒有寫死條數。`t_csharp_rulepack_ignores_filename_only`:對 `_CSPACK_LEVELS` 裡每條規則取排序第一支壞例,放到祖先目錄叫 `bin`、`obj` 的地方掃,斷言只中它自己、改名 `.g.cs` 後 0 命中;沒有寫死條數。兩支都只靠 `_CSPACK_LEVELS` 加 11 條就會涵蓋新規則;後一支的判斷對 11 條新規則在暫存區模擬過一次(`bin` 祖先那一半),都只中自己、`.g.cs` 都 0 命中 |
| `t_csharp_idioms_stop_recipe_allowed` 沒比 `--format` | 是:它查設定檔路徑、`sgconfig-` 字樣、`{LINT_FILES}`、15 句片語、「N 支」、`_lint_wt_allow` 判可執行與重組後含 `> {LINT_SARIF_OUT}`;沒有任何一條看 `--format` 的值 |
| 白名單對 `--format` 的值不設限、只看設定檔在工具鏈 `configs/ast-grep/` 底下 | `_lint_wt_allow`:`--format` 的值只擋特殊字元與被禁的參數;`--config` 換成真實路徑後要落在 `<工具鏈根>/configs/ast-grep/` 底下,不分哪一級設定 |
| 技能文件的節 | `### 回合結束檢查` 在 `## 機檢接線` 底下;`## 檢查閘接法` 是二級標題、底下現在沒有三級標題,後面緊接 `## 選擇點`。本計劃的兩個新小節加在 `## 檢查閘接法` 的節尾 |
| 型錄〈告警型錄〉節首段的五句 | 五句都在主線原文、各一次(原文見規則包補丁裡 `checks-catalog.md` 那一段差異的舊行) |
| `10-資安護欄.md` 沒有 C# 範例 | 是:全檔提到 SARIF 的只有「各種掃描」那一列 |
| 〈六〉〈七〉表裡的函式與常數 | 23 個名字在主線 `scripts/lumos` 各恰好一個定義;`ruleConfigurationOverrides` 全檔零筆;兩句早退理由與「設定檔一律取現在版」字樣都在 |
| 本計劃要新寫的測試名 | 都還不存在;`t_csharp_rulepack_samples`、`t_csharp_idioms_stop_recipe_allowed` 存在 |

**這次沒重跑的:** 〈八〉的逐項改壞 14 種、回合結束格式實驗、負向斷言原型(腳本沒進證據目錄,沿用〈八〉的輸出);所有 dotnet 實跑;本計劃的新測試(還沒寫)。地基測試在加了 11 條之後紅不紅仍然沒有真的跑(這一階段不准改規則包與測試),只有上表的讀碼與模擬。

## 範圍

編號跟修訂版三不同:修訂版三的範圍 6(改新增告警閘)已移到〈不做〉,原範圍 7(圖譜)現在是 6;7、8、9 是地基代碼審第二輪放行時併進來的三條。下面說「原範圍 5」「原範圍 6」都是指修訂版三的編號。

1. **分析器配方與「接的時候要知道的事」**(只改文件:`skills/csharp-idioms/SKILL.md`〈檢查閘接法〉節尾加三級標題〈資安分析器配方〉,放在〈資安自寫規則〉之前、`## 選擇點` 之前,不碰〈回合結束檢查〉)
   - `Directory.Build.props` 或專案檔加 `<AnalysisModeSecurity>All</AnalysisModeSecurity>`(SDK 內建,不加套件)。
   - 建議加 SonarAnalyzer.CSharp。SecurityCodeScan 列為可選,註明沒裝過、維護狀態沒查。
   - `.lumos/lint-project.json` 寫 `{"cs": ["{LUMOS} dotnet-sarif --project <專案檔> --out-dir {LINT_SARIF_DIR}"]}`。`ErrorLog` 不用自己寫。
   - **CA5404 管什麼、不管什麼**:只管 `RequireExpirationTime`、`ValidateAudience`、`ValidateIssuer`、`ValidateLifetime` 四個屬性。`RequireSignedTokens`、`ValidateIssuerSigningKey`、`RequireHttpsMetadata` 設成 false 沒有任何分析器告警(指到總表〈沒檢查的〉)。
   - **首次開分析器的兩種情況**:只改專案檔時整道不跑(b09);同時改到舊檔時,舊檔的存量告警會被當成新增而擋下(b10)。所以配方寫死一條:開分析器那一筆只改專案檔、單獨提交單獨推;被 b10 擋到就逐筆放行或拆提交。
   - **關規則或拿掉分析器**:同一批改動加 NoWarn 或拿掉分析器,新的壞寫法不擋、也沒提醒(b07、b08)。照實寫成現況;補這個洞的是獨立計劃(〈不做〉第 1 條),那份落地後再回來改這一段。
   - 專案有 `TreatWarningsAsErrors` 時先設成警告級(沒實測)。
   - 小節裡不提自寫規則的代號(零散寫一個沒標是哪條規則的 `SGC-數字` 會被共用自檢報出來,〈實測〉八 M12)。
2. **第一批 11 條自寫規則入包**(地基的 `configs/ast-grep/csharp/`,已在主線;只加規則檔、樣本、型錄列、技能文件的字與測試期望)
   - **實作素材已經做好**:規則包補丁(證據目錄 `l4sec/第一批規則包_對主線3dd7780b0.patch`)裡有 11 支規則檔、12 支壞例、17 支好例,以及 `checks-catalog.md`、`SKILL.md` 的三處改動(型錄節首段補一句、型錄表加 11 列、技能文件〈回合結束檢查〉改一句加節尾新小節)。落地時規則檔與樣本照補丁的相對路徑加進主線;型錄與技能文件**不要整檔覆蓋**、照補丁那三處套(2026-12-08 裁定;主線這期間會動,上一輪工作中途技能文件就多過兩行),套不上就照差異手改;然後重跑一次共用自檢,以重跑結果為準。補丁對主線 3dd7780b0 套得上、自檢通過(〈實測〉九)。
   - **哪 11 條**:SGC-6、7、8、10、11、12、13、14、15、17、18(id 與依據見附錄 B)。挑法照裁定:只收〈實測〉一 T1 有壞例命中的 13 條,扣掉不入包的 SGC-16 與延後的 SGC-9。
   - **代號不重編**:沿用修訂版三編好的號碼,SGC-9、SGC-16、SGC-19 到 SGC-25 留空(型錄節首段寫明保留、不拿去編別的規則)。理由:裁定與審查紀錄都用這些號碼指規則,重編會讓「SGC-16 不入包」這類句子指到別條;地基本來就有留空號的先例(SGC-4)。2026-12-08 裁定:留空號、不重編。
   - **級別:11 條全部放 `rules-unwired/<id>.yml`(停放)**,一條一支、檔名等於 id;`rules/`、`rules-review/` 不放任何資安規則,地基的 `rules-review/.gitkeep` 留著。升級線跟規則包同一條:樣本外判到 10 處以上、誤報一成以下才升(裁定)。
   - **清單型的 `cs-auth-addauthorization-without-fallbackpolicy`(SGC-11)也放停放級**,嚴重度寫 info(停放級收各級)。它的用途是把每一處列出來給人看,連正確寫法也會中;放覆核級或接閘級時,帶著已知誤報樣本就過不了共用自檢(〈實測〉八 M4、M5 實跑)。
   - **每支規則檔的形狀**(共用自檢逐項查,11 支實跑都過):`id` 以 `cs-` 開頭;一檔一條;`message` 以 `[SGC-數字]` 開頭,有半形分號與「改用」或「改成」、不超過 120 字、不含 `$`;八項檔名樣式的規則層 `ignores`(清單見〈實測〉八),不用目錄名;`severity` 10 條 warning、清單型 1 條 info。
   - **規則本體不動**:11 條的 `rule:` 跟工作九量過樣本外的原型解析後相同(只有 YAML 排版不同)。寫樣本時發現的三種誤報形狀(〈實測〉八)這一版只留證據、不收窄規則——改了形狀,先前樣本外的量測就不算數。**SGC-13 多一道升級條件**(2026-12-08 裁定):照原樣停放入包、留已知誤報樣本;要升級(離開停放級)之前,先把規則收窄到「字面字串是設定鍵名」那種寫法不中,收窄後重量樣本外、過了升級線才升。這一道寫進 `Systems/csharp規則包` 的那行 PITFALL(範圍 6)。
   - **樣本**:每條規則有 `samples/bad/<規則 id>/*.cs`(停放設定掃至少被這條命中一處)與至少一支不是 `review-fp-` 開頭的 `samples/good/<規則 id>/*.cs`。好例被任何一級的任何規則命中都算問題(地基四條也在內),所以好例避開別條規則會中的形狀;五種已知誤報各留一支 `review-fp-` 開頭的好例(`--fp-must-hit` 下一定要被停放級命中):後備政策設在別處(SGC-11)、字面字串是設定鍵名(SGC-13)、授權掛在群組(SGC-15)、最小主機自動補中介軟體(SGC-17)、先用 `Url.IsLocalUrl` 檢查過(SGC-18)。
   - **型錄列**:`skills/csharp-idioms/checks-catalog.md`〈告警型錄〉加 11 列(欄位照現有表頭);節首段補一句:SGC-6 起是資安規則、全部停放,SGC-9、SGC-16、SGC-19 到 SGC-25 編過號沒入包、代號保留。
   - **技能文件**:〈檢查閘接法〉節尾加三級標題〈資安自寫規則〉——寫明全部停放、照範本只宣告 `sgconfig.yml` 時不會載到、真正會擋的是分析器、關簽章驗證沒有任何機檢;11 條各寫一次「`規則 id`(型錄代號 SGC-n)」(地基測試要求每個標註在整份文件恰好一次)。〈回合結束檢查〉「停放級…有三條」改成「通用的有三條(另有 11 條資安規則,列在〈檢查閘接法〉節尾的〈資安自寫規則〉)」。小節裡不寫 `sgconfig-unwired.yml` 這個檔名(範圍 9 的負向斷言會查)。
   - **地基測試的期望要跟著改**(2026-12-08 在主線讀 `scripts/test_lumos.py`,〈實測〉九;加了規則不改就紅,這是地基刻意的分級釘):
     - `_CSPACK_LEVELS` 加 11 條、都標 `rules-unwired`(`t_csharp_rulepack_samples` 斷言讀到的分級整張表相等)。
     - `t_csharp_rulepack_samples` 比輸出字樣「4 條規則」「停放 3」→ 改成 15、停放 14。
     - `t_csharp_rulepack_good_cross_rule` 斷言「已知誤報樣本只有 `cs-task-result/review-fp-ActionResult.cs`」與「停放級命中它們的規則集合等於 `{"cs-task-result"}`」→ 改成 6 支檔、6 條規則(清單在〈實測〉八)。
     - `t_csharp_rulepack_messages_cite_catalog` 斷言代號清單等於 SGC-1、2、3、5 → 加 11 個。
     - `t_csharp_rulepack_catalog_table_checks`、`t_csharp_idioms_skill_covers_all_rules` 的前置斷言寫死規則數 4 → 改成從規則檔數。
     - `t_csharp_rulepack_unwired_dir`、`t_csharp_rulepack_ignores_filename_only` 沒有寫死條數,都是對 `_CSPACK_LEVELS` 逐條跑,所以上面第一項改完它們就會涵蓋 11 條新規則、不用另改期望(讀碼加暫存區模擬,〈實測〉九;落地時實跑確認)。第 5 層的 SGC-4 也會改同一批期望,後合的那邊重對。
   - 行為測試範本的 SEC00–SEC03 是測試方法的編號,不是規則包的告警代號。
   - 不加新機制:這一項用的全是地基已有的東西。
3. **端點授權行為測試範本**(只改文件:原文放 `skills/csharp-idioms/security-checks.md` 附錄;程式碼照工作二十七報告 (a) 節那一份)
   - 四支檢查:
     - **SEC00 空轉防呆**:一個路由端點都沒列到就紅,自訂訊息寫明原因。它寫在共用的取端點函式裡,所以沒端點時三支測試全紅。
     - **SEC01 沒掛授權**:每個路由端點要有 `IAuthorizeData` 或 `IAllowAnonymous`。有後備政策時這支不查。
     - **SEC02 匿名白名單**:帶 `IAllowAnonymous` 的端點,它的「方法 路由樣板」要在白名單裡。有後備政策時這支照查——那時匿名端點是唯一的缺口。
     - **SEC03 白名單過期**:白名單裡每一項都要對得到一個現存的匿名端點,免得日後同路由的新端點默默被放行。
   - **三個使用前提**(寫在範本正上方):最上層語句的 `Program.cs` 結尾要有 `public partial class Program { }`,測試專案引用 `Microsoft.AspNetCore.Mvc.Testing`;要看到失敗訊息,`dotnet test` 要帶 `--logger "console;verbosity=normal"`;白名單要專案自己填。
   - 另註明:啟動時會連資料庫或外部服務的,先在 `WebApplicationFactory` 換成測試替身。範本只查「有沒有掛」,不查「掛得對不對」。
4. **資安檢查總表**(新檔 `skills/csharp-idioms/security-checks.md`(新增);它的家是 `Systems/csharp規則包`)
   - **跟〈告警型錄〉並存、互相指路**(2026-12-08 裁定):總表開頭一句指到 `checks-catalog.md`〈告警型錄〉(每條代號的正式那一列在那裡);〈告警型錄〉節首段補一句指到總表(「哪種資安錯法誰抓、哪些沒檢查,見同資料夾的 `security-checks.md`」)。這一句不在規則包補丁裡(補丁只含範圍 2 的改動),落地時另加。要不要把兩張表併成一支檔,交設計審席判(〈交設計審席判〉第 1 項)。
   - 定位:回答「這種錯法誰抓」;它不是規則包的代號型錄。規則包每條代號的正式那一列在 `checks-catalog.md`〈告警型錄〉(共用自檢比的是那一節),這裡的自寫規則列只引同一個代號與規則 id。兩邊對不對得上由 S15 的測試守(共用自檢不讀這支檔)。
   - 每列:錯法、誰抓(分析器代號/自寫規則的代號與 id/行為測試/沒人抓)、級別、出處、實測狀態。「誰抓」欄寫分析器代號時,只有拿那種壞寫法實跑過會報的(例 CA5404 對 `ValidateLifetime = false`)、或官方說明原文寫明判斷條件的,才寫成「抓」;只核過代號與標題的寫「可能,沒實跑」(照 [[Systems/kotlin規則包]] 的 WHY:只確認代號存在不算涵蓋)。
   - 「排在 `UseRouting` 前面的 `UseAuthorization`」那一列直接指微軟內建分析器 ASP0001,不指自寫規則(SGC-16 不入包)。
   - 第二批與延後的 8 條(附錄 B)在總表裡寫成「還沒有檢查」,不寫代號(免得讀的人以為規則包裡有)。
   - 〈沒檢查的〉一節(附錄 C)。
5. **資安證據閘:這一版只寫限制,不出登記範例**(改文件 `skills/lumos-project-notes/commands/10-資安護欄.md` 加一小段「C# 的 Roslyn 報告目前不要拿來登記」;`_secev_*` 程式不改;不加夾具測試)
   - 寫明三件事(都是工作二十七實跑到的):Roslyn 報告的工具名是編譯器名(`Microsoft (R) Visual C# Compiler`)、不是分析器套件名,版本要抄 `runs[0].tool.driver.version` 的全字串含括號那段;閘只比工具名與版本,宣告的規則有沒有載入、有沒有被關它看不到,**會把沒載入規則的報告判成合格**(情境 8);規則列在報告的 `driver.rules` 裡不等於有啟用(〈實測〉五)。
   - 寫明現在該怎麼辦:獨立計劃(暫名「資安證據閘核對規則有沒有生效」)落地前,C# 專案的靜態分析證據先不登記;真的要登記,在該項證據的 limitations 寫明「閘沒有核對規則生效」,由人審決定收不收。
   - ast-grep 報告不能當資安證據(沒有 `invocations`)。
   - 修訂版三放在這一項的登記範例、人工核對指令、夾具測試(情境 1–7、9)都跟著獨立計劃走(素材檔見〈不做〉第 2 條);夾具測試不留在這份(2026-12-08 裁定)。
6. **圖譜**
   - `Systems/csharp規則包`(已在主線,地基已把告警規則包寫進它):用 `lumos append` 把 11 支規則檔與 `skills/csharp-idioms/security-checks.md`(新增) 加進 `about_code`;寫一行資安分級的 WHY(11 條全停放、清單型不放覆核的理由,`[出處:]` 指本計劃、`[因:]` 寫 M4、M5 的實跑)與一行 PITFALL(SGC-13 設定鍵名誤報,`[repro:]` 指那支已知誤報樣本,`[修法:]` 寫「升級前先收窄到設定鍵名不中、重量樣本外」);`responsibility` 與正文裡「首批 4 條」的說法更新成含資安規則。升降級的 RULE 是地基寫的,本計劃不另寫第二條。
   - `Systems/kotlin規則包`(共用自檢 `check.py` 的家):一行 PITFALL——`--alert-pack` 下 `--catalog`、`--skill` 指的檔或規則檔讀不了時原本噴 traceback(`[test:]` 綁 S19 的測試)。
   - `Systems/安全證據閘`:兩行 PITFALL——Roslyn 的工具名是編譯器不是分析器、版本要寫全字串;校準只比工具名與版本、規則沒載入也判合格(出處寫工作二十七情境 8,`[repro:]` 指獨立計劃素材裡的重現步驟)。
   - `Systems/linter精選目錄`:C# 段加資安分析器列。
7. **共用自檢讀檔失敗不要噴 traceback**(改 `configs/ast-grep/kotlin-android/check.py`;地基代碼審第二輪放行時留下的第一條,加 2026-12-08 裁定併進來的規則檔那一種)
   - 現況(〈實測〉八、九):`--alert-pack` 下三種檔讀不了時輸出都是一整段 traceback,結束碼剛好也是 1——`--catalog` 指的型錄檔、`--skill` 指的技能文件(`_alert_read` 裡 `read_text` 丟的 `PermissionError` 沒人接),以及規則包裡的規則檔(`_load_rule_dirs` 逐檔 `read_text`,讀不了丟 `PermissionError`、不是 UTF-8 丟 `UnicodeDecodeError`,都沒人接)。型錄檔與技能文件「檔不在」「不是 UTF-8」兩種已經會回一行問題。
   - 改法一(型錄檔、技能文件):`_alert_read` 多接 `OSError`(`PermissionError` 是它的子類),回 `(None, (tag, "<型錄檔或技能文件>讀不了:<系統給的原因>"))`,跟另外兩種同一個出口;呼叫端不用改,`compared` 那一格照舊是 false。
   - 改法二(規則檔):`_load_rule_dirs` 加選填參數 `errors`(預設 `None`)。有傳清單時,某支規則檔讀不了(`OSError`)或不是 UTF-8(`UnicodeDecodeError`),就往清單加一筆、跳過那支檔、繼續讀其他檔;一筆的形狀跟其他問題一樣是(誰, 問題):誰 = `<級別目錄>/<檔名>`(例 `rules-unwired/cs-auth-config-flag-false.yml`),問題 = 「規則檔讀不了:<系統給的原因>」或「規則檔不是 UTF-8:第 N 個位元組讀不了(<原因>)」。沒傳時照舊讓例外往上丟。`alert_load_rules` 多一個同名選填參數轉傳;`alert_pack_problems` 傳一個清單進去,把收到的併進問題清單。
   - **Kotlin 整套自檢不變**:`load_rules`(不帶 `--alert-pack` 的路徑)不傳 `errors`,行為與輸出逐字不變——它的規則檔讀不了時照舊是 traceback。裁定併進來的是 `--alert-pack` 這一族,Kotlin 整套那條路這份不動(〈不做〉第 9 條)。`--choice-pack` 不經過 `_alert_read`;它讀選擇點規則檔走另一支函式(`choice_rule_ids`),這份不動。
   - 被跳過的那支檔裡的規則不在清單裡,後面的比對可能連帶多報幾筆(例如型錄那一列對不到規則、樣本目錄對不到規則)。條款只要求:讀檔那一筆有印出來、結束碼 1、沒有 Traceback、不印「通過」;不要求只有一筆。
   - 測試不靠改檔案權限造「讀不了」(執行身分是 root 時權限擋不住),改成把讀檔那一步換成會丟 `PermissionError` 的替身;「不是 UTF-8」用真的壞位元組造。
   - 不加它的最小解為什麼不夠:什麼都不做的話結束碼也是 1、不會被當成通過,但輸出是一段 traceback,看的人(多半是 AI)分不出是自檢壞了還是檔讀不了;而且同一支函式的另外兩種失敗都是一行問題,只有這一種不一致。規則檔那一種為什麼要加選填參數、不在外面包一層接例外就好:`UnicodeDecodeError` 不帶檔名(〈實測〉九實跑),在外面接印不出是哪支規則檔;要點名就得在逐檔讀的地方接,而那個地方 Kotlin 整套也在用,所以用預設關的選填參數、不改它的行為。
8. **回合結束範本的 `--format sarif` 要有測試釘**(改 `scripts/test_lumos.py` 的 `t_csharp_idioms_stop_recipe_allowed`;第二條)
   - 現況(〈實測〉八):這支測試查了範本的設定檔、檔案清單佔位符、輸出導向,沒查 `--format`;把範本改成 `--format json` 測試照綠,而照那個範本接的專案每回合都變成「沒檢查到、自動放行」。
   - 改法:測試多一條斷言——範本命令切詞後 `--format` 的下一個詞恰好是 `sarif`(或寫成 `--format=sarif`)。
   - 不改白名單 `_lint_wt_allow`(它對 `--format` 的值不設限是既有設計,Kotlin 也走同一支;要不要讓白名單只收 `sarif` 是另一件事:2026-12-08 裁定不放進這份,留一條回頭條件當候選,〈不做〉第 11 條)。
   - 不加它的最小解為什麼不夠:只靠技能文件的字提醒「不要改格式」沒有東西會在改的當下攔住;後果又是靜默的(不報錯、不擋):從範本被改的那一刻起每一回合都漏,要有人去讀回合結束的輸出才看得到「沒檢查到」。
9. **技能文件補負向斷言、型錄節首段補整句釘**(改 `scripts/test_lumos.py`,新增兩支測試;第三條)
   - 現況:地基測試用「整句恰好出現一次」釘住技能文件的提醒,但擋不了「那一句還在、後面又接一句相反的話」;型錄〈告警型錄〉節首段(代號規矩、級別定義、`ignores` 只用檔名)沒有任何測試守。
   - **評估結論:加,但只當成一張列得出來的黑名單,不宣稱能擋所有矛盾。** 原型在複本上跑過(〈實測〉八):對現文 0 誤擋,五種改壞抓到四種。
   - 負向斷言兩道(技能文件整份,以句號、分號、換行切成子句):
     - 提到 `sgconfig-review.yml` 或 `sgconfig-unwired.yml` 的子句,要同時帶一個否定詞(「不要接」「不要宣告」「不接閘」「不會載到」「不要寫進」);任何 json 圍欄裡不准出現這兩個檔名。
     - 提到 `` `obj/` `` 或 `` `bin/` `` 的子句要同時提到 `.gitignore`;技能文件與型錄〈告警型錄〉節都不准出現 `**/obj/**`、`**/bin/**`。
   - 型錄節首段整句釘:六句各恰好一次——地基原有的五句「代號只准往後加、不重用」「SGC-4 保留給第 5 層計劃的指標規則」「停放 = `rules-unwired/`(不接閘,量夠誤報才升)」「不用資料夾名」「建置資料夾 `obj/`、`bin/` 靠消費專案的 `.gitignore`」,加範圍 2 補的那一句裡的「這幾個代號保留、不拿去編別的規則」(〈實測〉九:上一輪的複本把這一句貼了兩次,自檢與原型都沒報);另查節首段列為保留的代號都不出現在表列。
   - 已知擋不到的:相反的話接在同一個子句裡(例「不要接,除非想多看幾條」,原型實跑沒紅);用別的說法指那兩份設定檔(「另外兩份設定」)或建置資料夾(「輸出目錄」)。照實寫進測試的說明與〈實務隱患〉。
   - 不加它的最小解為什麼不夠:只有整句釘時,原型的改壞甲、丙、戊三種(另起一句說可以接停放級、說規則會略過 `obj/`、多貼一個接停放級的範本)地基測試都照綠(讀主線測試原文推定:它只取〈回合結束檢查〉底下第一個 json 圍欄、其餘只比 15 句片語各恰好一次;沒有真的把主線文件改壞去跑)。

## 不做

1. **不改新增告警閘去處理「專案檔類改動也要跑、比兩版的規則生效集」(修訂版三的範圍 6),拆成獨立計劃。** 裁定理由:它是唯一改 `scripts/lumos` 閘判定的範圍、沒有程式原型、跟規則包地基沒有相依,留在這份會讓純文件加規則的部分跟著等。修訂版三那一段的做法全文、它的三條驗收條款與預期值、翻案 `Projects/CSharp檢查閘真的擋_計劃`〈不做〉的理由、相關的要人裁項目,另存在 `governance/review-reports/CSharp資安靜態檢查/evidence/l4sec/新增告警閘規則變弱_獨立計劃素材.md`。這段期間的現況(同一批改動關規則或拿掉分析器時閘不擋也不提醒)照實寫在範圍 1 的文件與〈實務隱患〉漏報段。
2. **不改 `_secev_judge_sarif`、`_secev_sarif_calibration` 去核對規則有沒有載入,也不出 C# 登記範例;拆成另一份獨立計劃(暫名「資安證據閘核對規則有沒有生效」)。** 這個洞不限 C#,修法要顧到各家工具報告的規則清單語意不同,動的是資安證據閘的主判定。修訂版三文末〈假合格的影響面〉整節(洞的形狀、非 C# 的重現、各家工具對照、建議)另存在 `governance/review-reports/CSharp資安靜態檢查/evidence/l4sec/假合格影響面_獨立計劃素材.md`,這份不留。
3. 不新增 Roslyn 專用的涵蓋證明讀法、不讓資安證據閘判定分析器套件版本(都併進上一條的獨立計劃)。
4. 不做「首次開分析器的一次性基準」:分提交就能避開,基準檔是另一種要維護、會過期的狀態。
5. **SGC-16(`cs-auth-useauthorization-before-userouting`)不入包。** 微軟內建分析器 ASP0001 的官方說明就是這一條(「the call to `UseAuthorization` should appear between the calls to `UseRouting` and `UseEndpoints`」,範例正是排在 `UseRouting` 前面),入包當天就符合本計劃自己的撤除條件。總表那一列直接指 ASP0001。代號 SGC-16 保留不用。
6. **SGC-9、SGC-20、SGC-24 延後,這一版不入包**(代號保留):
   - SGC-9(`cs-auth-assertion-always-true`):只查到 OWASP A01 泛條目,沒有對應的分析器規則或講這個寫法的官方文件。
   - SGC-20(`cs-auth-useauthorization-after-endpoints`):可能跟 ASP0001 重疊(官方說明講「要在 `UseRouting` 與 `UseEndpoints` 之間」,但範例只示範排在前面;分析器報不報「排在端點之後」沒實跑),而且沒有樣本。
   - SGC-24(`cs-auth-oauth-endpoint-without-state-or-pkce`):出處講的是協定要帶 state 或 PKCE,規則抓的卻是「方法參數列有 `redirect_uri`、沒有 `state`」,形狀對不上;沒有樣本。
7. **沒有樣本的另外 5 條(SGC-19、21、22、23、25)放第二批**,補完壞例好例、過共用自檢再入包;這一版不做、不用空檔或註解檔充數。
8. 不把任何自寫資安規則接閘或放覆核級;不改共用自檢去讓覆核級也能豁免已知誤報樣本。
9. 共用自檢除了範圍 7 的兩處(`_alert_read` 多接一種例外;`_load_rule_dirs`、`alert_load_rules` 的選填參數 `errors`),不加任何命令列參數或判準。Kotlin 整套自檢(`load_rules`)與 `--choice-pack`(`choice_rule_ids`)的規則檔讀不了時照舊是 traceback,這份不處理。不在 `configs/ast-grep/csharp/` 放自檢程式。
10. 不收窄、不擴充第一批規則的形狀(含「把 `RequireSignedTokens`、`ValidateIssuerSigningKey` 加進 `cs-auth-config-flag-false`」):改了就得重量樣本外。關簽章驗證照「沒檢查」寫(2026-12-08 裁定)。
11. 不改回合結束白名單 `_lint_wt_allow`(範圍 8 只加測試釘)。讓白名單對 `--format` 只收 `sarif` 是更根本的候選做法,但它動的是回合結束檢查的判定、Kotlin 也共用;2026-12-08 裁定不放進這份,留下面一條回頭條件。
12. 不處理 Kotlin 規則包的 `ignores` 用目錄名樣式(例 `**/src/test*/**`)可能被祖先目錄同名命中的問題:這是地基代碼審時架構席順帶提醒的既有狀況,不在第 4 層範圍,已列給使用者(〈要人裁〉的〈列給使用者〉只是轉述,沒有查證實際影響)。
13. 不替 ast-grep 報告做涵蓋證明讀法;不做相依套件弱點掃描、秘密掃描的 C# 專屬處理;不改資安席派工詞;不驗「掛的授權對不對」(政策內容、資源層級授權)。
14. **不替 C# 在 [[Systems/資安威脅類別表]] 補列**(2026-12-08 裁定)。那張表按威脅類別分(入口、資產、類別),決定每類最低要哪幾種證據;改它要過雙家核可、還有程式裡的鏡像常數與漂移測試。這份只加停放規則與文件、而且範圍 5 勸 C# 先不登記靜態分析證據,沒有一項會用到表裡的新列。回頭條件見下面 REVISIT(綁資安證據閘那份獨立計劃)。

回頭條件(頂格):

REVISIT:2027-01-15 查兩份獨立計劃(新增告警閘比規則生效集、資安證據閘核對規則生效)開了沒、做到哪;前者落地後改寫範圍 1「關規則或拿掉分析器」那一段,後者落地後把範圍 5 的限制段換成登記範例。
REVISIT:2027-01-31 第二批 5 條(SGC-19、21、22、23、25)補齊壞例好例沒有;補齊的過共用自檢後入包,補不出命中壞例的那幾條從附錄 B 劃掉、代號不重用。
REVISIT:2027-03-05 撈一批沒出現過的 C# 開源專案(至少三個、要有 JWT 與 OAuth 設定)重量第一批 11 條;判到 10 處以上、誤報一成以下的才升。`cs-auth-config-flag-false` 優先;SGC-13 要升級得先收窄到設定鍵名那種寫法不中、收窄後再量(2026-12-08 裁定);要不要把 `RequireSignedTokens`、`ValidateIssuerSigningKey` 補進 `cs-auth-config-flag-false` 也在這次一起決定。
REVISIT:2027-03-05 延後的 SGC-9、SGC-24 重查一次官方分析器與 OWASP;SGC-20 在小專案實跑 ASP0001 看它報不報「排在端點對應之後」。仍沒有出處、或確認被分析器涵蓋的,從附錄 B 劃掉。
REVISIT:2027-03-05 在小專案開 `AnalysisModeSecurity=All` 實跑 CA5359 對 `HttpClientHandler.ServerCertificateCustomValidationCallback` 一律回 true 報不報;報就照撤除條件撤 SGC-8。
REVISIT:2027-06-05 查 configs/ast-grep/csharp/rules/ 底下有沒有 cs-auth- 開頭的規則(自寫資安規則升到接閘級);有就補 ast-grep 的涵蓋證明讀法,否則它的報告永遠判 coverage_unproven。
REVISIT:2027-01-31 查 SecurityCodeScan 是否還在維護;沒在維護就從配方拿掉。
REVISIT:2027-01-31 候選:回合結束白名單 `_lint_wt_allow` 對 `--format` 只收 `sarif`(Kotlin 也共用)。先數這段期間有沒有消費專案把宣告的格式寫成別的、整回合變成「沒檢查到」;有就另開一案,沒有就把這條候選劃掉。
REVISIT:2027-01-15 資安證據閘核對規則生效那份獨立計劃落地、C# 開始登記靜態分析證據時,查 `Systems/資安威脅類別表` 各類的最低證據種類對 C# 的工具對不對得上、要不要補列;還沒落地就把日期順延。
REVISIT:2027-01-31 在暫存小方案補測沒跑過的情況:`TreatWarningsAsErrors`、多專案方案、多目標框架;結果補進配方與預期值表。
REVISIT:2027-02-28 範本補測 Razor Pages、gRPC、SignalR 端點與 xunit v3;並實際發一次 HTTP 請求確認 V4A 不登入就回 200。
REVISIT:2027-03-05 查範圍 9 的負向斷言上線後翻紅過幾次、其中幾次是誤擋;照撤除條件決定留或降級。

## 實務隱患

- 已排除:金流:只加靜態規則、文件與測試,不碰任何收付款或點數流程
- 已排除:對外送出:不寄信、不發通知、不呼叫外部寫入介面;分析器套件從 NuGet 還原只是下載
- 已排除:不可逆:不寫使用者資料、不改帳本格式,回退不用清任何紀錄
- **守衛面(碰,不排除):** 四處。①範圍 2 往地基的規則包加 11 條規則,全放停放級、不接任何閘;會動到的守衛是共用自檢與地基的分級釘測試(加規則不改期望就紅,這是刻意的)。②範圍 7 改共用自檢的讀檔出口(Kotlin 與 C# 共用同一支檔):`_alert_read` 多接一種例外,規則檔的讀法加一個預設關的選填參數、只有 `--alert-pack` 傳它;不改任何判準,Kotlin 整套自檢的行為不變。③範圍 8、9 是替守衛文件加測試釘,只會讓「把文件改壞」更容易被擋,不改閘本身。④範圍 5 對資安證據閘只寫限制,不改判定;已知的假合格還在,靠「先不登記」頂著。
- **資料遷移/相容**:
  - 純新增規則檔與樣本;消費專案照範本只宣告 `sgconfig.yml`,載不到這 11 條,行為不變(〈實測〉八:接閘、覆核設定掃這批壞例好例 0 命中)。
  - 第一次開 `AnalysisModeSecurity=All` 會冒出一批既有告警。新增告警閘只擋新增,**但開分析器那一筆同時改到舊檔時,存量會被擋**(b10)。對策是分提交(範圍 1)。
  - 範圍 7 改完後,`--alert-pack` 下型錄檔、技能文件、規則檔讀檔失敗的輸出從 traceback 變成一行問題,結束碼不變(都是 1);有人若靠 traceback 字樣判斷失敗會受影響(沒查到有這種用法)。
- **併發**:已排除。不引入新的寫入點。
- **外部呼叫**:分析器套件要從 NuGet 還原;離線還原失敗時整專案命令的行為照既有設計:技能文件〈檢查閘接法〉寫的是「機器沒網路、還原套件失敗只發生在其中一次建置時也會被擋(訊息看得出是還原失敗),重跑即可」(讀文件,沒實跑;兩次建置都還原失敗時會怎樣,這份沒讀到能下結論、也沒實跑)。行為測試會啟動應用程式,啟動時連外部服務的要換測試替身。規則包與自檢只呼叫本機 ast-grep。
- **不可逆操作**:已排除。
- **誤報**:
  - 11 條都不接閘,誤報不會擋人;但誤報形狀是實在的:SGC-15(授權掛群組或後備政策)、SGC-17(最小主機自動補)是天生誤報;SGC-13(設定鍵名)、SGC-11(後備政策設在別處)、SGC-18(已用 `Url.IsLocalUrl` 檢查)是這次寫樣本才發現的,各留一支已知誤報樣本。
  - Sonar 的 S5332(明文 HTTP 網址)對本機開發網址會報,靠放行。
  - 範圍 9 的負向斷言可能誤擋合理的改寫(例如想在技能文件解釋「為什麼不要接 `sgconfig-unwired.yml`」而那個子句剛好沒有清單裡的否定詞);對策是訊息印出是哪個子句、缺哪種詞,改寫那一句即可。對現文 0 誤擋(實跑)。
- **漏報、沒檢查卻以為有檢查**:
  - **同一批改動關規則或拿掉分析器,新的壞寫法不擋、沒提醒**(b07、b08)。這是機制 1 的最大缺口,這一版不補(〈不做〉第 1 條),只在文件講明。
  - **`#pragma` 關掉只提醒不擋**(b06)。既有設計。
  - **關簽章驗證沒有任何檢查**:分析器不報(b03 四行對照),11 條自寫規則也沒有一條涵蓋。
  - **資安證據閘假合格**:宣告的規則沒載入也判合格(情境 8)。這一版只寫限制、勸大家先不登記;有人照舊登記的話閘照樣判合格。
  - **停放級也可能被接上閘**:回合結束的白名單只看 `--config` 在工具鏈 `configs/ast-grep/` 底下,消費專案宣告 `sgconfig-unwired.yml` 也會通過;那時這 11 條誤報高的規則會直接擋人。地基用範本只給 `sgconfig.yml` 加測試釘現況,本計劃的範圍 9 再加一道「技能文件不准出現接停放級的範本或句子」。
  - **範本的 `--format` 被改掉會整道靜默失效**(〈實測〉八);範圍 8 補釘。消費專案自己把宣告改成別的格式,閘只會說「沒檢查到」,這一點不在本計劃處理。
  - **負向斷言是黑名單**:同一個子句裡接相反的話、換個說法指同一件事都擋不到(實跑有一例沒紅)。
  - 範本看不到的入口:背景工作、訊息消費者;gRPC、SignalR、Razor Pages 沒測。
  - 匿名開多了:範圍 3 的 SEC02 補上(V4A、V4B 時 SEC01 是綠的)。
- **維護成本**:每加一條規則要改地基測試的好幾處期望(範圍 2「地基測試的期望要跟著改」列的)、型錄一列、技能文件一個標註;第二批 5 條入包時要再改一次。留空號(SGC-9、16、19–25)要靠型錄節首段那一句與範圍 9 的測試記住,否則日後有人把空號拿去編別的規則。
- **對地基的相依**:地基已在主線(3dd7780b0),範圍 2、4、7、8、9 直接落在主線的檔上。主線在本計劃實作前若再改共用自檢的規矩、型錄〈告警型錄〉節首段或技能文件那幾段,規則包補丁可能套不上:照差異手改,重跑共用自檢,以重跑結果為準。第 5 層的 SGC-4 與本計劃互不相干,但兩邊都改同一批分級期望,後合的那邊要重對。
- **版本**:報告的 `version` 字串帶編譯器提交雜湊,升 SDK 小版就變(寫進範圍 5 的限制段)。ast-grep 的 `--format` 可收的值是 0.51.2 實跑到的,升版後若多收 `json`,範圍 8 的後果描述要重驗(釘本身不受影響)。
- **路徑**:規則層 `ignores` 只用檔名樣式(地基的教訓:目錄名樣式會被絕對路徑的祖先目錄命中);本計劃 11 支規則檔照抄同一份八項。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 第一批只收 11 條、其餘分成不入包、延後、第二批 | 編排者 2026-12-07 裁定(編排者依使用者授權代裁,待使用者複核):只入有實測命中的;ASP0001 涵蓋的不入;依據待補或可能重疊的延後 | 實測 2026-12-08:讀裁定檔 `governance/review-reports/CSharp資安靜態檢查/evidence/編排者裁定_2026-12-08.md`〈資安靜態檢查〉節,照它從工作九 T1 命中的 13 條扣掉 SGC-16、SGC-9 得 11 條 |
| SGC-16 不入包、總表改指 ASP0001 | 內建分析器的官方說明就是這一條 | https://learn.microsoft.com/en-us/aspnet/core/diagnostics/asp0001 (2026-12-08 開頁讀過 Cause 與 Rule description) |
| 11 條全放停放級;升級線 10 處、誤報一成以下 | 新規則預設先停放;跟規則包同一條線(裁定:不另立 20) | [[Systems/csharp規則包]] 的 RULE;[[Projects/規則包覆核兩級接新增告警閘_計劃]] d3 |
| 清單型(SGC-11)不放覆核級 | 覆核級或接閘級帶已知誤報樣本過不了共用自檢 | 實測 2026-12-08:複本把 `cs-auth-addauthorization-without-fallbackpolicy.yml` 搬進 rules-review/ 與 rules/ 各跑一次共用自檢,各報 4 與 5 個問題、結束碼 1(`mutate-run.txt` 的 M5、M4) |
| 每條規則的形狀(`cs-` id、`[SGC-n]` 訊息、半形分號、120 字、八項 `ignores`、每條有命中的壞例與好例) | 地基共用自檢的硬性要求 | 實測 2026-12-08:複本 15 條規則跑共用自檢結束碼 0、印「告警規則包自檢通過:15 條規則(接閘 1、覆核 0、停放 14)」;逐項改壞 14 種各自結束碼 1(`mutate-run.txt`) |
| 規則層 `ignores` 用檔名樣式、不用目錄名 | ast-grep 拿整條路徑比樣式,目錄名會被祖先目錄命中 | https://ast-grep.github.io/reference/yaml.html ;https://github.com/dotnet/roslyn/blob/main/src/Compilers/Core/Portable/SourceGeneration/GeneratedCodeUtilities.cs (地基引的,這次沒重開) |
| 代號沿用舊編號、空號保留 | 裁定與審查紀錄用這些號碼指規則;地基已有留空號的先例(SGC-4) | 實測 2026-12-08:讀主線 `skills/csharp-idioms/checks-catalog.md`〈告警型錄〉節首段「代號只准往後加、不重用;SGC-4 保留給第 5 層計劃的指標規則」;留空號不重編另有 2026-12-08 裁定(`governance/review-reports/CSharp資安靜態檢查/evidence/編排者裁定_2026-12-08.md` 最後一節第 2 項) |
| 規則本體照原型不動、誤報形狀只留樣本 | 改形狀會讓樣本外量測不算數 | 實測 2026-12-08:11 條 `rule:` 段跟 `governance/review-reports/CSharp資安靜態檢查/evidence/w9/auth.yml.txt` 用 YAML 解析後逐條相同,壞例 25 處命中、五支已知誤報樣本各被自己那條命中(`hits-final.txt`) |
| SGC-6 的依據 | 官方 API 頁明寫不驗證 | https://learn.microsoft.com/en-us/dotnet/api/system.identitymodel.tokens.jwt.jwtsecuritytokenhandler.readjwttoken (2026-12-08 開頁:「The token is NOT validated and no security decisions should be made about the contents」) |
| SGC-8 不當成跟 CA5359 重疊 | CA5359 的官方說明只寫 `ServicePointManager` 的全域回呼 | https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5359 (2026-12-08 開頁讀過 Cause;預設不啟用) |
| SGC-14 的依據 | 給了委派就取代預設的驗簽 | https://learn.microsoft.com/en-us/dotnet/api/microsoft.identitymodel.tokens.tokenvalidationparameters.signaturevalidator (2026-12-08 開頁:「If set, this delegate will be called to validate the signature of the token, instead of default processing」) |
| SGC-17 天生誤報、留已知誤報樣本 | 最小主機在有註冊驗證服務、使用者沒自己呼叫時自動補 `UseAuthentication` | https://learn.microsoft.com/en-us/aspnet/core/fundamentals/minimal-apis/webapplication (2026-12-08 開頁讀過自動加中介軟體那一段) |
| SGC-18 的依據與已知誤報 | CA3007 用資料流找「請求輸入流到轉址」,預設不啟用;自寫規則只看引數是不是字面字串 | https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca3007 (2026-12-08 開頁) |
| 其餘第一批規則(SGC-7、10、11、12、13、15)的依據 | 官方分析器規則、微軟文件、Sonar 規則 | 實測 2026-12-07:用程式抓各頁標題核對代號與網址存在,CORS(https://learn.microsoft.com/en-us/aspnet/core/security/cors )、`RequireHttpsMetadata`、`UsePkce` 三頁讀過原句;逐條網址在附錄 B |
| `AnalysisModeSecurity=All` 把該類規則開成建置警告 | 官方文件 | https://learn.microsoft.com/en-us/dotnet/core/project-sdk/msbuild-props |
| CA5404 只管四個屬性 | 官方文件加實跑 | https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5404 ;實測 2026-12-05:工作二十七 b03 同一檔四行只報 `ValidateLifetime = false` 一行 |
| 開分析器那一筆單獨提交 | 只改專案檔不跑、同時改舊檔會把存量當新增 | 實測 2026-12-05:工作二十七 b09(no-files)、b10(blocked,存量 S4830 被算新增) |
| 沒有授權中繼資料的端點不套預設政策,除非設後備政策 | 官方文件加實跑 | https://learn.microsoft.com/en-us/aspnet/core/security/authorization/simple ;實測 2026-12-05:工作二十七 authtpl 的 V1+FALLBACK 結束碼 0 |
| `[AllowAnonymous]` 與 `[Authorize]` 並存時後者被忽略(SEC02 的由來) | 官方文件(講的是 MVC 控制器)加實跑 | https://learn.microsoft.com/en-us/aspnet/core/mvc/security/authorization/simple ;實測 2026-12-05:V4A、V4B 時 SEC01 綠、SEC02 紅 |
| 端點清點用 `EndpointDataSource` 的中繼資料 | 框架自己的端點清單 | 實測 2026-12-05:工作二十七 authtpl 九種變體,輸出 `w27/out/a-*.txt` 九檔(官方 API 頁沒開) |
| 範圍 5 只寫限制、不出登記範例 | 編排者 2026-12-07 裁定;已知會假合格的範例發出去,人工核對那一步沒有東西保證有人做 | 實測 2026-12-05:工作二十七情境 8,沒裝 Sonar 的專案宣告 S4830 仍判 qualified(`w27/out/b13-secev-scenarios.txt` 第 8 段) |
| Roslyn 報告的工具名與版本怎麼寫、規則列著不等於啟用 | 照真報告讀,不照規格猜 | 實測 2026-12-05:工作二十七九種登記的判定(`b13-secev-scenarios.txt`)與工作三十四份真報告的對照(`w30/sarif_diff.out.txt`) |
| 範圍 7:`_alert_read` 多接 `OSError`、回一行問題 | 同一支函式另外兩種失敗(檔不在、不是 UTF-8)已經是一行問題;地基代碼審第二輪放行時留下 | 實測 2026-12-08:複本把型錄檔權限改 000 跑共用自檢,結束碼 1、輸出是 traceback(`governance/review-reports/CSharp資安靜態檢查/evidence/l4sec/exp/perm.out.txt`)。測試改用替身造失敗而不靠改權限,是作者的保守選擇(執行身分是 root 時權限擋不住),沒有驗過 CI 的執行身分 |
| 範圍 7:規則檔讀不了也回一行問題;用預設關的選填參數在逐檔讀的地方接 | 2026-12-08 裁定(跟 `_alert_read` 同一族、同一條條款);不是 UTF-8 的例外不帶檔名,在外層接印不出是哪支檔;Kotlin 整套共用同一支讀法,所以預設關 | 實測 2026-12-08:主線複本把一支規則檔權限改 000、檔尾補非 UTF-8 位元組各跑一次共用自檢,都是 traceback、結束碼 1,後者最後一行沒有檔名(`governance/review-reports/CSharp資安靜態檢查/evidence/l4sec2/主線複本重跑_2026-12-08.txt` 第 4、5 段) |
| 範圍 8:測試釘範本的 `--format sarif` | 改成別的值會讓回合結束檢查整道靜默失效 | 實測 2026-12-08:同一處新增空 catch,範本 `--format sarif` 時 `lint-new --worktree` 結束碼 1 blocked,`--format json` 時結束碼 3 env-unavailable 自動放行;ast-grep 0.51.2 直接跑 `--format json` 結束碼 2(`governance/review-reports/CSharp資安靜態檢查/evidence/l4sec/exp/out-sarif.stdout.txt`、同目錄 `out-json.stdout.txt`、`direct-json.err.txt`) |
| 範圍 9:負向斷言的兩道判法與否定詞清單、子句以句號分號換行切 | 對現文 0 誤擋、抓得到另起一句的相反話;同子句內的擋不到,照實當黑名單 | 實測 2026-12-08:`neg_probe.py` 對地基原文與複本各 0 個問題,五種改壞抓到四種(`neg-run.txt`) |
| 範圍 9:型錄節首段釘哪五句 | 這五句各管一條會被後續計劃依賴的規矩(代號不重用、SGC-4 保留、停放的定義、`ignores` 不用資料夾名、建置資料夾靠 `.gitignore`) | 實測 2026-12-08:五句在地基原文與複本的節首段各恰好一次(`neg-run.txt` 的 N3) |
| 範圍 9:整句釘多釘「這幾個代號保留、不拿去編別的規則」 | 這一句被貼兩次時共用自檢與負向斷言原型都不報 | 實測 2026-12-08:上一輪複本的型錄節首段這一句出現兩次,共用自檢照樣結束碼 0(〈實測〉九;`governance/review-reports/CSharp資安靜態檢查/evidence/l4sec/selfcheck-final.json` 是在那份複本上跑的) |
| 範圍 4:總表與〈告警型錄〉並存、互相指路 | 2026-12-08 裁定;型錄另開節、不跟別的表合成一張有先例 | [[Systems/kotlin規則包]] |
| 範圍 4:「誰抓」欄寫分析器代號要實跑過或有原文 | 只確認代號存在不算涵蓋 | [[Systems/kotlin規則包]] |
| SGC-13 升級前先收窄 | 2026-12-08 裁定;從設定讀金鑰最常見的寫法會中 | 實測 2026-12-08:`review-fp-ConfigKeyName.cs` 第 14 行被 `cs-auth-tvp-literal-signing-key` 命中(`governance/review-reports/CSharp資安靜態檢查/evidence/l4sec2/主線複本重跑_2026-12-08.txt` 第 3 段) |
| 每條檢查要有來源 | 使用者規矩 | [[Systems/kotlin規則包]] |

## 舊否決比對

2026-12-08 在本計劃的工作樹(主線 3dd7780b0 之上)重敲 `lumos rejections`:共 744 筆(WHY 行裡放棄的方案 596、被翻案的決策 79、內文寫著不做的有效決策 48、作廢或否決的整篇 21)。整份由一個沒看過本計劃結論的乾淨代理讀完、按概念對本計劃的做法;它點出要表態的幾條,編寫員逐條開原筆記核過原文(下表後半「2026-12-08 新增」那幾列)。前半是 2026-12-06、12-07 查的;這次只確認那幾篇節點在主線圖譜還在,內容沒有逐列重讀。修訂版三表裡跟原範圍 6 有關的兩列(翻案 `Projects/CSharp檢查閘真的擋_計劃`〈不做〉、跟「不防 AI 刻意偽造」怎麼擺)隨範圍 6 移到獨立計劃素材,這份不再有翻案。

| 舊決定(出處) | 說什麼 | 這份 |
|---|---|---|
| `Systems/kotlin規則包` | 否決「資安自寫規則都放 rules/」「新規則直接全放 rules/」「有出處就直接放」 | 一致:11 條都有出處,仍全部停放 |
| `Systems/csharp規則包` 的 WHY(地基寫的) | 不選「替 C# 另寫一支自檢程式」 | 一致:自檢走共用 `check.py --alert-pack`;範圍 7 只修它的一個讀檔出口,不加參數、不另寫 |
| `Systems/csharp規則包` 的 RULE(地基寫的) | 停放級或覆核級規則,樣本外誤報一成以下而且判到 10 處以上才升 | 一致(裁定後不再另立 20 處) |
| `Projects/規則包覆核兩級接新增告警閘_計劃` d3 | 覆核級與提示級先量誤報,一成以下而且判到 10 處以上才接 | 一致,而且更保守:清單型連覆核級都不放 |
| Android 資安第二批 | 形狀分不出對錯的不另做表態題 | 一致 |
| `Projects/CSharp檢查閘真的擋_計劃`〈不做〉 | 回合結束不跑整專案命令;只改專案檔類的推送不跑建置 | 一致:這一版不動新增告警閘(修訂版三的翻案已移出) |
| `Systems/pitfalls-code-loop` RULE(2026-10-27) | 工具鏈本 repo 不過度修資安 | 不相干:這是給消費專案的檢查 |
| 安全主張驗收閘〈SARIF 證明不了真的掃到東西〉 | `rules` 可以只列打中的規則,不能拿來證明掃了什麼 | 不牴觸:這一版不改判定;獨立計劃要讀 `driver.rules` 時得先回應這一條(寫在素材檔) |
| 安全主張驗收閘 d15 | 校準樣本不進消費專案版控 | 不相干(這一版不出登記範例) |
| 同上〈找到 0 個問題不等於證成〉 | 校準要「同工具、同版本、同規則」 | **程式只做到前兩個**;這一版把它寫成限制(範圍 5) |
| (2026-12-08 新增)`Systems/csharp規則包` 的 WHY(地基首批四條的分級) | 不選「四條全停放(第一版接上卻一條都不擋)」 | 不牴觸:那是講首批不能一條接閘的都沒有;包裡現在有 SGC-1 接閘。這份加的 11 條是資安規則,照下一列的先例先停放,會擋的資安檢查走分析器(機制 1) |
| (2026-12-08 新增)`Systems/kotlin規則包` 的 WHY(Android 資安自寫規則三批的分級) | 升到接閘的條件是樣本外至少 20 處命中且誤報不超過一成 | **門檻不同**:這份照 2026-12-07 裁定用 C# 包自己的 RULE(10 處、一成),比 Kotlin 資安那三批的 20 處寬。理由是同一個包同一條線;編排者依使用者授權代裁,待使用者複核(〈要人裁〉的〈待使用者複核〉) |
| (2026-12-08 新增)`Systems/kotlin規則包` 的 WHY(出處不全的規則) | 不選「照舊停放、來歷不明的規則照樣印給人看」;出處查不到就移出規則包 | 一致:11 條各有出處(附錄 B);只有泛條目的 SGC-9 延後、不入包 |
| (2026-12-08 新增)`Systems/kotlin規則包` 的 WHY(自寫規則的逐例測試) | 不選「只靠審查席點名補例」;要附改壞列舉證據:逐項拿掉每個比對樣式、正規式選項、結構條件,每項都要有例子變紅 | **這份沒做到**:11 條只有樣本層的證據(壞例命中、好例不命中、把壞例改好就不命中),沒有逐項拿掉規則條件的列舉。那條決定寫在 Kotlin 包;C# 包要不要比照、停放級要不要現在就做,交編排者裁(〈要人裁〉的〈交編排者〉第 1 項) |
| (2026-12-08 新增)`Systems/kotlin規則包` 的 WHY(型錄現成規則欄) | 不選「只比對工具的代號清單」;寫某條檢查涵蓋某種寫法,要實跑過或有寫明判斷條件的原文 | 一致:範圍 4 的總表「誰抓」欄照這條寫(只核過標題的寫「可能,沒實跑」);SGC-8 與 CA5359 就是照這條改口 |
| (2026-12-08 新增)`Systems/kotlin規則包` 的 WHY(`--alert-pack` 讀型錄與技能文件) | 不選「保留『沒比對』放行」;明給的檔不在、不是 UTF-8 都算問題 | 一致:範圍 7 把「讀不了」也算成問題、結束碼 1,不改成略過 |
| (2026-12-08 新增)`Systems/test-guard` 的 WHY | 推送範圍本身把 `lint_new.gate` 放寬時照起點那一版判(不然同一次推送就能先關閘再帶進壞改動) | 同一類缺口、這份沒補:同一批改動關分析器規則或拿掉分析器時閘不擋(b07、b08)。那條決定管的是 lumos 自己的閘值,分析器的規則設定在專案檔與 `.editorconfig`,補法要比兩版規則生效集,已拆成獨立計劃(〈不做〉第 1 條、REVISIT 2027-01-15);這段期間照實寫成現況 |
| (2026-12-08 新增)`Systems/kotlin規則包` 的 WHY(型錄新增節) | 不選「跟決策表合成一張」 | 相關:總表與〈告警型錄〉並存有這個先例;要不要併成一支檔仍交設計審席判 |


## 驗收條款

- [S1] [scope:2] 當以接閘設定或覆核設定掃 11 條資安規則的壞例與好例時,結果 應 為 0 命中。 [test:t_csharp_rulepack_security_not_wired]
- [S2] [scope:2] 當以停放設定掃資安壞例時,11 條規則 應 各自命中自己的壞例,處數與行號 應 等於預期值表;當以三級設定掃不是 `review-fp-` 開頭的資安好例時 應 0 命中;當掃五支 `review-fp-` 開頭的資安好例時,每一支 應 被停放級裡它所屬的那條規則命中。 [test:t_csharp_rulepack_security_rules]
- [S3] [scope:2] 當最上層語句檔案或一般方法先呼叫 `UseAuthentication()` 再呼叫 `UseAuthorization()` 時,`cs-auth-useauthorization-without-prior-useauthentication` 應 不命中;當只有 `UseAuthorization()` 時 應 命中一次。 [test:t_csharp_rulepack_security_toplevel_order]
- [S4] [scope:2] 當規則包加了第一批資安規則後跑共用自檢(`check.py --alert-pack … --fp-must-hit --require-ignores`)時,它 應 以 0 結束並印「告警規則包自檢通過」,停放級條數 應 比加入前多 11;當型錄少一列、規則少一項 `ignores`、訊息少了半形分號或超過 120 字、缺壞例、已知誤報樣本改名成一般好例其中任一種發生時,它 應 以 1 結束並點名那條規則。 [test:t_csharp_rulepack_security_selfcheck]
- [S5] [scope:2] 當列舉規則包時,`cs-auth-` 規則 應 恰好 11 條、全部在 `rules-unwired/`,`rules/` 與 `rules-review/` 應 沒有任何 `cs-auth-` 規則,`rules-review/.gitkeep` 應 還在;清單型那一條的嚴重度 應 是 info、其餘 10 條 應 是 warning;代號集合 應 恰好是 SGC-6、7、8、10、11、12、13、14、15、17、18,保留的 SGC-9、SGC-16、SGC-19 到 SGC-25 應 不出現在任何規則檔與型錄表列。 [test:t_csharp_rulepack_security_levels]
- [S6] [scope:2] 當地基的分級釘測試在加了 11 條資安規則、期望跟著改之後跑時,它 應 綠;當把其中一條資安規則搬進 `rules/` 時,分級釘 應 紅,共用自檢 應 以 1 結束並指出型錄級別不符。 [test:t_csharp_rulepack_samples]
- [S7] [scope:2] 當讀 `csharp-idioms` 的〈資安自寫規則〉小節時,11 條規則的「`規則 id`(型錄代號 SGC-n)」標註 應 在整份技能文件各恰好出現一次,小節 應 寫明全部停放不接閘、真正會擋的是分析器、關簽章驗證沒有任何機檢。 [test:t_csharp_skill_security_rules_notes]
- [S8] [scope:1] 當讀 `csharp-idioms` 的〈資安分析器配方〉小節時,應 寫明 CA5404 管的四個屬性與不管簽章、首次開分析器要單獨提交、同一批改動關規則或拿掉分析器時閘不擋也不提醒。 [test:t_csharp_skill_security_wiring_notes]
- [S9] [scope:1] 當照配方在小專案加入 `ValidateLifetime = false` 時,`lumos dotnet-sarif` 的報告 應 含 CA5404,`lumos lint-new` 應 擋下並點名該行;當只改到帶既有告警的舊檔時 應 判 clean;當加入 `RequireSignedTokens = false` 或 `ValidateIssuerSigningKey = false` 時,報告 應 沒有對應告警。 [manual:在暫存區照工作二十七 secrepo 重建,跑 feat-no-new、feat-new-alarm 兩條分支,結果記進 Verification 筆記]
- [S10] [scope:3] 當範本貼進乾淨專案時,三支測試 應 全過;當有一支最小 API、控制器動作或漏在群組外的端點沒掛授權時,SEC01 應 紅並點名該端點;群組已掛授權的端點 應 不被點名。 [manual:工作二十七 authtpl 的 clean、V1、V2、V3 各跑一次,輸出記進 Verification 筆記]
- [S11] [scope:3] 當有鎖的控制器動作或授權群組裡的端點被標成匿名、而不在白名單時,SEC02 應 紅並點名,SEC01 應 仍綠。 [manual:authtpl 的 V4A、V4B 各跑一次]
- [S12] [scope:3] 當白名單裡有一項對不到任何現存的匿名端點時,SEC03 應 紅並列出那一項。 [manual:authtpl 在白名單多加一項不存在的路由跑一次]
- [S13] [scope:3] 當應用程式沒有任何路由端點時,三支測試 應 全紅,訊息 應 含 `SEC00` 與「檢查空轉」。 [manual:authtpl 的 NOEP 跑一次]
- [S14] [scope:3] 當設了後備政策時,裸端點 應 不讓 SEC01 紅;不在白名單的匿名端點 應 仍讓 SEC02 紅。 [manual:authtpl 的 FALLBACK、V1+FALLBACK,另加 V4A 配 FALLBACK 跑一次]
- [S15] [scope:4] 當讀 `security-checks.md` 時,每條自寫規則列的代號與規則 id 應 跟規則檔一致,且出處欄與實測欄 應 不空;講「排在 `UseRouting` 前面的 `UseAuthorization`」的那一列 應 指 ASP0001、應 不指任何自寫規則;保留的代號 應 不出現在這支檔;總表 應 有一句指到 `checks-catalog.md` 的〈告警型錄〉,〈告警型錄〉節首段 應 有一句指到 `security-checks.md`。 [test:t_csharp_security_catalog_covers_rules]
- [S16] [scope:4] 當讀 `security-checks.md` 時,〈沒檢查的〉節 應 存在,且 應 列出附錄 C 各項,包含「關簽章驗證」與「資安證據閘分不出規則有沒有載入」。 [test:t_csharp_security_catalog_lists_unchecked]
- [S17] [scope:5] 當讀 `10-資安護欄.md` 的 C# 那一段時,應 寫明 Roslyn 報告的工具名是編譯器名、版本要抄全字串、閘看不到規則有沒有載入而會把沒載入規則的報告判成合格、獨立計劃落地前先不登記;這一段 應 不含可以照抄的登記範例。 [test:t_secev_csharp_doc_states_limits]
- [S18] [scope:6] 當寫完四篇 Systems 節點時,`lumos lint` 與 `lumos doctor` 應 不因這幾篇多出新告警。 [manual:收工時各跑一次,輸出記進 Verification 筆記]
- [S19] [scope:7] 當帶 `--alert-pack` 而 `--catalog` 或 `--skill` 指的檔存在但讀取時丟出 `PermissionError`(或其他 `OSError`)時,共用自檢 應 以 1 結束、印一行以 `<catalog>:` 或 `<skill>:` 開頭並含「讀不了」的問題、應 不印 Traceback、應 不印「通過」,`--json` 時 `compared` 對應那一格 應 是 false;當規則包裡一支規則檔讀取時丟出 `OSError` 或不是 UTF-8 時,共用自檢 應 以 1 結束、印一行以那支檔的「級別目錄/檔名」開頭並含「規則檔讀不了」或「規則檔不是 UTF-8」的問題、應 不印 Traceback、應 不印「通過」,其他規則檔 應 照常被讀到;當 `_load_rule_dirs` 沒收到 `errors` 參數而規則檔讀不了時,例外 應 照舊往上丟;不帶 `--alert-pack` 的 Kotlin 整套自檢輸出 應 不變。 [test:t_csharp_rulepack_alert_read_oserror]
- [S20] [scope:8] 當技能文件〈回合結束檢查〉範本命令的 `--format` 值不是 `sarif`(例如改成 `json`)或整個拿掉時,`t_csharp_idioms_stop_recipe_allowed` 應 紅;當值是 `sarif` 時 應 綠。 [test:t_csharp_idioms_stop_recipe_allowed]
- [S21] [scope:9] 當技能文件另起一個子句叫人把 `sgconfig-unwired.yml` 或 `sgconfig-review.yml` 接上、多貼一個指到這兩份設定的 json 範本、或補一句說規則會略過 `` `obj/` ``、`` `bin/` `` 而沒提 `.gitignore` 時,負向斷言測試 應 紅並印出是哪個子句;當技能文件與型錄是現文時 應 綠。 [test:t_csharp_idioms_skill_no_contradiction]
- [S22] [scope:9] 當型錄〈告警型錄〉節首段的六句規矩(代號不重用、SGC-4 保留、停放的定義、`ignores` 不用資料夾名、建置資料夾靠 `.gitignore`、資安空號保留不拿去編別的規則)任何一句被拿掉或出現兩次、或節首段列為保留的代號出現在表列時,測試 應 紅。 [test:t_csharp_alert_catalog_intro_pinned]

## 預期值表

「實跑 2026-12-08」的輸出檔都在證據目錄的 `l4sec/`(下表只寫檔名;`exp/…` 是 `l4sec/exp/…`),是上一輪在地基分支的複本上跑的(〈實測〉八);標「主線重跑」的在 `l4sec2/主線複本重跑_2026-12-08.txt`(〈實測〉九:S1、S2、S3、S4 第一列的命中與自檢結果在主線複本重跑過,逐列相同)。標 `w27/…`、`w30/…` 的也在證據目錄,是 2026-12-05 前後的實跑、這次沒重跑。本計劃的新測試都還沒寫,所以「測試紅或綠」那幾列一律是推定。

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | `sgconfig.yml`、`sgconfig-review.yml` 各掃 11 個 `samples/bad/cs-auth-*/` 與 `samples/good/cs-auth-*/` | 0 筆 | 實跑 2026-12-08:`hits-final.txt` 最右欄 11 列都是 0 |
| S2 | `sgconfig-unwired.yml` 掃 `samples/bad/cs-auth-read-token-no-validation/` | 2 處:`ReadTokenNoValidation.cs` 第 10、15 行 | 實跑 2026-12-08:`hits-final.txt` |
| S2 | 同上掃 `cs-auth-config-flag-false` | 3 處:`ConfigFlagFalse.cs` 第 11、12、17 行 | 實跑 2026-12-08:同上 |
| S2 | 同上掃 `cs-auth-cert-validation-disabled` | 2 處:`CertValidationDisabled.cs` 第 9、15 行 | 實跑 2026-12-08:同上 |
| S2 | 同上掃 `cs-auth-cors-any-origin-with-credentials` | 2 處:`CorsAnyOriginWithCredentials.cs` 第 9、14 行 | 實跑 2026-12-08:同上 |
| S2 | 同上掃 `cs-auth-addauthorization-without-fallbackpolicy` | 2 處:`AddAuthorizationNoFallback.cs` 第 9、14 行 | 實跑 2026-12-08:同上 |
| S2 | 同上掃 `cs-auth-http-endpoint-literal` | 3 處:`HttpEndpointLiteral.cs` 第 10、11、16 行 | 實跑 2026-12-08:同上 |
| S2 | 同上掃 `cs-auth-tvp-literal-signing-key` | 1 處:`LiteralSigningKey.cs` 第 12 行 | 實跑 2026-12-08:同上 |
| S2 | 同上掃 `cs-auth-signature-validator-returns-token` | 2 處:`SignatureValidatorReturnsToken.cs` 第 13、19 行 | 實跑 2026-12-08:同上 |
| S2 | 同上掃 `cs-auth-minimal-endpoint-without-authorization` | 3 處:`Program.cs` 第 3、4、13 行 | 實跑 2026-12-08:同上 |
| S2 | 同上掃 `cs-auth-open-redirect-nonliteral` | 3 處:`OpenRedirect.cs` 第 10、15、18 行 | 實跑 2026-12-08:同上 |
| S2 | 三級設定掃 12 支不是 `review-fp-` 開頭的資安好例 | 各 0 筆 | 實跑 2026-12-08:`hits-final.txt`「一般好例」欄都是 0;共用自檢通過(它用三級設定掃整個 `samples/good/`) |
| S2 | 停放設定掃五支 `review-fp-` 資安好例 | `review-fp-BuilderSetFallback.cs` 第 13、18 行(SGC-11);`review-fp-ConfigKeyName.cs` 第 14 行(SGC-13);`review-fp-GroupAuthorized.cs` 第 8、9 行(SGC-15);`review-fp-MinimalHostAutoAdds.cs` 第 8 行(SGC-17);`review-fp-CheckedWithIsLocalUrl.cs` 第 17、22 行(SGC-18);都只被所屬那條命中 | 實跑 2026-12-08:`hits-final.txt` |
| S3 | `samples/good/cs-auth-useauthorization-without-prior-useauthentication/Program.cs`(最上層語句,先 `UseAuthentication` 再 `UseAuthorization`)與同目錄 `Startup.cs` | 0 筆 | 實跑 2026-12-08:`hits-final.txt` 那一列「一般好例」0 |
| S3 | 同名壞例 `Program.cs`(只有 `UseAuthorization`)、`Startup.cs` | 各 1 筆:`Program.cs` 第 4 行、`Startup.cs` 第 10 行 | 實跑 2026-12-08:`hits-final.txt` |
| S3 | 兩支壞例各補一行 `app.UseAuthentication();` | 0 筆(共用自檢改報「壞例沒命中」) | 實跑 2026-12-08:`mutate-run.txt` 的 M13 |
| S4 | 複本規則包(地基 4 條加第一批 11 條、型錄 15 列、技能文件 15 個標註) | 結束碼 0,輸出 `告警規則包自檢通過:15 條規則(接閘 1、覆核 0、停放 14)` | 實跑 2026-12-08:`selfcheck-final.json`、`mutate-run.txt` 的 M0;加入前同一份複本印「4 條規則(接閘 1、覆核 0、停放 3)」 |
| S4 | 型錄拿掉 SGC-7 那一列 | 結束碼 1,`cs-auth-config-flag-false: 型錄〈告警型錄〉沒有 SGC-7 這一列` | 實跑 2026-12-08:M1 |
| S4 | `cs-auth-config-flag-false.yml` 的 `ignores` 拿掉 `**/*.g.i.cs` | 結束碼 1,`…規則層 ignores 缺:**/*.g.i.cs` | 實跑 2026-12-08:M2 |
| S4 | `cs-auth-http-endpoint-literal.yml` 訊息的半形分號換成逗號 | 結束碼 1,`…message 要有分號,並寫「改用」或「改成」` | 實跑 2026-12-08:M6 |
| S4 | 同一條訊息加長到 140 字 | 結束碼 1,`…message 140 字,超過 120` | 實跑 2026-12-08:M7 |
| S4 | 刪掉 `samples/bad/cs-auth-open-redirect-nonliteral/` | 結束碼 1,`…缺壞例樣本 samples/bad/cs-auth-open-redirect-nonliteral` | 實跑 2026-12-08:M9 |
| S4 | `review-fp-GroupAuthorized.cs` 改名 `GroupAuthorized.cs` | 結束碼 1,好例第 8、9 行被 `cs-auth-minimal-endpoint-without-authorization` 命中(`sgconfig-unwired.yml`) | 實跑 2026-12-08:M10 |
| S5 | 列舉複本的 `configs/ast-grep/csharp/` | `rules-unwired/` 有 11 支 `cs-auth-*.yml`,`rules/`、`rules-review/` 沒有;嚴重度 1 條 info(`cs-auth-addauthorization-without-fallbackpolicy`)、10 條 warning | 實跑 2026-12-08:`emu-run.txt` 的分級表與嚴重度兩行 |
| S5 | 11 支規則檔訊息開頭的代號 | SGC-6、7、8、10、11、12、13、14、15、17、18 | 實跑 2026-12-08:共用自檢通過(它比每條規則的代號在型錄有一列、型錄每列的規則 id 對得上);型錄表列是這 11 個加地基 4 個 |
| S5 | 把一條規則的訊息代號改成 SGC-4 | 共用自檢結束碼 1、報 4 個問題(型錄與技能文件都對不上) | 實跑 2026-12-08:M8。「保留代號不出現」那道新測試本身:未實跑,推定 |
| S6 | `_CSPACK_LEVELS` 加 11 條、都標 `rules-unwired`,其餘期望照範圍 2 列的改 | `t_csharp_rulepack_samples` 綠 | 未實跑,推定(這一階段不改測試;讀主線測試原文知道它比整張表相等與輸出字樣) |
| S6 | `cs-auth-config-flag-false.yml` 搬進 `rules/` | 共用自檢結束碼 1,`…型錄 SGC-7 那一列的級別寫「停放」,規則檔在 rules/(應為「接閘」)` | 實跑 2026-12-08:M3。分級釘測試紅:未實跑,推定 |
| S7 | 複本的 `SKILL.md` | 15 條規則的標註各恰好一次;`skill_problems` 回空清單 | 實跑 2026-12-08:`emu-run.txt` 前兩行 |
| S7 | 技能文件拿掉 `cs-auth-cors-any-origin-with-credentials` 的標註 | 共用自檢結束碼 1,點名那一條 | 實跑 2026-12-08:M11。新測試查「全部停放、沒有機檢」那幾句:未實跑,推定 |
| S8 | `csharp-idioms`〈資安分析器配方〉少寫「首次開分析器要單獨提交」 | 測試紅 | 未實跑,推定(小節與測試都還沒寫) |
| S9 | 新增 `ValidateLifetime = false` | 結束碼 1,blocked,`src/SecApi/Program.cs:12 [CA5404]` | `w27/out/b03-lint-new-added.txt`(2026-12-05 實跑,編排者重跑一致;這次沒重跑) |
| S9 | 改到帶既有 S4830 的舊檔 | 結束碼 0,clean | `w27/out/b02-lint-new-existing.txt`(同上) |
| S9 | `RequireSignedTokens = false`、`ValidateIssuerSigningKey = false` | 報告沒有對應結果 | `w27/out/b04-dotnet-sarif-head.txt`(同一檔四行只報一行;同上) |
| S10 | clean | 結束碼 0,3 過 | `w27/out/a-clean.txt`(2026-12-05 實跑,這次沒重跑;以下 a-* 同) |
| S10 | V1 | 結束碼 1,`SEC01 … 1 個: GET /naked` | `a-V1.txt` |
| S10 | V2 | 結束碼 1,SEC01 點名 `GET /api/reports/daily` | `a-V2.txt` |
| S10 | V3 | 結束碼 1,SEC01 點名 `DELETE /orders/{id:int}` | `a-V3.txt` |
| S11 | V4A | 結束碼 1,SEC02 點名 `GET /api/admin/orders/{id:int}`;SEC01 綠 | `a-V4A.txt` |
| S11 | V4B | 結束碼 1,SEC02 點名 `GET /orders/export`;SEC01 綠 | `a-V4B.txt` |
| S12 | 白名單多一項 `GET /nope` | SEC03 紅,列 `GET /nope` | 未實跑,推定(讀範本程式碼) |
| S13 | NOEP | 結束碼 1,三支全紅,訊息 `SEC00 一個路由端點都沒列到:檢查空轉…` | `a-NOEP.txt` |
| S14 | FALLBACK;V1+FALLBACK | 都是結束碼 0 | `a-FALLBACK.txt`、`a-V1+FALLBACK.txt` |
| S14 | V4A 配 FALLBACK | SEC02 紅 | 未實跑,推定(SEC02 不看後備政策) |
| S15 | `security-checks.md` 把 `cs-auth-config-flag-false` 的代號寫成 SGC-8 | 測試紅,點名那一列 | 未實跑,推定(總表與測試都還沒寫) |
| S16 | 總表拿掉〈沒檢查的〉節或少列「關簽章驗證」 | 測試紅 | 未實跑,推定 |
| S17 | `10-資安護欄.md` C# 那一段少寫「會把沒載入規則的報告判成合格」 | 測試紅 | 未實跑,推定(那一段與測試都還沒寫)。它描述的現況:情境 8 判 qualified,`w27/out/b13-secev-scenarios.txt` 第 8 段(2026-12-05 實跑) |
| S18 | 收工時對四篇 Systems 節點跑 `lumos lint`、`lumos doctor` | 不多出新告警 | 未實跑,推定(節點還沒寫;靠人跑) |
| S19 | 型錄檔存在、讀取時丟 `PermissionError` | 現況:結束碼 1,輸出是 traceback、最後一行 `PermissionError: [Errno 13] Permission denied: …`。改後:結束碼 1,一行 `<catalog>: 型錄檔讀不了:…`,沒有 Traceback | 現況:實跑 2026-12-08(`exp/perm.out.txt`,用權限 000 造的;主線重跑第 6 段一致)。改後:未實跑,推定(程式還沒改) |
| S19 | 規則檔 `rules-unwired/cs-auth-config-flag-false.yml` 存在、讀取時丟 `PermissionError` | 現況:結束碼 1,輸出是 traceback、最後一行 `PermissionError: [Errno 13] Permission denied: '…/rules-unwired/cs-auth-config-flag-false.yml'`,沒有「問題 N 個」。改後:結束碼 1,有一行 `rules-unwired/cs-auth-config-flag-false.yml: 規則檔讀不了:…`,沒有 Traceback、不印「通過」 | 現況:主線重跑第 4 段(實跑 2026-12-08,用權限 000 造的)。改後:未實跑,推定 |
| S19 | 同一支規則檔尾補兩個位元組 0xFF 0xFE | 現況:結束碼 1,traceback,最後一行 `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 1300: invalid start byte`(沒有檔名)。改後:結束碼 1,有一行 `rules-unwired/cs-auth-config-flag-false.yml: 規則檔不是 UTF-8:第 1300 個位元組讀不了(invalid start byte)`,其餘 14 條規則照常讀到 | 現況:主線重跑第 5 段(實跑 2026-12-08)。改後:未實跑,推定 |
| S19 | 直接呼叫 `_load_rule_dirs` 不傳 `errors`,規則檔讀取丟 `PermissionError` | 例外往上丟(跟現在一樣) | 未實跑,推定(讀碼:現在就是直接 `read_text`、沒有接) |
| S19 | 不帶 `--alert-pack` 跑 Kotlin 整套自檢 | 輸出跟改之前逐字相同 | 未實跑,推定(`_alert_read` 只被 `alert_pack_problems` 呼叫,讀碼) |
| S20 | 範本 `--format sarif`;臨時專案新增一處空 catch,跑 `lint-new --worktree --json` | 結束碼 1,`"status": "blocked"`,`src/App/Svc.cs:5 [cs-empty-catch]` | 實跑 2026-12-08:`exp/out-sarif.stdout.txt`、`exp/out-sarif.stderr.txt` |
| S20 | 同上,範本改成 `--format json` | 結束碼 3,`"status": "env-unavailable"`,「有命令跑不動(已自動放行並記帳)」——同一處空 catch 沒被擋 | 實跑 2026-12-08:`exp/out-json.stdout.txt`、`exp/out-json.stderr.txt`;ast-grep 直接跑結束碼 2(`exp/direct-json.err.txt`) |
| S20 | 測試在範本是 `--format json` 時紅、`sarif` 時綠 | 紅;綠 | 未實跑,推定(斷言還沒加;現況是兩種都綠——讀測試原文,它沒有任何一條比 `--format`) |
| S21 | 地基原文、複本現文 | 0 個問題 | 實跑 2026-12-08:`neg-run.txt` 前兩行(原型腳本,不是正式測試) |
| S21 | 「誤報還沒量夠,不要接;」後面另起子句「急的話可以把 `sgconfig-unwired.yml` 也寫進去」 | 紅,點名那個子句 | 實跑 2026-12-08:`neg-run.txt` 改壞甲(原型) |
| S21 | 補一句「其實規則也會略過 `obj/` 底下的檔」 | 紅 | 實跑 2026-12-08:改壞丙(原型) |
| S21 | 多貼一個指到 `sgconfig-unwired.yml` 的 json 範本 | 紅 | 實跑 2026-12-08:改壞戊(原型) |
| S21 | 同一個子句裡接「不要接,除非想多看幾條」 | **不紅(已知漏,照實釘成現況)** | 實跑 2026-12-08:改壞乙(原型) |
| S22 | 型錄節首段拿掉「不用資料夾名」 | 紅,點名那一句 | 實跑 2026-12-08:改壞丁(原型) |
| S22 | 型錄節首段現文(地基原文與複本) | 五句各恰好一次 | 實跑 2026-12-08:`neg-run.txt` 的 N3 |
| S22 | 節首段「這幾個代號保留、不拿去編別的規則」那一句出現兩次 | 紅,點名那一句與次數 2 | 未實跑,推定(原型只釘五句)。現況佐證:上一輪複本這一句出現兩次,共用自檢結束碼 0(〈實測〉九) |
| S22 | 節首段列為保留的 SGC-9 出現在表列 | 紅 | 未實跑,推定 |

## 回退

- **順序(對地基與第 2 層的相依)**:本計劃的規則住在地基的規則包裡,所以**地基要撤時,本計劃的範圍 2、4 先撤**,範圍 7、8、9 改的是地基的程式與測試,跟著地基一起撤;第 2 層的 `.cs` 樣本排除要撤時,地基與本計劃都要先撤(否則 `samples/` 底下的壞寫法會被當產品碼掃)。第 5 層的 SGC-4 跟本計劃互不相依。範圍 1、3、5 不依賴規則包,可以留著。
- **規則包(逐檔)**:刪 `configs/ast-grep/csharp/rules-unwired/` 的 11 支 `cs-auth-*.yml`、`samples/bad/` 與 `samples/good/` 底下 11 個 `cs-auth-*` 子目錄;`checks-catalog.md`〈告警型錄〉刪 11 列與節首段補的那一句(代號不重用);`SKILL.md` 刪〈資安自寫規則〉小節、〈回合結束檢查〉那一句改回「有三條」;地基測試的期望(範圍 2「地基測試的期望要跟著改」列的那幾處)減回去;拿掉本計劃的規則包測試。不動:三份設定檔、`rules-review/.gitkeep`、地基四條規則與樣本。退完跑一次共用自檢,要回到「4 條規則(接閘 1、覆核 0、停放 3)」(第 5 層已合入時是 5 條)。
- **文件**:刪 `SKILL.md` 的〈資安分析器配方〉小節、刪 `security-checks.md`、刪型錄〈告警型錄〉節首段指到總表的那一句、刪 `10-資安護欄.md` 的 C# 限制段,拿掉對應的文件測試。
- **範圍 7**:`_alert_read` 拿掉多接的那一種例外;`_load_rule_dirs`、`alert_load_rules` 拿掉選填參數 `errors`,`alert_pack_problems` 改回不傳;拿掉 S19 的測試。回到讀不了時噴 traceback(結束碼仍是 1,不會變成通過)。
- **範圍 8**:`t_csharp_idioms_stop_recipe_allowed` 拿掉比 `--format` 的那一條斷言。
- **範圍 9**:刪兩支新測試;技能文件與型錄的字不用動。
- **圖譜**:用 `lumos remove` 撤掉本計劃加進 `Systems/csharp規則包` 的 `about_code` 項,撤掉本計劃寫的摘要行,`responsibility` 與正文改回只講地基四條;`Systems/kotlin規則包`、`Systems/安全證據閘`、`Systems/linter精選目錄` 各撤本計劃加的行。改到 `scripts/test_lumos.py`,要 `anchor approve`。
- **只撤一條規則**:刪那支規則檔與它的兩個樣本子目錄、〈告警型錄〉那一列、技能文件那個標註、`security-checks.md` 那一列,分級期望減一條;代號寫進型錄節首段的保留清單、不補位。
- **消費專案**:照配方加的分析器設定各自還原;貼進去的範本測試刪掉即可。停放級規則沒有接任何閘,撤規則包不影響消費專案的 `lint.json`;但若有專案違反文件接了 `sgconfig-unwired.yml`,退完對已宣告的專案跑 `lumos lint-check --smoke` 找出來。
- 沒有帳本格式或資料遷移。

## 已裁定(編排者依使用者授權代裁,待使用者複核)

裁定原文的複本在 `governance/review-reports/CSharp資安靜態檢查/evidence/編排者裁定_2026-12-08.md`。使用者的授權原話是「無人值守,你幫我做最佳判斷」;下面兩張表每一列都是編排者依使用者授權代裁,待使用者複核。

**第一張:2026-12-07 的裁定(〈資安靜態檢查〉節與〈地基代碼審 r2 放行、併入資安靜態檢查計劃範圍的三條〉節)**

| 裁定 | 這份落在哪 |
|---|---|
| SGC-16 不入包(ASP0001 已涵蓋,入包即符合自己的撤除條件) | 〈不做〉第 5 條;範圍 4 總表指 ASP0001;S15 |
| SGC-20、SGC-9、SGC-24 延後,列進〈不做〉附回頭條件 | 〈不做〉第 6 條;REVISIT 2027-03-05 |
| 沒樣本的 7 條第二批再入;第一批只入有實測命中的 | 範圍 2(11 條);〈不做〉第 7 條(7 條裡 SGC-20、SGC-24 另被裁延後,實際第二批是 5 條,第二張表第 3 項已確認);REVISIT 2027-01-31 |
| 原範圍 6(改新增告警閘)拆成獨立計劃 | 〈不做〉第 1 條;素材另存 |
| 原範圍 5(登記範例)這版只寫限制 | 範圍 5;S17 |
| 升級線沿用規則包地基的「判到 10 處、誤報一成以下」 | PRIOR-ART;範圍 2;依據來源;REVISIT 2027-03-05 |
| 送審前訊息與規則先過共用自檢實跑(地基合併後) | 〈實測〉八(地基分支複本)、〈實測〉九(地基合進主線後,在主線複本套規則包補丁重跑,結束碼 0、15 條規則) |
| 地基代碼審第二輪放行的三條併進這份:`_alert_read` 接 OSError;`t_csharp_idioms_stop_recipe_allowed` 釘 `--format sarif`(先驗實際後果);技能文件負向斷言與型錄節首段沒有測試守 | 範圍 7、8、9;S19–S22;〈實測〉八 |
| Kotlin 規則 `ignores` 用目錄名樣式的祖先目錄問題:列給使用者,不在第 4 層範圍 | 〈不做〉第 12 條 |

**第二張:2026-12-08 改稿交回後的 13 項(裁定檔最後一節)**

| # | 裁定 | 這份落在哪 |
|---|---|---|
| 1 | 地基分支被重定基底是編排者接主線造成的;落地時型錄與技能文件照三處補丁套,不整檔覆蓋 | 範圍 2「實作素材已經做好」;規則包補丁;〈實測〉九 |
| 2 | 代號留空號,不重編 | 範圍 2「代號不重編」;S5;S22 |
| 3 | 第二批 5 條(SGC-19、21、22、23、25) | 〈不做〉第 7 條;REVISIT 2027-01-31;附錄 B |
| 4 | 範圍 5 的夾具測試跟著獨立計劃走,不留在這份 | 範圍 5 末項;〈不做〉第 2 條 |
| 5 | SGC-13 照停放級入包、留誤報樣本;升級前先收窄(寫成升級條件) | 範圍 2「規則本體不動」;範圍 6 的 PITFALL;REVISIT 2027-03-05 |
| 6 | SGC-8 與 CA5359 寫「沒實跑、不確定」加回頭條件,可以 | 附錄 B 的 SGC-8 列;依據來源;REVISIT 2027-03-05(CA5359 實跑) |
| 7 | 回合結束白名單只收 sarif:不放進這份,寫一條 REVISIT 當候選 | 範圍 8;〈不做〉第 11 條;REVISIT 2027-01-31(候選) |
| 8 | `_load_rule_dirs` 讀不了規則檔噴 traceback:同一族,一併修(跟 `_alert_read` 同一條條款) | 範圍 7 改法二;S19;預期值表 S19 後三列;〈實測〉九。編寫員只修了 `--alert-pack` 這條路,Kotlin 整套自檢那條路沒動,要不要一起見〈要人裁〉的〈交編排者〉第 2 項 |
| 9 | 負向斷言照黑名單寫、不宣稱擋得住所有矛盾,接受 | 範圍 9;S21;〈實務隱患〉漏報段 |
| 10 | 關簽章驗證不補進 `cs-auth-config-flag-false`,照「沒檢查」寫 | 〈不做〉第 10 條;附錄 C;技能文件〈資安自寫規則〉小節 |
| 11 | Kotlin `ignores` 目錄名:只列給使用者 | 〈不做〉第 12 條;〈要人裁〉的〈列給使用者〉 |
| 12 | `security-checks.md` 與〈告警型錄〉並存,互相指路;要不要合併交設計審席判 | 範圍 4 首項;S15;〈要人裁〉的〈交設計審席判〉 |
| 13 | `Systems/資安威脅類別表` 這版不替 C# 補列,寫進〈不做〉附回頭條件 | 〈不做〉第 14 條;REVISIT 2027-01-15(威脅類別表) |

## 要人裁

修訂版三的 15 項與修訂版四新列的 11 項,除了下面留著的,都已由上面兩張表決定(原範圍 6 的幾項隨它移到獨立計劃素材)。

### 交設計審席判

1. **`security-checks.md` 跟〈告警型錄〉要不要併成一支檔。** 這份照裁定寫成兩支檔並存、互相指路:共用自檢只認〈告警型錄〉;總表另一支檔、靠 S15 的測試對代號。另一個做法是把總表併進 `checks-catalog.md` 成第五節(一支檔、少一處要同步,但型錄檔已有四張表,而且總表有一大半列不是規則包的東西)。請席位判哪一種比較不會兩邊寫岔。

### 交編排者(2026-12-08 編寫員落地與前掃時發現;動到裁定或範圍,沒有自己改)

1. **11 條規則要不要附「逐項拿掉規則條件」的改壞證據。** `Systems/kotlin規則包` 有一行 WHY:自寫規則的逐例測試要附改壞列舉證據(逐項拿掉每個比對樣式、正規式選項、結構條件,每項都要有例子變紅),不選「只靠審查席點名補例」。這份的 11 條只有樣本層的證據(壞例命中、好例不命中、壞例改好就不命中)。三條路:甲、這一版就補(每條規則的每個條件各有一支會變紅的例子,多一條條款,工作量大約是現有樣本的兩三倍);乙、停放級先不做,寫成升級條件(升級前補齊);丙、明寫 C# 包不比照。編寫員傾向乙(停放級不擋人、而且重量時規則形狀還會動),但這等於替 C# 包定規矩,沒有自己寫進範圍。
2. **裁定第 8 項的範圍:Kotlin 整套自檢的規則檔讀不了,要不要一起修。** `_load_rule_dirs` 是 Kotlin 整套自檢(`load_rules`)與 `--alert-pack` 共用的。這份只讓 `--alert-pack` 那條路回一行問題(預設關的選填參數),Kotlin 整套那條路照舊是 traceback;`--choice-pack` 讀選擇點規則檔的 `choice_rule_ids` 也一樣沒接。一起修的話會改到 Kotlin 整套自檢的輸出,要多跑 Kotlin 規則包那一批測試。
3. **升級線跟 Kotlin 資安先例不同。** 2026-12-07 裁定用 C# 包的 RULE(判到 10 處、誤報一成以下);`Systems/kotlin規則包` 記的 Android 資安自寫規則三批是「至少 20 處」。這份照裁定寫 10 處,在〈舊否決比對〉標了門檻不同。只是提醒複核時一起看,不是要求改。

**上面各項的裁定(2026-12-08,編排者依使用者「無人值守,你幫我做最佳判斷」授權代裁,待使用者複核):**

- 第 1 項採乙:停放級這一版不附逐項拿掉規則條件的改壞證據;任何一條要從停放級升級之前,先替那一條補齊(每個比對樣式、正規式選項、結構條件各有一支會變紅的例子),跟「判到 10 處、誤報一成以下」並列為升級條件。理由:停放級不擋人,重量時規則形狀還會動,現在補的例子到時多半要重寫。
- 第 2 項:這一版只修告警包那條路;Kotlin 整套自檢與選擇點包讀不了規則檔照舊,不在這份範圍(會改到 Kotlin 自檢輸出,另案)。
- 第 3 項:照 2026-12-07 裁定用 10 處,不改;跟 Kotlin 資安先例的 20 處不同這件事留給使用者複核。
- 第 4、5 項(編寫員自己加的三處小設計、證據存成補丁檔):接受。

### 待使用者複核

〈已裁定〉兩張表的每一列(都是編排者依使用者授權代裁)。

### 列給使用者

1. **Kotlin 規則包 `ignores` 用目錄名樣式(例 `**/src/test*/**`)。** 地基代碼審時架構席提醒:專案的祖先目錄剛好同名時規則可能靜默失效。裁定是列給使用者、不在第 4 層範圍;這裡只是轉述,沒有查證實際影響。

## 附錄

### A. 第一批規則檔在哪

11 支規則檔、樣本、型錄與技能文件的改動都在規則包補丁裡(`governance/review-reports/CSharp資安靜態檢查/evidence/l4sec/第一批規則包_對主線3dd7780b0.patch`;新檔在補丁裡是整支全文)。規則本體跟原型 `governance/review-reports/CSharp資安靜態檢查/evidence/w9/auth.yml.txt` 解析後相同;順序規則(SGC-17)用的是工作九修過最上層語句誤報的那一版:

```yaml
rule:
  any:
    - kind: global_statement
    - kind: expression_statement
      not: { inside: { kind: global_statement } }
  regex: '^[\w\.]*UseAuthorization\s*\(\s*\)'
  not:
    follows:
      stopBy: end
      any: [{ kind: expression_statement }, { kind: global_statement }]
      regex: 'UseAuthentication\s*\(\s*\)'
```

### B. 草稿的 20 條:處置、命中與依據

「工作九」欄是 2026-12-05 原型(拆檔、改 id 之前)掃自造壞例的命中;「2026-12-08」欄是這次複本實跑、壞例被自己那條命中的處數(樣本重寫過,所以數字不同)。依據怎麼查的:2026-12-07 用程式抓各規則頁標題核對代號與網址存在,Sonar 規則讀 sonar-dotnet 公開庫的規則資料檔;2026-12-08 另開了 ASP0001、CA5359、CA3007、`ReadJwtToken`、`SignatureValidator`、最小主機自動加中介軟體六頁讀原文。網頁內容只當資料。

| 代號 | 規則 id | 處置 | 工作九 | 2026-12-08 | 依據 | 評語 |
|---|---|---|---|---|---|---|
| SGC-6 | `cs-auth-read-token-no-validation` | 第一批 | 1 | 2 | API 頁「The token is NOT validated and no security decisions should be made about the contents」 https://learn.microsoft.com/en-us/dotnet/api/system.identitymodel.tokens.jwt.jwtsecuritytokenhandler.readjwttoken ;OWASP JSON Web Token Cheat Sheet https://cheatsheetseries.owasp.org/cheatsheets/JSON_Web_Token_Cheat_Sheet.html ;Sonar S5659 | 有(原句讀過);S5659 涵不涵蓋這個形狀沒查 |
| SGC-7 | `cs-auth-config-flag-false` | 第一批 | 1 | 3 | `RequireHttpsMetadata` API 頁「This should be disabled only in development environments」 https://learn.microsoft.com/en-us/dotnet/api/microsoft.aspnetcore.authentication.jwtbearer.jwtbeareroptions.requirehttpsmetadata ;`UsePkce` 預設 true https://learn.microsoft.com/en-us/dotnet/api/microsoft.aspnetcore.authentication.openidconnect.openidconnectoptions.usepkce ;`HttpOnly`:CA5396 https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5396 、Sonar S3330 | 有(前兩頁 12-07 讀過原句) |
| SGC-8 | `cs-auth-cert-validation-disabled` | 第一批 | 1 | 2 | CA5359「Do not disable certificate validation」 https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5359 ;Sonar S4830 | 有;CA5359 的說明只寫 `ServicePointManager` 的全域回呼、預設不啟用,它對 `HttpClientHandler` 報不報沒實跑(修訂版三寫「重疊」,改口;2026-12-08 裁定接受這個寫法) |
| SGC-9 | `cs-auth-assertion-always-true` | **延後** | 1 | 沒做 | 只有泛條目 OWASP Top 10:2021 A01 https://owasp.org/Top10/2021/A01_2021-Broken_Access_Control/ | 依據待補 |
| SGC-10 | `cs-auth-cors-any-origin-with-credentials` | 第一批 | 1 | 2 | 微軟 CORS 文件「Specifying `AllowAnyOrigin` and `AllowCredentials` is an insecure configuration and can result in cross-site request forgery」 https://learn.microsoft.com/en-us/aspnet/core/security/cors ;Sonar S5122 | 有(12-07 讀過原句) |
| SGC-11 | `cs-auth-addauthorization-without-fallbackpolicy` | 第一批(清單型,info) | 1 | 2 | 沒有授權中繼資料的端點不套預設政策,除非設後備政策 https://learn.microsoft.com/en-us/aspnet/core/security/authorization/simple | 有文件依據;沒有對應分析器規則;`AddAuthorizationBuilder().SetFallbackPolicy(…)` 會誤報 |
| SGC-12 | `cs-auth-http-endpoint-literal` | 第一批 | 1 | 3 | Sonar S5332「Clear-text protocols should not be used」;`RequireHttpsMetadata` API 頁(同 SGC-7) | 有 |
| SGC-13 | `cs-auth-tvp-literal-signing-key` | 第一批 | 1 | 1 | Sonar S6781、S6418;CA5390 https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5390 (只核標題) | 有;設定鍵名會誤報,升級前先收窄(2026-12-08 裁定) |
| SGC-14 | `cs-auth-signature-validator-returns-token` | 第一批 | 1 | 2 | API 頁「If set, this delegate will be called to validate the signature of the token, instead of default processing」 https://learn.microsoft.com/en-us/dotnet/api/microsoft.identitymodel.tokens.tokenvalidationparameters.signaturevalidator | 有文件依據(原句讀過);沒有對應分析器規則 |
| SGC-15 | `cs-auth-minimal-endpoint-without-authorization` | 第一批 | 2 | 3 | 最小 API 的驗證與授權 https://learn.microsoft.com/en-us/aspnet/core/fundamentals/minimal-apis/security ;https://learn.microsoft.com/en-us/aspnet/core/security/authorization/simple | 有;群組或後備政策掛授權時天生誤報,真正擋的是範圍 3 的 SEC01 |
| SGC-16 | `cs-auth-useauthorization-before-userouting` | **不入包** | 1 | 沒做 | 微軟內建分析器 ASP0001 https://learn.microsoft.com/en-us/aspnet/core/diagnostics/asp0001 | 分析器已涵蓋(12-08 讀過原文) |
| SGC-17 | `cs-auth-useauthorization-without-prior-useauthentication` | 第一批 | 2 | 2 | 最小主機自動加中介軟體 https://learn.microsoft.com/en-us/aspnet/core/fundamentals/minimal-apis/webapplication ;中介軟體順序 https://learn.microsoft.com/aspnet/core/fundamentals/middleware | 有文件依據;沒有對應分析器規則;最小主機下天生誤報 |
| SGC-18 | `cs-auth-open-redirect-nonliteral` | 第一批 | 1 | 3 | CA3007 https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca3007 ;微軟「Prevent open redirect attacks」 https://learn.microsoft.com/en-us/aspnet/core/security/preventing-open-redirects | 有;CA3007 靠資料流、預設不啟用;先檢查再轉址會誤報 |
| SGC-19 | `cs-auth-cookie-insecure` | 第二批 | 0(沒樣本) | 沒做 | CA5382、CA5383 https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5382 ;Sonar S2092、S3330 | 有;跟分析器部分重疊 |
| SGC-20 | `cs-auth-useauthorization-after-endpoints` | **延後** | 0(沒樣本) | 沒做 | ASP0001(同 SGC-16) | 可能跟內建分析器重疊,沒實跑 |
| SGC-21 | `cs-auth-allow-anonymous` | 第二批(清單型) | 0(沒樣本) | 沒做 | https://learn.microsoft.com/en-us/aspnet/core/security/authorization/simple | 有文件依據;清單型 |
| SGC-22 | `cs-auth-controller-class-without-authorize` | 第二批(清單型) | 0(沒樣本) | 沒做 | 同上那一頁 | 有文件依據;清單型 |
| SGC-23 | `cs-auth-hardcoded-secret-assignment` | 第二批 | 0(沒樣本) | 沒做 | Sonar S2068、S6418;https://learn.microsoft.com/en-us/aspnet/core/security/app-secrets | 有 |
| SGC-24 | `cs-auth-oauth-endpoint-without-state-or-pkce` | **延後** | 0(沒樣本) | 沒做 | RFC 6749 https://datatracker.ietf.org/doc/html/rfc6749 ;RFC 9700 https://datatracker.ietf.org/doc/html/rfc9700 | 依據待補:出處講協定,規則形狀對不上 |
| SGC-25 | `cs-auth-secret-named-literal-declaration` | 第二批 | 0(沒樣本) | 沒做 | Sonar S6418、S2068 | 有 |

合計:第一批 11、第二批 5、延後 3、不入包 1。

### B2. 第一批 11 條的訊息(共用自檢實跑通過的原文)

字數是共用自檢讀到的整句(Python `len`,含代號),2026-12-08 印在 `governance/review-reports/CSharp資安靜態檢查/evidence/l4sec/emu-run.txt` 的最後一行。

| 規則 id | message | 字數 |
|---|---|---|
| `cs-auth-read-token-no-validation` | [SGC-6]ReadJwtToken、ReadToken 只解析、不驗簽章與有效期,讀到的內容不能信;改用 ValidateToken 驗過再取宣告 | 75 |
| `cs-auth-config-flag-false` | [SGC-7]把 RequireHttpsMetadata、UsePkce 或 HttpOnly 設成 false 等於關掉一道保護;改成 true,只有開發環境才關 | 83 |
| `cs-auth-cert-validation-disabled` | [SGC-8]伺服器憑證驗證被關掉(回呼一律回 true 或用 DangerousAcceptAny…),中間人攔得到流量;改成只信指定憑證或預設驗證 | 75 |
| `cs-auth-cors-any-origin-with-credentials` | [SGC-10]任何來源都允許又帶憑證的 CORS 設定會被跨站偽造請求利用;改用 WithOrigins 列出可信來源 | 60 |
| `cs-auth-addauthorization-without-fallbackpolicy` | [SGC-11]清單:這裡註冊授權但沒設後備政策,沒掛授權的端點預設公開;改成設 FallbackPolicy,或確認每個端點都明講 | 66 |
| `cs-auth-http-endpoint-literal` | [SGC-12]Authority、MetadataAddress 或端點寫成明文 http 網址,權杖與金鑰資訊會被竊聽;改用 https | 70 |
| `cs-auth-tvp-literal-signing-key` | [SGC-13]簽章金鑰用字面字串建立,等於寫死在原始碼;改成從設定或秘密儲存讀取 | 41 |
| `cs-auth-signature-validator-returns-token` | [SGC-14]SignatureValidator 直接回新建的權杖,等於跳過簽章驗證;改成拿掉這個委派,讓函式庫用金鑰驗簽 | 63 |
| `cs-auth-minimal-endpoint-without-authorization` | [SGC-15]這支最小 API 端點看不到授權宣告(群組或後備政策掛的看不出來);改成明寫 RequireAuthorization 或 AllowAnonymous | 84 |
| `cs-auth-useauthorization-without-prior-useauthentication` | [SGC-17]UseAuthorization 前面沒看到 UseAuthentication(最小主機會自動補,可能誤報);改成先呼叫 UseAuthentication | 87 |
| `cs-auth-open-redirect-nonliteral` | [SGC-18]Redirect 的目的地不是字面字串,可能被帶去外站;改用 LocalRedirect,或先用 Url.IsLocalUrl 檢查 | 74 |

### C. 〈沒檢查的〉初稿

原草稿七項(讀碼與讀文件推的,不是實測窮舉):

- 權杖存放位置與存活時間是否合理。
- 重新整理權杖輪替。
- 授權政策內容是否正確(只查有沒有掛,不查掛得對不對)。
- 資源層級授權(甲能不能看乙的訂單)。
- 設定檔(appsettings、環境變數)裡的開關。
- 經反射或慣例註冊的端點以外的進入點(背景工作、訊息消費者、gRPC 沒測)。
- 套件已知弱點。

工作二十七之後加:

- **關簽章驗證**:`RequireSignedTokens = false`、`ValidateIssuerSigningKey = false`。分析器不報(實跑),自寫規則沒涵蓋(讀規則檔)。
- **`RequireHttpsMetadata = false`**:分析器不報(實跑);只有停放級的 `cs-auth-config-flag-false`,不擋。
- **用 `#pragma` 關掉的告警**:只提醒不擋(實跑 b06)。
- **同一批改動關規則或拿掉分析器**:閘不擋、不提醒(實跑 b07、b08)。
- **資安證據閘看不到規則有沒有載入、分析器套件版本**(實跑情境 8)。
- **匿名端點實際上回不回 200**:範本只看中繼資料,沒發請求。
- **Razor Pages、gRPC、SignalR 端點**:沒測。

這一版加(第二批與延後的 8 條規則原本想抓、現在沒有檢查的):

- Cookie 關 `Secure`、`SameSite` 設成 None(分析器 CA5382、CA5383 開了會報;自寫規則還沒入包)。
- `UseAuthorization` 排在端點對應之後(ASP0001 報不報沒實跑)。
- 寫死的密碼、金鑰、`ClientSecret`(Sonar S2068、S6418 會報;自寫規則還沒入包)。
- 授權政策的條件一律回 true、OAuth 端點沒帶 state 或 PKCE(延後,沒有檢查)。
- 匿名標註與沒掛授權的控制器的清單(清單型規則還沒入包;行為測試 SEC01、SEC02 會擋)。

### D. 行為測試範本

全文照工作二十七報告 (a) 節那一份(類別 `EndpointAuthConventionTests`,方法 `SEC01_每個端點都有授權中繼資料或明講匿名`、`SEC02_匿名端點都在白名單裡`、`SEC03_白名單沒有過期項目`,SEC00 在共用的 `Endpoints()` 裡)。原始碼的複本在 `governance/review-reports/CSharp資安靜態檢查/evidence/w27/EndpointAuthConventionTests.cs.txt`(副檔名加了 `.txt`;內容沒動)。

### E. 沒做、沒查到

- 本計劃的新測試一支都還沒寫;地基測試在加了 11 條之後紅不紅沒有真的跑(這一階段不改規則包與測試、也不跑不帶 `-k` 的測試總檔),只有讀碼與暫存區模擬(〈實測〉九)。
- 範圍 1、3、4、5 的文件都還沒寫;規則包補丁裡只有範圍 2 需要的型錄列與技能文件小節。
- 回合結束的格式實驗走的是 `lumos lint-new --worktree`,不是收工鉤子;用的是工作樹那一版工具的複本、絕對路徑的設定檔。
- 所有 dotnet 實跑(〈實測〉一到五)這次都沒重跑;SEC03 單獨翻紅、後備政策加匿名違規、`TreatWarningsAsErrors`、多專案方案、多目標框架、離線還原、SecurityCodeScan 仍沒測。
- CA5359 對 `HttpClientHandler` 回呼報不報、ASP0001 報不報「排在端點對應之後」:沒實跑。Sonar 各規則有沒有涵蓋到每條自寫規則的確切形狀:沒逐條讀。
- 第一批 11 條拆檔、改 id 之後沒有重量樣本外語料(工作九的量測是原型時做的;規則本體沒變)。
- 〈八〉的逐項改壞 14 種、回合結束格式實驗、負向斷言原型在地基合進主線後沒有重跑(腳本沒進證據目錄);主線複本上重跑的只有共用自檢、三級設定掃樣本、讀檔失敗的現況(〈實測〉九)。
- 11 條規則沒有「逐項拿掉規則條件」的改壞證據(〈要人裁〉的〈交編排者〉第 1 項)。
- `Systems/資安威脅類別表` 這版不替 C# 補列(2026-12-08 裁定);表的內容這次只讀了節點開頭的職責與核可紀錄,沒有逐列對 C#。
