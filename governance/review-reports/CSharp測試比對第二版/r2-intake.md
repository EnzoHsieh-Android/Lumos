preflight-4: ran(首輪已跑,見 r1-intake.md;本輪是修正差異審)

# r2 收貨(2026-12-21,四席 sonnet:架構對齊、整合、正確性、邊界;材料 r2-snapshot.md + r2-delta.patch + r1-intake.md)

發現編號:架構對齊 A1–A8、整合 I1–I8、正確性 C1–C13、邊界 B1–B15,照各席報告的條目順序(id 在帳上加前綴 r2,例 r2A1)。機械三道:report-normalize(整合、邊界改格式)、quote-check(四席全錨;邊界席第一版沒寫引句,回頭請它只補引句、其他一字不改後重交)、refcheck(全 ok)。

## 機械重現(在 repo 根載入 scripts/lumos,不建檔)

| id | 命令(摘要) | 輸出 | 結果 |
|---|---|---|---|
| r2C3、r2B1、r2I6 | `_strip_c_comments('Assert.Equal("(", x);', csharp=True, keep_length=True)` 與加 `blank_strings=True` | 前者字串原樣 `"("`;後者 `" "` | HIT |
| r2C2、r2B4 | `_tg_call_parts('r.Should().NotBeNull().And.Be(5)')`;`_tg_call_parts('list[0].Should().Be(1)')` | `('Should', [], [('NotBeNull', [])])`;`(None, [], [])` | HIT |
| r2C1 | `_tg_call_parts` 讀 `Assert.Throws<ArgumentNullException>(…)` 與 `Assert.Throws<Exception>(…)` | 兩者相同 | HIT |
| r2B11 | `_rg_split_args('int a = 1 << 2, int b = 3', angle=True)` | 一整段沒切開 | HIT |
| 其他 | 對照程式段落(file:line 皆 refcheck ok)與席位原型量測 | — | 採信 |

## 依根因分組與處置(全部折入,0 放行、0 不採信)

- **組一 剝字串旗標(r2C3、r2B1、r2I6):** 判讀文字的呼叫補 `blank_strings=True`。
- **組二 前置處理指令清單(r2C4、r2B2):** 改成「去掉行首空白後以 `#` 開頭的整行」一律記下並抹空白,不列名單。
- **組三 掃描器細節(r2C5、r2B3、r2B9、r2B10、r2C12、r2B11、r2C13、r2B15、r2B7、r2C7、r2B14):** 成功後從方法結尾之後繼續、已收進某支方法的屬性區段不再當起點;同鍵第 n 次加 `#n`;`#if` 堆疊不平衡的處理;兩版任一版要退回就兩版都退回;屬性名比對用 search 不用 fullmatch;參數切分的角括號只在識別字後才算開;修飾字補 `partial` 等、回傳型別寫完整;類別路徑照 Kotlin `_tg_path_join` 上限;C# 的 `sig` 含回傳型別與參數列;S20 改量法與形狀。
- **組四 拆呼叫與斷言鏈(r2C1、r2C2、r2B4、r2C11、r2B13、r2A2):** C# 自寫 `_tg_cs_call_parts`(不沿用 `_tg_call_parts`):呼叫名可帶 `global::`、命名空間與泛型參數(泛型原文收進結果)、鏈上名稱可帶泛型、`.And`、`.Which`、`.Subject` 這類無括號屬性照接;主詞另由主詞往回收取;強斷言以方法名整字比;`Assert.That` 第二個引數是字串常值時當訊息;列出 Kotlin 判讀函式到 C# 對應函式的對照表。
- **組五 引擎複製 vs 掛語言(r2A1、r2A5、r2I8):** 不複製 `_tg_fn_cands`/`_tg_fn_findings`;改成一張語言表 `_TG_LANG_OPS`(先例:`_CHOICE_LANGS` 一語言一列的登錄表),兩支函式照表取語言相關的判讀函式與說明覆寫;`_TG_WHY_CS` 併進表裡;快照候選按目錄判語言帶進 `_tg_cand`。
- **組六 誠實層落地(r2I1、r2B5、r2B6、r2A4、r2A8、r2I7):** `.cs` 的讀取另開一筆額度、不算進 `_TG_MAX_TOTAL` 與紅燈版的 consumed,不是測試檔的內容讀完即丟;`_tg_cs_compared` 改成「範圍 + 截止時間 + memo」、批次讀、怪檔名與 `_tg_kind` 排除先濾、新增看新版、刪除看舊版、改名看兩版、逾時或例外回 None(全部照列)、跟 memo 共用;家是 test-guard。
- **組七 規則細節(r2C6、r2C8、r2B8、r2C9、r2B12、r2C10):** `return` 外層大括號的控制敘述關鍵字清單;資料列內容含 `ExpectedResult =`;`using static` 的無類別名呼叫要求前面不是 `.`、不是本檔宣告的方法;Shouldly 改成固定字首樣式。
- **組八 文件與回頭行(r2I2、r2I3、r2I4、r2I5、r2A3、r2A6、r2A7):** 補點名 `t_code_loop_block_still_says_unseen` 並要求改前 grep 全列;結案標記帶日期;`_TG_LIMITS` 以元素為句、逐句分類寫進計劃;另列五處會變假的文件;REVISIT 改帶日期;函式改名 `_tg_cs_attr_name`、`_tg_pairs(key=…)`。

## 先查世界

- PRIOR-ART:組四 —— FluentAssertions 幾乎每個判斷都回 `AndConstraint`,`.And` 接下一個判斷、`.Which` 取子物件再 `.Should()`(https://xceed.com/documentation/xceed-fluent-assertions-for-net/FluentAssertions~FluentAssertions.AndWhichConstraint`2.html 、https://github.com/fluentassertions/fluentassertions/wiki/Design-Guidelines);所以鏈要能跨無括號屬性。
- 方向:對 — 詞法層掃描(不做完整語法分析)是現成工具讀 C# 的常見做法:PMD 的重複程式偵測器對 C# 只用詞法分析器切記號(https://docs.pmd-code.org/latest/pmd_devdocs_major_adding_new_cpd_language.html 、https://docs.pmd-code.org/snapshot/pmd_languages_cs.html);Kotlin 比對同樣是文字判讀。兩輪的 major 都是「算法某一步沒寫到」,不是方向錯;改法是把缺的步驟補齊,並由實作的測試先行驗每個例子。
- PRIOR-ART:組七 —— NUnit `[TestCase(12, 3, ExpectedResult = 4)]` 的 ExpectedResult 是那一列的預期值(https://docs.nunit.org/articles/nunit/writing-tests/attributes/testcase.html);所以資料列內容要含它。
- PRIOR-ART:組五 —— 專案內一語言一列的登錄表先例 `_CHOICE_LANGS`(scripts/lumos 選擇點那段);採用同形狀的 `_TG_LANG_OPS`,不另開第二張說明表。
