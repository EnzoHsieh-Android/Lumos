# r4 收貨紀錄(CSharp測試比對)

第四輪是 high 上限後破例加開的最後一輪,只審第三輪折入差異(派工附 `r4-delta.patch`)。開這一輪:編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核;裁定原文是「r4 還有 major 就停,不再破例,回報我攤人」。

## 席位收貨(七席全部交回後一次寫入)

審材:`r4-snapshot.md`(sha256 bfded2bab3aede5c1e23c5149ccf7f4aa706edf855c68a6b5be9dffe52e8850d,843 行;LUMOS-SPEC `b0e80ea074f2b420e6e730353456b6c68faa1d81`),另附 `r4-delta.patch`(449 行)。七席全新、全部 sonnet;外家未派,結論是「只有同一家模型審過」。這輪照編排者裁定加派資安席;整合席派工詞比 `r4-dispatch.json` 多一句格式提醒(標題不加粗、引句回快照逐字複製),其餘六席與派工單一致。

席位與報告:正確性 6 條(major 1)、邊界 6 條(major 3)、整合 5 條(major 1)、資源併發 5 條(major 1)、回滾 7 條(major 2)、架構對齊 4 條(major 0)、資安 3 條(major 0)。共 36 條,major 8(r1 64/20、r2 59/16、r3 39/11)。

圖譜鏡頭:派工前一刻暖鏡頭,逐席依序派;七席逐字稿都有「lumos 自動附加」段(各 2 處)。

收貨四道:
- report-normalize:七份都已是正規化格式。
- quote-check:七份全數錨定。
- refcheck:六份 missing 0;架構對齊 missing 2,一項是計劃要新增的 `configs/ast-grep/csharp-test-guard/`,一項是只在選擇點那批(`cdd0f361d`)的 `configs/ast-grep/csharp-choice/rules-choice/api.yml`,都不是錯引。
- seat-check:派工單沒列材料清單,vacuous 豁免(只觀測)。

臨時目錄:七席交齊後編排者 `lsof +D` 確認沒有程序開著,用字面路徑刪掉整個迴圈臨時目錄 `/tmp/lumos-seat-work/CSharp測試比對`。

編號:C=正確性,B=邊界,I=整合,R=資源併發,RB=回滾,A=架構對齊(F 序號),S=資安;數字照各席報告的條目序號。

### 編排者重現(佐證通道)

| id | 席位宣稱 | 重現 | 結果 |
|---|---|---|---|
| B1、I1、R1、RB1(並 C3) | `tg-call` 的呼叫頭正則比原文,換行接 `.Be(1)` 的多行斷言收不到 | 編排者在 scratchpad 用 ast-grep 0.51.2,`pattern: $HEAD($$$ARGS)` 加 `constraints` 原型錨點,樣本 `result.Should()⏎.Be(1);` 與單行 `result.Should().Be(2);`:只收回單行那句,多行那句沒收;四席各自實跑一致 | HIT |
| C1 | `Assert.Pass` 夾在兩句斷言中間不報 | 讀快照範圍 4:只在排在所有斷言之前才當跳過,排在任一句斷言之後的不報;中間插入即落在「之後」 | HIT |
| B2、C2、I3 | `Assert.Collection`、`Assert.Throws` 區塊 lambda、`.And` 鏈的內層斷言被扣掉 | 三席各自實跑一致;快照外框例外只列三個名字 | HIT(三席獨立一致) |
| B3 | 判直屬所需的條件類祖先沒有規則回報 | 讀快照規則表:`tg-type`…`tg-if`、`syntax-error`,沒有回報 `if`/`switch`/迴圈/`try`/條件運算子的規則 | HIT |
| RB2 | 截斷筆數進分母、指紋進不了分子,大量擋下時放行率被壓低 | 讀快照 RETIRE-IF 截斷那句與分子定義:截掉的不在事件裡、進不了分子集合 | HIT |

其餘條目是讀快照原句或席位附的 file:line 就能確認的缺漏與矛盾(長串輸出平方、`global::` 正則、巢狀扣除演算法與上限、最小樣本難達、AI 放行占多數、三條都降級後直接撤回、截斷減哪份清單、NUnit 相等比對計數來源、說明文字放置與落點、兄弟計劃清理寫法、`--ack --all`);編排者逐條讀過快照原句。

### 判讀

- 斷言收法(B1、I1、R1、RB1、C3;B2、C2、I3;B4、I2、R2、RB6;R3、R4):觀察成立。`tg-call` 換成「看呼叫的是誰」之後,判準又落在「呼叫頭的原文字串」上:多行排版、`global::`、鏈尾接非斷言呼叫各打穿一次,巢狀扣除對外框以外的 lambda 型斷言過度扣除。這是同一個判讀(斷言收法)連續第三輪有 major。判準:呼叫頭不能拿原文字串比,要拿結構(成員名、接收者鏈)比;扣除要只扣落在另一筆斷言「呼叫頭範圍內」的,引數裡的不扣。
- 跳過判讀(C1、B3):觀察成立。`Assert.Pass` 的位置條件寫反了一半;判「直屬」所需的條件類祖先在規則表沒有資料來源。
- 放行率(RB2、R5、I4、RB3、B5、I5、RB4、RB5、C5、S1、S2):觀察成立。分母含截斷、分子只算人確認,兩者合起來在大量誤擋與 AI 代放的常態下放行率會被系統性壓低,撤除條件可能永遠不觸發。這組也是連三輪有發現。
- 其他 minor(C4、C6、B6、RB7、A1–A4、S3):觀察成立,多為說法不一致或落點。

### 先查世界

斷言收法這組連三輪有 major,方向行照實寫:

- 組一(斷言收法):
  方向:判不準 — 第三輪改成「看呼叫的是誰」(ast-grep `constraints` 對呼叫頭加正則),這輪被原文字串的排版打穿;四席給的修法分兩種:正則容空白(仍靠字面)、或規則吃節點結構(成員名、接收者鏈)。後者需要重寫規則形狀與扣除演算法,這輪未查世界、未實驗,依裁定交人決定方向。
- 組二(放行率):方向:判不準 — 量法本身(分子人回饋)對,但在本專案 AI 代放為主的實際情況下可能量不到;要不要改量法交人裁。

### 處置

照編排者裁定「r4 還有 major 就停,不再破例」:本輪 36 條**不折、不放行**,處置待使用者裁(由編排者攤人)。帳上只記七席報告,不帶處置清單;處置閘照實判不過。

給人裁的選項(編排者整理,不是決定):
1. 斷言收法改成吃結構(呼叫頭最後成員名+接收者鏈正規化,扣除只看呼叫頭範圍),其餘 major 照席位修法折入,重開一個小迴圈。
2. 範圍再縮:FluentAssertions 多行、`Assert.Collection` 類、鏈尾長串寫進 `_TG_LIMITS` 承認抓不到,放行率改成到期人工讀帳判斷,先讓計劃落地。
3. 斷言收法整條比照約束式移出,另開小計劃。

## 給人裁的世界查證(2026-12-07,編排者 0b 要求;不動計劃)

- 現成分析器都不比原文:Roslyn 分析器拿語意模型解出「呼叫的是哪個方法」(`IInvocationOperation.TargetMethod`、`GetSymbolInfo` 得 `IMethodSymbol` 再比所屬型別),排版、`global::`、別名都不影響(https://learn.microsoft.com/dotnet/api/microsoft.codeanalysis.diagnostics.analysiscontext )。SonarSource 的 C# 規則判 `Should()` 後面有沒有接斷言、判測試有沒有斷言,也是解符號比已知型別清單(https://github.com/SonarSource/sonar-dotnet/blob/264f68802fd8dfc06259795f4232cbf00f57f0e7/analyzers/src/SonarAnalyzer.CSharp/Rules/AssertionsShouldBeComplete.cs 、https://github.com/SonarSource/sonar-dotnet/blob/befef4b6095f23e024c570bec1c640c83534a9a2/analyzers/src/SonarAnalyzer.CSharp/Rules/TestMethodShouldContainAssertion.cs )。NUnit.Analyzers、xunit.analyzers、FluentAssertions.Analyzers 的原始碼這次沒讀到,只查到它們是同一類 Roslyn 分析器(https://docs.nunit.org/articles/nunit-analyzers/NUnit-Analyzers.html 、https://xunit.net/xunit.analyzers/rules/ 、https://www.nuget.org/packages/FluentAssertions.Analyzers );Stryker.NET 也是在語法樹上變異、不改原文(https://stryker-mutator.io/docs/stryker-net/technical-reference/Mutation%20Orchestration%20Design )。我們零依賴、不跑 dotnet,語意模型這條路用不了。
- ast-grep 有不靠呼叫頭原文的寫法:關係規則 `has` 帶 `field`(https://ast-grep.github.io/reference/rule.html 、https://ast-grep.github.io/guide/rule-config/relational-rule.html )。編排者在 scratchpad 實跑 ast-grep 0.51.2:`kind: invocation_expression` → `has: {field: function, kind: member_access_expression, has: {field: name, regex: '^(Be|Equal…)$'}}`,多行 `result.Should()⏎.Be(1)`、`Assert⏎.Equal(4, y)`、`global::Xunit.Assert.Equal` 都收到,鏈尾 `.A().A()` 不收(輸出不再隨鏈長平方);泛型頭 `Assert.IsType<Foo>` 沒收到(名字節點是泛型名),正則要容 `<…>` 或改比裡面的識別字;接收者是不是 `Assert`/`Should()` 要再加一層 `has: {field: expression}` 判,這次沒實驗。
- 三個選項的代價與前例:
  1. 改吃結構(成員名+接收者兩層 `field` 判):前例最強(Roslyn 與 Sonar 都看「呼叫的是誰」,ast-grep `field` 是它在純語法層最接近的做法),上面實驗已證多行與 `global::` 可解;代價是規則表與扣除演算法要重寫、要再開一個迴圈,而且純語法仍分不出同名的非斷言方法(Sonar 靠語意模型才分得出)。
  2. 縮範圍、寫進 `_TG_LIMITS`:前例是本計劃已把約束式這樣處理;代價是承認漏報常見排版(Sonarr 語料 `Should()` 行尾接下一行有 35 行),防竄改比對對 FluentAssertions 專案打折,且第 3 輪的平方輸出問題仍在。
  3. 整條移出另開計劃:前例同約束式;代價是本計劃剩下的期望值比對幾乎沒有收法可用,實質等於延後整個比對,只先落地「沒被執行／跳過」那幾類。
