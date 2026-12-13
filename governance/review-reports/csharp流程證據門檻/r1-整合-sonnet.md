severity: major

三個月後接手的人會碰到幾處對不上。其中一處會讓既有測試變紅,另有幾處文件互相矛盾,這些都在範圍 3 之外。

1. 新題號會讓既有的題號格式檢查變紅。
   - 範圍:〈範圍〉3 的測試總檔守衛,以及〈範圍〉1 的四個題號。
   - 問題:`t_stack_question_triggers` 還有一條「①id 格式」檢查,規定題號必須符合 `^[a-z]+-[a-z0-9]+$`,也就是只准一個連字號。`cs-msg-dedupe` 有兩個連字號,`cs-flow-compensate-rerun`、`cs-flow-timeout-unknown` 也一樣。`cs-flow-compensate` 則沒問題。
   - 佐證:file: `scripts/test_lumos.py:71426`。
   - 範圍 3 只寫了「加四個 id」到題號集合,沒提這條規則。照 spec 做,這個測試會紅。
   - 處理方式有兩種,都沒寫進 spec:改題號,或放寬這條檢查並說明理由。
   - 正式程式沒有用這個格式切題號。`scripts/lumos` 裡沒找到對應的 regex,也沒有拿 `split("-")` 切題號的地方,所以問題只在測試。
引句:「測試總檔全表 id 守衛 `t_stack_question_triggers` 加四個 id」
severity: major
blocking: 是 照 spec 做下去既有測試會紅。

2. 好幾處文字仍寫「satisfied 可附 path:line 或 test:<名>」,與新規則矛盾,範圍 3 只列了一處。
   - 範圍:〈範圍〉3 的文件同步、〈範圍〉2 的錯誤句。
   - 範圍 3 只提「棧別提問表態閘補一行旗標」。實際還有這些地方會自相矛盾:
     - `docs/lumos-toolchain-knowledge/Systems/棧別提問表態閘.md`:127 是表態樣板的說明,141、145 是驗證表,把 `path:line` 列為 satisfied 與 tension suggested 的一般證據。
     - `docs/lumos-toolchain-knowledge/Systems/效能檢核目錄.md:218`,同樣寫「證據 path:line/test:名」。
     - skill:`skills/lumos-code-loop/SKILL.md:50`、`skills/lumos-code-loop/reference.md:239` 與 `:610`、`skills/lumos-project-notes/commands/06-代碼審與推送.md:6`。AI 填表態時就是讀這幾處。
     - 工具自己的文字:`scripts/lumos:86069`(`_DISP_EVIDENCE_FMT`)、`:86088`、`:86377`、`:86412`、`:97212`(表態被擋時印的規則提示)。
   - 另外,四題的題目文字(〈範圍〉1)只寫了要點名 D-列和「取不到證據答 todo」,沒寫「證據只收 test:」。AI 拿到樣板時看不到這條規則,要等被擋才知道。
   - 落地要做什麼:題目文字、錯誤句與提示、上面這幾份文件與 skill 都要加一句「這四題只收 `test:`」。
引句:「其他題照舊收 `path:line`」
severity: major
blocking: 是 漏改會讓文件與工具提示自相矛盾,而 spec 沒列。

3. C# 型錄、skill 和 csharp規則包仍寫情境決策表「不接閘、推送前不出題」,範圍 3 只涵蓋其中一部分。
   - 範圍:〈範圍〉3 的 C# 型錄開頭說明改寫。
   - 這句話在以下位置都出現:
     - `skills/csharp-idioms/checks-catalog.md:5`、`:9`、`:11`。
     - `skills/csharp-idioms/SKILL.md:8`:「情境決策表目前只給審查參考、不接閘(推送前不出題、不擋)」。範圍 3 完全沒提這份 skill。
     - `docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:62` 的 WHY:「冪等、補償、訊息重送…不收成選擇點列」並說「只給審查參考、不接閘」。
     - 同一份的 `:166` 說明型錄時也這樣寫。
   - `lands_in` 列了 `Systems/csharp規則包`,但範圍 3 沒有任何一句要改它。
   - 新設計是 D-2、D-3、D-10、D-11、D-14 由這四題在推送前問,上述說法會變成半真半假。
   - 要補的有:SKILL.md 那句、csharp規則包兩處、型錄的第 5、9、11 行。
引句:「C# 型錄 `skills/csharp-idioms/checks-catalog.md`〈情境決策表〉開頭說明改寫」
severity: major
blocking: 是 文件會自相矛盾,且 spec 漏列 SKILL.md 與 csharp規則包。

4. 效能檢核目錄的題數與對照表本來就有漂移,spec 沒處理。
   - 範圍:〈範圍〉3 的「題數 cs 從 6 改 10」。
   - 實際程式 cs 是 6 題(含 `cs-extcode`),所以 6 改 10 對得上。
   - 但同一行(`效能檢核目錄.md:216`)寫 kt=10,實際是 11(`kt-situation` 沒算進去)。
   - 〈題目 id 對照〉表裡 `cs-extcode` 根本沒有列。整份文件只有一處提到 extcode。
   - 只改 cs 那一格,這串數字仍然是錯的。spec 也沒有說要順手校正。
   - 這份文件另有一個先例:kt 的 Spring 題另開一節放在文末,不是塞進對照表。
引句:「全表題數 cs 從 6 改 10」
severity: minor
blocking: 否 屬於既有漂移,不會讓測試紅。

5. 本 repo 自己的 C# 範例檔含有觸發字,之後改它可能多出四題。⚠ 我沒有驗證本 repo 的推送閘會不會對 `.cs` 範例檔出題。
   - 範圍:〈實務隱患〉「要求的測試本身又觸發四題」。
   - `configs/ast-grep/csharp-choice/samples/choice-batch2.cs` 含有 `AddStandardResilienceHandler`,這是逾時題的觸發字。
   - 〈實務隱患〉只講 .NET 測試專案不被排除,沒講工具鏈自己的範例檔。
   - 測試總檔裡的 C# 測試,我查到的都是選擇點那條鏈的測試,沒有走到棧別表態,所以不會因新觸發字而紅。
引句:「不為這份另加測試專案排除(寧可多問)」
severity: minor
blocking: 否 只是多答一題,可答 na。

已讀,無 finding 的部分:
- 派工鏡頭附表態(`_lens_dispositions_lines`,`scripts/lumos:80458`):它只是把證據文字截成 200 字附上去,不看格式,不用改。
- 改檔前推播:`shape_only` 的題不進整組清單,新題照既有機制排除。
- `gov --stats` 與 doctor:沒有寫死題號或題數。
- `needs_backing` 守衛(`test_lumos.py:106144`)與 `min_lines` 守衛(`:119122`):四題都不帶這兩個旗標,不受影響。
- 「五題整組」那幾個計數測試:`shape_only` 的題不進,不受影響。
- C# 的 `test:` 證據:C# 測試索引支援,新題可以答 `test:`。

固定席逐條判:
- `Systems/棧別提問表態閘`:不破壞它宣稱的行為。讀側不信寫側、表態綁在 merge-base 上都維持不變。但它第 127、141、145 行的證據說明會被新規則推翻,對應第 2 條。
- `Systems/效能檢核目錄`:不破壞行為,題號集合仍被測試釘住。題數與對照表是文件同步問題,對應第 4 條。

實務隱患逐類:
- 資安、併發、資料遷移、不可逆操作:無。只改題目表與表態形狀驗證,不寫檔、不連網、不刪東西。
- 效能:無。新增的是逐行 regex 比對,沿用既有通道。
- 相容:有一處,即第 1 條的題號格式檢查。

總結:題號格式測試會紅,另有三組文件與提示文字會自相矛盾,這些在範圍 3 之外。

最高等級:major
