severity: major

不對齊共 5 條,其中 major 1 條。我讀了材料、`scripts/lumos`、`scripts/test_lumos.py`、`test-templates.md` 和相關圖譜節點,沒改任何檔,也沒跑 dotnet。

## 1. 分層與依賴方向:對齊

- 兩題加進 `_STACK_QUESTION_SPECS["cs"]`,排在流程證據四題之後,沿用 `shape_only`、`test_evidence_only` 兩個既有旗標,寫側與讀側共用判斷不動。這跟 `scripts/lumos:44711`、`:44720-44731` 的 cs-dedupe、cs-compensate、cs-comprerun、cs-timeoutdone 一樣。
- 觸發比對沿用 `_stack_norm_line`,沒有繞過入口。
- T4 放進既有的 `skills/csharp-idioms/test-templates.md`,在 T3 之後(該檔 `## T1` 在第 9 行、`## T2` 在第 152 行、`## T3` 在第 415 行)。
- 沒有跨層直呼。
- 唯一例外在第 3 問,是實跑測試的抽取與建置路徑。

## 2. 命名與錯誤處理:大致對齊,有三處小差異

題號 `cs-ledger`、`cs-recon` 跟 `cs-dedupe` 同形。範本節名「T4 帳本與對帳的性質測試」跟 T2、T3 同形。環境變數 `LUMOS_RECON_DOTNET` 跟 `LUMOS_ARCH_DOTNET` 同形。性質標籤 L00、R01 跟 `A00`、`M00` 同形,`M00` 見 `scripts/test_lumos.py:121515` 附近的守衛。

**不對齊 1:測試拆法與命名跟流程證據那組不同。**
- 前例把「觸發」「寫側擋」「讀側擋」拆成三支:`t_cs_flow_evidence_triggers`、`t_cs_flow_evidence_test_only_write`、`t_cs_flow_evidence_test_only_check`。
- 計劃把觸發、寫側擋、收證據併成一支 `t_cs_recon_triggers`。
- 前例用 `_CS_FLOW_QIDS` 常數釘題號集合,計劃沒提,也沒有「觸發字跟計劃清單逐字一致」的對照(前例第 ⑥ 條)。
- 前綴也變了:前例是 `t_cs_flow_evidence_*`,計劃是 `t_cs_recon_*`。
- 前例的 S2 在計劃裡是「寫側擋」,前例另有一支專驗推送前讀側擋,計劃沒對應。這是少一層的覆蓋差異,不是命名差異。
- 前例的 `set(ids) ==` 全表 id 守衛在 `scripts/test_lumos.py:71600-71601`,計劃有列要加兩個 id,對齊。

引句:「測試總檔加 `t_cs_recon_triggers`:逐列餵〈預期值表〉S1 的改動行看兩題亮不亮,再對兩題各送一份 `path:line` 證據與一份 `test:` 證據的表態」
file: `scripts/test_lumos.py:72345`
file: `scripts/test_lumos.py:72414`
file: `scripts/test_lumos.py:72468`
severity: minor
blocking: 否

**不對齊 2:環境變數設了之後的錯誤處理跟 `LUMOS_ARCH_DOTNET` 不同。**
- 既有那支在設了變數卻找不到 dotnet 時算紅(`scripts/test_lumos.py:121865-121866`),編譯失敗也算紅(其 docstring 寫「設了卻找不到 dotnet、或編譯失敗,算紅(不當成沒跑)」)。
- 計劃寫「比照 `LUMOS_ARCH_DOTNET`」,卻又定「還原失敗照實回報、不判紅綠」,並新增「略過說明一行」。
- 「略過說明那行」計劃已標明是新增。「還原失敗不判紅綠」跟既有的「設了就必須跑得起來」是兩種語意,計劃沒說為什麼要分歧。
- 理由有可能成立:離線下載 CsCheck 不是程式錯。
- 但「比照」兩個字會讓人以為一致,所以標 ⚠。

引句:「離線時照實回報「還原失敗」、不判紅綠。」
file: `scripts/test_lumos.py:121862-121866`
severity: minor
blocking: 否
⚠ 交編排者:要不要承認這是刻意的分歧,並在計劃裡寫明理由。

**不對齊 3:T4 的斷言風格跟 T1 不同。**
- T4 規定只用 `Assert.Equal`、`Assert.Empty`、`Assert.Contains`,並由形狀測試擋 `Assert.True`、`Assert.False`。
- T1 的範本大量用 `Assert.True(cond, "訊息")`,見 `test-templates.md:74、105、122、131`。
- T1 的做法是用訊息參數補上差在哪,不是不用。
- T4 的理由(紅了只印 false)是真的,但同一份檔裡的 T1 有另一套解法,一檔兩種風格。
- 這算風格接近「第二種做法」的邊緣,而且有守衛釘住,不是 bug,所以定 minor。
- ⚠ 專案沒有「範本斷言只准一種」的既有規定,屬鄰居本身不一致的情況。

引句:「斷言只用 `Assert.Equal`、`Assert.Empty`、`Assert.Contains` 這類一定印出兩邊值的寫法,不用 `Assert.True`」
file: `skills/csharp-idioms/test-templates.md:74`
severity: minor
blocking: 否

## 3. 第二種做法:有一條 major

**不對齊 4:實跑測試另起一套跑 dotnet 與抽圍欄的做法,沒說明為什麼不用既有輔助。**

- 既有的 `_arch_tpl_cs_dotnet_test(d, extra=())` 在 `scripts/test_lumos.py:121824-121845` 已經做了這幾件事:
  - 從 PATH 找 `dotnet`。
  - 清掉會讓輸出變色的環境變數,關掉 MSBuild 節點重用、伺服器和遙測。
  - 跑 `dotnet test` 並設逾時 600 秒。
  - 用正則抽出紅的測試名前綴(`x.split("_",1)[0]`)。
  - 回 `(rc, 過數, 紅的編號集合, 輸出)`。
- 計劃要的「正確版與九種埋錯版各自核對紅了哪幾條」,正好是這支回傳的「紅的編號集合」。T4 的性質名 `L04_…` 也是同樣的 `編號_說明` 形狀。
- 計劃寫的是「建置一次,再用 `dotnet test --no-build` 跑正確版與九種錯法」,環境變數也自己設一次(`RECON_BUG`)。
- 既有輔助把專案檔名寫死成 `_ARCH_TPL_CS_T + "Shop.Architecture.Tests.csproj"`,所以不能原樣借用。
- 計劃通篇沒說是「把既有輔助參數化(專案檔、`--no-build`)」還是「另寫一支」。
- 以「比照 `LUMOS_ARCH_DOTNET`」收尾,容易讓實作者另寫一套,結果同一份測試檔裡有兩支幾乎相同的 dotnet 子程序封裝。
- 圍欄抽取也是同類:專案已有共用的 `_kt_fence_blocks`(`scripts/test_lumos.py:136411`)及其薄包裝 `_csperf_fences`(`:151984`),它看得出未閉合圍欄,語言照 info string 第一個字。計劃寫「從 T4 抽出三個圍欄」與「圍欄語言標記對」,沒指名要用它。

引句:「建置一次,再用 `dotnet test --no-build` 跑正確版與九種錯法,每種核對「紅了哪幾條」跟〈預期值表〉完全相同」
file: `scripts/test_lumos.py:121824`
file: `scripts/test_lumos.py:151984`
severity: major
blocking: 是
建議:計劃明寫「參數化 `_arch_tpl_cs_dotnet_test`,把 csproj 路徑與 `--no-build` 抽成參數;圍欄走 `_csperf_fences`」,或寫明不能用的具體理由。

## 4. 落點合不合理:有一處值得再看

lands_in 的五篇都有前例。流程證據門檻那份(`docs/lumos-toolchain-knowledge/Projects/CSharp流程證據門檻_計劃.md:10-15`)列的是同一組。題目表、題數、技能檔指路、`csharp規則包` 的範本清單,都該落在這些既有節點。

**不對齊 5:T4 的實跑夾具與埋錯知識放進 `csharp規則包` 可能不合適。**

- 計劃的範圍 5 要在 `Systems/csharp規則包` 補 T4 到 responsibility,並加一條 WHY(L00 防空轉的理由與實跑出處)。
- 該節點的 responsibility 已是一行約兩千字的串列,現含 T1、T2、T3 的範本說明。
- T4 帶的東西超出「測試範本內容」的範圍:CsCheck 版本與 .NET 9 條件、夾具帳本、九種埋錯版、`LUMOS_RECON_DOTNET` 實跑。
- 同類的 C# 架構範本是另開了一篇 `Systems/csharp-arch-template`(85 行,`about_code` 指 `scripts/templates/csharp-arch-target.md`),實跑夾具知識放在那裡。計劃自己的〈依據來源〉末列也指向那一篇。
- 兩種放法都說得通:T4 本體是 `test-templates.md` 的一節,家確實是 `csharp規則包`。實跑夾具若不另有檔案,沒有 `about_code` 可掛,另開一篇會是空殼。
- 這個判斷取決於夾具是留在測試總檔字串裡(計劃目前寫法),還是像架構範本那樣放成獨立夾具檔。
- 因此不判 major,交編排者裁。

引句:「[[Systems/csharp規則包]]:responsibility 的測試範本清單補 T4;加一條 WHY 記「範本多一條 L00 防空轉」的理由與實跑出處。」
file: `docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:6`
file: `docs/lumos-toolchain-knowledge/Systems/csharp-arch-template.md:8`
severity: minor
blocking: 否
⚠ 交編排者:夾具留在測試總檔字串的話,現況寫法可接受;之後若夾具長大,再比照架構範本另開一篇。

不對齊共 5 條,其中 major 1 條。

最高等級:major
