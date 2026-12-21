severity: major

整份最高 severity 是 major。blocking 共 2 條(F1、F2),另有 4 條 minor。

我在 repo 根載入 `scripts/lumos` 實跑過幾個樣本,沒改任何檔。

## F1　測試屬性名比對用 `re.search`,讓 `[SlowTest]` 這類自訂屬性也被當成測試屬性
severity: major
blocking: 是(實作照寫會跟〈不做〉、S18 直接矛盾,並讓不是測試的方法進比對)
- spec 段落:〈用詞〉C# 測試檔,這一段是第二輪組三「屬性名比對用 search 不用 fullmatch」新補的。
- 問題:`_cs_test_attr_pattern()` 的樣式沒有錨在開頭,尾端是前瞻 `(?=[\s(\],])`。用 `re.search` 比對時,名字裡任何位置出現 `Test`、`TestCase`、`TestMethod`,後面緊接 `]`,就算中。
- 結果:`SlowTest`、`IntegrationTest`、`TearDownTest`、`MyTestCase`、`DisabledTestMethod` 都會被認成測試屬性。
- 矛盾處:〈不做〉明寫「名字不以 `Fact`、`Theory` 結尾的認不到」,S18 也要求「用自訂屬性的測試檔照列沒比過」。依這句規格實作,這兩條都做不到。
- 影響:`[IntegrationTest] public void X()` 會被切成測試方法、整支檔被當成 C# 測試檔比。
- 驗證:實跑 `re.search(p, n + "]")` 與 `re.match(p, n + "]")` 對照。

| 名字 | `re.search` | `re.match` |
|---|---|---|
| `SlowTest` | True | False |
| `IntegrationTest` | True | False |
| `TearDownTest` | True | False |
| `MyTestCase` | True | False |
| `DisabledTestMethod` | True | False |
| `Skip.Fact` | True | True |

- 修法:改用 `re.match`(錨在開頭),並補 `SlowTest` 不算的預期值列與測試。

引句:「名字比對用 `re.search(_cs_test_attr_pattern(), 名字 + "]")`」

file: `scripts/lumos:6695` `_cs_test_attr_pattern` 的樣式只有尾端前瞻、沒有開頭錨,不是為 `search` 設計的。

## F2　C# 的 `mbody` 只含本體,但共用規則引擎假設 `mbody`、`raw`、`decl` 對齊
severity: major
blocking: 是(會靜默切錯敘述與行號,規格沒定義對齊關係,實作者很可能只照字面做)
- spec 段落:〈範圍〉第 2 項「切方法」的資訊欄位,與第 4 項「語言表」。
- 問題:規格說欄位「同名」,又寫 C# 的 `mbody` 只含方法本體、不含參數列,卻沒定義 `raw` 與 `decl` 在 C# 的語意。Kotlin 的 `mbody` 是宣告行起的剝註解字串,`raw` 是同一批行的原文,兩者逐字元對齊。
- 共用引擎對這個對齊的依賴:
  - `_tg_line_of` 回傳 `f["decl"] + mbody 內的換行數`,假設 `mbody` 偏移 0 就在 `decl` 那一行。
  - `_tg_fn_findings` 用 `mbody` 切出的偏移去切 `raw`。
  - `_tg_statement_spans` 也是同樣做法。
  - `_tg_conditional` 直接以 `f["mbody"]` 為 `sb`。
- 若 C# 的 `mbody` 從 `{` 起算、`raw` 從宣告行起算,敘述原文會切錯位置,候選行號會偏掉。多行參數列或多行屬性最明顯。
- 規格〈範圍〉第 3 項的對照表列了十幾個判讀函式,沒列這個欄位對齊的不變量。
- 修法:規格寫死「`raw`、`mbody` 同一起點、同長度,`decl` 是 `mbody` 偏移 0 所在行」。若堅持 `mbody` 不含參數列,就要同時規定 `raw` 與 `decl` 跟著從本體起算。
- ⚠ 實際會錯多少取決於實作者怎麼選,但規格現在兩種都讀得通,所以標 major。

引句:「`mbody` 只含方法本體,不含參數列」

file: `scripts/lumos:69947` `_tg_line_of` 的偏移假設。
file: `scripts/lumos:70338`-`70339` 用 `mbody` 偏移去切 `raw`。
file: `scripts/lumos:69166` 同樣的偏移切法。
file: `scripts/lumos:69116` Kotlin 的 `mbody`、`raw` 取自同一組行。

## F3　`_tg_fn_cands` 的共用早退與 `expected=` 分支沒說怎麼分語言
severity: minor
blocking: 否(實作時看程式碼就會撞到,不會靜默放行錯誤行為,但規格漏列)
- spec 段落:〈範圍〉第 4 項「哪些測試要判」。
- 問題:規格要求「只有 `ifs`/`cls` 變 → 只判 `tq/not-run`」,但沒說這要改共用的 `_tg_fn_cands` 開頭早退。現行寫法是 `sig`、`annot` 相同就整個 return。
- 另一個漏列:`_TG_EXPECTED_ANN.search(f["annot"])` 那段 Kotlin 專屬的「新加 `expected=` 算跳過」,規格沒說 C# 要不要略過。
- 後果:C# 的 `annot` 含字串原文,例如 `[InlineData("expected = 5")]`,會誤報 `tq/skip-added`。

引句:「只有 `ifs` 或 `cls` 變了(本體與屬性都沒動)→ 只判 `tq/not-run`」

file: `scripts/lumos:70360` 早退條件。
file: `scripts/lumos:70366` `expected=` 分支。

## F4　「任何 Kotlin/Java 專案都會跑」那句不在 `06-代碼審與推送.md`,在測試品質標準
severity: minor
blocking: 否(文件會留一句假話,不影響行為)
- spec 段落:〈範圍〉第 7 項「其他寫死 Kotlin/Java 的字樣一起改」。
- 問題:規格把那句寫成 06 檔的兩格。實際上它在 `skills/lumos-project-notes/commands/test-quality-standard.md` 第 43 行的「升級說明」。06 第 31 行只有「(只認 Kotlin/Java)」。
- 後果:實作者在 06 grep 不到這句;而〈範圍〉第 8 項對標準文件只補了「抓什麼」與「抓不到」,這句會被漏掉,變成假話。
- 還要注意:改 06 候選那格時,`t_test_signal_docs_wired` 的 `notes06` 檢查要求保留子字串「斷言全在條件或回呼裡的新測試(`tq/conditional-assert`)」。規格只提醒了 `tg_node` 那一行。

引句:「`skills/lumos-project-notes/commands/06-代碼審與推送.md` 講作弊候選」

file: `skills/lumos-project-notes/commands/test-quality-standard.md:43` 升級說明。
file: `scripts/test_lumos.py:140067` `notes06` 的必要子字串。

## F5　C# 的額度獨立,但規格沒說主 `_tg_read` 要把 cs 列排除
severity: minor
blocking: 否(用「另開一次讀」可推出意圖,但沒明寫)
- spec 段落:〈範圍〉第 1 項 `_tg_analyze`。
- 問題:規格承諾「改了大量 C# 正式碼不會擠掉 Kotlin 測試檔的額度」。現行 `_tg_analyze` 對所有 `rows` 做一次 `_tg_read`,`consumed` 也是對該結果全部求和。
- 後果:不把 `cs` 列從這次讀取與 `consumed` 排除,承諾就不成立。
- 修法:規格補一句「`cs` 列不進主 `_tg_read` 與 `consumed`」。

引句:「所以改了大量 C# 正式碼不會擠掉 Kotlin 測試檔的額度」

file: `scripts/lumos:69737` 主 `_tg_read` 讀全部 `rows`。
file: `scripts/lumos:69764` `consumed` 對全部讀入內容求和。

## F6　「沒比過」清單與比對用的範圍不一定是同一段
severity: minor
blocking: 否(只在範圍起點早於分岔點時才會多放行幾支,罕見)
- spec 段落:〈範圍〉第 7 項 `_tg_cs_compared`。
- 問題:規格說三個呼叫端傳同一段範圍,所以清單跟它判的是同一段。但這只保證「清單」與「`compared`」同範圍,不保證與實際比對範圍相同。
  - `cmd_test_guard` 比對與誠實層都用 `used..tip`,一致。
  - `lint-new` 文字輸出傳原始 `diff_range`,而閘裡的 `_lint_new_guard` 先經 `_tg_start` 縮到分岔點。
  - 代碼審的 guard 格同理。
- 後果:範圍起點早於分岔點時,分岔點之前的 `.cs` 測試檔會被算進 `compared`,不列「沒比過」,但其實沒被比。
- 另外,規格沒說 `rng` 字串(可能是三點寫法)要怎麼拆成 base 與 head。

引句:「三個呼叫端(`cmd_test_guard`、`lint-new` 文字輸出、`_codeloop_unseen_step` 的 guard 格)都用自己傳給 `_unseen_files` 的同一段範圍與同一個截止時間呼叫它」

file: `scripts/lumos:51727` `lint-new` 文字輸出傳原始 `diff_range`。
file: `scripts/lumos:55979` 閘內比對先經 `_tg_start`。
file: `scripts/lumos:70803` `cmd_test_guard` 兩邊都用 `used..tip`。

## 已確認沒問題的
- 計劃點名的測試都存在:`t_code_loop_block_still_says_unseen`、`t_honest_test_guard_names_unseen_cs`、`t_honest_test_guard_unseen_list_capped`、`t_lint_new_says_cs_tests_not_compared`、`t_tq_guard_cli_contract`、`t_tq_guard_skip_added`、`t_test_signal_docs_wired`。
- 元組拆包點正好四處:`_tg_test_rules` 兩處(`scripts/lumos:69839`、`69841`)、`_tg_renames`(`69858`)、`_tg_rb_compare`(`70663`)。
- `_TG_LIMITS` 現有 14 個元素,逐一分類的數目對得上。
- `_strip_c_comments` 確有 `blank_strings`、`keep_length`、`csharp` 三個參數。
- `#region Don't …` 的撇號不會讓剝註解吃掉後面的程式。
- 呼叫 `_unseen_files` 的地方就是三處:`scripts/lumos:51727`、`70803`、`106373`。
- 我沒查證〈依據來源〉裡的外部網址與論文,也沒驗 `IgnoreIf`、`OSCondition` 的屬性真實性(⚠ 判不準)。

## 第二輪各組驗收
| 組 | 結果 | 說明 |
|---|---|---|
| 組一 剝字串旗標 | 過 | |
| 組二 前置處理指令 | 過 | |
| 組三 掃描器細節 | 沒過 | 新增的「用 search」引進 F1 |
| 組四 拆呼叫與斷言鏈 | 過 | |
| 組五 引擎掛語言 | 沒過 | 欄位對齊不變量沒寫(F2),共用早退沒說(F3) |
| 組六 誠實層落地 | 過 | 帶 F5、F6 兩條 minor |
| 組七 規則細節 | 過 | |
| 組八 文件與回頭行 | 過 | 帶 F4 一條 minor |

最嚴重 severity:major;blocking 共 2 條(F1、F2);第二輪八組中 6 組過、2 組沒過(組三、組五)。
