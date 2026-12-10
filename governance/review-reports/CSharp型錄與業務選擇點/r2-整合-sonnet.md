severity: major

我是照整合與知識同步鏡頭審的。以下 12 條,每一條都先對過程式或證據再下筆。

## Findings

**1. 探針打包後在別台機器上建置不起來,範圍 8 與 S14 的重跑照字面做不了**
severity: major
blocking: 是 — 不改,實作者依範圍 8 重跑 67 行時,`dotnet restore` 會失敗,會把失敗誤判成「判定不同」,或根本跑不起來。
引句:「每個探針用 `git bundle create <探針>.bundle --all` 打成一包」
- file: `/private/tmp/claude-501/s/634972713162/scratchpad/w44/work/biz/nuget.config:5`:7 個有建置的探針(auth、biz、biz2、cf、res、res2、res3)都有已提交的 `nuget.config`。內容是 `<add key="offline" value="/private/tmp/claude-501/s/634972713162/scratchpad/w40/work/empty-feed" />`。
- 我用 `git -C <探針> grep -E '/private/tmp|/Users/' HEAD` 逐一對過,這 7 個都命中,demo 與 edge 沒有。
- 這個路徑是會被清掉的暫存區,而且是空來源,只能靠本機 NuGet 全域快取還原套件。
- 範圍 0 只說 `bin/`、`obj/` 不收,沒提這個設定,也沒說要在還原時改掉。
- 探針的 `.lumos/config.json` 用相對路徑,沒問題。

**2. 範圍 0 的卷證清單漏了三輪探針與工作五草案,範圍 5 寫的「來源一律引卷證」做不到**
severity: major
blocking: 是 — 〈依據來源〉引的「工作二十四真值表實跑」「工作十四三條路實跑」都沒有落點。暫存區一清,範圍 5 的驗證筆記就無處可引。
引句:「與三輪探針的方案和輸出,每列對到它的輸出(來源一律引卷證)」
- 範圍 0 只存 w44 差異、w42 差異、9 個探針、`w40-out`、`w44-out`、`w60-out`。
- 〈用詞〉卷證那條說的是「範圍 0 存進去的重建材料」,所以也不含三輪的材料。
- 三輪探針的方案與輸出(工作五、十四、二十四的 `out/`)、報告、草案,都只在附錄 A 的暫存區路徑。
- 〈實測〉第一、二節的數字,出處也只在這些檔裡。
- 〈依據來源〉的 CS-56、CS-59、CS-73、CS-75 列和〈實測〉二真值表,都引用這批材料。

**3. 16 種情境題的內容來源,是範圍 0 不會存的暫存區草案**
severity: major
blocking: 是 — 範圍 6 要求寫「審查時看什麼、出處」,但手上只有 16 個標題;草案被清掉後,內容只能靠實作者重新編造。
引句:「內容照工作五〈只能當情境題的寫法〉」
- file: `/private/tmp/claude-501/s/634972713162/scratchpad/w14/w5-ref/W5-catalog-plan-draft.md`,附錄 A 列為來源,不在範圍 0 的卷證清單裡。
- 附錄 C 也承認「出處 工作五沒有逐列給」。
- 範圍 6 的「列號對照」只有一行標題,沒有「審查時看什麼」的內容。

**4. 撤除條件與回頭條件量的是消費專案的帳與席報告,但指令只讀本專案的帳**
severity: major
blocking: 是 — 在工具鏈 repo 照字面跑,C# 壞法永遠是 0。範圍 1 的「整批壞法少於 5 個 → 降成只留情境題條列」會誤觸發,或永遠無法判定。
引句:「前提:這八週裡至少一個專案在設定裡宣告了 C#」
- file: `scripts/lumos:19587`:`cmd_gov` 只讀 `env.vault.parent` 底下單一專案的帳(`docs = env.vault.parent`)。
- 沒有跨專案彙整的旗標。
- 條文沒寫要在哪個專案跑,也沒寫怎麼加總,更沒寫「宣告了 C#」要查哪個檔。
- 範圍 6 的「十二週內代碼審席報告引用 `DS-`」同樣如此:C# 的代碼審席報告在消費專案,工具鏈的 `governance/review-reports/` 沒有 C# 業務程式的審查。
- 另外,`DS-` 這個字串沒有限定範圍,格式不明。

**5. 同步清單的定位名稱有兩處對不上**
severity: minor
blocking: 否 — 實作者找得到句子,只是照字面找「節名」會撲空。
引句:「〈第一批不收〉第 4 條」
- file: `docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:84`:這篇只有〈檔案與分工〉〈自檢〉〈語言表各欄位為什麼這樣分〉〈怎麼改〉四個 `##` 節,沒有〈第一批不收〉。那句在〈怎麼改〉第 4 條。
- file: `README.md:345`:實際是全形括號「C# 第一版（2026-12）」,清單寫半形。

**6. 同步清單漏了兩批會說錯的句子**
severity: minor
blocking: 否 — 漏改會留下沒人管的過期句,不會擋實作。
引句:「那段補新列進 `api.yml`、`sbr.yml`、新樣本 `choice-batch2.cs`」
- file: `docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:48`:「分六支:`choice.cs`…`broken.cs`」在〈檔案與分工〉的樣本那條,不在清單點名的規則那條。加了 `choice-batch2.cs` 就變成七支。
- file: `docs/lumos-toolchain-knowledge/Projects/CSharp選擇點回指_計劃.md:221` 與 `:262`:兩處都寫「另開 「CSharp型錄與業務選擇點」計劃(還沒開,開了再接回連結)」。清單只改了總路線和規則包。

**7. 撤除條件要數 `DS-` 引用,但審查鏡頭的原句禁止這種引用**
severity: minor
blocking: 否 — 但十二週後這條撤除條件幾乎必然成立,條列會被刪掉。
引句:「上線十二週內代碼審的席報告一次都沒引用過 `DS-` 列」
- file: `skills/csharp-idioms/SKILL.md:241`:鏡頭原句是「finding 必須引用條號……引用不出條號的風格意見不要標」。
- 範圍 6 與 7 只說加一段指路和條列,沒有說要改這句。審查員照這句做,就不會引用 `DS-`。

**8. S1 要求說明段含「最左邊」,範圍 1 卻沒說要寫**
severity: minor
blocking: 否 — 對應的測試寫完會紅,實作者再回頭補一句就好。
引句:「一行只挑一個造成的挑不到與擠掉」
- 現行 `skills/csharp-idioms/checks-catalog.md` 說明段沒有「最左邊」(第 21 行只講三級)。
- 範圍 1 對這點只說寫到「一行只挑一個造成的挑不到與擠掉」,沒指定字面。
- S1 與 `t_cs_choice_biz_rows_wellformed` 卻把「最左邊」當必有字樣。

**9. S12 要驗每行有三項,但條列的格式沒定義**
severity: minor
blocking: 否 — `t_cs_situations_content_only` 無法機械判「三項」,實作者得自己發明格式。
引句:「每種一行:`DS-N`、情境、審查時看什麼、出處」
- 沒有分隔符號,也沒有欄位標籤。

**10. 探針在卷證裡的樣子,範圍 0 與預期值表說法矛盾**
severity: minor
blocking: 否 — 實作者可以猜到要 clone,但兩處說法互相打架。
引句:「把卷證 `evidence/probes/biz/` 底下那支原檔的內容寫成字串常數」
- 範圍 0 說每個探針只存成 `.bundle`,是二進位。
- 預期值表卻說「底下那支原檔」。原檔得先 `git clone` 才讀得到。

**11. 「照第一批 `t_cs_choice_edits` 的做法」描述不準,還有兩個沒順手改的字串**
severity: minor
blocking: 否 — 實作時會自己發現。
引句:「條款 S9、S3 的改動行輸入照第一批 `t_cs_choice_edits` 的做法」
- file: `scripts/test_lumos.py:165063`:`t_cs_choice_edits` 用手造的命中(`_choice_hit`),不掃描、不走相對路徑。
- file: `scripts/test_lumos.py:165052`:真的掃描走 `_cse_real_lines`,但它沒有 `rel` 參數,而 `_cse_cands` 有。
- file: `scripts/test_lumos.py:163019` 與 `:163975`:兩條檢查名稱字串寫「47 列」。範圍 4 說只改期望,名稱會變成過期字樣。

**12. 範圍 5 之前,計劃指向一篇還不存在的驗證筆記**
severity: minor
blocking: 否 — 只多一條 doctor 警告,不擋推送。
引句:「移到驗證筆記 [[Verification/CSharp型錄與業務選擇點_開工前硬門]] 的〈已撤列〉段」
- file: `scripts/lumos:2231`:doctor 會報「有 N 個連結連到不存在的筆記」。
- 同樣的連結還出現在 S11 與 S14 的 `[manual:…]`。
- 筆記要等前半合併後的範圍 5 才建。

## 已讀,無 finding 的部分
- 型錄列一覽與草案 37 列去向的算術都對得上(27 加 2 加 1 加 4 加 3 等於 37;28 個撤號列號也對)。
- 範圍 4 的 10 支新測試與〈回退〉清單一一對應。
- 〈不做〉第二到第四條的交叉引用都存在。
- 引用的程式符號與常數都在:
  - `_gov_choice_by_row`、`_choice_fp`、`_RULEPACK_SAMPLE_RE`(含跨子目錄)
  - `_LINT_SARIF_MAX_BYTES`、`_CHOICE_MAX_MUTANTS` 30、`_CHOICE_MAX_SECONDS` 1800
  - `_choice_kill_pick`、`_choice_pick_iter`、`_choice_disposition`、`_choice_kill_reason`、`_choice_cs_judge`
  - `_choice_file_points`(確切函式名),`_CHOICE_SINCE_CSHARP` 的 `2026-12-07`
- 放行標籤確實是等價、不是需求、不適用三種。
- 編不過的原因字樣「壞法編不過:輸出有編譯錯誤行:…」與程式一致。
- 前半工作樹 `scripts/lumos` 的 sha1 `daf1c6b8…` 與 HEAD 一致。
- CI 釘 ast-grep 0.51.1。
- 卷證引用的 `w44/out`、`w40/out`、`w60/out` 檔案都在。

## 固定席節點
- `Systems/csharp規則包`:計劃就是要改它,同步後一致。唯一風險是上面第 5、6 條的漏列。
- `Systems/規格閘`:不影響。不改引擎與挑法,「依列號」那條 WHY 沒被動到。
- `Systems/kotlin規則包`:不影響。`check.py` 的詞表不動,S5 逐位元組守住。

## 風險類
- 付款、外呼重試、不可逆、資安:〈實務隱患〉已逐類答覆,理由站得住。
- 自我治理(改推送閘會讀的型錄與測試期望):逃生口與留痕已寫,但第 4 條的量測落點沒定義。
- 知識同步:第 2、3、5、6、7 條。
- 證據可重現:第 1、2、10 條。

最嚴重:major;blocking 共 4 條(第 1、2、3、4 條)。
