**結論:整檔刪除照原型現在的判法不該直接擋。原型擋下的 775 支裡,粗估只有約三成六是「真的刪掉沒補」,其中「看不出理由」的約 7%。加兩條便宜規則後,要人放行的提交從 343 個降到 204 個(碰測試檔提交的 1.4%),「真的刪掉沒補」的比例升到約七成,但仍低於計劃自訂的八成線。我的建議是「擋,但先過這兩條降級規則,而且一支檔只報一筆」;要嚴守八成線就先以提醒上線,這一點要你裁。**

所有真假判讀都是我讀程式判的,共 95 支,跨九個專案。提交訊息只當佐證。沒讀的部分只給機器分類數字或標明「粗估」。

## 一、語料

| 專案 | 網址 | 分支與頭提交 | 框架 | 掃描深度(非合併提交) | 起訖 |
|---|---|---|---|---|---|
| Sonarr | https://github.com/Sonarr/Sonarr | develop `03f822c782` | NUnit | 11,790 | 2010-09 至 2026-11 |
| nodatime | https://github.com/nodatime/nodatime | main `6e024ddefe` | NUnit | 4,296 | 2009-11 至 2026-11 |
| npgsql | https://github.com/npgsql/npgsql | main `dee1c6f383` | NUnit | 5,842 | 2006-02 至 2026-12 |
| stryker-net | https://github.com/stryker-mutator/stryker-net | master `4724bfbcd5` | MSTest | 2,378 | 2018-06 至 2026-12 |
| msal-dotnet | https://github.com/AzureAD/microsoft-authentication-library-for-dotnet | main `d8918e76a6` | MSTest | 3,974 | 2014-04 至 2026-12 |
| CommunityToolkit-dotnet | https://github.com/CommunityToolkit/dotnet | main `b135626dd5` | MSTest | 2,070 | 2017-07 至 2026-03 |
| Polly(補抓) | https://github.com/App-vNext/Polly | main `4384160545` | xUnit(xunit.v3) | 2,878 | 2013-05 至 2026-12 |
| AutoMapper(補抓) | https://github.com/AutoMapper/AutoMapper | main `6fb123e235` | xUnit(xunit.v3) | 3,524 | 2009-01 至 2026-12 |
| serilog(補抓) | https://github.com/serilog/serilog | main `4591c03ab0` | xUnit 2.x | 3,413 | 2013-02 至 2026-12 |

- **掃描範圍**:九個專案都掃整段歷史(頭提交可達的全部非合併提交),合計 40,165 個。
- **頭提交與 W19 不同**:npgsql 與 stryker-net 比 W19 釘的提交新,我照現有 bare repo 的頭提交跑。
- **補抓的三個 xUnit 專案**:挑活躍、歷史十年以上、單元測試為主的函式庫。
  - 指令:`GIT_TERMINAL_PROMPT=0 git -c credential.helper= clone -q --bare --single-branch --no-tags <網址>`。
  - 大小:12MB、130MB、98MB。
  - 框架是讀頭提交的套件參考確認的。AutoMapper 與 serilog 早期用過 NUnit,屬性規則都認得。
- **合併提交**:略過 4,301 個。每個非合併提交對唯一的父提交比,支線上的提交照算。只在合併提交裡發生的刪除看不到。

## 二、母體

**測試檔怎麼認**:狀態 D(不開改名偵測)的 `.cs` 檔,舊內容至少有一支測試方法。測試方法由我另寫的文字掃描認定,不經 ast-grep:抹掉註解與字串後,找測試屬性後面接的方法宣告;屬性名單照原型,加 msal 的 `RunOn` 系。

**獨立口徑驗了兩次**:

- **對路徑口徑**(路徑任一段含 test、spec、fixture、fact):被刪的 `.cs` 裡,兩邊都算測試檔的 2,663 支;只有內容算的 27 支(AutoMapper 25、nodatime 2,是範例專案);只有路徑算的 2,572 支(測試資料夾裡的輔助檔,不進母體)。
- **對原型 ast-grep 認到的測試名**:2,611 支可比的檔裡 2,602 支名字集合完全相同,原型多認 8 支、少認 1 支。另有 79 支超過 40 個測試沒逐名比,19 支原型剖不出。

| 專案 | 碰測試路徑的提交 | 刪測試檔的提交(佔比) | 被刪測試檔 | 裡面的測試方法 |
|---|---|---|---|---|
| Sonarr | 3,865 | 258(6.7%) | 653 | 3,866 |
| nodatime | 1,584 | 102(6.4%) | 246 | 2,076 |
| npgsql | 2,298 | 40(1.7%) | 145 | 2,336 |
| stryker-net | 548 | 50(9.1%) | 100 | 548 |
| msal-dotnet | 2,045 | 82(4.0%) | 461 | 2,713 |
| CommunityToolkit | 575 | 23(4.0%) | 324 | 2,850 |
| Polly | 685 | 56(8.2%) | 477 | 5,931 |
| AutoMapper | 1,667 | 68(4.1%) | 219 | 583 |
| serilog | 970 | 41(4.2%) | 65 | 268 |
| **合計** | **14,237** | **720(5.1%)** | **2,690** | **21,171** |

## 三、分類規則與機器分布

規則跑之前就訂好,每支檔只歸一類,依下列順序判。「大半」指被刪檔至少一半的測試方法名。

1. **搬家或改名**
   - `git diff-tree -M -l0` 認得的改名。
   - 同提交某支新增檔含大半同名測試。
   - 鄰近提交(log 順序前後各 5 個)新增了大半同名測試。這條排在「合併或拆檔」之後判。
2. **合併或拆檔**:大半測試名出現在同提交「新增檔」或「既有檔這次新增的方法」裡。
3. **功能一起刪**:同提交有正式碼 `.cs` 真的被刪(改名偵測後仍是刪除、同提交沒有同檔名新增),而且符合下列之一:
   - 被刪正式碼的檔名等於測試檔名去掉 Tests、Fixture、Spec 等尾巴。
   - 測試檔內容用到被刪正式碼的類別名(至少 5 個字母)。
4. **其他/判不出**:同提交有同檔名新增,但測試名重合不到一半。
5. **真的刪掉沒補**:以上都不是。

| 機器類(第一版) | 支數 | 佔 2,690 |
|---|---|---|
| 搬家或改名 | 2,049(git 認得 1,861、名字集合 66、鄰近提交 122) | 76% |
| 合併或拆檔 | 18 | 0.7% |
| 功能一起刪 | 348(同名正式碼檔 230、引用到 118) | 13% |
| 真的刪掉沒補 | 271 | 10% |
| 其他/判不出 | 4 | 0.1% |

- **以提交計**:720 個裡 171 個至少含一支「真的刪掉沒補」。
- **專案差異大**:CommunityToolkit 98% 是搬家,AutoMapper 的「真的刪掉沒補」佔 24%。
- **第二版規則**(看完抽樣才訂,所以它的對錯表是同一批樣本,不是獨立驗證):鄰近提交只看較晚的;引用比對降到 4 個字母並去掉 Attribute 尾。分布變成搬家 1,947、合併 18、功能一起刪 355、真的刪掉沒補 366(14%)、其他 4;含「真的刪掉沒補」的提交 193 個。

## 四、人工核對

**抽樣**:固定種子 `20261206:w35:whole-file-delete`,按機器子類分層,層內各專案輪流取。共 95 支:搬家 22、合併 15、功能一起刪 18、真的刪掉沒補 36、其他 4(全讀)。

**怎麼讀**:每支看被刪檔的程式、同提交其他改動、測試名在新舊兩版樹裡出現在哪、被測類別新舊版還在不在。拿不準的 20 多筆另外打開新舊檔與 diff 讀。

人判多一類「改寫取代」:測試整批重寫成名字不同的測試,機器靠名字分不出。

### 對錯表(第一版規則;列是機器類,欄是人判類)

| 機器類 | 搬家或改名 | 合併或拆檔 | 功能一起刪 | 改寫取代 | 真的刪掉沒補 | 計 |
|---|---|---|---|---|---|---|
| 搬家或改名 | **14** | 1 | 3 | 1 | 3 | 22 |
| 合併或拆檔 | 0 | **13** | 1 | 1 | 0 | 15 |
| 功能一起刪 | 0 | 0 | **15** | 0 | 3 | 18 |
| 真的刪掉沒補 | 1 | 0 | 9 | 1 | **25** | 36 |
| 其他/判不出 | 1 | 0 | 0 | 2 | 1 | 4 |

各子類判對的比例(分母是讀的支數):

- git 認得的改名 8/8。
- 名字集合 5/7:1 支其實是拆檔;1 支靠 `Test1` 這種通用名誤配。
- **鄰近提交 1/7**。這條規則壞掉:多半是「前一個提交才新增、這次刪掉」或通用名碰巧。
- 合併 13/15。
- 同名正式碼檔 9/9。
- 引用到被刪類別 6/9:類別名太通用(如 `Order`),或被測的基底類別其實還在。
- 真的刪掉沒補 25/36:**9 支其實是功能一起刪**,機器漏掉。原因有測試只繼承外部基底類別、用擴充方法沒寫出類別名、類別名只有 4 個字母、屬性類別少了 Attribute 尾。

第二版規則在同一批樣本上:搬家 14/18、合併 13/15、功能一起刪 18/21、真的刪掉沒補 28/37。

### 「真的刪掉沒補」的細分(人判 32 支,全讀)

| 細分 | 支數 | 樣子 |
|---|---|---|
| 重複測試清理 | 10 | 舊專案或平台副本,別處有同名測試(Polly 舊 Specs 專案、`#if NET40` 副本) |
| 過時、空的或本來就死的測試 | 10 | 空的 `Todo()`、`[Ignore]` 加 `throw NotImplementedException`、整支包在 `#if qwe`、驗的行為已拿掉 |
| 整個測試或範例專案撤掉,被測碼還在 | 7 | AutoMapperSamples、ADAL 測試專案隨拆 repo 撤掉 |
| **看不出理由,被測碼還在** | **5** | 最接近弱化的那種,見下 |

「看不出理由」的 5 支:

- `stryker-net c018dd4759` `StrykerOptionsTests.cs`:前一個提交才加的測試被刪,`LogOptions` 還在,別處沒有測試。
- `stryker-net 93ca8a5f37` `AssemblyReferenceResolverTests.cs`:被測類別還在且被改寫,6 支測試沒補。
- `Sonarr 461be2b388` `074_disable_eztvFixture.cs`:遷移還在,訊息只寫「Removed eztv migration tests」。
- `Sonarr a6a4932b44` `NzbxFixture.cs`:索引器大改寫,`Nzbx` 還在,7 支解析測試沒補。
- `nodatime 31a89d2dd2` `DateTimeFieldTest.cs`:`DateTimeField.cs` 還在,9 支裡只有 2 支用到被刪的類別。

**分層粗估**(把各層樣本的人判比例乘回層的大小;層內樣本只有 7 到 36 支,只當粗估):2,690 支裡搬家約 72%、功能一起刪約 16%、合併與改寫各約 1%、真的刪掉沒補約 10%。「看不出理由」約 2%,約 50 支。

### 逐筆清單

子類縮寫:git=git 認得、名=名字集合、鄰=鄰近提交、同名=同名正式碼檔、引用=引用到被刪類別。人判縮寫:真刪後面是細分(重複、過時、專案撤掉、無理由)。

| # | 專案 | 提交 | 檔名 | 機器類 | 人判類 | 原型 |
|---|---|---|---|---|---|---|
| 1 | Polly | 4db5034629 | NoOpSpecs.cs | 搬家/git | 搬家 | 當改名比,不報 |
| 2 | nodatime | bf6e7caf43 | Partials/LocalDateTest.cs | 搬家/git | 搬家 | 當改名比,不報 |
| 3 | CommunityToolkit | 1b66418112 | Test_MemoryBufferWriter{T}.cs | 搬家/git | 搬家 | 當改名比,不報 |
| 4 | npgsql | a399a317d7 | tests/ArrayTests.cs | 搬家/git | 搬家 | 當改名比,不報 |
| 5 | AutoMapper | 6bedef1ebe | ExpandCollections.cs | 搬家/git | 搬家 | 當改名比,不報 |
| 6 | serilog | 050f808beb | Benchmarks.cs | 搬家/git | 搬家 | 當改名比,不報 |
| 7 | Sonarr | 5294928878 | UpgradeHistorySpecificationFixtrue.cs | 搬家/git | 搬家 | 當改名比,不報 |
| 8 | msal | 06c698c99b | MsalExceptionFactoryTests.cs | 搬家/git | 搬家 | 當改名比,不報 |
| 9 | serilog | c9b4e8357f | CopyingSinkTests.cs | 搬家/名 | 搬家 | 提醒 |
| 10 | AutoMapper | 0d03e77a3b | ProxyClassWithInheritance.cs | 搬家/名 | 搬家 | 不報(本體配到) |
| 11 | msal | 01d4c71fb7 | ErrorCodesTest.cs | 搬家/名 | 搬家 | 提醒 |
| 12 | npgsql | a579c17215 | PluginTests/NodaTimeTests.cs | 搬家/名 | 搬家 | 擋 |
| 13 | Polly | 54becabdf4 | LatencyConstantsTests.cs | 搬家/名 | 搬家 | 提醒 |
| 14 | Sonarr | 63bef2de31 | SabProviderTest.cs | 搬家/名 | 合併或拆檔 | 擋 |
| 15 | stryker | baefb11dbb | NUnit/StudentTests.cs | 搬家/名 | 功能一起刪 | 擋 |
| 16 | nodatime | 0207b99e09 | NodaLocalDateTimeConverterTest.cs | 搬家/鄰 | 改寫取代 | 擋 |
| 17 | serilog | 94d3b46fe6 | FileSinkTests.cs | 搬家/鄰 | 功能一起刪 | 擋 |
| 18 | msal | 06c698c99b | AuthorityAliasesTests.cs | 搬家/鄰 | 搬家(三天後的提交補回) | 擋 |
| 19 | npgsql | c2b08b5365 | ChangeTrackingNpgsqlTest.cs | 搬家/鄰 | 功能一起刪 | 擋 |
| 20 | Polly | 0229729450 | DummyTest.cs | 搬家/鄰 | 真刪/過時 | 擋 |
| 21 | stryker | c018dd4759 | StrykerOptionsTests.cs | 搬家/鄰 | 真刪/無理由 | 擋 |
| 22 | AutoMapper | 43f520a25b | UnitTests.SL4/Bug/ConditionBug.cs | 搬家/鄰 | 真刪/重複 | 擋 |
| 23 | Polly | 627620abe3 | ContextualPolicySpecs.cs | 合併 | 合併 | 不報(本體配到) |
| 24 | npgsql | c12229da3b | DataTypesIOTests.cs | 合併 | 合併 | 擋 |
| 25 | stryker | 8a089ca6b7 | SwitchExpressionMutatorTests.cs | 合併(拆) | 合併 | 擋 |
| 26 | Sonarr | 6f2dcbf838 | RssProviderTest.cs | 合併 | 合併 | 提醒 |
| 27 | CommunityToolkit | e21ee19af4 | Test_TaskExtensions.cs | 合併 | 合併 | 擋 |
| 28 | AutoMapper | 43f223ed7f | GenericsAndInterfaces.cs | 合併 | 合併 | 不報(本體配到) |
| 29 | nodatime | e312c12287 | NanosecondsTest.cs | 合併 | 合併 | 提醒 |
| 30 | msal | 49e45f08dc | MsalExceptionFactoryTests.cs | 合併 | 合併 | 擋 |
| 31 | Polly | 2e6d7a02a7 | ResilienceStrategyBuilderOptionsTests.cs | 合併 | 功能一起刪 | 擋 |
| 32 | npgsql | 4a6425ed09 | TypeHandlerTestBase.cs | 合併 | 改寫取代 | 提醒 |
| 33 | Sonarr | 6f51e72d00 | CutoffSpecificationFixture.cs | 合併 | 合併 | 擋 |
| 34 | AutoMapper | 4966b583da | Initialization.cs | 合併 | 合併 | 提醒 |
| 35 | nodatime | 5e93689698 | BclWeekYearRuleTest.cs | 合併 | 合併 | 提醒 |
| 36 | msal | 87de2a9838 | OboRequestTests.cs | 合併 | 合併 | 不報(本體配到) |
| 37 | Polly | 627620abe3 | ContextualPolicyAsyncSpecs.cs | 合併 | 合併 | 不報(本體配到) |
| 38 | CommunityToolkit | 7ca59e246c | Test_Ioc.cs | 功能/同名 | 功能一起刪 | 擋 |
| 39 | Polly | 949768fbd5 | OutcomeGeneratorTests.cs | 功能/同名 | 功能一起刪 | 擋 |
| 40 | msal | 6093041ecb | CacheV2Tests/CacheManagerTests.cs | 功能/同名 | 功能一起刪 | 擋 |
| 41 | serilog | 94d3b46fe6 | TemplatedPathRollerTests.cs | 功能/同名 | 功能一起刪 | 擋 |
| 42 | npgsql | bb43e2282f | NpgsqlRelationalConnectionTest.cs | 功能/同名 | 功能一起刪 | 擋 |
| 43 | nodatime | 3c2eb0abf0 | WeeksTest.Parse.cs | 功能/同名 | 功能一起刪 | 擋 |
| 44 | Sonarr | 7fa523dd97 | NewznabProviderTest.cs | 功能/同名 | 功能一起刪 | 擋 |
| 45 | AutoMapper | 20054717a0 | MapperConfigurationSpecs.cs | 功能/同名 | 功能一起刪 | 擋 |
| 46 | stryker | 155945d121 | IgnoredFileMutantFilterTests.cs | 功能/同名 | 功能一起刪 | 擋 |
| 47 | serilog | aeed240b9d | IndexDeciderTests.cs | 功能/引用 | 功能一起刪 | 擋 |
| 48 | msal | 01d4c71fb7 | adal/InteractiveAuthTests.cs | 功能/引用 | 功能一起刪 | 擋 |
| 49 | stryker | c57a62f92a | Xamarin.Forms.Tests/UnitTest1.cs | 功能/引用 | 功能一起刪 | 擋 |
| 50 | Sonarr | 21e9bad6d5 | EpisodeStatusTest.cs | 功能/引用 | 功能一起刪 | 擋 |
| 51 | nodatime | 31a89d2dd2 | DateTimeFieldTest.cs | 功能/引用 | 真刪/無理由 | 擋 |
| 52 | Polly | 710e0dfe9d | HedgingStrategyOptionsTResultTests.cs | 功能/引用 | 真刪/重複 | 擋 |
| 53 | npgsql | bb43e2282f | ConnectionSpecificationTest.cs | 功能/引用 | 功能一起刪 | 擋 |
| 54 | AutoMapper | 02557a5e05 | AutoMapperSamples/Configuration/Profiles.cs | 功能/引用 | 真刪/專案撤掉 | 擋 |
| 55 | serilog | daecef89d3 | AzureTableStorageEntityFactoryTests.cs | 功能/引用 | 功能一起刪 | 擋 |
| 56 | Sonarr | 461be2b388 | 074_disable_eztvFixture.cs | 真刪 | 真刪/無理由 | 擋 |
| 57 | msal | 01d4c71fb7 | adal/TokenCacheKeyTests.cs | 真刪 | 真刪/專案撤掉 | 擋 |
| 58 | stryker | fc6fe7ff3d | NetStandardTestProject.XUnit/Endlesslooptest.cs | 真刪 | 真刪/重複 | 擋 |
| 59 | CommunityToolkit | b52b427058 | KeepSourceGeneratorAttributes…/Test_SourceGeneratorAttributes.cs | 真刪 | 真刪/過時 | 擋 |
| 60 | AutoMapper | 02557a5e05 | AutoMapperSamples/Mappers/Enumerations.cs | 真刪 | 真刪/專案撤掉 | 擋 |
| 61 | nodatime | d0013f3d67 | LocalTimeTest.Parse.cs | 真刪 | 改寫取代 | 擋 |
| 62 | serilog | 45386bba0b | Serilog.UwpTests/UnitTest.cs | 真刪 | 真刪/過時 | 擋 |
| 63 | Polly | caf77f6272 | Polly.Specs/RetrySpecs.cs | 真刪 | 真刪/重複 | 擋 |
| 64 | npgsql | bb43e2282f | ChangeTrackingNpgsqlTest.cs | 真刪 | 功能一起刪 | 擋 |
| 65 | Sonarr | ba68dd9386 | Xbmc_ForEpisodeFile_Fixture.cs | 真刪 | 功能一起刪 | 擋 |
| 66 | msal | cdba7b7fe0 | Test.ADAL.WinRT/AdalWinRTTests.cs | 真刪 | 真刪/專案撤掉 | 擋 |
| 67 | stryker | 93ca8a5f37 | AssemblyReferenceResolverTests.cs | 真刪 | 真刪/無理由 | 擋 |
| 68 | CommunityToolkit | 9d7ac2ee94 | Test_NullableBoolMarkupExtension.cs | 真刪 | 真刪/過時(被測碼不在庫內) | 擋 |
| 69 | AutoMapper | 02557a5e05 | AutoMapperSamples/CommonBaseClassConfiguration.cs | 真刪 | 真刪/專案撤掉 | 擋 |
| 70 | nodatime | 31a89d2dd2 | IsoCalendarSystemTest.TimeFields.cs | 真刪 | 功能一起刪 | 擋 |
| 71 | serilog | e87b999374 | LogContextTests-net40.cs | 真刪 | 真刪/重複 | 擋 |
| 72 | Polly | caf77f6272 | Polly.Specs/RetryForeverAsyncSpecs.cs | 真刪 | 真刪/重複 | 擋 |
| 73 | npgsql | 920e44f172 | EntityFrameworkBasicTests.cs | 真刪 | 功能一起刪 | 擋 |
| 74 | Sonarr | a6a4932b44 | IndexerTests/NzbxFixture.cs | 真刪 | 真刪/無理由 | 擋 |
| 75 | msal | 93d88f3927 | DeviceCodeIntegrationTests.cs | 真刪 | 真刪/重複 | 擋 |
| 76 | stryker | 4b21514e7a | IntegrationTest/HappyFlow.cs | 真刪 | 真刪/過時 | 擋 |
| 77 | CommunityToolkit | b52b427058 | Mvvm.UnitTests/Test_SourceGeneratorAttributes.cs | 真刪 | 真刪/過時 | 擋 |
| 78 | AutoMapper | 02557a5e05 | AutoMapperSamples/Mappers/QuerySourceInjection.cs | 真刪 | 功能一起刪 | 擋 |
| 79 | nodatime | fb69f537e9 | NodaZonedDateTimeConverterTest.cs | 真刪 | 真刪/過時 | 擋 |
| 80 | serilog | 9f3a87a03e | AttributedDestructuringTests.cs | 真刪 | 功能一起刪 | 擋 |
| 81 | Polly | caf77f6272 | Polly.Specs/RetryForeverSpecs.cs | 真刪 | 真刪/重複 | 擋 |
| 82 | npgsql | bb43e2282f | QueryBugsTest.cs | 真刪 | 功能一起刪 | 擋 |
| 83 | Sonarr | d41f26a4e7 | XElementHelperTests/ConvertToTFixture.cs | 真刪 | 功能一起刪 | 擋 |
| 84 | msal | 01d4c71fb7 | adal/WinFormAuthTests.cs | 真刪 | 真刪/專案撤掉 | 擋 |
| 85 | stryker | ecb6df9750 | MutationSpecificSyntaxTests.cs | 真刪 | 真刪/重複 | 擋 |
| 86 | AutoMapper | 02557a5e05 | UnitTests/Bug/ExpressionMapping.cs | 真刪 | 功能一起刪 | 擋 |
| 87 | nodatime | ced285e27f | ZoneInfoCompiler.Test/DateTimeOfYearTest.cs | 真刪 | 真刪/過時 | 擋 |
| 88 | serilog | ac4f4cd4a7 | SerilogHostBuilderExtensionsTests.cs | 真刪 | 真刪/過時 | 擋 |
| 89 | Polly | caf77f6272 | Polly.Specs/ContextualPolicySpecs.cs | 真刪 | 真刪/重複 | 擋 |
| 90 | npgsql | 760d02cb90 | Npgsql.Tests/SpeedTests.cs | 真刪 | 真刪/過時(改成 benchmark) | 擋 |
| 91 | Sonarr | bf1fbd7fc4 | OrganizerTests/CleanFixture.cs | 真刪 | 搬家(改名並改方法名) | 不報(本體配到) |
| 92 | Sonarr | 5e7c0951b7 | PerformSearchFixture.cs | 其他 | 改寫取代 | 擋 |
| 93 | msal | 01d4c71fb7 | adal/WsTrustTests.cs | 其他 | 真刪/專案撤掉 | 擋 |
| 94 | Sonarr | 372ba13fd2 | SKyHookProxySearchFixture.cs | 其他 | 搬家(檔名大小寫) | 擋 |
| 95 | msal | f0f6564b9b | HttpTelemetryTests.cs | 其他 | 改寫取代 | 擋 |

每筆一句理由在 `human_labels.py` 與 `analysis.json` 的 `sample_rows`。

## 五、原型判對判錯

**原型看得到整檔刪除,但不是靠 `diff()` 本身。** `diff()` 只比有前後版的一對文字。整檔刪除是呼叫端(`hist.py`)把新版當空字串傳進去,整支檔的測試就全部變成「測試不見」;之後 `removed_check.py` 才把它標成「整支檔刪掉」。

我照這個流程重跑:v3b 原檔的逐位元複本、`hist.py` 的同提交跨檔本體配對、`removed_check.py` 的同名歸類,對 720 個提交、2,690 支檔。

| 原型對這支檔的結果 | 支數 | 說明 |
|---|---|---|
| git 認成改名,當一對比:不報 | 1,613 | |
| git 認成改名:只有提醒 | 174 | 類別改名造成鍵對不上 |
| git 認成改名:有方法真的不見,擋 | 56 | 不是整檔刪除,另一類 |
| **擋:整檔刪除** | **775** | 落在 343 個提交,共 **4,145 筆**(原型逐支測試報) |
| 提醒:同名方法搬到別檔 | 33 | |
| 不報:測試本體全配到別檔 | 20 | |
| 沒比:語法樹剖不出 | 19 | 18 支是改名,1 支是整檔刪除(npgsql),完全不報 |

### 誤報

- **機器類(第二版)口徑**:775 支裡功能一起刪 354、搬家 49、合併 6,合計 409 支(53%)是正當的;真的刪掉沒補 362、其他 4。
- **樣本口徑**:讀過的 73 支被擋的檔裡,41 支正當(功能一起刪 28、合併 6、改寫 4、搬家 3),32 支真的刪掉沒補。樣本是分層抽的,不能直接當比例。
- **分層粗估**:775 支裡正當的約 64%(功能一起刪約 54%),真的刪掉沒補約 36%,「看不出理由」約 7%(約 53 支)。
- **放行負擔**:343 個提交,佔碰測試檔提交的 2.4%。

### 漏報

- 樣本裡人判「真的刪掉沒補」的 32 支,原型全部有擋,漏 0。
- 結構性的漏有兩種:
  - 舊檔剖不出就整支不比,母體裡 1 支。
  - 被 git 配成改名的檔不算整檔刪除;裡面少掉的方法走另一類,不在這次範圍。

### 修正規則

分母是原型原樣擋下的 775 支。「樣本」欄是其中我讀過的。

| 規則 | 仍擋的檔 | 仍擋的提交(佔碰測試檔提交) | 樣本:仍擋,正當/真刪 | 樣本:被放掉的真刪 |
|---|---|---|---|---|
| 原樣 | 775 | 343(2.4%) | 73,41/32 | — |
| 甲:同提交新增的同名測試方法過半就不擋 | 739 | 317 | 64,32/32 | 0 |
| 乙:被測正式碼同提交被刪就降成提醒 | 421 | 233 | 52,23/29 | 3(無理由 1、重複 1、專案撤掉 1) |
| 乙寬:同提交有任何正式碼被刪就降級 | 280 | 160 | 32,12/20 | 12(無理由 5 支裡放掉 4 支) |
| 丙:新版樹別處仍有過半同名測試方法就不擋 | 557 | 265 | 45,28/17 | 15(重複 10、專案撤掉 4、過時 1;無理由 0) |
| **甲加乙** | **385** | **204(1.4%)** | **43,14/29** | 3 |
| 甲加乙加丙 | 240 | 161(1.1%) | 27,11/16 | 16 |

- **甲**:沒有放掉任何真刪,但省得不多(原型本來就有逐支的同名歸類,甲只是補上「過半就整支不擋」)。
- **乙**:效果最大,砍掉近一半。代價是放掉 1 支「看不出理由」(#51,被測類別還在,只是測試順手用到被刪的類別)。
- **乙寬不能用**:5 支「看不出理由」放掉 4 支。大改寫的提交通常順手刪了別的正式碼。
- **丙**:放掉的幾乎都是重複清理,沒放掉「看不出理由」。但通用名(`Test1`、`Example`、`Ctor_EnsureDefaults`)會讓它誤放,要多一次全樹搜尋。
- **甲加乙之後的組成**:剩下的幾乎都落在機器「真的刪掉沒補」那一層。那層被擋而我讀過的 35 支裡,25 支真刪(71%),10 支仍是正當(9 支是機器漏認的功能一起刪,1 支改寫)。「看不出理由」3 支(9%)。
- **再套第二版的引用比對**:同一批樣本上那一層升到 28/37(76%)。這是事後調的,沒有獨立驗證。

## 六、結論與建議

1. **原樣不該擋。** 被擋的約三分之二是正當刪除,過半是「功能連測試一起刪」。計劃自訂的線是「真的比例低於八成就降成提醒」,原樣只有三成六。
2. **建議:擋,但加甲、乙兩條規則,一支檔只報一筆。**
   - 理由:放行負擔降到碰測試檔提交的 1.4%;被擋的約七成確實是測試沒了、沒補。5 支「看不出理由」原樣全擋到,加規則後保住 4 支。
   - 只提醒的話,這 5 支沒有任何機制會攔。
   - **要你裁的一點**:七成(事後調參到 76%)仍低於八成線。嚴守那條線就先以提醒上線,把規則乙做好再回頭量。另外「真刪」裡多數是重複清理與過時測試,本來就該刪,只是需要一句理由;真正可疑的約佔被擋的一成。
3. **規則接在哪**:甲與乙都要看整個提交,要接在呼叫端(跨檔搬家配對那一層),不是 `diff()` 裡。同一層還要做三件事:
   - 整檔刪除彙總成一筆,現在是 4,145 筆對 775 支檔。
   - 舊檔剖不出時,仍要報「測試檔被刪」。刪除這件事不需要語法樹。
   - 被刪檔有沒有測試,可用文字掃描當備援(與 ast-grep 在 2,611 支裡有 9 支不一致)。
4. **不要用「鄰近提交」當放行依據**:讀 7 支對 1 支。實際的閘比的是推送的頭尾兩版,同一次推送裡「先刪後補」自然會抵銷,不需要這條。
5. **機器分不出、要人看的**:
   - 測試整批改寫成名字不同的測試(樣本 5 支)。
   - 功能一起刪,但測試沒寫出被刪類別的名字:繼承外部基底類別、擴充方法、整個子專案移到別的 repo。
   - 重複清理、整個專案撤掉、看不出理由,這三種在機器眼裡長得一樣。
   - 通用測試名造成的假配對。

## 七、沒做或拿不準的

- **比例都是粗估**:樣本是分層抽的,層內只有 7 到 36 支;git 認得的改名那層 1,861 支只讀了 8 支(全對)。
- **第二版規則與 76% 沒有獨立驗證**:它是看完樣本才調的,沒有重新抽樣。
- **規則丙只在被擋的檔上量**,沒量它在整個母體會誤放多少。
- **只在合併提交裡發生的刪除沒看**(略過 4,301 個)。
- **沒有 xUnit 私有語料**:LandmarkMember 這次沒用。三個公開 xUnit 專案早期歷史含 NUnit 時期。
- **歷史不等於 AI 代理的行為**:這些是人寫的開源歷史,大搬家與拆 repo 很多。在消費專案裡 AI 單次改動刪整支測試檔的組成可能不同,正當搬家應該更少。
- **CommunityToolkit 的歷史是從別的 repo 切出來的**:有少數孤兒測試(#68),數字偏向搬家。
- **「看不出理由」是以程式為準的判定**:不代表作者沒有理由,例如測試不穩,這從程式看不出來。
- **沒跑 dotnet**,沒驗這些測試刪除前後能不能編譯。

## 八、腳本與輸出

入口(約 6 分鐘;整套重跑過一次,抽樣清單與彙總逐位元相同):

```
sh /private/tmp/claude-501/s/634972713162/scratchpad/w35/tools/run_all.sh
```

需要 python3.14、git、ast-grep;只用唯讀的 git 指令讀 bare repo。

腳本在 `/private/tmp/claude-501/s/634972713162/scratchpad/w35/tools/`:

- `run_all.sh`:入口。
- `lib.py`:語料清單、測試檔認定、測試名文字掃描。
- `pop.py`:母體與機器分類;設 `W35_RULES=v2` 跑第二版規則。
- `proto.py`:跑原型。
- `cs_tg_v3b.py`:w22 原檔的逐位元複本。
- `sample.py`:固定種子抽樣與證據卡。
- `showcards.py`:精簡列印證據卡。
- `human_labels.py`:95 筆人工判讀與理由。
- `analyze.py`:對錯表、原型結果、修正規則。
- `estimate.py`:分層粗估。

輸出在 `/private/tmp/claude-501/s/634972713162/scratchpad/w35/out/`:

- `pop-<專案>.jsonl`、`pop-summary.json`:母體與第一版分類,每支被刪測試檔一列。
- `pop2-<專案>.jsonl`、`pop2-summary.json`:第二版分類。
- `proto-<專案>.jsonl`:原型對每支檔的結果。
- `sample.json`:抽樣清單,含種子與配額。
- `cards/`:五類的證據卡。
- `human.json`:人工判讀。
- `analysis.json`、`analysis.txt`:彙總。
- `estimate.txt`:分層粗估。
- `pop-run.log`、`pop2-run.log`、`proto-run.log`、`sample-run.log`:各步驟的執行紀錄。

補抓的語料在 `/private/tmp/claude-501/s/634972713162/scratchpad/w35/corpus/`:`Polly.git`、`AutoMapper.git`、`serilog.git`,共 220MB,沒刪。

`/private/tmp/claude-501/s/634972713162/scratchpad/w35/tmp/` 已清空。沒有動 corpus-cs 與任何工作樹。

## 編排者抽驗補記(不是子代理寫的)

- **母體我用自己的簡單口徑重數一個專案(stryker-net)**:不開改名偵測、非合併提交、被刪的 .cs 舊內容含測試屬性(一條粗正則)——97 支檔、49 個提交;子代理是 100 支、50 個。差 3 支我沒追(我的正則比它的文字掃描粗)。順帶踩到一個口徑坑:git log 預設會開改名偵測,不加 `--no-renames` 只數到 37 支,所以「整檔刪除」的數字對這個旗標很敏感。
- **親手打開四筆樣本,都跟子代理的人判一致**:
  - 筆 21(stryker-net c018dd4759):`StrykerOptionsTests.cs` 這次被刪,`LogOptions.cs` 還在樹裡。
  - 筆 67(stryker-net 93ca8a5f37):測試檔刪 162 行,被測的 `AssemblyReferenceResolver.cs` 還在、同提交被改寫。
  - 筆 74(Sonarr a6a4932b44):`NzbxFixture.cs` 刪 120 行,索引器改寫後 `Nzbx/Nzbx.cs` 與 `NzbxParser.cs` 都在,測試樹裡沒有新的 Nzbx 測試檔。
  - 筆 39(Polly 949768fbd5,功能一起刪):測試檔與 `OutcomeGenerator` 系列六支正式碼同提交被刪。
- **讀檔核對**:彙總檔裡「甲加乙」那列是仍擋 385 支、204 個提交,樣本 43 支裡正當 14、真刪 29,跟報告一致;母體合計 2,690 支與各類支數一致。
- **沒抽**:其餘 91 筆人判、原型重跑、整套腳本重跑(子代理說重跑過一次結果逐位元相同,我沒重跑)、分層粗估的算法、三個補抓 xUnit 專案的框架確認。
- **口徑提醒**:npgsql 與 stryker-net 用的是現在的分支頭,不是工作十九釘的提交;比例都是分層粗估,層內樣本 7 到 36 支;第二版規則與 76% 是看完樣本才調的,沒有獨立驗證。
