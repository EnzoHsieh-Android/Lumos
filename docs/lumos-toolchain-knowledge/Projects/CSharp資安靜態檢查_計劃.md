---
type: project
status: doing
created: 2026-12-05
updated: 2026-12-08
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/csharp規則包
  - Systems/kotlin規則包
  - Systems/安全證據閘
  - Systems/linter精選目錄
  - Systems/回合結束寫法檢查
related:
  - "[[Projects/CSharp後端平移總路線_計劃]]"
  - "[[Projects/CSharp規則包地基與回合結束檢查_計劃]]"
  - "[[Projects/Android資安與崩潰靜態檢查補齊_計劃]]"
  - "[[Projects/Android資安靜態檢查補齊第二批_計劃]]"
  - "[[Projects/CSharp誠實層_沒檢查要講_計劃]]"
  - "[[Projects/CSharp檢查閘真的擋_計劃]]"
  - "[[Projects/安全主張驗收閘_計劃]]"
  - "[[Projects/規則包覆核兩級接新增告警閘_計劃]]"
decisions:
  - content: C# 的資安審查可以用既有的第三方掃描工具提供事實佐證,不受第三方工具禁令;翻掉本篇〈不做〉裡不做相依套件弱點掃描與秘密掃描那一句。使用者 2026-12-08 原話:「C#的資安審查應該充分嚴謹，有既有的工具可以掃描、提供事實佐證，這邊不受第三方工具禁令」(由另一個會談轉述,使用者在編排者會談確認:「資安部分是我的意思」)。同日補充:「gitleaks要錢嗎？  免費就可以裝，新公司我還不確定情況，3先只提醒」(gitleaks 可裝;公司有沒有 GitHub Advanced Security 授權未定;套件弱點公告先只提醒不讓建置失敗)、「我們可以先接污點分析工具然後在公開的repo測試，之後如果沒有授權這段頂多不跑」(CodeQL 要接,沒授權的專案不跑)、「照建議」(照編排者的建議拆三份:文件與範本、秘密掃描與套件弱點接進推送前、修資安證據閘覆蓋證明沒綁工具)。落地在 [[Projects/CSharp資安第三方掃描_計劃]]。
    id: d1
    context: 這一版 C# 資安只做了看程式寫法的分析器與停放級自寫規則;相依套件弱點與秘密掃描寫明不做;業界頻傳個資外洩事件
    why_chosen: 使用者裁定資安要充分嚴謹、用現成工具的掃描結果當事實證據;自寫規則樣本外判讀 80 筆只有 4 筆真報,不足以單獨撐起資安審查
    decided: 2026-12-08
    valid: true
---
# CSharp資安靜態檢查_計劃(第 4 層之 2,修訂版八:設計審第三輪 23 條發現折入)

「地基計劃」在這份裡一律指 [[Projects/CSharp規則包地基與回合結束檢查_計劃]](第 4 層之 1)。它已實作、代碼審過,2026-12-08 經 PR #281 合進主線(合併提交 3dd7780b0);本計劃的分支 `csharp-l4-seccheck` 從那個提交開出。範圍 2、4、7、8、9 要落的地方(C# 告警規則包、共用自檢的 `--alert-pack`、型錄〈告警型錄〉、技能文件〈回合結束檢查〉、地基測試)現在都在主線,2026-12-08 逐句對過主線的程式與文件(〈實測〉九)。

「證據目錄」在這份裡一律指 `governance/review-reports/CSharp資安靜態檢查/evidence/`。先前幾次實跑的場地都在暫存區(會被清掉),審查要對照的輸出已複製進證據目錄;下面寫 `l4sec/…`、`w27/…`、`w30/…`、`w9/…` 的相對路徑都從證據目錄起算。證據目錄不放腳本:產生與驗證用的腳本沒有複製,它們做的判斷寫在〈實測〉各節;第一批規則的成品存成一份補丁 `governance/review-reports/CSharp資安靜態檢查/evidence/l4sec/第一批規則包_對主線3dd7780b0.patch`(下稱「規則包補丁」,在工具鏈根跑 `git apply -p2 <補丁>` 套得上主線 3dd7780b0,〈實測〉九)。設計審第一輪折入後(修訂版六)補丁換成 `governance/review-reports/CSharp資安靜態檢查/evidence/r1fold/第一批規則包_r1折入後_對主線3dd7780b0.patch`(〈實測〉十),第二輪折入後(修訂版七)再換成 `governance/review-reports/CSharp資安靜態檢查/evidence/r2fold/第一批規則包_r2折入後_對主線3dd7780b0.patch`(套法相同,〈實測〉十一),第三輪折入後(修訂版八)再換成 `governance/review-reports/CSharp資安靜態檢查/evidence/r3fold/第一批規則包_r3折入後_對主線3dd7780b0.patch`(套法相同,〈實測〉十二;跟 `r2fold/` 那一份只差四支規則檔頭的註解、SGC-12 的訊息與型錄四列,規則本體與樣本一個字沒動)——**現行的規則包補丁是 `r3fold/` 這一份**。`l4sec/`、`r1fold/`、`r2fold/` 那三份分別是第一、二、三輪送審時的版本,留著對照、不再用來落地。〈實測〉八、九提到的補丁是 `l4sec/` 那一份,〈實測〉十提到的是 `r1fold/` 那一份,〈實測〉十一提到的是 `r2fold/` 那一份,其他各節說「規則包補丁」「現行補丁」都指 `r3fold/` 這一份;第三輪折入的輸出都在證據目錄的 `r3fold/`。

## 摘要

- **機制 4 個,加三條地基代碼審放行時併過來的收尾:**
  1. 現成 Roslyn 分析器配方(SDK 內建資安規則全開,加 Sonar),經整專案命令接新增告警閘;這一版只寫文件(範圍 1)。它擋得住「不小心寫出壞寫法」,擋不住「同一批改動連檢查一起關掉」——後者拆成獨立計劃(〈不做〉)。
  2. **第一批 11 條**自寫 ast-grep 資安規則進地基的 C# 告警規則包,全部放停放級、不接閘(範圍 2)。規則檔、壞例好例、型錄列、技能文件的字都已在複本上做出來,共用自檢實跑通過(〈實測〉八)。設計審第一輪後 SGC-10 的規則本體改過(拿掉框架自己會擋的那一支、多認三種寫法),其餘 10 條的規則本體沒動、只補了已知漏與誤報的說明(〈實測〉十)。設計審第二輪再改兩條的規則本體(SGC-8 多認換行、SGC-10 多認鏈尾 `.Build()` 與萬用子網域那個方法)與三條的訊息(SGC-7、15、18),見〈實測〉十一。設計審第三輪沒有再動任何一條的規則本體,只改 SGC-12 的訊息、補四條(SGC-8、12、15、17)的已知漏、誤報與限制說明,見〈實測〉十二。
  3. 端點授權行為測試範本(新檔 `skills/csharp-idioms/test-templates.md`(新增) 的 T1 節),四支檢查:空轉防呆、沒掛授權、匿名白名單、白名單過期(範圍 3)。設計審第二輪後,端點的識別字多接控制器與動作名(傳統路由才分得出動作),識別字相同而有匿名端點的直接紅。
  4. 資安涵蓋總表:併進 `skills/csharp-idioms/checks-catalog.md` 成新的一節〈資安涵蓋〉,不另開檔(範圍 4;設計審第一輪後改);資安證據閘這一版**只寫限制、不出登記範例**(範圍 5)。
  5. 地基代碼審第二輪放行時併進來的三條(範圍 7、8、9):共用自檢讀檔失敗不要噴 traceback(型錄檔、技能文件,加 2026-12-08 裁定併進來的規則檔),設計審第一輪再併進「有規則檔卻讀不到規則名稱」也要報(第二輪換成「跟掃描工具實際載入的規則清單對」)、回合結束範本的 `--format sarif` 要有測試釘、技能文件與型錄節首段補負向斷言與整句釘。
- **這一版照 2026-12-07 編排者裁定改了什麼**(裁定原文複本 `governance/review-reports/CSharp資安靜態檢查/evidence/編排者裁定_2026-12-08.md` 的〈資安靜態檢查〉節;編排者依使用者授權代裁,待使用者複核;逐條在〈已裁定〉):
  - 草稿的 20 條分成四類:第一批 11 條入包;SGC-16 不入包(分析器 ASP0001 已涵蓋);SGC-9、SGC-20、SGC-24 延後;沒有樣本的另外 5 條(SGC-19、21、22、23、25)放第二批,補完樣本再入。
  - 原範圍 6(改新增告警閘:專案檔類改動也跑、比兩版規則生效集)整個移出,拆成獨立計劃;〈假合格的影響面〉那一大節也移出,另存成獨立計劃的素材。
  - 原範圍 5(資安證據閘的 C# 登記範例)縮成只寫限制。
  - 升級線改成跟規則包同一條:判到 10 處以上、誤報一成以下(不另立 20 處)。
- **改稿交回後 2026-12-08 編排者再裁 13 項**(同一份裁定檔最後一節;編排者依使用者授權代裁,待使用者複核;逐項在〈已裁定〉第二張表):代號留空號不重編;第二批是 5 條;範圍 5 的夾具測試跟獨立計劃走;SGC-13 照原樣停放入包、升級前先收窄;SGC-8 與 CA5359 的關係寫「沒實跑」;回合結束白名單只收 `sarif` 不放進這份、留一條回頭條件;規則檔讀不了噴 traceback 一併修(範圍 7);負向斷言當黑名單;關簽章驗證照「沒檢查」寫;`security-checks.md` 與〈告警型錄〉並存、互相指路,要不要合併交設計審席判;`Systems/資安威脅類別表` 這版不替 C# 補列。
- **設計審第一輪(2026-12-08,六席 27 條,其中 9 條 major)折入後改了什麼**(逐條去向在〈審計修正紀錄〉;大方向由編排者依使用者授權代裁,待使用者複核,在〈已裁定〉第三張表):
  - 文件放法:不另開 `security-checks.md`。「誰抓什麼」的總表與〈沒檢查的〉併進 C# 型錄成〈資安涵蓋〉節;行為測試範本全文移到新檔 `skills/csharp-idioms/test-templates.md`(新增),編號比照 Kotlin 用 T1,型錄用「範本 T1」指過去(範圍 3、4)。這一項翻了 2026-12-08 裁定第 12 項。
  - SGC-10 不再抓 `AllowAnyOrigin()` 配 `AllowCredentials()`:實跑確認框架啟動時就丟例外,這種設定上不了線。只留判斷函式一律回 true 的 `SetIsOriginAllowed` 那一支,多認括號 lambda、區塊 lambda、匿名委派三種寫法(範圍 2、〈實測〉十)。
  - 分析器涵蓋範圍逐條回官方規則頁重核:CA5396 只管舊 ASP.NET 的 Cookie、CA5382 與 CA5383 不管 SameSite、CA5390 不管 `SymmetricSecurityKey`;沒實跑過的一律寫「可能,沒實跑」(附錄 B、C、F)。
  - 範圍 7 多一道:規則包目錄裡有規則檔、共用自檢卻讀不到它的規則名稱(檔頭帶 BOM、`id :` 多空白、空檔、只有註解)要報問題。實跑確認現況是自檢通過、掃描工具照樣載入。讀檔錯誤訊息講錯原因的也一起修。
  - 範圍 5 把不存在的欄位改掉:這類報告的處理方式是不要簽「校準樣本有代表性」那個人審項;文件段落不限 C#。
  - 升級條件寫進會被回頭看的地方:要離開停放級得過四道(樣本外數字、逐項改壞證據、已知漏各有樣本、帶已知誤報樣本的先收窄;第二輪加第五道,大檔上的掃描秒數),並列出升級一條規則要同步改的地方(附錄 G)。
  - 〈回退〉重寫成做得到的版本:找出誰宣告了停放級設定改成直接看各專案的宣告檔(實測過);只撤一條規則的步驟補齊(實測過)。
- **2026-12-08 第一輪折入後在主線複本上重跑過的**(〈實測〉十;輸出在證據目錄 `r1fold/`;第二輪送審時的數字,SGC-8、SGC-10 之後又改過):當時的規則包補丁套上主線 3dd7780b0 的複本後共用自檢結束碼 0、印「15 條規則(接閘 1、覆核 0、停放 14)」;11 條資安規則的壞例被自己那條命中合計 28 處(SGC-10 從 2 處變 5 處,其餘 10 條跟送審時相同)、五支已知誤報樣本 8 處;三級設定掃整個 `samples/`:接閘 3 處、覆核 0 處、停放 47 處;席位列的 32 種變形寫法逐條重跑,結果都跟席位說的一樣;範圍 7 的改法在複本做了原型,十四種讀檔情況各跑一次。
- **設計審第二輪(2026-12-08,六席 30 條,其中 6 條 major)折入後改了什麼**(逐條去向在〈審計修正紀錄〉;九項處置由編排者依使用者授權代裁,待使用者複核,在〈已裁定〉第四張表):
  - 範圍 7 的「規則檔繞過自檢」換形狀:第一輪補的是逐檔看有沒有讀到 id,第二輪又被 `.yaml`、子資料夾、帶註解的分隔線三種打穿。改成問掃描工具「這份設定檔實際載入哪些規則」,跟自檢讀到的兩個方向比;問不到就報問題、不當通過。第一輪那道逐檔判斷拿掉。
  - 端點授權範本(範圍 3):傳統路由下每個動作的路由樣板相同,舊範本的白名單一項會放行整個控制器的匿名動作(實跑三支全綠)。識別字改成多接 `[控制器.動作]`;識別字相同而有匿名端點的讓 SEC02 紅;只用來產生連結的端點不算。
  - 範圍 5 寫明要動手冊哪四處、「先不登記」指什麼、照著走每一步閘回什麼(函式層實跑),免得新段叫人不要簽、舊的修法表叫人去簽。
  - 規則:SGC-8、SGC-10 補得起來的漏補進規則;SGC-7、15、18 的訊息原本會給錯修法或叫錯名字,改掉;補不了的寫成已知限制。
  - 讀檔:型錄檔或技能文件指到具名管道這類不是一般檔的路徑時直接報,不去讀(第一輪的原型會卡住)。
  - 升級條件加第五道(大檔上單條規則的掃描秒數);〈回退〉撤範圍 2 時連帶要動的測試補齊;S22 改成雙向比對。
- **設計審第三輪(2026-12-08,六席 23 條,其中 1 條 major)折入後改了什麼**(逐條去向在〈審計修正紀錄〉;七項處置由編排者依使用者授權代裁,待使用者複核,在〈已裁定〉第五張表)。這是最後一輪,沒有新增機制、沒有改已經審過的設計決定:
  - 〈回退〉:撤範圍 2 時「拿掉測試」不含地基既有的分級釘測試(S6 綁的那一支只減期望、不刪;唯一的 major);清單補漏六處(多的一行匯入、總路線進度列、超大檔那一句、本計劃自己的 REVISIT、局部撤除時連帶的兩行圖譜行、只撤一條規則時規則專屬的測試斷言);消費專案那道 grep 的三種結束碼寫對。
  - 範圍 7:「問不到規則清單」那一行原本只列三個固定原因,規則檔寫壞時三個都不是;改成帶出這一次的原因與掃描工具自己講的頭兩行(它會點名哪支規則檔)。規則檔是具名管道時讀檔會卡住,比照型錄檔先看是不是一般檔。兩處都在複本原型上改過、實跑過。
  - 規則:SGC-8、12、17 補列實跑到的誤報與漏;SGC-12 的訊息把「權杖與金鑰資訊」放寬成「傳輸內容」;SGC-15 補一條掃描秒數的限制(單一語句的長呼叫鏈),升級第五道的量測樣本多一種。規則本體沒動。
  - 文件對不上的五處改齊:逾時建議的倍數跟技能文件既有那一條統一成三倍;S16 釘的字跟附錄 C 的原文統一;手冊加註的是兩張表共三列(不是三張表);`Systems/安全證據閘` 現有一句裡的 `limitations` 補字講清楚是判定輸出的欄位。
  - 架構對齊席四條放行,理由在〈審計修正紀錄〉。
- **2026-12-08 第三輪折入後在主線複本上重跑過的**(〈實測〉十二;輸出在證據目錄 `r3fold/`):現行規則包補丁套上乾淨的主線 3dd7780b0 複本後共用自檢結束碼 0、印「15 條規則(接閘 1、覆核 0、停放 14)」(主線版與第三輪原型版自檢各跑一次);逐條命中表跟第二輪逐列相同(壞例 33 處、已知誤報樣本 8 處、接閘 3、覆核 0、停放 52),只有 SGC-12 的訊息從 70 字變 67 字;席位列的八種變形寫法逐條重掃;範圍 7 的第三輪原型 20 種情況、主線與兩版原型三版對照;六種入口改前改後輸出相同;複本跑 `-k csharp` 仍是 346 過、7 條斷言紅(同樣那 5 支地基測試)。端點授權範本與 dotnet 這一輪沒有重跑(範本沒動)。
- **2026-12-08 第二輪折入後在主線複本上重跑過的**(〈實測〉十一;輸出在證據目錄 `r2fold/`;第三輪送審時的數字,之後規則本體與樣本都沒再動):當時的規則包補丁(`r2fold/` 那一份)套上乾淨的主線 3dd7780b0 複本後共用自檢結束碼 0、印「15 條規則(接閘 1、覆核 0、停放 14)」;11 條資安規則的壞例被自己那條命中合計 33 處(SGC-8 從 2 處變 4 處、SGC-10 從 5 處變 8 處)、五支已知誤報樣本 8 處;三級設定掃整個 `samples/`:接閘 3 處、覆核 0 處、停放 52 處;席位列的 26 種變形寫法改規則前後各跑一次;範圍 7 的新做法在複本做了原型,25 種情況各跑一次;端點授權範本新舊兩版在 net9 小專案跑了 21 次。
- **2026-12-08 第一輪送審前在主線複本上重跑過的**(〈實測〉九;SGC-10 改之前):舊的規則包補丁套上主線 3dd7780b0 的複本後共用自檢結束碼 0、印「15 條規則(接閘 1、覆核 0、停放 14)」;三級設定重掃全部樣本,命中的檔與行號跟〈實測〉八的表逐列相同;規則檔讀不了、規則檔不是 UTF-8 兩種情況各實跑一次,都是 traceback、結束碼 1。
- **2026-12-08 上一輪在複本上實跑過的**(細節在〈實測〉八,輸出檔在證據目錄的 `l4sec/`):
  - 複本規則包(地基 4 條加第一批 11 條)跑共用自檢:`告警規則包自檢通過:15 條規則(接閘 1、覆核 0、停放 14)`,結束碼 0。
  - 11 條規則各自的壞例用停放設定掃,合計命中 25 處(第一輪送審時的數字;SGC-10 改過之後是 28 處,見上面折入後那一條);一般好例三級設定都 0 命中;5 支已知誤報樣本(`review-fp-` 開頭)各被自己那條停放規則命中。
  - 複本逐項改壞 14 種,共用自檢各自以 1 結束並點名(型錄少一列、少一項 `ignores`、規則搬進接閘或覆核、訊息缺分號或超長、缺壞例等)。
  - 把回合結束範本的 `--format sarif` 改成 `--format json` 實跑一次:同一處新增的空 catch,`sarif` 版擋下(結束碼 1),`json` 版變成「沒檢查到、自動放行」(結束碼 3)。
  - 型錄檔讀不了(權限 000)時共用自檢噴 traceback、結束碼 1(重現了範圍 7 要修的現況)。
- **沒實跑、只是推定的**:範圍 1、3、4、5 的文件與測試都還沒寫(範圍 4 只在複本試併過一段草稿,確認既有自檢與測試不受影響);範圍 7 只有複本上的原型,不是正式實作、沒有測試;範圍 5 照手冊走的每一步只直接呼叫了閘的三支函式,沒有建專案跑整條指令;資源席量的建置秒數與輸出大小沒重跑;本計劃的新測試一支都還沒寫進 `scripts/test_lumos.py`(複本上用小腳本重現了地基測試會查的幾件事,不等於那些測試跑過);〈實測〉一、三、四、五的 dotnet 實跑這次沒重跑(〈二〉的端點授權範本第二輪用新範本重跑過,見〈十一〉)。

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

PRIOR-ART: 規則包的骨架、自檢與分級全部借地基計劃(它又借 Kotlin 規則包):三級目錄、一條規則一個檔、`review-fp-` 好例、規則層 `ignores`、共用 `kotlin-android/check.py` 的 `--alert-pack`,本計劃不另造;新規則預設先放停放級,升級線跟規則包同一條(判到 10 處以上、誤報一成以下,`Systems/csharp規則包` 的 RULE)。會擋的那道借現成分析器(SDK 內建 CA5xxx、Sonar),不自造;微軟內建分析器已經有的(ASP0001)不重寫成自寫規則。端點清點借 ASP.NET Core 自己的 `EndpointDataSource` 中繼資料。匿名白名單借「允許清單加過期檢查」的常見形狀。讀檔失敗的報法借共用自檢自己讀範本檔那一段(檔不在、不是 UTF-8 都回一行問題),不另造格式。負向斷言借地基測試「只在那一句出現的整句比對」的做法,多加一道「提到某個詞的子句必須同時帶某個詞」。資安涵蓋總表借 Kotlin 主型錄的放法(`skills/kotlin-idioms/checks-catalog.md` 的主表把現成工具的檢查、資安包的檢查跟自寫規則放在同一支檔,用「現成規則」欄寫誰抓),不另開檔;行為測試範本借 Kotlin 的 `skills/kotlin-idioms/test-templates.md`(一組一節、標題 `## T<n>`、型錄寫「範本 T<n>」指過去、用共用自檢的 `template_sections` 認節)。規則包的規則清單改成跟掃描工具對(設計審第二輪):借 ast-grep 自己的 `scan --inspect entity`(印每條實際載入的規則與條數)與同一支自檢已有的 `loaded_count`(Kotlin 整套拿 `--inspect summary` 的條數比讀到的條數);同類工具也是問工具自己(ESLint 的 `--print-config`、Semgrep 的 `--verbose`),不在外面重寫一套找檔規則。問不到就算問題,借的是同一支自檢已有的「明給的檔比不成就算問題、不當成沒比對放行」。

各機制的撤除條件:

RETIRE-IF:(機制 1,分析器配方)某條分析器規則連續兩季在所有接入專案零命中、而放行紀錄全是誤報 → 從配方的建議清單拿掉那條。

RETIRE-IF:(機制 2,自寫規則)某條自寫規則被分析器同一種檢查涵蓋(在小專案實跑確認分析器對同一個壞例會報)→ 撤掉自寫、型錄改指現成檢查;到 2027-06-05 重量後 11 條裡仍沒有任何一條達升級線 → 只留清單型那一條,其餘刪除。

RETIRE-IF:(機制 3,行為測試範本)ASP.NET Core 內建「未宣告授權的端點啟動時報錯」的官方開關、且涵蓋匿名白名單 → 範本改指官方做法。SEC03(白名單過期)連續兩季在接入專案零次翻紅 → 降成選用。

RETIRE-IF:(機制 4 之一,型錄的〈資安涵蓋〉總表)C# 型錄改成有一張帶「現成規則」欄、由共用自檢核對的主表(像 Kotlin 主型錄)→ 總表併進那張表、這一節刪掉;連續兩季〈資安涵蓋〉節沒有任何一列被改、而同期〈告警型錄〉的資安列改過三次以上(總表成了沒人維護的副本)→ 刪掉總表,只留〈沒檢查的〉小節。

RETIRE-IF:(機制 4 之二,資安證據閘的限制段;範圍 5)獨立計劃讓閘自己核對規則有沒有生效 → 刪掉限制段與手冊兩張表共三列上加的那幾句,改放登記範例。

RETIRE-IF:(範圍 7 的讀檔防護)共用自檢改成統一的讀檔入口、每種讀檔失敗都在那裡處理 → 這裡的個別處理刪掉。(範圍 7 的「跟掃描工具載入的規則清單對」)ast-grep 提供正式的列規則指令或有相容承諾的機器可讀輸出 → 改用它、拿掉解析 `--inspect` 文字的那一段;升版後因為輸出格式變了而報「問不到」的次數多過它抓到的真問題 → 退回只比條數(同檔 `loaded_count` 的做法)。設計審第一輪加的「逐檔看有沒有讀到 id」已經照它自己的撤除條件撤掉(就是被這一道取代)。(範圍 8 的格式釘)回合結束檢查改成不靠 `--format` 取得報告(例如程式自己加這個參數)→ 拿掉這條釘。(範圍 9 的負向斷言)連續兩季這幾道斷言零次翻紅、而同期技能文件被改過五次以上 → 降成只留整句釘;誤擋(改寫合理的句子卻翻紅)多過真擋 → 同樣降級。

- **撤除清單(逐檔列;相依順序見〈回退〉):**
  - 機制 2:`configs/ast-grep/csharp/rules-unwired/` 底下 11 支 `cs-auth-*.yml`(檔名見附錄 B)、`samples/bad/cs-auth-*/` 與 `samples/good/cs-auth-*/` 各 11 個子目錄、`skills/csharp-idioms/checks-catalog.md`〈告警型錄〉的 11 列與節首段補的那一句(「SGC-6 起是資安規則…這幾個代號保留、不拿去編別的規則。」;同一段裡「代號只准往後加、不重用」是地基原有的,不動)、`skills/csharp-idioms/SKILL.md` 的〈資安自寫規則〉小節與〈回合結束檢查〉改口的那一句、地基測試裡跟著改的期望(見範圍 2「地基測試的期望」;地基既有的測試只減期望、不刪)、本計劃新增的規則包測試(S1–S5、S7 綁的六支);範圍 9 的整句釘測試有一半釘的是這裡補的那一句,要一起改(〈回退〉「規則包」那一條)。地基的三份設定檔、`rules-review/.gitkeep`、四條地基規則都不是本計劃的,不動。
  - 機制 1、3、4:`skills/csharp-idioms/SKILL.md`〈檢查閘接法〉的〈資安分析器配方〉小節、`skills/csharp-idioms/checks-catalog.md` 的〈資安涵蓋〉節(整節,含〈沒檢查的〉小節)與檔頭「這支檔有五張表」那一句改回四張、`skills/csharp-idioms/test-templates.md`(新增) 整支、`skills/lumos-project-notes/commands/10-資安護欄.md` 的限制段、對應的文件測試。這三樣互相指:配方指到〈沒檢查的〉、〈資安涵蓋〉指到範本 T1,只撤其中一樣時要照〈回退〉「文件」那一條把指過去的字一起改。
  - 範圍 7、8、9:`configs/ast-grep/kotlin-android/check.py` 的 `_alert_read` 改寫的那一段、`_load_rule_dirs` 與 `alert_load_rules` 多的選填參數 `errors` 和 `alert_pack_problems` 傳它的那幾行、新增的兩支函式 `loaded_rule_ids` 與 `_alert_loaded_problems` 和 `alert_sample_problems` 呼叫後者的那一行、`message_problems` 多的一行註解、檔頭多的那一行 `import stat`、地基測試 `t_csharp_idioms_stop_recipe_allowed` 多的那幾條斷言、四支新測試(讀檔失敗 S19、規則清單跟掃描工具對 S23、負向斷言 S21、型錄節首段 S22;修訂版七寫「三支」,漏了 S19 那一支)。
  - 圖譜:本計劃加進 `Systems/csharp規則包` 的 `about_code` 項與摘要行(用 `lumos remove` 與 `lumos summary-line`;節點本身是第 2 層的,留著)、`Systems/kotlin規則包`、`Systems/安全證據閘`(含加進它 `about_code` 的那支手冊檔)、`Systems/linter精選目錄`、`Systems/回合結束寫法檢查` 各自加的行。改到 `scripts/test_lumos.py`,撤除也要 `anchor approve`。

## 實測

2026-12-05 到 12-07 的實跑(〈一〉到〈七〉)場地在暫存區的 `peer-reports/` 目錄,2026-12-08 的複本實跑(〈八〉)場地在暫存區的 `l4sec/` 目錄;兩處都會被清掉。審查要對照的輸出已複製進證據目錄(2026-12-08):`w27/out/` 整個目錄 28 支輸出檔、`w27/W27-report.md`、`w27/EndpointAuthConventionTests.cs.txt`(範本測試的原始碼)、`w30/W30-report.md`、`w30/W30b-report.md`、`w30/sarif_diff.out.txt`、`w30/rule_effective_diff.out.txt`、`w9/W9-L4-plan-drafts.md`、`w9/auth.yml.txt`(原型 20 條規則檔)、`l4sec/` 底下〈八〉的輸出。沒有複製的:secrepo 小專案(設計審第一輪折入時只找回基準那幾支檔,放在 `r1fold/secrepo-base/`;十條情境分支已經不在)、建置產物、四份真 SARIF 報告、`w27`、`w30`、`l4sec` 那幾次的腳本(authtpl 的專案檔、被測程式與跑變體的腳本在折入時補複製到 `r1fold/authtpl/`);下面提到它們時只是交代當時怎麼做,現在開不到。環境:dotnet 9.0.117、當時的主線工具唯讀複本 51b8c7b11(函式名 2026-12-07 在 b8434b27a 之上的工作樹重核過,見〈七〉;2026-12-08 在主線 3dd7780b0 再核一次,見〈九〉)。

**用詞:**

- 修訂版三 = 2026-12-07 裁定之前的那一版(20 條規則、含改新增告警閘的原範圍 6);修訂版四 = 上一位編寫員 2026-12-08 照裁定改完、在地基分支複本上做出第一批規則的那一版(〈八〉);修訂版五 = 設計審第一輪送審的那一版(地基合進主線後落進圖譜、落進改稿交回後的 13 項裁定;第一輪的凍結本是卷證的 `r1-snapshot.md`);修訂版六 = 設計審第二輪送審的那一版(第一輪六席 27 條折入,〈十〉;凍結本是卷證的 `r2-snapshot.md`);修訂版七 = 設計審第三輪送審的那一版(第二輪六席 30 條折入,〈十一〉;凍結本是卷證的 `r3-snapshot.md`);修訂版八 = 這一版(第三輪六席 23 條折入,〈十二〉)。
- 接閘設定、覆核設定、停放設定 = C# 告警規則包的三份 ast-grep 設定檔 `sgconfig.yml`(只載 `rules/`)、`sgconfig-review.yml`(只載 `rules-review/`)、`sgconfig-unwired.yml`(只載 `rules-unwired/`);「三級設定」指這三份。已知誤報樣本 = 好例目錄裡檔名以 `review-fp-` 開頭的檔。已知漏樣本 = 壞例目錄裡檔名以 `known-miss-` 開頭的檔(這一版還沒有任何一支;升級條件要用,見附錄 G)。
- 工作 N = 編排者(派工並抽驗結果的主會談)第 N 次派工的原型實驗,產物在 `w<N>/`。工作九 = 原草稿的實測(`w9/W9-L4-plan-drafts.md`);工作二十七 = 這份的原型實跑,報告 `w27/W27-report.md`(下稱「報告」);工作三十 = 這次補跑,報告 `w30/W30-report.md`、`w30/W30b-report.md`。
- secrepo = 工作二十七建的分析器小 repo(暫存區,沒複製;10 條分支,`feat-no-new`、`feat-new-alarm`、`feat-nowarn` 等是情境分支);authtpl = 端點授權範本小專案(暫存區;測試原始碼複本 `w27/EndpointAuthConventionTests.cs.txt`,專案檔、被測程式、跑變體的腳本複本在 `r1fold/authtpl/`;第二輪加了變體、改了範本的版本在 `r2fold/authtpl/`)。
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

### 十、2026-12-08 設計審第一輪折入時的重現與重跑(主線 3dd7780b0 的複本;工作樹的程式、規則、技能文件、測試一行沒動)

輸出都在證據目錄的 `r1fold/`(下面只寫檔名)。工具:本機 ast-grep 0.51.2、python3.14、dotnet 9.0.117。27 條發現逐條的重現指令與結果在卷證 `r1-intake.md` 的重現表,這裡只寫會被其他各節引用的結果。

**SGC-10 抓的一支是上不了線的寫法(正確性席第 1 條)。** 建了兩個 net9 小專案實跑(`c1-cors-dotnet.txt`、`c1-cors-host.txt`,原始碼在同目錄 `c1-cors-*_Program.cs.txt`):

| 寫法 | 結果 |
|---|---|
| `AllowAnyOrigin()` 配 `AllowCredentials()`(政策建構器直接 `Build()`) | 丟 `InvalidOperationException`,訊息說 CORS 協定不允許同時指定萬用來源與憑證 |
| `WithOrigins("*")` 配 `AllowCredentials()` | 同上 |
| 整個主機:`AddCors` 的具名政策加 `UseCors(名稱)`,政策是上面第一種 | 啟動時就丟同一個例外,服務起不來 |
| 整個主機:`UseCors(行內政策)`,政策是上面第一種 | 同上 |
| `SetIsOriginAllowed(_ => true)` 配 `AllowCredentials()` | 啟動成功;帶 `Origin: https://evil.example` 的請求回 200,回應標頭 `Access-Control-Allow-Origin` 是那個來源、`Access-Control-Allow-Credentials: true` |

微軟 CORS 文件的原句也是這個意思(附錄 B 的 SGC-10 列)。所以規則改成只抓最後一種。

**SGC-10 改後。** 規則本體:最外層的政策建構鏈含 `AllowCredentials()`,而且含判斷一律回 true 的 `SetIsOriginAllowed`——認三種寫法:運算式 lambda(參數可以是 `_`、`origin`、`(origin)`、`(string origin)`,前面可以有 `static`)、區塊 lambda `{ return true; }`、匿名委派 `delegate … { return true; }`。壞例重做成 5 處(`CorsAnyOriginWithCredentials.cs` 第 9、14、19、24、29 行);好例兩支:`CorsNamedOrigins.cs`(具名來源、有判斷內容的 `SetIsOriginAllowed`、不帶憑證的一律回 true)與新檔 `FrameworkRejectsAnyOrigin.cs`(`AllowAnyOrigin()` 配 `AllowCredentials()`,釘住「這條規則不抓框架自己會擋的形狀」)。逐項拿掉規則條件(`sgc10-mutate.txt`):三支寫法各拿掉一支,對應的壞例行就不中;拿掉 `AllowCredentials()` 條件,好例第 26 行被命中、自檢結束碼 1;另外兩個結構條件(只認最外層呼叫、鏈尾要是政策建構方法)拿掉後樣本沒有變紅——**這兩個條件沒有例子守**,原型就有,列進升級前要補的改壞證據(附錄 G)。

**重跑(`selfcheck-r1fold.txt`、`hits-r1fold.txt`)。**

- 共用自檢:結束碼 0,`告警規則包自檢通過:15 條規則(接閘 1、覆核 0、停放 14)`;`--json` 的 `problems` 是空的、`compared` 兩格都是 true。
- 11 條資安規則的壞例被自己那條命中合計 28 處(SGC-10 是 5 處,其餘 10 條跟〈八〉〈九〉的命中表逐列相同),沒有被別條命中;一般好例 13 支三級設定都 0 命中;五支已知誤報樣本 8 處,都只被所屬那條命中。樣本檔數:壞例 12 支、好例 18 支。
- 三級設定掃整個 `samples/`:接閘設定 3 處(都是 `cs-empty-catch`)、覆核設定 0 處、停放設定 47 處。
- 訊息字數 41 到 87(SGC-10 是 86)。
- 現行補丁在主線複本 `git apply -p2` 套得上,套完跟上面那份逐檔相同。

**席位列的變形寫法逐條重跑(正確性席第 3、4 條、邊界席第 4 條)。** 32 種寫法在改規則前逐條跑,結果都跟席位說的一樣(`變形寫法逐條重跑_改規則前.txt`);另加作者自己想的 18 種,改規則後 50 種再跑一次(`變形寫法逐條重跑_改規則後.txt`)。確認的漏與誤報補進了 9 支規則檔的檔頭與型錄「已知漏與誤報」欄(只改註解與型錄文字,規則本體不動);其中型錄 SGC-17 那一列原本寫「漏:`UseAuthentication` 寫在後面(順序反了)」,實跑是會命中,已改正,真正的漏是鏈式寫法 `app.UseRouting().UseAuthorization()`。

**共用自檢讀不到規則名稱時不吭聲(邊界席第 1 條;`b1-b2-b3-現況.txt`)。** 在 `rules/`(接閘級)各放一支這樣的規則檔跑共用自檢:

| 規則檔內容 | 共用自檢 | ast-grep 用同一份設定掃 |
|---|---|---|
| 檔頭有 UTF-8 BOM,第一行就是 `id: cs-zz-bom` | 通過、印 15 條 | 照樣載入這條規則,命中時印 `error[cs-zz-bom]` |
| `id : cs-zz-space`(冒號前多一個空白) | 通過、印 15 條 | 照樣載入 |
| 空檔 | 通過、印 15 條 | 不載、不報錯 |
| 只有註解 | 通過、印 15 條 | 不載、不報錯 |

讀碼:`_load_rule_dirs` 用 `^id:` 起頭的行認規則,認不到的文件直接略過。既有規則檔的檔頭加 BOM(第一行是註解)時照常讀得到。放 `rules-unwired/` 結果相同。

**讀檔錯誤訊息講錯原因、訊息長度的算法(邊界席第 2、3 條;同一支輸出檔)。** `--catalog` 指到資料夾、指到壞掉的符號連結、指到上層目錄權限 000 的檔,三種都報「型錄檔不在」。訊息裡放 55 組 `\"` 時,共用自檢數到 122 字、報超過 120;ast-grep 實際印出來的訊息是 67 字。

**範圍 7 的改法做了原型(`範圍7原型_check.py.diff.txt`、`範圍7原型實跑.txt`;只在複本,不是正式實作)。** 十四種情況各跑一次,印出來的問題行:

- `rules/cs-zz-bom.yml: 規則檔沒讀到 id(檔頭有 BOM,而 id: 在第一行:去掉 BOM)`;`rules/cs-zz-space.yml: 規則檔沒讀到 id(id: 要頂格寫、冒號前不留空白)`;空檔與只有註解是 `…: 規則檔沒讀到 id(空檔或只有註解)`;一支檔兩份文件、第二份沒有 id 是 `…: 規則檔第 2 份文件沒讀到 id(id: 要頂格寫、冒號前不留空白)`(這一種連帶共 6 個問題)。
- `rules-unwired/cs-auth-config-flag-false.yml: 讀不到規則檔(PermissionError:Permission denied)`(這一種連帶共 25 個問題,因為那條規則的型錄列、樣本都對不到)。
- `rules-unwired/cs-auth-config-flag-false.yml: 規則檔不是 UTF-8:第 1300 個位元組讀不了(invalid start byte)`。
- `<catalog>: 型錄檔是資料夾、不是檔:<路徑>`;壞連結仍報「不在」;`<catalog>: 讀不到型錄檔(PermissionError:Permission denied):<路徑>`。
- 不傳 `errors` 時例外照舊往上丟。
- 改前改後在同一份完整複本先後跑,六種入口的輸出逐位元組相同:Kotlin 整套自檢、它的 `--json`、`--catalog-only`、C# 的 `--choice-pack`、`--alert-pack`、`--alert-pack --json`。

**不存在的欄位(整合席第 1 條)。** 讀主線 `scripts/lumos`:登記一項資安證據時收的鍵是常數 `_SECEV_ITEM_KEYS` 那一組,裡面沒有 `limitations`。「校準樣本有代表性」是人審判斷項 `calibration_representative`(在 `_SECEV_JUDGMENTS`,適用格式在 `_SECEV_JUDGMENT_FORMATS`),要人簽;沒簽時那項證據不會判成合格(讀手冊 `10-資安護欄.md` 的判定表,沒實跑)。

**回退的兩個做法(回滾席第 2、4 條;`k2-冒煙找不出宣告停放級.txt`、`k4-k6-k5.txt`)。**

- 臨時消費專案宣告 `sgconfig-unwired.yml`:套著現行補丁時 `lint-new --worktree` 擋 3 條(含清單型 SGC-11);退掉補丁後 `lint-check --smoke` 照樣說宣告健康、`lint-new` 判 clean——冒煙找不出誰宣告了停放級。改成直接找宣告檔:`grep -nE 'sgconfig-(unwired|review)\.yml' <專案根>/.lumos/lint.json`,宣告了的專案印出那一行、沒宣告的對照專案結束碼 1。
- 照舊版〈回退〉字面撤 SGC-8:共用自檢仍通過(14 條),技能文件還留著 4 處「11 條」。
- 升級試跑:SGC-15 搬進接閘級 → 共用自檢 3 個問題(已知誤報樣本被接閘級命中);SGC-7 搬進接閘級並改型錄級別 → 通過(接閘 2、停放 13);SGC-11 搬進覆核級 → 3 個問題。
- 型錄節首段簡單抓 `SGC-數字`,得到 4、6、9、16、19、25 六個——用這個辦法定不出「保留的代號」。

**其他重現。**

- 回合結束範本的同族改法(正確性席第 5 條;`c5-format.txt`):`--format sarif --json` 與寫兩次 `--format`,ast-grep 都以結束碼 2 失敗;`--format=sarif` 可用。
- 超大的產生碼檔(資源席;`r1-oversize.txt`):臨時專案新增一支 70002 行的 `src/Api.g.cs`,`lint-new --worktree` 判 blocked、理由「1 支檔太大沒被檢查」。預設上限 60000 行、5000000 位元組。
- 併檔試跑(架構對齊席第 2、3 條;`併檔試跑.txt`、`併檔試跑_新節草稿.md`):在複本的 C# 型錄尾端加〈資安涵蓋〉節(含三級標題〈沒檢查的〉)、同資料夾加 `test-templates.md`,告警包自檢照樣通過 15 條、C# 選擇點包自檢「69 列、乾節點規則 3 列、問題 0 個」、Kotlin 整套自檢結束碼 0;`python3.14 scripts/test_lumos.py -k csharp` 在併檔前後兩份複本各跑一次,都是 346 過、7 條斷言紅(`-k t_cs_` 兩份都是 1299 過、0 紅),紅的是同樣 5 支地基測試(就是範圍 2 列的那幾處寫死的期望,加了 11 條規則還沒改期望所以紅;這也是「地基測試在加規則後會紅」第一次真的跑到)。沒有任何測試釘「這支檔有四張表」那一句。
- 共用自檢的範本節核對 `template_problems` 能不能給告警包用:讀碼,它讀的是 Kotlin 主型錄的十欄表與模組裡的範本清單常數,告警包那條路沒有對應的欄位;要接上得加命令列參數與型錄欄位。認節用的 `template_sections`(看 `## T<n>` 標題)可以直接拿來用。
- 壞例目錄放一支不會被命中的檔(之後的已知漏樣本),共用自檢照樣通過(它只要求每條規則的壞例目錄至少有一處命中)。
- 小專案還在不在(整合席第 6 條):authtpl 的來源還在暫存區,已把專案檔、程式、測試原始碼、跑變體的腳本複製進 `authtpl/`(副檔名加 `.txt`);secrepo 只剩基準那幾支檔(`secrepo-base/`),十條情境分支已經不在。

**這次沒做的:** 本計劃的新測試一支都還沒寫;範圍 7 的原型不是正式實作、沒有測試;SGC-10 改過規則本體之後沒有重量樣本外語料(工作九的量測對這一條不再算數);〈資安涵蓋〉節只試併了四列草稿,整張表還沒寫;分析器對各種壞寫法報不報,這一輪沒有新的實跑(只回官方規則頁重讀原文,附錄 F)。

### 十一、2026-12-08 設計審第二輪折入時的重現與重跑(主線 3dd7780b0 的複本;工作樹的程式、規則、技能文件、測試一行沒動)

輸出都在證據目錄的 `r2fold/`(下面只寫檔名)。工具:本機 ast-grep 0.51.2、python3.14、dotnet 9.0.117。30 條發現逐條的重現方式與結果在卷證 `r2-intake.md` 的重現表,這裡只寫會被其他各節引用的結果。

**規則檔繞過自檢,又三條路(正確性席第 1 條、邊界席第 1 條、整合席第 2 條;`範圍7原型實跑_r2.txt`)。** 在接閘級 `rules/` 各放一種,主線自檢與第一輪的原型自檢都跑:

| 放法 | 主線自檢 | 第一輪原型 | ast-grep 用接閘設定實際載入 |
|---|---|---|---|
| `cs-zz-yaml.yaml`(副檔名 `.yaml`) | 通過、印 15 條 | 通過、印 15 條 | 載入 `cs-zz-yaml` |
| `sub/cs-zz-sub.yml`(子資料夾) | 通過 | 通過 | 載入 `cs-zz-sub` |
| 既有規則檔尾端接 `--- # second rule` 再接第二條規則 | 通過 | 通過 | 載入 `cs-zz-second` |

讀碼:`_load_rule_dirs` 只找級別目錄正下方的 `*.yml`、只認整行剛好是 `---` 的分隔線。第一輪補的是「讀到的檔裡沒有 id」;這三種是「檔根本沒被讀」或「兩份文件被當成一份」——同一個根因的另一面:自檢自己猜哪些檔算規則,掃描工具另有一套。

**改成問掃描工具(範圍 7 改法三的新做法;原型差異 `範圍7原型_r2_check.py.diff.txt`,只在複本)。** `ast-grep scan -c <設定檔> --inspect entity <任一路徑>` 會在標準錯誤印每條實際載入的規則(`sg: entity|rule|<id>: finalSeverity=…`)與條數(`sg: summary|rule: effectiveRuleCount=N,skippedRuleCount=M`)。原型對三份設定檔各問一次,跟自檢讀到的規則名稱兩個方向比。25 種情況各跑一次,主線、第一輪原型、新原型三版對照:

- 上表三種,加上檔頭 BOM 而 `id:` 在第一行、`id :`、停放級放 `.yaml`:新原型都以 1 結束,印 `sgconfig.yml: 掃描工具載入了自檢沒讀到的規則:cs-zz-yaml(規則檔要直接放在 rules/ 底下、副檔名 .yml、一檔一條、id: 頂格寫且冒號前不留空白、檔頭不帶 BOM)`(設定檔名、規則名、目錄名照實際)。
- 反方向:規則檔是符號連結(ast-grep 不載、自檢讀得到)、嚴重度寫 `off`(ast-grep 算略過),印 `…: 自檢讀到、掃描工具卻沒載入的規則:<id>`。
- 空檔、只有註解:兩邊都沒有規則,新原型通過(第一輪原型會報;刻意不報的理由在範圍 7)。
- 一支檔兩份文件、第二份沒有 id:ast-grep 把第二份載成 `cs-zz-multidoc-1`,新原型報它是自檢沒讀到的規則。
- 問不到清單:用包裝腳本模擬不認得 `--inspect entity` 的版本、把 `--sg` 指到一支只會失敗的腳本,都以 1 結束,三份設定檔各一行 `<pack>: sgconfig.yml 問不到實際載入的規則清單(掃描逾時、ast-grep 跑不起來,或這一版沒有 --inspect entity):沒核對到,不算檢查過`;沒裝 ast-grep 照舊是結束碼 2「找不到 ast-grep…樣本沒驗到,不算檢查過」。
- 規則檔權限 000、不是 UTF-8(改法二,沒變):各有一行問題;後者是 `…規則檔不是 UTF-8:第 1511 個位元組讀不了(invalid start byte)`(位元組位置跟第一輪的 1300 不同,因為那支規則檔的檔頭這一輪加了字)。
- 六種入口改前改後(`範圍7原型_六種入口改前改後對照_r2.txt`):Kotlin 整套自檢、它的 `--json`、`--catalog-only`、C# 的 `--choice-pack`、`--alert-pack`、`--alert-pack --json`,標準輸出與標準錯誤都相同;告警包自檢從 0.39 秒變 0.42 秒(多問三次)。

**型錄檔或技能文件指到不是一般檔的路徑(邊界席第 4 條;同一支輸出檔)。** 具名管道(`mkfifo` 建的):主線報「不在」;第一輪原型去讀、15 秒沒結束;新原型印 `<catalog>: 型錄檔不是一般檔(具名管道、裝置這類不讀):<路徑>`、結束碼 1(`--skill` 同)。指到 `/dev/null` 同樣報不是一般檔。資料夾、壞連結、不存在、權限 000、上層目錄 000、空檔的訊息跟第一輪原型相同。

**規則改動與重跑(`變形寫法逐條重跑_r2_改規則前.txt`、`變形寫法逐條重跑_r2_改規則後.txt`、`hits-r2fold.txt`、`selfcheck-r2fold.txt`、`sgc10-sgc8-mutate-r2.txt`)。** 席位列的 26 種變形在改規則前逐條掃,結果都跟席位說的一樣。改了什麼:

- SGC-8 規則本體:正規式加 `(?s)`(讓 `.` 跨行),等號後換行、參數列後換行的 lambda 都認;壞例從 2 處變 4 處(`CertValidationDisabled.cs` 第 9、15、22、31 行)。改後認得的寫法只會比原來多。
- SGC-10 規則本體:政策鏈後面直接接 `.Build()` 也認(命中的是 `.Build` 前面那一段鏈)、鏈尾是 `SetIsOriginAllowedToAllowWildcardSubdomains()` 也認;壞例從 5 處變 8 處(`CorsAnyOriginWithCredentials.cs` 第 9、14、19、24、29、34、39、44 行),好例 `CorsNamedOrigins.cs` 多一個「接 `.Build()` 但沒帶憑證」的方法(第 31 行,0 命中)。
- 逐項拿掉規則條件:SGC-10 八項、SGC-8 四項,每拿掉一項都有樣本行的命中跟著變。第一輪沒有例子守的兩個結構條件(只認最外層呼叫、鏈尾方法表)現在各有壞例行對著(第 39 行;第 34、44 行)。這兩項拿掉後共用自檢仍然通過(它只要求每條規則至少一處命中),看得出來的是處數與行號——所以 S2 比的是預期值表的處數與行號,不是「有命中」。
- 訊息(規則本體沒動):SGC-7 補上「Cookie 本來就要給前端腳本讀」這個可以關的情況;SGC-15 不再稱「最小 API 端點」,寫明中介軟體分支與物件對映的 `Map` 也會中;SGC-18 把控制器與 `Response.Redirect` 的修法分開講。原文在附錄 B2,最長 109 字。
- 檔頭與型錄的已知漏與誤報:SGC-7、8、10、11、15、18 六條補字。SGC-11 與 SGC-15 多一條共同的已知限制:「沒提到某個字樣」比的是整個呼叫的文字,註解、字串、識別字片段都算(例:`// TODO: set FallbackPolicy` 讓 SGC-11 不列;處理函式回 `"Authorized"` 讓 SGC-15 不中)。
- 重跑:補丁在乾淨的主線複本 `git apply -p2` 套得上;共用自檢結束碼 0、`告警規則包自檢通過:15 條規則(接閘 1、覆核 0、停放 14)`(主線版自檢與原型版自檢各跑一次);11 條的壞例被自己命中合計 33 處、沒有被別條命中;一般好例 13 支三級設定都 0 命中;已知誤報樣本 8 處;壞例 12 支、好例 18 支;三級設定掃整個 `samples/`:接閘 3 處、覆核 0 處、停放 52 處;訊息字數 41 到 109。
- 複本(這一輪的規則包加原型自檢)跑 `python3.14 scripts/test_lumos.py -k csharp`:346 過、7 條斷言紅,紅的還是第一輪那 5 支地基測試(`k-csharp-r2.txt`)。

**端點授權範本(邊界席第 5 條;`authtpl/`,彙總 `authtpl/變體結果彙總_r2.txt`)。** 小專案加了傳統路由與同識別字的變體,舊範本(工作二十七那一份)與新範本各跑:

| 變體 | 造了什麼 | 舊範本 | 新範本 |
|---|---|---|---|
| CONVDUMPFB | 傳統路由(`MapControllerRoute`)、有後備政策、`HomeController` 多一個不在白名單的匿名動作 `DebugDump` | **三支全綠** | SEC02 紅,點名 `ANY /{controller=Home}/{action=Index}/{id?} [Home.DebugDump]` |
| CONVDUMP | 同上,沒有後備政策 | SEC02、SEC03 綠;SEC01 紅在一個只用來產生連結的端點(假紅) | SEC02 紅(同上);SEC01 綠 |
| CONV | 傳統路由、沒有違規 | SEC01 假紅(同上) | 三支全綠 |
| DUP | 同一個方法與路由樣板註冊兩個匿名端點(兩個都是 `GET /health`) | 三支全綠 | SEC02 紅:`匿名端點跟別的端點共用同一個識別字(白名單分不出誰,這種形狀範本不支援) 1 組: GET /health x2` |
| DUPAUTH | 識別字相同的兩個端點都掛授權 | 沒跑 | 三支全綠 |
| STALE | 白名單多一項 `GET /nope` | 沒跑 | SEC03 紅:`白名單裡有 1 項對不到匿名端點: GET /nope` |
| V4AFB | V4A 配後備政策 | 沒跑 | SEC02 紅 |

新範本另跑 clean、V1、V2、V3、V4A、V4B、NOEP、FALLBACK、V1FB,紅綠跟〈二〉相同,只是控制器動作的識別字多了 `[控制器.動作]`(例 `GET /api/reports/daily [Reports.Daily]`)。SEC03 單獨翻紅、後備政策加匿名違規是第一次實跑到。舊範本在傳統路由下的假紅是重現時順帶發現的:`MapControllerRoute` 會多產生一個請求比對不到、只用來產生連結的端點,它沒有授權中繼資料。

**資安證據閘照手冊走會走到哪(整合席第 1 條;`i1-資安證據閘函式層實跑.txt`)。** 直接呼叫主線 `scripts/lumos` 的三支函式(不是整條 `lumos security evidence`):

- 工具清單裡沒有靜態分析類的工具時,`input-injection`、`file-handling` 兩類的最低種類是 behavior 與 review(靜態分析走替代欄),審查多要蓋 `manual_check_scope`;工具清單有這類工具、或工具清單讀不出來時,最低種類含 `static_analysis`。`authn-identity`、`authz-object` 兩類有沒有工具都不含。
- `static_analysis` 一項證據都沒有 → `missing:no_evidence`。
- 必要種類含掃描時審查多要 `calibration_representative`:其他要人的判斷都簽了、只差這一項 → `missing:human_review_missing`;簽了 → qualified。走替代欄時 `manual_check_scope` 沒簽也是 `missing:human_review_missing`。
- 所以修訂版六寫的「先不登記、真的要登記就不簽」照手冊現有的修法表走,兩步之後表會叫人去簽——簽了就是情境 8 的假合格。

**資源席的三條。** 第 2 條在複本實測(`r2-SGC17大檔秒數.txt`):單檔 1000、2000、4000、8000 句 `UseAuthorization();` 時,只跑順序規則(SGC-17)分別是 0.16、0.58、2.29、9.84 秒,跑停放設定全部 14 條的秒數幾乎一樣——句數加倍秒數約四倍,時間都花在這一條。第 1、3 條讀主線程式確認判法:整專案命令開跑後逾時記成環境類、自動放行(訊息帶「可調 lint_new.budget_sec」,總預算預設 300 秒);工作樹模式讀工具輸出有 64MB 上限,超過當這條命令跑不出結果。席位量的建置秒數(2000 支檔冷建置 18.5 秒)與輸出大小(4.95MB 的單檔輸出 107MB)作者沒重跑。

**這次沒做的:** 本計劃的新測試一支都還沒寫;範圍 7 仍只有複本上的原型;`--inspect entity` 只在 ast-grep 0.51.2 試過(「不支援」是用包裝腳本模擬的,沒有拿真的舊版來跑);資安證據閘只跑了函式層,沒有建專案跑整條指令;範本沒試區域(Area)、同名多載的動作、Razor Pages;SGC-8、SGC-10 改過規則本體之後沒有重量樣本外語料。

### 十二、2026-12-08 設計審第三輪折入時的重現與重跑(主線 3dd7780b0 的複本;工作樹的程式、規則、技能文件、測試一行沒動)

輸出都在證據目錄的 `r3fold/`(下面只寫檔名)。工具:本機 ast-grep 0.51.2、python3.14;這一輪沒有跑 dotnet。23 條發現逐條的重現方式與結果在卷證 `r3-intake.md` 的重現表,這裡只寫會被其他各節引用的結果。

**「問不到」那一行講錯原因(正確性席第 1 條、整合席第 4 條、資源席第 1 條;`範圍7原型實跑_r3.txt`,原型差異 `範圍7原型_r3_check.py.diff.txt`,只在複本)。** 停放級多放一支寫壞的規則檔,主線、第二輪原型、第三輪原型三版自檢各跑一次。三版都是結束碼 1(寫壞的規則檔在主線本來就紅:樣本掃不起來),差別只在「問不到」那一行:

| 寫壞的樣子 | 掃描工具自己印的第一行(結束碼) | 第二輪原型括號裡寫的 | 第三輪原型括號裡寫的 |
|---|---|---|---|
| `rule:` 打成 `rulez:` | `Error: Cannot parse rule <路徑>`(8) | 掃描逾時、ast-grep 跑不起來,或這一版沒有 --inspect entity | ast-grep 結束碼 8,它說:Error: Cannot parse rule <場地>/csharp/rules-unwired/cs-zz-bad.yml / Help: The file is not a valid ast-grep rule. Please refer to doc and fix the error.;常見原因:規則檔寫壞、掃描逾時、ast-grep 跑不起來,或這一版沒有 --inspect entity |
| 正規式括號不成對(`regex: 'foo(bar'`) | 同上(8) | 同上 | 同上一列 |
| 缺 `language` | 同上(8) | 同上 | 同上一列 |
| 兩支檔同一個 id | Error: Duplicate rule id … is found(8) | 同上 | ast-grep 結束碼 8,它說:Error: Duplicate rule id … is found / Help: Multiple rule files have the same id. Please add a unique … field to each rule.;常見原因:(同上) |

- 寫壞的那一支放在接閘級時,只有 `sgconfig.yml` 那一份報問不到,另外兩份照常比。
- 規則檔權限 000、檔尾補非 UTF-8 位元組:改法二原有的那一行沒變(`讀不到規則檔(PermissionError:Permission denied)`、`規則檔不是 UTF-8:第 1511 個位元組讀不了(invalid start byte)`),後面那一行問不到現在帶出 `ast-grep 結束碼 6,它說:Error: Cannot read rule <路徑> / Help: The rule file either does not exist or cannot be opened.`。
- 替身:不認得 `--inspect` 的 → `ast-grep 結束碼 2,它說:error: unexpected argument '--inspect' found / Usage: ast-grep scan [OPTIONS] [PATHS]...`;只會失敗、什麼都不印的腳本 → `ast-grep 結束碼 1,沒有印出規則清單`;三份設定檔各一行,結束碼 1、不印「通過」。
- 只有 `--inspect entity` 卡住的替身(函式層,把掃描逾時臨時設成 3 秒直接呼叫):第一份 `掃描逾時(3 秒)`、後兩份 `前面的掃描已經逾時,這一份沒再問`,總共 3.00 秒。
- 標準錯誤帶終端色碼、響鈴字元、一行 300 字、共三行的替身(函式層):色碼與控制字元都沒進訊息、長行截在 240 字加「…」、第三行沒出現。
- 路徑上沒有 ast-grep、`--sg` 指到不存在的路徑:照舊是結束碼 2「找不到 ast-grep…」,三版相同。
- 官方怎麼講:`scan` 指令說明只寫結束碼 0 與 1,沒提規則檔載入失敗時印什麼;ast-grep 原始碼的錯誤表裡,讀不了規則檔是結束碼 6、解析失敗與 id 重複是 8,標題字串(`Cannot parse rule`、`Cannot read rule`、`Duplicate rule id`)跟實跑印的相同(〈依據來源〉)。

**規則檔是具名管道(邊界席第 1 條;同一支輸出檔情況 6、7、8、19)。** 停放級或接閘級放一支 `mkfifo` 建的 `cs-zz-fifo.yml`:主線與第二輪原型都是 15 秒沒結束、一行輸出都沒有;第三輪原型 0.39 秒與 0.40 秒結束、結束碼 1,印 `rules-unwired/cs-zz-fifo.yml: 規則檔不是一般檔(具名管道、裝置、資料夾這類不讀)` 與「問題 1 個」(接閘級那一例開頭是 `rules/`)。掃描工具自己對同一個目錄問 `--inspect entity` 不會卡,載入的還是 14 條。名字以 `.yml` 結尾的資料夾:主線 traceback,第二輪原型報 `讀不到規則檔(IsADirectoryError:Is a directory)`,第三輪原型報同一句「不是一般檔」。不傳 `errors` 直接呼叫 `_load_rule_dirs`、規則檔權限 000:照舊丟 `PermissionError`。

**六種入口與自檢(`範圍7原型_六種入口改前改後對照_r3.txt`、`selfcheck-r3fold.txt`)。** Kotlin 整套自檢、它的 `--json`、`--catalog-only`、C# 的 `--choice-pack`、`--alert-pack`、`--alert-pack --json`,同一份完整複本把自檢換成主線版與第三輪原型版各跑一次,標準輸出與標準錯誤都相同,六列輸出的 sha256 前 12 碼跟第二輪那張對照表逐列相同。告警包自檢連跑五次的中位數:主線版 0.37 秒、原型版 0.40 秒。現行補丁套在乾淨的主線複本後,主線版與原型版自檢都是結束碼 0、`告警規則包自檢通過:15 條規則(接閘 1、覆核 0、停放 14)`。

**規則的已知漏與誤報(正確性席第 2、3 條、邊界席第 2 條;`r3-規則變形與SGC15長鏈秒數.txt`)。** 席位列的八種寫法用停放設定各掃一次,結果都跟席位說的一樣:

| 寫法 | 結果 | 記成 |
|---|---|---|
| `h.ServerCertificateCustomValidationCallback = (m, c, ch, e) => true;`(整合測試給自簽憑證用的寫法,規則分不出測試碼) | SGC-8 命中 | SGC-8 誤報 |
| `nameof(HttpClientHandler.DangerousAcceptAnyServerCertificateValidator)` | SGC-8 命中 | SGC-8 誤報 |
| `h.ServerCertificateCustomValidationCallback != HttpClientHandler.DangerousAcceptAnyServerCertificateValidator` | SGC-8 命中 | SGC-8 誤報 |
| `h.ServerCertificateCustomValidationCallback += (m, c, ch, e) => true;` | 0 命中 | SGC-8 漏 |
| `cfg.ServiceEndpoint = "http://minio.internal:9000";` | SGC-12 命中 | SGC-12 誤報 |
| `o.Endpoint = "http://otel-collector:4317";` | SGC-12 命中 | SGC-12 誤報 |
| `app.UseSecurityPipeline(); app.UseAuthorization();`(認證包在擴充方法裡) | SGC-17 命中 | SGC-17 誤報 |
| 擴充方法本體裡只有 `app.UseAuthorization();` | SGC-17 命中 | SGC-17 誤報 |

改了什麼:SGC-8、12、15、17 四支規則檔頭的註解與型錄四列補上這些(SGC-15 補的是下一段的掃描秒數);SGC-12 的訊息把「權杖與金鑰資訊會被竊聽」改成「傳輸內容會被竊聽」(70 字變 67 字)。**規則本體沒動**:第二輪與第三輪的補丁各套在乾淨複本後逐檔比,不是註解的差異只有 SGC-12 的 `message` 那一行;改字後八種寫法重掃,命中跟改字前相同;逐條命中表 `hits-r3fold.txt` 跟 `r2fold/hits-r2fold.txt` 只差 SGC-12 訊息那一行(壞例被自己命中 33 處、已知誤報樣本 8 處、壞例 12 支、好例 18 支、接閘 3、覆核 0、停放 52、訊息字數 41 到 109 都沒變)。

**SGC-15 在單一語句的長呼叫鏈上的掃描秒數(資源席第 2 條;同一支輸出檔)。** 整支檔只有一個語句:`app` 後面接 N 個 `.MapGet("/a", h)`。

| 鏈長 N | 停放設定全部 14 條 | 只跑 SGC-15 | 只跑 SGC-17 | 接閘設定 |
|---|---|---|---|---|
| 2000 | 0.21 秒 | 0.19 秒 | 0.02 秒 | 0.02 秒 |
| 5000 | 1.19 秒 | 1.10 秒 | 0.04 秒 | 0.04 秒 |
| 10000 | 5.21 秒 | 4.90 秒 | 0.08 秒 | 0.08 秒 |
| 20000 | 23.69 秒 | 22.40 秒 | 0.15 秒 | 0.15 秒 |

鏈長加倍秒數約四倍,時間都花在 SGC-15(它的「沒有那三個字樣」對每一層呼叫的整段文字各比一次)。對照:平坦的 30000 行、每行一句 `app.MapGet("/a", h);`,只跑 SGC-15 是 1.43 秒、命中 30000 處——附錄 G 第五道原本的量法(目標寫法密集的三萬行檔)量出來會過關,量不到這種成長。

**〈回退〉與文件的幾處查證(`k1-k2-k8-查證.txt`、`k-csharp-r3.txt`)。**

- 條款綁的 17 支測試逐支對主線 `scripts/test_lumos.py`:主線已經有的只有 `t_csharp_rulepack_samples`(S6)與 `t_csharp_idioms_stop_recipe_allowed`(S20)兩支,其餘 15 支都是本計劃新增。所以〈回退〉裡「拿掉 Sn 的測試」只有 S6 那一支不能照字面做。
- 主線的 `check.py` 只加一行 `import stat`、沒有人用它時,`ruff check --select F401` 報「`stat` imported but unused」、結束碼 1。
- `grep -nE 'sgconfig-(unwired|review)\.yml' .lumos/lint.json` 的三種結束碼:宣告檔裡有這種宣告 0、宣告檔在但沒有 1、沒有宣告檔 2(另印「No such file or directory」)。
- 讀主線:技能文件〈檢查閘接法〉的〈時間預算〉那一條寫「調到單邊建置時間的三倍以上」;手冊 `10-資安護欄.md` 要加註的是〈五〉一張判斷表的一列與〈六〉一張修法表的兩列;`Systems/安全證據閘` 那一句的 `limitations` 是判定輸出裡每份證據的一格(`_secev_item_limits` 產生),不是登記檔的鍵。
- 複本(現行補丁加第三輪原型)跑 `python3.14 scripts/test_lumos.py -k csharp`:346 過、7 條斷言紅,紅的還是第一輪那 5 支地基測試。

**這次沒做的:** 本計劃的新測試仍然一支都沒寫;範圍 7 仍只有複本上的原型;「這一次逾時」那種原因是把逾時臨時調成 3 秒在函式層跑的,沒有等滿正式的 120 秒;ast-grep 0.51.1 作者沒跑(資源席與回滾席各自跑過);dotnet 與端點授權範本沒重跑;資源席量的輸出大小與 300 條規則的查詢秒數沒重跑;SGC-8、12、17 新列的誤報沒有量樣本外的比例。

## 範圍

編號跟修訂版三不同:修訂版三的範圍 6(改新增告警閘)已移到〈不做〉,原範圍 7(圖譜)現在是 6;7、8、9 是地基代碼審第二輪放行時併進來的三條。下面說「原範圍 5」「原範圍 6」都是指修訂版三的編號。設計審第一輪折入後(修訂版六)編號不變,改的是範圍 2 的 SGC-10、範圍 3 與 4 的文件放法、範圍 5 的處理方式、範圍 6 的摘要行、範圍 7 多一道、範圍 8 與 9 的釘法。設計審第二輪折入後(修訂版七)編號仍不變,改的是範圍 1 多一項逾時、範圍 2 的 SGC-8 與 SGC-10 與三條訊息、範圍 3 的端點識別字、範圍 5 的手冊改法、範圍 6 補範圍 8 與 9 的落點、範圍 7 的改法一與改法三。設計審第三輪折入後(修訂版八)編號仍不變,改的是範圍 1 逾時那一項的倍數、範圍 2 四條規則的說明與 SGC-12 的訊息、範圍 5「三張表」的說法、範圍 6 `Systems/安全證據閘` 多補一處字、範圍 7 改法二多一道「不是一般檔」與改法三「問不到」那一行的內容。

**落地時容易漏的兩件事(設計審第二輪整合席第 8 條;各範圍動手前先看):**

- **簽章**:範圍 2、7、8、9 都要改 `scripts/test_lumos.py`,這支檔在 `governance/anchor-baseline.json` 有錨,改了要 `anchor approve`。簽章要使用者在對話裡回「簽」才能代跑——開工時就列成交棒事項、先講清楚會改哪幾支測試,不要等推送被擋才問。
- **上線前查消費專案**:消費專案的宣告檔直接指到工具鏈工作樹裡的設定檔,規則包合進主線那一刻就生效。合併前在每個消費專案的根跑 `grep -nE 'sgconfig-(unwired|review)\.yml' .lumos/lint.json`(跟〈回退〉「消費專案」那一條同一道指令)。這道指令有三種結束碼(設計審第三輪回滾席第 8 條;〈實測〉十二實跑):0 是有宣告、印出那一行;1 是宣告檔在、沒有這種宣告;2 是那個專案沒有 `.lumos/lint.json`(grep 另印一行「No such file or directory」)——沒有宣告檔就是沒接回合結束檢查,當成沒宣告,不是出錯;拿結束碼寫腳本時 1 與 2 都算「沒宣告」。有專案宣告了停放或覆核設定(結束碼 0),先請它拿掉再合,否則它會立刻多被擋 11 條裡命中的那幾條。要查哪些專案由人列(工具鏈沒有名冊)。

1. **分析器配方與「接的時候要知道的事」**(只改文件:`skills/csharp-idioms/SKILL.md`〈檢查閘接法〉節尾加三級標題〈資安分析器配方〉,放在〈資安自寫規則〉之前、`## 選擇點` 之前,不碰〈回合結束檢查〉)
   - `Directory.Build.props` 或專案檔加 `<AnalysisModeSecurity>All</AnalysisModeSecurity>`(SDK 內建,不加套件)。
   - 建議加 SonarAnalyzer.CSharp。SecurityCodeScan 不建議:最新版 5.6.7 是 2022-09-05、預設分支最後一筆提交是 2022-11-11(2026-12-08 查)。
   - `.lumos/lint-project.json` 寫 `{"cs": ["{LUMOS} dotnet-sarif --project <專案檔> --out-dir {LINT_SARIF_DIR}"]}`。`ErrorLog` 不用自己寫。
   - **CA5404 管什麼、不管什麼**:只管 `RequireExpirationTime`、`ValidateAudience`、`ValidateIssuer`、`ValidateLifetime` 四個屬性。`RequireSignedTokens`、`ValidateIssuerSigningKey`、`RequireHttpsMetadata` 設成 false 沒有任何分析器告警(指到型錄〈資安涵蓋〉節的〈沒檢查的〉小節)。
   - **首次開分析器的兩種情況**:只改專案檔時整道不跑(b09);同時改到舊檔時,舊檔的存量告警會被當成新增而擋下(b10)。所以配方寫死一條:開分析器那一筆只改專案檔、單獨提交單獨推;被 b10 擋到就逐筆放行或拆提交。
   - **關規則或拿掉分析器**:同一批改動加 NoWarn 或拿掉分析器,新的壞寫法不擋、也沒提醒(b07、b08)。照實寫成現況;補這個洞的是獨立計劃(〈不做〉第 1 條),那份落地後再回來改這一段。
   - 專案有 `TreatWarningsAsErrors` 時先設成警告級(沒實測)。(2026-12-08 更正:[[Projects/CSharp資安第三方掃描_計劃]] 設計審第二輪實測,警告級的告警在警告當錯誤下照樣變成錯誤、建置失敗;要先只提醒得把新開的規則代號逐條加進 `WarningsNotAsErrors`。技能檔〈資安分析器配方〉那一句已照實改;這一句原字留著當紀錄。)
   - **建置慢到逾時時,整道算沒檢查到**(設計審第二輪資源席第 1 條):新增告警閘的整專案命令要把改動前、現在兩版各建置一次,都算在總預算 `lint_new.budget_sec`(預設 300 秒)裡;開跑後逾時記成環境類、自動放行並記帳,不擋(讀主線 `_lint_project_run_one`,訊息是「…那一版開跑後逾時(可調 lint_new.budget_sec)」)。配方寫明:大專案先量一次開了分析器的冷建置秒數(單邊),總預算不到它的三倍就調高 `budget_sec`——倍數用〈檢查閘接法〉既有〈時間預算〉那一條的講法(「調到單邊建置時間的三倍以上」)。**落地時整節只留一種倍數**(設計審第三輪整合席第 1 條:修訂版七這裡寫的是「兩倍再加還原套件的時間」,跟既有那一條放在同一節,讀的人會拿到兩個數字):新小節這一項不另寫數字,指到既有那一條,只補「開了分析器之後建置會變慢,要拿開了之後的秒數重算」與逾時代表什麼。放行紀錄裡看到「開跑後逾時」是沒檢查到,不是檢查過。席位在合成專案量到 2000 支檔、約 6 萬行冷建置 18.5 秒(十核機器;作者沒重跑)。
   - 小節裡不提自寫規則的代號(零散寫一個沒標是哪條規則的 `SGC-數字` 會被共用自檢報出來,〈實測〉八 M12)。
2. **第一批 11 條自寫規則入包**(地基的 `configs/ast-grep/csharp/`,已在主線;只加規則檔、樣本、型錄列、技能文件的字與測試期望)
   - **實作素材已經做好**:現行規則包補丁(證據目錄 `r3fold/第一批規則包_r3折入後_對主線3dd7780b0.patch`)裡有 11 支規則檔、12 支壞例、18 支好例,以及 `checks-catalog.md`、`SKILL.md` 的三處改動(型錄節首段補一句、型錄表加 11 列、技能文件〈回合結束檢查〉改一句加節尾新小節)。落地時規則檔與樣本照補丁的相對路徑加進主線;型錄與技能文件**不要整檔覆蓋**、照補丁那三處套(2026-12-08 裁定;主線這期間會動,上一輪工作中途技能文件就多過兩行),套不上就照差異手改;然後重跑一次共用自檢,以重跑結果為準。補丁對主線 3dd7780b0 套得上、自檢通過(〈實測〉十二)。補丁**不含**範圍 1、3、4 的文件(〈資安分析器配方〉小節、`test-templates.md`、型錄〈資安涵蓋〉節與節首段指路那一句),也不含下面「技能文件」那一項裡標了「落地時另加」的句子。
   - **哪 11 條**:SGC-6、7、8、10、11、12、13、14、15、17、18(id 與依據見附錄 B)。挑法照裁定:只收〈實測〉一 T1 有壞例命中的 13 條,扣掉不入包的 SGC-16 與延後的 SGC-9。
   - **代號不重編**:沿用修訂版三編好的號碼,SGC-9、SGC-16、SGC-19 到 SGC-25 留空(型錄節首段寫明保留、不拿去編別的規則)。理由:裁定與審查紀錄都用這些號碼指規則,重編會讓「SGC-16 不入包」這類句子指到別條;地基本來就有留空號的先例(SGC-4)。2026-12-08 裁定:留空號、不重編。
   - **級別:11 條全部放 `rules-unwired/<id>.yml`(停放)**,一條一支、檔名等於 id;`rules/`、`rules-review/` 不放任何資安規則,地基的 `rules-review/.gitkeep` 留著。升級線跟規則包同一條:樣本外判到 10 處以上、誤報一成以下才升(裁定);資安規則另外多四道條件,五道合起來與「升級一條規則要同步改哪些地方」寫在附錄 G(設計審第一輪折入四道,第二輪加第五道)。
   - **清單型的 `cs-auth-addauthorization-without-fallbackpolicy`(SGC-11)也放停放級**,嚴重度寫 info(停放級收各級)。它的用途是把每一處列出來給人看,連正確寫法也會中;放覆核級或接閘級時,帶著已知誤報樣本就過不了共用自檢(〈實測〉八 M4、M5 實跑;〈實測〉十重跑一次,3 個問題)。照現行自檢,帶已知誤報樣本的規則(SGC-11、13、15、17、18 五條)都沒有直接升級的路,要先收窄到樣本不中(附錄 G 第四道)。
   - **每支規則檔的形狀**(共用自檢逐項查,11 支實跑都過):`id` 以 `cs-` 開頭;一檔一條;`message` 以 `[SGC-數字]` 開頭,有半形分號與「改用」或「改成」、不超過 120 字、不含 `$`;八項檔名樣式的規則層 `ignores`(清單見〈實測〉八),不用目錄名;`severity` 10 條 warning、清單型 1 條 info。
   - **規則本體:SGC-8、SGC-10 改過,其餘 9 條不動。** 9 條的 `rule:` 跟工作九量過樣本外的原型解析後相同(只有 YAML 排版不同)。寫樣本與設計審第一輪發現的誤報與漏的形狀(〈實測〉八、十)這一版只寫進規則檔頭與型錄的「已知漏與誤報」欄、不收窄也不擴充這 9 條——改了形狀,先前樣本外的量測就不算數。**SGC-10 是例外**(設計審第一輪,正確性席第 1 條):原型抓的 `AllowAnyOrigin()` 配 `AllowCredentials()` 框架啟動時就丟例外、上不了線(〈實測〉十),留著等於每一次命中都是抓不到真問題的告警,所以從規則拿掉;只留判斷一律回 true 的 `SetIsOriginAllowed` 配 `AllowCredentials()`,並多認括號 lambda、區塊 lambda、匿名委派。代價:工作九對這一條的樣本外量測不再算數,升級前要重量(寫在規則檔頭)。SGC-10 仍然認不到的寫法(判斷函式是具名方法或變數、判斷內容繞一圈才回 true、政策分好幾個敘述組起來)列在規則檔頭與型錄。**設計審第二輪再補兩處**(〈實測〉十一):SGC-10 多認政策鏈後面直接接 `.Build()` 與鏈尾是 `SetIsOriginAllowedToAllowWildcardSubdomains()` 兩種(這條的量測本來就要重做,多認不多付代價);SGC-8 的正規式加 `(?s)`,等號後或參數列後換行的 lambda 也認(自動排版常把長行折在這裡)。SGC-8 改後認得的只會比原來多,工作九對它的樣本外量測只能當下限、升級前重量(寫在規則檔頭)。**SGC-7、15、18 改的是訊息、不是規則本體**,量測不受影響:原訊息對某些命中給的是做不到或不對的修法(SGC-7 對刻意給前端讀的 Cookie 說「只有開發環境才關」;SGC-15 把中介軟體分支叫成最小 API 端點;SGC-18 叫 `Response.Redirect` 改用它沒有的 `LocalRedirect`),新訊息在附錄 B2。**設計審第三輪規則本體一條都沒動**(〈實測〉十二),只改一條訊息、補四條的說明:SGC-12 的訊息原本說「權杖與金鑰資訊會被竊聽」,而這條規則會中任何名字以 `Endpoint` 結尾的屬性(實跑:內網的物件儲存、遙測端點),跟權杖無關,改成「傳輸內容會被竊聽」;SGC-8、12、17 補實跑到的誤報與漏,SGC-15 補掃描秒數的限制(寫在哪見下面「型錄列」那一項)。**SGC-13 多一道升級條件**(2026-12-08 裁定):照原樣停放入包、留已知誤報樣本;要升級(離開停放級)之前,先把規則收窄到「字面字串是設定鍵名」那種寫法不中,收窄後重量樣本外、過了升級線才升。這一道現在是附錄 G 五道升級條件裡第四道的一個例子(範圍 6 寫進 `Systems/csharp規則包`)。
   - **樣本**:每條規則有 `samples/bad/<規則 id>/*.cs`(停放設定掃至少被這條命中一處)與至少一支不是 `review-fp-` 開頭的 `samples/good/<規則 id>/*.cs`。好例被任何一級的任何規則命中都算問題(地基四條也在內),所以好例避開別條規則會中的形狀;五種已知誤報各留一支 `review-fp-` 開頭的好例(`--fp-must-hit` 下一定要被停放級命中):後備政策設在別處(SGC-11)、字面字串是設定鍵名(SGC-13)、授權掛在群組(SGC-15)、最小主機自動補中介軟體(SGC-17)、先用 `Url.IsLocalUrl` 檢查過(SGC-18)。SGC-10 多一支一般好例 `FrameworkRejectsAnyOrigin.cs`。第二輪加的:SGC-8 的壞例多兩處換行寫法,SGC-10 的壞例多三處(接 `.Build()` 兩種、萬用子網域鏈尾一種)、好例 `CorsNamedOrigins.cs` 多一個接 `.Build()` 但沒帶憑證的方法。已知漏這一版只寫成文字(規則檔頭與型錄),不放樣本;升級前才補已知漏樣本(附錄 G 第三道)。
   - **型錄列**:`skills/csharp-idioms/checks-catalog.md`〈告警型錄〉加 11 列(欄位照現有表頭;「已知漏與誤報」欄照〈實測〉十、十一、十二重跑過的結果寫;第三輪補的四列,規則檔頭與型錄寫同樣的內容——SGC-8:誤報三種(測試專案裡給自簽憑證用的一律回 `true`,規則不分測試碼與產品碼;`nameof(…DangerousAcceptAnyServerCertificateValidator)`;拿它做 `==` 或 `!=` 比較的守衛寫法)、漏一種(用 `+=` 累加回呼);SGC-12:誤報補內網主機名的 http 端點(容器或服務名);SGC-17:誤報補「認證註冊包在專案自己的擴充方法裡」與「`UseAuthorization()` 本身寫在擴充方法本體裡」(規則只認字面的 `UseAuthentication()`);SGC-15:補一條掃描秒數的限制(單一語句的呼叫鏈越長,秒數隨鏈長平方成長);SGC-11 與 SGC-15 兩列寫明同一條限制:「沒提到某個字樣」比的是整個呼叫的文字,註解、字串、識別字片段都算);節首段補一句:SGC-6 起是資安規則、全部停放,SGC-9、SGC-16、SGC-19 到 SGC-25 編過號沒入包、代號保留。
   - **技能文件**:〈檢查閘接法〉節尾加三級標題〈資安自寫規則〉——寫明全部停放、照範本只宣告 `sgconfig.yml` 時不會載到、真正會擋的是分析器、關簽章驗證沒有任何機檢;11 條各寫一次「`規則 id`(型錄代號 SGC-n)」(地基測試要求每個標註在整份文件恰好一次)。〈回合結束檢查〉「停放級…有三條」改成「通用的有三條(另有 11 條資安規則,列在〈檢查閘接法〉節尾的〈資安自寫規則〉)」。小節裡不寫 `sgconfig-unwired.yml` 這個檔名(範圍 9 的負向斷言會查)。技能文件裡寫資安規則條數的地方(現行補丁有 4 處「11 條」)由 S7 的測試對實際的 `cs-auth-` 規則檔數,免得日後撤掉或加一條時數字沒跟著改(〈實測〉十:撤一條後自檢照過、4 處舊數字還在)。〈回合結束檢查〉「接閘級目前只有 `cs-empty-catch`…」那一句同樣由 S7 對 `rules/` 底下實際的規則(設計審第二輪整合席第 4 條:日後把一條資安規則升到接閘級時,這一句沒有東西提醒要改)。**落地時另加一句**(不在現行補丁裡;資源席):〈回合結束檢查〉講「產生碼的檔名不送掃」的地方補「但檔案超過大小上限(預設 60000 行或 5000000 位元組)時,會先被『檔太大沒被檢查』擋下,這一步在看檔名之前;很大的產生碼檔(例如產生出來的 API 客戶端)第一次提交要照訊息逐檔放行一次」(〈實測〉十實跑)。
   - **地基測試的期望要跟著改**(2026-12-08 在主線讀 `scripts/test_lumos.py`,〈實測〉九;加了規則不改就紅,這是地基刻意的分級釘):
     - `_CSPACK_LEVELS` 加 11 條、都標 `rules-unwired`(`t_csharp_rulepack_samples` 斷言讀到的分級整張表相等)。
     - `t_csharp_rulepack_samples` 比輸出字樣「4 條規則」「停放 3」→ 改成 15、停放 14。
     - `t_csharp_rulepack_good_cross_rule` 斷言「已知誤報樣本只有 `cs-task-result/review-fp-ActionResult.cs`」與「停放級命中它們的規則集合等於 `{"cs-task-result"}`」→ 改成 6 支檔、6 條規則(清單在〈實測〉八)。
     - `t_csharp_rulepack_messages_cite_catalog` 斷言代號清單等於 SGC-1、2、3、5 → 加 11 個。
     - `t_csharp_rulepack_catalog_table_checks`、`t_csharp_idioms_skill_covers_all_rules` 的前置斷言寫死規則數 4 → 改成從規則檔數。
     - `t_csharp_rulepack_unwired_dir`、`t_csharp_rulepack_ignores_filename_only` 沒有寫死條數,都是對 `_CSPACK_LEVELS` 逐條跑,所以上面第一項改完它們就會涵蓋 11 條新規則、不用另改期望(讀碼加暫存區模擬,〈實測〉九;落地時實跑確認)。第 5 層的 SGC-4 也會改同一批期望,後合的那邊重對。
   - 行為測試範本在範本檔裡的節編號是 T1;SEC00–SEC03 是那一節裡四支檢查印在失敗訊息上的標籤,不是規則包的告警代號。
   - 不加新機制:這一項用的全是地基已有的東西。
3. **端點授權行為測試範本**(只改文件:新檔 `skills/csharp-idioms/test-templates.md`(新增),一節 `## T1 端點授權`;程式碼是工作二十七報告 (a) 節那一份改三處,全文在證據目錄 `r2fold/T1範本全文_r2.cs.txt`(2026-12-09 補注:技能檔現在的 T1 程式碼比這一份多一行 `using Xunit;`,逐字比對的測試改比 `governance/review-reports/CSharp資安靜態檢查/evidence/realrun/T1範本全文_補using.cs.txt`;這一份原樣留著。原因與範圍見 [[Projects/CSharp分析器配方_計劃]] 範圍 3)。設計審第一輪後改:原本放在另一支總表檔的附錄;第二輪改端點的識別字)
   - **放法比照 Kotlin**(架構對齊席第 2 條):Kotlin 的行為測試範本在 `skills/kotlin-idioms/test-templates.md`,一組範本一節、標題 `## T<n> <名稱>`,型錄寫「範本 T<n>」指過去。C# 照做:檔名相同、節標題 `## T1 端點授權`,型錄〈資安涵蓋〉節的「誰抓」欄寫「範本 T1」。之後再有 C# 的行為測試範本就接著編 T2。
   - **不接共用自檢的範本節核對,改用測試守指路**:共用自檢的 `template_problems` 讀的是 Kotlin 主型錄的十欄表與它自己的範本清單常數,告警包那條路沒有對應的欄位(〈實測〉十讀碼);要接上得加命令列參數與型錄欄位,違反〈不做〉第 9 條。所以由測試守兩件事(S24):範本檔有 `## T1` 這一節(用共用自檢現成的 `template_sections` 認節)、節裡有四支檢查的標籤;型錄〈資安涵蓋〉節每一個「範本 T<n>」都對得到範本檔的一節。
   - 四支檢查:
     - **SEC00 空轉防呆**:一個路由端點都沒列到就紅,自訂訊息寫明原因。它寫在共用的取端點函式裡,所以沒端點時三支測試全紅。
     - **SEC01 沒掛授權**:每個路由端點要有 `IAuthorizeData` 或 `IAllowAnonymous`。有後備政策時這支不查。
     - **SEC02 匿名白名單**:帶 `IAllowAnonymous` 的端點,它的識別字(下一項)要在白名單裡。有後備政策時這支照查——那時匿名端點是唯一的缺口。同一支裡先查一件事:含匿名端點的識別字被兩個以上的端點共用就紅(白名單靠識別字認端點,共用時一項會放行好幾個)。
     - **SEC03 白名單過期**:白名單裡每一項都要對得到一個現存的匿名端點,免得日後同路由的新端點默默被放行。
   - **端點的識別字**(設計審第二輪,邊界席第 5 條):每個 HTTP 方法一條「方法 /路由樣板」,沒宣告方法的寫 `ANY`;控制器動作再接「 [控制器.動作]」(取自端點中繼資料的 `ControllerActionDescriptor`)。例:`GET /health`、`GET /api/public/version [Public.Version]`、`ANY /{controller=Home}/{action=Index}/{id?} [Home.Index]`。白名單填的就是這個字串;測試紅的時候訊息會印出來,照抄即可。
     - 為什麼要接控制器與動作:傳統路由(`MapControllerRoute`)下每個動作的路由樣板文字相同、也沒有方法,舊範本的識別字整個控制器都一樣,白名單一項就放行所有匿名動作。實跑:新增一個匿名動作 `DebugDump`,舊範本在有後備政策的專案三支全綠(〈實測〉十一)。
     - 仍然分不開的形狀讓它紅、不默默放行:識別字相同的端點裡有匿名的(同方法同樣板註冊兩個端點、靠請求標頭或查詢字串分版本;不同區域裡同名的控制器動作),SEC02 報「共用同一個識別字…這種形狀範本不支援」。專案要用就自己改 `Keys`,接上分得開的東西(區域名、版本)。識別字相同但都掛授權的不管(實跑全綠)。
     - 取端點時濾掉不參與請求比對的端點(中繼資料帶 `ISuppressMatchingMetadata` 且 `SuppressMatching` 為真):傳統路由會多產生一個只用來產生連結的端點,它沒有授權中繼資料也打不到,舊範本的 SEC01 會把它點名(假紅,實跑)。
     - 白名單的格式因此跟工作二十七那一版不同(控制器動作多了方括號那一段)。這份範本還沒發出去,沒有既有的使用者要搬;日後再改識別字格式,照舊格式填的白名單會讓 SEC02、SEC03 一起紅,照訊息重填。
   - **四個使用前提**(寫在 T1 節開頭、範本程式碼之前):最上層語句的 `Program.cs` 結尾要有 `public partial class Program { }`,測試專案引用 `Microsoft.AspNetCore.Mvc.Testing`;要看到失敗訊息,`dotnet test` 要帶 `--logger "console;verbosity=normal"`;白名單要專案自己填(填端點的識別字);識別字相同而有匿名端點的形狀範本不支援,會直接紅。
   - 另註明:啟動時會連資料庫或外部服務的,先在 `WebApplicationFactory` 換成測試替身。範本只查「有沒有掛」,不查「掛得對不對」。
   - 節裡寫明:範本要專案自己貼進測試專案、接進自己的測試流程才有用;工具不檢查它在不在、有沒有人跑(整合席第 5 條;同一句也列進〈沒檢查的〉)。
4. **資安涵蓋總表**(改文件:`skills/csharp-idioms/checks-catalog.md` 尾端加二級標題〈資安涵蓋〉一節;不另開檔。設計審第一輪後改,翻 2026-12-08 裁定第 12 項;兩席意見相反,編排者裁,見〈已裁定〉第三張表)
   - **為什麼併進型錄**(架構對齊席第 3 條):Kotlin 沒有獨立的資安總表,「誰抓」就是主型錄的「現成規則」欄,現成工具的檢查、資安包的檢查與自寫規則混放在同一支檔;併成一支檔少一處要同步,`Systems/csharp規則包` 的 `about_code` 也不用多列一支。共用自檢 `--alert-pack` 只比 `--catalog-section` 指的〈告警型錄〉那一節,多一節不影響它(〈實測〉十在複本試併過:告警包、C# 選擇點包、Kotlin 整套三種自檢都照過,`-k csharp` 的測試併檔前後紅綠相同)。
   - **位置與形狀**:放在〈告警型錄〉之後、當最後一節(不插在中間,免得動到既有各節的相對位置)。節首段、一張表、一個三級標題〈沒檢查的〉。檔頭「這支檔有四張表」那一句改成五張並點名新的一節(沒有測試釘這一句,〈實測〉十)。
   - **節首段寫三件事**:這一節回答「這種錯法誰抓」、不是代號型錄,自寫規則每條代號的正式那一列在〈告警型錄〉,這裡只引同一個代號與規則 id;「誰抓」欄的寫法規矩(下一項);行為測試範本在同資料夾的 `test-templates.md`、用「範本 T<n>」指過去。〈告警型錄〉節首段補一句指到這一節(「哪種資安錯法誰抓、哪些沒檢查,見本檔〈資安涵蓋〉節」;這一句不在規則包補丁裡,落地時另加)。兩節對不對得上由 S15 的測試守(共用自檢不讀這一節)。
   - **每列五欄**:錯法、誰抓(分析器代號/自寫規則的代號與 id/範本 T<n>/沒人抓)、級別、出處、實測狀態。「誰抓」欄寫分析器代號時,只有拿那種壞寫法實跑過會報的(例 CA5404 對 `ValidateLifetime = false`、Sonar S4830 對一律回 true 的憑證回呼)才寫成「抓」;沒實跑過的一律寫「可能,沒實跑」,官方說明原文有寫判斷條件的把條件抄在實測狀態欄(照 [[Systems/kotlin規則包]] 的 WHY:只確認代號存在不算涵蓋;那條 WHY 也收「有寫明判斷條件的原文」,這裡取比較嚴的一邊,因為修訂版五就是在讀原文這一步出的錯)。官方原文寫明管的是別的型別或別的屬性的,寫「不管」並在實測狀態欄註明是讀原文。各分析器代號這一輪逐條回官方規則頁重核過,能寫成哪一種列在附錄 F,總表照附錄 F 寫(正確性席第 2 條)。
   - 「排在 `UseRouting` 前面的 `UseAuthorization`」那一列直接指微軟內建分析器 ASP0001,不指自寫規則(SGC-16 不入包)。
   - 「任何來源都允許又帶憑證的 CORS」拆成兩列:`AllowAnyOrigin()` 或 `WithOrigins("*")` 配 `AllowCredentials()` 寫「框架啟動時丟例外,上不了線(2026-12-08 實跑)」;判斷一律回 true 的 `SetIsOriginAllowed` 配 `AllowCredentials()` 指 SGC-10。
   - 第二批與延後的 8 條(附錄 B)在總表裡寫成「還沒有檢查」,不寫代號(免得讀的人以為規則包裡有)。
   - 〈沒檢查的〉小節(附錄 C)。
   - 四列草稿與〈沒檢查的〉開頭兩項在證據目錄 `r1fold/併檔試跑_新節草稿.md`(試併用的,不是定稿)。
5. **資安證據閘:這一版只寫限制,不出登記範例**(改文件 `skills/lumos-project-notes/commands/10-資安護欄.md` 四處:加一段「靜態分析報告:閘看不到規則有沒有生效」,另在兩張既有的表共三列各加一句指過去(〈五〉判斷表一列、〈六〉修法表兩列);段裡用 C# 的 Roslyn 報告當例子;`_secev_*` 程式不改;不加夾具測試)
   - 寫明三件事(都是工作二十七實跑到的):Roslyn 報告的工具名是編譯器名(`Microsoft (R) Visual C# Compiler`)、不是分析器套件名,版本要抄 `runs[0].tool.driver.version` 的全字串含括號那段;閘只比工具名與版本,宣告的規則有沒有載入、有沒有被關它看不到,**會把沒載入規則的報告判成合格**(情境 8);規則列在報告的 `driver.rules` 裡不等於有啟用(〈實測〉五)。
   - **適用範圍不寫成只限 C#**(整合席第 1 條):閘只比工具名與版本這件事,別的工具的報告一樣會假合格(另一種工具的重現在證據目錄 `r1fold/repro_semgrep_shape.py.txt` 與它的輸出;素材出自〈不做〉第 2 條那份獨立計劃素材)。段落先講通則,再用 Roslyn 當例子寫上面三件事。修閘本身仍留給獨立計劃。
   - **新段放哪**(設計審第二輪,整合席第 1 條):〈四、收證據〉節尾——「報告檔與收據一起提交進版控」那一句之後、`## 五` 之前,用一行粗體小標(這一節既有的寫法),不新開二級標題,免得動到〈一〉到〈七〉的編號與別處「見〈五〉」這類指路。
   - **「先不登記」指兩件事都不做**:不把靜態分析工具列進工具清單 `.lumos/security-tools.json`,也不放 `static_analysis` 種類的證據項。獨立計劃(暫名「資安證據閘核對規則有沒有生效」)落地前,新段照下面三種情況寫該怎麼辦(每一步閘回什麼,是直接呼叫主線的判定函式跑出來的,〈實測〉十一;沒有建專案跑整條指令):
     - **登入與權限類的護欄**(威脅類別 `authn-identity`、`authz-object`):最低證據種類本來就沒有靜態分析,不用登記這類報告,`required_evidence` 不要寫 `static_analysis`。
     - **輸入注入、檔案處理類的護欄**(`input-injection`、`file-handling`),而工具清單裡沒有靜態分析類的工具:閘照威脅類別表的替代欄判——不要求靜態分析,改成行為證據要對每個危險輸入點(或檔案處理點)各有一個惡意反例,審查紀錄多蓋「人工核對範圍」`manual_check_scope`(要使用者簽)。這是正路:不要為了這份報告去登記工具。
     - **同一類護欄,但工具清單已經有靜態分析類的工具**(專案為別的用途登記過):閘要 `static_analysis`,沒有就回 `missing:no_evidence`。**這是照實的結果,不是待修的錯**:不要為了補這一格去登記一份閘核對不了的報告。真的登記了,也**不要簽「校準樣本有代表性」**(`calibration_representative`):這個判斷問的是「拿來校準的樣本能不能代表真的掃到東西」,閘核對不了規則有沒有生效時,人沒有依據說它有代表性;不簽,閘回 `missing:human_review_missing`,同樣是照實的結果。兩種情況要先放行,都走〈六〉既有的例外(使用者在核可鏈簽,最長 30 天),不是去補簽。
   - **兩張既有的表共三列各加一句,免得照表走又走回去簽**(設計審第三輪回滾席第 7 條:修訂版七寫「三張表」,實際是兩張表、三列,照「三張」找的人會去找不存在的第三張):〈五〉判斷表 `calibration_representative` 那一列的「什麼時候要」欄加「閘核對不了規則有沒有生效時不要簽,見〈四〉節尾」;〈六〉修法表 `missing:no_evidence` 那一列的修法加「缺的是靜態分析時先讀〈四〉節尾,不要為了補這一格登記閘核對不了的報告」;`missing:human_review_missing` 那一列的修法加「缺的是 `calibration_representative` 時不要請使用者簽,見〈四〉節尾」。這三列原有的字不改。修訂版六只說「加一小段」,照它實作會這樣走:專案先不登記 → 閘回 `missing:no_evidence` → 修法表叫它收證據 → 登記 Roslyn 報告 → 閘回 `missing:human_review_missing` → 修法表叫使用者去簽,簽了就是情境 8 的假合格。修訂版五這裡寫的是「在該項證據的 limitations 寫明」——登記檔的證據項沒有這個欄位(〈實測〉十讀碼),第一輪已改掉。
   - ast-grep 報告不能當資安證據(沒有 `invocations`)。
   - 修訂版三放在這一項的登記範例、人工核對指令、夾具測試(情境 1–7、9)都跟著獨立計劃走(素材檔見〈不做〉第 2 條);夾具測試不留在這份(2026-12-08 裁定)。
6. **圖譜**
   - `Systems/csharp規則包`(已在主線,地基已把告警規則包寫進它):用 `lumos append` 把 11 支規則檔與 `skills/csharp-idioms/test-templates.md`(新增) 加進 `about_code`(`checks-catalog.md` 本來就在裡面,併進去的〈資安涵蓋〉節不用另加);`responsibility` 與正文裡「首批 4 條」的說法更新成含資安規則。摘要行寫這幾行(文字照附錄 G 的五道條件):
     - 一行資安分級的 WHY:11 條全停放、清單型不放覆核的理由,`[出處:]` 指本計劃、`[因:]` 寫 M4、M5 的實跑。
     - 一行升級條件的 RULE:資安自寫規則要離開停放級,除了地基那條 RULE 的「樣本外判到 10 處、誤報一成以下」,還要先補齊逐項拿掉規則條件的改壞證據、每一項已知漏各有一支已知漏樣本、帶已知誤報樣本的先收窄到樣本不中、要進回合結束檢查的先量大檔上的掃描秒數;`[依據:審計]`、`[since:]` 與 `[confirmed:]` 都寫落地日(設計審第二輪整合席第 8 條:沒有 `[confirmed:]` 的 RULE 只算線索,當不了升級門檻;之後每次照 REVISIT 重量時更新這一格)、`[retire:when-gone:skills/csharp-idioms/checks-catalog.md::cs-auth-]`(型錄裡沒有資安規則了就撤)。這是補充地基的 RULE、不是第二條升級線(地基那條管數字,這條管數字以外要先備齊什麼)。
     - 一行 WHY:逐項改壞證據為什麼停放時不做、升級前才做(`[出處:]` 2026-12-08 裁定採乙;`[不選:]` 這一版就補——重量時規則形狀還會動)。
     - 一行 PITFALL:帶已知誤報樣本的規則搬進接閘級或覆核級,共用自檢就不過(`[repro:]` 寫「把 `cs-auth-minimal-endpoint-without-authorization.yml` 搬進 `rules/` 跑共用自檢,3 個問題」;`[修法:]` 先收窄到樣本不中、樣本改名成一般好例、重量樣本外)。SGC-13 設定鍵名誤報是其中一例,不另寫一行。
     - 一行 PITFALL:SGC-10 原型抓的 `AllowAnyOrigin()` 配 `AllowCredentials()` 是框架啟動就擋的寫法(`[出處:]` 設計審第一輪;`[根因:]` 寫規則時只讀了文件的警告句、沒實跑;`[防回歸:]` 好例 `FrameworkRejectsAnyOrigin.cs`)。
   - `Systems/kotlin規則包`(共用自檢 `check.py` 的家):兩行 PITFALL——`--alert-pack` 下 `--catalog`、`--skill` 指的檔或規則檔讀不了時原本噴 traceback(`[test:]` 綁 S19 的測試);規則檔放成自檢讀不到、掃描工具卻照載的樣子(副檔名 `.yaml`、放子資料夾、分隔線後面帶註解、檔頭 BOM 而 `id:` 在第一行、`id :`)時,原本自檢照樣通過(`[test:]` 綁 S23 的測試;`[修法:]` 跟掃描工具實際載入的清單對)。另加一行 WHY:為什麼問掃描工具、不在自檢裡補找檔規則(`[出處:]` 本計劃設計審第一、二輪;`[因:]` 逐種補連兩輪被打穿;`[不選:]` 多認 `.yaml` 與往子資料夾找——擋不到帶註解的分隔線,下一種也擋不到;`[代價:]` 靠 `--inspect entity` 的文字輸出,格式沒有相容承諾,解析不到就報問不到)。
   - `Systems/安全證據閘`:兩行 PITFALL——Roslyn 的工具名是編譯器不是分析器、版本要寫全字串;校準只比工具名與版本、規則沒載入也判合格(出處寫工作二十七情境 8;`[repro:]` 指證據目錄 `r1fold/repro_semgrep_shape.py.txt` 那支不靠小專案的重現,整合席第 6 條:原本要指的 secrepo 情境分支已經不在)。另外用 `lumos append` 把 `skills/lumos-project-notes/commands/10-資安護欄.md` 加進這一篇的 `about_code`(架構對齊席第 4 條:這支手冊檔現在沒有任何一篇管;文件檔機械上不要求有家——「每支檔有家」只查程式副檔名——但同資料夾的 `06-代碼審與推送.md` 有列進別篇的先例,這次改到它就順手認家)。**同一篇現有的一句順手補字**(設計審第三輪整合席第 3 條):正文有一句「…機械上都分不出來,寫進每份證據的 limitations,由 review 的 report_provenance…承擔」。那裡的 `limitations` 是 `lumos security evidence` 判定輸出裡每份證據的一格,工具自己填(讀主線 `_secev_item_limits`),不是登記檔證據項的鍵——登記檔多帶這個鍵會被判 invalid(`_SECEV_ITEM_KEYS` 沒有它,範圍 5 因此不用這個詞)。席位把這一句讀成「叫人往登記檔寫」;原句不是這個意思,但沒看過程式的人確實會這樣讀。改法:在「寫進每份證據的 limitations」後面加一個括號「(判定輸出的欄位,工具自己寫;登記檔的證據項沒有這個鍵,不要手填)」,原句其餘不動、不刪(它講的限制都還成立)。這一版只寫要怎麼改,實際改筆記留到實作。
   - `Systems/linter精選目錄`:C# 段加資安分析器列。
   - `Systems/回合結束寫法檢查`(設計審第二輪整合席第 5 條;範圍 8 的落點):一行 PITFALL——照技能文件範本接的專案,範本命令的 `--format sarif` 被改成別的值、多寫一個、或加上 `--json`,每一回合都變成「沒檢查到、自動放行」,不報錯也不擋(`[出處:]` 本計劃〈實測〉八、十;`[根因:]` 白名單對 `--format` 的值不設限,而掃描工具只收 `github`、`sarif`;`[test:t_csharp_idioms_stop_recipe_allowed]`)。
   - 範圍 9 的落點也在 `Systems/csharp規則包`(技能文件與型錄的家):一行 WHY——技能文件的負向斷言只當一張列得出來的黑名單、不宣稱擋得住所有矛盾(`[出處:]` 2026-12-08 裁定第 9 項;`[因:]` 原型五種改壞抓到四種,同一個子句裡接相反的話擋不到;`[不選:]` 只留整句釘——另起一句說可以接停放級時照綠;`[test:t_csharp_idioms_skill_no_contradiction]`)。
   - [[Projects/CSharp後端平移總路線_計劃]] 第 4 層那一列:落地時把「OAuth2/JWT 等資安靜態檢查」的進度改成實際落地的範圍(整合席第 4 條)。
7. **共用自檢讀檔失敗不要噴 traceback、規則清單要跟掃描工具對得上**(改 `configs/ast-grep/kotlin-android/check.py`;地基代碼審第二輪放行時留下的第一條,加 2026-12-08 裁定併進來的規則檔那一種,再加設計審第一輪併進來的「有規則檔卻讀不到 id」——第二輪換成跟掃描工具實際載入的清單對)
   - 現況(〈實測〉八、九):`--alert-pack` 下三種檔讀不了時輸出都是一整段 traceback,結束碼剛好也是 1——`--catalog` 指的型錄檔、`--skill` 指的技能文件(`_alert_read` 裡 `read_text` 丟的 `PermissionError` 沒人接),以及規則包裡的規則檔(`_load_rule_dirs` 逐檔 `read_text`,讀不了丟 `PermissionError`、不是 UTF-8 丟 `UnicodeDecodeError`,都沒人接)。型錄檔與技能文件「檔不在」「不是 UTF-8」兩種已經會回一行問題。
   - 改法一(型錄檔、技能文件):`_alert_read` 讀之前先 `os.stat`(跟著符號連結)分清楚——路徑不存在(含壞掉的符號連結),照舊回「不在」;`stat` 自己丟別的 `OSError`(上層目錄沒權限),回「讀不到<型錄檔或技能文件>(<例外類別名>:<系統給的原因>):<路徑>」;是資料夾,回「<型錄檔或技能文件>是資料夾、不是檔:<路徑>」;**不是一般檔**(具名管道、裝置、socket),回「<型錄檔或技能文件>不是一般檔(具名管道、裝置這類不讀):<路徑>」、不去開它;其餘才去讀,讀的時候丟 `OSError`(`PermissionError` 是它的子類)回「讀不到…」,不是 UTF-8 照舊。都跟原有兩種同一個出口 `(None, (tag, 問題))`;呼叫端不用改,`compared` 那一格照舊是 false。主線現況是資料夾、壞連結、沒權限三種都報「不在」(邊界席第一輪第 2 條,〈實測〉十),看的人會去找一支其實在的檔。「不是一般檔」這一道是設計審第二輪加的(邊界席第 4 條):修訂版六的寫法是「不是資料夾、存在就去讀」,指到具名管道時開檔會一直等另一端,原型實跑 15 秒沒結束;主線先看 `is_file()`,不會卡——所以那是第一輪的改法帶進來的退步(〈實測〉十一)。措辭照同一支檔裡鄰居的寫法「讀不到X(類別名:原因)」(架構對齊席第一輪第 1 條)。
   - 改法二(規則檔讀不了):`_load_rule_dirs` 加選填參數 `errors`(預設 `None`)。有傳清單時,逐檔讀之前先 `os.stat` 看它是不是一般檔(比照改法一;設計審第三輪邊界席第 1 條):不是(具名管道、裝置、名字剛好以 `.yml` 結尾的資料夾)就加一筆「規則檔不是一般檔(具名管道、裝置、資料夾這類不讀)」、跳過、不去開它。修訂版七沒有這一道:規則目錄裡有一支具名管道時讀檔會一直等另一端,原型實跑 15 秒沒結束、一行輸出都沒有(主線也一樣會卡;掃描工具自己不載這種檔、不受影響,〈實測〉十二)。有傳清單時,某支規則檔讀不了(`OSError`)或不是 UTF-8(`UnicodeDecodeError`),就往清單加一筆、跳過那支檔、繼續讀其他檔;一筆的形狀跟其他問題一樣是(誰, 問題):誰 = `<級別目錄>/<檔名>`(例 `rules-unwired/cs-auth-config-flag-false.yml`),問題 = 「讀不到規則檔(<例外類別名>:<系統給的原因>)」、「規則檔不是 UTF-8:第 N 個位元組讀不了(<原因>)」或上面那句「規則檔不是一般檔(…)」。沒傳時照舊讓例外往上丟(也不做「是不是一般檔」那一步:Kotlin 整套那條路一個字不變,它遇到具名管道照舊會卡,不在這份範圍)。`alert_load_rules` 多一個同名選填參數轉傳;`alert_pack_problems` 傳一個清單進去,把收到的併進問題清單。「誰」用級別目錄加檔名而不是角括號標記:這時候還沒讀到規則 id、只有檔名可以點名,而且同一支自檢已有拿設定檔檔名當「誰」的先例(`sgconfig-unwired.yml: 載到不屬於…`)。
   - 改法三(規則清單跟掃描工具對;設計審第二輪換形狀,取代第一輪的「逐檔看有沒有讀到 id」):`alert_sample_problems` 開頭多呼叫一支 `_alert_loaded_problems`。它對三份設定檔各問一次掃描工具實際載入哪些規則,跟自檢從那一級目錄讀到的規則名稱比,兩個方向都要對上。
     - **怎麼問**:新函式 `loaded_rule_ids(sg, 設定檔)` 跑 `ast-grep scan --config <設定檔> --inspect entity <設定檔自己>`——掃的對象是那份設定檔(一支 YAML,C# 規則不會去比它),只為了讓工具把載入的規則印出來;從標準錯誤讀每條規則一行的 `sg: entity|rule|<id>: finalSeverity=…` 與條數那一行的 `effectiveRuleCount=N`。讀到的名稱數要等於 N,否則當成問不到。嚴重度寫 `off` 的規則掃描工具不會列出來(只算進 `skippedRuleCount`;0.51.2 實跑),所以讀清單時不另外濾嚴重度——原型有一道「嚴重度是 off 的不算」的過濾,走不到,落地時刪了(見〈實作紀錄〉)。逾時沿用同檔既有的掃描逾時。
     - **比出來的問題**:掃描工具載了、自檢沒讀到 →「<設定檔>: 掃描工具載入了自檢沒讀到的規則:<id>(規則檔要直接放在 <級別目錄>/ 底下、副檔名 .yml、一檔一條、id: 頂格寫且冒號前不留空白、檔頭不帶 BOM)」;自檢讀到、掃描工具沒載 →「<設定檔>: 自檢讀到、掃描工具卻沒載入的規則:<id>」。括號裡那一串就是自檢讀得到的放法,等於把「規則檔要怎麼放」變成會被檢查的規矩:不照放的一律報、叫人改回來,而不是讓自檢去學每一種放法(〈不做〉第 18 條)。
     - **蓋到哪些**(原型實跑,〈實測〉十一):副檔名 `.yaml`、放在子資料夾、分隔線後面帶註解、檔頭 BOM 而 `id:` 在第一行、`id :`、一支檔裡第二份文件沒有 id(掃描工具把它載成前一條的名字加 `-1`);反方向的符號連結規則檔、嚴重度寫 `off`。
     - **問不到時不當通過**:掃描工具跑不起來、逾時、這一版不認得 `--inspect entity`、規則檔寫壞讓掃描工具整份載入失敗、或輸出解析不到,每份設定檔報一行「<pack>: <設定檔> 問不到實際載入的規則清單(<這一次的原因>;常見原因:規則檔寫壞、掃描逾時、ast-grep 跑不起來,或這一版沒有 --inspect entity):沒核對到,不算檢查過」,結束碼 1。沒裝掃描工具照舊是既有的結束碼 2「找不到 ast-grep…不算檢查過」。
     - **那一行要講這一次為什麼問不到**(設計審第三輪正確性席第 1 條、整合席第 4 條、資源席第 1 條,三席同一件;原型實跑,〈實測〉十二)。修訂版七的括號裡只有三個固定原因(逾時、跑不起來、版本沒有 `--inspect entity`);規則檔打錯一個欄位名時掃描工具整份載入失敗、照樣走到這一行,三個原因卻都不是,看的人會去查版本與逾時、不會去看自己的規則檔。改成 <這一次的原因> 分四種寫:這一次逾時 →「掃描逾時(N 秒)」;前一份設定已經逾時、這一份沒再問 →「前面的掃描已經逾時,這一份沒再問」;跑不起來 →「ast-grep 跑不起來(<例外類別名>)」;有跑完但讀不出清單 →「ast-grep 結束碼 N,它說:<標準錯誤的頭兩行>」,標準錯誤沒有可用的行就寫「ast-grep 結束碼 N,沒有印出規則清單」。頭兩行的取法:跳過空行與 `sg: ` 開頭的行(那是 `--inspect` 自己印的),終端色碼拿掉、其餘控制字元換成空白,每行最多 240 字(超過截掉加「…」),兩行用「 / 」接起來。規則檔寫壞時掃描工具的第一行就點名那支檔(實跑:欄位名打錯、正規式括號不成對、缺 `language` 三種都是 `Error: Cannot parse rule <路徑>`;兩支檔同一個 id 是 ``Error: Duplicate rule id `<id>` is found``;讀不了是 `Error: Cannot read rule <路徑>`)。`loaded_rule_ids` 的回傳因此從「id 集合或 None」改成「(id 集合, None) 或 (None, 原因)」,同檔的 `sarif_gate_rule_ids` 已經是這個形狀。這是把既有那一行問題的內容講清楚:沒有多一種問題、沒有多一個出口或參數;帶進來的是掃描工具的錯誤文字,升版後措辭會變,所以測試只比「訊息裡有那支檔的檔名」,不比整句。
     - **空檔、只有註解的規則檔不再報**(第一輪那版會報):掃描工具不載、自檢也沒讀到,兩邊一致,沒有規則繞過自檢。代價是規則包目錄裡可以躺著沒用的空檔,沒有東西提醒。
     - **第一輪的逐檔判斷與兩支小函式拿掉**(`errors` 清單只剩改法二的「讀不了」與「不是 UTF-8」兩種;第三輪再加「不是一般檔」,共三種)。BOM 與 `id :` 照樣會紅,只是改由這一道報,訊息括號裡寫了「檔頭不帶 BOM」「冒號前不留空白」;不在讀檔時代為去 BOM 的理由不變(要動 Kotlin 共用的讀法,而且只救一種)。
     - 方向(同一個根因連兩輪被點、第二輪又有 major,照規矩先查世界方向):**要換**。第一輪的形狀是「自檢自己找檔,找到的檔裡沒 id 就報」,它預設自檢知道哪些檔算規則;第二輪的三種繞法全是自檢沒去看的檔。再補(多認 `.yaml`、往子資料夾找、放寬分隔線)還是同一個形狀,下一種照樣漏。掃描工具實際載入什麼只有它自己說了算:ast-grep 的文件寫 `ruleDirs` 底下的 YAML 檔都載、會往子資料夾找,`scan --inspect` 就是給人看實際載入結果用的;ESLint、Semgrep 也是提供指令讓人問實際套用的設定與規則(〈依據來源〉)。同一支自檢的 Kotlin 整套早就拿 `--inspect summary` 的條數來對(`loaded_count`),這裡是把同一個做法從比條數加細到比名稱。跟同檔既有的 `_alert_level_problems` 有一部分重疊,方向不同(設計審第三輪架構對齊席第 3 條):那一支拿每一級的設定去掃壞例,看命中的規則裡有沒有不屬於這一級目錄的——只看得到「有壞例、而且真的命中」的規則,自檢沒讀到的規則沒有壞例,它看不到;新的這一支不掃樣本,直接拿整份載入清單跟那一級目錄比,多載、少載兩個方向都看。兩支這一版並存、不合併:合併要動既有那一支的訊息與釘它的地基測試;等撤除條件寫的「掃描工具有正式的列規則指令」那一次一起收。
     - 天花板:`--inspect` 是除錯用的文字輸出,官方沒有承諾格式不變,也沒有專門列規則的指令。所以解析不到一律報「問不到」、不猜;升版後格式變了,自檢會整個紅在這一行——刻意的,沒核對到不算通過。作者只在 0.51.2 實跑過;設計審第三輪資源席與回滾席各自用 CI 釘的 0.51.1 跑過,回報 `--inspect entity` 的輸出格式相同、自檢通過(作者沒重跑 0.51.1)。
     - 不加它的最小解為什麼不夠:什麼都不做,靠的是「規則檔都照既有的樣子放」這個慣例,沒有一行程式保證;而自檢的每一道守衛(`ignores`、檔名等於 id、嚴重度、型錄列、樣本)都從「讀到的規則清單」出發,讀不到的規則一道都不經過——接閘級放一支 `.yaml` 就是一條會擋人、卻完全沒被檢查過的規則(實跑)。只在文件寫「規則檔要放成 .yml、不要放子資料夾」沒有東西在改的當下攔住。留著第一輪的逐檔判斷也不夠(三種繞法它都看不到,實跑)。這不是新的命令列參數:沿用告警包既有的入口與問題出口,多的是兩支函式與每次自檢三次很短的掃描(告警包自檢 0.39 秒變 0.42 秒;第三輪原型連跑五次的中位數是 0.37 秒變 0.40 秒,〈實測〉十二)。
   - **Kotlin 整套自檢不變**:`load_rules`(不帶 `--alert-pack` 的路徑)不傳 `errors`,行為與輸出逐字不變——它的規則檔讀不了時照舊是 traceback、讀不到 id 的文件照舊略過。裁定併進來的是 `--alert-pack` 這一族,Kotlin 整套那條路這份不動(〈不做〉第 9 條)。`--choice-pack` 不經過 `_alert_read`;它讀選擇點規則檔走另一支函式(`choice_rule_ids`),這份不動。原型在複本上改前改後各跑一次,Kotlin 整套、`--json`、`--catalog-only`、C# `--choice-pack`、`--alert-pack`、`--alert-pack --json` 六種入口輸出逐位元組相同(〈實測〉十);第二輪的原型再跑一次,六種入口的標準輸出與標準錯誤仍然相同(〈實測〉十一);第三輪的原型又跑一次,仍然相同(〈實測〉十二)。新的那一道只在告警包跑;Kotlin 整套有它自己的 `loaded_count`。
   - 被跳過的那支檔裡的規則不在清單裡,後面的比對可能連帶多報幾筆(例如型錄那一列對不到規則、樣本目錄對不到規則)。條款只要求:讀檔那一筆有印出來、結束碼 1、沒有 Traceback、不印「通過」;不要求只有一筆。
   - 測試不靠改檔案權限造「讀不了」(執行身分是 root 時權限擋不住),改成把讀檔那一步換成會丟 `PermissionError` 的替身;「不是 UTF-8」用真的壞位元組造;規則清單對不上的幾種(`.yaml`、子資料夾、帶註解的分隔線、BOM、`id :`)、「是資料夾」與具名管道都用真的檔造(具名管道那一例測試自己設逾時,免得日後退步時整支測試卡住);「問不到」用一支不認得 `--inspect` 的替身腳本當 `--sg`;第三輪加的兩例也用真的檔造:規則檔寫壞(欄位名打錯)斷言那一行帶出那支檔的檔名,規則檔是具名管道(`mkfifo`)那一例測試自己設逾時。
   - 順手加一行註解(邊界席第 3 條,只加說明、不改算法):`message_problems` 數訊息長度數的是規則檔裡的原文字數,訊息裡有跳脫字元(例 `\"`)時會比掃描工具實際印出來的長(〈實測〉十:原文 122 字、實印 67 字),所以這道上限偏嚴、不會放過太長的訊息。現有 15 條訊息都沒有跳脫字元。不改成數實印字數:要先解 YAML 的引號規則,為了一個偏嚴的邊界不值得。
   - 不加它的最小解為什麼不夠:什麼都不做的話結束碼也是 1、不會被當成通過,但輸出是一段 traceback,看的人(多半是 AI)分不出是自檢壞了還是檔讀不了;而且同一支函式的另外兩種失敗都是一行問題,只有這一種不一致。規則檔那一種為什麼要加選填參數、不在外面包一層接例外就好:`UnicodeDecodeError` 不帶檔名(〈實測〉九實跑),在外面接印不出是哪支規則檔;要點名就得在逐檔讀的地方接,而那個地方 Kotlin 整套也在用,所以用預設關的選填參數、不改它的行為。
8. **回合結束範本的 `--format sarif` 要有測試釘**(改 `scripts/test_lumos.py` 的 `t_csharp_idioms_stop_recipe_allowed`;第二條)
   - 現況(〈實測〉八):這支測試查了範本的設定檔、檔案清單佔位符、輸出導向,沒查 `--format`;把範本改成 `--format json` 測試照綠,而照那個範本接的專案每回合都變成「沒檢查到、自動放行」。
   - 改法:測試多三條斷言——範本命令切詞後 `--format` 的下一個詞恰好是 `sarif`(或寫成 `--format=sarif`);`--format`(兩種寫法合計)恰好出現一次;命令裡沒有 `--json`(含 `--json=值`)。後兩條是設計審第一輪加的(正確性席第 5 條):白名單也放行 `--json` 與重複的 `--format`,而 ast-grep 遇到 `--format sarif --json` 或兩個 `--format` 都直接以結束碼 2 失敗(〈實測〉十),後果跟改成 `--format json` 一樣是整回合「沒檢查到、自動放行」。
   - 不改白名單 `_lint_wt_allow`(它對 `--format` 的值不設限是既有設計,Kotlin 也走同一支;要不要讓白名單只收 `sarif` 是另一件事:2026-12-08 裁定不放進這份,留一條回頭條件當候選,〈不做〉第 11 條)。
   - 不加它的最小解為什麼不夠:只靠技能文件的字提醒「不要改格式」沒有東西會在改的當下攔住;後果又是靜默的(不報錯、不擋):從範本被改的那一刻起每一回合都漏,要有人去讀回合結束的輸出才看得到「沒檢查到」。
9. **技能文件補負向斷言、型錄節首段補整句釘**(改 `scripts/test_lumos.py`,新增兩支測試;第三條)
   - 現況:地基測試用「整句恰好出現一次」釘住技能文件的提醒,但擋不了「那一句還在、後面又接一句相反的話」;型錄〈告警型錄〉節首段(代號規矩、級別定義、`ignores` 只用檔名)沒有任何測試守。
   - **評估結論:加,但只當成一張列得出來的黑名單,不宣稱能擋所有矛盾。** 原型在複本上跑過(〈實測〉八):對現文 0 誤擋,五種改壞抓到四種。
   - 負向斷言兩道(技能文件整份,以句號、分號、換行切成子句):
     - 提到 `sgconfig-review.yml` 或 `sgconfig-unwired.yml` 的子句,要同時帶一個否定詞(「不要接」「不要宣告」「不接閘」「不會載到」「不要寫進」);任何 json 圍欄裡不准出現這兩個檔名。
     - 提到 `` `obj/` `` 或 `` `bin/` `` 的子句要同時提到 `.gitignore`;技能文件與型錄〈告警型錄〉節都不准出現 `**/obj/**`、`**/bin/**`。
   - 型錄節首段整句釘:五句各恰好一次——地基原有的四句「代號只准往後加、不重用」「停放 = `rules-unwired/`(不接閘,量夠誤報才升)」「不用資料夾名」「建置資料夾 `obj/`、`bin/` 靠消費專案的 `.gitignore`」,加範圍 2 補的那一句裡的「這幾個代號保留、不拿去編別的規則」(〈實測〉九:上一輪的複本把這一句貼了兩次,自檢與原型都沒報)。修訂版五還釘了地基的「SGC-4 保留給第 5 層計劃的指標規則」,拿掉了(整合席第 3 條):第 5 層落地時本來就要改這一句,釘它只會讓第 5 層合入時紅一次。
   - **保留代號集合是測試裡明列的一個常數**,不從節首段的文字抓(回滾席第 5 條:節首段簡單抓 `SGC-數字` 會得到 4、6、9、16、19、25,既多了 4 與 6、又漏了寫成「SGC-19 到 SGC-25」中間的號碼,〈實測〉十)。現在的內容是 SGC-9、16、19、20、21、22、23、24、25;不含 SGC-4(那是第 5 層的事,不歸這份管)。S5 與 S22 用同一個常數:這些代號不出現在任何規則檔的訊息、〈告警型錄〉表列、〈資安涵蓋〉節;節首段補的那一句要提到常數裡每一個代號(寫成範圍的展開來比)。第二批入包或撤掉一條規則時要改這個常數,步驟在附錄 G。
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
8. 不把任何自寫資安規則接閘或放覆核級;不改共用自檢去讓覆核級也能豁免已知誤報樣本(所以帶已知誤報樣本的五條規則要升級只有「先收窄到樣本不中」一條路,附錄 G 第四道;設計審第一輪回滾席第 6 條)。
9. 共用自檢除了範圍 7 的四處(`_alert_read` 分清楚資料夾、不是一般檔、不在、讀不到;`_load_rule_dirs`、`alert_load_rules` 的選填參數 `errors`,收讀不了、不是 UTF-8 與不是一般檔三種;新增 `loaded_rule_ids` 與 `_alert_loaded_problems` 兩支函式,跟掃描工具對規則清單;`message_problems` 一行註解),不加任何命令列參數。Kotlin 整套自檢(`load_rules`)與 `--choice-pack`(`choice_rule_ids`)的規則檔讀不了時照舊是 traceback、讀不到 id 時照舊略過,這份不處理。不在 `configs/ast-grep/csharp/` 放自檢程式。不替告警包接上範本節核對 `template_problems`(要加命令列參數與型錄欄位;範圍 3 改用測試守)。
10. 除了 SGC-10(範圍 2;原本抓的一支是上不了線的寫法,第二輪再補認兩種鏈尾)與 SGC-8(第二輪多認換行),不收窄、不擴充第一批規則的形狀(含「把 `RequireSignedTokens`、`ValidateIssuerSigningKey` 加進 `cs-auth-config-flag-false`」,以及設計審第一輪列出的各種漏:SGC-15 後面接鏈式呼叫、SGC-13 的全名與 `new(…)` 寫法等):改了就得重量樣本外。這些漏照實寫進規則檔頭與型錄;關簽章驗證照「沒檢查」寫(2026-12-08 裁定)。
11. 不改回合結束白名單 `_lint_wt_allow`(範圍 8 只加測試釘)。讓白名單對 `--format` 只收 `sarif` 是更根本的候選做法,但它動的是回合結束檢查的判定、Kotlin 也共用;2026-12-08 裁定不放進這份,留下面一條回頭條件。
12. 不處理 Kotlin 規則包的 `ignores` 用目錄名樣式(例 `**/src/test*/**`)可能被祖先目錄同名命中的問題:這是地基代碼審時架構席順帶提醒的既有狀況,不在第 4 層範圍,已列給使用者(〈要人裁〉的〈列給使用者〉只是轉述,沒有查證實際影響)。
13. 不替 ast-grep 報告做涵蓋證明讀法;相依套件弱點掃描與秘密掃描改由 [[Projects/CSharp資安第三方掃描_計劃]] 處理(2026-12-08 使用者裁定 C# 資安可用既有的第三方掃描工具);不改資安席派工詞(2026-12-08 開了一個例外:那一篇的設計審第一輪發現技能檔〈審查鏡頭〉的個資兩問送不到任何審查席,所以在代碼審資安席派工範本「資安條款」那一行加了 C#;只加那一行,派工流程與其他字沒動);不驗「掛的授權對不對」(政策內容、資源層級授權)。
14. **不替 C# 在 [[Systems/資安威脅類別表]] 補列**(2026-12-08 裁定)。那張表按威脅類別分(入口、資產、類別),決定每類最低要哪幾種證據;改它要過雙家核可、還有程式裡的鏡像常數與漂移測試。這份只加停放規則與文件、而且範圍 5 勸 C# 先不登記靜態分析證據,沒有一項會用到表裡的新列。相依掃描的證據登記見 [[Projects/CSharp資安第三方掃描_計劃]],用的是表裡既有的「供應鏈」那一類;秘密掃描的報告目前登記不成(同一篇範圍 4)。現況(2026-12-08 那一篇的設計審第一輪實餵):相依掃描與 CodeQL 的報告先當事實佐證;登記成證據時,閘只看宣告的規則,整條護欄仍缺「校準樣本有代表性」這項人簽的判斷,照共用的資安護欄手冊不簽、走例外——所以範圍 5「先不登記靜態分析證據」的勸告,對要正式過閘的專案仍然成立。回頭條件見下面 REVISIT(綁資安證據閘那份獨立計劃)。
15. **不另開 `security-checks.md`**(設計審第一輪後裁;翻 2026-12-08 裁定第 12 項)。總表併進 C# 型錄、範本移到 `test-templates.md`(範圍 3、4)。
16. 不改訊息長度的算法(邊界席第 3 條):只在程式加一行註解說明數的是原文字數(範圍 7)。
17. 不量漏報、不替「零命中」加任何機械判斷(邊界席第 5 條):升級量測量的是「判到幾處、其中幾處誤報」,量不出漏。對策是文件與樣本:已知漏逐項寫進規則檔頭與型錄,升級前每項補一支已知漏樣本(附錄 G 第三道),型錄〈資安涵蓋〉節首段寫明「停放級規則零命中不代表沒有這種錯法」。
18. 不讓共用自檢去認更多種規則檔的放法(副檔名 `.yaml`、子資料夾、帶註解的分隔線)。這是逐種補的那條路,連兩輪被打穿;改成跟掃描工具對,不照「直接放、`.yml`、一檔一條」放的一律報問題(範圍 7 改法三)。
19. 這一輪不替兩份獨立計劃(上面第 1、2 條)開圖譜節點(設計審第二輪整合席第 3 條;編排者裁):素材留在證據目錄,REVISIT 2027-01-15 寫明素材路徑與到期要做的事;什麼時候開列在〈要人裁〉的〈列給使用者〉。
20. 不把端點授權範本做成支援所有路由形狀:識別字相同而有匿名端點的(靠標頭或查詢字串分版本、不同區域同名的控制器動作)直接紅、請專案自己改 `Keys`(範圍 3)。

回頭條件(頂格):

REVISIT:2027-01-15 兩份獨立計劃(新增告警閘比規則生效集、資安證據閘核對規則生效)現在沒有圖譜節點,素材在 governance/review-reports/CSharp資安靜態檢查/evidence/l4sec/新增告警閘規則變弱_獨立計劃素材.md 與同目錄的 假合格影響面_獨立計劃素材.md;這一天還沒開就各開一篇 status 是 todo 的計劃節點、把素材路徑寫進去、把這一條改成指那兩個節點;開了就看做到哪。前者落地後改寫範圍 1「關規則或拿掉分析器」那一段,後者落地後把範圍 5 的限制段與兩張表共三列上加的那幾句換成登記範例。
REVISIT:2027-01-31 第二批 5 條(SGC-19、21、22、23、25)補齊壞例好例沒有;補齊的過共用自檢後照附錄 G〈第二批合入步驟〉入包,補不出命中壞例的那幾條從附錄 B 劃掉、代號留在保留代號常數裡不重用。
REVISIT:2027-03-05 撈一批沒出現過的 C# 開源專案(至少三個、要有 JWT 與 OAuth 設定)重量第一批 11 條。要升級的那一條先過附錄 G 的五道:樣本外判到 10 處以上且誤報一成以下;補齊逐項拿掉規則條件的改壞證據(每個比對樣式、正規式選項、結構條件各有一支會變紅的例子);規則檔頭每一項已知漏各有一支 `known-miss-` 開頭的壞例樣本並釘 0 命中;帶 `review-fp-` 樣本的先收窄到樣本不中、樣本改名成一般好例(SGC-11、13、15、17、18;清單型 SGC-11 收窄不了就留在停放);要進回合結束檢查的先量大檔上單條規則的掃描秒數(SGC-17 照現在的形狀過不了,SGC-15 過不了單句長鏈那一種)。五道都過才升,升的時候照附錄 G〈升級一條規則要同步改的地方〉改。`cs-auth-config-flag-false` 優先;SGC-10 的規則本體在設計審第一、二輪改過,先前的量測不算、這次第一次量;SGC-8 第二輪多認了換行,先前的量測只能當下限、這次重量;量的時候順便記零命中的規則各有哪些已知漏,零命中不當成「沒有這種錯法」;同一次量測挑一支三萬行以上的檔、另造一支單句一萬層呼叫鏈的檔,記每條規則各自的掃描秒數(附錄 G 第五道);要不要把 `RequireSignedTokens`、`ValidateIssuerSigningKey` 補進 `cs-auth-config-flag-false` 也在這次一起決定。
REVISIT:2027-03-05 延後的 SGC-9、SGC-24 重查一次官方分析器與 OWASP;SGC-20 在小專案實跑 ASP0001 看它報不報「排在端點對應之後」。仍沒有出處、或確認被分析器涵蓋的,從附錄 B 劃掉。
REVISIT:2027-03-05 在小專案開 `AnalysisModeSecurity=All` 實跑 CA5359 對 `HttpClientHandler.ServerCertificateCustomValidationCallback` 一律回 true 報不報;報就照撤除條件撤 SGC-8。
REVISIT:2027-06-05 照撤除條件收尾:第一批 11 條裡到這一天還沒有任何一條達升級線(附錄 G 第一道的數字)的話,除了清單型的 SGC-11,其餘 10 條照〈回退〉「只撤一條規則」逐條刪掉(代號加進保留代號常數);有達線的就留著,並查 configs/ast-grep/csharp/rules/ 底下有沒有 cs-auth- 開頭的規則(升到接閘級了),有就補 ast-grep 的涵蓋證明讀法,否則它的報告永遠判 coverage_unproven。
REVISIT:2027-01-31 查 SecurityCodeScan 是否還在維護;沒在維護就從配方拿掉。 [closed:2026-12-08 查過:四年沒發版,配方改成不建議,見 CSharp資安第三方掃描_計劃]
REVISIT:2027-01-31 候選:回合結束白名單 `_lint_wt_allow` 對 `--format` 只收 `sarif`(Kotlin 也共用)。先數這段期間有沒有消費專案把宣告的格式寫成別的、整回合變成「沒檢查到」;有就另開一案,沒有就把這條候選劃掉。
REVISIT:2027-01-15 資安證據閘核對規則生效那份獨立計劃落地、C# 開始登記靜態分析證據時,查 `Systems/資安威脅類別表` 各類的最低證據種類對 C# 的工具對不對得上、要不要補列;還沒落地就把日期順延。(2026-12-08 現況:那份獨立計劃還沒開;[[Projects/CSharp資安第三方掃描_計劃]] 待開的 Issue「資安證據閘覆蓋證明沒綁工具」範圍含同一件事,立案時併成一案或互指。OSV-Scanner 與 CodeQL 的登記填法已寫進技能檔,但照共用手冊仍不簽校準那一項。)
REVISIT:2027-01-31 在暫存小方案補測沒跑過的情況:`TreatWarningsAsErrors`、多專案方案、多目標框架;結果補進配方與預期值表。
REVISIT:2027-02-28 範本補測 Razor Pages、gRPC、SignalR 端點與 xunit v3;並實際發一次 HTTP 請求確認 V4A 不登入就回 200。
REVISIT:2027-03-05 查範圍 9 的負向斷言上線後翻紅過幾次、其中幾次是誤擋;照撤除條件決定留或降級。
REVISIT:2027-01-31 查第 5 層的 SGC-4 入包了沒;入包那一次重對兩邊都改的分級期望與型錄節首段(本計劃的整句釘已不釘「SGC-4 保留…」那一句;保留代號常數不含 SGC-4)。還沒入包就把日期順延。
REVISIT:2027-01-31 查有沒有消費專案宣告了停放或覆核設定(各專案根跑 `grep -nE 'sgconfig-(unwired|review)\.yml' .lumos/lint.json`);有就請它拿掉,並回頭看範圍 9 的負向斷言為什麼沒擋住。

## 實務隱患

- 已排除:金流:只加靜態規則、文件與測試,不碰任何收付款或點數流程
- 已排除:對外送出:不寄信、不發通知、不呼叫外部寫入介面;分析器套件從 NuGet 還原只是下載
- 已排除:不可逆:不寫使用者資料、不改帳本格式,回退不用清任何紀錄
- **守衛面(碰,不排除):** 四處。①範圍 2 往地基的規則包加 11 條規則,全放停放級、不接任何閘;會動到的守衛是共用自檢與地基的分級釘測試(加規則不改期望就紅,這是刻意的;〈實測〉十第一次真的跑到:5 支測試 7 條斷言紅)。②範圍 7 改共用自檢(Kotlin 與 C# 共用同一支檔):`_alert_read` 把幾種讀不到分清楚、不是一般檔的不去讀;規則檔的讀法加一個預設關的選填參數、只有 `--alert-pack` 傳它(傳了才先看規則檔是不是一般檔);告警包多一道「跟掃描工具實際載入的規則清單對」。最後這一道**會讓原本通過的自檢變紅**,兩種時候:規則包目錄裡真的有自檢讀不到而掃描工具照載的檔(現在的 15 支規則檔原型實跑照過);掃描工具升版後 `--inspect entity` 的輸出變了或拿掉了(自檢報「問不到」、整個紅,要改解析才回綠——刻意的,沒核對到不算通過)。Kotlin 整套自檢的行為不變(原型六種入口改前改後輸出相同)。③範圍 8、9 是替守衛文件加測試釘,只會讓「把文件改壞」更容易被擋,不改閘本身。④範圍 5 對資安證據閘只寫限制,不改判定;已知的假合格還在,靠手冊寫明的三條路頂著(不登記靜態分析工具、走威脅類別表的替代欄;已經有工具時照實讓閘判缺、不補簽校準;要放行走例外),手冊的字沒有機械力量。
- **資料遷移/相容**:
  - 純新增規則檔與樣本;消費專案照範本只宣告 `sgconfig.yml`,載不到這 11 條,行為不變(〈實測〉八:接閘、覆核設定掃這批壞例好例 0 命中)。
  - 第一次開 `AnalysisModeSecurity=All` 會冒出一批既有告警。新增告警閘只擋新增,**但開分析器那一筆同時改到舊檔時,存量會被擋**(b10)。對策是分提交(範圍 1)。
  - 範圍 7 改完後,`--alert-pack` 下型錄檔、技能文件、規則檔讀檔失敗的輸出從 traceback 變成一行問題,結束碼不變(都是 1);有人若靠 traceback 字樣判斷失敗會受影響(沒查到有這種用法)。規則目錄裡有具名管道時,從卡住不動變成一行問題、結束碼 1(設計審第三輪)。`--catalog`、`--skill` 指到資料夾或沒權限的路徑時,訊息從「不在」變成講對原因的那一句;有人若比對「不在」字樣會受影響(主線測試只對真的不在的路徑比這兩個字,讀測試原文)。
  - 型錄檔多一節〈資安涵蓋〉:讀型錄的程式都是指名節標題去讀(`--catalog-section`),多一節不影響(複本試併實跑)。
- **併發**:已排除。不引入新的寫入點。
- **外部呼叫**:分析器套件要從 NuGet 還原;離線還原失敗時整專案命令的行為照既有設計:技能文件〈檢查閘接法〉寫的是「機器沒網路、還原套件失敗只發生在其中一次建置時也會被擋(訊息看得出是還原失敗),重跑即可」(讀文件,沒實跑;兩次建置都還原失敗時會怎樣,這份沒讀到能下結論、也沒實跑)。行為測試會啟動應用程式,啟動時連外部服務的要換測試替身。規則包與自檢只呼叫本機 ast-grep。
- **不可逆操作**:已排除。
- **誤報**:
  - SGC-10 改之前抓的 `AllowAnyOrigin()` 配 `AllowCredentials()` 每一次命中都不是真問題(框架啟動就擋);已從規則拿掉。
  - 設計審第一輪重跑確認的其他誤報(都寫進規則檔頭與型錄,不收窄):SGC-6 會中任何叫 `ReadToken` 的方法;SGC-13 會中讀環境變數時的變數名字串;SGC-18 會中以固定站內路徑開頭的字串串接、逐字字串、多引數與具名引數的寫法;SGC-15 會中方法名含 Authorize 字樣以外的授權寫法(例如先呼叫 `AuthorizeAsync`)。
  - 設計審第二輪重跑確認的(寫進規則檔頭與型錄,三條的訊息也改了):SGC-7 會中刻意給前端腳本讀的 Cookie(防偽造權杖的常見寫法);SGC-15 只比方法名,中介軟體分支 `app.Map(…)` 與物件對映 `_mapper.Map(…)` 都會中;SGC-18 會中 `Response.Redirect(…)`,那裡沒有 `LocalRedirect` 可用。
  - 設計審第三輪重跑確認的(寫進規則檔頭與型錄,SGC-12 的訊息也改了;〈實測〉十二):SGC-8 會中測試專案裡給自簽憑證用的一律回 `true`、`nameof(…DangerousAcceptAnyServerCertificateValidator)`、拿它做 `!=` 比較的守衛寫法;SGC-12 會中內網主機名的 http 端點(物件儲存、遙測這類跟登入無關的),原訊息講的「權杖與金鑰資訊」對不上,已放寬成「傳輸內容」;SGC-17 只認字面的 `UseAuthentication()`,認證註冊包在專案自己的擴充方法裡、或 `UseAuthorization()` 本身寫在擴充方法本體裡都會中。
  - 11 條都不接閘,誤報不會擋人;但誤報形狀是實在的:SGC-15(授權掛群組或後備政策)、SGC-17(最小主機自動補)是天生誤報;SGC-13(設定鍵名)、SGC-11(後備政策設在別處)、SGC-18(已用 `Url.IsLocalUrl` 檢查)是這次寫樣本才發現的,各留一支已知誤報樣本。
  - Sonar 的 S5332(明文 HTTP 網址)對本機開發網址報不報沒實跑過(修訂版五寫成「會報」,沒有依據,已改);真的報了靠放行。
  - 範圍 9 的負向斷言可能誤擋合理的改寫(例如想在技能文件解釋「為什麼不要接 `sgconfig-unwired.yml`」而那個子句剛好沒有清單裡的否定詞);對策是訊息印出是哪個子句、缺哪種詞,改寫那一句即可。對現文 0 誤擋(實跑)。
- **漏報、沒檢查卻以為有檢查**:
  - **同一批改動關規則或拿掉分析器,新的壞寫法不擋、沒提醒**(b07、b08)。這是機制 1 的最大缺口,這一版不補(〈不做〉第 1 條),只在文件講明。
  - **`#pragma` 關掉只提醒不擋**(b06)。既有設計。
  - **關簽章驗證沒有任何檢查**:分析器不報(b03 四行對照),11 條自寫規則也沒有一條涵蓋。
  - **停放級規則零命中不代表沒有這種錯法**(邊界席第 5 條):升級量測只量誤報,量不出漏。11 條各有實跑確認的漏(規則檔頭與型錄逐項列;例:SGC-15 後面一接 `.WithName(…)` 這類鏈式呼叫就整條不中,而真實專案多半會接;SGC-13 用全名或 `new(…)` 寫就不中;SGC-17 鏈式寫法不中;SGC-8 用 `+=` 累加回呼不中)。這一版只寫成文字;升級前每項補一支已知漏樣本。
  - **SGC-11、SGC-15 的「沒提到某個字樣」比的是整個呼叫的文字**(設計審第二輪邊界席第 6 條):註解、字串、識別字片段裡出現那個字樣就整條不中(實跑:註解寫 `// TODO: set FallbackPolicy`、處理函式回字串 `Authorized`)。寫成兩條共同的已知限制;要改得換成看語法節點,這一版不動(〈不做〉第 10 條)。
  - **行為測試範本沒貼進專案、或貼了沒有人跑**(整合席第 5 條):工具不檢查。範本是文件,不是閘。
  - **範本認不出的端點形狀**(設計審第二輪邊界席第 5 條):識別字相同而有匿名端點時 SEC02 直接紅,不會默默放行;區域、同名多載的動作、Razor Pages 沒實跑過。
  - **分析器涵蓋不到的幾種寫法曾被寫成有涵蓋**(正確性席第 2 條):CA5396 只管舊 ASP.NET 的 `System.Web.HttpCookie`,ASP.NET Core 的 `CookieOptions.HttpOnly = false` 它不管;CA5382、CA5383 只看 `Secure`、不管 `SameSite`;CA5390 不管 `SymmetricSecurityKey`。已照官方原文改掉(附錄 B、C、F),總表凡是沒實跑過的一律寫「可能,沒實跑」。
  - **資安證據閘假合格**:宣告的規則沒載入也判合格(情境 8)。這一版只寫限制與該怎麼走(範圍 5);有人照舊登記並簽了校準的話,閘照樣判合格。
  - **停放級也可能被接上閘**:回合結束的白名單只看 `--config` 在工具鏈 `configs/ast-grep/` 底下,消費專案宣告 `sgconfig-unwired.yml` 也會通過;那時這 11 條誤報高的規則會直接擋人(〈實測〉十:臨時專案宣告停放設定後被擋 3 條,含清單型)。`lint-check --smoke` 看不出誰這樣宣告,要直接看各專案的宣告檔(〈回退〉「消費專案」那一條)。地基用範本只給 `sgconfig.yml` 加測試釘現況,本計劃的範圍 9 再加一道「技能文件不准出現接停放級的範本或句子」。被接上時還有另一個結局(設計審第二輪資源席第 3 條):回合結束檢查讀工具輸出有 64MB 上限,超過就當這條命令跑不出結果、自動放行——同一條命令裡接閘級的規則也一起沒檢查到。清單型與誤報高的規則在大檔上輸出很大(席位量到一支 4.95MB、每行三個命中的檔輸出 107MB;作者沒重跑,只讀程式確認上限與判法),所以宣告了停放級的專案碰到這種檔,結果是整條放行、不是多擋。
  - **範本的 `--format` 被改掉、多寫一個、或加上 `--json` 會整道靜默失效**(〈實測〉八、十);範圍 8 補釘三條。消費專案自己把宣告改成別的格式,閘只會說「沒檢查到」,這一點不在本計劃處理。
  - **共用自檢的守衛都從「讀到的規則清單」出發**:自檢讀不到、掃描工具卻照載的規則檔原本一道都不經過(〈實測〉十、十一;連兩輪各被找到一批放法)。範圍 7 改法三改成跟掃描工具實際載入的清單對。對完仍然看不到的:不經這三份設定檔載入的規則(有人另寫一份設定檔指到別的目錄;三份設定檔的內容由地基測試釘)。掃描工具升版後 `--inspect entity` 沒了的話,自檢會報問不到,不會靜默。
  - **大專案建置逾時,分析器那一道整個當成沒檢查到**(設計審第二輪資源席第 1 條):整專案命令逾時算環境問題、自動放行並記帳。配方寫明要先量建置秒數、調 `lint_new.budget_sec`(範圍 1);不調的話閘不會擋,只在放行紀錄留一筆。
  - **順序規則(SGC-17)的掃描時間隨單檔裡 `UseAuthorization()` 的句數平方成長**(資源席第 2 條;實測 8000 句 9.84 秒):規則用 `not: follows: stopBy: end`,每個命中都往前掃遍同層語句。真實專案不會有幾千句,它現在又停放、不進回合結束檢查,所以只寫成已知限制;升級前要量(附錄 G 第五道),照現在的形狀過不了。
  - **SGC-15 在單一語句的長呼叫鏈上也是平方成長**(設計審第三輪資源席第 2 條;實測單句一萬層 4.90 秒、兩萬層 22.40 秒,只跑這一條):它的「沒有那三個字樣」對每一層呼叫的整段文字各比一次,鏈越長每一層的文字越長。平坦的三萬行各自成句只要 1.43 秒,所以第五道原本的量法量不到;第五道補一種「單句長鏈」的樣本。真實專案的鏈很少超過幾十層,它現在又停放,所以只寫成已知限制(規則檔頭與型錄也寫了)。
  - **產生碼的檔名不送掃,但超過大小上限的檔會先被擋**(資源席;〈實測〉十):這是既有行為,技能文件補一句(範圍 2)。
  - **負向斷言是黑名單**:同一個子句裡接相反的話、換個說法指同一件事都擋不到(實跑有一例沒紅)。
  - 範本看不到的入口:背景工作、訊息消費者;gRPC、SignalR、Razor Pages 沒測。
  - 匿名開多了:範圍 3 的 SEC02 補上(V4A、V4B 時 SEC01 是綠的)。
- **維護成本**:每加一條規則要改地基測試的好幾處期望(範圍 2「地基測試的期望要跟著改」列的)、型錄一列、技能文件一個標註與條數;第二批 5 條入包時要再改一次、還要改保留代號常數(步驟在附錄 G)。升級一條規則要同步改的地方也在附錄 G。留空號(SGC-9、16、19–25)靠測試裡的保留代號常數與型錄節首段那一句記住,否則日後有人把空號拿去編別的規則。總表併進型錄後,同一個代號在同一支檔出現兩處(〈告警型錄〉一列、〈資安涵蓋〉一列),由 S15 對。
- **對地基的相依**:地基已在主線(3dd7780b0),範圍 2、3、4、7、8、9 直接落在主線的檔上或同資料夾。主線在本計劃實作前若再改共用自檢的規矩、型錄〈告警型錄〉節首段或技能文件那幾段,規則包補丁可能套不上:照差異手改,重跑共用自檢,以重跑結果為準。第 5 層的 SGC-4 與本計劃互不相干,但兩邊都改同一批分級期望,後合的那邊要重對。
- **版本**:報告的 `version` 字串帶編譯器提交雜湊,升 SDK 小版就變(寫進範圍 5 的限制段)。ast-grep 的 `--format` 可收的值是 0.51.2 實跑到的,升版後若多收 `json`,範圍 8 的後果描述要重驗(釘本身不受影響)。範圍 7 靠 `--inspect entity` 的文字輸出(0.51.2 實跑),升版後格式變了自檢會報問不到。問不到時帶進訊息的那兩行是掃描工具自己的錯誤文字,升版後措辭可能變,測試只比訊息裡有沒有那支規則檔的檔名、不比整句。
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
| 規則本體:SGC-8、SGC-10 以外的 9 條照原型不動、誤報與漏只寫進檔頭與型錄 | 改形狀會讓樣本外量測不算數 | 實測 2026-12-08:10 條 `rule:` 段跟 `governance/review-reports/CSharp資安靜態檢查/evidence/w9/auth.yml.txt` 用 YAML 解析後逐條相同(〈實測〉八;其中 SGC-8 第二輪才改);第二輪折入後壞例 33 處命中、五支已知誤報樣本各被自己那條命中(`governance/review-reports/CSharp資安靜態檢查/evidence/r2fold/hits-r2fold.txt`;第一輪折入後是 28 處,`governance/review-reports/CSharp資安靜態檢查/evidence/r1fold/hits-r1fold.txt`);32 種席位變形逐條重跑(`governance/review-reports/CSharp資安靜態檢查/evidence/r1fold/變形寫法逐條重跑_改規則前.txt`) |
| SGC-10 只抓判斷一律回 true 的 `SetIsOriginAllowed` 配 `AllowCredentials()`,不抓 `AllowAnyOrigin()` 那一支 | 後者框架啟動就丟例外、上不了線;官方文件把前者點名為繞過內建檢查的不安全設定 | https://learn.microsoft.com/en-us/aspnet/core/security/cors (2026-12-08 開頁,原句見附錄 B);實測 2026-12-08:net9 兩個小專案五種寫法(`governance/review-reports/CSharp資安靜態檢查/evidence/r1fold/c1-cors-dotnet.txt`、`c1-cors-host.txt`);逐項拿掉規則條件(`governance/review-reports/CSharp資安靜態檢查/evidence/r1fold/sgc10-mutate.txt`) |
| SGC-6 的依據 | 官方 API 頁明寫不驗證 | https://learn.microsoft.com/en-us/dotnet/api/system.identitymodel.tokens.jwt.jwtsecuritytokenhandler.readjwttoken (2026-12-08 開頁:「The token is NOT validated and no security decisions should be made about the contents」) |
| SGC-8 不當成跟 CA5359 重疊 | CA5359 的官方說明只寫 `ServicePointManager` 的全域回呼 | https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5359 (2026-12-08 開頁讀過 Cause;預設不啟用) |
| SGC-14 的依據 | 給了委派就取代預設的驗簽 | https://learn.microsoft.com/en-us/dotnet/api/microsoft.identitymodel.tokens.tokenvalidationparameters.signaturevalidator (2026-12-08 開頁:「If set, this delegate will be called to validate the signature of the token, instead of default processing」) |
| SGC-17 天生誤報、留已知誤報樣本 | 最小主機在有註冊驗證服務、使用者沒自己呼叫時自動補 `UseAuthentication` | https://learn.microsoft.com/en-us/aspnet/core/fundamentals/minimal-apis/webapplication (2026-12-08 開頁讀過自動加中介軟體那一段) |
| SGC-18 的依據與已知誤報 | CA3007 用資料流找「請求輸入流到轉址」,預設不啟用;自寫規則只看引數是不是字面字串 | https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca3007 (2026-12-08 開頁) |
| 其餘第一批規則(SGC-7、11、12、13、15)的依據 | 微軟文件、OWASP、Sonar 規則;分析器代號能寫成哪一種照官方原文 | 實測 2026-12-08:CA5396、CA5382、CA5383、CA5390、CA5359、CA3007、CA5404 七頁重讀 Cause 與 Rule description(網址與讀到的判斷條件在附錄 F);`RequireHttpsMetadata`、`UsePkce` 兩頁 2026-12-07 讀過原句;OWASP HttpOnly https://community.owasp.org/HttpOnly (舊網址 https://owasp.org/www-community/HttpOnly 會轉過去);Sonar 規則只核過代號與標題;逐條網址在附錄 B |
| `AnalysisModeSecurity=All` 把該類規則開成建置警告 | 官方文件 | https://learn.microsoft.com/en-us/dotnet/core/project-sdk/msbuild-props |
| CA5404 只管四個屬性 | 官方文件加實跑 | https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5404 ;實測 2026-12-05:工作二十七 b03 同一檔四行只報 `ValidateLifetime = false` 一行 |
| 開分析器那一筆單獨提交 | 只改專案檔不跑、同時改舊檔會把存量當新增 | 實測 2026-12-05:工作二十七 b09(no-files)、b10(blocked,存量 S4830 被算新增) |
| 沒有授權中繼資料的端點不套預設政策,除非設後備政策 | 官方文件加實跑 | https://learn.microsoft.com/en-us/aspnet/core/security/authorization/simple ;實測 2026-12-05:工作二十七 authtpl 的 V1+FALLBACK 結束碼 0 |
| `[AllowAnonymous]` 與 `[Authorize]` 並存時後者被忽略(SEC02 的由來) | 官方文件(講的是 MVC 控制器)加實跑 | https://learn.microsoft.com/en-us/aspnet/core/mvc/security/authorization/simple ;實測 2026-12-05:V4A、V4B 時 SEC01 綠、SEC02 紅 |
| 端點清點用 `EndpointDataSource` 的中繼資料 | 框架自己的端點清單 | 實測 2026-12-05:工作二十七 authtpl 九種變體,輸出 `w27/out/a-*.txt` 九檔(官方 API 頁沒開) |
| 範圍 5 只寫限制、不出登記範例 | 編排者 2026-12-07 裁定;已知會假合格的範例發出去,人工核對那一步沒有東西保證有人做 | 實測 2026-12-05:工作二十七情境 8,沒裝 Sonar 的專案宣告 S4830 仍判 qualified(`w27/out/b13-secev-scenarios.txt` 第 8 段) |
| Roslyn 報告的工具名與版本怎麼寫、規則列著不等於啟用 | 照真報告讀,不照規格猜 | 實測 2026-12-05:工作二十七九種登記的判定(`b13-secev-scenarios.txt`)與工作三十四份真報告的對照(`w30/sarif_diff.out.txt`) |
| 範圍 7:`_alert_read` 多接 `OSError`、回一行問題;資料夾與讀不到各講對原因 | 同一支函式另外兩種失敗(檔不在、不是 UTF-8)已經是一行問題;地基代碼審第二輪放行時留下;三種情況都說「不在」會讓人找錯方向 | 實測 2026-12-08:複本把型錄檔權限改 000 跑共用自檢,結束碼 1、輸出是 traceback(`governance/review-reports/CSharp資安靜態檢查/evidence/l4sec/exp/perm.out.txt`);`--catalog` 指到資料夾、壞連結、上層目錄 000 三種都報「不在」(`governance/review-reports/CSharp資安靜態檢查/evidence/r1fold/b1-b2-b3-現況.txt`);原型改後的訊息(`governance/review-reports/CSharp資安靜態檢查/evidence/r1fold/範圍7原型實跑.txt`)。測試改用替身造失敗而不靠改權限,是作者的保守選擇(執行身分是 root 時權限擋不住),沒有驗過 CI 的執行身分 |
| 範圍 7:規則檔讀不了也回一行問題;用預設關的選填參數在逐檔讀的地方接 | 2026-12-08 裁定(跟 `_alert_read` 同一族、同一條條款);不是 UTF-8 的例外不帶檔名,在外層接印不出是哪支檔;Kotlin 整套共用同一支讀法,所以預設關 | 實測 2026-12-08:主線複本把一支規則檔權限改 000、檔尾補非 UTF-8 位元組各跑一次共用自檢,都是 traceback、結束碼 1,後者最後一行沒有檔名(`governance/review-reports/CSharp資安靜態檢查/evidence/l4sec2/主線複本重跑_2026-12-08.txt` 第 4、5 段) |
| 範圍 7(第一輪的做法,已被下一列取代;留作「BOM 報問題、不代為去掉」的依據):有規則檔卻讀不到 id 要報 | YAML 規格允許檔頭有 BOM,掃描工具照載,所以自檢不能當它不存在;一條規則蓋四種情況、不動 Kotlin 共用的讀法 | https://yaml.org/spec/1.2.2/ (第 5.2 節 Character Encodings;這次沒開原文,說法來自 https://github.com/adrienverge/yamllint/issues/218 的討論);ast-grep 官方文件沒找到講 BOM 的地方( https://ast-grep.github.io/reference/yaml.html 、 https://ast-grep.github.io/guide/project/project-config.html 兩頁沒提),以實跑為準;實測 2026-12-08:接閘級放 BOM、`id :`、空檔、只有註解四種規則檔,共用自檢都通過,ast-grep 0.51.2 照載前兩種(`governance/review-reports/CSharp資安靜態檢查/evidence/r1fold/b1-b2-b3-現況.txt`);原型十四種情況(`governance/review-reports/CSharp資安靜態檢查/evidence/r1fold/範圍7原型實跑.txt`),六種入口改前改後逐位元組相同(`governance/review-reports/CSharp資安靜態檢查/evidence/r1fold/範圍7原型_六種入口改前改後對照.txt`) |
| 範圍 7:規則清單跟掃描工具實際載入的對;問不到算問題 | 掃描工具載什麼只有它自己說了算:`ruleDirs` 底下的 YAML 檔都載、會往子資料夾找;`--inspect` 印實際載入的規則與條數;同類工具也是提供指令讓人問實際套用的設定與規則;同一支自檢已經拿 `--inspect summary` 的條數來對 | https://ast-grep.github.io/guide/project/project-config.html ;https://ast-grep.github.io/reference/cli/scan.html ;https://docs.rs/crate/ast-grep/0.42.3/source/src/utils/inspect.rs (2026-12-08 開頁;輸出的欄位名照這支原始碼,官方沒有承諾格式不變);https://eslint.org/docs/latest/use/configure/debug ;https://docs.semgrep.dev/cli-reference ;實測 2026-12-08:讀主線共用自檢的 `loaded_count`;25 種情況主線、第一輪原型、新原型三版對照(`governance/review-reports/CSharp資安靜態檢查/evidence/r2fold/範圍7原型實跑_r2.txt`),六種入口改前改後輸出相同(`governance/review-reports/CSharp資安靜態檢查/evidence/r2fold/範圍7原型_六種入口改前改後對照_r2.txt`) |
| 範圍 7:不是一般檔的路徑不去讀 | 開具名管道會一直等另一端;要分辨「不是檔」的原因得用 `stat` | https://man7.org/linux/man-pages/man7/fifo.7.html ;https://docs.python.org/3/library/pathlib.html (2026-12-08 開頁);實測 2026-12-08:第一輪原型對具名管道 15 秒沒結束、新原型回一行問題(`governance/review-reports/CSharp資安靜態檢查/evidence/r2fold/範圍7原型實跑_r2.txt` 情況 17、18、24) |
| 範圍 7:規則檔也先看是不是一般檔(設計審第三輪) | 跟上一列同一個理由;掃描工具自己不載具名管道,所以不讀它不會讓兩邊對不上 | https://man7.org/linux/man-pages/man7/fifo.7.html ;實測 2026-12-08:規則目錄放具名管道,主線與第二輪原型 15 秒沒結束、第三輪原型 0.39 秒回一行問題;掃描工具對同一個目錄照常列出 14 條(`governance/review-reports/CSharp資安靜態檢查/evidence/r3fold/範圍7原型實跑_r3.txt` 情況 6、7) |
| 範圍 7:問不到規則清單時帶出這一次的原因與掃描工具講的頭兩行(設計審第三輪) | 規則檔載入失敗時掃描工具會印是哪一支檔、為什麼;官方的指令說明沒講這種情況的結束碼與輸出,原始碼的錯誤表有(讀不了 6、解析失敗與 id 重複 8)。這段文字沒有相容承諾,所以只原樣帶出、不解析 | https://ast-grep.github.io/reference/cli/scan.html (2026-12-08 開頁:只寫結束碼 0 與 1);https://raw.githubusercontent.com/ast-grep/ast-grep/main/crates/cli/src/utils/error_context.rs (2026-12-08 開頁);實測 2026-12-08:欄位名打錯、正規式括號不成對、缺 `language`、同 id 兩支檔四種各跑一次(`governance/review-reports/CSharp資安靜態檢查/evidence/r3fold/範圍7原型實跑_r3.txt` 情況 1–5、17、18) |
| 範圍 3:端點的識別字接控制器與動作名;濾掉不參與比對的端點;識別字相同而有匿名端點的要紅 | 傳統路由用一條樣板對所有動作;不參與 URL 比對的端點有專門的中繼資料 | https://learn.microsoft.com/en-us/aspnet/core/mvc/controllers/routing ;https://learn.microsoft.com/en-us/dotnet/api/microsoft.aspnetcore.routing.isuppressmatchingmetadata (2026-12-08 開頁);實測 2026-12-08:net9 小專案舊範本 5 次、新範本 16 次(`governance/review-reports/CSharp資安靜態檢查/evidence/r2fold/authtpl/變體結果彙總_r2.txt`) |
| SGC-8 多認換行;SGC-10 多認鏈尾 `.Build()` 與萬用子網域那個方法 | 正規式的 `.` 預設不跨行,要 `s` 旗標;兩種鏈尾都是建得出政策的寫法 | https://docs.rs/regex/latest/regex/ (2026-12-08 開頁);實測 2026-12-08:改前 0 命中、改後各 1 命中(`governance/review-reports/CSharp資安靜態檢查/evidence/r2fold/變形寫法逐條重跑_r2_改規則前.txt`、同目錄 `變形寫法逐條重跑_r2_改規則後.txt`);逐項拿掉規則條件(`governance/review-reports/CSharp資安靜態檢查/evidence/r2fold/sgc10-sgc8-mutate-r2.txt`);政策建構器直接 `Build()` 建得出一律放行又帶憑證的政策是第一輪 net9 實跑過的(`governance/review-reports/CSharp資安靜態檢查/evidence/r1fold/c1-cors-dotnet.txt`) |
| SGC-7、15、18 的訊息改寫 | 原訊息的修法對某些命中做不到或不對:給前端腳本讀的 Cookie 本來就要關 `HttpOnly`;`IApplicationBuilder.Map` 是分支不是端點;官方列的轉址修法沒有 `HttpResponse.Redirect` 能用的 | https://learn.microsoft.com/en-us/aspnet/core/security/anti-request-forgery ;https://learn.microsoft.com/en-us/dotnet/api/microsoft.aspnetcore.builder.mapextensions.map ;https://learn.microsoft.com/en-us/aspnet/core/security/preventing-open-redirects (2026-12-08 開頁);實測 2026-12-08:三種寫法都被命中(`governance/review-reports/CSharp資安靜態檢查/evidence/r2fold/變形寫法逐條重跑_r2_改規則前.txt`),新訊息 103、109、109 字、自檢通過(`governance/review-reports/CSharp資安靜態檢查/evidence/r2fold/hits-r2fold.txt`) |
| 範圍 5:手冊改四處、新段寫三條路 | 只加一段的話,照手冊既有的修法表走兩步就會被叫去簽校準 | 實測 2026-12-08:直接呼叫主線 `scripts/lumos` 的 `_secev_min_kinds`、`_secev_format_judgments`、`_secev_kind_verdict`(`governance/review-reports/CSharp資安靜態檢查/evidence/r2fold/i1-資安證據閘函式層實跑.txt`;沒有跑整條指令);讀主線手冊 `10-資安護欄.md` 的〈四〉〈五〉〈六〉 |
| 範圍 1:建置逾時算沒檢查到、要調預算 | 整專案命令逾時記成環境類、自動放行 | 實測 2026-12-08:讀主線 `scripts/lumos` 的 `_lint_project_run_one`(逾時那一支記 env、訊息帶「可調 lint_new.budget_sec」)與 `_LINT_NEW_DEFAULTS`(總預算 300 秒);席位量的建置秒數沒重跑 |
| 附錄 G 第五道:升級前量大檔上單條規則的掃描秒數 | 順序規則的掃描時間隨句數平方成長;回合結束檢查的預算是所有規則共用的 | 實測 2026-12-08:讀主線 `scripts/lumos` 的 `_LINT_NEW_WORKTREE_FLOOR_SEC` 那一行註解(鉤子給的預算約 19 秒);單檔 1000、2000、4000、8000 句時 0.16、0.58、2.29、9.84 秒(`governance/review-reports/CSharp資安靜態檢查/evidence/r2fold/r2-SGC17大檔秒數.txt`) |
| 範圍 7:訊息長度只加註解不改算法 | 數原文字數只會偏嚴 | 實測 2026-12-08:55 組跳脫引號的訊息原文 122 字被報超過、實印 67 字(`governance/review-reports/CSharp資安靜態檢查/evidence/r1fold/b1-b2-b3-現況.txt`) |
| 範圍 8:測試釘範本的 `--format sarif`、恰好一個、沒有 `--json` | 三種改法都讓回合結束檢查整道靜默失效 | 實測 2026-12-08:同一處新增空 catch,範本 `--format sarif` 時 `lint-new --worktree` 結束碼 1 blocked,`--format json` 時結束碼 3 env-unavailable 自動放行;ast-grep 0.51.2 直接跑 `--format json` 結束碼 2(`governance/review-reports/CSharp資安靜態檢查/evidence/l4sec/exp/out-sarif.stdout.txt`、同目錄 `out-json.stdout.txt`、`direct-json.err.txt`);`--format sarif --json`、兩個 `--format` 直接跑都是結束碼 2(`governance/review-reports/CSharp資安靜態檢查/evidence/r1fold/c5-format.txt`;後兩種沒有再經過 `lint-new` 跑一次,後果是照前一種推的) |
| 範圍 9:負向斷言的兩道判法與否定詞清單、子句以句號分號換行切 | 對現文 0 誤擋、抓得到另起一句的相反話;同子句內的擋不到,照實當黑名單 | 實測 2026-12-08:`neg_probe.py` 對地基原文與複本各 0 個問題,五種改壞抓到四種(`neg-run.txt`) |
| 範圍 9:型錄節首段釘哪幾句;保留代號用明列的常數 | 每句各管一條會被後續計劃依賴的規矩;「SGC-4 保留」那一句第 5 層本來就要改,不釘;從文字抓代號抓不準 | 實測 2026-12-08:五句在地基原文與複本的節首段各恰好一次(`governance/review-reports/CSharp資安靜態檢查/evidence/l4sec/neg-run.txt` 的 N3);節首段簡單抓 `SGC-數字` 得 4、6、9、16、19、25(`governance/review-reports/CSharp資安靜態檢查/evidence/r1fold/k4-k6-k5.txt`) |
| 範圍 9:整句釘多釘「這幾個代號保留、不拿去編別的規則」 | 這一句被貼兩次時共用自檢與負向斷言原型都不報 | 實測 2026-12-08:上一輪複本的型錄節首段這一句出現兩次,共用自檢照樣結束碼 0(〈實測〉九;`governance/review-reports/CSharp資安靜態檢查/evidence/l4sec/selfcheck-final.json` 是在那份複本上跑的) |
| 範圍 4:總表併進 C# 型錄成一節、不另開檔 | Kotlin 主型錄把現成工具、資安包的檢查與自寫規則放同一支檔,用「現成規則」欄寫誰抓;型錄另開節、不跟別的表合成一張有先例 | 實測 2026-12-08:讀主線 `skills/kotlin-idioms/checks-catalog.md` 主表(「現成規則」欄有「資安包:…」的列);[[Systems/kotlin規則包]] 的 WHY(型錄新增節,「不選:跟決策表合成一張」——講的是同一支檔另開一節);複本試併後三種自檢與 `-k csharp` 測試不受影響(`governance/review-reports/CSharp資安靜態檢查/evidence/r1fold/併檔試跑.txt`) |
| 範圍 3:範本放 `test-templates.md`、節編號 T1;不接 `template_problems` | 比照 Kotlin 的放法;共用自檢的範本節核對綁 Kotlin 主型錄的欄位 | 實測 2026-12-08:讀主線 `skills/kotlin-idioms/test-templates.md`(每節 `## T<n>`)與共用自檢的 `template_problems`、`template_sections`、`TEMPLATE_HEADING_RE`(讀碼,〈實測〉十) |
| 範圍 4:「誰抓」欄寫分析器代號要實跑過或有原文 | 只確認代號存在不算涵蓋 | [[Systems/kotlin規則包]] |
| 升級條件的前四道(附錄 G;第五道見上面那一列);SGC-13 升級前先收窄是第四道的一例 | 2026-12-08 裁定(採乙:改壞證據升級前補);帶已知誤報樣本的規則搬進接閘級或覆核級過不了共用自檢;升級量測量不出漏 | [[Systems/kotlin規則包]] 的 WHY(自寫規則要附逐項改壞證據);實測 2026-12-08:SGC-15 搬進接閘級 3 個問題、SGC-11 搬進覆核級 3 個問題、SGC-7(沒有已知誤報樣本)搬進接閘級通過(`governance/review-reports/CSharp資安靜態檢查/evidence/r1fold/k4-k6-k5.txt`);`review-fp-ConfigKeyName.cs` 第 14 行被 `cs-auth-tvp-literal-signing-key` 命中(`governance/review-reports/CSharp資安靜態檢查/evidence/r1fold/hits-r1fold.txt`);壞例目錄放不命中的檔自檢照過(〈實測〉十) |
| 範圍 5:處理方式是不簽「校準樣本有代表性」;段落不限 C# | 登記檔的證據項沒有 limitations 欄位;同樣的假合格別的工具也有 | 實測 2026-12-08:讀主線 `scripts/lumos` 的 `_SECEV_ITEM_KEYS`、`_SECEV_JUDGMENTS`、`_SECEV_JUDGMENT_FORMATS` 與手冊 `10-資安護欄.md` 的判斷表、結果表(沒實跑);非 C# 的重現 `governance/review-reports/CSharp資安靜態檢查/evidence/r1fold/repro_semgrep_shape.out.txt` |
| 〈回退〉:找誰宣告了停放級設定用看宣告檔、不用冒煙 | 冒煙只驗命令跑不跑得動 | 實測 2026-12-08:臨時專案宣告停放設定,退版後 `lint-check --smoke` 仍說健康;`grep` 宣告檔找得到(`governance/review-reports/CSharp資安靜態檢查/evidence/r1fold/k2-冒煙找不出宣告停放級.txt`) |
| 技能文件補「超過大小上限的產生碼檔會先被擋」 | 大小檢查在看檔名之前 | 實測 2026-12-08:70002 行的 `src/Api.g.cs` 被 `lint-new --worktree` 判 blocked(`governance/review-reports/CSharp資安靜態檢查/evidence/r1fold/r1-oversize.txt`) |
| 每條檢查要有來源 | 使用者規矩 | [[Systems/kotlin規則包]] |

## 舊否決比對

2026-12-08 在本計劃的工作樹(主線 3dd7780b0 之上)重敲 `lumos rejections`:共 744 筆(WHY 行裡放棄的方案 596、被翻案的決策 79、內文寫著不做的有效決策 48、作廢或否決的整篇 21)。整份由一個沒看過本計劃結論的乾淨代理讀完、按概念對本計劃的做法;它點出要表態的幾條,編寫員逐條開原筆記核過原文(下表後半「2026-12-08 新增」那幾列)。前半是 2026-12-06、12-07 查的;這次只確認那幾篇節點在主線圖譜還在,內容沒有逐列重讀。修訂版三表裡跟原範圍 6 有關的兩列(翻案 `Projects/CSharp檢查閘真的擋_計劃`〈不做〉、跟「不防 AI 刻意偽造」怎麼擺)隨範圍 6 移到獨立計劃素材,這份不再有翻案。

| 舊決定(出處) | 說什麼 | 這份 |
|---|---|---|
| `Systems/kotlin規則包` | 否決「資安自寫規則都放 rules/」「新規則直接全放 rules/」「有出處就直接放」 | 一致:11 條都有出處,仍全部停放 |
| `Systems/csharp規則包` 的 WHY(地基寫的) | 不選「替 C# 另寫一支自檢程式」 | 一致:自檢走共用 `check.py --alert-pack`;範圍 7 只修它的讀檔出口、加一道跟掃描工具對規則清單,不加命令列參數、不另寫 |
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
| (2026-12-08 新增)`Systems/kotlin規則包` 的 WHY(自寫規則的逐例測試) | 不選「只靠審查席點名補例」;要附改壞列舉證據:逐項拿掉每個比對樣式、正規式選項、結構條件,每項都要有例子變紅 | **停放時沒做到,寫成升級條件**:SGC-10 第一輪改規則時做了逐項拿掉(當時兩個結構條件沒有例子守),第二輪再做一次(八項都有樣本行對著);SGC-8 第二輪也做了(四項)。其餘 9 條仍只有樣本層的證據。2026-12-08 裁定採乙:升級前補齊,寫進附錄 G 第二道、REVISIT 2027-03-05 與 `Systems/csharp規則包` 的 RULE(範圍 6)。Kotlin 那條 WHY 管不管停放級,架構對齊席也判不準,留給使用者複核 |
| (2026-12-08 新增)`Systems/kotlin規則包` 的 WHY(型錄現成規則欄) | 不選「只比對工具的代號清單」;寫某條檢查涵蓋某種寫法,要實跑過或有寫明判斷條件的原文 | 修訂版五有三處沒照做(CA5396、CA5382 與 CA5383、CA5390 只核了標題就寫成涵蓋),設計審第一輪正確性席點出,已逐條回官方原文改掉(附錄 F);範圍 4 的總表「誰抓」欄照這條寫;SGC-8 與 CA5359 就是照這條改口 |
| (2026-12-08 新增)`Systems/kotlin規則包` 的 WHY(`--alert-pack` 讀型錄與技能文件) | 不選「保留『沒比對』放行」;明給的檔不在、不是 UTF-8 都算問題 | 一致:範圍 7 把「讀不了」也算成問題、結束碼 1,不改成略過;規則清單跟掃描工具對不上、或問不到清單,照同一個道理算成問題(改法三) |
| (2026-12-08 新增)`Systems/test-guard` 的 WHY | 推送範圍本身把 `lint_new.gate` 放寬時照起點那一版判(不然同一次推送就能先關閘再帶進壞改動) | 同一類缺口、這份沒補:同一批改動關分析器規則或拿掉分析器時閘不擋(b07、b08)。那條決定管的是 lumos 自己的閘值,分析器的規則設定在專案檔與 `.editorconfig`,補法要比兩版規則生效集,已拆成獨立計劃(〈不做〉第 1 條、REVISIT 2027-01-15);這段期間照實寫成現況 |
| (2026-12-08 新增)`Systems/kotlin規則包` 的 WHY(型錄新增節) | 不選「跟決策表合成一張」 | 一致:那條講的是在同一支型錄檔另開一節、不跟既有的表合成一張;這份的〈資安涵蓋〉就是在 C# 型錄另開一節。修訂版五拿它當「兩支檔並存」的先例是引錯了(設計審第一輪整合席點出),已改 |


## 驗收條款

- [S1] [scope:2] 當以接閘設定或覆核設定掃 11 條資安規則的壞例與好例時,結果 應 為 0 命中。 [test:t_csharp_rulepack_security_not_wired]
- [S2] [scope:2] 當以停放設定掃資安壞例時,11 條規則 應 各自命中自己的壞例,處數與行號 應 等於預期值表;當以三級設定掃不是 `review-fp-` 開頭的資安好例時 應 0 命中(其中 `FrameworkRejectsAnyOrigin.cs` 寫的是 `AllowAnyOrigin()` 配 `AllowCredentials()`,應 不被 `cs-auth-cors-any-origin-with-credentials` 命中);當掃五支 `review-fp-` 開頭的資安好例時,每一支 應 被停放級裡它所屬的那條規則命中。處數與行號要逐一比(不是只看有沒有命中):SGC-10 的兩個結構條件被拿掉時共用自檢照樣通過,只有處數會變。 [test:t_csharp_rulepack_security_rules]
- [S3] [scope:2] 當最上層語句檔案或一般方法先呼叫 `UseAuthentication()` 再呼叫 `UseAuthorization()` 時,`cs-auth-useauthorization-without-prior-useauthentication` 應 不命中;當只有 `UseAuthorization()` 時 應 命中一次。 [test:t_csharp_rulepack_security_toplevel_order]
- [S4] [scope:2] 當規則包加了第一批資安規則後跑共用自檢(`check.py --alert-pack … --fp-must-hit --require-ignores`)時,它 應 以 0 結束並印「告警規則包自檢通過」,停放級條數 應 比加入前多 11;當型錄少一列、規則少一項 `ignores`、訊息少了半形分號或超過 120 字、缺壞例、已知誤報樣本改名成一般好例其中任一種發生時,它 應 以 1 結束並點名那條規則。 [test:t_csharp_rulepack_security_selfcheck]
- [S5] [scope:2] 當列舉規則包時,`cs-auth-` 規則 應 恰好 11 條、全部在 `rules-unwired/`,`rules/` 與 `rules-review/` 應 沒有任何 `cs-auth-` 規則,`rules-review/.gitkeep` 應 還在;清單型那一條的嚴重度 應 是 info、其餘 10 條 應 是 warning;代號集合 應 恰好是 SGC-6、7、8、10、11、12、13、14、15、17、18;測試裡明列的保留代號常數(SGC-9、16、19、20、21、22、23、24、25)裡每一個代號 應 不出現在任何規則檔的訊息、〈告警型錄〉表列與〈資安涵蓋〉節。 [test:t_csharp_rulepack_security_levels]
- [S6] [scope:2] 當地基的分級釘測試在加了 11 條資安規則、期望跟著改之後跑時,它 應 綠;當把其中一條資安規則搬進 `rules/` 時,分級釘 應 紅,共用自檢 應 以 1 結束並指出型錄級別不符。 [test:t_csharp_rulepack_samples]
- [S7] [scope:2] 當讀 `csharp-idioms` 的〈資安自寫規則〉小節時,每條 `cs-auth-` 規則的「`規則 id`(型錄代號 SGC-n)」標註 應 在整份技能文件各恰好出現一次,小節 應 寫明真正會擋的是分析器、關簽章驗證沒有任何機檢;當所有 `cs-auth-` 規則都在 `rules-unwired/` 時,小節 應 寫明全部停放不接閘;技能文件裡「N 條資安規則」「這 N 條」這類數字 應 等於 `cs-auth-` 規則檔的實際數目;〈回合結束檢查〉 應 寫明超過大小上限的檔會先被擋、產生碼檔名也一樣;〈回合結束檢查〉講「接閘級目前只有」的那一句列出的規則 id 應 等於 `rules/` 底下實際的規則檔。 [test:t_csharp_skill_security_rules_notes]
- [S8] [scope:1] 當讀 `csharp-idioms` 的〈資安分析器配方〉小節時,應 寫明 CA5404 管的四個屬性與不管簽章、首次開分析器要單獨提交、同一批改動關規則或拿掉分析器時閘不擋也不提醒、建置逾時算沒檢查到並點名 `lint_new.budget_sec`。 [test:t_csharp_skill_security_wiring_notes]
- [S9] [scope:1] 當照配方在小專案加入 `ValidateLifetime = false` 時,`lumos dotnet-sarif` 的報告 應 含 CA5404,`lumos lint-new` 應 擋下並點名該行;當只改到帶既有告警的舊檔時 應 判 clean;當加入 `RequireSignedTokens = false` 或 `ValidateIssuerSigningKey = false` 時,報告 應 沒有對應告警。 [manual:secrepo 的情境分支已經不在,要重建:照證據目錄 r1fold/secrepo-base 的基準檔在暫存區建小專案並照技能文件配方開分析器,自己做三筆改動(新增 ValidateLifetime = false、只改帶既有告警的舊檔、新增兩個簽章開關設 false)各跑一次 dotnet-sarif 與 lint-new,結果記進 Verification 筆記]
- [S10] [scope:3] 當範本貼進乾淨專案時,三支測試 應 全過;當有一支最小 API、控制器動作或漏在群組外的端點沒掛授權時,SEC01 應 紅並點名該端點;群組已掛授權的端點 應 不被點名。 [manual:用證據目錄 r2fold/authtpl 的方案檔、專案檔、被測程式與跑變體的小程式(去掉 .txt 副檔名、檔名裡的底線換回資料夾)在暫存區重建,測試原始碼用落地後 test-templates.md 的 T1 那一份,clean、V1、V2、V3 各跑一次,輸出記進 Verification 筆記]
- [S11] [scope:3] 當有鎖的控制器動作或授權群組裡的端點被標成匿名、而不在白名單時,SEC02 應 紅並點名,SEC01 應 仍綠。 [manual:同 S10 重建的 authtpl,V4A、V4B 各跑一次]
- [S12] [scope:3] 當白名單裡有一項對不到任何現存的匿名端點時,SEC03 應 紅並列出那一項。 [manual:同 S10 重建的 authtpl,在白名單多加一項不存在的路由跑一次]
- [S13] [scope:3] 當應用程式沒有任何路由端點時,三支測試 應 全紅,訊息 應 含 `SEC00` 與「檢查空轉」。 [manual:同 S10 重建的 authtpl,NOEP 跑一次]
- [S14] [scope:3] 當設了後備政策時,裸端點 應 不讓 SEC01 紅;不在白名單的匿名端點 應 仍讓 SEC02 紅。 [manual:同 S10 重建的 authtpl,FALLBACK、V1+FALLBACK,另加 V4A 配 FALLBACK 跑一次]
- [S15] [scope:4] 當讀 `checks-catalog.md` 的〈資安涵蓋〉節時,每條 `cs-auth-` 規則 應 至少有一列引到它,該列的代號與規則 id 應 跟規則檔一致、級別 應 跟〈告警型錄〉那一列一致,每一列的出處欄與實測狀態欄 應 不空;講「排在 `UseRouting` 前面的 `UseAuthorization`」的那一列 應 指 ASP0001、應 不指任何自寫規則;「誰抓」欄寫到分析器代號(`CA` 或 `ASP` 加數字、`S` 加數字)的每一列 應 帶「抓」「不管」「可能,沒實跑」三種字樣之一;節首段 應 有一句指到〈告警型錄〉,〈告警型錄〉節首段 應 有一句指到〈資安涵蓋〉;型錄所在的資料夾 應 沒有 `security-checks.md` 這支檔。 [test:t_csharp_security_catalog_covers_rules]
- [S16] [scope:4] 當讀 `checks-catalog.md` 的〈資安涵蓋〉節時,〈沒檢查的〉小節 應 存在,且 應 列出附錄 C 各項,包含「關簽章驗證」「資安證據閘分不出規則有沒有載入」「行為測試範本沒貼進專案、或貼了沒有人跑」(三串都照附錄 C 的粗體字逐字比,含頓號);講 Cookie 的那一項 應 不把 `SameSite` 與 `HttpOnly` 寫成 CA5382、CA5383 或 CA5396 會報。 [test:t_csharp_security_catalog_lists_unchecked]
- [S17] [scope:5] 當讀 `10-資安護欄.md` 講「閘看不到規則有沒有生效」的那一段時,它 應 位在 `## 四` 與 `## 五` 兩個標題之間;應 寫明閘只比工具名與版本、會把沒載入規則的報告判成合格,而且這不限哪一種工具;應 寫明 Roslyn 報告的工具名是編譯器名、版本要抄全字串;應 寫明不要為了這類報告把工具列進 `.lumos/security-tools.json`、沒有靜態分析工具時走替代欄並要簽 `manual_check_scope`、已經有工具時閘回缺證據是照實的結果、不要簽 `calibration_representative`、要放行走例外;這一段 應 不含可以照抄的登記範例,應 不出現 `limitations` 這個詞;當讀〈五〉判斷表的 `calibration_representative` 那一列、〈六〉修法表的 `missing:no_evidence` 與 `missing:human_review_missing` 兩列時,三列 應 各有一句指到〈四〉節尾,其中 `missing:human_review_missing` 那一列 應 同時出現 `calibration_representative` 與「不要」。 [test:t_secev_csharp_doc_states_limits]
- [S18] [scope:6] 當寫完四篇 Systems 節點時,`lumos lint` 與 `lumos doctor` 應 不因這幾篇多出新告警。 [manual:收工時各跑一次,輸出記進 Verification 筆記]
- [S19] [scope:7] 當帶 `--alert-pack` 而 `--catalog` 或 `--skill` 指的檔存在但讀取時丟出 `PermissionError`(或其他 `OSError`)時,共用自檢 應 以 1 結束、印一行以 `<catalog>:` 或 `<skill>:` 開頭並含「讀不到」與例外類別名的問題、應 不印 Traceback、應 不印「通過」,`--json` 時 `compared` 對應那一格 應 是 false;當 `--catalog` 指到資料夾時,問題 應 含「是資料夾」、應 不含「不在」;當指到不存在的路徑時 應 照舊含「不在」;當指到具名管道這類不是一般檔的路徑時,共用自檢 應 在 5 秒內以 1 結束、問題 應 含「不是一般檔」;當規則包裡一支規則檔讀取時丟出 `OSError` 或不是 UTF-8 時,共用自檢 應 以 1 結束、印一行以那支檔的「級別目錄/檔名」開頭並含「讀不到規則檔」或「規則檔不是 UTF-8」的問題、應 不印 Traceback、應 不印「通過」,其他規則檔 應 照常被讀到;當規則包裡一支規則檔是具名管道這類不是一般檔時,共用自檢 應 在 5 秒內以 1 結束、印一行以那支檔的「級別目錄/檔名」開頭並含「規則檔不是一般檔」的問題、應 不印 Traceback;當 `_load_rule_dirs` 沒收到 `errors` 參數而規則檔讀不了時,例外 應 照舊往上丟;不帶 `--alert-pack` 的 Kotlin 整套自檢輸出 應 不變。 [test:t_csharp_rulepack_alert_read_oserror]
- [S20] [scope:8] 當技能文件〈回合結束檢查〉範本命令的 `--format` 值不是 `sarif`(例如改成 `json`)、整個拿掉、出現兩次,或命令裡多了 `--json` 時,`t_csharp_idioms_stop_recipe_allowed` 應 紅;當 `--format sarif` 或 `--format=sarif` 恰好一次、沒有 `--json` 時 應 綠。 [test:t_csharp_idioms_stop_recipe_allowed]
- [S21] [scope:9] 當技能文件另起一個子句叫人把 `sgconfig-unwired.yml` 或 `sgconfig-review.yml` 接上、多貼一個指到這兩份設定的 json 範本、或補一句說規則會略過 `` `obj/` ``、`` `bin/` `` 而沒提 `.gitignore` 時,負向斷言測試 應 紅並印出是哪個子句、缺的是哪一類詞、那張詞表在測試的哪個常數;當技能文件與型錄是現文時 應 綠。 [test:t_csharp_idioms_skill_no_contradiction]
- [S22] [scope:9] 當型錄〈告警型錄〉節首段的五句規矩(代號不重用、停放的定義、`ignores` 不用資料夾名、建置資料夾靠 `.gitignore`、資安空號保留不拿去編別的規則)任何一句被拿掉或出現兩次、節首段補的那一句列的保留代號(範圍寫法展開後)跟測試裡的保留代號常數不是同一個集合(多一個或少一個都算)、或常數裡的代號出現在表列時,測試 應 紅,失敗訊息 應 指出要改的是節首段那一句、還是測試裡的保留代號常數或整句清單。 [test:t_csharp_alert_catalog_intro_pinned]
- [S23] [scope:7] 當帶 `--alert-pack` 而規則包裡有掃描工具會載入、共用自檢卻讀不到的規則(規則檔副檔名是 `.yaml`、放在級別目錄的子資料夾、接在帶註解的分隔線後面、檔頭有 BOM 而 `id:` 在第一行、寫成 `id :`)時,共用自檢 應 以 1 結束、印一行以那份設定檔的檔名開頭並含「掃描工具載入了自檢沒讀到的規則」與那條規則名稱的問題、應 不印「通過」;當自檢讀到的規則掃描工具沒有載入時 應 以 1 結束並印「自檢讀到、掃描工具卻沒載入的規則」;當掃描工具不認得 `--inspect entity` 或跑不起來時 應 以 1 結束並印含「問不到實際載入的規則清單」的問題、應 不印「通過」;當規則包裡有一支寫壞的規則檔(例如欄位名打錯)讓掃描工具整份載入失敗時,含「問不到實際載入的規則清單」的那一行 應 帶出那支規則檔的檔名;當既有規則檔只是檔頭多了 BOM(第一行是註解)、或目錄裡多一支空的規則檔時 應 照常通過;不帶 `--alert-pack` 的 Kotlin 整套自檢輸出 應 不變。 [test:t_csharp_rulepack_loaded_rules_match]
- [S24] [scope:3] 當讀 `skills/csharp-idioms/test-templates.md` 時,應 有標題以 `## T1` 開頭的一節,節裡 應 出現 SEC00、SEC01、SEC02、SEC03 四個標籤、四個使用前提與「工具不檢查它在不在、有沒有人跑」那一句;型錄〈資安涵蓋〉節裡每一個「範本 T<n>」應 對得到範本檔的一節;當把 `## T1` 那一節的標題改掉時,測試 應 紅。 [test:t_csharp_test_templates_sections]
- [S25] [scope:3] 當應用程式用傳統路由(`MapControllerRoute`)而控制器多一個不在白名單的匿名動作時,SEC02 應 紅並點名帶「[控制器.動作]」的識別字,有沒有後備政策都一樣;當傳統路由下沒有違規時,三支測試 應 全過(只用來產生連結的端點 應 不被 SEC01 點名);當兩個端點的識別字相同而其中有匿名端點時,SEC02 應 紅並印「共用同一個識別字」;當識別字相同的端點都掛授權時 應 不紅。 [manual:同 S10 重建的 authtpl,CONV、CONVDUMP、CONVDUMPFB、DUP、DUPAUTH 各跑一次]

## 預期值表

「實跑 2026-12-08」的輸出檔都在證據目錄的 `l4sec/`(下表只寫檔名;`exp/…` 是 `l4sec/exp/…`),是上一輪在地基分支的複本上跑的(〈實測〉八);標「主線重跑」的在 `l4sec2/主線複本重跑_2026-12-08.txt`(〈實測〉九:S1、S2、S3、S4 第一列的命中與自檢結果在主線複本重跑過,逐列相同)。標 `w27/…`、`w30/…` 的也在證據目錄,是 2026-12-05 前後的實跑、這次沒重跑。本計劃的新測試都還沒寫,所以「測試紅或綠」那幾列一律是推定。標「折入重跑」的在 `r1fold/`(〈實測〉十;S1、S2、S3、S4 第一列折入後都重跑過,除了 SGC-10 那一列以外跟先前逐列相同);標「原型」的是 `r1fold/範圍7原型實跑.txt`,那是複本上的原型、不是正式實作。標「第二輪重跑」的在 `r2fold/`(〈實測〉十一);標「新原型」的是 `r2fold/範圍7原型實跑_r2.txt`(同樣只在複本)。標「第三輪重跑」的在 `r3fold/`(〈實測〉十二),標「第三輪原型」的是 `r3fold/範圍7原型實跑_r3.txt`(只在複本)。S1 到 S4 第一列的命中第三輪用現行補丁重掃過:`r3fold/hits-r3fold.txt` 跟 `r2fold/hits-r2fold.txt` 只差 SGC-12 訊息那一行,所以下面標「實跑」「第二輪重跑」的處數與行號都還成立。

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | `sgconfig.yml`、`sgconfig-review.yml` 各掃 11 個 `samples/bad/cs-auth-*/` 與 `samples/good/cs-auth-*/` | 0 筆 | 實跑 2026-12-08:`hits-final.txt` 最右欄 11 列都是 0 |
| S2 | `sgconfig-unwired.yml` 掃 `samples/bad/cs-auth-read-token-no-validation/` | 2 處:`ReadTokenNoValidation.cs` 第 10、15 行 | 實跑 2026-12-08:`hits-final.txt` |
| S2 | 同上掃 `cs-auth-config-flag-false` | 3 處:`ConfigFlagFalse.cs` 第 11、12、17 行 | 實跑 2026-12-08:同上 |
| S2 | 同上掃 `cs-auth-cert-validation-disabled` | 4 處:`CertValidationDisabled.cs` 第 9、15、22、31 行(後兩處是等號後、參數列後換行的寫法) | 第二輪重跑 2026-12-08:`r2fold/hits-r2fold.txt`(先前是 2 處,規則改過) |
| S2 | 同上掃 `cs-auth-cors-any-origin-with-credentials` | 8 處:`CorsAnyOriginWithCredentials.cs` 第 9、14、19、24、29、34、39、44 行(運算式 lambda 三種參數寫法、區塊 lambda、匿名委派;接 `.Build()`、萬用子網域鏈尾、`AddPolicy` 裡接 `.Build()`) | 第二輪重跑 2026-12-08:`r2fold/hits-r2fold.txt`(第一輪送審時 2 處、第二輪送審時 5 處,規則改過兩次) |
| S2 | 三級設定掃 `samples/good/cs-auth-cors-any-origin-with-credentials/FrameworkRejectsAnyOrigin.cs`(`AllowAnyOrigin()` 配 `AllowCredentials()`) | 0 筆;同目錄 `CorsNamedOrigins.cs`(含接 `.Build()` 但沒帶憑證的方法)也是 0 筆 | 第二輪重跑 2026-12-08:`r2fold/hits-r2fold.txt` 那一列「一般好例」0(2 支) |
| S2 | 同上掃 `cs-auth-addauthorization-without-fallbackpolicy` | 2 處:`AddAuthorizationNoFallback.cs` 第 9、14 行 | 實跑 2026-12-08:同上 |
| S2 | 同上掃 `cs-auth-http-endpoint-literal` | 3 處:`HttpEndpointLiteral.cs` 第 10、11、16 行 | 實跑 2026-12-08:同上 |
| S2 | 同上掃 `cs-auth-tvp-literal-signing-key` | 1 處:`LiteralSigningKey.cs` 第 12 行 | 實跑 2026-12-08:同上 |
| S2 | 同上掃 `cs-auth-signature-validator-returns-token` | 2 處:`SignatureValidatorReturnsToken.cs` 第 13、19 行 | 實跑 2026-12-08:同上 |
| S2 | 同上掃 `cs-auth-minimal-endpoint-without-authorization` | 3 處:`Program.cs` 第 3、4、13 行 | 實跑 2026-12-08:同上 |
| S2 | 同上掃 `cs-auth-open-redirect-nonliteral` | 3 處:`OpenRedirect.cs` 第 10、15、18 行 | 實跑 2026-12-08:同上 |
| S2 | 三級設定掃 13 支不是 `review-fp-` 開頭的資安好例 | 各 0 筆 | 第二輪重跑 2026-12-08:`r2fold/hits-r2fold.txt`「一般好例」欄都是 0;共用自檢通過(它用三級設定掃整個 `samples/good/`) |
| S2 | 停放設定掃五支 `review-fp-` 資安好例 | `review-fp-BuilderSetFallback.cs` 第 13、18 行(SGC-11);`review-fp-ConfigKeyName.cs` 第 14 行(SGC-13);`review-fp-GroupAuthorized.cs` 第 8、9 行(SGC-15);`review-fp-MinimalHostAutoAdds.cs` 第 8 行(SGC-17);`review-fp-CheckedWithIsLocalUrl.cs` 第 17、22 行(SGC-18);都只被所屬那條命中 | 實跑 2026-12-08:`hits-final.txt` |
| S3 | `samples/good/cs-auth-useauthorization-without-prior-useauthentication/Program.cs`(最上層語句,先 `UseAuthentication` 再 `UseAuthorization`)與同目錄 `Startup.cs` | 0 筆 | 實跑 2026-12-08:`hits-final.txt` 那一列「一般好例」0 |
| S3 | 同名壞例 `Program.cs`(只有 `UseAuthorization`)、`Startup.cs` | 各 1 筆:`Program.cs` 第 4 行、`Startup.cs` 第 10 行 | 實跑 2026-12-08:`hits-final.txt` |
| S3 | 兩支壞例各補一行 `app.UseAuthentication();` | 0 筆(共用自檢改報「壞例沒命中」) | 實跑 2026-12-08:`mutate-run.txt` 的 M13 |
| S4 | 複本規則包(地基 4 條加第一批 11 條、型錄 15 列、技能文件 15 個標註) | 結束碼 0,輸出 `告警規則包自檢通過:15 條規則(接閘 1、覆核 0、停放 14)` | 第三輪重跑 2026-12-08:`r3fold/selfcheck-r3fold.txt`(乾淨的主線複本套現行補丁);先前:`r2fold/selfcheck-r2fold.txt`、`r1fold/selfcheck-r1fold.txt`、`selfcheck-final.json`、`mutate-run.txt` 的 M0;加入前同一份複本印「4 條規則(接閘 1、覆核 0、停放 3)」 |
| S4 | 型錄拿掉 SGC-7 那一列 | 結束碼 1,`cs-auth-config-flag-false: 型錄〈告警型錄〉沒有 SGC-7 這一列` | 實跑 2026-12-08:M1 |
| S4 | `cs-auth-config-flag-false.yml` 的 `ignores` 拿掉 `**/*.g.i.cs` | 結束碼 1,`…規則層 ignores 缺:**/*.g.i.cs` | 實跑 2026-12-08:M2 |
| S4 | `cs-auth-http-endpoint-literal.yml` 訊息的半形分號換成逗號 | 結束碼 1,`…message 要有分號,並寫「改用」或「改成」` | 實跑 2026-12-08:M6 |
| S4 | 同一條訊息加長到 140 字 | 結束碼 1,`…message 140 字,超過 120` | 實跑 2026-12-08:M7 |
| S4 | 刪掉 `samples/bad/cs-auth-open-redirect-nonliteral/` | 結束碼 1,`…缺壞例樣本 samples/bad/cs-auth-open-redirect-nonliteral` | 實跑 2026-12-08:M9 |
| S4 | `review-fp-GroupAuthorized.cs` 改名 `GroupAuthorized.cs` | 結束碼 1,好例第 8、9 行被 `cs-auth-minimal-endpoint-without-authorization` 命中(`sgconfig-unwired.yml`) | 實跑 2026-12-08:M10 |
| S5 | 列舉複本的 `configs/ast-grep/csharp/` | `rules-unwired/` 有 11 支 `cs-auth-*.yml`,`rules/`、`rules-review/` 沒有;嚴重度 1 條 info(`cs-auth-addauthorization-without-fallbackpolicy`)、10 條 warning | 實跑 2026-12-08:`emu-run.txt` 的分級表與嚴重度兩行 |
| S5 | 11 支規則檔訊息開頭的代號 | SGC-6、7、8、10、11、12、13、14、15、17、18 | 實跑 2026-12-08:共用自檢通過(它比每條規則的代號在型錄有一列、型錄每列的規則 id 對得上);型錄表列是這 11 個加地基 4 個 |
| S5 | 把一條規則的訊息代號改成 SGC-4 | 共用自檢結束碼 1、報 4 個問題(型錄與技能文件都對不上) | 實跑 2026-12-08:M8 |
| S5 | 把一條規則的訊息代號改成保留代號常數裡的 SGC-9,型錄與技能文件跟著改成 SGC-9 | 新測試紅,點名 SGC-9 | 未實跑,推定(測試還沒寫;這種改法共用自檢看不出來,因為三邊一致) |
| S6 | `_CSPACK_LEVELS` 加 11 條、都標 `rules-unwired`,其餘期望照範圍 2 列的改 | `t_csharp_rulepack_samples` 綠 | 未實跑,推定(這一階段不改測試)。不改期望時的現況:折入重跑 2026-12-08,複本跑 `-k csharp` 是 346 過、7 條斷言紅,紅的是 `t_csharp_rulepack_samples`(2 條)、`t_csharp_rulepack_good_cross_rule`(2 條)、`t_csharp_rulepack_messages_cite_catalog`、`t_csharp_rulepack_catalog_table_checks`、`t_csharp_idioms_skill_covers_all_rules`(各 1 條)(`r1fold/併檔試跑.txt`;第二輪的規則包重跑一次,同樣 346 過、7 條紅,`r2fold/k-csharp-r2.txt`;第三輪的規則包加第三輪原型再跑一次,同樣 346 過、7 條紅、同樣 5 支,`r3fold/k-csharp-r3.txt`) |
| S6 | `cs-auth-config-flag-false.yml` 搬進 `rules/` | 共用自檢結束碼 1,`…型錄 SGC-7 那一列的級別寫「停放」,規則檔在 rules/(應為「接閘」)` | 實跑 2026-12-08:M3。分級釘測試紅:未實跑,推定 |
| S7 | 複本的 `SKILL.md` | 15 條規則的標註各恰好一次;`skill_problems` 回空清單 | 實跑 2026-12-08:`emu-run.txt` 前兩行 |
| S7 | 技能文件拿掉 `cs-auth-cors-any-origin-with-credentials` 的標註 | 共用自檢結束碼 1,點名那一條 | 實跑 2026-12-08:M11。新測試查「全部停放、沒有機檢」那幾句:未實跑,推定 |
| S7 | 撤掉 SGC-8(規則檔、樣本、型錄列、技能標註),技能文件的「11 條」不改 | 新測試紅,點名技能文件寫 11、實際 10 | 未實跑,推定(測試還沒寫)。現況佐證:這樣撤完共用自檢照樣通過(14 條)、技能文件 4 處「11 條」還在(`r1fold/k4-k6-k5.txt`) |
| S7 | 〈回合結束檢查〉沒寫超過大小上限的檔會先被擋 | 新測試紅 | 未實跑,推定。它描述的現況:70002 行的 `src/Api.g.cs` 被 `lint-new --worktree` 判 blocked、理由「1 支檔太大沒被檢查」(`r1fold/r1-oversize.txt`) |
| S7 | 把 `cs-auth-config-flag-false.yml` 搬進 `rules/`,技能文件「接閘級目前只有 `cs-empty-catch`」那一句不改 | 新測試紅,點名那一句少列一條 | 未實跑,推定(測試還沒寫;讀主線技能文件,那一句現在只列 `cs-empty-catch`) |
| S8 | `csharp-idioms`〈資安分析器配方〉少寫「首次開分析器要單獨提交」 | 測試紅 | 未實跑,推定(小節與測試都還沒寫) |
| S8 | 同一小節少寫建置逾時那一項(沒有 `lint_new.budget_sec`) | 測試紅 | 未實跑,推定。它描述的現況:讀主線 `_lint_project_run_one`,逾時記環境類、訊息帶「可調 lint_new.budget_sec」 |
| S9 | 新增 `ValidateLifetime = false` | 結束碼 1,blocked,`src/SecApi/Program.cs:12 [CA5404]` | `w27/out/b03-lint-new-added.txt`(2026-12-05 實跑,編排者重跑一致;這次沒重跑。當時的 secrepo 情境分支已經不在,驗收時照 S9 的做法重建,行號以重建的為準) |
| S9 | 改到帶既有 S4830 的舊檔 | 結束碼 0,clean | `w27/out/b02-lint-new-existing.txt`(同上) |
| S9 | `RequireSignedTokens = false`、`ValidateIssuerSigningKey = false` | 報告沒有對應結果 | `w27/out/b04-dotnet-sarif-head.txt`(同一檔四行只報一行;同上) |
| S10 | clean(新範本) | 結束碼 0,3 過 | 第二輪重跑 2026-12-08:`r2fold/authtpl/out/a-New-clean.txt`(S10–S14、S25 的輸出都在 `r2fold/authtpl/out/`,彙總在 `r2fold/authtpl/變體結果彙總_r2.txt`;舊範本 2026-12-05 的輸出在 `w27/out/a-*.txt`) |
| S10 | V1 | 結束碼 1,`SEC01 沒掛授權也沒明講匿名的端點 1 個: GET /naked` | 第二輪重跑:`a-New-V1.txt` |
| S10 | V2 | 結束碼 1,SEC01 點名 `GET /api/reports/daily [Reports.Daily]` | 第二輪重跑:`a-New-V2.txt` |
| S10 | V3 | 結束碼 1,SEC01 點名 `DELETE /orders/{id:int}` | 第二輪重跑:`a-New-V3.txt` |
| S11 | V4A | 結束碼 1,SEC02 點名 `GET /api/admin/orders/{id:int} [AdminOrders.Get]`;SEC01 綠 | 第二輪重跑:`a-New-V4A.txt` |
| S11 | V4B | 結束碼 1,SEC02 點名 `GET /orders/export`;SEC01 綠 | 第二輪重跑:`a-New-V4B.txt` |
| S12 | 白名單多一項 `GET /nope` | 結束碼 1,`SEC03 白名單裡有 1 項對不到匿名端點: GET /nope`,另兩支綠 | 第二輪重跑:`a-New-STALE.txt`(第一次實跑到) |
| S13 | NOEP | 結束碼 1,三支全紅,訊息 `SEC00 一個路由端點都沒列到:檢查空轉…` | 第二輪重跑:`a-New-NOEP.txt` |
| S14 | FALLBACK;V1 配 FALLBACK | 都是結束碼 0、3 過 | 第二輪重跑:`a-New-FALLBACK.txt`、`a-New-V1FB.txt` |
| S14 | V4A 配 FALLBACK | 結束碼 1,SEC02 點名 `GET /api/admin/orders/{id:int} [AdminOrders.Get]` | 第二輪重跑:`a-New-V4AFB.txt`(第一次實跑到) |
| S15 | 〈資安涵蓋〉節把 `cs-auth-config-flag-false` 的代號寫成 SGC-8 | 測試紅,點名那一列 | 未實跑,推定(那一節與測試都還沒寫) |
| S15 | 〈資安涵蓋〉節有一列「誰抓」欄只寫 `CA5382`、沒寫「抓」「不管」「可能,沒實跑」 | 測試紅,點名那一列 | 未實跑,推定 |
| S15 | 複本的型錄尾端加〈資安涵蓋〉節(四列草稿) | 告警包自檢照樣 `告警規則包自檢通過:15 條規則(接閘 1、覆核 0、停放 14)`;C# 選擇點包自檢「選擇點表 69 列,乾節點規則 3 列,問題 0 個」;`-k csharp` 併檔前後都是 346 過、7 條斷言紅 | 折入重跑 2026-12-08:`r1fold/併檔試跑.txt` |
| S16 | 〈資安涵蓋〉節拿掉〈沒檢查的〉小節,或少列「關簽章驗證」「行為測試範本沒貼進專案、或貼了沒有人跑」 | 測試紅 | 未實跑,推定 |
| S16 | 〈沒檢查的〉把那一項寫成「行為測試範本沒貼進專案或沒有人跑」(少了頓號與「貼了」) | 測試紅 | 未實跑,推定(修訂版七的條款釘的是這一串,跟附錄 C 的原文對不上;現在兩邊同一串) |
| S16 | 〈沒檢查的〉寫「Cookie 的 `SameSite` 設成 None(分析器 CA5382、CA5383 開了會報)」 | 測試紅 | 未實跑,推定。依據:兩條規則的官方說明只講 `Secure`(附錄 F) |
| S17 | `10-資安護欄.md` 那一段少寫「會把沒載入規則的報告判成合格」 | 測試紅 | 未實跑,推定(那一段與測試都還沒寫)。它描述的現況:情境 8 判 qualified,`w27/out/b13-secev-scenarios.txt` 第 8 段(2026-12-05 實跑) |
| S17 | 那一段寫「在該項證據的 limitations 寫明…」 | 測試紅 | 未實跑,推定。依據:登記一項證據收的鍵 `_SECEV_ITEM_KEYS` 裡沒有 `limitations`(讀主線 `scripts/lumos`) |
| S17 | 〈六〉修法表 `missing:human_review_missing` 那一列維持原樣(只寫「照〈五〉請使用者簽」) | 測試紅,點名那一列沒有指到〈四〉節尾 | 未實跑,推定。它要擋的現況:必要種類含掃描、其他要人的判斷都簽了、只差 `calibration_representative` 時閘回 `missing:human_review_missing`;簽了就 qualified(函式層實跑 2026-12-08:`r2fold/i1-資安證據閘函式層實跑.txt` 第三段) |
| S17 | 新段沒寫 `manual_check_scope` | 測試紅 | 未實跑,推定。它描述的現況:工具清單沒有靜態分析類的工具時,`input-injection` 的最低種類是 behavior 與 review、多要 `manual_check_scope`(同一支輸出檔第一段) |
| S18 | 收工時對四篇 Systems 節點跑 `lumos lint`、`lumos doctor` | 不多出新告警 | 未實跑,推定(節點還沒寫;靠人跑) |
| S19 | 型錄檔存在、讀取時丟 `PermissionError` | 現況:結束碼 1,輸出是 traceback、最後一行 `PermissionError: [Errno 13] Permission denied: …`。改後:結束碼 1,一行 `<catalog>: 讀不到型錄檔(PermissionError:Permission denied):<路徑>`,沒有 Traceback | 現況:實跑 2026-12-08(`exp/perm.out.txt`,用權限 000 造的;主線重跑第 6 段一致)。改後:原型實跑 2026-12-08(用權限 000 造的);正式測試未實跑 |
| S19 | `--catalog` 指到一個資料夾 | 現況:結束碼 1,`<catalog>: 型錄檔不在:…`。改後:結束碼 1,`<catalog>: 型錄檔是資料夾、不是檔:<路徑>` | 現況:`r1fold/b1-b2-b3-現況.txt`。改後:原型實跑 2026-12-08 |
| S19 | `--catalog` 指到壞掉的符號連結 | 改前改後都是 `<catalog>: 型錄檔不在:…` | 現況:`r1fold/b1-b2-b3-現況.txt`。改後:原型實跑 2026-12-08 |
| S19 | `--catalog` 指到 `mkfifo` 建的具名管道(`--skill` 同) | 現況:結束碼 1,`<catalog>: 型錄檔不在:…`。改後:結束碼 1,`<catalog>: 型錄檔不是一般檔(具名管道、裝置這類不讀):<路徑>`,馬上結束 | 新原型實跑 2026-12-08(情況 17、18;修訂版六的寫法在同一個輸入上 15 秒沒結束) |
| S19 | 技能文件權限 000,帶 `--json` | 結束碼 1,`compared` 的 `skill` 是 false | 原型實跑 2026-12-08 |
| S19 | 規則檔 `rules-unwired/cs-auth-config-flag-false.yml` 存在、讀取時丟 `PermissionError` | 現況:結束碼 1,輸出是 traceback、最後一行 `PermissionError: [Errno 13] Permission denied: '…/rules-unwired/cs-auth-config-flag-false.yml'`,沒有「問題 N 個」。改後:結束碼 1,有一行 `rules-unwired/cs-auth-config-flag-false.yml: 讀不到規則檔(PermissionError:Permission denied)`,沒有 Traceback、不印「通過」(連帶共 25 個問題) | 現況:主線重跑第 4 段(實跑 2026-12-08,用權限 000 造的)。改後:原型實跑 2026-12-08 |
| S19 | 同一支規則檔尾補兩個位元組 0xFF 0xFE | 現況:結束碼 1,traceback,最後一行 `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 1300: invalid start byte`(沒有檔名)。改後:結束碼 1,有一行 `rules-unwired/cs-auth-config-flag-false.yml: 規則檔不是 UTF-8:第 N 個位元組讀不了(invalid start byte)`,其餘 14 條規則照常讀到(N 是那支檔原本的長度:第一輪的補丁 1300、現行補丁 1511) | 現況:主線重跑第 5 段(實跑 2026-12-08)。改後:原型實跑 2026-12-08 |
| S19 | 直接呼叫 `_load_rule_dirs` 不傳 `errors`,規則檔讀取丟 `PermissionError` | 例外往上丟(跟現在一樣) | 原型實跑 2026-12-08:丟 `PermissionError` |
| S19 | 不帶 `--alert-pack` 跑 Kotlin 整套自檢 | 輸出跟改之前逐位元組相同(另外五種入口也是:`--json`、`--catalog-only`、C# `--choice-pack`、`--alert-pack`、`--alert-pack --json`) | 新原型實跑 2026-12-08:同一份完整複本改前改後各跑一次,標準輸出與標準錯誤都相同(`r2fold/範圍7原型_六種入口改前改後對照_r2.txt`;第一輪原型的對照在 `r1fold/範圍7原型_六種入口改前改後對照.txt`;第三輪原型再跑一次仍然相同,`r3fold/範圍7原型_六種入口改前改後對照_r3.txt`) |
| S19 | `rules-unwired/cs-zz-fifo.yml` 是 `mkfifo` 建的具名管道(放在 `rules/` 同) | 現況(主線與修訂版七的寫法):15 秒沒結束、一行輸出都沒有。改後:結束碼 1、不到半秒,`rules-unwired/cs-zz-fifo.yml: 規則檔不是一般檔(具名管道、裝置、資料夾這類不讀)`,共「問題 1 個」 | 第三輪原型實跑 2026-12-08(情況 6、7;0.39 秒與 0.40 秒) |
| S19 | `rules-unwired/` 底下有一個叫 `cs-zz-dir.yml` 的資料夾 | 現況:traceback。改後:結束碼 1,`rules-unwired/cs-zz-dir.yml: 規則檔不是一般檔(具名管道、裝置、資料夾這類不讀)` | 第三輪原型實跑 2026-12-08(情況 8;修訂版七的寫法報的是「讀不到規則檔(IsADirectoryError:Is a directory)」) |
| S20 | 範本 `--format sarif`;臨時專案新增一處空 catch,跑 `lint-new --worktree --json` | 結束碼 1,`"status": "blocked"`,`src/App/Svc.cs:5 [cs-empty-catch]` | 實跑 2026-12-08:`exp/out-sarif.stdout.txt`、`exp/out-sarif.stderr.txt` |
| S20 | 同上,範本改成 `--format json` | 結束碼 3,`"status": "env-unavailable"`,「有命令跑不動(已自動放行並記帳)」——同一處空 catch 沒被擋 | 實跑 2026-12-08:`exp/out-json.stdout.txt`、`exp/out-json.stderr.txt`;ast-grep 直接跑結束碼 2(`exp/direct-json.err.txt`) |
| S20 | 範本寫成 `--format sarif --json`;或寫兩次 `--format sarif` | ast-grep 0.51.2 直接跑:結束碼 2,分別報 `cannot be used with '--json'`、`cannot be used multiple times` | 實跑 2026-12-08:`r1fold/c5-format.txt`(直接跑 ast-grep;沒有再經過 `lint-new`) |
| S20 | 範本寫成 `--format=sarif` | ast-grep 照常輸出 SARIF | 實跑 2026-12-08:`r1fold/c5-format.txt` |
| S20 | 測試在範本是 `--format json`、兩個 `--format`、多了 `--json` 時紅,`--format sarif` 恰好一次時綠 | 紅、紅、紅;綠 | 未實跑,推定(斷言還沒加;現況是都綠——讀測試原文,它沒有任何一條比 `--format` 或 `--json`) |
| S21 | 地基原文、複本現文 | 0 個問題 | 實跑 2026-12-08:`neg-run.txt` 前兩行(原型腳本,不是正式測試) |
| S21 | 「誤報還沒量夠,不要接;」後面另起子句「急的話可以把 `sgconfig-unwired.yml` 也寫進去」 | 紅,點名那個子句 | 實跑 2026-12-08:`neg-run.txt` 改壞甲(原型) |
| S21 | 補一句「其實規則也會略過 `obj/` 底下的檔」 | 紅 | 實跑 2026-12-08:改壞丙(原型) |
| S21 | 多貼一個指到 `sgconfig-unwired.yml` 的 json 範本 | 紅 | 實跑 2026-12-08:改壞戊(原型) |
| S21 | 技能文件多一句講怎麼宣告 `sgconfig-review.yml`(規則升到覆核級之後的正當改寫),句裡沒有清單上的否定詞 | 紅;訊息印出那個子句、說缺的是否定詞、指到測試裡那張詞表的常數名 | 未實跑,推定(設計審第三輪回滾席第 6 條;這是測試該跟著改的時候,附錄 G 的同步清單有列) |
| S21 | 同一個子句裡接「不要接,除非想多看幾條」 | **不紅(已知漏,照實釘成現況)** | 實跑 2026-12-08:改壞乙(原型) |
| S22 | 型錄節首段拿掉「不用資料夾名」 | 紅,點名那一句 | 實跑 2026-12-08:改壞丁(原型) |
| S22 | 型錄節首段現文(地基原文與複本) | 釘的五句各恰好一次 | 實跑 2026-12-08:`neg-run.txt` 的 N3(原型釘的是地基五句,含現在不釘的「SGC-4 保留…」;「這幾個代號保留…」那一句在現行補丁的節首段出現一次,讀補丁) |
| S22 | 節首段「這幾個代號保留、不拿去編別的規則」那一句出現兩次 | 紅,點名那一句與次數 2 | 未實跑,推定(原型只釘五句)。現況佐證:上一輪複本這一句出現兩次,共用自檢結束碼 0(〈實測〉九) |
| S22 | 保留代號常數裡的 SGC-9 出現在〈告警型錄〉表列 | 紅 | 未實跑,推定 |
| S22 | 節首段補的那一句拿掉「SGC-16」 | 紅,點名常數裡的 SGC-16 沒被提到 | 未實跑,推定 |
| S22 | 保留代號常數拿掉 SGC-19(第二批入包),節首段那一句仍寫「SGC-19 到 SGC-25」 | 紅,點名那一句多列了 SGC-19 | 未實跑,推定(修訂版六的單向比對在這裡會綠,回滾席第二輪第 2 條) |
| S22 | 第 5 層把「SGC-4 保留給第 5 層計劃的指標規則」那一句改掉 | 綠(這一句不釘) | 未實跑,推定 |
| S22 | 上面任何一種紅 | 失敗訊息裡有「改節首段那一句」或「改測試裡的常數(整句清單)」其中一種指路 | 未實跑,推定(設計審第三輪回滾席第 6 條) |
| S23 | `rules/cs-zz-yaml.yaml`(error 級);`rules/sub/cs-zz-sub.yml`;`rules/cs-empty-catch.yml` 尾端接 `--- # second rule` 與一條 `id: cs-zz-second` 的規則 | 現況(主線與修訂版六的寫法):共用自檢通過、印 15 條;ast-grep 用接閘設定照樣載入。改後:結束碼 1,`sgconfig.yml: 掃描工具載入了自檢沒讀到的規則:cs-zz-yaml(規則檔要直接放在 rules/ 底下、副檔名 .yml、一檔一條、id: 頂格寫且冒號前不留空白、檔頭不帶 BOM)`(另兩種的規則名是 `cs-zz-sub`、`cs-zz-second`) | 新原型實跑 2026-12-08(情況 1、2、3,三版對照) |
| S23 | `rules/cs-zz-bom.yml`(檔頭 BOM、第一行 `id: cs-zz-bom`);`rules/cs-zz-space.yml`(`id : cs-zz-space`);`rules-unwired/cs-zz-yaml.yaml` | 現況:主線自檢通過,ast-grep 照載。改後:結束碼 1,同一種問題行(第三種以 `sgconfig-unwired.yml:` 開頭) | 現況:`r1fold/b1-b2-b3-現況.txt`。改後:新原型實跑 2026-12-08(情況 4、5、6) |
| S23 | `rules/cs-zz-link.yml` 是指到別處的符號連結;停放級放一條 `severity: off` 的規則 | 改後多一行 `…: 自檢讀到、掃描工具卻沒載入的規則:<id>`,結束碼 1(這兩種主線本來就因為缺樣本、嚴重度不對而紅) | 新原型實跑 2026-12-08(情況 7、11) |
| S23 | 用一支不認得 `--inspect` 的替身當 `--sg`;`--sg` 指到只會失敗的腳本 | 結束碼 1,三份設定檔各一行 `<pack>: sgconfig.yml 問不到實際載入的規則清單(ast-grep 結束碼 2,它說:error: unexpected argument '--inspect' found / Usage: ast-grep scan [OPTIONS] [PATHS]...;常見原因:規則檔寫壞、掃描逾時、ast-grep 跑不起來,或這一版沒有 --inspect entity):沒核對到,不算檢查過`(只會失敗的腳本那一種,括號開頭是「ast-grep 結束碼 1,沒有印出規則清單」),不印「通過」 | 第三輪原型實跑 2026-12-08(情況 12、13;「不認得」是包裝腳本模擬的。修訂版七的訊息括號裡只有固定的三個原因,`r2fold/範圍7原型實跑_r2.txt` 情況 12、13) |
| S23 | `rules-unwired/cs-zz-bad.yml` 把 `rule:` 打成 `rulez:`(正規式括號不成對、缺 `language` 兩種同) | 結束碼 1,有一行 `<pack>: sgconfig-unwired.yml 問不到實際載入的規則清單(ast-grep 結束碼 8,它說:Error: Cannot parse rule <路徑>/rules-unwired/cs-zz-bad.yml / Help: The file is not a valid ast-grep rule. Please refer to doc and fix the error.;常見原因:…):沒核對到,不算檢查過`——帶出那支檔的檔名;另兩份設定檔照常比 | 第三輪原型實跑 2026-12-08(情況 1、2、3;修訂版七的寫法在同樣的輸入上只印固定的三個原因) |
| S23 | `rules-unwired/` 裡兩支檔同一個 id | 結束碼 1,那一行括號開頭是「ast-grep 結束碼 8,它說:Error: Duplicate rule id … is found」(另有既有的「id 重複」那一行) | 第三輪原型實跑 2026-12-08(情況 4) |
| S23 | 只有 `--inspect entity` 卡住的替身,掃描逾時臨時設成 3 秒(函式層) | 第一份設定檔的原因是「掃描逾時(3 秒)」,後兩份是「前面的掃描已經逾時,這一份沒再問」,總共約 3 秒 | 第三輪原型實跑 2026-12-08(情況 17;直接呼叫函式,沒有等滿正式的 120 秒) |
| S23 | 路徑上沒有 ast-grep、不帶 `--sg` | 結束碼 2,`找不到 ast-grep(帶 --sg <路徑>,或裝 ast-grep 0.51 以上):樣本沒驗到,不算檢查過`(跟現在一樣) | 新原型實跑 2026-12-08(情況 14) |
| S23 | `rules/cs-zz-empty.yml` 空檔;`rules/cs-zz-comment-only.yml` 只有註解;既有規則檔檔頭加 BOM(第一行是註解) | 改前改後都通過、印 15 條(修訂版六的寫法對前兩種會報;現在刻意不報) | 新原型實跑 2026-12-08(情況 8、9);檔頭 BOM 那一種:`r1fold/b1-b2-b3-現況.txt` 與第一輪原型實跑(新原型沒有另外重跑這一種) |
| S24 | `test-templates.md` 的 `## T1 端點授權` 標題改成 `## 端點授權` | 測試紅 | 未實跑,推定(範本檔與測試都還沒寫)。認節的 `template_sections` 看的是 `## T` 加數字開頭的標題(讀碼) |
| S24 | 〈資安涵蓋〉節寫「範本 T2」而範本檔只有 T1 | 測試紅,點名 T2 | 未實跑,推定 |
| S25 | CONVDUMPFB(傳統路由、有後備政策、多一個匿名動作 `DebugDump`) | 舊範本:結束碼 0、三支全綠。新範本:結束碼 1,`SEC02 明講匿名但不在白名單的端點 1 個: ANY /{controller=Home}/{action=Index}/{id?} [Home.DebugDump]` | 第二輪實跑 2026-12-08:`r2fold/authtpl/out/a-Old-CONVDUMPFB.txt`、`a-New-CONVDUMPFB.txt` |
| S25 | CONVDUMP(同上,沒有後備政策);CONV(傳統路由、沒有違規) | 新範本:CONVDUMP 同上一列的 SEC02 紅、SEC01 綠;CONV 結束碼 0、3 過。舊範本兩種都是 SEC01 紅在只用來產生連結的端點 | 第二輪實跑:`a-New-CONVDUMP.txt`、`a-New-CONV.txt`、`a-Old-CONVDUMP.txt`、`a-Old-CONV.txt` |
| S25 | DUP(兩個匿名端點都是 `GET /health`);DUPAUTH(識別字相同的兩個端點都掛授權) | 新範本:DUP 結束碼 1,`SEC02 匿名端點跟別的端點共用同一個識別字(白名單分不出誰,這種形狀範本不支援) 1 組: GET /health x2`;DUPAUTH 結束碼 0。舊範本 DUP 三支全綠 | 第二輪實跑:`a-New-DUP.txt`、`a-New-DUPAUTH.txt`、`a-Old-DUP.txt` |

## 回退

設計審第一輪後整節重寫(回滾席六條):舊版一邊說範圍 3 可以留、一邊把它住的那支檔整支刪掉;文件併進型錄、範本獨立成檔之後,各範圍之間誰指誰重列如下。設計審第三輪把這一節每一處「拿掉測試」逐條對過主線的 `scripts/test_lumos.py`(回滾席第 1 條;〈實測〉十二):條款綁的測試裡,主線本來就有的只有 S6 的 `t_csharp_rulepack_samples` 與 S20 的 `t_csharp_idioms_stop_recipe_allowed`,這兩支只把期望減回去或拿掉本計劃加的斷言,**整支不刪**;下面其餘寫「拿掉 Sn 的測試」的都是本計劃新增的,可以整支拿掉。

- **誰指誰**(決定撤的順序):
  - 範圍 2 的規則住在地基的規則包裡;範圍 7、8、9 改的是地基的程式與測試。
  - 範圍 4 的〈資安涵蓋〉節引範圍 2 的代號與規則 id、引範圍 3 的「範本 T1」。
  - 範圍 1 的配方有一句指到〈資安涵蓋〉節的〈沒檢查的〉小節。
  - 範圍 3 的範本檔、範圍 5 的手冊段不指別人。
- **對地基與第 2 層的相依**:地基要撤時,本計劃的範圍 2 先撤(連帶照下面改〈資安涵蓋〉節),範圍 7、8、9 跟著地基一起撤;第 2 層的 `.cs` 樣本排除要撤時,地基與本計劃的範圍 2 都要先撤(否則 `samples/` 底下的壞寫法會被當產品碼掃)。第 5 層的 SGC-4 跟本計劃互不相依。範圍 1、3、4、5 是文件,不依賴規則包的程式,可以留著——但範圍 4 要照下一條改字。
- **規則包(範圍 2,逐檔)**:刪 `configs/ast-grep/csharp/rules-unwired/` 的 11 支 `cs-auth-*.yml`、`samples/bad/` 與 `samples/good/` 底下 11 個 `cs-auth-*` 子目錄;`checks-catalog.md`〈告警型錄〉刪 11 列與節首段補丁補的那一句(「SGC-6 起是資安規則…這幾個代號保留、不拿去編別的規則。」整句;**不要動**同一段裡地基原有的「代號只准往後加、不重用」);`SKILL.md` 刪〈資安自寫規則〉小節、〈回合結束檢查〉那一句改回「有三條」、落地時另加的超大檔那一句一起刪(它不在補丁裡,照補丁反推會漏;S7 的測試拿掉後沒有東西守它。那一句講的是既有行為,想留也可以,留就不用動);地基測試的期望(範圍 2「地基測試的期望要跟著改」列的那幾處)減回去——那幾支是地基既有的測試,只減期望、不刪;拿掉本計劃新增的規則包測試(S1–S5、S7 綁的六支)。**S6 綁的 `t_csharp_rulepack_samples` 不在「拿掉」之列**:它是地基的分級釘,前一句已經把它的期望減回去了(設計審第三輪回滾席第 1 條:修訂版七這裡寫「S1–S7 的」,逐條照做會把它一起刪掉)。**範圍 9 的整句釘測試要一起改**(設計審第二輪回滾席第 1 條;範圍 9 留著時):`t_csharp_alert_catalog_intro_pinned`(S22)釘的五句裡,「這幾個代號保留、不拿去編別的規則」正是這裡要刪的那一句,保留代號的雙向比對也對著它——把這支測試減回只釘地基原有的四句,拿掉雙向比對那一段與保留代號常數(S5 的測試整支拿掉後沒有別人用這個常數)。不改的話句子一刪這支就紅;S22 要求失敗訊息指出該改的是那一句、還是測試裡的常數與整句清單(設計審第三輪回滾席第 6 條),這裡照訊息改測試那一邊。**連帶改〈資安涵蓋〉節**(範圍 4 留著時):「誰抓」欄指到自寫規則的每一列,把自寫規則那一部分拿掉;拿掉後沒有別人抓的,改寫成「沒人抓」並移一項到〈沒檢查的〉;S15 的測試跟著改(它要求每條 `cs-auth-` 規則有一列,規則沒了就只剩其餘斷言)。不動:三份設定檔、`rules-review/.gitkeep`、地基四條規則與樣本。退完跑一次共用自檢,要回到「4 條規則(接閘 1、覆核 0、停放 3)」(第 5 層已合入時是 5 條)。
- **〈資安涵蓋〉節(範圍 4)**:刪 `checks-catalog.md` 的〈資安涵蓋〉整節(含〈沒檢查的〉小節)、檔頭那一句改回四張表、〈告警型錄〉節首段指到〈資安涵蓋〉的那一句;拿掉 S15、S16 的測試與 S24 裡「型錄的範本 T<n> 對得到範本檔」那一半。**連帶改範圍 1 的配方**(留著時):「指到型錄〈資安涵蓋〉節的〈沒檢查的〉小節」那半句改成直接寫「這三個屬性設成 false 沒有任何檢查」。
- **範本(範圍 3)**:刪 `skills/csharp-idioms/test-templates.md`、拿掉 S24 的測試(S10–S14、S25 是人工跑的,沒有測試要拿);〈資安涵蓋〉節留著時,寫「範本 T1」的列改成沒有行為測試(端點沒掛授權那一列只剩停放級的 SGC-15,另移一項到〈沒檢查的〉)。
- **配方(範圍 1)與手冊段(範圍 5)**:刪 `SKILL.md` 的〈資安分析器配方〉小節、刪 `10-資安護欄.md`〈四〉節尾的那一段,以及〈五〉判斷表一列、〈六〉修法表兩列各加的那一句指路(設計審第二輪;共四處),拿掉 S8、S17 的測試。沒有別人指它們。
- **範圍 7**:`_alert_read` 改回主線原本的寫法(先看是不是檔,只分「不在」與「不是 UTF-8」);`_load_rule_dirs`、`alert_load_rules` 拿掉選填參數 `errors`(連同它底下接例外、看是不是一般檔的那幾行),`alert_pack_problems` 改回不傳;刪 `loaded_rule_ids`、`_alert_loaded_problems` 兩支函式與 `alert_sample_problems` 裡呼叫的那一行;拿掉 `message_problems` 那一行註解;拿掉檔頭的 `import stat`(只有新版 `_alert_read` 與 `_load_rule_dirs` 用它;留著的話 ruff 報 F401「imported but unused」,推送前的掛鉤會擋,〈實測〉十二實跑;設計審第三輪回滾席第 2 條);拿掉 S19、S23 的測試。回到讀不了時噴 traceback(結束碼仍是 1,不會變成通過)、自檢讀不到而掃描工具照載的規則檔不被發現。只想撤「跟掃描工具對」這一道時(例如掃描工具升版後一直報問不到、來不及改解析),只刪那兩支函式、呼叫的那一行與 S23 的測試,其餘留著(`import stat` 改法一、二還在用,不拿)。圖譜要跟著撤兩行(設計審第三輪回滾席第 4 條):`Systems/kotlin規則包` 裡 `[test:]` 綁 `t_csharp_rulepack_loaded_rules_match` 的那一行 PITFALL(測試刪了綁定就懸空,推送前的測試綁定存在檢查會擋)與講「為什麼問掃描工具」的那一行 WHY;範圍 6 加的另一行 PITFALL(讀不了噴 traceback,綁 S19 的測試)留著。
- **範圍 8**:`t_csharp_idioms_stop_recipe_allowed` 拿掉比 `--format` 與 `--json` 的那三條斷言。
- **範圍 9**:刪兩支新測試。保留代號常數跟著沒了;範圍 2 還留著時,S5 的測試裡用到常數的那一段要一起處理——把常數搬進 S5 的測試自己留著用(建議),或把那一段斷言拿掉。技能文件與型錄的字不用動。
- **圖譜**:用 `lumos remove` 撤掉本計劃加進 `Systems/csharp規則包` 的 `about_code` 項(11 支規則檔、`test-templates.md`)與加進 `Systems/安全證據閘` 的那支手冊檔,撤掉本計劃寫的摘要行,`responsibility` 與正文改回只講地基四條;`Systems/kotlin規則包`、`Systems/安全證據閘`、`Systems/linter精選目錄`、`Systems/回合結束寫法檢查` 各撤本計劃加的行(`Systems/安全證據閘` 那一句補的括號講的是既有事實,可以留)。另有三處是落地時才加、不在補丁裡的,也要收(設計審第三輪回滾席第 3 條):①[[Projects/CSharp後端平移總路線_計劃]] 第 4 層那一列的進度改回還沒落地(範圍 6 最後一項改的那一列),不然退版後它還寫著資安檢查已落地;②技能文件〈回合結束檢查〉的超大檔那一句(見上面「規則包」那一條);③本計劃自己的 REVISIT——整份撤掉時把〈不做〉底下的 REVISIT 行全部刪掉、計劃的 `status` 用 `lumos set` 改掉;只撤範圍 2 時刪掉講第一批與第二批規則的那幾條(2027-01-31 第二批補樣本、2027-03-05 重量、延後三條與 CA5359 那三條、2027-06-05 收尾)。不收的話 doctor 到期照樣會唸,而 2027-06-05 那一條會叫人「照〈回退〉逐條刪」已經不存在的規則。改到 `scripts/test_lumos.py`,要 `anchor approve`。
- **只撤一條規則**(在複本照舊版步驟撤 SGC-8 實跑過:共用自檢照樣通過,所以下面第 4 步以後沒有自檢會提醒,靠測試):
  1. 刪那支規則檔與它的兩個樣本子目錄。
  2. 刪〈告警型錄〉那一列;〈資安涵蓋〉節引到它的那一列照上面「連帶改」的寫法改。
  3. 刪技能文件〈資安自寫規則〉那個標註。
  4. 技能文件裡寫資安規則條數的每一處(現行補丁有 4 處「11 條」:〈回合結束檢查〉1 處、〈資安自寫規則〉3 處)減一——S7 的測試會對實際檔數,漏改會紅。
  5. 測試期望:`_CSPACK_LEVELS` 拿掉那一條;`t_csharp_rulepack_samples` 比的條數字樣;`t_csharp_rulepack_messages_cite_catalog` 的代號清單;那條規則有已知誤報樣本時 `t_csharp_rulepack_good_cross_rule` 的清單;本計劃 S2 的預期命中表、S4 的「多 11」、S5 的「恰好 11 條」與代號集合。那條規則專屬的斷言也要拿(設計審第三輪回滾席第 5 條):撤的是 SGC-17 時 S3 的測試整支拿掉(它寫死這一條的命中行為,規則沒了必紅);撤的是 SGC-10 時 S2 裡「`FrameworkRejectsAnyOrigin.cs` 不被它命中」那一條。**這張清單以第 8 步跑子集測試的紅為準**:列的是已知會紅的,沒列到而紅的照訊息改。
  6. 代號加進測試裡的保留代號常數,並寫進型錄節首段補的那一句的保留清單(S22 雙向對這兩邊)、不補位。
  7. 附錄 B 那一列的處置改成「已撤」;`Systems/csharp規則包` 的 `about_code` 用 `lumos remove` 拿掉那支檔。
  8. 跑共用自檢與 `python3.14 scripts/test_lumos.py -k csharp`。
- **消費專案**:照配方加的分析器設定各自還原;貼進去的範本測試刪掉即可。停放級規則沒有接任何閘,撤規則包不影響照範本宣告的專案。**找出違反文件、宣告了停放或覆核設定的專案**:在每個消費專案的根跑 `grep -nE 'sgconfig-(unwired|review)\.yml' .lumos/lint.json`(三種結束碼:有宣告的印出那一行、結束碼 0;宣告檔在但沒有這種宣告,結束碼 1;專案根本沒有 `.lumos/lint.json`,結束碼 2 並印「No such file or directory」——沒有宣告檔就是沒接回合結束檢查,當成沒宣告,不是出錯。前兩種〈實測〉十在臨時專案實跑過,第三種〈實測〉十二補跑;修訂版七只寫「沒有的結束碼 1」,拿結束碼分「有宣告」「沒宣告」的腳本會把沒有宣告檔的專案當成出錯,設計審第三輪回滾席第 8 條)。舊版寫的「跑 `lumos lint-check --smoke` 找出來」找不出來:地基的停放設定與三條停放規則都還在,宣告照樣跑得動,冒煙只驗命令跑不跑得動(實跑)。這種專案在規則包上線時多被擋 11 條裡命中的那幾條、退版後不再被擋,兩個方向都沒有提示,所以上線前與退版後各查一次。工具鏈沒有消費專案的名冊,要查哪些專案由人列。
- 沒有帳本格式或資料遷移。

## 已裁定(編排者依使用者授權代裁,待使用者複核)

裁定原文的複本在 `governance/review-reports/CSharp資安靜態檢查/evidence/編排者裁定_2026-12-08.md`。使用者的授權原話是「無人值守,你幫我做最佳判斷」;下面五張表每一列都是編排者依使用者授權代裁,待使用者複核。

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
| 地基代碼審第二輪放行的三條併進這份:`_alert_read` 接 OSError;`t_csharp_idioms_stop_recipe_allowed` 釘 `--format sarif`(先驗實際後果);技能文件負向斷言與型錄節首段沒有測試守 | 範圍 7、8、9;S19–S23;〈實測〉八、十 |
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
| 8 | `_load_rule_dirs` 讀不了規則檔噴 traceback:同一族,一併修(跟 `_alert_read` 同一條條款) | 範圍 7 改法二;S19;預期值表 S19 後三列;〈實測〉九。編寫員只修了 `--alert-pack` 這條路,Kotlin 整套自檢那條路沒動,要不要一起修見〈要人裁〉裡「第一輪送審前;已裁」那一小節的第 2 項(已裁:這一版不一起修) |
| 9 | 負向斷言照黑名單寫、不宣稱擋得住所有矛盾,接受 | 範圍 9;S21;〈實務隱患〉漏報段 |
| 10 | 關簽章驗證不補進 `cs-auth-config-flag-false`,照「沒檢查」寫 | 〈不做〉第 10 條;附錄 C;技能文件〈資安自寫規則〉小節 |
| 11 | Kotlin `ignores` 目錄名:只列給使用者 | 〈不做〉第 12 條;〈要人裁〉的〈列給使用者〉 |
| 12 | `security-checks.md` 與〈告警型錄〉並存,互相指路;要不要合併交設計審席判 | **已被第三張表第 1 項取代**(設計審第一輪後改成併進型錄) |
| 13 | `Systems/資安威脅類別表` 這版不替 C# 補列,寫進〈不做〉附回頭條件 | 〈不做〉第 14 條;REVISIT 2027-01-15(威脅類別表) |

**第三張:2026-12-08 設計審第一輪收齊後的處置(編排者派工時定的;原文在派工訊息,沒有另存成檔,這裡是轉述)**

| # | 裁定 | 這份落在哪 |
|---|---|---|
| 1 | 文件放法:不另開 `security-checks.md`;總表與〈沒檢查的〉併進 C# 型錄成新的一節;範本全文移到新檔 `test-templates.md`、編號比照 Kotlin 的 T<n>;評估共用自檢的範本節核對能不能直接用,不能就寫明為什麼並用測試守指路。架構對齊席判併、整合席判並存,兩席意見相反,編排者採架構對齊席 | 範圍 3、4;S15、S16、S24;〈回退〉;撤除清單;〈不做〉第 15 條;依據來源 |
| 2 | SGC-10 的「允許任何來源又帶憑證」那一支從規則拿掉,只留判斷函式恆回真的那一支;括號 lambda 等寫法能認就認 | 範圍 2「規則本體」;〈實測〉十;附錄 B、B2 |
| 3 | 分析器涵蓋範圍逐條回官方文件核對;沒實跑過的一律寫「可能,沒實跑」 | 範圍 4;附錄 B、C、F;S15、S16 |
| 4 | 「有規則檔卻沒讀到 id」併進範圍 7;BOM 的處置二選一並講理由;讀檔錯誤訊息講錯原因一併修 | 範圍 7 改法一、三;S19、S23 |
| 5 | 範圍 5 改成不簽「校準樣本有代表性」;文件段落不限 C#;修閘仍留給獨立計劃 | 範圍 5;S17 |
| 6 | 升級條件寫進會被回頭看的地方,並寫一張升級要同步改哪些地方的清單 | 附錄 G;REVISIT 2027-03-05;範圍 6 的 RULE 與 WHY |
| 7 | 〈回退〉改成做得到的版本;找誰宣告了停放級設定改成找得到的做法並實測;只撤一條規則的步驟補齊並實測 | 〈回退〉;〈實測〉十 |
| 8 | minor 凡是改文件、補已知限制、補測試期望、寫回頭條件這類不新增機制的,一律折;邊界席第 3 條預設只加一行說明 | 〈審計修正紀錄〉逐條 |

**第四張:2026-12-08 設計審第二輪收齊後的處置(編排者派工時定的;原文在派工訊息,沒有另存成檔,這裡是轉述)**

| # | 裁定 | 這份落在哪 |
|---|---|---|
| 1 | 規則檔繞過自檢第二次被打穿:換形狀、不逐種補;先查世界方向;優先的形狀是對三份設定檔各問掃描工具實際載入哪些規則、跟自檢讀到的比;沒裝或版本不支援時不能靜默通過;Kotlin 整套與選擇點包不動 | 範圍 7 改法三;S23;〈不做〉第 9、18 條;〈實測〉十一;依據來源 |
| 2 | 端點授權範本在傳統路由下失效:改範本(識別字加控制器與動作名;仍碰撞的要紅;不支援的形狀寫前提並報紅),實跑傳統路由新增匿名動作要紅 | 範圍 3;S25;附錄 D;〈實測〉十一 |
| 3 | 手冊新段跟舊修法表打架:寫明動手冊哪幾處、「先不登記」指什麼、跟威脅類別表替代欄怎麼銜接;讀碼確認每一步閘回什麼;S17 補斷言 | 範圍 5;S17;〈實測〉十一 |
| 4 | 〈回退〉範圍 2 補釘整句的那支測試與保留代號常數;S22 改雙向比對,附錄 G 那句保證改對 | 〈回退〉;S22;附錄 G |
| 5 | 型錄檔讀法加「不是一般檔就報」,具名管道、資料夾、壞連結、權限 000 都實跑 | 範圍 7 改法一;S19 |
| 6 | 正確性席第 2–6 條、邊界席第 2、3、6、7 條逐條重跑:訊息給錯修法的改訊息;漏與誤報補檔頭與型錄;SGC-8 換行、SGC-10 `.Build()` 能補就補;文字比對的限制寫成 SGC-11、SGC-15 共同的已知限制 | 範圍 2;附錄 B、B2;〈實測〉十一 |
| 7 | 資源席三條全折成文件與升級條件 | 範圍 1;附錄 G 第五道;〈實務隱患〉;REVISIT 2027-03-05 |
| 8 | 整合席第 3–8 條:獨立計劃不開新節點、REVISIT 指得到素材、何時開列進〈要人裁〉;附錄 G 補漏的那一句與總路線那一列;範圍 6 補範圍 8、9 的落點;撤除條件的機制編號對齊並替總表補;字面統一;落地步驟補簽章與上線前查消費專案,RULE 補 `[confirmed:]` | 〈不做〉第 19 條;REVISIT 2027-01-15;附錄 G;範圍 6;RETIRE-IF;附錄 C;範圍開頭 |
| 9 | 架構對齊席四條放行,寫理由 | 〈審計修正紀錄〉 |

**第五張:2026-12-08 設計審第三輪(最後一輪)收齊後的處置(編排者派工時定的;原文在派工訊息,沒有另存成檔,這裡是轉述)。這一輪之後不再派審查席,所以改動要小而準、不新增機制、不改已經審過的設計決定**

| # | 裁定 | 這份落在哪 |
|---|---|---|
| 1 | 〈回退〉範圍 2 改成「拿掉 S1–S5、S7 的新測試;S6 綁的既有測試只把期望減回去,不刪」;全節每一處「拿掉測試」逐條對主線核對是不是本計劃新增的 | 〈回退〉開頭與「規則包」那一條;〈實測〉十二;撤除清單 |
| 2 | 「問不到」那一行講錯原因(三席同一件):問不到時把掃描工具標準錯誤的頭一兩行帶進問題文字(消毒、截長),原因清單加「規則檔寫壞」;在複本原型實作並實跑三種寫壞;S23 補一例。這是既有機制的訊息補強,不算新機制 | 範圍 7 改法三;S23;預期值表;〈實測〉十二;依據來源 |
| 3 | 規則檔是具名管道會卡住:改法二比照改法一,逐檔讀之前先判是不是一般檔;原型實跑;S19 補一例 | 範圍 7 改法二;S19;預期值表;〈實測〉十二 |
| 4 | 已知漏與誤報補列:SGC-8 誤報三種與漏一種;SGC-12 誤報補內網主機名、訊息放寬;SGC-17 誤報補兩種;附錄 G 第五道的量測樣本加一支單句長鏈、已知限制補 SGC-15 的平方成長。逐條在複本實跑後補進規則檔頭、型錄列、附錄 B;規則本體不動 | 範圍 2;附錄 B、B2、G;〈實務隱患〉;〈實測〉十二 |
| 5 | 文件對不上的五處:兩個倍數統一成既有技能文件那一條(三倍以上),落地時只留一種;S16 釘的字與附錄 C 統一並加照抄提醒;範圍 6 加一項處理 `Systems/安全證據閘` 那一句「寫進每份證據的 limitations」;「三張表」改成兩張表三列;grep 結束碼的說法改對 | 範圍 1;S16、附錄 C;範圍 6;範圍 5、RETIRE-IF、REVISIT;範圍開頭與〈回退〉「消費專案」 |
| 6 | 回退清單補漏:`import stat`;總路線進度列、超大檔那一句、本計劃自己的 REVISIT;局部撤「跟掃描工具對」時連帶的兩行圖譜行;只撤一條規則時 S3 與 S2 裡規則專屬的斷言,並寫明清單以跑子集測試的紅為準;S22 的失敗訊息要指出該改常數還是那一句,附錄 G 同步清單補這兩支測試 | 〈回退〉;S21、S22;附錄 G |
| 7 | 架構對齊席四條放行、寫理由;其中「新探法跟既有分級檢查有重疊」那一條在計劃補一句兩者的差別 | 〈審計修正紀錄〉;範圍 7 改法三「方向」那一項 |

## 要人裁

修訂版三的 15 項與修訂版四新列的 11 項,除了下面留著的,都已由上面前三張表決定(原範圍 6 的幾項隨它移到獨立計劃素材)。

### 交設計審席判

1. (已判,2026-12-08 設計審第一輪)**`security-checks.md` 跟〈告警型錄〉要不要併成一支檔。** 架構對齊席判併(理由:Kotlin 沒有獨立的資安總表、主型錄本來就混放不是規則包的項目、少一份要同步的代號);整合席判並存(理由之一:併進去也省不掉對代號的測試)。編排者採併,落在範圍 4;整合席說對的那一點照實留著——S15 的測試併了以後還是要寫。

### 交編排者(設計審第一輪折入時作者自己定的,列出來請編排者看一眼)

1. **「抓」的規矩取比較嚴的一邊**:總表「誰抓」欄只有實跑過才寫「抓」,有官方原文但沒實跑的也寫「可能,沒實跑」(原文條件抄在實測狀態欄)。照這條,ASP0001 那一列也是「可能,沒實跑」——而 SGC-16 不入包的理由正是「ASP0001 已涵蓋」(2026-12-07 裁定,依據是官方說明原文與範例)。作者沒有動那條裁定,只是提醒:它的依據是讀原文、不是實跑;REVISIT 2027-03-05 那次在小專案實跑 ASP0001 時一併確認。
2. **BOM 選「報問題」不選「讀檔時去掉」**(範圍 7 改法三)。
3. **保留代號集合改成測試裡明列的常數、不含 SGC-4;整句釘不再釘「SGC-4 保留…」**(範圍 9)。
4. **S7 多對技能文件裡的條數、補超大檔那一句;範圍 8 多釘兩條**(都只是多幾條斷言與一句文件)。
5. **2027-06-05 的刪除動作寫成 REVISIT**:撤除條件原本只有一句「到 2027-06-05 重量後 11 條裡仍沒有任何一條達升級線 → 只留清單型那一條,其餘刪除」,沒有東西到期會唸;這次照原句寫成那一天要做的事,條件沒改。
### 交編排者(設計審第二輪折入時作者自己定的,列出來請編排者看一眼)

1. **空檔與只有註解的規則檔不再報**(範圍 7 改法三):第一輪那版會報;現在跟掃描工具對,兩邊都沒有規則就算一致。
2. **問不到清單時算問題、結束碼 1**(不是另開一種結束碼);問的方式是讓掃描工具去掃設定檔自己、解析標準錯誤的文字。這段文字的格式官方沒有承諾不變。
3. **範本**:碰撞檢查併在 SEC02 裡、不另開 SEC04(標籤仍是四個);只用來產生連結的端點不算;白名單的字串格式變了(控制器動作多方括號那一段)。
4. **SGC-8 的規則本體也改了**(編排者說能補就補):代價是工作九對它的量測只能當下限。
5. **SGC-15 的訊息不再稱「最小 API 端點」**,改成「這個 Map 類呼叫」;三條新訊息 103、109、109 字,離上限 120 字不遠,之後再加字要先縮。
6. **範圍 5 寫成三條路**,其中「已經有靜態分析工具時,閘回缺證據是照實的結果、要放行走例外」是作者的判斷:這等於承認這類專案在獨立計劃落地前過不了這一格。
7. **附錄 G 第五道的門檻定 2 秒**(單條規則、三萬行以上的檔):席位只說「數秒」,2 秒是作者照回合結束鉤子約 19 秒的預算、十幾條規則共用估的,沒有量測依據,複核時可以改。
8. **S7 多兩條斷言**(「接閘級目前只有」那一句、不另開條款);**S23 的測試改名**成 `t_csharp_rulepack_loaded_rules_match`。
9. **新增一條條款 S25**(範本在傳統路由與同識別字下的行為),驗收方式是人工跑小專案。

### 交編排者(設計審第三輪折入時作者自己定的,列出來請編排者看一眼)

1. **`Systems/安全證據閘` 那一句只補字、不改寫也不刪**(範圍 6;裁定第 5 項寫的是「改掉」):查主線程式,那一句的 `limitations` 是判定輸出裡每份證據的一格、工具自己填,不是叫人往登記檔寫——席位說的「照那句去做會得到 invalid」重現不到;但句子確實容易被那樣讀,所以補一個括號講清楚。編排者若仍要整句改寫,請指示。
2. **`loaded_rule_ids` 的回傳形狀改成「(清單, 原因)」**,原因分四種寫;頭兩行的取法(跳過 `sg: ` 開頭的行、去色碼、每行 240 字、用「 / 」接)是作者定的。取頭兩行的那幾行寫在這支函式裡,沒有另開函式(機制數與函式數都不變)。
3. **規則檔「是不是一般檔」只在有傳 `errors` 時才看**:Kotlin 整套那條路遇到具名管道照舊會卡(主線現況),這份不動它。名字以 `.yml` 結尾的資料夾因此從「讀不到規則檔(IsADirectoryError…)」變成同一句「不是一般檔」。
4. **SGC-12 的新訊息是「…寫成明文 http 網址,傳輸內容會被竊聽;改用 https」**(67 字);規則本體沒動,量測不受影響。
5. **SGC-15 的掃描秒數限制除了附錄 G 與〈實務隱患〉,也寫進規則檔頭與型錄那一列**(裁定只點名附錄 G 的已知限制);**第五道的單句長鏈定「一萬層、2 秒內」**,一萬層是作者照實測挑的(一萬層 4.90 秒、看得出成長),沒有別的依據,複核時可以改。
6. **範圍 1 的倍數**:落地時新小節不另寫數字、指到既有〈時間預算〉那一條(裁定寫「統一成三倍以上、只留一種」,指過去是作者挑的做法)。
7. **撤除清單的「三支新測試」改成四支**(範圍 7、8、9 的新測試其實是 S19、S21、S22、S23 四支;核對〈回退〉時順手掃到的同一類計數錯,席位沒列)。
8. **S21 也加一句失敗訊息的要求**(裁定只點名 S22):回滾席第 6 條同時講了這兩支。

### 交編排者(2026-12-08 第一輪送審前;已裁,留作紀錄)

1. **11 條規則要不要附「逐項拿掉規則條件」的改壞證據。** `Systems/kotlin規則包` 有一行 WHY:自寫規則的逐例測試要附改壞列舉證據(逐項拿掉每個比對樣式、正規式選項、結構條件,每項都要有例子變紅),不選「只靠審查席點名補例」。這份的 11 條只有樣本層的證據(壞例命中、好例不命中、壞例改好就不命中)。三條路:甲、這一版就補(每條規則的每個條件各有一支會變紅的例子,多一條條款,工作量大約是現有樣本的兩三倍);乙、停放級先不做,寫成升級條件(升級前補齊);丙、明寫 C# 包不比照。編寫員傾向乙(停放級不擋人、而且重量時規則形狀還會動),但這等於替 C# 包定規矩,沒有自己寫進範圍。
2. **裁定第 8 項的範圍:Kotlin 整套自檢的規則檔讀不了,要不要一起修。** `_load_rule_dirs` 是 Kotlin 整套自檢(`load_rules`)與 `--alert-pack` 共用的。這份只讓 `--alert-pack` 那條路回一行問題(預設關的選填參數),Kotlin 整套那條路照舊是 traceback;`--choice-pack` 讀選擇點規則檔的 `choice_rule_ids` 也一樣沒接。一起修的話會改到 Kotlin 整套自檢的輸出,要多跑 Kotlin 規則包那一批測試。
3. **升級線跟 Kotlin 資安先例不同。** 2026-12-07 裁定用 C# 包的 RULE(判到 10 處、誤報一成以下);`Systems/kotlin規則包` 記的 Android 資安自寫規則三批是「至少 20 處」。這份照裁定寫 10 處,在〈舊否決比對〉標了門檻不同。只是提醒複核時一起看,不是要求改。

**上面各項的裁定(2026-12-08,編排者依使用者「無人值守,你幫我做最佳判斷」授權代裁,待使用者複核):**

- 第 1 項採乙:停放級這一版不附逐項拿掉規則條件的改壞證據;任何一條要從停放級升級之前,先替那一條補齊(每個比對樣式、正規式選項、結構條件各有一支會變紅的例子),跟「判到 10 處、誤報一成以下」並列為升級條件。理由:停放級不擋人,重量時規則形狀還會動,現在補的例子到時多半要重寫。
- 第 2 項:這一版只修告警包那條路;Kotlin 整套自檢與選擇點包讀不了規則檔照舊,不在這份範圍(會改到 Kotlin 自檢輸出,另案)。
- 第 3 項:照 2026-12-07 裁定用 10 處,不改;跟 Kotlin 資安先例的 20 處不同這件事留給使用者複核。
- 第 4、5 項(編寫員自己加的三處小設計、證據存成補丁檔):接受。

### 待使用者複核

〈已裁定〉五張表的每一列(都是編排者依使用者授權代裁);其中第三張第 1 項翻了第二張第 12 項。設計審第三輪架構對齊席放行的四條裡,第 1、3、4 條跟第二輪放行的是同一件事、理由相同。設計審第二輪架構對齊席放行的四條(〈審計修正紀錄〉)裡,第 4 條(升級線與改壞證據的時點跟 Kotlin 資安先例不同)本來就在這裡等複核。

### 列給使用者

1. **Kotlin 規則包 `ignores` 用目錄名樣式(例 `**/src/test*/**`)。** 地基代碼審時架構席提醒:專案的祖先目錄剛好同名時規則可能靜默失效。裁定是列給使用者、不在第 4 層範圍;這裡只是轉述,沒有查證實際影響。
2. **兩份獨立計劃什麼時候開圖譜節點**(設計審第二輪整合席第 3 條)。「新增告警閘比兩版規則生效集」與「資安證據閘核對規則有沒有生效」現在只有素材檔(證據目錄 `l4sec/` 底下兩支),沒有節點;本計劃自己說前者是機制 1 最大的缺口。編排者裁這一輪不開,REVISIT 2027-01-15 到期還沒開就開。要不要提前開、誰來開,請使用者定。

## 附錄

### A. 第一批規則檔在哪

11 支規則檔、樣本、型錄與技能文件的改動都在現行規則包補丁裡(`governance/review-reports/CSharp資安靜態檢查/evidence/r3fold/第一批規則包_r3折入後_對主線3dd7780b0.patch`;新檔在補丁裡是整支全文;第一、二、三輪送審時的舊補丁是 `governance/review-reports/CSharp資安靜態檢查/evidence/l4sec/第一批規則包_對主線3dd7780b0.patch`、`governance/review-reports/CSharp資安靜態檢查/evidence/r1fold/第一批規則包_r1折入後_對主線3dd7780b0.patch` 與 `governance/review-reports/CSharp資安靜態檢查/evidence/r2fold/第一批規則包_r2折入後_對主線3dd7780b0.patch`,留著對照)。SGC-8、SGC-10 以外 9 條的規則本體跟原型 `governance/review-reports/CSharp資安靜態檢查/evidence/w9/auth.yml.txt` 解析後相同;SGC-8、SGC-10 的新規則本體見補丁。順序規則(SGC-17)用的是工作九修過最上層語句誤報的那一版:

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

「工作九」欄是 2026-12-05 原型(拆檔、改 id 之前)掃自造壞例的命中;「2026-12-08」欄是複本實跑、壞例被自己那條命中的處數(樣本重寫過,所以數字不同;SGC-8、SGC-10 是設計審改規則、補壞例之後的數字(第二輪折入後),其餘 9 條折入前後相同)。依據怎麼查的:2026-12-07 用程式抓各規則頁標題核對代號與網址存在,Sonar 規則讀 sonar-dotnet 公開庫的規則資料檔;2026-12-08 另開了 ASP0001、CA5359、CA3007、`ReadJwtToken`、`SignatureValidator`、最小主機自動加中介軟體六頁讀原文。設計審第一輪後(2026-12-08)再開 CORS 文件與七個分析器規則頁重讀(附錄 F),SGC-7、8、10、13、19 的依據欄照讀到的原文改過。網頁內容只當資料。

| 代號 | 規則 id | 處置 | 工作九 | 2026-12-08 | 依據 | 評語 |
|---|---|---|---|---|---|---|
| SGC-6 | `cs-auth-read-token-no-validation` | 第一批 | 1 | 2 | API 頁「The token is NOT validated and no security decisions should be made about the contents」 https://learn.microsoft.com/en-us/dotnet/api/system.identitymodel.tokens.jwt.jwtsecuritytokenhandler.readjwttoken ;OWASP JSON Web Token Cheat Sheet https://cheatsheetseries.owasp.org/cheatsheets/JSON_Web_Token_Cheat_Sheet.html ;Sonar S5659 | 有(原句讀過);S5659 涵不涵蓋這個形狀沒查 |
| SGC-7 | `cs-auth-config-flag-false` | 第一批 | 1 | 3 | `RequireHttpsMetadata` API 頁「This should be disabled only in development environments」 https://learn.microsoft.com/en-us/dotnet/api/microsoft.aspnetcore.authentication.jwtbearer.jwtbeareroptions.requirehttpsmetadata ;`UsePkce` 預設 true https://learn.microsoft.com/en-us/dotnet/api/microsoft.aspnetcore.authentication.openidconnect.openidconnectoptions.usepkce ;`HttpOnly`:OWASP HttpOnly https://community.owasp.org/HttpOnly ;Sonar S3330(只核過代號與標題) | 有(前兩頁 12-07 讀過原句)。修訂版五把 CA5396 列為 `HttpOnly` 的依據,錯了:CA5396 只管舊 ASP.NET 的 `System.Web.HttpCookie`(附錄 F),已拿掉 |
| SGC-8 | `cs-auth-cert-validation-disabled` | 第一批(規則本體設計審第二輪多認換行) | 1 | 4 | CA5359「Do not disable certificate validation」 https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5359 ;Sonar S4830 | 有;CA5359 的說明只寫 `ServicePointManager` 的全域回呼、預設不啟用,它對 `HttpClientHandler` 報不報沒實跑(修訂版三寫「重疊」,改口;2026-12-08 裁定接受這個寫法)。**跟 Sonar S4830 重疊**:工作二十七實跑,SonarAnalyzer.CSharp 10.38 對物件初始化式裡一律回 true 的 `ServerCertificateCustomValidationCallback` 會報(`w27/out/` 的 b02、b10 都是這條既有告警)。裝了 Sonar 的專案這條規則是多的;沒裝的專案才用得到,所以仍入包、停放,並在型錄那一列寫明。設計審第三輪補列:誤報三種(測試專案裡給自簽憑證用的一律回 true、`nameof(…)`、拿 `DangerousAcceptAny…` 做 `!=` 比較)、漏一種(`+=` 累加回呼) |
| SGC-9 | `cs-auth-assertion-always-true` | **延後** | 1 | 沒做 | 只有泛條目 OWASP Top 10:2021 A01 https://owasp.org/Top10/2021/A01_2021-Broken_Access_Control/ | 依據待補 |
| SGC-10 | `cs-auth-cors-any-origin-with-credentials` | 第一批(規則本體設計審第一、二輪改過) | 1(改之前的形狀) | 8 | 微軟 CORS 文件「The CORS service returns an invalid CORS response when an app is configured with both methods. Bypassing the built-in checks by using `SetIsOriginAllowed(_ => true)` together with `AllowCredentials` is also an insecure configuration.」 https://learn.microsoft.com/en-us/aspnet/core/security/cors (2026-12-08 開頁);Sonar S5122(只核過代號與標題) | 有(原句讀過,並實跑:〈實測〉十)。只抓判斷一律回 true 的 `SetIsOriginAllowed` 配 `AllowCredentials()`;`AllowAnyOrigin()` 配 `AllowCredentials()` 框架啟動就丟例外,不抓 |
| SGC-11 | `cs-auth-addauthorization-without-fallbackpolicy` | 第一批(清單型,info) | 1 | 2 | 沒有授權中繼資料的端點不套預設政策,除非設後備政策 https://learn.microsoft.com/en-us/aspnet/core/security/authorization/simple | 有文件依據;沒有對應分析器規則;`AddAuthorizationBuilder().SetFallbackPolicy(…)` 會誤報 |
| SGC-12 | `cs-auth-http-endpoint-literal` | 第一批 | 1 | 3 | Sonar S5332「Clear-text protocols should not be used」;`RequireHttpsMetadata` API 頁(同 SGC-7) | 有;名字以 `Endpoint` 結尾的屬性都中,內網主機名的 http 端點(物件儲存、遙測)會誤報(設計審第三輪實跑),訊息因此從「權杖與金鑰資訊」放寬成「傳輸內容」 |
| SGC-13 | `cs-auth-tvp-literal-signing-key` | 第一批 | 1 | 1 | Sonar S6781、S6418(只核過代號與標題);微軟「Safe storage of app secrets」 https://learn.microsoft.com/en-us/aspnet/core/security/app-secrets | 有;CA5390 不算依據——它的官方說明只列 `AesCcm`、`AesGcm` 與 `SymmetricAlgorithm` 的金鑰,沒有 `SymmetricSecurityKey`(附錄 F);設定鍵名與環境變數名會誤報,升級前先收窄(2026-12-08 裁定) |
| SGC-14 | `cs-auth-signature-validator-returns-token` | 第一批 | 1 | 2 | API 頁「If set, this delegate will be called to validate the signature of the token, instead of default processing」 https://learn.microsoft.com/en-us/dotnet/api/microsoft.identitymodel.tokens.tokenvalidationparameters.signaturevalidator | 有文件依據(原句讀過);沒有對應分析器規則 |
| SGC-15 | `cs-auth-minimal-endpoint-without-authorization` | 第一批 | 2 | 3 | 最小 API 的驗證與授權 https://learn.microsoft.com/en-us/aspnet/core/fundamentals/minimal-apis/security ;https://learn.microsoft.com/en-us/aspnet/core/security/authorization/simple | 有;群組或後備政策掛授權時天生誤報,真正擋的是範圍 3 的 SEC01;單一語句的長呼叫鏈上掃描秒數隨鏈長平方成長(設計審第三輪實測) |
| SGC-16 | `cs-auth-useauthorization-before-userouting` | **不入包** | 1 | 沒做 | 微軟內建分析器 ASP0001 https://learn.microsoft.com/en-us/aspnet/core/diagnostics/asp0001 | 分析器已涵蓋(12-08 讀過原文) |
| SGC-17 | `cs-auth-useauthorization-without-prior-useauthentication` | 第一批 | 2 | 2 | 最小主機自動加中介軟體 https://learn.microsoft.com/en-us/aspnet/core/fundamentals/minimal-apis/webapplication ;中介軟體順序 https://learn.microsoft.com/aspnet/core/fundamentals/middleware | 有文件依據;沒有對應分析器規則;最小主機下天生誤報;認證註冊包在專案自己的擴充方法裡時也誤報(設計審第三輪實跑) |
| SGC-18 | `cs-auth-open-redirect-nonliteral` | 第一批 | 1 | 3 | CA3007 https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca3007 ;微軟「Prevent open redirect attacks」 https://learn.microsoft.com/en-us/aspnet/core/security/preventing-open-redirects | 有;CA3007 靠資料流、預設不啟用;先檢查再轉址會誤報 |
| SGC-19 | `cs-auth-cookie-insecure` | 第二批 | 0(沒樣本) | 沒做 | CA5382、CA5383 https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5382 ;Sonar S2092、S3330(只核過代號與標題) | 有;分析器只看 `Secure`(附錄 F),`SameSite` 與 `HttpOnly` 沒有分析器管;第二批入包時照這個寫 |
| SGC-20 | `cs-auth-useauthorization-after-endpoints` | **延後** | 0(沒樣本) | 沒做 | ASP0001(同 SGC-16) | 可能跟內建分析器重疊,沒實跑 |
| SGC-21 | `cs-auth-allow-anonymous` | 第二批(清單型) | 0(沒樣本) | 沒做 | https://learn.microsoft.com/en-us/aspnet/core/security/authorization/simple | 有文件依據;清單型 |
| SGC-22 | `cs-auth-controller-class-without-authorize` | 第二批(清單型) | 0(沒樣本) | 沒做 | 同上那一頁 | 有文件依據;清單型 |
| SGC-23 | `cs-auth-hardcoded-secret-assignment` | 第二批 | 0(沒樣本) | 沒做 | Sonar S2068、S6418;https://learn.microsoft.com/en-us/aspnet/core/security/app-secrets | 有 |
| SGC-24 | `cs-auth-oauth-endpoint-without-state-or-pkce` | **延後** | 0(沒樣本) | 沒做 | RFC 6749 https://datatracker.ietf.org/doc/html/rfc6749 ;RFC 9700 https://datatracker.ietf.org/doc/html/rfc9700 | 依據待補:出處講協定,規則形狀對不上 |
| SGC-25 | `cs-auth-secret-named-literal-declaration` | 第二批 | 0(沒樣本) | 沒做 | Sonar S6418、S2068 | 有 |

合計:第一批 11、第二批 5、延後 3、不入包 1。

### B2. 第一批 11 條的訊息(共用自檢實跑通過的原文)

字數是共用自檢讀到的整句(Python `len`,含代號),第三輪折入後 2026-12-08 重印在 `governance/review-reports/CSharp資安靜態檢查/evidence/r3fold/hits-r3fold.txt` 的尾段(最短 41、最長 109);SGC-10 的訊息第一輪改過,SGC-7、15、18 第二輪改過,SGC-12 第三輪改過(70 字變 67 字),其餘 6 條跟第一輪送審時相同。

| 規則 id | message | 字數 |
|---|---|---|
| `cs-auth-read-token-no-validation` | [SGC-6]ReadJwtToken、ReadToken 只解析、不驗簽章與有效期,讀到的內容不能信;改用 ValidateToken 驗過再取宣告 | 75 |
| `cs-auth-config-flag-false` | [SGC-7]把 RequireHttpsMetadata、UsePkce 或 HttpOnly 設成 false 等於關掉一道保護;改成 true,只有開發環境、或 Cookie 本來就要給前端腳本讀才關 | 103 |
| `cs-auth-cert-validation-disabled` | [SGC-8]伺服器憑證驗證被關掉(回呼一律回 true 或用 DangerousAcceptAny…),中間人攔得到流量;改成只信指定憑證或預設驗證 | 75 |
| `cs-auth-cors-any-origin-with-credentials` | [SGC-10]SetIsOriginAllowed 的判斷一律回 true 又帶憑證,等於任何網站都能帶著使用者的登入狀態呼叫;改用 WithOrigins 列出可信來源 | 86 |
| `cs-auth-addauthorization-without-fallbackpolicy` | [SGC-11]清單:這裡註冊授權但沒設後備政策,沒掛授權的端點預設公開;改成設 FallbackPolicy,或確認每個端點都明講 | 66 |
| `cs-auth-http-endpoint-literal` | [SGC-12]Authority、MetadataAddress 或端點寫成明文 http 網址,傳輸內容會被竊聽;改用 https | 67 |
| `cs-auth-tvp-literal-signing-key` | [SGC-13]簽章金鑰用字面字串建立,等於寫死在原始碼;改成從設定或秘密儲存讀取 | 41 |
| `cs-auth-signature-validator-returns-token` | [SGC-14]SignatureValidator 直接回新建的權杖,等於跳過簽章驗證;改成拿掉這個委派,讓函式庫用金鑰驗簽 | 63 |
| `cs-auth-minimal-endpoint-without-authorization` | [SGC-15]這個 Map 類呼叫看不到授權宣告(掛在群組或後備政策的看不出來,中介軟體分支與物件對映的 Map 也會中);是端點就改成明寫 RequireAuthorization 或 AllowAnonymous | 109 |
| `cs-auth-useauthorization-without-prior-useauthentication` | [SGC-17]UseAuthorization 前面沒看到 UseAuthentication(最小主機會自動補,可能誤報);改成先呼叫 UseAuthentication | 87 |
| `cs-auth-open-redirect-nonliteral` | [SGC-18]Redirect 的目的地不是字面字串,可能被帶去外站;控制器裡改用 LocalRedirect 或先用 Url.IsLocalUrl 檢查,Response.Redirect 先比對站內路徑或允許清單 | 109 |

### C. 〈沒檢查的〉初稿

(落地時寫進 `checks-catalog.md`〈資安涵蓋〉節的〈沒檢查的〉小節。)

原草稿七項(讀碼與讀文件推的,不是實測窮舉):

- 權杖存放位置與存活時間是否合理。
- 重新整理權杖輪替。
- 授權政策內容是否正確(只查有沒有掛,不查掛得對不對)。
- 資源層級授權(甲能不能看乙的訂單)。
- 設定檔(appsettings、環境變數)裡的開關。
- 經反射或慣例註冊的端點以外的進入點(背景工作、訊息消費者、gRPC 沒測)。
- 套件已知弱點。

工作二十七之後加:

- **關簽章驗證**:`RequireSignedTokens = false`、`ValidateIssuerSigningKey = false`。分析器不報(實跑),自寫規則沒涵蓋(讀規則檔)。粗體那五個字照抄,S16 逐字比。
- **`RequireHttpsMetadata = false`**:分析器不報(實跑);只有停放級的 `cs-auth-config-flag-false`,不擋。
- **用 `#pragma` 關掉的告警**:只提醒不擋(實跑 b06)。
- **同一批改動關規則或拿掉分析器**:閘不擋、不提醒(實跑 b07、b08)。
- **資安證據閘分不出規則有沒有載入**,也不看分析器套件版本(實跑情境 8)。這一句的粗體字要照抄:S16 釘的就是這幾個字(設計審第二輪整合席第 7 條)。
- **匿名端點實際上回不回 200**:範本只看中繼資料,沒發請求。
- **Razor Pages、gRPC、SignalR 端點**:沒測。
- **行為測試範本沒貼進專案、或貼了沒有人跑**:工具不檢查範本在不在、有沒有接進專案的測試流程(設計審第一輪,整合席)。這一句的粗體字要照抄(含頓號與「貼了」):S16 逐字比的就是這一串(設計審第三輪整合席第 2 條;修訂版七的 S16 少了頓號與「貼了」,照附錄落地再照條款寫測試會自己紅)。
- **停放級自寫規則認不到的寫法**:每條規則的「已知漏」列在〈告警型錄〉那一列;停放級規則零命中不代表沒有這種錯法(設計審第一輪,邊界席)。
- **ASP.NET Core 的 Cookie 關 `HttpOnly`**:分析器 CA5396 只管舊 ASP.NET 的 `System.Web.HttpCookie`,這裡不管(讀官方原文);只有停放級的 `cs-auth-config-flag-false`,不擋。

這一版加(第二批與延後的 8 條規則原本想抓、現在沒有檢查的):

- Cookie 關 `Secure`:分析器 CA5382、CA5383 可能會報,沒實跑(官方原文寫的判斷條件是 `CookieOptions.Secure` 是 false 或可能是 false 而傳進回應 Cookie 的 `Append`;預設不啟用);自寫規則還沒入包。
- Cookie 的 `SameSite` 設成 None:沒有檢查(CA5382、CA5383 的官方原文只講 `Secure`;自寫規則還沒入包)。
- `UseAuthorization` 排在端點對應之後(ASP0001 報不報沒實跑)。
- 寫死的密碼、金鑰、`ClientSecret`:Sonar S2068、S6418 可能會報,沒實跑(只核過代號與標題);自寫規則還沒入包。
- 授權政策的條件一律回 true、OAuth 端點沒帶 state 或 PKCE(延後,沒有檢查)。
- 匿名標註與沒掛授權的控制器的清單(清單型規則還沒入包;專案貼了範本 T1 並有人跑時,SEC01、SEC02 會擋)。

### D. 行為測試範本

落地時寫進 `skills/csharp-idioms/test-templates.md`(新增) 的 `## T1 端點授權` 一節(範圍 3)。**程式碼全文用 `governance/review-reports/CSharp資安靜態檢查/evidence/r2fold/T1範本全文_r2.cs.txt`**(副檔名加了 `.txt`;類別 `EndpointAuthConventionTests`,方法 `SEC01_每個端點都有授權中繼資料或明講匿名`、`SEC02_匿名端點都在白名單裡`、`SEC03_白名單沒有過期項目`,SEC00 在共用的 `Endpoints()` 裡)(2026-12-09 補注:技能檔現在的 T1 程式碼比這一份多一行 `using Xunit;`,逐字比對的測試改比 `governance/review-reports/CSharp資安靜態檢查/evidence/realrun/T1範本全文_補using.cs.txt`;這一份原樣留著。原因與範圍見 [[Projects/CSharp分析器配方_計劃]] 範圍 3)。它是工作二十七報告 (a) 節那一份(`governance/review-reports/CSharp資安靜態檢查/evidence/w27/EndpointAuthConventionTests.cs.txt`)改三處(設計審第二輪):`Endpoints()` 濾掉不參與請求比對的端點;`Keys()` 對控制器動作多接「 [控制器.動作]」;SEC02 先查「含匿名端點的識別字被兩個以上端點共用」。範例白名單跟著變成 `GET /health` 與 `GET /api/public/version [Public.Version]`。這份全文是從小專案的測試原始碼(`governance/review-reports/CSharp資安靜態檢查/evidence/r2fold/authtpl/tests_Api.Tests_EndpointAuthConventionTests.New.cs.txt`)拿掉跑變體用的條件編譯得到的——沒定義任何符號時編出來的就是它,也就是 clean 那一次實跑的版本。小專案(方案檔、專案檔、被測程式、跑變體的小程式、21 次實跑的輸出)在 `governance/review-reports/CSharp資安靜態檢查/evidence/r2fold/authtpl/`;第一輪複製的九種變體版本在 `governance/review-reports/CSharp資安靜態檢查/evidence/r1fold/authtpl/`。

### E. 沒做、沒查到

- 本計劃的新測試一支都還沒寫。地基測試在加了 11 條、還沒改期望時:折入時在複本跑過 `-k csharp`,5 支測試 7 條斷言紅,就是範圍 2 列的那幾處(〈實測〉十);期望改完之後綠不綠沒跑(這一階段不改測試)。`-k csharp` 以外的測試在加了規則包之後紅不紅沒看。
- 範圍 1、3、4、5 的文件都還沒寫;規則包補丁裡只有範圍 2 需要的型錄列與技能文件小節。〈資安涵蓋〉節只有四列試併用的草稿;範本檔只有試併時放的佔位檔(沒進證據目錄)。
- 回合結束的格式實驗走的是 `lumos lint-new --worktree`,不是收工鉤子;用的是工作樹那一版工具的複本、絕對路徑的設定檔。
- 〈實測〉一、三、四、五的 dotnet 實跑這次都沒重跑(端點授權範本第二輪重跑過,SEC03 單獨翻紅、後備政策加匿名違規也跑到了);`TreatWarningsAsErrors`、多專案方案、多目標框架、離線還原仍沒測。SecurityCodeScan 改成不建議,不再排測。範本沒試區域、同名多載的動作、Razor Pages、gRPC、SignalR。
- CA5359 對 `HttpClientHandler` 回呼報不報、ASP0001 報不報(排在前面與排在端點對應之後兩種)、CA5382 與 CA5383 對 `Secure = false` 報不報、CA3007 對轉址報不報:都沒實跑,只讀了官方原文(附錄 F)。Sonar 各規則除了 S4830 以外都只核過代號與標題。
- 第一批 11 條拆檔、改 id 之後沒有重量樣本外語料(工作九的量測是原型時做的;9 條規則本體沒變)。SGC-10 的規則本體改過兩次,工作九對它的量測不再算數;SGC-8 多認了換行,先前的量測只能當下限。兩條都還沒重量。
- 〈八〉的逐項改壞 14 種、回合結束格式實驗、負向斷言原型在地基合進主線後沒有重跑(腳本沒進證據目錄);主線複本上重跑的只有共用自檢、三級設定掃樣本、讀檔失敗的現況(〈實測〉九)。
- 9 條規則沒有「逐項拿掉規則條件」的改壞證據(寫成升級條件,附錄 G);SGC-10、SGC-8 第二輪做了(八項、四項,每項都有樣本行對著)。SGC-10 的兩個結構條件拿掉後共用自檢照樣通過,要靠 S2 比處數與行號才看得出來,而 S2 的測試還沒寫。
- 範圍 7 只有複本上的原型;正式實作與測試沒做。規則檔副檔名是 `.yaml`、放子資料夾、分隔線帶註解、符號連結這幾種第二輪都實跑了(〈實測〉十一:前三種掃描工具照載、主線自檢看不到;符號連結掃描工具不載)。沒試的:ast-grep 0.51.2 以外的版本認不認得 `--inspect entity`、輸出長什麼樣(「不認得」是用包裝腳本模擬的);掃描逾時那一支(讀碼,沒有造出逾時)。
- 回合結束範本寫成 `--format sarif --json` 或兩個 `--format` 時,只直接跑了 ast-grep(結束碼 2),沒有再經過 `lint-new --worktree` 確認判成「沒檢查到」。
- YAML 規格對 BOM 的說法沒開規格原文(引的是別的工具的議題討論);ast-grep 官方文件沒找到講 BOM 的地方。
- 不簽「校準樣本有代表性」、不登記靜態分析工具時資安證據閘回什麼:第二輪直接呼叫了主線的三支判定函式(〈實測〉十一),沒有建專案、登記護欄與證據、跑整條 `lumos security evidence`。
- 資源席量的兩組數字作者沒重跑:合成專案的冷建置秒數、4.95MB 單檔輸出 107MB;只讀主線程式確認了逾時與輸出上限的判法。
- 第三張、第四張、第五張裁定表的原文沒有另存成檔(在編排者的派工訊息裡)。
- `Systems/資安威脅類別表` 這版不替 C# 補列(2026-12-08 裁定);表的內容這次只讀了節點開頭的職責與核可紀錄,沒有逐列對 C#。

### F. 分析器代號逐條重核(2026-12-08,設計審第一輪正確性席第 2 條)

做法:開各規則的官方說明頁,讀 Cause 與 Rule description 兩段,只記原文寫了什麼判斷條件;「實跑」欄是有沒有拿壞寫法真的跑過。內建分析器的這幾條都屬於安全類、預設不啟用,要開 `AnalysisModeSecurity`(各頁原文;ASP0001 例外,它是 ASP.NET Core 內建的警告)。網頁內容只當資料。總表(範圍 4)的「誰抓」欄照最右欄寫。

| 代號 | 官方原文寫的判斷條件 | 網址 | 實跑 | 總表寫成 |
|---|---|---|---|---|
| CA5404 | `TokenValidationParameters` 的 `RequireExpirationTime`、`ValidateAudience`、`ValidateIssuer`、`ValidateLifetime` 設成 false | https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5404 | 2026-12-05:`ValidateLifetime = false` 被報並擋下;同一檔的 `RequireSignedTokens`、`ValidateIssuerSigningKey`、`RequireHttpsMetadata` 設 false 不報 | 抓(另三個屬性照原文,沒逐個實跑) |
| CA5396 | `System.Web.HttpCookie.HttpOnly` 設成 false(舊 ASP.NET) | https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5396 | 沒有 | 對 ASP.NET Core 的 `CookieOptions.HttpOnly`:不管(讀原文) |
| CA5382 | `CookieOptions.Secure` 是 false 而傳進回應 Cookie 的 `Append`;原文註明目前只看框架內建的那個回應 Cookie 類別 | https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5382 | 沒有 | 關 `Secure`:可能,沒實跑;`SameSite`、`HttpOnly`:不管(讀原文,兩個詞都沒出現在判斷條件裡) |
| CA5383 | 同 CA5382,差在 `Secure` 「可能是」false | https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5383 | 沒有 | 同上 |
| CA5390 | 寫死的金鑰傳進 `AesCcm`、`AesGcm` 的建構式或 `SymmetricAlgorithm` 的金鑰 | https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5390 | 沒有 | 對 `SymmetricSecurityKey`:不管(讀原文) |
| CA5359 | `ServicePointManager.ServerCertificateValidationCallback` 設成一律回 true 的回呼 | https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5359 | 沒有 | 對 `HttpClientHandler` 的回呼:可能,沒實跑(原文沒提這個類別) |
| CA3007 | 資料流:不可信的請求輸入流到轉址 | https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca3007 | 沒有 | 可能,沒實跑 |
| ASP0001 | `UseAuthorization` 要排在 `UseRouting` 與 `UseEndpoints` 之間;範例是排在 `UseRouting` 前面 | https://learn.microsoft.com/en-us/aspnet/core/diagnostics/asp0001 | 沒有 | 排在 `UseRouting` 前面:可能,沒實跑(原文範例就是這個寫法);排在端點對應之後:可能,沒實跑 |
| Sonar S4830 | (沒讀規則說明) | sonar-dotnet 公開庫的規則資料檔 | 2026-12-05:SonarAnalyzer.CSharp 10.38 對物件初始化式裡一律回 true 的 `ServerCertificateCustomValidationCallback` 會報 | 抓(只驗過這一種形狀) |
| Sonar S5332、S2068、S6418、S6781、S3330、S2092、S5659、S5122 | (只核過代號與標題) | 同上 | 沒有 | 可能,沒實跑 |

修訂版五寫錯、這次改掉的三處:把 CA5396 當成 `HttpOnly = false`(ASP.NET Core)的依據;把 CA5382、CA5383 寫成 `SameSite` 設成 None「開了會報」;把 CA5390 列為寫死簽章金鑰的依據。另外兩處沒有依據的「會報」也改了:Sonar S5332 對本機網址、S2068 與 S6418 對寫死的密碼。

### G. 升級、第二批合入:條件與要同步改的地方(設計審第一輪折入,第二輪加第五道與兩處同步項,第三輪第五道多一種量測樣本、同步清單多一項;寫進 `Systems/csharp規則包` 的文字照這裡)

**一條資安規則要離開停放級,五道都要過:**

1. **樣本外數字**:沒出現過的專案裡判到 10 處以上、誤報一成以下(地基的 RULE,2026-12-07 裁定沿用)。
2. **逐項改壞證據**:那條規則的每個比對樣式、正規式選項、結構條件各拿掉一次,每一次都要有一支樣本變紅(2026-12-08 裁定採乙)。SGC-10、SGC-8 第二輪已經做過(〈實測〉十一),其餘 9 條還沒做。
3. **已知漏各有樣本**:規則檔頭列的每一項已知漏,在那條規則的壞例目錄放一支 `known-miss-` 開頭的樣本,並由測試釘「停放設定掃它 0 命中」。這樣量樣本外看到零命中時,知道它認不到的寫法有哪些;日後有人擴充規則把漏補上,釘會紅、提醒把那一項從已知漏移走(複本實跑:壞例目錄多放不命中的檔,共用自檢照過)。
4. **帶已知誤報樣本的先收窄**:共用自檢不准接閘級與覆核級命中任何好例(含 `review-fp-`),所以 SGC-11、13、15、17、18 這五條照現在的形狀搬不上去(複本實跑:SGC-15 搬進接閘級 3 個問題、SGC-11 搬進覆核級 3 個問題)。要升就先把規則收窄到那支樣本不中、樣本改名成一般好例,收窄後照第 1 道重量。清單型的 SGC-11 本來就是連正確寫法也列出來,收窄不了就留在停放,它沒有升級路徑是預期的。
5. **大檔上的掃描秒數**(設計審第二輪資源席第 2 條):升到接閘級或覆核級的規則會進回合結束檢查,那裡的時間預算約 19 秒、所有規則共用,超時算沒檢查到並自動放行。升級前拿一支三萬行以上、那條規則的目標寫法密集出現的檔,只跑那一條量掃描秒數,要在 2 秒內;超過就先改規則形狀。順序規則 SGC-17 照現在的形狀過不了:單檔 8000 句 `UseAuthorization()` 要 9.84 秒,句數加倍秒數約四倍(〈實測〉十一)。**另外量一支「單句長鏈」的檔**(設計審第三輪資源席第 2 條):整支檔只有一個語句、那條規則的目標呼叫串成一條一萬層的鏈,同樣只跑那一條、同樣要在 2 秒內。平坦的三萬行量不到「規則對每一層呼叫的整段文字各比一次」這種成長:SGC-15 平坦的三萬行 1.43 秒過得了,單句一萬層 4.90 秒、兩萬層 22.40 秒,過不了(〈實測〉十二)。

**升級一條規則要同步改的地方**(複本把沒有已知誤報樣本的 SGC-7 搬進接閘級、改型錄級別後共用自檢通過,印「接閘 2、覆核 0、停放 13」;下面是自檢以外要跟著改的):

- 規則檔搬到 `rules/` 或 `rules-review/`;嚴重度要對得上目錄(接閘級只收 error、warning,覆核級只收 info);檔頭的停放理由註解改掉。
- 型錄〈告警型錄〉那一列的級別欄、〈資安涵蓋〉節引到它的那一列的級別欄(S15 會對這兩邊);型錄節首段補的那一句裡「全部停放」的字。
- 技能文件〈資安自寫規則〉裡「全部停放、不接閘」的字、〈回合結束檢查〉講停放級條數的那一句,以及升到接閘級時同一小節「接閘級目前只有 `cs-empty-catch`(型錄代號 SGC-1)」那一句(設計審第二輪整合席第 4 條;S7 會對 `rules/` 底下實際的規則,漏改會紅)(S7 的測試只在所有 `cs-auth-` 規則都在停放級時才要求「全部停放」字樣,所以升級後它不會因為這句被改而紅,但也不會提醒你去改)。
- 測試期望:`_CSPACK_LEVELS` 那一條的級別;`t_csharp_rulepack_samples` 比的「接閘 N、覆核 N、停放 N」字樣;本計劃 S1 的測試(接閘與覆核設定掃資安樣本 0 命中——要把升上去的那條排除)、S5 的測試(「全部在 `rules-unwired/`」——改成明列每條的級別)。這幾支在升級那一次會紅,是預期的。
- 收窄過的(第 4 道):樣本改名後 `t_csharp_rulepack_good_cross_rule` 的已知誤報清單、本計劃 S2 的預期命中表。
- 升到接閘級的那一刻,照範本宣告 `sgconfig.yml` 的消費專案更新工具鏈後,新寫出這種寫法就會被擋(只擋新增);在發布說明講。同時 REVISIT 2027-06-05 那條要做:接閘級有資安規則就補 ast-grep 的涵蓋證明讀法。
- `Systems/csharp規則包` 的資安分級 WHY 行。
- 範圍 9 的兩支測試(設計審第三輪回滾席第 6 條):`t_csharp_idioms_skill_no_contradiction`(S21)要求提到 `sgconfig-review.yml` 或 `sgconfig-unwired.yml` 的子句帶否定詞、json 圍欄裡不准出現這兩個檔名——規則升到覆核級、技能文件要講怎麼宣告 `sgconfig-review.yml` 時它會紅,那是測試該跟著改的時候:改測試裡的否定詞表與圍欄那一條,不是把文件寫回去。`t_csharp_alert_catalog_intro_pinned`(S22)釘的五句不含「全部停放」,改那幾個字不會紅;動到保留代號那一句時照它的失敗訊息改。兩支的失敗訊息都要指得到該改哪一邊(S21、S22)。
- [[Projects/CSharp後端平移總路線_計劃]] 第 4 層那一列的進度說明(整合席第 4 條;沒有測試釘它)。

**第二批合入步驟**(SGC-19、21、22、23、25 補齊樣本後):

1. 規則檔進 `rules-unwired/`、壞例好例進 `samples/`,過共用自檢。
2. 型錄〈告警型錄〉加列;〈資安涵蓋〉節把對應的「還沒有檢查」列改成指代號與規則 id,〈沒檢查的〉拿掉對應項。
3. 技能文件〈資安自寫規則〉加標註、條數跟著改(S7 會對)。
4. **保留代號常數拿掉入包的代號**,型錄節首段補的那一句的保留清單跟著改(S22 雙向對這兩邊:那一句展開後的代號集合要等於常數,所以漏改任何一邊都會紅。修訂版六的 S22 是單向的,只改常數、沒改那一句時會綠——回滾席第二輪第 2 條)。
5. 測試期望:`_CSPACK_LEVELS`、條數字樣、代號清單、有新的已知誤報樣本時的清單;本計劃 S4 的「多 11」、S5 的「恰好 11 條」與代號集合、S2 的預期命中表。
6. 附錄 B 的處置欄;`Systems/csharp規則包` 的 `about_code`。

補不出命中壞例而劃掉的那幾條,代號留在常數裡。

## 實作紀錄

2026-12-08 在分支 `csharp-l4-seccheck` 的工作樹照範圍 1–9 實作(測試先行),還沒提交、還沒過代碼審,所以狀態是 doing。實作期的輸出放在證據目錄 `impl/`(下面寫 `impl/…` 的都從證據目錄起算)。

### 做了什麼

| 範圍 | 落在哪 | 狀態 |
|---|---|---|
| 1 分析器配方 | 技能文件〈檢查閘接法〉節尾的〈資安分析器配方〉 | 做完,S8 綠 |
| 2 第一批 11 條入包 | 規則包 `rules-unwired/` 11 支、壞例 12 支、好例 18 支;型錄〈告警型錄〉11 列;技能文件〈資安自寫規則〉與〈回合結束檢查〉兩句 | 做完,S1–S7 綠 |
| 3 端點授權範本 | 新檔 `skills/csharp-idioms/test-templates.md` 的 `## T1 端點授權` | 文件做完,S24 綠;範本貼進小專案的 S10–S14、S25 重建實跑過(見下) |
| 4 資安涵蓋 | 型錄檔尾的〈資安涵蓋〉節(22 列,含下面〈出入〉第 9 項那一列)與〈沒檢查的〉小節 | 做完,S15、S16 綠 |
| 5 資安護欄手冊 | `10-資安護欄.md`〈四〉節尾一段、〈五〉一列、〈六〉兩列 | 做完,S17 綠 |
| 6 圖譜 | `Systems/csharp規則包`、`Systems/kotlin規則包`、`Systems/安全證據閘`、`Systems/linter精選目錄`、`Systems/回合結束寫法檢查`、總路線第 4 層那一列 | 做完;S18 見下 |
| 7 共用自檢三個改法 | `configs/ast-grep/kotlin-android/check.py` | 做完,S19、S23 綠;六種入口改前改後輸出相同 |
| 8 範本命令的輸出格式 | `t_csharp_idioms_stop_recipe_allowed` 多六種改壞與一個對照 | 做完,S20 綠 |
| 9 技能文件與型錄的釘 | `t_csharp_idioms_skill_no_contradiction`、`t_csharp_alert_catalog_intro_pinned` | 做完,S21、S22 綠 |

### 各條款狀態

- 綁測試的 17 條(S1–S8、S15–S17、S19–S24):測試都寫了、都綠。其中 15 支是新測試;S6 的 `t_csharp_rulepack_samples` 與 S20 的 `t_csharp_idioms_stop_recipe_allowed` 是地基既有的測試加斷言。
- 先紅後綠:13 個子集實作前紅(輸出在 `impl/實作前紅的輸出_摘要.txt`)。**兩支實作前就綠**——S20 與 S21 守的是「現文不被改壞」,現文本來就符合;它們的紅靠測試裡內建的改壞變體,以及這次對真檔的逐道改壞(下面)。
- 要人跑的 8 條:
  - S18(`lumos lint`、`lumos doctor` 不因這幾篇多出新告警):跑了。改到的七篇筆記 `lumos lint` 都是 0 問題;`lumos doctor` 是「圖譜健康 — 0 issues」,提醒段裡點到這幾篇的只有一條既有的(`Systems/kotlin規則包` 沒被不知道背景的人重新確認過,主線就有)。
  - S10–S14、S25(範本貼進小專案跑各種變體):照條款寫的步驟在暫存區重建後跑了 16 種(`impl/端點授權範本重建實跑_彙總.txt`,逐次輸出在 `impl/authtpl-out/`),結束碼與 SEC 訊息跟設計審那次的彙總(`r2fold/authtpl/變體結果彙總_r2.txt` 的 New 那 16 列)逐列相同:clean、FALLBACK、V1 加後備政策、CONV、DUPAUTH 五種全過;V1、V2、V3 是 SEC01 紅並點名端點;V4A、V4B、V4A 加後備政策、CONVDUMP、CONVDUMP 加後備政策是 SEC02 紅;DUP 是 SEC02 報「共用同一個識別字」;STALE 是 SEC03 紅並列出那一項;NOEP 三支全紅、訊息含 SEC00 與「檢查空轉」。測試原始碼是落地後範本檔的那一份加小專案自己填的白名單。逐條結果記在下面〈要人跑的條款這次的實跑〉(編排者裁:記在這一節,不另開 Verification 筆記)。
  - S9(照配方開分析器的小專案三筆改動,要重建 secrepo):**這次沒跑,仍靠人**。

### 驗證(都是 2026-12-08 在工作樹實跑)

- 子集(`env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k <關鍵字>`,各跑一次,輸出摘要在 `impl/子集測試結果.txt`):十二個關鍵字全綠、合計 1247 條斷言過、0 紅:`csharp_rulepack` 356(刪掉〈出入〉第 2 項那道過濾之後重跑,仍是 356 過、0 紅;`kotlin_rulepack` 重跑仍是 553 過、0 紅)、`csharp_idioms` 146、`csharp_skill` 24、`csharp_security` 19、`csharp_alert` 7、`csharp_test_templates` 13、`secev_csharp` 25、`kotlin_rulepack` 553、`stop_lint_hook` 72、`lint_new_worktree_csharp` 14、`no_zero_assertion` 2、`runner_parses_args` 16。另外 `-k csharp` 整個跑一次是 618 過、0 紅;會讀到這次改動文件的其他既有測試(`secguide`、`linter_catalog`、`fix6_docs_synced`、`cs_skill_points`、`kotlin_test_templates` 等九個關鍵字)也都 0 紅。
- 共用自檢(刪掉那道過濾之後重跑)對 C# 包:結束碼 0,最後一行「告警規則包自檢通過:15 條規則(接閘 1、覆核 0、停放 14)」。Kotlin 整套:結束碼 0,「規則 227 條,問題 0 個」。
- 六種入口改前改後(`impl/六種入口改前改後對照.txt`):Kotlin 整套、它的 `--json`、`--catalog-only`、C# 的 `--choice-pack`、`--alert-pack`、`--alert-pack --json`,同一份複本把自檢換成主線版與這次的版本(刪掉那道過濾之後)各跑一次,標準輸出、標準錯誤、結束碼都相同。
- 逐道改壞(`impl/逐道改壞表.txt`):對真檔一次改壞一處、跑對應的子集、還原;共 78 道(範圍 7 三個改法 24 道、S 條款守的斷言 54 道),78 道都有測試紅;改壞前後的檔案指紋逐一相同。第一輪是 76 道、有 1 道沒紅(下面〈出入〉第 2 項那道過濾);刪掉它之後,改法三的各道對最後的程式重跑一次,那一道換成對改過那一行的三道。
- `lumos spec-gate`:結束碼 0;條款 25 條全標(綁了 17、靠人 8),綁的 17 支測試都找得到、都綠(紅 0、弱證據 0);範圍覆蓋 9 項、依據來源 49 列、預期值表 105 列都過。計劃風險照舊判高(只印不擋);預期值表推送前要簽那一項還沒簽(編排者的事)。

### 跟計劃的出入

1. **S23 的測試比預期值表多四條函式層的斷言**:`--sg` 指的執行檔不在時原因是「ast-grep 跑不起來(FileNotFoundError)」;掃描工具的錯誤文字帶色碼、超過 240 字、多於兩行時怎麼收;印出來的規則名稱數跟摘要行的條數對不上時當成問不到(另有一條對照)。原因:逐道改壞時這幾道拿掉了沒有任何測試紅,補上才各有一條會紅。替身的輸出照 0.51.2 實跑抓到的形狀造。
2. **「嚴重度 off 的不算載入」那一道過濾刪了**(2026-12-08 編排者裁):原型的 `loaded_rule_ids` 讀清單時會濾掉嚴重度是 off 的規則。依據是 2026-12-08 在暫存區的實跑(ast-grep 0.51.2;一份設定底下放一條 `severity: off`、一條 `severity: warning` 的規則,跑 `scan --inspect entity`):off 的那條不出現在清單裡,摘要行是 `effectiveRuleCount=1,skippedRuleCount=1`——這道過濾走不到,逐道改壞時拿掉它沒有任何測試紅。照「存活落在碰不到的分支就刪掉那段」處理:規則名稱改成直接取清單裡每一行的 id,不再讀嚴重度。「自檢讀到 `severity: off` 的規則、掃描工具沒載」這個方向照樣抓得到(掃描工具本來就不列它),由 `t_csharp_rulepack_loaded_rules_match` 的「停放級一條嚴重度 off 的規則」那一條守著,刪後仍綠。
3. **〈資安分析器配方〉裡 `lint-project.json` 的宣告寫成行內程式碼**,沒有另開一個 json 圍欄(計劃沒指定寫法)。
4. **逾時那一條不另寫倍數**:照範圍 1 的「落地時整節只留一種倍數」,新小節指到既有〈時間預算〉那一條,S8 的測試釘「小節裡沒有任何倍數、整節只有三倍」。
5. **逐道改壞沒有刪 `__pycache__`,改成每次跑都把位元碼快取指到一個新的空目錄**(`PYTHONPYCACHEPREFIX`):效果一樣是不吃舊快取,而且不用在工作樹裡刪東西。
6. **`ruff`**:專案沒有 ruff 設定檔;CI 只對 `scripts/lumos` 等幾支跑 `--select E9`(語法錯誤)。照同一道指令對 `scripts/test_lumos.py` 與共用自檢各跑一次都過。用 ruff 0.16.7 不帶設定的預設規則跑:測試檔主線 4761 條、這次 4766 條(多的 5 條是 3 條 FURB167、1 條 FURB192、1 條 BLE001——最後一條是刻意接所有例外以便把 traceback 回報成紅);共用自檢主線 18 條、這次 22 條(多 1 條 FURB167、2 條 ISC004、1 條 PLW1510),都是跟同檔鄰居一樣的寫法、沒改;`ruff format --check` 主線版與這次的版本都是「會被重排」(這兩支檔本來就不是 ruff 排的)。
7. **`Systems/安全證據閘` 那一句照計劃只補括號**,沒有改寫。
8. **`Systems/linter精選目錄`** 加的是 C#/.NET 表裡的一列(NetAnalyzers 的資安規則怎麼開、注意事項指到技能文件),計劃只寫「C# 段加資安分析器列」。
9. **〈資安涵蓋〉表有一列「關簽章驗證」,是實作時自己加的**(表共 22 列):範圍 4 只規定表的形狀與幾列的寫法,沒有逐列列出;「關簽章驗證」原本只規定列在〈沒檢查的〉。加進表裡的理由:這一節要回答「這種錯法誰抓」,而它緊鄰「關有效期、發行者、對象驗證」那一列(CA5404:抓),不另列一列,讀表的人會以為 CA5404 連簽章也管;那一列寫的是「沒人抓;分析器 CA5404:不管」、級別「沒有檢查」。S15 的測試對這一列只查出處與實測狀態不空、分析器代號帶「不管」。

10. 派代碼審前的新增告警檢查報 `_load_rule_dirs` 複雜度超過上限(11 對 10):把逐檔讀取(判一般檔、讀檔、三種失敗各記原因)拆成 `_read_rule_file`,行為不變;拆完 `-k csharp_rulepack` 356 過、`-k kotlin_rulepack` 553 過,複雜度告警回到跟主線相同的 5 條。

11. 代碼審第一輪(一位找問題席加架構對齊席,共 4 條,都是 minor):SGC-17 檔頭與型錄把「條件式註冊」只寫成漏,實跑在一般方法裡是誤報——兩處文字改對(規則本體沒動);另外三條放行:讀檔的兩支函式訊息對象不同(型錄檔對規則檔)、合併等於再動已審過的程式;問掃描工具的兩支函式一支只數條數、一支取名單與原因,合併留到掃描工具輸出格式變動那次一起做;範本 T1 是 C# 第一份範本,小節照端點授權四支檢查的用法分,日後有第二份再對齊 Kotlin 的三段分法。規則名字的 `cs-auth-` 字首涵蓋到憑證與明文網址兩條,列給使用者決定要不要改名。

### 要人跑的條款這次的實跑(2026-12-08)

- S10:重建的小專案跑 `dotnet test`(dotnet 9;clean、V1、V2、V3)。clean 三支全過;V1、V2、V3 各是 SEC01 紅並點名那個端點(`GET /naked`、`GET /api/reports/daily [Reports.Daily]`、`DELETE /orders/{id:int}`),群組已掛授權的端點沒被點名。證據:`impl/端點授權範本重建實跑_彙總.txt`、`impl/authtpl-out/a-New-clean.txt`、`a-New-V1.txt`、`a-New-V2.txt`、`a-New-V3.txt`。
- S11:同一個小專案跑 V4A、V4B。都是 SEC02 紅並點名(`GET /api/admin/orders/{id:int} [AdminOrders.Get]`、`GET /orders/export`),SEC01 仍過(各 2 過 1 紅)。證據:`impl/authtpl-out/a-New-V4A.txt`、`a-New-V4B.txt`。
- S12:白名單多一項不存在的路由(STALE)。SEC03 紅並列出 `GET /nope`。證據:`impl/authtpl-out/a-New-STALE.txt`。
- S13:沒有任何路由端點(NOEP)。三支全紅,訊息含 `SEC00` 與「檢查空轉」。證據:`impl/authtpl-out/a-New-NOEP.txt`。
- S14:設後備政策(FALLBACK、V1 加後備政策、V4A 加後備政策)。前兩種三支全過(裸端點不讓 SEC01 紅),第三種 SEC02 仍紅並點名。證據:`impl/authtpl-out/a-New-FALLBACK.txt`、`a-New-V1FB.txt`、`a-New-V4AFB.txt`。
- S25:傳統路由(CONV、CONVDUMP、CONVDUMP 加後備政策)與同識別字(DUP、DUPAUTH)。CONV、DUPAUTH 三支全過;CONVDUMP 兩種都是 SEC02 紅並點名帶 `[Home.DebugDump]` 的識別字;DUP 是 SEC02 紅、印「共用同一個識別字」。證據:`impl/authtpl-out/a-New-CONV.txt`、`a-New-CONVDUMP.txt`、`a-New-CONVDUMPFB.txt`、`a-New-DUP.txt`、`a-New-DUPAUTH.txt`。
- S18:收工時對改到的七篇筆記各跑 `lumos lint`(都是 0 問題)、跑一次 `lumos doctor`(「圖譜健康 — 0 issues」;提醒段點到這幾篇的只有主線就有的一條)。證據:這一節;輸出沒有另存進證據目錄。
- 怎麼重建(S10–S14、S25 共用):照證據目錄 `r2fold/authtpl/` 的方案檔、專案檔、被測程式與跑變體的小程式在暫存區建(去掉 `.txt`、檔名底線換回資料夾);測試原始碼是落地後 `test-templates.md` 的 T1 那一份加小專案自己填的白名單。16 種的結束碼與 SEC 訊息跟 `r2fold/authtpl/變體結果彙總_r2.txt` 的 New 那 16 列逐列相同。

### 沒做

- S9 的重建實跑(見上)。
- 沒有提交、沒有推送、沒有 `anchor approve`(`scripts/test_lumos.py` 有錨,這次改了它,簽章由編排者處理)。
- 上線前查消費專案的那道 grep(範圍開頭「落地時容易漏的兩件事」第二項)要在合併前由人列專案來跑,這次沒做。

## 審計修正紀錄

**r1(2026-12-08,6 席):27 條/blocking 9/九條 major 全折,minor 18 條全折,放行 0、重現不到 0**
卷證:governance/review-reports/CSharp資安靜態檢查/(席報告 `r1-<席>-sonnet.md`;編號照各報告 finding 出現順序:正確性 c1–c5、邊界 b1–b5、整合 i1–i6、資源 r1、回滾 k1–k6、架構對齊 a1–a4;逐條重現的指令與結果在 `r1-intake.md`,這輪改了哪些地方在 `r1-fold-diff.md`,輸出在 `evidence/r1fold/`)。

以下折入的大方向由編排者依使用者「無人值守,你幫我做最佳判斷」授權代裁,待使用者複核(〈已裁定〉第三張表);作者自己定的細節列在〈要人裁〉的〈交編排者〉。blocking 數來自六份席報告的總結句(正確性 2、邊界 1、整合 2、資源 0、回滾 2、架構對齊 2)。

新增機制前先寫的「不加它的最小解為什麼不夠」:這一輪唯一算得上新機制的是範圍 7 改法三(有規則檔卻讀不到 id 要報),那一句寫在範圍 7 改法三底下。其餘都是改文件、改規則、補測試斷言、補回頭條件,沒有新的設定鍵、指令或旗標。

兩席意見相反的一題:文件要不要併成一支檔。架構對齊席(a3)判併進型錄;整合席在逐項回答裡判並存、不併,並指出計劃引的 Kotlin 先例引錯了。編排者採併。整合席點的引錯屬實,已改(〈舊否決比對〉最後一列、依據來源);它說「併了也省不掉對代號的測試」也屬實,S15 留著。

major(9 條,全折)

- c1:SGC-10 抓的 `AllowAnyOrigin()` 配 `AllowCredentials()` 上不了線。重現:net9 實跑,啟動就丟例外。折:那一支從規則拿掉,只留一律回 true 的 `SetIsOriginAllowed`,多認三種寫法;訊息、壞例好例、型錄列重做;自檢重跑通過。例:`.AllowAnyOrigin().AllowCredentials()` → 不命中(好例釘);`.SetIsOriginAllowed((origin) => true).AllowCredentials()` → 命中。改動處:範圍 2、〈實測〉十、S2、預期值表、〈不做〉第 10 條、依據來源、附錄 A、B、B2、範圍 6 的 PITFALL、規則包補丁。
- c2:CA5396、CA5382、CA5383 的涵蓋範圍引錯。重現:開三頁官方說明讀原文,屬實;同族再掃出 CA5390 與兩處沒依據的 Sonar「會報」。折:附錄 F 逐條列原文條件;附錄 B、C 與型錄列改對;總表沒實跑的一律「可能,沒實跑」。例:〈沒檢查的〉寫「`SameSite` 設成 None(CA5382 開了會報)」→ S16 的測試紅。改動處:範圍 4、S15、S16、〈實務隱患〉、〈舊否決比對〉、附錄 B、C、E、F。
- b1:共用自檢靜默跳過讀不到 id 的規則檔。重現:接閘級放帶 BOM 的規則檔,自檢通過、ast-grep 照載。折:併進範圍 7 改法三,BOM 選報問題;原型實跑。例:`rules/cs-zz-bom.yml`(BOM 加首行 `id:`)→ 結束碼 1、「規則檔沒讀到 id」。改動處:範圍 7、S23、預期值表、〈不做〉第 9 條、〈實務隱患〉、依據來源、撤除清單、〈回退〉、範圍 6。
- i1:範圍 5 叫人寫進不存在的 limitations 欄位。重現:讀 `_SECEV_ITEM_KEYS`,沒有這個鍵。折:改成不簽「校準樣本有代表性」;段落不限 C#。例:手冊那一段出現 `limitations` → S17 的測試紅。改動處:範圍 5、S17、預期值表、依據來源。
- i2:升級條件(改壞證據)沒落在會被重讀的地方。重現:讀計劃,只在〈要人裁〉的裁定段有。折:寫進 REVISIT 2027-03-05、範圍 6 的 RULE 與 WHY、附錄 G(含同步清單)。
- k1:〈回退〉自相矛盾(說範圍 3 可留、卻刪它住的檔)。重現:讀計劃,屬實。折:併檔裁定後整節重寫,先列誰指誰,再逐範圍寫連帶要改的字。
- k2:靠 `lint-check --smoke` 找不出誰宣告了停放級設定。重現:臨時專案實跑,退版後冒煙仍說健康。折:改成看各專案的宣告檔,實測找得到;加一條 REVISIT。
- a2:範本放法跟 Kotlin 不同。重現:讀 Kotlin 的範本檔與自檢。折:移到 `test-templates.md` 的 `## T1`;`template_problems` 接不上的理由寫明,改用 S24 的測試守。例:範本檔的 `## T1 端點授權` 標題改掉 → S24 紅。
- a3:建議併進 `checks-catalog.md`。重現:讀 Kotlin 主型錄;複本試併後三種自檢與 `-k csharp` 測試不受影響。折:範圍 4 改成型錄的一節;S15、S16、〈回退〉、撤除清單、`about_code`、依據來源跟著改。

minor(18 條,全折)

- c3:SGC-15 後面接鏈式呼叫就不中。重現:`app.MapGet(…).WithName("x");` 0 命中。折:寫進規則檔頭與型錄的已知漏(型錄原本只有一句泛稱,補上具體寫法);〈實務隱患〉點名;升級前補已知漏樣本。不擴充規則(〈不做〉第 10 條)。
- c4:型錄 SGC-17 寫反、SGC-6、8、13、18 漏列。重現:逐條重跑,全部屬實。折:SGC-17 那句改正;各條補進檔頭與型錄。
- c5:`--format` 釘擋不到 `--json` 與重複的 `--format`。重現:ast-grep 兩種都結束碼 2。折:範圍 8 多兩條斷言;S20、預期值表跟著改。例:範本寫 `--format sarif --json` → 測試紅。
- b2:讀檔訊息講錯原因。重現:資料夾、壞連結、上層目錄沒權限三種都報「不在」。折:範圍 7 改法一分三種;S19 加資料夾那一例。壞連結仍報「不在」(它確實不在)。
- b3:訊息長度數的是原文字數。重現:原文 122 字被報、實印 67 字。折:只加一行註解與〈不做〉第 16 條;不改算法(偏嚴、不會放過太長的)。
- b4:已知漏清單不完整。重現:席位列的變形逐條重跑,全部屬實(跟 c3、c4 合起來 32 種)。折:補進 9 支規則檔頭與型錄。
- b5:升級量測只量誤報、零命中可能被讀成安全。重現:讀計劃,屬實。折:〈不做〉第 17 條寫明不加機械判斷;附錄 G 第三道(已知漏樣本);REVISIT 2027-03-05 加一句;〈資安涵蓋〉節首段與〈沒檢查的〉各加一句。
- i3:S22 與 S5 的保留集合不一致、第 5 層落地會誤紅。重現:讀條款,屬實。折:兩條共用一個明列的常數;不釘「SGC-4 保留…」那一句。
- i4:撤除條件「2027-06-05 … 其餘刪除」沒有 REVISIT 承接。重現:讀計劃,屬實。折:REVISIT 2027-06-05 改寫成那一天要做的刪除動作。
- i5:〈沒檢查的〉漏了「範本沒貼或沒人跑」。折:附錄 C、範圍 3、〈實務隱患〉、S16、S24 各加。
- i6:manual 驗收與 `[repro:]` 依賴沒保存的小專案。重現:authtpl 來源還在、secrepo 只剩基準檔。折:authtpl 的專案檔與腳本複製進證據;S9 改寫成從基準檔重建;`[repro:]` 改指不靠小專案的那支重現。
- r1:超過大小上限的產生碼檔會先被擋。重現:70002 行的 `Api.g.cs` 被判 blocked。折:技能文件補一句(範圍 2)、S7 加一條斷言。
- k3:〈回退〉括號裡的「代號不重用」指到地基的句子。折:改成引補丁補的那一句整句,並寫明不要動地基那一句(撤除清單同步)。
- k4:「只撤一條規則」步驟不全。重現:照舊步驟撤 SGC-8,自檢照過、4 處「11 條」還在。折:步驟補成八步;S7 對條數。
- k5:保留代號的集合沒定義、第二批沒有步驟。重現:簡單抓得到 4、6、9、16、19、25。折:明列常數(同 i3);附錄 G〈第二批合入步驟〉。
- k6:測試與文件把「全部停放」寫成永久事實、SGC-11 沒有合法升級路徑。重現:三種搬法實跑。折:附錄 G 第四道與同步清單;S7 的「全部停放」改成有條件;S1、S5 升級時會紅寫明是預期的;SGC-11 沒有升級路徑寫成預期。
- a1:問題的「誰」欄與措辭跟鄰居不同。重現:讀自檢,另找到拿設定檔檔名當「誰」的先例。折:措辭統一成鄰居的「讀不到X(類別名:原因)」;「誰」維持級別目錄加檔名並寫明理由與先例。
- a4:`10-資安護欄.md` 沒有家。重現:讀程式,文件副檔名不在要求有家的清單裡,機械上不要求;同資料夾有手冊檔列進別篇的先例。折:範圍 6 把它加進 `Systems/安全證據閘` 的 `about_code`。

架構對齊席另外交編排者的兩點(升級線 10 處對 20 處、Kotlin 那條改壞證據的 WHY 管不管停放級)不計入 27 條;前者維持 2026-12-07 裁定,後者寫成升級條件,都留在〈要人裁〉給使用者複核。

**r2(2026-12-08,6 席):30 條/blocking 6/六條 major 全折,minor 24 條折 20、放行 4,重現不到 0**
卷證:governance/review-reports/CSharp資安靜態檢查/(席報告 `r2-<席>-sonnet.md`;編號照各報告 finding 出現順序:正確性 c1–c6、邊界 b1–b7、整合 i1–i8、資源 r1–r3、回滾 k1–k2、架構對齊 a1–a4;逐條重現方式與結果在 `r2-intake.md`,這輪改了哪些地方在 `r2-fold-diff.md`,輸出在 `evidence/r2fold/`)。

以下九項處置由編排者依使用者「無人值守,你幫我做最佳判斷」授權代裁,待使用者複核(〈已裁定〉第四張表);作者自己定的細節列在〈要人裁〉的〈交編排者(設計審第二輪折入時作者自己定的…)〉。blocking 數來自六份席報告的總結句(正確性 1、邊界 2、整合 2、資源 0、回滾 1、架構對齊 0)。

同一個根因連兩輪被點、而且這一輪有 major:「規則檔繞過自檢」(r1 的 b1;r2 的 c1、b1、i2)。照規矩先查世界方向,結論是要換形狀(範圍 7 改法三的「方向」那一項;來源在〈依據來源〉與 `r2-intake.md`〈先查世界〉)。新增機制前先寫的「不加它的最小解為什麼不夠」:這一輪唯一的新機制是範圍 7 改法三的新做法(跟掃描工具對規則清單),那一句寫在改法三底下;它同時取代第一輪加的逐檔判斷,機制數沒有變多。其餘都是改文件、改規則與訊息、補測試斷言、補回頭條件,沒有新的設定鍵、指令或旗標。

major(6 條,全折)

- c1、b1、i2(同一件事,三席各自實跑):規則檔放成 `.yaml`、放子資料夾、接在帶註解的分隔線後面,掃描工具照載、自檢看不到。重現:三種都屬實,主線與第一輪原型都通過。折:範圍 7 改法三換成跟掃描工具實際載入的規則清單對,問不到算問題。例:`rules/cs-zz-yaml.yaml` → 結束碼 1、「掃描工具載入了自檢沒讀到的規則:cs-zz-yaml」。改動處:範圍 7、S23、預期值表、〈不做〉第 9、18 條、RETIRE-IF、撤除清單、〈回退〉、〈實務隱患〉、依據來源、範圍 6、附錄 E。
- b5:端點授權範本在傳統路由下分不出動作,新增匿名動作不紅。重現:net9 實跑,有後備政策時舊範本三支全綠;席位推論的同方法同樣板也屬實。折:識別字接控制器與動作名、同識別字而有匿名的紅、只產生連結的端點不算;新範本 16 種變體重跑。例:傳統路由多一個匿名的 `DebugDump` → SEC02 紅並點名 `[Home.DebugDump]`。改動處:範圍 3、S24、S25、預期值表 S10–S14、附錄 D、〈不做〉第 20 條、〈實務隱患〉、依據來源。
- i1:範圍 5 的新段跟手冊既有的修法表打架。重現:讀手冊三張表;直接呼叫閘的判定函式,照表走兩步就被叫去簽校準。折:寫明動手冊四處、「先不登記」指什麼、三種情況各怎麼走;S17 補斷言。例:修法表 `missing:human_review_missing` 那一列沒有指到〈四〉節尾 → S17 的測試紅。改動處:範圍 5、S17、預期值表、RETIRE-IF、〈實務隱患〉、依據來源、附錄 E。
- k1:照〈回退〉撤範圍 2,範圍 9 的整句釘測試會紅,清單沒列。重現:讀計劃,屬實(測試還沒寫,沒得跑)。折:〈回退〉「規則包」那一條寫明這支測試怎麼改;「範圍 9」那一條寫明單獨撤時常數怎麼處理;撤除清單補一句。

minor(24 條:折 20、放行 4)

- c2、b3:SGC-8 等號後或參數列後換行就漏。重現:兩種都 0 命中。折:正規式加 `(?s)`;壞例多兩處;檔頭與型錄改字;工作九的量測只能當下限。
- c3:SGC-7 的訊息對刻意給前端讀的 Cookie 給錯修法。重現:命中。折:訊息補一種可以關的情況;檔頭與型錄補誤報。
- c4、b2:SGC-15 會中中介軟體分支與物件對映的 `Map`,訊息卻叫它最小 API 端點。重現:三種寫法都命中。折:訊息改寫;檔頭與型錄補誤報。不改規則(〈不做〉第 10 條)。
- c5:SGC-18 叫 `Response.Redirect` 改用它沒有的 `LocalRedirect`。重現:命中。折:訊息分開講兩種修法;檔頭與型錄補。
- c6、b7:SGC-10 鏈尾接 `.Build()` 或萬用子網域方法就漏;兩個結構條件沒有例子守。重現:兩種都 0 命中。折:規則補認這兩種;壞例多三處、好例多一處;逐項拿掉八項都有樣本行對著。
- b4:第一輪的讀檔寫法遇到具名管道會卡住。重現:15 秒沒結束。折:範圍 7 改法一讀之前先看是不是一般檔;S19 加一例。
- b6:SGC-11 被註解或字串裡的字樣壓掉,SGC-15 同族。重現:三種都 0 命中。折:寫成兩條共同的已知限制(檔頭、型錄、〈實務隱患〉)。
- i3:兩份獨立計劃沒有節點。重現:屬實。折:REVISIT 2027-01-15 寫明素材路徑與到期要開節點;〈不做〉第 19 條;何時開列給使用者。這一輪不開新節點(編排者裁)。
- i4:附錄 G 的同步清單漏兩處。折:補「接閘級目前只有」那一句與總路線那一列;前者由 S7 多一條斷言守。
- i5:範圍 6 沒寫範圍 8、9 的落點。折:補 `Systems/回合結束寫法檢查` 的 PITFALL 與 `Systems/csharp規則包` 的 WHY。
- i6:總表沒有撤除條件、機制編號錯位。折:RETIRE-IF 拆成機制 4 之一(總表)與之二(限制段)。
- i7:S16 與附錄 C 的字面不同。折:附錄 C 改成 S16 的字面並註明要照抄。
- i8:落地步驟漏簽章與上線前查消費專案;RULE 缺 `[confirmed:]`。折:範圍開頭加一段;RULE 補上。
- r1:建置逾時整道當成環境問題放行,文件沒寫。重現:讀程式,判法屬實(秒數沒重跑)。折:範圍 1 加一項、S8 加一句、〈實務隱患〉。
- r2:順序規則的掃描時間平方成長,升級條件沒量這個。重現:實測 8000 句 9.84 秒。折:附錄 G 第五道;REVISIT 2027-03-05;〈實務隱患〉。
- r3:輸出超過上限時整條命令被放行。重現:讀程式,上限與判法屬實(位元組數沒重跑)。折:寫進〈實務隱患〉「停放級也可能被接上閘」那一條。
- k2:S22 是單向的,附錄 G 卻說漏改任何一邊會紅。重現:讀條款,屬實。折:S22 改成雙向;附錄 G 那一句現在成立;預期值表加一列。

放行(4 條,都是架構對齊席標「跟 Kotlin 不同、計劃有講理由」的;席位自己判 minor、不 blocking)

- a1:`_load_rule_dirs` 用往外塞的清單參數帶錯誤,鄰居用回傳值。放行理由:這支函式 Kotlin 整套也在用,改回傳值的形狀會動到它的呼叫端與輸出,正是〈不做〉第 9 條不碰的;預設關的選填參數是動得最少的寫法。第二輪換形狀後這個參數還在(改法二的讀不了、不是 UTF-8 要用),沒有自然消失。回頭條件:共用自檢改成統一的讀檔入口時一起收(RETIRE-IF 範圍 7 的第一句)。
- a2:〈資安涵蓋〉是 C# 型錄裡另成一套寫法的表,代號與級別跟〈告警型錄〉重複。放行理由:C# 型錄沒有 Kotlin 那種帶「現成規則」欄的主表可以併,另開一節是第一輪兩席相反意見後編排者裁的;重複的那兩欄由 S15 對。這一輪替它補了撤除條件(機制 4 之一)。
- a3:範本節的核對 Kotlin 走共用自檢、C# 走測試,同一件事兩個守法。放行理由:接上共用自檢要加命令列參數與型錄欄位,違反〈不做〉第 9 條;認節用的是同一支 `template_sections`,不同的只有誰來呼叫。回頭條件:共用自檢的範本核對改成不綁 Kotlin 主型錄的欄位時,把 S24 換成它。
- a4:升級線(10 處對 20 處)與改壞證據的時點跟 Kotlin 資安先例不同。放行理由:兩項都是既有裁定(2026-12-07 沿用 C# 包的 RULE、2026-12-08 採乙),這一輪沒有新事實;留在〈要人裁〉的〈待使用者複核〉。

**r3(2026-12-08,6 席;最後一輪):23 條/blocking 1/一條 major 折,minor 22 條折 18、放行 4;23 條裡重現不到 1(i3,仍補字)**
卷證:governance/review-reports/CSharp資安靜態檢查/(席報告 `r3-<席>-sonnet.md`;編號照各報告 finding 出現順序:正確性 c1–c3、邊界 b1–b2、整合 i1–i4、資源 r1–r2、回滾 k1–k8、架構對齊 a1–a4;逐條重現方式與結果在 `r3-intake.md`,這輪改了哪些地方在 `r3-fold-diff.md`,輸出在 `evidence/r3fold/`)。

以下七項處置由編排者依使用者「無人值守,你幫我做最佳判斷」授權代裁,待使用者複核(〈已裁定〉第五張表);作者自己定的細節列在〈要人裁〉的〈交編排者(設計審第三輪折入時作者自己定的…)〉。blocking 數來自六份席報告的總結句(正確性 0、邊界 0、整合 0、資源 0、回滾 1、架構對齊 0)。這一輪之後不再派審查席,折完由作者自己逐塊做鏡像核對(結果在 `r3-intake.md`〈鏡像核對〉)。

這一輪沒有新增機制:範圍 7 的兩處改動都落在第二輪已有的函式裡(「問不到」那一行多講原因、規則檔讀之前多看一眼是不是一般檔),沒有新的函式、參數、設定鍵、指令或問題種類;規則本體一條都沒動;其餘是改字、補清單、補條款斷言。同一個根因有沒有連兩輪被點:「問不到」那一行是第二輪才有的,第一次被點;具名管道第二輪點的是型錄檔與技能文件(b4)、這一輪點的是規則檔(b1)——同一類東西漏了一個呼叫端,這次把同檔所有 `read_text` 的告警包路徑對過一遍(`_alert_read` 兩個呼叫端、`_load_rule_dirs`),沒有第三處。

major(1 條,折)

- k1:〈回退〉撤範圍 2 寫「拿掉本計劃的規則包測試(S1–S7 的)」,S6 綁的 `t_csharp_rulepack_samples` 是地基既有的。重現:對主線 `scripts/test_lumos.py` 逐支查,條款綁的 17 支測試裡主線有的只有 S6 與 S20 兩支。折:改成只拿 S1–S5、S7 的六支,寫明 S6 不刪;全節其餘「拿掉測試」逐處核對都是新增的,節首加一句總則。例:照舊字面撤 → 主線的分級釘測試被刪;照新字面 → 只減期望。改動處:〈回退〉開頭與「規則包」那一條、撤除清單、〈實測〉十二。

minor(22 條:折 18、放行 4)

- c1、i4、r1(同一件事,三席各自實跑):規則檔寫壞時「問不到」那一行列的三個原因都不對。重現:欄位名打錯、正規式括號不成對、缺 `language`、同 id 兩支檔四種都屬實。折:那一行帶出這一次的原因與掃描工具標準錯誤的頭兩行(去色碼與控制字元、截長),常見原因加「規則檔寫壞」;原型實作並實跑;S23 補一例、預期值表補三列。例:`rule:` 打成 `rulez:` → 那一行有 `Error: Cannot parse rule …/rules-unwired/cs-zz-bad.yml`。改動處:範圍 7 改法三、S23、預期值表、〈實測〉十二、依據來源、〈實務隱患〉版本那一條。
- b1:規則檔是具名管道時自檢卡住。重現:主線與第二輪原型 15 秒沒結束。折:改法二逐檔讀之前先看是不是一般檔(只在有傳 `errors` 時);原型實跑不到半秒回一行問題;S19 補一例、預期值表補兩列。例:`rules-unwired/cs-zz-fifo.yml` 是具名管道 → 結束碼 1、「規則檔不是一般檔」。改動處:範圍 7 改法二、S19、預期值表、〈不做〉第 9 條、〈實務隱患〉、依據來源。
- c2、b2(SGC-8 那一半):SGC-8 沒列誤報、漏了 `+=`。重現:三種誤報都命中、`+=` 0 命中。折:補進規則檔頭、型錄列、附錄 B;規則本體不動。
- c3:SGC-12 對內網的 http 端點講錯原因。重現:兩例都命中。折:訊息把「權杖與金鑰資訊」改成「傳輸內容」(70 字變 67 字,自檢重跑通過);檔頭、型錄、附錄 B、B2 補誤報。
- b2(SGC-17 那一半):認證註冊拆到擴充方法時誤報。重現:兩種形狀都命中。折:補進規則檔頭、型錄列、附錄 B、〈實務隱患〉。
- r2:SGC-15 在單句長鏈上平方成長,第五道的量法量不到。重現:只跑這一條,一萬層 4.90 秒、兩萬層 22.40 秒;平坦三萬行 1.43 秒。折:附錄 G 第五道加一種樣本;〈實務隱患〉、REVISIT 2027-03-05、規則檔頭與型錄各補一句。
- i1:範圍 1 的倍數(兩倍加還原時間)跟技能文件既有那一條(三倍以上)不同。重現:讀主線技能文件,屬實。折:統一成三倍,落地時新小節指到既有那一條、整節只留一種倍數。
- i2:S16 釘的字跟附錄 C 的原文差一個頓號與「貼了」。重現:屬實。折:S16 與預期值表改成附錄 C 的原文,附錄 C 加照抄提醒,預期值表多一列。
- i3:範圍 6 沒改 `Systems/安全證據閘` 現有的「寫進每份證據的 limitations」。重現:句子在;但它講的是判定輸出的欄位(工具自己填),不是叫人往登記檔寫——「照做會 invalid」這一半重現不到。折(只補字):範圍 6 寫明在那一句後面加一個括號講清楚,不改寫、不刪;實際改筆記留到實作。列在〈要人裁〉請編排者看。
- k2:回退沒拿掉 `import stat`。重現:ruff 報 F401。折:〈回退〉範圍 7 與撤除清單補上。
- k3:落地時才加的三處沒進回退(總路線進度列、超大檔那一句、本計劃的 REVISIT)。重現:讀計劃,屬實。折:〈回退〉「圖譜」與「規則包」兩條補上。
- k4:局部撤「跟掃描工具對」時沒撤圖譜的兩行。重現:讀範圍 6,屬實。折:那一句後面寫明撤哪兩行、留哪一行。
- k5:「只撤一條規則」第 5 步沒列規則專屬的斷言。重現:屬實。折:補 S3 與 S2 的例子,並寫明清單以跑子集測試的紅為準。
- k6:S21、S22 沒要求失敗訊息指路,附錄 G 的同步清單沒列這兩支。重現:屬實。折:兩條款各加一句、預期值表各加一列、附錄 G 加一項;〈回退〉裡「訊息不會說該動測試」那句改掉。
- k7:範圍 5 寫「三張表」,實際是兩張表三列。重現:讀手冊,屬實。折:範圍 5、RETIRE-IF、REVISIT 2027-01-15 三處改字。
- k8:grep 沒有宣告檔時結束碼是 2、不是 1。重現:實跑 rc=2。折:範圍開頭與〈回退〉「消費專案」寫成三種結束碼,1 與 2 都當沒宣告。

放行(4 條,都是架構對齊席自己判 minor、不 blocking 的;其中兩條席位標「判不準、交編排者」)

- a1:`_load_rule_dirs` 傳了 `errors` 就收集、不傳就丟例外,同一支函式兩種行為。放行理由(同第二輪 a1):要點名是哪支檔就得在逐檔讀的地方接,而那個地方 Kotlin 整套也在用,預設關的選填參數是動得最少的寫法;計劃已講理由、有撤除條件(共用自檢改成統一的讀檔入口時一起收)。
- a2:`loaded_rule_ids` 是同檔第三種問掃描工具的探法,跟 `_alert_level_problems` 有重疊。放行理由:方向不同——既有那一支掃壞例、看命中裡有沒有別級的規則,只看得到有壞例的規則;新的這一支比整份載入清單、兩個方向都看。合併要動既有那一支的訊息與地基測試,留給撤除條件那一次。計劃在範圍 7 改法三補了一句兩者的差別。
- a3:〈資安涵蓋〉讓同一個代號在型錄出現兩處。放行理由(同第二輪 a2):C# 型錄沒有帶「現成規則」欄的主表可以掛,另開一節是第一輪兩席相反意見後編排者裁的;重複的兩欄由 S15 對,撤除條件在機制 4 之一。
- a4:範本指路 Kotlin 走共用自檢、C# 走測試。放行理由(同第二輪 a3):接上共用自檢要加命令列參數與型錄欄位,違反〈不做〉第 9 條;認節用的是同一支 `template_sections`。
