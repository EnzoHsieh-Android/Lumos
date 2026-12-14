---
type: project
status: done
created: 2026-12-11
updated: 2026-12-14
aliases:
  - C# 架構與流程補強調研
  - 契約差異閘與流程證據門檻調研
related:
  - "[[Projects/CSharp後端平移總路線_計劃]]"
  - "[[Projects/CSharp架構守衛_計劃]]"
  - "[[Projects/代碼審鏡頭對照DDIA_調研]]"
tags:
  - type/project
  - status/done
  - scope/guards-gates
summary: |-
  WHY:立案(2026-12-11 使用者:新公司必備技能是微服務、DDD、Clean Architecture、事件驅動,以及分散式交易、補償、對帳;要我們圍繞這些補強 lumos 對 C#/.NET 後端的把關)——五路查證(架構邊界、服務契約、事件驅動、分散式交易與補償、對帳)加八個本機實跑實驗 [出處:2026-12-11 使用者要求與本篇] [因:先查世界與實跑再決定接什麼,不憑印象建]
  WHY:[2026-12-11 本篇調研]建議搭四個機制——①介面契約差異閘(oasdiff 比對建置時產出的 OpenAPI)②流程證據門檻(碰到收發訊息或多步驟跨服務流程就要求附四類測試,不綁訊息框架)③模組邊界守衛加自建基準線(沿用 ArchUnitNET)④對帳不變量性質測試範本(CsCheck)與檢核題 [出處:本篇〈四個機制與不做清單〉] [因:每個機制都有工具在本機實跑過,或有官方原文支撐] [不選:兩階段提交只做檢核題、一交易一聚合不硬擋、貧血模型最多警告、微服務切分對錯不判] [代價:事件格式先不做機械閘,事件 payload 破壞目前沒有機器擋]
  WHY:[2026-12-11 本篇調研]先用編排者建議值的三點標待使用者複核——回應新增欄位不算破壞(要求消費者容忍未知欄位)、回應列舉新增值算破壞(可用 x-extensible-enum 標成可成長)、事件格式先不做機械閘 [出處:使用者 2026-12-11 說「先用你的建議」] [因:使用者沒有逐點裁示,這三點是編排者的建議值不是使用者的決定] [不選:把建議值寫成既定規則]
  FACT:asyncapi diff(@asyncapi/cli 6.3.1)對 payload 欄位的新增、刪除、改型別全部標 unclassified、預設離開碼 0,擋不住事件 payload 破壞;只有 channel 名、operationId、info.version 這類結構改動才判破壞(離開碼 17) [來源:外部] [confirmed:2026-12-11] [recheck:3月] [查:對 AsyncAPI 2.6 與 3.0 各改一個 payload 欄位,看離開碼]
  FACT:MassTransit v9 為商業授權(授權欄位指向 massient.com/license),v8 與更早維持 Apache-2.0;本篇實跑用 8.5.12 [來源:外部] [confirmed:2026-12-11] [recheck:3月] [查:NuGet 的 MassTransit 頁與 nuspec 授權欄位]
  FACT:CsCheck 最新 5.0.2 不支援 net9.0(只支援 net10.0 與 net11.0),net9.0 專案要用 4.x(實跑用 4.9.1) [來源:外部] [confirmed:2026-12-11] [recheck:3月] [查:對 net9.0 專案裝 CsCheck 最新版,看 NU1202]
  PITFALL:ArchUnitNET 的凍結(Freeze)粒度是違規型別,已凍結的型別之後多依賴別的內部型別不會被抓,基準線會讓舊型別變成新違規的藏身處 [出處:2026-12-11 實跑 ArchUnitNET 0.13.5] [根因:凍結檔只記違規的型別全名,不記違規依賴的對象] [repro:凍結既有違規型別後,讓同一型別再多依賴一個 Internal 型別,規則仍綠] [影響:自建基準線的指紋要含來源型別與目標型別]
  PITFALL:用 harness.Consumed 的清單證明「同一訊息送達兩次」會誤判,MassTransit 測試匯流排對同一 MessageId 只算一筆,但消費者實際被呼叫兩次 [出處:2026-12-11 實跑 MassTransit 8.5.12] [根因:Consumed 清單以 MessageId 去重] [repro:同一 MessageId 發兩次,Consumed 計數為 1、消費者自己的計數為 2] [修法:在消費者或其假依賴裡自己計呼叫次數]
  PITFALL:Homebrew 裝的 dotnet@9 缺 ASP.NET 共用框架的 dll,建置時產 OpenAPI 文件會失敗(離開碼 140),啟動 ASP.NET 組件的測試大機率同樣失敗 [出處:2026-12-11 實跑建置時產文件] [根因:共用框架的 deps.json 列了 Microsoft.Extensions.Diagnostics.HealthChecks.Abstractions.dll 但資料夾沒有] [repro:在 Homebrew dotnet@9 9.0.117 上對 webapi 範本開 OpenApiGenerateDocuments 後 dotnet build] [影響:取證要偵測環境壞掉並標未取證,不能當通過]
  PITFALL:「借貸和為零」這條性質抓不到重送多記一筆,因為重複入帳仍成對、和仍為零 [出處:2026-12-11 實跑 CsCheck 4.9.1] [根因:該性質只看每筆交易內部平衡,不看同一冪等鍵出現幾次] [repro:在實驗帳本植入重送多記一筆的錯再跑性質測試——借貸和為零那條照綠,重送不變與模型比對兩條翻紅] [修法:另寫冪等重送性質與模型式性質]
  PRIOR-ART:oasdiff(OpenAPI 破壞性比對)、Microsoft.Extensions.ApiDescription.Server(建置時產文件)、ArchUnitNET(含 Freeze 與 Slices)、CsCheck(性質與模型式測試)、Polly 與 Microsoft.Extensions.Http.Resilience(故障注入與重試)、MassTransit 測試匯流排與 PactNet(只當測試手段,不綁定);理論面 Garcia-Molina 1987 Sagas、Helland 2007、Microsoft 與 Google 的 API 相容指引
  RETIRE-IF:使用者確認不再以 C#/.NET 後端為主要工作語言,或四個機制裡任一個上線後連續八週零觸發,該機制就停止擴充只維持不壞
  REVISIT:2026-12-25 使用者複核本篇〈待使用者複核〉三點並裁定;沒裁定就把三點維持標成建議值,不寫進任何規則
  SEE:[[Projects/CSharp介面契約差異閘_計劃]] [[Projects/CSharp流程證據門檻_計劃]] [[Projects/CSharp模組邊界守衛_計劃]] [[Projects/CSharp對帳不變量範本_計劃]]
---
# CSharp架構與流程補強_調研

> 白話:使用者要在新公司寫 C# 微服務後端,我們要替「模組邊界、服務間契約、事件驅動、多步驟流程的補償、對帳」這幾件事補上機器把關。先問世界有沒有現成工具、再在本機把工具真的跑過一次,才決定接什麼。**結論:四個機制,每個都有跑過的工具或官方原文撐著;有幾件事明確不做;有三個價值判斷是我的建議值,等使用者看過才算數。**

## 起因與現況缺口

- 起因:使用者提到新公司的必備技能是微服務、DDD、Clean Architecture、事件驅動,以及分散式交易、補償、對帳,要我們圍繞這些補強對 C#/.NET 後端的把關。(這是交辦時轉述的歸納,不是逐字引句;使用者 2026-12-04 貼過的職缺技能清單原話在 [[Projects/CSharp後端平移總路線_計劃]]。)
- 現況缺口(2026-12-11;先用圖譜搜尋與讀既有計劃判讀,同日另派一位沒看過結論的調查員只拿原始問題翻程式與技能文件核對過一次,下面是核對後的版本;仍以程式碼為準):
  - 服務間契約:**沒有**。程式、技能文件與系統筆記都沒有呼叫或接上 oasdiff、buf、asyncapi、pact 這類工具;只有舊調研提過名字。C# 檢查清單的資安涵蓋段還寫明 gRPC 沒測。
  - 架構邊界:已有 C# 架構範本([[Projects/CSharp架構守衛_計劃]]),產出 ArchUnitNET 測試,粒度固定是 Domain、Application、Infrastructure、Api 四層;其中已有三條管交易與訊息的規則(例:應用層不直接發訊息、事件先進 outbox)。漸進採用已有一種做法:舊檔清單(逐檔記、清單上的檔照舊審、刪掉一行就畢業),**不是**以違規為單位的基準線。缺的是「模組(限界上下文)之間只准碰對方公開契約」這一層;基準線要不要另做,設計時要先跟既有的舊檔清單比,不要建第二套。
  - 事件驅動、分散式交易與補償:C# 檢查清單的情境決策表已有 outbox、補償、冪等鍵、佇列確認、不冪等的外呼不重試這幾列,但檔內寫明這一版不接閘、沒有觸發字;計劃筆記層有靠文字觸發的提問(重送怎麼處理、中途失敗資料停在哪、金流的冪等與補償),只問計劃、不看程式改動。缺的是「程式改動碰到收發訊息或多步驟流程時,要求附哪幾類測試」的門檻;設計時優先把既有那幾列接上電,不另開一張表。
  - 對帳:**沒有**業務對帳的檢查或範本。只有金額捨入模式的選擇點(換一種捨入看測試會不會紅)與金額分攤尾差的參考列;性質測試只在 Android 的測試品質標準裡是選配,C# 沒有範本。(2026-12-14 起範本與兩題由 [[Projects/CSharp對帳不變量範本_計劃]] 補上)

## 一、架構邊界(DDD、Clean Architecture、限界上下文)

**結論**:模組邊界用「Contracts 命名空間加專案參考加架構測試」三層守;架構測試沿用 ArchUnitNET,舊專案漸進採用靠自建基準線(不靠 ArchUnitNET 原生的 Freeze)。

接什麼與理由:
- 接 ArchUnitNET(Apache-2.0,0.13.5,2026-10-26 發行,仍活躍):有 Slices(含 BeFreeOfCycles)、Freeze、PlantUML 規則;`dotnet test` 就能跑,不需要 Docker。
- 接「模組 X 的型別只可相依模組 Y 的 Contracts 命名空間」這種自訂規則(借 Spring Modulith verify() 與 ArchGuard 的規則形狀,不用其套件)。
- 接自建基準線:違規指紋 = 規則編號 + 來源型別全名 + 目標型別全名(不含行號);基準線檔入版控;推送閘只對新增違規失敗;已修掉但還留在基準線的條目要求收縮;更新基準線走人工核可。
- 一交易只改一聚合:只做靜態近似(聚合根不得持有他聚合根型別的欄位,借 jMolecules 的規則形狀),**不硬擋**,因為提出者 Vernon 自己留了例外。
- 貧血模型:最多輕量啟發式加警告加基準線,不硬擋,不宣稱準確率。

不接什麼與理由:
- NetArchTest 原版(最後發行 2021-05-23)與 eNhancedEdition(單人維護、沒看到 cycles 與基準線):能力不如 ArchUnitNET。
- ArchGuard.Net(2026-07 才出、207 下載、4 stars):來頭太新,只借它的基準線指紋設計。
- NsDepCop(GPL-2.0,編譯期分析器要加進使用者專案):授權是否衝突要人裁。
- Designite(Windows、授權不明、映像兩年未更新)、MSANose 類微服務偵測(研究原型):不接。
- BannedApiAnalyzers:列選配(要改使用者專案的 csproj)。

已知限制(會漏會誤判):
- 全部是靜態型別與命名空間相依:反射、DI 以字串註冊、動態 SQL、**跨模組直連同一張資料庫表**都守不到;沒查到任何現成工具守資料層。
- Contracts 命名空間只是命名慣例:Contracts 若暴露領域實體,規則照過,需另加「Contracts 不得參考 Domain 內部型別」(這是我的推論,不是文獻)。
- InternalsVisibleTo 是後門,要另寫規則禁止。
- 實跑發現(詳見〈實跑印證〉):`ResideInNamespace` 是精確比對;Slices 以葉命名空間為單位切、切不出「Orders」「Billing」這種模組級;凍結粒度是型別。

| 來源 | 網址 | 取得方式 |
|---|---|---|
| ArchUnitNET README 與授權(Apache-2.0) | https://github.com/TNG/ArchUnitNET | 直讀原文 |
| ArchUnitNET 發行與 repo 狀態(0.13.5,2026-10-26;最後 push 2026-12-10) | https://api.github.com/repos/TNG/ArchUnitNET/releases?per_page=5 | 直讀(GitHub API 回應) |
| ArchUnitNET NuGet(下載 13.0M) | https://www.nuget.org/packages/TngTech.ArchUnitNET | 直讀 |
| ArchUnitNET Freeze 原始碼(無官方文件) | https://raw.githubusercontent.com/TNG/ArchUnitNET/main/ArchUnitNET/Fluent/Freeze/FreezingArchRule.cs | 工具摘要(WebFetch 小模型摘要) |
| ArchUnitNET 官方使用者指南(3.6 節 Slices 範例) | https://archunitnet.readthedocs.io/en/stable/guide/ | 直讀 |
| NetArchTest 原版(MIT,1.3.2,2021-05-23) | https://github.com/BenMorris/NetArchTest | 直讀(GitHub API) |
| NetArchTest.eNhancedEdition(1.4.5,2025-06-04;cycles 與基準線「未提及」) | https://github.com/NeVeSpl/NetArchTest.eNhancedEdition | 工具摘要 |
| Milan Jovanović 模組化單體文章(旁證) | https://milanjovanovic.tech/blog/build-modular-monolith-dotnet-step-by-step.md | 直讀 |
| kgrzybek/modular-monolith-with-ddd(MIT,旁證) | https://github.com/kgrzybek/modular-monolith-with-ddd | 直讀 |
| ArchGuard.Net(MIT,1.0.0,2026-07-06;可信度低) | https://www.nuget.org/packages/ArchGuard.Net 與 https://www.c-sharpcorner.com/article/architecture-testing-a-net-10-modular-monolith-with-archguard-net | 直讀(作者自述文章) |
| NsDepCop(GPL-2.0) | https://github.com/realvizu/NsDepCop | 直讀 |
| BannedApiAnalyzers 說明(授權與診斷代碼沒查到) | https://github.com/dotnet/roslyn-analyzers/blob/main/src/Microsoft.CodeAnalysis.BannedApiAnalyzers/BannedApiAnalyzers.Help.md | 直讀 |
| Spring Modulith verify() 與模組定義 | https://docs.spring.io/spring-modulith/reference/verification.html | 直讀 |
| Java ArchUnit 使用者指南(Freezing、slices) | https://www.archunit.org/userguide/html/000_Index.html | 直讀(授權沒查到) |
| Packwerk README 與 USAGE(MIT) | https://raw.githubusercontent.com/Shopify/packwerk/main/README.md | 直讀 |
| PHPStan baseline(授權沒查) | https://phpstan.org/user-guide/baseline | 直讀 |
| Vernon《Effective Aggregate Design》Part II | https://www.dddcommunity.org/wp-content/uploads/files/pdf_articles/Vernon_2011_2.pdf | 直讀原文(PDF 抽字) |
| jMolecules ArchUnit 規則(Apache-2.0) | https://raw.githubusercontent.com/xmolecules/jmolecules-integrations/main/jmolecules-archunit/src/main/java/org/jmolecules/archunit/JMoleculesDddRules.java | 直讀原始碼 |
| Designite C# Docker 映像 | https://hub.docker.com/r/designite/designite-cs | 工具摘要(授權沒查到) |
| 貧血模型啟發式工具(cha-cli、ESLint 規則) | https://docs.rs/crate/cha-cli/1.9.0/source/src/anemic_domain/mod.rs | 僅搜尋摘要 |
| MSANose、Cerny tertiary study | https://par.nsf.gov/biblio/10203757 | 僅搜尋摘要 |
| Truffer 2015 碩士論文(架構不變量與持續整合) | https://scg.unibe.ch/archive/masters/Truf15a.pdf | 直讀原文(只讀摘要與前段,ILIAS 量化章節沒讀) |
| Caracciolo 等(自動一致性監控的產業採用;年份 2016 只是檔名推測,未證實) | https://scg.unibe.ch/archive/papers/Cara16a.pdf | 直讀原文(前三頁) |
| Li 等 2022 架構侵蝕 mapping study(arXiv 2112.10934) | https://arxiv.org/abs/2112.10934 | 直讀原文 |
| Ford 等《Building Evolutionary Architectures》fitness function 定義 | https://oreilly.com/library/view/building-evolutionary-architectures/9781491986356/ch02.html | 僅搜尋摘要(第二版頁 403,未自行打開) |
| Knodel 等 2008(六成數字,**未驗證,不得引用**) | https://publica.fraunhofer.de/handle/publica/359224 | 僅搜尋摘要 |
| Ali 等 2018 架構一致性實務(19 位工程師訪談) | https://link.springer.com/article/10.1007/s10664-017-9515-3 | 僅搜尋摘要 |
| Microsoft Learn internal 關鍵字與 friend assemblies | https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/keywords/internal | 直讀 |

沒查到:ArchUnitNET 凍結的違規識別字串是否含行號、.NET 端有無 refreeze 類開關(實跑只確認粒度是型別);Deptrac 與 import-linter 的基準線文件(頁面 404)。

## 二、服務契約(HTTP 與 gRPC 破壞性比對、事件格式)

**結論**:HTTP 契約用「建置時產出 OpenAPI 文件,再用 oasdiff 與主線比對」當差異閘;gRPC 專案用 buf breaking;事件格式先不做機械閘。

接什麼與理由:
- oasdiff(Apache-2.0,單一 Go 執行檔,v1.43.0,2026-12-10):有離開碼、有 JSON 輸出、支援 OpenAPI 3.1、可直接比 git 版本(例如 origin/main:openapi.json),實跑 0.07 秒。`--fail-on ERR` 離開碼 1;載入失敗 102、旗標錯 101、glob 無檔 103。
- 建置時產文件:.NET 9 起用 Microsoft.Extensions.ApiDescription.Server 加 OpenApiGenerateDocuments,`dotnet build` 就寫出 JSON(不開 HTTP 埠,但會執行應用程式啟動碼,啟動碼要能在沒有資料庫與外部設定的環境跑完)。仍用 Swashbuckle 的舊專案用 `swagger tofile`(v11 起不支援 .NET 8 與 9)。
- buf breaking(Apache-2.0,v1.76.0):gRPC 專案用,WIRE_JSON 當最低門檻;離開碼官方頁沒寫,上線前要實測。
- 破壞性定義自己寫明:Microsoft 指引要求服務必須明定,Google AIP-180 本身說明同一團隊內部呼叫的 API 可以放寬。骨架用 AIP-180,加上「服務必須自行明定」。(三個價值判斷見〈待使用者複核〉。)
- 版本機制可用 Asp.Versioning(MIT,仍維護);它是執行期套件,不是閘。

不接什麼與理由:
- openapi-diff(OpenAPITools,只宣稱 3.0、要 Java)、Optic(已封存)、Azure oad(README 稱 2026-07-01 退役):不接。
- 事件格式機械閘:實跑證明 asyncapi diff 對 payload 破壞全標 unclassified,見〈實跑印證〉;從 .NET 程式產 AsyncAPI 的第三方工具(Saunter 0.13.0 停在 2024、ConcordIO 0.8.x 小專案)都不成熟,不為閘引入。有 Kafka 與 Schema Registry 的專案,直接用 registry 的相容模式(預設 BACKWARD)當事實來源。
- Verify(快照測試):2026-09-01 後發行的版本對營利組織收維護費(少於 40 人 5 美元每月起),與「偏好免費」衝突,先不預設採用,改用純 xUnit 比對 JSON 檔。
- PactNet(消費端驅動契約測試):實跑可用且不需 Broker,但官方自述不適合「對方團隊不用 Pact」「消費者無法個別辨識」的情境;列進階選配,不進預設閘。雙向契約要 PactFlow(Starter 限 2 個整合)。
- Microcks、getsentry/json-schema-diff(自稱 best-effort)、NSwag(是否免啟動服務沒查證):不接。

已知限制(會漏會誤判):
- 兩條官方產文件路線都要執行啟動碼;程式沒標註的回應型別(例如 minimal API 回 IResult 沒有 Produces)會讓文件不完整(我的推論)。
- oasdiff 只看契約形狀,語意(單位、業務意義、必填變選填的方向)完全看不到;官方 Known Limitations 另列:不檢查以 content 取代 schema 的請求參數、callback、回應標頭物件的屬性;3.1 的 unevaluatedProperties 與 patternProperties 有差異。
- 語意改動沒有工具能抓,只能放人工裁決層:用 `--severity-levels` 把列舉新增值這類升為錯誤,並要求在圖譜寫理由。
- 建置時只能產 JSON,不能產 YAML。

| 來源 | 網址 | 取得方式 |
|---|---|---|
| oasdiff repo 與授權(Apache-2.0)、發行 v1.43.0 | https://api.github.com/repos/oasdiff/oasdiff/releases/latest | 直讀 |
| oasdiff 文件:破壞性與離開碼 | https://raw.githubusercontent.com/oasdiff/oasdiff/main/docs/BREAKING-CHANGES.md | 直讀 |
| oasdiff 文件:離開碼 102 等 | https://raw.githubusercontent.com/oasdiff/oasdiff/main/docs/ERRORS.md | 直讀 |
| oasdiff 文件:什麼算破壞 | https://raw.githubusercontent.com/oasdiff/oasdiff/main/docs/WHAT-IS-BREAKING.md | 直讀 |
| oasdiff 文件:x-extensible-enum | https://raw.githubusercontent.com/oasdiff/oasdiff/main/docs/EXTENSIBLE-ENUM.md | 直讀 |
| oasdiff 文件:輸出格式、OpenAPI 3.1、已知限制 | https://raw.githubusercontent.com/oasdiff/oasdiff/main/docs/README.md | 直讀 |
| oasdiff 本機實跑(v1.43.0,release 二進位,未驗簽章) | (本機實跑,見〈實跑印證〉E1) | 實跑 |
| .NET OpenAPI 建置時產文件(Microsoft Learn,頁面標 2026-12-03) | https://learn.microsoft.com/en-us/aspnet/core/fundamentals/openapi/aspnetcore-openapi?view=aspnetcore-10.0 | 直讀 |
| Swashbuckle CLI 文件與發行(MIT,v11.0.1,2026-11-12) | https://raw.githubusercontent.com/domaindrivendev/Swashbuckle.AspNetCore/master/docs/configure-and-customize-cli.md | 直讀 |
| NSwag(MIT,v14.8.0,2026-11-11) | https://raw.githubusercontent.com/RicoSuter/NSwag/master/README.md | 直讀(只讀功能清單) |
| openapi-diff(Apache-2.0,2.1.7,2026-01-26) | https://raw.githubusercontent.com/OpenAPITools/openapi-diff/master/README.md | 直讀 |
| Optic(已封存) | https://api.github.com/repos/opticdev/optic | 直讀 |
| Azure openapi-diff(oad,已退役) | https://raw.githubusercontent.com/Azure/openapi-diff/main/README.md | 直讀 |
| Buf 規則分類與用法(Apache-2.0,v1.76.0,2026-12-03) | https://buf.build/docs/breaking/rules/ | 直讀(離開碼沒查到) |
| Microsoft gRPC 版本管理(三類相容) | https://learn.microsoft.com/en-us/aspnet/core/grpc/versioning?view=aspnetcore-10.0 | 直讀 |
| @asyncapi/diff(Apache-2.0,0.5.0,2024-12-15)與分類標準 | https://raw.githubusercontent.com/asyncapi/diff/master/README.md | 直讀 |
| AsyncAPI CLI(6.3.1,2026-11-16)diff 原始碼 | https://raw.githubusercontent.com/asyncapi/cli/master/src/apps/cli/commands/diff.ts | 直讀 |
| Saunter(0.13.0,2024)、ConcordIO.AsyncApi.Server(0.8.7,2026-02-21,MIT) | https://www.nuget.org/packages/ConcordIO.AsyncApi.Server | 直讀 |
| Neuroglia、Bielu.AspNetCore.AsyncApi、jsoncompat | (只有搜尋結果) | 僅搜尋摘要 |
| Confluent Schema Registry 相容模式(授權沒查證) | https://docs.confluent.io/platform/current/schema-registry/fundamentals/schema-evolution.html | 直讀 |
| PactNet(MIT,5.1.0,2026-12-02)訊息契約文件 | https://raw.githubusercontent.com/pact-foundation/pact-net/master/docs/messaging-pacts.md | 直讀 |
| Pact 官方「不適合」情境 | https://docs.pact.io/getting_started/what_is_pact_good_for | 直讀 |
| PactFlow 價格頁(日期不明,價格可能變動) | https://pactflow.io/pricing/ | 直讀 |
| Verify(33.9.0,2026-12-06)與維護費條款 | https://raw.githubusercontent.com/VerifyTests/Verify/main/readme.md | 直讀 |
| Microcks(Apache-2.0,1.16.0) | https://microcks.io/documentation/explanations/conformance-testing/ | 直讀 |
| Microsoft REST API Guidelines §12.3(deprecated 檔) | https://raw.githubusercontent.com/microsoft/api-guidelines/vNext/graph/Guidelines-deprecated.md | 直讀 |
| Microsoft Graph 指引 | https://raw.githubusercontent.com/microsoft/api-guidelines/vNext/graph/GuidelinesGraph.md | 直讀 |
| Azure REST API 指引 | https://github.com/microsoft/api-guidelines/blob/vNext/azure/Guidelines.md | 直讀 |
| Google AIP-180 | https://raw.githubusercontent.com/aip-dev/google.aip.dev/master/aip/general/0180.md | 直讀 |
| Stripe API 版本策略 | https://docs.stripe.com/api/versioning | 直讀(逐字程度需對原文複核;舊部落格 https://stripe.com/blog/api-versioning 為工具摘要) |
| Asp.Versioning(MIT) | https://raw.githubusercontent.com/dotnet/aspnet-api-versioning/main/README.md | 直讀 |
| Serbout 與 Pautasso,ICWE 2024(3,075 個 Web API) | https://design.inf.usi.ch/sites/default/files/biblio/apiace-icwe2024.pdf | 直讀原文(PDF 抽字;DOI 未驗證) |
| Ayas 等,SEAA 2022(消費端驅動契約測試實證) | https://research.chalmers.se/en/publication/534630 | 直讀(只有摘要) |
| Schwarz 等,STVR(契約測試與語法互通) | https://oss.cs.fau.de/2025/08/01/research-paper-ensuring-syntactic-interoperability-using-consumer-driven-contract-testing/ | 工具摘要(全文 403,只讀到摘要層級) |

沒查到:oasdiff 檢查項總數、不帶 `--fail-on` 時 breaking 的離開碼;Buf 與 openapi-diff 的離開碼數值;Schema Registry 授權條款;Azure Breaking Changes Policy 第 5 節完整表;錄製樣本回放類工具;MassTransit 官方是否有 AsyncAPI 匯出(只有搜尋層證據顯示沒有)。

## 三、事件驅動(訊息可靠性、outbox 與 inbox、冪等)

**結論**:證據門檻以「語意」為主,不綁訊息框架;所有官方措辭都是 at-least-once 加去重或冪等,**規則文字不寫 exactly-once**。

接什麼與理由:
- 偵測「碰到訊息」的觸發符號:MassTransit、Wolverine、CAP、NServiceBus、Rebus、Brighter、裸 RabbitMQ.Client 都列為觸發;框架只當適配器。
- 證據斷言寫成「同一則訊息(同 MessageId)送兩次,**業務副作用**只發生一次」,不是「框架有開 outbox」。光看有沒有註冊 outbox 不算證據。
- 證據手段以進程內為主(不需 Docker):MassTransit 測試匯流排(in-memory)、Wolverine tracked session、NServiceBus.Testing、Rebus FakeBus,或手寫「同 MessageId 兩次」的測試。真中介軟體(Testcontainers 的 RabbitMq、Redis、Kafka 模組,MIT,需要 Docker 相容執行環境)列選配、CI 才跑;Docker 不可用要標「未取證」,不能當通過。
- 靜態規則可查(比行為測試便宜):RabbitMQ.Client 的 `autoAck: true`(官方稱不安全)、是否開 publisher confirms、佇列宣告有沒有 DLX 與 delivery-limit。
- 冪等測試涵蓋三種:同 ID 同內容(副作用一次)、同 ID 不同內容(Stripe 與 AWS 式回錯誤或明確策略)、去重保存期限過後的行為(進階項,多數團隊沒寫)。
- 把「同一訊息送兩次」寫成工具鏈自己提供的測試範本;「對調順序」只對聲稱順序敏感的消費者要求。
- 授權成本:工具鏈**不綁 MassTransit**(v9 商業授權、v8 Apache-2.0;旁證稱 v8 安全修補維護到 2026 年內,官方日期沒查到)。

不接什麼與理由:
- Coyote(.NET 併發測試):最新 1.7.11 停在 2024-03、net10 疑慮,且它不會替你產生 broker 重複投遞;列選配。
- Redis Pub/Sub 當事件:官方寫 at-most-once,訊息可能永遠丟失,規則直接標高風險;要可靠用 Streams(consumer group 加待處理清單)。分散式鎖(Redlock)只當效率優化,正確性靠資料庫條件更新或版本號(fencing 的精神)。
- 沒找到能「對每個消費者自動做送兩次與對調順序」的現成通用工具,所以走手寫範本。

已知限制(會漏會誤判):
- 測試匯流排與 FakeBus 驗的是處理邏輯與路由,**不驗 broker 語意**(重投遞旗標、順序、DLX);in-memory 傳輸不會自己產生重複投遞。
- harness 預設沒有 inbox,測的是「消費者自己冪等」;若業務靠框架 inbox,要用該框架的 EF 記憶體或 SQLite 測 inbox 設定,否則測試綠不代表上線有去重(我的推論,未驗)。
- 去重不等於副作用只一次:handler 內的外部副作用(寄信、HTTP 呼叫)不在交易內,NServiceBus 官方自己承認。
- 「跑一次多久」沒有官方數字;Testcontainers、Aspire 的 CI 成本沒查到。

| 來源 | 網址 | 取得方式 |
|---|---|---|
| MassTransit NuGet 與授權(9.3.0,2026-11-18;商業) | https://www.nuget.org/packages/MassTransit | 直讀 |
| MassTransit v9 授權合約(v8 以前維持開源) | https://massient.com/license | 直讀(合約沒有價格數字) |
| MassTransit 8.5.0 NuGet(Apache-2.0,2025-06-20) | https://www.nuget.org/packages/MassTransit/8.5.0 | 直讀(版本表被截斷,不能確定之後沒有 8.5.x) |
| MassTransit v9 公告(原文沒讀到,只得一句) | https://masstransit.io/introduction/v9-announcement | 直讀(轉址後僅一句) |
| 公告時程與目標價的旁證(目標價非最終價) | https://milanjovanovic.tech/blog/mediatr-and-masstransit-going-commercial-what-this-means-for-you.md | 僅旁證(部落格,2025-04-05) |
| MediatR 與 AutoMapper 商業化(Jimmy Bogard,2025-07-02;社群版年營收未滿 500 萬美元) | https://www.jimmybogard.com/automapper-and-mediatr-commercial-editions-launch-today/ | 直讀 |
| NServiceBus 授權(開發免費、正式環境按端點) | https://particular.net/licensing | 工具摘要 |
| Wolverine(MIT,6.68.2,2026-12-10) | https://github.com/JasperFx/wolverine | 直讀 |
| CAP(MIT,10.1.0)、Rebus(MIT,8.11.0)、Brighter(MIT,10.8.2) | https://github.com/dotnetcore/CAP | 直讀 |
| RabbitMQ.Client(MPL-2.0 與 Apache-2.0 雙授權,7.3.0) | https://github.com/rabbitmq/rabbitmq-dotnet-client | 直讀 |
| MassTransit outbox 與 inbox 文件(DuplicateDetectionWindow 預設值沒寫) | https://masstransit.massient.com/documentation/configuration/middleware/outbox | 直讀 |
| Wolverine 持久化(「still at-least-once」) | https://wolverinefx.net/guide/durability/ | 直讀 |
| CAP 冪等(「strict idempotency cannot be guaranteed」) | https://cap.dotnetcore.xyz/user-guide/en/cap/idempotence/ | 直讀 |
| NServiceBus Outbox(「processed once and only once」但附多條不適用) | https://docs.particular.net/nservicebus/outbox/ | 直讀 |
| microservices.io Transactional Outbox 與 Idempotent Consumer | https://microservices.io/patterns/data/transactional-outbox.html | 直讀 |
| MassTransit 測試(測試匯流排,v9 時代站台) | https://masstransit.massient.com/documentation/concepts/testing | 直讀 |
| Wolverine 測試 | https://wolverinefx.net/guide/testing.html | 直讀(後段約 1.5 萬字沒讀) |
| NServiceBus.Testing | https://docs.particular.net/nservicebus/testing/ | 直讀 |
| Rebus 單元測試 | https://github.com/rebus-org/Rebus/wiki/Unit-testing | 直讀 |
| Testcontainers for .NET 與 RabbitMq 模組(MIT,4.17.0) | https://dotnet.testcontainers.org/modules/rabbitmq/ | 直讀(Kafka 模組文件頁 404) |
| Aspire 測試(Docker 需求頁面沒寫) | https://aspire.dev/testing/overview/ | 直讀 |
| Enterprise Integration Patterns:Idempotent Receiver | https://www.enterpriseintegrationpatterns.com/patterns/messaging/IdempotentReceiver.html | 直讀 |
| IETF Idempotency-Key 標頭草案(-09,2026-11-21,非 RFC) | https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/ | 直讀 |
| Stripe 冪等請求 | https://docs.stripe.com/api/idempotent_requests | 直讀 |
| AWS Builders' Library:冪等 API | https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/ | 直讀 |
| RabbitMQ 確認機制、順序、DLX、quorum 佇列 | https://www.rabbitmq.com/docs/confirms | 直讀 |
| Redis Pub/Sub(at-most-once) | https://redis.io/docs/latest/develop/pubsub/ | 直讀 |
| Redis Streams、XAUTOCLAIM | https://redis.io/docs/latest/commands/xautoclaim/ | 直讀(主章節全文沒讀) |
| Redlock 官方頁、Kleppmann 批評、antirez 回應 | https://redis.io/docs/latest/develop/clients/patterns/distributed-locks/ | 直讀 |
| Jepsen RabbitMQ(2014,舊版,不能直接套用現行 quorum 佇列) | https://aphyr.com/posts/315-jepsen-rabbitmq | 直讀 |
| Coyote(1.7.11,2024-03;授權與維護狀態沒查到) | https://microsoft.github.io/coyote/ | 直讀 |
| 手寫消費者重複投遞測試指南(DZone、oneuptime) | (只有搜尋結果) | 僅搜尋摘要 |

沒查到:MassTransit v8 維護截止的官方日期與 v9 最終價;v8 harness 與 v9 文件的差異;Rebus 與 Brighter 的 outbox 與 inbox 官方語意;專門量化事件驅動「重複、亂序、遺失」缺陷比例的研究。

## 四、分散式交易、saga 與補償

**結論**:不選兩階段提交,只做檢核題;多步驟跨服務流程要求附四類測試(同訊息兩次、每一步各失敗一次、補償重跑、逾時但對方其實成功)。

接什麼與理由:
- 原典支撐:Garcia-Molina 與 Salem 1987 定義補償是「語意上的抵銷」而非還原快照;原論文基本模型假設補償只會遇到系統失敗,第 6 節才承認補償可能卡死,出路是備用補償或人工介入。Microsoft 與 Temporal 把這弱點翻成同一句:補償必須冪等、可續做、標出不可逆的樞紐步驟。
- 補償順序措辭:Garcia-Molina 是嚴格倒序,Microsoft 的補償頁寫「不一定嚴格倒序」,所以題目寫「依相依關係的順序,通常倒序」,不把嚴格倒序寫成唯一正確。
- 識別有補償語意的程式碼線索:MassTransit 的 IActivity 與 MassTransitStateMachine、Wolverine Saga、Temporal 的 Workflow 加補償清單、Durable 的 CallActivityAsync、手寫的 Compensate/Undo/Rollback 命名。治理工具不替專案選框架。
- 證據門檻的最小形式:測試能對應「N 個步驟乘至少一次失敗注入」,至少一個「步驟成功但回應逾時」案例、一個「補償重跑兩次」案例;取證可看 `dotnet test` 輸出中該類測試案例數不少於步驟數,並做變異驗證(拿掉某一步的補償,測試必須變紅)。
- 逾時當第三種結果(成功、失敗、未知):AWS 與 Stripe 都寫逾時不代表對方沒做,處理是同鍵同參數的冪等重試、查詢對方狀態、最後以對帳兜底。
- 重試規則:`AddStandardResilienceHandler` 預設對**所有** HTTP 方法重試(含 POST),要用 `DisableForUnsafeHttpMethods()` 才對 POST、PATCH、PUT、DELETE 關重試;預設值為總逾時 30 秒、重試 3 次指數退避含抖動延遲 2 秒、斷路 10%/最低吞吐 100/取樣 30 秒/中斷 5 秒、單次逾時 10 秒。可機器檢查「用標準處理器卻沒關寫入重試」,誤報可能高,先當警示。
- 最有價值又沒有現成分析器的一條:`new TransactionScope(...)` 在含 await 的方法裡沒帶 `TransactionScopeAsyncFlowOption.Enabled`(預設是 Suppress)。判準簡單:建構子參數沒出現該選項且所在方法為 async。
- 測試手段:Polly v8 混沌策略(BSD-3-Clause,可程序內)、MassTransit 測試匯流排、Durable Task 的 InProcessTestHost(MIT,預覽版)。

不接什麼與理由:
- 兩階段提交與 MSDTC:`TransactionScope` 開第二個持久資源連線就升級成分散式交易;.NET 7 起升級要手動開 `ImplicitDistributedTransactions`,且該屬性 setter 只標 Windows,非 Windows 上跨資源升級必然 NotSupportedException(後半句是我由兩句官方文字推出,不是某頁直述)。只做檢核題第一題。
- Temporal(要下載真伺服器子行程)、Dapr(要 sidecar)、DTM(要伺服器)、NServiceBus saga(商業):只識別,不當預設手段;允許「CI 才跑」。
- Durable Task Framework Emulator:標「Not actively maintained」,不建議新依賴。
- 自動為 N 步驟流程產生「第 k 步失敗」案例的工具:沒找到,只有手寫參數化做法。

已知限制(會漏會誤判):
- 這些都是設計原則,沒有機器可驗的判準;證據門檻只能檢查「有沒有這類測試、跑了幾個案例」,不能檢查斷言夠不夠。
- fail-at-k 只覆蓋單點失敗;兩步同時失敗、補償途中再失敗、重複投遞、亂序要額外案例。
- Polly 混沌策略預設隨機注入(InjectionRate 預設 0.001),決定性的第 k 步失敗要自己控制 generator;注入點在 HttpClient 與委派層,不是資料庫提交層。
- TransactionScope 升級是執行期行為,靜態分析只抓得到「同一 scope 內兩個 Open()」這類近似模式,抓不到 EF Core 內部連線。
- 沒有現成分析器:只查了 Meziantou.Analyzer 規則表(245 條)與 Microsoft CA 品質規則索引,沒查 SonarAnalyzer、Roslynator 等;所以「沒有任何分析器」是「查過的幾個沒有」。
- 「new HttpClient() 沒設逾時」同樣沒找到現成分析器;HttpClient 預設逾時 100 秒。

| 來源 | 網址 | 取得方式 |
|---|---|---|
| Garcia-Molina 與 Salem,Sagas,Princeton TR-070-87,1987-01-07 | https://www.cs.princeton.edu/techreports/1987/070.pdf | 直讀原文(掃描檔轉圖片手抄,個別標點可能有誤差) |
| Helland,Life beyond Distributed Transactions,CIDR 2007 | https://ics.uci.edu/~cs223/papers/cidr07p15 | 直讀原文(PDF 抽字) |
| Richardson QCon SF 2017 投影片(compensatable、pivot、retriable 三分類只在此取得) | https://archive.qconsf.com/system/files/presentation-slides/dataconsistencyinmicroserviceusingsagasqconsf2017-1711151847291.pdf | 直讀原文(PDF 抽字;書與 microservices.io 頁面都沒有這三詞) |
| microservices.io Saga | https://microservices.io/patterns/data/saga.html | 工具摘要 |
| Azure Architecture Center:Saga(2026-11-30 更新) | https://learn.microsoft.com/en-us/azure/architecture/patterns/saga | 直讀 |
| Azure Architecture Center:Compensating Transaction(2026-11-24 更新) | https://learn.microsoft.com/en-us/azure/architecture/patterns/compensating-transaction | 直讀 |
| .NET Framework 交易升級條件(現代 .NET 版同內容頁沒找到,未獨立驗證) | https://learn.microsoft.com/en-us/dotnet/framework/data/transactions/transaction-management-escalation | 直讀 |
| TransactionManager.ImplicitDistributedTransactions | https://learn.microsoft.com/en-us/dotnet/api/system.transactions.transactionmanager.implicitdistributedtransactions | 直讀 |
| TransactionScopeAsyncFlowOption(預設 Suppress) | https://learn.microsoft.com/en-us/dotnet/api/system.transactions.transactionscopeasyncflowoption | 直讀 |
| SqlClient 分散式交易 | https://learn.microsoft.com/en-us/sql/connect/ado-net/distributed-transactions | 直讀 |
| 「.NET 6 與 7 的錯誤訊息差異」社群旁證(dotnet/runtime #76469、MS Q&A) | (只有搜尋片段) | 僅搜尋摘要 |
| Meziantou.Analyzer 規則表 | https://raw.githubusercontent.com/meziantou/Meziantou.Analyzer/main/docs/README.md | 直讀(下載後比對描述欄) |
| Microsoft CA 品質規則索引 | https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ | 直讀(下載後比對) |
| MassTransit Routing Slip 文件 | https://masstransit.massient.com/documentation/concepts/routing-slips | 工具摘要(測試專章 404) |
| Wolverine saga(補償 Compensate 屬 7.0 預覽) | https://wolverine.netlify.app/guide/durability/sagas.html | 直讀(下載去標籤) |
| Temporal .NET SDK README(測試環境要下載真伺服器) | https://github.com/temporalio/sdk-dotnet/blob/main/src/Temporalio/README.md | 直讀 |
| Temporal saga 設計頁 | https://docs.temporal.io/design-patterns/saga-pattern.md | 工具摘要 |
| Azure Durable Functions 單元測試(2026-11-24) | https://learn.microsoft.com/en-us/azure/durable-task/durable-functions/durable-functions-unit-testing | 直讀 |
| Durable Task 錯誤處理(補償與冪等鍵) | https://learn.microsoft.com/en-us/azure/durable-task/common/durable-task-error-handling | 直讀 |
| Durable Task Framework(Apache-2.0) | https://github.com/Azure/durabletask | 工具摘要 |
| DTM(BSD-3-Clause)與 C# 客戶端(MIT) | https://github.com/dtm-labs/dtm | 工具摘要(barrier 官方文件憑證錯誤沒讀到) |
| Dapr Workflow(Apache-2.0,1.19.1) | https://docs.dapr.io/developing-applications/building-blocks/workflow/workflow-overview/ | 工具摘要 |
| arc42 saga 驗證規則(旁證) | https://quality.arc42.org/approaches/saga-pattern | 工具摘要 |
| 補償測試社群文章(DEV Community、Tessl) | https://dev.to/pedrop3/testing-sagas-with-real-failure-scenarios-mog | 僅搜尋摘要 |
| Polly 混沌工程公告(8.3.0 起) | https://devblogs.microsoft.com/dotnet/resilience-and-chaos-engineering/ | 工具摘要 |
| Polly 混沌文件 | https://www.pollydocs.org/chaos/index.html | 工具摘要 |
| HTTP 韌性(標準處理器預設值,2026-03-30 更新) | https://learn.microsoft.com/en-us/dotnet/core/resilience/http-resilience | 直讀 |
| HttpClient.Timeout(預設 100 秒) | https://learn.microsoft.com/en-us/dotnet/api/system.net.http.httpclient.timeout | 直讀 |
| AWS Builders' Library:逾時、重試與抖動 | https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter | 工具摘要 |
| Stripe 低階錯誤(500 當未知結果) | https://docs.stripe.com/error-low-level | 直讀 |
| Google SRE:連鎖故障與過載(重試預算;沒有講「結果未知」) | https://sre.google/sre-book/addressing-cascading-failures/ | 工具摘要 |
| Yuan 等,OSDI 2014 摘要頁 | https://www.usenix.org/conference/osdi14/technical-sessions/presentation/yuan | 直讀(摘要頁) |
| Yuan 等,OSDI 2014 論文本文 | https://www.usenix.org/system/files/conference/osdi14/osdi14-paper-yuan.pdf | 直讀原文(PDF 抽字,見〈證據等級〉) |
| Waseem 等(arXiv 2302.01894,2,641 筆 issue) | https://arxiv.org/abs/2302.01894 | 直讀原文 |
| Laigner 等(arXiv 2103.00170,微服務資料管理) | https://arxiv.org/abs/2103.00170 | 直讀(摘要) |

沒查到:Temporal 官方「讓 activity 失敗來驗補償」範例、Temporal 伺服器授權;MassTransit Routing Slip 測試專章與補償失敗的內建行為;NServiceBus、Dapr、DTM 的程序內單元測試作法;`DisableForUnsafeHttpMethods` 加入的版本;Google SRE 直接講「逾時後結果未知」的段落;專門量化 saga 或補償缺陷的實證研究。

## 五、對帳(帳本不變量、金額、資料核對)

**結論**:不提供統一對帳框架;工具鏈只要求「改動金流或對帳程式時,有證據顯示檢核題有答案、不變量有性質測試」。性質測試範本用 CsCheck。

接什麼與理由:
- 業界對帳是三類:內部帳對外部對帳單(Adyen、Modern Treasury、Shopify)、內部兩份資料之間(Stripe Ledger、Uber 稽核)、帳本自己的完整性自檢(Square Books、Uber LedgerStore)。共通點:帳只增不改、錯了用沖正或補償分錄、差異分類後一部分自動處理、其餘進人工佇列。
- 不變量(八條,見〈設計檢核題〉)出處各取一個:加總為零取 Fowler;只增不改取 Square 與 TigerBeetle;餘額由分錄推出取 Modern Treasury;冪等取 TigerBeetle 的 id 說法。
- CsCheck(Apache-2.0)首選:內建 SampleModelBased 剛好對上「帳本模型對真實實作」,失敗印出縮小後反例與可重現種子;實跑見〈實跑印證〉。FsCheck 3.6.0(BSD-3-Clause)的 model-based 仍在 Experimental 命名空間,列備選;Hedgehog .NET 文件沒提 stateful,不優先。
- 金額:`decimal` 適合金額但不免除捨入;`Math.Round` 預設是銀行家捨入(ToEven),必須顯式指定捨入模式;分攤要保證總和守恆、各份差距不超過一個最小單位。NodaMoney(Apache-2.0,2.11.0)列可選,不強制。
- 推送前能做的:SQL 對帳查詢加測試庫小資料,與 CsCheck 記憶體模型測試。正式資料排程才用資料核對工具(dbt singular test、reladiff 類)。
- 引用性質測試有效性時要寫成「業界訪談與突變測試證據顯示有效,但性質難寫」,並要求附「改壞實作會變紅」的變異證據。

不接什麼與理由:
- TigerBeetle:是獨立資料庫不是 .NET 函式庫,只當參考。
- Datafold data-diff:已於 2024-05-17 封存;Soda Core:LICENSE 檔寫 Elastic License 2.0、PyPI 標 Proprietary,兩處不一致沒釐清,不推薦預設。
- 法規:不宣稱「法規要求」對帳。台灣《專營電子支付機構專用存款帳戶管理辦法》第 31 條第 1 款(每一銀行營業日核對專用存款帳戶餘額與支付款項總餘額並留存紀錄)只適用專營電子支付機構;PCI DSS 沒搜,SOX 沒查到對帳專屬條文。專案自己標註為專營電子支付機構時才引用。

已知限制(會漏會誤判):
- 多數公司文章只講架構,不給比對鍵、容差、截止時間的具體值;**沒查到任何一家公開的容差數字**。
- Uber 與 Stripe 的文章是行銷性質的工程文,沒有失敗案例。
- 這些資料核對工具都是 Python 與 SQL 生態、需連真實資料庫,整合成本沒實測。
- 每次運算後就捨入到最小單位(NodaMoney 預設)會讓「先乘後加」與「先加後乘」結果不同,是設計取捨,需審查。
- ISO 4217 的小數位只拿到二手摘要(JPY 0、USD 2、BHD 3、MRU 與 MGA 是 5:1 的非十進位例外);官方表沒打開。

| 來源 | 網址 | 取得方式 |
|---|---|---|
| Stripe Ledger | https://stripe.dev/blog/ledger-stripe-system-for-tracking-and-validating-money-movement | 工具摘要 |
| Uber 稽核框架 | https://www.uber.com/ch/en/blog/automated-audit-framework-for-internet-scale-financial-transactions/ | 工具摘要 |
| Uber LedgerStore | https://www.uber.com/us/en/blog/how-ledgerstore-supports-trillions-of-indexes/ | 工具摘要 |
| Airbnb 交易完整性(Medium 403,原文沒讀) | (只有搜尋結果) | 僅搜尋摘要 |
| Square Books | https://developer.squareup.com/blog/books-an-immutable-double-entry-accounting-database-service/ | 工具摘要 |
| Adyen 撥款明細報表 | https://docs.adyen.com/reporting/settlement-reconciliation/transaction-level/settlement-details-report | 工具摘要 |
| Modern Treasury 對帳規則與人工對帳 | https://docs.moderntreasury.com/payments/docs/exception-handling-manual-reconciliation | 工具摘要(規則頁細節來自搜尋摘要) |
| Shopify 韌性支付系統 | https://shopify.engineering/building-resilient-payment-systems | 工具摘要 |
| Fowler:Accounting Transaction 與 Accounting Entry | https://martinfowler.com/eaaDev/AccountingTransaction.html | 工具摘要 |
| Fowler《Analysis Patterns》Accounting 章 PDF(文字萃取亂碼,沒有可引內文) | https://martinfowler.com/apsupp/accounting.pdf | 直讀(僅章節標題) |
| Modern Treasury:Accounting for Developers | https://www.moderntreasury.com/journal/accounting-for-developers-part-i | 工具摘要 |
| TigerBeetle 借貸與資料建模(Apache-2.0) | https://docs.tigerbeetle.com/concepts/debit-credit/ | 工具摘要 |
| decimal 與 Math.Round(Microsoft Learn) | https://learn.microsoft.com/en-us/dotnet/api/system.math.round | 工具摘要 |
| Fowler:Money(沒有 allocate 的網頁文字) | https://martinfowler.com/eaaCatalog/money.html | 工具摘要 |
| NodaMoney(Apache-2.0,2.11.0,2026-11-21) | https://www.nuget.org/packages/NodaMoney | 工具摘要 |
| ISO 4217 小數位 | (只有搜尋結果) | 僅搜尋摘要 |
| CsCheck NuGet 與 README(Apache-2.0,5.0.2,2026-11-29) | https://github.com/AnthonyLloyd/CsCheck | 工具摘要;另本機實跑 4.9.1 |
| FsCheck(BSD-3-Clause,3.6.0)與 model-based 頁 | https://fscheck.github.io/FsCheck/StatefulTestingNew.html | 工具摘要 |
| Hedgehog .NET(Apache-2.0,2.0.4) | https://www.nuget.org/packages/Hedgehog | 工具摘要(只讀 README,沒讀程式碼) |
| Goldstein 等,ICSE 2024,Property-Based Testing in Practice | https://cis.upenn.edu/~bcpierce/papers/icse24-pbt-in-practice.pdf | 直讀原文(PDF 抽字;沒找到 arXiv 版) |
| Ravi 與 Coblenz,OOPSLA 2025 | https://2025.splashcon.org/details/OOPSLA/102 | 工具摘要(全文未讀;作者清單僅採信此頁) |
| Datafold data-diff(已封存) | https://github.com/datafold/data-diff | 工具摘要 |
| reladiff(MIT;最新版與 SQL Server 支援沒查到) | https://github.com/erezsh/reladiff | 工具摘要 |
| dbt data tests;dbt-core(Apache-2.0) | https://docs.getdbt.com/docs/build/data-tests | 工具摘要 |
| Great Expectations(Apache-2.0,1.25.0) | https://pypi.org/project/great-expectations/ | 工具摘要 |
| Soda Core(授權兩處不一致) | https://raw.githubusercontent.com/sodadata/soda-core/main/LICENSE | 工具摘要 |
| Kleppmann 談衍生資料與雙寫 | https://www.confluent.io/blog/using-logs-to-build-a-solid-data-infrastructure-or-why-dual-writes-are-a-bad-idea/ | 工具摘要(《DDIA》原書章節沒讀到,O'Reilly 403) |
| 專營電子支付機構專用存款帳戶管理辦法 | https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=G0380241 | 工具摘要(第 31 條逐字、第 29 條只有摘要,以法規資料庫為準) |

沒查到:業界容差數字;PCI DSS 對帳要求;SOX 對帳專屬條文;台灣辦法第 29 條逐字;Kleppmann 書中「Trust, but verify」原句;Modern Treasury 規則頁的日期區間與 90 天停用細節;Stripe 對帳文章的冪等內容;dbt-core、TigerBeetle 的發行日期。

## 實跑印證(2026-12-11,macOS arm64,.NET SDK 9.0.117,Node 24;全是這台機器實跑)

| 編號 | 工具與版本 | 結果 | 耗時 | 坑 |
|---|---|---|---|---|
| E1 | oasdiff v1.43.0(release 二進位,Apache-2.0,未驗簽章) | 新增必填請求欄位、請求欄位改型別、回應列舉新增值、刪端點、刪必填回應欄位都判破壞(離開碼 1);刪選填回應欄位、新增選填請求欄位、只改描述不判(離開碼 0);載入失敗離開碼 102 | 0.073 秒 | 刪的若是選填回應欄位會判非破壞,是語意不是漏抓;沒構造出 warning 等級案例,所以 `--fail-on WARN` 與 ERR 的差別沒驗到 |
| E2 | Microsoft.Extensions.ApiDescription.Server 9.0.16(MIT)加 OpenApiGenerateDocuments | 通:`dotnet build` 直接寫出 JSON,改 DTO 刪必填欄位後餵 oasdiff 抓到(離開碼 1) | 首次建置 12.5 秒,增量 9.2 秒 | **Homebrew dotnet@9(9.0.117)的 ASP.NET 共用框架缺 dll,建置失敗離開碼 140**,繞法是把官方 aspnetcore 執行環境裝在工作目錄並用 PATH 導向;可為 null 的參照型別會被列入 required 並標 nullable,刪這種欄位會判破壞;沒驗 Linux 官方映像 |
| E3 | @asyncapi/cli 6.3.1(Apache-2.0),AsyncAPI 2.6 與 3.0 各一份 | **payload 欄位新增、刪除、改型別全標 unclassified,預設離開碼 0,`--type=breaking` 輸出空陣列,擋不住 payload 破壞**;只有 channel 名改掉、operationId 改名判破壞(離開碼 17),info.version 改動也輸出破壞(離開碼數字沒單獨記到) | 首次 73 秒(含 npx 下載),之後 5–8 秒 | 旗標要寫 `--type=breaking`,空白式離開碼 51;3.0 文件同一個 payload 變更重複列兩次;要擋得自己解析 `--format=json` 輸出;沒跑 non-breaking 有項目的案例與外部 $ref |
| E4 | CsCheck 4.9.1(Apache-2.0)加 xunit 2.9.2 | 三條性質在正確帳本全綠;植入「重送冪等鍵多記一筆」後,重送不變與模型比對兩條紅(帶縮小後反例與可重現種子,用種子重跑同一反例仍紅),**借貸和為零仍綠,抓不到重送多記一筆,要另一條性質** | 全程約 2.5 秒(測試 164 毫秒、6000 次迭代) | **最新 5.0.2 不支援 net9.0(NU1202,只支援 net10.0 與 net11.0),退到 4.x**;縮小不保證最小(反例 4 個操作中有多餘);反例印出的狀態只有型別名,要傳 printActual 與 printModel 才有內容(沒試);沒跑 SampleParallel |
| E5 | MassTransit 8.5.12(Apache-2.0)測試匯流排 | 消費者沒去重時「同 MessageId 兩次」測試紅(金額 200 對 100),補上已處理表去重後綠 | 約 6 秒,每個測試約 1 秒 | **harness.Consumed 對同一 MessageId 只算一筆(Consumed 為 1、消費者被呼叫 2 次),要在消費者自己計數**;訊息型別放全域命名空間會炸;8.5.12 沒印任何授權提示;**9.3.0 的 nuspec 沒有 SPDX 授權運算式,只有指向 massient.com/license 的授權網址(商業)**,v9 實際行為沒裝沒跑 |
| E6 | Microsoft.Extensions.Http.Resilience 9.10.0(MIT)、Polly.Core 8.9.1(BSD-3-Clause) | 五個測試全綠:第 k 步失敗(k=1 到 3)已完成步驟倒序補償、補償帶冪等鍵、補償重跑下游生效數不變;chaos 加 retry 下 GET 重試、POST 在 DisableForUnsafeHttpMethods 下不重試(拿掉該設定後 POST 測試紅,對照成立) | 全程 1.9 秒 | 「補償重跑不多做」是用假下游以冪等鍵去重模擬的,不證明真下游;補償若也走帶重試的 client,POST 不重試,補償失敗要另有重試(例如 saga 層),沒做;chaos 要放在 retry 內側才每次嘗試都經過;沒測 AddChaosOutcome、AddChaosLatency 與補償步驟本身失敗 |
| E7 | PactNet 5.1.0(MIT) | 在 arm64 直接可用,不需 Broker、不需另裝原生函式庫;消費端產出 pact 檔、提供端驗證通過,提供端少一個欄位時驗證紅(`Actual map is missing the following keys: amount`) | 全程約 2.3 秒(測試 385 毫秒) | 消費端 `Verify<T>` 反序列化大小寫敏感(camelCase JSON 收到全零值,要加 JsonPropertyName);第一版「少欄位會紅」那個測試因 pact 檔尚未寫出而**假綠**,改成每個測試自己先寫 pact 並檢查例外型別才可信;例外訊息只有 Pact verification failed,細節要接 Outputters;驗證器起固定埠,平行壓力沒測 |
| E8 | TngTech.ArchUnitNET.xUnit 0.13.5(Apache-2.0) | 規則可寫、違規會紅且點名違規型別;Slices 的 BeFreeOfCycles 抓到循環並列出造成依賴的型別;Freeze 首次凍結既有違規、之後只對新違規紅 | 全程約 1.2 秒(規則評估 100–160 毫秒每條) | **`ResideInNamespace` 是完整名稱精確比對**(用正則選到 0 個型別,幸好預設有「規則要求正向結果」防線,否則空規則假綠),要用 `ResideInNamespaceMatching`;**Slices 的 (*) 以葉命名空間為單位,切不出 Orders、Billing 這種模組級**(試了五種寫法);**凍結粒度是型別,已凍結的型別多加新違規依賴仍綠**;凍結檔預設寫在執行目錄,首次跑會把當下違規全記為既有,要入版控;npm 套件 id 舊的 ArchUnitNET 只剩 2.4.0-alpha.1,主線是 TngTech 的 |

實跑的共通邊界:八個實驗都沒有用到 Docker;沒驗 CI 的 Linux 環境;全域副作用只有 NuGet 與 npm 的全域快取,沒裝全域工具。

## 四個機制與不做清單

四個機制(依賴關係:①與③各自獨立,②依賴使用者專案有訊息框架但不綁定,④獨立):
1. **介面契約差異閘**:建置時產 OpenAPI,oasdiff 與主線版本比對;gRPC 用 buf breaking;破壞性的定義文件由專案明定;例外走 `--err-ignore` 檔且該檔進圖譜審。oasdiff 是 Go 二進位,工具鏈零依賴家規下的處理是「偵測到就用、沒裝就提示」,不強制依賴。啟動碼要能在無資料庫環境跑完是前置檢查。
2. **流程證據門檻**:碰到收發訊息、多步驟跨服務流程時要求附四類測試——同一訊息送兩次、副作用只發生一次;每一步各失敗一次、都正確補償;補償重跑無害;逾時但對方其實成功。不綁特定訊息框架(MassTransit v9 商業授權也是理由之一)。環境不能取證(Docker 不可用、啟動碼跑不起來)要標「未取證」。
3. **模組邊界守衛加自建基準線**:沿用 ArchUnitNET;模組以命名空間切,規則寫成「只准碰對方 Contracts」;基準線指紋含來源型別與目標型別(補實跑發現的型別粒度洞),只擋新增、要求收縮、更新走人工核可;Slices 要做模組級循環檢查需自己用型別規則或讓模組命名空間更淺。
4. **對帳不變量性質測試範本與檢核題**:CsCheck 範本含三條以上性質,**必須含重送冪等性質**(借貸和為零抓不到);要求附變異證據。(設計與實作見 [[Projects/CSharp對帳不變量範本_計劃]])

不做:
- 兩階段提交:只做檢核題(第 1 題),不提供框架。
- 「一交易只改一聚合」硬擋:Vernon 自己留了例外;只做靜態近似。
- 貧血模型偵測:最多警告加基準線,不宣稱準確率,學術驗證沒找到。
- 微服務切分對錯:本質是領域問題,機械訊號只抓症狀(共用表、循環);不接 MSANose 類工具。
- 事件格式機械閘:先不做(見〈待使用者複核〉)。

## 待使用者複核

使用者 2026-12-11 說「先用你的建議」,下列三點是編排者建議值,**不是使用者逐點裁定**,標待使用者複核;沒複核前不寫進任何規則或閘:
1. **回應新增欄位不算破壞**,但要求消費者容忍未知欄位。依據:Microsoft 指引要求服務自行明定(Azure 把回應新增 JSON 欄位算不相容、Office 365 允許);Google AIP-180 也說同一團隊內部呼叫的 API 可放寬。注意 oasdiff 與 Azure 的取向不同,要把這條寫進專案的破壞性定義文件。
2. **回應列舉新增值算破壞**(oasdiff 預設就如此判,實跑確認),可用 `x-extensible-enum` 標成可成長。代價:消費者要支援遇到未知值的預設處理;這是團隊對語意的承諾,工具靠標記相信。
3. **事件格式先不做機械閘**。依據:實跑證明 asyncapi diff 擋不住 payload 破壞;替代是契約測試(PactNet,選配)或 Schema Registry 相容模式。可以回頭重審的條件:目標公司用的訊息框架與是否已有 AsyncAPI 文件確定後。

另有一個未知:**目標公司用哪套訊息框架未知**,所以流程證據門檻不綁框架;確定後才能決定要不要補該框架的測試適配器。

## 證據等級與不能宣稱的事

- **Yuan 等 OSDI 2014**:研究對象是 Cassandra、HBase、HDFS、MapReduce、Redis 的 198 個使用者回報故障,是分散式資料系統,**不是訊息框架或業務微服務**,只能類比。可引的說法限定為「分散式系統災難性失敗多數可由對錯誤處理程式碼做簡單測試避免」。更細的百分比(92%、58%、35%、77% 等)取自論文本文(事件驅動那路自 PDF 抽字),但補償那路只讀了摘要頁、沒獨立驗證;本篇不引這些百分比。
- **架構一致性檢查的效果**:只有小規模案例研究(Truffer 單一專案無對照組)與 Li 等的 mapping study(明說「有效性的實證有限」)。可寫「fitness function 是自動化、客觀的架構特性檢查」「只看每次貢獻增減的違規回饋」「與既有品質報告基礎設施整合是採用關鍵」;**不可寫「能降低侵蝕百分之幾」**。
- **Knodel 2008 的「少六成結構違規」**:只見搜尋摘要、沒能驗證原文,**不得引用**。
- **沒找到量化 saga、補償或對帳缺陷的研究**:不得宣稱「補償路徑缺陷佔 X%」「重複處理佔 X% 缺陷」。可自己統計合作專案歷史事故中補償、逾時、重複投遞類占比(想法,未實作)。
- **API 演進**:Serbout 與 Pautasso(2024)以 3,075 個 Web API 的 OpenAPI 描述為資料,可引為「為什麼要有閘」的動機(多數 API 歷史中出現破壞性改動、很多沒透過版本號告知),**不能引為對消費者的影響量測**;原文討論節與摘要數字不一致(577 對 517),引用以摘要為準並註明;搜尋摘要裡的「33% 違反語意版本」其實是原文引用的 Maven 函式庫研究,不是 Web API 數字。契約測試的效果證據弱(只有小樣本質性研究),不宜當「必須採用」的理由。
- **性質測試**:Goldstein 等(30 人訪談、單一公司)與 Ravi 與 Coblenz(OOPSLA 2025,衡量的是突變殺死數、對象是 Python 的 Hypothesis)可引為「有效但性質難寫」,不得宣稱對金流缺陷有量化保證。
- 所有版本、星數、日期都是 2026-12-11 當天查到的值,會變動。

## 設計檢核題

### 多步驟跨服務流程(來源:調研 D 第 8 節;括號內為出處)

1. 這條流程跨幾個持久資源?為什麼不能放進單一資料庫交易?若選擇兩階段提交或 MSDTC,部署環境(Linux、容器)支援嗎?(Microsoft Learn 升級條件頁與 ImplicitDistributedTransactions;Helland 2007;Azure Saga 頁的風險式並行控制一條,該句是工具摘要轉述,請核對原頁)
2. 每一步屬於可補償、樞紐還是可重試?樞紐(不可回頭的點)在哪一步?不可逆步驟是否排在所有關鍵驗證之後?(Richardson QCon 2017 投影片;Azure Saga 頁;Azure Compensating Transaction 頁)
3. 每一步的補償是什麼?補償是「語意上的抵銷」還是「還原快照」?並行修改同一資料時補償會不會蓋掉別人的變更?(Garcia-Molina 1987 第 2 至 3 頁;Azure Compensating Transaction 頁)
4. 補償能重跑嗎(冪等)?補償對「正向步驟根本沒執行過」的情況安全嗎?(Azure Compensating Transaction 頁;Temporal saga 頁)
5. 補償本身失敗時怎麼辦?進度有沒有記下來可從中斷點續做?還是走備用補償或人工介入並告警?(Garcia-Molina 第 6 節;Azure Compensating Transaction 頁)
6. 每個外呼的逾時是多少?逾時後怎麼知道對方做了沒有(查詢、冪等鍵、對帳)?(AWS Builders' Library;Stripe error-low-level)
7. 重試誰在做、做幾次、哪些 HTTP 方法會被重試?寫入類請求有冪等鍵嗎?(Microsoft Learn http-resilience 預設對所有方法重試;Google SRE 的「避免在多層重複重試放大」一句來自工具摘要,請核對;Stripe)
8. 流程進行到一半時,別的流程看得到中間狀態嗎(隔離)?用語意鎖、悲觀視圖、重讀還是別的對策?(Azure Saga 頁的資料異常對策;Richardson 投影片)
9. 流程狀態存在哪裡、程序重啟後能續跑嗎?卡住的流程有逾時與告警嗎?(Azure Compensating Transaction 頁;Durable Task 錯誤處理頁:清理在終止後不一定會跑,庫存服務也要讓被遺棄的保留過期)
10. 有哪個測試證明「第 k 步失敗」(k=1 到 N)、「補償重跑」與「逾時但對方成功」都收斂到正確狀態?(arc42 quality,旁證;Yuan 2014 摘要)

### 對帳(來源:調研 E 第 9 節,為編排者整理,出處為上面各節網址)

1. 誰是準?內部帳、外部對帳單、還是第三方?(Kleppmann 部落格;Stripe 對第三方報表)
2. 比對鍵是什麼?是否全域唯一?(Adyen Psp Reference 全域唯一;Merchant Reference 的唯一性有保證嗎)
3. 截止點與批次邊界是什麼?時區與時刻?(Adyen 撥款批次;台灣辦法以每日 23:59:59 為基準;Uber 時間窗)
4. 差異怎麼分類?我有他無、他有我無、金額不符、狀態不符、時間差?(Stripe「每個 ID 都有對應 Ledger 事件」;Shopify 的 mismatch anomaly)
5. 每類差異誰處理、自動還是人工?(Modern Treasury 人工佇列;Shopify 部分自動修)
6. 容差多少、為什麼?(這次沒查到業界公開數字,必答但無標準答案)
7. 重跑會不會重複入帳或重複沖正?(TigerBeetle 冪等鍵;Shopify 冪等鍵;Uber 重算可重跑)
8. 狀態未知(逾時、對方沒回)時帳上算什麼?(Shopify 重試安全)
9. 更正怎麼做:新增沖正分錄而非修改?(Square 補償分錄;TigerBeetle 反向 transfer)
10. 稽核軌跡:誰在何時對了什麼、結果存多久?(台灣辦法第 31 條留存核對紀錄;第 29 條保存五年為摘要,待核)

### 可寫成性質測試的不變量(來源:調研 E 第 9 節;除第 8 條外都有出處)

1. **借貸平衡**:隨機多筆多腿交易(金額含小數、負值、大額),入帳後每筆分錄加總為 0。(Fowler;Square「must balance to 0」)——注意:這條抓不到重送多記一筆。
2. **餘額等於分錄加總**:隨機分錄序列,任何時刻查餘額都等於從頭加總。(Modern Treasury)
3. **只增不改**:對帳本任意操作序列(含更正),之前已存在的分錄內容不變、只有長度增加。(Square;TigerBeetle)
4. **冪等入帳**:同一個 id 重送 N 次(含亂序、併發),結果等同送一次。(TigerBeetle;Shopify)——實跑證明要靠這條(與模型比對)才抓得到重送多記。
5. **沖正後歸零**:任一交易加上其沖正,對所有帳戶的淨影響為 0。(TigerBeetle reversals)
6. **分攤守恆**:隨機金額與份數,各份加總等於原金額,各份最大差不超過一個最小單位。(NodaMoney Split 範例;Fowler)
7. **對帳重跑穩定**:同一對帳輸入連跑兩次,第二次不產生新差異、不改已核銷項。(Uber 重算可重跑)
8. **差異分類完整**:隨機從兩邊刪、改、加項目,每個項目必落在且只落在一個差異類別,類別數量加總等於差異總數。(**編排者自己的設計,沒有單一出處**,依據是第五節整理的分類)

## 誠實邊界

- 各路調研報告的「逐字引句」多數是 WebFetch 小模型摘要的回傳,不是親眼對過原始頁面;本篇來源表的「取得方式」已分直讀原文、工具摘要、僅搜尋摘要,引用前請回原頁核對。
- 八個實驗是單機單次、小範例;沒驗 Linux 官方映像與 CI、沒壓測、沒有真資料庫。
- 對「建議」的所有句子都是編排者的判斷,不是來源說的。
