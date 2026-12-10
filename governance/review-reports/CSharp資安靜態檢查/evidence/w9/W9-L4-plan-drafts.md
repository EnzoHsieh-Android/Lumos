**拆成三份計劃,不合成一份。** 三塊的風險和改動面差很多,而且有先後相依:

| 草稿 | 題目 | 改動面 | 風險 | 相依 |
|---|---|---|---|---|
| 1 | C# 規則包地基與回合結束檢查 | 只加規則檔、樣本、文件、測試;不改 `scripts/lumos` 判定邏輯、不改鉤子、不擴白名單 | 低 | 無(主線就能做) |
| 2 | C# 資安靜態檢查 | 規則加進草稿 1 的包、型錄與配方文件、行為測試範本;程式只加測試 | 中(誤報與「沒檢查卻以為有」) | 草稿 1;分析器那條路另靠第 1 層的整專案命令,目前只在 csharp-l2 工作樹 |
| 3 | C# 架構守衛 | 改 `scripts/lumos` 產生器一族、加資料檔,另改兩個影響所有 C# 合約綁定的共用點 | 高(動共用程式、其中一項翻舊決定) | 無,但最該過設計審 |

合成一份的壞處是:草稿 1 風險低、過規格閘就能直接實作,會被草稿 3 的設計審拖住;草稿 2 的結論是「自寫規則一條都還不夠格接閘」,跟另兩份的驗收口徑完全不同。

**缺口紀錄六項的著落(全部在草稿 3):**

| 缺口 | 著落 |
|---|---|
| ① 產生器寫死 android、硬套不報錯 | 範圍 1、2 |
| ② 中文開頭測試名綁不上 | 範圍 6 |
| ③ 多測試專案假紅(E10) | 範圍 7 |
| ③ 同名方法兩邊都跑(E10b) | 〈不做〉,文件教用類別全名 |
| ④ 目標節點合約行不被波及(E8) | 〈不做〉,規則只用 RULE 行 |
| ⑤ 節點 summary 寫錯退回照鄰居審(E3) | 範圍 5 的採用步驟;實測不是全靜默,不改程式 |
| ⑥ 呼叫者反查只會 python | 〈不做〉 |

**標記口徑:**(實測)是我 2026-12-05 在 `/private/tmp/claude-501/s/634972713162/scratchpad/w9/work/` 做的;(沿用先前實測)出自 L4 報告或 W7 缺口紀錄;(讀碼)(讀文件)是推的、沒跑。實驗材料全留在該目錄沒刪。

**要編排者裁的四件事:**
1. 草稿 3 的範圍 6、7(測試名樣式、內建測試指令)影響所有 C# 合約綁定,要不要先抽成獨立小 PR。
2. 草稿 3 的範圍 7 會翻掉 2026-09-09 的舊決定(拿掉 `TreatNoTestsAsError`)。
3. 草稿 1 首條接閘規則 `cs-empty-catch` 樣本外只有 12 筆(全真),夠不夠格直接擋。
4. 草稿 3 的 C# 開關要幾個。

---

# ===== 草稿 1:C# 規則包地基與回合結束檢查 =====

## 摘要

- **機制 3 個:** ①工具鏈內建 C# ast-grep 規則包(接閘、覆核、停放三級,加樣本與自檢腳本);②消費專案用 `.lumos/lint.json` 的 `cs` 鍵把規則包接上新增告警閘,回合結束檢查自動跟著生效;③csharp-idioms 技能補接法與型錄。
- **實測過:**
  - 不改任何程式,`lint.json` 宣告後 `lint-new --worktree` 就會擋 C# 新增告警,約 2 秒。
  - 真的跑 `stop-lint-hook.py`:擋下 3.0 秒,同批第二次放行 1.9 秒。
  - 只改專案檔、刪檔、40 支、60 支四種邊界。
  - 四個開源專案共 1973 支 `.cs` 的樣本外誤報。
  - L4 留下的三條一般規則有兩條是壞的,已修好並重量。
- **拿不準:**
  - `cs-empty-catch` 修後樣本外 12 筆全真,誤報 0,但樣本小;要不要直接放接閘級請裁。
  - `cs-async-void` 修後剩 2 筆,沒逐筆判真假,先停放。
  - 工具鏈 CI 上有沒有 ast-grep、Kotlin 規則包測試沒裝時怎麼跳過,我沒細讀。
  - `lint.json` 裡工具鏈路徑在文件範本怎麼寫(Kotlin 用什麼佔位),沒核對;實驗用絕對路徑。
  - 接閘級是空目錄時 ast-grep 會不會報錯,沒測。

## frontmatter

```yaml
type: project
status: todo
created: 2026-12-05
tags: [type/project, status/todo, scope/csharp, scope/lint]
lands_in: [Systems/csharp規則包(新開), Systems/回合結束寫法檢查, Systems/lint-new-gate]
related: [Projects/CSharp後端平移總路線_計劃, Projects/Android寫法回合結束檢查與改檔前推列_計劃, Projects/CSharp檢查閘真的擋_計劃, Systems/kotlin規則包]
```

## 白話

AI 每回合收工時,工具會拿一把很快的尺(ast-grep)量這回合改過的檔,新冒出來的壞寫法當場擋下叫它改。Kotlin 已經有這把尺,C# 還沒有。這份計劃替 C# 做一把,第一批只放量過、幾乎不會冤枉人的刻度;其餘先放抽屜(停放級),等量夠了再拿出來。鉤子和白名單一行都不用改。

## 為什麼

- 總路線第 4 層寫明「C# ast-grep 規則包接回合結束掛鉤」。現況 C# 回合結束什麼都不檢查:主線沒有 `configs/ast-grep/csharp/`,`_prefiltered` 在 `lint.json` 找不到 ast-grep 字樣就直接安靜通過(讀碼)。
- 回合結束只准跑 ast-grep(白名單 RULE),所以這一道只能靠規則包,不能靠分析器。
- L4 留下的規則沒量過樣本外,直接接閘會冤枉人。實測三條一般規則裡:一條規則本身壞掉(非空 catch 也命中),一條幾乎全誤報。

PRIOR-ART: 照抄 Kotlin 規則包的形狀(`configs/ast-grep/kotlin-android/`:三級目錄、樣本、`check.py`、「先停放、樣本外誤報低於一成才升」),接法照抄 Android 回合結束檢查那條路(`lint.json` 加白名單),不新造機制。
RETIRE-IF: 連續 8 週 C# 專案的回合結束檢查零擋下,或 `lumos lint-waive` 放行數多過修正數(誤報多過真報)→ 把接閘級規則降回停放級並檢討;.NET SDK 出了單檔秒級的分析器執行方式 → 改用分析器,自寫規則撤掉。

## 實測

全部在 `/private/tmp/claude-501/s/634972713162/scratchpad/w9/work/`。`tc/` 是 csharp-l2 的 scripts、skills、configs 複本,當工具鏈根。

**回合結束這條路(玩具 repo `stoprepo/`):**

| # | 做了什麼 | 結果 |
|---|---|---|
| T1 | `lint.json` 寫 `{"cs": ["ast-grep scan --config <工具鏈>/configs/ast-grep/csharp/sgconfig.yml --format sarif {LINT_FILES} > {LINT_SARIF_OUT}"]}`,回合內新增一處空 catch 與一處 async void,跑 `lint-new --worktree --since … --json` | blocked,只報新增兩條;既有空 catch 不報;`tests/` 底下不掃;約 2.1 秒,多半是 lumos 啟動 |
| T2 | 真的跑 `stop-lint-hook.py`(PATH 前置 tc 的 lumos) | 送出提示那一步 0.09 秒;Stop 回 `{"decision":"block","reason":"LUMOS-STOP-LINT:…cs-empty-catch…放行:lumos lint-waive …"}` 3.0 秒;同批第二次不擋 1.9 秒 |
| T3 | 只改 `.csproj` | `no-files`,「這回合改的副檔名沒有對應的檢查工具宣告」,安靜通過 |
| T4 | 刪掉一支 `.cs` | `no-files` |
| T5 | 新增 40 支 | blocked 80 條,約 1.8 秒 |
| T6 | 新增 60 支 | `not-checked`,類別 deliberate(超過 `_LINT_WT_MAX_FILES` 的 50) |

**規則形狀與樣本外語料:**

| # | 做了什麼 | 結果 |
|---|---|---|
| T7 | 一檔多條規則(`---` 分隔),`--format sarif` | 單一份 SARIF 2.1.0,`_lint_sarif_claims` 讀得進。L4 說的「輸出多段」沒重現 |
| T8 | 四個開源專案:eShop f75cb1d 547 支、CleanArchitecture cee5565 110 支、eShopOnWeb 4da8212 254 支、modular-monolith-with-ddd 91c8ef2 1062 支 | 每個掃 0.06–0.12 秒,規則別結果見下表 |

| 規則 | 修前 | 修後 | 判定 |
|---|---|---|---|
| `cs-empty-catch` | 67 筆,多為非空 catch(原版 `not: has: kind: statement` 寫錯) | 12 筆,全是真的空 catch | 候選接閘 |
| `cs-async-void` | 9 筆,全是 MAUI 或事件處理 | 2 筆(排除 override 與事件簽章後),沒逐筆判 | 停放 |
| `cs-task-result` | 26 筆,抽 14 筆幾乎全誤報(`ActionResult.Result`、`context.Result`) | 沒修(形狀分不出) | 停放,不接閘 |

**沿用先前實測(L4):**
- ast-grep 掃 3 檔 0.01 秒、300 檔 0.04 秒。
- `dotnet build` 冷 13 秒、改一檔約 4 秒;`dotnet format` whitespace 2.5 秒、analyzers 6–9 秒;`--include` 不省時間。這是分析器不放回合結束的依據。

**沒測:** Codex 那邊的 Stop 鉤子對 C# 的行為;Windows 路徑。

## 範圍

1. **新增規則包目錄 `configs/ast-grep/csharp/`**(形狀照 `kotlin-android/`):
   - `sgconfig.yml`(只載 `rules/`,接閘)、`sgconfig-review.yml`(`rules-review/`)、`sgconfig-unwired.yml`(`rules-unwired/`)。提示級(hints)這次不開,沒有要放的規則。
   - `samples/bad/`、`samples/good/`:每條規則至少一支壞例;好例要含容易誤報的形狀(非空 catch、只有註解的 catch、事件處理器、override、`ActionResult.Result`)。
   - `check.py`(零依賴):逐級掃樣本,檢查「壞例每條規則至少命中一次、好例三級都 0 命中、規則 id 不重複、每條 message 帶型錄代號」。
2. **首批規則分級:**
   - `rules/cs-empty-catch.yml`:修正版,原文見附錄 A。
   - `rules-unwired/cs-async-void.yml`:修正版,待再量。
   - `rules-unwired/cs-task-result.yml`:註明「形狀分不出 `Task.Result` 與同名屬性」。
   - L4 keep 的 10 條測試防竄改規則不收,理由見〈舊否決比對〉。
3. **回合結束接法:不改程式,只加測試釘住。**
   - 在 `scripts/test_lumos.py` 加 C# 夾具測試,釘住 T1–T6 的行為。
   - `_lint_wt_allow`、`_lint_wt_cfg_inside`、`stop-lint-hook.py`、`HOOK_BUDGET` 都不動。
   - 樣本路徑判定 `_RULEPACK_SAMPLE_RE` 在 csharp-l2 已含 `.cs`(讀碼;那支檔有新舊兩個定義,後者生效)。主線若還沒有,這一項跟第 1 層一起落,或在本計劃補同一行。
4. **文件:**
   - `skills/csharp-idioms/SKILL.md`〈檢查閘接法〉加「回合結束檢查」小節,放 `lint.json` 的 `cs` 範本與「只改專案檔不會檢查」的說明。
   - `skills/csharp-idioms/checks-catalog.md` 加〈告警型錄〉節:每條規則一列,欄位是代號、對應 R 條、級別、出處、樣本外實測。
5. **圖譜:** 新開 `Systems/csharp規則包`(管 `configs/ast-grep/csharp/` 全部檔),寫入升降級 RULE(照 Kotlin 那條的一成線)與各規則分級的 WHY;`Systems/回合結束寫法檢查` 加一行 SEE 指過來。

## 不做

- 不把 `dotnet build`、`dotnet format` 放進回合結束,不擴白名單(見〈舊否決比對〉)。
- 不改鉤子逾時與三態分類。
- 只改 `.csproj`、`Directory.Build.props`、`.editorconfig` 的回合安靜通過,不補檢查。
- 不做 C# 的改檔前推列(Android 那條的另一半),本層題目沒列。
- 不收測試防竄改類規則。

REVISIT:2027-03-05 撈一批沒出現過的 C# 開源專案(至少三個)重量停放級兩條與 `cs-empty-catch`;命中數補到 20 以上再定去留。
REVISIT:[when-file:configs/ast-grep/csharp/rules-unwired/cs-task-result.yml][by:2027-06-05] 這條若仍只能靠名字比對,就刪掉改指分析器(Sonar S4462 一類,代號待核對)。

## 實務隱患

- **資料遷移/相容:** 已排除。純新增目錄;沒在 `lint.json` 宣告 `cs` 的專案行為不變(T3 同一條「沒有對應宣告」路徑)。
- **併發:** 已排除。回合結束檢查的同批去重與行程群組清理是既有機制,本計劃不動。
- **外部呼叫:** 只呼叫本機 ast-grep。沒裝時走既有的 `not-checked`(讀碼,C# 沒另測),驗收釘一條。
- **不可逆操作:** 已排除。不寫使用者檔案。
- **誤報:** 主要風險。對策是接閘級只放樣本外量過的,被擋時訊息帶 `lumos lint-waive` 放行指令(T2 實測有印)。`cs-empty-catch` 對「故意吞例外、用空 catch 表達」的程式會擋,訊息要教「加一行註解說明為何吞」嗎?不行:修正版把只有註解的 catch 也算空,這是刻意的,型錄要寫清楚改法是記錄或重拋。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 三級目錄與一成線 | Kotlin 規則包既有做法與 RULE | `Systems/kotlin規則包`(讀過原文) |
| 回合結束只跑 ast-grep | 白名單 RULE | `Systems/回合結束寫法檢查`(讀過原文) |
| `lint.json` 接法 | 實測 T1、T2 | 本次實驗 `stoprepo/` |
| ast-grep 規則語法(`has`/`field`/`regex`) | 官方規則參考 | ast-grep.github.io;本次只開過 scan 指令參考頁,規則語法頁沿用 L4 調研、沒重開 |
| 空 catch 是壞寫法 | csharp-idioms 既有條款;.NET 設計規範 CA1031 | 技能檔讀過;CA1031 頁只憑記憶,沒開原頁 |
| async void 例外 | 官方 async 最佳實務(事件處理器例外) | 只看搜尋摘要(L4 調研引用) |

## 舊否決比對

| 舊否決(出處) | 說什麼 | 本草稿 |
|---|---|---|
| `Projects/Android寫法回合結束檢查與改檔前推列_計劃`〈不做〉 | 收工不跑白名單以外的命令 | 不牴觸:只跑 ast-grep |
| `Systems/回合結束寫法檢查` | 不併進收工點名;起點在送出提示時記;同批只擋一次、最多三批;rc3 不一律記 error | 不牴觸:鉤子不動 |
| `Projects/CSharp檢查閘真的擋_計劃`〈不做〉 | 回合結束不跑整專案命令;只改專案檔不跑建置 | 一致(T3) |
| `Systems/kotlin規則包` | 否決「新規則直接全放 rules/」「有出處就直接放」「來歷不明停放」 | 一致:量過才升,每條附出處 |
| `Systems/test-guard` | 否決另開 ast-grep 規則包放敷衍測試規則 | 一致:10 條測試類不收 |
| 規則包覆核兩級接新增告警閘 d2(已翻案) | 覆核級不直接接閘 | 一致:只有 `sgconfig.yml` 接閘 |
| `Systems/pitfalls-code-loop` | 否決繼續補白名單禁字 | 不牴觸:不動白名單 |

## 驗收條款

- [S1] [scope:1] 當以接閘設定逐檔掃 `samples/bad/` 時,`rules/` 的每條規則 應 至少命中一處。 [test:t_csharp_rulepack_samples]
- [S2] [scope:1] 當以三級設定分別掃 `samples/good/` 時,命中數 應 為 0。 [test:t_csharp_rulepack_good_cross_rule]
- [S3] [scope:1] 當以接閘設定掃只會命中停放級規則的樣本時,結果 應 為 0 命中(停放級不被載入)。 [test:t_csharp_rulepack_unwired_dir]
- [S4] [scope:2] 當 catch 區塊含任何語句時,`cs-empty-catch` 應 不命中;當區塊只有空白或註解時 應 命中。 [test:t_csharp_rulepack_empty_catch_shape]
- [S5] [scope:2] 當方法是 `async void` 且帶 `override` 或事件簽章(`sender`、`EventArgs`)時,`cs-async-void` 應 不命中;其餘 `async void` 應 命中。 [test:t_csharp_rulepack_async_void_shape]
- [S6] [scope:3] 當 `lint.json` 宣告 `cs` 用工具鏈 C# 包、回合內在既有空 catch 之外新增一處空 catch 時,`lint-new --worktree --json` 應 回 blocked 且只列新增那一處。 [test:t_lint_new_worktree_csharp]
- [S7] [scope:3] 當 `cs` 命令的 `--config` 指到工具鏈 `configs/ast-grep/` 以外時,該命令 應 不被執行、結果為 not-checked。 [test:t_lint_new_allowlist_csharp]
- [S8] [scope:3] 當回合只改 `.csproj` 時,結果 應 為 no-files 且放行。 [test:t_lint_new_worktree_csharp_projfile]
- [S9] [scope:3] 當回合改到超過 50 支 `.cs` 時,結果 應 為 not-checked、類別 deliberate。 [test:t_lint_new_worktree_csharp_cap]
- [S10] [scope:3] 當 Stop 鉤子遇到 S6 的情境時,應 輸出 `decision: block`、理由含規則代號與放行指令;同一批第二次 應 不擋。 [test:t_stop_lint_hook_csharp]
- [S11] [scope:4] 當規則的 message 引用型錄代號時,`checks-catalog.md`〈告警型錄〉應 有同代號一列且出處欄不空。 [test:t_csharp_rulepack_messages_cite_catalog]
- [S12] [scope:4] 當讀 SKILL.md 的 `lint.json` 範本時,它 應 能被 `_lint_wt_allow` 判為可執行。 [test:t_csharp_idioms_stop_recipe_allowed]
- [S13] [scope:1] 當機器沒裝 ast-grep 時,`check.py` 應 印出缺工具的訊息並以非零結束、不印成通過。 [manual:暫時把 PATH 清到沒有 ast-grep 跑一次]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | `samples/bad/EmptyCatch.cs` 含 `catch { }` 與 `catch (Exception) { /* 忽略 */ }` | `cs-empty-catch` 2 筆 | 實測(修正版規則;語料 12 筆同形狀) |
| S2 | `samples/good/` 含非空 catch、事件處理器、`ActionResult.Result` | 三級各 0 筆 | 實測(語料誤報形狀反推) |
| S4 | `catch (Exception e) { _log.Error(e); }` | 0 筆 | 實測(原版在此誤報 67 筆中的多數) |
| S5 | `async void OnClick(object sender, EventArgs e)`、`protected override async void OnAppearing()` | 0 筆 | 實測(語料原 9 筆的形狀) |
| S6 | T1 的玩具 repo | `status=blocked`,claims 只含新增行 | 實測 T1 |
| S7 | `--config /tmp/x/sgconfig.yml` | not-checked,命令沒跑 | 讀碼(`_lint_wt_cfg_inside`);Kotlin 有同名測試 |
| S8 | 只動 `App.csproj` | `status=no-files`,`rc_class=pass` | 實測 T3 |
| S9 | 新增 60 支 `.cs` | `not-checked`、`unchecked_kind=deliberate` | 實測 T6 |
| S10 | T2 | 第一次 block、第二次無 decision | 實測 T2 |

## 回退

刪 `configs/ast-grep/csharp/`,還原 SKILL.md 與型錄兩節,拿掉新測試。消費專案把 `lint.json` 的 `cs` 鍵刪掉即恢復安靜通過。沒有資料或帳本要還原。

## 附錄

**A. 修正後規則原文(實測可用)**

```yaml
id: cs-empty-catch
language: csharp
rule:
  kind: catch_clause
  has:
    field: body
    kind: block
    regex: '^\{(\s|//[^\n]*|/\*([^*]|\*[^/])*\*/)*\}$'
---
id: cs-async-void
language: csharp
rule:
  kind: method_declaration
  all:
    - has: { field: returns, regex: '^void$' }
    - has: { kind: modifier, regex: '^async$' }
    - not: { has: { kind: modifier, regex: '^override$' } }
    - not: { has: { field: parameters, regex: '\bsender\b|EventArgs\b' } }
```

**B. 實測輸出位置**
- `stoprepo/`(玩具 repo 與 `.lumos/lint.json`)
- `corpus-*.jsonl`(修規則前的第一次掃描)
- `tc/configs/ast-grep/csharp/`(修後規則)

**C. 對現有程式的對照(讀碼)**
- `stop-lint-hook.py` 的 `_prefiltered` 只看 `lint.json` 有沒有 ast-grep 字樣。
- `_lint_wt_allow` 要求命令是 ast-grep 且 `--config` 在 `_kt_toolchain_root()` 的 `configs/ast-grep/` 底下。
- `_PITFALL_DIFF_TEST_PAT` 讓測試路徑預設不掃。
- 上述都對語言中立,C# 不需要分支。

**D. 沒做、沒查到**
- 沒量 `cs-async-void` 修後 2 筆的真假。
- 沒查工具鏈 CI 是否裝 ast-grep。
- 沒核對 Kotlin 文件範本裡工具鏈路徑的佔位寫法。
- 沒測接閘級空目錄時 ast-grep 的行為。

---

# ===== 草稿 2:C# 資安靜態檢查(OAuth2/JWT 與授權) =====

## 摘要

- **機制 4 個:** ①現成 Roslyn 分析器配方(SDK 內建資安規則全開,加 Sonar),經第 1 層的整專案命令接新增告警閘,這是真正會擋的那一道;②20 條自寫 ast-grep 資安規則進草稿 1 的規則包,全部先不接閘;③「每個端點都有授權或明講匿名」的行為測試範本,抓靜態規則抓不準的缺席型問題;④資安證據閘的 C# 登記範例與資安檢查型錄(含明講沒檢查什麼)。
- **實測過:**
  - 20 條規則在壞例命中 13 條 15 處,好例 0。
  - 一條順序規則在最上層語句寫法誤報,已修。
  - Roslyn 那條路在同一份壞例只報 5 條資安規則。
  - 兩種 SARIF 能不能被 `_secev_sarif_facts`、`_lint_sarif_claims`、涵蓋證明讀進去。
  - 四個開源專案的樣本外誤報。
  - 行為測試範本在乾淨範本綠、在違規範本紅。
- **核心結論:** 照既有升級條件(樣本外命中至少 20、誤報不超過一成),20 條自寫規則沒有一條夠格接閘。命中最多的幾條是「清單型」或誤報高;誤報低的幾條命中只有 1–5 筆。所以會擋的靠分析器與行為測試,自寫規則先當停放級與覆核級。
- **拿不準:**
  - 第 1 層的 `lint-project.json` 與 `lumos dotnet-sarif` 還在 csharp-l2,沒進主線;本計劃機制①靠它。
  - 資安證據閘「登記 → 判定」整條沒跑,只跑了讀報告與涵蓋證明兩個函式。
  - SecurityCodeScan 5.6.7 之後的維護狀態沒查。
  - Sonar 各規則代號的官方說明頁沒逐條開。
  - `Systems/資安威脅類別表` 對 C# 要不要補列,沒讀到能下結論。

## frontmatter

```yaml
type: project
status: todo
created: 2026-12-05
tags: [type/project, status/todo, scope/csharp, scope/security]
lands_in: [Systems/csharp規則包, Systems/安全證據閘, Systems/linter精選目錄]
related: [Projects/CSharp後端平移總路線_計劃, Projects/Android資安與崩潰靜態檢查補齊_計劃, Projects/Android資安靜態檢查補齊第二批_計劃, Projects/CSharp誠實層_沒檢查要講_計劃, Projects/CSharp檢查閘真的擋_計劃]
```

## 白話

登入與權限這一塊最怕兩種錯:把保險關掉(不驗簽章、不驗憑證、關 HTTPS),和忘了上鎖(端點沒掛授權)。第一種有現成工具會認,我們把它接上會擋的閘。第二種是「少了東西」,靜態規則只能猜,猜錯很多;改成讓程式真的跑起來,把所有端點列出來逐一檢查有沒有鎖。自己寫的 20 條規則量過之後,還沒有一條準到可以直接擋人,先當提醒與審查線索。

## 為什麼

- 總路線第 4 層列了「OAuth2/JWT 等資安靜態檢查」。
- L4 寫了 20 條規則但只在自造樣本驗過。
- 實測顯示自寫規則與分析器互補:壞例裡分析器只認 5 類,自寫規則認 13 類。但自寫規則樣本外誤報高,而且 .NET 的最小主機寫法會自動補中介軟體(官方文件),讓「缺某呼叫」類規則天生不準。
- 使用者 2026-11-08 規矩:每條納入的檢查都要有憑據、有來源。

PRIOR-ART: 分級與升級條件照 Android 資安兩批的做法(先停放,樣本外命中 ≥20 且誤報 ≤ 一成才升);會擋的那道借現成分析器(SDK 內建 CA5xxx、Sonar),不自造;端點清點借 ASP.NET Core 自己的 `EndpointDataSource` 中繼資料。
RETIRE-IF: 某條自寫規則被分析器同一種檢查涵蓋 → 撤掉自寫、型錄改指現成檢查;到 2027-06-05 重量後仍沒有任何一條自寫規則達升級條件 → 整批自寫規則改成只留覆核級清單型,其餘刪除。

## 實測

全部在 `/private/tmp/claude-501/s/634972713162/scratchpad/w9/work/`。

**自寫規則在自造樣本(`tc/configs/ast-grep/csharp-security/`):**

| # | 做了什麼 | 結果 |
|---|---|---|
| T1 | 20 條規則掃 `samples/Bad.cs` | 13 條命中共 15 處(分布見附錄 B);`Good.cs`、`GoodStartup.cs` 0 處 |
| T2 | 找漏洞 | `auth-useauthorization-without-prior-useauthentication` 在最上層語句(Program.cs)的正確寫法會誤報:語句包在 `global_statement` 裡,沒有兄弟節點可比。修正後正確寫法 0、壞例各 1(原文見附錄 A) |
| T3 | ast-grep SARIF 的形狀 | 單一份 2.1.0;driver 是 ast-grep 0.51.2;沒有 `invocations`;路徑相對;level 全 warning |

**Roslyn 那條路(`secproj/`):**

| # | 做了什麼 | 結果 |
|---|---|---|
| T4 | Web SDK 小專案,`AnalysisModeSecurity=All` + SonarAnalyzer.CSharp 10.38.0.16364 + SecurityCodeScan.VS2019 5.6.7,用 `lumos dotnet-sarif` 產報告,6.4 秒 | 同一份壞例只報 CA5404、SCS0004、S4830、S5332、S5122 五條資安規則;另有非資安 S3903、S2325、S6966 |
| T5 | Roslyn SARIF 的形狀 | 2.1.0;driver 名是「Microsoft (R) Visual C# Compiler」、版本是編譯器版本 `4.12.0-3.25609.5`,不是分析器套件名與版本;有 `invocations.executionSuccessful=true`;路徑是 `file://` 絕對路徑;warning 8、note 2 |

**兩種報告進工具鏈:**

| # | 做了什麼 | 結果 |
|---|---|---|
| T6 | `_secev_sarif_facts` 讀兩種報告 | 都讀得進,命中正確 |
| T7 | `_secev_coverage_ok("sarif_invocation")` | Roslyn 過;ast-grep 不過(沒有 invocations,永遠 coverage_unproven) |
| T8 | `_lint_sarif_claims` | Roslyn 8 筆(跳過 note)、ast-grep 15 筆 |
| T9 | `ast-grep scan --inspect summary` | stderr 印 `scannedFileCount`、`effectiveRuleCount=20`,可當日後涵蓋證明來源,但現有讀法只吃 JSON。掃不存在的檔 rc 0、只印 ERROR |

**樣本外語料(1973 支 `.cs`,同草稿 1 的四個專案):**

| 規則 | 命中 | 人工判讀 | 結論 |
|---|---|---|---|
| auth-config-flag-false | 5 | 5 真(`RequireHttpsMetadata=false`) | 準,但不到 20 |
| auth-hardcoded-secret-assignment | 2 | 2 真 | 準,不到 20 |
| auth-http-endpoint-literal | 1 | 1 真 | 不到 20 |
| auth-secret-named-literal-declaration | 4 | 2 真 2 誤 | 誤報五成 |
| auth-open-redirect-nonliteral | 6 | 5 筆已有 `IsLocalUrl`、1 筆內插字面 | 誤報高 |
| auth-useauthorization-without-prior-useauthentication | 3 | 1 真(被註解掉)、2 誤(`UseIdentityServer`、最小主機自動補) | 誤報高 |
| auth-minimal-endpoint-without-authorization | 23 | 多為 `MapGroup` 已掛授權 | 誤報高 |
| auth-controller-class-without-authorize | 18 | 清單型(要看有沒有全域政策) | 覆核用 |
| auth-allow-anonymous | 12 | 清單型 | 覆核用 |
| auth-addauthorization-without-fallbackpolicy | 6 | 政策選擇 | 覆核用 |
| 其餘 10 條 | 0 | — | 沒資料 |

**缺席型改用行為測試(`ddd/tests/Shop.Api.Tests/EndpointAuthConventionTests.cs`):**

| # | 做了什麼 | 結果 |
|---|---|---|
| T10 | 乾淨範本 | 綠 |
| T11 | 違規範本 V-A03 | 紅,訊息列出 `AdminOrdersController.Count` |
| T12 | 最小 API:群組已掛授權的 `/g/ok` 與裸端點 `/naked` | `/g/ok` 不報、`/naked` 報。同一檔用 ast-grep 端點規則兩支都報(誤報 1) |

**官方文件(開過原頁,learn.microsoft.com ASP.NET Core 中介軟體):** `WebApplication` 會自動加 `UseRouting`、`UseAuthentication`(偵測到驗證服務且使用者沒呼叫時)、`UseAuthorization`;用了 `UseCors` 時要自己呼叫,順序是 `UseCors` → `UseAuthentication` → `UseAuthorization`。該頁沒寫從哪一版開始。

**沿用先前實測(L4):** 現成分析器命中表的其餘列;`ErrorLog` 參數逗號要寫 `%2C`;熱建置沒改動不重寫 SARIF。

## 範圍

1. **分析器配方(會擋的那道):** 在 `skills/csharp-idioms/SKILL.md`〈檢查閘接法〉加「資安」小節:
   - `Directory.Build.props` 加 `<AnalysisModeSecurity>All</AnalysisModeSecurity>`(SDK 內建,不加套件)。
   - 建議加 SonarAnalyzer.CSharp;SecurityCodeScan 列為可選,並註明維護狀態沒查。
   - 經第 1 層的 `.lumos/lint-project.json` 與 `lumos dotnet-sarif` 接新增告警閘。
   - 程式不改。
2. **自寫規則入包(草稿 1 的 `configs/ast-grep/csharp/`):**
   - `rules-review/security.yml`:三條清單型(`auth-allow-anonymous`、`auth-controller-class-without-authorize`、`auth-addauthorization-without-fallbackpolicy`),嚴重度 info,給代碼審資安席當清單。
   - `rules-unwired/security.yml`:其餘 17 條,含修正後的順序規則。
   - `rules/` 不放任何資安規則。
   - 樣本放 `samples/bad/Security*.cs`、`samples/good/Security*.cs`;好例要含最上層語句的正確順序與群組掛授權。
3. **端點授權行為測試範本:** 原文放 `skills/csharp-idioms/security-checks.md` 附錄。
   - 取 `EndpointDataSource`,每個路由端點要有 `IAuthorizeData` 或 `IAllowAnonymous`。
   - 有後備政策(`GetFallbackPolicyAsync()` 不為 null)時裸端點可過。
   - 端點清單不可為空。
   - 範本只是文件片段,專案自己貼進測試專案。
4. **資安檢查型錄:** 新檔 `skills/csharp-idioms/security-checks.md`。
   - 每列:錯法、誰抓(分析器代號 / 自寫規則 / 行為測試 / 沒人抓)、級別、出處、實測狀態。
   - 另立〈沒檢查的〉一節(見附錄 C),給誠實層引用。
5. **資安證據閘的 C# 登記範例:** `skills/lumos-project-notes/commands/10-資安護欄.md` 加 C# 節。
   - `.lumos/security-tools.json` 登記 Roslyn SARIF 時 driver 名要寫編譯器名。
   - 版本欄綁的是編譯器版本,升分析器套件它不會變;套件版本靠專案檔鎖。
   - ast-grep 報告不能當資安證據(沒有執行成功紀錄)。
   - 程式不改;在 `scripts/test_lumos.py` 加夾具測試,釘住 `_secev_judge_sarif` 對 Roslyn 形狀的判定。
6. **圖譜:**
   - `Systems/csharp規則包` 加資安分級的 WHY 與升級條件 SEE(指向 Android 那行,條件只寫一處)。
   - `Systems/安全證據閘` 加一行 PITFALL(Roslyn 的 driver 是編譯器不是分析器)。
   - `Systems/linter精選目錄` 的 C# 段加資安分析器列。

## 不做

- 不把任何自寫資安規則接閘(都沒達升級條件)。
- 不替 ast-grep 報告做涵蓋證明讀法(`--inspect summary` 的 stderr 可當來源,但要新加 `_SECEV_COVERAGE_READERS` 一列與文字解析;等有規則夠格接閘再做)。
- 不做「缺 `UseAuthentication`」類規則的接閘(官方行為使它在最小主機天生誤報)。
- 不做相依套件弱點掃描(`dotnet list package --vulnerable`、osv)登記範例,本層題目沒列,既有 `osv_packages` 讀法應可用但沒測。
- 不做秘密掃描(gitleaks 類)的 C# 專屬處理。
- 不改 `_secev_*` 程式;不改資安席派工詞。

REVISIT:2027-03-05 撈一批沒出現過的 C# 開源專案(至少三個、要有 JWT 與 OAuth 設定)重量 17 條停放規則;`auth-config-flag-false`、`auth-hardcoded-secret-assignment` 優先(誤報 0、只差命中數)。
REVISIT:[when-symbol:scripts/lumos::_SECEV_COVERAGE_READERS][by:2027-06-05] 有自寫資安規則升到接閘級時,補 ast-grep 的涵蓋證明讀法,否則它的報告永遠是 coverage_unproven。
REVISIT:2027-01-31 查 SecurityCodeScan 是否還在維護;沒在維護就從配方拿掉。

## 實務隱患

- **資料遷移/相容:** 專案第一次開 `AnalysisModeSecurity=All` 會冒出一批既有告警。新增告警閘只擋新增的,不擋存量(第 1 層機制,讀碼;C# 存量情境沒在本次實測)。專案有 `TreatWarningsAsErrors` 時會直接建置失敗,配方要寫「先設成警告級」。
- **併發:** 已排除。不引入新的寫入點。
- **外部呼叫:** 分析器套件要從 NuGet 還原;離線機器會還原失敗,走第 1 層既有的「工具失敗」分類(讀碼)。行為測試用 `WebApplicationFactory` 會啟動應用程式,若啟動時連資料庫或外部服務會失敗,範本要註明「用測試替身覆寫」。
- **不可逆操作:** 已排除。
- **誤報:** 自寫規則不接閘即為對策。分析器的 S5332(明文協定)對本機開發網址會報,靠新增告警閘的放行機制。**漏報**更要緊:型錄〈沒檢查的〉節明列,防止「跑了資安檢查」被讀成「資安沒問題」。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 最小主機自動補中介軟體與順序 | 官方文件 | learn.microsoft.com/aspnet/core/fundamentals/middleware(開過原頁) |
| `AnalysisModeSecurity` | .NET 程式碼分析設定 | 官方文件,沿用 L4 調研,本次沒重開;實測可用 |
| CA5404、CA5405 | .NET 資安規則 | 沿用 L4 調研,本次沒重開;CA5404 實測命中 |
| Sonar S4830、S5332、S5122 | Sonar 規則庫 | 只看搜尋摘要(L4 引用);實測命中 |
| SCS0004 | SecurityCodeScan 規則 | 只看搜尋摘要;實測命中 |
| 升級條件(≥20、≤ 一成) | 既有規矩 | `Projects/Android資安與崩潰靜態檢查補齊_計劃`(讀過原文) |
| 端點中繼資料清點 | `EndpointDataSource`、`IAuthorizeData`、`IAllowAnonymous` | 官方 API,沒開原頁;實測 T10–T12 |
| SARIF 涵蓋證明 | `invocations[].executionSuccessful` | 讀碼(`_secev_cov_sarif`)加實測 T7 |
| `--inspect summary` | ast-grep scan 參考 | ast-grep.github.io/reference/cli/scan(開過原頁) |
| 每條檢查要有來源 | 使用者 2026-11-08 原話 | `Systems/kotlin規則包`(讀過) |

## 舊否決比對

| 舊否決(出處) | 說什麼 | 本草稿 |
|---|---|---|
| `Systems/kotlin規則包` | 否決「資安自寫規則都放 rules/」「有出處就直接放」 | 一致:20 條全不接閘 |
| Android 資安第二批 RETIRE-IF(d1 劃掉) | 形狀分不出對錯的不另做表態題,走既有表態與盲判 | 一致:不新造表態題;清單型放覆核級 |
| 覆核級直接接閘(已翻案) | 覆核級不接閘 | 一致 |
| `Projects/CSharp檢查閘真的擋_計劃`〈不做〉 | 回合結束不跑整專案命令 | 一致:分析器只走推送前與代碼審那條路 |
| `Systems/pitfalls-code-loop` RULE(2026-10-27) | 工具鏈本 repo 不過度修資安 | 不相干:本計劃是給消費專案的檢查,不是工具鏈自身防護 |
| 記憶「lumos 威脅模型」指的圖譜規則 | 不防 AI 刻意偽造 | 一致:登記範例不加防偽機制 |

## 驗收條款

- [S1] [scope:2] 當以接閘設定掃資安壞例時,結果 應 為 0 命中(資安規則不在接閘級)。 [test:t_csharp_rulepack_security_not_wired]
- [S2] [scope:2] 當以覆核與停放設定掃資安壞例時,20 條裡 應 至少有 13 條各命中一處,好例 應 0 命中。 [test:t_csharp_rulepack_security_rules]
- [S3] [scope:2] 當最上層語句檔案先呼叫 `UseAuthentication()` 再呼叫 `UseAuthorization()` 時,順序規則 應 不命中;只有後者時 應 命中一次。 [test:t_csharp_rulepack_security_toplevel_order]
- [S4] [scope:4] 當規則包裡有一條資安規則時,`security-checks.md` 應 有同代號一列,且出處欄與實測欄不空。 [test:t_csharp_security_catalog_covers_rules]
- [S5] [scope:4] 當讀型錄時,〈沒檢查的〉節 應 存在且至少列出附錄 C 的各項。 [test:t_csharp_security_catalog_lists_unchecked]
- [S6] [scope:5] 當資安證據閘讀到 driver 為編譯器名、帶 `executionSuccessful=true`、有一筆 CA5404 的 SARIF 夾具,且登記檔照範例寫時,判定 應 為有命中、涵蓋已證明。 [test:t_secev_roslyn_sarif_shape]
- [S7] [scope:5] 當資安證據閘讀到沒有 `invocations` 的 ast-grep SARIF 夾具時,判定 應 為涵蓋未證明,不得當成通過。 [test:t_secev_astgrep_sarif_unproven]
- [S8] [scope:1] 當照配方在小專案開 `AnalysisModeSecurity=All` 並放入關閉簽章驗證的寫法時,`lumos dotnet-sarif` 產出的報告 應 含 CA5404。 [manual:在暫存小專案照配方跑一次,dotnet 帶三個環境變數]
- [S9] [scope:3] 當把範本貼進有一支沒掛授權的控制器動作的專案時,測試 應 紅並列出該動作;群組已掛授權的最小 API 端點 應 不被列出。 [manual:在 DDD 範本複本以 V-A03 違規編入跑一次]
- [S10] [scope:3] 當應用程式沒有任何路由端點時,範本測試 應 紅(不可空轉)。 [manual:同上,暫時移除端點對應]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | `samples/bad/Security*.cs` + `sgconfig.yml` | 0 筆 | 設計(分級決定) |
| S2 | 同上 + 覆核與停放設定 | 13 條、15 處;好例 0 | 實測 T1 |
| S3 | `GoodStartup.cs`(最上層語句) | 0;移除 `UseAuthentication` 後 1 | 實測 T2 |
| S6 | Roslyn 夾具(driver「Microsoft (R) Visual C# Compiler」) | facts 讀得進、coverage 過 | 實測 T5–T7(兩函式);整條判定為讀碼推 |
| S7 | ast-grep 夾具 | coverage_unproven | 實測 T7 |
| S8 | `secproj/` | CA5404、SCS0004、S4830、S5332、S5122 | 實測 T4 |
| S9 | V-A03 | 紅,列 `AdminOrdersController.Count`;`/g/ok` 不列、`/naked` 列 | 實測 T11、T12 |
| S10 | 無端點 | `Assert.NotEmpty` 失敗 | 讀碼(範本有此斷言,沒單獨跑) |

## 回退

刪規則包裡兩支 `security.yml` 與樣本,還原三份技能文件與型錄,拿掉新測試。消費專案照配方加的分析器設定各自還原(移除 `AnalysisModeSecurity` 與套件參考)。沒有帳本或資料遷移。

## 附錄

**A. 修正後的順序規則(實測)**

```yaml
id: auth-useauthorization-without-prior-useauthentication
language: csharp
rule:
  any:
    - kind: global_statement
    - kind: expression_statement
      not: { inside: { kind: global_statement } }
  regex: '^[\w\.]*UseAuthorization\s*\(\s*\)'
  not:
    follows:
      stopBy: end
      any: [{ kind: expression_statement }, { kind: global_statement }]
      regex: 'UseAuthentication\s*\(\s*\)'
```

**B. 20 條規則代號與壞例命中(實測 `sec-bad.sarif`)**

命中的 13 條:
- `auth-read-token-no-validation` 1
- `auth-config-flag-false` 1
- `auth-cert-validation-disabled` 1
- `auth-assertion-always-true` 1
- `auth-cors-any-origin-with-credentials` 1
- `auth-addauthorization-without-fallbackpolicy` 1
- `auth-http-endpoint-literal` 1
- `auth-tvp-literal-signing-key` 1
- `auth-signature-validator-returns-token` 1
- `auth-minimal-endpoint-without-authorization` 2
- `auth-useauthorization-before-userouting` 1
- `auth-useauthorization-without-prior-useauthentication` 2
- `auth-open-redirect-nonliteral` 1

壞例沒命中的 7 條(樣本待補):`auth-cookie-insecure`、`auth-useauthorization-after-endpoints`、`auth-allow-anonymous`、`auth-controller-class-without-authorize`、`auth-hardcoded-secret-assignment`、`auth-oauth-endpoint-without-state-or-pkce`、`auth-secret-named-literal-declaration`。

規則全文在 `tc/configs/ast-grep/csharp-security/rules/auth.yml`。

**C. 〈沒檢查的〉初稿(讀碼與讀文件推的,不是實測窮舉)**
- 權杖存放位置與存活時間是否合理。
- 重新整理權杖輪替。
- 授權政策內容是否正確(只查有沒有掛,不查掛得對不對)。
- 資源層級授權(甲能不能看乙的訂單)。
- 設定檔(appsettings、環境變數)裡的開關。
- 經反射或慣例註冊的端點以外的進入點(背景工作、訊息消費者、gRPC 沒測)。
- 套件已知弱點。

**D. 行為測試範本要點**
- 類別 `EndpointAuthConventionTests`,測試名 `SEC01_每個端點都有授權中繼資料或明講匿名`。
- 用 `WebApplicationFactory<Program>` 取服務。
- 篩 `RouteEndpoint`。
- 後備政策為 null 時才要求每支都有中繼資料。
- 原文在 `ddd/tests/Shop.Api.Tests/EndpointAuthConventionTests.cs`。

**E. 沒做、沒查到**
- 資安證據閘整條登記到判定沒跑。
- Sonar 與 SCS 規則官方頁沒逐條開。
- 分析器在大型方案的耗時沒量(只有小專案 6.4 秒)。
- xunit v3 加 MTP 下 `WebApplicationFactory` 行為沒測。
- 10 條語料 0 命中的規則沒有任何樣本外資料。

---

# ===== 草稿 3:C# 架構守衛(arch-template 支援 csharp、舊檔豁免、兩個共用修正) =====

## 摘要

- **機制 5 個:**
  1. `arch-template` 產生器收 `csharp`,按棧別查表,不再寫死 android。
  2. 硬套防呆:範圍裡的程式檔沒有一支屬於該棧就擋。
  3. C# 架構測試讀同一份舊檔清單(逐檔路徑轉型別名),含三個實測出來的補丁。
  4. C# 測試方法名樣式放寬到中文開頭。
  5. 內建 C# 測試指令拿掉會造成假紅的尾巴。
- **實測過:**
  - 舊檔清單轉型別名的豁免在 DDD 範本複本可跑(列入就綠、沒列照紅、清單檔不見就紅)。
  - partial 類別新舊各半會漏,已補。
  - ArchUnitNET 主詞被扣光時規則預設會紅,已找到解法。
  - 只用組件名載入可行。
  - 測試名樣式放寬後範本 81 個測試認得數由 43 變 80。
  - 多測試專案假紅重現;拿掉尾巴後「真綠 rc 0 有 Passed」「名字不存在 rc 0 沒有 Passed」兩種都分得開。
  - 節點 summary 寫錯時 lint 與 doctor 其實會講。
- **沒實測、是設計:** 產生器的查表改法、C# 資料檔內容、開關怎麼影響產出。這些讀碼後寫的,還沒寫程式。
- **拿不準:**
  - 開關要幾個(見範圍 3)。
  - 範圍 6、7 是否該先抽成獨立小 PR。
  - 範圍 7 翻掉 2026-09-09 的決定,要人裁。
  - ArchUnitNET「主詞為空就紅」官方文件沒查到,只有實測。
  - 工具鏈 CI 有沒有 dotnet 可以編產出的測試,沒查。
  - xunit v3(MTP)下的測試指令行為沒測。

## frontmatter

```yaml
type: project
status: todo
created: 2026-12-05
tags: [type/project, status/todo, scope/csharp, scope/arch]
lands_in: [Systems/csharp-arch-template(新開), Systems/android-arch-template, Systems/arch-alignment-lens, Systems/bound-tests-gate]
related: [Projects/CSharp後端平移總路線_計劃, Projects/DDD目標架構範本_計劃, Projects/Android目標架構開關與舊檔畢業_計劃, Projects/架構對齊可宣告目標架構_計劃, Projects/CSharp選擇點回指_計劃]
```

## 白話

「架構守衛」是一組會自動跑的測試,規定哪一層可以用哪一層(例如領域層不准碰資料庫)。Android 已經有一台「販賣機」:回答幾個選項,它印出規則筆記、測試、舊檔清單。這台機器現在只賣 Android 口味,而且拿 C# 專案去按也照樣掉出 Kotlin 的東西、不吭聲。這份計劃讓它認得 C#,並解決三件 C# 特有的事:
- 舊檔清單記的是檔案路徑,但 C# 的架構測試工具只認型別名,要有一段轉換。
- 中文開頭的測試名工具不認。
- 一個方案有多個測試專案時,內建的跑測試指令會把通過說成失敗。

## 為什麼

- 總路線第 4 層列「ArchUnitNET 目標架構範本」。
- 編排者實跑紀錄(W7)顯示:宣告範圍、代碼審附規則這半邊對 `.cs` 已經能用(E3–E5),缺的是產生器(E1、E2)、測試綁定(E7、E10)與舊檔豁免(歸納第 2 點)。
- 沒有舊檔豁免,既有專案一採用就全紅,只能整個不採用。

PRIOR-ART: 產生器形狀、開關、舊檔清單與畢業全部沿用 Android 那套(`cmd_arch_template`、`.lumos/arch-legacy.json`,借 baseline 做法);規則內容借 DDD 目標架構範本的 25 條(ArchUnitNET 0.13.5);舊檔豁免沿用「主詞扣舊檔、被參照對象照全部算」。
RETIRE-IF: ArchUnitNET 或 NetArchTest 提供依原始檔路徑過濾的官方做法 → 撤掉自寫的路徑轉型別名那段;連續兩季沒有任何專案用 `arch-template csharp` → 資料檔與 csharp 列移除,只留文件。

## 實測

全部在 `/private/tmp/claude-501/s/634972713162/scratchpad/w9/work/`。`ddd/` 是範本複本(不含 bin/obj),基線 28 支綠;`dotnet test` 含建置約 12.5 秒,已編好約 3 秒。

**舊檔豁免(`ddd/tests/Shop.Architecture.Tests/LegacyList.cs`):**

| # | 做了什麼 | 結果 |
|---|---|---|
| T1 | 空清單 + 違規 V-A04 編入 | A04 紅(守衛有效) |
| T2 | 清單列入違規那支檔 | A04 綠(豁免生效) |
| T3 | 同時編入 V-A03(不在清單) | 照紅(只豁免清單上的) |
| T4 | 刪掉清單檔 | 用到清單的規則紅,訊息說明清單檔不見 |
| T5 | partial 類別新舊各半,只列舊的那半 | 修正前綠(漏)。加上「範圍內不在清單的檔宣告過同名型別就不算舊」後紅;兩半都列才綠 |
| T6 | 52 支全列入清單(剛採用 new-only 的樣子) | A04 紅,違規清單是空的:ArchUnitNET 0.13.5 主詞集合為空時規則預設會紅。加 `.WithoutRequiringPositiveResults()` 後綠,之後新增違規照紅 |
| T7 | 用 `Assembly.Load("Shop.Domain")` 取代 `typeof` 錨定 | 可行,每層非空;組件名打錯丟例外(紅) |
| T8 | 命名空間版豁免 `.And().DoNotResideInNamespaceMatching(...)` | 編得過(沒進一步驗效果) |

**測試名樣式(`TEST_METHOD_RE`):**

| # | 做了什麼 | 結果 |
|---|---|---|
| T9 | 名字段由 `[A-Za-z_]\w*` 改 `[^\W\d]\w*`,對範本 81 個測試屬性比對 | 認得數 43 → 80。剩 1 支是屬性之間夾註解;工具實際先去註解再比,推測認得,沒跑整條 |
| T10 | 邊界 | 中文開頭、全形字認得;數字開頭不認;兩萬個屬性不回溯(0.001 秒) |
| T11 | 既有缺口 | `public static async Task` 新舊樣式都不認(static 修飾詞) |

**測試指令:**

| # | 做了什麼 | 結果 |
|---|---|---|
| T12 | 方案有 4 個測試專案,帶 `-- RunConfiguration.TreatNoTestsAsError=true` | rc 1,但目標測試 Passed(假紅,重現 E10) |
| T13 | 不帶那段尾巴 | rc 0,輸出有 `Passed:     1` |
| T14 | 不帶尾巴、名字不存在 | rc 0,沒有 Passed 行。`_run_bound_tests` 會判 unproven(讀碼:rc 0 無證據) |
| T15 | 類別全名過濾 | 只中一個專案;中文開頭名字過濾可用;`--no-build` 1.7 秒 |

**節點寫法(E3 追查,`proj/`):**

| # | 做了什麼 | 結果 |
|---|---|---|
| T16 | summary 寫成 YAML 清單 | `lumos lint` 報 1 error(沒有摘要區塊);`lumos doctor` 印「沒有有效 RULE 行…會照鄰居」;pitfalls 仍印基準但附註。不是全靜默 |

**沿用先前實測(W7):**
- E1、E2:產生器擋 csharp;硬套 android 印出 Kotlin。
- E3–E5:宣告範圍後 doctor、pitfalls、dispatch-lens 對 `.cs` 正常。
- E2-legacy:`--print legacy` 收 `.cs`。
- E8:目標節點合約行不被波及。
- E10b:同名方法兩邊都跑。

**沿用先前實測(L4):** ArchUnitNET 讀 IL、只報型別名;兩個假綠坑。

**官方文件:**
- MTP 疑難排解頁(開過原頁):結束碼 8 表示沒發現測試,是逐模組訊號;整體判定要更新的 SDK。
- ArchUnitNET 主詞為空的行為沒查到文件。
- Java 版 ArchUnit 有 `failOnEmptyShould` 設定(只看搜尋摘要)。

## 範圍

1. **產生器按棧別查表**(`scripts/lumos`):
   - `arch-template` 的 argparse `at_stack` 選項加 `csharp`。
   - 新常數 `_ARCH_TPL_STACKS`:每棧一列,欄位是資料檔(android 用既有 `_ARCH_TPL_ANDROID`,csharp 用新的 `_ARCH_TPL_CSHARP`)、開關表、測試函式正則、根名稱正則、程式副檔名、預設節點名、測試存放路徑函式、字串字面值函式。
   - `_arch_tpl_args_error` 拿掉寫死的 `stack != "android"`,改查表;某棧不收的開關給了就擋並列出該棧收哪些。
   - `_arch_tpl_blocks`、`_fill`、`_compose`、`_konsist_test`(改名或加棧別參數)、`_test_path`、`_render`、`_print_preview` 改成吃棧別列。
   - 現有常數 `_ARCH_TPL_SWITCHES`、`_ARCH_TPL_TEST_FUN_RE`、`_ARCH_TPL_ROOT_RE` 併進 android 那列。
   - android 的輸出逐位元組不變。
2. **硬套防呆**(`_arch_tpl_scope_error`):
   - 範圍底下有程式檔(照 `_arch_code_file`)但沒有一支是該棧副檔名 → 擋,訊息建議改用哪個棧。
   - 範圍是空的或還不存在 → 放行(新專案)。
3. **C# 資料檔 `scripts/templates/csharp-arch-target.md`**(登記進 `_VENDORED_TREE_FILES`):
   - 規則塊對照 DDD 範本 25 條(A、T、G、D、N、P 六組),每塊一支測試,沿用「一塊一支測試」的核對(C# 的測試函式正則認 `[Fact]` 後的 `public void 名字()`)。
   - 開關建議四個:
     - `--modules multi|single`:沿用參數名,對 C# 指一層一個組件或單一組件;single 時層界規則改用命名空間。
     - `--legacy all|new-only`
     - `--ddd full|lite`
     - `--events outbox|none`:控制 P 組。
   - android 專屬的 `--usecase`、`--interfaces`、`--ui-state` 對 csharp 不收。
   - `--print test` 對 C# 印的是整個測試專案的多支檔(專案檔、層定義、舊檔清單讀取、規則檔),逐檔前面加一行檔界標頭;建議存放路徑是 `tests/<根>.Architecture.Tests/`。
   - 產生器照舊只印不寫。
4. **C# 舊檔豁免(資料檔裡的測試原文):**
   - 往上找 `.lumos/config.json` 定根;讀 `.lumos/arch-legacy.json` 的逐檔路徑。
   - 每支檔去註解與字串後抽命名空間與型別宣告,組型別全名。
   - 規則主詞加「不在舊檔清單上」的自訂條件;被相依對象照整層算。
   - 三個補丁:
     - 範圍內不在清單的檔宣告過同名型別就不算舊(T5)。
     - `legacy=new-only` 時每條規則加 `.WithoutRequiringPositiveResults()`,並另印一支「每層在未扣舊檔時不是空的」測試防空轉(T6)。
     - 層定義用組件名載入,不用 `typeof`(T7;產生器不知道專案裡有哪些型別)。
   - 清單檔不存在時測試紅(T4)。
   - `.lumos/arch-legacy.json` 的格式與 `_arch_legacy_*` 一族(畢業、套用、doctor 行)都不改。
5. **文件與採用步驟:**
   - 新檔 `skills/lumos-project-notes/commands/target-arch-csharp-template.md`,INDEX.md 加列。
   - 步驟寫明:節點存檔後跑 `lumos lint <節點>` 與 `lumos doctor`,看到「沒有有效 RULE 行」就是 summary 寫法錯(T16)。
   - 寫明:架構規則只用 RULE 行綁 `[test:]`,不升合約行。
   - 寫明:綁測試名建議用類別全名,避免同名方法兩邊都跑。
6. **測試方法名樣式**(`TEST_METHOD_RE`):名字段改成「第一個字是任何文字類字元但不是數字」(`[^\W\d]\w*`),讓中文開頭的方法進測試索引。
7. **內建 C# 測試指令**:
   - `_SKELETON_RUN_CMD["csharp-xunit"]` 拿掉 `-- RunConfiguration.TreatNoTestsAsError=true`。
   - `_RAN_EVIDENCE["csharp-xunit"]` 的 `fix_hint` 改掉叫人加這段的字句,改成說明「沒有 Passed 行代表過濾沒中任何測試」。
   - 旁邊那行「尾巴不能省」的註解改寫為翻案說明。
   - 已經在 `.lumos/config.json` 自訂 `test.run_cmd` 的專案不受影響。
8. **圖譜:**
   - 新開 `Systems/csharp-arch-template`(管資料檔)。
   - `Systems/android-arch-template` 加 SEE 與「共用產生器按棧查表」的 WHY。
   - `Systems/bound-tests-gate` 加兩行:PITFALL(多測試專案假紅、根因、綁定測試)與翻案 WHY。
   - `Systems/arch-alignment-lens` 不改。

## 不做

- 不讓 bound-tests 的波及計算認 `arch_targets` 範圍(缺口 ④,E8)。目標節點照設計不管任何程式檔;改波及計算會讓每次改範圍內任何檔都跑全部架構測試,等同把架構測試變成每推必跑,那是專案 CI 的事。對策:規則只用 RULE 行。
- 不做 C# 的呼叫者反查(缺口 ⑥)。備援段只在 0 篇節點時用,要做得引入 C# 解析,違反零依賴。
- 不改同名方法兩邊都跑(E10b)。過濾用「包含」是 `dotnet test` 的行為,文件教用類別全名。
- 不擴 `arch_targets` 欄位、不改舊檔清單格式、產生器不寫檔、舊檔清單採用後不重產(全照 Android 計劃)。
- 不支援 NetArchTest 版產出(只出 ArchUnitNET);不出 F#、VB。
- 不處理一支檔多個命名空間宣告(讀取時丟例外讓測試紅,訊息叫人拆檔或移出清單)。
- 不補 `static` 測試方法的樣式缺口(T11,既有、非本題)。
- 反射類規則(G03–G05)與 P 組的舊檔豁免,第一版照整層算、不豁免(沒實測怎麼接)。

REVISIT:2027-01-31 跟 `Systems/android-arch-template` 那條同日一起看:工具鏈 CI 能不能真的編譯並跑一次產出的 C# 測試(現在只有人工在範本複本跑)。
REVISIT:2027-03-05 查 ArchUnitNET 新版對「主詞為空」的預設行為與官方說法;行為變了就調整 `.WithoutRequiringPositiveResults()` 的產出。
REVISIT:[when-symbol:scripts/lumos::_RAN_EVIDENCE][by:2027-06-05] 專案改用 xunit v3 加 MTP 時,重測內建指令與 Passed 證據樣式(結束碼 8 的處理)。

## 實務隱患

- **資料遷移/相容:**
  - 範圍 1:android 輸出要逐位元組不變,靠既有 `t_arch_template_android_*` 七支加一支新舊輸出比對。
  - 範圍 2:可能擋到既有 android 使用者拿純 Java 範圍來產;副檔名清單要含 `.java`。
  - 範圍 6:放寬後原本「綁不上」的中文名會變「綁得上」,只增不減;原本靠綁不上而沒被跑的測試會開始被跑。
  - 範圍 7:靠那段尾巴抓「過濾沒中」的專案,改由 Passed 證據抓(T14);判定由 red 變 unproven,兩者在推送閘都不放行(讀碼,整條沒跑)。
- **併發:** 已排除。產生器唯讀;舊檔清單讀取在測試行程內。
- **外部呼叫:** 已排除。產生器不呼叫 dotnet;架構測試在專案自己的 CI 跑。
- **不可逆操作:** 已排除。產生器不寫檔。舊檔畢業會改清單檔,是既有機制且進 git。
- **誤報:**
  - 型別名抽取用正則,可能多收不存在的名字(`record in` 之類),後果只是多豁免一個不存在的型別,不會誤擋。
  - 漏報:同名型別在不同命名空間不會混(用全名);巢狀與泛型型別去尾後比對,巢狀型別跟著外層一起豁免(刻意)。
  - partial 補丁會讓「新檔擴充舊型別」整個型別失去豁免,可能一次冒出舊半邊的違規。這是刻意的(不然是後門),文件要寫。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 產生器只讀不寫、`--print`、舊檔清單與畢業 | 既有設計 | `Projects/Android目標架構開關與舊檔畢業_計劃`(讀過原文) |
| 主詞扣舊檔、被參照照全部算 | 同上(Konsist 那一半) | 同上 |
| 25 條規則內容 | DDD 範本 | `Projects/DDD目標架構範本_計劃` 與範本 README(讀過) |
| ArchUnitNET 只報型別名 | 讀 IL(Mono.Cecil) | 沿用 L4 調研;本次沒重開官方頁 |
| 主詞為空會紅與 `.WithoutRequiringPositiveResults()` | 實測 T6 | 官方文件沒查到;Java ArchUnit `failOnEmptyShould` 只看搜尋摘要 |
| 借 baseline 做法處理存量 | 業界慣例(lint baseline) | 沿用 Android 計劃的 PRIOR-ART,沒重查 |
| 測試名可用 Unicode | C# 識別字規則 | 語言規格,沒開原頁;實測 T9、T10、T15 |
| `TreatNoTestsAsError` 逐專案生效 | 實測 T12 | VSTest 設定文件沒開原頁;W7 E10 同結論 |
| MTP 結束碼 8 | 官方疑難排解 | learn.microsoft.com(開過原頁) |
| 最小解在哪層 | 查表取代寫死 | 讀碼(`_arch_tpl_*` 一族現狀) |

## 舊否決比對

| 舊否決(出處) | 說什麼 | 本草稿 |
|---|---|---|
| `_SKELETON_RUN_CMD` 旁註解(2026-09-09 r1) | 尾巴那段 runsettings 不能省 | **牴觸,提請翻案。** 理由:當時靠它把「過濾沒中」變紅;現在有 `_RAN_EVIDENCE`,rc 0 沒有 Passed 行會判 unproven(T14),功能有人接手;而它在多測試專案方案下造成假紅(T12、E10),DDD 範本這種一層一個測試專案的方案必中 |
| Android 目標架構開關計劃 | 不擴 `arch_targets` 欄位(舊版讀到多一欄整份不用) | 一致 |
| 同上 | 產生器只讀不寫;舊檔清單採用後不重產 | 一致 |
| 同上 | 清單檔不存在讓測試紅 | 一致(T4) |
| 架構對齊可宣告目標架構 | 代碼審只讀起點版宣告;畢業例外同分支生效 | 一致:不動 `_arch_targets_at`、`_arch_legacy_at` |
| Issues:架構對齊優先於棧別檢核題(除非會出事) | 審查裁決順序 | 不牴觸:不改審查席 |
| `Systems/android-arch-template` PITFALL | 產出的測試在工具鏈 repo 編不到 | 同樣適用 C#,已列 REVISIT 與人工驗收 |
| 零依賴家規 | 不採用新依賴 | 一致:C# 解析用正則寫在產出的測試裡,工具鏈本身不加依賴;ArchUnitNET 是消費專案的測試依賴 |

## 驗收條款

- [S1] [scope:1] 當以任一組合法開關跑 `arch-template android` 時,四段輸出 應 與改動前逐位元組相同。 [test:t_arch_template_android_output_unchanged]
- [S2] [scope:1] 當跑 `arch-template csharp --root Shop --scope src/Shop.Domain` 時,應 以 rc 0 印出節點、測試、舊檔清單、宣告四段,且測試段不含 Kotlin 關鍵字(`Konsist`、`fun `)。 [test:t_arch_template_csharp_basic]
- [S3] [scope:1] 當對 csharp 給 `--ui-state`、`--usecase` 或 `--interfaces` 時,應 以 rc 2 擋下並列出 csharp 收的開關。 [test:t_arch_template_csharp_rejects_android_switches]
- [S4] [scope:1] 當對每一組 csharp 開關組合產出時,節點的規則塊數 應 等於測試段的測試方法數,且每條 RULE 的 `[test:]` 名 應 出現在測試段。 [test:t_arch_template_csharp_all_combos]
- [S5] [scope:2] 當 `arch-template android` 的範圍底下只有 `.cs` 檔時,應 以 rc 2 擋下並建議改用 csharp;範圍為空目錄時 應 放行。 [test:t_arch_template_stack_scope_mismatch]
- [S6] [scope:3] 當 `--legacy new-only` 時,測試段每條用到舊檔清單的規則 應 帶 `.WithoutRequiringPositiveResults()`,且 應 多印一支「每層不是空的」測試;`--legacy all` 時兩者 應 都不出現。 [test:t_arch_template_csharp_legacy_shape]
- [S7] [scope:3] 當 `--print legacy` 且範圍含 `.cs` 檔時,清單 應 只列範圍內非測試的 `.cs` 路徑。 [test:t_arch_template_csharp_legacy_modes]
- [S8] [scope:3] 當讀安裝清單時,`scripts/templates/csharp-arch-target.md` 應 在 `_VENDORED_TREE_FILES` 裡。 [test:t_arch_target_csharp_template_vendored]
- [S9] [scope:4] 當把 `--legacy new-only` 的產出存進 DDD 範本複本、清單列入全部既有檔時,架構測試 應 全綠;再編入一支不在清單的違規檔,對應規則 應 紅。 [manual:在範本的 rsync 複本(不含 bin/obj)照文件步驟存檔後跑 dotnet test,帶三個環境變數]
- [S10] [scope:4] 當 partial 類別只有一半在清單上且違規時,對應規則 應 紅。 [manual:同上複本,加一支 partial 的新檔]
- [S11] [scope:4] 當刪掉 `.lumos/arch-legacy.json` 時,用到清單的規則 應 紅並指出清單檔路徑。 [manual:同上複本]
- [S12] [scope:5] 當文件列出 csharp 的開關時,它 應 與 `_ARCH_TPL_STACKS` 的 csharp 列一致。 [test:t_arch_template_csharp_doc_matches_switches]
- [S13] [scope:5] 當目標節點 summary 沒有有效 RULE 行時,`lumos doctor` 應 印出照鄰居審的警告(既有行為,釘住)。 [test:t_arch_target_no_rule_warns]
- [S14] [scope:6] 當 C# 測試方法名以中文開頭時,它 應 進測試索引,RULE 行 `[test:]` 綁它 應 被判為指得到真測試;名字以數字開頭時 應 不被收。 [test:t_test_method_re_csharp_unicode_name]
- [S15] [scope:6] 當輸入兩萬個測試屬性時,樣式比對 應 在一秒內完成。 [test:t_test_method_re_csharp_no_backtrack]
- [S16] [scope:7] 當讀內建 C# 測試指令時,它 應 不含 `TreatNoTestsAsError`。 [test:t_skeleton_run_cmd_csharp_no_treat_no_tests]
- [S17] [scope:7] 當綁定測試的輸出 rc 0 且沒有 Passed 行時,判定 應 為 unproven 而不是通過;rc 0 且有 `Passed: 1` 時 應 為通過。 [test:t_bound_tests_csharp_ran_evidence_cases]
- [S18] [scope:7] 當方案有多個測試專案、只有一個含目標測試時,用內建指令跑 應 rc 0。 [manual:在 DDD 範本複本跑內建指令一次]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 既有七支 android 測試用的參數組 | 與主線 9ebab2899 輸出相同 | 設計(相容要求) |
| S2 | `csharp --root Shop --scope src/Shop.Domain` | rc 0;現況是 rc 2「at_stack 只收 android」 | 沿用先前實測 E1(現況);預期為設計 |
| S3 | `csharp … --ui-state single` | rc 2 | 設計 |
| S5 | `android --scope src/Shop.Domain`(只有 .cs) | rc 2;現況是 rc 0 印出 153 行 Kotlin | 沿用先前實測 E2(現況);預期為設計 |
| S6 | `--legacy new-only` | 含 `.WithoutRequiringPositiveResults()` | 實測 T6(少了會全紅) |
| S7 | 範本兩個範圍 | 38 支 `.cs` | 沿用先前實測 E2-legacy |
| S9 | 52 支全列 + V-A03 | 先全綠,後 A03 紅 | 實測 T2、T3、T6 |
| S10 | partial 半新半舊 | 紅 | 實測 T5 |
| S11 | 無清單檔 | 紅,訊息含路徑 | 實測 T4 |
| S13 | summary 寫成 YAML 清單 | doctor 印「沒有有效 RULE 行…會照鄰居」 | 實測 T16 |
| S14 | `小數位數超過幣別允許的_直接拒絕而不是偷偷捨掉` | 認得;現況判 fake | 沿用先前實測 E7(現況);實測 T9、T10(改後) |
| S14 | 範本 81 個測試屬性 | 認得 80 | 實測 T9 |
| S15 | 兩萬屬性 | 約 0.001 秒 | 實測 T10 |
| S17 | 輸出無 Passed、rc 0 | unproven | 實測 T14(輸出形狀)加讀碼(判定) |
| S18 | 範本 4 個測試專案 | rc 0、`Passed:     1`;現況 rc 1 | 實測 T12、T13 |

## 回退

- **範圍 1–5:** 還原 `scripts/lumos` 產生器一族與 argparse,刪資料檔與文件、`_VENDORED_TREE_FILES` 那列。已採用的專案手上的測試專案與舊檔清單是它自己的檔,不受影響、照常能跑。
- **範圍 6:** 還原一行樣式;已綁中文名的 RULE 行會回到「指不到真測試」,doctor 會報,要一併改回英數開頭名。
- **範圍 7:** 還原指令字串與提示;多測試專案的專案改在 `.lumos/config.json` 自訂 `test.run_cmd`。
- 三組可各自獨立回退。

## 附錄

**A. 舊檔清單讀取的核心寫法(實測版,在 `ddd/tests/Shop.Architecture.Tests/LegacyList.cs`)**
- 往上找 `.lumos/config.json` 當根。
- 讀清單的 files;逐檔去註解與字串。
- 命名空間用 `\bnamespace\s+([\w.]+)\s*[;{]`;出現多個就丟例外。
- 型別用 `\b(?:class|struct|interface|enum|record(?:\s+(?:class|struct))?)\s+(\w+)`。
- 另掃範圍目錄裡不在清單上的 `.cs`,得「新檔型別名」集合。
- `IsLegacy(t)`:去掉巢狀(`+` 之後)與泛型(`` ` `` 之後)尾巴後,在舊集合且不在新集合。
- 規則主詞:`Types().That().ResideInAssembly(X).And().FollowCustomPredicate(t => !LegacyList.IsLegacy(t), "不在舊檔清單上")`。

**B. 實測輸出位置**
- `ddd/`(改過的範本複本,清單現為空)。
- `bt.out`(測試指令實驗輸出)。
- `proj/`(節點 summary 改成清單寫法的 E3 追查)。

**C. 對現有程式的對照(讀碼)**
- 與語言無關、不用改:`_arch_targets_config`、`_arch_targets_at`、`_arch_legacy_at`、`_arch_legacy_graduation`、`_arch_legacy_apply`、`_arch_legacy_doctor_lines`、`_arch_legacy_check_lines`、`_arch_code_file`、`_arch_tpl_legacy_file`。E3–E5 與 E2-legacy 實跑佐證。
- 寫死 android、要改:argparse 選項、`_arch_tpl_args_error` 第一道檢查、`_ARCH_TPL_ANDROID`、`_ARCH_TPL_SWITCHES`、`_ARCH_TPL_TEST_FUN_RE`(`@Test fun`)、`_ARCH_TPL_ROOT_RE`、`_arch_tpl_test_path`、`_kotlin_str_lit`、`_arch_tpl_konsist_test`。
- `_ARCH_IDIOM_SKILL` 已有 cs → csharp-idioms(E4 實跑佐證)。

**D. 沒做、沒查到**
- 產生器改法沒寫程式、沒跑。
- C# 畢業流程(舊檔改到符合後從清單移除)沒實跑,只讀碼判斷語言無關。
- `--modules single` 的命名空間版層界只驗了編得過(T8)。
- G、P 組的豁免接法沒試。
- 用 PDB 對照原始檔路徑的做法沒測。
- ArchUnitNET 對主詞為空的官方說明沒查到。
- 工具鏈 CI 有無 dotnet 沒查。
- xunit v3 加 MTP 沒測。
- `code-loop check`、`spec-gate --push-check` 對這三份計劃沒跑。
