severity: minor

審查範圍是 r2-pack-D2 與 r2-pack-C2,修補鏡頭是修前 07e659930 到修後 beffb40f6。我沒有改 repo,臨時目錄已用派工詞給的整行字面指令刪除。順手刪了我誤放在 `/tmp/lumos-seat-work/names.txt` 的一個自己建的單檔。

## 已機械核對、無問題的項目
- **測試名**:D2 與計劃所有 `[test:]` 在 `scripts/test_lumos.py` 都存在。
- **lint**:11 篇改到的筆記 `lumos lint` 全是 0 問題。
- **簽名基準**:`governance/anchor-baseline.json` 的 test_lumos.py 雜湊與 beffb40f6 的檔一致。
- **型錄自檢**:C# 自檢輸出「選擇點表 47 列,乾節點規則 3 列,問題 0 個」,Kotlin 自檢「規則 227 條,問題 0 個」。拿掉 `--first CS-4` 時會正確報「比較列 CS-4 …沒有項目」。
- **文件宣稱對程式**:以下全部對得上。
  - 開跑前檢查四樣、五個環境變數與暖身逾時三者取大
  - `TreatNoTestsAsError` 提示字面、「沒有讀到任何測試結果」原因字面
  - 「略過(自動產生的檔)」與「編碼不是 UTF-8」的字樣
  - 生效日讀法、宣告判斷
  - SKILL 兩段 JSON 範例可被 `json.loads` 解析
  - 退版用的 grep 能抓到 `類別.方法` 綁定
- **家與反引號**:`csharp規則包.md` 的 about_code 與 `configs/ast-grep/csharp-choice` 實際 15 個檔、`skills/csharp-idioms` 2 個檔一一對上,無越界反引號路徑。
- **殘留**:快照差異裡沒有 `governance/residual-index.json` 變動,也沒有 `residual-ask` 治理帳列。
- **相關測試**:`-k` 子集全綠。跑了 t_cs_choice_honest_layer、t_cs_choice_r1fix(65 支)、t_guard_kill_rc_precedence、t_guard_kill_json_purity、t_bound_tests_g、t_cs_choice_method_segment、t_cs_choice_requirement。

## Findings

1. 測試檔判法改了,三處文字沒跟上
   歸因:有證據的修復回歸(程式改了、文件沒改)
severity: minor
   blocking: 否
   引句:「以大寫 T 的 `Test` 或 `Tests` 結尾就算(`OrderServiceTest.cs`、`MyApp.Tests/Orders/PricingFacts.cs`、`UITests.cs` 算;`Latest.cs`、`Contest/Foo.cs` 不算)」
   - 這句在 `skills/csharp-idioms/SKILL.md`。另外 `Systems/test-guard.md` 寫「路徑段或檔名以 Test、Tests 結尾」,計劃的依據表寫「名字以 `Test`、`Tests` 結尾」。
   - 修後 `_cs_choice_test_name` 多了兩條規則:以 `.` 切開後任一分段結尾是 Test 或 Tests,或等於 `Testing`、`TestUtilities`、`TestUtils`、`TestHelpers`、`TestCommon`、`TestSupport`、`TestFixtures`。
   - 照文件做,`src/Shop/Testing/Fake.cs`、`src/Shop/Order.Testing.cs` 以為會被挑壞法,實際被當測試檔靜默略過。
   - 重現(`_cs_choice_test_name` 單獨執行,兩版同一批輸入):

     | 輸入 | 修前 | 修後 |
     |---|---|---|
     | `src/MyApp.Tests.Common/B.cs` | False | True |
     | `src/MyApp.TestUtilities/F.cs` | False | True |
     | `src/Shop/Testing/Fake.cs` | False | True |
     | `src/Shop/Order.Testing.cs` | False | True |
     | `src/Shop/Order.cs`、`src/MyApp.Testimonials/X.cs` | False | False |

   - 前兩列是 G3 的修復本意,後兩列是文件沒交代的連帶範圍。

2. 一般 guard kill 的「唯一共用改動」說法與同篇另一條打架
   歸因:有證據的原有漏查(修補只把寫死語言名改成查表)
severity: minor
   blocking: 否
   引句:「一般的破壞測試指令、合約測試閘與 Kotlin 平台除了寫檔保留換行(下一條)之外不變」
   - 這句在 `Systems/guard-kill.md`。計劃〈白話〉也寫「唯一的共用改動是寫檔保留原換行」。
   - 同一篇的 PITFALL「不是 UTF-8 的 C# 原始檔…」與計劃補充 (c) 說明,共用路徑對 `.cs` 目標檔讀不了 UTF-8 時改記 drifted。
   - 修前版本(`46bc14c54`)讀檔處沒有 `except UnicodeDecodeError`,會丟例外;修後共用路徑接住。
   - 所以「唯一」不成立。這是行為變好,不是壞,但同一篇筆記內部不一致。
   - 佐證:`scripts/lumos:30148`(查 `strict_utf8` 欄後回 drifted)。

3. 不被看的 C# 還在說「只看 Kotlin、C#」
   歸因:有證據的原有漏查(修前、修後輸出相同)
severity: minor
   blocking: 否
   引句:「專案宣告了 C# 平台時,「選擇點只看 Kotlin」改成「選擇點只看 Kotlin、C#」」
   - 這句在計劃(範圍 7),`06-代碼審與推送.md` 有同款敘述。
   - 同一份計劃寫「不會在 C# 已經不被看的時候還說看 C#」。但 C# 已宣告、生效日未到(今天 12-06,常數 `_CHOICE_SINCE_CSHARP = "2026-12-07"`)時,同一次輸出有兩行互相矛盾:
     - `.cs` 一行:「選擇點對 C# 還沒生效(生效日 2026-12-07),沒看過它們」
     - `.java` 一行:「選擇點只看 Kotlin、C#,沒看過它們」
   - 重現:以 `_unseen_choice_lines` 傳入同時有 `.cs`、`.java` 的檔案清單,設定檔宣告 csharp-xunit 加 java-junit,兩版輸出一致。把 `LUMOS_CHOICE_SINCE_CSHARP` 設成 `2099-01-01` 也一樣。
   - 條款 S13 的字面照寫「含只看 Kotlin、C#」,所以測試綠。這是計劃自己的原則與表格沒對上。

4. 計劃預期值表的簽核:補充 (b) 與帳不符,且推送會被擋
   歸因:未判定(兩版帳上都沒有簽核事件)
severity: minor
   blocking: 否
   引句:「預期值表不改(有簽核指紋),差異記在這裡。」
   - 在 beffb40f 的 clone 跑 `spec-gate Projects/CSharp選擇點回指_計劃`,輸出「預期值表: ✓ — 233 列(指紋 0d5b7c059f8b);推送前要簽」。
   - 治理帳(committed 與工作樹)裡這份計劃的 `expected-signed` 事件是 0 筆,所以補充 (b)「有簽核指紋」沒有帳上依據。
   - 補充 (k) 寫「要重簽」,但修補差異的帳只有 anchor-approve 與 nodehome-check 事件,沒有簽核。
   - 後果:`_expected_push_one` 在推送時對沒簽或指紋不符記 `expected-unsigned`,`hard=True` 擋推送,簽核事件要跟功能一起提交。
   - 我把它降成 minor,是因為 (k) 已明講要重簽,這一步會在推送前被擋下而不是靜默漏過。
   - 驗證檔 `/Users/enzo/.claude/projects/-Users-enzo-harness-lumos-toolchain/f1b54261-c69f-4219-b3f2-2a8d73d21d7a/tasks/b1b6mnej7.output` 是這次 spec-gate 輸出,可翻。

5. 條款 S5 綁的測試名是另一支的前綴,規格閘判弱證據
   歸因:有證據的原有漏查(兩支測試在修前就並存)
severity: minor
   blocking: 否
   引句:「[S5] [scope:3] 當專案同時有 Kotlin 與 C# 平台、條款各綁一支 Kotlin 測試與一支 C# 測試時」
   - 這條條款綁 `t_cs_choice_guard_same_lang`,而 `t_cs_choice_guard_same_lang_run` 同時存在,兩者在修前提交 07e659930 與修後 beffb40f6 都有。
   - 同一次 spec-gate 輸出:「S5 弱證據(…篩選匹配到 2 支,測試名要唯一…)」。
   - 風險高的計劃只印不擋,所以不影響推送。
   - 條款 S5 的實質驗證力打折:規格閘看到的是兩支名字都對上的篩選,不是專指那一支。

6. 兩個日期不到的承諾沒有獨立 REVISIT
   歸因:有證據的原有漏查
severity: minor
   blocking: 否
   引句:「合併前核對:C# 生效日常數等於實際合併日的隔天(日期變了就改常數、重跑相關測試再合),核對結果寫進 Verification。」
   - 計劃只有這句散文。生效日常數 `_CHOICE_SINCE_CSHARP = "2026-12-07"`,合併日若晚於 12-07,上線當天就立刻生效(計劃〈回退〉最後一段已明講這風險)。計劃的 REVISIT 清單裡沒有對應的獨立一行。
   - 驗收筆記的〈天花板〉第二點:「推送前判定擋下存活那一行…與「建置逾時被砍之後下一次建置用還原後的原始碼」這次沒有實跑」。檔尾那行 REVISIT 只涵蓋暖身耗時與編不過比例,沒涵蓋這兩件。
   - 計劃 S14 的 `[manual:]` 要求貼這些證據,但筆記 `status: pass`。天花板有誠實寫出,所以不升級。

7. 退版 grep 只掃 Projects/,漏掉合約行
   歸因:未判定(沒有修前文件可比)
severity: minor
   blocking: 否
   引句:「grep -rnE 'test:[^]]*\.[^]]*\]' docs/<專案的知識圖譜>/Projects/」
   - 舊版 `_classify_one`(判 `★INVARIANT★` 綁定狀態)整串比,`OrderTests.Total` 會被判懸空;修後版本同一輸入判 real。
   - 重現:`_classify_one("KEY:★INVARIANT★ … [test:OrderTests.Total_Negative]", {}, "api", methods={"Total_Negative"}, …)`,修前(`46bc14c54`)得 `dangling`,修後得 `real`。
   - 合約行常寫在 `Systems/` 而不是 `Projects/`,所以退版要連 `Systems/` 一起掃。pre-push 的合約測試閘 `_classify_test_refs` 舊版就認 ASCII `類別.方法`,所以這項只影響 doctor Check T 的顯示,不擋推送。

8. 型錄說「五種」,實際列了四種,詞表有八種
   歸因:有證據的原有漏查(修前修後同句)
severity: minor
   blocking: 否
   引句:「錨點用共用詞表裡的五種」
   - 這句在 `skills/csharp-idioms/checks-catalog.md`,後面只列「運算子」「陳述起始」「方法名」「條件存取符」四種。
   - 實際詞表是 `CHOICE_ANCHORS`(7 個)加 `CHOICE_ANCHORS_MORE`(1 個)共 8 個。

## 三問

**① 原問題的修復效果有何行為證據?**
- **G1**(帶引號的 dump type):`_choice_cs_cmd_problem` 對 `--blame-hang-dump-type "none"` 在修前回「設成 (沒有值)」,修後回「值帶了引號…值不要加引號」。不帶引號的 `none` 兩版都放行,`full` 兩版都擋。
- **G2**(字串剝除):`_cs_strip_spans("@"*200000)` 修前 77.32 秒、`"$"*200000` 修前 50.94 秒,修後兩個都是 0.0 秒。
- **G3**:見 finding 1 的表,修後前兩列為 True,`Testimonials` 照舊 False。
- **G5**:用 ast-grep 對 `Log.Information("x", a);`、`_logger.Information("y");`、`Log.Logger.Error("e");`、`Serilog.Log.Warning("w");`、`logger.Warning("z");` 掃兩版規則包。修前只有 CS-15,修後都另有 CA-1;`Save(x);` 與 `logger.BeginScope(s);` 兩版都不命中 CA-1。
- **G6**:`Foo(x: out List<int> z);` 修前有 `syntax-error`(11 行),修後沒有;`Foo(out List<int> z2);` 兩版都沒有。
- **文件類(i1–i6)**:
  - S15 預期值與 `t_cs_choice_fix2_bound_skipped` 一致,測試綠。
  - 型錄與 SKILL 的連結與 JSON 範例有效,無失效 wiki 連結。
  - 兩行 REVISIT 為獨立一行。
  - 驗收筆記與 S14 的指向對得上,缺的部分筆記自己有寫。

**② 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**
- G1:不帶引號的 `none` 與 `Name~--no-build` 兩版都放行,`(dotnet test --no-build)` 兩版都擋。
- G3:`Order.cs` 與 `Testimonials` 路徑不誤判。
- G5/G6:非記錄呼叫與合法 out 寫法行為不變。
- G8/G9/G4/G7、G10/G11 我沒有跑兩版對照,這幾組不在文件包範圍,留給程式席。
- 規則包自檢,兩個語言都 0 問題。

**③ 新發現的同一案例,修前修後各是什麼結果?**
已列在各 finding。finding 1 是修後才有的差異(修復回歸類)。2、3、5、6、8 是兩版輸出一致,屬原有漏查。4 兩版帳上都沒有簽核事件。7 沒有修前文件可比。

## 逐條判 pitfalls 清單(4 條)
四條都是誤報,全部可成一組。每處都是 `with open(...)`,沒有漏關的 handle。
- 28388:`with open(path, "rb")`
- 28399:`with open(path, "wb")`
- 31071:`with open(t, "wb")`
- 83066:`with open(f"/proc/{int(pid)}/statm", ...)`

## 固定席必答
- **guard-kill(INVARIANT 2 條)**:不破壞。rc 優先序與 `--json` 純度的兩支綁定測試實跑全綠。新增訊息都走 stderr,早退 rc2 本來就在 json 純度的範圍外。
- **bound-tests-gate(合約測試閘)**:不破壞。新增「類別.方法」切法只放寬判綁定存在,`t_bound_tests_g*` 16 支全綠。
- **kotlin規則包**:不破壞。Kotlin 預設參數的行為沒變,自檢 227 條 0 問題。
- **lumos-cli-read、測試假綠形態、lumos-cli-lifecycle、design-loop**:不影響。這次沒有碰搜尋濾網、還原翻紅釘、re-inject、處置閘第五步這幾條。
- **pitfalls-code-loop(RISK)**:新增 WHY 只改選擇點預判的開頭條件,`t_cs_choice_requirement` 28 支綠。
- **尾端「這次新增的殘留」段**:算不出來,我自己翻了。快照差異裡沒有 `governance/residual-index.json`,也沒有 `residual-ask` 治理帳列,所以沒有新的殘留問答;沒換編號、沒改字重問、也沒有第二個代理。

## 沒驗的範圍
- 驗收筆記的真實 .NET 數字(17 秒、49 秒、殺掉 6、跑不出結果 7、存活 4)原始輸出沒進卷證,無法重驗,筆記自己有講。
- SKILL 裡「`--blame-hang-dump-type "none"` 帶引號也會擋」沒有寫,工具訊息會講,所以不列 finding。
- 實際敲 `lumos choice-points` 跑完整流程沒跑,我只用函式層級與 ast-grep 驗。

最高嚴重度:minor
