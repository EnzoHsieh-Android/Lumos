# r7 收貨紀錄(CSharp綁定測試讀結果檔)

破例第七輪(使用者 2026-12-07 親裁「再跑第 7 輪(推薦)」,帳上已記 `cap-decision extra-round`,跑滿回顧補了 r6 並重記),只審 r6 折入差異 `r7-delta.patch`(115 行)。編制同 r6:正確性與架構對齊兩席,全新、sonnet;外家未派,結論是「只有同一家模型審過」。

## 席位收貨(兩席全部交回後一次寫入)

審材:`r7-snapshot.md`(sha256 92a6f5bbf9253ccb0faec15707c6ff11e7dce0b77cc4835c9955b0043d164642,431 行;LUMOS-SPEC `38f4714153292859025babe225d696a039863f75`)。報告從逐字稿原文存檔。

席位與報告:正確性 6 條(major 2)、架構對齊 5 條(全 minor)。

收貨四道:
- report-normalize:兩份都已是正規化格式。
- quote-check:兩份全數錨定。
- refcheck:正確性 ok 2、架構對齊 ok 11,missing 0。
- seat-check:派工單沒列材料清單,vacuous 豁免(只觀測)。

編號:c=正確性(報告條目序號)、a=架構對齊(報告條目序號)。

## 編排者重現

| id | 做法 | 結果 |
|---|---|---|
| c1 | 讀計劃判定表:第 4 列 `limits` 不是空的 → `over-limit`,排在第 6 列 `no-match` 前;預期值表 S11 名字超長那列寫 `no-match`、又寫 `limits` 多一個鍵 | HIT:兩處互相矛盾,照寫實作必有一邊錯 |
| c2 | 用現行 `_choice_strip("csharp", …)` 與 `_choice_top_level(…, "csharp")` 實跑 `Ns.Fx(O'x)+Inner(O'y)` | HIT:回 `Ns.Fx`(單數個 `'` 的 `Ns.Fx(O'x)+Inner` 現行也回 `Ns.Fx`,計劃新增的「引號沒關」回報要靠掃完時判) |
| c3 | 同上實跑 `Param(a]b(1)` | HIT:回 `Paramb` |
| a4 | 同 c2 那支實跑思路:`_choice_strip` 把註解換成等長空白 | 架構對齊席實跑 `Foo(1)//x` 得 `Foo` 加空白;編排者未另跑,讀 `_choice_strip` 原文與說法一致 |

## 判讀

- c1(major):成立。名字超長的新鍵不能落判定表第 4 列,也不能套 `_choice_trx_limit_note` 的「沒讀、當作沒有」那句(≈a2、c4)。
- c2(major):成立。同一類(引號與括號判讀把內層測試誤算成外層)r6 c3 才折過一次,這是第二次被打穿。
- c3(minor):成立,四種括號共用一個深度、不查種類。
- c4≈a2(minor):成立,見 c1。
- c5(minor):成立,效能數字只算一欄一次,兩欄都長時加倍;沒有平方級。
- c6(minor):成立,差異外的歷史句還寫「從第一個 `(` 截斷」;另提自訂 `TestName="Add(1)"` 正規化成 `Add` 會誤中真的 `Add`,同屬自訂名字天花板。
- a1(minor):成立,呼叫端要寫死 `"csharp"`,漏傳會用 Kotlin 規則。
- a3(minor):成立,上限常數改用 `_CHOICE_` 前綴、放在讀結果檔那區的常數旁。
- a4(minor):成立,輸出要去頭尾空白,回報不成對的形式(回傳元組或旗標)要寫明並進 S11。
- a5(minor):成立,「只呼叫一次」要寫明數的是哪一個函式、每個欄位各一次。

## 先查世界

- PRIOR-ART:查「NUnit test adapter TestNameParser parse parameterized test name parentheses quotes FullyQualifiedName」。微軟 vstest RFC 0017 明寫各轉接器的 FullyQualifiedName 格式從沒統一、VS 不能依賴它,所以另立 `ManagedType`、`ManagedMethod` 兩個獨立屬性(https://github.com/microsoft/vstest-docs/blob/master/RFCs/0017-Managed-TestCase-Properties.md);vstest 另有 `ManagedNameParser` 專門拆這種名字(https://source.dot.net/Microsoft.TestPlatform.AdapterUtilities/ManagedNameUtilities/ManagedNameParser.cs.html);NUnit 自己的 `TestNameParser` 也曾因參數帶逗號拆錯(https://docs.nunit.org/api/NUnit.Common.TestNameParser.html、https://bugs.launchpad.net/bugs/492386)。
- 方向:判不準 — 世界的做法是「不從顯示名字反解,改讀轉接器另給的結構欄位」;結果檔(trx)裡有沒有帶這兩個欄位、NUnit 轉接器有沒有填,本輪沒驗。查了上面那組詞,一次 standard 搜尋。

## 處置

11 條全折(major 2、minor 9),沒有放行;怎麼折(在現行做法上補,或改形狀)交使用者裁,裁定後再折進計劃。
