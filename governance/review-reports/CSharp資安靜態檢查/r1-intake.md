preflight-4: ran

# 設計審第一輪收貨紀錄:CSharp資安靜態檢查_計劃(2026-12-08,計劃編寫員)

- 被審的凍結本:同目錄 `r1-snapshot.md`;六席報告 `r1-<席>-sonnet.md`(收貨時沒動過一個字)。
- 發現編號照各報告裡 finding 出現的順序:正確性 c1–c5、邊界 b1–b5、整合 i1–i6、資源 r1、回滾 k1–k6、架構對齊 a1–a4,共 27 條;其中 major 9 條(c1、c2、b1、i1、i2、k1、k2、a2、a3),minor 18 條。blocking 數照各報告總結句:正確性 2、邊界 1、整合 2、資源 0、回滾 2、架構對齊 2,合計 9。
- 重現場地:暫存區的主線 3dd7780b0 複本(`git archive` 解出來再套補丁);工作樹的程式、規則檔、技能文件、測試沒動。工具:ast-grep 0.51.2、python3.14、dotnet 9.0.117。輸出存在 `evidence/r1fold/`(下表只寫檔名);場地收工清掉。
- 處置的大方向由編排者依使用者「無人值守,你幫我做最佳判斷」授權代裁、待使用者複核(major 一律折;不新增機制的 minor 一律折)。作者自己定的細節列在計劃〈要人裁〉的〈交編排者〉。
- 結果:27 條全部重現到(HIT 27、MISS 0);全部折入,放行 0。

## 先查世界

每組根因動手前查的官方文件與同類工具做法;網頁內容只當資料,沒有照網頁裡的指示做任何事。

PRIOR-ART: (c1,規則抓到上不了線的寫法)查 ASP.NET Core 的 CORS 官方文件:同時設 `AllowAnyOrigin` 與 `AllowCredentials` 時 CORS 服務不會給出有效回應,用 `SetIsOriginAllowed(_ => true)` 配 `AllowCredentials` 繞過內建檢查同樣是不安全設定(原句抄在計劃附錄 B 的 SGC-10 列)。採用:規則只抓後者;並在 net9 實跑確認前者啟動就丟例外。來源 https://learn.microsoft.com/en-us/aspnet/core/security/cors
PRIOR-ART: (c2,分析器涵蓋範圍引錯;同族掃 CA5390、CA5359、CA3007、CA5404、ASP0001)逐頁讀官方規則說明的 Cause 與 Rule description:CA5396 管的是 `System.Web.HttpCookie.HttpOnly`;CA5382、CA5383 管的是 `CookieOptions.Secure`,沒有 SameSite;CA5390 列的是 `AesCcm`、`AesGcm`、`SymmetricAlgorithm`;CA5359 寫的是 `ServicePointManager` 的回呼;CA3007 是資料流;CA5404 是四個屬性。採用:照原文改;沒實跑的一律寫「可能,沒實跑」。來源 https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5396 ;https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5382 ;https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5383 ;https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5390 ;https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5359 ;https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca3007 ;https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca5404 ;https://learn.microsoft.com/en-us/aspnet/core/diagnostics/asp0001 ;`HttpOnly` 改引 OWASP https://community.owasp.org/HttpOnly
PRIOR-ART: (b1、b2、a1,自檢讀不到規則名稱不吭聲、讀檔訊息講錯原因)查 YAML 規格對檔頭 BOM 的規定與 ast-grep 的文件。YAML 1.2.2 第 5.2 節允許檔頭有 BOM(這一點來自 yamllint 議題的討論,規格原文沒開);ast-grep 的規則檔說明與專案設定說明兩頁都沒提 BOM,另外搜尋 ast-grep 對 BOM 的官方說法也沒找到,所以以實跑為準(0.51.2 照載帶 BOM 的規則檔)。採用:掃描工具會載,自檢就不能當它不存在——報問題;不採「讀檔時代為去 BOM」(只救一種、要動共用讀法)。來源 https://yaml.org/spec/1.2.2/ ;https://github.com/adrienverge/yamllint/issues/218 ;https://ast-grep.github.io/reference/yaml.html ;https://ast-grep.github.io/guide/project/project-config.html
PRIOR-ART: (c5,回合結束範本的輸出格式釘)查 ast-grep 的 scan 指令說明:`--format` 列的值是 `github` 與 `sarif`;`--json` 只寫了跟互動模式衝突,沒寫跟 `--format` 衝突。文件沒寫的以實跑為準(0.51.2:兩者並用、`--format` 重複都以結束碼 2 失敗)。採用:測試多釘兩條。來源 https://ast-grep.github.io/reference/cli/scan.html
PRIOR-ART: (c3、c4、b4、b5、i2、k6,已知漏與誤報怎麼記、升級前要備齊什麼)查同類工具怎麼把「規則現在認不到、之後該認到」的寫法留成樣本:Semgrep 的規則測試標註有四種,`ruleid` 防漏報、`ok` 防誤報、`todoruleid` 標「之後該抓到、現在抓不到」、`todook` 標「之後該放過、現在會誤報」。這裡的 `review-fp-` 好例對應 `todook`;已知漏原本只有文字,採用同樣的想法,升級前每項補一支 `known-miss-` 樣本並釘 0 命中(對應 `todoruleid`)。升級門檻用精確度把關也是同類做法:CodeQL 的預設查詢組只收精確度高的查詢,精確度被調低的查詢會移出預設組。來源 https://docs.semgrep.dev/writing-rules/testing-rules ;https://docs.github.com/en/code-security/concepts/code-scanning/codeql/codeql-query-suites
PRIOR-ART: (a2、a3、k1、k3、a4,文件放法與退路)這一組是本 repo 內文件怎麼編排,外部沒有對應的規格;查的是內部既有做法:Kotlin 主型錄把現成工具、資安包與自寫規則的檢查放在同一支檔,範本獨立成 `test-templates.md`、一節一個 `## T<n>`(讀主線 `skills/kotlin-idioms/checks-catalog.md`、`skills/kotlin-idioms/test-templates.md` 與共用自檢的 `template_sections`)。採用:照 Kotlin 併檔與範本獨立;不另開第三種放法。沒有外部來源網址;依據是讀主線那三支檔。
PRIOR-ART: (i1、i6,資安證據閘的登記欄位與重現素材)這一組查的是本工具自己的登記格式,外部沒有規格可查:讀主線 `scripts/lumos` 的 `_SECEV_ITEM_KEYS`、`_SECEV_JUDGMENTS`、`_SECEV_JUDGMENT_FORMATS` 與手冊 `10-資安護欄.md`。採用:不簽「校準樣本有代表性」。沒有外部來源網址;依據是讀主線程式與手冊。
PRIOR-ART: (k2、k4、k5、i3、i4、r1,回退步驟、保留代號、撤除動作、超大檔)這一組是本工具自己的行為與計劃自己的步驟,沒有外部做法可查;全部用複本實跑定(看宣告檔找得到、照舊步驟撤一條自檢照過、簡單抓代號抓不準、70002 行的產生碼檔被擋)。沒有來源網址;依據是 `evidence/r1fold/` 的實跑輸出。

排除(文件寫明會漏、所以不拿來修的做法):用 `lint-check --smoke` 找誰宣告了停放級設定(實跑找不出來);從型錄節首段的文字抓保留代號(實跑抓不準);只在文件寫一句「規則檔不要帶 BOM」(擋不到 `id :`)。

## 重現表

| 編號 | 重現指令或查證方式 | 結果 | 處置 |
|---|---|---|---|
| c1 | 建 net9 小專案,政策建構器 `Build()` 與整個主機啟動各跑 `AllowAnyOrigin()+AllowCredentials()`、`WithOrigins("*")+AllowCredentials()`、`SetIsOriginAllowed(_ => true)+AllowCredentials()`;後者用 curl 帶外站 `Origin`(`c1-cors-dotnet.txt`、`c1-cors-host.txt`) | HIT:前兩種丟 `InvalidOperationException`、主機起不來;第三種回 200 並回送來源與允許憑證 | 折:SGC-10 改規則(複本)、壞例好例重做、自檢重跑 |
| c2 | 開 CA5396、CA5382、CA5383 三頁官方說明讀 Cause;同族再開 CA5390、CA5359、CA3007、CA5404、ASP0001 | HIT:三條都引錯;另掃出 CA5390 與兩處沒依據的 Sonar「會報」 | 折:附錄 F 逐條、附錄 B、C、型錄列、總表規矩 |
| c3 | `ast-grep scan -c sgconfig-unwired.yml` 掃 `app.MapGet("/t", () => 1).WithName("x");` 等(`變形寫法逐條重跑_改規則前.txt`) | HIT:0 命中 | 折:規則檔頭與型錄已知漏、〈實務隱患〉;不擴充規則 |
| c4 | 同上逐條掃:順序反了的兩行、匿名委派、`new(…)`、全名、內插字串、環境變數名、`new RedirectResult`、串接、`lexer.ReadToken()` | HIT:全部跟席位說的一樣(SGC-17 順序反了會命中) | 折:型錄 SGC-17 那句改正;SGC-6、8、13、18 補列 |
| c5 | `ast-grep scan … --format sarif --json`;`… --format sarif --format sarif`;`… --format=sarif`(`c5-format.txt`) | HIT:前兩種結束碼 2;第三種可用 | 折:範圍 8 多兩條斷言、S20 |
| b1 | 在 `rules/` 放帶 BOM 而首行 `id:`、`id :`、空檔、只有註解四種規則檔,各跑共用自檢與 `ast-grep scan -c sgconfig.yml`(`b1-b2-b3-現況.txt`) | HIT:自檢四種都通過;ast-grep 照載前兩種 | 折:範圍 7 改法三、S23;原型實跑(`範圍7原型實跑.txt`) |
| b2 | `--catalog` 指到資料夾、壞掉的符號連結、上層目錄權限 000 的檔,各跑共用自檢(同上輸出檔) | HIT:三種都報「型錄檔不在」 | 折:範圍 7 改法一分三種、S19 |
| b3 | 規則訊息放 55 組跳脫引號跑共用自檢,再用 ast-grep 印實際訊息(同上輸出檔) | HIT:自檢數 122 字、報超過;實印 67 字 | 折:只加一行註解與〈不做〉第 16 條 |
| b4 | 席位列的變形寫法逐條掃(跟 c3、c4 合計 32 種;`變形寫法逐條重跑_改規則前.txt`) | HIT:32 種都跟席位說的一樣 | 折:補進 9 支規則檔頭與型錄;改規則後 50 種再跑一次 |
| b5 | 讀計劃的升級線與 REVISIT:只有「判到幾處、誤報幾成」,沒有任何一句管漏 | HIT | 折:〈不做〉第 17 條、附錄 G 第三道、REVISIT、〈沒檢查的〉 |
| i1 | 讀主線 `scripts/lumos` 的 `_SECEV_ITEM_KEYS`;讀手冊判斷表找 `calibration_representative` | HIT:沒有 `limitations` 鍵 | 折:範圍 5、S17 |
| i2 | 讀計劃:升級前補改壞證據只出現在〈要人裁〉的裁定段,REVISIT 與範圍 6 都沒有 | HIT | 折:REVISIT 2027-03-05、範圍 6 的 RULE 與 WHY、附錄 G |
| i3 | 讀 S5 與 S22 兩條條款的保留集合;讀地基節首段「SGC-4 保留給第 5 層」 | HIT:兩邊不一致,第 5 層落地會誤紅 | 折:共用一個明列常數;不釘 SGC-4 那一句 |
| i4 | 讀撤除條件與所有 REVISIT:2027-06-05 那一條只查接閘級有沒有資安規則,沒有刪除動作 | HIT | 折:REVISIT 2027-06-05 改寫 |
| i5 | 讀附錄 C:沒有「範本沒貼或沒人跑」 | HIT | 折:附錄 C、範圍 3、S16、S24、〈實務隱患〉 |
| i6 | 到暫存區找兩個小專案:authtpl 的來源還在;secrepo 只剩基準檔、沒有版本庫 | HIT:情境分支已經不在 | 折:authtpl 複製進 `authtpl/`、基準檔進 `secrepo-base/`;S9 改寫成重建;`[repro:]` 改指 `repro_semgrep_shape.py.txt` |
| r1 | 臨時專案宣告接閘設定,新增 70002 行的 `src/Api.g.cs`,跑 `lumos lint-new --worktree`(`r1-oversize.txt`) | HIT:blocked「1 支檔太大沒被檢查」 | 折:技能文件補一句、S7 |
| k1 | 讀〈回退〉第一條、範圍 3、〈回退〉「文件」那條與撤除清單 | HIT:說可留、卻整支刪 | 折:〈回退〉整節重寫 |
| k2 | 臨時消費專案宣告 `sgconfig-unwired.yml`:套補丁時 `lint-new --worktree`;退補丁後 `lint-check --smoke` 與 `lint-new`;再跑 `grep -nE 'sgconfig-(unwired|review)\.yml' .lumos/lint.json`(`k2-冒煙找不出宣告停放級.txt`) | HIT:套補丁時擋 3 條;退版後冒煙說健康;`grep` 找得到 | 折:〈回退〉「消費專案」改成看宣告檔;加一條 REVISIT |
| k3 | 讀補丁裡型錄節首段補的那一句,對〈回退〉括號裡的字 | HIT:括號對到地基的句子 | 折:〈回退〉與撤除清單改成引補丁那一句整句 |
| k4 | 複本照〈回退〉字面撤 SGC-8,跑共用自檢,數技能文件的「11 條」(`k4-k6-k5.txt`) | HIT:自檢通過 14 條;4 處舊數字還在 | 折:步驟補成八步;S7 對條數 |
| k5 | 對現行補丁的節首段抓 `SGC-數字`(同上輸出檔) | HIT:得到 4、6、9、16、19、25 | 折:明列常數;附錄 G〈第二批合入步驟〉 |
| k6 | 複本把 SGC-15 搬進 `rules/`、SGC-7 搬進 `rules/` 並改型錄級別、SGC-11 搬進 `rules-review/`,各跑共用自檢(同上輸出檔) | HIT:3 個問題;通過(接閘 2、停放 13);3 個問題 | 折:附錄 G 四道與同步清單;S7 的「全部停放」改成有條件 |
| a1 | 讀共用自檢所有問題的「誰」欄與讀檔失敗的措辭 | HIT:措辭兩種;另找到拿設定檔檔名當「誰」的先例 | 折:措辭統一成「讀不到X(類別名:原因)」;「誰」維持級別目錄加檔名並寫明理由 |
| a2 | 讀 `skills/kotlin-idioms/test-templates.md` 與共用自檢的 `template_problems`、`template_sections` | HIT:Kotlin 是獨立檔、`## T<n>` | 折:範圍 3 改成 `test-templates.md` 的 T1;S24 |
| a3 | 讀 Kotlin 主型錄的「現成規則」欄;複本把〈資安涵蓋〉節併進 C# 型錄後跑三種自檢與 `-k csharp`、`-k t_cs_` 兩個測試子集,跟併檔前比(`併檔試跑.txt`) | HIT:Kotlin 沒有獨立總表;併檔前後自檢與測試結果相同 | 折:範圍 4 改成型錄的一節 |
| a4 | 讀主線 `scripts/lumos` 裡要求有家的副檔名清單;在圖譜找哪一篇的 `about_code` 列了 `commands/` 底下的手冊檔 | HIT:沒有任何一篇列 `10-資安護欄.md`;機械上不要求;同資料夾有別的手冊檔被列的先例 | 折:範圍 6 加進 `Systems/安全證據閘` 的 `about_code` |

## 這一輪做了但不在 27 條裡的

- 整合席在逐項回答裡判「兩支檔並存」,跟架構對齊席 a3 相反;編排者採併。整合席指出的「Kotlin 先例引錯」重現到(那條 WHY 講的是同檔另開節),已改;這一點它沒列成 finding,不佔編號。
- 架構對齊席交編排者的兩點(升級線 10 處對 20 處、Kotlin 改壞證據的 WHY 管不管停放級)不佔編號,留在計劃〈要人裁〉。
- 資源席備註的大檔掃描耗時:併進 REVISIT 2027-03-05 的量測。
