# r1 收貨紀錄(CSharp測試守衛)

## 席位收貨(六席全部交回後一次寫入)

審材:`r1-snapshot.md`(sha256 cba97567370e8ada483a09b2d3f7ce4349e421b7bcde2f21beb8475a04ea8cb5,482 行)。

席位與報告(全部 sonnet;外家未派,結論是「只有同一家模型審過」):正確性 7 條(major 4)、回滾 9 條(major 6)、架構對齊 5 條(major 2,另 ⚠ 4 條交編排者)、資源併發 10 條(major 4)、邊界 14 條(major 8)、整合 18 條(major 4)。共 63 條,major 28。

圖譜鏡頭:派工前一刻 `dispatch-lens --spec` 算一次約 11 秒(設計審鏡頭不印快取命中字樣);六席逐字稿都有「lumos 自動附加」段,鏡頭附上了。

收貨三道:
- quote-check:五份全數錨定;整合席 22 句裡 2 句短於 10 字下限(#18「判法照第三版丙」、#19「任一個通過就算」)。兩句逐字在凍結快照裡(各 3 處、1 處,grep 計數),所屬條目 I14、I15 由編排者機械重現後採信,見重現表。
- refcheck:五份 missing 0;架構對齊席 missing 2,是 `configs/ast-grep/csharp-test-guard/`(計劃要新建)與 `configs/ast-grep/csharp-choice/`(選擇點那批,還沒進主線,派工詞已說明),都是已知。
- seat-check:派工單沒列材料清單,六份都是 vacuous 豁免(只觀測)。
- report-normalize:六份都已是正規化格式。

編號:C=正確性,RB=回滾,A=架構對齊,R=資源併發,B=邊界,I=整合;數字是該席報告裡的序號。

### 指定題對照(設計審前掃描點到的,交席位判)

| 題 | 內容 | 席位判 | 對應條目 |
|---|---|---|---|
| O1 | 〈要人裁〉五 `notes_filtered` 字面 | 成立(minor) | C5 |
| O2 | 檔名非 UTF-8 的 `.cs`、提前分流、四之二衝突 | 成立(major) | B1;I12 同根 |
| O3 | 「乙放掉真刪除 3 支」歸因 | 不成立(歸因正確) | 無;編排者重現見下表 |
| O4 | 期望值位置對 `CollectionAssert.Contains` 等不成立 | 成立(major) | C4;I13 同根 |
| O5 | 〈實務隱患〉併發那一行 | 成立(minor) | R6 |
| O6 | 範圍 10 照遺失的工作十三補丁 | 成立(major) | I3 |

資安稿(`Sec.md`)核心命中 2-1、2-2、3-1:三條講的都是「資安證據要證明規則活著」,屬 lands_in 為 `Systems/安全證據閘` 的那份計劃,不屬第 3 層這份;這份不收,歸那一份的設計審。

### 編排者重現(佐證通道)

| id | 席位宣稱 | 重現命令 | 結果 |
|---|---|---|---|
| C2、I4 | `_RAN_EVIDENCE` 有多個讀者取 `spec["re"]`,且 `_codeloop_guard_verdict` 用它決定跳不跳過濾冒煙 | `grep -n "_RAN_EVIDENCE" scripts/lumos` | HIT:讀者在 `_ran_evidence_*` 三處(取 `spec`)與冒煙判斷一處(`if _RAN_EVIDENCE.get(...)`) |
| I2 | `.cs` 進 `_TG_SRC_EXTS` 後,誠實層把 `.cs` 正式碼也當已認得 | `grep -n "_unseen_files(.*_TG_SRC_EXTS" scripts/lumos` | HIT:兩處都以 `_TG_SRC_EXTS` 當「已認得」、kind 給 any |
| C1、A1、B11、I15 | 主線沒有 `_test_ref_method`;l2b 有 `_choice_cs_bound_hit`、`_choice_cs_no_result` | grep 主線與 l2b `scripts/lumos` | HIT:主線無 `_test_ref_method`;l2b 三個函式都在 |
| I10 | 綁不存在的名字走懸空,不走結果檔 | 讀 `_run_bound_tests` 的 `status != "real"` 分支 | HIT:直接回 red「懸空」 |
| R1、I17 | `cmd_test_guard` 呼叫 `_tg_analyze` 不帶截止時間 | 讀 `cmd_test_guard` | HIT:`_tg_analyze(root, used, tip)` 無 deadline |
| I8 | 有兩支既有測試釘住 `_tg_rb_entry` 讀 `_TG_SRC_EXTS` 與誠實層唸法 | grep 兩支測試名 | HIT:`t_honest_tg_rb_entry_reads_src_exts`、`t_honest_test_guard_names_unseen_cs` 都在 |
| B4 | 巢狀類別讓 ast-grep 輸出隨深度平方成長 | ast-grep 0.51.2 對 1500 層巢狀 `class`(檔 22,900 位元組)跑 `run -p 'class $A { $$$ }' -l cs --json=compact` | HIT:輸出 52,490,624 位元組(輸入的 2,292 倍),常駐記憶體 65,601,536 位元組 |
| B9 | 原型 `split_args` 在跳脫引號、三引號字串、三元運算式切錯 | 從 evidence 的 `cs_tg_v3b.py.txt` 取出 `split_args` 跑三個輸入 | HIT:`"a\"b,c", x` 切成兩段且斷在字串內;`"""a"b""", x` 只剩一段;`1, x<y?1:2` 第二段被截 |
| B2 | 檔內有空字元時 git 只回二進位不同、沒有逐行差異 | 臨時 repo 改一支含 `\0` 的 `.cs`,`git diff -U0 --no-ext-diff` | HIT:只印 `Binary files a/a.cs and b/a.cs differ` |
| C3 | MSTest 沒標 `[TestClass]` 的抽象基底類別,其測試經衍生類別照跑,計劃會誤擋 | 讀微軟 MSTest 分析器 MSTEST0030 與 MSTest 撰寫頁 | HIT:基底類別自己不跑、方法繼承到有 `[TestClass]` 的衍生類別照跑(https://learn.microsoft.com/dotnet/core/testing/mstest-analyzers/mstest0030、https://learn.microsoft.com/en-ca/dotnet/Core/testing/unit-testing-mstest-writing-tests) |
| C4、I13 | `CollectionAssert.Contains` 集合在前、元素在後;兩家 `StringAssert` 順序相反 | 讀官方簽名 | HIT:MSTest `CollectionAssert.Contains(collection, element)`、`StringAssert.Contains(value, substring)`(https://learn.microsoft.com/en-us/dotnet/api/microsoft.visualstudio.testtools.unittesting.collectionassert 、https://learn.microsoft.com/nl-nl/dotnet/api/microsoft.visualstudio.testtools.unittesting.stringassert.contains);NUnit `StringAssert.Contains(expected, actual)`、`CollectionAssert.Contains(collection, expected)`(https://docs.nunit.org/articles/nunit/writing-tests/assertions/classic-assertions/String-Assert.html 、https://docs.nunit.org/articles/nunit-analyzers/NUnit2049.html) |
| O3 | 3 支是乙單獨放掉還是甲乙合計 | 讀 `evidence/w35/out/analysis.txt` 的規則列 | MISS(計劃歸因正確):甲 `sample_true_dropped` 是空的;乙單獨 3 支(看不出理由 1、重複清理 1、專案撤掉 1);甲加乙也是這 3 支 |
| I14 | 丙版原型不在卷證,只有乙版 | `ls evidence/w35/tools/` | HIT:只有 `cs_tg_v3b.py.txt` |
| I15 | 範圍 10 同名跨類別「任一個通過就算」跟 l2b 讀法不同 | 讀 l2b `_choice_cs_bound_hit` | HIT:l2b 對到兩個以上類別要求全部執行過 |
| I3 | 工作十三補丁不在卷證 | `ls evidence/` 與 scratchpad | HIT:evidence 只有 w17、w35、w36、w51-narrow;工作十三資料夾已不在 |

其餘條目(C5–C7、RB1–RB9、A2–A5、R2–R10、B1、B3、B5–B8、B10、B12–B14、I1、I5–I7、I9、I11、I12、I16、I18)都是讀計劃本文、或讀席位附的 file:line 就能確認的文件問題或缺漏,編排者逐條讀過,全部成立,不另列命令。

### 判讀

- 觀察與判準分開:
  - RB6 的觀察(推得出去的候選在 block 專案必然已放行)成立;判準「改成閘裡記每次擋、放行、修掉」是一種解,折法改成補資料來源,不指定唯一解。
  - R4 的觀察(上限是 Gradle 校準值、沒在大套件量過)成立;判準「另訂上限或退回主控台文字」裡,退回主控台文字會把中文語系誤判帶回來(〈要人裁〉七已否決),不採。折法:超限照實講是上限、給下一步,加回頭條件量真專案。
  - RB8 ⚠(「只拿掉尾巴會假綠」是否成立):計劃〈依據來源〉第 266 行的依據是新測試平台不理 `--filter` 照印 `Passed: 3`,這個情況拿掉尾巴確實假綠;舊測試平台對不到測試時沒有 `Passed` 行,不假綠。兩者都成立,折法是把條件寫清楚、註明依據(工作十)已不可重驗。
- 架構對齊 ⚠ 四條:
  - `strict_utf8` 讀法:跟 B14 同根,折法是 C# 那一路另取位元組做嚴格解碼,不從換字元結果反推。
  - 只提醒清單與 `unseen` 兩個來源:是已裁需求造成的形狀;判不出既有做法可對,寫成已知分歧並由 I1 的資料通道定義收口。
  - ast-grep 切與正則切兩套:計劃〈舊否決比對〉已明寫繞開理由,判不出偏離,不改。
  - 規則包節點拆分:Kotlin 兩個規則包同一篇 `kotlin規則包`;C# 照 Kotlin 慣例併進 `Systems/csharp規則包`(選擇點那批合併後就在主線),不另開。
- 重複報的同一件:C1=A1=B11=I15(結果檔比對語意);C2=I4(證據表讀者);C4=I13(期望值位置);B1=I12(檔名分流,O2);B7=R3(自訂屬性與粗篩);B8=R9(正式碼占讀檔額度);R1=I17(逾時數字);B3=R2(逾時歸剖不出);RB9=I16=R7(依賴選擇點那批);C7=B10=I11(`TEST_METHOD_RE` 擴充);B13=I14(丙版原型)。各席各記一條,折法相同。

### 先查世界

這是本計劃第一輪設計審,沒有「上一輪也出現過」的組,不寫方向行。

- 組一(綁定測試讀結果檔;C1、C2、A1、B11、I3、I4、I10、I15、I18、R4):PRIOR-ART: 微軟 dotnet test 與 TRX 記錄器文件——`--logger "trx;LogFileName=…"` 不給檔名就自動取唯一名、`--results-directory`/`ResultsDirectory` 指結果夾,新測試平台改用 `--report-trx`(https://learn.microsoft.com/en-us/dotnet/Core/tools/dotnet-vstest 、https://learn.microsoft.com/da-dk/dotnet/core/tools/dotnet-test-mtp 、https://feed.nuget.org/packages/Microsoft.TestPlatform.Extensions.TrxLogger/)→ 採用:沿用選擇點那批已照這套文件寫好的跑法與比對(`_choice_trx_read`、`_choice_cs_bound_hit`、`_choice_cs_no_result`、語言表 `run_env`),不另寫第二套。
- 組二(`TEST_METHOD_RE` 擴充;C7、B10、I11、RB2):PRIOR-ART: NUnit 與 MSTest 官方屬性頁(`[Test]`、`[TestCase]`、`[TestCaseSource]`、`[TestMethod]`、`[DataTestMethod]`,屬性可省 `Attribute` 尾、可帶命名空間)→ 採用:照官方屬性清單寫,屬性引數可含一層方括號;`TestCaseSource` 單獨出現算測試(NUnit 文件如此),範圍 1 與範圍 10 統一。
- 組三(資料通道與誠實層;I1、I2、C6、RB1、A4):本 repo 程式碼就是依據(`_tg_analyze`、`_codeloop_unseen_step`、`_cl_ok_forward_re`),沒有外部做法可比。
- 組四(剖不出、逾時、檔名、二進位;B1、B2、B3、R2、B14、I12、A3):PRIOR-ART: git 文件說明差異遇二進位只報檔案不同(https://git-scm.com/docs/gitattributes 的 diff 屬性節);SARIF 規格把「工具沒跑完」與「結果」分開回報(toolExecutionNotifications,https://docs.oasis-open.org/sarif/sarif/v2.1.0/sarif-v2.1.0.html)→ 採用:逾時與輸出超限另立原因代碼、只報不擋,不跟語法錯誤混在一起;沒有逐行差異時當成改到(延續四之一甲的保守方向)。
- 組五(資源與上限;R1、R3、R5、R6、R8、R9、R10、B4、B7、B8、I17、A2):PRIOR-ART: ast-grep 官方說明 `--json` 每筆命中帶節點原文(https://ast-grep.github.io/reference/cli.html);編排者實測巢狀類別輸出爆量(上表 B4)→ 採用:共用選擇點那批的掃描器(含工具路徑解析、輸出上限、常駐記憶體看門、收尾登記),用 `git grep -l` 先篩出含測試屬性字樣的檔、只讀那些檔的內容。
- 組六(判讀規則形狀;C3、C4、C5、B5、B6、B9、B12、B13、I5、I6、I7、I13、I14):PRIOR-ART: 微軟 MSTEST0030(抽象基底類別)與上表官方簽名;Roslyn 語法樹把引數切成 `argument_list` 節點,不靠字元掃描 → 採用:引數用 ast-grep 的引數節點切;期望值位置逐個 API 列表,依 `using` 判框架。
- 組七(回退與量測;RB1–RB9、I9、I16、R7):PRIOR-ART: Martin Fowler 談功能開關退場——拿掉開關要連設定、用到它的程式與只為它寫的測試一起清(https://martinfowler.com/bliki/FeatureFlag.html)→ 採用:〈回退〉逐項列出連帶物(誠實層字樣、測試、KEY 行、決策、REVISIT、放行檔裡的 C# 條目),並補量測的資料來源。

### 處置

- 折入(63 條):C1–C7、RB1–RB9、A1–A5、R1–R10、B1–B14、I1–I18。折入規格:`r1-fold-spec.md`(同目錄)。
- 放行:無。
- 重現不到而沒折沒放行:無(refuted-set none)。O3 不是席位的 finding(席位判不成立),編排者重現同意,不改歸因。
- finding-kind:全部 spec(被審文件缺陷)。

### 列給對方會談(代決的工具內部取捨,待使用者複核)

以下都是編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核:

1. 綁定測試讀結果檔沿用選擇點那批的跑法與比對,同名跨類別要求全部執行過(不再「任一個通過就算」)。
2. 結果檔超過上限:判沒證據、訊息講明是上限並教人收窄篩選;不退回看主控台文字;加回頭條件量真專案的結果檔大小。
3. 逾時、輸出超限另立原因代碼、只報不擋;git 給不出逐行差異時當成改到(擋)。
4. MSTest、xunit 的抽象類別不套「沒有 `[TestClass]`」「類別不是 public」兩個理由。
5. 期望值位置逐個 API 列表、依 `using` 判框架;判不出框架時兩個位置都當期望值(多報不漏報)。
6. 規則包說明併進 `Systems/csharp規則包`(照 Kotlin 一篇管兩個規則包),不新開節點;實作前提是選擇點那批先合進主線。
7. `TEST_METHOD_RE` 的擴充在綁定測試那一半退回時保留(它讓 NUnit、MSTest 綁得上,退掉會讓期間綁的全部懸空)。
